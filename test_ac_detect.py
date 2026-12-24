"""Checks on reading an air conditioner's display.

The frames here are built, not filmed, so these are not a claim that the real
camera reads correctly -- that was established by measuring two real frames of
the Admin Room, and the numbers from that measurement are in ac_units.yaml.
What these checks defend is the part that can rot quietly: that the thresholds
in the file still separate a lit display from a dark one, and that every way of
not knowing returns "I do not know" instead of a confident wrong answer.

A wrong "off" means nobody is sent to a room that is cooling itself all night.
A wrong "on" means somebody walks upstairs for nothing and stops believing the
system. Refusing to answer costs neither.
"""
import os
import shutil
import sys

import cv2
import numpy as np
import yaml

import ac_detect

ON_DISK = yaml.safe_load(open("ac_units.yaml"))["rooms"]

# The checks below read the real calibration against pictures drawn here --
# a grey frame with a lit box painted on. Those pictures are not of the
# room, so a calibration carrying an anchor rightly refuses them as "the
# camera has moved". The anchor is exercised on its own further down; for
# everything else the anchor is set aside, so these checks keep testing the
# box and the threshold rather than failing on a room they were never of.
def without_anchors(cfg):
    out = dict(cfg, units=[{k: v for k, v in unit.items() if k != "anchor"}
                           for unit in cfg.get("units", [])])
    # The other lighting's block too (Admin Room's colour:, 15 Nov).
    for other in ("colour", "infrared"):
        if cfg.get(other):
            out[other] = without_anchors(cfg[other])
    return out


UNITS = {room: without_anchors(cfg) for room, cfg in ON_DISK.items()}
FAILED = []


def ok(label, condition):
    print("%s %s" % ("OK  " if condition else "FAIL", label))
    if not condition:
        FAILED.append(label)


def grey(width=1920, height=1080, level=60):
    """A frame with all three channels equal: what an infrared camera sends."""
    return np.full((height, width, 3), level, dtype=np.uint8)


def with_lit_display(room="Admin Room", level=60):
    """The same frame, with bright strokes inside the calibrated box."""
    cfg = UNITS[room]
    frame = grey(*cfg["frame_size"], level=level)
    x1, y1, x2, y2 = cfg["units"][0]["led_roi"]
    # Alternating columns: digits are strokes on a dark face, not a bright
    # rectangle, and it is that mixture which produces the contrast.
    frame[y1:y2, x1:x2:2] = 235
    return frame



def check_inverted(ok):
    """A unit that goes dark when it runs is still a unit.

    Marketing produced the same result twice, in the right order both
    times: nothing lights up when those five units start, something goes
    dark instead -- a vent flap opening onto a cavity, or a display that
    switches itself off once running. The tool only knew how to find
    things that light up, so it called the frames swapped and refused.

    Which side means "running" is read back off the two measurements
    rather than stored as a separate flag, so the numbers and the
    direction cannot drift apart.
    """
    bright = np.full((1080, 1920, 3), 60, np.uint8)
    bright[20:50, 10:40] = np.random.default_rng(3).integers(
        0, 255, (30, 30, 3), dtype=np.uint8)          # high contrast
    flat = np.full((1080, 1920, 3), 60, np.uint8)     # low contrast

    normal = {"R": {"frame_size": [1920, 1080], "units": [
        {"label": "glows", "led_roi": [10, 20, 40, 50],
         "led_std_threshold": 18.0,
         "measured": {"on_std": 36.8, "off_std": 1.1}}]}}
    ok("a unit that lights up reads on when the box is bright",
       ac_detect.read_room(bright, "R", normal)[0] == "on")
    ok("and off when it is flat",
       ac_detect.read_room(flat, "R", normal)[0] == "off")

    # The same box and threshold, with the measurements the other way round.
    inverted = {"R": {"frame_size": [1920, 1080], "units": [
        {"label": "goes dark", "led_roi": [10, 20, 40, 50],
         "led_std_threshold": 18.0,
         "measured": {"on_std": 1.1, "off_std": 36.8}}]}}
    ok("a unit that goes dark reads ON when the box is flat",
       ac_detect.read_room(flat, "R", inverted)[0] == "on")
    ok("and OFF when it is bright",
       ac_detect.read_room(bright, "R", inverted)[0] == "off")

    # A calibration written before any of this has no measurements to read
    # the direction from, and must keep behaving as it always did.
    older = {"R": {"frame_size": [1920, 1080], "units": [
        {"label": "old", "led_roi": [10, 20, 40, 50],
         "led_std_threshold": 18.0}]}}
    ok("a calibration with no measurements still reads the old way",
       ac_detect.read_room(bright, "R", older)[0] == "on")

    source = open("calibrate_room.py", encoding="utf-8").read()
    ok("the refusal offers --inverted rather than only blaming the order",
       "--inverted" in source and "goes dark rather than lighting up"
       in source)
    ok("and the gap is measured in whichever direction it runs",
       "gap = abs(on_std - off_std)" in source)

    # --inverted took its own branch and never set the box the rest of the
    # function works from, so it crashed on the line after announcing
    # itself. The branch that chooses a candidate has to choose one.
    branch = source.split("if args.inverted:")[1].split("else:")[0]
    ok("the inverted branch picks a box like every other path",
       "box = found[args.choice - 1][\"box\"]" in branch)
    ok("and honours --choice the same way",
       "--choice must be between 1 and" in branch)


def check_colour_in_box(ok):
    """Something coloured in a louvre's box is unread, never running (18 Dec,
    Prompt Cafe: party balloons in General 1's box read "running")."""
    grey = np.full((1080, 1920, 3), 150, np.uint8)
    grey[20:50, 10:40] = np.random.default_rng(5).integers(
        60, 255, (30, 30, 1), dtype=np.uint8)
    balloon = grey.copy()
    balloon[20:50, 10:25] = (0, 230, 230)          # yellow, BGR
    unit = {"label": "G1", "led_roi": [10, 20, 40, 50],
            "led_std_threshold": 11.0, "colour_max": 0.05,
            "measured": {"on_std": 40.0, "off_std": 2.0}}
    ok("a grey box with contrast still reads running under colour_max",
       ac_detect._read_unit(grey, unit, 1920, 1080) == ("lit", True))
    ok("a balloon in the box is unread, not running",
       ac_detect._read_unit(balloon, unit, 1920, 1080) == ("lit", None))
    plain = dict(unit)
    del plain["colour_max"]
    ok("without colour_max the old reading stands",
       ac_detect._read_unit(balloon, plain, 1920, 1080)[0] == "lit")
    # 21 Dec: a flap-only unit -- an open flap is not proof it runs
    flap = dict(unit, needs_light=True)
    ok("needs_light: an open flap is unread, never running",
       ac_detect._read_unit(grey, flap, 1920, 1080) == ("lit", None))
    shut = np.full((1080, 1920, 3), 150, np.uint8)
    ok("needs_light: a shut flap is still off",
       ac_detect._read_unit(shut, flap, 1920, 1080) == ("lit", False))
    room = {"expect": "colour", "frame_size": [1920, 1080], "units": [flap]}
    ok("needs_light: the room is unknown, not running",
       ac_detect.read_room(grey, "R", {"R": room})[0] is None)


def check_washed_out(ok):
    """A face the light washes out is unread, not off (20 Nov, Marketing's
    M2: from about 16:30 the whole unit is one flat bright shade and its
    light cannot be seen, running or not)."""
    lit = np.full((1080, 1920, 3), 150, np.uint8)
    lit[20:50, 10:40] = np.random.default_rng(5).integers(
        100, 255, (30, 30, 3), dtype=np.uint8)
    dim_off = np.full((1080, 1920, 3), 150, np.uint8)
    washed = np.full((1080, 1920, 3), 205, np.uint8)
    unit = {"label": "M2", "led_roi": [10, 20, 40, 50],
            "led_std_threshold": 11.0, "bright_max": 185,
            "measured": {"on_std": 18.1, "off_std": 2.8}}
    one = {"R": {"frame_size": [1920, 1080], "units": [unit]}}
    ok("a lit light still reads on under bright_max",
       ac_detect.read_room(lit, "R", one)[0] == "on")
    ok("a dark one on a normal face still reads off",
       ac_detect.read_room(dim_off, "R", one)[0] == "off")
    state, why, running = ac_detect.read_units(washed, "R", one)
    ok("a washed-out face is unread, not off",
       state is None and "washes" in why and running is None)
    other = {"label": "M1", "led_roi": [100, 20, 130, 50],
             "led_std_threshold": 11.0,
             "measured": {"on_std": 40.0, "off_std": 1.0}}
    two = {"R": {"frame_size": [1920, 1080], "units": [other, unit]}}
    both = washed.copy()
    both[20:50, 100:130] = np.random.default_rng(6).integers(
        0, 255, (30, 30, 3), dtype=np.uint8)
    state, why, running = ac_detect.read_units(both, "R", two)
    ok("another unit running beside it still makes the room on, one of one",
       state == "on" and running == 1 and "1 unread (washed out" in why)
    state, why, running = ac_detect.read_units(washed, "R", two)
    ok("the other off and this one washed out: the room unknown, not off",
       state is None and running == 0 and "not read this time" in why
       and "cannot be seen" not in why)


