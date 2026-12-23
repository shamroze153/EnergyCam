"""Asset intelligence: each air conditioner's profile and how much attention
its use calls for (3 Dec 2026, the product master prompt's Phase 2).

What the system knows about an AC, and nothing more:
  * from rooms.yaml -- the room, its floor, how many units, their tons and
    rated kW;
  * from ac_units.yaml -- which units a camera reads, by the survey's own
    label ("General 2.5 ton 1, on the beam, its louvre"), on which recorder
    and channel;
  * from the AC ledger (energy_rooms, a day per row) -- the hours a camera
    saw it running, the energy, the hours it cooled an empty room, when in
    the day it ran, and (since 3 Dec) how long its state was read at all;
  * from the loop's latest pass -- whether it runs now;
  * from the 3D's register (maintenance.register) -- its asset IDs.
Install date, make and model beyond the survey label, service, repair and
complaint history, documents: there is no source for them in the system
(Odoo is not connected). They are said to be unavailable, never filled in.

The attention score is a rule over the measured use, each factor with its
points and its reason. It is not a failure prediction -- no failure or
service history exists to learn one from -- and it is given only where a
camera reads the unit, on 3+ whole days, with its state read 12+ hours a
day on average. A unit whose state the camera could not read is "not read",
never "off".

Pure: no Streamlit, no database (rooms_dashboard.show_assets gathers).
"""
NIGHT_HOURS = (23, 0, 1, 2, 3, 4, 5, 6)   # all off-peak: rupees -> kWh
LEAST_DAYS = 3
LEAST_READ_H = 12.0
HEAVY_H, HEAVY_PTS = 14.0, 30            # a read unit's run hours a day
LONG_H, LONG_PTS = 9.0, 15
NIGHT_SHARE, NIGHT_PTS = 0.25, 20        # share of its energy 23:00-07:00
FULL_DAY_H, FULL_DAY_PTS, FULL_DAY_MAX = 23.0, 10, 30
EMPTY_H, EMPTY_PTS = 2.0, 20             # hours a day cooling an empty room
BANDS = ((50, "high"), (25, "medium"), (0, "low"))
UNAVAILABLE = ("age: the install date is not recorded",
               "service, repair and complaint history: Odoo not connected",
               "electrical and refrigerant readings: no sensors")
HOW = (("display", "its display"), ("louvre", "its louvre"),
       ("flap", "its flap"), ("outlet", "its front outlet"),
       ("vane", "its vanes"), ("light", "its indicator light"))


def _text(v):
    """A label from rooms.yaml's frame: NaN and None are no label."""
    return v.strip() if isinstance(v, str) else ""


def unit_book(data):
    """{room: [{label, recorder, channel, read}]} from ac_units.yaml's
    `rooms:` -- each camera's units, a unit on a second camera (`also:`)
    too. The `infrared:` / `colour:` blocks inside a camera's block measure
    the same units again and are not counted twice."""
    out = {}
    for name, cfg in (data or {}).items():
        units = []
        for b in [cfg] + list((cfg or {}).get("also") or []):
            for u in (b or {}).get("units") or []:
                units.append({"label": str(u.get("label") or "unit"),
                              "recorder": b.get("recorder"),
                              "channel": b.get("channel"),
                              "read": not u.get("unread")})
        out[name] = units
    return out


def how_read(label):
    """What of the unit the camera reads, from its survey label."""
    low = str(label or "").lower()
    return next((what for key, what in HOW if key in low), "its state")


