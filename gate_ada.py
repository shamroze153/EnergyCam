"""The gates' unknown faces read again with AdaFace -- no machines needed.

16 Dec (Shamroze: "Odoo data nahi aega ... sabko presence aise hi
nikalo"): the gates (entrance_watch: Entry H, 141's turnstile) name a
passer live with OpenCV's SFace against the directory photo, at 0.50 by
0.10 -- after the export it named 10% of Entry H's faces and 2.6% of 141's.
Their crops are kept (people/entrance/<day>/<stem>.jpg); here, at night,
the unknown ones are read again with AdaFace (desk_ada's model) against
each person's reference (directory photo + their gate faces).

Measured 16 Dec on the 1,269 gate crops the machines named (their own OUT
punch within 45 s), with references that left every gate face out: at
BAR 0.45 and a lead of GAP 0.10 over the next person, 67% named, 99.3%
right. On 141's turnstile after the export: 907 of 2,525 faces named (93
people), against 68 live; 16 checked by eye, none clearly wrong.

22 Dec: the references are now who people are at the gates (gate_groups), and
the people who are nobody on the list stand among them under no name
(`everybody`). On the same 1,269 crops, learnt from later days: 96.3% named
(90.5% with their last six gate faces), 99.3% right. On 21 Dec 139 people named
at the gates where 126 were; and the two who had been going in and out on a
stranger's face no longer do.

A name here is one more face for face_marks (people/entrance_ada/<day>.csv:
time, recorder, channel, employee_id, score, margin, stem) -- a camera
day still needs two faces two hours apart (productivity_view). Numbers
cached per day under people/ada_cache/gate_unknown/ (local); days newest
first, 141 before 140-H, so a night cut short keeps the newest.
Prints counts only, never a name.

    python gate_ada.py [day ...]    default: the days after the export
    python gate_ada.py --limit 90   stop starting new days after N minutes
    python gate_ada.py --campus 141 one campus's gate only
    python gate_ada.py <today> --threads 3   by day, from the loop (21 Dec)
"""
import csv
import glob
import io
import os
import re
import sys
import time
from datetime import datetime, timedelta

import numpy as np

import let_pass

BAR = 0.45
GAP = 0.10
ENTRANCE = os.path.join("people", "entrance")
OUT = os.path.join("people", "entrance_ada")
CACHE = os.path.join("people", "ada_cache", "gate_unknown")
NAMES_LOOKED = os.path.join("people", "name_check.csv")   # = name_check.OUT
FIELDS = ["time", "recorder", "channel", "employee_id", "score", "margin",
          "stem"]


def name(vec, ids, refs):
    """(index of the person, score, lead) where AdaFace names the face at
    BAR / GAP, else None -- refs: (n, 512) unit rows. Pure."""
    v = np.asarray(vec, np.float32)
    v = v / (np.linalg.norm(v) + 1e-9)
    s = refs @ v
    if len(s) < 2:
        return None
    o = np.argsort(-s)
    b, g = float(s[o[0]]), float(s[o[0]] - s[o[1]])
    return (int(o[0]), b, g) if b >= BAR and g >= GAP else None


def everybody(ref, walks=None):
    """(codes, unit rows) a face is put to: the references {code: vector}, and
    under "" the people who walk through the gates and are nobody on the list
    -- a guard is then nearest to himself, and named as nobody."""
    ids = sorted(ref)
    refs = np.array([ref[i] for i in ids], np.float32)
    if walks is not None and len(walks.nobody):
        refs = np.concatenate([refs, walks.nobody])
        ids = ids + [""] * len(walks.nobody)
    return ids, refs


