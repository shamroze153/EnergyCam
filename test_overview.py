"""Check the front pages say what happened: who came, who left, how many.

    python test_overview.py

The welcome page and the campus overview are arithmetic first and drawing
second, so the arithmetic is checked here on a made-up day whose answers are
known: Squat Wolf's two rooms, a room with no department, a lobby, a gate
outside, and a channel nobody uses.
"""
import re
import sys
from datetime import timedelta

import pandas as pd

import overview as ov

FAILURES = []
DAY = pd.Timestamp("2026-11-11 00:00", tz="Asia/Karachi")
NOW = (DAY + timedelta(hours=15)).tz_convert("UTC")


def check(label, ok, detail=""):
    # 22 Dec: "came, wanted", as the other tests' check, is compared too
    if not isinstance(detail, str) and (
            isinstance(detail, bool)
            or type(ok).__name__ not in ("bool", "bool_", "NoneType")):
        ok, detail = ok == detail, "got %r, wanted %r" % (ok, detail)
    print("%-4s %s%s" % ("OK" if ok else "FAIL", label,
                         "" if ok else "  -> %s" % (detail,)))
    if not ok:
        FAILURES.append(label)


def at(h, m=0, day=0):
    return (DAY + timedelta(days=day, hours=h, minutes=m)).tz_convert("UTC")


def events():
    rows = []

    def add(room, *spells):
        rows.append((at(0, 0, -2), room, "empty", 0))
        for when, status, people in spells:
            rows.append((when, room, status, people))
    # Squat Wolf, two rooms. Room 0: in 9:30 with two, out at six.
    # Yesterday it emptied at 7:15 in the evening.
    add("SW Room 0",
        (at(9, 0, -1), "occupied", 2), (at(19, 15, -1), "empty", 0),
        (at(9, 30), "occupied", 2), (at(18), "empty", 0))
    # Room 1: in at ten with three, still in now. Yesterday the last of the
    # campus to leave, at 9:40 at night.
    add("SW Room 1",
        (at(10, 0, -1), "occupied", 3), (at(21, 40, -1), "empty", 0),
        (at(10), "occupied", 3))
    # A working room with no department: the cleaner at 7:05 for ten
    # minutes, then the day from nine.
    add("Marketing",
        (at(7, 5), "occupied", 1), (at(7, 15), "empty", 0),
        (at(9), "occupied", 1))
    # A lobby: busy at lunch.
    add("Lobby", (at(13), "occupied", 4), (at(14), "empty", 0))
    # The gate, outside: a guard all day. Never counted as inside.
    add("Gate", (at(0, 0, -1), "occupied", 2))
    return pd.DataFrame(rows, columns=["timestamp", "room", "status",
                                       "people"])


def rooms():
    rows = [
        # name, zone, dept, status, people, level
        ("SW Room 0", "Offices", "Squat Wolf", "empty", 0, "Amber"),
        ("SW Room 1", "Offices", "Squat Wolf", "occupied", 3, "Green"),
        ("Marketing", "Offices", "", "occupied", 1, "Green"),
        ("Lobby", "Cafe & common", "", "empty", 0, "Green"),
        ("Gate", "Outside & plant", "Security", "occupied", 2, "Green"),
        ("Dead channels", "Unused", "", "unknown", 0, "Fault"),
    ]
    out = []
    for name, zone, dept, status, people, level in rows:
        out.append({"room": name, "zone": zone, "dept": dept,
                    "status": status, "people": people, "level": level,
                    "headline": "Empty 3h 00m" if status == "empty" else "",
                    "sub": "", "ac": "hidden", "has_unit": True,
                    "alerts": True, "empty_since": at(12),
                    "occupied_since": at(9)})
    return pd.DataFrame(out)


