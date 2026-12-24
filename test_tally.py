"""checks/tally.py: what it takes for the same and what not. No database."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                "checks"))
import tally                                                    # noqa: E402

FAILURES = []


def check(label, got, wanted=True):
    print("%s %s%s" % ("ok  " if got == wanted else "FAIL", label,
                       "" if got == wanted else
                       "  -> got %r, wanted %r" % (got, wanted)))
    if got != wanted:
        FAILURES.append(label)


def main():
    t = tally.Tally(".")
    t.add("CEO", "a", 1011.0, 1031.0, .01, 5)
    t.add("CEO", "b", 1032.0, 1031.0, .01, 5)
    t.add("CEO", "c", None, 5)
    t.add("Today", "now", 47.0, {44, 47, 52})
    t.add("Today", "now", 46.0, {44, 47, 52})
    check("20 rupees out of 1,031 is a fault, one is not; a figure that is "
          "not on the page is a fault; one of now is any of the last minutes'",
          [r[4] for r in t.rows], ["NO", "ok", "NO", "ok", "NO"])
    check("and the nearest of them stands beside it",
          [r[3] for r in t.rows][3:], [47, 47])
    check("a page's file", tally.name_of("141-C/D", "Savings & peak"),
          "141_C_D_Savings_peak.txt")
    check("numbers as the pages write them",
          (tally.num("1,234"), tally.num("\u221212"),
           t.find("Rs 2,200 spent", r"Rs ([\d,]+) spent"),
           t.find("nothing", r"Rs (\d+)")), (1234.0, -12.0, 2200.0, None))
    page = (" Room 20 (1st floor)  141-C/D \n Switch it off, then set an off time."
            " On since 19:27 with nobody in.\n Rs 920\n Facilities \n Prompt Cafe"
            "  140-H \n Set an off time. Left on 7 h with nobody in, on 2 of the"
            " last 7 days.\n Rs 550\n Facilities \n")
    check("a thing to do is read from its own lines, never the next room's",
          (tally.thing_to_do(page, "Room 20 (1st floor)"),
           tally.thing_to_do(page, "Prompt Cafe"),
           tally.thing_to_do(page, "Mosque")),
          ((None, 920.0), (7.0, 550.0), None))
    with open(tally.__file__, encoding="utf-8") as f:
        code = f.read()
    check("it asks none of the pages' own sums",
          [w for w in ("energy_rooms", "savings", "ceo_view", "energy_view",
                       "overview", "facility_manager", "room_facts")
           if "import " + w in code], [])
    check("and writes nothing to the database",
          [w for w in ("insert into", "update ", "delete from")
           if w in code.lower()], [])
    print("%d FAILURE(S)" % len(FAILURES) if FAILURES else "all tests passed")
    return 1 if FAILURES else 0


if __name__ == "__main__":
    sys.exit(main())
