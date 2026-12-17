"""campus_bills.py: the three campuses' KE bills (17 Dec)."""
import os
import re
import tempfile

import campus_bills as cb
import chatbot

FAILURES = []


def ok(name, cond):
    if not cond:
        FAILURES.append(name)


def row(campus, meter, month, units, rs, kw=10, mdi=None):
    return {"campus": campus, "meter": "%s no. %s" % (campus, meter),
            "covers": "x", "sanctioned_kw": kw, "month": month,
            "units": units, "rs": rs, "mdi_kw": mdi}


rows = []
for y in (2025, 2026):
    for m in range(1, 13):
        k = "%d-%02d" % (y, m)
        summer = m in cb.SUMMER
        rows.append(row("140-H", 1, k, 2000 if summer else 1000,
                        150000 if summer else 75000))
        rows.append(row("141-C", 2, k, 500, 40000))
# a catch-up: ten times the usual month
rows[-4]["units"], rows[-4]["rs"] = 20000, 1500000
rows[-2]["mdi_kw"] = 31
s = cb.summary(rows)
h = s["campus"]["140-H"]
ok("last month", s["last"] == "2026-12")
ok("catch-up found", h["catch_ups"] == ["2026-11"])
ok("catch-up in the money", h["rs"] > 12 * 150000)
ok("winter average", abs(h["winter"]["rs"] - 75000) < 1)
ok("summer average", abs(h["summer"]["rs"] - 150000) < 1)
ok("141-C/D together", s["campus"]["141-C/D"]["units"] == 12 * 500)
ok("no change for flat", abs(s["campus"]["141-C"]["change"]) < 1e-9)
html = cb.page_html(s, "dark")
ok("page names campuses", all(c in html for c in ("140-H", "141-C")))
ok("MDI over sanction in red", 'class="bad">31' in html)
lines = cb.chat_lines(s)
ok("chat short", len([x for x in lines if isinstance(x, str)]) <= 8)
ok("chat chart", any(isinstance(x, dict) and x.get("chart") for x in lines))
ok("empty", cb.summary([]) is None and "No K-Electric" in cb.chat_lines(None)[0])

# the repo's file: no account number, meter serial or address
if os.path.exists(cb.CSV):
    text = open(cb.CSV, encoding="utf-8").read()
    ok("no account numbers", not re.search(r"\b04\d{11}\b|\b4000\d{8}\b", text))
    ok("columns", text.splitlines()[0] == ",".join(cb.FIELDS))
    ok("loads", cb.summary(cb.load()) is not None)

# before and after EnergyCam's alerts
ok("first after, 3 Dec", cb.first_after("2026-12-03") == "2027-01")
ok("first after, 20 Dec", cb.first_after("2026-12-20") == "2027-02")
ba = cb.before_after(rows, since="2025-12-03")       # Jan 2026 on is after
h = ba["campus"]["140-H"]
ok("pairs from Jan 26", h["pairs"][0][0] == "2026-01" and len(h["pairs"]) == 12)
ok("target", h["target"][0] == "2025-01")
card = cb.before_after_html(ba, "Cameras: x", "light")
ok("card has change", "%" in card and "Cameras: x" in card)
wait = cb.before_after(rows, since="2026-12-03")
ok("waiting", wait["campus"]["140-H"]["pairs"] == []
   and "waiting for the Jan 27 bill" in cb.before_after_html(wait))
ok("chat to beat", any("to beat" in x for x in cb.before_after_chat(wait)))
ok("cards short", "Against the 12 before" not in cb.page_html(s, "dark",
                                                               "cards"))
ok("detail", "Meter by meter" in cb.page_html(s, "dark", "detail"))

# the chat: the chips and the words
ok("chip", ("saving", "Before vs after") in chatbot.menu_buttons())
ok("saving words", chatbot.intent("pehle aur baad ka farq") == "saving")
_, _, btn = chatbot.step(None, "go:bills", {"bills": lambda: ["b"]})
ok("all campuses under bills", ("go:campus_bills", "All campuses") in btn)
ok("words", chatbot.intent("sardi garmi average") == "campus_bills")
ok("bill still bills", chatbot.intent("kitna bill aya") == "bills")
_, out, _ = chatbot.step(None, "go:campus_bills",
                         {"campus_bills": lambda: ["ok"]})
ok("step", out == ["ok"])

with tempfile.TemporaryDirectory() as d:
    ok("missing file", cb.load(os.path.join(d, "none.csv")) == [])

if FAILURES:
    print("FAILED:\n  " + "\n  ".join(FAILURES))
    raise SystemExit(1)
print("all checks passed")
