"""When rooms and floors empty for the day (closing_time.py), and the blurred
picture of a room that has (closed_view.py).

    python test_closing_time.py
"""
import os
import tempfile
from datetime import datetime, timedelta
from types import SimpleNamespace as N

import chatbot
import closing_time as ct
from come_back import PKT

ok = bad = 0


def check(name, got, want):
    global ok, bad
    if got == want:
        ok += 1
        print("  ok   " + name)
    else:
        bad += 1
        print("  BAD  %s: got %r, want %r" % (name, got, want))


def day(*stays, people=3, unread=()):
    a = [0] * ct.TO
    for b, e in stays:
        a[b:e] = [people] * (e - b)
    for b, e in unread:
        a[b:e] = [None] * (e - b)
    return a


print("one evening")
H = 60
check("the end of the last stay", ct.of_day(day((10 * H, 18 * H + 40))),
      18 * H + 40)
check("dinner, then back: the later one", ct.of_day(day(
    (10 * H, 19 * H), (20 * H, 23 * H))), 23 * H)
check("two hours empty is the end, whoever comes at midnight", ct.of_day(day(
    (10 * H, 19 * H), (24 * H, 25 * H))), 19 * H)
check("somebody passing is not back", ct.of_day(day(
    (10 * H, 19 * H), (20 * H, 20 * H + 12))), 19 * H)
check("empty all afternoon", ct.of_day(day((10 * H, 13 * H))), ct.FROM)
check("never empty", ct.of_day(day((10 * H, ct.TO))), ct.TO)
check("an evening not watched is not known", ct.of_day(day(
    (10 * H, 18 * H), unread=((19 * H, 22 * H),))), None)
check("a day cut short is not known", ct.of_day([3] * (20 * H)), None)
check("rooms as one", ct.together([[1, None, None], [2, 1, None]]),
      [3, 1, None])

print("four weeks")
ends = [18 * H + 40 + m for m in (0, 5, -5, 10, -10, 0, 15, -15, 0, 60)]
u = ct.usual(ends)
check("the middle evening", u["mid"], 18 * H + 40)
check("by then on eight of ten", 18 * H + 50 <= u["by"] <= 18 * H + 56, True)
check("a steady room", ct.steady(u), True)
check("seven evenings are too few", ct.usual(ends[:7] + [None] * 9), None)
check("evenings far apart: no usual time", ct.steady(ct.usual(
    [18 * H, 23 * H] * 5)), False)
check("tried on the evenings after", ct.tried([[1140] * 12, [None] * 12]),
      [1.0, 4])
check("words", ct.words(u).startswith("about 18:40, by 18:5"), True)
check("words, empty by day", ct.words(ct.usual([ct.FROM] * 9)), "before 16:00")
check("words, half the evenings by day", ct.words(ct.usual(
    [ct.FROM] * 6 + [20 * H] * 4)),
    "before 16:00 on half the evenings, by 20:00 on 8 of 10")
check("words, some nights never", ct.words(ct.usual(
    [23 * H] * 6 + [ct.TO] * 4)), "about 23:00, some nights not at all")

ROOMS = {
    "HR Room": {"campus": "140-H", "floor": "Ground floor", "rank": (0, 1),
                "dept": "HR", "ac": True},
    "Creative Room": {"campus": "140-H", "floor": "Ground floor",
                      "rank": (0, 1), "dept": "Creative", "ac": True},
    "Annex": {"campus": "140-H", "floor": "Ground floor", "rank": (0, 1),
              "dept": "Creative", "ac": True},
    "Hall": {"campus": "140-H", "floor": "Ground floor", "rank": (0, 1),
             "dept": "", "ac": False}}
DAYS = [{"HR Room": day((10 * H, 18 * H + 40), people=4),
         "Creative Room": day((10 * H, 22 * H), people=9),
         "Annex": day((10 * H, 20 * H), people=2),
         "Hall": day((10 * H, 17 * H), people=5)} for _ in range(12)]
got = ct.learn(DAYS, ROOMS)["140-H"]
check("each room with an AC", sorted(got["rooms"]),
      ["Annex", "Creative Room", "HR Room"])
