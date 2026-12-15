"""Lens correction for 140-H's 3D cameras (15 Dec 2026).

Shamroze sent a video of a warehouse made a 3D twin from one camera -- lens
correction, floor homography, pose, motion filtering -- and asked for the
lens correction and the smoothing here ("han lens correction or smoothing
krdo").

Each camera's floor homography (twin_depth.floor_homography) takes every
pixel's ray as a pinhole camera's (HFOV 100 degrees). The domes' wide
lenses bend straight lines (barrel): a point near the picture's edge is
seen nearer the middle than its ray, so a person there was put too near
the camera's centre line. One number a camera straightens it, the
division model's lambda (Fitzgibbon 2001): in the pinhole's own units
(x - w/2) / f,  undistorted = distorted / (1 + k1 * r_distorted^2);
k1 < 0 is barrel. twin_seats.place undistorts a feet point with it before
the homography (twin_seats.undistort).

k1 is measured from the camera's own empty-room picture (frames/twin/
*.npz, this laptop) by the plumb-line method: the long straight edges of
the room (door frames, wall corners, desks, ceilings) found as chains of
short line segments, and the k1 that makes them straightest. A camera
whose picture has too few long edges, or that gains little, keeps 0.

    python lens.py measure          # prints each camera's k1
    python lens.py measure --write  # ... and writes it into twin_cameras.yaml
    python lens.py show dvr2.3      # frames/lens_<cam>.jpg: before | after

15 Dec, measured and NOT switched on: 11 of the 20 cameras bend lines
(k1 -0.14 to -0.24, their edges 15-70% straighter once corrected), but an
independent check -- each room's depth grid re-cast along the corrected
rays -- made the floor flatter in only 3 cameras, less flat in 5 and no
different in 3. The depth model already gives a flat floor through the
pinhole, and the homography was fitted to that; straightening only the
feet before it would not be more right. So twin_cameras.yaml carries no
k1 and placement is unchanged. Doing it properly means building each
camera's depth again from its straightened picture (twin_depth) and
calibrating again -- a bigger job, only worth it with a few measured
spots on a floor to check against.
"""
import json
import os
import sys

import numpy as np

import twin_seats

HFOV = 100.0
GRID = np.round(np.arange(-0.40, 0.0001, 0.02), 3)
GAIN = 0.15          # a camera keeps k1 only if its edges get this much straighter
MIN_CHAINS = 4


def _f(w):
    return (w / 2.0) / np.tan(np.radians(HFOV / 2.0))


def undistort_px(xy, k1, w, h):
    """Pixel points of a w x h picture as the pinhole would have seen them."""
    f = _f(w); p = np.asarray(xy, np.float64).reshape(-1, 2)
    x, y = (p[:, 0] - w / 2.0) / f, (p[:, 1] - h / 2.0) / f
    s = np.maximum(0.25, 1.0 + k1 * (x * x + y * y))
    return np.stack([x / s * f + w / 2.0, y / s * f + h / 2.0], -1)


def _segments(gray):
    import cv2
    lsd = cv2.createLineSegmentDetector(cv2.LSD_REFINE_STD)
    seg = lsd.detect(gray)[0]
    if seg is None:
        return np.zeros((0, 4))
    seg = seg.reshape(-1, 4)
    L = np.hypot(seg[:, 2] - seg[:, 0], seg[:, 3] - seg[:, 1])
    return seg[L >= gray.shape[1] * 0.02]


def chains(gray, link_px=None, link_deg=14.0, least=0.18):
    """Long, nearly straight edges: short segments joined end to end where
    they continue each other (a bent straight line breaks into such pieces)."""
    h, w = gray.shape[:2]; link_px = link_px or w * 0.012
    seg = _segments(gray)
    n = len(seg); used = np.zeros(n, bool); out = []
    ang = np.degrees(np.arctan2(seg[:, 3] - seg[:, 1], seg[:, 2] - seg[:, 0])) % 180 if n else []
    for i in np.argsort(-np.hypot(seg[:, 2] - seg[:, 0], seg[:, 3] - seg[:, 1])) if n else []:
        if used[i]:
            continue
        used[i] = True; pts = [seg[i, :2], seg[i, 2:]]; a0 = ang[i]
        grown = True
        while grown:
            grown = False
            for end in (0, -1):
                e = pts[end]
                d0 = np.hypot(seg[:, 0] - e[0], seg[:, 1] - e[1]); d1 = np.hypot(seg[:, 2] - e[0], seg[:, 3] - e[1])
                da = np.abs(((ang - a0) + 90) % 180 - 90)
                ok = (~used) & (np.minimum(d0, d1) < link_px) & (da < link_deg)
                if not ok.any():
                    continue
                j = int(np.argmin(np.where(ok, np.minimum(d0, d1), np.inf))); used[j] = True
                near, far = (seg[j, :2], seg[j, 2:]) if d0[j] <= d1[j] else (seg[j, 2:], seg[j, :2])
                if end == 0: pts = [far, near] + pts
                else: pts = pts + [near, far]
                grown = True
        P = np.array(pts)
        if np.hypot(*(P[-1] - P[0])) >= least * w and len(P) >= 4:
            out.append(P)
    return out


