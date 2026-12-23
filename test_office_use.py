"""How full a campus is (office_use.py).

    python test_office_use.py
"""
from datetime import datetime, timedelta

import office_use as ou

fails = []


def check(what, got, want=True):
    ok = got == want
    print("%s  %s%s" % ("ok  " if ok else "FAIL", what,
                        "" if ok else "  got %r, want %r" % (got, want)))
    if not ok:
        fails.append(what)


def mins(people, a=10, b=20):
    return [people if a * 60 <= i < b * 60 else 0 for i in range(1440)]


print("-- a day in half hours")
d = ou.day_slots({"Big": mins(6), "Late": mins(1, 10, 23),
                  "Dark": [None] * 1440})
check("heads add up over the rooms", (d["heads"][24], d["heads"][44],
                                      d["heads"][4]), (7.0, 1.0, 0.0))
check("an unwatched room is not read as empty", d["read"][24], 2)
check("rooms with somebody in", (d["open"][24], d["open"][44]), (2, 1))
check("the evening's one-person room, by half hours", d["few"], {"Late": 6})

check("each room's hours of people, and how long it was read",
      d["used"], {"Big": (60.0, 24.0), "Late": (13.0, 24.0),
                  "Dark": (0.0, 0.0)})
check("each room's fullest office half hour, half hours in use and read",
      d["busy"], {"Big": (6.0, 20, 20), "Late": (1.0, 20, 20),
                  "Dark": (0.0, 0, 0)})

print("-- popular times")
check("a shared place's day by the half hour, an office's not kept",
      {r: (v[24], v[44], v[2]) for r, v in ou.day_slots({
          "Prompt Cafe": mins(6), "HR Room": mins(6),
          "141 Gym": [None] * 1440})["places"].items()},
      {"Prompt Cafe": (6.0, 0.0, 0.0), "141 Gym": (None, None, None)})


def cafe(rush, gym=False):
    v = [0.0] * 48
    v[27], v[28], v[29], v[30], v[31] = rush / 2, rush, rush, 6.0, 3.0
    if gym:
        v[30:40] = [None] * 10
    return v


shared, d0 = {}, datetime(2026, 12, 7)
for i in range(14):
    shared[(d0 + timedelta(days=i)).strftime("%Y-%m-%d")] = {"places": {
        "Prompt Cafe": cafe(10.0 if i else 40.0), "141 Gym": cafe(4.0, True),
        "Commons": [0.5] * 48}}
shared["2026-12-21"] = {"places": {"Prompt Cafe": cafe(99.0)}}
p = ou.popular(shared, "2026-12-21")
check("the fullest first, one that never fills left out, today not in it",
      [(x["room"], x["top"]) for x in p],
      [("Prompt Cafe", 10.0), ("141 Gym", 4.0)])
check("  one odd day does not move it; the rush, and when it is quieter",
      (p[0]["rush"], p[0]["calm"]), ((28, 30), 31))
check("  quieter behind hours nobody watches: not said", p[1]["calm"], None)
check("  days it does not know: nothing",
      ou.popular({"2026-12-07": shared["2026-12-07"]}, "2026-12-21"), [])
check("  a day kept before this was added: nothing, no fault",
      ou.popular({"2026-12-07": {"heads": []}}, "2026-12-21"), [])

print("-- a room far emptier than ever")
quiet = {}
for k, h in zip((7, 8, 9, 10, 11, 14, 15, 16, 17, 18), range(20, 30)):
    quiet["2026-12-%02d" % k] = {"used": {
        "Desks": (float(h), 24.0), "Calm": (float(h), 24.0),
        "Few": (4.0, 24.0), "Off": (float(h), 24.0),
        "140-H Board Room": (float(h), 24.0), "Racks": (float(h), 24.0)}}
quiet["2026-12-19"] = {"used": {"Desks": (0.0, 24.0)}}      # a Saturday
quiet["2026-12-21"] = {"used": {
    "Desks": (3.0, 24.0), "Calm": (12.0, 24.0), "Few": (0.0, 24.0),
    "Off": (0.0, 5.0), "140-H Board Room": (0.0, 24.0), "Racks": (0.0, 24.0)}}
quiet["2026-12-22"] = {"used": {"Calm": (0.0, 24.0)}}       # today: not over
check("one room, on the last finished working day; not one a little emptier, "
      "hardly ever used, not watched, or for meetings",
      ou.fallen(quiet, "2026-12-22", {"Racks"}),
      [{"room": "Desks", "day": "2026-12-21", "hours": 3.0, "of": 10,
        "usual": 24.5, "least": 20.0}])
