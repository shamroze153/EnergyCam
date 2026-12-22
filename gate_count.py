"""Everybody through each campus's gate, counted at a line -- no names.

21 Dec, Shamroze (on the front door: 64 in the office, but In 15 / Out 12):
"count does not match ... in entrance of both offices we can do in out,
measure on entry strictly", then "na pehchano, in out to theek batao ...
entrance pe line draw karo, gate se bahar out hai, gate ke andar in hai".

The In / Out card before this counted only the people a camera knew by
face, so it could never add up to the head count. This counts bodies: a
gate camera's small stream, people found about RATE times a second (a YOLO
of its own, on the Intel graphics), each followed from look to look.
Both gates' lines are at the turnstile, as he asked. 140-H: the clear way
just inside it, walked away from it = IN, towards it = OUT. 141-C/D: from
the lobby's floor past the bar = IN, back into the lobby = OUT, and the
same round the low wall beside it, the way to the other building. Shamroze:
the gate is the only way in at both.

Checked by eye, every movement at the lines on six recordings (Friday 18
Dec 18:00-18:25; 21 Dec 09:45-10:10, 13:52-14:01, 14:44-14:51):
140-H 31 of 31, none wrong. 141 128 of 135, one wrong. 141 was first
counted at its street door: a guard leans on it all day, and in five
minutes seven of eleven were nobody.

No face is read here, and it is nobody's identity.

It runs in a process of its own, started and kept by the loop (Keeper):
stop that process and the loop starts it again within a minute, on the
code as it is then.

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

import let_pass

CODE = "_gate"
OUT = os.path.join("people", "gate")
KEEP_DAYS = 3
RATE = 6.0               # looks a second
SIZE = 480               # the detector's side (the crop only)
CONF = 0.40
MODEL = "yolov8n.pt"     # on the processor, where there is no FAST
# The small network on the laptop's Intel graphics: under 90 ms a look
# there (nano on the processor beside the loop: 170-250), and no wrong OUT
# on the recording where nano had one. Made once a machine, by
#   python gate_count.py --export
FAST_FROM = "yolov8s.pt"
FAST = os.path.join("models", "gate", "yolov8s_openvino_model")
MOVED = 40               # changed pixels (half size) that ask for a look
GONE = 2.0               # s unseen before a track is let go (a body behind
#                          the turnstile for a moment is the same person)
PUBLISH = 60             # s between the page's updates

# False = no counting: a camera moved means the lines below must be fitted
# on a recording again and checked crossing by crossing first.
READY = True

# Each gate, in fractions of the frame (the small and main streams have the
# same view).
#   way:   the direction people are measured along, on the floor: 0 to 1
#   lane:  feet outside this are not looked at
#   crop:  the part of the picture people are looked for in
#   in_at / in_from, out_at / out_from, far: see below, where a gate needs
#          its own
#   heads: the bar hides their legs: followed by the head (Counter.look)
#   lobby: between the line and the street (Counter._told)
#   bar:   the stretch of the way where people stop and are hidden: one lost
#          there is known again (Counter._again)
#   also:  more ways in, each with a line of its own; "by": "head" where
#          the feet are below the picture
# A person's place is the middle of the bottom of their box: their feet.
# IN:  they got to IN_AT along the way, from IN_FROM or nearer the gate;
# OUT: they got back to OUT_AT, from OUT_FROM or further in; or were lost
# sight of nearer the gate than "door", behind somebody beside them
# (Counter._gone).
# And their head went with them (HEAD): see Counter._went.
GATES = [
    # the clear way just inside the turnstile, not the turnstile itself: a
    # guard stands there, and a passer behind the guard is lost for a moment
    {"campus": "140-H", "recorder": "nvr1", "channel": 17,
     "way": [(0.52, 0.71), (0.45, 1.0)],
     "lane": [(0.25, 0.60), (0.66, 0.60), (0.66, 1.01), (0.15, 1.01)],
     "crop": (0.15, 0.25, 0.75, 1.0), "door": 0.45},
    # the turnstile's bar: from the lobby's floor to the paving beyond it,
    # and ("also") the way round the low wall to the other building. Never
    # the street door: a guard leans on it all day (21 Dec, 14:46-14:51:
    # seven wrong of eleven there; here none).
    {"campus": "141-C/D", "recorder": "cd_nvr2", "channel": 6,
     "way": [(238 / 640.0, 258 / 360.0), (306 / 640.0, 165 / 360.0)],
     "lane": [(0.29, 0.50), (0.47, 0.25), (0.81, 0.25), (0.81, 0.65),
              (0.585, 0.89), (0.47, 1.01), (0.29, 1.01)],
     "in_at": 1.0, "in_from": 0.30, "out_at": 0.22, "out_from": 0.90,
     "far": 0.40, "heads": True, "lobby": True, "bar": (0.25, 1.10),
     "also": [{"by": "head",
               "way": [(290 / 640.0, 150 / 360.0), (375 / 640.0, 215 / 360.0)],
               "lane": [(0.28, 0.65), (0.47, 0.69), (0.585, 0.87),
                        (0.84, 0.87), (0.84, 1.01), (0.28, 1.01)],
               "in_at": 0.90, "in_from": 0.50, "out_at": 0.45,
               "out_from": 0.80, "far": 0.35}],
     "crop": (0.23, 0.10, 0.78, 1.0)},
]
IN_AT, IN_FROM = 0.86, 0.62
OUT_AT, OUT_FROM = 0.30, 0.60
FAR = 0.25               # and moved at least this much of the way
FOLLOW = 0.6             # s: one unseen for longer is looked for no further off
BEHIND = 0.3             # of the way: one lost at the gate is not somebody seen
#                          this much further in (Counter.look)
HEAD = 0.115             # and the head too, this much of the picture's height
HEAD_NEAR, HEAD_PACE = 0.2, 0.9      # of their height: how far a head may be from
#                          where it was, at once and per second ("heads")
HOLD = 15.0              # s a crossing waits, where a lobby lies between the lines
#                          and the street ("lobby"): see Counter._told
AGAIN = 8.0              # s one lost at the bar is remembered there ("bar")
ONCE = 2.0               # s in which the same way by two lines is one crossing
DEEP = 1.30              # of the way: this far in, one first seen at the bar has
#                          come in (Counter._again)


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
    if gate.get("by") == "head":        # close under the camera the feet are
        fy = y1 / float(h)              # out of the picture: the head's way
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


def same_body(a, b):
    """Whether one box is a part of the other's person: inside it, with the
    head at the same height. The detector at times draws a whole body and
    half of it, or half one moment and all of it the next."""
    small, big = sorted((a, b), key=lambda x: (x[2] - x[0]) * (x[3] - x[1]))
    ix = max(0.0, min(a[2], b[2]) - max(a[0], b[0]))
    iy = max(0.0, min(a[3], b[3]) - max(a[1], b[1]))
    area = max(1.0, (small[2] - small[0]) * (small[3] - small[1]))
    return (ix * iy / area > 0.7
            and abs(a[1] - b[1]) < 0.15 * (big[3] - big[1]))


def one_each(boxes):
    """One box a person, the bigger of two on the same body."""
    keep = []
    for b in sorted(boxes, key=lambda b: -(b[2] - b[0]) * (b[3] - b[1])):
        if not any(same_body(a, b) for a in keep):
            keep.append(b)
    return keep


class Counter:
    """Follows the people in one gate's looks and says when each crosses."""

    def __init__(self, gate, sure=2):
        self.gate = gate
        # a gate may have more than one way in ("also": 141's turnstile and
        # round its low wall), each with a line of its own
        self.parts = [gate] + [dict(gate, **a) for a in gate.get("also", [])]
        self.held = []          # tracks with a crossing that began to wait
        self.lost = []          # let go at the bar, and for how long: AGAIN
        self.sure = sure        # looks in a row on a side before it counts
        self.tracks = []
        self.next = 1

    def look(self, boxes, w, h, t):
        """One look's person boxes at time t (seconds): the crossings it
        settles, [("in" / "out", box, track)]."""
        done, boxes, self.held = [], one_each(boxes), []
        self.lost = [k for k in self.lost if t - k["t"] <= AGAIN]
        for k in [k for k in self.tracks if t - k["t"] > GONE]:
            self.tracks.remove(k)
            if k.get("wait"):
                done.append((k["wait"][0], k["box"], k))
                k["wait"] = None
            elif self._gone(k):
                done.append(("out", k["box"], k))
            if self._at_bar(k):
                self.lost.append(k)
        pairs = []
        for i, b in enumerate(boxes):
            for j, k in enumerate(self.tracks):
                lb = k["box"]
                hb, hk = max(b[3] - b[1], 1.0), max(lb[3] - lb[1], 1.0)
                size, gap = min(hb, hk), max(0.0, t - k["t"])
                across = ((b[0] + b[2]) - (lb[0] + lb[2])) / 2
                far = (across ** 2 + (((b[1] + b[3]) - (lb[1] + lb[3])) / 2)
                       ** 2) ** 0.5
                if gap < 0.7 and same_body(b, lb):
                    far = min(far, 0.2 * size)
                # 141's turnstile hides the legs of whoever is behind it, and
                # the box is half as tall from one look to the next: the head
                # goes on being seen
                elif (self.gate.get("heads") and gap < 0.9 and (
                        across ** 2 + (b[1] - lb[1]) ** 2) ** 0.5
                        < k["tall"] * (HEAD_NEAR + HEAD_PACE * gap)):
                    far = min(far, 0.25 * size)
                # as tall as a moment ago, or it is somebody else
                elif max(hb, hk) / size > 1.6 + 0.3 * gap:
                    continue
                # 21 Dec 14:43: a man lost at the turnstile was found again
                # as the next one coming up behind him, and counted IN
                if gap > 0.4 and self._gone(k):
                    u = along(b, w, h, self.gate)
                    if u is not None and u - k["u"] > BEHIND:
                        continue
                # a person walks at most about their own height a second
                # (21 Dec's recording: one who had come in and left the
                # picture was followed onto another standing at the door,
                # 1.2 of a height away, and counted OUT)
                reach = size * (0.3 + 0.9 * min(gap, FOLLOW))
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
            for got in self._told(k, self._moves(k, boxes[i], w, h), t):
                done.append((got, boxes[i], k))
        for i, b in enumerate(boxes):
            if i in used_b:
                continue
            k = {"id": self.next, "box": b, "t": t, "born": t, "last": None,
                 "lo": None, "hi": None, "hits": 0, "tall": b[3] - b[1],
                 "more": [{"lo": None, "hi": None, "hits": 0}
                          for _ in self.parts[1:]]}
            self.next += 1
            self._moves(k, b, w, h)
            self._again(k, t, h)
            self.tracks.append(k)
        return done

    def _at_bar(self, k):
        bar = self.gate.get("bar")
        return bool(bar and k.get("u") is not None
                    and bar[0] <= k["u"] <= bar[1])

    def _again(self, k, t, h):
        """A person who comes into sight at the bar was mostly there before:
        standing at the turnstile with their card, or behind the guard, they
        are lost for longer than GONE, and were a new person when they went
        on, first seen past the line -- so nobody had come in.

        22 Dec: 141's gate said 75 more out than in at the day's end, the
        room cameras 9 more in. By eye on eight recordings (2 h 25 min) 14
        people had been missed, 12 of them coming in; this finds 13, and
        nobody who was not there. So: the one lost nearest there in the last
        AGAIN seconds goes on. With nobody lost there, they were hidden from
        the start: the paving further in is in plain sight, the lobby's side
        is not, so whoever then walks DEEP in has come in (_move)."""
        bar = self.gate.get("bar")
        if not bar or k.get("u") is None or not (
                bar[0] <= k["u"] <= bar[1] + 0.35):
            return
        near = []
        for q in self.lost + [q for q in self.tracks if q["t"] < t]:
            gap, tall = t - q["t"], max(q["tall"], k["tall"], h / 4.0)
            if not self._at_bar(q):
                continue
            d = (((k["head"][0] - q["head"][0]) ** 2
                  + (k["head"][1] - q["head"][1]) ** 2) ** 0.5 * h / tall)
            if d <= min(0.6 + 0.35 * gap, 1.6):
                near.append((d + 0.05 * gap, q["id"], q))
        if not near:
            k["hid"] = k["u"] <= 0.95
            return
        q = min(near)[2]
        self.lost = [x for x in self.lost if x is not q]
        self.tracks = [x for x in self.tracks if x is not q]
        for new, old in zip([k] + k["more"], [q] + q["more"]):
            for end, better in (("lo", min), ("hi", max)):
                if old[end] is not None and (new[end] is None or better(
                        old[end], new[end]) == old[end]):
                    new[end] = old[end]
                    new["head_" + end] = old["head_" + end]
        k["hid"], k["last"] = q.get("hid"), q["last"]
        if q.get("wait"):
            k["wait"] = q["wait"]

    def _moves(self, k, b, w, h):
        """The track's crossings in this look, over every way in:
        [("in" / "out", which way)]."""
        b, got = self._whole(k, b), []
        for n, (gate, on) in enumerate(zip(self.parts, [k] + k["more"])):
            way = self._move(k, along(b, w, h, gate), h, on, gate)
            was = k.get("went")
            if way:
                k["went"] = (way, n, k["t"])
            # out round the wall's end and across the turnstile's own line in
            # the same step: one person, once (22 Dec, 12:34; two of 470)
            if way and not (was and was[0] == way and was[1] != n
                            and k["t"] - was[2] <= ONCE):
                got.append((way, n))
        return got

    def _told(self, k, moves, t):
        """What to count of a track's crossings. Where there is a lobby
        between the lines and the street, one who comes into it by one way
        and goes in by the other was only on the way from one building to
        the next, and a guard walks round the wall and back: neither out
        nor in. So a crossing waits HOLD seconds, or until they are out of
        sight, and the opposite one undoes it. At the turnstile itself an
        OUT and then an IN are two people (in a crowd one is taken for the
        next), and an IN there has nothing to wait for."""
        if not self.gate.get("lobby"):
            return [way for way, _ in moves]
        told = []
        for way, n in moves:
            was = k.get("wait")
            if was and was[0] != way and (n or was[1]):
                k["wait"] = None
                k.pop("pic", None)
                continue
            if was:
                told.append(was[0])
            k["wait"] = None
            if way == "in" and not n:
                told.append("in")
            else:
                k["wait"] = (way, n, t)
                self.held.append(k)
        if k.get("wait") and t - k["wait"][2] > HOLD:
            told.append(k["wait"][0])
            k["wait"] = None
        return told

    @staticmethod
    def _whole(k, b):
        """The box down to the feet: half a body, of somebody seen whole a
        moment ago, is taken at the height they had."""
        tall = b[3] - b[1]
        k["tall"] = max(tall, 0.98 * k["tall"])
        if tall >= 0.7 * k["tall"]:
            return b
        return (b[0], b[1], b[2], b[1] + 0.9 * k["tall"])

    def _move(self, k, u, h, on, g):
        """The track's place on the way after this look; "in" / "out" when
        it has gone the length of it. lo / hi: the nearest to the gate and
        the furthest in since it was first seen, or since it last crossed;
        a crossing needs `sure` looks at its end. g: the way in; on: where
        that is kept, the track itself or its place on another way."""
        if u is None:
            return None
        b, k = k["box"], on
        k["u"] = u
        k["head"] = ((b[0] + b[2]) / 2.0 / h, b[1] / float(h))
        if k["lo"] is None or u < k["lo"]:
            k["lo"], k["head_lo"] = u, k["head"]
        if k["hi"] is None or u > k["hi"]:
            k["hi"], k["head_hi"] = u, k["head"]
        way = None
        far = g.get("far", FAR)
        if u - k["lo"] >= far and (
                k["lo"] <= g.get("in_from", IN_FROM)
                and u >= g.get("in_at", IN_AT)
                or k.get("hid") and u >= DEEP):
            way = "in"
        elif (u <= g.get("out_at", OUT_AT) and k["hi"] - u >= far
                and k["hi"] >= g.get("out_from", OUT_FROM)):
            way = "out"
        if way and not self._went(k, k["head_lo" if way == "in"
                                       else "head_hi"]):
            way = None
        if way is None:
            k["hits"] = 0
            return None
        k["hits"] += 1
        if k["hits"] < self.sure:
            return None
        k["hits"], k["last"], k["lo"], k["hi"] = 0, way, u, u
        k["hid"] = False
        k["head_lo"] = k["head_hi"] = k["head"]
        return way

    @staticmethod
    def _went(k, at):
        """Whether the head has gone from where it was. The guard standing
        by a door, behind a fan, is drawn now to the knee and now to
        the shoe: the feet of the box walk and the man does not (Friday 18
        Dec's recording: eight such, the head never over 38 of 360 dots;
        somebody walking, 45 and more)."""
        x, y = k["head"]
        return ((x - at[0]) ** 2 + (y - at[1]) ** 2) ** 0.5 >= HEAD

    def _gone(self, k):
        """A person lost sight of: one who had been inside and was last
        seen at the gate has gone out. A door hides them, and so does a
        friend: two left arm in arm on 18 Dec, one box at the turnstile."""
        g = self.gate
        return bool("door" in g and k.get("u") is not None
                    and k["u"] <= g["door"]
                    and k["hi"] >= g.get("out_from", OUT_FROM)
                    and self._went(k, k["head_hi"]))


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


