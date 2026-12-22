"""Lights left on at night (lights.py) and its card (lights_view.py).

    python test_lights.py
"""
import json
import os
import sys
import tempfile
from datetime import datetime, timedelta, timezone

import lights_view as lv

HOSTED = "cv2" not in sys.modules       # before lights brings it in

import cv2                              # noqa: E402
import numpy as np                      # noqa: E402

import lights as li                     # noqa: E402

fails = []


def check(what, got, want=True):
    ok = got == want
    print("%s  %s%s" % ("ok  " if ok else "FAIL", what,
                        "" if ok else "  got %r, want %r" % (got, want)))
    if not ok:
        fails.append(what)


# ---------------------------------------------------------------- pictures
W, H = 160, 90
EVEN = np.ones((H, W), np.float32)
DOOR = np.tile(np.linspace(0.12, 1.0, W, dtype=np.float32), (H, 1))


def picture(fall=EVEN, bgr=(60, 110, 190), level=1.0):
    """A coloured room with the light falling so."""
    return np.clip(fall[..., None] * np.float32(bgr) * level, 0,
                   255).astype(np.uint8)


def grey(level=110):
    ramp = np.tile(np.linspace(20, level, W), (H, 1)).astype(np.uint8)
    return cv2.cvtColor(ramp, cv2.COLOR_GRAY2BGR)


print("-- one picture")
check("a lit room is lit", li.lit(picture()))
check("infrared, however bright, is not", li.lit(grey(220)), False)
check("near darkness in colour is not (Cyber Security Room)",
      (li.share(picture(bgr=(6, 4, 13))), li.lit(picture(bgr=(6, 4, 13)))),
      (0.0, False))
white = np.full((H, W, 3), 215, np.uint8)
white[:9, :70] = (60, 60, 190)
check("a white room with little colour in it is lit (141 Room 32)",
      (li.lit(white), round(li.share(white), 2)), (True, 0.04))
tint = np.full((H, W, 3), (52, 60, 56), np.uint8)
check("a dark room's tinted grey is not", li.lit(tint), False)

print("-- whose light it is")
own, door = li.grid(picture()), li.grid(picture(DOOR))
check("the same light, the camera's exposure changed: the same",
      li.same(li.grid(picture(level=0.7)), [own]))
moved = picture()
moved[20:80, 10:50] = 20
check("  a chair or a door moved: still the same",
      li.same(li.grid(moved), [own]))
check("light falling in from one side only is not the room's",
      (li.same(door, [own]), li.apart(door, own) > 2 * li.SAME),
      (False, True))
check("  any of the evening's pictures will do", li.same(door, [own, door]))


# ------------------------------------------------------------------ a night
CAM, CAM2 = ("nvr1", 5), ("nvr1", 6)
DAY = "2026-12-21"
LIT, DARK = (0.3, own), (0.0, li.grid(grey()))
GLOW = (0.3, door)
A = {"tariff_rs_per_kwh": 67, "peak_rs_per_kwh": 81, "peak_start": "18:30",
     "peak_end": "22:30"}


def frames(*spans):
    """[(from, to, (share, grid))] hours from noon, a frame each 10 min."""
    return [(float(m),) + what for a, b, what in spans
            for m in range(int(a * 60), int(b * 60), 10)]


def people(*spans, watched=(0, 24)):
    """1440 minutes from noon: how many were in, None unwatched."""
    out = [0 if watched[0] * 60 <= i < watched[1] * 60 else None
           for i in range(1440)]
    for a, b, n in spans:
        for i in range(int(a * 60), int(b * 60)):
            out[i] = n
    return out


ROOMS = {"Office": {"campus": "140-H", "on_purpose": False},
         "Reception": {"campus": "140-H", "on_purpose": True}}
WORK = (6.5, 8.5, 3)                    # three people in, 18:30 to 20:30


def one(cams, who, room="Office", by_day=None, stored=None, kw=None):
    data, learnt = li.judge(DAY, {room: cams}, by_day if by_day is not None
                            else {c: True for c in cams}, {room: who}, ROOMS,
                            dict(A, lights_kw=kw) if kw else A, stored)
    return (data["rooms"] or data["unjudged"])[0], data, learnt


print("-- a night")
r, data, learnt = one({CAM: frames((6.5, 19, LIT))}, people(WORK))
check("left on all night: lit 11 h, empty from 20:30",
      (r["lit_h"], r["empty_lit_h"], r["some_h"], r["judged"]),
      (11.0, 10.5, 0.0, 11.0))
