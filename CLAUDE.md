# EnergyCam — notes for Claude

Existing CCTV, used to see which rooms are empty while their air
conditioners run, on two Disrupt campuses in Karachi. Owner: Shamroze.
**Talk to him in short Roman Urdu, step by step, one command at a time.**

**"Pending kaam batao"** = answer from `HANDOFF.md`'s "PENDING KAAM" list (top of the file), in
order, and keep that list current.

**A new session starts at the top of `HANDOFF.md`, "ABHI KAHAN HAIN"** (23 Dec): what is running, what waits, in
order. Keep that list current and push it with each piece (his ask: when the credit ends, the next session goes on from
there). `checks/`: the tools that look at the page and run every test (`python checks/run_tests.py <folder> 6`).

**13 Dec 2026: section 00000 of `HANDOFF.md`**:
the 3D walk's state, `walk_tools/` to check it, and the waiting phone-camera idea
(`docs/idea_phone_camera.md`). Before that, 2 Dec: section 00 ("START HERE") -- what runs by
itself now (night_jobs.py from the loop at 23:30), the open list (xvr3 offline first), the four
schedules to recreate and the prompt. (Before that, 1 Dec: section 0) -- the state, the
open items in order, the schedules to recreate and the prompt. (Before that, 28 Nov:) It holds the state, the numbers, the next work
in order and the prompt to continue. Then read `people/session_handoff/night_plan.md` (local) for what is
approved and open. On 28 Nov the pages were renamed "Presence", not "Productivity", and the star became
"fully observed". Each card now shows coverage minutes and why the rest was not seen
(`productivity_view.coverage` / `not_seen`). The real 3D twin waits on Shamroze's Scaniverse scans and
fire-exit plan photos in `twin_scans/` (git-ignored).

## What runs where

* **The loop** — `room_loop.py`, started with `run_rooms.bat --evidence --alerts` in an
  Anaconda Prompt on this laptop. Reads `rooms.yaml` **once, at start**: after
  any change to `rooms.yaml`, restart it with `restart_loop.bat --evidence --alerts`
  (3 Dec: --alerts mails Shamroze when a camera sees an AC on in an empty
  room, and again when it sees it off -- `alerts.Alerter(seen_only=True)`).
  Never start a second loop beside a running one (the rooms would be written
  twice). Each pass is logged to `cycles.csv`, and what took 5 s or more
  between two passes to `steps.csv` (`room_loop.timed`): look there when the
  passes drift apart. 22 Dec: 20 minutes between two, because every finished
  day of 284 desks and 163 people was worked out again each time. Now each is
  kept beside what it was made of (`progress_data.kept_day`,
  progress/day_memo.pkl) and worked out again only when its files, its desk or
  the code change; the past days sent to the hosted page are remembered over a
  restart the same way (`progress_track._made_of`).
  23 Dec: no batches in a pass any more (`room_loop.sweep`): a room is counted
  as soon as its own frames are in, at most twenty rooms asked for or held. A
  batch had ended with its slowest camera: 160 of a pass's 490 s by day. The
  3D's quick look has its turn after every ten rooms (`TWIN_TURN`).
  What a part of the loop catches and lets pass is a line in `let_pass.csv`
  since 23 Dec (`let_pass.note()`, first thing in every `except` that carries
  on; `python let_pass.py` lists the last day's); a place that fails in three
  hours of a day is an issue of the AI Facility Manager. So is (23 Dec) a room far emptier on the last
  working day than on any of four weeks (`office_use.fallen`: its camera may no longer see who sits there). Before, "Who sits
  where" had failed on every visit for weeks and nothing said so. A new
  `except` in the loop: call it (test_let_pass.py looks).
* **The dashboard** — `rooms_dashboard.py` (`run_dashboard.bat`), also on
  Streamlit Cloud for phones, which redeploys from GitHub `main` by itself.
  Front pages: `overview.py`; meters/analysis: `energy_view.py`;
  "Who comes when": `day_story.py`, `day_timeline.py`. Since 23 Dec its rules
  for a room (`grade`, `spell`, `slot_states`...) are in `room_facts.py`, its
  themes, door and top bar in `page_look.py`, the database's excuses in
  `db_words.py`, and the laptop's desk-naming pages in `desk_pages.py`.
* **Campuses** — 140-H (recorders nvr1, nvr4, dvr2, xvr3) and 141-C/D
  (cd_nvr1–4, cd_xvr1 at .77 = 2nd floor rooms 22–29; cd_xvr2 shares
  .59 with another device — an IP conflict, not a bad login: wait for IT
  to move it; .78 is XVR 3 or 4; the DVR is on 192.168.1.64).
  All on 192.168.67.x through the camera cable; the internet is the Wi-Fi.
  5 Dec: DHCP moved dvr2 (.74 -> .23) and xvr3 (.23 -> .86); 22 rooms
  read unknown for days and the loop locked dvr2 with xvr3's password.
  Now every recorder has `mac:` in rooms.yaml and `recorder_find.py`
  finds it by its network card (ARP + TCP only, never a login): a moved
  recorder is read at its new address (kept in recorder_hosts.json,
  local), and another card at its address is set aside, never logged in
  to. A new recorder: add its `mac:` (from `arp -a`). IT should still
  reserve the DHCP addresses.
* **Database** — Supabase. `DATABASE_URL` (energycam_app) writes;
  `DASHBOARD_DATABASE_URL` (energycam_dashboard) reads room history.
* **Detector** — people: YOLO26m on the Intel graphics by OpenVINO since
  22 Dec (`people_finder.py`, conf 0.25; the loop, verify_live, check_room,
  places_replay). Measured by eye (docs/truth.md): 67 of 71 people (YOLOv8s
  61), nobody made up in 354 night pictures, 0.2-0.4 s a picture. By day the
  faint ones beside somebody sure count too (`people_finder.faint`,
  `room_loop.with_faint`: 0.18, or sure in the mirrored picture, or 0.10
  where somebody sure was within 12 min; written down as 0.30); alone in a
  room a faint one never does. 23 Dec: an office about to be read empty by day is put to YOLOv8s too
  (`Finder.alone`, 0.55; 6 of its 8 were people). A room's `conf_after_hours` is read as 0.30
  at most (`night_bar`): those bars were for YOLOv8's chairs. Networks in
  `models/people/` (local; a new laptop: put yolo26m.pt there, `python
  people_finder.py --export`).
  The blur (23 Dec, `privacy_blur.anonymize`): YOLOv8 **small** on the graphics too (`Finder.things`,
  models/people/yolov8s_*; the same boxes as on the processor) AND YOLO26m's people from 0.10 up: neither
  alone finds everybody the other does. `keep=` is that very picture's running AC spots, the only thing never
  blurred for a screen (before: one old camera's spots on every picture, so 5 screens of 100 stayed clear).
  An open laptop with nobody found at it is blurred with the seat round it. People where the graphics
  fail: YOLOv8s on the processor (`privacy_blur.DETECTOR`, imgsz 1280), made only then: PyTorch is no
  longer in the loop (the body network `reid.py` runs by OpenVINO, models/osnet_ain_openvino).
  `ENERGYCAM_DETECTOR=yolov8s.pt` in `.env` goes back to it for all.

## Rules that are never bent

1. **No camera picture ever goes into git.** The repository is public and
   the frames are unblurred people at their desks. `frames/`, `evidence/`,
   `ac_survey/`, `pack_*`, `field_audit_*`, `*.jpg`, `*.zip` are ignored —
   still run `git status` before every commit and look.
   Shamroze's one exception (23 Dec, 23:35), for the 3D: textures of BARE surfaces (wall, floor, ceiling, wood, fabric)
   cut from his OWN phone photos and videos in `twin_scans/`, as `static/tex/photo_*.webp`: no person or part of one, no
   reflection, no writing or screen, no EXIF, each looked at full size before the push. Never from a CCTV picture.
2. **Credentials live only in `.env`.** Never print, paste, log or commit a
   password or a database URL. Never put one in a commit message.
3. Do not widen database grants; the camera machine's role stays narrow.
4. Do not change settings on the recorders, and do not retry a refused
   login (XMeye-type recorders lock the account).
5. Work on `main` (that is what `pull.bat` pulls). Run the tests before a
   push; push only green.
6. The 141 gym is ladies-only 15:00–20:00: its camera is never opened then
   (`private_hours` in rooms.yaml; `room_loop.fetch` and every tool honour
   it). Never work around it, and never keep a gym picture from those hours.
   The file says 14:55-20:05, not 15:00-20:00: this laptop's clock is set by
   nobody (136 s fast on 22 Dec, so its 20:00 was 19:57:44). Never narrow it.

Tests: `python test_room_loop.py`, `test_overview.py`, `test_energy.py`,
`test_dashboard.py`, `test_day_story.py`, `test_verify.py`,
`test_integration.py`, `test_audit.py`, `test_ac_detect.py`,
`test_meters.py`, `test_analysis.py`, `test_alerts.py`, `test_empty.py`,
`test_live_ac.py`, `test_floors.py`, `test_energy_rooms.py`, `test_seats.py`,
`test_ac_hours.py`, `test_seating.py`, `test_savings.py`, `test_progress.py`,
`test_places.py`, `test_faces.py`, `test_follow.py`, `test_management.py`,
`test_meeting_rooms.py`, `test_floor_intel.py`, `test_proof.py`,
`test_facility_manager.py`, `test_assets.py`, `test_wa_ops.py`,
`test_simulator.py`, `test_reports.py`, `test_chatbot.py`, `test_twin_watch.py`,
`test_tank.py`, `test_fire_drill.py`, `test_campus_bills.py`,
`test_mdi_watch.py`, `test_karachi_heat.py`, `test_save_ideas.py`,
`test_disk_guard.py`, `test_gate_count.py`, `test_presence_page.py`,
`test_office_use.py`, `test_fixed_things.py`, `test_name_check.py`, `test_people_finder.py`, `test_lights.py`, `test_trust_view.py`,
`test_gate_groups.py`, `test_ir_control.py`, `test_ceo_view.py`, `test_come_back.py`,
`test_closing_time.py`, `test_let_pass.py`, `test_settle.py`, `test_db_line.py`,
`test_kept_rows.py`, `test_tally.py`, `test_waste_view.py`, `test_view_check.py`, `test_day_rows.py`,
`test_ask_building.py`, `test_cut_bill.py`, `test_games.py`, `test_flap_watch.py`,
`test_empty_hours.py`.

Ask the building (23 Dec, night; two ideas he sent, "dono compile ... execute": a building you talk to, and the way to a
room as a line on its plan). `ask_building.py` + `ask_building.js`, a layer over the 3D as the fire drill is: it reaches
twin_rooms.js only through `window.twinScene` / `window.twinWalk` and is added by one guarded line in `twin_rooms.page()`.
* A question bar in the 3D of both campuses: five buttons (what needs me now, where is everybody, free meeting room,
  most AC waste, night round) or a room's name typed (Roman Urdu and Hindi letters too, by the chat's own words). The 3D
  flies there, the room glows, a card says what the cameras say now. Rules only, no AI; rooms only, never a person.
* Its figures are the page's: `rooms_dashboard.twin_ask` (the week by `energy_rooms.seen_week`, the round by
  `office_night`) and `twin_running`, sent every 20 s as `on` in `__twinLive`: a room's running AC in Rs an hour, its units,
  since when. An AC seen on in an empty room that a camera then sees off turns the card green ("Switched off").
* "Show the way" (140-H): from the Reception over the walk's own floors, walls and doors; the stairs are `st.ways()` in
  twin_rooms.js. The Cafe floor is reached from the FIRST floor's stair (Shamroze, 23 Dec); never by a fire exit, nor over
  the skylight. "Walk it" sets the walk's figure on the line. Metres are the plan's, minutes at 1.2 m a second.
* A link opens it: `?campus=140-H&view=3D&ask=Prompt Cafe` (a place's own name or a button's key, else nothing); the chat's
  room and AC answers carry one ("Show it in the 3D").
* To look: `python walk_tools/preview.py`, then `python walk_tools/ask_try.py <folder> [390] [ask] [way] [night] [walk]`.
  141-C/D has no way drawn (no walk there).

Cut the bill (23 Dec, night; his "value add wali cheez bana do, phir koi mazedar"). `cut_bill.py` (pure) + `cut_bill.js`, one
more layer over the 3D, added by its own guarded line in `twin_rooms.page()`; its figures are `rooms_dashboard.twin_bill`
-> `D.bill`. The last twelve K-Electric bills (or one) as coins before the building; four levers send them to "Saved": the
ACs' setting 22-28 C (taken as 24 now), solar (141's two roofs; at 140-H its own 64 kW, for the bills before October 2026),
no AC in an empty room (the week's share of the seen ACs' units), the peak under the sanctioned load.
* The sums are written twice, `cut_bill.saved` and `sums()` in the .js: change both; `walk_tools/cut_try.py <folder> [390]
  [141] [show] [prof] [nosums]` holds them side by side and takes the pictures (needs `walk_tools/preview.py`; /141 is C/D).
* Solar is what 140-H's panels made in their first whole month, by each month's own sun (`karachi_sun.csv`, Open-Meteo, came
  with `karachi_heat.py fetch`), at most half of a bill's units (`DAY_SHARE`); 140-H's meter behind them fell from 13,633 units
  to 7,237 in a year, they made 6,380. What panels cost is not in it, and the page says so.
* Everything is said as an estimate. A bill typed without its MDI moves neither the peak nor the rate.
* A link opens it: `?campus=140-H&view=3D&ask=bill`; the ask box has its button, "Ways to save" in the chat links to it.

