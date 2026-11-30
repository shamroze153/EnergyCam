"""Management Preview (management_view.py): every panel drawn from plain
values, the twin laid out from real rooms, the discoveries' rules, and the
brief's rules kept -- no invented temperature, no individual ranking, no
camera picture.

    python test_management.py
"""
import json
import re
import sys

import management_view as mv

FAILURES = []


def check(name, got, want):
    ok = got == want
    print("%s  %s" % ("OK  " if ok else "FAIL", name))
    if not ok:
        print("      got:  %r\n      want: %r" % (got, want))
        FAILURES.append(name)


def rooms():
    return [
        {"name": "140-H DL Department", "short": "DL Department",
         "floor": "Ground floor", "zone": "H offices", "status": "occupied",
         "people": 12, "waste": False, "ac_state": "on", "units": 2,
         "desks": 20, "q": "?room=DL"},
        {"name": "140-H Meeting Room", "short": "Meeting Room",
         "floor": "Ground floor", "zone": "Offices", "status": "empty",
         "people": 0, "waste": True, "ac_state": "on", "units": 1,
         "desks": 0, "q": "?room=MR", "since": "empty 45 min"},
        {"name": "140-H Server Room", "short": "Server Room",
         "floor": "First floor", "zone": "Server rooms", "status": "unknown",
         "people": 0, "waste": False, "ac_state": None, "units": 1,
         "desks": 0, "q": "?room=SR"},
        {"name": "140-H Parking", "short": "Parking", "floor": "Ground floor",
         "zone": "H perimeter", "status": "occupied", "people": 3,
         "waste": False, "ac_state": None, "units": 0, "desks": 0, "q": ""},
        {"name": "141 Gym", "short": "Gym", "floor": "First floor",
         "zone": "Cafe & common", "status": "unknown", "people": 0,
         "waste": False, "ac_state": None, "units": 1, "desks": 0,
         "private": True, "q": ""},
    ]


def check_twin():
    print("-- the twin: real rooms on their floors, outdoors left out")
    t = mv.twin_payload(rooms())
    names = [r["name"] for f in t["floors"] for r in f["rooms"]]
    check("every indoor room drawn; the car park is not",
          (len(names), any("Parking" in n for n in names)), (4, False))
    by = {r["name"]: r for f in t["floors"] for r in f["rooms"]}
    check("states: occupied, AC-on-empty, not answering, private",
          (by["140-H DL Department"]["status"],
           by["140-H Meeting Room"]["status"],
           by["140-H Server Room"]["status"], by["141 Gym"]["status"]),
          ("occupied", "waste", "unknown", "private"))
    check("the AC-on-empty room carries the red callout",
          (by["140-H Meeting Room"]["call"]["title"],
           by["140-H Meeting Room"]["call"]["good"]), ("AC ON", False))
    check("busy desks never more than the desks",
          by["140-H DL Department"]["busy"], 12)
    check("it opens on the floor with the AC-on-empty room", t["start"],
          "Ground floor")
    rs = [r for f in t["floors"] for r in f["rooms"]]
    overlap = any(a is not b and a["floor"] == b["floor"]
                  and a["x"] < b["x"] + b["w"] and b["x"] < a["x"] + a["w"]
                  and a["z"] < b["z"] + b["d"] and b["z"] < a["z"] + a["d"]
                  for a in rs for b in rs)
    check("no two rooms on one floor overlap", overlap, False)
    check("the schematic says it is not the architect's plan",
          "not the architect" in t["note"], True)
    doc = mv.twin_doc({"twin": t}, 480)
    check("the 3D page: three.js and its controls from fixed versions, "
          "the data inline",
          ("three.js/r128/three.min.js" in doc,
           "three@0.128.0/examples/js/controls/OrbitControls.js" in doc,
           "__DATA__" in doc, json.dumps(t["start"]) in doc),
          (True, True, False, True))


