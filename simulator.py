"""Building Scenario Simulator (3 Dec 2026 night, the master prompt's Phase 5).

"What would happen if ...", worked out from the building's own recorded
figures, and always said to be a simulation: nothing here is a reading,
and nothing is ever written back to the live records.

Three scenarios, each a baseline (what was recorded) beside the scenario:
  * an AC policy -- an empty room's AC, seen running by a camera, switched
    off within N minutes: every recorded stretch of "empty with its unit
    seen on" (proof.episodes) cut to N minutes; the minutes saved at one
    unit's draw (rated kW x duty, the cautious count the AC ledger uses)
    and the off-peak tariff (peak hours would save more);
  * a tariff change -- the AC ledger's average day of all units (an
    estimate where no camera reads a unit) at the new rate;
  * workforce growth -- N more employees spread like today's demand: each
    floor's seats needed (the busiest moment 4 days in 5 +15%,
    floor_intel) scaled by the headcount, against the seats it has.
Layout, fire routes and furniture are never assumed: a floor short of
seats is a floor to look at, not a plan.

Pure: no Streamlit, no database (rooms_dashboard.show_simulator gathers).
"""
import math

BANNER = "SIMULATION — NOT ACTUAL BUILDING DATA"


def ac_policy(episodes, off_after_min, kw_each, rate, days):
    """An AC switched off within off_after_min of a room going empty with
    it running. episodes: [{room, minutes}] (proof.episodes) over `days`
    days; kw_each: one unit's draw, a number or {room: kW}. Returns
    {baseline_h, scenario_h, saved_h, saved_kwh, saved_rs, month_rs,
    month_kwh, episodes, rooms, by_room [(room, Rs a month)]} -- a month at
    the same pace; None without a day."""
    if not days:
        return None

    def kw(room):
        return float(kw_each.get(room, 0.0)) if isinstance(kw_each, dict) \
            else float(kw_each)
    cut = max(0.0, float(off_after_min))
    base = sum(float(e["minutes"]) for e in episodes) / 60.0
    scen = sum(min(float(e["minutes"]), cut) for e in episodes) / 60.0
    per = {}
    for e in episodes:
        per[e["room"]] = per.get(e["room"], 0.0) + max(
            0.0, float(e["minutes"]) - cut) / 60.0
    saved = base - scen
    kwh = sum(h * kw(r) for r, h in per.items())
    rs = kwh * float(rate)
    return {"baseline_h": base, "scenario_h": scen, "saved_h": saved,
            "saved_kwh": kwh, "saved_rs": rs, "month_rs": rs * 30.0 / days,
            "month_kwh": kwh * 30.0 / days, "episodes": len(episodes),
            "rooms": len(per), "days": days,
            "by_room": sorted(((r, h * kw(r) * rate * 30.0 / days)
                               for r, h in per.items() if h > 0),
                              key=lambda x: -x[1])}


def tariff(bills, change_pct):
    """The electricity bills at a tariff changed by change_pct: each
    meter's latest bill (bills: [{meter, period, units, amount_rs}], the
    K-Electric bills typed in), the units the same. The meters' bills, not
    the AC estimate (which runs high where no camera reads a unit)."""
    rows = [b for b in bills or [] if b.get("amount_rs")]
    if not rows:
        return None
    k = float(change_pct) / 100.0
    base = sum(float(b["amount_rs"]) for b in rows)
    return {"baseline_month": base, "scenario_month": base * (1.0 + k),
            "change_month": base * k, "meters": [
                (b["meter"], b.get("period"), float(b["amount_rs"]),
                 float(b["amount_rs"]) * (1.0 + k)) for b in rows]}


def workforce(floors, add, headcount):
    """N more employees: each floor's seats needed scaled by (1 + N /
    headcount), against its seats. floors: {key: {name, seats,
    seats_needed}} (floor_intel); headcount: today's office staff. None
    where the headcount is not known (no scaling is guessed)."""
    if not headcount or add is None:
        return None
    k = 1.0 + float(add) / float(headcount)
    out = []
    for f in floors.values():
        need, seats = f.get("seats_needed"), f.get("seats")
        if need is None or not seats:
            continue
        new = int(math.ceil(float(need) * k))
        out.append({"floor": f.get("name"), "seats": int(seats),
                    "need_now": int(need), "need": new,
                    "spare": int(seats) - new})
    return {"factor": k, "floors": out,
            "short": [f["floor"] for f in out if f["spare"] < 0]}


