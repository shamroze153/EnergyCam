import cv2

import people_finder

# YOLOv8 (COCO) class IDs
PERSON = 0
TV_MONITOR = 62
LAPTOP = 63
KEYBOARD = 66
CELL_PHONE = 67
BLUR_CLASSES = [PERSON, TV_MONITOR, LAPTOP, KEYBOARD, CELL_PHONE]

DETECT_CONF = 0.25     # lower = blur more (but more false boxes)

# Which weights find the people: the "small" model, not the "nano" one, since
# 11 November. On that day's field audit, run over the same frames: Creative
# Room under its purple light, 0 people found by nano and 3 by small; Squat
# Wolf Room 0, 1 and 2 (there were 2); Room 4, 1 and 4; Marketing, 3 and 6.
# Small also stopped seeing the cafe's shoe rack as a person. It is about two
# and a half times the work per frame, which on the laptop is seconds a
# cycle, not minutes. Set ENERGYCAM_DETECTOR=yolov8n.pt in .env to go back
# if a slower machine cannot keep up. Downloads itself once (22 MB).
import os as _os
DETECTOR = _os.getenv("ENERGYCAM_DETECTOR", "yolov8s.pt")

# How much two boxes of the same class may overlap before one is thrown away.
# This is the knob for a person counted twice, and it is not the confidence
# knob. Confidence decides how faint a detection may be, so raising it to clear
# a duplicate also discards the far-off, half-hidden person the room most needs
# seen -- trading a harmless over-count for the one error that matters. This
# only ever removes a box sitting on top of another box.
DETECT_IOU = 0.7       # ultralytics' own default
DETECT_IMGSZ = 1280    # high resolution catches small/far screens (snapshots are rare, so speed is fine)

# Fixed areas to ALWAYS blur (x1, y1, x2, y2) in full-resolution pixels.
# Use zone_picker.py to draw them (e.g. wall TV, whiteboard, glass door).
FIXED_ZONES = []

PADDING = 15        # box ke charon taraf thoda extra blur
BLOCKS_ACROSS = 8   # jitna kam number, utna strong blur

# OPTIONAL strict privacy: also pixelate the WHOLE picture lightly so text on any
# screen/whiteboard the AI missed is unreadable (AC units stay sharp). Off by
# default because the snapshot becomes hard to read; use FIXED_ZONES instead.
BACKGROUND_PIXELATE = False
BACKGROUND_BLOCKS_ACROSS = 96   # lower = blurrier picture
AC_SHARP_PADDING = 40


def _pixelate(img, blocks_across):
    h, w = img.shape[:2]
    bx = max(1, min(blocks_across, w))
    by = max(1, round(bx * h / w))
    small = cv2.resize(img, (bx, by), interpolation=cv2.INTER_LINEAR)
    return cv2.resize(small, (w, h), interpolation=cv2.INTER_NEAREST)


def _blur_region(frame, x1, y1, x2, y2):
    h, w = frame.shape[:2]
    x1, y1 = max(0, x1 - PADDING), max(0, y1 - PADDING)
    x2, y2 = min(w, x2 + PADDING), min(h, y2 + PADDING)
    if x2 - x1 <= 0 or y2 - y1 <= 0:
        return
    frame[y1:y2, x1:x2] = _pixelate(frame[y1:y2, x1:x2], BLOCKS_ACROSS)


def _is_the_ac(box, keep, ratio=0.5):
    """The box lies over one of the picture's own AC spots (its light or
    flap): what was taken for a screen is the unit itself."""
    for (ax1, ay1, ax2, ay2) in keep:
        ix = max(0, min(box[2], ax2) - max(box[0], ax1))
        iy = max(0, min(box[3], ay2) - max(box[1], ay1))
        if ix * iy >= ratio * max(1, (ax2 - ax1) * (ay2 - ay1)):
            return True
    return False


def _at_the_laptop(box, people):
    """An open laptop with nobody found at it: the box and its own size again
    on every side, where whoever uses it sits. 21 Dec, 141 Learning Center:
    somebody in a white cap and dark clothes on a dark chair, hands on the
    keys, whom neither network saw at any bar."""
    x1, y1, x2, y2 = box[:4]
    r = max(x2 - x1, y2 - y1)
    wide = (x1 - r, y1 - r, x2 + r, y2 + r)
    for p in people:
        if min(p[2], wide[2]) > max(p[0], wide[0]) \
                and min(p[3], wide[3]) > max(p[1], wide[1]):
            return tuple(box[:4])
    return wide


