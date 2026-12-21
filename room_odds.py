"""Which room a person works in, from the machines and the rooms' own counts.

22 Dec 2026 (Shamroze: "productivity ... 100%"): at 141-C/D 117 desks a camera
sees had no name, because the cameras look down on them and a face from above
is under every bar. Looked for among 184 people such a face says nothing;
among the few of its own room it does. The room is found like this:

When somebody punches IN their room's count goes up by one some minutes later;
at OUT it goes down. A person has dozens of punches in the machines' export (16
Nov to 2 Dec), and the rooms' counts of those days are still in the database.
Each punch is read as the change it made in every room, less the change the
same clock time makes on the other days; one punch says nothing, forty do. Then
the team: a department sits together, so the rooms its other people are in (the
named desks first) lean the odds.

Tried on the people whose desk is known, their own name kept out of it:
141-C/D the right room of 44 first for 35 of 52 and among the first three for
46; where the odds were 0.70 or more, 18 of 19 right. 140-H 59 and 73 of 94.

It is a lean, never a name by itself: desk_face_name.by_days uses it.

    python room_odds.py --learn     read the export's days again (once; needs
                                    the database's rows of those days)
    python room_odds.py             how it does on the known desks

Prints counts, never a name; people/room_odds.npz is local, git-ignored.
"""
import os
import sys
from collections import defaultdict

import numpy as np

OUT = os.path.join("people", "room_odds.npz")
CAMPUSES = ("140-H", "141")          # as the machines' places begin
FIRST, LAST = "2026-11-16", "2026-12-02"
BEFORE, FROM, UNTIL, APART = 25, 10, 45, 28   # minutes round a punch
LAG = 3                              # the machines' clock to the laptop's
MU = 0.4                             # what one person adds to a room's count
LEAST = 6                            # punches to say anything
TEAM = 0.6                           # the team's weight beside the punches
TURNS = 8


def code_of(e):
    import attendance
    return attendance.code(e)


class Counts:
    """The rooms' minutes, days x 1440, with the means of any window."""

    def __init__(self, minutes, weekday):
        x = np.asarray(minutes, np.float32)            # rooms, days, 1440
        ok = ~np.isnan(x)
        zero = np.zeros(x.shape[:2] + (1,))
        self.sum = np.concatenate(
            [zero, np.cumsum(np.where(ok, x, 0), 2)], 2)
        self.n = np.concatenate([zero, np.cumsum(ok, 2)], 2)
        self.days = x.shape[1]
        self.weekday = np.asarray(weekday, bool)
        self._usual = {}

    def mean(self, d, a, b):
        a, b = min(1430, max(0, a)), max(10, min(1440, b))
        n = self.n[:, d, b] - self.n[:, d, a]
        s = self.sum[:, d, b] - self.sum[:, d, a]
        return np.where(n >= 0.6 * (b - a), s / np.maximum(n, 1), np.nan)

    def change(self, d, m, kind):
        """What each room's count did round a punch, a person's worth being
        +1 for an IN and for an OUT alike."""
        after = self.mean(d, m + FROM, m + UNTIL)
        if kind == "in":
            return np.clip(after - self.mean(d, m - BEFORE, m), -4, 4)
        return np.clip(self.mean(d, m - BEFORE - 2, m - 2) - after, -4, 4)

    def usual(self, d, m, kind):
        """The change that clock time brings on the other weekdays."""
        key = (m // 10, kind)
        if key not in self._usual:
            self._usual[key] = np.stack(
                [self.change(i, key[0] * 10 + 5, kind)
                 for i in range(self.days)])
        o = [i for i in range(self.days) if self.weekday[i] and i != d]
        with np.errstate(all="ignore"):
            return np.nanmean(self._usual[key][o], 0) if o else 0.0


def evidence(counts, punches):
    """{person: one row of log odds, a room each} from {person: [(day index,
    minute, "in" / "out")]}. Pure."""
    import warnings
    rows = {}
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)
        for e, ps in punches.items():
            ps, got = sorted(ps), []
            for i, (d, m, kind) in enumerate(ps):
                was = ps[i - 1] if i and ps[i - 1][0] == d else None
                nxt = ps[i + 1] if i + 1 < len(ps) and ps[i + 1][0] == d \
                    else None
                if (was and m - was[1] < APART) \
                        or (nxt and nxt[1] - m < FROM + 6):
                    continue             # out and straight back: no change
                x = counts.change(d, m, kind)
                if counts.weekday[d]:
                    x = x - counts.usual(d, m, kind)
                got.append(x)
            if len(got) >= LEAST:
                rows[e] = np.stack(got)
        if not rows:
            return {}
        every = np.concatenate(list(rows.values()))
        sd = np.sqrt(np.nanmean(every ** 2, 0)) + 0.05
    out = {}
    for e, a in rows.items():
        n = np.sum(~np.isnan(a), 0)
        out[e] = np.nan_to_num((MU * np.nansum(a, 0) - n * MU * MU / 2)
                               / sd ** 2)
    return out


