"""facility_manager.py and issue_register.py: the AI Facility Manager.

    python test_facility_manager.py
"""
import json
import os
import shutil
import sys
import tempfile

import pandas as pd

import facility_manager as fm
import issue_register as ir
import meeting_rooms as mr

FAILED = []


def check(label, got, want):
    ok = got == want
    print("%s %s%s" % ("OK  " if ok else "FAIL", label,
                       "" if ok else "  -> got %r, wanted %r" % (got, want)))
    if not ok:
        FAILED.append(label)


def T(s):
    return pd.Timestamp("2026-12-%s" % s, tz="Asia/Karachi")


NOW = T("03 15:00")


def room(name, status="empty", level="Green", **kw):
    r = {"room": name, "status": status, "level": level, "private": False,
         "since": None, "floor": "Ground floor", "has_unit": True,
         "alerts": True, "ac_state": None, "empty_since": None,
         "occupied_since": None, "people": None}
    r.update(kw)
    return r


def led(name, waste_rs=0.0, units=1, read=1, kwh=10.0, measured=10.0,
        waste_kwh=0.0):
    return {"room": name, "floor": "Ground floor", "units": units,
            "read": read, "kwh": kwh, "rs": kwh * 67, "measured_kwh": measured,
            "seen_waste_rs": waste_rs, "seen_waste_kwh": waste_kwh}


def keys(issues):
    return sorted(i["key"] for i in issues)


def test_monitoring():
    silent = [room(n, "unknown", "Fault", since=T("02 10:36"))
              for n in ("A", "B", "C")]
    rec = {"A": ("x",), "B": ("x",), "C": ("x",), "D": ("x", "y"),
           "E": ("y",), "U": ()}
    out = fm.monitoring(40.0, silent, rec, NOW)
    check("the loop silent past 15 min: one critical issue, nothing else",
          [(i["key"], i["severity"]) for i in out],
          [("loop_silent", "critical")])
    check("a loop that never reported says so",
          fm.monitoring(None, [], {}, NOW)[0]["title"],
          "The cameras have never reported")
    rooms = silent + [room("D", "unknown", "Fault", since=T("03 14:50")),
                      room("E", "empty"), room("U", "empty")]
    out = fm.monitoring(2.0, rooms, rec, NOW)
    check("every room seen by recorder x alone silent: the recorder is down; "
          "a room on two recorders is counted apart",
          keys(out), ["recorder_down|x", "rooms_silent"])
    down = [i for i in out if i["kind"] == "recorder_down"][0]
    check("... high, since the first of its rooms went silent (yesterday "
          "with its date)", (down["severity"], down["period"],
                             down["title"]),
          ("high", "since 2 Dec 10:36", "Recorder x: none of its 3 rooms "
           "answering"))
    one = [i for i in out if i["kind"] == "rooms_silent"][0]
    check("a room silent for minutes: medium, with its own since",
          (one["severity"], one["title"], "D (since 14:50)" in
           one["evidence"][0]["value"]), ("medium", "1 room not answering",
                                          True))
    rooms2 = silent[:2] + [room("C", "empty")]
    check("one of x's rooms answering: no recorder down, its two silent rooms "
          "listed, high after 6 h silent",
          [(i["key"], i["severity"]) for i in fm.monitoring(
              2.0, rooms2, rec, NOW)], [("rooms_silent", "high")])
    check("a room the loop does not watch (watch: false) neither blocks nor "
          "counts", keys(fm.monitoring(2.0, silent + [room("U", "empty")],
                                       rec, NOW)), ["recorder_down|x"])
    shut = [room("G", "unknown", "Fault", private=True)]
    check("a room in its private hours is never 'not answering'",
          fm.monitoring(2.0, shut, {"G": ("z",)}, NOW), [])
    cfg = {"rooms": [
        {"name": "P", "recorder": "xvr3", "channels": [1]},
        {"name": "Q", "cameras": [{"recorder": "nvr1", "channel": 2},
                                  {"recorder": "xvr3", "channel": 3}]},
        {"name": "R", "watch": False, "recorder": "xvr3", "channels": [6]},
        {"name": "S", "recorder": "dvr2", "channels": [4]}]}
    check("recorders_by_room: every camera's recorder; none for a room not "
          "watched (it does not take the room before's)",
          fm.recorders_by_room(cfg),
          {"P": ("xvr3",), "Q": ("nvr1", "xvr3"), "R": (), "S": ("dvr2",)})


