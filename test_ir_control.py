"""The AC remotes (ir_control.py): which AC is told what -- and, mostly, when
nothing is said to it.

    python test_ir_control.py

A made-up clock, made-up rooms and made-up boards. A board here is a small web
server on this machine's own 127.0.0.1 that answers as the sketches in
ir_blaster/ do: no camera, no AC and no address of the office is touched.
"""
import contextlib
import csv
import io
import json
import os
import random
import re
import shutil
import socket
import sys
import tempfile
import threading
import time
import types
from datetime import datetime, timedelta
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qsl, urlsplit

for name, module in (
        ("cv2", types.SimpleNamespace(resize=lambda *a, **k: None,
                                      INTER_LINEAR=1)),
        ("dotenv", types.SimpleNamespace(load_dotenv=lambda *a, **k: None)),
        ("psycopg2", types.SimpleNamespace(Error=Exception, connect=None)),
        ("privacy_blur", types.SimpleNamespace(
            DETECTOR="yolov8s.pt", count_people=lambda *a, **k: 0,
            people_boxes=lambda *a, **k: [], anonymize=lambda f, m: f)),
        ("test_camera", types.SimpleNamespace(
            build_url=lambda *a, **k: "",
            split_host=lambda h, default=554: (h, default),
            grab=lambda *a, **k: (None, "")))):
    sys.modules.setdefault(name, module)

for name in ("IR_LIVE", "IR_KEY"):
    os.environ.pop(name, None)

import ir_control as ic  # noqa: E402
import room_loop  # noqa: E402
from schedule import PKT  # noqa: E402

FAILURES = []
SCRATCH = tempfile.mkdtemp(prefix="ir_test_")       # removed at the end
KEY = "made-up-key-123"
DOT = " \u00b7 "


def check(label, got, want=True):
    ok = got == want
    print("%-4s %s" % ("OK" if ok else "FAIL", label))
    if not ok:
        FAILURES.append("%s: got %r, wanted %r" % (label, got, want))


def at(h, m=0, day=22):
    """December 2026: the 22nd is a Tuesday, the 26th a Saturday."""
    return datetime(2026, 12, day, 0, 0, tzinfo=PKT) + timedelta(
        hours=h, minutes=m)


def seen(**kw):
    """A room as decide() sees it: empty an hour with its AC on, limit 45,
    in the evening after the office."""
    return dict({"never": None, "status": "empty", "both": 60.0, "wait": 45,
                 "ac": "on", "quiet": False, "all_on": True,
                 "office": False}, **kw)


OFF_SEEN = {"ac": "off", "quiet": True}


def what(memo, now, **kw):
    """decide(), its answer alone."""
    return ic.decide(seen(**kw), memo, now)[0]


def what_of(f, now, memo=None):
    """The same, from facts()."""
    return ic.decide(f, memo or {}, now)[0]


def told(memo, now, how="sent", say="sent", **kw):
    """One pass on which a command is due, and given: (command, memo)."""
    w, _, _, m = ic.decide(seen(**kw), memo, now)
    return w, (ic.told(m, w, how, say, now) if w != ic.NOTHING else m)


def look(memo, now, **kw):
    """One pass on which nothing may be said: (events, memo)."""
    w, _, events, m = ic.decide(seen(**kw), memo, now)
    if w != ic.NOTHING:
        events = ["TOLD " + w]
    return [e if isinstance(e, str) else e["event"] for e in events], m


def room(**kw):
    """A Room of the loop itself."""
    cfg = dict(name="Blue Room", recorder="r1", channels=[3], ac="visible",
               empty_after_minutes=45)
    cfg.update(kw)
    return room_loop.Room(cfg)


def empty_since(r, start, now, ac="on", units=1):
    """The room seen empty from start to now, its AC read as `ac`."""
    r.observe(0, 1, start, ac)
    r.observe(0, 1, now, ac)
    r.ac_units_on = units if ac == "on" else 0 if ac == "off" else None
    return r


SPOT = {"outs": [("Blue corridor", 1)], "units": 1, "hidden": False}


