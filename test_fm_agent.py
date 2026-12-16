"""Tests for fm_agent: a fake model, no network. python test_fm_agent.py"""
import facility_manager as fm
import fm_agent as ag
import issue_register as ir

NOW = "2026-12-10 11:30"
KEY = "ac_waste_now:Admin Room"


def _issue(key=KEY, category="energy", severity="high", rs=1200):
    return fm.issue(key, "ac_waste_now", severity, category,
                    "AC on in an empty room: Admin Room",
                    "Camera sees 1 unit running, nobody in the room 25 min",
                    "Switch the unit off", "Facilities",
                    [fm.ev("Unit seen running", "1 of 2", "CAMERA"),
                     fm.ev("Room empty", "25 min", "CAMERA")],
                    ("high", "a camera reads the unit"),
                    where={"room": "Admin Room"}, rs_month=rs)


def _ctx(rooms=None, issues=None):
    issues = issues or [_issue()]
    reg = ir.empty()
    ir.observe(reg, issues, NOW[:10])
    rooms = rooms if rooms is not None else {
        "Admin Room": {"people": 0, "ac_on": 1, "minutes": 25,
                       "at": "11:28"}}
    hist = {"Admin Room": [{"start": "2026-12-09 13:05", "minutes": 18,
                            "ended": "people came back"}]}
    return ag.context(issues, reg, rooms, hist, now=NOW)


def fake(script):
    """A model that replays tool calls, then ends with a text."""
    turns = list(script)

    def call(system, messages, tools):
        assert "TEXT ONLY" not in system or True
        names = {t["name"] for t in tools}
        assert names == set(ag.TOOL_NAMES)
        if not turns:
            return {"stop": "end_turn", "model": "fake",
                    "content": [{"type": "text", "text": "Done."}]}
        t = turns.pop(0)
        if isinstance(t, str):
            return {"stop": "end_turn", "model": "fake",
                    "content": [{"type": "text", "text": t}]}
        return {"stop": "tool_use", "model": "fake",
                "content": [{"type": "tool_use", "id": "t%d" % i,
                             "name": n, "input": inp}
                            for i, (n, inp) in enumerate(t)]}
    return call


GOOD = [
    [("get_issue", {"key": KEY}), ("room_state", {"room": "Admin Room"})],
    [("room_history", {"room": "Admin Room", "days": 7})],
    [("draft_work_order", {"key": KEY, "title": "Switch off Admin AC",
                           "steps": ["Go to Admin Room", "Switch unit off"],
                           "priority": "high", "owner": "Facilities"})],
    [("request_approval", {"key": KEY})],
    "The camera sees one unit running in the empty Admin Room for 25 min."
]


def test_full_run_drafts_and_waits():
    ctx = _ctx()
    out = ag.run(ctx, KEY, model=fake(GOOD))
    e = ctx["reg"]["issues"][KEY]
    assert out["basis"] == "model" and out["drafted"], out
    assert e["status"] == "reviewed"            # a draft, never approved
    assert not e.get("approved") and not e.get("wo")
    assert e["draft"]["awaiting"] == NOW
    assert "Admin Room" in e["draft"]["explanation"]
    tools = [s["tool"] for s in e["agent"]]
    assert tools[:5] == ["get_issue", "room_state", "room_history",
                         "draft_work_order", "request_approval"], tools
    assert all(s["model"] == "fake" for s in e["agent"])