def test_energy_now():
    rows = [room("A", "empty", "Red", ac_state="on", empty_since=T("03 13:00")),
            room("B", "empty", "Amber", ac_state="on"),
            room("C", "empty", "Red", ac_state="off"),
            room("D", "empty", "Red", ac_state="on", alerts=False),
            room("E", "empty", "Red", ac_state="on", private=True),
            room("F", "occupied", "Green", ac_state="on")]
    out = fm.energy_now(rows, {"A": 1.5, "B": 0.5}, 67.0, NOW)
    check("only an empty room past its wait with a unit SEEN running, alerts "
          "on, not private", keys(out), ["ac_waste_now|A", "ac_waste_now|B"])
    a = [i for i in out if i["key"] == "ac_waste_now|A"][0]
    check("Rs an hour from the camera-read kW x the tariff: critical over "
          "Rs 50 an hour, high under",
          [(i["severity"], ("%s an hour" % fm._rs(kw * 67.0)) in i["why"])
           for i, kw in zip(out, (1.5, 0.5))],
          [("critical", True), ("high", True)])
    check("its evidence says the camera saw it, and the cost is an estimate",
          [e["source"] for e in a["evidence"]],
          ["CAMERA", "CAMERA", "ESTIMATE"])
    got = fm.gather(rows, 30.0, NOW, kw_on={"A": 1.5}, rate=67.0)
    check("with the loop silent nothing is said about now",
          [i["kind"] for i in got], ["loop_silent"])
    hot = fm.hot_rooms([room("H", "occupied", "Cool", people=4,
                             occupied_since=T("03 14:00")),
                        room("I", "occupied", "Cool", private=True)], NOW)
    check("people in, the unit read off: one medium operations issue",
          [(i["key"], i["severity"], i["category"]) for i in hot],
          [("hot_room|H", "medium", "operations")])


def week(per_day, today=None):
    """[(date, rows, so_far)]: six whole days and today so far."""
    out = [(T("%02d" % (d + 1)).date(), rows, False)
           for d, rows in enumerate(per_day)]
    out.append((NOW.date(), today or [], True))
    return out


def test_recurring():
    days = week([[led("A", 120), led("B", 30), led("C", 15), led("D", 200)],
                 [led("A", 120), led("C", 15), led("D", 200)],
                 [led("A", 120), led("C", 15), led("D", 200)],
                 [led("A", 120), led("D", 200)],
                 [led("D", 200)], [led("D", 200, units=2, read=1)]],
                today=[led("B", 5000)])
    out = fm.energy_recurring(days, {"A": [10.0, 30.0, 20.0]})
    check("seen waste on 2+ whole days at Rs 20+ a day on average; today so "
          "far never counts", keys(out),
          ["ac_waste_recurring|A", "ac_waste_recurring|D"])
    a = [i for i in out if i["key"] == "ac_waste_recurring|A"][0]
    d = [i for i in out if i["key"] == "ac_waste_recurring|D"][0]
    check("Rs a month at the days' pace (A: 480 over 6 days = 80 a day)",
          (round(a["rs_month"]), a["severity"], round(d["rs_month"]),
           d["severity"]), (2400, "medium", 6000, "high"))
    check("what is said is what was spent on those days, never the month",
          ("Rs 480 spent" in a["why"] and "last 6 whole days" in a["why"],
           "month" in a["why"], a["spent"]["rs"], a["spent"]["n"]),
          (True, False, 480.0, 6))

    def ran(*hours):
        return dict(led("R", 34.0 * len(hours)), empty_on_h=len(hours),
                    hourly=[(34.0, 34.0) if h in hours else (0.0, 0.0)
                            for h in range(24)])
    night, day_, none = ran(*range(13, 24)), ran(*range(0, 18)), ran()
    got = [fm.left_on(week([[x] for x in rows]))["R"] for rows in (
        (none, night, day_), (night, none, day_), (ran(9, 10, 13, 14),),
        (ran(9, 10, 14, 15),), (none,))]
    check("one stretch through a midnight, or with two hours of people in it, "
          "is one; a day or three hours between are two",
          [g["once"] for g in got], [True, False, True, False, False])
    check("... its hours and rupees", (got[0]["h"], got[0]["rs"],
                                       got[0]["days"]), (29.0, 986.0, 2))
    once = fm.energy_recurring(week([[none], [night], [day_]]))[0]
    check("... said so, not \"again\"", (once["title"], "One long stretch: Rs "
          "986 spent in 29 h" in once["why"]),
          ("R: AC left running in an empty room, once and long", True))
    check("the closed-loop log: e-mails and the median minutes to off",
          a["evidence"][-1]["value"],
          "3 e-mails; switched off a median 20 min after it")
    check("confidence follows the units read on the last day",
          (a["confidence"][0], d["confidence"][0]), ("high", "medium"))
    check("no whole day yet: nothing", fm.energy_recurring(
        [(NOW.date(), [led("A", 900)], True)]), [])


