"""Desks named by their sitter's face alone -- no attendance machines.

16 Dec (Shamroze: "attendance data nahi hai ... face khud pakdo"): the
machines' export ends 2 Dec (Odoo since), so desk_match and desk_assign,
which need the punch times, have named nothing new since 3 Dec. AdaFace
(desk_ada: every desk's sitter's faces against each person's directory
photo and gate faces) carries on by itself.

Measured 16 Dec on the 118 desks named WITHOUT AdaFace (by hand, the
review PDFs, the machines' pairs): at bar 0.45 and a lead of 0.10 over the
next person, from 5+ pictures, 29 named and 29 right; at 0.40 / 0.10, 39 of
39; at 0.35 / 0.05, 50 of 53. So:

  name    score BAR+ and a lead of GAP+ over EVERYBODY, PICS+ pictures, the
          person not holding a named desk already (a desk whose best is
          somebody with a desk is a second view of theirs, or a neighbour:
          desk_match's rule), the person's own best desk among these too
          (both pick each other), and no other desk wanting them
  doubt   DOUBT_BAR+ with a lead of DOUBT_GAP+, not named -- for ONE
          numbered review PDF (Shamroze replies the wrong numbers only)

Named desks go to people/desk_names.csv (desks_data.save_desk_name) and
people/named_by_face.csv (score, lead, pictures), so the card says "named
by face" and a wrong one can be taken back. Prints desk codes and counts,
never a name; everything it reads and writes stays under people/.

    python desk_face_name.py             what it would name (nothing written)
    python desk_face_name.py --apply     name the confident ones
    python desk_face_name.py --review    also people/face_review.json (doubts)
    python desk_face_name.py --answer 3,5   the review PDF's reply: the
                                         numbers that are WRONG; the rest named
The PDF itself: people/session_handoff/review_pdf_face.py (local) -- only
rows with a picture of the person's own face at that desk.
"""
import csv
import datetime as dt
import json
import os
import sys

BAR = 0.45
GAP = 0.10
PICS = 5
DOUBT_BAR = 0.35
DOUBT_GAP = 0.05
BY_FACE = os.path.join("people", "named_by_face.csv")  # = progress_data's
REVIEW = os.path.join("people", "face_review.json")
REJECTED = os.path.join("people", "desk_names_rejected.csv")


def refused():
    """{(desk code, employee id)} a person said no to (review PDFs)."""
    out = set()
    try:
        with open(REJECTED, newline="", encoding="utf-8") as fh:
            for r in csv.DictReader(fh):
                out.add((r.get("code", ""), str(r.get("employee_id", ""))))
    except OSError:
        pass
    return out


def decide(desks, taken, no=()):
    """desks: {code: (pictures, [(employee, score), ...] best first, over
    everybody)}; taken: employees who hold a named desk; no: refused
    (code, employee) pairs. Returns [{code, eid, score, gap, pics,
    status: "name" | "doubt"}] -- pure, for the tests."""
    best = {}
    for c, (n, top) in desks.items():
        if not top:
            continue
        e, s = top[0]
        gap = s - (top[1][1] if len(top) > 1 else 0.0)
        if e in taken or (c, e) in no:
            continue                      # a second view, or refused
        best[c] = (e, s, gap, n)
    # the person's own best desk among these (both pick each other), and
    # how many desks want them
    want = {}
    for c, (e, s, gap, n) in best.items():
        want.setdefault(e, []).append((s, c))
    out = []
    for c, (e, s, gap, n) in sorted(best.items()):
        mine = sorted(want[e], reverse=True)
        mutual = mine[0][1] == c
        alone = len([x for x in mine if x[0] >= DOUBT_BAR]) == 1
        if s >= BAR and gap >= GAP and n >= PICS and mutual and alone:
            status = "name"
        elif s >= DOUBT_BAR and gap >= DOUBT_GAP:
            status = "doubt"
        else:
            continue
        out.append({"code": c, "eid": e, "score": round(float(s), 3),
                    "gap": round(float(gap), 3), "pics": int(n),
                    "status": status})
    return out


def propose():
    """decide() over the unnamed desks AdaFace has faces for."""
    import desk_ada
    import desks_data
    refs = desk_ada.references()
    names = desks_data.load_desk_names()
    taken = {desk_ada.k(e) for e, _ in names.values()}
    desks = {}
    for c, (v, n) in desk_ada.desk_vectors().items():
        if c in names or "." not in c:
            continue
        desks[c] = (n, desk_ada.ranked(v, refs))
    return decide(desks, taken, {(c, desk_ada.k(e)) for c, e in refused()})