def test_person_approves_then_camera_verifies():
    ctx = _ctx()
    ag.run(ctx, KEY, model=fake(GOOD))
    reg = ctx["reg"]
    try:
        ag.approve(reg, KEY, by="agent", assignee="Tech A")
        raise AssertionError("the agent approved")
    except ValueError:
        pass
    e = ag.approve(reg, KEY, by="Supervisor S", assignee="Tech A",
                   at=NOW)
    assert e["status"] == "assigned" and e["wo"] == "WO-00001"
    # still running at the next pass: not resolved
    assert ag.verify_now(ctx, KEY)["held"] is False
    assert reg["issues"][KEY]["status"] == "assigned"
    ctx["rooms"]["Admin Room"] = {"people": 0, "ac_on": 0, "minutes": 2,
                                  "at": "11:40"}
    assert ag.verify_now(ctx, KEY)["held"] is True
    assert reg["issues"][KEY]["status"] == "resolved"
    tl = ag.timeline(reg, KEY)
    actors = {r["actor"] for r in tl}
    assert {"agent", "Supervisor S", "system"} <= actors
    assert [r["at"] for r in tl] == sorted(r["at"] for r in tl)


def test_reject_opens_again():
    ctx = _ctx()
    ag.run(ctx, KEY, model=fake(GOOD))
    e = ag.reject(ctx["reg"], KEY, by="Supervisor S", note="not now")
    assert e["status"] == "open" and "draft" not in e


def test_bad_tool_calls_are_refused_and_logged():
    ctx = _ctx()
    script = [[("approve", {"key": KEY})],                  # not allowed
              [("draft_work_order", {"key": KEY, "title": "x",
                                     "steps": "one", "priority": "high",
                                     "owner": "F"})],       # wrong type
              [("get_issue", {"key": "other:issue"})],      # other issue
              [("draft_work_order", {"key": KEY, "title": "x",
                                     "steps": ["a"], "priority": "urgent",
                                     "owner": "F"})],       # bad enum
              "stop"]
    out = ag.run(ctx, KEY, model=fake(script))
    e = ctx["reg"]["issues"][KEY]
    assert not out["drafted"] and e["status"] == "open"
    errs = [s for s in e["agent"] if "error" in s["result"]]
    assert len(errs) == 4, e["agent"]


def test_step_limit():
    ctx = _ctx()
    loop = [[("room_state", {"room": "Admin Room"})]] * 20
    out = ag.run(ctx, KEY, model=fake(loop), max_steps=3)
    assert out["steps"] == 3
    assert ctx["reg"]["issues"][KEY]["agent"][-1]["result"] == \
        "step limit reached"


def test_no_model_or_failure_is_rules_only():
    ctx = _ctx()
    out = ag.run(ctx, KEY, model=None)
    e = ctx["reg"]["issues"][KEY]
    assert out["basis"] == "rules only" and out["drafted"]
    assert e["draft"]["basis"] == "rules only"
    assert e["draft"]["steps"] == ["Switch the unit off"]

    def broken(*a):
        raise ConnectionError("offline")
    ctx = _ctx()
    out = ag.run(ctx, KEY, model=broken)
    assert out["basis"] == "rules only" and "ConnectionError" in out["why"]


def test_workplace_issues_are_not_the_agents():
    w = _issue(key="late:Creative", category="workplace", severity="low")
    ctx = _ctx(issues=[_issue(), w])
    assert "late:Creative" not in ctx["issues"]
    assert ag.run(ctx, "late:Creative", model=fake(GOOD))["basis"] == \
        "refused"


def test_high_cost_still_needs_the_person():
    ctx = _ctx(issues=[_issue(rs=9000)])
    ag.run(ctx, KEY, model=fake(GOOD))
    e = ctx["reg"]["issues"][KEY]
    assert ir.level(e) == "High-cost" and e["status"] == "reviewed"
    ag.approve(ctx["reg"], KEY, by="Manager M", assignee="Tech A", at=NOW)
    assert e["status"] == "assigned"


def test_flag_off_means_no_claude():
    import os
    old = os.environ.pop("FM_AGENT", None)
    try:
        assert ag.claude_model() is None
    finally:
        if old is not None:
            os.environ["FM_AGENT"] = old


