"""asset_intel.py: each AC's profile and attention score; the ledger's new
coverage fields; the AI Facility Manager's "assets to inspect".

    python test_assets.py
"""
import sys
from datetime import timedelta, timezone

import pandas as pd

import asset_intel as ai
import energy_rooms as er
import facility_manager as fm

FAILED = []
PKT = timezone(timedelta(hours=5))


def check(label, got, want):
    ok = got == want
    print("%s %s%s" % ("OK  " if ok else "FAIL", label,
                       "" if ok else "  -> got %r, wanted %r" % (got, want)))
    if not ok:
        FAILED.append(label)


def at(h, m=0, day=12):
    return (pd.Timestamp(2026, 11, day).tz_localize(PKT)
            + pd.Timedelta(hours=h, minutes=m)).tz_convert("UTC")


def test_ledger_coverage():
    rows = pd.DataFrame([
        {"timestamp": at(0), "room": "A", "status": "empty", "people": 0,
         "ac_state": "off", "ac_units_on": 0},
        {"timestamp": at(8), "room": "A", "status": "occupied", "people": 3,
         "ac_state": None, "ac_units_on": None},
        {"timestamp": at(12), "room": "A", "status": "unknown",
         "people": None, "ac_state": None, "ac_units_on": None},
        {"timestamp": at(14), "room": "A", "status": "occupied", "people": 2,
         "ac_state": "on", "ac_units_on": 1}])
    row = {"room": "A", "has_unit": True, "alerts": True, "ac_count": 1,
           "unit_kw": 1.2, "floor": "Ground floor", "dept": "",
           "tons_total": 1.0}
    r = er.room_day(rows, row, at(0), at(24), [(at(0), at(24))], 1,
                    (67.0, 81.0), (18.5, 22.5), None)
    check("the room watched 22 h (2 h unknown); its unit read 18 h (4 h "
          "people in, the unit not read)",
          (round(r["room_seen_h"], 2), round(r["ac_read_h"], 2)),
          (22.0, 18.0))
    r2 = er.room_day(rows, dict(row, alerts=False), at(0), at(24),
                     [(at(0), at(24))], 1, (67.0, 81.0), (18.5, 22.5), None)
    check("a room cooled on purpose: no coverage claimed",
          (r2["room_seen_h"], r2["ac_read_h"]), (None, None))


def led(name, on_h, kwh, empty_h=0.0, read_h=24.0, night_rs=0.0,
        basis="read"):
    hourly = [0.0] * 24
    hourly[2] = night_rs
    return {"room": name, "on_h": on_h, "measured_kwh": kwh,
            "empty_on_h": empty_h, "ac_read_h": read_h, "hourly_read": hourly,
            "seen_waste_rs": 0.0, "rs": kwh * 67, "kwh": kwh, "basis": basis}


def days_of(rows_per_day):
    out = [(pd.Timestamp("2026-12-%02d" % (i + 1)).date(), rows, False)
           for i, rows in enumerate(rows_per_day)]
    out.append((pd.Timestamp("2026-12-09").date(), [led("A", 24, 99)], True))
    return out


def test_usage_and_score():
    # a 1.2 kW unit at duty 0.5 draws 0.6 kW: 9 kWh is 15 unit-hours
    days = days_of([[led("A", 15, 9.0, empty_h=3.0, night_rs=67 * 3.0)]] * 4
                   + [[led("A", 24, 14.4)]] * 2)
    u = ai.ac_usage(days, "A", 1.2, 0.5, 1, 67.0)
    check("a day on average over the whole days; today so far left out",
          (u["days"], round(u["on_h"], 2), round(u["unit_h"], 1)),
          (6, 18.0, 18.0))
    check("night share from the read units' rupees 23:00-07:00 (off-peak)",
          round(u["night_share"], 3), round((4 * 3.0 / 6) / (64.8 / 6), 3))
    check("days on 23 h or more", u["full_days"], 2)
    value, band, factors, why = ai.score(u, 1)
    check("heavy run +30, night under 25% +0, two full days +20, empty 2 h "
          "a day +20: 70, high",
          (value, band, [p for _n, p, _m, _w in factors], why),
          (70, "high", [30, 0, 20, 20], None))
    check("no camera reads the unit: no score, and why",
          ai.score(u, 0)[::3], (None, "no camera reads its units"))
    short = dict(u, ac_read_h=7.0)
    check("its state read 7 h a day: no score, said so",
          (ai.score(short, 1)[0], "7 h a day" in ai.score(short, 1)[3]),
          (None, True))
    check("fewer than 3 whole days: no score",
          ai.score(dict(u, days=2), 1)[0], None)
    check("a room cooled on purpose: no score",
          ai.score(dict(u, basis="always"), 1)[0], None)
    quiet = ai.ac_usage(days_of([[led("A", 2, 1.2)]] * 5), "A", 1.2, 0.5, 1,
                        67.0)
    check("a unit seldom on: 0, low",
          ai.score(quiet, 1)[:2], (0, "low"))
    check("a room with no whole day: no usage",
          ai.ac_usage([(None, [led("A", 5, 3)], True)], "A", 1.2, 0.5, 1, 67),
          None)


