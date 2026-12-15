"""People and desks where the cameras see them, on 140-H's plan.

Shamroze, 30 Nov 2026 ("Haan, karo", to: join each camera to the plan so
the people stand at their real seats). He is on his phone, so nothing is
clicked: each camera is joined to the plan from what twin_depth.py found
in its own picture of the empty room -- the floor (up, the camera's
height), the room's axes -- and the same fitting into the room's rect the
3D photo is drawn with. That is one homography a camera: the floor in the
picture (x / width, y / height) to the plan's metres.

    twin_cameras.yaml   one line a camera: its room, that 3x3, how sure
                        (numbers only -- in git; `source: depth`, or
                        `clicks` once a camera is corrected by hand)

The people: the loop's seat notes (seats/<day>.csv, this laptop only),
each counted person's box; the point under their feet goes through their
camera's homography. The desks: progress/desks.csv's regular seats the
same way. Anonymous numbers; no picture, no name, no face. Rough while
the plan is drawn from the cameras: a person lands in the right part of
the right room, not on the exact tile.

    python twin_seats.py calibrate      # twin_cameras.yaml from frames/twin
"""
import csv
import json
import os
import sys
from datetime import datetime, timedelta, timezone

import numpy as np
import yaml

import twin_look

CAMERAS = "twin_cameras.yaml"
PKT = timezone(timedelta(hours=5))
SLACK = 1.0          # m a mapped point may fall outside its room and be kept
INSET = 0.3          # m inside the walls a kept point is drawn


# ----------------------------------------------------------- calibrations
def calibrations(folder=twin_look.OUT):
    """{"rec.ch": {room, h (picture -> the cloud's metres), box (cm), ok}}
    from twin_depth's files (this laptop)."""
    out = {}
    for name in sorted(os.listdir(folder)) if os.path.isdir(folder) else []:
        if not name.endswith(".npz"):
            continue
        try:
            z = np.load(os.path.join(folder, name), allow_pickle=False)
            meta = json.loads(str(z["meta"]))
            cm = twin_look._cm(z["pts"])
        except (OSError, ValueError, KeyError):
            continue
        if not meta.get("floor_h") or not len(cm):
            continue
        lo, hi = cm.min(0), cm.max(0)
        # in front of the camera where the floor is seen (the lower middle
        # of the picture), whatever sign it was found with
        out[meta.get("camera")] = {
            "room": meta.get("room"),
            "h": twin_look.upright(meta["floor_h"], (0.5, 0.85)).tolist(),
            "box": [int(lo[0]), int(lo[1]), int(hi[0]), int(hi[1])],
            "ok": bool(meta.get("ok"))}
    return out


def plan_maps(cals, plan):
    """{"rec.ch": {room, h: picture -> plan metres, ok}}: each camera's
    floor through the fit of its cloud into its room's rect."""
    rects = {r.get("name"): r.get("rect") for r in plan.get("rooms") or []}
    out = {}
    for cam, c in cals.items():
        rect = rects.get(c["room"])
        if not rect:
            continue
        A, _ = twin_look.fit(c["box"], rect)
        H = twin_look.upright(A @ np.asarray(c["h"], np.float64), (0.5, 0.85))
        out[cam] = {"room": c["room"], "ok": c["ok"],
                    "h": [[round(float(v), 6) for v in row] for row in H]}
    return out


def dump(maps):
    lines = [
        "# Each 140-H camera joined to the plan (twin_seats.py): the 3x3 h",
        "# takes a point of its picture (x / width, y / height) on the floor",
        "# to twin_plan.yaml's metres. source: depth = from twin_depth's floor",
        "# and the 3D photo's fit (rough while the plan is drawn from the",
        "# cameras); clicks = corrected by hand. ok: false = the floor was not",
        "# found and a ceiling camera's usual pose was taken. Numbers only.",
        "cameras:"]
    for cam in sorted(maps):
        m = maps[cam]
        lines.append("  %s: {room: %s, source: %s, ok: %s, %sh: %s}" % (
            cam, json.dumps(m["room"]), m.get("source", "depth"),
            "true" if m["ok"] else "false",
            "k1: %s, " % m["k1"] if m.get("k1") else "", json.dumps(m["h"])))
    return "\n".join(lines) + "\n"


def load(path=CAMERAS):
    try:
        with open(path, encoding="utf-8") as fh:
            return (yaml.safe_load(fh) or {}).get("cameras") or {}
    except OSError:
        return {}


# ------------------------------------------------------------ the people
def last_pass(path, now=None, most_min=30):
    """{"rec.ch": [rows]} of each camera's latest pass in a seat-notes file
    (seats/<day>.csv), if it is at most `most_min` minutes old."""
    now = now or datetime.now(PKT)
    by = {}
    try:
        with open(path, encoding="utf-8") as fh:
            for row in csv.DictReader(fh):
                key = "%s.%s" % (row.get("recorder"), row.get("channel"))
                by.setdefault(key, []).append(row)
    except OSError:
        return {}
    day = os.path.splitext(os.path.basename(path))[0]
    out = {}
    for key, rows in by.items():
        t = max(r["time"] for r in rows)
        try:
            when = datetime.strptime("%s %s" % (day, t), "%Y-%m-%d %H:%M:%S") \
                .replace(tzinfo=PKT)
        except ValueError:
            continue
        if now - when > timedelta(minutes=most_min) or when > now + \
                timedelta(minutes=5):
            continue
        out[key] = [r for r in rows if r["time"] == t]
    return out