check("  peak rate to 22:30, then off-peak, at the assumed 0.4 kW",
      (r["rs"], data["kw"]), (round(0.4 * (2 * 81 + 8.5 * 67), 1), 0.4))
check("  rooms.yaml may say the kW instead", one(
    {CAM: frames((6.5, 19, LIT))}, people(WORK), kw=0.8)[0]["rs"],
    round(0.8 * (2 * 81 + 8.5 * 67), 1))
r = one({CAM: frames((6.5, 10, LIT), (10, 19, DARK))}, people(WORK))[0]
check("switched off at 22:00: an hour and a half", r["empty_lit_h"], 1.5)
r = one({CAM: frames((6.5, 10, LIT), (10, 19, GLOW))}, people(WORK))[0]
check("own lights off, next door's through the glass: some light, no waste",
      (r["empty_lit_h"], r["some_h"], r["some_empty_h"], r["rs"]),
      (1.5, 9.0, 9.0, round(0.4 * 1.5 * 81, 1)))

print("-- who was in")
r = one({CAM: frames((6.5, 19, LIT))}, people(WORK, (12, 13, 1)))[0]
check("an hour with somebody in is not waste", r["empty_lit_h"], 9.5)
r = one({CAM: frames((6.5, 19, LIT))}, people(WORK, watched=(0, 11)))[0]
check("hours nobody can tell are not waste, and are said",
      (r["empty_lit_h"], r["unknown_h"], r["lit_h"]), (2.5, 8.0, 11.0))
r = one({CAM: frames((6.5, 19, LIT))}, None, stored={CAM: [own]})[0]
check("no history of the room at all: no waste",
      (r["lit_h"], r["empty_lit_h"], r["unknown_h"], r["rs"]),
      (11.0, 0.0, 11.0, 0.0))

print("-- cameras that cannot tell")
r, data, _ = one({CAM: frames((6.5, 19, DARK))}, people(WORK),
                 by_day={CAM: False})
check("never in colour, by day or by night: not judged, never dark",
      (data["judged"], data["unjudged"]),
      (0, [{"room": "Office", "campus": "140-H", "why": li.GREY}]))
r, data, _ = one({CAM: frames((6.5, 19, DARK))}, people(WORK))
check("  in colour by day: its grey night is a dark one",
      (data["judged"], data["unjudged"], r["lit_h"], r["judged"]),
      (1, [], 0.0, 11.0))
GL = next(iter(li.GLASS))
r, data, _ = one({GL: frames((6.5, 19, LIT))}, people(WORK))
check("a camera lit through the glass at all hours: not judged, and why",
      (data["judged"], data["unjudged"][0]["why"]), (0, li.GLASS[GL]))
r = one({GL: frames((6.5, 19, LIT)), CAM: frames((6.5, 19, DARK))},
        people(WORK))[0]
check("  the room's other camera speaks for it", (r["lit_h"], r["judged"]),
      (0.0, 11.0))
r = one({CAM: frames((9, 10, LIT), (12, 13, LIT))}, people())[0]
check("half hours without a picture are not judged",
      (r["judged"], r["lit_h"] + r["some_h"]), (2.0, 2.0))

print("-- the evening's light")
r, _, learnt = one({CAM: frames((6.5, 19, GLOW))}, people((6.5, 8.5, 1)))
check("one person in the half dark teaches nothing: some light, not counted",
      (r["lit_h"], r["some_h"], learnt), (0.0, 11.0, {}))
r = one({CAM: frames((6.5, 19, LIT))}, people(), stored={CAM: [own]})[0]
check("nobody worked tonight: an earlier evening's light is used",
      (r["lit_h"], r["empty_lit_h"]), (11.0, 11.0))
MY = next(iter(li.OWN))
r = one({MY: frames((6.5, 19, LIT))}, people())[0]
check("a camera looked at by eye is believed by its colour",
      r["empty_lit_h"], 11.0)
check("at most %d pictures of an evening are kept" % li.KEEP_REFS,
      len(li.evening(frames((6.5, 8.5, LIT)), people(WORK))), li.KEEP_REFS)

print("-- several cameras, one room")
r = one({CAM: frames((6.5, 19, DARK)), CAM2: frames((6.5, 19, LIT))},
        people(WORK))[0]
