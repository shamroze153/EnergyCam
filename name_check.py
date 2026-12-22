"""Is the person named at each desk really the one who sits there?

22 Dec 2026 (Shamroze: "mujhe dar hai ... galti na kar do, kisi ki pic kisi
ke saath na milao"). A desk gets its name in four ways -- by hand, by the
punch times, by punch times and faces together, by the sitter's face -- and
until now a name once given stood unless its desk's faces denied it very
loudly (desk_face_name.contradicted). Here every name is put to the same
question every night: of everybody, whose face is it in that chair?

Judged only by the directory photo and by who they are at the gates
(gate_groups, desk_ada.references(False)): never by faces a desk's own name put
there, so a wrong name cannot vouch for itself. The desk's faces are those of
the last DAYS days, all of them.

  proven   the named person is first of everybody, clearly
  backed   among the RANK nearest of everybody
  against  the faces are plainly somebody else's: the name is HELD
  silent   faces, but like nobody (seen from above, too small)
  none     hardly a face to judge by

How far that can be trusted, tried on 22 Dec with 6,759 wrong names given on
purpose to the same desks: none came out proven, 0.5% backed, 48% against
(66% of those at desks with faces). With the older days for desks of few faces
(`evidence`; 2,026 more wrong names): none proven, 0.4% backed. With the
gates' groups behind the references: none proven, 0.6% backed, 57% against, and
75 of the 170 names given are proven where 67 were.

And how often a RIGHT name would be held: desks proven by all their faces,
judged on a few of them. "Not like the person named" alone held 4% of them on 5
faces and 2% on 10 -- so the faces must also be somebody's in particular: 0.2%
and 0.4%, and hardly fewer of the wrong ones caught. And somebody we know by
the studio photo alone, whom no gate has shown us, is not held for being unlike
it (4% of the right names would have been).

A held name (people/names_held.csv) is as if not given: desks_data.
load_desk_names leaves it out, so its desk's hours are nobody's, no gallery
learns from it, and the night may find the person at another desk. It is
never lost: asked in the review PDF, a "right" puts it back for good
(desk_face_name.CHECKED) and naming the desk again by hand does too.

Local only: people/ is git-ignored.

    python name_check.py             judge every name, hold and release
    python name_check.py --look      only say
"""
import csv
import os
import sys
from collections import Counter
from datetime import datetime, timedelta

import numpy as np

OUT = os.path.join("people", "name_check.csv")
HELD = os.path.join("people", "names_held.csv")        # = desks_data.HELD
COLS = ["code", "employee_id", "status", "faces", "clear", "mine", "other",
        "own", "best", "rank", "at"]
DAYS = 14
# A desk with few faces in those days is judged on its older ones too (22 Dec:
# the numbers of the hourly pictures are kept since 24 Nov) -- where the name
# already stood on that day, or an earlier sitter would speak against it.
FEW = 20
OLDER = 45
FACES = 5                    # fewer say nothing
CLEAR = 0.30                 # a single face this like somebody says who
OWN, LEAD = 0.35, 0.10       # the desk's mean: proven
VOTES, SHARE = 5, 0.60       # or this many clear faces, this share of them
RANK = 5                     # among the nearest of everybody: backed
OTHER, BY = 0.30, 0.10       # somebody else this near and this far ahead
THEIRS = 0.10                # ... hardly a clear face the named person's
SOME = 3                     # ... and so many clear ones that other's, or
ENOUGH, CLEARLY = 10, 0.05   # of so many faces, the mean so much that one's
#                              and not the next one's


def judge(own, rank, best, mine, other, clear, faces, lead=1.0, met=True):
    """One name's status. own / best: the mean face's likeness to the person
    named and to the nearest other; rank: the person's place among everybody;
    mine / other: clear faces that are theirs / the likeliest other's, of
    `clear`; faces: all of them; lead: of the nearest of everybody over the
    next one; met: the person is known by more than the directory photo.
    Pure."""
    if faces < FACES:
        return "none"
    if (rank == 1 and own >= OWN and own - best >= LEAD) or \
            (mine >= VOTES and mine >= SHARE * clear):
        return "proven"
    anothers = other >= VOTES and other >= SHARE * clear
    unlike = met and rank > RANK and best >= OTHER and best - own >= BY \
        and (other >= SOME or (faces >= ENOUGH and lead >= CLEARLY))
    if (anothers or unlike) and mine <= THEIRS * clear:
        return "against"
    return "backed" if rank <= RANK else "silent"


def judge_all(names, faces, ids, mat, mean, unmet=()):
    """{code: row} for names {code: person}. faces: {code: [vector]}; ids /
    mat: everybody's references; mean(vectors) -> the desk's one face or
    None; unmet: who is known by the photo alone. A person with no reference
    is "none"."""
    at = {e: i for i, e in enumerate(ids)}
    out = {}
    for c, e in names.items():
        vs = faces.get(c)
        row = {"code": c, "employee_id": e, "status": "none",
               "faces": len(vs) if vs is not None else 0, "clear": 0,
               "mine": 0, "other": 0, "own": "", "best": "", "rank": ""}
        out[c] = row
        if e not in at or not row["faces"] or len(ids) < 2:
            continue
        f = np.asarray(vs, np.float32)
        m = mean(f)
        if m is None:
            continue
        s = mat @ np.asarray(m, np.float32)
        i = at[e]
        one = (f / (np.linalg.norm(f, axis=1, keepdims=True) + 1e-9)) @ mat.T
        clear = one.max(axis=1) >= CLEAR
        votes = Counter(one[clear].argmax(axis=1).tolist())
        own = float(s[i])
        best = float(np.delete(s, i).max())
        rank = int((s > own).sum()) + 1
        row.update(clear=int(clear.sum()), mine=votes.pop(i, 0),
                   other=max(votes.values(), default=0), own=round(own, 3),
                   best=round(best, 3), rank=rank)
        two = np.sort(s)[-2:]
        row["status"] = judge(own, rank, best, row["mine"], row["other"],
                              row["clear"], row["faces"],
                              float(two[1] - two[0]), e not in unmet)
    return out


