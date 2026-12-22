"""Desks named by their sitter's face alone -- no attendance machines.

16 Dec (Shamroze: "attendance data nahi hai ... face khud pakdo"): the
machines' export ends 2 Dec (Odoo since), so desk_match and desk_assign,
which need the punch times, have named nothing new since 3 Dec. AdaFace
(desk_ada: every desk's sitter's faces against each person's directory
photo and gate faces) carries on by itself.

Measured 16 Dec on the 118 desks named WITHOUT AdaFace (by hand, the
review PDFs, the machines' pairs): at bar 0.45 and a lead of 0.10 over the
next person, from 5+ pictures, 29 named and 29 right; at 0.40 / 0.10, 39 of
39; at 0.35 / 0.05, 50 of 53. So:

  name    score BAR+ and a lead of GAP+ over EVERYBODY, PICS+ pictures, the
          person not holding a named desk already (a desk whose best is
          somebody with a desk is a second view of theirs, or a neighbour:
          desk_match's rule), the person's own best desk among these too
          (both pick each other), and no other desk wanting them
  doubt   DOUBT_BAR+ with a lead of DOUBT_GAP+, not named -- for ONE
          numbered review PDF (Shamroze replies the wrong numbers only)

21 Dec (Shamroze: "progress wala kaam ... 100%"): two things kept people off
the page who sat in front of a camera every day.
  moved   whoever held a named desk was never looked for at another, so a
          person who changed seats -- or whose camera was turned: 141 Room 27
          -- was lost for good. Now a person whose named desk stood empty on
          every day of the board (empty_homes) is free to be named where
          their face is; the old desk's name goes (people/desk_moves.csv).
  taken   a desk whose machine-given name its own faces deny: 15+ pictures,
   back   the named person at NOT_BAR or less and below the 30th of
          everybody, somebody else at SWAP_BAR by SWAP_GAP (contradicted).
          At a rightly named desk the owner is among the first five on 78 of
          107. A name given by hand is never taken back: it goes to the
          review PDF as "now named", and a reply that says it is wrong
          clears it.
And a person's best desk need only beat their next one by OWN_LEAD (before,
any second desk at DOUBT_BAR held it back): measured on 92 desks in use named
without AdaFace, 15 chosen and 14 right, the fifteenth a desk whose given
name is itself wrong by eye.

22 Dec, a desk seen from above (by_days, room_rows): its faces are under
every bar when looked for among everybody, so they are looked for among the
people likely in that room (room_odds: the machines' punches against the
room's own count), a vote a day. Over the known desks, three days or more for
the same person were theirs at 54 of 54. The unnamed desks are harder -- some
are nobody's own -- so a name by itself needs a face of ROOM_SCORE and good
odds of the room too (three such the first night, right by eye); the rest,
from two days, go to the review PDF.

22 Dec, afternoon, a desk is whose face is at it DAY AFTER DAY (day_by_day,
keeps). The average of all its faces hides two things:
  * a desk several people use has an average too. At 0.38 one was about to be
    named for somebody who had been there on 3 of its 10 days. A name now needs
    most of the desk's days and of its clear faces.
  * people whose name stood on a desk where they had never been seen, their face
    every day at another (elsewhere). While it was at the other one, somebody
    sat at the desk that bore their name -- at two of them, by eye, a woman
    where the name was a man's. Ten such on 22 Dec, right by eye every one;
    those plain enough are moved without asking.
And with the days behind it the average itself need only be DAY_BAR. On 96
known desks taken for unnamed: 36 named and 36 right (29 before), 12 more to be
asked, right too; with their owner taken out of the list, as if they were on
none: not one named, not one asked. (15:20, with the names that day had proven:
46 of 46 of 105.) The desk named is the one they keep on the most days: whoever
sat at the old one on a third of the new one's days at most is moved as well.

Named desks go to people/desk_names.csv (desks_data.save_desk_name) and
people/named_by_face.csv (score, lead, pictures), so the card says "named
by face" and a wrong one can be taken back. Prints desk codes and counts,
never a name; everything it reads and writes stays under people/.

    python desk_face_name.py             what it would name (nothing written)
    python desk_face_name.py --apply     name the confident ones
    python desk_face_name.py --review    also people/face_review.json (doubts)
    python desk_face_name.py --answer 3,5   the review PDF's reply: the
                                         numbers that are WRONG; the rest named
The PDF itself: people/session_handoff/review_pdf_face.py (local) -- only
rows with a picture of the person's own face at that desk.
"""
import csv
import datetime as dt
import json
import os
import sys

import let_pass

