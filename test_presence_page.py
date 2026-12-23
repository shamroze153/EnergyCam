"""The Presence page's front (presence_page.py), and who gets a camera day.

    python test_presence_page.py
"""
import re
from datetime import datetime, timedelta

import pandas as pd

import overview as ov
import presence_page as pp
import productivity_view as pv

fails = []


def check(what, got, want=True):
    ok = got == want
    print("%s  %s%s" % ("ok  " if ok else "FAIL", what,
                        "" if ok else "  got %r, want %r" % (got, want)))
    if not ok:
        fails.append(what)


TODAY = "2026-12-21"                                  # a Monday
DAYS = [d.strftime("%Y-%m-%d") for d in pd.date_range("2026-12-07",
                                                      "2026-12-18")
        if d.dayofweek < 5]


def day(d, a, b, how="desk"):
    t = datetime.strptime(d, "%Y-%m-%d")
    return {"first_in": t + timedelta(hours=a),
            "last_out": t + timedelta(hours=b) if b else None,
            "inside_min": 60.0 * (b - a) if b else 0.0, "closed": bool(b),
            "source": "camera", "how": how}


def person(k, days=None, dept="Tech", seen=(), board=None, **more):
    days = days or {}
    return dict({"eid": k, "id": k, "name": "Name %s" % k, "role": "Engineer",
                 "dept": dept, "bu": "B", "photo": "", "days": days,
                 "seen_days": sorted(set(seen) | set(days)), "board": board,
                 "staff": "office", "attendance": 80, "desk": None,
                 "activity": None, "act": None, "hours": None}, **more)


print("-- a person over the page's days")
a = person("1", {d: day(d, 10, 18) for d in DAYS})
b = person("2", {d: day(d, 11, 15, "faces") for d in DAYS[:4]})
c = person("3", {DAYS[0]: day(DAYS[0], 11, 0, "seen")}, seen=[DAYS[1]])
z = person("4")
es = [z, c, b, a]
st, days = pp.stats(es, TODAY)
check("the page's days are the working days seen, never today", days, DAYS)
check("hours known: first to last seen, a day",
      (st["1"]["level"], st["1"]["hours"], st["1"]["in"], st["1"]["out"]),
      ("hours", 8.0, 10.0, 18.0))
check("by face alone: hours, but no arrival or leaving",
      (st["2"]["level"], st["2"]["hours"], st["2"]["in"]), ("hours", 4.0,
                                                            None))
check("named on two days, hours not known", (st["3"]["level"],
                                             st["3"]["seen"],
                                             st["3"]["hours"]),
      ("some", 2, None))
check("never seen is a level of its own", st["4"]["level"], "none")
check("  and its days say not seen, never away",
      {h for _, h, _ in st["4"]["bars"]}, {"no"})
check("the best known first", [e["eid"] for e in pp.order(es, st)],
      ["1", "2", "3", "4"])
check("a day hardly anybody was seen on is not the page's",
      pp.page_days([person(str(i), {d: day(d, 10, 18) for d in DAYS[:3]})
                    for i in range(20)] + [person(
                        "x", {DAYS[5]: day(DAYS[5], 10, 18)})], TODAY),
      DAYS[:3])
check("no people, no page", (pp.page_days([], TODAY), pp.top_html(
    "light", [], {}, [], TODAY, "140-H")), ([], ""))

print("-- what it says")
top = pp.top_html("light", es, st, days, TODAY, "140-H", "21 Dec 22:00", 2)
check("how many have known hours, of how many",
      "<b>50%</b>" in top and "2 of 4 with known hours" in top)
check("  and every level by its count", all(
    "<u>%d</u>" % n in top for n in (2, 1)))
check("before anybody is in, the last working day -- never a big 0",
      ("Seen on Friday, 18 Dec" in top, "Seen today" in top, "so far" in top,
       "<b>1</b><span>of 4" in top), (True, False, False, True))
early = [dict(e, seen_days=e["seen_days"] + [TODAY]) if e is a else e
         for e in es]
now_ = pp.top_html("light", early, st, days, TODAY, "140-H")
check("  with the first person seen, today",
      ("Seen today" in now_, "so far" in now_, "<b>1</b><span>of 4" in now_),
      (True, True, True))
hist = [{"day": d, "desk_min": 240.0} for d in DAYS]
desk_ = {"code": "x.1-1", "history": hist,
         "places_days": {d: {"desk": 240.0} for d in DAYS}}