RATES = {}               # campus -> looks a second over the last minute: under
#                          2 or so, somebody quick may go by between looks


def save_rates(out=OUT):
    """The watching process's looks a second, for the loop to publish."""
    try:
        os.makedirs(out, exist_ok=True)
        with open(os.path.join(out, "looks.json"), "w") as fh:
            json.dump(RATES, fh)
    except OSError:
        pass


def rates(out=OUT):
    try:
        with open(os.path.join(out, "looks.json")) as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return {}


def publish(connect, now, out=OUT):
    """The day's totals to the page's row; never raises."""
    try:
        day = now.strftime("%Y-%m-%d")
        j = json.dumps({"at": now.isoformat(), "campus": totals(day, out),
                        "looks": rates(out)})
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
        let_pass.note()
        return False


# --------------------------------------------------------------- the watch

class Net:
    """The people finder on the Intel graphics, by OpenVINO alone: without
    ultralytics and torch round it, a third of the memory."""

    def __init__(self, folder=FAST):
        import glob
        import openvino
        core = openvino.Core()
        if not any(d.startswith("GPU") for d in core.available_devices):
            raise RuntimeError("no Intel graphics")
        self.net = core.compile_model(
            glob.glob(os.path.join(folder, "*.xml"))[0], "GPU",
            {"PERFORMANCE_HINT": "LATENCY"})
        self.device = "intel:gpu"
        self.local = threading.local()      # a request of its own a thread

    def __call__(self, img, conf):
        """[(x1, y1, x2, y2, conf)] of the people in a BGR picture."""
        import cv2
        import numpy as np
        h, w = img.shape[:2]
        k = SIZE / float(max(h, w))
        nw, nh = int(round(w * k)), int(round(h * k))
        sheet = np.full((SIZE, SIZE, 3), 114, np.uint8)
        sheet[:nh, :nw] = cv2.resize(img, (nw, nh))
        x = sheet[:, :, ::-1].transpose(2, 0, 1)[None].astype(np.float32)
        if not hasattr(self.local, "req"):
            self.local.req = self.net.create_infer_request()
        out = self.local.req.infer({0: x / 255.0})[self.net.output(0)][0]
        sure = out[4]                       # class 0: a person
        got = out[:4, sure >= conf].T
        sure = sure[sure >= conf]
        boxes = [[float(a - c / 2), float(b - d / 2), float(c), float(d)]
                 for a, b, c, d in got]
        keep = cv2.dnn.NMSBoxes(boxes, [float(v) for v in sure], conf, 0.7)
        res = []
        for i in np.array(keep).flatten():
            a, b, c, d = boxes[int(i)]
            res.append((max(0.0, a / k), max(0.0, b / k),
                        min(float(w), (a + c) / k), min(float(h), (b + d) / k),
                        float(sure[int(i)])))
        return res


