"""Office use: how full a campus is, as large companies read theirs.

21 Dec 2026 (Shamroze: "jo internationally bari companies mein hota hai ... is
info se kuch aur data bhi nikalti hain, show karti hain, wo hum miss kar rahe
hain"). Read off the workplace dashboards of the day (Robin, ServiceNow,
OfficeSpace, Webex, deskbird; CBRE's and JLL's yearly benchmarks) against what
this project already shows. What was missing, and is here, from the room
counts alone (no face, no name):

  * average AND peak use of the desks, beside the world's: a building is run
    for its peak and paid for on its average;
  * the week as a picture: each weekday, hour by hour;
  * the next working day foreseen, with how far such a forecast has been out
    on the days behind it;
  * people for each desk at the peak (the sharing ratio);
  * the evening: how few people keep how many rooms open, and which;
  * cleaning by use (22 Dec): the rooms the day was spent in first, a look
    only where hardly anybody was;
  * quiet days (22 Dec, the workplace platforms' "stacking"): on each
    weekday, the rooms with an AC that are opened for one or two people
    while a room on the same floor is in use anyway -- seat them there and
    those units stay off;
  * the night round (22 Dec): when the guard should walk, and past which
    rooms, for an AC left on to run the least with nobody in;
  * popular times (22 Dec), as a map shows them for a shop: the cafes, the
    gym, the gaming area and the like by the half hour, when each is fullest
    and from when it is quieter.

Pure: `day_slots` turns a campus's minutes into half hours, `figures` works
everything out, `page` draws it. No Streamlit, no database.
"""
import math
import re
from datetime import datetime, timedelta
from statistics import median

from overview import css, esc

SLOTS = 48               # half hours in a day
WORK = (20, 40)          # 10:00 to 20:00
EVENING = (40, 48)       # 20:00 to midnight
KNOWN_LEAST = 0.80       # of the most rooms ever read at once: a slot is known
DAY_LEAST = 0.80         # of the office hours known: a day counts
FEW = 2                  # people: a room kept open for this many or fewer
READ_H = 14              # hours a room must be read for its day's use to count
HARDLY = 1.5             # hours of people in a whole day: hardly used
MORE = 1.5               # times its usual day, and MORE_H hours over it: busier
MORE_H = 5.0
WEEKDAYS = ("Mon", "Tue", "Wed", "Thu", "Fri")
FULL = ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday")
# CBRE's 2026 workplace data, all sectors: the average use of a building and
# its average peak (cbre.com, Global Workplace & Occupancy Insights)
WORLD = {"average": 0.53, "peak": 0.80, "source": "CBRE, 2026"}
# Quiet days (22 Dec): a room is "few" on a weekday when its busiest half
# hour usually holds STACK_FEW or fewer and somebody is in it STACK_OPEN_H
# hours; it can go to a room on its floor whose busiest holds STACK_HOST+
# (in use anyway). "Usually" = the median of STACK_DAYS+ of that weekday.
STACK_FEW = 2
STACK_OPEN_H = 2.0
STACK_HOST = 3
STACK_DAYS = 3


# Popular times (22 Dec): the places everybody shares, by their names.
# a room far emptier than ever (fallen): under this much of its emptiest day of
# the FALLEN_DAYS or more before, where a usual day holds FALLEN_H hours of people
FALLEN, FALLEN_DAYS, FALLEN_H = 0.35, 6, 8.0
MEETING = re.compile(r"\bMR\b|MR ?\d|Board Room|Meeting|Conference", re.I)
SHARED = re.compile(r"Cafe$|Commons|Gaming|Mosque|Gym|Sitting Area|"
                    r"Learning Center|Pantry")
POP = (16, 47)           # drawn from 08:00 to 23:30
POP_DAYS = 5             # days a half hour must be known on
POP_LEAST = 2.0          # people at its fullest, or its times say nothing
POP_RUSH, POP_CALM = 0.70, 0.40     # of its fullest: the rush, and past it


# The night round (22 Dec). When to switch ACs ON was tried first and left out:
# a room fills within an hour of its usual time at best, and a plan that is in
# time on 80% of mornings has the AC on 70 minutes before anybody, usually. What
# is lost at night is plain: 7 of 140-H's 19 rooms with an AC are still in use at
# midnight, and an AC left on after them runs till the morning.
NIGHT = (17 * 60, 31 * 60)      # minutes from the day's midnight: 17:00 to 07:00
NIGHT_KNOWN = 0.80              # of it watched, or the room's night is not known
NIGHT_GAP, NIGHT_STAY = 30, 20  # an emptiness, and a stay, shorter than this: none
NIGHTS_LEAST = 5
ROUND_FROM, ROUND_TO, ROUND_STEP = 18 * 60, 29 * 60, 30
ROUND_WALKS = 3
ROUND_LIST = 0.40               # of the nights a room turned empty before a walk
# how often an AC runs on ten minutes after the last person: the rooms whose
# unit a camera could read after dark (Mosque, Admin Room, 141-C Cafe), 24 Nov
# to 21 Dec. The others' are not known.
LEFT_ON = (10, 32)


def night_stays(mins):
    """[[from, to]] somebody was in the room in the NIGHT, minutes from the
    day's midnight; [] nobody; None where too little was watched. `mins`: the
    room's people a minute from that midnight on, None unwatched. Pure."""
    a = (list(mins) + [None] * NIGHT[1])[NIGHT[0]:NIGHT[1]]
    if sum(x is not None for x in a) < NIGHT_KNOWN * len(a):
        return None
    out, begin = [], None
    for i, x in enumerate(a + [None]):
        if x is not None and x >= 1:
            begin = i if begin is None else begin
        elif begin is not None:
            if out and begin + NIGHT[0] - out[-1][1] < NIGHT_GAP:
                out[-1][1] = i + NIGHT[0]
            else:
                out.append([begin + NIGHT[0], i + NIGHT[0]])
            begin = None
    return [s for s in out if s[1] - s[0] >= NIGHT_STAY]


