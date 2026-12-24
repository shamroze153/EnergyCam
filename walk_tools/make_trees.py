"""Makes the trees of the 3D: static/trees (run it again only to change a tree; numpy and OpenCV, a minute).

    python walk_tools/make_trees.py

The kinds are those that stand at 140-H, by his photos of 15 December (looked at only: every shape and picture
here is made by this file, nothing is cut from a photo):
  flame       the gulmohar over the garden's end wall: a low trunk, limbs that lean out, a flat wide crown of
              feathery leaves
  frangipani  by the round bay: thick grey forks, a whorl of long leaves at each end
  fan         the fan palms of the beds
  feather     the feather palms (tall ones in the street, low ones in the beds)
  cycad, rhapis, sword, fern   the low plants of the beds and pots
  street      the dense upright trees along the street and the parking (conocarpus)
  court       the two of the inner courtyard: a bare trunk, the crown up in the void

Each kind has one or two shapes; each shape a near and a far copy, each copy its wood and its leaves. A leaf is
a small bent card with its picture on it (leaves.webp: one sheet for all kinds, its alpha the leaf's edge).
Written: trees_hd.bin (computers) and trees.bin (phones, fewer leaves), the packing of static/far
(walk_tools/far_shapes.py), leaves.webp, bark.webp and bark_n.webp (left half: fissured bark, right half: a
palm's rings; both close on themselves).
"""
import os, sys
import cv2
import numpy as np

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, os.path.join(HERE, "walk_tools"))
from far_shapes import pack  # noqa: E402

OUT = os.path.join(HERE, "static", "trees"); UP = np.array([0.0, 1.0, 0.0])
N = 1024                      # the leaf sheet
CELL = {"flame0": (0, 0, 512, 256), "flame1": (512, 0, 512, 256), "feather": (0, 256, 1024, 208), "fan": (0, 464, 512, 512),
        "street0": (512, 464, 256, 256), "street1": (768, 464, 256, 256), "frangi0": (512, 720, 512, 128), "frangi1": (512, 848, 512, 128), "stem": (0, 984, 1024, 32)}


# ------------------------------------------------------------------ pictures
def blade(im, p, a, L, W, rgb, S, fold=0.12, rib=None, k=0.8, n=9):
    """One leaf on the sheet: from p, along angle a, L long, W wide; its two halves lit a little apart."""
    t = np.linspace(0, 1, n); w = W / 2 * np.sin(np.pi * t ** k) ** 0.8; c, s = np.cos(a), np.sin(a)
    mid = np.stack([p[0] + c * t * L, p[1] + s * t * L], 1); side = np.array([-s, c])
    for sg, m in ((1, 1 + fold), (-1, 1 - fold)):
        q = np.concatenate([mid, (mid + side * (w * sg)[:, None])[::-1]]); col = [float(min(255, v * m)) for v in rgb[::-1]] + [255.0]
        cv2.fillPoly(im, [np.round(q * S * 16).astype(np.int32)], col, cv2.LINE_8, 4)
    if rib is not None:
        cv2.line(im, tuple(np.round(mid[0] * S).astype(int).tolist()), tuple(np.round(mid[-2] * S).astype(int).tolist()), [float(v) for v in rib[::-1]] + [255.0], max(1, int(round(W * 0.05 * S))))