def test_book_and_profiles():
    data = {"Cafe": {"recorder": "nvr4", "channel": 14, "units": [
        {"label": "General 2.5 ton 1, on the beam, its louvre"},
        {"label": "Kenwood 2 ton, its flap", "unread": True}],
        "infrared": {"units": [{"label": "General 2.5 ton 1 (night)"}]},
        "also": [{"recorder": "nvr4", "channel": 2,
                  "units": [{"label": "Tower 6, its louvre"}]}]},
        "Admin": {"recorder": "dvr2", "channel": 9,
                  "units": [{"label": "split unit, left wall"}]}}
    book = ai.unit_book(data)
    check("each camera's units, a second camera's too; an infrared block "
          "is the same units again, not more",
          [(x["label"][:12], x["channel"], x["read"]) for x in book["Cafe"]],
          [("General 2.5 ", 14, True), ("Kenwood 2 to", 14, False),
           ("Tower 6, its", 2, True)])
    check("what the camera reads, from the label",
          [ai.how_read(x) for x in ("Kenwood 1 ton, its display",
                                    "split unit, left wall",
                                    "Split M1, its white light")],
          ["its display", "its state", "its indicator light"])
    rooms = [{"room": "Cafe", "has_unit": True, "ac_count": 5, "unit_kw": 1.2,
              "alerts": True, "floor": "Cafe", "ac_sizes": "2.5+2.5+2+2+2"},
             {"room": "Admin", "has_unit": True, "ac_count": 1,
              "unit_kw": 1.2, "alerts": True, "floor": "Ground floor",
              "zone": float("nan")},
             {"room": "Hall", "has_unit": False}]
    days = days_of([[led("Admin", 15, 9.0, empty_h=3.0),
                     led("Cafe", 3, 3.6, read_h=6.0)]] * 5)
    ps = ai.ac_profiles(rooms, book, days, 0.5, 67.0,
                        live={"Admin": {"ac_state": "on", "units_on": 1}},
                        ids={"Admin": ["140H-GF-30-AC-01"]})
    check("every AC room, the scored first; no unit, no profile",
          [(p["room"], p["read"], p["score"], p["now"]) for p in ps],
          [("Admin", 1, 50, "on"), ("Cafe", 2, None, None)])
    check("an unread unit is not counted as read; the 3D's IDs ride along",
          (ps[1]["read"], ps[0]["ids"]), (2, ["140H-GF-30-AC-01"]))
    check("a missing floor or zone (NaN in the frame) is no label, never "
          "'nan'", (ps[0]["zone"], ps[1]["zone"]), ("", ""))
    s = ai.summary(ps, [{"asset_type": "Air conditioner", "count": 2},
                        {"asset_type": "Lighting", "count": 7}])
    check("the head: rooms, units, read, scored, the register's assets",
          (s["rooms"], s["units"], s["read"], s["scored"], s["high"],
           s["assets"]), (2, 6, 3, 1, 1, 9))
    html = ai.page("dark", ps, s, "140-H", "Thursday",
                   [{"name": "Solar array", "value": "63.85 kW",
                     "note": "since 2026-10-01"}])
    check("the page: the score's factors, why the other is unscored, the "
          "missing history said",
          ("+30" in html, "No attention score" in html,
           "Odoo not connected" in html, "not a failure prediction" in html),
          (True, True, True, True))
    issues = fm.assets_to_inspect(ps)
    check("the Facility Manager: an AC to inspect, medium for a high score, "
          "its factors as CAMERA evidence",
          [(i["key"], i["severity"], {e["source"] for e in i["evidence"]})
           for i in issues],
          [("asset_attention|Admin", "medium", {"CAMERA"})])
    check("... and nothing for an unscored or low one",
          fm.assets_to_inspect([dict(ps[0], band="low"), ps[1]]), [])


