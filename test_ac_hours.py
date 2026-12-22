"""Check each room's AC hours.

    python test_ac_hours.py
"""
import sys

import ac_hours as ah
import chatbot

FAILURES = []


def ok(label, cond, got=""):
    print("%-4s %s%s" % ("OK" if cond else "FAIL", label,
                         "" if cond else "  -> %r" % (got,)))
    if not cond:
        FAILURES.append(label)


def day(*stretches, unread=()):
    """1860 minutes of people: (from h, to h, people)."""
    m = [0] * 1860
    for a, b, n in stretches:
        m[int(a * 60):int(b * 60)] = [n] * (int(b * 60) - int(a * 60))
    for a, b in unread:
        m[int(a * 60):int(b * 60)] = [None] * (int(b * 60) - int(a * 60))
    return m


OFFICE = day((8, 8.5, 1), (10.5, 13, 8), (13, 14, 1), (14, 21, 8),
             (21, 23, 1))


def test_plan():
    full, few = ah.plan([ah.halves(OFFICE)] * 6)
    ok("a quarter of its people makes its hours, the lunch dip closed over",
       ah.stretches(full) == [[630, 1260]], ah.stretches(full))
    ok("the last one's evening is one unit, the cleaner's half hour nothing",
       ah.stretches(few) == [[1260, 1380]], ah.stretches(few))
    full, few = ah.plan([ah.halves(OFFICE)] * 2 + [ah.halves(day())] * 4)
    ok("in use on two days of six: no hours", not any(full) and not any(few))
    four = [ah.halves(OFFICE)] * 4
    ok("four days watched is too few to say", not any(ah.plan(four)[0]))
    ok("no days", ah.plan([]) == ([0] * 62, [0] * 62))
    gap = [ah.halves(day((9, 11, 4), (14, 18, 4)))] * 6
    ok("three hours empty at midday: off between",
       ah.stretches(ah.plan(gap)[0]) == [[540, 660], [840, 1080]],
       ah.stretches(ah.plan(gap)[0]))
    late = [ah.halves(day((0, 3, 4), (20, 27, 4)))] * 6
    ok("a night room runs past midnight, and yesterday's end is not today's",
       ah.stretches(ah.plan(late)[0]) == [[1200, 1620]],
       ah.stretches(ah.plan(late)[0]))
    one = [ah.halves(day((9, 9.5, 4)))] * 6
    ok("half an hour is a visit", not any(ah.plan(one)[0]))
    ends = [ah.halves(day((7, 8, 4), (30, 31, 4)))] * 6
    ok("the edges of the day are not joined over the night",
       ah.stretches(ah.plan(ends)[0]) == [[420, 480], [1800, 1860]],
       ah.stretches(ah.plan(ends)[0]))
    ok("a half hour not read is not known",
       ah.halves(day((9, 10, 2), unread=[(9, 9.5)]))[18:20] ==
       [None, (2.0, 30)])


def test_ran():
    units = [0] * 1860
    units[600:1200] = [2] * 600
    r = ah.ran([units] * 6, [day((10, 18, 3))] * 6)
    ok("what it really ran, and the hours of it with nobody in",
       r == {"days": 6, "on": 6, "from": 600, "to": 1200, "empty_h": 2.0}, r)
    ok("read on four days: not said", ah.ran(
        [units] * 4, [day()] * 4) is None)
    ok("never read: not said", ah.ran([None] * 9, [day()] * 9) is None)
    off = ah.ran([[0] * 1860] * 6, [day()] * 6)
    ok("read and never on", off == {"days": 6, "on": 0}, off)
    ok("a minute with nobody read is not called empty",
       ah.ran([units] * 6, [[None] * 1860] * 6)["empty_h"] == 0)


