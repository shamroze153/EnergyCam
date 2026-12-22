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
    # 22 Dec: "came, wanted", as the other tests' check, is compared too
    if not isinstance(detail, str) and (
            isinstance(detail, bool)
            or type(ok).__name__ not in ("bool", "bool_", "NoneType")):
        ok, detail = ok == detail, "got %r, wanted %r" % (ok, detail)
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
    # 141's turnstile: the legs hidden behind it, the box half as tall from
    # one look to the next (21 Dec's recording, 04:30 in it)
    c, ways = g.Counter(dict(GATE, heads=True)), []
    for n, y in enumerate(down):
        x1, y1, x2, y2 = body(y)
        ways += [w for w, _, _ in c.look(
            [(x1, y1, x2, y1 + 0.45 * (y2 - y1) if 3 < n < 8 else y2)],
            W, H, n * 0.2)]
    check("the legs hidden behind the bar for a moment: one IN",
          ways == ["in"], ways)
    # 22 Dec: 141's gate had 75 more out than in: whoever stood at the bar
    # with a card, or behind the guard, was lost and then somebody new
    bar = dict(GATE, bar=(0.25, 1.10), in_at=1.0, in_from=0.30, far=0.40)

    def at_bar(ys, gone=(), gate=bar, dt=0.2, after=()):
        c, out = g.Counter(gate), []
        for n, y in enumerate(list(ys) + list(after)):
            out += [w for w, _, _ in c.look(
                [] if n in gone or y is None else [body(y)], W, H, n * dt)]
        return out
    come = list(range(240, 316, 6))                 # up to the bar
    stand, on = [312] * 25, list(range(318, 361, 6)) + [360] * 3
    hid = range(len(come), len(come) + 25)          # five seconds unseen
    plain = {k: v for k, v in bar.items() if k != "bar"}
    check("lost at the bar for five seconds, then in: nothing before",
          at_bar(come + stand + on, hid, plain), [])
    check("  one IN with a memory there",
          at_bar(come + stand + on, hid), ["in"])
    back = on[::-1] + stand + on                    # from inside, and back
    check("  from inside to the bar, lost there, and back in: nothing",
          at_bar(back, range(len(on), len(on) + 25)), [])
    check("  forgotten after a while: nobody goes on from yesterday's",
          len(at_bar(come + [None] * 60 + on[2:])), 0)
    deep = dict(bar, way=[(0.5, 250 / 360.0), (0.5, 320 / 360.0)])
    check("  behind the guard all along, first seen at the bar: one IN",
          at_bar(range(290, 361, 5), gate=deep, after=[360] * 4), ["in"])
    check("  first seen further in: nobody has come in",
          at_bar(range(330, 361, 3), gate=deep, after=[360] * 4), [])
    # 22 Dec, 12:34: round the wall's end and over the turnstile's own line
    # in one step
    both = dict(GATE, also=[{"way": GATE["way"], "lane": GATE["lane"]}])
    c, ways = g.Counter(both), []
    for n, y in enumerate(up + [None] * 14):
        ways += [w for w, _, _ in c.look([body(y)] if y else [], W, H,
                                         n * 0.16)]
    check("out over two lines at once: one person, one OUT",
          ways == ["out"], ways)
    # a lobby with two ways in, the second along the picture's left
    lobby = dict(GATE, lobby=True, also=[
        {"way": [(0.45, 0.80), (0.15, 0.80)],
         "lane": [(0.1, 0.7), (0.5, 0.7), (0.5, 0.9), (0.1, 0.9)]}])

    def in_lobby(feet, dt=0.2, after=16):
        c, out = g.Counter(lobby), []
        for n, p in enumerate(feet + [None] * int(after / dt)):
            out += [(w, round(n * dt, 1)) for w, _, _ in c.look(
                [body(p[1], p[0])] if p else [], W, H, n * dt)]
        return out
    # "out" is towards the turnstile end of GATE's way
    leave = [(320, y) for y in up[3:]]
    got = in_lobby(leave)
    check("into the lobby and out of sight: one OUT, when they are gone",
          [w for w, _ in got] == ["out"] and got[0][1] > len(leave) * 0.2,
          got)
    got = in_lobby(leave + [(320, 228)] * 90)
    check("  standing in the lobby: one OUT, after a while",
          [w for w, _ in got] == ["out"]
          and got[0][1] > g.HOLD, got)
    on = [(320, y) for y in range(228, 290, 10)] + \
        [(x, 288) for x in range(310, 80, -16)]
    got = in_lobby(leave + on)
    check("  through the lobby to the other building: nothing", got == [],
          got)
    pace = [(x, 288) for x in range(310, 80, -16)]
    got = in_lobby([(320, 288)] * 3 + (pace + pace[::-1]) * 3)
    check("  a guard walking round the wall and back: nothing", got == [],
          got)
    got = in_lobby(leave + leave[::-1] + [(320, 360)] * 3)
    check("  out, and in again by the same way: one of each",
          sorted(w for w, _ in got) == ["in", "out"], got)
    peep = [[body(y)] for y in (270, 280, 290, 300, 290, 280, 270)]
    check("  a look round the door: nothing", at_door(peep) == [],
          at_door(peep))
    check("  lost sight of in the room: nothing", at_door([[body(345)]] * 9)
          == [], at_door([[body(345)]] * 9))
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
    # nothing of the tests' goes into the real people/gate
    real, told = g.started, []
    g.started = lambda d, c, s: told.append((d[-2:], s))
    w = g.Watch(GATE, "", no_look,
                clock=lambda: datetime.datetime(2026, 12, 21))
    w.still.moved(empty)
    w.look(empty)
    check("a still picture is not sent to the detector", w.crossings == 0)
    clock, told[:] = [None], []
    w = g.Watch(GATE, "", no_look, clock=lambda: clock[0])
    w.still.moved(empty)
    for at in ((21, 15, 15), (21, 23, 59), (22, 0, 1), (22, 9, 0),
               (23, 7, 30)):
        clock[0] = datetime.datetime(2026, 12, *at)
        w.look(empty)
    g.started = real
    check("a new day is counted from midnight, or from when the camera came "
          "back", told == [("21", "15:15"), ("22", "00:00"), ("23", "07:30")],
          told)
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
    c141 = next(x for x in g.GATES if x["campus"] == "141-C/D")
    c, ways = g.Counter(c141), []
    for n in range(90):             # as his boxes were, 21 Dec 14:46
        ways += [w for w, _, _ in c.look(
            [[(150, 200, 192, 330)], [(160, 133, 202, 279)],
             [(190, 118, 232, 282)]][n // 5 % 3], W, H, n * 0.2)]
    check("the guard leaning on 141's street door: nothing", ways == [],
          ways)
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