def _soft(z):
    q = np.exp(z - z.max(1, keepdims=True))
    return q / q.sum(1, keepdims=True)


def with_team(rows, teams, known):
    """{person: a chance for each room}. `rows`: evidence(); `teams`: {person:
    (department, project)}; `known`: {person: [room indices]} of the named
    desks -- they lean the others of the team, never the person's own."""
    ids = sorted(rows)
    if not ids:
        return {}
    logs = np.stack([rows[e] for e in ids])
    rooms, q = logs.shape[1], _soft(logs)
    groups = []
    for k, weight in ((0, 1.0), (1, 0.6)):
        by = defaultdict(list)
        for i, e in enumerate(ids):
            by[(teams.get(e) or ("", ""))[k]].append(i)
        groups.append((weight, list(by.values())))
    for _ in range(TURNS):
        w = q.copy()
        for i, e in enumerate(ids):
            if known.get(e):
                w[i] = 0
                w[i, known[e]] = 1.0 / len(known[e])
        lean = np.zeros_like(logs)
        for weight, sets in groups:
            for m in sets:
                whole = w[m].sum(0)
                for i in m:
                    lean[i] += weight * np.log(
                        (whole - w[i] + 1.5 / rooms) / (len(m) + 0.5))
        q = _soft(logs + TEAM * lean)
    return dict(zip(ids, q))


# --------------------------------------------------------- this laptop's files

def _rooms():
    import yaml
    with open("rooms.yaml", encoding="utf-8") as fh:
        return yaml.load(fh, Loader=getattr(yaml, "CSafeLoader",
                                            yaml.SafeLoader))["rooms"]


def seen_by(room):
    """[(recorder, channel)] of one rooms.yaml room."""
    if room.get("cameras"):
        return [(c["recorder"], int(c["channel"])) for c in room["cameras"]]
    return [(room.get("recorder"), int(c)) for c in room.get("channels")
            or []]


def room_at(code, cams):
    """The room of a desk code: "cd_xvr1.13-17" is recorder cd_xvr1, channel
    13; cams: {(recorder, channel): room}. None when it is no camera's."""
    rec, _, rest = str(code).partition(".")
    ch = rest.split("-")[0]
    return cams.get((rec, int(ch))) if ch.isdigit() else None


def rooms_of(codes):
    """{desk code: room} by rooms.yaml, for the codes a camera sees."""
    cams = {c: r["name"] for r in _rooms() for c in seen_by(r)}
    got = {c: room_at(c, cams) for c in codes}
    return {c: r for c, r in got.items() if r}


