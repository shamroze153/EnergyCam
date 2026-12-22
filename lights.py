"""Lights left on: rooms burning their lights at night with nobody in.

22 Dec 2026. A second waste beside the air conditioners, from pictures the
loop keeps already: frames/ac_keep holds a frame of every camera with an AC in
view about every ten minutes, day and night, for three days. Nothing here opens
a camera.

How a frame is read (tuned by eye on the nights of 20 and 21 Dec, 50 cameras):

  * A ceiling camera goes to infrared, and grey, when its room is dark. The
    share of the picture that has colour AND some brightness (`share`) is 0.00
    then, 0.008 at most in a dark room whose camera stays in tinted grey, and
    0.03 or more under a lamp. The first try's 0.08 lost the white rooms: 141
    Room 32 fully lit, with ten people in it, is 0.04 to 0.06.
  * Colour alone is not the room's own light. On 21 Dec five of the six
    offices in colour all night had their lamps off: the light came through a
    glass wall from a lit corridor (both 141-D meeting rooms), the next room
    (Room 17, AutoOS) or the hall. So a lit frame is held against the light
    the room is WORKED in: the same camera's frames of 18:30 to 20:30 with two
    or more people in, as a grid of 32 x 18 greys (`same`). As they left it:
    0.00 to 0.06 apart. A few lamps only, or next door's: 0.07 to 0.43. Such a
    frame is "some light" and is never counted. (Two people: on Sunday 20 Dec
    one was counted in Room 17's half dark all evening, and that is not the
    light it is worked in.)
  * That evening light is remembered (progress/lights_ref.json, numbers), for
    the evenings nobody worked. A camera without one is believed by its colour
    only where somebody looked (OWN); anywhere else it is "some light".
  * A camera never in colour, by day or by night, cannot be judged, nor one in
    GLASS. It is said so, never called dark.

What counts as waste: a half hour the room's own lights were on AND the room
counts say nobody was in. A half hour nobody can tell is not counted.
Receptions, lobbies, cafes, entrances and server rooms are lit on purpose and
stand apart. Rupees are hours x KW x the rate of the hour, and KW, what a
room's lights draw, is ASSUMED: no meter and no fittings list says it.

    python lights.py [YYYY-MM-DD] [--publish]

judges the night that began on that day, 20:00 to 07:00 (default: the last one
finished), into progress/lights.json; about half a minute. --publish also sends
it to the hosted page's progress_days row. Rooms and hours only: no picture and
no name leaves the laptop.
"""
import base64
import json
import os
import re
import sys
import time
from datetime import datetime, timedelta, timezone

import numpy as np

from lights_view import CODE, LEAST_H, LOCAL, left_on

PKT = timezone(timedelta(hours=5))
KEEP = os.path.join("frames", "ac_keep")
REFS = os.path.join("progress", "lights_ref.json")
NAME = re.compile(r"(.+)__([a-z_0-9]+?)_ch(\d+)\.jpg$")

LIT = 0.03               # share of coloured, bright pixels: some light is on
SAME = 0.07              # the light's pattern this near the evening's: its own
GRID = (32, 18)          # the picture as so many greys
KW = 0.4                 # ASSUMED: what one room's lights draw (about ten
#                          40 W panels); rooms.yaml's assumptions may set
#                          lights_kw instead

# minutes from noon of the day the night begins on
NIGHT = (8 * 60, 19 * 60)            # 20:00 to 07:00
WORKED = (6 * 60 + 30, 8 * 60 + 30)  # 18:30 to 20:30: after dark, people in
SLOT = 30
KNOWN_MIN = 15           # minutes of a half hour the room was watched for
KEEP_REFS = 3            # evening grids kept for a camera
TEACH = 2                # people in the room for its light to be learnt
DAYLIGHT = ("1100", "1500")          # is this camera ever in colour?

# Rooms lit on purpose, by rooms.yaml's zone (and every room `alert: never`)
ON_PURPOSE = {"Cafe & common", "H common", "H entrance", "Entrance",
              "Server rooms", "H perimeter", "Outside & plant", "Unused"}

