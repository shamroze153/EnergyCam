"""How hard an air conditioner nobody sees runs, by the day's heat.

22 Dec 2026, the night's audit: the AC ledger took every unit no camera reads
to run at half its rating while people were in, in December as in the warm
days of November. 140-H's own meters did not agree. The first floor's fell from
254 units a day (12 Nov) to 132 (17 Dec) with as many people in, and the
estimate stayed where it was: more than the whole meter at a weekend.

Fitted to 27 stretches between two readings, 12 Nov to 21 Dec, each foretold
from the others: a unit nobody reads draws, while people are in,

    0.11 of its rating for each degree the day's mean is over 20 C.

The two meters were fitted apart and said the same (0.112 and 0.114), and how
much of their ups and downs the estimate explains went from 26% to 55% at the
first floor, from nothing to 56% at the ground floor. The days were 19 to 27 C
in the mean: above that it is held at MOST until the heat is back and
`python day_heat.py --fit` can say.

Half (ac_duty) is where a unit seen on is taken to be: so on a day that asks
for less, a unit nobody reads is taken to run a part of the time only.

The temperatures: karachi_heat.csv (in the repository, a few days behind) and
the last weeks with today and tomorrow, which the night job fetches into
come_back.json under "heat". Only the city's coordinates go out.
"""
import json
import urllib.request

import karachi_heat

PER_C, FROM_C, MOST = 0.11, 20.0, 0.70
URL = ("https://api.open-meteo.com/v1/forecast?latitude=%s&longitude=%s"
       "&daily=temperature_2m_mean&past_days=45&forecast_days=3"
       "&timezone=Asia%%2FKarachi")
KEPT = "come_back.json"          # the night job's file: its "heat"
NEAR = 10                        # days back a missing day is read from


def fetch(timeout=30):
    """{day: mean C} for the last 45 days, today and the two to come."""
    req = urllib.request.Request(
        URL % (karachi_heat.LAT, karachi_heat.LON),
        headers={"User-Agent": "energycam-heat"})
    with urllib.request.urlopen(req, timeout=timeout) as fh:
        d = json.load(fh)["daily"]
    return {t: round(float(v), 1) for t, v in
            zip(d["time"], d["temperature_2m_mean"]) if v is not None}


def temps(table=None):
    """{day: mean C} known here: the file in the repository, then what the
    night job fetched (table = its come_back table; None = the laptop's)."""
    out = dict(karachi_heat.load())
    if table is None:
        try:
            with open(KEPT, encoding="utf-8") as fh:
                table = json.load(fh)
        except (OSError, ValueError):
            table = {}
    for day, t in ((table or {}).get("heat") or {}).items():
        out[str(day)] = float(t)
    return out


def of_days(known, days):
    """The mean heat of some days ("2026-12-22"), or None. A day not known is
    the mean of the three known days nearest before it, NEAR days back."""
    import datetime as dt
    got = []
    for day in days:
        if day in known:
            got.append(known[day])
            continue
        at = dt.date.fromisoformat(day)
        back = [known[k] for k in
                ((at - dt.timedelta(days=i)).isoformat()
                 for i in range(1, NEAR + 1)) if k in known][:3]
        if back:
            got.append(sum(back) / len(back))
    return sum(got) / len(got) if got else None


def days_of(start, end, tz="Asia/Karachi"):
    """The local days [start, end) touches, as text."""
    import pandas as pd
    a = pd.Timestamp(start).tz_convert(tz).normalize()
    b = pd.Timestamp(end).tz_convert(tz)
    out = []
    while a < b:
        out.append(a.strftime("%Y-%m-%d"))
        a = (a + pd.Timedelta(hours=30)).normalize()
    return out


def share(a, heat):
    """What a unit nobody reads draws while people are in, as a share of its
    rating, on a day of this mean heat. a: rooms.yaml's assumptions."""
    if heat is None:
        return float(a.get("ac_duty", 1.0) or 1.0)

    def of(name, usual):
        v = a.get(name)
        return usual if v is None else float(v)
    per, frm, most = (of("unread_duty_per_c", PER_C),
                      of("unread_duty_from_c", FROM_C),
                      of("unread_duty_most", MOST))
    return round(min(most, max(0.0, per * (heat - frm))), 3)


def unread_duty(a, known, start, end):
    """share() for the days [start, end) touches."""
    return share(a, of_days(known, days_of(start, end)))


def fit(rows, froms=(18, 19, 20, 21, 22)):
    """The best (from, base, per C, explained) of rows, one meter's stretches:
    (days, units, kWh already known, [(rated kWh of the units nobody reads,
    that day's heat), ...]). Units = base x days + known + per C x the rated
    kWh x the degrees over `from`; `explained` is on each stretch foretold
    from the others."""
    import numpy as np
    n = np.array([r[0] for r in rows], float)
    y = np.array([r[1] - r[2] for r in rows], float)
    w = 1 / np.sqrt(n)
    best = None
    for f in froms:
        x = np.c_[n, [sum(k * max(0.0, t - f) for k, t in r[3])
                      for r in rows]]
        told = np.zeros(len(y))
        for i in range(len(y)):
            k = np.arange(len(y)) != i
            c = np.linalg.lstsq(x[k] * w[k, None], y[k] * w[k], rcond=None)[0]
            told[i] = x[i] @ c
        c = np.linalg.lstsq(x * w[:, None], y * w, rcond=None)[0]
        flat = n * (y.sum() / n.sum())
        r2 = 1 - ((y - told) ** 2 / n).sum() / ((y - flat) ** 2 / n).sum()
        if best is None or r2 > best[3]:
            best = (f, float(c[0]), float(c[1]), float(r2))
    return best