def rules():
    print("-- when nothing is said")
    night = at(22)
    check("empty for less than its own limit",
          what({}, night, both=44.0), ic.NOTHING)
    check("  nor at the limit itself; past it, yes",
          (what({}, night, both=45.0), what({}, night, both=45.5)),
          (ic.NOTHING, "off"))
    check("an AC nobody could read is never told anything",
          what({}, night, ac=None, both=600.0), ic.NOTHING)
    check("  nor one that is off", what({}, night, both=600.0, **OFF_SEEN),
          ic.NOTHING)
    check("somebody is in", what({}, night, status="occupied"), ic.NOTHING)
    check("the room was not seen on this pass",
          what({}, night, status="unknown"), ic.NOTHING)
    check("a room with no limit of its own", what({}, night, wait=None),
          ic.NOTHING)
    check("a room that is never to be told",
          what({}, night, never="its private hours"), ic.NOTHING)

    print("-- the same, from the loop's own rooms")
    r = empty_since(room(), at(20, 10), at(20, 25))
    f = ic.facts(r, at(20, 25), spot=SPOT)
    check("at night too the room's own 45 minutes, not the alerts' ten",
          (r.due_for_check(at(20, 25)), what_of(f, at(20, 25))),
          (True, ic.NOTHING))
    r.observe(0, 1, at(20, 56), "on")
    check("  at 46 minutes it is told",
          what_of(ic.facts(r, at(20, 56), spot=SPOT), at(20, 56)), "off")
    late = room()
    late.observe(0, 1, at(1, 31), "off")
    late.observe(0, 1, at(10, 22), "on")
    late.ac_units_on = 1
    check("switched on for the day in a room empty all night: the wait "
          "counts from then",
          [what_of(ic.facts(late, t, spot=SPOT), t)
           for t in (at(10, 32), at(11, 7), at(11, 8))],
          [ic.NOTHING, ic.NOTHING, "26"])
    out = []
    for r, spot in ((room(alert="never"), SPOT), (room(ac="none"), SPOT),
                    (room(private_hours=["21:00", "23:00"]), SPOT),
                    (room(), None), (room(), SPOT)):
        empty_since(r, at(20), at(22))
        f = ic.facts(r, at(22), spot=spot)
        out.append((what_of(f, at(22)), f["never"]))
    check("alert: never, no AC, private hours, no board: never; the same "
          "room without them is told", out,
          [(ic.NOTHING, "cooled on purpose, or without an AC"),
           (ic.NOTHING, "cooled on purpose, or without an AC"),
           (ic.NOTHING, "its private hours"),
           (ic.NOTHING, "no board serves it"), ("off", None)])
    windows = room_loop.parse_private([["15:00", "20:00"], ["23:00", "01:00"]])
    check("private hours are the loop's, minute by minute",
          [m for m in range(1440) if ic.in_windows(windows, at(0, m))
           != room_loop.is_private(windows, at(0, m))], [])
    r = empty_since(room(), at(20), at(22), ac=None)
    check("a room with ACs no camera sees: 'none I can read is running' is "
          "its off; elsewhere it is only an unread AC",
          [(setattr(r, "ac_units_on", n), ic.facts(r, at(22), spot=dict(
              SPOT, hidden=h))["quiet"])[1]
           for n, h in ((0, True), (0, False), (None, True))],
          [True, False, False])

    print("-- which command")
    check("26 in office hours, off outside them and on a Saturday",
          [what_of(ic.facts(empty_since(room(), t - timedelta(hours=1), t), t,
                            spot=SPOT), t) for t in
           (at(9, 59), at(10), at(14), at(19, 59), at(20), at(3), at(14, 0,
                                                                     26))],
          ["off", "26", "26", "26", "off", "off", "off"])
    early = {"operations": {"days": ["tue"], "start": "08:00",
                            "end": "13:00"}}
    r = empty_since(room(), at(13), at(14))
    check("  by rooms.yaml's own hours",
          what_of(ic.facts(r, at(14), early, SPOT), at(14)), "off")
    # 22 Dec: where usually nobody comes back within the hour, off at once
    import come_back
    r = empty_since(room(), at(18, 30), at(19, 30))
    row = [None] * 48
    row[37] = .1
    out = []
    for table in (None, {"rooms": {r.name: row}},
                  {"rooms": {r.name: [.8] * 48}}):
        come_back.TABLE = table
        out.append(what_of(ic.facts(r, at(19, 30), spot=SPOT), at(19, 30)))
    come_back.TABLE = None
    check("  a room usually done for the day by then: off, in office hours "
          "too", out, ["26", "off", "26"])
    two = dict(SPOT, units=2)
    out = []
    for units, t in ((1, at(14)), (2, at(14)), (1, at(22))):
        r = empty_since(room(), t - timedelta(hours=1), t, units=units)
        out.append(what_of(ic.facts(r, t, spot=two), t))
    check("one of two ACs running: 26 would switch the other ON, so nothing; "
          "both: 26; at night off", out, [ic.NOTHING, "26", "off"])


def one_command():
    print("-- one command to one emptiness")
    w, m = told({}, at(20, 50))
    check("the first pass past the limit tells it off", w, "off")
    out = []
    for k in (11, 22, 33):
        w, m = told(m, at(20, 50 + k))
        out.append(w)
    check("still running: one more try, on the third look",
          out, [ic.NOTHING, ic.NOTHING, "off"])
    out = []
    for k in range(44, 780, 11):
        e, m = look(m, at(20, 50 + k))
        out.append(e)
    check("  and then no more: said once, and left alone all night",
          (out[:3], [e for e in out[3:] if e]), ([[], [], ["stopped"]], []))
    _, m = look(m, at(34), status="occupied")
    check("  people the next day open it again",
          told(m, at(34, 50), office=True)[0], "26")

    _, m = told({}, at(20, 50))
    for k in (1, 2, 3, 4):
        e, m = look(m, at(20, 50 + k))
    check("looks a minute apart are too soon: a louvre shuts slowly", e, [])
    _, m = told({}, at(20, 50))
    for k in (11, 22, 33, 44):
        e, m = look(m, at(20, 50 + k), ac=None)
    e2, m = look(m, at(20, 50 + 55))
    check("a look that could not read the AC does not count", (e, e2),
          ([], []))
    for k in range(66, 600, 11):
        _, m = look(m, at(20, 50 + k), ac=None)
    e, m = look(m, at(20, 50 + 600))
    check("  and read again only in the morning, nobody can say it is STILL "
          "on: no second try, and that is said", e, ["stopped"])

    _, m = told({}, at(20, 50))
    e1, m = look(m, at(21, 1), **OFF_SEEN)
    e2, m = look(m, at(21, 12), **OFF_SEEN)
    check("the camera sees it off: written down once", (e1, e2),
          (["seen off"], []))
    e1, m = look(m, at(21, 23), both=100.0)
    out = []
    for k in range(34, 700, 11):
        e, m = look(m, at(21, k), both=100.0 + k)
        out += e
    check("switched on again by a person: left alone, never told again",
          (e1, out), (["on again"], []))
    e1, m = look(m, at(33), status="occupied")
    check("  until somebody has been in; the next emptiness is a new one",
          (e1, told(m, at(33, 50))[0]), (["people back"], "off"))
    _, m = told({}, at(20, 50))
    _, m = look(m, at(21, 1), ac=None, quiet=True)
    check("  the same where the camera can only say 'none is running'",
          look(m, at(21, 12))[0], ["on again"])

    print("-- 26, and the end of the office day")
    w, m = told({}, at(15), office=True)
    out = []
    for k in range(11, 300, 11):
        e, m = look(m, at(15, k), office=True, both=60.0 + k)
        out += e
    check("26 runs on, and that is no disobedience: nothing more",
          (w, out), ("26", []))
    w, m = told(m, at(20, 4), both=360.0)
    check("  the office day over, still empty: off", w, "off")
    _, m = told({}, at(9, 40))
    check("told off just before the office opened: not again in the day",
          what(m, at(10, 25), office=True, both=95.0), ic.NOTHING)
    m = {}
    out = []
    for k in range(0, 100, 11):
        w, m = told(m, at(15, k), "failed", ic.SILENT, office=True)
        out.append(w)
    check("a board that does not take the 26 is tried twice",
          (out.count("26"), list(m["stopped"])), (2, ["26"]))
    check("  which does not cost the room its off in the evening",
          told(m, at(20, 4))[0], "off")

    print("-- not seen for a while")
    _, m = told({}, at(20, 50))
    e, m2 = look(m, at(21, 45), both=3.0)
    check("under an hour: the same emptiness", (e, len(m2["told"])), ([], 1))
    e, m2 = look(m, at(23), both=3.0)
    check("over an hour: anybody may have been in, so a new one, with its own "
          "wait", (e, m2["told"], told(m2, at(23, 50))[0]),
          (["lost sight"], [], "off"))
    e, m2 = look(m, at(21), status="unknown")
    check("a pass without a picture forgets nothing", len(m2["told"]), 1)


