"""Meeting rooms from the cameras (meeting_rooms.py, 3 Dec).

    python test_meeting_rooms.py
"""
import sys

import meeting_rooms as mr

FAILURES = []
HOURS = (10.0, 20.0)


def check(label, got, want):
    ok = got == want
    print("%-4s %s%s" % ("OK" if ok else "FAIL", label,
                         "" if ok else "  -> got %r, wanted %r" % (got, want)))
    if not ok:
        FAILURES.append(label)


def day(spans, watched=True):
    """1440 minutes: 0 in office hours (None outside and when not watched),
    people in each (from_h, to_h, people) span."""
    out = [None] * 1440
    if watched:
        for i in range(600, 1200):
            out[i] = 0
    for a, b, n in spans:
        for i in range(int(a * 60), int(b * 60)):
            out[i] = n
    return out


def main():
    check("a meeting room by its department",
          mr.is_meeting("141 MR 01 (1st floor)", "Meeting rooms"), True)
    check("the Board Room by its name", mr.is_meeting("140-H Board Room"), True)
    check("never a lobby", mr.is_meeting("141 Meeting Room Lobby (1st floor)",
                                         "Shared"), False)
    check("never a room with private hours (the gym)",
          mr.is_meeting("141 Learning Center", None, ["15:00", "20:00"]), False)
    check("an office is not", mr.is_meeting("Creative Room", "Creative"), False)

    # two hours of meetings in a ten-hour day, every day: 20% in use
    busy = [(day([(11, 12, 6), (15, 16, 4)]), HOURS)] * 5
    f = mr.figures(busy)
    check("in use: the share of the watched office day", round(f["used_pct"]),
          20)
    check("two meetings a day, an hour each, usually 5 people",
          (f["meetings_a_day"], f["median_min"], f["group"]), (2.0, 60, 5.0))
    check("a well-used room", mr.verdict(f)[0], "well used")

    # a cleaner's five minutes is no meeting
    f = mr.figures([(day([(11, 11 + 5 / 60.0, 1)]), HOURS)])
    check("somebody passing is no meeting", f["meetings_a_day"], 0.0)
    check("and the room is rarely used", mr.verdict(f)[0], "rarely used")

    # a gap of five minutes inside a meeting does not make two
    f = mr.figures([(day([(11, 11.5, 3), (11.5 + 5 / 60.0, 12, 3)]), HOURS)])
    check("a short gap joins one meeting", f["meetings_a_day"], 1.0)

    # a day the cameras did not watch is left out, not counted empty
    f = mr.figures([(day([(11, 18, 4)]), HOURS), (day([], watched=False),
                                                  HOURS)])
    check("an unwatched day is left out", (f["days"], round(f["used_pct"])),
          (1, 70))
    check("in use 70%+ is in demand", mr.verdict(f)[0], "in demand")
    check("nothing watched at all: no figures",
          mr.figures([(day([], watched=False), HOURS)]), None)
    check("  and the page says so", mr.verdict(None)[0], "not watched")

    # one person alone for hours: a quiet desk, not a meeting room
    f = mr.figures([(day([(10, 12, 1), (14, 16, 1)]), HOURS)] * 3)
    check("a room used alone", mr.verdict(f)[0], "used alone")

    # chairs known (Life, for reference): the usual group against them
    six = mr.figures([(day([(11, 12, 2), (15, 16, 2)]), HOURS)] * 5)
    check("two people in a room of 12 chairs: too big",
          mr.verdict(six, 12)[0], "too big")
    check("nine people in a room of 6 chairs: too small",
          mr.verdict(mr.figures([(day([(11, 12, 9), (15, 16, 9)]), HOURS)]
                                * 5), 6)[0], "too small")
    check("no chairs known: nothing said about size",
          mr.verdict(six)[0], "well used")
    check("the Basement Meeting Room's 7 chairs (Life)",
          mr.seats_of("Basement Meeting Room"), 7)
    check("every room with chairs is a meeting room the cameras watch",
          all(mr.is_meeting(n) or n.startswith("141")
              for n in mr.SEATS), True)
    unseen = mr.page([("x", "x", None)], None, None,
                     {"text": "#000", "muted": "#555", "faint": "#999",
                      "line": "#ddd", "on": "#06c", "ran": "#c80",
                      "surface": "#fff"}, 10, mr.UNSEEN["140-H"])
    check("rooms on the booking list no camera sees are said, not guessed",
          ("ECHO-1 (2 chairs" in unseen, "not counted" in unseen),
          (True, True))

    # how many at once
    a = [(day([(11, 12, 4)]), HOURS), (day([(11, 12, 4)]), HOURS)]
    b = [(day([(11.5, 13, 3)]), HOURS), (day([(14, 15, 3)]), HOURS)]
    c = [(day([]), HOURS), (day([]), HOURS)]
    # day 1: 60 + 90 room-minutes, day 2: 60 + 60, over 2 x 600 minutes
    check("on average / at most busy at once, of three",
          mr.together({"A": a, "B": b, "C": c}), (0.2, 2, 3))

    html = mr.page([("141 MR 01", "MR 01", mr.figures(busy)),
                    ("141 MR 02", "MR 02", None)], (1, 2, 2), ["MR 02"],
                   {"text": "#000", "muted": "#555", "faint": "#999",
                    "line": "#ddd", "on": "#06c", "ran": "#c80",
                    "surface": "#fff"}, 10)
    check("the page lists both rooms and what is free now",
          ("MR 01" in html, "MR 02" in html, "free now" in html),
          (True, True, True))
    check("the page says it is not from bookings", "Not from bookings" in html,
          True)
    check("no name of a person can be on it (rooms only)",
          "employee" in html.lower(), False)

    # 3 Dec evening (Shamroze: "ESA hi bnado ... jese envoy me h ... jtne
    # arahe hyn wohi"): the booking list's names, each room now, when the
    # rooms are busy, the campus's meetings in one line
    check("the booking list's names for the camera rooms; Tree of Success "
          "in no camera",
          (mr.label("140-H Board Room"), mr.label("141-D MR01 (2nd floor)"),
           mr.label("Creative Room"),
           [n for n, _, _ in mr.UNSEEN["141-C/D"]]),
          ("Reception Room", "Meeting Space 1", "Creative Room",
           ["Tree Room", "Tree of Success Room"]))
    check("every named camera room is a meeting room with its chairs",
          all(n in mr.SEATS for n in mr.LIFE_NAMES), True)
    # Monday: A busy 11-12 (6 people); Tuesday: nothing
    hA = mr.heat({"A": [(day([(11, 12, 6)]), HOURS), (day([]), HOURS)]},
                 [0, 1])
    check("busy times: Monday 11:00 full, Monday 10:00 and Tuesday 11:00 "
          "empty; office hours 10-20",
          (hA["cells"][(0, 11)], hA["cells"][(0, 10)], hA["cells"][(1, 11)],
           hA["hours"]), (100.0, 0.0, 0.0, (10, 20)))
    s = mr.summary({"141 MR 01 (1st floor)": [(day([(11, 12, 2), (15, 16, 6)]),
                                               HOURS)] * 2})
    check("the campus's meetings: two a day, an hour each, a 6-chair room "
          "filled 2/6 then 6/6, one in two small in a big room",
          (s["meetings_a_day"], s["median_min"], round(s["fill"]),
           s["small_in_big"]), (2.0, 60, 67, 50.0))
    import pandas as pd
    t = pd.Timestamp("2026-12-03 09:05", tz="UTC")          # 14:05 Karachi
    board = mr.now_board({"140-H Board Room": {"status": "occupied",
                                               "people": 3, "since": t},
                          "Basement Meeting Room": {"status": "empty",
                                                    "people": 0, "since": t}},
                         ["Basement Meeting Room", "140-H Board Room", "X"])
    check("right now: in use first, then free, then not read",
          [(mr.label(n), s_) for n, s_, _, _ in board],
          [("Reception Room", "in use"), ("Basement Meeting Room", "free"),
           ("X", "not read")])
    col = {"text": "#000", "muted": "#555", "faint": "#999", "line": "#ddd",
           "on": "#06c", "ran": "#c80", "surface": "#fff"}
    full = mr.page([("140-H Board Room", "Board Room", mr.figures(busy))],
                   None, None, col, 10, mr.UNSEEN["140-H"], board=board,
                   heat_=hA, summ=s)
    check("the page: the headline, each room now with its chairs and since "
          "when, the busy times, the booking-list name, no-shows said",
          ("meetings a day in" in full, "3 people of 10 chairs" in full,
           "since 2:05 pm" in full, "When the meeting rooms are busy" in full,
           "Reception Room" in full, "no-show" in full),
          (True, True, True, True, True, True))

    print()
    if FAILURES:
        print("%d failed" % len(FAILURES))
        sys.exit(1)
    print("all passed")


if __name__ == "__main__":
    main()
