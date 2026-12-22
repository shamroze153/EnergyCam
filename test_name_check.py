"""Is the named person the one who sits there (name_check.py).

    python test_name_check.py
"""
import csv
import os
import tempfile

import numpy as np

import desks_data
import name_check as nc

fails = []


def check(what, got, want=True):
    ok = got == want
    print("%s  %s%s" % ("ok  " if ok else "FAIL", what,
                        "" if ok else "  got %r, want %r" % (got, want)))
    if not ok:
        fails.append(what)


print("-- one name's status")
check("first of everybody and clearly: proven",
      nc.judge(0.50, 1, 0.20, 0, 0, 0, 20), "proven")
check("most clear faces theirs: proven, whatever the mean says",
      nc.judge(0.20, 3, 0.25, 8, 2, 10, 20), "proven")
check("near the top, not clear: backed",
      nc.judge(0.27, 2, 0.29, 0, 1, 1, 20), "backed")
check("somebody else far ahead: against",
      nc.judge(0.03, 104, 0.63, 0, 13, 13, 17), "against")
check("the clear faces are another's: against, even with the person near",
      nc.judge(0.22, 4, 0.28, 0, 9, 10, 40), "against")
check("faces like nobody: silent, never against",
      nc.judge(-0.11, 447, 0.13, 0, 0, 0, 61), "silent")
check("a handful of faces: none", nc.judge(0.0, 300, 0.6, 0, 3, 3, 4), "none")
check("few faces, like two people as much as one: silent, not against",
      nc.judge(0.11, 109, 0.32, 0, 1, 3, 20, lead=0.01), "silent")
check("  somebody's in particular: against",
      nc.judge(0.10, 105, 0.35, 0, 2, 5, 14, lead=0.09), "against")
check("  of hardly any faces not even then, unless three are plainly theirs",
      [nc.judge(0.10, 105, 0.35, 0, n, 3, 6, lead=0.09) for n in (1, 3)],
      ["silent", "against"])
check("  somebody known by the studio photo alone is not held for being "
      "unlike it; where the faces are another's, still",
      [nc.judge(0.20, 27, 0.42, 0, 25, 68, 244, lead=0.05, met=False),
       nc.judge(0.20, 27, 0.42, 0, 60, 68, 244, lead=0.05, met=False)],
      ["silent", "against"])
check("a clear face or two of the person named: never against",
      nc.judge(0.18, 13, 0.32, 2, 0, 2, 24, lead=0.09), "silent")

print("-- names against faces")
rng = np.random.default_rng(3)
who = rng.normal(size=(40, 128)).astype(np.float32)
who /= np.linalg.norm(who, axis=1, keepdims=True)
ids = ["%05d" % i for i in range(40)]


def seen(i, n, noise=0.05):
    return [who[i] + rng.normal(size=128) * noise for _ in range(n)]


faces = {"a.1-1": seen(1, 12), "a.1-2": seen(9, 12), "a.1-3": seen(3, 2),
         "a.1-4": [rng.normal(size=128) for _ in range(12)]}
names = {"a.1-1": ids[1], "a.1-2": ids[2], "a.1-3": ids[3], "a.1-4": ids[4],
         "a.1-5": "99999"}
rows = nc.judge_all(names, faces, ids, who, lambda f: f.mean(axis=0)
                    / np.linalg.norm(f.mean(axis=0)))
check("right, wrong, too few, and somebody with no picture",
      [rows[c]["status"] for c in ("a.1-1", "a.1-2", "a.1-3", "a.1-5")],
      ["proven", "against", "none", "none"])
check("  noise never proves a name", rows["a.1-4"]["status"] != "proven")
wrong = [nc.judge_all({c: ids[(i + s) % 40]}, faces, ids, who, lambda f:
                      f.mean(axis=0) / np.linalg.norm(f.mean(axis=0)))
         [c]["status"] for c, i in (("a.1-1", 1), ("a.1-2", 9))
         for s in range(1, 40)]
check("  78 wrong names on purpose: not one proven", "proven" in wrong, False)

