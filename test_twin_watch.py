"""Check the 3D's quick look (twin_watch.py) and its live layer.

    python test_twin_watch.py
"""
import json
import os
import sys
import tempfile
import time
from types import SimpleNamespace

import twin_rooms as trm
import twin_watch as tw

FAILURES = []


def check(label, got, want):
    ok = got == want
    print("%-4s %s%s" % ("OK" if ok else "FAIL", label,
                         "" if ok else "  -> got %r, wanted %r" % (got, want)))
    if not ok:
        FAILURES.append(label)


def room(name, *keys):
    return SimpleNamespace(name=name, cameras=[(k.split(".")[0],
                                                int(k.split(".")[1]))
                                               for k in keys],
                           private=None, stream=None)


SPECS = [{"name": "Street", "kind": "generic"},
         {"name": "AutoOS", "kind": "openoffice"},
         {"name": "Entrance", "kind": "entrance",
          "members": ["Reception", "Lobby"]},
         {"name": "Nowhere", "kind": "lounge"}]
ROOMS = [room("AutoOS", "dvr2.10", "dvr2.11"), room("Reception", "nvr1.11"),
         room("Lobby", "nvr1.22", "nvr1.11"), room("Street", "nvr4.30")]


def main():
    real = trm.campus_rooms
    trm.campus_rooms = lambda campus: SPECS
    try:
        plist = tw.places(ROOMS, "140-H")
    finally:
        trm.campus_rooms = real
    check("a 3D place is read where its loop rooms have cameras",
          [p["name"] for p in plist], ["Street", "AutoOS", "Entrance"])
    check("an area keeps each of its rooms' cameras",
          plist[2]["rooms"], {"Reception": ["nvr1.11"],
                              "Lobby": ["nvr1.22", "nvr1.11"]})
    todo = tw.targets(ROOMS, plist)
    check("each camera once, the offices before the street",
          ["%s.%d" % t[2] for t in todo],
          ["dvr2.10", "dvr2.11", "nvr1.11", "nvr1.22", "nvr4.30"])
    check("the street is marked to be read every third round",
          [t[3] for t in todo], [False, False, False, False, True])

    check("a person's feet: the middle of the box's bottom, as fractions",
          tw.feet([(100, 50, 300, 400, 0.9)], (800, 1000, 3)), [[0.2, 0.5]])
    check("no picture size, no feet", tw.feet([(1, 2, 3, 4)], None), [])

    now = 1000.0
    rd = {"dvr2.10": {"t": 990, "n": 2, "feet": []},
          "dvr2.11": {"t": 995, "n": 3, "feet": []},
          "nvr1.11": {"t": 980, "n": 1, "feet": []},
          "nvr1.22": {"t": 985, "n": 4, "feet": []}}
    agg = tw.aggregate(rd, plist, {}, {}, now)
    check("a room is its busiest camera (as the pass counts it)",
          agg["AutoOS"]["n"], 3)
    # 21 Dec: only somebody another room counts in sight -- none of this
    # room's own, and still not an empty room
    rd2 = dict(rd, **{"dvr2.10": {"t": 990, "n": 0, "feet": [], "any": True},
                      "dvr2.11": {"t": 995, "n": 0, "feet": []}})
    check("a room with only its neighbour's people in sight is not empty",
          tw.aggregate(rd2, plist, {}, {}, now)["AutoOS"]["n"], 1)
    check("an area is its rooms summed (1 + max(4, 1))",
          agg["Entrance"]["n"], 5)
    check("the area's time is its oldest look", agg["Entrance"]["ts"], 980.0)
    check("a place with a camera not read is left to the pass",
          "Street" in agg, False)
    rd["dvr2.11"]["t"] = now - tw.STALE - 1
    check("a look older than STALE is still kept (the pass may be older)",
          "AutoOS" in tw.aggregate(rd, plist, {}, {}, now), True)
    rd["dvr2.11"]["t"] = now - tw.KEEP - 1
    check("a look older than KEEP is not live",
          "AutoOS" in tw.aggregate(rd, plist, {}, {}, now), False)
    rd["dvr2.11"]["t"] = 995

    data = tw.payload(agg, now)
    with tempfile.TemporaryDirectory() as d:
        path = os.path.join(d, "twin_live.json")
        check("the file is written whole", tw.write(data, path), True)
        got = tw.read(path, now=now + 10)
        check("read back, each place with its age",
              (got["places"]["AutoOS"]["age"],
               got["places"]["Entrance"]["age"]), (20.0, 30.0))
        check("a file older than STALE is nothing",
              tw.read(path, now=now + tw.STALE + 1), None)
        check("a missing file is nothing",
              tw.read(os.path.join(d, "none.json")), None)
    check("the hosted page's row: its age on the database's clock",
          tw.ages(data, 40.0)["places"]["Entrance"]["age"], 60.0)
    check("an old row is nothing", tw.ages(data, tw.STALE + 5), None)

    rows = {"AutoOS": ("empty", 0, "on"), "Reception": ("occupied", 2, None),
            "Lobby": ("occupied", 1, "off"), "Street": ("unknown", None, None)}
    lv = tw.live_view(SPECS, rows, None)
    check("without a quick look, the pass: an empty room with its AC on",
          (lv["AutoOS"]["p"], lv["AutoOS"]["st"], lv["AutoOS"]["ac"],
           lv["AutoOS"]["src"]), (0, "empty", "on", "pass"))
    check("an area summed, no AC of its own",
          (lv["Entrance"]["p"], lv["Entrance"]["ac"]), (3, "none"))
    check("a room not known stays unknown",
          (lv["Street"]["p"], lv["Street"]["st"]), (None, "unknown"))
    check("the loop beating: its rows stand, however old the last change",
          tw.standing(rows, 90.0), rows)
    check("the loop silent for longer than KEEP: nothing is live",
          {(v["p"], v["st"], v["ac"]) for v in tw.live_view(
              SPECS, tw.standing(rows, tw.KEEP + 60.0), None).values()}
          <= {(None, "unknown", "unknown"), (None, "unknown", "none")}, True)
    check("the silence not known: the rows as they are",
          tw.standing(rows, None), rows)
    check("a place the pass has no row for is unknown",
          (lv["Nowhere"]["p"], lv["Nowhere"]["st"]), (None, "unknown"))
    quick = {"places": {"AutoOS": {"n": 2, "ts": 990, "age": 12.0,
                                   "pts": [[1.0, 2.0], [3.0, 4.0], [5, 6]]}}}
    lv = tw.live_view(SPECS, rows, quick)
    check("x room: the camera sees 2 now, the pass said 0 -- the 3D says 2",
          (lv["AutoOS"]["p"], lv["AutoOS"]["st"], lv["AutoOS"]["src"],
           lv["AutoOS"]["age"]), (2, "occupied", "camera", 12.0))
    check("at most as many floor points as counted",
          lv["AutoOS"]["pts"], [[1.0, 2.0], [3.0, 4.0]])
    check("the AC stays the pass's", lv["AutoOS"]["ac"], "on")
    # 9 Dec: whichever is newer -- a round of every camera takes ~9 min
    rows4 = {k: v + (900.0,) for k, v in rows.items()}
    old_look = {"places": {"AutoOS": {"n": 5, "ts": 500, "age": 480.0,
                                      "pts": []}}}
    lv = tw.live_view(SPECS, rows4, old_look)
    check("Admin Room: a look 8 min old beats a pass 15 min old -- 5 in 3D",
          (lv["AutoOS"]["p"], lv["AutoOS"]["src"]), (5, "camera"))
    rows4["AutoOS"] = ("empty", 0, "on", 120.0)
    lv = tw.live_view(SPECS, rows4, old_look)
    check("a pass newer than the look wins",
          (lv["AutoOS"]["p"], lv["AutoOS"]["src"]), (0, "pass"))
    lv = tw.live_view(SPECS, rows, old_look)
    check("a pass of no known age keeps the old rule (the look within STALE)",
          lv["AutoOS"]["src"], "pass")
    check("a pass with nothing for the place takes even an old look",
          tw.live_view(SPECS, {}, old_look)["AutoOS"]["src"], "camera")
    with tempfile.TemporaryDirectory() as d:
        path = os.path.join(d, "twin_live.json")
        tw.write(tw.payload({"AutoOS": {"n": 5, "ts": now - 600, "pts": []}},
                            now), path)
        check("the file keeps a place looked at 10 min ago",
              tw.read(path, now=now + 5)["places"]["AutoOS"]["age"], 605.0)

    # the watch: a camera that gives no picture is left ten minutes, a
    # recorder whose two cameras fail running too; nothing raises
    calls = []

    def grab(r, key):
        calls.append(key)
        return None
    w = tw.Watch.__new__(tw.Watch)
    tw.Watch.__init__(w, [], grab, lambda *a: [], lambda: None,
                      lambda: True, lambda rec: True, out=None)
    w.plist, w.todo = plist, todo
    w.one_round(None)
    check("a round with every camera silent asks each once at most",
          len(calls) <= len(todo) and len(calls) >= 2, True)
    check("and sets the recorder aside after two failures",
          "dvr2" in w.rec_off and w.rec_off["dvr2"] > time.time(), True)
    calls.clear()
    w.rounds = 0
    w.one_round(None)
    check("a camera set aside is not asked again at once", calls, [])

    class Frame:
        shape = (100, 200, 3)
    w2 = tw.Watch.__new__(tw.Watch)
    tw.Watch.__init__(w2, [], lambda r, k: Frame(),
                      lambda m, r, k, f: [(20, 10, 60, 90, 0.8)],
                      lambda: None, lambda: True, lambda rec: True, out=None)
    w2.plist, w2.todo = plist, todo
    tw.REST, rest = 0.0, tw.REST
    try:
        w2.one_round(None)
    finally:
        tw.REST = rest
    check("a picture is counted and its feet kept",
          w2.readings["dvr2.10"]["feet"], [[0.2, 0.9]])
    data = w2.flush(force=True)
    check("every place read this round is live",
          sorted(data["places"]), ["AutoOS", "Entrance", "Street"])

    # the pass comes first: while it counts, the quick look waits -- but a
    # BUSY left set never holds it for good
    tw.BUSY.set()
    t0 = time.time()
    w2.give_way(most=0.6)
    waited = time.time() - t0
    tw.BUSY.clear()
    check("the quick look waits while the pass counts (up to its most)",
          0.5 <= waited < 2.0, True)
    t0 = time.time()
    w2.give_way(most=5)
    check("and goes on at once when the pass is not counting",
          time.time() - t0 < 0.3, True)
    loop_src = open("room_loop.py", encoding="utf-8").read()
    check("nothing waits once the pass is done with it", tw.waiting(), False)
    check("the pass gives the quick look its turn, where it stands ready",
          "if TWIN_TURN and twin_watch.waiting():" in loop_src, True)
    check("the pass sets BUSY round its counting and clears it after",
          "twin_watch.BUSY.set()" in loop_src
          and "twin_watch.BUSY.clear()" in loop_src, True)
    check("and IDLE round its sleep between passes (the look rests not)",
          "twin_watch.IDLE.set()" in loop_src
          and "twin_watch.IDLE.clear()" in loop_src, True)

    # the Camera view: a photo room's newest picture, kept whole, read back
    # while fresh; a camera of no photo room keeps nothing
    import numpy as np
    with tempfile.TemporaryDirectory() as d:
        pic = np.zeros((1080, 1920, 3), np.uint8)
        check("a photo room's picture is kept (960 px across)",
              tw.save_photo(pic, "AutoOS", d), True)
        got = tw.live_photos(("AutoOS", "Marketing"), d)
        check("read back for the 3D, only the rooms that have one",
              sorted(got), ["AutoOS"])
        check("an old picture is not live",
              tw.live_photos(("AutoOS",), d, now=time.time() + tw.STALE + 5),
              {})
        w3 = tw.Watch.__new__(tw.Watch)
        tw.Watch.__init__(w3, [], None, lambda m, r, k, f: [], lambda: None,
                          lambda: True, lambda rec: True, out=None,
                          photos={"dvr2.10": "AutoOS"})
        saved = []
        real_save, tw.save_photo = tw.save_photo, \
            lambda frame, room: saved.append(room)
        try:
            w3.look(None, room("AutoOS", "dvr2.10"), ("dvr2", 10), pic)
            w3.look(None, room("AutoOS", "dvr2.11"), ("dvr2", 11), pic)
        finally:
            tw.save_photo = real_save
        check("the watch keeps the picture of the photo camera only", saved,
              ["AutoOS"])
    dash = open("rooms_dashboard.py", encoding="utf-8").read()
    check("camera pictures in the 3D: this laptop only, never the energy "
          "edition, never 141",
          "not ENERGY_ONLY and not str(campus_).startswith(\"141\")\n"
          "            and os.path.exists(progress_data.CONFIG)" in dash, True)

    # the hosted Progress page: the quick look's row is nobody's day
    import progress_data
    _cfg, people, _m, _h = progress_data.from_payloads(
        [("_twin_live", json.dumps(data), None)])
    check("the 3D's row never becomes an employee on Progress", people, [])

    # the wiring
    src = open("room_loop.py", encoding="utf-8").read()
    check("the loop starts the quick look (not with --once)",
          "twin_watch.start(" in src and "twin_watch is not None and not"
          " args.once" in src, True)
    dash = open("rooms_dashboard.py", encoding="utf-8").read()
    check("the 3D tab sends the live layer every 20 s, as a fragment",
          "@st.fragment(run_every=TWIN_LIVE_S)" in dash and
          "twin_live_fragment(campus_)" in dash, True)
    check("the Progress days never take the 3D's row for a day (four"
          " queries leave it, the act-now pictures and the gate's row out;"
          " one reads it)",
          (dash.count("'_twin_live'"),
           dash.count("IN ('_twin_live', '_ac_view', '_gate')")), (5, 4))
    _cfg, people, _m, _h = progress_data.from_payloads(
        [("_gate", json.dumps({"day": "2026-12-21"}), None)])
    check("nor does the gate's row become an employee", people, [])
    js = open("twin_rooms.js", encoding="utf-8").read()
    check("the 3D reads it every two seconds",
          "setInterval(() => { applyLive(); livePhoto(); }, 2000)" in js
          and "__twinLive" in js, True)
    import twin_rooms
    spec = twin_rooms.campus_rooms("140-H")[0]["name"]
    made = twin_rooms.scene({spec: {"people": 4, "status": "occupied",
                                    "out": True}})["rooms"]
    check("the street's people are told apart from those inside",
          ([r["out"] for r in made if r["name"] == spec],
           any(r["out"] for r in made if r["name"] != spec),
           "' outside'" in js and "inn.length" in js), ([True], False, True))
    check("every one counted is drawn (no cap at the usual places)",
          "Math.min(spots.length" in js, False)

    print("\n%s" % ("all checks passed" if not FAILURES
                    else "%d FAILED" % len(FAILURES)))
    return 1 if FAILURES else 0


if __name__ == "__main__":
    sys.exit(main())