def _empties(nights, rooms):
    """[(day, room, from, to, kW)] each time a room stood empty after somebody
    had been in, till they were back or 07:00."""
    out = []
    for d, per in nights.items():
        for r, stays in per.items():
            for k, (_, b) in enumerate(stays or ()):
                back = stays[k + 1][0] if k + 1 < len(stays) else NIGHT[1]
                if r in rooms and back > b:
                    out.append((d, r, b, back, float(rooms[r].get("kw")
                                                     or 0) or 1.0))
    return out


def _walks(emp, walks=ROUND_WALKS):
    """The times that leave an AC, left on each time, running the least with
    nobody in (weighed by kW)."""
    import itertools

    import numpy as np
    frm, to, kw = (np.array([e[i] for e in emp], float) for i in (2, 3, 4))
    grid = list(range(ROUND_FROM, ROUND_TO + 1, ROUND_STEP))
    wait = np.array([np.where((frm <= t) & (t < to), t - frm, to - frm)
                     for t in grid])
    best = min(itertools.combinations(range(len(grid)), walks),
               key=lambda c: float((wait[list(c)].min(axis=0) * kw).sum()))
    return [grid[i] for i in best]


def _idle(emp, times):
    """(kWh at full rating, hours a room and night by kW) an AC left on each time
    would run with nobody in, with walks at `times`."""
    kwh, kw = 0.0, {}
    for d, r, a, b, w in emp:
        t = [x for x in times if a <= x < b]
        kwh += w * ((min(t) if t else b) - a) / 60.0
        kw[(d, r)] = w
    return kwh, kwh / (sum(kw.values()) or 1.0)


def _by_floor(names, rooms):
    """[(floor, [short names])] in the page's order of floors (`rank`); a room
    with no floor given under "". rooms: {room: {"floor", "rank", "short"}}."""
    got = {}
    for r in names:
        x = rooms.get(r) or {}
        f = str(x.get("floor") or "")
        got.setdefault((x.get("rank") or (), f), []).append(
            str(x.get("short") or r))
    return [(f, rs) for (_, f), rs in sorted(got.items())]


def night_round(days, today, rooms, rate=None, duty=1.0):
    """The night round of a campus: {"walks": [{"at": minute, "rooms": [(room,
    share of the nights it turned empty since the walk before)], "floors":
    _by_floor() of them}], "late":
    [rooms in use through the last walk on most nights], "in_use": [(minute,
    rooms in use)] by the hour, "of": rooms, "nights", "none" / "hours": an AC
    left on runs so long with nobody in a room and night, with no walk and with
    these; "tried": the same planned from the nights before; "rs": a night, by
    LEFT_ON}. rooms: {room: {"kw", "floor", "rank", "short"}} those with an
    AC. None with too few nights. Pure."""
    nights = {d: {r: s for r, s in (v.get("night") or {}).items()
                  if r in rooms and s is not None}
              for d, v in days.items() if d < today}
    nights = {d: v for d, v in nights.items()
              if v and len(v) >= NIGHT_KNOWN * len(rooms)}
    emp = _empties(nights, rooms)
    if len(nights) < NIGHTS_LEAST or not emp:
        return None
    times = _walks(emp)
    walks, before = [], NIGHT[0]
    for t in times:
        got = []
        for r in rooms:
            seen = [v[r] for v in nights.values() if r in v]
            # empty at the walk, and somebody in it since the one before
            n = sum(1 for s in seen if not any(a <= t < b for a, b in s)
                    and any(before < b <= t for _, b in s))
            if seen and n >= ROUND_LIST * len(seen):
                got.append((r, n / float(len(seen))))
        got.sort(key=lambda x: (-float(rooms[x[0]].get("kw") or 0), x[0]))
        walks.append({"at": t, "rooms": got,
                      "floors": _by_floor([r for r, _ in got], rooms)})
        before = t
    listed = {r for w in walks for r, _ in w["rooms"]}
    late = sorted(r for r in rooms if r not in listed and sum(
        any(a <= times[-1] < b for a, b in v[r])
        for v in nights.values() if r in v) * 2 > sum(
            r in v for v in nights.values()))
    in_use = [(t, sum(any(a <= t < b for a, b in s)
                      for v in nights.values() for s in v.values())
               / float(len(nights))) for t in range(18 * 60, NIGHT[1], 60)]
    tried, order = [], sorted(nights)
    for i, d in enumerate(order):
        old = [e for e in emp if e[0] < d]
        now = [e for e in emp if e[0] == d]
        if i >= NIGHTS_LEAST and now:
            tried.append(_idle(now, _walks(old))[1])
    (all_, none), (left, hours) = _idle(emp, ()), _idle(emp, times)
    return {"walks": walks, "late": late, "in_use": in_use, "of": len(rooms),
            "nights": len(nights), "none": none, "hours": hours,
            "tried": (sum(tried) / len(tried), len(tried)) if tried else None,
            "rs": (all_ - left) / len(nights) * duty * rate * LEFT_ON[0]
            / LEFT_ON[1] if rate else None}


def day_slots(rooms):
    """One campus's day in half hours, from {room: 1440 people a minute, None
    where unwatched}: {"heads": [48], "read": [48: rooms read], "open": [48:
    rooms with somebody in], "few": {room: evening half hours with 1 to FEW
    people}, "used": {room: (hours of people in it, hours read)}, "busy":
    {room: (its fullest office half hour, office half hours with somebody
    in, office half hours read)}, "places": {shared room: [48 people or
    None]}}."""
    heads, read, open_, few = [0.0] * SLOTS, [0] * SLOTS, [0] * SLOTS, {}
    used, busy, places = {}, {}, {}
    for name, mins in rooms.items():
        line = [None] * SLOTS
        seen = [x for x in mins if x is not None]
        used[name] = (round(sum(seen) / 60.0, 1), round(len(seen) / 60.0, 1))
        top, on, rd = 0.0, 0, 0
        for s in range(SLOTS):
            v = [x for x in mins[s * 30:s * 30 + 30] if x is not None]
            if len(v) < 10:
                continue
            m = sum(v) / float(len(v))
            line[s] = round(m, 1)
            read[s] += 1
            heads[s] += m
            if WORK[0] <= s < WORK[1]:
                rd += 1
                top = max(top, m)
                on += m >= 0.5
            if m >= 0.5:
                open_[s] += 1
                if EVENING[0] <= s < EVENING[1] and m <= FEW:
                    few[name] = few.get(name, 0) + 1
        busy[name] = (round(top, 1), on, rd)
        if SHARED.search(name):
            places[name] = line
    return {"heads": [round(h, 1) for h in heads], "read": read,
            "open": open_, "few": few, "used": used, "busy": busy,
            "places": places}


