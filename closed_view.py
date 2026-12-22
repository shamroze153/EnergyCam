"""A blurred look at each room once it has emptied for the evening.

22 Dec 2026 (Shamroze, on "HR usually empties about 8": "lekin camera se
tasveer bhi aani chahiye na"). From 16:00 to 07:00 on a working day, a room
that has stood empty for SURE_MIN minutes gets one picture, for the "When rooms
empty for the day" card (closing_time.py).

  * Only of a room nobody is seen in, and still blurred by privacy_blur before
    it is kept or sent: somebody the count missed is not in it either. A
    picture whose blur fails is dropped.
  * One a stay: somebody back takes it away, and the next emptying brings
    another. A new evening begins with none.
  * What waits to be blurred stays in memory, packed; nothing unblurred is
    written.
  * Never a room with private hours, at any hour.

The loop's: `offer` as each room is counted, `step` at the pass's end. Kept in
progress/closed_view.json and the progress_days row "_closed_view", under the
evening's day, so it never makes a newest day of its own. An old evening's row
is emptied when the next one's is first written."""
import base64
import json
import os

import closing_time as ct
import let_pass

SURE_MIN = 15               # minutes empty before the picture
A_PASS = 5                  # pictures made in one pass at most (a blur ~1 s)
WIDTH, QUALITY = 420, 58    # a phone's tile: about 15 KB


def pack(frame, quality=90):
    import cv2
    ok, buf = cv2.imencode(".jpg", frame, [cv2.IMWRITE_JPEG_QUALITY, quality])
    return buf.tobytes() if ok else None


def unpack(jpg):
    import cv2
    import numpy as np
    return cv2.imdecode(np.frombuffer(jpg, np.uint8), cv2.IMREAD_COLOR)


def small(frame):
    """The blurred frame as a tile, 16:9 whatever the camera's shape."""
    import cv2
    out = cv2.resize(frame, (WIDTH, WIDTH * 9 // 16),
                     interpolation=cv2.INTER_AREA)
    return base64.b64encode(pack(out, QUALITY)).decode("ascii")


class Keeper:
    def __init__(self, names=None, path=ct.LOCAL):
        """names: () -> the rooms to keep (those the night's table knows)."""
        self.names, self.path = names or (lambda: ()), path
        self.day, self.held, self.pics, self.sent = None, {}, {}, None
        try:                            # a restart goes on with the evening's
            with open(path, encoding="utf-8") as fh:
                data = json.load(fh)
            self.day, self.pics = data["day"], dict(data["rooms"])
        except (OSError, ValueError, KeyError, TypeError):
            pass

    def _evening(self, now):
        day, _ = ct.evening(now)
        if day and day != self.day:
            self.day, self.held, self.pics = day, {}, {}
        return day

    def offer(self, room, frame, people, now):
        """One counted room's frame, before it is let go."""
        if not self._evening(now):
            self.held.clear()
            return
        if people:
            self.held.pop(room.name, None)
        if people != 0 or frame is None or getattr(room, "private", None):
            return
        if room.name not in self.pics and room.name in self.names():
            jpg = pack(frame)
            if jpg:
                self.held[room.name] = (jpg, now)

    def step(self, rooms, now, blur, connect=None):
        """After the pass: make what is due, write on a change. Returns how
        many pictures were made."""
        if not self._evening(now):
            return 0
        made = 0
        for room in rooms:
            if room.status == "occupied":
                self.pics.pop(room.name, None)
                self.held.pop(room.name, None)
                continue
            since = getattr(room, "empty_since", None)
            if room.status != "empty" or since is None or made >= A_PASS \
                    or room.name not in self.held \
                    or (now - since).total_seconds() < SURE_MIN * 60:
                continue
            jpg, at = self.held.pop(room.name)
            try:
                blurred = blur(unpack(jpg))
                if blurred is None:
                    continue
                self.pics[room.name] = {"at": at.isoformat(),
                                        "jpg": small(blurred)}
                made += 1
            except Exception:                               # noqa: BLE001
                let_pass.note()
                continue                # unblurred is never kept or sent
        sig = (self.day, sorted((r, v["at"]) for r, v in self.pics.items()))
        if sig != self.sent:
            data = {"day": self.day, "at": now.isoformat(),
                    "rooms": self.pics}
            import ac_view
            ac_view.save(data, self.path)
            if connect is None or ac_view.publish(connect, data, ct.CODE,
                                                  self.day):
                self.sent = sig
        return made