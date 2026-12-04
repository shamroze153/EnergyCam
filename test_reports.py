"""reports.py: periods, sections, the page, Excel and PDF.

    python test_reports.py
"""
import io
import sys
import zipfile
from datetime import date, datetime

import reports

FAILED = []


def check(label, got, want):
    ok = got == want
    print("%s %s%s" % ("OK  " if ok else "FAIL", label,
                       "" if ok else "  -> got %r, wanted %r" % (got, want)))
    if not ok:
        FAILED.append(label)


def main():
    today = date(2026, 12, 3)
    got = {k: reports.period(k, today)[:2] + reports.period(k, today)[3:]
           for k, _ in reports.KINDS}
    check("yesterday, against the day before",
          got["day"], (date(2026, 12, 2), date(2026, 12, 3),
                       date(2026, 12, 1), date(2026, 12, 2)))
    check("the last 7 days, against the 7 before",
          got["week"], (date(2026, 11, 26), date(2026, 12, 3),
                        date(2026, 11, 19), date(2026, 11, 26)))
    check("last month, against the month before",
          got["month"], (date(2026, 11, 1), date(2026, 12, 1),
                         date(2026, 10, 1), date(2026, 11, 1)))
    check("this month so far, against as many days of the month before",
          got["mtd"], (date(2026, 12, 1), date(2026, 12, 3),
                       date(2026, 11, 1), date(2026, 11, 3)))
    check("last quarter (Jul-Sep), against Apr-Jun",
          got["quarter"], (date(2026, 7, 1), date(2026, 10, 1),
                           date(2026, 4, 1), date(2026, 7, 1)))
    check("a January quarter reaches back over the year",
          reports.period("quarter", date(2027, 1, 15))[0::3],
          (date(2026, 10, 1), date(2026, 7, 1)))
    daily = [{"meter": "M1", "to": datetime(2026, 12, 1, 9), "units": 100},
             {"meter": "M1", "to": datetime(2026, 12, 2, 9), "units": 120},
             {"meter": "M1", "to": datetime(2026, 12, 3, 9), "units": 90},
             {"meter": "M2", "to": datetime(2026, 11, 30, 9), "units": 50}]
    check("a meter's units: periods ending inside the window, and the days "
          "read", reports.meter_units(daily, date(2026, 12, 1),
                                      date(2026, 12, 3)),
          ({"M1": 220.0}, {"M1": 2}))
    led = reports.ledger_sums([[{"room": "A", "kwh": 10, "rs": 670,
                                 "measured_kwh": 4, "seen_waste_rs": 50,
                                 "seen_waste_kwh": 0.7}],
                               [{"room": "A", "kwh": 5, "rs": 335,
                                 "measured_kwh": 2, "seen_waste_rs": 0.4,
                                 "seen_waste_kwh": 0}]])
    check("the ledger summed over whole days; a room under a rupee of "
          "waste left out of the list",
          (led["days"], led["rs"], led["measured_kwh"],
           [r for r, _ in led["rooms"]]), (2, 1005.0, 6.0, ["A"]))
    reg = {"issues": {
        "a": {"first_seen": "2026-12-02", "status": "assigned",
              "log": [{"at": "2026-12-02 10:00", "to": "assigned"}]},
        "b": {"first_seen": "2026-11-20", "status": "verified",
              "log": [{"at": "2026-11-21 10:00", "to": "resolved"},
                      {"at": "2026-12-02 11:00", "to": "verified"}]}}}
    check("the register: found, moved and open, by its logs",
          reports.register_activity(reg, date(2026, 12, 1),
                                    date(2026, 12, 3)),
          {"resolved": 0, "verified": 1, "dismissed": 0, "assigned": 1,
           "new": 1, "open_now": 1, "work_orders": 1})
    check("alerts closed in the period, their median minutes",
          reports.alerts_activity([
              {"closed_at": "2026-12-02 10:00", "minutes": "20",
               "how": "switched off"},
              {"closed_at": "2026-12-02 11:00", "minutes": "40",
               "how": "switched off"},
              {"closed_at": "2026-12-02 12:00", "minutes": "5",
               "how": "people came back"},
              {"closed_at": "2026-11-02 12:00", "minutes": "5",
               "how": "switched off"}], date(2026, 12, 1),
              date(2026, 12, 3)), {"closed": 2, "median_min": 40.0})
    wa = {"complaints": [
        {"opened": datetime(2026, 12, 1, 9), "category": "HVAC",
         "resolved": datetime(2026, 12, 1, 15), "hours": 6.0},
        {"opened": datetime(2026, 11, 1, 9), "category": "HVAC",
         "resolved": datetime(2026, 12, 2, 9), "hours": 744.0},
        {"opened": datetime(2026, 12, 2, 9), "category": None,
         "resolved": None, "hours": None}],
        "maintenance": [{"ts": datetime(2026, 12, 1, 15)}]}
    check("the groups' complaints opened and resolved in the period",
          reports.whatsapp_activity(wa, date(2026, 12, 1),
                                    date(2026, 12, 3)),
          {"opened": 2, "resolved": 2, "median_h": 744.0,
           "by_trade": [("HVAC", 1), ("-", 1)], "jobs": 1})
    check("no register (the hosted page): no section",
          reports.whatsapp_activity(None, date(2026, 12, 1),
                                    date(2026, 12, 3)), None)
    cur = {"days": 2, "meters": {"M1": 220.0}, "meter_days": {"M1": 2},
           "bills": [], "ledger": led, "alerts": {"closed": 2,
                                                  "median_min": 40.0},
           "register": reports.register_activity(reg, date(2026, 12, 1),
                                                 date(2026, 12, 3))}
    prev = {"days": 2, "meters": {"M1": 200.0}, "ledger": dict(led, rs=500)}
    rep = reports.build("week", "a week", cur, prev, "140-H <x>")
    titles = [s["title"] for s in rep["sections"]]
    check("the sections, each with its data; none made up for what is "
          "missing", titles[:3],
          ["Electricity", "Air conditioning",
           "Issues and work orders (both campuses: one register)"])
    flat = {w: (v, c, s) for sec in rep["sections"]
            for w, v, c, s in sec["rows"]}
    check("changes said against the period before, each with its source",
          (flat["M1"][1], flat["AC energy, all units"][1],
           flat["AC energy, all units"][2],
           flat["AC seen running in empty rooms"][2]),
          ("+10% on the period before", "+101% on the period before",
           "ESTIMATE", "CAMERA"))
    q = reports.build("quarter", "Q3 2026", {"days": 92}, {}, "140-H")
    check("a quarter leaves the AC ledger to its months, and says so",
          q["sections"][1]["rows"][0][1].startswith("worked out for periods"
                                                    " up to"), True)
    check("no meter reading: said, not filled in",
          q["sections"][0]["rows"][0][1], "no reading in this period")
    page = reports.html("dark", rep)
    check("the page escapes what it is given",
          ("<x>" in page, "&lt;x&gt;" in page), (False, True))
    xb = io.BytesIO()
    reports.xlsx(rep, xb)
    with zipfile.ZipFile(io.BytesIO(xb.getvalue())) as z:
        sheet = z.read("xl/worksheets/sheet1.xml").decode("utf-8")
    check("the workbook holds the rows", "AC seen running in empty rooms"
          in sheet, True)
    pb = io.BytesIO()
    reports.pdf(dict(rep, notes=["CO₂ note"]), pb)
    data = pb.getvalue()
    check("a PDF is made", data[:5], b"%PDF-")
    print("\n%d failed" % len(FAILED) if FAILED else "\nall passed")
    return 1 if FAILED else 0


if __name__ == "__main__":
    sys.exit(main())
