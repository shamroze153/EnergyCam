"""The 140-H fire drill: a game on the 3D tab's walk mode (fire_drill.js), for
training. Always a "Drill / Training Simulation" -- never a replacement for
the building's real fire drill.

9 Dec 2026, Shamroze: "140H Fire drill ham virtually krwana chahte hyn game
wale mode me". The alarm sounds, a fire starts in a room on your floor and
its smoke spreads through the doors; one way out is blocked; you find the
stairs (floors change only there), crouch in smoke, leave the building and
reach the assembly point. A medal, the way you walked on a map, and a
certificate the player names themself (no name is kept).

This file reads fire_drill.yaml (the stairs, the exits, the assembly point,
all guesses until the fire-exit plan photos come), checks it, and gives the
3D page the drill as two script tags (`script_tag`). It never breaks the 3D:
a missing or wrong yaml gives no drill, and the page is as before. Nothing
about a person is in the drill: rooms and places only, so it may go on the
hosted page.

    python fire_drill.py      # the checks, and what the drill has
"""
import json
import os

import yaml

HERE = os.path.dirname(os.path.abspath(__file__))
YAML = os.path.join(HERE, "fire_drill.yaml")
JS = os.path.join(HERE, "fire_drill.js")

LEVELS = (-1, 0, 1, 2)
# the 3D's outlines (twin_rooms.js BUILDING, ANNEX)
BUILDING = (0.0, 15.5, 34.0, 26.0)
ANNEX = (2.8, -3.1, 18.0, 6.0)
LABEL_WORDS = ("Drill", "Training Simulation")


def load(path=YAML):
    with open(path, encoding="utf-8") as fh:
        return yaml.safe_load(fh) or {}


def _rect(v):
    return (isinstance(v, (list, tuple)) and len(v) == 4
            and all(isinstance(n, (int, float)) for n in v) and v[2] > 0 and v[3] > 0)


def _inside(r, box, m=0.0):
    return (r[0] >= box[0] - m and r[1] >= box[1] - m
            and r[0] + r[2] <= box[0] + box[2] + m and r[1] + r[3] <= box[1] + box[3] + m)


def _overlap(a, b):
    return a[0] < b[0] + b[2] and b[0] < a[0] + a[2] and a[1] < b[1] + b[3] and b[1] < a[1] + a[3]


def plan_ids():
    """Every place ID the 3D knows (twin_plan.yaml's rooms and twin_rooms' own)."""
    ids = set()
    try:
        with open(os.path.join(HERE, "twin_plan.yaml"), encoding="utf-8") as fh:
            plan = yaml.safe_load(fh) or {}
        for r in plan.get("rooms") or []:
            if r.get("id"):
                ids.add(r["id"])
    except (OSError, yaml.YAMLError):
        pass
    try:
        import twin_rooms
        for r in getattr(twin_rooms, "ROOMS", []):
            if r.get("id"):
                ids.add(r["id"])
    except Exception:  # noqa: BLE001 -- the checks still run on the plan's IDs
        pass
    return ids


