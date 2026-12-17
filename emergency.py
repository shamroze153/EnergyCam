"""Emergency headcount, and the chat's night and safety answers (17 Dec).

Shamroze, 17 Dec night, from the ideas list: "1 to krdo ye acha hy" -- one
button for a fire or a drill: how many people the cameras count on each
floor of each campus right now, which places nobody could read, and so must
be checked by hand. "baqi sb ... bot me" -- the rest are the corner chat's
answers, not pages or mails: who is inside now, the closing checklist, what
to switch off before the peak, last night's AC.

Pure: rows in, HTML and lines out. Counts and room names only -- never a
picture, never a person. A camera count is a floor, not a register:
somebody no camera covers is not counted, and the page says so.
"""
from datetime import time as dtime, timedelta

import floors_view as fv
from overview import esc


# night_mail's peak start and unit rating, here: night_mail reaches cv2,
# which the hosted page does not install (test_dashboard checks)
def _peak_start(a):
    try:
        h, m = str((a or {}).get("peak_start")).split(":")
        return dtime(int(h), int(m))
    except (ValueError, AttributeError):
        return dtime(18, 30)


def _room_kw(room_cfg, units_on, a):
    import ledger_data
    kw, _ = ledger_data.unit_rating(room_cfg or {}, a or {})
    return kw * (int(units_on) if units_on else 1)


def setup(path="rooms.yaml"):
    """{"assumptions", "rooms": {name: entry}} from rooms.yaml."""
    import yaml
    with open(path, encoding="utf-8") as fh:
        cfg = yaml.safe_load(fh) or {}
    return {"assumptions": cfg.get("assumptions") or {},
            "rooms": {r["name"]: r for r in cfg.get("rooms") or []}}

OTHER = "Lobbies & common"            # floors_view's "Not placed on a floor yet"
UNREAD = ("unknown", "error", "")


def _people(r):
    try:
        v = float(r.get("people"))
    except (TypeError, ValueError):
        return 0
    return 0 if v != v else int(round(v))


def _floor(r):
    fl = fv.floor_of(r)
    return OTHER if fl.startswith("Not placed") else fl


def headcount(rows):
    """{campus: {"inside", "outside", "floors": [(label, n, [(room, n)])],
    "unread": [room], "private": [room]}} from the page's rooms (dicts:
    room, campus, zone, floor, building, people, status, private_now).
    Outside = the perimeter, parking and plant zones (floors_view.OUTSIDE).
    A room in its private hours is never opened, so never counted."""
    out = {}
    for r in rows:
        c = out.setdefault(r.get("campus") or "?", {
            "inside": 0, "outside": 0, "floors": {}, "unread": [],
            "private": []})
        name = str(r.get("room"))
        pv = r.get("private_now")
        if pv is not None and pv == pv and bool(pv):        # never NaN
            c["private"].append(name)
            continue
        status = str(r.get("status") or "")
        if status in UNREAD:
            c["unread"].append(name)
            continue
        n = _people(r) if status == "occupied" else 0
        if r.get("zone") in fv.OUTSIDE:
            c["outside"] += n
            continue
        c["inside"] += n
        fl = c["floors"].setdefault(_floor(r), [0, []])
        fl[0] += n
        if n:
            fl[1].append((fv.on_floor(name), n))
    for c in out.values():
        c["floors"] = [(label, v[0], sorted(v[1], key=lambda x: -x[1]))
                       for label, v in sorted(
                           c["floors"].items(),
                           key=lambda kv: fv.floor_rank(kv[0]))]
    return out


