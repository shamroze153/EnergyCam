# 140-H in 3D: how it is put together, and how to correct it

The 3D tab shows the 140-H building on all four floors. It is drawn from the cameras, and since 5 Dec 2026 also from Shamroze's walk-through videos and his spoken walk of the ground floor. **Nothing in it is measured yet.** The building outline (34 x 26 m) and every room size are estimates, squeezed to fit together.

**The site, front to back** (5 Dec, Shamroze):

1. The street and the parking.
2. The way in: the turnstile.
3. **The annex.** It is a separate block at the street edge, not part of the building. It holds the Reception and the Board Room, with the Commons terrace on its roof. Its outline is `ANNEX = [2.8, -3.1, 18.0, 6.0]`. The Commons opens to the garden (`opens: "+z"`): its glass rail and canopy face the garden, and its tiled wall and bench back onto the street (his Commons video, 21-25 s).
4. **The garden** (140H-GF-97). It has lawn, a diamond-laid stone path, and two pools in raised stone walls with plants on their rims, as in his overview video.
5. **The building**, from its own way in: the Main Lobby (140H-GF-98), where the sofas are, and everything else behind it. Its outline is `BUILDING = [0, 15.5, 34, 26]` on every floor.

Every room of the building, on all four floors, was moved 15.5 m back from where it was drawn before.

## Where things live

| What | File |
|---|---|
| Every place: footprint, floor, cameras, kind, style, which side it opens to | `twin_rooms.py`, `ROOMS` |
| What each place holds that uses power (AC, PCs, lights, TV) | `twin_rooms.py`, `ASSETS` |
| How each place is drawn (furniture, materials, lights) | `twin_rooms.js`, one `build*` function per kind |
| The plan: every camera room once, IDs that never change, its rect | `twin_plan.yaml` (checked by `test_management.py`) |
| Colours measured from each room's camera | `twin_colors.yaml` |

**Coordinates.** Metres. `x` runs across the front, from the left as you walk in. `z` runs back from the street. A rect is `[x, z, width, depth]`.

A place on the plan has its rect in two places, `ROOMS` and `twin_plan.yaml`, and both must say the same. Places no camera reads use IDs in the 90s and appear only in `ROOMS`:

