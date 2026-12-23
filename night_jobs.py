"""The night's work, without anybody (1 Dec 2026).

Shamroze: "jab main Claude se disconnect kar dunga ... maintainable
banao". Until now a session ran most of this by hand each night, and a
session's schedules die with it. The loop starts this once a night, after
room_loop.NIGHT_AFTER, in a process of its own; each step runs in turn,
with its own time limit, and one that fails is logged and the next still
runs:

  1. desk_ada embed / pics / refs   new faces -> AdaFace numbers; the
                                    references the loop names people by
  2. places_replay <today>, both    where people went, from the recorders'
     campuses                       recording (read only, one login try,
                                    never a room in its private hours)
  3. desk_match --nightly           every named desk checked against the
                                    punches; doubtful machine names taken
                                    back; new pairs; the gate's faces
  4. desk_assign --apply            the one-to-one assignment, 1.0+ only
     desk_face_name --apply         desks by face alone (16 Dec), its
                                    measured bar only; the doubtful listed
     gate_ada --limit 90            the gates' unknown faces, AdaFace
  5. gate_match                     desks by the gate's votes (before the
                                    replays since 17 Dec: they run to the
                                    morning and it was left out)
  6. places_replay <today>, 140-H   the rest of it, until the morning (22
     again                          Dec; entrance_backfill, which was here,
                                    brought nobody the live watch had not)

Nothing here is new judgment: every step is a tool that was run by hand
and measured. Logged to people/night_jobs.log; how each step ended to
people/night_jobs_last.json (the Monitor can show it). A step not started
by MORNING is left for the next night -- the day's passes come first.

    python night_jobs.py [day]          run the night (default: today)
    python night_jobs.py --plan [day]   print the steps, run nothing
"""
import json
import os
import subprocess
import sys
import time
from datetime import datetime

HERE = os.path.dirname(os.path.abspath(__file__))
LOG = os.path.join("people", "night_jobs.log")
LAST = os.path.join("people", "night_jobs_last.json")
MORNING = "08:30"        # no step starts after this; the office day begins
STALE_H = 12             # a "running" record older than this is a dead run


def steps(day):
    """[(name, argv, timeout seconds)] -- the night in order."""
    py = sys.executable
    return [
        # 17 Dec: first, it takes a minute -- every AC camera's day through
        # the loop's own reading; a camera refused most of the day (141 Room
        # 27's, swapped, had been for days unnoticed) goes to the Facility
        # Manager (ac_trust.json)
        ("AC cameras still reading", [py, "ac_trust.py", day], 10 * 60),
        # 23 Dec: every camera of both campuses, its day against the days
        # before: unplugged, turned, or changed places with another (seconds)
        ("every camera's view", [py, "view_check.py", day], 10 * 60),
        # 22 Dec: which rooms are done for the day when they empty (a minute)
        ("who comes back", [py, "come_back_learn.py"], 10 * 60),
        # 23 Dec: every main figure of the pages added up a second time from
        # the raw rows by other code; one that differs fails this step, and a
        # failed step is an issue of the AI Facility Manager (2 minutes)
        ("the pages' figures added up again",
         [py, os.path.join("checks", "tally.py"),
          os.path.join("progress", "tally")], 10 * 60),
        # 23 Dec: the most wasting rooms' blurred pictures for the chat, from
        # the kept AC frames before they are three days old (a minute)
        ("pictures of the rooms that waste most", [py, "waste_view.py"],
         10 * 60),
        # 22 Dec: what the cameras took for people and never moved (seconds)
        ("things taken for people", [py, "fixed_things.py"], 10 * 60),
        ("faces to numbers", [py, "desk_ada.py", "embed"], 2 * 3600),
        ("desk pictures' faces", [py, "desk_ada.py", "pics"], 2 * 3600),
        # 22 Dec: the gates' faces sorted into people with no names first, so
        # nobody's reference holds a stranger's (gate_groups; 20 s)
        ("who walks through the gates", [py, "gate_groups.py"], 10 * 60),
        ("whose desk each day", [py, "seat_days.py"], 20 * 60),
        ("face references", [py, "desk_ada.py", "refs"], 20 * 60),
        # 22 Dec: whose face is really in each named chair -- a name the
        # faces speak against is held before anything is built on it
        ("every name against its faces", [py, "name_check.py"], 15 * 60),
        # 2 Dec: the desks first -- on the first night the 140-H replay took
        # its whole four hours (09:30-12:25 of the day by 01:25), and the desk
        # check and the names, an hour's work, waited behind the replays
        ("desk check", [py, "desk_match.py", "--nightly"], 90 * 60),
        ("one-to-one desk names", [py, "desk_assign.py", "--apply"], 45 * 60),
        # 16 Dec: the machines' export ended 2 Dec, so the two above name
        # nothing new; the sitter's face alone, at its measured bar
        ("desks by face alone", [py, "desk_face_name.py", "--apply",
                                 "--review"], 30 * 60),
        # 16 Dec night: the gates' unknown faces read again with AdaFace
        # (141 first, newest days first; resumes where a night stopped)
        ("gate faces read again", [py, "gate_ada.py", "--limit", "90"],
         2 * 3600),
        # 3 Dec: the votes before the backfill -- cheap, from votes already
        # gathered; behind the backfill's five hours it was skipped nightly.
        # 17 Dec: before the replays too -- on 16 Dec's night the gates'
        # faces took 1.8 h, the replays ran to 08:30 and this 90-second step
        # was left for the next night
        ("desks by the gate's votes", [py, "gate_match.py"], 30 * 60),
        # where people went, from the recordings (the session's nightly
        # rounds since 29 Nov; the 141 gym never opened, places_replay's own
        # rule; cd_nvr3 refuses, cd_nvr2 takes one stream); a replay cut by
        # its limit resumes from its marks the next time it runs
        ("places from the recordings, 140-H",
         [py, "places_replay.py", day, "09:30", "21:00"], 4 * 3600),
        ("places from the recordings, 141-C/D",
         [py, "places_replay.py", day, "09:30", "21:00", "--campus", "141",
          "--skip", "cd_nvr3", "--one", "cd_nvr2"], 3 * 3600),
        # 22 Dec: what is left of the night goes on with 140-H's day (its
        # marks: nothing twice). Until then it went to the gate's lunch and
        # evening again (entrance_backfill, an hour and a half): the live
        # watch reads that camera all day since, and on 16-18 Dec the
        # backfill brought no new person and 6 to 24 passages. It stays by
        # hand, for a day the live watch was down.
        ("places from the recordings, 140-H, the rest",
         [py, "places_replay.py", day, "09:30", "21:00"], 4 * 3600),
    ]


