"""Today: the page a facilities manager opens first (1 Dec 2026).

Shamroze, with ChatGPT's product brief as the benchmark: "as a CEO tum kuch
faisle nahi le paoge ... aasan banao", and EnergyCam must be usable every
morning without Claude. One screen, four figures and a short list of what
to do now -- from the same room grades the Overview uses (rooms_dashboard.
grade), so no two pages disagree:

  Red / Amber  a room empty past its wait, its AC not seen off: check it
  Cool         people sitting a while with the AC off: a complaint coming
  Fault        a camera that did not answer

and the data a decision rests on: when the cameras last reported, whether
today's meter readings are in, how old the attendance export is. Rupees an
hour only for units a camera sees running (their rated kW, this hour's
tariff), and the page says it is an estimate. Pure: no database, no
Streamlit -- the dashboard passes the rows.

Today v2 (1 Dec, "the CEO's 30-second read"): a one-sentence headline with
a status word, four KPI cards that say their change in words, "Do now" by
severity (an icon and a word, never colour alone), and the electricity
card's "are we on track this bill?". The Overview's surfaces with Today's
own status colours, every text colour 4.5:1 or better (WCAG AA) on the
card, the page and its own wash -- test_overview measures them.
"""
from datetime import timedelta

import brand
import come_back
from overview import esc, OUTSIDE_ZONES as OUTSIDE, TOKENS as HOUSE

LEVEL_ORDER = {"Red": 0, "Amber": 1, "Cool": 2, "Fault": 3}


def _num(x, default=0.0):
    try:
        v = float(x)
    except (TypeError, ValueError):
        return default
    return default if v != v else v


# 1 Dec (Today v2): Today's own status colours over the Overview's tokens,
# each a pair (text and mark colour, solid wash). The old amber, green and
# grey text was 2.99-3.35:1 on a light card -- unreadable in sunlight on a
# phone -- and red against green is the classic colour-blind pair, so a
# status is also always a shape and a word (_icon, _badge).
TODAY = {
    "light": {"muted": "#64635d", "accent": "#1f63b8",
              "crit": ("#b42a2a", "#ecdcd9"), "warn": ("#8a5a00", "#e7e2d4"),
              "good": ("#136c42", "#d9e4dc"), "info": ("#3d5a80", "#dee2e3")},
    "dark": {"muted": "#a3a298", "accent": "#6da7ec",
             "crit": ("#ff7b72", "#2a1a19"), "warn": ("#f0b43c", "#282113"),
             "good": ("#4cc38a", "#15231c"), "info": ("#9db4d6", "#1e2125")},
}
# the page's own letters (23 Dec: these cards alone had the system's), in
# single quotes: they stand inside style="..."
FONT = brand.FONT.replace('"', "'")


def _t(mode):
    """The colours for a theme: the Overview's (page, s1, line, line2, t1,
    t2, wash, shadow) with Today's status pairs, muted and accent on top --
    one set instead of three drifting copies (1 Dec)."""
    m = "dark" if mode == "dark" else "light"
    t = dict(HOUSE[m])
    t.update(TODAY[m])
    return t


def _n(v):
    """17225.4 -> '17,225'; a dash for nothing (1 Dec: one way to say a
    number on the whole page). HTML: never escape it again."""
    if v is None or v != v:
        return "&ndash;"
    return format(int(round(v)), ",")


def _rs(v):
    if v is None or v != v:
        return "&ndash;"
    return "Rs " + _n(v)


def _delta(t, a, b, what, more_is_bad=True, fmt=None, floor=50.0):
    """A change said in words, with an arrow and a colour only as extras
    (1 Dec): 'about the same as ...', '... none', or '&#9650; 29% more than
    yesterday by now Rs 700'. Red when the change is the worse way, green
    when better -- the words carry it for a colour-blind reader."""
    fmt = fmt or _rs
    if a is None or b is None:
        return ""
    a, b = float(a), float(b)
    what = esc(what)
    span = '<span style="color:%s">%s</span>'
    if abs(a - b) < max(floor, 0.05 * b):
        return span % (t["muted"], "about the same as %s %s" % (what, fmt(b)))
    if b <= 0:
        return span % (t["muted"], "%s: none" % what)
    up = a > b
    worse = up == bool(more_is_bad)
    return span % (t["crit"][0] if worse else t["good"][0],
                   "%s %d%% %s than %s %s" % (
                       "&#9650;" if up else "&#9660;",
                       int(round(100.0 * abs(a - b) / b)),
                       "more" if up else "less", what, fmt(b)))


# 1 Dec: a status is a shape too -- a triangle, a diamond, a circle with a
# check or an "i" -- its glyph in the card's own colour, never #fff
_GLYPH = {
    "crit": ('<path d="M8 1.5 15 14H1z" fill="%(fg)s"/><rect x="7.2" y="5.6" '
             'width="1.6" height="4.6" rx=".8" fill="%(bg)s"/><circle cx="8" '
             'cy="12" r=".95" fill="%(bg)s"/>'),
    "warn": ('<path d="M8 1 15 8 8 15 1 8z" fill="%(fg)s"/><rect x="7.2" '
             'y="4.2" width="1.6" height="4.6" rx=".8" fill="%(bg)s"/><circle '
             'cx="8" cy="11" r=".95" fill="%(bg)s"/>'),
    "good": ('<circle cx="8" cy="8" r="7" fill="%(fg)s"/><path d="M4.6 8.2 7 '
             '10.5l4.4-4.8" fill="none" stroke="%(bg)s" stroke-width="1.8" '
             'stroke-linecap="round" stroke-linejoin="round"/>'),
    "info": ('<circle cx="8" cy="8" r="7" fill="%(fg)s"/><rect x="7.2" y="7" '
             'width="1.6" height="4.8" rx=".8" fill="%(bg)s"/><circle cx="8" '
             'cy="4.7" r=".95" fill="%(bg)s"/>'),
}


def _icon(kind, t):
    """A 16px status mark, hidden from screen readers (the word beside it
    says the same)."""
    return ('<svg viewBox="0 0 16 16" aria-hidden="true" focusable="false" '
            'style="width:16px;height:16px;flex:0 0 16px;vertical-align:-3px">'
            '%s</svg>' % (_GLYPH[kind] % {"fg": t[kind][0], "bg": t["s1"]}))


def _badge(t, kind, text):
    """A status pill: the mark and the word on the status's own wash."""
    fg, wash = t[kind]
    return ('<span style="display:inline-flex;align-items:center;gap:6px;'
            'padding:3px 10px 3px 6px;border-radius:999px;background:%s;'
            'color:%s;font-size:12px;font-weight:600;line-height:1.4;'
            'white-space:normal;max-width:100%%;min-width:0">%s%s</span>'
            % (wash, fg, _icon(kind, t), esc(text)))


def _card(t, inner, pad="14px 16px", extra=""):
    """One card look for the whole page (1 Dec): the Overview's surface."""
    return ('<div style="background:%s;border:1px solid %s;border-radius:14px;'
            'box-shadow:%s;font-size:14px;line-height:1.5;color:%s;font-family:'
            '%s;padding:%s;min-width:0;overflow-wrap:break-word%s">%s</div>'
            % (t["s1"], t["line"], t["shadow"], t["t1"], FONT, pad, extra,
               inner))


def _meter(t, part, whole, label):
    """A thin bar of part in whole, said in words for a screen reader."""
    w = 100.0 * min(max(part, 0), whole) / whole if whole else 0.0
    return ('<svg viewBox="0 0 100 6" preserveAspectRatio="none" width="100%%" '
            'height="6" role="img" aria-label="%s" style="display:block;'
            'margin-top:6px"><rect width="100" height="6" rx="3" fill="%s"/>'
            '<rect width="%.1f" height="6" rx="3" fill="%s"/></svg>'
            % (esc(label), t["line2"], w, t["accent"]))