def test_units():
    import pandas as pd
    t0 = pd.Timestamp("2026-11-12 00:00", tz="Asia/Karachi")

    def at(h):
        return t0 + pd.Timedelta(hours=h)
    m = ah.units_minutes([at(-2), at(9), at(13), at(20)], [0, 2, 5, 0], t0,
                         [(t0, at(24))])
    ok("a row holds until the next one",
       (m[480], m[540], m[780], m[1260]) == (0, 2, 5, 0))
    m = ah.units_minutes([at(-2), at(9)], [0, 2], t0,
                         [(t0, at(10)), (at(12), at(24))])
    ok("a minute the loop was off is not known",
       (m[660], m[720]) == (None, 2))
    m = ah.units_minutes([at(-2)], [None], t0, [(t0, at(24))])
    ok("a row with no reading is not known", m[600] is None)


ROOMS = {"Room 17": {"campus": "140-H", "floor": "First floor", "rank": (1,),
                     "ac": True, "units": 2},
         "Attic": {"campus": "140-H", "floor": "First floor", "rank": (1,),
                   "ac": True, "units": 1},
         "Stairs": {"campus": "140-H", "floor": "First floor", "rank": (1,),
                    "ac": False, "units": 0}}


def test_learn_and_words():
    days = [{"Room 17": OFFICE, "Attic": day((15, 15.4, 1)),
             "Stairs": OFFICE}] * 14
    units = [0] * 1860
    units[600:1320] = [1] * 720
    table = {"day": "2026-12-22",
             "ac_hours": ah.learn(days, ROOMS, [{"Room 17": units}] * 14)}
    got = ah.of(table, "140-H", "2026-12-22")
    ok("rooms with an AC only", sorted(got["rooms"]) == ["Attic", "Room 17"])
    ok("tried on the days after the eighth",
       got["tried"][4] == 12 and got["tried"][0] > 90
       and got["tried"][1] >= got["tried"][0], got["tried"])
    r = got["rooms"]["Room 17"]
    ok("one line a room", ah.on_off(r) == "on 10:30, off 21:00",
       ah.on_off(r))
    ok("a room hardly used", ah.on_off(got["rooms"]["Attic"]) ==
       "only while it is used")
    ok("too old a table is not shown",
       ah.of(table, "140-H", "2027-02-01") is None)
    ok("the chat's room line", ah.room_line(
        table, "Room 17", "2026-12-22") == "AC hours: on 10:30, off 21:00.")
    ok("a room it does not know", ah.room_line(table, "X", "2026-12-22")
       == "" and ah.room_line(None, "X", "2026-12-22") == "")
    msg = ah.message(got, "140-H")
    ok("the message, floor by floor", "\nFirst floor\nAttic: only while it is "
       "used\nRoom 17: on 10:30, off 21:00\n" in msg, msg)
    ok("the chat's list", ah.chat_lines(got, "140-H")[-1] ==
       "Room 17: on 10:30, off 21:00")
    ok("the chat with nothing learnt", "not worked out yet" in
       ah.chat_lines(None, "140-H")[0])
    html = ah.page("light", got, "140-H")
    ok("the page: times, one unit after, what it ran",
       all(x in html for x in (
           "<span>10:30 &ndash; 21:00</span>", "only while used",
           "21:00 to 23:00: one AC, only while somebody is in",
           "It ran 10:00 to 22:00, on 14 of 14 days read")), html[-1500:])
    ok("the hours it ran with nobody in are said",
       "h a day of it with nobody in" in html)
    ok("each style in a block of its own", html.count("</style>") ==
       html.count("<style") and "</style>\n\n<div" in html)
    ok("nothing learnt: nothing drawn", ah.page("dark", None, "140-H") == "")


def test_chat():
    for t in ("ac hours", "AC kab band karna chahiye", "ac timing",
              "kis time ac on karna hai", "HR ka ac kab on karun"):
        ok("asked: %s" % t, chatbot.intent(t) == "ac_hours",
           chatbot.intent(t))
    for t, want in (("ac khali chal raha", "ac"), ("team kab aate", "hours"),
                    ("ground floor kab khali hota hai", "empties")):
        ok("still %s: %s" % (want, t), chatbot.intent(t) == want,
           chatbot.intent(t))


if __name__ == "__main__":
    for f in (test_plan, test_ran, test_units, test_learn_and_words,
              test_chat):
        f()
    print("\n%s" % ("ALL OK" if not FAILURES else "%d FAILED" % len(FAILURES)))
    sys.exit(1 if FAILURES else 0)