def _append(path, row, header):
    new = not os.path.exists(path)
    with open(path, "a", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        if new:
            w.writerow(header)
        w.writerow(row)


def apply(got):
    """Name the "name" ones; returns their desk codes."""
    import attendance
    import desks_data
    roster = {attendance.code(r["employee_id"]): r
              for r in desks_data.load_roster()}
    names = desks_data.load_desk_names()
    taken = {attendance.code(e) for e, _ in names.values()}
    at = dt.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    done = []
    for o in got:
        r = roster.get(attendance.code(o["eid"]))
        if o["status"] != "name" or r is None or o["code"] in names \
                or attendance.code(o["eid"]) in taken:
            continue
        desks_data.save_desk_name(o["code"], r["employee_id"],
                                  r.get("name", ""))
        _append(BY_FACE, [o["code"], r["employee_id"], "%.3f" % o["score"],
                          "%.3f" % o["gap"], o["pics"], at],
                ["code", "employee_id", "score", "gap", "pictures", "at"])
        taken.add(attendance.code(o["eid"]))
        done.append(o["code"])
    return done


def review(got, path=REVIEW):
    """The doubtful ones for the review PDF, as JSON (codes, IDs, scores
    -- under people/, never in git)."""
    import attendance
    import desks_data
    roster = {attendance.code(r["employee_id"]): r
              for r in desks_data.load_roster()}
    rows = []
    # one row a person: their likeliest desk (a "yes" names one desk), and
    # nobody about to be named anyway
    sure = {o["eid"] for o in got if o["status"] == "name"}
    first = {}
    for o in sorted(got, key=lambda o: -o["score"]):
        first.setdefault(o["eid"], o["code"])
    for o in got:
        r = roster.get(attendance.code(o["eid"]))
        if o["status"] != "doubt" or r is None or o["eid"] in sure \
                or first.get(o["eid"]) != o["code"]:
            continue
        rows.append({"code": o["code"], "employee_id": r["employee_id"],
                     "name": r.get("name", ""),
                     "designation": r.get("designation", ""),
                     "department": r.get("department", ""),
                     "score": o["score"], "gap": o["gap"],
                     "pics": o["pics"]})
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(rows, fh, indent=1)
    return len(rows)


NUMBERED = os.path.join("people", "face_review_numbered.json")


def answer(wrong, path=NUMBERED):
    """Shamroze's reply to the review PDF -- the numbers that are WRONG
    (1-based, the PDF's rows, people/face_review_numbered.json): the rest
    are named (checked by eye), the wrong ones refused for good
    (desk_names_rejected.csv, which desk_match and propose() honour).
    Returns (named codes, refused codes)."""
    import attendance
    import desks_data
    with open(path, encoding="utf-8") as fh:
        rows = json.load(fh)
    wrong = {int(n) for n in wrong}
    names = desks_data.load_desk_names()
    taken = {attendance.code(e) for e, _ in names.values()}
    at = dt.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    named, no = [], []
    for n, r in enumerate(rows, 1):
        if n in wrong:
            _append(REJECTED, [r["code"], r["employee_id"], "face review",
                               at], ["code", "employee_id", "why", "at"])
            no.append(r["code"])
        elif r["code"] not in names \
                and attendance.code(r["employee_id"]) not in taken:
            desks_data.save_desk_name(r["code"], r["employee_id"],
                                      r.get("name", ""))
            taken.add(attendance.code(r["employee_id"]))
            named.append(r["code"])
    return named, no


def main(argv):
    if "--answer" in argv:
        i = argv.index("--answer")
        wrong = [x for x in (argv[i + 1] if len(argv) > i + 1 else "")
                 .replace(" ", "").split(",") if x]
        named, no = answer(wrong)
        print("named %d, refused %d" % (len(named), len(no)))
        return
    got = propose()
    sure = [o for o in got if o["status"] == "name"]
    print("unnamed desks AdaFace can judge: confident %d, doubtful %d"
          % (len(sure), len(got) - len(sure)))
    for camp, pre in (("140-H", ""), ("141-C/D", "cd_")):
        mine = [o["code"] for o in sure
                if o["code"].startswith("cd_") == (pre == "cd_")]
        print("  %s confident: %d %s" % (camp, len(mine), mine))
    if "--apply" in argv:
        done = apply(got)
        print("named: %d %s" % (len(done), done))
    if "--review" in argv:
        print("for review: %d -> %s" % (review(got), REVIEW))


if __name__ == "__main__":
    main(sys.argv[1:])