def _spark(t, curve):
    """Today's head count by the quarter hour as a 24px line; a gap where
    nobody looked (None) breaks the line rather than drawing a zero."""
    if not curve:
        return ""
    vals = [v for v in curve if v is not None and v == v]
    top = max(vals) if vals else 0.0
    if top <= 0:
        return ""
    runs, cur = [], []
    for i, v in enumerate(list(curve) + [None]):
        if v is None or v != v:
            if len(cur) >= 2:
                runs.append(cur)
            cur = []
        else:
            cur.append((i + 0.5, 23 - 21.0 * max(v, 0) / top))
    if not runs:
        return ""
    return ('<svg viewBox="0 0 %d 24" preserveAspectRatio="none" width="100%%" '
            'height="24" aria-hidden="true" style="display:block;margin-top:'
            '6px">%s</svg>' % (len(curve), "".join(
                '<polyline points="%s" fill="none" stroke="%s" stroke-width='
                '"1.5" stroke-linejoin="round" stroke-linecap="round" '
                'vector-effect="non-scaling-stroke"/>'
                % (" ".join("%.1f,%.1f" % p for p in run), t["accent"])
                for run in runs)))


def summary(rows, rate, kw_on=None, people_now=None, last_pass_min=None,
            meters_today=None, attendance_h=None, night=None, changed=None,
            curve=None, peak=None, peak_at=None, by_face=False):
    """What the page says, from the campus's graded room rows (dicts):
    {"people", "in_use", "rooms", "waste" [rows], "rs_hour", "hot" [rows],
    "down" [rows], "todo" [(tone, where, what, how)], "health" [(ok, text)]}.

    kw_on: {room: kW} of the units a camera SEES running (live_ac.rows) --
    the only rooms given rupees. A room whose unit no camera reads is "check
    it", never an assumed cost (Shamroze, 12 Nov: unseen is unknown).
    people_now: the campus's head count when the caller has a better one
    (two cameras on one room counted once); else the rooms' sum.
    by_face: attendance_h is since a camera last named a face, the machines'
    export being over (2 Dec): nobody's export is due then.
    curve, peak, peak_at (1 Dec): overview.campus_summary's head count by
    the quarter hour and the day's busiest moment, for the people card."""
    kw_on = kw_on or {}
    # A room in its private hours (the 141 gym, ladies-only 15:00-20:00) is
    # not opened on purpose: neither a fault nor a room to count.
    def shut(r):                      # numpy's bool too; NaN is not private
        v = r.get("private_now")
        return v is not None and v == v and bool(v)
    private = [r for r in rows if r.get("room") and shut(r)]
    rows = [r for r in rows if r.get("room") and not shut(r)]
    occupied = [r for r in rows if r.get("status") == "occupied"]
    people = int(people_now if people_now is not None else
                 sum(_num(r.get("people")) for r in occupied))
    empty_long = [r for r in rows if r.get("level") in ("Red", "Amber")
                  and r.get("has_unit") and r.get("alerts", True)]
    # 1 Dec (Shamroze: "sirf jo AC kameron mein aa rahe hain, unka wasted
    # dikhao"): waste is only a unit a camera SEES running in an empty
    # room; an empty room whose unit no camera reads is one quiet line
    waste = [r for r in empty_long if r.get("ac_state") == "on"]
    unseen = [r for r in empty_long if r.get("ac_state") != "on"]

    def kw(r):
        return _num(kw_on.get(r["room"])) if r.get("ac_state") == "on" else 0.0
    waste.sort(key=lambda r: (LEVEL_ORDER[r["level"]], -kw(r), r["room"]))
    hot = [r for r in rows if r.get("level") == "Cool"]
    down = [r for r in rows if r.get("level") == "Fault"]
    # 3 Dec (Q2): the loop silent past STALE_MIN -- what the cameras last
    # saw is not "now": no "sure", no rupees an hour, no all-answering
    stale = last_pass_min is not None and last_pass_min > STALE_MIN
    rs_hour = 0.0 if stale else sum(kw(r) for r in waste) * float(rate)
    todo = []
    # each item says what the brief asks of a priority (1 Dec): since when,
    # how sure, what it costs where known, and whose job it is
    for r in waste:
        if stale:
            todo.append(("mid", r["room"], "%s, its AC last seen running"
                         % (r.get("headline") or "Empty"),
                         "not sure now: the cameras have not reported for "
                         "%d min · Facilities" % round(last_pass_min)))
            continue
        how = [x for x in (
            ("empty since %s" % _since(r.get("empty_since")))
            if _since(r.get("empty_since")) else "",
            "sure: a camera sees the unit running",
            come_back.WORDS if come_back.done(
                r["room"], r.get("empty_since")) else "",
            ("about %s an hour" % _rs(kw(r) * rate)) if kw(r) else "",
            "Facilities") if x]
        todo.append(("high", r["room"],
                     "%s, its AC seen running — switch it off"
                     % (r.get("headline") or "Empty"), " · ".join(how)))
    for r in hot:
        how = [x for x in (
            ("people since %s" % _since(r.get("occupied_since")))
            if _since(r.get("occupied_since")) else "",
            "the unit read off by a camera", "Facilities") if x]
        todo.append(("mid", r["room"], "%s: %s" % (r.get("headline", ""),
                                                   r.get("sub", "")),
                     " · ".join(how)))
    if meters_today is False:
        todo.append(("mid", "Meters", "Today's meter readings are not in yet",
                     "Energy tab, the form at the top"))
    if attendance_h is not None and attendance_h > 14 and not by_face:
        todo.append(("mid", "Attendance", "the machines' latest punch here is "
                     "%d hours old — HR's export is due; presence waits on "
                     "it" % round(attendance_h), ""))
    if unseen:
        names = ", ".join(r["room"] for r in unseen[:5])
        todo.append(("low", "%d empty room%s" % (
            len(unseen), "" if len(unseen) == 1 else "s"),
            "with a unit no camera reads: %s%s" % (
                names, " ..." if len(unseen) > 5 else ""),
            "not counted as waste — whether the AC is on is not known"))
    if down:
        names = ", ".join(r["room"] for r in down[:6])
        todo.append(("low", "%d room%s" % (len(down),
                                           "" if len(down) == 1 else "s"),
                     "not answering: %s%s" % (names, " ..." if len(down) > 6
                                              else ""), "Camera health tab"))
    health = []
    if last_pass_min is not None:
        health.append((last_pass_min <= STALE_MIN, "cameras read %s"
                       % ("just now" if last_pass_min < 2
                          else "%d min ago" % round(last_pass_min))))
    if stale:
        health.append((False, "rooms not read for %d min"
                       % round(last_pass_min)))
    else:
        # "rooms and places": the street, the lobbies and the plant are
        # looked at too, and are none of the "14 of 40 rooms" beside it
        health.append((not down, "%d of %d rooms and places answering%s"
                       % (len(rows) - len(down), len(rows),
                          (" (%d private now, not opened)" % len(private))
                          if private else "")))
    if meters_today is not None:
        health.append((bool(meters_today), "meters read today"
                       if meters_today else "meters not read today"))
    if attendance_h is not None:
        health.append((attendance_h <= 14 or by_face, "last %s %s" % (
            "face named" if by_face else "punch",
            "%d h ago" % round(attendance_h) if attendance_h >= 1
            else "under an hour ago")))
    if night:
        # people/night_jobs_last.json (the laptop): the night's own work
        from facility_manager import night_failed
        steps = night.get("steps") or []
        bad = [s["step"] for s in night_failed(steps)]
        if night.get("state") == "running":
            health.append((True, "night's work running"))
        elif steps:
            health.append((not bad, "night's work done" if not bad else
                           "night's work: %d of %d steps not done"
                           % (len(bad), len(steps))))
            if bad:
                todo.append(("low", "Last night", "not done: %s"
                             % ", ".join(bad), "people/night_jobs.log on the "
                             "laptop; it runs again tonight"))
    # 1 Dec (Today v2): how fresh the figures are, as a number the headline
    # can trust (not the text of a health chip), and the private rooms
    # 7 Dec (Shamroze: "H me 62/62 ... c/d me b yehi"): the Cameras card
    # counted rooms, 62 on each campus by chance, and read as one campus's
    # figure on both pages -- it counts each room's own cameras now
    def ncam(r):
        n = _num(r.get("cameras"))
        return int(n) if n >= 1 else 1
    # 22 Dec: "10 people in 16 of 62 rooms". The street, the car parks and the
    # plant have cameras too, and the people there are not in this count
    inside = [r for r in rows if r.get("zone") not in OUTSIDE]
    return {"people": people, "rooms": len(rows), "rooms_in": len(inside),
            "in_use": sum(r.get("zone") not in OUTSIDE for r in occupied),
            "cams": sum(ncam(r) for r in rows),
            "cams_down": sum(ncam(r) for r in down),
            "waste": waste, "unseen": unseen, "rs_hour": rs_hour, "hot": hot,
            "down": down, "todo": todo, "health": health,
            "changed": changed or [], "fresh_min": last_pass_min,
            "private": len(private), "curve": curve, "peak": peak,
            "peak_at": peak_at}