BAR = 0.45
GAP = 0.10
PICS = 5
DOUBT_BAR = 0.35
DOUBT_GAP = 0.05
OWN_LEAD = 0.10          # over the person's next-best desk
SWAP_BAR, SWAP_GAP, SWAP_PICS = 0.40, 0.15, 15
NOT_BAR = 0.10           # the named person's own score there, at most
ASK_BAR, ASK_RANK = 0.15, 30
ASK_BEST = 0.30          # nobody nearer than this: faces that say nothing
# 22 Dec: a second place of somebody who has a desk -- the desk beside it, or
# the same one in another camera -- where their face is the first of
# everybody and the two are never taken at once (second_desks). At 0.30 / 0.10
# a known desk was the owner's in 31 of 33.
SECOND_BAR, SECOND_GAP, SECOND_PICS = 0.35, 0.10, 8
SECOND_SLOTS, SECOND_AT_ONCE = 20, 0.05
SECOND_SHARE = 0.75        # of the desk's clear faces theirs: no shared table
# whose a desk is, day after day (day_by_day, keeps)
CLEAR_FACE = 0.30          # a single face this like somebody (= seat_days')
DAY_BAR = 0.35             # the average, where the days say the same
KEEP_DAYS, KEEP_SHARE = 3, 0.65    # their days, of the desk's; and its faces
#                            (0.60 let in a chair of the HR Room many use)
SURE_DAYS = 2              # days where the average is BAR by itself
MOVE_GAP, MOVE_FACES = 0.15, 8     # to take somebody from the desk that bears
#                            their name: the lead, and their clear faces there
MOVE_TIMES = 3             # ... and so many times the days they had at it
MOVE_SHARE = 0.75          # ... and more of the new desk's days and faces: at
#                            0.65 a dim desk of several people was among them
OTHER_DAYS = 2             # somebody else at the desk, by the days' faces
# a vote a day among the room's likely people (by_days, room_rows)
VOTE_BAR, VOTE_GAP = 0.22, 0.08
VOTE_ANY = 0.33            # like anybody this much: the day has a clear face
ROOM_LEAST = 0.03          # chance of the room, to be looked for in it
ROOM_DAYS, ROOM_SHARE = 3, 0.5
ROOM_SCORE, ROOM_ODDS = 0.35, 0.30    # to be named without being asked
ROOM_BACK = 14             # days of faces, and today's
EMPTY_MIN = 60.0         # a desk nobody was at this long on any day ...
EMPTY_DAYS = 4           # ... of this many watched days stands empty
USED_DAYS = 2            # a moved person's new desk: in use on this many
MOVES = os.path.join("people", "desk_moves.csv")
CHECKED = os.path.join("people", "desk_names_checked.csv")
DROPPED = os.path.join("people", "desk_names_dropped.csv")   # = desk_match's
MACHINE = tuple(os.path.join("people", "named_by_%s.csv" % x)
                for x in ("face", "attendance", "assignment"))
BY_FACE = os.path.join("people", "named_by_face.csv")  # = progress_data's
REVIEW = os.path.join("people", "face_review.json")
REJECTED = os.path.join("people", "desk_names_rejected.csv")


def refused():
    """{(desk code, employee id)} a person said no to (review PDFs)."""
    out = set()
    try:
        with open(REJECTED, newline="", encoding="utf-8") as fh:
            for r in csv.DictReader(fh):
                out.add((r.get("code", ""), str(r.get("employee_id", ""))))
    except OSError:
        pass
    # 22 Dec: and the names held now, never given back by a machine
    import name_check
    out |= {(r["code"], str(r["employee_id"]))
            for r in name_check.held_rows()}
    return out


def _pairs(path):
    """{(desk code, employee code)} of a CSV's first two columns."""
    import desk_ada
    out = set()
    try:
        with open(path, newline="", encoding="utf-8") as fh:
            for r in csv.reader(fh):
                if len(r) >= 2 and r[0] != "code" and r[1]:
                    out.add((r[0], desk_ada.k(r[1])))
    except OSError:
        pass
    return out


def empty_homes(people, names):
    """{employee: desk code} of the people whose named desk nobody was at
    for EMPTY_MIN on any of its last days, EMPTY_DAYS of them watched for two
    hours or more. people: the board's; names: {code: employee}. Pure."""
    out = {}
    for p in people or []:
        c = str(p.get("code") or "")
        e = names.get(c)
        days = [d for d in p.get("days") or []
                if (d.get("watched_min") or 0) >= 120]
        if e and len(days) >= EMPTY_DAYS and \
                max(d.get("in_min") or 0 for d in days) < EMPTY_MIN:
            out[e] = c
    return out


def used_days(path=os.path.join("progress", "desks.csv"), last=7):
    """{desk code: days of an hour or more} over the file's last days."""
    per = {}
    try:
        with open(path, newline="", encoding="utf-8") as fh:
            for r in csv.DictReader(fh):
                if float(r.get("in_min") or 0) >= EMPTY_MIN:
                    per.setdefault(r["code"], set()).add(r["day"])
    except (OSError, ValueError, KeyError):
        return {}
    days = sorted({d for v in per.values() for d in v})[-last:]
    return {c: len(v & set(days)) for c, v in per.items()}


def contradicted(desks, machine):
    """Named desks whose own faces deny the name. desks: {code: (pictures,
    [(employee, score) best first], the named person's score, their rank)};
    machine: the codes a machine named. Returns {code: "take back" | "ask"}
    -- pure, for the tests."""
    out = {}
    for c, (n, top, own, rank) in desks.items():
        if n < SWAP_PICS or own is None or rank <= ASK_RANK or not top:
            continue
        lead = top[0][1] - (top[1][1] if len(top) > 1 else 0.0)
        if c in machine and own <= NOT_BAR and top[0][1] >= SWAP_BAR \
                and lead >= SWAP_GAP:
            out[c] = "take back"
        elif own <= ASK_BAR and top[0][1] >= ASK_BEST:
            out[c] = "ask"
    return out


