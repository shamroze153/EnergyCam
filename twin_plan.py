"""140-H as a plan: every room a rectangle in metres on its floor, with an
ID that never changes (twin_plan.yaml), for the "3D" tab (twin_plan_view).

Shamroze, 30 Nov 2026: "140-H ka pora naksha bnado shru se end tk --
basement, ground floor ke sb rooms, 1st floor, cafe, mosque ... tmare pas
camera h tm khud bnaskte ho ... phr me videos bnadunga real to tm uske
reference se compile krdena."

So the first plan is drawn from the cameras, not measured:

  * where each room is: building.yaml's sketch (made from the cameras'
    names, floors and pictures), stretched over the building's outline;
  * how big it is: its desks (the most of HR's seating sheet and the desks
    the cameras find, progress/desks.csv), else what kind of room it is;
  * then the rooms are pushed apart until none overlaps (`draft`), and the
    result is written once to twin_plan.yaml and corrected there by hand.

A room's `id` (140H-GF-07) is given once and never reused or renumbered:
the live numbers, the clicks and, later, Shamroze's scans and the fire-exit
plans join a room by it. When a room is measured, only its `rect` changes,
and its `source` says how it was found (cameras / plan / tape / scan).

yaml only (the hosted dashboard reads it); no picture, no name of a person.
"""
import math
import os
import re
import sys
from datetime import timedelta, timezone

import yaml

PLAN = "twin_plan.yaml"
CODES = {"Basement": "B", "Ground floor": "GF", "First floor": "1F",
         "Cafe floor": "CF"}
ID_RE = re.compile(r"^140H-(B|GF|1F|CF)-\d{2}$")
SOURCES = ("cameras", "plan", "tape", "scan")
# Kinds a room is drawn as. "outside" and "terrace" have no walls.
KINDS = ("office", "meeting", "lobby", "entrance", "stairs", "server",
         "cafe", "prayer", "wash", "parking", "terrace", "plant", "outside")
OPEN = ("outside", "terrace", "parking", "plant")
PKT = timezone(timedelta(hours=5))
_cache = {"path": None, "mtime": None, "data": None}


# ------------------------------------------------------------------ reading
def load(path=None):
    """twin_plan.yaml, read again only when it changes; {} if missing."""
    path = path or PLAN
    try:
        m = os.path.getmtime(path)
    except OSError:
        return {}
    if _cache["path"] != path or _cache["mtime"] != m:
        with open(path, encoding="utf-8") as fh:
            data = yaml.safe_load(fh) or {}
        data.setdefault("floors", [])
        data.setdefault("rooms", [])
        _cache.update(path=path, mtime=m, data=data)
    return _cache["data"]


def floor_names(plan):
    """Floor names, bottom to top."""
    return [f.get("name") for f in plan.get("floors") or []]


def by_name(plan):
    return {r.get("name"): r for r in plan.get("rooms") or []}


def is_open(room):
    """Drawn as ground (no walls): outside, a terrace, parking, plant."""
    return (room or {}).get("kind") in OPEN


def _box(r):
    x, y, w, d = (float(v) for v in r["rect"])
    return x, y, x + w, y + d


def overlap(a, b):
    """The area two rects [x, y, w, d] share, in m^2."""
    ax0, ay0, ax1, ay1 = _box({"rect": a})
    bx0, by0, bx1, by1 = _box({"rect": b})
    return max(0.0, min(ax1, bx1) - max(ax0, bx0)) * \
        max(0.0, min(ay1, by1) - max(ay0, by0))