def _since(t):
    """A timestamp as its Karachi clock time, '' when there is none."""
    if t is None or t != t:
        return ""
    try:
        return t.tz_convert("Asia/Karachi").strftime("%H:%M")
    except (AttributeError, TypeError, ValueError):
        return ""


def since_yesterday(today, yday, week=None, heat=None):
    """'What changed since yesterday' (the brief, D1.3), from the AC ledger's
    totals today so far and yesterday to the same clock ({"rs",
    "seen_waste_rs"} each) -- and, when given, last week to the same clock:
    [{"key", "label", "today", "yday", "week"}], only lines that have both
    days. 1 Dec (Today v2): dicts, not tuples; page() takes either.
    heat: (today's mean in C, yesterday's): the estimate goes by it, so a
    cooler day is not read as something saved (22 Dec)."""
    out = []
    warm = ("" if not heat or None in heat else
            "; %.0f\u00b0C today, %.0f\u00b0C yesterday" % tuple(heat))
    # "rs" is every unit's estimate, the unseen ones' guessed run time too:
    # said so, and never drawn beside a meter (the energy rule)
    for key, label in (("rs", "AC so far today, all units (an estimate%s)"
                        % warm),
                       ("seen_waste_rs", "AC seen running in empty rooms")):
        a, b = (today or {}).get(key), (yday or {}).get(key)
        if a is not None and b is not None:
            w = (week or {}).get(key)
            out.append({"key": key, "label": label, "today": float(a),
                        "yday": float(b),
                        "week": float(w) if w is not None else None})
    return out


def _changes(changed):
    """since_yesterday's lines as dicts; an old (label, today, yday) tuple
    -- a hosted page that kept the old module -- as a line with no key."""
    out = []
    for c in changed or []:
        if isinstance(c, dict):
            out.append(c)
        else:
            out.append({"key": None, "label": c[0], "today": float(c[1]),
                        "yday": float(c[2]), "week": None})
    return out


DH_DAYS = 10             # the last working days the hours are taken over
# 1 Dec (Today v2): teams are compared only with 5+ people -- a team of
# three or four is nearly a person's own hours (was 3)
DH_MIN_PEOPLE = 5


def _hour(x):
    """A punch as hours past midnight (a datetime, or the hosted copy's
    "ts:<iso>" / an iso string), or None."""
    from datetime import datetime
    if x is None or x != x:
        return None
    if isinstance(x, str):
        try:
            x = datetime.fromisoformat(x[3:] if x.startswith("ts:") else x)
        except ValueError:
            return None
    try:
        return x.hour + x.minute / 60.0
    except AttributeError:
        return None


def _pct(xs, q):
    xs = sorted(xs)
    return xs[min(len(xs) - 1, max(0, int(round(q * (len(xs) - 1)))))]


def _per_hour(xs, days):
    """{hour: people a day} -- how many of `xs` (hours past midnight, over
    `days` days) fall in each clock hour, on an average day."""
    out = {}
    for h in xs:
        out[int(h)] = out.get(int(h), 0) + 1
    return {k: v / float(days or 1) for k, v in sorted(out.items())}


def dept_hours(rows, roster=None, crew=None, days=DH_DAYS,
               least=DH_MIN_PEOPLE, window=None):
    """When each department's office staff come and go, for planning
    maintenance (1 Dec, Shamroze: "creative dept me employee itne bje ata
    ... agar hme kahin maintenance ka kaam krna h to idea hojaega"). From
    the attendance machines' days -- every first IN and every closed day's
    last OUT over the last `days` working days, pooled per department --
    the workforce left out (`crew(designation)` true). Counts and clock
    times only, never a person.

    {"campus": dict, "depts": [dict]} -- each {"name", "people", "first"
    (the earliest tenth arrive by), "typical" (half in by), "most_in" (80%
    in by), "leave_from" (a fifth gone by), "most_gone" (90% gone by),
    "samples"} -- departments by typical arrival; None without data.
    18 Dec (Shamroze: "itne baje itne log aaye, itne baje itne log gaye
    ... average"): each also has "arrive" and "leave" -- {hour: people on
    an average working day} -- and "days".
    window=(from, to) hours: only days begun inside it count (the
    workforce's day shift); the others are counted in "off_share"."""
    roster = roster or {}
    per_day = {}
    for r in rows or []:
        for d, s in (r.get("days") or {}).items():
            if _hour((s or {}).get("first_in")) is not None:
                per_day[d] = per_day.get(d, 0) + 1
    if not per_day:
        return None
    peak = max(per_day.values())
    work = sorted(d for d, n in per_day.items() if n >= peak / 3.0)[-days:]
    pools = {}

    def add(name, eid, s):
        p = pools.setdefault(name, {"ins": [], "outs": [], "who": set(),
                                    "off": 0})
        h_in = _hour(s.get("first_in"))
        if window and not window[0] <= h_in < window[1]:
            p["off"] += 1                       # a night shift, say
            return
        p["ins"].append(h_in)
        p["who"].add(eid)
        h_out = _hour(s.get("last_out"))
        if s.get("closed", True) and h_out is not None and h_out > h_in:
            p["outs"].append(h_out)
    for r in rows or []:
        who = roster.get(r.get("eid")) or r
        if crew is not None and crew(who.get("designation")):
            continue
        dept = who.get("department") or "Department not listed"
        for d in work:
            s = (r.get("days") or {}).get(d) or {}
            if _hour(s.get("first_in")) is None:
                continue
            add(dept, r.get("eid"), s)
            add("", r.get("eid"), s)

    def sums(name, p):
        if not p["ins"]:
            return None
        outs = p["outs"]
        return {"name": name, "people": len(p["who"]),
                "first": _pct(p["ins"], 0.10), "typical": _pct(p["ins"], 0.5),
                "most_in": _pct(p["ins"], 0.80),
                "leave_from": _pct(outs, 0.20) if outs else None,
                "most_gone": _pct(outs, 0.90) if outs else None,
                "samples": len(p["ins"]),
                "arrive": _per_hour(p["ins"], len(work)),
                "leave": _per_hour(outs, len(work)), "days": len(work),
                "off_share": p.get("off", 0) / float(
                    p.get("off", 0) + len(p["ins"]))}
    whole = sums("", pools.pop("", {"ins": []}))
    depts = [sums(n, p) for n, p in pools.items() if len(p["who"]) >= least]
    depts = sorted((d for d in depts if d), key=lambda d: (d["typical"],
                                                            d["name"]))
    return {"campus": whole, "depts": depts, "days": len(work),
            "last": work[-1] if work else None} if whole else None


def arrivals(rows, roster=None, crew=None, days=DH_DAYS):
    """Who comes when, for the front door (17 Dec night, Shamroze: "kaunsa
    staff kitne baje aata hai ... AC kab kholne ... safai wale, office boy
    ... phir har department"): dept_hours' office staff, plus the workforce
    by its group (crew(designation) -> "Janitorial", "Office boys", ...),
    a group only with 3+ people. Clock times and counts only.

    {"office": dept_hours(...) or None, "crew": [group dicts, earliest
    first]}; None without any data."""
    office = dept_hours(rows, roster, crew, days)
    groups = []
    if crew is not None:
        roster = roster or {}
        mine = {}
        for r in rows or []:
            who = roster.get(r.get("eid")) or r
            g = crew(who.get("designation"))
            if g:
                mine[r.get("eid")] = {"department": g}
        # 18 Dec: the day shift only (a day begun 05:00-15:00); office
        # boys and technicians at 141 read "in shifts" when night shifts
        # were pooled in
        got = dept_hours([r for r in rows or [] if r.get("eid") in mine],
                         mine, None, days, least=3, window=(5, 15))
        groups = (got or {}).get("depts") or []
    if not office and not groups:
        return None
    return {"office": office, "crew": groups}


