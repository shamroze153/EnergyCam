"""An AC whose flap stands open in an empty room, its light in no camera.

Since 21 December such a unit is "unread" (ac_detect.with_light), which is
right for the rupees and was wrong for the alerts: Prompt Cafe's General ran
through the night of 23 December, its flap open in every picture, and nobody
was told -- the technician found it. 24 flap units have no light in view.

A flap opens only when somebody switches the unit on. So one seen SHUT and
then open is a unit switched on, and is told of ("AC looks ON, please check")
under the same rules as any other alert. One that has stood open for as long
as anybody has looked says nothing: it may have been switched off at the
breaker with its flap out (Shamroze, 20 December: "masjid ka AC off hota, but
flap khule reh jaye"), and it is never mentioned. No rupees and no page lean
on this; the rows stay "unread".
"""
import json
import os
from datetime import datetime, timedelta

STATE = "flap_state.json"
LOOKS = 2                       # looks running before it is believed
REMEMBER = timedelta(days=7)    # a shut flap older than this says nothing
PASS = timedelta(minutes=20)    # two passes further apart: not counted
KEPT = 21                       # days of minutes kept, for the weekly report


class FlapWatch:
    def __init__(self, path=None):
        self.path, self.units = path, {}
        self.days, self.last = {}, {}   # {day: {room: minutes}}
        try:
            with open(path, encoding="utf-8") as fh:
                kept = json.load(fh)
                self.days = {str(d): {str(r): float(m) for r, m in v.items()}
                             for d, v in (kept.pop("_days", None)
                                          or {}).items()}
                for k, d in kept.items():
                    self.units[k] = {
                        "shut": _when(d.get("shut")),
                        "open": _when(d.get("open")),
                        "looks": int(d.get("looks") or 0)}
        except (OSError, TypeError, ValueError, AttributeError):
            self.units, self.days = {}, {}

    def spent(self, room, now, is_on):
        """Add the time since the last pass to the room's day when it looked
        on, with nobody in, at both (what empty_hours.py tells each Monday)."""
        was = self.last.get(room)
        self.last[room] = now if is_on else None
        if is_on and was is not None and now - was <= PASS:
            day = self.days.setdefault(now.strftime("%Y-%m-%d"), {})
            day[room] = day.get(room, 0.0) + (now - was).total_seconds() / 60
            for old in sorted(self.days)[:-KEPT]:
                self.days.pop(old)

    def step(self, room, seen, now):
        """One pass's flaps of a room, {label: True open / False shut / None
        not read}: (since when one of them has stood open after being seen
        shut, whether every flap was seen shut)."""
        since = []
        for label, value in seen.items():
            u = self.units.setdefault("%s|%s" % (room, label), {
                "shut": None, "open": None, "looks": 0})
            if value is False:
                u.update(shut=now, open=None, looks=0)
            elif value:
                if u["open"] is None and u["shut"] is not None \
                        and now - u["shut"] <= REMEMBER:
                    u["open"] = now
                u["looks"] += 1
                if u["open"] is not None and u["looks"] >= LOOKS:
                    since.append(u["open"])
        return (min(since) if since else None,
                bool(seen) and all(v is False for v in seen.values()))

    def keep(self):
        """Over a restart. Never raises."""
        if not self.path:
            return
        try:
            with open(self.path + ".tmp", "w", encoding="utf-8") as fh:
                d = {k: {"shut": _iso(u["shut"]), "open": _iso(u["open"]),
                         "looks": u["looks"]} for k, u in self.units.items()}
                d["_days"] = {day: {r: round(m, 1) for r, m in v.items()}
                              for day, v in self.days.items()}
                json.dump(d, fh, indent=1)
            os.replace(self.path + ".tmp", self.path)
        except OSError:
            pass


def _when(s):
    return datetime.fromisoformat(s) if s else None


def _iso(t):
    return t.isoformat() if t is not None else None
