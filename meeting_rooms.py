"""Meeting rooms from the cameras: how much each is really used, by how
many, and how many are ever busy at once (3 Dec).

Shamroze, 2 Dec: Envoy is the target -- "jo wo kar raha hum nahi kar re, us
se agay barhna". Envoy's room analytics come from bookings and check-ins;
these come from what the cameras counted, so a booked room nobody entered
is not "used" and a room used without a booking is.

Pure: no Streamlit, no database (the dashboard hands in each room's day,
minute by minute, as day_story.by_minute gives it: people, 0 for empty,
None for not watched). Office hours only. Never a person, only counts.
"""
from statistics import median

MERGE_MIN = 10          # a gap this short inside a meeting is the same meeting
BRIEF_MIN = 15          # this short, by BRIEF_PEOPLE or fewer: somebody passing
BRIEF_PEOPLE = 2
LEAST_WATCHED = 0.5     # a day watched less than this share of the office hours is left out
RARE = 15.0             # used under this % of the office day: rarely used
DEMAND = 70.0           # used this % or more: in demand

# Rooms that are meeting rooms though their department says otherwise
NAMED = ("Board Room", "Meeting Room", "Learning Center")
NOT = ("Lobby", "Corridor")

# Chairs per meeting room, for "too big / too small" -- reference only
# (3 Dec, Shamroze: the Life app's meeting-room list, "life reference ke
# liye ... ktne or konse meeting room hyn"; the use itself is always the
# cameras'). A room not here says nothing about its size.
SEATS = {
    "Basement Meeting Room": 7,
    # Life's "Reception Room": the long dark table and its ten orange and
    # white chairs, as the camera shows the Board Room (twin_rooms.buildBoard)
    "140-H Board Room": 10,
    # 141-D's Meeting Room 1 and 2, the first floor's two
    "141 MR 01 (1st floor)": 6,
    "141 MR 02 (1st floor)": 6,
    # the second floor's and 141-C's small rooms (Meeting Space 1 and 2,
    # Tree of Success, 141-C's MR1 and MR2): four chairs each
    "141-D MR01 (2nd floor)": 4,
    "141-D MR02 (2nd floor)": 4,
    # NOT "141 Room 32 (green carpet)" (until 17 Dec "... Meeting Room"):
    # its camera (cd_nvr1 ch16, 3 Dec 10:58) shows a work room -- desks with monitors round a long
    # table, about fifteen chairs -- none of Life's four-chair rooms
}

# The names on the booking list (Life, Shamroze's screenshot of 3 Dec
# evening: ten rooms, 4 at 140-H, 6 at 141-D), for the camera rooms that
# are those rooms. 141-D's two 4-chair camera rooms on the second floor
# taken as Meeting Space 1 and 2 by their size (Shamroze: "apne hisaab se
# ... jtne arahe hyn wohi"); the third 4-chair room, Tree of Success, then
# has no camera.
LIFE_NAMES = {
    "Basement Meeting Room": "Basement Meeting Room",
    "140-H Board Room": "Reception Room",
    "141 MR 01 (1st floor)": "Meeting Room 1",
    "141 MR 02 (1st floor)": "Meeting Room 2",
    "141-D MR01 (2nd floor)": "Meeting Space 1",
    "141-D MR02 (2nd floor)": "Meeting Space 2",
}

# On the booking list but in no camera (3 Dec): said so, never guessed
UNSEEN = {
    "140-H": [("ECHO-1", 2, "first floor, a booth"),
              ("Glass Room", 6, "ground floor")],
    # Shamroze, 3 Dec: the corner room of 141-D, not the Reception Meeting
    # Room; probably in no camera
    "141-C/D": [("Tree Room", 8, "141-D ground floor, the corner room"),
                ("Tree of Success Room", 4, "141-D")],
}
WEEKDAYS = ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")


def label(name):
    """The booking list's name for a camera room, else its own."""
    return LIFE_NAMES.get(name) or name


def is_meeting(name, dept=None, private=None):
    """A meeting room: only the camera rooms matched to the meeting rooms on
    the Life list (SEATS) -- 3 Dec, Shamroze: "jo bhja h woi daldo"; the
    Room 32 "Meeting Room" camera shows a work room. Never a room with
    private hours (the 141 gym is never on this page)."""
    name = str(name or "")
    # a frame's empty cell is NaN, which is truthy: only a real value counts
    has_private = (private is not None and private == private
                   and str(private).strip() not in ("", "[]", "None"))
    if has_private or any(n in name for n in NOT):
        return False
    return name in SEATS


