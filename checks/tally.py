"""Every main figure of the pages, added up a second time from the raw rows.

23 Dec, Shamroze: "mjhe bharosa nahi hai ab ... sab number aik bar visit karo,
tally karo ke theek hain". The pages' own code is not asked: this reads what a
page SAYS (rendered without a browser) and works the same thing out itself from
room_events, the heartbeat, the meters' readings, the bills and the gate's rows
-- another way of adding, minute by minute. Of the project it takes only what
is written down, never worked out: rooms.yaml, and which units a camera reads.

    python checks/tally.py <scratch folder>            both campuses, ~2 min
    python checks/tally.py <scratch folder> --keep     the pages as last rendered

A line a figure: what the page says, my sum, and whether they are the same.
"NO" is a fault in one of the two: find which before changing either. The night
job runs it too (progress/tally); its NO is a failed night job. A seen rupee
must agree within 1%, an estimate within 8-10% (the page joins short gaps in a
room's use, this does not), a figure of "now" with some minute of the last few.
On 23 Dec it said NO seven times of the morning's pages, never of those put
right. Read only; nothing is written but the folder's text files and tally.csv there.
What it cannot say: whether the cameras saw right (docs/truth.md, by eye) and
whether a running AC draws half its rating (no AC has a meter of its own).
"""
import csv
import glob
import html
import json
import os
import re
import subprocess
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
Z = "Asia/Karachi"
VIEWS = ("Today", "Overview", "Monitor", "Energy", "Savings & peak",
         "Numbers & history", "Office use", "AI Facility Manager", "Assets",
         "Reports")
CAMPUSES = ("140-H", "141-C/D")
LATE = 4                # minutes a page's figure of "now" may be behind


# ------------------------------------------------------------------ the pages

def name_of(camp, view):
    return re.sub(r"[^A-Za-z0-9]+", "_", camp + "_" + view) + ".txt"


def words(at):
    """A rendered page as plain text, a line a block."""
    parts = []

    def go(block):
        for e in getattr(block, "children", {}).values():
            if getattr(e, "children", None):
                go(e)
            elif isinstance(getattr(e, "value", None), str) and getattr(
                    e, "type", "") in ("markdown", "caption", "code", "error",
                                       "warning", "info", "success"):
                parts.append(e.value)
    go(at.main)
    s = re.sub(r"<style.*?</style>|<svg.*?</svg>|<script.*?</script>", "",
               "\n".join(parts), flags=re.S)
    s = re.sub(r"</(div|tr|p|h\d|li|summary|details)>", "\n", s)
    s = html.unescape(re.sub(r"<[^>]+>", " ", re.sub(r"</t[dh]>", " | ", s)))
    return re.sub(r"\n\s*\n+", "\n", re.sub(r"[ \t\xa0]+", " ", s))


def render(folder, camp):
    """This process: one campus's pages (or "only": the pages of both)."""
    os.chdir(ROOT)
    sys.path[:0] = [ROOT, os.path.join(ROOT, "checks")]
    import swallow
    swallow.page()
    from streamlit.testing.v1 import AppTest
    what = [("only", "ceo"), ("only", "emergency"), ("", "front")] \
        if camp == "only" else [("view", v) for v in VIEWS]
    for key, v in what:
        at = AppTest.from_file(os.path.join(ROOT, "rooms_dashboard.py"),
                               default_timeout=200)
        if camp != "only":
            at.query_params["campus"] = camp
        if key:
            at.query_params[key] = v
        at.run(timeout=200)
        with open(os.path.join(folder, name_of(camp, v)), "w",
                  encoding="utf-8") as f:
            f.write(words(at))


# ---------------------------------------------------------------- my own sums

