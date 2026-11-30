"""Each camera's room as it looks: a coloured 3D point cloud from one of
its own kept pictures of the empty room (frames/ac_keep), by Depth
Anything V2 (metric, indoor, Small -- Apache-2.0; its code and weights in
models/depth_anything_v2/, this laptop only).

Shamroze, 30 Nov 2026: "jeese camera me depth arahe wese hi aik dam shape
etc sb kch bna skte color b ... 3d se zda digital twin bilkul gta se zaada
real lage".

Laptop only, always. A cloud is made of a camera picture's pixels, so:
  * it is written under frames/twin/ (git-ignored), never sent anywhere;
  * the dashboard draws it only on this laptop (where progress.yaml is);
  * a picture with a person in it (the loop's own detector) is never used;
  * an infrared (grey) picture is not used either -- the depth model reads
    those badly (30 Nov: a whole office within 1.1 m);
  * 140-H only, so the 141 gym is never read.

The sizes are rough -- one camera, a wide lens, a guessed field of view --
so the cloud is scaled so the camera hangs MOUNT m over the floor and then
fitted into its room's box on the plan. It is a look, not a measurement:
twin_plan.yaml's sizes do not change from it.

    python twin_depth.py [day]          # every 140-H camera with kept frames
    python twin_depth.py [day] Marketing "AutoOS"   # some rooms
"""
import glob
import json
import os
import re
import sys

import numpy as np

# where the clouds go and a ceiling camera's height: twin_look's
from twin_look import OUT, MOUNT, _cm, pack, unpack, clouds  # noqa: F401

MODEL_DIR = os.path.join("models", "depth_anything_v2")
WEIGHTS = "depth_anything_v2_metric_hypersim_vits.pth"
KEEP = os.path.join("frames", "ac_keep")
RECORDERS = ("nvr1", "nvr4", "dvr2", "xvr3")          # 140-H
HFOV = 100.0          # the dome cameras' field of view, a guess (degrees)
CUT = 2.3            # drawn up to here: the ceiling left off, seen into
POINTS = 16000        # a cloud's points
GRID = (128, 72)      # the 3D photo's grid (across, down)
PHOTO_W = 960         # the 3D photo's picture, pixels across (laptop only)
# a cloud is drawn only when its floor was found: the camera's raw height
# over it and its tilt down as a ceiling camera's would be
SANE_HEIGHT = (0.6, 8.0)
SANE_TILT = (8.0, 75.0)
HOURS = (6, 11)       # pictures from these hours first (empty, daylight)


# ---------------------------------------------------------------- pictures
def frame_name(room, recorder, channel):
    """The kept frame's file name, as room_loop writes it."""
    safe = "".join(c if c.isalnum() else "_" for c in room)
    return "%s__%s_ch%02d.jpg" % (safe, recorder, int(channel))


def kept(day, room, recorder, channel, keep=KEEP):
    """Every kept frame of one camera on `day`: [(HHMM, path)], in order."""
    name = frame_name(room, recorder, channel)
    out = []
    for p in glob.glob(os.path.join(keep, day, "*", name)):
        out.append((os.path.basename(os.path.dirname(p)), p))
    return sorted(out)


def is_colour(bgr, least=4.0):
    """A daylight picture, not the infrared grey of the night."""
    small = bgr[::8, ::8].astype(np.int16)
    spread = np.abs(small[..., 0] - small[..., 1]).mean() + \
        np.abs(small[..., 1] - small[..., 2]).mean()
    return spread / 2.0 >= least


def candidates(frames, hours=HOURS):
    """The frames to try, best first: inside `hours`, earliest first (the
    office empty, the lights or the day on), then the rest."""
    def key(item):
        hhmm = item[0]
        try:
            h = int(hhmm[:2])
        except ValueError:
            h = 99
        return (0 if hours[0] <= h < hours[1] else 1, hhmm)
    return sorted(frames, key=key)


