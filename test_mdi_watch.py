"""mdi_watch.py: the half hour when the read ACs run together (17 Dec)."""
import mdi_watch as mw

FAILURES = []


def ok(name, cond):
    if not cond:
        FAILURES.append(name)


H = 3600
ok("meter field", mw.group_of("140-H", "gf_basement", "First floor", None,
                              "X") == "gf_basement")
ok("140-H by floor", mw.group_of("140-H", None, "Cafe", None, "Cafe") ==
   "first_cafe")
ok("141 block", mw.group_of("141-C/D", None, None, "141-D", "141 Room 8")
   == "141-D")
ok("141 by name", mw.group_of(None, None, None, None, "141-C Cafe") == "141-C")
ok("unknown", mw.group_of("140-H", None, None, None, "Lobby") is None)
ok("units", (mw.units_of(2.0, "on"), mw.units_of(float("nan"), "off"),
             mw.units_of(None, "on"), mw.units_of(None, None)) ==
   (2, 0, 1, None))

# two working days; room A (2 units) on 10:00-18:00 with people; room B
# (2 units) on 14:00-16:00 nobody in; C switches on at 10:05 too
rooms = {"A": ("gf_basement", 1.5), "B": ("gf_basement", 1.2),
         "C": ("gf_basement", 1.2)}
days = [0, 86400]
rows = []
for d in days:
    for k in range(0, 24 * 6):               # a pass every 10 minutes
        t = d + k * 600
        h = k / 6.0
        rows.append(("A", t, 2 if 10 <= h < 18 else 0, 3 if 10 <= h < 18
                     else 0))
        rows.append(("B", t, 2 if 14 <= h < 16 else 0, 0))
        rows.append(("C", t, 1 if 10 + 1 / 12.0 <= h < 12 else 0, 2))
w = mw.watch(rows, rooms, days)
g = w["gf_basement"]
ok("two days", g["days"] == 2)
ok("peak in 14:00-16:00", 28 <= g["peak_slot"] < 32)
ok("four running at the peak", abs(g["peak_units"] - 4) < 0.01)
ok("two empty", abs(g["empty_units"] - 2) < 0.01 and
   abs(g["empty_kw"] - 2.4) < 0.01)
ok("rush at 10:00", g["rush_slot"] == 20)
ok("rush rooms", [r for r, _ in g["rush_rooms"]] == ["A", "C"])
ok("no reading, no figure", mw.watch([("A", 10, None, 0)], rooms, [0]) == {})
ok("loop down, no figure", mw.watch(rows, rooms, days, alive=[]) == {})
half = mw.watch(rows, rooms, days, alive=[(0, 12 * H)])["gf_basement"]
ok("only the live morning", half["days"] == 1 and half["peak_slot"] < 24)

meters = [{"meter": "140-H no. 1", "campus": "140-H", "mdi_kw": 34,
           "sanctioned_kw": 19}]
lines = mw.chat_lines(w, meters)
txt = " ".join(lines)
ok("chat short", len(lines) <= 6)
ok("chat says the bill", "MDI 34 kW on 19 sanctioned" in txt)
ok("chat says the rush", "10:00" in txt and "15 min apart" in txt)
ok("chat estimate said", "estimate" in txt)
ok("empty chat", "Not enough" in mw.chat_lines({})[0])

import chatbot                                              # noqa: E402
for said in ("mdi", "max demand", "fixed charge kaise kam ho"):
    ok("intent %r" % said, chatbot.intent(said) == "mdi")
ok("peak hours -> the help's peak", chatbot.intent("peak kab hota hai")
   == "peak")
_, out, _ = chatbot.step(None, "go:mdi", {"mdi": lambda: ["m"]})
ok("chat step", out == ["m"])
_, _, btn = chatbot.step(None, "go:saving", {"saving": lambda: ["s"],
                                             "mdi": lambda: ["m"]})
ok("Peak under Before vs after", ("go:mdi", "Peak (MDI)") in btn)

if FAILURES:
    print("FAILED:\n  " + "\n  ".join(FAILURES))
    raise SystemExit(1)
print("all checks passed")