# Looked at by eye, 22 Dec. GLASS: cameras whose colour says nothing of their
# own room's lamps, their evening light being next door's too. OWN: rooms two
# people are hardly in after dark, whose colour is their own lamp's.
GLASS = {
    ("cd_nvr2", 2): "lit through its glass doors, by day and by night",
    ("cd_xvr1", 14): "lit through its glass doors, by day and by night",
    ("cd_nvr2", 9): "lit through its glass walls from the lobby",
    ("cd_nvr1", 1): "sees the lit corridor, the room behind glass",
}
OWN = {("cd_nvr1", 18), ("cd_nvr1", 32),    # 141 IT Sub Store
       ("cd_nvr1", 29),                     # 141 Room 20
       ("cd_xvr3", 4), ("cd_xvr3", 13)}     # 141 Room 8
GREY = "its camera is always grey"


def slug(room):
    """A room's name as the loop writes it on a kept frame."""
    return "".join(c if c.isalnum() else "_" for c in room)


# ------------------------------------------------------------ one picture

def share(img):
    """The share of the picture with colour and some brightness: 0 in
    infrared and in near darkness."""
    import cv2
    hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
    return float(((hsv[..., 1] > 40) & (hsv[..., 2] > 40)).mean())


def lit(img):
    """Whether some light is on in the picture (its own, or next door's)."""
    return share(img) >= LIT


def grid(img):
    """The picture as GRID greys: where the light falls, and nothing else."""
    import cv2
    return cv2.resize(cv2.cvtColor(img, cv2.COLOR_BGR2GRAY), GRID,
                      interpolation=cv2.INTER_AREA)


def apart(a, b):
    """How differently the light falls in two grids. The camera's own
    exposure is taken out (it brightens a darker room), and the median leaves
    out what moved: a door, a chair, a person."""
    d = np.log(a.astype(np.float32) + 8) - np.log(b.astype(np.float32) + 8)
    return float(np.median(np.abs(d - np.median(d))))


def same(a, refs):
    """Whether the light falls as in any of the evening's grids."""
    return any(apart(a, r) <= SAME for r in refs)


# ------------------------------------------------------------- the pictures

def private(spec, hhmm):
    """Whether "15:00,20:00" (ledger_data's private_hours) covers a kept
    frame's HHMM, or the ten minutes before it (the frame is a little older
    than its folder). rooms_dashboard.private_now's rule."""
    if not isinstance(spec, str) or "," not in spec:
        return False
    t = [int(x.split(":")[0]) * 60 + int(x.split(":")[1])
         for x in spec.split(",")]
    at = int(hhmm[:2]) * 60 + int(hhmm[2:4])
    for m in (at, (at - 10) % 1440):
        for a, b in zip(t[0::2], t[1::2]):
            if (a <= m < b) if a <= b else (m >= a or m < b):
                return True
    return False


def _minute(day, d, hhmm):
    """Minutes from noon of `day`."""
    return (datetime.strptime(d + hhmm, "%Y-%m-%d%H%M")
            - datetime.strptime(day, "%Y-%m-%d")).total_seconds() / 60 - 720


def look(day, rooms, keep=KEEP, imread=None):
    """The kept frames of one night, read small. `rooms`: {name: {"private":
    spec}}. Returns ({room: {camera: [(minute from noon, share, grid)]}},
    {camera: was it ever in colour by day}); a room in its private hours is
    never opened."""
    if imread is None:
        import cv2

        def imread(path):
            return cv2.imread(path, cv2.IMREAD_REDUCED_COLOR_8)
    names = {slug(r): r for r in rooms}
    after = (datetime.strptime(day, "%Y-%m-%d")
             + timedelta(days=1)).strftime("%Y-%m-%d")
    night, by_day = {}, {}
    for d in (day, after):
        try:
            folders = sorted(os.listdir(os.path.join(keep, d)))
        except OSError:
            continue
        for hhmm in folders:
            if not re.match(r"\d{4}$", hhmm):
                continue
            m = _minute(day, d, hhmm)
            light = d == day and DAYLIGHT[0] <= hhmm < DAYLIGHT[1]
            if not light and not WORKED[0] <= m < NIGHT[1]:
                continue
            for f in sorted(os.listdir(os.path.join(keep, d, hhmm))):
                got = NAME.match(f)
                room = names.get(got.group(1)) if got else None
                if room is None or private(rooms[room].get("private"), hhmm):
                    continue
                cam = (got.group(2), int(got.group(3)))
                if light and by_day.get(cam):
                    continue                    # in colour: asked and answered
                img = imread(os.path.join(keep, d, hhmm, f))
                if img is None:
                    continue
                if light:
                    by_day[cam] = lit(img)
                    night.setdefault(room, {}).setdefault(cam, [])
                    continue
                night.setdefault(room, {}).setdefault(cam, []).append(
                    (m, share(img), grid(img)))
    return night, by_day


