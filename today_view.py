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
"""
from overview import esc

LEVEL_ORDER = {"Red": 0, "Amber": 1, "Cool": 2, "Fault": 3}


def _num(x, default=0.0):
    try:
        v = float(x)
    except (TypeError, ValueError):
        return default
    return default if v != v else v


def summary(rows, rate, kw_on=None, people_now=None, last_pass_min=None,
            meters_today=None, attendance_h=None, night=None, changed=None):
    """What the page says, from the campus's graded room rows (dicts):
    {"people", "in_use", "rooms", "waste" [rows], "rs_hour", "hot" [rows],
    "down" [rows], "todo" [(tone, where, what, how)], "health" [(ok, text)]}.

    kw_on: {room: kW} of the units a camera SEES running (live_ac.rows) --
    the only rooms given rupees. A room whose unit no camera reads is "check
    it", never an assumed cost (Shamroze, 12 Nov: unseen is unknown).
    people_now: the campus's head count when the caller has a better one
    (two cameras on one room counted once); else the rooms' sum."""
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
    rs_hour = sum(kw(r) for r in waste) * float(rate)
    todo = []
    # each item says what the brief asks of a priority (1 Dec): since when,
    # how sure, what it costs where known, and whose job it is
    for r in waste:
        how = [x for x in (
            ("empty since %s" % _since(r.get("empty_since")))
            if _since(r.get("empty_since")) else "",
            "sure: a camera sees the unit running",
            ("about Rs %s an hour" % format(int(round(kw(r) * rate)), ","))
            if kw(r) else "", "Facilities") if x]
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
    if attendance_h is not None and attendance_h > 14:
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
        todo.append(("low", "%d camera%s" % (len(down),
                                             "" if len(down) == 1 else "s"),
                     "not answering: %s%s" % (names, " ..." if len(down) > 6
                                              else ""), "Camera health tab"))
    health = []
    if last_pass_min is not None:
        health.append((last_pass_min <= 15, "cameras read %s"
                       % ("just now" if last_pass_min < 2
                          else "%d min ago" % round(last_pass_min))))
    health.append((not down, "%d of %d rooms answering%s"
                   % (len(rows) - len(down), len(rows),
                      (" (%d private now, not opened)" % len(private))
                      if private else "")))
    if meters_today is not None:
        health.append((bool(meters_today), "meters read today"
                       if meters_today else "meters not read today"))
    if attendance_h is not None:
        health.append((attendance_h <= 14, "last punch %d h ago"
                       % round(attendance_h)))
    if night:
        # people/night_jobs_last.json (the laptop): the night's own work
        steps = night.get("steps") or []
        bad = [s["step"] for s in steps if s.get("result") != "ok"]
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
    return {"people": people, "in_use": len(occupied), "rooms": len(rows),
            "waste": waste, "unseen": unseen, "rs_hour": rs_hour, "hot": hot,
            "down": down, "todo": todo, "health": health,
            "changed": changed or []}


def _since(t):
    """A timestamp as its Karachi clock time, '' when there is none."""
    if t is None or t != t:
        return ""
    try:
        return t.tz_convert("Asia/Karachi").strftime("%H:%M")
    except (AttributeError, TypeError, ValueError):
        return ""


def since_yesterday(today, yday):
    """'What changed since yesterday' (the brief, D1.3), from the AC ledger's
    totals today so far and yesterday to the same clock ({"rs", "waste_rs"}
    each): [(label, today, yesterday, more is bad)] -- only lines that have
    both days."""
    out = []
    for key, label in (("rs", "AC so far today"),
                       ("seen_waste_rs", "AC seen running in empty rooms")):
        a, b = (today or {}).get(key), (yday or {}).get(key)
        if a is not None and b is not None:
            out.append((label, float(a), float(b)))
    return out


DH_DAYS = 10             # the last working days the hours are taken over
DH_MIN_PEOPLE = 3        # a department is shown with this many people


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