def seconds_to_morning(now):
    """Seconds from `now` to the next MORNING: no step runs past it (3 Dec:
    the gate's backfill ran until 11:03 on 2 Dec, its limit five hours from
    its start, and the day's passes shared the recorders with it)."""
    from datetime import timedelta
    h, m = (int(x) for x in MORNING.split(":"))
    at = now.replace(hour=h, minute=m, second=0, microsecond=0)
    if at <= now:
        at += timedelta(days=1)
    return (at - now).total_seconds()


def _say(text, log=None):
    line = "%s %s" % (datetime.now().strftime("%Y-%m-%d %H:%M:%S"), text)
    print(line, flush=True)
    if log is not None:
        log.write(line + "\n")
        log.flush()


def _write_last(state, path=LAST, tries=10, wait=0.5):
    """The night's record. 20 Dec, 23:34: Windows refused the swap ("Access
    is denied" -- the page or a scanner had the file open that instant) and
    the whole night's run died on its first line, so no desk was named and
    no gate face read that night. Now the swap is tried again for a few
    seconds, then the file is written in place, and a record that still
    cannot be written is skipped: it is a report, never a reason to stop."""
    try:
        os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
        tmp = path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump(state, fh, indent=1)
    except OSError:
        return False
    for i in range(tries):
        try:
            os.replace(tmp, path)
            return True
        except PermissionError:
            time.sleep(wait)
        except OSError:
            break
    try:
        with open(path, "w", encoding="utf-8") as fh:
            json.dump(state, fh, indent=1)
        return True
    except OSError:
        return False


def already_running(path=LAST, now=None):
    """Whether another night run is under way (its record says running and
    is younger than STALE_H)."""
    try:
        with open(path, encoding="utf-8") as fh:
            s = json.load(fh)
    except (OSError, ValueError):
        return False
    if s.get("state") != "running":
        return False
    try:
        began = datetime.fromisoformat(s.get("started"))
    except (TypeError, ValueError):
        return False
    return ((now or datetime.now()) - began).total_seconds() < STALE_H * 3600


def too_late(now, started):
    """Past MORNING on a later calendar day than the run began, or past it
    on the same day when the run began in the morning already."""
    if now.date() == started.date() and started.strftime("%H:%M") >= MORNING:
        return False             # a run begun in the evening: not yet
    return now.strftime("%H:%M") >= MORNING


def run(day, run_step=None, clock=datetime.now, path=LAST, log_path=LOG):
    """Run the night's steps; returns the record written to `path`."""
    started = clock()
    state = {"day": day, "started": started.isoformat(timespec="seconds"),
             "state": "running", "steps": []}
    _write_last(state, path)
    os.makedirs(os.path.dirname(log_path) or ".", exist_ok=True)
    with open(log_path, "a", encoding="utf-8") as log:
        _say("night of %s: %d steps" % (day, len(steps(day))), log)
        for name, argv, limit in steps(day):
            left = seconds_to_morning(clock())
            if too_late(clock(), started) or left <= 60:
                state["steps"].append({"step": name, "result": "left for "
                                       "the next night (morning)"})
                _say("%s: left for the next night" % name, log)
                continue
            # no step runs past the morning, whatever its own limit
            clipped = left < limit
            limit = int(min(limit, left))
            t0 = time.time()
            try:
                if run_step is not None:
                    code = run_step(argv, limit)
                else:
                    code = subprocess.run(argv, cwd=HERE, stdout=log,
                                          stderr=log, timeout=limit).returncode
                result = "ok" if code == 0 else "failed (exit %s)" % code
            except subprocess.TimeoutExpired:
                result = ("stopped at morning (resumes next night)" if clipped
                          else "stopped at its time limit (%d min)"
                          % (limit // 60))
            except OSError as e:
                result = "could not start (%s)" % type(e).__name__
            took = round(time.time() - t0)
            state["steps"].append({"step": name, "result": result,
                                   "seconds": took})
            _write_last(state, path)
            _say("%s: %s (%d s)" % (name, result, took), log)
        state["state"] = "done"
        state["ended"] = clock().isoformat(timespec="seconds")
        _write_last(state, path)
        _say("night of %s done" % day, log)
    return state


def main(argv):
    args = [a for a in argv[1:] if not a.startswith("--")]
    day = args[0] if args else datetime.now().strftime("%Y-%m-%d")
    if "--plan" in argv:
        for name, a, limit in steps(day):
            print("%-34s %4d min  %s" % (name, limit // 60, " ".join(a[1:])))
        return 0
    if already_running():
        print("a night run is under way already; not starting another")
        return 0
    run(day)
    return 0


if __name__ == "__main__":
    os.chdir(HERE)
    sys.exit(main(sys.argv))
