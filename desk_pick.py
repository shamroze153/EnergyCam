"""Desks seen from the side only: five likely people each, for a person to pick.

22 Dec 2026 (Shamroze: "productivity ... 100%"). About a hundred desks in use
have one steady sitter whom the camera sees from the side or above: the same
face every day, and like nobody's photo. What is known beside the face -- the
room a person works in (room_odds) -- brings the right one among five on 47 of
52 known desks held out (16 of the 21 whose face there is weak). Not enough to
name anybody: one person one desk was right on 99 of 99 held out, and yet by
eye 2 of the first 7 new ones were wrong, because at an unnamed desk the right
person may be in no list at all. So a person picks:

    python desk_pick.py --make "title"   people/desk_pick.pdf: a numbered row a
                                         desk, its sitter's clearest pictures
                                         and five photos, A to E (numbers go on
                                         from the review PDF's: `--from 21`)
    python desk_pick.py --answer 21B,24A the reply: those are named, the rest
                                         stay unnamed

The desk's main sitter (main_sitter): the group of faces alike over the most
days; a desk where less than half of the faces are one person's is a shared
one and is not asked about. Everything it writes is under people/ (local).
"""
import csv
import datetime as dt
import glob
import json
import os
import sys
from collections import Counter

import numpy as np

ALIKE = 0.45               # two faces of one sitter, a day apart
OF_THEM = 0.42             # a face near the sitter's middle
DAYS, PICS, SHARE = 3, 5, 0.5
USED = 4                   # days in use of the last seven
OPTIONS = 5
ROWS = 24
FLOOR = 0.004              # chance of a room nothing speaks for
NUMBERED = os.path.join("people", "desk_pick.json")
OUT = os.path.join("people", "desk_pick.pdf")
LETTERS = "ABCDEFGH"


def main_sitter(days):
    """{day: face numbers} -> {"faces", "day", "share", "days"} of whoever sits
    there on the most days, or None. Pure."""
    x, day = [], []
    for d, faces in days.items():
        for v in np.asarray(faces, np.float32).reshape(len(faces), -1):
            n = float(np.linalg.norm(v))
            if n > 0:
                x.append(v / n)
                day.append(d)
    if len(x) < PICS:
        return None
    x, day = np.stack(x), np.array(day)
    near = x @ x.T >= ALIKE
    best = max(range(len(x)), key=lambda i: (len(set(day[near[i]])),
                                             int(near[i].sum())))
    m = near[best]
    for _ in range(3):
        c = x[m].mean(0)
        m = x @ (c / (np.linalg.norm(c) + 1e-9)) >= OF_THEM
        if not m.any():
            return None
    if len(set(day[m])) < DAYS or m.sum() < PICS:
        return None
    return {"faces": x[m], "day": day[m], "share": float(m.mean()),
            "days": len(set(day[m]))}


def scores(sitters, ids, mat):
    """({desk: how like each person its sitter is, against that person's own
    usual at all the desks}) -- the mean of the faces and the best three days.
    Pure."""
    raw = {}
    for c, g in sitters.items():
        s = g["faces"] @ mat.T
        best = np.stack([s[g["day"] == d].max(0) for d in set(g["day"])])
        raw[c] = np.stack([s.mean(0), np.sort(best, 0)[-3:].mean(0)])
    if not raw:
        return {}
    every = np.stack(list(raw.values()))
    mid = np.median(every, 0)
    sd = every.std(0) + np.array([[0.02], [0.03]])
    return {c: ((r - mid) / sd).sum(0) for c, r in raw.items()}


def options(like, ids, odds, room, free, n=OPTIONS):
    """The n likeliest of `free` for a desk in `room`, best first: how like its
    sitter they are and the chance of the room. Pure."""
    s = {e: float(like[i]) + float(np.log(max(
        (odds.get(e) or {}).get(room, 0.0), FLOOR)))
         for i, e in enumerate(ids) if e in free}
    return sorted(s, key=lambda e: -s[e])[:n], s


