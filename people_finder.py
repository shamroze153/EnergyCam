"""The people in a picture, found on the laptop's own graphics.

22 Dec 2026. Counted by eye first (docs/truth.md), YOLOv8s on the processor
found 61 of 71 people and took 0.8 s a picture. YOLO26m, run by OpenVINO on
the Intel graphics, takes 0.2 s, misses fewer and takes a third of the empty
night chairs for people. Over 295 day pictures the two were put side by side
and the boxes only one of them drew looked at blind: 36 of the new one's 43
were real people, 14 of the old one's 27.

A Finder stands where a YOLO model stood. privacy_blur.people_boxes asks it
for people(); anything else the loop wants of a model -- phones and screens
near a desk, the blur's classes -- goes to the YOLOv8 it always went to, made
only when first asked for. The graphics failing is no reason to stop: that
picture is read by YOLOv8, and after FAILS in a row every one is.

    python people_finder.py --export   once a machine: makes the networks
                                       from models/people/yolo26m.pt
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

_nets = {}
_lock = threading.Lock()


def _folder(shape):
    return os.path.join(FOLDER, "yolo26m_%dx%d_openvino_model" % shape)


def ready():
    """The networks have been made on this machine."""
    return all(glob.glob(os.path.join(_folder(s), "*.xml")) for s in SHAPES)


def sheet(frame, shape):
    """The picture on a grey sheet of the network's size: (sheet, scale,
    left, top)."""
    import cv2
    import numpy as np
    h, w = frame.shape[:2]
    k = min(shape[0] / float(h), shape[1] / float(w))
    nh, nw = max(1, int(round(h * k))), max(1, int(round(w * k)))
    top, left = (shape[0] - nh) // 2, (shape[1] - nw) // 2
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


class _Net:
    """One network on the Intel graphics; a request of its own a thread."""

    def __init__(self, shape):
        import openvino
        core = openvino.Core()
        if not any(d.startswith("GPU") for d in core.available_devices):
            raise RuntimeError("no Intel graphics")
        self.net = core.compile_model(
            glob.glob(os.path.join(_folder(shape), "*.xml"))[0], "GPU",
            {"PERFORMANCE_HINT": "LATENCY"})
        self.local = threading.local()

    def __call__(self, img):
        import numpy as np
        if not hasattr(self.local, "req"):
            self.local.req = self.net.create_infer_request()
        x = img[:, :, ::-1].transpose(2, 0, 1)[None].astype(np.float32)
        return self.local.req.infer({0: x / 255.0})[self.net.output(0)][0]


def net(shape):
    """The network of that size, made once for the whole process."""
    with _lock:
        if shape not in _nets:
            _nets[shape] = _Net(shape)
        return _nets[shape]


class Finder:
    """See the top. make_slow: makes the YOLOv8; get: shape -> network."""

    def __init__(self, make_slow, get=net):
        self._make, self._get = make_slow, get
        self._slow, self._mine = None, threading.Lock()
        self.failed = 0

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
            shape = shape_for(frame)
            img, k, left, top = sheet(frame, shape)
            h, w = frame.shape[:2]
            got = read(self._get(shape)(img), k, left, top, w, h, conf)
        except Exception as e:                              # noqa: BLE001
            self.failed += 1
            print(">> the graphics' people finder failed (%s)%s" % (
                type(e).__name__, "; YOLOv8 from here on"
                if self.failed >= FAILS else ""), flush=True)
            return None
        self.failed = 0
        return got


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
    for shape in SHAPES:
        if glob.glob(os.path.join(_folder(shape), "*.xml")):
            continue
        made = YOLO(WEIGHTS).export(format="openvino", imgsz=shape, half=True)
        shutil.move(str(made), _folder(shape))
        print("made", _folder(shape))


if __name__ == "__main__":
    os.chdir(os.path.dirname(os.path.abspath(__file__)))
    if "--export" in sys.argv[1:]:
        export()
    else:
        from dotenv import load_dotenv
        load_dotenv()
        print(type(load()).__name__)