def kept_by_another(owner, sat, near, least=OTHER_DAYS):
    """{named desk: (who sits there, on how many days)} -- where somebody
    else's faces had the desk on `least`+ days (progress_data.seat_days) and
    its owner's on none. near(a, b): two codes are one place. Pure."""
    out = {}
    for c, e in owner.items():
        who, mine = {}, False
        for r in sat:
            if r["code"] != c and not near(r["code"], c):
                continue
            if r["employee_id"] == e:
                mine = True
                break
            who.setdefault(r["employee_id"], set()).add(r["day"])
        if mine or not who:
            continue
        o = max(sorted(who), key=lambda x: len(who[x]))
        if len(who[o]) >= least:
            out[c] = (o, len(who[o]))
    return out


def day_by_day(per, ids, mat):
    """{desk: (days with a clear face, clear faces, {employee: (days mostly
    theirs, faces nearest to them)})}. per: {(desk, day): [vector]}; ids / mat:
    everybody's references, unit rows. Pure."""
    import numpy as np
    out = {}
    for (c, _), faces in per.items():
        f = np.asarray(faces, np.float32)
        if not len(f):
            continue
        s = (f / (np.linalg.norm(f, axis=1, keepdims=True) + 1e-9)) @ mat.T
        near = s.argmax(axis=1)[s.max(axis=1) >= CLEAR_FACE]
        if not len(near):
            continue
        days, n, who = out.get(c, (0, 0, {}))
        for i, m in zip(*np.unique(near, return_counts=True)):
            d, k = who.get(ids[i], (0, 0))
            who[ids[i]] = (d + int(2 * m > len(near)), k + int(m))
        out[c] = (days + 1, n + len(near), who)
    return out


def keeps(rec, e, days=KEEP_DAYS, share=KEEP_SHARE):
    """Whether a desk (its day_by_day record) is e's, day after day. Pure."""
    if not rec:
        return False
    n, faces, who = rec
    d, k = who.get(e, (0, 0))
    return d >= days and d >= share * n and k >= share * faces


def elsewhere(owner, days, tops, checked=()):
    """{employee: the desk that bears their name} of the people never seen at
    it, or on a third of the other's days at most, whose face keeps an unnamed
    desk: free to be named there. days:
    day_by_day()'s; tops: {unnamed desk: (pictures, [(employee, score) best
    first])}; checked: pairs a person confirmed, left alone. Pure."""
    def at(c, e):
        return (days.get(c) or (0, 0, {}))[2].get(e, (0, 0))[0]
    best = {}
    for c, (n, top) in sorted(tops.items()):
        if n < PICS or not top:
            continue
        e, s = top[0]
        lead = s - (top[1][1] if len(top) > 1 else 0.0)
        if s >= DAY_BAR and lead >= MOVE_GAP - 1e-9 \
                and keeps(days.get(c), e, share=MOVE_SHARE) \
                and days[c][2][e][1] >= MOVE_FACES:
            best[e] = max(best.get(e, 0), at(c, e))
    own = {}
    for c, e in sorted(owner.items()):
        if e in best:
            own.setdefault(e, []).append(c)
    return {e: cs[0] for e, cs in own.items()
            if best[e] >= MOVE_TIMES * max(at(c, e) for c in cs)
            and not any((c, e) in checked for c in cs)}


def second_desks(desks, owner, at_once, used, theirs=lambda c, e: 1.0):
    """[(the person's named desk, the second one, employee, score)]. desks:
    {unnamed code: (pictures, [(employee, score) best first])}; at_once(a,
    b): (the share of the less used one's time both were taken by two
    different boxes, that desk's slots); used: {code: days in use};
    theirs(c, e): the share of the desk's clear faces that are e's. Pure."""
    home = {}
    for c, e in sorted(owner.items()):
        home.setdefault(e, c)
    out = []
    for c, (n, top) in sorted(desks.items()):
        if n < SECOND_PICS or not top or used.get(c, 0) < USED_DAYS:
            continue
        e, s = top[0]
        lead = s - (top[1][1] if len(top) > 1 else 0.0)
        if e not in home or s < SECOND_BAR or lead < SECOND_GAP - 1e-9:
            continue
        share, slots = at_once(home[e], c)
        if slots >= SECOND_SLOTS and share < SECOND_AT_ONCE \
                and theirs(c, e) >= SECOND_SHARE:
            out.append((home[e], c, e, round(float(s), 3)))
    return out


