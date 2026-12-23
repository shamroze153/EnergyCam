"""One screen for the CEO (ceo_view.py).

The issues here are facility_manager's own, made by its rules from a small
ledger, so its words and owners changing shows here first.

    python test_ceo_view.py
"""
import html
import re
import sys
from datetime import date, timedelta

import pandas as pd

import campus_bills
import ceo_view as cv
import savings
import facility_manager as fm
import trust_view

fails = []


def check(what, got, want=True):
    ok = got == want
    print("%s  %s%s" % ("ok  " if ok else "FAIL", what,
                        "" if ok else "  got %r, want %r" % (got, want)))
    if not ok:
        fails.append(what)


def T(text):
    return pd.Timestamp("2026-12-" + text, tz="Asia/Karachi")


H, CD, R20 = "140-H", "141-C/D", "141 Room 20 (1st floor)"
NOW = T("22 15:00")


def row(room, campus, rs=0.0, read_h=12.0, watched=24.0):
    """A room's line of a day's AC ledger. est_waste_rs is the all-units
    estimate: it must never reach the screen."""
    return {"room": room, "campus": campus, "floor": "1st floor", "units": 2,
            "read": 1 if read_h else 0, "rs": 900.0, "seen_waste_rs": rs,
            "est_waste_rs": 7777.0, "ac_read_h": read_h, "watched_h": watched}


def ledger(cafe=(100.0, 90.0), r20=(0.0, 400.0), watched=24.0):
    """8 to 22 Dec. The cafe's AC was read all along; Room 20's from the 17th;
    nobody reads Room 9's."""
    out = []
    for k in range(15):
        d = date(2026, 12, 8) + timedelta(days=k)
        now = k >= 7
        out.append((d, [
            row("Cafe", H, cafe[now], watched=watched),
            row(R20, CD, r20[d.day >= 17], 20.0 if d.day >= 17 else 0.0,
                watched),
            row("141 Room 9", CD, 0.0, 0.0, watched)], d.day == 22))
    return out


def graded(room, since, **over):
    return dict({"room": room, "floor": "1st floor", "level": "Red",
                 "has_unit": True, "alerts": True, "ac_state": "on",
                 "empty_since": since}, **over)


def camp(name, days, rooms=(), live=None, extra=()):
    """A campus as the dashboard has it: its last seven days, today in them."""
    mine = [(d, [r for r in rows if r["campus"] == name], so)
            for d, rows, so in days[-7:]]
    kw = {r: x["rs_hour"] / 67.0 for r, x in (live or {}).items()
          if x.get("rs_hour")}
    return {"name": name, "live": live or {}, "issues":
            fm.energy_now(rooms, kw, 67.0, NOW) + fm.energy_recurring(mine)
            + list(extra)}


print("-- the week, and the week before it")
days = ledger()
w = cv.week(days, [H, CD])
check("seen waste of the seven finished days, each campus; not today, not the "
      "all-units estimate", (w["camps"], w["days"], w["whole"]),
      ([(H, 630.0), (CD, 2000.0)], 7, 7))
t = cv.trend(days)
check("beside the last week only the room read in both: not four times worse, "
      "the same", (t["rooms"], round(t["now"]), round(t["before"]), t["word"]),
      (1, 630, 700, "same"))
check("a third less is better, a third more is worse, a few rupees are neither",
      [cv.trend(ledger(c))["word"] for c in ((100, 60), (60, 100), (5, 9))],
      ["better", "worse", "none"])
check("a room read for an hour or two in a week is not compared", savings.read_rooms(
    [(None, [row("A", H, read_h=6.9), row("B", H, read_h=7.0)], False)]), {"B"})
check("the laptop off half of each day: no comparison, and the week says how "
      "much of it was watched", (cv.trend(ledger(watched=11.0)), cv.week(
          ledger(watched=11.0), [H])["whole"]), (None, 0))
check("no finished day, or none at all: nothing is made up", (
    cv.week(days[-1:], [H]), cv.trend(days[-1:]), cv.week(None, [H]),
    cv.trend(None)), (None,) * 4)