def problems(plan, rooms):
    """What is wrong with the plan against the campus's room names `rooms`
    (rooms.yaml): IDs missing, repeated or of the wrong floor; rooms that
    are not rooms, or are left off; rects that are not rects; an indoor
    room outside its floor's outline; two rooms on one floor overlapping."""
    out = []
    floors = {f.get("name"): f for f in plan.get("floors") or []}
    for name in floors:
        if name not in CODES:
            out.append("floor %r has no code" % name)
    ids, names = set(), set()
    for r in plan.get("rooms") or []:
        rid, name, fl = r.get("id"), r.get("name"), r.get("floor")
        if not ID_RE.match(str(rid or "")):
            out.append("room %r: id %r is not like 140H-GF-01" % (name, rid))
        elif CODES.get(fl) != str(rid).split("-")[1]:
            out.append("room %r: id %r is not of its floor %r" % (name, rid,
                                                                  fl))
        if rid in ids:
            out.append("id %r is used twice" % rid)
        ids.add(rid)
        if name in names:
            out.append("room %r is on the plan twice" % name)
        names.add(name)
        if name not in rooms and not r.get("nocam"):
            # nocam: a place drawn from the architect's plan that no camera
            # sees (17 Dec: 140-H's First Floor Corridor), so not in rooms.yaml
            out.append("room %r is not a room in rooms.yaml" % name)
        if fl not in floors:
            out.append("room %r is on an unknown floor %r" % (name, fl))
        if r.get("kind") not in KINDS:
            out.append("room %r: kind %r is unknown" % (name, r.get("kind")))
        if r.get("source", "cameras") not in SOURCES:
            out.append("room %r: source %r is unknown" % (name,
                                                         r.get("source")))
        rect = r.get("rect")
        try:
            ok = len(rect) == 4 and float(rect[2]) > 0 and float(rect[3]) > 0
        except (TypeError, ValueError):
            ok = False
        if not ok:
            out.append("room %r: rect %r is not [x, y, w, d]" % (name, rect))
            continue
        f = floors.get(fl) or {}
        if f.get("outline") and not is_open(r) and not r.get("out"):
            x0, y0, x1, y1 = _box(r)
            bx, by, bw, bd = (float(v) for v in f["outline"])
            if x0 < bx - 1e-6 or y0 < by - 1e-6 or x1 > bx + bw + 1e-6 or \
                    y1 > by + bd + 1e-6:
                out.append("room %r is outside its floor's outline" % name)
    for name in rooms:
        if name not in names:
            out.append("room %r is not on the plan" % name)
    # a place taken out of the 3D (removed: true) is not drawn: no overlap
    rs = [r for r in plan.get("rooms") or [] if _rect_ok(r) and not r.get("removed")]
    for i, a in enumerate(rs):
        for b in rs[i + 1:]:
            if a.get("floor") == b.get("floor") and \
                    overlap(a["rect"], b["rect"]) > 0.01:
                out.append("rooms %r and %r overlap" % (a.get("name"),
                                                        b.get("name")))
    return out


def _rect_ok(r):
    try:
        return len(r["rect"]) == 4 and float(r["rect"][2]) > 0 and \
            float(r["rect"][3]) > 0
    except (KeyError, TypeError, ValueError):
        return False


# --------------------------------------------------------------- live data
def _int(v):
    try:
        if v is None or v != v:
            return None
        return int(v)
    except (TypeError, ValueError):
        return None


def _hm(t):
    """A change's time as HH:MM in Karachi, or ""."""
    try:
        if t is None or t != t:
            return ""
        return t.astimezone(PKT).strftime("%H:%M")
    except (AttributeError, TypeError, ValueError):
        return ""


def scene(plan, latest=None, ac_of=None, desks=None):
    """Everything the viewer draws, as plain JSON-able numbers and names.

    latest: the dashboard's rows {room, status, people, ac_state,
    ac_units_on, timestamp} (the latest change of each room); ac_of:
    rooms.yaml's `ac:` per room (visible / hidden / none), so an AC no
    camera sees is "not seen", never "off"; desks: {room: desks} (counts,
    desk_counts) for the furniture drawn."""
    live = {r.get("room"): r for r in latest or []}
    ac_of = ac_of or {}
    desks = desks or {}
    all_rooms = [r for r in plan.get("rooms") or [] if _rect_ok(r)]
    floors = []
    for i, f in enumerate(plan.get("floors") or []):
        floors.append({"name": f.get("name"),
                       "code": CODES.get(f.get("name"), "?"), "level": i,
                       "outline": [float(v) for v in f.get("outline") or
                                   (0, 0, 0, 0)]})
    level = {f["name"]: f["level"] for f in floors}
    rooms = []
    for r in plan.get("rooms") or []:
        if not _rect_ok(r) or r.get("floor") not in level:
            continue
        row = live.get(r.get("name")) or {}
        status = row.get("status") if row.get("status") in (
            "occupied", "empty") else "unknown"
        ac = row.get("ac_state") if row.get("ac_state") in ("on", "off") \
            else None
        people = _int(row.get("people"))
        if status == "empty":
            people = 0
        x, y, w, d = (round(float(v), 2) for v in r["rect"])
        rooms.append({
            "id": r.get("id"), "n": r.get("name"), "f": level[r["floor"]],
            "k": r.get("kind"), "x": x, "y": y, "w": w, "d": d,
            "open": is_open(r), "out": bool(r.get("out")),
            "src": r.get("source", "cameras"),
            "st": status, "p": people if status == "occupied" else (
                0 if status == "empty" else None),
            "ac": ac, "u": _int(row.get("ac_units_on")),
            "seen": ac_of.get(r.get("name"), "none"),
            "waste": status == "empty" and ac == "on",
            "since": _hm(row.get("timestamp")),
            "desks": int(desks.get(r.get("name")) or 0),
            "door": "" if is_open(r) or r.get("kind") in WAYS
            else door_side(r, all_rooms)})
    return {"campus": plan.get("campus", "140-H"), "floors": floors,
            "rooms": rooms, "source": plan.get("source", "cameras")}


