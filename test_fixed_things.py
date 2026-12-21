"""Things taken for people (fixed_things.py).

    python test_fixed_things.py
"""
import os
import tempfile

import numpy as np
import pandas as pd

import fixed_things as ft

fails = []


def check(what, got, want=True):
    ok = got == want
    print("%s  %s%s" % ("ok  " if ok else "FAIL", what,
                        "" if ok else "  got %r, want %r" % (got, want)))
    if not ok:
        fails.append(what)


def note(day, hour, cx, cy, w, h, score, rec="nvr1", ch=1, fw=1920, fh=1080):
    return {"day": "2026-12-%02d" % day, "room": "R",
            "at": pd.Timestamp("2026-12-%02d %02d:10" % (day, hour)),
            "recorder": rec, "channel": ch, "cx": cx, "cy": cy, "w": w,
            "h": h, "score": score, "frame_w": fw, "frame_h": fh}


rng = np.random.default_rng(1)


def jit(v, by):
    return float(v + rng.uniform(-by, by))


print("-- what is a thing")
bottle = [note(d, h, jit(147, 2), jit(813, 4), jit(160, 5), jit(233, 8),
               jit(0.4, 0.1)) for d in range(10, 16) for h in (9, 13, 18, 22)]
got = ft.spots(pd.DataFrame(bottle))
check("the same box on six days, at all hours, unsure: a thing",
      [(t["recorder"], t["channel"], t["days"], t["boxes"]) for t in got],
      [("nvr1", 1, 6, 24)])
check("  its box is kept as shares of the picture",
      [round(v, 2) for v in got[0]["box"]], [0.03, 0.64, 0.12, 0.86])
sitter = [note(d, h, jit(900, 45), jit(500, 40), jit(180, 40), jit(260, 50),
               jit(0.8, 0.1)) for d in range(10, 16) for h in range(9, 20)]
check("somebody at a desk is not: their box is never twice the same",
      ft.spots(pd.DataFrame(sitter)), [])
sure = [dict(n, score=0.85) for n in bottle]
check("nor one the detector is sure of", ft.spots(pd.DataFrame(sure)), [])
chair = [note(d, h, 900, 500, 180, 260, 0.35)
         for d in range(10, 16) for h in (9, 21)]
check("an empty chair that somebody uses is left alone",
      ft.spots(pd.DataFrame(chair + sitter)), [])
check("two days are too few",
      ft.spots(pd.DataFrame([n for n in bottle if n["day"] < "2026-12-12"])),
      [])
check("and always at one hour is no proof",
      ft.spots(pd.DataFrame([dict(n, at=n["at"].replace(hour=9))
                             for n in bottle])), [])
check("no notes, no things", ft.spots(pd.DataFrame()), [])

print("-- what is left out")
box = lambda cx, cy, w, h, s: (cx - w / 2, cy - h / 2, cx + w / 2,
                               cy + h / 2, s)
shape = (1080, 1920, 3)
things = got
check("the thing itself",
      ft.is_thing(box(148, 812, 162, 235, 0.45), shape, things) is not None)
check("  in a picture of another size too",
      ft.is_thing(box(49.3, 270.7, 54, 78.3, 0.45), (360, 640), things)
      is not None)
check("somebody standing in front of it is counted",
      ft.is_thing(box(160, 760, 210, 420, 0.45), shape, things), None)
check("  and somebody in its very place whom the detector is sure of",
      ft.is_thing(box(148, 812, 162, 235, 0.9), shape, things), None)

print("-- the loop's side")
with tempfile.TemporaryDirectory() as tmp:
    ft.FILE = os.path.join(tmp, "things.json")
    ft.SEEN = os.path.join(tmp, "seen.json")
    two = [box(148, 812, 162, 235, 0.45), box(900, 500, 180, 260, 0.8)]
    check("no file, nothing left out", ft.drop(two, shape, ("nvr1", 1)), two)
    ft._write(ft.FILE, things)
    check("the thing goes, the person stays",
          ft.drop(two, shape, ("nvr1", 1), today="2026-12-22"), two[1:])
    check("  another camera's are not touched",
          ft.drop(two, shape, ("nvr1", 2)), two)
    check("  the day it was met is kept",
          list(ft._read(ft.SEEN, {}).values()), ["2026-12-22"])
    check("a broken file stops nothing",
          (open(ft.FILE, "w").write("{"), ft.drop(two, shape,
                                                  ("nvr1", 1)))[1], two)
    ft._write(ft.FILE, [{"recorder": "nvr1", "channel": 1}])
    os.utime(ft.FILE, (1, 1))
    check("  nor one with something missing",
          ft.drop(two, shape, ("nvr1", 1)), two)

print("-- from night to night")
seen = {ft.name(things[0]): "2026-12-25"}
later = ft.merged(things, [], seen, "2026-12-30")
check("a thing still met is remembered", [t["last"] for t in later],
      ["2026-12-25"])
check("one not met for twelve days is forgotten",
      ft.merged(things, [], {}, "2026-12-30"), [])
check("found again, it is the same one", len(ft.merged(
    things, [dict(things[0], box=[v + 0.001 for v in things[0]["box"]])],
    seen, "2026-12-26")), 1)

print("\n%s" % ("all passed" if not fails else
                "%d failed: %s" % (len(fails), fails)))
raise SystemExit(1 if fails else 0)
