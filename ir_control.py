"""The AC remotes: an empty room's AC told "26" or "off", by itself.

22 Dec 2026, what the owner asked for: "camera dekhe koi nahi, AC band kar
de ... office hours hain to 26 par kar de". A small board near the AC
(ir_blaster/, docs/ir_blaster.md) has learnt the buttons of the AC's own
remote. After every pass of the loop this module looks at the rooms as the
loop knows them, decides which AC to tell what, asks the boards to send it, and
writes down what the cameras saw afterwards. Until IR_LIVE=1 is in .env it is
a DRY RUN: it says what it would have done and sends nothing.

The rules (decide, a pure function):
  * A room is told something only when nobody was in it AND a camera SAW its
    AC running, both at once, for longer than the room's own
    empty_after_minutes. An AC that could not be read on this pass is never
    told anything: nobody could say what came of it.
  * In office hours (rooms.yaml `hours`, working days) "26", outside them
    "off". A room at 26 whose office day ends is told "off" then. In office
    hours too "off", never "26", to a room that emptied at a time of day when
    usually nobody comes back within the hour (come_back.done).
  * One command to one emptiness. An AC still seen running LOOKS looks after
    an "off" gets one more try; then it is left, and that is said. After "26"
    it runs on, and no camera reads degrees: only a command the board did not
    take is tried again.
  * Somebody who switches it on again in the same emptiness is right. The room
    is left alone until people have been in it.
  * "26" is a whole setting, and switches ON an AC that is off. So it goes out
    only while every AC the cameras can read there is seen running.
  * An AC no camera can read (91 of 143) gets only an "off", and only where
    ir_rooms.yaml says `unseen: true` for its room -- which says that its
    remote's OFF was sent twice to the AC and only ever switched it off, so an
    "off" to one already off does nothing. Outside office hours, nobody in for
    UNSEEN_WAIT minutes, once to one emptiness. Never a "26": it would switch
    on an AC that was off.
  * Never: server rooms, rooms with `alert: never`, a room in its private
    hours, a room no board serves, more than DAILY commands a day to one room.

On this laptop only (git-ignored):
  ir_rooms.yaml   which board and which output serves which room
                  (ir_rooms.example.yaml shows the shape)
  ir/<date>.csv   every command, and what the cameras saw after it (FIELDS)
  ir/memory.json  what each room was told, kept over a restart
In .env: IR_KEY, the key the boards were given (REMOTE_KEY in secrets.h; never
printed, logged or put in an error), and IR_LIVE=1 once it may really send.

    python ir_control.py --check               the boards: do they answer?
    python ir_control.py --send "Room" off     one command by hand, sent now

What room_loop.py needs, in main(); nothing else of it changes.
After `ac_view_step = ac_view.Step()`:

    import ir_control
    ir_step = None if args.once else ir_control.Step(args.config)

After `save_still_state(rooms, now=now)`:

            if ir_step:
                try:
                    said = timed("AC remotes",
                                 lambda: ir_step(rooms, now, hours))
                    if said:
                        print(">> AC remotes:\\n" + said)
                        if args.alerts and ir_step.live:
                            deliver("AC remotes", said, brief=said)
                except Exception as e:                      # noqa: BLE001
                    print(">> AC remotes: %s" % safe_error(e))

Without an ir_rooms.yaml the step does nothing at all.
"""
import argparse
import csv
import http.client
import json
import os
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from urllib.parse import urlencode

import yaml

import alerts
import come_back
from schedule import PKT, in_operations
import let_pass

HERE = os.path.dirname(os.path.abspath(__file__))
ROOMS = os.path.join(HERE, "ir_rooms.yaml")
CONFIG = os.path.join(HERE, "rooms.yaml")
FOLDER = os.path.join(HERE, "ir")

NOTHING, SOFT, OFF = "nothing", "26", "off"
CODES = (OFF, SOFT, "24")       # what a board can learn; the loop sends no 24
WORDS = {OFF: "OFF", SOFT: "26 C", "24": "24 C"}

LOOKS = 3       # looks that still see it running, before one more try
SETTLE = 10     # and minutes: a louvre shuts slowly, some units dry themselves
STILL = 120     # minutes after which nobody can say "still" running
TRIES = 2       # of one command, in one emptiness
DAILY = 8       # commands to a room in a day; the last TRIES only for "off"
LOST = 60       # minutes not seen: anybody may have been in
UNSEEN_WAIT = 30        # minutes with nobody in before an unseen AC's "off"
TIMEOUT = 4     # seconds a board has to answer
SERVER_ZONES = {"Server rooms"}         # as overview.SERVER_ZONES has them

