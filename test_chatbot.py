"""Check the corner chat (chatbot.py): the typed words reach the right
choice, a reading goes through the form's checks before the one save, and
nothing it says carries a serial number or a person."""
import re
from datetime import date, datetime, time, timedelta, timezone

import pandas as pd

import chatbot as cb

PKT = timezone(timedelta(hours=5))
NOW = datetime(2026, 12, 7, 18, 7, tzinfo=PKT)
FAILURES = []


def check(name, got, want):
    if got != want:
        FAILURES.append("%s: got %r, want %r" % (name, got, want))


def ok(name, cond):
    if not cond:
        FAILURES.append(name)


# ------------------------------------------------------------ the words
for text, want in (("meter reading dalni hai", "reading"),
                   ("reading", "reading"), ("bill dekhna", "bills"),
                   ("kitna bill aya", "bills"), ("bijli", "bills"),
                   ("ac stats", "ac"), ("AC chal raha hai?", "ac"),
                   ("employees kab aate hain", "hours"),
                   ("kab jate", "hours"), ("menu", "menu"), ("hi", "menu"),
                   ("asdf", None), ("", None)):
    check("intent %r" % text, cb.intent(text), want)
ok("'acceptance' is not the ac", cb.intent("acceptance") != "ac")
# 23 Dec: as Shamroze types them; until then half went to the wrong answer
for text, want in (("abhi kitne log hain", "headcount"),
                   ("kitny log hyn abi", "headcount"),
                   ("office me kon kon hai", "headcount"),
                   ("aaj kitna paisa zaya hua", "waste"),
                   ("konse room sbse zada energy waste krte hyn", "waste"),
                   ("tm kitne room monitor kr rahe ho", "watched"),
                   ("140 me kitne ac monitor kr rhe ho", "watched"),
                   ("141 cd kitne rooms monitor", "watched"),
                   ("कौन से रूम सबसे ज़्यादा एनर्जी वेस्ट करते हैं", "waste"),
                   ("तुम कितने रूम मॉनिटर कर रहे हो", "watched"),
                   ("कितने एसी मॉनिटर कर रहे हो", "watched"),
                   ("एसी चल रहा है", "ac"), ("कितने लोग हैं", "headcount"),
                   ("kitne ac chal rahe hain", "ac"),
                   ("kitne room khali hain", "today"),
                   ("kitne room me log hain", "headcount"),
                   ("ac on karna chahiye kab", "ac_hours"),
                   ("141 ka bill", "campus_bills"),
                   ("sardi me kitna kharcha hota", "campus_bills"),
                   ("is month ka bill ktna h", "bills"),
                   ("staff kitne baje aata hai", "hours"),
                   ("hr kb khali hota h", "empties"),
                   ("ground floor kab khali hota hai", "empties"),
                   ("ac kis time on krna chahiye", "ac_hours"),
                   ("genset kitna diesel khata h", "prices"),
                   ("raat me kya zaya hua", "last_night"),
                   ("paise kaise bachayein", "ideas"),
                   ("konsa camera nahi chal raha", "cameras"),
                   ("kya chal raha hai", "today"),
                   ("bill zyada kyun aya", "heat"),
                   ("excel me data chahiye", "pages"),
                   ("ye dashboard kya karta hai", "about"),
                   ("aaj ki reading likh lo", "reading"),
                   ("shukriya", "thanks")):
    check("intent %r" % text, cb.intent(text), want)

check("number with commas", cb.parse_number("1,23,456"), 123456.0)
check("number in words", cb.parse_number("reading 45678 hai"), 45678.0)
check("two numbers", cb.parse_number("12 34"), None)
check("no number", cb.parse_number("abc"), None)
check("zero", cb.parse_number("0"), None)

today = NOW.date()
check("aaj", cb.parse_day("aaj", today), today)
check("kal", cb.parse_day("kal", today), today - timedelta(days=1))
check("dd/mm", cb.parse_day("05/12", today), date(2026, 12, 5))
check("dd/mm/yyyy", cb.parse_day("5-12-2026", today), date(2026, 12, 5))
check("iso", cb.parse_day("2026-12-01", today), date(2026, 12, 1))
check("future dd/mm is last year", cb.parse_day("25/12", today),
      date(2025, 12, 25))
check("future iso refused", cb.parse_day("2026-12-20", today), None)
check("bad date", cb.parse_day("31/02", today), None)

check("6:30 pm", cb.parse_time("6:30 pm"), time(18, 30))
check("18:30", cb.parse_time("18:30"), time(18, 30))
check("9am", cb.parse_time("9am"), time(9, 0))
check("shaam 6", cb.parse_time("shaam 6"), time(18, 0))
check("12 am", cb.parse_time("12 am"), time(0, 0))
check("25:00", cb.parse_time("25:00"), None)

METERS = [("gf_basement", "Ground floor + basement"),
          ("first_cafe", "First floor + cafe")]
check("meter 1", cb.match_meter("1", METERS), "gf_basement")
check("meter cafe", cb.match_meter("cafe wala", METERS), "first_cafe")
check("meter gf", cb.match_meter("gf", METERS), "gf_basement")
check("meter both", cb.match_meter("floor", METERS), None)
check("meter 3", cb.match_meter("3", METERS), None)

