"""proof.py: before and after the alerts, from what the cameras saw.

    python test_proof.py
"""
import sys

import pandas as pd

import proof

FAILED = []


def check(label, got, want):
    ok = got == want
    print("%s %s%s" % ("OK  " if ok else "FAIL", label,
                       "" if ok else "  -> got %r, wanted %r" % (got, want)))
    if not ok:
        FAILED.append(label)


def T(s):
    return pd.Timestamp("2026-12-%s" % s, tz="Asia/Karachi")


def rows(room, items):
    return pd.DataFrame([{"timestamp": T(t), "room": room, "status": s,
                          "ac_state": a} for t, s, a in items])


def main():
    ev = rows("A", [("01 10:00", "empty", "on"), ("01 10:30", "occupied", "on"),
                    ("01 11:00", "empty", "on"), ("01 11:05", "empty", "off"),
                    ("01 12:00", "empty", "on")])
    eps = proof.episodes(ev, ["A"], T("01 12:40"))
    check("an episode runs from empty-and-on to people back or the unit off;"
          " an open one to now",
          [(e["start"].strftime("%H:%M"), round(e["minutes"]),
            e.get("open", False)) for e in eps],
          [("10:00", 30, False), ("11:00", 5, False), ("12:00", 40, True)])
    alive = [(T("01 10:00"), T("01 10:10")), (T("01 11:00"), T("01 13:00"))]
    check("only the minutes the loop was watching count",
          [round(e["minutes"]) for e in proof.episodes(ev, ["A"],
                                                       T("01 12:40"), alive)],
          [10, 5, 40])
    check("a room not read by a camera is left out",
          proof.episodes(ev, ["B"], T("01 12:40")), [])
    blip = rows("A", [("01 10:00", "empty", "on"), ("01 10:00:30", "occupied",
                                                    "on")])
    check("a blip under a minute is no episode",
          proof.episodes(blip, ["A"], T("01 11:00")), [])

    # before the cut: two long ones a day in A; since: short ones
    cut = T("05 10:00")
    eps2 = ([{"room": "A", "start": T("%02d 10:00" % d), "minutes": 90}
             for d in (1, 2, 3, 4)] +
            [{"room": "A", "start": T("%02d 10:00" % d), "minutes": 20}
             for d in (5, 6, 7, 8, 9, 10)])
    first = T("01 10:00")
    c = proof.compare(eps2, first, T("11 10:00"), cut=cut)
    check("before: one a day, an hour and a half; since: one a day, 20 min;"
          " the median shorter",
          (round(c["before"]["per_day"], 2), c["before"]["median"],
           round(c["after"]["per_day"], 2), c["after"]["median"],
           c["verdict"]), (1.0, 90, 1.0, 20, "shorter"))
    early = proof.compare(eps2, first, T("07 10:00"), cut=cut)
    check("two days after: too early to say", early["verdict"], "too early")
    # a unit calibrated on the 3rd has no before earlier than that
    c2 = proof.compare(eps2, first, T("11 10:00"), cut=cut,
                       since={"A": T("03 10:00")})
    check("a room's before starts at its first reading, not the history's",
          round(c2["before"]["per_day"], 2), 2.0)
    c3 = proof.compare(eps2, first, T("11 10:00"), cut=cut,
                       since={"A": first, "B": first})
    check("a read room with no episodes counts on both sides (no bias)",
          (c3["rooms"], round(c3["before"]["per_day"], 2)),
          (["A", "B"], 1.0))
    quiet = proof.compare([e for e in eps2 if e["start"] < cut], first,
                          T("11 10:00"), cut=cut, since={"A": first})
    check("none since the alerts, after enough days", quiet["verdict"],
          "none since")

    days = [(T("0%d 00:00" % d).date(), {"seen_waste_rs": r}, so)
            for d, r, so in ((3, 300.0, False), (4, 100.0, False),
                             (5, 50.0, False), (6, 70.0, True))]
    m = proof.money(days, cut=cut)
    check("rupees a day before and since, a day still running left out",
          (m["before"], m["after"], m["before_days"], m["after_days"]),
          (200.0, 50.0, 2, 1))
    html = proof.page("light", c, m, cut=cut)
    check("the card says the change, the rooms, and that it is not yet a "
          "verified saving; no picture",
          ("Shorter since the alerts" in html, "1 room" in html,
           "not yet a verified saving" in html, "<img" in html),
          (True, True, True, False))
    check("too early is said as such",
          "Too early to say" in proof.page("dark", early, None, cut=cut), True)
    import carbon
    check("CO2 at the IFI grid factor for Pakistan (453 g a kWh), said as "
          "'about'",
          (carbon.kg(1000), carbon.label(40), carbon.label(3000),
           carbon.label(0.5), carbon.label(None)),
          (453.0, "about 18 kg CO₂", "about 1.4 t CO₂", "", ""))
    m2 = proof.money([(T("03 00:00").date(), {"seen_waste_rs": 300.0,
                                               "seen_waste_kwh": 40.0}, False)],
                     cut=cut)
    check("the card carries the CO2 of the seen waste a day",
          "about 18 kg CO₂" in proof.page("light", c, m2, cut=cut), True)
    print()
    if FAILED:
        print("%d failed: %s" % (len(FAILED), "; ".join(FAILED)))
        return 1
    print("all passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