# ------------------------------------------------------------- the judgement

def _around(mins, m, way=5):
    """The most people seen in the room within `way` minutes of m."""
    v = (mins or [])[max(0, int(m) - way):int(m) + way + 1]
    return max([x for x in v if x is not None] or [0])


def evening(frames, mins, most=KEEP_REFS):
    """The grids of the light the room is worked in: lit frames of the
    evening with TEACH people or more in, at most `most`, spread over it."""
    got = [g for m, s, g in frames if WORKED[0] <= m < WORKED[1] and s >= LIT
           and _around(mins, m) >= TEACH]
    if len(got) <= most:
        return got
    return [got[round(i * (len(got) - 1) / (most - 1.0))] for i in range(most)]


def read(cam, s, g, refs):
    """One frame: "dark", "lit" by the room's own lights, or "some" light
    that may be next door's."""
    if s < LIT:
        return "dark"
    return "lit" if cam in OWN or same(g, refs.get(cam) or []) else "some"


def _majority(states):
    """A camera's half hour from its frames: "lit", "some", "dark", or None
    without a frame. Lit only when more than half of them are."""
    n = len(states)
    if not n:
        return None
    on = states.count("lit")
    if 2 * on > n:
        return "lit"
    return "some" if 2 * (on + states.count("some")) > n else "dark"


def half_hours(cams, refs):
    """A room's half hours of the night from its judged cameras' frames:
    [22 x "lit" (its own lights) / "some" / "dark" / None]. The best lit
    camera speaks for the room."""
    out = []
    for a in range(NIGHT[0], NIGHT[1], SLOT):
        said = []
        for cam, frames in cams.items():
            said.append(_majority([read(cam, s, g, refs) for m, s, g in frames
                                   if a <= m < a + SLOT]))
        out.append(next((w for w in ("lit", "some", "dark") if w in said),
                        None))
    return out


def nobody_in(mins):
    """[22 x True (watched, nobody seen) / False / None (not known)] from a
    room's people a minute, from noon (None where unwatched)."""
    out = []
    for a in range(NIGHT[0], NIGHT[1], SLOT):
        v = [x for x in (mins or [])[a:a + SLOT] if x is not None]
        out.append(False if any(v) else True if len(v) >= KNOWN_MIN else None)
    return out


def judge(day, night, by_day, people, rooms, assumptions=None, stored=None):
    """One night. `night`, `by_day`: look()'s; `people`: {room: [1440 people a
    minute from noon of `day`, None unwatched]}; `rooms`: {name: {"campus",
    "on_purpose"}}; `stored`: {camera: [grids]} of earlier evenings. Returns
    (the page's data, {camera: [grids]} of this evening)."""
    from night_mail import rate_at
    a = assumptions or {}
    kw = float(a.get("lights_kw") or KW)
    noon = datetime.strptime(day, "%Y-%m-%d") + timedelta(hours=12)
    stored, learnt, out, blind = stored or {}, {}, [], []
    for room in sorted(night):
        mins, judged, why = people.get(room), {}, None
        where = rooms.get(room) or {}
        for cam, frames in night[room].items():
            if cam in GLASS:
                why = why or GLASS[cam]
                continue
            seen = by_day.get(cam) or stored.get(cam) or any(
                s >= LIT for _, s, _ in frames)
            if not seen:
                why = why or GREY
                continue
            judged[cam] = frames
            ref = evening(frames, mins)
            if ref:
                learnt[cam] = ref
        states = half_hours(judged, {**stored, **learnt})
        if not any(states):
            blind.append({"room": room, "campus": where.get("campus", ""),
                          "why": why or "no picture was kept that night"})
            continue
        empty = nobody_in(mins)
        h = {k: 0.0 for k in ("lit", "some", "empty", "some_empty", "unknown")}
        rs = 0.0
        for i, (s, e) in enumerate(zip(states, empty)):
            if s not in ("lit", "some"):
                continue
            h[s] += SLOT / 60.0
            if s == "some":
                h["some_empty"] += SLOT / 60.0 if e else 0
            elif e is None:
                h["unknown"] += SLOT / 60.0
            elif e:
                h["empty"] += SLOT / 60.0
                rs += SLOT / 60.0 * kw * rate_at(
                    noon + timedelta(minutes=NIGHT[0] + i * SLOT), a)
        apart_ = bool(where.get("on_purpose"))
        out.append({
            "room": room, "campus": where.get("campus", ""),
            "lit_h": h["lit"], "empty_lit_h": h["empty"],
            "rs": 0.0 if apart_ else round(rs, 1),
            "some_h": h["some"], "some_empty_h": h["some_empty"],
            "unknown_h": h["unknown"],
            "judged": sum(s is not None for s in states) * SLOT / 60.0,
            "on_purpose": apart_})
    out.sort(key=lambda r: (r["on_purpose"], -r["rs"], -r["lit_h"], r["room"]))
    return {"day": day, "kw": kw, "rooms": out, "judged": len(out),
            "unjudged": blind}, learnt


