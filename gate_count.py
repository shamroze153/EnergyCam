"""Everybody through each campus's gate, counted at a line -- no names.

21 Dec, Shamroze (on the front door: 64 in the office, but In 15 / Out 12):
"count does not match ... in entrance of both offices we can do in out,
measure on entry strictly", then "na pehchano, in out to theek batao ...
entrance pe line draw karo, gate se bahar out hai, gate ke andar in hai".

The In / Out card before this counted only the people a camera knew by
face, so it could never add up to the head count. This counts bodies: a
turnstile camera's small stream, people found about RATE times a second
(YOLO nano, its own), each followed from look to look, and a crossing is
one person who walks the length of the clear way just inside the
turnstile: away from it = IN, towards it = OUT. Standing at the turnstile
counts nothing.

What it is not: a headcount of the building (another door, or a car into
the basement, is not at this line), and not anybody's identity -- no face
is read here.

Writes people/gate/<date>.csv (a row per crossing: time, campus, way) and
a small picture per crossing under people/gate/<date>/ for checking by
eye (git-ignored, this laptop only, KEEP_DAYS), and the day's totals to
the progress_days row "_gate" for the page. A restart carries on from the
day's rows; each campus says since when it has been counted today.
"""
import csv
import json
import os
import threading
import time
from datetime import datetime

CODE = "_gate"
OUT = os.path.join("people", "gate")
KEEP_DAYS = 3
RATE = 6.0               # looks a second
SIZE = 480               # the detector's side (the crop only)
CONF = 0.35
MODEL = "yolov8n.pt"
GONE = 2.0               # s unseen before a track is let go (a body behind
#                          the turnstile for a moment is the same person)
PUBLISH = 60             # s between the page's updates

# Off until the lines below are fitted on a recording and checked crossing
# by crossing: a wrong count is worse than none.
READY = False

# Each gate, in fractions of the frame (the small and main streams have the
# same view). The count is taken on the clear way just inside the
# turnstile, not at the turnstile itself: a guard stands there, and a
# passer behind the guard is lost for a moment (21 Dec's recording).
#   way:   from the turnstile (0) to well inside (1), on the floor
#   lane:  feet outside this are not on the way
#   crop:  the part of the picture people are looked for in
# A person's place is the middle of the bottom of their box: their feet.
# IN:  they got to IN_AT along the way, from IN_FROM or nearer the gate;
# OUT: they got back to OUT_AT, from OUT_FROM or further in.
GATES = [
    {"campus": "140-H", "recorder": "nvr1", "channel": 17,
     "way": [(0.52, 0.71), (0.45, 1.0)],
     "lane": [(0.25, 0.60), (0.66, 0.60), (0.66, 1.01), (0.15, 1.01)],
     "crop": (0.15, 0.25, 0.75, 1.0)},
    {"campus": "141-C/D", "recorder": "cd_nvr2", "channel": 6,
     "way": [(0.47, 0.60), (0.75, 0.29)],
     "lane": [(0.40, 0.30), (0.95, 0.10), (1.0, 0.45), (0.60, 0.75),
              (0.44, 0.75)],
     "crop": (0.1, 0.05, 1.0, 1.0)},
]
IN_AT, IN_FROM = 0.86, 0.62
OUT_AT, OUT_FROM = 0.30, 0.60
FAR = 0.25               # and moved at least this much of the way


# ------------------------------------------------------------- the counting

def inside_poly(x, y, poly):
    """Is (x, y) in the polygon (ray casting)."""
    n, hit = len(poly), False
    j = n - 1
    for i in range(n):
        xi, yi = poly[i]
        xj, yj = poly[j]
        if (yi > y) != (yj > y) and \
                x < (xj - xi) * (y - yi) / ((yj - yi) or 1e-9) + xi:
            hit = not hit
        j = i
    return hit