check("the room's own time", got["rooms"]["HR Room"]["mid"], 18 * H + 40)
check("its team, where the name does not say",
      (got["rooms"]["HR Room"]["dept"], got["rooms"]["Annex"]["dept"]),
      ("", "Creative"))
check("a department of two rooms empties with the last",
      [(d["name"], d["rooms"], d["mid"]) for d in got["depts"]],
      [("Creative", 2, 22 * H)])
check("the floor: half gone, a quarter left, the hall counted too",
      got["floors"], [{"name": "Ground floor", "half": 20 * H,
                       "quarter": 22 * H}])
check("a floor of few people says nothing", ct.floor_usual(
    [{"a": ct.halves(day((10 * H, 18 * H), people=2))}] * 12, ["a"]), None)
table = {"day": "2026-12-22", "closing": {"140-H": got}}
check("a table of today", ct.of(table, "140-H", "2026-12-23"), got)
check("an old one says nothing", ct.of(table, "140-H", "2027-01-20"), None)
check("another campus, or no table", (ct.of(table, "X", "2026-12-23"),
                                      ct.of(None, "140-H", "2026-12-23")),
      (None, None))

print("this evening")


def at(d, h, m=0):
    return datetime(2026, 12, d, h, m, tzinfo=PKT)


check("by day there is none", ct.evening(at(22, 11)), (None, 0))
check("evening", ct.evening(at(22, 20, 5)), ("2026-12-22", 20 * H + 5))
check("after midnight it is still yesterday's", ct.evening(at(23, 1)),
      ("2026-12-22", 25 * H))
check("not on a Saturday", ct.evening(at(26, 20)), (None, 0))
check("Friday's night runs into Saturday", ct.evening(at(26, 2))[0],
      "2026-12-25")
check("a minute of it", ct.minute_of(at(23, 0, 30), "2026-12-22"), 24 * H + 30)
r = got["rooms"]["HR Room"]
check("in use", ct.tonight(r, "occupied", None, 18 * H), ("in", "in use now"))
check("in use, past its time", ct.tonight(r, "occupied", None, 20 * H)[0],
      "late")
check("empty", ct.tonight(r, "empty", 18 * H + 35, 20 * H),
      ("gone", "empty since 18:35"))
check("not read, or by day: nothing said",
      (ct.tonight(r, "unknown", None, 20 * H)[0],
       ct.tonight(r, "empty", None, 0)[0]), ("none", "none"))
live = {"HR Room": ("empty", 18 * H + 35), "Annex": ("empty", 18 * H),
        "Creative Room": ("occupied", None)}
page = ct.card("light", got, "140-H", live, 19 * H,
               {"HR Room": ("QUJD", "18:52")})
check("how many are empty", "Empty now: <b>2 of 3</b>" in page, True)
check("the picture is there, and said to be blurred",
      ("base64,QUJD" in page, "at 18:52, blurred" in page), (True, True))
check("before its usual time it may fill again", "may fill again" in
      page.split("<b>Annex</b>")[1].split("</div>")[0], True)
check("not after it", "may fill again" in
      page.split("<b>HR Room</b>")[1].split("</div>")[0], False)
check("the floor and the department", ("half gone by 20:00" in page,
                                       "<i>2 rooms</i>" in page), (True, True))
check("the energy edition says nothing of pictures", "Pictures:" in ct.card(
    "light", got, "140-H", live, 19 * H, None), False)
check("nothing learnt, no card", ct.card("light", None, "140-H"), "")
check("dark too", 'class="ec ou cl dk"' in ct.card("dark", got, "140-H"), True)
check("a name is escaped", "<x>" in ct.card(
    "light", dict(got, rooms={"<x>": r}), "140-H"), False)

print("the chat")
check("asked for", [chatbot.intent(t) for t in (
    "ground floor kab khali hota hai", "HR kitne baje khali hota hai",
    "forecast", "khali AC")], ["empties", "empties", "empties", "ac"])
lines = ct.chat_lines(got, "140-H", live, 19 * H)
check("rooms still in use, the floor, the department",
      ("Creative Room: about 22:00" in lines[1],
       any(x.startswith("Ground floor: half gone") for x in lines),
       any(x.startswith("HR Room") for x in lines)), (True, True, False))
