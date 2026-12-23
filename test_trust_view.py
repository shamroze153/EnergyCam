"""How right the page says it is (trust_view.py, truth.yaml).

    python test_trust_view.py
"""
import os
import re
import tempfile
from datetime import date

import chat_help
import chatbot
import trust_view as tv

fails = []


def check(what, got, want=True):
    ok = got == want
    print("%s  %s%s" % ("ok  " if ok else "FAIL", what,
                        "" if ok else "  got %r, want %r" % (got, want)))
    if not ok:
        fails.append(what)


print("-- the measured rows")
rows = tv.load()
every = tv.load(presence=True)
check("truth.yaml: every row is read, each with a day not to come",
      (len(every), all(r["day"] <= date.today() for r in every)),
      (open(tv.FILE, encoding="utf-8").read().count("\n- short:") + 0, True))
check("each campus has its own gate, and the rest are both's",
      [[r["short"] for r in tv.for_campus(rows, c)]
       for c in ("140-H", "141-C/D")],
      [["People", "AC", "Gate", "Rupees", "Sums"]] * 2)
check("who is at a desk is said on the Presence page only", (
    [r["short"] for r in every if r not in rows],
    any("desk" in (r["what"] + r["said"]).lower() for r in rows)),
    (["Desks"], False))
check("the gates are not one another's",
      {r["campus"] for r in rows if r["short"] == "Gate"},
      {"140-H", "141-C/D"})
check("100 only where nothing was wrong", [tv.percent({"right": a, "of": b})
                                           for a, b in ((999, 1000), (35, 35),
                                                        (67, 71))],
      [99, 100, 94])

with tempfile.TemporaryDirectory() as d:
    p = os.path.join(d, "t.yaml")
    with open(p, "w", encoding="utf-8") as fh:
        fh.write("- {short: A, what: Good <b>, right: 3, of: 4, day: 2026-12-22,"
                 " said: 'x & y'}\n"
                 "- {short: B, what: More than all, right: 5, of: 4,"
                 " day: 2026-12-22, said: x}\n"
                 "- {short: C, what: No day, right: 1, of: 4, said: x}\n"
                 "- {short: D, what: Guess, estimate: true, day: 2026-12-22,"
                 " said: x}\n- just words\n")
    odd = tv.load(p)
    check("a row that cannot be true is not shown",
          [r["short"] for r in odd], ["A", "D"])
    check("no file: nothing, and no error",
          (tv.load(os.path.join(d, "none")), tv.fold("light", [])), ([], ""))

print("-- on the page")
for mode in ("light", "dark"):
    html = tv.fold(mode, odd)
    check("%s: tags close, the text is escaped, the guess says so" % mode, (
        [html.count("<%s" % t) == html.count("</%s>" % t)
         for t in ("div", "span", "p", "details", "summary", "i", "b", "style")],
        "Good &lt;b&gt;" in html, "x &amp; y" in html,
        "75% &middot; 3 of 4" in html, "an estimate" in html),
        ([True] * 8, True, True, True, True))
check("one line of it when shut", re.search(
    r"numbers\?<span>([^<]*)</span>", tv.fold("light", rows, "140-H"))
    .group(1), tv.brief(tv.for_campus(rows, "140-H")))
check("no script, no link, no picture in it",
      [x in tv.fold("dark", rows) for x in ("<script", "<a ", "<img")],
      [False] * 3)

print("-- in the chat")
for text in ("how accurate is this", "accuracy kya hai", "kitna sahi hai",
             "is par bharosa"):
    check("%r asks how right it is" % text, chatbot.intent(text), "right")
said = chat_help.answer("right")
check("a line a thing, short", (len(said) <= 6, said[0].startswith(
    "**People in a room:** 94% right")), (True, True))
check("what leaves the laptop is said as it is", [
    "blurred" in " ".join(chat_help.answer(k)) for k in ("how", "privacy")],
    [True, True])

print()
print("%d failed" % len(fails) if fails else "all passed")
raise SystemExit(1 if fails else 0)
