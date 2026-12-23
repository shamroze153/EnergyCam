"""The people in a picture, found on the laptop's own graphics.

22 Dec 2026. Counted by eye first (docs/truth.md), YOLOv8s on the processor
found 61 of 71 people and took 0.8 s a picture. YOLO26m, run by OpenVINO on
the Intel graphics, takes 0.2 s, misses fewer and takes a third of the empty
night chairs for people. Over 295 day pictures the two were put side by side
and the boxes only one of them drew looked at blind: 36 of the new one's 43
were real people, 14 of the old one's 27.

A Finder stands where a YOLO model stood. privacy_blur.people_boxes asks it
for people(), and since 23 Dec the blur asks it for things(): the very YOLOv8s
that has always found what is blurred, run by OpenVINO on the graphics too
(the same boxes, a tenth of the time). YOLO26m alone does not do
for the blur: of 370 people YOLOv8s blurred in 240 pictures it left some ten
real ones clear. So both are asked. Anything else the loop wants of a model
goes to YOLOv8 on the processor, made only when first asked for: with it comes
PyTorch, half a gigabyte. The graphics failing is no reason to stop: that
picture is read by YOLOv8, and after FAILS in a row every one is.

    python people_finder.py --export   once a machine: makes the networks
                                       from models/people/yolo26m.pt and
                                       yolov8s.pt
    python people_finder.py            says which finder this machine uses

ENERGYCAM_DETECTOR in .env (yolov8s.pt, yolov8n.pt) goes back to YOLOv8.
"""
import glob
import hashlib
import os
import sys
import threading

FOLDER = os.path.join("models", "people")
WEIGHTS = os.path.join(FOLDER, "yolo26m.pt")
# github.com/ultralytics/assets, release v8.4.0
SHA256 = "401cea9ab23ad19246ff7744859816bc599f350e93c9dd30367b6f0a0745d0b7"
# height, width: a camera's picture, and a square one for the zoomed tiles
SHAPES = ((736, 1280), (1280, 1280))
PERSON = 0
FAILS = 3
# privacy_blur's network, in the square size alone: a wide picture is as large
# in it as in the wide one, and each network holds 300 to 500 MB
BLUR = "yolov8s"
BLUR_SHAPE = (1280, 1280)

# Somebody faint (22 Dec). Over 130 day pictures the finder at 0.25 saw 344
# people, nearly all of them real, and missed 38 that a second look in some
# other way found: heads over a monitor, dark clothes on a dark chair, faces
# at the edge. Judged by eye, one by one: by day, beside somebody sure, a
# faint one (BESIDE) or one sure in the mirrored picture (MIRROR) is real
# nine times in ten; and a very faint one (FAINT) where somebody sure sat
# minutes ago always was. Together 26 of the 38, for 6 that were not. Alone
# in a room a faint one stays out: a chair must not make a room occupied.
FAINT = 0.10
BESIDE = 0.18
MIRROR = 0.25
SURE = 0.25
SAME = 0.35                  # IoU: the same place
REMEMBER = 12 * 60.0         # s that somebody sure is remembered
COUNTED = 0.30               # what a faint one is written down as: at a desk
#                              progress_data counts notes from 0.30
# A room's stricter bar at night was set for YOLOv8, which took empty chairs
# for people at up to 0.5. On 354 night pictures (20-22 Dec) this finder drew
# nothing at 0.25 or more that was not a person; a bar of 0.55 would only
# hide whoever works late behind a chair.
NIGHT_BAR = 0.30
# A room about to be read empty (23 Dec). Of 336 day pictures of the AC rooms in
# which this finder drew nobody at all, YOLOv8s was sure (ALONE) of somebody in 8:
# six were people (from behind, in the dark, cut by the picture's edge), the other
# two one bag, the same both times. A bar lower it is chairs and glass. So by day
# it is asked too, there and nowhere else: a room called empty with somebody in it
# is an AC switched off over their head.
ALONE = 0.55

_nets = {}
_lock = threading.Lock()


def _folder(shape, name="yolo26m"):
    return os.path.join(FOLDER, "%s_%dx%d_openvino_model" % ((name,) + shape))


def ready(name="yolo26m", shapes=SHAPES):
    """The networks have been made on this machine."""
    return all(glob.glob(os.path.join(_folder(s, name), "*.xml"))
               for s in shapes)