def leaves():
    S = 4; im = np.zeros((N * S, N * S, 4), np.uint8); q = np.random.default_rng(41)
    tone = lambda rgb, v: [c * v for c in rgb]
    line = lambda a, b, rgb, w: cv2.line(im, tuple(int(round(v * S)) for v in a), tuple(int(round(v * S)) for v in b), [float(v) for v in rgb[::-1]] + [255.0], max(1, int(round(w * S))))
    # the flame tree's leaf: a stem, some fourteen pairs of side stems, on each some twenty pairs of tiny leaves
    for key in ("flame0", "flame1"):
        x0, y0, w, h = CELL[key]; m = y0 + h / 2; pairs = 14 if key == "flame0" else 12; droop = 0.0 if key == "flame0" else 10.0
        at = lambda t: np.array([x0 + 8 + t * (w - 40), m + droop * np.sin(t * np.pi)])
        for i in range(pairs):
            t = 0.10 + 0.88 * i / (pairs - 1); L = (h / 2 - 8) * (0.55 + 0.45 * np.sin(np.pi * min(1, 0.25 + t * 0.72))) * (1 - 0.42 * max(0, t - 0.7) / 0.3)
            for sg in (-1, 1):
                a = sg * (1.16 - 0.42 * t) + q.normal(0, 0.05); p = at(t + q.normal(0, 0.008)); d = np.array([np.cos(a), np.sin(a)]); base = q.uniform(0.80, 1.18)
                line(p, p + d * L, (120, 132, 62), 0.9)
                for j in range(21):
                    u = (j + 0.6) / 21; c = p + d * L * u; l = 10.2 * (1 - 0.45 * u ** 2)
                    for s2 in (-1, 1):
                        blade(im, c, a + s2 * 1.12, l, 4.4, tone((104, 146, 50), base * q.uniform(0.86, 1.16)), S, 0.10, n=6)
        for i in range(24): line(at(i / 24), at((i + 1) / 24), (142, 138, 78), 2.6 - 1.6 * i / 24)
    # a palm's frond: some ninety narrow leaflets a side
    x0, y0, w, h = CELL["feather"]; m = y0 + h / 2
    for back in (1, 0):
        for i in range(92):
            for sg in (-1, 1):
                t = (i + q.uniform(0, 0.8)) / 92; L = (h / 2 - 5) * np.sin(np.pi * min(1, 0.17 + t * 0.86)) ** 0.7 * q.uniform(0.82, 1.0) * 1.10
                a = sg * (1.22 - 0.72 * t + q.normal(0, 0.05)); v = q.uniform(0.76, 1.22) - 0.26 * back
                blade(im, (x0 + 14 + t * (w - 74), m), a, L, 7.6 - 2.6 * t, tone((92, 124, 54), v), S, 0.15, k=0.55, n=7)
    for i in range(40): line((x0 + 2 + i / 40 * (w - 78), m), (x0 + 2 + (i + 1) / 40 * (w - 78), m), (168, 164, 100), 5.0 - 3.8 * i / 40)
    # a fan palm's leaf: some fifty folded rays, split at their ends
    x0, y0, w, h = CELL["fan"]; c = np.array([x0 + 0.40 * w, y0 + h / 2]); K = 50; R = 0.58 * w
    for i in range(K):
        a = -2.35 + 4.70 * (i + 0.5) / K; r = R * (0.62 + 0.38 * np.cos(a * 0.62)) * q.uniform(0.94, 1.0); v = 0.92 + 0.16 * (i % 2) + q.normal(0, 0.05); d = np.array([np.cos(a), np.sin(a)]); s = np.array([-d[1], d[0]])
        half = np.tan(4.70 / K / 2) * r * 0.60 * 1.05
        poly = np.array([c, c + d * r * 0.60 - s * half, c + d * r * 0.98 - s * half * 0.45, c + d * r * 0.80, c + d * r * 0.98 + s * half * 0.45, c + d * r * 0.60 + s * half])
        cv2.fillPoly(im, [np.round(poly * S * 16).astype(np.int32)], [float(min(255, z)) for z in tone((98, 132, 60), v)[::-1]] + [255.0], cv2.LINE_8, 4)
        line(c, c + d * r * 0.76, tone((138, 160, 88), v), 1.0)
    line((x0 + 2, c[1]), c, (142, 150, 88), 6.0)
    # the street trees: a spray, some sixty narrow leaves on a twig that forks, the back ones in shade, the young ones pale
    for key in ("street0", "street1"):
        x0, y0, w, h = CELL[key]; m = y0 + h / 2; twigs = []; b0 = q.uniform(-10, 10)
        for a0, L0, o in ((0.0, 0.90, 0.0), (0.85, 0.50, 0.16), (-0.80, 0.52, 0.22), (0.62, 0.50, 0.40), (-0.66, 0.46, 0.46), (0.45, 0.34, 0.64), (-0.45, 0.32, 0.68)):
            u = np.linspace(0, 1, 12); bend = q.uniform(-0.25, 0.25); sx = x0 + 6 + o * w * 0.9; sy = m + b0 * np.sin(o * np.pi)
            twigs.append(np.stack([sx + u * L0 * w * np.cos(a0), sy + u * L0 * w * np.sin(a0) + (b0 if not a0 else 0) * np.sin(u * np.pi) + bend * 30 * u * u], 1))
        for back in (1, 0):
            for P in twigs:
                if not back:
                    for i in range(11): line(P[i], P[i + 1], (116, 100, 68), 2.0 - 1.2 * i / 11)
                n = max(4, int(np.linalg.norm(P[-1] - P[0]) / 13))
                for j in range(n):
                    u = (j + q.uniform(0.2, 1.0)) / n; k = min(10, int(u * 11)); b = P[k] + (P[k + 1] - P[k]) * (u * 11 - k); d = P[k + 1] - P[k]; a1 = np.arctan2(d[1], d[0])
                    for sg in ((-1, 1) if q.uniform() < 0.8 else (0,)):
                        l = q.uniform(30, 52) * (1 - 0.25 * u); a = a1 + sg * q.uniform(0.35, 1.15) + q.normal(0, 0.12); e = b + l * np.array([np.cos(a), np.sin(a)]); W_ = l * q.uniform(0.16, 0.33)      # (seen from many sides: some broad, some on edge)
                        if not (x0 + 4 < e[0] < x0 + w - 4 and y0 + 4 < e[1] < y0 + h - 4): continue
                        young = u > 0.75 and q.uniform() < 0.4; blade(im, b, a, l, W_, tone((122, 150, 62) if young else (82, 116, 52), q.uniform(0.78, 1.24) - 0.34 * back), S, 0.13, None if back else (138, 156, 96), n=8)
    # the frangipani's one long leaf, its pale rib and side veins
    for key, rgb in (("frangi0", (78, 118, 50)), ("frangi1", (94, 134, 56))):
        x0, y0, w, h = CELL[key]; m = y0 + h / 2; blade(im, (x0 + 34, m), 0, w - 44, h - 14, rgb, S, 0.12, None, 1.25, 26)
        for j in range(24):
            t = 0.06 + 0.88 * j / 24; hw = (h - 14) / 2 * np.sin(np.pi * t ** 1.25) ** 0.8
            for sg in (-1, 1): line((x0 + 34 + t * (w - 44), m), (x0 + 34 + t * (w - 44) + hw * 0.32, m + sg * hw * 0.93), tone(rgb, 1.20), 0.9)
        line((x0 + 2, m), (x0 + w - 22, m), (172, 186, 122), 3.0)
    x0, y0, w, h = CELL["stem"]; cv2.rectangle(im, (x0 * S, (y0 + 2) * S), ((x0 + w) * S, (y0 + h - 2) * S), [78.0, 128.0, 116.0, 255.0], -1)
    # down to size by how much of each point is leaf, then the leaves' colour run on under the edge (no dark rim)
    f = im.astype(np.float32); a = f[..., 3:] / 255; rgb = cv2.resize(f[..., :3] * a, (N, N), interpolation=cv2.INTER_AREA); al = cv2.resize(a, (N, N), interpolation=cv2.INTER_AREA)
    c, k = rgb.copy(), al.copy(); out = np.where(k[..., None] > 0.02, c / np.maximum(k, 1e-3)[..., None], 0); have = (k > 0.02).astype(np.float32)
    for _ in range(12):
        b, bw = cv2.blur(out * have[..., None], (5, 5)), cv2.blur(have, (5, 5)); new = (have == 0) & (bw > 0); out[new] = (b / np.maximum(bw, 1e-6)[..., None])[new]; have[new] = 1
    out[have == 0] = (52, 104, 84); g = cv2.GaussianBlur(q.normal(0, 1, (N, N)).astype(np.float32), (0, 0), 1.2); out *= (1 + 0.10 * g / g.std() * 0.5)[..., None]
    cv2.imwrite(os.path.join(OUT, "leaves.webp"), np.dstack([np.clip(out, 0, 255), al * 255]).astype(np.uint8), [cv2.IMWRITE_WEBP_QUALITY, 82])
    return al