The 3D, 24 Dec (three agents' work joined; `docs/twin_3d.md` says how each part is made):
* Drawn joined (`joinLot`): the still pieces of some twelve places are one drawing, so the whole of 140-H is 300 draws, not 2,800, and
  nothing is drawn while nothing changes. A piece that changes later says so (`joinAgain(place)`), one that moves has
  `userData.moves`, and whatever changes the picture calls `invalidate(ms)`.
* On a phone (24 Dec, his "mobile par chal hi nahi rahi": the page took 390 MB, rising, and the phone shut it; 200 now, and it stays there):
  what is on screen is all that is kept. Nothing is built ahead (`work`, `prebuild`); `letGo()`, at each change of view, lets go of the
  joined copies, the places, their people and the pictures only they used; the surfaces' photographs come with the first thing made of
  them (`surfNeed`), 512 wide, a relief 256, and are not kept twice. A new list that holds pieces of rooms goes into `letGo`'s `stay`.
  A phone that shut the page opens it lighter by itself the next time (`SAFE`), and asks first after a second time.
* Trees: `walk_tools/make_trees.py` grows them (`static/trees`, no download). People: `static/humans/people*.bin`, sixteen and the
  walker, `window.twinWalk.folk`; after changing them run `walk_tools/far_shapes.py`. None is a real person.
* Surfaces and furniture of 140-H from his own phone photos (`static/tex/photo_*`, rule 1 above) and drawn ones
  (`walk_tools/real_tex.py`). The sheets real / before / now are in frames/for_shamroze/real_rooms (local, never in git).
* To look: `walk_tools/preview.py` (TWIN_PORT), then `twin_shots.py`, `people_try.py`, `tree_shots.py`, `ask_try.py`, `cut_try.py`.

The games (24 Dec, Shamroze: games inside the 3D, so that people come to it): `office_games.py` + `static/games/*.js`, one more layer over
the 3D by its own guarded line in `twin_rooms.page()`; "Play a game" in the ask box, or `?campus=140-H&view=3D&ask=play`.
* `shell.js` is the menu, stars, sound (made in the browser), the floors' maps (`S.map`) and the way in and out; a game is one file with
  `start(level)`, and gives back all it made. Nothing of a game is fetched before somebody taps it. No name, no live figure, nobody of the
  office; stars stay in the player's browser. No weapon and no blood, nobody plays in the Mosque, the washroom or the gym (test_games.py).
* To look: `walk_tools/preview.py`, then `python walk_tools/games_try.py <folder> [390] [game] [level]`: a robot must win AND lose every
  level. A map counts heights from its own floor (`m.y0`), and floors have maps of different sizes: three levels nobody could win came of those.
* The menu is "Recharge Hour" (his name), nine games. Every end card has one true line of how a company began (`TRUE_ONES` in shell.js): his
  wish that everybody here, janitor or accountant, feels they could build one. A new line only if it can be looked up.
* `S.scene('floor:0')`, never 'outside', for a game on the lawn: the outside view builds nothing while a game runs. A person is drawn
  mirrored to the group a game moves (the whole 3D is): `S.figure` turns it back, so R is at -x of the group; eyes() says where a hat sits.
* The film (`walk_tools/games_film.py shoot | make`): 30 pictures a second, each four of the game's own steps over one another, cut on the beat
  of music made there; its two own scenes are `walk_tools/film_scene.js`, never on the page. EVERY=15 / LOOK=15: small sheets to choose by.
  The second film, told by a voice (`walk_tools/film_two.py`, `film_stage.js`): story and voice first, his yes, then pictures. People in
  it are shapes against a light, never lit from the front: that is what stopped them looking fake. PART=a:b makes a piece by itself.
* A phone (24 Dec, evening; his stood still, the whole of it, on the shared page): `LITE` in twin_rooms.js gives it a short light instead of
  three.js's full physical shader (two colours of sky and floor, `AIR` / `T.air`, no reliefs, a shadow in four looks), 30 pictures a second at
  most, fewer points where it cannot keep up; a game's floor is made a place at a time (`S.make`) and nothing is drawn until all is ready
  (`st.hold`). The small site opens on a phone as a plain list of the games, no 3D before a tap (`START` in export_3d.py, `__twinGate`).
* `walk_tools/export_3d.py <folder>` makes the small site of the 3D and its games alone (campus140h.vercel.app, the repo Campus140H): no
  company's name, no live figure, no ask box.

Every camera's view (23 Dec, 17:00; `view_check.py`): 141-D Squat Wolf Room 2's camera was unplugged, its recorder went on
answering with "HIKVISION" on black, and the room read "empty" for days; and two cameras of 141's 2nd floor had changed
places on cd_xvr1 since the weekend of 19 December (ch 11 and 12: the corridor's people counted in Room 24).
* `no_picture`: a frame 70% or more one flat value (the recorder's card, black, the grey of an undecoded picture) is a
  camera not read (`room_loop.fetch`), never an empty room. The darkest real picture of 15,871 kept: 54%.
* The loop keeps a small grey picture of every camera at 05, 11, 15 and 20 (frames/views, local, 8 days); a night job
  ("every camera's view") holds each day against the days before at the same hour, by its edges: "swapped" (shows what
  another camera of the recorder showed), "moved", "blind" -> views.json, a "then | now" picture in frames/views/changed,
  and issues of the AI Facility Manager on the laptop. Same place: 0.36 to 0.98 alike; another place: under 0.30.
* After one: rooms.yaml's channels, then that camera's zones, then its desks' names (a desk on a camera that sees a
  corridor now says "0 h" of somebody every day).

The pages, 23 Dec, night (every tab looked at on a phone's width, 390 px):
* Rupees are only what a camera saw run, now on the last three places that priced every empty minute at full power too:
  "Who comes when" (`window_ledgers`), "Numbers" (`energy_rooms.seen_week`), "Where to start" (`energy_view.
  analysis_page`: rooms a camera reads in rupees, the others in empty hours). Never put a rupee on an AC nobody reads there.
* A room in use past midnight has a morning of its own (`day_story`: before 05:00, and those back within 2 h before 08:00,
  is the night). Until then "first in" and "half the rooms by" were last night's people: "the day started 3:00 afternoon".
* Red on the front page and the walk button only where an AC is SEEN on in an empty room; Rs 0 is never red; a change
  within 15% or Rs 20 a day is "about the same" (`savings.told`, the CEO view's rule), in the Monday mail too.
* Neither campus is ever empty (3-8 people all night), so "first in" and "last out" said nothing true: the front door and
  the Overview say "First 10 in" (`overview.ten_in`) and "Most gone yesterday" (`most_gone`: a quarter of the day's most
  left, for an hour and a half; with who was still in at midnight). "Busiest today" counts from 05:00 on.
* One type family: page_look.py sets it on stMarkdownContainer and stCaptionContainer (Streamlit gives them its own).
  Three tiles on a phone: the third takes the row (`.en-tiles`). The 3D's chip says the street's people apart (`out`).

One thing, one figure (23 Dec, noon; Shamroze: "mjhe bharosa nahi hai ab ... sab number aik bar visit karo, tally
karo"): `python checks/tally.py <folder>` draws the pages of both campuses and adds up 87 of their figures a second time
from the raw rows, by other code (~3 min; `--keep`: the pages as last drawn, 15 s). A night job runs it (progress/tally):
a "NO" is a failed night job. It caught 7 on that morning's pages. Run it after any change to a figure. The rules it holds:
* Waste = a unit seen on with nobody in (`waste_rs`), everywhere. "More units than the people needed" (`over_rs`) is a
  rule of thumb and stands by itself (`energy_rooms.too_many`), never in "could have been saved".
* "The last 7 days" = seven finished days: `week_ledgers(days=8)` is those and today. Never six and today.
  Two weeks side by side are `days=TWO_WEEKS` (15): with 14 the week before had six days (24 Dec, Rs 810 for 925).
* A running AC's hour is half its rating wherever it is said (`live_ac.page(duty=)`, the Monitor), as the ledger has it.
* 140-H's bill: the days to come at the level of the last seven days (`energy_view.now_means`), not of four weeks: on the
  days already read that was out by 10-15%, the four weeks' by 27% too high (use falls with the cold).
* A room's evening on the Overview's cards is `closing_time`'s, as on the Today tab.

The chat's "Most waste" and "What I watch" (23 Dec, Shamroze: "bot me b dalskte ho ... konse room sbse zada energy waste
krte hyn along with picture ... kitne room, kitne AC monitor kar rahe ho"): both campuses from any page, or the one
named in the question ("141 me ...", "140 me ...").
* Most waste = `energy_rooms.seen_week` of the same seven whole days as every page, rounded as the CEO view. A room's own
  answer has its week too.
* The pictures: `waste_view.py`, a night job: eight rooms a campus, the newest kept AC frame of the room empty with its
  unit running (kept a week), else the room as it last stood empty; blurred, never a private-hours room; in
  progress/waste_view.json and the `_waste_view` progress_days row under yesterday's date (heavy: the Progress queries
  leave it out). None in the energy edition, so the laptop's own page shows no picture.
* Watched = places, cameras, those answering now, ACs in all and ACs read, and "Which ACs?" room by room.
* Hindi letters, as his phone's dictation writes them, are read too (`chatbot.HINDI`): a new word goes there.

The report card (23 Dec, night): one person, one way of measuring (`productivity_view.one_way`, e["by"]).
* The turnstile's days (to 2 Dec) and the desk camera's after them were one row of days. A camera's first sight of a desk
  is later than a punch, so 66 of 140-H's 213 cards said "coming in later lately" and 53 "hours falling". Now a usual day
  is the camera's where it has 5 days, else the machines'; arrival, hours and regularity are set only beside colleagues
  told the same way (`ONE_WAY`), and a score's place only among them (`like`, three or more).
* Those "lately" signs are gone for good: said of 17-22 of 100 people, and of 15-19 with each person's days shuffled.
  Any new sign about a person: shuffle their days first, and see how often luck says it.
* A desk seen empty is no day away: days present and time out of the building are the machines' alone, "to 02 Dec".
* The card's top says what the list says (`usual_tiles`, presence_page.stat): first seen, last seen, days seen.
* A finished day with under 30 minutes at the named desk is not its owner's day (`productivity_view.own_days`, put on
  the board's people where the page loads them and in `employees`): somebody stood there, or it is their old desk. On
  such days the "first seen" was 3 to 7 hours off that person's usual; 90 of 378 cards leaned on one. Without them the
  cameras' usual time in is 0.73 h from the machines' own (1.11), and the hours a day are the machines'.
* What anybody does at the desk (computer / phone / talking) is not read, shown or scored any more
  (`progress_data.AT_DESK_READ` False; docs/truth.md): by eye "on the phone" was right 8-11 times of 32, "talking" 9-15 of
  24, and "computer" only said whether the camera sees the screen. The score is attendance and desk, half each. The
  code that reads it stays, with its tests, behind that switch; True only after such a blind look says it is right.

Hours at a desk (23 Dec, night; docs/truth.md): from 7 December they were a third too short, and nothing
said so -- the rules of a day leaned on one pass touching the next, and the loop had come to need 3-4 minutes
between two. Now `progress_data.passes` lets a pass stand from the end of the one before it, up to `BETWEEN`
(10 min; further apart = the loop had stopped, nothing is said). Whatever makes the passes sparser must be put to
`truth.md`'s looks again. An empty look between two at the desk is filled only up to `BLINK` (7 min) or with a hint
of somebody. `settle.py`: whoever was found in full view but whose box's foot lay off the desk's point.
* A finished day's hours lean on every desk of that camera (settle shares its people out among them), so a kept day says
  which desks those were (`progress_data.desks_by`), and the desks are found from finished days only (`desk_seats.
  find_desks`): with today's morning among them 43 of 50 cameras' desks moved within half an hour, and with them every
  day gone by. Until 23 Dec, 13:00, 136 of 2,295 kept days on the board were not what the same files gave (a person's day
  out by up to three hours). Anything new a day leans on goes into what `kept_day` is given.
* `progress_data.RULES` is the running code's mark, taken as it starts: never the file's as it stands.

An AC no camera reads runs by the day's heat (22 Dec, the night's audit; `day_heat.py`):
while people are in, 0.11 of its rating for each degree the day's mean is over 20 C, 0.70 at
most -- so nothing in the ledger on a 19 C day.
* Why: it was ac_duty (half) whatever the day, and in December the estimate was more than the
  whole first floor meter at a weekend. Fitted to both of 140-H's meters, 12 Nov to 21 Dec, apart:
  0.112 and 0.114, each stretch foretold from the others; explained of their ups and downs went
  from 26% and 0% to 61% and 61%. A unit a camera reads is as it was (seen on = half its rating).
* The temperatures: karachi_heat.csv, then come_back.json's "heat" (the night job
  `come_back_learn.py` fetches the last 45 days, today and two to come; sent in `_come_back`).
* The figures are in rooms.yaml's assumptions (`unread_duty_*`). Days hotter than 27 C were never
  measured: run `python day_heat.py --fit` in April (72 s) and write in what it says.

Will anybody come back (22 Dec, Shamroze: "tumhe pata hoga kitne log ghar chale gaye ... bas ab AC
band kar dena chahiye"): `come_back.py` (pure), learnt every night by `come_back_learn.py` (a night
job, 16 s) from 20 working days of the AC rooms' emptyings, into come_back.json (local) and the
`_come_back` progress_days row.
* An empty room with its unit SEEN running, in a room that at this time of day is back in use within the
  hour 25% of the time at most: told of after 10 minutes, not 45 (`sooner`; the loop and the page's
  grade alike), and Slack and "Do now" say "usually nobody is back within the hour". On days it had not
  seen: said 175 times, 18% came back. Not trusted (nothing changes) when that passes 35% or the table is
  10 days old. Weekends: not said.
* Before 18:00 no room is ever "done", at 19:00 five, at 21:00 seventeen. Until 19:00 60-80% of
  emptied rooms are in use again within the hour.
* Tried and left out: who has gone home (gate faces, names at desks). Rooms whose every named person had
  gone out of the gate filled again as often as the others: too few of a room are named.
* A return is 25 minutes or more: one look with a passer-by holds a room about 12.

When rooms empty for the day (22 Dec, Shamroze: "mera HR kitne baje khali hota hai ... forecast ...
camera se tasveer bhi"): the Today tab's card, `closing_time.py` (pure), learnt by the same night job and
kept in come_back.json under "closing".
* Emptied for the day = the first time from 16:00 on that nobody works there for the next two hours. Said
  of a room: the middle evening of four weeks, and by when on 8 evenings of 10 (on evenings not seen: so
  on 77 of 100 at 140-H, 85 at 141-C/D). One exact minute is out by an hour, usually, and the weekday or the
  last five days came no nearer, so none is promised; over 150 minutes apart = "no usual time".
* Floors: half gone, a quarter left (usually within 30-45 minutes); departments of two rooms or more: when
  the last of their rooms empties. Counts only, so it is in the energy edition too, without the pictures.
* The picture (`closed_view.py`, in the loop): a room empty 15 minutes, 16:00-07:00 on a working day, one a
  stay, blurred, never a private-hours room; progress/closed_view.json and the `_closed_view` progress_days
  row (heavy: every Progress query leaves it out, as `_ac_view`).
* The chat: "ground floor kab khali hota hai", or a room's name.

AC hours, one timetable a room (22 Dec, Shamroze: "AC kis time on karna chahiye, kis time kholna chahiye
... aik hi cheez har room ka bana lo"): `ac_hours.py` (pure), learnt by the same night job and kept in
come_back.json under "ac_hours"; on the page behind the front door's "AC hours" and under "Who comes when",
in the chat ("ac kab band karna chahiye", or a room's name), and as a message to copy for the facilities
team. It took the place of the cards of 13 Nov (ac_plan.py, removed).
* On / off = the half hours when, on half of four weeks' working days, the room holds a quarter of its usual
  fullest: the 08:00 cleaner and the last one at midnight do not make a room's hours. Outside them, while
  somebody is in on half the days: one AC. Gaps up to an hour and a half are closed over.
* On days it had not seen: the hours hold 88 of 100 hours people spend in 140-H's rooms (96 with the one-AC
  hours; 10:00 to 20:00 holds 82), 141-C/D 86 (92; 80). Rooms used on under half the days: "only while used".
* Under each bar, what a camera saw the units really do ("It ran 10:42 to 22:01"), and the hours of it with
  nobody in. It is a timetable to work by, never an alert: whoever is there switches the AC as they like.

CEO view (22 Dec, the strategy's item 5; Shamroze's "Ok" to its pictures): `?only=ceo`, the
third pill on the front page. `ceo_view.py` (pure) picks and draws, `rooms_dashboard.ceo_figures`
brings the figures: both campuses on one screen -- empty rooms cooled now and an hour of it, seven
days' rupees seen wasted, three things to do with whose job each is, this week beside last on the
rooms read in both, the next bills, how right it is. Nothing is worked out there that another page
works out already (`fm_issues(..., quick=True)`: without the parts that bring no rupees). Never a
person, so it is in the energy edition too. The rest of the front page is as it was: his people
details stay unfolded.
* `night_rates.py`: the night mail's hours, rates and rupees, pure -- the hosted page has no OpenCV.
* The things to do cost their part of the seven days above them (23 Dec, `spent`), never a month's guess: a page's rupees
  are all of the same days, or each says its own. The AI Facility Manager and the 3D's problems the same day: what was
  spent and in how many hours (`facility_manager.left_on`), and one long run ("once") is never "again".
* What the front door calls must stand above `if campus is None:` in rooms_dashboard.py (the page
  runs from the top): `fm_issues` was moved there.
* Every finished day of the AC ledger is kept by itself (`cached_past_day`, on disk): a new morning
  works out one day, not a fortnight. A note or an `ignore:` zone in rooms.yaml no longer throws
  them away (`_ledger_version` hashes the rooms as read, not the file).

Office use (21 Dec, Shamroze: "jo internationally bari companies mein hota hai
... hum miss kar rahe hain"): the Rooms section's tab, `office_use.py` (pure)
from the room counts of four weeks (`rooms_dashboard.cached_office_days`, six
hours). Counts only, so it is in the energy edition too.
* Average and peak use of the desks a camera sees (seating.yaml) beside the
  world's (CBRE 2026: 53% and 80%); people for each desk; desks to spare.
* The next working day foreseen: half the last five days, half the same
  weekday's last three; its usual miss on the days behind it is on the page
  (21 Dec: 140-H 7%, 141-C/D 3%).
* After hours: how many rooms how few people keep open, and the AC rooms most
  often open for one or two.
* Cleaning by use (22 Dec, `cleaning`): from the last finished working day, the
  rooms that hold half of its hours of people, those busier than their usual
  day, and those hardly anybody was in. Rooms only, never a cleaner or a name.
* The night round (22 Dec, `night_round`, `rooms_dashboard.office_night`): the
  three times a guard should walk (140-H 22:30, 01:00, 04:00) and past which
  rooms, floor by floor, for an AC left on to run the least with nobody in: from
  each room's emptyings 17:00-07:00 over four weeks (`day["night"]`,
  `night_stays`). 7.3 h a room and night with no walk, 2.6 with three planned
  from the nights before. 7 of 140-H's 19 AC rooms are in use at midnight, so
  one walk at 22:00 leaves 5.7 h. The rupees rest on 10 of 32 evenings an AC a
  camera could read ran on (`LEFT_ON`): small print only. Below it the same as a
  message for the guard (`night_text`). An "AC ON" plan was tried first and left
  out: in time on 80% of mornings it was 70 minutes early, usually.
* Popular times (22 Dec, `popular`): the shared places (`SHARED`, by name: cafes, gym,
  gaming area, mosque, pantries, Learning Center) by the half hour, the middle day of four
  weeks (nearer the next day than the same weekday's or the mean), beside the number there
  now. A place under 2 people at its fullest is left out; the gym's private hours are drawn
  striped, "not watched".
* A half hour counts only with 80% of the rooms read: 23 Nov and 2-4 Dec
  (recorders moved) are left out by it, never by hand.
* Quiet days (22 Dec, Shamroze: "dekho dunya kya kar rahi hai"; the workplace
  platforms' "stacking", `office_use.stacking`, `rooms_dashboard.office_stacking`):
  per weekday over four weeks, the AC offices usually opened for 1-2 people
  while a room on the same floor holds 3+ anyway (with free desks by the
  seating sheet, where one space is one room) -- seat them there, those units
  stay off; Rs = units x rating x duty x the hours somebody was in (estimate).
  Meeting rooms and stores are neither moved nor moved into. First run: 140-H
  one room (Tuesdays), 141-C/D 3-4 rooms a day, ~Rs 430-730 a day.

How right the page is (22 Dec, the strategy: "har page ke saath likha ho ke wo
kitne % sahi hai"): `truth.yaml` holds what was measured against somebody looking
at the pictures (people, ACs, each gate; rupees say they are an estimate);
`trust_view.fold` draws it as one quiet line under every campus tab (`_done`),
opened by a tap, and the chat answers "how accurate" / "kitna sahi" from it.
Never a figure nobody checked by eye; change a row only after measuring again.
Names at desks are not in it (presence is behind its own password). The same day
"no picture leaves the building" became "unblurred": since 21 Dec the act-now
rooms' blurred pictures do.

Lights left on (22 Dec; `lights.py`, its card `lights_view.py` at the end of
the Office use tab, on the hosted page by the `_lights` progress_days row):
* From the frames the loop keeps of the AC cameras. The loop judges the last
  night once each morning after 07:00 (`room_loop.lights_morning`).
* A camera in colour is not enough: most rooms "lit all night" had their own
  lamps off, the light coming through glass from a corridor. A frame counts only
  when its light falls as in the same room's worked evening (`same`), or where a
  person looked (`OWN`); `GLASS` cameras cannot be judged; the rest is "some
  light", never counted. So it undercounts, on purpose.
* Waste = the room's own lights AND nobody in, by the half hour; receptions,
  cafes, lobbies and server rooms stand apart. Rupees rest on an ASSUMED 0.4 kW a
  room (`lights_kw` in rooms.yaml's assumptions). First night, 21 Dec: 8 rooms,
  about Rs 600, half of it the IT Sub Store, lit all night.

Presence page's front (21 Dec, Shamroze: "abhi page dekho to weird lagta hai
... jin ki ho gayi unke achay andaaz mein pesh karni hai"): `presence_page.py`
(pure), drawn by `rooms_dashboard._productivity_section`.
* It opens on the cameras' last ten working days, not the machines' (their
  export ends 2 Dec; that brief is folded at the bottom): who was seen today
  and each day, how well each person is known, the usual day.
* Levels: whole day known (`productivity_view.complete`, the star), hours
  known (first to last seen on 3+ days), seen now and then, not seen lately.
  "Not fully known yet" lists who waits for what. Not seen is never "away".
* No score on the front. The machines alone give 70-86, a desk watched all
  day 47-61, so the least known stood highest. The report card keeps the
  score; its rank and average are among people measured the same way
  (`employee_report.like`).
* "When each team is in" (22 Dec, `presence_page.together`): each team of 4+,
  the share of it a camera saw on each weekday over 20 working days, its busiest
  day ringed (the big companies' "the day your team is in"). Teams only.
* Departments and people are lines to tap: the drawn line with a clear button
  of its size over it (`st-key-ppc_...`, CSS in presence_page).
* A board person without a machines row gets a blank one
  (`productivity_view.board_only`), so their desk camera's days count; the
  hosted page has their department from `_attendance["board_people"]` (restart
  the loop).

IR blaster (22 Dec, Shamroze: "camera dekhe koi nahi, AC band kar de ... office
hours hain to 26 par"): `ir_blaster/ir_blaster.ino`, NodeMCU + KY-005 (D2 -> S,
GND -> -, its middle pin left empty) + KY-022 (D5 -> S, 3V3 -> +, GND -> -), five
female-to-female wires, no breadboard. It learns "off", "26" and "24" from the
real remote on its own page (WiFi "AC-Remote", 192.168.4.1), keeps them in the
board's flash and sends them again; `/send?c=off&key=` and `/state` are for the
loop. Compiled here (arduino-cli in the Arduino IDE's folder, IRremoteESP8266
2.9.0), not yet run on a board. `secrets.h` is git-ignored. Flashing is Shamroze's.
* `ir_blaster/ir_blaster_5/`: the cheap board, five outputs (D1, D2, D6, D7, D8, each
  through a 2N2222), one receiver on D5. `docs/ir_blaster.md`: parts, wiring, steps.
* `ir_control.py` is the loop's side (22 Dec): empty longer than the room's own limit
  and SEEN running -> 26 in office hours, off after; one more try where the camera
  still sees it, never against a person who switched it on again, never a server
  room. An AC no camera reads (91 of 143) gets only an off, after the office, half an
  hour after the last person, and only with `unseen: true` (its OFF sent twice kept it
  off). Which board serves which room: `ir_rooms.yaml` (local; the example shows the
  shape). A DRY RUN until `IR_LIVE=1` in .env; without ir_rooms.yaml nothing at all.
  `python ir_control.py --check` lists the rooms, then the boards; `ir/<date>.csv` what
  was sent and what the camera saw after.

Night alert with pictures (17 Dec, Shamroze: "rat 7 baje ke baad ... AC
on hai room me koi na ho ... email kar diya karo ... tasveer ke saath ...
saving bhi ... peak time to must"): `night_mail.py`.
* From rooms.yaml `peak_start` (18:30) until 10:00, the loop's alert --
  the same Alerter, the same once-per-episode restraint, seen_only -- is a
  picture mail.
* Each room gets its AC camera's newest kept frame (frames/ac_keep, 20 min
  at most), chosen where a unit shows running.
  - The running unit is boxed "AC ON", and the picture is blurred by
    privacy_blur.anonymize; if the blur fails, the picture is not sent.
  - Under the picture: the room, empty since when, units running, Rs an
    hour at the peak or off-peak rate, and the saving if switched off now,
    by 10:00 (the rating x ac_duty x each quarter hour's rate: an
    estimate, and it says so).
* By day the plain mail is unchanged.
* 18 Dec: no mail had ever left the laptop. Kaspersky (avp) sits in the TLS
  and cuts every Gmail login (465 and 587); the Monday mail failed the same
  way. So `alerts.deliver` posts to Slack first (`slack_post`, the
  pictures uploaded) when `SLACK_BOT_TOKEN` (scopes chat:write, files:write)
  and `SLACK_CHANNEL` (an ID the bot is in) are in .env, then tries the
  mail. Either one getting through counts as sent. Check it with
  `python alerts.py --slack-test`. Telegram is blocked from the office.
* To: `NIGHT_ALERT_TO` in .env plus the usual recipients, each once. The
  address lives only in .env.
* 22 Dec (Shamroze: "slack ... bht lambay msgs ... point to point"): Slack
  shows one line a room (`alerts.brief`, `night_mail.brief`, `brief_closed`,
  `room_loop.brief_recorders`, `water_tank.brief`: what, since when, how
  long, Rs an hour at night); the whole text stays in the mail. The time is
  how long the unit was seen on in the empty room (`Room.ac_on_since`,
  `cooled_minutes`), never the room's own emptiness: a unit switched on in
  the morning in a room empty all night was read as on for nine hours. A new
  kind of message needs a `brief` too.
* 22 Dec: what has been said is kept over a restart (`Alerter.keep` / `take_back`,
  alerts_state.json, a day at most): before, every restart told Slack again about every room, and
  a unit switched off after it was never written down. Each alert that went out is a line in
  alerts_said.csv, each one closed in alerts_log.csv (both local). What waits to be gathered is
  looked at again before it goes: off or people back is dropped, unread waits (Room 32, 20:35).
* Restart the loop for it.

Act-now picture (21 Dec, Shamroze: "view ... to verify", then "phone par
bhi (blur)"): `ac_view.py`, from the loop every pass. Each room that is
empty with a unit seen running gets its kept AC frame, blurred by the
loop's model and with the units zoomed. If the blur fails, no picture.
It is written to progress/ac_view.json and the `_ac_view` progress_days
row. The Today tab's "Do now" opens it under the act-now room as "View
camera (blurred)", ≤30 min old (`ac_view_data`, pure). The "AC on now"
page and each campus's "Air conditioning, right now" have it too, under
every empty room with its AC running (`live_ac.picture`). It is never live
video, and never shown in the energy edition.

AC on = light AND flap, every unit (21 Dec, Shamroze: "srf flap open na
dekha kro, led + flap open dekha kro please"): `ac_detect.with_light`.
* A flap / louvre / slot unit that is open counts as running only when
  its `light:` box (same camera, measured on its display or indicator
  light) is lit.
* Open with the light dark = off. Open with no light read = unread.
* Rows from before the rule (21 Dec 13:31) are read by it too, where every unit of an
  empty room is read by its flap (22 Dec, `ledger_data.old_flaps`): 141-C/D's week of waste
  was Rs 4,293 by the old rows and 525 by this. The database is as it was.
* The flap-only units read unknown when open until each gets a `light:`.

An AC that only LOOKS on (24 Dec, Shamroze: "ye alert miss kaise kar diya ... shak pe bhi bhej do"): Prompt Cafe's General
ran a whole night in an empty cafe, its flap open in every picture, its light in none, and nobody was told.
* `flap_watch.py`: a flap seen SHUT within 7 days and then open (two looks running), its light in no camera, room empty past its
  limit = an alert of its own words ("AC looks ON (flap open) ... please check"), once an episode, the same Alerter. One open
  since before anybody looked is never told of (his "masjid ka AC off hota, flap khule reh jaye"). `flap_state.json`, local.
  Never "on" on a page, never in rupees: the rows stay unread.
* In ac_units.yaml, a unit's `flap_runs: true` = its open flap IS the unit running (only one seen, in days of kept frames, to shut its
  flap whenever it is switched off: Prompt Cafe's two Generals); `no_flap_alert: true` = leave it out (141 Room 21, whose
  camera misses who sits there).
* An alert of a room with units in no camera now closes when all it reads off is off (`alerts.seen_off`).
* `empty_hours.py`: each Monday from 09:00 the loop has it told on Slack: seven whole days, floor by floor, how long each room's AC ran
  with nobody in; `~` = looked on. `python empty_hours.py` prints it, sends nothing.

Gate count (21 Dec, Shamroze: "count does not match ... entrance pe line
draw karo, gate se bahar out hai, gate ke andar in hai", "na pehchano, in
out to theek batao"): `gate_count.py`, a process of its own that the loop
starts and keeps (`Keeper`), ~5 looks a second at each gate camera's small
stream.
* 140-H (nvr1 ch17): the clear way just inside the turnstile (a guard
  stands at the turnstile itself), walked away from the gate = IN, towards
  it = OUT.
* 141-C/D (cd_nvr2 ch6): past the turnstile's bar = IN, back into the lobby
  = OUT; and ("also") the same round the low wall beside it, the way to the
  other building. Never the street door: its guard leans on it all day (it
  was tried first: 7 of 11 in five minutes were nobody).
* Its lobby (`lobby`): out by one way and in by the other within `HOLD` s is
  a walk between C and D, and a guard goes round the wall and back: neither
  counts. So a crossing there is written up to 15 s late.
* The bar hides legs: followed there by the head (`heads`).
* The gate is the only way in at both (Shamroze, 21 Dec).
* By eye, every movement on six recordings: 140-H 31 of 31; 141 128 of 135,
  one wrong (missed: somebody hidden behind a guard at the turnstile). No
  face, no name. After dark (Fri 18 Dec, 19:15, still in colour): 141 48 of
  48; 140-H 33 of 35 (one who turned back at the turnstile: an OUT and an IN).
  After midnight (Fri 18 Dec, 00:05): 140-H 5 of 5; 141 is weak then, ~13 of
  its 17 right: guards and staff sit at the wall and stand at the turnstile.
* A crossing needs the head to have moved too (`HEAD`), not only the box's
  feet.
* 141's bar has a memory (23 Dec, `bar`, `Counter._again`): people stop there with
  their card or stand behind the guard, were lost longer than a track is kept, and
  went on as somebody new, first seen past the line -- 1 of 9 who came in, and the
  day ended with 72 more out than in. One lost there is known again for 8 s; one
  first seen there who walks well in (`DEEP`) has come in. Out by both lines in one
  step is one person (`ONCE`). On two recordings it was not fitted to: 79 of 83.
* OpenVINO alone on the Intel graphics (YOLO small, ~57 ms), and only when
  something moves (`Still`): a new laptop needs `python gate_count.py
  --export` once (models/gate/, git-ignored). As threads of the loop it made
  the pass 21 min instead of 8: never put it back there.
* New code or lines: stop the `gate_count.py --watch` process; the loop
  starts it again within a minute. No loop restart needed.
* `READY = False` turns it off; do that if a gate camera is moved, until
  its lines are fitted again.
* Rows in `people/gate/<date>.csv` and a small picture per crossing (local,
  3 days) for checking by eye; `looks.json` the looks a second (under 2 is
  too few); totals to the `_gate` progress_days row.
* The front door's card shows it first ("Through the gate today", all day
  or "since HH:MM"), in and out by the hour under it (`overview.gate_hours`),
  the faces below as "Who, by face". A count begun after midday has more OUT
  than IN, because the morning's arrivals are counted only as they leave: the
  card says so (Shamroze asked, 21 Dec). Checked: from 16:00 to 22:00 140-H's
  gate went down by 78, its room cameras by 80.
  (`overview.gate_block`, `rooms_dashboard.with_gate`).
* The zones are fractions of the picture in `gate_count.GATES`; a camera
  moved means choosing them again (test_gate_count.py checks they are two
  separate places).

C: kept clear (17 Dec, Shamroze: "khali krdia kro c ki jaga bekar
chezen khudi hatadia kro"; C: had filled to 0 MB unnoticed): the loop's
`disk_guard.step()` runs every pass.
* Under 15 GB free, at most hourly, it removes leftovers that nothing reads:
  - Temp files a week old (never Temp\claude);
  - pip's cache;
  - crash dumps;
  - field_audit_*.zip whose folder lies beside it.
* Still under 5 GB, it mails (with --alerts), once in 12 h.
* It never touches frames/, people/, progress/, models, twin_scans or his
  own folders.
* Supabase (148 MB of 500 on 17 Dec, ~4.7 MB a day) is not cleaned by
  anything: export old months first, then an admin deletes.

Ways to save (17 Dec evening, `save_ideas.py`, pure; chat "Ways to save"
under Before vs after, or "ideas" / "aur bachat"; also under Campus bills'
"More"): ACs at 26 C not 24 in summer (each campus's heat fit x 2 fewer
degree-days a day: ~Rs 5 lakh a summer month, estimate), solar at 141 the
size of 140-H's (140-H's panels' latest whole month from solar_daily, at
141's rupees a unit less the fixed charge; Nov 26: 6,380 kWh, and 140-H's
meter 1 fell about as much), MDI over sanction (x Rs 1,250), meters billed
with no units for three bills.

Next bill, jumps, heat (17 Dec evening, Shamroze: "kro na ye sb bhi"):
`campus_bills.forecast` -- each campus's next KE bill from its bills (a
year before x the last 3 months against the same 3 a year before; rupees
at the last 3 months' rate; the typical miss back-tested and shown: 141-C/D
4%, 140-H 14%), `campus_bills.jumps` (latest bill 20%+ and 300+ units over
the bigger of last month and a year before) -- on the Campus bills cards,
in the chat's "All campuses" and in the Monday mail (`mail_lines` ->
weekly_report's "K-Electric bills"). `karachi_heat.py`: Karachi's daily
mean temperature (Open-Meteo archive, free, only the city's coordinates
go out) in `karachi_heat.csv` (public, in the repo), cooling degree-days
over 22 C per bill period, units = base + k x CDD per campus (R2 0.69 /
0.82 / 0.89), the latest bill vs a year before "for the same weather"
(Campus bills, chat "Bill vs weather" under Before vs after, or "mausam").
`python campus_bills.py import` refreshes the heat too.

Whose month is a bill (23 Dec): K-Electric's "November" is read on 7 November and is the use of 7 October to
6 November (its own bill's reading date; the units follow the heat of those days, R2 .66/.81/.88, not the calendar
month's, .45/.49/.52). The table's rows from the back of a bill are calendar months: a NAME, never dates.
* `bill_entry.real_period` / `ke_month`, put on every bill by `analysis_view.enrich_bills` (`billed`): name and match
  bills by `billed`, never by period_start or a bill's middle. The rows themselves are as they were typed.
* Before, the bill under way stood beside the wrong month of other years: "57% less than Dec 2024" was 8%.
* `campus_bills.csv` and the table fill each other (`filled`, `with_typed`), and 140-H's next bill is what its meters'
  pace says (`energy_view.next_bill`): the CEO view had foretold Rs 11 lakh for a bill that had come at 7.4.

MDI watch (17 Dec, a chat answer only -- "Peak (MDI)" under "Before vs
after", or typed "mdi" / "peak"): `mdi_watch.py` over the ten working days
(`rooms_dashboard.cached_mdi`): per meter (rooms.yaml `meter:`, else 140-H
by floor) or 141 block, the half hour when the most read units run, how
many in empty rooms, and when the most switch on together. room_events
holds changes only: a reading stands till the next row while the loop was
alive (beats). Units a camera reads only; the kW line is an estimate.

NEXA, compact (17 Dec evening, Shamroze: "kineto jaisa choti choti cheez
... keep it compact and clean ... A to Z sab bataye"): the chat opens with
one line of small chips (people, rooms, empty+AC, read %) and a one-line
greeting; chips Meter reading / Bills (Solar vs genset under it) / Before
vs after / AC now / Help / Teams in. "Help" = `chat_help.py` (pure): About,
How it works, Peak hours (rooms.yaml peak_start/end; A2-B rates from the
Nov-26 bills -- update RATE_OFF / RATE_PEAK when KE changes them), Pages &
links, 3D, Privacy -- each a few lines, links only to the page's own tabs
(`chatbot._md` draws `[text](?...)` only; never an outside link).

Look (17 Dec night, Shamroze: "Tesla aur Microsoft ke level ka ... dark
hi achha lag raha tha ... emergency halka red ... khud designer samjho"):
* 20 Dec (Shamroze: "bht dark ... mobile p ajeeb lagti"): LIGHT is the
  default (`rooms_dashboard.DEFAULT_THEME`, .streamlit/config.toml); dark
  is a dim slate (#1a1e25), a sun/moon icon away, its link naming the
  theme. Same night: a ⚡ meter button above the chat on 140-H tabs
  (`_meter_corner`, orange until today's readings are in), every campus tab
  ends in `_done()` (Disrupt signature `brand_footer`, curtain, stop), and
  the Rooms tab fills red/amber only where a camera reads the AC running
  (`shown_ink`; grading and alerts unchanged).
* One type family, `overview.FONT` (Inter / Segoe UI Variable / SF; none
  downloaded), in css(), app_chrome and the chat.
* Cooler neutrals in TOKENS and THEMES; light numerals (weight 300) on the
  hero figures; cards radius 20 with a soft layered shadow.
* Red is an accent only: the emergency pill is a tint with a dot, and the
  emergency page a tinted header with a red stripe, its numbers and bars
  in the page's ink and blue.
* The night mail picture stays the dark one he liked (a white-card
  version was tried and refused): don't restyle it without asking.
* disrupt.com's touch (same night: "disrupt.com ki theme ... thoda sa
  touch ... dark bhi, light bhi"), read off the site and kept in
  `brand.py` (pure strings), used by the curtain, `overview.css`,
  `app_chrome` and the chat:
  - Geist for words and figures, Source Serif 4 for headings (every
    page's h1-h3, campus names, the front door's line). Both are free;
    Google Fonts serves them to the reader's browser, with fallbacks.
  - Its sand (#f3d5ba; #8a5a32 on white) for the greeting and the big
    figure.
  - Its horizon (blue, sand, orange) as the top bar's hairline, a faint
    glow behind the figure, and the loading bar.
* Five taglines in its voice (`rooms_dashboard.BRAND_LINES`, e.g. "We do
  everything differently. Why not the office?"): on the curtain with the
  other lines, and one a day under the front door's figures.

The street is outside (22 Dec, 23:00): 140-H's "Entry Area" and two of 141 Main
Entrance's three cameras look at the road; they are "outside" rooms now ("141
Street by the Main Gate" is new), never counted in the office. Issues nobody
took up close by themselves after three looks at their campus without them, and
open again if they come back (`issue_register`). A finished day's kept figures
have the code's version in their key (`_ledger_past`): a new rule shows on every
page at once. The gate card says "N more inside than at midnight", never "still
inside": the count starts at midnight with whoever is in.

Who comes when (17 Dec night, Shamroze: "kaunsa staff kitne baje aata
hai ... AC kab kholne ... safai wale, office boy ... click karoon to list
aa jaye, har department"): `today_view.arrivals` (dept_hours' office
staff + the workforce by `crew_group`, groups of 3+) ->
`overview.arrivals_block`, a card under each campus on the front door
(`cached_dept_hours(.., "arrivals")`, shown in the energy edition too:
teams' clock times only).
* Three figures: first in (a group whose first tenth is in before 05:00
  works shifts -- the gate -- and is left out), half the office in, and
  "cool rooms from" (15 min before the office's first tenth).
* Bars from first tenth to 80% in, a dot at half in.
* "Every department" opens the rest in place (a `<details>` outside the
  card's link).
* By the attendance machines: their export ends 2 Dec, so these are the
  usual times of the 10 working days before it, and the card says so.

Emergency headcount and the chat's "Safety & night" (17 Dec night,
Shamroze: "1 to krdo ye acha hy, baqi Sb tm bot me dalna"): `emergency.py`
(pure).
* The red "Emergency headcount" pill, first on the front door, opens
  `?only=emergency` (`rooms_dashboard.show_emergency`). It shows each
  campus's people inside by the cameras, by floor (floors_view.floor_of),
  with the rooms that have people. Outside zones are counted apart. Rooms
  not read now are listed "check by hand". A room in its private hours is
  never opened, so never counted. The In / Out faces are a second opinion.
  Refresh clears load_state.
* The chat's chip "Safety & night" has four answers, also typed ("aag",
  "closing checklist", "peak se pehle", "raat ka hisaab"):
  - Headcount now;
  - Closing checklist: AC on with nobody in, people still in, unread;
  - Before the peak: each empty room's running AC in Rs an hour at the
    peak rate, by night_mail's rating;
  - Last night's AC: the ledger's seen waste from 18:30 to 10:00.
* Unknown gate faces were not built: the gate keeps several crops per
  passer (3,565 unknown on 17 Dec), so a count of strangers would be
  wrong.

Front door "In / Out today" (17 Dec night, the security head through
Shamroze: "kitne log in hain, kitne log out hain, department ...
prominent ... khubsurat card"): `productivity_view.gate_marks`, then
`seen_today(..., gate, now_min)`, drawn by `overview.io_block`.
* gate_marks: each person's last face today at a turnstile (people/entrance
  named + entrance_ada). The turnstile cameras see faces only on the way
  out.
* Each person named today is one of three:
  - OUT: their last face of the day is the gate's;
  - IN: a camera named them inside within `RECENT_MIN` (180 min);
  - NOT SEEN 3H+: may have left, never called out. On 15-16 Dec a face
    within 3 h caught 75-95% of those certainly still in.
* Three big tiles, a bar, then teams' in / out / not seen. Support staff
  always get their own line.
* The hosted page reads `gate` in the `_attendance` rows (restart the loop).

Front door "Came in today" (17 Dec, Shamroze: on the campus card "kitne
aaye hue hain ... supporting staff ... employees ... technology"):
`productivity_view.seen_today` -- the campus's staff named by a camera
today (face_marks: gate + CCTV; hosted: `_attendance["faces"]`), staff /
employees / support staff of each, teams as chips (under 3 folded);
`overview.faces_block`. A face = came today, not still in. Counts only, so
shown in the energy edition too (the laptop's .env is `DISRUPT_EDITION=
energy`); the machines' old line stays out there.

Campus bills (17 Dec, Shamroze: "c ka ktna kharcha h d ka ktna h ka
ktna ... sardio me ktna garmio me ktna"): every KE bill of the 14 meters
(140-H 2, 141-C 3, 141-D 9), Dec 2024 on, from KE's chat bot into
`bills/` (laptop, git-ignored: account and consumer numbers). `python
campus_bills.py import` writes `campus_bills.csv` (campus, meter by sheet
S.No, covers, sanctioned kW, month, units, rupees, the latest MDI -- never
an account, consumer or meter number). The Energy tab's "Campus bills"
(141-C/D opens on it) and the chat's "All campuses" chip. The `meters`
table stays 140-H's two (every page reads it so). A bill over 3x its
meter's usual month is left out of averages. Re-import after new bills.

Fire drill (9 Dec, Shamroze: "140H Fire drill ham virtually krwana chahte
hyn game wale mode me"; `docs/fire_drill.md`): a game in the 3D walk --
`fire_drill.yaml` (stairs, exits, assembly point; all `source: andaza`
until the fire-exit plans come; never draw a stair or exit the building
lacks), `fire_drill.py` (checks it; a problem = no drill, the 3D
unchanged), `fire_drill.js` (reads the walk only through
`window.twinWalk`, one line in twin_rooms.js; added by one guarded line in
twin_rooms.page()). Always labelled "Drill / Training Simulation"; no
person, desk or score kept or sent; never `__` in the drill (twin_rooms'
placeholders). Cafe floor not in it yet (islands in the walk).

Asset history in the 3D (9 Dec, Shamroze: "genset p click krun or history
ajae uski sb"; 140-H only): a click on the genset (`GS-01` in Genset Area,
basis "diesel" -- no meter rupees) or an AC opens its card
(`asset_history.py`, pure; `rooms_dashboard.twin_asset_history` ->
`data["hist"]`; `twin_rooms.js` `histHtml`): facts (gensets.yaml), the
service plan (`service_plan.yaml`, TYPICAL intervals until the FM team
sends theirs) and what is due, an AC's camera hours day by day, and the
history -- the FM team's records (`service_log.csv`, laptop only,
git-ignored; `service_log.example.csv` shows the columns) and, laptop only,
the WhatsApp groups' entries (genset: category Generator naming only this
campus; AC: the room's HVAC ones). No record is "no service record yet",
never a made-up date; a genset's run hours only from hour meters written
down. Same day, 140-H's nameplate (Shamroze's photo): a Cat DE200E0 (C7.1,
2021) -- gensets.yaml holds its ratings and Cat's fuel table (spec sheet
LEHE1795-00), `asset_history.set_curve` reckons the litres at the
building's load (below Cat's 50% the usual curve's shape, said as an
estimate), and the card and the chat compare it with the Hard FM sheet's
28.8 L/h (= ~106 kW on Cat's curve); serial numbers only in
gensets.local.yaml (laptop, git-ignored); its own service plan in
service_plan.yaml under its asset ID.

Bills on the page (9 Dec, Shamroze: "Claude na ho to bhi bill daal
sakun"): the Energy tab's "Add a bill (from the paper bill)" --
`rooms_dashboard.bill_form` / `write_bill`, rules in `bill_entry.py`
(pure): meter, from / to (K-Electric reads on the 7th),
units, rupees; the tariff, peak / off-peak units and MDI kW go at the head
of `meter_bills.note` in one fixed shape (`compose_note` / `parse_note`);
the back of the bill's past months as a row each. A rate outside Rs
20-150 a unit, a repeat or peak+off-peak not adding up is held until Save
is pressed again. The dashboard's role may write bills only after an admin
runs `sql/13_bills_from_the_page.sql` once (the form says so till then).
14 Dec (Shamroze does not know K-Electric's reading days): "I don't know the
bill's dates" + the month -> `bill_entry.guess_period` finds the 28-33 day
stretch of the meter's daily units within 8% of the bill's units (else it
asks for the dates); the latest bill with its own dates sets the bill under
way's start day (`rooms_dashboard.bill_day`, else rooms.yaml `bill_day`, 7);
a bill's month is K-Electric's own (23 Dec, below); the Today card says the last bill beside our
readings over its dates (`bill_check`).

Presence audit (9 Dec): the machines' export ends 2 Dec (Odoo since), so
the attendance part, the desk-less camera day and desk naming stand still;
counts and the ranked strategy in the session notes
(`presence_audit_2026-12-09.md`). A machines-only score now says "machines
to 02 Dec"; a named desk unseen lately is no longer "not named".
16 Dec (Shamroze: "attendance data nahi ... face khud pakdo"): the
camera-only day. After the export, `productivity_view.face_marks` (first /
last named face a day, gate + CCTV) widens a desk day (faces within 60 min
of its ends) and makes a day of its own for anybody named 2+ times 2 h+
apart (`how: "faces"`, "N days camera only" on the card) -- a first SEEN,
never an arrival: no usual-in, steady-arrival or "later in" from it; a day
with no face is not known, never away. `places_day`: past the export
(`after_export`) faces alone start a desk-less day (FACES_LEAST /
FACES_SPAN), and nodesk_places counts its unplaced time as inside. The
hosted page gets the marks in `_attendance["faces"]` (loop restart needed).
16 Dec counts (140-H): a camera day for 125 of 150 (was 101), machines
only 17 (was 36); 141-C/D 94 of 228 (was 36).
Desks by face alone (16 Dec, `desk_face_name.py`, a night job after
desk_assign): AdaFace at 0.45 / lead 0.10 / 5+ pictures, the person's own
best desk and nobody else's, never a person who holds a desk (a second view)
-- 29 of 29 right on desks named without it. Named ones in
people/named_by_face.csv (card: "named by face alone"). The doubtful go to
ONE review PDF, only rows with the person's own face at that desk
(people/session_handoff/review_pdf_face.py <out.pdf> "title"); his reply
"wrong: 3, 5" -> `python desk_face_name.py --answer 3,5` (the rest named,
the wrong refused for good).
People who changed desks (21 Dec, Shamroze: "progress wala kaam ... 100%"):
the same job now also
* finds a person whose named desk stood empty on every day of the board at
  the desk where their face is (before, holding a name kept them from ever
  being looked for: 24 people, among them all of 141 Room 27, whose camera was
  turned); the old name goes, `people/desk_moves.csv` keeps it;
* takes back a machine-given name the desk's own 15+ faces deny (the owner
  below the 30th of everybody, somebody else at 0.40 by 0.15); one given by
  hand is only asked, as "named this now" in the same review PDF;
* learns each face from our own cameras too: the week's surest sightings
  (cafe, halls, meeting rooms) that the photo and the gate alone confirm are
  averaged into a person's reference (`desk_ada.references(sightings=True)`,
  read after the desk pictures at night). On the known desks 14 named became
  18, none of the new ones wrong. For desks only: on single looks it names
  more (5% to 8%) but less rightly (90% to 86%), so the live naming is as it
  was.
* The desk of the day (`seat_days.py`, 22 Dec): people do not keep to one
  desk, so each desk's each day is named by that day's faces (0.45, lead 0.15,
  4+ pictures, 60% of the clear ones theirs) into people/seat_days.csv; night
  job before the references, and by day after `gate_ada --seats`.
  `progress_data.with_seat_days` / `on_day` read a person's day at the desks
  they were at: their own too unless both were taken at once
  (`two_people`); their desk surely somebody else's that day = "unwatched",
  not known, never the other's hours. 313 desk-days in two weeks; the directory
  photo alone puts the one named first of 445 in 110 of 114. 37 days went from
  1.3 to 3.3 h at the desk, 21 lost hours that were somebody else's.
* A second place (22 Dec, `desk_face_name.second_desks` ->
  people/desk_second.csv, read as `also:` on every day): an unnamed desk whose
  faces are first of everybody a named person's (0.35, lead 0.10), 75% of its
  clear ones theirs, and never taken at once with their own.
* The photo has the last word on a reference (22 Dec): a gate face named by an
  OUT punch is whoever walked out just then -- 113 of 901 were not the
  person's, 25 people carried another's face everywhere. `desk_ada.agreed`
  (PHOTO_BAR 0.20) and `denied` (a desk's faces plainly somebody else's) keep
  them out of `references` and people/ada_refs.npz: single looks named 4.9% ->
  14%, right 90% -> 91%; the live references right 95.9% -> 97.6%.
* Whose a desk is, day after day (22 Dec, `desk_face_name.day_by_day`, `keeps`,
  `elsewhere`): a name needs 3+ days (2 where the average is 0.45), 65% of the
  desk's days with a clear face and 65% of those faces; then an average of 0.35
  by 0.10 is enough. Known desks taken for unnamed: 36 of 36 right (29 before);
  with the owner on no list, not one named. A desk several people use is
  nobody's, whatever its average. And whoever was never seen at the desk that
  bears their name, or on a third of the other's days at most, is moved to the
  desk their face keeps (75% of its days and faces, lead 0.15,
  8+ faces, never a pair a person confirmed): ten such the first day, by eye
  all right -- at two of the old desks sat a woman where the name was a man's.
* A desk seen from above (22 Dec, `room_odds.py` + `desk_face_name.by_days` /
  `room_rows`, same night job): the room somebody works in is found from their
  machine punches against the rooms' own counts of 16 Nov-2 Dec (each IN raises
  its room by one some minutes later; people/room_odds.npz, `--learn` once, no
  need again) and from their team; then the desk's faces are looked for among
  that room's people only, a vote a day. Known desks: 31 of 32, the 32nd a desk
  whose old name is itself wrong by eye. Three days, face 0.35, room 0.30 and a
  desk in use now = named; two days = the review PDF. A named desk whose days
  say somebody else is asked about there too. First night: 5 of 141 named.
  That vote looks at the room's people only, so (22 Dec, 23:50) a desk somebody
  else, of everybody, had on two of its days is asked about, never named
  (`shared`): a desk in the Admin Room was one person's on two days and somebody
  of another room's on three.
* Desks seen only from the side (22 Dec, `desk_pick.py`): ~60 desks in use have
  one steady sitter (half the faces or more, 3+ days) who is like nobody's
  photo. Five likely people each, by that sitter's faces and the room's odds
  (the owner among the five on 47 of 52 known desks held out), drawn into
  people/desk_pick.pdf, numbered on from the review PDF; his reply "21B, 24A"
  -> `python desk_pick.py --answer 21B,24A`. Never named by the machine: by eye
  2 of 7 such "sure" ones were wrong (the sitter may be in no list).
* Who walks through the gates (22 Dec, Shamroze: "front gate se le lena, aaj
  picture match kar lenge entrance se"; `gate_groups.py`, a night job, 20 s,
  before "whose desk each day"): the gates' faces of 45 days sorted into people
  with NO names first, then each group's middle put to the photos (theirs 0.40
  by 0.12; nobody on the list under 0.35 with no lead; else unsure, used for
  nothing) -> people/ada_groups.npz. `desk_ada.references` takes a person's
  photo and that middle; `gate_ada.everybody` lets the 49 nobodies stand in the
  row, so a guard is never the nearest colleague. On the machines' own 1,269
  faces 90.5% -> 96.3% named, 99.3% right; 150 groups of 150 the same as by OUT
  punch, hair changed or not. The live cameras (`write_refs`) and desk_assign
  keep `walks=False`: no better there, and their bars were measured so. Two
  people's references had held a stranger. A gate day's names outlive its
  pictures (`gate_ada.crops`, `row_of`), and a past day's file is written only
  when it changes.
* Every name against its faces (22 Dec, Shamroze: "ghalti na kar do, kisi ki
  pic kisi ke saath na milao"; `name_check.py`, a night job right after the
  references): each named desk's faces of 14 days against everybody's photo and
  gate faces -- never against faces its own name put there. proven / backed /
  against / silent / none, on the desk card and in people/name_check.csv.
  "against" is HELD (people/names_held.csv): `desks_data.load_desk_names`
  leaves it out, so nobody gets those hours and no gallery learns from it; it is
  asked in the review PDF; a "right", or naming it again by hand, puts it back.
  A desk with under 20 faces in those days is judged on its older ones too, from
  the day after the name was given (`evidence`; proven 61 -> 68 the same day).
  Held only where the faces are somebody's in particular, and never somebody
  known by the studio photo alone for being unlike it (`judge`, `lead`, `met`).
  6,759 wrong names given on purpose: none proven, 0.5% backed. First look, 170
  names: 61 proven, 25 backed, 7 against, 77 with no face that says anything --
  most names were given by punch times or by hand, so never say "97% right" of
  desk names: that figure is of single faces.
* The gate's nightly backfill is gone from the night (22 Dec): over 16-18 Dec it
  brought no new person; its time goes to the rest of 140-H's replay.
* `python test_progress.py 2/4`: a quarter of that test, the four side by side.
  Its publish check builds a dozen desks and writes its board and memo to a
  folder of its own (22 Dec): before, it wrote over the laptop's real board.
Tried and not built the same night: 141's turnstile faces under today's size
(24 minutes at full size: 7 people named, 6 of them already known that day,
for a whole core of the laptop). A camera at face height there, as at 140-H's
turnstile, is what would name them.
16 Dec night (Shamroze: "Odoo data nahi aega, sabko presence aise hi
nikalo"): no attendance export will come -- presence is the cameras'.
`gate_ada.py` (night job after desks by face, --limit 90, per-day caches
in people/ada_cache/gate_unknown/) reads the gates' unknown crops again with
AdaFace at 0.45 / 0.10 (67% named, 99.3% right on 1,269 machine-named gate
crops; 141's turnstile 68 -> 907 named) into people/entrance_ada/<day>.csv,
which face_marks reads. Since 21 Dec by day too: `room_loop.gate_names_today`
starts it for today every 20 min, 08:00-23:00 since 22 Dec, a process of its
own (~30 s; `desks_too`: then today's desk pictures, whose desk today, and every
2 h name_check) (before,
"Seen today" and In / Out showed two thirds of the people until the night). A day named but not 2 h apart is "seen" (in that
day, hours not known: no hours, no arrival, the chart's dot says "seen").
Counts (17 Dec, 01:00): 140-H 140 of 150 with a camera day, 141-C/D 147
of 228. 141's other entrance cameras (cd_nvr1 ch17/21) were tried and
give almost no staff faces (entrance_watch.CAMERAS' note).

Water tank (9 Dec, Shamroze's own board: NodeMCU ESP8266 + JSN-SR04T probe
over 140-H's underground tank; `tank_dashboard/`): the board serves its own
page (`page.h`, built by `python tank_dashboard/build_page.py` from
`dashboard.html` + `assets/` -- edit dashboard.html, never page.h; all
inline, its WiFi "Tank-Monitor" has no internet) and `/data` (JSON: name, ok,
pct, waterCm, distCm, depthCm, maxCm, cap, low, hist -- never change its
shape). The office WiFi's name/password go in `tank_dashboard/secrets.h`
(git-ignored; `secrets.example.h` shows it); the sketch runs WIFI_AP_STA.
The probe cannot read nearer than ~22 cm: `SENSOR_ABOVE_CM`. Flashing is
Shamroze's (Arduino IDE). `water_tank.py`: a thread the loop starts when
`TANK_URL` (.env) is set -- a reading a minute to `tank/<date>.csv` and
`tank/latest.json` (laptop only, git-ignored), mails with --alerts (low,
full, pump rising 90+ min, a 5% drop over 2 h at night, silent 30 min; each
once, 2 h cooldown). The Today page's card (`today_view.tank_html`, 140-H)
and the chat ("tank kitna bhara hai") read latest.json. Hosted page: only
after an admin runs `sql/12_water_tank.sql` and a writer is added.

Live 3D (7 Dec, Shamroze: "x room e 2 banday dekhara 3d me zero thay ... jo
camera picture me arahe hyn unko to 1 dam live krdo"): `twin_watch.py`, a
thread the loop starts (not with --once), reads only 140-H's 3D places'
cameras round and round in office hours (the pass's fetch, detect and
ignore zones, a YOLO of its own; outdoor places every third round; a
silent camera / recorder left 10 min, never a quick retry; it gives way
to the pass -- waits while the pass counts a batch, `twin_watch.BUSY`,
and rests after each camera as long as its count took, `DUTY` -- because
running flat out it made the pass 18 min instead of 6) and writes each place's count and floor points
(`twin_seats.place`, `twin_cameras.yaml`) to `progress/twin_live.json` and
the `_twin_live` row of progress_days (hosted; every Progress query leaves
that row out). The 3D tab's `twin_live_fragment` (st.fragment, 20 s) puts
`twin_watch.live_view` -- the quick look where fresh (300 s), else the
latest pass -- on `window.parent.__twinLive` (10 Dec: a round of every
camera took ~9 min, so half the places fell back to an older pass; now a
look up to `KEEP` 20 min stands wherever it is newer than the pass's row,
and while the loop sleeps between passes the look rests not, `IDLE`); `twin_rooms.js` `applyLive`
moves only the changed rooms' figures (every one counted, no cap; at the
camera's feet where a camera is mapped, else usual spots, free chairs,
standing), AC glows, chip and panel. A camera moved or the plan changed:
`python twin_seats.py calibrate` (needs frames/twin/*.npz).
"📷 Camera view" (7 Dec, laptop only -- `twin_photos_allowed`: never the
hosted page, the energy edition or 141): for `twin_watch.PHOTO_ROOMS`
(eleven rooms since 10 Dec: every one with a 3D photo) the 3D lays the camera's real picture on the room's
depth grid (twin_look's 3D photo) and looks from the camera; the quick
look keeps each such camera's newest picture in `frames/twin_live/`
(`save_photo`, Pillow), shown while under 300 s old, else the empty
room's 3D photo. More rooms: add them to PHOTO_ROOMS (they need a 3D
photo in frames/twin) and restart the loop.

Corner chat (7 Dec, `chatbot.py`, K-Electric's corner chat as the model):
a button at the bottom right of every campus tab -- enter a meter reading
(the form's checks, then the form's own `write_reading`), the bills
(`today_power`), AC stats (`live_ac` + the ledger's `seen_waste_*`), when
teams are in (`cached_dept_hours`, teams only; hidden in the energy
edition). Rule-based keywords (English / Roman Urdu), no outside AI (23 Dec:
`_spelt` gives each word one spelling, `ASKING` words like "kitna" weigh little,
`NAMES_IT` ones like "solar" double; tried on questions written after the rules, 33 of
45 at the first try. A new phrase: its keyword, and a line in test_chatbot.py. Meter
numbers may be typed as they are, both together: `by_value` finds each one's meter). It is
behind the page's DASHBOARD_PASSWORD, as the form is. Same day, v2
(Shamroze: "kahin se b open kro reading mange"): every campus's meters on
every campus page (`chat_context` uses `everything`), a reminder in the
greeting when today's readings are not in (`chat_nudge`), the bills as the
last whole bill + a chart of the months in lakh (`bill_history`, "Meter by
meter" one tap more), and "Solar vs genset vs KE" (`price_lines`): KE from
the last 3 whole bills, solar ~Rs 0 to run, gensets from `gensets.yaml`
(the Hard FM sheet's "Genset logs": litres an hour per set -- its rule of
0.144 L per kVA, not measured -- and the fueling log's diesel rate). A
genset's Rs a unit = its Rs an hour / the kW the building draws then
(`load_kw` in gensets.yaml: 140-H ~36 kW summer, ~24 winter, from its
meters + solar; 141-C/D has no meter, so its sets show Rs an hour only).
At 140-H's light load the sheet's litres look high against a usual engine's
fuel curve (`chatbot.engine_litres`): the chat suggests a fuel-dip test.
Update gensets.yaml when the fuel rate changes.

Reports (3 Dec night, Phase 6; `docs/reports.md`): the "Reports" tab --
yesterday / 7 days / last month / month so far / last quarter against the
period before, from the meters and bills, the AC ledger (up to 31 days),
the alerts, the issue register and (laptop) the WhatsApp register; Excel
(`wa_xlsx`) and PDF (`reports.pdf`, reportlab -- listed in
requirements.txt). WhatsApp Web's messages can be loaded too
(`wa_ops.web_lines` / `ingest-web`): the page script reads
`data-pre-plain-text` of the authorised groups only; nothing is sent.

Phases 3-5 (3 Dec night): the 3D's tenth view "Issues & assets" and each
room card's "Operations" (open FM issues, AC attention, laptop-only WhatsApp
history; `rooms_dashboard.twin_ops`); the Facility Action Centre in
`issue_register` (statuses open/reviewed/approved/assigned/resolved/
verified/dismissed; approval levels Critical / High-cost Rs 5,000+ /
Operational / Informational -- Critical and High-cost need "approved"
before a work order; WO-00001 numbers, due by severity; `verify` = resolved
and not found again on 3 checked days; `odoo_rows` = a CSV, never sent);
the "Simulator" tab (`simulator.py`, `docs/simulator.md`: AC off within N
min from proof.episodes, tariff on the typed bills, workforce from
floor_intel -- always under "SIMULATION -- NOT ACTUAL BUILDING DATA").

WhatsApp operations bot, first phase (3 Dec night; `docs/whatsapp_ops.md`):
the facilities groups' exported chats (WhatsApp's own "Export chat", the
.txt or .zip in Downloads) read by `wa_chat` (Android and iPhone formats;
rules for Roman Urdu/Urdu/English; the laptop's Ollama `qwen2.5:7b` only
where the rules are unsure, its reply kept only where grounded in the
words), kept in `whatsapp/ops.sqlite` by `wa_store` (an export adds only
what is new; complaints DW-00001.., a resolution closes a complaint only
when exactly one at the same place fits, else a person decides; generator
runs, diesel, meter readings flagged when they jump), the Excel register
(`wa_ops report`, `wa_xlsx`), and an outbox of drafts (`wa_outbox`: pause,
one per incident, quiet hours, rate, approval kinds; dry-run -- NOTHING is
sent, no connector exists). The "WhatsApp Ops" tab and the Assets AC
history are laptop only. `whatsapp/` and `*.sqlite` are git-ignored (names).
Never put a group name, a person or a message in the repo. A live
connector (unofficial = against WhatsApp's terms), a smaller local model
and an OCR engine wait on Shamroze (downloads / risk).

Assets (3 Dec night, Phase 2; `docs/assets.md`): the "Assets" tab after
Savings & peak. `asset_intel.py` (pure): each AC room's profile (units,
tons, the units a camera reads by their ac_units.yaml label, use over the
last whole days, the 3D's IDs) and an attention score of four shown
factors (run hours, night share, days never off, empty hours) -- scored
only where a camera reads the unit, 3+ days, its state read 12+ h a day;
never a failure prediction; age / service history / sensors unavailable.
The ledger rows carry `room_seen_h` and `ac_read_h` (watched / unit read)
since 3 Dec (`watched_h` was already the loop's hours). The Facility
Manager lists medium/high scores as "Inspect the AC". Meters on the page:
label, covers, sanctioned kW -- never an account or serial number.

AI Facility Manager (3 Dec night, the product master prompt's Phase 1;
`docs/facility_manager.md`, the assessment `docs/assessment_2026-12-03.md`):
the tab second in both rows. `facility_manager.py` (pure rules: loop
silent, recorder down, rooms silent, AC waste now / recurring, hot room,
meters unread / anomaly, space and meeting rooms from floor_intel and
meeting_rooms, unread AC, night jobs, attendance age) ranks issues with
evidence lines tagged CAMERA / HISTORY / METER / ESTIMATE / SHEET / SYSTEM,
confidence and owner; health by dimension, never an overall score.
`issue_register.py`: statuses (open / reviewed / assigned / resolved /
dismissed) and an audit log in `issues/register.json` -- laptop only,
git-ignored, set behind the management password; the hosted page reads
only (sharing needs a table + grant: Shamroze's call). History counts only
the days the page was opened. Next phases: assets, 3D control centre,
action centre / Odoo, simulator, reports.

Proof and accuracy (3 Dec evening): `proof.py` -- before and after the
alerts (3 Dec 10:02): how long an empty room's AC, seen running, stays on;
same rooms both sides, per day, "too early" until 5 days after (Savings &
peak tab, `cached_proof`). `accuracy.py` writes docs/accuracy.md from every
field_audit_*/verify.txt (page vs a fresh camera look; rerun it after
audits). `carbon.py`: kWh as CO2 at the IFI grid factor for Pakistan
(453 g/kWh), in the proof card and the Monday mail.
`DISRUPT_EDITION=energy` (.env or secrets): the energy-only edition for a
demo or a competition -- no Progress / Management / camera stills, no
attendance machines or departments' hours (presence stays private).
`loop_watchdog.py` (never `watchdog.py`: that name hid the watchdog
library from Streamlit and kept the hosted page grey on 4 Dec) restarts a
dead or stuck loop through restart_loop.bat with
--evidence --alerts (`--check` says what it would do). Since 22 Dec (Shamroze:
"Han Laga do") Windows runs it every ten minutes, as the task "Disrupt
Workplace watchdog" (`--install` makes it, no administrator needed): no loop
and no pass for 12 min, or no pass for 45 (a slow loop has been 41 apart and
come back), and it starts it; watchdog.log says when. After a reboot it begins
once somebody signs in. **To stop the loop on purpose, first
`schtasks /Change /TN "Disrupt Workplace watchdog" /DISABLE`** (`/ENABLE`
after), or it is back within the quarter hour.

3 Dec: waste and "could have saved" count only ACs a camera reads, on every
page and in the Monday mail (`energy_rooms`: waste_* = seen_waste_*; the
all-units estimate is est_*). A recorder off the network is set aside by
one TCP check, never a login (`room_loop.recorder_down`); a pass that
could not read a desk's camera is "not watched" (`seats/unread/`).
Meeting rooms from the cameras (`meeting_rooms.py`, the Desks tab).
Roadmap: `docs/roadmap_2026-12.md`.
3D Floor Intelligence (3 Dec, `floor_intel.py` + the 3D side panel's nine
views: floor, room, seating, space, what-if, replay, energy, health,
briefing): `docs/floor_intelligence.md`.
The board between two passes (23 Dec, 19:00): 32 s of work became 14, and its sending 8.5 s became 1.
* `one_look.py`: while a board is made each file is asked after once (`@one_look.looked` on `progress_data.build` and
  `desks_data.build`; `one_look.stat` / `there` / `kept`). The antivirus answers every os.stat: ten thousand of them were a
  third of the board. Never `os.path.exists` or a whole day's table once a person in there.
* `day_rows.py`: progress_days' rows of the board go packed (`{"z": ...}`, a quarter of the size, and of the database's
  growth), their words once, forty to a journey. Whoever reads those rows calls `day_rows.unpack` (it reads the old ones
  too). The other rows (`_ac_view`, `_gate`, ...) are as they were. No grant changed: day and code are all that is read.
* Any change of progress_data.py, desks_data.py or settle.py has every kept day worked out again: beforehand, beside the
  loop (people/session_handoff/tools_23_Dec/wn3.py), or its first board takes four minutes.
The database's line (23 Dec, `db_line.py`): what the page only reads asks through `db_line.read(DATABASE_URL,
DB_SSLMODE)`, a connection kept warm for 90 s and used again (a cold front door opened nine, each seven journeys to
Mumbai); what writes keeps `psycopg2.connect` and its commit (test_db_line.py looks). `yaml.safe_load` on the page parses
the same words once. The month's rows (`load_history`, one month for every tab) are kept in page_cache/ up to two days
ago (`kept_rows.py`) and only the newer ones asked for. Streamlit's "magic" is off in .streamlit/config.toml: nothing is shown by a bare expression.
Speed (3 Dec): a slow tab is found with `python profile_view.py ["<tab>"
[campus]]` (headless, cold and warm). Finished days are cached six hours
keyed by the day (history, beats, ledgers, AC timings, the 3D's history),
today a minute or five; only the front door / Overview / Numbers read the
month (`month_rows`); the campus summary reads two days
(`two_days_events`). rooms.yaml is parsed with libyaml (`_fast_safe_load`).
Phones: tabs are one scrolling row; 512-px 3D textures (`*_diff_512.webp`).

Management Preview (27-28 Nov night, ChatGPT's "Office Intelligence" brief
and its three mock-ups, Shamroze: "exact aisa dashboard"): the first tab on
both campuses, behind the Progress password (MANAGEMENT_PASSWORD if ever
set), always drawn dark (CHOSEN_MODE keeps the reader's theme for links).
`management_view.py` draws it from what the other views work out -- KPI
cards, a three.js 3D twin (a schematic: real rooms placed by the system,
sized by seating.yaml's desks; still until "Explore 3D" so the page
scrolls), team-level work patterns from the board (departments from the
roster / the sent attendance rows; never an individual ranking), AC money
today vs yesterday, explainable discoveries with evidence and confidence,
the room table, the cooling-empty tracker, evidence & trust. Never a camera
picture; temperature says "not measured". Experiment Lab and an insights
table (the brief's days 2-5) are next.

26 Nov night (four background workers, all merged): `places_day.py` --
where each named person's day went (desk / meeting / cafe / smoking /
prayer / inside / out / unknown), on each board person as p["places"]
(focus day's segments) and p["places_days"] (totals); camera sightings
placed under 1% of away time while cctv_faces skipped anybody at a
regular seat on every camera -- since 26 Nov 13:40 only an office's (or
a staffed desk's) seat is skipped, as progress_track.candidates. The
laptop's Progress page takes the loop's board (progress/board_latest.pkl,
progress_data.latest_board) rather than building it (70-80 s). The report card draws it
as "Where the day went". Workforce staff (janitorial, office boys, gate
and security, valet, technicians, by designation --
productivity_view.WORKFORCE) are a section of their own. Gate: nightly
`gate_match.nightly_faces` (exits within 45 s of the person's own OUT
punch, clock-corrected; gate+machines names kept apart in
people/gate_machines/); desk_match adds a presence rule (auto-names only
past margin 1.05, right on every known desk); round 5's review PDF is in
people/session_handoff/agents/faces/. AC: ac_detect opt-ins `dark_pct`,
`slats_min`, `min_std`; ac_units.yaml fixes for the 141-C cafe towers,
Reception, Learning Center, Marketing, Room 27/32, Basement ch24 (see
docs/ac_camera_audit.md, 26 Nov). Energy: "Solar, month by month" keeps a
month's MWh as a solar_daily row noted MONTH_NOTE.

Progress (23 Nov): HR approved watching a handful of employees.
`progress_data.py` turns the seat notes into each employee's day at their
own desk (first in, last out, hours at the desk, breaks; a pass never made
is "not watched", never "away"); `progress_view.py` draws the dashboard's
"Progress" tab -- the project's stages and an employee card each -- behind
its own password, `PROGRESS_PASSWORD` (.env / secrets; unset = locked).
Which employee, which desk, which code: `progress.yaml`, this machine only
(git-ignored; `progress.example.yaml` shows the shape). Never commit it,
never put a name or a result in the repo. The hosted page gets codes and
numbers -- and, since 24 Nov, each named employee's name, employee ID and
a small icon of their directory photo, because progress.yaml says
`cloud_names: true` (Shamroze: "teeno bhjdo ... pw protected h to masla
nai h"; `progress_data.to_payloads`, `photo_icon`). Never a camera
picture on the hosted page. Say "at the desk", never
"productive", and check a new desk by eye on its kept frames first.
(Not since 23 Dec: `AT_DESK_READ`, above.) The loop reads what each employee is doing at the desk every pass
(`desk_activity.py`: computer / phone / talking -- a phone found in their
own box, "talking" only somebody standing over the desk) through
`progress_track.observe` (guarded: it can never stop a pass), writing
`progress/<date>.csv` and the desk's picture to `frames/progress/` (both
local, kept 7 days). `progress_video.py` turns a day into a video per
employee (the tab plays it). Following them to other cameras: shirt
colour was tested on 23 Nov and turned down; `reid.py` runs OSNet-AIN
(`reid_osnet.py`, torchreid's MIT code, unchanged; weights in `models/`,
git-ignored, loaded `weights_only=True`) on every 140-H camera's people
who are not at a regular seat of an office, and writes the best match
over 0.70 (by 0.03) as a *possible* sighting with a picture. Only a
sighting confirmed on the tab ("Sightings to check" -> `review_<date>.csv`)
counts as a place. Never confirm one for Shamroze without being sure by
eye. `yolov8s-pose.pt` is downloaded but not used until a day of phone
moments shows it helps.

Faces and following (23 Nov night, HR's permission for these five):
`faces.py` (OpenCV's YuNet + SFace, `models/`, git-ignored) learns each
employee's face only at their own desk (`progress/faces/<code>.npy`,
numbers, never a picture, this laptop only; a stranger in the chair is
not admitted once five are kept) and names them elsewhere only far above
OpenCV's line (SAME 0.55, MARGIN 0.15) -- such a sighting is state "face"
and counts without review (a "no" on the tab still wins). On the ceiling
cameras a face is often too small or from above: no face is no answer,
and the body re-ID's "possible" stands. `building.yaml` is 140-H as places
on four floors and the ways between them (a sketch from the cameras, not a
floor plan -- correct it from the fire-exit plans; `building.problems`
must stay empty, test_progress checks it). `progress_follow.py`, called
from the loop between batches (`pulse`), looks at the five desk cameras
every minute and, once a desk is empty two looks running, at the cameras
nearest to where that employee was (cafe, smoking, meeting rooms and the
mosque a little first) every 30 s for 15 min, moving round each new
sighting -- through `fetch` (gates, private hours) and
`progress_track.observe`, so the same rows, pictures and rules. The
Progress tab draws `building_view.py`'s 3D building: everybody now, and
the day's way (also on the hosted page: codes and room names only).

Campus faces (24 Nov: Shamroze -- HR approved face recognition for the
whole campus, and the staff have been told). `staff_faces.py`: the
members directory (life.disrupt.com, read by the signed-in app browser)
as `people/roster.csv` -- employee ID, name, designation, department,
project; no emails; the Gadits left out, as Shamroze asked -- the
directory photos in `people/photos/` (for the double check by eye) and
their face numbers in `people/faces.npz`. `seat_faces.py`, called from
`room_loop.examine`: the face of whoever sits at each regular seat of a
140-H camera, as numbers per seat and day (`people/seat_faces/`, 14
days); `python seat_faces.py match <days>` names a seat only from 8+
faces whose mean is far above the line (0.45) and clear of the next
(0.10) -- tested on 24 Nov: P3's seat named right (0.53, by 0.12), the
seats seen from above or blurred left unnamed, never wrong. People/ is
git-ignored: never a name, ID, photo or face number in the repo; on the
hosted page only what `cloud_names` lets through (above). A named seat is shown beside its directory photo for a
person to confirm before anything is built on it.

Every desk (24 Nov, Shamroze: "140 ke sab employees ka, jo desk par
baithte hain"): `desk_seats.find_desks` -- every regular seat of 140-H's
office cameras (167 desks, 13 rooms); `desk_watch.py` (from
`room_loop.examine`) reads each desk every pass -- talking / the phone in
a close look every third pass / "desk" (not read) / away -- into
`progress/desks_activity/`, an hourly picture under `frames/desks/`, and
rebuilds `progress/desks.csv` hourly (`desks_data.build`: the five's
rules, plus focus blocks of 60+ min, core hours 11-17, late starts,
after hours, an hourly heatmap). Desk codes are kept by place
(`progress/desk_codes.json`, `desk_seats.stable_numbers`, since 24 Nov
18:09): before that they were renumbered busiest-first every day and at
every restart, so names, pictures and activity given to a code moved
(the old pictures are in `frames/desks_before_codes/`, not to be named
from). Naming desks by hand from their pictures was too hard for
Shamroze (24 Nov): `name_suggest.py [days]` matches each desk's face
(seat_faces) against the gate's frontal faces of named people, the same
days, and suggests a name only where both pick each other; each comes as
one picture (desk sitter | gate pictures | directory photo) in
`frames/suggest/` for a yes / no (`name_suggest.save_answer`, a yes names
the desk). Where people go (24 Nov): the cafe, commons, smoking, parking,
prayer and entry cameras are read at 640x360 by the pass (nvr1/nvr4 sub),
too small for a face; `face_sweep.py`, from the loop's pulse, reads three
of them a minute at full size (main stream, through fetch) for
`cctv_faces`, and a known person's CCTV gallery now takes the gate's
straight-on pictures of them too (`cctv_faces.gate_samples`, named at
0.55 by 0.15). The offices on dvr2/xvr3 are read at 1920x1080 already:
their desks fail by face because the cameras look down, not for size.
For the desks seen from above: the gate keeps a named passer's clothes
(`<time>_ch.._<id>_body.jpg`), desk_watch keeps every desk's sitter's
look (OSNet, `progress/desk_looks/`, every 15 min), and
`clothes_match.py <day>` pairs them the same day -- first scored on the
known desks; suggest nothing from it until it is right there. Every desk
has a report card on the laptop (unnamed: "Desk <code>"), and a desk
named on the tab joins the board by itself (`progress_data.desk_people`).
Far desks and old recordings (25 Nov night): rooms.yaml `zoom:` regions
per camera are read again by `room_loop.detect` in 640-px tiles at twice
the size, in office hours only (Basement ch 23/25's far rows), by the loop,
verify_live and check_room alike. A desk seen by two cameras: `also:
[[rec, ch, x, y]]` on a progress.yaml person. `replay_day.py <day> <from>
<to>` reads the recorders' recordings (playback, read only, one login try,
140-H only, never private hours) every 5 min and writes seat notes and
one-camera passes to `seats/replay/`; progress_data reads them beside the
loop's (the loop's gaps by default, `--all` for a camera the loop saw
badly). Desk pictures for naming come from the same playback
(Dahua `/cam/playback`, Hikvision `/Streaming/tracks/<ch>01`). The report
card opens with a desk score (at the desk 50%, stretches of an hour+ 30%,
on time 20%) -- time at the desk, not the work's worth.
The Progress tab's "Every desk at
140-H" (laptop only) shows the day and the usual week; a desk has a name
only where one is known. `desks_data.py` stays pandas-only for the
dashboard (test_dashboard checks its imports).

Savings & peak (18 Nov): the dashboard's "Savings & peak" tab is
`savings.py` -- the scoreboard (meters against the last bill and the same
month a year ago; what cooling empty rooms cost, this week against the
last, on the rooms both weeks watched) and every room's peak-hours cost.
`weekly_report.py` mails the same every Monday from 09:00 (the loop starts
it, `room_loop.weekly_mail`) to `REPORT_TO` -- an address that lives only
in `.env`, never in the repo -- from `SENDER_EMAIL`. By hand:
`python weekly_report.py --preview x.html` (nothing sent) or `--send`.
`ledger_data.py` is the page's reading of rooms.yaml and of the ledger,
shared with the mail so both say the same figure.

Solar (20 Nov): 140-H's array, 63.85 kW, behind the ground floor +
basement meter, went up 1 Oct 2026 and was on test all October (a neutral
fault); it works in full from November. rooms.yaml `assumptions:` holds
`solar_kw`, `solar_since`, `solar_full_from`; the Energy page's "Solar:
before and after" compares the last bill before it (September) with the
readings since, the first floor meter (no panels) as the control, and
"This month's bill, meter by meter" puts each meter's pace at its own last
three bills' rupees a unit.

Desks (13 Nov): `seating.yaml` holds the admin team's seating sheet as
counts only -- desks per room, how many given to somebody, by team -- and
which camera rooms see them (`rooms:`). The sheet itself has people's
names: never commit it, never copy a name into the repo. To refresh,
download its "seating" tab as CSV and run `python import_seating.py
<file.csv>`, then delete the CSV. The dashboard's "Desks" tab (and "Desks &
space" on the front page) puts the cameras' head counts against it.

Where people sit: the loop writes each counted person's place to
`seats/<date>.csv` (numbers only, this machine only). `python seat_map.py`
turns a day of them into seats per room (`seats.txt`) and a picture per
camera in `frames/seats/` -- local, never committed.

How many units run in a room (for "5 of 6 running" and the live kW on the
campus page) goes in `room_events.ac_units_on`, which an administrator adds
once with `sql/09_ac_units.sql`. Until then the loop writes rooms without
it and says so once; restart the loop after the SQL is run.

## 1 Dec, evening (product pass; the night without Claude)

* Shamroze sent ChatGPT's product-vision brief "as a benchmark, not orders"
  and asked: a CEO must decide from the Presence page; meter entry "enter
  karun foran chale jaye"; maintainable without Claude; international.
* **Today** tab (`today_view.py`, `show_today`): the default tab. Rupees
  only for a unit a camera sees running; a private-hours room is no fault.
* Meter form: `st.form(enter_to_submit=True)`; past days in an expander.
* Presence top: `employee_report.ceo_brief` -- teams only, a cut-short
  export day is "so far", never absence.
* Today also follows the brief's "Today's Operations" (Part D/I2): each
  "Do now" item says since when, how sure (a camera sees the unit, or not),
  rupees where known, and whose job; "Since yesterday" (AC ledger today so
  far vs yesterday to the same clock); last night's work in data health.
  "When each team is in" (`today_view.dept_hours` / `hours_html`, Shamroze:
  "creative dept me itne bje ata ... maintenance plan"): office staff by
  department, half in / 80% in / leaving / 90% gone over 10 working days,
  and the quiet window -- workforce out, teams of 3+, no person.
* 1 Dec night (Shamroze: waste only for ACs the cameras see; the meters'
  units on Today): `energy_rooms` keeps `seen_waste_rs/kwh` (a unit a
  camera saw running in an empty room); Today counts only those, and the
  rest is one quiet "not counted as waste" line. `today_view.power` /
  `power_html` + `rooms_dashboard.today_power`: units of the last whole day
  per meter, the AC a camera measured over the same two readings, this bill
  so far / expected, the last bill and the same month 1 and 2 years before
  (not so since 23 Dec, "Whose month is a bill"; it said: the month it starts
  in). The rated-kW guess for unread units came out above the first floor
  meter -- never put beside a meter. App audit: docs/app_audit_2026-12-01.md
  (`cached_summary`: the attendance summary once per export, not per 5 min).
* `night_jobs.py` (loop, 23:30): desk_ada, places_replay x2, desk_match
  --nightly, `desk_assign.py --apply`, entrance_backfill, gate_match.
  `desk_ada.py` and `desk_assign.py` are in the repo now (code only).
  22 Dec: the replays stop at their time limit every night (140-H near
  16:50 of 21:00), so `places_replay.spread` reads each half hour first,
  then the quarters, then the rest: a cut night leaves the day read thinly,
  never its evening unread.

## 1 Dec, morning (Presence for everyone at 140-H)

* Shamroze: "100% employee ... 140H ki to 100% bnao ... not in sight ksi
  me na ae ... assume krna bs isi data se". 140-H's page went from ~71 of
  146 employees with a camera day to 139 of 149.
* `desks_data.named_seats_missing`: a named desk that dropped out of
  progress/desks.csv keeps its person on the board and in the nightly
  check (18 desks / 16 people had silently fallen off).
* One-to-one assignment (scratchpad assign_eval.py, Hungarian over punch
  timing z + AdaFace desk faces), measured 5-fold on the desks known by
  face or hand: score 1.5+ 95% right, 1.0+ 86%, under 1.0 27%. Only 1.0+
  and not "doubt" is named; `people/named_by_assignment.csv` (strength)
  + named_by_attendance.csv (so the nightly check can take it back);
  the card says "a strong / good match". Do not name under 1.0.
* `progress_data.nodesk_places`: everyone the board has no desk for
  (desk staff without a desk, the workforce) gets a camera day from faces,
  the gate and the machines; the loop's publish works it out every 15 min
  (`progress_track.nodesk`), saves progress/nodesk_latest.json for the
  laptop and sends it inside the `_attendance` row (`att["nodesk"]`);
  `productivity_view.employees(..., nodesk=)` puts it on e["nodesk"].
  `desk_face_hits`: a desk's hourly picture naming its sitter (0.45 /
  0.10, 77 of 82 = owner on known desks) gives a person without a desk the
  sitting stretch round it -- hot desking.
* Wording: never "not seen" -- the unplaced time inside is "in the
  building, where no camera reads faces". Coverage counts the days places
  were tracked.
* The campus day (`employee_report.campus_day_html`): everyone's day as
  one line, by department -- an expander on the Presence page.
* Office boys and janitorial ("judge their productivity according to the
  work"): `employee_report.crew_day` / `crew_work_html` (a panel per group
  in the Workforce section) / `crew_card_work_html` (their card) -- the
  machines' in-out, hours, outings first; then faces: places, moves, a
  janitor's rounds, an office boy's pantry-to-office trips. Never a score:
  their faces are caught rarely (most not at all on 30 Nov). Tested and
  dropped: uniforms (none), tea trays by "cup" (0 in 300 frames). The
  lever left is operational -- a coloured vest or badge would let every
  camera count their rounds area by area. 141-C/D's desk-less camera day
  too (`nodesk_path`, `_attendance_141`).

## 27 Nov, night

* **141-C/D Progress** (Shamroze: "141c/d me bh bnana ... 140H ki tarah
  dept wise", same password): `PROGRESS_CAMPUSES` in rooms_dashboard
  (campus -> the machines' place prefix, where its visitors punch). Its
  employees are those with half their punches at "141-D ..." machines;
  no 141 desk is named in a camera yet, so the score is attendance alone
  and the page says so. Hosted: the loop sends `_attendance_141`
  (progress_track.OTHER_CAMPUSES).
* **Monitor** tab (his picture of a plant-monitoring dashboard):
  monitor_view.py + rooms_dashboard.show_monitor, both campuses.
* **Attendance link** he sent is a Looker Studio report behind Google
  sign-in (his own Google account): he must sign in to the app
  browser himself; until then HR's export (people/attendance/) is all.

## Handoff -- 25 Nov, 19:25 (read this first in a new session)

Everything that runs is pushed (396598b); the loop and the laptop
dashboard were restarted at 19:20. The previous session's plan, scratch
scripts, the review PDFs and the face study are in
`people/session_handoff/` (git-ignored: names and IDs live there) --
start with `people/session_handoff/night_plan.md`,
`people/session_handoff/face_agent/REPORT.md` and the memory files.

* **Productivity page (the CEO's, 25 Nov)**: Progress tab, top --
  `productivity_view.py` + `rooms_dashboard.productivity_section`. Filters
  by business unit (roster "project") and department; the campus figures;
  business units and departments; the departments as sections to open,
  each a table (directory photo, productivity bar); a click on a line, or
  "Find an employee", opens a profile: scores and parts, a bar chart with
  the department's colleagues (theirs marked), every day's IN/OUT by the
  machines, the camera's day and building map where their desk is seen.
  (Since 23 Dec attendance and desk, half each.)
  Productivity = attendance 40%, desk 40%, desk activity 20% (computer,
  and not phone/talking, as shares of desk time where read); a part not
  measured gives its weight to the others. CSV download for submission.
  140-H's employees = at least half their punches at 140-H
  (`attendance.HOME_SHARE`): 144 + 3 board-only = 147; ~84 from 141-D are
  visitors, left out and counted. Hours count only days ending on an OUT.
* **Report cards (25 Nov night, Shamroze: "naya banda bhi samjhe")**: the
  Progress tab is ONE way in -- department cards -> its employees as cards
  (their productivity beside the department's, hours a day, usual in/out)
  -> a report card (`employee_report.py`): average and today so far, why
  above/below the team, strong / weak points against the department
  (5+ measured, else all 140-H -- Microsoft Viva's floor), early signs
  against their OWN usual (long days, hours falling, later in, earlier
  out, days missed), a factor strip and an IN/OUT days chart (HTML rows,
  readable on a phone). From big companies' practice: a long day is never
  credit, quiet is no merit and only a lot of talk is mentioned ("may be
  work"), breaks shown neutrally, the work's results not measured (said
  on the card). The rest (desk cameras' board, every desk, attendance
  lists; laptop: naming tools, videos) behind switches at the bottom.
  HR's export cut mid-day (25 Nov, 12:21) no longer counts anybody absent
  (`attendance.cut_short`). The laptop clock runs ~160 s fast (Windows
  time not syncing) -- `attendance.clock_offset` measures it per day;
  syncing it waits on Shamroze.
* **Streamlit gotcha**: two `<style>` blocks on one line in st.markdown
  leave the second open and swallow the page; keep each style block its
  own markdown block ("\n\n" between them -- productivity_view._styles).
* **Submission files** (local): people/session_handoff/report/
  productivity_<day>.pdf (from the page, directory photos only) and
  video/140H_employees_<day>.mp4 (+ _phone.mp4, camera pictures: never
  shared beyond Shamroze).
* **Face verification (background study, REPORT.md)**: the gate's face
  names are ~96% right by the machines; the gap is coverage. Top ideas:
  attendance-gated naming at 0.45 (+48% punches named), galleries built
  from OUT punches (+87% crops named), and three no-risk fixes first
  (store the live face numbers, stop the crop file-name clash losing
  17.5%, correct the gate clock +162-165 s). Not built yet.
* **Desk names**: 51 named desks (people/desk_names.csv), about 56 people
  on the hosted board. Round 2's review is applied; refused pairs are in
  people/desk_names_rejected.csv (desk_match never re-pairs them), four
  waiting for a clearer picture in people/desk_names_pending.csv.
  Punch timing is the only strong evidence (about 85% right at round 2's
  bar), so a machine-only name goes through ONE review PDF
  (session_handoff/review_pdf2.py; Shamroze replies only the wrong
  numbers). Next: round 3 (session_handoff/desk_candidates.py, then
  pick_candidates.py; P4's ID as a row in it).
* **Not useful (tested)**: clothes from the gate to the desk, and the
  seating plan in Downloads (January; people moved).
* **Waiting on Shamroze**: P4's identity; a current seating sheet with
  Emp Codes (optional); HR's newer exports for the days after 25 Nov.
* **Schedules die with a session -- recreate them**: the night round
  every 2 h at :17 (A night on its own), a resume check at :07 and :37
  (one loop, cycles.csv under 15 min, then the plan). The 25 Nov 16:17
  round was skipped for the handover.

## Handoff -- where the campus face work stands (24 Nov, 12:35)

For a new session: everything that runs is in the repo; everything that
names a person is on this laptop only. Read this, then docs/night_log.md.

* Runs in the loop (room_loop.examine / main): `progress_track` (the
  five), `progress_follow` (desk cameras every minute; follows a leaver),
  `seat_faces` (faces per regular seat), `desk_watch` (every desk's
  activity -- pose: a hand to the head is a call; screen seen = computer,
  else "desk"), `cctv_faces.observe` (named people seen off their seat ->
  people/sightings/), `entrance_watch` (Entry H main stream on a thread:
  faces on the way out, frontal only, names at 0.50 by 0.10, photo or CCTV
  gallery), and hourly `desk_watch.rebuild` (seat names by face,
  progress/desks.csv, the CCTV galleries).
* By hand, at night: `python entrance_backfill.py <days>` (the recorder's
  playback of Entry H, lunch 13:00-15:30 and evening 17:00-22:00, real
  time, resumes from people/entrance/backfilled.txt), then
  `python gate_match.py` (a desk for a person after 2+ votes over days).
* Local only, never in git: progress.yaml (names of the five),
  people/ (roster, photos, faces.npz, cctv_faces.npz, seat_faces/,
  entrance/, sightings/, desk_names.csv, seat_reviews.csv,
  seats_identified.csv, desks_by_gate.csv), progress/, frames/, .env.
  A new machine has none of it: the code runs and names nobody.
* The Progress tab (laptop): Who sits where (Yes/No on seats named by
  face), Every desk (day, usual week, heatmap), Name the desks (one desk
  at a time, 24 Nov: its hourly pictures with the sitter in a yellow box
  -- `desk_watch.mark_seat` -- the directory picker, and the chosen
  person's directory photo beside it; it saves only on "Save", never on
  a change -- the old grid wrote blanks when the page errored. Names
  given there are certain and become CCTV galleries). The hosted page gets codes and numbers, and the
  named employees' name, ID and directory-photo icon (`cloud_names: true`
  in progress.yaml) -- never a camera picture.
* Session schedules die with the session -- recreate in a new one: the
  night audit every 2 h at :17; a resume check at :07 and :37; on 24 Nov
  18:43 the day's seat-face match and review sheet, 22:37 the gate
  backfill of 19, 20, 23, 24 Nov then gate_match, and the 21:33 Progress
  accuracy report.
* Checked by eye on 24 Nov (72 hourly desk pictures): presence at the
  campus's desks ~80% (36 pictures whose seat could be judged; the five's
  desks 97%); the "talking" rule called seated neighbours visitors on all
  6 read passes -- now one person one desk (desk_activity.assign_desks,
  desks_data.assign_notes) and a visitor must stand and sit at no desk.
  32 of the 72 pictures had the seat off-centre (desk_crop holds the
  square inside the frame): the hourly pictures now carry a ring on the
  seat (desk_watch.mark_seat) -- judge a desk by the ring.
* Open when the session ended (24 Nov 12:35), in this order:
  1. Shamroze: the two "Sightings to check" of P2 at 140-H Reception
     (12:14 and 12:19, scores 0.73 and 0.75) are the receptionist, not
     P2. Write "no" for both (`progress_data.save_review(day, time,
     "P2", "140-H Reception", "no")`; the exact HH:MM:SS times are in
     P2's `focus["possible"]` from `progress_data.build`).
  2. Rebuild `rooms_dashboard.show_sightings` the way Name the desks is
     built (Shamroze: "1 line me 1 image do or agay uska name dalne ka
     kaho me choose krlunga"): one picture to a line, and beside it "who
     is this?" -- the directory picker, saved only on a button. A pick
     that is the employee the network guessed (their ID known from
     progress.yaml or a named desk) is a "yes"; any other pick is a "no",
     and is kept as who that picture shows (a local file under people/),
     ready to feed that person's CCTV gallery.
  3. False body re-ID matches: somebody sitting at a regular seat (any
     desk `desk_seats.find_desks` found, the reception desk included) is
     that seat's sitter, never a sighting of somebody else -- leave them
     out before matching in `progress_track` (reid runs on "people who
     are not at a regular seat of an office"; the reception desk slipped
     through).
  4. Done 12:34: the restarted loop's publish put a name, ID and a
     3-4 KB `photo` in P3's and P5's progress_days rows, and
     `progress_view.page` draws their icons from them. Not yet seen by
     eye on Streamlit Cloud itself (its redeploy installs `pillow` from
     requirements.txt) -- ask Shamroze to look on his phone.
  5. Waiting on Shamroze: whether to build a card like P1-P5's for every
     employee whose desk he names in Name the desks (laptop, and name and
     icon on the hosted page). He is naming desks now; his first three
     (Admin Room dvr2.9-1, -2, -4) were blanked at 12:16 and need
     picking again.
  6. Recreate the session schedules listed above.
  Later: check the gate's and the cameras' sightings of named people by
  eye; label a fresh set of boxed desk pictures to measure computer /
  phone / talking at the campus's desks.

## Checking the counts are right

* `python field_audit.py` — doctor, `verify_live` (the page against the
  cameras, two rounds, a picture of every disagreement in `frames/verify/`),
  `ac_survey` (full-size frames of every AC room) and, out of working hours,
  `check_room --all` (every detection drawn; at night each one is a ghost).
  One zip at the end.
* `python verify_live.py --room "Creative Room" --rounds 3` — one room.
* `python verify_live.py --room "X" --watch 10` — stand in a room, see it.
* `python collect_pack.py` — six rounds of every camera, ten minutes apart,
  with what the page said each round, in uploadable zips.

Reading `verify_live`: **GHOST** page says people, none visible — often the
loop a pass behind; repeated, it is an object. **MISSED** a person nobody
counted. **FOLLOWING / PASSING / DRIFT / FAINT** are not faults.

Fixing:
* An object read as a person, somewhere **nobody sits** (a chair beyond a
  glass wall, a shoe rack, a coat stand): an `ignore:` box in `rooms.yaml`
  for that camera, in that camera's own frame pixels. Never over a seat
  people use — that hides them too.
* A thing nobody sits at (22 Dec, `fixed_things.py`): found by itself. A box
  that comes back to the same pixels on 5+ of the last 12 days, at 4+ hours, with
  a low usual score and hardly another box ever there, goes to things.json
  (local; a night job), and `room_loop.detect` leaves out only that very box
  (IoU 0.80, no surer than it ever was) -- not whoever stands in front of it.
  The first night: 51, right by eye every one (a fire extinguisher with a named
  desk on it, 16 digits of cameras' own clocks, table legs, leaves), 1,700 false
  people in twelve days. `python fixed_things.py --show`. An `ignore:` zone is
  still for what this cannot see: people behind glass, a thing that moves.
* A room's own `conf:` or `conf_after_hours:` (strict only at night) —
  never a building-wide change for one room.
* One person boxed twice (21 Dec: body, and body with chair -- 755 of a day's
  15,532): `room_loop.one_each`, inside `detect`, so the loop, verify_live and
  check_room agree. A box 95% inside another is the same person (23 Dec: any
  such box; before, only one half as large or nearly as wide, and 159 on
  22 Dec were still counted twice; docs/truth.md). Never lower `--iou` for it, which
  joins neighbours.
* A room of several cameras counts its busiest one (`room_loop.head_count`,
  used by the loop, verify_live and the 3D's quick look alike). Where the
  cameras see different desks that is too few: `count: sum` in rooms.yaml, and
  `elsewhere:` gives each camera the parts another of the room's cameras
  counts (by the feet; 21 Dec: Basement, Marketing, Room 17, Pantry, 141
  Rooms 6 and 7; before it, Prompt Cafe). Find the shared desks from the seat
  notes -- seats of two cameras that come and go together -- and check by eye
  on recordings of several hours. Never fewer than the busiest camera.
* One person counted in two rooms: `also_in:` gives a camera the desks another
  room counts (DL Department and Marketing look at one table). They keep the
  room in use and are not added to it. Seen through glass into the next room:
  an `ignore:` zone instead.
* A camera that was moved makes its old `ignore:` zones wrong: Marketing's
  doorway zone lay over three people's desks for a month (21 Dec). After a
  camera moves, look at every zone it has.
* An AC's view check (`anchor_roi`) goes on something screwed to the wall,
  never on another unit: 141 Finance Room's sat on a floor unit that was taken
  away (21 Dec), and the split beside it went unread.
* A squeezed picture (1080N, e.g. 960x1080/1088) is widened in
  `room_loop.ANAMORPHIC`; a new squeezed size goes there.
* A camera looking through glass into the next room: zone the next room.

At night (after hours) the loop leaves out a box whose pixels have not
moved for 40 minutes (`room_loop.drop_still`, 14 Nov): empty black chairs
in infrared score like people (0.35-0.67) and real people at night as
little as 0.28, so no bar separates them, but a chair never moves. A
sleeper stirs within half an hour and is kept. What it leaves out goes to
`still_spots.json` (local), which `verify_live` treats as a zone -- so a
chair it set aside is not reported MISSED. Its clocks survive a restart
(15 Nov): each pass keeps them, with the small grey picture each camera
was last compared against, in `still_state.npz` -- pictures, so local and
ignored, never a private-hours room, removed by day.
And (23 Dec, `room_loop.drop_alone`) a box under 0.45 counts after hours only
where somebody was plainly seen in the room (0.45 or more, any of its cameras)
within the half hour before: of 70 that were alone, 61 were things by eye
(docs/truth.md). By day nothing of this applies.
What a rule keeps on a room needs a name of its own: `plain_at` is this one's, `sure_at` is `remembered()`'s by day. On
23 Dec both were `sure_at`, and the first pass of office hours would have failed on every room with somebody in it.

## Air conditioners

Only units whose display the camera can see can be read; see
`ac_units.yaml`. Calibrating needs the unit switched on and off once:

    python calibrate_room.py --live --room "141 Finance Room" --channel 30 --roi 1083,90,1105,115 --write
    python calibrate_room.py --live --room "141 Room 32 (2nd floor)" --channel 25 --roi 1626,6,1646,28 --write

Calibrating from the data, without anybody switching units by hand
(Shamroze, 13 Nov: "calibrate them yourself"): the loop keeps a frame of
every camera that can see a unit every ten minutes, day and night, in
`frames/ac_keep/<date>/<HHMM>/` for three days (never in git; private
rooms are never opened, so never kept). Each morning look there for a
unit switching -- a clean local step at a unit's display or louvre with
the room's lights unchanged -- and calibrate from the frame either side.
A camera that goes infrared at night needs its own night calibration: an
`infrared:` block inside the colour one in ac_units.yaml (same units, same
order, measured on infrared frames), or `colour:` inside an infrared one
(Admin Room). A unit seen face-on by a second camera goes in `also:`.

14 Nov, on site with Shamroze: Prompt Cafe 3 of 5 (both 2.5 t Generals on
ch14, one Kenwood on ch20; `unseen_units: 2` until the other two are in a
camera) and the Mosque's two Kenwoods (ch6, by their displays). Two
lessons: `calibrate_room --add` puts a unit under the room's FIRST camera,
so a unit on another camera must be moved into an `also:` block; and a
unit's view check (anchor) must not take in the recorder's clock or date
-- give it an `anchor_roi` clear of them (the cafe's unit 2 and the
mosque's top unit). `docs/camera_work_list.md` is the list for the camera
team, building by building, from Monday 16 Nov.

19 Nov, from the kept frames with nobody switching (Shamroze: "calibrate
it yourself"): 140-H Reception's split (nvr1 ch11, by its louvre) and
floor tower (ch16, in `also:`, by its front outlet). Two more lessons: a
louvre that swings reads, at its narrowest, as dark as a shut one -- put
`dark_max` under every shut frame, so a narrow swing is "not seen
running" and never the other way round; and a tower whose front panel
slides open changes the view round its own box, so every running frame
read as "the camera has moved" until it got an `anchor_roi` on the
tower's top. Before restarting, replay a new block over every kept frame
against periods checked by eye: a "running" in an off period must be
zero. docs/ac_camera_audit.md has every camera of both campuses and the
units it sees, and at its top the follow-up table (units / in camera /
calibrated) -- keep it current after each calibration. "In camera" per
room is rooms.yaml's `in_view:`; the campus page's "Units a camera reads"
tile counts it live against what is calibrated.

20 Nov, same way: Marketing M1 and the ch13 Kenwood, Basement ch25 Haier.
One more lesson: a view check over a plain white face can pass a wrong
view -- the Kenwood's default region matched the wall the camera saw
before it was moved, 0.57-0.79 in the evening light. Score every new
block's view check against frames from before the camera's last move
too, and if one passes, give the unit an `anchor_roi` on something with
shape (its badge, logo or edge), clear of the louvre and the clock.

17 Dec, the cafes checked against the recordings (Shamroze: "videos se
compare kro ... c k cafe k"):
* Every verdict of 141-C's six towers and Prompt Cafe's three read units
  was checked by eye over 15-17 Dec, and against `ac_rec_grab.py`
  playback where in doubt.
* Two fixes:
  - Tower 6's view check had a folded table-tennis table stood in it, so
    it was moved to the patterned wall.
  - Tower 2's vanes stood ajar for five hours and read "off". New
    `doubt_std`: a contrast between shut and open is unread, never an
    "off". Set it over every shut frame kept.
* `ac_trust.py`, a night job and the first step: every calibrated AC
  camera's day through `ac_detect._read_block`, to ac_trust.json (local).
  - The Facility Manager says "its AC camera stopped reading" when a camera
    was refused on half the light office hours or more.
  - It found 141 Room 27's camera (cd_xvr1 ch 7) swapped: a 1280x720
    picture and another view, no AC in sight. That waits on Shamroze.

141 Finance Room, 141 Learning Center, 141 Room 32 and 141-C Cafe are done
(12 Nov, on site with Shamroze). Learning Center and Room 32 have three
units each and one readable (the floor unit's louvres; the flap of the unit
above Room 32's TV); the cafe has six 2-ton towers and five readable on
ch14 by the louvre at the top of each. `unseen_units` in ac_units.yaml
keeps an "off" in those rooms as unknown. 141 Assembly Meeting Room's unit
is in no camera (now `ac: hidden`). The "25"
on Learning Center's split unit is an asset number, not a display -- never
box it. A flap or louvre that opens when the unit runs reads as well as a
display does, and better than a display too small to see.

## A night on its own

Each round, every two hours:

1. `git pull`.
2. `python field_audit.py`; read `field_audit_*/verify.txt` and look at
   the pictures it names (and `frames/*_boxes.jpg` at night).
3. Fix what is clearly wrong, as above. Leave what is uncertain for
   Shamroze, with the picture's file name.
4. Tests, `git status` (no pictures!), commit, push.
5. If `rooms.yaml` changed: `restart_loop.bat --evidence --alerts`.
6. Add two or three lines to `docs/night_log.md`: the time, what the
   audit found, what was changed. Commit it.

In the morning: look through `frames/ac_keep/` for units that switched
(day and night, see "Air conditioners") and calibrate what is clean; then
a short Roman Urdu summary — what was found, what was fixed, which ACs
were calibrated, what needs a person.
