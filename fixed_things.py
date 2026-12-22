"""Things the detector takes for people, found by themselves.

    python fixed_things.py            learn from the last days' seat notes
    python fixed_things.py --show     what is known now

22 Dec, looking for why Admin Room was "in use" with nobody in it: a fire
extinguisher on the wall, scored 0.3 to 0.6 as a person, now and then, for
weeks -- and a named desk had grown round it. The same day's notes held the
digits of five cameras' own clocks, a snooker table's legs, a waste bin (130
times in eleven days) and leaves at a window. Each one keeps an empty room
"occupied", and an AC running for nobody out of the alert.

What gives a thing away is that it never moves: its box comes back to the
same pixels day after day. Nobody sits that still for a week. So a spot is a
thing when

  * the same box came on LEAST_DAYS different days, at LEAST_HOURS different
    hours, its place holding to a few hundredths of its own size;
  * its usual score is low (a person at a desk scores 0.7 to 0.9); and
  * hardly any other box was ever seen there: where somebody does sit, their
    boxes differ, and the spot is left alone (an empty office chair).

And only that very box is left out afterwards (`drop`): all four sides the
same, no surer than the thing ever was. An `ignore:` zone hides whoever
stands in it; this hides nobody who stands in front of the thing.

`things.json` (this machine only) is read by room_loop.detect, so the loop,
verify_live and check_room agree. A thing not met for KEEP days (taken away,
or the camera moved) is forgotten. Numbers only: no picture, nobody's place.
"""

import datetime as dt
import json
import os
import sys

import let_pass

FILE = "things.json"
SEEN = "things_seen.json"            # {id: last day it was left out}
DAYS = 12                            # days of notes learnt from
KEEP = 12                            # days a thing is remembered unseen
LEAST_DAYS, LEAST_HOURS, LEAST_BOXES = 5, 4, 8
SCORE = 0.55                         # its usual score, at most
CENTRE, SIZE = 0.06, 0.12            # the same box: shares of its own size
FLOOR = 1.5                          # ... or this many pixels
OTHERS = 0.50                        # another box is "there" from this IoU
ALONE = 0.70                         # the thing's share of the boxes there
SAME = 0.80                          # left out: IoU with the thing, at least
SURER = 0.05                         # ... and at most this over its best score

_known = {"at": None, "by": {}}
_seen = {}


def iou(a, b):
    ix = max(0.0, min(a[2], b[2]) - max(a[0], b[0]))
    iy = max(0.0, min(a[3], b[3]) - max(a[1], b[1]))
    both = ix * iy
    if both <= 0:
        return 0.0
    return both / ((a[2] - a[0]) * (a[3] - a[1])
                   + (b[2] - b[0]) * (b[3] - b[1]) - both)


def spots(notes):
    """The things among these notes (a frame of day, time or at, recorder,
    channel, cx, cy, w, h, score, frame_w, frame_h): [{recorder, channel,
    room, box (shares of the picture), days, hours, boxes, score, best,
    last}]. Pure."""
    import numpy as np
    out = []
    if notes is None or not len(notes):
        return out
    for (rec, ch, fw, fh), g in notes.groupby(
            ["recorder", "channel", "frame_w", "frame_h"]):
        g = g.reset_index(drop=True)
        x = g[["cx", "cy", "w", "h"]].to_numpy(float)
        if len(x) < LEAST_BOXES or not (x[:, 2:] > 0).all():
            continue
        day, hour = g["day"].to_numpy(), g["at"].dt.hour.to_numpy()
        score = g["score"].to_numpy(float)
        tol = np.maximum(FLOOR, np.c_[x[:, 2] * CENTRE, x[:, 3] * CENTRE,
                                      x[:, 2] * SIZE, x[:, 3] * SIZE])
        # only low boxes can be the middle of a thing
        low = np.flatnonzero(score <= SCORE + 0.1)
        found = []
        for i in low:
            same = np.flatnonzero((np.abs(x - x[i]) <= tol[i]).all(axis=1))
            if len(same) >= LEAST_BOXES \
                    and len(set(day[same])) >= LEAST_DAYS:
                found.append((len(same), i, same))
        used = np.zeros(len(x), bool)
        for _, i, same in sorted(found, key=lambda t: (-t[0], t[1])):
            same = same[~used[same]]
            if len(same) < LEAST_BOXES or len(set(day[same])) < LEAST_DAYS \
                    or len(set(hour[same])) < LEAST_HOURS \
                    or float(np.median(score[same])) > SCORE:
                continue
            cx, cy, w, h = np.median(x[same], axis=0)
            box = (cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2)
            ix = np.minimum(x[:, 0] + x[:, 2] / 2, box[2]) \
                - np.maximum(x[:, 0] - x[:, 2] / 2, box[0])
            iy = np.minimum(x[:, 1] + x[:, 3] / 2, box[3]) \
                - np.maximum(x[:, 1] - x[:, 3] / 2, box[1])
            both = np.clip(ix, 0, None) * np.clip(iy, 0, None)
            there = both / (x[:, 2] * x[:, 3] + w * h - both) >= OTHERS
            if len(same) < ALONE * int(there.sum()):
                continue                    # somebody sits or stands there
            used |= there
            out.append({
                "recorder": rec, "channel": int(ch),
                "room": str(g["room"].iloc[0]) if "room" in g else "",
                "box": [round(float(box[0] / fw), 4),
                        round(float(box[1] / fh), 4),
                        round(float(box[2] / fw), 4),
                        round(float(box[3] / fh), 4)],
                "days": len(set(day[same])),
                "hours": len(set(hour[same])), "boxes": int(len(same)),
                "score": round(float(np.median(score[same])), 2),
                "best": round(float(score[same].max()), 2),
                "last": str(max(day[same]))})
    return out


