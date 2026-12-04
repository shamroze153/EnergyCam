"""Keep the loop alive without anybody: restart it when it is dead or stuck.

    python loop_watchdog.py           check once; restart the loop if needed
    python loop_watchdog.py --check   say what it would do, do nothing

Never name this file watchdog.py. It was called that from 3 Dec until
4 Dec, and Streamlit's file watcher, running `from watchdog import events`,
loaded it instead of the watchdog library. Every visit to the hosted page
then failed as its live connection opened, and the page stayed grey.
test_dashboard checks that no module here takes an installed package's name.

3 Dec 2026 (the product's reliability was its weakest point after the
proof: one laptop, and a loop that died with a Claude session on 25 Nov
and stood still an hour on 25 Nov when a recorder held OpenCV). Meant to
be run by Windows' Task Scheduler every ten minutes -- outside any
session, so it outlives them (memory: start outside the session):

    schtasks /Create /SC MINUTE /MO 10 /TN "Disrupt Workplace watchdog"
        /TR "<the hfm_energy python> C:\\hfm_energy_project\\loop_watchdog.py" /F

It decides from two things only: whether a python process runs
room_loop.py, and how old the last row of cycles.csv is (one row a pass,
four to eight minutes apart). It restarts with restart_loop.bat, which
stops every loop first -- so never two loops -- and always with the
loop's flags (FLAGS: --evidence --alerts). At most one restart in
QUIET minutes; every decision that acts is logged to watchdog.log.
"""
import json
import os
import subprocess
import sys
from datetime import datetime

HERE = os.path.dirname(os.path.abspath(__file__))
CYCLES = os.path.join(HERE, "cycles.csv")
STATE = os.path.join(HERE, "watchdog_state.json")
LOG = os.path.join(HERE, "watchdog.log")
FLAGS = ["--evidence", "--alerts"]
DEAD_AFTER = 12          # min with no loop and no new pass: dead
STUCK_AFTER = 30         # min with a loop but no new pass: stuck
QUIET = 20               # min between two restarts, at least


def stale_minutes(path=CYCLES, now=None):
    """Minutes since cycles.csv's last pass, or None without one."""
    try:
        with open(path, encoding="utf-8") as fh:
            last = fh.read().strip().splitlines()[-1]
        at = datetime.strptime(last.split(",")[0], "%Y-%m-%d %H:%M:%S")
    except (OSError, IndexError, ValueError):
        return None
    return ((now or datetime.now()) - at).total_seconds() / 60.0


def loop_running():
    """Whether a python process has room_loop.py on its command line
    (None when that cannot be found out -- then nothing is done)."""
    cmd = ("Get-CimInstance Win32_Process | Where-Object { $_.Name -like "
           "'python*' -and $_.CommandLine -like '*room_loop.py*' } | "
           "Measure-Object | Select-Object -ExpandProperty Count")
    try:
        out = subprocess.run(["powershell", "-NoProfile", "-Command", cmd],
                             capture_output=True, text=True, timeout=60)
        return int(out.stdout.strip() or 0) > 0
    except (OSError, ValueError, subprocess.SubprocessError):
        return None


def decide(running, stale, since_restart):
    """('ok' | 'restart', why) from whether a loop runs (None: unknown),
    the minutes since the last pass (None: no record) and since the
    watchdog's last restart (None: never)."""
    if since_restart is not None and since_restart < QUIET:
        return "ok", "restarted %d min ago; waiting" % round(since_restart)
    if running is None:
        return "ok", "cannot tell whether the loop runs; doing nothing"
    if not running and (stale is None or stale >= DEAD_AFTER):
        return "restart", "no loop, last pass %s" % (
            "never" if stale is None else "%d min ago" % round(stale))
    if running and stale is not None and stale >= STUCK_AFTER:
        return "restart", "a loop runs but its last pass was %d min ago" \
            % round(stale)
    return "ok", "last pass %s" % ("unknown" if stale is None else
                                   "%d min ago" % round(stale))


def _since_restart(now):
    try:
        with open(STATE, encoding="utf-8") as fh:
            at = datetime.fromisoformat(json.load(fh)["restarted"])
        return (now - at).total_seconds() / 60.0
    except (OSError, ValueError, KeyError, TypeError):
        return None


def _log(text):
    with open(LOG, "a", encoding="utf-8") as fh:
        fh.write("%s %s\n" % (datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                              text))


def restart():
    """restart_loop.bat with the loop's flags, detached from this process
    so the loop outlives it."""
    flags = 0x00000008 | 0x00000200      # DETACHED_PROCESS | NEW_GROUP
    subprocess.Popen(["cmd.exe", "/c", os.path.join(HERE, "restart_loop.bat")]
                     + FLAGS, cwd=HERE, creationflags=flags,
                     stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                     stderr=subprocess.DEVNULL)
    with open(STATE, "w", encoding="utf-8") as fh:
        json.dump({"restarted": datetime.now().isoformat(timespec="seconds")},
                  fh)


def main(argv):
    now = datetime.now()
    action, why = decide(loop_running(), stale_minutes(now=now),
                         _since_restart(now))
    if "--check" in argv:
        print("%s: %s" % (action, why))
        return 0
    if action == "restart":
        _log("restarting the loop (%s)" % why)
        restart()
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
