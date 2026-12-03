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
    # NOT "141 Room 32 Meeting Room (2nd floor)": its camera (cd_nvr1 ch16,
    # 3 Dec 10:58) shows a work room -- desks with monitors round a long
    # table, about fifteen chairs -- none of Life's four-chair rooms
}

# On the booking list but in no camera (3 Dec): said so, never guessed
UNSEEN = {
    "140-H": [("ECHO-1", 2, "first floor, a booth"),
              ("Glass Room", 6, "ground floor")],
    # Shamroze, 3 Dec: the corner room of 141-D, not the Reception Meeting
    # Room; probably in no camera
    "141-C/D": [("Tree Room", 8, "141-D ground floor, the corner room")],
}


def is_meeting(name, dept=None, private=None):
    """A meeting room (or a training room): rooms.yaml's dept "Meeting
    rooms", or a name that says so -- never a lobby or corridor, never a
    room with private hours (the 141 gym is never on this page)."""
    name = str(name or "")
    # a frame's empty cell is NaN, which is truthy: only a real value counts
    has_private = (private is not None and private == private
                   and str(private).strip() not in ("", "[]", "None"))
    if has_private or any(n in name for n in NOT):
        return False
    return str(dept or "").strip().lower() == "meeting rooms" or \
        any(n in name for n in NAMED)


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


def _esc(s):
    return (str(s).replace("&", "&amp;").replace("<", "&lt;")
            .replace(">", "&gt;").replace('"', "&quot;"))


TONE = {"rarely used": "ran", "in demand": "on", "used alone": "ran",
        "too big": "ran", "too small": "ran", "well used": "on",
        "not watched": "faint"}


def page(rows, both, free, c, days, unseen=None):
    """The meeting rooms, as HTML.

    rows: [(name, short, figures)]; both: together()'s answer or None;
    free: short names of meeting rooms with nobody in now; c: the
    dashboard's colours (text, muted, faint, line, on, ran, surface)."""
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
    if free is not None:
        top.append(("free now: <b>%s</b>" % _esc(", ".join(free))) if free
                   else "none free now")
    strip = ('<div style="font-size:.86rem;color:%s;margin-bottom:12px">%s'
             '</div>' % (c["text"], " &middot; ".join(top))) if top else ""
    cards = []
    for name, short, f in sorted(rows, key=lambda r: -(r[2] or {}).get(
            "used_pct", -1)):
        seats = seats_of(name)
        word, why = verdict(f, seats)
        if seats:
            short = "%s &middot; %d chairs" % (_esc(short), seats)
        else:
            short = _esc(short)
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
    return (head + strip + '<div style="display:flex;flex-wrap:wrap;gap:10px">'
            + "".join(cards) + "</div>" + tail)