morn = dict(desk_, history=hist + [{"day": TODAY, "desk_min": 0.0}],
            places_days=dict(desk_["places_days"], **{TODAY: {"unknown": 9.0}}))
check("a day just begun takes no whole day's place",
      len(pv.day_shares(dict(a, board=morn))),
      len(pv.day_shares(dict(a, board=desk_))))
check("no score on the front", "of 100" not in top and "presence</span>"
      not in top)
row = pp.person_row("light", a, st["1"])
check("a person's line: hours and usual times", "8.0 h" in row
      and "10:00 to 18:00" in row)
check("  a bar for each day", len(re.findall('<i class="desk"', row)),
      len(DAYS))
check("  no star while the whole day is not known", pv.STAR not in row)
check("a name is escaped", "<b>x" not in pp.person_row(
    "light", dict(a, name="<b>x"), st["1"]))
check("who waits, by what for", [(w[0][:8], n) for w, n in
                                 pp.waiting(es, st)],
      [("Seen, bu", ["Name 3"]), ("Not seen", ["Name 4"])])
check("a department's line counts its known", "hours known for 2" in
      pp.dept_row("light", "Tech", es, st))
check("the style is one block, closed", (pp.style("light").count("<style>"),
                                         pp.style("light").count("</style>")),
      (1, 1))

print("-- somebody the machines never saw")
hist = [{"day": d, "first": "%s 10:00" % d, "last": "%s 19:00" % d,
         "span_min": 540.0, "desk_min": 300.0, "watched_min": 700.0,
         "desk_pct": 55.0} for d in DAYS]
rows = [{"eid": "9", "days": {"2026-12-02": dict(day("2026-12-02", 10, 18),
                                                 source="machine")},
         "days_in": 1, "of": 1, "usual_in": 10.0, "usual_out": 18.0,
         "inside_h": 8.0}]
board = [{"employee_id": "007", "name": "Board Only", "history": hist,
          "recorder": "dvr2", "code": "dvr2.1-1"}]
check("a blank row for a board person without one", [
    r["eid"] for r in pv.board_only(rows, board)], ["7"])
check("  none for one who has", pv.board_only(rows, [{"employee_id": "9"}]),
      [])
check("  none with no export to carry on", pv.board_only([], board), [])
got = {e["eid"]: e for e in pv.employees(
    rows, {"9": {"name": "N"}, "7": {"name": "Board Only",
                                     "department": "Design"}}, board,
    now=pd.Timestamp(TODAY + " 20:00"))}
check("their desk's camera days are theirs", len(got["7"]["seen_days"]),
      len(DAYS))
check("  under their own department", got["7"]["dept"], "Design")
check("  and the hours are known", pp.stats([got["7"]], TODAY)[0]["7"][
    "level"] in ("hours", "full"))

print("-- a desk hardly anybody was at (23 Dec)")


def desk_day(d, a, b, mins, watched=700.0):
    return {"day": d, "first": pd.Timestamp("%s %s" % (d, a)),
            "last": pd.Timestamp("%s %s" % (d, b)), "watched_min": watched,
            "span_min": 60.0 * (int(b[:2]) - int(a[:2])), "desk_min": mins,
            "in_min": 200.0, "desk_pct": .5, "breaks": 2, "long_min": 40.0,
            "share": .3}


six = [desk_day(d, "10:30", "19:30", 300.0) for d in DAYS[:6]]
by = desk_day(DAYS[6], "18:36", "18:50", 14.0)
one_ = pv.own_days([{"code": "x.1-1", "days": [by], "history": six + [by]}],
                   TODAY)[0]
check("under half an hour: a desk seen empty, the minutes kept",
      [(h["first"], h["last"], h["desk_min"], h["passing"], h["desk_pct"])
       for h in one_["history"][-1:]], [(None, None, 0.0, 14.0, None)])
check("  the same in the board's days", one_["days"][0]["first"], None)
check("  a day at the desk is as it was", one_["history"][:6] == six)
check("  what came in is not touched", by["desk_min"], 14.0)
check("  twice is once", pv.own_days([one_], TODAY)[0] == one_)
check("today is left until it is over", pv.own_days(
    [{"history": [by]}], DAYS[6])[0]["history"], [by])