def pick(frames, read, people, most=12):
    """The first candidate frame in colour with nobody in it: (hhmm, path,
    picture) or None. `read(path)` gives the picture; `people(picture)` the
    persons the detector finds. Never a picture with a person."""
    for hhmm, path in candidates(frames)[:most]:
        img = read(path)
        if img is None or not is_colour(img):
            continue
        if people(img) == 0:
            return hhmm, path, img
    return None


# ------------------------------------------------------------------- depth
def load_model(model_dir=MODEL_DIR):
    import torch
    sys.path.insert(0, os.path.join(model_dir, "code", "metric_depth"))
    from depth_anything_v2.dpt import DepthAnythingV2
    model = DepthAnythingV2(encoder="vits", features=64,
                            out_channels=[48, 96, 192, 384], max_depth=20)
    model.load_state_dict(torch.load(os.path.join(model_dir, WEIGHTS),
                                     map_location="cpu", weights_only=True))
    model.eval()
    return model


def infer(model, bgr, size=518):
    import torch
    with torch.no_grad():
        return model.infer_image(bgr, size)


def room_axes(points, normals):
    """(up, across, deep) unit vectors in the camera's frame: up from the
    level surfaces (floor, desk tops, ceiling share it), across and deep
    from the walls (their normals, folded to a quarter turn)."""
    up = np.array([0.0, -1.0, 0.0])
    for bar in (0.8, 0.9, 0.95, 0.97, 0.98, 0.98):
        dots = normals.dot(up)
        sel = np.abs(dots) > bar
        if sel.sum() < 50:
            break
        v = np.median(normals[sel] * np.sign(dots[sel])[:, None], axis=0)
        up = v / np.linalg.norm(v)
    ex = np.cross(up, [0.0, 0.0, 1.0])
    ex /= np.linalg.norm(ex)
    ey = np.cross(up, ex)
    vert = np.abs(normals.dot(up)) < 0.2
    if vert.sum() >= 50:
        ang = np.arctan2(normals[vert].dot(ey), normals[vert].dot(ex)) * 4
        yaw = np.arctan2(np.sin(ang).mean(), np.cos(ang).mean()) / 4
    else:
        yaw = 0.0
    c, s = np.cos(yaw), np.sin(yaw)
    across = c * ex + s * ey
    deep = -s * ex + c * ey
    if deep[2] < 0:               # deep looks away from the camera
        deep, across = -deep, -across
    return up, across, deep


