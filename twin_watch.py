"""The 3D's own quick look at its cameras (twin_watch.py, 7 Dec 2026).

Shamroze, 7 Dec: "3d shayad live nai h use live to kro ... jese x room e 2
banday dekhara 3d me zero thay ... jo camera picture me arahe hyn unko to
1 dam live krdo jese image me araha camera me". The loop reads all of both
campuses' rooms in about twelve minutes, and writes them at the end of the
pass, so a room in the 3D could be that far behind its camera.

This thread, started by room_loop.main, reads only the cameras of 140-H's
3D places, one after another, in office hours: each picture through the
loop's own fetch (its gates, private hours, recorders set aside), counted
as the pass counts it (the loop's detect and ignore zones, with a model of
its own), and each counted person's feet put on the plan (twin_seats,
twin_cameras.yaml). Every camera of the offices about once a minute; the
streets, parkings and plant yards every third round.

    progress/twin_live.json    this laptop: each 3D place now
    progress_days "_twin_live" the same for the hosted page

Numbers only -- a count and floor points in metres a place; no picture is
kept. A camera that gives no picture is left alone for ten minutes, a
recorder two of whose cameras fail in a row too (never a quick retry); a
recorder the pass has not had a picture from lately is not asked at all.
Out of office hours it rests: at night the pass leaves out the furniture
infrared makes look like people (room_loop.drop_still), this would not.
"""
import json
import os
import threading
import time
from collections import deque
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone

import let_pass

PKT = timezone(timedelta(hours=5))
LIVE_FILE = os.path.join("progress", "twin_live.json")
CODE = "_twin_live"
CAMPUS = "140-H"
STALE = 300           # s: a camera's look this fresh is live, whatever the pass says
# 9 Dec (Shamroze: "camera dikha raha hai 5 bande Admin Room me hain, to kya
# 3D me bhi 5 bande hain?"): a round of every camera takes ~9 min in office
# hours, so after 5 min half the places fell back to the pass -- older still
# (15-25 min). An older look now stands until the pass has a newer count.
KEEP = 20 * 60
PUBLISH_EVERY = 20    # s between the hosted page's updates
WRITE_EVERY = 4       # s between this laptop's file updates
REST = 0.1            # s between cameras: the pass keeps its share of the processor
# 7 Dec: with the quick look reading beside it, the pass went from ~6 min
# to ~18 (its counting 5x slower: two YOLOs in one process). The pass is
# what the rest of the system stands on, so the quick look gives way: it
# waits while the pass counts a batch (BUSY, set by room_loop.sweep; never
# longer than BUSY_MOST) and after each camera rests as long as the count
# took (DUTY) -- rounds of about four minutes, the pass near its own pace.
BUSY = threading.Event()
# set while the loop sleeps between passes: nothing of the pass runs then, so
# the quick look counts without resting (room_loop.main)
IDLE = threading.Event()
BUSY_MOST = 120       # s: a BUSY left set by a failed batch holds nobody long
_held = [False]       # whether a picture is held back by BUSY just now


def waiting():
    """Whether the quick look stands ready with a picture (room_loop.sweep
    gives it a turn then, and none when it sleeps)."""
    return _held[0]


DUTY = 1.0            # rest after a count, as a share of the time it took
MIN_ROUND = 20        # s: a round shorter than this waits out the rest
PREFETCH = 3          # pictures asked for ahead of the detector
CAMERA_BACKOFF = 600  # s a camera that gave no picture is left alone
RECORDER_BACKOFF = 600
OUTSIDE_EVERY = 3     # rounds between looks at the outdoor places
PICTURED_WITHIN = 20 * 60   # s: the pass must have had a picture this lately

# 7 Dec (Shamroze: "asal 3d view ae asal araha ho 3d pe"): the 3D's
# "Camera view" -- the room's 3D photo (twin_depth: the camera's own picture
# over its depth), seen from where the camera hangs -- with the camera's
# newest picture laid on it. Its picture of these rooms is kept, one file a
# room, overwritten each look: this laptop only (frames/ is never in git,
# and the hosted page never gets a camera picture).
# 9 Dec (Shamroze: "camera se picture capture kr k real bnana h"): every
# room with a 3D photo in frames/twin, not only the first two.
PHOTO_ROOMS = ("AutoOS", "Marketing", "140-H Reception", "Admin Room",
               "Basement", "Cyber Security Room", "H First Floor Lobby",
               "Mosque", "Prompt Cafe", "Room 17", "Wellows")