def test_meters():
    periods = [{"meter": "m1", "from": T("%02d 09:00" % d),
                "to": T("%02d 09:00" % (d + 1)), "units": 100.0, "hours": 24.0}
               for d in range(1, 9)]
    heavy = periods + [{"meter": "m1", "from": T("09 09:00"),
                        "to": T("10 09:00"), "units": 160.0, "hours": 24.0}]
    now = T("10 15:00")
    out = fm.meters(pd.DataFrame(heavy), {"m1": "Ground floor"},
                    {"m1": T("10 09:00")}, now, 15)
    check("a day 60% over the meter's usual: a medium energy issue (from the "
          "page's own frame)", [(i["key"], i["severity"]) for i in out],
          [("meter_anomaly|m1", "medium")])
    check("... its evidence is the meter's, with the dates",
          (out[0]["evidence"][0]["source"], "9 Dec" in
           out[0]["evidence"][0]["value"]), ("METER", True))
    usual = periods + [{"meter": "m1", "from": T("09 09:00"),
                        "to": T("10 09:00"), "units": 110.0, "hours": 24.0}]
    check("10% over: nothing", fm.meters(usual, {}, {"m1": T("10 09:00")},
                                          now, 15), [])
    check("too few days for a usual: nothing",
          fm.meters(heavy[-4:], {}, {"m1": T("10 09:00")}, now, 15), [])
    late = fm.meters([], {"m1": "Ground floor"}, {"m1": T("09 18:00")}, now,
                     13)
    check("no reading today after noon: the meters are due",
          [(i["key"], i["owner"]) for i in late], [("meters_unread", "Admin")])
    check("... but not in the morning",
          fm.meters([], {}, {"m1": T("09 18:00")}, now, 10), [])


def test_workplace():
    recs = [{"floor": "First floor", "room": "Room 17", "kind": "under-used",
             "situation": "47 seats; usually 5", "evidence": "8 days",
             "demand": 7, "action": "Review", "benefit": "40 desks",
             "confidence": "high"},
            {"floor": "Basement", "room": None, "kind": "shortage",
             "situation": "x", "evidence": "y", "demand": 9, "action": "z",
             "benefit": None, "confidence": "low"},
            {"floor": "Roof", "room": None, "kind": "made up"}]
    out = fm.workplace(recs)
    check("the 3D's recommendations become workplace issues; a kind it does "
          "not know is left out",
          [(i["key"], i["severity"]) for i in out],
          [("space|under-used|Room 17", "low"), ("space|shortage|Basement",
                                                 "medium")])
    f_rare = {"days": 9, "used_pct": 3.0, "meetings_a_day": 0.2,
              "median_min": 30, "group": 2, "group_big": 3, "solo_h": 0}
    f_busy = dict(f_rare, used_pct=95.0, group=4)
    f_fine = dict(f_rare, used_pct=50.0, group=4)
    rows = [("140-H Board Room", "Board Room", f_rare),
            ("X Room", "X Room", f_busy), ("Y Room", "Y Room", f_fine),
            ("Z Room", "Z Room", None)]
    got = fm.workplace(None, rows, mr.verdict, lambda n: None, mr.label)
    check("meeting rooms: rarely used (low) and in demand (medium); well used "
          "and not watched say nothing",
          [(i["kind"], i["severity"]) for i in got],
          [("meeting_rarely_used", "low"), ("meeting_in_demand", "medium")])
    check("... under the booking list's name, the camera's beside it",
          got[0]["title"], "Meeting room %s (camera: Board Room): rarely used"
          % mr.label("140-H Board Room")
          if mr.label("140-H Board Room") != "140-H Board Room"
          else "Meeting room Board Room: rarely used")


def test_data_quality():
    blind = [led("A", units=4, read=0, kwh=30.0, measured=0.0),
             led("B", units=2, read=1, kwh=12.0, measured=4.0),
             led("C", units=1, read=1, kwh=50.0, measured=50.0),
             led("S", units=1, read=0, kwh=2.0, measured=0.0)]
    out = fm.data_quality(week([blind] * 6))
    check("the AC no camera reads, by its assumed kWh: over 5 kWh a day, "
          "never a room whose units are all read",
          keys(out), ["unread_ac|A", "unread_ac|B"])
    check("... the assumed kWh is an ESTIMATE",
          out[0]["evidence"][1]["source"], "ESTIMATE")
    night = {"state": "done", "steps": [{"step": "a", "result": "ok"},
                                        {"step": "b", "result": "cut"}]}
    check("last night's work not done: low, IT",
          [(i["key"], i["owner"]) for i in fm.data_quality([], night)],
          [("night_jobs", "IT")])
    resumed = {"state": "done", "steps": [
        {"step": "a", "result": "ok"},
        {"step": "b", "result": "stopped at its time limit (240 min)"},
        {"step": "c", "result": "stopped at morning (resumes next night)"}]}
    check("a step cut at its time limit or at morning resumes: no issue",
          fm.data_quality([], resumed), [])
    check("... nothing while it runs",
          fm.data_quality([], dict(night, state="running")), [])
    check("attendance over 14 h old: only where people data is shown",
          (keys(fm.data_quality([], None, 20.0)),
           fm.data_quality([], None, 20.0, people=False),
           fm.data_quality([], None, 10.0)),
          (["attendance_stale"], [], []))