# ------------------------------------------------- the rooms and their history

def rooms_of():
    """{room: {"campus", "on_purpose", "private"}} from rooms.yaml."""
    import ledger_data
    return {r["room"]: {
        "campus": r["campus"], "private": r["private_hours"],
        "on_purpose": r["zone"] in ON_PURPOSE or not r["alerts"]}
        for _, r in ledger_data.rooms_frame().iterrows()}


def history(day, names):
    """{room: 1440 people a minute from noon of `day`}, None unwatched: the
    page's own reading of room_events and the heartbeat (read only)."""
    import pandas as pd
    import psycopg2

    import day_story as ds
    import ledger_data as ld
    start = pd.Timestamp(day + " 12:00", tz="Asia/Karachi").tz_convert("UTC")
    end, edge = start + pd.Timedelta(days=1), pd.Timedelta(minutes=15)
    conn = psycopg2.connect(
        os.getenv("DASHBOARD_DATABASE_URL") or os.getenv("DATABASE_URL"),
        sslmode=os.getenv("DB_SSLMODE") or "require", connect_timeout=15)
    try:
        conn.set_session(readonly=True)
        events = ld.events_between(conn, start, end)
        beats = ld.beats_between(conn, start - edge, end + edge)
    finally:
        conn.close()
    by_room = {n: r for n, r in events.groupby("room")}
    none = events.iloc[0:0]
    return {n: ds.by_minute(ds.spells(by_room.get(n, none), start, end, beats),
                            start) for n in names}


# ------------------------------------------------------------------ the files

def _write(path, data):
    """Whole or not at all; tried again when Windows holds the file."""
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(data, fh, separators=(",", ":"))
    for k in range(10):
        try:
            os.replace(tmp, path)
            return
        except PermissionError:
            if k == 9:
                raise
            time.sleep(0.5)


def load_refs(path=REFS):
    """{camera: [grids]} of the last evening each was worked in."""
    try:
        with open(path, encoding="utf-8") as fh:
            raw = json.load(fh)
        return {(k.split(" ")[0], int(k.split(" ")[1])): [
            np.frombuffer(base64.b64decode(g), np.uint8).reshape(GRID[::-1])
            for g in v["grids"]] for k, v in raw.items()}
    except (OSError, ValueError, KeyError, IndexError):
        return {}


def save_refs(learnt, day, path=REFS):
    """This evening's grids over the older ones; an older night judged again
    never replaces a newer evening's."""
    try:
        with open(path, encoding="utf-8") as fh:
            raw = json.load(fh)
    except (OSError, ValueError):
        raw = {}
    for (rec, ch), grids in learnt.items():
        k = "%s %d" % (rec, ch)
        if (raw.get(k) or {}).get("day", "") <= day:
            raw[k] = {"day": day, "grids": [
                base64.b64encode(np.ascontiguousarray(g).tobytes()).decode(
                    "ascii") for g in grids]}
    _write(path, raw)


