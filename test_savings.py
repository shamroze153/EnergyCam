"""Check the savings scoreboard, the peak hours and the weekly report.

    python test_savings.py
"""
import sys
from datetime import datetime, timedelta, timezone

import pandas as pd

import energy_rooms as er
import ledger_data as ld
import savings
import weekly_report as wr

PKT = timezone(timedelta(hours=5))
FAILURES = []
RATES = (67.0, 81.0)
WINDOW = (18.5, 22.5)


def check(label, got, want):
    ok = got == want
    print("%-4s %s%s" % ("OK" if ok else "FAIL", label,
                         "" if ok else "  -> got %r, wanted %r" % (got, want)))
    if not ok:
        FAILURES.append(label)


def at(h, m=0, day=12):
    return (pd.Timestamp(2026, 11, day).tz_localize(PKT)
            + pd.Timedelta(hours=h, minutes=m)).tz_convert("UTC")


def row(name, waste=0.0, rs=100.0, peak=0.0, peak_waste=0.0, over=0.0,
        watched=24.0, basis=er.READ):
    return {"room": name, "rs": rs, "kwh": rs / 67.0, "waste_rs": waste,
            "waste_kwh": waste / 67.0, "over_rs": over, "over_kwh": 0.0,
            "peak_rs": peak, "peak_kwh": peak / 81.0,
            "peak_waste_rs": peak_waste, "measured_kwh": 0.0,
            "empty_on_h": 0.0, "watched_h": watched, "building": "140-H",
            "basis": basis, "read": 1, "units": 1, "hourly": None}


def day(n, rows, so_far=False):
    return (pd.Timestamp(2026, 11, n).date(), rows, so_far)


def check_mail_fallback():
    # 3 Dec: the 30 Nov mail failed twice, SMTPServerDisconnected. A dropped
    # connection on 465 is tried once on 587 (STARTTLS); a refused login is
    # never retried. No network: smtplib's classes are stand-ins here.
    import os
    import smtplib
    tried = []

    class Dropped:
        def __init__(self, host, port, **k):
            tried.append(port)
            raise smtplib.SMTPServerDisconnected("dropped")

    class Fine:
        def __init__(self, host, port, **k):
            tried.append(port)
            self.sent = None

        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

        def ehlo(self):
            pass

        def starttls(self, **k):
            pass

        def login(self, u, p):
            pass

        def send_message(self, m):
            pass

    class Refused(Fine):
        def login(self, u, p):
            raise smtplib.SMTPAuthenticationError(535, b"no")

    real = smtplib.SMTP_SSL, smtplib.SMTP
    env = {k: os.environ.get(k) for k in ("SENDER_EMAIL", "APP_PASSWORD")}
    os.environ.update(SENDER_EMAIL="a@example.com", APP_PASSWORD="x")
    try:
        smtplib.SMTP_SSL, smtplib.SMTP = Dropped, Fine
        check("mail: a dropped 465 goes out on 587",
              (wr.deliver("s", "<p>h</p>", "t", ["b@example.com"]), tried),
              (1, [465, 587]))
        del tried[:]
        smtplib.SMTP_SSL, smtplib.SMTP = Refused, Fine
        try:
            wr.deliver("s", "<p>h</p>", "t", ["b@example.com"])
            got = "sent"
        except smtplib.SMTPAuthenticationError:
            got = "refused"
        check("mail: a refused login is not tried again", (got, tried),
              ("refused", [465]))
    finally:
        smtplib.SMTP_SSL, smtplib.SMTP = real
        for k, v in env.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v


