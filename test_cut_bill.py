"""Cut the bill (cut_bill.py / .js): the figures its levers move, and that it
stays a layer the 3D can live without. What it does in the 3D, and that the
page's sums are these, is walk_tools/cut_try.py's."""
import re
from datetime import date, timedelta

import ask_building
import campus_bills as cb
import cut_bill as cu
import karachi_heat as kh
import twin_rooms

failed = 0


def check(name, got, want):
    global failed
    if got == want:
        print("ok   %s" % name)
    else:
        failed += 1
        print("FAIL %s\n     got  %r\n     want %r" % (name, got, want))


# ---- a campus made up: 1,000 units and 10 for each degree-day, Rs 50 a unit
# and a meter 10 kW over its sanctioned load in its latest bill
temps, day = {}, date(2025, 1, 1)
while day <= date(2026, 12, 31):
    temps[day.isoformat()] = 30.0 if 4 <= day.month <= 9 else 18.0
    day += timedelta(days=1)
sun = {d: (6.0 if t > 20 else 4.0) for d, t in temps.items()}
rows = []
for y in (2025, 2026):
    for m in range(2, 12):
        k = "%d-%02d" % (y, m)
        u = 1000 + 10 * kh.cdd(k, temps)
        rows.append({"campus": "141-C", "meter": "c", "covers": "x",
                     "sanctioned_kw": 20.0, "month": k, "units": u,
                     "rs": 50.0 * u + (30 * 1250 if k == "2026-11" else 0),
                     "mdi_kw": 30.0 if k == "2026-11" else None})
        rows.append(dict(rows[-1], campus="141-D", meter="d", mdi_kw=None,
                         rs=50.0 * u))
made = {"2026-10": 5000.0, "2026-11": 63.85 * 4.0 * 30 * 0.6}
d = cu.data("141-C/D", rows, temps, sun, made, {"share": 0.1, "span": "a week"})
check("the last twelve bills, oldest first, of both buildings",
      (len(d["months"]), d["months"][0]["name"], d["months"][-1]["name"],
       [c["c"] for c in d["of"]]), (12, "Oct 25", "Nov 26", ["141-C", "141-D"]))
check("a kW of panels makes what 140-H's made for the same sun",
      (d["yield"], round(d["of"][0]["months"][-1]["sun"])), ("Nov 26", 74))
i = [m["name"] for m in d["months"]].index("Jul 26")
m = d["of"][0]["months"][i]
check("a hot bill's cooling, at 24 and two degrees warmer",
      (m["cool"]["24"], m["cool"]["26"]), (30 * 8 * 10, 30 * 6 * 10))
check("nothing moved, nothing saved", cu.saved(d)["saved"], 0.0)
s = cu.saved(d, [i], t=26)
check("two degrees warmer: 60 degree-days fewer in both, at the bill's own "
      "rupees", round(s["ac"]), 2 * 600 * 50)
check("colder costs more", cu.saved(d, [i], t=22)["saved"] < 0, True)
check("a cold month's ACs save nothing", cu.saved(
    d, [[m["name"] for m in d["months"]].index("Jan 26")]
    if "Jan 26" in [m["name"] for m in d["months"]] else [2], t=26)["ac"], 0.0)
s = cu.saved(d, [i], kw=1e6)
check("panels never make more than half of a bill's units",
      round(s["sun"]), round(2 * 0.5 * m["u"] * m["rate"]))
s = cu.saved(d, [i], t=26, idle=True)
check("empty rooms: their share of what is left of the cooling",
      round(s["idle"]), round(2 * 0.1 * 1800 * 50))
check("the peak: the kW over the sanctioned load, each month",
      cu.saved(d, [i], peak=True)["peak"], 10 * 1250)
check("a rupee a unit leaves the fixed charge out",
      d["of"][0]["months"][-1]["rate"], 50.0)
typed = cu.data("141-C/D", rows + [dict(r, month="2026-12", units=1200.0,
                rs=1200 * 80.0, mdi_kw=None) for r in rows
                if r["month"] == "2026-11"], temps, sun, made)
check("a bill typed without its MDI takes neither the peak away nor the "
      "fixed charge in", (typed["months"][-1]["name"], typed["peak"],
      typed["over_kw"], typed["of"][0]["months"][-1]["rate"]),
      ("Dec 26", "Nov 26", 10, 50.0))
got = cu.saved(d, t=26, kw=100, idle=True, peak=True)
check("the parts are the whole", round(got["saved"], 3), round(
    got["ac"] + got["sun"] + got["idle"] + got["peak"], 3))
check("no bills, no layer", cu.data("140-H", [], temps), None)
check("without the panels' month there is no solar lever",
      cu.data("141-C/D", rows, temps, sun, {})["yield"], None)

# ---- the week's share of empty rooms
led = [("d1", [{"measured_kwh": 60.0, "seen_waste_kwh": 6.0},
               {"measured_kwh": 40.0, "seen_waste_kwh": 0.0}], False),
       ("d2", [{"measured_kwh": 900.0, "seen_waste_kwh": 900.0}], True)]
check("of the finished days alone", cu.idle_share(led, "x"),
      {"share": 0.06, "span": "x"})
check("nothing seen running, nothing said", cu.idle_share([]), None)

# ---- the real bills
real, heat, light = cb.load(), kh.load(), kh.load_sun()
if real and heat and light:
    for name, over in (("140-H", 1), ("141-C/D", 2)):
        r = cu.data(name, real, heat, light, {"2026-11": 6380.0})
        w = cu.saved(r, t=26)
        check("%s: a year's bills, and what two degrees save of them" % name,
              (len(r["months"]), 0.02 < w["saved"] / w["bill"] < 0.25), (12, True))
        check("%s: its bill is K-Electric's own" % name,
              abs(w["bill"] - sum(x["rs"] for x in real if (
                  x["campus"] == "140-H") == (name == "140-H") and x["month"]
                  in {m["k"] for m in r["months"]})) < 20, True)
    h = cu.data("140-H", real, heat, light, {"2026-11": 6380.0})
    check("140-H's panels are not counted twice: none from October on",
          [m["name"] for m, x in zip(h["months"], h["of"][0]["months"])
           if x["sun"] is None], ["Oct 26", "Nov 26"])

# ---- a layer of its own
js = open(cu.JS, encoding="utf-8").read()
tag = cu.script_tag()
check("its script is one tag", (tag.count("<script"), tag.count("</script>")),
      (1, 1))
check("no placeholder of the 3D's is left in it", "__" in js, False)
page = twin_rooms.page(twin_rooms.scene())
check("it is on the 3D's page once", page.count("window.cutBill = {"), 1)
twinscene = re.search(r"window\.twinScene = \{(.*?)\};",
                      open(twin_rooms.JS, encoding="utf-8").read(), re.S)[1]
used = set(re.findall(r"\bT\.(\w+)", js)) | set(re.search(
    r"const \{([^}]*)\} = T, B", js)[1].replace(" ", "").split(","))
check("what it takes of the 3D is there",
      [n for n in sorted(used) if not re.search(r"\b%s\b" % n, twinscene)], [])
check("the ask box has its button and its words",
      ("bill" in dict(ask_building.CHIPS), "solar" in ask_building.WORDS["bill"],
       ask_building.wanted("bill", [])), (True, True, "bill"))
old, cu.JS = cu.JS, "nowhere.js"
check("without its file the 3D is as before", cu.script_tag(), "")
cu.JS = old

print("%d failed" % failed)
raise SystemExit(1 if failed else 0)
