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
