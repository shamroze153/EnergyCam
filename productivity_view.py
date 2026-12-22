"""Productivity, 140-H: every employee on one page, as HTML.

Shamroze, 25 Nov 2026: a score for every employee, to hand in -- "CEO
dekhe to usko acha lage" -- from everything measured: the attendance
machines for everybody, and where a camera sees the employee's own named
desk, the time at it and what was going on there (on the computer, on the
phone, talking).

  productivity  attendance 40%, desk 40%, desk activity 20% -- a part not
                measured hands its weight to the others, so a desk no camera
                sees is the attendance score alone, never a zero
  attendance    attendance_view.score: hours in the building of a 10-hour
                day, at their own usual hour, days in (machines)
  desk          progress_view.period_score: at the desk of the office day,
                in stretches of an hour+, on time (cameras)
  activity      over the days the desk's activity was read: on the computer
                (70%) and NOT on the phone or talking (30%), as shares of the
                desk time; a desk whose camera never sees a screen is "not
                readable", not zero

Time in the building and at the desk, and what the camera saw there --
never the worth of the work (CLAUDE.md: "at the desk", never
"productive"). No Streamlit, no OpenCV (the hosted page has neither):
rows in, HTML out. Names, IDs and directory-photo icons only where the
caller passes them (cloud_names); never a camera picture.
"""
import os
from collections import defaultdict
from datetime import datetime

import attendance_view as av
import progress_view as pv
from overview import css, esc

WEIGHTS = (("attendance", 0.4), ("desk", 0.4), ("activity", 0.2))
ACT_DAYS = 7
# a day their desk's camera was read for less than this is no day watched
# (progress_view.MIN_WATCHED, not imported: the hosted page loads this alone)
MIN_WATCHED_DAY = 120.0
# Workforce staff (Shamroze, 26 Nov: "janitorial, office boys ... desk pe
# baithte nahi -- unko alag section mein, alag tarah se measure"): by the
# roster's designation, a word in it -> the group they are compared within.
WORKFORCE = (("janitor", "Janitorial"), ("office boy", "Office boys"),
             ("gate keeper", "Gate and security"),
             ("security supervisor", "Gate and security"),
             ("guard", "Gate and security"), ("valet", "Valet"),
             ("driver", "Valet"), ("rider", "Valet"),
             ("technician", "Technicians"), ("electrician", "Technicians"),
             ("plumber", "Technicians"), ("cleaner", "Janitorial"),
             ("housekeep", "Janitorial"), ("tea boy", "Office boys"),
             ("gardener", "Janitorial"))


def crew_group(role):
    """The workforce group a designation belongs to, or None (desk staff)."""
    r = str(role or "").lower()
    return next((g for w, g in WORKFORCE if w in r), None)


def _key(eid):
    return str(eid or "").strip().lstrip("0") or "0"


def activity(p, days=ACT_DAYS):
    """{computer, talk_phone (% of desk time), phone_min, talking_min (a
    day), score, days} over the last `days` days the desk's activity was
    read; None when never read, or when the camera never saw a screen there
    (then "on the computer" cannot be told from "at the desk")."""
    recs = [r for r in p.get("history") or []
            if r.get("computer_min") is not None
            and (r.get("desk_min") or 0) > 0][-days:]
    if not recs:
        return None
    desk = sum(float(r["desk_min"]) for r in recs)
    comp = sum(float(r.get("computer_min") or 0) for r in recs)
    phone = sum(float(r.get("phone_min") or 0) for r in recs)
    talk = sum(float(r.get("talking_min") or 0) for r in recs)
    if comp <= 0 or desk <= 0:
        return None
    c = min(1.0, comp / desk)
    t = min(1.0, (phone + talk) / desk)
    return {"computer": 100.0 * c, "talk_phone": 100.0 * t,
            "phone": 100.0 * min(1.0, phone / desk),
            "talking": 100.0 * min(1.0, talk / desk),
            "phone_min": phone / len(recs), "talking_min": talk / len(recs),
            "score": 100.0 * (0.7 * c + 0.3 * (1.0 - t)), "days": len(recs)}


def productivity(att, desk, act):
    """The weighted mean of the parts measured; None with none."""
    got = [(v, w) for (k, w), v in zip(WEIGHTS, (att, desk, act))
           if v is not None]
    if not got:
        return None
    return int(round(sum(v * w for v, w in got) / sum(w for _, w in got)))


def camera_attendance(rows, people, now=None, gaps=(), faces=None):
    """The machines' rows carried on by the cameras (27 Nov, Shamroze:
    "attendance to face se khud pehchane na -- ye to bas data train karne
    ke liye"): HR's export ends on a day (25 Nov, 12:21); after it, an
    employee whose desk is named is still seen -- the desk camera's first
    and last sight of them each day (the board's history) stands in for
    the first IN and last OUT. Days the export has are never touched; a
    camera day says so (`source: "camera"`). `gaps` (export_gaps, 1 Dec):
    days left out of their usual and hours. `faces` (16 Dec, face_marks):
    {employee: {day: (first, last, n)}} -- widens a desk day, and makes a
    day of its own for anybody named FACES_LEAST times CAMERA_DAY_MIN
    apart ("how": "faces"). Returns new rows."""
    import pandas as pd
    end = max((d for r in rows or [] for d in (r.get("days") or {})),
              default=None)
    if end is None:
        return rows
    today = (now.strftime("%Y-%m-%d") if now is not None
             else datetime.now().strftime("%Y-%m-%d"))
    board = {_key(p.get("employee_id")): p for p in people or []
             if p.get("employee_id")}
    watched = sorted({h["day"] for p in board.values()
                      for h in p.get("history") or []
                      if end < h["day"] < today
                      and pd.Timestamp(h["day"]).dayofweek < 5})
    marks = {_key(k): v for k, v in (faces or {}).items()
             if isinstance(v, dict)}
    FACE_REACH = pd.Timedelta(minutes=FACE_REACH_MIN)

    def after(d):
        return end < d < today and pd.Timestamp(d).dayofweek < 5

    def at(d, minute):
        return pd.Timestamp(d) + pd.Timedelta(minutes=float(minute))
    out = []
    for r in rows or []:
        p = board.get(_key(r["eid"]))
        fm = {d: f for d, f in (marks.get(_key(r["eid"])) or {}).items()
              if after(d)}
        extra = {}
        for h in (p or {}).get("history") or []:
            if h["day"] in watched and h.get("first") is not None \
                    and h.get("last") is not None:
                a, b = pd.Timestamp(h["first"]), pd.Timestamp(h["last"])
                inside = float(h.get("span_min") or 0.0)
                f = fm.get(h["day"])
                # 16 Dec: their face at the gate or on a camera a little
                # before the desk saw them, or after, widens the day
                if f and f[0] is not None and f[1] is not None:
                    fa, fb = at(h["day"], f[0]), at(h["day"], f[1])
                    a2 = fa if a - FACE_REACH <= fa < a else a
                    b2 = fb if b < fb <= b + FACE_REACH else b
                    if (a2, b2) != (a, b):
                        a, b = a2, b2
                        inside = (b - a).total_seconds() / 60.0
                extra[h["day"]] = {
                    "first_in": a, "last_out": b, "inside_min": inside,
                    "closed": True, "outings": [], "source": "camera",
                    "how": "desk"}
        # 16 Dec (Shamroze: "attendance data nahi hai ... face khud pakdo"):
        # a day with no desk sighting is made of the faces alone -- the
        # first and last face named, FACES_LEAST of them CAMERA_DAY_MIN
        # apart. First SEEN, not when they came: never an arrival, never
        # late (how "faces"); a day with no face is not known, never away
        for d, f in fm.items():
            if d in extra or len(f) < 3 or not f[2] or f[0] is None:
                continue
            if f[2] >= FACES_LEAST and f[1] - f[0] >= CAMERA_DAY_MIN:
                extra[d] = {"first_in": at(d, f[0]), "last_out": at(d, f[1]),
                            "inside_min": float(f[1] - f[0]), "closed": True,
                            "outings": [], "source": "camera",
                            "how": "faces"}
            else:
                # 16 Dec night (Shamroze: "sabko presence ... aise hi
                # nikalo"): named, but not over two hours -- they were in
                # that day; how long is not known (no hours, no arrival)
                extra[d] = {"first_in": at(d, f[0]), "last_out": None,
                            "inside_min": 0.0, "closed": False,
                            "outings": [], "source": "camera",
                            "how": "seen"}
        if not p and not extra:
            out.append(r)
            continue
        if not p:
            days = dict(r.get("days") or {}, **extra)
            out.append(_carried(r, days, gaps, len(extra), len(extra)))
            continue
        # a named desk the cameras watched on a day and never saw them at:
        # a day out (counted in `of`, not in days_in). 3 Dec: only a day
        # their own camera really watched (2 h+) -- a camera off the network
        # is no day missed
        mine = {h["day"]: h for h in p.get("history") or []
                if h["day"] in watched}

        def looked(d):
            w = (mine.get(d) or {}).get("watched_min")
            try:
                w = float(w)
            except (TypeError, ValueError):
                return True          # a day kept before 3 Dec: as before
            return w != w or w >= MIN_WATCHED_DAY
        of_days = sum(1 for d in watched if d in extra or looked(d)) \
            + sum(1 for d in extra if d not in watched)
        days = dict(r.get("days") or {}, **extra)
        out.append(_carried(r, days, gaps, len(extra), of_days))
    return out


# 16 Dec: a day made of faces alone (camera_attendance)
FACES_LEAST = 2
CAMERA_DAY_MIN = 120.0     # minutes from the first face to the last
# a camera day whose first face is no arrival: faces alone (a span), or
# seen (named, not two hours apart: in that day, for how long not known)
UNTIMED = ("faces", "seen")
FACE_REACH_MIN = 60.0      # a face this near a desk day's ends widens it (places_day.SPAN_REACH)


