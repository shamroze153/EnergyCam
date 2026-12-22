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
    # 5 Dec: Shamroze put the cafe's stairs at the front middle on his
    # layout page, no longer over H Stairs (right); both stay stairs
    check("the cafe's stairs and the ground floor's are stairs on the plan",
          sorted(n for n in stairs if n in ("Cafe Stairs", "H Stairs")),
          ["Cafe Stairs", "H Stairs"])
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
    check("the 3D tab draws the plan, made real (the sketch only without "
          "it), its height by the browser", (
              "twin_real.page(data, h)" in dash,
              "twin_real.height_for(ua)" in dash,
              "twin(mode, height=680)" in dash), (True, True, True))
    import twin_real as tr
    iphone = ("Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) "
              "AppleWebKit/605.1.15 Mobile/15E148")
    android = ("Mozilla/5.0 (Linux; Android 14; SM-A546E) AppleWebKit/537.36 "
               "Chrome/120.0 Mobile Safari/537.36")
    laptop = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
              "Chrome/120.0 Safari/537.36")
    check("30 Nov: a phone gets the shorter 3D frame, a laptop the tall one, "
          "no header the tall one",
          [tr.height_for(u) for u in (iphone, android, laptop, "", None)],
          [tr.PHONE_HEIGHT, tr.PHONE_HEIGHT, tr.DESK_HEIGHT, tr.DESK_HEIGHT,
           tr.DESK_HEIGHT])
    # 30 Nov (Shamroze's FM-Twin of 141-C: "asli cheezen"): the Reception
    # and Board Room drawn as their cameras show them, assets with costs
    import pandas as pd
    import twin_rooms as trm
    t0 = pd.Timestamp("2026-11-30 00:00", tz="Asia/Karachi").tz_convert("UTC")
    ev_ = pd.DataFrame({"room": [trm.BOARD, trm.BOARD, trm.BOARD, "Other"],
                        "timestamp": [t0 - pd.Timedelta(hours=2),
                                      t0 + pd.Timedelta(hours=10),
                                      t0 + pd.Timedelta(hours=13),
                                      t0 + pd.Timedelta(hours=9)],
                        "status": ["empty", "occupied", "empty", "occupied"]})
    check("in use today: a status holds until the room's next change, from "
          "midnight (the row before it is the opening state)",
          (round(trm.occupied_hours(ev_, trm.BOARD, t0,
                                    t0 + pd.Timedelta(hours=20)), 2),
           round(trm.occupied_hours(ev_, trm.BOARD, t0,
                                    t0 + pd.Timedelta(hours=11)), 2),
           trm.occupied_hours(None, trm.BOARD, t0, t0)), (3.0, 1.0, 0.0))
    sc = trm.scene({trm.BOARD: {"people": 4, "status": "occupied",
                                "ac": "on"}},
                   {trm.BOARD: {"kwh": 10.0, "rs": 740.0, "on_h": 4.0,
                                "kw": 2.4}},
                   {trm.BOARD: 3.0}, now_h=19.0, tariff=74.0)
    by_ = {r["name"]: r for r in sc["rooms"]}
    b_ = {a["key"]: a for a in by_[trm.BOARD]["assets"]}
    check("the Board Room's AC takes the loop's reckoning; its TV 150 W for "
          "the 3 h in use; the coffee machine office hours (10 h by 19:00)",
          (b_["AC-01"]["rs"], round(b_["TV-01"]["kwh"], 2),
           round(b_["CF-01"]["kwh"], 2), b_["AC-01"]["id"]),
          (740.0, 0.45, 1.2, "140H-GF-14-AC-01"))
    r_ = {a["key"]: a for a in by_[trm.RECEPTION]["assets"]}
    check("no AC figures for a room: its AC assets have no rupees, never a "
          "guess; IDs never change", (r_["AC-01"]["rs"], r_["AC-03"]["id"],
                                      len(set(a["id"] for r in sc["rooms"]
                                              for a in r["assets"]))),
          (None, "140H-GF-13-AC-03", sum(len(r["assets"])
                                           for r in sc["rooms"])))
    import numpy as np
    import twin_colors as tc
    img = np.zeros((360, 640, 3), np.uint8)
    img[:120] = (200, 200, 200)                 # a light wall (BGR)
    img[120:280] = (40, 80, 200)                # a red-orange middle
    img[280:] = (60, 110, 150)                  # a brown floor
    c = tc.colours(img)
    names = {tc._norm(n): n for n in ("141 Room 3 (ground floor)", "AutoOS")}
    check("1 Dec: a room's colours from its frame (wall brought to its "
          "light, floor, a furniture colour), none from an infrared frame; "
          "a frame's file name finds its room despite brackets",
          (c["wall"], c["floor"][:3], len(c["furniture"]) >= 1,
           tc.colours(np.full((360, 640, 3), 120, np.uint8)),
           tc._room_of("141_Room_3__ground_floor__cd_xvr3_ch03.jpg", names),
           tc._room_of("AutoOS__dvr2_ch10.jpg", names)),
          ("#d7d7d7", "#a1", True, None, "141 Room 3 (ground floor)",
           "AutoOS"))
    c141 = trm.campus_141()
    check("1 Dec: 141-C/D's rooms as places, floors from their names, the "
          "gym never left out of the count but drawn as shapes only, IDs "
          "unique and stable", (len(c141) > 40, {r["level"] for r in c141}
                                >= {0, 1, 2}, len({r["id"] for r in c141})
                                == len(c141), trm._level_141(
                                    {"name": "141 Room 22 (2nd floor)"}),
                                trm._kind_141("141-C Cafe")[0],
                                trm._kind_141("141-D MR01 (2nd floor)")[0]),
          (True, True, True, 2, "cafe", "openoffice"))
    gen = [r for r in sc["rooms"] if r["kind"] == "generic"]
    check("1 Dec: every other place of the plan comes in plain, once, never "
          "one an area already holds (the entrance's four rooms)",
          (len(gen) > 0, len({r["id"] for r in sc["rooms"]})
           == len(sc["rooms"]), "Entry H" in [r["name"] for r in gen],
           all(r["assets"][0]["key"] == "LT-01" for r in gen)),
          (True, True, False, True))
    e_ = {a["key"]: a for a in by_[trm.ENTRANCE]["assets"]}
    check("the entrance: its four cameras' rooms; the turnstile round the "
          "clock (19 h by 19:00), the bollards after dark (6 h + 1 h)",
          (len([r for r in trm.ROOMS if r["name"] == trm.ENTRANCE][0]
               ["members"]), round(e_["TS-01"]["kwh"], 2),
           e_["LT-01"]["hours"], trm.night_hours(3.0),
           trm.basis_hours("all", 19.0, 2.0)),
          (4, 1.14, 7.0, 3.0, 19.0))
    pg = trm.page(sc, 640, 400, js="const D = __DATA__;")
    check("the page carries the data, the sizes, and no placeholder left",
          ("__" not in pg.replace("__rooms", ""), '"Board Room"' in pg
           or "Board Room" in pg, "640px" in pg, "400px" in pg),
          (True, True, True, True))
    check("the 3D tab opens on the rooms, the whole building a click away",
          ("trm.page(data, h, 400)" in dash, '"The whole building"' in dash,
           "show_twin(df, now, campus)" in dash), (True, True, True))
    js = open("twin_real.js", encoding="utf-8").read()
    check("30 Nov: a new pixel ratio draws again (a wiped canvas left blank on "
          "phones); the frame resizes with its box and redraws in sight",
          (js.count("R.setPixelRatio(basePR() * DR.scale); DR.lastAdj = now; "
                    "invalidate(300);"),
           "new ResizeObserver(resize).observe(wrap)" in js,
           "new IntersectionObserver(" in js), (2, True, True))
    rj = open("twin_rooms.js", encoding="utf-8").read()
    # 1 Dec ("3d bh max krdi effort real bnao"): people as figures (one merged
    # mesh each), soft contact shadows baked per room, and every office chair
    # with its back away from the desk (run(), the meeting table, the Board
    # Room and the data centre had theirs turned to it)
    check("1 Dec: figures, contact shadows, chairs facing their desks",
          ("import { mergeGeometries }" in rj, "bakeAO(r, groups[r.name])" in rj,
           "along ? (s > 0 ? 0 : Math.PI) : (s > 0 ? Math.PI / 2 : -Math.PI / 2)" in rj,
           "2.8 + s * 0.95, s < 0 ? Math.PI : 0" in rj,
           "c.userData.seatRy = ry + Math.PI" in rj),
          (True, True, True, True, True))
    # 1 Dec: "Whole building" frames 140-H at 0.95 x its diagonal (about 75 m),
    # beyond the old fixed 40 m zoom-out limit -- so the limit follows the
    # framing, and the near plane moves out from far off (no floor shimmer)
    import math
    rs_ = trm.campus_rooms("140-H")
    ext_ = 0.95 * math.hypot(
        max(r["x"] + r["w"] for r in rs_) - min(r["x"] for r in rs_),
        max(r["z"] + r["d"] for r in rs_) - min(r["z"] for r in rs_))
    check("1 Dec: the whole campus fits its framing; depth fitted from far off",
          ("ctl.maxDistance = Math.max(40" in rj, "cam.near = n" in rj,
           ext_ > 40), (True, True, True))
    # 1 Dec: a tapped asset's glow clears again, and a tap copies only the
    # old and the new selection's materials, once each
    check("1 Dec: the tap highlight clears; no material copied on every tap",
          ("o.userData.own" in rj, "if (!o.userData.base)" not in rj),
          (True, True))
    # 2 Dec (Shamroze: "cartoon type"): leaf clumps lumpy and shaded, palm
    # fronds that droop, a muted lawn; lighter geometry on phones; no plain
    # sphere of one green left outside
    check("2 Dec: foliage looks grown, not toy-like; lighter on phones",
          ("function clump(" in rj, "function frond(" in rj,
           "phone ? 1 : 2" in rj, "IcosahedronGeometry(0.45, 1), M.leaf" in rj,
           "'#4f8a3a'" in rj),
          (True, True, True, False, False))
    # 1 Dec: the hint fits a phone and says pinch / tap; the legend's colours
    # are acHalo's own
    check("1 Dec: phone words in the hint; the glow legend matches acHalo",
          ("pinch to zoom" in rj,
           all(c in pg for c in ("#2dd4bf", "#9aa4b1", "#f2b631")),
           all(c in rj for c in ("0x2dd4bf", "0x9aa4b1", "0xf2b631"))),
          (True, True, True))
    # 1 Dec: the entrance's plastic chairs are seats (no sitter through a
    # backrest on the opening view), and nobody sits on thin air
    check("1 Dec: sitters on their chairs, none floating",
          ("c.userData.seatRy = i + Math.PI" in rj, "[9.6, 1.2, true]" in rj,
           "[1.8, r.d - 0.7, true]" in rj), (True, False, False))
    # 1 Dec (Shamroze: "3d hang ... sab kuch bahut hang hota ... jab kuch
    # khule to show ho ke khul raha hai ... eye dalo"): a place built when
    # first shown; only the live views refresh, once a minute; a tab click
    # says "Opening ..."; the password box's own Show / Hide
    dash_ = "".join(open(f, encoding="utf-8").read()
                    for f in ("rooms_dashboard.py", "page_look.py"))
    check("1 Dec: the 3D builds a place when shown; live views alone "
          "refresh; a tab says it is opening; the door has Show / Hide",
          ("function buildRoom(r)" in rj and "buildVisible();" in rj,
           # (7 Dec: the address's ?view= counts too)
           "(st.session_state.get(\"view\") or st.query_params.get("
           "\"view\")) \\\n        in LIVE_VIEWS:" in dash_
           and "interval=30000" not in dash_,
           "_BOOT.markdown(opening_note(" in dash_,
           "door_eye_css(card)" in dash_
           and "input[aria-label='Password']" in dash_),
          (True, True, True, True))
    # 1 Dec (Shamroze, option A: "real lage, hang na ho"): the 3D's real CC0
    # materials are served from static/ and waited for a few seconds at most
    import os
    tex = [f for f in os.listdir(os.path.join("static", "tex"))]
    cfg_ = open(os.path.join(".streamlit", "config.toml"), encoding="utf-8").read()
    # (13 Dec: a phone gets the studio light too, from a 256-px copy under 200 KB)
    check("1 Dec: real materials served from static/tex (webp, phone-light), "
          "waited for at most a few seconds; a phone's studio light small",
          ("enableStaticServing = true" in cfg_,
           sum(f.endswith(".webp") for f in tex) >= 12,
           sum(os.path.getsize(os.path.join("static", "tex", f))
               for f in tex) < 6_000_000,
           "await useRealMaterials();" in rj and "phone ? 3500 : 2500" in rj,
           "phone ? 'art_studio_256.hdr'" in rj and "RGBELoader" in rj
           and os.path.getsize(os.path.join("static", "tex", "art_studio_256.hdr")) < 200_000),
          (True, True, True, True, True))
    import monitor_view as mv
    svg = mv.bars(["a", "b"], [[10.0, 0.4], [6.0, 0.0]], ["#111", "#222"],
                  ["t1", "t2"])
    check("1 Dec: a thin top part of a stacked bar draws no negative path",
          ("v--" in svg, svg.count("<path") + svg.count("<rect") >= 3),
          (False, True))
    # the builders run in the rooms loop near the top: a const they use made
    # further down would stop the whole page ("before initialization")
    loop_at = rj.index("for (const r of D.rooms)")
    check("1 Dec: the counted people's screens are on, and what the builders "
          "use is made before the rooms are built",
          ("const lit = Math.min(seatMons.length, seats.length, r.people || 0)" in rj,
           rj.index("const workMat") < loop_at, rj.index("const figMat") < loop_at),
          (True, True, True))


