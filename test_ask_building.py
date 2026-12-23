"""Ask the building (ask_building.py / .js): what it is given, what it knows of
typed words, and that it stays a layer the 3D can live without. What it does in
the 3D is walk_tools/ask_try.py's."""
import datetime as dt
import json
import re

import ask_building as ab
import chatbot
import twin_rooms

failed = 0


def check(name, got, want):
    global failed
    if got == want:
        print("ok   %s" % name)
    else:
        failed += 1
        print("FAIL %s\n     got  %r\n     want %r" % (name, got, want))


H = twin_rooms.campus_rooms("140-H")
CD = twin_rooms.campus_rooms("141-C/D")
where = ab.places(H)
check("a place is its own room", where["Prompt Cafe"], "Prompt Cafe")
check("the entrance is made of several of the loop's rooms",
      where["140-H After Entrance"], "140-H Entrance")

# ---- the ACs a camera sees running
NOW = dt.datetime(2026, 12, 23, 21, 0, tzinfo=dt.timezone.utc)
items = [
    {"room": "Prompt Cafe", "state": "on", "counted": 2, "exact": True,
     "kw": 5.0, "count": 5, "alerts": True},
    {"room": "Creative Room", "state": "on", "counted": 1, "exact": False,
     "kw": 1.5, "count": 2, "alerts": True},
    {"room": "Mosque", "state": "off", "counted": 0, "exact": True, "kw": 0,
     "count": 2, "alerts": True},
    {"room": "Data Centre Operations", "state": "on", "counted": 1,
     "exact": True, "kw": 5.0, "count": 1, "alerts": False},
    {"room": "Not in the 3D", "state": "on", "counted": 1, "exact": True,
     "kw": 1.0, "count": 1, "alerts": True}]
got = ab.running(items, where, 81.0, 0.5,
                 {"Prompt Cafe": NOW - dt.timedelta(minutes=63)}, NOW)
check("rupees an hour as the page has them: kW x half x the rate",
      got["Prompt Cafe"], {"rs": 202, "on": 2, "of": 5, "min": 63})
check("how many run is said only where it was counted, since when only where "
      "it was seen", got["Creative Room"],
      {"rs": 61, "on": None, "of": 2, "min": None})
check("an AC that is off, a server room and a room the 3D has not are left "
      "out", sorted(got), ["Creative Room", "Prompt Cafe"])

# ---- the week, the meeting rooms, the round
check("the week's waste, dearest first, nothing under a rupee",
      ab.week({"Mosque": (363.4, 6.4), "Prompt Cafe": (551.0, 7.31),
               "Marketing": (0.4, 0.1), "Elsewhere": (900, 9)}, where),
      [["Prompt Cafe", 551, 7.3], ["Mosque", 363, 6.4]])
check("its days", ab.span([dt.date(2026, 12, d) for d in range(16, 23)]),
      "16–22 Dec")
check("its days over a month's end",
      ab.span([dt.date(2026, 11, 28), dt.date(2026, 12, 4)]), "28 Nov–4 Dec")
check("the smallest meeting room first",
      ab.free({"140-H Board Room": 10, "Basement Meeting Room": 7,
               "141 MR 01 (1st floor)": 6}, where),
      [["Basement Meeting Room", 7], ["140-H Board Room", 10]])
ROUND = {"walks": [{"at": 1350, "rooms": [("Prompt Cafe", .9),
                                          ("140-H Entry Area", .3),
                                          ("140-H After Entrance", .2)]},
                   {"at": 1500, "rooms": [("Elsewhere", .5)]},
                   {"at": 1620, "rooms": [("Mosque", .4)]}],
         "none": 7.31, "hours": 2.55}
check("the round's times and places, each place once, a walk past nothing "
      "left out", ab.night(ROUND, where),
      {"walks": [{"at": "22:30", "rooms": ["Prompt Cafe", "140-H Entrance"]},
                 {"at": "03:00", "rooms": ["Mosque"]}],
       "none": 7.3, "hours": 2.5})
check("no round, nothing", ab.night(None, where), None)

# ---- a link may ask for a place or a button, never put words on the page
names = [p["name"] for p in H]
check("a link asks for a place", ab.wanted("Prompt Cafe", names),
      "Prompt Cafe")
check("a link asks a question", ab.wanted("now", names), "now")
check("a link's own words are let go",
      ab.wanted("<img src=x onerror=alert(1)>", names), None)

# ---- the words
check("every question on a button has its words",
      sorted(ab.WORDS), sorted(k for k, _ in ab.CHIPS))


def key_of(text):
    """ask_building.js's choice of a question, by the same words."""
    said, best = set(chatbot._spelt(text)), (0, None)
    for k, _ in ab.CHIPS:
        for p in ab.WORDS[k]:
            w = chatbot._spelt(p)
            if w and set(w) <= said and len(w) > best[0]:
                best = (len(w), k)
    return best[1]


for text, want in [("abhi kis cheez par dhyan dun", "now"),
                   ("kahan AC on hai", "now"), ("what needs me now", "now"),
                   ("sab log kahan hain", "people"),
                   ("koi khali meeting room hai", "free"),
                   ("free room", "free"),
                   ("sabse zyada waste kahan", "waste"),
                   ("raat ka round", "night"), ("guard round", "night"),
                   ("hello", None)]:
    check("asked: %s" % text, key_of(text), want)

# ---- a layer the 3D can live without
tag = ab.script_tag()
check("the box and its words are on the page", (
    tag.count("<script"), 'id="askData"' in tag), (2, True))
check("nothing in it closes the script early",
      len(re.findall(r"</script", tag)), 2)
blob = re.search(r'id="askData">(.*?)</script>', tag, re.S).group(1)
check("its words are read back", sorted(json.loads(blob)),
      ["alias", "chips", "hindi", "spelt", "stop", "way", "words"])
js = open(ab.JS, encoding="utf-8").read()
check("it reaches the 3D by its two doors only",
      sorted(set(re.findall(r"window\.(twin\w+)", js))),
      ["twinScene", "twinWalk"])
check("nothing kept, nothing sent, no address outside", re.findall(
    r"localStorage|sessionStorage|fetch\(|XMLHttpRequest|sendBeacon|https?://"
    r"(?!www\.w3\.org)", js), [])
check("none of the page's placeholders in it (twin_rooms.page)",
      "__" in js, False)
check("no person in it: a room's figures only",
      re.findall(r"\b(desk|employee|nodesk|faces?)\b", re.sub(
          r"//[^\n]*", "", js)), [])
was = ab.JS
ab.JS = "nowhere.js"
check("without its file the 3D is as it was", ab.script_tag(), "")
ab.JS = was
rooms_js = open("twin_rooms.js", encoding="utf-8").read()
check("the cafe's stair goes up from the first floor",
      bool(re.search(r"id: 'cafe'[^}]*lo: 1, hi: 2", rooms_js)), True)
check("no way is drawn by a fire exit", re.findall(
    r"id: '(cf|pe|fire)\w*'", rooms_js), [])

dash = open("rooms_dashboard.py", encoding="utf-8").read()
check("the page hands it over and lets it fail alone",
      ('data["ask"] = twin_ask(df, now, campus_)' in dash,
       "ask_building.wanted(text, where.values())" in dash), (True, True))
page = twin_rooms.page(dict(twin_rooms.scene(), ask={"open": None}),
                       height=900)
check("it is on the 3D's page, before the drill's or after, once",
      page.count('id="askData"'), 1)

print("\n%s" % ("all passed" if not failed else "%d FAILED" % failed))
raise SystemExit(1 if failed else 0)