# ------------------------------------------------------------ a reading
READINGS = pd.DataFrame({
    "meter": ["gf_basement", "gf_basement"],
    "taken": pd.to_datetime(["2026-12-05 18:00", "2026-12-06 18:00"])
    .tz_localize(PKT).tz_convert("UTC"),
    "reading": [100000.0, 100300.0]})
SAVED = []


def ctx(**over):
    c = {"meters": METERS, "now": NOW, "hours_ok": True,
         "bills": lambda: ["bills"], "ac": lambda: ["ac"],
         "prices": lambda: ["prices"], "bill_meters": lambda: ["meters"],
         "hours": lambda: ["hours"],
         "last": lambda code: (100300.0, pd.Timestamp("2026-12-06 18:00",
                                                       tz=PKT))
         if code == "gf_basement" else None,
         "check": lambda code, v, at: cb.check_reading(READINGS, code, v, at,
                                                       300.0),
         "save": lambda code, v, at: SAVED.append((code, v, at))}
    c.update(over)
    return c


def talk(*said, c=None):
    c = c or ctx()
    state, out = cb.new_state(), []
    for s in said:
        state, replies, buttons = cb.step(state, s, c)
        out.append((replies, buttons))
    return state, out


state, out = talk("")
check("greets with its choices", [b[0] for b in out[0][1]],
      ["today", "reading", "bills", "saving", "ac", "waste", "watched",
       "help", "hours", "safety"])
ok("greeting", cb.GREETING in out[0][0])

state, out = talk("go:reading", "m:gf_basement", "100,520", "d:today",
                  "c:yes")
ok("asks for the meter", out[0][0][0].startswith("Which meter?"))
ok("last reading said", "100,300" in out[1][0][0])
check("asks the day", out[2][1][0][0], "d:today")
ok("confirm says the units", any("220 units" in x for x in out[3][0]))
check("saved once", len(SAVED), 1)
code, v, at = SAVED[-1]
check("saved meter", (code, v), ("gf_basement", 100520.0))
check("saved at five minutes", (at.hour, at.minute), (18, 5))
ok("saved said", out[4][0][0].startswith("✅ Saved"))
check("flow ends", state["flow"], None)

# 23 Dec: the numbers typed as they are ("38258 and 56638"): each goes to the
# meter whose last reading it passes, and is asked about before it is saved
TWO = {"gf_basement": 38000.0, "first_cafe": 56400.0}


def two(**over):
    return ctx(last=lambda code: (TWO[code], pd.Timestamp(
        "2026-12-06 18:00", tz=PKT)), check=lambda code, v, at: {
            "level": "ok" if v >= TWO[code] else "low",
            "units": v - TWO[code]}, **over)


check("a number's meter", [cb.by_value(v, two()) for v in
                           (38258, 56638, 37000, 99000)],
      ["gf_basement", "first_cafe", None, None])
check("two meters about as near: not guessed", cb.by_value(1300, ctx(
    last=lambda code: ({"gf_basement": 1000.0, "first_cafe": 900.0}[code],
                       NOW))), None)
SAVED.clear()
state, out = talk("38258 and 56638", "d:today", "c:yes", "c:yes", c=two())
ok("both named, then the day", "Ground floor + basement: 38,258" in
   out[0][0][0] and "First floor + cafe: 56,638" in out[0][0][0]
   and out[0][1][0][0] == "d:today")
ok("the first asked before saving", "38,258" in out[1][0][0]
   and "258 units" in out[1][0][1])
ok("then the second", "✅ Saved" in out[2][0][0] and "56,638" in out[2][0][1])
check("both saved, each to its meter", [(c_, v_) for c_, v_, _ in SAVED],
      [("gf_basement", 38258.0), ("first_cafe", 56638.0)])
check("  and the flow ends", (state["flow"], state["more"]), (None, []))
SAVED.clear()
state, out = talk("aaj ki reading 56,638 hai", "c:yes", c=two())
ok("one number with 'aaj': asked at once", "Save **First floor + cafe" in
   out[0][0][0] and len(SAVED) == 1)
state, out = talk("kal ki reading 38258 or 56638", "t:18:00", c=two())
ok("'kal': yesterday, the time asked", "yesterday" in out[0][0][0]
   and "what time" in out[0][0][1] and "Save **Ground" in out[1][0][0])
state, out = talk("go:reading", "38258", c=two())
ok("the number where the meter is asked", "Ground floor + basement: 38,258"
   in out[1][0][0])
check("a reading's moment in Karachi's time",
      cb.when_text(pd.Timestamp("2026-12-22 11:31", tz="UTC")),
      "Tue 22 Dec, 4:31 pm")
state, out = talk("37900 aaj", c=two())
ok("a little under the last reading: said, nothing begun",
   "under the last reading of Ground" in out[0][0][0]
   and "38,000" in out[0][0][0] and state["flow"] is None)
ROOMS = ["Old Finance Room", "141 Finance Room", "141 Finance Lobby",
         "Genset Area", "Mosque", "Creative Room"]