def _at_once(days=5):
    """at_once() for second_desks over the last working days' seat notes."""
    import desk_seats
    import desks_data
    import pandas as pd
    import progress_data as pdx
    reg = {d["code"]: d for d in desk_seats.registered(desks_data.CODES)}
    last = pdx.working_days(dt.datetime.now().strftime("%Y-%m-%d"), days)
    n = [pdx.notes(d) for d in last]
    n = [x for x in n if len(x)]
    n = pd.concat(n, ignore_index=True) if n else pd.DataFrame()
    if len(n):
        n = n[(n["at"].dt.hour >= 9) & (n["at"].dt.hour < 22)]
    cams = {k: g for k, g in n.groupby(["recorder", "channel"])} \
        if len(n) else {}
    seen = {}

    def boxes(c):
        if c not in seen:
            d = reg.get(c)
            g = cams.get((d["recorder"], int(d["channel"]))) if d else None
            seen[c] = None if g is None else pdx.desk_notes(
                {"recorder": d["recorder"], "channel": int(d["channel"]),
                 "seat": d["seat"]}, g)
        return seen[c]

    def share(a, b):
        x, y = boxes(a), boxes(b)
        if x is None or y is None or not len(x) or not len(y):
            return 1.0, 0
        both = set(x.index) & set(y.index)
        slots = [set(z["at"].dt.floor(pdx.SLOT)) for z in (x, y)]
        alone = [set(z[~z.index.isin(both)]["at"].dt.floor(pdx.SLOT))
                 for z in (x, y)]
        m = min(len(s) for s in slots)
        return len(alone[0] & alone[1]) / m, m
    return share


def _theirs(refs):
    """theirs() for second_desks: over seat_days' kept days."""
    import numpy as np
    import seat_days
    now = dt.datetime.now()
    per = {}
    for (c, _), fs in seat_days.faces_of(
            [(now - dt.timedelta(days=k)).strftime("%Y-%m-%d")
             for k in range(seat_days.DAYS)]).items():
        per.setdefault(c, []).extend(fs)
    ids = list(refs)
    mat = np.array([refs[i] for i in ids], np.float32)

    def share(c, e):
        if not per.get(c):
            return 0.0
        s = seat_days.unit(np.array(per[c], np.float32)) @ mat.T
        clear = s.max(axis=1) >= seat_days.CLEAR
        if int(clear.sum()) < seat_days.CLEAR_LEAST:
            return 0.0
        return float((s[clear].argmax(axis=1) == ids.index(e)).mean())
    return share


def write_second(look=None):
    """people/desk_second.csv (local): each second place, read beside the
    named desk by progress_data.build. Written afresh every night."""
    import desk_ada
    import progress_data
    w = look or _look()
    no = {(c, desk_ada.k(e)) for c, e in refused()}
    desks = {c: (n, desk_ada.ranked(v, w["refs"]))
             for c, (v, n) in w["vecs"].items()
             if c not in w["owner"] and "." in c}
    got = [g for g in second_desks(
        desks, {c: e for c, e in w["owner"].items()
                if c not in (w.get("kept") or {})}, _at_once(), w["used"],
        _theirs(w["refs"])) if (g[1], g[2]) not in no]
    path = progress_data.SECOND
    with open(path + ".tmp", "w", newline="", encoding="utf-8") as fh:
        c = csv.writer(fh)
        c.writerow(["code", "second", "employee_id", "score"])
        c.writerows(got)
    os.replace(path + ".tmp", path)
    return got


def _kept(owner):
    """kept_by_another() over the kept days."""
    import desk_ada
    import desks_data
    import progress_data
    sat = [dict(r, employee_id=desk_ada.k(r["employee_id"]))
           for r in progress_data.seat_days()]
    df = desks_data.load()
    at = desks_data.named_seats_missing(
        df.iloc[0:0], {c: None for c in set(owner)
                       | {r["code"] for r in sat}}) if sat else {}
    return kept_by_another(
        {c: e for c, e in owner.items() if c in at}, sat,
        lambda a, b: a in at and b in at
        and progress_data._near(at[a], at[b]))


def decide(desks, taken, no=(), days=None, moved=()):
    """desks: {code: (pictures, [(employee, score), ...] best first, over
    everybody)}; taken: employees who hold a named desk; no: refused
    (code, employee) pairs; days: day_by_day()'s, None to go by the averages
    alone; moved: who would leave a desk that bears their name (elsewhere).
    Returns [{code, eid, score, gap, pics, status: "name" | "doubt"}] --
    pure, for the tests."""
    def theirs(c, e):
        return (((days or {}).get(c) or (0, 0, {}))[2]).get(e, (0, 0))
    best = {}
    for c, (n, top) in desks.items():
        if not top:
            continue
        e, s = top[0]
        gap = s - (top[1][1] if len(top) > 1 else 0.0)
        if e in taken or (c, e) in no:
            continue                      # a second view, or refused
        best[c] = (e, s, gap, n)
    # the person's own best desk among these (both pick each other), and
    # how many desks want them
    want = {}
    for c, (e, s, gap, n) in best.items():
        # by the days: a desk they keep before one they share, then the more
        # days of theirs
        want.setdefault(e, []).append((s, c) if days is None else (
            keeps(days.get(c), e), theirs(c, e), s, c))
    out = []
    for c, (e, s, gap, n) in sorted(best.items()):
        mine = sorted(want[e], reverse=True)
        mutual = mine[0][-1] == c
        if days is not None:
            rec, (d, k) = days.get(c), theirs(c, e)
            sure = keeps(rec, e) if e in moved else (
                s >= BAR and keeps(rec, e, SURE_DAYS)) or keeps(rec, e)
            if n >= PICS and mutual and sure and s >= DAY_BAR \
                    and gap >= (MOVE_GAP if e in moved else GAP) - 1e-9:
                status = "name"
            elif s >= DOUBT_BAR and gap >= DOUBT_GAP and mutual and rec \
                    and d >= SURE_DAYS and 2 * k >= rec[1]:
                status = "doubt"
            else:
                continue              # several people's desk, or nobody's yet
            out.append({"code": c, "eid": e, "score": round(float(s), 3),
                        "gap": round(float(gap), 3), "pics": int(n),
                        "status": status, "days": d, "of": rec[0]})
            continue
        # 1e-9: 0.55 and 0.45 are 0.10 apart
        clear = len(mine) == 1 or mine[0][0] - mine[1][0] >= OWN_LEAD - 1e-9
        if s >= BAR and gap >= GAP and n >= PICS and mutual and clear:
            status = "name"
        elif s >= DOUBT_BAR and gap >= DOUBT_GAP:
            status = "doubt"
        else:
            continue
        out.append({"code": c, "eid": e, "score": round(float(s), 3),
                    "gap": round(float(gap), 3), "pics": int(n),
                    "status": status})
    return out


