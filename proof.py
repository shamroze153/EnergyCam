"""Proof of a saving: before and after the alerts, from what the cameras saw.

3 Dec 2026 (Shamroze: "apni ranking khud behtar bnalo"): the weakest
point of the product was that it could not show a saving -- only what
waste it sees. Since 3 Dec 10:02 the loop mails him when a camera sees an
AC running in an empty room (alerts.Alerter, seen_only) and again when it
sees it off. Whether that changes anything shows in one place: how long
an empty room's AC, seen running by a camera, stays on.

An *episode* is a stretch in which a camera-read room is empty and its
unit is read ON -- from the first such row to the first row that is not
(people back, or the unit read off). Its minutes are the minutes the
loop was watching (heartbeat), so a laptop asleep adds nothing. Only
rooms a camera reads and whose alerts are on (never a server room).

The comparison is honest by construction:
  * the same rooms on both sides (rooms with a reading before and after);
  * per day, not totals (the two sides are not the same length);
  * "too early to say" until the after side has LEAST_DAYS days;
  * no "saved" word: a change is said as a change, the money as the
    ledger's own seen-waste rupees a day, before and after.

Pure functions; the dashboard caches and draws (rooms_dashboard
cached_proof, the Savings & peak tab).
"""
from datetime import timedelta

import pandas as pd

# When the closed-loop alerts began (the loop restarted with --alerts).
ALERTS_SINCE = pd.Timestamp("2026-12-03 10:02", tz="Asia/Karachi")
LEAST_DAYS = 5          # after-days before a verdict
SAME_WITHIN = 0.15      # +-15%: "about the same"
LONG_MIN = 60           # an episode this long is "left on for an hour+"


def _overlap(a, b, alive):
    """Minutes of [a, b) inside the watched spans (None: all of it)."""
    if alive is None:
        return (b - a).total_seconds() / 60.0
    s = 0.0
    for x, y in alive:
        lo, hi = max(a, x), min(b, y)
        if hi > lo:
            s += (hi - lo).total_seconds()
    return s / 60.0


def episodes(events, rooms, until, alive=None, least_min=1.0):
    """[{room, start, end, minutes}] -- every stretch in which a room of
    `rooms` was empty with its unit read ON, oldest first. events: room
    rows (timestamp, room, status, ac_state), any order; until: where an
    open stretch ends; alive: [(from, to)] the loop was watching, or None.
    A stretch under `least_min` watched minutes is left out (a blip)."""
    out = []
    if events is None or not len(events):
        return out
    want = set(rooms)
    mine = events[events["room"].isin(want)].sort_values(
        ["room", "timestamp"], kind="stable")
    for room, rows in mine.groupby("room", sort=False):
        stamps = list(rows["timestamp"])
        on = [(s == "empty" and a == "on") for s, a in
              zip(rows["status"], rows["ac_state"])]
        start = None
        for i, t in enumerate(stamps):
            if on[i] and start is None:
                start = t
            elif not on[i] and start is not None:
                m = _overlap(start, t, alive)
                if m >= least_min:
                    out.append({"room": room, "start": start, "end": t,
                                "minutes": m})
                start = None
        if start is not None and until > start:
            m = _overlap(start, until, alive)
            if m >= least_min:
                out.append({"room": room, "start": start, "end": until,
                            "minutes": m, "open": True})
    out.sort(key=lambda e: e["start"])
    return out


def first_read(events, rooms):
    """{room: the first row with an AC reading} -- a unit calibrated on
    26 Nov has no "before" earlier than that, and its days before the
    alerts are counted from there, not from the history's start."""
    out = {}
    if events is None or not len(events):
        return out
    r = events[events["room"].isin(set(rooms)) & events["ac_state"].notna()]
    for room, t in r.groupby("room")["timestamp"].min().items():
        out[room] = t
    return out


