"""Desks by face with AdaFace -- our own references from our own cameras.

27 Nov (Shamroze: "apna model bana lo, picture se ... 100% accurate"):
  * each person: the directory photo AND their faces at the gates (named
    there by face, or by their own OUT punch) -> AdaFace numbers, averaged
  * each desk: its sitter's head pictures kept per day (people/seat_faces/
    <day>/<seat>.jpg) -> AdaFace numbers, averaged over the days
  * measured first on the desks already named, then a bar where those
    have no error, then the unnamed desks.
Caches under people/ada_cache/ (local, git-ignored). Prints numbers.
Into the repository on 1 Dec (it lived in people/session_handoff/) so the
night runs without anybody: night_jobs.py calls embed, pics and refs.
Code only -- every picture, number and name it reads stays under people/
and frames/, on this laptop.

    python desk_ada.py embed      faces -> numbers (slow part, resumable)
    python desk_ada.py pics       the hourly desk pictures' sitters, then
                                  the week's sightings
    python desk_ada.py sights     the sightings alone
    python desk_ada.py refs       people/ada_refs.npz for the loop
    python desk_ada.py measure    on the named desks
    python desk_ada.py propose    the unnamed desks -> people/desk_ada.json
"""
import csv
import glob
import json
import os
import sys
import time

import cv2
import numpy as np

import attendance

CACHE = os.path.join("people", "ada_cache")
HERE = "people"                 # its reports: local, never in git
GATE_PER_PERSON = 6
# the day whose seat notes fixed the desks' places until 17 Dec; the desks
# now come from their codes' register (desk_seats.registered)
DESK_DAY = "2026-11-27"
# 21 Dec: the people named by the cafe, hall and meeting-room cameras
# (cctv_faces' pictures, kept a week) as references of the same kind of
# camera a desk has. A directory photo is a studio's; at 141 half the staff
# have no gate face either. Measured on the desks in use named without
# AdaFace: 14 named before, 18 with these, none of the four new ones wrong
# -- counting only sightings the photo and the gate alone confirm (OWN_BAR /
# OWN_GAP), so no desk's own faces can vouch for its name.
# 22 Dec: a gate face named by somebody's OUT punch is whoever walked out at
# that moment. 113 of the 901 kept were not the person's: 25 people of 235
# had another man's face in their reference, and he was named as them
# everywhere. The directory photo has the last word: a gate face this unlike
# it is left out. Single desk looks named 4.9% -> 8.2%, right 90% -> 93%
# (with the sightings above 14.0%, right 91%).
PHOTO_BAR = 0.20
# ... and the faces of the desk named for them (write_refs), where those are
# plainly somebody else's (DENIED_*); the desks of seat_days first. Learnt to
# 16 Dec, tried on 17-21 Dec: right 95.9% -> 97.6%, nobody lost.
DENIED_BY, DENIED_LEAD = 0.35, 0.10
# 22 Dec: who they are at the gates (gate_groups: the middle of everything the
# gates have of them, sorted with no names) in place of their last six gate
# faces. On 1,269 faces the machines named, learnt from later days only: named
# 90.5% -> 95.7%, right 99.2% -> 99.3%; and no stranger can sit in a reference
# (two people's had one).
SIGHT_PART = 0.30               # of such a reference, confirmed sightings
SIGHTS = "sights.npz"
SIGHT_SCORE, SIGHT_LEAD = 0.52, 0.12
SIGHT_EACH = 4                  # pictures a person, the surest of the week
SIGHT_DAYS = 45                 # the numbers kept this long
OWN_BAR, OWN_GAP = 0.40, 0.10


def k(e):
    return attendance.code(e)


