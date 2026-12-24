# AC units and cameras -- both campuses

## 25 Dec 2026, 00:35 -- a flap open with no light seen is told of, never counted

"Shak pe bhi bhej do": `flap_watch.py` tells once of a unit whose flap was seen shut within seven days, now stands open in an
empty room, and whose light no camera shows ("AC looks ON ... please check"). On the pages it stays unread, in rupees nothing.

* `flap_runs: true` (its open flap IS the unit running; seen to shut whenever it was switched off): Prompt Cafe's two Generals,
  one of them in two views. `no_flap_alert: true` (left out): the four marked so in ac_units.yaml.
* First one sent: 141-D MR01, 24 Dec 23:01. By its kept pictures the flap was shut until 23 Dec, noon, open at 14:27 and open
  since, two nights and Thursday, with the room mostly empty. A "shut" read at 07:47 on the 24th was morning glare on the
  white case: by eye it stood open. ASK whether the unit really ran; if it did and shuts its flap when off, `flap_runs: true`.

## 21 Dec 2026, 22:40 -- every unit once more, on the day's own frames

All 38 cameras' frames of 21 Dec (~3,900) replayed through the rules below,
and two "running", two "off" and one unread frame of each unit looked at.

* Every "running" had its light lit and its flap open; every "off" was shut.
* **141 Finance Room was wrong: unread from 16:03 with its display lit.** The
  view check sat on the floor unit (asset 48), and technicians took that unit
  off the wall at 16:03. The check is on the wall's fire sign now: 0.92+ on
  every colour frame of three days, under 0 on a 25 px nudge. Replayed: the
  split ran 11:00-12:15, 13:20-18:40 and 19:05-19:40.