def _runs(values, merge=MERGE_MIN):
    """(first, last+1, most people) for each stretch with people in, gaps
    of up to `merge` unwatched-or-empty minutes joined."""
    out = []
    for i, v in enumerate(values):
        if not v:
            continue
        if out and i - out[-1][1] <= merge:
            a, _, most = out[-1]
            out[-1] = (a, i + 1, max(most, v))
        else:
            out.append((i, i + 1, v))
    return out


def figures(days):
    """One room over several days.

    days: [(minutes, (from_h, to_h))] -- 1440 values a day and that day's
    office hours. Returns None when no day was watched enough, else
    {days, used_pct, meetings_a_day, median_min, group, group_big, solo_h}:
    the share of watched office minutes somebody was in; meetings a day
    (stays, not brief visits); their usual length; the usual and the
    larger (90th percentile) number of people in one; hours a day with one
    person alone in it for 45 minutes or more."""
    watched = used = 0
    meets, solo, n = [], 0.0, 0
    for minutes, (h0, h1) in days:
        span = list(minutes[int(h0 * 60):int(h1 * 60)])
        seen = sum(1 for v in span if v is not None)
        if not span or seen < LEAST_WATCHED * len(span):
            continue
        n += 1
        watched += seen
        used += sum(1 for v in span if v)
        for a, b, most in _runs(span):
            length = b - a
            if length <= BRIEF_MIN and most <= BRIEF_PEOPLE:
                continue
            meets.append((length, most))
            if most == 1 and length >= 45:
                solo += length / 60.0
    if not n or not watched:
        return None
    groups = sorted(m for _, m in meets)
    big = groups[min(len(groups) - 1, int(0.9 * len(groups)))] if groups \
        else None
    return {"days": n, "used_pct": 100.0 * used / watched,
            "meetings_a_day": len(meets) / float(n),
            "median_min": median(l for l, _ in meets) if meets else None,
            "group": median(groups) if groups else None,
            "group_big": big, "solo_h": solo / n}


def verdict(f, seats=None):
    """(word, why) for one room's figures; `seats` its chairs, when known."""
    if f is None:
        return "not watched", "the cameras did not watch it enough"
    u = f["used_pct"]
    if u < RARE:
        return "rarely used", ("in use %d%% of the office day" % round(u))
    if u >= DEMAND:
        return "in demand", ("in use %d%% of the office day: a second room "
                             "may be needed" % round(u))
    if f["group"] is not None and f["group"] <= 1.5 and f["meetings_a_day"]:
        return "used alone", ("most stays are one person: a meeting room "
                              "used as a quiet desk")
    if seats and f["group"] is not None:
        # half the meetings or more: the usual (median) group against chairs
        if f["group"] > seats:
            return "too small", ("usually %g people for %d chairs"
                                 % (f["group"], seats))
        if f["group"] <= max(2, seats / 3.0):
            return "too big", ("usually %g people in %d chairs: a smaller "
                               "room would do" % (f["group"], seats))
    return "well used", "in use %d%% of the office day" % round(u)


def seats_of(name):
    """Chairs for a room, by its name in rooms.yaml (SEATS), or None."""
    return SEATS.get(name)


def together(per_room_days):
    """How many of these rooms were busy at the same time.

    per_room_days: {room: [(minutes, hours)]}, the same days in the same
    order for every room. Returns (average, most, rooms): on average over
    the watched office minutes how many were busy at once, the most ever,
    and how many rooms there are -- "on average 2.1 of 8 busy at once, at
    most 6". (The day's peak alone said "8 of 8" when, for a minute, every
    room had somebody in.)"""
    names = list(per_room_days)
    if not names:
        return None
    ndays = min(len(v) for v in per_room_days.values())
    total = minutes = top = 0
    for k in range(ndays):
        h0, h1 = per_room_days[names[0]][k][1]
        for i in range(int(h0 * 60), int(h1 * 60)):
            busy, seen = 0, False
            for nm in names:
                v = per_room_days[nm][k][0][i]
                if v is not None:
                    seen = True
                    busy += 1 if v else 0
            if seen:
                total += busy
                minutes += 1
                top = max(top, busy)
    if not minutes:
        return None
    return round(total / float(minutes), 1), top, len(names)