def detector():
    """The people finder, a function (picture, conf) -> boxes: on the Intel
    graphics where there is one and the network has been made for it, else
    YOLO on the processor. Its .device says which."""
    try:
        return Net()
    except Exception:                                       # noqa: BLE001
        let_pass.note()
    from ultralytics import YOLO
    model = YOLO(MODEL)

    def slow(img, conf):
        res = model.predict(img, classes=[0], conf=conf, imgsz=SIZE,
                            verbose=False)[0]
        return [tuple(float(v) for v in r.xyxy[0]) + (float(r.conf[0]),)
                for r in res.boxes]
    slow.device = "cpu"
    return slow


def export():
    """Make FAST from FAST_FROM (once a machine; nothing is downloaded)."""
    import shutil
    os.environ["YOLO_AUTOINSTALL"] = "False"
    from ultralytics import YOLO
    folder = os.path.dirname(FAST)
    os.makedirs(folder, exist_ok=True)
    pt = os.path.join(folder, os.path.basename(FAST_FROM))
    shutil.copy(FAST_FROM, pt)
    return YOLO(pt).export(format="openvino", imgsz=SIZE, half=True)


class Still:
    """Whether anything has moved in the gate's part of the picture since
    the last look: an empty way costs no look at all."""

    def __init__(self, gate, least=MOVED):
        self.gate, self.least, self.ref = gate, least, None

    def moved(self, frame):
        import cv2
        h, w = frame.shape[:2]
        a, b, c, d = self.gate["crop"]
        part = frame[int(b * h):int(d * h), int(a * w):int(c * w)]
        g = cv2.GaussianBlur(cv2.cvtColor(cv2.resize(
            part, None, fx=0.5, fy=0.5, interpolation=cv2.INTER_AREA),
            cv2.COLOR_BGR2GRAY), (3, 3), 0)
        if self.ref is not None and self.ref.shape == g.shape:
            n = int((cv2.absdiff(self.ref, g) > 18).sum())
            if n < self.least:
                return False
        self.ref = g
        return True


