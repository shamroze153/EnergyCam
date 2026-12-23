"""Time at the desk, employee by employee, from the loop's seat notes.

Shamroze, 23 Nov: "employee productivity -- 4-5 people, how much of the day
at the computer, in meetings, in the cafeteria..." (HR approved monitoring
a handful of people). This is the first, honest part of it: a desk the
loop sees somebody at, pass by pass, and what that adds up to in a day.

What it knows and what it does not:

  * the loop notes every counted person's place in the picture
    (seats/<date>.csv, room_loop.note_seats). A note within a desk's reach
    in a pass is "at the desk" for that pass; no note is "away";
  * a pass the loop never made (the laptop asleep, the loop stopped) is
    "not watched" -- never "away";
  * one pass alone without a note, between two with one, is the detector
    missing a sitter for a moment (a head down, an arm across), not a
    break: it is counted at the desk. Two or more in a row are away;
  * each employee is followed at their own desk (Shamroze, 23 Nov:
    "particular employees, not departments"); the camera sees the desk,
    not a face, so a colleague sitting there would be counted too -- the
    frames checked by eye are what say it is the same person. It cannot
    yet say where somebody went when away -- that needs the same person
    found on the other cameras, the next stage.

Which employee, at which desk, under which code lives in progress.yaml --
on this machine only (git-ignored); a name, if one is ever given, stays
there and on the password-protected page. The results are worked out
when asked for and never written anywhere.

No Streamlit and no database here: notes and passes in, figures out.
"""
import os
from datetime import datetime, timedelta

import pandas as pd
import yaml

import day_rows
import let_pass
import one_look

CONFIG = "progress.yaml"
SEATS = "seats"
CYCLES = "cycles.csv"

# A note is at a desk when its box's bottom is this close to the desk's
# point: a share of the frame's width, or of the person's own box height
# where that is more (seat_map's rule, 13 Nov -- near a camera a sitter is
# big and the bottom of the box wanders with them).
SEAT_RADIUS = 0.035
SEAT_REACH = 0.3

# The day's span for first-in and last-out: a note before this is the
# night's or the cleaners' early round (a guard, a cleaner; Who comes when
# leaves those rounds out too), not the start of somebody's day. 23 Nov:
# from 7, one desk had "in" before 08:00 and then nobody for three hours.
DAY_FROM = 8

# An away stretch at least this long is a break worth listing.
BREAK_MIN = 15

# A note on the desk counts only at this score or more (the loop notes
# everything from 0.25). 24 Nov, against 105 frames checked by eye: 0.25
# and 0.35 both 95.2%, 0.30 96.2% -- it drops a turned, empty chair (P1's
# at 20:28, 0.29) and keeps a dim sitter (P5 at 19:41, 0.32).
DESK_MIN_SCORE = 0.30

# A pass longer than this is the laptop asleep in the middle of it (17 Nov
# 19:56 to 18 Nov 10:33 is one "pass" in cycles.csv), not a look at the
# desk: it is left out, unwatched. room_loop.stale_pass draws the same line.
MAX_PASS_MIN = 30


def load(path=CONFIG):
    """progress.yaml: {"people": [...], "stages": [...], ...}; {} if none."""
    if not os.path.exists(path):
        return {}
    with open(path, encoding="utf-8-sig") as fh:    # a BOM from PowerShell
        return yaml.safe_load(fh) or {}


def passes(day, path=CYCLES):
    """The loop's passes on `day` (YYYY-MM-DD): a frame of start, end --
    and, read from the recorders' recordings afterwards (replay_day.py),
    passes of one camera each (`camera` "nvr4:23"; the loop's are None:
    every camera). timeline() keeps a person's own cameras' only."""
    out = pd.DataFrame(columns=["start", "end", "camera"])
    if os.path.exists(path):
        c = _read_once("cycles", [path], lambda: pd.read_csv(path))
        end = pd.to_datetime(c["time"])
        keep = end.dt.strftime("%Y-%m-%d") == day
        out = pd.DataFrame({"end": end[keep]})
        out["start"] = out["end"] - pd.to_timedelta(
            c.loc[keep, "seconds"].astype(float), unit="s")
        out = out[(out["end"] - out["start"])
                  <= pd.Timedelta(minutes=MAX_PASS_MIN)]
        out["camera"] = None
    cols = ["start", "end", "camera"]
    u = unread(day) if path == CYCLES else None
    if u is not None and not out.empty:
        # 3 Dec: the cameras each loop pass could not read (a recorder off the
        # network), so timeline() leaves the pass out of their desks' days
        at = pd.DatetimeIndex(u["at"])
        cam = list(u["camera"])
        sets = []
        for s, e in zip(out["start"], out["end"]):
            lo = at.searchsorted(pd.Timestamp(s), side="right")
            hi = at.searchsorted(pd.Timestamp(e), side="right")
            sets.append(frozenset(cam[lo:hi]))
        out["unread"] = sets
        cols.append("unread")
    out = _each_to_the_next(out)
    rp = os.path.join(SEATS, REPLAY, "%s_passes.csv" % day)
    if path == CYCLES and os.path.exists(rp):
        r = pd.read_csv(rp)
        r["start"], r["end"] = pd.to_datetime(r["start"]), \
            pd.to_datetime(r["end"])
        out = pd.concat([out, r[["start", "end", "camera"]]],
                        ignore_index=True)
    out = out.sort_values("end").reset_index(drop=True)
    if "unread" in cols:
        out["unread"] = [s if isinstance(s, frozenset) else frozenset()
                         for s in out["unread"]]
    return out[cols]


# The loop does other work between two passes. In November that was a few
# seconds; from 7 December three or four minutes, and all that leans on one
# pass touching the next stopped working with nothing said: a look with
# nobody found between two at the desk was no longer looked at again, one
# surely right but scored under LONE_SURE was let go as somebody passing, and
# the minutes between were nobody's -- hours at a desk came out at about 60 in
# 100 (23 Dec, by eye: docs/truth.md). So a pass stands from the end of the
# one before it, where that is this near; further apart, the loop had stopped.
BETWEEN = pd.Timedelta(minutes=10)


def _each_to_the_next(looked):
    """The loop's passes, each begun where the one before it ended."""
    if len(looked) < 2:
        return looked
    looked = looked.sort_values("end")
    before = looked["end"].shift()
    near = (looked["start"] > before) & (looked["start"] - before <= BETWEEN)
    return looked.assign(start=looked["start"].where(~near, before))


REPLAY = "replay"        # seats/replay/<day>.csv, <day>_passes.csv
UNREAD = "unread"        # seats/unread/<day>.csv (room_loop.note_unread)


def unread(day, folder=None):
    """Every camera a loop pass could not read on `day`, as a frame of at
    (time) and camera ("xvr3:5"), in time order; None with no file (a day
    before 3 Dec, or nothing unread)."""
    p = os.path.join(folder or SEATS, UNREAD, "%s.csv" % day)
    if not os.path.exists(p):
        return None
    try:
        u = pd.read_csv(p)
    except (OSError, ValueError):
        return None
    if u.empty:
        return None
    u["at"] = pd.to_datetime(day + " " + u["time"].astype(str),
                             errors="coerce")
    u = u.dropna(subset=["at"])
    u["camera"] = u["recorder"].astype(str) + ":" + \
        u["channel"].astype(int).astype(str)
    return u.sort_values("at").reset_index(drop=True)[["at", "camera"]]


_READ = {}


def _stamps(paths):
    """The files as they stand: ((path, time, size), ...)."""
    out = []
    for p in paths:
        s = one_look.stat(p)
        out.append((p, s.st_mtime_ns, s.st_size) if s else (p, None, None))
    return tuple(out)


def _read_once(kind, paths, make):
    """make() once for a set of files as they stand now (time and size):
    a board of 67 people read each day's files once per person and per
    look -- 499 reads of the same activity files, 15 of the build's 84 s
    (26 Nov). A file the loop has written to since is read again. A copy
    each time, so no caller changes another's."""
    key = (kind, _stamps(paths))
    got = _READ.get(key)
    if got is None:
        got = make()
        if len(_READ) > 400:
            _READ.clear()
        _READ[key] = got
    return got.copy()


# A finished day's record is worked out from files that change no more, and was
# worked out again every time: the board (163 people, 11 days) with every
# publish, and every desk (284) every hour. 22 Dec, 12:19: nine minutes for the
# desks alone, between two passes. Each is kept beside what it was made of --
# the day's files as they stand, the desk's place that day, its neighbours --
# and worked out again when any of it differs: a replay, a new name, a desk
# found beside it (desks_by: settle.py shares a camera's people out among all
# its desks; until 23 Dec, 12:50, a person's days did not say so, and 136 of
# 2,295 kept were not what the same files gave). New code (RULES) starts afresh.
MEMO = os.path.join("progress", "day_memo.pkl")
MEMO_DAYS = 45
_memo = {"path": None, "kept": None, "changed": False}
# of a person, what says nothing of where they were on a day
NOT_OF_A_DAY = {"seat_days", "name", "employee_id", "role", "why", "how",
                "assigned", "proof", "check"}


def _rules():
    """A digest of the code that works a day out."""
    import hashlib
    h = hashlib.sha1()
    here = os.path.dirname(os.path.abspath(__file__))
    for f in ("progress_data.py", "desks_data.py", "settle.py"):
        try:
            with open(os.path.join(here, f), "rb") as fh:
                h.update(fh.read().replace(b"\r\n", b"\n"))
        except OSError:
            pass
    return h.hexdigest()


# As this process has it, not as the file stands when a day is written down: a
# loop still running the old code marked its days as the new one's.
RULES = _rules()


def day_files(day, folder=SEATS, activity=None):
    """The files a day's records are read from, as they stand."""
    return _stamps([os.path.join(folder, "%s.csv" % day),
                    os.path.join(folder, REPLAY, "%s.csv" % day),
                    os.path.join(folder, REPLAY, "%s_passes.csv" % day),
                    os.path.join(folder, UNREAD, "%s.csv" % day),
                    os.path.join(activity or ACTIVITY, "%s.csv" % day),
                    os.path.join(ACTIVITY, "review_%s.csv" % day)])


def _memo_kept():
    """{(kind, day, code): (digest, record)}, from MEMO the first time."""
    if _memo["path"] != MEMO or _memo["kept"] is None:
        import pickle
        kept = {}
        try:
            with open(MEMO, "rb") as fh:          # this laptop's own file
                got = pickle.load(fh)
            if got.get("rules") == RULES:
                kept = got["kept"]
        except Exception:                                   # noqa: BLE001
            let_pass.note()
            kept = {}
        _memo.update(path=MEMO, kept=kept, changed=False)
    return _memo["kept"]


def kept_day(kind, day, code, made_of, work):
    """work()'s record (a dict) of a finished day, or the one kept from
    exactly the same things (made_of). A copy each time."""
    import hashlib
    kept = _memo_kept()
    h = hashlib.sha1(repr(made_of).encode("utf-8")).hexdigest()
    got = kept.get((kind, day, code))
    if got is None or got[0] != h:
        got = (h, work())
        kept[(kind, day, code)] = got
        _memo["changed"] = True
    return dict(got[1])


def memo_save(now=None):
    """MEMO written when anything new was kept; days past MEMO_DAYS go."""
    if not _memo["changed"] or _memo["kept"] is None:
        return False
    import pickle
    import time
    since = ((now or datetime.now()) - timedelta(days=MEMO_DAYS)).strftime(
        "%Y-%m-%d")
    for k in [k for k in _memo["kept"] if k[1] < since]:
        del _memo["kept"][k]
    path = _memo["path"]
    try:
        os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
        tmp = "%s.%d.tmp" % (path, os.getpid())
        with open(tmp, "wb") as fh:
            pickle.dump({"rules": RULES, "kept": _memo["kept"]}, fh,
                        protocol=pickle.HIGHEST_PROTOCOL)
        for left in range(10, -1, -1):
            try:
                os.replace(tmp, path)
                break
            except PermissionError:
                if not left:
                    raise
                time.sleep(0.3)
    except OSError:
        return False                    # worked out again next time
    _memo["changed"] = False
    return True


def notes(day, folder=SEATS):
    """The day's seat notes, with a timestamp column `at` -- the loop's,
    and those replay_day.py read from the recordings afterwards."""
    kind = "notes" if folder != SEATS else ("notes", repr(_desks_now()))
    return _read_once(kind, [os.path.join(folder, "%s.csv" % day),
                                os.path.join(folder, REPLAY, "%s.csv" % day)],
                      lambda: _notes(day, folder))


def _notes(day, folder=SEATS):
    parts = []
    path = os.path.join(folder, "%s.csv" % day)
    if os.path.exists(path):
        parts.append(pd.read_csv(path))
    rp = os.path.join(folder, REPLAY, "%s.csv" % day)
    if folder == SEATS and os.path.exists(rp):
        parts.append(pd.read_csv(rp))
    if not parts:
        return pd.DataFrame()
    d = pd.concat(parts, ignore_index=True)
    d["at"] = pd.to_datetime(day + " " + d["time"])
    d = d.sort_values("at").reset_index(drop=True)
    if folder != SEATS:
        return d
    try:
        import settle                  # who sits there, though the foot of
        return settle.settle(d, _desks_now(), SEAT_RADIUS, SEAT_REACH)
    except Exception:                                       # noqa: BLE001
        let_pass.note()                # their box is not where it was
        return d


def _desks_now():
    """The desks as last found (desks_data.OUT, this laptop's): [{code,
    recorder, channel, seat}]."""
    path = os.path.join("progress", "desks.csv")
    if not one_look.there(path):
        return []

    def read():
        d = pd.read_csv(path, usecols=["code", "recorder", "channel", "x",
                                       "y"]).dropna()
        return [{"code": r.code, "recorder": r.recorder,
                 "channel": int(r.channel), "seat": [float(r.x), float(r.y)]}
                for r in d.drop_duplicates("code", keep="last").itertuples()]
    return one_look.kept(("desks", path),
                         lambda: _read_once("desks", [path], read))


def desks_by(person):
    """The desks on the cameras that see this person's, which that camera's
    people are shared out among (settle.py): part of what their day is made
    of."""
    cams = {(str(person.get("recorder")), int(person.get("channel") or 0))}
    cams |= {(str(a[0]), int(a[1])) for a in person.get("also") or []}
    return one_look.kept(("desks by", frozenset(cams)), lambda: [
        (d["code"], d["seat"]) for d in _desks_now()
        if (str(d["recorder"]), d["channel"]) in cams])