check("lit when any judged camera is", (r["lit_h"], r["empty_lit_h"]),
      (11.0, 10.5))
r = one({CAM: frames((6.5, 19, DARK)), CAM2: frames((6.5, 19, LIT))},
        people(WORK), by_day={CAM: False, CAM2: True})[0]
check("  and counted once", r["rs"], round(0.4 * (2 * 81 + 8.5 * 67), 1))
check("a half hour is lit by most of its pictures, not by one",
      (li._majority(["lit", "dark"]), li._majority(["lit", "lit", "dark"]),
       li._majority(["some", "lit", "dark"]), li._majority([])),
      ("dark", "lit", "some", None))

print("-- lit on purpose")
r, data, _ = one({CAM: frames((6.5, 19, LIT))}, people(WORK), "Reception")
check("a reception is apart: its hours, no rupees",
      (r["on_purpose"], r["empty_lit_h"], r["rs"]), (True, 10.5, 0.0))

print("-- from the kept pictures")
with tempfile.TemporaryDirectory() as tmp:
    keep, path, refs = (os.path.join(tmp, x) for x in (
        "keep", "lights.json", "refs.json"))
    names = {"A Room (1st)": {"campus": "141-C/D", "on_purpose": False,
                              "private": ""},
             "Gym": {"campus": "141-C/D", "on_purpose": False,
                     "private": "15:00,20:30"}}
    t, end = datetime(2026, 12, 21, 11), datetime(2026, 12, 22, 7)
    while t < end:
        d = os.path.join(keep, t.strftime("%Y-%m-%d"), t.strftime("%H%M"))
        os.makedirs(d)
        for n in names:
            cv2.imwrite(os.path.join(d, "%s__nvr1_ch%02d.jpg" % (
                li.slug(n), 5 if n[0] == "A" else 6)),
                picture() if t < datetime(2026, 12, 22, 1) else grey())
        t += timedelta(minutes=30)
    open(os.path.join(d, "Unknown_Room__nvr1_ch09.jpg"), "w").close()
    opened = []

    def spy(p):
        opened.append(p.replace("\\", "/"))
        return cv2.imread(p)

    night, by_day = li.look(DAY, names, keep, spy)
    gym = sorted(p.split("/")[-2] for p in opened if "Gym" in p)
    check("a room is never looked at in its private hours, nor just after",
          (gym[0], [h for h in gym if "1500" <= h < "2040"]), ("0000", []))
    check("  \"15:00,20:00\" covers 15:00 to 20:09, and a night window",
          [li.private("15:00,20:00", h) for h in (
              "1459", "1500", "1959", "2005", "2010")]
          + [li.private("22:00,06:00", h) for h in ("2300", "0559", "1200")],
          [False, True, True, True, False, True, True, False])
    check("a picture of no room we know is left alone",
          any("Unknown" in p for p in opened), False)
    check("  in colour by day: asked once", (by_day[CAM], sum(
        "/11" in p or "/12" in p or "/13" in p for p in opened)), (True, 2))
    who = {"A Room (1st)": people(WORK), "Gym": people()}
    data = li.run(DAY, keep, path, refs, who, names, A)
    with open(path, encoding="utf-8") as fh:
        kept = json.load(fh)
    check("the night is written whole", (kept == data, kept["day"],
                                         os.listdir(tmp).count("lights.json"),
                                         os.path.exists(path + ".tmp")),
          (True, DAY, 1, False))
    row = next(x for x in data["rooms"] if x["room"].startswith("A"))
    check("  lit from 20:00 to 01:00, empty from 20:30",
          (row["lit_h"], row["empty_lit_h"], row["campus"]),
          (5.0, 4.5, "141-C/D"))
    check("  and is due no more, until the next one is over", (
        li.due(datetime(2026, 12, 22, 7, 30), path),
        li.due(datetime(2026, 12, 23, 6, 30), path),
        li.due(datetime(2026, 12, 23, 7, 30), path),
        li.due(datetime(2026, 12, 22, 7, 30), path + "x")),
        (None, None, "2026-12-22", DAY))
    got = li.load_refs(refs)
    check("  the evening's light is remembered, as small greys",
          (list(got), got[CAM][0].shape, li.same(own, got[CAM])),
          ([CAM], (18, 32), True))
    li.save_refs({CAM: [door]}, "2026-12-20", refs)
    check("  an older night never replaces a newer evening's",
          li.same(own, li.load_refs(refs)[CAM]))
    check("a night without pictures writes nothing", (li.run(
        "2026-11-01", keep, os.path.join(tmp, "x.json"), refs, {}, names, A),
        os.path.exists(os.path.join(tmp, "x.json"))), (None, False))