# The log, for measuring the saving later. ran_min: how long the AC ran on
# after the first command, up to the look that saw it off or the last one that
# saw it on. off_min: how long it was then off because of us, up to the last
# look that read it off -- the minutes it would have run on. Only what a camera
# saw counts, and each minute stands in one row, so both can be added up. In a
# dry run ran_min says how long such an AC runs on when nothing tells it: what
# a live "off" saves is measured against that.
FIELDS = ["time", "room", "event", "command", "mode", "boards", "said", "ac",
          "units_on", "empty_min", "ran_min", "off_min"]


# --------------------------------------------------------------- the rules

def in_windows(windows, now):
    """Whether now falls in the room's private hours: room_loop.is_private,
    which this module cannot import (the loop imports this one)."""
    local = now.astimezone(PKT)
    minute = local.hour * 60 + local.minute
    return any((a <= minute < b) if a <= b else (minute >= a or minute < b)
               for a, b in windows or ())


def facts(room, now, hours=None, spot=None):
    """A Room of the loop, after observe(), as decide() reads it. spot: the
    room's entry in the plan (load_plan); None when no board serves it."""
    on = getattr(room, "ac_units_on", None)
    never = None
    if spot is None:
        never = "no board serves it"
    elif not room.watched_for_waste:
        never = "cooled on purpose, or without an AC"
    elif in_windows(getattr(room, "private", None), now):
        never = "its private hours"
    spot = spot or {}
    return {
        "never": never,
        "status": room.status,
        # nobody in and the AC seen running, both at once (22 Dec: a room
        # empty all night, its AC switched on for the day ten minutes ago)
        "both": room.cooled_minutes(now),
        "wait": room.empty_after,
        "ac": room.ac_state,
        # A room with ACs no camera sees is never read "off" by the loop, only
        # "none that I can read is running" (ac_detect._verdict).
        "quiet": room.ac_state == "off" or (
            room.ac_state is None and on == 0 and bool(spot.get("hidden"))),
        "all_on": bool(on) and on >= spot.get("units", 1),
        "unseen": bool(spot.get("unseen")),
        "empty": room.empty_minutes(now),
        "office": in_operations(now, hours) and not come_back.done(
            room.name, room.empty_since)}


