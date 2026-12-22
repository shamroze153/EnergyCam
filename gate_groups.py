"""Who walks through the gates, first without any name.

22 Dec (Shamroze: "front gate se le lena, aaj picture match kar lenge entrance
se", and "kisi ki pic kisi ke saath na milao"). One face at a gate is blurred,
half turned and badly lit: put to a directory photo by itself, it is sometimes
nobody and now and then somebody else. But the gates keep hundreds of faces of
everybody. So they are sorted first with no names at all -- the faces of one
person fall together -- and only a group's MIDDLE, the average of all of its
faces, is put to the photos. Then little is left to chance:

  * 254 people at the two gates over December. 204 of them are plainly one
    photo's, 40 are nobody's on the list (guards, visitors, riders: like
    everybody's photo a little, like nobody's much), 10 in between, which are
    used for nothing.
  * where the attendance machines had named faces of a group too, by people's
    own OUT punches, it was the same person in 150 groups of 150 -- among them
    people whose hair has changed so much since their photo that the eye alone
    said no.
  * before this, two people's references held a stranger's face, and that
    stranger went in and out under their names: on 16 days, and on 9.

What comes of it (people/ada_groups.npz -- numbers, this laptop only):
  * desk_ada.references: a person's reference is their photo and the middle of
    their own group, not their last six gate faces;
  * gate_ada: the people who are nobody on the list stand among the references
    as nobody, so a guard is no longer the nearest staff member.

A night job, before anything is named (night_jobs.py). Prints counts only.

    python gate_groups.py            sort the kept faces, write the file
    python gate_groups.py --look     the counts, nothing written
"""
import csv
import glob
import os
import sys
import time
from collections import Counter
from datetime import datetime, timedelta

import numpy as np

FACES = os.path.join("people", "ada_cache", "gate_unknown")
OUT = os.path.join("people", "ada_groups.npz")
MACHINES = os.path.join("people", "gate_machines")

DAYS = 45               # the faces of so many days
SAMPLE = 20000          # of the clearer faces, the ones that make the groups
CLEAR = 40              # clearer: above this percentile of the lengths (the
#                         gates' faces are kept at length one today: all of them)
SAME = 0.55             # two clear faces of one person
JOIN, NEXT = 0.50, 0.08  # a face belongs to a group: so like its middle, and
#                         so much more than to the next one's
ONE = 0.72              # two middles so alike are one person
FEW = 4                 # faces alike before there is a group

LEAST = 5               # faces of a group before it may be somebody
THEIRS, LEAD = 0.40, 0.12       # its middle to their photo; before the next
FAIR, FAIR_LEAD = 0.35, 0.15    # or not so near, but nobody else near at all:
#                         known people, their own photo taken away, would so be
#                         given to another in 1 of 217
MANY = 10               # faces before a group may be nobody on the list
NOBODY, NO_LEAD = 0.35, 0.08    # its best photo no better than this
PUNCHES, AGREE, NOT_DENIED = 3, 0.8, 0.20   # named by the machines instead,
#                         where the photo cannot (a veil, an old picture)
# people seldom at a gate have too few faces for a group: theirs are looked for
# one by one among the faces in nobody's group, when everybody else is known
BAR, GAP, LIKE_PHOTO = 0.45, 0.10, 0.25
TWO, BEST = 2, 60       # from so many faces; the clearest of them
PHOTO_PART = 0.33       # of a reference; more of it beside very few faces


def unit(v):
    v = np.asarray(v, np.float32)
    return v / (np.linalg.norm(v, axis=-1, keepdims=True) + 1e-9)


def belongs(faces, mids):
    """The group of each unit face, or -1. Pure."""
    out = np.full(len(faces), -1)
    if not len(mids) or not len(faces):
        return out
    s = faces @ mids.T
    o = s.argmax(1)
    top = s[np.arange(len(faces)), o]
    if len(mids) > 1:
        top2 = np.partition(s, -2, 1)[:, -2]
    else:
        top2 = np.full(len(faces), -1.0)
    ok = (top >= JOIN) & (top - top2 >= NEXT)
    out[ok] = o[ok]
    return out


def group(faces, quality=None, sample=SAMPLE, seed=0):
    """(middles, group of each face or -1): unit faces sorted into people,
    with no names. Pure."""
    faces = np.asarray(faces, np.float32)
    none = np.zeros((0, faces.shape[1] if faces.ndim == 2 else 0), np.float32)
    if len(faces) < FEW:
        return none, np.full(len(faces), -1)
    q = np.ones(len(faces)) if quality is None else np.asarray(quality)
    good = np.where(q >= np.percentile(q, CLEAR))[0]
    some = np.sort(np.random.default_rng(seed).permutation(good)[:sample])
    z = faces[some]
    near = np.zeros(len(z), int)
    for i in range(0, len(z), 2000):
        near[i:i + 2000] = (z[i:i + 2000] @ z.T > SAME).sum(1)
    taken, mids = np.zeros(len(z), bool), []
    for i in np.argsort(-near, kind="stable"):
        if taken[i] or near[i] < FEW:
            continue
        c = z[i]
        for _ in range(6):                    # to the thick of these faces
            m = z @ c > SAME - 0.03
            if not m.any():
                break
            c = unit(z[m].sum(0))
        taken |= z @ c > JOIN
        taken[i] = True
        if all(float(c @ d) <= ONE for d in mids):
            mids.append(c)
    if not mids:
        return none, np.full(len(faces), -1)
    mids = np.array(mids, np.float32)
    b = belongs(faces, mids)                  # every face kept, not the sample
    for i in range(len(mids)):
        m = b == i
        if m.sum() >= LEAST:
            mids[i] = unit(faces[m].sum(0))
    return mids, belongs(faces, mids)