rc = two(room=lambda r: ["ROOM " + r], room_names=ROOMS)
state, out = talk("finance room me koi hai", "141 Finance Room", c=rc)
check("three finance rooms: asked which", [b[0] for b in out[0][1]],
      ["141 Finance Lobby", "141 Finance Room", "Old Finance Room",
       "go:menu"])
check("  and the button answers that one", out[1][0],
      ["ROOM 141 Finance Room"])
check("the mosque by its Urdu name", talk("masjid ka ac on hai", c=rc)[1][0][0],
      ["ROOM Mosque"])
check("the genset's diesel is a price", talk("genset kitna diesel khata h",
                                             c=rc)[1][0][0], ["prices"])
check("the genset area is a room", talk("genset area", c=rc)[1][0][0],
      ["ROOM Genset Area"])
check("room 32 is one in each building", cb.room_choices(
    "room 32 ka ac", ["Room 32 (green carpet)", "141 Room 32 (2nd floor)",
                      "141 Room 2 (1st floor)"]),
      ["141 Room 32 (2nd floor)", "Room 32 (green carpet)"])
for text in ("33000", "140", "bill 2026", "0300-1234567"):
    ok("no reading made of %r" % text,
       talk(text, c=two())[0]["flow"] is None)
SAVED.clear()

SAVED.clear()
state, out = talk("reading dalni", "gf", "99000", )
ok("lower asks the day first", out[2][1][0][0] == "d:today")
state, out = talk("reading dalni", "gf", "99000", "aaj")
ok("lower is refused", out[3][0][0].startswith("**Not saved:**"))
check("lower back to the number", state["stage"], "value")
check("nothing saved", SAVED, [])

# a typo far above the meter's day: asked, saved only on yes
state, out = talk("go:reading", "m:gf_basement", "1003000", "d:today")
ok("jump warned", any("far more" in x for x in out[3][0]))
state, out = talk("go:reading", "m:gf_basement", "1003000", "d:today",
                  "c:no")
check("no -> number again", state["stage"], "value")
check("still nothing saved", SAVED, [])

# a past day asks the time, and refuses a time still to come
state, out = talk("go:reading", "m:gf_basement", "100100", "kal", "6 am")
ok("past day: time asked", "time" in out[3][0][0])
ok("between: confirm", state["stage"] == "confirm")
state, out = talk("go:reading", "m:gf_basement", "100400", "05/12",
                  "t:18:00")
check("higher than the next reading refused", state["stage"], "value")

state, out = talk("go:reading", "m:gf_basement", "100520", "aaj", "menu")
check("menu cancels", state["flow"], None)


def boom(*a):
    raise PermissionError("read-only")


state, out = talk("go:reading", "m:gf_basement", "100520", "aaj", "haan",
                  c=ctx(save=boom))
ok("read-only said", "read-only" in out[4][0][0])

state, out = talk("go:reading", c=ctx(meters=[]))
ok("no meters here", "no meter" in out[0][0][0])
state, out = talk("go:reading", c=ctx(meters=METERS[:1]))
ok("one meter: straight to the number", state["stage"] == "value")

# the energy-only edition: no teams' hours
state, out = talk("", c=ctx(hours_ok=False))
check("no hours button", [b[0] for b in out[0][1]],
      ["today", "reading", "bills", "saving", "ac", "waste", "watched",
       "help", "safety"])
state, out = talk("kab aate", c=ctx(hours_ok=False))
ok("hours refused", "not part" in out[0][0][0])
state, out = talk("bill", "ac", "kab aate", "solar vs genset", "unit price")
check("answers", [o[0] for o in out], [["bills"], ["ac"], ["hours"],
                                       ["prices"], ["prices"]])
state, out = talk("bill", "go:bill_meters")
check("bills then the meters button", out[0][1][0], ("go:bill_meters",
                                                     "Meter by meter"))
check("meter by meter", out[1][0], ["meters"])
for text in ("genset ka fuel average", "diesel rate", "KE unit price"):
    check("intent %r" % text, cb.intent(text), "prices")
check("Solar vs genset under Bills", out[0][1][2],
      ("go:prices", "Solar vs genset"))

# 17 Dec evening: the help, A to Z (chat_help.py)
import chat_help                                            # noqa: E402
for text, key in (("help", "help"), ("project kya hai", "about"),
                  ("ye kaise kaam karta hai", "how"),
                  ("peak hours kab hain", "peak"), ("off-peak", "peak"),
                  ("3d kahan dekhun", "3d"), ("links do", "pages"),
                  ("pictures safe hain?", "privacy"), ("mdi", "mdi"),
                  ("naya bill", "bills"), ("ac on hai?", "ac")):
    check("intent %r" % text, cb.intent(text), key)
HI = {"peak": (18.5, 22.5), "links": {"3D": "?campus=140-H&view=3D",
                                      "Today": "?campus=140-H&view=Today"}}
state, out = talk("go:help", "go:peak", "go:3d", "go:pages",
                  c=ctx(help_info=HI))