def decide(seen, memo, now):
    """What to do about one room on this pass: (what, why, events, memo).

    seen    the room as the loop knows it now: facts()
    memo    what it was told in this emptiness, and today ({} at first)
    what    NOTHING, "26" or "off"; why, in words
    events  what the log should hear: {"event", "command", "mode", "ran_min",
            "off_min"}
    memo    brought up to now; told() then writes the command into it
    Pure: no clock, no network, no file."""
    at, day = now.timestamp(), now.strftime("%Y-%m-%d")
    m = dict(memo or {})
    m["told"] = [dict(t) for t in m.get("told") or []]
    m["stopped"] = dict(m.get("stopped") or {})
    if m.get("day") != day:
        m["day"], m["today"] = day, 0
    events = []

    def no(why):
        return NOTHING, why, events, m

    def note(event, over=False):
        """A row about the last command. over: the emptiness ends here, or a
        hand has taken the AC back, so its minutes are added up."""
        last = m["told"][-1]
        first = next(t for t in m["told"] if t["c"] == last["c"])
        # an AC that goes off after our "off" went off at that command; one
        # that goes off after anything else was switched off by somebody
        ours = last["c"] == OFF and last["how"] == "sent" \
            and OFF not in m["stopped"]
        ran = off = None
        if event == "seen off":
            ran = (last["at"] if ours else at) - first["at"]
        elif over and m.get("off_last"):
            if ours and not m.get("by_hand"):
                off = m["off_last"] - last["at"]
        elif over and m.get("on_last"):
            ran = m["on_last"] - first["at"]
        events.append({"event": event, "command": last["c"],
                       "mode": "dry" if last["how"] == "dry" else "live",
                       "ran_min": None if ran is None else ran / 60.0,
                       "off_min": None if off is None else off / 60.0})

    def forget(event):
        if m["told"]:
            note(event, over=True)
        for k in ("looks", "on_last", "off_last", "by_hand"):
            m.pop(k, None)
        m["told"], m["stopped"] = [], {}

    def give_up(want, why):
        m["stopped"][want] = why
        note("stopped")
        return no("left alone: " + why)

    if seen["never"]:
        return no(seen["never"])
    if seen["status"] not in ("empty", "occupied"):
        return no("not seen on this pass")
    if m.get("seen") and at - m["seen"] > LOST * 60:
        forget("lost sight")
    m["seen"] = at
    if seen["status"] == "occupied":
        forget("people back")
        return no("somebody is in")

    offs = [t for t in m["told"] if t["c"] == OFF]
    if seen.get("unseen") and seen["ac"] != "on" and not seen["office"] \
            and not m.get("by_hand") \
            and seen["empty"] > max(seen["wait"] or 0, UNSEEN_WAIT) \
            and (not offs or (offs[-1]["how"] == "failed"
                              and len(offs) < TRIES)):
        if m["today"] >= DAILY:
            return no("%d commands today already" % m["today"])
        return OFF, "nobody in for %d min; no camera reads its AC" \
            % seen["empty"], events, m

    if seen["quiet"]:
        if m["told"]:
            fresh, m["off_last"] = not m.get("off_last"), at
            if fresh:
                note("seen off")
        return no("its AC is off")
    if seen["ac"] != "on":
        return no("its AC could not be read")

    # nobody in, and its AC seen running
    if m["told"]:
        m["looks"], m["on_last"] = m.get("looks", 0) + 1, at
        if m.get("off_last") and not m.get("by_hand"):
            note("on again", over=True)
            m["by_hand"] = True
    if m.get("by_hand"):
        return no("left alone: switched on again by hand")
    if not seen["wait"]:
        return no("no empty_after_minutes of its own")
    if not seen["both"] > seen["wait"]:
        return no("nobody in with the AC on for %d min; its limit is %d"
                  % (seen["both"], seen["wait"]))

    want = SOFT if seen["office"] else OFF
    same = [t for t in m["told"] if t["c"] == want]
    if want in m["stopped"]:
        return no("left alone: " + m["stopped"][want])
    if want == SOFT and any(t["c"] == OFF for t in m["told"]):
        return no("told off before the office opened")
    if same:
        last = same[-1]
        ago = (at - last["at"]) / 60.0
        if last["how"] == "dry":
            return no("dry run: said already")
        if want == SOFT and last["how"] == "sent":
            return no("told 26 already; no camera reads the degrees")
        if ago > STILL:
            return give_up(want, "not read for long after it was told")
        if m["looks"] < LOOKS or ago < SETTLE:
            return no("told %d min ago; waiting to see it" % ago)
        if len(same) >= TRIES:
            return give_up(want, "%d tries, %s" % (
                TRIES, "it did not obey" if last["how"] == "sent"
                else last["say"]))
    if want == SOFT and not seen["all_on"]:
        return no("not every AC there is seen running, and 26 would switch "
                  "the others on")
    if m["today"] >= (DAILY if want == OFF else DAILY - TRIES):
        why = "%d commands today already" % m["today"]
        if m.get("limit") != day + want:
            m["limit"] = day + want
            events.append({"event": "limit", "command": want, "mode": None,
                           "ran_min": None, "off_min": None})
        return no(why)
    return want, "nobody in with the AC on for %d min" % seen["both"], \
        events, m


def told(memo, what, how, say, now):
    """The memo with a command written into it. how: "sent" (every output took
    it), "failed" (say: why) or "dry"."""
    return dict(memo, looks=0, today=memo.get("today", 0) + 1,
                told=list(memo.get("told") or []) + [
                    {"c": what, "at": now.timestamp(), "how": how,
                     "say": say}])


# ------------------------------------------------ which board, which room

def _yaml(path):
    with open(path, encoding="utf-8") as fh:
        return yaml.load(fh, Loader=getattr(yaml, "CSafeLoader",
                                            yaml.SafeLoader)) or {}


