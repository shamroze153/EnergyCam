"""People found on the laptop's graphics (people_finder.py).

    python test_people_finder.py
"""
import numpy as np

import people_finder as pf
import privacy_blur as pb

fails = []


def check(what, got, want=True):
    ok = got == want
    print("%s  %s%s" % ("ok  " if ok else "FAIL", what,
                        "" if ok else "  got %r, want %r" % (got, want)))
    if not ok:
        fails.append(what)


print("-- the picture on its sheet, and back")
wide = np.zeros((1080, 1920, 3), np.uint8)
img, k, left, top = pf.sheet(wide, (736, 1280))
check("a camera's picture keeps its shape", (img.shape, round(k, 4), left,
                                             top), ((736, 1280, 3), 0.6667, 0,
                                                    8))
rows = [[100 * k + left, 200 * k + top, 300 * k + left, 700 * k + top, .8, 0],
        [0, 0, 50, 50, .9, 56],                      # a chair
        [10, 10, 60, 60, .2, 0],                     # too unsure
        [-9, -9, 9000, 9000, .5, 0]]                 # over the edge
got = pf.read(rows, k, left, top, 1920, 1080, .25)
check("only people, sure enough, in the picture's own pixels, surest first",
      got, [(100, 200, 300, 700, .8), (0, 0, 1920, 1080, .5)])
check("the wide network for a camera, the square one for a tile",
      (pf.shape_for(wide), pf.shape_for(np.zeros((1280, 1280, 3)))),
      ((736, 1280), (1280, 1280)))
check("  a small picture too", pf.shape_for(np.zeros((360, 640, 3))),
      (736, 1280))


class Box:
    def __init__(self, rows):
        self.rows = rows

    def tolist(self):
        return self.rows


class Yolo:
    """Stands in for YOLOv8: counts how often it is asked."""
    made = asked = 0

    def __init__(self):
        Yolo.made += 1

    def __call__(self, frame, **k):
        Yolo.asked += 1

        class R:
            class boxes:
                xyxy, conf, cls = Box([[1, 2, 30, 40]]), Box([.6]), Box([0])
        return [R]


print("-- in a YOLO model's place")
f = pf.Finder(Yolo, get=lambda shape: lambda img: rows)
check("people come from the graphics, YOLOv8 not even made",
      (pb.people_boxes(wide, f), Yolo.made), (got, 0))
check("anything else goes to YOLOv8, made once",
      (len(f(wide, classes=[67])), len(f(wide)), Yolo.made), (1, 1, 1))
check("a plain model is asked as before",
      pb.people_boxes(wide, Yolo()), [(1, 2, 30, 40, .6)])


def broken(shape):
    raise RuntimeError("device lost")


Yolo.made = Yolo.asked = 0
f = pf.Finder(Yolo, get=broken)
check("the graphics failing: YOLOv8 reads that picture",
      pb.people_boxes(wide, f), [(1, 2, 30, 40, .6)])
for _ in range(4):
    pb.people_boxes(wide, f)
check("  and every one after a few in a row", (f.failed, Yolo.asked),
      (pf.FAILS, 5))
f = pf.Finder(Yolo, get=broken)
pb.people_boxes(wide, f)
f._get = lambda shape: lambda img: rows
pb.people_boxes(wide.copy(), f)
check("  one failure alone is forgotten", f.failed, 0)

print("-- the faint ones beside a sure one")
sure = [(100, 100, 200, 300, .8)]
low = sure + [(400, 100, 500, 300, .19), (600, 100, 700, 300, .12),
              (120, 120, 190, 280, .20)]
check("faint beside somebody sure is counted; fainter is not; a faint box on "
      "the sure one is the sure one", pf.faint(low, [], sure, []),
      [(400, 100, 500, 300, .30)])
check("  very faint where somebody sure sat minutes ago is",
      pf.faint(low, [], sure, [(605, 100, 705, 300, .7)]),
      [(400, 100, 500, 300, .30), (600, 100, 700, 300, .30)])
check("  sure in the mirrored picture is", pf.faint(
    sure, [(800, 100, 900, 300, .45), (900, 0, 950, 50, .2)], sure, []),
    [(800, 100, 900, 300, .45)])
check("  alone in the room a faint one is nobody",
      pf.faint(low[1:], [(400, 100, 500, 300, .5)], [], []), [])
check("  ... unless he was sure there a moment ago", len(pf.faint(
    low[1:], [], [], [(405, 100, 505, 300, .7)])), 1)

import types                                                 # noqa: E402

import room_loop as rl                                       # noqa: E402