def whose(mids, count, photos, punched=None):
    """For each group (photo's index or -1, "theirs" / "nobody" / "unsure",
    likeness to that photo, lead over the next). `photos` unit rows;
    `punched` {group: Counter(photo's index)} the machines' own names of
    faces in it. Pure."""
    out = []
    for i, c in enumerate(mids):
        s = photos @ c
        o = np.argsort(-s)[:2]
        top = float(s[o[0]])
        lead = top - (float(s[o[1]]) if len(o) > 1 else -1.0)
        by = (punched or {}).get(i) or Counter()
        most = by.most_common(1)
        if count[i] >= LEAST and (top >= THEIRS and lead >= LEAD
                                  or top >= FAIR and lead >= FAIR_LEAD):
            who, kind = int(o[0]), "theirs"
        elif most and most[0][1] >= PUNCHES \
                and most[0][1] >= AGREE * sum(by.values()) \
                and float(s[most[0][0]]) >= NOT_DENIED:
            who, kind = int(most[0][0]), "theirs"
        elif count[i] >= MANY and top < NOBODY and lead < NO_LEAD \
                and sum(by.values()) < 2:
            who, kind = -1, "nobody"
        else:
            who, kind = -1, "unsure"
        out.append((who, kind, top, lead))
    return out


def seldom(faces, quality, photos, known, nobody):
    """{photo's index: (unit middle, faces)} of people without a group, from
    `faces` (unit, in nobody's group): each must be nearest to that person of
    everybody -- `known` {photo's index: unit middle} and `nobody` stand in
    the row too -- and like their photo. Pure."""
    refs = photos.copy()
    for i, m in known.items():
        refs[i] = unit(PHOTO_PART * photos[i] + (1.0 - PHOTO_PART) * m)
    n = len(refs)
    if not len(faces) or n < 2:
        return {}
    if len(nobody):
        refs = np.concatenate([refs, nobody])
    s = faces @ refs.T
    o = s.argmax(1)
    top = s[np.arange(len(faces)), o]
    ok = (o < n) & (top >= BAR) \
        & (top - np.partition(s, -2, 1)[:, -2] >= GAP)
    out = {}
    for i in sorted(set(o[ok].tolist()) - set(known)):
        j = np.where(ok & (o == i))[0]
        j = j[faces[j] @ photos[i] >= LIKE_PHOTO]
        j = j[np.argsort(-quality[j], kind="stable")][:BEST]
        if len(j) >= TWO:
            out[i] = (unit((faces[j] * quality[j][:, None]).sum(0)), len(j))
    return out


class Walks:
    """What the sorting found: `theirs` {employee code: unit middle of their
    group}, `seldom` {code: (unit middle, faces)} without one, `nobody` (m, d)
    middles of the people on no list; and whose a face is not."""

    def __init__(self, mids, count, who, kind, seldom=None):
        self.seldom = dict(seldom or {})
        self.mids = np.asarray(mids, np.float32)
        self.count = np.asarray(count, float)
        self.who, self.kind = [str(w) for w in who], [str(x) for x in kind]
        got = {}
        for i, (w, x) in enumerate(zip(self.who, self.kind)):
            if x == "theirs" and w:           # with a cap, without: both
                got.setdefault(w, []).append(
                    self.mids[i] * np.sqrt(self.count[i]))
        self.theirs = {w: unit(np.sum(v, axis=0)) for w, v in got.items()}
        self.nobody = self.mids[[i for i, x in enumerate(self.kind)
                                 if x == "nobody"]]

    def anothers(self, face, eid):
        """True where this face falls in a group that is somebody else's, or
        nobody's on the list."""
        if not len(self.mids):
            return False
        s = self.mids @ unit(face)
        i = int(s.argmax())
        return bool(s[i] >= JOIN and (self.kind[i] == "nobody" or (
            self.kind[i] == "theirs" and self.who[i] != eid)))


    def references(self, photos):
        """{employee code: unit vector} of everybody known at the gates:
        their photo (`photos` {code: vector}) and their faces there."""
        out = {}
        for e, (m, part) in [(e, (m, PHOTO_PART))
                             for e, m in self.theirs.items()] + [
                (e, (m, max(PHOTO_PART, 1.0 / (1.0 + n))))
                for e, (m, n) in self.seldom.items()]:
            p = photos.get(e)
            out[e] = m if p is None else unit(part * unit(p)
                                              + (1.0 - part) * m)
        return out


