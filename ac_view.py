"""A blurred look at each room the Today tab says to act on.

21 Dec, Shamroze (on "ACT NOW -- 141 Room 20, its AC seen running"): "iska
agay option deden view ... to verify", and asked whether that is safe. A
live camera on the hosted page is not: anybody with the page's password
would see people at their desks. So no live camera and no unblurred
picture leaves the laptop. His choice, the same day: "phone par bhi
(blur)".

Every pass, the loop takes each room that is empty with a unit a camera sees
running. It uses the newest kept AC frame (frames/ac_keep, at most
night_mail.WITHIN minutes old) that shows the most units running.
  * The frame is blurred by the loop's privacy_blur.anonymize. A frame
    whose blur fails is dropped, never sent.
  * It is drawn as the night alert's picture (night_mail.picture): the
    running unit boxed "AC ON" / "FLAP OPEN", the room, since when it is
    empty, and the rupees an hour, which are an estimate and say so.
  * The pictures go to progress/ac_view.json on the laptop and to the
    progress_days row "_ac_view" for the hosted page, which the Today tab's
    "Do now" opens under each act-now room.
A room in its private hours is never opened, so it never has a kept frame:
no picture from there, ever. The energy edition shows none (no camera
stills there).
"""
import base64
import json
import os

import night_mail
from ac_view_data import CODE, LOCAL, FRESH_MIN, fresh  # noqa: F401
import let_pass

WIDTH = 720              # small: it is read on a phone, and it is stored
QUALITY = 70
EMPTY = {"rooms": {}}

UPSERT = ("INSERT INTO progress_days (day, code, payload, updated_at)"
          " VALUES (%s, %s, %s::jsonb, now())"
          " ON CONFLICT (day, code) DO UPDATE SET payload = %s::jsonb,"
          " updated_at = now()")
# a day gone keeps no picture: its row is emptied the first time the next
# day's is written
CLEAR_OLD = ("UPDATE progress_days SET payload = %s::jsonb"
             " WHERE code = %s AND day < %s")


def due(rooms):
    """The rooms worth a look: empty, with a unit a camera sees running."""
    return [r for r in rooms
            if getattr(r, "status", None) == "empty"
            and getattr(r, "ac_state", None) == "on"]


def words(f, when):
    """The band's lines: where, since when and what runs, the rupees an
    hour (not the night mail's "saved by 10:00": by day that would assume
    a night of running)."""
    lines = night_mail.picture_lines(f, when)[:2]
    lines.append("About %s an hour (an estimate)" % night_mail._money(
        f["rs_hour"]))
    return lines


def with_zoom(frame, zooms, own=(), share=0.26):
    """Each running unit enlarged, stacked up one side of `frame`: at a
    phone's width a unit is a few pixels, and the point of the picture is
    to see its light or flap. `zooms`: [(the frame it is on, already
    blurred; its box)], from any of the room's cameras (141 Room 20: one
    split on ch 1, one on ch 29). `own`: the boxes on `frame`, whose side
    the zooms keep clear of."""
    import cv2
    h, w = frame.shape[:2]
    out = frame.copy()
    left = bool(own) and sum((b[0] + b[2]) / 2.0 for b in own) / len(own) \
        > w / 2.0
    used = 0
    for n, (src, box) in enumerate(list(zooms)[:2], 1):
        sh, sw = src.shape[:2]
        side = int(w * share)
        x1, y1, x2, y2 = (int(v) for v in box)
        cx, cy = (x1 + x2) / 2.0, (y1 + y2) / 2.0
        half = max(36, 3 * max(x2 - x1, y2 - y1))
        a, b = int(max(0, cx - half)), int(max(0, cy - half))
        c, d = int(min(sw, cx + half)), int(min(sh, cy + half))
        if c - a < 4 or d - b < 4:
            continue
        s = side / float(c - a)
        zh = int(round((d - b) * s))
        if used + zh + 24 > h:
            break
        z = cv2.resize(src[b:d, a:c], (side, zh),
                       interpolation=cv2.INTER_CUBIC)
        cv2.rectangle(z, (int((x1 - a) * s), int((y1 - b) * s)),
                      (int((x2 - a) * s), int((y2 - b) * s)), (0, 0, 255), 2)
        label = "ZOOM %d" % n if len(zooms) > 1 else "ZOOM"
        cv2.rectangle(z, (0, 0), (16 + 15 * len(label), 30), (0, 0, 0), -1)
        cv2.putText(z, label, (6, 22), cv2.FONT_HERSHEY_SIMPLEX, 0.7,
                    (255, 255, 255), 2, cv2.LINE_AA)
        zx = 12 if left else w - side - 12
        zy = h - 12 - zh - used
        out[zy:zy + zh, zx:zx + side] = z
        cv2.rectangle(out, (zx - 3, zy - 3), (zx + side + 2, zy + zh + 2),
                      (255, 255, 255), 3)
        used += zh + 18
    return out


