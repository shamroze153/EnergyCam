"""Where a dashboard tab spends its time, without a browser.

    python profile_view.py                       every main tab, both campuses
    python profile_view.py "Who comes when"      one tab (140-H)
    python profile_view.py Today 141-C/D 30      one tab, a campus, 30 lines

Runs rooms_dashboard.py headless (Streamlit's AppTest) twice per tab --
cold (this process's caches empty) and warm -- and prints the warm run's
slowest functions of this project. The page reads the database as the
laptop does (.env); it changes nothing. Numbers vary with the loop running
beside it: compare runs made a minute apart, not across the day.

3 Dec: written to find why tabs were slow (the 3D's day re-read on each
open, a month of rows walked for two days, a function asked 24 times for
the same hours). cProfile only sees its own thread, so the profiler is
started inside the script's thread (threading.setprofile).
"""
import cProfile
import io
import os
import pstats
import sys
import threading
import time

HERE = os.path.dirname(os.path.abspath(__file__))
TABS = [(None, None), ("140-H", "Today"), ("140-H", "Overview"),
        ("140-H", "Monitor"), ("140-H", "Who comes when"),
        ("140-H", "Rooms"), ("140-H", "Desks"), ("140-H", "Empty time"),
        ("140-H", "Energy"), ("140-H", "Savings & peak"), ("140-H", "3D"),
        ("141-C/D", "Today"), ("141-C/D", "3D")]


def profile(campus, view, lines=12):
    from streamlit.testing.v1 import AppTest
    at = AppTest.from_file(os.path.join(HERE, "rooms_dashboard.py"),
                           default_timeout=900)
    if campus:
        at.query_params["campus"] = campus
    if view:
        at.query_params["view"] = view
    profs, times = [], []

    def starter(frame, event, arg):
        p = cProfile.Profile()
        profs.append(p)
        p.enable()

    for k in range(2):
        profs.clear()
        threading.setprofile(starter if k else None)
        t = time.time()
        at.run(timeout=900)
        threading.setprofile(None)
        for p in profs:
            try:
                p.disable()
            except Exception:                              # noqa: BLE001
                pass
        times.append(time.time() - t)
    print("== %s / %s: cold %.1f s, warm %.1f s%s" % (
        campus or "front door", view or "", times[0], times[1],
        "".join("\n   EXCEPTION %s" % str(e.value)[:200]
                for e in at.exception)), flush=True)
    out = io.StringIO()
    stats = None
    for p in profs:
        try:
            if stats is None:
                stats = pstats.Stats(p, stream=out)
            else:
                stats.add(p)
        except TypeError:
            pass
    if stats is None:
        return
    stats.sort_stats("cumulative").print_stats(r"[a-z_]+\.py:", 400)
    shown = 0
    for line in out.getvalue().splitlines():
        if HERE in line and "<module>" not in line:
            print("   " + line.replace(HERE + os.sep, "").strip())
            shown += 1
            if shown >= lines:
                break


def main(argv):
    os.chdir(HERE)
    sys.path.insert(0, HERE)
    if argv:
        view = argv[0]
        campus = argv[1] if len(argv) > 1 else "140-H"
        profile(campus, view, int(argv[2]) if len(argv) > 2 else 20)
        return 0
    for campus, view in TABS:
        profile(campus, view)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
