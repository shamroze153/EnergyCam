"""settle.py, and the day's line it is read into: who sits at a desk though the
foot of their box moved, a pass that stands to the next one, a hint beside a
look at the desk, a break that stays a break. No camera, no file of the
laptop's: python test_settle.py"""
import os
import tempfile

import pandas as pd

import progress_data as pdx
import settle

fails = []


def check(what, got, want):
    ok = got == want
    print(("ok   " if ok else "FAIL ") + what)
    if not ok:
        print("     got ", got)
        print("     want", want)
        fails.append(what)


DAY = "2026-12-22"
DESK = {"code": "nvr1.1-1", "recorder": "nvr1", "channel": 1,
        "seat": [500.0, 600.0]}
NEXT = {"code": "nvr1.1-2", "recorder": "nvr1", "channel": 1,
        "seat": [800.0, 600.0]}


def note(minute, x1, y1, x2, y2, score=0.8):
    t = pd.Timestamp(DAY + " 10:00") + pd.Timedelta(minutes=minute)
    return {"time": t.strftime("%H:%M:%S"), "room": "Room", "recorder": "nvr1",
            "channel": 1, "cx": (x1 + x2) / 2.0, "cy": (y1 + y2) / 2.0,
            "w": x2 - x1, "h": y2 - y1, "score": score, "frame_w": 1920,
            "frame_h": 1080, "at": t}


def settled(rows, desks=(DESK, NEXT)):
    return settle.settle(pd.DataFrame(rows), list(desks), pdx.SEAT_RADIUS,
                         pdx.SEAT_REACH)


# the desk's own sitter: 200 wide, 240 tall, the foot on the desk's point
usual = [note(10 * i, 400, 360, 600, 600) for i in range(10)]

print("-- somebody at a desk, the foot of their box elsewhere")
n = settled(usual + [note(100, 400, 360, 600, 720)])
check("legs shown, the head where it was: at the desk",
      (tuple(n[["fx", "fy"]].iloc[-1]), bool(n["weak"].iloc[-1])),
      ((500.0, 600.0), False))
check("only the head and shoulders over a screen: at the desk",
      tuple(settled(usual + [note(100, 400, 360, 600, 495)])[
          ["fx", "fy"]].iloc[-1]), (500.0, 600.0))
check("standing behind the chair is not sitting there",
      tuple(settled(usual + [note(100, 400, 360, 600, 780)])[
          ["fx", "fy"]].iloc[-1]), (500.0, 780.0))
check("the head an arm's length higher: somebody else, further back",
      tuple(settled(usual + [note(100, 400, 240, 600, 480)])[
          ["fx", "fy"]].iloc[-1]), (500.0, 480.0))
two = settled(usual + [note(100, 400, 360, 600, 600),
                       note(100, 410, 360, 610, 720)])
check("a desk with its sitter there takes nobody else",
      tuple(two[["fx", "fy"]].iloc[-1]), (510.0, 720.0))
less = settled(usual + [note(100, 440, 380, 640, 720)])
check("less like than that is a hint, and says so",
      (tuple(less[["fx", "fy"]].iloc[-1]), bool(less["weak"].iloc[-1])),
      ((500.0, 600.0), True))
check("a desk used seven times that day has no usual box yet",
      tuple(settled(usual[:7] + [note(100, 400, 360, 600, 720)])[
          ["fx", "fy"]].iloc[-1]), (500.0, 720.0))
check("no desks known: every note by its own foot", (lambda m: (
    list(m["fy"]), bool(m["weak"].any())))(settled(usual[:2], ())),
    ([600.0, 600.0], False))
check("nothing else of a note is touched",
      settled(usual)[list(usual[0])].equals(pd.DataFrame(usual)), True)

print("-- a pass stands to the next one")
with tempfile.TemporaryDirectory() as d:
    p = os.path.join(d, "cycles.csv")
    with open(p, "w") as fh:
        fh.write("time,seconds\n%s 10:08:00,480\n%s 10:20:00,480\n"
                 "%s 10:48:00,480\n" % (DAY, DAY, DAY))
    got = pdx.passes(DAY, p)
