"""Whose desk is it, all at once: a one-to-one assignment at 140-H.

1 Dec: built in the scratchpad (assign_eval.py / assign_apply.py) and run
by hand; in the repository so the night does it without anybody
(night_jobs.py, after desk_match's nightly check).

Every desk-staff member to at most one desk and every desk to at most one
person, on two kinds of evidence: the punch timing (desk_match: a desk's
first occupancy each morning against each person's IN punch, as z over the
days) and the face (desk_ada: AdaFace on the desk's sitter against the
person's directory photo and gate faces). Hungarian over
    score = clip(z, -2, 8) / 4 + LAM * clip((face - 0.20) / 0.10, -1, 2)
Measured 5-fold on the desks known by face or by hand (1 Dec): score 1.5+
95% right, 1.0+ 86%, under 1.0 27% -- so only GOOD_ASSIGN (1.0) and up is
named, never one the machines' own check calls "doubt", and the card says
"a strong / good match". The nightly check (desk_match.nightly) can take a
name back. Prints counts and desk codes only -- never a name.

    python desk_assign.py            what it would name (nothing written)
    python desk_assign.py --apply    name them
"""
import csv
import datetime as dt
import os
import sys

import numpy as np

import attendance

CAMPUS = "140-H"
LAM = 1.0                # the face's weight beside the timing
FLOOR = 0.25             # a pair under this is never considered


def hungarian(C):
    """Min-cost assignment of every row to a distinct column, rows <= cols
    (e-maxx's O(n^2 m), the inner loop in numpy -- scipy is not installed
    here): {row: col}."""
    n, m = C.shape
    u = np.zeros(n + 1)
    v = np.zeros(m + 1)
    p = np.zeros(m + 1, int)
    way = np.zeros(m + 1, int)
    for i in range(1, n + 1):
        p[0] = i
        j0 = 0
        minv = np.full(m + 1, np.inf)
        used = np.zeros(m + 1, bool)
        while True:
            used[j0] = True
            i0 = p[j0]
            cur = C[i0 - 1] - u[i0] - v[1:]
            free = ~used[1:]
            upd = free & (cur < minv[1:])
            mv1 = minv[1:]
            mv1[upd] = cur[upd]
            w1 = way[1:]
            w1[upd] = j0
            mv = np.where(free, minv[1:], np.inf)
            j1 = int(np.argmin(mv)) + 1
            delta = mv[j1 - 1]
            u[p[used]] += delta
            v[used] -= delta
            minv[~used] -= delta
            j0 = j1
            if p[j0] == 0:
                break
        while True:
            j1 = way[j0]
            p[j0] = p[j1]
            j0 = j1
            if j0 == 0:
                break
    return {int(p[j]) - 1: j - 1 for j in range(1, m + 1) if p[j]}


def assign(S, floor=FLOOR):
    """Rows (desks) to columns (people) maximising the summed score, each
    row free to take nobody, no pair under `floor`: {row: col}."""
    S = np.asarray(S, float)
    n, m = S.shape
    if not n or not m:
        return {}
    big = 1e5
    C = np.where(S >= floor, -S, big)
    # a "nobody" column per desk at cost 0, so a desk is never forced
    full = np.hstack([C, np.where(np.eye(n) > 0, 0.0, big)])
    got = hungarian(full)
    return {i: j for i, j in got.items() if j < m and C[i, j] < big}


def pair_score(z, face, lam=LAM):
    """The one number a pair is judged by (see the module's top)."""
    zz = max(-2.0, min(8.0, z or 0.0)) / 4.0
    fz = 0.0 if face is None else max(-1.0, min(2.0, (face - 0.20) / 0.10))
    return zz + lam * fz


def worth_naming(o, taken_desks, taken_people):
    """Whether a proposed pair is named: score GOOD_ASSIGN+, the punch
    timing for it (z over 0), the machines' check not doubtful, a camera
    desk code, neither side already named.

    17 Dec: the machines' export ended 2 Dec and the seat notes of its days
    are let go after two weeks, so every z is now 0 and the score was the
    face alone, passing GOOD_ASSIGN at a face of 0.30 -- on 84 held-out
    named desks that named 24 of 38 right (scratchpad assign_measure17.py).
    The face alone is desk_face_name's, at its own measured bar."""
    import progress_data as pdx
    return (o["score"] >= pdx.GOOD_ASSIGN and (o.get("z") or 0.0) > 0.0
            and o["check"] not in ("doubt", "no punches")
            and "." in o["code"] and o["code"] not in taken_desks
            and o["eid"] not in taken_people)