def _side(eps, days_by_room):
    """One side: episodes per day and hours per day added up room by room
    (each over its own days), the median and the long ones over all."""
    mins = sorted(e["minutes"] for e in eps)
    n = len(mins)

    def q(p):
        return mins[min(n - 1, int(p * n))] if n else None
    per_day = hours = 0.0
    for room, d in days_by_room.items():
        mine = [e["minutes"] for e in eps if e["room"] == room]
        per_day += len(mine) / d
        hours += sum(mine) / 60.0 / d
    return {"n": n, "days": max(days_by_room.values() or [0.0]),
            "per_day": per_day if days_by_room else None,
            "hours_per_day": hours if days_by_room else None,
            "median": q(0.5), "p75": q(0.75),
            "long_share": (sum(1 for m in mins if m >= LONG_MIN) / float(n))
            if n else None}


def compare(eps, first, now, cut=ALERTS_SINCE, least=LEAST_DAYS,
            since=None):
    """Before and after `cut`, per day, on the rooms seen on both sides.
    first: where the history begins; since: {room: its first AC reading}
    (first_read) -- a room's before-days start at the later of the two.
    Returns {before, after, rooms, verdict, after_days} -- verdict "too
    early", "shorter", "longer" or "about the same" (the median episode,
    within SAME_WITHIN)."""
    since = since or {}
    a_days = max((now - cut).total_seconds() / 86400.0, 0.0)
    b_by = {}
    # every room read a day or more before the cut -- with episodes or
    # without (a room that had none before and some since counts too)
    for room in set(since) | {e["room"] for e in eps}:
        start = max(first, since.get(room, first))
        d = (cut - start).total_seconds() / 86400.0
        if d >= 1.0:                       # a day at least to compare with
            b_by[room] = d
    both = sorted(b_by)
    before = [e for e in eps if e["start"] < cut and e["room"] in b_by]
    after = [e for e in eps if e["start"] >= cut and e["room"] in b_by]
    b = _side(before, {r: b_by[r] for r in both})
    a = _side(after, {r: a_days for r in both} if a_days > 0 else {})
    if a_days < least or not b["n"]:
        verdict = "too early"
    elif not a["n"]:
        verdict = "none since"
    else:
        r = a["median"] / b["median"] if b["median"] else 1.0
        verdict = ("shorter" if r < 1 - SAME_WITHIN else
                   "longer" if r > 1 + SAME_WITHIN else "about the same")
    return {"before": b, "after": a, "rooms": sorted(both),
            "verdict": verdict, "after_days": a_days}


def money(days_totals, cut=ALERTS_SINCE):
    """The ledger's seen-waste rupees a day, before and after `cut`:
    days_totals [(date, totals dict, so_far)], so_far days left out.
    {before, after, before_days, after_days} -- None for a side with no
    whole day."""
    cut_d = cut.date()
    whole = [(d, t) for d, t, so in days_totals if not so]
    b = [t for d, t in whole if d < cut_d]
    a = [t for d, t in whole if d >= cut_d]

    def avg(side, key):
        return sum(t.get(key, 0.0) for t in side) / len(side) if side \
            else None
    return {"before": avg(b, "seen_waste_rs"),
            "after": avg(a, "seen_waste_rs"),
            "before_kwh": avg(b, "seen_waste_kwh"),
            "after_kwh": avg(a, "seen_waste_kwh"),
            "before_days": len(b), "after_days": len(a)}


def _m(x):
    if x is None:
        return "&mdash;"
    x = float(x)
    return "%d min" % round(x) if x < 90 else "%.1f h" % (x / 60.0)