def check_people_masked(ok):
    """A change where a person stands is that person moving.

    Marketing's preview put all six candidates on people -- somebody bent
    over a desk, two at the back -- and none on the five units in plain
    view near the ceiling. Thirty seconds apart, in a room in use, the
    biggest differences between two frames are people, and one at the far
    end of an open-plan office is small enough to pass as a display.
    """
    import calibrate_room as cr

    off = np.full((1080, 1920, 3), 40, np.uint8)
    on = off.copy()
    # A "display" lights up near the ceiling...
    on[100:116, 1400:1440] = 240
    # ...and a person moves at a desk, which also lights pixels up.
    on[700:716, 500:540] = 240

    everything = cr.candidates(on, off)
    ok("without a mask the moving person is a candidate",
       any(b["box"][1] > 600 for b in everything))

    person = [(470, 650, 600, 900)]
    masked = cr.candidates(on, off, people=person)
    ok("with the person masked, they are not",
       not any(b["box"][1] > 600 for b in masked))
    ok("and the display near the ceiling still is",
       any(b["box"][1] < 200 for b in masked))

    ok("boxes that touch overlap", cr.overlaps((0, 0, 10, 10),
                                               [(5, 5, 20, 20)]))
    ok("boxes that do not, do not", not cr.overlaps((0, 0, 10, 10),
                                                    [(11, 11, 20, 20)]))


def check_several_units(ok):
    """A room with five air conditioners is not five rooms.

    calibrate_room.py wrote one unit and refused a second; the only way to
    record another was --replace, which deleted the first. On a room with
    five units that is one switch-on by a technician and four measurements
    silently lost -- and the only way to discover it was to do it.
    """
    import tempfile

    import calibrate_room as cr

    folder = tempfile.mkdtemp()
    path = os.path.join(folder, "ac_units.yaml")
    cr.write_config(path, "Marketing", "dvr2", 13, (1920, 1080), False,
                    "unit 1, left", (10, 20, 40, 50), 18.0,
                    36.0, 1.0, 240, 120, "2026-11-10T17:00+0500",
                    anchor="AAA")
    cr.write_config(path, "Wellows", "dvr2", 15, (1920, 1080), False,
                    "only unit", (60, 70, 90, 100), 15.0,
                    30.0, 2.0, 230, 110, "2026-11-10T17:05+0500",
                    anchor="BBB")
    for n in (2, 3):
        cr.add_unit(path, "Marketing", "unit %d, right" % n,
                    (100 * n, 20, 100 * n + 30, 50), 17.0,
                    35.0, 1.5, 238, 118, "2026-11-10T17:10+0500",
                    anchor="CCC")

    loaded = yaml.safe_load(open(path))["rooms"]
    ok("a room can hold more than one unit",
       len(loaded["Marketing"]["units"]) == 3)
    ok("and they are told apart by label",
       [u["label"] for u in loaded["Marketing"]["units"]]
       == ["unit 1, left", "unit 2, right", "unit 3, right"])
    ok("the first unit is not overwritten",
       loaded["Marketing"]["units"][0]["led_roi"] == [10, 20, 40, 50])
    ok("another room is left alone",
       loaded["Wellows"]["units"][0]["led_roi"] == [60, 70, 90, 100])
    ok("the room's own settings are kept",
       loaded["Marketing"]["channel"] == 13)

    # The comments are the reasoning behind each threshold. A reload-and-dump
    # would produce valid YAML and delete all of them.
    ok("the reasoning in the file survives an append",
       "# The lighting the measurement" in open(path).read())

    # Two units with the same label cannot be told apart in an alert.
    try:
        cr.add_unit(path, "Marketing", "unit 1, left", (1, 2, 3, 4), 9.0,
                    20.0, 1.0, 200, 100, "x")
        ok("a repeated label is refused", False)
    except SystemExit as e:
        ok("a repeated label is refused", "already has a unit" in str(e))
    try:
        cr.add_unit(path, "Nowhere", "u", (1, 2, 3, 4), 9.0, 20.0, 1.0,
                    200, 100, "x")
        ok("adding to a room not in the file is refused", False)
    except SystemExit as e:
        ok("adding to a room not in the file is refused",
           "not in" in str(e))

    # And the detector must read all of them: any one running means the
    # room is being cooled, so one unit on is not an off room.
    frame = np.full((1080, 1920, 3), 60, np.uint8)
    frame[20:50, 10:40] = np.random.default_rng(1).integers(
        0, 255, (30, 30, 3), dtype=np.uint8)          # unit 1 lit
    config = {"Marketing": {"frame_size": [1920, 1080], "units": [
        {"label": "a", "led_roi": [10, 20, 40, 50], "led_std_threshold": 18.0},
        {"label": "b", "led_roi": [200, 20, 230, 50], "led_std_threshold": 17.0},
        {"label": "c", "led_roi": [300, 20, 330, 50], "led_std_threshold": 17.0},
    ]}}
    state, why = ac_detect.read_room(frame, "Marketing", config)
    ok("one unit of three running reads as on", state == "on")
    ok("and the reason says how many were read", why == "3 unit(s) read")

    dark = np.full((1080, 1920, 3), 60, np.uint8)
    ok("all three dark reads as off",
       ac_detect.read_room(dark, "Marketing", config)[0] == "off")

    shutil.rmtree(folder)



def check_louvre_darkness(ok):
    """A louvre read by its darkness (19 Nov): open is dark between the
    slats, and a change of light that lifts the contrast is not."""
    print("-- a louvre is running only when its inside shows dark")
    box = [100, 100, 112, 115]
    unit = {"label": "louvre", "led_roi": box, "led_std_threshold": 22.5,
            "dark_max": 0.66,
            "measured": {"on_std": 36.95, "off_std": 8.04}}
    units = {"Cafe": {"frame_size": [300, 300], "units": [unit]}}
    x1, y1, x2, y2 = box

    def tower():
        return np.full((300, 300, 3), 180, dtype=np.uint8)

    shut = tower()
    opened = tower()
    opened[y1:y2:3, x1:x2] = 25          # dark slats every third row
    opened[y1 + 1:y2:3, x1:x2] = 25
    # 19 Nov 07:09: the ceiling lights off, the neon's pink on the edge of
    # the tower -- a bright gradient across the box, contrast like an open
    # louvre, nothing dark in it.
    lit = tower()
    for i in range(x2 - x1):
        lit[y1 - 5:y2 + 5, x1 + i] = 150 + 8 * i
    ok("open slats: dark (%.2f)" % ac_detect.darkness(opened, box),
       ac_detect.darkness(opened, box) < 0.3)
    ok("a shut louvre: about 1 (%.2f)" % ac_detect.darkness(shut, box),
       abs(ac_detect.darkness(shut, box) - 1) < 0.05)
    ok("a gradient of light has contrast above the threshold (%.0f)"
       % ac_detect.contrast(lit, box), ac_detect.contrast(lit, box) > 22.5)
    ok("  but is not dark (%.2f)" % ac_detect.darkness(lit, box),
       ac_detect.darkness(lit, box) > 0.66)
    ok("open reads on", ac_detect.read_room(opened, "Cafe", units)[0] == "on")
    ok("shut reads off", ac_detect.read_room(shut, "Cafe", units)[0] == "off")
    ok("the light on the tower reads off, not on",
       ac_detect.read_room(lit, "Cafe", units)[0] == "off")
    flat = tower()
    flat[y1:y2, x1:x2] = 40               # a shadow over the whole box
    ok("an even shadow over the box is not an open louvre",
       ac_detect.read_room(flat, "Cafe", units)[0] == "off")
    plain = {"Cafe": {"frame_size": [300, 300],
                      "units": [dict(unit, dark_max=None)]}}
    ok("without dark_max the contrast alone reads it, as before (on)",
       ac_detect.read_room(lit, "Cafe", plain)[0] == "on")
    # A unit set unread is not read at all; the room counts it unseen.
    two = {"Cafe": {"frame_size": [300, 300], "unseen_units": 1,
                    "units": [unit, dict(unit, unread=True)]}}
    state, why, running = ac_detect.read_units(opened, "Cafe", two)
    ok("an unread unit is left out: one read, running (%s)" % why,
       state == "on" and running == 1)
    state, why, _ = ac_detect.read_units(shut, "Cafe", two)
    ok("and with it unseen, a shut louvre beside it is not an 'off' room",
       state is None)
    # 17 Dec: a louvre ajar -- contrast between shut and open, not dark --
    # is unread with doubt_std, and still off without it.
    ajar = tower()
    ajar[y1:y2:4, x1:x2] = 120           # thin grey lines between the vanes
    c_ajar = ac_detect.contrast(ajar, box)
    ok("vanes a little apart: contrast between shut and open (%.0f)" % c_ajar,
       8 < c_ajar < 36)
    doubting = {"Cafe": {"frame_size": [300, 300],
                         "units": [dict(unit, doubt_std=c_ajar - 2)]}}
    ok("without doubt_std it reads off, as before",
       ac_detect.read_room(ajar, "Cafe", units)[0] == "off")
    ok("with doubt_std it is unread: the room unknown, not off",
       ac_detect.read_room(ajar, "Cafe", doubting)[0] is None)
    ok("  a shut louvre still reads off",
       ac_detect.read_room(shut, "Cafe", doubting)[0] == "off")
    ok("  and an open one still on",
       ac_detect.read_room(opened, "Cafe", doubting)[0] == "on")
    check_louvre_at_the_edge(ok)