PK = timezone(timedelta(hours=5))
check("the last night over: from 07:00 yesterday's", (
    li.last_night(datetime(2026, 12, 22, 7, 0, tzinfo=PK)),
    li.last_night(datetime(2026, 12, 22, 6, 59, tzinfo=PK))),
    ("2026-12-21", "2026-12-20"))


class Conn:
    def __init__(self):
        self.did = []

    def cursor(self):
        return self

    def execute(self, sql, args):
        self.did.append(args)

    def commit(self):
        self.did.append("commit")

    def close(self):
        pass


c = Conn()
li.publish(lambda: c, {"day": DAY, "rooms": []})
check("the hosted page's row is under the night's own day",
      (c.did[0][:2], c.did[1]), ((DAY, "_lights"), "commit"))

print("-- the card")


def room(name, campus, h, rs, on=False, some=0.0, lit=None):
    return {"room": name, "campus": campus, "lit_h": h if lit is None else lit,
            "empty_lit_h": h, "rs": rs, "some_h": some, "some_empty_h": some,
            "unknown_h": 0.0, "judged": 11.0, "on_purpose": on}


night = {"day": DAY, "kw": 0.4, "judged": 7, "rooms": [
    room("Store", "141-C/D", 2.0, 56.0),
    room("Big <b>Room", "140-H", 10.5, 295.4),
    room("Brief", "140-H", 0.5, 16.2),
    room("Glass Room", "140-H", 0.0, 0.0, some=8.0),
    room("Front Desk", "140-H", 7.0, 0.0, on=True),
    room("Quiet Lobby", "140-H", 0.0, 0.0, on=True)],
    "unjudged": [{"room": "Grey <i>Room", "campus": "140-H",
                  "why": li.GREY}]}
check("the hosted page needs no OpenCV for it", HOSTED)
for mode in ("light", "dark"):
    h = lv.card(mode, night, today="2026-12-22")
    check("%s: the headline, both campuses" % mode,
          "<b>2 rooms</b> lit with nobody in, about <b>Rs&nbsp;360</b> last "
          "night" in h)
    check("  worst first, with hours, campus and rupees that add up to it",
          (h.index("Big &lt;b&gt;Room") < h.index("Store"), "10.5 h" in h,
           "Rs&nbsp;300" in h and "Rs&nbsp;60" in h, "<i>141-C/D</i>" in h,
           "Brief" in h),
          (True, True, True, True, False))
    check("  on purpose, some light, not judged and the assumption are said",
          all(w in h for w in (
              "Lit on purpose, not counted: Front Desk.",
              "through the glass: Glass Room.",
              "1 room could not be judged: Grey &lt;i&gt;Room (its camera is",
              "The 0.4 kW a room is assumed")))
    check("  its tags close and names are escaped",
          (h.count("<div"), h.count("<span"), h.count("<style"),
           "<b>Room" in h or "<i>Room" in h),
          (h.count("</div>"), h.count("</span>"), h.count("</style>"), False))
    check("  dark mode is marked" if mode == "dark" else "  light mode is not",
          "ec ou lo dk" in h, mode == "dark")
h = lv.card("light", night, "141-C/D", "2026-12-22")
check("one campus: its rooms only, its name not repeated",
      ("<b>1 room</b> lit" in h, "Big" in h, "<i>141" in h, "Grey" in h),
      (True, False, False, False))
check("an older night is dated, not called last night",
      "on the night of Mon 21 Dec" in lv.card("light", night,
                                              today="2026-12-23"))
check("  one too old, an unknown campus or no night: no card",
      (lv.card("light", night, today="2026-12-28"),
       lv.card("light", night, "Other"), lv.card("light", None)),
      ("", "", ""))
none = dict(night, rooms=[room("Fine", "140-H", 0.0, 0.0)], unjudged=[])
check("nothing left on is said so", "No room was left lit with nobody in last "
      "night" in lv.card("light", none, today="2026-12-22"))

print()
print("%d failed" % len(fails) if fails else "all passed")
raise SystemExit(1 if fails else 0)