def check_rules():
    print("-- the discoveries: explainable rules, strongest first")
    live = [{"room": "140-H Meeting Room", "waste": True, "kw": 1.5,
             "counted": 1, "since": "empty 45 min"},
            {"room": "140-H DL Department", "waste": False, "kw": 3.0,
             "counted": 2}]
    ledger = [{"room": "140-H Meeting Room", "waste_rs": 640.0,
               "empty_on_h": 3.5},
              {"room": "140-H Cafe", "waste_rs": 40.0, "empty_on_h": 0.5}]
    hourly = [[0, 0]] * 13 + [[120, 90], [100, 80]] + [[50, 0]] * 9
    ds = mv.discover(live, ledger, hourly, ["141 Room 9"], 67.0,
                     lambda r: "?room=" + r, {"140-H Meeting Room": 1})
    check("AC-on-empty now first, then today's empty cooling, the hours, "
          "the silent camera",
          [d["kind"] for d in ds], ["waste_now", "waste_today", "hours",
                                    "gap"])
    check("a room under Rs 100 of empty cooling is not a discovery",
          any("Cafe" in d["title"] for d in ds), False)
    check("each one says its evidence and confidence",
          all(d["evidence"] and d["confidence"] for d in ds), True)
    check("an unread unit's money is low confidence",
          mv.discover([], [{"room": "X", "waste_rs": 300, "empty_on_h": 2}],
                      [], [], 67, str, {})[0]["confidence"].startswith("low"),
          True)
    check("the empty-cooling hours joined: 1 pm to 3 pm", mv._waste_spans(
        hourly)[0][:2], (13, 15))
    rows = mv.room_rows(rooms(), lambda r: "?room=" + r)
    check("the room table: wasted cooling first, private hours left out",
          ([r["kind"] for r in rows][0], any("Gym" in r["room"]
                                             for r in rows)),
          ("waste", False))


def check_lab():
    print("-- the experiment lab: a pilot per room discovery, measured fairly")
    ds = mv.discover([{"room": "140-H Meeting Room", "waste": True,
                       "kw": 1.5, "counted": 1}], [], [], [], 67.0, str, {})
    history = {"140-H Meeting Room": [300, 280, 320],
               "140-H Board Room": [290, 310, 300],
               "140-H Cafe": [50, 40, 60]}
    zones = {"140-H Meeting Room": "Offices", "140-H Board Room": "Offices",
             "140-H Cafe": "Cafe"}
    plans = mv.experiment_plans(ds, history, zones, "Mon 30 Nov")
    x = plans[0]
    check("the room, its baseline, the nearest comparable room as control",
          (x["room"], round(x["base"]), x["control"]),
          ("140-H Meeting Room", 300, "140-H Board Room"))
    page = mv.lab({"plans": plans})
    check("hypothesis, guardrails, nothing switched automatically, no "
          "stray %", ("Hypothesis" in page, "Guardrails" in page,
                      "Nothing is switched automatically" in page,
                      "%%" in page), (True, True, True, False))
    check("no room discovery, no pilot -- said so",
          "No room has cooled empty" in mv.lab({"plans": []}), True)


def check_work():
    print("-- work patterns: team-level shares, no one ranked")
    hist = [{"day": "2026-11-26", "in_min": 480, "desk_min": 300,
             "computer_min": 200, "phone_min": 30, "talking_min": 10}]
    people = [{"role": "Engineer, Technology, X", "history": hist}] * 6 + [
        {"role": "Analyst, Finance, X", "history": hist}] * 2
    w = mv.work_payload(people)
    check("shares add to 100 and the desk share is the desk's",
          (round(sum(v for _, v, _ in w["shares"])), round(w["at_desk"])),
          (100, 62))
    check("departments with 5+ measured only",
          [t[0] for t in mv.team_rows(people)], ["Technology"])
    check("nobody read: no pattern", mv.work_payload([]), None)


def check_page():
    print("-- the page: every panel drawn, nothing made up")
    t = mv.twin_payload(rooms())
    p = {"campus": "140-H", "live": True, "live_text": "live",
         "when": "Fri, Nov 27, 2026\n9:00 PM",
         "campuses": [{"name": "140-H", "on": True, "url": "?a"},
                      {"name": "141-C/D", "on": False, "url": "?b"}],
         "nav": [{"label": "Dashboard", "icon": "home", "on": True,
                  "url": "#"}],
         "kpis": [{"icon": "people", "colour": "#60a5fa", "label": "People",
                   "value": "120", "spark": [1, 2, 3], "note": "now"}],
         "twin": t,
         "work": dict(mv.work_payload([{"role": "a, b", "history": [
             {"day": "2026-11-26", "in_min": 400, "desk_min": 200}]}] * 3),
             day_label="Thu 26 Nov", curve=[1, 2, None, 4],
             curve_labels=[(0, "9am")], note="team-level"),
         "teams": [], "energy": {"today": [1, None], "yday": [1, 2],
                                 "now_hour": 0, "vs_yday": -10.0,
                                 "diff_rs": -50.0, "note": "estimated"},
         "ac": {"efficient": 80.0, "on": "3", "readable": 5, "all_units": 9,
                "waste_rooms": 1, "note": "ring"},
         "discoveries": [], "rooms_table": mv.room_rows(rooms(), str),
         "savings": {"pairs": [("Today", 100.0, 80.0)], "note": "lower"},
         "trust": [(True, "The loop", "live"), (None, "Room temperature",
                                                "not measured")],
         "actions": [{"label": "Rooms", "icon": "camera", "colour": "#fff",
                      "url": "?c"}], "silent": [], "health_text": "ok"}
    page = "".join([mv.css(), mv.header(p), mv.nav(p), mv.kpis(p),
                    mv.twin_head(p), mv.work(p), mv.energy(p), mv.ac_panel(p),
                    mv.discoveries(p), mv.teams(p), mv.rooms_table(p),
                    mv.savings(p), mv.trust(p), mv.actions(p)])
    check("no 'None', no stray %, no camera picture",
          ("None" in re.sub(r"<style>.*?</style>", "", page, flags=re.S),
           "%%" in page, ".jpg" in page or "<img" in page),
          (False, False, False))
    check("temperature is said to be not measured, never a number",
          "Room temperature: not measured" in page, True)
    check("one <style> block, on its own (the Streamlit gotcha)",
          mv.css().count("<style>"), 1)
    check("the header without the campus links where the page draws its "
          "own switch", ("mp-camp" in mv.header(p), "mp-camp" in mv.header(
              p, pills=False)), (True, False))