def _usual(lines):
    """[48] the middle day of each half hour, None where too few know it. The
    middle of all the days was nearer the next one than the same weekday's
    or the mean (22 Dec, seven places over their last ten days)."""
    out = []
    for s in range(SLOTS):
        v = [x[s] for x in lines if x[s] is not None]
        out.append(median(v) if len(v) >= POP_DAYS else None)
    return out


def popular(days, today):
    """The shared places by the half hour, the fullest first: [{"room",
    "usual": [48], "top", "rush": (from, to), "calm": the half hour it is
    quieter from (POP_CALM of its fullest), or None, "miss": how many people a day is usually out from
    it, on the days behind us}]."""
    past = {d: v.get("places") or {} for d, v in sorted(days.items())
            if d < today and _date(d).weekday() < 5}
    out = []
    for room in sorted({r for v in past.values() for r in v}):
        lines = [v[room] for v in past.values() if room in v]
        usual = _usual(lines)
        seen = [(usual[s], -s) for s in range(*POP) if usual[s] is not None]
        top, at = max(seen) if seen else (0, 0)
        if top < POP_LEAST:
            continue
        full = lambda s: POP[0] <= s < POP[1] and usual[s] is not None \
            and usual[s] >= POP_RUSH * top
        a = b = -at
        while full(a - 1):
            a -= 1
        while full(b + 1):
            b += 1
        calm = None
        for s in range(b + 1, POP[1]):
            if usual[s] is None:
                break                       # not watched: it cannot be said
            if usual[s] <= POP_CALM * top:
                calm = s
                break
        off = []
        for i in range(POP_DAYS, len(lines)):
            was = _usual(lines[:i])
            off += [abs(lines[i][s] - was[s]) for s in range(*POP)
                    if lines[i][s] is not None and was[s] is not None]
        out.append({"room": room, "usual": usual, "top": top,
                    "rush": (a, b + 1), "calm": calm,
                    "miss": sum(off) / len(off) if off else None})
    return sorted(out, key=lambda p: (-p["top"], p["room"]))


def cleaning(days, today, skip=()):
    """Cleaning by use, as large facilities teams do it: from the last
    finished working day, {"day", "rooms" (how many were read), "first": the
    rooms that hold half of the day's hours of people [(room, hours)],
    "more": [(room, hours, its usual)] busier than their usual day, "look":
    [rooms] hardly anybody was in}. None with no day to go by. `skip`: rooms
    no cleaner goes to on a round (server rooms)."""
    past = {d: v.get("used") or {} for d, v in days.items() if d < today}
    past = {d: {r: h for r, (h, read) in v.items()
                if read >= READ_H and r not in skip} for d, v in past.items()}
    past = {d: v for d, v in past.items() if v}
    if not past:
        return None
    day = max(past)
    use = past[day]
    if max(len(v) for v in past.values()) * KNOWN_LEAST > len(use):
        return None                       # half the cameras off: no list
    order = sorted(use.items(), key=lambda t: (-t[1], t[0]))
    whole, got, first = sum(use.values()), 0.0, []
    for r, h in order:
        if got >= 0.5 * whole or h <= HARDLY:
            break
        first.append((r, h))
        got += h
    more = []
    for r, h in order:
        was = [v[r] for d, v in past.items() if d != day and r in v]
        if len(was) >= 5 and h >= MORE * median(was) \
                and h - median(was) >= MORE_H:
            more.append((r, h, round(median(was), 1)))
    return {"day": day, "rooms": len(use), "first": first, "more": more,
            "look": [r for r, h in order if h < HARDLY]}


def fallen(days, today, skip=()):
    """Rooms that held far fewer people on the last finished working day than
    on any before it: [{"room", "day", "hours", "usual", "least", "of"}]
    (hours of people in it). 23 Dec: of 9 to 22 December's 1,184 room-days 7
    were so; one was a camera reading an occupied room as empty, which nobody
    had noticed. Meeting rooms are left out: they stand empty some days."""
    past = sorted(d for d in days if d < today and _date(d).weekday() < 5)
    if len(past) <= FALLEN_DAYS:
        return []
    last, out = past[-1], []
    for name, (h, read) in (days[last].get("used") or {}).items():
        if name in skip or MEETING.search(name) or read < READ_H:
            continue
        was = [v[0] for v in ((days[d].get("used") or {}).get(name)
                              for d in past[:-1][-15:]) if v and v[1] >= READ_H]
        if len(was) >= FALLEN_DAYS and median(was) >= FALLEN_H \
                and h < FALLEN * min(was):
            out.append({"room": name, "day": last, "hours": h, "of": len(was),
                        "usual": median(was), "least": min(was)})
    return sorted(out, key=lambda r: r["hours"] - r["usual"])


def _date(d):
    return datetime.strptime(d, "%Y-%m-%d")


