"""empty_hours.py: Monday's Slack report of ACs on with nobody in."""
import datetime
import json
import os
import sys
import tempfile

import empty_hours as eh
import flap_watch

BAD = []


def check(label, got, want=True):
    ok = got == want
    print("%-4s %s" % ("OK" if ok else "FAIL", label))
    if not ok:
        BAD.append(label)
        print("       got %r, wanted %r" % (got, want))


def main():
    where = {"Mosque": ("140-H", "Ground floor"), "Admin": ("140-H",
             "Ground floor"), "Prompt Cafe": ("140-H", "Cafe"),
             "141 Room 5 (1st floor)": ("141-C/D", "First floor")}
    got = eh.table({"Mosque": (90.0, 2.5), "Admin": (4.0, 0.1),
                    "Prompt Cafe": (30.0, 1.0)},
                   {"Prompt Cafe": 520.0, "141 Room 5 (1st floor)": 65.0},
                   where)
    check("a floor is the sum of its rooms, the longest first",
          [f for f, _ in got["140-H"]], ["Cafe", "Ground floor"])
    check("under ten minutes a week is left out",
          [r[0] for r in got["140-H"][1][1]], ["Mosque"])
    d = datetime.date
    text = eh.message(got, d(2026, 12, 21), d(2026, 12, 27), 90)
    print(text)
    check("each room says its time", "Mosque 2h 30m" in text)
    check("what only looks on is marked, apart from what was seen",
          "Prompt Cafe 1h 00m + ~8h 40m" in text)
    check("  and its floor is not said twice",
          "First floor, 1h 05m: 141 Room 5 ~1h 05m" in text)
    check("the rupees are the seen ones", "~Rs 120" in text)
    check("it says how many no camera reads", "90 ACs" in text)
    check("a week with none says so", "None seen" in eh.message(
        {}, d(2026, 12, 21), d(2026, 12, 27)))

    def t(*a):
        return datetime.datetime(*a, tzinfo=eh.PKT)
    check("not before Monday 09:00", eh.due(t(2026, 12, 28, 8, 59), {}), None)
    check("due from then on", eh.due(t(2026, 12, 28, 9, 0), {}), "2026-W53")
    check("  on a later day too", eh.due(t(2026, 12, 30, 15), {}), "2026-W53")
    check("  once a week", eh.due(t(2026, 12, 30, 15), {
        "sent": "2026-W53"}), None)
    check("  and not for ever where Slack refuses", eh.due(
        t(2026, 12, 30, 15), {"week": "2026-W53", "tries": 3}), None)

    p = os.path.join(tempfile.mkdtemp(), "f.json")
    w = flap_watch.FlapWatch(p)
    for m, on in ((0, True), (5, True), (10, True), (15, False), (20, True),
                  (55, True)):
        w.spent("Mosque", t(2026, 12, 22, 3, m), on)
    w.keep()
    check("the minutes it looked on, passes far apart left out",
          eh.looks_of(["2026-12-22", "2026-12-23"], p), {"Mosque": 10.0})
    check("  kept over a restart", flap_watch.FlapWatch(p).days,
          {"2026-12-22": {"Mosque": 10.0}})
    json.dump({"a|b": {"shut": None, "open": None, "looks": 0}},
              open(p, "w"))
    check("  and a file from before them is read",
          (flap_watch.FlapWatch(p).days, eh.looks_of(["x"], p)), ({}, {}))
    print("\n%d wrong" % len(BAD))
    return 1 if BAD else 0


if __name__ == "__main__":
    sys.exit(main())