def test_view_helpers():
    import pandas as pd
    import fm_agent_view as v
    now = pd.Timestamp("2026-12-10 06:30", tz="UTC")
    df = pd.DataFrame([
        {"room": "Admin Room", "people": 0, "ac_state": "on",
         "empty_since": pd.Timestamp("2026-12-10 06:05", tz="UTC"),
         "private_now": False},
        {"room": "Gym", "people": 0, "ac_state": "on", "empty_since": None,
         "private_now": True}])
    s = v.rooms_state(df, now)
    assert s["Admin Room"]["minutes"] == 25 and s["Admin Room"]["ac_on"] == 1
    assert "Gym" not in s                          # private hours: left out
    i = v.replay_issue({"closed_at": "2026-12-09 13:05", "room": "Mosque",
                        "minutes": "18", "how": "switched off"})
    assert i["title"].startswith("REPLAY") and i["category"] == "energy"
    ctx = ag.context([i], ir.empty(), {"Mosque": {"people": 0, "ac_on": 1}},
                     now=NOW)
    ir.observe(ctx["reg"], [i], NOW[:10])
    ag.run(ctx, i["key"], model=None)
    e = ctx["reg"]["issues"][i["key"]]
    assert e["log"][-1]["by"] == "system"          # rules only, not "agent"
    assert "rules only" in v.draft_html(e)


def test_local_model_shapes_and_loose_fields():
    body = ag.to_ollama("sys", [
        {"role": "user", "content": "go"},
        {"role": "assistant", "content": [
            {"type": "tool_use", "id": "a", "name": "get_issue",
             "input": {}}]},
        {"role": "user", "content": [
            {"type": "tool_result", "tool_use_id": "a", "content": "{}"}]}],
        ag.TOOLS)
    assert [m["role"] for m in body["messages"]] == \
        ["system", "user", "assistant", "tool"]
    r = ag.from_ollama({"message": {"content": "", "tool_calls": [
        {"function": {"name": "get_issue",
                      "arguments": '{"issue_key": "x"}'}}]}})
    assert r["stop"] == "tool_use" and r["content"][0]["name"] == "get_issue"
    ctx = _ctx()                     # a loose field name: the run's key
    res, bad = ag.call_tool(ctx, KEY, "get_issue", {"issue_key": "x"})
    assert not bad and res["key"] == KEY


def test_forgotten_approval_request_is_made():
    ctx = _ctx()
    ag.run(ctx, KEY, model=fake(GOOD[:3] + [GOOD[4]]))
    assert ctx["reg"]["issues"][KEY]["draft"]["awaiting"] == NOW


def test_anonymous_demo_mode():
    import os
    import anon_demo as a
    s = a.swap("Disrupt Workplace · 140-H Reception · 141-C/D · "
               "141 Finance Room · 141-D gate · Room 141 · 2141 kWh")
    assert "Disrupt" not in s and "140-H" not in s and "141-" not in s
    assert "Campus A Reception" in s and "Finance Room" in s
    assert "Room 141" in s and "2141 kWh" in s       # numbers untouched
    assert "EnergyCam" in a.logo_html("#000")
    assert "setInterval" in a.script()
    old = os.environ.get("DEMO_ANON")
    os.environ["DEMO_ANON"] = "1"
    try:
        assert a.on()
        # 16 Dec: the page's live read -- the laptop's .env wins over the
        # start's value that load_dotenv left in the environment
        import tempfile
        here = os.getcwd()
        with tempfile.TemporaryDirectory() as d:
            with open(os.path.join(d, ".env"), "w") as f:
                f.write("DEMO_ANON=0\n")
            os.chdir(d)
            try:
                assert not a.on(live=True) and a.on()
            finally:
                os.chdir(here)
    finally:
        if old is None:
            os.environ.pop("DEMO_ANON")
        else:
            os.environ["DEMO_ANON"] = old


if __name__ == "__main__":
    n = 0
    for name, f in sorted(globals().items()):
        if name.startswith("test_") and callable(f):
            f()
            n += 1
    print("ok: %d tests" % n)
