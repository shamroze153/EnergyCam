"""Every camera's view: no picture, another place, two that changed places.

    python test_view_check.py
"""
import os
import tempfile
from datetime import datetime

import cv2
import numpy as np

import facility_manager as fm
import view_check as vc

fails = []


def check(what, got, want=True):
    ok = got == want
    print("%s  %s%s" % ("ok  " if ok else "FAIL", what,
                        "" if ok else "  got %r, want %r" % (got, want)))
    if not ok:
        fails.append(what)


def place(seed, light=1.0, people=0, noise=4):
    """A made-up room: walls, tables and doors of its own."""
    r = np.random.RandomState(seed)
    im = np.full((720, 1280, 3), 110, np.uint8)
    for _ in range(14):
        x, y = r.randint(0, 1100), r.randint(60, 600)
        w, h = r.randint(60, 420), r.randint(30, 260)
        c = [int(v) for v in r.randint(20, 235, 3)]
        cv2.rectangle(im, (x, y), (x + w, y + h), c, -1)
    q = np.random.RandomState(seed * 7 + people)
    for _ in range(people):
        x, y = q.randint(100, 1100), q.randint(200, 500)
        cv2.ellipse(im, (int(x), int(y)), (30, 80), 0, 0, 360, (40, 30, 60),
                    -1)
    im = im.astype(np.float32) * light + q.normal(0, noise, im.shape)
    return np.clip(im, 0, 255).astype(np.uint8)


print("-- no picture is not an empty room")
card = np.full((1088, 1920, 3), 16, np.uint8)
cv2.putText(card, "MAKER", (700, 560), 0, 4, (90, 90, 200), 20)
check("the recorder's card", vc.no_picture(card))
check("black", vc.no_picture(np.zeros((288, 352, 3), np.uint8)))
grey = np.full((576, 720, 3), 130, np.uint8)
grey[100:160, 100:300] = 90
check("the grey of a picture never decoded", vc.no_picture(grey))
check("nothing at all", vc.no_picture(None))
check("a lit room is a picture", vc.no_picture(place(3)), False)
check("a dark one too: a camera's own grain is in it",
      vc.no_picture(place(3, light=0.06, noise=5)), False)

print("-- the hours a picture is kept in")
check("05-08, 11-14, 15-18, 20-23",
      [vc.slot(datetime(2026, 12, 23, h)) for h in (4, 5, 8, 11, 14, 17, 19,
                                                    22, 23)],
      [None, 5, None, 11, None, 15, None, 20, None])

print("-- days of three cameras of one recorder")
A, B, C, D = ("rec1", 1), ("rec1", 2), ("rec1", 3), ("rec2", 1)
HOURS = (5, 11, 15, 20)


def day_of(folder, day, views):
    for h in HOURS:
        for k, (seed, how) in views.items():
            at = datetime(2026, 12, day, h, 5)
            if seed is None:
                vc.keep(k, None, at, folder)
            else:
                vc.keep(k, place(seed, light=0.5 if h in (5, 20) else 1.0,
                                 people=how + h % 4), at, folder)


