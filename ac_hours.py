"""One AC timetable a room: on from, off by.

22 Dec 2026 (Shamroze: "AC kis time on karna chahiye, kis time kholna chahiye,
aik hi cheez har room ka bana lo"). It takes the place of the cards of 13 Nov
(five parts of the day and a number of units for each), which nobody can carry
in his head on a round.

From four weeks of working days, by the half hour, 07:00 to the next 07:00:

  * `full`, the room's AC hours: on half the days or more it holds a quarter of
    its usual fullest then. The cleaner at 08:00 and the last one at midnight
    do not make a room's hours;
  * `few`, one unit and only while somebody is there: the half hours outside
    them when somebody is in on half the days or more.

A gap of an hour and a half or less is closed over (nobody switches an AC off
for it), a stretch under an hour is left out. A room with no such hours is one
to switch on when it is used.

Tried on days it had not seen (22 Dec, 54 rooms): the AC hours hold 86 of 100
hours people spend in the rooms, with the one-unit hours 93; a fixed 10:00 to
20:00 holds 81, and runs longer. And the rooms whose ACs a camera reads switch
theirs much like it by themselves: the Basement 11:11 to 21:56 against 11:00 to
21:30, Marketing 10:42 to 22:00 against 10:30 to 22:00.

`learn` runs every night in come_back_learn.py and is kept in come_back.json
under "ac_hours". Pure: rooms and minutes, never a name.
"""
import math
from datetime import timedelta
from statistics import median

from closing_time import AXIS_CSS, _clock, at_share, of_table
from overview import esc

FROM, SLOTS = 14, 62        # half hours: 07:00 to the next 07:00
LEAST = 5                   # days a half hour was watched, or it is not known
OFTEN = .5                  # of those days
QUARTER, ANYBODY = .25, .34         # of the usual fullest; people, on average
THERE = 10                  # minutes of the half hour, or somebody passed
GAP, STRETCH = 3, 2         # half hours: closed over; the shortest kept
TRY_FROM = 8                # days before the first one it is tried on
RAN_LEAST = 5               # days read, before what it really did is said
FIXED = (20, 40)            # 10:00 to 20:00, what it is held against
ONE_DAY = timedelta(days=1)


def halves(mins):
    """[62] of (people on average, minutes with somebody there), or None."""
    out = []
    for s in range(SLOTS):
        v = [x for x in mins[s * 30:s * 30 + 30] if x is not None]
        out.append((sum(v) / float(len(v)), sum(1 for x in v if x))
                   if len(v) >= 15 else None)
    return out


def _tidy(on):
    """Short gaps closed, short stretches dropped."""
    for want, most in ((0, GAP), (1, STRETCH - 1)):
        s = 0
        while s < SLOTS:
            e = s
            while e < SLOTS and on[e] == on[s]:
                e += 1
            inner = s > 0 and on[s - 1] and e < SLOTS
            if on[s] == want and e - s <= most and (want or inner):
                on[s:e] = [1 - want] * (e - s)
            s = e
    return on


def hours(days, share):
    """[62] of 0 / 1: the half hours a room holds `share` of its usual
    fullest on half its days. days: halves() a day."""
    top = median([at_share([x[0] for x in d[20:40] if x] or [0], .9)
                  for d in days]) if days else 0
    need, on = max(ANYBODY, share * top), []
    for s in range(SLOTS):
        v = [d[s] for d in days if d[s]] if s >= FROM else []
        yes = sum(1 for people, there in v if there >= THERE
                  and people >= need)
        on.append(1 if len(v) >= LEAST and yes >= OFTEN * len(v) else 0)
    return _tidy(on)


def stretches(on):
    """[[from, to]] in minutes from midnight."""
    out = []
    for s, x in enumerate(on):
        if x and s and on[s - 1]:
            out[-1][1] = s * 30 + 30
        elif x:
            out.append([s * 30, s * 30 + 30])
    return out


def plan(days):
    """(full, few) of a room, as [62] of 0 / 1; `few` only outside `full`."""
    full = hours(days, QUARTER)
    anybody = hours(days, 0)
    return full, [1 if a and not f else 0 for a, f in zip(anybody, full)]


