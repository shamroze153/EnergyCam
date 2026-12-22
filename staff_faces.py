"""The staff roster and their faces, for campus face recognition.

Shamroze, 24 Nov 2026: HR approved face recognition for everybody at the
campus and the staff have been told; take everybody in the members
directory (life.disrupt.com) except the Gadits -- name, employee ID,
designation, photo -- and find where each of them sits on 140-H's cameras.

What lives where (all under people/, git-ignored, this laptop only):
  people/roster.csv       employee_id, name, designation, department,
                          project -- read from the directory by the
                          signed-in browser (no emails kept)
  people/photos/<id>.jpg  the directory's own photo of each, kept here for
                          the double check by eye (a camera crop beside it)
  people/faces.npz        ids, vecs: SFace numbers of each photo's face

    python staff_faces.py roster      people/roster_raw.json -> roster.csv
    python staff_faces.py photos      fetch the photos not yet here
    python staff_faces.py enroll      face numbers of every photo
    python staff_faces.py odoo        22 Dec: the roster brought up to date by
                                      Odoo's own directory, as last read into
                                      people/odoo/roster.csv

No name, ID or picture is ever written into the repository.
"""
import csv
import json
import os
import sys
import time
import urllib.request

import numpy as np

import faces

FOLDER = "people"
ROSTER = os.path.join(FOLDER, "roster.csv")
RAW = os.path.join(FOLDER, "roster_raw.json")
PHOTOS = os.path.join(FOLDER, "photos")
FACES = os.path.join(FOLDER, "faces.npz")
PHOTO_URL = "https://life.disrupt.com/assets/profile_pic/GT-%s.jpg"
FIELDS = ["employee_id", "name", "designation", "department", "project"]
LEFT_OUT = ("gadit",)        # Shamroze: not the Gadits (by last name)


def left_out(name):
    return str(name).strip().lower().endswith(LEFT_OUT)


def make_roster(raw=RAW, out=ROSTER):
    """The directory as read ([[id, name, designation, department,
    project], ...]) to roster.csv, the Gadits left out. Returns rows."""
    with open(raw, encoding="utf-8") as fh:
        rows = json.load(fh)
    seen, kept = set(), []
    for r in rows:
        r = (list(r) + [""] * 5)[:5]
        eid, name = str(r[0]).strip(), str(r[1]).strip()
        if not eid or eid in seen or left_out(name):
            continue
        seen.add(eid)
        kept.append(dict(zip(FIELDS, [eid, name] + [str(x).strip()
                                                     for x in r[2:5]])))
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=FIELDS)
        w.writeheader()
        w.writerows(kept)
    return kept


def load_roster(path=ROSTER):
    if not os.path.exists(path):
        return []
    with open(path, encoding="utf-8") as fh:
        return [r for r in csv.DictReader(fh) if not left_out(r["name"])]


ODOO = os.path.join(FOLDER, "odoo", "roster.csv")
LEFT = os.path.join(FOLDER, "left.csv")
UNSEEN_DAYS = 14        # who is not in Odoo any more has left once no camera
#                         has named them for so long


def from_odoo(ours, theirs, seen, code=str):
    """The roster as Odoo's directory has it now: (rows, added, left). Ours
    keep their own words (department and the like); who is only in Odoo comes
    in, its "Technology / Engineering" as "Technology"; who is not in Odoo
    leaves, unless a camera named them lately (`seen`, codes). Nobody leaves
    by a directory that was hardly read. Pure."""
    there = {code(r["employee_id"]) for r in theirs}
    if len(there & {code(r["employee_id"]) for r in ours}) < 0.8 * len(ours):
        raise ValueError("Odoo's list has too few of ours: read it again")
    left = [r for r in ours if code(r["employee_id"]) not in there
            and code(r["employee_id"]) not in seen]
    gone = {code(r["employee_id"]) for r in left}
    have = {code(r["employee_id"]) for r in ours}
    added = []
    for r in theirs:
        e = str(r["employee_id"]).strip()
        if code(e) in have or not any(c.isdigit() for c in e) \
                or e.startswith("row") or left_out(r["name"]):
            continue
        have.add(code(e))
        added.append(dict(zip(FIELDS, [
            e, r["name"], r.get("designation", ""),
            (r.get("department") or "").split(" / ")[0].strip("\u2014 "),
            (r.get("unit") or "").strip("\u2014 ")])))
    return ([r for r in ours if code(r["employee_id"]) not in gone] + added,
            added, left)