def dept_hours(rows, roster=None, crew=None, days=DH_DAYS,
               least=DH_MIN_PEOPLE):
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
    "samples"} -- departments by typical arrival; None without data."""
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
        p = pools.setdefault(name, {"ins": [], "outs": [], "who": set()})
        h_in = _hour(s.get("first_in"))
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
                "samples": len(p["ins"])}
    whole = sums("", pools.pop("", {"ins": []}))
    depts = [sums(n, p) for n, p in pools.items() if len(p["who"]) >= least]
    depts = sorted((d for d in depts if d), key=lambda d: (d["typical"],
                                                            d["name"]))
    return {"campus": whole, "depts": depts, "days": len(work)} \
        if whole else None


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
    department -- arrive, most in, start leaving, most gone, and the quiet
    window round them (before the first tenth, after 90% are gone)."""
    if not dh:
        return ""
    dark = mode == "dark"
    card, line, text, muted, band = (
        ("#171716", "#2b2b29", "#f0efec", "#9a998f", "rgba(57,135,229,.16)")
        if dark else
        ("#ffffff", "#e6e5df", "#0b0b0b", "#6b6a64", "rgba(57,135,229,.12)"))
    lo, hi = 6.0, 24.0

    def x(h):
        return 100.0 * (min(max(h, lo), hi) - lo) / (hi - lo)

    def bar(d):
        # in from first to most_in (solid), at work to leave_from, leaving
        # to most_gone (solid)
        segs = []
        if d["leave_from"] is not None and d["leave_from"] > d["most_in"]:
            segs.append((d["most_in"], d["leave_from"], band))
        segs.append((d["first"], d["most_in"], "#3987e5"))
        if d["leave_from"] is not None and d["most_gone"] is not None:
            segs.append((d["leave_from"], d["most_gone"], "#c98500"))
        return ('<div style="position:relative;height:10px;border-radius:5px;'
                'background:%s">%s</div>' % (line, "".join(
                    '<i style="position:absolute;left:%.1f%%;width:%.1f%%;'
                    'top:0;bottom:0;border-radius:5px;background:%s"></i>'
                    % (x(a), max(0.8, x(b) - x(a)), c) for a, b, c in segs)))

    def row(d, label, strong=False):
        quiet = "before %s%s" % (
            _clock(d["first"], 15),
            (", after %s" % _clock(d["most_gone"], 15, up=True))
            if d["most_gone"] is not None else "")
        return (
            '<tr style="border-top:1px solid %s%s"><td style="padding:7px 8px '
            '7px 0">%s<div style="font-size:11.5px;color:%s">%d people</div>'
            '</td><td>%s</td><td>%s</td><td>%s</td><td>%s</td><td style="'
            'min-width:120px;padding:0 10px">%s</td><td style="color:%s">%s'
            '</td></tr>' % (
                line, ";font-weight:700" if strong else "", label, muted,
                d["people"], _clock(d["typical"], 5),
                _clock(d["most_in"], 5),
                _clock(d["leave_from"], 5), _clock(d["most_gone"], 5),
                bar(d), text, quiet))
    ticks = "".join('<span style="position:absolute;left:%.1f%%;transform:'
                    'translateX(-50%%)">%d</span>' % (x(h), h)
                    for h in range(8, 24, 4))
    head = ('<tr style="color:%s;font-size:11.5px;text-align:left"><th style="'
            'font-weight:600;padding:0 8px 4px 0">Department</th><th>Half in by'
            '</th><th>80%% in by</th><th>Leaving from</th><th>90%% gone by</th>'
            '<th style="padding:0 10px"><div style="position:relative;height:'
            '14px">%s</div></th><th>Quiet for maintenance</th></tr>'
            % (muted, ticks))
    body = row(dh["campus"], "Whole campus", True) + "".join(
        row(d, esc(d["name"])) for d in dh["depts"])
    return (
        '<div style="background:%s;border:1px solid %s;border-radius:14px;'
        'padding:12px 16px;margin-top:12px;color:%s;font-family:system-ui,'
        '-apple-system,\'Segoe UI\',Roboto,sans-serif"><div style="font-'
        'weight:700">When each team is in &middot; for planning maintenance at '
        '%s</div><div style="font-size:12px;color:%s;margin:2px 0 8px">Office '
        'staff by the attendance machines over the last %d working days '
        '(workforce staff left out). Blue: arriving; amber: leaving. Quiet: '
        'before the first tenth arrive, after nine in ten have gone &mdash; '
        'a usual day, not a promise.</div><div style="overflow-x:auto"><table '
        'style="width:100%%;border-collapse:collapse;font-size:13px;white-'
        'space:nowrap">%s%s</table></div></div>' % (
            card, line, text, esc(campus), muted, dh["days"], head, body))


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
    cells are numbers or None; None without meters."""
    if not meters:
        return None
    cols, getters = [], []
    if day:
        cols.append("Used %s" % day[0])
        getters.append(lambda c: (day[1] or {}).get(c))
    if ac:
        cols.append("of it AC a camera reads")
        getters.append(lambda c: (ac.get(c) or (None,))[0])
    if cycle:
        cols.append("This bill so far")
        getters.append(lambda c: ((cycle["meters"].get(c) or {}).get("so_far",
                                                                    0.0)
                                  + (cycle["meters"].get(c) or {}).get(
                                      "before", 0.0))
                       if c in cycle["meters"] else None)
        cols.append("This bill, expected")
        getters.append(lambda c: (cycle["meters"].get(c) or {}).get("units"))
    for label, got in months or []:
        cols.append(label)
        getters.append(lambda c, got=got: (got or {}).get(c))
    rows = [(lab, [g(code) for g in getters]) for code, lab in meters]
    total = []
    for i in range(len(cols)):
        vals = [r[1][i] for r in rows]
        total.append(sum(vals) if all(v is not None for v in vals) else None)
    return {"cols": cols, "rows": rows, "total": total, "solar": solar,
            "rs": cycle.get("rs") if cycle and cycle.get("rated") else None,
            "span": ("%s to %s" % (cycle["start"].strftime("%d %b"),
                                   cycle["end"].strftime("%d %b")))
            if cycle else "",
            "ac_units": sum(v[1] for v in (ac or {}).values()) if ac else None}


SHORT = {"First floor + cafe": "1st floor + cafe",
         "Ground floor + basement": "Ground + basement"}


def power_html(mode, p, campus):
    """The electricity card: a small table, meters down, figures across."""
    if not p or not p["cols"]:
        return ""
    dark = mode == "dark"
    card, line, text, muted, head = (
        ("#171716", "#2b2b29", "#f0efec", "#9a998f", "#1f1f1d") if dark else
        ("#ffffff", "#e6e5df", "#0b0b0b", "#6b6a64", "#f7f7f4"))

    def n(v):
        return "&ndash;" if v is None else format(int(round(v)), ",")
    # what down, the meters across: three narrow columns fit a phone (1 Dec
    # audit: meters down and seven figures across hid five on a phone)
    short = [SHORT.get(lab, lab) for lab, _ in p["rows"]] + ["Both"]
    th = "".join('<th style="padding:6px 8px;text-align:right;font-weight:'
                 '600;color:%s;white-space:normal;line-height:1.25">%s</th>'
                 % (muted, esc(c)) for c in short)
    body = ""
    for i, what in enumerate(p["cols"]):
        vals = [r[1][i] for r in p["rows"]] + [p["total"][i]]
        body += ('<tr style="border-top:1px solid %s"><td style="padding:7px '
                 '8px 7px 0;white-space:normal">%s</td>%s</tr>' % (
                     line, esc(what), "".join(
                         '<td style="padding:7px 8px;text-align:right;%s">%s'
                         '</td>' % ("font-weight:700" if j == len(vals) - 1
                                    else "", n(v))
                         for j, v in enumerate(vals))))
    notes = []
    if p.get("solar") is not None:
        notes.append("Solar made that day: <b>%s kWh</b> (behind the ground "
                     "floor meter, so its units are after the panels)"
                     % n(p["solar"]))
    if p.get("rs"):
        notes.append("This bill (%s) expected about <b>Rs %s</b>, each meter "
                     "at its own last bills' rate" % (esc(p["span"]),
                                                       n(p["rs"])))
    if p.get("ac_units"):
        notes.append("AC: the %d unit%s a camera reads, between the same two "
                     "readings, minute by minute at their rated kW. Units no "
                     "camera reads are not in this column."
                     % (p["ac_units"], "" if p["ac_units"] == 1 else "s"))
    return (
        '<div style="background:%s;border:1px solid %s;border-radius:14px;'
        'padding:12px 16px;margin-top:12px;color:%s;font-family:system-ui,'
        '-apple-system,\'Segoe UI\',Roboto,sans-serif"><div style="font-'
        'weight:700">Electricity at %s &middot; units, from your meter '
        'readings and the bills</div><div style="overflow-x:auto;margin-top:'
        '6px"><table style="width:100%%;border-collapse:collapse;font-size:'
        '13px;white-space:nowrap"><tr style="background:%s"><th style="'
        'padding:6px 8px 6px 0;text-align:left;font-weight:600;color:%s">'
        'Units</th>%s</tr>%s</table></div><div style="font-size:12px;color:%s;'
        'margin-top:8px;line-height:1.55">%s</div></div>' % (
            card, line, text, esc(campus), head, muted, th, body, muted,
            "<br>".join(notes)))


TONE = {"high": "#d6453d", "mid": "#c98500", "low": "#7d8ca3"}


def page(mode, s, campus, when):
    """The page: a line of data health, four figures, what to do now."""
    dark = mode == "dark"
    bg, card, line, text, muted = (
        ("#0d0d0d", "#171716", "#2b2b29", "#f0efec", "#9a998f") if dark else
        ("#f4f4f1", "#ffffff", "#e6e5df", "#0b0b0b", "#6b6a64"))
    chips = "".join(
        '<span style="display:inline-block;margin:0 6px 6px 0;padding:3px 10px;'
        'border-radius:99px;font-size:12px;font-weight:600;background:%s;'
        'color:%s">%s %s</span>' % (
            "rgba(42,157,99,.14)" if ok else "rgba(201,133,0,.16)",
            "#2a9d63" if ok else "#c98500", "&#10003;" if ok else "!",
            esc(t)) for ok, t in s["health"])
    cards = [("People in now", "%d" % s["people"],
              "in %d of %d rooms" % (s["in_use"], s["rooms"])),
             ("AC running, nobody in", "%d" % len(s["waste"]),
              ("about Rs %s an hour, units a camera sees"
               % format(int(round(s["rs_hour"])), ","))
              if s["rs_hour"] else "rooms, units a camera sees"),
             ("People with the AC off", "%d" % len(s["hot"]),
              "a complaint coming"),
             ("Cameras not answering", "%d" % len(s["down"]),
              "of %d rooms" % s["rooms"])]
    tiles = "".join(
        '<div style="flex:1 1 150px;background:%s;border:1px solid %s;'
        'border-radius:14px;padding:12px 14px"><div style="font-size:12px;'
        'color:%s">%s</div><div style="font-size:1.9rem;font-weight:750;'
        'color:%s;line-height:1.2">%s</div><div style="font-size:12px;'
        'color:%s">%s</div></div>' % (card, line, muted, esc(k), text, esc(v),
                                      muted, esc(n)) for k, v, n in cards)
    changed = ""
    if s.get("changed"):
        def one(label, a, b):
            d = a - b
            tone = muted if abs(d) < max(50.0, 0.05 * b) else (
                "#d6453d" if d > 0 else "#2a9d63")
            return ('<span style="margin-right:18px">%s <b>Rs %s</b> <span '
                    'style="color:%s">(yesterday by now Rs %s)</span></span>'
                    % (esc(label), format(int(round(a)), ","), tone,
                       format(int(round(b)), ",")))
        changed = ('<div style="font-size:13px;margin:-4px 0 12px"><b>Since '
                   'yesterday:</b> %s</div>' % "".join(
                       one(*c) for c in s["changed"]))
    if s["todo"]:
        items = "".join(
            '<div style="display:flex;gap:10px;align-items:flex-start;padding:'
            '9px 0;border-top:1px solid %s"><span style="flex:0 0 8px;height:'
            '8px;margin-top:6px;border-radius:50%%;background:%s"></span><div '
            'style="flex:1"><b style="color:%s">%s</b> <span style="color:%s">'
            '%s</span>%s</div></div>' % (
                line, TONE[tone], text, esc(where), text, esc(what),
                ('<div style="font-size:12px;color:%s">%s</div>'
                 % (muted, esc(how))) if how else "")
            for tone, where, what, how in s["todo"][:12])
        more = len(s["todo"]) - 12
        if more > 0:
            items += ('<div style="font-size:12px;color:%s;padding-top:6px">'
                      'and %d more</div>' % (muted, more))
    else:
        items = ('<div style="padding:10px 0;color:%s">Nothing needs you right '
                 'now.</div>' % muted)
    return (
        '<div style="background:%s;color:%s;font-family:system-ui,-apple-system,'
        '\'Segoe UI\',Roboto,sans-serif;padding:4px 0 10px"><div style="font-'
        'size:1.35rem;font-weight:750;margin:2px 0 6px">Today at %s <span '
        'style="font-size:.9rem;font-weight:500;color:%s">%s</span></div>'
        '<div>%s</div><div style="display:flex;flex-wrap:wrap;gap:10px;'
        'margin:6px 0 14px">%s</div>%s<div style="background:%s;border:1px solid '
        '%s;border-radius:14px;padding:12px 16px"><div style="font-weight:700;'
        'margin-bottom:4px">Do now</div>%s</div><div style="font-size:11.5px;'
        'color:%s;margin-top:8px">From the cameras\' latest pass and the rooms\' '
        'grades, the same as the Overview. <b>AC running, nobody in</b> means: '
        'a camera sees the unit on (its display or louvre) and the room has '
        'been empty past its wait &mdash; money spent on cooling nobody. '
        'Rupees: the unit\'s rated kW at this hour\'s tariff, an estimate. A '
        'unit no camera reads is never counted as waste, and unknown is never '
        'counted as empty.</div></div>' % (
            bg, text, esc(campus), muted, esc(when), chips, tiles, changed,
            card, line, items, muted))