def reach(person, cam_notes):
    """How far from the desk's point a note may be, in the camera's pixels."""
    if person.get("reach"):
        return float(person["reach"])
    width = float(cam_notes["frame_w"].iloc[0]) if len(cam_notes) else 1920.0
    height = float(cam_notes["h"].median()) if len(cam_notes) else 0.0
    return max(SEAT_RADIUS * width, SEAT_REACH * height)


HINT_SCORE = 0.25               # a note this sure is a hint (desk_notes, hints)


def _of_camera(day_notes, recorder, channel):
    """One camera's notes; while a board is made (one_look) the day's are
    parted by camera once, not looked through for each desk."""
    if not one_look.on():
        return day_notes[(day_notes["recorder"] == recorder)
                         & (day_notes["channel"] == channel)]
    by = one_look.kept(("cameras", id(day_notes)), lambda: (day_notes, dict(
        list(day_notes.groupby(["recorder", "channel"], sort=False)))))[1]
    got = by.get((recorder, channel))
    return day_notes.iloc[0:0] if got is None else got


def desk_notes(person, day_notes, min_score=None, hints=False):
    """The notes that fall on this person's desk: within reach of the
    desk's point, and scoring at least `min_score` (DESK_MIN_SCORE).

    The reach is each note's own: a share of the frame's width, or of that
    box's height where that is more (as desk_activity.employee). 24 Nov,
    checked by eye: P1 leaning over his desk, near the camera, had a box
    300 px tall ending 71-78 px from the desk's point -- outside the 67 px
    the camera's middling box allowed, so four passes of him at work read
    "away".

    hints: with those that are only a hint of somebody there as well --
    settle's weak ones and the scores from HINT_SCORE to `min_score`."""
    if day_notes is None or day_notes.empty:
        return day_notes.iloc[0:0] if day_notes is not None else None
    # The same desk seen by another camera too (`also: [[recorder, channel,
    # x, y], ...]`): 24 Nov, a Basement desk at the far end of one camera,
    # its sitter's back a head over a chair, faces the next camera -- the
    # two together saw her where one alone missed two passes in three.
    if person.get("also"):
        parts = [desk_notes(dict(person, also=None), day_notes, min_score,
                            hints)]
        for alt in person["also"]:
            rec, ch, x, y = alt[:4]
            parts.append(desk_notes(dict(person, also=None, recorder=rec,
                                         channel=int(ch), seat=[x, y],
                                         reach=None), day_notes, min_score,
                                    hints))
        parts = [p for p in parts if p is not None and len(p)]
        return pd.concat(parts) if parts else day_notes.iloc[0:0]
    min_score = DESK_MIN_SCORE if min_score is None else min_score
    cam = _of_camera(day_notes, person["recorder"], int(person["channel"]))
    if "score" in cam.columns and min_score > 0:
        cam = cam[cam["score"] >= (min(HINT_SCORE, min_score) if hints
                                   else min_score)]
    if "weak" in cam.columns and not hints:
        cam = cam[~cam["weak"].astype(bool)]
    if cam.empty:
        return cam
    x, y = (float(v) for v in person["seat"])
    if person.get("reach"):
        r = float(person["reach"])
    else:
        width = float(cam["frame_w"].iloc[0])
        r = (SEAT_REACH * cam["h"].to_numpy(float)).clip(
            min=SEAT_RADIUS * width)
    if "fx" in cam.columns:                                # settle.py
        fx, fy = cam["fx"].to_numpy(float), cam["fy"].to_numpy(float)
    else:
        fx = cam["cx"].to_numpy(float)
        fy = cam["cy"].to_numpy(float) + cam["h"].to_numpy(float) / 2.0
    return cam[((fx - x) ** 2 + (fy - y) ** 2) <= r * r]


def at_desk(person, day_notes, min_score=None):
    """The times of the notes that fall on this person's desk."""
    notes_ = desk_notes(person, day_notes, min_score)
    return [] if notes_ is None or notes_.empty else sorted(notes_["at"])


# ---- the desk they were at THAT day (21 Dec, seat_days.py): a desk has one
# name, its people move about. seat_days.csv says which desks' faces were
# whose on each day; the person's day is then read there.
SEAT_DAYS = os.path.join("people", "seat_days.csv")     # local, never in git
SECOND = os.path.join("people", "desk_second.csv")      # desk_face_name
SAME_SEAT = 60.0                # px: two codes this close are one place
SLOT = "6min"
CLASH, CLASH_LEAST = 0.10, 2    # slots both taken by two different people
TAKEN_SHARE = 0.80              # the owner's desk was somebody else's that day


def seat_days(path=None):
    """[{day, code, employee_id, strength, share}] as seat_days.py wrote
    them ([] without the file)."""
    path = path or SEAT_DAYS
    if not os.path.exists(path):
        return []
    try:
        d = pd.read_csv(path, dtype=str)
        return [{"day": r["day"], "code": r["code"],
                 "employee_id": r["employee_id"],
                 "strength": float(r["score"]) * float(r["pics"]),
                 "share": float(r["share"])}
                for r in d.to_dict("records")]
    except Exception:                                       # noqa: BLE001
        let_pass.note()
        return []


def second_desks(path=None):
    """{employee code: [second desk code]} (desk_face_name.write_second)."""
    import attendance
    path = path or SECOND
    out = {}
    if os.path.exists(path):
        try:
            for r in pd.read_csv(path, dtype=str).to_dict("records"):
                out.setdefault(attendance.code(r["employee_id"]),
                               []).append(r["second"])
        except Exception:                                   # noqa: BLE001
            let_pass.note()
            return {}
    return out


def on_day(person, day):
    """The person with the desk(s) they were at on `day`, where that was
    not (only) the desk named for them (with_seat_days). Pure."""
    s = (person.get("seat_days") or {}).get(str(day))
    return dict(person, **s) if s else person


def _near(a, b):
    return a[0] == b[0] and int(a[1]) == int(b[1]) and \
        (float(a[2]) - float(b[2])) ** 2 + (float(a[3]) - float(b[3])) ** 2 \
        <= SAME_SEAT ** 2


def two_people(a, b, day_notes):
    """True where the desks a and b ((recorder, channel, x, y)) were taken
    at the same time by two different boxes: not one person's."""
    got = []
    for s in (a, b):
        n = desk_notes({"recorder": s[0], "channel": int(s[1]),
                        "seat": [s[2], s[3]]}, day_notes)
        if n is None or not len(n):
            return False
        got.append(n)
    slots = [set(n["at"].dt.floor(SLOT)) for n in got]
    shared = set(got[0].index) & set(got[1].index)
    alone = [set(n[~n.index.isin(shared)]["at"].dt.floor(SLOT)) for n in got]
    both = len(alone[0] & alone[1])
    return both > max(CLASH_LEAST, CLASH * min(len(s) for s in slots))


def with_seat_days(person, employee_id, rows, seat_of, notes_of, files=None):
    """The person with "seat_days": {day: what on_day puts in place of
    their desk}. rows: seat_days(); seat_of: {code: (recorder, channel, x,
    y, room)}; notes_of(day): that day's seat notes; files(day): what a
    finished day is read from, so that its answer may be kept (kept_day).

    A day their face was at another desk is read there -- and at their own
    too, unless the two were taken at the same time (then their own was
    somebody else's). A day their own desk was surely somebody else's, and
    they were seen at none, is "unwatched": not known, never away and never
    the other's hours."""
    import attendance
    eid = attendance.code(employee_id)
    if not eid or not rows or not person.get("seat"):
        return person
    own = (person.get("recorder"), int(person.get("channel") or 0),
           float(person["seat"][0]), float(person["seat"][1]))
    days = {}
    for r in rows:
        s = seat_of.get(r["code"])
        if s is None:
            continue
        mine = attendance.code(r["employee_id"]) == eid
        if mine:
            days.setdefault(r["day"], {"at": [], "taken": False})["at"].append(
                (r["strength"], r["code"], s))
        elif _near(s, own) and r["share"] >= TAKEN_SHARE \
                and not person.get("also"):
            days.setdefault(r["day"], {"at": [], "taken": False})[
                "taken"] = True
    also = list(person.get("also") or [])

    def sat_at(day, at, taken):
        n = notes_of(day)
        kept, codes = [], []
        for _, code, s in at:
            if not any(two_people(s, k, n) for k in kept):
                kept.append(s)
                codes.append(code)
        home = any(_near(s, own) for s in kept)
        if not home and not taken \
                and not any(two_people(own, k, n) for k in kept):
            home = True
            kept.insert(0, own)
        if home and all(_near(s, own) for s in kept):
            return None                  # at their own desk: nothing to say
        first = own if home else kept[0]
        rest = [list(s[:4]) for s in kept if not _near(s, first)]
        new = {"recorder": first[0], "channel": int(first[1]),
               "seat": [first[2], first[3]], "desk_codes": codes,
               "also": (also if home else []) + rest}
        if not home:
            new["reach"] = None
            room = first[4] if len(first) > 4 else ""
            if room:
                new["department"] = room
        return new
    out = {}
    for day, g in days.items():
        if not g["at"]:
            if g["taken"]:
                out[day] = {"unwatched": True}
            continue
        at = sorted(g["at"], reverse=True)

        def work():
            return {"new": sat_at(day, at, g["taken"])}
        of = files(day) if files else None
        new = (work() if of is None else kept_day(
            "sat", day, person.get("code", "?"),
            (of, at, own, also, g["taken"], desks_by({
                "recorder": own[0], "channel": own[1],
                "also": [s for _, _, s in at]})), work))["new"]
        if new:
            out[day] = dict(new)
    return dict(person, seat_days=out) if out else person


# Passes further apart than this have a hole between them (the loop or the
# laptop stopped): nothing is filled in across it.
JOINED = pd.Timedelta(minutes=2)
# A lone pass at the desk is let go as somebody passing or a chair in the
# changing light -- unless what was seen there was this sure of a person,
# and sitting: a box no taller than this for its width (24 Nov: P4 back
# at his desk, 0.90, 1.13; a man standing by P2's empty chair, 0.89, 2.46).
LONE_SURE = 0.6
SEATED_RATIO = 1.8
# A stretch at the desk that only BEGINS at night is not a sitter: in
# infrared an empty black chair scores like a person (CLAUDE.md, 14 Nov),
# and the cleaners come round (23 Nov 23:05-23:11, P5's empty chair and a
# cleaner made a "last out 23:14"; seen by eye). Somebody who sat down
# before NIGHT_FROM and works on is kept (P3 21:47-22:13 the same night).
NIGHT_FROM = 22
# A look that found nobody, between two at the desk, is the detector blinking
# where it stands for this long at most. Longer, it needs a hint of somebody:
# of 34 such looks ten minutes apart, by eye, 20 were a chair left empty (23
# Dec); where nothing at all was found at the desk, 20 of 28.
BLINK = pd.Timedelta(minutes=7)


# The last day worked out: somebody's today is asked for three times running
# (their week, the day in focus, their history), a desk's twice. By the very
# same notes and passes, not ones alike.
_last = {"line": None}


def day_line(person, day_notes, day_passes):
    """timeline(), or the one just worked out from the same things: for
    whoever does not change those notes between two askings."""
    of = repr(sorted((k, repr(v)) for k, v in person.items()
                     if k not in NOT_OF_A_DAY))
    last = _last["line"]
    if last is None or last[0] is not day_notes or last[1] is not day_passes \
            or last[2] != of:
        last = (day_notes, day_passes, of,
                timeline(person, day_notes, day_passes))
        _last["line"] = last
    return list(last[3])


def timeline(person, day_notes, day_passes, min_score=None):
    """Pass by pass: [(start, end, "desk" | "away")], one-pass blips gone.

    A pass is "desk" when a note on the desk falls inside it. A single
    "away" pass with "desk" on both sides is the detector blinking, and is
    "desk" -- where the looks are close together (BLINK). A hint of somebody
    (desk_notes, hints) is "desk" beside a look that is one. Then the
    reverse: a single "desk" pass with "away" on both sides is somebody
    passing, or a chair as the light changes at dawn (19 Nov 07:01, a "first
    in" nobody made), and is "away" -- a sitter stays longer than one pass --
    unless the person seen there was sure
    (LONE_SURE: 24 Nov, P4 back at his desk at 19:59 for one pass at 0.9).
    Nothing is filled in across a hole in the passes (24 Nov: the loop
    stopped 20:07-20:25, and the pass after the hole made P1's empty chair
    at 20:28 "desk" because the passes either side of the hole were).
    Passes the loop never made are not in the list."""
    if day_passes is None or day_passes.empty or person.get("unwatched"):
        return []
    if "camera" in day_passes.columns:
        # the loop's passes look at every camera; a replayed one at its own
        mine = {"%s:%d" % (person.get("recorder"),
                           int(person.get("channel") or 0))}
        mine |= {"%s:%d" % (a[0], int(a[1])) for a in person.get("also") or []}
        day_passes = day_passes[day_passes["camera"].isna()
                                | day_passes["camera"].isin(mine)]
        if "unread" in day_passes.columns:
            # 3 Dec: a loop pass that read none of this desk's cameras (its
            # recorder off the network) is a pass never made here -- not
            # watched, never "away"
            blind = day_passes["camera"].isna() & day_passes["unread"].map(
                lambda s: isinstance(s, frozenset) and mine <= s)
            day_passes = day_passes[~blind]
        day_passes = day_passes.sort_values("end").reset_index(drop=True)
        if day_passes.empty:
            return []
        # The loop's passes and a replay's overlap: each begins where the
        # one before ended, so no minute is counted twice (25 Nov: a desk
        # read both ways came to 689 minutes in a seven-hour day).
        starts = list(day_passes["start"])
        ends = list(day_passes["end"])
        for k in range(1, len(starts)):
            starts[k] = max(starts[k], ends[k - 1])
        day_passes = pd.DataFrame({"start": starts, "end": ends})
        day_passes = day_passes[day_passes["end"] > day_passes["start"]]
    seen_notes = desk_notes(person, day_notes, min_score, hints=True)
    least = DESK_MIN_SCORE if min_score is None else min_score
    hits, sure = [], []
    if seen_notes is not None and not seen_notes.empty:
        ordered = seen_notes.sort_values("at")
        hits = list(ordered["at"])
        score = ordered["score"] if "score" in ordered.columns else 1.0
        seated = (ordered["h"] / ordered["w"].clip(lower=1.0)) <= SEATED_RATIO
        # How sure a pass is of a SEATED person: a standing one counts 0.
        firm = ordered["score"] >= least if "score" in ordered.columns \
            else True
        if "weak" in ordered.columns:
            firm = firm & ~ordered["weak"].astype(bool)
        # ... and a hint less than that: it never stands alone.
        sure = list((score * seated).astype(float).where(firm, -1.0))
    out = []
    i = 0
    for start, end in zip(day_passes["start"], day_passes["end"]):
        while i < len(hits) and hits[i] <= start:
            i += 1
        j, best = i, -1.0
        while j < len(hits) and hits[j] <= end:
            best = max(best, sure[j])
            j += 1
        out.append([start, end, "away" if j == i else
                    "desk" if best >= 0 else "hint", best])

    def joined(a, b):
        return out[b][0] - out[a][1] <= JOINED

    # a hint beside a look at the desk is one too, on both its sides
    for ks in (range(1, len(out)), range(len(out) - 2, -1, -1)):
        for k in ks:
            by = k - 1 if ks.step > 0 else k + 1
            if out[k][2] == "hint" and out[by][2] == "desk" \
                    and joined(min(k, by), max(k, by)):
                out[k][2] = "desk"
    for p in out:
        if p[2] == "hint":
            p[2] = "away"
    for k in range(1, len(out) - 1):
        if (out[k][2] == "away" and out[k - 1][2] == "desk"
                and out[k + 1][2] == "desk" and joined(k - 1, k)
                and joined(k, k + 1) and out[k][1] - out[k][0] <= BLINK):
            out[k][2] = "desk"
    for k in range(len(out)):
        before = out[k - 1][2] if k > 0 and joined(k - 1, k) else "away"
        after = out[k + 1][2] if k + 1 < len(out) and joined(k, k + 1) \
            else "away"
        if (out[k][2] == "desk" and before == "away" and after == "away"
                and out[k][3] < LONE_SURE):
            out[k][2] = "blip"
    k = 0
    while k < len(out):
        if out[k][2] != "desk":
            k += 1
            continue
        end = k
        while end + 1 < len(out) and out[end + 1][2] == "desk" \
                and joined(end, end + 1):
            end += 1
        if out[k][0].hour >= NIGHT_FROM:
            for m in range(k, end + 1):
                out[m][2] = "blip"
        k = end + 1
    return [(p[0], p[1], "away" if p[2] == "blip" else p[2]) for p in out]


