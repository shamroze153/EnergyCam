"""Karachi's heat against the KE bills (17 Dec 2026).

Claude's idea 2, Shamroze: "kro na ye sb bhi". A bill that falls may only
mean a cooler month; this says how much of a change is the weather. Daily
mean temperatures for Karachi from Open-Meteo's archive (free, no key; the
only thing sent is the city's coordinates), kept in karachi_heat.csv
(public data, so in the repository: the hosted page reads it too).

Cooling degree-days (CDD): over a bill's days, how far each day's mean
went above 22 C, summed. A bill named for month X covers about the 7th of
X-1 to the 6th of X (campus_bills.READ_DAY). Each campus's units are
fitted as base + k x CDD over its bills (17 Dec: R2 0.69 at 140-H, 0.82
141-C, 0.89 141-D; 140-H's bills from its solar panels on, Oct 2026, are
left out of the fit). Then "after the weather": the change between two
bills with the fit's own weather change taken out.

`python karachi_heat.py fetch` refreshes the file (campus_bills.py import
does it too), and karachi_sun.csv (23 Dec): the sun on a square metre tilted
to the south each day, kWh, from the same archive -- what cut_bill.py puts
140-H's panels' month to other months with.
"""
import csv
import json
import os
import urllib.request
from datetime import date, timedelta

import campus_bills as cb

HERE = os.path.dirname(os.path.abspath(__file__))
CSV = os.path.join(HERE, "karachi_heat.csv")
SUN_CSV = os.path.join(HERE, "karachi_sun.csv")
BASE_C = 22.0
LAT, LON = 24.86, 67.01            # Karachi, the city (not a building)
SOLAR_FROM = {"140-H": "2026-10"}  # rooms.yaml solar_since: a new normal
URL = ("https://archive-api.open-meteo.com/v1/archive?latitude=%s&longitude="
       "%s&start_date=%s&end_date=%s&daily=temperature_2m_mean"
       "&timezone=Asia%%2FKarachi")
SUN_URL = ("https://archive-api.open-meteo.com/v1/archive?latitude=%s&"
           "longitude=%s&start_date=%s&end_date=%s&hourly="
           "global_tilted_irradiance&tilt=20&azimuth=0"
           "&timezone=Asia%%2FKarachi")