def stacking(days, today, rooms, seats=None, rate=None, duty=1.0):
    """Quiet days, as the large workplace platforms do it ("stacking"): on
    each weekday, the rooms with an AC opened for STACK_FEW or fewer people
    while a room on the same floor holds STACK_HOST+ anyway. `rooms`: {room:
    {"floor", "kw"}} -- the rooms with units the page alerts on; `seats`:
    {room: desks} where a room's own desks are known (a room taking others
    in must have the desks free; unknown desks are said so). `rate`, `duty`:
    rupees a unit and the units' duty, for the estimate.

    {"weeks", "days": [5 x {"rooms": [{"room", "floor", "people", "hours",
    "days", "to", "free", "rs"}], "rs"}], "best": weekday or None}; None
    without a known day that has each room's office hours."""
    days = {d: v for d, v in days.items() if d < today}
    kn = known(days)
    need = DAY_LEAST * (WORK[1] - WORK[0])
    per = {}
    for d in kn:
        k = _date(d).weekday()
        for r, b in (days[d].get("busy") or {}).items():
            if r in rooms and b[2] >= need:
                per.setdefault((k, r), []).append((b[0], b[1] * 0.5))
    if not per:
        return None
    out = []
    for k in range(5):
        usual = {}
        for r in rooms:
            v = per.get((k, r), [])
            if len(v) >= STACK_DAYS:
                usual[r] = (median([p for p, _ in v]),
                            median([h for _, h in v]), len(v))
        hosts = {}
        for r, (p, h, n) in usual.items():
            if p >= STACK_HOST:
                free = (seats or {}).get(r)
                hosts.setdefault(rooms[r].get("floor"), []).append(
                    [p, r, None if free is None else free - int(math.ceil(p))])
        moves = []
        for r, (p, h, n) in sorted(usual.items(), key=lambda t: -t[1][1]):
            if not (0 < p <= STACK_FEW and h >= STACK_OPEN_H):
                continue
            need_seats = int(math.ceil(p))
            fits = [x for x in sorted(hosts.get(rooms[r].get("floor"), []),
                                      key=lambda x: (x[2] is None, -(x[2] or 0),
                                                     -x[0]))
                    if x[2] is None or x[2] >= need_seats]
            if not fits:
                continue
            to = fits[0]
            if to[2] is not None:
                to[2] -= need_seats
            rs = (h * float(rooms[r].get("kw") or 0) * duty * rate
                  if rate else None)
            moves.append({"room": r, "floor": rooms[r].get("floor"),
                          "people": need_seats, "hours": h, "days": n,
                          "to": to[1], "free": to[2], "rs": rs})
        out.append({"rooms": moves,
                    "rs": sum(m["rs"] or 0 for m in moves) if rate else None})
    best = max(range(5), key=lambda k: (len(out[k]["rooms"]),
                                        out[k]["rs"] or 0))
    weeks = max([len(v) for v in per.values()] or [0])
    return {"weeks": weeks, "days": out,
            "best": best if out[best]["rooms"] else None}


def known(days):
    """{day: [heads or None]}: a half hour is known when most of the rooms
    ever read together were read (a recorder off the network halves the count
    and is no quiet day), and a day counts with most of its office hours."""
    top = max([max(d["read"]) for d in days.values() if d["read"]] or [0])
    out = {}
    for day, d in days.items():
        if _date(day).weekday() > 4 or not top:
            continue
        v = [h if r >= KNOWN_LEAST * top else None
             for h, r in zip(d["heads"], d["read"])]
        work = v[WORK[0]:WORK[1]]
        if sum(x is not None for x in work) >= DAY_LEAST * len(work):
            out[day] = v
    return dict(sorted(out.items()))


def _mean(xs):
    xs = [x for x in xs if x is not None]
    return sum(xs) / float(len(xs)) if xs else None


def _day_mean(v):
    return _mean(v[WORK[0]:WORK[1]])


def _day_peak(v):
    got = [x for x in v if x is not None]
    return max(got) if got else None


def foresee(kn, day):
    """The half hours of `day` from the known days before it: half the last
    five days, half the same weekday's last three. [48] or None with fewer
    than five days behind it."""
    past = [d for d in kn if d < day]
    if len(past) < 5:
        return None
    same = [d for d in past if _date(d).weekday() == _date(day).weekday()][-3:]
    out = []
    for s in range(SLOTS):
        a = _mean([kn[d][s] for d in past[-5:]])
        b = _mean([kn[d][s] for d in same])
        out.append(a if b is None else b if a is None else 0.5 * (a + b))
    return out


def miss(kn):
    """How far foresee() was out on the known days behind us: {"mean", "peak"
    (the usual share, 0-1), "n"} or None with fewer than four to try."""
    am, ap = [], []
    for d, v in kn.items():
        f = foresee(kn, d)
        if not f:
            continue
        t, p = _day_mean(v), _day_peak(v)
        fm, fp = _day_mean(f), _day_peak(f)
        if t and p and fm and fp:
            am.append(abs(fm - t) / t)
            ap.append(abs(fp - p) / p)
    if len(am) < 4:
        return None
    return {"mean": median(am), "peak": median(ap), "n": len(am)}


def next_day(today, hour=24):
    """The working day to come: today's own until ten in the morning (23
    Dec: at three at night it spoke of the day after)."""
    d = _date(today) + timedelta(days=0 if hour < 10 else 1)
    while d.weekday() > 4:
        d += timedelta(days=1)
    return d.strftime("%Y-%m-%d")


def _first(v, least):
    return next((s for s, x in enumerate(v) if x is not None and x >= least),
                None)


def _last(v, least):
    got = [s for s, x in enumerate(v) if x is not None and x >= least]
    return got[-1] + 1 if got else None


def figures(days, desks, today, ac_rooms=(), hour=24):
    """Everything the page says of one campus. `days`: {day: day_slots()} of
    finished days; `desks`: those in rooms a camera sees; `ac_rooms`: the
    rooms with a unit. None with fewer than five known days."""
    days = {d: v for d, v in days.items() if d < today}
    kn = known(days)
    if len(kn) < 5:
        return None
    means = [_day_mean(v) for v in kn.values()]
    peaks = [_day_peak(v) for v in kn.values()]
    week = {}
    for d, v in kn.items():
        week.setdefault(_date(d).weekday(), []).append(v)
    grid = [[_mean([v[s] for v in week.get(k, [])]) for s in range(SLOTS)]
            for k in range(5)]
    wmean = [_day_mean(g) for g in grid]
    out = {"days": len(kn), "from": min(kn), "to": max(kn), "desks": desks,
           "average": _mean(means), "peak": _mean(peaks),
           "top": max(peaks), "top_day": max(kn, key=lambda d: _day_peak(
               kn[d])),
           "grid": grid, "week": wmean}
    if desks:
        out["use"] = out["average"] / desks
        out["use_peak"] = out["peak"] / desks
        out["spare"] = max(0, int(desks - 1.1 * out["top"]))
    said = [(m, k) for k, m in enumerate(wmean) if m is not None]
    if said:
        out["busiest"], out["quietest"] = max(said)[1], min(said)[1]
    day = next_day(today, hour)
    f = foresee(kn, day)
    if f:
        top = _day_peak(f)
        out["next"] = {
            "day": day, "curve": f, "peak": top,
            "at": f.index(top), "half": _first(f, 0.5 * top),
            "thin": _last(f, 0.25 * top), "miss": miss(kn)}
    eve = [d for d in kn if any(kn[d][s] is not None
                                for s in range(*EVENING))]
    if eve:
        n = float(len(eve))
        hrs = {}
        for d in eve:
            for r, k in days[d]["few"].items():
                hrs[r] = hrs.get(r, 0) + k * 0.5
        out["evening"] = {
            "people": _mean([kn[d][s] for d in eve for s in range(42, 46)]),
            "rooms": _mean([days[d]["open"][s] for d in eve
                            for s in range(42, 46)
                            if kn[d][s] is not None]),
            "few": sorted(((r, h / n) for r, h in hrs.items()
                           if h / n >= 0.5 and (not ac_rooms
                                                or r in ac_rooms)),
                          key=lambda t: -t[1])[:6]}
    return out


