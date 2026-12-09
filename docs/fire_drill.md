# 140-H fire drill (game mode in the 3D walk) -- 9 Dec 2026

**Drill / Training Simulation -- not a replacement for the building's real
fire drill.** This label is on the brief, the bar on top, the result card
and the certificate; `fire_drill.problems()` refuses a yaml without it.

## Files

* `fire_drill.yaml` -- the places: stairs (landings per floor), exits, the
  assembly point, extinguishers, which rooms a fire may start in. Every
  place says `source:` -- today all are `andaza` (a guess from the cameras).
  Never draw a stair or exit the building lacks.
* `fire_drill.py` -- checks the yaml (`python fire_drill.py`) and builds
  the page's two scripts (`script_tag()`); a yaml with a problem gives `""`
  and the 3D stays as it was.
* `fire_drill.js` -- the game, a layer of its own. It reads the walk only
  through `window.twinWalk` (one line in `twin_rooms.js`); `twin_rooms.page()`
  adds the scripts before `</body>` (one guarded line in `twin_rooms.py`).
* `test_fire_drill.py`.

Names in the page: no `__` anywhere in the drill (twin_rooms' placeholders
are `__DATA__` etc., and test_management checks none is left).

## How it plays

Walk mode -> "🔥 Fire drill" -> brief (the 5 rules) -> "Yahin se" or
"Random jagah se". A siren (WebAudio, 🔊 to mute), a fire in a room of the
floor (weighted to UPS / inverter / pantry / data centre), smoke spreading
through the doors along the walk's own grid (the fire floor first, the
floors above from the stairwell later), one way out blocked (red BLOCKED
sign and bars -- not told in the HUD, found as in a real fire). Health
drops in smoke, less when crouched (C); too near the fire hurts. Floors
change only on a stair landing (Q down; E up counts as a wrong try); the
lift is never offered. The end is the Assembly Point.

Points: 1000 - 4/s over 1.2x the estimated route - 3 a health point lost -
150 a hint (H: blue dots for 7 s) - 50 a try upward, +100 for crouching in
smoke. Gold 850+, Silver 650+, Bronze 400+. The card shows the way taken on
each floor's map and the lessons. The certificate is a PNG made in the
browser with the name typed there -- nothing is kept or sent (no storage,
no network in the JS; the test checks).

## Routes today (walking 1.2 m/s, 10 s a flight, all guesses)

| Floor | Longest to the assembly point | No way out in the 3D |
|---|---|---|
| Ground | Marketing ~47 s | UPS Room (its door is not in the walk) |
| Basement | DL Department ~59 s | -- |
| First | Room 17 ~79 s | -- |
| Cafe floor | not in the drill yet | its places are islands in the walk |

## Waiting on Shamroze

1. Photos of the fire-exit plans (each floor) -> stairs, exits and the
   assembly point become `source: plan`.
2. Where the assembly point really is.
3. Is there a lift? Where are the extinguishers?
4. Does the back Emergency Exit open? The basement's way out?
5. A second stair, and how the Cafe floor joins the rest.
6. Hosted page + a QR for staff, or laptop only.

Not in v1: "drill from my desk" (laptop or behind a password only, never a
name or desk on the hosted page), scores kept, other scenarios.