check("  too few days behind it: nothing said", ou.fallen(
    {d: v for d, v in quiet.items() if d > "2026-12-14"}, "2026-12-22"), [])

print("-- cleaning by use")
week = {}
for k in range(14, 19):
    week["2026-12-%d" % k] = {"used": {
        "Big": (60.0, 24.0), "Mid": (30.0, 24.0), "Meet": (6.0, 24.0),
        "Store": (1.0, 24.0), "Racks": (9.0, 24.0), "Gone": (5.0, 24.0)}}
week["2026-12-21"] = {"used": {
    "Big": (55.0, 24.0), "Mid": (30.0, 24.0), "Meet": (20.0, 24.0),
    "Store": (0.0, 24.0), "Racks": (30.0, 24.0), "Gone": (0.0, 2.0)}}
week["2026-12-22"] = {"used": {"Big": (1.0, 24.0)}}        # today: not over
c = ou.cleaning(week, "2026-12-22", {"Racks"})
check("the rooms that hold half of the day come first", c["first"],
      [("Big", 55.0)])
check("  busier than its usual day is said, with the usual", c["more"],
      [("Meet", 20.0, 6.0)])
check("  hardly used: a look; one not read is not called unused",
      (c["look"], c["rooms"], c["day"]), (["Store"], 4, "2026-12-21"))
check("  half the cameras off: no list", ou.cleaning(dict(
    week, **{"2026-12-21": {"used": {"Big": (5.0, 24.0)}}}),
    "2026-12-22", {"Racks"}), None)
check("  days kept before this carry no use: no list",
      ou.cleaning({"2026-12-21": {"heads": []}}, "2026-12-22"), None)

print("-- weeks of days")


def day(n, scale=1.0, read=10):
    heads = [0.0] * 48
    for s in range(20, 40):
        heads[s] = 50.0 * scale
    heads[30] = 80.0 * scale
    return {"heads": heads, "read": [read] * 48, "open": [5] * 48,
            "few": {"Late": 4}}


days, t = {}, datetime(2026, 11, 23)
while t < datetime(2026, 12, 21):
    if t.weekday() < 5:
        days[t.strftime("%Y-%m-%d")] = day(t, 0.5 if t.weekday() == 4
                                           else 1.0)
    t += timedelta(days=1)
days["2026-12-02"] = day(0, 0.4, read=5)             # half the recorders off
days["2026-12-21"] = day(0, 9.0)                      # today: not over
kn = ou.known({k: v for k, v in days.items() if k < "2026-12-21"})
check("a day half the rooms were read on is no quiet day",
      "2026-12-02" in kn, False)
f = ou.figures(days, 100, "2026-12-21")
check("today is not in it", f["to"], "2026-12-18")
check("the average and the peak against the desks",
      (round(f["use"], 2), round(f["use_peak"], 2)), (0.46, 0.72))
check("desks to spare at the fullest, a tenth in hand", f["spare"], 12)
check("Friday is the emptiest day", f["quietest"], 4)
check("until ten in the morning it is today's own, never a weekend's",
      (ou.next_day("2026-12-23", 3), ou.next_day("2026-12-23", 10),
       ou.next_day("2026-12-19", 3)),
      ("2026-12-23", "2026-12-24", "2026-12-21"))
check("the next working day after a Friday is Monday",
      (ou.next_day("2026-12-18"), ou.next_day("2026-12-21")),
      ("2026-12-21", "2026-12-22"))
n = f["next"]
check("Tuesday foreseen: the peak, when, and half in by",
      (n["day"], n["at"], n["half"]), ("2026-12-22", 30, 20))
fri = ou.foresee(kn, "2026-12-25")
check("a Friday is foreseen lower than a Tuesday",
      ou._day_mean(fri) < ou._day_mean(n["curve"]))
check("how far it was out is told", n["miss"]["n"] >= 4
      and 0 <= n["miss"]["mean"] < 0.5)
check("a day is foreseen only from the days before it",
      ou.foresee(kn, sorted(kn)[3]), None)
check("the evening's few-people rooms, with an AC only",
      ([r for r, _ in f["evening"]["few"]],
       ou.figures(days, 100, "2026-12-21", {"Other"})["evening"]["few"]),
      (["Late"], []))
