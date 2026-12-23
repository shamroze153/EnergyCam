"""Check waste_view.py: which rooms, which picture, and never an unblurred
one or a private room's."""
import os
import shutil
import sys
import tempfile
from datetime import datetime, timedelta

import cv2
import numpy as np
import pandas as pd

import night_mail
import waste_view as wv

FAILURES = []


def check(name, got, want):
    if got != want:
        FAILURES.append("%s: got %r, want %r" % (name, got, want))


NOW = datetime(2026, 12, 23, 2, 0, tzinfo=wv.PKT)


def at(day, hour, minute=0):
    return datetime(2026, 12, day, hour, minute, tzinfo=wv.PKT)


# which rooms: the dearest of each campus, never one with private hours
ROOMS = pd.DataFrame([
    {"room": "A", "campus": "140-H", "private_hours": None},
    {"room": "B", "campus": "140-H", "private_hours": float("nan")},
    {"room": "Gym", "campus": "141-C/D", "private_hours": "14:55-20:05"},
    {"room": "C", "campus": "141-C/D", "private_hours": None},
    {"room": "D", "campus": "141-C/D", "private_hours": None}])
check("the dearest first, private rooms out", wv.chosen(
    {"A": 5.0, "B": 90.0, "Gym": 900.0, "C": 40.0, "D": 0.4}, ROOMS),
    ["B", "A", "C"])
check("so many of each campus", wv.chosen({"A": 5.0, "B": 90.0, "C": 4.0},
                                          ROOMS, 1), ["B", "C"])

EVENTS = pd.DataFrame(
    [("A", at(21, 17), "occupied", "on"), ("A", at(21, 18), "empty", "on"),
     ("A", at(21, 20), "empty", "off"), ("A", at(22, 10), "occupied", "off")],
    columns=["room", "timestamp", "status", "ac_state"])
EVENTS["timestamp"] = pd.to_datetime(EVENTS["timestamp"], utc=True)
rows = wv.states(EVENTS, "A")
check("empty and running, all through the minutes round it", [
    wv.stood(rows, t) for t in (at(21, 17, 30), at(21, 18, 2), at(21, 19),
                                at(21, 19, 58), at(21, 22), at(20, 9))],
    [(False, False), (False, False), (True, True), (True, False),
     (True, False), (False, False)])

here = tempfile.mkdtemp()
real_marks, seen = night_mail.running_marks, []
try:
    def keep(day, hhmm, value, room="A"):
        d = os.path.join(here, "2026-12-%02d" % day, hhmm)
        os.makedirs(d, exist_ok=True)
        cv2.imwrite(os.path.join(d, "%s__nvr1_ch04.jpg" % room),
                    np.full((360, 640, 3), value, np.uint8))
    for day, hhmm, value in ((21, "1730", 10), (21, "1840", 60),
                             (21, "1930", 110), (21, "2200", 160),
                             (22, "1100", 210)):
        keep(day, hhmm, value)
    night_mail.running_marks = lambda img, block: [((300, 40, 330, 60),
                                                    "display")]

    def blur(img, keep=()):
        seen.append((int(img.mean()), len(keep)))
        return img
    UNITS = {"A": {"recorder": "nvr1", "channel": 4, "units": [{}]}}
    got = wv.build(["A"], NOW, UNITS, EVENTS, blur, folder=here)
    check("the newest of it empty with the unit running", (
        got["rooms"]["A"]["at"][:16], got["rooms"]["A"]["on"], seen),
        ("2026-12-21T19:30", True, [(110, 1)]))
    check("  small enough for a phone",
          len(got["rooms"]["A"]["jpg"]) < 60000, True)

    # no unit seen running on any of them: the room as it last stood empty,
    # nobody in it, and never while somebody was counted (17:30, 11:00)
    night_mail.running_marks = lambda img, block: []
    seen.clear()
    got = wv.build(["A"], NOW, UNITS, EVENTS, blur, folder=here)
    check("else the room, last empty", (got["rooms"]["A"]["at"][:16],
                                        got["rooms"]["A"]["on"], seen),
          ("2026-12-21T22:00", False, [(160, 0)]))
    got = wv.build(["A"], NOW, UNITS, EVENTS, blur, folder=here,
                   people=lambda img: int(img.mean()) > 150)
    check("  one with nobody found in it before one with",
          got["rooms"]["A"]["at"][:16], "2026-12-21T19:30")

    # an earlier night's picture of it running stands for a week
    def was(days):
        return {"rooms": {"A": {"at": (NOW - timedelta(days=days)).isoformat(),
                                "on": True, "jpg": "QUJD"}}}
    check("an earlier night's running unit is kept", [
        wv.build(["A"], NOW, UNITS, EVENTS, blur, was(d), here)["rooms"]["A"]
        ["on"] for d in (5, 9)], [True, False])

    def broken(img, keep=()):
        raise RuntimeError("no model")
    check("a blur that fails: no picture", (
        wv.build(["A"], NOW, UNITS, EVENTS, broken, folder=here)["rooms"],
        wv.build(["A"], NOW, UNITS, EVENTS, lambda f, keep=(): None,
                 folder=here)["rooms"]), ({}, {}))
    check("a room with no calibrated unit: none", wv.build(
        ["B"], NOW, UNITS, EVENTS, blur, folder=here)["rooms"], {})
finally:
    night_mail.running_marks = real_marks
    shutil.rmtree(here, ignore_errors=True)

if FAILURES:
    print("FAILED:")
    for f in FAILURES:
        print("  " + f)
    sys.exit(1)
print("test_waste_view: all good")