def propose(campus=CAMPUS, now=None):
    """[{"code", "eid", "score", "lead", "z", "face", "check"}], best first,
    for the desks and desk staff not named yet."""
    import desk_ada
    import desk_match as dm
    import desks_data
    import productivity_view as pv
    import progress_data
    k = attendance.code
    now = now or dt.datetime.now()
    recs = desks_data.CAMPUS_140
    board = progress_data.latest_board(now.strftime("%Y-%m-%d"),
                                       (10.0, 20.0), newer=[]) or []
    roster = {k(r["employee_id"]): r for r in desks_data.load_roster()}
    rows = [r for r in attendance.summary(campus) if r["eid"] in roster]
    emps = pv.employees(rows, roster, board, (10.0, 20.0), now, {},
                        campus=campus)
    staff = sorted({k(e["eid"]) for e in emps if e.get("staff") != "workforce"})
    has_desk = {k(e["eid"]) for e in emps if e.get("desk") is not None}
    pu = dm.punches(campus)
    days = dm.days_with_punches(pu)
    desks = [d for d in dm.desks_to_score() if d["recorder"] in recs]
    codes = [d["code"] for d in desks]
    by_day = {day: dm.lines(desks, day) for day in days}
    Z = dm.scores(pu, by_day, *dm.WINDOWS.get(campus))
    # its bars were measured with these references (1 Dec), so it keeps them
    refs = {k(e): v for e, v in desk_ada.references(walks=False).items()}
    dv = desk_ada.desk_vectors()
    named = {d["code"]: k(e) for d, e, _ in dm.named_desks()
             if d["recorder"] in recs}
    free_desks = [c for c in codes if c not in named]
    free_people = [e for e in staff if e not in set(named.values())
                   and e not in has_desk]
    if not free_desks or not free_people:
        return []

    def face(c, e):
        if c not in dv or e not in refs:
            return None
        v = np.asarray(dv[c][0], np.float32)
        r = np.asarray(refs[e], np.float32)
        return float((v / (np.linalg.norm(v) + 1e-9))
                     @ (r / (np.linalg.norm(r) + 1e-9)))
    zs = {(c, e): Z.get(e, {}).get(c, (0, 0, 0))[0]
          for c in free_desks for e in free_people}
    fs = {(c, e): face(c, e) for c in free_desks for e in free_people}
    S = np.array([[pair_score(zs[(c, e)], fs[(c, e)]) for e in free_people]
                  for c in free_desks])
    out = []
    for i, j in assign(S).items():
        c, e = free_desks[i], free_people[j]
        row = np.sort(S[i])[::-1]
        ck = dm.check({day: by_day[day][c] for day in days}, e, campus=campus)
        out.append({"code": c, "eid": e, "score": round(float(S[i, j]), 2),
                    "lead": round(float(S[i, j] - (row[1] if len(row) > 1
                                                   else 0.0)), 2),
                    "z": round(zs[(c, e)] or 0.0, 2),
                    "face": None if fs[(c, e)] is None
                    else round(fs[(c, e)], 3),
                    "check": ck.get("verdict")})
    return sorted(out, key=lambda o: -o["score"])


def _append(path, row, header):
    new = not os.path.exists(path)
    with open(path, "a", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        if new:
            w.writerow(header)
        w.writerow(row)


def apply(proposed):
    """Name the pairs worth_naming; returns [(code, strength, score)]."""
    import desk_match as dm
    import desks_data
    import progress_data as pdx
    roster = {attendance.code(r["employee_id"]): r
              for r in desks_data.load_roster()}
    names = desks_data.load_desk_names()
    taken = {attendance.code(e) for e, _ in names.values()}
    # 17 Dec: a pair the nightly check took back, or a review's "no", is
    # never named again (dvr2.4-1 was taken back twice and named again the
    # same nights, minutes later)
    no = dm.refused()
    at = dt.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    done = []
    for o in proposed:
        r = roster.get(o["eid"])
        if r is None or not worth_naming(o, names, taken) \
                or (o["code"], o["eid"]) in no:
            continue
        strength = "strong" if o["score"] >= pdx.STRONG_ASSIGN else "good"
        desks_data.save_desk_name(o["code"], r["employee_id"],
                                  r.get("name", ""))
        _append(pdx.BY_ATTENDANCE, [o["code"], r["employee_id"],
                                    "%.1f" % o["z"], "", "", at],
                ["code", "employee_id", "z", "hits", "punches", "at"])
        _append(pdx.BY_ASSIGNMENT, [o["code"], r["employee_id"],
                                    "%.2f" % o["score"], strength,
                                    o["check"], at],
                ["code", "employee_id", "score", "strength", "check", "at"])
        taken.add(o["eid"])
        done.append((o["code"], strength, o["score"]))
    return done


def main(argv):
    got = propose()
    print("proposed %d; score 1.0+ and not doubtful: %d" % (
        len(got), sum(1 for o in got if worth_naming(o, {}, set()))))
    if "--apply" in argv:
        done = apply(got)
        for code, strength, score in done:
            print("named %s (%s, %.2f)" % (code, strength, score))
        print("named: %d" % len(done))


if __name__ == "__main__":
    os.chdir(os.path.dirname(os.path.abspath(__file__)))
    main(sys.argv)
