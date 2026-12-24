"""Ask the building (23 Dec 2026): a question box in the 3D that answers by
flying to the room.

Shamroze sent two things to take in -- a building you talk to (the 3D goes to
the place and says what is wrong there) and a plan whose way to a room is drawn
as a line on the floor -- and asked for both in one: "execute".

* Five questions as buttons, or a room's name typed (English, Roman Urdu, his
  phone's Hindi letters): what needs me now, where everybody is, a free meeting
  room, where the most AC was wasted, tonight's round.
* The answer is a place: the 3D flies there, the room glows, a small card over
  it says what the cameras say now. An AC that goes off while the card waits
  turns it green, by the camera's word.
* "Show the way" draws the way from the Reception as a line, up the stairs the
  building has: the Cafe floor from the first floor's stair (Shamroze, the same
  evening). "Walk it" puts the walk's own figure on it.
* The night round (office_use.night_round) as one line past its rooms.

A layer of its own, as the fire drill is: ask_building.js reaches the 3D only
through window.twinScene and window.twinWalk, and script_tag() is added by one
guarded line in twin_rooms.page(). Without it the 3D is what it was. No outside
AI, nothing kept, nothing sent; rooms only, never a person. A figure said here
is the page's own (live_ac, energy_rooms.seen_week, office_use), never one
worked out in the browser.
"""
import json
import os

import let_pass

JS = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                  "ask_building.js")

# (key, its button)
CHIPS = [("now", "What needs me now?"), ("bill", "Cut the bill"),
         ("play", "Play a game"), ("people", "Where is everybody?"),
         ("free", "Free meeting room"), ("waste", "Most AC waste"),
         ("night", "Night round")]

# What is typed, in the spelling the chat's rules give a word
# (chatbot._spelt): the phrase with the most words found wins.
WORDS = {
    "now": ["now", "abhi", "dhyan", "dhyan dun", "needs me", "attention",
            "masla", "problem", "issue", "issues", "kya dekhun", "zaruri",
            "urgent", "ac on", "ac chal", "khali room ac", "kahan ac on",
            "empty ac on", "look at", "what needs"],
    "people": ["everybody", "everyone", "people", "log", "log kahan",
               "kahan log", "busy", "busiest", "rush", "bheer", "crowd",
               "sab kahan", "sabse zyada log", "zyada log", "where people"],
    "free": ["free", "free room", "free meeting", "meeting room", "meeting",
             "khali meeting", "khali room", "available", "book", "baithna",
             "jagah"],
    "waste": ["waste", "wasted", "wasting", "zaya", "most waste",
              "sabse zyada waste", "sabse zyada energy", "sabse zyada ac",
              "week", "hafta", "7 days", "kharcha", "energy"],
    "bill": ["bill", "bijli", "bijli ka bill", "bill kam", "kam bill",
             "bachat", "save", "saving", "savings", "solar", "solar panel",
             "agar", "what if", "26", "26 degree", "electricity", "paise bachao",
             "cut the bill", "lakh", "crore"],
    "play": ["play", "game", "games", "play a game", "khel", "khelo",
             "khelna", "khelte", "cricket", "table tennis", "tennis", "jinn"],
    "night": ["night", "raat", "round", "guard", "chowkidar", "raat round",
              "night round", "guard round", "walk round"],
}
# words that ask for the way, beside a room's name
WAY = ["way", "route", "raasta", "rasta", "raste", "path", "kaise jaun",
       "kaise jana", "direction", "directions", "le chalo", "kahan hai",
       "take me", "how to get"]


def places(rooms):
    """{the loop's room: its 3D place} for twin_rooms.campus_rooms()."""
    out = {}
    for p in rooms:
        for m in (p.get("members") or [p["name"]]):
            out.setdefault(m, p["name"])
    return out


def running(items, where, rate, duty, since=None, now=None):
    """{place: {"rs": rupees an hour, "on", "of": units, "min": since when it
    runs with nobody in, in minutes}} of the rooms whose AC a camera sees
    running. items: live_ac.rows (its kW, so the figure is the page's own);
    since: {room: when it was first seen so} (proof.episodes), now: the same
    clock. A room the page never alerts on (a server room) is left out."""
    out = {}
    for r in items or []:
        if r.get("state") != "on" or not r.get("alerts", True):
            continue
        place = where.get(r["room"])
        if not place:
            continue
        t = (since or {}).get(r["room"])
        out[place] = {
            "rs": int(round(float(r.get("kw") or 0) * duty * rate)),
            "on": int(r["counted"]) if r.get("exact") else None,
            "of": int(r.get("count") or 1),
            "min": None if t is None or now is None
            else max(0, int((now - t).total_seconds() // 60))}
    return out


def week(rooms, where):
    """[[place, rupees, hours]] of energy_rooms.seen_week's rooms, dearest
    first; what is under a rupee is nothing."""
    out = [[where[r], int(round(rs)), round(h, 1)]
           for r, (rs, h) in (rooms or {}).items()
           if r in where and rs >= 1]
    return sorted(out, key=lambda x: (-x[1], x[0]))


def span(days):
    """"16-22 Dec" of whole days (dates)."""
    if not days:
        return ""
    a, b = min(days), max(days)

    def said(d, month=True):
        return "%d%s" % (d.day, d.strftime(" %b") if month else "")
    return said(b) if a == b else "%s–%s" % (
        said(a, a.month != b.month), said(b))


def free(seats, where):
    """[[place, seats]] of the meeting rooms the 3D has, the smallest first."""
    got = {where[r]: int(n or 0) for r, n in (seats or {}).items()
           if r in where}
    return sorted(([p, n] for p, n in got.items()), key=lambda x: (x[1], x[0]))


def night(got, where):
    """The round's walks for the 3D: {"walks": [{"at": "22:30", "rooms":
    [place]}], "none", "hours"}, or None. got: office_use.night_round."""
    if not got:
        return None
    walks = []
    for w in got.get("walks") or []:
        rooms = []
        for r, _share in w["rooms"]:
            p = where.get(r)
            if p and p not in rooms:
                rooms.append(p)
        if rooms:
            m = int(w["at"])
            walks.append({"at": "%02d:%02d" % (m // 60 % 24, m % 60),
                          "rooms": rooms})
    if not walks:
        return None
    return {"walks": walks, "none": round(float(got["none"]), 1),
            "hours": round(float(got["hours"]), 1)}


def wanted(text, rooms):
    """What a link may ask the 3D for (?ask=...): a button's key or a place's
    own name, else None -- never words of somebody's own put on the page."""
    t = str(text or "").strip()
    return t if t in {k for k, _ in CHIPS} or t in set(rooms) else None


def data():
    """The words the box knows, for ask_building.js (the chat's own rules)."""
    import chatbot
    return {"chips": CHIPS, "words": WORDS, "way": WAY,
            "stop": sorted(chatbot._ROOM_STOP),
            "alias": chatbot._ROOM_ALIAS, "spelt": chatbot.SPELT,
            "hindi": chatbot.HINDI}


def script_tag():
    """The box for twin_rooms.page(), or "" when anything is wrong (the 3D is
    then exactly as before)."""
    try:
        with open(JS, encoding="utf-8") as fh:
            js = fh.read()
        blob = json.dumps(data()).replace("</", "<\\/")
    except Exception:  # noqa: BLE001 -- never in the 3D's way
        let_pass.note()
        return ""
    return ('<script type="application/json" id="askData">' + blob
            + '</script>\n<script type="module">\n'
            + js.replace("</script", "<\\/script") + "\n</script>\n")
