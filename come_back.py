"""Will anybody come back? What a room's own last weeks say when it empties.

22 Dec 2026 (Shamroze: "tumhe pata hoga kaun se room mein kitne log baithte
hain, kitne ghar chale gaye ... to uski tayyari kar sakte ho ke bas ab AC band
kar dena chahiye"). A room with an AC that stands empty at 18:30 is told of
after 45 minutes, because somebody may be in a meeting. Some rooms are done by
then every evening and some never are, so 45 minutes is too long for the first
and says nothing of the second.

Measured on four weeks (54 rooms, 3,541 emptyings; a return = somebody there
for 25 minutes or more within the hour after the first ten):

  * by the clock: 60 to 80% are back within the hour till 19:00, a third
    after it;
  * the room's own past emptyings at that time of day, pulled towards the
    building's where they are few, say it well: tried on ten days they had not
    seen, "20 to 30%" came back 24% of the time, "over 80%" 86%;
  * who has gone home does NOT help (faces at the gate, names at desks): too
    few of a room's people are named, and a face going out of the gate at 19:00
    is as often a dinner as the end of a day. So no name is used here.

`table` learns, `chance` answers, `sooner` shortens the wait before an alert.
Every night: python come_back_learn.py (night_jobs.py). Rooms and shares only.
Pure but for `load`; without a table nothing changes.
"""
import json
import os
from datetime import datetime, timedelta, timezone

PKT = timezone(timedelta(hours=5))
LOCAL = "come_back.json"
CODE = "_come_back"         # its progress_days row, for the hosted page
STAY = 25                   # minutes: somebody back, not somebody passing (one
#                             look with a person in it holds a room ~12)
AFTER, WITHIN = 10, 60      # empty this long already; back within this long
NEAR = 90                   # a room's emptyings this many minutes round
WIDE = 60                   # the building's
PULL = 4                    # how many of the building's stand beside them
DAYS = 20                   # working days learnt from
SURE = 0.25                 # said to be done: at most this share comes back
SOON = 10                   # minutes: the wait then, as after hours
TRIED_LEAST, TRIED_WORST = 20, 0.35     # or the table is not used
OLD = 10                    # days: nor one older than this
WORDS = "usually nobody is back within the hour"

TABLE = None


# ------------------------------------------------------------------ learning

def emptyings(mins):
    """[(minute it emptied, minute somebody was back or None)] of one room's
    day, from its people a minute from midnight on (past the next midnight;
    None = unwatched). One whose next hour was not watched is left out."""
    a, stays, begin = list(mins), [], None
    for i, x in enumerate(a + [0]):
        if x is not None and x >= 1:
            begin = i if begin is None else begin
        elif begin is not None and (x is not None or i == len(a)):
            stays.append((begin, i))
            begin = None
    stays = [s for s in stays if s[1] - s[0] >= STAY]
    out = []
    for k, (_, end) in enumerate(stays):
        back = stays[k + 1][0] if k + 1 < len(stays) else None
        if end >= 1440 or (back is not None and back - end <= AFTER):
            continue
        if any(x is None for x in a[end:end + AFTER + WITHIN]):
            continue
        out.append((end, back))
    return out


def _back(end, back):
    return back is not None and back - end <= AFTER + WITHIN


def _share(own, every, minute):
    """The share of `own` [(minute, back or not)] near this time of day that
    came back, with PULL of the building's beside them."""
    b = [v for m, v in every if abs(m - minute) <= WIDE]
    base = (sum(b) + 1.0) / (len(b) + 2.0)
    x = [v for m, v in own if abs(m - minute) <= NEAR]
    return (sum(x) + PULL * base) / (len(x) + PULL), len(x)


def _pairs(days):
    """{room: [(minute, back or not)]} of {day: {room: emptyings}}."""
    out = {}
    for per in days.values():
        for room, got in per.items():
            out.setdefault(room, []).extend((e, _back(e, b)) for e, b in got)
    return out


def tried(days, frm=10):
    """How it does on days it has not seen: each day from the `frm`th on,
    foreseen from those before it. {"n": times it said "done" between 10:00
    and midnight, "back": the share that came back all the same}."""
    order, said = sorted(days), []
    for i in range(frm, len(order)):
        past = _pairs({d: days[d] for d in order[:i]})
        every = [p for v in past.values() for p in v]
        for room, got in days[order[i]].items():
            for e, b in got:
                if e >= 600 and _share(past.get(room, ()), every, e)[0] \
                        <= SURE:
                    said.append(_back(e, b))
    return {"n": len(said),
            "back": round(sum(said) / float(len(said)), 3) if said else None}


def table(days, today):
    """{day: {room: emptyings}} -> what `chance` reads: the share back within
    the hour for each room and half hour it may empty in."""
    past = {d: v for d, v in days.items()}
    by_room = _pairs(past)
    every = [p for v in by_room.values() for p in v]
    return {"day": today, "days": len(past), "tried": tried(past),
            "rooms": {r: [round(_share(v, every, s * 30 + 15)[0], 2)
                          for s in range(48)]
                      for r, v in sorted(by_room.items())}}


# ------------------------------------------------------------------- answers

def trusted(t, today=None):
    """A table that did well on days it had not seen, and is not old."""
    try:
        if t["tried"]["n"] < TRIED_LEAST or t["tried"]["back"] > TRIED_WORST:
            return False
        if today is not None and (
                datetime.strptime(today, "%Y-%m-%d")
                - datetime.strptime(t["day"], "%Y-%m-%d")).days > OLD:
            return False
        return bool(t["rooms"])
    except (KeyError, TypeError, ValueError):
        return False


def use(t, today=None):
    """Answer from this table from now on; one not to be trusted, from none."""
    global TABLE
    TABLE = t if trusted(t, today) else None
    return TABLE


def chance(room, since):
    """The share of times somebody was back in `room` within the hour when it
    emptied at this time of day; None where it cannot be said (no table, a
    room it does not know, a weekend)."""
    if TABLE is None or since is None or since != since:
        return None
    try:
        at = since.astimezone(PKT)
        if at.weekday() > 4:
            return None
        return TABLE["rooms"][room][at.hour * 2 + at.minute // 30]
    except (KeyError, IndexError, TypeError, ValueError, AttributeError):
        return None


def done(room, since):
    """Usually nobody comes back to it now."""
    p = chance(room, since)
    return p is not None and p <= SURE


def sooner(wait, room, since, running):
    """The minutes to wait before saying an empty room is cooled: SOON where a
    camera sees the unit running and usually nobody comes back, else `wait`.
    Never longer than `wait`, and a room never told of stays so."""
    if not wait or not running or not done(room, since):
        return wait
    return min(wait, SOON)


# --------------------------------------------------------------- the night's file

_read = [None]


def load(path=LOCAL, today=None):
    """Take the night's table, if it is another than the one in use."""
    try:
        at = os.path.getmtime(path)
        if _read[0] == (path, at, today):
            return TABLE
        with open(path, encoding="utf-8") as fh:
            t = json.load(fh)
    except (OSError, ValueError):
        return use(None)
    _read[0] = (path, at, today)
    return use(t, today)