def headcount(rows, floor_of, order=None):
    """Who is on each floor now, for an emergency (3 Dec: beyond Envoy's
    roll call, which needs everybody to check in on an app). From the
    cameras' latest pass: per floor the people counted, the rooms they are
    in, and the rooms not answering -- whose people are not in the figure.
    Rooms in their private hours count as not answering. Counts only.

    rows: the page's rooms (status, people, private_now, ...);
    floor_of(row) -> the floor's name. [(floor, people, rooms_with_people,
    rooms_not_answering)] in `order` (then by name)."""
    floors = {}
    for r in rows or []:
        f = floor_of(r) or "Other"
        x = floors.setdefault(f, [0, 0, 0])
        status = r.get("status")
        if r.get("private_now") or status not in ("occupied", "empty"):
            x[2] += 1
            continue
        n = _num(r.get("people"), 0.0) if status == "occupied" else 0.0
        if status == "occupied" and n < 1:
            n = 1.0
        if n:
            x[0] += int(n)
            x[1] += 1
    rank = {f: i for i, f in enumerate(order or [])}
    return [(f, a, b, c) for f, (a, b, c) in sorted(
        floors.items(), key=lambda kv: (rank.get(kv[0], 99), kv[0]))]


def headcount_html(mode, counts, age_min=None, outside=None):
    """The headcount as a small table, the pass's age said first.
    `outside` (9 Dec): people the cameras see outside the building (car
    park, gate, street) -- said under the table, never in its total."""
    if not counts:
        return ""
    t = _t(mode)
    total = sum(c[1] for c in counts)
    dark = sum(c[3] for c in counts)
    rows = "".join(
        '<tr><td style="padding:4px 8px">%s</td><td style="padding:4px 8px;'
        'text-align:right;font-weight:700">%d</td><td style="padding:4px 8px;'
        'color:%s">%s</td></tr>'
        % (esc(f), p, t["muted"],
           ("%d room%s with people" % (b, "" if b == 1 else "s"))
           + (" &middot; %d not answering" % c if c else ""))
        for f, p, b, c in counts)
    when = ("the cameras' last pass, %d min ago" % round(age_min)
            if age_min is not None else "the cameras' last pass")
    return _card(t, '<div style="font-weight:700;margin-bottom:4px">Floor by '
                    'floor, now: %d people</div><div style="font-size:12px;'
                    'color:%s;margin-bottom:6px">From %s. %s</div><table style='
                    '"border-collapse:collapse;width:100%%;font-size:14px">%s'
                    '</table>%s'
                 % (total, t["muted"], when,
                    ("%d rooms not answering: their people are not in it."
                     % dark) if dark else "Every room answered.", rows,
                    ('<div style="font-size:12px;color:%s;margin-top:6px">'
                     'Outside the building (car park, gate, street): %d, not '
                     'in the total.</div>' % (t["muted"], outside))
                    if outside else ""))


TANK_BADGE = {"ok": ("good", "Good level"), "low": ("crit", "Low water"),
              "full": ("warn", "Tank full: pump off"),
              "no_echo": ("warn", "Probe not reading"),
              "offline": ("info", "No signal")}


def tank_html(mode, c):
    """The water tank (9 Dec): water_tank.card's dict as one card -- the
    level, litres where the tank's size is known, which way it is going,
    and how fresh the reading is."""
    if not c:
        return ""
    t = _t(mode)
    if c["state"] == "offline" and c.get("seen_min") is None:
        # 21 Dec ("over crowded"): a board never heard from is one quiet
        # line, not a big card of dashes
        return ('<div style="margin-top:12px;font-size:12.5px;color:%s">'
                '\U0001F4A7 %s: no reading yet; %s.</div>'
                % (t["muted"], esc(c["name"]), esc(c["why_offline"])))
    kind, word = TANK_BADGE.get(c["state"], ("info", c["state"]))
    pct = c["pct"]
    big = ("%d%%" % pct) if pct is not None else "--"
    litres = ""
    if c.get("litres") is not None:
        litres = (' <span style="color:%s;font-size:14px">about %s of %s '
                  'litres</span>' % (t["muted"], format(c["litres"], ","),
                                     format(int(c["cap"]), ",")))
    if c["state"] == "offline":
        fresh = ("Last reading %d min ago; %s." % (round(c["seen_min"]),
                                                    c["why_offline"])
                 if c.get("seen_min") is not None else
                 "No reading yet; %s." % c["why_offline"])
    else:
        fresh = ("Read just now." if (c.get("seen_min") or 0) < 1 else
                 "Read %d min ago." % round(c["seen_min"]))
    trend = ('<div style="margin-top:4px">%s</div>' % esc(c["trend"])
             if c.get("trend") and c["state"] != "offline" else "")
    bar = _meter(t, pct, 100, "Tank %s full" % big) if pct is not None else ""
    return _card(t, '<div style="display:flex;justify-content:space-between;'
                    'align-items:center;gap:8px;flex-wrap:wrap"><span style='
                    '"font-weight:700">\U0001F4A7 %s</span>%s</div><div style='
                    '"font-size:30px;font-weight:700;line-height:1.2;margin-top:'
                    '6px">%s%s</div>%s%s<div style="font-size:12px;color:%s;'
                    'margin-top:6px">%s</div>'
                 % (esc(c["name"]), _badge(t, kind, word), big, litres, bar,
                    trend, t["muted"], esc(fresh)))


WEEKDAYS = ("Mon", "Tue", "Wed", "Thu", "Fri")