WAYS = ("lobby", "entrance", "stairs")


def door_side(room, rooms):
    """The wall a room's door is in -- "front" (its y), "back" (y + d),
    "left" (x) or "right" (x + w): the one whose middle is nearest a
    lobby, entrance or the stairs on its floor (the way in), else the
    floor's middle. A guess until the plans say; the drawing needs one."""
    x, y, w, d = (float(v) for v in room["rect"])
    sides = {"front": (x + w / 2, y), "back": (x + w / 2, y + d),
             "left": (x, y + d / 2), "right": (x + w, y + d / 2)}
    ways = [r for r in rooms if r is not room and r.get("kind") in WAYS
            and r.get("floor") == room.get("floor") and _rect_ok(r)
            and not r.get("out")]

    def gap(p, r):
        rx, ry, rw, rd = (float(v) for v in r["rect"])
        dx = max(rx - p[0], 0.0, p[0] - (rx + rw))
        dy = max(ry - p[1], 0.0, p[1] - (ry + rd))
        return math.hypot(dx, dy)
    if ways:
        def score(side):
            return min(gap(sides[side], r) for r in ways)
    else:
        inside = [r for r in rooms if r.get("floor") == room.get("floor")
                  and _rect_ok(r) and not r.get("out")]
        cx = sum(_box(r)[0] + _box(r)[2] for r in inside) / (2.0 * len(inside))
        cy = sum(_box(r)[1] + _box(r)[3] for r in inside) / (2.0 * len(inside))

        def score(side):
            return math.hypot(sides[side][0] - cx, sides[side][1] - cy)
    return min(("front", "back", "left", "right"),
               key=lambda s: (round(score(s), 3), s))


def ac_kinds(rooms_path="rooms.yaml"):
    """{room: rooms.yaml's `ac:`} -- visible / hidden / none."""
    try:
        with open(rooms_path, encoding="utf-8") as fh:
            cfg = yaml.safe_load(fh) or {}
    except OSError:
        return {}
    return {r.get("name"): str(r.get("ac") or "none")
            for r in cfg.get("rooms") or []}


def counts(data):
    """The floor's (or building's) totals for the heading."""
    rs = [r for r in data.get("rooms") or [] if not r["open"]]
    return {"rooms": len(rs),
            "occupied": sum(1 for r in rs if r["st"] == "occupied"),
            "people": sum(r["p"] or 0 for r in data.get("rooms") or []),
            "ac_on": sum(1 for r in rs if r["ac"] == "on"),
            "waste": sum(1 for r in rs if r["waste"])}


# --------------------------------------------------------------- the draft
# building.yaml's sketch: the building is (2.0, 1.6)-(10.2, 8.0) on every
# floor (building_view.INSIDE); it is stretched over OUTLINE metres.
SKETCH = (2.0, 1.6, 10.2, 8.0)
OUTLINE = (34.0, 26.0)
FILL = 0.62          # rooms' share of a floor at most; the rest is the ways


WORDS = ((("parking",), "parking"), (("mosque",), "prayer"),
         (("ablution", "hand washing", "shoe rack"), "wash"),
         (("board room", "meeting"), "meeting"),
         (("ups room", "data centre", "server", "inverter"), "server"),
         (("solar", "outdoor units", "genset", "ro plant"), "plant"),
         (("commons",), "terrace"),
         (("cafe", "pantry", "gaming"), "cafe"),
         (("reception", "lobby", "sitting area"), "lobby"),
         (("entry", "entrance", "attendance machine"), "entrance"))


def kind_of(name, zone="", place=None):
    """A room's kind from its name (else rooms.yaml's zone) and
    building.yaml's place (stairs, outside)."""
    place = place or {}
    if place.get("stairs"):
        return "stairs"
    kind = None
    for text in (str(name or "").lower(), str(zone or "").lower()):
        kind = next((k for words, k in WORDS if any(w in text for w in words)),
                    None)
        if kind:
            break
    kind = kind or "office"
    if place.get("outside") and kind not in ("plant", "parking", "server"):
        return "outside"
    return kind


