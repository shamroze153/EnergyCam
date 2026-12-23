"""Cut the bill (23 Dec 2026): "what if?" played on the building itself.

Shamroze, of six ideas: "Value wali cheez bnado, koi mazedar". A real
K-Electric bill (one month's, or the last twelve together) stands before the
3D building as piles of coins. Four things can be moved -- how cold the ACs
are set, panels on the roof, the ACs that run with nobody in, the peak over
the sanctioned load -- and the coins they save fly over to a second pile.

Every rupee on it is of the period chosen, and each rests on something of
this project's own:

* The ACs' setting: units = base + k x degree-days over the campus's bills
  (karachi_heat.fit); set a degree warmer, the same days give a degree less
  each. The ACs are taken as set to 24 C now (nobody has measured it).
* The panels: what 140-H's 63.85 kW made in its last whole month typed in,
  for the sun that fell on Karachi that month (karachi_sun.csv, Open-Meteo),
  put to each bill's own days. At most half of a bill's units: nothing is
  made after dark. What panels cost is not in it.
* Empty rooms: the share of the seen ACs' running that was with nobody in
  over the last seven whole days, taken of the bill's cooling part.
* The peak: the kW over the sanctioned load in the latest bill x Rs 1,250.

A rupee a unit is the bill's own, never above the latest bill's without its
fixed charge (save_ideas.variable_rate). All of it is an estimate, and the
page says so. Rooms and bills only, never a person.

A layer over the 3D as "Ask the building" is: cut_bill.js takes the 3D only
through window.twinScene, and script_tag() is added by one guarded line in
twin_rooms.page(). Pure: no Streamlit, no database.
"""
import os

import campus_bills as cb
import karachi_heat as kh
import let_pass
import save_ideas as si

JS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "cut_bill.js")

KWP = si.SOLAR_KWP["140-H"]         # one roof's worth, as 140-H's
NOW_C, COLD_C, WARM_C = 24, 22, 28  # what the ACs are taken as set to; the ends
DAY_SHARE = 0.5                     # of a bill's units, at most by the panels
SOLAR_MONTH = "2026-10"             # 140-H's panels: in its bills from here on
BEHIND, PROOF = "140-H no. 1", ("2025-11", "2026-11")  # their meter, a year apart


def _sun_of(sun, a, b):
    """The sun of the days a to b (dates), kWh on a square metre; None with
    under 25 of them known (the days missing are taken as the others)."""
    from datetime import timedelta
    got, day, n = [], a, 0
    while day <= b:
        v = sun.get(day.isoformat())
        if v is not None:
            got.append(v)
        n += 1
        day += timedelta(days=1)
    return sum(got) / len(got) * n if len(got) >= 25 else None


def yield_kw(made, sun, kwp=KWP):
    """(month, kWh a kW of panels makes for each kWh/m2 of sun), from the
    latest whole month 140-H's panels were typed in for, or None."""
    from calendar import monthrange
    from datetime import date
    for month in sorted(made or {}, reverse=True):
        y, m = map(int, month.split("-"))
        s = _sun_of(sun, date(y, m, 1), date(y, m, monthrange(y, m)[1]))
        if s and made[month]:
            return month, float(made[month]) / kwp / s
    return None


def campuses(campus):
    return ["141-C", "141-D"] if str(campus).startswith("141") else ["140-H"]