def check_real():
    """30 Nov (Shamroze, his 141-C viewer as the bar: "is se b zada real
    ... lag b na kre na hang"): doors, desks, the page."""
    print("-- the real-looking building: doors, desks, the page")
    import twin_plan as tp
    import twin_plan_view as tpv
    import twin_real as tr
    plan = tiny_plan()
    check("an office's door faces the lobby next to it",
          tp.door_side(plan["rooms"][0], plan["rooms"]), "right")
    alone = {"rooms": [{"id": "140H-CF-01", "name": "Cafe", "floor":
                        "Cafe floor", "kind": "cafe", "rect": [2, 2, 10, 6]},
                       {"id": "140H-CF-02", "name": "Wash", "floor":
                        "Cafe floor", "kind": "wash", "rect": [2, 9, 3, 1]}]}
    check("no lobby on the floor: the door faces the floor's middle",
          tp.door_side(alone["rooms"][0], alone["rooms"]), "back")
    d = tpv.scene_data(plan, desks={"Office": 12})
    by = {r["n"]: r for r in d["rooms"]}
    check("desks ride along; lobbies and the outside have no door",
          (by["Office"]["desks"], by["Office"]["door"], by["Lobby"]["door"],
           by["Street"]["door"], by["Cafe"]["desks"]),
          (12, "right", "", "", 0))
    real = tp.load()
    sc = tp.scene(real)
    doors = {r["n"]: r["door"] for r in sc["rooms"]}
    check("on 140-H's plan Marketing's door is on the corridor (its front)",
          doors.get("Marketing"), "front")
    html = tr.page(tpv.scene_data(plan, desks={"Office": 4}), 500)
    check("the page is whole: no placeholder, three.js r160 pinned by an "
          "import map, the data in",
          ("__" not in html.replace("__proto__", "").replace(
              "window.__twin", ""),
           '"three": "https://cdn.jsdelivr.net/npm/three@0.160.0/build/'
           'three.module.min.js"' in html, '"Office"' in html),
          (True, True, True))
    sneaky = tiny_plan()
    sneaky["rooms"][0]["name"] = "</script><img src=x>"
    check("a room's name cannot end the script",
          "</script><img" in tr.page(tpv.scene_data(sneaky)), False)
    check("no picture without the laptop's clouds: no photo, no JPEG "
          "inside, no image file",
          ('"photo"' in html, "/9j/" in html,
           any(w in html for w in (".jpg", ".png", "<img"))),
          (False, False, False))
    js = open(tr.JS, encoding="utf-8").read()
    check("light by design: quality levels, drawing on demand, shadows "
          "redrawn only on change, a lower resolution when slow",
          ("const QP = {" in js, "invalidate(" in js,
           "R.shadowMap.autoUpdate = false" in js, "DR.scale" in js),
          (True, True, True, True))
    check("the people are figures, never a face or a name",
          ("CapsuleGeometry" in js, "r.n.length" in js, "employee" in js),
          (True, True, False))