def picture_of(*people):
    """A network that sees these people (x1, y1, x2, y2, sure) in the wide
    picture, and in its mirror the same turned round."""
    def look(img):
        turned = img[500, 5, 0] == 255
        out = []
        for a, b, c, d, s in people:
            if turned:
                a, c = 1920 - c, 1920 - a
            out.append([a * k + left, b * k + top, c * k + left,
                        d * k + top, s, 0])
        return out
    return lambda shape: look


mark = np.zeros((1080, 1920, 3), np.uint8)
mark[:, -40:] = 255                                # tells the mirror apart
office = types.SimpleNamespace(name="Office", ignore={}, zoom={})
A, B = (100, 100, 300, 500, .8), (900, 100, 1100, 500, .13)
f = pf.Finder(Yolo, get=picture_of(A, B))
check("the loop: a faint one never seen surely is not counted",
      len(rl.detect(mark.copy(), f, office, ("n", 1), when=0)), 1)
f._get = picture_of(A, B[:4] + (.6,))
check("  the same one sure", len(rl.detect(mark.copy(), f, office, ("n", 1),
                                           when=300)), 2)
f._get = picture_of(B)
check("  and faint again a pass later, alone: still there",
      [b[4] for b in rl.detect(mark.copy(), f, office, ("n", 1), when=700)], [.30])
check("  not an hour later",
      len(rl.detect(mark.copy(), f, office, ("n", 1), when=4300)), 0)
check("  another camera remembers nothing of it",
      len(rl.detect(mark.copy(), f, office, ("n", 2), when=700)), 0)
f._get = picture_of(A, B[:4] + (.2,))
check("  after hours only the sure ones", (
    len(rl.detect(mark.copy(), f, office, ("n", 3), after_hours=True)),
    len(rl.detect(mark.copy(), f, office, ("n", 3), when=9000))), (1, 2))
office.ignore = {("n", 3): [(0, 0, 400, 600)]}
check("  beside a poster (a zone) nobody is made of a faint box",
      [b for b in rl.detect(mark.copy(), f, office, ("n", 3), when=20000)
       if not rl.ignored(b, office.ignore[("n", 3)])], [])
office.ignore = {}
check("  a room whose own bar was raised keeps it",
      len(rl.detect(mark.copy(), f, office, ("n", 4), conf=.4, when=9000)), 1)
f._get = picture_of(A[:4] + (.33,))
check("  at night a bar set for the old finder is no more than 0.30", (
    len(rl.detect(mark.copy(), f, office, ("n", 5), conf=.55, after_hours=True)),
    f.night_bar(None), f.night_bar(.28)), (1, None, .28))

office.alerts, office.ignore = True, {}
ready_, pf.ready = pf.ready, lambda *a, **k: True


def second(*old):
    """The finder sees nobody (or `new`), YOLOv8s these people."""
    raw_ = np.zeros((84, len(old)), np.float32)
    for i, (a, b, c, d, s) in enumerate(old):       # 1920x1080 in 1280x1280
        k = 1280 / 1920.
        raw_[:4, i] = ((a + c) / 2 * k, (b + d) / 2 * k + 280, (c - a) * k,
                       (d - b) * k)
        raw_[4, i] = s
    return lambda shape, name="yolo26m": (
        (lambda img: raw_) if name == pf.BLUR else picture_of()(shape))


f = pf.Finder(Yolo, get=second((300, 200, 500, 700, .62)))
check("an office read empty by day: the old finder is asked, and is believed "
      "where it is sure", [b[4] for b in rl.detect(
          mark.copy(), f, office, ("n", 6), when=0)], [.30])
check("  after hours it is not asked", len(rl.detect(
    mark.copy(), f, office, ("n", 6), after_hours=True)), 0)
f._get = second((300, 200, 500, 700, .50))
check("  nor believed where it is not sure (chairs, glass)", len(rl.detect(
    mark.copy(), f, office, ("n", 6), when=0)), 0)
office.alerts = False
f._get = second((300, 200, 500, 700, .62))
check("  nor asked of a street or a corridor", len(rl.detect(
    mark.copy(), f, office, ("n", 6), when=0)), 0)
pf.ready = ready_

seen = []


def counting(shape):
    look = picture_of(A)(shape)
    return lambda img: seen.append(1) or look(img)


f._get = counting
one = mark.copy()
f.people(one, .25), f.people(one, .10), f.people(one.copy(), .25)
check("one picture asked at two bars is read once", len(seen), 2)

