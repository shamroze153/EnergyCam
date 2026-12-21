"""Whose desk it was that day -- by that day's own faces.

21 Dec (Shamroze: "progress wala kaam ... 100%"): a desk has one name, but
people do not keep to one desk. At 141's Room 32 one man sat at four desks
in a week; a woman of the HR Room was named at a Basement desk. Her card
said "the desk shows them 22% of their time" while a camera had her in front
of it all day, at another desk.

So each desk's each day is named by itself: the faces its camera kept that
day (the loop's own, seat_faces' .a16, and the hourly pictures' once the
night has read them) averaged and put against everybody (desk_ada), named
only where it is sure -- BAR, LEAD over the next person, PICS pictures, and
SHARE of the day's clear faces theirs.

Measured on ten working days: 267 desk-days named, 66 people. On the desks
whose owner is known the owner came out in 84%; the other 16 were looked at
by eye -- the one named really was in the chair in all that could be judged
(the owner was elsewhere, or has moved). Of a named day's clear faces the
middle day has every one theirs.

people/seat_days.csv (local, git-ignored): day, code, employee_id, score,
lead, pics, share. progress_data reads it (seat_days, on_day): the person's
day is what they did at the desks they were seen at, not at an empty one.

    python seat_days.py                 the last DAYS days
    python seat_days.py 2026-12-21      that day (the loop, by day)
"""
import csv
import os
import sys
from datetime import datetime, timedelta

import numpy as np

OUT = os.path.join("people", "seat_days.csv")
COLS = ["day", "code", "employee_id", "score", "lead", "pics", "share"]
BAR, LEAD, PICS = 0.45, 0.15, 4
CLEAR = 0.30                # a single face this like somebody says who it is
CLEAR_LEAST = 3
SHARE = 0.60
DAYS = 14                   # the loop's face numbers are kept that long
KEEP = 60                   # days in the file


def unit(v):
    v = np.asarray(v, np.float32)
    return v / (np.linalg.norm(v, axis=-1, keepdims=True) + 1e-9)


def name(faces, ids, mat, mean=None):
    """Who sat there, of one desk's one day: {"employee_id", "score", "lead",
    "pics", "share"} or None. faces: that day's face numbers; ids / mat:
    everybody's references. Pure."""
    faces = np.asarray(faces, np.float32)
    if len(faces) < PICS or len(ids) < 2:
        return None
    m = unit(faces.mean(axis=0) if mean is None else mean)
    s = mat @ m
    o = np.argsort(-s)[:2]
    top, lead = float(s[o[0]]), float(s[o[0]] - s[o[1]])
    if top < BAR or lead < LEAD:
        return None
    one = unit(faces) @ mat.T
    clear = one.max(axis=1) >= CLEAR
    if int(clear.sum()) < CLEAR_LEAST:
        return None
    share = float((one[clear].argmax(axis=1) == o[0]).mean())
    if share < SHARE:
        return None
    return {"employee_id": ids[o[0]], "score": round(top, 3),
            "lead": round(lead, 3), "pics": len(faces),
            "share": round(share, 2)}


def faces_of(days):
    """{(desk code, day): [face numbers]} kept of those days."""
    import desk_ada
    import desk_seats
    import desks_data
    import seat_faces
    desks = desk_seats.registered(desks_data.CODES)
    want, per = set(days), {}
    old = {}
    for p, v in desk_ada._load("seats.npz").items():
        d = os.path.basename(os.path.dirname(p))
        if d in want:
            old.setdefault(d, []).append((os.path.basename(p)[:-4], v))
    for d in days:
        live = seat_faces.samples([d], ext=".a16", dim=512)
        where = seat_faces.seat_desks(
            [{"seat": s} for s in set(live) | {s for s, _ in old.get(d, [])}],
            desks)
        for s, vs in live.items():
            if where.get(s):
                per.setdefault((where[s]["code"], d), []).extend(list(vs))
        for s, v in old.get(d, []):
            if where.get(s):
                per.setdefault((where[s]["code"], d), []).append(v)
    for p, v in desk_ada._load("desk_pics.npz").items():
        d = os.path.basename(os.path.dirname(p))
        if d in want:
            per.setdefault((os.path.basename(p).rsplit("_", 1)[0], d),
                           []).append(v)
    return per


def load(path=OUT):
    if not os.path.exists(path):
        return []
    with open(path, newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def save(rows, days, path=OUT, today=None):
    """The rows of `days` replaced by `rows`; older days stand, KEEP long."""
    today = today or datetime.now()
    since = (today - timedelta(days=KEEP)).strftime("%Y-%m-%d")
    kept = [r for r in load(path)
            if r["day"] not in set(days) and r["day"] >= since]
    kept += [{k: r[k] for k in COLS} for r in rows]
    kept.sort(key=lambda r: (r["day"], r["code"]))
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, COLS)
        w.writeheader()
        w.writerows(kept)
    os.replace(tmp, path)


def run(days):
    import desk_ada
    import seat_faces
    refs = desk_ada.references(sightings=True)
    ids = list(refs)
    mat = np.array([refs[i] for i in ids], np.float32)
    rows = []
    for (code, day), faces in sorted(faces_of(days).items()):
        faces = np.array(faces, np.float32)
        mean, _ = seat_faces.ada_seat_face(faces)
        if mean is None:
            continue
        got = name(faces, ids, mat, mean)
        if got:
            rows.append(dict(got, day=day, code=code))
    save(rows, days)
    print("desks named for their day: %d, %d people, %d day(s)" % (
        len(rows), len({r["employee_id"] for r in rows}), len(days)))
    return rows


if __name__ == "__main__":
    os.chdir(os.path.dirname(os.path.abspath(__file__)))
    asked = [a for a in sys.argv[1:] if len(a) == 10 and a[:2] == "20"]
    run(asked or [(datetime.now() - timedelta(days=k)).strftime("%Y-%m-%d")
                  for k in range(DAYS)])
