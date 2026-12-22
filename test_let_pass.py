"""What is let pass is written down (let_pass.py), and said when it lasts."""
import ast
import os
import shutil
import sys
import tempfile
from datetime import datetime

import facility_manager as fm
import let_pass as lp

FAILED = []
NOW = datetime(2026, 12, 23, 12, 0).timestamp()


def check(what, got, want=True):
    ok = got == want
    print("%s %s%s" % ("OK  " if ok else "FAIL", what,
                       "" if ok else "  -> got %r, wanted %r" % (got, want)))
    if not ok:
        FAILED.append(what)


def fail(path, error, now):
    try:
        raise error
    except Exception:                                       # noqa: BLE001
        return lp.note(path, now)


def test_note(path):
    check("no failure in hand: nothing written", lp.note(path), False)
    check("a file not there yet is no failure",
          fail(path, FileNotFoundError("x"), NOW), False)
    check("the first is written at once",
          fail(path, ValueError("not a number"), NOW), True)
    check("the same again within the hour is counted, not written",
          [fail(path, ValueError("not a number"), NOW + 60 * k)
           for k in (1, 2, 3)], [False] * 3)
    check("  and an hour on, written with how often it came",
          (fail(path, ValueError("not a number"), NOW + 3700),
           [r["times"] for r in lp.load(path)]), (True, ["1", "4"]))
    fail(path, KeyError("rtsp://admin:hunter2@10.0.0.1/ch1"), NOW)
    fail(path, TypeError("bad\npassword is hunter2"), NOW)
    text = open(path, encoding="utf-8").read()
    check("an address or a password never", "hunter2" in text, False)
    row = lp.load(path)[0]
    check("where, what, by which program",
          (row["file"], row["function"], row["kind"], row["message"],
           row["program"].startswith("test_"), list(row)),
          ("test_let_pass.py", "fail", "ValueError", "not a number", True,
           lp.FIELDS))
    check("a test's own failures stay out of the laptop's file",
          fail(None, RuntimeError("on purpose"), NOW), False)


def test_never_raises(folder):
    check("a file that cannot be written is let pass too",
          fail(os.path.join(folder, "no", "such", "place.csv"),
               OSError("disk"), NOW), False)


def test_size(folder):
    path = os.path.join(folder, "big.csv")
    was, lp.BIGGEST = lp.BIGGEST, 2000
    try:
        for k in range(120):
            fail(path, ValueError("again"), NOW + 4000 * (k + 10))
    finally:
        lp.BIGGEST = was
    rows = lp.load(path)
    check("it never grows for ever: the older half goes, the head stays",
          (os.path.getsize(path) < 2300, len(rows) > 5,
           rows[-1]["when"] > rows[0]["when"] and "when" not in
           [r["when"] for r in rows]), (True, True, True))


def row(when, kind="ValueError", times=1, f="closed_view.py", fn="step"):
    return {"when": when, "program": "room_loop.py", "file": f, "line": "9",
            "function": fn, "kind": kind, "times": str(times),
            "message": "a name nobody should see"}


def test_last_day():
    now = datetime(2026, 12, 23, 12, 0)
    rows = [row("2026-12-22 11:00:00"),                      # over a day ago
            row("2026-12-22 23:10:00", times=2),
            row("2026-12-23 09:00:00", times=30),
            row("2026-12-23 11:59:00", times=5),
            row("2026-12-23 08:00:00", "OSError", f="ac_view.py")]
    got = lp.last_day(rows, now)
    check("the last day's, each place once, the most often first",
          [(g["file"], g["times"], g["hours"], g["last"]) for g in got],
          [("closed_view.py", 37, 3, "2026-12-23 11:59:00"),
           ("ac_view.py", 1, 1, "2026-12-23 08:00:00")])
    check("it keeps failing: three different hours",
          [g["file"] for g in lp.keeps(rows, now)], ["closed_view.py"])
    check("no file, no rows (the hosted page)",
          (lp.load("no_such_file.csv"), lp.keeps([], now)), ([], []))
    said = fm.parts_failing(lp.keeps(rows, now))
    check("the Facility Manager says so: which, how often; never the message",
          (len(said), said[0]["severity"], said[0]["title"],
           "37 times in 3 hours" in said[0]["evidence"][0]["value"],
           "nobody should see" in str(said)),
          (1, "low", "One part of the system keeps failing behind the page",
           True, False))
    check("  and nothing when nothing does", fm.parts_failing([]), [])


def silent(source):
    """Lines of each `except Exception` that neither says nor writes what it
    caught, nor raises it."""
    out = []
    for x in ast.walk(ast.parse(source)):
        if not (isinstance(x, ast.ExceptHandler) and (
                x.type is None or getattr(x.type, "id", "") == "Exception")):
            continue
        calls = {getattr(n.func, "attr", getattr(n.func, "id", ""))
                 for n in ast.walk(x) if isinstance(n, ast.Call)}
        if not calls & {"note", "print", "print_exc", "append", "say"} \
                and not any(isinstance(n, ast.Raise) for n in ast.walk(x)):
            out.append(x.lineno)
    return out


def test_the_loop_tells():
    check("a silent except is found", silent(
        "try:\n    a()\nexcept Exception:\n    pass\n"
        "try:\n    a()\nexcept Exception:\n    let_pass.note()\n"), [3])
    parts = ("progress_track progress_follow seat_faces desk_watch "
             "desk_activity cctv_faces entrance_watch face_sweep closed_view "
             "ac_view night_mail alerts twin_watch water_tank gate_count "
             "gate_ada adaface asset_history chatbot desk_face_name "
             "desk_match desk_pages desks_data entrance_backfill faces "
             "fixed_things places_day progress_data reid twin_rooms "
             "weekly_report").split()
    check("no part of the loop, of presence or of the page fails in silence",
          [(p, silent(open(p + ".py", encoding="utf-8").read()))
           for p in parts
           if silent(open(p + ".py", encoding="utf-8").read())], [])
    page = open("rooms_dashboard.py", encoding="utf-8").read()
    check("  the page: all but the demo's switch and a secret not set",
          len(silent(page)), 2)
    check("  and \"could not be drawn\" is written down",
          "let_pass.note()" in page[page.index("def guarded("):
                                    page.index("def boot_screen(")])
    check("the file never goes into git",
          "let_pass.csv" in open(".gitignore", encoding="utf-8").read())


if __name__ == "__main__":
    here = tempfile.mkdtemp()
    try:
        test_note(os.path.join(here, "a.csv"))
        test_never_raises(here)
        test_size(here)
    finally:
        shutil.rmtree(here, ignore_errors=True)
    test_last_day()
    test_the_loop_tells()
    print("\n%s" % ("ALL OK" if not FAILED
                    else "%d failed: %s" % (len(FAILED), "; ".join(FAILED))))
    sys.exit(1 if FAILED else 0)