# ------------------------------------------------------------------ drawing

CSS = """
.ou{--o1:#e8f0fd;--o2:#c4d9fa;--o3:#8fb7f4;--o4:#4d8bec;--o5:#1f5fd0;
 --od:#c9ced6;font-variant-numeric:tabular-nums}
.ou.dk{--o1:#232c3a;--o2:#2a4167;--o3:#33609f;--o4:#4585dc;--o5:#84b2ff;
 --od:#4a5361}
.ou h2{margin:0;font-size:1.7rem;font-weight:500}
.ou .sub{color:var(--t3);font-size:.88rem;margin:3px 0 12px;line-height:1.45}
.ou .box{background:var(--s1);border:1px solid var(--line);border-radius:20px;
 padding:18px 20px;box-shadow:var(--shadow);margin-bottom:14px}
.ou .lab{font-size:.95rem;font-weight:600;color:var(--t1)}
.ou .say{color:var(--t2);font-size:.9rem;line-height:1.5;margin:4px 0 0}
.ou-2{display:grid;grid-template-columns:1fr 1fr;gap:14px}
.ou-m{margin-top:16px}
.ou-m .r{display:flex;justify-content:space-between;align-items:baseline;
 gap:8px}
.ou-m b{font-size:2.1rem;font-weight:300;letter-spacing:-.035em}
.ou-m span{color:var(--t2);font-size:.85rem}
.ou-m .bar{position:relative;height:12px;border-radius:6px;margin:5px 0 3px;
 background:var(--o1)}
.ou-m .bar i{position:absolute;left:0;top:0;bottom:0;border-radius:6px;
 background:var(--o4)}
.ou-m .bar u{position:absolute;top:-5px;bottom:-5px;width:2px;
 background:var(--t1)}
.ou-m small{color:var(--t3);font-size:.76rem}
.ou-g{display:grid;grid-template-columns:34px repeat(14,1fr) 38px;gap:2px;
 margin-top:14px;font-size:.72rem;align-items:center}
.ou-g i{display:flex;align-items:center;justify-content:center;height:32px;
 border-radius:4px;font-style:normal}
.ou-g em{font-style:normal;color:var(--t3);text-align:center}
.ou-g b{font-weight:600;color:var(--t2)}
.ou-f{display:flex;gap:2px;align-items:flex-end;height:120px;margin-top:14px;
 border-bottom:1px solid var(--line)}
.ou-f i{flex:1 1 0;background:var(--o4);border-radius:3px 3px 0 0;min-height:
 1px}
.ou-f i.pk{background:var(--o5)}
.ou-x{display:flex;gap:2px;font-size:.7rem;color:var(--t3);margin-top:3px}
.ou-x span{flex:1 1 0;white-space:nowrap}
.ou-3{display:grid;grid-template-columns:repeat(3,1fr);gap:14px;margin-top:
 14px}
.ou-3 b{display:block;font-size:1.65rem;font-weight:300;letter-spacing:-.03em}
.ou-3 span{color:var(--t3);font-size:.8rem;line-height:1.35;display:block}
.ou-w b{color:var(--o5)}
.ou-w span{color:var(--t2);font-size:.84rem;line-height:1.5;margin-top:3px}
.ou-w em{font-style:normal;color:var(--t3);margin-right:3px}
.ou-l{margin-top:12px;font-size:.9rem}
.ou-l div{display:flex;justify-content:space-between;gap:12px;padding:7px 0;
 border-top:1px solid var(--line)}
.ou-l div span{color:var(--t3);white-space:nowrap}
.ou-l em.mv{font-style:normal;color:var(--t1)}
.ou-l em.mv i{font-style:normal;color:var(--t3)}
.ou-ks{display:flex;flex-wrap:wrap;gap:6px;margin-top:12px}
.ou-k{flex:1 1 0;min-width:0;display:flex;flex-direction:column;gap:1px;
 padding:6px 8px;border-radius:12px;border:1px solid var(--line);font-size:.74rem;
 color:var(--t3);white-space:nowrap}
.ou-k b{font-size:.8rem;font-weight:600;color:var(--t2)}
.ou-k.on{border-color:var(--o4);background:var(--o1)}
.ou-k.on b{color:var(--o5)}
.ou-c{display:grid;grid-template-columns:minmax(0,230px) 1fr 44px;gap:12px;
 align-items:center;margin-top:9px;font-size:.9rem}
.ou-c b{font-weight:500;color:var(--t1)}
.ou-c .bar{height:10px;border-radius:5px;background:var(--o1)}
.ou-c .bar i{display:block;height:10px;border-radius:5px;background:var(--o4)}
.ou-c span:last-child{color:var(--t2);text-align:right;white-space:nowrap}
.ou-ps{display:grid;grid-template-columns:1fr 1fr;gap:20px 28px;margin-top:
 16px}
.ou-p{min-width:0}
.ou-p b{font-weight:600;color:var(--t1);font-size:.95rem}
.ou-p p{margin:2px 0 0;color:var(--t2);font-size:.84rem;line-height:1.45}
.ou-p .nw{color:var(--o5);font-weight:600;white-space:nowrap}
.ou-p .bs{display:flex;gap:2px;align-items:flex-end;height:56px;margin-top:8px;
 border-bottom:1px solid var(--line)}
.ou-p .bs i{flex:1 1 0;background:var(--o3);border-radius:3px 3px 0 0;
 min-height:1px}
.ou-p .bs i.on{background:var(--o5)}
.ou-p .bs i.no{background:repeating-linear-gradient(135deg,var(--line) 0 2px,
 transparent 2px 6px);height:100%;border-radius:0}
@media(max-width:760px){.ou-ps{grid-template-columns:1fr}.ou-w{grid-template-columns:1fr;gap:12px}
 .ou-c{grid-template-columns:minmax(0,1fr) 84px 40px;
 gap:9px;font-size:.85rem}.ou-2{grid-template-columns:1fr;gap:0}
 .ou .box{padding:16px}.ou-g{grid-template-columns:28px repeat(14,1fr);
 font-size:.62rem;gap:1px}.ou-g .av{display:none}.ou-g i{height:28px}}
"""