check("a campus whose ACs nobody read is not at nothing", cv.week(
    [(d, [row("X", CD, 0.0, 0.0)], False) for d, _, _ in days], [CD])["camps"],
    [(CD, None)])

print("-- the things to do")
live = {R20: {"since": T("22 11:01"), "rs_hour": 33.5, "left": 660.0}}
on = [graded(R20, T("21 21:49"))]
hall = {"Hall": {"since": T("21 23:30"), "rs_hour": 40.0, "left": 700.0}}
both = [camp(H, days, [graded("Hall", T("21 20:00"))], hall),
        camp(CD, days, on, live)]
got = cv.todo(both, NOW, days=days)
check("dearest first, a room once", [(x["place"], x["campus"], round(x["rs"]),
                                      x["per"]) for x in got],
      [("Room 20 (1st floor)", CD, 2000, "in 7 days"),
       ("Hall", H, 700, "by morning"), ("Cafe", H, 630, "in 7 days")])
check("  the rooms' rupees are parts of the week's, never more than it",
      (sum(x["rs"] for x in got if x["per"] == "in 7 days"),
       sum(rs for _, rs in w["camps"])), (2630.0, 2630.0))
check("  since when the unit is on with nobody in, not since the room emptied",
      [x["on"] for x in got], ["11:01", "21 Dec 23:30", None])
check("  left on again and again: on how many days",
      got[2]["what"], "Left on with nobody in, on 7 of the last 7 days")
def ran(hours):
    """An hour at Rs 34 in each of these clock hours."""
    return dict(row(R20, CD, 34.0 * len(hours), 20.0), empty_on_h=float(
        len(hours)), hourly=[(34.0, 34.0) if h in hours else (0.0, 0.0)
                             for h in range(24)])


one = [(d, [ran(range(13, 24) if d.day == 20 else range(0, 18)
                if d.day == 21 else ())], so) for d, _, so in days]
x = cv.todo([camp(CD, one)], NOW, days=one)[0]
check("  one run through a midnight is one, with its hours: hours x rupees an "
      "hour is what it cost", (x["what"], round(x["rs"]), x["per"]),
      ("Left on 29 h with nobody in, in one stretch", 29 * 34, "in 7 days"))
check("  what to do, and whose job it is by the facility manager",
      [(x["do"], x["owner"]) for x in got], [
          ("Switch it off, then set an off time", "Facilities"),
          ("Switch it off", "Facilities"), ("Set an off time", "Facilities")])
six = [(d, [row("R%d" % k, H, 50.0 + k) for k in range(6)], so)
       for d, _, so in days]
check("never more than three", [x["place"] for x in cv.todo(
    [camp(H, six)], days=six)],
      ["R5", "R4", "R3"])
check("  a room on now is among them, however cheap: the sentence says it is",
      [(x["place"], x["on"]) for x in cv.todo([camp(
          H, six, [graded("R0", T("22 13:00"))], {"R0": {
              "since": T("22 13:10"), "rs_hour": 9.0, "left": 170.0}})], NOW,
          days=six)],
      [("R5", None), ("R4", None), ("R0", "13:10")])
check("  tonight dearer than its whole week: tonight's is told", [
    (round(x["rs"]), x["per"]) for x in cv.todo([camp(CD, ledger(r20=(
        0.0, 25.0)), on, live)], NOW, days=ledger(r20=(0.0, 25.0)))],
    [(660, "by morning")])
gone = [dict(i, state={"status": "dismissed"}) for i in both[1]["issues"]]
check("what management dismissed is not asked again, nor counted", (
    [x["place"] for x in cv.todo([dict(both[1], issues=gone)], NOW)],
    cv.figures([dict(both[1], issues=gone)], days, NOW, 1.0)["now"]),
    ([], {"rooms": 0, "rs_hour": None}))
down = fm.monitoring(1.0, [
    {"room": r, "status": "unknown", "since": T("22 14:05")}
    for r in ("A", "B")], {"A": ("nvr9",), "B": ("nvr9",)}, NOW)
