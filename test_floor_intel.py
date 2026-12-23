"""3D Floor Intelligence (floor_intel.py, 3 Dec): floors, rooms, seats,
energy, recommendations, health, briefing and replay -- from made-up data,
no database, no cameras.

    python test_floor_intel.py
"""
import sys
from datetime import date, timedelta

import pandas as pd

import day_story as ds
import floor_intel as fi

FAILURES = []
WORK = (10.0, 20.0)


def check(label, got, want):
    ok = got == want
    print("%-4s %s%s" % ("OK" if ok else "FAIL", label,
                         "" if ok else "  -> got %r, wanted %r" % (got, want)))
    if not ok:
        FAILURES.append(label)


def minutes(spans, watched=True):
    out = [None] * 1440
    if watched:
        for i in range(600, 1200):
            out[i] = 0
    for a, b, n in spans:
        for i in range(int(a * 60), int(b * 60)):
            out[i] = n
    return out


PLACES = [
    {"name": "Office A", "x": 0, "z": 0, "w": 10, "d": 8, "level": 0},
    {"name": "Office B", "x": 12, "z": 0, "w": 8, "d": 6, "level": 0},
    {"name": "Basement Desks", "x": 0, "z": 0, "w": 12, "d": 9, "level": -1},
    {"name": "Lobby", "x": 0, "z": 10, "w": 6, "d": 3, "level": 0},
    {"name": "Entrance", "x": 0, "z": 20, "w": 9, "d": 9, "level": 0,
     "members": ["Gate", "Yard"]},
]
SPACES = [{"name": "A desks", "rooms": ["Office A"], "seats": 40},
          {"name": "B desks", "rooms": ["Office B"], "seats": 10},
          {"name": "Basement", "rooms": ["Basement Desks"], "seats": 30,
           "override": {"seats": 20}}]


def history(days=6):
    out = []
    d0 = date(2026, 11, 23)
    for k in range(days):
        d = d0 + timedelta(days=k)
        out.append((d, {
            "Office A": minutes([(10, 18, 6)]),     # 6 of 40: under-used
            "Office B": minutes([(10, 18, 10)]),    # 10 of 10: full
            "Basement Desks": minutes([(10, 18, 12)]),
            "Lobby": minutes([(9.5, 10.5, 3)]),
            "Gate": minutes([(10, 11, 2)]),
            "Yard": minutes([], watched=False)}))
    return out


