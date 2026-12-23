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
ok("a catch-up is left out of the change", abs(h["change"]) < 1e-9)
ok("and said", h["skipped"] == ["2026-11"])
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

# 17 Dec audit: no KE account number or meter serial in ANY of the public
# repository's text files (they had sat in the README, docs, SQL and the
# reading form's tip since October)
_here = os.path.dirname(os.path.abspath(__file__))
_found = []
for _dir in ("", "docs", "sql", "walk_tools", "tank_dashboard"):
    _p = os.path.join(_here, _dir)
    if not os.path.isdir(_p):
        continue
    for _f in os.listdir(_p):
        if _f.endswith((".py", ".md", ".yaml", ".yml", ".sql", ".csv", ".json",
                        ".js", ".html", ".txt", ".bat")) \
                and not _f.endswith(".local.yaml") and _f != "progress.yaml":
            try:
                _t = open(os.path.join(_p, _f), encoding="utf-8",
                          errors="ignore").read()
            except OSError:
                continue
            if re.search(r"(?<!\d)04\d{11}(?!\d)|\bT[UY]\d{5}\b", _t) \
                    and _f != "test_campus_bills.py":
                _found.append(os.path.join(_dir, _f))
ok("no KE account or meter serial in the repo's files: %s" % _found, not _found)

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

# 17 Dec: the next bill, and bills that jump
fr = []
for y, grow in ((2025, 1.0), (2026, 1.1)):
    for m in range(1, 13):
        k = "%d-%02d" % (y, m)
        u = 1000 * grow * (2 if m in cb.SUMMER else 1)
        fr.append(row("141-D", 5, k, u, 80 * u))
fr = [r for r in fr if r["month"] <= "2026-11"]
fc = cb.forecast(fr)
ok("next bill: the month after the last", fc["141-D"]["month"] == "2026-12")
ok("next bill: a year before x the recent rise", abs(fc["141-D"]["units"]
                                                     - 1100) < 1)
ok("next bill: rupees at the recent rate", abs(fc["141-D"]["rs"] - 88000) < 1)
ok("next bill: back-tested, no miss on a steady meter",
   fc["141-D"]["tested"] >= 6 and fc["141-D"]["miss"] < 1)
ok("141-C/D too", "141-C/D" in fc and "140-H" not in fc)
jr = fr + [row("141-D", 9, "2026-10", 1000, 70000),
           row("141-D", 9, "2026-11", 1500, 105000),
           row("141-D", 8, "2026-10", 100, 9000),
           row("141-D", 8, "2026-11", 300, 25000),
           row("141-D", 7, "2026-11", 900, 60000)]
js = cb.jumps(jr)
ok("jump: 20%+ and 300+ units; a small meter and a steady one left out",
   [j["meter"] for j in js] == ["141-D no. 7", "141-D no. 9"])
ok("jump: a new meter says what it was", "was 0" in cb.jump_text(js[0]))
ok("jump: the rise said", "+50% on 1,000" in cb.jump_text(js[1]))
ml = cb.mail_lines(jr)
ok("mail: the next bill and the jumps", any("Dec 26 bill: about" in x
                                             for x in ml)
   and sum("Jumped" in x for x in ml) == 2)
sj = cb.summary(jr)
ok("card: next bill and the jump line",
   "Next (Dec 26)" in cb.page_html(sj, part="cards")
   and "Jumped in the Nov 26 bill" in cb.page_html(sj, part="cards"))
ok("chat: next bill and the jumps", any("141-D (Dec 26) Rs" in str(x)
                                        for x in cb.chat_lines(sj))
   and any("Jumped" in str(x) for x in cb.chat_lines(sj)))
ok("no bills: no forecast, no jumps", cb.forecast([]) == {}
   and cb.jumps([]) == [])

# 23 Dec: 140-H's two meters stand in the database too, and neither list had
# every bill
import pandas as pd
import analysis_view as av
db = pd.DataFrame([
    {"meter": k, "period_start": a, "period_end": b, "units": u,
     "amount_rs": u * 80.0, "note": None}
    for k, a, b, u in (("gf_basement", "2026-10-01", "2026-10-31", 500),
                       ("first_cafe", "2026-10-01", "2026-10-31", 400),
                       ("gf_basement", "2026-11-07", "2026-12-06", 300),
                       ("first_cafe", "2026-11-07", "2026-12-06", 200))])
hs = [row("140-H", i, "%d-%02d" % (y, m), u, 80 * u)
      for i, u in ((1, 520), (2, 410)) for y in (2025, 2026)
      for m in range(1, 13) if (y, m) <= (2026, 11)]
got = av.enrich_bills(cb.filled(db[db.period_start != "2026-10-01"], [
    r for r in hs if r["month"] in ("2026-10", "2026-11")]))
ok("a month only K-Electric's list has is filled in, with its days",
   sorted((m, str(a.date()), u) for m, a, u in zip(
       got["meter"], got["period_start"], got["units"]))[:3]
   == [("first_cafe", "2026-09-07", 410), ("first_cafe", "2026-10-07", 410),
       ("first_cafe", "2026-11-07", 200)])
ok("  and one typed in is left as typed", len(cb.filled(db, [
    r for r in hs if r["month"] == "2026-10"])) == len(db))
typed = av.enrich_bills(db)
both = cb.with_typed(hs, typed)
ok("a bill that came and was typed is a bill", max(
    r["month"] for r in both) == "2026-12" and len(both) == len(hs) + 2)
ok("  not while one meter's is missing", len(cb.with_typed(
    hs, typed[typed["meter"] == "gf_basement"])) == len(hs))
nx = cb.forecast(both + fr)
ok("next bill: each campus's own, after its own last",
   (nx["140-H"]["month"], nx["141-D"]["month"]) == ("2027-01", "2026-12"))
pc = {"140-H": {"month": "2027-01", "units": 610.0, "rs": 48800.0}}
nx = cb.forecast(both + fr, pc)
ok("next bill: the meters' own pace where they are read",
   (nx["140-H"]["units"], nx["140-H"]["by"]) == (610.0, "meters")
   and "by" not in nx["141-D"])
ok("  and it says so in the mail and on the card",
   "its meters' pace" in cb.mail_lines(hs + fr, typed, pc)[0]
   and "by its meters" in cb.page_html(cb.summary(hs + fr, typed, pc),
                                       part="cards"))
ok("  an old pace is not a next bill", cb.forecast(both, {"140-H": dict(
    pc["140-H"], month="2026-12")})["140-H"]["month"] == "2027-01"
   and "by" not in cb.forecast(both, {"140-H": dict(
       pc["140-H"], month="2026-12")})["140-H"])

if FAILURES:
    print("FAILED:\n  " + "\n  ".join(FAILURES))
    raise SystemExit(1)
print("all checks passed")
