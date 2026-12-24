"""The front of the dashboard: both campuses, then one campus at a glance.

Chosen by Shamroze from three drawn options on 11 November ("Option A"): a
dark page, the numbers people ask for first set large, a chart of the day,
the departments as cards with when they came in and when they left, and the
rooms underneath -- the outside last, and never counted as people inside.

Nothing here touches Streamlit or the database. rooms_dashboard.py hands in
what it has already loaded and graded and gets back HTML, so the arithmetic
can be tested without either, and a room is empty or busy by the same rules
on this page as on every other.

The HTML is written to be inserted as it is, without scripts. Hover still
works: every quarter hour of a chart is its own target with a title the
browser shows, and the column under the pointer lights up in CSS. Words and
dots sit in HTML laid over the SVG rather than inside it, because the SVG
stretches to whatever width the screen has, and text inside it would be
stretched with it -- on a phone, into something nobody could read.
"""
import html as _html
from urllib.parse import urlencode

import pandas as pd

import day_story as ds
from campus_view import OUTSIDE_ZONES

LOCAL = "Asia/Karachi"
# A campus "opens" no earlier than this hour; anything before is the night.
DAY_OPENS_AT = ds.DAY_OPENS_AT

# Where people work, as opposed to where they pass through. A room in one of
# these with no department written against it is its own department: at
# 140-H the rooms already carry the department's name (Marketing, HR Room,
# AutoOS), and lumping them all under "Offices" would say nothing.
WORK_ZONES = {"Offices", "H offices", "Basement"}
SERVER_ZONES = {"Server rooms"}

SLOT = 15                       # minutes in one column of a chart
SLOTS = 24 * 60 // SLOT
BUCKETS = ("1", "2–3", "4–6", "7+")

# Two palettes, one set of meanings. The people ramp is one hue, light to
# dark on light and dark to light on dark, so "more people" is always the
# step that stands further out from the card. Both were run through the
# dataviz validator as ordinal ramps against these exact card colours, and
# pass. Red is reserved for one thing -- an empty room with a unit to check
# -- and always comes with a mark and words, never as colour alone.
# disrupt.com's touch (17 Dec night): its type, its sand and its horizon --
# brand.py, shared with the loading curtain and the chat
from brand import (BRAND_DARK, BRAND_LIGHT, FONT, FONT_IMPORT,  # noqa: E402
                   GLOW, HORIZON, SERIF)
TOKENS = {
    # 17 Dec night (Shamroze: "Tesla aur Microsoft ke level ka ... nazron
    # ko achha lage"): cooler, cleaner neutrals (slate), white cards, one
    # blue; the warm greys before it read as paper, not product
    # 20 Dec (Shamroze: "bht dark ... mobile p ajeeb lagti"): a dim slate
    "dark": {
        "page": "#1a1e25", "s1": "#232831", "s2": "#2a303a",
        "line": "rgba(255,255,255,.09)", "line2": "rgba(255,255,255,.16)",
        "t1": "#f3f5f8", "t2": "#c3cad5", "t3": "#8d97a7",
        "accent": "#4f8cff", "wash": "rgba(79,140,255,.16)",
        "out": "#6b6a64", "grid": "rgba(255,255,255,.06)",
        "axis": "rgba(255,255,255,.2)", "now": "rgba(255,255,255,.45)",
        "hover": "rgba(255,255,255,.06)",
        "tariff": "rgba(250,178,25,.07)", "tariff_key": "rgba(250,178,25,.4)",
        "crit": "#d03b3b", "crit_bg": "rgba(208,59,59,.10)",
        "crit_line": "rgba(208,59,59,.38)",
        "good": "#0ca30c", "good_ring": "rgba(12,163,12,.18)",
        "warn": "#fab219",
        "ramp": ["#313844", "#1c5cab", "#2a78d6", "#6da7ec", "#b7d3f6"],
        "unwatched": "#1e232a", "future": "#262c35", "pill_bg":
        "rgba(79,140,255,.16)", "pill_fg": "#c4d8ff", "invert": "#1a1e25",
        "shadow": "0 1px 0 rgba(255,255,255,.05) inset, "
                  "0 14px 34px -18px rgba(0,0,0,.55)",
    },
    "light": {
        "page": "#f5f6f8", "s1": "#ffffff", "s2": "#f1f3f6",
        "line": "rgba(15,23,42,.08)", "line2": "rgba(15,23,42,.14)",
        "t1": "#0f172a", "t2": "#475569", "t3": "#8a94a6",
        "accent": "#2563eb", "wash": "rgba(37,99,235,.10)",
        "out": "#b3b1a8", "grid": "rgba(11,11,11,.06)",
        "axis": "rgba(11,11,11,.22)", "now": "rgba(11,11,11,.45)",
        "hover": "rgba(11,11,11,.05)",
        "tariff": "rgba(250,178,25,.12)", "tariff_key": "rgba(250,178,25,.5)",
        "crit": "#d03b3b", "crit_bg": "rgba(208,59,59,.06)",
        "crit_line": "rgba(208,59,59,.35)",
        "good": "#0ca30c", "good_ring": "rgba(12,163,12,.15)",
        "warn": "#fab219",
        "ramp": ["#e7ebf1", "#86b6ef", "#3987e5", "#256abf", "#184f95"],
        "unwatched": "#f8f9fb", "future": "#eef1f5",
        "pill_bg": "rgba(37,99,235,.08)", "pill_fg": "#1d4ed8",
        "invert": "#ffffff",
        "shadow": "0 1px 2px rgba(15,23,42,.04), "
                  "0 12px 32px -14px rgba(15,23,42,.14)",
    },
}


# ===================================================================== figures

def department_of(name, zone, dept):
    """Whose space a room is, when several rooms are read as one.

    Outside is nobody's department and is never counted. A room with a
    department written against it in rooms.yaml belongs to that department.
    A working room without one is its own department, under its own name. A
    lobby, a cafe or a corridor without one is grouped by its zone, because
    those belong to everyone.
    """
    if zone in OUTSIDE_ZONES:
        return None
    if dept:
        return dept
    if zone in WORK_ZONES:
        return name
    return zone


def bucket(v):
    """People to a step of the ramp: -1 unwatched, 0 empty, 1..4 busier."""
    if v is None:
        return -1
    if v < 0.5:
        return 0
    if v < 1.5:
        return 1
    if v < 3.5:
        return 2
    if v < 6.5:
        return 3
    return 4


def add_up(series):
    """Minute by minute, the sum across rooms; None only where every one is."""
    out = [None] * 1440
    for values in series:
        for i, v in enumerate(values):
            if v is not None:
                out[i] = (out[i] or 0) + v
    return out


def quarters(minutes):
    """1440 minutes to 96 quarter-hour averages; None where nobody looked."""
    out = []
    for i in range(SLOTS):
        seen = [v for v in minutes[i * SLOT:(i + 1) * SLOT] if v is not None]
        out.append(sum(seen) / float(len(seen)) if seen else None)
    return out