* Thirteen units stood open for hours with no light in view (140-H Reception's
  split, Room 18, Wellows' two, Marketing M3 and M4, AutoOS, 141 Room 6's two,
  Rooms 21 and 29, green carpet's left, MR02): unread, by the rule. Do their
  flaps move, which only a running unit's do? Only Room 21's; the rest stand at
  one angle all day, so movement cannot stand in for the light.

## 21 Dec 2026 -- "on" is the light AND the flap (Shamroze's rule, every unit)

"srf flap open na dekha kro, led + flap open dekha kro." A flap or louvre
standing open is "running" only when the unit's own display or light, in the
same camera, is lit too (`light:` in ac_units.yaml, `ac_detect.with_light`).
Shut = off. Open with the light dark, washed out or not in view = unread.

Of the 39 flap-read units, 15 have their light in view and now read on it
(the cafe's six since both its cameras are read at full size).
Each was measured on the frames kept 19-21 Dec and the recorders' playback
(5-18 Dec), its edge frames looked at by eye, and replayed: with the display
dark, not one frame reads running.

| Unit | Camera | Lit | Dark | Line |
|---|---|---|---|---|
| 141 Room 20, far split | cd_nvr1 ch29 | 46.0+ | 33.4 at most | 40 |
| 141 Room 20, near split | cd_nvr1 ch1 | 15.5+ (from dusk; by day unseen) | 6.5 | 11 |
| -- the same, infrared: read by its display | cd_nvr1 ch1 | 37.5+ | 3.4 | 20 |
| 141 Learning Center, floor unit | cd_nvr2 ch2 | 12.2+ (not in bright light) | 7.3 | 10 |
| 141 Room 32 (2nd floor), above the TV | cd_nvr1 ch25 | 19.0+ | 6.1 | 12.5 |
| 141 Room 32 (green carpet), right split | cd_nvr1 ch16 | 46.0+ | 18.6 | 32 |
| 141 Room 8, ch13's split | cd_xvr3 ch13 | 26.3+ | 10.0 | 18 |
| Marketing M1 | dvr2 ch3 | 35.1+ | 24.1 (lamp's glare) | 30 |
| Marketing M2 | dvr2 ch3 | 15.3+ (washed out from ~16:30) | 4.5 | 9 |
| Prompt Cafe, Kenwood on ch20 | nvr4 ch20 | 14.4+ | 12.8 | 14 |
| 141-C Cafe, tower 1 | cd_nvr1 ch14, full size | 21.5+ | 6.4 | 14 |
| -- tower 2 | ch14 | 30.7+ | 10.2 | 20 |
| -- tower 3, glow over its face | ch14 | 1.28+ | 1.02 | 1.15 |
| -- tower 4, glow | ch14 | 1.11+ | 1.06 | 1.085 |
| -- tower 5, glow (ran only on 19 Dec) | ch14 | 1.18+ | 1.04 | 1.11 |
| -- tower 6, glow | cd_nvr1 ch2, full size | 1.10+ (in 33 of 43 running frames) | 1.04 | 1.08 |

**The cafe (both cameras at 1920x1080 since 21 Dec, `stream: main`).** The
displays are lost in the small picture. A display far off is a few pixels on
a face with a dark window line, so contrast cannot tell lit from dark there:
`glow_min` (ac_detect) asks for the box's brightest tenth over the unit's own
face, and leaves it unread when somebody's head covers that face. Measured on
209 frames of the recorder, 11-21 Dec, then tried on 52 frames the measuring
never saw: 160 readings, none wrong by eye (53 on, 102 off, 5 unread). Tower
6's dot cannot be told in strong daylight or haze: unread then. Tower 2 with
its vanes a little apart and its display dark (17 Dec 16:30 to 18 Dec 11:00)
stays unread. The people count is the same at both sizes (118 / 120 and
62 / 58). Live at 14:25 on 21 Dec: towers 1, 2, 4 and 6 running, 3 and 5 off,
the loop counted the same four. The pictures it keeps (JPEG quality 80) can lose
the dots of towers 4 and 6 that the live picture shows: a replay of kept frames
reads them unread more often than the loop does.

What it caught:

* Room 20's near split ran the nights of 18 and 19 Dec with its display lit
  and was read "off": its flap's tip stood lower than the box. Since 19 Dec
  evening its flap is out with the display dark while the far split was off,
  in a room cooled round the clock: it may run with its display switched
  off. Unread, day and night, until somebody looks.
* Flaps left open after the filter cleaning, display dark: Room 8 on 15 Dec
  10:00-15:00, green carpet and Marketing M2 on 21 Dec. The old rule read
  them running.

**No light in view (24 units, unread when open):**

* Its front was seen while its flap was open, and shows no light: 140-H Reception split (nvr1 ch11);
  Marketing M3 and M4 (M4's white spot is a lamp's reflection, there when
  shut too); Wellows W1 (its lights show only with the lamps off, and are
  read then) and W2; AutoOS's back-wall split; Prompt Cafe's two Generals.
* The camera sees its end or its underside, never its front: Room 17's two,
  Room 18, 141 Room 6's two, Room 8's ch4 unit, Room 21, Room 29, Room 32
  (2nd floor) by the cupboards, 141 MR 01 and MR 02 (1st floor), Reception
  Meeting Room, 141-D MR01 and MR02.
* Not seen running, so not proven: 140-H Reception's tower (nvr1 ch16);
  green carpet's left split (a red light, lit whether it runs or not).

## 20 Dec 2026 audit -- stricter: a wrong "running" or "off" is worse than unknown

Every calibrated block (37 cameras, 50 units) was replayed through
`ac_detect._read_block` over every kept frame of 18-20 Dec (~12,300
pictures, `or_at` and `lamps_off` included). The doubtful readings were
then checked by eye: blips, night running, a view check near its line,
running with the lights off, cameras refused most of the time. The
follow-up table below is unchanged: no unit was added or lost.

Changed in ac_units.yaml. Each change was replayed over all kept frames;
no reading judged right got worse.

| Room, camera | Change | Why | Over the kept frames |
|---|---|---|---|
| 141 Room 32 (green carpet), cd_nvr1 ch16, left split (colour) | `dark_max: 0.40`, `doubt_std: 30` | On 19 Dec a bright patch of light moved across the shut flap. It read "running" (55-73), but the box was not dark (0.49-0.72, while the open line is near black). `colour_max` was tried and dropped: the morning light turns this wall blue, and 16 shut frames would have gone unread | 5 false "running" -> unread; 2 doubtful "off" -> unread; the other 235 unchanged |
| 141 Room 20, cd_nvr1 ch29, far split | `dark_max` 0.55 -> 0.45 | Midday sun on the unit's face took the shut louvre to 0.48-0.58. Open is 0.43 at most. The near unit was running then: the two take turns | 2 false "running" (19 Dec 11:51, 12:03) -> off |
| 141 Room 20, cd_nvr1 ch1, near split through the glass | `doubt_std: 5.0` | The flap swings. It stood just beside the box while plainly out, and read "off" at 7.1-9.6; shut is 3.4 at most | 4 wrong "off" -> unread |
| Prompt Cafe, nvr4 ch20, Kenwood | `or_at` [1794,190,1810,204], line 11.5 | It ran 18 Dec 14:26-16:40, but read "off" in 4 frames when the flap stood lower. The tip there reads 13.5-29; every shut frame (237) reads 8.9 at most | 4 wrong "off" -> running; no shut frame changed |
| AutoOS, dvr2 ch10, second split (display) | its `anchor_also` dropped | That second view check matched the room with the lamps on (0.55-0.61). The display cannot be seen then, so 14 frames on 18 Dec read a blind "off". The first view check alone matches every lamps-off frame (0.86+) and no lamps-on one (0.47 at most) | 14 blind "off" -> unknown |

Checked and right as they are: the Mosque's displays, including the night
runs; Room 26's two displays; Room 20 ch1's night run (flap plainly out);
the 141-C cafe towers; Room 6; Room 29 and MR 01 (1st floor) through
`or_at`; Room 8's short runs on ch13 and ch4 (18 Dec 17:45 and 18:23,
19 Dec 17:22-17:36, louvre visibly open); Room 17; Room 18; Marketing;
Wellows; 141-D MR01 and MR02; Room 21's evening run.

Still unknown, and a person is needed:

* **H First Floor Lobby (nvr1 ch22)**: since 18 Dec 00:17, yellow and
  black party balloons hang in front of the Kenwood. The view check
  refuses every frame (0.22-0.51), which is right. Take the balloons
  down. Until then this unit is unknown.
* **Prompt Cafe ch14**: balloons in front of both Generals until 19 Dec
  17:07 (unread or refused, as meant), then read again. General 2 is
  still refused most of the time.
* **141 Room 27 (cd_xvr1 ch7)**: still 1280x720 with another view, refused
  on every frame. The camera must be turned back, or the room
  recalibrated.
* **141 Room 32 (2nd floor), ch25, split by the cupboards**: its view check
  sits on the cupboard's plain face. It refuses about two thirds of the
  colour frames, including all of 19 Dec's day; the camera moves less
  than 2 px. That is safe, but the unit is blind much of the time. Its
  view check should move to something with shape, such as the "67" label
  or the case's edge, checked over more days.
* **140-H Reception split (nvr1 ch11)**: 18 Dec 18:18 read "off" between
  two running frames. The louvre looks shut there (a swing at its
  narrowest, as noted on 19 Nov), and its contrast cannot be told from a
  shut evening. Left as it is.
* Nights stay unread wherever a room goes infrared and has no infrared
  block (Finance, MR 02 (1st floor), Room 6, Room 21, Room 29, 141-D MR01,
  Marketing ch3). Wellows and AutoOS refuse in the dark. All of this is
  unknown, never off.

## Where it stands (17 Dec 2026) -- the follow-up table

Every camera of both campuses (187) looked at on 16 Dec, and up to five
weeks of recordings. **In camera** = some part of the unit is in some
camera's picture now; **calibrated** = read by the loop now.

| Campus | Part | Units | In camera | Calibrated |
|---|---|---|---|---|
| 140-H | Basement | 6 | 3 | 2 |
| 140-H | Ground floor | 23 | 14 | 12 |
| 140-H | First floor | 22 | 5 | 4 |
| 140-H | Cafe and mosque | 7 | 5 | 5 |
| **140-H** | | **58** | **27** | **23** |
| 141-C/D | Ground floors | 45 | 16 | 12 |
| 141-C/D | First floors | 15 | 7 | 6 |
| 141-C/D | Second floors | 16 | 9 | 9 |
| **141-C/D** | | **76** | **32** | **27** |
| **Both** | | **134** | **59** | **50** |

"Units" is the surveys' list, with two each in Room 20, Room 26 and Room 32
(green carpet) (Shamroze, 17 Dec; it said one). The campus pages' tile differs
a little: it counts Room 27's two as read (they are out of the frame until
ch7 is turned back) and the Basement's two that ch23 lost, and not the HR
Room's and 140-H Lobby Area's.

**Names chosen by us, not by Shamroze (17 Dec; he: "apne hisaab se badal lo").**
141-D has three rooms that the cameras and the seating sheet share between two
numbers, told apart by eye:

| Room on the page | Cameras | Looks | Why this name |
|---|---|---|---|
| 141 Room 32 (2nd floor) | cd_nvr1 ch25, ch26 | white tiles, a TV, 3 ACs | the name given on site with Shamroze, 12 Nov |
| 141 Room 32 (green carpet) | cd_nvr1 ch16, ch24 | green striped carpet, a long table, 2 ACs | he called it "Room 32, not a meeting room" (17 Dec); until then "141 Room 32 Meeting Room (2nd floor)" |
| 141 Room 21 (1st floor) | cd_nvr1 ch23 | grass carpet, a brick wall | the recorder's own name for ch23; ch24 was filed here too until 17 Dec |

The database keeps each row under the name it was written with, and the
camera's role cannot change it, so a renamed room lists its old names in
rooms.yaml `was:` and every page reads those rows as its own
(`ledger_data.carry_over`). To correct a name: its `name:` line, the old name
added to `was:`, and the same key in ac_units.yaml (and twin_colors.yaml).
Room 21's counts before 17 Dec include ch24's people: the two rooms' past rows
cannot be pulled apart.

**The seven DR rooms (140-H, first floor) are not watched, on purpose.** Each
has an AC; Shamroze, 17 Dec: their on and off is not to be looked at. They stay
on the bill (rooms.yaml, `unwatched_units`) and in "Units" above, and in no
other count: the one split that shows at nvr1 ch23's left edge, behind a glass,
is not "in camera" here, not to be calibrated and not to be asked about again.

**In camera and not read (9), each looked at hour by hour, 16-17 Dec:**

| Unit | Camera | Why not |
|---|---|---|
| DL Department's | dvr2 ch1, right edge | side on; 160 frames, 30 Nov - 14 Dec: only the light changes |
| HR Room's | dvr2 ch2 | the camera sits over it: the top grille only |
| Data Centre Operations' | dvr2 ch6, left edge | beside the lens, plain white |
| 140-H Lobby Area's | xvr3 ch4, right edge | end on, half of it, a noisy picture. Not in the survey's list under that name (Reception's third?) |
| 141 Room 7's (asset 21) | cd_xvr3 ch1 | beside the lens, its end only: no change, 28 Nov - 17 Dec |
| Learning Center's "25" and the one top right | cd_nvr2 ch2 | both from the side: no change, 28 Nov - 17 Dec |
| 141 Finance's floor unit (asset 48) | cd_nvr1 ch30 | from behind: no change, 2-14 Dec |
| 141 IT Sub Store's | cd_nvr1 ch18, top left | its end only: no change, 2-17 Dec |

17 Dec, from the recorders, nobody switching: ten more units since the
evening's list -- Room 17's two, Room 18's, Room 6's second, both of Room 20's
(one through the lobby's glass, `ac_from`), Room 32 Meeting Room's left one,
both of Room 8's (ch4 and ch13) and AutoOS's second (its display, only with
the room's lamps off). Lesson: "nothing on it changes" over three days meant
only that it had not run: Room 32 Meeting Room's left one ran on one day of
the fortnight before (3 Dec), AutoOS's second on one (8 Dec).
17 Dec, 04:00-06:09: every calibrated unit replayed over 150-400 frames of 30
Nov - 17 Dec, a sheet of each looked at. Two things had made running units read
"off" or "the camera has moved" for hours at a time:

* **A flap seen end on stops at three to five angles**, its tip in another
  place at each. `or_at:` lists them all: Room 29, both of Room 6's, 141-D
  MR01, MR 01 and MR 02 (1st floor), Room 17's on ch3. The page's hours for
  these up to the loop's next restart are too low.
* **A view check that takes in a lamp, or was drawn by day only**: AutoOS,
  Marketing's M1-M3, the Prompt Cafe's General 1, Room 26's left one, the
  Mosque's top one (8 and 14 Dec, 19:40), Room 8's on ch13 (it ran on 16 Dec at
  02:19), 140-H Reception's split (10 Dec, 21:51-23:16 with the lamps off) and
  Room 32 Meeting Room's right one (8, 10 and 11 Dec evenings). Each now has one
  that matches every frame, lamps on or off, and no nudge of the camera.

What a camera still cannot say: the first floor lobby's Kenwood while the lamp
over it is on (its front is burnt white: unknown), AutoOS's second with the
room's lamps on, Room 8's on ch4 with its flap swung up, and any unit in a room
too dark to see it.

The cameras to turn, with numbers: `frames/share/ac_relocate_140H.jpg` and
`ac_relocate_141.jpg` (local) and docs/camera_work_list.md.

16 Dec, night: 141-C/D from the kept frames of 14-16 Dec, every frame looked
at by eye, nobody switching. Most of its splits hang beside the camera, end
on, and their flap sticks out past the case when they run: a small box on the
wall where only the open flap comes reads each. Eleven units added -- Room 6,
Reception Meeting Room, MR 01 and MR 02 (1st floor), Room 32's second, Room 32
Meeting Room, 141-D MR01 and MR02, Room 29, and both of Room 26's on ch15 by
their displays -- and 140-H's Prompt Cafe Kenwood on ch20 is read again. None
read wrong on any frame checked. How the figures above moved:

* Room 27's two are not counted: ch7 sends 1280x720 now and looks at desks,
  no AC in it. They come back when the camera does.
* Room 26 has two splits, both on ch15 (the camera was turned up since
  November). The 19 Nov "unit" on ch10's right wall is a roller blind's head
  box -- its chains hang below it -- and the case beside ch10 is the left
  split again. ch16's room has two. The surveys said one each; two it is
  (Shamroze, 17 Dec).
* cd_nvr1 ch24, filed under Room 21 until 17 Dec, shows the same people at
  the same table as ch16, and its unit the same hours to the minute: one
  room (green striped carpet), now Room 32 (green carpet) with both cameras.
  ch23 (grass carpet, a brick wall) stays Room 21 and has a split of its own
  at the top right; Room 32's ch25 and ch26 (white tiles, a TV) are a third
  room. The names are ours: see "Names chosen by us" above.

The Lobby's Kenwood is
unread in the evening: the lamps (from 17:14 on 16 Dec) make its display's
place plain white.

16 Dec, from the FM team's own switches (about 12:36-12:41) in the
recorders' recordings, and three days of kept frames: H First Floor
Lobby's Kenwood (nvr1 ch22, display), Marketing's M3 (dvr2 ch3, louvre),
and both of Wellows' units on dvr2 ch16 by the dark under the flap -- W1
(shut 12:36:00-12:37:00) and W2, the small one over the green door (shut
at 12:36:40; the switch list's box had been drawn beside it). ch15's white
box is W1 again, end on. The Basement's ch 23 has tilted down since 19
Nov: its Kenwood and two splits are above the frame now, so two of the
open area's four units are in no camera until the mount is put back up.

16 Dec, later: Marketing's M4 (dvr2 ch3, the small one under the clock) by
the dark under its flap -- open 0.60 of its surround at most, shut 0.91 at
least, over 226 eye-checked frames of 14-16 Dec; its flap moved at
12:33:40 in the recording. So **all five of Marketing's units are read**
and its "off" is a real off. Ch 13's far row is M1-M4 from the other end
(compared switch by switch), not more units. M3's calibration holds: on
25 Nov it ran seven hours with the flap open just as at today's 12:41. M2
read "off" while running on 14 Dec 16:06, its light half washed out by the
sun: from a box mean of 177 (was 185) it is unread instead.

26 Nov, 00:30-08:00, audit of every calibrated unit (Shamroze: "AC ko mat
bhoolna"): every kept frame of 24-26 Nov (~5,900 unit readings, ~240
frames a camera) replayed through ac_detect itself and the readings set
against the pictures by eye, unit by unit (contact sheets of each box;
the check pictures are in `frames/ac_check/`, local). Found:

* **Ghost "running" left in the calibration** (each a few minutes "on"
  on the page): 141-C Cafe tower 3, 25 Nov 21:04, and tower 6, 23:48 --
  a man's head in front of the tower, the louvre shut behind; 140-H
  Reception's split, 24 Nov 05:13 (and 05:35), the dawn lights drawing a
  shadow line under the shut flap. Fixed: towers 3, 4 and 6 now also ask
  for a ladder of slats (`slats_min: 3`, `ac_detect.slats`; open 3-6,
  the heads 0-1), towers 1 and 2 have `dark_max` 0.40 (open <= 0.31,
  heads 0.43+); the Reception split reads its box's median
  (`dark_pct: 50`, open 0.40-0.62, shut 0.80+, the dawn frame 0.88).
* **Ghosts already fixed before this audit**, still in the page's
  history: tower 6's old box (running every frame of 24 Nov to 25 Nov
  08:29) and tower 4 by its ring (24 Nov 02:45-07:52).
* **Running units read "off"**: Marketing's Kenwood (ch 13) every
  evening under the bright lights (24 Nov 17:34-19:59, 25 Nov 18:20-
  21:21: its lit digits 13.7-19.4 against a line of 25.2; dark 4.5 at
  most) -- line now 9.0; M1 at 25 Nov 19:17 (21.3) -- line 12.0.
* **Read "off" where nothing could be seen**: Room 27's second split
  under the bright evening lights, and the Basement's ch 24 Haier in the
  brightest light of 24 Nov -- now unread there (`bright_max`), unknown
  rather than an "off" nobody saw.
* **Running units left unread** by a view check that failed in another
  light: 141 Learning Center's tower whenever its lights are on at night
  (it ran 24 Nov 00:00-03:05 and ~23:15-23:53, read unknown) and 140-H
  Reception's split every evening (ran to 18:31 and 19:20). Both view
  checks moved (Learning Center: the tower's body, 0.73+ on every frame,
  a 50 px nudge 0.19; Reception: the unit's body and the wall left of
  it, 0.70+, nudge 0.41): 30 more running frames read, no shut one.
* **Thin margins made safer**: 141 Room 32's flap under a new night
  light (from 25 Nov 23:18) read 0.62 against a line of 0.58 -- now it
  must also be contrasty (`min_std: 47`; open 52-57, shut <= 42); Prompt
  Cafe's General 2 line 0.20 -> 0.14 (open <= 0.09, shut down to 0.29).

Replayed over every kept frame after the changes: the three ghosts gone,
no running frame of 24-26 Nov lost, 56 more running frames read (all
checked by eye as running), 47 frames now unread instead of a blind
"off". Left as they were, known and not wrong: tower 6's view check
fails in the afternoon crowd (25 Nov 14:46-16:28, unknown while it ran);
tower 2's narrow swing (25 Nov 15:47-16:14) reads "not running"; nights
in infrared stay unread where there is no infrared block (Finance,
Mosque, Room 32, Room 27 when its camera sends black).

Ready to calibrate, waiting for a second day (done 16 Dec): **Marketing's M3** (ch 3,
top right, its louvre at about x 1470-1535, y 70-77): shut all of 24 Nov
under the lights, switched on 25 Nov between 15:14 and 15:30 with the
light unchanged, open to 22:13 at least (the flap drops below a dark
gap); `frames/ac_check/marketing_M3_switch_25nov.jpg`,
`marketing_M3_24-25nov.jpg`. One switch, like M2's first: calibrate on
the next.

25 Nov, 08:15, from the kept frames with nobody switching: AutoOS's split
(ch 10, high on the back wall) by its louvre's darkness -- open 24 Nov
11:38-19:02 and 19:45-20:15, 23 Nov 19:03-21:21. Replayed over all 236
kept frames: every running frame read running, no shut one did; the two
frames where the camera looked elsewhere (23 Nov 21:50, 24 Nov 20:26) are
refused by the view check, and so is the dark room at night (unknown).

25 Nov, 08:30 (Shamroze: the 141-C cafe's AC showed on at 01:30, the boys
said it was off): tower 6 (ch 2, by the coffee machine) had read running
every frame of 24 Nov -- its box had come to take in the tower's top edge
and the black panel behind. A box inside the louvre only, read as dark AND
contrasty: replayed over all 236 kept frames, every eye-checked run read
running (39), no running in a shut period (190), a head in front of the
tower included. Nights before 25 Nov 08:29 keep their wrong "on".

20 Nov, 16:35: Marketing's M2 by the small white light on its front, from
its own midday switch (on 12:25, off 12:38 for Friday prayers, on 14:11)
with M1 running throughout; the threshold set above the midpoint, since
the afternoon sun washes the light out (an off unit never reads running).

20 Nov, night, from the kept frames with nobody switching: Marketing's M1
(ch 3, its white light and louvre: on 10:00, off 15:42) and the Kenwood
by ch 13's camera (its display: on 10:48, off 22:01, in `also:`), and the
Basement's Haiers on ch 25 and ch 24 (their displays: both off at 22:01).
Each replayed over every kept frame, no "running" in an off period.
Marketing's M2 switched with M1 and reads by its louvre's darkness, but
on one day only -- it waits for a second. Wellows W1's louvre changes too
faintly to read; AutoOS's split is clear by day and unclear at night;
H First Floor Lobby's Kenwood shows rings that change with the light, no
clean switch; DL's unit is side on at the edge and never changes. Of the
141 rooms set visible on 19 Nov, none showed a clean switch: most units
are close and end-on (Rooms 6, 7), and 141-D MR02's louvre flap is ~10 px
on its 640x360 sub stream -- it would need `stream: main`.

From 20 Nov 02:40 the loop keeps frames of all of a room's cameras while
its `in_view` units outnumber those read (it had kept only the
calibrated cameras: the Basement's ch 23 and 24 stopped at 00:54, and
141 Room 32's ch 26 was never kept).

(141: Learning Center is counted with the ground floors and First Aid with
the first; the survey does not give their floors.)

Found by the cameras, confirmed by Shamroze (19 Nov): 141 Finance Room and
141 Room 27 have two units each (`ac_count: 2`). Room 27's second split
(cd_xvr1 ch7, top centre) is calibrated by its display; Finance's second,
the floor unit beside ch30's camera (asset no. 48), shows no change at its
grille and stays unread (`unseen_units: 1`).

Units in camera but not calibrated wait for a switch: the loop keeps a
frame of each every ten minutes, and each is calibrated from the frames
either side of its first clean on or off (tonight's switch-off, or a
technician switching it). A unit seen end-on, with neither display nor
louvre changing, cannot be read however long it is watched.

# 140-H basement and ground floor

19 Nov 2026, after the camera team's adjustment.

* First pass (10:33 and 11:34): a full-size frame of every camera in a room
  with a unit.
* Second pass (12:11-12:14), on Shamroze's word that more cameras see the
  units ("each room has several cameras"): a full-size frame of **all 96
  140-H channels** -- dvr2 16, nvr1 32, xvr3 16, nvr4 32 -- each looked at,
  and the top band of each, where units hang, enlarged. It found Reception's
  split and whole tower, and Marketing's row of four in ch13.

Counts only; the pictures stay on the camera machine
(frames/groundfloor_ac_cameras_19nov_v2.jpg, people blurred;
frames/basement_ac_cameras_19nov.jpg). First floor: Saturday.

Key: **readable** = whole unit with its display or louvre in view, can be
calibrated from one on/off; **partly** = cut by the frame's edge or far
away, may read; **no** = not in any camera.

## Basement -- 6 units

Shamroze, 19 Nov: "five, and one in the meeting room" -- the open area's
four and DL's one, as rooms.yaml has them.

| Room | Units | Cameras | In view |
|---|---|---|---|
| Basement (open area) | 4 (1+1+1+2 t) | nvr4 ch21, ch23, ch24, ch25 | ch23: the Kenwood, display -- readable; two splits whose louvres show under the top edge -- readable by the louvre; ch24: Haier, display -- readable; ch25: Haier, display lit -- readable; ch21: none (the black box is a cabinet). Five views of four units: one is seen twice, and an on/off settles which |
| DL Department | 1 (Haier 1 t) | dvr2 ch1 | at the right edge, side on -- partly |
| Basement Meeting Room | 1 (2 t, ceiling) | nvr4 ch22 | no |

Basement: **5 of 6 in camera** -- the open area's four, DL partly; the
meeting room in none.

## Ground floor -- 23 units

| Room | Units | Cameras | In view |
|---|---|---|---|
| Marketing | 5 (1 t) | dvr2 ch3, ch13 | ch3: M1 and M2 with displays, M3 whole -- readable; a fourth far right, under the clock. ch13: the Kenwood (display) near the camera -- readable; along the far wall a row of four seen end-on, the nearest with its display -- readable. The row is ch3's units from the other end, so **all 5 in camera**. |
| Wellows | 2 (1 t) | dvr2 ch15, ch16 | ch16: W1 whole -- readable; W2 far left, above the green door -- partly. ch15: a unit at its left edge (likely W2, close) -- partly. **2 of 2** |
| Admin Room | 1 (1 t) | dvr2 ch9 | calibrated |
| AutoOS | 2 (1 t) | dvr2 ch10, ch14 | ch10: both -- the back wall's by its louvre, the left wall's by its display while the lamps are off (17 Dec); ch14 none |
| 140-H Reception | 3 (2 t) | nvr1 ch11, ch16 | **New**: ch11, a wall split above the bookshelves, whole -- readable; ch16, the floor tower beside the disrupt.com wall, whole, not only its top -- readable. 2 of 3. The dark box over the glass door in both is an air curtain. **Both calibrated 19 Nov from the kept frames** (the split by its louvre, the tower by its front outlet). |
| HR Room | 1 (2 t) | dvr2 ch2 | a grey box at the right edge, past the glass -- not sure it is a unit |
| Creative Room | 2 (1 t) | dvr2 ch4 | no |
| IT Head Room | 1 (1.5 t) | dvr2 ch11 | no |
| Board Room | 1 (2 t) | nvr1 ch24 | no (the dark shape on the left wall is not a unit) |
| Cyber Security Room | 1 (1 t) | xvr3 ch2 | no (the grey bar top left is a blind's roller) |
| Old Finance Room | 1 (1 t) | xvr3 ch7 | no |
| UPS Room | 1 (1 t, cooled round the clock) | dvr2 ch5 | no |
| Director room (survey) | 2 (2 t + 1 t) | none | no camera |
| Lobbies, entry, commons, attendance | -- | nvr1 ch1, 5, 14, 17, 18, 21; dvr2 ch8, 12; xvr3 ch1, 4, 10, 14 | no units. **xvr3 ch4 (140-H Lobby Area) is black** at 12:13 (it showed the lobby on 7 Nov): camera off or covered |

Ground floor: **11 in camera** -- Marketing 5, Wellows 2, Reception 2,
AutoOS 1, Admin 1; 10 readable, Wellows' second partly. HR's is unsure.
**11 in no camera** -- Creative 2, Director 2, AutoOS 1, Reception 1,
IT Head, Board, Cyber, Old Finance, UPS. (First pass: 6 readable, about
4 partly, 12-13 in none.)

## Seen on the way (other floors, for Saturday)

* First floor: nvr1 ch22 (First Floor Lobby) now shows its split, whole --
  readable; nvr1 ch23 (DR Rooms Lobby) a split at the left edge -- partly
  (the DR rooms' units were in no camera); xvr3 ch5 (Room 17) a white box
  top left, maybe a unit.
* Cafe: Prompt Cafe still 3 of 5. The two Kenwoods are in none of nvr4's
  32 cameras (Gaming Area, Pantry and the cafe gate looked at too).
* Outdoor units: nvr4 ch7 ("AC Outdoor Units"), ch26, ch29 and nvr1 ch20,
  ch25 show condensers. A turning fan means a unit running -- a way to the
  units no indoor camera sees, once each condenser is traced to its room.
* xvr3 ch6, ch9, ch12: no camera on them (black), as before.

## Next

* Calibrated from the data (19 Nov 12:55, nobody switching): Reception's
  split and tower, from the frames kept 17-19 Nov. The cameras the team
  moved this morning -- Marketing ch3 and ch13, Wellows ch16 (09:40-09:54),
  AutoOS, Basement and DL (marked visible 10:53-11:45) -- have frames from
  then only; their first switch-off is this evening, and they are
  calibrated from it. Wellows ch15's "edge" object did not change once in
  three days: no signal, left alone.
* The technician switches each readable or partly unit off for five
  minutes and on again, one at a time, and notes the times: each is then
  calibrated from the frames either side. Order: Marketing's five (settles
  which of ch13's row is which), Reception's two, Wellows, AutoOS, the
  basement five, DL, and HR's grey box (unit or not).
* Without the technician: the loop keeps a frame of every one of these
  cameras every ten minutes (rooms marked `ac: visible` -- Marketing ch3
  and ch13, Reception ch11 and ch16, Wellows, AutoOS, Basement, DL), three
  days back; a unit that switched by itself can be calibrated from those.
  HR is `ac: hidden`, so its ch2 is not kept.
* Units in no camera stay "assumed" on the dashboard (taken to run while
  people are in) -- never read as on or off.

# 141-C/D -- every camera

19 Nov 2026, 13:00-13:06: a full-size frame of every 141 channel rooms.yaml
names (103 of 105; cd_nvr3 ch2 and ch3 sent no stream and were not asked
again; cd_xvr2 left alone, its IP conflict). The gym's camera was taken
before 15:00, not needed, and deleted. Counts only; the pictures stay on
the camera machine (ac_survey/141_all, frames/s141).

What sets 141 apart: most of its cameras hang right beside or under the
room's unit, so the unit is in frame but seen end-on, from below, often
under the recorder's date. Whether it can be read depends on its louvre
showing when it opens -- tonight's switch-off decides each one.

## In camera

| Room | Units | Camera | In view |
|---|---|---|---|
| 141-C Cafe | 6 | cd_nvr1 ch14, ch2 | all six, calibrated |
| 141 Learning Center | 3 | cd_nvr2 ch2 | the floor tower, calibrated; the "25" split at the top left, from below (its louvre did not change between morning and midday on 19 Nov); the third in no camera |
| 141 Room 6 (ground) | 4 | cd_xvr3 ch2, ch6 | two, each by its flap: asset no. 16 on ch2, another on ch6 (16 Dec); two in none |
| 141 Room 7 (ground) | 2 | cd_xvr3 ch1 | one split (asset no. 21) at the top right, close: no change on any frame of 14-16 Dec -- unread; one in none |
| 141 Room 8 (ground) | 2 | cd_xvr3 ch4, ch13 | both read (17 Dec): ch4's left edge by the tip of its flap (hazy lens, thin margin), ch13's top right by its louvre beside the date |
| 141 Reception Meeting Room | 1 | cd_nvr2 ch9, ch10 | the split at the top left, from below, calibrated by its flap on ch9 (16 Dec) |
| 141 Finance Room | 2 | cd_nvr1 ch30 | the split above the window, calibrated; the floor unit beside the camera (asset no. 48): its top grille never changes, on or off -- unread |
| 141 MR 01 (1st floor) | 1 | cd_nvr1 ch9 | the split at the right edge, end-on, calibrated by its flap, day and night (16 Dec); its "off" stays unknown |
| 141 MR 02 (1st floor) | 1 | cd_nvr1 ch22 | the split at the right edge, end-on, calibrated by its flap (16 Dec) |
| 141 Room 21 (1st floor) | 4 (survey 13 Nov; 1 in camera) | cd_nvr1 ch23 | a split at the top right, cut by the frame's edge, calibrated by the dark slot under its flap (17 Dec; colour only, a flap a little out is "not seen running"); ch24, filed here until then, is Room 32 (green carpet)'s |
| 141 Room 32 (2nd floor) | 3 | cd_nvr1 ch25, ch26 | the unit above the TV and, by the cupboards, asset no. 67, both calibrated on ch25 (the second 16 Dec); ch26's split is the TV one again; the third in none |
| 141 Room 32 (green carpet) | 2 | cd_nvr1 ch16, ch24 | the right-hand split, and the left one, each by its flap (17 Dec; the left one ran on 3 Dec only, in two weeks) |
| 141 Room 26 (2nd floor) | 2 | cd_xvr1 ch15, ch10 | two splits face on in ch15, calibrated by their displays, day and night (16 Dec); ch10 shows the left one from the side, and a roller blind's head box once taken for a unit |
| 141 Room 27 (2nd floor) | 2 | cd_xvr1 ch7 | both calibrated by their displays (19 Nov), but the camera now looks at desks and shows neither (16 Dec): IT to turn it back |
| 141 Room 29 (2nd floor) | 1 | cd_xvr1 ch13 | a split at the left edge, end-on, calibrated by its flap (16 Dec) |
| 141-D MR01 (2nd floor) | 1 | cd_nvr2 ch15 | the split at the top left, from below, calibrated by its flap (16 Dec) |
| 141-D MR02 (2nd floor) | 1 | cd_nvr2 ch16 | the Kenwood at the top right, end-on, calibrated by its flap (16 Dec) |

Not in any camera: Room 11 (5), Room 3 (3), Room 5 (2), Admin Room,
Assembly Meeting Room, IT Sub Store (the black box on ch18 is not a unit; a split's end is at its top left, seen 16 Dec),
First Aid (ch28's white object at the left edge: unsure), the
Data Centre, 141-C Room 3, the five Squat Wolf rooms, Rooms 22, 24, 25,
28, and the 14 places listed under `unwatched_units`.

Cameras that need the team: cd_nvr3 ch5, ch7, ch8 (Squat Wolf 1, 3, 4)
sent grey, broken pictures on the main stream at 13:03 (the loop's own
reads at 12:31 were whole); cd_nvr3 ch2 and ch3 (outside) no stream.

## Done 19 Nov

* Ten rooms whose unit is in camera were `ac: hidden` and are now
  `ac: visible`, so the loop keeps a frame of each every ten minutes:
  Reception Meeting Room, Rooms 6, 7, 21, 29, Room 32 Meeting Room, MR 01,
  MR 02 (1st floor), 141-D MR01 and MR02. Restarted the loop.
* Calibrated at 141 today: Room 27's second split (13:47, after Shamroze
  confirmed two units). The units with three days of kept frames and no
  change at the unit -- Room 26, Room 8, Learning Center's second,
  Finance's floor unit -- stay unread.
* Room 32's second split is on ch26, and the loop keeps frames only of
  ch25 (the camera its calibration names): it needs ch26 added to the
  frames kept before it can be calibrated.
