"""Whoever sits at a desk, though the foot of their box is not where it was.

23 Dec 2026, night. A person is given to a desk by one point: the middle of
their box's lower edge, near the desk's own (progress_data.SEAT_REACH). But
that edge is where the desk, a screen or a chair's back hides them, and it
moves: somebody leaning back shows their legs, somebody leaning in only head
and shoulders. Looked at by eye in the kept frames, people sat in full view of
the camera, found by it (0.9 and all), and at no desk: their desk read "away".

Their head stays where it was. So a second step, for those the first one gave
to nobody: a free desk whose own sitters THAT DAY had a box like this one
(LIKE), with the head at the same height and place (TOP, SIDE), and nobody
standing (TALL). Then the note is read as if its foot were on the desk's point
(columns fx, fy), and everything after goes on as before.

One less like than that (MAYBE) is kept as `weak`: a hint. It makes nobody
sit down; it only says that the desk was not left between two looks with
somebody at it (progress_data.timeline).

What it was measured on is in docs/truth.md ("People at no desk").

Pure: pandas and numpy only. desks: [{code, recorder, channel, seat: [x, y]}].
"""
import numpy as np

LEAST = 8        # boxes of the day that make a desk's usual one
LIKE = 0.50      # overlap (IoU) with the most like of them, the mean of three
MAYBE = 0.40     # from here to LIKE: only a hint
TOP = 0.35       # of the usual height: how far the head may be up or down
SIDE = 0.50      # of the usual width: how far to a side
TALL = 1.9       # taller than this for its width: standing


def _iou(box, boxes):
    ix = np.clip(np.minimum(box[2], boxes[:, 2])
                 - np.maximum(box[0], boxes[:, 0]), 0, None)
    iy = np.clip(np.minimum(box[3], boxes[:, 3])
                 - np.maximum(box[1], boxes[:, 1]), 0, None)
    both = ix * iy
    area = (box[2] - box[0]) * (box[3] - box[1])
    return both / np.maximum(
        area + (boxes[:, 2] - boxes[:, 0]) * (boxes[:, 3] - boxes[:, 1])
        - both, 1e-6)


def _first(passes, near):
    """One person one desk, pass by pass, nearest first: {row: desk}. near:
    the notes by the desks, as a share of the reach (over 1: out of it)."""
    out, taken = {}, set()
    rows, cols = np.nonzero(near <= 1.0)
    for k in np.argsort(near[rows, cols], kind="stable"):
        i, j = int(rows[k]), int(cols[k])
        if i in out or (passes[i], j) in taken:
            continue
        out[i] = j
        taken.add((passes[i], j))
    return out, taken


def settle(day_notes, desks, radius, reach):
    """The day's notes with fx, fy, the point each is given to a desk by, and
    weak: whether that is only a hint."""
    n = day_notes.copy()
    n["fx"] = n["cx"].astype(float)
    n["fy"] = n["cy"].astype(float) + n["h"].astype(float) / 2.0
    by_cam = {}
    for d in desks or []:
        by_cam.setdefault((str(d["recorder"]), int(d["channel"])),
                          []).append([float(v) for v in d["seat"][:2]])
    fx, fy = n["fx"].to_numpy(copy=True), n["fy"].to_numpy(copy=True)
    weak = np.zeros(len(n), dtype=bool)
    where = {k: np.asarray(ix) for k, ix in n.groupby(
        ["recorder", "channel"]).indices.items()}
    for (rec, ch), seats in by_cam.items():
        ix = where.get((rec, ch))
        if ix is None or len(ix) < LEAST:
            continue
        g, seats = n.iloc[ix], np.asarray(seats)
        h, w = g["h"].to_numpy(float), g["w"].to_numpy(float)
        x, foot = fx[ix], fy[ix]
        boxes = np.stack([x - w / 2, foot - h, x + w / 2, foot], axis=1)
        r = np.maximum(radius * float(g["frame_w"].iloc[0]), reach * h)
        near = np.hypot(x[:, None] - seats[None, :, 0],
                        foot[:, None] - seats[None, :, 1]) / r[:, None]
        passes = g["time"].tolist()
        got, taken = _first(passes, near)
        own = {}
        for i, j in got.items():
            own.setdefault(j, []).append(i)
        usual = {j: (boxes[rows], np.median(boxes[rows], axis=0))
                 for j, rows in own.items() if len(rows) >= LEAST}
        pairs = []
        for i in range(len(g)):
            if i in got or h[i] > TALL * w[i]:
                continue
            for j, (mine, m) in usual.items():
                if (passes[i], j) in taken \
                        or abs(boxes[i, 1] - m[1]) > TOP * (m[3] - m[1]) \
                        or abs(x[i] - (m[0] + m[2]) / 2) > SIDE * (m[2] - m[0]):
                    continue
                like = float(np.sort(_iou(boxes[i], mine))[-3:].mean())
                if like >= MAYBE:
                    pairs.append((-like, i, j))
        done = set()
        for less, i, j in sorted(pairs):
            if i in done or (passes[i], j) in taken:
                continue
            done.add(i)
            taken.add((passes[i], j))
            fx[ix[i]], fy[ix[i]] = seats[j]
            weak[ix[i]] = -less < LIKE
    n["fx"], n["fy"], n["weak"] = fx, fy, weak
    return n