def field(q, h, w, sy, sx):
    """Smooth noise that closes on itself, sy / sx points long: 0..1."""
    f = np.fft.fft2(q.normal(0, 1, (h, w))); y, x = np.fft.fftfreq(h)[:, None], np.fft.fftfreq(w)[None]
    g = np.real(np.fft.ifft2(f * np.exp(-2 * np.pi ** 2 * ((y * sy) ** 2 + (x * sx) ** 2)))); r = g.ravel().argsort().argsort().reshape(h, w) / (h * w); return r


def plates(q, h, w, n, tall):
    """How deep in a bark plate each point lies (0 in a crack), for n plates some `tall` times as high as wide; closes on itself."""
    y, x = np.mgrid[0:h, 0:w].astype(np.float32); y += (field(q, h, w, 9, 9) - 0.5) * 26; x += (field(q, h, w, 14, 7) - 0.5) * 15; p = np.stack([q.uniform(0, h, n), q.uniform(0, w, n)], 1); one = np.full((h, w), 1e9, np.float32); two = one.copy()
    for dy in (-h, 0, h):
        for dx in (-w, 0, w):
            for a, b in p:
                d = np.hypot((y - a - dy) / tall, x - b - dx).astype(np.float32); two = np.where(d < one, one, np.minimum(two, d)); one = np.minimum(one, d)
    return two - one


def bark():
    q = np.random.default_rng(7); h, w = 512, 256; soft = lambda v, a, b: np.clip((v - a) / (b - a), 0, 1) ** 2 * (3 - 2 * np.clip((v - a) / (b - a), 0, 1))
    big, small = soft(plates(q, h, w, 46, 3.4), 0.4, 6.5), soft(plates(q, h, w, 210, 2.6), 0.2, 3.2); fibre, grain = field(q, h, w, 13, 0.9), field(q, h, w, 1.1, 0.9)
    hl = 0.46 * big + 0.18 * small + 0.22 * fibre + 0.14 * grain; mott, moss = field(q, h, w, 42, 30), field(q, h, w, 16, 12)
    dark, light = np.array([72, 62, 53.0]), np.array([172, 160, 143.0]); cl = (dark + (light - dark) * (0.10 + 0.90 * hl ** 1.25)[..., None]) * (0.84 + 0.30 * mott)[..., None]; pale = (np.clip((moss - 0.86) / 0.14, 0, 1) * 0.35)[..., None]; cl = cl * (1 - pale) + np.array([186, 186, 172.0]) * pale
    y = np.arange(h)[:, None] / h * 13 + 0.35 * (field(q, h, w, 30, 30) - 0.5) + 0.05 * np.sin(np.arange(w)[None] / w * 2 * np.pi * 3); u = y % 1
    ring = np.clip(np.minimum(u * 9, (1 - u) * 2.2), 0, 1) ** 0.7; hr = 0.56 * ring + 0.30 * field(q, h, w, 9, 1.4) + 0.14 * field(q, h, w, 1.3, 1.1)
    d2, l2 = np.array([84, 70, 56.0]), np.array([178, 163, 140.0]); cr = (d2 + (l2 - d2) * (0.10 + 0.90 * hr)[..., None]) * (0.86 + 0.28 * field(q, h, w, 50, 40))[..., None]
    cv2.imwrite(os.path.join(OUT, "bark.webp"), np.clip(np.hstack([cl, cr]), 0, 255).astype(np.uint8)[..., ::-1], [cv2.IMWRITE_WEBP_QUALITY, 82]); n = []
    for H_, k in ((hl, 5.5), (hr, 5.0)):
        H_ = cv2.GaussianBlur(np.tile(H_, (3, 3)).astype(np.float32), (0, 0), 0.8)[h:2 * h, w:2 * w]; gx = (np.roll(H_, -1, 1) - np.roll(H_, 1, 1)) * k; gy = (np.roll(H_, -1, 0) - np.roll(H_, 1, 0)) * k; v = np.dstack([-gx, gy, np.ones_like(gx)]); n.append(v / np.linalg.norm(v, axis=2, keepdims=True))
    cv2.imwrite(os.path.join(OUT, "bark_n.webp"), np.round(np.hstack(n) * 127 + 128).astype(np.uint8)[..., ::-1], [cv2.IMWRITE_WEBP_QUALITY, 84])