def heat(per_room_days, weekdays):
    """When the meeting rooms are busy, Envoy's "peak times": {(weekday,
    hour): share of the rooms' watched minutes that hour with somebody in,
    %} over the days given -- weekdays[k] the weekday (0 Monday) of day k --
    and the office hours (from, to) of the first day. None without data."""
    names = list(per_room_days)
    if not names:
        return None
    busy, seen = {}, {}
    ndays = min(len(v) for v in per_room_days.values())
    h0, h1 = per_room_days[names[0]][0][1] if ndays else (10, 20)
    for k in range(ndays):
        wd = weekdays[k]
        for nm in names:
            minutes, (a, b) = per_room_days[nm][k]
            for i in range(int(a * 60), int(b * 60)):
                v = minutes[i]
                if v is None:
                    continue
                key = (wd, i // 60)
                seen[key] = seen.get(key, 0) + 1
                if v:
                    busy[key] = busy.get(key, 0) + 1
    if not seen:
        return None
    return {"cells": {k: 100.0 * busy.get(k, 0) / n for k, n in seen.items()},
            "hours": (int(h0), int(-(-h1 // 1)))}


def summary(per_room_days, seats=None):
    """The campus's meetings in one line, Envoy's headline figures: {rooms,
    meetings_a_day, median_min, fill, small_in_big} -- meetings a day over
    all the rooms; their usual length; on average how much of a room's
    chairs a meeting fills (rooms with known chairs); the share of meetings
    of two or fewer people in a room of six chairs or more. None without a
    watched day."""
    seats = seats if seats is not None else SEATS
    lengths, fills, small, sized, days = [], [], 0, 0, 0
    for name, days_ in per_room_days.items():
        chairs = seats.get(name)
        for minutes, (h0, h1) in days_:
            span = list(minutes[int(h0 * 60):int(h1 * 60)])
            if not span or sum(1 for v in span if v is not None) \
                    < LEAST_WATCHED * len(span):
                continue
            days += 1
            for a, b, most in _runs(span):
                if b - a <= BRIEF_MIN and most <= BRIEF_PEOPLE:
                    continue
                lengths.append(b - a)
                if chairs:
                    fills.append(min(1.0, most / float(chairs)))
                    sized += 1
                    if chairs >= 6 and most <= 2:
                        small += 1
    if not days:
        return None
    rooms = len(per_room_days)
    return {"rooms": rooms,
            # room-days over rooms: the days the campus was watched
            "meetings_a_day": len(lengths) / (days / float(rooms)),
            "median_min": median(lengths) if lengths else None,
            "fill": 100.0 * sum(fills) / len(fills) if fills else None,
            "small_in_big": 100.0 * small / sized if sized else None}


def now_board(live, names):
    """[(name, state, people, since)] for the rooms now -- state "in use",
    "free" or "not read"; live: {room: {"status", "people", "since"}} from
    the loop's latest pass (since: a Timestamp or None)."""
    out = []
    for n in names:
        r = live.get(n) or {}
        st_ = r.get("status")
        if st_ == "occupied":
            out.append((n, "in use", int(r.get("people") or 0), r.get("since")))
        elif st_ == "empty":
            out.append((n, "free", 0, r.get("since")))
        else:
            out.append((n, "not read", None, None))
    order = {"in use": 0, "free": 1, "not read": 2}
    return sorted(out, key=lambda x: (order[x[1]], label(x[0])))


def _esc(s):
    return (str(s).replace("&", "&amp;").replace("<", "&lt;")
            .replace(">", "&gt;").replace('"', "&quot;"))


def _clock(t):
    """'2:05 pm' in Karachi time, or ''."""
    if t is None:
        return ""
    try:
        import pandas as pd
        t = pd.Timestamp(t)
        if t.tzinfo is not None:
            t = t.tz_convert("Asia/Karachi")
        return t.strftime("%I:%M %p").lstrip("0").lower()
    except (TypeError, ValueError):
        return ""


def board_html(board, c):
    """Envoy's room-display board: each room now, in use or free."""
    if not board:
        return ""
    cells = []
    for name, state, people, since in board:
        seats = seats_of(name)
        tone = {"in use": c["ran"], "free": c["on"]}.get(state, c["faint"])
        what = ("%d %s%s" % (people, "person" if people == 1 else "people",
                             (" of %d chairs" % seats) if seats else "")
                if state == "in use" else
                ("%d chairs" % seats if seats else "") if state == "free"
                else "the camera did not answer")
        when = _clock(since)
        cells.append(
            '<div style="flex:1 1 150px;min-width:140px;border:1px solid %s;'
            'border-left:4px solid %s;border-radius:10px;padding:8px 10px;'
            'background:%s"><div style="font-weight:700;font-size:.86rem;'
            'color:%s">%s</div><div style="font-size:.76rem;color:%s;'
            'margin-top:2px"><b style="color:%s">%s</b>%s%s</div></div>'
            % (c["line"], tone, c["surface"], c["text"], _esc(label(name)),
               c["muted"], tone, state.capitalize(),
               (" &middot; " + _esc(what)) if what else "",
               (" &middot; since %s" % when) if when else ""))
    return ('<div style="font-size:.82rem;font-weight:700;color:%s;margin:4px '
            '0 6px">Right now</div><div style="display:flex;flex-wrap:wrap;'
            'gap:8px;margin-bottom:14px">%s</div>' % (c["text"], "".join(cells)))


def heat_html(h, c):
    """Weekday x hour, the share of the rooms in use, as a grid of cells."""
    if not h:
        return ""
    h0, h1 = h["hours"]
    days = sorted({wd for wd, _ in h["cells"]})
    head = "".join('<th style="font-weight:500;color:%s;padding:2px 0;'
                   'font-size:.68rem;min-width:28px">%s</th>'
                   % (c["muted"], (str(x % 12 or 12) + ("a" if x < 12 else "p")))
                   for x in range(h0, h1))
    rows = []
    for wd in days:
        tds = []
        for x in range(h0, h1):
            v = h["cells"].get((wd, x))
            if v is None:
                tds.append('<td style="padding:1px"><div style="height:22px;'
                           'border-radius:4px;background:%s"></div></td>'
                           % c["line"])
                continue
            a = 0.12 + 0.88 * min(1.0, v / 80.0)
            tds.append('<td style="padding:1px" title="%s %d:00 -- %d%% in use">'
                       '<div style="height:22px;border-radius:4px;background:'
                       'rgba(229,72,77,%.2f);font-size:.62rem;line-height:22px;'
                       'text-align:center;color:%s">%d</div></td>'
                       % (WEEKDAYS[wd], x, round(v), a,
                          "#fff" if a > 0.55 else c["text"], round(v)))
        rows.append('<tr><td style="font-size:.72rem;color:%s;padding-right:6px">'
                    '%s</td>%s</tr>' % (c["muted"], WEEKDAYS[wd], "".join(tds)))
    return ('<div style="font-size:.82rem;font-weight:700;color:%s;margin:16px '
            '0 2px">When the meeting rooms are busy</div><div style="font-size:'
            '.74rem;color:%s;margin-bottom:6px">%% of the rooms’ watched '
            'minutes with somebody in, by weekday and hour.</div><div style='
            '"overflow-x:auto"><table style="border-collapse:separate;border-'
            'spacing:0;width:100%%"><tr><th></th>%s</tr>%s</table></div>'
            % (c["text"], c["muted"], head, "".join(rows)))


def summary_html(s, c):
    """The headline: meetings a day, their usual length, how full."""
    if not s:
        return ""
    bits = ["<b>%.1f</b> meetings a day in %d rooms" % (s["meetings_a_day"],
                                                        s["rooms"])]
    if s["median_min"]:
        bits.append("usually <b>%d min</b>" % round(s["median_min"]))
    if s["fill"] is not None:
        bits.append("a meeting fills <b>%d%%</b> of the chairs" % round(s["fill"]))
    if s["small_in_big"] is not None:
        bits.append("<b>%d%%</b> are two people or fewer in a room of six "
                    "chairs or more" % round(s["small_in_big"]))
    return ('<div style="font-size:.86rem;color:%s;margin-bottom:10px">%s</div>'
            % (c["text"], " &middot; ".join(bits)))


TONE = {"rarely used": "ran", "in demand": "on", "used alone": "ran",
        "too big": "ran", "too small": "ran", "well used": "on",
        "not watched": "faint"}


def page(rows, both, free, c, days, unseen=None, board=None, heat_=None,
         summ=None):
    """The meeting rooms, as HTML -- Envoy's Rooms from the cameras (3 Dec
    evening): the headline (summary_html), each room now (board_html), the
    rooms' cards, when they are busy (heat_html), and the booking list's
    rooms no camera sees.

    rows: [(name, short, figures)]; both: together()'s answer or None;
    free: short names of meeting rooms with nobody in now (when there is no
    board); c: the dashboard's colours (text, muted, faint, line, on, ran,
    surface); board: now_board()'s rows; heat_: heat(); summ: summary()."""
    if not rows:
        return ""
    head = ('<div style="margin:22px 0 6px;font-size:1.15rem;font-weight:'
            '720;color:%s">Meeting rooms</div><div style="font-size:.8rem;'
            'color:%s;margin-bottom:10px">From the cameras over the last %d '
            'working days, office hours: how much of the day each was really '
            'in use, meetings a day (stays, not people passing), and the '
            'usual group. Not from bookings: a booked room nobody entered '
            'is not counted as used.</div>' % (c["text"], c["muted"], days))
    top = []
    if both:
        avg, most, total = both
        top.append("on average <b>%g of %d</b> busy at once in office hours,"
                   " at most <b>%d</b>" % (avg, total, most))
    if free is not None and not board:
        top.append(("free now: <b>%s</b>" % _esc(", ".join(free))) if free
                   else "none free now")
    strip = ('<div style="font-size:.86rem;color:%s;margin-bottom:12px">%s'
             '</div>' % (c["text"], " &middot; ".join(top))) if top else ""
    head += summary_html(summ, c) + strip + board_html(board, c)
    strip = ""
    cards = []
    for name, short, f in sorted(rows, key=lambda r: -(r[2] or {}).get(
            "used_pct", -1)):
        seats = seats_of(name)
        word, why = verdict(f, seats)
        # the booking list's name first, the camera room's under it
        title = label(name)
        # "141-D MR01 (2nd floor)" said "141-D MR01, 2nd floor" in brackets
        cam = short.replace(" (", ", ").replace(")", "")
        short = (_esc(title) if title == name else
                 '%s <span style="font-weight:400;font-size:.72rem;color:%s">'
                 '(%s)</span>' % (_esc(title), c["muted"], _esc(cam)))
        if seats:
            short = "%s &middot; %d chairs" % (short, seats)
        tone = c.get(TONE.get(word, "faint"), c["muted"])
        if f:
            pct = max(0.0, min(100.0, f["used_pct"]))
            bar = ('<div style="height:6px;border-radius:3px;background:%s;'
                   'margin:8px 0 6px"><div style="width:%.0f%%;height:6px;'
                   'border-radius:3px;background:%s"></div></div>'
                   % (c["line"], pct, tone))
            facts = ("%.1f meetings a day" % f["meetings_a_day"])
            if f["median_min"]:
                facts += " &middot; usually %d min" % round(f["median_min"])
            if f["group"] is not None:
                facts += " &middot; usually %s %s" % (
                    ("%g" % f["group"]), "person" if f["group"] == 1
                    else "people")
                if f["group_big"] and f["group_big"] > f["group"]:
                    facts += " (up to %d)" % f["group_big"]
        else:
            bar, facts = "", ""
        cards.append(
            '<div style="flex:1 1 220px;min-width:200px;background:%s;border:'
            '1px solid %s;border-radius:12px;padding:12px 14px">'
            '<div style="font-weight:700;color:%s">%s</div>'
            '<div style="font-size:.78rem;color:%s;margin-top:2px">'
            '<b style="color:%s">%s</b> &middot; %s</div>%s'
            '<div style="font-size:.78rem;color:%s">%s</div></div>'
            % (c["surface"], c["line"], c["text"], short, c["muted"],
               tone, _esc(word), _esc(why), bar, c["muted"], facts))
    tail = ""
    if unseen:
        tail = ('<div style="font-size:.78rem;color:%s;margin-top:8px">On the '
                'booking list but in no camera, so not counted: %s.</div>'
                % (c["muted"], "; ".join("%s (%d chairs, %s)" % (
                    _esc(n), s, _esc(w)) for n, s, w in unseen)))
    tail += ('<div style="font-size:.74rem;color:%s;margin-top:6px">Bookings '
             '(the Life app) are not connected: a room booked and never used '
             '(a no-show) cannot be told yet -- only what the cameras saw.'
             '</div>' % c["muted"])
    return (head + strip + '<div style="display:flex;flex-wrap:wrap;gap:10px">'
            + "".join(cards) + "</div>" + heat_html(heat_, c) + tail)