def check_louvre_at_the_edge(ok):
    """23 Nov: the cafe's tower 6 ran all evening and read "off" 19:17-19:44.
    Its box is at the tower's right edge, so the ring round it is half the
    doorway behind, which went dark at nightfall. `dark_ref` measures the
    box against the tower's own face instead."""
    print("-- a louvre at the unit's edge is measured against the unit")
    box = [100, 100, 112, 115]
    face = [85, 105, 95, 130]
    unit = {"label": "tower 6", "led_roi": box, "led_std_threshold": 30.5,
            "dark_max": 0.60,
            "measured": {"on_std": 37.3, "off_std": 23.6}}
    x1, y1, x2, y2 = box

    def tower(behind):
        frame = np.full((300, 300, 3), behind, dtype=np.uint8)
        frame[y1:200, 70:x2] = 180       # the tower; its top and right edge
        return frame                     # are the box's top and right edge

    night_open = tower(40)
    night_open[y1:y2:3, x1:x2] = 30      # dark slats, as at 19:17
    night_open[y1 + 1:y2:3, x1:x2] = 30
    ring = ac_detect.darkness(night_open, box)
    own = ac_detect.darkness(night_open, box, ref=face)
    ok("against the dark doorway the open louvre looks shut (%.2f)" % ring,
       ring > 0.60)
    ok("against the tower's own face it is open (%.2f)" % own, own < 0.30)
    with_ref = {"Cafe": {"frame_size": [300, 300],
                         "units": [dict(unit, dark_ref=face)]}}
    ring_only = {"Cafe": {"frame_size": [300, 300], "units": [unit]}}
    ok("so with dark_ref it reads running",
       ac_detect.read_room(night_open, "Cafe", with_ref)[0] == "on")
    ok("(the ring alone read it off -- the bug)",
       ac_detect.read_room(night_open, "Cafe", ring_only)[0] == "off")
    night_shut = tower(40)
    ok("a shut louvre against the same dark doorway still reads off",
       ac_detect.read_room(night_shut, "Cafe", with_ref)[0] == "off")
    day_shut = tower(250)
    ok("and against the bright doorway by day too",
       ac_detect.read_room(day_shut, "Cafe", with_ref)[0] == "off")
    astray = {"Cafe": {"frame_size": [300, 300],
                       "units": [dict(unit, dark_ref=[290, 0, 310, 20])]}}
    ok("a dark_ref off the frame is refused, not read",
       ac_detect.read_room(night_open, "Cafe", astray)[0] is None)


def check_head_and_shadow(ok):
    """26 Nov: a head in front of a tower is one dark patch, an open louvre
    a ladder of slats (`slats_min`); a shadow line under a shut flap is the
    box's darkest tenth, not its median (`dark_pct`); `min_std` asks a
    darker-read unit for its own contrast."""
    print("-- a head is not a louvre; a shadow line is not an open flap")
    box = [100, 100, 112, 118]
    unit = {"label": "tower", "led_roi": box, "led_std_threshold": 40.0,
            "dark_max": 0.57, "slats_min": 3,
            "measured": {"on_std": 50.0, "off_std": 10.0}}
    units = {"Cafe": {"frame_size": [300, 300], "units": [unit]}}
    x1, y1, x2, y2 = box
    opened = np.full((300, 300, 3), 190, dtype=np.uint8)
    for y in range(y1 + 1, y2 - 1, 3):
        opened[y, x1:x2] = 40           # five dark gaps between the vanes
    head = np.full((300, 300, 3), 190, dtype=np.uint8)
    head[y1 + 8:y2, x1 + 4:x2] = 45     # one dark patch over the box
    ok("an open louvre counts its slats (%d)" % ac_detect.slats(opened, box),
       ac_detect.slats(opened, box) >= 3)
    ok("a head counts none or one (%d)" % ac_detect.slats(head, box),
       ac_detect.slats(head, box) <= 1)
    ok("the head is dark and contrasty enough to have read running",
       ac_detect.darkness(head, box) < 0.57
       and ac_detect.contrast(head, box) >= 20)
    ok("open reads on", ac_detect.read_room(opened, "Cafe", units)[0] == "on")
    ok("the head reads off", ac_detect.read_room(head, "Cafe", units)[0] == "off")
    plain = {"Cafe": {"frame_size": [300, 300],
                      "units": [dict(unit, slats_min=None)]}}
    ok("(without slats_min it read on -- the ghost)",
       ac_detect.read_room(head, "Cafe", plain)[0] == "on")

    flap = [100, 100, 154, 110]
    fx1, fy1, fx2, fy2 = flap
    shut = np.full((300, 300, 3), 150, dtype=np.uint8)
    shut[fy1 + 1:fy1 + 3, fx1:fx2] = 50  # the thin shadow line at dawn
    slot = np.full((300, 300, 3), 150, dtype=np.uint8)
    slot[fy1 + 1:fy2 - 2, fx1:fx2] = 50  # the open slot fills the box
    split = {"label": "split", "led_roi": flap, "led_std_threshold": 28.4,
             "dark_max": 0.46, "measured": {"on_std": 34.6, "off_std": 22.3}}
    tenth = {"R": {"frame_size": [300, 300], "units": [split]}}
    median = {"R": {"frame_size": [300, 300],
                    "units": [dict(split, dark_pct=50, dark_max=0.71)]}}
    ok("the darkest tenth reads the shadow line as open (the ghost)",
       ac_detect.read_room(shut, "R", tenth)[0] == "on")
    ok("the median reads it shut",
       ac_detect.read_room(shut, "R", median)[0] == "off")
    ok("and the open slot still open",
       ac_detect.read_room(slot, "R", median)[0] == "on")
    strict = {"R": {"frame_size": [300, 300],
                    "units": [dict(split, min_std=60)]}}
    ok("min_std: an open slot not that contrasty is not read running",
       ac_detect.read_room(slot, "R", strict)[0] == "off")