def read_eyes(path=None):
    """{room: {"units": ACs its cameras can see RUNNING, "hidden": whether it
    has others}}, from ac_units.yaml. A flap with no light of its own is
    never read as running (ac_detect.with_light), so it is not counted,
    unless the unit was seen to shut it when switched off (`flap_runs`)."""
    import ac_detect as ad
    out = {}
    for room, cfg in ad.load_units(path or os.path.join(
            HERE, ad.CONFIG)).items():
        every = ad.all_units(cfg)
        can = [u for u in every if not u.get("unread") and (
            u.get("light") or u.get("flap_runs") or (
                not u.get("needs_light") and (
                    ad.read_by(u) == "display" or ad.FLAP_ALONE_RUNS)))]
        out[room] = {"units": len(can),
                     "hidden": bool(cfg.get("unseen_units"))
                     or len(can) < len(every)}
    return out


def _entry(given):
    """(outputs, unseen) of a room in ir_rooms.yaml: one output, a list of
    them, or {unseen: true, outs: ...}."""
    if isinstance(given, dict) and "outs" in given:
        return _entry(given["outs"])[0], given.get("unseen") is True
    return [given] if isinstance(given, dict) else list(given or []), False


def _unfit(entry, can):
    """Why a room of rooms.yaml may have no board at all, or None. can: ACs a
    camera sees running there, or that are switched off unseen."""
    if entry is None:
        return "no such room in rooms.yaml (letter for letter the same)"
    if entry.get("alert") == "never" or entry.get("zone") in SERVER_ZONES:
        return "cooled on purpose (a server room, or alert: never)"
    if entry.get("ac") == "none":
        return "it has no AC in rooms.yaml"
    if not entry.get("empty_after_minutes"):
        return "it has no empty_after_minutes in rooms.yaml"
    if not can:
        return ("no camera can see an AC running there, so it would never be "
                "told anything")
    return None


def load_plan(path=ROOMS, config=CONFIG, eyes=None):
    """ir_rooms.yaml, checked: (plan, boards, problems).

    plan    {room: {"outs": [(board, output or None)], "units", "hidden",
            "unseen"}}
    boards  {board: address}
    A room with anything wrong about it is left out, and problems says what:
    one wrong line here would switch off somebody else's room."""
    if not os.path.exists(path):
        return {}, {}, []
    try:
        cfg = _yaml(path)
        listed = dict(cfg.get("boards") or {})
        asked = {str(r): _entry(o)
                 for r, o in dict(cfg.get("rooms") or {}).items()}
        unseen = {r for r, (_, u) in asked.items() if u}
        asked = {r: os_ for r, (os_, _) in asked.items()}
        if not all(isinstance(o, dict) for os_ in asked.values()
                   for o in os_) or any(isinstance(a, (dict, list))
                                        for a in listed.values()):
            raise ValueError("another shape than the example's")
    except (yaml.YAMLError, ValueError, TypeError, AttributeError) as e:
        mark = getattr(e, "problem_mark", None)
        return {}, {}, ["it cannot be read%s; compare it with "
                        "ir_rooms.example.yaml" % (
                            " near line %d" % (mark.line + 1) if mark
                            else "")]
    boards = {str(b): str(a or "").replace("http://", "").strip(" /")
              for b, a in listed.items()}
    known = {r["name"]: r for r in _yaml(config).get("rooms") or []}
    eyes = read_eyes() if eyes is None else eyes
    uses = [(str(o.get("board")), o.get("out"))
            for os_ in asked.values() for o in os_]
    twice = {o for o in uses if uses.count(o) > 1}
    same = {b for b, a in boards.items()
            if a and list(boards.values()).count(a) > 1}
    plan, problems = {}, []
    for name, os_ in asked.items():
        can = eyes.get(name) or {}
        units = can.get("units", 0)
        outs = [(str(o.get("board")), o.get("out")) for o in os_]
        wrong = _unfit(known.get(name), units or name in unseen)
        if not wrong and not outs:
            wrong = "no board is given"
        if not wrong and len(outs) > units and name not in unseen:
            wrong = ("%d outputs, but the cameras can see %d AC%s running "
                     "there: give outputs to those only"
                     % (len(outs), units, "" if units == 1 else "s"))
        for board, out in outs if not wrong else []:
            if not boards.get(board):
                wrong = "%s has no address under boards:" % board
            elif board in same:
                wrong = "two boards have the address of %s" % board
            elif out not in (None, 1, 2, 3, 4, 5):
                wrong = "out: is 1 to 5, or left out for a one-AC board"
            elif (board, out) in twice:
                wrong = "%s is given out twice" % spell([(board, out)])
        if wrong:
            problems.append("%s: %s" % (name, wrong))
        else:
            plan[name] = {"outs": outs, "units": units,
                          "hidden": bool(can.get("hidden")),
                          "unseen": name in unseen}
    return plan, boards, problems


