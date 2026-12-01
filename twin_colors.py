"""Each room's real colours, measured from its own camera's picture.

Shamroze, 1 Dec 2026, on the detailed 3D: "bas tumne reception achha
banaya tha real color, baqi sab kuch fake lag raha hai". The Reception
was coloured by eye from its cameras; the rest took stock white and grey.
This measures, for every room a colour frame is kept of:

* floor -- the median of the lower middle of the picture;
* wall  -- the largest light cluster of the upper band;
* furniture -- the strongest colours of the middle band, the floor's and
  the wall's own left out;

and writes them to twin_colors.yaml as hex numbers only -- a colour is no
picture, so the file can go in git and the hosted page. Night (infrared)
frames, which have no colour, are skipped.

    python twin_colors.py <folder or .zip of frames> [...]

A frame's file name starts with its room, "<Room_Name>__<rec>_chNN.jpg"
(the field audit's ac_survey, scratchpad grabs).
"""
import os
import re
import sys
import zipfile

import numpy as np
import yaml

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                   "twin_colors.yaml")
MIN_SAT = 18.0          # mean saturation below this: an infrared frame


def _hex(c):
    b, g, r = (int(max(0, min(255, v))) for v in c)
    return "#%02x%02x%02x" % (r, g, b)


def _kmeans(px, k, iters=8, seed=1):
    """(centres, counts) of k colour clusters of px (N x 3, BGR)."""
    rng = np.random.default_rng(seed)
    px = px.astype(np.float32)
    if len(px) <= k:
        return px, np.ones(len(px))
    c = px[rng.choice(len(px), k, replace=False)]
    for _ in range(iters):
        lab = np.argmin(((px[:, None, :] - c[None]) ** 2).sum(2), 1)
        for j in range(k):
            m = px[lab == j]
            if len(m):
                c[j] = m.mean(0)
    lab = np.argmin(((px[:, None, :] - c[None]) ** 2).sum(2), 1)
    return c, np.bincount(lab, minlength=k)


def colours(img):
    """{"floor", "wall", "furniture": [..]} of a BGR frame, or None for a
    frame without colour (infrared)."""
    import cv2
    h, w = img.shape[:2]
    small = cv2.resize(img, (160, int(160 * h / w)))
    sh, sw = small.shape[:2]
    hsv = cv2.cvtColor(small, cv2.COLOR_BGR2HSV)
    if float(hsv[..., 1].mean()) < MIN_SAT:
        return None
    floor = np.median(small[int(sh * .78):int(sh * .96),
                            int(sw * .3):int(sw * .7)].reshape(-1, 3), 0)
    top = small[int(sh * .06):int(sh * .32), int(sw * .08):int(sw * .92)]
    c, n = _kmeans(top.reshape(-1, 3), 3)
    light = [i for i in np.argsort(-n) if c[i].mean() > 110] or \
        list(np.argsort(-n))
    wall = c[light[0]]
    # a CCTV picture is exposed dark: bring the wall to the light it reads
    # as by eye, and everything else by the same gain
    gain = float(np.clip(215.0 / max(float(wall.max()), 1.0), 1.0, 1.8))
    floor, wall, small = floor * gain, wall * gain, np.clip(
        small.astype(np.float32) * gain, 0, 255)
    mid = small[int(sh * .35):int(sh * .75)].reshape(-1, 3)
    c2, n2 = _kmeans(mid, 6)
    furn = []
    for i in np.argsort(-n2):
        col = c2[i]
        if np.abs(col - floor).sum() < 60 or np.abs(col - wall).sum() < 60:
            continue
        furn.append(_hex(col))
        if len(furn) == 3:
            break
    return {"floor": _hex(floor), "wall": _hex(wall), "furniture": furn}


_SUFFIX = re.compile(r"_+(cd_)?(nvr|xvr|dvr)\d+_ch\d+\.jpg$", re.I)


def _norm(s):
    return re.sub(r"[^a-z0-9]+", "_", str(s).lower()).strip("_")


def _room_of(fname, names):
    """The rooms.yaml room a frame's file name stands for: the name with
    its recorder and channel cut off, matched letters-and-digits only
    (a room's brackets became underscores in the file name)."""
    stem = _norm(_SUFFIX.sub("", fname))
    return names.get(stem)


def _frames(sources):
    """(room name, BGR image) of every frame in the folders and zips."""
    import cv2
    cfg = yaml.safe_load(open(os.path.join(os.path.dirname(OUT), "rooms.yaml"),
                              encoding="utf-8")) or {}
    names = {_norm(r["name"]): r["name"] for r in cfg.get("rooms") or []}
    for s in sources:
        if s.lower().endswith(".zip"):
            z = zipfile.ZipFile(s)
            for n in z.namelist():
                b = os.path.basename(n)
                room = _room_of(b, names) if b.endswith(".jpg") else None
                if room and not b.startswith(("ghost", "missed")):
                    img = cv2.imdecode(np.frombuffer(z.read(n), np.uint8), 1)
                    yield room, img
        elif os.path.isdir(s):
            for b in sorted(os.listdir(s)):
                room = _room_of(b, names) if b.endswith(".jpg") else None
                if room:
                    yield room, cv2.imread(os.path.join(s, b))


def main(argv):
    out = yaml.safe_load(open(OUT, encoding="utf-8")) if os.path.exists(OUT) \
        else {}
    out = out or {}
    got = 0
    for room, img in _frames(argv[1:]):
        if img is None:
            continue
        c = colours(img)
        if c and room not in out:          # the first colour frame of a room
            out[room] = c
            got += 1
    with open(OUT, "w", encoding="utf-8") as fh:
        fh.write("# Each room's colours, measured from its own camera "
                 "(twin_colors.py).\n# Hex numbers only -- no picture.\n")
        yaml.safe_dump(dict(sorted(out.items())), fh, sort_keys=False)
    print("rooms with colours: %d (%d new)" % (len(out), got))


if __name__ == "__main__":
    main(sys.argv)
