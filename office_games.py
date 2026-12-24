"""Play (24 Dec 2026): a few small games inside the 3D.

Shamroze: "put an agent on some game inside the 3D ... level 1, 2, 3 ... without
it hanging", and an hour later "a Counter-Strike type of game ... so an introvert
can sit at the desk and enjoy".

* Counter Jinn: jinns of cold air have got in at night, they run the ACs and set
  a room's thermostat to 16; a foam blaster crossed with an AC remote, rounds,
  a small shop, three levels.
* Zero to Unicorn: a founder's three minutes, from an idea in the cafe through
  hiring, building and pitching to a valuation; a free run, and one of the day
  (the same for everybody on a date, so that results can be compared).
* Signal ya Shor?: founders pitch in the Board Room, a line at a time. Every pitch is
  a real company as it stood before anybody knew it, its name kept back until the
  call; then who it was, what became of it, what it teaches (Shamroze, 24 Dec: slower,
  so that people learn which products are out there, and that anybody can build one).
* Seed Round: the garden by the pool. Ideas are seeds, water is short; what grows says
  why, what only flowers is pulled out, and there is a goat.
* Unresolved: things break all over the office; run there, mend them by hand, close
  them. Some come back.
* Chai Express: six cups on one hand, three places, before it goes cold.
* Chhupan Chhupai: turn into a chair, a plant or a bin while the guard's torch
  goes by; five snacks, then back to the start.
* Corridor Cricket: tape ball in a corridor, in the garden and on the terrace.
* Table Tennis on the terrace, the last level with the lights gone.

A layer of its own, as the fire drill is. script_tag() is added by one guarded
line in twin_rooms.page() and is a loader of a few hundred bytes: the games are
static/games/*.js and come only when somebody taps "Play a game" (the ask box's
chip, or ?ask=play). The files' own hash stands in their address, so a push is
never played half old, half new. A file missing: no loader, so no chip, and the
3D is what it was.

Just games: no live figure, no person of the office, no name; the stars are kept
in the player's own browser and nothing is sent. The Mosque, the Ablution Area
and the washroom are in no game (OUT, checked by test_games.py).
Pure: no Streamlit, no database.
"""
import hashlib
import os

import let_pass

DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                   "static", "games")
# the shell (menu, sound, score, the way in and out), then a file a game
FILES = ("shell", "jinn", "unicorn", "pitch", "seeds", "fix", "chai", "hide",
         "cricket", "tennis")
LEVELS = {"jinn": 3, "unicorn": 2, "pitch": 3, "seeds": 3, "fix": 3, "chai": 3,
          "hide": 3, "cricket": 3, "tennis": 3}
# never played in, hidden in or run through
OUT = ("Mosque", "Ablution Area", "Washroom", "Cafe Shoe Rack",
       "Cafe Hand Washing")

# A static file's type is the server's guess (Streamlit's comes from the
# laptop's own list, and "nosniff" forbids the browser a second one), so the
# code is read as text and imported from memory; the plain address is the
# second way, for a host that forbids that.
_LOADER = """<script type="module">
const u=n=>new URL('app/static/games/'+n+'.js?v=%s',document.baseURI).href;
const load=n=>fetch(u(n)).then(r=>r.ok?r.text():Promise.reject(n)).then(t=>import(URL.createObjectURL(new Blob([t],{type:'text/javascript'})))).catch(()=>import(u(n)));
let s;const go=f=>(...a)=>(s=s||load('shell').then(m=>m.default(load))).then(o=>o[f](...a));
window.officeGames={open:go('open'),play:go('play'),film:go('film')};
</script>
"""


def mark():
    """The files' own hash, for their address."""
    h = hashlib.sha1()
    for n in FILES:
        with open(os.path.join(DIR, n + ".js"), "rb") as fh:
            h.update(fh.read())
    return h.hexdigest()[:10]


def script_tag():
    """The loader for twin_rooms.page(), or "" when a file is missing (the 3D
    is then exactly as before, and the ask box has no chip for it)."""
    try:
        return _LOADER % mark()
    except Exception:  # noqa: BLE001 -- never in the 3D's way
        let_pass.note()
        return ""