def test_gone_quiet():
    """23 Dec: a room far emptier than on any day of four weeks: its camera
    may no longer see whoever sits there."""
    out = fm.gone_quiet([{"room": "141 Room 21 (1st floor)", "day":
                          "2026-12-22", "hours": 3.0, "usual": 31.2,
                          "least": 12.8, "of": 15}])
    check("said low, to IT, with the day and its usual one",
          [(i["key"], i["severity"], i["owner"], i["title"]) for i in out],
          [("gone_quiet|141 Room 21 (1st floor)", "low", "IT",
            "141 Room 21 (1st floor): hardly anybody seen on 22 Dec, a "
            "first in 15 working days")])
    check("nothing to say", (fm.gone_quiet(None), fm.gone_quiet([])),
          ([], []))


def test_ac_cameras():
    """17 Dec: a calibrated AC camera refused most of the day (141 Room 27's,
    swapped) is said, with why; a dark room is not a fault; an old check is
    not news."""
    import ac_trust
    blocks = [
        {"room": "141 Room 27 (2nd floor)", "recorder": "cd_xvr1",
         "channel": 7, "office": 43, "read": 0, "refused": 43, "dark": 0,
         "unread": 0, "why": "frame is 1280x720, the boxes were drawn on "
         "1920x1080", "first": "0902", "last": "1958"},
        {"room": "R21", "recorder": "x", "channel": 23, "office": 44,
         "read": 31, "refused": 13, "dark": 0, "unread": 0,
         "why": "the camera has moved", "first": "1000", "last": "1100"},
        {"room": "Dark", "recorder": "x", "channel": 9, "office": 40,
         "read": 4, "refused": 6, "dark": 30, "unread": 0,
         "why": "the camera has moved", "first": "1000", "last": "1100"},
        {"room": "Few", "recorder": "x", "channel": 1, "office": 8,
         "read": 0, "refused": 8, "dark": 0, "unread": 0, "why": "x",
         "first": "0900", "last": "1000"}]
    trust = {"day": "2026-12-03", "blocks": blocks}
    out = fm.ac_cameras(trust, NOW)
    check("refused on half the light office hours or more, 12+ pictures: "
          "only Room 27 (13 of 44, a dark room, 8 pictures are not)",
          keys(out), ["ac_camera|141 Room 27 (2nd floor)|cd_xvr1|7"])
    i = out[0]
    check("... medium, data, Facilities; the size change in plain words; "
          "recalibrate", (i["severity"], i["category"], i["owner"],
                          "changed size" in i["why"],
                          i["action"].startswith("Calibrate")),
          ("medium", "data", "Facilities", True, True))
    check("... evidence from the camera and the system",
          [e["source"] for e in i["evidence"]], ["CAMERA", "SYSTEM", "CAMERA"])
    check("a check over two days old is not news; none is nothing",
          (fm.ac_cameras(dict(trust, day="2026-11-25"), NOW),
           fm.ac_cameras(None, NOW)), ([], []))
    check("reason words: size / view / dark",
          [ac_trust.reason(w)[0] for w in (
              "frame is 1x1, the boxes were drawn on 2x2",
              "the camera has moved", "camera is in infrared; calibrated "
              "in colour")], ["size", "view", "dark"])
    check("gather passes it on",
          "ac_camera" in [x["kind"] for x in fm.gather(
              [], 1.0, NOW, ac_trust=trust)], True)


