"""The water tank (9 Dec, Shamroze: "ek hi dashboard par aa jaye").

A NodeMCU (ESP8266) with a JSN-SR04T probe sits over 140-H's underground
tank (tank_dashboard/). It serves its own page and, at /data, a small JSON:
name, ok, pct, waterCm, distCm, depthCm, maxCm, cap, low, hist. This module
reads that JSON once a minute from the loop (a thread of its own, like
twin_watch, so a board that does not answer never slows a pass), keeps
every reading in tank/<date>.csv (this laptop only), the newest in
tank/latest.json for the Today page and the corner chat, and mails --
through alerts.deliver, only with --alerts -- when:

  * the water is low (under the board's own `low` %),
  * the tank is full (the pump should go off),
  * the level has been rising longer than PUMP_MAX_MIN (pump left on),
  * the level falls at night when nobody uses water (a leak?),
  * the board has not answered for OFFLINE_MIN.

Each alarm is mentioned once when it starts, never again inside COOLDOWN,
and is over only past a margin (no mail every minute at the line).

Where the board is: TANK_URL in .env, e.g. http://192.168.4.1/data (the
board's own WiFi, Tank-Monitor) or its office-WiFi address. Unset = off.
Never raises into the loop.
"""
import csv
import json
import os
import threading
import time
import urllib.request
from collections import deque
from datetime import datetime, timedelta

import let_pass

HERE = os.path.dirname(os.path.abspath(__file__))
FOLDER = os.path.join(HERE, "tank")
INTERVAL = 60            # seconds between readings
TIMEOUT = 4              # seconds to wait for the board
STALE_MIN = 10           # latest.json older than this: the loop is not reading
OFFLINE_MIN = 30         # board silent this long: mail
PUMP_MAX_MIN = 90        # rising this long without a pause: mail
RISING = 0.1             # % a minute, over the last 10 min, counts as rising
NIGHT = (23, 6)          # hours when the level should not fall
LEAK_DROP = 5            # % fallen over the last 2 h at night: mail
COOLDOWN = timedelta(hours=2)
CAMPUS = os.getenv("TANK_CAMPUS", "140-H")
FIELDS = ["time", "status", "pct", "water_cm", "dist_cm"]


def url():
    return (os.getenv("TANK_URL") or "").strip()


def fetch(address, timeout=TIMEOUT):
    """The board's JSON, or None when it does not answer or makes no sense."""
    try:
        with urllib.request.urlopen(address, timeout=timeout) as r:
            return parse(json.loads(r.read().decode("utf-8", "replace")))
    except Exception:                                       # noqa: BLE001
        let_pass.note()
        return None


def parse(d):
    """The board's /data as plain numbers; None if it is not that JSON."""
    try:
        return {"name": str(d.get("name") or "Water tank"),
                "ok": bool(d.get("ok")),
                "pct": int(d.get("pct", 0)),
                "water_cm": float(d.get("waterCm", 0)),
                "dist_cm": float(d.get("distCm", 0)),
                "depth_cm": float(d.get("depthCm", 0)),
                "max_cm": float(d.get("maxCm", 0)),
                "cap": float(d.get("cap", 0) or 0),
                "low": int(d.get("low", 25))}
    except (AttributeError, TypeError, ValueError):
        return None


def rate(history, now, minutes=20):
    """% a minute over the last `minutes` (a straight line through the
    readings), or None with fewer than six of them."""
    pts = [((t - now).total_seconds() / 60.0, p) for t, p in history
           if p is not None and now - t <= timedelta(minutes=minutes)]
    if len(pts) < 6:
        return None
    n = len(pts)
    mx = sum(x for x, _ in pts) / n
    my = sum(y for _, y in pts) / n
    den = sum((x - mx) ** 2 for x, _ in pts)
    return sum((x - mx) * (y - my) for x, y in pts) / den if den else None