class Own:
    """The raw rows, laid on a grid of minutes (each minute as its middle)."""

    def __init__(self):
        import numpy as np
        import pandas as pd
        import psycopg2
        import yaml
        from dotenv import load_dotenv
        os.chdir(ROOT)
        sys.path.insert(0, ROOT)
        import campus_view
        import ledger_data
        load_dotenv(os.path.join(ROOT, ".env"))
        self.np, self.pd = np, pd
        self.now = pd.Timestamp.now(tz=Z)
        self.today = self.now.normalize()
        self.start = self.today - pd.Timedelta(days=28)
        conf = yaml.safe_load(open("rooms.yaml", encoding="utf-8"))
        self.conf = conf["assumptions"]
        # {room: (from, to)}: a camera never opened at these hours, and the
        # Today tab leaves the room out of its count meanwhile
        self.private = {r["name"]: r["private_hours"] for r in conf["rooms"]
                        if r.get("private_hours")}
        self.rooms = ledger_data.rooms_frame("rooms.yaml").set_index("room")
        self.read = campus_view.calibrated_counts()
        self.flaps = ledger_data.flap_rooms()
        self.unwatched = {}
        for u in conf.get("unwatched_units") or []:
            t = u.get("ac_tons") or []
            self.unwatched[u["campus"]] = self.unwatched.get(
                u["campus"], 0) + len(t if isinstance(t, list) else [t])
        c = psycopg2.connect(os.environ["DASHBOARD_DATABASE_URL"],
                             sslmode=os.getenv("DB_SSLMODE", "require"),
                             connect_timeout=20)
        c.set_session(readonly=True)

        def q(sql, *p):
            return pd.read_sql(sql, c, params=p)
        first = (self.start - pd.Timedelta(days=2)).tz_convert("UTC")
        self.ev = q("select timestamp, room, status, people, ac_state, "
                    "ac_units_on from room_events where timestamp >= %s "
                    "order by timestamp", first)
        self.beat = pd.to_datetime(q(
            "select timestamp from heartbeat where timestamp >= %s order by "
            "timestamp", first)["timestamp"], utc=True)
        self.readings = q("select meter, taken, reading from meter_readings "
                          "order by taken")
        self.bills = q("select meter, period_start, period_end, units, "
                       "amount_rs from meter_bills")
        c.close()
        # K-Electric's own list of the bills, typed apart from the table
        self.ke = pd.read_csv("campus_bills.csv")
        self.heat = {r["day"]: float(r["mean_c"]) for r in csv.DictReader(
            open("karachi_heat.csv", encoding="utf-8"),
            fieldnames=["day", "mean_c"]) if r["day"][:2] == "20"}
        try:
            with open("come_back.json", encoding="utf-8") as f:
                self.heat.update({d: float(v) for d, v in (
                    json.load(f).get("heat") or {}).items()})
        except (OSError, ValueError):
            pass
        self.ev["t"] = pd.to_datetime(self.ev["timestamp"], utc=True)
        self.readings["taken"] = pd.to_datetime(
            self.readings["taken"], utc=True).dt.tz_convert(Z)
        self._grid()

    def _grid(self):
        np, pd = self.np, self.pd
        self.mins = pd.date_range(self.start, self.now, freq="1min",
                                  tz=Z) + pd.Timedelta(seconds=30)
        ns = self.mins.tz_convert("UTC").asi8
        unit = np.int64(1)
        t_ev = self.ev["t"].astype("datetime64[ns, UTC]").astype("int64")
        if self.mins.unit != "ns":
            ns = self.mins.as_unit("ns").asi8
        self.ns = ns * unit
        self.cols = {}
        for room, g in self.ev.assign(ns=t_ev).groupby("room"):
            at = np.searchsorted(g["ns"].values, self.ns, side="right") - 1
            ok = at >= 0
            at = np.maximum(at, 0)
            on = g["ac_units_on"].astype(float).fillna(1).values[at]
            self.cols[room] = {
                "in": ok & (g["status"].values[at] == "occupied"),
                "empty": ok & (g["status"].values[at] == "empty"),
                "n": np.where(ok & (g["status"].values[at] == "occupied"),
                              g["people"].fillna(0).astype(float).values[at],
                              0.0),
                "on": ok & (g["ac_state"].values[at] == "on"),
                "seen": ok & np.isin(g["ac_state"].values[at], ["on", "off"]),
                "units": np.maximum(on, 1)}
        # a minute is watched when the loop's beats either side of it are
        # near: it writes one about every minute while it runs
        b = self.beat.astype("datetime64[ns, UTC]").astype("int64").values
        k = np.searchsorted(b, self.ns)
        before = self.ns - b[np.clip(k - 1, 0, len(b) - 1)]
        after = b[np.clip(k, 0, len(b) - 1)] - self.ns
        far = 10 * 60 * 10 ** 9
        self.watched = (k > 0) & (before < far) & ((after < far)
                                                   | (k >= len(b)))
        h = self.mins.hour + self.mins.minute / 60.0
        self.hour = np.asarray(h)
        self.peak = (self.hour >= 18.5) & (self.hour < 22.5)
        self.day = np.asarray((self.mins.normalize() - self.start).days)
        self.rate = np.where(self.peak, float(self.conf["peak_rs_per_kwh"]),
                             float(self.conf["tariff_rs_per_kwh"]))
        self.rule = np.asarray(self.mins >= pd.Timestamp(
            "2026-12-21 13:31", tz=Z))

    def inside(self, camp):
        r = self.rooms[self.rooms["campus"] == camp]
        out = r["zone"].isin(["H perimeter", "Outside & plant", "Unused"])
        return list(r.index[~out]), list(r.index[
            r["zone"].isin(["H perimeter", "Outside & plant"])])

    def people_at(self, camp, when):
        """[(people inside, rooms with people, outside)] for the minutes the
        page may have been showing."""
        i = int(self.np.searchsorted(self.ns, when.value))
        a, b = max(0, i - LATE), min(len(self.ns), i + 1)
        here, out = self.inside(camp)
        got = set()
        for m in range(a, b):
            got.add((int(sum(self.cols[r]["n"][m] for r in here
                             if r in self.cols)),
                     sum(bool(self.cols[r]["in"][m]) for r in here
                         if r in self.cols),
                     int(sum(self.cols[r]["n"][m] for r in out
                             if r in self.cols))))
        return got

    def days(self, a, b):
        """The minutes of the days a..b before today (7, 1: last week)."""
        return self.watched & (self.day >= 28 - a) & (self.day <= 28 - b)

    def waste(self, when, rooms=None):
        """{room: (rupees, hours)}: a unit seen on, nobody in."""
        out = {}
        for room, units in self.read.items():
            if room not in self.cols or (rooms and room not in rooms) or \
                    not bool(self.rooms.loc[room, "alerts"]):
                continue
            c = self.cols[room]
            m = when & c["empty"] & c["on"]
            if room in self.flaps:
                m = m & self.rule
            kw = float(self.rooms.loc[room, "unit_kw"] or
                       self.conf["unit_kw"]) * float(self.conf["ac_duty"])
            rs = (self.np.minimum(c["units"], units) * kw * self.rate / 60.0
                  )[m].sum()
            if rs >= 1:
                out[room] = (float(rs), m.sum() / 60.0)
        return out

    def ac(self, camp, when):
        """(rupees, those of the peak hours, kWh) of every AC of the campus
        in a room with a camera: seen on, half its rating; nobody reads it,
        the day's share of its rating while people are in; a room cooled on
        purpose, half of it round the clock."""
        np, a = self.np, self.conf
        first = self.start.date()
        warm = np.array([self.heat.get(str(first + self.pd.Timedelta(
            days=int(d))), 20.0) for d in range(30)])
        share = np.clip(float(a["unread_duty_per_c"])
                        * (warm - float(a["unread_duty_from_c"])), 0,
                        float(a["unread_duty_most"]))[self.day]
        kw = np.zeros(len(self.ns))
        for room, r in self.rooms[(self.rooms["campus"] == camp)
                                  & self.rooms["has_unit"]].iterrows():
            n, size = int(r["ac_count"] or 1), float(r["unit_kw"] or 1.2)
            if not r["alerts"]:
                kw += n * size * float(a["ac_duty"])
                continue
            c = self.cols.get(room)
            if c is None:
                continue
            read = min(self.read.get(room, 0), n)
            if read:
                on = c["on"] & (self.rule | ~c["empty"]
                                if room in self.flaps else True)
                kw += on * np.minimum(c["units"], read) * size * float(
                    a["ac_duty"])
            kw += c["in"] * (n - read) * size * share
        kwh = (kw / 60.0) * when
        return ((kwh * self.rate).sum(), (kwh * self.rate * self.peak).sum(),
                kwh.sum())

    def tenth(self, camp, until):
        """The minute of today from which ten and more were in for half an
        hour (a guard's round is no opening), or None."""
        np = self.np
        k = np.nonzero((self.day == 28) & (self.hour >= 5)
                       & (self.ns <= until.value))[0]
        head = self.head(camp)[k]
        for i in np.nonzero(head >= 10)[0]:
            near = head[i:i + 30]
            if near.min() >= 7 and np.median(near) >= 10:
                return round(self.hour[k[i]] * 60)
        return None

    def bills_by_name(self):
        """{"2026-12": (units, rupees)} of 140-H by K-Electric's name of the
        bill: its own list, and the table where that has no such month (a row
        from the 7th to the 6th is named by the month it ends in)."""
        ke = self.ke[self.ke["campus"] == "140-H"].groupby("month")
        out = {m: (g["units"].astype(float).sum(),
                   g["rs"].astype(float).sum()) for m, g in ke}
        b = self.bills.assign(
            name=[(e if s.day > 1 else s).strftime("%Y-%m") for s, e in zip(
                self.pd.to_datetime(self.bills["period_start"]),
                self.pd.to_datetime(self.bills["period_end"]))])
        for m, g in b.groupby("name"):
            if m not in out:
                out[m] = (g["units"].astype(float).sum(),
                          g["amount_rs"].astype(float).sum())
        return out

    def camp(self, got, camp):
        return {r: v for r, v in got.items()
                if self.rooms.loc[r, "campus"] == camp}

    def read_hours(self, room, when):
        c = self.cols.get(room)
        if c is None:
            return 0.0
        m = when & c["seen"]
        if room in self.flaps:      # "on" by its flap alone was no reading
            m = m & (self.rule | ~(c["empty"] & c["on"]))
        return m.sum() / 60.0

    def head(self, camp):
        """People inside, minute by minute."""
        here, _ = self.inside(camp)
        return sum(self.cols[r]["n"] for r in here if r in self.cols)

    def meter(self, code, when):
        """The meter at a moment, on a straight line between two readings."""
        g = self.readings[self.readings["meter"] == code].drop_duplicates(
            "taken")
        t = (g["taken"] - self.start).dt.total_seconds().values
        x = (when - self.start).total_seconds()
        return float(self.np.interp(x, t, g["reading"].astype(float).values))

    def gate(self, camp, until):
        f = os.path.join("people", "gate", "%s.csv" % self.today.strftime(
            "%Y-%m-%d"))
        n = {"in": 0, "out": 0}
        if not os.path.exists(f):
            return n
        for r in csv.DictReader(open(f, encoding="utf-8")):
            if r["campus"] == camp and r["time"] <= until:
                n[r["way"].lower()] = n.get(r["way"].lower(), 0) + 1
        return n