def test_ac_unsteady():
    """20 Dec (Shamroze: "AC ki calibration bahut weak hai"): a unit whose
    reading wavers -- lone flips, or its pictures on its line -- is a low
    issue to calibrate again; a steady one, or one on a refused camera
    (already an issue), is not."""
    import ac_trust
    check("steadiness: flips over read frames, a lone frame a blip",
          (ac_trust.steadiness([False, True, False, None, False, True, True]),
           ac_trust.steadiness([True] * 5 + [False] * 5)), ((3, 1), (1, 0)))
    unit = {"led_roi": [0, 0, 4, 4], "led_std_threshold": 10.0}

    class AD:                             # contrast / darkness stand-ins
        def __init__(self, c, d=None):
            self.c, self.d = c, d

        def contrast(self, f, b):
            return self.c

        def darkness(self, f, b, ref=None, pct=10):
            return self.d
    check("contrast within 15% of the line is on the edge, beyond is not",
          [ac_trust.edge(None, unit, AD(c)) for c in (9.0, 11.4, 8.0, 30.0)],
          [True, True, False, False])
    louvre = dict(unit, led_std_threshold=43.3, dark_max=0.58, min_std=47)
    check("a louvre: off is safe while either is plainly off; running on "
          "the edge only when one is close",
          [ac_trust.edge(None, louvre, AD(c, d)) for c, d in (
              (31.0, 0.63), (57.0, 0.44), (45.0, 0.40), (57.0, 0.56))],
          [False, False, True, True])
    steady = {"unit": "S", "frames": 100, "on": 40, "off": 60, "flips": 2,
              "blips": 0, "edge": 0.02}
    shaky = {"unit": "W", "frames": 100, "on": 30, "off": 70, "flips": 9,
             "blips": 4, "edge": 0.1}
    edgy = {"unit": "E", "frames": 100, "on": 0, "off": 80, "flips": 0,
            "blips": 0, "edge": 0.4}
    blocks = [{"room": "141 Room 20 (1st floor)", "recorder": "cd_nvr1",
               "channel": 1, "office": 60, "read": 60, "refused": 0,
               "dark": 0, "unread": 0, "why": None, "first": None,
               "last": None, "units": [steady, shaky, edgy]},
              {"room": "Gone", "recorder": "x", "channel": 2, "office": 60,
               "read": 0, "refused": 60, "dark": 0, "unread": 0,
               "why": "the camera has moved", "first": "0900",
               "last": "1959", "units": [dict(shaky)]}]
    check("weak: the lone flips and the one on its line, not the steady",
          [u["unit"] for _, u in ac_trust.weak(blocks)], ["W", "E", "W"])
    out = [i for i in fm.ac_cameras({"day": "2026-12-03", "blocks": blocks},
                                    NOW) if i["kind"] == "ac_unsteady"]
    check("issues: low, for the two units, not on the refused camera",
          ([i["severity"] for i in out], [i["key"].split("|")[-1]
                                          for i in out]),
          (["low", "low"], ["W", "E"]))
    # 20 Dec (Shamroze: "flap khule reh jaye"): a flap read open 16 h+ is a
    # hand check; a display, a shorter run, or a refused camera is not
    check("longest run read running: unread frames don't break it, off does",
          (ac_trust.longest_on([True, None, True, False, True],
                               ["0000", "0300", "0600", "0700", "0800"]),
           ac_trust.longest_on([None, False], ["0000", "0100"])), (6.0, 0.0))
    flap = dict(steady, unit="F", reads="flap", on_h=18.5)
    blocks[0]["units"] = [flap, dict(flap, unit="D", reads="display"),
                          dict(flap, unit="short", on_h=9.0)]
    blocks[1]["units"] = [dict(flap)]
    out = [i for i in fm.ac_cameras({"day": "2026-12-19", "blocks": blocks},
                                    NOW) if i["kind"] == "flap_long"]
    check("a flap open 18 h: one low issue, says why and what to do",
          ([i["key"].split("|")[-1] for i in out], out[0]["severity"],
           "switched off at the breaker" in out[0]["why"],
           "18 hours" in out[0]["title"]), (["F"], "low", True, True))


def test_health():
    rooms = [room("A", "empty"), room("B", "occupied"),
             room("C", "unknown", "Fault"), room("G", "unknown", "Fault",
                                                 private=True)]
    days = week([[led("A", kwh=50, measured=40, waste_kwh=4),
                  led("B", kwh=60, measured=60, waste_kwh=6)]])
    h = fm.health(rooms, days, 3.0, ac_read=(13, 58))
    check("monitoring: rooms answering of those not private",
          (h["monitoring"]["value"], "2 of 3" in h["monitoring"]["how"]),
          (67, True))
    check("energy: the camera-measured kWh used with people in",
          h["energy"]["value"], 90)
    check("AC read as the campus page counts it (unwatched units in)",
          h["ac_coverage"]["value"], 22)
    check("maintenance unavailable, never zero; no overall score",
          (h["maintenance"], "overall" in h, "not zero" in
           h["maintenance_note"]), (None, False, True))
    check("the loop silent: monitoring unavailable; nothing measured: energy "
          "unavailable",
          (fm.health(rooms, [], 40.0)["monitoring"],
           fm.health(rooms, [], 3.0)["energy"]), (None, None))