class Embedder:
    def __init__(self, threads=8, ov_threads=None):
        import adaface
        import faces
        self.ada = adaface.AdaFace(threads=threads, ov_threads=ov_threads)
        faces._load()
        self.det, self.rec = faces._nets["det"], faces._nets["rec"]

    def align(self, img, up):
        if img is None or img.size == 0:
            return None
        if up != 1.0:
            img = cv2.resize(img, None, fx=up, fy=up,
                             interpolation=cv2.INTER_CUBIC)
        h, w = img.shape[:2]
        self.det.setInputSize((w, h))
        _, f = self.det.detect(img)
        if f is None or not len(f):
            return None
        f = [r for r in f if r[-1] >= 0.6]
        if not f:
            return None
        best = max(f, key=lambda r: r[2] * r[3] * r[-1])
        return self.rec.alignCrop(img, best)

    def embed(self, paths, up, batch=32, log=""):
        al = []
        for i, p in enumerate(paths):
            a = self.align(cv2.imread(p), up)
            if a is not None:
                al.append((p, a))
        out = {}
        for i in range(0, len(al), batch):
            chunk = al[i:i + batch]
            for (p, _), v in zip(chunk, self.ada.embed_many(
                    [a for _, a in chunk])):
                out[p] = v
            print(">> %s %d/%d" % (log, min(i + batch, len(al)), len(al)),
                  flush=True)
        return out


def _save(name, d):
    os.makedirs(CACHE, exist_ok=True)
    # beside it, then swapped in: read by day too since 22 Dec, while the
    # loop and the page read the same file
    path = os.path.join(CACHE, name)
    with open(path + ".tmp", "wb") as fh:
        np.savez(fh, keys=np.array(list(d)),
                 vecs=np.array(list(d.values()), np.float32) if d
                 else np.zeros((0, 512), np.float32))
    for left in range(20, -1, -1):
        try:
            os.replace(path + ".tmp", path)
            return
        except PermissionError:           # somebody is reading it this moment
            if not left:
                raise
            time.sleep(0.5)


def _load(name):
    p = os.path.join(CACHE, name)
    if not os.path.exists(p):
        return {}
    z = np.load(p, allow_pickle=False)
    return {str(a): b for a, b in zip(z["keys"], z["vecs"])}


def gate_crops():
    """{employee code: [crop paths]} -- named at the gate by face, or by
    their own OUT punch (gate_machines, rule exit)."""
    got = {}
    for p in glob.glob(os.path.join("people", "entrance", "*", "*.jpg")):
        b = os.path.basename(p)[:-4]
        if b.endswith("_body") or b.endswith("unknown"):
            continue
        eid = b.rsplit("_", 1)[-1]
        if eid.isdigit():
            got.setdefault(k(eid), []).append(p)
    for f in glob.glob(os.path.join("people", "gate_machines", "2026-*.csv")):
        day = os.path.basename(f)[:-4]
        for r in csv.DictReader(open(f, encoding="utf-8")):
            if r.get("rule") == "exit" and r.get("crop"):
                p = os.path.join("people", "entrance", day, r["crop"])
                if os.path.exists(p):
                    got.setdefault(k(r["employee_id"]), []).append(p)
    return {e: sorted(set(v))[-GATE_PER_PERSON:] for e, v in got.items()}


def embed_all():
    e = Embedder()
    photos = _load("photos.npz")
    todo = [p for p in glob.glob(os.path.join("people", "photos", "*.jpg"))
            if p not in photos]
    photos.update(e.embed(todo, 1.0, log="photos"))
    _save("photos.npz", photos)
    gate = _load("gate.npz")
    todo = sorted({p for v in gate_crops().values() for p in v} - set(gate))
    gate.update(e.embed(todo, 2.0, log="gate"))
    _save("gate.npz", gate)
    seats = _load("seats.npz")
    todo = sorted(set(glob.glob(os.path.join("people", "seat_faces", "*",
                                             "*.jpg"))) - set(seats))
    seats.update(e.embed(todo, 2.0, log="seats"))
    _save("seats.npz", seats)