print("-- which days' faces a desk is judged by")
per = {("a", "2026-12-20"): [1] * 3, ("a", "2026-12-01"): [2] * 4,
       ("a", "2026-11-24"): [9] * 4, ("b", "2026-12-15"): [1] * 25,
       ("b", "2026-12-01"): [2] * 4, ("c", "2026-12-01"): [2] * 4}
got = nc.evidence(per, {"a": "2026-11-25", "b": "2026-11-25",
                        "c": "2026-12-10"}, "2026-12-22")
check("few faces of late: the older ones too, only since the name was given",
      got["a"], [1] * 3 + [2] * 4)
check("  enough of late: those alone; named since then: never an earlier "
      "sitter's", (len(got["b"]), "c" in got), (25, False))
with tempfile.TemporaryDirectory() as d:
    path = os.path.join(d, "n.csv")
    with open(path, "w", newline="", encoding="utf-8") as fh:
        csv.writer(fh).writerows([
            ["code", "employee_id", "name", "at"],
            ["a", "7", "N", "2026-11-25 10:00:00"],
            ["a", "7", "N", "2026-12-20 10:00:00"],
            ["b", "7", "N", "2026-11-25 10:00:00"], ["b", "", "", "2026-12-01"],
            ["b", "7", "N", "2026-12-05 10:00:00"],
            ["c", "8", "N", "2026-12-05 10:00:00"], ["c", "", "", "2026-12-06"]])
    check("  a name said again keeps its day; given anew starts again; a "
          "cleared one has none", nc.given_on(path),
          {"a": "2026-11-25", "b": "2026-12-05"})

print("-- held, and let go")
p2 = ("a.1-2", ids[2])
check("against is held", nc.holds(rows, set(), set()), {p2})
check("  a person said it is right: not held", nc.holds(rows, set(), {p2}),
      set())
quiet = {"a.1-2": dict(rows["a.1-2"], status="silent")}
check("  held stays held while the faces say nothing",
      (nc.holds(quiet, {p2}, set()), nc.holds(quiet, set(), set())),
      ({p2}, set()))
check("  held is let go once the faces speak for it", nc.holds(
    {"a.1-2": dict(rows["a.1-2"], status="backed")}, {p2}, set()), set())

with tempfile.TemporaryDirectory() as d:
    path = os.path.join(d, "desk_names.csv")
    held = os.path.join(d, os.path.basename(desks_data.HELD))

    def write(p, rows_):
        with open(p, "w", newline="", encoding="utf-8") as fh:
            csv.writer(fh).writerows(rows_)

    base = [["code", "employee_id", "name", "at"],
            ["a.1-1", "00001", "N1", "2026-12-01 10:00:00"],
            ["a.1-2", "00002", "N2", "2026-12-01 10:00:00"]]
    write(path, base)
    check("no file of held names: every name stands",
          sorted(desks_data.load_desk_names(path)), ["a.1-1", "a.1-2"])
    write(held, [["code", "employee_id", "why", "at"],
                 ["a.1-2", "00002", "x", "2026-12-22 09:00:00"]])
    check("a held name is as if not given, and never lost",
          (sorted(desks_data.load_desk_names(path)),
           desks_data.load_desk_names(path, held=True)["a.1-2"][0]),
          (["a.1-1"], "00002"))
    write(path, base + [["a.1-2", "00002", "N2", "2026-12-22 15:00:00"]])
    check("  named again by hand since: it stands",
          "a.1-2" in desks_data.load_desk_names(path))
    write(path, base + [["a.1-2", "00007", "N7", "2026-12-22 08:00:00"]])
    check("  the hold is on that person at that desk, on nobody else",
          desks_data.load_desk_names(path)["a.1-2"][0], "00007")
    nc.release("a.1-2", "2", held)
    check("  released, by the number however it is written",
          nc.held_rows(held), [])