def crops(day, prefix=None, known=()):
    """The day's gate rows the live reading left unknown and whose crop is
    kept, or whose numbers are (`known`, the cache's paths): [(row, path)] --
    prefix "cd_" for 141's, "" for 140-H's. (22 Dec: the gate's file and its
    crops go after two weeks, and with them went that day's names: 3 to 5 Dec
    stood empty. The numbers stay, and their names say when and where.)"""
    path = os.path.join(ENTRANCE, day + ".csv")
    if known and not os.path.exists(path):
        rows = ((row_of(p), p) for p in sorted(known))
        return [(r, p) for r, p in rows if r and (
            prefix is None or r["recorder"].startswith("cd_")
            == (prefix == "cd_"))]
    out = []
    try:
        with open(path, newline="", encoding="utf-8") as fh:
            for r in csv.DictReader(fh):
                rec = str(r.get("recorder") or "")
                if prefix is not None and rec.startswith("cd_") \
                        != (prefix == "cd_"):
                    continue
                if r.get("status") == "named" or not r.get("stem"):
                    continue
                p = os.path.join(ENTRANCE, day, r["stem"] + ".jpg")
                if p in known or os.path.exists(p):
                    out.append((r, p))
    except (OSError, csv.Error):
        pass
    return out


def row_of(crop):
    """The gate's row of a kept face, from its crop's name
    ("102502-2_ch06_unknown.jpg"); None where it says no time or camera."""
    from entrance_watch import CAMERAS
    stem = os.path.basename(crop)[:-4]
    m = re.match(r"(\d\d)(\d\d)(\d\d)(?:-\d+)?_ch(\d+)_", stem)
    rec = {ch: r for r, ch in CAMERAS}.get(int(m.group(4))) if m else None
    return {"time": ":".join(m.groups()[:3]), "recorder": rec,
            "channel": str(int(m.group(4))), "status": "unknown",
            "stem": stem} if rec else None


def _load(day):
    p = os.path.join(CACHE, day + ".npz")
    if not os.path.exists(p):
        return {}, set()
    z = np.load(p, allow_pickle=False)
    got = {str(a): b for a, b in zip(z["keys"], z["vecs"])}
    return got, {str(x) for x in z["none"]} if "none" in z.files else set()


def _save(day, got, none):
    os.makedirs(CACHE, exist_ok=True)
    np.savez(os.path.join(CACHE, day + ".npz"), keys=np.array(list(got)),
             vecs=np.array(list(got.values()), np.float32) if got
             else np.zeros((0, 512), np.float32),
             none=np.array(sorted(none)))


def run_day(day, emb, ids, refs, roster, prefix=None):
    """Read one day's unknown gate faces again; rewrites OUT/<day>.csv with
    every name found (both campuses' rows kept). Returns (faces read,
    named)."""
    got, none = _load(day)
    rows = crops(day, known=got)
    todo = [p for r, p in rows if p not in got and p not in none and (
        prefix is None or str(r.get("recorder") or "").startswith("cd_")
        == (prefix == "cd_"))]
    if todo:
        new = emb.embed(todo, 2.0, log="gate %s" % day)
        got.update(new)
        none |= set(todo) - set(new)          # no face found: not again
        _save(day, got, none)
    named = []
    for r, p in rows:
        if p not in got:
            continue
        hit = name(got[p], ids, refs)
        if hit is None or ids[hit[0]] not in roster:
            continue
        named.append({"time": r.get("time", ""),
                      "recorder": r.get("recorder", ""),
                      "channel": r.get("channel", ""),
                      "employee_id": roster[ids[hit[0]]],
                      "score": "%.3f" % hit[1], "margin": "%.3f" % hit[2],
                      "stem": r.get("stem", "")})
    write(os.path.join(OUT, day + ".csv"),
          sorted(named, key=lambda x: x["time"]))
    return len(got), len(named)


def write(path, rows):
    """The day's names -- left alone where nothing changed: a past day's board
    is worked out again when its files are written (progress_track._made_of),
    and the night writes every day since the export."""
    text = io.StringIO(newline="")
    w = csv.DictWriter(text, FIELDS)
    w.writeheader()
    w.writerows(rows)
    new = text.getvalue().encode("utf-8")
    try:
        with open(path, "rb") as fh:
            if fh.read() == new:
                return False
    except OSError:
        os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "wb") as fh:
        fh.write(new)
    return True


