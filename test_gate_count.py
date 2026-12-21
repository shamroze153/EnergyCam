"""The gates' line counter (gate_count.py, 21 Dec): one person along the way
inside the turnstile is one crossing, in the right direction; standing at
the turnstile, or two people taken for one, is none."""
import datetime
import json
import os
import shutil
import sys
import tempfile

import gate_count as g

FAILED = []


def check(label, ok, detail=""):
    print("%s %s%s" % ("OK  " if ok else "FAIL", label,
                       "" if ok else "  -> %s" % (detail,)))
    if not ok:
        FAILED.append(label)


W, H = 640, 360
# the turnstile at y 250, the way straight down to the picture's bottom
GATE = {"campus": "Test", "recorder": "r", "channel": 1,
        "way": [(0.5, 250 / 360.0), (0.5, 1.0)],
        "lane": [(0.2, 0.5), (0.8, 0.5), (0.8, 1.01), (0.2, 1.01)],
        "crop": (0, 0, 1, 1)}


def body(foot_y, x=320, tall=None):
    """A person whose feet are at foot_y, taller nearer the camera, the
    head coming down the picture with them; cut off at its bottom."""
    tall = tall or 80 + 0.4 * (foot_y - 200)
    return (x - 0.2 * tall, foot_y - tall, x + 0.2 * tall, min(foot_y, H))


def walk(ys, x=320, dt=0.16, skip=(), others=()):
    """A person's feet at each y in turn (and others standing by)."""
    c, out = g.Counter(GATE), []
    for n, y in enumerate(ys):
        boxes = list(others) + ([] if n in skip else [body(y, x)])
        out += [way for way, _, _ in c.look(boxes, W, H, n * dt)]
    return out