print("-- a finished day is worked out once (progress_data.kept_day)")
import progress_data as pdx                                  # noqa: E402
with tempfile.TemporaryDirectory() as d:
    kept_, did = (pdx.MEMO, dict(pdx._memo)), []
    pdx.MEMO = os.path.join(d, "memo.pkl")

    def day_(made):
        return pdx.kept_day("desk", "2026-12-21", "a.1-1", made,
                            lambda: did.append(made) or {"desk_min": made})
    try:
        one = day_(5)
        one["desk_min"] = 99                       # the caller's own copy
        check("the same day made of the same things: worked out once, and no "
              "caller changes what is kept", (day_(5), did),
              ({"desk_min": 5}, [5]))
        check("  a file, a neighbour or its place changed: once more",
              (day_(6), did), ({"desk_min": 6}, [5, 6]))
        check("  written, and there after a restart",
              (pdx.memo_save(datetime_ := __import__("datetime").datetime(
                  2026, 12, 22)), pdx._memo.update(path=None, kept=None),
               day_(6), did), (True, None, {"desk_min": 6}, [5, 6]))
        day_(7)
        pdx.memo_save(datetime_.replace(year=2027))
        check("  old days are let go", len(pdx._memo["kept"]), 0)
        rules, pdx._rules = pdx._rules, lambda: "new code"
        day_(8)
        pdx._rules = rules
        pdx.memo_save(datetime_)
        pdx._rules = lambda: "newer code"
        pdx._memo.update(path=None, kept=None)
        check("  new code keeps nothing of the old", (day_(8), did[-1],
                                                      len(did)),
              ({"desk_min": 8}, 8, 5))
        pdx._rules = rules
        # ... and the days of everybody's week (22 Dec: 163 people's last
        # four, with every pass)
        ran, summary = [], pdx.day_summary
        pdx.day_summary = lambda p, day, n, q, h: ran.append(day) or {
            "day": day, "line": [], "first": None, "last": None}
        try:
            two, me = ["2026-12-21", "2026-12-22"], {"code": "a.1-1",
                                                     "seat": [1, 2]}

            def week_(who):
                return pdx.week(who, two, (10, 20), {x: ([], []) for x in two},
                                lambda x: None if x == two[1] else ("f", x),
                                (8, 9))
            first = week_(me)
            check("the week: a finished day once, today's every time, the "
                  "strip beside it",
                  (week_(me) == first, ran, len(first[0]["slots"])),
                  (True, [two[0], two[1], two[1]], 6))
            week_(dict(me, seat=[9, 9]))
            check("  a desk that moved: worked out again", ran[3:], two)
        finally:
            pdx.day_summary = summary
        a = os.path.join(d, "2026-12-21.csv")
        was = pdx.day_files("2026-12-21", d)
        open(a, "w").write("x")
        check("  what a day is made of changes with its file",
              was == pdx.day_files("2026-12-21", d), False)
    finally:
        pdx.MEMO = kept_[0]
        pdx._memo.clear()
        pdx._memo.update(kept_[1])

print("-- as people come in (gate_ada.desks_too)")
import desk_ada                                              # noqa: E402
import gate_ada                                              # noqa: E402
import seat_days                                             # noqa: E402
from datetime import datetime                                # noqa: E402
did = []
kept = (desk_ada.embed_desk_pictures, seat_days.run, nc.run,
        gate_ada.NAMES_LOOKED)
desk_ada.embed_desk_pictures = lambda: did.append("pics")
nc.run = lambda *a: did.append("names")


def broken(days):
    did.append("seats %s" % days[0])
    raise OSError("locked")


seat_days.run = broken
try:
    with tempfile.TemporaryDirectory() as d:
        gate_ada.NAMES_LOOKED = os.path.join(d, "n.csv")
        ran = gate_ada.desks_too(["2026-12-22"], datetime(2026, 12, 22, 11))
        check("pictures, desks, names; one failing stops none",
              (did, ran), (["pics", "seats 2026-12-22", "names"],
                           ["the desks' pictures", "every name"]))
        open(gate_ada.NAMES_LOOKED, "w").close()
        del did[:]
        gate_ada.desks_too(["2026-12-22"], datetime(2026, 12, 22, 22, 45))
        check("  near the night's own reading no pictures; names looked at a "
              "moment ago wait", did, ["seats 2026-12-22"])
finally:
    (desk_ada.embed_desk_pictures, seat_days.run, nc.run,
     gate_ada.NAMES_LOOKED) = kept

print()
print("%d failed" % len(fails) if fails else "all passed")
raise SystemExit(1 if fails else 0)