def unseen():
    print("-- an AC no camera reads (unseen: true)")
    dark = dict(ac=None, unseen=True, empty=40.0, both=40.0, wait=20)
    check("after the office, half an hour after the last person: off",
          what({}, at(22), **dark), "off")
    check("  not sooner, whatever the room's own limit; a longer one counts",
          (what({}, at(22), **dict(dark, empty=29.0)),
           what({}, at(22), **dict(dark, wait=45))),
          (ic.NOTHING, ic.NOTHING))
    check("  never in office hours: no 26 either, it could switch one on",
          what({}, at(15), **dict(dark, office=True)), ic.NOTHING)
    check("  never where it was not said that its OFF only switches off",
          what({}, at(22), **dict(dark, unseen=False)), ic.NOTHING)
    check("  nor with somebody in, nor on a pass without a picture",
          (what({}, at(22), **dict(dark, status="occupied")),
           what({}, at(22), **dict(dark, status="unknown"))),
          (ic.NOTHING, ic.NOTHING))
    w, m = told({}, at(22), **dark)
    out = []
    for k in range(11, 500, 11):
        w, m = told(m, at(22, k), **dict(dark, empty=40.0 + k))
        out.append(w)
    check("  once to one emptiness", set(out), {ic.NOTHING})
    e, m = look(m, at(31), **dict(dark, status="occupied"))
    check("  people in, and gone again: once more",
          (e, told(m, at(32), **dark)[0]), (["people back"], "off"))
    m, out = {}, []
    for k in range(0, 60, 11):
        w, m = told(m, at(22, k), "failed", ic.SILENT, **dark)
        out.append(w)
    check("  a board that is silent is tried twice", out.count("off"), 2)
    m, given = {}, 0
    for k in range(14):                 # in and out of it all a Saturday
        w, m = told(m, at(8, 40 * k, 26), **dark)
        given += w == "off"
        _, m = look(m, at(8, 40 * k + 20, 26), **dict(dark, status="occupied"))
    check("  and never more than the day's limit", given, ic.DAILY)
    w, m = told({}, at(22), **dict(dark, ac="off", quiet=True))
    check("a room where a camera reads one AC off and others are unseen: off "
          "for those", w, "off")
    check("where the camera does see one running, the usual rules",
          (what({}, at(22), unseen=True, empty=60.0),
           what({}, at(15), unseen=True, empty=60.0, office=True)),
          ("off", "26"))
    r = empty_since(room(ac="hidden", channels=[3]), at(21), at(21, 50),
                    ac=None)
    f = ic.facts(r, at(21, 50), None, dict(SPOT, unseen=True, units=0))
    check("from the loop's own room", (f["unseen"], round(f["empty"]),
                                       what_of(f, at(21, 50))),
          (True, 50, "off"))
    check("  and what Slack would hear", ic.brief(
        r, at(21, 50), "off", "sent", "sent").split(DOT)[1],
        "nobody in, AC told OFF (no camera reads it)")


def limits():
    print("-- the day's limit")
    m, said, given = {}, [], []
    for k in range(9):                  # nine emptinesses in one office day
        t = at(10, 50 + 60 * k)
        w, _, events, m = ic.decide(seen(office=t < at(20)), m, t)
        said += [e["event"] for e in events if e["event"] == "limit"]
        if w != ic.NOTHING:
            given.append(w)
            m = ic.told(m, w, "sent", "sent", t)
        _, m = look(m, t + timedelta(minutes=5), status="occupied")
    check("six 26s in a day, and said once that it is enough",
          (given, said), (["26"] * 6, ["limit"]))
    w, m = told(m, at(20, 40))
    check("  the evening's off still goes", w, "off")
    for k in (11, 22, 33):
        w, m = told(m, at(20, 40 + k))
    check("  and its second try, the eighth", (w, m["today"]), ("off", 8))
    _, m = look(m, at(21, 20), status="occupied")
    e, m = look(m, at(22, 10))
    check("  a ninth never", (e, look(m, at(22, 20))[0]), (["limit"], []))
    check("a new day counts afresh", told(m, at(24, 30))[0], "off")


def anything():
    print("-- months of anything at all: the rules hold whatever the cameras "
          "say")
    rnd = random.Random(22)
    m, t, last = {}, at(0), None
    mine, went_off, hand, today = [], False, False, {}
    broken, count, heard = set(), {"26": 0, "off": 0}, set()
    for _ in range(30000):
        t += timedelta(minutes=rnd.choice((5, 11, 11, 11, 20, 90)))
        s = seen(status=rnd.choices(("empty", "occupied", "unknown"),
                                    (92, 2, 6))[0],
                 ac=rnd.choices(("on", "off", None), (80, 6, 14))[0],
                 both=rnd.uniform(0, 300), office=10 <= t.hour < 20,
                 all_on=rnd.random() < 0.8,
                 never="x" if rnd.random() < 0.02 else None)
        s["quiet"] = s["ac"] == "off" or (s["ac"] is None
                                          and rnd.random() < 0.1)
        # its memory goes through the file on every pass, as over a restart
        w, _, events, m = ic.decide(s, json.loads(json.dumps(m)), t)
        heard |= {e["event"] for e in events}
        # the same emptiness, kept by the test itself
        if not s["never"] and s["status"] != "unknown":
            if s["status"] == "occupied" or (
                    last and t - last > timedelta(minutes=ic.LOST)):
                mine, went_off, hand = [], False, False
            last = t
            if s["status"] == "empty" and mine:
                hand = hand or (went_off and s["ac"] == "on")
                went_off = went_off or s["quiet"]
        if w == ic.NOTHING:
            continue
        day = t.strftime("%Y-%m-%d")
        today[day] = today.get(day, 0) + 1
        for wrong, name in (
                (s["never"], "a room that is never told"),
                (s["status"] != "empty", "not seen empty"),
                (s["ac"] != "on", "its AC not seen running"),
                (not s["both"] > s["wait"], "before its limit"),
                (w != ("26" if s["office"] else "off"), "the other command"),
                (w == "26" and not s["all_on"], "26 with one AC off"),
                (hand, "after a person's hand"),
                (mine.count(w) >= ic.TRIES, "a third try"),
                (w == "26" and "off" in mine, "26 after an off"),
                (today[day] > ic.DAILY, "over the day's limit")):
            if wrong:
                broken.add(name)
        mine.append(w)
        count[w] += 1
        how = rnd.choices(("sent", "failed"), (3, 1))[0]
        m = ic.told(m, w, how, "sent" if how == "sent" else ic.SILENT, t)
    check("no command that a rule forbids, in 30,000 passes", broken, set())
    check("  and every kind of thing happened in them",
          (min(count.values()) > 200, heard),
          (True, {"seen off", "on again", "people back", "lost sight",
                  "stopped", "limit"}))