# m^2 by kind (an office by its desks), and its width over its depth
AREA = {"meeting": 36, "lobby": 30, "entrance": 12, "stairs": 21,
        "server": 16, "cafe": 45, "prayer": 70, "wash": 12, "parking": 150,
        "terrace": 40, "plant": 30, "outside": 24, "office": 22}
SIZE = {"Prompt Cafe": 130, "140-H Reception": 36, "Attendance Machine H": 9,
        "Gaming Area": 50, "Pantry": 28, "Solar Array": 110,
        "H Basement Parking": 180, "Cafe Shoe Rack": 8, "Prompt Cafe Gate": 12,
        "P1 Parking": 50, "P2 Parking": 50, "P3 Parking": 50,
        "H Street": 60, "H Backside Street": 40, "Smoking Area Street": 40,
        "RO Street": 40}
ASPECT = {"stairs": 0.6, "lobby": 1.3, "office": 1.45, "cafe": 1.4,
          "parking": 2.0, "outside": 1.5}


def room_area(name, kind, desks):
    if name in SIZE:
        return float(SIZE[name])
    if kind in ("office", "server") and desks:
        return 10.0 + 3.6 * int(desks)
    return float(AREA.get(kind, 22))


def _hits(a, b, gap):
    return (min(a[0] + a[2], b[0] + b[2]) + gap - max(a[0], b[0]) > 1e-9 and
            min(a[1] + a[3], b[1] + b[3]) + gap - max(a[1], b[1]) > 1e-9)


def _rings(n):
    """Grid offsets nearest first, out to n steps."""
    out = [(dx, dy) for dx in range(-n, n + 1) for dy in range(-n, n + 1)]
    return sorted(out, key=lambda t: (t[0] * t[0] + t[1] * t[1], t))


def settle(rects, fixed=(), box=None, gap=0.3, step=0.25, reach=14.0):
    """Each rect [x, y, w, d] at the free spot nearest where it wants to be:
    the fixed ones first, where they are, then the rest, biggest first, each
    clear of those placed (by `gap`) and inside `box` (x, y, w, d) if given.
    A rect with no free spot within `reach` m shrinks by a tenth and tries
    again. Moves the rects in place and returns them."""
    placed = [rects[i] for i in fixed]
    offsets = _rings(int(reach / step))
    todo = sorted((i for i in range(len(rects)) if i not in fixed),
                  key=lambda i: (-rects[i][2] * rects[i][3], i))
    for i in todo:
        r = rects[i]
        while True:
            x0, y0 = r[0], r[1]
            if box:
                bx, by, bw, bd = box
                x0 = min(max(x0, bx), bx + bw - r[2])
                y0 = min(max(y0, by), by + bd - r[3])
            spot = None
            for dx, dy in offsets:
                c = [x0 + dx * step, y0 + dy * step, r[2], r[3]]
                if box and (c[0] < box[0] - 1e-9 or c[1] < box[1] - 1e-9 or
                            c[0] + c[2] > box[0] + box[2] + 1e-9 or
                            c[1] + c[3] > box[1] + box[3] + 1e-9):
                    continue
                if not any(_hits(c, p, gap) for p in placed):
                    spot = c
                    break
            if spot:
                r[0], r[1] = spot[0], spot[1]
                break
            cx, cy = r[0] + r[2] / 2, r[1] + r[3] / 2
            r[2], r[3] = r[2] * 0.9, r[3] * 0.9
            r[0], r[1] = cx - r[2] / 2, cy - r[3] / 2
        placed.append(r)
    return rects


def _free_near(r, want, others, box, gap, offsets, step):
    """The free spot for r nearest `want` (x, y), or None."""
    for dx, dy in offsets:
        c = [want[0] + dx * step, want[1] + dy * step, r[2], r[3]]
        if box and (c[0] < box[0] - 1e-9 or c[1] < box[1] - 1e-9 or
                    c[0] + c[2] > box[0] + box[2] + 1e-9 or
                    c[1] + c[3] > box[1] + box[3] + 1e-9):
            continue
        if not any(_hits(c, p, gap) for p in others):
            return c
    return None


