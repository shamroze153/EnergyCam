"""The facility agent on the Facility Manager tab (laptop only): one issue
at a time -> "Ask the agent" -> its explanation and draft work order -> a
named person approves or rejects (behind the management password) -> "Check
with the camera now" -> the trail. fm_agent does the work; this draws it.

Replay (for a demo): a logged episode from alerts_log.csv made into an
issue, worked in its own register (issues/agent_replay.json), every screen
labelled REPLAY -- never mixed with the real register.
"""
import csv
import os

import pandas as pd

import facility_manager as fm
import fm_agent as ag
import issue_register as ir

REPLAY_PATH = os.path.join("issues", "agent_replay.json")
ALERTS = "alerts_log.csv"


def rooms_state(df, now):
    """{room: {people, ac_on, minutes, at}} from the page's room table."""
    out = {}
    for _, r in df.iterrows():
        if r.get("private_now") is True:
            continue
        ac = r.get("ac_state")
        since = r.get("empty_since") if ac == "on" else None
        mins = None
        try:
            if since is not None and since == since:
                t = pd.Timestamp(since)
                t = t.tz_localize("UTC") if t.tzinfo is None else t
                mins = int((now - t).total_seconds() // 60)
        except (TypeError, ValueError):
            mins = None
        people = r.get("people")
        out[r["room"]] = {
            "people": int(people) if people == people and people is not None
            else None,
            "ac_on": 1 if ac == "on" else 0 if ac == "off" else None,
            "minutes": mins, "at": now.strftime("%H:%M")}
    return out


def history(path=ALERTS):
    """{room: [{closed_at, minutes, ended}]} from the alerts' log."""
    out = {}
    try:
        with open(path, encoding="utf-8") as fh:
            for row in csv.DictReader(fh):
                out.setdefault(row["room"], []).append({
                    "closed_at": row["closed_at"],
                    "minutes": row["minutes"], "ended": row["how"]})
    except (OSError, KeyError):
        pass
    return out


def replay_issue(row):
    """A logged episode as an issue (labelled REPLAY)."""
    room = row["room"]
    return fm.issue(
        "replay:" + room + ":" + row["closed_at"], "ac_waste_now", "high",
        "energy", "REPLAY -- AC on in an empty room: %s" % room,
        "Replay of a logged episode that ended %s (%s min, %s)"
        % (row["closed_at"], row["minutes"], row["how"]),
        "Switch the unit off", "Facilities",
        [fm.ev("AC seen running in the empty room", "%s min"
               % row["minutes"], "CAMERA", row["closed_at"]),
         fm.ev("How it ended", row["how"], "CAMERA", row["closed_at"])],
        ("high", "a camera reads the unit"), where={"room": room})


def _episodes(path=ALERTS):
    try:
        with open(path, encoding="utf-8") as fh:
            return list(csv.DictReader(fh))[-30:][::-1]
    except OSError:
        return []


def draft_html(e):
    d = e.get("draft") or {}
    if not d:
        return ""
    steps = "".join("<li>%s</li>" % _esc(s) for s in d.get("steps", []))
    basis = d.get("basis", "model")
    tag = "rules only" if basis == "rules only" else "drafted by the agent"
    return ("<div style='border:1px solid #1FA37A;border-radius:8px;"
            "padding:10px 14px;margin:6px 0'>"
            "<b>Draft work order</b> <small>(%s · %s · approval: %s · "
            "status: %s)</small><br><b>%s</b><ol>%s</ol>"
            "<small>Priority %s · owner %s%s</small>%s</div>"
            % (tag, _esc(d.get("at", "")), ir.level(e), e.get("status"),
               _esc(d.get("title", "")), steps, d.get("priority"),
               _esc(d.get("owner", "")),
               (" · safety: " + _esc(d["safety"])) if d.get("safety") else "",
               ("<p style='margin:8px 0 0'>%s</p>" % _esc(d["explanation"]))
               if d.get("explanation") else ""))


def _esc(s):
    import html
    return html.escape(str(s or ""))


def section(st, issues, df, now, unlocked, model=None):
    """The agent's section. unlocked: the management password given (only
    then Approve / Reject). model: fm_agent.claude_model() or None."""
    local = now.tz_convert("Asia/Karachi")
    at = local.strftime("%Y-%m-%d %H:%M")
    st.markdown("#### Facility agent")
    st.caption("It reads the issue, the room and its history, drafts a work "
               "order and asks for approval. It cannot approve, assign or "
               "switch anything: a named person decides, the camera checks. "
               + ("Model: %s." % getattr(model, "label", "on") if model else
                  "Model: off -- the rules' draft, labelled 'rules only'."))
    replay = st.toggle("Replay a logged episode (demo)", key="fma_replay")
    if replay:
        eps = _episodes()
        if not eps:
            st.info("No logged episodes in alerts_log.csv.")
            return
        pick = st.selectbox(
            "Episode", range(len(eps)), key="fma_ep",
            format_func=lambda n: "%s  %s  %s min  (%s)" % (
                eps[n]["closed_at"], eps[n]["room"], eps[n]["minutes"],
                eps[n]["how"]))
        issues = [replay_issue(eps[pick])]
        path = REPLAY_PATH
        st.warning("REPLAY -- a past episode, not live. Kept apart from the "
                   "real register.")
    else:
        issues = [i for i in issues
                  if i.get("category") in ag.ALLOWED_CATEGORIES]
        path = ir.PATH
        if not issues:
            st.caption("No issue for the agent now.")
            return
    titles = {i["key"]: i["title"] for i in issues}
    key = st.selectbox("Issue", list(titles), format_func=titles.get,
                       key="fma_issue") if len(titles) > 1 else list(titles)[0]
    reg = ir.load(path)
    ir.observe(reg, issues, at[:10])
    rooms = rooms_state(df, now)
    if replay:                       # the room as it was: AC on, empty
        room = (issues[0]["where"] or {}).get("room")
        rooms = dict(rooms, **{room: {"people": 0, "ac_on": 1,
                                      "minutes": None, "at": "replay"}})
    ctx = ag.context(issues, reg, rooms, history(), now=at)
    if st.button("Ask the agent", type="primary", key="fma_ask"):
        with st.spinner("The agent is working ..."):
            out = ag.run(ctx, key, model=model)
            if not out.get("drafted") and \
                    (reg["issues"].get(key) or {}).get("status") == "open":
                ag.rules_only(ctx, key, why="the model drafted nothing")
                out["basis"] = "rules only"
        ir.save(reg, path)
        if out.get("basis") == "rules only" and model is not None:
            st.info("The model gave no usable draft: the rules' draft is "
                    "used.")
    e = reg["issues"].get(key) or {}
    st.markdown(draft_html(e), unsafe_allow_html=True)
    if e.get("status") == "reviewed" and e.get("draft"):
        if not unlocked:
            st.caption("Approval needs the management password (Update an "
                       "issue, below).")
        else:
            with st.form("fma_decide", border=False, enter_to_submit=False):
                by = st.text_input("Your name, for the record", key="fma_by")
                who = st.text_input("Assign to", key="fma_who")
                note = st.text_input("Note", key="fma_note")
                c1, c2 = st.columns(2)
                yes = c1.form_submit_button("Approve", type="primary")
                no = c2.form_submit_button("Reject")
            if yes or no:
                try:
                    if yes:
                        if not who.strip():
                            raise ValueError("say who it is assigned to")
                        ag.approve(reg, key, by, who, note=note, at=at)
                    else:
                        ag.reject(reg, key, by, note=note, at=at)
                    ir.save(reg, path)
                    st.rerun()
                except ValueError as err:
                    st.error(str(err))
    if e.get("status") in ("assigned", "resolved"):
        st.caption("Work order %s, assigned to %s, due %s." % (
            e.get("wo"), e.get("assignee"), e.get("due")))
        if st.button("Check with the camera now", key="fma_check"):
            if replay:               # the replay ends as the log says
                rooms[room] = {"people": 0, "ac_on": 0, "minutes": 0,
                               "at": "replay, after"}
                ctx = ag.context(issues, reg, rooms, history(), now=at)
            res = ag.verify_now(ctx, key)
            ir.save(reg, path)
            if res:
                (st.success if res["held"] else st.warning)(res["why"])
    tl = ag.timeline(reg, key)
    if tl:
        with st.expander("Audit trail (%d steps)" % len(tl),
                         expanded=bool(e.get("draft"))):
            st.dataframe(pd.DataFrame(tl), hide_index=True,
                         use_container_width=True)
