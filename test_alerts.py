"""Check that the alerts stay quiet.

The failure that matters here is not a missed alert. It is an alert that
arrives too often, because that one ends with a filter rule in somebody's
inbox and the system switched off without anybody deciding to switch it off.
So almost everything below is a check that something is NOT said.
"""
import datetime
import sys
import types

for name, module in (
        ("cv2", types.SimpleNamespace(resize=lambda *a, **k: None,
                                      INTER_LINEAR=1)),
        ("dotenv", types.SimpleNamespace(load_dotenv=lambda: None)),
        ("psycopg2", types.SimpleNamespace(Error=Exception, connect=None)),
        ("privacy_blur", types.SimpleNamespace(DETECTOR="yolov8s.pt",
                                               count_people=lambda *a, **k: 0,
                                               people_boxes=lambda *a, **k: [],
                                               anonymize=lambda f, m: f)),
        ("test_camera", types.SimpleNamespace(build_url=lambda *a, **k: "",
                                              split_host=lambda h, default=554: (h.rsplit(":", 1)[0], int(h.rsplit(":", 1)[1])) if ":" in h else (h, default),
                                              grab=lambda *a, **k: (None, "")))):
    sys.modules.setdefault(name, module)

import alerts  # noqa: E402
from alerts import Alerter, compose  # noqa: E402
from room_loop import PKT, Room  # noqa: E402

# A Thursday evening: after hours, so the shorter wait applies.
T0 = datetime.datetime(2026, 11, 5, 21, 0, tzinfo=PKT)
FAILURES = []


def at(minutes):
    return T0 + datetime.timedelta(minutes=minutes)


def room(**kw):
    cfg = dict(name="Marketing", recorder="dvr2", channels=[3], ac="visible",
               empty_after_minutes=45)
    cfg.update(kw)
    return Room(cfg)


def check(label, got, want):
    ok = got == want
    print("%-4s %s" % ("OK" if ok else "FAIL", label))
    if not ok:
        FAILURES.append("%s: got %r, wanted %r" % (label, got, want))


def names(rooms):
    return sorted(r.name for r in rooms)