def _inside(p, rect, slack):
    x, y, w, d = (float(v) for v in rect)
    return x - slack <= p[0] <= x + w + slack and y - slack <= p[1] <= y + d + slack


def _clamp(p, rect, inset=INSET):
    x, y, w, d = (float(v) for v in rect)
    i = min(inset, w / 3.0, d / 3.0)
    return [round(min(max(p[0], x + i), x + w - i), 2),
            round(min(max(p[1], y + i), y + d - i), 2)]


def undistort(points, k1, shape=(1920, 1080), hfov=100.0):
    """Picture points (x / width, y / height) as the pinhole camera the
    homography assumes would see them: the wide lens's barrel taken out
    (lens.py; the division model, k1 < 0, in the pinhole's units)."""
    w, h = shape
    f = (w / 2.0) / np.tan(np.radians(hfov / 2.0))
    p = np.asarray(points, np.float64).reshape(-1, 2)
    x, y = (p[:, 0] * w - w / 2.0) / f, (p[:, 1] * h - h / 2.0) / f
    s = np.maximum(0.25, 1.0 + float(k1) * (x * x + y * y))
    return np.stack([(x / s * f + w / 2.0) / w, (y / s * f + h / 2.0) / h], -1)


def place(points, cam, maps, rects, slack=SLACK):
    """Picture points (x / width, y / height) of camera `cam` on the plan:
    those that land in (or just outside) its room, held inside its walls.
    15 Dec: a camera with a measured lens (k1, lens.py) is straightened first."""
    m = maps.get(cam)
    if not m or m["room"] not in rects or not len(points):
        return []
    if m.get("k1"):
        points = undistort(points, m["k1"])
    out = []
    for p in twin_look.apply(m["h"], points):
        if np.isnan(p).any() or not _inside(p, rects[m["room"]], slack):
            continue
        out.append(_clamp(p, rects[m["room"]]))
    return out


def positions(passes, maps, plan):
    """{room: [[x, y], ...]}: the people of each camera's latest pass at the
    point under their feet -- cameras whose floor was found first."""
    rects = {r.get("name"): r.get("rect") for r in plan.get("rooms") or []}
    out = {}
    for cam in sorted(passes, key=lambda c: (not (maps.get(c) or {}).get("ok"), c)):
        pts = []
        for r in passes[cam]:
            try:
                fw, fh = float(r["frame_w"]), float(r["frame_h"])
                pts.append(((float(r["cx"])) / fw,
                            (float(r["cy"]) + float(r["h"]) / 2.0) / fh))
            except (KeyError, ValueError, ZeroDivisionError):
                continue
        got = place(pts, cam, maps, rects)
        if got:
            out.setdefault(maps[cam]["room"], []).extend(got)
    return out


def desk_positions(maps, plan, desks_csv="progress/desks.csv",
                   seats_csv=None):
    """{room: [[x, y], ...]} of the desks the cameras find (progress/
    desks.csv: the sitter's middle, in pixels), each moved down to the floor
    by half a sitter's usual height on that camera (seat notes)."""
    rects = {r.get("name"): r.get("rect") for r in plan.get("rooms") or []}
    sizes = {}
    if seats_csv:
        try:
            with open(seats_csv, encoding="utf-8") as fh:
                for r in csv.DictReader(fh):
                    k = "%s.%s" % (r["recorder"], r["channel"])
                    s = sizes.setdefault(k, [float(r["frame_w"]),
                                             float(r["frame_h"]), []])
                    s[2].append(float(r["h"]))
        except (OSError, KeyError, ValueError):
            pass
    by = {}
    try:
        with open(desks_csv, encoding="utf-8") as fh:
            seen = set()
            for r in csv.DictReader(fh):
                if r.get("code") in seen:
                    continue
                seen.add(r.get("code"))
                k = "%s.%s" % (r["recorder"], r["channel"])
                if k not in maps or k not in sizes:
                    continue
                fw, fh_, hs = sizes[k]
                half = float(np.median(hs)) / 2.0 if hs else 0.0
                by.setdefault(k, []).append(
                    (float(r["x"]) / fw, (float(r["y"]) + half) / fh_))
    except (OSError, KeyError, ValueError):
        return {}
    out = {}
    for k, pts in by.items():
        got = place(pts, k, maps, rects)
        if got:
            out.setdefault(maps[k]["room"], []).extend(got)
    return out


def main(argv):
    if len(argv) < 2 or argv[1] != "calibrate":
        print("python twin_seats.py calibrate   # writes %s" % CAMERAS)
        return 2
    import twin_plan
    plan = twin_plan.load()
    maps = plan_maps(calibrations(), plan)
    # a camera corrected by hand keeps its clicks
    for cam, m in load().items():
        if m.get("source") == "clicks":
            maps[cam] = m
    with open(CAMERAS, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(dump(maps))
    print("%s: %d cameras (%d with the floor found)" % (
        CAMERAS, len(maps), sum(1 for m in maps.values() if m["ok"])))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
