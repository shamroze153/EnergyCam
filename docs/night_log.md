# Night log

What each overnight audit found and what was changed. Newest at the bottom.
Two or three lines a round; picture file names, never pictures.

## 11 November 2026

* 17:10 field audit (by hand): 64 of 104 rooms matched outright. The loop
  was still on its start-up rooms.yaml, so 14 rooms (NVR2's, the outside
  groups) were never recorded — restart needed after every rooms.yaml change.
* Fixed the same evening: the small detector (Creative 0→3, Squat Wolf
  Room 4 1→4, Marketing 3→6, the shoe rack no longer a person); Creative's
  strict bar only after hours; NVR3's 960x1088 widened; ghost zones on
  141 Finance ch27, Reception Meeting Room ch10, H First Floor Lobby xvr3:16;
  Room 32's ch16 split out as its own meeting room.
* 18:25 round 1 (Claude on the laptop): loop restarted 18:24 on the current
  code. Doctor: all 9 recorders answer. verify_live: 0 MISSED, 0 GHOST,
  76 MATCH, 20 FOLLOWING (the fresh loop catching up), 8 DRIFT, 1 FAINT
  (Squat Wolf Room 0, 0.32). Nothing in rooms.yaml needed changing.
* Fixed: `.gitignore` now really ignores `frames/` and `*.zip` (evidence.zip,
  84 MB unblurred, was one `git add -A` from the public repo);
  `restart_loop.bat` waits with ping, since `timeout` fails without a
  keyboard; test_dashboard/test_alerts fixed for Windows (utf-8, DETECTOR).
* 18:50 Meters said 0 units / Rs 0 for 10 Nov: Save pressed 5-9 times, each
  3-second pair read as a day. Now the last reading of a day counts: 223 +
  259 units, Rs 32,294. Solar has its own card (281 kWh, ~Rs 18,827, 56% of
  the ground floor). New tab "Empty time": each room's empty minutes.
* 20:05 the limit stopped work at ~19:15; a resume job now runs every
  30 min (:07, :37) beside the 2-hour audit.
* 20:15 "First in 12:06 night, Marketing" checked: Marketing really works
  late (check_room at 20:03 shows real people on both cameras; occupied
  1-4 all last night). Not a ghost, so no ignore box. The 7-minute gap at
  midnight made it an "arrival"; first sight within 30 min of midnight is
  now carried over from the night.
* 20:30 money fixed: the peak was counted on UTC (23:30-03:30, not
  18:30-22:30); Analysis now ranks by working-hours empty time (Rs 23,627
  a week) with nights/weekends apart (Rs 105,365 only if units left on);
  front page "at stake today" working hours only (140-H 13,100 -> 2,579).
  "First in" ignores before 5am (DL at 2:43am: check at the 2am round).
* 20:45 round 2: 0 MISSED, 1 GHOST (Entry H, nvr1 ch5, page said 1 at
  20:45, nobody in frame). check_room at 20:52 finds 0.51 at the bottom-
  right corner (536,326-585,360) that looks like the top of a seated
  guard's head: left for Shamroze, no ignore box (frames/verify/
  ghost_Entry_H_ch05_nvr1_2045.jpg, frames/Entry_H_nvr1_ch05_boxes.jpg).
  No unit in Entry H, so no money on it.
* 20:55 AC calibrated: 141 Finance Room ch30, box 1088,99-1103,112 (digits
  only, the CLAUDE.md box held the logo too): on 34.6, off 8.7, gap 25.8.
  Room 32 and Learning Center still on at 20:46; Admin Room reads on.
* 21:05 the loop (restarted 20:58) wrote 141 Finance Room "AC off" at
  21:02: the calibration works end to end. Admin Room: empty since 20:50
  with its unit read ON, a real case for the alert. Room 32 and Learning
  Center still on at 21:02. Auto-finding display boxes for the other
  visible units fails (18:30 daylight vs 21:00 lamps changes the whole
  frame); they need a box drawn by hand on a frame with the unit on.
  Cameras turn infrared when rooms go dark, and a colour calibration is
  refused there by design, so OFF frames must be taken while lights are on.
* 21:30 Empty time gets "Last 7 days": one row a room, one cell a day,
  coloured by the share of watched time it sat empty. Checked on real data
  (Old Finance Room 9h 34m of 15h watched is 140-H's emptiest this week).
* 21:47 AC re-check: Room 32 and Admin Room still read on. Learning Center
  box (196,136-222,174) still shows a dark "25" on a pale face, only dimmer
  with the room light: it looks like a sticker or an always-on display, so
  it cannot tell on from off. For Shamroze: is that "25" a label?
* 22:15 round 3: 0 MISSED, 5 GHOST. Squat Wolf Room 0 (has a unit): an
  object on the desk edge by the window scored 0.27-0.36 in all five
  evidence frames 21:05-22:10, room empty -> ignore box [1795,520,1885,
  635] on cd_nvr3 ch4 (checked: drops it, keeps a person beside it).
  Reception Roof, Cafe Shoe Rack, H Basement Parking, P1 Parking: on/off
  all evening like people passing, no units -- left alone. Loop restarted.
* 22:47 AC: Admin Room now reads off (1.3). Room 32's display went dark
  (14.8 -> 5.1) but the camera is in infrared now, and calibrate_room
  refuses colour-on against infrared-off, rightly. Room 32 needs an off
  frame with the lights on (or an on frame in infrared): for the day.
* 00:15 round 4: 0 MISSED, 3 GHOST (141 MR 01, IT Head Room, 141-D
  Genset). Night check, every detection looked at: real people still in
  Admin Room (0.91, 0.74), Wellows (0.81), Prompt Cafe (0.81). Ghosts
  that kept rooms flickering occupied all night, fixed for night only:
  DL Department chairs 0.28-0.29 -> conf_after_hours 0.40 (also the
  "2:43am first in"); Room 18 plant/monitor 0.48, clutter 0.28-0.31 ->
  0.55; 141 Assembly Meeting Room chairs 0.34 -> 0.40. 141 Gym poster
  0.34 -> ignore box. Loop restarted.
* 00:50 the round-4 ghosts followed up: 141 MR 01 had an object left on
  the table read at 0.27-0.42 (evidence 23:54, 00:07, 00:25; a real
  cleaner at 23:29) -> ignore box on the table top, cd_nvr1 ch9.
  IT Head Room at 00:08 is a real person. 141-D Genset: outside, no unit.
* 02:15 round 5: 0 MISSED, 2 GHOST. The MR 01 and Gym zones hold (their
  detections now "0 counted"). Pantry: a real person 01:11-01:41 (0.57-
  0.93), left alone. DL Department still flickered on one chair at 0.47-
  0.49 (a real person at 01:04 scored 0.85) -> night bar 0.40 -> 0.55.
  Night-only bars: Room 17 chairs 0.26-0.32 -> 0.40; Prompt Cafe chair
  0.41 -> 0.50 (real people 0.81); H First Floor Sitting Area cushion
  0.32 -> 0.40. Creative Room chair at 0.42 is over its 0.40 night bar,
  but its real people under the purple light score below 0.40, so left
  for Shamroze (frames/Creative_Room_dvr2_ch04_boxes.jpg). Loop restarted.
* 04:15 round 6: 2 MISSED, both objects, not people: Room 18 a jacket on
  a chair at 0.58 (the loop rightly read empty; no change), H First Floor
  Sitting Area the cushion on the glass ledge at 0.61 -> zone. A real bug:
  141 Reception Meeting Room's zone [330,150,620,520] was drawn on 1920x1080
  but ch10 is read at 640x360, so it covered the room's own table and hid
  people sitting there, while the desk beyond the glass was still counted.
  Now [108,44,212,178] (checked: desk dropped, table kept). Every other
  zone checked against its real frame size: all inside. Outdoor ghosts
  (Solar Array, parkings) left. Loop restarted.
* 04:40 check_room (and so every night check) now warns when a zone
  reaches past the frame it is used on -- the test that would have caught
  the Reception Meeting Room zone a day earlier. Test in test_verify.py.
* 06:15 round 7: 0 MISSED, 6 GHOST, no zone warnings. The ghosts in rooms
  with units (Assembly, 141-D MR02, Squat Wolf 4, H First Floor Lobby)
  are one or two events each since 02:30, around dawn: not chronic, left.
  Pantry mugs on the counter at 0.34 -> zone on nvr4 ch17. For Shamroze:
  Room 17's chair now 0.44 (over its 0.40 night bar) and Room 18's chair
  with a jacket 0.61 (over 0.55) as the light changes at dawn -- raising
  the bars further risks real people, so left (frames/Room_17_xvr3_ch03_
  boxes.jpg, frames/Room_18_xvr3_ch13_boxes.jpg).
* 07:45 Room 32 AC tried again in morning colour light: its box (1626,6-
  1646,28) gives on 14.8 vs off 11.4, gap 3.4, refused -- the box is not
  on the lit display well enough. Needs redrawing on site, unit running.
* 08:15 round 8: 0 MISSED, 2 GHOST, 82 MATCH, no zone warnings. Room 21
  was empty all night (no flicker); the ghost is a morning arrival at
  08:08 gone before the check. 141 Outside (NVR 3) is outdoors. Nothing
  changed.

## 12 November 2026, the day

* Morning: the cloud page died on a stale analysis_view (fixed: modules
  reload when their files change). Who comes when: one-click days/hours,
  readable in light theme. 141-C Room 3 store: night bar 0.50.
* 10:48 round 9: 0 MISSED, 0 GHOST, 84 MATCH.
* AC on site with Shamroze switching units: Learning Center (3 units, the
  floor one by its louvres), Room 32 (3 units, the one above the TV by its
  flap), 141-C Cafe (6 x 2-ton towers, five by their louvres on ch14).
  Assembly Meeting Room's one unit is in no camera -> ac: hidden. Rooms
  with units no camera sees read "on" when any seen unit runs, and
  unknown, not "off", when the seen ones are off.
* 11:30 the campus page opens on "Air conditioning, right now": units
  running, kW, Rs an hour, empty rooms with units on flagged SWITCH OFF.
  The loop counts units running (ac_units_on; needs sql/09 run once).
  Rooms can carry ac_tons; money and kW follow it (cafe 2 t, Assembly 1 t).
  141 Finance Room read "camera moved" all afternoon: sun through the
  window under the unit. Its anchor now covers the unit and the wall above
  (0.97-0.98 day and evening). All five calibrated rooms read live.
* 13:00 Shamroze's 140-H AC survey (57 units, 74.5 t) in rooms.yaml:
  each unit's tons for 12 rooms (ac_tons lists), and the directors' rooms,
  the data centre and the guest room as unwatched_units. Still to place:
  the ground-floor director room, the prayer area (GCR), the glass meeting
  room, Rooms 7, 8, 9, and the basement's six between its three rooms.
* 13:10 all 140-H units placed (Shamroze: Cyber Security 1 t, Old Finance
  1 t, the basement's 2 t in its meeting room). Placed by judgement and
  marked "check" in rooms.yaml: IT Head Room = the survey's director room
  (2 t + 1 t inverter; no Room 11 in the survey), Board Room = GCR 2 t,
  HR = Room 7 2 t, Marketing = Room 8 5 x 1 t. rooms.yaml now adds up to
  the survey exactly: 57 units, 74.5 t (39 x 1, 3 x 1.5, 13 x 2, 2 x 2.5),
  a test holds it there.
* 12:47 round 10: 0 MISSED, 0 GHOST, 81 MATCH. Loop restarted after it.
* 13:40 campus page: "The building, floor by floor" -- every room drawn
  with its people and its AC (running / off / not visible), SWITCH OFF on
  empty rooms with a unit running, and its usual day once two watched days
  agree (cleaners' early rounds left out, nights counted as nights). 140-H
  floors in rooms.yaml. "Enter campus" no longer asks for the password
  again: the door writes an entry ticket into the address and every link
  carries it. Prompt Cafe, Commons and Mosque are their own lines now, not
  "Cafe & common" added up (Shamroze saw 15 for a cafe holding 10-12).
* 14:05 Meters and Analysis are one tab, Energy, with each room's AC
  electricity today against yesterday by this time (kWh, Rs, the part with
  nobody in). At full rated power 140-H's ACs came to 1,073 kWh on 11 Nov,
  more than the whole building's 763 on the meters: ac_duty 0.5 in
  rooms.yaml, and the tab shows the ACs' share of the latest meter stretch
  (66%). Who comes when: "Empty, with the AC on" for 140-H, 141 main,
  141-C and 141-D. IT Head Room is 1 unit (Shamroze), the survey's 1 t
  inverter moved to an unwatched director room. Sizes read "5 AC · 1 ton
  each · 5 ton total". Meter readings: only 10 and 11 Nov are in the
  database; none since. Loop restarted 14:03.
* 14:20 Shamroze: IT Head Room's one unit is 1.5 t. So it is not the
  survey's director room (2 t + 1 t, now an unwatched director room), and
  the survey list missed it: 140-H is 58 units, 76 t (test updated).
* 14:35 field audit: 79 MATCH, 4 GHOST, 1 MISSED. All five were real
  people the page showed a pass late (UPS Room, 141-C Room 3 store, 141
  Finance Lobby, Genset Area, Cafe Shoe Rack): each went empty/full at the
  next pass, no object. No zones. Passes took 4-7 min: the loop now
  fetches the next batch's cameras while it counts (14:47 pass: 211 s, of
  which 151 s waiting on cameras, 60 s counting; cycles.csv now says so).
* 141-C/D recorders: NVR 1-4 connected; XVR 2 (.59) reachable, login
  refused; DVR on 192.168.1.64 (another network); XVR 1/3/4 have no
  address on file. 192.168.67.77 and .78 answer as Dahua recorders not in
  our list: probably two of XVR 1/3/4. For IT.
* 14:49 every recorder, both campuses, stopped answering RTSP from this
  laptop (HTTP pages still load, the cable is fine): nothing recorded from
  about 14:48. Likely the recorders' own protection after an audit, three
  loop restarts and a port check within fifteen minutes. A change taking
  rooms in turns between recorders went in at 14:49 and was reverted, as
  the first suspect; it was not the cause but stays out until tested on a
  healthy network. Loop stopped 15:04 so it stops retrying; checked again
  at 15:27 with an RTSP OPTIONS (no login) before restarting.
* 15:06 the cause: Shamroze had unplugged the laptop's camera cable and
  put it back. Every recorder answers again; the turn-taking change is
  back in (the diagnostic that blamed it ran with the cable out). Loop
  started 15:07; first pass 209 s, 0 unknown: 112 s waiting (was 151),
  98 s counting (was 60) -- the laptop's CPU now decodes and counts at
  once, so ~210 s is its pace. A gap in the record from ~14:48 to 15:07.
* 15:30-16:00 XVR 1 (Shamroze's login): 192.168.67.77, 16 channels. Its
  2nd-floor rooms are in: Rooms 22 (CS), 24-29, pantry, lobby, corridor;
  ch 14 is a second angle on Learning Center. Learning Center's ch 2 had
  counted a man in the next office through the glass and missed the one
  in the room (feet on the table); ch 14 sees him, and a zone over the
  doors drops the other (frames/141_Learning_Center_*_boxes.jpg). Fixed
  check_room for rooms on two recorders. Loop restarted 15:55: 115 rooms,
  230 s a pass, 0 unknown. Still to come: XVR 2 (login), .78 (XVR 3 or
  4, login), the last XVR's address, the DVR (192.168.1.64, needs an IP
  on 192.168.67.x), and the units in the new offices.
* 16:10 XVR 2: not a bad login but an IP conflict -- another device
  (80/554/8000, its own MAC) answers at .59, where the XVR's own ports
  (8200/8201) are shut. IT to move it (.63, .81, .87-.99 free). XVR 3
  (Shamroze's login) is 192.168.67.78: ground-floor Rooms 3 (IT), 5 and 8
  (vacant), 6 (three angles), 7, 11 (IVC), the ground- and first-floor
  lobbies; ch 12 black. Checked live: Room 6's people found (one far
  person boxed twice on ch 6 -- a count drift, not a fault), vacant Room 8
  empty. "(ground floor)" in a 141 name now files under Ground floor.
* 16:27 field audit, 123 rooms: 89 MATCH, 5 GHOST, 2 MISSED -- all people
  moving (a man from vacant Room 5 to vacant Room 8; Board Room's meeting
  ending; Gaming Area, Mosque), each right on the next pass; the gym's
  was a real person at the back; P2 Parking outdoors, no unit, left.
* 16:40 Shamroze: the 141 gym is ladies-only 15:00-20:00 -- take no data
  then. private_hours on 141 Gym: the camera is not opened in those
  hours by the loop or any tool; the room reads unknown (16:49). Gym
  pictures taken inside those hours were deleted (today's checks; the 11
  Nov 17:46-18:36 pack, loose and zipped). The counts already written
  for 15:00-16:45 today are still in the database: Shamroze to say.
* 16:40-16:50 every XVR 1 / XVR 3 camera checked by eye: people found
  right in every office; vacant Rooms 5 and 8 right. The 2nd-floor
  corridor counted people in the offices through its glass walls (ch 5,
  6, 12): three zones, re-checked to 0. Hazy lenses worth a wipe: XVR 1
  ch 1 (Room 22), ch 12 (corridor), ch 14 (Learning Center). Loop
  restarted 16:45.
* 16:51 round: covered by the 16:27 audit and the 16:40-16:50 camera
  check, so no second audit on top of them. Loop healthy: 123 rooms, 252 s
  a pass, the one unknown is the gym in its private hours; no gym picture
  since 15:00 anywhere on the laptop.
* 17:00 Shamroze: delete the gym counts written 15:10-16:39 today. The
  loop's role is refused (rightly: it cannot read or delete a room's
  rows), so sql/10_gym_ladies_hours.sql is for an administrator to run in
  Supabase; earlier days' 15:00-20:00 gym rows are a commented block.
* 17:15 Shamroze ran sql/10 (all days, at his word): checked read-only,
  the gym has no count left in 15:00-20:00 on any day -- only "unknown"
  at 15:00 on 11 and 12 Nov and the loop's own at 16:49.
* 18:30 Shamroze's readings for 12 Nov are in (he will read at about 6 pm
  daily): ground floor 51,718 (213 units in 25.7 h), first floor 33,265
  (262), solar 255 kWh. Each day is now put on a 24-hour footing (213 in
  25.7 h is 199 a day), the raw figure and hours in the tooltip. Evening
  dashboard work: worth-a-look list, day parts, the headcount strip over
  the whole day, Rs / day, colours, quiet loading, a heartbeat every
  minute. Night jobs: 2-hour audit, 21:22 calibration, the 30-minute
  check working through docs/night_todo.md.
* 18:47 round: 75 MATCH, 3 GHOST, 1 MISSED, gym "no camera" (private
  hours, as meant). Board Room, First Floor Lobby and Cyber Security were
  people moving, right at 18:57. Pantry read 2 from 18:44 with nobody in
  any of its three frames and no object to blame: no unit there, left;
  look again next round (frames/verify/ghost_Pantry_ch1*_nvr4_1847.jpg).
  Heartbeats now every ~70 s. Nothing changed, no restart.
* 19:30 phone check (375 px), light and dark, every tab: no sideways
  scroll anywhere. Fixed: Rooms rows ran 30 px past the screen (fixed
  column widths; the name now shrinks); One room's hourly chart had its
  hours near-white on the light page and Plotly's toolbar over the bars
  (own colours, no toolbar, margins for the axes); the key's "not
  watched" and "not yet" swatches were invisible (outlined).
* 19:55 Who comes when, last 7 working days: a "Wasted / day" column,
  averaged only over days the loop watched for 12 hours or more (so far
  one: Wed 11; the header says how many). Disrupt Labs Rs 516 that day.
* 20:25 Energy at 141: a card a building under the tiles -- today so far
  141 main Rs 8,603 (Rs 909 with nobody in), 141-C Rs 3,160, 141-D
  Rs 3,144. The gym watched again from 20:00 (0 unknown).
* 20:55 front page: under each campus card, "N rooms worth a look ->"
  straight to that campus's list (7 at 140-H, 9 at 141 this evening).
* 20:47 round: 91 MATCH, 10 GHOST, 1 MISSED -- the end of the day, people
  leaving: nine were right on the 20:56 or 21:01 pass. 141 Assembly
  Meeting Room flickered every pass: a bag on the table read 0.56 on ch 4
  in the dark (frames/141_Assembly_Meeting_Room_cd_nvr2_ch04_boxes.jpg)
  -> a zone on the table top. Loop restarted 21:08.
* 22:05 evening AC watch (18:15-21:15, every 5 min, 36 cameras): one unit
  switched off cleanly with the lights left on -- 141 Room 27's split,
  ch 7: its display lit to 19:40, dark from 19:45. Calibrated, box
  272,150-300,176: on 51.2, off 5.2, gap 46 (frames/141_Room_27_(2nd_
  floor)_ch07_box.jpg). Room 26's floor unit and Room 8's split never
  changed all evening; Marketing ch3 and Room 17 ch5 were people and a
  light, not units. Loop restarted.
* 22:30 Energy, meters: "Units for the use they were for" -- each meter
  day's grid and solar units per person-hour (people x hours in the rooms
  on those meters, from the cameras, only while the loop was watching).
  Wed 11: 699 units for 868 person-hours, 0.81 each; days watched under
  20 hours get no ratio, and say so. Tonight's list is done.
* 22:50 Shamroze: keep auditing all night, calibrate what you can, see
  where people sit. The loop now notes each counted person's place in the
  picture (seats/<date>.csv, numbers only, this machine only): 62 in the
  first pass. A morning AC watch waits for 08:00-11:00 (people switching
  units on) with the calibration at 11:12; the report at 09:12. Loop
  restarted 22:46.

## 13 November 2026

* 00:20 round (the 22:47 one was lost to the usage limit): 108 MATCH,
  0 MISSED, 2 GHOST -- 141's open-air first-floor lobby and P1 Parking,
  no units, left. The seat notes found "people" at the same spot all
  night: Squat Wolf Room 2's empty chair (0.31, 17 passes) and HR Room's
  monitor and chair back (0.29, 16) -> night bars 0.45 and 0.40 (seats,
  so no zones). Left for Shamroze: Marketing ch13, a small shape behind a
  chair at 0.34 that may be a head (evidence/Marketing_dvr2_ch13_
  20261113_000515.jpg); 141-C Cafe ch2, a thin figure by the far pillar
  at 0.55, maybe the guard (frames/141-C_Cafe_cd_nvr1_ch02_boxes.jpg).
  Wellows' 0.78 and 0.66 are real people working late. Loop restarted.
* 00:47 round: covered by the 00:20 audit. The two night bars hold: no
  "person" in Squat Wolf Room 2 or HR Room in the seat notes since 00:40.
  Loop healthy, 0 unknown.
* 01:05 seat_map.py: a day of seat notes -> seats per room (seats.txt) and
  a picture per camera (frames/seats/, local). Tried on 23:00-24:00: the
  141-C Cafe's 1-8 people at night are real (scores to 0.82, counts
  moving), Wellows has a desk held 93% of the night. The working-day map
  comes after today.
* 01:30 phone check again, dark, front page and every tab at both
  campuses: nothing past the screen but one line in Energy's "Where to
  start" list at 141 (a room's long figure), now wrapping. The list is
  done; the rest of the night is the 2-hour rounds and the morning jobs.
* 02:47 round: 105 MATCH, 0 MISSED, 2 GHOST, both empty office chairs
  the seat notes had flagged: AutoOS ch 10 (tall dark chair, up to 0.67,
  12 passes -- likely 12 Nov's "first in at 2:38 night") and 141 Finance
  Room ch 27 (0.30-0.49) -> night bars 0.70 and 0.55 (evidence/AutoOS_
  dvr2_ch10_20261113_025800.jpg, evidence/141_Finance_Room_cd_nvr1_ch27_
  20261113_025530.jpg). Loop restarted 03:05.
* 04:47 round: 107 MATCH, 0 MISSED, 2 GHOST. 141-D Outside Area is
  outdoors with no unit (no waste, left). Marketing: tiny boxes on desk
  things, ch 3 at 0.39 and ch 13 at 0.34 -> night bar 0.45. The seat
  notes also showed Room 17 with 1-5 "people" every pass all night (two
  empty chairs at the top of ch 3, median 0.52-0.56, up to 0.82) over its
  0.40 bar, so its four units were taken as running all night -> 0.60
  (evidence/Room_17_xvr3_ch03_20261113_045812.jpg, evidence/Marketing_
  dvr2_ch03_20261113_045912.jpg). Loop restarted 05:06.
* 05:25 phone check, dark, both campuses, every tab: nothing past the
  screen, no errors. Rooms' "Every room" heading broke over two lines
  beside its caption on a phone; the caption now wraps under it. Today's
  biggest AC figure at 140-H is Room 17's 13 kWh -- the chairs before
  05:06, for Shamroze in the morning.
* 06:47 round: 95 MATCH, 0 MISSED, 4 GHOST, 21 FOLLOWING. First, a
  correction to 04:47: Room 17's 0.60 was wrong. 12 Nov's evening frames
  show a real person at that same far desk on ch 3 scoring 0.87 (frames/
  ac_watch/2040) and one on ch 8 at 0.37-0.57; chairs and people score
  alike there, so back to 0.40 and left for Shamroze. The night bar can
  now name one camera (conf_after_hours: {10: 0.70}): AutoOS ch 10 and
  141 Finance Room ch 27 only, so their other cameras keep the normal
  bar; Marketing 0.45 -> 0.40. Ghosts: 141 Gym ch 7 weight plates and
  141 Room 6 ch 7 wall marks -> tight zones. 141 Room 26 ch 10 (chairs
  where people sit and score 0.45-0.90 in the evening) and 140-H Commons
  (far terrace chairs, no unit) left. Loop restarted 07:01. The audit's
  night_check (07:04): 20 detections, indoors only faint one-offs (0.28-
  0.42, Wellows, Rooms 22/25, Squat Wolf 1) and a real person in Room 29
  at 06:58 (0.89). Nothing more changed.
* 08:20: the morning AC watch had not started -- the scratch watcher,
  started at 22:45, re-read the date after midnight and was waiting for
  14 Nov. Fixed and restarted at 08:21: 36 frames from 17 rooms every
  five minutes until 11:00, for the 11:12 calibration.
* 08:47 round: 93 MATCH, 0 MISSED, 2 GHOST, 17 FOLLOWING. Wellows: a
  real person 08:33-08:51 (0.90-0.92) had just gone out -- jacket on the
  chair, bag on the desk -- the loop a pass behind, not a fault. 141 Room
  26: the known chairs, left. Night check at 08:57 is people arriving.
  Nothing changed, no restart.
* 09:50 calibration, first look at 08:21-09:46: no uncalibrated unit
  switched cleanly. Room 26's unit turned yellow at 08:51 together with
  the floor under it -- the wooden door opening, reflected, not the unit;
  Marketing, Wellows, Mosque unchanged; Room 8's flap sits under the
  clock overlay. The calibrated ones read right in daylight: 141-C Cafe 2
  running / 3 off, Room 32 one running with its person in. The rest at
  11:12, on the full 08:21-11:00 watch.
* 10:00 Shamroze: the cafe's six towers are all in the cameras -- why "1
  not visible"? The sixth is the tower on the right of ch 14 by the plant
  (frames/cafe_sixth.jpg), side on: its louvre faces away and nothing on
  it moved when towers 2 and 4 went off at 20:35 on 12 Nov. ch 2's tower
  is one of the five from the far end. The panel says "not readable" now;
  reading it needs one on/off by hand while the cameras are watched.
* 10:30 Shamroze: on a room's page he cannot tell whether the AC ran while
  the room sat empty. One room now has an AC line under the people line,
  slot for slot (blue running with people, red stripes running with nobody
  in, grey off, dark grey not read; paler where it is assumed), and three
  cards: how long it ran, how long with nobody in, Rs wasted. A 20-second
  live watch of the cafe runs to 11:21 for the sixth tower's switch.
* 10:40 Shamroze: why "not read" for the cafe all night? Two faults. At
  20:45 the lights changed round towers 2 and 3 (match 0.17-0.31) and the
  whole room was refused as "camera moved", though 1, 4, 5 matched; now
  only the astray units go unread. And from 07:14 the loop read all five
  off (units 0, room unknown for the sixth) and the AC line drew that as
  not read; now it is off. Loop restarted 10:39. Last night's rows stay as
  written; tonight should read three towers.
* 10:47 round: 93 MATCH, 0 MISSED, 3 GHOST -- 141 Gym (people exercising,
  0.73-0.82, gone by the check) and Reception Meeting Room (a real 0.78)
  the loop a pass behind; 141 Outside (NVR 3) outdoors, no unit. Nothing
  changed for them.
* 11:00 the cafe's tower 6 is the one at the back by the coffee machine,
  face on to ch 2 (Shamroze; I had been looking at the wrong tower). He had
  it switched off at 10:53: its louvre read ~52 on, ~23 off. A room can now
  be read on more than one camera (ac_units.yaml `also:`), and the cafe
  reads 1-5 on ch 14 and 6 on ch 2 -- six of six, a real "off" at last.
  Loop restarted 10:59. The panel now says "3 of 6 running".
* 11:10 Shamroze: the cafe's AC line still says "not read" for 00:00-
  07:14 -- the camera never switched off. Right: those rows were written
  before the 10:39 fix (tower 4 matched 0.53 at 07:09 and the whole room
  was refused); kept pictures read them now as off, but rows already
  written stay. Tonight the lights will still put towers 2, 3 and 6 astray,
  and 1, 4, 5 read. "not read" renamed "unit unreadable (camera on)".
* 11:30 Shamroze: confirm the units stay readable at night, when nobody is
  there to look. Not yet: last night's rows show Finance Room, Room 32 and
  Room 27 unread from about 01:00 to 07:00, and the night audits' pictures
  say why -- those cameras switch to infrared when the lights go off, and
  every calibration but Admin Room's is colour-only (Admin Room is the
  reverse: infrared-only, so colour evenings are refused). Each needs a
  night calibration: one on/off in the dark. Asked for.