ok("help: short, with topics", len(out[0][0]) == 1 and
   [b[0] for b in out[0][1]][:len(chat_help.TOPICS)] ==
   ["go:" + k for k, _ in chat_help.TOPICS])
ok("peak: 6:30 pm - 10:30 pm, off-peak 20 hours",
   "6:30 pm – 10:30 pm" in out[1][0][0] and "20 hours" in out[1][0][1])
ok("peak: our MDI one tap away", ("go:mdi", "Peak (MDI)") in out[1][1])
ok("3d: a link to the tab", "(?campus=140-H&view=3D)" in out[2][0][-1])
ok("every answer short", all(len(o[0]) <= 6 for o in out))
ok("pages: a tab with no link stays plain text",
   "• Rooms —" in "\n".join(out[3][0]))
ok("link drawn as the page's own link",
   '<a href="?campus=140-H&amp;view=3D" target="_self"'
   in cb.bubble("bot", ["[3D](?campus=140-H&view=3D)"]))
ok("an outside link is never drawn",
   "<a " not in cb.bubble("bot", ["[x](https://evil.example)"]))
ok("no help_info: still answers", chat_help.answer("peak")[0].startswith(
    "**Peak:** 6:30 pm"))

# ------------------------------------------------------------ the answers
P = {"cols": ["Used Sun 06 Dec", "This bill so far", "This bill, expected",
              "Last bill, Nov 2026"],
     "rows": [("Ground floor + basement", [300.0, 2000.0, 9000.0, 9500.0]),
              ("First floor + cafe", [150.0, 1000.0, 4500.0, None])],
     "total": [450.0, 3000.0, 13500.0, None],
     "pace": {"units": 13500.0, "rs": 900000.0, "span": "07 Nov to 07 Dec"},
     "left_out": ["Last bill, Nov 2026"]}
lines = cb.bills_lines(P)
ok("bills per meter", lines[0].startswith("**Ground floor + basement**"))
ok("bills both", any(x.startswith("**Both meters**") for x in lines))
ok("bills pace", any("Rs 900,000" in x for x in lines))
ok("no serial in bills", not any(re.search(r"\bT[YU]\d{5}\b", x)
                                 for x in lines if isinstance(x, str)))
ok("bills none", "No meter" in cb.bills_lines(None)[0])

live = [{"room": "Creative Room", "state": "on", "waste": True,
         "running": 2, "count": 3},
        {"room": "Admin Room", "state": "on", "waste": False},
        {"room": "Finance", "state": "off", "waste": False}]
lines = cb.ac_lines(live, {"seen_waste_rs": 1234.0, "seen_waste_kwh": 18.0})
ok("ac running count", "2 of 3 rooms" in lines[0])
ok("ac waste room", any("Creative Room (2 of 3 units)" in x for x in lines))
ok("ac today", any("Rs 1,234" in x for x in lines))
ok("ac none read", "No air" in cb.ac_lines([], None)[0])

DH = {"days": 10, "campus": {"name": "", "people": 120, "first": 9.0,
                             "typical": 10.5, "most_in": 11.25,
                             "leave_from": 18.0, "most_gone": 20.5},
      "depts": [{"name": "Creative", "people": 12, "first": 10.0,
                 "typical": 11.0, "most_in": 12.0, "leave_from": None,
                 "most_gone": None}]}
lines = cb.hours_lines(DH, "140-H")
ok("hours campus", any("half in by 10:30 am" in x for x in lines))
ok("hours dept", any(x.startswith("**Creative** (12 people)")
                     for x in lines))
ok("hours quiet", any("after 8:30 pm" in x for x in lines))
ok("hours none", "not here" in cb.hours_lines(None)[0])

ROWS = [{"month": "2026-09", "meter": "a", "units": 9000, "rs": 600000,
         "end": date(2026, 9, 7), "bad": False},
        {"month": "2026-09", "meter": "b", "units": 6000, "rs": 400000,
         "end": date(2026, 9, 7), "bad": False},
        {"month": "2026-10", "meter": "a", "units": 11623, "rs": 800000,
         "end": date(2026, 10, 7), "bad": False},
        {"month": "2026-10", "meter": "b", "units": 7440, "rs": 500000,
         "end": date(2026, 10, 8), "bad": False},
        {"month": "2026-11", "meter": "a", "units": 9000, "rs": 640000,
         "end": date(2026, 11, 7), "bad": False}]
months = cb.bill_months(ROWS)
check("months", [m["label"] for m in months],
      ["Sep 2026", "Oct 2026", "Nov 2026"])
check("month sums", (months[1]["units"], months[1]["rs"]), (19063.0,
                                                           1300000.0))
lines = cb.bill_history(months, 2, {
    "units": 20000, "rs": 1400000, "span": "07 Nov to 07 Dec",
    "vs": [("Last bill, Oct 2026", 19063.0), ("Nov 2025", 25000.0)]})
check("and the same bill a year before, never the last one twice",
      [x for x in lines if isinstance(x, str) and "other years" in x],
      ["The same bill of other years: Nov 2025 25,000 units (-20% now)."])