def check_depth():
    """30 Nov (Shamroze: "camera me depth arahe wese hi aik dam shape ...
    color b ... gta se zaada real"): each room's look from its own camera
    (twin_depth) -- never a picture with a person, never off this laptop."""
    print("-- the real look: clouds from the cameras, this laptop only")
    import os
    import shutil
    import tempfile
    import numpy as np
    import twin_depth as td
    import twin_plan_view as tpv
    check("a kept frame's name, as the loop writes it",
          (td.frame_name("Marketing", "dvr2", 3),
           td.frame_name("141 Room 27 (2nd floor)", "cd_xvr1", 7)),
          ("Marketing__dvr2_ch03.jpg",
           "141_Room_27__2nd_floor___cd_xvr1_ch07.jpg"))
    grey = np.full((90, 160, 3), 120, np.uint8)
    colour = grey.copy()
    colour[..., 2] = 200
    check("infrared grey is not used; a daylight picture is",
          (td.is_colour(grey), td.is_colour(colour)), (False, True))
    frames = [("0213", "a"), ("1430", "b"), ("0747", "c"), ("0602", "d")]
    check("morning frames first, earliest first",
          [p for _, p in td.candidates(frames)], ["d", "c", "a", "b"])
    pics = {"d": colour, "c": colour.copy(), "a": grey, "b": colour.copy()}
    got = td.pick(frames, pics.get,
                  lambda img: 2 if img is pics["d"] else 0)
    check("a frame with a person is never used: the next empty one",
          got[:2] if got else None, ("0747", "c"))
    check("nobody-free frames none: no cloud",
          td.pick(frames, pics.get, lambda img: 1), None)
    # a floor seen from 2 m, looking 30 degrees down: found again
    h, w, hfov, H, th = 180, 320, 100.0, 2.0, np.radians(30)
    f = (w / 2.0) / np.tan(np.radians(hfov / 2.0))
    ys, xs = np.mgrid[0:h, 0:w]
    d = np.stack([(xs - w / 2.0) / f, (ys - h / 2.0) / f, np.ones((h, w))],
                 -1)
    up = np.array([0, -np.cos(th), -np.sin(th)])
    t = d.dot(up)
    depth = np.where(t < -1e-3, -H / np.minimum(t, -1e-3), 8.0)
    depth = np.minimum(depth, 8.0)
    pts, rgb, meta = td.cloud(np.zeros((h, w, 3), np.uint8), depth, hfov,
                              step=2)
    check("the camera's height (2 m) and tilt (30 deg) over a known floor "
          "found again, and so drawn",
          (abs(meta["camera_height_raw"] - 2.0) <= 0.05,
           abs(meta["tilt_deg"] - 30) <= 1.0, meta["ok"]), (True, True, True))
    check("the floor at 0 m once scaled to a ceiling camera's height",
          abs(float(np.median(pts[:, 2]))) <= 0.05, True)
    check("a floor not found is not drawn",
          (td.sane(0.1, 30), td.sane(2.5, 85), td.sane(2.5, 35)),
          (False, False, True))
    p = td.pack(pts, rgb, "Room", "dvr9.1", 12.0)
    back, cols = td.unpack(p)
    check("packed to the centimetre", (p["n"], len(back),
                                       float(np.abs(back - pts).max()) <
                                       0.006), (len(pts), len(pts), True))
    grid = meta["grid"]
    check("the 3D photo's grid: the camera's shape, the camera at 2.7 m",
          (grid.shape, round(float(meta["camera"][2]), 1)),
          ((td.GRID[1], td.GRID[0], 3), td.MOUNT))
    ph = td.pack(pts, rgb, "Room", "dvr9.1", 12.0, grid, meta["camera"],
                 np.frombuffer(b"\xff\xd8 not really a jpeg", np.uint8))
    check("a 3D photo only with its grid and picture",
          (("photo" in p, "g" in p), ("photo" in ph, ph["gw"], ph["gh"],
                                      ph["eye"][2])),
          ((False, False), (True, td.GRID[0], td.GRID[1], 270)))
    flat = np.full((h, w), 3.0)
    _, _, guess = td.cloud(np.zeros((h, w, 3), np.uint8), flat, hfov)
    check("no floor found (a flat wall): not placed as found, a guessed "
          "pose kept for the photo", (guess["ok"], guess["grid"].shape[2]),
          (False, 3))
    # frames/twin/: the widest camera of a room, a failed one left out
    folder = tempfile.mkdtemp()
    try:
        for name, room, across, ok in (("a", "Room", 4.0, True),
                                       ("b", "Room", 6.0, True),
                                       ("c", "Room", 9.0, False),
                                       ("d", "Hall", 3.0, True)):
            np.savez_compressed(os.path.join(folder, name + ".npz"),
                                pts=pts[:10], rgb=rgb[:10],
                                meta=json.dumps({"room": room, "camera": name,
                                                 "across_m": across,
                                                 "deep_m": 2.0, "ok": ok}))
        got = td.clouds(folder)
        check("each room's widest sane camera",
              {k: v["cam"] for k, v in got.items()},
              {"Room": "b", "Hall": "d"})
        check("rooms asked for only", sorted(td.clouds(folder, {"Hall"})),
              ["Hall"])
    finally:
        shutil.rmtree(folder)
    data = tpv.scene_data(tiny_plan(), clouds={"Office": dict(p, room=
                                                              "Office"),
                                               "Gone": dict(p, room="Gone")})
    check("a cloud rides along only for a room on the plan",
          [c["room"] for c in data["clouds"]], ["Office"])
    check("without clouds (the hosted page), none",
          tpv.scene_data(tiny_plan())["clouds"], [])
    check("the clouds stay under frames/ (git-ignored), the model under "
          "models/", (td.OUT.replace("\\", "/").startswith("frames/"),
                      td.MODEL_DIR.replace("\\", "/").startswith("models/"),
                      "frames/" in open(".gitignore").read(),
                      "models/" in open(".gitignore").read()),
          (True, True, True, True))
    dash = open("rooms_dashboard.py", encoding="utf-8").read()
    check("the dashboard reads clouds only where progress.yaml is, through "
          "twin_look (numpy only), never twin_depth (the model)",
          ("if not os.path.exists(progress_data.CONFIG) or \\\n"
           "            not os.path.isdir(twin_look.OUT)" in dash,
           "import twin_depth" in dash), (True, False))