def candidates(config=CONFIG, eyes=None, unseen=False):
    """[(room, ACs)] where a board could do something today: before buying.
    unseen: instead, those where only the "off" after the office can be sent,
    their ACs read by no camera."""
    eyes = read_eyes() if eyes is None else eyes
    out = []
    for r in _yaml(config).get("rooms") or []:
        n = (eyes.get(r["name"]) or {}).get("units", 0)
        if not unseen and not _unfit(r, n):
            out.append((r["name"], n))
        elif unseen and not n and not _unfit(r, True):
            out.append((r["name"], int(r.get("ac_count") or 0)
                        or len(r.get("ac_tons") or []) or 1))
    return out


def spell(outs):
    """"Blue corridor 1+2", for the log and the screen."""
    by = {}
    for board, out in outs:
        by.setdefault(board, []).append(out)
    return ", ".join((b + " " + "+".join(str(x) for x in o if x)).strip()
                     for b, o in by.items())


# -------------------------------------------------------------- the boards

SILENT = "board not answering"
STRANGER = "something else answers at its address"


def ask(address, path, query=None, timeout=TIMEOUT):
    """One GET to a board: (status, its JSON or None); (None, None) when it
    does not answer. Never raises, and never says what was asked: the key is
    in it. http.client, so that no proxy or redirect carries the key away."""
    conn = None
    try:
        conn = http.client.HTTPConnection(address, timeout=timeout)
        conn.request("GET", path + ("?" + urlencode(query) if query else ""))
        answer = conn.getresponse()
        status, raw = answer.status, answer.read(20000)
    except Exception:                                       # noqa: BLE001
        let_pass.note()
        return None, None
    finally:
        if conn is not None:
            conn.close()
    try:
        return status, json.loads(raw.decode("utf-8", "replace"))
    except ValueError:
        return status, None


def who_is(board, address, timeout=TIMEOUT):
    """({output: codes learnt}, None) or (None, why). A one-AC board
    (ir_blaster.ino) has the single output None.

    Asked before every command, without the key: an address that DHCP has
    given to another board would switch off another room (5 Dec: two recorders
    moved, and one was locked with the other's password)."""
    status, d = ask(address, "/state", timeout=timeout)
    if status is None:
        return None, SILENT
    if status != 200 or not isinstance(d, dict) or "room" not in d:
        return None, STRANGER
    if d["room"] != board:
        return None, "the board there calls itself %r" % str(d["room"])[:40]
    try:
        if "outputs" in d:
            return {int(o["out"]): list(o.get("learned") or [])
                    for o in d["outputs"]}, None
        return {None: list(d.get("learned") or [])}, None
    except (TypeError, ValueError, KeyError):
        return None, STRANGER


def send(address, out, what, key, timeout=TIMEOUT):
    """One command to one output: (did the board take it, in words)."""
    query = {"c": what, "key": key}
    if out is not None:
        query["out"] = out
    status, d = ask(address, "/send", query, timeout)
    if status is None:
        return False, SILENT
    if status == 200 and isinstance(d, dict) and d.get("ok") is True:
        return True, "sent"
    if status == 403:
        return False, "board refused the key"
    if status == 404:
        return False, "%s not learnt yet" % WORDS[what]
    return False, "board could not send it"


def send_all(board, address, jobs, key, timeout=TIMEOUT):
    """One board's jobs [(room, out, what)] one after the other: [(room, taken,
    in words)]. A board that has stopped answering is not asked again on this
    pass, so it costs one timeout, not one for each room."""
    learnt, why = who_is(board, address, timeout)
    results = []
    for room, out, what in jobs:
        ok = False
        if why:
            say = why
        elif out not in learnt:
            say = "the board has no output %s" % out if out else \
                "which output? (out: in ir_rooms.yaml)"
        elif what not in learnt[out]:
            say = "%s not learnt yet" % WORDS[what]
        else:
            ok, say = send(address, out, what, key, timeout)
            if say == SILENT:
                why = SILENT
        results.append((room, ok, say))
    return results