def sheet(frame, shape, grid=0):
    """The picture on a grey sheet of the network's size: (sheet, scale,
    left, top). grid: laid on the network's squares of that many pixels as
    on a sheet cut to the picture (ultralytics' way): a box near the bar
    hangs on it."""
    import cv2
    import numpy as np
    h, w = frame.shape[:2]
    k = min(shape[0] / float(h), shape[1] / float(w))
    nh, nw = max(1, int(round(h * k))), max(1, int(round(w * k)))
    top, left = (shape[0] - nh) // 2, (shape[1] - nw) // 2
    if grid:
        top, left = (((have - n) // 2 // grid) * grid + (-n % grid) // 2
                     for have, n in ((shape[0], nh), (shape[1], nw)))
    out = np.full((shape[0], shape[1], 3), 114, np.uint8)
    out[top:top + nh, left:left + nw] = cv2.resize(frame, (nw, nh))
    return out, k, left, top


def shape_for(frame):
    """The network that shows the picture larger, the wide one if alike."""
    h, w = frame.shape[:2]
    return max(SHAPES, key=lambda s: (round(min(s[0] / float(h),
                                                s[1] / float(w)), 3),
                                      -s[0]))


def read(rows, k, left, top, w, h, conf):
    """The network's rows (x1, y1, x2, y2, sure, class) as people in the
    picture's own pixels: [(x1, y1, x2, y2, sure)], surest first. Pure."""
    out = []
    for x1, y1, x2, y2, s, c in rows:
        if int(c) != PERSON or s < conf:
            continue
        a, b = max(0.0, (x1 - left) / k), max(0.0, (y1 - top) / k)
        d, e = min(float(w), (x2 - left) / k), min(float(h), (y2 - top) / k)
        if d - a >= 1 and e - b >= 1:
            out.append((int(round(a)), int(round(b)), int(round(d)),
                        int(round(e)), float(s)))
    return sorted(out, key=lambda t: -t[4])


def read_v8(raw, k, left, top, w, h, conf, classes, same=0.7):
    """YOLOv8's raw table (4 + 80 rows: middle, size, sure of each class; a
    column a box) as [(x1, y1, x2, y2, sure, class)] in the picture's own
    pixels, the way ultralytics reads it: a box's best class, then of boxes
    of one class that overlap by `same` the surest. Pure."""
    import numpy as np
    cls = raw[4:].argmax(0)
    sure = raw[4:].max(0)
    keep = (sure >= conf) & np.isin(cls, list(classes))
    m, cls, sure = raw[:4, keep], cls[keep], sure[keep]
    x1 = np.clip((m[0] - m[2] / 2 - left) / k, 0, w)
    y1 = np.clip((m[1] - m[3] / 2 - top) / k, 0, h)
    x2 = np.clip((m[0] + m[2] / 2 - left) / k, 0, w)
    y2 = np.clip((m[1] + m[3] / 2 - top) / k, 0, h)
    out = []
    for i in np.argsort(-sure, kind="stable"):
        b = (float(x1[i]), float(y1[i]), float(x2[i]), float(y2[i]),
             float(sure[i]), int(cls[i]))
        if all(o[5] != b[5] or iou(o, b) <= same for o in out):
            out.append(b)
    return out


def iou(a, b):
    x = max(0.0, min(a[2], b[2]) - max(a[0], b[0]))
    y = max(0.0, min(a[3], b[3]) - max(a[1], b[1]))
    u = ((a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1])
         - x * y)
    return x * y / u if u > 0 else 0.0


def _on(a, b):
    """The two are one person: they overlap, or one's middle is in the
    other."""
    def mid(p, q):
        x, y = (p[0] + p[2]) / 2.0, (p[1] + p[3]) / 2.0
        return q[0] <= x <= q[2] and q[1] <= y <= q[3]
    return iou(a, b) >= 0.3 or mid(a, b) or mid(b, a)


def faint(low, mirrored, sure, before):
    """The faint people to count beside `sure` (the ones counted). low: the
    picture's boxes from FAINT up; mirrored: the mirrored picture's, turned
    back; before: boxes of people sure here in the last minutes. Pure."""
    want = []
    for b in low:
        if b[4] >= SURE:
            continue
        if (sure and b[4] >= BESIDE) or any(iou(b, p) >= SAME
                                            for p in before):
            want.append(b)
    if sure:
        want += [b for b in mirrored if b[4] >= MIRROR]
    out = []
    for b in sorted(want, key=lambda b: -b[4]):
        if not any(_on(b, k) for k in list(sure) + out):
            out.append(tuple(b[:4]) + (max(float(b[4]), COUNTED),))
    return out


class _Net:
    """One network on the Intel graphics; a request of its own a thread."""

    def __init__(self, shape, name="yolo26m"):
        import openvino
        core = openvino.Core()
        if not any(d.startswith("GPU") for d in core.available_devices):
            raise RuntimeError("no Intel graphics")
        self.net = core.compile_model(
            glob.glob(os.path.join(_folder(shape, name), "*.xml"))[0], "GPU",
            {"PERFORMANCE_HINT": "LATENCY"})
        self.local = threading.local()

    def __call__(self, img):
        import numpy as np
        if not hasattr(self.local, "req"):
            self.local.req = self.net.create_infer_request()
        x = img[:, :, ::-1].transpose(2, 0, 1)[None].astype(np.float32)
        return self.local.req.infer({0: x / 255.0})[self.net.output(0)][0]


def net(shape, name="yolo26m"):
    """The network of that size, made once for the whole process."""
    with _lock:
        if (name, shape) not in _nets:
            _nets[name, shape] = _Net(shape, name)
        return _nets[name, shape]