def main():
    check_mail_fallback()
    # ---- the peak hours in the ledger (energy_rooms) ------------------
    # One 1.2 kW unit on 18:00-20:00 with people in, then 20:00-21:00 with
    # nobody in: 1.5 h of the first and all of the second are peak hours.
    ev = pd.DataFrame([
        {"timestamp": at(0), "room": "R", "status": "empty", "people": 0,
         "ac_state": "off", "ac_units_on": 0},
        {"timestamp": at(18), "room": "R", "status": "occupied", "people": 3,
         "ac_state": "on", "ac_units_on": 1},
        {"timestamp": at(20), "room": "R", "status": "empty", "people": 0,
         "ac_state": "on", "ac_units_on": 1},
        {"timestamp": at(21), "room": "R", "status": "empty", "people": 0,
         "ac_state": "off", "ac_units_on": 0}])
    cfg = {"room": "R", "has_unit": True, "alerts": True, "ac_count": 1,
           "unit_kw": 1.2, "floor": "", "dept": "", "tons_total": 1.0}
    r = er.room_day(ev, cfg, at(0), at(24), [(at(0), at(24))], 1, RATES,
                    WINDOW, None)
    check("peak kWh: 18:30 to 21:00 of a 1.2 kW unit",
          round(r["peak_kwh"], 3), round(2.5 * 1.2, 3))
    check("peak rupees at the peak rate", round(r["peak_rs"], 2),
          round(2.5 * 1.2 * 81, 2))
    check("of which nobody in: 20:00-21:00", round(r["peak_waste_rs"], 2),
          round(1.2 * 81, 2))
    check("the day's rupees still hold the half hour before the peak",
          round(r["rs"], 2), round(0.5 * 1.2 * 67 + 2.5 * 1.2 * 81, 2))
    t = er.totals([r, r])
    check("totals add the peak up", round(t["peak_rs"], 2),
          round(2 * 2.5 * 1.2 * 81, 2))
    avg = er.average([[r], [dict(r, peak_rs=0.0)]])
    check("and an average day halves it", round(avg[0]["peak_rs"], 2),
          round(2.5 * 1.2 * 81 / 2, 2))
    # The ledger says how much of the peak the cameras saw: beats every
    # five minutes until 19:55, as on 17 Nov.
    beats = [at(0) + pd.Timedelta(minutes=5 * i) for i in range(240)]
    led = er.ledger(ev, pd.DataFrame([cfg]), at(0), at(24), beats, {"R": 1},
                    RATES, WINDOW)
    seen = led[0]["watched_peak_h"]
    check("the ledger keeps the peak hours watched: about 1.5 of 4",
          1.3 <= seen <= 1.7, True)

    # ---- the scoreboard -------------------------------------------------
    before = [day(n, [row("A", waste=200), row("B", waste=100)])
              for n in range(1, 8)]
    this = [day(n, [row("A", waste=100), row("B", waste=50, over=50)])
            for n in range(8, 15)]
    today = [day(15, [row("A", waste=999)], so_far=True)]
    sb = savings.scoreboard(before + this + today)
    check("this week is the last seven finished days, not today",
          [d[0].day for d in sb["this"]], list(range(8, 15)))
    # 23 Dec: units beyond what the people needed are no part of it, so that
    # this page, the front door and the CEO view say one figure
    check("could save a day: what was cooled with nobody in, only",
          (sb["save"]["now"], sb["save"]["before"]), (150.0, 300.0))
    check("half of it", round(sb["save"]["change"], 1), -50.0)
    part = [day(8, [row("A", waste=5000, watched=6)])] + this[1:]
    check("a day the cameras saw six hours of is not a usual day",
          savings.scoreboard(before + part)["save"]["days"], 6)
    # 22 Dec: a room whose AC a camera began to read only this week shows its
    # waste for the first time -- that is not "more"
    def read_day(n, hours, wastes):
        return day(n, [dict(row(r, waste=w), ac_read_h=h) for (r, h), w in zip(
            hours, wastes)])
    was = [read_day(n, (("A", 8.0), ("B", 0.0)), (100.0, 0.0))
           for n in range(1, 8)]
    now = [read_day(n, (("A", 8.0), ("B", 8.0)), (110.0, 400.0))
           for n in range(8, 15)]
    c = savings.scoreboard(was + now)["waste"]
    check("a room read since this week only is no change: the same rooms are "
          "set beside each other", (c["now"], c["before"], round(c["change"]),
                                    c["same"]),
          (510.0, 100.0, 10, (110.0, 100.0, 1)))
    check("  and the page says which",
          savings.against(c, lambda v: "Rs %d" % v),
          "in the one room read in both weeks Rs 110, the week before Rs 100")
    check("  no room read in both: no change is given", savings.scoreboard(
        [read_day(n, (("A", 0.0),), (1.0,)) for n in range(1, 8)] + now)
        ["waste"]["change"], None)
    check("  what every room's ACs cost is set beside the week before as it "
          "was", round(savings.scoreboard(was + now)["rs"]["change"]), 0)
    few = {"now": 173.0, "before": 40.0, "change": 107.0,
           "same": (27.0, 13.0, 3)}
    check("Rs 13 to Rs 27 a day is no worse and no better", savings.told(few),
          0.0)
    check("  a third more on hundreds of rupees is, a tenth is not",
          (savings.told({"now": 400.0, "before": 300.0, "change": 33.3,
                         "same": None}),
           savings.told({"now": 330.0, "before": 300.0, "change": 10.0,
                         "same": None}),
           savings.told({"now": 1.0, "before": None, "change": None})),
          (33.3, 0.0, None))
    check("no week before: no change, said as such",
          savings.scoreboard(this)["save"]["change"], None)
    # 17 Nov: twenty hours watched, a whole day -- but the laptop slept at
    # 19:56, an hour and a half into the four peak hours.
    slept = day(14, [dict(row("A", peak=300), watched_h=20.0,
                          watched_peak_h=1.43)])
    check("a day whose peak hours were slept through is no peak day",
          (savings.whole(slept), savings.peak_whole(slept, WINDOW)),
          (True, False))
    check("a day with all four peak hours seen is",
          savings.peak_whole(day(13, [dict(row("A"), watched_peak_h=4.0)]),
                             WINDOW), True)
    peaky = [day(n, [dict(row("A", peak=800), watched_peak_h=4.0)])
             for n in range(7, 14)] + [slept]
    check("so the usual peak day leaves it out",
          savings.scoreboard(peaky, window=WINDOW)["peak"]["now"], 800.0)
    check("and the peak page marks it",
          "1.4/4 h" in savings.peak_page("light", peaky, RATES,
                                         WINDOW), True)

    bills = pd.DataFrame([
        {"meter": "a", "period_start": "2026-10-01", "period_end":
         "2026-10-31", "units": 310.0, "amount_rs": 1.0},
        {"meter": "b", "period_start": "2026-10-01", "period_end":
         "2026-10-31", "units": 310.0, "amount_rs": 1.0},
        {"meter": "a", "period_start": "2025-11-01", "period_end":
         "2025-11-30", "units": 300.0, "amount_rs": 1.0},
        {"meter": "b", "period_start": "2025-11-01", "period_end":
         "2025-11-30", "units": 300.0, "amount_rs": 1.0},
        {"meter": "a", "period_start": "2026-09-01", "period_end":
         "2026-09-30", "units": 1.0, "amount_rs": 1.0}])
    base = savings.bill_baselines(bills, ["a", "b"], pd.Period("2026-11", "M"))
    # K-Electric's October is 7 September to 6 October: 30 days (23 Dec)
    check("the last bill and the same month a year ago, units a day",
          [(b["label"], round(b["per_day"], 1)) for b in base],
          [("Oct 2026", 20.7), ("Nov 2025", 19.4)])
    check("a month billed on only one meter is not a baseline",
          savings.bill_baselines(bills[bills["meter"] == "a"], ["a", "b"],
                                 pd.Period("2026-11", "M")), [])
    est = {"meters": {"a": 8.0, "b": 7.0}, "per_day": 15.0,
           "to": pd.Timestamp("2026-11-17 12:00", tz="UTC")}
    m = savings.scoreboard(this, est, bills)["meters"]
    # 17 November's units go on the December bill, which has no year before
    check("meters: 15 a day against 20.7 is a quarter less",
          [round(b["change"]) for b in m["bills"]], [-27])

    page = savings.scoreboard_page("light", savings.scoreboard(
        before + this, est, bills))
    check("scoreboard page: the week's total in red, the change in green",
          ("Rs 1,050" in page, "sv-chip good" in page,
           "Units a day, 140-H meters" in page), (True, True, True))
    check("and it says the meters fall with the weather too",
          "weather" in page, True)

    # ---- the peak page --------------------------------------------------
    week = [day(n, [row("Cafe", peak=810, peak_waste=81),
                    row("Hall", peak=0)]) for n in range(8, 15)]
    week[-1] = day(14, week[-1][1], so_far=True)
    pp = savings.peak_page("dark", week, RATES, WINDOW)
    check("peak page: the hours and rates in the heading",
          "6:30 pm to 10:30 pm, Rs 81 a unit (Rs 67" in pp, True)
    check("a usual day's peak cost", "Rs 810" in pp, True)
    check("six finished days in the room table, today shown apart",
          ("Rs 4,860" in pp, "so far" in pp), (True, True))
    check("a room with no AC in the peak hours is folded into one line",
          "1 more room ran no AC in the peak" in pp, True)
    check("clock: 18.5 is 6:30 pm, 22 is 10 pm",
          (savings.clock(18.5), savings.clock(22)), ("6:30 pm", "10 pm"))

    # ---- the weekly mail ------------------------------------------------
    mon = datetime(2026, 11, 23, 9, 5, tzinfo=PKT)
    check("due on Monday after nine",
          wr.due(mon, sent=None, to=["x"], tries=0), "2026-W48")
    check("not before nine", wr.due(mon.replace(hour=8), sent=None,
                                    to=["x"], tries=0), None)
    check("nor once sent that week",
          wr.due(mon, sent="2026-W48", to=["x"], tries=0), None)
    check("a laptop off on Monday sends it on Wednesday",
          wr.due(mon + timedelta(days=2), sent="2026-W47", to=["x"],
                 tries=0), "2026-W48")
    check("nobody to send to, nothing due",
          wr.due(mon, sent=None, to=[], tries=0), None)
    check("two failed tries in a week, and no more that week",
          (wr.due(mon, sent=None, to=["x"], tries=1),
           wr.due(mon, sent=None, to=["x"], tries=2)), ("2026-W48", None))
    import os
    import tempfile
    path = os.path.join(tempfile.mkdtemp(), "state.json")
    wr.mark_failed(mon, path)
    wr.mark_failed(mon, path)
    check("failures are counted per week",
          (wr.failures("2026-W48", path), wr.failures("2026-W49", path)),
          (2, 0))
    wr.mark_sent(mon, path)
    check("and a send is remembered beside them",
          wr.last_sent(path), "2026-W48")
    meters = pd.DataFrame([{"code": "a", "label": "First"},
                           {"code": "b", "label": "Ground"}])
    est.update({"from": pd.Timestamp("2026-11-10 12:00", tz="UTC"),
                "month": 450.0, "rs": 30000.0, "off_units": 375.0,
                "peak_units": 75.0})
    data = {"sb": savings.scoreboard(before + this, est, bills),
            "rates": RATES, "window": WINDOW, "est": est, "meters": meters}
    subject, html, text = wr.compose(data)
    check("subject: the week and what could have been saved",
          subject, "Disrupt Workplace weekly report, Sun 8 - Sat 14 Nov: Rs 1,050 "
          "could have been saved")
    check("mail: no SVG, no style sheet, no script -- mail-safe",
          ("<svg" in html, "<style" in html, "<script" in html),
          (False, False, False))
    check("mail: the sections are there",
          all(s in html for s in ("Could have been saved this week",
                                  "Peak hours, every room", "Day by day",
                                  "The 140-H meters", "Worth doing")), True)
    check("mail: nobody's address in it", "@" in html, False)
    check("text copy carries the figures", "Rs 1,050" in text and
          "Peak hours a day" in text, True)
    check("text copy has no markup left", "<" in text or "&nbsp;" in text,
          False)
    # A room no camera reads is a question, not a finding.
    guess = [day(n, [row("Room 18", waste=400, basis=er.ASSUMED)])
             for n in range(8, 15)]
    said = wr.tips({"sb": savings.scoreboard(guess), "rates": RATES})
    check("an unread room's tip asks rather than claims",
          "worth a look" in said[0] and "if its AC ran" in said[0], True)

    # ---- ledger_data reads rooms.yaml as the page always did ------------
    rooms = ld.rooms_frame()
    check("every room has a campus", set(rooms["campus"]) - {"unknown"},
          {"140-H", "141-C/D"})
    check("unit sizes: a list is the count", ld.unit_count(
        {"ac_tons": [2, 2], "ac_count": 9}), 2)

    # ---- a renamed room keeps its old rows (rooms.yaml was:, 17 Dec) ----
    names = ld.renamed()
    check("the ch16 room's old name is carried", names.get(
        "141 Room 32 Meeting Room (2nd floor)"), "141 Room 32 (green carpet)")
    check("every old name points at a room that exists",
          set(names.values()) <= set(rooms["room"]), True)
    check("no old name is a room's name now",
          set(names) & set(rooms["room"]), set())
    ts = lambda h: pd.Timestamp("2026-12-17 %02d:00" % h, tz="UTC")
    ev = pd.DataFrame({"room": ["A", "Old", "Old", "B", "New"],
                       "timestamp": [ts(1), ts(2), ts(5), ts(3), ts(4)],
                       "status": ["empty", "occupied", "empty", "empty",
                                  "occupied"]})
    got = ld.carry_over(ev, {"Old": "New"})
    check("old rows renamed, the new room's in time order",
          list(zip(got["room"], got["timestamp"].dt.hour)),
          [("A", 1), ("New", 2), ("New", 4), ("New", 5), ("B", 3)])
    check("latest: one row a room, the newest", list(ld.carry_over(
        ev, {"Old": "New"}, latest=True)[["room", "status"]].itertuples(
        index=False, name=None)), [("A", "empty"), ("New", "empty"),
                                   ("B", "empty")])
    check("nothing renamed: the same frame back",
          ld.carry_over(ev, {"Gone": "X"}) is ev, True)
    check("latest dict: the newer of the two names wins",
          ld.carry_over_latest({"Old": {"at": ts(5), "s": 1},
                                "New": {"at": ts(4), "s": 2}},
                               {"Old": "New"}), {"New": {"at": ts(5), "s": 1}})

    # ---- an open flap alone, before the light had to be lit (22 Dec) ----
    dec = lambda s: pd.Timestamp("2026-12-" + s, tz="Asia/Karachi"
                                 ).tz_convert("UTC")
    ev = pd.DataFrame(
        [("Flap", dec("20 08:00"), "empty", "on", 1),
         ("Flap", dec("20 11:00"), "occupied", "on", 1),
         ("Flap", dec("21 08:00"), "empty", "on", 1),
         ("Flap", dec("21 18:00"), "empty", "on", 1),
         ("Lamp", dec("20 08:00"), "empty", "on", 1)],
        columns=["room", "timestamp", "status", "ac_state", "ac_units_on"])
    got = ld.old_flaps(ev, dec("22 00:00"), {"Flap"})
    check("empty by an open flap alone: unread; with people, or since the "
          "rule, as it was", [(a, b if isinstance(b, str) else "-")
                              for a, b in zip(got["room"], got["ac_state"])],
          [("Flap", "-"), ("Flap", "on"), ("Flap", "-"), ("Flap", "on"),
           ("Flap", "on"), ("Lamp", "on")])
    check("a stretch that lasts past the rule begins again at it",
          got["timestamp"].iloc[3] == ld.FLAP_RULE, True)
    check("the window ends before the rule: no row past its end",
          len(ld.old_flaps(ev.iloc[:3], dec("21 12:00"), {"Flap"})), 3)
    check("nothing to change: the same frame back",
          ld.old_flaps(ev, None, {"Lamp room"}) is ev, True)
    check("rooms read by a display, and the checked cafes, are not in it",
          {"Mosque", "Admin Room", "141-C Cafe"} & ld.flap_rooms(), set())
    check("the rooms read by a flap are", {"141 Room 20 (1st floor)",
          "141 Room 21 (1st floor)", "140-H Reception"} <= ld.flap_rooms(),
          True)

    print()
    if FAILURES:
        print("%d failed" % len(FAILURES))
        return 1
    print("all passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