def look():
    """What rows() needs, read once."""
    import desk_face_name
    import room_odds
    import seat_days
    w = desk_face_name._look()
    today = dt.datetime.now()
    days = [(today - dt.timedelta(days=i)).strftime("%Y-%m-%d")
            for i in range(15)]
    per = {}
    for (c, d), faces in seat_days.faces_of(days).items():
        if "." in c and len(faces):
            per.setdefault(c, {})[d] = faces
    at = room_odds.rooms_of(per)
    sitters = {}
    for c, by in per.items():
        if at.get(c) and w["used"].get(c, 0) >= DAYS:
            g = main_sitter(by)
            if g:
                sitters[c] = g
    ids = list(w["refs"])
    mat = np.array([w["refs"][i] for i in ids], np.float32)
    return {"owner": w["owner"], "homes": w["homes"], "used": w["used"],
            "refs": w["refs"], "ids": ids, "mat": mat, "at": at,
            "sitters": sitters, "like": scores(sitters, ids, mat),
            "odds": room_odds.odds(w["owner"])}


def held_out(w):
    """How often the owner of a known desk is the first / among the options,
    all of them and those whose face there is weak -- counts for the log."""
    import room_odds
    sits = set(w["owner"].values())
    out = Counter()
    known = [c for c in w["like"] if w["owner"].get(c) in w["ids"]]
    for i in range(5):
        held = set(known[i::5])
        owner = {c: e for c, e in w["owner"].items() if c not in held}
        odds = room_odds.odds(owner)
        free = ({w["owner"][c] for c in held} - set(owner.values())) \
            | (set(w["ids"]) - sits)
        for c in held:
            e = w["owner"][c]
            if e not in free or w["sitters"][c]["share"] < SHARE:
                continue
            got, _ = options(w["like"][c], w["ids"], odds, w["at"][c], free)
            weak = float((w["sitters"][c]["faces"]
                          @ w["refs"][e]).mean()) < 0.20
            for k in ("all", "weak") if weak else ("all",):
                out[k] += 1
                out[k + " first"] += got[0] == e
                out[k + " listed"] += e in got
    return dict(out)


def photos():
    """{employee: their directory photo's path}."""
    import attendance
    return {attendance.code(os.path.basename(p).rsplit(".", 1)[0]): p
            for p in glob.glob(os.path.join("people", "photos", "*"))}


def rows(w, no=(), most=ROWS, known=None):
    """[{code, room, share, days, options: [employee, ...]}] for the unnamed
    desks in use with one steady sitter, the surest first. known: who may be
    offered (those with a photo to compare)."""
    free = set(w["ids"]) - (set(w["owner"].values()) - set(w["homes"]))
    if known is not None:
        free &= set(known)
    out = []
    for c, like in w["like"].items():
        g = w["sitters"][c]
        if c in w["owner"] or g["share"] < SHARE \
                or w["used"].get(c, 0) < USED:
            continue
        got, s = options(like, w["ids"], w["odds"], w["at"][c],
                         {e for e in free if (c, e) not in no})
        if got:
            p = np.exp(np.array(sorted(s.values(), reverse=True)))
            out.append({"code": c, "room": w["at"][c],
                        "share": round(g["share"], 2), "days": g["days"],
                        "listed": round(float(p[:len(got)].sum()
                                              / p.sum()), 3),
                        "best": round(s[got[0]], 2), "options": got})
    out.sort(key=lambda r: -r["best"])
    return out[:most]


def parse(reply):
    """"21B, 24 a" -> {21: "B", 24: "A"}; ValueError on anything else."""
    import re
    out = {}
    for x in [x for x in re.split(r"[,;\s]+(?=\d)", reply.strip()) if x]:
        m = re.fullmatch(r"(\d+)\s*[-.:]?\s*([A-Ha-h])", x.strip(" ,;"))
        if not m:
            raise ValueError("not a number and a letter: %r" % x)
        out[int(m.group(1))] = m.group(2).upper()
    return out


