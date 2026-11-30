"""The 3D photos and clouds twin_depth.py made, read for the 3D page.

numpy only, so the dashboard can import it: the depth model, OpenCV and
the detector stay in twin_depth.py, which only this laptop runs.

Laptop only, always: what is read here is made of camera pictures (of the
empty rooms), kept under frames/twin/ (git-ignored); the dashboard reads
it only where progress.yaml is, never on the hosted page.
"""
import base64
import glob
import json
import os

import numpy as np

OUT = os.path.join("frames", "twin")
MOUNT = 2.7           # a ceiling camera's height over the floor (m)


def homography(src, dst):
    """The 3x3 H with dst ~ H @ [src, 1] (least squares, 4+ pairs)."""
    src, dst = np.asarray(src, np.float64), np.asarray(dst, np.float64)
    rows = []
    for (x, y), (u, v) in zip(src, dst):
        rows.append([-x, -y, -1, 0, 0, 0, u * x, u * y, u])
        rows.append([0, 0, 0, -x, -y, -1, v * x, v * y, v])
    _, _, vt = np.linalg.svd(np.asarray(rows))
    return upright(vt[-1].reshape(3, 3), src.mean(0))


def upright(H, at):
    """H scaled so its third row is positive at `at` (where it was found:
    in front of the camera) and |H[2, 2]| = 1 -- apply() reads a point
    with a negative third coordinate as behind the camera."""
    H = np.asarray(H, np.float64)
    if H[2] @ [at[0], at[1], 1.0] < 0:
        H = -H
    n = abs(H[2, 2]) if abs(H[2, 2]) > 1e-12 else np.linalg.norm(H)
    return H / n


def apply(H, pts):
    """Points (n x 2) through H; NaN where they fall behind."""
    p = np.c_[np.asarray(pts, np.float64), np.ones(len(pts))] @ \
        np.asarray(H, np.float64).T
    with np.errstate(divide="ignore", invalid="ignore"):
        out = p[:, :2] / p[:, 2:3]
    out[p[:, 2] <= 1e-9] = np.nan
    return out


def fit(box_cm, rect):
    """How a cloud (its box: x0, y0, x1, y1 in cm, the camera's own axes:
    across, deep) is laid into its room's rect [x, y, w, d] on the plan --
    the same rule the 3D page draws by: as big as fits (0.3x-1.8x), turned
    a quarter if that fits better, centred. Returns the 3x3 A taking the
    cloud's metres to the plan's, and the numbers the page needs."""
    b0, b1 = box_cm[0] / 100.0, box_cm[1] / 100.0
    bw = max(0.5, (box_cm[2] - box_cm[0]) / 100.0)
    bd = max(0.5, (box_cm[3] - box_cm[1]) / 100.0)
    x, y, w, d = (float(v) for v in rect)
    s0, s1 = min(w / bw, d / bd), min(w / bd, d / bw)
    turn = s1 > s0 * 1.15
    s = max(0.3, min(1.8, s1 if turn else s0))
    fw, fd = (bd if turn else bw) * s, (bw if turn else bd) * s
    ox, oy = x + (w - fw) / 2.0, y + (d - fd) / 2.0
    if turn:      # plan x from the cloud's deep, plan y from its across
        A = [[0.0, s, ox - s * b1], [-s, 0.0, oy + fd + s * b0],
             [0.0, 0.0, 1.0]]
    else:
        A = [[s, 0.0, ox - s * b0], [0.0, s, oy - s * b1], [0.0, 0.0, 1.0]]
    return np.asarray(A), {"s": s, "turn": turn, "ox": ox, "oy": oy,
                           "fw": fw, "fd": fd}


def _cm(a):
    return np.clip(np.round(np.asarray(a, np.float64) * 100), -32000,
                   32000).astype("<i2")


def pack(pts, rgb, room, camera, area=None, grid=None, eye=None, jpg=None,
         rough=False):
    """One cloud as the viewer reads it: centimetres as int16 and colours,
    base64; with `grid` (rows x cols x 3, m), `eye` (the camera, m) and
    `jpg` (its picture) also the 3D photo. `area` (across x deep, m^2)
    ranks a room's cameras; `rough`: placed by a guessed pose."""
    cm = _cm(pts)
    lo = cm.min(0) if len(cm) else np.zeros(3, "<i2")
    hi = cm.max(0) if len(cm) else np.zeros(3, "<i2")
    out = {"room": room, "cam": camera, "n": int(len(cm)),
           "box": [int(lo[0]), int(lo[1]), int(hi[0]), int(hi[1])],
           "p": base64.b64encode(cm.tobytes()).decode("ascii"),
           "c": base64.b64encode(np.asarray(rgb, np.uint8).tobytes())
           .decode("ascii"),
           "area": float(area or 0.0), "rough": bool(rough)}
    if grid is not None and jpg is not None and len(jpg):
        g = np.asarray(grid)
        out.update(gh=int(g.shape[0]), gw=int(g.shape[1]),
                   g=base64.b64encode(_cm(g).tobytes()).decode("ascii"),
                   eye=[int(v) for v in _cm(eye if eye is not None
                                            else (0, 0, MOUNT))],
                   photo=base64.b64encode(bytes(np.asarray(jpg, np.uint8)))
                   .decode("ascii"))
    return out


def unpack(c):
    """(points in m, colours) back from pack -- for the tests."""
    p = np.frombuffer(base64.b64decode(c["p"]), "<i2").reshape(-1, 3)
    rgb = np.frombuffer(base64.b64decode(c["c"]), np.uint8).reshape(-1, 3)
    return p.astype(np.float64) / 100.0, rgb


def clouds(folder=OUT, rooms=None):
    """{room: the packed cloud (and 3D photo) of its best camera} from
    frames/twin/: one whose floor was found first, then the widest."""
    best = {}
    for path in sorted(glob.glob(os.path.join(folder, "*.npz"))):
        try:
            z = np.load(path, allow_pickle=False)
            meta = json.loads(str(z["meta"]))
        except (OSError, ValueError, KeyError):
            continue
        room = meta.get("room")
        photo = "grid" in z.files and "jpg" in z.files and len(z["jpg"])
        # a camera whose floor was not found still gives a 3D photo (right
        # from its own place), but never wins over one that was found
        if (rooms is not None and room not in rooms) or \
                not (meta.get("ok") or photo):
            continue
        area = float(meta.get("across_m", 0)) * float(meta.get("deep_m", 0))
        rank = (bool(meta.get("ok")), area)
        if room not in best or rank > best[room][0]:
            best[room] = (rank, pack(
                z["pts"], z["rgb"], room, meta.get("camera", ""), area,
                z["grid"] if photo else None, z["eye"] if photo else None,
                z["jpg"] if photo else None, rough=not meta.get("ok")))
    return {room: v[1] for room, v in best.items()}
