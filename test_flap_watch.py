"""flap_watch.py: an AC whose flap was seen to open in an empty room is told
of even where no camera shows its light; one always open never is."""
import datetime
import os
import sys
import tempfile

import test_alerts  # noqa: F401  (its stand-ins for the cameras' libraries)
import alerts
import flap_watch
import night_mail
from room_loop import PKT, Room

T0 = datetime.datetime(2026, 12, 23, 22, 45, tzinfo=PKT)
BAD = []


def at(m):
    return T0 + datetime.timedelta(minutes=m)


def check(label, got, want=True):
    ok = got == want
    print("%-4s %s" % ("OK" if ok else "FAIL", label))
    if not ok:
        BAD.append(label)
        print("       got %r, wanted %r" % (got, want))


def room():
    r = Room(dict(name="Cafe", recorder="dvr2", channels=[3], ac="visible",
                  empty_after_minutes=45))
    r.ac_detail = "1 more not read this time"
    return r


def night(seen, minutes, alerter=None, watch=None):
    """An empty room seen every five minutes: when it was told of."""
    w, r = watch or flap_watch.FlapWatch(), room()
    a = alerter or alerts.Alerter(gather_seconds=0, seen_only=True)
    said = []
    for m in range(0, minutes, 5):
        r.observe(0, 1, at(m), None, "1 more not read this time")
        r.flap_since, r.flaps_shut = w.step("Cafe", {"u": seen(m)}, at(m))
        said += [m for _ in a.consider([r], at(m))]
    return said, a, r, w


def main():
    said, a, r, w = night(lambda m: m >= 10, 500)
    check("a flap seen to open in an empty room is told of, once",
          len(said), 1)
    check("  no sooner than any other alert", said[0] >= 20 and said[0] <= 60)
    check("one open since before anybody looked is never told of",
          night(lambda m: True, 500)[0], [])
    check("nor one that stays shut", night(lambda m: False, 500)[0], [])
    check("nor one look at an open flap", night(
        lambda m: m == 60, 500)[0], [])
    check("nor while it cannot be read", night(
        lambda m: False if m < 10 else None, 500)[0], [])
    line = alerts.room_brief(r, at(495))
    check("Slack says it looks on, and to check", "looks ON" in line
          and "please check" in line and "AC ON" not in line)
    check("the mail's line says the same", "looks ON" in alerts.line_for(
        r, at(495)))
    f = night_mail.facts(r, at(495), {"ac_tons": [2.5]}, {})
    check("no rupees are put on it at night", any(
        "Rs" in x for x in night_mail.lines_for(f, at(495))), False)
    check("  nor in its picture's words", "please check" in " ".join(
        str(x) for x in night_mail.picture_lines(f, at(495))))
    r.flap_since, r.flaps_shut = w.step("Cafe", {"u": False}, at(500))
    check("the flap seen shut closes it: switched off",
          [x[2] for x in a.closed([r], at(500))], ["switched off"])
    c = room()
    c.ac_units_on, c.ac_detail = 0, ("3 unit(s) read off; 2 more in the room"
                                     " cannot be seen")
    check("a room with units in no camera: all it reads off is off",
          alerts.seen_off(c))
    c.ac_detail += " and 1 more not read this time"
    check("  but not with one unread", alerts.seen_off(c), False)
    p = os.path.join(tempfile.mkdtemp(), "f.json")
    w = flap_watch.FlapWatch(p)
    w.step("Cafe", {"u": False}, at(0))
    w.step("Cafe", {"u": True}, at(5))
    w.keep()
    got = flap_watch.FlapWatch(p).step("Cafe", {"u": True}, at(10))
    check("a restart does not forget it", got, (at(5), False))
    week = flap_watch.FlapWatch()
    week.step("Cafe", {"u": False}, at(0))
    late = at(60 * 24 * 8)
    week.step("Cafe", {"u": True}, late)
    check("a flap last seen shut over a week ago says nothing", week.step(
        "Cafe", {"u": True}, late + datetime.timedelta(minutes=5))[0], None)
    print("\n%d wrong" % len(BAD))
    return 1 if BAD else 0


if __name__ == "__main__":
    sys.exit(main())