def along(box, w, h, gate):
    """How far along the gate's way the person's feet are (0 at the
    turnstile, 1 well inside), or None when they are off it."""
    x1, y1, x2, y2 = box
    fx, fy = (x1 + x2) / 2.0 / w, min(y2, h) / float(h)
    if not inside_poly(fx, fy, gate["lane"]):
        return None
    (ax, ay), (bx, by) = gate["way"]
    # in pixels, so a step across and a step down count alike
    dx, dy = (bx - ax) * w, (by - ay) * h
    return ((fx - ax) * w * dx + (fy - ay) * h * dy) / (dx * dx + dy * dy)


def iou(a, b):
    ix = max(0.0, min(a[2], b[2]) - max(a[0], b[0]))
    iy = max(0.0, min(a[3], b[3]) - max(a[1], b[1]))
    inter = ix * iy
    union = ((a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1])
             - inter)
    return inter / union if union > 0 else 0.0


class Counter:
    """Follows the people in one gate's looks and says when each crosses."""

    def __init__(self, gate, sure=2):
        self.gate = gate
        self.sure = sure        # looks in a row on a side before it counts
        self.tracks = []
        self.next = 1

    def look(self, boxes, w, h, t):
        """One look's person boxes at time t (seconds): the crossings it
        settles, [("in" / "out", box, track)]."""
        done = []
        self.tracks = [k for k in self.tracks if t - k["t"] <= GONE]
        pairs = []
        for i, b in enumerate(boxes):
            for j, k in enumerate(self.tracks):
                lb = k["box"]
                hb, hk = max(b[3] - b[1], 1.0), max(lb[3] - lb[1], 1.0)
                size, gap = min(hb, hk), max(0.0, t - k["t"])
                # the same person is about as tall as a moment ago (a body
                # half hidden by the turnstile included)
                if max(hb, hk) / size > 1.6 + 0.3 * gap:
                    continue
                far = (((b[0] + b[2]) - (lb[0] + lb[2])) ** 2
                       + ((b[1] + b[3]) - (lb[1] + lb[3])) ** 2) ** 0.5 / 2
                # a person walks at most about their own height a second
                # (21 Dec's recording: one who had come in and left the
                # picture was followed onto another standing at the door,
                # 1.2 of a height away, and counted OUT)
                reach = size * (0.3 + 0.9 * gap)
                over = iou(b, lb)
                if far < reach or (over > 0.3 and gap < 0.6):
                    pairs.append((over - far / (2.0 * size), i, j))
        used_b, used_k = set(), set()
        for _, i, j in sorted(pairs, reverse=True):
            if i in used_b or j in used_k:
                continue
            used_b.add(i)
            used_k.add(j)
            k = self.tracks[j]
            k["box"], k["t"] = boxes[i], t
            got = self._move(k, along(boxes[i], w, h, self.gate))
            if got:
                done.append((got, boxes[i], k))
        for i, b in enumerate(boxes):
            if i in used_b:
                continue
            k = {"id": self.next, "box": b, "t": t, "born": t, "last": None,
                 "lo": None, "hi": None, "hits": 0}
            self.next += 1
            self._move(k, along(b, w, h, self.gate))
            self.tracks.append(k)
        return done

    def _move(self, k, u):
        """The track's place on the way after this look; "in" / "out" when
        it has gone the length of it. lo / hi: the nearest to the gate and
        the furthest in since it was first seen, or since it last crossed;
        a crossing needs `sure` looks at its end."""
        if u is None:
            return None
        k["lo"] = u if k["lo"] is None else min(k["lo"], u)
        k["hi"] = u if k["hi"] is None else max(k["hi"], u)
        way = None
        if u >= IN_AT and k["lo"] <= IN_FROM and u - k["lo"] >= FAR:
            way = "in"
        elif u <= OUT_AT and k["hi"] >= OUT_FROM and k["hi"] - u >= FAR:
            way = "out"
        if way is None:
            k["hits"] = 0
            return None
        k["hits"] += 1
        if k["hits"] < self.sure:
            return None
        k["hits"], k["last"], k["lo"], k["hi"] = 0, way, u, u
        return way


