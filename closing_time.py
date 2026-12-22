"""When rooms and floors empty for the day: the usual time, and this evening.

22 Dec 2026 (Shamroze: "mujhe pata hona chahiye ke mera HR 8 baje khali hota
hai ... aik forecast honi chahiye ... ground floor ya AutoOS kitne baje khali
hota hai ... camera se tasveer bhi aani chahiye").

A room has emptied for the day the first time from 16:00 on that nobody works
in it (25 minutes or more) for two hours after. What is said of it is the
middle evening of four weeks, and the time it was empty by on eight evenings
of ten. Tried on evenings it had not seen (22 Dec, 54 rooms):

  * one exact minute is out by an hour, usually, and nothing else (the last
    five days, the same weekday) came nearer. So the page gives "by 19:00 on 8
    evenings of 10" beside the middle, and a room whose evenings lie far apart
    is listed as having no usual time;
  * a floor is steadier: half its people gone, usually within half an hour.

`learn` runs every night in come_back_learn.py and is kept in come_back.json
under "closing" (and so in its progress_days row): rooms and minutes, never a
name. Pure. The blurred picture of a room once it has emptied: closed_view.py
(the loop); its row and file are named here, so the hosted page needs no
OpenCV.
"""
import os
from datetime import datetime, timedelta
from statistics import median

from overview import esc

CODE = "_closed_view"       # the pictures' progress_days row
LOCAL = os.path.join("progress", "closed_view.json")
FROM, TO = 16 * 60, 31 * 60         # 16:00 to 07:00, minutes from midnight
STAY = 25                   # minutes: somebody at work, not somebody passing
GONE = 120                  # nobody for this long: emptied for the day
UNREAD = 90                 # minutes unwatched: that evening is not known
LEAST = 8                   # evenings known, or nothing is said
WIDE = 150                  # minutes from "2 of 10" to "8 of 10": no usual time
FLOOR_WIDE = 135            # the same for a floor's half gone, and quarter left
FLOOR_LEAST = 10            # people at a floor's fullest, or it says nothing
OLD = 10                    # days: an older table says nothing
AXIS = (16 * 60, 27 * 60)   # drawn: 16:00 to 03:00
SHOWN = 8                   # rooms before "more rooms"
TILES = 6                   # rooms that have emptied, before the rest
# what is no department of its own, whatever rooms.yaml's `dept` says
NOT_TEAMS = {"meeting rooms", "cafe", "vacant", "facilities", "mosque", ""}


# --------------------------------------------------------------- one evening

def of_day(mins):
    """The minute a room emptied for the day, from its people a minute from
    midnight on (31 hours; None = unwatched): FROM where nobody worked in it
    from 16:00 on, TO where it never emptied, None where it is not known."""
    a = (list(mins) + [None] * TO)[:TO]
    if sum(x is None for x in a[FROM:]) > UNREAD:
        return None
    stays, begin = [], None
    for i, x in enumerate(a + [0]):
        if x is not None and x >= 1:
            begin = i if begin is None else begin
        elif begin is not None and (x is not None or i == len(a)):
            if i - begin >= STAY:
                stays.append((begin, i))
            begin = None
    late = [s for s in stays if s[1] > FROM]
    if not late or late[0][0] - FROM >= GONE:
        return FROM
    for k, (_, end) in enumerate(late):
        after = late[k + 1][0] if k + 1 < len(late) else TO + GONE
        if end < TO and after - end >= GONE:
            return end
    return TO


def halves(mins):
    """[62] its people by the half hour, midnight to the next 07:00."""
    out = []
    for s in range(0, TO, 30):
        v = [x for x in mins[s:s + 30] if x is not None]
        out.append(round(sum(v) / float(len(v)), 1) if len(v) >= 10 else None)
    return out


def together(several):
    """Rooms as one, a minute at a time: their people added up."""
    out = []
    for at in zip(*several):
        v = [x for x in at if x is not None]
        out.append(sum(v) if v else None)
    return out


# -------------------------------------------------------------- four weeks

def at_share(v, p):
    """The value a share `p` of `v` lies at or under."""
    v = sorted(v)
    k = (len(v) - 1) * p
    i = int(k)
    return v[i] + (v[min(i + 1, len(v) - 1)] - v[i]) * (k - i)