# ------------------------------------------------------------- made-up boards

class Board:
    """A board on 127.0.0.1, answering as ir_blaster_5.ino does, or with
    five=False as ir_blaster.ino. heard: what its LEDs sent."""

    def __init__(self, name, five=True, learned=("off", "26"), slow=0.0,
                 page=None):
        self.name, self.five, self.slow, self.page = name, five, slow, page
        self.learned = {o: list(learned) for o in
                        (range(1, 6) if five else [0])}
        self.asked, self.heard = [], []
        board = self

        class Handler(BaseHTTPRequestHandler):
            def do_GET(self):
                u = urlsplit(self.path)
                q = dict(parse_qsl(u.query))
                board.asked.append((u.path, q))
                time.sleep(board.slow)
                code, d = board.answer(u.path, q)
                try:
                    self.send_response(code)
                    self.end_headers()
                    self.wfile.write(d if isinstance(d, bytes)
                                     else json.dumps(d).encode())
                except OSError:
                    pass                    # the other side has hung up

            def log_message(self, *a):
                pass
        self.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.server.daemon_threads = True
        self.address = "127.0.0.1:%d" % self.server.server_port
        threading.Thread(target=self.server.serve_forever,
                         daemon=True).start()

    def answer(self, path, q):
        if self.page:
            return 200, self.page
        if path == "/state":
            one = [{"learned": self.learned[o], "last": "", "ago_s": None}
                   for o in self.learned]
            if not self.five:
                return 200, dict(one[0], room=self.name)
            return 200, {"room": self.name, "outputs": [
                dict(d, out=o) for o, d in zip(self.learned, one)]}
        if path != "/send":
            return 404, {}
        if q.get("key") != KEY:
            return 403, {"ok": False, "say": "key ghalat"}
        out = int(q.get("out") or 0) if self.five else 0
        if out not in self.learned:
            return 400, {"ok": False, "say": "out 1 se 5 tak"}
        if q.get("c") not in self.learned[out]:
            return 404, {"ok": False, "say": "ye abhi seekha nahi"}
        self.heard.append((out, q["c"]))
        return 200, {"ok": True, "say": "bhej diya"}


def nobody():
    """An address on this machine that nothing answers at."""
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return "127.0.0.1:%d" % s.getsockname()[1]


class Place:
    """A made-up building: rooms.yaml, ir_rooms.yaml and the ir/ folder."""

    def __init__(self, boards, rooms, **more):
        self.folder = tempfile.mkdtemp(dir=SCRATCH)
        self.config = os.path.join(self.folder, "rooms.yaml")
        self.path = os.path.join(self.folder, "ir_rooms.yaml")
        self.log = os.path.join(self.folder, "ir")
        entries = [dict({"name": r, "ac": "visible", "zone": "Offices",
                         "empty_after_minutes": 45}, **more.get(r, {}))
                   for r in rooms]
        self.eyes = {r: {"units": len(o) if isinstance(o, list) else 1,
                         "hidden": False} for r, o in rooms.items()}
        with open(self.config, "w", encoding="utf-8") as fh:
            json.dump({"rooms": entries}, fh)          # JSON is YAML too
        with open(self.path, "w", encoding="utf-8") as fh:
            json.dump({"boards": boards, "rooms": rooms}, fh)

    def step(self, live=True, key=KEY, timeout=3.0):
        return ic.Step(self.config, self.path, self.log, live, key, timeout,
                       self.eyes)

    def rows(self):
        out = []
        for f in sorted(os.listdir(self.log)):
            if f.endswith(".csv"):
                with open(os.path.join(self.log, f), encoding="utf-8") as fh:
                    out += list(csv.DictReader(fh))
        return out

    def everything(self):
        """All that was ever written there but the file with the addresses."""
        out = ""
        for f in os.listdir(self.log):
            with open(os.path.join(self.log, f), encoding="utf-8") as fh:
                out += fh.read()
        return out


def one(name="Blue Room", now=at(22), ac="on", units=1):
    return empty_since(room(name=name), now - timedelta(hours=1), now, ac,
                       units)


def quietly(work):
    """(what it returned, what it printed)."""
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        got = work()
    return got, out.getvalue()