def shared(rec, e, least=OTHER_DAYS):
    """Whether somebody else, of everybody, had a desk (its day_by_day
    record) on `least`+ of its days. Pure.

    22 Dec, the night's names: a desk in the Admin Room was named by_days
    for one of the room's people, theirs on two days -- and on three
    somebody's who is not of that room, whom by_days never looks at. A desk
    two people use is nobody's by the machine: it is asked about."""
    return bool(rec) and any(o != e and d >= least
                             for o, (d, _) in rec[2].items())


def by_days(days, ids, mat, likely, placed):
    """Who sat there, a vote a day: [(person, days for them, days with a
    clear face, mean of their best face a day, mean lead)], best first.
    days: {day: face numbers}; ids / mat: everybody's references; likely:
    who could sit in that room; placed: who has a desk elsewhere (a face more
    like one of theirs is no vote). Pure."""
    import numpy as np
    likely, placed = np.asarray(likely, bool), np.asarray(placed, bool)
    if not likely.any():
        return []
    at = np.where(likely)[0]
    votes, clear = {}, 0
    for faces in days.values():
        f = np.asarray(faces, np.float32)
        if not len(f):
            continue
        s = (f / (np.linalg.norm(f, axis=1, keepdims=True) + 1e-9)) @ mat.T
        mine = np.sort(s[:, likely], axis=1)
        best = mine[:, -1]
        lead = best - (mine[:, -2] if mine.shape[1] > 1 else 0.0)
        other = s[:, placed].max(axis=1) if placed.any() \
            else np.full(len(f), -1.0)
        good = (best >= VOTE_BAR) & (lead >= VOTE_GAP) & (best >= other)
        seen = good | (s.max(axis=1) >= VOTE_ANY)
        if not seen.any():
            continue
        clear += 1
        who = at[s[:, likely].argmax(axis=1)]
        if not good.any():
            continue
        n = np.bincount(who[good], minlength=len(ids))
        w = int(n.argmax())
        if n[w] < 0.5 * seen.sum():
            continue                      # several people, no one's day
        i = np.where(good & (who == w))[0]
        i = i[best[i].argmax()]
        votes.setdefault(ids[w], []).append((float(best[i]),
                                             float(lead[i])))
    return sorted(((e, len(v), clear, sum(x for x, _ in v) / len(v),
                    sum(x for _, x in v) / len(v))
                   for e, v in votes.items()),
                  key=lambda t: (-t[1], -t[3]))


def room_status(days, clear, score, chance):
    """"name", "doubt" or "" for by_days()'s first at a desk. Pure."""
    if days < 2 or days < ROOM_SHARE * clear:
        return ""
    return "name" if days >= ROOM_DAYS and score >= ROOM_SCORE \
        and chance >= ROOM_ODDS else "doubt"