def check_lamps_off(ok):
    """17 Dec: Wellows' W1 ran all night in a dark room. With the lamps off
    its louvre is not seen but its lights are: the unit's `lamps_off:` reads
    them, only where its own view check matches."""
    print("-- a unit read by its lights once the room's lamps are off")
    rng = np.random.default_rng(5)
    lit = cv2.resize(rng.integers(90, 220, (20, 30), dtype=np.uint8),
                     (300, 200), interpolation=cv2.INTER_CUBIC)
    lit = np.dstack([lit] * 3)
    night = np.full((200, 300, 3), 45, dtype=np.uint8)
    night[100:104, 100:104] = 150                       # the standby light
    running = night.copy()
    running[100:105, 118:124] = 250                     # and the bright one
    by_day, by_night = [40, 60, 60, 70], [112, 94, 130, 112]
    rg_day, rg_night = [30, 40, 90, 90], [90, 90, 112, 116]
    unit = {"label": "W1", "led_roi": by_day, "led_std_threshold": 200.0,
            "measured": {"on_std": 300.0, "off_std": 1.0},
            "anchor_roi": rg_day,
            "anchor": ac_detect.pack(ac_detect.fingerprint(
                lit, tuple(rg_day), hide=tuple(by_day))),
            "lamps_off": {
                "led_roi": by_night, "led_std_threshold": 20.0,
                "measured": {"on_std": 51.5, "off_std": 3.4},
                "anchor_roi": rg_night,
                "anchor": ac_detect.pack(ac_detect.fingerprint(
                    night, tuple(rg_night), hide=tuple(by_night)))}}
    units = {"R": {"frame_size": [300, 200], "units": [unit]}}
    read = lambda frame, u=units: ac_detect.read_units(frame, "R", u)
    ok("lamps on: read by its louvre", read(lit)[0] == "off")
    ok("lamps off, one light: standby, off", read(night)[0] == "off")
    ok("lamps off, the bright light too: running",
       read(running)[0] == "on" and read(running)[2] == 1)
    moved = np.roll(running, 9, axis=1)
    ok("the camera moved in the dark: refused",
       read(moved)[0] is None and "moved" in read(moved)[1])
    old = {"R": {"frame_size": [300, 200],
                 "units": [{k: v for k, v in unit.items()
                            if k != "lamps_off"}]}}
    ok("(without it the dark room was not read)", read(running, old)[0] is None)


def check_light_and_flap(ok):
    """21 Dec (Shamroze: "srf flap open na dekha kro, led + flap open dekha
    kro please"): an open flap is running only with its light lit."""
    print("-- an open flap runs only with its light")
    frame = np.full((200, 300, 3), 60, dtype=np.uint8)
    frame[50:60, 50:60:2] = 220                    # the flap open
    lit = frame.copy()
    lit[20:26, 200:212:2] = 240                    # its light on
    light = {"led_roi": [198, 18, 214, 28], "led_std_threshold": 20.0}
    flap = {"label": "the split's flap", "led_roi": [48, 48, 62, 62],
            "led_std_threshold": 20.0}
    room = {"R": {"frame_size": [300, 200], "units": [flap]}}
    keep = ac_detect.FLAP_ALONE_RUNS
    ac_detect.FLAP_ALONE_RUNS = False
    try:
        ok("flap open, no light box: unknown, never on",
           ac_detect.read_units(lit, "R", room)[0] is None)
        sure = {"R": {"frame_size": [300, 200],
                      "units": [dict(flap, flap_runs=True)]}}
        ok("  but on where the unit was seen to shut its flap when switched"
           " off (`flap_runs`: Prompt Cafe, the night of 23 Dec)",
           ac_detect.read_units(lit, "R", sure)[0] == "on")
        ok("  and off with that flap shut",
           ac_detect.read_units(frame * 0 + 60, "R", sure)[0] == "off")
        withl = {"R": {"frame_size": [300, 200],
                       "units": [dict(flap, light=light)]}}
        ok("flap open and its light lit: on",
           ac_detect.read_units(lit, "R", withl)[0] == "on")
        ok("flap open, its light dark: unknown (off with the flap left open,"
           " or running with the display switched off)",
           ac_detect.read_units(frame, "R", withl)[0] is None)
        known = {"R": {"frame_size": [300, 200], "units": [dict(
            flap, light=dict(light, dark_is_off=True))]}}
        ok("  off where the display is known never to be switched off",
           ac_detect.read_units(frame, "R", known)[0] == "off")
        shut = np.full((200, 300, 3), 60, dtype=np.uint8)
        shut[20:26, 200:212:2] = 240
        ok("flap shut, light lit: off (a running unit opens its flap)",
           ac_detect.read_units(shut, "R", withl)[0] == "off")
        off_frame = dict(light, led_roi=[290, 18, 310, 28])
        ok("its light's box off the picture: unknown",
           ac_detect.read_units(lit, "R", {"R": {
               "frame_size": [300, 200],
               "units": [dict(flap, light=off_frame)]}})[0] is None)
        ok("a display is its own light: on as before",
           ac_detect.read_units(lit, "R", {"R": {
               "frame_size": [300, 200],
               "units": [dict(flap, label="its display")]}})[0] == "on")
        import night_mail
        ok("the picture boxes both, flap and light",
           [k for _, k in night_mail.running_marks(
               lit, withl["R"])] == ["flap+light", "light"])
        ok("  and nothing for a flap alone",
           night_mail.running_marks(lit, room["R"]) == [])
    finally:
        ac_detect.FLAP_ALONE_RUNS = keep


def check_flap_angles(ok):
    """17 Dec: 141 Room 29's flap stops at three angles, its tip in another
    place at each; `or_at:` reads the other places."""
    print("-- a flap that stops at more than one angle")
    shut = np.full((200, 300, 3), 60, dtype=np.uint8)
    first, second, beside = shut.copy(), shut.copy(), shut.copy()
    first[50:60, 50:55] = 200
    second[80:90, 70:75] = 200
    beside[120:130, 200:205] = 200
    spot = {"led_roi": [66, 80, 80, 90], "led_std_threshold": 20.0,
            "measured": {"on_std": 67.0, "off_std": 1.0}}
    unit = {"label": "flap", "led_roi": [46, 50, 60, 60],
            "led_std_threshold": 20.0,
            "measured": {"on_std": 67.0, "off_std": 1.0}, "or_at": [spot]}

    def read(frame, **other):
        return ac_detect.read_units(frame, "R", {"R": {
            "frame_size": [300, 200], "units": [dict(unit, **other)]}})

    ok("its tip at the first place: on", read(first)[0] == "on")
    ok("its tip at the second: on, one unit",
       read(second)[0] == "on" and read(second)[2] == 1)
    ok("(with one place only that read off)",
       read(second, or_at=None)[0] == "off")
    ok("a unit read by its darkness has its other places too",
       read(second, dark_max=0.5)[0] == "on"
       and read(shut, dark_max=0.5)[0] == "off")
    ok("at neither: off", read(shut)[0] == "off")
    ok("something bright elsewhere: off", read(beside)[0] == "off")
    ok("a place outside the frame is refused",
       read(shut, or_at=[dict(spot, led_roi=[290, 80, 310, 90])])[0] is None)


def check_trust(ok):
    """17 Dec: the nightly AC cameras' check (ac_trust.scan) reads the kept
    frames through the loop's own reading: office hours only, a picture of
    another size refused with why, a dark (infrared) one apart."""
    print("-- ac_trust: is every AC camera still reading?")
    import shutil
    import tempfile
    import ac_trust
    box = [100, 100, 112, 115]
    units = {"Cafe": {"recorder": "r", "channel": 1, "expect": "colour",
                      "frame_size": [300, 300],
                      "units": [{"label": "u", "led_roi": box,
                                 "led_std_threshold": 20.0}]}}
    keep = tempfile.mkdtemp()
    colour = np.zeros((300, 300, 3), np.uint8)
    colour[:, :, 2] = 200                      # plainly colour, not infrared
    small = np.zeros((200, 200, 3), np.uint8)
    small[:, :, 2] = 200
    grey = np.full((300, 300, 3), 90, np.uint8)  # one shade: infrared
    for hhmm, img in (("0800", small), ("1000", colour), ("1100", small),
                      ("1110", small), ("1200", grey)):
        d = os.path.join(keep, "2026-12-03", hhmm)
        os.makedirs(d)
        cv2.imwrite(os.path.join(d, "Cafe__r_ch01.jpg"), img)
    try:
        got = ac_trust.scan("2026-12-03", keep=keep, units=units)
    finally:
        shutil.rmtree(keep, ignore_errors=True)
    b = got[0] if got else {}
    ok("office hours only: 4 pictures, 1 read, 2 refused, 1 dark (%s)" % b,
       (b.get("office"), b.get("read"), b.get("refused"), b.get("dark"))
       == (4, 1, 2, 1))
    ok("  refused because the picture changed size, from 11:00",
       (b.get("why") or "").startswith("frame is 200x200")
       and b.get("first") == "1100")
    ok("  too few pictures to say anything (12 needed)",
       ac_trust.problems(got) == [])
    ok("  with enough of them, it is a problem",
       len(ac_trust.problems(got, least=2)) == 1)

    class Fake:
        """_read_block's answer, fixed: (lit, astray, each)."""
        def __init__(self, lit, astray, each):
            self.got = (lit, astray, each)

        def _read_block(self, frame, block, each=None):
            lit, astray, rows = self.got
            if each is not None:
                each.extend(rows)
            return lit, astray, None
    u = {}
    ok("22 Dec: one unit's view matches, unread; the other astray: unread",
       ac_trust.read_frame(None, {}, Fake([None], [0.3], [
           (0, "lit", None, u), (1, "astray", 0.3, u)])) == "unread")
    ok("  every unit astray: the camera has moved",
       ac_trust.read_frame(None, {}, Fake([], [0.3, 0.2], [
           (0, "astray", 0.3, u), (1, "astray", 0.2, u)]))
       == "the camera has moved")
    ok("  a unit read: read",
       ac_trust.read_frame(None, {}, Fake([True], [0.3], [
           (0, "lit", True, u), (1, "astray", 0.3, u)])) == "read")