def answer(reply, path=NUMBERED):
    """Name the desks picked. Returns (named codes, left codes: a desk or a
    person who has a name by now, or no such row or letter)."""
    import attendance
    import desk_face_name
    import desks_data
    with open(path, encoding="utf-8") as fh:
        asked = {int(r["n"]): r for r in json.load(fh)}
    roster = {attendance.code(r["employee_id"]): r
              for r in desks_data.load_roster()}
    names = desks_data.load_desk_names()
    held = {attendance.code(e): c for c, (e, _) in names.items() if e}
    at = dt.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    done, left = [], []
    for n, letter in sorted(parse(reply).items()):
        r = asked.get(n) or {"code": str(n), "options": []}
        i = LETTERS.index(letter)
        e = r["options"][i] if i < len(r["options"]) else None
        p = roster.get(attendance.code(e)) if e else None
        was = (r.get("was") or {}).get(e, "") if e else ""
        if p is None or (names.get(r["code"]) or ("",))[0] \
                or held.get(attendance.code(e), was) != was:
            left.append(r["code"])
            continue
        desk_face_name._settle(r["code"], p,
                               {attendance.code(e): was} if was else {}, at)
        held[attendance.code(e)] = r["code"]
        done.append(r["code"])
    return done, left


# ------------------------------------------------------------------- the PDF

def _pictures(code, sitter, n=3):
    """The sitter's own kept pictures: the clearest faces, one a day."""
    import desk_ada
    import desk_seats
    import desks_data
    import seat_faces
    if not _pictures.kept:
        seats = desk_ada._load("seats.npz")
        where = seat_faces.seat_desks(
            [{"seat": os.path.basename(p)[:-4]} for p in seats],
            desk_seats.registered(desks_data.CODES))
        for p, v in seats.items():
            d = where.get(os.path.basename(p)[:-4])
            if d:
                _pictures.kept.setdefault(d["code"], []).append((p, v))
        for p, v in desk_ada._load("desk_pics.npz").items():
            _pictures.kept.setdefault(
                os.path.basename(p).rsplit("_", 1)[0], []).append((p, v))
    c = sitter["faces"].mean(0)
    c = c / (np.linalg.norm(c) + 1e-9)
    got = []
    for p, v in _pictures.kept.get(code, []):
        size = float(np.linalg.norm(v))        # AdaFace: the longer, the clearer
        if size and float(np.dot(v, c)) / size >= ALIKE and os.path.exists(p):
            got.append((size, p))
    out, days = [], set()
    for size, p in sorted(got, reverse=True):
        day = os.path.basename(os.path.dirname(p))
        if day not in days:
            days.add(day)
            out.append(p)
    return out[:n]


_pictures.kept = {}


def closer(img, room=0.35):
    """The picture round the yellow box desk_watch drew on it; the whole of
    it where there is none. Pure."""
    import cv2
    b, g, r = (img[:, :, i].astype(int) for i in range(3))
    box = ((b < 110) & (g > 170) & (r > 170)).astype(np.uint8)
    ys = np.where(box.sum(1) >= 14)[0]
    xs = np.where(box.sum(0) >= 14)[0]
    if len(ys) < 2 or len(xs) < 2 or min(np.ptp(xs), np.ptp(ys)) < 12:
        return img
    x0, x1, y0, y1 = xs[0], xs[-1], ys[0], ys[-1]
    side = max(x1 - x0, y1 - y0) * (1 + room)
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    h, w = img.shape[:2]
    side = min(max(side, 0.5 * min(h, w)), h, w)     # twice as near at most
    a = int(min(max(0, cx - side / 2), w - side))
    b_ = int(min(max(0, cy - side / 2), h - side))
    out = img[b_:b_ + int(side), a:a + int(side)]
    return cv2.resize(out, (w, w)) if len(out) else img


