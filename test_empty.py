"""Check the "Empty time" ledger: minutes empty, in use, and not watched.

    python test_empty.py
"""
import sys
from datetime import date

import pandas as pd

import empty_view as evw

FAILURES = []


def check(label, got, want):
    ok = got == want
    print("%-4s %s%s" % ("OK" if ok else "FAIL", label,
                         "" if ok else "  -> got %r, wanted %r" % (got, want)))
    if not ok:
        FAILURES.append(label)


def pkt(h, m=0, day=11):
    return pd.Timestamp(2026, 11, day, h, m, tz="Asia/Karachi") \
        .tz_convert("UTC")


def events(rows):
    return pd.DataFrame([{"room": r, "timestamp": t, "status": s,
                          "people": 0, "ac_state": None}
                         for r, t, s in rows])


def main():
    # Wednesday 11 Nov, working hours 10 to 8, seen at 6 in the evening.
    now = pkt(18)
    spans = evw.windows_for(date(2026, 11, 11), None, now, evw.WORKING)
    check("a weekday's working window runs ten to now",
          [(a.tz_convert("Asia/Karachi").hour,
            b.tz_convert("Asia/Karachi").hour) for a, b in spans], [(10, 18)])
    check("a Sunday has no working window",
          evw.windows_for(date(2026, 11, 8), None, pkt(18, day=8),
                          evw.WORKING), [])
    check("and its after-hours is all of it",
          round(sum(evw.minutes(a, b) for a, b in evw.windows_for(
              date(2026, 11, 8), None, pkt(23, 59, day=9), evw.AFTER))), 1440)

    # Empty since last night, people in from 11 to 1, empty again after.
    ev = events([("Board", pkt(21, day=10), "empty"),
                 ("Board", pkt(11), "occupied"),
                 ("Board", pkt(13), "empty")])
    rooms = pd.DataFrame([{"room": "Board", "zone": "Offices",
                           "has_unit": True, "alerts": True, "ac_count": 1,
                           "status": "empty", "ac_state": None}])
    rows = evw.ledger(ev, rooms, spans, [(spans[0][0], spans[0][1])])
    r = rows[0]
    check("the morning counts as empty, from last night's state",
          round(r["empty"]), 60 + 300)
    check("the meeting counts as in use", round(r["occupied"]), 120)
    check("the longest stretch is the afternoon", round(r["longest"]), 300)

    # The loop asleep from 2 to 3: that hour is neither empty nor in use.
    beats = [t for t in pd.date_range(pkt(9, 50), pkt(18), freq="4min")
             if not (pkt(14) <= t < pkt(15))]
    alive = evw.watched(beats, spans[0][0], spans[0][1])
    r = evw.ledger(ev, rooms, spans, alive)[0]
    check("an hour nobody watched is not handed to the room as empty",
          round(r["empty"]), 60 + 300 - 52)
    # beats at 13:58 and 15:02, each vouching six minutes: 14:04 to 14:56
    check("and is drawn as not watched", round(r["unwatched"]), 52)
    check("a stretch broken by a gap is two stretches, not one",
          round(r["longest"]), 184)

    # A room with no events at all is unknown, not empty.
    rooms2 = pd.DataFrame([{"room": "New", "zone": "Offices",
                            "has_unit": True, "alerts": True, "ac_count": 1,
                            "status": "unknown", "ac_state": None}])
    r = evw.ledger(ev, rooms2, spans, [(spans[0][0], spans[0][1])])[0]
    check("a room nothing was recorded for is never called empty",
          (round(r["empty"]), round(r["unknown"])), (0, 480))

    # Right now: rooms with a unit, empty, longest first.
    df = pd.DataFrame([
        {"room": "A", "has_unit": True, "alerts": True, "status": "empty",
         "empty_since": pkt(17), "timestamp": pkt(17), "ac_state": "on"},
        {"room": "B", "has_unit": True, "alerts": True, "status": "empty",
         "empty_since": pkt(12), "timestamp": pkt(12), "ac_state": None},
        {"room": "C", "has_unit": False, "alerts": True, "status": "empty",
         "empty_since": pkt(9), "timestamp": pkt(9), "ac_state": None},
        {"room": "S", "has_unit": True, "alerts": False, "status": "empty",
         "empty_since": pkt(9), "timestamp": pkt(9), "ac_state": None},
        {"room": "D", "has_unit": True, "alerts": True, "status": "occupied",
         "empty_since": None, "timestamp": pkt(9), "ac_state": None}])
    now_rows = evw.empty_now(df, now)
    check("empty now: only rooms with a unit somebody could switch off",
          [x["room"] for x in now_rows], ["B", "A"])
    check("with how long", [round(x["minutes"]) for x in now_rows], [360, 60])

    server = pd.DataFrame([
        {"room": "Data Centre", "zone": "Server rooms", "has_unit": True,
         "alerts": False, "ac_count": 1, "status": "empty", "ac_state": None},
        {"room": "Board", "zone": "Offices", "has_unit": True, "alerts": True,
         "ac_count": 1, "status": "empty", "ac_state": None}])
    ev2 = events([("Data Centre", pkt(1), "empty"),
                  ("Board", pkt(21, day=10), "empty"),
                  ("Board", pkt(11), "occupied"), ("Board", pkt(13), "empty")])
    whole = [(spans[0][0], spans[0][1])]
    ranked = evw.ledger(ev2, server, spans, whole)
    check("a server room, empty by design, goes below the rooms to act on",
          [r["room"] for r in ranked], ["Board", "Data Centre"])
    page2 = evw.page("dark", ranked, [], spans[0][0], spans[0][1], "Today",
                     "working hours", {}, None)
    check("and is never called the emptiest room",
          "Emptiest</div><div class=\"v\">Board" in page2, True)

    # The week: Sunday has no working hours; Monday and Tuesday do.
    wk = events([("Board", pkt(21, day=8), "empty"),
                 ("Board", pkt(12, day=9), "occupied"),
                 ("Board", pkt(16, day=9), "empty")])
    days = [date(2026, 11, 8), date(2026, 11, 9), date(2026, 11, 10)]
    grid = evw.week(wk, rooms, days, None, pkt(23, day=10), None)
    cells = grid[0]["cells"]
    check("a Sunday's working hours are a closed day, not an empty one",
          cells[0], None)
    check("Monday: empty 10-12 and 16-20, six hours",
          round(cells[1][0]), 360)
    check("Tuesday: empty all ten working hours", round(cells[2][0]), 600)
    check("and the week adds up", round(grid[0]["empty"]), 960)
    wp = evw.week_page("light", grid, days, [], "working hours", {})
    check("the week draws a cell a day", wp.count('class="cl') == 3, True)
    # 12 Nov: a room's rupees a day, and the rooms that are usually empty.
    check("half empty or more on most days is often empty",
          evw.often_empty({"cells": [(300, 600), (400, 600), (100, 600)]}),
          True)
    check("half empty on one day of three is not",
          evw.often_empty({"cells": [(300, 600), (100, 600), (100, 600)]}),
          False)
    check("one watched day is not enough to say",
          evw.often_empty({"cells": [(600, 600), None, (0, 0)]}), False)
    wp = evw.week_page("light", grid, days, [], "working hours", {},
                       {grid[0]["room"]: 340.0})
    check("the week shows each room's rupees a day",
          "Rs / day" in wp and "Rs 340" in wp, True)

    html = evw.page("dark", evw.ledger(ev, rooms, spans, alive), now_rows,
                    spans[0][0], spans[0][1], "Today", "working hours",
                    {"campus": "140-H"}, (432, 480))
    check("the page draws", "Empty right now" in html and "ev-line" in html,
          True)
    check("and owns up to the unwatched hour", "not watched" in html, True)

    # 22 Dec: a room's usual day runs 05:00 to 05:00 and ends when the last
    # one goes. Mon 9 to Thu 12 Nov: in at 10, one stays past midnight on the
    # Tuesday; a cleaner of five minutes at 8 is nobody's first.
    rows_ = []
    for d, came, went in ((9, 10, 20), (10, 11, 24.5), (11, 9, 19)):
        rows_ += [("Den", pkt(8, day=d), "occupied"),
                  ("Den", pkt(8, 5, day=d), "empty"),
                  ("Den", pkt(came, day=d), "occupied"),
                  ("Den", pkt(0, day=d) + pd.Timedelta(hours=went), "empty")]
    ud = evw.usual_day(events(rows_), "Den", pkt(15, day=12), None)
    check("a usual day: the middle of the days it was used",
          (ud["days"], ud["first"] / 60, ud["last"] / 60, ud["earliest"] / 60,
           ud["latest"] / 60), (3, 10.0, 20.0, 9.0, 24.5))
    check("a room never used has no usual day",
          evw.usual_day(events([("Den", pkt(1, day=9), "empty")]), "Den",
                        pkt(15, day=12), None), {"days": 0})

    print("\n%s" % ("all checks passed" if not FAILURES
                    else "%d FAILED" % len(FAILURES)))
    return 1 if FAILURES else 0


if __name__ == "__main__":
    sys.exit(main())