def page(mode, cmp, rs=None, cut=ALERTS_SINCE):
    """The card: before and after the alerts, said as a change."""
    dark = mode == "dark"
    t1, muted = ("#f2f4f5", "#9aa5ad") if dark else ("#14181c", "#5d6870")
    card = "#1b2126" if dark else "#ffffff"
    line = "#2b333a" if dark else "#e3e7ea"
    b, a = cmp["before"], cmp["after"]
    tone = {"shorter": ("#2a9d63", "Shorter since the alerts"),
            "longer": ("#e5484d", "Longer since the alerts"),
            "about the same": ("#c98500", "About the same since the alerts"),
            "none since": ("#2a9d63", "None seen since the alerts"),
            "too early": ("#6e7b82", "Too early to say")}[cmp["verdict"]]
    rows = [("Times a seen AC ran in an empty room, a day",
             "%.1f" % b["per_day"] if b["per_day"] is not None else "&mdash;",
             "%.1f" % a["per_day"] if a["per_day"] is not None else "&mdash;"),
            ("How long it usually stayed on (median)", _m(b["median"]),
             _m(a["median"])),
            ("One in four stayed on longer than", _m(b["p75"]), _m(a["p75"])),
            ("Left on an hour or more", "%d%%" % round(100 * b["long_share"])
             if b["long_share"] is not None else "&mdash;",
             "%d%%" % round(100 * a["long_share"])
             if a["long_share"] is not None else "&mdash;"),
            ("Hours of it a day", "%.1f" % b["hours_per_day"]
             if b["hours_per_day"] is not None else "&mdash;",
             "%.1f" % a["hours_per_day"]
             if a["hours_per_day"] is not None else "&mdash;")]
    if rs and rs.get("before") is not None:
        rows.append(("Its rupees a day (the ledger, whole days)",
                     "Rs %s" % format(int(round(rs["before"])), ","),
                     "Rs %s" % format(int(round(rs["after"])), ",")
                     if rs.get("after") is not None else "&mdash;"))
    if rs and rs.get("before_kwh") is not None:
        import carbon
        rows.append(("Its CO₂ a day (grid factor, carbon.py)",
                     carbon.label(rs["before_kwh"]) or "&mdash;",
                     (carbon.label(rs["after_kwh"]) or "none")
                     if rs.get("after_kwh") is not None else "&mdash;"))
    body = "".join(
        '<tr><td style="padding:6px 8px;color:%s">%s</td><td style="padding:'
        '6px 8px;text-align:right;font-variant-numeric:tabular-nums">%s</td>'
        '<td style="padding:6px 8px;text-align:right;font-weight:650;'
        'font-variant-numeric:tabular-nums">%s</td></tr>' % (muted, k, x, y)
        for k, x, y in rows)
    note = ("%d room%s a camera reads, the same on both sides; %.0f days "
            "before, %.1f after. A change, not yet a verified saving: %s"
            % (len(cmp["rooms"]), "" if len(cmp["rooms"]) == 1 else "s",
               b["days"], cmp["after_days"],
               "the after side needs %d days." % LEAST_DAYS
               if cmp["verdict"] == "too early" else
               "other things changed too (weather, people, calibrations)."))
    return (
        '<div style="background:%s;border:1px solid %s;border-radius:14px;'
        'padding:14px 16px;margin:14px 0;color:%s">'
        '<div style="display:flex;flex-wrap:wrap;gap:8px;align-items:center;'
        'justify-content:space-between"><div style="font-weight:720;'
        'font-size:1.05rem">Proof: before and after the alerts</div>'
        '<span style="font-size:12px;font-weight:650;padding:3px 10px;'
        'border-radius:99px;background:%s22;color:%s">%s</span></div>'
        '<div style="font-size:12.5px;color:%s;margin:4px 0 8px">How long an '
        'empty room’s AC, seen running by a camera, stayed on -- before '
        'the alerts began (%s) and since.</div>'
        '<div style="overflow-x:auto"><table style="width:100%%;border-'
        'collapse:collapse;font-size:13.5px"><tr><th></th><th style="text-'
        'align:right;padding:4px 8px;color:%s;font-weight:600">Before</th>'
        '<th style="text-align:right;padding:4px 8px;color:%s;font-weight:'
        '600">Since</th></tr>%s</table></div>'
        '<div style="font-size:12px;color:%s;margin-top:8px">%s</div></div>'
        % (card, line, t1, tone[0], tone[0], tone[1], muted,
           cut.strftime("%d %b %H:%M"), muted, muted, body, muted, note))