# ------------------------------------------------------------------ shapes
unit = lambda v: v / max(1e-9, float(np.linalg.norm(v)))


class Mesh:
    def __init__(m): m.p, m.n, m.u, m.c, m.t, m.k = [], [], [], [], [], 0

    def add(m, p, n, u, c, t):
        m.p.append(p); m.n.append(n); m.u.append(u); m.c.append(c); m.t.append(np.asarray(t) + m.k); m.k += len(p)

    def done(m, name):
        c = np.clip(np.round(np.concatenate(m.c) * 255), 0, 255).astype("u1")
        u = np.concatenate(m.u); u = np.round(u * 65535).astype("<u2") if ":leaf:" in name else u.astype("<f4")
        return name, np.concatenate(m.p).astype(float), np.concatenate(m.n).astype(float), u, c, np.concatenate(m.t).astype(int)


def tube(m, P, R, k, tint, palm=False, per=0.9, flare=0.0, shade=None):
    """A limb: k sides along the points P, R thick; the bark goes round once and up by its length."""
    P = np.asarray(P, float); T = np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True); a = np.cross(T[0], [0.31, 0.2, 0.93]); a = unit(a); L = 0.0; ps, ns, us, cs = [], [], [], []
    ang = np.arange(k + 1) / k * 2 * np.pi; lo, hi = (0.505, 0.995) if palm else (0.005, 0.495)
    for i, p in enumerate(P):
        a = unit(a - T[i] * a.dot(T[i])); b = np.cross(T[i], a); L += float(np.linalg.norm(P[i] - P[i - 1])) if i else 0
        d = np.cos(ang)[:, None] * a + np.sin(ang)[:, None] * b; r = R[i] * (1 + (flare * np.exp(-L * 5) * (0.6 + 0.4 * np.cos(ang * 4 + 0.7)) if flare else 0))
        ps.append(p + d * (r[:, None] if flare else r)); ns.append(d); us.append(np.stack([lo + (hi - lo) * np.arange(k + 1) / k, np.full(k + 1, L / per)], 1)); cs.append(np.tile(np.asarray(tint, float) * (shade[i] if shade is not None else 1), (k + 1, 1)))
    s = k + 1; t = [(i * s + j, i * s + j + 1, i * s + s + j, i * s + j + 1, i * s + s + j + 1, i * s + s + j) for i in range(len(P) - 1) for j in range(k)]
    m.add(np.concatenate(ps), np.concatenate(ns), np.concatenate(us), np.concatenate(cs), np.array(t).reshape(-1, 3))


def card(m, cell, p, d, up, L, W, seg, droop, vee, normal, tint, wide=1, curl=0.0, tip=1.0):
    """A leaf: a strip from p along d, W wide, bent down by droop, folded along its rib by vee."""
    x, y, w, h = CELL[cell]; d = unit(d); s = np.cross(d, up); s = unit(s) if np.linalg.norm(s) > 1e-3 else unit(np.cross(d, [1, 0.1, 0.2])); n = np.cross(s, d); c = 2 * wide + 1
    t = np.linspace(0, 1, seg + 1); v = np.linspace(-1, 1, c); P, U, NN = [], [], []
    for a in t:
        o = p + d * L * a * (1 - 0.22 * droop * a) - UP * (droop * L * a * a) + n * (curl * L * np.sin(a * np.pi))
        for b in v:
            P.append(o + s * (b * W / 2 * (1 - (1 - tip) * a)) - n * (abs(b) * W / 2 * vee)); U.append(((x + 1 + a * (w - 2)) / N, 1 - (y + h / 2 + b * (h / 2 - 1)) / N)); NN.append(normal + s * b * 0.35 * (1 if vee >= 0 else -1))
    T = [(i * c + j, i * c + c + j, i * c + j + 1, i * c + j + 1, i * c + c + j, i * c + c + j + 1) for i in range(seg) for j in range(c - 1)]
    m.add(np.array(P), np.array(NN), np.array(U), np.tile(np.asarray(tint, float), (len(P), 1)), np.array(T).reshape(-1, 3))