check("one room's own line", ct.room_line(table, "HR Room", "2026-12-22"),
      "Usually empty for the day about 18:40, by 18:40 on 8 evenings of 10.")
check("a room it does not know", ct.room_line(table, "Moon", "2026-12-22"), "")
_, said, _ = chatbot.step(None, "kab khali hota hai", {
    "empties": lambda: lines})
check("the chat gives it", said, lines)

print("the picture")
import closed_view as cv                                    # noqa: E402

cv.pack = lambda f, quality=90: f.encode()
cv.unpack = lambda b: b.decode()
cv.small = lambda f: f


def blur(f):
    return "blurred " + f


class Conn:
    def __init__(self):
        self.said = []

    def __call__(self):
        return self

    cursor = __call__

    def execute(self, sql, args):
        self.said.append(args)

    def commit(self):
        pass

    rollback = close = commit


with tempfile.TemporaryDirectory() as folder:
    path = os.path.join(folder, "closed.json")
    hr = N(name="HR Room", status="empty", empty_since=at(22, 18, 40),
           private=None)
    gym = N(name="Gym", status="empty", empty_since=at(22, 18, 40),
            private=[(895, 1205)])
    k = cv.Keeper(lambda: {"HR Room", "Gym"}, path)
    db = Conn()
    k.offer(hr, "f1", 0, at(22, 18, 45))
    k.offer(gym, "g", 0, at(22, 22))
    check("not in its first minutes", k.step([hr, gym], at(22, 18, 46), blur,
                                             db), 0)
    k.offer(hr, "f2", 0, at(22, 19, 0))
    check("then one", k.step([hr, gym], at(22, 19, 1), blur, db), 1)
    check("the newest look, blurred, and no private room",
          {r: v["jpg"] for r, v in k.pics.items()}, {"HR Room": "blurred f2"})
    check("under the evening's day", db.said[-2][:2],
          ("2026-12-22", "_closed_view"))
    n = len(db.said)
    k.offer(hr, "f3", 0, at(22, 19, 8))
    k.step([hr, gym], at(22, 19, 9), blur, db)
    check("one a stay, nothing sent twice", (k.pics["HR Room"]["jpg"],
                                             len(db.said)), ("blurred f2", n))
    check("a restart goes on with it",
          list(cv.Keeper(lambda: {"HR Room"}, path).pics), ["HR Room"])
    k.step([hr], at(23, 0, 30), blur, db)
    check("after midnight still the evening's day", k.day, "2026-12-22")
    hr.status = "occupied"
    k.offer(hr, "f4", 2, at(23, 0, 38))
    k.step([hr], at(23, 0, 39), blur, db)
    check("somebody back takes it away", k.pics, {})
    hr.status, hr.empty_since = "empty", at(23, 1)
    k.offer(hr, "f5", 0, at(23, 1, 20))

    def broken(f):
        raise RuntimeError
    k.step([hr], at(23, 1, 21), broken, db)
    check("a blur that fails keeps nothing", (k.pics, k.held), ({}, {}))
    k.offer(hr, "f6", 0, at(23, 11))
    check("by day none is taken", k.held, {})
    check("a new evening begins with none",
          (k._evening(at(23, 16, 5)), k.pics), ("2026-12-23", {}))
    data = {"day": "2026-12-22", "rooms": {"HR Room": {
        "at": "2026-12-22T19:00:00+05:00", "jpg": "QUJD"}}}
    check("the page takes this evening's only",
          (ct.fresh(data, "2026-12-22"), ct.fresh(data, "2026-12-23"),
           ct.fresh(None, "2026-12-22"), ct.fresh(data, None)),
          ({"HR Room": ("QUJD", "19:00")}, {}, {}, {}))

src = open("room_loop.py", encoding="utf-8").read()
check("the loop offers each room and steps once a pass",
      (src.count("CLOSED.offer("), src.count("CLOSED.step(")), (1, 1))
print("\n%d checks, %d wrong" % (ok + bad, bad))
raise SystemExit(1 if bad else 0)