check("under five days: nothing is said", ou.figures(
    dict(list(days.items())[:4]), 100, "2026-12-21"), None)
check("no desks on the sheet: no share is made up", "use" in ou.figures(
    days, 0, "2026-12-21"), False)

print("-- quiet days")
qd = {}
for d0, x in days.items():
    fri = datetime.strptime(d0, "%Y-%m-%d").weekday() == 4
    qd[d0] = dict(x, busy={
        "Solo": (1.0 if fri else 6.0, 8 if fri else 20, 20),   # few on Fridays
        "Hall": (9.0, 20, 20),                                  # in use anyway
        "Duo": (2.0, 2, 20),                                    # opened an hour
        "Far": (2.0, 12, 20),                                   # no host there
        "Blind": (1.0, 12, 4)})                                 # hardly read
rooms = {"Solo": {"floor": "G", "kw": 2.4}, "Hall": {"floor": "G", "kw": 6.0},
         "Duo": {"floor": "G", "kw": 1.2}, "Far": {"floor": "1", "kw": 1.2},
         "Blind": {"floor": "G", "kw": 1.2}}
s = ou.stacking(qd, "2026-12-21", rooms, {"Hall": 12}, rate=67, duty=0.5)
fr = s["days"][4]["rooms"]
check("on Fridays the one-person room goes to the room in use on its floor",
      (s["best"], [(m["room"], m["to"], m["people"], m["hours"], m["free"])
                   for m in fr]), (4, [("Solo", "Hall", 1, 4.0, 2)]))
check("  rupees: its units, half the time, for the hours somebody was in",
      round(fr[0]["rs"]), round(4.0 * 2.4 * 0.5 * 67))
check("  an hour's visit, another floor, a room hardly read: not moved",
      [m["room"] for d in s["days"] for m in d["rooms"]], ["Solo"])
check("  a host without free desks takes nobody in", ou.stacking(
    qd, "2026-12-21", rooms, {"Hall": 9}, rate=67)["best"], None)
check("  unknown desks: still offered, and said so", ou.stacking(
    qd, "2026-12-21", rooms)["days"][4]["rooms"][0]["free"], None)
check("  days kept before 22 Dec (no busy): nothing", ou.stacking(
    days, "2026-12-21", rooms), None)

print("-- the night round")


def night(*stays):
    """a day's minutes and the night's after it, somebody in at `stays`"""
    return [1 if any(a <= i < b for a, b in stays) else 0
            for i in range(31 * 60)]


H = 60
check("stays from 17:00 to 07:00: a short emptiness is none, nor a look in",
      ou.night_stays(night((9 * H, 19 * H), (19 * H + 10, 21 * H),
                           (23 * H, 23 * H + 10), (26 * H, 27 * H))),
      [[17 * H, 21 * H], [26 * H, 27 * H]])
check("  nobody all night; a night hardly watched is not known",
      (ou.night_stays(night()), ou.night_stays([0] * 1440),
       ou.night_stays([None] * 1860)), ([], None, None))
nights = {}
for k in range(8):
    d0 = "2026-12-%02d" % (8 + k)
    nights[d0] = {"night": {
        "Early": [[17 * H, 21 * H + 20]], "Mid": [[17 * H, 24 * H + 50]],
        "Guard": [[17 * H, 31 * H]],
        "Twice": [[17 * H, 21 * H + 15], [25 * H, 27 * H + 45]]}}
kw = {r: {"kw": 2.0} for r in ("Early", "Mid", "Guard", "Twice")}
n = ou.night_round(nights, "2026-12-22", kw, rate=67, duty=0.5)
check("three walks, each soon after rooms empty", [w["at"] for w in n["walks"]],
      [21 * H + 30, 25 * H, 28 * H])
check("  under each, the rooms that emptied since the one before",
      [[r for r, _ in w["rooms"]] for w in n["walks"]],
      [["Early", "Twice"], ["Mid"], ["Twice"]])
check("  a room in use to the morning is said so, not walked to", n["late"],
      ["Guard"])
hours = [x / 3.0 for x in ((9 + 40 / 60.0) + (6 + 10 / 60.0)
                           + (3.75 + 3.25), (10 + 10 + 15 + 15) / 60.0)]
check("  hours with nobody in, unwalked and walked: a room and night",
      (round(n["none"], 2), round(n["hours"], 2)),
      tuple(round(x, 2) for x in hours))
