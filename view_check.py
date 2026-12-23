"""Does every camera still give a picture, and still of the same place?

23 Dec, 16:30, found by looking at the rooms' own pictures:

* 141-D Squat Wolf Room 2's camera was unplugged (nobody seen by it after
  the evening of the 18th). Its recorder goes on answering, with its maker's
  name on black, and nobody stands on a black card: the room read "empty".
* 141's 2nd floor: two cameras changed places on the recorder that same
  weekend. Whoever walked down the corridor was counted in Room 24, and
  whoever sat in Room 24 was counted in the corridor.
* Room 27's (17 Dec) and Marketing's (21 Dec) had been moved for days and
  weeks before anybody saw it.

So:

no_picture(frame)   the recorder's card, a black "no signal", or the grey of
                    a picture that was never decoded: nearly all of it one
                    flat value. room_loop.fetch gives such a camera as not
                    read, never as an empty room. Of 15,871 pictures kept over
                    three days, day and night, the darkest real one is 54% one
                    value; the five that were no picture 75 to 99.7%.
keep(key, frame)    from the loop: four times a day a small grey picture of
                    each camera, frames/views/<day>/<slot>/ (this machine
                    only, git-ignored, DAYS days). A room in its private hours
                    is never opened, so never kept.
scan(day)           a night job, seconds: each camera's day against the days
                    before at the same hour, by the edges in the picture
                    (light, people and colour change; walls and doors do
                    not). "swapped": it shows what another camera of the
                    recorder showed. "moved": it shows what it never showed.
                    "blind": no picture all day. -> views.json, and for each
                    a picture, then | now, frames/views/changed/, to look at
                    by eye. The AI Facility Manager lists them.

A view that changed makes everything drawn on it wrong: ignore zones, desks,
AC boxes. After one: rooms.yaml's channels, then its zones, then the desks.

    python view_check.py [YYYY-MM-DD]        # default: today
"""
import glob
import json
import os
import shutil
import sys
from datetime import datetime, timedelta

import cv2
import numpy as np

KEEP = os.path.join("frames", "views")
OUT = "views.json"
SLOTS = (5, 11, 15, 20)     # the hours a picture is kept in (from .. to +3)
DAYS = 8
SIZE = (240, 135)
FLAT = 0.70                 # no_picture: this much of it one value
SAME = 0.45                 # two pictures of one place are at least this like
OTHER = 0.30                # and of two places at most this, nearly always
LEAD = 0.20                 # another camera's view, better than its own by
TOLD_DAYS = 14              # how long a change stays on the list

_kept = set()               # what this run of the loop has kept already


def no_picture(frame, flat=FLAT):
    """Is this frame no picture at all? (the recorder's card, black, grey)"""
    if frame is None or not hasattr(frame, "shape") or frame.size == 0:
        return True
    step = max(1, min(frame.shape[:2]) // 135)
    g = frame[::step, ::step]
    if g.ndim == 3:                     # blue, green, red -> grey
        g = np.rint(g[..., :3] @ np.array([0.114, 0.587, 0.299]))
    g = g.astype(np.int16)
    return bool((np.abs(g - np.median(g)) <= 2).mean() >= flat)


def slot(now):
    """The slot this hour is in, or None: 05-08, 11-14, 15-18, 20-23."""
    for s in SLOTS:
        if s <= now.hour < s + 3:
            return s
    return None


def name_of(key):
    return "%s_ch%02d" % (key[0], int(key[1]))


def key_of(name):
    rec, ch = name.rsplit("_ch", 1)
    return rec, int(ch)


def keep(key, frame, now=None, folder=None):
    """One small grey picture a slot of this camera; an empty ".none" (frame
    None) where its recorder answered with no picture -- not where nothing
    answered at all. Never raises: a pass must not stop for it."""
    try:
        now = now or datetime.now()
        s = slot(now)
        if s is None:
            return None
        day = now.strftime("%Y-%m-%d")
        folder = folder or KEEP
        done = (folder, day, s, name_of(key), frame is None)
        if done in _kept:
            return None
        where = os.path.join(folder, day, "%02d" % s)
        os.makedirs(where, exist_ok=True)
        base = os.path.join(where, name_of(key))
        if frame is None:
            if not os.path.exists(base + ".jpg"):
                open(base + ".none", "w").close()
        else:
            g = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY) \
                if frame.ndim == 3 else frame
            g = cv2.resize(g, SIZE, interpolation=cv2.INTER_AREA)
            cv2.imwrite(base + ".jpg", g, [cv2.IMWRITE_JPEG_QUALITY, 85])
            if os.path.exists(base + ".none"):
                os.remove(base + ".none")       # it was only one bad look
        if len(_kept) > 5000:
            _kept.clear()
        _kept.add(done)
        return base
    except Exception:                                       # noqa: BLE001
        try:
            import let_pass
            let_pass.note()
        except Exception:                                   # noqa: BLE001
            pass
        return None