def boards():
    print("-- the boards")
    five, single = Board("Blue corridor"), Board("Green Room", five=False)
    p = Place({"Blue corridor": five.address, "Green Room": single.address},
              {"Blue Room": [{"board": "Blue corridor", "out": 1}],
               "Blue Hall": [{"board": "Blue corridor", "out": 2},
                             {"board": "Blue corridor", "out": 3}],
               "Green Room": {"board": "Green Room"}})
    step = quietly(p.step)[0]
    lines = step([one(), one("Blue Hall", units=2), one("Green Room"),
                  one("Somebody else's room")], at(22))
    check("each room's own outputs send, and nobody else's",
          (sorted(five.heard), single.heard),
          ([(1, "off"), (2, "off"), (3, "off")], [(0, "off")]))
    check("the board is asked its name first, and gets no key for that",
          (five.asked[0], single.asked[0]), (("/state", {}), ("/state", {})))
    check("  then /send, with out only where the board has outputs",
          ([q for path, q in five.asked if path == "/send"][0],
           [q for path, q in single.asked if path == "/send"]),
          ({"c": "off", "key": KEY, "out": "1"}, [{"c": "off", "key": KEY}]))
    check("one line for Slack each: the room, what, how long, since when",
          lines.split("\n")[0], ":satellite_antenna: *Blue Room*%snobody in, "
          "AC told OFF%s1h (since 21:00)" % (DOT, DOT))
    check("  and none longer than a line", len(lines.split("\n")), 3)

    def told_how(place, room_, live=True, key=KEY, timeout=3.0, now=at(22)):
        s = quietly(lambda: place.step(live, key, timeout))[0]
        return s([room_], now), s

    print("-- a board that fails")
    began = time.time()
    dead = {"Board %d" % n: nobody() for n in range(4)}
    good = Board("Blue corridor")
    rooms_ = {"Room %d" % n: {"board": "Board %d" % n} for n in range(4)}
    rooms_["Blue Room"] = {"board": "Blue corridor", "out": 5}
    p = Place(dict(dead, **{"Blue corridor": good.address}), rooms_)
    s = quietly(lambda: p.step(timeout=0.4))[0]
    lines = s([one(r) for r in rooms_], at(22))
    check("four dead boards hold the pass up for a moment, not for ever",
          time.time() - began < 4.0)
    check("  the board that works is still told", good.heard, [(5, "off")])
    check("  and the dead ones are said so", lines.count(
        "AC ON, nobody in, OFF not sent: board not answering"), 4)
    check("  not sent is written down as not sent", sorted(
        {(r["event"], r["said"]) for r in p.rows()}),
        [("not sent", "board not answering"), ("sent", "sent")])

    slow = Board("Slow", slow=1.5)
    p = Place({"Slow": slow.address}, {
        "Blue Room": {"board": "Slow", "out": 1},
        "Blue Hall": {"board": "Slow", "out": 2}})
    s = quietly(lambda: p.step(timeout=0.3))[0]
    began = time.time()
    lines = s([one(), one("Blue Hall")], at(22))
    check("a board too slow: not waited for, and asked once, not once a room",
          (time.time() - began < 1.5, len(slow.asked),
           lines.count("board not answering")), (True, 1, 2))

    b = Board("Blue corridor")
    p = Place({"Blue corridor": b.address},
              {"Blue Room": {"board": "Blue corridor", "out": 1}})
    line, _ = told_how(p, one(), key="another-key-99")
    check("a board that refuses the key: said, and no AC hears anything",
          ("OFF not sent: board refused the key" in line, b.heard),
          (True, []))
    asked = len(b.asked)
    p = Place({"Blue corridor": b.address},
              {"Blue Room": {"board": "Blue corridor", "out": 1}})
    line, _ = told_how(p, one(), key="")
    check("no key in .env: said, and the board is not even asked",
          ("IR_KEY is not in .env" in line, len(b.asked) - asked), (True, 0))

    b = Board("Blue corridor", learned=("26",))
    p = Place({"Blue corridor": b.address},
              {"Blue Room": {"board": "Blue corridor", "out": 1}})
    line, _ = told_how(p, one())
    check("a code it never learnt: said, not sent",
          ("OFF not sent: OFF not learnt yet" in line,
           [path for path, _ in b.asked]), (True, ["/state"]))

    half = Board("Blue corridor")
    half.learned[3] = []
    p = Place({"Blue corridor": half.address}, {"Blue Hall": [
        {"board": "Blue corridor", "out": 2},
        {"board": "Blue corridor", "out": 3}]})
    line, s = told_how(p, one("Blue Hall", units=2))
    check("one output of two did not take it: the room is not called told",
          (half.heard, s.memory["Blue Hall"]["told"][0]["how"]),
          ([(2, "off")], "failed"))

    moved = Board("Another room's board")
    p = Place({"Blue corridor": moved.address},
              {"Blue Room": {"board": "Blue corridor", "out": 1}})
    line, _ = told_how(p, one())
    check("another board has got its address: nothing is sent, no key leaves",
          ("calls itself" in line, moved.heard, moved.asked),
          (True, [], [("/state", {})]))
    odd = []
    for page in (b"<html>a printer</html>", b'["list"]', b'{"room": 5}',
                 b'{"room": "Blue corridor", "outputs": "x"}', b"\xff\xfe"):
        other = Board("Blue corridor", page=page)
        p = Place({"Blue corridor": other.address},
                  {"Blue Room": {"board": "Blue corridor", "out": 1}})
        line, _ = told_how(p, one())
        if "OFF not sent" not in line or [q for _, q in other.asked if q]:
            odd.append(page)
    check("something else at its address, whatever it answers: said, never "
          "raised, and no key goes out", odd, [])
    b = Board("Blue corridor")
    p = Place({"Blue corridor": b.address},
              {"Blue Room": {"board": "Blue corridor"}})
    line, _ = told_how(p, one())
    check("a five-output board with no out: given: asked for, never guessed",
          ("which output?" in line, b.heard), (True, []))
    p = Place({"Green Room": Board("Green Room", five=False).address},
              {"Green Room": {"board": "Green Room", "out": 2}})
    check("an output a one-AC board does not have",
          "no output 2" in told_how(p, one("Green Room"))[0])


def dry_run():
    print("-- the dry run is the default")
    got = []
    for v in (None, "", "0", "true", "yes", "2", " 1 ", "1"):
        os.environ.pop("IR_LIVE", None)
        if v is not None:
            os.environ["IR_LIVE"] = v
        got.append(ic.is_live())
    os.environ.pop("IR_LIVE", None)
    check("only IR_LIVE=1 is live", got, [False] * 6 + [True, True])
    b = Board("Blue corridor")
    p = Place({"Blue corridor": b.address},
              {"Blue Room": {"board": "Blue corridor", "out": 1}})
    s, printed = quietly(lambda: ic.Step(p.config, p.path, p.log, key=KEY,
                                         eyes=p.eyes))
    check("with nothing in .env it is dry, and says so at the start",
          (s.live, "dry run, nothing is sent" in printed), (False, True))
    r = one(now=at(20, 50))
    line = s([r], at(20, 50))
    check("it says what it would have done", line, ":memo: *Blue Room*%sdry "
          "run: would tell its AC OFF%s1h (since 19:50)" % (DOT, DOT))
    out = []
    for k in range(11, 144, 11):
        r.observe(0, 1, at(20, 50 + k), "on")
        out.append(s([r], at(20, 50 + k)))
    r.observe(0, 1, at(23, 19), "off")      # believed at the second look
    r.observe(0, 1, at(23, 24), "off")
    r.ac_units_on = 0
    out.append(s([r], at(23, 24)))
    check("  once: an AC that was never told cannot disobey",
          set(out), {""})
    check("  and no board hears a word of it", b.asked, [])
    rows = p.rows()
    check("the log has how long it really ran on, with nobody told: the "
          "measure of what a live off would save",
          [(x["event"], x["mode"], x["command"], x["ran_min"], x["off_min"])
           for x in rows],
          [("would send", "dry", "off", "", ""),
           ("seen off", "dry", "off", "154", "")])
    s2 = quietly(p.step)[0]
    before = dict(s2.memory)
    r = one(now=at(23, 30))
    check("going live starts afresh: what a dry run said was never sent",
          (s2.live, before, "AC told OFF" in s2([r], at(23, 30)), b.heard),
          (True, {}, True, [(1, "off")]))