def floor_level(heights, bin_m=0.05):
    """The floor among the level surfaces' heights (the camera at 0): the
    fullest 5 cm step in the lower half -- below the desk tops, and not
    pulled down by the odd stray point as a low percentile is."""
    h = np.sort(np.asarray(heights, np.float64))
    low = h[: max(1, len(h) // 2)]
    edges = np.arange(low[0], low[-1] + bin_m, bin_m)
    if len(edges) < 2:
        return float(np.median(low))
    count, edges = np.histogram(low, bins=edges)
    i = int(np.argmax(count))
    inside = low[(low >= edges[i]) & (low <= edges[i + 1])]
    return float(np.median(inside))


def floor_homography(w, h, f, up, across, deep, floor, scale):
    """Where a point of the picture lies on the floor: the 3x3 H taking
    (x / width, y / height) to the cloud's own metres (across, deep) --
    each pixel's ray met with the floor plane found, at the scale used.
    None when too little of the picture looks down at the floor."""
    from twin_look import homography
    src, dst = [], []
    for v in np.linspace(0.30, 0.98, 8):
        for u in np.linspace(0.04, 0.96, 8):
            d = np.array([(u * w - w / 2.0) / f, (v * h - h / 2.0) / f, 1.0])
            down = d.dot(up)
            if down > -0.05:            # at or above the horizon
                continue
            p = d * (floor / down)
            src.append((u, v))
            dst.append((p.dot(across) * scale, p.dot(deep) * scale))
    if len(src) < 8:
        return None
    return [[round(float(x), 6) for x in row] for row in homography(src, dst)]


def sane(camera_height, tilt):
    """Was the floor found? The camera over it and looking down as a
    ceiling camera does."""
    return bool(SANE_HEIGHT[0] <= camera_height <= SANE_HEIGHT[1] and
                SANE_TILT[0] <= tilt <= SANE_TILT[1])


def cloud(bgr, depth, hfov=HFOV, step=2, top_rows=0.07, seed=0):
    """The room as points (x across, y deep from the camera, z up from the
    floor; metres) and their colours (RGB), plus what was found."""
    h, w = depth.shape[:2]
    f = (w / 2.0) / np.tan(np.radians(hfov / 2.0))
    ys, xs = np.mgrid[0:h:step, 0:w:step]
    z = depth[ys, xs].astype(np.float64)
    P = np.stack([(xs - w / 2.0) * z / f, (ys - h / 2.0) * z / f, z], -1)
    dx = P[1:-1, 2:] - P[1:-1, :-2]
    dy = P[2:, 1:-1] - P[:-2, 1:-1]
    N = np.cross(dx, dy)
    N /= np.linalg.norm(N, axis=-1, keepdims=True) + 1e-9
    P, N = P[1:-1, 1:-1].reshape(-1, 3), N.reshape(-1, 3)
    rows = ys[1:-1, 1:-1].reshape(-1)
    cols = xs[1:-1, 1:-1].reshape(-1)
    up, across, deep = room_axes(P, N)
    hgt = P.dot(up)
    level = np.abs(N.dot(up)) > 0.9
    floor = floor_level(hgt[level]) if level.sum() > 50 else hgt.min()
    cam_h = -floor
    scale = MOUNT / cam_h if cam_h > 0.3 else 1.0
    tilt = float(np.degrees(np.arccos(min(1.0, abs(up.dot([0, -1, 0]))))))
    found = sane(cam_h, tilt)
    if not found:
        # the floor was not found: a ceiling camera's usual pose instead --
        # 30 degrees down, MOUNT m up, the model's own metres. Placed
        # roughly; seen from the camera's own place the 3D photo is right
        # whatever the pose
        t = np.radians(30.0)
        up = np.array([0.0, -np.cos(t), -np.sin(t)])
        across = np.array([1.0, 0.0, 0.0])
        deep = np.cross(across, up)
        if deep[2] < 0:
            deep = -deep
        hgt = P.dot(up)
        floor, scale = -MOUNT, 1.0
    X, Y, Z = P.dot(across) * scale, P.dot(deep) * scale, \
        (hgt - floor) * scale
    keep = (rows >= top_rows * h) & (Z > -0.15) & (Z < CUT)
    idx = np.flatnonzero(keep)
    if len(idx) > POINTS:
        idx = np.sort(np.random.default_rng(seed).choice(idx, POINTS,
                                                          replace=False))
    rgb = bgr[rows[idx], cols[idx]][:, ::-1]
    pts = np.stack([X[idx], Y[idx], Z[idx]], -1)
    # the "3D photo": a coarse grid of the same points, so the picture can
    # be laid over it as one surface (viewed from where the camera hangs it
    # is the room as the camera sees it)
    gy = np.linspace(0, h - 1, GRID[1]).round().astype(int)
    gx = np.linspace(0, w - 1, GRID[0]).round().astype(int)
    gz = depth[np.ix_(gy, gx)].astype(np.float64)
    GX, GY = np.meshgrid(gx, gy)
    Q = np.stack([(GX - w / 2.0) * gz / f, (GY - h / 2.0) * gz / f, gz], -1)
    grid = np.stack([Q.dot(across) * scale, Q.dot(deep) * scale,
                     (Q.dot(up) - floor) * scale], -1).astype(np.float32)
    camera = np.array([0.0, 0.0, (0.0 - floor) * scale], np.float32)
    floor_h = floor_homography(w, h, f, up, across, deep, floor, scale)
    return pts.astype(np.float32), rgb.astype(np.uint8), {
        "grid": grid, "camera": camera, "floor_h": floor_h,
        "camera_height_raw": round(float(cam_h), 2), "scale": round(scale, 3),
        "tilt_deg": round(tilt, 1), "ok": found,
        "across_m": round(float(np.percentile(pts[:, 0], 98) -
                                 np.percentile(pts[:, 0], 2)), 2),
        "deep_m": round(float(np.percentile(pts[:, 1], 98) -
                               np.percentile(pts[:, 1], 2)), 2)}


# ------------------------------------------------------- for the 3D page
# packing and reading for the page: twin_look.py (numpy only, so the
# dashboard can import it), imported at the top


# ---------------------------------------------------------------- the run
def cameras(rooms_path="rooms.yaml"):
    """[(room, recorder, channel)] of 140-H, private rooms left out."""
    import yaml
    with open(rooms_path, encoding="utf-8") as fh:
        cfg = yaml.safe_load(fh) or {}
    out = []
    for r in cfg.get("rooms") or []:
        if r.get("private_hours"):
            continue
        keys = [(r.get("recorder"), ch) for ch in r.get("channels") or []]
        keys += [(c.get("recorder"), c.get("channel"))
                 for c in r.get("cameras") or [] if isinstance(c, dict)]
        for rec, ch in keys:
            if rec in RECORDERS:
                out.append((r["name"], rec, int(ch)))
    return out


def main(argv):
    import cv2
    from ultralytics import YOLO
    import privacy_blur
    day = argv[1] if len(argv) > 1 and re.match(r"\d{4}-\d\d-\d\d$",
                                                argv[1]) else None
    want = set(argv[2:] if day else argv[1:])
    # the day asked for, else every kept day, newest first
    days = [day] if day else sorted((d for d in os.listdir(KEEP) if re.match(
        r"\d{4}-\d\d-\d\d$", d)), reverse=True)
    os.makedirs(OUT, exist_ok=True)
    det = YOLO(privacy_blur.DETECTOR)

    def people(img):
        res = det.predict(img, classes=[0], conf=0.25, imgsz=1280,
                          verbose=False)
        return int(len(res[0].boxes)) if res else 0
    model = load_model()
    done = 0
    for room, rec, ch in cameras():
        if want and room not in want:
            continue
        cam = "%s.%d" % (rec, ch)
        got, tried = None, []
        for day in days:
            frames = kept(day, room, rec, ch)
            if frames:
                tried.append(day)
                got = pick(frames, cv2.imread, people)
            if got:
                break
        if not tried:
            continue
        if not got:
            print("%-24s %-8s no empty daylight frame (%s)" % (
                room, cam, ", ".join(tried)))
            continue
        hhmm, path, img = got
        pts, rgb, meta = cloud(img, infer(model, img))
        grid, eye = meta.pop("grid"), meta.pop("camera")
        meta["shape"] = [int(img.shape[1]), int(img.shape[0])]
        meta.update(room=room, camera=cam, day=day, at=hhmm)
        h, w = img.shape[:2]
        small = cv2.resize(img, (PHOTO_W, int(round(h * PHOTO_W / w))),
                           interpolation=cv2.INTER_AREA)
        ok, jpg = cv2.imencode(".jpg", small, [cv2.IMWRITE_JPEG_QUALITY, 80])
        np.savez_compressed(os.path.join(OUT, "%s_ch%02d.npz" % (rec, ch)),
                            pts=pts, rgb=rgb, grid=grid, eye=eye,
                            jpg=np.frombuffer(jpg.tobytes() if ok else b"",
                                              np.uint8),
                            meta=json.dumps(meta))
        done += 1
        print("%-24s %-8s %s %s: %.1f x %.1f m seen, tilt %.0f, scale x%.2f%s"
              % (room, cam, day, hhmm, meta["across_m"], meta["deep_m"],
                 meta["tilt_deg"], meta["scale"],
                 "" if meta["ok"] else
                 "  -- floor not found: a 3D photo, placed roughly"))
    print("%d clouds in %s (this laptop only)" % (done, OUT))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