# ---------------------------------------------------------------------- HTML
def _esc(s):
    return (str("" if s is None else s).replace("&", "&amp;")
            .replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;"))


def _rs(v):
    return "Rs " + format(int(round(v)), ",")


def page(mode, ac=None, tf=None, wf=None, inputs=None, notes=None):
    """The simulator's results: the banner, then each scenario's baseline
    beside its result and how it is worked out."""
    import today_view as tv
    t = tv._t(mode)
    inputs = inputs or {}
    out = ['<div style="margin:6px 0 12px;padding:10px 14px;border-radius:12px;'
           'border:2px dashed %s;color:%s;font-weight:760;letter-spacing:.04em;'
           'font-size:13px;text-align:center">%s</div>'
           % (t["warn"][0], t["warn"][0], _esc(BANNER))]

    def block(title, rows, how):
        body = "".join(
            '<div style="display:flex;justify-content:space-between;gap:10px;'
            'padding:5px 0;border-bottom:1px solid %s;font-size:13.5px"><span>'
            '%s</span><b style="white-space:nowrap">%s</b></div>'
            % (t["line"], _esc(k), _esc(v)) for k, v in rows)
        return tv._card(t, '<div style="font-weight:720;font-size:15px;'
                           'margin-bottom:6px">%s</div>%s<div style="font-'
                           'size:12px;color:%s;margin-top:6px">%s</div>'
                        % (_esc(title), body, t["muted"], _esc(how)))
    if ac is not None:
        rows = [("Recorded: AC seen running in empty rooms",
                 "%.1f h over %d days" % (ac["baseline_h"], ac["days"])),
                ("With the policy", "%.1f h" % ac["scenario_h"]),
                ("Hours saved", "%.1f h (%d stretches, %d rooms)" % (
                    ac["saved_h"], ac["episodes"], ac["rooms"])),
                ("A month at this pace", "%s (%s kWh)" % (
                    _rs(ac["month_rs"]), format(int(round(ac["month_kwh"])),
                                                ",")))]
        rows += [("  " + r, _rs(v) + " a month") for r, v in ac["by_room"][:5]]
        out.append(block(
            "AC off within %s minutes of a room going empty"
            % inputs.get("off_after", "?"), rows,
            "Every stretch a camera saw a unit running in an empty room "
            "(the last %d days), cut to the minutes chosen; one unit's draw "
            "(rated kW x duty) at the off-peak rate -- peak hours would save "
            "more. Only units a camera reads; the rest are not counted."
            % ac["days"]))
    if tf is not None:
        rows = [("%s (%s)" % (m, p or "latest bill"), "%s -> %s" % (
            _rs(a), _rs(b))) for m, p, a, b in tf["meters"]]
        rows += [("The bills together", "%s -> %s" % (
            _rs(tf["baseline_month"]), _rs(tf["scenario_month"]))),
            ("Difference a month", _rs(tf["change_month"]))]
        out.append(block(
            "Tariff %+g%%" % inputs.get("tariff", 0), rows,
            "Each meter's latest K-Electric bill as typed in, the same units "
            "at the changed tariff (taxes and fixed charges scaled alike -- "
            "a simplification)."))
    if wf is not None:
        rows = [(f["floor"], "%d needed of %d seats (now %d)%s" % (
            f["need"], f["seats"], f["need_now"],
            " -- %d short" % -f["spare"] if f["spare"] < 0 else ""))
            for f in wf["floors"]]
        out.append(block(
            "%s more employees" % inputs.get("add", "?"), rows or
            [("Floors", "no floor with seats and a history")],
            "Each floor's seats needed (the busiest moment 4 days in 5 "
            "+15%%) scaled by %.2f (the new headcount over today's), against "
            "the seats on HR's sheet in rooms the cameras watch. Layout and "
            "fire routes are not checked." % wf["factor"]))
    for n in notes or []:
        out.append('<div style="font-size:12.5px;color:%s;margin:6px 0">%s'
                   '</div>' % (t["muted"], _esc(n)))
    return "".join(out)