def span(minutes):
    if minutes < 1:
        return "under a minute"
    if minutes < 60:
        return "%d min" % round(minutes)
    if minutes > 48 * 60:
        return "over 2 days"
    h, m = divmod(int(round(minutes)), 60)
    return "%d h %d min" % (h, m) if m else "%d h" % h


def trend_text(pct, low, k):
    """"Going down 24% an hour: low water in 40 min" and the like."""
    if k is None:
        return None
    if abs(k) < 0.05:
        return "Steady"
    per = "%d%% an hour" % round(abs(k) * 60)
    if k < 0:
        target = low if pct > low else 0
        return "Going down %s: %s in about %s" % (
            per, "low water" if target else "empty", span((pct - target) / -k))
    if pct >= 100:
        return "Full, still filling %s" % per
    return "Filling %s: full in about %s" % (per, span((100 - pct) / k))


def at_night(now):
    return now.hour >= NIGHT[0] or now.hour < NIGHT[1]


class Alarms:
    """Which alarms are on, and which have just started (pure; the clock
    and the readings come in)."""

    def __init__(self):
        self.on = {}          # kind -> since
        self.sent = {}        # kind -> last mention
        self.rising_since = None
        self.offline_since = None

    def _set(self, kind, cond, now, clear):
        """cond starts it; clear (default: not cond) ends it. Returns True
        when it starts and is worth a mention."""
        if cond and kind not in self.on:
            self.on[kind] = now
            last = self.sent.get(kind)
            if last is None or now - last >= COOLDOWN:
                self.sent[kind] = now
                return True
        elif kind in self.on and (clear if clear is not None else not cond):
            del self.on[kind]
        return False

    def update(self, r, history, now):
        """r: parse()'s reading, or None when the board did not answer.
        Returns the kinds that have just started."""
        new = []
        if r is None:
            self.offline_since = self.offline_since or now
            if self._set("offline", now - self.offline_since >=
                         timedelta(minutes=OFFLINE_MIN), now, False):
                new.append("offline")
            return new
        self.offline_since = None
        self._set("offline", False, now, True)
        if not r["ok"]:
            return new                     # the probe gave no echo: say nothing
        pct, low = r["pct"], r["low"]
        if self._set("low", pct < low, now, pct >= low + 5):
            new.append("low")
        full = r["max_cm"] > 0 and r["water_cm"] >= r["max_cm"] - 1
        if self._set("full", full, now,
                     r["max_cm"] > 0 and r["water_cm"] < r["max_cm"] - 5):
            new.append("full")
        k = rate(history, now, minutes=10)
        if k is not None and k > RISING:
            self.rising_since = self.rising_since or now
        elif k is not None:
            self.rising_since = None
        if self._set("pump", self.rising_since is not None and now -
                     self.rising_since >= timedelta(minutes=PUMP_MAX_MIN), now,
                     self.rising_since is None):
            new.append("pump")
        before = [p for t, p in history if p is not None and
                  timedelta(minutes=110) <= now - t <= timedelta(minutes=130)]
        leak = (at_night(now) and before and
                min(before) - pct >= LEAK_DROP)
        if self._set("leak", bool(leak), now, not at_night(now)):
            new.append("leak")
        return new


