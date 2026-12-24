"""The 3D's own drawn surfaces (static/tex/rr_*.webp): what 140-H's walls and floors are made of.

No photograph: every picture here is noise and lines worked out by this script (numpy), at the real sizes read off
the building: the tiles whose photographs show too many reflections, and the cafe stairs' combed plaster. What could be
cut from Shamroze's own phone photographs is static/tex/photo_*.webp (docs/twin_3d.md has the table).
Written once and kept in git; run it again only to change one:   python walk_tools/real_tex.py
23 Dec 2026.
"""
import os
import numpy as np
from PIL import Image

OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "static", "tex")
N = 512


def noise(rs, fx, fy, n=N):
    """smooth noise that repeats at the edges, -1..1: fx, fy waves across the picture"""
    f = np.fft.fft2(rs.standard_normal((n, n)))
    kx, ky = np.meshgrid(np.fft.fftfreq(n) * n, np.fft.fftfreq(n) * n)
    v = np.real(np.fft.ifft2(f * np.exp(-((kx / fx) ** 2 + (ky / fy) ** 2) / 2)))
    return v / (np.abs(v).max() + 1e-9)


def save(name, a, q=82):
    im = Image.fromarray(np.clip(a * 255 + 0.5, 0, 255).astype(np.uint8), "RGB" if a.ndim == 3 else "L").convert("RGB")
    p = os.path.join(OUT, "rr_%s.webp" % name); im.save(p, quality=q, method=6); print("%-18s %6.1f KB" % (name, os.path.getsize(p) / 1024))


def normal(name, h, k, q=80):
    """a height picture (0..1) as a normal map, k = steepness; three.js reads green up"""
    dx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * k; dy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * k
    l = np.sqrt(dx * dx + dy * dy + 1); save(name + "_nor", np.dstack([-dx / l, dy / l, 1 / l]) * 0.5 + 0.5, q)


def grid(cols, rows, px, stagger=0.0):
    """tiles over the picture: which tile each pixel is in, and how near a joint it is (1 on it)"""
    y, x = np.mgrid[0:N, 0:N] + 0.5; row = np.floor(y / N * rows).astype(int)
    xs = (x / N * cols + (row % 2) * stagger) % cols; col = np.floor(xs).astype(int)
    fx, fy = xs - np.floor(xs), y / N * rows - row
    d = np.minimum(np.minimum(fx, 1 - fx) * N / cols, np.minimum(fy, 1 - fy) * N / rows)
    return row * cols + col, np.clip(px - d + 0.5, 0, 1), d


def each(rs, ids, spread):
    v = rs.uniform(-1, 1, ids.max() + 1) * spread; return v[ids]


def mix(a, c, m):
    return a * (1 - m[..., None]) + np.asarray(c)[None, None] * m[..., None]


rs = np.random.RandomState(140)
# white porcelain, 1.2 x 0.6 m tiles with a thin grey joint, a faint vein: 2.4 m
ids, j, d = grid(2, 4, 0.55)
vein = np.exp(-(noise(rs, 5, 9) * 14) ** 2) * (noise(rs, 6, 6) > 0.12)
v = 0.945 + each(rs, ids, 0.012) + 0.008 * noise(rs, 40, 40) + 0.006 * noise(rs, 200, 200) - 0.035 * vein
save("porcelain_diff", mix(np.dstack([v, v * 0.995, v * 0.982]), (0.60, 0.59, 0.57), j * 0.9), 82)
edge = np.clip(d / 2.2, 0, 1); normal("porcelain", edge * 0.5 + 0.02 * noise(rs, 6, 6), 1.1)
save("porcelain_rough", np.clip(0.42 + 0.10 * noise(rs, 9, 9) + each(rs, ids, 0.03) + 0.5 * j, 0, 1), 70)

# the 0.6 m tile's joint, relief and gloss: the offices' grey one, 2.4 m
ids4, j4, d4 = grid(4, 4, 0.5)
edge4 = np.clip(d4 / 2.0, 0, 1); normal("tile60", edge4 * 0.5 + 0.03 * noise(rs, 8, 8), 1.0)
save("tile60_rough", np.clip(0.52 + 0.10 * noise(rs, 10, 10) + each(rs, ids4, 0.05) + 0.4 * j4, 0, 1), 70)
# the offices' matt grey tile, 0.6 x 0.6 m
v = 0.50 + each(rs, ids4, 0.013) + 0.022 * noise(rs, 12, 12) + 0.020 * noise(rs, 90, 90) + 0.022 * noise(rs, 230, 230)
save("greytile_diff", mix(np.dstack([v * 1.015, v, v * 0.972]), (0.34, 0.33, 0.32), j4 * 0.75), 80)