def whole_day():
    print("-- a whole day, with an AC that obeys")
    b = Board("Blue corridor")
    p = Place({"Blue corridor": b.address},
              {"Blue Room": {"board": "Blue corridor", "out": 4}})
    s = quietly(p.step)[0]
    r, running, lines = room(), True, []
    t = at(13)
    while t < at(34, 40):                       # a pass every eleven minutes
        hand = at(31, 30)                       # 07:30: somebody's hand
        if t - timedelta(minutes=11) < hand <= t:
            running = True
        people = 2 if t <= at(14) or t >= at(34, 20) else 0
        r.observe(people, 1, t, "on" if running else "off")
        r.ac_units_on = int(running)
        before = len(b.heard)
        said = s([r], t)
        if said:
            lines.append((t.strftime("%a %H:%M"), said.split(DOT)[1]))
        if len(b.heard) > before and b.heard[-1][1] == "off":
            running = False
        if t.hour == 23 and t.minute < 11:      # the loop is restarted
            s = quietly(p.step)[0]
        t += timedelta(minutes=11)
    check("26 after its limit in the day, off when the office closes, and "
          "nothing after a person's hand in the morning",
          lines, [("Tue 15:01", "nobody in, AC told 26 C"),
                  ("Tue 20:09", "nobody in, AC told OFF")])
    check("  the board heard those two and no more", b.heard,
          [(4, "26"), (4, "off")])
    check("the log: the off's minutes, up to the last look that saw it off",
          [(x["time"][11:16], x["event"], x["command"], x["ran_min"],
            x["off_min"]) for x in p.rows()],
          [("15:01", "sent", "26", "", ""), ("20:09", "sent", "off", "", ""),
           ("20:31", "seen off", "off", "0", ""),
           ("07:31", "on again", "off", "", "671"),
           ("10:27", "people back", "off", "", "")])
    row = p.rows()[1]
    check("  a row names the board and what the camera read",
          (row["boards"], row["mode"], row["ac"], row["units_on"],
           row["empty_min"]), ("Blue corridor 4", "live", "on", "1", "363"))

    print("-- and one that does not")
    b = Board("Blue corridor")
    p = Place({"Blue corridor": b.address},
              {"Blue Room": {"board": "Blue corridor", "out": 1}})
    s = quietly(p.step)[0]
    r = one(now=at(20, 50))
    lines = [s([r], at(20, 50))]
    for k in range(11, 200, 11):
        r.observe(0, 1, at(20, 50 + k), "on")
        lines.append(s([r], at(20, 50 + k)))
    check("told, told again, then said that a person has to", [
        x for x in lines if x],
        [":satellite_antenna: *Blue Room*%snobody in, AC told OFF%s1h (since "
         "19:50)" % (DOT, DOT),
         ":satellite_antenna: *Blue Room*%sAC still ON, told OFF again%s1h "
         "33m (since 19:50)" % (DOT, DOT),
         ":warning: *Blue Room*%sAC ON, nobody in%s2 tries, it did not obey"
         "%sswitch it off by hand" % (DOT, DOT, DOT)])
    r.observe(3, 1, at(33, 30), "on")
    s([r], at(33, 30))
    check("  the log has them, and nothing saved is claimed",
          [(x["event"], x["off_min"]) for x in p.rows()],
          [("sent", ""), ("sent again", ""), ("stopped", ""),
           ("lost sight", "")])