# ----------------------------------------------------------- one beside the other

def num(s):
    return float(s.replace(",", "").replace("−", "-"))


class Tally:
    def __init__(self, folder):
        self.folder, self.rows = folder, []

    def page(self, camp, view):
        f = os.path.join(self.folder, name_of(camp, view))
        if not os.path.exists(f):
            return "", None
        import pandas as pd
        return open(f, encoding="utf-8").read(), pd.Timestamp(
            os.path.getmtime(f), unit="s", tz="UTC")

    def add(self, where, what, says, mine, within=0.0, atleast=0.0):
        """says: the page's figure (None = not on the page: a fault too);
        mine: my sum, or several it may be (a figure of "now")."""
        if says is None:
            self.rows.append((where, what, "not found", mine, "NO"))
            return
        many = mine if isinstance(mine, (set, list, tuple)) else [mine]
        near = min(many, key=lambda m: abs(m - says))
        ok = abs(near - says) <= max(atleast, within * abs(near)) + 1e-9
        self.rows.append((where, what, says, near, "ok" if ok else "NO"))

    def find(self, text, pattern, k=1):
        m = re.search(pattern, text, flags=re.S)
        return num(m.group(k)) if m else None


def thing_to_do(text, room):
    """(hours or None, rupees) of one of the CEO view's things to do, or None.
    Its own lines only: a room cooled right now says "On since 19:27" and no
    hours, and on 23 December the next room's hours and rupees were read as
    its own (a NO in the night, where the page was right)."""
    at = re.search(r"^ *" + re.escape(room) + r"(?!\w)[^\n]*\n(.*?Rs [\d,]+)", text,
                   flags=re.S | re.M)
    if not at:
        return None
    h = re.search(r"Left on (\d+) h", at.group(1))
    return (num(h.group(1)) if h else None,
            num(re.search(r"Rs ([\d,]+)$", at.group(1)).group(1)))