def test_build_and_page():
    issues = [
        fm.issue("w|A", "ac_waste_recurring", "medium", "energy", "A again",
                 "why", "Agree an off time", "Facilities",
                 [fm.ev("seen", "4 of 6", "HISTORY")], ("high", "r"),
                 where={"room": "140-H A"}, rs_month=2400),
        fm.issue("w|B", "ac_waste_recurring", "high", "energy", "B again",
                 "why", "Agree an off time", "Facilities",
                 [fm.ev("seen", "6 of 6", "HISTORY")], ("high", "r"),
                 where={"room": "B"}, rs_month=6000),
        fm.issue("loop_silent", "loop_silent", "critical", "monitoring",
                 "Silent", "why", "Check the laptop", "IT",
                 [fm.ev("last pass", "40 min", "SYSTEM")], ("certain", "r")),
        fm.issue("s|1", "space_under-used", "low", "workplace",
                 "<script>x</script> under-used", "why", "Review", "Admin",
                 [fm.ev("evidence", "9 days", "HISTORY")], ("high", "r")),
        fm.issue("d|1", "unread_ac", "low", "data", "Gone", "why", "Calibrate",
                 "Facilities", [fm.ev("units read", "0 of 2", "CAMERA")],
                 ("high", "r"))]
    states = {"d|1": {"status": "resolved", "first_seen": "2026-12-01",
                      "status_day": "2026-12-03", "today": "2026-12-03"},
              "w|A": {"status": "assigned", "assignee": "Facilities team",
                      "first_seen": "2026-12-01", "status_day": "2026-12-02",
                      "today": "2026-12-03", "seen_7": 2, "looked_7": 3}}
    b = fm.build(issues, states=states,
                 health_=fm.health([], [], 3.0))
    check("ranked: critical, then high, then by rupees a month",
          [i["key"] for i in b["top"]], ["loop_silent", "w|B", "w|A", "s|1"])
    check("resolved or dismissed are put aside; assigned stays live",
          ([i["key"] for i in b["put_aside"]], len(b["live"])), (["d|1"], 4))
    check("the summary: urgent apart from what is to review",
          b["summary"].split(".")[0],
          "3 issues need attention (1 critical); 1 more to review")
    check("one action, both rooms (the building's prefix dropped)",
          b["actions"]["Facilities"], [("Agree an off time", ["B", "A"])])
    html = fm.page("light", b, "140-H", "Thursday")
    check("the page escapes what it is given",
          ("<script>" in html, "&lt;script&gt;" in html), (False, True))
    check("every evidence line carries its source tag",
          all(">%s</span>" % s in html for s in ("HISTORY", "SYSTEM")), True)
    check("the history: first flagged, days checked, the status and who",
          ("on 2 of the last 3 days checked" in html,
           "Assigned to Facilities team on 2 Dec" in html), (True, True))
    check("maintenance reads unavailable; nothing reads None",
          ("unavailable" in html, ">None<" in html), (True, False))
    hosted = fm.page("dark", fm.build(issues), "140-H", "Thursday",
                     hosted=True)
    check("the hosted page says where statuses are kept",
          "statuses kept on the office laptop" in hosted, True)
    check("nothing open: says so",
          fm.build([])["summary"], "Nothing needs attention now.")


def test_alert_minutes():
    d = tempfile.mkdtemp()
    try:
        p = os.path.join(d, "alerts_log.csv")
        with open(p, "w", encoding="utf-8") as fh:
            fh.write("closed_at,room,minutes,how\n"
                     '2026-11-20 10:00,"A",50,switched off\n'
                     '2026-12-02 10:00,"A",12,switched off\n'
                     '2026-12-02 11:00,"A",30,people came back\n'
                     '2026-12-02 12:00,"B, 2",8,switched off\n')
        check("switched off only, from the day given; a comma in a name holds",
              fm.alert_minutes(p, "2026-11-28"), {"A": [12.0], "B, 2": [8.0]})
        check("no log (the hosted page): nothing",
              fm.alert_minutes(os.path.join(d, "none.csv"), "2026-11-28"), {})
    finally:
        shutil.rmtree(d, ignore_errors=True)