ok("last whole bill is Oct (Nov has one meter)",
   lines[0].startswith("**Last bill: Oct 2026** (to 8 Oct 2026): 19,063 "
                       "units, **Rs 1,300,000**"))
ok("against Sep", any("+30%" in x for x in lines if isinstance(x, str)))
ok("this bill", any("Rs 1,400,000" in x for x in lines
                    if isinstance(x, str)))
chart = [x for x in lines if isinstance(x, dict)]
check("bill chart", chart[0]["chart"], [("Sep 26", 1000000),
                                        ("Oct 26", 1300000),
                                        ("Nov 26", 640000)])
ok("no bills", "No whole bill" in cb.bill_history([], 2)[0])

CFG = {"fuel_rs_per_litre": 385.32, "fuel_rate_date": "2026-08-16",
       "gensets": [{"site": "140-H", "kva": 200, "litres_per_hour": 28.8,
                    "tank_litres": 418,
                    "load_kw": {"summer": 36, "winter": 24}},
                   {"site": "141-C", "kva": 110, "litres_per_hour": 15.84}]}
check("engine at no load", round(cb.engine_litres(160, 0), 2), 4.78)
check("engine at a quarter", round(cb.engine_litres(160, 40), 2), 17.38)
check("engine at 36 of 160 kW", round(cb.engine_litres(160, 36), 1), 16.1)
check("engine over full", round(cb.engine_litres(160, 999), 2), 54.93)
rows = cb.genset_rows(CFG)
check("rated kW", rows[0]["kw"], 160.0)
check("Rs an hour", round(rows[0]["rs_h"]), 11097)
check("Rs a unit by season", [round(s["rs_unit"]) for s in rows[0]["seasons"]],
      [308, 462])
check("tank hours", round(rows[0]["tank_h"], 1), 14.5)
check("141-C has no load", rows[1]["seasons"], [])
lines = cb.price_lines(77.5, "the last 3 bills", CFG, 1500, "Since 31 Oct")
txt = [x for x in lines if isinstance(x, str)]
ok("ke rate", txt[0].startswith("**KE (grid): Rs 77.5 a unit**"))
ok("solar saved", any("Since 31 Oct: 1,500 kWh = about Rs 116,250 saved" in x
                      for x in txt))
h = next(x for x in txt if x.startswith("• **140-H**"))
ok("140-H per hour", "28.8 L an hour = **Rs 11,097 an hour**" in h)
ok("140-H a unit", "**Rs 308 a unit in summer**" in h and
   "**Rs 462 a unit in winter**" in h)
ok("140-H engine check", "~16 L an hour" in h and "fuel-dip" in h)
ok("140-H tank", "Full tank 418 L = Rs 161,064, lasts ~15 hours" in h)
c_ = next(x for x in txt if x.startswith("• **141-C**"))
ok("141-C needs its load", "no electricity meter" in c_)
# 9 Dec: a set with its maker's fuel table is reckoned on it
CAT = dict(CFG, gensets=[dict(CFG["gensets"][0], model="Cat DE200E0",
                              standby_kw=160, fuel_curve_lph={
                                  0.5: 21.5, 0.75: 32.8, 1.0: 41.8})])
hc = next(x for x in cb.price_lines(77.5, "the last bills", CAT)
          if x.startswith("• **140-H**"))
ok("140-H on Cat's own table", "Cat's own table for this set (Cat DE200E0) "
   "gives ~12 L an hour" in hc and "about 106 kW" in hc and "fuel-dip" in hc
   and "usual" not in hc)
ok("times KE", any("4× to 6× a KE unit" in x for x in txt))
chart = [x for x in lines if isinstance(x, dict)][0]["chart"]
check("price chart", chart, [("KE", 78), ("140-H summer", 308),
                             ("140-H winter", 462), ("Solar", 0)])
ok("no fuel", any("not set" in x for x in cb.price_lines(None, "", {})
                  if isinstance(x, str)))
check("lakh", [cb.short_rs(v) for v in (1464469, 95000, 68)],
      ["14.6L", "95k", "68"])
check("segments", cb.segments(["a", {"chart": [1]}, "b"]),
      [("text", ["a"]), ("chart", {"chart": [1]}), ("text", ["b"])])
check("greeting nudge", cb.greeting("read!"), [cb.GREETING, "read!"])
check("greeting plain", cb.greeting(), [cb.GREETING])
ok("chart not in the bubble", "chart" not in cb.bubble(
    "bot", ["x", {"chart": [("a", 1)]}]))

# HTML: escaped, bold kept
check("bubble escapes", cb.bubble("bot", ["<b>x</b> **y**"], face=False),
      '<div class="chat-b">&lt;b&gt;x&lt;/b&gt; <b>y</b></div>')
ok("bot bubble has the face", 'class="chat-face"' in cb.bubble("bot", ["x"]))
timed = cb.bubble("bot", ["x"], at="11:03 am")
ok("bot: name above, time under", cb.BOT_NAME in timed and "11:03 am" in timed)
mine = cb.bubble("you", ["hi"], at="11:04 am")
ok("you: label and time", "You" in mine and "11:04 am" in mine)
sn = cb.snapshot_html({"people": 84, "occupied": 19, "rooms": 40, "read": 40,
                       "waste": ["A", "B", "C", "D"], "at": "10:48",
                       "old": False})