def last_night(now):
    """The day the last finished night began on."""
    back = 1 if now.hour * 60 + now.minute >= NIGHT[1] - 720 else 2
    return (now - timedelta(days=back)).strftime("%Y-%m-%d")


def due(now, path=LOCAL):
    """The day of the last finished night while it is not judged yet, else
    None: what the loop asks every pass."""
    day = last_night(now)
    try:
        with open(path, encoding="utf-8") as fh:
            if json.load(fh).get("day", "") >= day:
                return None
    except (OSError, ValueError, AttributeError):
        pass
    return day


def publish(connect, data, code=CODE):
    """The night to the hosted page, under the day it began on: that day has
    the loop's other rows already, so it never becomes a newest day."""
    j = json.dumps(data, separators=(",", ":"))
    conn = connect()
    try:
        cur = conn.cursor()
        cur.execute("INSERT INTO progress_days (day, code, payload,"
                    " updated_at) VALUES (%s, %s, %s::jsonb, now())"
                    " ON CONFLICT (day, code) DO UPDATE SET"
                    " payload = %s::jsonb, updated_at = now()",
                    (data["day"], code, j, j))
        conn.commit()
        cur.close()
    finally:
        conn.close()


def run(day=None, keep=KEEP, path=LOCAL, refs=REFS, people=None, rooms=None,
        assumptions=None):
    """Judge a night and write it. `people`, `rooms`, `assumptions`: given by
    the tests; else rooms.yaml and the room history."""
    day = day or last_night(datetime.now(PKT))
    if rooms is None:
        rooms = rooms_of()
    if assumptions is None:
        import ledger_data
        assumptions = ledger_data.assumptions()
    night, by_day = look(day, rooms, keep)
    if people is None:
        people = history(day, sorted(night))
    data, learnt = judge(day, night, by_day, people, rooms, assumptions,
                         load_refs(refs))
    data["made"] = datetime.now(PKT).isoformat(timespec="minutes")
    if not data["judged"]:
        print("lights %s: no kept pictures of that night, nothing written"
              % day)
        return None
    save_refs(learnt, day, refs)
    _write(path, data)
    left = left_on(data)
    print("lights %s: %d rooms judged, %d not; %d lit with nobody in for %g h"
          " or more, about Rs %d (%.1f kW a room, assumed)" % (
              day, data["judged"], len(data["unjudged"]), len(left), LEAST_H,
              sum(r["rs"] for r in left), data["kw"]))
    for r in data["rooms"]:
        if r["lit_h"] or r["some_h"]:
            print("  %-32s lit %4.1f h, empty %4.1f h, not known %3.1f h, some"
                  " light %4.1f h, Rs %4d%s" % (
                      r["room"], r["lit_h"], r["empty_lit_h"], r["unknown_h"],
                      r["some_h"], r["rs"],
                      "  (on purpose)" if r["on_purpose"] else ""))
    for r in data["unjudged"]:
        print("  not judged: %s (%s)" % (r["room"], r["why"]))
    return data


def main(argv):
    days = [a for a in argv[1:] if not a.startswith("--")]
    from dotenv import load_dotenv
    load_dotenv(os.path.join(os.path.dirname(os.path.abspath(__file__)),
                             ".env"))
    try:
        data = run(days[0] if days else None)
    except Exception as e:                                  # noqa: BLE001
        # the kind and the line only: a database error's text can hold its
        # address
        at = e.__traceback__
        while at.tb_next is not None:
            at = at.tb_next
        print("lights: %s at %s:%d, nothing written" % (
            type(e).__name__, os.path.basename(at.tb_frame.f_code.co_filename),
            at.tb_lineno))
        return 1
    if data is None:
        return 1
    if "--publish" in argv:
        import psycopg2
        try:
            publish(lambda: psycopg2.connect(
                os.getenv("DATABASE_URL"), connect_timeout=15,
                sslmode=os.getenv("DB_SSLMODE") or "require"), data)
        except Exception as e:                              # noqa: BLE001
            print("lights: not sent to the hosted page (%s)"
                  % type(e).__name__)
            return 1
    return 0


if __name__ == "__main__":
    os.chdir(os.path.dirname(os.path.abspath(__file__)))
    sys.exit(main(sys.argv))
