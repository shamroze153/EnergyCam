"""Check the water tank (water_tank.py, today_view.tank_html, the chat and
tank_dashboard/): the board's JSON read right, each alarm said once and only
over its line, a silent board never stops anything, and no WiFi password in
the repository."""
import json
import os
import re
import sys
import tempfile
from datetime import datetime, timedelta

import chatbot as cb
import today_view
import water_tank as wt

FAILURES = []
NOW = datetime(2026, 12, 9, 14, 0)


def check(name, got, want):
    if got != want:
        FAILURES.append("%s: got %r, want %r" % (name, got, want))


def ok(name, cond):
    if not cond:
        FAILURES.append(name)


def board(pct, ok_=True, water=None, low=25, cap=0):
    return {"name": "140-H Underground Tank", "ok": ok_, "pct": pct,
            "waterCm": 107 * pct / 100 if water is None else water,
            "distCm": 122 - 107 * pct / 100, "depthCm": 122, "maxCm": 107,
            "cap": cap, "low": low, "hist": []}


# ------------------------------------------------------------ the JSON
r = wt.parse(board(60))
check("parse pct", r["pct"], 60)
check("parse max", r["max_cm"], 107.0)
check("parse rubbish", wt.parse("not json"), None)
check("parse missing", wt.parse({"pct": "x"}), None)

# ------------------------------------------------------------ the trend
hist = [(NOW - timedelta(minutes=19 - i), 80 - 0.5 * i) for i in range(20)]
k = wt.rate(hist, NOW)
ok("rate falls 0.5 a min (%r)" % k, k is not None and abs(k + 0.5) < 1e-6)
check("rate needs 6", wt.rate(hist[-5:], NOW), None)
check("steady", wt.trend_text(50, 25, 0.01), "Steady")
ok("low in", "low water in about 30 min" in wt.trend_text(40, 25, -0.5))
ok("empty in", "empty in about" in wt.trend_text(20, 25, -0.5))
ok("full in", "full in about 1 h 20 min" in wt.trend_text(60, 25, 0.5))
check("span", wt.span(130), "2 h 10 min")

# ------------------------------------------------------------ the alarms
a = wt.Alarms()
check("low starts", a.update(wt.parse(board(20)), [], NOW), ["low"])
check("low once", a.update(wt.parse(board(19)), [], NOW + timedelta(minutes=1)), [])
a.update(wt.parse(board(27)), [], NOW + timedelta(minutes=2))
ok("low stays inside the margin", "low" in a.on)
a.update(wt.parse(board(31)), [], NOW + timedelta(minutes=3))
ok("low clears past it", "low" not in a.on)
check("low again inside cooldown: quiet",
      a.update(wt.parse(board(20)), [], NOW + timedelta(minutes=30)), [])

a = wt.Alarms()
check("full", a.update(wt.parse(board(100, water=107)), [], NOW), ["full"])
check("no echo says nothing", wt.Alarms().update(wt.parse(board(0, ok_=False)),
                                                 [], NOW), [])

a = wt.Alarms()
said = []
for m in range(0, 120):
    t = NOW + timedelta(minutes=m)
    h = [(t - timedelta(minutes=j), 10 + 0.5 * (m - j)) for j in range(12)]
    said += a.update(wt.parse(board(int(10 + 0.5 * m))), h, t)
check("pump after 90 min of rising", said.count("pump"), 1)

a = wt.Alarms()
night = datetime(2026, 12, 9, 2, 0)
h = [(night - timedelta(minutes=120), 70)]
check("night drop", a.update(wt.parse(board(62)), h, night), ["leak"])
check("day drop is use, not a leak",
      wt.Alarms().update(wt.parse(board(62)), [(NOW - timedelta(minutes=120), 70)],
                         NOW), [])

a = wt.Alarms()
check("silent 10 min: quiet", a.update(None, [], NOW), [])
check("silent 30 min: say", a.update(None, [], NOW + timedelta(minutes=30)),
      ["offline"])
a.update(wt.parse(board(50)), [], NOW + timedelta(minutes=31))
ok("offline over when it answers", "offline" not in a.on)