ok("snapshot: one line of chips and the AC line",
   "84<" in sn and "nobody in: A, B +2" in sn and "100%" in sn)
ok("snapshot: nothing wasted, no AC line",
   "nobody in" not in cb.snapshot_html({"people": 1, "rooms": 2, "read": 2,
                                         "waste": [], "at": "10:48"}))
ok("snapshot: quiet cameras said", "quiet since" in cb.snapshot_html(
    {"people": 1, "rooms": 2, "read": 2, "waste": [], "at": "9:00",
     "old": True}))
ok("no snapshot, nothing drawn", cb.snapshot_html(None) == "")
check("no time: as before", cb.bubble("you", ["hi"]),
      '<div class="chat-u">hi</div>')
css = cb.chat_css()
ok("css one style block", css.count("<style>") == 1)
ok("css has the robot", "data:image/svg+xml," in css and "%(bot)s" not in css)
ok("robot uri has no raw #", "#" not in cb.bot_uri())

# no outside AI: the module imports nothing that talks to the network
src = open(cb.__file__, encoding="utf-8").read()
for bad in ("requests", "urllib", "openai", "anthropic", "ollama", "http"):
    ok("no %s in chatbot" % bad, "import %s" % bad not in src)

# 17 Dec night: the emergency headcount and the night / safety answers
# (emergency.py), behind the "Safety & night" chip and typed words
for said, want in (("aag lagi hai kitne log andar hain", "headcount"),
                   ("emergency", "headcount"),
                   ("closing checklist", "closing"),
                   ("peak se pehle kya band karun", "before_peak"),
                   ("raat ka hisaab", "last_night"),
                   ("safety", "safety")):
    check("intent: %r" % said, cb.intent(said), want)
state, out = talk("go:safety")
check("safety chip: its four answers and the way back",
      [b[0] for b in out[0][1]], [b[0] for b in cb.SAFETY] + ["go:menu"])
state, out = talk("go:headcount", c=ctx(headcount=lambda: ["count"]))
check("headcount answers from the page, the other three offered",
      (out[0][0], "go:headcount" in [b[0] for b in out[0][1]]),
      (["count"], False))
state, out = talk("go:closing")
check("not on this page: said, not a crash", out[0][0],
      ["That is not on this page."])

import emergency as em                                       # noqa: E402
ROWS = [
    {"room": "Marketing", "campus": "140-H", "zone": "Offices",
     "floor": "Ground floor", "people": 3, "status": "occupied"},
    {"room": "HR Room", "campus": "140-H", "zone": "Offices",
     "floor": "Ground floor", "people": 0, "status": "empty"},
    {"room": "Room 17", "campus": "140-H", "zone": "Offices",
     "floor": "First floor", "people": 2.0, "status": "occupied"},
    {"room": "Room 18", "campus": "140-H", "zone": "Offices",
     "floor": "First floor", "people": None, "status": "unknown"},
    {"room": "Parking", "campus": "140-H", "zone": "H perimeter",
     "people": 4, "status": "occupied"},
    {"room": "Lobby", "campus": "140-H", "zone": "H common", "people": 1,
     "status": "occupied", "floor": float("nan")},
    {"room": "141 Gym", "campus": "141-C/D", "zone": "Offices",
     "people": 5, "status": "occupied", "private_now": True},
    {"room": "141 Room 22 (2nd floor)", "campus": "141-C/D",
     "zone": "Offices", "people": 6, "status": "occupied",
     "building": "141-D", "private_now": float("nan")}]
h = em.headcount(ROWS)
check("headcount: inside, outside, floors in order, rooms with people",
      (h["140-H"]["inside"], h["140-H"]["outside"],
       [(f, n) for f, n, _ in h["140-H"]["floors"]],
       h["140-H"]["floors"][0][2]),
      (6, 4, [("Ground floor", 3), ("First floor", 2),
              ("Lobbies & common", 1)], [("Marketing", 3)]))
check("headcount: unread to check by hand; private hours never counted",
      (h["140-H"]["unread"], h["141-C/D"]["private"],
       h["141-C/D"]["inside"], h["141-C/D"]["floors"][0][:2]),
      (["Room 18"], ["141 Gym"], 6, ("141-D · Second floor", 6)))
T = pd.Timestamp("2026-12-17 21:00", tz="UTC")
html = em.page("light", h, T - pd.Timedelta(minutes=4), T, True, "?")
ok("page: the total, the floors, what to check by hand, the caveat",
   all(x in html for x in ("12 people inside", "4 min ago", "Ground floor",
                           "Check by hand", "Room 18", "141 Gym",
                           "not a register")))
lines = em.chat_lines(h, T - pd.Timedelta(minutes=4), T)
ok("chat: each campus, a floor, the unread",
   "**140-H: 6 inside** · 4 outside" in lines
   and any("First floor: **2**" in x for x in lines)
   and any("Room 18" in x for x in lines))
live = [{"room": "Marketing", "waste": False},
        {"room": "HR Room", "waste": True, "running": 2, "count": 3}]