def learn(path=OUT):
    """The export's days read once into `path`."""
    import pandas as pd
    import psycopg2
    from dotenv import load_dotenv

    import attendance
    import day_story
    import overview
    load_dotenv()
    url = os.getenv("DASHBOARD_DATABASE_URL") or os.getenv("DATABASE_URL")
    tz = "Asia/Karachi"
    days = pd.date_range(FIRST, LAST, tz=tz)
    span = (days[0].tz_convert("UTC").to_pydatetime(),
            (days[-1] + pd.Timedelta(days=1)).tz_convert(
                "UTC").to_pydatetime())
    db = psycopg2.connect(url, sslmode=os.getenv("DB_SSLMODE", "require"))
    try:
        ev = pd.read_sql_query(
            "SELECT timestamp, room, status, people FROM room_events WHERE "
            "timestamp >= %s AND timestamp < %s ORDER BY room, timestamp",
            db, params=span)
        beats = pd.read_sql_query(
            "SELECT timestamp FROM heartbeat WHERE timestamp >= %s AND "
            "timestamp < %s", db, params=span)["timestamp"].tolist()
    finally:
        db.close()
    ev["timestamp"] = pd.to_datetime(ev["timestamp"], utc=True)
    by, none = dict(list(ev.groupby("room"))), ev.iloc[0:0]
    rooms = _rooms()
    day_no = {d.strftime("%Y-%m-%d"): i for i, d in enumerate(days)}
    data = attendance.load()
    save = {}
    for camp in CAMPUSES:
        names, minutes = [], []
        for r in rooms:
            cams = seen_by(r)
            cd = bool(cams) and str(cams[0][0]).startswith("cd_")
            if cd != (camp == "141") or r.get("zone") == "Unused" \
                    or (r.get("zone") or "") in overview.OUTSIDE_ZONES:
                continue
            m = np.full((len(days), 1440), np.nan, np.float32)
            for i, d in enumerate(days):
                m[i] = [np.nan if x is None else x for x in
                        day_story.by_minute(day_story.spells(
                            by.get(r["name"], none), d,
                            d + pd.Timedelta(days=1), beats), d)]
            if np.isnan(m).all() or np.nanmean(m[:, 660:1080]) <= 0.15:
                continue
            names.append(r["name"])
            minutes.append(m)
        mine = data[data["place"].str.startswith(camp)]
        punches = defaultdict(list)
        for e, at, kind in zip(mine["eid"], mine["at"], mine["kind"]):
            d = day_no.get(at.strftime("%Y-%m-%d"))
            if d is not None:
                punches[e].append((d, at.hour * 60 + at.minute + LAG, kind))
        got = evidence(Counts(np.stack(minutes),
                              [d.dayofweek < 5 for d in days]), punches)
        ids = sorted(got)
        save[camp + "_rooms"] = np.array(names)
        save[camp + "_ids"] = np.array(ids)
        save[camp + "_odds"] = np.stack([got[e] for e in ids]).astype(
            np.float32)
        print("%s: %d rooms, %d people with %d punches or more"
              % (camp, len(names), len(ids), LEAST))
    np.savez_compressed(path, **save)


def odds(owner, path=OUT):
    """{person: {room: chance}} for both campuses, [] of nobody when nothing
    was learnt. `owner`: {desk code: person} of the named desks."""
    if not os.path.exists(path):
        return {}
    import desks_data
    z = np.load(path)
    teams = {code_of(r["employee_id"]): (r.get("department") or "",
                                         r.get("project") or "")
             for r in desks_data.load_roster()}
    at = rooms_of(owner)
    out = {}
    for camp in CAMPUSES:
        names = [str(n) for n in z[camp + "_rooms"]]
        known = defaultdict(list)
        for c, e in owner.items():
            if at.get(c) in names and names.index(at[c]) not in known[e]:
                known[e].append(names.index(at[c]))
        rows = dict(zip((str(e) for e in z[camp + "_ids"]),
                        z[camp + "_odds"].astype(float)))
        for e, q in with_team(rows, teams, known).items():
            out.setdefault(e, {}).update(
                {n: float(v) for n, v in zip(names, q) if v >= 0.01})
    return out


def main(argv):
    if "--learn" in argv:
        learn()
    import desks_data
    owner = {c: code_of(e) for c, (e, _) in
             desks_data.load_desk_names().items()}
    got, at = odds(owner), rooms_of(owner)
    for camp in CAMPUSES:
        tried = first = three = 0
        for c, e in owner.items():
            if c.startswith("cd_") != (camp == "141") or e not in got \
                    or not at.get(c):
                continue
            best = sorted(got[e], key=lambda r: -got[e][r])
            tried += 1
            first += best[0] == at[c]
            three += at[c] in best[:3]
        print("%s: of %d named desks the room came first for %d, among the "
              "first three for %d" % (camp, tried, first, three))


if __name__ == "__main__":
    main(sys.argv[1:])