* 11:30 Multi-camera rooms: the recorders' channel names are all defaults
  (read once each, read-only), so Shamroze's names live in his viewer.
  Every live channel is in a room except cd_nvr4:17 (a corridor), :26 (an
  outside lane with a guard), :31 (a pantry/kitchen) and :30, a duplicate
  of the cafe's cd_nvr1:14. Names asked for.
* 11:40 morning calibration (08:21-10:56 watch, every 5 minutes): no
  uncalibrated unit switched cleanly. Every local step was a chair, a bag,
  a door or a person (Room 17 ch 5, Reception, Room 26, Cyber Security,
  H First Floor Lobby, Marketing ch 3); the unit areas of Marketing,
  Wellows, Mosque and Room 8 stayed flat. Those units need a hand on/off,
  as tower 6 had. Nothing written.
* 12:30 Shamroze: from Who comes when, recommend AC timings -- when to run
  how many units, when to keep all off. ac_plan.py: each room's people
  half hour by half hour over up to ten working days, units in proportion
  to its busiest half hour, one unit after 8 pm only where people are
  there as a habit, short dips and short visits smoothed out. Under Who
  comes when, a line and a 24-hour bar a room, with the saving against all
  units 10-8. The cafe, from one full day so far: 1 at 10, 2 from 10:30, 3
  at noon, all 6 at 3, down to 2 by 6:30, 1 after 8 -- about Rs 1,600 a day
  less. test_ac_plan.py.
* 13:15 Shamroze: the timings on the front page too, one click, for the
  rooms a camera reads (with what was observed) or every room. A button
  under the campuses opens "Recommended AC timings" for both; read rooms
  get a second, amber bar of what their units really did. Where every unit
  is read the plan is capped at the most ever seen running: the cafe ran
  16 unit-hours a day on two or three towers, the uncapped plan asked for
  36. Capped: 1 at 10, 2 at noon, 3 at 3, 1 after 6:30, never more than 3
  -- about Rs 2,580 a day less than all six 10-8.
* 13:15 Loading: a new visit sat on a black screen while the page was
  built. Now a curtain is the first thing painted -- before pandas and
  plotly are imported -- naming the campus, with changing lines and a
  moving bar, lifted when the page is built; only on a visit's first run,
  so the half-minute refresh does not flash it.
* 13:30 The loop now keeps every AC camera's frame every 10 min in
  frames/ac_keep (3 days) for calibrating from the data, and
  ac_units.yaml takes an `infrared:` block for nights. Loop restarted
  12:24; 26 frames in its first minutes.
* 15:35 Shamroze: the timings page looked odd. Rebuilt as cards, a room
  each, on one page: the saving on top, then the day in five parts in
  plain words (night, arriving, working hours, going home, after hours --
  "1 AC 10am-12pm -> 2 AC 12pm-3pm -> ..."), the bars behind "Details".
  Three tiles above: the day's saving, the rooms, the room that saves most.
* 15:30 round: 87 MATCH, 0 MISSED, 6 GHOST; the gym not opened (ladies'
  hours). 141 Room 21 ch 23: a black bin under the counter counted 74
  times today, 00:00-15:38 -> a tight zone (74 of 75 notes go, ch 24's
  people stay). The rest were people just gone or outdoors. Loop
  restarted 15:42.
* 15:50 Shamroze's survey of 141's ground floors, by room: 141-C 14 units /
  21 t, 141-D 28 units / 31.5 t. Rooms the cameras see got their units;
  the rest went into unwatched_units (counted, never read). 141-D's
  ground-floor rooms are named "141 Room N (ground floor)": a new
  `building:` in rooms.yaml puts them under 141-D without renaming them.
  To confirm with him: whether Reception meeting room 2 and Assembly
  meeting room 2 have cameras, and whether 141 Admin Room is 141-D's R1.
  First and second floors to come. Loop restarted 15:53.
* 16:47 round: 84 MATCH, 1 MISSED, 3 GHOST; the gym not opened. The
  MISSED is 140-H After Entrance, a passage (no unit). UPS Room's people
  are real visitors (0.67-0.88; cooled on purpose anyway), the Meeting
  Room Lobby's too (0.85-0.90); 141 Reception Roof has a small thing at
  0.34 on ch 14 -- outdoors, no unit, left. Nothing changed, no restart.
* 17:00-18:45 Desks: the admin team's seating sheet into seating.yaml,
  counts only (701 desks, 399 given; no names), and a Desks tab. Shamroze
  matched 141-D: Finance is Room 19, HR Rooms 17-18, the data centre
  Rooms 15-16 (none of its desks given, whatever the sheet says -- an
  `override:`). Loop restarted 18:18 for Finance and the data centre's
  `building:`; one loop running.
* 18:47 round: 123 rooms, 2 GHOST, 1 MISSED, 2 FAINT, 7 DRIFT; nothing
  with a unit. Attendance Machine H and P3 Parking show nobody (a pass
  behind, no unit); the Pantry miss is a real person just in (0.89).
  Room 17 (47 desks, never more than 5 seen): its three cameras see most
  desks and the chairs really are empty -- the low count is real. But
  xvr3 ch 8 is hazy (lens dirty or misted): on the list for Shamroze's
  morning camera fixes. Nothing changed, no restart.
* 19:25 seat map numbers for 13 Nov, 10-19 (local seats.txt, no camera
  opened): Room 18 33 seats used, Marketing 26, Basement 20, 141 Room 32
  19, Room 17 6. AutoOS and 141 Room 22 had people all day but no seat
  held 15% of it -- pictures after 22:00 to see why.
* 20:47 round: 123 rooms, 2 GHOST, 0 MISSED, 1 FAINT; 54 night
  detections, the ones looked at (HR Room, Cyber Security, 141 Reception
  Meeting Room) real people working late. 141 IT Sub Store (a unit) read
  "1" for 10-15 min every 15-30 min from 19:27 to 20:35, nobody on its
  four cameras at 20:45 and no night detection: somebody coming and
  going, or a ghost -- no frame of it yet, so left; watch at 22:47. The
  other ghost is the Meeting Room Lobby (no unit). Nothing changed.
* 22:20 seat maps for 13 Nov drawn on tonight's frames (71, local).
  AutoOS's and 141 Room 22's "0 seats" was seat_map splitting each chair
  into 3-4 spots near the camera: it now measures a note against a
  spot's middle, with a reach of 0.3 of the camera's usual box height
  (Room 22 0 -> 6 seats, AutoOS 0 -> 2). test_seats has the case; all
  19 green. Room 22's ch 1 is dark and blurred on its right third --
  on the morning camera list. Two people still at Room 22's desks 22:22.
* 22:47 round: 4 GHOST, 1 MISSED, 2 FAINT; 33 night detections, most
  of them people working late (Creative, Wellows, Room 17, Rooms 11, 22,
  29). Three clear ghosts in rooms with a unit, fixed:
  - 141 Admin Room ch 5: a thing on the counter top, 0.25-0.64 six times
    from 22:14 -- zone [455,130,515,192] (640x360); nobody sits there.
  - Basement ch 25: an empty chair at the frame's edge, 0.31-0.60 every
    pass 21:23-23:01, the basement "occupied 1" all night -- a seat, so
    conf_after_hours 0.65 on ch 25 only (by day people there 0.73-0.83).
  - 141-D MR01 ch 15: the next office's desk through the glass door,
    0.26-0.51 all evening and its people at 13:39 -- zone [455,0,530,110].
  Left to watch at 00:47: 141 Room 25 ch 8's white chair (0.32-0.43 at
  night, but 0.73 at 22:53 and people there till late), and 141 IT Sub
  Store, "1" on and off until 22:43 with nothing on its cameras. Tests
  green, pushed; loop restarted 23:05 (one loop).
* 23:25 after the restart: Admin Room and MR01 empty since 23:10. 141
  Room 25 ch 8 at 23:18 (check_room): empty, a pile of bags in the
  corner at 0.40 -- zone [1660,600,1910,1060]; the alcove chair (0.42-
  0.58, a seat) still watched. Basement ch 24 and IT Sub Store ch 20 had
  faint 0.27-0.39 notes and nothing at all at 23:20: left. Loop
  restarted.
* 23:50 Basement ch 24: the far row's last white chair with a dark plant
  behind it, 0.26-0.34 in every pass 23:15-23:41, nobody in the 23:47
  frame -- a seat, so a night bar of 0.45 on ch 24 (people there at
  23:49 scored 0.63-0.92, real). Left for Shamroze: 141 Room 25's alcove
  chair, 0.32-0.59 at night (once 0.73) -- its one camera would need a
  night bar near 0.6, which could miss somebody working late
  (frames/141_Room_25_(2nd_floor)_cd_xvr1_ch08_boxes.jpg). Restarted.
* 00:47 round: 3 GHOST, 0 MISSED, 2 FAINT; 21 night detections. Fixed:
  141 Admin Room, ghost again from other faint spots (0.25-0.48) -- its
  evening people scored 0.55-0.94, so conf_after_hours 0.50 for the
  room. Real: 140-H Admin Room's guard, feet up (0.54). For Shamroze:
  Room 17 ch 3's far chairs, cut by the frame's top edge, read 0.44-0.85
  in the same two boxes every pass 23:28-01:01 -- Room 17 (4 units)
  "occupied" all night; seats by day and too strong for a night bar, so
  the camera wants tilting down (on the morning camera list). Wellows
  ch 16's dark shape by the door 0.29 once: left. Tests green, pushed,
  loop restarted.
* 01:20 141 Admin Room, Basement and MR01 empty since the restart. 141
  IT Sub Store "1" again at 01:13: faint things on ch 13 and ch 20, 0.26-
  0.42 all night, nobody on its cameras at 20:45 or 23:20; its people by
  day 0.60-0.86 -- conf_after_hours 0.45 for the room. Restarted.
* 01:50 sweep of every room the page called occupied (check_room, no
  audit): Squat Wolf 0/1, Marketing, Room 18 nothing at all (a pass's
  flicker). 141's second floor: empty black chairs read 0.35-0.67
  (Room 28 ch 2 0.67, Room 26 ch 10 0.43, Room 27 ch 7 0.35) -- while a
  real person working in Room 22 at 01:47 scored 0.39. In the dark a
  chair and a person score alike there, so no night bar: left for
  Shamroze. Tried on the seat notes: a box the same to 6 px in 4+
  passes of the hour before is 2.5% of notes by day, 12.6% at night --
  it would catch Room 17's and the basement's chairs, not most of the
  rest. An idea for the loop, not built.
* 02:47 round: 1 GHOST (Entry H, no unit), 0 MISSED -- the night's fixes
  hold. 23 night detections; in rooms with units they are empty black
  chairs in infrared: Creative Room ch 4 0.59, Room 18 ch 13 0.63, Room
  17 ch 5 0.62, Wellows ch 16 0.36, 141 Rooms 25/27/28 again. Seats, and
  as strong as real people at night, so nothing changed; written up for
  Shamroze in night_todo (a movement check at night, his call).
* 04:47 round: 5 GHOST (141 Room 26, Marketing, Room 18 with units; H
  Smoking Area, Prompt Cafe Gate without), 0 MISSED. Fixed: Marketing
  ch 13's doorway (door, frame, the light above) read 0.44-0.64 seven
  times 00:53-05:02 over its 0.40 night bar -- zone [1300,40,1560,830];
  nobody sits in a doorway. Room 26 and Room 18 are the black chairs
  again. Real and worth knowing: somebody asleep on a bean bag in 141
  Learning Center at 04:59, scored only 0.28. Tests green, pushed, loop
  restarted.
* 05:20 Marketing empty from 05:08, after the doorway zone.
* 06:47 round (dawn, the cameras leaving infrared): 9 GHOST, 0 MISSED.
  In the rooms with units the loop's last notes were at a different
  spot each pass (Creative Room ch 4 five spots 06:15-06:58, Marketing
  ch 3 and 13, Wellows ch 15) at 0.28-0.64 -- the light changing, not
  one thing to zone. 141 Admin Room ch 5's chairs at the back (x 350,
  y 106) 0.31 at 00:44 and 0.56 at 06:44: whether they are this room's
  seats or the next room's through the door is not clear -- left for
  Shamroze. Nothing changed.
* 07:20 the morning camera list for Shamroze, one picture from daylight
  frames (frames/morning/camera_list_14nov.jpg, local only): Room 17 ch 8
  hazy, Room 17 ch 3 to tilt down, 141 Room 22 ch 1 blurred on the right,
  141 Room 25 ch 8's alcove chair. Sent with the morning report.
* 08:25 infrared calibration: frames/ac_keep 13 Nov 19:00 to 14 Nov
  08:30, every AC camera through the step-finder -- no clean local step
  anywhere: no unit switched in infrared last night, so there is no
  before/after pair to calibrate on. Still open; the units have to be
  seen switching after dark (or Shamroze switches one, once, at night).
* 08:47 round: 5 GHOST, all where there is no unit (141 First Aid Room,
  SoftFM Store, 141-D Outside Area, H Basement Parking, Solar Array);
  0 MISSED. Nothing changed. Morning report and the camera list sent.

## 14 Nov, day (Shamroze on site)

* 10:44 built the night movement check (Shamroze: "haan, banao"): after
  hours a box whose pixels have not moved for 40 minutes is furniture.
  Replayed on the night's kept frames: chairs, a monitor and Marketing's
  doorway set aside from about 00:56, the sleeper and the guard kept.
* 10:50-11:30 Prompt Cafe with Shamroze: General 2.5 t #1 (beam, louvre,
  gap 26) and #2 (behind a light he moved, louvre just above the date,
  gap 66; view check moved off the date) on ch14; Kenwood #1 on ch20 by
  its flap (on 30-35, off 16-17), in an `also:` block. Two Kenwoods need
  a camera moved: unseen_units 2.
* 11:40 Mosque: both Kenwoods by their displays (41-45 / 1-2 and 52-60 /
  0.5-1.6). 12:05 the top one's view check took in the clock's seconds
  (13 of 96 frames unread): moved below the clock, lowest 0.90 since.
* 12:10 docs/camera_work_list.md for the camera team (Monday): every
  room with a unit, building by building; 103 units in rooms with a
  camera, 16 read. 141's Rooms 20-32 and Squat Wolf placed in 141-D
  (the seating sheet's code). Room 17 ch8 dead (black) at 11:55.
* 12:13 round: 2 GHOST (141 HFM Workshop, 141-C Outside Area; no unit),
  0 MISSED. The cafe read "on, 1" and the mosque "off, 0" live, as on
  site. 12:47 round skipped: the 12:13 one had just finished.
* 14:47 round: 2 GHOST (141-C Outside Area; Room 17), 0 MISSED. Room 17
  flickers "1" every 10-15 min this Saturday afternoon -- ch5 0.87 at
  14:40 and ch3 0.83 at 14:44 look like somebody in, and ch3's far chairs
  are on the camera list (tilt down). Nothing changed.
* 16:47 round: 1 GHOST (141 Ablution Area, no unit), 0 MISSED, 3 FAINT;
  the gym not opened (ladies' hours). Nothing changed.
* 18:47 round: 2 GHOST (H Basement Parking, H Ground Floor Lobby; no
  units), 0 MISSED, 4 FAINT (0.28-0.41). Nothing changed.
* 20:47 round: 2 GHOST (140-H Commons, Attendance Machine H; no units),
  0 MISSED. Night detections in rooms with units at 20:56-21:01 are
  empty black chairs: Squat Wolf Room 2 ch6 (0.46), Squat Wolf Room 1
  ch5 (the next room's chair through the doorway), 141 Admin Room ch5
  (0.61). The movement check had set aside only the 141-C Cafe's spot
  by 20:54 -- the lights went off around 20:00; left for it to take
  them by the next look rather than zoned. Nothing changed.
* 21:05-21:30 the movement check on its first real night took nothing
  but the cafe's spot: Squat Wolf Room 1's chair was boxed identically in
  every pass from 20:24 and still counted at 21:07. Probed through the
  loop's own fetch, a minute apart: the chair's box changed 1.4% (over
  the 1% bar -- infrared noise), and once the exposure stepped (mean grey
  119 -> 129) 86% of the picture "moved". Fixed: the picture's brightness
  shift is taken out before comparing, the bar is 3% (people moving
  measured 4-74%), and a chair the detector misses for a pass keeps its
  clock if nothing there moved (141 Admin Room missed one pass in nine).
  Replayed on 13-14 Nov: sleeper and guard still counted, chairs still
  set aside. Tests green, pushed, loop restarted.
* 22:20 the fixed movement check at work, 56 min after the restart:
  furniture set aside in 18 rooms (Squat Wolf 1's chair, 141 Admin Room,
  Creative, DL Department, 141 Rooms 11, 22, 25, 27, 28, 29, IT Sub Store,
  First Aid...). Checked on the cameras: 141 Room 11's and Room 29's set-
  aside boxes are empty chairs; in 141 Room 22 a real person typing at a
  laptop (0.46-0.76, his box moving every pass) is still counted -- the
  box set aside there is the empty chair beside him.
* 22:47 round: 2 GHOST (141 Outside (NVR 3), H Backside; no units),
  0 MISSED, 5 FAINT -- none of the chairs the loop now sets aside came
  back as MISSED (verify_live reads still_spots.json). Nothing changed.

## 15 Nov

* 00:47 round: 1 GHOST (141-D Outside Area, no unit), 0 MISSED. The
  movement check's first full night: at 00:53 six rooms with units read
  occupied (140-H Admin Room's guard, real; Squat Wolf 3, 141 Room 6,
  Assembly and Reception meeting rooms, all only since 00:49-00:53)
  against about fourteen at 01:50 the night before (Room 17, Room 18,
  Marketing, Creative, 141 Rooms 22-28...). Nothing changed.
* 02:47 round: 2 GHOST (141 Outside (NVR 4), no unit; 141-C Cafe, six
  units), 0 MISSED. The cafe read "1" on and off 00:10-02:54 from two
  small things seen too seldom in a row for the movement check: a bag on
  a table on ch 14 (16x30, 0.25-0.47) -- zoned; bin bags piled on the
  counter on ch 2 (24x46, 0.25-0.43) -- staff may stand there by day, so
  conf_after_hours 0.45 on ch 2 only. Tests green, pushed, restarted.
* 04:47 round: 1 GHOST (Attendance Machine H, no unit), 0 MISSED, Rooms
  7 and 11 FAINT. 141 Room 29 read occupied from 04:29: on ch 13 one
  object was boxed 63x171 and set aside, then boxed 22x66 inside that
  (0.26-0.34), which matched nothing and counted afresh. The movement
  check now leaves out a box mostly inside a spot already set aside,
  with nothing moved there (somebody in that chair is a bigger box and
  is still counted -- tested). Tests green, pushed (5162caf), restarted
  05:03, so the night's chairs count again until about 05:45. Night
  check: a bin bag by the cafe's drum on ch 2 (0.55, new since 02:47,
  probably the cleaners), empty chairs in 141 Rooms 27 and 28 and a
  thing on a Room 27 desk (0.31) -- all still objects the movement check
  sets aside; no zone.
* 05:25: the movement check's clocks now survive a loop restart (each
  pass keeps them in still_state.npz, local and ignored, never a private
  room). Tests green, pushed (807132e), restarted 05:11 and again 05:20
  to see it: the first pass after had Room 27's chair still timed from
  05:13 and Squat Wolf 0's from 05:11, so a fix at night no longer has
  the chairs counted for forty minutes.
* 06:05: infrared calibration from frames/ac_keep. No unit switched in
  the dark in Finance, Learning Center, Room 32 or Room 27 (flat both
  nights; Room 27 first written here as never infrared -- wrong, see
  06:35). Admin Room: a colour block for the days
  its camera comes back in colour (lit 17.0, blank 2.2, threshold 9.6),
  and its anchor moved off the flap -- at night 39 of 43 frames with
  the unit off had been refused as a moved camera. All 202 kept frames
  now read. Tests green (test_ac_detect taught the nested block),
  pushed (98c9cc2), restarted 06:02; at 06:06 the page has Admin
  Room's unit "off" where it had "unknown".
* 06:35: the dashboard once more at 375 px, dark: front page, 141-C/D's
  Overview, Who comes when, Rooms, Desks, Empty time, Energy -- no
  error, nothing wider than the screen (the day timeline scrolls in
  its own box, as designed). At 06:20 it said 17 people: objects in
  Marketing, Creative Room, Basement and Squat Wolf 1 that scored up
  as the light changed at 06:04-06:11, timed by the movement check and
  due to be set aside by about 06:50; the clocks from before the 06:02
  restart were kept (Squat Wolf 0's chair from 05:11). Energy's
  "19 kWh, Rs 1,244" for the night is 0% measured -- assumed from those
  night counts. Room 27 does go infrared (corrected above), flat 1-3.
* 06:47 round: 4 GHOST (141-D Squat Wolf 4, Cyber Security Room, Room
  18, H Basement Parking), 1 MISSED (Entry H: a man walking in at
  06:49, the loop a pass behind), 3 FAINT. The three rooms are empty:
  chairs boxed afresh as the cameras went from infrared to colour at
  dawn, so their 40-minute clocks started again (a chair set aside in
  infrared comes back in colour as a box of another shape). Same at
  06:04-06:11 (Marketing, Creative, Basement), all set aside by 06:54.
  Night check: somebody real working in AutoOS at 06:55 (0.91/0.80);
  a cable bundle on a 141 Room 11 desk (0.60), a chair through Room
  3's door (0.29), a shape at the cafe's far counter (0.67, maybe
  staff at 07:00) -- still things for the movement check, or not sure.
  Nothing changed.
* 07:20: every calibrated unit against every frame kept 13-15 Nov, the
  frames either side of each threshold looked at. Three read a RUNNING
  unit as OFF: 141 Room 27 by day (lit display 16-30 against 28.2; also
  its anchor took in the ceiling light) -> 12.4 and an anchor on the
  TV's corner; 141 Learning Center (louvres open, display lit, 31-36
  against 36.1 -- including 04:22-05:44 on 14 Nov, empty room) -> 27.2;
  Prompt Cafe's General 1 through the evening (louvre open, 36-38
  against 38.7, 17:08-21:10 on 14 Nov) -> 30.4. Tests green, pushed
  (9893b64, 7cb4f16), restarted 07:14 and 07:20; first pass 07:24 has
  Room 27 read "off" in colour. Left for later: Prompt Cafe's Kenwood
  (21-29 around 24.6), the Mosque's and Finance's view checks failing
  on about half their frames.
* 07:40: the Mosque's unread frames all predate its camera being
  turned on 14 Nov 11:40 -- nothing wrong. Finance's unit had been
  unread since 13 Nov 23:36: its anchor was on the unit's top vents,
  which show only under the room light. Moved to the floor unit's
  lower body (every colour frame 0.80+, a 50 px nudge -0.03); all 110
  colour frames read, none refused. Tests green, pushed (dc29305),
  restarted 07:33; its 07:15 and 07:20 frames read "off" (the camera
  flips back to infrared at dawn, read unknown, as it should).
