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

## Walk mode and the room signs (5 Dec night)

Shamroze asked to walk the building like a game and visit every floor, with each room's name outside it. It must never hang.

* **Signs.** Every place with walls has its name on a dark sign over its door, outside (`roomSign`). A place with walls but no door drawn gets a 1.2 m doorway in the middle of its front. Gardens, the courtyard, lanes, the entrance and the skylight get no sign.
* **Walk.** The **Walk** button (140-H only) puts a small figure of our own on the floor shown: teal jacket, amber backpack. It is not taken from any game.
* **Controls.**
  * Desktop: W A S D or the arrows to walk, Shift to run, drag to look, the wheel to come closer. E / Q or the ▲ ▼ buttons change floor. Esc or **Exit walk** leaves.
  * Phone: a stick at the bottom left, drag to look, ▲ ▼ at the bottom right.
  * A place's button in the top bar takes you to its door (inside it, if its door faces another place's wall). A floor's button opens that floor in front of its biggest place.
  * The Commons' steel stair goes between the garden and the terrace.
* **Walls.** Each place's walls and glass are noted as it is built (`glassWall`, `wall`, `wallsOf`). The building's and the annex's facades count too, except their openings and doors. The figure goes through doors and round tree trunks and columns, not through walls. Furniture does not stop it.
* **Camera.** It stays behind the figure. A solid wall that would hide the figure brings it closer. Glass, and walls the line of sight passes over, do not.
* **Never a hang.**
  * Only the floor walked is shown, built the first time it is opened. "Opening …" shows meanwhile.
  * The figure has a soft disc for a shadow. The sun's shadows wait until the figure stands (6 Dec, below).
  * A phone draws at a pixel ratio of 1.
  * Nothing is drawn while the figure stands.
* **Check.** In the page: `window.__rooms.walk()` gives the floor, the position, the walls, frames drawn, draw calls and triangles. `window.__rooms.walkMove(x, z, dx, dz, n)` tries n steps from a plan point. Measured on 5 Dec in headless Edge (software drawing, no GPU):
  * from the way in, the figure stops at the building's front wall (z 15.12) and at the Reception's glass (z 2.96);
  * it walks in through the Lobby Area's doorway;
  * a floor draws about 90–400 calls and 15k–45k triangles, the basement about 1,000 calls and 94k triangles.

Marketing's door faced the HR room's back wall, 0.3 m away, and could not be entered on foot. Since 10 Dec its way in is a door in the frosted side, near the front, where the Left Lane ends; the Admin Room (0.1 m behind the Creative Room on the plan of 9 Dec) has a second door in its side wall, onto the Back Passage. Check with `window.__rooms.door(name)` and a walk from the floor's way in (widest-path over `twinWalk.floorSegs`): UPS Room still cannot be entered; the cafe floor's places are islands until its real layout is known.

### 6 Dec: from above, and the evening look

Shamroze found the first walk boring and jerky. He wanted to see the floor from above while walking, with more of a game feel. The look is our own: an evening palette, not taken from any game.

* **Camera.** It rides high behind the figure, about 12.5 m away and 56° down. A tall phone screen gets it a little higher. **V** or the camera button switches to the old close view and back. It glides after the figure, a little ahead of where it is going, and widens slightly on a run. A tree crown between the camera and the figure turns see-through while it is in the way.
* **No hitches.**
  * The sun's shadows are drawn when a floor opens. After that they catch up only once the figure stands, never mid-stride.
  * While the figure stands, the floors above and below are built a little at a time. Going up then took 270 ms instead of 950 ms in headless Edge.
  * A sunset loading card covers whatever a floor change still takes.
  * The step is cut into 12 cm pieces, so a slow device walks at full speed and never through a wall.
  * A device that lags draws fewer pixels while walking (desktops start at a pixel ratio of 1.25, phones at 1).
  * The view from above draws far less than the close one: on the ground, 230 calls against 1,100.