def count_people(frame, model, conf=None, imgsz=None, iou=None):
    """How many people this frame contains, at the same confidence used for blurring.

    The blur step and the occupancy step used to disagree: anything detected at
    DETECT_CONF was blurred, but the room only counted as occupied at a higher
    threshold, so a person could be pixelated in a snapshot captioned 'room empty'.
    unified_system calls this before sending such an alert. If a person is visible
    enough to need blurring, the room is not empty.

    imgsz trades accuracy for speed. The default is high because snapshots are
    rare and a small far-off screen has to be caught. The room loop passes a
    lower one: it is looking for people, not phone screens, and it has tens of
    cameras to get through before any of the counts mean anything.
    """
    return len(people_boxes(frame, model, conf, imgsz, iou))


def people_boxes(frame, model, conf=None, imgsz=None, iou=None):
    """The same detections, as (x1, y1, x2, y2, confidence) instead of a count.

    A count tells you a room has somebody in it. It does not tell you WHERE
    the somebody is, which is the only thing that helps when a room insists it
    has one person in it all night: a count cannot be argued with, a box drawn
    on the picture can. Rooms that need a false detection filtered out, and
    check_room.py which draws them, both work from this.

    Since 22 Dec a model may be a people_finder.Finder, which finds people on
    the laptop's graphics; where it cannot say, YOLOv8 is asked as before.
    """
    if isinstance(model, people_finder.Finder):
        got = model.people(frame, conf or DETECT_CONF)
        if got is not None:
            return got
    results = model(frame, classes=[PERSON], conf=conf or DETECT_CONF,
                    imgsz=imgsz or DETECT_IMGSZ, iou=iou or DETECT_IOU,
                    verbose=False)
    boxes = results[0].boxes
    out = []
    for xyxy, score in zip(boxes.xyxy.tolist(), boxes.conf.tolist()):
        x1, y1, x2, y2 = (int(round(v)) for v in xyxy)
        out.append((x1, y1, x2, y2, float(score)))
    return out



def anonymize(frame, model, conf=None, keep=()):
    """Returns a COPY of the frame with people, screens, keyboards, phones and
    fixed zones blurred. The rest of the room stays clear. keep: this very
    picture's AC spots, [(x1, y1, x2, y2)], never blurred for a screen.

    Until 23 Dec the spots were those of one old conference room camera
    (ac_config), whatever the camera: two places of every picture, one near the
    middle, where a screen stayed clear."""
    out = frame.copy()
    bar = conf or DETECT_CONF
    things, people = None, []
    # people the graphics' finder sees and YOLOv8 does not are blurred too, the
    # faint ones the loop counts beside somebody sure among them (23 Dec: until
    # then a head over a monitor was counted, and left clear). A faint one on an
    # AC is the AC.
    if isinstance(model, people_finder.Finder):
        for b in model.people(frame, min(bar, people_finder.FAINT)) or []:
            if b[4] >= bar or not _is_the_ac(b, keep):
                _blur_region(out, *b[:4])
                people.append(b)
        # a little lower than the bar on the processor: the same network,
        # but a box at the very bar may fall on either side of it
        things = model.things(frame, BLUR_CLASSES, bar * 0.8)
    if things is None:
        got = model(frame, classes=BLUR_CLASSES, conf=bar, imgsz=DETECT_IMGSZ, verbose=False)[0].boxes
        things = [tuple(b) + (s, c) for b, s, c in zip(got.xyxy.tolist(), got.conf.tolist(), got.cls.tolist())]
    people += [b for b in things if int(b[5]) == PERSON]
    for b in things:
        x1, y1, x2, y2 = map(int, b[:4])
        cls = b[5]
        # The AI sometimes mistakes an AC unit for a TV/monitor. Never blur an AC
        # because of a non-person box; people are always blurred.
        if int(cls) != PERSON and _is_the_ac(b, keep):
            continue
        if int(cls) == LAPTOP:
            wide = _at_the_laptop(b, people)
            if not _is_the_ac(wide, keep):
                x1, y1, x2, y2 = map(int, wide)
        _blur_region(out, x1, y1, x2, y2)
    for (x1, y1, x2, y2) in FIXED_ZONES:
        _blur_region(out, x1, y1, x2, y2)

    if not BACKGROUND_PIXELATE:
        return out
    final = _pixelate(out, BACKGROUND_BLOCKS_ACROSS)
    for (x1, y1, x2, y2) in keep:         # people over an AC stay strongly blurred
        x1, y1 = max(0, int(x1) - AC_SHARP_PADDING), max(0, int(y1) - AC_SHARP_PADDING)
        x2, y2 = int(x2) + AC_SHARP_PADDING, int(y2) + AC_SHARP_PADDING
        final[y1:y2, x1:x2] = out[y1:y2, x1:x2]
    return final