def test_register():
    a = fm.issue("a", "k", "high", "energy", "A", "w", "x", "IT", [],
                 ("high", "r"), where={"room": "R1"})
    b = fm.issue("b", "k", "low", "data", "B", "w", "x", "IT", [],
                 ("high", "r"))
    c = fm.issue("c", "k", "low", "data", "C", "w", "x", "IT", [],
                 ("high", "r"))
    reg = ir.empty()
    check("a new issue is recorded open, the day looked at with it",
          (ir.observe(reg, [a, b], "2026-12-01"), reg["issues"]["a"]["status"],
           reg["issues"]["a"]["first_seen"], reg["looked"]),
          (True, "open", "2026-12-01", ["2026-12-01"]))
    check("the same day again changes nothing",
          ir.observe(reg, [a, b], "2026-12-01"), False)
    check("no day before today yet: no comparison",
          ir.compare(reg, ["a", "b"], "2026-12-01"), None)
    ir.observe(reg, [b, c], "2026-12-02")
    check("since yesterday: new, gone and still from the register",
          ir.compare(reg, ["b", "c"], "2026-12-02"),
          {"new": 1, "gone": 1, "still": 1})
    v = ir.view(reg, "b", "2026-12-02")
    check("seen on 2 of the 2 days checked",
          (v["seen_7"], v["looked_7"], v["first_seen"]),
          (2, 2, "2026-12-01"))
    try:
        ir.set_status(reg, "b", "fixed")
        check("an unknown status is refused", False, True)
    except ValueError:
        check("an unknown status is refused", True, True)
    try:
        ir.set_status(reg, "zz", "resolved")
        check("an unknown issue is refused", False, True)
    except KeyError:
        check("an unknown issue is refused", True, True)
    ir.set_status(reg, "b", "assigned", note="look", assignee="Admin",
                  by="S", at="2026-12-02 10:00")
    ir.set_status(reg, "b", "resolved", note="done", by="S",
                  at="2026-12-02 12:00")
    e = reg["issues"]["b"]
    check("every change is a line in its log, who and when",
          [(x["from"], x["to"], x["by"], x["at"]) for x in e["log"]],
          [("open", "assigned", "S", "2026-12-02 10:00"),
           ("assigned", "resolved", "S", "2026-12-02 12:00")])
    check("resolved keeps who had it", e["assignee"], "Admin")
    ir.observe(reg, [b], "2026-12-02")
    check("seen again the day it was resolved: stays resolved",
          reg["issues"]["b"]["status"], "resolved")
    ir.observe(reg, [b], "2026-12-03")
    check("seen on a later day: open again, says so, logged by the system",
          (e["status"], e["reopened"], e["log"][-1]["by"],
           e["log"][-1]["note"]), ("open", True, "system", "seen again"))
    ir.set_status(reg, "c", "dismissed", at="2026-12-02 13:00")
    ir.observe(reg, [c], "2026-12-03")
    check("a dismissed issue stays dismissed but keeps its days",
          (reg["issues"]["c"]["status"], reg["issues"]["c"]["days"]),
          ("dismissed", ["2026-12-02", "2026-12-03"]))
    ir.set_status(reg, "c", "open", at="2026-12-03 09:00", by="")
    check("no name typed: the log says management",
          reg["issues"]["c"]["log"][-1]["by"], "management")
    d = tempfile.mkdtemp()
    try:
        p = os.path.join(d, "issues", "register.json")
        ir.save(reg, p)
        check("saved and loaded whole", ir.load(p), json.loads(
            json.dumps(reg)))
        check("no temporary file left beside it",
              sorted(os.listdir(os.path.dirname(p))), ["register.json"])
        with open(p, "w", encoding="utf-8") as fh:
            fh.write("{broken")
        check("a damaged register: an empty one, the damaged file kept",
              (ir.load(p), os.path.exists(p + ".bad")), (ir.empty(), True))
    finally:
        shutil.rmtree(d, ignore_errors=True)