def sitter_box(img):
    """The yellow box desk_watch.mark_seat drew round the desk's sitter."""
    b, g, r = (img[..., i].astype(int) for i in range(3))
    m = ((b < 110) & (g > 170) & (r > 170)).astype(np.uint8)
    cnts, _ = cv2.findContours(m, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    rects = [cv2.boundingRect(c) for c in cnts]
    rects = [x for x in rects if x[2] > 40 and x[3] > 40]
    if not rects:
        return None
    x, y, w, h = max(rects, key=lambda t: t[2] * t[3])
    return (x, y, x + w, y + h)


def embed_desk_pictures():
    """27 Nov (tools_bench.py: SCRFD finds the sitter's face in 40% of the
    hourly desk pictures against YuNet's 26%, and names 51% of the named
    desks right against 37%): every hourly picture of every desk, the
    sitter's face by SCRFD inside their yellow box's head, AdaFace's raw
    numbers (length = quality) -> people/ada_cache/desk_pics.npz.
    Resumable; a picture with no face is remembered as one."""
    import adaface
    import faces
    import insight_ov
    done = _load("desk_pics.npz")
    none_path = os.path.join(CACHE, "desk_pics_noface.txt")
    noface = set(open(none_path).read().split("\n")) \
        if os.path.exists(none_path) else set()
    todo = [p for p in sorted(glob.glob(os.path.join("frames", "desks", "*",
                                                     "*.jpg")))
            if p not in done and p not in noface]
    print(">> desk pictures to read: %d" % len(todo), flush=True)
    det = insight_ov.SCRFD(size=320)
    ada = adaface.AdaFace(threads=6)
    batch, miss = [], []

    def flush():
        if batch:
            for (p, _), v in zip(batch, ada.embed_many(
                    [a for _, a in batch], unit=False)):
                done[p] = v
            batch.clear()

    for i, p in enumerate(todo):
        img = cv2.imread(p)
        box = sitter_box(img) if img is not None else None
        got = faces.head_crop(img, box) if box else None
        f = None
        if got is not None:
            crop = got[0]
            size = int(np.ceil(max(crop.shape[:2]) / 32.0) * 32)
            f = insight_ov.sitter_face(det.detect(crop, size=size),
                                       crop.shape)
        if f is None:
            miss.append(p)
            continue
        batch.append((p, insight_ov.norm_crop(crop, f[5])))
        if len(batch) >= 32:
            flush()
        if i % 250 == 0:
            print(">> %d/%d, faces %d" % (i, len(todo), len(done)),
                  flush=True)
            _save("desk_pics.npz", done)
            with open(none_path, "a") as fh:
                fh.write("\n".join(miss) + "\n")
            miss = []
    flush()
    _save("desk_pics.npz", done)
    with open(none_path, "a") as fh:
        fh.write("\n".join(miss) + "\n")
    print(">> desk pictures done: faces %d" % len(done), flush=True)


def sighting_pictures(base=os.path.join("people", "sightings")):
    """The surest SIGHT_EACH pictures of each person among the sightings
    whose pictures are still kept: [path]."""
    per = {}
    for folder in (base, os.path.join(base, "replay")):
        for f in glob.glob(os.path.join(folder, "20??-??-??.csv")):
            pics = f[:-4]
            if not os.path.isdir(pics):
                continue
            with open(f, newline="", encoding="utf-8") as fh:
                for r in csv.DictReader(fh):
                    try:
                        s, m = float(r["score"]), float(r["margin"])
                        name = "%s_%s_%d_%s.jpg" % (
                            r["time"].replace(":", ""), r["recorder"],
                            int(r["channel"]), r["employee_id"])
                    except (KeyError, TypeError, ValueError,
                            AttributeError):
                        continue
                    p = os.path.normpath(os.path.join(pics, name))
                    if s >= SIGHT_SCORE and m >= SIGHT_LEAD \
                            and os.path.exists(p):
                        per.setdefault(k(r["employee_id"]), []).append((s, p))
    return [p for v in per.values()
            for _, p in sorted(v, reverse=True)[:SIGHT_EACH]]


def embed_sightings():
    """Those pictures' faces -> people/ada_cache/sights.npz (resumable)."""
    from datetime import datetime, timedelta
    since = (datetime.now() - timedelta(days=SIGHT_DAYS)).strftime("%Y-%m-%d")
    done = {p: v for p, v in _load(SIGHTS).items()
            if os.path.basename(os.path.dirname(p)) >= since}
    todo = [p for p in sighting_pictures() if p not in done]
    if todo:
        done.update(Embedder().embed(todo, 2.0, log="sightings"))
    _save(SIGHTS, done)
    print("sightings' faces kept: %d (%d read now)" % (len(done), len(todo)))


def own_faces(faces_of, refs, bar=OWN_BAR, gap=OWN_GAP):
    """{employee: [unit vector]} -- of faces_of ({employee: [vector]}) only
    those the references alone give to that very person. Pure."""
    ids = list(refs)
    if len(ids) < 2:
        return {}
    mat = np.array([refs[i] for i in ids], np.float32)
    out = {}
    for e, vs in faces_of.items():
        for v in vs:
            u = np.asarray(v, np.float32)
            u = u / (np.linalg.norm(u) + 1e-9)
            s = mat @ u
            o = np.argsort(-s)[:2]
            if ids[o[0]] == e and s[o[0]] >= bar and s[o[0]] - s[o[1]] >= gap:
                out.setdefault(e, []).append(u)
    return out


def agreed(photo, faces_, bar=PHOTO_BAR):
    """Of a person's gate faces, those their directory photo agrees with
    (all, where they have no photo). Pure."""
    if photo is None:
        return list(faces_)
    p = np.asarray(photo, np.float32)
    p = p / (np.linalg.norm(p) + 1e-9)
    return [v for v in faces_
            if float(np.asarray(v) @ p) / (np.linalg.norm(v) + 1e-9) >= bar]


def denied(vec, eid, refs, by=DENIED_BY, lead=DENIED_LEAD):
    """True where a desk's faces (their mean) are plainly not `eid`'s:
    nothing like their own reference, or clearly somebody else's. Pure."""
    if eid not in refs:
        return False
    own = float(refs[eid] @ vec)
    other = max((float(r @ vec) for e, r in refs.items() if e != eid),
                default=-1.0)
    return own < 0.0 or (other >= by and other >= own + lead)


def references(sightings=False, walks=True):
    """{employee code: unit vector} -- the photo and who they are at the gates
    (gate_groups; without a group of their own, their last gate faces); with
    `sightings`, averaged with their confirmed faces in our other cameras.
    `walks=False`: the last gate faces for everybody. A face that belongs to
    a stranger's group, or a colleague's, is left out of either."""
    import gate_groups
    photos, gate = _load("photos.npz"), _load("gate.npz")
    found = gate_groups.load()
    refs = {}
    for p, v in photos.items():
        refs.setdefault(k(os.path.basename(p)[:-4]), []).append(v)
    for eid, paths in gate_crops().items():
        faces_ = [gate[p] for p in paths if p in gate]
        faces_ = agreed((refs.get(eid) or [None])[0], faces_)
        if found is not None:
            faces_ = [v for v in faces_ if not found.anothers(v, eid)]
        if faces_:
            refs.setdefault(eid, []).extend(faces_)
    out = {}
    for eid, vs in refs.items():
        m = np.mean(vs, axis=0)
        out[eid] = m / (np.linalg.norm(m) + 1e-9)
    known = {}
    if found is not None and walks:
        known = found.references({k(os.path.basename(p)[:-4]): v
                                  for p, v in photos.items()})
        out.update(known)
    if sightings:
        seen = {}
        for p, v in _load(SIGHTS).items():
            seen.setdefault(k(os.path.basename(p)[:-4].rsplit("_", 1)[-1]),
                            []).append(v)
        for eid, vs in own_faces(seen, out).items():
            m = np.mean([out[eid]] + vs, axis=0)
            if eid in known:
                s = np.mean(vs, axis=0)
                m = (1.0 - SIGHT_PART) * out[eid] \
                    + SIGHT_PART * s / (np.linalg.norm(s) + 1e-9)
            out[eid] = m / (np.linalg.norm(m) + 1e-9)
    return out


def photo_only(refs):
    """The people whose reference is their directory photo and nothing else:
    no gate has shown us their face."""
    out = set()
    for p, v in _load("photos.npz").items():
        e = k(os.path.basename(p)[:-4])
        if e in refs and float(refs[e] @ v) >= 0.999 * np.linalg.norm(v):
            out.add(e)
    return out


def desk_vectors():
    """{desk code: (unit vector, days)} from the seats' kept pictures."""
    import desk_seats
    import desks_data
    import seat_faces
    seats = _load("seats.npz")
    # every numbered desk at its place (17 Dec: find_desks(DESK_DAY) found
    # none once that day's seat notes were let go)
    desks = desk_seats.registered(desks_data.CODES)
    # every face the loop read at a seat since AdaFace went on there
    # (seat_faces.ADA_SEATS, 27 Nov 16:00), beside the hourly pictures
    days = sorted(os.path.basename(p) for p in glob.glob(os.path.join(
        "people", "seat_faces", "2026-*")))
    live = seat_faces.samples(days, ext=".a16", dim=512)
    keys = {os.path.basename(p)[:-4] for p in seats} | set(live)
    where = seat_faces.seat_desks([{"seat": s} for s in keys], desks)
    per = {}
    for p, v in seats.items():
        d = where.get(os.path.basename(p)[:-4])
        if d:
            per.setdefault(d["code"], []).append(v)
    for s, vs in live.items():
        d = where.get(s)
        if d:                   # at the network's length: weighted by it
            per.setdefault(d["code"], []).extend(list(vs))
    # the hourly desk pictures' sitters, by SCRFD (embed_desk_pictures)
    for p, v in _load("desk_pics.npz").items():
        per.setdefault(os.path.basename(p).rsplit("_", 1)[0], []).append(v)
    out = {}
    for c, vs in per.items():
        m, n = seat_faces.ada_seat_face(np.array(vs, np.float32))
        if m is not None:
            out[c] = (m, len(vs))
    return out


def write_refs():
    """people/ada_refs.npz -- every roster person's AdaFace reference
    (directory photo + their gate faces), under the roster's employee_id,
    for the loop's sightings (cctv_faces.ada_refs)."""
    import desks_data
    import seat_days
    # 22 Dec: the last gate faces here, not gate_groups' middles: on our other
    # cameras (852 looks at known desks, learnt to 16 Dec, tried on 17-22) the
    # middles named 18.1% for 17.0%, right 94.2% for 95.2% -- no better at the
    # same right. A stranger's face is left out of these too.
    refs = references(sightings=True, walks=False)
    roster = {k(r["employee_id"]): r["employee_id"]
              for r in desks_data.load_roster()}
    ids = [e for e in refs if e in roster]
    rows = [(roster[e], refs[e]) for e in ids]
    # 28 Nov: and each named desk's camera faces (the hourly desk pictures'
    # sitter) as a second reference of its owner -- on single desk looks
    # from other days it named 37% at the bar against the photo + gate's
    # 10%, at the same ~92% precision (scratchpad refs_eval.py);
    # cctv_faces scores a person by the best of their references.
    owner = {d: k(e) for d, (e, _) in desks_data.load_desk_names().items()}
    # 22 Dec: first their faces at whatever desk was theirs that day
    # (seat_days); the named desk's only where its faces do not deny them
    that_day = {(r["code"], r["day"]): k(r["employee_id"])
                for r in seat_days.load()}
    per, sat = {}, {}
    for p, v in _load("desk_pics.npz").items():
        c = os.path.basename(p).rsplit("_", 1)[0]
        d = os.path.basename(os.path.dirname(p))
        v = np.asarray(v, np.float32)
        v = v / (np.linalg.norm(v) + 1e-9)
        if owner.get(c) in roster:
            per.setdefault(owner[c], []).append(v)
        if that_day.get((c, d)) in roster:
            sat.setdefault(that_day[(c, d)], []).append(v)
    not_theirs = 0
    for e in sorted(set(per) | set(sat)):
        vs = sat.get(e, [])
        if len(vs) < 3:
            vs = per.get(e, [])
            if len(vs) < 3:
                continue
            m = np.mean(vs, axis=0)
            if denied(m / (np.linalg.norm(m) + 1e-9), e, refs):
                not_theirs += 1
                continue
        per[e] = vs
        m = np.mean(vs, axis=0)
        rows.append((roster[e], m / (np.linalg.norm(m) + 1e-9)))
    np.savez(os.path.join("people", "ada_refs.npz"),
             ids=np.array([i for i, _ in rows]),
             vecs=np.array([v for _, v in rows], np.float32))
    print("references written: %d people, %d with their desk's faces too, "
          "%d desks' faces left out as somebody else's"
          % (len(ids), len(rows) - len(ids), not_theirs))


def ranked(vec, refs):
    ids = list(refs)
    M = np.array([refs[i] for i in ids])
    s = M @ vec
    o = np.argsort(-s)
    return [(ids[i], float(s[i])) for i in o[:5]]


def measure():
    import desks_data
    refs = references()
    dv = desk_vectors()
    names = desks_data.load_desk_names()
    rows = []
    for c, (v, n) in dv.items():
        if c not in names:
            continue
        top = ranked(v, refs)
        truth = k(names[c][0])
        rows.append((c, n, truth, top))
    r1 = sum(1 for _, _, t, top in rows if top[0][0] == t)
    r3 = sum(1 for _, _, t, top in rows if t in [x for x, _ in top[:3]])
    print("named desks with face pictures: %d | AdaFace top-1 = the named "
          "person %d (%.0f%%), top-3 %d" % (len(rows), r1,
                                            100.0 * r1 / max(len(rows), 1),
                                            r3))
    for bar in (0.30, 0.35, 0.40, 0.45):
        for gap in (0.05, 0.08, 0.10):
            sel = [(t, top) for _, _, t, top in rows
                   if top[0][1] >= bar and top[0][1] - top[1][1] >= gap]
            ok = sum(1 for t, top in sel if top[0][0] == t)
            print("  bar %.2f gap %.2f: named %d, right %d" % (
                bar, gap, len(sel), ok))
    json.dump([{"code": c, "pictures": n, "truth": t, "top": top}
               for c, n, t, top in rows],
              open(os.path.join(HERE, "desk_ada_measure.json"), "w"),
              indent=1)


def propose():
    import desks_data
    refs = references()
    dv = desk_vectors()
    names = desks_data.load_desk_names()
    taken = {k(e) for e, _ in names.values()}
    out = []
    for c, (v, n) in sorted(dv.items()):
        if c in names:
            continue
        top = [(e, s) for e, s in ranked(v, refs) if e not in taken]
        if not top:
            continue
        out.append({"code": c, "pictures": n, "best": top[0][0],
                    "score": round(top[0][1], 3),
                    "gap": round(top[0][1] - (top[1][1] if len(top) > 1
                                              else 0.0), 3),
                    "top": top})
    json.dump(out, open(os.path.join(HERE, "desk_ada.json"), "w"), indent=1)
    print("unnamed desks with face pictures: %d" % len(out))


if __name__ == "__main__":
    os.chdir(os.path.dirname(os.path.abspath(__file__)))
    what = sys.argv[1] if len(sys.argv) > 1 else "measure"
    {"embed": embed_all, "measure": measure, "propose": propose,
     "pics": lambda: (embed_desk_pictures(), embed_sightings()),
     "sights": embed_sightings, "refs": write_refs}[what]()