def data(campus, rows, temps, sun=None, made=None, idle=None, last=12):
    """What cut_bill.js is given, or None without bills or the heat:
    {"months": [{"k", "name", "catch"}], oldest first,
     "of": [{"c", "over", "months": [{"u", "rs", "rate",
             "cool": {"22".."28": units}, "sun": kWh a kW | None}]}],
     "kwp", "idle": {"share", "span"} | None, "yield": "Nov 26" | None,
     "made": its units, "proof": [units a year before, units] | None,
     "peak": "Nov 26", "over_kw", "over_m", "have": first bill with panels | None}
    idle: {"share": of the seen ACs' running with nobody in, "span": days}."""
    rows = cb.mark_catch_ups([dict(r) for r in rows or []])
    if not rows or not temps:
        return None
    names = campuses(campus)
    mons = {c: cb._months(rows, c) for c in names}
    every = sorted(set.intersection(*[set(m) for m in mons.values()]))
    keys = []
    for k in every:
        if kh.cdd(k, temps) is not None and all(mons[c][k][0] > 0
                                                for c in names):
            keys.append(k)
    keys = keys[-last:]
    if not keys:
        return None
    got = yield_kw(made, sun or {})
    behind = {r["month"]: r["units"] for r in rows if r["meter"] == BEHIND}
    # (a bill typed in from its front has no MDI: the latest that has one
    # says the peak, and what of a bill is the fixed charge)
    full = {c: [r for r in rows if r["campus"] == c and r["month"] <= max(
        [x["month"] for x in rows if x["campus"] == c and x.get("mdi_kw")]
        or ["9999"])] for c in names}
    newest = {c: max(r["month"] for r in full[c]) for c in names}
    over = [r for c in names for r in full[c] if r["month"] == newest[c]
            and r.get("mdi_kw") and r["sanctioned_kw"]
            and r["mdi_kw"] > r["sanctioned_kw"]]
    of = []
    for c in names:
        f, rate = kh.fit(rows, c, temps), si.variable_rate(full[c], c)
        if not f or not rate or f["k"] <= 0:
            return None
        months = []
        for k in keys:
            u, rs, _ = mons[c][k]
            cool = {str(t): round(min(u, f["k"] * kh.cdd(
                k, temps, kh.BASE_C + t - NOW_C)))
                for t in range(COLD_C, WARM_C + 1)}
            s = _sun_of(sun or {}, *kh.period(k)) if got else None
            have = c == "140-H" and k >= SOLAR_MONTH
            months.append({
                "u": round(u), "rs": round(rs),
                "rate": round(min(rate, rs / u), 2), "cool": cool,
                "sun": None if s is None or have else round(s * got[1], 1)})
        of.append({"c": c, "months": months, "over": round(sum(
            r["mdi_kw"] - r["sanctioned_kw"] for r in over
            if r["campus"] == c) * si.FIXED_RS_KW)})
    share = float((idle or {}).get("share") or 0)
    return {
        "months": [{"k": k, "name": cb.label(k), "catch": any(
            mons[c][k][2] for c in names)} for k in keys],
        "of": of, "kwp": KWP,
        "idle": {"share": round(share, 4), "span": idle.get("span") or ""}
        if share > 0 else None,
        "yield": cb.label(got[0]) if got else None, "day": DAY_SHARE,
        "made": round(made[got[0]]) if got else None,
        "proof": [round(behind[k]) for k in PROOF]
        if all(behind.get(k) for k in PROOF) else None,
        "peak": cb.label(max([r["month"] for r in over]
                             or newest.values())), "over_kw": round(sum(
            r["mdi_kw"] - r["sanctioned_kw"] for r in over)),
        "over_m": len(over),
        "have": cb.label(SOLAR_MONTH) if "140-H" in names else None}


def saved(d, pick=None, t=NOW_C, kw=0.0, idle=False, peak=False):
    """The rupees of the period: {"bill", "saved", "ac", "sun", "idle",
    "peak"}; pick: the months' places in d["months"] (None: all). The same
    sums as cut_bill.js (walk_tools/cut_try.py holds the two together)."""
    pick = range(len(d["months"])) if pick is None else pick
    out = dict.fromkeys(("bill", "ac", "sun", "idle", "peak"), 0.0)
    for c in d["of"]:
        for i in pick:
            m = c["months"][i]
            cool = m["cool"][str(t)]
            ac = m["cool"][str(NOW_C)] - cool
            no = d["idle"]["share"] * cool if idle and d["idle"] else 0.0
            pv = 0.0 if m["sun"] is None else max(0.0, min(
                kw / len(d["of"]) * m["sun"], DAY_SHARE * (m["u"] - ac - no)))
            out["bill"] += m["rs"]
            out["ac"] += ac * m["rate"]
            out["idle"] += no * m["rate"]
            out["sun"] += pv * m["rate"]
            out["peak"] += c["over"] if peak else 0
    out["saved"] = out["ac"] + out["sun"] + out["idle"] + out["peak"]
    return out


def idle_share(days, span=""):
    """{"share", "span"} of the week's finished days [(date, ledger, so far)]
    (energy_rooms): of what the ACs a camera reads used, the part with nobody
    in; None where nothing was seen running."""
    run = waste = 0.0
    for _, rows, so_far in days or []:
        for r in () if so_far else rows or []:
            run += float(r.get("measured_kwh") or 0)
            waste += float(r.get("seen_waste_kwh") or 0)
    return {"share": min(1.0, waste / run), "span": span} \
        if run > 0 and waste > 0 else None


def script_tag():
    """The layer for twin_rooms.page(), or "" when its file cannot be read
    (the 3D is then exactly as before)."""
    try:
        with open(JS, encoding="utf-8") as fh:
            js = fh.read()
    except Exception:  # noqa: BLE001 -- never in the 3D's way
        let_pass.note()
        return ""
    return ('<script type="module">\n' + js.replace("</script", "<\\/script")
            + "\n</script>\n")