for kind in ("low", "full", "pump", "leak", "offline"):
    s, b = wt.message(kind, wt.parse(board(40, cap=10000)), NOW, NOW)
    ok("message %s" % kind, s and "Disrupt Workplace" in b)

# ------------------------------------------------------------ the watcher
with tempfile.TemporaryDirectory() as d:
    answers = iter([board(50), None])
    clock = iter([NOW, NOW + timedelta(minutes=1)])
    w = wt.Watcher("http://x/data", clock=lambda: next(clock),
                   get=lambda a: wt.parse(next(answers)) if True else None,
                   folder=d)
    w.step()
    w.step()
    rows = open(os.path.join(d, "2026-12-09.csv"), encoding="utf-8").read()
    ok("csv has both", "ok,50" in rows and "offline" in rows)
    got = json.load(open(os.path.join(d, "latest.json"), encoding="utf-8"))
    check("latest offline", got["online"], False)
    check("latest keeps the last reading", got["reading"]["pct"], 50)
    # a watcher whose board raises never raises
    bad = wt.Watcher("x", get=lambda a: 1 / 0, folder=d)
    bad.step()
    ok("raising board swallowed", bad.said_error)

# ------------------------------------------------------------ card and chat
got = {"at": NOW.isoformat(), "online": True, "alarms": ["low"],
       "rate_pct_min": -0.5,
       "reading": dict(wt.parse(board(20, cap=10000)),
                       at=(NOW - timedelta(minutes=2)).isoformat())}
c = wt.card(NOW, got)
check("card state", c["state"], "low")
check("card litres", c["litres"], 2000)
ok("card trend", "empty in" in c["trend"])
check("stale card is offline", wt.card(NOW + timedelta(minutes=20), got)["state"],
      "offline")
check("no tank, no card", wt.card(NOW, {}), None)
html = today_view.tank_html("dark", c)
ok("card html", "20%" in html and "2,000" in html and "Low water" in html)
check("no card html", today_view.tank_html("dark", None), "")
lines = wt.chat_lines(c)
ok("chat says the level", "20%" in lines[0] and "Low water" in " ".join(lines))
ok("chat with no tank", "No water tank" in wt.chat_lines(None)[0])

for text in ("tank kitna bhara hai", "pani kitna hai", "tanki"):
    check("intent %r" % text, cb.intent(text), "tank")
check("empty room's ac still ac", cb.intent("khali room me ac chal raha"), "ac")
state, replies, _ = cb.step(None, "tank", {"tank": lambda: ["T 50%"]})
check("chat step", replies, ["T 50%"])
state, replies, _ = cb.step(None, "tank", {})
ok("chat step, no tank", "No water tank" in replies[0])

# ------------------------------------------------------------ the board's files
here = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(here, "tank_dashboard"))
import build_page                                              # noqa: E402
page = build_page.page()
ok("page has no placeholder left", "{{" not in page)
ok("page under 64 KB", len(page.encode()) <= build_page.LIMIT)
ok("page reads /data", "fetch('/data'" in page)
ok("page needs no internet", not re.search(r"(src|href)=\"https?://", page)
   and "url(http" not in page)
with open(os.path.join(here, "tank_dashboard", "page.h"), encoding="utf-8") as fh:
    ok("page.h is built from dashboard.html", page in fh.read())
with open(os.path.join(here, "tank_dashboard", "tank_dashboard.ino"),
          encoding="utf-8") as fh:
    ino = fh.read()
ok("no password in the sketch",
   not re.search(r'#define \w*PASSWORD "[^"]', ino) and "12345678" not in ino
   and "WIFI_AP_STA" in ino and '#include "secrets.h"' in ino)
with open(os.path.join(here, ".gitignore"), encoding="utf-8") as fh:
    ign = fh.read()
ok("secrets.h ignored", "tank_dashboard/secrets.h" in ign and "/tank/" in ign)

if FAILURES:
    print("FAILED:")
    for f in FAILURES:
        print("  " + f)
    raise SystemExit(1)
print("test_tank: all good")