def check_night_picture(ok):
    """17 Dec: the night mail's picture -- the newest kept frame of the
    room's AC camera, the running unit boxed, the words under it; none from
    a frame too old; the blur applied before it is sent."""
    print("-- night_mail: the picture")
    import shutil
    import tempfile
    from datetime import datetime, timedelta, timezone
    from types import SimpleNamespace
    import night_mail
    pkt = timezone(timedelta(hours=5))
    now = datetime(2026, 12, 17, 21, 30, tzinfo=pkt)
    box = [100, 100, 112, 115]
    units = {"Room 9": {"recorder": "r", "channel": 3,
                        "frame_size": [300, 300],
                        "units": [{"label": "u", "led_roi": box,
                                   "led_std_threshold": 20.0}]}}
    lit = np.zeros((300, 300, 3), np.uint8)
    lit[:, :, 2] = 150
    lit[100:115:2, 100:112] = 255                  # a lit display
    keep = tempfile.mkdtemp()
    for hhmm in ("2105", "2125"):
        d = os.path.join(keep, "2026-12-17", hhmm)
        os.makedirs(d)
        cv2.imwrite(os.path.join(d, "Room_9__r_ch03.jpg"), lit)
    room = SimpleNamespace(name="Room 9", recorder="r", ac_state="on",
                           ac_units_on=1, empty_since=now - timedelta(
                               minutes=40),
                           empty_minutes=lambda t: 40.0)
    setup = {"assumptions": {"tariff_rs_per_kwh": 67, "peak_rs_per_kwh": 81,
                             "ac_duty": 0.5, "unit_kw": 1.2},
             "rooms": {"Room 9": {"ac_count": 1, "_where": "140-H"}}}
    blurred = []
    try:
        path, key = night_mail.latest_frame("Room 9", [("r", 3)], now, keep)
        ok("the newest kept frame within 20 min (21:25)",
           path is not None and "2125" in path and key == ("r", 3))
        ok("  none when the newest is older than that",
           night_mail.latest_frame("Room 9", [("r", 3)],
                                   now + timedelta(minutes=40), keep)[0]
           is None)
        ok("  the running unit is boxed",
           night_mail.running_boxes(lit, units["Room 9"]) == [box])
        subject, body, pics = night_mail.compose(
            [room], now, units, setup, folder=keep,
            blur=lambda f, keep=(): blurred.append(keep) or f)
        ok("one picture, JPEG, blurred first; the subject names the room "
           "and its cost an hour (%s)" % subject,
           len(pics) == 1 and pics[0][1][:2] == b"\xff\xd8" and blurred
           and subject.startswith("[night] AC on in Room 9 (140-H) - about Rs")
           and "Rs 0 " not in subject and pics[0][0].startswith("Room 9 - 140-H"))
        ok("  the body says the saving by 10:00 and names the picture",
           "saves about Rs" in body and "picture attached" in body)
        subject, body, pics = night_mail.compose(
            [room], now, units, setup, folder=keep,
            blur=lambda f, keep=(): 1 / 0)
        ok("  a blur that fails sends no picture, never an unblurred one",
           pics == [] and "no picture" in body)
        # 20 Dec (Shamroze: "masjid ka AC off hota, but flap khule reh
        # jaye"): a unit read by its flap is boxed "FLAP OPEN" and said so
        ok("  read_by: a flap / louvre / slot is a flap, a display a display",
           [night_mail.ad.read_by(u) if hasattr(night_mail, "ad") else
            __import__("ac_detect").read_by(u) for u in (
                {"label": "Split, the tip of its flap"},
                {"label": "Tower, its louvre"},
                {"label": "Kenwood, its display"}, {"label": "u"},
                {"label": "its display", "reads": "flap"})]
           == ["flap", "flap", "display", "display", "flap"])
        flap_units = {"Room 9": dict(units["Room 9"], units=[dict(
            units["Room 9"]["units"][0], label="the split's flap")])}
        ok("  a flap's mark says so",
           night_mail.running_marks(lit, flap_units["Room 9"])
           == [(box, "flap")])
        subject, body, pics = night_mail.compose(
            [room], now, flap_units, setup, folder=keep,
            blur=lambda f, keep=(): f)
        ok("  the mail says an open flap can be an AC off at the breaker",
           len(pics) == 1 and "switched off at the breaker" in body)
        ir = np.zeros((300, 300, 3), np.uint8)
        ir[:] = 90
        ir[100:115:2, 100:112] = 255
        night = {"recorder": "r", "channel": 3, "frame_size": [300, 300],
                 "expect": "colour", "units": [{"label": "u",
                                                "led_roi": [0, 0, 5, 5],
                                                "led_std_threshold": 20.0}],
                 "infrared": {"units": [{"label": "its slot",
                                         "led_roi": box,
                                         "led_std_threshold": 20.0}]}}
        ok("  an infrared frame is boxed by the night's own block",
           night_mail.running_marks(ir, night) == [(box, "flap")])
        check_ac_view(ok, room, units, setup, keep, now, lit)
    finally:
        shutil.rmtree(keep, ignore_errors=True)


def night_mail_boxes(frame, block):
    import night_mail
    return night_mail.running_boxes(frame, block)


def check_ac_view(ok, room, units, setup, keep, now, lit):
    """21 Dec (Shamroze: "view ... to verify", "phone par bhi (blur)"): the
    act-now room's blurred picture for the Today tab -- only blurred, only
    a frame that shows the unit running, never an old one."""
    print("-- ac_view: the Today tab's picture")
    import base64
    import json
    import tempfile
    from datetime import timedelta
    from types import SimpleNamespace
    import ac_view
    import today_view
    blurred = []
    room.status = "empty"
    busy = SimpleNamespace(name="Room 8", status="occupied", ac_state="on")
    ok("due: empty with a unit seen running, nothing else",
       [r.name for r in ac_view.due([room, busy, SimpleNamespace(
           name="Off", status="empty", ac_state="off")])] == ["Room 9"])
    data = ac_view.build([room], now, units, setup,
                         lambda f, keep=(): blurred.append(keep) or f,
                         folder=keep)
    pic = data["rooms"].get("Room 9") or {}
    ok("one picture, blurred first, JPEG, the frame's own time (21:25)",
       blurred and base64.b64decode(pic.get("jpg", ""))[:2] == b"\xff\xd8"
       and pic.get("at", "").startswith("2026-12-17T21:25"))
    ok("  the blur is told that picture's own running unit, no other spot",
       blurred == [night_mail_boxes(lit, units["Room 9"])])
    ok("  a blur that fails keeps no picture, never an unblurred one",
       ac_view.build([room], now, units, setup, lambda f, keep=(): 1 / 0,
                     folder=keep)["rooms"] == {})
    shut = np.zeros((300, 300, 3), np.uint8)
    shut[:, :, 2] = 150
    off_units = {"Room 9": dict(units["Room 9"], units=[dict(
        units["Room 9"]["units"][0], led_roi=[10, 10, 22, 25])])}
    ok("  a frame that does not show the unit running is not shown",
       ac_view.build([room], now, off_units, setup, lambda f, keep=(): f,
                     folder=keep)["rooms"] == {})
    ok("  the words: no 'saved by 10:00' by day, the rupees an estimate",
       ac_view.words(night_mail_facts(room, now, setup), now)[-1]
       .endswith("an hour (an estimate)"))
    t = now.timestamp()
    ok("fresh: within 30 min shown with its time, older not",
       (list(ac_view.fresh(data, t)), ac_view.fresh(data, t)["Room 9"][1],
        ac_view.fresh(data, t + 3600)) == (["Room 9"], "21:25", {}))
    path = os.path.join(tempfile.mkdtemp(), "ac_view.json")
    step = ac_view.Step()
    calls = []
    first = step([room], now, units, setup, lambda f, keep=(): f, folder=keep,
                 path=path, connect=lambda: calls.append(1) or 1 / 0)
    ok("step: written on a change; a failed send is tried again next pass",
       first and json.load(open(path))["rooms"].keys() == {"Room 9"}
       and step.last is None)
    step([room], now, units, setup, lambda f, keep=(): f, folder=keep, path=path)
    ok("  and not rewritten when nothing changed",
       step([room], now, units, setup, lambda f, keep=(): f, folder=keep,
            path=path) is False)
    s = today_view.summary([{"room": "Room 9", "level": "Red",
                             "has_unit": True, "ac_state": "on",
                             "status": "empty"}], 67)
    views = ac_view.fresh(data, t)
    html_ = today_view.page("light", s, "141-C/D", "now", views=views)
    ok("Today: the act-now room opens its picture; none without one",
       "View camera (blurred) &middot; 21:25" in html_
       and "data:image/jpeg;base64," in html_
       and "View camera" not in today_view.page("light", s, "141-C/D",
                                                 "now"))
    src = open("room_loop.py", encoding="utf-8").read()
    ok("the loop blurs with its own model, guarded",
       "anonymize(f, model, keep=keep)" in src and "ac_view_step(" in src
       and ">> AC view pictures:" in src)