cl = em.closing_lines(h, live, datetime(2026, 12, 17, 21, 0))
ok("closing: the AC on with nobody in, people still in, unread",
   "HR Room" in cl[1] and any("Marketing 3" in x for x in cl)
   and "Room 18" in cl[-1])
setup = {"assumptions": {"peak_rs_per_kwh": 81, "tariff_rs_per_kwh": 67,
                         "ac_duty": 0.5, "unit_kw": 1.2},
         "rooms": {"HR Room": {"ac_tons": [2, 2, 2]}}}
bp = em.before_peak_lines(live, setup, datetime(2026, 12, 17, 18, 0))
ok("before the peak: 2 units x 2 t x 50%% x Rs 81 = Rs 162 an hour (%s)"
   % bp[1], "HR Room: about Rs 162 an hour" in bp[1]
   and "Rs 162 an hour" in bp[-1])
ok("before the peak: nothing running, nothing to switch off",
   "Nothing to switch off" in em.before_peak_lines([], setup,
                                                   datetime.now())[0])
for at, want in ((datetime(2026, 12, 18, 2, 0),
                  (datetime(2026, 12, 17, 18, 30), datetime(2026, 12, 18, 2))),
                 (datetime(2026, 12, 18, 15, 0),
                  (datetime(2026, 12, 17, 18, 30),
                   datetime(2026, 12, 18, 10)))):
    check("last night at %s" % at.strftime("%H:%M"),
          em.last_night_window(at, setup["assumptions"]), want)
nl = em.night_lines([{"room": "HR Room", "seen_waste_rs": 800.4,
                      "seen_waste_kwh": 10.2},
                     {"room": "Room 17", "seen_waste_rs": 0.2}],
                    *want)
ok("last night: the rupees and the rooms, a tiny one left out",
   "Rs 800" in nl[0] and len(nl) == 3 and "HR Room: Rs 800" in nl[1])

# 20 Dec: a room by its name, the day, the cameras
ROOMS = ["Creative Room", "141 Finance Room", "141-C Cafe", "Prompt Cafe",
         "Admin Room", "141 Room 32 (2nd floor)", "141 Room 27"]
check("room: its telling word is enough",
      cb.room_match("creative room me koi hai?", ROOMS), "Creative Room")
check("room: finance", cb.room_match("finance", ROOMS), "141 Finance Room")
check("room: 'room' alone names nothing", cb.room_match("room", ROOMS), None)
check("room: a number picks its room", cb.room_match("room 32", ROOMS),
      "141 Room 32 (2nd floor)")
check("room: 'cafe' alone is two rooms, no answer",
      cb.room_match("cafe", ROOMS), None)
check("room: prompt cafe", cb.room_match("prompt cafe ka ac", ROOMS),
      "Prompt Cafe")
check("room: a bill question names no room",
      cb.room_match("kitna bill aya", ROOMS), None)
rl = cb.room_lines({"room": "Admin Room", "status": "empty", "people": 0,
                    "ac_state": "on", "has_unit": True, "units": 2,
                    "ac_units_on": 1})
ok("room lines: empty with an AC running says so",
   "Empty right now." in rl and any("running" in x and "empty room" in x
                                    and "1 of 2" in x for x in rl))
ok("room lines: some of its units read, none of them now", any(
    "reads 3 of its 5" in x for x in cb.room_lines({
        "room": "Prompt Cafe", "status": "occupied", "people": 9,
        "has_unit": True, "units": 5, "read": 3, "ac_state": "unknown"})))
ok("room lines: private hours never opened",
   "private" in cb.room_lines({"room": "141 Gym", "private": True,
                               "status": "empty"})[1])
ok("room lines: no camera answer is not known, not empty",
   "not known" in cb.room_lines({"room": "X", "status": "unknown"})[1])
SEEN = []
c2 = ctx(room_names=ROOMS, room=lambda n: SEEN.append(n) or ["room " + n],
         today=lambda: ["today"], cameras=lambda: ["cams"])
state, out = talk("Creative room ka ac", c=c2)
check("chat: a room's name answers that room", (out[0][0], SEEN),
      (["room Creative Room"], ["Creative Room"]))
state, out = talk("aaj ka haal", "cameras band hain?", c=c2)
check("chat: today and cameras", [o[0] for o in out], [["today"], ["cams"]])
state, out = talk("go:reading", "m:gf_basement", "creative", c=c2)
ok("chat: in the middle of a reading, words are its answers",
   out[2][0] != ["room Creative Room"])
state, out = talk("xyzzy", c=c2)
ok("chat: not understood suggests what to type",
   "room's name" in out[0][0][0])
tl = cb.today_lines({"people": 14, "occupied": 12, "rooms": 62,
                     "waste": ["HR Room"], "at": "02:59"}, "Readings due", 3)
ok("today lines", tl[0].startswith("**14 people** in 12 of 62")
   and "HR Room" in tl[1] and "3 rooms not answering" in tl[2]
   and tl[3] == "Readings due")