PHOTO_DIR = os.path.join("frames", "twin_live")
PHOTO_W = 960

_threads = []


def photo_cameras(rooms=PHOTO_ROOMS):
    """{camera key: room} of the 3D photos made for these rooms (frames/twin,
    this laptop); {} where there are none."""
    try:
        import twin_look
        return {c["cam"]: room for room, c in
                twin_look.clouds(rooms=set(rooms)).items() if c.get("photo")}
    except Exception:                                       # noqa: BLE001
        let_pass.note()
        return {}


def _photo_path(room, folder=PHOTO_DIR):
    return os.path.join(folder, "".join(ch if ch.isalnum() else "_"
                                        for ch in room) + ".jpg")


def save_photo(frame, room, folder=PHOTO_DIR, width=PHOTO_W):
    """The camera's newest picture of a photo room, replaced whole."""
    try:
        from PIL import Image                   # pillow: the hosted page has it
        h, w = frame.shape[:2]
        img = Image.fromarray(frame[:, :, ::-1])            # BGR -> RGB
        img = img.resize((width, int(round(h * width / float(w)))),
                         Image.BILINEAR)
        os.makedirs(folder, exist_ok=True)
        path = _photo_path(room, folder)
        img.save(path + ".tmp", "JPEG", quality=80)
        os.replace(path + ".tmp", path)
        return True
    except Exception:                                       # noqa: BLE001
        let_pass.note()
        return False


def live_photos(rooms=PHOTO_ROOMS, folder=PHOTO_DIR, most=STALE, now=None):
    """{room: {"jpg": base64, "at": "HH:MM:SS"}} for each photo room whose
    picture is at most `most` seconds old."""
    import base64
    now = time.time() if now is None else now
    out = {}
    for room in rooms:
        path = _photo_path(room, folder)
        try:
            t = os.path.getmtime(path)
            if now - t > most:
                continue
            with open(path, "rb") as fh:
                data = fh.read()
        except OSError:
            continue
        out[room] = {"jpg": base64.b64encode(data).decode("ascii"),
                     "at": datetime.fromtimestamp(t, PKT).strftime("%H:%M:%S")}
    return out


# -------------------------------------------------------------- what to read
def places(rooms, campus=CAMPUS):
    """[{name, generic, rooms: {loop room: [keys]}}]: the campus's 3D places
    whose loop rooms this loop reads (an area of several, the entrance,
    keeps them all)."""
    import twin_rooms as trm
    by = {r.name: r for r in rooms}
    out = []
    for p in trm.campus_rooms(campus):
        names = p.get("members") or [p["name"]]
        got = {n: ["%s.%d" % (k[0], int(k[1])) for k in by[n].cameras]
               for n in names if n in by and by[n].cameras}
        if got and len(got) == len(names):
            out.append({"name": p["name"], "rooms": got,
                        "generic": p.get("kind") == "generic"})
    return out


def targets(rooms, plist):
    """[(place, loop Room, key, generic)]: each camera once, the offices
    first, in the 3D's own order."""
    by = {r.name: r for r in rooms}
    seen, out = set(), []
    for p in sorted(plist, key=lambda p: p["generic"]):
        for name, keys in p["rooms"].items():
            for k in keys:
                if k in seen:
                    continue
                seen.add(k)
                rec, ch = k.rsplit(".", 1)
                out.append((p["name"], by[name], (rec, int(ch)), p["generic"]))
    return out


# ------------------------------------------------------------- the numbers
def feet(boxes, shape):
    """Each box's point under the feet, as (x / width, y / height)."""
    h, w = (shape or (0, 0))[:2]
    if not w or not h:
        return []
    return [[round((float(b[0]) + float(b[2])) / 2.0 / w, 4),
             round(float(b[3]) / h, 4)] for b in boxes]