def build(rooms, now, ac_units, setup, blur, folder=night_mail.KEEP):
    """{"at": now, "rooms": {room: {"at": frame time, "jpg": base64}}}.
    Only a frame that shows the running unit, and only blurred."""
    import ac_detect as ad
    import cv2
    a = (setup or {}).get("assumptions") or {}
    entries = (setup or {}).get("rooms") or {}
    out = {}
    for room in due(rooms):
        cfg = (ac_units or {}).get(room.name)
        if not cfg:
            continue
        blocks = dict(ad.blocks(cfg, room.recorder))
        # every camera's newest frame and the units it shows running
        seen = []
        for path, key, when in night_mail.latest_frames(room.name,
                                                        list(blocks), now,
                                                        folder):
            img = cv2.imread(path)
            if img is not None:
                seen.append((img, night_mail.running_marks(
                    img, blocks.get(key) or {}), when))
        seen = [x for x in seen if x[1]]
        if not seen:
            continue                 # nothing to show the unit running by
        # the main picture: the most units running, the newest on a tie
        main = max(seen, key=lambda x: (len(x[1]), x[2]))
        try:
            seen = [(blur(img, [b for b, _ in marks]), marks, when)
                    for img, marks, when in seen]
        except Exception:                                   # noqa: BLE001
            let_pass.note()
            continue                 # unblurred is never kept or sent
        if any(img is None for img, _, _ in seen):
            continue
        frame, boxes, at = next(x for x in seen if x[2] == main[2]
                                and x[1] == main[1])
        try:
            frame = with_zoom(frame, [(img, box) for img, marks, _ in seen
                                      for box, _ in marks],
                              own=[box for box, _ in boxes])
        except Exception:                                   # noqa: BLE001
            let_pass.note()
            pass                     # the picture still goes, unzoomed
        rc = entries.get(room.name) or {}
        f = night_mail.facts(room, now, rc, a, rc.get("_where", ""))
        jpg = night_mail.picture(frame, f, at, a, boxes, width=WIDTH,
                                 words=words(f, at), quality=QUALITY)
        if jpg:
            out[room.name] = {"at": at.isoformat(),
                              "jpg": base64.b64encode(jpg).decode("ascii")}
    return {"at": now.isoformat(), "rooms": out}


def save(data, path=LOCAL):
    """The laptop's copy, written whole or not at all."""
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(data, fh, separators=(",", ":"))
    os.replace(tmp, path)


def publish(connect, data, code=CODE, day=None):
    """The pictures to progress_days for the hosted page; never raises.
    `code`, `day`: closed_view.py's row, kept under its evening's day."""
    day = day or data["at"][:10]
    try:
        j = json.dumps(data, separators=(",", ":"))
        conn = connect()
        try:
            cur = conn.cursor()
            cur.execute(UPSERT, (day, code, j, j))
            conn.commit()
            try:
                cur.execute(CLEAR_OLD, (json.dumps(EMPTY), code, day))
                conn.commit()
            except Exception:                               # noqa: BLE001
                let_pass.note()
                conn.rollback()
            cur.close()
        finally:
            conn.close()
        return True
    except Exception:                                       # noqa: BLE001
        let_pass.note()
        return False


def signature(data):
    """What changed between passes: the rooms and their frames' times."""
    return sorted((k, v.get("at")) for k, v in (data.get("rooms") or {})
                  .items())


class Step:
    """The loop's hook: build every pass, write only on a change."""

    def __init__(self):
        self.last = None

    def __call__(self, rooms, now, ac_units, setup, blur, connect=None,
                 folder=night_mail.KEEP, path=LOCAL):
        data = build(rooms, now, ac_units, setup, blur, folder)
        sig = (now.strftime("%Y-%m-%d"), signature(data))
        if sig == self.last:
            return False
        save(data, path)
        if connect is None or publish(connect, data):
            self.last = sig
        return True
