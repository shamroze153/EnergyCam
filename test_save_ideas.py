"""save_ideas.py: ways to save, from the bills, the heat and the panels
(17 Dec)."""
from datetime import date, timedelta

import campus_bills as cb
import chatbot
import karachi_heat as kh
import save_ideas as si

FAILURES = []


def ok(name, cond):
    if not cond:
        FAILURES.append(name)


def row(campus, meter, month, units, rs, kw=20.0, mdi=None, covers="x"):
    return {"campus": campus, "meter": "%s no. %s" % (campus, meter),
            "covers": covers, "sanctioned_kw": kw, "month": month,
            "units": units, "rs": rs, "mdi_kw": mdi}


# summer bills 32 C (10 degree-days a day over 22 C), the rest 24 C
temps, day = {}, date(2024, 10, 1)
while day <= date(2026, 12, 10):
    hot = (day + timedelta(days=24)).month in (5, 6, 7, 8, 9)
    temps[day.isoformat()] = 32.0 if hot else 24.0
    day += timedelta(days=1)
rows = []
for y in (2025, 2026):
    for m in range(1, 13):
        k = "%d-%02d" % (y, m)
        x = kh.cdd(k, temps)
        if x is None:
            continue
        u = 5000 + 20 * x
        last = k == "2026-11"
        rows.append(row("141-D", 1, k, u, 80 * u + (40 * 1250 if last else 0),
                        mdi=40.0 if last else None))
        rows.append(row("141-C", 2, k, u, 70 * u))
        rows.append(row("141-C", 3, k, 0, 500))      # billed, no units
rows = [r for r in rows if r["month"] <= "2026-11"]

ok("rate: the fixed charge taken out",
   abs(si.variable_rate(rows, "141-D") - 80) < 0.01)
w = si.warmer(rows, temps)
ok("26 C: two degree-days a day over a summer bill x the fit's units",
   abs(w["141-D"][0] - 20 * 2 * 31) < 40 and abs(w["141-D"][1]
                                                 - w["141-D"][0] * 80) < 1)
s = si.solar(rows, {"2026-10": 5000.0, "2026-11": 6000.0})
ok("solar: the latest month the panels made, at each 141 campus's rate",
   s[0] == "2026-11" and s[1] == 6000.0
   and abs(s[2]["141-D"] - 480000) < 1)
ok("solar: nothing made, no line", si.solar(rows, {}) is None)
o = si.over_mdi(rows)
ok("MDI over sanction priced at Rs 1,250 a kW", o == [
    ("141-D no. 1", "x", 20.0, 25000.0)])
i = si.idle_meters(rows)
ok("a meter with no units, still billed, a year of it",
   i == [("141-C no. 3", "x", 6000.0)])
ls = si.lines(rows, temps, {"2026-11": 6000.0})
ok("lines: five ways, each said as an estimate or a fact",
   len(ls) == 6 and "26 °C" in ls[1] and "Cool outside" in ls[2]
   and "Solar" in ls[3] and "MDI" in ls[4] and "141-C no. 3" in ls[5])
ok("no bills: said", si.lines([], temps) == [
    "No K-Electric bills on the page yet."])
ok("real bills: the lines come", len(si.lines(cb.load(), kh.load())) >= 3)

for said in ("ways to save", "aur bachat kaise", "141 solar kitna"):
    ok("intent %r" % said, chatbot.intent(said) == "ideas")
_, out, btn = chatbot.step(None, "go:saving", {"saving": lambda: ["s"]})
ok("Before vs after: next questions and one way back",
   [b[0] for b in btn] == ["go:heat", "go:ideas", "go:menu"])
_, out, _ = chatbot.step(None, "go:ideas", {"ideas": lambda: ["i"]})
ok("ideas step", out == ["i"])

if FAILURES:
    print("FAILED:\n  " + "\n  ".join(FAILURES))
    raise SystemExit(1)
print("all checks passed")