def draw(asked, title, path=OUT):
    """The PDF (and a JPG a page beside it); returns the pages."""
    import attendance
    import cv2
    import desks_data
    from PIL import Image
    font = cv2.FONT_HERSHEY_SIMPLEX
    roster = {attendance.code(r["employee_id"]): r
              for r in desks_data.load_roster()}
    faces = photos()

    def fit(img, h, wide):
        k = max(h / img.shape[0], wide / img.shape[1])
        img = cv2.resize(img, None, fx=k, fy=k)
        x = (img.shape[1] - wide) // 2
        return img[:h, x:x + wide]

    def say(img, text, x, y, size=0.5, ink=(60, 60, 60), thick=1):
        cv2.putText(img, str(text), (x, y), font, size, ink, thick,
                    cv2.LINE_AA)
    wide, high = 1240, 300
    drawn = []
    for r in asked:
        img = np.full((high, wide, 3), 255, np.uint8)
        cv2.line(img, (0, high - 1), (wide, high - 1), (210, 210, 210), 1)
        say(img, r["n"], 14, 44, 1.3, (40, 90, 200), 3)
        say(img, r["room"].split(" (")[0], 90, 40, 0.6, (0, 0, 0), 2)
        x = 14
        for p in r["pictures"]:
            pic = cv2.imread(p)
            if pic is not None:
                img[60:260, x:x + 170] = fit(closer(pic), 200, 170)
            x += 176
        say(img, "desk %s" % r["code"], 14, 284, 0.42)
        for i, e in enumerate(r["options"]):
            x = 560 + i * 134
            pic = cv2.imread(faces[e]) if e in faces else None
            if pic is not None:
                img[60:220, x:x + 126] = fit(pic, 160, 126)
            say(img, LETTERS[i], x + 4, 50, 1.0, (40, 90, 200), 2)
            words = (roster.get(e) or {}).get("name", "").split()
            say(img, " ".join(words[:2])[:17], x, 240, 0.42, (0, 0, 0))
            say(img, " ".join(words[2:])[:17], x, 258, 0.42, (0, 0, 0))
            say(img, (roster.get(e) or {}).get("department", "")[:17], x,
                278, 0.38)
        drawn.append(img)
    head = np.full((104, wide, 3), 255, np.uint8)
    say(head, title, 14, 40, 0.9, (0, 0, 0), 2)
    say(head, "Left: who sits at the desk. Right: who it may be. Reply the "
        "number and the letter, for example 21B, 24A.", 14, 70)
    say(head, "Leave out any you are not sure of, or where nobody fits.",
        14, 92)
    pages = []
    for i in range(0, len(drawn), 5):
        page = np.vstack(([head] if not i else []) + drawn[i:i + 5])
        pages.append(Image.fromarray(cv2.cvtColor(page, cv2.COLOR_BGR2RGB)))
    if pages:
        pages[0].save(path, save_all=True, append_images=pages[1:],
                      resolution=110)
        for i, page in enumerate(pages, 1):
            page.save("%s_page%d.jpg" % (path[:-4], i), quality=85)
    return len(pages)


def make(title, first=1, skip=(), most=ROWS):
    """Choose, draw and keep the numbered rows; returns how many."""
    import attendance
    import desk_ada
    import desk_face_name
    import desks_data
    import progress_data
    w = look()
    no = {(c, desk_ada.k(e)) for c, e in desk_face_name.refused()}
    known = set(photos()) & {attendance.code(r["employee_id"])
                             for r in desks_data.load_roster()}
    # the review PDF's desks wait for its own answer; a second place is known
    skip = set(skip)
    try:
        with open(progress_data.SECOND, newline="", encoding="utf-8") as fh:
            skip |= {r["second"] for r in csv.DictReader(fh)}
    except OSError:
        pass
    try:
        with open(desk_face_name.NUMBERED, encoding="utf-8") as fh:
            skip |= {r["code"] for r in json.load(fh)}
    except (OSError, ValueError):
        pass
    asked = []
    for r in rows(w, no, most=10 ** 6, known=known):
        if r["code"] in skip:
            continue
        r["pictures"] = _pictures(r["code"], w["sitters"][r["code"]])
        if len(r["pictures"]) < 2:
            continue
        r["n"] = first + len(asked)
        r["was"] = {e: w["homes"][e] for e in r["options"]
                    if e in w["homes"]}
        asked.append(r)
        if len(asked) == most:
            break
    draw(asked, title)
    with open(NUMBERED, "w", encoding="utf-8") as fh:
        json.dump(asked, fh, indent=1)
    return len(asked)


def main(argv):
    def after(flag, default=""):
        return argv[argv.index(flag) + 1] if flag in argv \
            and len(argv) > argv.index(flag) + 1 else default
    if "--answer" in argv:
        done, left = answer(after("--answer"))
        print("named %d %s; left %d %s" % (len(done), done, len(left), left))
        return
    if "--make" in argv:
        n = make(after("--make", "Whose desk is it?"),
                 int(after("--from", "1")),
                 set(after("--skip").split(",")))
        print("%d desks -> %s" % (n, OUT))
        return
    w = look()
    print("known desks held out:", held_out(w))
    print("unnamed desks to ask about:", len(rows(w, most=10 ** 6)))


if __name__ == "__main__":
    main(sys.argv[1:])