cl = cb.camera_lines([("A", "xvr3"), ("B", "xvr3"), ("C", "nvr1")])
ok("cameras: by recorder, the biggest first",
   cl[0].startswith("**3 rooms**") and cl[1].startswith("• xvr3: A, B"))
check("cameras: all answered", cb.camera_lines([]),
      ["Every camera answered on the last pass. ✓"])

# 23 Dec: where the most is wasted, with pictures, and what is watched
WHERE = {"141 Room 20 (1st floor)": "141-C/D", "Prompt Cafe": "140-H",
         "Mosque": "140-H"}
GOT = {"rooms": {"Prompt Cafe": (551.4, 7.3), "Mosque": (361.0, 6.4),
                 "141 Room 20 (1st floor)": (917.0, 26.6)},
       "from": date(2026, 12, 16), "to": date(2026, 12, 22)}
PICS = {"141 Room 20 (1st floor)": {"at": "2026-12-22T17:16:00+05:00",
                                    "on": True, "jpg": "QUJD"},
        "Mosque": {"at": "2026-12-21T20:33:00+05:00", "on": False,
                   "jpg": '"><script>'}}
wl = cb.waste_lines(GOT, WHERE, PICS, None, {"140-H": 0.0, "141-C/D": 41.0},
                    ["Mosque"], (52, 143))
rows = wl[5]["rooms"]
check("waste: dearest first, rounded as the CEO view",
      [(r["name"], r["rs"]) for r in rows],
      [("Room 20 (1st floor)", "Rs 920"), ("Prompt Cafe", "Rs 550"),
       ("Mosque", "Rs 360")])
ok("waste: which days, the sum and each campus's", "(16 – 22 Dec)" in wl[0]
   and "Rs 1,830" in wl[1] and "140-H Rs 910" in wl[1])
ok("waste: today, now and how many ACs", "Rs 41" in wl[2]
   and "**Mosque**" in wl[3] and "52 of 143" in wl[4]
   and "Tap a room" in wl[4])
wo = cb.waste_lines(GOT, WHERE, None, "140-H", {"140-H": 0.0, "141-C/D": 41.0},
                    ["141 Room 7"])
ok("waste: one campus alone", [r["name"] for r in wo[5]["rooms"]] ==
   ["Prompt Cafe", "Mosque"] and "Rs 910" in wo[1] and "140-H" in wo[0]
   and "Rs 0" in wo[2] and wo[3] == "Right now: none."
   and "Tap" not in wo[4])
ok("waste: none seen", "None seen" in cb.waste_lines(
    {"rooms": {}}, WHERE)[1])
page = cb.rooms_html(rows)
ok("waste: the picture opens at a tap, with its time",
   page.count("<details") == 1 and "Tue 22 Dec, 5:16 pm" in page
   and "blurred" in page)
ok("waste: nothing but a picture is drawn as one", "<script" not in page)
check("segments keep the rooms in their place",
      [k for k, _ in cb.segments(wl)], ["text", "rooms"])
CAMPS = [{"campus": "140-H", "rooms": 40, "outside": 21, "cameras": 70,
          "answering": 61, "units": 58, "read": 23,
          "read_rooms": {"Marketing": (2, 5), "HR Room": (1, 1)}},
         {"campus": "141-C/D", "rooms": 55, "outside": 10, "cameras": 90,
          "answering": 64, "units": 85, "read": 29,
          "read_rooms": {"141 Room 7": (1, 2)}}]
wt = "\n".join(cb.watched_lines(CAMPS))
ok("watched: rooms, cameras and ACs of each, and both", all(x in wt for x in (
    "**61** (40 rooms and 21 places outside), by 70 cameras", "all 61",
    "64 of 65", "**58**", "**23** of them, in 2 rooms",
    "126 watched, 143 ACs, 52 of them")))
ok("watched: one campus asked for", "141-C/D" not in "\n".join(
    cb.watched_lines(CAMPS, "140-H")))
check("watched: which rooms' ACs", cb.watched_ac_lines(CAMPS, "140-H"),
      ["**140-H**, 23 of 58 ACs read:", "• Marketing: 2 of 5",
       "• HR Room: 1"])
check("the campus typed", [cb.campus_in(t) for t in (
    "140 me", "141 CD", "141-C", "140 aur 141", "kitne room", "140-H ka")],
    ["140-H", "141-C/D", "141-C/D", None, None, "140-H"])
ASKED = []
c3 = ctx(waste=lambda only=None: ASKED.append(("waste", only)) or ["w"],
         watched=lambda only=None: ASKED.append(("watched", only)) or ["x"])
state, out = talk("go:waste", "141 me konse room zyada waste karte hain",
                  "140 mein kitne ac monitor kar rahe ho", c=c3)
check("chat: the campus typed goes with the question", ASKED,
      [("waste", None), ("waste", "141-C/D"), ("watched", "140-H")])
ok("chat: one question leads to the other", ("go:watched", "What I watch")
   in out[0][1] and ("go:watched_ac", "Which ACs?") in out[2][1])

if FAILURES:
    print("FAILED:")
    for f in FAILURES:
        print("  " + f)
    raise SystemExit(1)
print("test_chatbot: all good")