def main():
    # ---- whose room is it --------------------------------------------------
    check("outside belongs to no department",
          ov.department_of("Gate", "Outside & plant", "Security") is None)
    check("a written department wins",
          ov.department_of("SW Room 0", "Offices", "Squat Wolf")
          == "Squat Wolf")
    check("a working room without one is its own department",
          ov.department_of("Marketing", "Offices", "") == "Marketing")
    check("a lobby without one goes with its zone",
          ov.department_of("Lobby", "Cafe & common", "") == "Cafe & common")

    s = ov.campus_summary("Test", rooms(), events(), None, NOW, stake=1234.4,
                          stake_note="upper bound")

    # ---- now ---------------------------------------------------------------
    check("people inside are the indoor rooms only", s["inside_now"] == 4,
          s["inside_now"])
    check("the gate is counted, separately", s["outside_now"] == 2,
          s["outside_now"])
    check("rooms in use, indoors", (s["rooms_busy"], s["rooms_total"])
          == (2, 4), (s["rooms_busy"], s["rooms_total"]))
    check("a channel nobody uses is not a room on this page",
          all(r["name"] != "Dead channels" for r in s["rooms"]))

    # ---- the day -----------------------------------------------------------
    check("the campus opened with the first department to start its day",
          s["first_in"] == at(9) and s["first_who"] == "Marketing",
          (s["first_in"], s["first_who"]))
    check("the cleaner at seven is not the day starting",
          s["first_in"] != at(7, 5))
    # 13:00-14:00: Room 0 (2) + Room 1 (3) + Marketing (1) + Lobby (4).
    check("the busiest moment adds every room inside, not the gate",
          s["peak"] == 10 and s["peak_at"] == at(13), (s["peak"], s["peak_at"]))
    check("no line of the old last-out is left", "last_out_yday" not in s)
    check("the day is drawn in quarter hours", len(s["curve_in"]) == 96)
    now_slot = (15 * 60) // 15
    check("nothing is drawn after now",
          all(v is None for v in s["curve_in"][now_slot + 1:]))
    check("the gate is a line of its own",
          s["curve_out"][10 * 4] == 2, s["curve_out"][10 * 4])

    # ---- night rounds are not a department's day (19 Nov) -------------------
    # Disrupt Labs read "In 1:06 night": one person seen for ten minutes at a
    # time, every twenty, merged into one stay. Its day is its first stay
    # from DAY_OPENS_AT; the night is said apart.
    def room_row(name, dept, status, people):
        return {"room": name, "zone": "Offices", "dept": dept,
                "status": status, "people": people, "level": "Green",
                "headline": "", "sub": "", "ac": "hidden", "has_unit": True,
                "alerts": True, "empty_since": at(12), "occupied_since": at(9)}
    night_rooms = pd.DataFrame([room_row("Labs A", "Labs", "occupied", 2),
                                room_row("Store", "Night Only", "empty", 0)])
    night_events = pd.DataFrame([
        (at(0, 0, -2), "Labs A", "empty", 0),
        # As in the Basement that night: blips under ten minutes apart,
        # one merged stay of 56 minutes -- longer than an "early visit".
        (at(1, 6), "Labs A", "occupied", 1), (at(1, 23), "Labs A", "empty", 0),
        (at(1, 32), "Labs A", "occupied", 1), (at(1, 45), "Labs A", "empty", 0),
        (at(1, 53), "Labs A", "occupied", 1), (at(2, 2), "Labs A", "empty", 0),
        (at(9, 30), "Labs A", "occupied", 2),
        (at(0, 0, -2), "Store", "empty", 0),
        (at(2, 0), "Store", "occupied", 1), (at(2, 40), "Store", "empty", 0),
    ], columns=["timestamp", "room", "status", "people"])
    ns = ov.campus_summary("Test", night_rooms, night_events, None, NOW)
    nd = {d["name"]: d for d in ns["depts"]}
    labs = nd["Labs"]
    check("night rounds: the department's day starts with its morning",
          (labs["starts"], labs["night"]) == (at(9, 30), at(1, 6)),
          (labs["starts"], labs["night"]))
    card = ov._dept_card(labs, ov.TOKENS["light"], ov.now_slot(ns))
    check("  and the card says the morning, and the night apart",
          ("In <b>%s</b>" % ov.clock(at(9, 30))) in card
          and "night visits from" in card, card[:200])
    check("  so the campus opened with it",
          (ns["first_in"], ns["first_who"]) == (at(9, 30), "Labs"),
          (ns["first_in"], ns["first_who"]))
    only = nd["Night Only"]
    check("a department seen only at night has no day yet",
          (only["starts"], only["night"]) == (None, at(2, 0)),
          (only["starts"], only["night"]))
    check("  and says so",
          "Night visits only" in ov._dept_card(only, ov.TOKENS["light"],
                                               ov.now_slot(ns)))

    # ---- departments -------------------------------------------------------
    depts = {d["name"]: d for d in s["depts"]}
    sw = depts.get("Squat Wolf")
    check("Squat Wolf is one department of two rooms",
          sw is not None and sw["rooms"] == 2, sw and sw["rooms"])
    check("it started with its first room",
          sw and sw["starts"] == at(9, 30), sw and sw["starts"])
    check("its people are its rooms' people added up",
          sw and sw["people"] == 3 and sw["peak"] == 5,
          sw and (sw["people"], sw["peak"]))
    check("still in, because one room is",
          sw and sw["still_in"] and sw["last_out"] is None)
    check("and one of its rooms wants a walk", sw and sw["walk"] == 1)
    check("the lobby is a common area, not a department of work",
          not depts["Cafe & common"]["work"])
    check("working departments come first",
          [d["work"] for d in s["depts"]] == sorted(
              [d["work"] for d in s["depts"]], reverse=True))
    check("the walk list is the rooms the grader flagged",
          [e["name"] for e in s["walk"]] == ["SW Room 0"])

    # ---- the greeting by the Karachi clock (19 Nov: "Good afternoon" at
    # 1:50 in the night) --------------------------------------------------
    said = [ov.greeting(pd.Timestamp("2026-11-19 %02d:30" % h, tz=ov.LOCAL))
            for h in (1, 4, 6, 13, 18, 22)]
    check("night, morning, afternoon, evening, night by the clock",
          said == ["Good night", "Good night", "Good morning",
                   "Good afternoon", "Good evening", "Good night"], said)

    # ---- the cameras went dark before the rooms did (17 Nov) ---------------
    def every5(a, b):
        out, t = [], a
        while t < b:
            out.append(t)
            t += pd.Timedelta(minutes=5)
        return out
    whole = every5(at(0, 0, -1), NOW)
    w = ov.campus_summary("Test", rooms(), events(), whole, NOW)
    dark = every5(at(0, 0, -1), at(20, 5, -1)) + every5(at(9), NOW)
    d = ov.campus_summary("Test", rooms(), events(), dark, NOW)
    check("watched all evening: when most had gone is a time",
          w["gone_yday"] is not None and w["watch_ended"] is None,
          (w["gone_yday"], w["watch_ended"]))
    check("the laptop slept at 20:05: when they left is not known",
          d["gone_yday"] is None and d["watch_ended"] is not None,
          (d["gone_yday"], d["watch_ended"]))
    check("and the page says when the cameras went off",
          ov.gone_text(d)[0] == "not known"
          and ov.gone_text(d)[1].startswith("cameras off from"),
          ov.gone_text(d))

    # ---- a building that never empties (23 Dec) -----------------------------
    # "First in 5:00 morning" was the night's own people changing rooms, and
    # "last out yesterday 11:37 night" left out everybody in at midnight.
    def line(*steps, n=1740):
        out = [None] * n
        for frm, to, people in steps:
            for i in range(int(frm * 60), min(n, int(to * 60))):
                out[i] = people
        return out
    day = line((0, 8, 5), (8, 11, 12), (11, 20, 100), (20, 21.5, 40),
               (21.5, 24, 20), (24, 29, 6))
    check("the day begins with the tenth person, not with the night's five",
          ov.ten_in(day) == (8 * 60, True), ov.ten_in(day))
    g = ov.most_gone(day)
    check("most have gone when a quarter are left, whoever stays the night",
          (g["at"], g["midnight"], g["dark"]) == (21.5 * 60, 6, None), g)
    passing = line((0, 8, 5), (8, 8.1, 11), (8.1, 9.5, 5), (9.5, 12, 14))
    check("ten for five minutes is a round, not the day",
          ov.ten_in(passing) == (9.5 * 60, True), ov.ten_in(passing))
    check("ten in at once before anybody watched is not an arrival",
          ov.ten_in(line((10, 14, 40))) == (600, False),
          ov.ten_in(line((10, 14, 40))))
    check("nobody yet", ov.ten_in(line((0, 9, 5))) == (None, True))
    now10 = line((0, 9, 5), (9, 9.1, 12))
    check("twelve in this minute: they are in, half an hour or not",
          ov.ten_in(now10) == (540, True), ov.ten_in(now10))
    late = line((0, 8, 5), (8, 20, 100), (20, 20.5, 10), (20.5, 23, 60),
                (23, 29, 9))
    check("a half hour's dip at dinner is not the evening's end",
          ov.most_gone(late)["at"] == 23 * 60, ov.most_gone(late))
    off = line((0, 8, 5), (8, 20, 100), (32, 33, 0))
    check("cameras off at eight: not known, and from when",
          (ov.most_gone(off)["at"], ov.most_gone(off)["dark"])
          == (None, 20 * 60), ov.most_gone(off))
    few = line((0, 29, 6))
    check("a Sunday of six people has no such time",
          ov.most_gone(few)["at"] is None and ov.gone_text(
              {"gone_yday": None, "watch_ended": None,
               "at_midnight": 6}) == ("few all day and night",
                                      "6 still in at midnight"))
    check("the words of an ordinary evening", ov.gone_text(
        {"gone_yday": at(21, 35, -1), "at_midnight": 8})
        == (ov.clock(at(21, 35, -1)), "8 still in at midnight"))
    check("the words of a morning not begun", ov.ten_text(
        {"ten_in": None, "ten_yday": at(8, 11, -1)})
        == ("not yet", "yesterday %s" % ov.clock(at(8, 11, -1))))

    # The busiest of a day is not last night's people at five past midnight.
    crowd = events()
    crowd = pd.concat([crowd, pd.DataFrame([
        (at(0, 1), "Lobby", "occupied", 30), (at(0, 40), "Lobby", "empty", 0)],
        columns=crowd.columns)]).sort_values("timestamp")
    c = ov.campus_summary("Test", rooms(), crowd, None, NOW)
    check("thirty at one minute past midnight are last night's",
          c["peak"] == 10 and c["peak_at"] == at(13),
          (c["peak"], c["peak_at"]))
    c = ov.campus_summary("Test", rooms(), crowd, None, at(2))
    check("  until the day opens they are what there is",
          c["peak"] >= 30, (c["peak"], c["peak_at"]))

    # ---- the night that did not end ----------------------------------------
    late = events()
    late = pd.concat([late, pd.DataFrame([
        (at(20, 0, -1), "Marketing", "occupied", 1)],
        columns=late.columns)]).sort_values("timestamp")
    late = late[~((late["room"] == "Marketing") & (late["timestamp"] < at(9))
                  & (late["timestamp"] >= at(0)))]
    n = ov.campus_summary("Test", rooms(), late, None, NOW)
    check("somebody in at midnight is said, never left out",
          n["at_midnight"] and "still in at midnight" in ov.gone_text(n)[1],
          (n["at_midnight"], ov.gone_text(n)))
    md = {d["name"]: d for d in n["depts"]}["Marketing"]
    check("and that department is in since last night, not an arrival",
          md["carried"] and n["first_who"] != "Marketing",
          (md["carried"], n["first_who"]))

    # ---- the pages ---------------------------------------------------------
    base = {"campus": None, "theme": None}
    for theme in ("dark", "light"):
        page = ov.welcome([s], theme, "<svg></svg>", "live", True,
                          "Wednesday", base)
        check("%s: the welcome page names the campus and lets you in" % theme,
              "Test" in page and "Enter campus" in page
              and 'href="?campus=Test"' in page)
        check("%s: nothing reads None or nan" % theme,
              not re.search(r">\s*(None|nan|NaT)\s*<", page))
        # 28 Nov: the staff in by the attendance machines, by department
        import productivity_view as _prv
        T_ = pd.Timestamp
        rows_ = [
            {"eid": "1", "designation": "Engineer", "department": "Tech",
             "days": {"2026-11-27": {"first_in": T_("2026-11-27 10:00"),
                                     "closed": False, "outings": []}}},
            {"eid": "2", "designation": "Janitorial Staff",
             "department": "Admin",
             "days": {"2026-11-27": {"first_in": T_("2026-11-27 12:00"),
                                     "closed": False}}},
            {"eid": "3", "designation": "Analyst", "department": "Finance",
             "days": {"2026-11-27": {"first_in": T_("2026-11-27 09:30"),
                                     "last_out": T_("2026-11-27 13:00"),
                                     "closed": True}}},
            # in at 10, usual out 18:00, no OUT: gone by 21:00's punch
            {"eid": "4", "designation": "Engineer", "department": "Tech",
             "usual_out": 18.0,
             "days": {"2026-11-27": {"first_in": T_("2026-11-27 10:00"),
                                     "closed": False}}},
            {"eid": "5", "designation": "Guard", "department": "Admin",
             "days": {"2026-11-27": {"first_in": T_("2026-11-27 20:00"),
                                     "last_out": T_("2026-11-27 21:00"),
                                     "closed": True}}}]
        pres = _prv.present_now(rows_, "2026-11-27")
        check("%s: present by the machines -- an open IN, the workforce "
              "apart, never one who has punched out; a team of one is not "
              "named" % theme,
              (pres["in"], pres["workforce"], pres["office"], pres["depts"])
              == (2, 1, 1, []), pres)
        check("%s: teams under 3 fold into 'Other teams', itself shown only "
              "at 3+" % theme,
              (_prv.small_teams_folded({"Tech": 4, "HR": 1, "Ops": 2}),
               _prv.small_teams_folded({"Tech": 3, "HR": 1, "Ops": 1})),
              ([("Tech", 4), ("Other teams", 3)], [("Tech", 3)]))
        # the hosted copy carries times as "ts:<iso>" (28 Nov: the phone's
        # front door showed no line -- every time read as None)
        import progress_data as _pdx
        sent_ = _pdx._jsonable(rows_)
        check("%s: the hosted copy (times as ts:...) counts the same" % theme,
              _prv.present_now(sent_, "2026-11-27") == pres,
              _prv.present_now(sent_, "2026-11-27"))
        page2 = ov.welcome([s], theme, "<svg></svg>", "live", True,
                           "Wednesday", base, presence={"Test": dict(
                               pres, depts=[("Tech", 3)])})
        check("%s: the campus card says the staff in by department, "
              "workforce apart" % theme,
              "By the attendance machines" in page2 and "Tech <b>3</b>"
              in page2 and "workforce <b>1</b>" in page2)
        body = ov.campus_body(s, theme, {"campus": "Test", "theme": None})
        check("%s: a room chip opens that room on this campus" % theme,
              'href="?campus=Test&amp;room=SW+Room+1#roomdetail"' in body
              or 'href="?campus=Test&room=SW+Room+1#roomdetail"' in body)
        check("%s: outside is folded away, and says it is not counted"
              % theme, "<details" in body and "never counted" in body)
        check("%s: the walk card says what to check" % theme,
              "Worth a look" in body and "SW Room 0" in body)
        # 19 Nov: one word for it -- the card said "worth a walk" over a
        # link saying "worth a look".
        check("%s: never 'worth a walk' on the front page or the campus"
              % theme, "worth a walk" not in (page + body).lower(),
              re.findall(r".{20}worth a walk.{10}", (page + body).lower())[:1])
        # 12 Nov, Shamroze: one click to only the rooms worth a look.
        items = ov.walk_items(s, [{"room": "SW Room 1", "waste": True}],
                              {"SW Room 0": "Ground floor"})
        check("%s: a unit seen running in an empty room comes first" % theme,
              [i["name"] for i in items][:1] == ["SW Room 1"])
        check("%s: each room once, the walk list after it" % theme,
              len({i["name"] for i in items}) == len(items)
              and "SW Room 0" in [i["name"] for i in items])
        button = ov.walk_button(theme, len(items), {"campus": "Test"})
        check("%s: the button opens only those rooms" % theme,
              "only=walk" in button and "worth a look" in button)
        # 23 Dec: red only where a camera sees an AC on in an empty room
        seen = ov.walk_button(theme, 5, {"campus": "Test"}, 2)
        check("%s: nothing seen on is a quiet button, two seen on a red one"
              % theme, ('ec-walkbtn calm"' in button,
                        "no AC seen on" in button,
                        'ec-walkbtn calm"' in seen,
                        "2 empty rooms with the AC on" in seen,
                        "3 more worth a look" in seen,
                        'ec-walklink calm"' in page) ==
              (True, True, False, True, True, True), (button[-400:],
                                                      seen[-400:]))
        check("%s: the front page's card links straight to the list" % theme,
              "only=walk" in page and "worth a look" in page)
        check("%s: no rooms, no button" % theme,
              ov.walk_button(theme, 0, {"campus": "Test"}) == "")
        # 19 Nov: the walk list's CSS rode in with the button and turned the
        # campus header's "All campuses" blue and pushed it right.
        check("%s: the walk CSS styles only its own back link" % theme,
              re.search(r"(^|\})\s*\.ec-back\{", ov.WALK_CSS, re.M) is None
              and ".ec-h .ec-back{" in ov.WALK_CSS)
        just = ov.walk_page(theme, items, {"campus": "Test"})
        check("%s: the list has the rooms, their floor and a way back"
              % theme, "SW Room 0" in just and "Ground floor" in just
              and "the whole building" in just)
        anchors_w = re.findall(r"<a [^>]*>", just + button)
        check("%s: and its links stay in this tab" % theme,
              all('target="_self"' in a for a in anchors_w))
        # Streamlit opens a markdown link in a new tab unless the anchor
        # names its own target: entering a campus opened a second copy.
        anchors = re.findall(r"<a [^>]*>", page + body)
        check("%s: every link stays in this tab" % theme,
              anchors and all('target="_self"' in a for a in anchors),
              [a for a in anchors if 'target="_self"' not in a][:2])
    chart = ov.area_chart(s, ov.TOKENS["dark"])
    check("no words inside the stretched SVG -- they would stretch too",
          "<text" not in chart)
    check("every quarter hour up to now can be hovered",
          chart.count('class="hit"') == now_slot + 1,
          chart.count('class="hit"'))
    bar = ov.strip(sw["slots"], ov.TOKENS["dark"], now_slot)
    widths = sum(int(w) for w in re.findall(r'width="(\d+)"', bar))
    check("a strip covers the whole day exactly", widths == 96, widths)
    check("a name with an ampersand is escaped, not broken",
          "&amp;" in ov.esc("Outside & plant") and
          "<b>" not in ov.esc("<b>"))
    check("the theme switch keeps the campus",
          ov.link({"campus": "141-C/D"}, theme="light")
          == "?campus=141-C%2FD&theme=light")
    check("and dark, the default, drops out of the address",
          ov.link({"campus": "141-C/D", "theme": "light"}, theme=None)
          == "?campus=141-C%2FD")
    # 19 Nov: from Savings on 140-H, the 141-C/D pill (and Light/Dark)
    # landed on 141's Overview -- the tab open is carried across now.
    head = ov.campus_head({"name": "140-H"}, ["140-H", "141-C/D"], "light",
                          "M", "Live", True, "now",
                          {"campus": "140-H", "theme": "light"},
                          {"view": "Savings & peak"})
    hrefs = re.findall(r'href="([^"]*)"', head)
    check("a switch of campus keeps the tab open",
          "?campus=141-C%2FD&theme=light&view=Savings+%26+peak" in hrefs,
          hrefs)
    check("and so does Light/Dark",
          "?campus=140-H&theme=dark&view=Savings+%26+peak" in hrefs, hrefs)
    # The toggle always names its theme (17 Dec night: dark is the default
    # again; a "Light" that dropped the theme stayed dark).
    dark = ov.campus_head({"name": "140-H"}, ["140-H"], "dark", "M", "Live",
                          True, "now", {"campus": "140-H", "theme": "dark"})
    # 20 Dec: a sun / moon icon, named by its title
    check("the Dark button opens the dark page",
          'href="?campus=140-H&theme=dark" title="Dark"' in head.replace(
              "&view=Savings+%26+peak", ""), hrefs)
    check("and the Light button the light one",
          'href="?campus=140-H&theme=light" title="Light"' in dark)
    check("All campuses goes to the front page, not a tab",
          "?theme=light&view=Savings+%26+peak" not in hrefs
          and any(h.startswith("?theme=light") for h in hrefs), hrefs)
    plain = ov.campus_head({"name": "140-H"}, ["140-H", "141-C/D"], "light",
                           "M", "Live", True, "now",
                           {"campus": "140-H", "theme": "light"})
    check("with no tab to keep, the links are as before",
          "?campus=141-C%2FD&theme=light"
          in re.findall(r'href="([^"]*)"', plain))

    # 27 Nov: Monitor -- the campus on one screen (Shamroze's picture of a
    # plant-monitoring dashboard)
    import monitor_view as mv
    hourly_ = [[100.0 * h, 10.0 * h] for h in range(24)]
    m_ = {"campus": "140-H", "ac_kw": 8.5, "units_on": 7,
          "units_readable": 13, "rate": 67, "people_now": 40,
          "people_curve": [10.0] * 40 + [None] * 56, "peak": 60,
          "rooms_busy": 12, "rooms_total": 41, "ac_today_rs": 8000.0,
          "ac_today_waste": 900.0, "ac_yday_rs": 26000.0,
          "hourly": hourly_, "hourly_yday": hourly_, "now_hour": 9,
          "days": [("Tue 24", 308.0, 210.0), ("Wed 25", 350.0, None)],
          "status": [(True, "The loop", "live"), (False, "Cameras", "2"),
                     (None, "Meter readings", "none")]}
    mo = mv.page("light", m_, {"gf": "#2a78d6", "solar": "#eda100"})
    check("Monitor: four live cards, the last 24 hours, the meters' days, "
          "the status",
          (mo.count('class="card kpi"'), "8.5" in mo, "Rs 8,000" in mo,
           "last 24 hours" in mo, "Wed 25" in mo, "1 need a look" in mo),
          (4, True, True, True, True, True))
    check("  each style block its own markdown block (two on a line "
          "swallow the page)", "</style><style>" not in mo
          and "</style>\n\n" in mo, True)
    check("  yesterday's hours run before today's, to now",
          "yesterday 10a to 11a" in mo and "yesterday 9a" not in mo, True)
    empty_ = mv.page("dark", dict(m_, days=[], hourly_yday=None),
                     {"gf": "#3987e5", "solar": "#c98500"})
    check("  no meters: said so, the rest still drawn",
          "No meter readings for this campus yet" in empty_
          and "AC by the hour" in empty_, True)

    # Today (1 Dec): one screen of what needs somebody now, from the grades
    import today_view as tv

    def same(label, got, want):
        check(label, got == want, "got %r, wanted %r" % (got, want))

    rows_ = [
        dict(room="Seen", status="empty", level="Red", has_unit=True,
             alerts=True, ac_state="on", headline="Empty 2 h", people=0),
        dict(room="Unseen", status="empty", level="Red", has_unit=True,
             alerts=True, ac_state=None, headline="Empty 1 h", people=0,
             unit_kw=3.5, ac_count=4),
        dict(room="Server", status="empty", level="Red", has_unit=True,
             alerts=False, ac_state="on", people=0),
        dict(room="Hot", status="occupied", level="Cool", has_unit=True,
             people=5, headline="5 in here", sub="unit off for 40 min"),
        dict(room="Busy", status="occupied", level="Green", people=7),
        dict(room="Dark", status="unknown", level="Fault"),
        dict(room="Gym", status="unknown", level="Fault", private_now=True),
    ]
    s_ = tv.summary(rows_, 67.0, kw_on={"Seen": 2.4, "Server": 9.0},
                    last_pass_min=3, meters_today=False, attendance_h=20)
    same("today: people in from the occupied rooms", s_["people"], 12)
    # 1 Dec night (Shamroze: "sirf jo AC kameron mein aa rahe hain, unka
    # wasted dikhao"): waste is a unit a camera sees; never the server room
    same("today: waste only where a camera sees the unit running",
          ([r["room"] for r in s_["waste"]], [r["room"] for r in s_["unseen"]]),
          (["Seen"], ["Unseen"]))
    same("today: rupees only for a unit a camera sees running (no guess "
          "for the unseen one)", round(s_["rs_hour"]), round(2.4 * 67))
    same("today: a seen unit says switch it off, says how sure, the cost, "
          "whose job",
          ("switch it off" in s_["todo"][0][2],
           "sure: a camera sees" in s_["todo"][0][3]
           and "Rs 161 an hour" in s_["todo"][0][3]
           and "Facilities" in s_["todo"][0][3]), (True, True))
    same("today: the hot room, the meters, the punches, then the unseen "
          "rooms as one quiet line (not waste), then the dark camera",
          [t[1] for t in s_["todo"]][1:],
          ["Hot", "Meters", "Attendance", "1 empty room", "1 room"])
    same("today: the unseen line says it is not waste and has no rupees",
          ("not counted as waste" in s_["todo"][4][3],
           "Rs" in s_["todo"][4][2] + s_["todo"][4][3]), (True, False))
    same("today: a room in its private hours is no fault, and said so",
          ([r["room"] for r in s_["down"]], s_["rooms"],
           any("1 private now" in t for _, t in s_["health"])),
          (["Dark"], 6, True))
    page_ = tv.page("dark", s_, "140-H", "Tuesday 01 December")
    same("today: page drawn, an estimate said, no picture",
          ("Do now" in page_, "an estimate" in page_, "<img" in page_),
          (True, True, False))
    # 7 Dec (Shamroze: "H me 62/62 ... c/d me b yehi"): the Cameras card
    # counts each room's cameras, not rooms -- two campuses with the same
    # number of rooms no longer show the same figure
    cam_rows = [dict(room="A", status="occupied", level="Green", cameras=3),
                dict(room="B", status="empty", level="Grey", cameras=2),
                dict(room="C", status="unknown", level="Fault", cameras=2),
                dict(room="D", status="empty", level="Grey")]
    cs = tv.summary(cam_rows, 67.0, last_pass_min=2)
    cp = tv.page("light", cs, "141-C/D", "x")
    same("today: the Cameras card counts cameras (a room with none said "
         "counts one), not rooms",
         (cs["rooms"], cs["cams"], cs["cams_down"], ">6/8<" in cp,
          "6 of 8 cameras answering" in cp, "in 3 of 4 rooms and places" in cp,
          "2 cameras not answering" in tv.headline(cs)[2]),
         (4, 8, 2, True, True, True, True))
    # 22 Dec: "10 people in 16 of 62 rooms" -- the street and the car park are
    # not rooms the people inside could be in; their cameras still answer
    yard = [dict(room="Street", zone="H perimeter", status="occupied",
                 level="Green", people=4),
            dict(room="Car park", zone="Outside & plant", status="empty",
                 level="Grey")]
    ys = tv.summary(cam_rows + yard, 67.0, people_now=2, last_pass_min=2)
    same("today: outside is no room in use, and still a camera answering",
         (ys["in_use"], ys["rooms_in"], ys["rooms"],
          "2 people in 1 of 4 rooms" in tv.headline(ys)[2],
          "in 1 of 4 rooms" in tv.page("light", ys, "140-H", "x")),
         (1, 4, 6, True, True))
    faces_ = tv.summary(cam_rows, 67.0, attendance_h=20.0, by_face=True)
    punch_ = tv.summary(cam_rows, 67.0, attendance_h=20.0)
    same("today: a face named long ago asks nobody for an export; a punch does",
         (any("export" in t[2] for t in faces_["todo"]),
          any("last face named 20 h ago" in t for _, t in faces_["health"]),
          any("export" in t[2] for t in punch_["todo"])),
         (False, True, True))
    # 3 Dec (Q2): cameras silent for two hours -- what they last saw is not
    # "now": no 'high' item, no "sure", no rupees, never "All answering"
    quiet_rows = [r for r in rows_ if r["room"] != "Dark"]
    old = tv.summary(quiet_rows, 67.0, kw_on={"Seen": 2.4}, last_pass_min=120)
    old_page = tv.page("light", old, "140-H", "x")
    same("today: silent cameras -- no 'sure', no rupees, at most a warning",
         (any(t[0] == "high" for t in old["todo"]),
          any("sure:" in t[3] for t in old["todo"]), old["rs_hour"],
          tv.headline(old)[0], "last seen" in tv.headline(old)[2],
          "All answering" in old_page, "not reporting" in old_page,
          any("not read for 120 min" in t for _, t in old["health"])),
         (False, False, 0.0, "warn", True, False, True, True))
    fresh_ = tv.summary(quiet_rows, 67.0, kw_on={"Seen": 2.4},
                        last_pass_min=3)
    same("today: the same rooms read 3 min ago are 'sure' and critical",
         (tv.headline(fresh_)[0], fresh_["todo"][0][0]), ("crit", "high"))
    since = pd.Timestamp("2026-12-01 12:05", tz="UTC")     # 17:05 Karachi
    s2 = tv.summary([dict(room="Seen", status="empty", level="Red",
                          has_unit=True, alerts=True, ac_state="on",
                          empty_since=since)], 67.0, kw_on={"Seen": 1.0},
                    night={"state": "done", "steps": [
                        {"step": "desk check", "result": "failed (exit 1)"},
                        {"step": "face references", "result": "ok"}]},
                    changed=tv.since_yesterday(
                        {"rs": 900, "seen_waste_rs": 100},
                        {"rs": 700, "seen_waste_rs": 300}))
    same("today: since when, in Karachi time",
          "empty since 17:05" in s2["todo"][0][3], True)
    same("today: last night's work not done is said, and where to look",
          ([t[1] for t in s2["todo"]][-1:],
           any("1 of 2 steps not done" in t for _, t in s2["health"])),
          (["Last night"], True))
    p2 = tv.page("light", s2, "x", "y")
    same("today: since yesterday, AC so far and in empty rooms",
          ("Since yesterday" in p2, "yesterday by now Rs 700" in p2,
           "yesterday by now Rs 300" in p2), (True, True, True))
    # The electricity card (1 Dec night): meters down, figures across
    import energy_rooms as er_
    same("ledger: the seen waste is only a unit a camera read",
          sorted(k for k in er_.totals([]) if "seen" in k),
          ["seen_waste_kwh", "seen_waste_rs"])
    cyc_ = {"meters": {"gf": {"so_far": 3000.0, "before": 500.0,
                              "units": 4400.0},
                       "ff": {"so_far": 3800.0, "before": 80.0,
                              "units": 4700.0}},
            "rs": 720000.0, "rated": True,
            "start": pd.Timestamp("2026-11-07"),
            "end": pd.Timestamp("2026-12-07")}
    pw = tv.power([("ff", "First floor + cafe"), ("gf", "Ground floor")],
                  ("Tue 01 Dec", {"ff": 150.0, "gf": 170.0}), cyc_,
                  [("Last bill, Oct 2026", {"ff": 7440.0, "gf": 11623.0}),
                   ("Nov 2025", {"ff": 3592.0, "gf": 13633.0}),
                   ("Nov 2024", {"ff": 10666.0})],
                  {"ff": (40.0, 3, 2)}, 210.0)
    same("power: the columns, in order",
          pw["cols"], ["Used Tue 01 Dec", "of it AC a camera reads",
                       "This bill so far", "This bill, expected",
                       "Last bill, Oct 2026", "Nov 2025", "Nov 2024"])
    same("power: both floors added; a month missing a meter has no total",
          pw["total"], [320.0, None, 7380.0, 9100.0, 19063.0, 17225.0, None])
    ph = tv.power_html("light", pw, "140-H")
    same("power: solar, the bill expected and what the AC column is",
          ("210 kWh" in ph, "Rs 720,000" in ph, "07 Nov to 07 Dec" in ph,
           "a camera reads" in ph), (True, True, True, True))
    same("power: nothing without meters (141-C/D)", tv.power([]), None)
    # When each team is in (1 Dec): for planning maintenance
    def punch(day, h_in, h_out, closed=True):
        return {"first_in": "ts:%sT%02d:%02d:00" % (day, int(h_in),
                                                     int(h_in % 1 * 60)),
                "last_out": "ts:%sT%02d:00:00" % (day, h_out),
                "closed": closed}
    ds = ["2026-11-%02d" % d for d in range(17, 29)]
    rows_h = []
    for i in range(5):                     # Creative comes early (5: teams 5+)
        rows_h.append({"eid": "C%d" % i, "department": "Creative",
                       "designation": "Designer",
                       "days": {d: punch(d, 9 + i * 0.25, 18) for d in ds}})
    for i in range(5):                     # Tech late
        rows_h.append({"eid": "T%d" % i, "department": "Tech",
                       "designation": "Engineer",
                       "days": {d: punch(d, 11 + i * 0.25, 21) for d in ds}})
    rows_h.append({"eid": "J", "department": "Workplace",
                   "designation": "Janitor",
                   "days": {d: punch(d, 6, 15) for d in ds}})
    rows_h.append({"eid": "S", "department": "Small", "designation": "x",
                   "days": {d: punch(d, 7, 12) for d in ds}})
    dh = tv.dept_hours(rows_h, None, lambda r: r == "Janitor")
    same("hours: teams by usual arrival, small teams and workforce left out "
          "of the list",
          [d["name"] for d in dh["depts"]], ["Creative", "Tech"])
    same("hours: the last ten working days, the whole campus first",
          (dh["days"], dh["campus"]["people"]), (10, 11))
    cr = dh["depts"][0]
    same("hours: Creative half in by about 9:15-9:30, all gone by 18:00",
          (9.2 <= cr["typical"] <= 9.5, cr["most_gone"]), (True, 18.0))
    hh = tv.hours_html("dark", dh, "141-C/D")
    same("hours: the quiet window drawn, no name of a person",
          ("Quiet for maintenance" in hh, "before 9:00, after 18:00" in hh,
           "C0" in hh, "Janitor" in hh), (True, True, False, False))
    same("hours: nothing to say without punches",
          tv.dept_hours([], None, None), None)
    # Who comes in, by weekday (3 Dec, Envoy's attendance analytics)
    wk = ["2026-11-%02d" % d for d in (16, 17, 18, 19, 20, 23, 24, 25, 26, 27)]
    rows_w = []
    for i in range(5):                     # Sales: in Mon-Thu, never Friday
        rows_w.append({"eid": "S%d" % i, "department": "Sales",
                       "designation": "Exec",
                       "days": {d: punch(d, 10 if i < 4 else 12, 18)
                                for d in wk if d not in ("2026-11-20",
                                                         "2026-11-27")}})
    for i in range(5):                     # Ops: every day
        rows_w.append({"eid": "O%d" % i, "department": "Ops",
                       "designation": "Officer",
                       "days": {d: punch(d, 9, 17) for d in wk}})
    rows_w.append({"eid": "J", "department": "Workplace",
                   "designation": "Janitor",
                   "days": {d: punch(d, 6, 15) for d in wk}})
    dw = tv.dept_weekdays(rows_w, None, lambda r: r == "Janitor")
    sales = next(d for d in dw["depts"] if d["name"] == "Sales")
    same("weekdays: Sales in Mon-Thu, never Friday",
          [round(v, 2) for v in sales["by_day"]], [1.0, 1.0, 1.0, 1.0, 0.0])
    same("weekdays: Sales usually 4 days a week, 4 of 5 in by 11",
          (sales["days_week"], round(sales["in_by"], 2)), (4.0, 0.8))
    same("weekdays: the workforce left out, teams only",
          [d["name"] for d in dw["depts"]], ["Ops", "Sales"])
    same("weekdays: the campus row has everyone but the workforce",
          (dw["campus"]["people"], dw["days"]), (10, 10))
    same("weekdays: nothing without punches", tv.dept_weekdays([]), None)
    # Emergency headcount (3 Dec): people per floor from the latest pass
    floor = lambda r: r["floor"]                         # noqa: E731
    hc = tv.headcount([
        {"room": "A", "floor": "Ground floor", "status": "occupied", "people": 4},
        {"room": "B", "floor": "Ground floor", "status": "empty", "people": 0},
        {"room": "C", "floor": "First floor", "status": "occupied",
         "people": None},
        {"room": "D", "floor": "First floor", "status": "unknown"},
        {"room": "Gym", "floor": "Basement", "status": "occupied", "people": 3,
         "private_now": True}],
        floor, ["Ground floor", "First floor", "Basement"])
    same("headcount: people per floor, an occupied room with no count is 1, "
          "a room not answering and private hours not counted",
          hc, [("Ground floor", 4, 1, 0), ("First floor", 1, 1, 1),
               ("Basement", 0, 0, 1)])
    hh = tv.headcount_html("dark", hc, 3)
    same("headcount: the total, the pass's age, the rooms not answering",
          ("now: 5 people" in hh, "3 min ago" in hh, "2 rooms not answering"
           in hh), (True, True, True))
    calm = tv.summary([dict(room="Busy", status="occupied", level="Green",
                            people=3)], 67.0, people_now=4)
    same("today: nothing to do is said plainly; a better head count wins",
          ("Nothing needs you" in tv.page("light", calm, "x", "y"),
           calm["people"]), (True, 4))
    # 17 Dec: who came in today by face, on the front door's campus card
    import productivity_view as prv
    staff = ([{"eid": "T%d" % i, "department": "Technology",
               "designation": "Engineer"} for i in range(4)]
             + [{"eid": "S1", "department": "Sales", "designation": "Lead"},
                {"eid": "J1", "department": "Workplace",
                 "designation": "Janitor"},
                {"eid": "J2", "department": "Workplace",
                 "designation": "Office Boy"}])
    faces = {"T0": {"2026-12-17": [600.0, 700.0, 3]},
             "T1": {"2026-12-17": (610.0, 960.5, 5)},
             "T2": {"2026-12-17": (620.0, 640.0, 2)},
             "S1": {"2026-12-17": (630.0, 650.0, 1)},
             "J1": {"2026-12-17": (500.0, 900.0, 4)},
             "T3": {"2026-12-16": (600.0, 700.0, 3)}}
    st_ = prv.seen_today(staff, faces, "2026-12-17")
    same("seen today: staff, employees, support staff, of each",
         (st_["in"], st_["office"], st_["workforce"], st_["of"],
          st_["crew_of"], st_["as_of"]), (5, 4, 1, 7, 2, "16:00"))
    same("seen today: a team under three is not named",
         st_["depts"], [("Technology", 3)])
    same("seen today: nobody named, nothing", prv.seen_today(
        staff, faces, "2026-12-18"), None)
    fb = ov.presence_line(st_)
    same("card: came in today, the figures and the team",
         ("Came in today" in fb, "5<small" in fb, "/ 7" in fb,
          "Technology <b>3</b>" in fb, "Sales" in fb), (True,) * 4 + (False,))
    # 17 Dec, the security head: IN / OUT -- the turnstile sees faces only
    # on the way out, so a last face at the gate is "out"; seen inside after
    # it (T0 came back in) is "in"
    gate = {"T0": {"2026-12-17": 650.0}, "T2": {"2026-12-17": 640.0},
            "J1": {"2026-12-17": 900.0}, "S1": {"2026-12-16": 700.0}}
    io = prv.seen_today(staff, faces, "2026-12-17", gate=gate)
    same("in / out: last seen at the gate is out, seen inside since is in",
         (io["inside"], io["left"], io["quiet"], io["in"]), (3, 2, 0, 5))
    # at 17:00, a face older than 3 h is "not seen lately", never "out"
    io = prv.seen_today(staff, faces, "2026-12-17", gate=gate,
                        now_min=17 * 60)
    same("in / out at 17:00: in (seen in 3 h), out, not seen lately",
         (io["inside"], io["left"], io["quiet"]), (1, 2, 2))
    same("in / out by team, support staff a line of its own",
         io["dept_io"], [("Technology", 1, 1, 1), ("Support staff", 0, 1, 0)])
    same("no gate given: the old card, no in / out",
         "left" in prv.seen_today(staff, faces, "2026-12-17"), False)
    ib = ov.presence_line(io)
    same("card: IN, OUT, NOT SEEN big, the teams', what each means",
         ("In / Out today" in ib, ">1</div>" in ib, ">2</div>" in ib,
          "NOT SEEN" in ib and "3 h+" in ib, "Technology" in ib,
          "Support staff" in ib,
          "leaving through the turnstile" in ib, "Sales" in ib),
         (True,) * 7 + (False,))
    # 18 Dec (Shamroze: 69 in the office, the card 20): the card says it is
    # the faces known, not the head count, and puts the camera count beside
    ib = ov.presence_line(dict(io, counted=69))
    same("card: not a head count; the cameras' 69 beside the 5 known",
         ("Not a head count" in ib, "count 69 people" in ib,
          "only the 5 a camera knew" in ib, "5 known by face today" in ib),
         (True,) * 4)
    # 21 Dec (Shamroze: "na pehchano, in out to theek batao ... entrance pe
    # line draw karo"): the gate's own count, big, above the faces
    g = {"in": 131, "out": 42, "since": "05:10", "last": "13:07:22",
         "hours": {"9": [60, 2], "10": [71, 40]}}
    ib = ov.presence_line(dict(io, counted=69, gate_line=g))
    same("card: the gate's count first and big, the faces below as who",
         (ib.index("Through the gate today") < ib.index("Who, by face"),
          ">131</div>" in ib, ">42</div>" in ib, "44px" in ib,
          "all day" in ib and "last 13:07" in ib, "In / Out today" in ib),
         (True,) * 5 + (False,))
    ib = ov.presence_line(dict(io, gate_line=dict(g, since="12:50")))
    same("  counted from midday: it says since when",
         ("since 12:50" in ib, "Counting began at 12:50" in ib), (True, True))
    # 21 Dec (Shamroze: "how in can be less and out can be more?")
    late = ov.gate_block({"in": 2, "out": 5, "since": "17:00"})
    same("  more out than in: why, never the bare difference",
         ("OUT is higher because counting began at 17:00" in late,
          "3 more out" in late), (True, False))
    same("  a whole day: more inside than at midnight, never \"N inside\"",
         ("89 more inside than at midnight" in ov.gate_block(g),
          "still inside" in ov.gate_block(g)), (True, False))
    same("  a whole day with more out than in",
         "75 fewer inside than at midnight" in ov.gate_block(
             dict(g, **{"in": 631, "out": 706})), True)
    none = dict(io, inside=0, left=0, quiet=0, gate_line=g)
    same("  nobody known by face yet: the gate alone",
         ("Through the gate" in ov.presence_line(none),
          "Who, by face" in ov.presence_line(none)), (True, False))

    # 17 Dec night: who comes when -- the workforce by group (3+), office
    # staff by department, a round-the-clock group set apart
    import today_view as tv

    def att(eid, dept, role, days):
        return {"eid": eid, "department": dept, "designation": role,
                "days": {d: {"first_in": "ts:%sT%s" % (d, t),
                             "last_out": "ts:%sT19:00" % d, "closed": True}
                         for d, t in days.items()}}
    week = ["2026-11-%02d" % d for d in (23, 24, 25, 26, 27)]
    rows = ([att("j%d" % i, "Admin", "Janitor", {d: "07:4%d" % i
                                                 for d in week})
             for i in range(3)]
            + [att("g%d" % i, "Admin", "Guard",
                   {d: "00:05" if d == week[0] else "07:0%d" % i
                    for d in week})
               for i in range(3)]
            + [att("t%d" % i, "Technology", "Engineer",
                   {d: "10:%02d" % (10 * i) for d in week}) for i in range(5)]
            + [att("o1", "Admin", "Office boy", {d: "08:00" for d in week})])
    ar = tv.arrivals(rows, None, prv.crew_group)
    same("arrivals: office by department, workforce by group of 3+",
         (ar["office"]["campus"]["people"],
          [d["name"] for d in ar["office"]["depts"]],
          sorted(d["name"] for d in ar["crew"]), ar["office"]["last"]),
         (5, ["Technology"], ["Gate and security", "Janitorial"],
          "2026-11-27"))
    # 18 Dec: the workforce's day shift only, people an hour on an average
    # day, and a tap on a row opens them
    gate = [d for d in ar["crew"] if d["name"] == "Gate and security"][0]
    same("the gate: day shift only, a fifth of days at night left out",
         (round(gate["first"], 2), round(gate["off_share"], 2),
          gate["arrive"]), (7.0, 0.2, {7: 2.4}))
    same("people an hour: janitors 3 at 07, office 5 at 10, leaving at 19",
         (ar["crew"][1]["arrive"], ar["office"]["campus"]["arrive"],
          ar["office"]["campus"]["leave"]),
         ({7: 3.0}, {10: 5.0}, {19: 5.0}))
    for theme in ("dark", "light"):
        ab = ov.arrivals_block(ar, theme)
        same("%s: who comes when -- first in the gate's day shift; half in; "
             "AC from; a row opens to its times and people an hour; every "
             "department" % theme,
             ("Who comes when" in ab, ">07:00<" in ab, "Janitorial" in ab,
              ">10:20<" in ab, "~09:45" in ab, '<details class="ec-arr">'
              in ab, "Leaving from" in ab, "Arriving &middot; people" in ab,
              "Day shift only: 20%" in ab, "Every department (1)" in ab,
              "in shifts" in ab, "02 Dec" in ab),
             (True,) * 10 + (False, False))
    same("no data: no card", ov.arrivals_block(None), "")

    print()
    if FAILURES:
        print("%d FAILURE(S): %s" % (len(FAILURES), "; ".join(FAILURES)))
        return 1
    print("all checks passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