def dept_weekdays(rows, roster=None, crew=None, days=20, least=DH_MIN_PEOPLE,
                  in_by=11.0):
    """Envoy's attendance analytics, teams only (3 Dec, "envoy se uper").
    From the attendance machines' days over the last `days` working days:
    per department of `least`+ office staff (the workforce left out), the
    share of its people in on each weekday, the usual days a week, and the
    share of days in by `in_by` (11:00, the flexible-hours line). Counts and
    shares only, never a person; a day the export did not cover is not in
    it, and a day with under a third of the busiest day's people (a holiday)
    is left out.

    {"days", "weeks", "campus": row, "depts": [row]}, a row being {"name",
    "people", "by_day": [5 shares or None], "days_week", "in_by"}; None
    without data."""
    import datetime as _dt
    roster = roster or {}
    per_day = {}
    for r in rows or []:
        for d, s in (r.get("days") or {}).items():
            if _hour((s or {}).get("first_in")) is not None:
                per_day[d] = per_day.get(d, 0) + 1
    if not per_day:
        return None
    peak = max(per_day.values())

    def weekday(d):
        try:
            return _dt.date.fromisoformat(str(d)[:10]).weekday()
        except ValueError:
            return 9
    work = [d for d in sorted(d for d, n in per_day.items() if n >= peak / 3.0)
            if weekday(d) < 5][-days:]
    if not work:
        return None
    pools = {}

    def add(name, eid, d, h):
        p = pools.setdefault(name, {"who": {}, "days": {}, "early": 0,
                                    "seen": 0})
        p["who"][eid] = p["who"].get(eid, 0) + 1
        p["days"][d] = p["days"].get(d, 0) + 1
        p["seen"] += 1
        p["early"] += 1 if h <= in_by else 0
    for r in rows or []:
        who = roster.get(r.get("eid")) or r
        if crew is not None and crew(who.get("designation")):
            continue
        dept = who.get("department") or "Department not listed"
        for d in work:
            h = _hour(((r.get("days") or {}).get(d) or {}).get("first_in"))
            if h is None:
                continue
            add(dept, r.get("eid"), d, h)
            add("", r.get("eid"), d, h)
    weeks = len(work) / 5.0

    def row(name, p):
        n = len(p["who"])
        if not n:
            return None
        by_day = []
        for k in range(5):
            mine = [d for d in work if weekday(d) == k]
            by_day.append(sum(p["days"].get(d, 0) for d in mine)
                          / float(n * len(mine)) if mine else None)
        per_week = sorted(v / weeks for v in p["who"].values())
        return {"name": name, "people": n, "by_day": by_day,
                "days_week": per_week[len(per_week) // 2],
                "in_by": p["early"] / float(p["seen"]) if p["seen"] else None}
    whole = row("", pools.pop("", {"who": {}}))
    depts = [row(n, p) for n, p in pools.items() if len(p["who"]) >= least]
    depts = sorted((d for d in depts if d), key=lambda d: d["name"])
    return {"days": len(work), "weeks": weeks, "campus": whole,
            "depts": depts} if whole else None


def _clock(h, step=None, up=False):
    """10.25 -> '10:15'; rounded down (or up) to `step` minutes."""
    if h is None:
        return "&ndash;"
    m = int(round(h * 60))
    if step:
        m = (m + step - 1) // step * step if up else m // step * step
    m %= 24 * 60
    return "%d:%02d" % (m // 60, m % 60)


def hours_html(mode, dh, campus):
    """The maintenance-planning table: the campus first, then each
    department -- the quiet window round them (before the first tenth,
    after 90% are gone), then arrive, most in, start leaving, most gone."""
    if not dh:
        return ""
    t = _t(mode)
    muted, line, line2 = t["muted"], t["line"], t["line2"]
    # 1 Dec (Today v2): arriving, at work and leaving in the house's
    # colours, said in words in the legend (was "Blue ... amber ...")
    arrive, work, leave = t["accent"], t["wash"], t["warn"][0]
    lo, hi = 6.0, 24.0

    def x(h):
        return 100.0 * (min(max(h, lo), hi) - lo) / (hi - lo)

    def bar(d):
        # in from first to most_in (solid), at work to leave_from, leaving
        # to most_gone (solid)
        segs = []
        if d["leave_from"] is not None and d["leave_from"] > d["most_in"]:
            segs.append((d["most_in"], d["leave_from"], work))
        segs.append((d["first"], d["most_in"], arrive))
        if d["leave_from"] is not None and d["most_gone"] is not None:
            segs.append((d["leave_from"], d["most_gone"], leave))
        return ('<div style="position:relative;height:10px;border-radius:5px;'
                'background:%s">%s</div>' % (line2, "".join(
                    '<i style="position:absolute;left:%.1f%%;width:%.1f%%;'
                    'top:0;bottom:0;border-radius:5px;background:%s"></i>'
                    % (x(a), max(0.8, x(b) - x(a)), c) for a, b, c in segs)))

    def row(d, label, strong=False):
        quiet = "before %s%s" % (
            _clock(d["first"], 15),
            (", after %s" % _clock(d["most_gone"], 15, up=True))
            if d["most_gone"] is not None else "")
        # 1 Dec: the quiet window second, so a phone shows it without the
        # table's own sideways scroll
        return (
            '<tr style="border-top:1px solid %s%s"><td style="padding:8px 8px '
            '8px 0;white-space:normal;min-width:88px">%s<div style="font-size:'
            '12px;font-weight:400;color:%s">%d people</div></td><td style="'
            'padding:8px 10px 8px 0;white-space:normal;min-width:96px;font-'
            'weight:600;color:%s">%s</td><td>%s</td><td>%s</td><td>%s</td><td>'
            '%s</td><td style="min-width:120px;padding:0 10px">%s</td></tr>' % (
                line, ";font-weight:700" if strong else "", label, muted,
                d["people"], t["t1"], quiet, _clock(d["typical"], 5),
                _clock(d["most_in"], 5), _clock(d["leave_from"], 5),
                _clock(d["most_gone"], 5), bar(d)))
    ticks = "".join('<span style="position:absolute;left:%.1f%%;transform:'
                    'translateX(-50%%)">%d</span>' % (x(h), h)
                    for h in range(8, 24, 4))
    head = ('<tr style="color:%s;font-size:12px;text-align:left"><th style="'
            'font-weight:600;padding:0 8px 4px 0">Department</th><th style="'
            'font-weight:600;padding:0 10px 4px 0;white-space:normal">Quiet for '
            'maintenance</th><th style="font-weight:600">Half in by</th><th '
            'style="font-weight:600">80%% in by</th><th style="font-weight:600">'
            'Leaving from</th><th style="font-weight:600">90%% gone by</th><th '
            'style="padding:0 10px"><div style="position:relative;height:14px">'
            '%s</div></th></tr>' % (muted, ticks))
    body = row(dh["campus"], "Whole campus", True) + "".join(
        row(d, esc(d["name"])) for d in dh["depts"])

    def swatch(colour, word, under=None):
        # "at work" is a wash over the bar's track: drawn the same here
        fill = ("linear-gradient(%s,%s),%s" % (colour, colour, under)
                if under else colour)
        return ('<span style="display:inline-flex;align-items:center;gap:5px;'
                'margin-right:12px;min-width:0"><i style="display:inline-block;'
                'flex:0 0 10px;width:10px;height:10px;border-radius:2px;'
                'background:%s"></i>%s</span>' % (fill, word))
    legend = ('<div style="display:flex;flex-wrap:wrap;gap:4px 0;font-size:'
              '12px;color:%s;margin:0 0 8px">%s%s%s</div>'
              % (muted, swatch(arrive, "arriving"),
                 swatch(work, "at work", line2), swatch(leave, "leaving")))
    return _card(t, (
        '<div style="font-size:16px;font-weight:700">When each team is in '
        '&middot; for planning maintenance at %s</div><div style="font-size:'
        '12px;color:%s;margin:2px 0 8px">Office staff, by the attendance '
        'machines over the last %d working days. Workforce staff are not in '
        'it, and teams under %d people are left out. Quiet: before the first '
        'tenth arrive, after nine in ten have gone &mdash; a usual day, not a '
        'promise.</div>%s<div style="overflow-x:auto"><table style="width:'
        '100%%;border-collapse:collapse;font-size:13px;white-space:nowrap">'
        '%s%s</table></div>' % (esc(campus), muted, dh["days"], DH_MIN_PEOPLE,
                                legend, head, body)),
        pad="12px 16px", extra=";margin-top:12px")


def power(meters, day=None, cycle=None, months=None, ac=None, solar=None):
    """The electricity card's figures (1 Dec, Shamroze: "in 2 floors ne
    itni bijli chalai ... expected units itne, previous itne, 2024 aur 25
    me is mahine ke kitne"), from what the Energy page already works out:

      meters  [(code, label)]
      day     (label, {code: units}) -- the last whole day the readings give
      cycle   energy_view.cycle_estimate's dict (this bill so far/expected)
      months  [(label, {code: units})] -- the last bill, the same month a
              year and two years before (energy_view.month_bills)
      ac      {code: (kWh, units ran, rooms)} -- the AC ledger, that day
      solar   the panels' kWh that day, or None

    {"cols": [heading], "rows": [(label, [cells]), ...], "total": ...} --
    cells are numbers or None; None without meters. 1 Dec (Today v2), for
    "are we on track this bill?": "bars" [(label, total, "expected" |
    "bill")], "left_out" (months a meter's bill is missing from) and
    "pace" ({"units", "rs", "span", "vs"} or None)."""
    if not meters:
        return None
    cols, getters = [], []
    if day:
        cols.append("Used %s" % day[0])
        getters.append(lambda c: (day[1] or {}).get(c))
    if ac:
        cols.append("of it AC a camera reads")
        getters.append(lambda c: (ac.get(c) or (None,))[0])
    expected = None
    if cycle:
        cols.append("This bill so far")
        getters.append(lambda c: ((cycle["meters"].get(c) or {}).get("so_far",
                                                                    0.0)
                                  + (cycle["meters"].get(c) or {}).get(
                                      "before", 0.0))
                       if c in cycle["meters"] else None)
        expected = len(cols)
        cols.append("This bill, expected")
        getters.append(lambda c: (cycle["meters"].get(c) or {}).get("units"))
    first_month = len(cols)
    for label, got in months or []:
        cols.append(label)
        getters.append(lambda c, got=got: (got or {}).get(c))
    rows = [(lab, [g(code) for g in getters]) for code, lab in meters]
    total = []
    for i in range(len(cols)):
        vals = [r[1][i] for r in rows]
        total.append(sum(vals) if all(v is not None for v in vals) else None)
    rs = cycle.get("rs") if cycle and cycle.get("rated") else None
    # K-Electric's own name for it (23 Dec): the past bills beside it are
    # called by the month they were read in
    span = ("%s to %s, the %s bill" % (
        cycle["start"].strftime("%d %b"), cycle["end"].strftime("%d %b"),
        (cycle["end"] - timedelta(days=1)).strftime("%b %Y"))) if cycle else ""
    # bars and the pace only from whole totals: a month with a meter's bill
    # missing is named, never drawn short
    bars, left_out = [], []
    if expected is not None and total[expected] is not None:
        bars.append((cols[expected], total[expected], "expected"))
    for i in range(first_month, len(cols)):
        if total[i] is None:
            left_out.append(cols[i])
        else:
            bars.append((cols[i], total[i], "bill"))
    pace = None
    if expected is not None and total[expected] is not None:
        pace = {"units": total[expected], "rs": rs, "span": span,
                "vs": [(lab, v) for lab, v, kind in bars if kind == "bill"]}
    return {"cols": cols, "rows": rows, "total": total, "solar": solar,
            "rs": rs, "span": span, "codes": list(meters),
            "ac_units": sum(v[1] for v in (ac or {}).values()) if ac else None,
            "bars": bars, "left_out": left_out, "pace": pace}


SHORT = {"First floor + cafe": "1st floor + cafe",
         "Ground floor + basement": "Ground + basement"}


def _hbars(t, bars, left_out, meters):
    """This bill's expected units against past bills, as horizontal bars
    from the same totals as the table (1 Dec). Never an AC bar: the AC is
    measured kWh of the units a camera reads, not a share of a meter."""
    if len(bars) < 2:
        return ""
    top = max(v for _, v, _ in bars) or 1.0
    muted = t["muted"]
    out = ""
    for lab, v, kind in bars:
        w = 100.0 * max(v, 0.0) / top
        if kind == "expected":
            # not a bill yet: an outline, dashed
            rect = ('<rect x=".5" y=".5" width="%.1f" height="9" rx="2" '
                    'fill="%s" stroke="%s" stroke-width="1" stroke-dasharray='
                    '"3 2" vector-effect="non-scaling-stroke"/>'
                    % (max(w - 1.0, 0.0), t["wash"], t["accent"]))
        else:
            rect = ('<rect width="%.1f" height="10" rx="2" fill="%s"/>'
                    % (w, muted))
        out += ('<div style="display:flex;align-items:center;gap:8px;margin-top:'
                '6px;min-width:0"><span style="flex:0 0 38%%;font-size:12px;'
                'line-height:1.3;white-space:normal;min-width:0">%s</span><svg '
                'viewBox="0 0 100 10" preserveAspectRatio="none" height="10" '
                'role="img" aria-label="%s" style="flex:1 1 auto;min-width:0;'
                'height:10px;display:block">%s</svg><span style="flex:0 0 auto;'
                'font-size:12px;text-align:right;font-variant-numeric:tabular-'
                'nums;min-width:0">%s</span></div>'
                % (esc(lab), esc("%s: %s units" % (lab, _n(v))), rect, _n(v)))
    head = {1: "The meter, units", 2: "Both meters, units"}.get(
        meters, "All %d meters, units" % meters)
    gone = ('<div style="font-size:12px;color:%s;margin-top:6px">%s not drawn: '
            'a meter&#39;s bill is missing</div>'
            % (muted, esc(", ".join(left_out)))) if left_out else ""
    return ('<div style="font-size:12px;color:%s;margin-top:12px">%s</div>%s%s'
            % (muted, head, out, gone))


def power_html(mode, p, campus):
    """The electricity card: is this bill on pace (in words and as bars),
    then a small table, meters across, figures down."""
    if not p or not p["cols"]:
        return ""
    t = _t(mode)
    muted, line = t["muted"], t["line"]
    # what down, the meters across: three narrow columns fit a phone (1 Dec
    # audit: meters down and seven figures across hid five on a phone)
    short = [SHORT.get(lab, lab) for lab, _ in p["rows"]] + ["Total"]
    th = "".join('<th style="padding:6px 8px;text-align:right;font-weight:'
                 '600;color:%s;white-space:normal;line-height:1.25">%s</th>'
                 % (muted, esc(c)) for c in short)
    body = ""
    for i, what in enumerate(p["cols"]):
        vals = [r[1][i] for r in p["rows"]] + [p["total"][i]]
        # a row of single units with its tenth: 1.4 and 2.2 are 3.6, where
        # "1 | 2 | 4" did not add up (23 Dec)
        small = all(v is None or v != v or abs(v) < 10 for v in vals)
        body += ('<tr style="border-top:1px solid %s"><td style="padding:7px '
                 '8px 7px 0;white-space:normal">%s</td>%s</tr>' % (
                     line, esc(what), "".join(
                         '<td style="padding:7px 8px;text-align:right;font-'
                         'variant-numeric:tabular-nums;%s">%s</td>'
                         % ("font-weight:700" if j == len(vals) - 1 else "",
                            "%.1f" % v if small and v is not None and v == v
                            else _n(v)) for j, v in enumerate(vals))))
    pace = p.get("pace")
    block = ""
    if pace:
        # 1 Dec (Today v2): the bill's pace above the numbers, against the
        # last bill and the same month a year ago -- the bill said once
        block = (
            '<div style="margin:12px 0 2px"><div style="font-size:clamp(26px,'
            '6.5vw,32px);font-weight:700;line-height:1.15;font-variant-numeric:'
            'tabular-nums">%s units</div><div style="font-size:13px;color:%s">'
            'this bill on pace (%s)%s</div>%s%s</div>' % (
                _n(pace["units"]), muted, esc(pace.get("span") or ""),
                (" &middot; about %s" % _rs(pace["rs"])) if pace.get("rs")
                else "", "".join(
                    '<div style="font-size:13px;margin-top:2px">%s</div>'
                    % _delta(t, pace["units"], v, lab, fmt=_n, floor=1.0)
                    for lab, v in pace.get("vs") or []),
                ('<div style="font-size:12px;color:%s;margin-top:2px">meter '
                 'units, after the solar panels</div>' % muted)
                if p.get("solar") is not None else ""))
    notes = []
    if p.get("solar") is not None:
        notes.append("Solar made that day: <b>%s kWh</b> (behind the ground "
                     "floor meter, so its units are after the panels)"
                     % _n(p["solar"]))
    if p.get("rs") and not pace:
        notes.append("This bill (%s) expected about <b>%s</b>, each meter "
                     "at its own last bills' rate" % (esc(p["span"]),
                                                       _rs(p["rs"])))
    # 14 Dec (Shamroze: "apna estimate ... actual bill wo bhi likh dena"):
    # the latest bill beside what our own readings add up to over its dates
    for c in p.get("bill_check") or []:
        lab = dict((code, SHORT.get(l, l)) for code, l in p.get("codes") or []
                   ).get(c["meter"], c["meter"])
        d = c["est_units"] - c["bill_units"]
        notes.append(
            "Last bill, %s (%s to %s): <b>%s units, %s</b> &middot; our readings "
            "for those days: %s units (%s%s%%)" % (
                esc(lab), c["start"].strftime("%d %b"),
                c["end"].strftime("%d %b"), _n(c["bill_units"]),
                _rs(c["bill_rs"]), _n(c["est_units"]), "+" if d >= 0 else "−",
                ("%.1f" % abs(100 * d / c["bill_units"]))
                if c["bill_units"] else "0"))
    if p.get("ac_units"):
        notes.append("AC: the %d unit%s a camera reads, between the same two "
                     "readings, minute by minute at their rated kW. Units no "
                     "camera reads are not in this column."
                     % (p["ac_units"], "" if p["ac_units"] == 1 else "s"))
    # 21 Dec (Shamroze: "project bht over crowded ... data bht hy"): the
    # pace and the bars say it; the meter-by-meter table and its notes wait
    # behind one tap (open by itself only when there is no pace to show)
    return _card(t, (
        '<div style="font-size:16px;font-weight:700">Electricity &middot; %s'
        '</div><div style="font-size:12px;color:%s">units (kWh), from your '
        'meter readings and the bills</div>%s%s<details%s style="margin-top:'
        '10px"><summary style="cursor:pointer;font-size:13px;font-weight:600;'
        'color:%s">Meter by meter</summary><div style="overflow-x:auto;'
        'margin-top:8px"><table style="width:100%%;border-collapse:collapse;'
        'font-size:13px;white-space:nowrap"><tr style="background:%s"><th '
        'style="padding:6px 8px 6px 0;text-align:left;font-weight:600;color:'
        '%s">Units</th>%s</tr>%s</table></div><div style="font-size:12px;'
        'color:%s;margin-top:8px;line-height:1.55">%s</div></details>' % (
            esc(campus), muted, block,
            _hbars(t, p.get("bars") or [], p.get("left_out") or [],
                   len(p["rows"])),
            "" if pace else " open", t["accent"],
            t["s2"], muted, th, body, muted, "<br>".join(notes))),
        pad="12px 16px", extra=";margin-top:12px")


# 1 Dec (Today v2): a todo's tone as a status, and as a word and a shape
TONE = {"high": "crit", "mid": "warn", "low": "info"}
SEV = {"high": ("crit", "Act now"), "mid": ("warn", "Today"),
       "low": ("info", "To know")}
WORD = {"crit": "Act now", "warn": "Keep an eye", "good": "All clear"}
STALE_MIN = 15           # cameras older than this: the figures may be behind


def _pl(n, one, many=None):
    return "%d %s" % (n, one if n == 1 else (many or one + "s"))


def headline(s):
    """The CEO's read in one sentence (1 Dec, Today v2): (kind, word,
    sentence) -- kind 'crit' when a camera sees an AC cooling an empty
    room, 'warn' for people with the AC read off, a camera not answering,
    old figures or nothing read, else 'good'. Built only from summary()'s
    own lists, so it never disagrees with the cards or Do now; an unseen
    AC never changes it (unknown is neutral). HTML: room names escaped."""
    waste = s.get("waste") or []
    hot = s.get("hot") or []
    down = s.get("down") or []
    rooms = int(s.get("rooms") or 0)
    fresh = s.get("fresh_min")
    stale = fresh is not None and fresh > STALE_MIN
    # silent cameras: what they last saw is at most a warning (3 Dec, Q2)
    kind = ("crit" if waste and not stale else
            "warn" if waste or hot or down or stale or not rooms else "good")
    word = WORD[kind]
    if not rooms:
        return kind, word, "No room has been read yet."
    issues = []
    if waste:
        more = len(waste) - 1
        issues.append("%s %s &mdash; %s%s%s" % (
            _pl(len(waste), "room"),
            "last seen cooling nobody" if stale else "cooling nobody right now",
            esc(waste[0]["room"]), (" and %d more" % more) if more else "",
            (", about %s an hour" % _rs(s["rs_hour"]))
            if s.get("rs_hour") and not stale else ""))
    if hot:
        issues.append("%s with people in and the AC read off"
                      % _pl(len(hot), "room"))
    if down:
        issues.append("%s not answering" % _pl(
            int(s.get("cams_down") or len(down)), "camera"))
    people = int(s.get("people") or 0)
    # the same rooms with somebody in and with nobody (24 Dec: "40 rooms" by
    # day and "61" at night, the walks and the garden among them)
    inside = _pl(int(s.get("rooms_in") or rooms), "room")
    who = ("%s in %d of %s" % (_pl(people, "person", "people"),
                               int(s.get("in_use") or 0), inside)
           if people else "nobody in any of %s" % inside)
    lead = ("Cameras last read %d min ago: figures may be behind. "
            % round(fresh)) if stale else ""
    if issues:
        rest = "; ".join(issues[:2]) + ". " + who[0].upper() + who[1:] + "."
    else:
        # the badge above already says "All clear": the sentence says why
        rest = who[0].upper() + who[1:] + "; no AC seen cooling an empty room."
    return kind, word, lead + rest


# 9 Dec (Shamroze: "UI/UX ... international level"): each KPI card carries
# a small line icon in a tinted circle -- drawn here, stroke only, so it
# takes the card's colours in both themes; decoration, hidden from readers
_KPI_ICON = {
    "ac": ('<path d="M12 3v18M4.2 7.5l15.6 9M4.2 16.5l15.6-9"/><path d="M9.5'
           ' 4.5 12 6.5l2.5-2M9.5 19.5 12 17.5l2.5 2"/>'),
    "people": ('<circle cx="9" cy="8.5" r="3.2"/><path d="M3 19.5c.7-3.3 3-5.1'
               ' 6-5.1s5.3 1.8 6 5.1"/><circle cx="17" cy="9.3" r="2.5"/><path'
               ' d="M16.2 14.3c2.5.2 4.2 1.9 4.8 4.9"/>'),
    "heat": ('<path d="M10 14.6V5.2a2 2 0 1 1 4 0v9.4a4 4 0 1 1-4 0z"/><path'
             ' d="M12 9.5v6.5"/>'),
    "camera": ('<rect x="2.5" y="7" width="13" height="10" rx="2.2"/><path'
               ' d="M15.5 10.6 21 7.6v8.8l-5.5-3"/>'),
}


def _kpi_icon(t, kind, tone="info"):
    fg, wash = t[tone]
    return ('<span aria-hidden="true" style="flex:0 0 34px;width:34px;'
            'height:34px;border-radius:11px;background:%s;display:inline-flex;'
            'align-items:center;justify-content:center"><svg viewBox="0 0 24 '
            '24" width="19" height="19" fill="none" stroke="%s" stroke-width='
            '"1.8" stroke-linecap="round" stroke-linejoin="round">%s</svg>'
            '</span>' % (wash, fg, _KPI_ICON[kind]))


def _kpi(t, label, value, parts, icon=None, tone="info"):
    """One KPI card: the label (and its icon), the figure, then its lines."""
    head = ('<div style="font-size:12.5px;font-weight:600;color:%s;min-width:0;'
            'flex:1">%s</div>' % (t["muted"], esc(label)))
    if icon:
        head = ('<div style="display:flex;align-items:flex-start;gap:8px;'
                'min-width:0">%s%s</div>' % (head, _kpi_icon(t, icon, tone)))
    return _card(t, (
        '<div style="display:flex;flex-direction:column;gap:4px;min-width:0">'
        '%s<div style="font-size:clamp(30px,7.4vw,38px);font-weight:750;'
        'line-height:1.05;letter-spacing:-.02em;font-variant-numeric:'
        'tabular-nums;color:%s;min-width:0">%s</div>%s</div>'
        % (head, t["t1"], esc(value), "".join(x for x in parts if x))),
        pad="15px 16px", extra=";border-radius:18px")


def _hero(t, kind, inner):
    """Today's opening card (9 Dec): the status's own wash fading into the
    card, a large faint status mark at its corner, the sentence inside."""
    fg, wash = t[kind]
    mark = ('<svg viewBox="0 0 16 16" aria-hidden="true" focusable="false" '
            'style="position:absolute;right:-14px;top:-14px;width:118px;'
            'height:118px;opacity:.08">%s</svg>'
            % (_GLYPH[kind] % {"fg": fg, "bg": t["s1"]}))
    return ('<div style="position:relative;overflow:hidden;border-radius:22px;'
            'padding:16px 18px 14px;margin:2px 0 14px;border:1px solid %s;'
            'background:linear-gradient(140deg,%s 0%%,%s 62%%);box-shadow:%s;'
            'min-width:0">%s<div style="position:relative;min-width:0">%s'
            '</div></div>' % (t["line"], wash, t["s1"], t["shadow"], mark,
                              inner))


def _sub(t, html, muted=True):
    return ('<div style="font-size:12px;color:%s;min-width:0">%s</div>'
            % (t["muted"] if muted else t["t1"], html)) if html else ""


def _pill(t, kind, text):
    return '<div style="min-width:0;margin-top:2px">%s</div>' % _badge(
        t, kind, text)


def view_html(t, b64, at):
    """21 Dec (Shamroze: "view ... to verify", "phone par bhi (blur)"):
    under an act-now room, its blurred camera picture one tap away
    (ac_view.py; blurred on the laptop before it is kept or sent)."""
    return (
        '<details style="margin-top:6px;min-width:0"><summary style="cursor:'
        'pointer;font-size:13px;font-weight:600;color:%s">View camera '
        '(blurred) &middot; %s</summary><img src="data:image/jpeg;base64,%s"'
        ' alt="The room\'s camera at %s, people blurred, the running unit '
        'boxed" style="display:block;width:100%%;max-width:720px;height:auto;'
        'border-radius:10px;margin-top:8px"><div style="font-size:12px;'
        'color:%s;margin-top:4px">The camera\'s picture at %s, people '
        'blurred. The box is the unit read running.</div></details>' % (
            t["accent"], esc(at), b64, esc(at), t["muted"], esc(at)))


def page(mode, s, campus, when, views=None):
    """The page: the headline, the data's health, four figures, since
    yesterday, what to do now."""
    t = _t(mode)
    muted, line = t["muted"], t["line"]
    kind, word, sentence = headline(s)
    top = ('<div style="font-size:12px;font-weight:600;letter-spacing:.02em;'
           'color:%s;margin:0 0 8px">Today at %s &middot; %s</div>%s<div style'
           '="font-size:clamp(21px,5.6vw,28px);font-weight:750;line-height:'
           '1.22;letter-spacing:-.018em;overflow-wrap:anywhere;margin:10px 0 '
           '12px;color:%s">%s</div>' % (
               muted, esc(campus), esc(when), _badge(t, kind, word), t["t1"],
               sentence))
    chips = ('<div style="display:flex;flex-wrap:wrap;gap:6px;margin:0">'
             '%s</div>' % "".join(_badge(t, "good" if ok else "warn", txt)
                                  for ok, txt in s["health"]))
    # 9 Dec: the sentence and the data's health as one opening card
    top, chips = _hero(t, kind, top + chips), ""
    lines = _changes(s.get("changed"))
    seen = [c for c in lines if c.get("key") == "seen_waste_rs"]
    other = [c for c in lines if c.get("key") != "seen_waste_rs"]
    waste, hot, down = s["waste"], s["hot"], s["down"]
    rooms = int(s["rooms"])
    # 1 Dec (Today v2): four cards, each with its direction said in words;
    # rupees only for units a camera sees running
    fresh = s.get("fresh_min")
    silent = fresh is not None and fresh > STALE_MIN
    c1 = [_sub(t, ("about %s an hour now" % _rs(s["rs_hour"]))
               if s["rs_hour"] else "units a camera sees running"),
          _pill(t, "warn", "Last seen running") if waste and silent
          else _pill(t, "crit", "Switch off") if waste
          else _pill(t, "good", "None seen")]
    for c in seen[:1]:
        c1 += [_sub(t, "%s so far today" % _rs(c["today"]), muted=False),
               _sub(t, _delta(t, c["today"], c["yday"], "yesterday by now")),
               _sub(t, _delta(t, c["today"], c["week"], "last week by now"))
               if c.get("week") is not None else ""]
    # people are neither good nor bad: no badge, no status colour
    indoors = int(s.get("rooms_in") or rooms)
    c2 = [_sub(t, "in %d of %s" % (s["in_use"], _pl(indoors, "room"))),
          _meter(t, s["in_use"], indoors, "%d of %d rooms in use"
                 % (s["in_use"], indoors))]
    if s.get("peak"):
        at = _since(s.get("peak_at"))
        c2.append(_sub(t, "busiest %d%s" % (int(s["peak"]),
                                            (" at " + at) if at else "")))
    c2.append(_spark(t, s.get("curve")))
    c3 = [_sub(t, "a camera reads the unit off"),
          _pill(t, "warn", "Check") if hot else _pill(t, "good", "None")]
    answering = rooms - len(down)
    cams = int(s.get("cams") or rooms)
    cams_up = cams - int(s.get("cams_down") or 0)
    c4 = [_sub(t, "in %d of %d rooms and places" % (answering, rooms)),
          _pill(t, "warn", "not reporting") if silent else
          _pill(t, "warn", "%d not answering" % s.get("cams_down", len(down)))
          if down else _pill(t, "good", "All answering"),
          _meter(t, cams_up, cams, "%d of %d cameras answering"
                 % (cams_up, cams)),
          _sub(t, "%d private now, not opened" % s["private"])
          if s.get("private") else ""]
    tiles = ('<div style="display:grid;grid-template-columns:repeat(auto-fit,'
             'minmax(min(100%%,140px),1fr));gap:12px;margin:0 0 12px">%s</div>'
             % "".join((
                 _kpi(t, "AC cooling empty rooms", "%d" % len(waste), c1,
                      icon="ac", tone="crit" if waste else "info"),
                 _kpi(t, "People in now", "%d" % s["people"], c2,
                      icon="people"),
                 _kpi(t, "People in, AC read off", "%d" % len(hot), c3,
                      icon="heat", tone="warn" if hot else "info"),
                 _kpi(t, "Cameras answering", "%d/%d" % (cams_up, cams),
                      c4, icon="camera",
                      tone="warn" if down or silent else "info"))))
    changed = ""
    if other:
        changed = _card(t, (
            '<div style="font-size:12px;font-weight:600;color:%s;margin-bottom:'
            '4px">Since yesterday</div>%s' % (muted, "".join(
                '<div style="padding:8px 0 4px;border-top:1px solid %s;'
                'min-width:0">%s <b style="font-variant-numeric:tabular-nums">'
                '%s</b><div style="font-size:12px;min-width:0">%s%s</div></div>'
                % (line, esc(c["label"]), _rs(c["today"]),
                   _delta(t, c["today"], c["yday"], "yesterday by now"),
                   (" &middot; " + _delta(t, c["today"], c["week"],
                                          "last week by now"))
                   if c.get("week") is not None else "")
                for c in other))), extra=";margin:0 0 12px")
    # 1 Dec (Today v2): Do now by severity -- an icon and a word, the act-now
    # and today lines open, the to-know lines one tap away
    todo = s["todo"]

    def row(tone, where, what, how):
        k, w = SEV.get(tone, SEV["low"])
        fg = t[k][0]
        pic = (views or {}).get(where) if tone == "high" else None
        return (
            '<div style="display:flex;flex-direction:column;gap:2px;padding:'
            '12px 0 12px 10px;border-top:1px solid %s;border-left:3px solid %s;'
            'min-width:0;overflow-wrap:anywhere"><div style="display:flex;'
            'align-items:center;flex-wrap:wrap;gap:4px 8px;min-width:0">%s'
            '<span style="font-size:12px;font-weight:600;text-transform:'
            'uppercase;letter-spacing:.04em;color:%s;min-width:0">%s</span><b '
            'style="font-size:15px;min-width:0">%s</b></div><div style="font-'
            'size:14px;color:%s;min-width:0">%s</div>%s%s</div>' % (
                line, fg, _icon(k, t), fg, esc(w), esc(where), t["t1"],
                esc(what), _sub(t, esc(how)) if how else "",
                view_html(t, pic[0], pic[1]) if pic else ""))
    shown = todo[:12]
    loud = [x for x in shown if x[0] in ("high", "mid")]
    quiet = [x for x in shown if x[0] not in ("high", "mid")]
    counts = " &middot; ".join(
        "%d %s" % (n, SEV[k][1].lower()) for k, n in (
            (k, sum(1 for x in todo if x[0] == k))
            for k in ("high", "mid", "low")) if n)
    items = "".join(row(*x) for x in loud) or (
        '<div style="padding:10px 0;color:%s">Nothing needs you right now.'
        '</div>' % muted)
    if quiet:
        items += ('<details style="margin-top:4px"><summary style="cursor:'
                  'pointer;padding:10px 0;font-size:13px;color:%s">%s %d to know'
                  '</summary>%s</details>' % (muted, _icon("info", t),
                                              len(quiet),
                                              "".join(row(*x) for x in quiet)))
    if len(todo) > 12:
        items += ('<div style="font-size:12px;color:%s;padding-top:6px">and %d '
                  'more</div>' % (muted, len(todo) - 12))
    do_now = _card(t, (
        '<div style="display:flex;flex-wrap:wrap;align-items:baseline;gap:2px '
        '10px;margin-bottom:6px"><div style="font-size:16px;font-weight:700;'
        'min-width:0">Do now</div>%s</div>%s' % (
            ('<div style="font-size:12px;color:%s;min-width:0">%s</div>'
             % (muted, counts)) if counts else "", items)))
    return (
        '<div style="background:%s;color:%s;font-family:%s;font-size:14px;'
        'line-height:1.5;padding:4px 0 10px;min-width:0">%s%s%s%s%s<details '
        'style="font-size:12px;color:%s;margin-top:8px"><summary style="'
        'cursor:pointer">How these are counted</summary>From the cameras\' '
        'latest '
        'pass and the rooms\' grades, the same as the Overview. <b>AC cooling '
        'empty rooms</b> means: a camera sees the unit on (its display or '
        'louvre) and the room has been empty past its wait &mdash; money spent '
        'on cooling nobody. Rupees: the unit\'s rated kW at this hour\'s '
        'tariff, an estimate. A unit no camera reads is never counted as '
        'waste, and unknown is never counted as empty.</details></div>' % (
            t["page"], t["t1"], FONT, top, chips, tiles, changed, do_now,
            muted))