def bend(ch, k1, w, h):
    """How far the chains are from straight lines, once undistorted: the RMS
    of each chain's points off its own line over its length, summed."""
    tot = 0.0
    for P in ch:
        Q = undistort_px(P, k1, w, h); Q = Q - Q.mean(0)
        _, s, _ = np.linalg.svd(Q, full_matrices=False)
        tot += (s[1] / np.sqrt(len(Q))) / max(1.0, s[0] / np.sqrt(len(Q)))
    return tot


def measure(bgr):
    """(k1, chains used, straighter by) for one picture."""
    import cv2
    h0, w0 = bgr.shape[:2]; sc = 960.0 / w0
    g = cv2.cvtColor(cv2.resize(bgr, (960, int(h0 * sc))), cv2.COLOR_BGR2GRAY)
    h, w = g.shape
    ch = chains(g)
    if len(ch) < MIN_CHAINS:
        return 0.0, len(ch), 0.0
    cost = np.array([bend(ch, k, w, h) for k in GRID])
    i = int(np.argmin(cost)); k = float(GRID[i])
    if 0 < i < len(GRID) - 1:                       # a parabola through the best three
        a, b, c = cost[i - 1], cost[i], cost[i + 1]; den = a - 2 * b + c
        if den > 1e-12: k += 0.5 * (a - c) / den * (GRID[1] - GRID[0])
    c0 = bend(ch, 0.0, w, h); ck = bend(ch, k, w, h)
    gain = 1 - ck / c0 if c0 > 0 else 0.0
    return (round(k, 3) if gain >= GAIN else 0.0), len(ch), round(gain, 2)


def pictures(folder="frames/twin"):
    import cv2
    for name in sorted(os.listdir(folder)) if os.path.isdir(folder) else []:
        if not name.endswith(".npz"):
            continue
        z = np.load(os.path.join(folder, name), allow_pickle=False)
        meta = json.loads(str(z["meta"]))
        img = cv2.imdecode(np.frombuffer(z["jpg"].tobytes(), np.uint8), cv2.IMREAD_COLOR)
        if img is not None:
            yield meta.get("camera"), img


def corrected(bgr, k1):
    """The picture as the pinhole would see it (for a look by eye)."""
    import cv2
    h, w = bgr.shape[:2]; f = _f(w)
    ys, xs = np.mgrid[0:h, 0:w].astype(np.float64)
    xu, yu = (xs - w / 2.0) / f, (ys - h / 2.0) / f; ru2 = xu * xu + yu * yu
    if k1 == 0:
        return bgr.copy()
    ru = np.sqrt(ru2) + 1e-12
    rd = (1 - np.sqrt(np.maximum(0, 1 - 4 * k1 * ru2))) / (2 * k1 * ru)
    s = rd / ru
    mx, my = (xu * s * f + w / 2.0).astype(np.float32), (yu * s * f + h / 2.0).astype(np.float32)
    return cv2.remap(bgr, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT)


def main(argv):
    cmd = argv[1] if len(argv) > 1 else ""
    if cmd == "measure":
        maps = twin_seats.load()
        for cam, img in pictures():
            if cam not in maps:
                continue
            k, n, gain = measure(img)
            print("%-9s k1 %6.3f  edges %3d  straighter by %3d%%" % (cam, k, n, round(gain * 100)))
            if k: maps[cam]["k1"] = k
            else: maps[cam].pop("k1", None)
        if "--write" in argv:
            with open(twin_seats.CAMERAS, "w", encoding="utf-8") as fh:
                fh.write(twin_seats.dump(maps))
        return 0
    if cmd == "show" and len(argv) > 2:
        import cv2
        cam = argv[2]; k = (twin_seats.load().get(cam) or {}).get("k1", 0.0)
        for c, img in pictures():
            if c == cam:
                out = np.concatenate([img, corrected(img, k)], 1)
                cv2.imwrite("frames/lens_%s.jpg" % cam.replace(".", "_"), out); print("frames/lens_%s.jpg  k1 %s" % (cam.replace(".", "_"), k))
        return 0
    print(__doc__); return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