def ac_usage(days, room, unit_kw, duty, read, offpeak_rate):
    """A room's AC over the whole days of `days` ([(date, ledger rows,
    so_far)], today so far left out), a day on average: {days, on_h,
    empty_on_h, measured_kwh, unit_h (a read unit's run hours), night_share
    (of the measured energy, 23:00-07:00), full_days (days with 23+ h on),
    ac_read_h, seen_waste_rs, rs, basis}. None without a whole day."""
    whole = [rows for _d, rows, so_far in days or [] if not so_far]
    mine = [r for rows in whole for r in rows or [] if r.get("room") == room]
    n = len(whole)
    if not n or not mine:
        return None

    def avg(k):
        return sum(float(r.get(k) or 0.0) for r in mine) / n
    each = float(unit_kw or 1.2) * float(duty or 1.0)
    meas = avg("measured_kwh")
    night_rs = sum(sum(float((r.get("hourly_read") or [0.0] * 24)[h])
                       for h in NIGHT_HOURS) for r in mine) / n
    night_kwh = night_rs / float(offpeak_rate) if offpeak_rate else 0.0
    known = [float(r["ac_read_h"]) for r in mine
             if r.get("ac_read_h") is not None]
    return {"days": n, "on_h": avg("on_h"), "empty_on_h": avg("empty_on_h"),
            "measured_kwh": meas,
            "unit_h": (meas / each / read) if read and each else None,
            "night_share": min(1.0, night_kwh / meas) if meas >= 0.05
            else None,
            "full_days": sum(1 for r in mine
                             if float(r.get("on_h") or 0.0) >= FULL_DAY_H),
            "ac_read_h": sum(known) / len(known) if known else None,
            "seen_waste_rs": avg("seen_waste_rs"), "rs": avg("rs"),
            "kwh": avg("kwh"), "basis": mine[-1].get("basis")}


def score(u, read):
    """(value 0-100, band, factors [(name, points, measured, why)], reason)
    -- value None, with the reason, where the data does not support one."""
    if not read:
        return None, None, [], "no camera reads its units"
    if u is None or u["days"] < LEAST_DAYS:
        return None, None, [], "fewer than %d whole days" % LEAST_DAYS
    if u.get("basis") == "always":
        return None, None, [], "cooled on purpose (no alerts): its run is " \
            "taken as the loop's hours, not read"
    if u.get("ac_read_h") is None or u["ac_read_h"] < LEAST_READ_H:
        return None, None, [], ("its state was read %.0f h a day on average "
                                "(under %d)" % (u.get("ac_read_h") or 0.0,
                                                LEAST_READ_H))
    f = []
    uh = u.get("unit_h") or 0.0
    f.append(("Run hours", HEAVY_PTS if uh >= HEAVY_H else
              LONG_PTS if uh >= LONG_H else 0,
              "%.1f h a day for each read unit" % uh,
              "filter and coil service follows run hours"))
    ns = u.get("night_share")
    f.append(("Running at night", NIGHT_PTS if ns is not None and
              ns >= NIGHT_SHARE else 0,
              ("%d%% of its energy between 23:00 and 07:00" % round(100 * ns))
              if ns is not None else "no energy measured",
              "running while the building is closed adds wear and cost"))
    fd = u.get("full_days") or 0
    f.append(("Never switched off", min(FULL_DAY_MAX, FULL_DAY_PTS * fd),
              "%d of %d days on 23 h or more" % (fd, u["days"]),
              "a compressor that never rests wears faster"))
    eh = u.get("empty_on_h") or 0.0
    f.append(("Cooling an empty room", EMPTY_PTS if eh >= EMPTY_H else 0,
              "%.1f h a day with nobody in" % eh,
              "wear with nobody served"))
    value = sum(p for _n, p, _m, _w in f)
    band = next(b for least, b in BANDS if value >= least)
    return value, band, f, None


