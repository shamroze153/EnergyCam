"""karachi_heat.py: the KE bills against Karachi's heat (17 Dec)."""
from datetime import date, timedelta

import campus_bills as cb
import chatbot
import karachi_heat as kh

FAILURES = []


def ok(name, cond):
    if not cond:
        FAILURES.append(name)


# a made-up Karachi: 22 C + 10 C in the bills of May-Sep, 22 C + 2 C else
temps, day = {}, date(2024, 10, 1)
while day <= date(2026, 12, 10):
    hot = (day + timedelta(days=24)).month in (5, 6, 7, 8, 9)
    temps[day.isoformat()] = 32.0 if hot else 24.0
    day += timedelta(days=1)

ok("a bill's days: the 7th of the month before to the 6th",
   kh.period("2026-01") == (date(2025, 12, 7), date(2026, 1, 6)))
ok("cooling degree-days of a mild bill", kh.cdd("2026-02", temps) == 62.0)
ok("days missing: no figure", kh.cdd("2027-02", temps) is None)


def row(campus, month, units):
    return {"campus": campus, "meter": "%s no. 1" % campus, "covers": "x",
            "sanctioned_kw": 10, "month": month, "units": units,
            "rs": units * 80, "mdi_kw": None}


rows = []
for y in (2025, 2026):
    for m in range(1, 13):
        k = "%d-%02d" % (y, m)
        x = kh.cdd(k, temps)
        if x is None:
            continue
        rows.append(row("141-D", k, 5000 + 20 * x))      # weather only
        rows.append(row("141-C", k, (5000 + 20 * x) * (0.9 if y == 2026
                                                       else 1.0)))
f = kh.fit(rows, "141-D", temps)
ok("fit: base and units a degree-day", abs(f["base"] - 5000) < 1
   and abs(f["k"] - 20) < 0.01 and f["r2"] > 0.99)
c = kh.compare(rows, "141-D", "2026-07", temps)
ok("weather alone: nothing left after the weather",
   abs(c["after_weather"]) < 0.5)
c = kh.compare(rows, "141-C", "2026-11", temps)
ok("10% less for the same weather is said", abs(c["after_weather"] + 10) < 1)
ok("no fit for a campus with no bills",
   kh.fit(rows, "140-H", temps) is None)
ls = kh.lines(rows, temps, "2026-11")
ok("lines: the title and a line each",
   "weather taken out" in ls[0] and len(ls) == 3
   and any("141-C" in x and "same weather -10%" in x for x in ls))
ok("lines: nothing without temperatures", kh.lines(rows, {}) == [])
ok("140-H's note only across its solar",
   kh.NOTE["140-H"].startswith(" (solar"))

for said, want in (("mausam ki wajah se bill", "heat"),
                   ("bill vs weather", "heat"),
                   ("sardi garmi average", "campus_bills")):
    ok("intent %r" % said, chatbot.intent(said) == want)
_, out, btn = chatbot.step(None, "go:saving", {"saving": lambda: ["s"]})
ok("Bill vs weather under Before vs after", ("go:heat", "Bill vs weather")
   in btn)
ok("the repository's file reads", len(kh.load()) > 300)
ok("the real bills: a line each campus", len(kh.lines(cb.load())) == 4)

if FAILURES:
    print("FAILED:\n  " + "\n  ".join(FAILURES))
    raise SystemExit(1)
print("all checks passed")