got = cv.todo([camp(H, days, extra=down)], NOW, days=days)
check("a recorder down has no rupees: after them, in plain words, IT's",
      [(x["place"], x["what"], x["owner"], x["rs"]) for x in got[1:]],
      [("Cameras", "A recorder is down since 14:05: its rooms are not seen",
        "IT", None)])
silent = fm.monitoring(42.0, [], {}, NOW)
got = cv.todo([camp(c, days, extra=silent) for c in (H, CD)], NOW,
              days=days)
check("the cameras silent: first, and once for both campuses",
      [(x["place"], x["campus"]) for x in got],
      [("Cameras", ""), ("Room 20 (1st floor)", CD), ("Cafe", H)])

print("-- the verdict")
f = cv.figures(both, days, NOW, 1.0, campus_bills.forecast(
    campus_bills.load()), trust_view.load(), (52, 143))
check("empty rooms being cooled, and an hour of them",
      (f["now"], re.sub("<[^>]+>", "", cv.verdict(f))),
      ({"rooms": 2, "rs_hour": 73.5}, "Two empty rooms are being cooled right "
       "now, at about Rs&nbsp;74&nbsp;an&nbsp;hour."))
one = cv.figures([camp(CD, days, on, {R20: {"since": T("22 11:01")}})], days,
                 NOW, 1.0)
check("a cost not known is not said", cv.verdict(one),
      '<b class="bad">One empty room</b> is being cooled right now.')
half = cv.figures([camp(CD, days, on + [graded("Hall", T("21 20:00"))], live)],
                  days, NOW, 1.0)
check("  nor a sum that leaves one of the rooms out", half["now"],
      {"rooms": 2, "rs_hour": None})
none = cv.figures([camp(H, days)], days, NOW, 1.0)
check("none: only what a camera sees is claimed", cv.verdict(none),
      "No camera sees an empty room being cooled right now.")
check("the cameras silent, or never heard of: right now is not known", [
    re.sub("<[^>]+>", "", cv.verdict(cv.figures(both, days, NOW, m)))
    for m in (42.0, None)], [
        "The cameras have been silent for 42 min, so right now is not known.",
        "The cameras have not reported yet, so right now is not known."])

print("-- the screen")
TAGS = ("div", "span", "b", "i", "small", "style")


def shut(h):
    return [t for t in TAGS if len(re.findall("<%s[ >]" % t, h))
            != h.count("</%s>" % t)]


def words(h):
    """What the reader sees, tags and style out."""
    h = re.sub(r"<style>.*?</style>", "", h, flags=re.S)
    return re.sub(r"\s+", " ", html.unescape(re.sub("<[^>]+>", " ", h)))


for mode in ("light", "dark"):
    h = cv.page(mode, f)
    x = words(h)
    check("%s: every tag closes" % mode, shut(h), [])
    check("  the figure, and the parts that add up to it", all(p in x for p in (
        "Rs 2,630", "last 7 days (estimate)", "140-H Rs 630",
        "141-C/D Rs 2,000")))
    check("  what to do, what it costs and whose it is", all(p in x for p in (
        "Three things to do estimated cost", "Room 20 (1st floor) 141-C/D",
        "Rs 2,000 in 7 days", "Rs 700 by morning", "On since 11:01 with nobody "
        "in",
        "Facilities")))
    check("  better or not, next bills in lakh, how right", all(
        p in x for p in ("About the same", "Rs 630", "Rs 700", "Estimates, for "
                         "the room cameras read in both weeks", "foreseen",
                         "lakh", "from past bills, usually within",
                         "People ", "Rupees "
                         "estimated", "Counts the 52 of 143 ACs")))
    check("  the estimate of the units nobody reads is nowhere",
          "7,777" in x or "54,439" in x, False)
check("a gate's accuracy is not this screen's", "Gate" in words(
    cv.page("light", f)), False)
check("no script, no link, no picture, no line markdown takes for code",
      [p in cv.page("dark", f) for p in ("<script", "<a ", "<img", "\n    ")],
      [False] * 4)