def _minutes(a, b):
    return max(0.0, (b - a).total_seconds() / 60.0)


def _clip(start, end, lo, hi):
    a, b = max(start, lo), min(end, hi)
    return _minutes(a, b) if b > a else 0.0


def day_summary(person, day, day_notes=None, day_passes=None,
                hours=(10, 20)):
    """One desk's day: the figures the Progress page shows.

    watched_min   minutes of office hours the loop was watching
    desk_min      of those, minutes at the desk
    share         desk_min / watched_min (None when nothing was watched)
    first, last   first and last pass at the desk from DAY_FROM on
    in_min        minutes from first to last (the day it kept)
    breaks        away stretches of BREAK_MIN+ between first and last,
                  [(start, end, minutes)], longest first
    late_min      minutes at the desk after office hours
    total_min     minutes at the desk from DAY_FROM to midnight
    """
    day_notes = notes(day) if day_notes is None else day_notes
    day_passes = passes(day) if day_passes is None else day_passes
    line = day_line(on_day(person, day), day_notes, day_passes)
    base = pd.Timestamp(day)
    lo, hi = base + pd.Timedelta(hours=hours[0]), \
        base + pd.Timedelta(hours=hours[1])
    start_of_day = base + pd.Timedelta(hours=DAY_FROM)
    watched = sum(_clip(s, e, lo, hi) for s, e, _ in line)
    desk = sum(_clip(s, e, lo, hi) for s, e, st in line if st == "desk")
    late = sum(_clip(s, e, hi, base + pd.Timedelta(days=1))
               for s, e, st in line if st == "desk")
    total = sum(_clip(s, e, start_of_day, base + pd.Timedelta(days=1))
                for s, e, st in line if st == "desk")
    at = [p for p in line if p[2] == "desk" and p[1] > start_of_day]
    first = at[0][0] if at else None
    last = at[-1][1] if at else None
    breaks = []
    if at:
        run = None
        for s, e, st in line:
            if s < first or e > last:
                continue
            if st == "away":
                run = [run[0] if run else s, e]
            elif run:
                breaks.append((run[0], run[1], _minutes(run[0], run[1])))
                run = None
        breaks = sorted([b for b in breaks if b[2] >= BREAK_MIN],
                        key=lambda b: -b[2])
    return {"day": day, "watched_min": watched, "desk_min": desk,
            "share": (desk / watched) if watched > 0 else None,
            "first": first, "last": last,
            "in_min": _minutes(first, last) if at else 0.0,
            "breaks": breaks, "late_min": late, "total_min": total,
            "long_min": long_runs(line, lo, hi), "line": line}


LONG_RUN_MIN = 60        # a stretch at the desk this long is a long one
RUN_GAP = pd.Timedelta(minutes=10)   # passes this close are one stretch


def long_runs(line, lo, hi):
    """Office-hours minutes at the desk in stretches of LONG_RUN_MIN or
    more -- desk passes one after another, a gap of up to RUN_GAP with
    nothing seen in it allowed (the loop's passes are minutes apart), an
    "away" pass ending the stretch. For the desk score's 'Long
    stretches' over several days (progress_view.period_score)."""
    runs, cur = [], None
    for s, e, st in sorted(line, key=lambda x: x[0]):
        if st == "desk":
            if cur is not None and s - cur[1] <= RUN_GAP:
                cur[1] = max(cur[1], e)
            else:
                if cur is not None:
                    runs.append(cur)
                cur = [s, e]
        else:
            if cur is not None:
                runs.append(cur)
            cur = None
    if cur is not None:
        runs.append(cur)
    return sum(_clip(s, e, lo, hi) for s, e in runs
               if (e - s).total_seconds() / 60.0 >= LONG_RUN_MIN)


def strip(summary, frm=8, to=24, step=10):
    """The day in `step`-minute slots from `frm` to `to` o'clock:
    "desk", "away" (between first in and last out), "out" (before or
    after), or "unwatched"."""
    def at(x):                      # as numbers: compared 144 x 250 times
        return pd.Timestamp(x).value
    base = pd.Timestamp(summary["day"])
    line = [(at(p[0]), at(p[1]), p[2]) for p in summary["line"]]
    first, last = (None if summary[k] is None else at(summary[k])
                   for k in ("first", "last"))
    slots = []
    t = at(base + pd.Timedelta(hours=frm))
    end = at(base + pd.Timedelta(hours=to))
    width = pd.Timedelta(minutes=step).value
    while t < end:
        u = t + width
        here = [p for p in line if p[0] < u and p[1] > t]
        if not here:
            slots.append("unwatched")
        elif any(p[2] == "desk" for p in here):
            slots.append("desk")
        elif first is not None and first <= t and u <= last:
            slots.append("away")
        else:
            slots.append("out")
        t = u
    return slots


def working_days(upto, count=5, folder=SEATS, skip=(5, 6)):
    """The last `count` days (Mon-Fri) up to and including `upto` that have
    seat notes, newest last."""
    have = one_look.kept(("days", folder), lambda: sorted(
        f[:-4] for f in os.listdir(folder) if f.endswith(".csv"))
        if os.path.isdir(folder) else [])
    days = [d for d in have if d <= upto
            and datetime.strptime(d, "%Y-%m-%d").weekday() not in skip]
    return days[-count:]


def week(person, days, hours=(10, 20), cache=None, files=None, slots=None):
    """day_summary over `days`. `cache` ({day: (notes, passes)}) shares the
    reading of each day's files between people. files(day): what a finished
    day is read from (day_files), so its summary may be kept (kept_day), None
    for a day still going. slots (from, to): each one's strip beside it."""
    cache = {} if cache is None else cache
    since = str(person.get("since") or "")
    out = []
    for day in days:
        if since and day < since:
            # The camera pointed elsewhere before `since` (the camera team
            # re-aimed several on 19 Nov): the desk's pixels meant another
            # place.
            empty = pd.DataFrame(columns=["start", "end"])
            s = day_summary(person, day, pd.DataFrame(), empty, hours)
            s["before"] = True
            if slots:
                s["slots"] = strip(s, *slots)
            out.append(s)
            continue

        def work():
            if day not in cache:
                cache[day] = (notes(day), passes(day))
            n, p = cache[day]
            s = day_summary(person, day, n, p, hours)
            if slots:
                s["slots"] = strip(s, *slots)
            return s
        of = files(day) if files else None
        out.append(work() if of is None else kept_day(
            "week", day, person.get("code", "?"),
            (of, desks_by(on_day(person, day)), hours, slots, sorted(
                (k, repr(v)) for k, v in on_day(person, day).items()
                if k not in NOT_OF_A_DAY)), work))
    return out


# ------------------------------------------------- what they did all day
#
# The loop's half (progress_track.py, with OpenCV) writes, every pass, what
# each employee was doing at the desk to ACTIVITY/<date>.csv, and the
# desk's picture under CROPS. This half reads them -- pandas only, so the
# dashboard reaches it without the detector's libraries.

ACTIVITY = "progress"
CROPS = os.path.join("frames", "progress")
# A sighting elsewhere this close (progress_track.REID_MIN) is a possible
# place for that pass; it names the place only once confirmed by a person
# (review_<date>.csv, from the Progress tab), and only within an hour of
# the day at the desk.
SEEN_MIN = 0.70
SEEN_WINDOW = pd.Timedelta(minutes=60)
# Where a camera's room is, by kind. First match wins; anything else is an
# office (their own room if it is their department's).
PLACES = [
    ("left", ("the gate, going out",)),         # GATE_ROOM
    # " mr0" / " mr 0": 141's "141-D MR01", "141 MR 01 (1st floor)" (27 Nov)
    ("meeting", ("board room", "meeting room", " mr0", " mr 0")),
    ("smoking", ("smoking",)),
    ("prayer", ("mosque", "ablution")),
    ("cafe", ("cafe", "pantry", "commons", "gaming")),
    ("outside", ("street", "outside", "parking", "backside", "solar",
                 "genset", "ro plant", "emergency", "outdoor", "inverter",
                 "atrium")),
    ("corridor", ("lobby", "stairs", "entry", "entrance", "attendance",
                  "reception", "sitting area", "corridor")),
]
KINDS = ["computer", "phone", "talking", "desk", "meeting", "own room",
         "office", "cafe", "smoking", "prayer", "corridor", "outside",
         "left", "unseen"]
# The campus cameras' faces (cctv_faces.py, people/sightings/<day>.csv):
# a named employee seen off their seat. That matcher names at 0.50 clear of
# the next person by 0.10; a place in somebody's day needs the face this
# far clear (24 Nov, the day's 47: the runs that held -- a meeting room for
# an hour, the parking at lunch -- were 0.20-0.62 clear; the scattered
# ones, a face in five rooms in an hour, 0.10-0.16).
CCTV_SIGHTINGS = os.path.join("people", "sightings")
CCTV_MIN = 0.50
CCTV_MARGIN = 0.20
# The gate (entrance_watch) names people on the way out: away from the
# desk after it is "out of the building" (kind "left") until they are back;
# from this hour on, out through the gate and not back is gone home.
GATE_ROOM = "Entry H (the gate, going out)"
GONE_HOUR = 17
# Desks beside the gate: its camera sees their sitter about the entry all
# day, facing out (24 Nov: the receptionist "left the building" 88 min).
GATE_BLIND = ("140-H Reception",)
AT_DESK = ("computer", "phone", "talking", "desk")
# An activity read this close to a pass at the desk is that pass's.
ACTIVITY_REACH = pd.Timedelta(minutes=8)


# Presence only (Shamroze, 25 Nov): the Basement's people are measured by
# where they are -- at the desk, in the Basement away from it, the smoking
# area, the cafe -- never by what they do at the desk ("unke desk pe kya
# kar rahe hain, wo dekhne ki zaroorat nahi"). Rooms listed here (or in
# progress.yaml's `presence_only:`) have no computer / phone / talking
# read, written or shown; a person's own `presence_only: true/false` wins.
PRESENCE_ONLY = ("Basement",)
# What anybody does at their desk is not read, shown or scored since 23 Dec.
# 80 desk pictures looked at blind beside what had been read of them: "on
# the phone" was right 8 to 11 times of 32 (the rest a phone lying on the
# desk, or a hand at the chin), "talking" 9 to 15 of 24 (somebody walking
# past), and "at the computer" only said whether the camera sees the screen.
# A phone is in a hand in 2 to 4 of 100 looks; the cards said 11, and 41 for
# one in ten people. YOLO26m does no better in one look (13 of 35 in a hand).
# True again only after such a look says it is right.
AT_DESK_READ = False
_presence = {"mtime": None, "rooms": frozenset(PRESENCE_ONLY)}


def presence_rooms(cfg=None, path=None):
    """The rooms whose desks are watched for presence only."""
    if cfg is not None:
        rooms = cfg.get("presence_only")
        return frozenset(str(r) for r in (PRESENCE_ONLY if rooms is None
                                          else rooms or ()))
    path = path or CONFIG
    try:
        m = os.path.getmtime(path)
    except OSError:
        return frozenset(PRESENCE_ONLY)
    if m != _presence["mtime"]:
        _presence["mtime"] = m
        _presence["rooms"] = presence_rooms(load(path) or {})
    return _presence["rooms"]


def presence_only(person, cfg=None):
    """Whether only where this employee is is measured (above)."""
    own = (person or {}).get("presence_only")
    if own is not None:
        return bool(own)
    return str((person or {}).get("department") or "") in presence_rooms(cfg)


def place_of(room, own=None):
    """The kind of place a room is."""
    name = (room or "").lower()
    if own and name == str(own).lower():
        return "own room"
    for kind, words in PLACES:
        if any(w in name for w in words):
            return kind
    return "office"


def load_activity(day, folder=None):
    """The day's activity rows (progress_track), with a timestamp `at`."""
    path = os.path.join(folder or ACTIVITY, day + ".csv")

    def make():
        if not os.path.exists(path):
            return pd.DataFrame()
        d = pd.read_csv(path)
        d["at"] = pd.to_datetime(day + " " + d["time"])
        return d
    return _read_once("activity", [path], make)