def holds(rows, held, checked):
    """The pairs to hold after this look. rows: judge_all()'s; held: {(code,
    person)} held until now; checked: those a person said are right. A held
    name stays held until its faces speak for it. Pure."""
    out = set()
    for c, r in rows.items():
        p = (c, r["employee_id"])
        if p in checked:
            continue
        if r["status"] == "against" or (
                p in held and r["status"] in ("silent", "none")):
            out.add(p)
    return out


def evidence(per, given, today, days=DAYS, few=FEW):
    """{code: [vector]} to judge each desk by: its faces of the last `days`,
    and where they are fewer than `few` its older ones too, from the day after
    the name was given. per: {(code, day): [vector]}; given: {code: day the
    name was given}. Pure."""
    since = (datetime.strptime(today, "%Y-%m-%d")
             - timedelta(days=days - 1)).strftime("%Y-%m-%d")
    out, old = {}, {}
    for (c, d), vs in per.items():
        if d >= since:
            out.setdefault(c, []).extend(vs)
        elif d > given.get(c, "9999"):
            old.setdefault(c, []).extend(vs)
    for c, vs in old.items():
        if len(out.get(c, ())) < few:
            out[c] = list(out.get(c, ())) + list(vs)
    return out


def given_on(path=None):
    """{code: the day its present name was given}."""
    import desks_data
    out = {}
    try:
        with open(path or desks_data.DESK_NAMES, encoding="utf-8") as fh:
            for r in csv.DictReader(fh):
                was = out.get(r["code"])
                if was and was[0] == r["employee_id"]:
                    continue                  # the same name said again
                out[r["code"]] = (r["employee_id"], (r.get("at") or "")[:10])
    except OSError:
        pass
    return {c: d for c, (e, d) in out.items() if e and d}


def load(path=OUT):
    """{code: row} of the last look; {} where there is none."""
    try:
        with open(path, newline="", encoding="utf-8") as fh:
            return {r["code"]: r for r in csv.DictReader(fh)}
    except (OSError, KeyError):
        return {}


def _write(path, cols, rows):
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, cols, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)
    os.replace(tmp, path)


def held_rows(path=HELD):
    try:
        with open(path, newline="", encoding="utf-8") as fh:
            return list(csv.DictReader(fh))
    except OSError:
        return []


def release(code, employee_id, path=HELD):
    """A person said the name is right (or the desk lost it): held no more."""
    import attendance
    e = attendance.code(employee_id)
    rows = held_rows(path)
    left = [r for r in rows if (r["code"], attendance.code(
        r["employee_id"])) != (code, e)]
    if len(left) != len(rows):
        _write(path, ["code", "employee_id", "why", "at"], left)


def run(look_only=False, days=DAYS):
    import desk_ada
    import desk_face_name
    import desks_data
    import seat_days
    import seat_faces
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    raw = {c: e for c, (e, _) in desks_data.load_desk_names(
        held=True).items() if e}
    names = {c: desk_ada.k(e) for c, e in raw.items()}
    per = seat_days.faces_of(
        [(datetime.now() - timedelta(days=i)).strftime("%Y-%m-%d")
         for i in range(max(days, OLDER))])
    faces = evidence({k: v for k, v in per.items() if k[0] in names},
                     given_on(), now[:10], days)
    refs = desk_ada.references(False)
    ids = list(refs)
    rows = judge_all(names, faces, ids,
                     np.array([refs[i] for i in ids], np.float32),
                     lambda f: seat_faces.ada_seat_face(f)[0],
                     desk_ada.photo_only(refs))
    was = {(r["code"], desk_ada.k(r["employee_id"])): r for r in held_rows()}
    hold = holds(rows, set(was), desk_face_name._pairs(
        desk_face_name.CHECKED))
    n = Counter(r["status"] for r in rows.values())
    print("named desks %d: proven %d, backed %d, against %d, silent %d, "
          "hardly a face %d" % (len(rows), n["proven"], n["backed"],
                                n["against"], n["silent"], n["none"]))
    print("held: %d %s; released: %d %s" % (
        len(hold), sorted(c for c, _ in hold), len(set(was) - hold),
        sorted(c for c, _ in set(was) - hold)))
    if not look_only:
        _write(OUT, COLS, [dict(rows[c], employee_id=raw[c], at=now)
                           for c in sorted(rows)])
        _write(HELD, ["code", "employee_id", "why", "at"], [
            was.get((c, e)) or {
                "code": c, "employee_id": raw[c], "at": now,
                "why": "%d of %d clear faces somebody else's, %d theirs" % (
                    rows[c]["other"], rows[c]["clear"], rows[c]["mine"])}
            for c, e in sorted(hold)])
    return rows, hold


if __name__ == "__main__":
    os.chdir(os.path.dirname(os.path.abspath(__file__)))
    run("--look" in sys.argv[1:])