def test_action_centre():
    crit = fm.issue("c", "loop_silent", "critical", "monitoring", "Silent",
                    "w", "Check the laptop", "IT", [], ("certain", "r"))
    cost = fm.issue("w", "ac_waste_recurring", "high", "energy", "AC again",
                    "w", "Agree an off time", "Facilities", [], ("high", "r"),
                    where={"room": "R"}, rs_month=6000)
    low = fm.issue("l", "unread_ac", "low", "data", "Blind spot", "w",
                   "Calibrate", "Facilities", [], ("high", "r"))
    check("approval levels: critical, Rs 5,000+ a month, high or medium, "
          "low", [ir.level(i) for i in (crit, cost, dict(low, severity=
                                                          "medium"), low)],
          ["Critical", "High-cost", "Operational", "Informational"])
    reg = ir.empty()
    ir.observe(reg, [crit, cost, low], "2026-12-01")
    try:
        ir.set_status(reg, "c", "assigned", assignee="IT", at="2026-12-01 "
                      "10:00")
        check("a Critical issue needs approval before a work order", False,
              True)
    except ValueError:
        check("a Critical issue needs approval before a work order", True,
              True)
    try:
        ir.set_status(reg, "l", "assigned", at="2026-12-01 10:00")
        check("a work order needs somebody to do it", False, True)
    except ValueError:
        check("a work order needs somebody to do it", True, True)
    ir.set_status(reg, "c", "approved", by="M", at="2026-12-01 10:05")
    e = ir.set_status(reg, "c", "assigned", assignee="IT team",
                      at="2026-12-01 10:10")
    ir.set_status(reg, "l", "assigned", assignee="Facilities",
                  at="2026-12-01 11:00")
    check("approved, then a work order: numbered, due by its severity (1 "
          "day critical, 14 low)",
          (e["wo"], e["due"], reg["issues"]["l"]["wo"],
           reg["issues"]["l"]["due"]),
          ("WO-00001", "2026-12-02", "WO-00002", "2026-12-15"))
    board = ir.action_centre(reg, "2026-12-03")
    check("the board: stages, work orders oldest due first, overdue, "
          "waiting for approval",
          ([w["wo"] for w in board["work_orders"]], board["overdue"],
           board["awaiting_approval"], board["stages"]["assigned"]),
          (["WO-00001", "WO-00002"], 1, 1, 2))
    rows = ir.odoo_rows(reg)
    check("open work orders in Odoo's fields, never sent",
          [(r["x_work_order"], r["priority"], r["maintenance_type"])
           for r in rows],
          [("WO-00001", "3", "corrective"), ("WO-00002", "0", "corrective")])
    try:
        ir.set_status(reg, "l", "verified", at="2026-12-02 09:00")
        check("only a resolved issue can be verified", False, True)
    except ValueError:
        check("only a resolved issue can be verified", True, True)
    ir.set_status(reg, "l", "resolved", at="2026-12-02 09:00")
    for d in ("2026-12-03", "2026-12-04"):
        ir.observe(reg, [crit], d)
    check("not yet: two checked days without it",
          ir.verify(reg, "2026-12-04"), [])
    ir.observe(reg, [crit], "2026-12-05")
    check("three checked days without it: verified by the system, logged",
          ("l" in ir.verify(reg, "2026-12-05"), reg["issues"]["l"]["status"],
           reg["issues"]["l"]["log"][-1]["by"]),
          (True, "verified", "system"))
    ir.observe(reg, [low], "2026-12-06")
    check("found again after verification: open again, said so",
          (reg["issues"]["l"]["status"], reg["issues"]["l"]["reopened"]),
          ("open", True))
    # 22 Dec: 27 of 58 "open now" were not found any more, a recorder back for
    # a fortnight among them. Three looks at its own campus without it: over
    reg2 = ir.empty()
    far = dict(low, key="far", where={"room": "141 Far"})
    home = {"141 Far": "141-C/D"}.get
    ir.observe(reg2, [far], "2026-12-02", "141-C/D")
    for d in ("2026-12-03", "2026-12-04", "2026-12-05", "2026-12-06"):
        ir.observe(reg2, [], d, "140-H")
    check("looks at the other campus say nothing of it",
          (ir.verify(reg2, "2026-12-06", home),
           reg2["issues"]["far"]["status"]), ([], "open"))
    for d in ("2026-12-07", "2026-12-08", "2026-12-09"):
        ir.observe(reg2, [], d, "141-C/D")
    check("three looks at its own without it: over by itself, logged",
          (ir.verify(reg2, "2026-12-09", home),
           reg2["issues"]["far"]["status"],
           reg2["issues"]["far"]["log"][-1]["by"]),
          (["far"], "resolved", "system"))
    ir.observe(reg2, [far], "2026-12-10", "141-C/D")
    check("found again: open again", reg2["issues"]["far"]["status"], "open")
    t = __import__("today_view")._t("light")
    html = fm.action_html("light", ir.action_centre(reg, "2026-12-06"),
                          "2026-12-06")
    check("the Action Centre's page names its stages and the overdue",
          ("Facility Action Centre" in html, "overdue" in html,
           "nothing is sent" in html), (True, True, True))
    del t


def test_wiring():
    src = open("rooms_dashboard.py", encoding="utf-8").read()
    check("the tab: second in the row, routed, its page drawn",
          ('PRIMARY = ["Today", FM_VIEW]' in src, "if view == FM_VIEW:" in src,
           "def show_facility_manager(df, now):" in src), (True, True, True))
    check("statuses are written only on the laptop and behind the password",
          ("hosted = not os.path.exists(progress_data.CONFIG)" in src and
           'password_door(mode, "fm_door"' in src), True)
    ignored = open(".gitignore", encoding="utf-8").read().splitlines()
    check("the register stays out of git", "issues/" in ignored, True)
    js = open("twin_rooms.js", encoding="utf-8").read()
    check("the 3D control centre: an 'Issues & assets' view, the room's "
          "Operations card, the data from twin_ops (Phase 3)",
          ("['ops', 'Issues & assets']" in js, "function opsCard(name)" in js,
           "def twin_ops(df, now, campus_):" in src,
           'data["ops"] = twin_ops(df, now, campus_)' in src),
          (True, True, True, True))
    check("the hosted 3D never gets the WhatsApp history (names in it)",
          "d = None if hosted else wa_derived()" in src, True)
    import inspect
    check("the module stays pure (no Streamlit, no database)",
          [m for m in ("streamlit", "psycopg2") if m in
           inspect.getsource(fm) or m in inspect.getsource(ir)], [])


def main():
    test_monitoring()
    test_energy_now()
    test_recurring()
    test_meters()
    test_workplace()
    test_data_quality()
    test_ac_cameras()
    test_gone_quiet()
    test_ac_unsteady()
    test_health()
    test_build_and_page()
    test_alert_minutes()
    test_register()
    test_action_centre()
    test_wiring()
    print("\n%d failed" % len(FAILED) if FAILED else "\nall passed")
    return 1 if FAILED else 0


if __name__ == "__main__":
    sys.exit(main())