# the cafe stairs' wall, combed plaster (fans of a trowel): 1.6 m
yv, xv = np.mgrid[0:N, 0:N] / N; h = np.zeros((N, N)); cell = 10
for cy in range(cell):
    for cx in range(cell):
        ox, oy, a = (cx + rs.uniform(.2, .8)) / cell, (cy + rs.uniform(.2, .8)) / cell, rs.uniform(0, 6.28)
        dx, dy = (xv - ox + .5) % 1 - .5, (yv - oy + .5) % 1 - .5; r = np.hypot(dx, dy); w = np.clip(1 - r / 0.095, 0, 1) ** 0.6
        t = np.sin((np.hypot(dx + .05 * np.cos(a), dy + .05 * np.sin(a))) * 420) * w; h = np.where(w > 0.02, h * (1 - w) + t * w, h)
v = 0.80 + 0.10 * h + 0.02 * noise(rs, 200, 200); save("comb_diff", np.dstack([v * 0.985, v, v * 0.99]), 66)
normal("comb", h * 0.35, 1.0, 66)

# the Board Room's carpet: planks of 0.25 x 1 m laid herringbone, dark grey-brown yarn in long broken streaks: 2 m
yy, xx = np.mgrid[0:N, 0:N]; i, j = xx // 64, yy // 64; k = (i - j) % 8; flat = k < 4
one = lambda a, b: noise(rs, a, b) + 0.75 * noise(rs, a * 2.6, b * 1.8) + 0.4 * noise(rs, a * 7, b * 1.2)
H1, V1 = one(5, 150), one(150, 5)
pid = np.where(flat, (j * 5 + ((i - k) % 8) * 3) % 23, 40 + (i * 7 + ((j + k) % 8) * 5) % 29); st = np.where(flat, np.roll(H1, 37, 0), V1)
edge = np.minimum(np.where(flat, np.minimum(yy % 64, 63 - yy % 64), np.minimum(xx % 64, 63 - xx % 64)), 3) / 3.0
v = 0.235 + 0.125 * st + each(rs, pid, 0.018) - 0.03 * (1 - edge) + 0.02 * noise(rs, 230, 230)
save("carpet_diff", np.dstack([v * 1.03, v * 0.965, v * 0.93]), 58)

# the cafe's stone wall: grey stone blocks of many lengths in courses of 0.2 m, some standing out, some back: 2 x 2 m
ids = np.zeros((N, N), int); joint = np.zeros((N, N)); n = 1
for row in range(10):
    y0, y1 = round(row * N / 10), round((row + 1) * N / 10); x, off = 0, int(rs.randint(0, N))
    while x < N:
        w = int(rs.randint(30, 98)); w = N - x if N - x - w < 30 else w
        cols = (np.arange(x, x + w) + off) % N; half = w > 60 and rs.rand() < 0.3
        for (a, b) in ([(y0, (y0 + y1) // 2), ((y0 + y1) // 2, y1)] if half else [(y0, y1)]):
            for c in cols: ids[a:b, c] = n
            joint[a, cols] = 1; joint[a:b, cols[0]] = 1; n += 1
        x += w
out = rs.rand(n)[ids]; soft = noise(rs, 9, 13); fine = noise(rs, 120, 120); vein = noise(rs, 60, 10)
near = np.maximum.reduce([joint, np.roll(joint, 1, 0) * 0.6, np.roll(joint, 1, 1) * 0.6])
v = 0.56 + 0.13 * (out - 0.5) + 0.09 * soft + 0.05 * fine + 0.045 * vein - 0.2 * near
save("stonewall_diff", np.dstack([v * 1.02, v * 0.985, v * 0.93]), 66)
normal("stonewall", out * 0.55 + 0.12 * soft + 0.1 * fine - 0.3 * near, 1.5, 62)

# the basement's brick wall: terracotta all over, courses of 0.1 m, every second brick standing a little out: 1.6 m
yy, xx = np.mgrid[0:N, 0:N]; row = yy // 32; bx = (xx + (row % 2) * 32) % N; col = bx // 32; fx, fy = bx % 32, yy % 32; stands = (col + row // 2) % 2 == 0
joint = ((fx < 1) & ~stands) | (fy < 1); under = (fy < 5) & (np.roll(np.roll(stands, 32, 0), 0, 1)) & ~stands; soft = noise(rs, 7, 7); fine = noise(rs, 110, 110)
v = 1 + 0.035 * soft + 0.03 * fine + 0.02 * stands - 0.10 * joint - 0.42 * under * (1 - fy / 7.0) + 0.10 * (stands & (fy < 3))
save("brick_diff", np.dstack([0.80 * v, 0.455 * v, 0.325 * v]), 66)
normal("brick", stands * 0.5 - 0.35 * joint + 0.05 * fine + 0.05 * soft, 1.3, 62)