def update_from_odoo(path=ODOO):
    """people/roster.csv by Odoo's directory (from_odoo); who left is written
    to people/left.csv and their desk is nobody's again. Prints counts."""
    from datetime import datetime, timedelta

    import attendance
    import desks_data
    import productivity_view
    with open(path, encoding="utf-8") as fh:
        theirs = list(csv.DictReader(fh))
    now = datetime.now()
    seen = {attendance.code(e) for e in productivity_view.face_marks(
        [(now - timedelta(days=i)).strftime("%Y-%m-%d")
         for i in range(UNSEEN_DAYS)])}
    rows, added, left = from_odoo(load_roster(), theirs, seen,
                                  attendance.code)
    tmp = ROSTER + ".tmp"
    with open(tmp, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=FIELDS, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)
    os.replace(tmp, ROSTER)
    gone = {attendance.code(r["employee_id"]) for r in left}
    new = not os.path.exists(LEFT)
    with open(LEFT, "a", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        if new:
            w.writerow(["employee_id", "name", "at"])
        w.writerows([r["employee_id"], r["name"], now.strftime("%Y-%m-%d")]
                    for r in left)
    desks = [c for c, (e, _) in desks_data.load_desk_names(held=True).items()
             if e and attendance.code(e) in gone]
    for c in desks:
        desks_data.save_desk_name(c, "", "")
    print("roster: %d people; %d new from Odoo, %d left; desks that bore a "
          "leaver's name: %d %s" % (len(rows), len(added), len(left),
                                    len(desks), desks))
    return rows, added, left


def fetch_photos(roster=None, folder=PHOTOS, pause=0.15, opener=None):
    """Each employee's directory photo to people/photos/<id>.jpg, the ones
    not here yet. Returns (fetched, failed)."""
    roster = load_roster() if roster is None else roster
    os.makedirs(folder, exist_ok=True)
    get = opener or (lambda url: urllib.request.urlopen(
        urllib.request.Request(url, headers={"User-Agent": "EnergyCam"}),
        timeout=20).read())
    fetched, failed = 0, []
    for r in roster:
        path = os.path.join(folder, "%s.jpg" % r["employee_id"])
        if os.path.exists(path) and os.path.getsize(path) > 0:
            continue
        try:
            data = get(PHOTO_URL % r["employee_id"])
            if not data or data[:2] != b"\xff\xd8":
                raise ValueError("not a JPEG")
            with open(path, "wb") as fh:
                fh.write(data)
            fetched += 1
        except Exception as e:                              # noqa: BLE001
            failed.append((r["employee_id"], str(e)[:60]))
        time.sleep(pause)
    return fetched, failed


def enroll(roster=None, folder=PHOTOS, out=FACES):
    """Face numbers of every photo with one clear face. Returns (ids,
    no_face): no_face lists the employees whose photo gave none."""
    import cv2
    roster = load_roster() if roster is None else roster
    ids, vecs, no_face = [], [], []
    for r in roster:
        img = cv2.imread(os.path.join(folder, "%s.jpg" % r["employee_id"]))
        v = faces.of_photo(img) if img is not None else None
        if v is None:
            no_face.append(r["employee_id"])
            continue
        ids.append(r["employee_id"])
        vecs.append(v)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    np.savez(out, ids=np.array(ids), vecs=np.array(vecs, np.float32)
             .reshape(-1, 128))
    return ids, no_face


def load_faces(path=FACES):
    """(ids, vecs) of the enrolled photos, or empty ones."""
    if not os.path.exists(path):
        return np.array([]), np.zeros((0, 128), np.float32)
    d = np.load(path, allow_pickle=False)
    return d["ids"], d["vecs"]


def main(argv):
    what = argv[1] if len(argv) > 1 else ""
    if what == "roster":
        print("roster:", len(make_roster()), "people (Gadits left out)")
    elif what == "photos":
        got, failed = fetch_photos()
        print("photos fetched:", got, "failed:", len(failed))
        for eid, why in failed[:10]:
            print("  ", eid, why)
    elif what == "odoo":
        update_from_odoo()
    elif what == "enroll":
        ids, no_face = enroll()
        print("faces enrolled:", len(ids), "photos with no clear face:",
              len(no_face))
    else:
        print(__doc__)


if __name__ == "__main__":
    main(sys.argv)