def room_rows(look, got, today=None):
    """(rows, asks) from by_days among the room's likely people. rows:
    propose()'s kind, at the desks nobody is named at, one a desk and a
    person; a desk or a person propose() already names is left alone. asks:
    doubted()'s kind, the named desks where the days name somebody else as
    surely as they would name a new desk (22 Dec: 1 of 132, and by eye the
    name it had was the wrong one). A desk hardly used now is left out."""
    import desk_ada
    import numpy as np
    import room_odds
    import seat_days
    odds = room_odds.odds(look["owner"])
    if not odds:
        return [], []
    today = today or dt.datetime.now()
    days = [(today - dt.timedelta(days=i)).strftime("%Y-%m-%d")
            for i in range(ROOM_BACK + 1)]
    per = {}
    for (c, d), faces in seat_days.faces_of(days).items():
        if "." in c:
            per.setdefault(c, {})[d] = faces
    refs = look["refs"]
    ids = list(refs)
    mat = np.array([refs[i] for i in ids], np.float32)
    sits = set(look["owner"].values()) - set(look["homes"])
    placed = np.array([e in sits for e in ids])
    at = room_odds.rooms_of(per)
    no = {(c, desk_ada.k(e)) for c, e in refused()}
    sure = {o["code"] for o in got if o["status"] == "name"}
    sure_who = {o["eid"] for o in got if o["status"] == "name"}
    checked = _pairs(CHECKED)
    rows, asks = [], []
    for c, by in sorted(per.items()):
        room, now = at.get(c), look["owner"].get(c)
        if not room or c in sure:
            continue
        likely = np.array([e == now or (
            e not in sits and e not in sure_who and (c, e) not in no
            and odds.get(e, {}).get(room, 0.0) >= ROOM_LEAST) for e in ids])
        for e, n, clear, score, lead in by_days(
                by, ids, mat, likely,
                placed & np.array([e != now for e in ids]))[:1]:
            if e == now:
                continue
            chance = odds[e][room]
            st = room_status(n, clear, score, chance)
            if st == "name" and shared((look.get("days") or {}).get(c), e):
                st = "doubt"
            if now:
                if st == "name" and now in refs and (c, now) not in checked:
                    f = np.concatenate([np.asarray(x, np.float32)
                                        for x in by.values()])
                    v = f.mean(axis=0)
                    s = mat @ (v / (np.linalg.norm(v) + 1e-9))
                    own = float(s[ids.index(now)])
                    asks.append({"code": c, "eid": now, "status": "ask",
                                 "own": round(own, 3),
                                 "rank": int((s > own).sum()) + 1,
                                 "pics": len(f), "best": e,
                                 "score": round(score, 3)})
                continue
            if st and look["used"].get(c, 0) >= USED_DAYS:
                rows.append({"code": c, "eid": e, "score": round(score, 3),
                             "gap": round(lead, 3),
                             "pics": sum(len(f) for f in by.values()),
                             "status": st, "days": n, "of": clear,
                             "room": round(chance, 2),
                             "was": look["homes"].get(e, "")})
    # a person at one desk: the one they were at on the most days
    rows.sort(key=lambda o: (-o["days"], -o["score"]))
    out, who = [], set()
    for o in rows:
        if o["eid"] not in who:
            who.add(o["eid"])
            out.append(o)
    return out, asks


def together(got, rows):
    """propose()'s and room_rows() as one list, one row a desk and a person:
    a name before a doubt, then the desk's own days before its average."""
    out = [o for o in got if o["status"] == "name"]
    codes, who = {o["code"] for o in out}, {o["eid"] for o in out}
    for o in sorted(rows, key=lambda o: o["status"] != "name") + [
            o for o in got if o["status"] != "name"]:
        if o["code"] in codes or o["eid"] in who:
            continue
        codes.add(o["code"])
        who.add(o["eid"])
        out.append(o)
    return out


def _board(max_h=48):
    """The people of the loop's last board, today's or (after midnight)
    yesterday's -- progress_data.latest_board takes only a fresh one of
    today; [] when there is none."""
    import pickle
    import time
    import progress_data
    try:
        with open(progress_data.BOARD, "rb") as fh:
            b = pickle.load(fh)
        if time.time() - float(b.get("at") or 0) > max_h * 3600:
            return []
        return b.get("people") or []
    except Exception:                                       # noqa: BLE001
        let_pass.note()
        return []


def _look():
    """What propose() and doubted() judge: the desks' faces, all of them and
    day by day, the people's, the names, who is free to be named elsewhere, and
    the desks in use."""
    import desk_ada
    import desks_data
    import numpy as np
    import seat_days
    names = desks_data.load_desk_names()
    owner = {c: desk_ada.k(e) for c, (e, _) in names.items()}
    board = _board()
    refs = desk_ada.references(sightings=True)
    now = dt.datetime.now()
    per = seat_days.faces_of(
        [(now - dt.timedelta(days=i)).strftime("%Y-%m-%d")
         for i in range(seat_days.DAYS + 1)])
    return {"refs": refs, "days": day_by_day(per, list(refs), np.array(
                list(refs.values()), np.float32)),
            "vecs": desk_ada.desk_vectors(), "owner": owner,
            "homes": empty_homes(board, owner),
            "used": used_days(), "board": board, "kept": _kept(owner)}


def propose(look=None):
    """decide() over the unnamed desks AdaFace has faces for. A person whose
    own desk stands empty may be found at another one in use."""
    import desk_ada
    w = look or _look()
    tops = {c: (n, desk_ada.ranked(v, w["refs"]))
            for c, (v, n) in w["vecs"].items()
            if c not in w["owner"] and "." in c}
    days = w.get("days")
    moved = elsewhere(w["owner"], days, tops, _pairs(CHECKED)) if days else {}
    homes = dict(w["homes"], **moved)
    desks = {c: (n, top) for c, (n, top) in tops.items()
             # an old place nobody sits at now
             if not (top and top[0][0] in w["homes"] and top[0][0] not in moved
                     and w["used"].get(c, 0) < USED_DAYS)}
    got = decide(desks, set(w["owner"].values()) - set(homes),
                 {(c, desk_ada.k(e)) for c, e in refused()}, days, moved)
    for o in got:
        o["was"] = homes.get(o["eid"], "")
    return got