def merged(old, new, seen, today, keep=KEEP):
    """The known things after a night: the old ones still met within `keep`
    days, and the new ones that are not among them. Pure."""
    first = (dt.datetime.strptime(today, "%Y-%m-%d")
             - dt.timedelta(days=keep)).strftime("%Y-%m-%d")
    out = []
    for t in list(old) + list(new):
        t = dict(t, last=max(str(t.get("last") or ""),
                             str(seen.get(name(t)) or "")))
        if t["last"] < first:
            continue
        twin = next((q for q in out if q["recorder"] == t["recorder"]
                     and q["channel"] == t["channel"]
                     and iou(q["box"], t["box"]) >= 0.6), None)
        if twin is None:
            out.append(t)
        else:
            twin["last"] = max(twin["last"], t["last"])
            twin["best"] = max(twin["best"], t["best"])
    return out


def name(t):
    return "%s.%d@%s" % (t["recorder"], int(t["channel"]),
                         "_".join("%.4f" % v for v in t["box"]))


def _read(path, empty):
    try:
        with open(path, encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return empty


def _write(path, data):
    with open(path + ".tmp", "w", encoding="utf-8") as fh:
        json.dump(data, fh, indent=1)
    os.replace(path + ".tmp", path)


def known(path=None):
    """{(recorder, channel): [thing]}, read again when the file changes."""
    path = path or FILE
    try:
        s = os.stat(path)
        at = (path, s.st_mtime_ns, s.st_size)
    except OSError:
        return {}
    if _known["at"] != at:
        by = {}
        for t in _read(path, []):
            by.setdefault((t["recorder"], int(t["channel"])), []).append(t)
        _known.update(at=at, by=by)
    return _known["by"]


def is_thing(box, shape, things):
    """The thing this box ([x1, y1, x2, y2, score]) is, or None. shape: the
    picture's (height, width). Pure."""
    h, w = float(shape[0]), float(shape[1])
    b = (box[0] / w, box[1] / h, box[2] / w, box[3] / h)
    for t in things:
        if float(box[4]) <= t["best"] + SURER and iou(b, t["box"]) >= SAME:
            return t
    return None


def drop(boxes, shape, key, path=None, today=None):
    """The boxes without the camera's known things. It can never stop a
    pass: anything wrong, and the boxes come back as they were."""
    try:
        things = known(path).get((key[0], int(key[1])))
        if not things or not len(boxes):
            return boxes
        out, met = [], []
        for b in boxes:
            t = is_thing(b, shape, things)
            if t is None:
                out.append(b)
            else:
                met.append(name(t))
        if met:
            _met(met, today or dt.date.today().isoformat())
        return out
    except Exception:                                       # noqa: BLE001
        let_pass.note()
        return boxes


def _met(names, today, path=None):
    """Remember the day a thing was last left out; once a day each."""
    new = [n for n in names if _seen.get(n) != today]
    if not new:
        return
    data = _read(path or SEEN, {})
    for n in new:
        _seen[n] = data[n] = today
    _write(path or SEEN, data)


def learn(days=DAYS, today=None):
    """Tonight's things.json. Returns (all known now, the new ones)."""
    import pandas as pd
    import progress_data as pdx
    today = today or dt.date.today().isoformat()
    d0 = dt.datetime.strptime(today, "%Y-%m-%d")
    got = []
    for k in range(days, -1, -1):
        d = (d0 - dt.timedelta(days=k)).strftime("%Y-%m-%d")
        n = pdx.notes(d)
        if n is not None and len(n):
            got.append(n.assign(day=d))
    new = spots(pd.concat(got, ignore_index=True)) if got else []
    old, seen = _read(FILE, []), _read(SEEN, {})
    all_ = merged(old, new, seen, today)
    was = {name(t) for t in old}
    _write(FILE, all_)
    _write(SEEN, {n: d for n, d in seen.items()
                  if n in {name(t) for t in all_}})
    return all_, [t for t in all_ if name(t) not in was]


def main(argv):
    if "--show" in argv:
        all_, new = _read(FILE, []), []
    else:
        all_, new = learn()
    print("things taken for people: %d known, %d new" % (len(all_), len(new)))
    for t in sorted(all_, key=lambda t: -t["boxes"]):
        print("  %-8s ch%-2d %-26s %3d boxes on %2d days, score %.2f (best "
              "%.2f), last %s%s" % (
                  t["recorder"], t["channel"], t["room"][:26], t["boxes"],
                  t["days"], t["score"], t["best"], t["last"],
                  "  NEW" if t in new else ""))


if __name__ == "__main__":
    main(sys.argv[1:])