print("-- the blur's own network, on the graphics")
raw = np.zeros((84, 5), np.float32)              # middle, size, 80 classes
raw[:4, 0], raw[4 + 62, 0] = (400, 664, 200, 100), .8        # a screen
raw[:4, 1], raw[4 + 62, 1] = (404, 664, 200, 100), .5        # the same again
raw[:4, 2], raw[4 + 63, 2] = (404, 664, 200, 100), .4        # another class
raw[:4, 3], raw[4 + 62, 3] = (900, 664, 100, 100), .1        # under the bar
raw[:4, 4], raw[4 + 56, 4] = (900, 664, 100, 100), .9        # a chair
check("a class's surest box, each class by itself, no chair",
      [(tuple(round(v) for v in b[:4]), round(b[4], 1), b[5]) for b in
       pf.read_v8(raw, 1280 / 1920., 0, 264, 1920, 1080, .25,
                  pb.BLUR_CLASSES)],
      [((450, 525, 750, 675), .8, 62), ((456, 525, 756, 675), .4, 63)])
_, k_, left_, top_ = pf.sheet(wide, (1280, 1280), 32)
_, k2_, left2_, top2_ = pf.sheet(wide, (736, 1280))
check("a wide picture lies on the square sheet's grid as on its own",
      (k_ == k2_, (left_ - left2_) % 32, (top_ - top2_) % 32), (True, 0, 0))

print("-- blurring")
grain = np.random.default_rng(1).integers(0, 255, wide.shape, np.uint8)
out = pb.anonymize(grain, pf.Finder(Yolo, get=lambda s: lambda img: rows[:1]))
check("somebody only the graphics' finder sees is blurred too",
      (bool((out[400:500, 150:250] != grain[400:500, 150:250]).mean() > .9),
       bool((out[900:, 900:] == grain[900:, 900:]).all())), (True, True))

ready_ = pf.ready
pf.ready = lambda *a, **k: True
Yolo.made = 0


def both(shape, name="yolo26m"):
    return lambda img: raw if name == pf.BLUR else rows[:0]


noise = np.random.default_rng(2).integers(0, 255, wide.shape, np.uint8)
out = pb.anonymize(noise, pf.Finder(Yolo, get=both))
check("a screen is blurred by the graphics, YOLOv8 not even made",
      (bool((out[560:640, 500:700] != noise[560:640, 500:700]).mean() > .9),
       Yolo.made), (True, 0))
out = pb.anonymize(noise, pf.Finder(Yolo, get=both),
                   keep=[(580, 590, 620, 610)])
check("  not where the picture's own AC light is in it",
      bool((out == noise).all()), True)


raw2 = np.zeros((84, 1), np.float32)
raw2[:4, 0], raw2[4 + 63, 0] = (640, 640, 100, 60), .8       # a laptop


def laptop(shape, name="yolo26m"):
    return lambda img: raw2 if name == pf.BLUR else one_[:]


one_ = rows[:0]
out = pb.anonymize(noise, pf.Finder(Yolo, get=laptop))
beside = (slice(420, 480), slice(960, 1000))     # behind it, by its height
check("an open laptop, nobody found at it: blurred where they would sit",
      bool((out[beside] != noise[beside]).mean() > .9), True)
one_ = np.array([[660, 342, 700, 382, .8, 0]], np.float32)
out = pb.anonymize(noise, pf.Finder(Yolo, get=laptop))
check("  somebody found there: the laptop's own box",
      bool((out[beside] == noise[beside]).all()), True)


def lost(shape, name="yolo26m"):
    if name == pf.BLUR:
        raise RuntimeError("device lost")
    return lambda img: rows[:0]


f = pf.Finder(Yolo, get=lost)
out = pb.anonymize(noise, f)
check("  its network failing: YOLOv8 on the processor blurs",
      (bool((out[2:40, 1:30] != noise[2:40, 1:30]).mean() > .9), Yolo.made,
       f.no_things), (True, 1, True))


# 23 Dec: YOLOv8's boxes are in parts of a pixel, and drawing one of an
# empty office's (Finder.alone) stopped the live check
class Lone(pf.Finder):
    def __init__(self):
        pass

    def things(self, frame, classes, conf):
        return [(10.4, 20.6, 50.5, 90.2, 0.71, 0)]

got = Lone().alone(None)
check("somebody alone in an office comes in whole pixels",
      (got, [type(v) for v in got[0][:4]]),
      ([(10, 21, 50, 90, pf.COUNTED)], [int] * 4))
pf.ready = ready_

print()
print("%d failed" % len(fails) if fails else "all passed")
raise SystemExit(1 if fails else 0)