def give(jobs, plan, boards, key, timeout=TIMEOUT):
    """[(room, what)] to the boards, each board on a thread of its own:
    {room: ("sent" or "failed", in words)}. A room is "sent" only when every
    output of it took the command."""
    if not key:
        return {room: ("failed", "IR_KEY is not in .env") for room, _ in jobs}
    by_board = {}
    for room, what in jobs:
        for board, out in plan[room]["outs"]:
            by_board.setdefault(board, []).append((room, out, what))
    if not by_board:
        return {}
    with ThreadPoolExecutor(max_workers=min(8, len(by_board))) as pool:
        done = list(pool.map(lambda b: send_all(
            b, boards[b], by_board[b], key, timeout), by_board))
    out = {}
    for room, ok, say in [r for results in done for r in results]:
        if ok:
            out.setdefault(room, ("sent", say))
        else:
            out[room] = ("failed", say)
    return out


# ------------------------------------------------------ words, log, memory

def _when(room, now):
    """"46 min (since 20:02)", as alerts.room_brief says it."""
    since = alerts.episode_of(room)
    if since is None:
        return ""
    return "%s%s (since %s)" % (alerts.DOT, alerts.spell_wait(
        (now - since).total_seconds() / 60.0), since.strftime("%H:%M"))


def brief(room, now, what, how, say, again=False):
    """One command for Slack, in one line (alerts.brief's style)."""
    if how == "dry":
        icon, text = "memo", "dry run: would tell its AC %s" % WORDS[what]
    elif how == "failed":
        icon, text = "warning", "%snobody in, %s not sent: %s" % (
            "AC ON, " if room.ac_state == "on" else "", WORDS[what], say)
    elif again:
        icon, text = "satellite_antenna", "AC still ON, told %s again" \
            % WORDS[what]
    else:
        icon, text = "satellite_antenna", "nobody in, AC told %s" \
            % WORDS[what]
    if how != "failed" and room.ac_state != "on":
        text += " (no camera reads it)"
    return ":%s: *%s*%s%s%s" % (icon, room.name, alerts.DOT, text,
                                _when(room, now))


def brief_stopped(room, why):
    """Tried and given up, or the day's limit reached: now a person has to."""
    return ":warning: *%s*%sAC ON, nobody in%s%s%sswitch it off by hand" % (
        room.name, alerts.DOT, alerts.DOT, why, alerts.DOT)


def write_rows(rows, now, folder=FOLDER):
    """Into ir/<date>.csv; False when it could not be written (open in Excel,
    or no room on the disk), which stops nothing."""
    if not rows:
        return True
    try:
        os.makedirs(folder, exist_ok=True)
        path = os.path.join(folder, now.strftime("%Y-%m-%d") + ".csv")
        new = not os.path.exists(path)
        with open(path, "a", newline="", encoding="utf-8") as fh:
            w = csv.DictWriter(fh, FIELDS)
            if new:
                w.writeheader()
            for row in rows:
                w.writerow({k: "" if row.get(k) is None else
                            "%.0f" % row[k] if k.endswith("_min")
                            else row[k] for k in FIELDS})
        return True
    except OSError:
        print(">> AC remotes: the log could not be written (is it open?)")
        return False


def load_memory(folder=FOLDER, live=None):
    """{room: memo}. A dry run's memory is not the live one's: what it "told"
    a room was never sent. live None takes whichever is there (--check)."""
    try:
        with open(os.path.join(folder, "memory.json"),
                  encoding="utf-8") as fh:
            d = json.load(fh)
        if live is None or d.get("live") == live:
            return {r: m for r, m in d["rooms"].items()
                    if isinstance(m, dict)}
    except (OSError, ValueError, KeyError, AttributeError):
        pass
    return {}


def save_memory(memory, live, folder=FOLDER):
    path = os.path.join(folder, "memory.json")
    try:
        os.makedirs(folder, exist_ok=True)
        with open(path + ".tmp", "w", encoding="utf-8") as fh:
            json.dump({"live": live, "rooms": memory}, fh, indent=1)
        os.replace(path + ".tmp", path)
    except OSError:
        print(">> AC remotes: the memory could not be written")


# ---------------------------------------------------------------- the loop

def is_live():
    """Only IR_LIVE=1 is live; unset, 0 or anything else is a dry run."""
    return (os.getenv("IR_LIVE") or "").strip() == "1"


def the_key():
    return (os.getenv("IR_KEY") or "").strip()