* 07:50: nothing left on the list that can be done without Shamroze
  (the Kenwood's on/off, the dawn proposal, names, 140-H rooms) or a
  working day (seat map). Dashboard once more at 375 px, dark: no
  error, nothing wider than the screen on either campus. The morning's
  fixes show: 141-C/D has Room 27 "all off" where it said not
  readable; 140-H has Admin Room "all off, 1 person in" (the guard).
* 08:47 round: 3 GHOST, all rooms with no unit (141 Corridor Roof, 141
  Pantry 2nd floor, 141-C Outside Area -- empty frames, the loop a pass
  behind; the pantry's coffee machine has a picture of food on it, to
  watch if it repeats), 0 MISSED. Check pictures: the cafe's drum and
  bin bag (ch 2, 0.69), Wellows' two chairs (ch 15) and First Aid's
  chair (0.31) are all in still_spots -- the movement check has them
  aside. Staff at the cafe's coffee machine (ch 14), real. Squat Wolf
  1's ch 5 counted a man sitting beyond its doorway (0.68, 08:55) --
  whether that is the same room is for Shamroze (frames/141-D_Squat_
  Wolf_Room_1_cd_nvr3_ch05_boxes.jpg). Nothing changed.
* 10:47 round: 1 GHOST (Solar Array, outside, no unit -- third time
  today, an object out there), 0 MISSED, 11 FOLLOWING (Sunday work
  going on). Real people on a Sunday: workmen in 141 Admin Room (three,
  on the floor and at the desks), a man at the racks in 141 Data
  Centre at 10:51 (it read "1"; the door he opened lit ch 19), the
  cafe's staff, 140-H Admin Room's guard. Squat Wolf 1's figure beyond
  the doorway (08:55) has not moved since and is set aside: a thing,
  not a man. Nothing changed.

## 17 Nov

* 11:05-12:30: Shamroze, 16 Nov 16:42 -- the 141-C cafe had four towers
  running and the page said two of six. Kept frames at that time: towers
  2, 3, 4 and 5 open; towers 2 and 3 failed their view check on most
  daytime frames (151 and 165 of 273: people and light round each
  louvre). Towers 2-4 now check the wall above the people, tower 6 the
  left wall on ch 2 (182 of 268 had failed); every cafe frame reads.
  Tower 3's night readings (33-39, shut) had sat over its 35.7: 42.0.
  Pushed a6cbd92, restarted 11:34; 11:49 frames read towers 1 and 2 on,
  the rest plainly shut. The first pass after the restart took 888 s
  with 22 rooms unanswered (recorders slow, not the change).
* Energy tab, "Hour by hour for" (his ask, 16 Nov): the campus or any
  room, rupees each hour with the waste on top, the stretches it ran
  with nobody in as tips, a line a day for the week (59abacd).
* 12:47 round (working hours, so no night check): 3 GHOST (141 Admin
  Room -- the workmen gone, the loop a pass behind; 141 Lobby and Cafe
  Stairs, no unit), 0 MISSED. Nothing changed.
* 14:47 round: 5 GHOST, each once and in a room with no unit (140-H
  Lobby -- a passer-by beyond the glass; SoftFM Store, 141-D Genset,
  First Floor Lobby, P2 Parking -- empty, the loop a pass behind),
  0 MISSED. Nothing changed. (field_audit must run in the hfm_energy
  env; the base Python has no cv2.)
* "Every room, every day" on each campus Overview and Energy (967bdf7):
  each room's AC rupees a day and what could have been saved.
* 16:57 round: 1 GHOST (141-C Corridor, no unit), 0 MISSED.
* Shamroze: "few people, six towers on" -- more units running than the
  people in need now counts as could-save: `people_per_unit` in
  rooms.yaml (141-C Cafe 5, Prompt Cafe 6, Mosque 8, from each room's
  busiest in a week), one spare allowed; a "More ACs than people" card.
  Today the cafe ran 6 towers for 13 people 13:42-14:30 (4 would do).
* Monday's meter readings (11:00 and 17:30) entered with log_meter,
  which failed on the camera role (no read on `meters`, the aborted
  transaction took the insert with it) -- fixed. daily_units now
  differences the meter's face before trusting log_meter's own units
  column. New on Energy: "Units an hour, reading to reading" --
  the weekend ran at ~10 units an hour, a working day 19-21, Monday's
  daytime 24. Readings form's Save button readable in light.

## 17 Nov, 18:47 round

* field_audit: 85 of 86 cameras (Squat Wolf Room 4 gave no frame, as before);
  doctor/verify/ac_survey ok. Two GHOSTs (Admin Room: a jacket and bag on
  a chair; 141 SoftFM Store, 0.38 in the dark) and a MISSED in the Pantry
  (a person who had just walked in -- the loop a pass behind).
* Three more rounds on Admin Room and SoftFM Store: neither came back.
  Nothing changed; no restart.


## 17 Nov, evening

* Readings 17:36 entered (52434 / 34168): 181 and 183 units in 24.1 h.
* Energy: a new card under the readings form -- units a day over the last
  week of readings (368), a month at that pace (~11,000 units) and the bill
  split into off-peak and peak (~Rs 7.7 lakh at 67/81); the units-an-hour
  chart moved up beside it. Supabase: 25 MB after 12 days.


## 17 Nov, 19:25

* night_todo: seat notes for today -- seat_map.py drew 102 maps locally
  (frames/seats, never committed). Most seats used: 141-C Cafe 30, Room 18
  29, Marketing 24, Room 32 23, Prompt Cafe 22, Basement 21. Ticked.


## 18 Nov, 10:31 round

* The laptop slept from 17 Nov 19:56 to 18 Nov 10:30 (Windows: 'Sleep Reason:
  Battery' -- the charger was off). No passes, audits or ac_keep frames
  overnight; the loop carried on by itself on waking (first pass 10:33).
  Shamroze put the charger back at 10:35.
* field_audit: 86 of 86 cameras. 38 rooms looked wrong in round 1 (the page
  was still last night's); after round 2, one MISSED and three GHOSTs, and
  three more rounds each: all MATCH. Nothing changed; no restart.


* 18 Nov ~11:00: the Mosque's top unit was on 19:17-19:54 last night with
  nobody in (display lit, louvre open in ac_keep) and off at 10:31. The
  'on' written at 10:33 was the pass the laptop slept in, finished on
  waking. room_loop now throws away a pass longer than 30 min
  (stale_pass; the slowest real one in 1,684 took 15). Loop restarted.


* 18 Nov 11:40: housekeeping. 64 old 'EnergyCam loop' windows (cmd /k, one
  per restart since 11 Nov, their python long stopped) closed; the live loop
  kept. restart_loop.bat now closes the old window when it stops the loop;
  tried once -- 'closing 1 old loop window', one loop running after.

* 18 Nov 11:55: on Shamroze's yes, the 44 audits older than 3 days (11-15 Nov,
  folder and zip each, 853 MB of unblurred pictures) moved to the Recycle Bin;
  the 5 newest kept.


* 18 Nov 12:20: One room -- 'ACs running' under the AC line: units seen
  running slot by slot (each hour's most above), and every stretch of the day
  in a scrolling list: from-to, how long, units running, people in, and 'N
  would do' where people_per_unit says fewer. Cafe today: 3 running for 3-12
  people 11:10-12:15. The people line no longer carries the last count through
  a stretch nobody watched (it showed '1 person' all night while the laptop
  slept).


## 18 Nov, 12:47 round

* field_audit: 86 of 86 cameras; 14 rooms re-checked in round 2, none left --
  0 GHOST, 0 MISSED, no disagreement pictures. Nothing changed; no restart.


## 18 Nov, 14:45 -- savings scoreboard, peak hours, weekly mail

* New tab "Savings & peak": the scoreboard (140-H meters 368 units a day
  against 615 on the Oct bill and 574 in Nov 2025 -- weather and solar
  included, the page says so; Rs 44,977 could have been saved 11-17 Nov) and
  every room's peak-hours cost (Rs ~10,600 a usual day, ~Rs 1,700 of it with
  nobody in). A day whose peak hours were slept through (17 Nov, laptop
  asleep 19:56) is left out of the usual peak day; the week before is
  compared only on the rooms both weeks watched.
* weekly_report.py mails it every Monday from 09:00 (the loop starts it);
  the address is in .env only. ledger_data.py now holds the page's rooms
  and ledger reading, shared with the mail.
* For Shamroze: Room 18 shows 1-2 people off and on every night 12-5 am (all
  7 nights). Somebody sleeping there, or a chair? Its AC is in no camera.
* The first mail did not go: Gmail drops the connection at login, on 465
  and 587 alike. This laptop's Kaspersky Endpoint Security sits inside the
  connection (the certificate smtp.gmail.com shows is Kaspersky's). Not
  changed from here -- an antivirus setting is for Shamroze or IT: exclude
  python.exe from mail / encrypted-connection scanning, or a fresh app
  password for SENDER_EMAIL. Tries are capped at two a week so a refused
  login is not repeated every three hours. Loop restarted 14:43.

## 18 Nov, 14:49 round

* field_audit: 86 of 86 cameras; 22 rooms re-checked in round 2; 0 MISSED,
  1 GHOST -- Admin Room (page 1 person, nobody in frame), still a GHOST on
  three rounds alone. Not an object: check_room at 0.15 found nothing (the
  CCTV monitors on its wall included), and the loop wrote the room empty at
  15:01 -- it had seen somebody at 14:48 and needs two empty passes to say
  so. Nothing changed; no restart. Savings & peak tab checked on a phone in
  dark: nothing wider than the screen.
* Room 18 at night is the housekeeping staff (Shamroze, 18 Nov). Its five
  units are in no camera, so whether they ran then is not known.

## 18 Nov, 18:30-23:55 -- dashboard: faster, honest last-out, readings form

* 18:08 readings logged (gf 52630, first 34402: +196 and +234 since 17:36).
* Ledger 6x faster, finished days kept on disk (Savings tab 30 s -> 2 s);
  "Last out yesterday" no longer shows the moment the laptop slept.
* New readings form: both meters side by side with the last reading; as
  soon as a number is in, the units since then (a day's pace only from 12 h
  up); red and not saved when lower than the last, amber when far from the
  meter's usual day; when it was read can be set and follows the clock
  until somebody sets it; solar and the high folded away; one Save. Checked
  in light, dark and at phone width; nothing saved while testing.

## 18 Nov, 23:58 round (field_audit_20261118_2358)

* 86 of 86 cameras; 18 rooms re-checked; 0 MISSED, 3 GHOST: Marketing (the
  loop held 1 person 23:23-00:14, then let it go -- drop_still), Pantry
  (23:48-00:10, gone by itself) and H Basement Parking (no unit; ch10's left
  edge cuts somebody standing outside the frame). Nothing to zone.
* Night pictures: Board Room 3, 141 Room 7 2, 141 Admin Room 6-7 packing,
  Wellows 1, 141 First Aid a guard -- all real people at midnight.
  For Shamroze: 141 Reception Meeting Room, dark and empty, chairs at
  0.40 (frames/141_Reception_Meeting_Room_cd_nvr2_ch09_boxes.jpg); seats,
  so no zone -- drop_still lets it go after 40 min. Nothing changed.
* 01:00 Front page: a "Savings & peak" door under AC timings and Desks,
  carrying last week's could-have-been-saved and the peak hours a day
  (Rs 43,648 for 12-18 Nov, peak Rs 11,183 a day); ?view= opens a tab.
* 01:15 Energy tab in three parts behind a switch -- Meters & bill (the
  form first), AC room by room, Where to start -- instead of fifteen
  sections down one page (17 s); each draws only its own (meters ~13 s
  with the page's first load, rooms 8 s, where to start at once). "Tue 17"
  alone as a heading is now "The last full day, Tue 17".
* 01:20 Every tab at 375 px in dark (Overview, Who comes when, Rooms, Desks,
  Empty time, Energy's three parts, Savings & peak, One room, Camera
  health, Numbers & history): the page never wider than the screen, nothing
  sticking out of its box. The dashboard list in night_todo is done.
* 02:00 Faster again, same figures: empty_view.watched goes straight to a
  window's beats (1.0 -> 0.14 s), person_hours_in_windows on seconds and
  each window's own rows (1.9 -> 0.18 s), and load_history keeps finished
  days six hours and reads only today each minute (it was a month, 79,000
  rows, again every minute; the split gives the same 70,156 rows in the
  same order). Warm: Where to start 12 -> 4 s, AC room by room 2 s.
* 01:55 Mobile + dark check of the front page: fits; it said "Good
  afternoon" at 1:50 in the night (midnight-5 fell into afternoon) -- now
  "Good night". Nothing else found.
* 03:20 The 2-hour audit job had expired (session jobs last seven days):
  no round after 23:58. Set again, every two hours at :17 (first 04:25).

## 19 Nov, 04:25 round (field_audit_20261119_0425)

* 86 of 86 cameras; 10 rooms re-checked; 0 MISSED, 1 GHOST: H Street
  (outside, parked cars; not counted indoors).
* Night pictures: 141 Room 28's black chairs at 0.52-0.71 (seats: no zone,
  drop_still); Basement Meeting Room -- the plant in the bottom-left corner
  at 0.34, nine times tonight with the room empty: an ignore box on ch22
  (rooms.yaml), the plant only; nobody sits there. Loop restarted.
* 06:00 ac_keep 17-19 Nov in infrared: no clean switch to calibrate from.
  Room 32's flap seems to open at 07:30 on 17 Nov but with the dawn light
  rising at the same time -- left (frames/room32_ir_step_17nov.jpg).

## 19 Nov, 06:25 round (field_audit_20261119_0625)

* 86 of 86 cameras; 16 rooms re-checked; 0 MISSED, 0 GHOST. Basement
  Meeting Room empty since its plant zone (04:49 restart).
* Dawn again: 06:27-06:40 nine rooms came back "occupied" together --
  chairs in the changing light (Marketing 0.47 at 06:34). Added to the
  15 Nov proposal, which waits for Shamroze's yes. Nothing changed.
* 07:50 Room 32's 07:30 infrared "step" came again today at the same
  minute with the light: it is the sunrise on the unit, not a switch. Noted
  in night_todo (an infrared on would have to sit above ~16).

## 19 Nov, 08:25 round (field_audit_20261119_0825)

* 86 of 86 cameras; 20 rooms re-checked; 1 MISSED, 1 GHOST, neither a
  fault: Gaming Area's "missed person" on ch12 is the pool table's corner
  leg at 0.70, once (0 detections a minute later; the page said empty,
  rightly); RO Plant (no unit) somebody at the frame's edge.
  Morning: eight rooms with a unit came in 08:09-08:35 -- arrivals and the
  cleaners. Nothing changed.

## 19 Nov, 10:25 round (field_audit_20261119_1025)

* 86 of 86 cameras; 26 rooms re-checked; 0 MISSED, 5 GHOST. Three outside
  (no unit). 141 Room 5: a real person cut by ch11's bottom edge -- the
  page is right. 141 Room 21: the bin under the counter (13 Nov's zone)
  has moved; the loop's box (seats/2026-11-19.csv) sat 74-80% inside the
  zone, under the 80% that ignores it, so the room read "1 person" from
  08:24 on. Zone widened to [585,330,660,460] (the bin 100% in, a seated
  person 19%). Loop restarted.
* 11:00 For Shamroze: 141-C Cafe. Night -- tower 2 ran until 00:18-00:31
  with the cafe empty 00:01-00:27; its louvre plainly open in the kept
  frames (confirmed). Morning 07:05-08:09 the page said tower 5 ran -- its
  louvre was shut; the lighting fooled it (noted in night_todo).
  Basement: units now in frame on ch 24/25 (Haier displays) and ch 23 (cut
  at the top); Basement and DL Department set ac: visible so their frames
  are kept for calibration. Loop restarted.
* 11:30 Accuracy of the AC readings (Shamroze: "100% exact -- at night I
  send the team when it says on"). Every calibrated unit checked against
  every kept frame 17-19 Nov:
  - Louvres and flaps now read by their darkness (the box's darkest tenth
    against the ring round it) -- a change of light lifts contrast, not
    darkness. 141-C Cafe towers 1-6, Learning Center, Room 32, Prompt Cafe
    Generals. Readings that change: cafe tower 5 this morning (5, were a
    false on), Prompt Cafe General 1 (23 false ons: all night 18 Nov 22:32
    - 01:45, and this morning), cafe tower 1 (13 false offs, 17 Nov
    afternoon) -- each checked by eye. One frame (cafe tower 6, 17 Nov
    11:33) unclear.
  - Prompt Cafe's ch 20 Kenwood: no gap between open and shut, a night of
    "on" with no flap in view -- unread until re-measured (room unknown,
    never a guessed on).
  - Displays (Admin, Finance, Room 27, Mosque x2) sit in clean gaps.
  Live, 11:30 after the restart: towers 2 and 3 open and read running, 1, 4, 5 and 6 shut and read off -- all six right by eye.
* 11:45 Camera audit, 140-H basement and ground floor (docs/ac_camera_audit.md),
  after the camera team's adjustment. Basement 6 units: 3 readable, 2-3
  partly, 1 in no camera. Ground floor 23 units: 6 readable, about 4 partly,
  12-13 in no camera. AutoOS set ac: visible (a split on ch 10). Loop
  restarted.
* 12:15 Dashboard, "whatever I open says 140-H" (Shamroze): the password
  page said "140-H · Disrupt" on every phone -- now both campuses; Savings
  opened on both campuses, 140-H first -- now on the campus open; a switch
  of campus, or Light/Dark, landed on Overview -- now keeps the tab;
  "Dark" did nothing since light became the default -- fixed; 141's Energy
  opened on a line about 140-H's meters -- now on its own rooms. Tests green.
* 12:25 Second camera audit, 140-H (Shamroze: "more cameras see the ACs,
  each room has several"): a full-size frame of all 96 channels, each
  looked at. Found: Reception's wall split (nvr1 ch11) and its whole floor
  tower (ch16); Marketing ch13's row of four along the far wall -- with
  ch3 and the Kenwood, all 5 Marketing units in camera. Ground floor now
  11 of 23 in camera (10 readable), 11 in none, HR unsure. xvr3 ch4
  (140-H Lobby Area) black. docs/ac_camera_audit.md rewritten.
* 12:55 Round: field_audit 12:31 -- MISSED 0, GHOST 0, 95 match, doctor
  ok, no disagreement pictures; nothing to fix. Calibrated from
  frames/ac_keep, nobody switching (Shamroze: "calibrate it yourself from
  the data"): 140-H Reception's split (nvr1 ch11, louvre, dark_max 0.46)
  and floor tower (ch16, front outlet, anchor_roi on its top). Replayed
  over every kept frame 17-19 Nov against the eye: no "running" in an off
  period; the split misses its narrowest swing (17 Nov 09:45-14:00) on
  purpose. Marketing, Wellows ch16, AutoOS, Basement and DL were moved or
  marked this morning: their frames start today, calibrate after this
  evening's switch-off (night_todo). Loop restarted 12:57; its first pass
  (13:01) wrote Reception on, 1 unit running -- by eye the split's louvre
  open, the tower shut.
* 13:30 Follow-up count (Shamroze: "how many in camera, how many
  calibrated") and 141's cameras, all 103 that answered, each looked at.
  140-H 58 units / 23 in camera / 7 calibrated; 141-C/D 71 / 24 / 10;
  both 129 / 47 / 17 -- the table at the top of docs/ac_camera_audit.md.
  At 141 most cameras hang beside the unit: ten rooms' units found in
  frame end-on (Reception MR, Rooms 6, 7, 21, 29, Room 32 MR, MR 01/02,
  141-D MR01/02), set ac: visible so their frames are kept. Room 26, Room 8
  and Learning Center's second unit: three days of frames, no change at
  the unit -- not readable from those angles. Finance and Room 27 each
  show a second unit the survey lacks. Loop restarted 13:30; the ten
  rooms' frames kept from 13:33.
* 13:50 Shamroze: 141 Finance Room and Room 27 have two units each --
  ac_count: 2 for both. Room 27's second split calibrated by its display
  from its switch-off of 18 Nov 13:50-14:03; replayed over every kept
  frame: no "running" in an off period (the bright evening lights wash
  its dot out, so there it reads "not running", never the reverse).
  Finance's floor unit: its grille never changes -- unseen_units: 1, so
  an "off" there is unknown. Count now 131 units / 49 in camera / 18
  calibrated. Loop restarted.
* 14:45 Round: field_audit 14:25 -- MISSED 0, GHOST 3 (141 Lobby 2nd
  floor, 141 SoftFM Store, Cafe Stairs), 86 match. Not objects:
  check_room at 14:38 found no detection at all on their four cameras,
  and all three went empty at 14:42 -- people passing between samples,
  held by CONFIRM_EMPTY. Nothing changed. The cameras moved this morning
  (Marketing, Wellows, AutoOS) show no clean switch yet; Wellows W1's
  louvre moved a few pixels at 10:30, not enough to calibrate on --
  tonight's switch-off. Doctor: 19 of about 101 units measured.
* 17:30 Round: field_audit 17:13 -- MISSED 1 (Cafe Stairs, caught on the
  loop's next pass, 17:20), GHOST 6 (141 Assembly MR, SoftFM Store, Squat
  Wolf 0, Cafe Shoe Rack, H Ground Floor Lobby, Lobby), 93 match. Not
  objects: check_room at 17:23 found no detection on any of their nine
  cameras; five went empty at 17:20 -- people leaving, held two passes.
  Lobby (dvr2 ch12) held 1 from 17:08 past 17:25 with nothing detected at
  17:23: the evening rush through it; look again next round. Dashboard
  (pushed): an unread unit no longer shown "off"; night rounds no longer
  start a department's day; phone page without the empty top band, tiles
  two by two; "worth a look" everywhere.
* 18:40 Round: field_audit 18:25 -- MISSED 0, GHOST 2 (141-C Genset, Old
  Finance Room), 99 match; both empty at 18:33 and nothing detected on
  their cameras at 18:35: people leaving. Lobby (dvr2 ch12) is a match
  now -- it was the evening rush. No switch-off yet on the cameras moved
  this morning (Basement ch23's "change" was the recorder's clock beside
  the box). The new 141 rooms on cd_nvr2 / cd_nvr1 are kept at 640x360 /
  720x576 -- see night_todo before calibrating them. Nothing changed.
* 19:30 Dashboard, the tabs left from the afternoon. Rooms: "2 of 21 units
  are calibrated" was 2 rooms reading on/off of 21 with a unit -- now "a
  camera reads 7 of the 46 units; 2 rooms show on or off". Who comes when:
  on 18 Nov every department "arrived at 10:25" -- the loop coming back
  after the laptop was off. An arrival at the moment the cameras came on
  is now marked unseen (day_story), kept out of the usual day and the
  first-to-arrive; the page says "before 10:25, the cameras came on then".
  No switch-off yet on the units waiting for calibration.
* 19:35 The follow-up count on the dashboard: rooms.yaml's new `in_view:`
  (units a camera shows, read or not; 27 rooms, 48 units from the 19 Nov
  audit) and the campus tile "Units a camera reads" now says "7 of 58 --
  15 more in camera, waiting to be calibrated" (141: 11 of 73, 15 more).
  It moves by itself as calibrations land. The loop does not read
  in_view; restarted anyway, as rooms.yaml changed.
* 19:38 Last look, phone and dark: whenever a campus had rooms worth a look,
  its header's "All campuses" went blue and jumped right -- the walk
  page's CSS (a bare .ec-back rule) rode in with the button. Scoped to the
  walk page's own heading. Stopping here; the calibrations wait for the
  switch-off.
* 21:14 Round: field_audit 20:25 -- MISSED 0, GHOST 4 (141 Rooms 27, 28,
  141-D MR02, H Backside Street): people coming and going (Room 27 had a
  man at his desk at 20:55). night_check at 20:36, with the office still
  in use, showed one real fault: HR Room's camera (dvr2 ch2) looks through
  the glass into the next room's open office, and counted its people as
  HR's -- seat notes 17-19 Nov: 625 of 1,015 boxes over there, and on 170
  passes (~3.8 h a day) they were all HR counted. Four zones beyond the
  glass, every HR seat below them; verify_live and check_room agree.
  Loop restarted. Left as they are: Board Room ch24's white chair (0.40-
  0.55 empty, but people sit in it -- a seat; drop_still takes it at
  night) and Lobby 1 ch8's dark trunk at the top edge (0.25-0.91, people
  do stand there; no unit) -- frames/140-H_Board_Room_nvr1_ch24_boxes.jpg,
  frames/Lobby_1_dvr2_ch08_boxes.jpg. Still no AC switch-off to calibrate.
* 22:48 Round: field_audit 22:25 -- MISSED 1, GHOST 2, 104 match: people
  leaving (Basement empty at 22:37, 141 Lobby 1st floor at 22:37) and two
  men walking through 141's lobby door between passes. HR Room, zoned at
  21:00, reads right (empty, match). night_check 22:40: Reception MR's
  five are a real meeting; Room 7's and Room 27's are black chairs the
  loop does not count (Room 27's AC is off anyway); Room 11's is a man
  beyond its glass door (2 passes a day alone -- a doorway, left); the
  Creative Room's bottom-edge object is new tonight (6 hits) -- drop_still
  should take it; look again at 00:25.
  Found: Basement ch23 is tilting down by itself, its picture 26 px
  higher at 22:20 than at 12:20, steadily (ch 21, 24, 25, DL still) -- a
  loose mount since the morning's adjustment; in camera_work_list for the
  team. Its split D's louvre shut at ~22:00, the first switch seen there,
  but nothing on a moving camera can be calibrated. No other switch yet.

* 00:55 Round: field_audit 00:25 -- GHOST 1, DRIFT 1, MISSED 0, the rest
  match. The ghost: H Basement Parking ch13, a thing at the far pillar's
  foot counted 0.25-0.62 every day and night since 12 Nov (253 passes the
  only box on the camera) -- zoned. night_check 00:36: 141 IT Sub Store
  ch20's fan and bags below the mirror, 0.25-0.54 all day in the dark
  store -- zoned; Data Centre Operations ch6, a 30x50 shape among the
  racks at 0.36-0.41 since 19 Nov 22:42 -- zoned (too small a zone to
  hold a person). Room 22's 0.86 is a man working at the far desk;
  Marketing ch13's at 00:30 the cleaner; the Creative Room's bottom-edge
  object is set aside by drop_still (not counted since midnight).
  Calibrated from ac_keep, nobody switching: Marketing M1 (ch3, its white
  light, on 10:00 / off 15:42), Marketing's Kenwood by ch13's camera
  (display, on 10:48 / off 22:01; view check moved to its badge -- the
  default passed the pre-move wall), Basement ch25 Haier (display, off
  22:01, lights unchanged). Replays: no false ON. 21 units read on both
  campuses, was 18. Marketing M2 waits for a second day; Wellows W1 too
  faint; AutoOS unclear at night. Tests green, pushed 3ae2936, loop
  restarted 00:54 (one loop).
* 02:50 Round: field_audit 02:25 -- MISSED 1, GHOST 7, FAINT 6, 103 match.
  Six ghosts were people a pass ahead of the page: Mosque (three passes
  0.75-0.92 at 02:17-02:25, people at prayer), Cafe Shoe Rack and Prompt
  Cafe on the way, H Backside Street, the outside areas (guards). 141
  Outside (NVR 4) ch7 also has debris on the ground, 10x10 at 0.25-0.43,
  new tonight -- left. 140-H Lobby Area: a small box on the wall, 0.26-
  0.36 on the nights of 13, 15 and 20 Nov -- zoned. Room 17's MISSED is
  the empty chair at ch3's top edge, which drop_still had set aside (the
  page right; the camera tilt is on the team's list).
  Found: from the 00:54 restart the loop kept only a calibrated room's
  calibrated cameras (Basement ch 21/23/24 stopped; Room 32's ch 26 never
  kept) -- ac_cameras now keeps all while in_view outnumbers the units
  read. Calibrated the Basement's ch24 Haier (display, off 22:01); 22
  units read on both campuses. DL, the First Floor Lobby Kenwood and the
  eleven 141 cameras: no clean switch. Tests green, pushed 74a2867 and
  52f228a, loop restarted 02:48 (one loop).
* 04:45 Round: field_audit 04:25 -- MISSED 0, GHOST 2, FAINT 2, DRIFT 1
  (people outside), FOLLOWING 13 (people moving before fajr), 102 match.
  Both ghosts objects, both zoned: Prompt Cafe Gate ch11 counts a chair
  inside the cafe through the gate's glass (0.25-0.62; 49 passes on 13
  Nov's night, 29 tonight) -- the next room; P3 Parking ch32 a potted
  plant at the left edge (0.26-0.36, 13/19/20 Nov). night_check: Room 6
  has a still box since 04:11 where a real person was at 03:50 -- left;
  Room 17's ch8 counts by day are people, its few night ones unclear --
  left. No unit is running at night where a camera can read it (no
  infrared 'on' frame yet). Basement ch23 still tilting: 13.5 px more
  since 22:33, ~41 px since 12:09 (ch21 still) -- on the team's list.
  Tests green, pushed 9f51b08, loop restarted 04:45 (one loop).
* 06:48 Round: field_audit 06:25 -- MISSED 0, GHOST 1, FAINT 6, PASSING 2,
  FOLLOWING 4, 110 match. The ghost, H Street, is people the check did not
  score (a man by the cars on ch6 at 06:29, one far down the street on
  ch7; the loop's boxes move every pass, 0.67-0.92) -- the page right.
  night_check at dawn: Admin Room's 1 is a person in the chair; 141 Room
  22's 1 a person at a laptop all night (0.82-0.88 from 00:03). Cyber
  Security Room counted its two empty chairs at 06:33 (0.52, 0.41) as the
  light came up, 0 again at 06:45 -- seats people use, so no zone; left
  (frames/Cyber_Security_Room_xvr3_ch02_boxes.jpg). Room 6's 04:11 box:
  set aside by drop_still. Basement ch23: 16.5 px more since 22:33, ~44 px
  since 12:09, slower (~1.3 px an hour). Nothing to change in rooms.yaml;
  tests green; no restart.
* 08:43 Round: field_audit 08:25 -- MISSED 0, GHOST 0, FAINT 2, PASSING 2,
  FOLLOWING 9 (people arriving), DRIFT 2 (outside), 108 match. Every
  calibrated block reads its units off on the 08:25 frames, view checks
  all passing in the morning light; nothing switched yet (opening 10:00).
  141 Room 11 ch9: a headset and cables on the desk at 0.31 (set aside by
  night; by day hit on 16-17 Nov, up to 0.70, none on 18-19) -- left.
  Nothing changed; tests green; no restart.
* 11:20 Round: field_audit 10:25 -- MISSED 1, GHOST 1, both people: Admin
  Room's the loop a pass behind (counted at 10:33, 0.78); Attendance
  Machine H's a man at the turnstile at 10:26 that the check did not
  score. FOLLOWING 18 (opening time). AC: Admin Room, 141 Finance, Room
  27 (both), Marketing M1 (on 10:06-10:19) and the Basement's two Haiers
  read on; M2 still shut at 10:19, Room 32 ch26 empty -- next round.
  Energy page (Shamroze): "Solar: before and after" -- 375 units a day
  on October's bill, 169 since 9 Nov, the first floor's 240 -> 208 as the
  control, ~156 a day off the grid; the date the panels went up is not on
  record (rooms.yaml `solar_since`). Charts: half the dates on a phone,
  scales under one fixed, July 2026's bill marked without sanctioned
  loads (the live meters table has none), two explaining charts folded
  under "More". No restart (dashboard only).
* 12:38 Round: field_audit 12:25 -- MISSED 0, GHOST 5, FAINT 3, PASSING
  3, FOLLOWING 16, DRIFT 9, 87 match. Zoned: 141 SoftFM Store ch1, stock
  on the floor at the bottom-left edge, counted day and night four days
  running (the zone takes 169 of five days' boxes; the people, 0.83-0.90,
  stay). Left for Shamroze: Old Finance Room ch7 counts the tall black
  chair in the middle at 0.79-0.82 (a seat -- no zone); RO Plant ch19 the
  chair and the standing fan by day (up to 0.92 some days -- somebody may
  sit there); HFM Workshop's bottom-left corner and After Entrance's lawn
  edge, few passes. Marketing M2 switched on 10:19-10:32 by a small white
  light: in an 11x9 box on >= 12.8, off <= 6.1 (19 Nov 16:00 sun) -- a gap
  under calibrate_room's 8, so it waits for this evening's switch-off.
  Tests green; loop restarted for the zone.
* 14:10 (Shamroze asked about the Mosque's AC): read right -- top unit
  02:09-02:25 with a man inside 02:17-02:25, off by 02:35; both units
  08:49-09:02 (a man in), and ~10:52-11:16 while it was cleaned, empty at
  11:05-11:09. The page's "first seen 01:20" and the fajr visits were the
  recorder's clock: on a Friday it reads "Fri" and in infrared its "ri"
  was boxed as a person. Zoned the clock's strip (takes those 5 boxes of
  852); loop restarted 14:15. Collages in frames/mosque_check/ (local).
* 14:35 Round: field_audit 14:25 -- MISSED 0, GHOST 1 (141 2nd-floor
  lobby: a man passed at 14:22, gone when the check looked -- the loop a
  pass behind), FAINT 4, PASSING 3, FOLLOWING 21, DRIFT 9, 85 match.
  Nothing to change.
* 16:35 Round: field_audit 16:25 -- MISSED 1 (H Stairs: a man on the
  stairs between two passes; the loop counted people there 22 times
  today), GHOST 0, FAINT 2, PASSING 4, FOLLOWING 17, DRIFT 6, 92 match;
  the 141 gym not opened (15:00-20:00). Calibrated Marketing's M2 by the
  small white light on its front, from its own midday switch with M1
  running (on 12:25, off 12:38 for Friday prayers, on 14:11): on 18.1,
  off 2.8; threshold 11, above the midpoint, because the afternoon sun
  washes the light out (on 8-10, off up to 8). Replayed over every kept
  frame: none running in an off period, 44 of 45 running read; one
  pre-move frame (18 Nov 13:25) passes the view check at 0.58. 23 units
  read on both campuses. Tests green; loop restarted for ac_units.yaml.
* 18:37 Round: field_audit 18:25 -- MISSED 0, GHOST 5, FAINT 3, PASSING
  2, FOLLOWING 12, DRIFT 12, 88 match; the gym not opened. Ablution Area
  and H First Floor Lobby: people coming and going (0.67-0.92, a new spot
  each pass). 141 Reception Roof: a man on the yellow chair the check did
  not score. 141-D Squat Wolf Room 2: the black chair on the right at
  0.26-0.33 -- a seat, left. 141 Lobby (2nd floor) ch3 counted people in
  the office through its glass wall, 12-49 passes a day -- the next room,
  zoned (takes 184 of five days' boxes; the corridor's people stay).
  Found: from 16:30 Marketing's M2 face washes out (mean ~205) and its
  block read "off" unseen. ac_detect now takes a unit's `bright_max`: over
  it the unit is unread, counted among the unseen -- never an off nobody
  saw. M2 at 185 (running by day 140-176). Tests green; loop restarted.
* 20:43 Round: field_audit 20:25 -- MISSED 0, GHOST 3, FAINT 2, PASSING
  1, FOLLOWING 20, DRIFT 2, 95 match. Cafe Stairs ch1: people in the cafe
  seen through the top of the doorway (14-27 passes a day, mostly the
  only one) and a wooden board in the bottom-right corner by evening --
  both zoned (198 of five days' boxes taken; the people on the stairs,
  0.69-0.91, stay). 141-D Squat Wolf Room 3: something on the floor at
  the bottom left, 0.32-0.37, after hours -- drop_still's to set aside;
  141 Lobby (1st floor) ch15: a small far figure, 5-14 a day up to 0.72
  -- left. AC: 140-H Reception empty from 20:11 with its split running --
  its louvre open (darkness 0.33, contrast 54; shut last night 0.50+/6-18):
  a real empty-and-cooled room, the reading right. Tests green; restart.
* 22:43 Round: field_audit 22:25 -- MISSED 0, GHOST 1, FAINT 4, PASSING
  2, FOLLOWING 10, DRIFT 3, 103 match. The ghost: 141 Outside (NVR 3)
  ch3's potted palm at the bottom-right edge, 0.25-0.47 every hour of
  five days (15-60 passes a day, nearly always the only one) -- zoned in
  its 352x288 frame (takes 151; the people walking there stay). The night
  check's other detections are what drop_still sets aside: the page
  disagreed nowhere else. AC: 140-H Reception ran empty 20:15-21:06 (then
  infrared, unknown); Marketing empty and cooled at 21:57; at 22:23 only
  the Basement and 141 Room 32 run, both with people in. Tests green.
* 00:43 Round: field_audit 00:25 -- MISSED 0, GHOST 0, FAINT 5, PASSING
  1, FOLLOWING 7, DRIFT 2, 108 match. The page agreed with the cameras,
  but it showed 3 people on the roof: Solar Array ch26 boxes the corner
  of the panels' frame, up in the air, every pass of every night for
  four nights (12-14 an hour, nearly always the only one; drop_still
  never caught it -- infrared flicker), and ch30 a tree on the skyline
  beyond the roof. Both zoned (465 and 90 boxes taken; the smaller
  skyline shapes left -- a person at the far edge is as small). Tests
  green; loop restarted.
* 02:43 Round: field_audit 02:25 -- MISSED 0, GHOST 1, FAINT 3,
  FOLLOWING 3, 116 match. The ghost, 141 Room 22: a man at his laptop at
  02:25, the check did not score him -- the page right. Creative Room:
  people working late at the desks. Left: Solar Array ch29, a narrow
  shape between the roof's columns at night only (5-8 passes a night,
  0.25-0.41) -- person-sized at that distance, so not certain; Gaming
  Area's tiny far shape, new since yesterday. Nothing changed; no restart.

## 23 Nov, evening

* The laptop slept 12:05-19:01 (Critical Battery) -- no passes or kept
  frames in between; and the loop was gone after its 20:02 pass (no
  room_loop process at 20:15; the charger came out at 20:06).
* 20:20 Shamroze: the 141-C Cafe's AC was running and the page said all
  off. Kept frames 19:04-20:09: towers 1-5 shut (flat faces; 4 and 5 open
  at 11:50 for comparison), tower 6 (ch 2) open in every frame -- but read
  off 19:17-19:44. Its box is at the tower's right edge, so half the ring
  darkness() measured against was the doorway behind: dark at nightfall
  (ring ~190 -> ~95, open read 0.71-0.76 against 0.60), bright by day (shut
  down to 0.62), lifted by a man standing beside it at 19:57. New
  `dark_ref` (a unit's own face to measure against): tower 6 on the white
  face left of its louvre -- every colour frame 21-23 Nov open 0.29-0.53,
  shut 0.67-1.04. Replayed: no running in a shut period. Tests green,
  pushed c510b4e, loop restarted 20:24 (one loop). The database had the
  cafe "off, 0 units" at 19:09, 19:27 and 19:40; the first pass after
  the restart wrote "on, 1 unit" at 20:29 -- with nobody in the cafe.
* Left uncommitted in rooms.yaml from 21 Nov 04:43: a Solar Array ch29
  zone (pipework, no unit). Committed on Shamroze's yes (20:35); the
  20:24 restart had already loaded it.
* 21:00 Progress (Shamroze; HR approved watching 4-5 employees): a
  password-protected "Progress" tab -- the project's five stages and a
  card per employee (time at their own desk from the seat notes: first
  in, last out, hours, breaks; never "productive"). Five employees in five
  late-staying 140-H departments, coded P1-P5; which is which lives only
  in progress.yaml on this laptop. Checked by eye on today's kept frames:
  94 of 97 readings agree. Needs PROGRESS_PASSWORD in .env to open.
  Found on the way: both Marketing cameras (ch 3, ch 13) were re-aimed
  between 12:05 and 19:01 today -- their AC calibrations need checking.
* 21:50 Progress, more (Shamroze: computer / phone / talking hours, where
  they go, a video, a real tracker). desk_activity.py reads each pass at
  the desk: computer, phone (a phone in their own box, also looked for at
  twice the size), talking (only somebody standing over the desk). Checked
  by eye on today's kept frames: 98 of 110 agree; phone the weakest. The
  loop now calls progress_track.observe after note_seats (guarded) and
  writes progress/<date>.csv and the desk's picture (local, 7 days);
  today was backfilled from frames/ac_keep. progress_video.py: a day per
  employee as a WebM, played in the tab. The tab: the day in focus (first
  in, last out, last seen, hours by activity, coloured), a Gantt of the
  stages, what it needs next. Following them to other cameras is OFF:
  shirt colour matched strangers better than an employee's own second
  camera -- needs a re-identification model (a download) first.
  test_room_loop and test_integration were writing their stand-in pass
  into the real progress file (21:47:59, 21:54:11): redirected, the rows
  removed. All 21 test files green; loop restarted 21:47 (one loop).
* 22:40 Re-ID (Shamroze OK'd the downloads): OSNet-AIN from torchreid's
  model zoo (MIT code, MSMT17 weights, models/, weights_only) and
  yolov8s-pose.pt (downloaded, not used yet -- too few phone moments
  today to show it helps). On today's kept frames: an employee's second
  camera 0.63-0.77 (colour had given 0.28-0.43); strangers over 0.70
  mostly people at their own regular desks -- filtered out -- but one
  still at 0.80. So sightings are "possible" until confirmed on the tab;
  only confirmed places count. Today backfilled: 19 sightings, 6 left to
  check after the day's filters (none confirmed -- the clearest, one at
  the cafe, still not certain side by side). The review button checked
  in the browser and its test row removed. Mid-way a failed splice
  emptied progress_track.py on disk; restored from git before anything
  imported it. Pushed 985a98f; loop restarted 22:34, first pass 254 s.

* 23:10-23:50 (Shamroze: HR's permission for faces; "camera follow
  kare, pura 3D banao"): faces.py (YuNet + SFace) learns the five at
  their own desks -- on 23 Nov's kept frames 3-6 desk faces each, and no
  face anywhere else reached 0.55, so no face sighting yet (none false
  either). building.yaml: 140-H as 61 places on four floors with their
  ways; progress_follow.py: desk cameras every minute, and round an
  employee who has left (two empty looks) every 30 s for 15 min; the
  Progress tab's 3D building with each one now and the day's way.
  Pushed 8a92733. Shamroze ran sql/11 and set PROGRESS_PASSWORD; the
  first send failed "permission denied" (the upsert read EXCLUDED.payload,
  which needs SELECT on payload) -- fixed by sending the payload twice, no
  grant changed; sent at 23:42, the hosted tab has its numbers. Also: a
  desk stretch beginning after 22:00 no longer counts (P5's empty chair
  + a cleaner, 23:05-23:11, seen by eye), and "The usual week" (7-day
  averages). Pushed a2560f9; loop restarted 23:47. The Mosque and 141-C
  Cafe room pages open without an error here; the error Shamroze saw is
  not reproduced -- ask him for its picture.
* 23:50-00:05 (Shamroze, from home: "productivity aur behtar, khoobsurat;
  GTA jaisa 3D twin; P1 ke aage poori line; kal, parson, 7 din"): each
  card now lists the day stretch by stretch (desk with computer / phone /
  talking minutes, away with where, "not watched" for holes); a day
  picker (laptop: any day of seat notes; hosted: any day sent -- the loop
  now sends one earlier day with each send); "The usual week" (7-day
  averages); a "3D" tab first in 140-H's row (twin_view.py, three.js:
  floors, glass rooms, people and ACs live, red when an AC runs with
  nobody in) and the same twin with the five on the Progress tab. Pushed
  f000e33 and 21c44c9; loop restarted 23:53. Not photo-real: it is
  building.yaml's sketch -- the fire-exit plans would give it true sizes.

## 24 Nov, night

* 00:47 round: 3 GHOST, 113 match, no MISSED. 141 First Aid: a man at
  00:45 (0.87, by the door), gone by the check -- the loop a pass behind.
  H Ground Floor Lobby: one 0.47 box at xvr3 ch10's right edge (the
  vending machine), once; by day people pass there (0.92), so no zone.
  Outside H: nvr1 ch31's far gate (68,51), small 10x24 boxes most nights
  -- looks like the guard sitting by the gate (ghost_Outside_H_ch31_nvr1_
  0047.jpg), outdoors, no unit: left. Nothing changed; no restart. Loop
  alive (00:46 pass), desk rows each pass; the hosted Progress tab now
  has every working day 12-24 Nov.
* 02:47 round: 1 GHOST, 1 DRIFT (140-H Entry Area 5 vs 1 -- people
  leaving the gate), no MISSED. The ghost, 141-D Squat Wolf Room 3: a
  small dark shape on ch7's top-left edge, above the desks, 0.26-0.45 in
  9-13 passes a night since 20 Nov -- zoned [0,12,44,96] (its boxes wholly
  inside; a person at the door or a desk still counted, checked). Tests
  green; pushed 602e04f; loop restarted 03:06.
* 04:47 round: 5 GHOST, no MISSED; nothing changed. 141 Room 25: the
  white chair at the left desk reads as a person every pass tonight
  (0.32-0.86, 27 passes) -- a seat (120+ real sittings a day there), so
  no zone; the movement check is not setting it aside, its box swapping
  between two shapes -- for Shamroze
  (ghost_141_Room_25__2nd_floor__ch08_cd_xvr1_0447.jpg). Marketing ch3
  (1720,573): a chair new tonight from 04:28 -- the movement check's in
  40 min. Squat Wolf Room 1 ch5: a seat (sat at by day). H Street, 141-C
  Outside Area: far shapes on public streets, no unit -- left. Loop alive
  (04:43 pass), desk rows each pass.
* 06:47 round: 8 GHOST, no MISSED -- dawn: each a single box at 06:43-
  06:47 scoring 0.61-0.93 (Admin Room, UPS Room, Entry H, P1 Parking,
  AutoOS, Room 17, 141 Reception Roof: cleaners and guards moving, the
  loop a pass behind); RO Street's far shape 0.26-0.34, outdoors. Nothing
  changed. The 02:47 zone holds: 141-D Squat Wolf Room 3 empty every pass
  since 03:05 (it flipped 1/0 all night before), unknown only twice, for
  one pass each, while the audit had its recorder busy.
* 08:47 round (morning): 5 GHOST, no MISSED -- people arriving (0.76-
  0.90 at Reception, Attendance, Room 18, 141 Room 24), the loop a pass
  behind; nothing to change there. Morning AC: 141-C Cafe tower 4 read
  running 02:45-07:52 with nothing switched -- the cafe's light changed
  at 02:07 -- now read against its own face (dark_ref, as tower 6): that
  night shut 0.81-0.94, running by day 0.36-0.42; pushed ce601e7, loop
  restarted 09:05. Tower 6 read running all night (0.30-0.52, the night
  before shut 0.70): looks real -- left on. Progress: cases for the boss
  on the tab; the tracker brought up to date (73%).

## 24 Nov, day

* Campus faces (HR's approval, staff told): the members directory as a
  local roster (478, no Gadits), 447 photos, 446 face numbers
  (staff_faces.py); seat faces kept per regular seat each pass and
  matched hourly (seat_faces.py) -- P3's seat matches its photo (0.53 by
  0.12), the seats seen from above stay unnamed; a Yes/No per named seat
  on the Progress tab. Every desk (167, 13 rooms) day by day back to 12
  Nov, with focus, core hours, late starts, after hours and a heatmap
  (desk_seats, desks_data, desk_watch). The turnstile (Entry H, main
  stream) watched live -- faces on the way out; frontal only (profiles
  matched nobody); names at 0.50 by 0.10 after two playback names did
  not plainly match by eye. The recorder's playback works (read only);
  entrance_backfill.py reads 19, 20, 23, 24 Nov's lunch and evening
  tonight, and gate_match.py gives a desk to a person only after votes
  over days. A test had written 1,289 fake rows into the day's desk file
  -- removed, tests now write to temporary folders. Pose + screen left
  for a validation set first. Pushed up to 505597f.
* 10:47 round (day): 2 GHOST, 6 DRIFT (crowds -- both say occupied), no
  MISSED. 141 Data Centre ch11: the server cabinet's left edge, 0.25-0.36
  now and then -- but technicians stand there (0.79-0.85 on 15 and 22
  Nov), so no zone; for Shamroze (ghost_141_Data_Centre_ch11_cd_nvr1_
  1047.jpg). Gaming Area: people passing. Nothing changed. Loop restarted
  10:58 for the desk reading's pose and screen (98221aa) -- a hand held to
  the head is a call, no screen in sight is "desk", not "computer".
* 11:20-12:00: checked the desk reading by eye on 72 hourly desk
  pictures: presence at the campus's desks ~80% (the five 97%); "talking"
  had called seated neighbours visitors -- now one person one desk and a
  visitor must stand; the hourly pictures carry a ring on the true seat
  (32 of 72 had it off-centre). CCTV galleries (P3 10, P5 35 faces) feed
  the gate and sightings off the seat. The hosted page gets every desk
  room by room (numbers only). Pushed up to this commit; loop restarted.
* 12:00-12:35 (Shamroze at the laptop): the Progress tab took so long
  that "Name the desks" never showed (rooms.yaml read once a desk) --
  fixed (eba8939). The hosted page now gets the named employees' name,
  ID and directory-photo icon (cloud_names: true, 34a410e). "Name the
  desks" is one desk at a time with the chosen person's directory photo
  beside it, saving only on Save; new hourly desk pictures box the sitter
  (55bbaf5). A CSS "50%" (unescaped in a %-formatted string) broke the
  Progress tab for a minute; the old grid then blanked his first three
  names. Loop restarted 12:29:56. Session handed over here -- what is
  open is in CLAUDE.md's Handoff.
* 14:36, 24 Nov Round: field_audit 14:25 -- MISSED 0, GHOST 1, FAINT 3,
  PASSING 2, FOLLOWING 13, DRIFT 6, 98 match. The ghost, 141 Room 11: a
  man at the left desk and another at the bottom, the check scored
  neither -- the page right. Nothing changed. Earlier today in this
  session: the loop had stopped at 12:34 with the old session and was
  restarted detached (12:49); P2's two receptionist sightings set to no;
  Sightings to check one to a line; the reception desk's sitter left out
  of re-ID; the Progress scoreboard (gate leavings, late, longest
  sitting, breaks of 10+ minutes); the fortnight resent when
  progress.yaml changes.
* 16:36, 24 Nov Round: field_audit 16:25 -- MISSED 0, GHOST 4, FAINT 1,
  PASSING 5, FOLLOWING 13, DRIFT 13, 86 match; the 141 gym not opened.
  The ghosts (140-H Reception, 141 Admin Room, 141 Finance Lobby, Admin
  Room) are people coming and going, 0.71-0.93 at a new spot each pass --
  the check a pass behind. Nothing changed.
* 18:15, 24 Nov Desks: HR Room's keep seat (dvr2.2-2) taken out -- the
  17:56 frame showed it is a person in the next room beyond the glass;
  the HR desk sought is the front laptop desk (2-1). Found why: desk
  codes were renumbered busiest-first each day and at every restart (126
  of 170 moved since 23 Nov). Codes are now kept by place
  (progress/desk_codes.json); the 921 older desk pictures moved to
  frames/desks_before_codes/; the three named desks re-checked by place.
* 18:55, 24 Nov Progress: away time now says where -- the campus
  cameras' faces (0.20+ clear) and the gate's exits: cafe, meetings,
  outside, out of the building, not seen; "Gone home" after five through
  the gate, "Probably gone home" after 30 min seen nowhere. Names for
  desks are now suggested camera against camera (name_suggest.py): 3
  sheets sent for a yes/no; the receptionist's (already known) held back.
* 19:02, 24 Nov Round: field_audit 18:50 -- MISSED 0, GHOST 0; FOLLOWING,
  DRIFT and one FAINT (Prompt Cafe Gate, 0.49) only; the 141 gym not
  opened (private hours). Nothing changed. Seat faces matched over 23-24
  Nov: 2 of 196 seats named by directory photo (a Room 17 desk already
  known, and the Basement desk the gate's suggestion S4 named the same
  person) -- for Shamroze to confirm on the tab.
* 19:58, 24 Nov Names and faces: S1, S3, S4 confirmed ("sahi hai") --
  three Basement desks named and added as Progress cards P10-P12 (days
  from 19 Nov, when ch 24/25 were last re-aimed); P9's days from 19 Nov
  too. face_sweep: the cafe/commons/smoking/parking/prayer/entry cameras
  (640x360 in the pass) read three a minute at full size for cctv_faces;
  the gate's sure faces join known people's galleries. Gate recording of
  23 Nov being read (entrance_backfill) for more names in the morning.
* 20:55, 24 Nov Every employee: each of 140-H's desks has a report card on
  the laptop (152 not named yet), and a desk named on the tab joins the
  board by itself. For the desks seen from above, the same day's clothes:
  the gate keeps a named passer's clothes, every desk its sitter's look
  every 15 min; clothes_match.py pairs them and is scored on the known
  desks at 14:23 and 18:53 on 25 Nov before anything is suggested.
* 21:58, 24 Nov Round: field_audit 20:55 -- MISSED 0, GHOST 0; DRIFT and
  FAINT only. The night check at 21:20 counted 147 people, but the building
  was still in use (verify agreed with the page), so none taken as ghosts.
  One zone (Room on cd ch 20, fan and bags) reaches 9 px past its 704x576
  frame -- harmless, left. Gate recording of 23 Nov read: 1,284 passages,
  44 people named; 19-20 Nov at 22:37 (never 24 Nov, watched live).
* 22:55, 24 Nov Round: field_audit 22:25 -- MISSED 0, GHOST 2. Attendance
  Machine H: a person seated by the turnstile at 22:48 (a guard), real;
  141-D MR01: nobody at 22:51 and the page not saying otherwise for long --
  people leaving, the loop a pass behind. Nothing changed. Gate recording
  of 19-20 Nov being read since 22:42 (gate_match after it).
* 01:20, 25 Nov Far desks and old recordings: zoom regions (Basement ch
  23/25 far rows, office hours only) in the loop and the audit tools; a
  desk seen by two cameras (also:); replay_day.py reads the recorders'
  recordings into seats/replay/ (a Basement window desk's 24 Nov: 44 min
  from the loop's notes, 3h15m with both cameras replayed); the report
  card's desk score. 23 Nov's gap (laptop asleep 12:05-19:01) being
  replayed for every office camera.
* 07:50, 25 Nov Password doors (dashboard, Progress) are one card with a
  real Enter / Unlock button; Enter still works. The Basement is presence
  only (Shamroze): desk, Basement off the desk, cafe, smoking, out of the
  building -- no computer / phone / talking read or shown, follow mode
  only round their room, the cafe and smoking. P13's main camera is ch25
  (face-on). 23 Nov replayed, 10:00-21:00, 2,288 camera-moments: desk
  minutes loop-only -> with replay, P1 178->522, P2 180->349, P3
  132->307, P4 80->370, P5 110->440, P6 204->409, P7 86->161, P10 5->244,
  P11 66->116, P12 53->227, P13 75->110; P8 unchanged (36), P9 none either
  way. Gate recording of 19-20 Nov read (5,853 passages); gate_match run:
  no desk reached its two clear votes yet. Loop restarted 07:49.
* 08:10, 25 Nov Every tab previewed (Overview, Who comes when, Rooms,
  Desks, Empty time, Energy, Savings): no error on any. Fixed: the
  sidebar's sections sat centred (Streamlit 1.65), four tiles broke 3+1,
  five 4+1; "The last full day" said Mon 23 over a list saying the same
  stretch was Tuesday -- now day_series' day. Energy page in the usual
  order (bill and forecast, last day, every day, solar, months; the
  reading-to-reading pace under More). New: an AC report card, one room
  at a time, against its usual day.
* 08:20, 25 Nov AutoOS's split calibrated from the kept frames (ch 10, its
  louvre's darkness; replayed over 236 frames, no running in a shut one;
  the view check refuses the two frames the camera looked elsewhere and
  the dark room at night). 140-H: 13 of 58 units read. The Basement's
  others still wait for ch 23's mount. Naming pictures made for ten rooms
  from 24 Nov's recording (81 desks), for Shamroze one room at a time.
* 08:30, 25 Nov Shamroze: the 141-C cafe's AC showed on at 01:30 while
  the boys said off. Tower 6 (ch 2) had read running round the clock --
  its box had drifted onto the tower's edge and the panel behind. New box,
  dark AND contrasty; replay clean (docs/ac_camera_audit.md). And P13
  twice on the hosted Progress page: a desk row sent before she was P13
  stayed in progress_days (the laptop may not delete); the page now leaves
  out rows the last send did not carry, and shows one employee once.
* 08:50, 25 Nov Round: field_audit 08:30 -- MISSED 0, GHOST 0; FAINT 3
  (141 Room 29, Gaming Area, Solar Array, all under 0.50), DRIFT 1 (H
  Street). The out-of-hours check: 141 Reception Meeting Room, empty,
  counted a person beyond the glass at the reception's far side on both
  cameras (ch 9 0.64, ch 10 0.41) -- ignore boxes there, not on any seat
  of the room. Loop restarted for rooms.yaml.
* 10:40, 25 Nov Round: field_audit 10:25 -- MISSED 0, GHOST 5 (141 Lobby
  1st floor, 141 Meeting Room Lobby, 141 Room 11, 141-C Room 3, Ablution
  Area), each in this audit only, none in the five before; 141-C Room 3
  (the store room, "2 people") had 0 detections on a fresh look -- people
  who had left, the loop a pass behind, not an object. Nothing changed.
  Desks named this morning by face (desk, gate, directory, confirmed by
  Shamroze one by one): now 15 named desks, 21 on the board.
* 12:40, 25 Nov Round: field_audit 12:25 -- MISSED 0, GHOST 4 (140-H After
  Entrance, 141-D MR02, H Backside Street, H Smoking Area), each a first
  in the last six audits and three of them places people pass through:
  the loop a pass behind. FAINT 2, DRIFT 9 (lunch hour). Nothing changed.
* 14:00, 25 Nov Desks named: HR's attendance export (people/attendance/,
  never git) -- a desk filled after a person's IN punches and emptied
  before their OUT punches, day after day, far above chance; on the desks
  already known 7 of 9 right, every pair with a face match confirmed. 42
  desks named now (22 one by one, 20 from the machines checked by
  Shamroze in one review PDF, "sab sahi"); the Progress board 15 -> 48
  people. Three machine pairs dropped unseen (a janitor, a gatekeeper, a
  code not in the directory). The machines' in/out and outings are on
  every card.
* 14:30, 25 Nov desk_match.py checks every named desk against the machines
  every night from 23:30 (29 of 46 verified; one machine-named desk taken
  back at 9%). "Attendance, 140-H" on Progress (laptop): every employee's
  usual and each day's list. Laptop dashboard restarted on the new code.
* 14:40, 25 Nov Round: field_audit 14:25 -- MISSED 3, GHOST 5, each a
  first in six audits. The three MISSED rooms (141 MR 01, 141 Lobby ground
  floor, Entry H) on their own with verify_live: MATCH, PASSING, MATCH --
  the loop a pass behind. Nothing changed.
* 15:20, 25 Nov Attendance for every employee on the hosted page too
  (cloud_names; names and numbers, never a picture), with an attendance
  score from the machines alone (building 50%, at their own usual hour
  30%, days in 20%). Desk scores stay for desks a camera sees: on 24 Nov
  136 camera desks had somebody an hour or more, 55 three hours or more;
  48 people on the board now. The door camera (nvr1 ch17) at OUT punches:
  a face in 23 of 40, the punching employee the directory's top match in
  8 (one supervisor six times) -- the gatekeeper's face is the clearest at
  the door; identity comes from the machine log anyway, the hard part is
  the desk.
* 16:15, 25 Nov Round 2 of desk naming: 15 desks by punch timing in one
  review PDF; Shamroze named 9, refused 2, left 4 for a clearer picture.
  Hosted page 47 -> 56 people. Measured first on the ~46 desks whose
  sitter is certain: the rule (z 4.5+, 6+ hits, desk time 85%+ while
  inside) is 22 right, 5 wrong -- so every machine-only name still goes
  through a review. Set aside: clothes from the gate against the desk
  (own desk first for 3 of 17) and the January seating plan (17 of 44
  sitters in their listed room). desk_match now never pairs a refused
  pair again, nor a desk whose best person already has a desk (2dcbd38).
  One seat registered twice on xvr3 ch11 (14 px apart) takes its twin's
  name.
* 19:40, 25 Nov Round: field_audit 19:29 -- GHOST 4 (140-H Lobby Area,
  Gaming Area, Pantry, Smoking Area Street) and MISSED 1 (Mosque). Every
  picture is an empty passing-through space, or somebody who had just
  walked in: the loop a pass behind (the audit itself slowed the passes).
  Nothing changed. Clothes check 25 Nov: 5 pairs, none on a known desk,
  so nothing sent; the gate's body pictures show the clothes, shoulders
  to knees, cut only for people right at the camera.
* 21:46, 25 Nov: the camera network was back by 21:05 (passes every
  ~6.5 min), but the in-process loop stopped at 21:34 with no error when
  the old Claude session closed -- what a session starts dies with it,
  the laptop dashboard too. Both restarted through WMI (Win32_Process
  Create), outside the session: restart_loop.bat --evidence (the normal
  start, quiet_start child and all) gave its first pass at 21:45:35, six
  minutes after start; the dashboard is on 8501. All 21 tests green.
* 22:47, 25 Nov round: field_audit -- no MISSED, no GHOST (103 MATCH, 17
  FOLLOWING), 198 cameras answered. Night check at 22:57: 94 counted,
  most in 141's late rooms (Learning Center, 2nd floor, cafe) -- people.
  By eye: Marketing ch3's 0.41 is the bottom-left corner under the
  "Channel3" label (Marketing_dvr2_ch03_boxes.jpg) -- new tonight, just
  over the 0.40 night bar; the movement check takes it in 40 min. Zone it
  only if it comes back. Room 17 ch3 / Room 18 ch13: empty chairs, seats
  (Room 18 had a laptop open and lit). Nothing changed. The recorders'
  clocks read ~2.5 min behind the laptop's -- the laptop is the one off.
* 02:42, 26 Nov round (02:17's fell inside the usage limit): GHOST 2 --
  Entry H (nobody at 02:45; the night guards pass, the loop a pass
  behind) and Outside H (a public street, no unit) -- left, as before.
  No MISSED; 19 night detections. Nothing changed. Four background
  workers this night: recordings and faces (gate backfill running),
  where-the-day-went places, the AC audit, and a research one (done).
* 07:58, 26 Nov: the workers' results merged and pushed (fb60e14): AC --
  141-C cafe towers 3/6 read heads in front as running, Reception a dawn
  shadow, Marketing's Kenwood and M1 missed under bright lights, the
  Learning Center tower and Reception unread at night/evening; fixed in
  ac_units.yaml/ac_detect and replayed over every kept frame (ghosts
  gone, no running frame lost). places_day on the board; gate faces
  nightly; one desk auto-named, 14 in a review PDF. Loop restarted 07:57.
  The usage limit stopped the work 03:15-07:30.
* 08:56, 26 Nov round: skipped on purpose -- office hours, and the faces
  worker's playback (gate-to-seat follow) holds up to 3 recorder streams;
  a full audit's 86 main streams on top is too much for the recorders.
  Loop alive (08:55 pass). Hosted Progress's TypeError fixed (eb7c332).
* 12:41, 26 Nov: the usage limit stopped everything ~09:00-12:30; the
  queued rounds were not run in office hours (the follow worker's
  playback comes first). Loop alive (12:39 pass).
* 13:40, 26 Nov: every page walked at phone width (both campuses) and on
  the laptop. Energy: Wednesday's solar (210, typed at 6 pm) sat on
  Tuesday -- evening figures are now that day's; "Solar: before and
  after" stacked its letters one per line on a phone (a span-3 rule in a
  2-column grid). Who comes when: the upper-bound tile said "peak tariff"
  on the whole day. Savings: a chart label ran over the next bar. Report
  card: opened on the HR export's half day; now the last whole day.
  Laptop Progress took 60-80 s every 5 min: it now takes the loop's own
  board (progress/board_latest.pkl). cctv_faces looks at people sitting
  in the cafe/smoking/meeting rooms too (was: skipped as "regular
  seats"). Loop restarted for the last two.
* 17:42, 26 Nov: back after the usage limit (~13:45-17:30). One loop
  (since 13:35), last pass 17:39; its board file is written every 5 min
  (17:40). The queued audit rounds were not run: office hours, the 141
  gym is private until 20:00, and the follow worker's playback resumed --
  the full audit waits for the first round after 20:00.
* 04:12, 27 Nov round (the usage limit took the evening): 108 MATCH, 0
  MISSED, 5 GHOST -- all outdoor/lobby rooms with no unit (141 Outside
  NVR 3, H Backside, H First Floor Lobby, H Outside Area, P1 Parking);
  nothing clearly an object in the pictures (frames/verify/ghost_*_0412),
  so no ignore box -- for Shamroze. Progress for 141-C/D pushed (6339419);
  loop restarted 04:36 so it sends 141's rows to the hosted page.
* 07:05, 27 Nov round: skipped on purpose -- two playback replays (141 faces of 26 Nov, 140-H faces of 20-21 Nov) hold 3 recorder streams; the audit's 86 main streams on top is too much (04:12 round stands). One loop (06:54), last pass 06:58.
* 08:47, 27 Nov round: skipped -- office hours begin and the 140-H faces replay holds a stream; 04:12's audit stands. One loop, last pass 08:44.
* 10:45, 27 Nov round: skipped -- office hours and the 141 faces replay (24-25 Nov) holds 2 streams. Since 08:47: 141 faces of 26 Nov and 140-H faces of 20-21 Nov done; 6 desks named at 141 (2 sure, 4 by Shamroze's review); the daily attendance report imported (26 Nov 10:28 to 27 Nov 10:27, attendance_import.py).
* 20:52, 27 Nov round: skipped -- the 141 AdaFace faces replay (24 Nov, ~3 h left) and the 141 gate backfill hold the cd_ recorders' streams, and the loop's pass is already ~10 min with them; 04:12's audit stands, next round 23:17. One loop (since 20:20), last pass 20:45 (609 s).
  Since 10:45: faces moved to AdaFace IR-101 + InsightFace SCRFD on OpenVINO (seat faces, desk pictures, and since 20:20 sightings away from desks on every camera); a slowdown at ~17:00 (AdaFace had set torch to 2 threads in the loop) fixed; desks by camera 140-H 65 -> 76, 141-C/D 14 -> 30; a star on fully measured report cards (64 + 26); the gate keeps every passer's clothes; boss report and update PDFs sent to Shamroze.
* 01:03, 28 Nov round: audit ran (17 min; the 00:45 try stopped on a check mark printed into a cp1252 log file -- field_audit now replaces such a character). MISSED 0, GHOST 3, all for Shamroze, none clearly an object: 141-D MR01 (frames/verify/ghost_141_D_MR01__2nd_floor__ch15_cd_nvr2_0104.jpg: the room empty, people in the next room seen through its glass near the table's far chair -- an ignore box there could hide a sitter), Attendance Machine H (ghost_Attendance_Machine_H_ch17_nvr1_0104.jpg: an empty turnstile, likely the loop a pass behind), Pantry (ghost_Pantry_ch16/17/18_nvr4_0104.jpg: nobody; maybe the black appliance). rooms.yaml unchanged.
  Since 20:52: Management Preview (first tab, both campuses, Progress password, dark, 3D twin) pushed c658af2 + d91aac4; places worker pushed eafa42c; AdaFace kept after the recognizer bench (69.4% vs ArcFace R100 65.6%). Desk camera 140-H 79/125, 141-C/D 36/174; stars 70 + 32.
* 06:12, 28 Nov round: MISSED 1, GHOST 6, rooms.yaml unchanged. Entries/gates (140-H Entry Area, Entry H, Attendance Machine H, Prompt Cafe Gate: ghost_*_0613.jpg) -- people passing at 6 am, the loop a pass behind. 141-C Cafe MISSED (missed_141_C_Cafe_ch02_cd_nvr1_0613.jpg): a person really at the back table, likely sat down after the loop's pass. For Shamroze: 141 Room 26 cd_xvr1 ch10 sent a BLACK frame at 06:13 (ghost_141_Room_26__2nd_floor__ch10_cd_xvr1_0613.jpg) -- the camera to check; 141 Assembly Meeting Room (ghost_141_Assembly_Meeting_Room_ch01_cd_nvr2_0613.jpg): white chairs in infrared, seats people use, so no ignore box -- a conf_after_hours of its own if it repeats.
  Since 01:03: the Experiment Lab on the Management Preview (pushed ae3c94f); the places worker pushed c1680d1.
* 09:07, 28 Nov round (Saturday): MISSED 2, GHOST 7. Fixed: UPS Room (ghost_UPS_Room_ch05_dvr2_0907.jpg) -- an orange plastic chair stored with a balloon in the bottom corner, 0.47-0.48 every pass; an ignore box (check_room: 0 counted). Loop restarted 09:36 (one loop). Left: the 141 Outside NVR 3/4 and 141-D Street (outdoors, people passing); 141 Assembly Meeting Room again (ghost_*_ch01/ch04_cd_nvr2_0907.jpg; check_room at 09:28 found 0 detections, so the loop a pass behind, no change); 141-D Squat Wolf Room 3 (ghost_141_D_Squat_Wolf_Room_3_ch07_cd_nvr3_0907.jpg: chairs/monitor at 0.26-0.30 in a dim empty office -- seats, so no box; a room conf if it repeats); 141 Room 6 (nobody visible); 141 Finance Room MISSED (missed_141_Finance_Room_ch07_cd_nvr1_0907.jpg: a person really at the desk at 09:05, likely just in).
  Also pushed 15eab13 -- its message is a stale one from 27 Nov by mistake; it holds: the star now takes the desk share (30%) and a new "placed by a camera" share (half) of the MACHINES' time in the building, not of the camera's own first-to-last sighting (stars 70 -> 38 at 140-H, 32 -> 11 at 141-C/D), and the UPS Room box. Attendance imported (27 Nov 09:06 to 28 Nov 09:05); desk_match: 0 new, 0 taken back; desk camera 140-H 79/125, 141-C/D 36/175.
* 10:47, 28 Nov round: MISSED 0, GHOST 4, DRIFT 1 (H Street), rooms.yaml unchanged. 141 Room 3 (ghost_141_Room_3__ground_floor__ch03_cd_xvr3_1047.jpg): a man really sits there bent over -- the page right, the verifier missed him. Lobby 1, Basement (ch21/23/24/25) and Solar Array (ch26/29-32): nobody in frame, no object scoring -- the loop a pass behind (somebody passing); left. 
  Also pushed e098296 (ChatGPT's master brief, picked by Shamroze): the pages say "Presence", not "Productivity"; the star reads "fully observed"; each report card shows coverage as minutes observed of the machines' minutes, the rest neutral. twin_scans/ (phone scans for the real 3D twin) git-ignored.
* 12:47, 28 Nov round: MISSED 0, GHOST 4. Fixed: Solar Array ch32 (ghost_Solar_Array_ch2x/ch3x_nvr4_1247.jpg, also at 10:47) -- a blue tarp on the ledge by the water tanks, 0.54 every pass; an ignore box (check_room: 0); loop restarted 13:10, one loop. Left: 141-D MR01 again (ghost_141_D_MR01__2nd_floor__ch15_cd_nvr2_1247.jpg: the empty room, the next room through its glass -- for Shamroze, as at 01:03), 141 MR 02 (ghost_141_MR_02__1st_floor__ch22_cd_nvr1_1247.jpg: empty, white chairs, no score shown) and Creative Room (ghost_Creative_Room_ch04_dvr2_1247.jpg: dim, empty) -- once each, no box.
* 14:47, 28 Nov round: skipped on purpose -- places_replay of 27 Nov (both campuses, ~4 h) holds 2 recorder streams and the audit's 86 main streams on top is too much; 12:47's audit stands. One loop (restarted 14:39 for e2ed614: face_sweep ordered by the replays' sightings per look), last pass 14:44.
* 16:47, 28 Nov round: skipped again -- the 27 Nov places replay still holds 2 streams (at 27 Nov 13:50 of 21:00), and the 141 gym is private until 20:00; 12:47's audit stands. One loop, last pass 16:43. Since 14:47: the hosted One room page's ValueError (NaN people-per-unit, from the Management Preview's Inspect evidence) fixed, 8b92de4.
* 18:51, 28 Nov round: skipped -- the 27 Nov places replay still holds 2 streams (at 27 Nov 17:40), the 141 gym private until 20:00; 12:47's audit stands. One loop, last pass 18:44. Since 16:47: the front door's campus cards say the staff in by the attendance machines, workforce apart and by department (45921ba, hosted fix 839aef8); attendance imported to 28 Nov 18:33.
* 20:47, 28 Nov round: the 141 replay paused for it (it runs at real speed, would hold streams till ~08:00; resumed after from its done-marks). MISSED 0, GHOST 3. Fixed: 141-D MR01 (ghost_141_D_MR01__2nd_floor__ch15_cd_nvr2_2048.jpg, third time today) -- the next office's people through the glass wall right of the old box; a second ignore box [535,0,640,160], clear of the room's chairs (a6bf475). Left: 141 Outside NVR 4 (outdoors), Attendance Machine H (turnstile, a pass behind). Loop restarted 21:09 (also for 854e325: a person's best AdaFace reference counts); people/ada_refs.npz rewritten with 80 named desks' camera faces as second references (single desk looks named 10% -> 37% at the bar, ~92% precision).
* 22:47, 28 Nov round (the 141 replay paused for it, then resumed outside the session): MISSED 0, GHOST 6, rooms.yaml unchanged. 140-H Lobby Area (ghost_140_H_Lobby_Area_ch04_xvr3_2247.jpg): somebody really walking at the top in infrared -- the page right. Pantry (ghost_Pantry_ch16-18_nvr4_2247.jpg, also at 01:03): nobody, and check_room found 0 detections at 23:05 -- a pass behind, no box. 141 Reception Meeting Room (ch09/ch10): the receptionist is inside the existing ignore box; the room empty -- a pass behind. 141 Ablution, H Backside Street, P1 Parking: outdoors/passing.
* 00:47, 29 Nov round (141 replay paused, then resumed): MISSED 0, GHOST 6. Fixed: Pantry ch17 (ghost_Pantry_ch17_nvr4_0047.jpg, third time) -- the counter's things at [428,227,527,297] 0.27, just outside the old mugs box; box widened over the counter top only (59ea609, check_room 0). Loop restarted. Left: Gaming Area ch8 (a 0.25 box at the right edge over a seat -- once, no box), Inverter Room, 141-D Squat Wolf Room 1, 141-D Street, 141 Gym (00:47, outside its private hours) -- nobody in frame, a pass behind.
* 02:47, 29 Nov round (141 replay paused, then resumed): MISSED 0, GHOST 2. Fixed: 140-H Lobby Area (ghost_140_H_Lobby_Area_ch04_xvr3_0247.jpg) -- the coffee table's right corner in infrared at 0.30; a small ignore box on the table edge (f19d577, check_room 0 counted). Loop restarted. Left: 141 Reception Meeting Room (again; check_room 0 detections at 03:05 -- a pass behind).
* 04:47, 29 Nov round: MISSED 0, GHOST 2, rooms.yaml unchanged -- 141-D Outside Area (ghost_141_D_Outside_Area_ch03/05/06_0447.jpg) and H Basement Parking (ghost_H_Basement_Parking_ch10/13_nvr1_0447.jpg): outdoors, guards and cars passing, once each. The 27 Nov places replay finished (771 sightings: 140-H 491, 141-C/D 280).
* 06:47, 29 Nov round: MISSED 0, GHOST 4, rooms.yaml unchanged. For Shamroze: 141 Room 6 (ghost_141_Room_6__ground_floor__ch06_cd_xvr3_0647.jpg, also 28 Nov 09:07) -- two empty office chairs at a desk read at 0.48-0.53 in infrared; seats people use, so no ignore box -- a conf_after_hours of its own if it keeps coming. Creative Room (again; check_room 0 at 07:05 -- a pass behind), 140-H Entry Area (morning passers), 141-D Outside Area (outdoors).
* 13:40, 30 Nov (Monday, new session): one loop, 25 tests green; the six schedules recreated. Live sightings by 13:00: 102 (26-27 Nov: 63-74 the whole day). Face funnel to 13:00: nvr1 1039 of 1339 "too small" -- mostly the pass's own 640x360 looks; the sweep already reads those cameras at full size, but its round was 109 reads (36 min) and 53 of them went on streets, parking, genset, solar (kind "outside", no replay yield), which named 5 of the day's 114. face_sweep: such a camera is now read one round in THIN=3, a third of them each 30 min; round 74 reads (~25 min), the cafe/meeting/entry cameras about 1.5x as often; no bar changed. Baseline (places_day): a place seen by a camera 6.8% of time away on 26 Nov, 8.7% on 27 Nov (both with replays), 15.6% today to 13:00 (no machines yet). Compare 1 Dec's live sightings and this share.
* 14:35, 30 Nov: the loop stopped writing at 14:02 (last pass 13:57); restarted 14:19 through WMI, but the new loop sat idle too -- the laptop's Ethernet (the camera cable) shows "Disconnected", only the Wi-Fi is up. Waiting for the cable; the resume check restarts the loop once a pass is due and the camera network is back.
* 15:17, 30 Nov round: skipped -- the camera cable is still disconnected (Ethernet down since ~14:02), so field_audit could read no camera. rooms.yaml unchanged; no fix.
* 17:17, 30 Nov round: skipped again -- the camera cable is still out (no pass since 13:57). Nothing changed.
* 18:25, 30 Nov: the camera cable is back (Ethernet up, 192.168.67.x). Loop restarted through WMI, one loop, first pass 18:31. Cameras were not read 13:57-18:31 (~4.5 h); the night's places replay can fill that afternoon from the recordings.
* 1 Dec 01:45-03:00 (Shamroze approved a night on auto before sleeping): the 30 Nov places replay for 140-H started 01:46. Desk naming: AdaFace measure 47/52 right at 0.35/0.10; 3 desks named (two at 141 by desk_combine, one at 140-H where timing z 5.6 and face agree); desk camera now 140-H 80/126, 141-C/D 38/179. The detailed 3D grew from 3 to 21 places on three floors (290aab3, 1d8d9a8, ff8b116 and the floors batch), each drawn from its own camera, with assets and today's cost.
* 03:17, 1 Dec round (the 30 Nov gap replay paused for it, then resumed): MISSED 0, GHOST 1 -- Admin Room (ghost_Admin_Room_ch09_dvr2_0317.jpg): the room empty, check_room 0 at 03:3x; a pass behind, or a person on the wall's CCTV monitors. No box; for Shamroze if it repeats (a box over the two monitors would be the fix). 19 night detections checked. rooms.yaml unchanged.
* 05:17, 1 Dec round (the gap replay paused, then resumed with the 141 gap after it): MISSED 0, GHOST 5, all empty frames, once each -- 141 Gym (ghost_141_Gym_ch07_cd_nvr2_0517.jpg, outside its private hours: maybe the hanging punch bag), 141 Corridor 2nd floor (balloons), H Backside and H Backside Street (a blue bag under a floodlight), 141-C Outside Area (a car, cones). No box; for Shamroze if any repeats. rooms.yaml unchanged.
* 06:20-07:00, 1 Dec: cd94d31 (the 3D tab on 141 too) went out with test_progress red -- its check still wanted 3D on 140-H only; fixed in 12d6ca7, 25 green. Tested, not useful: sightings as negative evidence for naming a desk (somebody seen by face on another camera while a desk is occupied cannot be its sitter). On the 69 140-H desks named by face or by hand, the true sitter's sightings clash with their own desk at the same moment (within 2 min, the desk's own cameras left out) in quartiles 0/0/32/50%, wrong candidates with a high timing score 14/43/60/80%: as a veto it lowers precision at every bar (best 83% against 84% for timing alone), so nothing was named from it -- the face sightings carry the error. 3D: people drawn as figures (head, hair, arms, legs; one merged mesh each, sitting the way their chair faces or standing turned into the room); soft contact shadows baked once per room under desks, chairs, cabinets and people and along the foot of each wall (phones too, which draw no real shadows); the office chairs of run(), the meeting table, the Board Room and the data centre turned with their backs away from the desk -- they faced it; in open offices the screens are lit for as many seats as people counted there. Seen on the laptop: Entrance, Marketing (also with 12 people put in by hand, in the browser only), Board Room, no console errors.
* 06:50-07:40, 1 Dec (Shamroze: "100% employee ko bnao ... 140H ki to 100% bnao ... not in sight ksi me na ae ... something out of the box for productivity visibility"): 140-H's Presence page from about 71 of 146 employees with a camera day to 139 of 149. (1) 18 named desks had dropped out of progress/desks.csv (no recent activity rows), and with them 16 people from the board and from the nightly check: desks_data.named_seats_missing puts them back from the code registry. (2) A one-to-one assignment of the desk staff to the free desks (punch timing and AdaFace desk faces together, each person one desk), measured 5-fold on the 69 desks known by face or by hand: score 1.5+ 36 of 38 right, 1.0+ 43 of 50, under 1.0 4 of 15 -- so only 1.0+ is named, and not where the machines' check says "doubt": 3 desks (also in named_by_attendance.csv, so the nightly check can take them back; named_by_assignment.csv says how sure). (3) The 43 desk staff still without a desk and the 19 workforce get a camera day from their faces, the gate and the machines (progress_data.nodesk_places, sent inside the _attendance row): the cameras place them 9% and 27% of their time in. (4) "Place not seen" / "not seen" now read "in the building, where no camera reads faces"; coverage counts the days places were tracked (older desk-only days had made a fifth of the time "untracked"). (5) The campus day: every employee's day as one line, department by department (the Presence page, an expander). (6) replay_day queued for 30 Nov's cable gap and the loop's gaps of 26-30 Nov, after the 141 places replay (people/session_handoff/replay_gaps.ps1, log seats/replay_gaps.log). Hot desking ("koi bhi desk pe beth jata ho"): a desk's hourly picture names its sitter by face (AdaFace 0.45, clear by 0.10: on the known desks 77 of 82 named the desk's owner), and the sitting stretch round it counts for a person with no desk of their own, whatever desk it is (progress_data.desk_face_hits). On 25 Nov-1 Dec the pictures named 100 people, every one of them somebody with a desk already: the 49 still without one are never seen sitting at a desk a camera reads -- cabins, rooms without a desk camera, or the other campus.
* 07:40-08:15, 1 Dec (Shamroze: "office boy, janitorial ... check their movement ... judge their productivity according to the work they do ... no camera in restroom"): 18 janitorial and 16 office boys in the directory (140-H 5 + 3 by their punches, 141 13 + 13). Their faces are caught rarely -- 12 of the janitors and 9 of the office boys ever, a median of 2-3 sightings on a day they are seen, and on 30 Nov most of them not at all. Tested, not useful: a uniform (they wear their own clothes; the gate's body pictures, looked at locally) and tea trays (the detector's "cup": 300 kept frames of 30 Nov 10:00-13:50, 540 people, 74 cups, no standing person with two or more -- a carry lasts seconds, the frames are ten minutes apart). Built: their "work seen" (employee_report.crew_day / crew_work_html / crew_card_work_html) -- the machines' in-out, hours on duty and trips out first, then where their face was seen, moves, a janitor's rounds (back at a place an hour later), an office boy's pantry time and pantry-to-office trips; a panel per group on the Workforce section, a box on their report card -- never a score. 141-C/D's desk-less people get their camera day too (progress/nodesk_latest_141.json, the _attendance_141 row).
* 07:53, 1 Dec round (the 141 places replay paused for it, then resumed): one loop (restarted 07:51 for the workforce code), MISSED 0, GHOST 0 over 123 rooms, 104 MATCH, 18 FOLLOWING (the morning coming in), 1 DRIFT; the 18 detections of the 08:02 night check are at the entry, lobbies and the attendance machine -- people punching in. rooms.yaml unchanged. The desk-gap replay (replay_day: 30 Nov 13:55-18:35, then the loop's gaps of 26-30 Nov) is chained after the 141 places replay, as a cmd chain -- the PowerShell waiter queued at 07:15 had died without running.
* 09:17, 1 Dec round (replay_day running beside it, left alone): MISSED 2, GHOST 4 over 123 rooms. The two MISSED are real people the loop had not yet written (140-H Lobby Area at the armchair 0.57, Entry H at the turnstile 0.92 -- missed_*_0917.jpg); 141 Finance Lobby, 141-D Street and Cafe Hand Washing count 0 on check_room (a pass behind). Fixed: Solar Array ch30 (ghost_Solar_Array_ch30_nvr4_0917.jpg) -- two upright things on the skyline beside the tree already boxed, (448, 34) and (433, 38), counted every few passes from 00:03 to 09:13 without moving; ignore [426, 16, 458, 52], clear of the panels (check_room after: 0). Loop restarted for it.
* 11:17, 1 Dec round (the midday comings and goings): MISSED 1, GHOST 8 over 123 rooms, 88 MATCH. check_room straight after: seven of the eight ghost rooms count 0 (140-H After Entrance, 141 Gym -- outside its private hours -- 141 Pantry 2nd floor, 141 Room 5, 141-C Room 3, Squat Wolf Room 1, Prompt Cafe Gate: the loop a pass behind), Cafe Stairs a real person at 0.90. Nothing changed; rooms.yaml unchanged.
* 12:00, 1 Dec (Shamroze: "wind up karo ... sab git pe push ... 140 ki productivity 100%"): with the replays done, 140-H Presence: camera day for 139 of the 142 who came in that week (7 never came in), 50 starred (33 in the morning), 44% of building time placed (58% with a desk), not-watched ~0%. nodesk_places now counts as "with a desk" only a desk on the same campus's cameras: a 140-H person whose desk is on 141's had no camera day on either page. HANDOFF.md section 0 rewritten as the start for the next session.
* 13:17, 1 Dec round (lunch): MISSED 1, GHOST 8, 82 MATCH. check_room straight after: seven ghost rooms 0 (a pass behind); 140-H Commons 1 at 0.69 in a spot no note of the day had held -- somebody just there. Nothing changed; rooms.yaml unchanged.
* 14:00, 1 Dec (Shamroze: "sirf productivity ... 140-H close karo"): the naming round run by day on today's faces (AdaFace measure 34 of 37 at 0.45/0.10): one 140-H desk by the assignment (strong, 1.88), one 141 desk by desk_combine; the rest doubted by the machines, left. 140-H: camera day for 139 of the 142 who came in, 88 desks named, 51 starred. Faces by 14:00: 181 (85 people) -- 30 Nov's whole day was 255.
* 15:17, 1 Dec round (the 141 gym in its private hours, left alone by the audit): MISSED 0, GHOST 7, 91 MATCH. check_room after: four rooms 0 (a pass behind); 141 Room 20, 141-D MR01 and 141-C Corridor with people in them now (the corridor's two small boxes at the top edge are in no note of the day -- people at its far end). Nothing changed; rooms.yaml unchanged.
* 17:17, 1 Dec round: MISSED 0, GHOST 9, 79 MATCH. check_room after: 141 Corridor 2nd floor and Ablution Area have people now (0.72, 0.89); six rooms 0 (a pass behind). Solar Array again (ghost_Solar_Array_*_1717.jpg) but 0 now: since the 09:17 box, 11 faint detections (0.27-0.45) scattered over four channels, none repeating -- the low sun, not a thing to box; for Shamroze if it keeps coming. Nothing changed.
* 19:17, 30 Nov round: 86 of 86 cameras answered; MISSED 1, GHOST 9, DRIFT 7 -- the evening going home and Isha at the cafe, mostly the loop a pass behind (Cafe Shoe Rack: check_room 19:30 found a real person at 0.90). Fixed: 141-D MR01 (ghost_141_D_MR01__2nd_floor__ch15_cd_nvr2_1917.jpg, its fourth ghost today) -- somebody beyond the glass at the bottom-right edge, 0.39; ignore [600,255,640,350], clear of the room's chairs (check_room after: 0). Left: 141 Reception Meeting Room, 141-C Room 3, Squat Wolf Room 2, H Smoking Area, Lobby -- once each this evening.
* 13:50, 30 Nov (3D twin session; Shamroze: "140-H ka pora naksha bnado shru se end tk ... tmare pas camera h tm khud bnaskte ho ... 3d tab me"): the 3D tab draws twin_plan.yaml -- all 61 places of 140-H (basement, ground, first, cafe/mosque floors and the outside round it) as rooms in metres with IDs that never change (140H-GF-27 = Marketing). Drawn from the cameras, not measured: building.yaml's sketch, sized by desks (HR's counts, the desks the cameras find), the ground floor laid out by hand (way in and stairs in front, a corridor, offices behind); the 34 x 26 m footprint is a guess until two or three tape measures. twin_plan_view.py (three.js): each room coloured by the latest pass, its AC lit, a figure per person counted (a count, not seats), a tap gives the ID and the room's link. Checked on the laptop at 13:33: 38 indoor rooms, people in 24, 110 counted, AC on in 6, no console errors. 25 test files green.
* 15:40, 30 Nov (3D twin session, second piece; Shamroze: "is tarah ka real chayye (his 141-C viewer) ... is se b zada real ... lag b na kre na hang"): the 3D tab draws 140-H to look real (twin_real.js, three.js r160): outside walls with windows and an entrance, roof and parapet, each floor cut away with finishes, partitions with a door toward the way in, desks/chairs/screens, cafe tables, the mosque's prayer rows, racks, cars, trees, a figure for each person counted, the AC strip lit (red when the room is empty), a Karachi afternoon sun with shadows. Light on phones as in his viewer: quality by device, lower resolution when slow, drawing and shadows only on change; ground floor 140 draw calls, 70k triangles. Laptop only: twin_depth.py (Depth Anything V2 metric-indoor Small, models/, Apache-2.0) makes a "3D photo" per 140-H camera from a kept daylight frame with nobody in it (frames/twin/, git-ignored); "Real look" and "See it through the camera" show them, never on the hosted page. DL Department had no empty daylight frame in the three kept days; 4 cameras' floors were not found (photos placed roughly).
* 18:50, 30 Nov (3D twin session, third piece; Shamroze: "Haan, karo" -- each camera joined to the plan, people at their real seats): no clicks (he is on his phone). twin_depth keeps each camera's floor homography (each pixel's ray met with the floor it found); twin_seats.py lays it into the room as the 3D photo is laid (twin_look.fit) -> twin_cameras.yaml, 20 cameras (14 with the floor found, 6 by a ceiling camera's usual pose), numbers only. The 3D tab on this laptop now puts each person of a camera's latest pass (seat notes, at most 30 min old) at the point under their feet, on the nearest chair, and the desks where the cameras find them (55 desks in 7 rooms). Today's 18:2x pass: 41 of 55 people landed inside their room (the cameras whose floor was found kept nearly all; the 14 dropped mostly from the rough ones). Rough while the plan is drawn from the cameras.

**1 Dec, 19:45** -- product pass (Shamroze's benchmark brief): Today tab (first, default; rupees only for
units seen running; the gym's private hours no fault); meter form saves on Enter; "This week, in short" on
the Presence page (teams only); night_jobs.py started by the loop at 23:30 so the replays, desk check and
one-to-one desk names run without a session. All 25 test files green.

**1 Dec, 20:10** -- Today: each item with since-when / how sure / Facilities; "Since yesterday" (AC Rs today so
far vs yesterday by now); last night's work in data health; "When each team is in" for maintenance planning
(department hours and quiet window, workforce out). test_overview's Today checks now compare got with want.

**1 Dec, 20:45** -- night round. Audit 20:15: 11 GHOST, 1 MISSED at the evening's leaving hour (loop restarted
20:00, passes ~9 min). Re-checked: Reception, Room 27, Pantry MATCH; Prompt Cafe and the Mosque were the loop a
pass behind (both counted at 20:28). 141-D MR02 ch16: the 5th GHOST since 12 Nov -- people through the door and
glass wall, top left; ignore [40, 20, 135, 200] (62 boxes of 8 days there; the table's sitters stay counted).

**1 Dec, 21:20** -- app audit (docs/app_audit_2026-12-01.md): every tab timed, desktop and phone, no errors;
Today's 30 s was attendance.summary run again every 5 min -- now cached per export. Today: waste only for units a
camera sees (seen_waste_rs); an electricity table (meters' units, bill so far / expected, last bill, Nov 2025 / 2024).

**1 Dec, 21:40** -- night round. Audit 21:18: 11 GHOST, 0 MISSED (the leaving hour). Re-checked 21:35: 9 MATCH,
140-H Reception a DRIFT; only 141 Outside (NVR 4) stayed GHOST -- passers-by all evening at different spots, and
twice a small 0.45 box by the parked car at the far gate (x 341-369, y 37-75 on ch 7). Not certain it is an object:
left for Shamroze (frames/verify/ghost_141_Outside__NVR_4__ch07_cd_nvr4_2134.jpg). Nothing changed.

**1 Dec, 22:30** -- ultracode refinement (two workflows). Kept: 3D whole-building framing (maxDistance by the
campus's size, depth fitted from far off), tap highlight that clears without copying every material, phone hint +
AC legend, sitters on the Entrance chairs; Presence: export-cut days never absence, desk score over minutes
watched, a shorter "Measured by"; Today v2 (headline, design tokens, teams 5+ in the hours table). The second
workflow was stopped at the owner's credit limit mid-build (3D realism / Presence display); all 25 tests green.

**1 Dec, 23:17** -- night round: 0 MISSED, 2 GHOST (141 Assembly Meeting Room, 141 Room 6) -- the last of the
evening leaving, nothing to fix. Attendance export imported 23:24 (3,483 punches, 30 Nov 23:21 to 1 Dec 23:20).

**2 Dec, 01:17** -- night round: 1 MISSED (H Backside), 3 GHOST. Solar Array ch30: two more skyline spots beyond
the roof's far edge -> two tight ignore boxes [350,10,385,62], [490,28,522,66]. Attendance Machine H: boxes move,
real night staff. Squat Wolf Room 3 (one spot, 0.27-0.42) left to drop_still / Shamroze. night_jobs' 140-H places
replay is slow (09:30-12:25 of the day by 01:25) -- it will hit its 4 h limit; it resumes from its marks.

**2 Dec, 03:17** -- night round: 1 MISSED (141 Room 26), 4 GHOST. 141 Assembly Meeting Room: one large box
(~150x200 px, 0.40-0.54) at the same spot on cd_nvr2 ch 1 since 03:05 only -- something or somebody arrived;
not certain it is an object, left to drop_still (40 min) and Shamroze
(frames/verify/ghost_141_Assembly_Meeting_Room_*_0317.jpg). 3D: foliage and lawn made natural (e55d9f4).

**2 Dec, 05:17** -- night round: 0 MISSED, 3 GHOST. Solar Array: the skyline kept finding new spots at night
after each ignore box -> conf_after_hours 0.45 for that room (no AC, nobody on the roof at night). Atrium Glass
(small boxes, 0.28-0.41) and P1 Parking (moving boxes) left. The 03:05 Assembly Meeting Room box went at 03:31.
night_jobs: the 140-H replay used its whole 4 h on night 1 -> the desk check and the names now run before the
replays (night_jobs.steps).

**2 Dec, 07:17** -- night round: 0 MISSED, 1 GHOST (140-H Lobby Area, the morning's comings), nothing changed.
night_jobs' first night: faces ok; both places replays stopped at their limits (resume next time); desk check ok;
the one-to-one assignment named 8 desks (all "good", 1.04-1.21); the gate's backfill running at 07:17.

**2 Dec, 09:17** -- round: 0 MISSED, 8 GHOST, all in passing places at the morning's arrival (lobbies, pantry,
ablution, reception, outside) -- the loop a pass behind people on the move. Nothing changed.

**2 Dec, 11:17** -- round: 0 MISSED, 10 GHOST (passing places, the late-morning traffic). xvr3 (140-H, 192.168.67.23)
off the network since about 10:36: no ping, no RTSP (no login tried) -- its 9 rooms (Lobby Area, Cyber Security,
Room 17/18, Old Finance, H Ground/First Floor lobbies, Sitting Area, Stairs) read "unknown" and each pass waits on
it (~560 s). Needs a person at the recorder (power / cable). Attendance imported 11:24 (3,507 punches).

**2 Dec, 20:58** -- round: 0 MISSED, 8 GHOST (the evening's leaving: 141 Ablution, Finance Lobby, Reception Roof, 141-C
Cafe, MR01, Squat Wolf Room 4, DR Rooms Lobby, IT Head Room), nothing to fix. xvr3 still off the network.

**3 Dec, 02:10** -- 3D "sometimes real, sometimes cartoonish" (Shamroze): the real materials were waited for 2.5 s
(3.5 s on a phone) and, when late, never put on -- a slow visit stayed on the drawn colours. Now a late set is put on
when it arrives and the built places are built again with it (twin_rooms.js rebuildBuilt). Checked on the laptop:
real materials on, a rebuild keeps every pick, no console error.

**3 Dec, 02:30** -- a lean audit (5 code areas, serious findings checked by independent skeptics). Built and pushed:
a recorder off the network is set aside after one TCP check (never a login) -- the first pass after the 02:21 restart
took 236 s against 336 s before (waiting 164 s against 256 s); passes that could not read a desk's camera are "not
watched", never "away" (seats/unread/, backfilled for xvr3 from 2 Dec 10:36); a camera-off day is no "day missed".
The rest is queued in people/session_handoff/queue_2026-12-03.md (local).

**3 Dec, 03:05** -- round: 0 MISSED, 2 GHOST (141 Finance Room; 141-D Squat Wolf Room 4 -- its picture shows an empty
room, the only box is in its ignore zone over a chair with a faint shape beside it; not certain, left for Shamroze:
frames/verify/ghost_141_D_Squat_Wolf_Room_4_ch08_cd_nvr3_0258.jpg). Nothing changed. Passes ~236 s since the restart.

**3 Dec, 05:00** -- round: 0 MISSED, 4 GHOST (141 Room 22, 141-C Outside Area, AC Outdoor Units, H Backside) -- three
outdoor spots where the night guards move and one room; none repeated from earlier rounds, nothing changed.

**3 Dec, 07:00** -- round: 1 MISSED (H Backside, outdoors), 6 GHOST (141 Room 26, Room 28, UPS Room, 141-C Corridor,
141-C Outside Area, Marketing) -- the morning's cleaners moving room to room, the loop a pass behind them; nothing
changed. xvr3 still off the network; passes ~235-250 s.

**3 Dec, 09:00** -- round: 1 MISSED (Lobby 1), 6 GHOST (141 Admin Room, 141 Lobby, Ablution Area, Genset Area, P1 Parking,
Pantry) -- the morning's arrivals in passing places, the loop a pass behind; nothing changed. Office-hours passes now
~276 s (2 Dec, with xvr3's 8 s opens: ~530 s).

**3 Dec, 11:00** -- round: 2 MISSED (141 Reception Meeting Room, UPS Room), 8 GHOST (passing places and outdoors, Atrium
Glass again). 141 Room 32 Meeting Room's camera (cd_nvr1 ch16) shows a work room of about fifteen chairs, not one of
Life's four-chair meeting rooms: its chairs taken out of meeting_rooms.SEATS (no size verdict). Loop runs with --alerts
since 10:02.

**3 Dec, 13:00** -- round: 1 MISSED (140-H Reception), 13 GHOST -- lunch and the Zuhr prayer: people on the move
through entries, cafe gate, mosque, parking, the loop a pass behind; nothing changed. 3D Floor Intelligence and its
data checks pushed this morning (371f094, 9e728eb).


**3 Dec, 15:10** -- speed and phone pass (Shamroze: "3d slow h usko fast krdo ... UI UX"). 3D tab 11.4 s -> 2-4 s
(its day from the shared ledger cache, history kept six hours, lighter phone textures, three.js minified); every tab
faster (front door 8.4 -> 3.0 s, Today 4.0 -> 0.9 s warm, headless): two days for the campus summary instead of a
month, cached beats, Energy's windows and AC timings' minutes in one pass -- each checked equal to the old on random
data. Phones: one row of tabs; Overview has jump chips. `profile_view.py` finds a slow tab. 76182ae, 251b329.

**3 Dec, 15:07** -- round: 0 MISSED, 8 GHOST (141 Outside NVR 3, ablution areas, cafe hand washing, 141-C Corridor,
RO Street, 140-H Commons -- people passing, the loop a pass behind; Creative Room: desks empty, the one person beyond
the glass inside its ignore box, as before). Doctor fails only on xvr3 (still no answer on 554). Nothing changed.

**3 Dec, 16:58** -- round: 2 MISSED (141-C Corridor, P1 Parking -- going home at five), 5 GHOST; the two offices
(141 Room 20, 141-D Squat Wolf Room 2) showed empty chairs and read MATCH on their own at 17:10 -- a pass behind.
Pushed since 15:07: rule 6 in the gate's watch and backfill, small teams unnamed, .gitignore, silent cameras never
"sure", password bytes, meter typo held, night jobs stop at morning, backfill resumes, attendance summary once per
export. Loop restarted 17:22 (--evidence --alerts) for the last two.

**3 Dec, 18:58** -- round: 0 MISSED, 6 GHOST at going-home time. 141-D Squat Wolf Room 1 read MATCH on its own at
19:12 (a pass behind). 141 Room 5 still GHOST on its own, but ch11's frame shows a head and shoulder at its bottom edge,
somebody at the monitor desk cut off by the frame (phone and an open laptop on the desk): the page likely right, the
check's look short of a whole person. Nothing changed; doctor fails only on xvr3.

**3 Dec, 20:58** -- round: 0 MISSED, 7 GHOST at going-home time (140-H Reception, Entry H, Attendance Machine H, RO
Street, 141-C Outside Area, 141 HFM Workshop, 141 Room 5 -- the last again the person cut off at ch11's bottom edge).
Nothing changed; doctor fails only on xvr3. An A-to-Z PDF of the app was made for the owner (reports/, git-ignored).

**9 Dec, 16:45** -- Presence audit (counts only; details in the session note presence_audit_2026-12-09.md): the
machines' export ends 2 Dec (Odoo), so the attendance part, the desk-less camera day (140-H 1 instead of ~50) and desk
naming ("named 0 new" since 3 Dec) stand still. 140-H 133 office staff: 101 named desks, 31 machines only, 49% of time
placed, 32 stars; 141-C/D 183: 42 desks, 136 machines only. Card wording fixed ("machines to 02 Dec"; a named desk
unseen lately is not "not named"). For the morning, Shamroze: Odoo read-only attendance access (or HR's daily CSV) --
the one lever; a faces-only day for desk-less staff (~68 people, weaker) waits on his yes.
Energy tab: "Add a bill (from the paper bill)" (bill_entry.py); it saves only after an admin runs
sql/13_bills_from_the_page.sql once in Supabase. Pushed 9093287 (with the 3D asset-card commits, tests green).

**10 Dec, 10:30** -- 3D live and walk (Shamroze: "camera 5 bande dikha raha hai, 3D me bhi 5?"): the 3D draws exactly what
its live layer says, in views and in walk mode (Marketing 16:54: camera 9 | 3D 9 | walk 9). The gap was freshness: a
round of every camera took ~9 min, a look counted only 5 min, multi-camera rooms never -- 13-23 of 68 places on the
camera. Now a look stands up to 20 min where newer than the pass, and runs without rest between passes: 35 of 35
camera places live (oldest 5 min). Walk: Marketing and Admin Room get doors the figure can use. Reception scan with
his 3 photos: a little cleaner, still broken -- kept off the 3D until the full photo set (40-60, inside, empty room).

10 Dec, UI step 1: the corner chat's robot comes alive (CSS/SVG inside its own picture, nothing fetched): blinks, antenna glows, bobs; mouth moves and typing dots show while an answer is worked out; the newest answer types in. Still for prefers-reduced-motion. Rule added to HANDOFF: never start anything through WMI (antivirus).
10 Dec, UI step 2: quiet motion (nav_sections.MOTION, every campus page): a view fades up 220 ms when it opens or the tab changes, the chat and other popovers grow in 200 ms, menus and dialogs fade 160 ms, an expander's body slides open (and shut where the browser has ::details-content). None of it for prefers-reduced-motion. Checked on the laptop page at phone size: the chat's typing dots show, then the answer.
10 Dec, UI step 3 (speed): profile_view showed a cold Today at 80-124 s, 84 s of it attendance.summary -- day() filtered the whole export again for every employee and every day (4250 calls). Grouped once: 140-H 12.7 -> 1.4 s, 141 29.1 -> 2.4 s, the same rows to the last field (checked against the old code on the real export). The 3D's WhatsApp room history normalised every room name per entry (73,000 calls, 2.5 s): now once. Energy cold 40 s is the database's history (13 s, then kept 6 h); today's AC ledger is worked out once per 5 min (~6 s). The opening curtain and the 'Opening <tab>' note already keep a page from being blank. Audit: the section pills shrank to 'T...' beside the sidebar at 700-1000 px: now they keep their words and the tray scrolls.
  Same push: step 2's page fade now moves opacity only -- its transform held the fixed curtain, chat button and phone tab bar inside their block while it ran (the curtain's words lay over the header).
10 Dec, UI step 4 (audit): every tab of both campuses headless (42 runs): no exception, no error or warning box; 'None' only as a status word. Today's figures checked against each other (people, rooms, Rs vs yesterday, meter totals). Fixed: the 3D tab sat blank 10-40 s with only Replay's date box -- now a shimmering skeleton of the 3D's size says what is being built (rooms_dashboard.skeleton_html). Left: Today compares the bill under way with Oct 2026 until Nov's bill is typed in; the tank card says 'No signal' while the board is off.

10 Dec, 3D (workstream D): walk smoother on phones -- each built room's still pieces merged by material (compactRoom): basement 800 -> ~140 draw calls; on a phone-like run (CPU 4x) a frame 65 -> 25 ms basement, 56 -> 28 ground; the cafe floor is reached on foot at the Cafe Stairs' top and its terrace walked (95cfedd).
10 Dec, 3D basement (his brief: L shape, "bohat saari seat", fire exit): one open L -- no wall between Basement and DL Department, the meeting room's glass and door to the office; 51 seats as seating.yaml (was ~100); the basement only under the back (his layout took the parking out); down arrives at the main stair's foot by the brick wall. Photos 71-80 are the fire exit -- a steel door with a push bar under EXIT and a narrow stair up (a door, not a window): drawn at DL's back, in fire_drill.yaml as a 2nd way up (andaza, where it is a guess -- ask him). Drill routes: every basement room reaches both stairs (f680c79). Reception photo scan (39 of 66 photos joined): only the mosaic wall, cleaner but less than the video scan -- not added. Basement photo scan: only 12 photos joined, no model.
10 Dec 16:23, audit (coordinator, Shamroze: 'poore project ka audit'): field_audit 123 rooms -- 86 match, 30 not faults (following / passing / drift / faint), 5 ghost, 1 missed. Basement Meeting Room's ghost is the basement office's sitter seen through the open glass door (16:06 at 0.89; all of 9 Dec's evening 17:48-21:38): ignore zone on the doorway [645,95,890,560], replayed over December's boxes -- 110 doorway figures dropped, 723 kept, no meeting seat touched. The parking, roof, smoking-street ghosts and the Cafe Stairs miss are people passing (or a night guard under P1's tent): left. Also seen: today's meter readings and November's bill not typed in yet; the tank board silent; the night's three long replays stop at their time limits by design.
10 Dec ~17:00, 3D from his photos (workstream D): Board Room pushed (80f9697: whiteboard wall solid, charcoal carpet, coffee niche). Reception (dd3b559: the back wall in the photos' order -- sofa under the logo, rust, mosaic behind the counter, rust, jali + split AC + two armchairs; orange TV end wall; white counter with navy stripe; real books) and Basement (d974c33: grey cement walls, light floor, grey desk screens, planter cabinets at row ends, meeting TV on the wall) committed and green, pushed only on his own OK. Same PBR textures, tinted. Next: Ground, First, Cafe floors one at a time (ask him what to fix first on Ground, 57_ground_now.jpg); the basement fire exit's real place (andaza) when he says.
10 Dec night, 3D people (workstream D, Shamroze: every figure a real-looking person): 8 office people from MakeHuman (CC0, driven by script on the laptop -- twin_scans/work/humans/, git-ignored: spec.json, our own desk_sit / stand_easy poses on its rig, convert.py + decimate.py) -> static/humans/figures.bin (1.4 MB: a 512 px atlas each, both poses reduced together to ~3,600 triangles). twin_rooms.js loads it after the first frame and swaps every placed figure in place (placePeople / applyLive untouched); the walk's figure is one of them cut at hips and shoulders. Old drawn figures stay if the file fails or a phone is under ~11 fps. Measured with 59 live people: calls 1303 both, triangles 467k -> 491k, turning / walking frames the same on desktop and a 4x-slow phone. Office dress (his "sbko professional dressing"): shirts, a suit, a jacket, blouse and skirt; MakeHuman's jeans recoloured to pressed charcoal / navy / grey trousers (their UV panels found by the leg bones), no tees. Light-skinned textures tinted brown; no camera face used. One 3D for both campuses, so 140-H and 141 both get them; the old ?twin=plan view (twin_real.js, laptop only) keeps its own figures.

* 11 Dec 02:25 (coordinator): merged night-characters 5aa02ea (HD faces for computers, phones unchanged) on Shamroze's go-ahead; main was 0e08070 before (revert: git reset --hard 0e08070, then push).
* 11 Dec 03:20 (coordinator): merged night-characters 404cac4 (smooth walk and run, knees and elbows, camera behind the walker); main was 2727056 before (revert: git reset --hard 2727056, then push).
11 Dec 00:30-03:30, 3D people and walk, through the night (workstream D, branch night-characters; Shamroze: 'thoda real', a smooth fun walk, 'GTA wali look'): 5aa02ea -- the full-detail MakeHuman body + brows + lashes, the face and hair given their own triangle budget, skin under clothes dropped, a 1024 px skin -> figures_hd.bin for computers (merged by the coordinator 02:19 on his go-ahead). 404cac4 -- the walker in 8 parts (knees and elbows), steps matched to the speed and a run when held, smooth start / stop / turn, a small bob; the camera swings behind the walker by itself (waits 1.5 s after a drag); ring, arrow and bag hidden close up. 5cd9071 -- MakeHuman's standing02 / standing04 (arms by the sides, relaxed hands), shoes for all eight, the women in office trousers under the blouse; phones get the new people too (figures.bin at 3,600 triangles, 512 px): building 620k triangles, same frame rate on a 4x-slow phone. Pictures and videos: frames/share/twin/night_chars/ (NOTES.md); new slide stills r*_v2.jpg in frames/share/twin/slides. 5aa02ea and 404cac4 merged by the coordinator (below); 5cd9071 waits for his OK; tests green.
* 11 Dec 03:45 (coordinator): merged night-characters (natural standing poses, shoes, office trousers; phones get the new faces too); main was 3671db8 before (revert: git reset --hard 3671db8, then push).
* 11 Dec 04:25 (coordinator): merged night-characters 235bca6 (seated hands palm-down, collars closed, warmer skin, softer faces); main was 13d6055 before (revert: git reset --hard 13d6055, then push).
* 11 Dec (coordinator): merged night-characters 83e57b7 (whole dark brows, no skin through shirts, f3 relaxed, fuller phone hair); main was 66c1743 before (revert: git reset --hard 66c1743, then push).

* 21:00-22:00, 11 Dec, AC audit (Shamroze: "141C cafe 11 ghante se off ... ye possible nahi"). Replayed ac_detect over today's frames/ac_keep for every calibrated room and looked by eye. 141-C Cafe was read right (1-3 towers 09:41-17:20, all shut after; frames agree); the page's "unit off for 11h" took the time PEOPLE had been in (since 09:13), not the unit's -- now `unit_off_started` (rooms_dashboard.grade). AutoOS: every evening its open louvre read "the camera has moved" (view check 0.45-0.50 under the evening lights) -- added `anchor_also` (ac_detect, a second view check) from the 17:41 frame: 5 -> 26 readings today, night frames still refused. Admin Room's 00:09-02:29 "on" is real (display lit at 01:03). Not fixed, for a person: 141 Room 27's ch7 comes at 1280x720 since at least 9 Dec (calibrated at 1920x1080) -- unread for 3+ days, needs recalibrating; Finance ch30, Prompt Cafe ch14 and Mosque ch6 go infrared at night and are unknown then (no night calibration). Loop restart needed for AutoOS (restart_loop.bat --evidence --alerts). Revert point: 06388c7.
* 22:00-22:45, 11 Dec, calibration pass (Shamroze: "baqi b jo calibrate hone chahiye"). Nothing new could be calibrated from the kept frames, and nothing was guessed. 141 Room 27: ch7 is not the same view any more -- 1280x720, desks and chairs, no AC in it (moved or replaced camera; ask IT); its AC stays unknown. Night infrared (Finance ch30, Prompt Cafe ch14, Mosque ch6, Room 32 ch25, Marketing ch3/ch13, Basement ch24/ch25): 9-11 Dec no unit seen running in any IR frame (displays dark, one cluster), so no "on" to measure -- nights stay unknown. 141 MR 02's unit (ch22, 720x576, end-on at the edge) shows no clear change over the day -- not readable; MR 01's camera (ch9) moved between 03:01 and 14:07 today, its ignore box still on the table top. The rest of the in-camera units need the documented on-site on/off (calibrate_room.py --live).
* 16 Dec ~20:30, Presence without the machines (Shamroze: "attendance data nahi ... face khud pakdo"): the camera-only day. After the export (ends 2 Dec), a desk day is widened by the gate/CCTV faces within 60 min of its ends, and anybody named by face 2+ times 2 h+ apart gets a day of their own ("N days camera only"; first SEEN, never an arrival -- no usual-in or "later in" from it; no face = not known, never away). places_day: faces alone start a desk-less day past the export. 140-H: a camera day for 125 of 150 (was 101), machines only 17 (was 36); 141-C/D 94 of 228 (was 36). Hosted page and the desk-less places need a loop restart (restart_loop.bat --evidence --alerts). Next: desk_face_name.py (desks by AdaFace alone: 29 of 29 right at 0.45/0.10 on desks named without it) -- 3 confident, 21 for one review PDF.
* 16 Dec ~20:40, AC calibration (standing agent): Wellows' two units, both on dvr2 ch16, by the dark under each flap, from 14-16 Dec's kept frames and the recording of the FM team's switch (W1 shut 12:36:00-12:37:00, W2 at 12:36:40). 366 frames replayed: every open one running (201 + 197), no shut one (77 + 73); the black night unread. Basement's ch 23 has tilted down: its Kenwood and splits are out of frame (tilt it up). Left from the switch list: Marketing M4. Loop restart needed.
* 16 Dec ~20:45, desks by face alone (desk_face_name.py, night job after desk_assign): measured on 118 desks named without AdaFace, 0.45 / lead 0.10 / 5+ pictures named 29, all right. Named 3 now (cd_nvr1.26-2, cd_nvr2.2-3, nvr4.24-1; two checked by eye). 65 unnamed desks' best face already holds a desk (second view or a desk move) -- never named. Review PDF for the doubtful, 8 rows with the person's own face: people/session_handoff/Desks_by_face_review_16Dec.pdf; reply "wrong: N, M" -> desk_face_name.py --answer N,M.
* 16 Dec ~21:40, AC calibration (standing agent): Marketing M4 (dvr2 ch3, under the clock) by the dark under its flap -- 226 eye-checked frames of 14-16 Dec: 157 running, 69 off, none wrong; the unlit morning, washed-out nights and the old view unread. Marketing now reads 5 of 5, so its "off" is real. M3 confirmed from 25 Nov's seven-hour run. M2's bright_max 185 -> 177 (it read "off" while running, 14 Dec 16:06, half washed out). Loop restart needed.
* 16 Dec night, AC calibration (standing agent): 141 Room 32's second split (asset 67, top of ch25) by the tip of its flap: 79 running, 82 shut, none wrong, and 40 November frames besides. Two of three read. ch26's split is the unit above the TV again (same wall, same hours), not another.
* 16 Dec night, AC calibration (standing agent): 141 Room 32 Meeting Room's right-hand split (cd_nvr1 ch16) by the dark line under its flap: 60 running, 102 shut, none wrong. Its left split never ran in three days: unread, so "off" stays unknown. cd_nvr1 ch24 (filed under Room 21) shows the same people at the same table as ch16: one room, two names -- for Shamroze.
* 16 Dec night, AC calibration (standing agent): 141-D MR01 (cd_nvr2 ch15) by the tip of its flap: 35 running, 148 shut, none wrong.
* 16 Dec night, AC calibration (standing agent): 141-D MR02 (cd_nvr2 ch16) by the tip of its flap: 68 running, 116 shut, none wrong.
* 16 Dec night, AC calibration (standing agent): 141 MR 02, 1st floor (cd_nvr1 ch22) by the dark tip of its flap: 24 running, 193 shut, none wrong.
* 16 Dec ~21:30, presence from the cameras only (Shamroze: "Odoo data nahi aega, sabko presence aise hi nikalo"): gate_ada.py reads the gates' unknown faces again with AdaFace at 0.45/0.10 (measured 99.3% right on 1,269 machine-named gate crops); 141's turnstile went from 68 named faces after the export to 907 (93 people). A day named but not 2 h apart now counts as "seen" (present, hours not known). Camera day: 140-H 137 of 150 (morning 101), 141-C/D 145 of 228 (morning 36). 140-H's 38k unknown gate crops are being read (started 21:05, 110 min; the night job carries on, 90 min a night). Loop restart still needed for the hosted page.
* 16 Dec night, AC calibration (standing agent): 141 Room 6 (cd_xvr3 ch2, asset 16) by the tip of its flap: 133 running, 13 shut, none wrong; the room's other three units are in no camera, so "off" stays unknown.
* 16 Dec night, AC calibration (standing agent): 141 Room 26's two splits (cd_xvr1 ch15, turned up since November; the audit knew only ch10's unit) by their displays, in colour and infrared: 148 running, 146 off, none wrong. On 15 Dec both ran on 23:04-00:29 with the lights off. ch10's unit shows no change, so "off" stays unknown; the room's count of 1 is for Shamroze.
* 16 Dec night, AC calibration (standing agent): 141 Reception Meeting Room (cd_nvr2 ch9) by the tip of its flap: 18 running, 163 shut, none wrong.
* 16 Dec night, AC calibration (standing agent): 141 Room 29 (cd_xvr1 ch13) by the tip of its flap: 90 running, 78 shut, none wrong.
* 16 Dec night, AC calibration (standing agent): 141 MR 01, 1st floor (cd_nvr1 ch9) by the tip of its flap, colour and infrared: 78 running, 186 shut, none wrong. By day two of the flap's five heights fall below the box, so its "off" stays unknown. It ran from 03:13 to 14:58 on 16 Dec, lights off from 03:46 to 07:49.
* 16 Dec night, AC calibration (standing agent): 141 Room 29's view check had been written from the wrong part of the picture (every frame refused, so unknown, never wrong); corrected and replayed from ac_units.yaml itself.
* 16 Dec night, AC calibration (standing agent): Prompt Cafe's Kenwood on nvr4 ch20 read again (unread since 19 Nov): the box now sits on the wall under its edge, where only the open flap comes -- 92 running, 241 shut over November and 14-16 Dec, none wrong. Lobby's Kenwood: from 17:14 on 16 Dec the evening lamps wash its display out (box plain white), so it stays unread then, on purpose.
* 16 Dec night, AC calibration (standing agent): 39 of the 48 units in camera are read now (29 of 49 this morning's table; 141-C/D 20 of 25, 140-H 19 of 23). 141 Room 26's third "unit" on ch10 is a roller blind's head box: the room has two, both read, its off is real. 141 Room 27's camera (cd_xvr1 ch7) shows desks at 1280x720 and neither of its two units. Six units left, close and from the side, nothing on them changing over 14-16 Dec: each needs one switch on purpose (frames/share/ac_left_list.jpg, local). The loop must be restarted once to read the new ones.
* 16 Dec night, AC calibration (standing agent): Room 17's two splits (xvr3 ch3 right edge, ch5 left edge) by the tip of the flap: 82 running, 454 shut, none wrong. Two of four read.
* 17 Dec ~01:00: 141 Main Entrance's cd_nvr1 ch17 (street) and ch21 (parking) tried from 15 Dec's recording (09:30-09:45, 10:40-11:10, 18:00-18:30): 133 faces, AdaFace named 9 -- nearly all the gate keeper and an office boy, one person without a camera day. Not added to the live gate watch (two more main streams all day for that). 140-H's gate faces 9-16 Dec read by AdaFace (the night job goes on with 3-8 Dec). Camera day now: 140-H 140 of 150, 141-C/D 147 of 228. Tonight's night jobs all ok so far, the two new steps included.
* 16-17 Dec night, AC calibration (standing agent): Room 18's split (xvr3 ch13, under the date) by its dark louvre, from the recorder's recordings: 105 running, 78 shut, none wrong, and the dark 2 Dec 05:26 frame. Not seen until now: the room was `ac: hidden`.
* 17 Dec night, AC calibration (standing agent): 141 Room 6's second split (cd_xvr3 ch6, top right) by the tip of its flap: 108 running, 76 shut, none wrong, over 2-16 Dec. Flap at its highest: not seen running.
* 17 Dec night, AC calibration (standing agent): 141 Room 20's two splits, found in this round: the far one on ch29 by its louvre, the near one through the lobby's glass on ch1 (new `ac_from` in rooms.yaml). Every hour of 3-16 Dec replayed, none wrong. They take turns and one of them ran every hour, day and night, all that time: ask what the room needs it for.
* 17 Dec night, AC calibration (standing agent): 141 Room 32 Meeting Room's left-hand split (cd_nvr1 ch16) by its louvre: it ran only on 3 Dec, 14:30-23:10, in two weeks. 25 running, 270 shut, none wrong; both the room's units are read now.
* 17 Dec night, AC calibration (standing agent): 141 Room 8's split (cd_xvr3 ch4, left edge) by its flap tip: it had been written down as never changing, but ran on eight days of 30 Nov - 16 Dec. 37 running, 304 shut, none wrong. Clean that lens: the margin is thin.
* 17 Dec night, AC calibration (standing agent): 141 Room 8's second split (cd_xvr3 ch13, top right, by the date) by its louvre: 62 running, 292 shut, none wrong. Both the room's units are read now.
* 17 Dec night, AC calibration (standing agent): AutoOS's second split (dvr2 ch10, left wall) by its display, only while the room's lamps are off: it ran 8 Dec 14:36-21:44 (29 of 29 running frames read, 381 others none). Looked at again hour by hour over two to five weeks and unchanged: DL, 141 Room 7, Learning Center's two, Finance's floor unit, IT Sub Store, 140-H Lobby Area.
* 17 Dec night, AC survey closed (standing agent): all 187 cameras looked at; 59 units in camera (140-H 28, 141-C/D 31), 49 read (23 + 26), one more ready but for its room's name (a DR room's), nine not readable from where their camera is. The cameras to turn: docs/camera_work_list.md.
* 17 Dec ~04:30, Presence: the desks by face had lost every face the loop reads at a seat -- desk_ada.desk_vectors found its desks from 27 Nov's seat notes, let go in December, so none was found and only the hourly pictures counted. Now from the desk codes' register (desk_seats.registered): 654 desks with faces, not 537; on the desks named without AdaFace, 38 of 39 right at 0.45 / 0.10 (was 32 of 33). Tried and no use for the people still without a camera day (141: 82, 140-H: 9): the seats' own faces name none of them, even down to 0.30 -- their faces are not where a camera reads them.
* 17 Dec ~05:00, AC calibration (standing agent): every calibrated unit replayed over 15-17 Dec's kept frames. 141-C Cafe's five towers on ch14 had gone unread since 12 Dec, 20:00-21:00, when the camera was turned and zoomed: measured again, all six read. Wellows' W1 is now read with the lamps off too, by its lights (`lamps_off:` in ac_units.yaml): it ran in the dark, empty room from 23:34 on 16 Dec to 04:13 at least. Next: the cameras that go infrared at night, where 15 rooms read nothing.
* 17 Dec, 05:20 (AC agent): every calibrated unit replayed over the kept frames of 15-17 Dec and the recorder's hourly ones of 1-11 Dec. Lamps beside the units had failed the view check for hours: AutoOS's split (15 Dec 12:21-20:15, 16 Dec 11:48-22:12), Marketing's M1 and M2 in the evening, the Prompt Cafe's General 1 some afternoons -- all read now. Marketing's M3 had stood on one switch and read "off" through most of 1-11 Dec: measured again (346 frames right, 5 unread, 0 wrong). The Mosque's top split reads in infrared. No other AC ran in infrared on any night looked at (01:40, 05:20 and the evenings, 30 Nov - 17 Dec). The nine units no box can read stay so over two weeks of hourly frames: their cameras must be turned.
* 17 Dec, 05:22 (AC agent): flaps seen end on stop at several angles, and only one was read. 141 Room 29 read "off" through the evenings of 4, 7, 8, 11, 15 and 16 Dec (and 1, 3, 9, 10 Dec) with its flap plainly open; both of Room 6's units likewise (14-16 Dec evenings). `or_at:` in ac_units.yaml now lists every place the tip shows; replayed over 200-311 frames each, the readings run in whole, sensible stretches. What the page said of these three units' hours before this is too low. Room 8's unit on ch4 is still read at one angle only: at its upper one the tip is three pixels against a changing background; the room's other unit reads well.
* 17 Dec, 05:35 (AC agent): the same check on more units, each over 150-400 frames of 30 Nov - 17 Dec looked at. Fixed: Room 17's split on ch3 (four flap angles, two were read), 141 MR 02 on the 1st floor (the evening of 8 Dec), Room 26's left split (its view check refused noons), Marketing's Kenwood (two washed-out evenings read off: unread now), Room 32 Meeting Room's left split in infrared (ran in the dark on 3 Dec 21:10-23:50). Right as they were: Finance Room, Learning Center, Room 32's two, MR02 of 141-D, Basement's two, Wellows' two, Room 17's on ch5, the Prompt Cafe's Kenwood, Reception's tower, the first floor lobby (never seen running on these days).
* 17 Dec, 06:09 (AC agent): the last of the replay. 141 MR 01 on the 1st floor ran on 15 Dec 11:20-16:15 and was read off (its flap hung lower): three more places. Units refused whenever the lamps changed, now read: 140-H Reception's split (it ran in the dark, 10 Dec 21:51-23:16), Room 8's on ch13 (16 Dec 02:19), the Mosque's top one (8 and 14 Dec 19:40), Room 32 Meeting Room's right one (8, 10, 11 Dec evenings), Room 26's left one (the 05:35 line said so; it was written only now). The state and what no camera can say: docs/ac_camera_audit.md.
* 17 Dec, 09:23 (AC agent): the seven DR rooms of 140-H are not watched, on purpose (Shamroze). The split behind the glass on nvr1 ch23 is not calibrated and is out of the counts: 58 units in camera, 49 read, 9 waiting for their camera to be turned.
* 17 Dec, 09:40 (AC agent): Rooms 20, 26 and cd_nvr1 ch16's have two ACs each in the list now (Shamroze): 134 units in all, 76 at 141-C/D. ch16 and ch24 are one room, ch25 and ch26 another, ch23 a third, by eye; only two numbers for the three, so the new name waits for his answer.
* 17 Dec, 10:13 (AC agent): names, our choice (Shamroze left it to us): ch16+ch24 = "141 Room 32 (green carpet)" (was "Meeting Room"; old rows read as its own through rooms.yaml `was:`), ch25+26 stay Room 32 (2nd floor), ch23 Room 21. ch23 has a split of its own at the top right: in camera, not read yet.
* 17 Dec, 10:14 (Presence): desk_assign named on the face alone. The machines' export ended 2 Dec and its days' seat notes are now let go, so every timing z is 0 and its 1.0 bar was a face of 0.30: on 84 held-out named 140-H desks that named 24 of 38 right. It now names only with punch timing (z over 0, not 'no punches'), and never a pair the nightly check took back or a review refused (dvr2.4-1 had been taken back twice and named again minutes later each time). The face alone stays desk_face_name's (0.45 / 0.10, 38 of 39). Two face-only names below that bar taken back by hand: dvr2.4-1 and dvr2.2-4 (the face picks two others there). Three face-only names that pass the face bar kept: nvr4.25-7, xvr3.11-20, nvr4.23-18.
* 17 Dec, 10:21 (AC agent): Room 21's split (cd_nvr1 ch23, cut by the top right edge) calibrated by the dark slot under its flap, view check on the brick wall; 176 colour frames replayed, none wrong; infrared unread. 50 of 134 calibrated.
* 17 Dec, 11:14 (Presence): Shamroze's reply to the 16 Dec desks-by-face review PDF: all 8 right -- named (7 at 141-C/D, 1 at 140-H; desk_face_name --answer with no wrong numbers). The confident pass after it named none; 12 doubtful people left, of whom only 2 have their own face at that desk in a picture (an hourly desk picture or, since today, the seat's head pictures -- the PDF script had the same lost-seat-notes bug and found no head pictures), so round 2's review PDF has 2 rows; a row whose hourly picture shows somebody else shows the seat's faces only.
* 20 Dec, 17:00 (night 2, Shamroze away): verify_live over 125 rooms, two rounds: MISSED 0, GHOST 6. The six again, three rounds each, then check_room: every one shows 0 detections now (Admin Room is the CCTV room: empty chairs and the wall monitors, nothing counted). The ghosts are the page's hold -- a room stays "occupied" for empty_after_minutes after its last person (45 min in Admin Room, 10 at the weekend) -- not an object read as a person. Nothing changed. Seen running, nobody in: 141 Room 21's split since Fri 18 Dec 18:44 (its slot plain by eye beside an off frame) and Room 20's near split; pushed to his phone.
* 21 Dec, 00:45 (night 2): field_audit at 00:19 -- verify_live over 125 rooms MISSED 0, GHOST 0. The night check (check_room, raw boxes) found two rooms the page holds "occupied" with nobody in: 140-H Lobby Area (the pillar, the far doorway, sofa edges at 0.26-0.39 in infrared, flipping 1-5 all Sunday evening) -> `conf_after_hours: 0.40`; and Creative Room, a black bean bag in the corner by the wall (dvr2 ch4, [300,787,515,1070], 0.44-0.84 since 19 Dec, playback 17 and 20 Dec 14:00 by eye). The bean bag is a seat, so no ignore box: its near, shiny top flickers 6-9% pass to pass (the camera's sharpness, the wall edge too), so drop_still's 3% never sets it aside. Left for Shamroze: move the bean bag, or allow a night-only ignore there. No AC is read in Creative Room, so no alert is affected.
* 21 Dec, 00:45: night AC work -- 3c2c4f8 Room 21 read in infrared; 89965ab "FLAP OPEN" on the night picture; e677a4b FM "a flap open N hours" (Room 21: 24 h on 19 and 20 Dec). Other infrared units: no running night in 25 days of room_events, so left unread. AutoOS's "12" asset mark glows blue in low light at dusk and dawn: not the display. Loop restarted 00:19.
* 20 Dec, 17:00: ac_trust's new steadiness check over 18-20 Dec (~12,000 frames): no unit wavers. Pushed today: b7b6a03 (Monday whole on the daily chart), 38d9b1f (AC steadiness), d4f5dbc (Rooms key), d37bacc (night steps cut at time limit), e49a9bb (AC pill "N empty"), adb1a33 (gym "private hours").
* 21 Dec, 01:00: Shamroze "Ignore krdi na bean bag ko" -> 4f422d6 Creative Room's bean bag in an ignore box (ch4). check_room after: 1 detection, 0 counted (the bean bag, ignored). Loop restarted.
* 21 Dec, 02:05 (night 2): night_jobs had died 20 Dec 23:34 on its first line (night_jobs_last.json swap "Access is denied") -- no desk named, no gate face read that night. ea2965f retries / writes in place / skips the record; 20 Dec's run started by hand 01:14 (Terminal tab c2). fb9aacf 141 Room 32's asset-67 split: an anchor_also for the lit room (0.55-0.59 -> up to 0.98), the unlit day still unread (its shut flap there reads over the line). Loop restarted ~01:55, one loop. Basement ch23 has turned: no AC in its view now (camera team). Presence: 141-C/D desks named by a camera 50 of 180 (28%; 140-H 79%) -- 141's desk faces are weak (254 of 312 unnamed desks under 0.35), lowering the bar names none; three named desks a strong face contradicts, for his review.
* 21 Dec, 01:50 (camera round): field_audit 01:26 -- verify_live MISSED 0, GHOST 0 over every room; doctor exit 1 for its old warnings only (rooms without a meter, two 640-px streams). Night check: 24 rooms with raw boxes, all but one empty on the page (drop_still holds the still ones). Old Finance Room "occupied (2)" at 01:39 with nobody in: two empty black chairs in infrared at 0.27 / 0.32 -> conf_after_hours 0.40 (seats, so no zone; no AC read there). check_room after: 0. Loop restarted.
* 21 Dec, 03:45 (camera round): field_audit 03:16 -- verify_live MISSED 0, GHOST 1 (Pantry "occupied (1)", nobody on its 3 cameras); alone over 3 rounds MATCH, check_room 0 boxes: the page a pass behind, not an object. Night check: 23 rooms with raw boxes, all empty on the page but Room 18 (FOLLOWING: a 03:09 box on ch11 under its 45-min hold). Room 18 ch13 has two black chair tops at the frame's bottom edge (0.55-0.77); one was counted 01:48-02:25 after a flicker started its still clock again, then set aside. The still clocks do survive restarts (the other chair's since 22:32; most cameras' since the evening). Nothing changed.
* 21 Dec, 05:40 (camera round): field_audit 05:16 -- verify_live MISSED 0, GHOST 0; night check 18 detections, every room that held people on the page saw them too (MATCH) or was under its hold (FOLLOWING: 141 Gym at 05:xx, outside private hours; Atrium Glass). Room 18 "occupied (1)" again from 05:15: the two black chair tops at ch13's bottom edge ([436,975,551,1077] 0.56-0.71, and [336,1001,445,1077]) had their still clocks started again by one pass's change and are counted for 40 min at a time (01:48-02:25, 05:15-). They are seats (no ignore box) and score over the room's conf_after_hours 0.55; Room 18's AC is not read at night (ac_state unknown), so no alert is touched. Left for Shamroze: a night-only ignore there, or leave it.
* 21 Dec, 07:45 (camera round): field_audit 07:16 -- verify_live MISSED 0, GHOST 2 (Room 17, P1 Parking: people arriving); each alone over 3 rounds: Room 17 MATCH, P1 Parking FAINT -- the page a pass behind. Night check 18 detections, every room the page holds occupied either seen by the camera too (MATCH) or under its hold (FOLLOWING). Nothing changed.
* 21 Dec, 09:50: Shamroze sent the 09:22 night picture (141 Room 32 green carpet, "2 of 2 AC running") -- "AC ki lights or flap dono on hon tab AC on hota ... ye to AC off hai, bas flap kuch ka open reh jata". The filters were cleaned at 08:46 (the right unit's cover up); from 08:59 both flaps stood a little open, switched off, their line 43-54 against a running one's 27+ (16 Dec playback, wide open). New `needs_light` in ac_units.yaml (ac_detect._read_unit): a flap-only unit with no light in view -- shut = off, open = unread. Set on green carpet's two and Room 21's (open 24 h both weekend days). Kept frames 19-21 Dec after: green carpet 0 running (63 off), Room 21 unknown. The other ~40 flap/louvre units unchanged -- his call whether the rule goes to all.

21 Dec 11:30 (day round): field_audit -- 78 of 86 AC cameras gave a picture; verify MISSED 3, GHOST 5.
Rechecked x3: SoftFM Store PASSING, Room 24 MATCH; Basement Meeting Room (3) and Room 17 (2) missed
twice, but the loop's pass under way saw them at 11:41-11:43 and the 11:48 pass reads them occupied
(2 and 3): a meeting begun after the 11:38 pass -- the page a pass behind, nothing changed.

* 21 Dec 15:18 round (after the gate count's changes): 125 rooms, 85 MATCH,
  MISSED 1 (somebody walking 141-C Lobby's passage), GHOST 9. Looked at again
  at 15:31, by eye: nothing is read as a person anywhere, the page was only
  holding a room whose people had just left. rooms.yaml unchanged.
* The loop's pass is back to 470 s (it was 715-1285 s while the gate count was
  being built beside it).
* Gate count after dark: 141 48 of 48, 140-H 33 of 35. A new day now counts
  from midnight.
* 16:15 Gate count after midnight (recording of 18 Dec, 00:05-00:25): 140-H 5
  of 5. 141 weak: 17 counted, about 13 right (a man sitting at the wall read as
  going out twice, a guard getting up at the turnstile as in), and a few behind
  the guards missed. No other limit does better on all six recordings; not
  changed.
* 21 Dec 17:17 round: 125 rooms, 78 MATCH, GHOST 10 (rooms just left, by eye;
  nothing read as a person), MISSED 1, NO CAMERA 4 (the gym by its private
  hours; three Squat Wolf rooms on cd_nvr3 for a moment, all answered again by
  17:29). The MISSED one was a fault the other way: 141 Reception Meeting Room
  counts visitors at the reception beyond its glass. In eight days 118 of the
  269 boxes counted on ch 10 were theirs. Zones widened on ch 9 and 10
  (rooms.yaml), loop restarted.
* 21 Dec 19:30 round: 125 rooms, 87 MATCH, GHOST 7, MISSED 1 (somebody
  stepping into H Smoking Area). Admin Room, IT Head Room and UPS Room came up
  in the last rounds too: the seats notes show real people there at different
  places, not an object. Nothing changed.
* The laptop ran on its battery 18:52-19:30 and 19:31-19:37 (the charger was
  out): passes went from ~430 s to 639-657 s. Charging again since 19:37. A
  slow pass: look at the charger first.
* 21 Dec 21:16 round: 125 rooms, 102 MATCH, MISSED 0, GHOST 9 (people passing).
  One "ghost" was a real person: DL Department, somebody at the right-hand desk
  behind a high chair back, 0.36-0.48 against the room's night bar of 0.55 (12
  Nov, before still chairs were left out). Its empty chairs never passed 0.30 on
  94 night frames: bar now 0.35. Loop restarted.
* 21 Dec 22:45, no round: counting. One person boxed twice (body, and body with
  chair) was two people: 755 of the day's 15,532 boxes. Now joined
  (`room_loop.one_each`; 60 of 60 right by eye). Night bars lowered in AutoOS,
  the Basement and the two cafes; Room 18's "chair tops" were a waste bin.
* 21 Dec 22:40 AC units: every calibrated camera's day replayed, 50 units, the
  running and off frames looked at by eye: right, but for 141 Finance Room. Its
  view check sat on the floor unit (asset 48), which technicians took off the
  wall at 16:03, so the split went unread. Checked on the fire sign now.
* 21 Dec 23:10, no round: rooms of several cameras. The page showed only the
  busiest camera, so a room whose cameras see different desks read too few:
  Basement 3, 5, 2, 6, 5, 4 at six moments where 5, 7, 4, 8, 9, 5 sat. Six
  rooms now add their cameras up, each its own desks (Basement, Marketing, Room
  17, Pantry, 141 Rooms 6 and 7). People counted in two rooms at once (through
  glass, or one table in two pictures) are counted in one: DL Department and
  Marketing, both ground floor lobbies, 141 MR 01. Marketing's old doorway zone
  hid three people at their desks since its camera was moved: gone. The days
  after this read higher in those six rooms than the days before.
* 21 Dec 23:11 round, on the new counting: 125 rooms, 107 MATCH, 17 FOLLOWING, 1
  FAINT, MISSED 0, GHOST 0. The page's red "silent" was the loop working out the
  Presence numbers between passes (up to 11 min without a beat): the heartbeat
  has a thread of its own now. The gates' unknown faces are read with the strong
  model by day too, every 40 min, not only at night.
* 21 Dec 23:41, names of desks: 24 people's named desk stood empty all week
  (seats changed; 141 Room 27's camera turned). 7 named where their face is, by
  eye right (6 at 141), 2 wrong names of the machines' taken back; 9 or so left
  for the review PDF in the morning. 23:51: faces from the cafes and halls as
  references too: 4 more at 141, right by eye, 1 more wrong name taken back (its
  person found two desks away). 141's office staff whose whole day is known: 13
  before, 17 after the first seven.
* 22 Dec 00:10: two causes behind "the desk shows them 22% of their day". People
  sit at another desk (Room 32, Learning Center, HR): each desk's day now has
  its own name (seat_days.py). And 25 people's face reference held another
  man's gate pictures: the directory photo now decides (113 of 901 out). Live
  naming reads the new references at once; the board from the next loop start.
* 22 Dec 00:25: a desk beside one's own, never taken at the same time and with
  one's own face, is read as theirs (7 places). 65 person-days of the last ten
  went from 1.9 to 3.6 h at the desk; 21 lost hours that were somebody else's.
  339 of 1,521 cafe and hall names of 14-21 Dec, given by the spoiled references,
  taken out: judged on every face in the picture (the first look read the
  neighbour's face in some), 32 of 32 sampled right to go.
* 22 Dec 00:25 round: of 125 rooms 107 the same, none MISSED, 7 GHOST (one
  person each, the Board Room two). 00:40: one cause found -- things that never move, scored 0.3 to 0.6
  as people now and then. 51 found by themselves from twelve days of notes and
  looked at one by one: a fire extinguisher in Admin Room (with a named desk grown
  round it), 16 digits of the pictures' own clocks, a snooker table's legs, leaves.
  `fixed_things.py` leaves out exactly those boxes from the loop's next start.
  Also looked at: 478 kept pictures of desks the notes call empty; somebody was
  there in about 3 of 100. People are away from their desks; the cameras are right.
* 22 Dec 00:44: loop restarted (one loop, one gate watcher; the night's work went
  on beside it). First pass 00:48: 125 rooms read, 0 unknown. Presence no longer
  opens on "0 seen today" after midnight.
* 22 Dec 01:15: every tab of both campuses opened at a phone's width (375 px): no
  error, two tables too wide (a colleague's comparison, the KE meters), both
  put right. New on Office use: "Cleaning by use".
* 22 Dec 01:35: five more people of 141-C/D have their desk. A face seen from
  above says nothing among 184 people; among the few of its own room it does. The
  room comes from the attendance machines' punches of November beside what the
  room cameras counted those minutes. Right on 31 of 32 desks already known.
* 22 Dec 01:50: about 60 desks in use have one person sitting at them day after
  day whom the camera sees only from the side, so no photo matches. For each, the
  five likeliest people (by that face and the room) on one sheet for Shamroze to
  pick from; the right one was among the five on 47 of 52 desks already known.
* 22 Dec 01:52 round: of 116 rooms 111 the same, none MISSED, 4 GHOST, all outside
  at night: a guard sitting by 140-H's turnstile (the page was right, the check
  missed him), and three streets where the page was a pass behind. Nothing changed.
  141 Presence after the new desk names: hours known 49 -> 53 of 184.
* 22 Dec 02:10: Presence shows when each team is in together, weekday by weekday
  (140-H: Technology most on Mondays, GTM on Thursdays). Teams only, no person.
* 22 Dec 02:02 field audit: of 117 rooms 112 the same, none MISSED, 5 GHOST, other places
  than at 01:52 (lobbies, cafe stairs, 141-C genset: a guard's round, the page a pass behind),
  nothing repeated. The doctor called 141 Room 20's unit 'never read' (it is read through the
  lobby's glass, ac_from): doctor.py counts ac_from cameras now.
* 22 Dec 02:11-02:20 check_room --all (23 cameras with a detection): real people at 141 Room 22
  (at a laptop), 140-H's CCTV room, guards outside; the rest empty chairs in infrared (Marketing
  ch13, 141 Room 25) and bottles on 141 Room 7's table, which the page had already left out
  (drop_still): every one of those rooms read empty. No zone added: they are all seats or tables.
  Looked at and dropped: counting a named desk that is no longer read as an empty home -- 39 of
  those 63 people still sit at it by the seat notes.
* 22 Dec 02:40 ac_trust: AutoOS ch10 was 'refused, the camera has moved' on 29 of 45 office
  pictures of 21 Dec -- it had not moved (by eye, 12:29 against 13:03): its left unit is refused with
  the lamps on (meant) and its back unit's open louvre has no light in view, so neither answered.
  A unit whose own view matches now makes the picture 'unread', never 'moved'. 21 Dec again:
  only 141 Room 27 (camera swapped) left.
* 22 Dec 02:45 141's 71 'not seen by any camera': 61 punched on most of the machines' last ten
  working days (to 2 Dec), and all but four have a photo and a reference -- yet December's 2,663
  unknown faces at 141's turnstile put them first hardly ever (21 of them ever, mostly far under the
  bar). The turnstile keeps ~140 faces a day for ~230 people: their faces are not caught, not
  missed by the match. The page now says so ('came daily to the machines' last day, no face caught
  since': 58) apart from those HR must account for (13). The lever: a face-height camera there.
* 22 Dec 02:55 141-C Cafe at full size (since 21 Dec afternoon), its kept frames 14:23-23:47 by eye:
  tower 3's lone 'running' at 19:46 and 19:56 is real (its louvre open, shut at 19:31 and 20:12);
  tower 4 open 14:23-17:03 read 'running' or unread, its 3x5-px light at the line on two frames --
  never an off it did not see. Nothing changed. Now only 141 Room 20 has an AC running (by eye, yes).
* 22 Dec 03:46 round: of 123 rooms 112 the same, none MISSED, none GHOST; 8 FOLLOWING and 1
  PASSING (the page a pass behind somebody walking), 2 FAINT. Nothing changed.
* 22 Dec 04:30 the night replays stop at their time limit every night (140-H near 16:50 of 21:00 since
  17 Dec): e60ebdb reads each half hour first, then quarters, then the rest, from the next night.
  140-H Presence after 21 Dec's replay: whole day 25, hours 98, now and then 13, not seen 3 (of 139).
  Gate counting since 00:00 for its first whole day. Hosted page health ok. Free memory 0.8 GB with
  the 141 replay running (2.3 GB): no extra replay started beside it.
* 22 Dec 05:46 round: 110 the same, none MISSED, 5 GHOST (Commons, 141 Lobby 1st floor, AutoOS,
  H Backside, P1 Parking) -- all five turned occupied at the 05:44 pass and empty at 05:54: AutoOS's
  05:40 picture shows a real person at its door, the rest the guards' dawn round, held by the
  10-minute after-hours hold. None from the 02:02 or 03:46 rounds. Nothing changed.
* 22 Dec 07:46 round: 109 the same, none MISSED, 3 GHOST. 141 Admin Room (3 real people at 07:35, gone
  by 07:45) and 141-C Cafe Pantry (an office boy at 07:37): the page a pass behind. 141 Room 26 ch10: a
  jacket over a desk chair scored 0.53 at 07:50 -- at that chair 1-8 times a day since 15 Dec, a desk
  people use, so no ignore zone; fixed_things takes it if it keeps coming back. Nothing changed.

* 22 Dec 15:00 round, a working afternoon, by eye: of 125 rooms 83 the same, 1 MISSED, 9 GHOST. Seven of
  the ten were people coming or going; three were not in the room: a pool-table leg (Gaming Area ch 2), the
  skyline (Solar Array ch 31), people behind glass (H Ground Floor Lobby xvr3 ch 10). 14 agreeing rooms
  counted by hand: 10 exact, 27 of 30 people, in use or empty right in 13; one desk in 141 Room 21 missed
  all day (from behind, dark on dark). 42 AC readings, none seen wrong; 141-C Cafe's tower 5 ran unread.
* 22 Dec 19:36 zoned after two weeks of notes laid over each spot: those three, 141-C Cafe's wall mirror
  (243 boxes) and Admin Room's CCTV screens (7). Basement's desk by the plants counted by ch 25 now (78
  passes in four days against ch 23's 42). Tower 5's light box moved 2 px: 1.15-1.19 lit, 1.01 at most on
  113 shut frames. The gym's hours 14:55-20:05: the clock is 136 s fast. Loop restarted 19:36.

* **22 Dec, 20:45.** The watchdog is in Windows' Task Scheduler (Shamroze's yes): left a healthy loop alone, and
  started one for real. The 20:35 alert for 141 Room 32 (green carpet) was right by eye (display lit, flap open in
  every frame from 19:16), but its light line, 32, lay on the lit display's own evening reading (30.4-36.1), so it
  came and went: 25 now (dark 20.0 at most over 2 days). An alert is looked at again before it goes.

* **22 Dec, 20:50.** The first pass after a restart emptied 23 rooms (usually six or seven): "two passes with
  nobody seen" was forgotten over a restart. Kept now; the next restart has it. Popular times on the Office use
  tab: Prompt Cafe fullest 14:30-15:30 (about 11), 141-C Cafe 14:30-16:30 (about 15), the gym 20:00-22:30 of the
  hours watched.

* **22 Dec, 21:30.** Shamroze's idea: a room's own last four weeks say whether anybody comes back when it empties
  (come_back.py). Said "done" 175 times on days it had not seen: 18% came back. The alert goes after 10 minutes
  there, not 45. Who had left by the gate was tried too and does not help. 141 Room 32 (green carpet)'s AC, told of at
  20:35, was seen off at 21:21.

* **22 Dec, 21:50.** The restart at 21:23 emptied no room falsely (23 the time before). When rooms, floors and
  departments empty for the day is on the Today tab (closing_time.py): HR Room about 18:40, by 19:00 on 8 evenings of
  10; AutoOS about 22:10; 140-H's ground floor half gone by 21:30. Each room gets one blurred picture once it has stood
  empty 15 minutes (closed_view.py).

22 Dec, 23:00 (the AC estimate against the meters)

* The first floor + cafe meter: 254 units on 12 Nov, 132 on 17 Dec, as many people in. Our estimate of its ACs
  stayed at 125-140, more than the meter itself at weekends: every AC no camera reads was taken to run at half
  its rating in December as in November. Now by the day's heat, fitted to both meters apart (0.112 and 0.114 of the
  rating a degree over 20 C; `day_heat.py`). A usual day at 140-H: 227 kWh before, 96 now, of the 175 a day
  its two meters read from the grid; 141-C/D 132. The waste was never in it: only units a camera sees.
* One bill had two names: "Dec 2026" on Savings, "Nov 2026" on Energy (7 Nov to 7 Dec). Both Nov now.
* Read through at 140-H: Office use, Who comes when, Empty time, Energy, Savings: nothing broken.

* **22 Dec, 22:30 (a night of my own).** Each room's AC has one timetable now, on from / off by (ac_hours.py; it took
  the place of the cards of 13 Nov): HR Room 10:30-18:30, Basement 11:00-21:30, Marketing 10:30-22:00. On days it had not
  seen, the hours hold 88 of 100 hours people spend in 140-H's rooms, 86 at 141 (a fixed 10:00-20:00: 82 and 80). It is in
  the 3D's room card and the chat too.
* 22:13 audit, 125 rooms, the first with the new finder at this hour: nobody missed. Seven rooms the page still had in use
  (141 Finance Room, 141 Learning Center, 141 Lobby 1st floor, AutoOS, H Backside, H Basement Parking, Room 18) were empty
  by eye: whoever was there had left within the last two passes. A motorbike parked in the basement parking (nvr1 ch13)
  read as a person six times today, 0.26-0.58: no AC there, left as it is. Every detection on all 200 cameras at 22:23,
  by eye: 52 of 53 are people, the other is that motorbike -- no chair, no coat.
* The ACs a camera reads, every unit's own corner at 12:30, 16:00 and 20:00 by eye: "off all day" was true in the
  Basement, Prompt Cafe, Mosque, Reception, Learning Center and 141 Room 32: displays dark, flaps shut. Marketing ran, at 26.
  Still unread most of the day, flap open and no light in view: 141 Rooms 21 and 29, Room 18; 141 Room 27's camera is
  swapped.

## 22 Dec, 23:10 (last week's waste, read by this week's rule)

* The Facility Manager's dearest item was 141 Room 20, "about Rs 11,585 a month". Its kept
  frames: from 21 Dec 09:00 to 22 Dec 17:30 the far split really ran with nobody in (display
  lit, flap open, 33 hours). On 18 to 20 Dec the near one's flap stood open with its display
  dark, and was written down as running: the rule until 21 Dec 13:31.
* 20 and 21 Dec's frames of every calibrated room read again by today's rule: Rooms 20 and 21
  were the only two much out (47 of 52 looks "on" then, unread now).
* So rows from before the rule are read as they would be now (`ledger_data.old_flaps`): an
  empty room whose units are all read by the flap was "unread", not "on". The two cafes keep
  theirs (looked at beside the recordings, 15 to 17 Dec). The rows in the database are as they
  were.
* 15 to 21 Dec, waste seen: 141-C/D Rs 4,293 -> 525, 140-H Rs 1,575 -> 1,173. This week beside
  last is like with like again, on every page and in the Monday mail.
* The Facility Manager tab showed three error boxes, and its buttons did nothing: a cache
  decorator left on it when a function was moved in the morning. Fixed, with a test that no
  cached function draws. "People in, AC off" is no fault on a day under 24 C.

### 22 Dec, 23:35 (the rest of the pages, read through)

* "In the office" had the street in it. 140-H's "Entry Area" (nvr1 ch 1) looks at the
  road before the gate, the guards under their umbrellas: 3 to 5 people an hour of the
  day. Two of 141 Main Entrance's three cameras (cd_nvr1 ch 17, 21) are the road before
  that one: 3.9 at an hour with 2.6 at the turnstile. Both are outside now ("141 Street
  by the Main Gate" is new); loop restarted 23:13. The past days' rows are as they were.
* Camera health: "240 dropped out this week" was the whole four weeks; this week 2.
* Today: "10 people in 16 of 62 rooms" -> "in 10 of 40 rooms" (the street, the car parks
  and the plant are no rooms). A face named hours ago no longer asks HR for an export.
* One room: a usual day "05:10 to 21:37" for the Board Room began with whoever was still
  in after midnight; now by the AC timetable's measure (11:30 to 20:30).
* The issue register: 58 "open now", 27 of them not found any more. One nobody took up
  is over after three looks at its own campus without it, and opens again if it is back.
* Five tests' check() passed whatever came when it was given "came, wanted" (a tuple is
  true). It compares now: two expectations had gone stale, the code was right both times.
* Read with no error box, no nan, nothing off the side: every tab of both campuses but
  the ones behind a password.

## 23 Dec, 01:20 (the night of 22-23 Dec, first half; Shamroze: "full control tumhare paas hai")

* 141's gate had more out than in: people stop at the turnstile with their card or stand behind the guard, were
  lost there and went on as somebody new, first seen past the line -- 1 of 9 who came in. The bar has a memory now,
  and one person out over both lines is one OUT. Two recordings it was not fitted to: 79 of 83. Running since 00:48.
* One person counted twice: a head, an arm or a back boxed inside the box of the same person with the chair. 159 on
  22 Dec; 126 pairs looked at, all but five or six one person. Any box wholly inside another is the same person now
  (docs/truth.md). The 24 pictures counted by hand: nobody lost.
* People beyond the glass were counted in the room: AutoOS (the play area, 36 of 236 looks after hours had nobody
  else), 141 Finance (its corridor and the cabin, 20 of 303), MR02 on the 2nd floor (23 of 242), 141 MR 02 (5 of
  139), 140-H Reception (the garden). Zoned. All 46 AC cameras looked at with a week of boxes on them: at the Mosque,
  Marketing, the IT store and MR01 whoever is by the edge is really in the room.
* The 3D said "Live" over counts hours old when the loop was silent. It says how many places are read now, or "Not
  live".
* The faint ones' second look counted on a full day: 30 of 48 are people. It stays (docs/truth.md).
* The ACs, 22 Dec, every calibrated unit's "on" and "off" by eye, 57 pictures: none wrong. 8 units ran (Finance,
  Room 20's far one, Room 26's two, green carpet's right one, the cafe's towers 3 and 6, Marketing's Kenwood).
* Zones and the one-box rule are read by the loop at its next start: after the night jobs (~06:50).

## 23 Dec, 03:10 (the same night, second half so far)

* Hours at a desk were a third too short since 7 December, and nothing had said so. Found by looking at named desks'
  pictures by eye. The rules of a day lean on one pass touching the next; the loop had come to need 3-4 minutes
  between two, so each look stood alone. Fixed (progress_data.BETWEEN, BLINK), measured blind (docs/truth.md). Also
  settle.py: somebody in full view whose box's foot lay off the desk's point. The hosted page follows from the
  loop's next restart; finished days are worked out again once then (a few minutes).
* A pass had batches of ten rooms and each ended with its slowest camera (one took 57 s): 160 of a pass's 490 s by
  day. Now a room is counted as soon as its own pictures are in. Tried on the real cameras: 201 of 201 answered.
  To see in cycles.csv after the restart.
* rooms_dashboard.py in parts, let_pass.csv, "Who sits where" mended, every tab of both campuses opened: none broken.
* The night's replay sat on 4.5 GB: from its next start one copy of the face network and six pictures held, not 63.

## 23 Dec, 03:40 (every tab on a phone's width)

* All tabs of both campuses opened at 390 px and looked at; what was wrong is put right:
  - "Who comes when" said the day started at 3 in the afternoon: rooms in use past midnight were last night's all day.
    Now 140-H first in 7:23, half the rooms by 10:21 (22 Dec).
  - Three places still priced every empty minute at full power (Rs 9,666, Rs 81,646, Rs 70,578): now what the cameras saw
    run, Rs 1,011 (140-H) and Rs 1,126 (141-C/D) in seven days, and hours only where no camera reads the AC.
  - Red "17 rooms worth a look" beside "All clear"; "107% worse" on Rs 14 a day; good cameras' rooms named in red.
  - The 3D's chip counted the street among those inside; its panel lists the dearest places first.
* Units in view and still not read: 9, each seen from behind or from the side (ac_camera_audit.md says why): nothing left
  to calibrate from these views.

## 23 Dec, 04:00 (the Presence report card)

* The card set the machines' days (to 2 Dec) beside the desk camera's and read the difference as the person's: 66 of
  213 people at 140-H "coming in later lately", 59 "leaving earlier", 53 "hours falling, worth a talk". With each
  person's days shuffled the same rule says nearly as many: luck. The three signs are out; everybody is measured one way
  and set beside those measured the same way; a desk seen empty is no day missed.
* The card's times are now the list's; long names keep their star on a phone; the comparison and the day's figures lie
  in two columns there.

## 23 Dec, 04:25 (what they do at the desk)

* 80 desk pictures judged blind beside the loop's own reading of the same moment: "on the phone" right 8-11 of 32,
  "talking" 9-15 of 24, "computer" only whether the camera sees the screen. It was a fifth of the score and a "weak
  point" on the cards. Out of the score, the card, the lists and the CSV, and the loop no longer reads it
  (`progress_data.AT_DESK_READ`); presence is attendance and desk, half each.
* YOLO26m tried for it: 13-15 of 35 phones in a hand. A phone is in a hand in 2-4 looks of 100: too rare to say of one
  person. Not built.
* `fm_issues`: what the CEO view does not ask for is no failure in let_pass.csv.

## 23 Dec, 05:00 (the blur)

* The blur left two spots of EVERY picture alone: the AC spots of one old conference room camera (ac_config). In 240
  kept pictures 47 of 904 screens lay there and stayed clear, one near the middle of the picture. People were always
  blurred. Now only the picture's own running AC is kept (`keep=`), and 1,625 of 1,626 boxes the old blur drew are covered.
* Faint people (0.10 up) are blurred too; until now somebody the loop counted at 0.18 could go out clear. And one person
  was found by eye whom neither network saw (white cap, dark clothes, dark chair, 141 Learning Center): an open laptop
  with nobody found at it is blurred with the seat round it.
* YOLO26m alone in the blur's place was tried: some ten real people of 370 clear. Not done. YOLOv8s runs on the graphics
  instead, OSNet by OpenVINO (cosine 1.000000 of 96): PyTorch is out of the loop, 0.4 s a picture against 0.8.

## 23 Dec, 05:40 (the chat; faint people at night)

* The chat put 25 of 68 questions typed his way to the wrong answer ("abhi kitne log hain" gave the bills). Now 65, and
  of 45 written afterwards 33 at the first try, 40 after mending. Three finance rooms: it asks which. Its "last reading"
  was five hours early (UTC).
* At night a faint box alone in a room was a chair, a bottle or a plant 61 times of 70 (docs/truth.md): not counted any
  more until somebody is plainly seen there. In the loop from the next restart.

23 Dec, 06:35 -- every tab opens in half the time or less. Streamlit's "magic" rewrote the script's 9,800
lines at an opening (over a second, and the page uses none of it): off in .streamlit/config.toml, and test_dashboard.py
looks that it stays off. Each room's two days are cut out of the table once, not three times a room (`room_facts.
room_rows`), and "Who comes when" works a room's day out once for the table, the window and its department
(`day_story._rows_of`, `kept_days`). On this laptop, opened again: most tabs 2.4-3.5 s before, 1.1-1.5 now; "Who comes
when" 6 s before, 2.5 now. The same answers: 1,270 room-days and 127 rooms, none different.

23 Dec, 06:25 -- a cold front door, on this laptop, 22 s before and 11 now: one line to the database instead of nine
(`db_line.py`; on the hosted page, an ocean away from it, that is most of the wait), the AC ledger's and the machines'
sums over plain lists (513 room-days and 435 people, none different), rooms.yaml parsed once. The month's rows
(139,000, six seconds, read three times over for tabs that asked for 8, 21 and 28 days) are one, kept on the disk up to two
days ago: 0.9 s.

## 23 December 2026, 06:50 to 07:40

* Everything on one page for whoever goes on: HANDOFF.md, "ABHI KAHAN HAIN"; the tools that open the page and run the
  tests are in `checks/`.
* Which rooms were unlike themselves, 9 to 22 December: 9 of 1,184 room-days. 141 Room 21 on the 22nd was the finder's
  fault (somebody from behind, dark on dark, all day; read empty): not to be mended by any reading, the camera needs
  another angle. Its AC is not read, so no rupees came of it. Such a room is an issue of the AI Facility Manager now.
* An office about to be read empty by day is put to YOLOv8s too, at 0.55 (docs/truth.md): one such reading in fifty was
  wrong. In the loop from its next start.
* PyTorch out of the night's replay as well. A room's minutes laid out three times as quick (1.4 -> 0.4 s a campus pair).
* "Ways to save": the ACs that ran while it was under 22 C outside, 97 kWh, about Rs 7,100 in 22 days.

## 23 December 2026, 08:30 to 09:00

* The night's jobs ended; the loop restarted once, everything of the night is live. A pass waits 74-95 s for cameras
  (114-159 before), the loop holds 1.7 GB (2.8 before).
* `verify_live`, every room, 08:38: 103 agree. 10 "ghosts" were people who had passed minutes before (scores 0.54-0.94), the
  one "missed" a cleaner who came in between two passes. No real fault.
* 140-H Board Room and Old Finance Room, said to be far emptier than ever on 22 December, on their recordings: they
  really were. People in the garden were counted as in the Board Room through its glass: zoned (from the next start).
* One person alone in a room: right for 97 looks of 100 (docs/truth.md).

## 23 December 2026, 09:15 to 10:00

* The front door by day: "First in 5:00 morning, Wellows" was the night's own people changing rooms, and "last out yesterday
  11:37 night" left out the 8 still in at midnight. Tried on 13 days of both campuses: never once right. Now "First 10 in"
  (07:06-08:40 on working days at 140-H, 06:53-07:49 at 141-C/D) and "Most gone yesterday" (21:35 and 22:08 on Tuesday, 8
  and 19 still in at midnight).
* 141 Room 20: its AC on for 28 hours in an empty room, 21-22 December. True: display lit and louvre open in every picture.
* The water tank's board: not one answer since 10 December; its address is on a network the laptop is not on.

## 23 December 2026, 09:50 to 10:05

* K-Electric's "November" bill is 7 October to 6 November; the page read it as 1 to 30 November, so the bill under way stood
  beside the wrong month of 2025 and 2024: 47% and 57% less, where it is 41% and 8%. Every page, the chat and the Monday
  mail now go by the days a bill really covers.
* The November bill was only in campus_bills.csv, December's only in the database: each now fills the other. The CEO view
  foretold Rs 11 lakh for 140-H's December bill, which had come at 7.4; it now gives January's by the meters, 5.4.
* `verify_live`, every room, two rounds: 105 agree, nobody missed, two passers-by.
* A second word on Slack at the peak about an AC still running: written, off, waiting for Shamroze's yes.

## 23 December 2026, 10:05 to 10:25

* 10:01, let_pass.csv: `remembered` failed on a room. The night's new rule and the day's kept different things on a room under
  one name, `sure_at`; from the first pass of office hours every room with somebody in it would have failed. Put right and
  the loop restarted at 10:04, before that pass had begun; a test now goes from night to day and back.
* `verify_live` stopped by day at an office YOLOv8 alone saw somebody in: its box came in parts of a pixel.
* Camera health: the gym, shut to its camera 14:55-20:05, led the broken ones with 34 hours; those hours are left out.
  Five rooms of 141, silent 22-30 hours between 17 and 19 December, are "Well again".
* `verify_live`, every room, 10:19 to 10:28: 1 "missed" (somebody who came between two looks), 3 "ghosts": two rooms people had
  just left, and Room 26, where somebody does sit against the light and only the loop had seen them. No real fault.
* 140-H has 61 rooms on every page now (a recorder's three dead channels were a row of their own on some).
* 10:40, the first forty minutes of office hours: of 192 camera looks with somebody in them, 17 rest on a faint box or the
  second finder alone. Seven of those in 141's offices were looked up in the recordings: Rooms 22, 24, 28 and 7 (two cameras)
  had somebody sitting there, 5 of 5; Squat Wolf Rooms 0 and 1 could not be looked at (that recorder gave no recording).
  Passes 7.4 minutes apart (12.8 at the same hour the day before); the gates 5.0 looks a second.
* 11:00, Shamroze of the CEO view: "ye amount 7 din ki hai?" The big figure was seven days', the three under it a month's
  (six days times five: 4,590 for one unit left on once). They are the same seven days' now: 920, 550, 360 of 2,200.
  Worked out again from the raw readings by another way: Room 20 26.6 h x 1 kW x half x Rs 67/81 = 918; Prompt Cafe 7.3 h x
  2.2 kW = 550; Mosque 9.4 unit-hours x 1 kW = 363. An hour of a 1 ton unit is Rs 34 by this, Rs 67 to 80 were its
  compressor never to rest: half is what fits the meters, and only a meter on an AC would settle it.
* 11:10, "ese to har digit shak mein hai": the week's rupees added up again from the database's own rows by other code:
  Rs 2,173 against the page's 2,200, room by room the same (140-H 1,033 / 1,030). 140-H's next bill by hand from the two
  meters' readings: Rs 5.31 lakh against 5.4. What was wrong was the telling: a month's guess per room on three pages (CEO,
  AI Facility Manager, the 3D's problems), and Room 20's one run of 27 h told of as "again, 2 days". All three say what was
  spent, and in how many hours, now. How right each figure is had been checked; whether two figures on one screen are of
  the same days had not.
* 11:45, "mujhe bharosa nahi hai ab ... sab number aik bar visit karo": all 38 pages of both campuses drawn as text and
  read, then 87 figures added up a second time from the raw rows by other code (`checks/tally.py`). People, rooms, the gate,
  hours of people, the week's rupees by room, meters and bills agreed. Seven did not, and all are put right: "could save" had
  a second meaning on the front door (2,244 against 2,200); "7 days" was six and today on three pages (1,011 / 914 / 1,032);
  "of 46 units" left out the rooms with no camera (58); 140-H's bill to come was priced at the level of four weeks when use
  had fallen: Rs 4.74 lakh, not 5.42 (tried on the days already read: 10-15% out against 27%). Also one thing told two ways:
  an AC's hour (Rs 67 / 34), a room's evening (HR Room 9:43 at night / 6:40), "47 in, the busiest so far 45", the panels'
  "not bought from the grid" beside half of it. My own sum was wrong five times too, each time in what I took a word to mean.
  The rupees stay an estimate: the adding is right, whether a unit draws half its rating no meter has said.
* 12:10, the chat answers two more questions he kept asking here: which rooms waste the most AC (five, dearest first, each
  with a blurred picture that opens at a tap: Room 20 Rs 920, Prompt Cafe 550, Mosque 360, as on the CEO view), and what is
  watched: 140-H 61 places by 93 cameras, 23 of 58 ACs read; 141-C/D 65 by 107, 29 of 85. Nine pictures looked at: five show
  the unit running with nobody in, four the room as it last stood empty (their waste is older than the three days of frames
  kept). A question in Hindi letters, as his phone writes when he speaks, was not understood at all until now.
* 13:20, why the board took 50-100 s after every pass, and a fault found on the way: 136 of 2,295 kept days of people were not
  what the same files give (a day at a desk out by up to three hours). A camera's people are shared out among all its
  desks, the desks moved every hour with today's notes, and the kept days did not know. Desks are now found from finished
  days only, a kept day names the desks it leaned on. 546 days kept through a change of desks: all as worked out afresh.
  And each file is read once a board, not once a person: 43 people's board the same to the last figure.
* 15:05 loop well (126 rooms a pass, gate 5 looks a second), `checks/tally.py` 87 of 87 the same. The board works out each
  person's today once, not three times (`progress_data.day_line`): a quarter less time, every answer the same.
* 23 Dec 17:20, resume check. Loop fine; `verify_live` 16:39: 126 rooms, 12 to look at, one of them real: "141 Room 24: page
  empty, 4 seen". Looking at the emptied rooms' pictures the same hour: 141-D Squat Wolf Room 2's was the recorder's own
  card, "HIKVISION" on black. So (1) a flat picture is a camera not read, never an empty room; (2) every camera of both
  campuses (197) held against an older picture of itself: cd_xvr1's ch 11 and 12 had changed places since the weekend of
  19 December, no other; rooms.yaml put right, their one zone with them; two desk names on the old view let go (nobody had
  sat there since 9 December; people/desk_moves.csv has them); H Smoking Area's zone lay on the garden path, now on the
  tree trunk alone; cd_nvr3's eight channels with no camera are no longer asked for; (3) `view_check.py`, a night job.
* 23 Dec 17:30. Loop restarted 17:07 with the kept days worked out beforehand: passes 345 and 384 s, Squat Wolf Room 2
  "unknown", Room 24 empty by eye and on the page, 190 small views kept. Then the presence cards: a named desk's finished
  day under 30 minutes no longer counts as its owner's (188 such days since 3 December; their first sight was 3-7 h off
  the person's usual). 90 of 378 cards changed; against the machines' own times (to 2 December) the usual time in went
  from 1.11 h off to 0.73 (41 people nearer, 8 farther). Bars of 15 to 120 minutes tried: at 30 the hours are the machines'.
* 23 Dec 18:50. The board between two passes took 40 s by itself and 60-90 beside other work. A third of it was asking the
  disk whether files had changed (the antivirus answers each); a past day read its passes anew for every person; the
  rows went one at a time, twice over, 11 MB. Now 14 s and 1 s: old code and new put side by side on 162 people of today
  and of 17 December, and on 5,464 kept days: not one figure differs. Loop restarted 18:43: 126 rooms in 355 s, the
  board (with a past day and five hundred photos drawn once) 33 s. After dark no camera but the unplugged one is flat.
  The act-now picture seen for the first time in its new blur: 141 Room 20, 18:31, its split running, nobody there.
* 23 Dec 22:15. "Ask the building" in the 3D. Tried in a real browser at a laptop's and a phone's width: 14 questions in
  English, Roman Urdu and Hindi letters, the way to each of 140-H's 61 places (57 have one, 1.4 s for all of them; the
  roof's three and the skylight have none), the round of 8 rooms on four floors, a way walked to its end, an AC put off
  while its card was open. On the page's real data: 141 Room 20, AC on with nobody in for 2 h 23 min, Rs 40 an hour.
* 23 Dec 22:50. Every camera looked at once at night with the new finder: 189 answered; of its 29 boxes 24 were people, 3
  things in the street and the parking, 2 could not be settled; no office room had somebody made up. `check_room --all` held
  every picture till its end (a gigabyte beside the loop): now one batch at a time. cd_nvr3 refuses a camera now and then.
* 23 Dec 23:21. "Cut the bill" in the 3D. Its sums in the browser against `cut_bill.saved`: 312 settings a campus, none differs.
  On the real page, both campuses, laptop and phone: opened by the chat's link in 18-31 s, no error. Found on the way: 140-H's
  December bill was typed without its MDI, which had hidden the peak lever and priced a unit too high; now neither happens.
* 24 Dec 06:10. "Against last week" (CEO view, Savings) set seven days beside six: Rs 810 for 925. `TWO_WEEKS`; the tally counts the days now.
* 24 Dec 07:00. The 3D of 140-H new: joined drawing, sky and trees, the rooms after his photos, sixteen different people. On the
  laptop the whole building went from 67 ms a frame to 17, 2,824 draws to 298; the walk as before (17). Not measured on a real
  phone. The thirteen photo patches are from his own phone photos of 10 and 14 December, bare surfaces, each looked at full size.
* 24 Dec 11:20. The 3D would not open on Shamroze's phone: every place of 140-H was built and joined whether looked at or not, 390 MB
  and rising. Now a phone keeps what is on screen: 200 MB and steady over all floors and the walk, its pictures 171 -> 54 MB. All
  tests, "Ask the building" and the walk with its stairs at a phone's width; his own phone is still to say. C: 4 -> 10 GB free.
* 24 Dec 12:15. Seven games in the 3D of 140-H. A robot plays each level to win and to lose; three could not be won by anybody (the
  basement read as behind walls, a way map of the wrong floor, a garden outside the measured box) and can now.
* 24 Dec 14:00. Two more games (Seed Round, Unresolved), the pitch game slower and with real companies, the name Recharge Hour, all on the
  small site too. Found on the way: whatever a person held in a game hung beside the other hand (the 3D is mirrored, the hand was not).
* 24 Dec 15:10. The games' film a second time: he refused the first (a fire that looked fake, no voice). Story and an English voice first,
  his yes, then pictures: a stage of our own with people as shapes against the light. One's own colours at 2-5%, their shine at a fifth,
  the round shade under the feet off, and nobody looks like a doll any more.

## 24 Dec, 16:20 -- the shared 3D on a phone

He opened campus140h.vercel.app on his phone and the whole phone stood still. Measured as a slow phone (the processor held
to a quarter): the page built the whole building before the list of games showed, one block of 2 to 4 s after another, and a game
drew 95 kinds of shader (now 39 to 47), each three.js's full physical one. Now: the list of games is the first thing there with no 3D
at all; a tapped game makes only its own floor, a place at a time (longest standstill of the first game 4.4 s -> 0.8 s at that
speed); a short light, no reliefs, 30 pictures a second at most. All nine opened by a thumb's tap and won by the robot, the
walk, the floors and the computer's page looked at. Live 16:14, opened from there and a game won. Not yet seen on a real phone. On this laptop the browser still loses its
connection to that site (ERR_CONNECTION_RESET; curl gets it whole): the office's line or Kaspersky, not known which.

## 24 Dec, 16:40 -- the resume check

* The loop passes. `checks/tally.py`: 90 figures of the pages added up a second time, 90 the same.
* All 26 levels of the nine games won and lost by the robot on the phone's light way; the 27th, hide and seek's third, never ended: in
  a narrow place the guards were pushed back from the wall as far as they had stepped, all three for good (before today's change too).
  Mended (`go` in hide.js), and a guard who gets nowhere for four seconds takes another way: 54 runs of its three levels, all as they should.

## 24 Dec, 18:55 -- the resume check

* The loop passed every 11 to 13 minutes; restarted once at 18:53, so that `seats/asks` begins (what cd_nvr3 answers when it gives no picture).
  To be read on Monday 28 December: until then the office is shut.
* The two night boxes left open on 23 December are settled from five nights of seat notes: people passing, nothing that stays.

## 24 Dec, 22:40 -- an AC that ran all night in an empty cafe, and nobody was told

* The technician found it, not we. Prompt Cafe, the General beside the screen: flap open from 23 Dec 17:25 to 24 Dec 07:23, the cafe
  empty for about 10 h 50 of it. Since 21 December an open flap whose light no camera shows was "unread", and unread was silent.
* Both Generals there are read by the flap again (`flap_runs`): three days of kept frames, on only while they ran, off always shut.
* For the other flap-only units: `flap_watch.py`, "AC looks ON, please check". On 22-24 Dec it would have spoken of 141-D MR01 (its
  flap open without a break since about 14:00 on the 23rd, the room mostly empty: to be checked by hand) and a few times of Reception,
  Wellows, 141 Rooms 6 and 32. Each unit looked at shut against open: three left out (141-D MR02, 141 Room 29, Room 17 ch 3: light, a
  curtain, people in the box), MR01 given a doubt between.
* `empty_hours.py`: Shamroze's weekly report on Slack, Mondays 09:00, first on 28 December. The minutes of 22-24 Dec in it were put in
  by hand from the kept frames.

* 26 Dec 13:00: the tally's three NO looked into (two its own, one the page's: many rooms' hours said in days). One smeared
  picture had closed a running AC's alert: an off is believed at the second look now. 141 Room 20 cooled empty since Wednesday.
