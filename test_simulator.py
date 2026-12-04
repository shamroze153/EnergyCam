"""simulator.py: the scenarios, always labelled a simulation.

    python test_simulator.py
"""
import inspect
import sys

import simulator as sim

FAILED = []


def check(label, got, want):
    ok = got == want
    print("%s %s%s" % ("OK  " if ok else "FAIL", label,
                       "" if ok else "  -> got %r, wanted %r" % (got, want)))
    if not ok:
        FAILED.append(label)


def main():
    eps = [{"room": "A", "minutes": 60}, {"room": "A", "minutes": 10},
           {"room": "B", "minutes": 135}]
    r = sim.ac_policy(eps, 15, {"A": 0.6, "B": 1.2}, 67.0, 10)
    check("every stretch cut to 15 minutes: 205 recorded, 40 left",
          (round(r["baseline_h"] * 60), round(r["scenario_h"] * 60)),
          (205, 40))
    check("saved: A 45 min at 0.6 kW, B 120 min at 1.2 kW, a month at the "
          "10 days' pace",
          (round(r["saved_kwh"], 2), round(r["month_rs"], 1)),
          (round(0.75 * 0.6 + 2.0 * 1.2, 2), round((0.45 + 2.4) * 67 * 3,
                                                   1)))
    check("rooms by their saving", [x[0] for x in r["by_room"]], ["B", "A"])
    check("a number for every room's kW works too",
          round(sim.ac_policy(eps, 15, 0.6, 67.0, 10)["saved_kwh"], 3),
          round((45 + 120) / 60.0 * 0.6, 3))
    check("no day recorded: no answer", sim.ac_policy(eps, 15, 0.6, 67, 0),
          None)
    t = sim.tariff([{"meter": "M1", "period": "Oct", "amount_rs": 1000},
                    {"meter": "M2", "period": "Oct", "amount_rs": 3000},
                    {"meter": "M3", "amount_rs": None}], 10)
    check("the bills at a tariff 10% up; a meter with no bill left out",
          (t["baseline_month"], round(t["scenario_month"]),
           round(t["change_month"]), len(t["meters"])),
          (4000.0, 4400, 400, 2))
    check("no bill: no answer", sim.tariff([], 10), None)
    w = sim.workforce({"0": {"name": "Ground", "seats": 40,
                             "seats_needed": 35},
                       "1": {"name": "First", "seats": 50,
                             "seats_needed": 20},
                       "2": {"name": "Roof", "seats": 0,
                             "seats_needed": 3}}, 20, 100)
    check("20 more on 100: each floor's need x1.2, rounded up; a floor "
          "short said; a floor with no seats left out",
          ([(f["floor"], f["need"], f["spare"]) for f in w["floors"]],
           w["short"]), ([("Ground", 42, -2), ("First", 24, 26)], ["Ground"]))
    check("headcount unknown: no scaling is guessed",
          sim.workforce({"0": {"name": "G", "seats": 4, "seats_needed": 3}},
                        5, None), None)
    html = sim.page("dark", r, t, w, {"off_after": 15, "tariff": 10,
                                      "add": 20})
    check("the page always says it is a simulation, first",
          html.find(sim.BANNER) > 0 and html.find(sim.BANNER) <
          html.find("AC off within"), True)
    check("an empty page still says it", sim.BANNER in sim.page("light"),
          True)
    src = inspect.getsource(sim)
    check("the simulator writes nothing and reads no database",
          [w_ for w_ in ("open(", "psycopg2", "sqlite3", "to_sql",
                         "streamlit") if w_ in src], [])
    print("\n%d failed" % len(FAILED) if FAILED else "\nall passed")
    return 1 if FAILED else 0


if __name__ == "__main__":
    sys.exit(main())