def style(mode):
    return css(mode) + "\n\n<style>%s</style>\n\n" % CSS.replace("\n", "")


def _clock(s):
    return "&ndash;" if s is None else "%02d:%02d" % ((s // 2) % 24,
                                                      30 * (s % 2))


def _pct(x):
    return "%d%%" % round(100.0 * x)


def _meter(label, use, heads, world, src):
    d = round(100.0 * (use - world))
    say = ("as the world's" if abs(d) < 3 else "%d points %s the world's"
           % (abs(d), "over" if d > 0 else "under"))
    return (
        '<div class="ou-m"><div class="r"><b>%s</b><span>%s &middot; about %d '
        'people</span></div><div class="bar" role="img" aria-label="%s in use, '
        'the world %s"><i style="width:%.0f%%"></i><u style="left:%.0f%%" '
        'title="%s: %s"></u></div><small>%s average of %s</small></div>' % (
            _pct(use), label, round(heads), _pct(use), _pct(world),
            100.0 * min(1.0, use), 100.0 * world, esc(src), _pct(world), say,
            _pct(world)))


def _grid(f):
    """Weekday by hour, 08:00 to 22:00."""
    hours = list(range(8, 22))
    cell = [[_mean([r[2 * h], r[2 * h + 1]]) for h in hours]
            for r in f["grid"]]
    top = max([x for r in cell for x in r if x is not None] + [1.0])
    out = ["<em></em>" + "".join('<em>%02d</em>' % h for h in hours)
           + '<em class="av">day</em>']
    for k, r in enumerate(cell):
        out.append("<b>%s</b>" % WEEKDAYS[k])
        for h, x in zip(hours, r):
            if x is None:
                out.append('<i style="border:1px dashed var(--od)" title="%s '
                           '%02d:00: not watched"></i>' % (WEEKDAYS[k], h))
                continue
            step = min(5, 1 + int(5.0 * x / top))
            # light ink on the dark steps in light, dark on them in dark
            out.append(
                '<i style="background:var(--o%d);color:%s" title="%s %02d:00 '
                'to %02d:00: about %d people">%d</i>' % (
                    step, "var(--s1)" if step >= 4 else "var(--t1)",
                    WEEKDAYS[k], h, h + 1, round(x), round(x)))
        m = f["week"][k]
        out.append('<b class="av" style="text-align:center">%s</b>' % (
            "&ndash;" if m is None else "%d" % round(m)))
    return '<div class="ou-g">%s</div>' % "".join(out)


def _next_html(n):
    lo, hi = 14, 48                                    # from 07:00
    top = max(n["peak"], 1.0)
    bars = "".join(
        '<i%s style="height:%.0f%%" title="%s: about %d people"></i>' % (
            ' class="pk"' if s == n["at"] else "",
            100.0 * (n["curve"][s] or 0) / top, _clock(s),
            round(n["curve"][s] or 0)) for s in range(lo, hi))
    ax = "".join("<span>%s</span>" % (_clock(s)[:2] if (s - lo) % 4 == 0
                                      else "") for s in range(lo, hi, 2))
    m = n["miss"]
    how = ("Tried on the %d days behind it, the day came out within %s and "
           "its peak within %s, usually." % (m["n"], _pct(m["mean"]),
                                             _pct(m["peak"])) if m else
           "Too few days yet to say how close it comes.")
    d = _date(n["day"])
    return (
        '<div class="box"><div class="lab">%s, foreseen</div><p class="say">'
        'From the last five working days and the last %ss. %s</p><div class='
        '"ou-f">%s</div><div class="ou-x">%s</div><div class="ou-3"><div><b>'
        '%d</b><span>people at the peak, near %s</span></div><div><b>%s</b>'
        '<span>half of them in: cool the big rooms by then, not before</span>'
        '</div><div><b>%s</b><span>down to a quarter: close floors from here'
        '</span></div></div></div>' % (
            d.strftime("%A %d %b"), d.strftime("%A"), how, bars, ax,
            round(n["peak"]), _clock(n["at"]), _clock(n["half"]),
            _clock(n["thin"])))


def _evening_html(e):
    few = "".join(
        "<div>%s<span>%.1f h an evening</span></div>" % (esc(r), h)
        for r, h in e["few"])
    each = e["people"] / e["rooms"] if e["rooms"] else None
    return (
        '<div class="box"><div class="lab">After hours, 21:00 to 23:00</div>'
        '<p class="say">About <b>%d people</b> are spread over <b>%d rooms and '
        'halls</b>%s. '
        'Seating them together on one floor lets the rest be switched off.'
        '</p>%s</div>' % (
            round(e["people"]), round(e["rooms"]),
            ", %.1f to each" % each if each else "",
            '<div class="ou-l"><div style="border:0;color:var(--t3);'
            'font-size:.8rem;padding-bottom:3px">Rooms with an AC, most often '
            'open for one or two people after 20:00</div>%s</div>' % few
            if few else ""))


def _popular_html(pop, live=None, slot=None):
    """`live`: {room: people now}; `slot`: the half hour it is now."""
    places = []
    for p in pop:
        u, (a, b) = p["usual"], p["rush"]
        say = "Fullest %s to %s%s, about %d people." % (
            _clock(a), _clock(b), " of the hours watched" if any(
                u[s] is None for s in range(*POP)) else "", round(p["top"]))
        if p["calm"] is not None:
            say += " Quieter from %s." % _clock(p["calm"])
        n = (live or {}).get(p["room"])
        now = ""
        if n is not None and slot is not None and POP[0] <= slot < POP[1] \
                and u[slot] is not None:
            now = ' <span class="nw">Now %d</span>, usually %d.' % (
                n, round(u[slot]))
        bars = "".join(
            '<i class="no" title="%s: not watched"></i>' % _clock(s)
            if u[s] is None else
            '<i%s style="height:%.0f%%" title="%s: about %d"></i>' % (
                ' class="on"' if s == slot and now else "",
                100.0 * u[s] / p["top"], _clock(s), round(u[s]))
            for s in range(*POP))
        axis = "".join("<span>%s</span>" % (
            "%d:00" % (s // 2) if s % 8 == 0 else "") for s in range(*POP))
        places.append(
            '<div class="ou-p"><b>%s</b><p>%s%s</p><div class="bs" role="img" '
            'aria-label="%s by the half hour, 08:00 to 23:30">%s</div><div '
            'class="ou-x">%s</div></div>' % (
                esc(p["room"]), say, now, esc(p["room"]), bars, axis))
    off = [p["miss"] for p in pop if p["miss"] is not None]
    small = "The middle day of the last four weeks, working days only."
    if off:
        small += " A half hour is usually within %d %s of it." % (
            math.ceil(max(off)),
            "person" if math.ceil(max(off)) == 1 else "people")
    if any(p["usual"][s] is None for p in pop for s in range(*POP)):
        small += " Striped: not watched."
    return (
        '<div class="box"><div class="lab">Popular times</div><p class="say">'
        'When the shared places fill. Go before or after the rush; clean once '
        'it is quieter.</p><div class="ou-ps">%s</div><p class="say" style="'
        'font-size:.76rem;color:var(--t3);margin-top:14px">%s</p></div>' % (
            "".join(places), small))


def _cleaning_html(c):
    n = len(c["first"])
    top = max([h for _, h in c["first"]] + [1.0])
    # what each room holds as a bar: the order says where to begin
    first = "".join(
        '<div class="ou-c"><b>%s</b><span class="bar"><i style="width:%.0f%%">'
        '</i></span><span>%d h</span></div>' % (esc(r), 100.0 * h / top,
                                               round(h))
        for r, h in c["first"])
    more = "".join("<div>%s<span>%d h &middot; usually %d</span></div>" % (
        esc(r), round(h), round(u)) for r, h, u in c["more"][:6])
    look = ", ".join(esc(r) for r in c["look"])
    sub = ('<div style="border:0;color:var(--t3);font-size:.8rem;'
           'padding-bottom:3px">%s</div>')
    return (
        '<div class="box"><div class="lab">Cleaning by use</div><p class="say">'
        'On %s, <b>%d of %d rooms</b> held half of all the time people spent '
        'here. Begin with them.</p>%s%s%s<p class="say" style="font-size:'
        '.76rem;color:var(--t3);margin-top:12px">An hour is one person for one '
        'hour. The cameras look every few minutes, so a short visit can be '
        'missed; washrooms and rooms without a camera are not here.</p></div>'
        % (_date(c["day"]).strftime("%A %d %b"), n, c["rooms"], first,
           '<div class="ou-l">%s%s</div>' % (
               sub % "Busier than their usual day: more than the usual round",
               more) if more else "",
           '<div class="ou-l">%s<p class="say">%s</p></div>' % (
               sub % ("Hardly used (%d): a look is enough" % len(c["look"])),
               look) if look else ""))


def _money(rs):
    if rs is None:
        return ""
    return "Rs %s" % format(int(round(rs, -1)), ",")


def _stacking_html(s):
    k = s["best"]
    day = s["days"][k]
    chips = "".join(
        '<span class="ou-k%s"><b>%s</b><span>%s</span><span>%s</span></span>' % (
            " on" if i == k else "", WEEKDAYS[i],
            ("%d room%s" % (len(d["rooms"]), "" if len(d["rooms"]) == 1
                            else "s")) if d["rooms"] else "none",
            _money(d["rs"]) if d["rooms"] and d["rs"] else "&nbsp;")
        for i, d in enumerate(s["days"]))
    rows = "".join(
        '<div><em class="mv">%s <i>&rarr; %s</i></em>'
        "<span>%d %s, %.1f h%s</span></div>" % (
            esc(m["room"]), esc(m["to"]), m["people"],
            "person" if m["people"] == 1 else "people", m["hours"],
            (" &middot; " + _money(m["rs"])) if m["rs"] else "")
        for m in day["rooms"])
    unknown = any(m["free"] is None for m in day["rooms"])
    return (
        '<div class="box"><div class="lab">Quiet days: rooms that could stay '
        'shut</div><p class="say">On <b>%ss</b>, <b>%d room%s with an AC</b> '
        '%s usually opened for one or two people while a room on the same floor '
        'is in use anyway. Seated there, %s units can stay off%s.</p>'
        '<div class="ou-ks">%s</div><div class="ou-l">%s</div><p class="say" '
        'style="font-size:.76rem;color:var(--t3);margin-top:12px">Each room '
        'by its usual %s over the last %d weeks: its fullest half hour and the '
        'hours somebody was in. The room after the arrow holds three or more then'
        '%s. Rupees: the room&rsquo;s units for those hours, at what the '
        'season&rsquo;s heat asks of them, an estimate. The large workplace platforms '
        'call this stacking; ask the people before moving anyone.</p></div>'
        % (FULL[k], len(day["rooms"]), "" if len(day["rooms"]) == 1 else "s",
           "is" if len(day["rooms"]) == 1 else "are",
           "its" if len(day["rooms"]) == 1 else "their",
           (", about <b>%s a %s</b>" % (_money(day["rs"]), FULL[k]))
           if day["rs"] else "", chips, rows, FULL[k], s["weeks"],
           " and has the desks free by the seating sheet" + (
               " (where the sheet has its desks)" if unknown else "")))


def _night_html(n):
    """The night round's card."""
    top = max([x for _, x in n["in_use"]] + [1.0])
    at = [w["at"] for w in n["walks"]]
    bars = "".join(
        '<i%s style="height:%.0f%%" title="%s: %.0f of %d rooms in use"></i>'
        % (' class="pk"' if any(t <= a < t + 60 for a in at) else "",
           100.0 * x / top, _clock(t // 30), x, n["of"])
        for t, x in n["in_use"])
    ax = "".join("<span>%s</span>" % (_clock(t // 30)[:2] if i % 2 == 0 else "")
                 for i, (t, _) in enumerate(n["in_use"]))
    walks = "".join('<div><b>%s</b>%s</div>' % (
        _clock(w["at"] // 30), "".join(
            "<span>%s%s</span>" % ("<em>%s</em> " % esc(f) if f else "",
                                   ", ".join(esc(r) for r in rs))
            for f, rs in w["floors"]) or
        "<span>whatever has emptied since</span>") for w in n["walks"])
    late = {t: x for t, x in n["in_use"]}
    rs = n.get("rs")
    return (
        '<div class="box"><div class="lab">Night round: three walks for the '
        'guard</div><p class="say">People stay late here: <b>%d of %d rooms '
        'with an AC</b> are still in use at midnight, and %d at 03:00. An AC '
        'left on runs <b>%.1f hours</b> a night with nobody in if nobody looks '
        'till the morning; with walks at these times, <b>%.1f</b>.</p><div class='
        '"ou-f" style="height:84px">%s</div><div class="ou-x">%s</div><div '
        'class="ou-3 ou-w">%s</div>%s<p class="say" style="font-size:.76rem;'
        'color:var(--t3);margin-top:12px">Under each time, the rooms that have '
        'often emptied since the walk before. From the counts of %d working '
        'nights%s. Whether a unit is on, the guard sees: most units are in no '
        'camera.%s</p></div>' % (
            round(late.get(24 * 60, 0)), n["of"], round(late.get(27 * 60, 0)),
            n["none"], n["hours"], bars, ax, walks,
            '<p class="say">Usually still in use at the last walk: %s.</p>'
            % ", ".join(esc(r) for r in n["late"]) if n["late"] else "",
            n["nights"],
            "; planned from the nights before only, %.1f hours over the last %d"
            % n["tried"] if n.get("tried") else "",
            "" if rs is None else
            " Were one in three left on, as at the three rooms whose unit a "
            "camera could read after dark (%d of %d evenings), the walks would "
            "save about %s a night at the units&rsquo; rating, half the time "
            "cooling: an estimate, less in winter." % (LEFT_ON + (_money(rs),))
            ))


def night_text(n, campus):
    """The round as a message for the guard, plain and short."""
    def clock(t):
        h, m = (t // 60) % 24, t % 60
        return "%d:%02d %s" % (h % 12 or 12, m, "AM" if h < 12 else "PM")
    out = ["Raat ke chakkar, %s" % campus,
           "Kamra khaali ho to AC aur light band karein."]
    for w in n["walks"]:
        out += ["", clock(w["at"])] + (
            ["%s%s" % (f + ": " if f else "", ", ".join(rs))
             for f, rs in w["floors"]] or ["jo kamre khaali ho gaye hon"])
    return "\n".join(out)


def page(mode, f, campus, clean=None, stack=None, night=None, pop=None,
         live=None, slot=None):
    """The campus's page, or a line saying what it waits for."""
    cls = "ec ou dk" if mode == "dark" else "ec ou"
    if not f:
        return style(mode) + (
            '<div class="%s"><h2>Office use &middot; %s</h2><p class="sub">Five '
            'whole days of camera counts are needed first.</p></div>' % (
                cls, esc(campus)))
    span = "%s to %s, %d working days" % (
        _date(f["from"]).strftime("%d %b"), _date(f["to"]).strftime("%d %b"),
        f["days"])
    parts = ['<div class="%s"><h2>Office use &middot; %s</h2><p class="sub">How '
             'full the building is, counted by the room cameras: %s. No names.'
             '</p>' % (cls, esc(campus), span)]
    left = ""
    if f.get("use") is not None:
        ratio = f["desks"] / f["top"] if f["top"] else 0
        left = (
            '<div class="box"><div class="lab">How full, beside the world'
            '</div>%s%s<p class="say" style="margin-top:14px">The fullest '
            'half hour was <b>%d people</b> (%s) for <b>%d desks</b>: %.1f desks '
            'for each person. Even then, with a tenth kept in hand, about <b>%d '
            'desks</b> stood spare.</p><small style="color:var(--t3);font-size:.76rem">'
            'People anywhere indoors for every 100 desks in rooms a camera sees; '
            'who is at a desk is on the Desks tab. The line is the world&rsquo;s '
            'average (%s).</small></div>' % (
                _meter("average, 10:00 to 20:00", f["use"], f["average"],
                       WORLD["average"], WORLD["source"]),
                _meter("at the day's peak", f["use_peak"], f["peak"],
                       WORLD["peak"], WORLD["source"]),
                round(f["top"]), _date(f["top_day"]).strftime("%a %d %b"),
                f["desks"], ratio, f["spare"], esc(WORLD["source"])))
    e = f.get("evening")
    right = _evening_html(e) if e and e["rooms"] else ""
    if left or right:
        parts.append('<div class="ou-2">%s%s</div>' % (left, right))
    if f.get("next"):
        parts.append(_next_html(f["next"]))
    if pop:
        parts.append(_popular_html(pop, live, slot))
    if night:
        parts.append(_night_html(night))
    if clean and clean["first"]:
        parts.append(_cleaning_html(clean))
    if stack and stack.get("best") is not None:
        parts.append(_stacking_html(stack))
    b, q = f.get("busiest"), f.get("quietest")
    gap = (1.0 - f["week"][q] / f["week"][b]) if b is not None and \
        f["week"][b] else 0
    parts.append(
        '<div class="box"><div class="lab">The usual week, hour by hour</div>'
        '<p class="say">%s is the fullest day, about %d people through the '
        'office hours; %s the emptiest, with %s fewer.</p>%s</div>' % (
            FULL[b], round(f["week"][b]), FULL[q], _pct(gap), _grid(f))
        if b is not None else "")
    parts.append("</div>")
    return style(mode) + "".join(parts)