def check_seats():
    """30 Nov ("Haan, karo": each camera joined to the plan, the people at
    their real seats): twin_look.fit/homography, twin_seats."""
    print("-- the cameras on the plan: people and desks where they are")
    import os
    import shutil
    import tempfile
    from datetime import datetime
    import numpy as np
    import twin_look as tl
    import twin_seats as ts
    src = [(0, 0), (1, 0), (1, 1), (0, 1), (0.5, 0.3)]
    H = np.array([[4.0, 0.5, 1.0], [0.2, 3.0, 2.0], [0.01, 0.2, 1.0]])
    dst = tl.apply(H, src)
    back = tl.apply(tl.homography(src, dst), src)
    check("a homography found from points gives them back",
          float(np.abs(back - dst).max()) < 1e-6, True)
    check("a point behind the camera is no point",
          bool(np.isnan(tl.apply([[1, 0, 0], [0, 1, 0], [0, 0, -1]],
                                 [(0.2, 0.2)])).all()), True)
    # the fit: a 4 x 2 m cloud into a 4 x 8 m room turns a quarter
    A, f = tl.fit([0, 0, 400, 200], [10, 20, 4, 8])
    corners = tl.apply(A, [(0, 0), (4, 0), (0, 2), (4, 2)])
    check("a cloud laid into its room: turned, inside the walls, as the "
          "page lays it", (f["turn"], bool((corners[:, 0] >= 10 - 1e-9).all()
                                            and (corners[:, 0] <= 14 + 1e-9)
                                            .all() and (corners[:, 1] >= 20 -
                                                        1e-9).all() and
                                            (corners[:, 1] <= 28 + 1e-9)
                                            .all())), (True, True))
    js = open("twin_real.js", encoding="utf-8").read()
    check("the page lays clouds by the same rule (0.3x-1.8x, a quarter turn "
          "past 1.15x)", ("s1 > s0 * 1.15" in js and
                          "Math.max(0.3, Math.min(1.8, turn ? s1 : s0))"
                          in js), True)
    plan = {"rooms": [{"name": "Office", "rect": [0, 0, 10, 8]},
                      {"name": "Hall", "rect": [12, 0, 6, 6]}]}
    # a camera whose picture is the room's floor, stretched: x/w -> 10x,
    # y/h -> 8y
    maps = {"dvr9.1": {"room": "Office", "ok": True,
                       "h": [[10, 0, 0], [0, 8, 0], [0, 0, 1]]},
            "dvr9.2": {"room": "Hall", "ok": False,
                       "h": [[6, 0, 12], [0, 6, 0], [0, 0, 1]]}}
    folder = tempfile.mkdtemp()
    try:
        path = os.path.join(folder, "2026-11-30.csv")
        with open(path, "w", encoding="utf-8") as fh:
            fh.write("time,room,recorder,channel,cx,cy,w,h,score,frame_w,"
                     "frame_h\n"
                     "10:00:00,Office,dvr9,1,100,100,20,40,0.9,200,100\n"
                     "10:05:00,Office,dvr9,1,50,30,20,40,0.9,200,100\n"
                     "10:05:00,Office,dvr9,1,180,60,20,40,0.9,200,100\n"
                     "10:05:00,Hall,dvr9,2,100,20,20,40,0.9,200,100\n"
                     "08:00:00,Gone,dvr9,3,100,50,20,40,0.9,200,100\n")
        now = datetime(2026, 11, 30, 10, 20, tzinfo=ts.PKT)
        passes = ts.last_pass(path, now, 30)
        check("each camera's latest pass, and only if fresh",
              {k: len(v) for k, v in passes.items()},
              {"dvr9.1": 2, "dvr9.2": 1})
        got = ts.positions(passes, maps, plan)
        check("the people at their feet, held inside the walls",
              (got["Office"], got["Hall"]),
              ([[2.5, 4.0], [9.0, 6.4]], [[15.0, 2.4]]))
        check("a point landing far outside its room is dropped",
              ts.place([(3.0, 3.0)], "dvr9.1", maps,
                       {"Office": [0, 0, 10, 8]}), [])
        check("nothing fresh, nobody placed",
              ts.last_pass(path, datetime(2026, 11, 30, 12, 0,
                                          tzinfo=ts.PKT), 30), {})
        text = ts.dump(maps)
        open(os.path.join(folder, "c.yaml"), "w").write(text)
        back = ts.load(os.path.join(folder, "c.yaml"))
        check("twin_cameras.yaml: numbers only, read back as written",
              (back["dvr9.1"]["h"], back["dvr9.2"]["ok"],
               back["dvr9.1"]["source"], "jpg" in text), (
                  maps["dvr9.1"]["h"], False, "depth", False))
    finally:
        shutil.rmtree(folder)
    real = ts.load()
    check("twin_cameras.yaml: every camera on a room of the plan",
          sorted({m["room"] for m in real.values()} - {
              r["name"] for r in __import__("twin_plan").load()["rooms"]}),
          [])
    dash = open("rooms_dashboard.py", encoding="utf-8").read()
    check("the people's places are read on this laptop only",
          "if not os.path.exists(progress_data.CONFIG):\n        return {}"
          in dash, True)