* **Look.** A low golden sun with a violet fill, a sunset haze over the screen and a pink ring round the figure. The radar (bottom left; top left on a phone) is turned with the camera. A clock and a count of places found sit top right.
* **Places to find.** Every place on the four floors except the garden, courtyard, lanes, streets, parkings, plant yards and stairs: 45 places. Each has a pink beacon just inside its door. Walking in shows its name and "New place found · n of 45". The count is kept in this browser (`localStorage`, `energycam_walk_found`). Entering any place shows its name.
* **Phone.** Walk opens on the whole screen, and the side panel is hidden while walking. Pinch zooms, and the stick pushed far runs.
* **Check.** `window.__rooms.walk()` now also gives the camera mode, distance, places found and beacons. `walkCam('over'|'close')` switches the camera. `walkAdapt(false)` keeps the pixel ratio fixed, for pictures.

## How it is drawn (23-24 Dec)

Every place is still built piece by piece by its builder; what the graphics card gets is something else. All of it is in `twin_rooms.js`, by these names:

* **Joined (`J`, `makeLot`, `joinLot`).** In Outside view, Whole building and the floors, the still pieces of some 12 places (a phone: 7) are joined by what they can be drawn with, and the pieces themselves wait on layer 1 for the finger. A builder needs to do nothing for it; a piece that changes later must say so (`joinAgain(place)`), and what moves carries `userData.moves`. The walk, one room alone and the camera view draw the pieces themselves.
* **A step at a time (`work`, `poke`).** Building, shading, joining, sending pictures and making the programs are small steps with the page free between them; what is on screen comes first. `window.__rooms.join()` says what is left and which steps were slow.
* **Many of a shape (`herdSync`, `INST`, `FAR`).** People and scanned plants are one draw a shape; past 14 m (a phone: 9) their light copies are drawn (`static/far`, made by `walk_tools/far_shapes.py`: run it again when `static/humans` changes).
* **Trees (`tree`, `bed`, `GROVE`, `groveSync`).** `static/trees`, made by `walk_tools/make_trees.py`; which kind stands where is `TREES_AT` and `BEDS`. To change a tree, change its line in `KINDS` there and run it (a minute, no download). They are in the walk too, where the leaves between the camera and the figure step aside. They sway only while pictures are drawn.
* **Sky, sun and haze (`HOURS`, `setHour`, `airy`).** By Karachi's hour, for the views from outside and above at 140-H. `twinScene.hour(16)` sets an hour to look at, `twinScene.hour(null)` the real one.
* **Live figures (`liveStep`).** The places that changed are set a few milliseconds at a time.
* **Nothing is drawn while nothing changes.** Keep it so: whatever changes the picture calls `invalidate(ms)`; the sun's shadows are drawn again only after `R.shadowMap.needsUpdate = true`.
### On a phone (24 Dec)

A phone's browser shuts a page that asks for too much memory, and the page round it with it. Until this day the 3D built and joined
every place of 140-H beside the page, whether anybody looked at it or not: 390 MB and rising within half a minute, where the 3D of
the week before had 134. Now a phone keeps what is on screen:

* `work()` makes ready the places in view and stops; the walk makes a floor ready under its loading card (`leaving`, `floorReady`).
* `letGo()`, at every change of view: joined copies, places, their people, the palette's rows and every picture nothing else uses.
  Programs stay, so coming back to a floor takes one to three seconds.
* `surfNeed()` fetches the photographs of the surfaces that are about to be shown; `picture()` makes them 512 wide at most.
* `SAFE`: a count kept on the phone, cleared after twenty seconds or when the page is left properly. 1: no sun shadows, plain figures,
  light trees. 2: it asks first.
* A layer that shows several floors in turn calls `twinScene.hold(true)`, and `twinScene.pictures()` to wait for the photographs.

To measure: a page of 390 x 800 with a phone's user agent, `performance.memory`, and the sizes given to texStorage2D / bufferData.

## What the rooms are made of (23 Dec)

The block "what the rooms are made of" in `twin_rooms.js` holds them: `surf()` makes a material that carries its size in metres, `box`, `cyl` and `plane` lay it at that size, `dressSurf()` puts the pictures in once they have loaded, and `skirt()`, `ceiling()` and `glassDoor()` add what every room here has. A new surface: one line `surf('name', flat colour, tint, roughness, files, [metres across, metres up], relief)`.