def grow(q, p, d, L, r, lv, K, limbs, ends, of=None):
    """A limb that bends as it goes, then forks; K holds what differs from kind to kind, level by level."""
    n = K["seg"][lv]; P, R = [p], [r]; e = r * K["taper"][lv]
    if of is not None: dp, ep = of; P, R = [p - dp * ep * 1.3, p + d * ep * 0.30, p + d * ep * 1.5], [ep * 0.95, ep * 0.62 + r * 0.36, r * 1.03]
    for i in range(n):
        d = unit(d + q.normal(0, K["wob"][lv], 3) + UP * K["lift"][lv]); p = p + d * L / n; P.append(p); R.append(r + (e - r) * (i + 1) / n)
    last = lv == len(K["seg"]) - 1
    if not last: P.append(p + d * e * 0.55); R.append(e * 0.45)
    limbs.append((lv, np.array(P), R))
    if last: ends.append((p, d, lv)); return
    k = K["fork"][lv]; k = k if isinstance(k, int) else int(q.integers(k[0], k[1] + 1)); a0 = q.uniform(0, 2 * np.pi); a = unit(np.cross(d, [0.3, 0.1, 0.95])); b = np.cross(d, a)
    for j in range(k):
        az = a0 + 2 * np.pi * (j + q.uniform(-0.18, 0.18)) / k; f = K["open"][lv] * q.uniform(0.72, 1.22)
        grow(q, p, unit(d * np.cos(f) + (a * np.cos(az) + b * np.sin(az)) * np.sin(f)), L * K["len"][lv] * q.uniform(0.78, 1.2), e * K["thin"][lv], lv + 1, K, limbs, ends, (d, e))


def lit(at, c, r, floor=0.40):
    """How much light reaches a leaf: little in the heart of the crown and under it."""
    d = (at - c) / r; rho = min(1.0, float(np.linalg.norm(d))); k = max(0.0, min(1.0, (rho - 0.25) / 0.7)); return floor + (1 - floor) * (k * k * (3 - 2 * k)) * (0.86 + 0.14 * max(-1, min(1, d[1])))


def crown(leaf, ends, q, tone, floor):
    """Bounds of the crown, then each leaf's own light and normal."""
    at = np.array([l[0] for l in leaf]); lo, hi = np.percentile(at, 2, axis=0), np.percentile(at, 98, axis=0); c = (lo + hi) / 2; r = np.maximum((hi - lo) / 2, 0.2); low = c - UP * r[1] * 0.7; out = []
    for p, d, size in leaf:
        o = unit((p + d * size * 0.5 - low) / r); warm = q.normal(0, 0.05); v = lit(p + d * size * 0.5, c, r, floor) * q.uniform(0.86, 1.08)
        out.append((unit(o * 0.8 + UP * 0.35 + q.normal(0, 0.12, 3)), np.clip(np.array(tone) * v * np.array([1 + warm * 1.6, 1 + warm * 0.4, 1 - warm]), 0, 1)))
    return out