def check_money_compare():
    # 3 Dec: today against yesterday like for like -- yesterday up to the
    # same clock, and an hour's cost of camera-read units on both sides
    led = [{"room": "A", "rs": 300.0, "seen_waste_rs": 40.0,
            "hourly_read": [0.0] * 10 + [120.0] + [0.0] * 13},
           {"room": "B", "rs": 900.0, "seen_waste_rs": 0.0,
            "hourly_read": [0.0] * 24}]            # an assumed room
    tot = {"rs": 1200.0, "seen_waste_rs": 40.0}
    m = mv.money_compare(tot, dict(tot), led, [1.2], 100.0, 10)
    check("money: equal days to the same clock are 0%, never '92% less'",
          m["vs_yday"], 0.0)
    check("money: the hour's cost is the read units' on both sides",
          (m["cost_now"], m["cost_yday"]), (120.0, 120.0))
    more = led + [{"room": "C", "rs": 500.0, "hourly_read": [0.0] * 24}]
    check("money: an assumed or always-on room yesterday changes nothing",
          mv.money_compare(tot, dict(tot), more, [1.2], 100.0, 10)["cost_yday"],
          120.0)
    early = mv.money_compare(tot, {"rs": 0.0}, led, [], 100.0, 0)
    check("money: just after midnight there is no percent",
          (early["vs_yday"], early["cost_now"]), (None, None))
    check("money: yesterday's waste is the seen waste to the same clock",
          mv.money_compare(tot, {"rs": 1.0, "seen_waste_rs": 7.0}, led, [],
                           100.0, 10)["waste_y"], 7.0)


def check_patterns():
    w = {"days": 10, "weeks": 2.0,
         "campus": {"name": "", "people": 10, "by_day": [.9, .8, .9, .8, .5],
                    "days_week": 4.0, "in_by": .7},
         "depts": [{"name": "Sales", "people": 5,
                    "by_day": [1.0, 1.0, 1.0, 1.0, 0.0], "days_week": 4.0,
                    "in_by": .8}]}
    html = mv.patterns({"patterns": w})
    check("patterns: the busiest and the quietest weekday",
          ("Busiest: <b>Monday</b>" in html, "quietest: <b>Friday</b>" in html),
          (True, True))
    check("patterns: teams and their shares, never a person",
          ("Sales" in html, "100%" in html, "no one person" in html),
          (True, True, True))
    check("patterns: nothing to draw, nothing drawn",
          mv.patterns({"patterns": None}), "")


def main():
    check_money_compare()
    check_patterns()
    check_twin()
    check_rules()
    check_lab()
    check_work()
    check_page()
    check_plan()
    check_depth()
    check_real()
    check_seats()
    print()
    if FAILURES:
        print("%d failed: %s" % (len(FAILURES), ", ".join(FAILURES)))
        sys.exit(1)
    print("all passed")


if __name__ == "__main__":
    main()