def main():
    # Nothing is said about a room that has not been empty long enough.
    a = Alerter(gather_seconds=0)
    r = room()
    r.observe(0, 1, T0)
    check("a room just gone empty is not mentioned",
          names(a.consider([r], T0)), [])

    # Once it passes the threshold, it is -- once.
    r.observe(0, 1, at(40))
    first = names(a.consider([r], at(40)))
    check("past its threshold it is mentioned", first, ["Marketing"])
    r.observe(0, 1, at(60))
    check("and not again in the same empty period",
          names(a.consider([r], at(60))), [])
    r.observe(0, 1, at(300))
    check("nor hours later, still the same period",
          names(a.consider([r], at(300))), [])

    # 22 Dec: a room empty all night, its unit switched on in the morning
    # before anybody is in -- the wait and the words count from the unit
    def day(h, m=0):
        return datetime.datetime(2026, 12, 22, h, m, tzinfo=PKT)
    a2 = Alerter(gather_seconds=0, seen_only=True)
    f = room(name="Finance")
    f.observe(0, 1, day(1, 31), ac_state="off")
    f.observe(0, 1, day(10, 22), ac_state="on")
    check("a unit only just on in a long empty room is not mentioned",
          names(a2.consider([f], day(10, 32))), [])
    f.observe(0, 1, day(10, 50), ac_state=None)      # one look unread
    f.observe(0, 1, day(11, 10), ac_state="on")
    check("  it is once it has run its own wait",
          names(a2.consider([f], day(11, 10))), ["Finance"])
    said = alerts.line_for(f, day(11, 10))
    check("  and the words say since when it is on, not only empty",
          ("ON for 48 min" in said, "on since 10:22" in said,
           "empty 9h 39m" in said), (True, True, True))
    f.observe(0, 1, day(12), ac_state="off")
    f.observe(0, 1, day(14), ac_state="on")
    check("  switched off, and on again hours later, is said again",
          names(a2.consider([f], day(15))), ["Finance"])
    # 23 Dec: told of by day and still running when the peak begins: once more
    peak = datetime.time(18, 30)
    e = Alerter(gather_seconds=0, min_gap_seconds=0, seen_only=True,
                evening=peak)
    r20 = room(name="Room 20")
    r20.observe(0, 1, day(13, 0), ac_state="on")
    r20.observe(0, 1, day(14, 10), ac_state="on")
    check("an AC left on is told of by day",
          names(e.consider([r20], day(14, 10))), ["Room 20"])
    for h, m in ((15, 0), (17, 0), (18, 29)):
        r20.observe(0, 1, day(h, m), ac_state="on")
        check("  not again at %d:%02d" % (h, m),
              names(e.consider([r20], day(h, m))), [])
    r20.observe(0, 1, day(18, 31), ac_state="on")
    check("  and once more when the peak begins and it still runs",
          names(e.consider([r20], day(18, 31))), ["Room 20"])
    r20.observe(0, 1, day(21, 30), ac_state="on")
    check("  once an evening, not every hour of it",
          names(e.consider([r20], day(21, 30))), [])
    check("  the time to act counts from the first word",
          e.open["Room 20"], day(14, 10))
    # 26 Dec: one smeared picture read "off" with the unit running on: its
    # alert was closed and the next one said "on since" that minute.
    began = r20.ac_on_since
    r20.observe(0, 1, day(21, 40), "off", "1 unit(s) read")
    r20.ac_units_on = 0
    check("  one look that says off is not believed: nothing told, unread",
          (e.closed([r20], day(21, 40)), r20.ac_state), ([], None))
    r20.observe(0, 1, day(21, 45), "on", "1 unit(s) read")
    r20.ac_units_on = 1
    check("  running at the next: the same run, the same clock",
          (r20.ac_on_since, names(e.consider([r20], day(21, 45)))),
          (began, []))
    r20.observe(0, 1, day(21, 55), ac_state="off")
    r20.observe(0, 1, day(22), ac_state="off")
    check("  and its end is told as before",
          [(n, round(m), how) for n, m, how in e.closed([r20], day(22))],
          [("Room 20", 470, "switched off")])
    late = Alerter(gather_seconds=0, min_gap_seconds=0, seen_only=True,
                   evening=peak)
    r21 = room(name="Room 21")
    r21.observe(0, 1, day(17), ac_state="on")
    r21.observe(0, 1, day(18, 10), ac_state="on")
    check("one told of twenty minutes before the peak",
          names(late.consider([r21], day(18, 10))), ["Room 21"])
    r21.observe(0, 1, day(18, 40), ac_state="on")
    check("  is not told of twice in half an hour",
          names(late.consider([r21], day(18, 40))), [])
    r21.observe(0, 1, day(20, 15), ac_state="on")
    check("  but two hours on, still in the peak, it is",
          names(late.consider([r21], day(20, 15))), ["Room 21"])

    dot = alerts.DOT
    check("Slack: one line -- the room, what, how long, since when",
          alerts.brief([f], day(15)), ":red_circle: *Finance*%sAC ON, nobody "
          "in%s1h (since 14:00)" % (dot, dot))
    check("  and when it is off", alerts.brief_closed(
        [("Finance", 18.4, "switched off")]),
        ":white_check_mark: *Finance*%sAC off%s18 min after the alert"
        % (dot, dot))
    import room_loop
    import water_tank
    check("  a recorder, and the tank", (room_loop.brief_recorders(
        {"n9": day(6, 5).timestamp()}, {"n8": 75}, {"n9": {"campus": "X"}},
        {"n9": 12}), water_tank.brief("low", {"name": "Tank", "pct": 18})),
        (":warning: *n9* (X)%s12 cameras not answering%ssince 06:05\n"
         ":white_check_mark: *n8* is back%swas off 1h 15m" % (dot, dot, dot),
         ":droplet: *Tank* \u00b7 water LOW, check the pump \u00b7 18%"))
    import night_mail
    late = room(name="Finance")
    late.observe(0, 1, day(20, 5), ac_state="on")
    late.ac_units_on = 1
    line = night_mail.brief([late], day(21, 5), {
        "assumptions": {"ac_duty": 0.5}, "rooms": {"Finance": {
            "ac_tons": [1.5], "_where": "141-D"}}})
    check("  at night with where it is and what an hour costs",
          (line.startswith(":red_circle: *Finance* (141-D)%sAC ON" % dot),
           line.endswith("/h"), "~Rs " in line, "\n" in line),
          (True, True, True, False))
    g = room(name="Left on")
    g.observe(2, 1, T0, ac_state="on")
    for m in (5, 10, 60):
        g.observe(0, 1, at(m), ac_state="on")
    check("a unit left on by those who went is worded as before",
          "and its unit is ON" in alerts.line_for(g, at(60)), True)

    # Somebody walks in and leaves again, an hour after the last mention:
    # a genuinely new empty period, but inside the two-hour cooldown. This
    # is the chair that reads as a person once an hour, and it must not
    # manufacture a fresh alert each time.
    r.observe(2, 1, at(100))
    r.observe(0, 1, at(101))
    r.observe(0, 1, at(115))          # empty 14 min; after hours that is due
    check("the new period really is due",
          r.due_for_check(at(115)), True)
    check("but inside the cooldown it is still not mentioned",
          names(a.consider([r], at(115))), [])

    # Past the cooldown, the same thing is worth saying again.
    r.observe(3, 1, at(200))
    r.observe(0, 1, at(201))
    r.observe(0, 1, at(215))
    check("past the cooldown a new period is mentioned",
          names(a.consider([r], at(215))), ["Marketing"])

    # Rooms that empty together travel together.
    a = Alerter(gather_seconds=600, min_gap_seconds=0)
    many = [room(name="Room %d" % i) for i in range(3)]
    for r in many:
        r.observe(0, 1, T0)
        r.observe(0, 1, at(40))
    check("the first room alone waits for the others",
          names(a.consider(many, at(40))), [])
    check("and they go as one list once the gathering time is up",
          names(a.consider(many, at(51))), ["Room 0", "Room 1", "Room 2"])

    # 22 Dec: seen running once, unread since: not said as if it still ran.
    a = Alerter(gather_seconds=600, min_gap_seconds=0, seen_only=True)
    lit, out, back = (room(name=n) for n in ("Unread", "Off", "Back"))
    for r in (lit, out, back):
        r.observe(0, 1, T0, "on", "1 unit(s) read")
        r.observe(0, 1, at(60), "on", "1 unit(s) read")
    check("three rooms wait for each other",
          (names(a.consider([lit, out, back], at(60))), len(a.waiting)),
          ([], 3))
    lit.observe(0, 1, at(72), None, "no unit read")
    out.observe(0, 1, at(66), "off", "1 unit(s) read")
    out.observe(0, 1, at(72), "off", "1 unit(s) read")
    back.observe(2, 1, at(72), "on", "1 unit(s) read")
    check("by the time they would go: off or people back is dropped, unread "
          "waits and is not said",
          (names(a.consider([lit, out, back], at(72))), names(a.waiting),
           a.episode), ([], ["Unread"], {}))
    lit.observe(0, 1, at(80), "on", "1 unit(s) read")
    late = names(a.consider([lit, out, back], at(80)))
    lit.observe(0, 1, at(150), "on", "1 unit(s) read")
    check("seen running again, it is said, once",
          (late or names(a.consider([lit, out, back], at(150))),
           names(a.consider([lit, out, back], at(170)))), (["Unread"], []))

    # A crowd does not wait: six rooms is enough to send at once.
    a = Alerter(gather_seconds=600, min_gap_seconds=0)
    crowd = [room(name="R%d" % i) for i in range(6)]
    for r in crowd:
        r.observe(0, 1, T0)
        r.observe(0, 1, at(40))
    check("six rooms at once do not wait out the gathering time",
          len(a.consider(crowd, at(40))), 6)

    # The floor under everything.
    a = Alerter(gather_seconds=0, min_gap_seconds=900)
    one, two = room(name="One"), room(name="Two")
    one.observe(0, 1, T0)
    two.observe(4, 1, T0)             # Two still has people in it
    one.observe(0, 1, at(40))
    check("the first send goes", names(a.consider([one, two], at(40))), ["One"])
    two.observe(0, 1, at(38))         # Two empties only now
    two.observe(0, 1, at(50))         # and passes its threshold
    check("Two really is due", two.due_for_check(at(50)), True)
    check("but a second send inside the floor does not go",
          names(a.consider([one, two], at(50))), [])
    two.observe(0, 1, at(60))         # a full fifteen minutes after the first
    check("and goes once the floor has passed",
          names(a.consider([one, two], at(60))), ["Two"])

    # A room whose unit is known OFF is the room that got it right.
    a = Alerter(gather_seconds=0)
    off = room(name="Behaving")
    off.observe(0, 1, T0, "off", "1 unit(s) read")
    off.observe(0, 1, at(60), "off", "1 unit(s) read")
    check("an empty room with its unit off is never mentioned",
          names(a.consider([off], at(60))), [])

    on = room(name="Running")
    on.observe(0, 1, T0, "on", "1 unit(s) read")
    on.observe(0, 1, at(60), "on", "1 unit(s) read")
    check("an empty room with its unit on is", names(a.consider([on], at(60))),
          ["Running"])

    # 22 Dec: the loop is restarted, the memory is not.
    import os
    import tempfile
    folder = tempfile.mkdtemp()
    said, log = (os.path.join(folder, n) for n in ("said.json", "said.csv"))
    first = Alerter(gather_seconds=0, seen_only=True)
    first.consider([on], at(60))
    first.keep(said)
    again = Alerter(gather_seconds=0, seen_only=True)
    check("a new run takes back what the last one said",
          again.take_back(said, at(70)), 1)
    check("and does not say it again",
          names(again.consider([on], at(200))), [])
    check("  (one that remembers nothing would)", names(Alerter(
        gather_seconds=0, seen_only=True).consider([on], at(200))),
        ["Running"])
    on.observe(0, 1, at(210), "off", "1 unit(s) read")
    on.observe(0, 1, at(212), "off", "1 unit(s) read")
    check("switched off after the restart: told, by the first message's time",
          [(n, round(m), how) for n, m, how in again.closed([on], at(212))],
          [("Running", 152, "switched off")])
    late = Alerter(seen_only=True)
    check("a day later it is forgotten", (late.take_back(
        said, at(60 + 25 * 60)), late.open), (0, {}))
    with open(said, "w") as fh:
        fh.write("{half a fi")
    check("a damaged file, or none, is nothing said", [
        Alerter().take_back(p, at(70)) for p in (said, said + "x")], [0, 0])
    first.unsaid([on])
    check("a message that did not go leaves nothing behind",
          (first.episode, first.last_said, first.open), ({}, {}, {}))
    lit = room(name='The "Lab"')
    lit.observe(0, 1, T0, "on", "2 unit(s) read")
    alerts.log_said([lit], at(60), log)
    with open(log, encoding="utf-8") as fh:
        rows = fh.read().splitlines()
    check("each alert that went out is a line", (rows[0], rows[1].startswith(
        "2026-11-05 22:00,\"The 'Lab'\",2026-11-05 21:00,"), len(rows)),
        ("said_at,room,on_since,units_on", True, 2))

    # Server rooms and rooms with no unit never appear.
    a = Alerter(gather_seconds=0)
    never = room(name="UPS Room", alert="never", empty_after_minutes=None)
    plain = room(name="Cafe Stairs", ac="none")
    for r in (never, plain):
        r.observe(0, 1, T0)
        r.observe(0, 1, at(600))
    check("a room cooled on purpose is never mentioned",
          names(a.consider([never, plain], at(600))), [])

    # What the mail says, which is as much the product as when it is sent.
    unknown = room(name="Board Room")
    unknown.observe(0, 1, T0)
    unknown.observe(0, 1, at(50))
    subject, body = compose([unknown], at(50))
    check("the subject says it is after hours",
          subject.startswith("[after hours]"), True)
    check("and does not claim cooling it cannot see",
          "cooled" in subject, False)
    check("the body asks rather than asserts",
          "has not been calibrated" in body, True)
    check("and says what the numbers are not",
          "electricity meter" in body, True)

    running = room(name="Board Room")
    running.observe(0, 1, T0, "on", "1 unit(s) read")
    running.observe(0, 1, at(50), "on", "1 unit(s) read")
    subject, body = compose([running], at(50))
    check("with a unit known on, the subject says cooled",
          "cooled" in subject, True)
    check("and the body says switch it off", "Switch it off" in body, True)

    hidden = room(name="Basement Meeting Room", ac="hidden")
    hidden.observe(0, 1, T0)
    hidden.observe(0, 1, at(50))
    _, body = compose([hidden], at(50))
    check("a room whose unit no camera sees says so",
          "not in any camera" in body, True)

    # 3 Dec: the loop closed. Only a unit a camera SEES on is mentioned,
    # and the mail is followed by "done" when the camera sees it off.
    from alerts import compose_closed
    a = Alerter(gather_seconds=0, min_gap_seconds=0, seen_only=True)
    seen = room(name="Seen")
    unread = room(name="Unread")
    seen.observe(0, 1, T0, "on", "1 unit(s) read")
    seen.observe(0, 1, at(60), "on", "1 unit(s) read")
    unread.observe(0, 1, T0)
    unread.observe(0, 1, at(60))
    check("seen only: a unit nobody reads is never mentioned",
          names(a.consider([seen, unread], at(60))), ["Seen"])
    check("  and the room stays open until the camera sees it off",
          a.closed([seen], at(70)), [])
    seen.observe(0, 1, at(73), "off", "1 unit(s) read")
    seen.observe(0, 1, at(78), "off", "1 unit(s) read")
    done = a.closed([seen], at(78))
    check("  the camera sees it off: done, 18 min after the mail",
          [(n, round(m), how) for n, m, how in done],
          [("Seen", 18, "switched off")])
    check("  and only once", a.closed([seen], at(90)), [])
    subject, body = compose_closed(done, at(78))
    check("  the second mail says what happened and how fast",
          (subject, "switched off, 18 min after the alert" in body),
          ("Done: Seen", True))
    back = Alerter(gather_seconds=0, min_gap_seconds=0, seen_only=True)
    busy = room(name="Busy")
    busy.observe(0, 1, T0, "on", "1 unit(s) read")
    busy.observe(0, 1, at(60), "on", "1 unit(s) read")
    back.consider([busy], at(60))
    busy.observe(3, 1, at(65), "on", "1 unit(s) read")
    check("  people coming back closes it too",
          [h for _, _, h in back.closed([busy], at(65))], ["people came back"])

    check_night_mail()

    print()
    if FAILURES:
        print("%d FAILURE(S):" % len(FAILURES))
        for line in FAILURES:
            print("  %s" % line)
        return 1
    print("all checks passed")
    return 0


