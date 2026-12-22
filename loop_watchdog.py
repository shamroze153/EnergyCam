"""Keep the loop alive without anybody: restart it when it is dead or stuck.

    python loop_watchdog.py           check once; restart the loop if needed
    python loop_watchdog.py --check   say what it would do, do nothing
    python loop_watchdog.py --now     restart the loop whatever it finds
    python loop_watchdog.py --install have Windows run it every ten minutes

Never name this file watchdog.py. It was called that from 3 Dec until
4 Dec, and Streamlit's file watcher, running `from watchdog import events`,
loaded it instead of the watchdog library. Every visit to the hosted page
then failed as its live connection opened, and the page stayed grey.
test_dashboard checks that no module here takes an installed package's name.

3 Dec 2026 (the product's reliability was its weakest point after the
proof: one laptop, and a loop that died with a Claude session on 25 Nov
and stood still an hour on 25 Nov when a recorder held OpenCV). Run by
Windows' Task Scheduler every ten minutes, outside any session, so it
outlives them: --install, once a laptop (22 Dec, Shamroze: "Han Laga do").
The task is TASK, for the signed-in user only: after a reboot it begins when
he signs in. To stop it for a while, or for good:

    schtasks /Change /TN "Disrupt Workplace watchdog" /DISABLE      (/ENABLE)
    schtasks /Delete /TN "Disrupt Workplace watchdog"

It decides from two things only: whether a python process runs
room_loop.py, and how old the last row of cycles.csv is (one row a pass,
usually four to eight minutes apart). It restarts with restart_loop.bat, which
stops every loop first -- so never two loops -- and always with the
loop's flags (FLAGS: --evidence --alerts). At most one restart in
QUIET minutes; every decision that acts is logged to watchdog.log.
"""
import json
import os
import subprocess
import sys
import time
from datetime import datetime

TASK = "Disrupt Workplace watchdog"
HERE = os.path.dirname(os.path.abspath(__file__))
CYCLES = os.path.join(HERE, "cycles.csv")
STATE = os.path.join(HERE, "watchdog_state.json")
LOG = os.path.join(HERE, "watchdog.log")
FLAGS = ["--evidence", "--alerts"]
DEAD_AFTER = 12          # min with no loop and no new pass: dead
STUCK_AFTER = 45         # min with a loop but no new pass: stuck (22 Dec: 30
#                          before, but a loop that was only slow has been 31
#                          and 41 min between two passes and come back)
QUIET = 20               # min between two restarts, at least
AGAIN = 45               # s: no loop is looked for twice, this far apart --
#                          somebody may be restarting it at this very moment,
#                          and two restarts at once make two loops
NO_WINDOW = 0x08000000   # CREATE_NO_WINDOW: nothing flashes on the screen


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
    """Whether a python process runs room_loop.py (None when that cannot be
    found out -- then nothing is done). 22 Dec: asked of psutil, not of a
    PowerShell started every ten minutes."""
    try:
        import psutil
        return among([p.info for p in psutil.process_iter(["name",
                                                           "cmdline"])])
    except Exception:                                       # noqa: BLE001
        return None


def among(processes):
    """loop_running of [{"name", "cmdline"}]. A python whose command line may
    not be read could be the loop: None, unless the loop is seen. Pure."""
    hidden = False
    for p in processes:
        if not (p.get("name") or "").lower().startswith("python"):
            continue
        if not p.get("cmdline"):
            hidden = True
        elif any(os.path.basename(a.replace("\\", "/")).lower()
                 == "room_loop.py" for a in p["cmdline"]):
            return True
    return None if hidden else False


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
    """restart_loop.bat with the loop's flags, in a hidden console of its own
    (the loop opens its usual minimised window), so the loop outlives this."""
    flags = NO_WINDOW | 0x00000200                          # | NEW_GROUP
    subprocess.Popen(["cmd.exe", "/c", os.path.join(HERE, "restart_loop.bat")]
                     + FLAGS, cwd=HERE, creationflags=flags)
    with open(STATE, "w", encoding="utf-8") as fh:
        json.dump({"restarted": datetime.now().isoformat(timespec="seconds")},
                  fh)


def task_xml(user, python, begin):
    """The task as Windows takes it. What schtasks' own switches would get
    wrong: they leave it out on battery and stop it when the plug is pulled,
    and run it, and so the loop it starts, below normal priority. Pure."""
    from xml.sax.saxutils import escape
    return """<?xml version="1.0" encoding="UTF-16"?>
<Task version="1.2" xmlns="http://schemas.microsoft.com/windows/2004/02/mit/task">
  <RegistrationInfo>
    <Description>Starts EnergyCam's camera loop again when it is dead or stuck (loop_watchdog.py).</Description>
  </RegistrationInfo>
  <Triggers>
    <TimeTrigger>
      <Repetition><Interval>PT10M</Interval></Repetition>
      <StartBoundary>%s</StartBoundary>
      <Enabled>true</Enabled>
    </TimeTrigger>
  </Triggers>
  <Principals>
    <Principal id="Author">
      <UserId>%s</UserId>
      <LogonType>InteractiveToken</LogonType>
      <RunLevel>LeastPrivilege</RunLevel>
    </Principal>
  </Principals>
  <Settings>
    <MultipleInstancesPolicy>IgnoreNew</MultipleInstancesPolicy>
    <DisallowStartIfOnBatteries>false</DisallowStartIfOnBatteries>
    <StopIfGoingOnBatteries>false</StopIfGoingOnBatteries>
    <StartWhenAvailable>true</StartWhenAvailable>
    <ExecutionTimeLimit>PT5M</ExecutionTimeLimit>
    <Priority>5</Priority>
  </Settings>
  <Actions Context="Author">
    <Exec>
      <Command>%s</Command>
      <Arguments>"%s"</Arguments>
      <WorkingDirectory>%s</WorkingDirectory>
    </Exec>
  </Actions>
</Task>
""" % (begin.strftime("%Y-%m-%dT%H:%M:%S"), escape(user), escape(python),
       escape(os.path.join(HERE, "loop_watchdog.py")), escape(HERE))


def install():
    """The task made, or made again; schtasks' exit code."""
    import tempfile
    user = "%s\\%s" % (os.environ["USERDOMAIN"], os.environ["USERNAME"])
    # pythonw: the same python with no window
    python = os.path.join(os.path.dirname(sys.executable), "pythonw.exe")
    fd, path = tempfile.mkstemp(suffix=".xml")
    try:
        with os.fdopen(fd, "w", encoding="utf-16") as fh:
            fh.write(task_xml(user, python, datetime.now()))
        return subprocess.run(["schtasks", "/Create", "/TN", TASK, "/XML",
                               path, "/F"]).returncode
    finally:
        os.remove(path)


def main(argv):
    if "--install" in argv:
        return install()
    if "--now" in argv:
        _log("restarting the loop (asked to)")
        restart()
        return 0

    def look():
        now = datetime.now()
        return decide(loop_running(), stale_minutes(now=now),
                      _since_restart(now))
    action, why = look()
    if "--check" in argv:
        print("%s: %s" % (action, why))
        return 0
    if action == "restart":
        time.sleep(AGAIN)
        action, why = look()
    if action == "restart":
        _log("restarting the loop (%s)" % why)
        restart()
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