def _minutes_since(when, now):
    if when is None or pd.isna(when):
        return None
    return max(0, int((now - pd.Timestamp(when)).total_seconds() // 60))


# 23 Dec: "First in 5:00 morning" and "last out yesterday 11:37 night, last
# room emptied" stood on the front door, and neither was so. Both campuses hold
# three to eight people all night (guards, cleaners, the night's staff), so the
# first one in was only somebody changing rooms after five; and the last room
# to empty was looked for among those already empty at midnight, so on thirteen
# nights of thirteen it said 23:25 to 23:58, whoever was still in. What can be
# said of a building that never empties is when it fills and when it thins out.
TEN = 10                    # people in at once: the day has begun
GONE_SHARE = .25            # of the day's most still in: most have gone
GONE_FROM = 16 * 60         # minutes: looked for from 16:00 on
GONE_FOR = 90               # and it stays so for this long
DARK = 20                   # minutes nobody watched: the cameras were off


def ten_in(mins):
    """(minute, seen): when the tenth person was in, from DAY_OPENS_AT on, and
    whether that was seen (False: they were in when the watching began).
    `mins`: everybody inside, a minute at a time; (None, True) = not yet. A
    guard's round is ten for five minutes: half an hour of it is asked for, or
    as much of one as there has been -- with twelve in now, "not yet" beside
    them read wrong."""
    for i in range(DAY_OPENS_AT * 60, min(len(mins), 1440)):
        if mins[i] is None or mins[i] < TEN:
            continue
        near = [v for v in mins[i:i + 30] if v is not None]
        if min(near) < TEN - 3 or sorted(near)[len(near) // 2] < TEN:
            continue
        return i, mins[i - 1] is not None
    return None, True


def most_gone(mins):
    """{"at", "midnight", "dark"} of an evening, `mins` running on to 05:00:
    from when no more than a quarter of the day's most were in for an hour and
    a half; how many were in at midnight; and, where that is not known because
    nobody watched, the minute the watching stopped."""
    day = [v for v in mins[DAY_OPENS_AT * 60:1440] if v is not None]
    out = {"at": None, "dark": None, "most": max(day) if day else 0,
           "midnight": next((v for v in mins[1440:1440 + DARK]
                             if v is not None), None)}
    if not out["most"]:
        return out
    few = GONE_SHARE * out["most"]
    for i in range(GONE_FROM, len(mins) - GONE_FOR + 1):
        if mins[i] is None or mins[i] > few:
            continue
        seen = [v for v in mins[i:i + GONE_FOR] if v is not None]
        if len(seen) >= GONE_FOR - DARK and max(seen) <= few:
            out["at"] = i
            return out
    run = 0
    for i in range(GONE_FROM, len(mins)):
        run = run + 1 if mins[i] is None else 0
        if run == DARK:
            out["dark"] = i - DARK + 1
            break
    return out


def campus_summary(name, rooms, history, beats, now, stake=0.0,
                   stake_note="", live=True):
    """Everything the two front pages say about one campus.

    rooms: one row per room of the campus, as the dashboard has them after
        grading -- room, zone, dept, has_unit, alerts, status, people,
        empty_since, occupied_since, level, headline, sub.
    history: room_events rows (timestamp, room, status, people) reaching
        back to at least yesterday's midnight.
    beats: heartbeat timestamps over the same stretch; None to treat every
        minute as watched.
    stake: rupees at stake today, worked out by the dashboard the way it
        always has been, so this page and the others cannot disagree.
    """
    local = now.tz_convert(LOCAL)
    today = local.normalize()
    yday = today - pd.Timedelta(days=1)
    if len(history):
        by_room = {n: g for n, g in history.groupby("room")}
        none = history.iloc[0:0]
    else:
        by_room = {}
        none = pd.DataFrame(columns=["timestamp", "room", "status", "people"])

    entries = []
    for _, r in rooms.iterrows():
        zone = r.get("zone") or "Other"
        if zone == "Unused":
            continue
        status = r.get("status")
        status = status if isinstance(status, str) else "unknown"
        people = r.get("people")
        people = (int(people) if status == "occupied" and pd.notna(people)
                  else 0)
        since = (r.get("occupied_since") if status == "occupied"
                 else r.get("empty_since"))
        day = ds.spells(by_room.get(r["room"], none), today, now, beats)
        entries.append({
            "name": r["room"], "zone": zone,
            "dept": department_of(r["room"], zone, r.get("dept") or ""),
            "outside": zone in OUTSIDE_ZONES, "work": zone in WORK_ZONES,
            "server": zone in SERVER_ZONES,
            "status": status, "people": people,
            "since": _minutes_since(since, now),
            "level": r.get("level") or "Green",
            "headline": r.get("headline") or "",
            "sub": r.get("sub") or "",
            "ac": r.get("ac"), "has_unit": bool(r.get("has_unit")),
            "on": r.get("ac_state") == "on",
            "day": day, "minutes": ds.by_minute(day, today),
            # Not watched on purpose (the 141 gym's ladies' hours): unknown
            # is the right answer there, not a camera that failed.
            "private": bool(r.get("private_now")),
        })

    inside = [e for e in entries if not e["outside"]]
    outside = [e for e in entries if e["outside"]]
    total = add_up(e["minutes"] for e in inside)
    # The day's busiest from DAY_OPENS_AT on: at half past nine "busiest today"
    # was 14 people at 12:04 in the night, who were still there from yesterday.
    opens = DAY_OPENS_AT * 60
    opens = opens if local.hour >= DAY_OPENS_AT else 0
    peak, peak_at = 0, None
    for i, v in enumerate(total):
        if i >= opens and v is not None and v > peak:
            peak, peak_at = v, today + pd.Timedelta(minutes=i)

    groups = {}
    for e in inside:
        groups.setdefault(e["dept"], []).append(e)
    depts = []
    for dept, members in groups.items():
        day = ds.combine([m["day"] for m in members])
        story = ds.story(day, today)
        busy = sum(1 for m in members if m["status"] == "occupied")
        starts, night = story["starts"], story.get("night")
        # The front page's rule for the department's own day too: a stay
        # that starts before DAY_OPENS_AT is the night, not the day starting
        # (19 Nov: Disrupt Labs "In 1:06 night" -- one person seen for ten
        # minutes at a time, every twenty, until half past four: the rounds,
        # merged into one stay). Its day is its first stay from then on; the
        # night visits are still said, apart.
        if starts is not None and not story["carried"] and \
                pd.Timestamp(starts).tz_convert(LOCAL).hour < DAY_OPENS_AT:
            night = starts
            found = ds.visits(day)
            brief, _ = ds.kinds(found)
            later = [v for v in found if v not in brief and
                     pd.Timestamp(v[0]).tz_convert(LOCAL).hour >= DAY_OPENS_AT]
            starts = later[0][0] if later else None
        depts.append({
            "name": dept, "rooms": len(members), "busy": busy,
            "people": sum(m["people"] for m in members),
            "starts": starts, "first_in": story["first_in"],
            "night": night,
            "carried": story["carried"],
            # In already when the cameras came on: not an arrival (18 Nov).
            "unseen": bool(story.get("unseen")) and starts == story["first_in"],
            "last_out": None if busy else story["last_out"],
            "still_in": bool(busy),
            "peak": story["peak"], "peak_at": story["peak_at"],
            "slots": quarters(ds.by_minute(day, today)),
            "work": any(m["work"] for m in members),
            "server": all(m["server"] for m in members),
            "walk": sum(1 for m in members if m["level"] in ("Red", "Amber")),
            "silent": sum(1 for m in members if m["status"] == "unknown"
                          and not m.get("private")),
            "members": [m["name"] for m in members],
        })
    depts.sort(key=lambda d: (not d["work"], d["server"], -d["people"],
                              d["starts"] is None,
                              d["starts"] or today, d["name"]))

    # Who opened the campus: the first department to start its day, not the
    # first camera to see anybody -- the cleaner at seven and the guard at
    # the gate are not the day starting. Somebody in since last night is not
    # an arrival either.
    # Nor is somebody at a desk at 2:43 in the morning: 140-H's front page
    # said Disrupt Labs opened the campus then, on 11 Nov. Whether that is a
    # night shift or a coat the detector took for one, it is not the day
    # starting; the night audit's pictures say which.
    opened = [d for d in depts if d["work"] and d["starts"] is not None
              and not d["carried"] and not d["unseen"]
              and pd.Timestamp(d["starts"]).tz_convert(LOCAL).hour
              >= DAY_OPENS_AT]
    first = min(opened, key=lambda d: d["starts"]) if opened else None

    # How yesterday ended, on to 05:00 today, and when each day got going.
    until = min(now, today + pd.Timedelta(hours=DAY_OPENS_AT))
    span = 1440 + max(0, int((until - today).total_seconds() // 60))
    before = [None] * span
    for e in inside:
        day = ds.spells(by_room.get(e["name"], none), yday, until, beats)
        for i, v in enumerate(ds.by_minute(day, yday, span)):
            if v is not None:
                before[i] = (before[i] or 0) + v
    gone = most_gone(before)
    begun, begun_seen = ten_in(total)

    def moment(day, minute):
        return None if minute is None else day + pd.Timedelta(minutes=minute)

    rank = {"Red": 0, "Amber": 1}
    walk = sorted((e for e in inside if e["level"] in rank),
                  key=lambda e: (rank[e["level"]], -(e["since"] or 0)))
    silent = [e for e in inside if e["status"] == "unknown"
              and not e.get("private")]
    return {
        "name": name, "live": live,
        "inside_now": sum(e["people"] for e in inside),
        "outside_now": sum(e["people"] for e in outside),
        "rooms_busy": sum(1 for e in inside if e["status"] == "occupied"),
        "rooms_total": len(inside),
        "curve_in": quarters(total),
        "curve_out": quarters(add_up(e["minutes"] for e in outside)),
        "peak": int(round(peak)), "peak_at": peak_at,
        "first_in": first["starts"] if first else None,
        "first_who": first["name"] if first else None,
        "ten_in": moment(today, begun), "ten_seen": begun_seen,
        "ten_yday": moment(yday, ten_in(before)[0]),
        "gone_yday": moment(yday, gone["at"]),
        "at_midnight": gone["midnight"],
        "watch_ended": moment(yday, gone["dark"]),
        "stake": stake, "stake_note": stake_note,
        "walk": walk, "silent": silent,
        "depts": depts,
        "rooms": entries,
        "now": now, "today": today,
    }


# ===================================================================== drawing

def esc(text):
    return _html.escape(str(text), quote=True)


def clock(ts):
    """9:06 morning -- the way the rest of the dashboard says a time."""
    return "—" if ts is None or pd.isna(ts) else ds.clock(ts)


def ten_text(s):
    """(value, note) for "First 10 in"."""
    note = ("yesterday %s" % clock(s["ten_yday"])
            if s.get("ten_yday") is not None else "ten people in at once")
    if s.get("ten_in") is None:
        return "not yet", note
    if not s.get("ten_seen", True):
        return "not known", "in already at %s, when the cameras came on" \
            % clock(s["ten_in"])
    return clock(s["ten_in"]), note


def gone_text(s):
    """(value, note) for "Most gone yesterday": when three quarters of the
    day's people had left, and who was still in at midnight; or -- where the
    cameras went dark before that -- not known."""
    left = s.get("at_midnight")
    note = ("nobody in at midnight" if left == 0 else
            "%d still in at midnight" % left if left else
            "three in four had left")
    if s.get("gone_yday") is not None:
        return clock(s["gone_yday"]), note
    if s.get("watch_ended") is not None:
        return "not known", "cameras off from %s" % clock(s["watch_ended"])
    # a weekend's few, or the night not over yet
    return ("—" if left is None else "few all day and night"), note


def ago(minutes):
    if minutes is None:
        return "—"
    if minutes < 60:
        return "%dm" % minutes
    h, m = divmod(minutes, 60)
    if h >= 48:
        return "%dd" % (h // 24)
    return "%dh" % h if h >= 10 or not m else "%dh %02dm" % (h, m)


def rupees(n):
    return "Rs %s" % format(int(round(n or 0)), ",")


def ac_size(units, sizes=None, total=None):
    """How much cooling a room has, said in full.

    12 Nov, Shamroze on the floor cards: "5 AC · 5 t -- why 5T? Write the
    total: how many tons of AC are in this room." So it is spelled out:
    "5 AC · 1 ton each · 5 ton total", "4 AC · 1.5 + 1.5 + 1 + 1 = 5 ton
    total", "1 AC · 2 ton". `sizes` is each unit's tons as rooms.yaml has
    them, written "1.5+1.5+1+1".
    """
    units = int(units or 0)
    if units <= 0:
        return "no AC"
    head = "%d AC" % units
    each = []
    for part in str(sizes or "").split("+"):
        try:
            each.append(float(part))
        except ValueError:
            pass
    if len(each) == units:
        whole = sum(each)
        if units == 1:
            return "%s · %g ton" % (head, whole)
        if len(set(each)) == 1:
            return "%s · %g ton each · %g ton total" % (head, each[0], whole)
        return "%s · %s = %g ton total" % (
            head, " + ".join("%g" % t for t in sorted(each, reverse=True)),
            whole)
    try:
        whole = float(total) if total is not None else None
    except (TypeError, ValueError):
        whole = None
    if whole and whole == whole:            # not NaN
        return "%s · %g ton total" % (head, whole)
    return head


def short(name):
    """Room names without the campus they are already inside."""
    for prefix in ("141 ", "140-H "):
        if name.startswith(prefix):
            return name[len(prefix):]
    return name


def link(base, **extra):
    """A link to this page with different settings; nothing else changes.

    Every anchor that uses one also says target="_self". Streamlit opens any
    link in its markdown in a new tab unless the anchor names a target
    itself, so entering a campus opened a second copy of the dashboard
    beside the first, and every room chip did the same.
    """
    params = {k: v for k, v in dict(base, **extra).items() if v}
    return "?" + urlencode(params) if params else "?"


def now_slot(summary):
    local = summary["now"].tz_convert(LOCAL)
    return min(SLOTS - 1, (local.hour * 60 + local.minute) // SLOT)


def slot_clock(i):
    h, m = divmod(i * SLOT, 60)
    return "%d:%02d %s" % (h % 12 or 12, m, ds.part_of(h))


HOUR_TICKS = [(0, "12 night", ""), (3, "3", " minor"), (6, "6 morning", ""),
              (9, "9", " minor"), (12, "noon", ""), (15, "3", " minor"),
              (18, "6 evening", ""), (21, "9", " minor"), (24, "12 night", "")]


def _nice(top):
    step = 5 if top <= 20 else 10 if top <= 50 else 25 if top <= 120 else 50
    return step, max(step, -(-int(top) // step) * step)


def area_chart(summary, t, height=240, compact=False, tariff=(74, 90),
               outside=True):
    """People through the day: the office as a filled line, outside thin."""
    inside = summary["curve_in"]
    out = summary["curve_out"] if outside else None
    now = now_slot(summary)
    seen = [v for v in inside[:now + 1] if v is not None]
    seen_out = [v for v in (out or [])[:now + 1] if v is not None]
    step, top = _nice(max([4.0] + seen + seen_out))

    def y(v):
        return 100.0 * (1 - v / float(top))

    svg = ['<svg viewBox="0 0 96 100" preserveAspectRatio="none" '
           'aria-hidden="true">']
    if tariff and not compact:
        svg.append('<rect x="%s" y="0" width="%s" height="100" fill="%s"/>'
                   % (tariff[0], tariff[1] - tariff[0], t["tariff"]))
    if not compact:
        for v in range(0, top + 1, step):
            svg.append('<line x1="0" x2="96" y1="%.2f" y2="%.2f" stroke="%s" '
                       'stroke-width="1" vector-effect="non-scaling-stroke"/>'
                       % (y(v), y(v), t["axis"] if v == 0 else t["grid"]))
    runs, run = [], []
    for i, v in enumerate(inside[:now + 1]):
        if v is None:
            if run:
                runs.append(run)
            run = []
        else:
            run.append((i, v))
    if run:
        runs.append(run)
    for run in runs:
        pts = " ".join("%.2f,%.2f" % (i + .5, y(v)) for i, v in run)
        svg.append('<polygon points="%.2f,100 %s %.2f,100" fill="%s"/>'
                   % (run[0][0] + .5, pts, run[-1][0] + .5, t["wash"]))
        svg.append('<polyline points="%s" fill="none" stroke="%s" '
                   'stroke-width="2" stroke-linejoin="round" '
                   'stroke-linecap="round" '
                   'vector-effect="non-scaling-stroke"/>' % (pts, t["accent"]))
    if out:
        pts = " ".join("%.2f,%.2f" % (i + .5, y(v))
                       for i, v in enumerate(out[:now + 1]) if v is not None)
        if pts:
            svg.append('<polyline points="%s" fill="none" stroke="%s" '
                       'stroke-width="1.5" stroke-linejoin="round" '
                       'vector-effect="non-scaling-stroke"/>' % (pts, t["out"]))
    svg.append('<line x1="%.2f" x2="%.2f" y1="0" y2="100" stroke="%s" '
               'stroke-width="1" vector-effect="non-scaling-stroke"/>'
               % (now + .5, now + .5, t["now"]))
    if not compact:
        # One target per quarter hour, each with its own reading. The
        # browser shows the title on hover; CSS lights the column.
        for i in range(now + 1):
            v = inside[i]
            o = out[i] if out else None
            if v is None:
                tip = "%s · nobody watching" % slot_clock(i)
            else:
                tip = "%s · %d in the office" % (slot_clock(i), round(v))
                if o is not None:
                    tip += ", %d outside" % round(o)
            svg.append('<rect class="hit" x="%d" y="0" width="1" '
                       'height="100"><title>%s</title></rect>' % (i, esc(tip)))
    svg.append("</svg>")

    last = next((v for v in reversed(inside[:now + 1]) if v is not None), 0)
    marks = ['<span class="dot" style="left:%.3f%%;top:%.3f%%"></span>'
             % (100 * (now + .5) / 96, y(last))]
    if not compact:
        if seen:
            opens = DAY_OPENS_AT * 60 // SLOT       # as summary["peak"]
            pi = max(range(opens if now >= opens else 0, now + 1),
                     key=lambda i: -1 if inside[i] is None else inside[i])
            if inside[pi]:
                marks.append('<span class="dot" style="left:%.3f%%;'
                             'top:%.3f%%"></span>'
                             % (100 * (pi + .5) / 96, y(inside[pi])))
                marks.append('<span class="plab" style="left:%.3f%%;'
                             'top:%.3f%%">busiest %d</span>'
                             % (100 * (pi + .5) / 96, y(inside[pi]),
                                summary["peak"]))
        for v in range(0, top + 1, step):
            marks.append('<span class="yt" style="top:%.3f%%">%d</span>'
                         % (y(v), v))
        for h, label, minor in HOUR_TICKS:
            marks.append('<span class="xt%s" style="left:%.3f%%">%s</span>'
                         % (minor, 100 * h / 24.0, label))
        if tariff:
            marks.append('<span class="tlab" style="left:%.3f%%">peak tariff'
                         '</span>' % (100 * (tariff[0] + tariff[1]) / 2 / 96))
    cls = "ec-chart compact" if compact else "ec-chart"
    return ('<div class="%s" style="height:%dpx"><div class="plot">%s%s</div>'
            '</div>' % (cls, height, "".join(svg), "".join(marks)))


def strip(slots, t, now, height=12):
    """A department's day as one row of quarter hours, darker = more people."""
    rects = []
    i = 0
    while i < SLOTS:
        if i > now:
            rects.append('<rect x="%d" y="0" width="%d" height="1" fill="%s"/>'
                         % (i, SLOTS - i, t["future"]))
            break
        b = bucket(slots[i])
        j = i
        while j + 1 <= now and j + 1 < SLOTS and bucket(slots[j + 1]) == b:
            j += 1
        if b < 0:
            fill, words = t["unwatched"], "nobody watching"
        elif b == 0:
            fill, words = t["ramp"][0], "empty"
        else:
            fill = t["ramp"][b]
            peak = max(v for v in slots[i:j + 1] if v is not None)
            words = "up to %d %s" % (round(peak),
                                     "person" if round(peak) == 1 else "people")
        tip = "%s–%s · %s" % (slot_clock(i), slot_clock(j + 1), words)
        rects.append('<rect x="%d" y="0" width="%d" height="1" fill="%s">'
                     '<title>%s</title></rect>' % (i, j + 1 - i, fill, esc(tip)))
        i = j + 1
    return ('<div class="ec-strip" style="height:%dpx"><svg viewBox="0 0 96 1" '
            'preserveAspectRatio="none">%s</svg></div>'
            % (height, "".join(rects)))


def meter(part, whole):
    share = 0 if not whole else 100.0 * part / whole
    return ('<div class="ec-meter" role="img" aria-label="%d of %d"><i '
            'style="width:%.1f%%"></i></div>' % (part, whole, share))


WARN = ('<svg class="ic" viewBox="0 0 16 16" aria-hidden="true"><path '
        'd="M8 1.5 15 14H1z" fill="#d03b3b"/><rect x="7.2" y="5.6" '
        'width="1.6" height="4.6" rx=".8" fill="#fff"/><circle cx="8" '
        'cy="12" r=".95" fill="#fff"/></svg>')
TICK = ('<svg class="ic" viewBox="0 0 16 16" aria-hidden="true"><circle '
        'cx="8" cy="8" r="7" fill="#0ca30c"/><path d="M4.6 8.2 7 10.5l4.4-4.8"'
        ' fill="none" stroke="#fff" stroke-width="1.8" stroke-linecap="round"'
        ' stroke-linejoin="round"/></svg>')


def css(theme):
    """The page's look. Scoped under .ec so it touches nothing else."""
    t = dict(TOKENS[theme])
    return ("""<style>%(font_import)s
.ec{--brand:%(brand)s;--hero:%(hero)s;--serif:%(serif)s;--horizon:%(horizon)s;
--glow:%(glow)s;--page:%(page)s;--s1:%(s1)s;--s2:%(s2)s;--line:%(line)s;--line2:%(line2)s;
--t1:%(t1)s;--t2:%(t2)s;--t3:%(t3)s;--accent:%(accent)s;--crit:%(crit)s;
--crit-bg:%(crit_bg)s;--crit-line:%(crit_line)s;--good:%(good)s;
--good-ring:%(good_ring)s;--hover:%(hover)s;--pill-bg:%(pill_bg)s;
--pill-fg:%(pill_fg)s;--meter:%(m0)s;--shadow:%(shadow)s;--invert:%(invert)s;
color:var(--t1);font-family:%(font)s;font-size:14px;line-height:1.45;
-webkit-font-smoothing:antialiased;-moz-osx-font-smoothing:grayscale;
text-rendering:optimizeLegibility;font-feature-settings:"cv11","ss01"}
.ec *{box-sizing:border-box}
.ec .n,.ec .v,.ec .pp,.ec b{font-variant-numeric:tabular-nums}
.ec a{color:inherit;text-decoration:none}
.ec .t2{color:var(--t2)}.ec .t3{color:var(--t3)}.ec .sp{flex:1}
.ec-top{display:flex;align-items:center;gap:14px;flex-wrap:wrap;padding:6px 0 10px}
.ec-brand{display:flex;align-items:center;gap:12px}
.ec-brand .mark{height:22px;display:flex;align-items:center}
.ec-brand .mark svg{height:22px;width:auto;display:block}
.ec-brand .prod{font-size:11px;letter-spacing:.2em;color:var(--t3);
border-left:1px solid var(--line2);padding-left:12px}
.ec-live{display:inline-flex;align-items:center;gap:7px;font-size:12px;
color:var(--t2);border:1px solid var(--line2);padding:4px 11px;
border-radius:999px;white-space:nowrap}
.ec-live .d{width:7px;height:7px;border-radius:50%%;background:var(--good);
box-shadow:0 0 0 3px var(--good-ring)}
.ec-live.off .d{background:var(--crit);box-shadow:0 0 0 3px var(--crit-bg)}
.ec-when{font-size:13px;color:var(--t3);white-space:nowrap}
.ec-theme{font-size:12px;color:var(--t2);border:1px solid var(--line2);
padding:4px 10px;border-radius:999px}
.ec-theme:hover{color:var(--t1);border-color:var(--t3)}
.ec details>summary{list-style:none;cursor:pointer}
.ec details>summary::-webkit-details-marker{display:none}
.ec-arr[open]>summary .chev{transform:rotate(180deg)}
.ec-arr>summary:hover{background:var(--hover)}
.ec-top{position:relative}
.ec-top::after{content:"";position:absolute;left:0;right:0;bottom:0;height:1px;
background:var(--horizon);opacity:.75}
.ec-greet{margin:26px 0 6px;color:var(--brand);font-size:11.5px;font-weight:600;
letter-spacing:.16em;text-transform:uppercase}
.ec-hero{display:flex;align-items:baseline;gap:16px;flex-wrap:wrap;
position:relative;isolation:isolate}
.ec-hero::before{content:"";position:absolute;z-index:-1;left:-60px;top:-50px;
width:min(560px,90vw);height:200px;background:var(--glow);pointer-events:none}
.ec-hero .n{font-size:clamp(60px,9.5vw,92px);font-weight:300;letter-spacing:-.05em;
line-height:.95;color:var(--hero)}
.ec-hero .l{font-family:var(--serif);font-size:clamp(20px,2.6vw,28px);
color:var(--t1);font-weight:380;letter-spacing:-.02em;line-height:1.2}
.ec-tag{margin-top:14px;font-family:var(--serif);font-style:italic;
font-size:15.5px;color:var(--t2);letter-spacing:-.005em}
.ec-tag b{font-style:normal;font-weight:500;color:var(--brand)}
.ec-sub{color:var(--t3);margin-top:10px;font-size:14px}
.ec-sub b{color:var(--t1);font-weight:600}
.ec-card{background:var(--s1);border:1px solid var(--line);border-radius:20px;
padding:22px 24px;box-shadow:var(--shadow)}
.ec-camps{display:grid;grid-template-columns:repeat(auto-fit,minmax(340px,1fr));
gap:22px;margin-top:30px}
.ec-camp{display:block;transition:transform .2s cubic-bezier(.2,.8,.2,1),
box-shadow .2s ease,border-color .2s ease}
.ec-camp:hover{transform:translateY(-3px);border-color:var(--line2);
box-shadow:0 2px 4px rgba(15,23,42,.05),0 22px 44px -18px rgba(15,23,42,.24)}
.ec-camp .head{display:flex;align-items:center;gap:12px;flex-wrap:wrap}
.ec-camp .name{font-family:var(--serif);font-size:32px;font-weight:450;
letter-spacing:-.025em}
.ec-enter{margin-left:auto;font-size:13px;font-weight:600;color:var(--t1);
background:var(--s2);border:1px solid var(--line2);padding:7px 14px;
border-radius:999px;white-space:nowrap}
.ec-camp:hover .ec-enter{background:var(--t1);border-color:var(--t1);
color:var(--page)}
.ec-big{display:flex;align-items:baseline;gap:10px;margin-top:16px;flex-wrap:wrap}
.ec-big .n{font-size:56px;font-weight:300;letter-spacing:-.045em;line-height:1}
.ec-big .l{font-size:16px;color:var(--t2)}
.ec-big .o{margin-left:auto;font-size:13px;color:var(--t3)}
.ec-stats{display:grid;grid-template-columns:repeat(4,1fr);gap:12px;
margin-top:12px;border-top:1px solid var(--line);padding-top:14px}
.ec-stat .k{font-size:11.5px;color:var(--t3)}
.ec-stat .v{font-size:17px;font-weight:650;margin-top:3px;white-space:nowrap}
.ec-stat .v small{font-size:13px;font-weight:500;color:var(--t3)}
.ec-stat .s{font-size:11.5px;color:var(--t3);margin-top:1px;overflow:hidden;
text-overflow:ellipsis;white-space:nowrap}
.ec-meter{height:6px;border-radius:99px;background:var(--meter);margin-top:8px;
overflow:hidden}
.ec-meter i{display:block;height:100%%;background:var(--accent);border-radius:99px}
.ec-foot{display:flex;gap:14px;align-items:center;margin-top:16px;font-size:13px;
color:var(--t2);flex-wrap:wrap}
.ec-flag{display:inline-flex;align-items:center;gap:7px;color:var(--t1)}
.ec .ic{width:15px;height:15px;flex:none;display:inline-block}
.ec-note{margin-top:22px;color:var(--t3);font-size:12.5px}
.ec-chart{position:relative;margin:6px 0 2px}
.ec-chart .plot{position:absolute;left:34px;right:6px;top:22px;bottom:24px}
.ec-chart.compact .plot{left:0;right:0;top:6px;bottom:2px}
.ec-chart svg{position:absolute;inset:0;width:100%%;height:100%%;overflow:visible}
.ec-chart .hit{fill:transparent}
.ec-chart .hit:hover{fill:var(--hover)}
.ec-chart .dot{position:absolute;width:10px;height:10px;margin:-5px 0 0 -5px;
border-radius:50%%;background:var(--accent);box-shadow:0 0 0 2px var(--s1);
pointer-events:none}
.ec-chart .plab{position:absolute;transform:translate(-50%%,-150%%);font-size:12px;
font-weight:650;white-space:nowrap;pointer-events:none}
.ec-chart .yt{position:absolute;left:-34px;width:26px;text-align:right;
transform:translateY(-50%%);font-size:10.5px;color:var(--t3);
font-variant-numeric:tabular-nums}
.ec-chart .xt{position:absolute;top:100%%;margin-top:6px;transform:translateX(-50%%);
font-size:10.5px;color:var(--t3);white-space:nowrap}
.ec-chart .tlab{position:absolute;top:-18px;transform:translateX(-50%%);
font-size:10.5px;color:var(--t3);white-space:nowrap}
.ec-legend{display:flex;gap:14px;flex-wrap:wrap;font-size:12px;color:var(--t2)}
.ec-legend i{display:inline-block;width:14px;height:2px;vertical-align:middle;
margin-right:6px;border-radius:2px}
.ec-legend i.box{height:9px;width:12px;border-radius:2px}
.ec-h{display:flex;align-items:baseline;gap:10px;flex-wrap:wrap;margin:30px 0 12px}
.ec-h .t{font-size:17px;font-weight:700}
.ec-h .c{font-size:13px;color:var(--t3)}
.ec-h .ec-legend{margin-left:auto}
.ec-r1{display:grid;grid-template-columns:5fr 7fr;gap:16px;margin-top:8px}
.ec-kpis{display:grid;grid-template-columns:1fr 1fr;gap:16px}
.ec-kpi .k{font-size:12px;color:var(--t3)}
.ec-kpi .v{font-size:26px;font-weight:700;margin-top:6px;letter-spacing:-.01em}
.ec-kpi .s{font-size:12.5px;color:var(--t3);margin-top:3px}
.ec-campwrap{display:flex;flex-direction:column;gap:8px;min-width:0}
.ec-walklink{align-self:flex-start;font-size:13.5px;font-weight:650;
color:var(--crit)!important;padding:7px 14px;border-radius:99px;
border:1.5px solid var(--crit-line);background:var(--crit-bg)}
.ec-walklink.calm{color:var(--t2)!important;font-weight:600;
border:1px solid var(--line);background:var(--s1)}
.ec-h .t::before{content:"";display:inline-block;width:3px;height:15px;
border-radius:2px;background:var(--accent);margin-right:10px;vertical-align:-2px}
.ec-h .t{font-family:var(--serif);font-size:19px;font-weight:450;
letter-spacing:-.015em}
.ec-h .t::before{background:var(--brand)}
.en-tiles>.ec-kpi,.ec-kpis>.ec-kpi{position:relative;overflow:hidden}
.en-tiles>.ec-kpi::before,.ec-kpis>.ec-kpi::before{content:"";position:absolute;
left:0;top:0;right:0;height:2px;background:linear-gradient(90deg,#2563eb,#60a5fa)}
.en-tiles>.ec-kpi:nth-child(4n+2)::before,.ec-kpis>.ec-kpi:nth-child(4n+2)::before{
background:linear-gradient(90deg,#059669,#34d399)}
.en-tiles>.ec-kpi:nth-child(4n+3)::before,.ec-kpis>.ec-kpi:nth-child(4n+3)::before{
background:linear-gradient(90deg,#d97706,#fbbf24)}
.en-tiles>.ec-kpi:nth-child(4n+4)::before,.ec-kpis>.ec-kpi:nth-child(4n+4)::before{
background:linear-gradient(90deg,#7c3aed,#a78bfa)}
.ec-kpi .v{font-weight:600;letter-spacing:-.02em}
a.ec-card,a.ec-walkcard,a.ec-walk{transition:transform .2s cubic-bezier(.2,.8,.2,1),
box-shadow .2s ease}
a.ec-card:hover,a.ec-walkcard:hover,a.ec-walk:hover{transform:translateY(-2px);
box-shadow:0 2px 4px rgba(15,23,42,.05),0 18px 36px -16px rgba(15,23,42,.22)}
.ec-herocard .k{font-size:13px;color:var(--t2)}
.ec-herocard .n{font-size:clamp(60px,8vw,88px);font-weight:300;
letter-spacing:-.05em;line-height:1;margin-top:10px}
.ec-herocard .s{color:var(--t3);margin-top:10px}
.ec-walks{display:grid;grid-template-columns:repeat(auto-fill,minmax(250px,1fr));gap:12px}
.ec-walk{display:block;background:var(--crit-bg);border:1px solid var(--crit-line);
border-radius:14px;padding:13px 15px}
.ec-walk .nm{font-weight:650;font-size:15px}
.ec-walk .z{font-size:12px;color:var(--t3);margin-top:1px}
.ec-walk .w{display:flex;align-items:center;gap:7px;margin-top:8px;font-size:13px}
.ec-calm{display:flex;align-items:center;gap:9px;color:var(--t2);font-size:14px}
.ec-depts{display:grid;grid-template-columns:repeat(auto-fill,minmax(300px,1fr));gap:14px}
.ec-dept{padding:16px 18px}
.ec-dept .hd{display:flex;align-items:baseline;gap:8px}
.ec-dept .nm{font-weight:700;font-size:16px;overflow:hidden;text-overflow:ellipsis;
white-space:nowrap}
.ec-dept .rm{font-size:12px;color:var(--t3);white-space:nowrap}
.ec-dept .pp{margin-left:auto;font-size:26px;font-weight:700;line-height:1}
.ec-dept .pp small{font-size:12px;color:var(--t3);font-weight:500;margin-left:4px}
.ec-dept .io{display:flex;gap:7px;align-items:center;flex-wrap:wrap;
margin:10px 0 10px;font-size:13px;color:var(--t2)}
.ec-dept .io b{color:var(--t1);font-weight:650}
.ec-dept .io .ar{color:var(--t3)}
.ec-pill{font-size:11.5px;padding:2px 8px;border-radius:99px;background:var(--pill-bg);
color:var(--pill-fg);white-space:nowrap}
.ec-dept .ax{display:flex;justify-content:space-between;font-size:10.5px;
color:var(--t3);margin-top:5px}
.ec-dept .ft{display:flex;gap:10px;font-size:12px;color:var(--t3);margin-top:8px;
flex-wrap:wrap}
.ec-dept .ft .ec-flag{color:var(--t2)}
.ec-dept.quiet{opacity:.6}
.ec-strip{border-radius:4px;overflow:hidden}
.ec-strip svg{display:block;width:100%%;height:100%%}
.ec-groups{display:grid;grid-template-columns:repeat(auto-fit,minmax(300px,1fr));gap:14px}
.ec-gh{display:flex;align-items:baseline;gap:8px}
.ec-gh b{font-size:14px}.ec-gh span{font-size:12px;color:var(--t3)}
.ec-chips{display:flex;flex-wrap:wrap;gap:7px;margin-top:11px}
.ec-chip{display:inline-flex;align-items:center;gap:7px;background:var(--s2);
border:1px solid var(--line);border-radius:10px;padding:6px 10px;font-size:12.5px;
color:var(--t1)}
.ec-chip:hover{border-color:var(--line2)}
.ec-chip .b{width:8px;height:8px;border-radius:50%%;flex:none}
.ec-chip .p{font-weight:650}.ec-chip .m{color:var(--t3)}
.ec-out{margin-top:14px}
.ec-out summary{cursor:pointer;list-style:none;display:flex;align-items:center;
gap:12px;color:var(--t2);flex-wrap:wrap}
.ec-out summary::-webkit-details-marker{display:none}
.ec-out summary b{color:var(--t1)}
.ec-out summary .tg{margin-left:auto;font-size:12.5px;color:var(--t1);
border:1px solid var(--line2);border-radius:99px;padding:4px 12px}
.ec-out[open] summary .tg:after{content:" \\2191"}
.ec-switch{display:flex;gap:6px;flex-wrap:wrap}
.ec-switch a{font-size:13px;padding:5px 12px;border-radius:999px;
border:1px solid var(--line2);color:var(--t2)}
.ec-switch a.on{background:var(--t1);color:var(--invert);border-color:var(--t1);
font-weight:650}
.ec-back{color:var(--t2);font-size:13px}
.ec-back:hover{color:var(--t1)}
.ec-title{display:flex;align-items:center;gap:14px;flex-wrap:wrap;margin:2px 0 4px}
.ec-title .name{font-size:30px;font-weight:750;letter-spacing:-.02em}
.ec-scale{display:flex;gap:10px;align-items:center;font-size:11.5px;color:var(--t3)}
.ec-scale i{display:inline-block;width:12px;height:8px;border-radius:2px;
margin-right:4px;vertical-align:middle}
@media (max-width:760px){
 .ec-r1{grid-template-columns:1fr}
 .ec-stats{grid-template-columns:1fr 1fr}
 .ec-camp .name{font-size:26px}
 .ec-big .o{margin-left:0;width:100%%}
 .ec-kpi .v{font-size:21px}
 .ec-kpis{gap:12px}
 .ec-h .ec-legend{margin-left:0}
 .ec-chart .xt.minor{display:none}
}
</style>""" % dict(t, invert=t["invert"], m0=t["ramp"][0],
                        font=FONT, serif=SERIF, font_import=FONT_IMPORT,
                        horizon=HORIZON,
                        brand=BRAND_DARK if theme == "dark" else BRAND_LIGHT,
                        hero=BRAND_DARK if theme == "dark" else t["t1"],
                        glow=GLOW[theme])).replace("\n", "")


# ===================================================================== pages

def topbar(mark, live_text, healthy, when, base, theme, extra=""):
    other = "light" if theme == "dark" else "dark"
    # The toggle always names its theme: the default moved (light from 17
    # Nov, dark again from 17 Dec night), and a link that dropped the
    # default's name kept the reader on the theme they were leaving (found
    # 19 Nov, and again 17 Dec).
    return ('<div class="ec-top"><div class="ec-brand"><span class="mark">%s'
            '</span><span class="prod">WORKPLACE</span></div>%s'
            '<span class="sp"></span><span class="ec-live%s"><span class="d">'
            '</span>%s</span><span class="ec-when">%s</span>'
            '<a target="_self" class="ec-theme" href="%s" title="%s" '
            'aria-label="%s">%s</a></div>'
            % (mark, extra, "" if healthy else " off", esc(live_text),
               esc(when), link(base, theme=other),
               "Light" if other == "light" else "Dark",
               "Switch to light" if other == "light" else "Switch to dark",
               # 20 Dec: a sun / moon, so the header stays one row on a phone
               "&#9728;&#xFE0E;" if other == "light" else "&#9790;"))


def greeting(now):
    h = now.tz_convert(LOCAL).hour
    # Midnight to five is night: it said "Good afternoon" at 1:50 (19 Nov).
    return ("Good morning" if 5 <= h < 12 else "Good afternoon" if 12 <= h < 17
            else "Good evening" if 17 <= h < 21 else "Good night")


def faces_block(p, most=6):
    """Who came today, by the cameras' faces (17 Dec, Shamroze: on the
    campus card, "kitne aaye hue hain ... supporting staff itna ...
    employees itne ... technology kitne", small and good-looking): three
    small figures and the teams as chips. Counts only -- a team under three
    is folded (productivity_view.small_teams_folded)."""
    def fig(n, of, label):
        tail = '<small style="color:var(--t3);font-weight:500"> / %d</small>' \
            % of if of else ""
        return ('<div style="flex:1 1 0;min-width:0;padding:7px 9px;'
                'border-radius:10px;background:var(--s2);border:1px solid '
                'var(--line)"><div style="font-size:17px;font-weight:700;'
                'color:var(--t1);line-height:1.1">%d%s</div><div style="'
                'font-size:11px;color:var(--t3);white-space:nowrap;overflow:'
                'hidden;text-overflow:ellipsis">%s</div></div>'
                % (n, tail, label))
    chip = ('<span style="display:inline-block;padding:2px 9px;margin:0 5px '
            '5px 0;border-radius:999px;font-size:12px;background:var(--pill-bg)'
            ';color:var(--pill-fg)">%s <b>%d</b></span>')
    depts = p.get("depts") or []
    chips = [chip % (esc(d), k) for d, k in depts[:most]]
    if len(depts) > most:
        chips.append(chip % ("more", sum(k for _, k in depts[most:])))
    office_of = max(0, (p.get("of") or 0) - (p.get("crew_of") or 0))
    when = (" &middot; till %s" % esc(p["as_of"])) if p.get("as_of") else ""
    return ('<div style="margin:8px 0 4px"><div style="font-size:10.5px;'
            'letter-spacing:.08em;text-transform:uppercase;color:var(--t3);'
            'margin-bottom:5px">Came in today &middot; by face%s</div>'
            '<div style="display:flex;gap:6px;margin-bottom:6px">%s%s%s</div>'
            '<div>%s</div></div>'
            % (when, fig(p.get("in", 0), p.get("of"), "staff seen"),
               fig(p.get("office", 0), office_of, "employees"),
               fig(p.get("workforce", 0), p.get("crew_of"), "support staff"),
               "".join(chips)))


# in: green; out: amber; not seen lately: grey
IO_IN, IO_OUT, IO_QUIET = "#16a34a", "#ea7a12", "#8a94a6"


def gate_block(g):
    """Everybody through the campus's gate today, counted at a line across
    the turnstile (gate_count.py; 21 Dec, Shamroze: "na pehchano, in out to
    theek batao ... entrance pe line draw karo, gate se bahar out, andar
    in"). No name and no face: the one figure that adds up. "" without it."""
    if not g:
        return ""
    came, went = int(g.get("in") or 0), int(g.get("out") or 0)
    since = str(g.get("since") or "")[:5]
    # counted from the early hours it is the day's; from later, say so
    whole = bool(since) and since <= "06:00"
    last = str(g.get("last") or "")[:5]

    def big(n, label, sub, col):
        return ('<div style="flex:1 1 0;min-width:0;padding:10px 12px 9px;'
                'border-radius:16px;background:%s1a;border:1px solid %s55">'
                '<div style="font-size:11px;font-weight:700;letter-spacing:'
                '.08em;color:%s">%s</div><div style="font-size:44px;'
                'font-weight:600;line-height:1.05;letter-spacing:-.03em;'
                'color:var(--t1);font-variant-numeric:tabular-nums">%d</div>'
                '<div style="font-size:11px;color:var(--t3)">%s</div></div>'
                % (col, col, col, label, n, sub))
    hours = {int(k): v for k, v in (g.get("hours") or {}).items()}
    bars = gate_hours(hours)
    # 21 Dec (Shamroze: "how in can be less and out can be more?"): a count
    # begun after midday has no morning arrivals in it, but counts them all
    # as they leave. Say that, and never the bare difference.
    more = came - went
    # 22 Dec: in less out is how many MORE are inside than at midnight, not
    # how many are inside (people sleep, guard and work here through it)
    if whole:
        net = ("%d more inside than at midnight, by the gate" % more
               if more > 0 else
               "As many inside as at midnight, by the gate" if not more else
               "%d fewer inside than at midnight, by the gate" % -more)
    elif since and went > came:
        net = ("OUT is higher because counting began at %s: those who came "
               "before that are only counted as they leave. From midnight it "
               "counts the whole day" % esc(since))
    elif since:
        net = "Counting began at %s, not in the morning" % esc(since)
    else:
        net = "As many in as out" if not more else "%d in, %d out" % (came,
                                                                      went)
    return (
        '<div style="margin:10px 0 6px;padding:12px 12px 9px;border-radius:'
        '16px;border:1px solid var(--line);box-shadow:0 1px 0 rgba(0,0,0,'
        '.03)"><div style="display:flex;flex-wrap:wrap;justify-content:space-between;'
        'align-items:baseline;gap:8px;margin-bottom:8px"><span style="'
        'font-size:11px;font-weight:700;letter-spacing:.1em;text-transform:'
        'uppercase;color:var(--t2);white-space:nowrap">&#128682; Through the '
        'gate today</span><span style="font-size:10.5px;color:var(--t3);'
        'white-space:nowrap">%s%s</span></div><div style="display:flex;gap:'
        '8px">%s%s</div>%s<div style="font-size:11.5px;color:var(--t3);'
        'margin-top:9px;line-height:1.4"><b style="color:var(--t2);'
        'font-weight:600">%s.</b> Everybody through the gate, counted at a '
        'line by its camera, guards who step out and back too. No names.'
        '</div></div>'
        % ("all day" if whole else "since %s" % esc(since) if since else "",
           " &middot; last %s" % esc(last) if last else "",
           big(came, "IN", "came in through the gate", IO_IN),
           big(went, "OUT", "went out through the gate", IO_OUT), bars, net))


def gate_hours(hours):
    """In and out by the hour (21 Dec, Shamroze: "haan, chart lagao"): a
    pair of bars an hour from the first to the last, the busiest hour each
    way named above, its number on its bar. `hours`: {hour: [in, out]}."""
    if not hours:
        return ""
    lo, hi = min(hours), max(hours)
    # at least six hours wide, so one early hour is not two huge blocks
    while hi - lo < 5 and hi < 23:
        hi += 1
    top = float(max(max(v) for v in hours.values()) or 1)
    best = [max(hours, key=lambda h: (hours[h][k], -h)) for k in (0, 1)]
    every = 1 if hi - lo < 9 else 2 if hi - lo < 15 else 3
    cols = []
    for h in range(lo, hi + 1):
        v = hours.get(h, [0, 0])
        pair = "".join(
            '<div style="flex:1 1 0;max-width:15px;min-width:0;height:100%%;'
            'display:flex;flex-direction:column;justify-content:flex-end;'
            'align-items:center"><span style="font-size:10px;font-weight:600;'
            'color:var(--t2);line-height:1.2">%s</span><i style="display:block;'
            'width:100%%;height:%.0f%%;min-height:%dpx;background:%s;'
            'border-radius:3px 3px 0 0"></i></div>'
            % (v[k] if h == best[k] and v[k] else "", 80.0 * v[k] / top,
               2 if v[k] else 0, col)
            for k, col in ((0, IO_IN), (1, IO_OUT)))
        cols.append(
            '<div style="flex:1 1 0;min-width:0" title="%02d:00 to %02d:00: %d '
            'in, %d out"><div style="display:flex;gap:2px;height:84px;'
            'justify-content:center;border-bottom:1px solid var(--line)">%s'
            '</div><div style="font-size:10px;color:var(--t3);text-align:center;'
            'margin-top:3px;white-space:nowrap">%s</div></div>'
            % (h, (h + 1) % 24, v[0], v[1], pair,
               "%02d" % h if (h - lo) % every == 0 else "&nbsp;"))

    def key(col, word, k):
        h = best[k]
        return ('<span><i style="display:inline-block;width:9px;height:9px;'
                'border-radius:2px;background:%s;margin-right:5px"></i>%s, '
                'most at <b style="color:var(--t1);font-weight:600">%02d:00'
                '</b></span>' % (col, word, h)) if hours[h][k] else ""
    return ('<div style="margin-top:12px"><div style="display:flex;flex-wrap:'
            'wrap;gap:4px 16px;font-size:11.5px;color:var(--t2);margin-bottom:'
            '4px">%s%s</div><div style="display:flex;gap:3px" role="img" '
            'aria-label="In and out by the hour">%s</div></div>'
            % (key(IO_IN, "In", 0), key(IO_OUT, "Out", 1), "".join(cols)))


def io_block(p, most=6):
    """The campus's IN / OUT today, for security (17 Dec, Shamroze: "security
    ke head ne kaha hai ... kitne log in hain, kitne log out hain,
    department ... prominent ... khubsurat card"): three big figures, a bar
    of them, and each team's in, out and not seen lately. IN = a camera
    named them inside within the last few hours; OUT = last seen leaving
    through the turnstile (the turnstile cameras see faces only on the way
    out); NOT SEEN = came today, not seen for a while, may have left unseen.
    Counts only, teams under three folded (productivity_view.seen_today)."""
    # 21 Dec: the gate's own count, where there is one, is the big figure;
    # the faces below it are who, never how many
    gate = gate_block(p.get("gate_line"))
    size = 22 if gate else 34
    inside, left = int(p.get("inside") or 0), int(p.get("left") or 0)
    quiet = int(p.get("quiet") or 0)
    if gate and not (inside or left or quiet):
        return gate                      # nobody known by face yet
    came = inside + left + quiet or 1
    hours = "%g h" % (p.get("recent_h") or 3)
    when = (" &middot; last face %s" % esc(p["as_of"])) if p.get("as_of") \
        else ""

    def big(n, label, sub, col):
        return ('<div style="flex:1 1 0;min-width:0;padding:9px 10px 8px;'
                'border-radius:14px;background:%s1a;border:1px solid %s55">'
                '<div style="font-size:10.5px;font-weight:700;letter-spacing:'
                '.08em;color:%s;white-space:nowrap">%s</div><div style="'
                'font-size:%dpx;font-weight:600;line-height:1.05;'
                'letter-spacing:-.03em;color:var(--t1);font-variant-numeric:'
                'tabular-nums">%d</div><div '
                'style="font-size:10.5px;color:var(--t3);white-space:nowrap;'
                'overflow:hidden;text-overflow:ellipsis">%s</div></div>'
                % (col, col, col, label, size, n, sub))
    rows = p.get("dept_io") or []
    crew = [r for r in rows if r[0] == "Support staff"]   # always its own
    rows = [r for r in rows if r[0] != "Support staff"]
    shown, rest = rows[:most - 1], rows[most - 1:]
    if len(rest) == 1:
        shown, rest = shown + rest, []
    if rest:
        shown = shown + [("More teams",) + tuple(
            sum(r[k] for r in rest) for k in (1, 2, 3))]
    shown += crew
    top = max([i + o + q for _, i, o, q in shown] or [1]) or 1
    cols = "minmax(0,1fr) 34px 34px 34px 56px"
    trs = []
    for d, i, o, q in shown:
        trs.append(
            '<div style="display:grid;grid-template-columns:%s;gap:5px;'
            'align-items:center;padding:3px 0;border-top:1px solid '
            'var(--line);font-size:12.5px">'
            '<span style="white-space:nowrap;overflow:hidden;text-overflow:'
            'ellipsis;color:var(--t2)">%s</span>'
            '<b style="text-align:right;color:%s">%d</b>'
            '<b style="text-align:right;color:%s">%d</b>'
            '<span style="text-align:right;color:%s">%d</span>'
            '<span style="display:flex;height:6px;border-radius:3px;'
            'overflow:hidden;background:var(--s2)"><span style="width:%.0f%%;'
            'background:%s"></span><span style="width:%.0f%%;background:%s">'
            '</span><span style="width:%.0f%%;background:%s"></span></span>'
            '</div>'
            % (cols, esc(d), IO_IN, i, IO_OUT, o, IO_QUIET, q,
               100.0 * i / top, IO_IN, 100.0 * o / top, IO_OUT,
               100.0 * q / top, IO_QUIET))
    head = ('<div style="display:grid;grid-template-columns:%s;gap:5px;'
            'font-size:10px;letter-spacing:.06em;text-transform:uppercase;'
            'color:var(--t3);padding-bottom:2px"><span>Team</span><span '
            'style="text-align:right">In</span><span style="text-align:right">'
            'Out</span><span style="text-align:right">Not<br>seen</span>'
            '<span></span></div>' % cols if trs else "")
    return gate + (
        '<div style="margin:10px 0 6px;padding:11px 12px 8px;border-radius:'
        '16px;border:1px solid var(--line);box-shadow:0 1px 0 '
        'rgba(0,0,0,.03)">'
        '<div style="display:flex;flex-wrap:wrap;justify-content:space-between;'
        'align-items:baseline;gap:2px 8px;margin-bottom:8px"><span style="font-size:11px;'
        'font-weight:700;letter-spacing:.1em;text-transform:uppercase;color:'
        'var(--t2);white-space:nowrap">&#128737;&#65039; ' +
        ("Who, by face" if gate else "In / Out today") +
        '</span><span style="font-size:10.5px;color:var(--t3);white-space:'
        'nowrap">' + ("the few a camera knew" if gate else "by face") +
        '%s</span></div>'
        '<div style="display:flex;gap:6px">%s%s%s</div>'
        '<div style="display:flex;height:8px;border-radius:4px;overflow:'
        'hidden;margin:9px 0 4px;background:var(--s2)"><span style="width:'
        '%.1f%%;background:%s"></span><span style="width:%.1f%%;background:'
        '%s"></span><span style="width:%.1f%%;background:%s"></span></div>'
        '<div style="display:flex;justify-content:space-between;gap:8px;'
        'font-size:11px;color:var(--t3);margin-bottom:6px;flex-wrap:wrap">'
        '<span>%d known by face today</span><span>employees %d '
        '&middot; support staff %d</span></div>%s%s'
        '<div style="font-size:10.5px;color:var(--t3);margin-top:5px;'
        'line-height:1.35">%sIn: a camera named them inside in the last %s. '
        'Out: last seen leaving through the turnstile &mdash; may be back, '
        'as it sees faces only on the way out. Not seen: known today, no '
        'camera has named them for %s.</div>'
        '</div>'
        % (when, big(inside, "IN", "inside now", IO_IN),
           big(left, "OUT", "left by gate", IO_OUT),
           big(quiet, "NOT SEEN", "%s+ &middot; may have left" % hours,
               IO_QUIET),
           100.0 * inside / came, IO_IN, 100.0 * left / came, IO_OUT,
           100.0 * quiet / came, IO_QUIET,
           inside + left + quiet,
           int(p.get("office") or 0), int(p.get("workforce") or 0), head,
           "".join(trs), counted_note(p.get("counted"), inside + left + quiet),
           hours, hours))


def counted_note(counted, known):
    """18 Dec (Shamroze: "69 bata raha hai ... office mein to sirf ye 20 log
    bata raha hai"): the big figure is every body a camera counts in the
    rooms now, named or not; this card is only the faces a camera knew."""
    if counted is None:
        return ("Only people a camera knew by face are here; most faces are "
                "too small or turned away by day. ")
    return ("<b style=\"color:var(--t2);font-weight:600\">Not a head count."
            "</b> The cameras count %d people in the rooms now; this card "
            "is only the %d a camera knew by face today. Most faces are too "
            "small or turned away by day. " % (counted, known))


def _hm(h, step=5, up=False):
    """Hours past midnight as HH:MM, to `step` minutes."""
    if h is None:
        return "—"
    m = h * 60.0 / step
    m = int(-(-m // 1) if up else m // 1) * step
    return "%02d:%02d" % divmod(m % 1440, 60)


def arrivals_block(a, theme="light"):
    """Who comes when (17 Dec night, Shamroze: "kaunsa staff kitne baje
    aata hai ... AC kab kholne ... safai wale, office boy ... click karoon
    to list aa jaye poori, har department"): three figures -- the first in,
    half the office in, the rooms to cool from -- then a bar a group from
    the first tenth in to 80% in, a dot at half in: the workforce groups
    (orange) and all office staff (blue); every department behind a click.
    From today_view.arrivals: usual clock times, counts, never a person."""
    if not a:
        return ""
    off = (a.get("office") or {})
    whole = off.get("campus")
    crew = sorted(a.get("crew") or [], key=lambda d: d["typical"])
    depts = off.get("depts") or []
    if not whole and not crew:
        return ""
    # the dataviz palette's first two categorical slots, validated as a pair
    blue, orange = (("#338ced", "#e76624") if theme == "dark"
                    else ("#257de0", "#f47230"))
    lo, hi = 6.0, 14.0

    def x(h):
        return 100.0 * (min(max(h, lo), hi) - lo) / (hi - lo)

    def shifts(d):
        # a group whose first tenth is in before 05:00 works round the clock
        # (the gate's night shift): no morning arrival to show
        return d["first"] < 5

    def row(d, label, col, strong=False):
        if shifts(d):
            return (
                '<div style="display:grid;grid-template-columns:minmax(0,36%%) '
                '1fr 74px;align-items:center;gap:10px;padding:5px 0;'
                'border-top:1px solid var(--line)"><div style="min-width:0;'
                'white-space:nowrap;overflow:hidden;text-overflow:ellipsis;'
                'font-size:12.5px;color:var(--t1);font-weight:500">%s <span '
                'style="color:var(--t3);font-weight:400">%d</span></div><div '
                'style="height:8px;border-radius:4px;background:%s;opacity:.28">'
                '</div><div style="text-align:right;font-size:12px;color:'
                'var(--t3);white-space:nowrap">in shifts</div></div>'
                % (esc(label), d["people"], col))
        tip = ("%s, %d people: the first tenth in by %s, half by %s, 80%% by "
               "%s" % (label, d["people"], _hm(d["first"]), _hm(d["typical"]),
                       _hm(d["most_in"])))
        a_, b_ = x(d["first"]), x(d["most_in"])
        # 18 Dec (Shamroze, on his phone: "first arrival ... itne baje itne
        # log aaye, itne baje itne log gaye ... average"): no hover on a
        # phone, so a tap on the row opens its times and its people an hour
        return (
            '<details class="ec-arr"><summary title="%s" style="display:grid;'
            'grid-template-columns:'
            'minmax(0,36%%) 1fr 84px;align-items:center;gap:10px;padding:6px '
            '0;border-top:1px solid var(--line)"><div style="min-width:0;'
            'white-space:nowrap;overflow:hidden;text-overflow:ellipsis;'
            'font-size:12.5px;color:var(--t1);font-weight:%d">%s <span style="'
            'color:var(--t3);font-weight:400">%d</span></div><div style="'
            'position:relative;height:12px"><i style="position:absolute;'
            'left:0;right:0;top:5px;height:2px;border-radius:1px;background:'
            'var(--line)"></i><i style="position:absolute;left:%.1f%%;'
            'width:%.1f%%;top:2px;height:8px;border-radius:4px;background:%s;'
            'opacity:.85"></i><i style="position:absolute;left:%.1f%%;top:0;'
            'width:12px;height:12px;margin-left:-6px;border-radius:50%%;'
            'background:%s;box-shadow:0 0 0 2px var(--s1)"></i></div><div '
            'style="text-align:right;font-size:12px;color:var(--t2);'
            'font-variant-numeric:tabular-nums;white-space:nowrap">half '
            '<b style="color:var(--t1);font-weight:600">%s</b> <span '
            'class="chev" style="display:inline-block;color:var(--t3);'
            'transition:transform .2s">&#9662;</span></div></summary>%s'
            '</details>'
            % (esc(tip), 650 if strong else 500, esc(label), d["people"], a_,
               max(1.5, b_ - a_), col, x(d["typical"]), col,
               _hm(d["typical"]), detail(d, col)))

    def columns(hist, lo_h, hi_h, title, col):
        """People an hour on an average day, a column an hour from lo_h to
        hi_h; earlier and later hours go into the end columns."""
        vals = [0.0] * (hi_h - lo_h + 1)
        for h, v in (hist or {}).items():
            vals[min(max(int(h), lo_h), hi_h) - lo_h] += v
        top = max(vals) or 1.0

        def num(v):
            # half up (Python's round(0.5) is 0, and a bar said "0")
            return "" if v < .05 else ("&lt;1" if v < .5 else "%d"
                                       % int(v + .5))
        cells = []
        for i, v in enumerate(vals):
            h = lo_h + i
            name = ("before %02d:00" % (h + 1) if i == 0 else
                    "%02d:00 or later" % h if i == len(vals) - 1 else
                    "%02d:00-%02d:00" % (h, h + 1))
            cells.append(
                '<div title="%s: about %.1f a day" style="flex:1 1 0;min-width:'
                '0;display:flex;flex-direction:column;align-items:center;'
                'justify-content:flex-end;height:64px"><span style="font-size:'
                '10.5px;font-weight:600;color:var(--t1);font-variant-numeric:'
                'tabular-nums;line-height:1.3">%s</span><i style="display:'
                'block;width:72%%;height:%.0fpx;border-radius:4px 4px 0 0;'
                'background:%s;opacity:%s"></i></div>'
                % (name, v, num(v), 2 + 40 * v / top if v >= .05 else 0, col,
                   ".9" if v >= .05 else "0"))
        hours = "".join(
            '<span style="flex:1 1 0;min-width:0;text-align:center">%02d</span>'
            % (lo_h + i) for i in range(len(vals)))
        return ('<div style="margin-top:8px"><div style="font-size:11px;'
                'font-weight:600;color:var(--t2);margin-bottom:2px">%s</div>'
                '<div style="display:flex;gap:2px;border-bottom:1px solid '
                'var(--line2)">%s</div><div style="display:flex;gap:2px;'
                'font-size:9.5px;color:var(--t3);font-variant-numeric:'
                'tabular-nums;margin-top:2px">%s</div></div>'
                % (title, "".join(cells), hours))

    def detail(d, col):
        facts = [("First in", d["first"]), ("Half in", d["typical"]),
                 ("80% in", d["most_in"]), ("Leaving from", d["leave_from"]),
                 ("90% gone", d["most_gone"])]
        chips = "".join(
            '<span style="display:inline-flex;flex-direction:column;padding:'
            '5px 9px;border-radius:10px;background:var(--s2);border:1px solid '
            'var(--line)"><span style="font-size:9.5px;letter-spacing:.06em;'
            'text-transform:uppercase;color:var(--t3)">%s</span><b style="'
            'font-size:14px;font-weight:600;color:var(--t1);'
            'font-variant-numeric:tabular-nums">%s</b></span>'
            % (k, _hm(v)) for k, v in facts if v is not None)
        night = ('<div style="font-size:11px;color:var(--t3);margin-top:6px">'
                 'Day shift only: %d%% of their days began at night and are '
                 'left out.</div>' % round(100 * d["off_share"])
                 if d.get("off_share", 0) >= .1 else "")
        return (
            '<div style="padding:4px 0 12px">'
            '<div style="display:flex;flex-wrap:wrap;gap:6px">%s</div>%s%s%s'
            '<div style="font-size:10.5px;color:var(--t3);margin-top:6px">'
            'People an hour on an average working day, over %d days. First '
            'in = the earliest tenth.</div></div>'
            % (chips, night,
               columns(d.get("arrive"), 6, 14, "Arriving &middot; people "
                       "each hour", col),
               columns(d.get("leave"), 13, 23, "Leaving &middot; people "
                       "each hour", col),
               d.get("days") or 0))

    def fig(k, v, s):
        return ('<div style="flex:1 1 92px;min-width:0;padding:8px 10px;'
                'border-radius:12px;background:var(--s2);border:1px solid '
                'var(--line)"><div style="font-size:10px;font-weight:700;'
                'letter-spacing:.08em;text-transform:uppercase;color:var(--t3);'
                'white-space:nowrap">%s</div><div style="font-size:22px;'
                'font-weight:600;letter-spacing:-.02em;color:var(--t1);'
                'font-variant-numeric:tabular-nums;line-height:1.2">%s</div>'
                '<div style="font-size:10.5px;line-height:1.35;color:'
                'var(--t3)">%s</div></div>'
                % (k, v, s))
    early = min([d for d in crew if not shifts(d)] + ([whole] if whole else [])
                or crew, key=lambda d: d["first"])
    figs = [fig("First in", _hm(early["first"]),
                esc(early["name"] or "office staff"))]
    if whole:
        figs.append(fig("Half in by", _hm(whole["typical"]),
                        "office staff &middot; 80%% by %s"
                        % _hm(whole["most_in"])))
        # what he asked it for: "AC kab kholne"
        figs.append(fig("AC from", "~" + _hm(whole["first"] - .25, 15),
                        "15 min before the first in"))
    rows = [row(d, d["name"], orange) for d in crew if not shifts(d)]
    rows += [row(d, d["name"], orange) for d in crew if shifts(d)]
    if whole:
        rows.append(row(whole, "All office staff", blue, True))
    ticks = "".join('<span style="position:absolute;left:%.1f%%;transform:'
                    'translateX(-50%%)">%02d</span>' % (x(h), h)
                    for h in range(6, 15, 2))
    axis = ('<div style="display:grid;grid-template-columns:minmax(0,36%%) '
            '1fr 74px;gap:10px;font-size:10px;color:var(--t3);'
            'font-variant-numeric:tabular-nums"><span></span><div style="'
            'position:relative;height:13px">%s</div><span></span></div>'
            % ticks)
    more = ""
    if depts:
        more = ('<details style="margin-top:8px"><summary style="cursor:'
                'pointer;list-style:none;display:inline-flex;align-items:center;'
                'gap:6px;font-size:12px;font-weight:600;color:var(--accent);'
                'padding:5px 11px;border-radius:999px;background:var(--pill-bg)">'
                'Every department (%d) &#9662;</summary><div style="margin-top:'
                '6px">%s</div></details>'
                % (len(depts), "".join(row(d, d["name"], blue)
                                       for d in sorted(
                                           depts, key=lambda d: d["first"]))))
    last = off.get("last")
    span = ("%d working days to %s" % (off.get("days") or 0,
                                       _day(last)) if last else "")
    sw = ('<span style="display:inline-flex;align-items:center;gap:5px;'
          'margin-right:12px"><i style="width:9px;height:9px;border-radius:'
          '2px;background:%s;display:inline-block"></i>%s</span>')
    return (
        '<div class="ec-card" style="margin-top:12px;padding:14px 16px 12px">'
        '<div style="display:flex;justify-content:space-between;align-items:'
        'baseline;gap:8px;margin-bottom:9px"><span style="font-size:11px;'
        'font-weight:700;letter-spacing:.1em;text-transform:uppercase;color:'
        'var(--t2);white-space:nowrap">&#9200; Who comes when</span><span '
        'style="font-size:10.5px;color:var(--t3);white-space:nowrap;overflow:'
        'hidden;text-overflow:ellipsis">usual &middot; %s</span></div>'
        '<div style="display:flex;flex-wrap:wrap;gap:6px;margin-bottom:10px">'
        '%s</div>'
        '<div style="font-size:11px;color:var(--t3);margin-bottom:4px">%s%s'
        '<span>bar: first tenth in &rarr; 80%% in &middot; dot: half in'
        '</span></div>%s%s%s'
        '<div style="font-size:10.5px;color:var(--t3);margin-top:7px;'
        'line-height:1.35">By the attendance machines\' first IN of each day. '
        'Departments of 5+, workforce groups of 3+; clock times only, never '
        'a person. Tap a row for its first in, leaving, and people each '
        'hour.</div></div>'
        % (span or "attendance machines", "".join(figs),
           sw % (orange, "Workforce") if crew else "",
           sw % (blue, "Office staff") if whole else "",
           axis, "".join(rows), more))


def _day(d):
    """A day key (date or 'YYYY-MM-DD') as '02 Dec'."""
    try:
        import datetime as _dt
        d = d if hasattr(d, "strftime") else _dt.date.fromisoformat(
            str(d)[:10])
        return d.strftime("%d %b")
    except (TypeError, ValueError):
        return str(d)


def presence_line(p, most=6):
    """A campus's staff in now by the attendance machines, in one line:
    workforce apart, then each department's count (counts only, never a
    name), and how fresh the machines' figures are. "" without them."""
    if not p:
        return ""
    if p.get("how") == "faces" and "left" in p:
        return io_block(p, most)            # 17 Dec: the security head's
    if p.get("how") == "faces":
        return faces_block(p, most)
    if p.get("gate_line"):
        return gate_block(p["gate_line"]) + presence_line(
            dict(p, gate_line=None), most)
    depts = p.get("depts") or []
    shown = ["%s <b>%d</b>" % (esc(d), k) for d, k in depts[:most]]
    if len(depts) > most:
        shown.append("+%d more" % sum(k for _, k in depts[most:]))
    as_of = p.get("as_of")
    when = ("last punch %s" % clock(as_of)) if as_of is not None else ""
    return ('<div style="font-size:.86em;color:var(--t2);margin:6px 0 2px;'
            'line-height:1.5">By the attendance machines%s: <b>%d</b> staff in'
            ' &middot; workforce <b>%d</b> &middot; office <b>%d</b>%s</div>'
            % (" (%s)" % when if when else "", p.get("in", 0),
               p.get("workforce", 0), p.get("office", 0),
               ("<br>" + " &middot; ".join(shown)) if shown else ""))


def welcome(summaries, theme, mark, live_text, healthy, when, base,
            presence=None, arrivals=None, tagline=None):
    """Both campuses, side by side, each a door into its own page.
    presence: {campus name: productivity_view.present_now(...)} -- the
    staff in by the attendance machines, by department (28 Nov).
    arrivals: {campus name: today_view.arrivals(...)} -- who comes when,
    a card under each campus (17 Dec night).
    tagline: one line in disrupt.com's voice under the figures (HTML)."""
    presence = presence or {}
    arrivals = arrivals or {}
    t = TOKENS[theme]
    everyone = sum(s["inside_now"] for s in summaries)
    busy = sum(s["rooms_busy"] for s in summaries)
    walks = sum(len(s["walk"]) for s in summaries)
    quiet = sum(len(s["silent"]) for s in summaries)
    h = [css(theme), '<div class="ec">',
         topbar(mark, live_text, healthy, when, base, theme)]
    h.append('<div class="ec-greet">%s</div><div class="ec-hero"><span '
             'class="n">%s%d</span><span class="l">%s in the office across'
             ' both campuses%s</span></div>'
             % (greeting(summaries[0]["now"]) if summaries else "",
                "" if not quiet else '<span style="font-size:.3em;'
                'font-weight:500;letter-spacing:.01em;margin-right:.3em;'
                'vertical-align:.9em;color:var(--t3)">at least</span>',
                everyone, "person" if everyone == 1 else "people",
                " right now" if healthy else ", when last seen"))
    bits = ["<b>%d</b> room%s in use" % (busy, "" if busy == 1 else "s")]
    bits.append(("<b>%d</b> air-conditioned room%s empty a while" %
                 (walks, "" if walks == 1 else "s")) if walks
                else "no air-conditioned room has been left empty")
    if quiet:
        bits.append("%d camera%s not answering" % (quiet, "" if quiet == 1
                                                  else "s"))
    h.append('<div class="ec-sub">%s</div>%s<div class="ec-camps">'
             % (" · ".join(bits),
                ('<div class="ec-tag">%s</div>' % tagline) if tagline else ""))
    for s in summaries:
        last, last_note = gone_text(s)
        ten, ten_note = ten_text(s)
        h.append('<div class="ec-campwrap">')
        h.append(
            '<a target="_self" class="ec-card ec-camp" href="%s"><div class="head"><span '
            'class="name">%s</span><span class="ec-enter">Enter campus →'
            '</span></div>'
            '<div class="ec-big"><span class="n">%d</span><span class="l">in '
            'the office</span><span class="o">%d outside · not counted'
            '</span></div>%s%s'
            '<div class="ec-stats">'
            '<div class="ec-stat"><div class="k">First 10 in</div><div class="v">'
            '%s</div><div class="s">%s</div></div>'
            '<div class="ec-stat"><div class="k">Busiest today</div><div '
            'class="v">%s</div><div class="s">%s</div></div>'
            '<div class="ec-stat"><div class="k">Most gone yesterday</div><div '
            'class="v">%s</div><div class="s">%s</div></div>'
            '<div class="ec-stat"><div class="k">Rooms in use</div><div '
            'class="v">%d<small> / %d</small></div>%s</div></div>'
            '<div class="ec-foot">%s<span class="sp"></span><span>%s at stake '
            'today</span></div></a>'
            % (link(base, campus=s["name"]), esc(s["name"]), s["inside_now"],
               s["outside_now"],
               presence_line(dict(presence[s["name"]],
                                  counted=s["inside_now"])
                             if presence.get(s["name"]) else None),
               area_chart(s, t, height=74, compact=True, outside=False,
                          tariff=None),
               ten, esc(ten_note),
               s["peak"] or "—",
               ("at " + clock(s["peak_at"])) if s["peak_at"] is not None
               else "nobody yet", last, esc(last_note),
               s["rooms_busy"], s["rooms_total"],
               meter(s["rooms_busy"], s["rooms_total"]),
               # One word for it everywhere (19 Nov: the card said "worth a
               # walk" over a link saying "worth a look").
               # 20 Dec: said once -- the link under the card carries the
               # count when there is one (it was in the card and under it)
               "" if s["walk"] else
               '<span class="ec-flag">%sNothing worth a look</span>' % TICK,
               rupees(s["stake"])))
        # 12 Nov, Shamroze: "worth a walk" should open just those rooms.
        # Its own link under the card -- a link inside the card's link is
        # not allowed -- straight to the campus's worth-a-look list.
        if s["walk"]:
            words, sure = walk_words(len(s["walk"]),
                                     sum(1 for e in s["walk"] if e.get("on")))
            h.append('<a target="_self" class="ec-walklink%s" href="%s">%s%s '
                     '&rarr;</a>'
                     % ("" if sure else " calm",
                        link(base, campus=s["name"], only="walk"),
                        WARN if sure else "", words))
        # outside the card's link: its "every department" opens in place
        h.append(arrivals_block(arrivals.get(s["name"]), theme))
        h.append('</div>')
    h.append('</div><div class="ec-note">%s. Counts are what the cameras can'
             ' see — a floor, not a register: somebody no camera covers is'
             ' not counted, and two cameras on one place count once.</div>'
             % " · ".join("%d rooms at %s" % (s["rooms_total"]
                                                   + sum(1 for r in s["rooms"]
                                                         if r["outside"]),
                                                   esc(s["name"]))
                               for s in summaries))
    h.append("</div>")
    return "".join(h)


def walk_items(summary, live_waste, floors):
    """The rooms worth a look now, most certain first, each once.

    live_waste: live_ac rows with waste set -- a camera sees the unit
    running in an empty room. summary["walk"]: empty past the room's own
    wait, with a unit no camera can read. floors: {room: floor label}.
    """
    out, seen = [], set()
    for r in live_waste:
        out.append({"name": r["room"], "floor": floors.get(r["room"], ""),
                    "what": "AC seen running, nobody in", "sure": True,
                    "how": "switch it off"})
        seen.add(r["room"])
    for e in summary.get("walk") or []:
        if e["name"] in seen:
            continue
        out.append({"name": e["name"], "floor": floors.get(e["name"], ""),
                    "what": e["headline"], "sure": False,
                    "how": ("check the AC" if e["ac"] == "visible"
                            else "look in: the unit is out of camera view")})
        seen.add(e["name"])
    return out


def walk_words(count, seen_on):
    """(the button's words, red?). Red only where a camera sees an AC on in
    an empty room. 23 Dec, three at night: "17 rooms worth a look" in red
    over a page that said "All clear" -- 17 empty rooms, no AC seen on."""
    if seen_on:
        rest = count - seen_on
        return ("%d empty room%s with the AC on%s"
                % (seen_on, "" if seen_on == 1 else "s",
                   " &middot; %d more worth a look" % rest if rest else ""),
                True)
    return ("%d empty room%s worth a look &middot; no AC seen on"
            % (count, "" if count == 1 else "s"), False)


def walk_button(theme, count, base, seen_on=0):
    """At the top of the campus page: one click to just the rooms to see."""
    if not count:
        return ""
    words, sure = walk_words(count, seen_on)
    return (css(theme) + WALK_CSS +
            '<div class="ec"><a target="_self" class="ec-walkbtn%s" href="%s">'
            '%s<b>%s</b><span>show only %s &rarr;</span></a></div>'
            % ("" if sure else " calm", esc(link(base, only="walk")),
               WARN if sure else "", words, "it" if count == 1 else "these"))


def walk_page(theme, items, base):
    """Only the rooms worth a look -- for whoever is walking round.

    12 Nov, Shamroze: clicking "worth a walk" should open just those rooms,
    not leave somebody hunting through every floor for them.
    """
    h = [css(theme), WALK_CSS, '<div class="ec">',
         '<div class="ec-h"><span class="t">Worth a look right now</span>'
         '<span class="c">%d room%s · most certain first</span>'
         '<a target="_self" class="ec-back" href="%s">&larr; the whole '
         'building</a></div>'
         % (len(items), "" if len(items) == 1 else "s", esc(link(base)))]
    if not items:
        h.append('<div class="ec-card ec-calm">%sNothing to look at: every '
                 'air-conditioned room is in use or was left only a little '
                 'while ago.</div></div>' % TICK)
        return "".join(h)
    h.append('<div class="ec-walklist">')
    for i, e in enumerate(items, 1):
        h.append('<a target="_self" class="ec-walkcard%s" href="%s#roomdetail">'
                 '<span class="n">%d</span><span class="b"><b>%s</b>'
                 '<span>%s</span></span><span class="w">%s<br><i>%s</i></span>'
                 '</a>'
                 % (" sure" if e["sure"] else "",
                    esc(link(base, room=e["name"])), i, esc(short(e["name"])),
                    esc(e["floor"]), esc(e["what"]), esc(e["how"])))
    h.append('</div><div class="ec-note">"AC seen running" is read by a camera '
             'from the unit itself. The rest have sat empty longer than their '
             'own wait with an air conditioner a camera cannot read, so the '
             'unit may already be off: worth a look, not a certainty.</div>'
             '</div>')
    return "".join(h)


WALK_CSS = """<style>
.ec-walkbtn{display:flex;align-items:center;gap:10px;flex-wrap:wrap;
padding:14px 18px;border-radius:14px;border:1.5px solid var(--crit-line);
background:var(--crit-bg);color:var(--t1)!important;margin:6px 0 4px;
font-size:15px}
.ec-walkbtn span{margin-left:auto;color:var(--crit);font-weight:650}
.ec-walkbtn.calm{border:1px solid var(--line);background:var(--s1)}
.ec-walkbtn.calm b{font-weight:600}
.ec-walkbtn.calm span{color:var(--accent)}
.ec-h .ec-back{margin-left:auto;font-size:13px;color:var(--accent)!important}
.ec-walklist{display:flex;flex-direction:column;gap:10px;margin-top:10px}
.ec-walkcard{display:flex;align-items:center;gap:14px;padding:14px 16px;
border-radius:14px;border:1px solid var(--line2);border-left:5px solid #e8a21a;
background:var(--s1);color:var(--t1)!important}
.ec-walkcard.sure{border-color:var(--crit-line);border-left-color:var(--crit);
background:var(--crit-bg)}
.ec-walkcard .n{flex:0 0 30px;height:30px;border-radius:50%;display:flex;
align-items:center;justify-content:center;font-weight:700;color:#fff;
background:#e8a21a}
.ec-walkcard.sure .n{background:var(--crit)}
.ec-walkcard .b{flex:1 1 auto;min-width:0}
.ec-walkcard .b b{display:block;font-size:15px}
.ec-walkcard .b span{font-size:12.5px;color:var(--t3)}
.ec-walkcard .w{flex:0 1 46%;text-align:right;font-size:13px}
.ec-walkcard .w i{font-style:normal;color:var(--t3);font-size:12px}
.ec-walkcard.sure .w{color:var(--crit);font-weight:650}
@media (max-width:640px){.ec-walkcard{flex-wrap:wrap}
.ec-walkcard .w{flex:1 1 100%;text-align:left;padding-left:44px}}
</style>""".replace("\n", "")


def campus_head(summary, names, theme, mark, live_text, healthy, when, base,
                keep=None):
    """The bar above every view of one campus: back, switch, live.

    `keep` is what a switch of campus or of theme carries across -- the tab
    open (19 Nov: switching to 141-C/D from Savings landed on its Overview,
    and Light/Dark did the same)."""
    keep = keep or {}
    switch = "".join('<a target="_self" class="%s" href="%s">%s</a>'
                     % ("on" if n == summary["name"] else "",
                        link(base, campus=n, **keep), esc(n))
                     for n in names)
    return "".join([
        css(theme), '<div class="ec">',
        topbar(mark, live_text, healthy, when, dict(base, **keep), theme),
        '<div class="ec-title"><a target="_self" class="ec-back" href="%s">← All '
        'campuses</a><div class="ec-switch">%s</div></div></div>'
        % (link(base, campus=None), switch)])


def _since_text(e):
    if e["status"] == "unknown":
        return "?"
    return ago(e["since"]) if e["since"] is not None else ""


def _chip(e, t, base):
    """One room: a dot for its state, its name, and people or time empty.

    Blue is people, red is an empty room with a unit to check (with the
    time beside it, so the colour never carries that alone), an open ring is
    a camera that did not answer, and grey is simply empty.
    """
    if e["status"] == "occupied":
        dot = "background:%s" % t["accent"]
        tail = '<span class="p">%d</span>' % e["people"]
    elif e["level"] in ("Red", "Amber"):
        dot = "background:%s" % t["crit"]
        tail = '<span class="m">%s</span>' % _since_text(e)
    elif e["status"] == "unknown":
        dot = "box-shadow:inset 0 0 0 1.5px %s" % t["t3"]
        tail = '<span class="m">no answer</span>'
    else:
        dot = "background:%s" % ("#4a4a46" if theme_is_dark(t) else "#c3c2b7")
        tail = '<span class="m">%s</span>' % _since_text(e)
    return ('<a target="_self" class="ec-chip" href="%s" title="%s"><span class="b" '
            'style="%s"></span>%s %s</a>'
            % (link(base, room=e["name"]) + "#roomdetail",
               esc("%s · %s" % (e["name"], e["headline"] or e["status"])),
               dot, esc(short(e["name"])), tail))


def theme_is_dark(t):
    return t["page"] == TOKENS["dark"]["page"]


def _dept_card(d, t, now):
    if d["carried"]:
        came = 'In <b>since last night</b>'
    elif d.get("unseen"):
        came = 'In before <b>%s</b>, when the cameras came on' % clock(d["starts"])
    elif d["starts"] is not None:
        came = "In <b>%s</b>" % clock(d["starts"])
    elif d.get("night") is not None:
        came = "Night visits only, from <b>%s</b>" % clock(d["night"])
    elif d["first_in"] is not None:
        came = "Brief visits only, first <b>%s</b>" % clock(d["first_in"])
    else:
        came = "Nobody yet today"
    if d["still_in"]:
        went = '<span class="ec-pill">still in</span>'
    elif d["last_out"] is not None and d["starts"] is not None:
        went = "Out <b>%s</b>" % clock(d["last_out"])
    else:
        went = ""
    quiet = "" if d["people"] or d["first_in"] is not None else " quiet"
    foot = []
    if d.get("night") is not None and d["starts"] is not None:
        foot.append("night visits from %s" % clock(d["night"]))
    if d["peak"]:
        foot.append("busiest %d at %s" % (d["peak"], clock(d["peak_at"])))
    if d["walk"]:
        foot.append('<span class="ec-flag">%s%d to check</span>'
                    % (WARN, d["walk"]))
    if d["silent"]:
        foot.append("%d camera%s silent" % (d["silent"],
                                             "" if d["silent"] == 1 else "s"))
    return (
        '<div class="ec-card ec-dept%s"><div class="hd"><span class="nm" '
        'title="%s">%s</span><span class="rm">%s</span><span class="pp">%d'
        '<small>in now</small></span></div><div class="io">%s%s%s<span '
        'class="sp"></span><span class="t3">%d of %d room%s in use</span></div>'
        '%s<div class="ax"><span>12 night</span><span>6 morning</span><span>'
        'noon</span><span>6 evening</span><span>12 night</span></div>%s</div>'
        % (quiet, esc(d["name"]), esc(short(d["name"])),
           "%d rooms" % d["rooms"] if d["rooms"] > 1 else "",
           d["people"], came, ' <span class="ar">→</span> ' if went else "",
           went, d["busy"], d["rooms"], "" if d["rooms"] == 1 else "s",
           strip(d["slots"], t, now),
           '<div class="ft">%s</div>' % " · ".join(foot) if foot else ""))


def campus_body(summary, theme, base, tariff=(18.5, 22.5)):
    """One campus at a glance, below the bar and the view switch."""
    t = TOKENS[theme]
    s = summary
    now = now_slot(s)
    band = (int(round(tariff[0] * 4)), int(round(tariff[1] * 4)))
    last, last_note = gone_text(s)
    ten, ten_note = ten_text(s)
    quiet = len(s["silent"])
    h = [css(theme), '<div class="ec">']
    h.append(
        '<div class="ec-r1"><div class="ec-card ec-herocard"><div class="k">'
        'In the office %s</div><div class="n">%s%d</div><div class="s">%d of %d'
        ' rooms in use · %d outside, not counted%s</div>%s</div>'
        '<div class="ec-kpis">'
        '<div class="ec-card ec-kpi"><div class="k">First 10 in</div>'
        '<div class="v">%s</div><div class="s">%s</div></div>'
        '<div class="ec-card ec-kpi"><div class="k">Busiest so far</div>'
        '<div class="v">%s</div><div class="s">%s</div></div>'
        '<div class="ec-card ec-kpi"><div class="k">Most gone yesterday</div>'
        '<div class="v">%s</div><div class="s">%s</div></div>'
        '<div class="ec-card ec-kpi"><div class="k">At stake today</div>'
        '<div class="v">%s</div><div class="s">%s</div></div></div></div>'
        % ("now" if s["live"] else "when last seen",
           '<span style="font-size:.32em;font-weight:500;color:var(--t3);'
           'letter-spacing:0">at least </span>' if quiet else "",
           s["inside_now"], s["rooms_busy"], s["rooms_total"], s["outside_now"],
           (" · %d camera%s not answering" % (quiet, "" if quiet == 1
                                                   else "s")) if quiet else "",
           meter(s["rooms_busy"], s["rooms_total"]),
           ten, esc(ten_note),
           ("%d people" % s["peak"]) if s["peak"] else "—",
           ("at " + clock(s["peak_at"])) if s["peak_at"] is not None else "",
           last, esc(last_note), rupees(s["stake"]),
           esc(s["stake_note"] or "upper bound · empty rooms with a unit")))

    h.append('<div class="ec-h"><span class="t">People through the day</span>'
             '<span class="c">every camera inside, added up · hover for '
             'the count</span><span class="ec-legend"><span><i style="'
             'background:%s"></i>In the office</span><span><i style="'
             'background:%s"></i>Outside</span><span><i class="box" style="'
             'background:%s"></i>Peak tariff</span></span></div>'
             % (t["accent"], t["out"], t["tariff_key"]))
    h.append('<div class="ec-card" style="padding:14px 18px 22px">%s</div>'
             % area_chart(s, t, height=250, tariff=band))

    if s["walk"]:
        h.append('<div class="ec-h"><span class="t">Worth a look</span><span '
                 'class="c">empty past its own wait, with an air conditioner'
                 '</span></div><div class="ec-walks">')
        for e in s["walk"]:
            unit = ("unit in frame" if e["ac"] == "visible"
                    else "unit out of frame, look in")
            h.append('<a target="_self" class="ec-walk" href="%s"><div class="nm">%s</div>'
                     '<div class="z">%s</div><div class="w">%s%s · %s'
                     '</div></a>'
                     % (link(base, room=e["name"]) + "#roomdetail",
                        esc(short(e["name"])), esc(e["dept"] or e["zone"]),
                        WARN, esc(e["headline"]), unit))
        h.append("</div>")
    else:
        h.append('<div class="ec-h"><span class="t">Worth a look</span></div>'
                 '<div class="ec-card ec-calm">%sNothing worth a look: every '
                 'air-conditioned room is in use or was left only a little '
                 'while ago.</div>' % TICK)

    work = [d for d in s["depts"] if d["work"]]
    rest = [d for d in s["depts"] if not d["work"]]
    scale = "".join('<span><i style="background:%s"></i>%s</span>'
                    % (t["ramp"][i + 1], b) for i, b in enumerate(BUCKETS))
    h.append('<div class="ec-h"><span class="t">Departments</span><span '
             'class="c">first in → last out, people added across their '
             'rooms</span><span class="ec-scale" style="margin-left:auto">'
             'people %s</span></div><div class="ec-depts">%s</div>'
             % (scale, "".join(_dept_card(d, t, now) for d in work)))
    if rest:
        h.append('<div class="ec-h"><span class="t">Common areas</span><span '
                 'class="c">cafe, lobbies, the way in and the server rooms '
                 '· counted as inside</span></div><div class="ec-depts">%s'
                 '</div>' % "".join(_dept_card(d, t, now) for d in rest))

    inside = [e for e in s["rooms"] if not e["outside"]]
    groups = [("Offices & meeting rooms", [e for e in inside if e["work"]]),
              ("Cafe, lobbies & entrance",
               [e for e in inside if not e["work"] and not e["server"]]),
              ("Server rooms", [e for e in inside if e["server"]])]

    def order(e):
        return (e["status"] != "occupied", -e["people"],
                e["level"] not in ("Red", "Amber"), e["name"])
    h.append('<div class="ec-h"><span class="t">Rooms</span><span class="c">'
             'busy first \u00b7 click one to open it</span></div>')

    def card(title, rooms):
        rooms = sorted(rooms, key=order)
        return ('<div class="ec-card"><div class="ec-gh"><b>%s</b><span>%d of'
                ' %d in use%s</span></div><div class="ec-chips">%s</div></div>'
                % (title, sum(1 for e in rooms if e["status"] == "occupied"),
                   len(rooms), " \u00b7 cooled on purpose, never flagged"
                   if title == "Server rooms" else "",
                   "".join(_chip(e, t, base) for e in rooms)))
    # The working rooms are most of the campus, so they get the width of the
    # page to themselves; squeezed into a third of it they ran to a column
    # twenty chips long beside two short ones and a hole.
    if groups[0][1]:
        h.append(card(*groups[0]))
    rest = [g for g in groups[1:] if g[1]]
    if rest:
        h.append('<div class="ec-groups" style="margin-top:14px">%s</div>'
                 % "".join(card(*g) for g in rest))
    out = sorted((e for e in s["rooms"] if e["outside"]), key=order)
    if out:
        h.append('<details class="ec-card ec-out"><summary><b>Outside &amp; '
                 'plant</b><span>%d areas · %d %s now · never '
                 'counted as inside</span><span class="tg">Show</span>'
                 '</summary><div class="ec-chips">%s</div></details>'
                 % (len(out), s["outside_now"],
                    "person" if s["outside_now"] == 1 else "people",
                    "".join(_chip(e, t, base) for e in out)))
    h.append("</div>")
    return "".join(h)
