"""Ways to save, from the bills, the heat and 140-H's own panels (17 Dec).

Claude's ideas 1, 3, 5 and 6 (Shamroze: "kro na ye sb bhi"), as short
estimates, each saying what it rests on:

* ACs 2 C warmer in summer (24 -> 26 C): each campus's heat fit
  (karachi_heat.fit) gives the units of one cooling degree-day; a warmer
  setting is taken as two fewer degree-days a day over a summer bill. An
  estimate, said so.
* Solar at 141-C / 141-D the size of 140-H's (63.85 kW): what 140-H's panels
  made in their latest whole month (solar_daily; November 2026 6,380 kWh,
  while 140-H's meter 1 fell about as much against a year before), at each
  campus's rupees a unit less the fixed charge.
* MDI over the sanctioned load: the fixed charge is the MDI x Rs 1,250 a
  month (A2-B); the kW over sanction priced so.
* An AC running while it is cool outside (COOL): seen by the cameras, priced at
  the bills' own rupees a unit.
* Meters billed with no units: their rupees a year (the FM team's call to
  ask KE to close them).

Pure: no Streamlit, no database.
"""
import campus_bills as cb

FIXED_RS_KW = 1250
WARMER_C = 2.0
# 23 Dec: what the units a camera reads used while it was cooler outside than any
# AC is set, by the hour's temperature (Open-Meteo) and the rating x ac_duty:
# 97 of 1,150 kWh in 22 days. Measured once, so its dates are said with it.
COOL = {"when": "1 to 22 December 2026", "under": 22, "hours": "10 pm to 9 am",
        "kwh": {"140-H": 51.0, "141-C": 46.0}, "of": 1150.0}
SOLAR_KWP = {"140-H": 63.85}       # rooms.yaml assumptions: solar_kw


def variable_rate(rows, campus):
    """Rupees a unit of the campus's latest bill, the fixed charge taken
    out (the part a unit not used saves)."""
    last = max(r["month"] for r in rows)
    got = [r for r in rows if r["campus"] == campus and r["month"] == last]
    units = sum(r["units"] for r in got)
    if not units:
        return None
    fixed = sum((r.get("mdi_kw") or 0) * FIXED_RS_KW for r in got)
    return (sum(r["rs"] for r in got) - fixed) / units


def warmer(rows, temps):
    """{campus: (units, rs) a summer month} for ACs set WARMER_C warmer."""
    import karachi_heat as kh
    out = {}
    for c in cb.CAMPUSES:
        f = kh.fit(rows, c, temps)
        rate = variable_rate(rows, c)
        if not f or not rate or f["k"] <= 0:
            continue
        mon = cb._months(rows, c)
        got = [f["k"] * (kh.cdd(k, temps, kh.BASE_C)
                         - kh.cdd(k, temps, kh.BASE_C + WARMER_C))
               for k in mon if int(k[5:]) in cb.SUMMER
               and kh.cdd(k, temps, kh.BASE_C) is not None]
        if got:
            u = sum(got) / len(got)
            out[c] = (u, u * rate)
    return out


def solar(rows, made, kwp=SOLAR_KWP["140-H"]):
    """(month, units, {campus: rs}) a month for a 140-H-sized array at the
    141 campuses, from the latest whole month 140-H's panels made (made:
    energy_view.solar_months' {"YYYY-MM": kWh}), or None."""
    if not made:
        return None
    month = max(made)
    units = made[month]
    if not units:
        return None
    return month, units, {c: units * variable_rate(rows, c)
                          for c in ("141-C", "141-D")
                          if variable_rate(rows, c)}


def over_mdi(rows):
    """[(meter, covers, kW over sanction, Rs a month)] of the latest bill."""
    last = max(r["month"] for r in rows)
    out = []
    for r in rows:
        if r["month"] == last and r.get("mdi_kw") and r["sanctioned_kw"] \
                and r["mdi_kw"] > r["sanctioned_kw"]:
            kw = r["mdi_kw"] - r["sanctioned_kw"]
            out.append((r["meter"], r["covers"], kw, kw * FIXED_RS_KW))
    return sorted(out, key=lambda x: -x[2])


def idle_meters(rows):
    """[(meter, covers, Rs a year)]: meters whose last three bills had no
    units but still cost rupees."""
    last = max(r["month"] for r in rows)
    keep = {cb._shift(last, -k) for k in range(3)}
    by = {}
    for r in rows:
        if r["month"] in keep:
            by.setdefault(r["meter"], []).append(r)
    out = []
    for m, rs in by.items():
        if len(rs) == 3 and all(r["units"] == 0 for r in rs) \
                and sum(r["rs"] for r in rs) > 0:
            out.append((m, rs[0]["covers"], sum(r["rs"] for r in rs) * 4))
    return sorted(out, key=lambda x: -x[2])


def lines(rows, temps, made=None):
    """The chat's "Ways to save": a line each, estimates said so."""
    if not rows:
        return ["No K-Electric bills on the page yet."]
    out = ["**Ways to save** (estimates from the bills):"]
    w = warmer(rows, temps) if temps else {}
    if w:
        out.append("• **ACs at 26 °C, not 24, in summer:** about Rs %s lakh a "
                   "summer month (%s)." % (cb.lakh(sum(v[1] for v in w.values())),
                                           ", ".join("%s %s" % (c, cb.lakh(w[c][1]))
                                                     for c in cb.CAMPUSES if c in w)))
    rs = sum(u * (variable_rate(rows, c) or 0) for c, u in COOL["kwh"].items())
    if rs:
        kwh = sum(COOL["kwh"].values())
        out.append("• **Cool outside, AC still on:** %s, the ACs a camera reads "
                   "ran %s kWh (%.0f%% of theirs) while it was under %d °C outside "
                   "(mostly %s), about Rs %s. A window or a fan does then." % (
                       COOL["when"], cb.n(kwh), 100 * kwh / COOL["of"],
                       COOL["under"], COOL["hours"], cb.n(round(rs, -2))))
    s = solar(rows, made)
    if s:
        month, units, rs = s
        out.append("• **Solar at 141 like 140-H's 64 kW:** ~%s units, about Rs "
                   "%s lakh a month each at %s (a month like %s; 140-H's "
                   "meter 1 fell about as much)." % (
                       cb.n(units), cb.lakh(sum(rs.values()) / len(rs)),
                       " / ".join(sorted(rs)), cb.label(month)))
    o = over_mdi(rows)
    if o:
        out.append("• **Peak (MDI) over the sanctioned load** on %d meters: "
                   "Rs %s a month of fixed charge (%s)." % (
                       len(o), cb.n(sum(x[3] for x in o)),
                       ", ".join("%s +%.0f kW" % (x[0], x[2]) for x in o[:3])))
    i = idle_meters(rows)
    if i:
        out.append("• **Meters with no units, still billed:** %s — Rs %s a year;"
                   " the FM team can ask KE." % (
                       ", ".join(x[0] for x in i), cb.n(sum(x[2] for x in i))))
    return out
