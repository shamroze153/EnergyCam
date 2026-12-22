"""Will anybody come back (come_back.py).

    python test_come_back.py
"""
import json
import os
import tempfile
from datetime import datetime, timedelta

import alerts
import come_back as cb
import room_loop

fails = []


def check(what, got, want=True):
    ok = got == want
    print("%s  %s%s" % ("ok  " if ok else "FAIL", what,
                        "" if ok else "  got %r, want %r" % (got, want)))
    if not ok:
        fails.append(what)


def day(*stays, dark=()):
    a = [0] * 1860
    for frm, to in stays:
        a[frm:to] = [2] * (to - frm)
    for frm, to in dark:
        a[frm:to] = [None] * (to - frm)
    return a


print("-- one day's emptyings")
check("emptied, and back later", cb.emptyings(day((600, 700), (760, 1100))),
      [(700, 760), (1100, None)])
check("a passer-by is nobody coming back",
      cb.emptyings(day((600, 700), (720, 732))), [(700, None)])
check("back within ten minutes: it never emptied",
      cb.emptyings(day((600, 700), (708, 800))), [(800, None)])
check("the next hour not watched: left out",
      cb.emptyings(day((600, 700), dark=((740, 900),))), [])
check("a camera dark for a while with people in it: they stay, as one stay",
      cb.emptyings(day((600, 640), (660, 700), dark=((640, 660),))),
      [(700, None)])
check("nobody all day", cb.emptyings(day()), [])

print("-- what is learnt")
# "Early" is done by 18:40 every evening, "Late" is back every time
start = datetime(2026, 11, 23)
days = {}
for i in range(28):
    d = start + timedelta(days=i)
    if d.weekday() < 5:
        days[d.strftime("%Y-%m-%d")] = {
            "Early": cb.emptyings(day((600, 800), (830, 1120))),
            "Late": cb.emptyings(day((600, 800), (830, 1120), (1150, 1300)))}
t = cb.table(days, "2026-12-21")
at = lambda r, h, m=0: t["rooms"][r][h * 2 + m // 30]
check("the room that is done, and the one that is not, at 18:30",
      (at("Early", 18, 30) <= cb.SURE, at("Late", 18, 30) > 0.8), (True, True))
check("  and early in the afternoon neither is", at("Early", 13) > 0.8)
check("tried on the days it had not seen: said, and right",
      (t["tried"]["n"] >= cb.TRIED_LEAST, t["tried"]["back"]), (True, 0.0))
check("a room seen once leans on the building",
      0.2 < cb._share([(1120, False)], [(1120, True), (1120, False)] * 20,
                      1120)[0] < 0.5)

print("-- what it answers")
now = datetime(2026, 12, 22, 18, 45, tzinfo=cb.PKT)
check("no table: nothing is said, no wait changes",
      (cb.chance("Early", now), cb.sooner(45, "Early", now, True)), (None, 45))
cb.use(t, "2026-12-22")
check("done, its unit running: ten minutes",
      cb.sooner(45, "Early", now, True), 10)
check("  its unit not read, or off: as before",
      cb.sooner(45, "Early", now, False), 45)
check("  a wait already shorter stays", cb.sooner(5, "Early", now, True), 5)
check("  a room never told of stays so", cb.sooner(None, "Early", now, True),
      None)
check("somebody usually comes back: the whole wait",
      cb.sooner(45, "Late", now, True), 45)
check("a room it does not know, no time, a Saturday: not said",
      (cb.chance("New", now), cb.chance("Early", None),
       cb.chance("Early", now + timedelta(days=4))), (None, None, None))
check("a time in UTC is read by the office's clock", cb.chance(
    "Early", now.astimezone(cb.timezone.utc)), cb.chance("Early", now))

print("-- a table not to be trusted")
for what, bad in (("wrong too often", dict(t, tried={"n": 50, "back": 0.5})),
                  ("too little tried", dict(t, tried={"n": 5, "back": 0.0})),
                  ("never tried", dict(t, tried={"n": 0, "back": None})),
                  ("three weeks old", dict(t, day="2026-12-01")),
                  ("none", None), ("broken", {"rooms": 3})):
    check("  %s: not used" % what, cb.use(bad, "2026-12-22"), None)

print("-- the file")
folder = tempfile.mkdtemp()
path = os.path.join(folder, "come_back.json")
check("no file: none", cb.load(path, "2026-12-22"), None)
with open(path, "w") as fh:
    json.dump(t, fh)
cb.load(path, "2026-12-22")
check("the night's file is taken", cb.done("Early", now))
os.remove(path)
check("  gone again: none", (cb.load(path, "2026-12-22"), cb.TABLE),
      (None, None))

print("-- in the loop")
hours = {"operations": {"days": ["mon", "tue", "wed", "thu", "fri"],
                        "start": "10:00", "end": "20:00"},
         "off_hours_empty_after_minutes": 10}


def room(name, state="on"):
    r = room_loop.Room({"name": name, "recorder": "dvr2", "channels": [3],
                        "ac": "visible", "empty_after_minutes": 45})
    r.observe(2, 1, now - timedelta(minutes=60), state)
    r.observe(0, 1, now - timedelta(minutes=14), state)
    r.observe(0, 1, now, state)
    return r


a, b = room("Early"), room("Late")
check("without the table both wait 45 minutes", (
    a.due_for_check(now, hours), b.due_for_check(now, hours)), (False, False))
cb.use(t, "2026-12-22")
check("with it the one that is done is told of, the other waits", (
    a.due_for_check(now, hours), b.due_for_check(now, hours)), (True, False))
check("  a unit nobody reads is not told of sooner",
      room("Early", None).due_for_check(now, hours), False)
check("Slack says why, in one line", (
    cb.WORDS in alerts.room_brief(a, now), "\n" in alerts.room_brief(a, now),
    cb.WORDS in alerts.room_brief(b, now)), (True, False, False))
cb.use(None)
check("  and without the table as before",
      cb.WORDS in alerts.room_brief(a, now), False)

print()
print("%d failed" % len(fails) if fails else "all passed")
raise SystemExit(1 if fails else 0)