def default_days(today=None):
    """The days after the machines' export up to today, newest first."""
    import attendance
    try:
        last = max(attendance.days("140-H") or ["2026-12-02"])
    except Exception:                                       # noqa: BLE001
        let_pass.note()
        last = "2026-12-02"
    today = today or datetime.now().strftime("%Y-%m-%d")
    d = datetime.strptime(last, "%Y-%m-%d") + timedelta(days=1)
    out = []
    while d.strftime("%Y-%m-%d") <= today:
        out.append(d.strftime("%Y-%m-%d"))
        d += timedelta(days=1)
    return out[::-1]


PICS_UNTIL = "22:30"         # the night's own reading starts at 23:30
CHECK_EVERY = 2 * 3600       # s between looks at every name, by day


def desks_too(days, now=None, clock=time.time):
    """By day, after the gate's faces: who sits at the desks, as they come
    in (22 Dec, Shamroze: "jaise jaise log aayen milate jao"). Today's desk
    pictures are read, each desk's day named by its faces (seat_days), and
    every couple of hours every name is put to its desk's faces (name_check).
    One failing never stops the next. Returns what ran, for the tests."""
    now = now or datetime.now()

    def pics():
        import desk_ada
        desk_ada.embed_desk_pictures()

    def seats():
        import seat_days
        seat_days.run(days)

    def names():
        import name_check
        name_check.run()
    steps = [("the desks' pictures", pics)] \
        if now.strftime("%H:%M") < PICS_UNTIL else []
    steps.append(("whose desk today", seats))
    try:
        due = clock() - os.path.getmtime(NAMES_LOOKED) >= CHECK_EVERY
    except OSError:
        due = True
    if due:
        steps.append(("every name", names))
    ran = []
    for what, step in steps:
        try:
            step()
            ran.append(what)
        except Exception as e:                              # noqa: BLE001
            print("%s: not this time (%s)" % (what, type(e).__name__))
    return ran


def main(argv):
    import desk_ada
    import desks_data
    import gate_groups
    limit = None
    if "--limit" in argv:
        i = argv.index("--limit")
        limit = float(argv[i + 1]) * 60.0
        argv = argv[:i] + argv[i + 2:]
    threads = None
    if "--threads" in argv:
        i = argv.index("--threads")
        threads = max(1, int(argv[i + 1]))
        argv = argv[:i] + argv[i + 2:]
    seats = "--seats" in argv     # by day: then whose desk each is today
    argv = [a for a in argv if a != "--seats"]
    prefixes = ("cd_", "")
    if "--campus" in argv:
        i = argv.index("--campus")
        prefixes = ("cd_",) if argv[i + 1].startswith("141") else ("",)
        argv = argv[:i] + argv[i + 2:]
    days = [a for a in argv if a[:2] == "20"] or default_days()
    roster = {desk_ada.k(r["employee_id"]): r["employee_id"]
              for r in desks_data.load_roster()}
    ids, refs = everybody(desk_ada.references(), gate_groups.load())
    emb = desk_ada.Embedder(threads=threads or 8, ov_threads=threads)
    t0 = time.time()
    # 141 first (its live reading names least), then 140-H; newest first
    for prefix in prefixes:
        for day in sorted(days, reverse=True):
            if limit is not None and time.time() - t0 > limit:
                print("time limit: the rest next night")
                return
            n, k = run_day(day, emb, ids, refs, roster, prefix)
            print("%s %s: faces read %d, named %d (both campuses)"
                  % (day, "141" if prefix else "140-H", n, k))
    if seats:
        del emb
        desks_too(days)
    print("done")


if __name__ == "__main__":
    main(sys.argv[1:])