def the_file():
    print("-- ir_rooms.yaml")
    here = os.path.dirname(os.path.abspath(__file__))
    a = {"board": "Blue corridor", "out": 1}
    p = Place({"Blue corridor": "http://192.0.2.11/", "Old": "192.0.2.12",
               "Copy": "192.0.2.12", "Nowhere": ""},
              {"Blue Room": a, "Racks": {"board": "Blue corridor", "out": 2},
               "UPS": {"board": "Blue corridor", "out": 3},
               "Stairs": {"board": "Blue corridor", "out": 4},
               "Dark": {"board": "Blue corridor", "out": 5},
               "Hall": [a, {"board": "Blue corridor", "out": 7}],
               "Lost": {"board": "Nowhere"}, "Typo": {"board": "Bleu"},
               "Same": {"board": "Copy"}, "Six": {"board": "Blue corridor",
                                                  "out": 6}},
              Racks={"zone": "Server rooms"}, UPS={"alert": "never"},
              Stairs={"empty_after_minutes": None})
    p.eyes["Dark"]["units"] = 0
    p.eyes["Hall"]["units"] = 1
    dark = Place({"B": "192.0.2.1"}, {
        "Dark": {"unseen": True, "outs": {"board": "B", "out": 5}},
        "Two": {"unseen": True, "outs": [{"board": "B", "out": 1},
                                         {"board": "B", "out": 2}]},
        "Racks": {"unseen": True, "outs": {"board": "B", "out": 3}},
        "Said": {"unseen": "yes", "outs": {"board": "B", "out": 4}}},
        Racks={"zone": "Server rooms"})
    for r in dark.eyes.values():
        r["units"] = 0
    plan, _, problems = ic.load_plan(dark.path, dark.config, dark.eyes)
    check("unseen: true lets in a room no camera reads, with as many outputs "
          "as it has ACs; never a server room, never by any other word",
          ({r: (s["unseen"], len(s["outs"])) for r, s in plan.items()},
           sorted(x.split(":")[0] for x in problems)),
          ({"Dark": (True, 1), "Two": (True, 2)}, ["Racks", "Said"]))
    plan, bs, problems = ic.load_plan(p.path, p.config, p.eyes)
    said = {x.split(":")[0]: x for x in problems}
    check("a room with anything wrong gets no board at all", plan, {})
    check("  an output given to two rooms serves neither",
          "given out twice" in said["Blue Room"])
    check("  a server room and alert: never are refused",
          ["cooled on purpose" in said[r] for r in ("Racks", "UPS")],
          [True, True])
    check("  no limit; no camera sees its AC; more outputs than ACs seen",
          ("empty_after" in said["Stairs"], "no camera" in said["Dark"],
           "can see 1 AC running" in said["Hall"]), (True, True, True))
    check("  no address, no such board, two boards at one address, output 6",
          ("no address" in said["Lost"], "no address" in said["Typo"],
           "two boards" in said["Same"], "1 to 5" in said["Six"]),
          (True, True, True, True))
    check("  http:// before an address does no harm",
          bs["Blue corridor"], "192.0.2.11")
    ok = Place({"B": "192.0.2.1"}, {"Blue Room": {"board": "B", "out": 1},
                                    "Blue Hall": {"board": "B", "out": 1}})
    os.remove(ok.path)
    s, printed = quietly(ok.step)
    check("no file: the step does nothing, says nothing, costs nothing",
          (s([one()], at(22)), printed, os.path.exists(ok.log)),
          ("", "", False))
    with open(ok.path, "w", encoding="utf-8") as fh:
        fh.write("boards:\n  B: 192.0.2.1\nrooms:\n  - {board: B\n")
    s, printed = quietly(ok.step)
    check("a file that is not YAML: said with its line, never raised",
          (s([one()], at(22)), "cannot be read near line" in printed),
          ("", True))
    odd = []
    for text in ("rooms: [1, 2]", "boards: 5", "rooms: {Blue Room: [1]}",
                 "boards: {B: {ip: 192.0.2.1}}", "just words"):
        with open(ok.path, "w", encoding="utf-8") as fh:
            fh.write(text)
        s, printed = quietly(ok.step)
        if s.plan or "cannot be read" not in printed:
            odd.append(text)
    check("a file of another shape: the same", odd, [])

    example = ic._yaml(os.path.join(here, "ir_rooms.example.yaml"))
    fits = Place(example["boards"], example["rooms"])
    plan, _, problems = ic.load_plan(os.path.join(
        here, "ir_rooms.example.yaml"), fits.config, fits.eyes)
    check("the example is a file that works", (len(plan), problems, [
        r for r, s in plan.items() if s["unseen"]]), (4, [], ["Grey Room"]))
    real = {r["name"] for r in ic._yaml(ic.CONFIG)["rooms"]}
    check("  and is made up: no room of ours, only addresses kept for "
          "examples (192.0.2.x)", (real & set(example["rooms"]), [
              x for x in example["boards"].values()
              if not x.startswith("192.0.2.")]), (set(), []))

    with open(os.path.join(here, "overview.py"), encoding="utf-8") as fh:
        check("a server room is what the pages call one",
              "SERVER_ZONES = {%s}" % ", ".join(
                  '"%s"' % z for z in sorted(ic.SERVER_ZONES)) in fh.read())
    never = {r["name"] for r in ic._yaml(ic.CONFIG)["rooms"]
             if r.get("alert") == "never" or r.get("zone") in ic.SERVER_ZONES}
    may = dict(ic.candidates())
    check("the building as it is: rooms where a board could act are found, "
          "none of them a server room", (len(may) > 0, never & set(may)),
          (True, set()))
    dim = dict(ic.candidates(unseen=True))
    check("  and those with an AC no camera reads, apart",
          (len(dim) > len(may), never & set(dim), set(dim) & set(may)),
          (True, set(), set()))
    units = {"rooms": {"R": {"unseen_units": 1, "channel": 1, "units": [
        {"label": "its display"}, {"label": "its flap"},
        {"label": "its flap", "light": {"led_roi": [1, 2, 3, 4]}},
        {"label": "its display", "unread": True},
        {"label": "its display", "needs_light": True}]}}}
    path = os.path.join(ok.folder, "ac_units.yaml")
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(units, fh)
    check("an AC counts only if a camera can read it RUNNING: a display, or a "
          "flap with its light", ic.read_eyes(path),
          {"R": {"units": 2, "hidden": True}})