**Cut from Shamroze's own phone photographs of the building** (his word, 23 Dec: bare surfaces only). Each was set square, its light evened out and its edges made to meet; no person, no reflection, no writing, no EXIF, each looked at in full size before a push. Never from a CCTV picture.

| `static/tex/` | Surface | Metres |
|---|---|---|
| `photo_reception_mosaic` | the indigo patchwork tiles behind the Reception's counter | the wall once |
| `photo_reception_coral` | the coral plaster panels beside it | 0.75 x 1.22 |
| `photo_reception_rosette` | the pressed rosette plaster | 0.66 x 0.62 |
| `photo_reception_ash` | the counter's white ash | 0.58 x 0.70 |
| `photo_reception_rug` | the lounge's rug | the rug once |
| `photo_stairs_paint` | the warm white wall paint, everywhere | 0.78 x 0.78 |
| `photo_stairs_wood` | the main stair's tread and riser | a step once |
| `photo_ways_darktile` | the dark 0.6 m tile of the corridors | 1.8 x 1.8 |
| `photo_ways_oak` | the oak boards beside the doors | 0.60 x 1.04 |
| `photo_lounge_plank` | light floor boards | 2.1 x 1.2 |
| `photo_courtyard_turf` | turf, on the floor and (darker) on walls | 0.62 x 0.76 |
| `photo_basement_cement` | trowelled microcement | 1.65 x 1.4 |
| `photo_basement_stone` | the basement's stone tile | 2.4 x 1.2 |

`_diff` is the colour, `_nor` a gentle relief worked out from the same picture's fine detail.

**Drawn by `walk_tools/real_tex.py`** (noise and lines, no photograph): `rr_porcelain` (2.4 m of 1.2 x 0.6 tiles), `rr_tile60` and `rr_greytile` (0.6 m tiles), `rr_comb` (combed plaster), `rr_carpet` (the Board Room's herringbone planks, 2 m), `rr_stonewall` (the cafe's grey stone blocks, 2.4 m), `rr_brick` (the basement's terracotta wall, 1.6 m).

## The furniture (24 Dec)

Each kind is one mesh with its colours in it (`CHK`, drawn with `RS.chair` or, for cloth, `RS.cloth`), made once and used again, so a room of chairs is one or two draw calls after `compactRoom`. `still3()` turns each a little, the same on every load. Heights are the top of the seat or of the table; the figures' hands and hips are fitted to them.

| Function | What | Height, m |
|---|---|---|
| `officeChair` ('work', 'loop') | the black high-back chair; 'loop' has ring arms (basement) | seat 0.51, arms 0.67 |
| `officeChair` ('mesh') | the Small Meeting Room's low back of see-through net (`RS.net`), ring arms | seat 0.51, arms 0.67 |
| `officeChair` ('board') | the white and orange chair of the Board Room | seat 0.51, arms 0.67 |
| `officeChair` ('sled', 'sledK') | the visitor's chair on a bent steel tube | seat 0.51 |
| `shellChair` | the cafe's and Commons' shell on oak legs | seat 0.475 |
| `armchair` | the lobby's blue armchair | seat 0.44 |
| `chesterfield` | the Advisor's black sofa and two armchairs, buttoned in diamonds (`RS.leather`) | seat 0.47, back and arms 0.79 |
| `tubChair` | the first floor lounge's brown chair with its olive roll | seat 0.43 |
| `pouf`, `beanBag` | round poufs, bean bags | 0.42, soft |
| `parkBench`, `logBench` | the courtyard's benches | 0.45, 0.43 |
| desks, meeting and cafe tables | white, ash, oak or the red-brown marble | top 0.77 |
| the lounge's low table | veined stone on a steel cube | top 0.45 |

A seat takes one 24-inch screen, as the cameras show, and `deskThings()` puts a keyboard, a laptop, a bottle, a cup or nothing beside it. `blindWindow()` is the first floor's window with its white blind down, `filmGlass()` the offices' glass with frosted film to 1.95 m, `glassBoardAt()` a glass board on its four studs.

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