class Step:
    """The loop's hook, called once after every pass."""

    def __init__(self, config=CONFIG, path=ROOMS, folder=FOLDER, live=None,
                 key=None, timeout=TIMEOUT, eyes=None):
        self.live = is_live() if live is None else live
        self.key = the_key() if key is None else key
        self.folder, self.timeout = folder, timeout
        self.memory, self.plan, self.boards = {}, {}, {}
        self.unwritten = []         # rows kept while the log is open elsewhere
        try:
            self.plan, self.boards, problems = load_plan(path, config, eyes)
        except Exception as e:                              # noqa: BLE001
            let_pass.note()
            problems = ["it could not be loaded (%s)" % type(e).__name__]
        for p in problems:
            print("!! ir_rooms.yaml: %s" % p)
        if not self.plan:
            return
        self.memory = {r: m for r, m in load_memory(folder, self.live).items()
                       if r in self.plan}
        print(">> AC remotes: %s; %d room(s) on %d board(s)" % (
            "LIVE" if self.live else "a dry run, nothing is sent (IR_LIVE=1 "
            "in .env and a restart to send)", len(self.plan),
            len({b for s in self.plan.values() for b, _ in s["outs"]})))
        if self.live and not self.key:
            print("!! AC remotes: IR_KEY is not in .env, so no board will "
                  "take a command")

    def __call__(self, rooms, now, hours=None):
        """Decide, send, write down. Returns the lines for Slack, "" when
        nothing was done; it sends nothing to Slack itself. Never raises."""
        if not self.plan:
            return ""
        try:
            return self._pass(rooms, now, hours)
        except Exception as e:                              # noqa: BLE001
            print(">> AC remotes: %s" % type(e).__name__)
            return ""

    def _pass(self, rooms, now, hours):
        rows, lines, jobs = [], [], []

        def row(room, **more):
            rows.append(dict(
                {"time": now.strftime("%Y-%m-%d %H:%M:%S"), "room": room.name,
                 "boards": spell(self.plan[room.name]["outs"]),
                 "ac": room.ac_state, "units_on": room.ac_units_on,
                 "empty_min": room.empty_minutes(now)}, **more))
        for room in rooms:
            spot = self.plan.get(room.name)
            if spot is None:
                continue
            try:
                what, why, events, memo = decide(
                    facts(room, now, hours, spot),
                    self.memory.get(room.name), now)
            except Exception as e:                          # noqa: BLE001
                # a memory of another shape: that room alone starts afresh
                print(">> AC remotes: %s skipped once (%s)"
                      % (room.name, type(e).__name__))
                self.memory.pop(room.name, None)
                continue
            memo["why"] = "%s, %s" % (now.strftime("%d %b %H:%M"), why)
            self.memory[room.name] = memo
            for e in events:
                row(room, said=why if e["event"] in ("stopped", "limit")
                    else None, **e)
                if e["event"] in ("stopped", "limit"):
                    lines.append(brief_stopped(
                        room, why.replace("left alone: ", "")))
            if what != NOTHING:
                jobs.append((room, what))
        if self.live:
            results = give([(r.name, w) for r, w in jobs], self.plan,
                           self.boards, self.key, self.timeout)
        else:
            results = {r.name: ("dry", "dry run") for r, _ in jobs}
        for room, what in jobs:
            how, say = results[room.name]
            memo = self.memory[room.name]
            again = any(t["c"] == what and t["how"] == "sent"
                        for t in memo["told"])
            self.memory[room.name] = told(memo, what, how, say, now)
            row(room, event={"dry": "would send", "failed": "not sent"}.get(
                how, "sent again" if again else "sent"), command=what,
                mode="live" if self.live else "dry", said=say)
            lines.append(brief(room, now, what, how, say, again))
        save_memory(self.memory, self.live, self.folder)
        self.unwritten += rows
        if write_rows(self.unwritten, now, self.folder):
            self.unwritten = []
        return "\n".join(lines)


# ----------------------------------------------------------------- by hand