def aggregate(readings, plist, maps, rects, now, stale=KEEP):
    """{place: {"n", "ts", "pts"}} for every place all of whose cameras were
    read in the last `stale` seconds: a loop room's people are its busiest
    camera's (as room_loop.examine counts them), an area's its rooms'
    summed; "pts" the busiest camera's people on the plan (metres), or a
    camera that is joined to the plan, at most as many as counted."""
    import twin_seats
    out = {}
    for p in plist:
        total, oldest, pts, ok = 0, None, [], True
        for _room, keys in p["rooms"].items():
            got = []
            for k in keys:
                r = readings.get(k)
                if not r or r.get("n") is None or now - r["t"] > stale:
                    ok = False
                    break
                got.append((k, r))
                oldest = r["t"] if oldest is None else min(oldest, r["t"])
            if not ok:
                break
            add = any(r.get("sum") for _k, r in got)
            n = (sum if add else max)(r["n"] for _k, r in got)
            if add:   # never fewer than the busiest camera by itself
                n = max(n, max(r.get("seen", r["n"]) for _k, r in got))
            n = max(n, 1 if any(r.get("any") for _k, r in got) else 0)
            total += n
            if not n:
                continue
            if add:
                # every camera's own people, each where it stands
                for k, r in got:
                    if k in maps and r["feet"]:
                        pts.extend(twin_seats.place(r["feet"], k, maps, rects))
                continue
            # the busiest camera first; among those, one joined to the plan
            got.sort(key=lambda kr: (-kr[1]["n"], kr[0] not in maps,
                                     not (maps.get(kr[0]) or {}).get("ok")))
            for k, r in got:
                if k in maps and r["feet"]:
                    here = twin_seats.place(r["feet"], k, maps, rects)
                    if here:
                        pts.extend(here[:n])
                        break
        if ok and oldest is not None:
            out[p["name"]] = {"n": total, "ts": round(oldest, 1),
                              "pts": [[round(x, 2), round(y, 2)]
                                      for x, y in pts[:total]]}
    return out


def payload(places_now, now):
    return {"at": datetime.fromtimestamp(now, PKT).strftime("%Y-%m-%d %H:%M:%S"),
            "ts": round(now, 1), "places": places_now}


def write(data, path=LIVE_FILE):
    """The file the laptop's page reads, replaced whole (never half written)."""
    try:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        tmp = path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump(data, fh, separators=(",", ":"))
        os.replace(tmp, path)
        return True
    except OSError:
        return False


def read(path=LIVE_FILE, most=STALE, now=None, keep=KEEP):
    """This laptop's latest file, if written in the last `most` seconds;
    each place looked at in the last `keep` with its age in seconds ("age")."""
    now = time.time() if now is None else now
    try:
        with open(path, encoding="utf-8") as fh:
            d = json.load(fh)
    except (OSError, ValueError):
        return None
    return ages(d, now - float(d.get("ts") or 0), most, keep)


def ages(d, row_age, most=STALE, keep=KEEP):
    """The payload with each place's age, given the payload's own age (the
    hosted page measures it on the database's clock: this laptop's runs
    minutes fast); None when the payload itself is older than `most` (the
    watch writes every few seconds while it runs); places up to `keep`."""
    if not isinstance(d, dict) or row_age is None or row_age > most:
        return None
    base = float(d.get("ts") or 0)
    out = {}
    for name, p in (d.get("places") or {}).items():
        age = row_age + max(0.0, base - float(p.get("ts") or base))
        if age <= keep:
            out[name] = dict(p, age=round(age, 1))
    return dict(d, places=out, age=round(row_age, 1))


def standing(rows, beat_s, most=KEEP):
    """The latest pass's rows, or none of them once the loop has been silent
    for `most` seconds: room_events keeps changes only, so a row stands for as
    long as the loop goes on looking and no longer (23 Dec: with the loop
    stopped the 3D went on saying "Live" over hours-old counts). A silence not
    known (None) leaves them."""
    return {} if beat_s is not None and beat_s > most else rows