def fetch(start="2024-10-01", end=None, path=CSV):
    """Karachi's daily mean temperatures to `path`; returns the days kept.
    The archive runs a few days behind today."""
    end = end or (date.today() - timedelta(days=2)).isoformat()
    req = urllib.request.Request(URL % (LAT, LON, start, end),
                                 headers={"User-Agent": "energycam-heat"})
    with urllib.request.urlopen(req, timeout=60) as fh:
        d = json.load(fh)["daily"]
    rows = [(t, v) for t, v in zip(d["time"], d["temperature_2m_mean"])
            if v is not None]
    with open(path, "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["day", "t_mean"])
        w.writerows(rows)
    return len(rows)


def fetch_sun(start="2024-10-01", end=None, path=SUN_CSV):
    """The sun of each whole day to `path`; returns the days kept."""
    end = end or (date.today() - timedelta(days=3)).isoformat()
    req = urllib.request.Request(SUN_URL % (LAT, LON, start, end),
                                 headers={"User-Agent": "energycam-heat"})
    with urllib.request.urlopen(req, timeout=90) as fh:
        d = json.load(fh)["hourly"]
    by = {}
    for t, v in zip(d["time"], d["global_tilted_irradiance"]):
        if v is not None:
            by.setdefault(t[:10], []).append(float(v))
    rows = [(t, round(sum(v) / 1000.0, 2)) for t, v in sorted(by.items())
            if len(v) == 24]
    with open(path, "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["day", "kwh_m2"])
        w.writerows(rows)
    return len(rows)


def load_sun(path=SUN_CSV):
    if not os.path.exists(path):
        return {}
    with open(path, encoding="utf-8") as fh:
        return {r["day"]: float(r["kwh_m2"]) for r in csv.DictReader(fh)
                if r.get("kwh_m2")}


def load(path=CSV):
    if not os.path.exists(path):
        return {}
    return {r["day"]: float(r["t_mean"])
            for r in csv.DictReader(open(path, encoding="utf-8"))
            if r.get("t_mean")}


def period(month):
    """(first day, last day) of the bill named for `month`."""
    y, m = map(int, month.split("-"))
    py, pm = (y, m - 1) if m > 1 else (y - 1, 12)
    return (date(py, pm, cb.READ_DAY),
            date(y, m, cb.READ_DAY) - timedelta(days=1))


def cdd(month, temps, base=BASE_C):
    """The bill's cooling degree-days, or None with under 25 days known."""
    a, b = period(month)
    tot, n, day = 0.0, 0, a
    while day <= b:
        t = temps.get(day.isoformat())
        if t is not None:
            tot += max(0.0, t - base)
            n += 1
        day += timedelta(days=1)
    return tot if n >= 25 else None


def fit(rows, campus, temps):
    """{"base", "k", "r2", "n"}: units = base + k x CDD over the campus's
    bills (catch-ups and the months after its solar left out), or None."""
    rows = cb.mark_catch_ups([dict(r) for r in rows])
    mon = cb._months(rows, campus)
    pts = [(cdd(k, temps), u) for k, (u, _, cu) in sorted(mon.items())
           if not cu and u > 0 and k < SOLAR_FROM.get(campus, "9999")]
    pts = [(x, y) for x, y in pts if x is not None]
    if len(pts) < 8:
        return None
    n = len(pts)
    mx = sum(x for x, _ in pts) / n
    my = sum(y for _, y in pts) / n
    sxx = sum((x - mx) ** 2 for x, _ in pts)
    if not sxx:
        return None
    k = sum((x - mx) * (y - my) for x, y in pts) / sxx
    a = my - k * mx
    st = sum((y - my) ** 2 for _, y in pts)
    ss = sum((y - (a + k * x)) ** 2 for x, y in pts)
    return {"base": a, "k": k, "r2": 1 - ss / st if st else 0.0, "n": n}


def compare(rows, campus, month, temps, against=None):
    """The bill of `month` against `against` (a year before by default):
    {"month", "against", "units", "units_then", "change" %, "heat" % (the
    fit's expected change from the weather alone), "after_weather" %,
    "cdd", "cdd_then"} or None."""
    against = against or cb._shift(month, -12)
    f = fit(rows, campus, temps)
    mon = cb._months(rows, campus)
    if not f or month not in mon or against not in mon:
        return None
    x1, x0 = cdd(month, temps), cdd(against, temps)
    u1, u0 = mon[month][0], mon[against][0]
    if x1 is None or x0 is None or not u0:
        return None
    e1, e0 = f["base"] + f["k"] * x1, f["base"] + f["k"] * x0
    if e0 <= 0 or e1 <= 0:
        return None
    return {"month": month, "against": against, "units": u1,
            "units_then": u0, "change": (u1 / u0 - 1) * 100,
            "heat": (e1 / e0 - 1) * 100,
            "after_weather": ((u1 / u0) / (e1 / e0) - 1) * 100,
            "cdd": x1, "cdd_then": x0}


def lines(rows, temps=None, month=None):
    """Short lines: the latest bill against a year before, each campus,
    with the weather taken out."""
    temps = load() if temps is None else temps
    if not rows or not temps:
        return []
    month = month or max(r["month"] for r in rows)
    got = [(c, compare(rows, c, month, temps)) for c in cb.CAMPUSES]
    got = [(c, x) for c, x in got if x]
    if not got:
        return []
    x0 = got[0][1]
    out = ["🌡️ **%s vs %s, weather taken out** (heat %+.0f%%):" % (
        cb.label(month), cb.label(x0["against"]),
        (x0["cdd"] / x0["cdd_then"] - 1) * 100 if x0["cdd_then"] else 0)]
    for c, x in got:
        out.append("• %s: units %+.0f%%, for the same weather %+.0f%%%s" % (
            c, x["change"], x["after_weather"], NOTE.get(c, "")
            if x["against"] < SOLAR_FROM.get(c, "0") <= month else ""))
    return out


# what else moved a campus's year (said beside its line)
NOTE = {"140-H": " (solar since Oct 26; the first floor's old meter read "
                 "low until Jul 26)"}


if __name__ == "__main__":
    import sys
    if sys.argv[1:2] == ["fetch"]:
        print(fetch(), "days written to", CSV)
        print(fetch_sun(), "days written to", SUN_CSV)
    else:
        t = load()
        r = cb.load()
        for c in cb.CAMPUSES:
            print(c, fit(r, c, t))
        for line in lines(r, t):
            print(line.encode("ascii", "replace").decode())