def tally(folder):
    o, t = Own(), Tally(folder)
    pd, np = o.pd, o.np
    week, before = o.days(7, 1), o.days(14, 8)
    lost, was = o.waste(week), o.waste(before)
    mine = {c: sum(v[0] for v in o.camp(lost, c).values()) for c in CAMPUSES}

    # ---- the CEO view
    s, _ = t.page("only", "ceo")
    t.add("CEO", "7 days, both campuses, Rs", t.find(
        s, r"Rs ([\d,]+)\s+spent cooling"), sum(mine.values()), .01, 50)
    for c in CAMPUSES:
        t.add("CEO", "7 days, %s, Rs" % c, t.find(
            s, r"%s Rs ([\d,]+)" % re.escape(c)), mine[c], .01, 10)
    # cameras that do not answer take one of the three places
    places = 3 - bool(re.search(r"\n\s*Cameras\s+14[01][^\n]*\s+Bring them "
                           "back", s))
    rank = sorted(lost.items(), key=lambda kv: -kv[1][0])[:places]
    for room, (rs, h) in rank:
        short = re.sub(r"^141 ", "", room)
        said = thing_to_do(s, short)
        t.add("CEO", "%s, Rs" % short, said[1] if said else None, rs, .03, 10)
        if not said or said[0] is not None:     # else: "On since 19:27"
            t.add("CEO", "%s, hours" % short, said[0] if said else None, h,
                  .03, 1)
    # the rooms a camera read in both weeks
    both = [r for r in o.read if o.read_hours(r, week) >= 7
            and o.read_hours(r, before) >= 7]
    a = sum(v[0] for r, v in lost.items() if r in both)
    b = sum(v[0] for r, v in was.items() if r in both)
    t.add("CEO", "this week, rooms read in both, Rs", t.find(
        s, r"This Rs ([\d,]+)"), a, .05, 20)
    t.add("CEO", "last week, the same rooms, Rs", t.find(
        s, r"Last Rs ([\d,]+)"), b, .05, 20)
    units = {c: int(o.rooms.loc[(o.rooms["campus"] == c) & o.rooms["has_unit"],
                                "ac_count"].sum()) + o.unwatched.get(c, 0)
             for c in CAMPUSES}
    seen = {c: sum(n for r, n in o.read.items()
                   if o.rooms.loc[r, "campus"] == c) for c in CAMPUSES}
    t.add("CEO", "ACs a camera reads", t.find(s, r"the (\d+) of \d+ ACs"),
          sum(seen.values()))
    t.add("CEO", "ACs in all", t.find(s, r"the \d+ of (\d+) ACs"),
          sum(units.values()))

    # ---- the bill under way, by the meters alone
    codes = sorted(o.readings["meter"].unique())
    last = o.readings["taken"].max()
    began = (o.today.replace(day=7) if o.today.day >= 7 else
             (o.today - pd.DateOffset(months=1)).replace(day=7))
    ends = began + pd.DateOffset(months=1)
    a_week = last - pd.Timedelta(days=7)
    bill_u = bill_rs = so_far = a_day = 0.0
    for c in codes:
        used = o.meter(c, last) - o.meter(c, began)
        pace = (o.meter(c, last) - o.meter(c, a_week)) / 7.0
        to_come = pace * ((ends - last).total_seconds() / 86400.0)
        g = o.bills[(o.bills["meter"] == c)].assign(
            p=lambda d: pd.to_datetime(d["period_start"])).sort_values("p")
        g = g[g["units"].astype(float) < 3 * g["units"].astype(float).median()
              ].tail(3)
        rate = g["amount_rs"].astype(float).sum() / g["units"].astype(
            float).sum()
        so_far += used
        a_day += pace
        bill_u += used + to_come
        bill_rs += (used + to_come) * rate
    t.add("CEO", "140-H's next bill, Rs lakh", t.find(
        s, r"140-H, \w+ Rs ([\d.]+) lakh"), bill_rs / 1e5, .06)

    # ---- the front door
    s, at = t.page("only", "front")
    now = {c: o.people_at(c, at) for c in CAMPUSES}
    t.add("Front door", "people in, both campuses", t.find(
        s, r"(\d+) (?:people|person) in the office across"),
        {x[0] + y[0] for x in now[CAMPUSES[0]] for y in now[CAMPUSES[1]]})
    t.add("Front door", "rooms in use, both", t.find(
        s, r"(\d+) rooms in use"),
        {x[1] + y[1] for x in now[CAMPUSES[0]] for y in now[CAMPUSES[1]]})
    t.add("Front door", "could have been saved, Rs", t.find(
        s, r"Rs ([\d,]+) could have been saved"), sum(mine.values()), .01, 5)
    cut = {c: s[s.find("%s Enter campus" % c):] for c in CAMPUSES}
    for c in CAMPUSES:
        head = o.head(c)
        today = (o.day == 28) & (o.ns <= at.value)
        day = today & (o.hour >= 5)
        t.add("Front door", "%s people in" % c, t.find(
            cut[c], r"(\d+) in the office"), {x[0] for x in now[c]})
        t.add("Front door", "%s outside" % c, t.find(
            cut[c], r"(\d+) outside"), {x[2] for x in now[c]})
        t.add("Front door", "%s rooms in use" % c, t.find(
            cut[c], r"Rooms in use\s+(\d+) /"), {x[1] for x in now[c]})
        t.add("Front door", "%s busiest today" % c, t.find(
            cut[c], r"Busiest today\s+(\d+)"),
            {int(head[day & (o.ns <= at.value - k * 60 * 10 ** 9)].max(initial=0))
             for k in range(LATE + 1)}, 0, 1)
        ten = o.tenth(c, at)
        m = re.search(r"First 10 in\s+(\d+):(\d+)(?:\s+(\w+))?", cut[c])
        if m and ten:
            t.add("Front door", "%s first 10 in, minutes of the day" % c,
                  (int(m.group(1)) % 12 + 12 * (m.group(3) in (
                      "afternoon", "evening", "night"))) * 60
                  + int(m.group(2)), ten, 0, 5)
        until = [(at.tz_convert(Z) - pd.Timedelta(minutes=k)).strftime(
            "%H:%M:%S") for k in range(LATE + 1)]
        g = [o.gate(c, u) for u in until]
        for way in ("in", "out"):
            t.add("Front door", "%s gate, %s" % (c, way.upper()), t.find(
                cut[c], r"\n\s*%s\s+(\d+)\s" % way.upper()),
                {x[way] for x in g})
    s, at = t.page("only", "emergency")
    for c in CAMPUSES:
        t.add("Emergency", "%s inside" % c, t.find(
            s[max(0, s.find(c)):], r"(\d+) people inside"),
            {x[0] for x in o.people_at(c, at)})

    # ---- each campus's own pages
    for c in CAMPUSES:
        here, _ = o.inside(c)
        s, at = t.page(c, "Today")
        none = re.search(r"[Nn]obody in any of (\d+) rooms", s)
        t.add(c + " Today", "people in", 0 if none else t.find(
            s, r"(\d+) (?:people|person) in \d+ of"),
              {x[0] for x in o.people_at(c, at)})
        t.add(c + " Today", "rooms in use", 0 if none else t.find(
            s, r"\d+ (?:people|person) in (\d+) of"),
              {x[1] for x in o.people_at(c, at)})
        t.add(c + " Today", "rooms", num(none.group(1)) if none else t.find(
            s, r"\d+ (?:people|person) in \d+ of (\d+)"), {len(here) - sum(
                a <= w.tz_convert(Z).strftime("%H:%M") < b
                for r, (a, b) in o.private.items() if r in here)
                for w in (at, at - o.pd.Timedelta(minutes=LATE))})
        s, at = t.page(c, "Monitor")
        t.add(c + " Monitor", "people in", t.find(
            s, r"People in now\s+(\d+)"), {x[0] for x in o.people_at(c, at)})
        s, _ = t.page(c, "Savings & peak")
        t.add(c + " Savings", "whole days of this week",
              t.find(s, r"(\d+) whole days this week") or 0,
              sum(o.watched[o.day == 28 - k].sum() >= 20 * 60
                  for k in range(7, 0, -1)))
        t.add(c + " Savings", "whole days of the week before",
              t.find(s, r"whole days this week, (\d+) the week before"),
              sum(o.watched[o.day == 28 - k].sum() >= 20 * 60
                  for k in range(14, 7, -1)))
        t.add(c + " Savings", "7 days with nobody in, Rs", t.find(
            s, r"Could have been saved.*?Rs ([\d,]+)"), mine[c], .01, 5)
        rs, peak, kwh = o.ac(c, week)
        t.add(c + " Savings", "all ACs, a usual day, Rs (estimate)", t.find(
            s, r"AC electricity, a usual day\s+Rs ([\d,]+)"), rs / 7, .08)
        t.add(c + " Savings", "all ACs, the peak hours, Rs (estimate)",
              t.find(s, r"Peak hours, a usual day\s+Rs ([\d,]+)"), peak / 7,
              .10)
        s, _ = t.page(c, "Numbers & history")
        t.add(c + " Numbers", "7 days with nobody in, Rs", t.find(
            s, r"All of it\s+Rs ([\d,]+)"), mine[c], .01, 5)
        t.add(c + " Numbers", "hours of it", t.find(
            s, r"\n\s*(\d+)h(?: \d+m)? in empty rooms"),
            sum(v[1] for v in o.camp(lost, c).values()), .03, 1)
        t.add(c + " Numbers", "ACs a camera reads", t.find(
            s, r"reads, (\d+) of \d+ units"), seen[c])
        t.add(c + " Numbers", "ACs in all", t.find(
            s, r"reads, \d+ of (\d+) units"), units[c])
        wk = np.asarray(o.mins.dayofweek) >= 5
        part = {"Weekend": wk, "Working hours": ~wk & (o.hour >= 10)
                & (o.hour < 20)}
        part["After hours"] = ~wk & ~part["Working hours"]
        for k, m in part.items():
            t.add(c + " Numbers", "%s, Rs" % k.lower(), t.find(
                s, r"%s\s+Rs ([\d,]+)" % k), sum(
                v[0] for v in o.camp(o.waste(week & m), c).values()), .04, 15)
        s, _ = t.page(c, "Reports")
        t.add(c + " Reports", "7 days with nobody in, Rs", t.find(
            s, r"seen running in empty rooms.*?Rs ([\d,]+)"), mine[c], .01,
            5)
        s, _ = t.page(c, "AI Facility Manager")
        for room, (rs, h) in list(sorted(
                o.camp(lost, c).items(), key=lambda kv: -kv[1][0]))[:1]:
            t.add(c + " AI Manager", "%s, Rs" % room, t.find(
                s, re.escape(room) + r".*?Rs ([\d,]+) spent in"), rs, .03, 10)
        s, _ = t.page(c, "Assets")
        t.add(c + " Assets", "ACs a camera reads", t.find(
            s, r"it reads (\d+) of"), seen[c])
        s, _ = t.page(c, "Office use")
        yest = (o.day == 27) & o.watched
        while yest.any() and o.mins[np.nonzero(yest)[0][0]].dayofweek >= 5:
            yest = (o.day == o.day[np.nonzero(yest)[0][0]] - 1) & o.watched
        spent = sorted(((r, (o.cols[r]["n"] * yest).sum() / 60.0)
                        for r in here if r in o.cols), key=lambda kv: -kv[1])
        for room, h in spent[:3]:
            t.add(c + " Office use", "%s, hours of people" % room, t.find(
                s, r"Cleaning by use.*?" + re.escape(re.sub(
                    r"^141 | \(.*$", "", room)) + r"[^\n]*? ([\d,]+) h"), h,
                .04, 1)
        m = re.search(r"([\d,]+)% average, 10:00 to 20:00 · about (\d+)", s)
        work = [d for d in range(28) if (o.start + pd.Timedelta(days=d))
                .dayofweek < 5]
        head = o.head(c)
        means = []
        for d in work:
            k = (o.day == d) & (o.hour >= 10) & (o.hour < 20)
            known = np.mean([(o.cols[r]["in"] | o.cols[r]["empty"])[k].mean()
                             for r in here if r in o.cols])
            if o.watched[k].mean() >= .8 and known >= .85:
                means.append(head[k & o.watched].mean())
        t.add(c + " Office use", "people in on average, 10:00 to 20:00",
              num(m.group(2)) if m else None, float(np.mean(means)), .06, 2)

    # ---- 140-H's electricity: the meters and the bills
    s, _ = t.page("140-H", "Energy")
    t.add("140-H Energy", "this bill, units", t.find(
        s, r"([\d,]+) units for \d+ \w+ to"), bill_u, .06)
    parts = re.findall(r"(?:First floor \+ cafe|Ground floor \+ basement) \| "
                       r"([\d,]+) \| ([\d,]+) \| ([\d,]+) \| Rs [\d.]+ \| "
                       r"Rs ([\d,]+)", s)
    if parts:
        t.add("140-H Energy", "so far, both meters", sum(
            num(p[0]) for p in parts), so_far, .03)
        t.add("140-H Energy", "the two bills add up to the whole, Rs", t.find(
            s, r"This bill, expected\s+Rs ([\d,]+)"),
            sum(num(p[3]) for p in parts), 0, 2)
        for p in parts:
            t.add("140-H Energy", "so far + to come = the bill", num(p[2]),
                  num(p[0]) + num(p[1]), 0, 1)
    s2, _ = t.page("140-H", "Savings & peak")
    t.add("140-H Savings", "units a day now, both meters", t.find(
        s2, r"Units a day, 140-H meters\s+([\d,]+)"), a_day, .04)
    named = o.bills_by_name()
    keys = sorted(named)
    twelve = [named[k] for k in keys[-12:]]
    m = re.search(r"([\d,]+) units · Rs ([\d.]+) million in 12 months", s)
    t.add("140-H Energy", "12 months' bills, units", num(m.group(1)) if m
          else None, sum(x[0] for x in twelve), .001)
    t.add("140-H Energy", "12 months' bills, Rs million", num(m.group(2))
          if m else None, sum(x[1] for x in twelve) / 1e6, 0, .06)
    for label, key in (("Last bill, ", keys[-1]), ("The same bill a year ago, ",
                       (pd.Period(ends.strftime("%Y-%m"), "M") - 12).strftime(
                           "%Y-%m"))):
        name = pd.Period(key, "M")
        # read on the 7th: the days are the month before's
        t.add("140-H Energy", label + name.strftime("%b %Y") + ", a day",
              t.find(s, re.escape(label + name.strftime("%b %Y"))
                     + r"\s+([\d,]+) units"),
              named[key][0] / (name - 1).days_in_month, .01, 1)
    for w in re.findall(r"Last: ([\d,]+) ·", s)[:2]:
        t.add("140-H Energy", "a meter's last reading", num(w), [
            float(o.readings[o.readings["meter"] == c]["reading"].iloc[-1])
            for c in codes], 0, 0.5)
    return t.rows