def _ago(counted_at, now):
    if counted_at is None:
        return "never"
    m = int(max(0, (now - counted_at).total_seconds()) // 60)
    return "just now" if m < 1 else "%d min ago" % m


def chat_lines(heads, counted_at=None, now=None, healthy=True):
    """The headcount as the chat's lines: each campus, its floors, what
    could not be read."""
    out = []
    when = ("Counted %s." % _ago(counted_at, now)) if now is not None else ""
    if not healthy:
        out.append("**The cameras have not reported lately** -- these are "
                   "the last counts, %s" % _ago(counted_at, now))
    for campus in sorted(heads):
        h = heads[campus]
        out.append("**%s: %d inside**%s" % (
            campus, h["inside"], (" · %d outside" % h["outside"])
            if h["outside"] else ""))
        for label, n, rooms in h["floors"]:
            if n:
                out.append("• %s: **%d** (%s)" % (label, n, ", ".join(
                    "%s %d" % (r, k) for r, k in rooms[:4])
                    + (" …" if len(rooms) > 4 else "")))
        if h["unread"]:
            out.append("• Not read now, check by hand: %s" % ", ".join(
                fv.on_floor(x) for x in h["unread"][:6])
                + (" and %d more" % (len(h["unread"]) - 6)
                   if len(h["unread"]) > 6 else ""))
        if h["private"]:
            out.append("• Private hours, never opened: %s" % ", ".join(
                h["private"]))
    if when:
        out.append(when + " Cameras count the people they see; somebody no "
                   "camera covers is not counted.")
    return out


def page(theme, heads, counted_at, now, healthy, back, presence=None):
    """The emergency page: a red head, each campus's people inside (big),
    its floors with the rooms that have people, then what to check by
    hand. presence: {campus: seen_today's dict} -- the In / Out card's
    faces, as a second opinion (optional)."""
    import overview as ov
    t = ov.TOKENS[theme]
    # 17 Dec night (Shamroze: "bahut zyada red ... halka red"): red is the
    # accent -- a tint, a stripe, the title -- never the whole page
    red = "#f87171" if theme == "dark" else "#dc2626"
    late = "" if healthy else (
        '<div style="margin:8px 0;padding:8px 12px;border-radius:10px;'
        'background:%s22;color:%s;font-weight:600">The cameras have not '
        'reported lately: these are the last counts.</div>' % (red, red))
    cards = []
    for campus in sorted(heads):
        h = heads[campus]
        top = max([n for _, n, _ in h["floors"]] or [1]) or 1
        fl = []
        for label, n, rooms in h["floors"]:
            chips = "".join(
                '<span style="display:inline-block;margin:2px 4px 0 0;'
                'padding:1px 8px;border-radius:999px;font-size:12px;'
                'background:var(--pill-bg);color:var(--pill-fg)">%s <b>%d'
                '</b></span>' % (esc(r), k) for r, k in rooms)
            fl.append(
                '<div style="padding:7px 0;border-top:1px solid var(--line)">'
                '<div style="display:flex;align-items:center;gap:10px">'
                '<span style="flex:1;font-weight:600;color:var(--t1)">%s'
                '</span><span style="width:90px;height:8px;border-radius:4px;'
                'background:var(--s2);overflow:hidden"><span style="display:'
                'block;height:100%%;width:%.0f%%;background:%s"></span></span>'
                '<b style="width:36px;text-align:right;font-size:20px;color:'
                '%s">%d</b></div><div>%s</div></div>'
                % (esc(label), 100.0 * n / top,
                   "var(--accent)" if n else "transparent",   # people: blue
                   "var(--t1)" if n else "var(--t3)", n, chips))
        check = ""
        if h["unread"] or h["private"]:
            check = ('<div style="margin-top:8px;padding:8px 10px;'
                     'border-radius:10px;background:#f59e0b22;font-size:13px;'
                     'color:var(--t1)">&#9888;&#65039; <b>Check by hand</b> '
                     '-- no camera count now: %s%s</div>'
                     % (esc(", ".join(fv.on_floor(x) for x in h["unread"]))
                        or "none",
                        ("<br>Private hours, never opened: %s"
                         % esc(", ".join(h["private"])))
                        if h["private"] else ""))
        face = ""
        p = (presence or {}).get(campus) or {}
        if "inside" in p:
            face = ('<div style="font-size:12px;color:var(--t3);margin-top:'
                    '4px">By face today: %d seen inside in the last %g h, '
                    '%d not seen for longer (may have left).</div>'
                    % (p["inside"], p.get("recent_h") or 3,
                       p.get("quiet") or 0))
        cards.append(
            '<div style="flex:1 1 320px;max-width:520px;padding:14px 16px;'
            'border-radius:18px;border:1px solid var(--line);border-top:3px '
            'solid %s;background:var(--s1);box-shadow:var(--shadow)">'
            '<div style="display:flex;justify-content:space-between;'
            'align-items:baseline"><span style="font-size:20px;font-weight:'
            '800;color:var(--t1)">%s</span><span style="font-size:13px;'
            'color:var(--t3)">%d outside &middot; parking, perimeter</span>'
            '</div><div style="display:flex;align-items:baseline;gap:10px;'
            'margin:4px 0 6px"><span style="font-size:60px;font-weight:600;'
            'letter-spacing:-.04em;line-height:1;color:var(--t1);%s'
            'font-variant-numeric:tabular-nums">%d'
            '</span><span style="font-size:15px;color:var(--t2)">people '
            'inside, counted by the cameras</span></div>%s%s%s</div>'
            % (red, esc(campus), h["outside"], "", h["inside"], face,
               "".join(fl), check))
    total = sum(h["inside"] for h in heads.values())
    return (
        '<div class="ec" style="padding:4px 0 24px">'
        '<div style="display:flex;justify-content:space-between;'
        'align-items:center;gap:10px;padding:14px 18px;border-radius:18px;'
        'background:rgba(239,68,68,.09);border:1px solid rgba(239,68,68,.28);'
        'color:var(--t1);margin-bottom:12px"><div><div style="'
        'font-size:12px;letter-spacing:.14em;font-weight:700;color:%s">'
        '&#9679; EMERGENCY HEADCOUNT</div><div style="font-size:32px;'
        'font-weight:650;letter-spacing:-.03em;line-height:1.1">%d people '
        'inside</div><div style="'
        'font-size:13px;color:var(--t2)">both campuses &middot; counted %s'
        '</div></div><a target="_self" href="%s" style="color:var(--t1);'
        'text-decoration:none;font-weight:600;border:1px solid var(--line2);'
        'background:var(--s1);'
        'padding:8px 14px;border-radius:999px;white-space:nowrap">&larr; Back'
        '</a></div>%s<div style="display:flex;gap:14px;flex-wrap:wrap">%s'
        '</div><div style="font-size:12.5px;color:var(--t3);margin-top:12px;'
        'line-height:1.45">Cameras count the people they can see in each '
        'place: a floor, not a register. Somebody where no camera looks '
        '(toilets, stairs between floors, a corner out of view) is not '
        'counted -- sweep those by hand. Press Refresh for the newest '
        'count.</div></div>'
        % (red, total, _ago(counted_at, now), esc(back), late,
           "".join(cards)))


def closing_lines(heads, live, now):
    """The closing checklist (idea 3): ACs a camera sees running in an
    empty room, rooms with people still in, places no camera read now."""
    out = ["**Closing checklist** (%s)." % now.strftime("%H:%M")]
    waste = [r for r in live or [] if r.get("waste")]
    out.append("**1. AC on, nobody in:** " + (", ".join(
        fv.on_floor(r["room"]) for r in waste[:10]) if waste else "none a "
        "camera reads.") + (" …" if len(waste) > 10 else ""))
    busy = [(campus, label, rooms) for campus, h in sorted(heads.items())
            for label, n, rooms in h["floors"] if n]
    if busy:
        out.append("**2. People still in:**")
        for campus, label, rooms in busy[:8]:
            out.append("• %s, %s: %s" % (campus, label, ", ".join(
                "%s %d" % (r, k) for r, k in rooms[:4])))
    else:
        out.append("**2. People still in:** nobody a camera counts.")
    unread = [x for h in heads.values() for x in h["unread"]]
    out.append("**3. Not read now (check by hand):** " + (", ".join(
        fv.on_floor(x) for x in unread[:8]) + (" …" if len(unread) > 8
                                                 else "")
        if unread else "none."))
    return out


def before_peak_lines(live, setup, now):
    """Idea 5: what to switch off before the evening's peak -- each AC a
    camera sees running in an empty room, its Rs an hour at the peak rate
    (night_mail's rating x duty), and the total."""
    a = (setup or {}).get("assumptions") or {}
    rooms = (setup or {}).get("rooms") or {}
    start = _peak_start(a)
    peak = float(a.get("peak_rs_per_kwh") or a.get("tariff_rs_per_kwh")
                 or 67)
    duty = float(a.get("ac_duty", 0.5))
    waste = [r for r in live or [] if r.get("waste")]
    head = ("**Before the peak (from %s):** " % start.strftime("%H:%M")
            if start else "**Before the peak:** ")
    if not waste:
        return [head + "no AC a camera reads is running in an empty room. "
                "Nothing to switch off."]
    out, total = [head + "switch these off --"], 0.0
    for r in sorted(waste, key=lambda r: r["room"]):
        rs = _room_kw(rooms.get(r["room"]) or {}, r.get("running"), a) \
            * duty * peak
        total += rs
        out.append("• %s: about Rs %d an hour at the peak"
                   % (fv.on_floor(r["room"]), round(rs)))
    out.append("Together about **Rs %s an hour** at the peak rate (Rs %g a "
               "unit). An estimate: each unit's rating x %d%% compressor "
               "time." % ("{:,}".format(int(round(total))), peak,
                          round(duty * 100)))
    return out


def last_night_window(now, a):
    """Last night as (start, end): from yesterday's evening peak (18:30) to
    10:00 today -- before 10:00, to now (the night so far)."""
    t = _peak_start(a)
    ten = now.replace(hour=10, minute=0, second=0, microsecond=0)
    start = (now - timedelta(days=1)).replace(
        hour=t.hour, minute=t.minute, second=0, microsecond=0)
    return start, (ten if now >= ten else now)


def night_lines(rows, start, end):
    """Idea 6: last night's AC from the ledger -- what cameras saw running
    in empty rooms, the rupees and the rooms that did it most."""
    rows = [r for r in rows or [] if (r.get("seen_waste_rs") or 0) >= 1]
    span = "%s %s to %s" % (start.strftime("%d %b").lstrip("0"),
                            start.strftime("%H:%M"), end.strftime("%H:%M"))
    if not rows:
        return ["**Last night** (%s): no AC a camera reads ran in an empty "
                "room." % span]
    rs = sum(r["seen_waste_rs"] for r in rows)
    kwh = sum(r.get("seen_waste_kwh") or 0 for r in rows)
    out = ["**Last night** (%s): about **Rs %s** (%d kWh) of cooling in "
           "empty rooms, seen by a camera." % (span, "{:,}".format(
               int(round(rs))), round(kwh))]
    for r in sorted(rows, key=lambda r: -r["seen_waste_rs"])[:6]:
        out.append("• %s: Rs %s" % (fv.on_floor(r["room"]), "{:,}".format(
            int(round(r["seen_waste_rs"])))))
    out.append("Only units a camera reads are counted.")
    return out
