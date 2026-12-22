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
pb.people_boxes(wide, f)
check("  one failure alone is forgotten", f.failed, 0)

print("-- blurring")
grain = np.random.default_rng(1).integers(0, 255, wide.shape, np.uint8)
out = pb.anonymize(grain, pf.Finder(Yolo, get=lambda s: lambda img: rows[:1]))
check("somebody only the graphics' finder sees is blurred too",
      (bool((out[400:500, 150:250] != grain[400:500, 150:250]).mean() > .9),
       bool((out[900:, 900:] == grain[900:, 900:]).all())), (True, True))

print()
print("%d failed" % len(fails) if fails else "all passed")
raise SystemExit(1 if fails else 0)