def doubted(look=None):
    """[{code, eid (as named now), status, own, rank, best, score}] -- the
    named desks their own faces deny (contradicted), those in use only."""
    import desk_ada
    import numpy as np
    w = look or _look()
    ids = list(w["refs"])
    mat = np.array([w["refs"][i] for i in ids], np.float32)
    days = {str(p.get("code")): sum((d.get("in_min") or 0) >= EMPTY_MIN
                                    for d in p.get("days") or [])
            for p in w["board"]}
    desks = {}
    for c, e in w["owner"].items():
        if c not in w["vecs"] or e not in w["refs"] or not max(
                days.get(c, 0), w["used"].get(c, 0)):
            continue
        v, n = w["vecs"][c]
        s = mat @ np.asarray(v, np.float32)
        own = float(w["refs"][e] @ v)
        desks[c] = (n, desk_ada.ranked(v, w["refs"]), own,
                    int((s > own).sum()) + 1)
    machine = set().union(*(_pairs(p) for p in MACHINE))
    checked = _pairs(CHECKED)
    what = contradicted(desks, {c for c, e in w["owner"].items()
                                if (c, e) in machine})
    rows = [{"code": c, "eid": w["owner"][c], "status": st,
             "own": round(desks[c][2], 3), "rank": desks[c][3],
             "pics": int(desks[c][0]), "best": desks[c][1][0][0],
             "score": round(float(desks[c][1][0][1]), 3)}
            for c, st in sorted(what.items())]
    # 22 Dec: and those somebody else kept, day after day
    for c, (who, n) in sorted((w.get("kept") or {}).items()):
        if c in what or c not in w["vecs"] or w["owner"][c] not in w["refs"]:
            continue
        v, pics = w["vecs"][c]
        s = mat @ np.asarray(v, np.float32)
        own = float(w["refs"][w["owner"][c]] @ v)
        rows.append({"code": c, "eid": w["owner"][c],
                     "status": "take back" if (c, w["owner"][c]) in machine
                     and n > OTHER_DAYS else "ask",
                     "own": round(own, 3), "rank": int((s > own).sum()) + 1,
                     "pics": int(pics), "best": who,
                     "score": round(float(w["refs"][who] @ v), 3)
                     if who in w["refs"] else 0.0})
    return [o for o in rows if (o["code"], o["eid"]) not in checked]


def take_back(rows):
    """Clear the names doubted() says to take back; returns their codes."""
    import desks_data
    done = []
    for o in rows:
        if o["status"] != "take back":
            continue
        desks_data.save_desk_name(o["code"], "", "")
        _append(DROPPED, [o["code"], o["eid"], "%.2f" % o["own"],
                          "%s: %d faces at the desk are somebody else's"
                          % (dt.datetime.now().strftime("%d %b"),
                             o["pics"])])
        done.append(o["code"])
    return done


def _settle(code, r, homes, at):
    """Name a desk; the person's old one, standing empty or never theirs, is
    let go, and so is one whose name was held for them (name_check)."""
    import desk_ada
    import desks_data
    import name_check
    me = desk_ada.k(r["employee_id"])
    held = [x["code"] for x in name_check.held_rows()
            if desk_ada.k(x["employee_id"]) == me]
    for old in [homes.get(me)] + held:
        if not old or old == code:
            continue
        desks_data.save_desk_name(old, "", "")
        name_check.release(old, r["employee_id"])
        _append(MOVES, [old, code, r["employee_id"], at],
                ["old", "new", "employee_id", "at"])
    desks_data.save_desk_name(code, r["employee_id"], r.get("name", ""))