def live_view(specs, rows, quick):
    """{place: {"p", "st", "ac", "src", "age", "pts"}}: what the 3D shows of
    each place now -- the quick look's count and floor points where it is
    fresh (src "camera"), else the latest pass's (src "pass").
    specs: twin_rooms.campus_rooms; rows: {loop room: (status, people,
    ac_state[, age s])}, the latest pass; quick: read() / ages() or None.
    A look older than STALE still stands where it is newer than the pass's
    row (its age known), or the pass has nothing for the place. The AC is
    always the pass's (this look reads people only)."""
    q = (quick or {}).get("places") or {}

    def people(r):
        status, n = r[0], r[1]
        if status == "occupied":
            try:
                return int(n)
            except (TypeError, ValueError):
                return None
        return 0 if status == "empty" else None
    out = {}
    for spec in specs:
        name = spec["name"]
        members = spec.get("members") or [name]
        got = [rows[m] for m in members if rows.get(m)]
        known = [people(r) for r in got if people(r) is not None]
        p = sum(known) if known else None
        if spec.get("members"):
            ac = "none"
        else:
            ac = got[0][2] if got and got[0][2] in ("on", "off") else "unknown"
        one = {"p": p, "st": ("occupied" if p else "empty") if known
               else "unknown", "ac": ac, "src": "pass", "age": None,
               "pts": []}
        lv = q.get(name)
        old = [r[3] for r in got if len(r) > 3 and r[3] is not None]
        age = (lv or {}).get("age")
        newer = (age is None or age <= STALE or not known
                 or (old and age < min(old)))
        if lv and lv.get("n") is not None and newer:
            n = int(lv["n"])
            one.update(p=n, st="occupied" if n else "empty", src="camera",
                       age=lv.get("age"), pts=list(lv.get("pts") or [])[:n])
        out[name] = one
    return out


UPSERT = ("INSERT INTO progress_days (day, code, payload, updated_at)"
          " VALUES (%s, %s, %s::jsonb, now())"
          " ON CONFLICT (day, code) DO UPDATE SET payload = %s::jsonb,"
          " updated_at = now()")


def publish(connect, data):
    """The places now to progress_days (the hosted page); never raises."""
    try:
        j = json.dumps(data, separators=(",", ":"))
        conn = connect()
        try:
            cur = conn.cursor()
            cur.execute(UPSERT, (data["at"][:10], CODE, j, j))
            conn.commit()
            cur.close()
        finally:
            conn.close()
        return True
    except Exception:                                       # noqa: BLE001
        let_pass.note()
        return False