def find(frame, net, gate, conf=CONF):
    """The people in the gate's part of the picture: [(x1, y1, x2, y2,
    conf)] in the whole frame's pixels."""
    h, w = frame.shape[:2]
    a, b, c, d = gate["crop"]
    x0, y0 = int(a * w), int(b * h)
    part = frame[y0:int(d * h), x0:int(c * w)]
    return [(x1 + x0, y1 + y0, x2 + x0, y2 + y0, k)
            for x1, y1, x2, y2, k in net(part, conf)]


class Watch(threading.Thread):
    """One gate's camera, round the clock; the small stream, so the main
    stream and the loop are left alone."""

    def __init__(self, gate, url, net=None, clock=None):
        super().__init__(daemon=True, name="gate-%s" % gate["campus"])
        self.gate, self.url, self.net = gate, url, net
        self.clock = clock or (lambda: datetime.now().astimezone())
        self.counter = Counter(gate)
        self.still, self.boxes = Still(gate), []
        self.stop_flag = False
        self.crossings = self.looks = 0
        self.last_look = None
        self.last_rate = time.time()

    def run(self):
        import cv2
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
                    self.look(frame)
                except Exception:                           # noqa: BLE001
                    let_pass.note()
                self._rate()
            cap.release()

    def look(self, frame):
        self.looks += 1
        self._day()
        h, w = frame.shape[:2]
        if self.still.moved(frame):
            self.boxes = [b[:4] for b in find(frame, self.net, self.gate)]
        # nothing moved: everybody is where they were
        done = self.counter.look(self.boxes, w, h, time.time())
        for k in self.counter.held:         # its picture is of now
            k["pic"] = self._crop(frame, k["box"])
        for way, box, k in done:
            now = self.clock()
            write(now, self.gate["campus"], way)
            self.crossings += 1
            pic = k.pop("pic", None)        # as it was at the line
            self._picture(pic if pic is not None else
                          self._crop(frame, box), now, way)

    def _day(self):
        """Since when the day is counted: its first look, or midnight when
        the look before it was a moment ago."""
        now = self.clock()
        day, was = now.strftime("%Y-%m-%d"), self.last_look
        self.last_look = now
        if was is not None and was.strftime("%Y-%m-%d") == day:
            return
        fresh = was is not None and (now - was).total_seconds() < 600
        started(day, self.gate["campus"],
                "00:00" if fresh else now.strftime("%H:%M"))

    @staticmethod
    def _crop(frame, box):
        """The part of the picture round somebody, their own copy."""
        h, w = frame.shape[:2]
        x1, y1, x2, y2 = box
        px, py = 0.3 * (x2 - x1), 0.15 * (y2 - y1)
        return frame[int(max(0, y1 - py)):int(min(h, y2 + py)),
                     int(max(0, x1 - px)):int(min(w, x2 + px))].copy()

    def _picture(self, crop, now, way):
        """A small picture of the crossing, for checking by eye (local)."""
        import cv2
        if not crop.size:
            return
        folder = os.path.join(OUT, now.strftime("%Y-%m-%d"))
        os.makedirs(folder, exist_ok=True)
        k = 200.0 / crop.shape[1]
        name = "%s_%s_%s" % (now.strftime("%H%M%S"), "".join(
            c if c.isalnum() else "_" for c in self.gate["campus"]), way)
        path, n = os.path.join(folder, name + ".jpg"), 2
        while os.path.exists(path):     # two at once are two pictures
            path, n = os.path.join(folder, "%s_%d.jpg" % (name, n)), n + 1
        cv2.imwrite(path, cv2.resize(crop, None, fx=k, fy=k))

    def _rate(self):
        gap = time.time() - self.last_rate
        if gap >= PUBLISH:
            RATES[self.gate["campus"]] = round(self.looks / gap, 1)
            self.last_rate, self.looks = time.time(), 0
            save_rates()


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


