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
    python desk_ada.py pics       the hourly desk pictures' sitters
    python desk_ada.py refs       people/ada_refs.npz for the loop
    python desk_ada.py measure    on the named desks
    python desk_ada.py propose    the unnamed desks -> people/desk_ada.json
"""
import csv
import glob
import json
import os
import sys

import cv2
import numpy as np

import attendance

CACHE = os.path.join("people", "ada_cache")
HERE = "people"                 # its reports: local, never in git
GATE_PER_PERSON = 6
# the day whose seat notes fixed the desks' places until 17 Dec; the desks
# now come from their codes' register (desk_seats.registered)
DESK_DAY = "2026-11-27"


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
    np.savez(os.path.join(CACHE, name), keys=np.array(list(d)),
             vecs=np.array(list(d.values()), np.float32) if d
             else np.zeros((0, 512), np.float32))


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


def references():
    """{employee code: unit vector} -- the photo and the gate faces."""
    photos, gate = _load("photos.npz"), _load("gate.npz")
    refs = {}
    for p, v in photos.items():
        refs.setdefault(k(os.path.basename(p)[:-4]), []).append(v)
    for eid, paths in gate_crops().items():
        for p in paths:
            if p in gate:
                refs.setdefault(eid, []).append(gate[p])
    out = {}
    for eid, vs in refs.items():
        m = np.mean(vs, axis=0)
        out[eid] = m / (np.linalg.norm(m) + 1e-9)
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
    refs = references()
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
    per = {}
    for p, v in _load("desk_pics.npz").items():
        e = owner.get(os.path.basename(p).rsplit("_", 1)[0])
        if e in roster:
            v = np.asarray(v, np.float32)
            per.setdefault(e, []).append(v / (np.linalg.norm(v) + 1e-9))
    for e, vs in per.items():
        if len(vs) >= 3:
            m = np.mean(vs, axis=0)
            rows.append((roster[e], m / (np.linalg.norm(m) + 1e-9)))
    np.savez(os.path.join("people", "ada_refs.npz"),
             ids=np.array([i for i, _ in rows]),
             vecs=np.array([v for _, v in rows], np.float32))
    print("references written: %d people, %d with their desk's faces too"
          % (len(ids), sum(1 for vs in per.values() if len(vs) >= 3)))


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
     "pics": embed_desk_pictures, "refs": write_refs}[what]()