def stretches(days=60):
    """{meter: fit()'s rows} of the last days, from the database (read
    only)."""
    import os

    import numpy as np
    import pandas as pd
    import psycopg2

    import analysis_view as av
    import campus_view
    import energy_rooms as er
    import ledger_data as ld
    import mdi_watch
    import meters_view
    tz = "Asia/Karachi"
    a, known = ld.assumptions(), temps()
    end = pd.Timestamp.now(tz=tz).normalize()
    first = end - pd.Timedelta(days=days)
    conn = psycopg2.connect(
        os.getenv("DASHBOARD_DATABASE_URL") or os.getenv("DATABASE_URL"),
        sslmode=os.getenv("DB_SSLMODE") or "require", connect_timeout=15)
    try:
        conn.set_session(readonly=True)
        events = ld.events_between(conn, first.tz_convert("UTC"),
                                   end.tz_convert("UTC"))
        beats = ld.beats_between(conn, first.tz_convert("UTC"),
                                 end.tz_convert("UTC"))
        _, readings, _ = meters_view.load(conn, days)
    finally:
        conn.close()
    f = ld.rooms_frame()
    f = f[f["has_unit"].astype(bool) & (f["campus"] == "140-H")].copy()
    f["floor"] = [ld.floor_level(r) for _, r in f.iterrows()]
    meter = {r["room"]: mdi_watch.group_of(
        r["campus"], r.get("meter"), r["floor"], None, r["room"])
        for _, r in f.iterrows()}
    duty, hours = float(a.get("ac_duty", 1.0) or 1.0), {}
    for i in range(days):
        s = (first + pd.Timedelta(hours=24 * i + 6)).normalize()
        e = (s + pd.Timedelta(hours=30)).normalize()
        # at a rupee a unit an hour's rupees are its kWh, at the full rating
        for r in er.ledger(events, f, s.tz_convert("UTC"), e.tz_convert("UTC"),
                           beats, campus_view.calibrated_counts(), (1.0, 1.0),
                           av.peak_window(a), 1.0):
            got = hours.setdefault((meter[r["room"]], s.strftime("%Y-%m-%d")),
                                   np.zeros((2, 24)))
            whole = np.array(r["hourly"], float)[:, 0]
            seen = (whole if r["basis"] == er.ALWAYS
                    else np.array(r["hourly_read"], float))
            got[0] += seen * duty
            got[1] += whole - seen
    out = {}
    r = readings.dropna(subset=["reading"]).copy()
    r["taken"] = pd.to_datetime(r["taken"], utc=True).dt.tz_convert(tz)
    for m, mine in r.groupby("meter"):
        mine = mine.sort_values("taken")
        mine = mine.groupby(mine["taken"].dt.date).tail(1)
        both = list(zip(mine["taken"], mine["reading"]))
        for (ta, ra), (tb, rb) in zip(both, both[1:]):
            sure, rest, t = 0.0, [], ta
            while t < tb:
                e = min(tb, t.floor("h") + pd.Timedelta(hours=1))
                key = t.strftime("%Y-%m-%d")
                if (m, key) not in hours or key not in known:
                    break
                k = (e - t).total_seconds() / 3600.0
                sure += hours[(m, key)][0][t.hour] * k
                rest.append((hours[(m, key)][1][t.hour] * k, known[key]))
                t = e
            long = (tb - ta).total_seconds() / 86400.0
            if t >= tb and long >= 0.5:
                out.setdefault(m, []).append((long, float(rb) - float(ra),
                                              sure, rest))
    return out


def main(argv):
    import os

    from dotenv import load_dotenv
    os.chdir(os.path.dirname(os.path.abspath(__file__)))
    load_dotenv(".env")
    import ledger_data as ld
    a, known = ld.assumptions(), temps()
    if "--fit" in argv:
        for m, rows in sorted(stretches().items()):
            if len(rows) < 12:
                print("%s: only %d stretches" % (m, len(rows)))
                continue
            print("%s: from %d C, %.3f a degree, base %.0f units a day, "
                  "explains %.0f%% (%d stretches)" % (
                      (m,) + tuple(fit(rows)[i] for i in (0, 2, 1))
                      + (100 * fit(rows)[3], len(rows))))
            print("   held at %g C: %.3f a degree, base %.0f, explains %.0f%%"
                  % ((FROM_C,) + tuple(fit(rows, (FROM_C,))[i]
                                       for i in (2, 1))
                     + (100 * fit(rows, (FROM_C,))[3],)))
        return 0
    for day in sorted(known)[-12:]:
        print(day, "%.1f C" % known[day], "%.0f%% of its rating"
              % (100 * share(a, known[day])))
    return 0


if __name__ == "__main__":
    import sys
    sys.exit(main(sys.argv))