def tiny_plan():
    return {"campus": "140-H", "floors": [
        {"name": "Ground floor", "outline": [0, 0, 20, 10]},
        {"name": "Cafe floor", "outline": [0, 0, 20, 10]}],
        "rooms": [
            {"id": "140H-GF-01", "name": "Office", "floor": "Ground floor",
             "kind": "office", "rect": [0, 0, 8, 6]},
            {"id": "140H-GF-02", "name": "Lobby", "floor": "Ground floor",
             "kind": "lobby", "rect": [8.5, 0, 5, 4]},
            {"id": "140H-GF-03", "name": "Street", "floor": "Ground floor",
             "kind": "outside", "rect": [0, -6, 20, 4], "out": True},
            {"id": "140H-CF-01", "name": "Cafe", "floor": "Cafe floor",
             "kind": "cafe", "rect": [2, 2, 10, 6], "source": "tape"}]}


def check_plan():
    """30 Nov (Shamroze: "140-H ka pora naksha bnado ... 3d tab me"): the
    plan twin -- every room a rect in metres with an ID that never
    changes, its live numbers, the 3D page."""
    print("-- the plan twin: rooms with fixed IDs, live, drawn from numbers")
    from datetime import datetime, timezone
    import building
    import twin_plan as tp
    import twin_plan_view as tpv
    names = ["Office", "Lobby", "Street", "Cafe"]
    check("a sound plan has no problems", tp.problems(tiny_plan(), names), [])
    bad = tiny_plan()
    bad["rooms"][1]["rect"] = [7, 0, 5, 4]           # into the office
    bad["rooms"][2]["id"] = "140H-GF-01"             # an ID twice
    bad["rooms"][3]["id"] = "140H-GF-09"             # not its floor's code
    bad["rooms"].append({"id": "140H-GF-04", "name": "Shed", "floor":
                         "Ground floor", "kind": "office",
                         "rect": [18, 8, 4, 4]})     # past the outline
    check("overlap, a repeated ID, a wrong floor code, a room outside the "
          "outline, a stranger and one left off are all said",
          sorted(tp.problems(bad, names + ["Gym"])), sorted([
              "id '140H-GF-01' is used twice",
              "room 'Cafe': id '140H-GF-09' is not of its floor 'Cafe floor'",
              "room 'Shed' is not a room in rooms.yaml",
              "room 'Shed' is outside its floor's outline",
              "room 'Gym' is not on the plan",
              "rooms 'Office' and 'Lobby' overlap"]))
    # the real plan: every 140-H room once, the IDs it was born with
    plan = tp.load()
    rooms = [r for r in building.campus_rooms(
        recorders={"nvr1", "nvr4", "dvr2", "xvr3"})
        if r != "XVR 3 unused channels"]
    check("twin_plan.yaml has every 140-H room once, and nothing wrong",
          tp.problems(plan, rooms), [])
    check("its floors, bottom to top", tp.floor_names(plan),
          ["Basement", "Ground floor", "First floor", "Cafe floor"])
    ids = {r["id"]: r["name"] for r in plan["rooms"]}
    check("an ID is never renumbered (a few, each floor)",
          [ids.get(k) for k in ("140H-B-02", "140H-GF-13", "140H-GF-27",
                                "140H-GF-15", "140H-1F-06", "140H-1F-08",
                                "140H-CF-06", "140H-CF-12")],
          ["Basement", "140-H Reception", "Marketing", "H Stairs", "Room 17",
           "Room 18", "Prompt Cafe", "Mosque"])
    stairs = {r["name"]: r["rect"] for r in plan["rooms"]
              if r["kind"] == "stairs"}
    check("the cafe's stairs stand over the ground floor's",
          stairs.get("Cafe Stairs"), stairs.get("H Stairs"))
    check("kinds: a lobby in 'Cafe & common' is a lobby; the mosque prays",
          (tp.kind_of("Lobby", "Cafe & common"), tp.kind_of("Mosque"),
           tp.kind_of("Entry H", "H entrance", {"outside": True}),
           tp.kind_of("Cafe Stairs", "", {"stairs": True})),
          ("lobby", "prayer", "outside", "stairs"))
    # live numbers
    at = datetime(2026, 11, 30, 8, 33, tzinfo=timezone.utc)
    latest = [{"room": "Office", "status": "occupied", "people": 4,
               "ac_state": "on", "ac_units_on": 2, "timestamp": at},
              {"room": "Lobby", "status": "empty", "people": float("nan"),
               "ac_state": "on", "ac_units_on": float("nan")},
              {"room": "Nowhere", "status": "occupied", "people": 9}]
    d = tp.scene(tiny_plan(), latest, {"Office": "visible", "Cafe": "hidden"})
    by = {r["n"]: r for r in d["rooms"]}
    check("people in, a time in Karachi, units on",
          (by["Office"]["st"], by["Office"]["p"], by["Office"]["u"],
           by["Office"]["since"], by["Office"]["seen"]),
          ("occupied", 4, 2, "13:33", "visible"))
    check("empty with its AC on is waste; a missing count is unknown",
          (by["Lobby"]["p"], by["Lobby"]["waste"], by["Lobby"]["u"]),
          (0, True, None))
    check("a room no row speaks of is not known; an AC no camera sees is "
          "not called off", (by["Cafe"]["st"], by["Cafe"]["p"],
                             by["Cafe"]["ac"], by["Cafe"]["seen"]),
          ("unknown", None, None, "hidden"))
    check("a room not on the plan is not drawn", "Nowhere" in by, False)
    check("outside is drawn open, floors by height, the source said",
          (by["Street"]["open"], by["Street"]["out"], by["Cafe"]["f"],
           by["Cafe"]["src"]), (True, True, 1, "tape"))
    check("the totals: indoor rooms, people, AC on, waste",
          tp.counts(d), {"rooms": 3, "occupied": 1, "people": 4, "ac_on": 2,
                         "waste": 1})
    # the page
    data = tpv.scene_data(tiny_plan(), latest, links={"Office": "?room=O"},
                          start="Cafe floor")
    html = tpv.page(data, "dark", 500)
    check("the page is whole: no placeholder left, three.js pinned, the "
          "room's link and the floor to open on",
          ("__" not in html.replace("__proto__", ""),
           "three@0.128.0" in html, '"?room=O"' in html,
           data["start"]), (True, True, True, "Cafe floor"))
    sneaky = tiny_plan()
    sneaky["rooms"][0]["name"] = "</script><b>"
    check("a room's name cannot end the script",
          "</script><b>" in tpv.page(tpv.scene_data(sneaky), "light"), False)
    check("no picture in it: drawn from numbers alone",
          any(w in html for w in (".jpg", ".png", "data:image", "<img")),
          False)
    # the draft: rooms pushed apart, never on top of each other
    rects = [[0, 0, 6, 4], [1, 1, 6, 4], [2, 2, 3, 3], [10, 0, 2, 2]]
    tp.home(tp.settle(rects, {3}, (0, 0, 20, 10)),
            [(0, 0), (1, 1), (2, 2), (10, 0)], {3}, (0, 0, 20, 10))
    check("settled: no two rects share floor, the fixed one never moved",
          (max(tp.overlap(a, b) for i, a in enumerate(rects)
               for b in rects[i + 1:]), rects[3]), (0.0, [10, 0, 2, 2]))
    b = {"campus": "140-H", "floors": ["Ground floor"], "places": {
        "Desk Room": {"floor": "Ground floor", "at": [4, 4]},
        "Meeting Room": {"floor": "Ground floor", "at": [4.2, 4.1]},
        "H Street": {"floor": "Ground floor", "at": [3, 0.5],
                     "outside": True}}}
    p = tp.draft(b, {}, {"Desk Room": 20})
    check("a draft: IDs front to back, no problems, the street outside",
          ([r["id"] for r in p["rooms"]], tp.problems(p, list(b["places"])),
           [r["name"] for r in p["rooms"] if r.get("out")]),
          (["140H-GF-01", "140H-GF-02", "140H-GF-03"], [], ["H Street"]))
    dash = open("rooms_dashboard.py", encoding="utf-8").read()
    check("the 3D tab draws the plan (the sketch only without it)",
          ("twin_plan_view.page(data, mode, 680)" in dash,
           "twin(mode, height=680)" in dash), (True, True))


def main():
    check_twin()
    check_rules()
    check_lab()
    check_work()
    check_page()
    check_plan()
    print()
    if FAILURES:
        print("%d failed: %s" % (len(FAILURES), ", ".join(FAILURES)))
        sys.exit(1)
    print("all passed")


if __name__ == "__main__":
    main()