def _carried(r, days, gaps, n_extra, of_days):
    """The row with the camera's days in: days in, of, usual in / out (not
    from a faces-only day: first seen is no arrival) and hours a day."""
    import pandas as pd
    work = [s for d, s in days.items() if pd.Timestamp(d).dayofweek < 5
            and s.get("first_in") is not None and d not in gaps]
    timed = [s for s in work if s.get("how") not in UNTIMED]
    ins = sorted(s["first_in"].hour + s["first_in"].minute / 60.0
                 for s in timed)
    outs = sorted(s["last_out"].hour + s["last_out"].minute / 60.0
                  for s in timed if s.get("last_out") is not None)
    closed = [s for s in work if s.get("closed", True)
              and s.get("inside_min")]
    return dict(
        r, days=days, m_in=r.get("days_in") or 0, m_of=r.get("of") or 0,
        days_in=(r.get("days_in") or 0) + n_extra,
        of=(r.get("of") or 0) + of_days,
        usual_in=ins[len(ins) // 2] if ins else r.get("usual_in"),
        usual_out=outs[len(outs) // 2] if outs else r.get("usual_out"),
        inside_h=(sum(s["inside_min"] for s in closed) / 60.0
                  / len(closed)) if closed else r.get("inside_h"),
        camera_days=n_extra,
        face_days=sum(1 for s in days.values() if s.get("how") in UNTIMED))


BASIS_LEAST = 5            # desk-camera days that tell a usual day alone


def one_way(r, gaps=()):
    """The row with their usual day told ONE way (`by`): by their own desk's
    camera where it has BASIS_LEAST days, else by the machines, else by faces
    (hours only, nothing judged by it).

    23 Dec: a median over both set the turnstile's times (to 2 Dec) beside a
    camera's first sight of the desk, which is later in and shorter for
    everybody: 66 of 140-H's 213 cards said "coming in later lately". A desk
    seen empty is not a day away either, so by the camera the days in are
    those it knows. `m_in` / `m_of` / `m_hours`: the machines' own."""
    import pandas as pd
    work = [(d, s) for d, s in sorted((r.get("days") or {}).items())
            if pd.Timestamp(d).dayofweek < 5 and d not in gaps
            and s.get("first_in") is not None]
    cam = [x for x in work if x[1].get("source") == "camera"]
    mach = [x for x in work if x[1].get("source") != "camera"]
    desk = [x for x in cam if x[1].get("how") not in UNTIMED]

    def mean_h(xs):
        c = [s["inside_min"] for _, s in xs
             if s.get("closed", True) and s.get("inside_min")]
        return sum(c) / 60.0 / len(c) if c else None

    def mid(xs, key):
        v = sorted(s[key].hour + s[key].minute / 60.0 for _, s in xs
                   if s.get(key) is not None)
        return v[len(v) // 2] if v else None
    m = {"m_in": r.get("m_in", r.get("days_in") or 0),
         "m_of": r.get("m_of", r.get("of") or 0),
         "m_hours": mean_h(mach) if cam else r.get("inside_h")}
    if not cam:
        return dict(r, by="machines", **m)
    if len(desk) >= BASIS_LEAST:
        use, by, n_in, n_of = desk, "camera", len(desk), len(desk)
    elif mach:
        use, by, n_in, n_of = mach, "machines", m["m_in"], m["m_of"]
    else:
        use, by, n_in, n_of = cam, "faces", 0, 0
    return dict(r, by=by, days=dict(use), days_in=n_in, of=n_of,
                usual_in=mid(use, "first_in") if by != "faces" else None,
                usual_out=mid(use, "last_out") if by != "faces" else None,
                inside_h=mean_h(use), **m)


def face_days(days, base="people"):
    """{employee id: {day, ...}}: the days a camera named each employee by
    face -- people/sightings/<day>.csv (CCTV, named rows only) and
    people/entrance/<day>.csv (the gate, status "named"). 7 Dec: the
    machines' punches went to Odoo on 2 Dec, out of reach; the faces carry
    on. A day with no face is unknown, never a day away. Never raises."""
    return {k: set(v) for k, v in face_marks(days, base).items()}


def face_marks(days, base="people"):
    """{employee id: {day: (first, last, n)}} -- face_days with when: the
    first and last named face of the day in minutes after midnight, and how
    many (16 Dec: the camera-only day, camera_attendance). And the gates'
    unknown faces named again at night by AdaFace (gate_ada.py,
    people/entrance_ada/). Never raises."""
    import csv
    seen = {}
    for day in days or ():
        for sub, ok in (("sightings", lambda r: True),
                        ("entrance", lambda r: r.get("status") == "named"),
                        ("entrance_ada", lambda r: True)):
            path = os.path.join(base, sub, "%s.csv" % day)
            try:
                with open(path, newline="", encoding="utf-8") as fh:
                    for r in csv.DictReader(fh):
                        eid = (r.get("employee_id") or "").strip()
                        if not eid or not ok(r):
                            continue
                        t = _minute(r.get("time"))
                        seen.setdefault(_key(eid), {}).setdefault(
                            day, []).append(t)
            except (OSError, ValueError, csv.Error):
                continue
    out = {}
    for k, per in seen.items():
        for day, ts in per.items():
            ts = sorted(t for t in ts if t is not None)
            out.setdefault(k, {})[day] = (
                (round(ts[0], 1), round(ts[-1], 1), len(ts)) if ts
                else (None, None, 0))
    return out


def gate_marks(days, base="people"):
    """{employee id: {day: the last minute their face was named at a
    turnstile}} (17 Dec, the security head's in / out: both turnstile
    cameras see a passer's back on the way in and the FACE on the way out --
    entrance_watch -- so a face named at the gate is somebody leaving).
    Read from people/entrance/ (named) and people/entrance_ada/. Never
    raises."""
    import csv
    out = {}
    for day in days or ():
        for sub, ok in (("entrance", lambda r: r.get("status") == "named"),
                        ("entrance_ada", lambda r: True)):
            path = os.path.join(base, sub, "%s.csv" % day)
            try:
                with open(path, newline="", encoding="utf-8") as fh:
                    for r in csv.DictReader(fh):
                        eid = (r.get("employee_id") or "").strip()
                        t = _minute(r.get("time"))
                        if not eid or t is None or not ok(r):
                            continue
                        per = out.setdefault(_key(eid), {})
                        per[day] = max(per.get(day, t), round(t, 1))
            except (OSError, ValueError, csv.Error):
                continue
    return out


def _minute(t):
    """'HH:MM[:SS]' -> minutes after midnight, or None."""
    try:
        p = [float(x) for x in str(t).strip().split(":")]
        return p[0] * 60.0 + p[1] + (p[2] / 60.0 if len(p) > 2 else 0.0)
    except (TypeError, ValueError, IndexError):
        return None


def board_only(rows, people):
    """A row with no days for each board person the machines never saw at
    this campus (21 Dec: eight people their desk's camera saw every day were
    on the page as "not seen", department "Other"), for the camera to fill
    (camera_attendance). [] while there is no export to carry on."""
    have = {_key(r["eid"]) for r in rows or []}
    out = []
    for p in people or []:
        k = _key(p.get("employee_id")) if p.get("employee_id") else None
        if rows and k and k not in have:
            have.add(k)
            out.append({"eid": k, "days": {}, "days_in": 0, "of": 0,
                        "usual_in": None, "usual_out": None,
                        "inside_h": None})
    return out


def employees(rows, roster, people=None, hours=(10.0, 20.0), now=None,
              photos=None, campus="140-H", nodesk=None, faces=None):
    """One dict per employee: every attendance row of the directory, and
    any board employee with a desk score the machines never saw. `campus`
    is the campus they belong to (27 Nov: 141-C/D too), carried on each.
    After HR's export ends, a named desk's camera carries their days on
    (camera_attendance). `nodesk`: progress_data.nodesk_places -- the camera
    day of those with no desk on the board (1 Dec), as e["nodesk"]."""
    nodesk = {_key(k): v for k, v in (nodesk or {}).items()}
    faces = {_key(k): v for k, v in (faces or {}).items()}
    # 1 Dec: days HR's export covers only in part (25 Nov ends at 12:17, 26
    # Nov starts at 10:29), found once over the whole campus's export rows
    # -- never counted as absence or a late arrival; still shown (e["days"])
    gaps = export_gaps(rows)
    # 9 Dec: the machines' export ends 2 Dec (Odoo since) -- a score from
    # the machines alone says to when, so a week-old figure is not read as
    # today's
    end = max((d for r in rows or [] for d in (r.get("days") or {})),
              default=None)
    today = (now if now is not None else datetime.now()).strftime("%Y-%m-%d")
    stale = (" to %s" % datetime.strptime(end, "%Y-%m-%d").strftime("%d %b")
             if end and (datetime.strptime(today, "%Y-%m-%d")
                         - datetime.strptime(end, "%Y-%m-%d")).days > 3
             else "")
    rows = camera_attendance(drop_gaps(rows, gaps) + board_only(rows, people),
                             people, now, gaps, faces)
    board = {}
    for p in people or []:
        eid = p.get("employee_id")
        if eid:
            board[_key(eid)] = p
    photos = photos or {}
    out, seen = [], set()

    def one(eid, ro, r, p):
        e = _one(eid, ro, r, p)
        crew = crew_group(e["role"])
        if crew:
            # compared within their own kind of work, apart from the desks
            e.update(staff="workforce", home_dept=e["dept"], dept=crew)
        else:
            e.update(staff="office", home_dept=e["dept"])
        e["campus"] = campus
        e["nodesk"] = nodesk.get(eid) if p is None else None
        e["_gaps"] = gaps
        # 7 Dec: the days a camera saw them -- a named face (CCTV or the
        # gate) or their own desk's camera day -- for the days after the
        # machines' export ends (seen_days)
        e["seen_days"] = sorted(set(faces.get(eid) or ()) | {
            d for d, s in (e["days"] or {}).items()
            if s.get("source") == "camera"})
        return e

    def _one(eid, ro, r, p):
        w = one_way(r, gaps) if r else {}
        att = av.score(dict(w, days={d: s for d, s in (w.get("days") or {})
                                     .items() if d not in gaps})) \
            if r else None
        d = pv.period_score(p, hours[0], hours[1], now) if p else None
        a = activity(p) if p and d else None
        ds = int(round(d["score"])) if d else None
        ac = int(round(a["score"])) if a else None
        return {
            "eid": eid, "id": ro.get("employee_id") or eid,
            "name": ro.get("name") or "Code %s" % eid,
            "role": ro.get("designation") or "",
            "dept": ro.get("department") or "Other",
            "bu": ro.get("project") or "Other",
            "photo": photos.get(eid) or ro.get("photo") or "",
            "days": (r or {}).get("days") or {}, "board": p,
            "attendance": att, "desk": ds, "activity": ac,
            "desk_parts": d["parts"] if d else None,
            "desk_days": d["days"] if d else 0, "act": a,
            # by faces alone, or a desk seen on a day or two: no figure yet
            "productivity": productivity(att, ds, ac)
            if w.get("by") != "faces" else None,
            "days_in": r["days_in"] if r else None,
            "of": r["of"] if r else None,
            "usual_in": w.get("usual_in"),
            "usual_out": w.get("usual_out"),
            "hours": w.get("inside_h"),
            # what tells their usual day (one_way), and the machines' own
            "by": w.get("by"), "m_in": w.get("m_in"), "m_of": w.get("m_of"),
            "m_hours": w.get("m_hours"), "m_to": stale[4:],
            "measured": (("desk camera + activity" if ac is not None else
                          "desk camera" if ds is not None
                          else "machines" + stale)
                         + (", %d day%s camera only" % (
                             r["camera_days"],
                             "" if r["camera_days"] == 1 else "s")
                            if r.get("camera_days") else ""))
            if r else "desk camera only"}
    for r in rows or []:
        eid = _key(r["eid"])
        if not r.get("days_in") and not r.get("days"):
            # (25 Nov: somebody in only on a day the export cut short has
            # no whole day yet -- listed, their score not known yet)
            continue
        ro = roster.get(r["eid"], {}) or roster.get(eid, {})
        if not ro and eid in board:
            ro = {"employee_id": board[eid].get("employee_id"),
                  "name": board[eid].get("name"),
                  "photo": board[eid].get("photo")}
        out.append(one(eid, ro, r, board.get(eid)))
        seen.add(eid)
    for eid, p in board.items():
        if eid in seen:
            continue
        # a board employee the machines never saw at this campus: their
        # role says "designation, department[, project]" -- the board's own
        # "department" is the room, not a department
        role = [x.strip() for x in str(p.get("role") or "").split(",")]
        e = one(eid, roster.get(eid) or {
            "employee_id": p.get("employee_id"),
            "name": p.get("name"), "designation": role[0],
            "department": role[1] if len(role) > 1 and role[1] else "Other",
            "project": role[2] if len(role) > 2 and role[2] else "Other",
            "photo": p.get("photo")}, None, p)
        if e["productivity"] is not None:
            out.append(e)
    return out


def _mean(xs):
    xs = [x for x in xs if x is not None]
    return sum(xs) / float(len(xs)) if xs else None


def _hhmm(h):
    if h is None:
        return "&ndash;"
    m = int(round(h * 60))
    return "%02d:%02d" % ((m // 60) % 24, m % 60)


def _bars(values, labels, w=520, h=170):
    """A histogram: thin rounded bars, the count over each."""
    top = float(max(values) or 1)
    n = len(values)
    gap, pad, base, top_pad = 6, 6, h - 24, 16
    bw = (w - 2 * pad - gap * (n - 1)) / float(n)
    out = ['<svg viewBox="0 0 %d %d" width="100%%" role="img">' % (w, h),
           '<line x1="0" x2="%d" y1="%d" y2="%d" style="stroke:var(--line)"/>'
           % (w, base, base)]
    for i, v in enumerate(values):
        x = pad + i * (bw + gap)
        bh = (base - top_pad) * v / top
        if v:
            r = min(4.0, bw / 2, bh)
            out.append('<path d="M%.1f %d v-%.1f q0 -%.1f %.1f -%.1f h%.1f '
                       'q%.1f 0 %.1f %.1f v%.1f z" style="fill:var(--accent)"/>'
                       % (x, base, bh - r, r, r, r, bw - 2 * r, r, r, r,
                          bh - r))
            out.append('<text x="%.1f" y="%.1f" text-anchor="middle" '
                       'style="font-size:11px;fill:var(--t2)">%d</text>'
                       % (x + bw / 2, base - bh - 4, v))
        out.append('<text x="%.1f" y="%d" text-anchor="middle" '
                   'style="font-size:10.5px;fill:var(--t3)">%s</text>'
                   % (x + bw / 2, h - 6, labels[i]))
    out.append("</svg>")
    return "".join(out)


_CSS = """<style>
.pr .pr-hero{display:flex;justify-content:space-between;align-items:flex-end;
flex-wrap:wrap;gap:10px;margin:8px 0 14px}
.pr .pr-hero h2{font-size:26px;margin:0;letter-spacing:-.02em}
.pr .pr-hero p{margin:4px 0 0;color:var(--t3);font-size:13px;max-width:760px}
.pr .pr-badge{font-size:12px;color:var(--t2);border:1px solid var(--line);
border-radius:99px;padding:5px 12px;white-space:nowrap}
.pr .pr-kpis{display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));
gap:12px;margin-bottom:14px}
.pr .pr-kpis .ec-kpi{padding:14px 16px}
.pr .pr-two{display:grid;grid-template-columns:repeat(auto-fit,minmax(320px,1fr));
gap:14px;margin-bottom:14px}
.pr .pr-two .ec-card,.pr .pr-card{padding:14px 16px}
.pr h4{margin:0;font-size:14px}
.pr .pr-sub{font-size:12px;color:var(--t3);margin:2px 0 8px}
.pr .pr-cov{display:flex;height:22px;border-radius:7px;overflow:hidden;gap:2px;
margin:6px 0}
.pr .pr-cov i{display:block;height:100%}
.pr .pr-lg{display:flex;gap:16px;flex-wrap:wrap;font-size:12px;color:var(--t2)}
.pr .pr-lg b{display:inline-block;width:10px;height:10px;border-radius:3px;
margin-right:5px;vertical-align:-1px}
.pr table{width:100%;border-collapse:collapse;font-size:12.5px;
font-variant-numeric:tabular-nums}
.pr th{position:sticky;top:0;background:var(--s1);font-size:11px;
color:var(--t3);font-weight:650;text-align:right;padding:8px;
border-bottom:1px solid var(--line);white-space:nowrap;z-index:1}
.pr td{text-align:right;padding:6px 8px;border-bottom:1px solid var(--line);
white-space:nowrap;vertical-align:middle}
.pr th.l,.pr td.l{text-align:left;white-space:normal}
.pr td .sub{display:block;font-size:11px;color:var(--t3)}
.pr td.ph{width:38px;padding:4px 6px}
.pr td.ph img,.pr .nop{width:30px;height:30px;border-radius:50%;display:block;
object-fit:cover;background:var(--s2)}
.pr td.sc{text-align:left;min-width:120px}
.pr td.sc b{display:inline-block;min-width:24px;text-align:right;font-size:14px}
.pr td.sc i{display:inline-block;height:6px;border-radius:4px;
background:var(--accent);margin-left:8px;vertical-align:middle}
.pr .na{color:var(--t3);font-size:11px}
.pr tr.dh td{text-align:left;font-weight:700;font-size:13px;padding-top:14px;
border-bottom:2px solid var(--t2)}
.pr tr.dh td span{font-weight:400;color:var(--t3);font-size:12px;margin-left:6px}
.pr .pr-wrap{max-height:720px;overflow:auto;border-radius:12px}
.pr .hb{position:relative;height:18px;background:var(--s2);border-radius:5px;
min-width:160px}
.pr .hb i{position:absolute;left:0;top:0;bottom:0;border-radius:5px;
background:var(--accent);opacity:.75}
.pr .hb span{position:absolute;left:8px;top:1px;font-size:11.5px;font-weight:700}
.pr .pr-top{display:grid;grid-template-columns:repeat(auto-fit,minmax(210px,1fr));
gap:10px}
.pr .pr-top .ec-card{display:flex;gap:10px;align-items:center;padding:10px 12px}
.pr .pr-top img,.pr .pr-top .nop{width:44px;height:44px;border-radius:50%;
object-fit:cover}
.pr .pr-top b{display:block;font-size:13px}
.pr .pr-top span{display:block;font-size:11.5px;color:var(--t3)}
.pr .pr-top em{font-style:normal;font-weight:800;font-size:18px;
color:var(--accent);margin-left:auto}
.pr .pr-note{font-size:12px;color:var(--t3);line-height:1.6;margin-top:10px}
.pr .pr-note b{color:var(--t2)}
.pr .pr-kpis.k4{grid-template-columns:repeat(auto-fit,minmax(150px,1fr));
gap:10px;margin-bottom:10px}
.pr .pr-kpis.k4 .ec-kpi{padding:10px 14px}
.pr .pr-kpis.k4 .ec-kpi .v{font-size:22px;margin-top:2px}
.pr .pr-hero.sm{margin:2px 0 10px}
.pr .pr-hero.sm h2{font-size:21px}
.pr .pr-dc{padding:12px 14px;margin-bottom:6px;border-radius:14px}
.pr .pr-dc .nm{font-size:13.5px;font-weight:700;line-height:1.3;
min-height:2.6em;display:-webkit-box;-webkit-line-clamp:2;
-webkit-box-orient:vertical;overflow:hidden}
.pr .pr-dc .row{display:flex;align-items:baseline;gap:6px;margin-top:4px}
.pr .pr-dc .row b{font-size:30px;line-height:1;color:var(--accent);
letter-spacing:-.02em}
.pr .pr-dc .row span{font-size:11.5px;color:var(--t3)}
.pr .pr-dc .bar{height:6px;border-radius:4px;background:var(--s2);margin:8px 0}
.pr .pr-dc .bar i{display:block;height:100%;border-radius:4px;
background:var(--accent)}
.pr .pr-dc .ct{font-size:12px;color:var(--t2)}
.pr .pr-dc .ct b{color:var(--t1)}
.pr .pr-dt{max-height:640px;padding:0}
.pr .pr-dt td.rk{color:var(--t3);width:28px}
.pr .pr-dt td{padding:5px 8px}
</style>"""


def _styles(mode, *extra):
    """The style blocks, each its own block for Streamlit's markdown: two
    <style>s on one line end the first block at its </style> and leave
    the second open, and the page after it becomes the style's text (25
    Nov: the Productivity tiles came out unstyled, the heading gone)."""
    return "\n\n".join([css(mode), _CSS] + list(extra)) + "\n\n"


def _photo(e, cls=""):
    return ('<img src="%s" alt="">' % esc(e["photo"])) if e.get("photo") \
        else '<i class="nop"></i>'


def summary_html(mode, emps, days, made="", visitors=0):
    """The top of the page: the campus in figures and pictures.
    `visitors`: employees through its machines who punch mostly at another
    campus -- left out, and said so."""
    if not emps:
        return ""
    n = len(emps)
    prod = [e["productivity"] for e in emps if e["productivity"] is not None]
    with_desk = [e for e in emps if e["desk"] is not None]
    with_act = [e for e in emps if e["activity"] is not None]
    ins = sorted(e["usual_in"] for e in emps if e["usual_in"] is not None)
    pres = _mean([e["days_in"] / float(e["of"]) for e in emps
                  if e.get("of")])
    comp = _mean([e["act"]["computer"] for e in with_act])
    tiles = [
        ("Employees scored", "%d" % n, "100%% of 140-H's employees%s" % (
            " &middot; %d from 141-D left out" % visitors if visitors
            else "")),
        ("Presence, average", "%d" % round(_mean(prod)) if prod else "-",
         "of 100 &middot; attendance, desk, activity"),
        ("In the building, a day", "%.1f h" % (_mean([e["hours"] for e in emps])
                                                or 0),
         "IN to OUT, days that end on an OUT"),
        ("Usual arrival", _hhmm(ins[len(ins) // 2]) if ins else "-",
         "the middle employee's first IN"),
        ("Days present", "%d%%" % round(100 * pres) if pres is not None
         else "-", "of the working days"),
        ("Desk measured by camera", "%d" % len(with_desk),
         "their own named desk in a camera"),
        ("On the computer", "%d%%" % round(comp) if comp is not None else "-",
         "of desk time, where the screen is seen (%d)" % len(with_act)),
        ("Attendance score, average", "%d" % round(_mean(
            [e["attendance"] for e in emps]) or 0), "machines, everybody")]
    bins = [0] * 10
    for v in prod:
        bins[min(9, int(v // 10))] += 1
    arr = defaultdict(int)
    for t in ins:
        arr[min(max(int(t) - 7, 0), 9)] += 1
    n_desk, n_act = len(with_desk), len(with_act)
    cov = [("var(--accent)", n_act, "desk camera + activity"),
           ("var(--accent)", n_desk - n_act, "desk camera"),
           ("var(--line2)", n - n_desk, "machines only")]
    dept = group_rows(emps, "dept")
    units = group_rows(emps, "bu")
    top = sorted(with_desk, key=lambda e: -e["productivity"])[:8]
    return "".join([
        _styles(mode), '<div class="ec pr">',
        '<div class="pr-hero"><div><h2>Presence &middot; 140-H</h2><p>'
        'Every 140-H employee (most of their punches at its machines), %s to '
        '%s: time in the building from the attendance machines, and where a '
        'camera sees their own desk, the time at it and what went on there.'
        '</p></div>'
        '<span class="pr-badge">%d employees &middot; %s</span></div>'
        % (esc(days[0]) if days else "", esc(days[-1]) if days else "", n,
           esc(made)),
        '<div class="pr-kpis">%s</div>' % "".join(
            '<div class="ec-card ec-kpi"><div class="k">%s</div><div class="v">'
            '%s</div><div class="s">%s</div></div>' % (k, v, s)
            for k, v, s in tiles),
        '<div class="pr-two"><div class="ec-card"><h4>Presence score, '
        'every employee</h4><div class="pr-sub">employees per band of 10 '
        'points</div>%s</div>' % _bars(bins, ["%d" % (10 * i)
                                               for i in range(10)]),
        '<div class="ec-card"><h4>When people usually arrive</h4><div '
        'class="pr-sub">employees by the hour of their usual first IN '
        '&mdash; later shifts too</div>%s</div></div>' % _bars(
            [arr[i] for i in range(10)],
            ["%02d" % (7 + i) if i < 9 else "16+" for i in range(10)]),
        '<div class="ec-card pr-card"><h4>How each employee is measured</h4>'
        '<div class="pr-cov">%s</div><div class="pr-lg">%s</div></div>' % (
            "".join('<i style="width:%.2f%%;background:%s;opacity:%s"></i>'
                    % (100.0 * k / n, c, "1" if i == 0 else ".55" if i == 1
                       else "1") for i, (c, k, _) in enumerate(cov) if k),
            "".join('<span><b style="background:%s;opacity:%s"></b>%s: %d'
                    '</span>' % (c, "1" if i == 0 else ".55" if i == 1
                                 else "1", lab, k)
                    for i, (c, k, lab) in enumerate(cov))),
        '<div class="ec-h"><span class="t">Highest presence, measured at '
        'the desk too</span></div><div class="pr-top">%s</div>' % "".join(
            '<div class="ec-card">%s<div><b>%s</b><span>%s</span></div><em>%d'
            '</em></div>' % (_photo(e), esc(e["name"]), esc(e["dept"]),
                             e["productivity"]) for e in top),
        (_group_table("Business units", "presence averaged over each "
                      "business unit's employees", "Business unit", units)
         if len(units) > 1 else ""),
        _group_table("Departments", "presence averaged over each "
                     "department's employees", "Department", dept),
        '</div>'])


def _kpis(tiles):
    return '<div class="pr-kpis k4">%s</div>' % "".join(
        '<div class="ec-card ec-kpi"><div class="k">%s</div><div class="v">%s'
        '</div><div class="s">%s</div></div>' % t for t in tiles)


STAR = "&#9733;"


def screen_unseen(e, days=ACT_DAYS):
    """Their desk's activity was read, but no screen was ever seen there
    (the camera's angle): "on the computer" cannot be told at that desk,
    so the activity part is as measured as it can be."""
    recs = [r for r in (e.get("board") or {}).get("history") or []
            if r.get("computer_min") is not None
            and (r.get("desk_min") or 0) > 0][-days:]
    return bool(recs) and sum(float(r.get("computer_min") or 0)
                              for r in recs) <= 0


# Recorders the pass reads at 640x360 (rooms.yaml stream "sub"; their AC
# calibrations are in those pixels): no screen or phone can be made out at
# their desks -- 27 Nov, every activity row of nvr4's (the Basement's)
# desks was "desk" or "away".
LOW_RES = ("nvr1", "nvr4")


def activity_untold(e):
    """Why desk activity cannot be told at their desk: "low" (a camera read
    at low resolution), "screen" (no screen ever in its view), else ""."""
    if str((e.get("board") or {}).get("recorder") or "") in LOW_RES:
        return "low"
    return "screen" if screen_unseen(e) else ""


# 27 Nov night (Shamroze, on a starred card with 1 h at the desk and 8 h
# "in the building, place not seen": "ye result not good"): the desk must
# show them for this much of their time in the building, on average, for
# the star -- far less, and the desk named for them is in doubt (on 26 Nov
# the desk-camera staff were at their desks 55% of it; 9 under 30%).
DESK_SEEN_MIN = 0.30
# 28 Nov (Shamroze, again on a starred card: "8 hour nazar hi nahi aya ...
# bs 1 hour"): both shares are now of their time in the building BY THE
# MACHINES. The board's desk_pct is of the camera's own first-to-last
# sighting, so somebody seen at their desk only from 12:00 to 13:00 was
# "100% at the desk". And the cameras must place them -- the desk, meeting
# rooms, the cafe, the other campus ... -- for at least half that time.
# On 28 Nov this kept 38 of 70 stars at 140-H and 11 of 32 at 141-C/D.
SEEN_MIN = 0.50
DAY_MIN = 120.0           # a day shorter than this in the building: skipped
_NOT_PLACED = ("inside", "out", "unknown", "campus", "desk")


def outside_min(s):
    """Minutes out of the building between a day's first IN and last OUT
    (the machines' outings)."""
    tot = 0.0
    for o in s.get("outings") or []:
        try:
            a, b = (datetime.fromisoformat(x) if isinstance(x, str) else x
                    for x in o[:2])
            tot += max(0.0, (b - a).total_seconds() / 60.0)
        except (TypeError, ValueError, AttributeError):
            continue
    return tot


def day_shares(e, days=ACT_DAYS, minutes=False):
    """[(at the desk, placed by a camera)] as shares (0-1) of each of
    their last days in the building by the machines -- whole days the board
    has a desk record for and the machines closed (every IN met an OUT).
    `minutes`: [(desk, placed, in the building)] in minutes instead."""
    return [(desk, seen, inside) if minutes else
            (desk / inside, seen / inside)
            for _, desk, seen, inside, _ in _day_minutes(e, days)]


def _day_minutes(e, days=ACT_DAYS):
    """Each of their last whole machine days (see day_shares) as (day,
    at the desk, placed by a camera, in the building, places_day's totals
    or {}) in minutes."""
    p = e.get("board") or {}
    nd = e.get("nodesk") or {}
    if not p and nd.get("places_days"):
        # no desk on the board (1 Dec): their faces, the gate and the
        # machines place them; nothing is at a desk
        for day in sorted(nd["places_days"]):
            s = (e.get("days") or {}).get(day) or {}
            inside = float(s.get("inside_min") or 0.0)
            if day == e.get("_cut") or not s.get("closed", True) \
                    or inside < DAY_MIN or day in (e.get("_gaps") or ()):
                continue
            pl = nd["places_days"][day] or {}
            # at whatever desk their face was seen in (progress_data.
            # desk_face_hits), and the places
            desk = float(pl.get("desk") or 0.0)
            other = sum(float(v or 0.0) for k, v in pl.items()
                        if k not in _NOT_PLACED)
            campus = max(0.0, float(pl.get("campus") or 0.0) - outside_min(s))
            yield (day, min(inside, desk), min(inside, desk + other + campus),
                   inside, pl)
        return
    placed = p.get("places_days") or {}
    hist = [r for r in p.get("history") or [] if r.get("desk_min") is not None]
    # 1 Dec: over the days the places were tracked, where there are any --
    # older desk-only days left "untracked" a fifth of 140-H's time
    tracked = [r for r in hist if placed.get(r.get("day"))]
    use = tracked or hist
    # 22 Dec, 00:50: the day that had just begun took the place of a whole
    # one, and six people lost their star until the evening
    if use:
        s = (e.get("days") or {}).get(use[-1].get("day")) or {}
        if not s.get("closed", True) \
                or float(s.get("inside_min") or 0.0) < DAY_MIN:
            use = use[:-1] or use
    for h in use[-days:]:
        day = h.get("day")
        s = (e.get("days") or {}).get(day) or {}
        inside = float(s.get("inside_min") or 0.0)
        # 1 Dec: a day the export covers only in part (_gaps) has no whole
        # time in the building to be a share of
        if day == e.get("_cut") or not s.get("closed", True) \
                or inside < DAY_MIN or day in (e.get("_gaps") or ()):
            continue
        pl = placed.get(day) or {}
        desk = max(float(h["desk_min"]), float(pl.get("desk") or 0.0))
        other = sum(float(v or 0.0) for k, v in pl.items()
                    if k not in _NOT_PLACED)
        campus = max(0.0, float(pl.get("campus") or 0.0) - outside_min(s))
        yield (day, min(inside, desk), min(inside, desk + other + campus),
               inside, pl)


# Why the rest of their time in the building was not seen (28 Nov, the
# master brief: "every not-seen case has a state/reason"), from what
# places_day already tells apart -- in this order, each capped by what is
# left: their desk camera watching an empty seat while the machines say
# inside and no camera named them anywhere ("inside": a corridor, a
# restroom, a room without a camera that reads faces); no watching at all
# ("unknown": the desk camera or the loop down, or between passes); and
# what no record covers.
NOT_SEEN = (("desk_empty", "in the building where no camera reads faces "
                           "(their desk seen empty)"),
            ("unwatched", "not watched (the desk camera or the loop was "
                          "down)"),
            ("untracked", "on days before places were tracked (the desk "
                          "only)"),
            ("no_record", "no camera record of the time"))


def not_seen(e, days=ACT_DAYS):
    """The minutes of their time in the building that no camera placed, by
    reason (NOT_SEEN), over the same days as coverage(): {reason:
    minutes}, or None without a whole machine day."""
    out, any_day = {k: 0.0 for k, _ in NOT_SEEN}, False
    for _, _, seen, inside, pl in _day_minutes(e, days):
        any_day = True
        rest = max(0.0, inside - seen)
        if not pl:                   # places_day had not the day (26 Nov on)
            out["untracked"] += rest
            continue
        empty = min(rest, float(pl.get("inside") or 0.0))
        unwatched = min(rest - empty, float(pl.get("unknown") or 0.0))
        out["desk_empty"] += empty
        out["unwatched"] += unwatched
        out["no_record"] += rest - empty - unwatched
    return out if any_day else None


def desk_seen(e, days=ACT_DAYS):
    """Their mean share of their time in the building at their own desk,
    over their last days (0-1), or None: of the machines' time where they
    have it, else of the camera's own first-to-last sighting."""
    if not e.get("board"):
        return None                  # no desk on the board: nothing to say
    sh = day_shares(e, days)
    if sh:
        return sum(a for a, _ in sh) / len(sh)
    vals = [float(r["desk_pct"]) for r in (e.get("board") or {}).get(
        "history") or [] if r.get("desk_pct") is not None][-days:]
    return sum(vals) / len(vals) if vals else None


def day_seen(e, days=ACT_DAYS):
    """Their mean share of their time in the building (by the machines)
    that a camera placed them somewhere -- the desk or a known place --
    over their last days (0-1), or None without a whole machine day."""
    sh = day_shares(e, days)
    return sum(b for _, b in sh) / len(sh) if sh else None


def coverage(e, days=ACT_DAYS):
    """Observation coverage over their last whole machine days, as
    minutes (28 Nov, the master brief: "display numerator, denominator,
    time window"): {"seen", "inside", "days"} or None."""
    sh = day_shares(e, days, minutes=True)
    if not sh:
        return None
    return {"seen": sum(s for _, s, _ in sh),
            "inside": sum(i for _, _, i in sh), "days": len(sh)}


def complete(e):
    """Every part of an office employee's productivity that the cameras
    can measure, measured -- the attendance machines, their own desk in a
    camera (and it shows them for a fair part of their day: DESK_SEEN_MIN),
    the cameras placing them for most of it (SEEN_MIN), and what went on
    at the desk (desk activity; where the camera cannot tell it -- no
    screen in view, or a low-resolution camera -- that part is not waited
    for). Shamroze, 27 Nov: "jin employees ki productivity poori ho jaye,
    un ke report card par star"."""
    seen, placed = desk_seen(e), day_seen(e)
    return (e.get("staff") != "workforce"
            and e.get("attendance") is not None
            and e.get("desk") is not None
            and seen is not None and seen >= DESK_SEEN_MIN
            and placed is not None and placed >= SEEN_MIN
            and (e.get("activity") is not None or bool(activity_untold(e))))


def missing(e):
    """What is not measured yet, in words ("" when complete)."""
    if e.get("staff") == "workforce" or complete(e):
        return ""
    out = []
    if e.get("attendance") is None:
        out.append("attendance")
    seen, placed = desk_seen(e), day_seen(e)
    if e.get("desk") is None and e.get("board"):
        # 9 Dec: their desk IS named; its camera has not shown them on a
        # recent day (the recorder off, or they sat elsewhere)
        out.append("desk camera (their named desk has not shown them on a "
                   "recent day)")
    elif e.get("desk") is None:
        out.append("desk camera (their desk not named in a camera yet)")
    elif seen is None or seen < DESK_SEEN_MIN:
        out.append("most of their day: the desk named for them shows them "
                   "%s of their time in the building — being checked" % (
                       "%d%%" % round(100 * seen) if seen is not None
                       else "too little"))
    elif placed is None:
        out.append("a whole day by the machines (no day with every IN "
                   "matched by an OUT yet)")
    elif placed < SEEN_MIN:
        out.append("most of their day: the cameras placed them for %d%% of "
                   "their time in the building, under half — the rest in "
                   "the building where no camera reads faces"
                   % round(100 * placed))
    elif e.get("activity") is None:
        out.append("desk activity (not read yet)")
    return ", ".join(out)


def _when(x):
    """A punch time as a datetime (a pandas Timestamp is one), or None."""
    if x is None or x != x:
        return None
    if isinstance(x, str):
        if x.startswith("ts:"):      # the hosted copy (progress_data._jsonable)
            x = x[3:]
        try:
            return datetime.fromisoformat(x)
        except ValueError:
            return None
    return x if isinstance(x, datetime) else None


GAP_START_H = 9.0         # a whole weekday has a punch before 09:00 ...
CUT_BEFORE = 17.0         # ... and one after 17:00 (attendance.CUT_BEFORE)


def _hr(x):
    t = _when(x)
    return None if t is None else t.hour + t.minute / 60.0


def _punch_span(rows):
    """{day: (earliest, latest) punch hour} over every row's days."""
    out = {}
    for r in rows or []:
        for d, s in (r.get("days") or {}).items():
            s = s or {}
            for x in [s.get("first_in"), s.get("last_out")] + [
                    t for o in s.get("outings") or [] for t in o]:
                h = _hr(x)
                if h is not None:
                    lo, hi = out.get(d, (h, h))
                    out[d] = (min(lo, h), max(hi, h))
    return out


def export_gaps(rows):
    """The weekdays HR's export covers only in part (1 Dec: 25 Nov ends at
    12:17, 26 Nov starts at 10:29 -- 77 in against 89-102 on whole days):
    no punch before GAP_START_H, or none after CUT_BEFORE, where the
    campus's usual weekday has both (so a campus nobody enters before 09:00
    loses no day) -- and the export's last day when it is cut. Over the
    whole campus's rows, never a filtered pool. A set of days."""
    import pandas as pd
    span = _punch_span(rows)
    if not span:
        return set()
    week = {d: v for d, v in span.items() if pd.Timestamp(d).dayofweek < 5}
    los = sorted(lo for lo, _ in week.values()) or [0.0]
    his = sorted(hi for _, hi in week.values()) or [24.0]
    early = los[len(los) // 2] < GAP_START_H
    late = his[len(his) // 2] >= CUT_BEFORE
    out = {d for d, (lo, hi) in week.items()
           if (early and lo >= GAP_START_H) or (late and hi < CUT_BEFORE)}
    last = max(span)
    if span[last][1] < CUT_BEFORE:
        out.add(last)
    return out


def drop_gaps(rows, gaps):
    """HR's rows with the export's gap days (export_gaps) no longer counted
    (1 Dec: everybody "absent" or "late" on 25-26 Nov): `of` and `days_in`
    less them, the usual in / out and the hours again without them, as
    attendance.summary works them out. summary already left a cut last day
    out of both. The days stay on the row, to be shown. New rows."""
    import pandas as pd
    if not gaps:
        return rows
    span = _punch_span(rows)
    last = max(span) if span else None
    counted = {d for d in gaps if pd.Timestamp(d).dayofweek < 5
               and not (d == last and span[d][1] < CUT_BEFORE)}
    out = []
    for r in rows or []:
        days = r.get("days") or {}
        new = dict(r, of=max(0, (r.get("of") or 0) - len(counted)),
                   days_in=max(0, (r.get("days_in") or 0)
                               - sum(1 for d in counted if d in days)))
        if any(d in gaps for d in days):
            work = [s for d, s in days.items() if d not in gaps
                    and pd.Timestamp(d).dayofweek < 5
                    and _hr(s.get("first_in")) is not None]
            ins = sorted(_hr(s["first_in"]) for s in work)
            outs = sorted(h for h in (_hr(s.get("last_out")) for s in work)
                          if h is not None)
            closed = [s for s in work if s.get("closed", True)]
            new.update(usual_in=ins[len(ins) // 2] if ins else None,
                       usual_out=outs[len(outs) // 2] if outs else None,
                       inside_h=(sum(float(s.get("inside_min") or 0.0)
                                     for s in closed) / 60.0 / len(closed))
                       if closed else None, hours_days=len(closed))
        out.append(new)
    return out


STILL_IN_H = 2.0          # hours past their usual day an open IN still counts


def present_now(rows, day, roster=None):
    """Who is in the building now by the attendance machines -- an IN
    today with no OUT after it -- counted, never named (28 Nov, Shamroze:
    on the front door, of the people in, "itne workforce staff ... itne is
    department ke"): {"in", "workforce", "office", "depts": [(department,
    n)] most first, "as_of": the day's latest punch} or None without a
    punch that day. rows: attendance.summary's (or the hosted copy, which
    carries designation and department itself); roster: {eid: directory
    row} where the rows do not."""
    roster = roster or {}
    depts, n, crew, last = defaultdict(int), 0, 0, None
    for r in rows or []:
        s = (r.get("days") or {}).get(day) or {}
        for k in ("first_in", "last_out"):
            t = _when(s.get(k))
            if t is not None and (last is None or t > last):
                last = t
    for r in rows or []:
        s = (r.get("days") or {}).get(day) or {}
        if s.get("first_in") is None or s.get("closed", True):
            continue
        # Many never punch OUT on the way home, often after punching back
        # IN from a break (27 Nov, 141: 92 "still in" at 23:57, the last
        # IN at 21:22 or 22:49). At the machines' latest punch an open IN
        # counts while their usual leaving time (and an hour) has not
        # passed, or while it is under STILL_IN_H old; without a usual
        # leaving time, while under a day (9 h) and STILL_IN_H old.
        back = [_when(o[1]) for o in s.get("outings") or [] if len(o) > 1]
        ins = [t for t in back + [_when(s.get("first_in"))] if t is not None]
        if last is not None and ins:
            age_h = (last - max(ins)).total_seconds() / 3600.0
            try:
                usual_out = float(r.get("usual_out"))
            except (TypeError, ValueError):
                usual_out = None
            if usual_out is not None and usual_out == usual_out:
                keep = (last.hour + last.minute / 60.0 <= usual_out + 1.0
                        or age_h <= STILL_IN_H)
            else:
                keep = age_h <= 9.0 + STILL_IN_H
            if not keep:
                continue
        who = roster.get(r.get("eid")) or r
        n += 1
        if crew_group(who.get("designation")):
            crew += 1
        else:
            depts[who.get("department") or "Other"] += 1
    if last is None:
        return None
    return {"in": n, "workforce": crew, "office": n - crew,
            "depts": small_teams_folded(depts), "as_of": last}


# 17 Dec: a person counts "in" while a camera named them inside within this
# many minutes. Measured on 15-16 Dec: of those certainly still in (a face
# before and after the clock), a face in the last 3 h at 75-95% (2 h 55-85%),
# so the rest is "not seen lately" -- may have left -- never "out".
RECENT_MIN = 180


def seen_today(rows, faces, day, roster=None, gate=None, now_min=None,
               recent=RECENT_MIN):
    """present_now's shape from the cameras' faces (17 Dec, Shamroze: on the
    front door's campus card, "kitne aaye hue hain ... supporting staff
    itna ... employees itne ... technology kitne"): the campus's staff named
    by a camera today (gate or CCTV, face_marks), workforce apart and by
    department -- counted, never named. A face says the person came today,
    not that they are still in. rows: the campus's staff (attendance.summary
    rows, or the hosted copy that carries designation and department);
    faces: face_marks' {key: {day: (first, last, n)}} (lists on the hosted
    page). None when nobody of the campus is named that day.

    gate: gate_marks' {key: {day: last minute at a turnstile}} (17 Dec, the
    security head: in / out). A turnstile camera sees a face only on the way
    OUT, so a person whose last face of the day is the gate's is "out" --
    left through the gate, and not seen inside since. The rest: "in" when a
    camera named them inside within `recent` minutes of now_min (minutes
    after midnight; None = every one), else "quiet" -- not seen lately, may
    have left unseen. Adds inside / left / quiet / dept_io [(department, in,
    out, quiet)], support staff as one line. A person who came back in
    unseen reads "out" until a camera inside names them again."""
    roster = roster or {}
    depts, n, crew, crew_of, last = defaultdict(int), 0, 0, 0, None
    faces = {_key(k): v for k, v in (faces or {}).items()}
    gate = {_key(k): v for k, v in (gate or {}).items()} if gate is not None \
        else None
    io, tot = defaultdict(lambda: [0, 0, 0]), [0, 0, 0]
    crew_io = [0, 0, 0]
    for r in rows or []:
        who = roster.get(r.get("eid")) or r
        group = crew_group(who.get("designation"))
        crew_of += bool(group)
        mark = (faces.get(_key(r.get("eid"))) or {}).get(day)
        if not mark:
            continue
        n += 1
        if mark[1] is not None and (last is None or mark[1] > last):
            last = mark[1]
        g = ((gate or {}).get(_key(r.get("eid"))) or {}).get(day)
        if (g is not None and mark[1] is not None
                and float(g) >= float(mark[1]) - 0.1):
            k = 1                                       # left by the gate
        elif (now_min is None or mark[1] is None
              or float(now_min) - float(mark[1]) <= recent):
            k = 0                                       # seen inside lately
        else:
            k = 2                                       # not seen lately
        tot[k] += 1
        if group:
            crew += 1
            crew_io[k] += 1
        else:
            d = who.get("department") or "Other"
            depts[d] += 1
            io[d][k] += 1
    if not n:
        return None
    got = {"in": n, "workforce": crew, "office": n - crew,
           "depts": small_teams_folded(depts), "of": len(rows or []),
           "crew_of": crew_of, "how": "faces",
           "as_of": None if last is None else "%02d:%02d" % divmod(
               int(last), 60)}
    if gate is not None:
        named = [d for d, _ in got["depts"] if d != "Other teams"]
        rest = [0, 0, 0]
        for d, v in io.items():
            if d not in named:
                rest = [a + b for a, b in zip(rest, v)]
        rows_ = [(d,) + tuple(io[d]) for d in named]
        if "Other teams" in [d for d, _ in got["depts"]]:
            rows_.append(("Other teams",) + tuple(rest))
        if crew:
            rows_.append(("Support staff",) + tuple(crew_io))
        got.update(inside=tot[0], left=tot[1], quiet=tot[2], dept_io=rows_,
                   recent_h=recent / 60.0)
    return got


# A team with fewer people in than this is not named on the front door
# (3 Dec): "Tech 1" says who is in. Elsewhere small groups are hidden too
# (today_view.DH_MIN_PEOPLE; ceo_brief never names a team under 5).
SMALL_TEAM = 3


def small_teams_folded(depts, least=SMALL_TEAM):
    """[(department, n)] most first, the teams under `least` folded into one
    "Other teams" -- left out (still counted in the totals) when that too is
    under `least`."""
    big = sorted(((d, k) for d, k in depts.items() if k >= least),
                 key=lambda kv: (-kv[1], kv[0]))
    rest = sum(k for k in depts.values() if k < least)
    return big + ([("Other teams", rest)] if rest >= least else [])


def star_html(e):
    """The gold star beside a complete employee's name, else nothing."""
    return ('<span title="Fully observed: attendance, desk camera and desk '
            'activity measured, and the cameras placed them for at least '
            'half of their time in the building" aria-label="complete" '
            'style="color:'
            '#d99a00;margin-left:.3em">%s</span>' % STAR) if complete(e) \
        else ""


def top_html(mode, emps, days, made="", visitors=0, crew=0, campus="140-H",
             other="141-D"):
    """The page's short top (Shamroze, 25 Nov night: "chhota banao ... itna
    lamba kyun"): a line of title and four figures -- employees monitored,
    the average productivity, departments, desks a camera sees. `campus`
    the page's, `other` where its visitors mostly punch (27 Nov: 141-C/D's
    page too)."""
    if not emps:
        return ""
    n = len(emps)
    prod = _mean([e["productivity"] for e in emps])
    n_desk = sum(1 for e in emps if e["desk"] is not None)
    n_dept = len({e["dept"] for e in emps})
    c = esc(campus)
    return "".join([
        _styles(mode), '<div class="ec pr">',
        '<div class="pr-hero sm"><div><h2>Presence &middot; %s</h2>'
        '<p><b>Open a department, then a person, for their report card.'
        '</b> %s to %s &middot; %s</p></div><span class="pr-badge">'
        '%s</span></div>' % (
            c, esc(days[0]) if days else "", esc(days[-1]) if days else "",
            "attendance machines for everybody, the desk camera where it "
            "sees their own desk" if n_desk else
            "the attendance machines alone: no desk here is named in a "
            "camera yet, so the score is attendance only &mdash; higher than "
            "a campus measured at the desk too, not to be set beside it",
            esc(made)),
        _kpis([
            ("Employees monitored", "%d" % n, "%s%s" % (
                "+ %d workforce staff apart = all %d of %s" % (
                    crew, n + crew, c) if crew else "100% of " + c,
                " &middot; %d visitors from %s left out" % (visitors,
                                                            esc(other))
                if visitors else "")),
            ("Presence, average", "%d" % round(prod) if prod is not None
             else "-", "of 100"),
            ("Departments", "%d" % n_dept, "open one for its people"),
            ("Desks seen by camera", "%d" % n_desk,
             ("%s %d complete (attendance, desk and activity) &middot; the "
              "rest by the machines alone" % (
                  STAR, sum(1 for e in emps if complete(e))))
             if n_desk else "none named here yet: the machines alone")]),
        '</div>'])


def dept_cards(emps):
    """[(department, its employees, flash card html)], the biggest first:
    the department's productivity, how many of its employees are
    monitored and how many of their desks a camera sees."""
    out = []
    for name, es, _ in group_rows(emps, "dept"):
        p = _mean([e["productivity"] for e in es])
        seen = sum(1 for e in es if e["desk"] is not None)
        out.append((name, es,
                    '<div class="ec pr"><div class="ec-card pr-dc"><div '
                    'class="nm" title="%s">%s</div><div class="row"><b>%s</b>'
                    '<span>presence</span></div><div class="bar"><i '
                    'style="width:%d%%"></i></div><div class="ct"><b>%d</b> '
                    'employee%s monitored &middot; %d desk%s by camera</div>'
                    '</div></div>'
                    % (esc(name), esc(name), "%d" % round(p) if p is not None
                       else "-", round(p or 0), len(es),
                       "" if len(es) == 1 else "s", seen,
                       "" if seen == 1 else "s")))
    return out


def dept_head_html(mode, name, es, emps):
    """The department opened: its report card -- employees monitored, its
    productivity beside 140-H's, attendance, hours, arrival."""
    p = _mean([e["productivity"] for e in es])
    allp = _mean([e["productivity"] for e in emps])
    at = _mean([e["attendance"] for e in es])
    hr = _mean([e["hours"] for e in es])
    ins = sorted(e["usual_in"] for e in es if e["usual_in"] is not None)
    seen = sum(1 for e in es if e["desk"] is not None)
    return "".join([
        _styles(mode), '<div class="ec pr">',
        '<div class="pr-hero sm"><div><h2>%s</h2><p>%d employee%s monitored'
        ' &middot; highest presence first &middot; click a person for '
        'their profile</p></div></div>' % (esc(name), len(es),
                                           "" if len(es) == 1 else "s"),
        _kpis([
            ("Presence", "%d" % round(p) if p is not None else "-",
             "%s average %s" % (esc((es[0].get("campus") if es else None)
                                    or "140-H"),
                                "%d" % round(allp) if allp is not None
                                else "-")),
            ("Employees monitored", "%d" % len(es),
             "%d desk%s seen by camera" % (seen, "" if seen == 1 else "s")),
            ("Attendance score", "%d" % round(at) if at is not None else "-",
             "the machines"),
            ("In the building, a day", "%.1f h" % hr if hr is not None
             else "-", "usual arrival %s" % (_hhmm(ins[len(ins) // 2])
                                             if ins else "-"))]),
        '</div>'])


def dept_table_html(mode, es):
    """The department's people, highest productivity first, in the page's
    own colours (Streamlit's table is dark on the light page -- 25 Nov:
    "ajeeb lag raha hai"): rank, photo, name and role, the productivity
    bar, attendance, desk, activity, days in, the usual in and out."""
    rows = []
    for i, e in enumerate(sorted(es, key=lambda e: -(e["productivity"] or 0)),
                          1):
        p = e["productivity"]
        rows.append(
            '<tr><td class="rk">%d</td><td class="ph">%s</td><td class="l">'
            '<b>%s</b><span class="sub">%s</span></td><td class="l"><div '
            'class="hb"><i style="width:%d%%"></i><span>%s</span></div></td>'
            '<td>%s</td><td>%s</td><td>%s</td><td>%s</td><td>%s&ndash;%s</td>'
            '<td>%s</td></tr>'
            % (i, _photo(e), esc(e["name"]), esc(e["role"]), p or 0,
               "%d" % p if p is not None else "-",
               e["attendance"] if e["attendance"] is not None else "&ndash;",
               e["desk"] if e["desk"] is not None else "&ndash;",
               e["activity"] if e["activity"] is not None else "&ndash;",
               ("%d/%d" % (e["days_in"], e["of"])) if e["days_in"] is not None
               and e.get("of") else "&ndash;",
               _hhmm(e["usual_in"]), _hhmm(e["usual_out"]),
               "%.1f h" % e["hours"] if e["hours"] is not None
               else "&ndash;"))
    return "".join([
        _styles(mode), '<div class="ec pr"><div class="ec-card pr-wrap '
        'pr-dt"><table><thead><tr><th>#</th><th></th><th class="l">Employee'
        '</th><th class="l">Presence</th><th>Attendance</th><th>Desk</th>'
        '<th>Activity</th><th>Days in</th><th>Usual in&ndash;out</th><th>'
        'In the building</th></tr></thead><tbody>%s</tbody></table></div>'
        '<div class="pr-note">Presence = attendance 40%%, desk 40%%, '
        'desk activity 20%%; &ndash; where a part is not measured (its '
        'weight goes to the others).</div></div>' % "".join(rows)])


def group_rows(emps, key):
    """[(name, employees, html row)] grouped by `key` ("dept" or "bu"),
    the biggest first."""
    by = defaultdict(list)
    for e in emps:
        by[e[key]].append(e)
    out = []
    for name, es in sorted(by.items(), key=lambda kv: (-len(kv[1]), kv[0])):
        p = _mean([e["productivity"] for e in es])
        dk = _mean([e["desk"] for e in es])
        at = _mean([e["attendance"] for e in es])
        hr = _mean([e["hours"] for e in es])
        out.append((name, es,
                    '<tr><td class="l"><b>%s</b></td><td>%d</td><td class="l">'
                    '<div class="hb"><i style="width:%d%%"></i><span>%s</span>'
                    '</div></td><td>%s</td><td>%s</td><td>%s</td><td>%d of %d'
                    '</td></tr>'
                    % (esc(name), len(es), round(p or 0), "%d" % round(p)
                       if p is not None else "-",
                       "%d" % round(at) if at is not None else "&ndash;",
                       "%d" % round(dk) if dk is not None else "&ndash;",
                       "%.1f h" % hr if hr is not None else "&ndash;",
                       sum(1 for e in es if e["desk"] is not None), len(es))))
    return out


def _group_table(title, sub, first, rows):
    return ('<div class="ec-h"><span class="t">%s</span><span class="c">%s'
            '</span></div><div class="ec-card"><table><thead><tr><th class="l">'
            '%s</th><th>Employees</th><th class="l">Presence</th>'
            '<th>Attendance</th><th>Desk</th><th>In the building</th>'
            '<th>Desk in a camera</th></tr></thead><tbody>%s</tbody></table>'
            '</div>' % (title, sub, first, "".join(r for _, _, r in rows)))


def _ord(n):
    return "%d%s" % (n, "th" if 10 <= n % 100 <= 20 else
                     {1: "st", 2: "nd", 3: "rd"}.get(n % 10, "th"))


def profile_html(mode, e, emps):
    """One employee: who, the scores and their parts, where they stand
    among their department's colleagues (a bar each, theirs marked), and
    every day by the machines."""
    mates = sorted([x for x in emps if x["dept"] == e["dept"]
                    and x["productivity"] is not None],
                   key=lambda x: -x["productivity"])
    rank = next((i + 1 for i, x in enumerate(mates) if x["eid"] == e["eid"]),
                None)
    dept_avg = _mean([x["productivity"] for x in mates])
    bu_avg = _mean([x["productivity"] for x in emps if x["bu"] == e["bu"]
                    and x["productivity"] is not None])
    all_avg = _mean([x["productivity"] for x in emps
                     if x["productivity"] is not None])
    d, a = e.get("desk_parts"), e.get("act")

    def tile(k, v, s):
        return ('<div class="ec-card ec-kpi"><div class="k">%s</div><div '
                'class="v">%s</div><div class="s">%s</div></div>'
                % (k, "-" if v is None else "%d" % v, s))
    att_sub = "%s in the building a day &middot; %s/%s days in" % (
        "%.1f h" % e["hours"] if e["hours"] is not None else "hours unknown",
        e["days_in"] if e["days_in"] is not None else "-",
        e["of"] if e["of"] is not None else "-")
    desk_sub = ("at the desk %d%% &middot; focus %d%% &middot; on time %d%%"
                % tuple(round(v or 0) for _, v in d)) if d \
        else "no camera sees their own desk"
    act_sub = ("computer %d%% &middot; phone+talking %d%% of desk time"
               % (round(a["computer"]), round(a["talk_phone"]))) if a \
        else "not read at their desk"
    bars = []
    top = float(max([x["productivity"] for x in mates] or [1]))
    for i, x in enumerate(mates, 1):
        me = x["eid"] == e["eid"]
        bars.append(
            '<div class="pf-bar%s"><span class="n">%d</span><span class="w">'
            '%s</span><span class="b"><i style="width:%.1f%%"></i></span>'
            '<span class="v">%d</span></div>'
            % (" me" if me else "", i, esc(x["name"]),
               100.0 * x["productivity"] / top if top else 0,
               x["productivity"]))
    days_rows = []
    for day in sorted(e.get("days") or {}, reverse=True):
        s = e["days"][day]
        f, o = s.get("first_in"), s.get("last_out")
        outs = s.get("outings") or []
        out_min = sum((b - a_).total_seconds() / 60.0 for a_, b in outs)
        try:
            label = datetime.strptime(day, "%Y-%m-%d").strftime("%a %d %b")
        except ValueError:
            label = day
        days_rows.append(
            '<tr><td class="l" style="white-space:nowrap">%s</td><td>%s</td>'
            '<td>%s</td><td>%s</td><td>%s</td></tr>'
            % (esc(label), f.strftime("%H:%M") if f is not None else "&ndash;",
               o.strftime("%H:%M") if o is not None else "&ndash;",
               ("%.1f h" % (s["inside_min"] / 60.0)) if s.get("closed", True)
               and s.get("inside_min") else "&ndash;",
               ("%d, %dm" % (len(outs), out_min)) if outs else "&ndash;"))
    return "".join([
        _styles(mode, _PF_CSS), '<div class="ec pr">',
        '<div class="ec-card pf-head">%s<div><h3>%s</h3><p>%s</p><p class="m">'
        '%s &middot; %s &middot; ID %s</p></div><div class="pf-big"><b>%s</b>'
        '<span>presence</span></div></div>'
        % (_photo(e), esc(e["name"]), esc(e["role"]), esc(e["dept"]),
           esc(e["bu"]), esc(str(e["id"])), e["productivity"]
           if e["productivity"] is not None else "-"),
        '<div class="pr-kpis">%s%s%s%s</div>' % (
            tile("Attendance (machines)", e["attendance"], att_sub),
            tile("Desk (cameras)", e["desk"], desk_sub),
            tile("Activity at the desk", e["activity"], act_sub),
            '<div class="ec-card ec-kpi"><div class="k">Among colleagues</div>'
            '<div class="v">%s</div><div class="s">in %s (%d) &middot; dept '
            'avg %s &middot; BU avg %s &middot; %s %s</div></div>'
            % ((_ord(rank) if rank else "-"), esc(e["dept"]), len(mates),
               "%d" % round(dept_avg) if dept_avg is not None else "-",
               "%d" % round(bu_avg) if bu_avg is not None else "-",
               esc(e.get("campus") or "140-H"),
               "%d" % round(all_avg) if all_avg is not None else "-")),
        '<div class="pr-two"><div class="ec-card"><h4>%s with colleagues in '
        '%s</h4><div class="pr-sub">presence, highest first &mdash; '
        'theirs marked</div><div class="pf-bars">%s</div></div>'
        % (esc(e["name"].split(" ")[0]), esc(e["dept"]), "".join(bars)),
        '<div class="ec-card"><h4>Every day by the attendance machines</h4>'
        '<div class="pr-sub">first IN, last OUT, time in the building, out '
        'and back</div><div class="pf-days"><table><thead><tr><th class="l">'
        'Day</th><th>In</th><th>Out</th><th>In the building</th><th>Out and '
        'back</th></tr></thead><tbody>%s</tbody></table></div></div></div>'
        % ("".join(days_rows) or '<tr><td class="l" colspan="5">No punch at '
           '%s in the export</td></tr>' % esc(e.get("campus") or "140-H")),
        '</div>'])


_PF_CSS = """<style>
.pr .pf-head{display:flex;align-items:center;gap:16px;padding:14px 18px;
margin-bottom:12px}
.pr .pf-head img,.pr .pf-head .nop{width:72px;height:72px;border-radius:50%;
object-fit:cover}
.pr .pf-head h3{margin:0;font-size:20px}
.pr .pf-head p{margin:2px 0 0;color:var(--t2);font-size:13px}
.pr .pf-head p.m{color:var(--t3);font-size:12px}
.pr .pf-big{margin-left:auto;text-align:center}
.pr .pf-big b{display:block;font-size:38px;color:var(--accent);line-height:1}
.pr .pf-big span{font-size:11px;color:var(--t3)}
.pr .pf-bars{max-height:380px;overflow:auto}
.pr .pf-bar{display:grid;grid-template-columns:26px minmax(110px,190px) 1fr 30px;
gap:8px;align-items:center;font-size:12px;padding:3px 0;color:var(--t2)}
.pr .pf-bar .n{color:var(--t3);text-align:right}
.pr .pf-bar .w{white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.pr .pf-bar .b{background:var(--s2);border-radius:4px;height:12px}
.pr .pf-bar .b i{display:block;height:100%;border-radius:4px;
background:var(--line2)}
.pr .pf-bar .v{text-align:right;font-weight:600}
.pr .pf-bar.me{color:var(--t1);font-weight:700}
.pr .pf-bar.me .b i{background:var(--accent)}
.pr .pf-days{max-height:380px;overflow:auto}
</style>"""


def table_html(mode, emps, dept=None):
    """Every employee (or one department's), highest productivity first."""
    by = defaultdict(list)
    for e in emps:
        if dept in (None, "", e["dept"]):
            by[e["dept"]].append(e)
    body = []
    for name, es in sorted(by.items()):
        body.append('<tr class="dh"><td colspan="9">%s<span>%d employee%s'
                    '</span></td></tr>' % (esc(name), len(es),
                                           "" if len(es) == 1 else "s"))
        for e in sorted(es, key=lambda e: -(e["productivity"] or 0)):
            a = e["act"]
            dp = ""
            if e["desk_parts"]:
                dp = '<span class="sub">at desk %s%% &middot; focus %s%% ' \
                     '&middot; on time %s%%</span>' % tuple(
                         "%d" % round(v) if v is not None else "-"
                         for _, v in e["desk_parts"])
            body.append(
                '<tr><td class="ph">%s</td><td class="l"><b>%s</b><span '
                'class="sub">%s &middot; %s</span></td><td class="sc"><b>%s'
                '</b><i style="width:%dpx"></i></td><td>%s</td><td>%s%s</td>'
                '<td>%s</td><td>%s</td><td>%s&ndash;%s</td><td class="l">%s'
                '</td></tr>'
                % (_photo(e), esc(e["name"]), esc(str(e["id"])),
                   esc(e["role"]), e["productivity"] if e["productivity"]
                   is not None else "-", int(0.7 * (e["productivity"] or 0)),
                   e["attendance"] if e["attendance"] is not None else "-",
                   e["desk"] if e["desk"] is not None
                   else '<span class="na">not seen</span>', dp,
                   ('%d<span class="sub">computer %d%% &middot; phone+talk %d%%'
                    '</span>' % (e["activity"], round(a["computer"]),
                                 round(a["talk_phone"]))) if a
                   else '<span class="na">&ndash;</span>',
                   ("%d/%d" % (e["days_in"], e["of"])) if e["days_in"]
                   is not None else "&ndash;",
                   _hhmm(e["usual_in"]), _hhmm(e["usual_out"]),
                   esc(e["measured"])))
    return "".join([
        _styles(mode), '<div class="ec pr"><div class="ec-card pr-wrap">'
        '<table><thead><tr><th></th><th class="l">Employee</th><th class="l">'
        'Presence</th><th>Attendance</th><th>Desk</th><th>Activity</th>'
        '<th>Days in</th><th>Usual in&ndash;out</th><th class="l">Measured by'
        '</th></tr></thead><tbody>%s</tbody></table></div>' % "".join(body),
        '<div class="pr-note"><b>Presence</b> = attendance 40%, desk '
        '40%, desk activity 20%; a part not measured gives its weight to '
        'the others &mdash; a desk no camera sees leaves the attendance score '
        'alone. <b>Attendance</b> (the machines): hours in the building of a '
        '10-hour day 50%, at their own usual hour 30%, days in 20%. '
        '<b>Desk</b> (the cameras): at the desk of the office day 50%, in '
        'stretches of an hour or more 30%, on time 20%. <b>Activity</b>: '
        'on the computer 70% and not on the phone or talking 30%, as '
        'shares of the desk time, over the days it was read; a desk whose '
        'camera never sees a screen has none. Time and what the camera saw '
        '&mdash; never the worth of the work.</div></div>'])