def ac_profiles(rooms, book, days, duty, offpeak_rate, live=None, ids=None):
    """Every room with AC, most attention first. rooms: rooms_frame rows
    (dicts) of the campus; book: unit_book(); live: {room: {"ac_state",
    "units_on"}} from the latest pass; ids: {room: [3D asset IDs]}."""
    out = []
    for r in rooms:
        if not r.get("has_unit"):
            continue
        name = r["room"]
        count = int(r.get("ac_count") or 1)
        units = book.get(name, [])
        read = min(count, sum(1 for x in units if x["read"]))
        u = ac_usage(days, name, r.get("unit_kw"), duty, read, offpeak_rate)
        value, band, factors, why_none = score(u, read)
        now = (live or {}).get(name) or {}
        out.append({
            "room": name, "campus": _text(r.get("campus")),
            "floor": _text(r.get("floor")), "zone": _text(r.get("zone")),
            "units": count, "read": read,
            "sizes": _text(r.get("ac_sizes")), "tons": r.get("tons_total"),
            "kw": float(r.get("unit_kw") or 1.2) * count,
            "labels": [dict(x, how=how_read(x["label"])) for x in units
                       if x["read"]],
            "cooled_on_purpose": not r.get("alerts", True),
            "usage": u, "score": value, "band": band, "factors": factors,
            "no_score": why_none, "now": now.get("ac_state"),
            "units_on": now.get("units_on"),
            "ids": list((ids or {}).get(name) or [])})
    out.sort(key=lambda p: (p["score"] is None, -(p["score"] or 0),
                            -(p["usage"] or {}).get("kwh", 0.0), p["room"]))
    return out


def summary(profiles, register_rows=None):
    """The page's head: {rooms, units, read, scored, high, medium, assets,
    types} -- register_rows: maintenance.register's rows."""
    types = {}
    for r in register_rows or []:
        types[r.get("asset_type") or "Other"] = types.get(
            r.get("asset_type") or "Other", 0) + int(r.get("count") or 1)
    return {"rooms": len(profiles),
            "history_rooms": sum(1 for p in profiles if p.get("history")),
            "units": sum(p["units"] for p in profiles),
            "read": sum(p["read"] for p in profiles),
            "scored": sum(1 for p in profiles if p["score"] is not None),
            "high": sum(1 for p in profiles if p["band"] == "high"),
            "medium": sum(1 for p in profiles if p["band"] == "medium"),
            "assets": sum(types.values()), "types": types}