check("four minutes between two passes are the second one's; twenty, when the "
      "loop had stopped, are nobody's",
      [(s.strftime("%H:%M"), e.strftime("%H:%M"))
       for s, e in zip(got["start"], got["end"])],
      [("10:00", "10:08"), ("10:08", "10:20"), ("10:40", "10:48")])


def line(marks, every=10):
    """The day's line of looks `every` minutes apart, a letter a look: D at
    the desk, f there but faint (0.4), h a hint, . nobody."""
    rows, at = [], []
    for i, m in enumerate(marks):
        end = pd.Timestamp(DAY + " 10:00") + pd.Timedelta(
            minutes=every * (i + 1))
        at.append((end - pd.Timedelta(minutes=every), end))
        if m != ".":
            rows.append(dict(note(0, 400, 360, 600, 600, {
                "D": 0.8, "f": 0.4, "h": 0.27}[m]), at=end
                - pd.Timedelta(minutes=1)))
    out = pdx.timeline(DESK, pd.DataFrame(rows), pd.DataFrame(
        at, columns=["start", "end"]))
    return "".join("D" if s == "desk" else "." for _, _, s in out)


print("-- the day's line")
check("ten minutes with nobody at the desk are a break", line("DD.DD"),
      "DD.DD")
check("five minutes are the camera blinking", line("DD.DD", 5), "DDDDD")
check("a hint of somebody between two looks: they had not left",
      line("DDhDD"), "DDDDD")
check("two hints in a row beside the desk", line("DhhD"), "DDDD")
check("a hint alone is nobody", line("..h.."), ".....")
check("a hint after an empty look is nobody", line("DD.h."), "DD...")
check("somebody faint beside a sure look stays", line("Df.fD"), "DD.DD")
check("somebody faint and alone was passing", line("..f.."), ".....")

print("-- what a kept day is made of")
with tempfile.TemporaryDirectory() as d:
    held = pdx.MEMO, pdx._desks_now, pdx.day_record, dict(pdx._memo)
    worked = []
    here = [{"code": "a", "recorder": "x", "channel": 1, "seat": [10, 10]},
            {"code": "far", "recorder": "x", "channel": 2, "seat": [10, 10]}]
    who = {"code": "a", "recorder": "x", "channel": 1, "seat": [10, 10]}
    try:
        pdx.MEMO = os.path.join(d, "memo.pkl")
        pdx._desks_now = lambda: here
        pdx.day_record = lambda *a, **k: (worked.append(1) or {
            "day": DAY, "n": len(worked)}, None)
        open(os.path.join(d, DAY + ".csv"), "w").close()

        def again():
            return pdx.history(who, DAY, 5, d, {DAY: (None, None)},
                               files=lambda day: "the same files")[-1]["n"]
        check("a finished day is worked out once", (again(), again()), (1, 1))
        here.append({"code": "b", "recorder": "x", "channel": 2,
                     "seat": [90, 10]})
        check("  a desk found on another camera is nothing to it", again(), 1)
        here.append({"code": "c", "recorder": "x", "channel": 1,
                     "seat": [90, 10]})
        check("  one found beside it is: its people are shared out anew",
              (again(), again()), (2, 2))
        pdx.memo_save()
        with open(pdx.MEMO, "rb") as fh:
            import pickle
            check("  written down as the running code's", pickle.load(fh)[
                "rules"], pdx.RULES)
    finally:
        pdx.MEMO, pdx._desks_now, pdx.day_record = held[:3]
        pdx._memo.clear()
        pdx._memo.update(held[3])