check("  tried on nights planned from those before them only",
      (n["tried"][1], round(n["tried"][0], 2)), (3, round(hours[1], 2)))
check("  rupees: those hours at the rating, for the share left on",
      round(n["rs"]), round((hours[0] - hours[1]) * 3 * 2.0 * 0.5 * 67
                            * ou.LEFT_ON[0] / ou.LEFT_ON[1]))
check("  a big unit's walk weighs more", [w["at"] for w in ou.night_round(
    nights, "2026-12-22", dict(kw, Mid={"kw": 50.0}))["walks"]][1], 25 * H)
check("  four nights, or half the rooms unread: no round",
      (ou.night_round(dict(list(nights.items())[:4]), "2026-12-22", kw),
       ou.night_round({d0: {"night": dict(v["night"], Early=None, Mid=None)}
                       for d0, v in nights.items()}, "2026-12-22", kw),
       ou.night_round(days, "2026-12-21", kw)), (None, None, None))
t = ou.night_text(n, "140-H").split("\n")
check("the guard's message: the walks in plain hours", (t[0], t[3:7]), (
    "Raat ke chakkar, 140-H", ["9:30 PM", "Early, Twice", "", "1:00 AM"]))
on = ou.night_round(nights, "2026-12-22", {
    "Early": {"kw": 9.0, "floor": "First floor", "rank": (0, 2), "short": "E"},
    "Mid": {"kw": 2.0}, "Guard": {"kw": 2.0},
    "Twice": {"kw": 2.0, "floor": "Ground floor", "rank": (0, 1)}})
check("  floor by floor, in the page's order", (
    on["walks"][0]["floors"], "Ground floor: Twice\nFirst floor: E" in
    ou.night_text(on, "140-H")),
    ([("Ground floor", ["Twice"]), ("First floor", ["E"])], True))

print("-- the page")
for mode in ("light", "dark"):
    h = ou.page(mode, f, "140-H", None, None, n)
    check("%s: the night round drawn, divs close" % mode, (all(w in h for w in (
        "Night round", "21:30", "01:00", "Early, Twice",
        "Usually still in use at the last walk: Guard")),
        h.count("<div"), h.count("<span")),
        (True, h.count("</div>"), h.count("</span>")))
    h = ou.page(mode, f, "140-H", None, None, None, p,
                {"Prompt Cafe": 12, "141 Gym": 0}, 28)
    check("%s: popular times drawn, divs close" % mode, (all(w in h for w in (
        "Popular times", "Fullest 14:00 to 15:00, about 10 people.",
        "Quieter from 15:30.", "of the hours watched, about 4", "Now 12</span>, usually 10.", "not watched",
        "Now 0</span>, usually 4.")), h.count('class="on"'),
        h.count("<div"), h.count("<span"), h.count("<i")),
        (True, 2, h.count("</div>"), h.count("</span>"), h.count("</i>")))
    h = ou.page(mode, f, "140-H", None, None, None, p, {"Prompt Cafe": 1}, 4)
    check("  at 02:00 it says nothing of now", "Now " not in h
          and 'class="on"' not in h)
    h = ou.page(mode, f, "140-H", None, s)
    check("%s: quiet days drawn, divs close" % mode, (
        "Quiet days" in h and "Fridays" in h and "Solo" in h
        and "Rs 320 a Friday" in h, h.count("<div"), h.count("<span")),
        (True, h.count("</div>"), h.count("</span>")))
    h = ou.page(mode, f, "140-H")
    check("%s: every part is drawn" % mode, all(w in h for w in (
        "beside the world", "Tuesday 22 Dec, foreseen", "After hours",
        "The usual week", "CBRE, 2026")))
    check("  and its divs close", h.count("<div"), h.count("</div>"))
    h = ou.page(mode, f, "140-H", c)
    check("  cleaning by use is on it", all(w in h for w in (
        "Cleaning by use", "1 of 4 rooms", "usually 6",
        "Hardly used (1)")) and h.count("<div") == h.count("</div>"))
check("waiting for days, it says so", "Five whole days" in ou.page(
    "light", None, "140-H"))
check("a room's name is escaped", "<b>x" not in ou._evening_html(
    {"people": 3, "rooms": 2, "few": [("<b>x", 1.0)]}))

print()
print("%d failed" % len(fails) if fails else "all passed")
raise SystemExit(1 if fails else 0)