# --------------------------------------------------------------- the store

def day_path(day, out=OUT):
    return os.path.join(out, "%s.csv" % day)


def write(now, campus, way, out=OUT):
    path = day_path(now.strftime("%Y-%m-%d"), out)
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    new = not os.path.exists(path)
    with open(path, "a", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        if new:
            w.writerow(["time", "campus", "way"])
        w.writerow([now.strftime("%H:%M:%S"), campus, way])


def started(day, campus, since, out=OUT):
    """Remember when a campus's count began today (kept across restarts)."""
    path = os.path.join(out, "%s_since.json" % day)
    try:
        with open(path, encoding="utf-8") as fh:
            d = json.load(fh)
    except (OSError, ValueError):
        d = {}
    if campus not in d:
        d[campus] = since
        os.makedirs(out, exist_ok=True)
        with open(path, "w", encoding="utf-8") as fh:
            json.dump(d, fh)
    return d


def totals(day, out=OUT):
    """{campus: {"in", "out", "last", "since", "hours": {h: [in, out]}}}."""
    res = {}
    try:
        with open(os.path.join(out, "%s_since.json" % day),
                  encoding="utf-8") as fh:
            since = json.load(fh)
    except (OSError, ValueError):
        since = {}
    for c, s in since.items():
        res[c] = {"in": 0, "out": 0, "last": "", "since": s, "hours": {}}
    try:
        with open(day_path(day, out), newline="", encoding="utf-8") as fh:
            rows = list(csv.DictReader(fh))
    except OSError:
        rows = []
    for r in rows:
        c = res.setdefault(r["campus"], {"in": 0, "out": 0, "last": "",
                                         "since": r["time"][:5],
                                         "hours": {}})
        if r["way"] not in ("in", "out"):
            continue
        c[r["way"]] += 1
        c["last"] = max(c["last"], r["time"])
        h = c["hours"].setdefault(str(int(r["time"][:2])), [0, 0])
        h[0 if r["way"] == "in" else 1] += 1
    return res


UPSERT = ("INSERT INTO progress_days (day, code, payload, updated_at)"
          " VALUES (%s, %s, %s::jsonb, now())"
          " ON CONFLICT (day, code) DO UPDATE SET payload = %s::jsonb,"
          " updated_at = now()")


def publish(connect, now, out=OUT):
    """The day's totals to the page's row; never raises."""
    try:
        day = now.strftime("%Y-%m-%d")
        j = json.dumps({"at": now.isoformat(), "campus": totals(day, out)})
        conn = connect()
        try:
            cur = conn.cursor()
            cur.execute(UPSERT, (day, CODE, j, j))
            conn.commit()
            cur.close()
        finally:
            conn.close()
        return True
    except Exception:                                       # noqa: BLE001
        return False


# --------------------------------------------------------------- the watch

def find(frame, model, gate, conf=CONF):
    """The people in the gate's part of the picture: [[x1, y1, x2, y2,
    conf]] in the whole frame's pixels. Only the crop is searched (CPU)."""
    h, w = frame.shape[:2]
    a, b, c, d = gate["crop"]
    x0, y0 = int(a * w), int(b * h)
    part = frame[y0:int(d * h), x0:int(c * w)]
    res = model.predict(part, classes=[0], conf=conf, imgsz=SIZE,
                        verbose=False)[0]
    out = []
    for r in res.boxes:
        x1, y1, x2, y2 = (float(v) for v in r.xyxy[0])
        out.append([x1 + x0, y1 + y0, x2 + x0, y2 + y0, float(r.conf[0])])
    return out


class Watch(threading.Thread):
    """One gate's camera, round the clock; the small stream, so the main
    stream and the loop are left alone."""

    def __init__(self, gate, url, connect=None, clock=None):
        super().__init__(daemon=True, name="gate-%s" % gate["campus"])
        self.gate, self.url, self.connect = gate, url, connect
        self.clock = clock or (lambda: datetime.now().astimezone())
        self.counter = Counter(gate)
        self.stop_flag = False
        self.crossings = 0
        self.last_pub = 0.0

    def run(self):
        import cv2
        from ultralytics import YOLO
        try:
            model = YOLO(MODEL)
        except Exception:                                   # noqa: BLE001
            return
        wait = 30
        while not self.stop_flag:
            cap = cv2.VideoCapture(self.url, cv2.CAP_FFMPEG, [
                cv2.CAP_PROP_OPEN_TIMEOUT_MSEC, 8000,
                cv2.CAP_PROP_READ_TIMEOUT_MSEC, 8000])
            if not cap.isOpened():
                cap.release()
                time.sleep(wait)
                wait = min(wait * 2, 600)
                continue
            wait, last, misses = 30, 0.0, 0
            now = self.clock()
            started(now.strftime("%Y-%m-%d"), self.gate["campus"],
                    now.strftime("%H:%M"))
            while not self.stop_flag:
                if not cap.grab():
                    misses += 1
                    if misses > 80:
                        break
                    time.sleep(0.05)
                    continue
                misses = 0
                if time.time() - last < 1.0 / RATE:
                    continue
                last = time.time()
                ok, frame = cap.retrieve()
                if not ok or frame is None:
                    continue
                try:
                    self.look(frame, model)
                except Exception:                           # noqa: BLE001
                    pass
                self._publish()
            cap.release()

    def look(self, frame, model):
        h, w = frame.shape[:2]
        boxes = [tuple(b[:4]) for b in find(frame, model, self.gate)]
        for way, box, _ in self.counter.look(boxes, w, h, time.time()):
            now = self.clock()
            write(now, self.gate["campus"], way)
            self.crossings += 1
            self._picture(frame, box, now, way)

    def _picture(self, frame, box, now, way):
        """A small picture of the crossing, for checking by eye (local)."""
        import cv2
        h, w = frame.shape[:2]
        x1, y1, x2, y2 = box
        px, py = 0.3 * (x2 - x1), 0.15 * (y2 - y1)
        crop = frame[int(max(0, y1 - py)):int(min(h, y2 + py)),
                     int(max(0, x1 - px)):int(min(w, x2 + px))]
        if not crop.size:
            return
        folder = os.path.join(OUT, now.strftime("%Y-%m-%d"))
        os.makedirs(folder, exist_ok=True)
        k = 200.0 / crop.shape[1]
        cv2.imwrite(os.path.join(folder, "%s_%s_%s.jpg" % (
            now.strftime("%H%M%S"), "".join(
                c if c.isalnum() else "_" for c in self.gate["campus"]), way)),
            cv2.resize(crop, None, fx=k, fy=k))

    def _publish(self):
        if self.connect is None or time.time() - self.last_pub < PUBLISH:
            return
        self.last_pub = time.time()
        publish(self.connect, self.clock())
        tidy()


def tidy(out=OUT, keep=KEEP_DAYS):
    """Old days' pictures and rows let go (local)."""
    import shutil
    try:
        names = sorted(os.listdir(out))
    except OSError:
        return
    days = sorted({n[:10] for n in names if n[:4].isdigit()})
    for d in days[:-keep]:
        for n in names:
            if n.startswith(d):
                p = os.path.join(out, n)
                try:
                    shutil.rmtree(p) if os.path.isdir(p) else os.remove(p)
                except OSError:
                    pass


def start(recorders, build_url, connect=None, gates=GATES):
    """A watch per gate (room_loop.main); returns how many started, never
    raises."""
    n = 0
    if not READY:
        return 0
    try:
        for g in gates:
            rec = recorders.get(g["recorder"])
            if not rec or not rec.get("user"):
                continue
            url = build_url(rec["host"], g["channel"], rec["user"],
                            rec["password"], False,
                            rec.get("brand", "hikvision"))
            Watch(g, url, connect).start()
            n += 1
    except Exception:                                       # noqa: BLE001
        pass
    return n