| ID | Place |
|---|---|
| 140H-GF-91 | Advisor |
| 140H-GF-92 | GCR |
| 140H-GF-93 | Washroom |
| 140H-GF-94 | Small Meeting Room |
| 140H-GF-95 | Left Lane |
| 140H-GF-96 | Back Passage |
| 140H-GF-97 | Garden (two pools) |
| 140H-GF-98 | Main Lobby (the building's way in) |
| 140H-GF-99 | Courtyard (turf and two trees under the atrium) |

The atrium is cut through the first floor round the courtyard's trees and glazed over on the cafe floor. Its glass roof is the plan place 140H-CF-04 "Atrium Glass", over the courtyard at `ATRIUM = [21.8, 24.8, 5.2, 8.2]` in `twin_rooms.js`. If it moves, change all three: `ROOMS`, `twin_plan.yaml` and `ATRIUM`.

**Which way a room faces.** A room's glass front is at the street side by default. When it opens elsewhere, set `"opens"`:

* `"+x"`: the front faces right (as you walk in);
* `"-x"`: the front faces left;
* `"+z"`: the front faces the back.

The room is then turned: `w` and `d` stay its footprint on the plan, and its builder draws it in its own frame. A room view looks in through that front.

**The building itself** (5 Dec night, from his videos; the structure block in `twin_rooms.js`):

* Each floor has a slab, with a ceiling under it, over the 34 x 26 m outline. The floor between the drawn places has its own finish: grey microcement in the basement, dark planks on the ground floor, warm wood tiles on the first floor, cream tiles on the cafe floor.
* The main block's walls are white, with fine horizontal grooves and white-framed windows. The basement has high windows. On the ground floor, the way in from the garden and the Lobby Area's door are openings, and the back wall has two doors (the washroom's and the emergency exit's). The cafe floor has a parapet, with a brown timber slat screen to the street.
* The annex has red brick at its ends and the Reception's glass to the street and the garden. Its roof is the Commons' floor, with a dark fascia, glass rails and the black steel stair down to the garden.
* Places on an upper floor that lie outside the building (the AC outdoor units, the solar array) stand on steel frames.

**The views.**

* A floor shows its own slab and walls. The walls on the camera's side are hidden as you turn, so the rooms stay in sight. Under an upper floor, the storeys below stand as a plain block on the ground, so nothing floats: the Commons stands on the Reception.
* "Whole building" stacks every floor.
* "Outside view" shows the building whole: walls all round, the ground, roofs, and solar panels on the Prompt Cafe and the Mosque.

Every floor and "Outside view" is fitted to the frame (`fitFrame`): every place's corners stay inside it, the near edge included. To check the fit, run `window.__rooms.fit()` in the page. It gives where the shown places' floor corners land, from -1 to 1.

If the building or the annex moves, change `BUILDING` / `ANNEX` in `twin_rooms.js` and the floor outlines in `twin_plan.yaml`.

## The ground floor, as Shamroze walked it (5 Dec)

He entered by the turnstile. The Reception is in the middle of the annex, with the Board Room beside it. Behind the annex are the garden and its two pools. Then comes the building's Main Lobby, where the sofas are, and inside it the courtyard with grass, trees, benches and the purple "Defy the Odds" kiosk.

* **Right of the lobby:** AutoOS first, then the kiosk, then Creative.
* **Behind Creative:** the Admin room, with the UPS room inside it (its door opens into Admin). Then the washroom.
* **The middle, where the TV is:** a small meeting room, with the IT Head's room beside it.
* **The lane to the left-most:** Room 10 (Wellows in his video, from its green pinboard), the HR room, the very big room (Marketing), and the Advisor's room at the corner of that line.
* **Right-most, by the stairs:** the GCR.

**Commons** is the terrace on the annex's roof, on the first floor, over the Reception and the Board Room. It is not part of the building.

**His layout saves (5 Dec night).** He placed the rooms on the layout page, and these changes followed:

* Cyber Security and Old Finance moved to the first floor. Before the data centre comes a small Meeting Pod, then Old Finance, then Cyber Security.
* Door sides: AutoOS and Creative open to the left (`-x`), and the IT Head's room opens to the right (`+x`).
* The first floor's sitting area is poufs, opening to the back.
* The washroom is just behind the back wall (z 41.75).
* The Mosque was moved 0.3 m left (x 26.3) to keep it inside the cafe floor's outline.

**Not yet settled.** Some spaces are drawn as floor finish only, with no room invented. On the ground floor these are the front between x 17 and 24 (z 15.5 to 20.8), the left-middle and the back strip. The back strip could be Marketing if he makes it bigger.

**The Reception faces the garden** (Shamroze, 5 Dec night: "Reception ka glass front garden ki taraf hy"). It has `opens: "+z"`. Both its cameras see the lawn and the diamond path through the glass. ch16, at the jali end, has the glass on its left. So the lounge end (orange wall, TV, sofa) is toward the Entrance, and the jali end's door leads into the Board Room. Its feature wall backs onto the street.

## Correcting a room after his voice note

1. Find the room in `ROOMS` and change `x`, `z`, `w`, `d` (and `opens` if it faces another way). If it is a plan room, change the same numbers in `twin_plan.yaml`.
2. Run `python test_management.py`. It says if two plan rooms overlap or one leaves the outline.
3. Look at it. Open the 3D tab, or the local preview (`twin-preview` in `.claude/launch.json`, port 8650). It rebuilds from the files on every reload.
4. Commit only those files, and push. The hosted page redeploys by itself.

Never put a camera picture in the repository. The comparison pictures for his phone go to `frames/share/twin/`, which git ignores.

## What would make it real

* Photos of each floor's fire-exit plan: true room positions and sizes.
* Two or three tape measurements (a corridor, a big room) to scale everything.
* His voice note on the ground floor's left and right sides, as he offered.