# ---------------------------------------------------------------- the watch
class Watch(threading.Thread):
    """Reads the 3D's cameras round and round in office hours."""

    def __init__(self, rooms, grab, count, make_model, awake, usable,
                 connect=None, campus=CAMPUS, out=LIVE_FILE, photos=None):
        super().__init__(daemon=True, name="twin-watch")
        self.plist = places(rooms, campus)
        self.todo = targets(rooms, self.plist)
        self.grab, self.count, self.make_model = grab, count, make_model
        self.awake, self.usable, self.connect = awake, usable, connect
        self.out = out
        self.photos = dict(photos or {})        # camera key -> photo room
        self.readings = {}
        self.cam_off, self.rec_off, self.fails = {}, {}, {}
        self.stop_flag = False
        self.rounds = 0
        self.last_round_s = None
        self._wrote = self._sent = 0.0
        self._maps = self._rects = None

    # the plan and the cameras joined to it, read again every ten minutes
    def _plan(self, now):
        if self._maps is None or now - self._maps[0] > 600:
            try:
                import twin_plan
                import twin_seats
                maps = twin_seats.load()
                rects = {r.get("name"): r.get("rect")
                         for r in twin_plan.load().get("rooms") or []}
            except Exception:                               # noqa: BLE001
                let_pass.note()
                maps, rects = {}, {}
            self._maps, self._rects = (now, maps), rects
        return self._maps[1], self._rects

    def may(self, rec, key, now):
        return (now >= self.rec_off.get(rec, 0) and
                now >= self.cam_off.get(key, 0) and self.usable(rec))

    def _grab(self, room, key):
        now = time.time()
        k = "%s.%d" % key
        if not self.may(key[0], k, now):
            return None
        try:
            frame = self.grab(room, key)
        except Exception:                                   # noqa: BLE001
            let_pass.note()
            frame = None
        if frame is None:
            self.cam_off[k] = now + CAMERA_BACKOFF
            self.fails[key[0]] = self.fails.get(key[0], 0) + 1
            if self.fails[key[0]] >= 2:
                self.rec_off[key[0]] = now + RECORDER_BACKOFF
                self.fails[key[0]] = 0
        else:
            self.fails[key[0]] = 0
        return frame

    def look(self, model, room, key, frame, now=None):
        """One picture counted; its reading kept."""
        now = time.time() if now is None else now
        boxes = self.count(model, room, key, frame)
        k = "%s.%d" % key
        # 10 Dec: a `count: sum` room (Prompt Cafe) adds its cameras up, each
        # counting only its own part, as room_loop.examine does
        add = bool(getattr(room, "count_sum", False))
        anybody = bool(boxes)
        # 21 Dec: whoever another room counts (room_loop.head_count)
        also = (getattr(room, "also_in", None) or {}).get(key) or []
        boxes = [b for b in boxes if not any(
            z[0] <= (float(b[0]) + float(b[2])) / 2.0 <= z[2]
            and z[1] <= float(b[3]) <= z[3] for z in also)]
        seen = len(boxes)
        if add:
            zones = (getattr(room, "elsewhere", None) or {}).get(key) or []
            boxes = [b for b in boxes if not any(
                z[0] <= (float(b[0]) + float(b[2])) / 2.0 <= z[2]
                and z[1] <= float(b[3]) <= z[3] for z in zones)]
        self.readings[k] = {
            "room": room.name, "t": now, "n": len(boxes), "sum": add,
            "seen": seen, "any": anybody,
            "feet": feet(boxes, getattr(frame, "shape", None))}
        if k in self.photos:
            save_photo(frame, self.photos[k])

    def flush(self, force=False):
        now = time.time()
        if not force and now - self._wrote < WRITE_EVERY:
            return None
        self._wrote = now
        maps, rects = self._plan(now)
        data = payload(aggregate(self.readings, self.plist, maps, rects, now),
                       now)
        if self.out:
            write(data, self.out)
        if self.connect is not None and (force or now - self._sent >=
                                         PUBLISH_EVERY):
            self._sent = now
            publish(self.connect, data)
        return data

    def give_way(self, most=None):
        """Wait while the pass counts (BUSY), at most BUSY_MOST seconds."""
        end = time.time() + (BUSY_MOST if most is None else most)
        try:
            while BUSY.is_set() and not self.stop_flag \
                    and time.time() < end:
                _held[0] = True
                time.sleep(0.25)
        finally:
            _held[0] = False

    def one_round(self, model):
        self.rounds += 1
        t0 = time.time()
        todo = [t for t in self.todo
                if not t[3] or self.rounds % OUTSIDE_EVERY == 1]
        with ThreadPoolExecutor(PREFETCH) as pool:
            it = iter(todo)
            ahead = deque()
            for t in it:
                ahead.append((t, pool.submit(self._grab, t[1], t[2])))
                if len(ahead) >= PREFETCH:
                    break
            while ahead and not self.stop_flag:
                (place, room, key, _g), fut = ahead.popleft()
                nxt = next(it, None)
                if nxt is not None:
                    ahead.append((nxt, pool.submit(self._grab, nxt[1],
                                                   nxt[2])))
                frame = fut.result()
                if frame is not None and self.awake():
                    self.give_way()
                    began = time.time()
                    try:
                        self.look(model, room, key, frame)
                    except Exception:                       # noqa: BLE001
                        let_pass.note()
                    self.flush()
                    time.sleep(REST if IDLE.is_set() else
                               max(REST, DUTY * (time.time() - began)))
        self.flush(force=True)
        self.last_round_s = time.time() - t0
        return self.last_round_s

    def run(self):
        try:
            model = self.make_model()
        except Exception:                                   # noqa: BLE001
            let_pass.note()
            return
        while not self.stop_flag:
            if not self.awake():
                # nothing kept from the day: the page falls back to the pass
                self.readings.clear()
                time.sleep(60)
                continue
            try:
                took = self.one_round(model)
            except Exception:                               # noqa: BLE001
                let_pass.note()
                took = 0.0
            if took < MIN_ROUND:
                time.sleep(MIN_ROUND - took)


def start(rooms, grab, count, make_model, awake, usable, connect=None,
          photos=None):
    """Start the watch (room_loop.main); never raises. The Watch, or None."""
    try:
        w = Watch(rooms, grab, count, make_model, awake, usable, connect,
                  photos=photos)
        if not w.todo:
            return None
        w.start()
        _threads.append(w)
        return w
    except Exception:                                       # noqa: BLE001
        let_pass.note()
        return None