def problems(d=None, ids=None):
    """What is wrong with the drill's yaml (empty = sound)."""
    d = load() if d is None else d
    ids = plan_ids() if ids is None else ids
    out = []
    label = str(d.get("label") or "")
    if not all(w in label for w in LABEL_WORDS):
        out.append("label must say 'Drill / Training Simulation'")
    for k in ("walk_mps", "flight_s"):
        if not isinstance(d.get(k), (int, float)) or d[k] <= 0:
            out.append("%s must be a positive number" % k)
    fl = d.get("drill_floors")
    if not isinstance(fl, list) or not fl or any(x not in LEVELS for x in fl):
        out.append("drill_floors must list floors the walk has (-1, 0, 1, 2)")
    stairs = d.get("stairs") or []
    seen = set()
    for s in stairs:
        sid = s.get("id")
        if not sid or sid in seen:
            out.append("stair without a unique id: %r" % s.get("name"))
        seen.add(sid)
        at = s.get("at") or {}
        if len(at) < 2:
            out.append("stair %s serves fewer than two floors" % sid)
        for lv, r in at.items():
            try:
                lv = int(lv)
            except (TypeError, ValueError):
                out.append("stair %s: floor %r is not a number" % (sid, lv))
                continue
            if lv not in LEVELS:
                out.append("stair %s: floor %s is not one the walk has" % (sid, lv))
            if not _rect(r):
                out.append("stair %s: floor %s has no rect" % (sid, lv))
            # (14 Dec: an outside stair's ground landing is in the garden -- the cafe floor's fire exit)
            elif not s.get("walk") and not (s.get("outside") and lv == 0) and not _inside(r, BUILDING, 0.3):
                out.append("stair %s: floor %s's landing is outside the building" % (sid, lv))
        for lv, pt in (s.get("arrive") or {}).items():
            if str(lv) not in {str(k) for k in at}:
                out.append("stair %s: arrives on floor %s it does not serve" % (sid, lv))
            elif not (isinstance(pt, list) and len(pt) == 2) or not _inside([pt[0], pt[1], 0.01, 0.01], BUILDING):
                out.append("stair %s: floor %s's arrival point is not in the building" % (sid, lv))
        if s.get("plan_id") and s["plan_id"] not in ids:
            out.append("stair %s: plan_id %s is not a 3D place" % (sid, s["plan_id"]))
        if s.get("source") not in ("andaza", "plan", "video", "tape", "camera"):
            out.append("stair %s: source must be andaza / plan / video / tape / camera" % sid)
    # every floor the walk has can reach the ground floor by its stairs
    links = {}
    for s in stairs:
        lv = sorted(int(k) for k in (s.get("at") or {}) if str(k).lstrip("-").isdigit())
        for a, b in zip(lv, lv[1:]):
            links.setdefault(a, set()).add(b)
            links.setdefault(b, set()).add(a)
    reach, todo = {0}, [0]
    while todo:
        for n in links.get(todo.pop(), ()):
            if n not in reach:
                reach.add(n)
                todo.append(n)
    for lv in LEVELS:
        if lv not in reach:
            out.append("floor %s has no stair to the ground floor" % lv)
    exits = d.get("exits") or []
    if len(exits) < 2:
        out.append("fewer than two ways out")
    eids = set()
    for e in exits:
        if not e.get("id") or e["id"] in eids:
            out.append("exit without a unique id: %r" % e.get("name"))
        eids.add(e.get("id"))
        if not _rect(e.get("rect")):
            out.append("exit %s has no rect" % e.get("id"))
        if e.get("plan_id") and e["plan_id"] not in ids:
            out.append("exit %s: plan_id %s is not a 3D place" % (e.get("id"), e["plan_id"]))
    if any(e.get("can_block") for e in exits) and len(exits) - 1 < 2:
        out.append("blocking one exit must still leave two ways out")
    a = d.get("assembly") or {}
    if not _rect(a.get("rect")):
        out.append("no assembly point rect")
    elif _overlap(a["rect"], BUILDING) or _overlap(a["rect"], ANNEX):
        out.append("the assembly point is inside the building")
    for k, v in (d.get("fire_weight") or {}).items():
        if not isinstance(v, (int, float)) or v <= 0:
            out.append("fire_weight %s must be positive" % k)
    for x in d.get("extinguishers") or []:
        if x.get("level") not in LEVELS or not (isinstance(x.get("at"), list) and len(x["at"]) == 2):
            out.append("an extinguisher needs a level and at: [x, z]")
    return out


def data(d=None):
    """The drill's numbers for fire_drill.js (places only: no person, no desk)."""
    d = load() if d is None else d
    return {
        "label": d.get("label"),
        "walk_mps": d.get("walk_mps", 1.2),
        "flight_s": d.get("flight_s", 10),
        "drill_floors": d.get("drill_floors") or [-1, 0, 1],
        "stairs": [{"id": s["id"], "name": s.get("name", s["id"]), "walk": bool(s.get("walk")), "backup": bool(s.get("backup")),
                    "source": s.get("source"), "sign": s.get("sign"),
                    "at": {str(int(k)): v for k, v in (s.get("at") or {}).items()},
                    "arrive": {str(int(k)): v for k, v in (s.get("arrive") or {}).items()}}
                   for s in d.get("stairs") or []],
        "exits": [{"id": e["id"], "name": e.get("name", e["id"]), "rect": e["rect"],
                   "can_block": bool(e.get("can_block")), "source": e.get("source")}
                  for e in d.get("exits") or []],
        "assembly": d.get("assembly"),
        "fire_weight": d.get("fire_weight") or {},
        "not_rooms": d.get("not_rooms") or [],
        "extinguishers": d.get("extinguishers") or [],
    }


def script_tag():
    """The drill for twin_rooms.page(): its data and fire_drill.js, or "" when
    anything is wrong (the 3D is then exactly as before)."""
    try:
        d = load()
        if problems(d):
            return ""
        with open(JS, encoding="utf-8") as fh:
            js = fh.read()
    except Exception:  # noqa: BLE001 -- never in the 3D's way
        return ""
    blob = json.dumps(data(d)).replace("</", "<\\/")
    return ('<script type="application/json" id="drillData">' + blob + "</script>\n"
            '<script type="module">\n' + js.replace("</script", "<\\/script") + "\n</script>\n")


if __name__ == "__main__":
    d = load()
    bad = problems(d)
    print("fire_drill.yaml:", "sound" if not bad else "%d problem(s)" % len(bad))
    for p in bad:
        print("  -", p)
    x = data(d)
    print("stairs:", ", ".join("%s (floors %s)" % (s["name"], "/".join(sorted(s["at"], key=int)))
                               for s in x["stairs"]))
    print("exits:", ", ".join(e["name"] for e in x["exits"]))
    print("assembly:", (x["assembly"] or {}).get("name"), (x["assembly"] or {}).get("rect"))
    print("guesses:", sum(1 for s in x["stairs"] + x["exits"] if s.get("source") == "andaza"),
          "of", len(x["stairs"]) + len(x["exits"]), "(until the fire-exit plan photos come)")