def home(rects, wants, fixed=(), box=None, gap=0.3, step=0.25, rounds=4):
    """After `settle`: each rect, furthest from where it wants to be first,
    moved to the free spot nearest that (x, y) if it is nearer. Rounds
    until nothing moves."""
    offsets = _rings(int(14.0 / step))

    def far(i):
        return math.hypot(rects[i][0] - wants[i][0], rects[i][1] - wants[i][1])
    for _ in range(rounds):
        moved = False
        for i in sorted((i for i in range(len(rects)) if i not in fixed),
                        key=lambda i: (-far(i), i)):
            others = [p for j, p in enumerate(rects) if j != i]
            w = wants[i]
            if box:
                w = (min(max(w[0], box[0]), box[0] + box[2] - rects[i][2]),
                     min(max(w[1], box[1]), box[1] + box[3] - rects[i][3]))
            c = _free_near(rects[i], w, others, box, gap, offsets, step)
            if c and math.hypot(c[0] - wants[i][0], c[1] - wants[i][1]) < \
                    far(i) - 0.2:
                rects[i][0], rects[i][1] = c[0], c[1]
                moved = True
        if not moved:
            break
    return rects


def draft(b, cfg_rooms, desks, outline=OUTLINE):
    """A first plan from building.yaml `b`, rooms.yaml's rooms (by name)
    and desks per room: {campus, source, floors, rooms}, IDs numbered by
    floor, front to back, left to right."""
    sx0, sy0, sx1, sy1 = SKETCH
    W, D = outline
    kx, ky = W / (sx1 - sx0), D / (sy1 - sy0)
    floors = list(b.get("floors") or [])
    rooms_out = []
    for fl in floors:
        inside, outside = [], []
        for name, p in (b.get("places") or {}).items():
            p = p or {}
            if p.get("floor") != fl:
                continue
            zone = (cfg_rooms.get(name) or {}).get("zone", "")
            kind = kind_of(name, zone, p)
            area = room_area(name, kind, desks.get(name))
            asp = ASPECT.get(kind, 1.2)
            w, d = math.sqrt(area * asp), math.sqrt(area / asp)
            cx = (float(p["at"][0]) - sx0) * kx
            cy = (float(p["at"][1]) - sy0) * ky
            item = {"name": name, "kind": kind, "at": p["at"],
                    "out": bool(p.get("outside")),
                    "rect": [cx - w / 2, cy - d / 2, w, d]}
            (outside if p.get("outside") else inside).append(item)
        # indoors: the rooms on about three fifths of the floor, the rest
        # the ways between them
        total = sum(r["rect"][2] * r["rect"][3] for r in inside)
        if total > FILL * W * D:
            f = math.sqrt(FILL * W * D / total)
            for r in inside:
                x, y, w, d = r["rect"]
                cx, cy = x + w / 2, y + d / 2
                r["rect"] = [cx - w * f / 2, cy - d * f / 2, w * f, d * f]
        rects = [r["rect"] for r in inside]
        wants = [(r[0], r[1]) for r in rects]
        stairs = {i for i, r in enumerate(inside) if r["kind"] == "stairs"}
        box = (0.0, 0.0, W, D)
        home(settle(rects, stairs, box), wants, stairs, box)
        # outdoors: round the building, never on it
        rects = [r["rect"] for r in outside] + [[0.0, 0.0, W, D]]
        wants = [(r[0], r[1]) for r in rects]
        home(settle(rects, {len(rects) - 1}, gap=0.6), wants,
             {len(rects) - 1}, gap=0.6)
        for r in inside + outside:
            x, y, w, d = r["rect"]
            # 0.1 m steps, shrunk inwards: rounding never makes an overlap
            x1, y1 = math.floor((x + w) * 10) / 10, math.floor((y + d) * 10) / 10
            x0, y0 = math.ceil(x * 10) / 10, math.ceil(y * 10) / 10
            r["rect"] = [round(x0, 1), round(y0, 1), round(x1 - x0, 1),
                         round(y1 - y0, 1)]
        for i, r in enumerate(sorted(inside + outside,
                                     key=lambda r: (r["at"][1], r["at"][0],
                                                    r["name"])), 1):
            rooms_out.append(dict({"id": "140H-%s-%02d" % (CODES[fl], i),
                                   "name": r["name"], "floor": fl,
                                   "kind": r["kind"], "rect": r["rect"],
                                   "source": "cameras"},
                                  **({"out": True} if r["out"] else {})))
    return {"campus": b.get("campus", "140-H"), "source": "cameras",
            "floors": [{"name": fl, "outline": [0.0, 0.0, W, D]}
                       for fl in floors],
            "rooms": rooms_out}