def activity_of(person, day, folder=None):
    """load_activity's rows of one person that day, in order: theirs, and
    those of the desks they were at (day_activity picks among these)."""
    if not one_look.on():
        return load_activity(day, folder)

    def by_code():
        rows = load_activity(day, folder)
        return rows, (rows.groupby("code").indices if len(rows) else {})
    rows, at = one_look.kept(("activity", day, folder), by_code)
    if not len(rows):
        return rows
    codes = frozenset([person["code"],
                       *(on_day(person, day).get("desk_codes") or ())])
    return one_look.kept(("activity of", day, folder, codes), lambda: rows.iloc[
        sorted(i for c in codes for i in at.get(c, ()))])


def load_reviews(day, folder=None):
    """What a person said about the day's possible sightings:
    {(time, code, room): "yes" | "no"}, the latest word for each."""
    path = os.path.join(folder or ACTIVITY, "review_%s.csv" % day)
    if not one_look.there(path):
        return {}
    d = pd.read_csv(path, dtype=str).fillna("")
    return {(r["time"], r["code"], r["room"]): r["verdict"]
            for _, r in d.iterrows()}


def seen_picture(day, code, time_, recorder, channel, crops=None):
    """The small picture progress_track kept of a possible sighting, or
    None (pictures are on this laptop only, and let go after a week)."""
    import glob
    hits = glob.glob(os.path.join(
        crops or CROPS, day, code, "%s_seen_*_%s%02d.jpg"
        % (str(time_).replace(":", ""), recorder, int(channel))))
    return sorted(hits)[0] if hits else None


def desk_picture(day, code, crops=None):
    """The latest picture of the employee's desk with them at it."""
    import glob
    hits = []
    for state in ("computer", "phone", "talking"):
        hits += glob.glob(os.path.join(crops or CROPS, day, code,
                                       "*_desk_%s.jpg" % state))
    return sorted(hits)[-1] if hits else None