def flame(seed, H, q_leaf, sides, far):
    q = np.random.default_rng(seed); W, V, limbs, ends = Mesh(), Mesh(), [], []
    K = {"seg": [5, 5, 4, 4, 4], "taper": [0.78, 0.66, 0.62, 0.55, 0.4], "wob": [0.05, 0.11, 0.13, 0.15, 0.2], "lift": [0.02, 0.05, 0.0, -0.05, -0.05], "fork": [4, 3, (2, 3), 2], "open": [0.76, 0.62, 0.60, 0.62], "len": [0.92, 0.74, 0.66, 0.66], "thin": [0.72, 0.72, 0.68, 0.62]}
    grow(q, np.zeros(3), unit(np.array([0.10, 1, 0.05])), H * 0.39, H * 0.034, 0, K, limbs, ends)
    for lv, P, R in limbs:
        if far and lv > 2: continue
        tube(W, P if not far else P[::2] if len(P) % 2 else P[[0, len(P) // 2, -1]], R if not far else (R[::2] if len(R) % 2 else [R[0], R[len(R) // 2], R[-1]]), sides[lv] if not far else [6, 4, 3][lv], (0.92, 0.88, 0.82), flare=0.55 if lv == 0 else 0, shade=np.linspace(0.62, 1, len(P)) if lv == 0 and not far else None)
    leaf = []
    for lv, P, R in limbs:
        if lv < 3: continue
        for i in range(3, len(P)):
            if P[i][1] < H * 0.47: continue                                          # (a man walks under it)
            for _ in range(q_leaf if i == len(P) - 1 else max(1, q_leaf // 2)):
                a = q.uniform(0, 2 * np.pi); d = unit(unit(P[i] - P[i - 1]) * 0.35 + np.array([np.cos(a), q.uniform(-0.12, 0.42), np.sin(a)])); leaf.append((P[i] + q.normal(0, 0.02, 3), d, q.uniform(0.44, 0.66) * H / 5))
    if far: leaf = leaf[::5]
    for (p, d, L), (n, tint) in zip(leaf, crown(leaf, ends, q, (1, 1, 1), 0.42)):
        L *= 1.95 if far else 1; card(V, "flame%d" % q.integers(0, 2), p, d, UP, L, L * 0.56, 1 if far else 2, q.uniform(0.10, 0.42), 0.18, n, tint, wide=1 if not far else 1)
    return W, V


def frangipani(seed, H, n_leaf, far):
    q = np.random.default_rng(seed); W, V, limbs, ends = Mesh(), Mesh(), [], []
    K = {"seg": [4, 4, 3, 3], "taper": [0.86, 0.84, 0.82, 0.86], "wob": [0.07, 0.10, 0.10, 0.08], "lift": [0.04, 0.09, 0.12, 0.14], "fork": [3, (2, 3), (2, 3)], "open": [0.74, 0.66, 0.60], "len": [0.95, 0.80, 0.72], "thin": [0.74, 0.76, 0.78]}
    grow(q, np.zeros(3), unit(np.array([0.08, 1, -0.06])), H * 0.27, H * 0.028, 0, K, limbs, ends)
    for lv, P, R in limbs: tube(W, P if not far else P[[0, -1]], R if not far else [R[0], R[-1]], [9, 8, 7, 6][lv] if not far else 3, (1.0, 0.98, 0.94), per=1.6, flare=0.35 if lv == 0 else 0)
    leaf = []
    for p, d, _ in ends:
        for i in range(n_leaf if not far else 6):
            a = i * 2.39996 + q.uniform(-0.2, 0.2); up = 0.95 - 1.15 * i / n_leaf + q.normal(0, 0.08); s = unit(np.cross(d, [0.2, 0.3, 0.9])); t = np.cross(d, s); leaf.append((p - d * 0.03 * i / n_leaf, unit(d * up + s * np.cos(a) + t * np.sin(a)), q.uniform(0.25, 0.36) * H / 2.6))
    for (p, d, L), (n, tint) in zip(leaf, crown(leaf, ends, q, (1, 1, 1), 0.55)):
        L *= 1.35 if far else 1; card(V, "frangi%d" % q.integers(0, 2), p, d, UP, L, L * 0.31, 1 if far else 3, q.uniform(0.05, 0.30), 0.22, n, tint)
    return W, V


def street(seed, H, dens, low, wide, seg, far):
    q = np.random.default_rng(seed); W, V = Mesh(), Mesh(); n = 7; P = [np.zeros(3)]
    for i in range(n): P.append(P[-1] + np.array([q.normal(0, 0.045), 1, q.normal(0, 0.045)]) * H * 0.88 / n)
    P = np.array(P); R = np.linspace(H * 0.026, H * 0.006, n + 1); tube(W, P if not far else P[::2], R if not far else R[::2], 10 if not far else 5, (0.80, 0.74, 0.66), flare=0.6, shade=np.linspace(0.62, 0.9, n + 1) if not far else None)
    ph = q.uniform(0, 6, 4); leaf = []; count = 40
    for i in range(count):
        u = (i + 0.5) / count; y = H * (low + (0.90 - low) * u); a = i * 2.39996 + q.normal(0, 0.25); base = np.array([np.interp(y, P[:, 1], P[:, k]) for k in range(3)])
        env = H * wide * np.sin(np.pi * min(1, 0.20 + 0.78 * u)) ** 0.75 * (1 + 0.20 * np.sin(a * 2 + ph[0] + u * 5) + 0.14 * np.sin(a * 3 + ph[1]) + q.normal(0, 0.10)); el = 0.30 + 0.75 * u; d = unit(np.array([np.cos(a), np.tan(el), np.sin(a)]))
        B = [base]; dd = d.copy(); m = 4
        for j in range(m): dd = unit(dd + q.normal(0, 0.10, 3) + UP * 0.03); B.append(B[-1] + dd * env / m / max(0.5, np.hypot(dd[0], dd[2])))
        B = np.array(B); r = H * 0.0085 * (1.1 - 0.6 * u)
        if not far: tube(W, B, np.linspace(r, r * 0.3, m + 1), 5, (0.74, 0.68, 0.60))
        elif i % 3 == 0: tube(W, B[[0, -1]], [r, r * 0.4], 3, (0.6, 0.56, 0.5))
        for j in range(int(dens * (0.7 + 0.6 * np.sin(np.pi * u)))):
            t = 0.28 + 0.76 * q.uniform(0, 1) ** 0.75; f = min(t, 1) * m; k = min(m - 1, int(f)); p = B[k] + (B[k + 1] - B[k]) * (f - k) + np.clip(q.normal(0, 1, 3), -1.4, 1.4) * env * np.array([0.17, 0.15, 0.17]); o = unit((p - base) * np.array([1, 0.5, 1]) + UP * 0.25 * H * 0.1)
            leaf.append((p, unit(o + q.normal(0, 0.55, 3) + UP * 0.20), q.uniform(0.24, 0.38) * H / 5))
    if far: leaf = leaf[::7]
    for (p, d, L), (n_, tint) in zip(leaf, crown(leaf, [], q, (1, 1, 1), 0.34)):
        L *= 2.15 if far else 1; card(V, "street%d" % q.integers(0, 2), p - d * L * 0.4, d, unit(UP + q.normal(0, 0.6, 3)), L, L * 0.95, 1 if far else seg, q.uniform(0.05, 0.45), 0.10 if far else q.uniform(0.15, 0.50), n_, tint, curl=0 if far else q.uniform(-0.08, 0.10))
    return W, V


def palm_trunk(W, q, H, r0, r1, lean, far):
    n = 8 if not far else 3; t = np.linspace(0, 1, n + 1); a = q.uniform(0, 6.28); P = np.stack([np.cos(a) * lean * t ** 1.6, H * t, np.sin(a) * lean * t ** 1.6], 1); R = (r1 + (r0 - r1) * (1 - t) ** 1.5) * (1 + 0.10 * np.exp(-((t - 1) / 0.07) ** 2)); tube(W, P, R, 12 if not far else 5, (0.94, 0.88, 0.80), palm=True, per=1.5, flare=0.30, shade=np.linspace(0.72, 1, n + 1)); return P[-1], unit(P[-1] - P[-2])


def feather(seed, H, n_leaf, L0, far):
    q = np.random.default_rng(seed); W, V = Mesh(), Mesh(); top, d0 = palm_trunk(W, q, H, 0.105 + H * 0.012, 0.075 + H * 0.004, H * 0.05, far); n = n_leaf if not far else n_leaf // 2
    for i in range(n):
        a = (i + 0.5) / n; az = i * 2.39996 + q.uniform(-0.2, 0.2); el = 1.32 - 1.75 * a + q.normal(0, 0.08); d = np.array([np.cos(az) * np.cos(el), np.sin(el), np.sin(az) * np.cos(el)]); L = L0 * (0.70 + 0.40 * np.sin(np.pi * min(1, a + 0.22))) * q.uniform(0.9, 1.06)
        v = (0.98 - 0.28 * a) * q.uniform(0.90, 1.08); tint = np.array([1, 1, 1]) * v if a < 0.93 else np.array([1.0, 0.72, 0.62]) * 0.95
        card(V, "feather", top + d * 0.05, d, UP, L, L * (0.36 if not far else 0.44), 9 if not far else 3, 0.20 + 0.40 * a + q.uniform(0, 0.10), 0.42, unit(UP * 0.9 + np.array([d[0], 0.2, d[2]]) * 0.6), np.clip(tint, 0, 1), curl=0.07)
    return W, V


def fan(seed, H, n_leaf, S0, far):
    q = np.random.default_rng(seed); W, V = Mesh(), Mesh(); top, d0 = palm_trunk(W, q, H, 0.13, 0.115, H * 0.05, far); n = n_leaf if not far else int(n_leaf * 0.6)
    for i in range(n):
        a = (i + 0.5) / n; az = i * 2.39996 + q.uniform(-0.2, 0.2); el = 1.28 - 1.85 * a + q.normal(0, 0.09); d = np.array([np.cos(az) * np.cos(el), np.sin(el), np.sin(az) * np.cos(el)]); S = S0 * q.uniform(0.86, 1.08); pl = S * (0.55 + 0.25 * a)
        e = top + d * pl - UP * pl * pl * 0.16; tint = np.clip(np.array([1, 1, 1]) * (0.98 - 0.30 * a) * q.uniform(0.88, 1.08), 0, 1)
        if not far: card(V, "stem", top, unit(e - top), UP, float(np.linalg.norm(e - top)) + S * 0.36, 0.028, 1, 0, 0.6, UP, tint)
        dd = unit(d + UP * (0.20 - 0.55 * a)); card(V, "fan", e - dd * S * 0.02, dd, UP, S, S, 4 if not far else 2, 0.10 + 0.26 * a, 0.20 + 0.10 * a, unit(UP * 0.9 + np.array([d[0], 0.1, d[2]]) * 0.6), tint, wide=2 if not far else 1, curl=0.05)
    return W, V


# the beds' plants, low ones: they stand among the scanned Anthurium (CC0, static/plants)
def stub(W, h=0.06): tube(W, [[0, -0.02, 0], [0, h * 0.5, 0], [0, h, 0]], [0.03, 0.03, 0.012], 5, (0.45, 0.38, 0.30))


def cycad(seed, H, n_leaf, far):
    q = np.random.default_rng(seed); W, V = Mesh(), Mesh(); tube(W, [[0, 0, 0], [0, 0.08, 0], [0, 0.16, 0]], [0.09, 0.10, 0.05], 8 if not far else 4, (0.62, 0.52, 0.42), palm=True); n = n_leaf if not far else n_leaf // 2
    for i in range(n):
        a = (i + 0.5) / n; az = i * 2.39996 + q.uniform(-0.2, 0.2); el = 1.25 - 1.05 * a + q.normal(0, 0.06); d = np.array([np.cos(az) * np.cos(el), np.sin(el), np.sin(az) * np.cos(el)]); L = H * q.uniform(0.86, 1.08)
        card(V, "feather", np.array([0, 0.13, 0]) + d * 0.02, d, UP, L, L * 0.30, 5 if not far else 2, 0.20 + 0.28 * a, 0.40, unit(UP * 0.9 + np.array([d[0], 0.2, d[2]]) * 0.6), np.array([0.86, 0.94, 0.88]) * (1.0 - 0.25 * a) * q.uniform(0.9, 1.05), curl=0.08)
    return W, V


def rhapis(seed, H, canes, far):
    q = np.random.default_rng(seed); W, V = Mesh(), Mesh()
    for i in range(canes if not far else max(3, canes // 2)):
        a = i * 2.39996; r = 0.05 + 0.12 * np.sqrt(i / canes); h = H * q.uniform(0.45, 0.95); p = np.array([r * np.cos(a), 0, r * np.sin(a)]); top = p * 1.8 + UP * h; tube(W, [p, (p + top) / 2, top], [0.011, 0.010, 0.008], 5 if not far else 3, (0.50, 0.56, 0.34))
        for j in range(6 if not far else 4):
            az = a + j * 2.1 + q.uniform(-0.3, 0.3); el = q.uniform(-0.15, 0.9); d = np.array([np.cos(az) * np.cos(el), np.sin(el), np.sin(az) * np.cos(el)]); b = top - UP * h * 0.12 * j; e = b + d * 0.12; S = H * q.uniform(0.26, 0.36); v = q.uniform(0.70, 1.0) * (0.65 + 0.35 * b[1] / H)
            card(V, "fan", e, unit(d - UP * 0.15), UP, S, S * 0.92, 2 if not far else 1, 0.25, 0.30, unit(UP * 0.8 + d * 0.5), np.array([0.86, 0.96, 0.84]) * v)
    return W, V


def sword(seed, H, n_leaf, far):
    q = np.random.default_rng(seed); W, V = Mesh(), Mesh(); stub(W); n = n_leaf if not far else n_leaf * 2 // 3
    for i in range(n):
        a = i * 2.39996; r = 0.13 * np.sqrt((i + 0.5) / n); d = unit(np.array([np.cos(a) * 0.34 * r / 0.13, 1, np.sin(a) * 0.34 * r / 0.13]) + q.normal(0, 0.05, 3)); L = H * q.uniform(0.62, 1.05)
        card(V, "frangi%d" % (i % 2), np.array([r * np.cos(a), -0.03, r * np.sin(a)]), d, np.array([np.cos(a + 0.6), 0, np.sin(a + 0.6)]), L, L * 0.125, 3 if not far else 1, 0.03, 0.35, unit(np.array([np.cos(a), 0.6, np.sin(a)])), np.array([1.0, 1.0, 0.72]) * q.uniform(0.75, 1.05), curl=q.uniform(-0.05, 0.05))
    return W, V


def fern(seed, H, n_leaf, far):
    q = np.random.default_rng(seed); W, V = Mesh(), Mesh(); stub(W); n = n_leaf if not far else n_leaf // 4
    for i in range(n):
        a = i * 2.39996; el = 1.45 - 1.5 * (i + 0.5) / n + q.normal(0, 0.1); d = np.array([np.cos(a) * np.cos(el), np.sin(el), np.sin(a) * np.cos(el)]); L = H * q.uniform(0.75, 1.05) * (1 if not far else 1.15)
        card(V, "flame%d" % (i % 2), d * 0.03, d, UP, L, L * (0.36 if not far else 0.7), 3 if not far else 1, q.uniform(0.25, 0.60), 0.15, unit(d + UP * 0.4), np.array([1.0, 1.0, 0.80]) * (0.62 + 0.38 * max(0, np.sin(el))) * q.uniform(0.85, 1.08))
    return W, V


# name: (maker, seed, height, what differs on a computer, on a phone)
KINDS = {"flame0": (flame, 11, 5.0, (8, (12, 9, 6, 4, 3)), (4, (9, 6, 4, 3, 3))), "flame1": (flame, 29, 4.4, (8, (12, 9, 6, 4, 3)), (4, (9, 6, 4, 3, 3))), "frangi0": (frangipani, 5, 2.6, (12,), (9,)), "frangi1": (frangipani, 17, 2.3, (12,), (9,)),
         "street0": (street, 3, 5.0, (56, 0.24, 0.30, 2), (30, 0.24, 0.30, 1)), "street1": (street, 23, 4.4, (56, 0.30, 0.33, 2), (30, 0.30, 0.33, 1)), "court0": (street, 43, 5.8, (52, 0.50, 0.25, 2), (30, 0.50, 0.25, 1)), "feather0": (feather, 8, 2.6, (24, 1.75), (18, 1.75)), "feather1": (feather, 31, 4.6, (28, 2.15), (20, 2.15)),
         "fan0": (fan, 13, 1.1, (22, 0.95), (15, 0.95)),
         "cycad0": (cycad, 7, 0.62, (24,), (16,)), "rhapis0": (rhapis, 9, 0.95, (8,), (6,)), "sword0": (sword, 4, 0.66, (18,), (14,)), "fern0": (fern, 6, 0.44, (64,), (36,))}


def main():
    os.makedirs(OUT, exist_ok=True); al = leaves(); bark()
    for f in ("leaves.webp", "bark.webp", "bark_n.webp"): print(f, os.path.getsize(os.path.join(OUT, f)))
    for out, which in (("trees_hd.bin", 3), ("trees.bin", 4)):
        items = []
        for name, row in KINDS.items():
            for far in (False, True):
                W, V = row[0](row[1], row[2], *row[which], far)
                for m, part in ((W, "wood"), (V, "leaf")):
                    it = m.done("%s:%s:%s" % (name, part, "far" if far else "near")); it[2][:] /= np.maximum(np.linalg.norm(it[2], axis=1, keepdims=True), 1e-9); items.append(it)
        print(out, {i[0]: len(i[5]) for i in items}); print("longest", max(len(i[1]) for i in items)); pack(items, os.path.join(OUT, out))


if __name__ == "__main__":
    main()