def check(path=ROOMS, config=CONFIG, folder=FOLDER, key=None, eyes=None,
          timeout=TIMEOUT):
    """--check: every board, whether it answers and takes the key, and what
    each output has learnt. No AC hears anything. 0 when all is well."""
    key = the_key() if key is None else key
    print("The loop's remotes are %s." % (
        "LIVE" if is_live() else "in a DRY RUN (IR_LIVE is not 1 in .env)"))
    if not os.path.exists(path):
        print("No ir_rooms.yaml yet: copy ir_rooms.example.yaml to it and "
              "fill it in.\nRooms where a board can do something today, and "
              "the ACs a camera can see running there:")
        for room, n in candidates(config, eyes):
            print("   %d  %s" % (n, room))
        print("Rooms whose ACs no camera reads: only the off after the office "
              "(unseen: true):")
        for room, n in candidates(config, eyes, unseen=True):
            print("   %d  %s" % (n, room))
        return 1
    plan, boards, problems = load_plan(path, config, eyes)
    for p in problems:
        print("!! ir_rooms.yaml: %s" % p)
    bad = len(problems)
    if len(key) < 8:
        print("!! IR_KEY in .env is missing or under 8 characters: every "
              "board will refuse the loop")
        bad += 1
    for board, address in boards.items():
        learnt, why = who_is(board, address, timeout)
        print("\n%s  (%s)" % (board, address or "no address"))
        if why:
            print("   !! %s" % why)
            bad += 1
            continue
        if len(key) >= 8:
            # "check" is no code: a board that takes the key says "not learnt"
            # (404), one that does not says 403 -- and no AC hears anything
            status, _ = ask(address, "/send",
                            {"c": "check", "out": 1, "key": key}, timeout)
            print("   answers, and %s the key" % (
                "takes" if status == 404 else "REFUSES"))
            bad += status != 404
        for out, codes in learnt.items():
            room = next((r for r, s in plan.items()
                         if (board, out) in s["outs"]), None)
            missing = [WORDS[c] for c in (OFF, SOFT) if room
                       and c not in codes]
            print("   %s%-28s learnt: %s%s" % (
                "output %d  " % out if out else "", room or "(no room)",
                ", ".join(WORDS.get(c, str(c)) for c in codes) or "nothing",
                "   !! still to learn: " + ", ".join(missing)
                if missing else ""))
            bad += len(missing)
        for room, out in [(r, o) for r, s in plan.items()
                          for b, o in s["outs"] if b == board
                          and o not in learnt]:
            print("   !! %s: %s" % (room, "the board has no output %s" % out
                                    if out else "out: is missing"))
            bad += 1
    memory = load_memory(folder)
    if plan:
        print("\nWhat the loop last thought of each room:")
    for room in plan:
        print("   %s: %s" % (room, (memory.get(room) or {}).get(
            "why", "not looked at yet")))
    return 1 if bad else 0


def by_hand(name, what, path=ROOMS, config=CONFIG, folder=FOLDER, key=None,
            eyes=None, timeout=TIMEOUT, now=None):
    """--send: one command now, dry run or not -- a person asked for it."""
    key = the_key() if key is None else key
    plan, boards, problems = load_plan(path, config, eyes)
    room = next((r for r in plan if r.lower() == name.strip().lower()), None)
    if room is None:
        for p in problems:
            print("!! ir_rooms.yaml: %s" % p)
        print("No board serves %r. Rooms with one: %s" % (
            name, ", ".join(plan) or "none"))
        return 1
    how, say = give([(room, what)], plan, boards, key, timeout)[room]
    now = now or datetime.now(PKT)
    write_rows([{"time": now.strftime("%Y-%m-%d %H:%M:%S"), "room": room,
                 "event": "by hand" if how == "sent" else "by hand, not sent",
                 "command": what, "mode": "hand", "said": say,
                 "boards": spell(plan[room]["outs"])}], now, folder)
    print("%s: %s %s" % (room, WORDS[what], "sent. Look at the AC."
                         if how == "sent" else "NOT sent: " + say))
    return 0 if how == "sent" else 1


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--check", action="store_true",
                    help="list the boards and whether they answer")
    ap.add_argument("--send", nargs=2, metavar=("ROOM", "COMMAND"),
                    help="off, 26 or 24 to a room's AC, sent at once")
    args = ap.parse_args(argv)
    from dotenv import load_dotenv
    load_dotenv(os.path.join(HERE, ".env"))
    if args.send:
        if args.send[1] not in CODES:
            ap.error("the command is one of: " + ", ".join(CODES))
        return by_hand(*args.send)
    if args.check:
        return check()
    ap.print_help()
    return 0


if __name__ == "__main__":
    sys.exit(main())