def usual(v):
    """{"mid", "lo", "by", "all"}: the middle evening, the time it was empty by
    on two evenings of ten, and on eight; None with too few evenings."""
    v = [x for x in v if x is not None]
    if len(v) < LEAST:
        return None
    return {"mid": int(round(median(v))), "lo": int(round(at_share(v, .2))),
            "by": int(round(at_share(v, .8))), "all": v}


def steady(u):
    return u["by"] - u["lo"] <= WIDE and u["by"] < TO


def tried(rows):
    """[share of evenings empty by the "8 of 10" time, how many evenings], each
    told from the evenings before it only."""
    hit = []
    for v in rows:
        v = [x for x in v if x is not None]
        for i in range(LEAST, len(v)):
            hit.append(v[i] <= at_share(v[:i], .8))
    return [round(sum(hit) / float(len(hit)), 3) if hit else None, len(hit)]


def floor_usual(days, rooms):
    """(half, quarter): from when no more than half, and a quarter, of the
    day's most people are left there for an hour and a half; usual()'s dicts,
    or None where a floor holds too few people or its evenings lie apart."""
    got, tops = {.5: [], .25: []}, []
    for d in days:
        line = []
        for s in range(TO // 30):
            v = [d[r][s] for r in rooms if d.get(r) and d[r][s] is not None]
            line.append(sum(v) if v and len(v) >= .8 * len(rooms) else None)
        seen = [x for x in line[:48] if x is not None]
        if len(seen) < 40:
            continue
        tops.append(max(seen))
        for share in got:
            j = next((j for j in range(FROM // 30, len(line) - 2) if all(
                line[k] is not None and line[k] <= share * max(seen)
                for k in (j, j + 1, j + 2))), None)
            if j is not None:
                got[share].append(j * 30)
    if len(tops) < LEAST or median(tops) < FLOOR_LEAST:
        return None
    half, quarter = usual(got[.5]), usual(got[.25])
    if not half or not quarter or \
            max(half["by"] - half["lo"],
                quarter["by"] - quarter["lo"]) > FLOOR_WIDE:
        return None
    return half, quarter


def learn(days, rooms):
    """What the page needs of four weeks. days: [{room: its people a minute, 31
    hours}], the oldest first; rooms: {room: {"campus", "floor", "rank",
    "dept", "ac"}}, every indoor room (`ac`: one this is said of; the others
    only fill their floor)."""
    half = [{r: halves(a) for r, a in d.items()} for d in days]
    out = {}
    for campus in sorted({v["campus"] for v in rooms.values()}):
        mine = {r: v for r, v in rooms.items() if v["campus"] == campus}
        got, raw = {}, []
        for r, v in mine.items():
            if v["ac"]:
                ends = [of_day(d[r]) if r in d else None for d in days]
                raw.append(ends)
                u = usual(ends)
                if u:
                    dept = str(v.get("dept") or "")
                    got[r] = dict(u, dept="" if dept.lower() in NOT_TEAMS
                                  or dept.lower() in r.lower() else dept)
        teams = {}
        for r, v in mine.items():
            if v["ac"] and str(v.get("dept") or "").lower() not in NOT_TEAMS:
                teams.setdefault(v["dept"], []).append(r)
        depts = []
        for name, rs in sorted(teams.items()):
            if len(rs) > 1:
                u = usual([of_day(together([d[r] for r in rs]))
                           if all(r in d for r in rs) else None for d in days])
                if u:
                    depts.append(dict(u, name=name, rooms=len(rs)))
        floors = []
        for f in sorted({(v["rank"], v["floor"]) for v in mine.values()}):
            two = floor_usual(half, [r for r, v in mine.items()
                                     if v["floor"] == f[1]])
            if two:
                floors.append({"name": f[1], "half": two[0]["mid"],
                               "quarter": two[1]["mid"]})
        out[campus] = {"rooms": got, "depts": depts, "floors": floors,
                       "tried": tried(raw)}
    return out


# ------------------------------------------------------------- this evening

def evening(now):
    """("YYYY-MM-DD", the minute since its midnight) of the evening it is, from
    16:00 to 07:00; (None, 0) by day and on a weekend's."""
    m = now.hour * 60 + now.minute
    day = now.date()
    if m < TO - 1440:
        day, m = day - timedelta(days=1), m + 1440
    if m < FROM or day.weekday() > 4:
        return None, 0
    return day.strftime("%Y-%m-%d"), m


def minute_of(at, day):
    """`at` (a datetime on the page's clock) in minutes since `day`'s
    midnight."""
    return int((at.replace(tzinfo=None) - datetime.strptime(
        day, "%Y-%m-%d")).total_seconds() // 60)


def tonight(u, status, emptied, now):
    """(kind, words) of one room now. emptied: the minute it last emptied;
    now: the minute it is, 0 by day. Kinds: gone, in, late, none."""
    if now < FROM or status not in ("occupied", "empty"):
        return "none", ""
    if status == "empty":
        if emptied is None:
            return "gone", "empty now"
        return "gone", "empty since %s" % _clock(emptied) \
            if emptied >= FROM else "empty since before 16:00"
    if now > u["by"]:
        return "late", "in use, later than usual"
    return "in", "in use now"


def expected(rooms, at):
    """How many of the rooms are usually empty by minute `at`."""
    return int(round(sum(sum(x <= at for x in u["all"]) / float(len(u["all"]))
                         for u in rooms.values())))


def of(table, campus, today):
    """One campus's share of the night's table, or None (none, or too old)."""
    return of_table(table, "closing", campus, today)


def of_table(table, part, campus, today):
    try:
        if (datetime.strptime(today, "%Y-%m-%d") - datetime.strptime(
                table["day"], "%Y-%m-%d")).days > OLD:
            return None
        got = table[part][campus]
        return got if got["rooms"] else None
    except (KeyError, TypeError, ValueError):
        return None


# ----------------------------------------------------------------- the card

# the clock line and the headings, ac_hours.py's too
AXIS_CSS = """
.cl-x{display:grid;grid-template-columns:minmax(0,190px) 1fr minmax(0,250px);
 gap:16px;font-size:.72rem;color:var(--t3);margin-top:8px}
.cl-x div{position:relative;height:16px}
.cl-x em{position:absolute;font-style:normal;transform:translateX(-50%)}
.cl-x em:first-child{transform:none}
.cl-s{font-size:.82rem;color:var(--t2);margin:18px 0 4px;font-weight:600}
"""
CSS = AXIS_CSS + """
.cl-r{display:grid;grid-template-columns:minmax(0,190px) 1fr minmax(0,250px);
 gap:4px 16px;align-items:center;padding:9px 0;border-top:1px solid var(--line)}
.cl-r b{font-weight:600;color:var(--t1);font-size:.92rem;overflow-wrap:anywhere}
.cl-r b i{font-style:normal;font-weight:400;color:var(--t3);font-size:.8rem}
.cl-r .tx{font-size:.84rem;color:var(--t2);line-height:1.4}
.cl-r .tx strong{font-weight:600;color:var(--t1)}
.cl .now{color:var(--o5);font-weight:600}
.cl-b{position:relative;height:16px;background:var(--o1);border-radius:8px}
.cl-b i{position:absolute;top:4px;bottom:4px;border-radius:4px;
 background:var(--o3)}
.cl-b u{position:absolute;top:2px;width:12px;height:12px;border-radius:50%;
 margin-left:-6px;background:var(--o5);box-shadow:0 0 0 2px var(--s1)}
.cl-b s{position:absolute;top:-3px;bottom:-3px;width:2px;background:var(--t1);
 opacity:.55}
.cl-m>summary{cursor:pointer;color:var(--o5);font-weight:600;font-size:.86rem;
 padding:12px 0 6px}
.cl-t{display:grid;grid-template-columns:repeat(auto-fill,minmax(150px,1fr));
 gap:12px;margin-top:8px}
.cl-t div{font-size:.8rem;color:var(--t2);line-height:1.4;min-width:0}
.cl-t b{display:block;font-weight:600;color:var(--t1);font-size:.88rem;
 overflow-wrap:anywhere}
.cl-t img{display:block;width:100%;aspect-ratio:16/9;object-fit:cover;
 border-radius:10px;margin-bottom:5px;background:var(--o1)}
.cl small{display:block;color:var(--t3);font-size:.76rem;line-height:1.5;
 margin-top:12px}
@media(max-width:760px){.cl-r,.cl-x{grid-template-columns:1fr;gap:5px}
 .cl-x span{display:none}.cl-t{grid-template-columns:1fr 1fr}}
"""


def _clock(m):
    m = int(round(m))
    return "%02d:%02d" % (m // 60 % 24, m % 60)


def _near(m):
    """To five minutes: no finer than it is known."""
    return _clock(5 * round(m / 5.0))


def _x(m):
    a, b = AXIS
    return 100.0 * (min(b, max(a, m)) - a) / (b - a)


def _bar(lo, mid, hi, now, what):
    return ('<div class="cl-b" role="img" aria-label="%s"><i style="left:%.1f%%'
            ';width:%.1f%%"></i><u style="left:%.1f%%"></u>%s</div>' % (
                esc(what), _x(lo), max(1.0, _x(hi) - _x(lo)), _x(mid),
                '<s style="left:%.1f%%"></s>' % _x(now)
                if AXIS[0] <= now <= AXIS[1] else ""))


def words(u):
    """"about 18:40, by 19:00 on 8 evenings of 10", in plain text."""
    if u["by"] <= FROM:
        return "before 16:00"
    if u["mid"] <= FROM:
        return "before 16:00 on half the evenings, by %s on 8 of 10" % _near(
            u["by"])
    if u["by"] >= TO:
        return "about %s, some nights not at all" % _near(u["mid"])
    return "about %s, by %s on 8 evenings of 10" % (_near(u["mid"]),
                                                    _near(u["by"]))


def _row(name, u, now, state="", small=""):
    first, _, rest = words(u).partition(", ")
    return ('<div class="cl-r"><b>%s%s</b>%s<div class="tx">%s%s</div></div>' % (
        esc(name), " <i>%s</i>" % esc(small) if small else "",
        _bar(u["lo"], u["mid"], u["by"], now,
             "%s: usually empty %s" % (name, words(u))),
        "<strong>%s</strong>%s" % (esc(first), ", " + esc(rest) if rest
                                   else ""),
        ' &middot; <span class="now">%s</span>' % esc(state) if state else ""))


def _tile(name, u, state, now, picture):
    """An empty room: its picture, since when, its usual time; before that
    time people often come back, and it says so."""
    img = ""
    if picture:
        img = '<img loading="lazy" src="data:image/jpeg;base64,%s" alt="%s ' \
              'after it emptied, at %s, blurred">' % (
                  picture[0], esc(name), esc(picture[1]))
    return '<div>%s<b>%s</b>%s<br>usually %s%s</div>' % (
        img, esc(name), esc(state), esc(words(u).split(", ")[0]),
        "; may fill again" if now < u["lo"] else "")


def card(mode, got, campus, live=None, now=0, views=None, short=lambda r: r):
    """The card, or "" with nothing learnt. got: of()'s; live: {room: (status,
    the minute it emptied)}; now: evening()'s minute; views: {room: (base64
    JPEG, "HH:MM")} of rooms that have emptied, None where no picture is ever
    shown (the energy edition)."""
    if not got:
        return ""
    from office_use import style
    rooms, live = got["rooms"], live or {}
    state = {r: tonight(u, *live.get(r, (None, None)), now)
             for r, u in rooms.items()}
    order = sorted(rooms, key=lambda r: (rooms[r]["mid"], r))
    gone = sorted((r for r in order if state[r][0] == "gone"),
                  key=lambda r: -(live[r][1] or 0))
    sure = [r for r in order if r not in gone and steady(rooms[r])]
    loose = [r for r in order if r not in gone and not steady(rooms[r])]

    def row(r):
        return _row(short(r), rooms[r], now, state[r][1], rooms[r]["dept"])
    say = "Usually empty by 19:00: <b>%d of %d rooms</b>; by 21:00: <b>%d</b>;" \
          " by 23:00: <b>%d</b>." % (
              expected(rooms, 19 * 60), len(rooms), expected(rooms, 21 * 60),
              expected(rooms, 23 * 60))
    read = [r for r in order if state[r][0] != "none"]
    if read:
        say += " Empty now: <b>%d of %d</b>." % (len(gone), len(read))
    ahead = [r for r in sure if rooms[r]["mid"] >= max(now, FROM + 1)
             and state[r][0] in ("in", "none")]
    if ahead:
        say += " Next: %s." % ", ".join("%s about %s" % (
            esc(short(r)), _near(rooms[r]["mid"])) for r in ahead[:3])
    ticks = "".join('<em style="left:%.1f%%">%s</em>' % (_x(h * 60), _clock(
        h * 60)) for h in range(16, 28, 2))
    axis = '<div class="cl-x"><span></span><div>%s</div><span></span></div>' \
        % ticks
    parts = ['<div class="box"><div class="lab">When rooms empty for the day'
             '</div><p class="say">%s</p>' % say]
    if gone:
        tiles = [_tile(short(r), rooms[r], state[r][1], now,
                       (views or {}).get(r))
                 for r in gone]
        parts.append('<div class="cl-s">Empty now, the latest first</div><div '
                     'class="cl-t">%s</div>' % "".join(tiles[:TILES]))
        if tiles[TILES:]:
            parts.append('<details class="cl-m"><summary>%d more</summary><div '
                         'class="cl-t">%s</div></details>' % (
                             len(tiles) - TILES, "".join(tiles[TILES:])))
    if sure:
        parts.append('<div class="cl-s">%s</div>%s%s' % (
            "Not empty yet: when it usually is" if read
            else "Rooms, the earliest first", axis,
            "".join(row(r) for r in sure[:SHOWN])))
        if sure[SHOWN:]:
            parts.append('<details class="cl-m"><summary>%d more rooms'
                         '</summary>%s</details>' % (
                             len(sure) - SHOWN,
                             "".join(row(r) for r in sure[SHOWN:])))
    if loose:
        parts.append('<details class="cl-m"><summary>No usual time: %d room%s '
                     'whose evenings lie far apart</summary>%s</details>' % (
                         len(loose), "" if len(loose) == 1 else "s",
                         "".join(row(r) for r in loose)))
    wide = "".join(
        '<div class="cl-r"><b>%s</b>%s<div class="tx"><strong>half gone by %s'
        '</strong>, a quarter left from %s</div></div>' % (
            esc(f["name"]), _bar(f["half"], f["half"], f["quarter"], now,
                                 "%s: half gone by %s, a quarter left from %s"
                                 % (f["name"], _clock(f["half"]),
                                    _clock(f["quarter"]))),
            _clock(f["half"]), _clock(f["quarter"])) for f in got["floors"])
    wide += "".join(_row(d["name"], d, now, "", "%d rooms" % d["rooms"])
                    for d in got["depts"])
    if wide:
        parts.append('<div class="cl-s">Floors and departments</div>%s%s' % (
            axis, wide))
    small = "The dot is the middle evening of the last four weeks; the bar runs" \
            " from 2 evenings of 10 to 8. Empty = nobody at work there for the " \
            "next two hours."
    share, n = got["tried"]
    if n >= 50:
        small += " Tried on evenings it had not seen, a room was empty by its " \
                 "&ldquo;8 of 10&rdquo; time on %d of 100." % round(100 * share)
    if gone and views is not None:
        small += " Pictures: the room some minutes after it emptied, blurred."
    parts.append("<small>%s</small></div>" % small)
    return (style(mode) + "<style>%s</style>\n\n" % CSS.replace("\n", "")
            + '<div class="%s">%s</div>' % (
                "ec ou cl dk" if mode == "dark" else "ec ou cl",
                "".join(parts)))


def fresh(data, day):
    """{room: (base64 JPEG, "HH:MM")} of this evening's pictures."""
    if not day or (data or {}).get("day") != day:
        return {}
    return {r: (v["jpg"], str(v["at"])[11:16])
            for r, v in (data.get("rooms") or {}).items()
            if v.get("jpg") and v.get("at")}


# ----------------------------------------------------------------- the chat

def chat_lines(got, campus, live=None, now=0, short=lambda r: r):
    """"kab khali hota hai": one campus in a few lines."""
    if not got:
        return ["When rooms empty at %s is not known yet." % campus]
    rooms = got["rooms"]
    out = ["**When rooms usually empty, %s**" % campus]
    left = [r for r in sorted(rooms, key=lambda r: rooms[r]["mid"])
            if steady(rooms[r]) and tonight(
                rooms[r], *(live or {}).get(r, (None, None)), now)[0] != "gone"]
    out += ["%s: %s" % (short(r), words(rooms[r])) for r in left[:6]]
    out += ["%s: half gone by %s, a quarter left from %s" % (
        f["name"], _clock(f["half"]), _clock(f["quarter"]))
        for f in got["floors"]]
    out += ["%s: %s" % (d["name"], words(d)) for d in got["depts"]]
    out.append("Type a room's name for that room.")
    return out


def room_line(table, room, today):
    """One line for a room's own answer in the chat, or ""."""
    for campus in (table or {}).get("closing") or {}:
        got = of(table, campus, today)
        if got and room in got["rooms"]:
            u = got["rooms"][room]
            return "Usually empty for the day %s%s." % (
                words(u), "" if steady(u) else " (its evenings lie far apart)")
    return ""