def load(path=OUT):
    """The Walks last written, or None (then all is as it was before)."""
    try:
        with np.load(path, allow_pickle=False) as z:
            return Walks(z["mids"], z["count"], z["who"], z["kind"],
                         {str(e): (m, int(n)) for e, m, n in zip(
                             z["few_who"], z["few_mids"], z["few_count"])})
    except (OSError, KeyError, ValueError):
        return None


def kept_faces(since, folder=FACES):
    """(crop paths, vectors at the network's length) of the gates' faces from
    the day `since`."""
    import desk_ada
    keys, vecs = [], []
    for f in sorted(glob.glob(os.path.join(folder, "20*.npz"))):
        if os.path.basename(f)[:10] < since:
            continue
        with np.load(f, allow_pickle=False) as z:
            if len(z["keys"]):
                keys += [str(x) for x in z["keys"]]
                vecs.append(z["vecs"].astype(np.float32))
    more = [(p, v) for p, v in desk_ada._load("gate.npz").items()
            if os.path.basename(os.path.dirname(p)) >= since]
    if more:
        keys += [p for p, _ in more]
        vecs.append(np.array([v for _, v in more], np.float32))
    return keys, (np.concatenate(vecs) if vecs
                  else np.zeros((0, 512), np.float32))


def machine_faces(folder=MACHINES):
    """{(day, crop's file name): employee code} -- the faces the machines named
    by that person's own OUT punch (gate_match, rule exit)."""
    import desk_ada
    out = {}
    for f in glob.glob(os.path.join(folder, "2*.csv")):
        with open(f, newline="", encoding="utf-8") as fh:
            for r in csv.DictReader(fh):
                if r.get("rule") == "exit" and r.get("crop"):
                    out[(os.path.basename(f)[:-4],
                         os.path.basename(r["crop"]))] = desk_ada.k(
                             r["employee_id"])
    return out


def sort_out(faces, quality, keys, photos, machines):
    """(Walks, group of each face, whose() of each group) from the gates'
    faces. `photos` {employee code: vector}."""
    ids = sorted(photos)
    at = {e: i for i, e in enumerate(ids)}
    rows = unit(np.array([photos[e] for e in ids], np.float32))
    mids, b = group(faces, quality)
    count = np.bincount(b[b >= 0], minlength=len(mids))
    punched = {}
    for i, p in enumerate(keys):
        e = machines.get((os.path.basename(os.path.dirname(p)),
                          os.path.basename(p)))
        if e in at and b[i] >= 0:
            punched.setdefault(int(b[i]), Counter())[at[e]] += 1
    found = whose(mids, count, rows, punched)
    walks = Walks(mids, count, [ids[w] if w >= 0 else "" for w, *_ in found],
                  [x for _, x, *_ in found])
    loose = np.array([i < 0 or walks.kind[i] == "unsure" for i in b], bool)
    walks.seldom = {ids[i]: v for i, v in seldom(
        faces[loose], np.asarray(quality)[loose], rows,
        {at[e]: m for e, m in walks.theirs.items()}, walks.nobody).items()}
    return walks, b, found


def run(look_only=False, days=DAYS):
    import desk_ada
    t0 = time.time()
    since = (datetime.now() - timedelta(days=days)).strftime("%Y-%m-%d")
    keys, v = kept_faces(since)
    photos = {desk_ada.k(os.path.basename(p)[:-4]): x
              for p, x in desk_ada._load("photos.npz").items()}
    if len(v) < 100 or len(photos) < 2:
        print("the gates' people: too few faces (%d) or photos" % len(v))
        return None
    walks, b, found = sort_out(unit(v), np.linalg.norm(v, axis=1), keys,
                               photos, machine_faces())
    n = Counter(walks.kind)
    print("the gates' people since %s: %d faces, %.0f%% in %d groups -- %d "
          "groups are %d people on the list, %d nobody on it, %d unsure; %d "
          "more people from a few faces (%.0f s)" % (
              since, len(v), 100.0 * np.mean(b >= 0), len(walks.mids),
              n["theirs"], len(walks.theirs), n["nobody"], n["unsure"],
              len(walks.seldom), time.time() - t0))
    if not look_only:
        tmp = OUT + ".tmp.npz"
        few = sorted(walks.seldom)
        np.savez(tmp, mids=walks.mids, count=walks.count,
                 who=np.array(walks.who), kind=np.array(walks.kind),
                 few_who=np.array(few, str),
                 few_mids=np.array([walks.seldom[e][0] for e in few],
                                   np.float32).reshape(-1, v.shape[1]),
                 few_count=np.array([walks.seldom[e][1] for e in few], int))
        os.replace(tmp, OUT)
    return walks


if __name__ == "__main__":
    os.chdir(os.path.dirname(os.path.abspath(__file__)))
    run("--look" in sys.argv[1:])