def main():
    seats = fi.seats_by_room(SPACES)
    check("seats from the sheet, an override wins",
          (seats["Office A"]["seats"], seats["Basement Desks"]["seats"]),
          (40, 20))
    live = {"Office A": {"status": "occupied", "people": 5, "ac": "off"},
            "Office B": {"status": "empty", "people": 0, "ac": "on",
                         "units_on": 1},
            "Basement Desks": {"status": "unknown", "people": None},
            "Lobby": {"status": "empty", "people": 0},
            "Gate": {"status": "occupied", "people": 2}}
    ledgers = [(date(2026, 11, 30), [
        {"room": "Office B", "on_h": 8, "kwh": 10, "rs": 670, "peak_kwh": 0,
         "peak_rs": 0, "seen_waste_rs": 67, "measured_kwh": 10,
         "basis": "read"}], False),
        (date(2026, 12, 1), [
            {"room": "Office B", "on_h": 2, "kwh": 2.5, "rs": 170,
             "peak_kwh": 0, "peak_rs": 0, "seen_waste_rs": 0,
             "measured_kwh": 2.5, "basis": "read"}], True)]
    out = fi.build(PLACES, live, history(), seats, ledgers, WORK,
                   units={"Office B": (2, 2), "Office A": (3, 0)},
                   desks={"Office A": [[2.0, 1.0], [5.0, 4.0]]},
                   people_at={"Office A": [[2.3, 1.2]]})
    a, b, base = (out["rooms"][n] for n in ("Office A", "Office B",
                                             "Basement Desks"))
    check("room: live people and seats, occupied seats capped",
          (a["people"], a["seats"], a["occupied_seats"]), (5, 40, 5))
    check("room: history over the days watched",
          (a["hist"]["days"], a["hist"]["p80"], a["hist"]["busiest_h"]),
          (6, 6, 10))
    check("room: a room the cameras did not read is not watched, never empty",
          (base["status"], base["people"], base["occupied_seats"]),
          ("not watched", None, None))
    check("room: AC seen on in an empty room is waste now", b["waste_now"],
          True)
    check("room: AC from the ledger -- today and an average finished day",
          (b["energy"]["today"]["rs"], b["energy"]["week"]["rs"],
           b["energy"]["week"]["month_rs"]), (170, 670, 670 * 30))
    check("room: an area adds up its members' people",
          out["rooms"]["Entrance"]["people"], 2)
    check("desks: a desk with somebody at it is occupied, the other empty",
          [d[2] for d in a["desks"]], ["occupied", "empty"])
    check("desks: a room with no desk positions has none (never invented)",
          b["desks"], None)
    g = out["floors"]["0"]
    check("floor: rooms, seats, people now",
          (g["rooms"], g["seats"], g["people"]), (4, 50, 7))
    check("floor: seats needed from the desk rooms' busiest moment +15%",
          g["seats_needed"], 19)
    check("floor: AC units, read, seen on now",
          (g["ac_units"], g["ac_read"], g["ac_on_seen"]), (5, 2, 1))
    check("floor: rooms with AC running empty now", g["waste_now"],
          ["Office B"])
    bf = out["floors"]["-1"]
    check("basement: its seats not watched now are not called empty",
          (bf["unwatched_seats"], bf["empty_seats"]), (20, 0))
    kinds = {(r["room"] or r["floor"], r["kind"]) for r in out["recs"]}
    check("recs: an under-used room", ("Office A", "under-used") in kinds,
          True)
    room24 = dict(ledgers[0][1][0], room="Office A", basis="always")
    cold = fi.build(PLACES, live, history(), seats,
                    [(date(2026, 11, 30), [room24], False)], WORK)
    check("recs: a room cooled round the clock is never under-used",
          "Office A" in {r["room"] for r in cold["recs"]}, False)
    check("recs: a room at capacity", ("Office B", "near capacity") in kinds,
          True)
    check("recs: the ground floor has excess seats",
          ("Ground floor", "excess seats") in kinds, True)
    check("recs: each says its evidence and confidence",
          all(r["evidence"] and r["confidence"] in ("high", "medium", "low")
              for r in out["recs"]), True)
    h = out["health"]["0"]
    check("health: maintenance has no data, and says so",
          (h["maintenance"], "no maintenance records" in h["maintenance_note"]),
          (None, True))
    check("health: utilisation and data coverage are shown with how",
          (h["utilization"] is not None, h["data"]["value"]), (True, 100.0))
    check("health: energy from the camera-read rooms' waste share",
          h["energy"]["value"], 90.0)
    br = out["brief"]["0"]
    check("brief: people now, seats, under-used, waste -- from the figures",
          ("7 people" in br, "50 seats installed" in br, "Office A" in br,
           "Office B" in br), (True, True, True, True))
    check("brief: an unwatched place is said, not called empty",
          "not watched now" in out["brief"]["-1"], True)
    few = fi.build(PLACES, live, history(), seats, [], WORK,
                   desks={"Office A": [[1.0, 1.0]] * 10}, people_at={})
    ra = [r for r in few["recs"] if r["room"] == "Office A"][0]
    check("recs: cameras find 10 of 40 desks -- said, and confidence low",
          ("10 of its 40 desks" in ra["evidence"], ra["confidence"]),
          (True, "low"))
    check("brief: each sentence starts with a capital",
          ". desk" in out["brief"]["0"], False)
    pr = out["problems"]["0"]
    check("problems: AC running empty now is first, with what it cost on "
          "the days looked at, no month's guess",
          (pr[0]["rank"], "Office B" in pr[0]["title"], pr[0]["spent_rs"]
           == 67 * pr[0]["spent_days"], pr[0]["spent_days"] > 0),
          (1, True, True, True))
    check("problems: every one has evidence and an action",
          all(p["evidence"] and p["action"] for p in pr), True)
    check("problems: no rupees made up for a room nobody reads",
          [p["spent_rs"] for p in pr if "Office A" in p["title"]], [None])
    check("problems: the campus list ranks across floors",
          out["problems"]["campus"][0]["floor"], "Ground floor")
    import maintenance as mt
    reg = mt.register("140-H")
    check("maintenance register: every asset has its 3D ID, floor and type",
          all(r["asset_id"].startswith(r["room_id"]) and r["floor"] and
              r["asset_type"] for r in reg) and len(reg) > 50, True)
    check("  and no maintenance record is made up: all empty, 'not connected'",
          {(r["maintenance_status"], r["repair_history"], r["downtime_h"],
            r["maintenance_source"]) for r in reg},
          {(None, None, None, "not connected (Odoo)")})
    check("  asset IDs are unique", len({r["asset_id"] for r in reg}),
          len(reg))
    split = fi.seats_by_room([{"name": "Basement desks", "seats": 51,
                               "rooms": ["Basement A", "Basement B"]}])
    check("seats: 51 over two rooms adds up to 51, not 52",
          (split["Basement A"]["seats"] + split["Basement B"]["seats"],
           split["Basement A"]["shared"]), (51, True))
    sheet = fi.sheet_by_floor([
        {"campus": "140-H", "floor": "Ground floor", "seats": 40,
         "rooms": ["Office A"]},
        {"campus": "140-H", "floor": "Ground floor", "seats": 18, "rooms": []},
        {"campus": "141-C/D", "floor": "Ground floor", "seats": 99,
         "rooms": []}], "140-H")
    check("sheet: a floor's seats and those no camera sees",
          sheet, {0: {"seats": 58, "no_camera": 18}})
    stale = fi.build(PLACES, live, history(), seats, [], WORK, stale_min=42,
                     sheet=sheet)
    check("loop silent: nothing shown as live, every room not watched",
          (stale["rooms"]["Office A"]["status"],
           stale["floors"]["0"]["people"], stale["stale_min"]),
          ("not watched", None, 42))
    check("the floor carries the sheet's seats beside the watched rooms'",
          (stale["floors"]["0"]["sheet_seats"],
           stale["floors"]["0"]["seats_no_camera"],
           stale["floors"]["0"]["seats"]), (58, 18, 50))
    check("four days watched is too few for a suggestion",
          fi.build(PLACES, live, history(4), seats, [], WORK)["recs"], [])
    check("too few days: no recommendation",
          fi.build(PLACES, live, history(2), seats, [], WORK)["recs"], [])
    check("no history at all: figures unavailable, not zero",
          fi.build(PLACES, live, [], seats, [], WORK)["floors"]["0"]["peak"],
          None)

    # replay: the recorded state, every step; an unwatched step stays so
    start = pd.Timestamp("2026-12-01 00:00", tz="Asia/Karachi")
    ev = pd.DataFrame([
        {"timestamp": start + pd.Timedelta(hours=9), "room": "Office A",
         "status": "occupied", "people": 4, "ac_state": "on"},
        {"timestamp": start + pd.Timedelta(hours=12), "room": "Office A",
         "status": "empty", "people": 0, "ac_state": "on"},
        {"timestamp": start + pd.Timedelta(hours=13), "room": "Office A",
         "status": "empty", "people": 0, "ac_state": "off"}])
    rp = fi.replay([PLACES[0]], ev, None, start, ds, step_min=60)
    cells = rp["rooms"]["Office A"].split(";")
    check("replay: 24 hourly steps", len(rp["steps"]), 24)
    check("replay: 10:00 four people, AC on; 12:30 empty, AC on; 14:00 off",
          (cells[10], cells[12], cells[14]), ("o,4,1", "e,0,1", "e,0,0"))

    # 3 Dec (Shamroze: "3d full screen p aya kre"): a full-screen button --
    # the browser's own where it allows one, else the frame over the page
    import twin_rooms as trm
    html = trm.page({"rooms": [], "places": []}, 640, 420, js="/*js*/")
    js = open("twin_rooms.js", encoding="utf-8").read()
    check("3D: a full-screen button on the picture, its words hidden on a "
          "phone", ('id="fs"' in html, '.fs .fst{display:none}' in html,
                    "html.fsx #shell" in html), (True, True, True))
    check("3D: the browser's own full screen first, the frame laid over the "
          "page where there is none (an iPhone), Escape puts it back",
          ("shell.requestFullscreen" in js, "window.frameElement" in js,
           "e.key === 'Escape' && pseudo" in js, "fsBusy" in js),
          (True, True, True, True))
    print()
    if FAILURES:
        print("%d failed" % len(FAILURES))
        sys.exit(1)
    print("all passed")


if __name__ == "__main__":
    main()