# ---------------------------------------------------------------------- HTML
def _esc(s):
    return (str("" if s is None else s).replace("&", "&amp;")
            .replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;"))


def _short(room):
    return str(room or "").replace("140-H ", "")


def _bar(t, value):
    w = max(0, min(100, int(value or 0)))
    c = t["crit"][0] if w >= 50 else t["warn"][0] if w >= 25 else t["good"][0]
    return ('<svg viewBox="0 0 100 6" preserveAspectRatio="none" width="100%%"'
            ' height="6" role="img" aria-label="attention %d of 100" style="'
            'display:block;margin:6px 0 2px"><rect width="100" height="6" '
            'rx="3" fill="%s"/><rect width="%d" height="6" rx="3" fill="%s"/>'
            '</svg>' % (w, t["line"], w, c))


def card(t, p):
    import today_view as tv
    u = p["usage"] or {}
    head = ('<div style="display:flex;gap:8px;justify-content:space-between;'
            'align-items:flex-start;flex-wrap:wrap"><div style="font-weight:700'
            ';font-size:15px;min-width:0">%s</div>%s</div>'
            % (_esc(_short(p["room"])), tv._badge(
                t, {"high": "crit", "medium": "warn", "low": "good"}.get(
                    p["band"], "info"),
                ("attention %d of 100 (%s)" % (p["score"], p["band"]))
                if p["score"] is not None else "not scored")))
    size = "%d unit%s%s" % (p["units"], "" if p["units"] == 1 else "s",
                            (" (%s ton)" % p["sizes"]) if p["sizes"] else "")
    now = {"on": "running now", "off": "off now"}.get(p["now"], "not read now")
    meta = ('<div style="font-size:12px;color:%s;margin:2px 0 6px">%s</div>'
            % (t["muted"], " &middot; ".join(_esc(x) for x in (
                p.get("floor"), p.get("zone"), size,
                "%d read by a camera" % p["read"], now) if x)))
    body = []
    if p["labels"]:
        body.append('<div style="font-size:12.5px;margin:2px 0 6px">%s</div>'
                    % "<br>".join("%s <span style=\"color:%s\">&middot; %s, "
                                  "%s ch %s</span>" % (
                                      _esc(x["label"]), t["muted"],
                                      _esc(x["how"]), _esc(x["recorder"]),
                                      _esc(x["channel"]))
                                  for x in p["labels"]))
    if p["score"] is not None:
        body.append(_bar(t, p["score"]))
        body.append('<table style="width:100%%;border-collapse:collapse;'
                    'font-size:12.5px;margin-top:4px">%s</table>' % "".join(
                        '<tr><td style="padding:3px 6px 3px 0;vertical-align:'
                        'top"><b>%s</b><br><span style="color:%s">%s</span>'
                        '</td><td style="padding:3px 0;vertical-align:top">%s'
                        '</td><td style="padding:3px 0 3px 6px;text-align:'
                        'right;vertical-align:top;font-weight:700;white-space:'
                        'nowrap">+%d</td></tr>' % (
                            _esc(name), t["muted"], _esc(why), _esc(shown),
                            pts) for name, pts, shown, why in p["factors"]))
    else:
        body.append('<div style="font-size:12.5px;color:%s">No attention '
                    'score: %s.</div>' % (t["muted"], _esc(p["no_score"])))
    if u:
        bits = []
        if p["read"]:
            bits.append("%.1f h a day seen running" % u["on_h"])
            bits.append("%.0f kWh a day measured" % u["measured_kwh"])
            if u.get("ac_read_h") is not None:
                bits.append("state read %.0f h a day" % u["ac_read_h"])
        else:
            bits.append("about %.0f kWh a day, %s (an estimate)" % (
                u["kwh"], "cooled round the clock" if p.get("cooled_on_purpose")
                else "assumed from people and the day's heat"))
        bits.append("over the last %d whole days" % u["days"])
        body.append('<div style="font-size:12px;color:%s;margin-top:6px">%s'
                    '</div>' % (t["muted"], _esc(" · ".join(bits))))
    hist = p.get("history") or []
    if hist:
        n_c = sum(1 for e in hist if e["kind"] == "complaint")
        n_j = len(hist) - n_c
        body.append(
            '<div style="font-size:12.5px;margin-top:8px"><b>Maintenance '
            'history</b> <span style="color:%s">from the facilities WhatsApp '
            'groups, as reported: %d complaint%s, %d job%s done</span>%s</div>'
            % (t["muted"], n_c, "" if n_c == 1 else "s", n_j,
               "" if n_j == 1 else "s", "".join(
                   '<div style="margin-top:3px">%s &middot; %s%s &middot; %s'
                   '</div>' % (e["ts"].strftime("%d %b %Y"), _esc(e["kind"]),
                               (" " + _esc(e["cid"])) if e.get("cid") else "",
                               _esc(str(e["text"])[:110]))
                   for e in hist[:3])))
    if p["ids"]:
        body.append('<div style="font-size:11.5px;color:%s;margin-top:4px">'
                    'In the 3D: %s</div>' % (t["muted"],
                                             _esc(", ".join(p["ids"]))))
    return tv._card(t, head + meta + "".join(body))


def page(mode, profiles, s, campus, when, energy_assets=None):
    """The Assets page's HTML: the head, the ACs by attention, the rooms no
    camera reads, the energy assets, and how the score works."""
    import today_view as tv
    t = tv._t(mode)
    out = ['<div style="font-size:12px;color:%s;margin:2px 0 6px">Assets '
           '&middot; %s &middot; %s</div>' % (t["muted"], _esc(campus),
                                              _esc(when))]
    need = s["high"] + s["medium"]
    out.append('<div style="font-size:clamp(19px,5vw,24px);font-weight:700;'
               'line-height:1.3;margin:6px 0 6px;color:%s">%s</div>'
               % (t["t1"], _esc(
                   "%d AC room%s: %d need%s a look" % (
                       s["rooms"], "" if s["rooms"] == 1 else "s", need,
                       "s" if need == 1 else "") if s["scored"] else
                   "%d AC rooms: none can be scored yet" % s["rooms"])))
    hist = (" Maintenance history: for %d room%s, from the facilities "
            "WhatsApp groups as reported; Odoo not connected; nothing made "
            "up." % (s["history_rooms"], "" if s.get("history_rooms") == 1
                     else "s")) if s.get("history_rooms") else \
        " Maintenance history: not connected (Odoo), never made up."
    out.append('<div style="font-size:14.5px;color:%s;margin:0 0 8px">%s'
               '</div>' % (t["t2"], _esc(
                   "%d units in the rooms with a camera (the rooms without one "
                   "are not here); it reads %d of them, and %d room%s can be "
                   "scored. %d assets in the 3D's register."
                   % (s["units"], s["read"], s["scored"],
                      "" if s["scored"] == 1 else "s", s["assets"]) + hist)))

    def title(text, sub=""):
        return ('<div style="display:flex;gap:10px;align-items:baseline;'
                'flex-wrap:wrap;margin:18px 0 8px"><span style="font-size:17px;'
                'font-weight:720;color:%s">%s</span><span style="font-size:'
                '12px;color:%s">%s</span></div>' % (t["t1"], _esc(text),
                                                    t["muted"], _esc(sub)))
    scored = [p for p in profiles if p["score"] is not None]
    rest = [p for p in profiles if p["score"] is None]
    if scored:
        out.append(title("Air conditioners by attention", "rule-based from "
                         "their measured use; not a failure prediction"))
        out.append('<div style="display:grid;gap:10px;grid-template-columns:'
                   'repeat(auto-fill,minmax(min(100%%,330px),1fr))">%s</div>'
                   % "".join(card(t, p) for p in scored))
    if rest:
        out.append(title("Not scored", "no camera reads them, or not read "
                         "long enough — unknown, never fine"))
        out.append('<div style="display:grid;gap:10px;grid-template-columns:'
                   'repeat(auto-fill,minmax(min(100%%,330px),1fr))">%s</div>'
                   % "".join(card(t, p) for p in rest))
    if energy_assets:
        rows = "".join(
            '<div style="display:flex;gap:10px;justify-content:space-between;'
            'padding:6px 0;border-bottom:1px solid %s;font-size:13.5px"><span>'
            '<b>%s</b><br><span style="font-size:12px;color:%s">%s</span>'
            '</span><span style="white-space:nowrap;font-weight:650">%s</span>'
            '</div>' % (t["line"], _esc(a["name"]), t["muted"],
                        _esc(a.get("note", "")), _esc(a.get("value", "")))
            for a in energy_assets)
        out.append(title("Energy assets", "the solar array and the meters"))
        out.append(tv._card(t, rows))
    out.append(
        '<details style="margin:14px 0 4px"><summary style="cursor:pointer;'
        'font-weight:650">How the attention score works</summary><div style="'
        'font-size:13px;line-height:1.6;color:%s;margin-top:6px">Four rules '
        'over what a camera measured, each with its points: run hours a day '
        'for each read unit (%g h or more +%d, %g h or more +%d); %d%% or '
        'more of its energy between 23:00 and 07:00 +%d; +%d for each day on '
        '%g h or more (at most +%d); %g h or more a day cooling an empty room '
        '+%d. %d or more is high, %d or more medium. Scored only where a '
        'camera reads the unit, on %d+ whole days, its state read %g+ hours '
        'a day. Not counted, because the system has no source for them: %s. '
        'It says where to look first; it does not predict a failure.</div>'
        '</details>' % (t["muted"], HEAVY_H, HEAVY_PTS, LONG_H, LONG_PTS,
                        round(NIGHT_SHARE * 100), NIGHT_PTS, FULL_DAY_PTS,
                        FULL_DAY_H, FULL_DAY_MAX, EMPTY_H, EMPTY_PTS,
                        BANDS[0][0], BANDS[1][0], LEAST_DAYS, LEAST_READ_H,
                        _esc("; ".join(UNAVAILABLE))))
    return "".join(out)
