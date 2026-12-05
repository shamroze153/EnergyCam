# 140-H in 3D: how it is put together, and how to correct it

The 3D tab shows the 140-H building on all four floors. It is drawn from the cameras, and since 5 Dec 2026 also from Shamroze's walk-through videos and his spoken walk of the ground floor. **Nothing in it is measured yet.** The building outline (34 x 26 m) and every room size are estimates, squeezed to fit together.

**The site, front to back** (5 Dec, Shamroze):

1. The street and the parking.
2. The way in: the turnstile.
3. **The annex.** It is a separate block, not part of the building. It holds the Reception and the Board Room, with the Commons terrace on its roof. Its outline is `ANNEX = [6.6, 1.8, 13.6, 6.9]`.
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

**Which way a room faces.** A room's glass front is at the street side by default. When it opens elsewhere, set `"opens"`:

* `"+x"`: the front faces right (as you walk in);
* `"-x"`: the front faces left;
* `"+z"`: the front faces the back.

The room is then turned: `w` and `d` stay its footprint on the plan, and its builder draws it in its own frame. A room view looks in through that front.

**The building itself.** Each floor has a concrete slab over the 34 x 26 m outline. The annex has its own slab on the ground and first floors, and its roof is the Commons' floor. "Whole building" shows the floors as glassy sheets with their edge lines and corner columns (`showShells` in `twin_rooms.js`). If the building or the annex moves, change `BUILDING` / `ANNEX` there and the floor outlines in `twin_plan.yaml`.

## The ground floor, as Shamroze walked it (5 Dec)

He entered by the turnstile. The Reception is in the middle of the annex, with the Board Room beside it. Behind the annex are the garden and its two pools. Then comes the building's Main Lobby, where the sofas are, and inside it the courtyard with grass, trees, benches and the purple "Defy the Odds" kiosk.

* **Right of the lobby:** AutoOS first, then the kiosk, then Creative.
* **Behind Creative:** the Admin room, with the UPS room inside it (its door opens into Admin). Then the washroom.
* **The middle, where the TV is:** a small meeting room, with the IT Head's room beside it.
* **The lane to the left-most:** Room 10 (Wellows in his video, from its green pinboard), the HR room, the very big room (Marketing), and the Advisor's room at the corner of that line.
* **Right-most, by the stairs:** the GCR.

**Commons** is the terrace on the annex's roof, on the first floor, over the Reception and the Board Room. It is not part of the building.

**Not yet settled.** His walk did not name Cyber Security (now front-left) or Old Finance (now in the back row). Their spots are guesses.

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