def edges(picture):
    """What stays of a view when the light and the people change: where its
    edges are, evened out, without the clock and the camera's name."""
    g = cv2.resize(picture, (240, 135), interpolation=cv2.INTER_AREA)
    g = cv2.createCLAHE(3.0, (4, 4)).apply(g).astype(np.float32)
    x = cv2.Sobel(g, cv2.CV_32F, 1, 0)
    y = cv2.Sobel(g, cv2.CV_32F, 0, 1)
    m = np.sqrt(x * x + y * y)
    m = np.minimum(m, np.percentile(m, 95))
    m[:14] = 0
    m[-14:] = 0
    m = cv2.GaussianBlur(m, (0, 0), 1.4)
    return cv2.resize(m, (160, 90), interpolation=cv2.INTER_AREA)


def like(a, b):
    """How alike two views' edges are, -1 to 1, a small shift forgiven."""
    if float(a.std()) < 1e-3 or float(b.std()) < 1e-3:
        return 0.0
    return float(cv2.matchTemplate(a, b[9:-9, 12:-12],
                                   cv2.TM_CCOEFF_NORMED).max())


def judge(today, before, others=None):
    """What one camera's day says.

    today: {slot: edges, or None for no picture}; before: {slot: [edges of
    the days before]}; others: {camera: before} of the same recorder.
    -> {"kind": "" / "blind" / "swapped" / "moved" / "new", "own", "with",
    "other"}. "swapped" needs half the slots, two at least, and a clear lead;
    "moved" every slot, and days before that were alike among themselves."""
    out = {"kind": "", "own": None, "with": None, "other": None}
    if not today:
        return out
    seen = {s: e for s, e in today.items() if e is not None}
    if not seen:
        out["kind"] = "blind"
        return out
    own = {s: max(like(e, b) for b in before[s])
           for s, e in seen.items() if before.get(s)}
    if len(own) < min(2, len(seen)) or not own:
        out["kind"] = "new"
        return out
    out["own"] = round(float(np.median(list(own.values()))), 2)
    if out["own"] >= SAME:
        return out
    best = (0.0, None)
    for cam, theirs in (others or {}).items():
        got = {s: max(like(seen[s], b) for b in theirs[s])
               for s in own if theirs.get(s)}
        won = [s for s, v in got.items()
               if v >= SAME and v >= own[s] + LEAD]
        if len(won) >= 2 and 2 * len(won) >= len(own):
            v = float(np.median([got[s] for s in won]))
            best = max(best, (v, cam), key=lambda x: x[0])
    if best[1] is not None:
        out.update(kind="swapped", other=round(best[0], 2))
        out["with"] = best[1]
        return out
    among = [like(a, b) for s in own
             for i, a in enumerate(before[s]) for b in before[s][i + 1:]]
    if (len(own) >= 2 and max(own.values()) < OTHER
            and among and float(np.median(among)) >= SAME):
        out["kind"] = "moved"
    return out


def read(day, folder=None):
    """{camera: {slot: edges or None}} of one day's kept pictures."""
    out = {}
    for f in glob.glob(os.path.join(folder or KEEP, day, "*", "*.*")):
        name, ext = os.path.splitext(os.path.basename(f))
        s = os.path.basename(os.path.dirname(f))
        if not s.isdigit() or "_ch" not in name:
            continue
        if ext == ".none":
            out.setdefault(key_of(name), {}).setdefault(int(s), None)
        elif ext == ".jpg":
            g = cv2.imread(f, cv2.IMREAD_GRAYSCALE)
            if g is not None:
                out.setdefault(key_of(name), {})[int(s)] = edges(g)
    return out


def days_before(day, folder=None):
    folder = folder or KEEP
    if not os.path.isdir(folder):
        return []
    return sorted(d for d in os.listdir(folder)
                  if len(d) == 10 and d[:2] == "20" and d < day)[-DAYS:]