class Finder:
    """See the top. make_slow: makes the YOLOv8; get: shape -> network."""

    def __init__(self, make_slow, get=net):
        self._make, self._get = make_slow, get
        self._slow, self._mine = None, threading.Lock()
        self._last = threading.local()      # the picture read last, a thread
        self.failed = 0
        self.no_things = False              # the blur's network failed

    def slow(self):
        with self._mine:
            if self._slow is None:
                self._slow = self._make()
            return self._slow

    def __call__(self, *a, **k):
        return self.slow()(*a, **k)

    def predict(self, *a, **k):
        return self.slow().predict(*a, **k)

    def __getattr__(self, name):            # .names and the like
        if name.startswith("_"):
            raise AttributeError(name)
        return getattr(self.slow(), name)

    def people(self, frame, conf):
        """[(x1, y1, x2, y2, sure)], or None where the graphics cannot say
        (then the caller asks YOLOv8)."""
        if self.failed >= FAILS:
            return None
        try:
            h, w = frame.shape[:2]
            if getattr(self._last, "frame", None) is not frame:
                shape = shape_for(frame)
                img, k, left, top = sheet(frame, shape)
                rows = [r for r in self._get(shape)(img) if r[4] >= FAINT]
                self._last.frame, self._last.saw = frame, (rows, k, left, top)
            # asked again of the same picture at another bar: read once
            rows, k, left, top = self._last.saw
            got = read(rows, k, left, top, w, h, conf)
        except Exception as e:                              # noqa: BLE001
            self.failed += 1
            print(">> the graphics' people finder failed (%s)%s" % (
                type(e).__name__, "; YOLOv8 from here on"
                if self.failed >= FAILS else ""), flush=True)
            return None
        self.failed = 0
        return got

    def things(self, frame, classes, conf):
        """[(x1, y1, x2, y2, sure, class)]: what YOLOv8s finds of these
        classes, or None where it cannot be asked on the graphics (then the
        caller asks it on the processor: nothing goes out unblurred)."""
        import privacy_blur
        if self.no_things or privacy_blur.DETECTOR != BLUR + ".pt" \
                or not ready(BLUR, (BLUR_SHAPE,)):
            return None
        try:
            h, w = frame.shape[:2]
            img, k, left, top = sheet(frame, BLUR_SHAPE, 32)
            return read_v8(self._get(BLUR_SHAPE, BLUR)(img), k, left, top, w, h,
                           conf, classes)
        except Exception as e:                              # noqa: BLE001
            self.no_things = True
            print(">> the blur's network failed on the graphics (%s): on the "
                  "processor from here on" % type(e).__name__, flush=True)
            return None

    def alone(self, frame):
        """In a picture this finder saw nobody in: whoever YOLOv8s is sure of.
        In whole pixels, as every other box is (23 Dec: a drawing with one of
        these stopped verify_live)."""
        return [tuple(int(round(float(v))) for v in b[:4]) + (COUNTED,)
                for b in self.things(frame, [PERSON], ALONE) or []]

    def night_bar(self, bar):
        """A room's stricter bar at night, as this finder needs it."""
        return min(bar, NIGHT_BAR) if bar and self.failed < FAILS else bar

    def more(self, frame, sure, before):
        """faint() on this picture: a second look at it, and at its mirror
        where somebody sure is in it."""
        if not sure and not before:
            return []
        low = self.people(frame, FAINT) or []
        mirrored = []
        if sure and low:
            w = frame.shape[1]
            mirrored = [(w - b[2], b[1], w - b[0], b[3], b[4]) for b in
                        self.people(frame[:, ::-1].copy(), MIRROR) or []]
        return faint(low, mirrored, sure, before)


def load(weights=None):
    """The model for a tool that looks for people: a Finder where this
    machine has the networks, else YOLOv8 as before."""
    import privacy_blur
    weights = weights or privacy_blur.DETECTOR

    def yolo():
        from ultralytics import YOLO
        return YOLO(weights)
    if os.getenv("ENERGYCAM_DETECTOR") or not ready():
        return yolo()
    try:
        net(SHAPES[0])
    except Exception as e:                                  # noqa: BLE001
        print(">> no people finder on the graphics (%s): YOLOv8"
              % type(e).__name__, flush=True)
        return yolo()
    return Finder(yolo)


def export():
    """Make the networks from WEIGHTS, whose hash must be the one tried."""
    import shutil
    with open(WEIGHTS, "rb") as fh:
        if hashlib.sha256(fh.read()).hexdigest() != SHA256:
            raise SystemExit("%s is not the file that was tried" % WEIGHTS)
    os.environ["YOLO_AUTOINSTALL"] = "False"
    from ultralytics import YOLO
    for name, weights, shapes in (("yolo26m", WEIGHTS, SHAPES),
                                  (BLUR, BLUR + ".pt", (BLUR_SHAPE,))):
        for shape in shapes:
            to = _folder(shape, name)
            if glob.glob(os.path.join(to, "*.xml")):
                continue
            made = YOLO(weights).export(format="openvino", imgsz=shape,
                                        half=True)
            shutil.move(str(made), to)
            print("made", to)


if __name__ == "__main__":
    os.chdir(os.path.dirname(os.path.abspath(__file__)))
    if "--export" in sys.argv[1:]:
        export()
    else:
        from dotenv import load_dotenv
        load_dotenv()
        print(type(load()).__name__)