def message(kind, r, now, since=None):
    """(subject, body) for an alarm."""
    name = (r or {}).get("name") or "Water tank"
    pct = (r or {}).get("pct")
    level = "%d%%" % pct if pct is not None else "unknown"
    if r and r.get("cap"):
        level += " (about %s litres)" % format(int(r["cap"] * pct / 100), ",")
    say = {
        "low": ("Low water: %s at %s" % (name, level),
                "The water is low: %s. Please check the supply / turn the pump "
                "on." % level),
        "full": ("Tank full: %s" % name,
                 "The tank is full (%s). If the pump is running, turn it off "
                 "so it does not overflow." % level),
        "pump": ("Pump running long: %s" % name,
                 "The level has been rising for over %d minutes without a "
                 "pause (now %s). Check that the pump is not left on."
                 % (PUMP_MAX_MIN, level)),
        "leak": ("Water going down at night: %s" % name,
                 "The level fell %d%% or more in the last two hours at night, "
                 "when nobody should be using water (now %s). A tap left "
                 "open or a leak?" % (LEAK_DROP, level)),
        "offline": ("Tank board not answering: %s" % name,
                    "The tank's board has not answered for %d minutes%s. "
                    "Check its power and WiFi." % (
                        OFFLINE_MIN, " (since %s)" % since.strftime("%H:%M")
                        if since else "")),
    }[kind]
    return say[0], say[1] + "\n\n%s -- Disrupt Workplace" % now.strftime(
        "%d %b %Y, %H:%M")


def brief(kind, r):
    """Slack's one line: what, and the level."""
    what = {"low": "water LOW, check the pump", "full": "tank FULL, pump off?",
            "pump": "pump on over %d min" % PUMP_MAX_MIN,
            "leak": "water falling at night, a leak?",
            "offline": "board not answering, check its power"}[kind]
    pct = (r or {}).get("pct")
    return ":droplet: *%s* \u00b7 %s%s" % (
        (r or {}).get("name") or "Water tank", what,
        " \u00b7 %d%%" % pct if pct is not None else "")