h = cv.page("light", f, "?theme=light&x=<b>")
check("the way back, where the page gives one, escaped", (
    '<a class="cv-back" target="_self" href="?theme=light&amp;x=&lt;b&gt;">' in h,
    words(h).endswith("All pages "), shut(h)), (True, True, []))
month = cv.figures([camp(H, days), camp(CD, days)], days, NOW, 1.0)
check("one unit for all: said once, over the column", (
    words(cv.page("light", month)).count("in 7 days"), "spent in the same 7 "
    "days" in words(cv.page("light", month))), (0, True))

print("-- figures that are missing")
bare = words(cv.page("light", cv.figures([{"name": H}], None, NOW)))
check("nothing known: it says so, and no rupees, bill or \"nothing to do\"",
      ["not known: no finished day was watched" in bare, "Too early to say"
       in bare] + [p in bare for p in ("Rs", "K-Electric", "to do",
                                       "How right")],
      [True, True] + [False] * 4)
calm = words(cv.page("light", cv.figures([camp(H, ledger((0, 0)))], ledger(
    (0, 0), (0, 0)), NOW, 1.0)))
check("nothing left on, and watched: that is \"nothing to do\", and Rs 0",
      ("Nothing to do" in calm, "Rs 0" in calm, "Next to nothing" in calm),
      (True, True, True))
part = dict(f, week=dict(f["week"], whole=5, camps=[(H, None), (CD, 2000.0)]))
check("a campus not read, a week half watched: said, not filled in", all(
    p in words(cv.page("light", part)) for p in (
        "140-H not read", "Rs 2,000", "last 7 days, 5 of them watched whole")))
bill = {"month": "2026-12", "rs": 1146850.0, "miss": None}
check("a bill never tried on past months says only that it is an estimate",
      ("Rs 11.5 lakh Estimates: 140-H from past bills." in words(cv.page(
          "light", dict(f, bills=[(H, bill)])))))
two = words(cv.page("light", dict(f, bills=[
    (H, {"month": "2027-01", "rs": 541600.0, "miss": None, "by": "meters"}),
    ("141-C/D", {"month": "2026-12", "rs": 1818392.0, "miss": 3.5})])))
check("  two campuses waiting for different months say which, and how each "
      "is known", [p in two for p in (
          "The next bills", "140-H, Jan Rs 5.4 lakh", "141-C/D, Dec Rs 18.2 "
          "lakh", "140-H by its meters; 141-C/D from past bills, usually "
          "within 4%")], [True] * 4)

odd = [dict(both[0], name="<i>H</i>", issues=[dict(
    both[1]["issues"][0], owner="<b>Us", where={"room": "141 <script>x"})])]
h = cv.page("light", dict(cv.figures(odd, days, NOW, 1.0), when="<u>now"))
check("names are escaped", ([p in h for p in ("<script", "<u>", "<i>H", "<b>Us",
                                              "&lt;script&gt;x")], shut(h)),
      ([False] * 4 + [True], []))
check("no Streamlit, no database, no OpenCV",
      {"streamlit", "psycopg2", "cv2"} & set(sys.modules), set())


def light(c):
    v = [int(c[k:k + 2], 16) / 255.0 for k in (1, 3, 5)]
    v = [x / 12.92 if x <= 0.03928 else ((x + 0.055) / 1.055) ** 2.4 for x in v]
    return 0.2126 * v[0] + 0.7152 * v[1] + 0.0722 * v[2]


def contrast(a, b):
    a, b = sorted((light(a), light(b)))
    return (b + 0.05) / (a + 0.05)


from overview import TOKENS  # noqa: E402

inks = [dict(re.findall(r"--(\w+):(#\w{6})", r)) for r in re.findall(
    r"\.cv(?:\.dk)?\{([^}]*)\}", cv.CSS)[:2]]
check("the red, the green and the small print read on a card, both themes", [
    contrast(c, TOKENS[m]["s1"]) >= 4.5 for m, ink in zip(
        ("light", "dark"), inks) for c in (ink["bad"], ink["ok"],
                                           TOKENS[m]["t2"])], [True] * 6)

print()
print("%d failed" % len(fails) if fails else "all passed")
raise SystemExit(1 if fails else 0)