def memory_and_key():
    print("-- the memory, and what must never raise")
    b = Board("Blue corridor")
    p = Place({"Blue corridor": b.address},
              {"Blue Room": {"board": "Blue corridor", "out": 1}})
    s = quietly(p.step)[0]
    s([one(now=at(20, 50))], at(20, 50))
    r = one(now=at(21, 1), ac="off")
    s([r], at(21, 1))
    s = quietly(p.step)[0]                       # the loop is restarted
    r = one(now=at(21, 30))
    check("a restart remembers: an AC switched on again by hand is still left "
          "alone", (s([r], at(21, 30)), b.heard,
                    s.memory["Blue Room"]["why"]),
          ("", [(1, "off")],
           "22 Dec 21:30, left alone: switched on again by hand"))
    with open(os.path.join(p.log, "memory.json"), "w") as fh:
        fh.write("{half a fi")
    s = quietly(p.step)[0]
    check("a memory that cannot be read is an empty one", s.memory, {})
    with open(os.path.join(p.log, "memory.json"), "w") as fh:
        json.dump({"live": True, "rooms": {"Blue Room": {"told": [5]}}}, fh)
    s = quietly(p.step)[0]
    got, printed = quietly(lambda: s([one()], at(22)))
    check("one of another shape: that room is skipped once, and said so",
          (got, printed, "AC told OFF" in s([one()], at(22))),
          ("", ">> AC remotes: Blue Room skipped once (TypeError)\n", True))
    s = quietly(p.step)[0]
    s.boards = None                              # anything at all going wrong
    s.memory = {}
    got, printed = quietly(lambda: s([one()], at(22)))
    check("whatever goes wrong inside, the loop hears one line of it",
          (got, printed.count("\n"), printed.startswith(">> AC remotes: ")),
          ("", 1, True))
    s = quietly(p.step)[0]
    s.folder = os.path.join(p.path, "not a folder")     # nowhere to write
    s.memory = {}
    got, printed = quietly(lambda: s([one()], at(22)))
    again, _ = quietly(lambda: s([one(now=at(22, 5))], at(22, 5)))
    check("nothing can be written down: still told once, not on every pass",
          ("AC told OFF" in got, again, "could not be written" in printed),
          (True, "", True))

    b = Board("Blue corridor")
    p = Place({"Blue corridor": b.address},
              {"Blue Room": {"board": "Blue corridor", "out": 1}})
    s = quietly(p.step)[0]
    os.makedirs(os.path.join(p.log, "2026-12-22.csv"))      # as if held open
    quietly(lambda: s([one(now=at(20, 50))], at(20, 50)))
    os.rmdir(os.path.join(p.log, "2026-12-22.csv"))
    s([one(now=at(21, 1), ac="off")], at(21, 1))
    check("a log held open elsewhere: its rows wait for the next pass",
          [x["event"] for x in p.rows()], ["sent", "seen off"])

    print("-- by hand")
    b = Board("Blue corridor")
    b.learned[1] = ["off"]
    gone = nobody()
    p = Place({"Blue corridor": b.address, "Gone": gone},
              {"Blue Room": {"board": "Blue corridor", "out": 1},
               "Green Room": {"board": "Gone"}})
    args = dict(path=p.path, config=p.config, folder=p.log, eyes=p.eyes)
    code, text = quietly(lambda: ic.check(key=KEY, timeout=0.6, **args))
    print("".join("     | %s\n" % x for x in text.splitlines()), end="")
    check("--check: who answers, takes the key, and has learnt what",
          (code, "DRY RUN" in text, "answers, and takes the key" in text,
           "Blue Room" in text and "still to learn: 26 C" in text,
           "!! board not answering" in text), (1, True, True, True, True))
    check("  and no AC hears anything of it", b.heard, [])
    code, text2 = quietly(lambda: ic.check(key="wrong-key-000", timeout=0.6,
                                           **args))
    check("  a wrong key shows", "REFUSES the key" in text2)
    b.learned[1] = ["off", "26"]
    fine = Place({"Blue corridor": b.address},
                 {"Blue Room": {"board": "Blue corridor", "out": 1}})
    check("  all well: 0", quietly(lambda: ic.check(
        fine.path, fine.config, fine.log, KEY, fine.eyes))[0], 0)
    os.remove(fine.path)
    code, text3 = quietly(lambda: ic.check(
        fine.path, fine.config, fine.log, KEY, fine.eyes))
    check("  no file yet: the rooms worth a board", (code, "1  Blue Room"
                                                     in text3), (1, True))
    odd = Place({"Blue corridor": b.address}, {
        "Blue Room": {"board": "Blue corridor"}})
    code, text7 = quietly(lambda: ic.check(odd.path, odd.config, odd.log, KEY,
                                           odd.eyes))
    check("  a five-output board with no out: given", (
        code, "!! Blue Room: out: is missing" in text7), (1, True))
    code, text4 = quietly(lambda: ic.by_hand("blue room", "26", key=KEY,
                                             now=at(12), **args))
    check("--send tells the AC at once, dry run or not", (code, b.heard),
          (0, [(1, "26")]))
    check("  and is written down as by hand",
          [(x["event"], x["mode"], x["command"]) for x in p.rows()],
          [("by hand", "hand", "26")])
    code, text5 = quietly(lambda: ic.by_hand("Green Room", "off", key=KEY,
                                             timeout=0.4, now=at(12), **args))
    check("  a board that is not there: 1, in words",
          (code, "NOT sent: board not answering" in text5), (1, True))
    code, text6 = quietly(lambda: ic.by_hand("Racks", "off", key=KEY, **args))
    check("  a room without a board: 1, and the ones that have one",
          (code, "Blue Room, Green Room" in text6), (1, True))

    print("-- the key")
    b = Board("Blue corridor")
    p2 = Place({"Blue corridor": b.address, "Gone": gone, "Bad": "a b/c"},
               {"Blue Room": {"board": "Blue corridor", "out": 1},
                "Green Room": {"board": "Gone"}, "Red Room": {"board": "Bad"}})

    def everything():
        s = p2.step(timeout=0.4)
        print(s([one(), one("Green Room"), one("Red Room")], at(22)))
        ic.check(p2.path, p2.config, p2.log, KEY, p2.eyes, 0.4)
        ic.by_hand("Red Room", "off", p2.path, p2.config, p2.log, KEY,
                   p2.eyes, 0.4)
    _, printed = quietly(everything)
    check("never printed, logged, remembered or sent to Slack",
          (KEY in printed + text + text4 + text5 + p.everything()
           + p2.everything(), b.heard), (False, [(1, "off")]))


def the_sketches():
    print("-- the sketches the boards run")
    here = os.path.dirname(os.path.abspath(__file__))

    def source(name):
        with open(os.path.join(here, "ir_blaster", name),
                  encoding="utf-8") as fh:
            return fh.read()
    both = [source("ir_blaster.ino"),
            source(os.path.join("ir_blaster_5", "ir_blaster_5.ino"))]
    check("both answer what this asks: /send and /state, c, key, learned",
          [all(x in s for x in ('server.on("/send"', 'server.on("/state"',
                                'server.arg("c")', 'server.arg("key")',
                                '\\"room\\":', '\\"learned\\":['))
           for s in both], [True, True])
    check("  and know every code it may send",
          [all('"%s"' % c in re.search(r"CODES\[\] = \{(.*?)\}", s).group(1)
               for c in ic.CODES) for s in both], [True, True])
    five = both[1]
    pins = re.search(r"OUT_PINS\[OUTS\] = \{(.*?)\}", five).group(1)
    pins = [x.strip() for x in pins.split(",")]
    check("the five outputs keep off the boot pins that must be HIGH, off "
          "GPIO16, and off the receiver's",
          (len(pins), len(set(pins)), set(pins) & {"D0", "D3", "D4", "D9",
                                                   "D10"},
           re.search(r"RECV_PIN = (\w+)", five).group(1) in pins),
          (5, 5, set(), False))
    check("  LED, name and pin are the same list",
          (re.findall(r"IRsend\((D\d)\)", five),
           re.findall(r'"(D\d)"', re.search(r"OUT_NAMES.*", five).group(0))),
          (pins, pins))
    check("each sketch in a folder of its own name: the IDE joins every .ino "
          "of one folder", [f for f in os.listdir(os.path.join(
              here, "ir_blaster")) if f.endswith(".ino")], ["ir_blaster.ino"])
    public = both + [source("secrets.example.h")]
    for name in ("ir_control.py", "ir_rooms.example.yaml",
                 os.path.join("docs", "ir_blaster.md")):
        with open(os.path.join(here, name), encoding="utf-8") as fh:
            public.append(fh.read())
    allowed = re.compile(r"^(192\.0\.2\.\d+|192\.168\.4\.1)$")
    check("no address of the office in any of these files (the repository is "
          "public)", sorted({a for s in public for a in re.findall(
              r"\b\d{1,3}(?:\.\d{1,3}){3}\b", s) if not allowed.match(a)}),
          [])


if __name__ == "__main__":
    try:
        rules()
        one_command()
        unseen()
        limits()
        anything()
        boards()
        dry_run()
        whole_day()
        the_file()
        memory_and_key()
        the_sketches()
    finally:
        shutil.rmtree(SCRATCH, ignore_errors=True)
    print()
    if FAILURES:
        print("%d FAILURE(S):" % len(FAILURES))
        for line in FAILURES:
            print("  %s" % line)
        sys.exit(1)
    print("all checks passed")