def write_row(now, r, folder=FOLDER):
    os.makedirs(folder, exist_ok=True)
    path = os.path.join(folder, now.strftime("%Y-%m-%d") + ".csv")
    new = not os.path.exists(path)
    with open(path, "a", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        if new:
            w.writerow(FIELDS)
        status = "offline" if r is None else ("ok" if r["ok"] else "no_echo")
        ok = r is not None and r["ok"]
        w.writerow([now.strftime("%Y-%m-%d %H:%M:%S"), status,
                    r["pct"] if ok else "",
                    "%.1f" % r["water_cm"] if ok else "",
                    "%.1f" % r["dist_cm"] if ok else ""])


def write_latest(now, r, last_good, alarms, k, folder=FOLDER):
    """tank/latest.json: what the Today page and the chat show."""
    os.makedirs(folder, exist_ok=True)
    out = {"at": now.isoformat(timespec="seconds"),
           "online": r is not None,
           "reading": last_good,
           "seen_at": last_good and last_good.get("at"),
           "rate_pct_min": None if k is None else round(k, 3),
           "alarms": sorted(alarms.on),
           "offline_since": alarms.offline_since and
           alarms.offline_since.isoformat(timespec="seconds")}
    tmp = os.path.join(folder, "latest.json.tmp")
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(out, fh)
    os.replace(tmp, os.path.join(folder, "latest.json"))


def latest(folder=FOLDER):
    try:
        with open(os.path.join(folder, "latest.json"), encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return None


def card(now, got=None):
    """What the Today page shows, from latest.json; None when there is no
    tank (no reading ever). now: local, naive."""
    got = got if got is not None else latest()
    if not got:
        return None
    r = got.get("reading")
    try:
        at = datetime.fromisoformat(got["at"])
    except (KeyError, TypeError, ValueError):
        return None
    stale = now - at > timedelta(minutes=STALE_MIN)
    seen = None
    if r and r.get("at"):
        try:
            seen = datetime.fromisoformat(r["at"])
        except ValueError:
            seen = None
    online = got.get("online") and not stale
    alarms = [] if stale else list(got.get("alarms") or [])
    if not online:
        state = "offline"
    elif "low" in alarms:
        state = "low"
    elif "full" in alarms:
        state = "full"
    elif r and not r.get("ok"):
        state = "no_echo"
    else:
        state = "ok"
    pct = r.get("pct") if r else None
    litres = None
    if r and r.get("cap") and pct is not None:
        litres = int(r["cap"] * pct / 100)
    return {"name": (r or {}).get("name") or "Water tank", "state": state,
            "pct": pct, "litres": litres, "cap": (r or {}).get("cap") or None,
            "seen_min": None if seen is None else
            max(0, (now - seen).total_seconds() / 60.0),
            "trend": None if stale or not r else trend_text(
                pct or 0, r.get("low", 25), got.get("rate_pct_min")),
            "alarms": alarms, "why_offline": "the loop is not reading it"
            if stale else "the board is not answering"}


def chat_lines(c):
    """The corner chat's answer to "tank kitna bhara hai"."""
    if not c:
        return ["No water tank is connected to this page yet."]
    if c["pct"] is None:
        return ["\U0001F4A7 %s: no reading yet (%s)." % (c["name"],
                                                         c["why_offline"])]
    head = "\U0001F4A7 **%s: %d%%**" % (c["name"], c["pct"])
    if c["litres"] is not None:
        head += " (about %s of %s litres)" % (format(c["litres"], ","),
                                             format(int(c["cap"]), ","))
    lines = [head]
    if c["trend"]:
        lines.append(c["trend"] + ".")
    if c["state"] == "low":
        lines.append("⚠️ Low water.")
    elif c["state"] == "full":
        lines.append("⚠️ Tank full: the pump should be off.")
    if c["state"] == "offline":
        lines.append("Last reading %s ago; now %s." % (
            span(c["seen_min"] or 0), c["why_offline"]))
    elif c["seen_min"] is not None:
        lines.append("Read just now." if c["seen_min"] < 1 else
                     "Read %s ago." % span(c["seen_min"]))
    return lines


class Watcher:
    """One reading a minute; never raises."""

    def __init__(self, address, send=False, clock=datetime.now, get=fetch,
                 folder=FOLDER):
        self.address, self.send, self.clock, self.get = address, send, clock, get
        self.folder = folder
        self.alarms = Alarms()
        self.history = deque(maxlen=200)       # (time, pct or None)
        self.last_good = None
        self.said_error = False

    def step(self):
        try:
            now = self.clock()
            r = self.get(self.address)
            self.history.append((now, r["pct"] if r and r["ok"] else None))
            if r is not None:
                self.last_good = dict(r, at=now.isoformat(timespec="seconds"))
            new = self.alarms.update(r, list(self.history), now)
            k = rate(list(self.history), now)
            write_row(now, r, self.folder)
            write_latest(now, r, self.last_good, self.alarms, k, self.folder)
            for kind in new:
                self.tell(kind, r or self.last_good, now)
        except Exception as e:                              # noqa: BLE001
            if not self.said_error:
                print(">> water tank: %s (keeps trying)" % e)
                self.said_error = True

    def tell(self, kind, r, now):
        subject, body = message(kind, r, now, self.alarms.offline_since)
        import alerts
        if self.send and alerts.configured():
            try:
                alerts.deliver(subject, body, brief=brief(kind, r))
                print(">> water tank: mailed '%s'" % subject)
                return
            except Exception as e:                          # noqa: BLE001
                print(">> water tank: mail failed (%s): %s" % (e, subject))
                return
        print(">> water tank (not mailed): %s" % subject)

    def run(self, stop=None):
        while not (stop and stop.is_set()):
            t0 = time.time()
            self.step()
            time.sleep(max(1.0, INTERVAL - (time.time() - t0)))


def start(send=False):
    """The loop's thread; None when TANK_URL is not set."""
    address = url()
    if not address:
        return None
    w = Watcher(address, send=send)
    threading.Thread(target=w.run, name="water_tank", daemon=True).start()
    return w


if __name__ == "__main__":
    import sys
    a = sys.argv[1] if len(sys.argv) > 1 else url()
    if not a:
        raise SystemExit("usage: python water_tank.py http://192.168.4.1/data "
                         "(or set TANK_URL in .env)")
    print(fetch(a) or "no answer from %s" % a)