def main():
    down = list(range(222, 361, 12)) + [360] * 3    # through, and in
    up = [360] * 3 + list(range(360, 221, -12))     # and out
    check("a person in: one IN", walk(down) == ["in"], walk(down))
    check("a person out: one OUT", walk(up) == ["out"], walk(up))
    turn = list(range(222, 291, 12)) + list(range(290, 221, -12))
    check("through the turnstile a step and back: nothing", walk(turn) == [],
          walk(turn))
    check("standing at the turnstile: nothing", walk([270] * 60) == [])
    check("standing on the way: nothing", walk([320] * 60) == [])
    # 21 Dec's recording, 01:17: a guard in the lane, the passer first seen
    # past him, part of the way in
    guard = [body(262, 362)]
    late = list(range(300, 421, 10))
    check("first seen past the guard, walking in: one IN",
          walk(late, 325, others=guard) == ["in"], walk(late, 325,
                                                        others=guard))
    hidden = set(range(4, 8))
    check("lost for half a second on the way: still one IN",
          walk(down, skip=hidden) == ["in"], walk(down, skip=hidden))
    # 01:28: the one who came in has left the picture; another at the door
    c, ways, t = g.Counter(GATE), [], 0.0
    for y in down:
        ways += [w for w, _, _ in c.look([body(y)], W, H, t)]
        t += 0.16
    for n in range(12):
        ways += [w for w, _, _ in c.look([body(215, 350)] if n > 4 else [],
                                         W, H, t)]
        t += 0.16
    check("in and gone, another at the door: one IN, no OUT",
          ways == ["in"], ways)
    c, ways = g.Counter(GATE), []
    for n in range(len(down)):
        boxes = [body(down[n], 270), body(up[n], 380)]
        ways += [w for w, _, _ in c.look(boxes, W, H, n * 0.16)]
    check("two passing each other: one IN, one OUT",
          sorted(ways) == ["in", "out"], ways)
    both = down + up
    check("in, then out again: one of each", walk(both) == ["in", "out"],
          walk(both))
    check("off the lane: not looked at",
          g.along(body(330, 40), W, H, GATE) is None)
    # a door they cannot be seen beyond (141, 21 Dec's recording)
    door = dict(GATE, door=0.35, in_at=0.8, in_from=0.35, out_from=0.8,
                out_at=-0.2)

    def at_door(looks, dt=0.2, after=2.4):
        c, out = g.Counter(door), []
        for n, boxes in enumerate(looks + [[]] * int(after / dt)):
            out += [w for w, _, _ in c.look(boxes, W, H, n * dt)]
        return out
    come = [[body(y)] for y in range(270, 351, 10)]
    check("a door: from the sill into the room = IN", at_door(come) == ["in"],
          at_door(come))
    check("  from the room to the sill, and gone = OUT",
          at_door(come[::-1]) == ["out"], at_door(come[::-1]))
    # two left arm in arm (140-H, 18 Dec 18:18): one box at the turnstile
    c, ways = g.Counter(dict(GATE, door=0.45)), []
    for n, y in enumerate(up + [240] * 14):
        left, right = body(y, 290), body(y, 345)
        both = [right] if n >= 11 else [left, right]
        if n > len(up) + 4:
            both = []
        ways += [w for w, _, _ in c.look(both, W, H, n * 0.16)]
    for n in range(20):
        ways += [w for w, _, _ in c.look([], W, H, 6 + n * 0.16)]
    check("two leaving side by side, one hidden at the end: two OUT",
          ways == ["out", "out"], ways)
    # 21 Dec 14:43: one lost at the gate, the next coming up behind
    c, ways, t = g.Counter(dict(GATE, door=0.45)), [], 0.0
    for y in up[:10] + [None] * 7 + [360, 360, 355] + up[4:] + [None] * 16:
        ways += [w for w, _, _ in c.look([body(y)] if y else [], W, H, t)]
        t += 0.2
    check("one lost at the gate, another coming up behind: two OUT, no IN",
          ways == ["out", "out"], ways)
    peep = [[body(y)] for y in (270, 280, 290, 300, 290, 280, 270)]
    check("  a look round the door: nothing", at_door(peep) == [],
          at_door(peep))
    check("  lost sight of in the room: nothing", at_door([[body(345)]] * 9)
          == [], at_door([[body(345)]] * 9))
    # 21 Dec 13:58: the guard on the chair beside the door, drawn now to
    # the lap and now to the feet, was counted in three times
    c = g.Counter(dict(door, head=0.5))
    ways = []
    for n in range(60):
        lap = n % 7 in (2, 3, 4)
        ways += [w for w, _, _ in c.look(
            [(300, 215, 340, 280 if lap else 345)], W, H, n * 0.2)]
    check("  the guard on the chair beside it: nothing", ways == [], ways)
    # Friday 18 Dec, 18:02: the guard standing there, his feet behind a
    # fan: the box's bottom walks, the man does not
    shaky = [[(290, 200, 330, 290 if n % 9 < 4 else 352)] for n in range(60)]
    check("  the guard standing behind the fan: nothing",
          at_door(shaky) == [], at_door(shaky))
    halves = []
    for n, y in enumerate(list(range(270, 359, 8)) + [358] * 3):
        x1, y1, x2, y2 = body(y)
        half = (x1 + 6, y1 + 2, x2 - 8, y1 + 0.5 * (y2 - y1))
        halves.append([half] if n % 3 == 1 else [(x1, y1, x2, y2), half]
                      if n % 3 == 2 else [(x1, y1, x2, y2)])
    check("  half a body and all of it: one person, one IN",
          at_door(halves) == ["in"], at_door(halves))

    import numpy as np
    still = g.Still(GATE)
    empty = np.full((H, W, 3), 90, np.uint8)
    someone = empty.copy()
    someone[200:320, 300:340] = 200
    noisy = np.clip(empty.astype(int) + np.random.RandomState(1).randint(
        -4, 5, empty.shape), 0, 255).astype(np.uint8)
    got = [still.moved(f) for f in (empty, noisy, someone, someone, empty)]
    check("a look is asked for only when something moved",
          got == [True, False, True, False, True], got)

    def no_look(*a):
        raise AssertionError("looked at a still picture")
    w = g.Watch(GATE, "", no_look,
                clock=lambda: datetime.datetime(2026, 12, 21))
    w.still.moved(empty)
    w.look(empty)
    check("a still picture is not sent to the detector", w.crossings == 0)
    # a camera hung askew: the picture upright, the box back on the feet
    seen = []

    def leaning(img, conf):
        seen.append(img.shape[:2])
        h, wd = img.shape[:2]
        return [(wd / 2 - 10, h / 2 - 60, wd / 2 + 10, h / 2, 0.9)]
    askew = dict(GATE, tilt=-20)
    (x1, y1, x2, y2, k), = g.find(empty, leaning, askew)
    check("a tilted camera: upright for the detector, feet put back",
          seen[0][0] > H and seen[0][1] > W and abs((x1 + x2) / 2 - 320) < 2
          and abs(y2 - 180) < 2 and abs(y1 - (180 - 60 * 0.94)) < 3,
          (seen, x1, y1, x2, y2))
    k = g.Keeper({}, None)
    check("the cameras' addresses are not on the watcher's command line",
          "stdin.write" in open(g.__file__, encoding="utf-8").read()
          and k.child is None)
    folder = tempfile.mkdtemp()
    try:
        now = datetime.datetime(2026, 12, 21, 13, 5, 9)
        g.started("2026-12-21", "Test", "13:00", folder)
        g.write(now, "Test", "in", folder)
        g.write(now.replace(minute=6), "Test", "in", folder)
        g.write(now.replace(hour=14), "Test", "out", folder)
        g.started("2026-12-21", "Test", "15:00", folder)     # a restart
        got = g.totals("2026-12-21", folder)["Test"]
        check("the day's totals from its rows, by hour, since the first start",
              (got["in"], got["out"], got["last"], got["since"],
               got["hours"]) == (2, 1, "14:05:09", "13:00",
                                 {"13": [2, 0], "14": [0, 1]}), got)
        check("a day nobody has started: nothing",
              g.totals("2026-12-20", folder) == {})
        sent = []

        class Cur:
            def execute(self, sql, args=None):
                sent.append((sql, args))

            def close(self):
                pass

        class Conn:
            def cursor(self):
                return Cur()

            def commit(self):
                pass

            def close(self):
                pass
        ok = g.publish(lambda: Conn(), now, folder)
        payload = json.loads(sent[0][1][2]) if sent else {}
        check("published under its own code, the totals only",
              ok and sent[0][1][1] == "_gate"
              and payload["campus"]["Test"]["in"] == 2, sent)
    finally:
        shutil.rmtree(folder, ignore_errors=True)
    for gt in g.GATES:
        (ax, ay), (bx, by) = gt["way"]
        check("%s: both ends of its way are on its lane, in its crop"
              % gt["campus"],
              all(g.inside_poly(x, min(y, 0.999), gt["lane"])
                  and gt["crop"][0] <= x <= gt["crop"][2]
                  and gt["crop"][1] <= y <= gt["crop"][3]
                  for x, y in ((ax, ay), (bx, by))))
    print()
    if FAILED:
        print("%d check(s) failed" % len(FAILED))
        return 1
    print("all checks passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