def save_review(day, time_, code, room, verdict, folder=None):
    """Write one yes/no about a possible sighting (the Progress tab)."""
    import csv
    folder = folder or ACTIVITY
    os.makedirs(folder, exist_ok=True)
    path = os.path.join(folder, "review_%s.csv" % day)
    new = not os.path.exists(path)
    with open(path, "a", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        if new:
            w.writerow(["time", "code", "room", "verdict", "at"])
        w.writerow([time_, code, room, verdict,
                    datetime.now().strftime("%Y-%m-%d %H:%M:%S")])


SIGHTING_NAMES = os.path.join("people", "sighting_names.csv")


def save_sighting_name(day, time_, code, room, recorder, channel, picture,
                       employee_id, path=None):
    """Who a sighting's picture really shows, when a person said it is not
    the employee the network guessed (Shamroze, 24 Nov: pick them from the
    directory). An employee ID only -- the name is the roster's -- in
    people/, which never leaves this laptop; ready to feed that person's
    CCTV gallery."""
    import csv
    path = path or SIGHTING_NAMES
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    new = not os.path.exists(path)
    with open(path, "a", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        if new:
            w.writerow(["day", "time", "guessed", "room", "recorder",
                        "channel", "picture", "employee_id", "at"])
        w.writerow([day, time_, code, room, recorder, channel, picture or "",
                    employee_id, datetime.now().strftime("%Y-%m-%d %H:%M:%S")])


def _faces_of(path, employee_id):
    """One employee's rows of a day's file of faces, sorted by person once."""
    def make():
        d = pd.read_csv(path, dtype={"employee_id": str, "time": str})
        return {"": d.iloc[0:0], **dict(list(d.groupby("employee_id")))}
    by = _read_once("faces", [path], make)
    return by.get(str(employee_id), by[""])


def cctv_rows(day, employee_id, code, folder=None, least=CCTV_MIN,
              margin=CCTV_MARGIN):
    """A named employee's face sightings on the campus cameras (cctv_faces)
    as activity rows -- kind "seen", state "face" -- those at least `least`
    and `margin` clear of the next person (CCTV_MARGIN, above)."""
    path = os.path.join(folder or CCTV_SIGHTINGS, day + ".csv")
    if not employee_id or not one_look.there(path):
        return pd.DataFrame()
    d = _faces_of(path, employee_id)
    d = d[(d["score"] >= least) & (d["margin"] >= margin)]
    return _seen_rows(day, code, d, d["room"])


def gate_rows(day, employee_id, code, folder=None):
    """The gate's named passages of an employee (entrance_watch, faces on
    the way out) as activity rows in GATE_ROOM."""
    path = os.path.join(folder or GATE, day + ".csv")
    if not employee_id or not one_look.there(path):
        return pd.DataFrame()
    d = _faces_of(path, employee_id)
    d = d[d["status"] == "named"]
    return _seen_rows(day, code, d, [GATE_ROOM] * len(d))


def _seen_rows(day, code, d, rooms):
    if not len(d):
        return pd.DataFrame()
    out = pd.DataFrame({"time": d["time"].astype(str).values, "code": code,
                        "kind": "seen", "state": "face",
                        "room": list(rooms),
                        "recorder": d["recorder"].astype(str).values,
                        "channel": d["channel"].astype(int).values,
                        "score": d["score"].astype(float).values})
    out["at"] = pd.to_datetime(day + " " + out["time"])
    return out


def day_activity(person, day, rows=None, notes=None, passes=None,
                 seen_min=SEEN_MIN, reviews=None, extra=None, outside=None):
    """An employee's whole day, pass by pass, and its figures.

    At the desk or not comes from the seat notes (timeline(): every pass,
    checked by eye at 93 of 99). What they were doing there comes from the
    activity read nearest the pass (from the loop, or from kept frames); a
    pass at the desk with none near is "desk" -- at the desk, activity not
    read. Away from the desk, a sighting elsewhere names the place (only
    once progress_track.TRACK_ELSEWHERE is on); otherwise "unseen". Before
    first in and after last out: "out".

    Returns {"line": [(start, end, kind, room)], "minutes": {kind: min},
    "estimate": {computer, phone, talking: min} (the unread desk minutes
    shared out as the read ones were), "read": passes with an activity,
    "first_in", "last_out", "last_seen", "last_seen_where"}."""
    rows = load_activity(day) if rows is None else rows
    notes = globals()["notes"](day) if notes is None else notes
    passes = globals()["passes"](day) if passes is None else passes
    reviews = load_reviews(day) if reviews is None else reviews
    code = person["code"]
    person = on_day(person, day)
    own = person.get("department")
    mine = rows[rows["code"] == code] if len(rows) else rows
    if person.get("desk_codes") and len(rows):
        # at another desk that day: what was read there (their own code's
        # sightings stand)
        at_ = person["desk_codes"]
        mine = rows[((rows["code"] == code) & (rows["kind"] != "desk"))
                    | (rows["code"].isin(at_) & (rows["kind"] == "desk"))]
    # the campus cameras' faces and the gate's (cctv_rows, gate_rows)
    if extra is not None and len(extra):
        mine = pd.concat([mine, extra], ignore_index=True) if len(mine) \
            else extra.reset_index(drop=True)
    exits = sorted(mine.loc[(mine["kind"] == "seen")
                            & (mine["room"] == GATE_ROOM), "at"]) \
        if len(mine) else []
    if presence_only(person) or not AT_DESK_READ or not len(mine):
        acts = mine.iloc[0:0]          # where they are, not what they do
    else:
        acts = mine[(mine["kind"] == "desk") & (mine["state"] != "away")]
    # A sighting by face (progress_track, faces.py) stands as confirmed
    # whatever its number -- a face is only "face" far above the line --
    # unless somebody says no; one by the body needs SEEN_MIN.
    if len(mine) and "state" in mine.columns:
        seen = mine[(mine["kind"] == "seen")
                    & ((mine["state"] == "face")
                       | (mine["score"] >= seen_min))]
    else:
        seen = mine[(mine["kind"] == "seen") & (mine["score"] >= seen_min)] \
            if len(mine) else mine
    start_of_day = pd.Timestamp(day) + pd.Timedelta(hours=DAY_FROM)
    line, read = [], 0
    for start, end, state in day_line(person, notes, passes):
        if state == "desk":
            kind, room = "desk", own
            if len(acts):
                mid = start + (end - start) / 2
                gap = (acts["at"] - mid).abs()
                if gap.min() <= ACTIVITY_REACH:
                    kind = str(acts.loc[gap.idxmin(), "state"])
                    read += 1
            line.append([start, end, kind, room])
        else:
            line.append([start, end, "unseen", ""])
    at = [i for i, p in enumerate(line)
          if p[2] in AT_DESK and p[1] > start_of_day]
    # Away from the desk: the best sighting in each pass within an hour of
    # the day at the desk. A confirmed one names the place; a possible one
    # is listed for somebody to look at; a rejected one is forgotten.
    possible = []
    sightings = []           # every one kept, for the building map
    if at and len(seen):
        lo = line[at[0]][0] - SEEN_WINDOW
        hi = line[at[-1]][1] + SEEN_WINDOW
        # the times as plain numbers (23 Dec): most passes hold no sighting,
        # and asking the table so for each was half of the board's time
        when = seen["at"].to_numpy().astype("datetime64[ns]").astype("int64")
        looks = seen.to_dict("records")
        for p in line:
            if p[2] != "unseen" or p[0] < lo or p[1] > hi:
                continue
            these = ((when > p[0].value) & (when <= p[1].value)).nonzero()[0]
            if not len(these):
                continue
            inside = [looks[k] for k in these]
            for r in inside:
                r["verdict"] = reviews.get(
                    (r["time"], code, str(r["room"])), "") or (
                    "yes" if str(r.get("state", "")) == "face" else "")
            for r in inside:
                if r["verdict"] == "no":
                    continue
                how = "face" if str(r.get("state", "")) == "face" and \
                    r["verdict"] == "yes" and not reviews.get(
                        (r["time"], code, str(r["room"]))) else (
                    "seen" if r["verdict"] == "yes" else "possible")
                sightings.append({"t": r["at"], "place": str(r["room"]),
                                  "how": how, "score": float(r["score"]),
                                  "recorder": str(r["recorder"]),
                                  "channel": int(r["channel"])})
            yes = [r for r in inside if r["verdict"] == "yes"]
            if yes:
                best = max(yes, key=lambda r: r["score"])
                p[2], p[3] = place_of(best["room"], own), str(best["room"])
                continue
            open_ = [r for r in inside if r["verdict"] == ""]
            if open_:
                best = max(open_, key=lambda r: r["score"])
                possible.append({
                    "time": str(best["time"]), "room": str(best["room"]),
                    "kind": place_of(best["room"], own),
                    "score": float(best["score"]),
                    "recorder": str(best["recorder"]),
                    "channel": int(best["channel"])})
    # Out through the gate after leaving the desk: out of the building until
    # back at the desk (a later sighting inside still names its place).
    # The gate sees faces only on the way out, so coming back in is known
    # only from the next place they are seen: inside again, it stops.
    if exits and at:
        out_since = None
        for i, p in enumerate(line):
            if i < at[0] or i > at[-1]:
                continue
            if p[2] in AT_DESK:
                out_since = None
                continue
            if any(p[0] < x <= p[1] for x in exits):
                out_since = p[0]
                if p[2] == "unseen":
                    p[2], p[3] = "left", "out of the building"
            elif p[2] == "unseen" and out_since is not None:
                p[2], p[3] = "left", "out of the building"
            elif p[2] not in ("unseen", "left"):
                out_since = None             # seen inside: back in
    # The attendance machines (attendance.py, 25 Nov): out through the
    # machine and in again -- certain, where the gate's face is a guess. A
    # pass away from the desk mostly inside such an outing was outside.
    for a, b in outside or ():
        for p in line:
            if p[2] == "unseen" and (min(p[1], b) - max(p[0], a)) \
                    .total_seconds() >= (p[1] - p[0]).total_seconds() / 2:
                p[2], p[3] = "left", "out of the building"
    for i, p in enumerate(line):
        if p[2] == "unseen" and (not at or i < at[0] or i > at[-1]):
            p[2] = "out"
    minutes = {k: 0.0 for k in KINDS}
    for s, e, k, _ in line:
        if k in minutes:
            minutes[k] += (e - s).total_seconds() / 60.0
    done = {k: minutes[k] for k in ("computer", "phone", "talking")}
    total_read = sum(done.values())
    estimate = dict(done)
    if total_read > 0:
        for k in estimate:
            estimate[k] += minutes["desk"] * done[k] / total_read
    anywhere = [p for p in line if p[2] not in ("out", "unseen")
                and p[1] > start_of_day]
    return {
        "day": day, "line": [tuple(p) for p in line], "minutes": minutes,
        "estimate": estimate, "read": read,
        "first_in": line[at[0]][0] if at else None,
        "last_out": line[at[-1]][1] if at else None,
        "last_seen": anywhere[-1][1] if anywhere else None,
        "last_seen_where": anywhere[-1][3] if anywhere else "",
        "possible": possible,
        "exits": list(exits),
        "sightings": sorted(sightings, key=lambda s: s["t"]),
        "places": {k: minutes[k] for k in KINDS
                   if k not in AT_DESK and k != "unseen" and minutes[k] > 0},
    }


def stretches(day_act, cams=None):
    """The day stretch by stretch, the way a room's page lists its AC
    (Shamroze, 23 Nov: "is time yahan tha, is time yahan tha"): oldest
    first, from the first in to the last out --
    {"from", "to", "minutes", "what": desk | away | unwatched,
     "kinds": {kind: minutes} (at the desk: computer, phone, talking,
     desk = not read), "where": [confirmed rooms], "seen": [(room, how)]
     (sightings while away: face, seen or possible)}.
    A hole in the watching (the loop or the laptop stopped) is its own
    "unwatched" stretch, never desk or away."""
    cams = cams or {}
    line = [p for p in day_act.get("line") or []]
    out = []
    for s, e, k, room in line:
        what = "desk" if k in AT_DESK else ("out" if k == "out" else "away")
        last = out[-1] if out else None
        if last and s - last["to"] > JOINED:
            out.append({"from": last["to"], "to": s, "what": "unwatched",
                        "kinds": {}, "where": [], "seen": []})
            last = out[-1]
        if last and last["what"] == what:
            last["to"] = e
        else:
            out.append({"from": s, "to": e, "what": what, "kinds": {},
                        "where": [], "seen": []})
            last = out[-1]
        last["kinds"][k] = last["kinds"].get(k, 0.0) + _minutes(s, e)
        if what == "away" and k != "unseen" and room \
                and room not in last["where"]:
            last["where"].append(room)
    # only from the first in to the last out: before and after is "out"
    while out and out[0]["what"] in ("out", "unwatched"):
        out.pop(0)
    while out and out[-1]["what"] in ("out", "unwatched"):
        out.pop()
    for g in day_act.get("sightings") or []:
        place = cams.get((g.get("recorder"), g.get("channel")), g["place"])
        for st in out:
            if st["what"] == "away" and st["from"] < g["t"] <= st["to"]:
                if (place, g["how"]) not in st["seen"]:
                    st["seen"].append((place, g["how"]))
    for st in out:
        st["minutes"] = _minutes(st["from"], st["to"])
        if st["what"] == "out":
            st["what"] = "away"          # out between two desk stretches
    return out


def segments(line):
    """The day's line, pass by pass, joined into runs of one kind in one
    place: [(start, end, kind, room)] -- what the report card's day chart
    draws (from-to, here, then there), small enough for the hosted page."""
    out = []
    for s, e, k, room in line or []:
        if out and out[-1][2] == k and out[-1][3] == room \
                and s - out[-1][1] <= JOINED:
            out[-1][1] = e
        else:
            out.append([s, e, k, room])
    return [tuple(x) for x in out]


def route(day_act, desk_place, cams=None):
    """The day as stops through the building, for building_view: each
    stretch at the desk {"t", "until", "place": desk_place, "how": "desk"},
    and each sighting while away {"t", "place", "how": face | seen |
    possible} -- one after another at the same place made one, with
    "until". Away and not seen is no stop: the way between two stops is
    not known, and is drawn as the fewest steps. A sighting's place is its
    camera's room in rooms.yaml (`cams`, building.cameras()) where known:
    the kept frames' file names spell "140-H" as "140 H"."""
    cams = cams or {}
    stops = []
    for s, e, k, _ in day_act.get("line") or []:
        if k not in AT_DESK:
            continue
        if stops and stops[-1]["how"] == "desk" and s - stops[-1]["until"] \
                <= JOINED:
            stops[-1]["until"] = e
        else:
            stops.append({"t": s, "until": e, "place": desk_place,
                          "how": "desk"})
    for g in day_act.get("sightings") or []:
        place = cams.get((g.get("recorder"), g.get("channel")), g["place"])
        stops.append({"t": g["t"], "until": None, "place": place,
                      "how": g["how"]})
    stops.sort(key=lambda q: q["t"])
    out = []
    for q in stops:
        last = out[-1] if out else None
        if last and q["how"] != "desk" and last["how"] == q["how"] \
                and last["place"] == q["place"]:
            last["until"] = q["t"]
            continue
        out.append(dict(q))
    return out


# ------------------------------------------------ every day, and right now
#
# Shamroze, 23 Nov: "first in kab, last out kab, poore din kya kiya, kitne
# percent productivity -- bahut saare dinon ka" and "status jaise AC ka
# status jaata hai". Two figures a day, said apart because they are not
# the same claim:
#   desk %      time at the desk / time in the office (first in -> last out)
#   computer %  time at the computer / time in the office -- only on days
#               the activity at the desk was read (from 23 Nov)

HISTORY = os.path.join("progress", "history.csv")
HISTORY_COLS = ["day", "code", "first", "last", "in_min", "span_min",
                "part", "desk_min", "away_min", "desk_pct", "computer_min",
                "phone_min", "talking_min", "computer_pct", "breaks",
                "longest_break", "read", "watched_min"]
# A loop silent this long is not watching: the status says so.
STALE = pd.Timedelta(minutes=15)

# The loop builds the whole board every five minutes to publish it
# (progress_track.publish) -- 70-80 s for 67 people (26 Nov). The laptop's
# Progress page built it again on its own, a minute behind a spinner each
# five minutes; it now takes the loop's (this laptop only, git-ignored).
BOARD = os.path.join("progress", "board_latest.pkl")
BOARD_FRESH = 600            # seconds: older than this, build it here


def save_board(people, day, hours, path=None):
    """The board as the loop built it, for the laptop's page."""
    import pickle
    path = path or BOARD
    try:
        cfg_t = os.path.getmtime(CONFIG)
    except OSError:
        cfg_t = None
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "wb") as fh:
        pickle.dump({"day": day, "hours": tuple(float(h) for h in hours),
                     "cfg": cfg_t, "at": datetime.now().timestamp(),
                     "people": people}, fh)
    os.replace(tmp, path)


def latest_board(day, hours, newer=(), path=None, now=None,
                 fresh=BOARD_FRESH):
    """The loop's board when it is today's, for the same hours and the
    same progress.yaml, built in the last `fresh` seconds and after every
    file in `newer` (a review saved since, say) -- else None."""
    import pickle
    path = path or BOARD
    try:
        with open(path, "rb") as fh:
            b = pickle.load(fh)
        cfg_t = os.path.getmtime(CONFIG) if os.path.exists(CONFIG) else None
    except Exception:                                       # noqa: BLE001
        let_pass.note()
        return None
    now = now if now is not None else datetime.now().timestamp()
    if (b.get("day") != day or b.get("cfg") != cfg_t
            or tuple(b.get("hours") or ()) != tuple(float(h) for h in hours)
            or now - float(b.get("at") or 0) > fresh):
        return None
    for f in newer:
        if f and os.path.exists(f) and os.path.getmtime(f) > b["at"]:
            return None
    return b["people"]


# 1 Dec (Shamroze: "100% employee ko bnao ... 140H ki to 100% bnao"): a
# camera day for every employee of the campus the board has no desk for --
# desk staff whose desk no camera names, and the workforce -- from their
# faces on the campus cameras, at the gate, and the machines (places_day
# with no desk line). Inside their day (first IN to last OUT, outings out),
# what no camera placed is "inside": in the building, where no camera reads
# faces -- with no desk there is no watching to miss.
NODESK = os.path.join("progress", "nodesk_latest.json")
NODESK_141 = os.path.join("progress", "nodesk_latest_141.json")
NODESK_KEEP = 3              # days of stops kept for the cards (by_day)


def nodesk_path(campus):
    """Where the laptop keeps a campus's desk-less camera days."""
    return NODESK_141 if str(campus).startswith("141") else NODESK
# 1 Dec (Shamroze: "hoskta banda ksi b desk beth jata ho"): somebody with no
# desk of their own is put at whatever desk they sat at, by their face in
# that desk's hourly picture (desk_watch keeps one an hour; the nightly
# desk_ada pics turns each into AdaFace numbers, people/ada_cache/
# desk_pics.npz). A picture names its sitter at PIC_BAR, clear of the next
# person by PIC_GAP -- on the desks known by face or by hand 77 of 82 such
# pictures named the desk's own owner (the rest perhaps a visitor in the
# chair) -- and the sitting stretch round the picture's moment on that
# desk's timeline is theirs.
ADA_REFS = os.path.join("people", "ada_refs.npz")
DESK_PICS = os.path.join("people", "ada_cache", "desk_pics.npz")
PIC_BAR, PIC_GAP = 0.45, 0.10
PIC_NEAR = pd.Timedelta(minutes=10)


def desk_face_hits(days, refs=ADA_REFS, pics=DESK_PICS):
    """{employee code: [(day, desk code, moment)]} -- the hourly desk
    pictures of `days` whose sitter AdaFace names (PIC_BAR, PIC_GAP), the
    moment being the picture's own (its file's time, else the half hour)."""
    import numpy as np
    import attendance
    if not (os.path.exists(refs) and os.path.exists(pics)):
        return {}
    try:
        r, p = np.load(refs), np.load(pics)
        ids = [attendance.code(i) for i in r["ids"]]
        V = np.asarray(r["vecs"], np.float32)
        keys, P = list(p["keys"]), np.asarray(p["vecs"], np.float32)
    except Exception:                                       # noqa: BLE001
        let_pass.note()
        return {}
    if not len(ids) or not len(keys):
        return {}
    V /= np.linalg.norm(V, axis=1, keepdims=True) + 1e-9
    who = sorted(set(ids))
    col = np.array([who.index(e) for e in ids])
    want, out = set(days), {}
    for key, v in zip(keys, P):
        key = str(key)
        day = os.path.basename(os.path.dirname(key))
        if day not in want or len(who) < 2:
            continue
        code, _, hh = os.path.basename(key)[:-4].rpartition("_")
        s = V @ (v / (np.linalg.norm(v) + 1e-9))
        best = np.full(len(who), -1.0, np.float32)
        np.maximum.at(best, col, s)
        o = np.argsort(-best)
        if best[o[0]] < PIC_BAR or best[o[0]] - best[o[1]] < PIC_GAP:
            continue
        try:
            t = pd.Timestamp(datetime.fromtimestamp(os.path.getmtime(key)))
        except OSError:
            t = pd.Timestamp("%s %s:30:00" % (day, hh))
        out.setdefault(who[o[0]], []).append((day, code, t))
    return out


def _desk_stretches(hits, seat_of, cache, whole=()):
    """{day: [(start, end, "desk")]} -- for each picture of somebody, the
    sitting stretch round its moment on that desk's timeline (its desk
    passes joined where they touch), the stretches of a day merged. whole:
    [(day, desk code)] whose every stretch is theirs (seat_days: the day's
    faces there were theirs)."""
    by_day = {}
    for day, code, t in list(hits) + [(d, c, None) for d, c in whole]:
        d = seat_of.get(code)
        if d is None:
            continue
        if (day, code) not in cache:
            cache[(day, code)] = timeline(d, notes(day), passes(day))
        blocks = []
        for s, e, st in cache[(day, code)]:
            if st != "desk":
                continue
            if blocks and s - blocks[-1][1] <= JOINED:
                blocks[-1][1] = max(blocks[-1][1], e)
            else:
                blocks.append([s, e])
        if t is None:
            by_day.setdefault(day, []).extend([s, e] for s, e in blocks)
            continue
        for s, e in blocks:
            if s - PIC_NEAR <= t <= e + PIC_NEAR:
                by_day.setdefault(day, []).append([s, e])
                break
    out = {}
    for day, bl in by_day.items():
        bl.sort()
        merged = []
        for s, e in bl:
            if merged and s <= merged[-1][1]:
                merged[-1][1] = max(merged[-1][1], e)
            else:
                merged.append([s, e])
        out[day] = [(s, e, "desk") for s, e in merged]
    return out


def nodesk_places(people, day, campus="140-H", count=5, roster=None,
                  rows=None):
    """{employee code: {"places_days": {day: {kind: minutes}}, "places":
    {"day", "segments", "totals", "by_day"}}} for the campus's employees
    not on the board (`people`). Codes, rooms and minutes only."""
    import attendance
    import desks_data
    import places_day
    # a desk on this campus's cameras only (1 Dec: four 140-H people whose
    # named desk is on 141-C/D's cameras were on neither page's camera day)
    at_141 = str(campus).startswith("141")
    have = {attendance.code(p.get("employee_id")) for p in people or []
            if p.get("employee_id") and (str(p.get("recorder") or "")
                                         in desks_data.CAMPUS_141) == at_141}
    days = working_days(day, count, SEATS)
    roster = roster if roster is not None else {
        attendance.code(r["employee_id"]): r
        for r in desks_data.load_roster()}
    rows = attendance.summary(campus) if rows is None else rows
    cams = places_day._cams()
    lines = {d: [] for d in set(days) | {day}}
    out = {}
    # at whatever desk they sat (their face in its hourly picture)
    hits = desk_face_hits(set(days) | {day})
    sat = {}                 # a desk theirs for the day (21 Dec, seat_days)
    for r in seat_days():
        if r["day"] in lines:
            sat.setdefault(attendance.code(r["employee_id"]), []).append(
                (r["day"], r["code"]))
    seat_of, tl = {}, {}
    if hits or sat:
        dd = desks_data.load()
        for c, g in (dd.groupby("code") if len(dd) else []):
            seat_of[c] = {"code": c, "recorder": g["recorder"].iloc[0],
                          "channel": int(g["channel"].iloc[0]),
                          "seat": [float(g["x"].iloc[0]),
                                   float(g["y"].iloc[0])]}
        need = {c: None for hs in hits.values() for _, c, _ in hs}
        need.update({c: None for hs in sat.values() for _, c in hs})
        for c, (rec, ch, x, y, _) in desks_data.named_seats_missing(
                dd, need).items():
            seat_of[c] = {"code": c, "recorder": rec, "channel": ch,
                          "seat": [x, y]}
    for r in rows:
        code = attendance.code(r.get("eid"))
        ro = roster.get(code)
        if not ro or code in have or not (r.get("days_in") or r.get("days")):
            continue
        person = {"code": "E" + code, "employee_id": ro["employee_id"],
                  "department": "",
                  # their campus, as places_day.home_of reads it from a
                  # desk's recorder: 141-C/D's people are at home there
                  "recorder": "cd_nvr1" if campus == "141" else None}
        mine = dict(lines)
        if hits.get(code) or sat.get(code):
            mine.update(_desk_stretches(hits.get(code, []), seat_of, tl,
                                        sat.get(code, ())))
        try:
            places, per_day = places_day.board(person, ro["employee_id"],
                                               days, day, cams=cams,
                                               lines=mine)
        except Exception:                                   # noqa: BLE001
            let_pass.note()
            continue
        if not per_day:
            continue
        # only on days the machines have them in: there the unplaced time
        # is inside (the outings are "out" already); past HR's export it
        # stays not known
        # 16 Dec: after the export, a day the faces alone started
        # (places_day.after_export) is theirs in the building too, between
        # its first and last face
        mach = set((r.get("days") or {}).keys()) | {
            d for d in per_day if places_day.after_export(d)}
        for d, t in per_day.items():
            if d in mach:
                t["inside"] = round(float(t.get("inside") or 0.0)
                                    + float(t.get("unknown") or 0.0), 1)
                t["unknown"] = 0.0

        def known(d, segs):
            return [tuple(s[:2]) + ("inside" if s[2] == "unknown" and d in mach
                                    else s[2],) + tuple(s[3:])
                    for s in segs or []]
        if places:
            by = places.get("by_day") or {}
            keep = sorted(by)[-NODESK_KEEP:]
            places = {"day": places.get("day"),
                      "segments": known(places.get("day"),
                                        places.get("segments")),
                      "totals": per_day.get(places.get("day")),
                      "by_day": {d: known(d, by[d]) for d in keep}}
        out[code] = {"places_days": per_day, "places": places}
    return out


def save_nodesk(data, day, path=None):
    import json
    path = path or NODESK
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(_jsonable({"day": day, "at": datetime.now().timestamp(),
                             "people": data}), fh)
    os.replace(tmp, path)


def latest_nodesk(day, path=None):
    """The loop's desk-less camera days when they are today's, else {}."""
    import json
    try:
        with open(path or NODESK, encoding="utf-8") as fh:
            d = json.load(fh)
    except (OSError, ValueError):
        return {}
    return _restore(d.get("people") or {}) if d.get("day") == day else {}


def day_record(person, day, n=None, p=None, rows=None, reviews=None):
    """One employee's day as the history keeps it (see above)."""
    a = day_activity(person, day, rows=rows, notes=n, passes=p,
                     reviews=reviews)
    first, last = a["first_in"], a["last_out"]
    # Time in the office is the WATCHED time between first in and last
    # out: 23 Nov the laptop slept 12:05-19:01, and counting those seven
    # hours as "in the office, not at the desk" made a full day look 14%.
    in_min, desk, breaks, run, prev_end = 0.0, 0.0, [], None, None
    for s, e, k, _ in a["line"]:
        if first is None or s < first or e > last:
            continue
        if prev_end is not None and s - prev_end > JOINED:
            run = None              # a hole in the watching: no break known
        prev_end = e
        in_min += _minutes(s, e)
        if k in AT_DESK:
            desk += _minutes(s, e)
            if run:
                breaks.append(_minutes(run, s))
                run = None
        elif run is None:
            run = s
    span = _minutes(first, last) if first is not None else 0.0
    breaks = [b for b in breaks if b >= BREAK_MIN]
    read = a["read"] > 0
    est = a["estimate"]
    # The computer share is of the desk time that was read, applied to all
    # of the desk time; minutes away are the watched ones not at the desk.
    return {
        "day": day, "first": first, "last": last, "in_min": in_min,
        # 3 Dec: every minute their desk's camera was read that day -- a
        # day it was not (a recorder off the network) is no day missed
        "watched_min": sum(_minutes(s, e) for s, e, _, _ in a["line"]),
        "span_min": span, "part": span - in_min > 30,
        "desk_min": desk, "away_min": max(0.0, in_min - desk),
        "desk_pct": desk / in_min if in_min > 0 else None,
        "computer_min": est["computer"] if read else None,
        "phone_min": est["phone"] if read else None,
        "talking_min": est["talking"] if read else None,
        "computer_pct": est["computer"] / in_min if read and in_min > 0
        else None,
        "breaks": len(breaks), "longest_break": max(breaks, default=0.0),
        "read": int(a["read"]),
    }, a


def load_history(path=None):
    """The days the history file keeps: {(day, code): record}."""
    path = path or HISTORY
    if not os.path.exists(path):
        return {}
    d = pd.read_csv(path, dtype=str).fillna("")
    cols = {}
    for c in HISTORY_COLS:        # a column at a time: read twice a publish
        v = list(d[c]) if c in d.columns else [""] * len(d)
        if c in ("first", "last"):
            at = pd.to_datetime(pd.Series(["%s %s" % x if x[1] else None
                                           for x in zip(d["day"], v)],
                                          dtype=object), format="mixed")
            v = [None if pd.isna(x) else x for x in at]
        elif c == "part":
            v = [x == "True" for x in v]
        elif c not in ("day", "code"):
            v = [float(x) if x not in ("", "None") else None for x in v]
        cols[c] = v
    return {(rec["day"], rec["code"]): rec for rec in (
        dict(zip(HISTORY_COLS, r)) for r in zip(*(cols[c]
                                                  for c in HISTORY_COLS)))}


def store_history(records, path=None):
    """Write (or rewrite) days in the history file -- this machine only
    (progress/ is git-ignored): the seat notes behind them are let go after
    two weeks, the days are kept."""
    path = path or HISTORY
    kept = load_history(path)
    for rec in records:
        kept[(rec["day"], rec["code"])] = rec
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    rows = []
    for key in sorted(kept):
        rec = kept[key]
        row = []
        for c in HISTORY_COLS:
            v = rec.get(c)
            if c in ("first", "last"):
                v = v.strftime("%H:%M") if v is not None else ""
            elif isinstance(v, float):
                v = "%.4f" % v
            row.append("" if v is None else str(v))
        rows.append(row)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8", newline="") as fh:
        import csv
        w = csv.writer(fh)
        w.writerow(HISTORY_COLS)
        w.writerows(rows)
    os.replace(tmp, path)


def history(person, upto, count=20, folder=SEATS, cache=None, stored=None,
            reviews_for=None, rows_for=None, files=None):
    """The employee's working days up to `upto`, newest last: worked out
    from the seat notes where they are still kept, else as the history
    file kept them. rows_for(day): that day's activity rows, where they
    are not the five's own file (desks_data: every desk's). files(day):
    what a finished day is read from (day_files), so its record may be kept
    (kept_day); None for a day still going, or not to keep any."""
    cache = {} if cache is None else cache
    since = str(person.get("since") or "")
    code = person.get("code", "?")
    days = working_days(upto, count, folder)
    out = {}
    for day in days:
        if since and day < since:
            continue

        def work():
            if day not in cache:
                cache[day] = (notes(day), passes(day))
            n, p = cache[day]
            return day_record(person, day, n, p,
                              rows=rows_for(day) if rows_for else None,
                              reviews=(reviews_for or {}).get(day))[0]
        of = files(day) if files else None
        rec = work() if of is None else kept_day(
            "person", day, code, (of, desks_by(on_day(person, day)), sorted(
                (k, repr(v)) for k, v in on_day(person, day).items()
                if k not in NOT_OF_A_DAY)), work)
        rec["code"] = code
        out[day] = rec
    for (day, c), rec in (stored or {}).items():
        if c == code and day not in out and day <= upto and not (
                since and day < since):
            out[day] = rec
    return [out[d] for d in sorted(out)][-count:]


def average(past, days=7):
    """An employee's usual over their last `days` days in (Shamroze, 23
    Nov: "per day ya 7 din ka average"): first in and last out as clock
    minutes, minutes in the office and at the desk, desk %, computer %
    (over the days the activity was read, and how many), minutes on the
    phone and talking, breaks a day and the longest. Days only partly
    watched are left out while there are whole ones. None before a day in."""
    rows = [r for r in past or [] if r.get("first") is not None][-days:]
    whole = [r for r in rows if not r.get("part")] or rows
    if not whole:
        return None

    def mean(vals):
        vals = [float(v) for v in vals if v is not None and v == v]
        return sum(vals) / len(vals) if vals else None

    def clock(t):
        return t.hour * 60 + t.minute
    read = [r for r in whole if r.get("computer_pct") is not None
            and r.get("computer_pct") == r.get("computer_pct")]
    return {
        "days": len(whole), "from": whole[0]["day"], "to": whole[-1]["day"],
        "first": mean([clock(r["first"]) for r in whole]),
        "last": mean([clock(r["last"]) for r in whole if r.get("last")
                      is not None]),
        "in_min": mean([r.get("in_min") for r in whole]),
        "desk_min": mean([r.get("desk_min") for r in whole]),
        "desk_pct": mean([r.get("desk_pct") for r in whole]),
        "computer_pct": mean([r.get("computer_pct") for r in read]),
        "computer_min": mean([r.get("computer_min") for r in read]),
        "phone_min": mean([r.get("phone_min") for r in read]),
        "talking_min": mean([r.get("talking_min") for r in read]),
        "read_days": len(read),
        "breaks": mean([r.get("breaks") for r in whole]),
        "longest_break": mean([r.get("longest_break") for r in whole]),
    }


def cases(people, days=7):
    """The boss's cases (the project's stage 6): a few plain sentences
    from the last `days` days in, each about what the cameras measured --
    "at the desk", never "productive" (CLAUDE.md). [{"title", "text",
    "codes"}], at most four; [] before two employees have a day in."""
    rows = []
    for p in people:
        a = average(p.get("history"), days)
        if a is not None and a.get("desk_min") is not None:
            rows.append((p.get("code", "?"), a))
    if len(rows) < 2:
        return []

    def hm(m):
        return "--" if m is None else "%02d:%02d" % (int(m) // 60 % 24,
                                                     int(m) % 60)

    def h(m):
        return "%.1f h" % (m / 60.0) if m is not None else "--"
    out = []
    most = max(rows, key=lambda r: r[1]["desk_min"])
    out.append({"title": "Longest at the desk", "codes": [most[0]],
                "text": "%s sits at the desk about %s a day -- %s of the "
                        "office day -- over %d day%s in." % (
                            most[0], h(most[1]["desk_min"]),
                            "%.0f%%" % (100 * most[1]["desk_pct"])
                            if most[1]["desk_pct"] is not None else "--",
                            most[1]["days"],
                            "" if most[1]["days"] == 1 else "s")})
    least = min(rows, key=lambda r: r[1]["desk_pct"]
                if r[1]["desk_pct"] is not None else 1.0)
    if least[0] != most[0]:
        out.append({"title": "Most away from the desk", "codes": [least[0]],
                    "text": "%s is at the desk %s of the office day; the "
                            "longest break is usually %s, about %.1f breaks "
                            "a day." % (
                                least[0], "%.0f%%" % (100 * least[1][
                                    "desk_pct"]) if least[1]["desk_pct"]
                                is not None else "--",
                                h(least[1]["longest_break"]),
                                least[1]["breaks"] or 0)})
    early = min(rows, key=lambda r: r[1]["first"]
                if r[1]["first"] is not None else 9e9)
    late = max(rows, key=lambda r: r[1]["last"]
               if r[1]["last"] is not None else -1)
    out.append({"title": "First in, last out", "codes": [early[0], late[0]],
                "text": "%s is usually first in (about %s); %s usually the "
                        "last out (about %s)." % (
                            early[0], hm(early[1]["first"]), late[0],
                            hm(late[1]["last"]))})
    read = [(c, a) for c, a in rows if a.get("read_days")]
    if read:
        best = max(read, key=lambda r: r[1]["computer_pct"] or 0)
        bits = ", ".join("%s %.0f%%" % (c, 100 * (a["computer_pct"] or 0))
                         for c, a in sorted(read, key=lambda r: -(
                             r[1]["computer_pct"] or 0)))
        out.append({"title": "At the computer", "codes": [best[0]],
                    "text": "Of the office day, at the computer: %s (on the "
                            "days the activity was read, from 23 Nov)."
                            % bits})
    return out[:4]


def live(day_act, now, hours=(10, 20)):
    """What the employee is doing right now, from today's passes:
    {"state": desk | away | out | gone | unwatched, "label", "since",
    "minutes", "place"} -- the way the campus page says a room's AC is on."""
    line = [p for p in day_act.get("line") or [] if p[1] <= now]
    day = day_act.get("day")
    if not line:
        return {"state": "unwatched", "label": "Not watched yet today",
                "since": None, "minutes": None, "place": ""}
    if now - line[-1][1] > STALE:
        return {"state": "unwatched", "label": "Not being watched",
                "since": line[-1][1], "minutes": _minutes(line[-1][1], now),
                "place": ""}

    def group(k):
        return "desk" if k in AT_DESK else "away"
    kind = line[-1][2]
    g = group(kind)
    i = len(line) - 1
    # back over the same state -- and over a short hole in the watching (a
    # restart of the loop: 24 Nov, "away since 18:03" was the restart, the
    # desk empty since 17:11)
    while (i > 0 and group(line[i - 1][2]) == g
           and line[i][0] - line[i - 1][1] <= STALE):
        i -= 1
    since = line[i][0]
    place = ""
    start_of_day = pd.Timestamp(day) + pd.Timedelta(hours=DAY_FROM)
    came = [p for p in line if p[2] in AT_DESK and p[1] > start_of_day]
    if g == "desk":
        state = "desk"
        label = {"computer": "At the computer", "phone": "On the phone",
                 "talking": "Talking at the desk"}.get(kind, "At the desk")
    elif not came:
        # Not at the desk yet today -- by now, not by the end of the day.
        state, label, since = "out", "Not in yet", None
    else:
        end = pd.Timestamp(day) + pd.Timedelta(hours=hours[1])
        evening = pd.Timestamp(day) + pd.Timedelta(hours=GONE_HOUR)
        # out through the gate since they left the desk (entrance_watch)
        out_at = [x for x in day_act.get("exits") or []
                  if since - JOINED <= x <= now]
        seen_since = [p for p in line[i:] if p[2] not in ("unseen", "out",
                                                          "left")
                      and p[2] not in AT_DESK]
        if out_at and now >= evening:
            state, label, since = "gone", "Gone home", out_at[-1]
            place = "out through the gate"
        elif out_at:
            state, label = "away", "Out of the building"
            place = "through the gate at %s" % out_at[-1].strftime("%H:%M")
        # how long since they were last at the desk -- not since the away
        # stretch began: a hole in the watching starts that afresh (24 Nov:
        # the laptop slept 21:34-21:55, and at 22:03 people who left at six
        # were "away" again)
        elif now >= end and _minutes(came[-1][1], now) >= 30:
            state, label, since = "gone", "Gone for the day", came[-1][1]
        elif now >= evening and _minutes(came[-1][1], now) >= 30 \
                and not seen_since:
            # 24 Nov: Shamroze saw an employee who had gone home still "in
            # the office" -- half an hour away after five, seen nowhere
            # since and not out through the gate where it saw them: said
            # as what it is, a likelihood.
            state, label, since = "gone", "Probably gone home", came[-1][1]
        else:
            state, label = "away", "Away from the desk"
            confirmed = [p for p in line[i:] if p[2] not in ("unseen", "out")
                         and p[2] not in AT_DESK]
            if confirmed:
                place = confirmed[-1][3]
            else:
                possible = [s for s in day_act.get("possible") or []
                            if since <= pd.Timestamp("%s %s" % (day, s["time"]))
                            <= now]
                if possible:
                    place = "possibly %s" % possible[-1]["room"]
    return {"state": state, "label": label, "since": since,
            "minutes": _minutes(since, now) if since is not None else None,
            "place": place}


# Every desk named on the tab joins the board (Shamroze, 24 Nov: "sare
# employees ki productivity ... jaise pehle banaya waise"): its days from
# the seat notes by place, its activity from desk_watch's reading of every
# desk, from DESK_SINCE -- the day the camera team re-aimed the cameras.
DESK_ACTIVITY = os.path.join("progress", "desks_activity")
DESK_SINCE = "2026-11-19"
# Desks named from the attendance machines alone (25 Nov, Shamroze: the
# faces are not clear from behind -- "baqi tum kar do"): a desk filled after
# the person's IN punches and emptied before their OUT punches, day after
# day, far above chance. Named, and said so: not checked by eye.
BY_ATTENDANCE = os.path.join("people", "named_by_attendance.csv")


def by_attendance(path=None):
    """{desk code: employee_id} of the desks named by the machines alone."""
    path = path or BY_ATTENDANCE
    if not os.path.exists(path):
        return {}
    try:
        d = pd.read_csv(path, dtype=str).fillna("")
    except (OSError, ValueError):
        return {}
    return dict(zip(d["code"], d["employee_id"]))


# 1 Dec (Shamroze: "100% employees ... 140H ki to 100% bnao ... assume
# krna bs isi data se"): every 140-H desk-staff member without a named desk
# given one by a one-to-one assignment over all of them at once -- punch
# timing (desk_match's z) and the AdaFace desk faces together, each person
# to one desk and each desk to one person. Measured on the 69 desks known by
# face or by hand (5-fold, the rest kept named as in life): "strong" (score
# STRONG_ASSIGN and over) 36 of 38 right, "good" (GOOD_ASSIGN and over) 43
# of 50 in all, under it 4 of 15 -- so nothing under GOOD_ASSIGN is named,
# nor a pair the machines' check calls "doubt". They are written to
# named_by_attendance.csv as well, so desk_match's nightly check takes back
# any whose desk is not used while they are inside.
BY_ASSIGNMENT = os.path.join("people", "named_by_assignment.csv")
STRONG_ASSIGN = 1.5
GOOD_ASSIGN = 1.0


def by_assignment(path=None):
    """{desk code: (employee_id, "strong" | "assumed")} of the desks the
    one-to-one assignment named (the latest row a desk; above)."""
    path = path or BY_ASSIGNMENT
    if not os.path.exists(path):
        return {}
    try:
        d = pd.read_csv(path, dtype=str).fillna("")
    except (OSError, ValueError):
        return {}
    return {c: (e, s) for c, e, s in zip(d["code"], d["employee_id"],
                                         d["strength"])}


# 16 Dec: desks named by the sitter's face alone (desk_face_name.py, which
# writes this file; read here, not imported -- it reaches the face models)
BY_FACE = os.path.join("people", "named_by_face.csv")


def by_face(path=None):
    """{desk code: employee_id} of the desks named by face alone."""
    path = path or BY_FACE
    if not os.path.exists(path):
        return {}
    try:
        d = pd.read_csv(path, dtype=str).fillna("")
    except (OSError, ValueError):
        return {}
    return dict(zip(d["code"], d["employee_id"]))


NAME_PROOF = os.path.join("people", "name_check.csv")   # = name_check.OUT


def name_proof(path=NAME_PROOF):
    """{desk code: name_check's last row}, {} where it never ran (read here:
    the hosted page must not reach name_check's face modules)."""
    try:
        d = pd.read_csv(path, dtype=str).fillna("")
        return {r["code"]: r for r in d.to_dict("records")}
    except (OSError, ValueError, KeyError):
        return {}


def desk_people(people, hand, seats, rooms, roster=None, machine=None,
                assigned=None, face=None, proof=None):
    """The board's people for desks named by hand (desks_data.
    load_desk_names) whose employee progress.yaml does not already have,
    and that are not a listed person's own seat: [{code (the desk's), name,
    employee_id, role, department (the room), recorder, channel, seat,
    since, activity, why}]."""
    have = {str(p.get("employee_id")) for p in people if p.get("employee_id")}
    out = []
    for code, (eid, name) in sorted((hand or {}).items()):
        s = (seats or {}).get(code)
        if not s or not eid or str(eid) in have:
            continue
        if any((p.get("recorder"), int(p.get("channel") or 0)) == (s[0], s[1])
               and (float(p["seat"][0]) - s[2]) ** 2
               + (float(p["seat"][1]) - s[3]) ** 2 <= 60.0 ** 2
               for p in people if p.get("seat")):
            continue
        r = (roster or {}).get(str(eid), {})
        # 16 Dec: face -- named by the sitter's face alone (desk_face_name)
        how = "attendance" if (machine or {}).get(code) == str(eid) \
            else "face" if (face or {}).get(code) == str(eid) \
            else "by hand"
        asg = (assigned or {}).get(code)
        strength = asg[1] if asg and str(asg[0]) == str(eid) else ""
        # 22 Dec: does the face in the chair bear the name out (name_check)?
        pr = (proof or {}).get(code) or {}
        out.append({"code": code, "name": name or r.get("name", ""),
                    "how": how, "assigned": strength,
                    "proof": pr.get("status", "") if str(pr.get(
                        "employee_id")) == str(eid) else "",
                    "employee_id": str(eid),
                    "role": ", ".join(x for x in (r.get("designation"),
                                                  r.get("department")) if x),
                    "department": (rooms or {}).get(code, ""),
                    "recorder": s[0], "channel": int(s[1]),
                    "seat": [s[2], s[3]], "since": DESK_SINCE,
                    "activity": DESK_ACTIVITY,
                    "why": ("desk %s, given by the punch times and the desk's "
                            "faces together (%s) -- not checked by eye"
                            % (code, {"strong": "a strong match, ~95% right "
                                                "where tested",
                                      "good": "a good match, ~86% right "
                                              "where tested"}.get(
                                strength, "assumed, a weak match"))) if strength
                    else ("desk %s, named by the attendance machines -- "
                          "not checked by eye" % code) if how == "attendance"
                    else ("desk %s, named by its sitter's face alone (29 of "
                          "29 right where tested) -- not checked by eye"
                          % code) if how == "face"
                    else "desk %s, named on the Progress tab" % code})
        have.add(str(eid))
    return out


@one_look.looked
def build(cfg, today, hours=(10, 20), count=5, folder=SEATS, frm=8, to=24,
          now=None, history_days=20, keep=False):
    """Everything the Progress page draws, desk by desk: the last `count`
    working days up to `today` (YYYY-MM-DD), each day's summary and slots,
    and a usual day over the whole ones (80% of office hours watched);
    the day in focus (`focus`), what is happening now (`live`), and every
    day kept (`history`). keep: finished days' records are kept from one
    build to the next (kept_day; the loop's)."""
    days = working_days(today, count, folder)
    whole = 0.8 * 60 * (hours[1] - hours[0])
    cache = {}
    out = []
    focus = days[-1] if days else today
    now = now if now is not None else pd.Timestamp.now()
    stored = load_history()
    over = pd.Timestamp.now().strftime("%Y-%m-%d")
    of_day = {}

    def files_of(d, acts=None):
        if not keep or d >= over:
            return None
        if (d, acts) not in of_day:
            of_day[(d, acts)] = day_files(d, folder, acts)
        return of_day[(d, acts)]
    try:
        import building
        cams = building.cameras()
    except Exception:                                       # noqa: BLE001
        let_pass.note()
        cams = {}
    # Desks named by hand on the tab (desks_data.load_desk_names) name the
    # five too, where progress.yaml has no name yet.
    hand, seats, rooms, roster = {}, {}, {}, {}
    try:
        import desks_data
        hand = desks_data.load_desk_names()
        dd = desks_data.load() if hand else pd.DataFrame()
        for c, g in (dd.groupby("code") if len(dd) else []):
            seats[c] = (g["recorder"].iloc[0], int(g["channel"].iloc[0]),
                        float(g["x"].iloc[0]), float(g["y"].iloc[0]))
            rooms[c] = str(g["room"].iloc[0])
        # a named desk the activity table dropped keeps its person (1 Dec)
        for c, (rec, ch, x, y, room) in desks_data.named_seats_missing(
                dd, hand).items():
            seats[c] = (rec, ch, x, y)
            rooms[c] = room
        roster = {r["employee_id"]: r for r in desks_data.load_roster()} \
            if hand else {}
    except Exception:                                       # noqa: BLE001
        let_pass.note()
        hand, seats, rooms, roster = {}, {}, {}, {}
    # whose faces were at which desk on each day (21 Dec, seat_days.py)
    sat, seat_of, second = [], {}, {}
    try:
        import desks_data
        sat, second = seat_days(), second_desks()
        need = {r["code"]: None for r in sat}
        need.update({c: None for cs in second.values() for c in cs})
        seat_of = {c: tuple(s) + (rooms.get(c, ""),)
                   for c, s in seats.items() if c in need}
        seat_of.update({c: s for c, s in desks_data.named_seats_missing(
            desks_data.load(), {c: None for c in need if c not in seat_of}
        ).items()} if need else {})
    except Exception:                                       # noqa: BLE001
        let_pass.note()
        sat, seat_of, second = [], {}, {}

    def notes_of(d):
        if d not in cache:
            cache[d] = (notes(d), passes(d))
        return cache[d][0]
    gate = gate_passages(focus)
    # each named desk checked against the attendance machines (desk_match,
    # nightly): the share of its desk time while its person was inside
    try:
        import desk_match
        checks = desk_match.load_checks()
    except Exception:                                       # noqa: BLE001
        let_pass.note()
        checks = {}
    everyone = list(cfg.get("people") or [])
    if cfg.get("auto_desks", True):
        everyone += desk_people(everyone, hand, seats, rooms, roster,
                                by_attendance(), by_assignment(), by_face(),
                                name_proof())

    def by_hand(person):
        for code, (eid, name) in hand.items():
            s = seats.get(code)
            if not s or (s[0], s[1]) != (person.get("recorder"),
                                         int(person.get("channel") or 0)):
                continue
            px, py = (float(v) for v in person.get("seat") or (0, 0))
            if (s[2] - px) ** 2 + (s[3] - py) ** 2 <= 60.0 ** 2:
                return name, eid
        return "", ""
    for person in everyone:
        person = dict(person, presence_only=presence_only(person, cfg))
        hand_name, hand_id = by_hand(person)
        name = person.get("name") or hand_name
        eid = str(person.get("employee_id") or hand_id or "")
        # what they do at the desk: the five's own reading (progress/), or
        # every desk's (desk_watch) for a desk named on the tab
        acts = person.get("activity")
        if second and eid and person.get("seat"):
            import attendance
            more = [list(seat_of[c][:4])
                    for c in second.get(attendance.code(eid), ())
                    if c in seat_of]
            if more:
                person = dict(person,
                              also=list(person.get("also") or []) + more)
        if sat and eid:
            try:
                person = with_seat_days(person, eid, sat, seat_of, notes_of,
                                        files_of)
            except Exception:                               # noqa: BLE001
                let_pass.note()
        rows_today = activity_of(person, focus, acts) if acts else None
        summaries = week(person, days, hours, cache, files_of, (frm, to))
        state = {"state": "out", "label": "Not in today", "since": None,
                 "minutes": None, "place": ""}
        there = on_day(person, focus)
        desk_place = cams.get((there.get("recorder"),
                               int(there.get("channel") or 0)),
                              there.get("department", ""))
        way = []
        try:
            # (23 Dec: a finished day, whose records are kept, was read anew
            # for each of 162 people: 16 s of a past day's board)
            notes_of(focus)
            n, p = cache[focus]
            at_gate = person.get("department") in GATE_BLIND
            seen = [x for x in (cctv_rows(focus, eid, person.get("code")),
                                pd.DataFrame() if at_gate else
                                gate_rows(focus, eid, person.get("code")))
                    if len(x)] if eid else []
            att = punches_of(eid, focus)
            the_day = day_activity(
                person, focus, rows=rows_today, notes=n, passes=p,
                extra=pd.concat(seen, ignore_index=True) if seen else None,
                outside=att["outings"] if att else None)
            the_day["attendance"] = att
            if focus == now.strftime("%Y-%m-%d"):
                state = live(the_day, now, hours)
            the_day["slots"] = kind_slots(the_day, frm, to)
            way = route(the_day, desk_place, cams)
            the_day["stretches"] = stretches(the_day, cams)
            the_day["segments"] = segments(the_day["line"])
            the_day.pop("line", None)
        except Exception:                                   # noqa: BLE001
            let_pass.note()
            the_day = None
        try:
            past = history(person, today, history_days, folder, cache, stored,
                           rows_for=(lambda d, a=acts, who=person:
                                     activity_of(who, d, a))
                           if acts else None,
                           files=lambda d, a=acts: files_of(d, a))
        except Exception:                                   # noqa: BLE001
            let_pass.note()
            past = []
        out.append({
            "focus": the_day,
            "live": state,
            "route": way,
            "desk_place": desk_place,
            "history": past,
            "code": person.get("code", "?"),
            "name": name,
            "employee_id": eid,
            "photo": photo_icon(eid) if eid else "",
            "gate": gate.get(eid, []) if eid and person.get("department")
            not in GATE_BLIND else [],
            "department": person.get("department", ""),
            "presence_only": person["presence_only"],
            # where the desk is (numbers): the dashboard knows a listed
            # employee's own desk from every other desk by it
            "recorder": person.get("recorder"),
            "channel": person.get("channel"),
            "seat": person.get("seat"),
            "also": person.get("also") or [],
            "why": person.get("why", ""),
            "how": person.get("how", ""),
            "machine_check": checks.get(person.get("code", "")) or {},
            "check": person.get("check") or {},
            "days": [{k: v for k, v in s.items()
                      if k not in ("line", "slots")} for s in summaries],
            "slots": [s["slots"] for s in summaries],
            "usual": usual([s for s in summaries if not s.get("before")],
                           whole),
        })
        # Where the day went (places_day, 26 Nov): the focus day's places
        # and each day's minutes by kind -- codes, rooms and minutes, never
        # a name, an ID or a picture. Guarded inside: never stops a page.
        out[-1]["places"], out[-1]["places_days"] = places_of(
            person, eid, days, focus, cache, cams, summaries)
    if keep:
        memo_save()
    return out


def places_of(person, employee_id, days, focus, cache=None, cams=None,
              summaries=None):
    """Where an employee's days went (places_day.board), for build():
    ({"day", "segments": [(start, end, kind, name)], "totals": {kind:
    minutes}} or None, {day: {kind: minutes}}) -- kinds desk, meeting,
    cafe, smoking, prayer, inside (in the building, place not seen), out,
    unknown. The desk's timeline is week()'s (`summaries`), not worked out
    again. (None, {}) when anything is wrong: the page and the loop's
    publish never stop for it."""
    try:
        import places_day
        lines = {s["day"]: s["line"] for s in summaries or []
                 if not s.get("before") and "line" in s}
        return places_day.board(person, employee_id, days, focus, cache,
                                cams, lines=lines)
    except Exception:                                       # noqa: BLE001
        let_pass.note()
        return None, {}


GATE = os.path.join("people", "entrance")


def punches_of(employee_id, day):
    """The attendance machines' day for an employee (attendance.py), or
    None -- no export on this laptop, no punch, or anything wrong with it:
    the page never stops for it."""
    if not employee_id:
        return None
    try:
        import attendance
        return attendance.day(employee_id, day)
    except Exception:                                       # noqa: BLE001
        let_pass.note()
        return None


def gate_passages(day, folder=None):
    """{employee_id: ["HH:MM:SS", ...]}: when the gate camera (Entry H,
    entrance_watch.py) named somebody that day, oldest first. It sees a
    face only on the way OUT -- going in it sees a back -- so these are
    leavings: lunch, a smoke, home (Shamroze, 24 Nov: "in aur out to gate
    se dekhna chahiye"). Named only far above the line, as the gate names
    anybody; empty without the day's file."""
    path = os.path.join(folder or GATE, day + ".csv")
    if not os.path.exists(path):
        return {}
    try:
        d = pd.read_csv(path, dtype=str).fillna("")
    except (OSError, ValueError):
        return {}
    if not {"status", "employee_id", "time"} <= set(d.columns):
        return {}
    d = d[(d["status"] == "named") & (d["employee_id"] != "")]
    return {eid: sorted(g["time"].tolist()) for eid, g in
            d.groupby("employee_id")}


# A small round picture beside a name (Shamroze, 24 Nov: "chota sa icon
# jordo ... unki pic b ajae"): the person's photo from the members
# directory (staff_faces.py keeps it as people/photos/<employee ID>.jpg) --
# never a camera picture -- cut square and shrunk to ICON pixels, a few
# kilobytes, so it can travel inside a progress_days row.
PHOTOS = os.path.join("people", "photos")
ICON = 96


_icons = {}              # {(photo, size): (the file as it stood, icon)}


def photo_icon(employee_id, folder=None, size=ICON):
    """The directory photo of `employee_id` as a small square JPEG, as a
    "data:image/jpeg;base64,..." string; "" with no photo, an ID that is
    not a plain one, or a photo that will not open."""
    import re
    eid = str(employee_id or "").strip()
    if not re.fullmatch(r"[A-Za-z0-9_-]{1,20}", eid):
        return ""
    path = os.path.join(folder or PHOTOS, "%s.jpg" % eid)
    if not one_look.there(path):
        return ""
    # drawn once while the photo stays as it is: every publish drew five
    # hundred of them again (23 Dec)
    of = _stamps([path])
    if _icons.get((path, size), ("",))[0] == of:
        return _icons[(path, size)][1]
    try:
        import base64
        import io
        from PIL import Image
        with Image.open(path) as im:
            im.draft("RGB", (2 * size, 2 * size))   # a big JPEG, read small
            im = im.convert("RGB")
        w, h = im.size
        side = min(w, h)
        # A portrait has the face in its upper half: the square from there.
        left, top = (w - side) // 2, (h - side) // 4
        im = im.crop((left, top, left + side, top + side)).resize(
            (size, size), getattr(Image, "Resampling", Image).LANCZOS)
        buf = io.BytesIO()
        im.save(buf, "JPEG", quality=82, optimize=True)
    except Exception:                                       # noqa: BLE001
        let_pass.note()
        return ""                  # a broken photo is no icon, not an error
    icon = "data:image/jpeg;base64," + base64.b64encode(
        buf.getvalue()).decode("ascii")
    _icons[(path, size)] = (of, icon)
    return icon


# ------------------------------------------------- the hosted page's copy
#
# The hosted dashboard has none of this machine's files, so the loop sends
# it the numbers (progress_track.publish -> progress_days, sql/11): codes,
# departments, times and hours. Never a camera picture. The name, the
# employee ID and the directory-photo icon go too only where progress.yaml
# says `cloud_names: true` (Shamroze, 24 Nov, behind the Progress password).

def office_hours(path="rooms.yaml"):
    """The office day from rooms.yaml's hours, as (10.0, 20.0)."""
    try:
        with open(path, encoding="utf-8") as fh:
            op = ((yaml.safe_load(fh) or {}).get("hours") or {}).get(
                "operations") or {}
    except OSError:
        op = {}

    def h(t, default):
        try:
            a, b = str(t).split(":")[:2]
            return int(a) + int(b) / 60.0
        except (ValueError, AttributeError):
            return default
    return h(op.get("start", "10:00"), 10.0), h(op.get("end", "20:00"), 20.0)


def _jsonable(x):
    """A build() result as plain JSON: times as "ts:<iso>", tuples as
    lists, numpy numbers as Python ones."""
    import datetime as _dt
    if x is pd.NaT or x is None:
        return None
    if isinstance(x, pd.Timestamp):
        return "ts:" + x.isoformat()
    if isinstance(x, (_dt.datetime, _dt.date)):
        return x.isoformat()          # a stage's start or end, from YAML
    if isinstance(x, dict):
        return {str(k): _jsonable(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [_jsonable(v) for v in x]
    if hasattr(x, "item") and not isinstance(x, (str, bytes)):
        try:
            return x.item()
        except (ValueError, AttributeError):
            pass
    return x


def _restore(x):
    if isinstance(x, str) and x.startswith("ts:"):
        return pd.Timestamp(x[3:])
    if isinstance(x, dict):
        return {k: _restore(v) for k, v in x.items()}
    if isinstance(x, list):
        return [_restore(v) for v in x]
    return x


def to_payloads(cfg, people, hours, made):
    """progress_days rows for one day: [(code, json)], one an employee and
    one "_project" (the stages). The name, employee ID and photo icon are
    blanked -- they stay here -- unless progress.yaml says
    `cloud_names: true` (Shamroze, 24 Nov: "name, id, or unki picture,
    teeno bhjdo ... pw protected h to masla nai h")."""
    import json
    share = cfg.get("cloud_names") is True
    rows = []
    for p in people:
        q = dict(p)
        if not share:
            q["name"] = ""
            q["employee_id"] = ""
            q["photo"] = ""
        rows.append((str(p.get("code", "?")), json.dumps(_jsonable(q))))
    project = {"campus": cfg.get("campus", ""),
               "stages": cfg.get("stages") or [],
               "needs": cfg.get("needs") or [],
               "hours": list(hours), "made": made}
    rows.append(("_project", json.dumps(_jsonable(project))))
    return rows


# A row older than the day's last send by this much was not in that send:
# the laptop no longer has it (each send writes every row at once).
STALE_ROW_MIN = 10


def attendance_payload(cfg, campus="140-H", start=10.0, people=None):
    """Every directory employee through a campus's attendance machines,
    for the hosted page (Shamroze, 25 Nov: "jis jis ka banta rahe cloud pe
    add karte raho"): name, ID, designation, department, the usual and
    each day's in / out / hours / outings -- only where progress.yaml says
    `cloud_names: true`, else nothing at all. Numbers and names, never a
    picture. {"rows": [...], "days": [...]} or None. `people`: the board's
    -- who of them has no row here goes in "board_people" with their
    designation and department (21 Dec: they were "Other", unseen)."""
    if cfg.get("cloud_names") is not True:
        return None
    import attendance
    import desks_data
    rows = attendance.summary(campus, start=start)
    if not rows:
        return None
    roster = {attendance.code(r["employee_id"]): r
              for r in desks_data.load_roster()}
    out = []
    for r in rows:
        p = roster.get(r["eid"])
        if not p:
            continue                   # not in the directory: left out
        # and the directory photo's small icon (25 Nov: the Productivity
        # table shows every employee's face from the directory -- never a
        # camera picture)
        out.append(dict(r, name=p.get("name", ""),
                        employee_id=p.get("employee_id", ""),
                        designation=p.get("designation", ""),
                        department=p.get("department", ""),
                        project=p.get("project", ""),
                        photo=photo_icon(p.get("employee_id", ""), size=64)))
    days = attendance.days(campus)
    board_people, have = [], {str(r["eid"]) for r in out}
    for b in people or []:
        eid = attendance.code(b.get("employee_id") or "")
        p = roster.get(eid)
        if p and eid not in have:
            have.add(eid)
            board_people.append(dict(
                {k: p.get(k, "") for k in ("name", "employee_id",
                                           "designation", "department",
                                           "project")},
                eid=eid, photo=photo_icon(p.get("employee_id", ""), size=64)))
    # 16 Dec: the days after the machines' export, as the faces saw them --
    # first / last face (minutes) and how many, per employee: the hosted
    # page's camera-only day (productivity_view.camera_attendance)
    faces = {}
    try:
        import pandas as pd
        import productivity_view
        after = [d.strftime("%Y-%m-%d") for d in pd.date_range(
            pd.Timestamp(days[-1]) + pd.Timedelta(days=1),
            pd.Timestamp.now().normalize())][-14:] if days else []
        keep = {productivity_view._key(r["eid"]) for r in out + board_people}
        faces = {k: v for k, v in productivity_view.face_marks(after).items()
                 if k in keep}
        # 17 Dec (the security head's in / out): today's last face at a
        # turnstile, per employee (minutes) -- the front door's IN / OUT
        today = pd.Timestamp.now().strftime("%Y-%m-%d")
        gate = {k: v for k, v in productivity_view.gate_marks(
            [today]).items() if k in keep}
    except Exception:                                       # noqa: BLE001
        let_pass.note()
        faces, gate = {}, {}
    return {"rows": out, "days": days, "faces": faces, "gate": gate,
            "board_people": board_people,
            "left_out": len(rows) - len(out),
            "visitors": attendance.visitors(campus)}


def from_payloads(rows):
    """(cfg, people, made, hours) back from progress_days rows
    [(code, payload)] or [(code, payload, updated_at)] -- payload a dict
    (psycopg2 reads JSONB so) or text, packed (day_rows.py) or not.

    With updated_at, an employee's row older than the day's "_project" row
    by STALE_ROW_MIN is one the laptop stopped sending, and is left out
    (25 Nov: a desk named on the tab, then listed as P13 -- the desk's
    row stayed, and she was on the page twice; the laptop may not delete).
    And one employee is never shown twice: by employee ID, the listed code
    (P13) over a desk's, else the newer row."""
    from datetime import timedelta
    cfg, people, made, hours = {}, [], "", (10.0, 20.0)
    rows = [tuple(r) + (None,) * (3 - len(r)) for r in rows]
    sent = next((r[2] for r in rows if r[0] == "_project"), None)
    stamp = {}
    for code, payload, at in rows:
        if (sent is not None and at is not None
                and not str(code).startswith("_")
                and at < sent - timedelta(minutes=STALE_ROW_MIN)):
            continue
        stamp[str(code)] = at
        if code in ("_twin_live", "_ac_view", "_gate", "_closed_view",
                    "_waste_view"):
            continue                    # nobody's day (pictures: not read)
        data = _restore(day_rows.unpack(payload))
        if code == "_project":
            cfg.update({"campus": data.get("campus", ""),
                        "stages": data.get("stages") or [],
                        "needs": data.get("needs") or []})
            made = data.get("made", "")
            hours = tuple(data.get("hours") or (10.0, 20.0))
        elif code == "_desks":
            cfg["desks"] = data          # every desk, room by room
        elif code == "_attendance":
            cfg["attendance"] = data     # every employee by the machines
        elif code.startswith("_attendance_"):
            # another campus's employees (27 Nov: "_attendance_141")
            cfg.setdefault("attendance_by", {})[
                code[len("_attendance_"):]] = data
        elif str(code).startswith("_"):
            # the loop's other rows (7 Dec: "_twin_live", the 3D's quick
            # look) are nobody's day
            continue
        else:
            people.append(data)
    def rank(p):
        # a listed employee's code (P13) before a desk's (nvr4.23-3), then
        # the newer row
        code = str(p.get("code", ""))
        at = stamp.get(code)
        return (0 if "." in code else 1,
                at.timestamp() if hasattr(at, "timestamp") else 0.0)
    keep = {}
    for p in people:
        eid = str(p.get("employee_id") or "")
        if eid and (eid not in keep or rank(p) > rank(keep[eid])):
            keep[eid] = p
    people = [p for p in people
              if not p.get("employee_id")
              or keep.get(str(p["employee_id"])) is p]
    people.sort(key=lambda p: str(p.get("code", "")))
    return cfg, people, made, hours


def kind_slots(day_summary_, frm=8, to=24, step=10):
    """progress_track.progress_day's line as `step`-minute slots: the kind
    that held most of each slot, or "unwatched"."""
    begin = pd.Timestamp(day_summary_["day"]) + pd.Timedelta(hours=frm)
    width = step * 60.0
    shares = [{} for _ in range(int(-(-(to - frm) * 60 // step)))]
    for s, e, k, _ in day_summary_["line"]:
        a, b = (s - begin).total_seconds(), (e - begin).total_seconds()
        for i in range(max(0, int(a // width)), len(shares)):
            if i * width >= b:
                break
            held = min(b, (i + 1) * width) - max(a, i * width)
            if held > 0:
                shares[i][k] = shares[i].get(k, 0.0) + held
    return [max(x, key=x.get) if x else "unwatched" for x in shares]


def usual(summaries, whole_min=0.0):
    """A usual day over the days watched for at least `whole_min` minutes of
    office hours (a morning the laptop slept through is not a short day at
    the desk): desk hours, share, first in and last out (as hours of the
    day), and the longest break."""
    seen = [s for s in summaries
            if s["watched_min"] > 0 and s["watched_min"] >= whole_min]
    if not seen:
        return None
    came = [s for s in seen if s["first"] is not None]

    def hour(t):
        return t.hour + t.minute / 60.0

    def mean(xs):
        return sum(xs) / len(xs) if xs else None

    # Desk time over the days they came in: a day off is not a short day
    # at the desk (P4, 18 Nov). How many days they came is said beside it.
    return {
        "days": len(seen),
        "days_in": len(came),
        "desk_h": mean([s["desk_min"] / 60.0 for s in came]),
        "share": mean([s["share"] for s in came if s["share"] is not None]),
        "first_h": mean([hour(s["first"]) for s in came]),
        "last_h": mean([hour(s["last"]) for s in came]),
        "late_h": mean([s["late_min"] / 60.0 for s in seen]),
        "longest_break": max((b[2] for s in came for b in s["breaks"]),
                             default=0.0),
        "breaks_a_day": mean([len(s["breaks"]) for s in came]),
    }