def units_minutes(stamps, values, start, alive):
    """1440 minutes of units running from one room's rows: each row's value
    (units on, 0 for off, None for not read) holds until the next row; a
    minute the loop was not running is None. stamps/values in time order,
    the row before start included; alive: [(from, to)] the loop ran."""
    out = [None] * 1440
    for i, t in enumerate(stamps):
        b = stamps[i + 1] if i + 1 < len(stamps) else start + ONE_DAY
        lo = max(0, int((t - start).total_seconds() // 60))
        hi = min(1440, int(-(-(b - start).total_seconds() // 60)))
        for m in range(lo, hi):
            out[m] = values[i]
    # the minutes the loop ran, marked in one pass over the stretches (3 Dec:
    # every minute was compared with every stretch -- 6 s of a cold page):
    # minute m is live when a <= start + m < b
    live = [False] * 1440
    for a, b in alive:
        lo = max(0, math.ceil((a - start).total_seconds() / 60.0))
        hi = min(1440, math.ceil((b - start).total_seconds() / 60.0))
        for m in range(lo, hi):
            live[m] = True
    return [v if ok else None for v, ok in zip(out, live)]


def ran(days, people):
    """What its read units really did: {"days" read, "on" days they ran,
    "from", "to" (the usual first on and last off), "empty_h" (hours a day
    they ran with nobody in)}, or None. days: units on a minute from midnight,
    31 hours a day (None = not read); people: the same days' people."""
    read = [(a[420:1860], p[420:1860]) for a, p in zip(days, people)
            if a and sum(v is not None for v in a[420:1860]) >= 720]
    if len(read) < RAN_LEAST:
        return None
    spans, empty = [], []
    for a, p in read:
        on = [i for i, v in enumerate(a) if v]
        if len(on) >= 30:
            spans.append((on[0] + 420, on[-1] + 421))
            empty.append(sum(1 for i in on if p[i] == 0) / 60.0)
    if len(spans) < 3:
        return {"days": len(read), "on": len(spans)}
    return {"days": len(read), "on": len(spans),
            "from": int(median(s[0] for s in spans)),
            "to": int(median(s[1] for s in spans)),
            "empty_h": round(sum(empty) / len(empty), 1)}


def tried(rooms):
    """Each day told from the days before it only: [hundredths of the hours
    people spend there held by the AC hours, with the one-unit hours, by 10:00
    to 20:00; hours a day the first runs; days]. rooms: a room's days."""
    total = [0.0, 0.0, 0.0, 0.0]
    ran_h = n = 0
    for days in rooms:
        for i in range(TRY_FROM, len(days)):
            full, few = plan(days[:i])
            n, ran_h = n + 1, ran_h + sum(full) / 2.0
            for s in range(FROM, SLOTS):
                p = days[i][s][0] if days[i][s] else 0
                total[0] += p
                total[1] += p * full[s]
                total[2] += p * max(full[s], few[s])
                total[3] += p * (FIXED[0] <= s < FIXED[1])
    if not total[0]:
        return None
    return [round(100 * x / total[0]) for x in total[1:]] + [
        round(ran_h / n, 1), n]


def learn(days, rooms, units=None):
    """{campus: {"rooms": {room: {"floor", "rank", "units", "full", "few",
    "ran"}}, "tried"}}. days, rooms: as closing_time.learn's (`units` a room's
    ACs); units: [{room: units on a minute}] of the same days."""
    out = {}
    for campus in sorted({v["campus"] for v in rooms.values()}):
        got, every = {}, []
        for r, v in rooms.items():
            if v["campus"] != campus or not v["ac"]:
                continue
            mine = [d[r] for d in days if r in d and sum(
                x is None for x in d[r][420:1440]) <= 90 and len(d[r]) >= 1440]
            half = [halves(a) for a in mine]
            if len(half) < LEAST:
                continue
            every.append(half)
            full, few = plan(half)
            row = {"floor": v["floor"], "rank": v["rank"],
                   "units": int(v.get("units") or 1),
                   "full": stretches(full), "few": stretches(few)}
            seen = ran([d.get(r) for d in units],
                       [d.get(r) or [None] * 1860 for d in days]) \
                if units else None
            if seen:
                row["ran"] = seen
            got[r] = row
        out[campus] = {"rooms": got, "tried": tried(every)}
    return out


def of(table, campus, today):
    return of_table(table, "ac_hours", campus, today)


# -------------------------------------------------------------------- words

def _span(s):
    return "%s to %s" % (_clock(s[0]), _clock(s[1]))


def on_off(row):
    """"on 10:30, off 18:30"; "when used" where a room has no hours."""
    if not row["full"]:
        return "only while it is used"
    return "; ".join("on %s, off %s" % (_clock(a), _clock(b))
                     for a, b in row["full"])


def one_unit(row):
    """When one unit is enough, or "" (half an hour beside the hours is not
    worth a word; the drawing has it)."""
    return " and ".join(_span(s) for s in row["few"]
                         if s[1] - s[0] >= 60)


def message(got, campus, short=lambda r: r):
    """The campus's timetable as a message for the people who switch the
    units, floor by floor."""
    out, floor = ["AC hours, %s (working days)" % campus], None
    for r, v in _order(got):
        if v["floor"] != floor:
            floor = v["floor"]
            out += ["", floor]
        out.append("%s: %s" % (short(r), on_off(v)))
    return "\n".join(out + [
        "", "Outside these hours: one AC, only while somebody is in. Off when "
        "the last one leaves."])


def chat_lines(got, campus, short=lambda r: r):
    """One campus's timetable for the chat."""
    if not got or not got["rooms"]:
        return ["%s: the AC hours are not worked out yet." % campus]
    out, floor = ["**%s, AC hours on a working day**" % campus], None
    for r, v in _order(got):
        if v["floor"] != floor:
            floor = v["floor"]
            out.append("**%s**" % floor)
        out.append("%s: %s" % (short(r), on_off(v)))
    return out


def room_line(table, room, today):
    """One line for a room's answer in the chat, or ""."""
    for campus in (table or {}).get("ac_hours") or {}:
        got = of(table, campus, today)
        if got and room in got["rooms"]:
            return "AC hours: %s." % on_off(got["rooms"][room])
    return ""


# ----------------------------------------------------------------- the page

CSS = """
.ah-r{display:grid;grid-template-columns:minmax(0,190px) minmax(0,170px) 1fr;
 gap:3px 16px;align-items:center;padding:10px 0;border-top:1px solid var(--line)}
.ah-r b{font-weight:600;color:var(--t1);font-size:.94rem;overflow-wrap:anywhere}
.ah-r b i{font-style:normal;font-weight:400;color:var(--t3);font-size:.8rem}
.ah-r .oo{color:var(--t1);font-size:1.02rem;font-weight:500;line-height:1.35}
.ah-r .oo span{display:block;white-space:nowrap}
.ah-r .oo.q{font-size:.88rem;color:var(--t3);font-weight:400}
.ah-r p{grid-column:3;margin:3px 0 0;font-size:.8rem;color:var(--t3);
 line-height:1.4}
.ah-r p em{font-style:normal;color:#b45309}
.dk .ah-r p em{color:#e9ad58}
.ah-b{position:relative;height:16px;background:var(--o1);border-radius:8px;
 overflow:hidden}
.ah-b i,.ah-b u{position:absolute;top:0;bottom:0;border-radius:4px}
.ah-b i{background:var(--o4)}
.ah-b u{background:var(--o2)}
.ah-w{position:relative;height:4px;margin-top:3px}
.ah-w i{position:absolute;top:0;bottom:0;border-radius:2px;background:var(--od)}
.ah .cl-x{grid-template-columns:minmax(0,190px) minmax(0,170px) 1fr}
.ah .cl-x em:first-child{transform:translateX(-50%)}
.ah-k{display:flex;flex-wrap:wrap;gap:6px 18px;font-size:.8rem;color:var(--t2);
 margin-top:12px}
.ah-k i{display:inline-block;width:22px;height:10px;border-radius:4px;
 margin-right:6px;vertical-align:-1px}
@media(max-width:760px){.ah-r{grid-template-columns:1fr auto}.ah-r .oo{
 text-align:right}.ah-r>div:not(.oo),.ah-r p{grid-column:1/-1}
 .ah .cl-x{grid-template-columns:1fr}.ah .cl-x span{display:none}}
"""
DAY = (7 * 60, 31 * 60)     # drawn: 07:00 to 07:00


def _x(m):
    return 100.0 * (min(DAY[1], max(DAY[0], m)) - DAY[0]) / (DAY[1] - DAY[0])


def _bars(spans, tag):
    return "".join('<%s style="left:%.1f%%;width:%.1f%%"></%s>' % (
        tag, _x(a), _x(b) - _x(a), tag) for a, b in spans)


def _order(got):
    return sorted(got["rooms"].items(), key=lambda kv: (
        tuple(kv[1]["rank"]), kv[0]))


def _row(name, v):
    n, full, seen = v["units"], v["full"], v.get("ran") or {}
    note = []
    if one_unit(v) and full:
        note.append("%s: %s, only while somebody is in" % (
            one_unit(v), "one AC" if n > 1 else "on"))
    elif one_unit(v):
        note.append("Somebody is usually in %s" % one_unit(v))
    if "from" in seen:
        said = "It ran %s, on %d of %d days read" % (
            _span((seen["from"], seen["to"])), seen["on"], seen["days"])
        if seen["empty_h"] >= .5:
            said += "; <em>%.1f h a day of it with nobody in</em>" % \
                seen["empty_h"]
        note.append(said)
    elif seen:
        note.append("Read on %d days, it ran on %d" % (seen["days"],
                                                        seen["on"]))
    times = '<div class="oo">%s</div>' % "".join(
        "<span>%s &ndash; %s</span>" % (_clock(a), _clock(b))
        for a, b in full) if full else \
        '<div class="oo q">only while used</div>'
    bar = '<div class="ah-b" role="img" aria-label="%s: %s">%s%s</div>' % (
        esc(name), esc(on_off(v)), _bars(v["few"], "u"), _bars(full, "i"))
    if "from" in seen:
        bar += '<div class="ah-w">%s</div>' % _bars(
            [(seen["from"], seen["to"])], "i")
    return '<div class="ah-r"><b>%s <i>%d AC%s</i></b>%s<div>%s</div>%s</div>' \
        % (esc(name), n, "" if n == 1 else "s", times, bar,
           "<p>%s.</p>" % ". ".join(note) if note else "")


def page(mode, got, campus, short=lambda r: r):
    """The campus's timetable, floor by floor; "" with nothing learnt."""
    if not got or not got["rooms"]:
        return ""
    from office_use import style
    ticks = "".join('<em style="left:%.1f%%">%s</em>' % (_x(h * 60), _clock(
        h * 60)) for h in range(8, 31, 4))
    axis = '<div class="cl-x"><span></span><span></span><div>%s</div></div>' \
        % ticks
    parts, floor = [], None
    for r, v in _order(got):
        if v["floor"] != floor:
            floor = v["floor"]
            parts.append('<div class="cl-s">%s</div>%s' % (esc(floor), axis))
        parts.append(_row(short(r), v))
    say = "Each room&rsquo;s AC on and off time on a working day, from when " \
          "people were in it over the last four weeks."
    t = got.get("tried")
    if t and t[4] >= 50:
        say += " Tried on days it had not seen, these hours hold <b>%d of " \
               "100</b> hours people spend in the rooms, and <b>%d</b> with " \
               "the one-AC hours; a fixed 10:00 to 20:00 holds %d." % tuple(
                   t[:3])
    return (
        style(mode) + "<style>%s%s</style>\n\n" % (
            AXIS_CSS.replace("\n", ""), CSS.replace("\n", ""))
        + '<div class="%s"><div class="box"><div class="lab">AC hours &middot; '
          '%s</div><p class="say">%s</p><div class="ah-k"><span><i style="'
          'background:var(--o4)"></i>AC on</span><span><i style="background:'
          'var(--o2)"></i>one AC, only while somebody is in</span><span><i '
          'style="background:var(--od);height:4px;vertical-align:3px"></i>what'
          ' it really ran, where a camera reads it</span></div>%s</div></div>'
        % ("ec ou ah dk" if mode == "dark" else "ec ou ah", esc(campus), say,
           "".join(parts)))