def watch_all(urls, gates=GATES):
    """The watching process: a thread a gate, until the loop is gone."""
    import numpy as np
    net = detector()
    # made ready before a stream is opened: the first look builds the
    # network on the graphics (25 s on a busy laptop)
    find(np.zeros((360, 640, 3), np.uint8), net, gates[0])
    n = 0
    for g in gates:
        if urls.get(g["campus"]):
            Watch(g, urls[g["campus"]], net).start()
            n += 1
    return n


class Keeper(threading.Thread):
    """In the loop: keeps the watching process alive and publishes its
    count. A process of its own (21 Dec: as threads of the loop the watch
    took the loop's own Python, and the pass went from 8 minutes to 21), a
    step under the loop in priority. The cameras' addresses go to it by its
    standard input, never on a command line; that pipe closes with the
    loop, and it stops."""

    def __init__(self, urls, connect=None):
        super().__init__(daemon=True, name="gate-keeper")
        self.urls, self.connect, self.child = urls, connect, None

    def spawn(self):
        import subprocess
        import sys
        flags = (getattr(subprocess, "CREATE_NO_WINDOW", 0)
                 | getattr(subprocess, "BELOW_NORMAL_PRIORITY_CLASS", 0))
        self.child = subprocess.Popen(
            [sys.executable, os.path.abspath(__file__), "--watch"],
            stdin=subprocess.PIPE, stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL, creationflags=flags,
            cwd=os.path.dirname(os.path.abspath(__file__)))
        self.child.stdin.write((json.dumps(self.urls) + "\n").encode())
        self.child.stdin.flush()

    def run(self):
        while True:
            try:
                if self.child is None or self.child.poll() is not None:
                    self.spawn()
            except Exception:                               # noqa: BLE001
                let_pass.note()
                self.child = None
            time.sleep(PUBLISH)
            if self.connect is not None:
                publish(self.connect, datetime.now().astimezone())
            tidy()


def start(recorders, build_url, connect=None, gates=GATES):
    """Start the watching process (room_loop.main); returns how many gates
    it watches, never raises."""
    if not READY:
        return 0
    urls = {}
    try:
        for g in gates:
            rec = recorders.get(g["recorder"])
            if rec and rec.get("user"):
                urls[g["campus"]] = build_url(
                    rec["host"], g["channel"], rec["user"], rec["password"],
                    False, rec.get("brand", "hikvision"))
        if urls:
            Keeper(urls, connect).start()
    except Exception:                                       # noqa: BLE001
        let_pass.note()
        return 0
    return len(urls)


if __name__ == "__main__":
    import sys
    if "--export" in sys.argv:
        print(export())
    elif "--watch" in sys.argv:
        watch_all(json.loads(sys.stdin.readline()))
        sys.stdin.read()                    # until the loop is gone
        os._exit(0)
    else:
        print(json.dumps(totals(datetime.now().strftime("%Y-%m-%d")),
                         indent=1))