def main():
    folder = os.path.abspath(sys.argv[1])
    if "--render" in sys.argv:
        return render(folder, sys.argv[sys.argv.index("--render") + 1])
    os.makedirs(folder, exist_ok=True)
    began = time.time()
    if "--keep" not in sys.argv:
        for f in glob.glob(os.path.join(folder, "*.txt")):
            os.remove(f) if os.path.basename(f).split("_")[0] in (
                "140", "141", "only") else None
        # two at a time: a page is half a gigabyte
        first = [subprocess.Popen([sys.executable, os.path.abspath(__file__),
                                   folder, "--render", c],
                                  stderr=subprocess.DEVNULL)
                 for c in CAMPUSES]
        for p in first:
            p.wait()
        subprocess.call([sys.executable, os.path.abspath(__file__), folder,
                         "--render", "only"], stderr=subprocess.DEVNULL)
    else:
        # pages of another day beside today's rows: every figure would be a NO
        old = [f for f in glob.glob(os.path.join(folder, "only_*.txt"))
               if time.localtime(os.path.getmtime(f))[:3]
               != time.localtime()[:3]]
        if old:
            sys.exit("--keep: those pages were drawn on another day; run it"
                     " without --keep")
    rows = tally(folder)
    with open(os.path.join(folder, "tally.csv"), "w", newline="",
              encoding="utf-8") as f:
        csv.writer(f).writerows([("page", "figure", "page says", "my sum",
                                  "same")] + rows)

    def show(v):
        if isinstance(v, set):          # a figure of now that is not there
            return "/".join(show(x) for x in sorted(v)) or "-"
        return v if isinstance(v, str) else (
            "%.2f" % v if abs(v) < 20 and v != int(v)
            else format(int(round(v)), ","))
    for r in rows:
        print("%-20s %-44s %10s %10s  %s" % (r[0], r[1], show(r[2]),
                                             show(r[3]), r[4]))
    bad = [r for r in rows if r[4] != "ok"]
    print("%d figures, %d the same, %d not. %.0f s" % (
        len(rows), len(rows) - len(bad), len(bad), time.time() - began))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