def night_mail_facts(room, now, setup):
    import night_mail
    return night_mail.facts(room, now, {"ac_count": 1}, setup["assumptions"])


def main():
    # The checks below measure the flap itself (open / shut, angles,
    # darkness) as before 21 Dec; check_light_and_flap checks the rule that
    # an open flap alone is never running.
    ac_detect.FLAP_ALONE_RUNS = True
    check_light_and_flap(ok)
    check_night_picture(ok)
    check_trust(ok)
    check_louvre_darkness(ok)
    check_head_and_shadow(ok)
    check_lamps_off(ok)
    check_flap_angles(ok)
    room = "Admin Room"
    cfg = UNITS[room]
    box = cfg["units"][0]["led_roi"]
    threshold = cfg["units"][0]["led_std_threshold"]

    print("-- the calibrated numbers still separate the two states")
    lit, dark = with_lit_display(room), grey(*cfg["frame_size"])
    ok("a lit display reads on", ac_detect.read_room(lit, room, UNITS)[0] == "on")
    ok("a blank display reads off",
       ac_detect.read_room(dark, room, UNITS)[0] == "off")
    ok("the measured on figure is above the threshold",
       cfg["units"][0]["measured"]["on_std"] > threshold)
    ok("the measured off figure is below it",
       cfg["units"][0]["measured"]["off_std"] < threshold)
    gap = (cfg["units"][0]["measured"]["on_std"]
           - cfg["units"][0]["measured"]["off_std"])
    ok("and the two are far apart, not a coin toss (%.1f)" % gap, gap > 10)

    print("-- a room nobody has measured says so")
    state, why = ac_detect.read_room(lit, "Some Room Never Calibrated", UNITS)
    ok("state is unknown", state is None)
    ok("and the reason names it", "not calibrated" in why)

    print("-- a frame of the wrong size is refused, not measured")
    small = grey(960, 540)
    state, why = ac_detect.read_room(small, room, UNITS)
    ok("state is unknown", state is None)
    ok("and the reason gives both sizes", "960x540" in why and "1920x1080" in why)

    print("-- the wrong lighting is refused")
    colour = with_lit_display(room)
    colour[:, :, 0] = 20          # push blue away from green and red
    colour[:, :, 2] = 160
    ir_only = {room: {k: v for k, v in cfg.items() if k != "colour"}}
    state, why = ac_detect.read_room(colour, room, ir_only)
    ok("a colour frame does not answer an infrared calibration", state is None)
    ok("and the reason says why", "colour" in why)
    if cfg.get("colour"):
        print("-- unless the room carries a colour calibration of its own")
        ok("a colour frame with the display lit reads on",
           ac_detect.read_room(colour, room, UNITS)[0] == "on")
        blank = colour.copy()
        x1, y1, x2, y2 = cfg["colour"]["units"][0]["led_roi"]
        blank[y1:y2, x1:x2] = colour[0, 0]
        ok("and with it blank reads off",
           ac_detect.read_room(blank, room, UNITS)[0] == "off")

    print("-- a box that falls outside the picture is refused")
    moved = {room: dict(cfg, units=[dict(cfg["units"][0],
                                         led_roi=[1900, 34, 2200, 67])])}
    state, why = ac_detect.read_room(grey(*cfg["frame_size"]), room, moved)
    ok("state is unknown", state is None)
    ok("and the reason says outside", "outside" in why)

    print("-- two units: one running means the room is being cooled")
    pair = {room: dict(cfg, units=[cfg["units"][0],
                                   dict(cfg["units"][0],
                                        label="second unit",
                                        led_roi=[800, 34, 831, 67])])}
    one_on = grey(*cfg["frame_size"])
    x1, y1, x2, y2 = box
    one_on[y1:y2, x1:x2:2] = 235          # only the first unit lit
    ok("reads on", ac_detect.read_room(one_on, room, pair)[0] == "on")
    ok("both dark reads off",
       ac_detect.read_room(grey(*cfg["frame_size"]), room, pair)[0] == "off")

    print("-- every calibrated room carries what it needs to be read")
    for name, entry in sorted(UNITS.items()):
        units = entry.get("units") or []
        ok("%s: has a channel" % name, entry.get("channel") is not None)
        ok("%s: has a frame size" % name, len(entry.get("frame_size", [])) == 2)
        ok("%s: has at least one unit" % name, bool(units))
        dark = [dict(u["lamps_off"], label="%s, lamps off" % u.get("label"))
                for u in units if u.get("lamps_off")]
        ok("%s: every lamps-off reading has its own view check" % name,
           all(u.get("anchor") and u.get("anchor_roi") for u in dark))
        spots = [dict(spot, label="%s, place %d" % (u.get("label"), n))
                 for u in units for n, spot in enumerate(u.get("or_at") or [], 2)]
        for unit in units + dark + spots:
            where = "%s / %s" % (name, unit.get("label", "unnamed"))
            ok("%s: box is four numbers" % where, len(unit.get("led_roi", [])) == 4)
            ok("%s: threshold is set" % where,
               isinstance(unit.get("led_std_threshold"), (int, float)))
            measured = unit.get("measured") or {}
            ok("%s: the measurement behind the threshold is recorded" % where,
               "on_std" in measured and "off_std" in measured
               and "taken" in measured)
            if "on_std" in measured and "off_std" in measured:
                ok("%s: threshold sits between the two readings" % where,
                   measured["off_std"] < unit["led_std_threshold"]
                   < measured["on_std"])

    print("-- the calibration tool finds the box and writes a readable file")
    # The whole round trip in one go: two frames in, a box found, a threshold
    # written, and that written file used to read the same two frames back.
    # Every piece of this works on its own; what this checks is that they
    # still agree with each other.
    import tempfile

    import calibrate_room

    noise = np.random.RandomState(0).randint(0, 4, (1080, 1920, 3))
    dark = (grey() + noise).astype(np.uint8)
    bright = dark.copy()
    bright[36:66, 354:381:2] = 238          # digits: strokes, with gaps
    bright[36:66, 355:382:3] = 210

    boxes = calibrate_room.candidates(bright, dark)
    ok("one box, not one per stroke of the digits", len(boxes) == 1)
    if boxes:
        x1, y1, x2, y2 = boxes[0]["box"]
        ok("and it sits over the display", x1 <= 354 and x2 >= 381
           and y1 <= 36 and y2 >= 66)
        ok("and it is not most of the frame", (x2 - x1) * (y2 - y1) < 20000)

        path = os.path.join(tempfile.mkdtemp(), "written.yaml")
        on_std = ac_detect.contrast(bright, boxes[0]["box"])
        off_std = ac_detect.contrast(dark, boxes[0]["box"])
        calibrate_room.write_config(
            path, "Test Room", "dvr2", 9, (1920, 1080), True, "unit",
            boxes[0]["box"], (on_std + off_std) / 2, on_std, off_std,
            238, 61, "2026-11-07T12:00+0500")
        written = ac_detect.load_units(path)
        ok("the written file loads", "Test Room" in written)
        ok("the lit frame reads on through it",
           ac_detect.read_room(bright, "Test Room", written)[0] == "on")
        ok("the dark frame reads off through it",
           ac_detect.read_room(dark, "Test Room", written)[0] == "off")

        # Writing a second room must not take the first one out.
        calibrate_room.write_config(
            path, "Another Room", "nvr1", 4, (1920, 1080), True, "unit",
            boxes[0]["box"], (on_std + off_std) / 2, on_std, off_std,
            238, 61, "2026-11-07T12:00+0500")
        both = ac_detect.load_units(path)
        ok("writing a second room keeps the first",
           "Test Room" in both and "Another Room" in both)

    print("-- two frames of the same state produce nothing to write")
    ok("no boxes", calibrate_room.candidates(dark, dark) == [])

    print("-- a camera that has been nudged is refused, not read")
    # The failure this guards against is the quiet one. A bumped camera puts
    # the box on blank wall, where it reads low contrast for ever and calls a
    # running unit off -- and a unit never reported as on sends nobody
    # anywhere, so nobody finds out.
    import cv2 as _cv2

    import calibrate_room

    rs = np.random.RandomState(7)
    wall = np.full((1080, 1920, 3), 58, dtype=np.uint8)
    wall += rs.randint(0, 4, (1080, 1920, 3)).astype(np.uint8)
    _cv2.rectangle(wall, (150, 10), (520, 95), (96, 96, 96), -1)
    _cv2.rectangle(wall, (150, 10), (520, 95), (140, 140, 140), 2)
    for x in range(160, 515, 9):
        _cv2.line(wall, (x, 70), (x, 90), (72, 72, 72), 1)
    _cv2.rectangle(wall, (345, 28), (390, 72), (34, 34, 34), -1)
    off_frame = wall.copy()
    on_frame = wall.copy()
    on_frame[36:66, 354:381:2] = 238
    on_frame[36:66, 355:382:3] = 210

    found = calibrate_room.candidates(on_frame, off_frame)
    ok("the display is found on a textured frame", len(found) == 1)
    if found:
        the_box = found[0]["box"]
        on_std = ac_detect.contrast(on_frame, the_box)
        off_std = ac_detect.contrast(off_frame, the_box)
        anchored = os.path.join(tempfile.mkdtemp(), "anchored.yaml")
        calibrate_room.write_config(
            anchored, "Nudge Room", "dvr2", 9, (1920, 1080), True, "unit",
            the_box, (on_std + off_std) / 2, on_std, off_std, 238, 58,
            "2026-11-07T12:00+0500",
            anchor=ac_detect.pack(ac_detect.fingerprint(
                off_frame, ac_detect.anchor_box(the_box, (1920, 1080)),
                hide=the_box)))
        kept = ac_detect.load_units(anchored)
        ok("an anchor was written",
           bool(kept["Nudge Room"]["units"][0].get("anchor")))

        ok("the lit frame still reads on",
           ac_detect.read_room(on_frame, "Nudge Room", kept)[0] == "on")
        ok("the dark frame still reads off",
           ac_detect.read_room(off_frame, "Nudge Room", kept)[0] == "off")

        # Brightness must not be mistaken for movement: a camera that gains
        # down at dusk is the same camera.
        dim = (on_frame.astype(np.int16) * 0.55 + 20).clip(0, 255)
        ok("a much dimmer picture of the same view still reads on",
           ac_detect.read_room(dim.astype(np.uint8), "Nudge Room",
                               kept)[0] == "on")

        for dx, dy in ((30, 0), (0, 25), (60, 40)):
            shifted = _cv2.warpAffine(
                on_frame, np.float32([[1, 0, dx], [0, 1, dy]]), (1920, 1080))
            state, why = ac_detect.read_room(shifted, "Nudge Room", kept)
            ok("shifted %dpx,%dpx is refused" % (dx, dy), state is None)
            ok("  and the reason says the camera moved", "moved" in why)

    print("-- a calibration with no anchor still works")
    # Admin Room was measured before anchors existed. It must go on being
    # read rather than refused, or adding a safeguard would have broken the
    # one room the system can actually see.
    plain = {"Old Room": dict(UNITS["Admin Room"])}
    plain["Old Room"]["units"] = [{k: v for k, v in
                                   UNITS["Admin Room"]["units"][0].items()
                                   if k != "anchor"}]
    ok("it reads", ac_detect.read_room(with_lit_display("Admin Room"),
                                       "Old Room", plain)[0] == "on")

    # The one calibration in use carries its anchor, so a nudged camera
    # refuses itself instead of reading a running unit as off for ever.
    ok("Admin Room's calibration on disk carries an anchor",
       bool(ON_DISK["Admin Room"]["units"][0].get("anchor")))
    check_inverted(ok)
    check_washed_out(ok)
    check_colour_in_box(ok)
    check_people_masked(ok)
    check_several_units(ok)

    print("-- a room with units the camera cannot see")
    # 141 Learning Center: three units, one readable. That one off is not
    # the room off; that one on is the room cooled.
    partial = {"Three Units": dict(plain["Old Room"], unseen_units=2)}
    dark = grey(*plain["Old Room"]["frame_size"])
    ok("the one seen unit off leaves the room unknown, not off",
       ac_detect.read_room(dark, "Three Units", partial)[0] is None)
    ok("and says why", "cannot be seen" in
       ac_detect.read_room(dark, "Three Units", partial)[1])
    ok("the one seen unit on is still the room cooled",
       ac_detect.read_room(with_lit_display("Admin Room"), "Three Units",
                           partial)[0] == "on")
    ok("141 Learning Center says how many units it cannot see",
       ON_DISK.get("141 Learning Center", {}).get("unseen_units") == 2)

    print("-- an anchor can name its own region")
    # 141 Finance Room: sun through the window under the unit read as a moved
    # camera, because the default region took in the window.
    scene = np.zeros((300, 400, 3), dtype=np.uint8)
    for x in range(0, 400, 16):
        scene[:, x:x + 8] = 90 + (x % 48)          # wall and unit, textured
    box = (190, 90, 210, 110)
    window = (100, 40, 300, 118)                  # the unit and above it
    sunlit = scene.copy()
    sunlit[122:142, :] = 250                      # the window below, in sun
    for name, region in (("named", window), ("default", None)):
        anchor_from = region or ac_detect.anchor_box(box, (400, 300))
        unit = {"led_roi": list(box), "led_std_threshold": 10.0,
                "measured": {"on_std": 30.0, "off_std": 1.0},
                "anchor": ac_detect.pack(ac_detect.fingerprint(
                    scene, anchor_from, box))}
        if region:
            unit["anchor_roi"] = list(region)
        cfg = {"R": {"frame_size": [400, 300], "units": [unit]}}
        why = ac_detect.read_units(sunlit, "R", cfg)[1]
        if name == "named":
            ok("a named region ignores the sun in the window below it",
               "moved" not in why)
        else:
            ok("where the default region takes the window in, it refuses",
               "moved" in why)
    print("-- a second view check for the same view in another light")
    # AutoOS, 11 Dec: its evening lights read as a moved camera.
    evening = scene.copy()
    evening[40:118, 100:300] = 255 - evening[40:118, 100:300]
    unit = {"led_roi": list(box), "led_std_threshold": 10.0,
            "measured": {"on_std": 30.0, "off_std": 1.0},
            "anchor_roi": list(window),
            "anchor": ac_detect.pack(ac_detect.fingerprint(scene, window,
                                                           box))}
    cfg = {"R": {"frame_size": [400, 300], "units": [unit]}}
    ok("without it, the other light reads as a moved camera",
       "moved" in ac_detect.read_units(evening, "R", cfg)[1])
    unit["anchor_also"] = [ac_detect.pack(ac_detect.fingerprint(
        evening, window, box))]
    ok("with it, the other light is read",
       "moved" not in ac_detect.read_units(evening, "R", cfg)[1])
    ok("  and the first light still is",
       "moved" not in ac_detect.read_units(scene, "R", cfg)[1])
    elsewhere = np.random.default_rng(1).integers(
        0, 255, scene.shape).astype(np.uint8)  # the camera turned away
    ok("  a camera really moved is still refused",
       "moved" in ac_detect.read_units(elsewhere, "R", cfg)[1])
    print("-- one unit's surroundings changed, the others still read")
    # The cafe, 12 Nov 20:45: the lights changed round towers 2 and 3 and
    # the whole room went unread all night, though 1, 4 and 5 still matched.
    pair = []
    for b in ((50, 90, 70, 110), (290, 90, 310, 110)):
        pair.append({"led_roi": list(b), "led_std_threshold": 200.0,
                     "measured": {"on_std": 300.0, "off_std": 1.0},
                     "anchor": ac_detect.pack(ac_detect.fingerprint(
                         scene, ac_detect.anchor_box(b, (400, 300)), b))})
    two = {"R2": {"frame_size": [400, 300], "units": pair}}
    relit = scene.copy()
    relit[40:160, 0:120] = 255 - relit[40:160, 0:120]
    state, why, n = ac_detect.read_units(relit, "R2", two)
    ok("the unit still in place is read: nothing running", n == 0)
    ok("  the room unknown, not off, with one unread", state is None)
    ok("  and it says one was left unread", "left unread" in why)
    ok("both in place: the room off",
       ac_detect.read_units(scene, "R2", two)[0] == "off")
    shifted = np.roll(scene, 8, axis=1)
    ok("every unit astray is a moved camera, still refused",
       ac_detect.read_units(shifted, "R2", two)[2] is None
       and "moved" in ac_detect.read_units(shifted, "R2", two)[1])

    print("-- a room read on two cameras")
    # 141-C Cafe (Shamroze, 13 Nov): towers 1-5 on ch 14, tower 6 on ch 2,
    # which faces it where ch 14 sees only its side.
    dark_unit = {"led_roi": [50, 90, 70, 110], "led_std_threshold": 200.0,
                 "measured": {"on_std": 300.0, "off_std": 1.0}}
    lit_unit = dict(dark_unit, led_std_threshold=10.0,
                    measured={"on_std": 30.0, "off_std": 1.0})
    main_block = {"recorder": "r", "channel": 14, "frame_size": [400, 300],
                  "units": [dark_unit]}
    on2 = {"C": dict(main_block, also=[{"channel": 2, "frame_size": [400, 300],
                                        "units": [lit_unit]}])}
    off2 = {"C": dict(main_block, also=[{"channel": 2,
                                         "frame_size": [400, 300],
                                         "units": [dark_unit]}])}
    both = {("r", 14): scene, ("r", 2): scene}
    state, why, n = ac_detect.read_cameras(both, "C", on2)
    ok("a unit running on the second camera is the room on",
       state == "on" and n == 1)
    ok("every unit read off on both cameras: the room off",
       ac_detect.read_cameras(both, "C", off2)[0] == "off")
    state, why, n = ac_detect.read_cameras({("r", 14): scene, ("r", 2): None},
                                           "C", off2)
    ok("the second camera silent: its unit unread, the room unknown",
       (state, n) == (None, 0) and "ch 2 sent nothing" in why)
    ok("both silent: nothing known at all",
       ac_detect.read_cameras({}, "C", off2)[2] is None)
    ok("every unit, on whichever camera", len(ac_detect.all_units(
        on2["C"])) == 2)
    ok("the cameras named, the room's recorder where none is given",
       [k for k, _ in ac_detect.blocks(on2["C"])] == [("r", 14), ("r", 2)])

    print("-- a calibration for each light")
    # 13 Nov: cameras go infrared when the lights go off; a block measured
    # in colour can carry its night in `infrared:`, and the other way round.
    colour_scene = scene.copy()
    colour_scene[:, :, 2] = np.clip(colour_scene[:, :, 2].astype(int) + 40,
                                    0, 255).astype(np.uint8)
    grey_scene = scene.copy()
    grey_scene[:, :, :] = scene[:, :, :1]
    lit_at_night = dict(dark_unit, led_std_threshold=10.0,
                        measured={"on_std": 30.0, "off_std": 1.0})
    day_and_night = {"R3": {"frame_size": [400, 300], "expect": "colour",
                            "units": [dark_unit],
                            "infrared": {"units": [lit_at_night]}}}
    ok("in colour the day's calibration reads: off",
       ac_detect.read_units(colour_scene, "R3", day_and_night)[0] == "off")
    ok("in infrared the night's: on",
       ac_detect.read_units(grey_scene, "R3", day_and_night)[0] == "on")
    # A unit never seen running in that light is `unread` there (17 Dec: the
    # Mosque's second split): it keeps a night "off" unknown, and the other
    # one running is still "on".
    half_night = {"R3": dict(day_and_night["R3"], units=[dark_unit] * 2)}
    half_night["R3"]["infrared"] = {
        "units": [lit_at_night, dict(lit_at_night, unread=True)]}
    ok("one unread at night, the other running: on",
       ac_detect.read_units(grey_scene, "R3", half_night)[0] == "on")
    half_night["R3"]["infrared"] = {
        "units": [dark_unit, dict(lit_at_night, unread=True)]}
    ok("one unread at night, the other off: unknown, never off",
       ac_detect.read_units(grey_scene, "R3", half_night)[0] is None)
    day_only = {"R3": dict(day_and_night["R3"], infrared=None)}
    ok("with no night calibration infrared is still refused",
       "infrared" in ac_detect.read_units(grey_scene, "R3", day_only)[1])
    ok("and the night's units are not counted twice",
       len(ac_detect.all_units(day_and_night["R3"])) == 1)

    finance = ON_DISK.get("141 Finance Room", {}).get("units", [{}])[0]
    ok("141 Finance Room's unit names its anchor region",
       len(finance.get("anchor_roi") or []) == 4)

    print("-- how many units are running")
    ok("one seen unit lit counts one",
       ac_detect.read_units(with_lit_display("Admin Room"), "Three Units",
                            partial)[2] == 1)
    ok("the seen unit dark counts none, though the room is unknown",
       ac_detect.read_units(dark, "Three Units", partial)[2] == 0)
    ok("a refused reading counts nothing at all",
       ac_detect.read_units(dark, "Never Calibrated", partial)[2] is None)
    cafe = ON_DISK.get("141-C Cafe", {})
    ok("141-C Cafe reads all six towers: five on ch 14, the sixth on ch 2",
       len(cafe.get("units", [])) == 5
       and len(ac_detect.all_units(cafe)) == 6
       and [k[1] for k, _ in ac_detect.blocks(cafe)] == [14, 2]
       and not cafe.get("unseen_units"))
    ok("  each running only with its display lit too, on the full-size picture",
       all((u.get("light") or {}).get("led_roi")
           for _, b in ac_detect.blocks(cafe) for u in b["units"])
       and all(b["frame_size"] == [1920, 1080]
               for _, b in ac_detect.blocks(cafe)))

    print("-- a small display that glows on its unit's face (glow_min)")
    face = np.full((60, 60, 3), 150, np.uint8)
    glows = {"label": "tower, its louvre", "led_roi": [10, 10, 30, 20],
             "led_std_threshold": 20.0,
             "light": {"led_roi": [40, 40, 43, 45], "glow_min": 1.1,
                       "dark_ref": [30, 40, 37, 50]}}
    louvre = face.copy()
    louvre[10:20:4, 10:30] = 10             # its slats show dark: open
    lit = louvre.copy()
    lit[40:45, 40:43] = 190                 # and the display is lit
    window = louvre.copy()
    window[40:45, 40:43] = 110              # the display's own dark window
    head = lit.copy()
    head[36:56, 26:39] = 20                 # a head over the face beside it
    shut = face.copy()
    shut[40:45, 40:43] = 190
    says = lambda f: ac_detect._read_unit(f, glows, 60, 60)
    ok("louvre open, display lit: running", says(lit) == ("lit", True))
    ok("louvre open, display dark (contrasty all the same): unread",
       says(window) == ("lit", None))
    ok("the face it is measured against covered: unread",
       says(head) == ("lit", None))
    ok("louvre shut: off, whatever the display's box shows",
       says(shut) == ("lit", False))

    print()
    if FAILED:
        print("%d check(s) failed:" % len(FAILED))
        for label in FAILED:
            print("   - %s" % label)
        sys.exit(1)

    print("all checks passed")


if __name__ == "__main__":
    main()