def scan(day, folder=None):
    """{camera: judge(...)} for each camera with a picture that day."""
    today = read(day, folder)
    before = {}
    for d in days_before(day, folder):
        for cam, slots in read(d, folder).items():
            for s, e in slots.items():
                if e is not None:
                    before.setdefault(cam, {}).setdefault(s, []).append(e)
    return {cam: judge(slots, before.get(cam, {}),
                       {c: b for c, b in before.items()
                        if c != cam and c[0] == cam[0]})
            for cam, slots in today.items()}


def pair(cam, day, folder=None):
    """then | now of a camera that changed, to look at by eye."""
    folder = folder or KEEP
    now = sorted(glob.glob(os.path.join(folder, day, "*",
                                        name_of(cam) + ".jpg")))
    for f in now[len(now) // 2:]:
        s = os.path.basename(os.path.dirname(f))
        for d in reversed(days_before(day, folder)):
            then = os.path.join(folder, d, s, name_of(cam) + ".jpg")
            if os.path.exists(then):
                a, b = cv2.imread(then), cv2.imread(f)
                os.makedirs(os.path.join(folder, "changed"), exist_ok=True)
                out = os.path.join(folder, "changed",
                                   "%s_%s.jpg" % (day, name_of(cam)))
                cv2.imwrite(out, np.hstack([a, b]))
                return out
    return None


def merge(old, found, rooms, day):
    """views.json's list: what is new today, and what was said lately and
    still stands -- a blind camera until it gives a picture, a changed view
    for TOLD_DAYS or until rooms.yaml gives that camera to another room."""
    first = (datetime.strptime(day, "%Y-%m-%d")
             - timedelta(days=TOLD_DAYS)).strftime("%Y-%m-%d")
    out = []
    for cam, j in sorted(found.items()):
        if j["kind"] in ("blind", "swapped", "moved") and cam in rooms:
            row = {"camera": "%s.%d" % cam, "room": rooms[cam], "day": day,
                   "kind": j["kind"], "own": j["own"], "other": j["other"],
                   "with": "%s.%d" % j["with"] if j["with"] else None,
                   "with_room": rooms.get(j["with"]) if j["with"] else None}
            out.append(row)
    new = {r["camera"]: r for r in out}
    for r in old or []:
        rec, ch = r["camera"].rsplit(".", 1)
        cam = (rec, int(ch))
        if rooms.get(cam) != r["room"] or r["day"] < first:
            continue
        if r["camera"] in new:
            if r["kind"] == new[r["camera"]]["kind"]:
                new[r["camera"]]["day"] = r["day"]      # since then
            continue
        if r["kind"] == "blind" and found.get(cam, {}).get("kind") != "blind" \
                and cam in found:
            continue                    # it gives a picture again
        out.append(r)
    return sorted(out, key=lambda r: (r["day"], r["camera"]))


def load(path=OUT):
    try:
        with open(path, encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return None


def tidy(day, folder=None):
    """Days older than DAYS go."""
    folder = folder or KEEP
    if not os.path.isdir(folder):
        return
    stay = set(days_before(day, folder)) | {day}
    for d in os.listdir(folder):
        if len(d) == 10 and d[:2] == "20" and d < day and d not in stay:
            shutil.rmtree(os.path.join(folder, d), ignore_errors=True)


def main():
    day = sys.argv[1] if len(sys.argv) > 1 else \
        datetime.now().strftime("%Y-%m-%d")
    from room_loop import load_rooms
    _, rooms = load_rooms("rooms.yaml", None, None)
    where = {}
    for r in rooms:
        for k in r.cameras:
            where.setdefault((k[0], int(k[1])), r.name)
    found = scan(day)
    if not found:
        sys.exit("no pictures kept on %s" % day)
    rows = merge((load() or {}).get("changes"), found, where, day)
    tmp = OUT + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump({"day": day, "cameras": len(found), "changes": rows}, fh,
                  indent=1)
    os.replace(tmp, OUT)
    kinds = [j["kind"] for j in found.values()]
    print("%s: %d cameras, %d as they were, %d with too few days to say"
          % (day, len(found), kinds.count(""), kinds.count("new")))
    for r in rows:
        p = pair(key_of(r["camera"].replace(".", "_ch")), day) \
            if r["kind"] != "blind" else None
        print("  %s %s (%s) since %s%s%s" % (
            r["kind"].upper(), r["camera"], r["room"], r["day"],
            ", shows what %s (%s) showed" % (r["with"], r["with_room"])
            if r["with"] else "", "  " + p if p else ""))
    tidy(day)


if __name__ == "__main__":
    main()