print("-- read once a board, not once a person")
with tempfile.TemporaryDirectory() as d:
    import building
    p = os.path.join(d, "rooms.yaml")
    for n, name in enumerate(("One", "Two")):
        with open(p, "w") as fh:
            fh.write("rooms:\n- {name: %s, recorder: x, channels: [1, 2]}\n"
                     % name)
        os.utime(p, (n + 1, n + 1))
        got = building.cameras(p)
        got.clear()                                   # the caller's own copy
        check("the cameras' rooms, as the file stands (%s)" % name,
              building.cameras(p), {("x", 1): name, ("x", 2): name})


held, worked = pdx.timeline, []
try:
    pdx.timeline = lambda *a: worked.append(1) or [len(worked)]
    n1, n2, p1 = pd.DataFrame(), pd.DataFrame(), pd.DataFrame()
    sits = {"seat": [1, 1], "name": "A"}
    one = pdx.day_line(sits, n1, p1)
    one.append("the caller's own")
    check("a day's line asked for again is worked out once",
          (pdx.day_line(dict(sits, name="B"), n1, p1), len(worked)), ([1], 1))
    check("  another desk, other notes, other passes: its own", [
        pdx.day_line(dict(sits, seat=[1, 2]), n1, p1),
        pdx.day_line(sits, n1, p1), pdx.day_line(sits, n2, p1),
        pdx.day_line(sits, n2, pd.DataFrame())], [[2], [3], [4], [5]])
finally:
    pdx.timeline = held
    pdx._last["line"] = None
with tempfile.TemporaryDirectory() as d:
    with open(os.path.join(d, DAY + ".csv"), "w") as fh:
        fh.write("time,status,employee_id,recorder,channel,score\n"
                 "10:00:00,named,007,x,1,0.9\n10:05:00,unknown,007,x,1,0.2\n"
                 "10:10:00,named,8,x,1,0.9\n10:20:00,named,007,x,1,0.8\n")
    check("a person's own faces of the day, and nobody's where there are none",
          [list(pdx.gate_rows(DAY, e, "c", d).get("time", []))
           for e in ("007", "8", "9")],
          [["10:00:00", "10:20:00"], ["10:10:00"], []])


def slots(*parts):
    """09:00 to 10:00 in ten minutes each, from (minute, minute, kind)."""
    at = [pd.Timestamp(DAY + " 09:00") + pd.Timedelta(minutes=m)
          for m in range(-30, 121)]
    return pdx.kind_slots({"day": DAY, "line": [
        (at[a + 30], at[b + 30], k, None) for a, b, k in parts]}, 9, 10)


check("each ten minutes are what held most of them; none is not watched",
      slots((-20, 14, "desk"), (14, 27, "away"), (27, 30, "desk"),
            (45, 90, "seen")),
      ["desk", "away", "away", "unwatched", "seen", "seen"])
check("two alike: the one that came first", slots((0, 5, "a"), (5, 10, "b"))[
    0], "a")

print("-- the desks are found from finished days")
import desk_seats                                               # noqa: E402
import seat_map                                                 # noqa: E402
from datetime import date, timedelta                            # noqa: E402
with tempfile.TemporaryDirectory() as d:
    back = [(date.today() - timedelta(days=k)).isoformat()
            for k in range(0, 12)]
    work = [x for x in back if date.fromisoformat(x).weekday() < 5]
    for x in back:
        open(os.path.join(d, x + ".csv"), "w").close()
    asked, held = [], (seat_map.load, seat_map.seats, seat_map.passes_in)
    try:
        seat_map.load = lambda days, hours, folder: asked.append(days)
        seat_map.seats = lambda *a, **k: {}
        seat_map.passes_in = lambda *a, **k: 1
        desk_seats.find_desks(back[0], folder=d)
        desk_seats.find_desks(work[3], folder=d)
    finally:
        seat_map.load, seat_map.seats, seat_map.passes_in = held
    done = [x for x in work if x < back[0]]
    check("today's half morning moves no desk", asked[0], done[:5][::-1])
    check("a day gone by is its own", asked[1][-1], work[3])

print()
print("%d failed" % len(fails) if fails else "all passed")
raise SystemExit(1 if fails else 0)