check("a camera hardly watched says nothing either way", pv.own_days(
    [{"history": [dict(by, watched_min=60.0)]}], TODAY)[0]["history"][0][
    "desk_min"], 14.0)
check("half an hour is a day of theirs", pv.own_days(
    [{"history": [dict(by, desk_min=30.0)]}], TODAY)[0]["history"][0][
    "first"] is not None)
check("nobody, nothing", pv.own_days(None), [])


def card(hist_, days_, eid="7"):
    return {e["eid"]: e for e in pv.employees(
        rows, {"7": {"name": "B"}, "9": {"name": "N"}},
        [{"employee_id": eid, "name": "B", "recorder": "dvr2",
          "code": "dvr2.1-1", "history": hist_, "days": days_}],
        now=pd.Timestamp(TODAY + " 20:00"))}[eid]


one_b, two_b = card(six, six[-4:]), card(six + [by], six[-4:] + [by])
check("whoever stood at their desk for 14 minutes changes nothing on a card",
      [(two_b[k] == one_b[k]) for k in ("usual_in", "hours", "attendance",
                                        "desk", "productivity")],
      [True] * 5)
check("a name on a desk nobody uses: no desk score, not a score of 2",
      card([by], [by], "9")["desk"], None)

print("-- who waits for what")
nov = [d.strftime("%Y-%m-%d") for d in pd.date_range("2026-11-19",
                                                     "2026-12-02")
       if d.dayofweek < 5]
mach = {d: {"first_in": datetime.strptime(d, "%Y-%m-%d"), "source": "x"}
        for d in nov}
came = person("5", dict(mach))
gone = person("6", {d: mach[d] for d in nov[:3]})
wst, _ = pp.stats([a, came, gone], TODAY)
ws = dict((w[0][:10], ns) for w, ns in pp.waiting([a, came, gone], wst))
check("one who came daily to the machines' end is not sent to HR",
      (ws.get("Came daily"), ws.get("Not seen b")),
      (["Name 5"], ["Name 6"]))

tops = [pp.top_html("light", es_, pp.stats(es_, TODAY)[0], DAYS, TODAY, "X")
        for es_ in ([a, came, gone], [a, gone])]
check("the top does not call them away either",
      ("1 of these came to work on most days" in tops[0],
       "on leave, at the other campus" in tops[0]), (True, False))
check("  and says what it said where nobody is known to have come",
      "on leave, at the other campus" in tops[1], True)

print("-- when each team is in")
wk = [d for d in DAYS]                      # Mon 7 .. Fri 18 Dec, 10 days
tg = pp.together([person(str(i), dept="Tech", seen=[d for d in wk if
                  datetime.strptime(d, "%Y-%m-%d").weekday() == 2
                  or i < 2]) for i in range(4)]
                 + [person("9", dept="Solo", seen=wk)], TODAY)
check("the campus first, then teams of four or more",
      [r[0] for r in tg], ["Whole campus", "Tech"])
check("  Wednesday is when Tech is in together",
      (tg[1][3], [round(s, 2) for s in tg[1][2]]),
      (2, [0.5, 0.5, 1.0, 0.5, 0.5]))
th = pp.together_html("light", tg)
check("  its day is ringed, its share written", 'class="b"' in th
      and "100%" in th and "Wed" in th)
check("  no days, no table", (pp.together([], TODAY),
                              pp.together_html("light", tg[:1])), ([], ""))

print("-- the gate, by the hour")
gh = ov.gate_hours({9: [40, 2], 10: [25, 4], 18: [3, 50]})
check("the busiest hour each way, named", "09:00" in gh and "18:00" in gh)
check("  its number on its bar", ">40</span>" in gh and ">50</span>" in gh)
check("  an hour's own words", "10:00 to 11:00: 25 in, 4 out" in gh)
check("nobody yet: no chart", ov.gate_hours({}), "")
late = ov.gate_block({"in": 20, "out": 90, "since": "13:55", "hours": {}})
check("a count begun after midday says why OUT is higher",
      "OUT is higher because counting began at 13:55" in late
      and "more out than in" not in late)
whole = ov.gate_block({"in": 90, "out": 60, "since": "00:00", "hours": {}})
check("a whole day: beside midnight, not how many are inside",
      "30 more inside than at midnight" in whole)

print()
print("%d failed" % len(fails) if fails else "all passed")
raise SystemExit(1 if fails else 0)