with tempfile.TemporaryDirectory() as t:
    usual = {A: (11, 0), B: (12, 1), C: (13, 2), D: (14, 1)}
    day_of(t, 20, usual)
    got = vc.scan("2026-12-20", t)
    check("the first day nothing can be said", {j["kind"] for j in
                                                got.values()}, {"new"})
    day_of(t, 21, {k: (s, p + 2) for k, (s, p) in usual.items()})
    got = vc.scan("2026-12-21", t)
    check("other people, other light, the same place: nothing said",
          {j["kind"] for j in got.values()}, {""})
    check("and alike by far", min(j["own"] for j in got.values()) > 0.6)

    day_of(t, 22, {A: (12, 3), B: (11, 1), C: (None, 0), D: (99, 1)})
    got = vc.scan("2026-12-22", t)
    check("two that changed places are named, each with the other",
          [(got[k]["kind"], got[k]["with"]) for k in (A, B)],
          [("swapped", B), ("swapped", A)])
    check("a camera with no picture all day", got[C]["kind"], "blind")
    check("one that shows a place never seen", got[D]["kind"], "moved")

    rooms = {A: "Room 1", B: "Corridor", C: "Room 3", D: "Room 4"}
    rows = vc.merge(None, got, rooms, "2026-12-22")
    check("the list says who shows what",
          [(r["camera"], r["kind"], r["with_room"]) for r in rows],
          [("rec1.1", "swapped", "Corridor"), ("rec1.2", "swapped", "Room 1"),
           ("rec1.3", "blind", None), ("rec2.1", "moved", None)])
    check("a picture then | now to look at",
          os.path.exists(vc.pair(A, "2026-12-22", t)))

    print("-- the days after")
    day_of(t, 23, {A: (12, 1), B: (11, 2), C: (13, 0), D: (99, 3)})
    got = vc.scan("2026-12-23", t)
    check("the new view is known by then", {j["kind"] for j in got.values()},
          {""})
    after = vc.merge(rows, got, rooms, "2026-12-23")
    check("what changed stays on the list, the camera that is back does not",
          [(r["camera"], r["day"]) for r in after],
          [("rec1.1", "2026-12-22"), ("rec1.2", "2026-12-22"),
           ("rec2.1", "2026-12-22")])
    fixed = {A: "Corridor", B: "Room 1", C: "Room 3", D: "Room 4"}
    check("rooms.yaml put right: the two are off it",
          [r["camera"] for r in vc.merge(rows, got, fixed, "2026-12-23")],
          ["rec2.1"])
    check("and two weeks later all of it",
          vc.merge(rows, got, rooms, "2027-01-06"), [])
    check("a recorder that did not answer all day says nothing new: the "
          "blind camera stays",
          [r["camera"] for r in vc.merge(rows, {}, fixed, "2026-12-23")],
          ["rec1.3", "rec2.1"])

    vc.tidy("2027-01-02", t)
    check("no more than the last days kept",
          sorted(d for d in os.listdir(t) if d[:2] == "20"),
          ["2026-12-20", "2026-12-21", "2026-12-22", "2026-12-23"])
    old = vc.DAYS
    vc.DAYS = 2
    vc.tidy("2026-12-23", t)
    vc.DAYS = old
    check("older ones go", sorted(d for d in os.listdir(t) if d[:2] == "20"),
          ["2026-12-21", "2026-12-22", "2026-12-23"])

print("-- one bad look is no blind camera")
with tempfile.TemporaryDirectory() as t:
    at = datetime(2026, 12, 23, 11, 2)
    vc.keep(A, None, at, t)
    vc.keep(A, place(11), at.replace(minute=12), t)
    vc.keep(A, None, at.replace(minute=22), t)
    check("the picture that came after counts",
          vc.scan("2026-12-23", t)[A]["kind"], "new")
check("it never stops a pass", vc.keep(A, "not a picture", at, "\0"), None)

print("-- the AI Facility Manager")
NOW = datetime(2026, 12, 23, 9, 0)
issues = fm.camera_views({"day": "2026-12-22", "changes": rows}, NOW)
check("one issue each, the swap above the rest",
      [(i["severity"], i["title"]) for i in issues],
      [("high", "Room 1: its camera shows Corridor"),
       ("high", "Corridor: its camera shows Room 1"),
       ("medium", "Room 3: its camera gives no picture"),
       ("medium", "Room 4: its camera looks elsewhere")])
check("nothing from an old look",
      fm.camera_views({"day": "2026-12-10", "changes": rows}, NOW), [])
check("nothing where there is none (the hosted page)",
      (fm.camera_views(None, NOW), fm.load_views("no such file")), ([], None))

print()
print("%d failed" % len(fails) if fails else "all good")
raise SystemExit(1 if fails else 0)