def test_wiring():
    src = open("rooms_dashboard.py", encoding="utf-8").read()
    check("the Assets tab: in the row, routed, drawn",
          ('"Savings & peak", ASSETS_VIEW' in src,
           "if view == ASSETS_VIEW:" in src,
           "def show_assets(df, now):" in src), (True, True, True))
    part = src[src.find("def energy_assets"):src.find("def show_assets")]
    check("a meter's account and serial numbers are never read for the page",
          ('"account"' in part, "'account'" in part, "meter_no" in part),
          (False, False, False))
    import inspect
    check("asset_intel stays pure",
          [m for m in ("streamlit", "psycopg2", "cv2")
           if "import %s" % m in inspect.getsource(ai)], [])


def test_history():
    """asset_history (9 Dec): the genset's and an AC's card in the 3D."""
    import json
    import os
    import tempfile
    from datetime import date, datetime
    import asset_history as ah
    import twin_rooms as trm
    plan = ah.load_plan()
    check("the service plan: two tasks each for the ACs and the genset",
          (len(plan.get("AC") or []), len(plan.get("GS") or [])), (2, 2))
    gid = trm.asset_id(next(r for r in trm.all_rooms()
                            if r["name"] == "Genset Area"), ah.GENSET)
    a = {x["key"]: x for x in trm.costs(next(
        r for r in trm.all_rooms() if r["name"] == "Genset Area"),
        None, 0.0, 12.0, 74.0)}["GS-01"]
    check("140-H's genset is a 3D asset with no meter rupees (diesel)",
          (gid, a["basis"], a["rs"], a["kwh"]),
          ("140H-GF-32-GS-01", "diesel", None, None))
    tmp = os.path.join(tempfile.mkdtemp(), "log.csv")
    with open(tmp, "w", encoding="utf-8") as f:
        f.write("asset_id,date,task,work,hour_meter,by,cost_rs,findings,"
                "next_due\n%s,01/09/2026,Oil and filter change,oil,2400,,"
                "12000,,\n,2026-09-02,x,,,,,,\n%s,soon,x,,,,,,\n"
                "%s,2026-11-30,Annual service,,2460,,,,\n" % (gid, gid, gid))
    log = ah.load_log(tmp)
    check("the log: rows without an ID or a date are left out, dates read",
          [(r["date"], r["task"]) for r in log],
          [(date(2026, 9, 1), "Oil and filter change"),
           (date(2026, 11, 30), "Annual service")])
    gen = {"kva": 200, "litres_per_hour": 28.8, "tank_litres": 418}
    today = date(2026, 12, 9)
    c0 = ah.genset_card(gid, gen, 385.32, "2026-08-16", [], plan, today)
    check("no record: never a made-up date, the clock waits for the FM team",
          [(t["status"], t["last"]) for t in c0["tasks"]],
          [("no record", None)] * 4)
    wa = {"complaints": [{"opened": datetime(2026, 8, 18, 10), "text": "c",
                          "status": "open"}],
          "maintenance": [], "fuel": [],
          "generator": [{"start": datetime(2026, 12, 1, 9),
                         "stop": datetime(2026, 12, 1, 12), "hours": 3.0,
                         "stop_meter": 2500.0}]}
    c = ah.genset_card(gid, gen, 385.32, "2026-08-16", log, plan, today, wa)
    oil = c["tasks"][0]
    check("the oil change: by date (180 days) and by the hour meter written "
          "since (2500 - 2400)", (oil["status"], oil["last"],
                                  "100 h run since" in oil["text"]),
          ("ok", "01 Sep 2026", True))
    check("the card: the hour meter's last reading, events newest first, "
          "JSON-safe", (c["facts"][-1][1].startswith("2,500 h"),
                        [e["kind"] for e in c["events"]][:3],
                        bool(json.dumps(c))),
          (True, ["run", "service", "service"], True))
    p = {"units": 2, "tons": 3, "read": 1, "labels": [], "now": "on",
         "usage": {"days": 6, "on_h": 10.0, "empty_on_h": 2.0},
         "score": 35, "band": "medium"}
    runs = [(date(2026, 12, d), 12.0, 1.0, d == 9) for d in range(3, 10)]
    rec = [{"asset_id": "x", "date": date(2026, 11, 20), "task":
            "filter clean", "work": "", "hour_meter": None, "by": "",
            "cost_rs": None, "findings": "", "next_due": None}]
    ac = ah.ac_card("x", p, runs, rec, plan, today,
                    [{"ts": datetime(2026, 12, 2), "kind": "complaint",
                      "category": "Electrical", "text": "light"},
                     {"ts": datetime(2026, 12, 1), "kind": "complaint",
                      "category": "HVAC", "text": "no cooling"}])
    check("an AC: filter run hours from the camera (6 whole days of 12 h + "
          "the 13 days before them at that pace), only HVAC entries beside "
          "the record, today so far marked",
          ("228 h run since (the camera)" in ac["tasks"][0]["text"],
           [e["text"] for e in ac["events"]], ac["run"][-1][3]),
          (True, ["no cooling", "filter clean"], True))
    blind = ah.ac_card("y", dict(p, read=0), runs, rec, plan, today)
    check("an AC no camera reads: no run bars, its run hours not known",
          (blind["run"], "not known" in blind["tasks"][0]["text"]),
          ([], True))
    cat = {"kva": 200, "standby_kw": 160, "litres_per_hour": 28.8,
           "fuel_curve_lph": {0.5: 21.5, 0.75: 32.8, 1.0: 41.8},
           "load_kw": {"summer": 36}, "model": "Cat DE200E0", "made": 2021}
    check("Cat's table where it goes; below half load the usual shape "
          "scaled to Cat's 50% (said as an estimate); the sheet's 28.8 L "
          "is ~106 kW", (ah.set_litres(cat, 120), round(ah.set_litres(
              cat, 36)[0], 1), ah.set_litres(cat, 36)[1],
              round(ah.load_for_litres(cat, 28.8)), ah.set_litres(gen, 36)),
          ((32.8, False), 11.6, True, 106, (None, False)))
    cc = ah.genset_card(gid, cat, 385.32, "2026-08-16", [], plan, today,
                        None, {"set_serial": "S1"})
    f = dict(cc["facts"])
    check("the Cat card: age, Rs a unit by Cat's curve and by the sheet, "
          "light load, serials only when given, the set's own plan",
          (f["Set"], "Rs 124 a unit" in f["At 140-H's load"],
           "Rs 308 a unit" in f["By the sheet"], "Light load" in f,
           f["Serials"], len(cc["tasks"]),
           "Serials" in dict(ah.genset_card(gid, cat, 385.32, "", [], plan,
                                            today)["facts"])),
          ("Cat DE200E0, made 2021 (5 years old)", True, True, True,
           "set S1 (this laptop only)", 4, False))
    check("the card's head: the worst status, the next service, today's "
          "hours (camera / hour meter / not known), the key line",
          (c0["top"]["status"], c0["top"]["next"][:24], c["top"]["status"],
           c["top"]["next"][:29], c["top"]["today"], ac["top"]["status"],
           ac["top"]["today"], blind["top"]["today"][:12], cc["top"]["key"]),
          ("no record", "not known until the FM t", "ok",
           "Oil and filter change: due 01", "no run reported today · hour "
           "meter 2,500 h on 01 Dec 2026", "due soon", "running now · on 12 h "
           "today so far, 1.0 h of it with the room empty", "not measured",
           "Fuel: the sheet charges 28.8 L/h; Cat's table gives ~12 L/h at "
           "140-H's summer load"))
    src = open("twin_rooms.js", encoding="utf-8").read()
    check("the 3D: the genset is clickable and a selected asset's history "
          "is drawn, its parts shut under headings", (
              "asset(gs, r, 'GS-01')" in src, "h += histHtml(a.id)" in src,
              "<details class=\"hd\">" in src), (True, True, True))
    import inspect
    check("asset_history stays pure",
          [m for m in ("streamlit", "psycopg2", "cv2")
           if "import %s" % m in inspect.getsource(ah)], [])


def main():
    test_ledger_coverage()
    test_usage_and_score()
    test_book_and_profiles()
    test_wiring()
    test_history()
    print("\n%d failed" % len(FAILED) if FAILED else "\nall passed")
    return 1 if FAILED else 0


if __name__ == "__main__":
    sys.exit(main())