def check_night_mail():
    """17 Dec (Shamroze): from the evening's peak to 10:00 the alert carries
    each room's picture, its cost an hour and the saving by morning, to
    NIGHT_ALERT_TO too. The money parts here; the picture in test_ac_detect."""
    import os
    import night_mail as nm
    a = {"tariff_rs_per_kwh": 67, "peak_rs_per_kwh": 81, "peak_start": "18:30",
         "peak_end": "22:30", "ac_duty": 0.5, "unit_kw": 1.2,
         "kw_per_ton": 1.0}
    day = datetime.datetime(2026, 12, 17, tzinfo=PKT)

    def t(h, m=0, d=0):
        return day + datetime.timedelta(days=d, hours=h, minutes=m)
    check("night window: 18:30 (the peak) to 10:00",
          [nm.in_window(t(*x), a) for x in ((18, 29), (18, 30), (23, 0),
                                            (3, 0), (9, 59), (10, 0),
                                            (14, 0))],
          [False, True, True, True, True, False, False])
    check("the rate: peak 18:30-22:30, else off-peak",
          [nm.rate_at(t(*x), a) for x in ((18, 29), (18, 30), (22, 29),
                                          (22, 30))], [67, 81, 81, 67])
    check("the morning: tomorrow's 10:00 in the evening, today's after "
          "midnight", (nm.until_morning(t(21)), nm.until_morning(t(2))),
          (t(10, d=1), t(10)))
    # 1.2 kW x 0.5 from 22:00 to 10:00: 0.5 h at 81, 11.5 h at 67
    check("the saving by morning, each quarter hour at its own rate",
          round(nm.cost(1.2, t(22), t(10, d=1), a), 1),
          round(0.6 * (0.5 * 81 + 11.5 * 67), 1))
    check("a unit's kW from its tons, the units seen running",
          (nm.room_kw({"ac_tons": [2, 2, 2]}, 2, a),
           nm.room_kw({}, None, a)), ((4.0, 2), (1.2, 1)))
    r = room(name="Room 9", ac="visible")
    r.observe(0, 1, t(21), "on", "1 unit(s) read")
    r.observe(0, 1, t(21, 30), "on", "1 unit(s) read")
    r.ac_units_on = 1
    f = nm.facts(r, t(21, 30), {"ac_count": 2}, a, "140-H, First floor")
    lines = nm.lines_for(f, t(21, 30), a)
    check("the words: room and place, empty since, 1 of 2 running, Rs an "
          "hour at the peak rate, the saving by tomorrow's 10:00",
          (lines[0], "since 21:00 (30 min)" in lines[1],
           "1 of 2 units" in lines[1], "Rs 49 an hour" in lines[2],
           "peak rate Rs 81" in lines[2], "10:00 tomorrow" in lines[3]),
          ("Room 9 - 140-H, First floor", True, True, True, True, True))
    old = {k: os.environ.get(k) for k in ("NIGHT_ALERT_TO", "ALERT_TO",
                                          "RECEIVER_EMAIL")}
    try:
        os.environ["NIGHT_ALERT_TO"] = "a@x.com, B@x.com"
        os.environ["RECEIVER_EMAIL"] = "b@x.com,c@x.com"
        os.environ.pop("ALERT_TO", None)
        check("to: NIGHT_ALERT_TO and the usual, each address once",
              nm.recipients(), ["a@x.com", "B@x.com", "c@x.com"])
    finally:
        for k, v in old.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
    src = open("room_loop.py", encoding="utf-8").read()
    check("the loop: in the window the mail is night_mail's, with pictures "
          "blurred by the loop's model, and the plain one if that fails",
          ("night_mail.in_window(" in src,
           "anonymize(f, model, keep=keep))" in src,
           "deliver(subject, body, to=to,\n" in src and
           "pictures=pictures, brief=short)" in src), (True, True, True))
    import email.message
    import alerts
    sent = []

    class Fake:
        def __init__(self, *a, **k):
            pass

        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

        def login(self, *a):
            pass

        def send_message(self, m):
            sent.append(m)
    real = alerts.smtplib.SMTP_SSL
    alerts.smtplib.SMTP_SSL = Fake
    keep = {k: os.environ.get(k) for k in ("SENDER_EMAIL", "APP_PASSWORD",
                                           "SLACK_BOT_TOKEN", "SLACK_CHANNEL")}
    os.environ.update(SENDER_EMAIL="a@b.c", APP_PASSWORD="x")
    os.environ.pop("SLACK_BOT_TOKEN", None)
    try:
        alerts.deliver("s", "b", to=["x@y.z"], pictures=[("a.jpg", b"\xff")])
    finally:
        alerts.smtplib.SMTP_SSL = real
    m = sent[0] if sent else email.message.EmailMessage()
    check("deliver attaches the pictures",
          [p.get_filename() for p in m.iter_attachments()], ["a.jpg"])

    # 18 Dec: Kaspersky cuts Gmail at login on the laptop -- Slack instead,
    # the pictures uploaded, and a Slack that worked is a success even when
    # the mail fails
    calls = []

    class R:
        status_code = 200

        def __init__(self, d):
            self.d = d

        def json(self):
            return self.d

    def post(url, **k):
        calls.append((url.rsplit("/", 1)[-1], k))
        if url.endswith("getUploadURLExternal"):
            return R({"ok": True, "upload_url": "https://files.example/u",
                      "file_id": "F1"})
        return R({"ok": True})
    os.environ.update(SLACK_BOT_TOKEN="xoxb-test", SLACK_CHANNEL="C1")
    n = alerts.slack_post("Subj", "Body", [("a.jpg", b"\xff\xd8")], post=post)
    done = calls[-1][1]["data"]
    check("slack: upload url, the bytes, then the post with the text",
          (n, [c[0] for c in calls], done["channel_id"],
           done["initial_comment"], '"id": "F1"' in done["files"],
           calls[0][1]["headers"]["Authorization"]),
          (1, ["files.getUploadURLExternal", "u",
               "files.completeUploadExternal"], "C1",
           "*Subj*", True, "Bearer xoxb-test"))
    calls.clear()
    alerts.slack_post("S", "B", post=post)
    calls.clear()
    alerts.slack_post("S", "B", post=post, brief="short")
    check("slack: a brief is all that is shown",
          calls[0][1]["json"]["text"], "short")
    calls.clear()
    alerts.slack_post("S", "B", post=post)
    check("slack: no picture is one message",
          (calls[0][0], calls[0][1]["json"]), ("chat.postMessage",
                                               {"channel": "C1",
                                                "text": "*S*\nB"}))

    class Cut(Fake):
        def login(self, *a):
            raise alerts.smtplib.SMTPServerDisconnected("cut")
    real_post = alerts.slack_post
    alerts.slack_post = lambda s, b, p=None: 1
    alerts.smtplib.SMTP_SSL = Cut
    real_smtp = alerts.smtplib.SMTP
    alerts.smtplib.SMTP = Cut
    try:
        n = alerts.deliver("s", "b")
    finally:
        alerts.slack_post = real_post
        alerts.smtplib.SMTP_SSL, alerts.smtplib.SMTP = real, real_smtp
    check("slack reached, mail cut: still sent", (n, alerts.configured()),
          (1, True))
    for k, v in keep.items():
        if v is None:
            os.environ.pop(k, None)
        else:
            os.environ[k] = v


if __name__ == "__main__":
    sys.exit(main())
