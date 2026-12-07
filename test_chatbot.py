"""Check the corner chat (chatbot.py): the typed words reach the right
choice, a reading goes through the form's checks before the one save, and
nothing it says carries a serial number or a person."""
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
check("greets with four choices", [b[0] for b in out[0][1]],
      ["reading", "bills", "ac", "hours"])
ok("greeting", cb.GREETING in out[0][0])

state, out = talk("go:reading", "m:gf_basement", "100,520", "d:today",
                  "c:yes")
check("asks for the meter", out[0][0], ["Which meter?"])
ok("last reading said", "100,300" in out[1][0][0])
check("asks the day", out[2][1][0][0], "d:today")
ok("confirm says the units", any("220 units" in x for x in out[3][0]))
check("saved once", len(SAVED), 1)
code, v, at = SAVED[-1]
check("saved meter", (code, v), ("gf_basement", 100520.0))
check("saved at five minutes", (at.hour, at.minute), (18, 5))
ok("saved said", out[4][0][0].startswith("✅ Saved"))
check("flow ends", state["flow"], None)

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
      ["reading", "bills", "ac"])
state, out = talk("kab aate", c=ctx(hours_ok=False))
ok("hours refused", "not part" in out[0][0][0])
state, out = talk("bill", "ac", "kab aate")
check("answers", [o[0] for o in out], [["bills"], ["ac"], ["hours"]])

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
ok("no serial in bills", not any("TY75237" in x or "TU09825" in x
                                 for x in lines))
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

# HTML: escaped, bold kept
check("bubble escapes", cb.bubble("bot", ["<b>x</b> **y**"], face=False),
      '<div class="chat-b">&lt;b&gt;x&lt;/b&gt; <b>y</b></div>')
ok("bot bubble has the face", 'class="chat-face"' in cb.bubble("bot", ["x"]))
css = cb.chat_css()
ok("css one style block", css.count("<style>") == 1)
ok("css has the robot", "data:image/svg+xml," in css and "%(bot)s" not in css)
ok("robot uri has no raw #", "#" not in cb.bot_uri())

# no outside AI: the module imports nothing that talks to the network
src = open(cb.__file__, encoding="utf-8").read()
for bad in ("requests", "urllib", "openai", "anthropic", "ollama", "http"):
    ok("no %s in chatbot" % bad, "import %s" % bad not in src)

if FAILURES:
    print("FAILED:")
    for f in FAILURES:
        print("  " + f)
    raise SystemExit(1)
print("test_chatbot: all good")
