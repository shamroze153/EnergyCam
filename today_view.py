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
            meters_today=None, attendance_h=None):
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
    waste = [r for r in rows if r.get("level") in ("Red", "Amber")
             and r.get("has_unit") and r.get("alerts", True)]

    def kw(r):
        return _num(kw_on.get(r["room"])) if r.get("ac_state") == "on" else 0.0
    waste.sort(key=lambda r: (r.get("ac_state") != "on",
                              LEVEL_ORDER[r["level"]], -kw(r), r["room"]))
    hot = [r for r in rows if r.get("level") == "Cool"]
    down = [r for r in rows if r.get("level") == "Fault"]
    rs_hour = sum(kw(r) for r in waste) * float(rate)
    todo = []
    for r in waste:
        seen = r.get("ac_state") == "on"
        todo.append(("high" if seen or r["level"] == "Red" else "mid",
                     r["room"],
                     "%s, its AC %s" % (
                         r.get("headline") or "Empty",
                         "seen running — switch it off" if seen else
                         "not in a camera — check it"),
                     ("about Rs %s an hour" % format(int(round(kw(r) * rate)),
                                                     ","))
                     if kw(r) else ""))
    for r in hot:
        todo.append(("mid", r["room"], "%s: %s" % (r.get("headline", ""),
                                                   r.get("sub", "")), ""))
    if meters_today is False:
        todo.append(("mid", "Meters", "Today's meter readings are not in yet",
                     "Energy tab, the form at the top"))
    if attendance_h is not None and attendance_h > 14:
        todo.append(("mid", "Attendance", "the machines' latest punch here is "
                     "%d hours old — HR's export is due; presence waits on "
                     "it" % round(attendance_h), ""))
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
    return {"people": people, "in_use": len(occupied), "rooms": len(rows),
            "waste": waste, "rs_hour": rs_hour, "hot": hot, "down": down,
            "todo": todo, "health": health}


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
             ("Empty rooms, AC to check", "%d" % len(s["waste"]),
              ("about Rs %s an hour on units seen running"
               % format(int(round(s["rs_hour"])), ","))
              if s["rs_hour"] else "empty past their wait"),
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
        'margin:6px 0 14px">%s</div><div style="background:%s;border:1px solid '
        '%s;border-radius:14px;padding:12px 16px"><div style="font-weight:700;'
        'margin-bottom:4px">Do now</div>%s</div><div style="font-size:11.5px;'
        'color:%s;margin-top:8px">From the cameras\' latest pass and the rooms\' '
        'grades, the same as the Overview. Rupees only where a camera sees the '
        'unit running: its rated kW at this hour\'s tariff, an estimate. A unit '
        'no camera reads is never given a cost, and unknown is never counted '
        'as empty.</div></div>' % (
            bg, text, esc(campus), muted, esc(when), chips, tiles, card, line,
            items, muted))