def desk_counts(seating="seating.yaml", desks_csv="progress/desks.csv",
                rooms_path="rooms.yaml"):
    """{room: desks}: the most of HR's seating sheet (counts only) and the
    desks the cameras find (progress/desks.csv, this laptop only)."""
    out = {}
    try:
        spaces = (yaml.safe_load(open(seating, encoding="utf-8")) or {}) \
            .get("spaces") or []
    except OSError:
        spaces = []
    for s in spaces:
        rs = s.get("rooms") or []
        ov = s.get("override")
        seats = (ov.get("seats") if isinstance(ov, dict) else None) or \
            s.get("seats") or 0
        for r in rs:
            out[r] = out.get(r, 0) + int(round(float(seats) / len(rs)))
    try:
        import csv
        import building
        cams = building.cameras(rooms_path)
        seen, cam = {}, {}
        with open(desks_csv, encoding="utf-8") as fh:
            for row in csv.DictReader(fh):
                try:
                    room = cams.get((row["recorder"], int(row["channel"])))
                except (KeyError, ValueError):
                    continue
                if room:
                    seen.setdefault(room, set()).add(row.get("code"))
        for room, codes in seen.items():
            cam[room] = len(codes)
        for room, n in cam.items():
            out[room] = max(out.get(room, 0), n)
    except OSError:
        pass
    return out


def dump(plan):
    """The plan as twin_plan.yaml's text: one line a room, by floor."""
    head = (
        "# 140-H as a plan, for the 3D tab (twin_plan.py, twin_plan_view.py).\n"
        "#\n"
        "# 30 Nov 2026, Shamroze: \"140-H ka pora naksha bnado ... tmare pas\n"
        "# camera h tm khud bnaskte ho\". So this FIRST plan is drawn from the\n"
        "# cameras, not measured: each room where building.yaml's sketch has\n"
        "# it, as big as its desks (HR's sheet or the desks the cameras find)\n"
        "# or its kind, pushed apart until none overlaps (twin_plan.draft).\n"
        "#\n"
        "# Metres. x across the front, from the left; y back from the street.\n"
        "# rect: [x, y, width, depth]. An `id` is given once and never changes\n"
        "# or is reused: the live numbers and, later, the scans and the\n"
        "# fire-exit plans join a room by it. When a room is measured, change\n"
        "# its rect and set `source` (cameras / plan / tape / scan).\n"
        "# test_management.py checks: every 140-H room once, IDs sound, indoor\n"
        "# rooms inside the outline, no two rooms on a floor overlapping.\n")
    lines = [head, "campus: %s" % plan["campus"],
             "source: %s" % plan.get("source", "cameras"), "floors:"]
    for f in plan["floors"]:
        lines.append("  - {name: %s, outline: [%s]}" % (
            f["name"], ", ".join("%g" % v for v in f["outline"])))
    lines.append("rooms:")
    for fl in [f["name"] for f in plan["floors"]]:
        lines.append("  # --- %s" % fl)
        for r in plan["rooms"]:
            if r["floor"] != fl:
                continue
            lines.append("  - {id: %s, name: %s, floor: %s, kind: %s, "
                         "rect: [%s], source: %s%s}" % (
                             r["id"], _q(r["name"]), r["floor"], r["kind"],
                             ", ".join("%g" % v for v in r["rect"]),
                             r.get("source", "cameras"),
                             ", out: true" if r.get("out") else ""))
    return "\n".join(lines) + "\n"


def _q(name):
    """A name as yaml reads it back unchanged."""
    s = yaml.safe_dump(name, default_flow_style=True).strip()
    return s[:-4].strip() if s.endswith("...") else s


def main(argv):
    if len(argv) < 2 or argv[1] != "draft":
        print("python twin_plan.py draft [--force]   # writes %s" % PLAN)
        return 2
    if os.path.exists(PLAN) and "--force" not in argv:
        print("%s exists (it may hold corrections by hand); --force to "
              "write over it" % PLAN)
        return 1
    import building
    b = building.load()
    with open("rooms.yaml", encoding="utf-8") as fh:
        cfg = {r.get("name"): r for r in
               (yaml.safe_load(fh) or {}).get("rooms") or []}
    plan = draft(b, cfg, desk_counts())
    text = dump(plan)
    with open(PLAN, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(text)
    rooms = list((b.get("places") or {}))
    print("%s: %d rooms on %d floors; problems: %s" % (
        PLAN, len(plan["rooms"]), len(plan["floors"]),
        problems(yaml.safe_load(text), rooms) or "none"))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