def _append(path, row, header=None):
    new = not os.path.exists(path)
    with open(path, "a", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        if new and header:
            w.writerow(header)
        w.writerow(row)


def apply(got):
    """Name the "name" ones; returns their desk codes."""
    import attendance
    import desks_data
    roster = {attendance.code(r["employee_id"]): r
              for r in desks_data.load_roster()}
    names = desks_data.load_desk_names()
    homes = {o["eid"]: o["was"] for o in got if o.get("was")}
    taken = {attendance.code(e) for e, _ in names.values()} - set(homes)
    at = dt.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    done = []
    for o in got:
        r = roster.get(attendance.code(o["eid"]))
        if o["status"] != "name" or r is None or o["code"] in names \
                or attendance.code(o["eid"]) in taken:
            continue
        _settle(o["code"], r, homes, at)
        _append(BY_FACE, [o["code"], r["employee_id"], "%.3f" % o["score"],
                          "%.3f" % o["gap"], o["pics"], at],
                ["code", "employee_id", "score", "gap", "pictures", "at"])
        taken.add(attendance.code(o["eid"]))
        done.append(o["code"])
    return done


def review(got, path=REVIEW, named=()):
    """The doubtful ones for the review PDF, as JSON (codes, IDs, scores
    -- under people/, never in git); then the desks named now whose faces
    deny the name (doubted(): "now": True)."""
    import attendance
    import desks_data
    roster = {attendance.code(r["employee_id"]): r
              for r in desks_data.load_roster()}
    rows = []
    # one row a person: their likeliest desk (a "yes" names one desk), and
    # nobody about to be named anyway
    sure = {o["eid"] for o in got if o["status"] == "name"}
    first = {}
    for o in sorted(got, key=lambda o: -o["score"]):
        first.setdefault(o["eid"], o["code"])
    for o in got:
        r = roster.get(attendance.code(o["eid"]))
        if o["status"] != "doubt" or o["pics"] < PICS or r is None \
                or o["eid"] in sure \
                or first.get(o["eid"]) != o["code"]:
            continue
        rows.append({"code": o["code"], "employee_id": r["employee_id"],
                     "name": r.get("name", ""),
                     "designation": r.get("designation", ""),
                     "department": r.get("department", ""),
                     "score": o["score"], "gap": o["gap"],
                     "pics": o["pics"], "was": o.get("was", ""),
                     **{k: o[k] for k in ("days", "of", "room") if k in o}})
    for o in named:
        r = roster.get(attendance.code(o["eid"]))
        if o["status"] == "ask" and r is not None:
            rows.append({"code": o["code"], "employee_id": r["employee_id"],
                         "name": r.get("name", ""),
                         "designation": r.get("designation", ""),
                         "department": r.get("department", ""),
                         "score": o["own"], "gap": 0.0, "pics": o["pics"],
                         "now": True, "rank": o["rank"]})
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(rows, fh, indent=1)
    return len(rows)


NUMBERED = os.path.join("people", "face_review_numbered.json")


def answer(wrong, path=NUMBERED):
    """Shamroze's reply to the review PDF -- the numbers that are WRONG
    (1-based, the PDF's rows, people/face_review_numbered.json): the rest
    are named (checked by eye), the wrong ones refused for good
    (desk_names_rejected.csv, which desk_match and propose() honour). A row
    that is named now ("now") keeps its name, and is not asked again, or
    loses it. Returns (named codes, refused codes)."""
    import attendance
    import desks_data
    with open(path, encoding="utf-8") as fh:
        rows = json.load(fh)
    wrong = {int(n) for n in wrong}
    # 22 Dec: with the held ones -- they are what is asked about
    names = desks_data.load_desk_names(held=True)
    import name_check
    homes = {attendance.code(r["employee_id"]): r["was"] for r in rows
             if r.get("was") in names}
    taken = {attendance.code(e) for e, _ in names.values()} - set(homes)
    at = dt.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    named, no = [], []
    for n, r in enumerate(rows, 1):
        if n in wrong:
            _append(REJECTED, [r["code"], r["employee_id"], "face review",
                               at], ["code", "employee_id", "why", "at"])
            if r.get("now") and attendance.code(names.get(
                    r["code"], ("",))[0]) == attendance.code(
                        r["employee_id"]):
                desks_data.save_desk_name(r["code"], "", "")
                name_check.release(r["code"], r["employee_id"])
            no.append(r["code"])
        elif r.get("now"):
            name_check.release(r["code"], r["employee_id"])
            _append(CHECKED, [r["code"], r["employee_id"], at],
                    ["code", "employee_id", "at"])
        elif r["code"] not in names \
                and attendance.code(r["employee_id"]) not in taken:
            _settle(r["code"], r, homes, at)
            taken.add(attendance.code(r["employee_id"]))
            named.append(r["code"])
    return named, no


def main(argv):
    if "--answer" in argv:
        i = argv.index("--answer")
        wrong = [x for x in (argv[i + 1] if len(argv) > i + 1 else "")
                 .replace(" ", "").split(",") if x]
        named, no = answer(wrong)
        print("named %d, refused %d" % (len(named), len(no)))
        return
    look = _look()
    named = doubted(look)
    if "--apply" in argv:
        back = take_back(named)
        for c in back:                    # free, and its desk unnamed again
            look["owner"].pop(c, None)
    else:
        back = [o["code"] for o in named if o["status"] == "take back"]
    print("named desks their faces deny: taken back %d %s, to ask %d"
          % (len(back), back, sum(o["status"] == "ask" for o in named)))
    got = propose(look)
    try:
        more, asks = room_rows(look, got)
    except Exception as e:                                  # noqa: BLE001
        more, asks = [], []       # the names by face alone never wait for it
        print("by the room: not tonight (%s)" % type(e).__name__)
    had = {o["code"] for o in named}
    named += [o for o in asks if o["code"] not in had]
    print("by the room's people, a vote a day: %d to name %s, %d to ask, "
          "%d named now for somebody else" % (
              sum(o["status"] == "name" for o in more),
              [o["code"] for o in more if o["status"] == "name"],
              sum(o["status"] == "doubt" for o in more), len(asks)))
    got = together(got, more)
    sure = [o for o in got if o["status"] == "name"]
    print("people whose own desk stands empty: %d; found at another: %d"
          % (len(look["homes"]), sum(bool(o["was"]) for o in sure)))
    print("unnamed desks AdaFace can judge: confident %d, doubtful %d"
          % (len(sure), len(got) - len(sure)))
    for camp, pre in (("140-H", ""), ("141-C/D", "cd_")):
        mine = [o["code"] for o in sure
                if o["code"].startswith("cd_") == (pre == "cd_")]
        print("  %s confident: %d %s" % (camp, len(mine), mine))
    if "--apply" in argv:
        done = apply(got)
        print("named: %d %s" % (len(done), done))
        # with tonight's names in hand: whose second place is where
        two = write_second(_look())
        print("second places: %d %s" % (len(two), [g[1] for g in two]))
    if "--review" in argv:
        print("for review: %d -> %s" % (review(got, named=named), REVIEW))


if __name__ == "__main__":
    main(sys.argv[1:])
