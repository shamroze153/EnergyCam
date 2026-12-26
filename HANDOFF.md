# EnergyCam: handoff -- START HERE (updated 23 Dec 2026, 09:00)

**Prompt for a new session (Shamroze pastes this; 23 Dec):** "C:\hfm_energy_project mein kaam wahin se jaari rakho
jahan ruka tha. Pehle CLAUDE.md, phir HANDOFF.md ka sab se upar wala hissa ('ABHI KAHAN HAIN') parho aur us ki list
ko number se karo. Loop chal raha ho to doosra loop kabhi mat chalao. Har tukda tests ke baad push. Mujhe short Roman
Urdu mein batao."

## ABHI KAHAN HAIN -- where it stands now (keep this list current: tick, add the time, push)

Everything written is on GitHub main; what may not be there (names, faces, pictures) is on this laptop, below.

0. 24 Dec, 22:40 "AC looks ON" alerts and the Monday report are live (CLAUDE.md, "An AC that only LOOKS on"). TO DO: ask whether the split
   of 141-D MR01 really ran from 23 Dec, 14:27, on (looked at 25 Dec 00:35: its flap still open, light unseen); if it did and shut after, `flap_runs: true` for it. On Monday
   28 Dec after 09:00: did the report reach Slack (weekly_report.log, empty_hours_sent.json)?

   26 Dec 13:00, from the night's tally (3 NO): two were the tally's own (an afternoon's "First 10 in"; an AC "on" by its flap alone
   before 21 Dec 13:31 taken as read), one the page's ("2d in empty rooms" for 61.6 h, now 62h). FOUND beside them: one smeared picture
   (141 Room 20, 10:51) read "off", its alert was closed as "switched off" and the next said "since 10:57": an off after running
   is believed at the second look now (`Room.observe`, `off_once`). 141 Room 20's split runs since Wed 23 Dec, 18:16, nobody in
   (looked at by eye), told of on Slack four times: nobody has switched it off. TOLD HIM 12:50, and asked him 6f
   (one more word at 18:30): waits for his yes. The loop restarted 12:47, first pass good; the tally again at 12:53: 87 of 87.

1. [x] 08:30 The night's jobs are done; the rest of 140-H's recordings goes on tonight. Known well after it: 140-H 136
   of 152 people with their hours (30 the whole day), 141-C/D 101 of 226. Desk names: 83 proven, 27 backed, 9 held.
2. [x] 08:31 The loop restarted once (pid in Task Manager: one `room_loop.py`). Everything of the night is live. Seen
   after it: 126 rooms a pass, waiting 74-95 s (114-159 before), 1.7 GB (2.8 before), gate counter 5 looks a second,
   nothing let pass but the water tank's board (it is off). `verify_live` at 08:38: 103 rooms agree; the 10 "ghosts" were
   people who had walked through minutes before, the one "missed" a cleaner who came in between two passes.
   140-H's Presence: 35 report cards opened, none with a part missing.
   The 3D's quick look runs from 10:00 (21 places, seen 10:09). DONE 20:40: the act-now picture blurred the new way
   (141 Room 20, its light lit, nobody there; Slack told of it at 20:15). DONE 10:40: rooms in use by faint boxes alone, 5 of 5 were people.
3. [~] SENT to Shamroze 23 Dec 09:00, waiting for his reply: the 13 doubtful names, people/session_handoff/Shak_23_Dec.pdf
   (local, to him only). His reply is
   the WRONG numbers -> `python desk_face_name.py --answer 3,5`, which names every row he does not call wrong: only
   when he has answered. The list before it: people/face_review_numbered_22_Dec.json. Ask him also about desk
   xvr3.5-10 (its name was moved there from xvr3.8-2 by the machine).
4. [x] 23 Dec 09:00 The morning report to him, short, in Roman Urdu: docs/night_log.md (23 Dec) has all of it. Say plainly: some
   screens had stayed clear in blurred pictures (people never); hours at a desk will look higher (they were a third
   too short); "phone / talking / computer", his wish of 23 Nov, was right one time in three and is off the card.
5. [x] 23 Dec 07:35, two ideas tried on the real data. a. "What is different today": of 1,184 room-days 9 were far from
   their usual, so no card of it; but one was the finder missing somebody all day, so the AI Facility Manager now says
   which room was far emptier than on any day of four weeks (`office_use.fallen`; Room 21 and Old Finance Room for 22
   Dec), and an office about to be read empty is put to the old finder too. b. "Cool outside, AC still on": 97 of 1,150
   kWh in 1-22 Dec, about Rs 7,100: a line in "Ways to save" (`save_ideas.COOL`, measured once; again in February).
   LOOKED AT 08:50 on their recordings: 140-H Board Room and Old Finance Room really were all but empty on 22 Dec, the
   finder missed nobody there. But people in the garden, seen through the Board Room's glass, were counted as in it: a
   zone in rooms.yaml, live from the loop's NEXT start (small: 11 looks in two weeks, no restart for it alone).
6. [~] 23 Dec, from 09:15, his "is ke ilawa jo kaam karne hain ... 10/10 banao": the pages read by day as a stranger would.
   a. [x] 10:00 front door and Overview: "First in 5:00" and "last out 11:37 night" were not true on any of 13 days
      (people are in all night); now "First 10 in" and "Most gone yesterday". A finished day's rooms say "past midnight",
      not "still in"; "no AC wasted" only where a camera reads the AC; 61 rooms, not 62.
   b. SEEN: 141 Room 20's split ran 28 hours, Mon 21 Dec 13:31 to Tue 17:30, with nobody in (true by its pictures).
   d. [x] 23 Dec 10:05 A bill's month is K-Electric's (CLAUDE.md, "Whose month is a bill"): the Today card's "57% less
      than Dec 2024" was 8%; 140-H's December bill (Rs 7.4 lakh) had come while the CEO view foretold it at 11.
   e. [x] `verify_live` by day, 09:48: 105 of 126 agree, nobody missed; the two "ghosts" a corridor and the street.
      141's Presence no longer calls people "away" whom no camera catches (56 came daily to the machines' last day).
   g. [x] 10:04 THE LOOP RESTARTED AGAIN: at 10:00, the first pass by day after the night's new rule (drop_alone) would
      have failed on every room with somebody in it (two rules kept something on a room under one name, `sure_at`; the
      night's is `plain_at` now). let_pass.csv said so at its first line. Nothing was lost; three clean passes since.
   h. [x] 10:15 Camera health: the gym's private hours are no fault (it led the list with 34 h); mended cameras are named
      "Well again"; readable on a phone. 61 rooms on every page; the chat compares this bill with other years.
   i. [x] 10:28 `verify_live` by day's own rules (from 10:00): 4 rooms of 126 to look at, no real fault by eye: in Room 26
      somebody does sit by the bright door (the page was right, the check blind), the others were people coming and going.
   j. [x] 24 Dec 10:55 Old pictures nothing reads (frames/ac_live, frames/ac_watch) and the 3D trial's depth maps are gone: C: 4 -> 10 GB.
   f. ASK HIM: one more word on Slack at 18:30 about an AC told of by day and still running in its empty room (one
      message in two weeks; Room 20 ran 28 hours after its only one). Written and tested, OFF: `PEAK_REMINDER=1` in
      .env and a loop restart turn it on, only on his yes.
   c. FOR SHAMROZE: the water tank's board has not answered once since 10 December. TANK_URL is 192.168.222.10, a
      network this laptop is not on (WiFi 10.17.x): the board must be on the laptop's WiFi, and its new address in .env.
   k. [x] 23 Dec 11:45, his "mjhe bharosa nahi hai ab ... sab number tally karo": every page of both campuses read, and 87
      figures added up again by other code (`checks/tally.py`, every night too): 87 agree now, 7 did not in the morning.
      Put right: two sums of "could save" (2,244 / 2,200), three kinds of "7 days", an AC's hour at full power on two pages,
      140-H's January bill (Rs 5.4 -> 4.7 lakh: the days to come were priced at four weeks' level, use has fallen since),
      a room's evening told two ways. CLAUDE.md, "One thing, one figure".
   l. [x] 23 Dec 12:10, his ask: the chat's "Most waste" (rooms, rupees, hours, a blurred picture of each) and "What I
      watch" (places, cameras, ACs read, both campuses); Hindi letters understood. `waste_view.py` makes the pictures every
      night. TO LOOK AT 24 Dec morning: its step in people/night_jobs_last.json.
   m. [~] 23 Dec 13:10, strategy item 3: the board's kept days were wrong for 6 in 100 (the desks beside a person had moved
      since), and "every desk" was worked out whole every hour for the same reason; both fixed (CLAUDE.md, "Hours at a
      desk"); in the loop since 13:02. 13:20: a board reads each file once, not once a person (43 people: the same
      answers, a third of the work a person). In the loop since 18:43. "Every desk" took 17 s at 13:11 (124 and 137 before).
      15:05: somebody's today is worked out once a board, not three times (`progress_data.day_line`): 83 people 16.5 s ->
      12.6, every answer the same; what is left is spread thin, nothing big to take out. 20:40: the board is 9 to 14 s a pass (97 in the morning),
      a pass 281 to 297 s, one every five minutes.
      `checks/tally.py` at 14:45: 87 figures of 87 the same.
   n. [~] 23 Dec 17:20, from looking at the emptied rooms' own pictures: a camera with NO picture read as an empty room
      (141-D Squat Wolf Room 2, unplugged), and two cameras of 141's 2nd floor had changed places (Room 24 / corridor,
      since the weekend of 19 Dec). Both put right; `view_check.py` finds such a thing by itself every night (CLAUDE.md,
      "Every camera's view"). All 197 cameras of both campuses held against older pictures of them: no other. The pages of
      20-23 Dec keep Room 24's and that corridor's wrong counts (never waste: Room 24's AC is in no camera).
      TO LOOK AT 24 Dec morning: "every camera's view" in people/night_jobs_last.json; it can speak for every camera
      from 25 Dec (a day before is needed). DONE 18:36, after dark: 191 cameras of 192 are 13% flat at most, the
      unplugged one 97% (the bar is 70%).
      FOR IT, by Shamroze: plug in Squat Wolf Room 2's camera (cd_nvr3 ch 6).
   o. [x] 23 Dec 17:30: 19 people's named desks have stood empty for five days; five of them had a desk score of 0 to 3 of
      100 from somebody passing by (card 22 where it should say 77). A day under 30 minutes at a named desk is no day of
      its owner's now (`productivity_view.own_days`): 90 of 378 cards changed, hours a day 6.4 -> 7.5 for those, nearer the
      machines' own. Page only, no restart. The 19 names wait for their faces at another desk (the night's
      desk_face_name does that by itself).
   p. [x] 23 Dec 18:50, the board between two passes: 32 s of work is 14, its sending 8.5 s is 1 (CLAUDE.md, "The board
      between two passes"); 5,464 kept days worked out again, every one the same; the loop restarted 18:43. The hosted
      Progress page reads a day in 1.0 s (3.3), the database grows by a third of what it did for these rows.
      Older days' rows are as they were and are read as before. The fourteen past days go up again, one a pass.
   q. [x] 23 Dec 22:15, his "execute, sab permission hai": "Ask the building" in the 3D (CLAUDE.md has it): ask or type a
      room, the 3D flies there with a card; "Show the way" draws the line from the Reception (cafe by the first floor's
      stair); the night round as a line; the card turns green when a camera sees the AC off. Page only, no loop restart.
      TO ASK HIM: is any way drawn otherwise than people walk it (the plan is a sketch from the cameras).
   r. [x] 23 Dec 22:35 Strategy 1e, YOLO26m at 480 px for the gates, on 14 recordings: tried and left. 5 more right, 4 right ones
      lost, 3 made up, and slower (docs/truth.md, "The rooms' newer finder at the gates"). The live counter is as it was.
   s. [~] 23 Dec 22:50, FOUND: cd_nvr3 (141-D's five Squat Wolf rooms) now and then answers "500 Internal Server Error" to a
      camera, at once: 21 rooms' looks went unread since 15:00, 1-3 in three hours before that. It is the recorder, not
      `view_check`. More since the pass has no batches: its cameras are asked closer together. TO DO: fewer of its streams
      at a time, or one more ask later in the pass (never after a refused login); measure; needs a loop restart.
      24 Dec 00:50 WRITTEN (`room_loop.may_ask_again`, tested): one more ask 3 s later, only where the recorder gave a picture with
      that login within 10 min and the camera within the hour. LEFT: restart the loop in the morning (after the night jobs), then count
      seats/unread (23 Dec: 32 looks of ch 4, 5, 7, 8).
      24 Dec 13:50 COUNTED, and it did NOT help: ch 3, 4, 5, 7, 8 unread 8 times in the 23 passes of 08:00-10:00, 10 times in the 18
      passes of 11:00-13:50, with the second ask running since 10:41. WRITTEN 14:00 (`room_loop.note_ask` -> seats/asks/<day>.csv:
      what each failed ask was told, in how many seconds, whether asked again); it begins with the loop's NEXT restart. After a
      day of it: either a longer wait or fewer of its streams at a time.
      24 Dec 18:53 THE LOOP RESTARTED for it. The fault is a working day's (nobody asks it that closely at night), and 25-27 Dec
      are holidays: read seats/asks on Monday 28 December, evening, then choose.
   t. [x] 23 Dec 23:21 "Cut the bill" in the 3D (CLAUDE.md has it): a year's bills as coins, four levers. Page only, no restart.
   v. [x] 24 Dec 06:00, the night's tally said two NO, both the tally's own (it read the next room's line); looked at again it
      found a real one: "Against last week" on the CEO view and on Savings set seven days beside SIX (`days=14` is thirteen
      finished days and today): "Last Rs 810" was 925. `TWO_WEEKS` now, and the tally counts the days of both weeks.
      The Monday mail always had fourteen. The night of 23 Dec, all else: 20 steps, none failed; one camera blind (Squat
      Wolf Room 2, unplugged), 191 as they were or too new to say.
   u. [x] 24 Dec 07:00, the 3D new, three branches joined into main (`join-3d`): `smooth-3d` (drawn joined: a tenth of the draws; Karachi's sky
      by the hour; real trees), `real-rooms` (140-H's rooms after his photos and videos: surfaces, furniture) and `better-people`
      (sixteen different people). CLAUDE.md, "The 3D, 24 Dec"; docs/twin_3d.md has how it is made. Left: 141-C/D's rooms are as
      they were; Pantry, Old Finance, Washroom, Inverter and corridors have no picture to be held against; some hairlines
      and knees; a real phone has not been tried by us.
   x. [x] 24 Dec 11:20, his "3D mobile par chal hi nahi rahi": the 3D on a phone keeps only what is on screen (CLAUDE.md, "The 3D, 24 Dec",
      "On a phone"): 390 MB and rising -> 200 and steady, pictures on the graphics card 171 -> 54 MB. Measured on an emulated phone;
      HE is to try it on his own, in Chrome. The laptop's 3D is as it was.
   w. [~] 24 Dec 14:00, the games INSIDE the 3D (his ask; CLAUDE.md, "The games"): RECHARGE HOUR (his name for it), nine, on main and on
      https://campus140h.vercel.app (`/?play` opens the games; `walk_tools/export_3d.py` makes it, the repo Campus140H, then push).
      New since noon by his words: Signal ya Shor? is slow now, with 29 real companies and what each teaches; Seed Round in the pool
      garden; Unresolved (things break, mend, close, "Here we go again"); a true line under every end card: anybody can build one.
      The first film (`walk_tools/games_film.py`, 51 s) HE REFUSED, 14:20: a fire that looked fake, no voice, the venture side lost.
      The SECOND: an English voice tells it (89 s), HE SAID YES to story and voice, 14:43 ("behtareen"), and asked for pictures that do
      not look fake, a hook, quickly, then to finish it together. `walk_tools/film_two.py shoot | words | make | join` + `film_stage.js`:
      people only as shapes against a light, a wet floor, no faces; the games' own clips are games_film.py's. Voice, music and each
      line's second: people/session_handoff/film_voice (local; story.wav is the film's sound as it is). The film goes to
      frames/for_shamroze/games/Recharge_Hour_story.mp4 and a small one (.._WhatsApp.mp4, 15 MB): MADE AND SENT, 15:27. HIS WORD on it is awaited; then finish it with him.
    * [ ] x. The shared 3D on a phone (24 Dec, 16:20; his phone stood still): the list of games first, no 3D before a tap, a light way of
      drawing for phones (`LITE`), pushed and put on campus140h.vercel.app. Waits: his word from his own phone, on Wi-Fi and on mobile data.
   v. IDEA, only on his yes: a printed box for the IR blaster (Claude's 3D Builds makes the STL).
7. [ ] Then the open items of "22 DEC STRATEGY" below.

Only on this laptop (never in git): `people/session_handoff/tools_23_Dec/` (1,266 small scripts of these days'
looks and measurements; what is of lasting use is in `checks/`), the PDFs in `people/session_handoff/`,
`frames/truth/` (pictures counted by eye), `.env`, `models/`.

To check anything: `python checks/run_tests.py <a folder> 6` (every test, a minute), `checks/all_tabs.py`,
`checks/tab_times.py`, `checks/tab_profile.py`, `checks/behind_the_door.py`, `checks/ask_chat.py`.

## 23 DEC, THE NIGHT (his "poori raat ... full control tumhare paas hai"; docs/night_log.md has it all)

* Counting: a box wholly inside another is one person (159 on 22 Dec were counted twice); whoever is beyond the
  glass at Reception, 141 Finance, the two MR 02s and AutoOS is not in the room; the street is outside. 141's gate
  has a memory at its bar (it missed 1 in 9 who came in; now 79 of 83 right).
* ACs: 57 verdicts of 22 Dec looked at by eye, none wrong. 24 flap units still have no light in view: camera moves.
* Code: rooms_dashboard.py 11,853 -> 9,855 lines: room_facts.py (the rules), page_look.py, db_words.py and
  desk_pages.py (the laptop's desk-naming pages) stand by themselves; 16 dead functions out. test_dashboard checks
  each part (`PARTS`) and that every "..." % (...) of the project has as many values as places: "Who sits where"
  had one too many and had not drawn for weeks. NEXT, the same way: show_arrivals (680 lines), show_management.
* Memory: AdaFace keeps one copy of its network (1,003 -> 448 MB a process); the replay lets each picture go.
* Presence: hours at a desk were a third too short since 7 December (docs/truth.md, "why its hours were too short");
  fixed in progress_data.passes / timeline and settle.py. Days before 9 December cannot be worked out again.
* The report card: each person measured one way, and nothing said of them that luck or a wrong reading made up:
  "coming in later", "hours falling" (shuffled days said it as often) and "on the phone", "talking" (right one time in
  three, docs/truth.md) are gone from card and score. HE ASKED for computer / phone / talking hours on 23 Nov: tell him.
* A pass has no batches any more (room_loop.sweep): a slow camera holds up nobody else.
* The pages at a phone's width, every tab: "Who comes when", Numbers and Where to start no longer price empty hours
  nobody saw an AC run in (CLAUDE.md, "The pages, 23 Dec"); one type family; the 3D counts the street apart. Not looked
  at: Management Preview and Progress on the hosted page (behind his passwords).
* The chat understands questions as he types them, and both meter numbers in one line; a last reading's time was UTC.
* At night a faint box alone in a room is nobody (`room_loop.drop_alone`): 61 of 70 such were chairs and the like.
* DONE 08:31: the loop's restart after the night jobs (item 2 at the top).
* To ask him, with the next PDF: desk xvr3.5-10 (its name was moved there from xvr3.8-2 by the machine).

## 22 DEC STRATEGY -- approved by Shamroze ("adopt kro"), work it in this order

0. DONE 22 Dec 21:50, his evening asks: come_back.py (an AC told of after 10 minutes where usually nobody comes
   back) and closing_time.py + closed_view.py (when each room, floor and department empties, on the Today tab,
   with a blurred picture of each room once it has). LOOKED AT 23 Dec 20:40: the emptied rooms' pictures (16 since 18:15, nobody in any; their step was never over 5 s),
   and the evening against the table of the night before: 140-H 5 rooms foretold empty by then, 6 were; 141-C/D 16
   and 20. Of the 5 rooms due by their "8 evenings of 10" time, 4 were empty. On the hosted page: ask him.
   DONE the same night: ac_hours.py, each room's AC on and off time (front door -> "AC hours"; the chat).
   DONE too: an AC no camera reads now by the day's heat, from the meters (day_heat.py; refit in April).
   Not built, his call: sending that timetable or the evening's list to the facilities team on Slack.

1. [~] Truth measured (docs/truth.md): people, 24 pictures counted blind on 22 Dec -- the machine sees 61 of
   71, empty / occupied right in 23 of 24. Pictures + counts kept in frames/truth/2026-12-21 (local).
   YOLO26m by OpenVINO on the graphics (models/try/yolo26m_openvino_model): 193 ms a picture against the
   loop's 800 on the processor. DONE 22 Dec 10:30: people_finder.py, in the loop (docs/truth.md). NEXT:
   Noon: the second look (faint ones, the mirror, 12 minutes' memory) in room_loop.with_faint, 67 of 71.
   a. DONE 23 Dec 19:15: gate_count shares the graphics and still looks 5.0 and 5.1 times a second through a whole
   working day (people/gate/looks.json; under 2 is too few). DONE 23 Dec 22:45: every camera once at night: 189 cameras,
   29 boxes: 24 people, 3 things (all in the street or the parking), 2 not settled (Marketing dvr2 ch 3, 141 Reception
   Roof cd_nvr2 ch 14: SETTLED 24 Dec 18:55 from five nights of seat notes: no box stays in one place there, and the night of
   24 Dec, the first with `drop_alone`, had none in Marketing and one look of passers-by on the roof); b. DONE 23 Dec 09:00: the 48 places
   where the new finder kept seeing one faint box, looked at on the empty rooms' cameras: 43 are bare now (they were
   people), the pool table's leg is zoned since the night, a red fire extinguisher at 141-D Genset is zoned (from the
   loop's next start); things.json has 51, a motorbike in H Basement Parking (three of the 48) may join it; c. DONE: ACs by eye, 35 readings, none wrong (141 Room 20
   ch1's bright plate in infrared is not its display); d. DONE: truth.yaml, trust_view.py under every tab;
   e. [x] gate_count itself with the new finder: tried on 23 Dec, no better, left (docs/truth.md).
2. [~] DONE 22 Dec 13:45, his "front gate se lelena": gate_groups.py sorts the gates' faces into people with no
   names, then puts each group to the photos (docs/truth.md); 96.3% of the machines' own faces named (90.5%), right
   99.3%; a night job before "whose desk each day"; the live cameras keep the last six gate faces (no better there).
   ASKED 22 Dec 14:07, one PDF (people/session_handoff/Chehre_22_Dec.pdf, local; made by ask_pdf_22dec.py there),
   numbers 1-65. 1-38 people at the gates who are on no photo (Chehre_22_Dec.json: "mid", the middle of their faces;
   39-40 two desks): his answer is a name or "guard" -- to keep it, gate_groups.whose needs a third way to know a
   group, by a saved named middle (0.72 = the same person); to be written when he answers. 41-55 desks: only the WRONG
   numbers -> desk_face_name.answer([...], "people/session_handoff/Chehre_22_Dec_desks.json"), but only if he
   answered that part at all: it names every row he does not call wrong. 56-65 done by the machine, wrong ones to undo.
   31 people on the list have no directory photo: nobody can be known by face without one (HR could add them).
   DONE 14:00: desk_face_name judges a desk day after day (keeps) and moves whoever's face is every day at another
   desk than the one named (elsewhere): 84 names proven (67 at noon). people/*.csv as they were before:
   people/session_handoff/names_before_22dec/ (local).
   Names: name_check.py holds a name its desk's faces speak against (22 Dec: 9 held). Tried for more proof and
   not better than AdaFace alone: LVFace-B and ArcFace R100 (one face right 38% against 51%; blends no gain),
   centring the cameras' look out, WCCN. AdaFace on the Intel graphics at f32 is exact now (135 ms a face
   against ~1,000 on the processor); looked at on 23 Dec and left: the night's time goes on opening recordings.
 To do: after
   ~14:00 again with today's faces; ONE PDF that replaces the two of last night (their 19 + 24 rows) --
   the held ones, the other doubts, and each unnamed sitter by a clear picture from the FRONT GATE, not
   the desk camera ("picture ajeeb hain"). Numbers once only, from 1.
3. [~] The laptop: 22 Dec 13:00, finished days are kept, not worked out again (every desk 350 s -> ~35, the
   board 116 -> 44; same rows byte for byte): steps.csv shows what is left. 14:20: passes 10-12 minutes apart (20+
   at noon); the board's week kept too, 75 -> 22 s by itself. Gate backfill out of the night (nobody new in 3 days), 140-H's replay finishes instead;
   resume check every 2 h, not 30 min. DONE 23 Dec: memory, the loop holds 1.8 GB (2.8), PyTorch is out of it.
4. [ ] Real rupees: an energy meter on 2-3 ACs (his to buy or borrow) against rating x duty 0.5; lights'
   0.4 kW a room is a guess too.
5. [~] show_arrivals and show_management looked at on 23 Dec for a file of their own and left: they lean on 30 of the
   page's own names, set as it runs; no reader would see a difference and it could break.
   One screen for the CEO: DONE 22 Dec 19:45 (item 8). rooms_dashboard.py (11,900 lines) in
   parts, page by page, tests green at every step. Front page's look: show him first.
6. [~] Then new: lights left on at night -- DONE 22 Dec (lights.py; the first look's "9 rooms all night" was
   mostly corridor light through glass: really 8 rooms for some hours, Rs ~600). Ask him: is 141-C Cafe's
   light meant to burn all night (empty 7 h of it)? Tomorrow's AC plan -- DONE 22 Dec as the night round (Office
   use tab): when to switch ON cannot be foreseen well enough (70 min early), when to walk and switch OFF can.
   Popular times -- DONE 22 Dec 20:50 (Office use tab): the shared places by the half hour, beside the
   number there now. Which rooms are done for the day when they empty -- DONE 22 Dec 21:30 (his idea;
   come_back.py): the AC alert goes after 10 minutes there instead of 45, and ir_control sends "off", not
   "26", to such a room in office hours (done); rooms whose AC no camera reads are still never told of
   (his rule) -- ask him whether an evening list of them is wanted.
7. [~] AC remotes (his ask): ALL the software is there since 22 Dec 15:50 -- ir_control.py (in the loop, a dry run
   that does nothing without ir_rooms.yaml), ir_blaster/ir_blaster_5/ (five ACs a board, compiled), docs/ir_blaster.md.
   Waits on him: a KY-005 and a KY-022 for one pilot room with ONE AC a camera reads: Admin Room (AutoOS has two,
   141 Finance Room five), then steps 1-5 of the doc; IR_LIVE=1 only after some days of the dry run read right.
8. [x] CEO screen (item 5): on the page since 22 Dec 19:45 after his "Ok" (`?only=ceo`, the pill "CEO view").
   Its first opening worked out 13 finished days, half a minute: each day is kept by itself now, for every tab.
9. [x] The working afternoon by eye (22 Dec 15:00, docs/night_log.md): 83 of 125 rooms the same, 14 of the agreeing
   ones counted by hand. Six things that were nobody are zoned, one Basement desk went to the camera that sees it,
   141-C Cafe's tower 5 has its light, and the gym's hours have five minutes more at each end (the clock).
   To do: a. 141 Room 21's right-hand desk (cd_nvr1 ch23) is seen from behind, dark on dark, by no finder: the
   camera needs another angle -- "empty" there is not to be trusted. b. The second look's faint ones once more: by
   that afternoon about 9 right of 19, against 26 of 32 in docs/truth.md. DONE 23 Dec: 30 of 48 right over a full
   working day, so the bar stays. c. The clock itself (`w32tm /resync`) needs an administrator: Shamroze or IT.
10. [~] The code read through by the other session (docs/audit_2026-12-22_stage1.md, its own file, not in git).
   DONE here 22 Dec 19:50: what the alerts have said is kept over a restart (alerts_state.json) and each one that went
   out is a line in alerts_said.csv; the loop's database connection has a limit (from the next restart on);
   OpenVINO and today's versions are in requirements-local*. It has the read-only archive in hand: leave
   retention to it. DONE 20:40 (his "Han Laga do"): loop_watchdog runs every ten minutes from Windows' Task
   Scheduler, tried for real: the task started the loop and it lives on without it. Found on the way: an alert
   went out for a unit no longer read at that pass (looked at again now), and 141 Room 32 (green carpet)'s light
   line lay on the lit display itself (32 -> 25; two days replayed). Looked at the same way and left: 141-C Cafe's
   towers 4 and 6, whose small light cannot be seen in the afternoon's glare (unread is right). DONE 20:50: a
   restart emptied every room whose people its first pass missed (23 at 20:43, usually 6-7): the count of
   passes with nobody seen is kept with the state now. The loop's memory -- 3.5 GB two minutes after a start, so it is loaded, not leaked: the people finder on
   the graphics 429 MB, torch with YOLOv8 464, AdaFace's second copy ~550 (gone 23 Dec, from the next restart).

## 20 DEC RAAT 2 -- all night on its own (Shamroze, 16:00: "poori raat ... bagair permission")

He asked: run the loop myself when needed; make AC calibration stronger; meter analysis "ajeeb" ->
clear visuals (he entered today's + yesterday's readings); rooms look good; all of 140-H, 141-C, 141-D;
verify the page's values against the cameras all night; new energy ideas. Tomorrow he sends floor-wise
AC counts. A session cron (7,37 every hour) resumes this. Order, tick as done:
1. [x] b7b6a03 Monday a whole day on the daily chart (weekend shared by the hour). His 19/20 Dec
   readings are NOT in meter_readings (last 18 Dec 18:01) -- ask him where he typed them.
2. [x] 38d9b1f ac_trust: each unit's flips / lone flips / share on its line; FM "an AC reading
   wavers" (low). 18-20 Dec: no unit qualifies. Coverage is the weak part: 50 of 134 units read;
   the 9 in camera but unread were all checked before (side on, no change). Needs camera moves.
3. [x] d4f5dbc Rooms key (chips) + unread ACs grey. d37bacc night steps cut at time limit != failed.
   Found 16:40: 141 Room 21's AC running since Fri 18 Dec 18:44 (slot plain by eye), Room 20's near
   split too, both rooms empty -- pushed to his phone.
4. [x] verify_live 16:34, 125 rooms: MISSED 0, GHOST 6; the five that repeated show 0 detections in
   check_room -- the page's empty_after hold, not objects. Nothing changed (night_log 17:00).
   adb1a33 gym "private hours"; f39cf9c password door in disrupt.com's touch (live on the phone).
5. [x] Morning: short Roman Urdu report (21 Dec ~08:57).
   cd582f5 (19:00, his ask) Energy's solar month by month from the monthly totals.
Added 23:50 (Shamroze: "haan, high par ... pori raat"), work these through the night:
6. [x] Infrared. 3c2c4f8 141 Room 21's split read at night (was 9% of night frames, now 100%;
   42 off / 149 running, none wrong). The rest: room_events over 25 days show a read unit
   running when its room went dark only in Room 21, Room 27 (camera swapped), AutoOS, Basement
   (27 Nov) and Room 32 2nd floor (27 Nov) -- the others' ACs are switched off before the lights,
   so an infrared block there would only turn "unknown" into "off" and cannot be checked on a
   running night: left unread (never calibrate without both states seen). AutoOS at night: the
   "12" asset mark glows blue in the camera's low-light mode at dusk/dawn exactly -- NOT the
   display (8 Dec playback: the real running light is the small one at the right edge, in the
   box). Never calibrate on the glow. Finance's "on -> unknown" every evening = its split off,
   four units unseen (unseen_units), not a missed night: 15-16 Dec playback, off all night.
   Flap open but AC off (Shamroze 23:55, "masjid ka AC off ... flap khule"): the Mosque's two
   are read by their displays (safe). 89965ab the night picture says "FLAP OPEN" for a flap-read
   unit + a line in the mail; e677a4b ac_trust keeps reads/on_h, FM "a flap open N hours" (16 h+
   in a day, low, look once). 19 + 20 Dec: Room 21's flap open 24 h both days.
   Loop restarted 00:19 (one loop) for these.
7. [ ] Camera check every ~2 h (verify_live --rounds 2; check_room on repeats; IR ghosts =
   still chairs/coats -> ignore box only where nobody sits). Log each round in night_log.
8. [x] 141-C/D "empty, AC not read": 19 rooms have ACs and no calibration; 17 are `ac: hidden`
   (no unit in any camera). The two "visible" -- Room 7 (asset 21, cd_xvr3 ch1) and IT Sub Store
   (cd_nvr1 ch18) -- show only a unit's end with no change over weeks (docs/ac_camera_audit.md):
   nothing to calibrate. Needs camera moves (the camera team's list).
Added 21 Dec ~01:00 (a comment: "over crowded"; Shamroze: AC calibration + presence, all night):
9. [x] Front page folded (people in/out + who-comes-when behind "Show") -> he REFUSED ("pehle wala
   hi thek tha ... employee ki details"), reverted, memory front-page-keep-people-details. Kept with
   his OK: fb9d644 Today tab's meter table / unheard tank / "how counted" one tap away.
10. [x] ea2965f night_jobs died 20 Dec 23:34 on its first line (night_jobs_last.json swap "Access
   is denied") -- no desk named, no gate face read that night. Now retried / written in place /
   skipped. 20 Dec's run started by hand 01:14 in Terminal tab "c2" (night jobs 20 Dec).
11. [x] fb9aacf 141 Room 32 asset-67 split: anchor_also (lit 0.55-0.59 -> 0.57-0.98; unlit stays
   unread, as it must). Loop restarted ~01:55. Weekend kept frames: every calibrated unit steady but
   Room 21's (on its line 17-18%: the flap-open case). Basement ch23 has TURNED -- no AC in view now
   (a pendant light and desks): the Kenwood + two splits need the camera re-aimed (camera team).
12. [x] Presence (for him to decide): desk camera names 140-H 102/129 (79%), 141-C/D 50/180 (28%).
   141's unnamed desks: 254 of 312 have a best face under 0.35 (cameras look down) -- lowering
   desk_face_name's bar names 0 more; gate_ada's gate faces as references, 1-2 more. Not the lever.
   Three named desks a strong face contradicts (someone else 0.43-0.62, owner 0.28-0.38):
   cd_nvr1.26-9 (face person has no desk), dvr2.1-10, dvr2.14-3 (face person holds a desk on
   another camera) -- a review PDF if he wants (scratchpad contradicted.py).
   21 Dec 09:20, his reply to the PDF (people/session_handoff/desk_conflict_2026-12-21.pdf, made by
   review_pdf_conflict.py there): "1 B, 2 no idea, 3 B" -- cd_nvr1.26-9 and dvr2.14-3 renamed to the
   face's person (desks_data.save_desk_name), the old pairs in desk_names_rejected.csv; dvr2.1-10
   unchanged. dvr2.14-3's person also holds dvr2.10-10 (AutoOS ch10/ch14, likely one desk seen twice);
   the Presence page keeps one card per employee ID.
13. [x] d009f5b `needs_light` (21 Dec, his false 09:22 picture of green carpet: "lights or flap dono
   on hon tab AC on"): shut flap = off, open = unread, on green carpet's two and Room 21's. His
   choice: "sirf jahan saboot ho" -- not all ~40 flap units. 19-21 Dec: the only other long "on"
   stretch is Room 20's near split (14.8 h Sat), and its flap's angle changes frame to frame:
   swinging, so running -- left as is. New candidates: FM "a flap open N hours", check by eye.
14. [x] 32bb3bc Presence "Open does nothing" (his screenshot, 11:10, hosted page): the click worked but
   reran the whole page (8-12 s here, more hosted) with the old cards standing. productivity_section
   is now an st.fragment (Open / Report card / back 0.3-0.4 s) and scrolls to the section's top.
   Tested on the hosted path locally (progress.yaml hidden); his look on the phone page pending.
   He says Presence "needs more work" -- asked what; nothing started yet.
15. [x] 07e5e7a, 45f54ff Today's "ACT NOW" opens "View camera (blurred)" (his choice "phone par bhi
   (blur)"): ac_view.py, blurred by the loop, <= 30 min old, never live, not in the energy edition.
   Same hour, his rule for EVERY unit: "srf flap open na dekha kro, led + flap open" --
   ac_detect.with_light: open flap = on only with its `light:` lit; dark or none = unread. 39
   flap-only units in 21 rooms. DONE the same day (5f18f31, c25d4a1 and the commit with this line):
   15 units read by light + flap, 24 have no light in view -- the table is at the top of
   docs/ac_camera_audit.md. Dark light + open flap = UNREAD (off only with `dark_is_off: true`).
   141-C Cafe (he said yes): both cameras read at full size (`stream: main`), all six towers
   measured again there (`glow_min`). NEEDS A LOOP RESTART: rooms.yaml and ac_units.yaml changed
   together. That day's ac_trust may call the cafe's cameras "stopped reading" -- the frames kept
   before the restart are the small size; gone the next night.
16. [x] Gate count (his "count does not match ... entrance pe line draw karo, gate se bahar out, andar
   in"; "sirf turnstile hai"): gate_count.py, ON since 21 Dec afternoon, a process of its own kept by
   the loop. Both gates at the TURNSTILE: 140-H (nvr1 ch17); 141 (cd_nvr2 ch6) at its bar and round
   the low wall. (141's street door was tried first and given up: the guard leans on it.) By eye:
   140-H 31 of 31; 141 128 of 135, one wrong. Card: "Through the gate today" on the front door.
   After dark checked (Fri 18 Dec 19:15-19:35, both cameras still in colour): 141 48 of 48,
   140-H 33 of 35 (one turned back at the turnstile: an OUT and an IN, the sum right).
   LEFT: a. after midnight (18 Dec 00:05-00:25) 140-H 5 of 5, but 141 only ~13 of 17, and a few hidden
   ones missed: guards and staff sit at the wall and gather at the turnstile. Other limits at the wall
   (ten tried on all six 141 recordings) do no better: left as is. b. a guard standing right before 141's turnstile hides
   the one passing behind him: he should stand a step aside (tell Shamroze).
Added 21 Dec 21:50 (Shamroze: "kch or kaam jo tm raat bhar krna chaho?"), in this order:
17. [x] Night bars: 19 more rooms have a `conf_after_hours` of 0.40-0.70, most from before still chairs
   were left out (14 Nov). As DL Department (41dbf22): score the kept night frames, lower a bar only
   where the empty chairs stay clearly under it.
    **Done, 21 Dec 22:45:** the kept night frames of 14 cameras scored. Lowered: AutoOS 0.70 -> 0.45 (it
    hid somebody at 20:37), Basement ch 24 / 25 -> 0.35 / 0.40, Prompt Cafe ch 14 / 20 -> 0.35, 141-C Cafe
    ch 2 -> 0.35. The rest stay: their empty chairs do score 0.4-0.8. Rooms with no kept frames (HR,
    Creative, Old Finance, the lobbies, Squat Wolf 2, 141 Admin, Assembly) not looked at. Room 18's
    "chair tops" are a waste bin and its reflection: a zone now.
18. [x] One person counted twice: today 1,138 of 15,240 counted boxes lie almost wholly inside another
   of the same picture. Some are two people one behind the other: judge by eye before any rule.
    **Done, 21 Dec 22:45:** `room_loop.twice` / `one_each`: a box 95% inside another and half of it or
    more (or its top part) is the same person; the surer box stays. 755 of 15,532 boxes that day; 60 of
    60 pairs right by eye. The day's people read ~5% lower from here on, on every page.
18b. [x] Rooms of several cameras: `count: sum` + `elsewhere:` in six rooms, `also_in:` where two rooms'
    cameras see one table, zones for the next room behind glass (night_log 21 Dec 23:10). Left at the
    busiest camera, because their cameras see the same people or have no clean line: 141 Room 26, Room
    18, 141 Room 32 and its meeting room, Wellows, AutoOS, Gaming Area, 141-C Cafe, 141 Finance Room,
    141 Room 8. `office_use` compares days: these six rooms jump up on 22 Dec, that is the count.
18c. [x] Desk names (21 Dec, 23:41-23:51): people who changed seats are found again, wrong names of
    the machines' taken back, faces of the cafes and halls learnt from (desk_face_name.py, desk_ada.py):
    11 more desks named. IN THE MORNING, after 08:30 when the night's work is done and before 09:30:
    (a) DONE 00:44, the loop restarted with all of the night's code (the night's work ran on beside it);
    (b) `python desk_face_name.py --review`, then `python people/session_handoff/review_pdf_face.py
    review_22Dec.pdf "Desk names to check - 22 Dec"`, look at it, send it to him; his "wrong: 3, 5" ->
    `python desk_face_name.py --answer 3,5`; (c) ask him whether Soft FM filled the seating register of
    3 Dec (people/Seating_register_2026-12-03.xlsx, plain desk numbers; the map to our codes is beside
    it): for 141's ~65 people no camera has ever named, that sheet is the strongest thing there is.
18d. [x] Presence, 22 Dec 00:00-00:25: the desk of the day (`seat_days.py`), clean face references
    (`desk_ada.agreed` / `denied`), a desk somebody else keeps is asked about in the review PDF, second
    places (`desk_face_name.second_desks`), and 339 names of 14-21 Dec's cafe / hall sightings taken out:
    given by the spoiled references, no face in their picture is that person's (the old files are in
    people/sightings_before_2026-12-22/, local). In the running loop since 00:44. Tried and not built: naming a desk among its room's own
    teams at a lower bar (97% right on known desks, but only 6 new desks and 2 of those not sure by eye).
    What is left is not the software's: 141 Room 26 (22 desks, nobody named), Creative Room and 141 Room 6
    are seen from above or behind -- the seating register of 3 Dec, or a face-height camera at 141's
    turnstile, is what would name them.
18e. [x] Things that never move, counted as people (00:40): `fixed_things.py` finds them each night and
    `room_loop.detect` leaves out exactly those boxes; 51 known (test_fixed_things.py). Admin Room's
    named desk dvr2.9-9 is a fire extinguisher: ask Shamroze who sits at the small table beside it.
    Presence opens on the last working day until the first person is seen (ddf0f1c).
18f. [x] Desks seen from above, 01:00-01:35: `room_odds.py` (each person's room from their punches and
    the rooms' counts of November) and a vote a day among that room's people (`desk_face_name.room_rows`).
    5 people of 141 named by it (looked at one by one), 11 more and one wrongly named desk (cd_xvr1.1-1)
    in the review PDF. Runs every night with "desks by face alone". This is instead of what 18d says
    could not be done; the seating register would still settle the rest.
18g. [ ] Desks seen only from the side, 01:50: `desk_pick.py --make "Whose desk is it? - 22 Dec" --from 21`
    -> people/desk_pick.pdf (24 desks, five photos each). Send it to him with the morning report (the review
    PDF of 19 rows went at 01:37); his "21B, 24A" -> `python desk_pick.py --answer 21B,24A`; his "wrong:
    3, 5" for the first -> `python desk_face_name.py --answer 3,5`. Tried and dropped the same night: the
    gate's named exits against the desks emptying (a person's own desk was taken only 24% of the time just
    before; own desk first for 15 of 98).
18h. [x] 22 Dec 02:00-02:50 (cron turns): aa29462 Presence "When each team is in" (weekday shares, busiest
    ringed); 096f0de doctor counts ac_from (141 Room 20 is not "will stop the loop"); 8fa8eb7 ac_trust: a
    picture where a unit's own view matches is "unread", not "camera moved" (AutoOS's afternoons would have
    raised a false FM "AC camera stopped reading"); 5b2a7f8 the "not fully known" list tells apart 141's 58
    who punched daily to 2 Dec and no camera catches (faces not caught at the turnstile -- not a match
    problem: they were hardly ever even the nearest among its unknown faces) from the 13 HR can account
    for. Field audit 02:02 + night check: nothing to fix (night_log). Dropped by measurement: counting a
    named desk no longer read as an empty home (39 of those 63 still sit there by the seat notes).
18i. [ ] Next: camera round ~04:00 (verify_live --rounds 2); ~06:30 after places_replay of 21 Dec, the
    141 and 140-H levels again (stars); 09:00 morning report with people/desk_pick.pdf (18g).
18j. [ ] 22 Dec morning, his desk_pick answers applied (row 23; row 28 was a desk-mate of a desk he
    had named by hand, never occupied lately -- the name moved to the desk in use, desk_moves.csv).
    "Baqi sab picture ajeeb": for the rest, find each sitter at the FRONT GATE (clear frontal faces,
    today's) and make ONE PDF with the gate pictures instead of the desk ones. His worry ("ghalti na
    krdo"): this afternoon (~14:00, everybody in) check EVERY named desk against today's faces at it --
    the owner first by the photo or not; any doubt = the name held back and the row in one review PDF.
19. [ ] Gate: check 22 Dec's first whole day (it must say "all day"), and the sum in against out.
   A chart of in / out by the hour on the front door only after his OK (front page).

## 20 DEC NIGHT -- the app audit (Shamroze asleep, "pori app ka audit ... light krna ... bot ... ac strict")

Pushed (each piece tested): e6981a7 light by default + dim-slate dark, ⚡ meter button above the chat on
every 140-H tab (orange until today's readings are in), Energy = bill card first / form folded once read /
solar one tap away, chat: "Today" chip, a room's name answers that room, "cameras", a helpful "not
understood"; fixes: phone tab bar white in dark (since 17 Dec), popover black on light, sidebar folded at
start and its open view blue, sun/moon theme switch, truststore in requirements (test_dashboard had been
red since 3dd30d9). 992b25b speed (warm: front door 21->8 s, Today 23->10 s, Energy 19->11 s:
front_figures once a minute, Energy's history extras cached). 4a71e41 Disrupt signature under every
campus tab (`brand_footer`, `_done()`). 4458221 Rooms: red only where a camera reads the AC running
(`shown_ink`; grading and alerts unchanged). 42ba29b a bill's month is its middle on Energy and in chat.
809a44f AC audit (every block over ~12,300 kept frames, 18-20 Dec): 141 Room 32 left split, 141 Room 20
ch29 + ch1, Prompt Cafe Kenwood, AutoOS 2nd split fixed (details in the commit and docs/ac_camera_audit.md).
**Needs a person:** balloons hang in front of the H First Floor Lobby Kenwood (nvr1 ch22) since 18 Dec --
take them down; 141 Room 27's camera still turned (1280x720, another view); Room 32 ch25's view check sits on a
plain cupboard face (blind two thirds of the day -- redraw on its "67" label).
**The loop needs a restart** to read it (his command): `.\restart_loop.bat --evidence --alerts`.
20 Dec noon: his 08:59 Slack alert (141 Room 32 green carpet, "1 of 2 running") was FALSE -- the old
calibration read a light patch on the left split's flap (08:49 frame); the new one (809a44f) reads every
frame of the day off. Not live until his restart. 4c80989: Slack = picture + one line, the alert's
"Rs 0 an hour" total fixed, "AC on now" page (?only=ac, blue pill on the front door, chat AC link).
Open ideas from the audit: Mondays look tiny on the daily chart (daytime only, by design -- maybe a note
on the bar); cold opens still 25-40 s (the first visit after a restart).

## 18 DEC -- where everything stands (read this first)

**Running now:** the loop since 18 Dec 11:18 (`--evidence --alerts`, one loop: a parent python and its
child are ONE loop, not two), passes ~8-9 min (cycles.csv). night_jobs.py runs from the loop at 23:30. The
laptop dashboard at http://localhost:8501; the hosted page redeploys from GitHub main by itself.
**Pushed today:** 5638aa9 (Who comes when: tap a row -> first in, half, 80%, leaving, 90% gone, and people
arriving / leaving each hour on an average day; the workforce's day shift only), 3a1ab17 (IN / OUT card:
"known by face", not a head count -- the campus card's 69 is every body the cameras count, the card's 20
only the faces named), ab0cf2d (alerts to Slack). Tests: 41 green.

**1. Slack alerts -- DONE 18 Dec night** (app "Disrupt Workplace", private #ac-alerts, token + channel in
.env, `--slack-test` sent; the TLS fix 3dd30d9: Slack's calls check certificates against Windows' store via
truststore, since Kaspersky signs them). **Left: his loop restart** so the loop sends to Slack. The first bot
token was seen in chat: he was asked to revoke it and make a new one -- ask whether he did. History below.
**Moving to the company Slack (18 Dec night, his wish: everybody is already on Disrupt.com):** a second
app "EnergyCam Alerts" was made in the Disrupt.com workspace; he has no install right there, so he sent
"Request to Install" to its admins. When approved: Install App page -> Bot User OAuth Token ->
`SLACK_BOT_TOKEN=` in .env (replace the old line); a private channel in Disrupt.com, `/invite @EnergyCam
Alerts`, its Channel ID -> `SLACK_CHANNEL=` (replace both old lines); `alerts.py --slack-test`; he restarts
the loop. Until then the alerts go to the stray "Disrupt Workplace" workspace he made by mistake (delete it
after the move: its admin settings). No email has EVER left the laptop: Kaspersky (avp) sits in the TLS
(its certificate is the issuer) and cuts the Gmail login on 465 and 587; the Monday mail has failed the same
way since 14 Dec. Telegram's API is blocked from the office; Slack (hooks.slack.com / slack.com) is reached.
Code is ready (`alerts.slack_post`, called first by `alerts.deliver`; mail still tried; either one = sent).
Shamroze's steps, one at a time:
   1. https://api.slack.com/apps -> Create New App -> From scratch -> "Disrupt Workplace" -> his workspace.
   2. OAuth & Permissions -> Bot Token Scopes: `chat:write`, `files:write` -> Install to Workspace -> Allow
      (an admin may have to approve the app).
   3. A channel (e.g. #ac-alerts, private is fine); in it `/invite @Disrupt Workplace`; its Channel ID
      (click the channel name -> bottom of About, starts with C).
   4. He opens `notepad C:\hfm_energy_project\.env` and adds two lines himself -- never pasted in chat:
      `SLACK_BOT_TOKEN=xoxb-...` and `SLACK_CHANNEL=C...`
   5. `cd C:\hfm_energy_project` then
      `& "$env:LOCALAPPDATA\miniconda3\envs\hfm_energy\python.exe" alerts.py --slack-test` -> one message
      in the channel ("Slack refused: not_in_channel" = step 3's invite missing).
   6. `.\restart_loop.bat --evidence --alerts` (it stops the old loop itself). From 18:30 to 10:00 the alert
      is the night picture (night_mail), by day the plain text; the "Done:" message when the AC goes off.
   If Slack is refused by the workspace: (a) IT excludes python.exe / smtp.gmail.com from Kaspersky's
   encrypted-connection scanning (then Gmail works with no code change), or (b) classic Outlook signed in
   (it has no profile yet; "New Outlook" switch off) and the loop sends through it -- not built.
   Never send a test mail or message without his yes; he runs the test himself.

**2. 141-C/D XVR 2 and XVR 4 -- waiting on IT** (he sent IT the messages on 18 Dec; he will not change
recorder settings himself):
   - XVR 4 (MAC fc:b6:9d:59:99:af): its screen says 192.168.67.91, static, mask /24, gateway .1, DHCP
     reservation .91 at IT, LAN light on. Yet from the camera network (laptop .85, XVR 1 .77, XVR 3 .78)
     it answers no ARP and no ping: it sits on another VLAN or switch segment. IT to put its port in the
     same VLAN as XVR 1/3. (Its ports being changed is NOT the cause: no ARP at all.)
   - XVR 2 (XMeye, web 8200, media 8201): set to 192.168.67.59, which is 140-H's "Cafe Hand Washing"
     camera (nvr4 ch 3, Hikvision, MAC 50:e5:38:cd:b9:4d) -- a clash. IT to move XVR 2 to .92 (free).
     XMeye locks the account after wrong logins: never log in at .59 or .51 (other devices answer there).
   - The working XVR 1/3 settings went to IT as frames/share/xvr_working_network.png (local).
   - When IT says done: ARP + TCP check only, then rooms.yaml host + `mac:` for each, rooms on their
     channels (Shamroze names the channels from pictures), restart the loop.
   - Also open: the 141 DVR sits on its factory 192.168.1.64 (another network) -- IT to give it a
     192.168.67.x address (.93 was free on 18 Dec).

**3. Next, in order, after Slack:** the rest of PENDING KAAM below (item 1 onwards), and from 17 Dec: the
charts polish of the design pass (Shamroze: "khud designer samjho" -- dark default, soft red, the night mail
picture stays the old dark one), Room 27's swapped camera (cd_xvr1 ch 7), cafe tower 2, the KE meter 8
E-Bill, the history-rewrite decision (his OK needed).

**Ways of working he set (keep them):** short Roman Urdu, one command at a time, in a powershell block;
questions as pictures; report often (long silences feel hung); he is often on his phone; his credit is
low -- reuse what exists. Passwords stay in .env (tell him the line, never the value). Camera pictures
only to him, blurred where people show. Never start processes via WMI (antivirus alert); he runs the .bat.

## PENDING KAAM (when Shamroze says "pending kaam batao", answer from this list, in order)

Keep this list current: strike an item when it is done, add new ones at the right place.

0. ~~**Restart the loop once**~~ **Done 17 Dec 11:07** (he ran it; one loop, the AC agent checks its first
   passes). History: (`restart_loop.bat --evidence --alerts`, his to run): ac_units.yaml is
   read only at the loop's start, and 16-17 Dec added twenty-seven units: **49 of the 58 in camera are
   read** (140-H 23 of 27, 141-C/D 26 of 31). Room 20's two need the new code as well (`ac_from`), and so
   do the flaps read at every angle (`or_at`, 17 Dec). Until the restart the page's AC hours for Rooms 29, 6
   and 17, MR 01 and MR 02 and 140-H Reception's late evenings are too low (docs/ac_camera_audit.md).

00. **Done 17 Dec, but for the cameras to turn (item 4, the weekend).** 50 of 134 units read, 58 in camera.
   **16 Dec: the 8 AC units a camera sees but nobody read -- switched by the FM team, 16 Dec
   ~12:32-12:50 (Shamroze: "sb kch abhi 12:32 k baad"; all but no. 6, DL).** The numbered list and
   their boxes: `frames/share/ac_switch_list.jpg` (local). Read the recorders' recordings (playback,
   read only, one login) with `python ac_rec_grab.py <room> <rec> <ch> <day> <HH:MM> <HH:MM> <step_s>` (writes
   `frames/ac_rec/<rec>_chNN/<day>_<HHMMSS>.jpg`). Recordings appear ~5 min late (404 before).
   - **Done, pushed:** H First Floor Lobby's Kenwood (nvr1 ch22, display; on 12:38:20) and
     Marketing M3 (dvr2 ch3, louvre; on 12:41:00). Each from ONE switch-on: watch the next on
     period, and if it reads "off" while running (a display that dims), recalibrate.
   - **Done, evening:** Wellows W1 and W2 (no. 3-4, both dvr2 ch16, the dark under each flap; the
     FM team's switch was 12:36-12:37). Both units are read, so Wellows' "off" by day is a real off;
     in the black night (about 02:00-07:00) it stays unknown.
   - **Basement splits (no. 7-8): not possible now.** nvr4 ch23 has tilted down since 19 Nov and no
     AC is in its frame; ch21 has none; ch24's and ch25's Haiers are already read. Fix: tilt ch23 up
     so the Kenwood over the window shows again, then calibrate from its next switch.
   - **Done, later:** Marketing M4 (no. 2, dvr2 ch3 under the clock, the dark under its flap; the white
     light at ~(1720,75) is only a reflection). All five Marketing units are read, so its "off" is real.
     M3 is confirmed too (25 Nov: seven hours running, the flap as at 12:41). The list is finished but
     for DL (no. 6, never switched; seen from the side, nothing on it changes 14-16 Dec).
   - **Done, night, from the kept frames:** eleven at 141 (Room 6, Reception Meeting Room, MR 01, MR 02,
     Room 32's asset 67, Room 32 (green carpet)'s, 141-D MR01 and MR02, Room 29, Room 26's two) and the
     Prompt Cafe's Kenwood on ch20. Each one's numbers are in its block of ac_units.yaml.
   - **Done, 17 Dec, from the recorders:** Room 17's two, Room 18's, 141 Room 6's second, Room 20's two,
     Room 32 (green carpet)'s left one, Room 8's two, AutoOS's second (only with its lamps off).
   - **Left: cameras to turn, not switches.** Nine units cannot be read from where their camera is, and five
     are out of the frame; the numbered pictures are `frames/share/ac_relocate_140H.jpg` and
     `ac_relocate_141.jpg` (local), the list docs/camera_work_list.md. After a camera is turned: its old
     calibration fails its view check (unknown, never wrong), so calibrate it again from ac_keep.
   - **The seven DR rooms: not watched, on purpose** (Shamroze, 17 Dec). An AC in each, never calibrated
     or asked about.
   - **Rooms 20, 26 and Room 32 (green carpet): two ACs each** (Shamroze, 17 Dec; `ac_count`).
   - **Names, our choice** (Shamroze: "apne hisaab se badal lo"; docs/ac_camera_audit.md "Names chosen
     by us"): cd_nvr1 ch16+ch24 = "141 Room 32 (green carpet)" (was "... Meeting Room (2nd floor)", its
     old rows carried over by `was:` -> `ledger_data.carry_over`), ch25+ch26 = "141 Room 32 (2nd floor)",
     ch23 = "141 Room 21 (1st floor)". A correction: name, `was:`, the ac_units.yaml key.
   - **Room 21's split calibrated** (cd_nvr1 ch23, top right, by its flap; colour only), 17 Dec: 50 of 134.
   - **For the FM team, not a question to him:** Room 20's two take turns and one or the other ran
     whenever looked at, day and night, 3-16 Dec. No desk there is given to anybody.

1. **Phone look in the 3D walk -- APPROVED 13 Dec** ("isko add krdo"). Turning the phone turns
   the walk's camera (DeviceOrientation; iPhone needs a tap to allow motion). Plan and limits in
   `docs/idea_phone_camera.md`.
   - **Built and tested 13 Dec** on branch `night-characters`: the phone button in walk mode (above
     the camera button), `PL` / `onOri` in `twin_rooms.js`.
   - Tested inside Streamlit's own component iframe, with a phone emulated: turn and tilt follow.
     Streamlit 1.65 allows gyroscope and accelerometer in that iframe. The desktop has no button.
   - Clip: `frames/share/twin/night_chars/37_phone_look.mp4` (local).
   - Pushed to `main` 13 Dec on his OK ("Krdo push"). **Left:** try it on his real phone (hosted
     page, walk mode, the phone button), Android first, then an iPhone (untested).
2. **Enter today's meter readings and the November 2026 bill** (Energy tab, "Add a bill"). Then the
   deck's ~9,240-unit forecast becomes a real figure.
   - **17 Dec: every K-Electric bill fetched** (14 meters, both campuses; Shamroze's sheet, rows 3-4
     hidden). Laptop only, git-ignored `bills/`: `meters.local.csv` (account numbers: the sheet drops
     KE's leading 0 -- KE wants 13 digits, `04...`), `ke_pdf/` (per meter the 24-month "Bill Summary
     Generation" PDF, Dec-24..Nov-26, and the Nov-26 duplicate bill), `ke_months.csv`, `ke_nov26.csv`,
     `KE_bills_summary.xlsx`, `KE_bills_summary.png`. How: KE's own chat bot
     (kelectric-chatbot.convexinteractive.com, no CAPTCHA), a fresh page per meter, buttons "Bill
     Summary Generation" / "Get Your KE Bill" then "Nov-26"; PDFs at `/pdf/bill_summary/` and
     `/pdf/duplicate_bill/`. Never press "E-Bill Subscription": on 17 Dec a scaled click hit it and
     meters 6, 7, 8, 9 (141-D) got their account number typed there; 6, 7, 9 said "contact 118", 8
     said its delivery would change to eBill (no email given) -- Shamroze to check with KE.
   - Found: 140-H first floor's July-26 bill was 41,145 units / Rs 27.3 lakh (meter replaced);
     MDI over sanctioned load on 140-H ground (34/19 kW), 141-C cafe (31/19), 141-D 2nd floor (23/18);
     fixed charge = MDI x Rs 1,250; 7 meter numbers differ from the sheet (141-C's two look swapped).
   - DONE 17 Dec: `campus_bills.py` + `campus_bills.csv` (no account numbers) -> Energy tab
     "Campus bills" (141-C/D opens on it: 12-month cost, average month, winter vs summer,
     meter by meter, MDI over sanction in red) and the chat's "All campuses" chip; chat made
     short like KE's Kineto. New bills: refetch into bills/, `python campus_bills.py import`.
     Still open: Shamroze to ask KE (118) about meter 8's E-Bill state (and 6, 7, 9).
   - DONE 17 Dec evening (Shamroze: "pehle k bills vs after k ... bht zada content na dekhe energy
     p ... chatbot me daldo"): "EnergyCam: before and after" card first on Campus bills
     (`campus_bills.before_after`: alerts 3 Dec -> first whole bill Jan 2027 against Jan 2026; the
     cameras' line from `rooms_dashboard.proof_line`: empty-room AC 7.9 -> 4.3 h a day, 14 days),
     cards shortened, the tables behind "More"; chat chip "Before vs after" ("All campuses" moved
     under Bills). **When the Jan 2027 bills come (~7-10 Jan): fetch them, `python campus_bills.py
     import`, push -- the card fills itself.**
2b. **Energy ideas (17 Dec, Claude's own, from the KE bills; waiting for his pick):**
   1. MDI down = fixed charge down (fixed = MDI x Rs 1,250 a month, on the bill). Nov-26: 140-H ground
      34 kW (sanctioned 19), 141-C cafe 31 (19), 140-H first 31, 141-D 2nd floor 23 (18). To 25/20/25/18:
      ~Rs 39k a month before tax, ~Rs 4.6 lakh a year. Cameras know when each AC switches on: find the
      half hour where most start together (mornings) and say which to stagger. **His pick (17 Dec),
      then "keep it short ... chatbot me daldo": build it as a chat answer ("mdi" / "peak"), not a
      page.** Data: load_history rows (ac_units_on / ac_state, people) of read rooms; 140-H rooms to
      meter 1 (Ground floor, Basement) / 2 (First floor, Cafe) by rooms.yaml `floor:`.
      **DONE 17 Dec evening** (`mdi_watch.py`, chat "Peak (MDI)" under "Before vs after", or typed
      "mdi"): 10 working days -- 140-H ground 11:30-12:00 ~6 read units, first 15:30-16:00 ~2,
      141-C 16:00-16:30 ~3, 141-D 11:00-11:30 ~2; most switch on together at 11:00 (Basement,
      Marketing): "start them 15 min apart". None in empty rooms at the peaks yet. Better once more
      ACs are read (weekend camera turns). Same push: NEXA made compact (one line of chips, short
      greeting) and "Help" = A to Z (`chat_help.py`: about, how, peak hours + KE rates, pages &
      links, 3D, privacy).
   2. Bill against the heat: Karachi's daily temperature (Open-Meteo, free, no key; only the city's
      coordinates go out) -> units per hot degree-day, so a lower bill says "cooler month" or "real saving".
      **DONE 17 Dec evening** (`karachi_heat.py`): Nov-26 vs Nov-25 for the same weather 140-H -7%
      (solar; meter 2 changed Jul 26), 141-C -12%, 141-D -8% (heat was +5%). Jan 27 vs Jan 26 will
      be the honest before/after.
   3. Solar for 141-C/D from 140-H's own: meter 1 (behind 63.85 kW solar) Nov-26 7,237 units vs Nov-25
      13,633; 140-H both meters Nov 16,273 vs 17,225 although meter 2 rose. A 141 estimate from those.
      **DONE 17 Dec evening** with 5 and 6 as the chat's "Ways to save" (`save_ideas.py`): 140-H's
      panels made 6,380 kWh in Nov (meter 1 fell 6,396): a same-size array ~Rs 4.6 lakh a month at each
      141 campus; 26 C ~Rs 5 lakh a summer month (141-D 2.5, 140-H 1.5, 141-C 1.1); MDI over sanction
      Rs 40,000 a month (140-H no. 1 +15 kW, 141-C no. 15 +12, 141-D no. 12 +5); 141-C no. 16 billed
      with no units (Rs 5,712 a year; no. 8 has no Nov-26 bill row).
   4. **DONE 17 Dec evening** (`campus_bills.forecast` / `jumps`, cards + chat + Monday mail): Dec-26
      140-H ~Rs 11.5 lakh (±14%), 141-C ~8.7 (±7%), 141-D ~9.4 (±10%); Nov-26 jump: 140-H meter 2
      +21%. Same evening: the front door's "Came in today" by face (staff / employees / support,
      teams). Was: Bill forecast per campus before KE's bill, and a mail when a bill jumps 20%+ (meter 11 went from
      0 to 1,489 units in Nov-26: something new is on it).
   5. Meters billed for nothing: no. 8 (faulty) Rs 2,152 a month for 0 units, no. 16 Rs 472 -- the FM
      team can ask KE to disconnect (~Rs 31k a year). His/FM's call, never Claude's.
   6. 26 C in summer: 141-D's summer is 2.2x its winter (~11,800 units a month of cooling); 2 C higher is
      roughly 10% of that, ~Rs 1 lakh a summer month (an estimate, said so).
   Also: 140-H's "+25% units" on the page is mostly meter 2's old meter under-reading before July's
   catch-up -- say so on the card or compare like for like.
3. **141 Room 27, ch7:** the camera now shows desks, no AC (moved or replaced). Ask IT; then
   recalibrate its two units.
4. **AC calibrations**: what is left waits for cameras to be turned (item 00) -- **the camera team turns
   them at the weekend** (Shamroze, 17 Dec; he has the two numbered pictures, 140-H no. 5 left out). After
   that: calibrate each turned camera's units again from ac_keep / ac_rec_grab.
4a. **Presence, 17 Dec:** the 16 Dec desks-by-face PDF came back "sab sahi" (all named). Next: the 24
   doubtful desks' PDF (140-H 7, 141 17) for his "wrong: N" reply. 141-C/D: 146 of 228 with a camera day,
   only 37 with a named desk; 82 never at a camera that reads faces (46 of them PureSquare's).
4b. **141 cameras, 17 Dec evening:**
   - **Done:**
     - R19 = Finance Room (5 units); R15+16 = Data Centre (3), from his 13 Nov notes.
     - NVR 4 ch17 = 141-C Lobby and ch31 = 141-C Cafe Pantry, both new rooms (no AC).
     - `disk_guard` in the loop.
   - **The loop needs a restart** to read all of the above (his, at the laptop).
   - **Waiting on his reply:** which R (R12, R13, R14, R17/R18 HR, MR) each of Squat Wolf 0–4 and the
     First Aid Room is. Sheet: `frames/share/r_numbers_141D_1F.jpg`. Then add `ac_tons` to those rooms
     (docs/ac_survey_141.md).
   - **XVR 2, XVR 4 and the big DVR are on no network.** He has the picture
     `frames/share/ip_plan_141.png` for security: cable into XVR 1's switch, then IPs .91/.92/.93.
5. **The 3D on a real phone:** look once at the walk, stairs and genset gate (not yet seen).
   Also ask whether the bright violet box in the ground-floor courtyard is meant to be there.
   - 14 Dec, from his 170 phone photos of the first floor (`twin_scans/photos_1F_2026-12-14/`,
     local; numbered sheets in `sheets/`, photos 0-95 looked at): the ways' dark brown tiles
     (8444504), oak slat panels by the offices' doors and the lounge's beige floor and mustard
     bolsters (2587811). Left from the photos: 96-169 not yet looked at; the atrium's slatted
     ceiling and the lounge's raised platform edge.
6. **Real walls for the 3D:** Magicplan (Android) plans of 140-H ground floor, 3-4 rooms, plus the
   fire-exit plan photo -> build the walls to real measure. Then the phone-measuring idea (item 2 of
   `docs/idea_phone_camera.md`).
7. **IR controller pilot** (the agent switching ACs itself): 22 Dec he asked again and has the parts list and
   the wiring (frames/share/ir_parts.png, ir_circuit.png): NodeMCU, KY-005, KY-022, 5 female-to-female
   wires, a phone charger. The board's code is written and compiles (ir_blaster/). NEXT, once he has the
   parts: he copies secrets.example.h to secrets.h, uploads, learns off / 26 on the board's page; then the
   loop's side: a room empty and its unit seen running -> "26" in office hours, "off" after them, the camera
   confirms, a Slack line. One pilot room whose single unit a camera reads.
8. **Laptop:** disk C ~11 GB free; the water tank board silent since 10 Dec (power / WiFi).
9. **Funding** (`funding/research/calendar.md`, git-ignored; re-checked 14 Dec). PropTech Connect awards
   closed 16 Dec (passed); Create AI Agents Championship says "January 2027",
   no day -- register in December to be safe, read its IP terms first; NIC Karachi Cohort 17 and INVENT
   2026: no call online yet (phone IBA CED). Never apply, submit or pay for him.
   19 Dec, he sent a LinkedIn post: **ASPIRE Pakistan's National Idea Bank V Hackathon**, deadline
   **20 Dec 2026**, 16 weeks' pre-incubation + mentorship, prizes Rs 100k / 50k / 25k / 25k. ASPIRE
   Pakistan is real (ran "Ideas Hunt" with the University of Sindh, Feb 2026); this call itself was not
   found on the web on 19 Dec -- open it from ASPIRE's own LinkedIn page, read eligibility and IP
   terms before he applies (he applies himself; never name Disrupt or show a camera picture).
10. **Free realism (later):** Hunyuan3D-2 / TRELLIS Hugging Face Spaces for single objects from his
    own phone photos (never a CCTV picture there); Poly Haven CC0 textures are already in.
11. **Direct3D-V3 (he asked 13 Dec; saved for later, nothing installed):**
    https://huggingface.co/Comfy-Org/Direct3D-v3 -- MIT, open weights, runs in ComfyUI. It is a
    REFINER: it sharpens a rough mesh (from TRELLIS.2 / Pixal3D) using a photo + mask. Needs an
    NVIDIA GPU (INT8 weights ~5.5 GB, the usual 8-16 GB VRAM); this laptop has none, and its
    DINOv3 encoder needs a Hugging Face access request + token (his). Use: a sharper genset / AC /
    chair from his own phone photo, after item 10's rough mesh -- only on a machine with a GPU
    (a friend's PC, or a free GPU Space if one appears). Never a CCTV picture.

## 00000. 13 Dec (newest -- read this first)

**The 3D walk (workstream D; everything pushed to `main`).** Not yet checked on a real phone.

* **Stairs.** The H Stairs and the Cafe Stairs are wooden brown U stairs, after his videos
  (`woodU`, `hsuPlan`, `cafePlan`). The figure walks them tread by tread: ground floor to first
  floor to cafe floor and back, or with E / Q.
* **Climbing.** Walking at any stair from any side you can reach it from starts the climb: the
  H Stairs, the Cafe Stairs, and the genset's black steel stair, which lands in the Commons. The
  figure walks round to the foot by itself (`towards()`, `roundTo()`, `csUp()`).
* **Genset yard.** It is open to the campus. The genset stands beside the steel stair. The double
  EXIT gate is in the boundary wall behind it, and the wall runs on to the annex's corner.
  `fire_drill.yaml` `genset_gate` moved with it.
* **Speed and stutter.** Walking is 1.75 m/s, running 3.1, a stair 1.6. Fixes for the stutter:
  `box()` shares one geometry per size; `compactRoom` copies geometry without running each
  shape's constructor; the next floor is built a step at a time; nothing builds in the background
  while walking. At phone speed, walking has no frame over 120 ms. A floor change takes 0.4-0.6 s,
  under the loading card.
* **Look.** Walk mode's evening is kept, its violet softer. It was pushed on his "apne end se
  dekh lo ... baaki all OK". To revert it: `evening()` in `twin_rooms.js` and `.wk-grade` in
  `twin_rooms.py`.
* **Checks.** `walk_tools/` (README there): `preview.py`, `stairs_try.py` (every stair from
  nine sides), `walk_prof.py` + `hitch_stacks.py` (phone-speed profile). The pictures and clips
  sent to him are in `frames/share/twin/night_chars/` 30-36 (local only).

**Idea waiting: the phone as the 3D's camera** (his reel of 13 Dec, "absorb krna, how can it help").
Read `docs/idea_phone_camera.md`. It covers what the reel shows (Blender's camera driven by a
phone, paired by QR, walked one to one through a real flat) and five uses, ranked. The cheapest is
"Phone look" in the walk; the most valuable is measuring the real building for the twin. The reel
itself is local: `twin_scans/ideas/`. **Nothing is built: wait for his go.**

**Prompt for the next session:** Read HANDOFF.md section 00000, then 0000, 000 and 00,
CLAUDE.md and the end of docs/night_log.md. Talk to Shamroze in short Roman Urdu; his credit is
low, so reuse what exists. 3D changes: render, send him the pictures, push after his OK.

## 0000. 10-12 Dec

**State at hand-over (12 Dec, early morning):** everything is pushed; `main` = 43d6fe3 plus this
note. One loop runs on the laptop (Shamroze starts it himself: `restart_loop.bat --evidence
--alerts`; never start anything through WMI). The laptop checkout was fast-forwarded to origin.
Untracked `make_people_blender.py` in the checkout is not ours -- leave it.

* **Showcase, Fri 11 Dec 14:30 (done):** deck "EnergyCam - The building wakes up", claude.ai
  artifact fbd8f597-f446-4afc-a050-a17b771bba82, 7 slides after D merged problems 1 and 3; PDF
  `frames/share/EnergyCam_showcase_deck.pdf` (v3 kept as `_v3.pdf`). Never the company's name,
  only 3D renders, no presence/attendance on stage. Bill slide figures (DB): Nov 2024 23,493 u,
  Nov 2025 17,225 u, Nov 2026 forecast ~9,240 u from meter readings 10-30 Nov, solar 6,380 u (Nov),
  ~1,600 u saved. **The real Nov 2026 bill is not entered yet** -- Energy tab "Add a bill".
* **AC audit, 11 Dec night** (`docs/night_log.md`, commits 51a37c3, 8b3a32d): 141-C Cafe was
  read right; the page's "unit off for 11h" was the people's time -> `rooms_dashboard.
  unit_off_started`. AutoOS's evening louvre read "camera moved" -> `ac_detect` `anchor_also`
  (a second view check; AutoOS has one). Admin Room's night "on" is real. Not fixable from
  frames: **141 Room 27 ch7 now shows desks, no AC, at 1280x720 (camera moved/replaced -- ask
  IT)**; night infrared (Finance ch30, Prompt Cafe ch14, Mosque ch6, Room 32 ch25, Marketing
  ch3/13, Basement ch24/25) saw no unit running 9-11 Dec, so nights stay unknown; **141 MR 01's
  camera (ch9) moved on 11 Dec** (its ignore box is still on the table). The remaining in-camera
  units need the on-site on/off (`calibrate_room.py --live`). Scratch replay tools (not in git):
  the coordinator session's scratchpad `all_replay.py`, `cafe_replay.py`, `anchor_eval.py`.
* **3D walker v1-v5 (D, pushed 43d6fe3 after Shamroze's OK):** one skinned MakeHuman body,
  CMU mocap walk (subject 35, files in `twin_scans/work/mocap_cmu35/`, git-ignored), foot lock,
  own shadow, shoulder camera; an original character (never a copy of a game's). Shift = fast
  walk (no run recording). Open nits: a little foot slide at lift-off, run not real.
* **Open, in order:** (1) enter today's meter readings and the Nov 2026 bill; (2) Room 27 camera
  (IT); (3) AC on-site calibrations, meeting rooms first; (4) laptop disk C ~11 GB free; (5) water
  tank board silent since 10 Dec (power/WiFi); (6) funding deadline 14 Dec (`funding/`, never
  committed; never apply or submit for him); (7) pilot: the agent switching ACs itself (IR
  controller; hardware is his call).
* **Questions he was given answers to:** Wi-Fi breaker vs IR controller (breaker strains the
  compressor and cannot set 26 C; IR controller + camera confirms) -- see the session if needed.

**Prompt for the next session:** Read HANDOFF.md section 0000, then 000 and 00, CLAUDE.md and
the end of docs/night_log.md. Recreate the schedules in 0.2 only if Shamroze wants the night
rounds. Check exactly one loop runs (never start it yourself). Talk to Shamroze in short Roman
Urdu; his credit is low -- reuse what exists. Never a name, ID, face or camera picture in git;
tests green before every push; 3D changes pushed only after he OKs the pictures.

> **2 Dec 2026, midday: the last session wound up here** (Shamroze: "sab kuch git pe ya folder pe
> upload kardena, handoff bhi, taake doosre Claude me folder open karun wo samajh jaye aur kaam
> shuru karde"). Everything is pushed to `main`. One camera loop runs on the laptop. A new session:
> read section **00** below, then `CLAUDE.md` ("1 Dec, evening" and "1 Dec, morning"), then the end
> of `docs/night_log.md`. Local-only state (names, faces, desk names) is in
> `people/session_handoff/night_plan.md` on the laptop (items 81-97).

## 000. 5-9 Dec (newest -- read this first, then 00)

**10 Dec, rule:** never start PowerShell or any process through WMI (`Invoke-CimMethod Win32_Process
Create`, `wmic process call create`): the laptop's antivirus blocks it and alerts Shamroze ("kbhi mat
chalana ye, masla ajata hy"). To (re)start the loop or dashboard, ask him to run the .bat himself.

**Built and pushed 5-8 Dec** (details in CLAUDE.md):
* **Recorders by MAC (5 Dec):** DHCP moved dvr2 and xvr3; every recorder has `mac:` in rooms.yaml and
  `recorder_find.py` finds it by ARP + TCP only (new address kept in `recorder_hosts.json`, local).
  IT should still reserve the addresses.
* **Today's Cameras card (7 Dec):** counts cameras, not rooms.
* **Corner chat (7-8 Dec):** `chatbot.py`, a button on every campus tab: meter readings, bills, AC
  stats, team hours; v2 opens anywhere, bills chart, solar vs genset vs KE (`gensets.yaml`: update it
  when the diesel rate changes).
* **Live 3D (7 Dec):** `twin_watch.py`, a thread in the loop, reads 140-H's 3D places' cameras in office
  hours and writes `progress/twin_live.json` + the `_twin_live` row; the 3D moves only changed rooms.
* **Camera view (7 Dec, laptop only):** the real camera picture on the 3D for `twin_watch.PHOTO_ROOMS`.

**9 Dec morning:**
* Office-hour passes were 10-14 min (5 min before 7 Dec). The time outside waiting and counting (the
  batch's pulse: progress_follow, face_sweep) rose from ~110 s to 340-510 s once twin_watch ran beside
  it. Fix a9b9679: twin_watch's BUSY now covers the pulse too. Loop restarted 10:53 (WMI, one loop,
  --evidence --alerts). Check `cycles.csv` office-hour passes come back near 5-6 min; if not, cap the
  pulse (progress_follow / face_sweep) per pass.
* All 11 recorders answer on TCP 554, **xvr3 included (192.168.67.86)** -- open item 1 below is closed.
* The night jobs run to 08:30; passes 07:00-08:30 are slower while they run (expected).

**Next phase (Shamroze, 7-8 Dec, "execute later"):** an asset twin like the X video (asset grid, fly-to
on click, lockout tag, service due / report), and Gemini's ideas: WhatsApp voice notes to work orders,
3D energy X-ray with a 24 h scrubber, auto-calibration, passes under 60 s, tomorrow's bill forecast;
plus HSE (find a desk by employee ID, fire-drill routes -- needs the fire-exit plans). Build on
`asset_intel`, the 3D "Issues & assets" view and `issue_register`. Credit is short: ask before big pieces.

## 00. State on 2 Dec, midday

**4 Dec, morning (newest): wound up and audited** (`docs/audit_2026-12-04.md`). All six phases of the
product master prompt are pushed (AI Facility Manager, Assets, 3D control centre, Action Centre,
Simulator, Reports) with the WhatsApp operations bot's first phase. 33 test files green; all 20 tabs drew
without an error on both campuses (40 headless renders). Open, in order: (1) WhatsApp up to today --
Claude in Chrome was not connected (signed out / another profile); once it is, read the authorised groups
from WhatsApp Web (`wa_ops.web_lines`, `ingest-web`), or use a fresh phone export; (2) xvr3 still off
(8 rooms); (3) Shamroze's calls: statuses on the hosted page (table + grant), Odoo access, OCR download,
the watchdog in Task Scheduler, a live WhatsApp connector (unofficial = against WhatsApp's terms).
On 4 Dec ~10:05 Shamroze said "filhaal rokdo kaam ... windup kro": the four session schedules (resume
check, night round, desk naming review, attendance export) were stopped. The camera loop and its 23:30
night_jobs run on their own. Recreate the schedules (the table below) only when he restarts the work.

**3 Dec, late night: the product master prompt.** Shamroze sent "DIGITAL WORKPLACE -- PRODUCT
EVOLUTION & IMPLEMENTATION MASTER PROMPT" (six phases: AI Facility Manager; assets; 3D control centre;
action centre / Odoo; scenario simulator; reports -- evolve the existing app, never a new one, never a
made-up figure). The assessment is `docs/assessment_2026-12-03.md`. **Phase 1 is done**: the "AI
Facility Manager" tab (second in both rows; `facility_manager.py`, `issue_register.py`,
`docs/facility_manager.md`, `test_facility_manager.py`). On real data it ranks Admin Room's AC (Rs 3,407 a
month, 6 of 6 days) and "Recorder xvr3: none of its 8 rooms answering since 2 Dec 10:36" at the top.
Statuses live on the laptop (`issues/register.json`, git-ignored); the hosted page reads only.
**Phase 2 is done too**: the "Assets" tab (`asset_intel.py`, `docs/assets.md`, `test_assets.py`) -- each
AC room's profile and a shown-factor attention score (Admin Room 35, medium: 11 h a day, 3.3 h empty);
rooms read under 12 h a day are "not scored", never fine. Next: Phase 3 (the 3D control centre: layers
and the room panel's issues), then 4-6 in the prompt's order.
**Phases 3-5 done (3 Dec, ~23:45)**: the 3D's "Issues & assets" view and room "Operations" card; the
Facility Action Centre (approval levels, WO numbers, due dates, verification by the data, an Odoo CSV);
the "Simulator" tab (AC policy, tariff on the bills, workforce growth). Next: Phase 6 (Reports), then the
WhatsApp bot's next steps (qwen2.5:3b is now pulled; OCR; a read-only connector only with Shamroze's scan).
**WhatsApp operations bot, first phase (3 Dec, late night)**: Shamroze sent a second prompt (a local
WhatsApp operations assistant, no paid AI). Built: `wa_chat`, `wa_store`, `wa_outbox`, `wa_xlsx`, `wa_ops`
(`python wa_ops.py demo | ingest | report | ac-alerts | status`), the laptop-only "WhatsApp Ops" tab and the
AC maintenance history on Assets; `docs/whatsapp_ops.md`, `test_wa_ops.py`. The 8 facilities groups'
30 Sep exports are in `whatsapp/ops.sqlite` (git-ignored): 666 complaints, 48 matched to a "done". Dry-run
only, nothing sent. Waiting on him: a fresh export, the groups list (`whatsapp/config.yaml`), a smaller
local model or night-only runs (1.4 GB RAM free with the loop), an OCR engine, the live connector choice.

**3 Dec, night:** a lean audit (5 code areas, every serious finding checked by an independent skeptic)
ran; its plan and the rest of the work are in `people/session_handoff/queue_2026-12-03.md` (local, git-ignored --
start there). Done and pushed: a recorder off the network is set aside by one TCP check (`room_loop.port_open`,
`recorder_down`; never a login), its desks' passes are "not watched", never "away" (`room_loop.note_unread` ->
`seats/unread/<day>.csv`, `progress_data.unread`), a camera-off day is no "day missed"; the 3D tab puts the real
materials on when they arrive late (the "sometimes real, sometimes cartoonish" look). Loop restarted 3 Dec 02:21.
xvr3 is still off the network (a person must check it).

**3 Dec, morning:** the product is **Disrupt Workplace** (Shamroze's name; code keeps its names) and the goal is
"above Envoy, international level". Done: waste only for camera-read ACs on every page and in the Monday mail
(`energy_rooms` waste_* = seen; est_* = the all-units estimate); Management like for like (`money_compare`);
3D phones get smooth edges and real sun shadows, the sun from the side fitted to the place shown; meeting rooms
(`meeting_rooms.py`), space plan (`seating.space_plan`) and team weekday patterns (`today_view.dept_weekdays`,
Management Preview); the mail falls back to port 587. Next, in `docs/roadmap_2026-12.md` and the local queue:
check the 7 Dec mail went (`weekly_report.log`), busiest weekday x hour heatmap, a "Desks & rooms" section in the
Monday mail, "How we measure" page with accuracy badges (A1/C2), CO2e with a cited factor (C3), sites in config (C5).

**What runs by itself now (no Claude needed):**
* The camera loop (`room_loop.py`, one loop) -- and from it, every night at 23:30, `night_jobs.py`:
  faces to numbers (desk_ada embed / pics / refs), the desk check (desk_match --nightly), the
  one-to-one desk names (`desk_assign.py --apply`, score 1.0+ only), then the places replays of
  both campuses, the gate's backfill and gate_match. Nothing new starts after 08:30. Log:
  `people/night_jobs.log`; how it ended: `people/night_jobs_last.json` (also on the Today page).
  First night (1-2 Dec): 8 desks named; both replays stopped at their time limits (they resume).
* The Monday mail (weekly_report) as before.

**New on the dashboard (1-2 Dec):**
* **Today** tab, the first and default: people in, "AC running, nobody in" (only units a camera
  SEES -- `energy_rooms.seen_waste_rs`), people with the AC off, cameras down, data freshness, a
  short "Do now" (since when / how sure / Facilities), "Since yesterday", an electricity table
  (meters' units, AC a camera reads, this bill so far / expected, last bill, same month 2025 and
  2024), and "When each team is in" (department hours and the quiet window for maintenance).
  `today_view.py`, `rooms_dashboard.show_today` / `today_power`.
* Meter readings: Enter saves. Presence: "This week, in short" (teams only) at the top.
* 3D: foliage and lawn look real (not toy-like); "Whole building" (twin_real) frames all four
  floors; "Whole building" in twin_rooms fits the campus; the tap highlight clears.
* Speed: the attendance summary is read once per export (`cached_summary`), Today ~3 s.
* App audit: `docs/app_audit_2026-12-01.md`.

**Open, in order:**
1. **xvr3 (140-H, 192.168.67.23) is off the network since 2 Dec ~10:36** -- no ping, no RTSP, no
   web. Its 9 rooms read "unknown" and each pass takes ~9 min. A person must check its power /
   cable. Never retry a login; check TCP 554 only.
2. Shamroze to decide: "waste only for ACs a camera sees" on every page (Who comes when's "could
   save", Savings & peak, the Monday mail), or Today only.
3. The AC estimate for units no camera reads runs high (on 1 Dec it came above the whole first
   floor + cafe meter). Calibrate `ac_duty` / the assumed hours against that meter (no solar).
4. Shamroze to pick the next big build from his product brief: Odoo maintenance tickets
   (closed-loop maintenance) or meeting-room recovery (needs where bookings live).
5. Presence, small: the report card's "average" divides desk time by minutes watched, "today so
   far" by the office day -- make them the same; `productivity_view.drop_gaps` uses this campus's
   cut day, `attendance.cut_short` all campuses.
6. 3D realism next (one change at a time, screenshot before/after, keep only clearly better): the
   judge's spec in `people/session_handoff/design_specs_2026-12-01.txt` (sun shadows fitted to the
   view, lamps that glow by their basis, physical glass, skirting/door trim, desk clutter). The
   Today v2 and Presence design specs are in the same file.
7. By eye for Shamroze: 141 Outside (NVR 4) small box at the far gate, Squat Wolf Room 3,
   Atrium Glass (night_log 1-2 Dec); desks nvr4.24-8, nvr4.23-3, dvr2.9-3.
8. Waiting on him: WhatsApp alternative (email or Telegram), Odoo API key, campus videos /
   Scaniverse scans for the 3D, the vest/badge decision for the crew.

**Schedules to recreate (they die with a session; night_jobs needs none):**

| What | When (laptop time) |
|---|---|
| Resume check (one loop, cycles.csv under 15 min, xvr3 TCP 554) | :07 and :37 every hour |
| Night round ("A night on its own" in CLAUDE.md) | :47 every 2 h |
| Desk naming review (read-only: `desk_ada.py measure` 90%+, night_jobs_last.json) | 21:23 |
| Attendance export (Data Studio, link in the laptop's memory file attendance-report.md) | 10:53, 22:53 |

**Prompt for the next session:**

> Read HANDOFF.md section 00, CLAUDE.md ("1 Dec, evening") and the end of docs/night_log.md.
> Recreate the four schedules in 00. Check exactly one loop runs and whether xvr3 answers. Then
> take the open list in order. Talk to Shamroze in short Roman Urdu, step by step. Never a name,
> ID, face or camera picture in git; tests green before every push; one change at a time on the
> 3D, checked by eye.

## 0. State on 1 Dec, midday (history)

**140-H Presence (the Progress tab, behind PROGRESS_PASSWORD):**

| | 30 Nov | 1 Dec, midday |
|---|---|---|
| 140-H employees with a camera day | ~71 of 146 | 139 of the 142 in the building that week (7 more never came in) |
| Desk staff with a desk in a camera | ~71 | 87 of 131 |
| "Fully observed" (star) | 33 | 50 |
| Building time a camera placed | 36% | 44% (58% for those with a desk) |
| Time no camera watched | 11% | ~0% (the recordings filled the gaps) |

How (all in `CLAUDE.md`, "1 Dec, morning"):
* `desks_data.named_seats_missing` -- named desks that fell out of `progress/desks.csv` keep their
  person.
* One-to-one desk assignment (punch timing + AdaFace desk faces); only score >= 1.0 is named.
  Measured: 1.5+ 95% right, 1.0+ 86%, under 1.0 27%.
* `progress_data.nodesk_places` -- a camera day (faces, gate, machines) for everyone with no desk on
  the board, and the workforce; both campuses (`nodesk_path`), sent inside the `_attendance` rows.
  Since 1 Dec noon a desk on the other campus's cameras does not hide a person from this campus's
  camera day.
* `desk_face_hits` -- hot desking: a desk's hourly picture names its sitter (94%).
* Wording: never "not seen"; "in the building, where no camera reads faces".
* The campus day wall (`employee_report.campus_day_html`); office boys' and janitorial "work seen"
  (`crew_day` / `crew_work_html` / `crew_card_work_html`) -- never a score.

**Faces:** `face_sweep` reads 140-H first since 1 Dec 10:58 (its cameras twice as often, its streets
and gate -- the way to 141 -- every round, 4 cameras a minute). Compare the day's
`people/sightings/<day>.csv` count with 30 Nov (255 live).

**Dashboard speed (1 Dec):** only the live views refresh, once a minute (it was every tab every
30 s); a tab click shows "Opening ..."; the 3D builds a place when it is first shown; the password
door has its own Show / Hide.

**3D tab:** 140-H's 58 places (29 detailed from the cameras, 29 plain), real colours per room, people
as figures, contact shadows, lit screens where people are counted; 141-C/D's 59 rooms in a typical
layout. Waits on Shamroze's campus videos to match.

## 0.1 Open, in order

1. Shamroze: check by eye three desks the machines doubt -- `nvr4.24-8`, `nvr4.23-3`, `dvr2.9-3`.
2. Shamroze: coloured vest or badge for janitorial and office boys? (Then build a vest detector:
   their rounds area by area, which faces cannot give.)
3. Shamroze: what looks wrong on the phone's Presence page (a screenshot), then simplify it.
4. Brainstorm he liked, not built: the day time-lapse (whole building, 30 s); a daily "pulse" message
   to department heads; smart alerts (punched in but unseen for hours, meeting-room no-shows,
   12-hour streaks).
5. Three 140-H people with one-punch days in the window have no camera day (an IN with no OUT on
   one day only): `places_day.machines_for` gives them none -- look if it matters.
6. Campus videos from Shamroze -> match the 3D.

## 0.1a 1 Dec, evening: the product pass (Shamroze sent ChatGPT's "Global Product Vision" brief as a benchmark)

* **Today** tab (`today_view.py`, `rooms_dashboard.show_today`): the first tab, and the tab a campus
  opens on. People in now, empty rooms whose AC wants checking (rupees only where a camera SEES the
  unit running), people sitting with the AC off, cameras not answering (a room in its private hours
  is not a fault), the data's freshness (loop, meters read today, last punch), and a "Do now" list.
* **Meter readings**: one form, Enter saves; a reading lower than the last is refused with a message;
  "Fix or fill a past day's reading" folded under an expander.
* **Presence for a CEO**: `employee_report.ceo_brief` / `ceo_brief_html` -- "This week at <campus>,
  in short" at the top of the Presence page: today so far (a day HR's export cut short is never
  counted as absence), attendance this week vs last, arrivals after 11:00, teams (5+) whose
  attendance fell 10+ points, long days by department. Teams only, nobody ranked. Workload folded.
* **The night runs itself**: `night_jobs.py`, started by the loop at 23:30 (`room_loop.
  desk_match_nightly`): desk_ada embed / pics / refs, places_replay for both campuses, desk_match
  --nightly, `desk_assign.py --apply` (the one-to-one assignment, now in the repo, 1.0+ only),
  entrance_backfill, gate_match. Each step has its own limit; one failing never stops the next; none
  starts after 08:30. Log: `people/night_jobs.log`; how it ended: `people/night_jobs_last.json`.
  `desk_ada.py` moved into the repo (code only; its caches stay under people/).

## 0.2 Schedules to recreate in a new session (they die with a session)

Since 1 Dec evening the places replays and the desk naming are in `night_jobs.py` (the loop starts
it); a session only needs these:

| What | When (laptop time) |
|---|---|
| Resume check (one loop, cycles.csv under 15 min; read people/night_jobs_last.json in the morning) | :07 and :37 every hour |
| Night round ("A night on its own" in CLAUDE.md) | :47 every 2 h |
| Desk naming review (desk_ada measure must stay 90%+; doubtful rows to a review PDF) | 21:23 |
| Attendance export (Data Studio report, link only in the laptop's memory file) | 10:53, 22:53 |

## 0.3 Prompt for the next session

> Read HANDOFF.md section 0, CLAUDE.md and the end of docs/night_log.md. Recreate the schedules in
> 0.2. Check exactly one loop runs. Then take section 0.1 in order. Talk to Shamroze in short Roman
> Urdu. Never a name, ID, face or camera picture in git; tests green before every push.

---

# Earlier: handoff, 28 Nov 2026 (updated 29 Nov, 08:20)

> **29 Nov, 08:20: the last session ended here.**
>
> * Everything is pushed, and Streamlit Cloud redeploys from `main` by itself.
> * The camera loop (`room_loop.py`) is **still running** on the laptop, one loop, so the dashboard stays
>   live.
> * The previous session's scheduled checks were **cancelled** so that two Claude sessions never run
>   rounds side by side. Recreate them in the new session (section 3).
> * Read section 5 for what changed since 28 Nov, morning.

This file is the place to start: where the project stands, what runs where, what is open, and a prompt
for the next Claude session. `CLAUDE.md` has the full running notes. The old `README.md` and `HANDOVER.md`
describe the October single-room system.

> This repository is **public**. It holds code, counts and rules only. No names, employee IDs, photos,
> face numbers, camera pictures, passwords or database URLs belong here. Those stay on the camera
> laptop: `.env`, `people/`, `progress/`, `frames/`, `twin_scans/` and `progress.yaml`, all git-ignored.

---

## 1. What EnergyCam is now

EnergyCam uses the existing CCTV of two Disrupt campuses in Karachi:

* **140-H**: one building, basement to 2nd floor; 96 cameras in 62 rooms.
* **141-C/D**: two joined buildings with five more recorders.

It started as "is this room empty while its AC runs?" and grew into building and people intelligence.

**Energy and AC**

* Live occupancy for every room.
* AC on/off, read from each unit's display or louvre. A unit no camera sees is "unknown", never guessed.
* An empty-cooling ledger in rupees.
* Meters, bills and solar before/after.
* Savings & peak.
* A weekly e-mail.

**Desks and presence**

* 167 desks found at 140-H, each read every pass:
  * at the desk or away;
  * computer, phone or talking;
  * an hourly picture, kept locally.
* HR's attendance punches (IN/OUT) are imported.
* Every office employee has a **Presence** card. It was called "Productivity" until 28 Nov.
  * Attendance 40%, desk 40%, desk activity 20%.
  * A gold star means "fully observed".
  * The card shows coverage as minutes, and why the rest was not seen.

**Faces** (HR approved; the staff were told; everything stays local)

* Gate faces are checked against the punch machines and are about 96% right.
* Desk faces, punch timing and AdaFace together name desks.
* Doubtful names go to one review PDF for Shamroze.
* Away from the desk, faces are matched on the cafe, prayer, smoking and corridor cameras.

**Management Preview** (first tab, password)

* KPI cards and a schematic three.js 3D twin.
* Team-level patterns and discoveries with evidence.
* An Experiment Lab, rooms, savings, and an evidence-and-trust panel.

**Owner:** Shamroze. Talk to him in short Roman Urdu, step by step, one command at a time.

## 2. Rules that are never bent

These are in full in `CLAUDE.md`.

1. No camera picture in git, on the hosted page, or sent to any outside AI. The repo is public.
2. Credentials only in `.env`. Never print, commit or log a password or database URL.
3. Database grants stay narrow.
4. Never change recorder settings. Never retry a refused recorder login (XMeye-type recorders lock the
   account).
5. Work on `main`. Run every test before a push; push only green. Run `git status` before every commit.
6. **The 141 gym is ladies-only 15:00â€“20:00.** Its camera is never opened then, and no picture from those
   hours is kept. `private_hours` in `rooms.yaml` and `room_loop.fetch` enforce this.
7. Never a name, ID or face number in the repo. The hosted page gets codes and numbers, plus names only
   behind the password where `progress.yaml` says `cloud_names: true`.
8. Say "at the desk" / "presence", never "productive", for anything a camera measures.
9. Unknown is neutral. Time no camera saw never counts against anybody.

## 3. What runs where

| Piece | How |
|---|---|
| **The loop** | `room_loop.py`: every camera every pass (2â€“10 min), YOLOv8-small, AC reading, desks, faces, places. Started with `restart_loop.bat --evidence`. **Exactly one loop**, which is a parent plus its quiet_start child. Reads `rooms.yaml` once at start: restart it after any change. Each pass is logged to `cycles.csv`. |
| **Starting it so it outlives a Claude session** | PowerShell, sandbox disabled: `Invoke-CimMethod Win32_Process Create` with `cmd.exe /c "C:\hfm_energy_project\restart_loop.bat --evidence"`. List processes with `Get-CimInstance Win32_Process`, also sandbox disabled, because the sandbox hides them. |
| **Laptop dashboard** | `run_dashboard.bat` (`rooms_dashboard.py`, Streamlit): the full version, with names and camera pictures. |
| **Hosted dashboard** | Streamlit Community Cloud. It redeploys from GitHub `main` by itself and never shows a camera picture. |
| **Tools** | git at `%LOCALAPPDATA%\miniconda3\Library\bin\git.exe`; python at `%LOCALAPPDATA%\miniconda3\envs\hfm_energy\python.exe`. Commit messages go through a file (`git commit -F`), because PowerShell 5.1 breaks quotes. |
| **Attendance** | HR's Data Studio report, a rolling 24 h window (its link is in local memory, not here). In the app browser, about every 12 h: right-click the table > Refresh data > Export chart > Export data > CSV. Then `python attendance_import.py <the .tmp file>`. |
| **Desk naming round** (about every 3 h in office hours) | `python desk_match.py --nightly`, then `python coverage.py`. Sure pairs name themselves; doubtful ones go into one numbered review PDF for Shamroze. |
| **Night audit** (every 2 h) | `python field_audit.py`, in the background, about 17 min. Read `field_audit_*/verify.txt` and the pictures in `frames/verify/`. Fix only what is clearly wrong: an `ignore:` box over a spot nobody uses, or a room's own `conf`. Log 2â€“3 lines in `docs/night_log.md`. |
| **Places replay** (night) | `python places_replay.py <day> 09:30 21:00`, and `--campus 141 --skip cd_nvr3 --one cd_nvr2`. |
| **Tests** | The 25 files listed in `CLAUDE.md` (`test_room_loop.py` â€¦ `test_management.py`). All passed on 28 Nov. |

**Schedules die with a Claude session. Recreate them** (CronCreate; these are the ones the last session
ran):

* **night round**, every 2 h at :47 ("A night on its own" in `CLAUDE.md`).
  * While a places replay holds recorder streams, pause the replay (Stop-Process its python PID), run
    `field_audit.py`, then start the replay again with the same command. It resumes from its done-marks.
* **resume check** at :07 and :37 (cron `7,37 * * * *`):
  * exactly one loop, and `cycles.csv` under 15 min old;
  * a restart only through WMI;
  * then the approved open items in the local `people/session_handoff/night_plan.md`.
* **desk naming round** at 21:23 and 23:23:
  * `people\session_handoff\desk_ada.py embed`, then `pics`, `refs`, `measure`. The measure must stay
    90%+ right at bar 0.35, gap 0.10.
  * Then `desk_ada.py propose`, `desk_combine.py --apply` and `agree_eval.py unnamed`. Name only rows
    with z of 5 or more.
  * Then `coverage.py`.
* **places replay**, nightly, for the office day that has just ended. Launch it through WMI:
  * 140-H at 21:47: `python places_replay.py DAY 09:30 21:00`;
  * 141 at 23:47:
    `python places_replay.py DAY 09:30 21:00 --campus 141 --skip cd_nvr3 --one cd_nvr2`.

  Only one replay at a time. Skip holidays.
* **attendance export**, about every 12 h. Section 3 above has the steps; also run it before Shamroze
  looks at the front door's department line.

## 4. Where the numbers stand (28 Nov 2026)

* **Attendance-scored office staff:** 128 at 140-H, 177 at 141-C/D (the workforce is counted apart).
* **Desk staff with a named desk a camera sees:**

  | Campus | Named | Fully observed (new rule) |
  |---|---|---|
  | 140-H | 79 of 125 | 38 |
  | 141-C/D | 36 of 175 | 11 |

* **Coverage of desk-named staff,** time placed by a camera out of the machines' time in the building:
  * 140-H: 51%. On days places were tracked, about 89% of the unseen time is "their desk seen empty and no
    other camera named them".
  * 141-C/D: 44%. 218 h of the unseen time is cameras that do not answer (cd_nvr3 never opens; it is left
    alone and never retried).
* **Accuracy:**
  * Gate face names: about 96% right against the punch machines.
  * Desk presence: about 80% right on 72 hourly pictures checked by eye; 97% on the five pilot desks.
  * Away-from-desk places, checked by eye: 140-H 22 of 30 right; 141 9 of 20 right.

## 5. What changed on 28 Nov

* **Advisor zip for ChatGPT.** Code, 15 page screenshots and 20 anonymised employee-days. The key stays on
  the laptop.
* **ChatGPT's master build brief.** Shamroze picked from it:
  * "Presence", not "Productivity", on every page;
  * the star renamed "fully observed";
  * coverage as minutes on each card;
  * a reason for every not-seen stretch;
  * a real 3D twin, one verified floor first.
* **Star rule (15eab13).** The shares are now of the machines' time in the building, not of the camera's
  own first-to-last sighting. Someone seen only 12:00â€“13:00 used to be "100% at the desk". The star needs
  at least 30% at the desk and at least half the time placed by a camera.
  (15eab13's commit message is stale by mistake; the night log has the right one.)
* **Presence rename and coverage line (e098296).**
* **Reasons for not seen (fdae002).** Each stretch is one of: `desk_empty`, `unwatched`, `untracked`
  (days before places were tracked) or `no_record`.
* **UPS Room ignore box.** A stored orange chair was being read as a person.
* **`twin_scans/` is git-ignored,** together with `*.ply`, `*.spz`, `*.glb` and `*.splat`.

**Later on 28 Nov, and the night to 29 Nov:**

* **Reasons for "not seen"** on the cards (fdae002). At 140-H, nearly nine tenths of the unseen time is
  the desk seen empty with no face read anywhere else.
* **Face funnel** (083f56c): each camera's counts of where faces are lost, in
  `progress/face_funnel/<day>.csv` (local). The full-size replays write
  `people/sightings/replay/face_funnel/`.
* **face_sweep reads the cameras that give faces more often** (e2ed614). The round is ordered by the
  replays' sightings per look. On 26 Nov, 34 of 97 cameras never named anybody.
* **Stronger references** (854e325). A person may have several AdaFace references, and the best counts.
  `people/ada_refs.npz` now adds each named desk's camera faces; rewrite it with
  `desk_ada.py refs`. On single desk looks, 37% were named instead of 10%, at the same ~92% precision.
* **Front door department line** (45921ba, 839aef8). Each campus card shows the staff in by the
  attendance machines: workforce apart, then by department, with the time of the last punch.
* **Hosted One room page** (8b92de4): no ValueError on a room whose people-per-unit is missing.
* **27 Nov recordings fully replayed.** 771 sightings (140-H 491 of 110 people, 141-C/D 280 of 89),
  against the live loop's 74 that day.
* **Ignore boxes from the night audits:**
  * Solar Array ch32: a tarp.
  * 141-D MR01: the next office through the glass.
  * Pantry ch17: the counter.
  * 140-H Lobby Area: a coffee-table corner.
* **For Shamroze:** in 141 Room 6 (ch06), two empty office chairs read as a person at night. They are
  seats, so there is no box; give the room its own `conf_after_hours` if it repeats.
* **Last counts:**

  | Campus | Desk camera | Stars |
  |---|---|---|
  | 140-H | 79 of 125 | 39 |
  | 141-C/D | 36 of 175 | 11 |

## 6. Known limits

* Many office cameras look **down** from the ceiling, so there is no face to read at the desk. Corridor
  cameras are read on 640x360 sub-streams, too small for a face.
* Sightings away from the desk need a face. Body re-ID (OSNet) is only "possible" and needs a person to
  confirm it.
* Naming desks: punch timing alone is about 70â€“85% right. Shamroze's last review was 1 of 3 right. Few
  141 desks are named.
* Desk activity (phone / talking / computer) is rough. On low-resolution cameras (nvr1, nvr4) it cannot be
  told.
* One laptop, CPU only (OpenVINO). If it sleeps, or the Claude session ends, the loop can stop.
* The attendance import is manual. The laptop clock runs about 160 s fast; an offset is measured each day.
* Room temperature is not measured. Rooms whose units are partly read are "assumed".
* **Licences:** InsightFace SCRFD and AdaFace weights are research-use; YOLOv8 is AGPL-3.0. Both need a
  review before anything commercial.
* The app is one 7,500-line Streamlit file with about 15 tabs.

## 7. What to do next, in order

1. **Fewer "not seen" minutes, measured.** At 140-H the gap is face reads where people go once they leave
   the desk:
   * the main stream on the cafe, corridor and entry cameras;
   * a bigger `face_sweep` budget;
   * event-driven reads where a desk just emptied.

   Measure before and after with `productivity_view.not_seen` summed over each campus. Never lower the
   face thresholds just to cut "not seen".

   Since 28 Nov 14:12 the loop writes a **face funnel**, `progress/face_funnel/<day>.csv` (local). Per
   camera it counts the people away from desks lost at each step: too small, at a seat, no face, below
   the bar, two people too close, named, written. In the first 11 minutes, on a Saturday, 110 people gave
   51 too small, 21 no face, 12 below the bar and 1 named. On a weekday, sum it per camera. Where "too
   small" leads on the 640x360 sub-stream cameras (nvr1, nvr4), move those cameras into `face_sweep`'s
   main-stream rotation, then compare sightings written per day.
2. **Real 3D twin, one floor first: the 140-H ground floor.** Shamroze will bring:
   * photos of the fire-exit plans, every floor;
   * **Scaniverse** scans (Android, processed on the phone), taken with the office empty;
   * two or three tape measurements a floor.

   He copies them by cable into `twin_scans/`, which stays local. Then:
   * align the scan on the plan (Blender);
   * show it in three.js with a Gaussian-splat viewer plus plan geometry;
   * give rooms stable IDs, clickable for live AC and occupancy;
   * place people as anonymous avatars by CCTV-to-plan calibration, never faces.

   An iPhone Pro with Polycam, or a professional laser scan, would be more exact if one becomes available.
3. **One app, not fifteen tabs.** Six destinations: Command Center, People (Presence), Digital Twin,
   Energy & Sustainability, Facilities, System & Admin. One local **Operator Console** for desk review,
   sightings, attendance import and night jobs. Migrate to Next.js + FastAPI only gradually, read-only
   screens first, keeping the Python loop.
4. **Management Preview.** Store insights and experiments; this needs an administrator to run one SQL.
5. **AC calibration** from `frames/ac_keep/`: units seen switching on the kept frames.
6. **141 desks:** naming rounds; the 141 offices' places replay.

**Waiting on Shamroze:**

* the 3D scans and plan photos;
* firm answers on doubtful review rows;
* a current seating sheet with employee codes (optional);
* the laptop clock sync;
* whether HR can give work-system data for real performance (tickets, deliverables). Until then the cards
  say "not assessed".

**Rejected:**

* gait recognition;
* buying hardware before a benchmark;
* matching clothes from the gate to the desk;
* AC outdoor-unit reading.

## 8. Local files a new session needs (laptop only, never in git)

* `people/session_handoff/night_plan.md`: the numbered running plan, with what is approved and open.
* `people/session_handoff/`: review PDFs, naming tools, boss reports, the advisor zip and its key.
* `people/`: roster, directory photos, face numbers, desk names, sightings, attendance exports.
* `progress/`, `frames/`, `seats/`: the loop's local records and pictures.
* Claude's memory files: `C:\Users\<user>\.claude\projects\C--hfm-energy-project\memory\`.

---

## 9. Prompt for the next Claude session (copy and paste)

```
AT ONCE: create the six schedules in HANDOFF.md section 10 with CronCreate -- each cron and its prompt
exactly as written there -- so the rounds start immediately. Then:

You are continuing EnergyCam in C:\hfm_energy_project (branch main) for Shamroze. Talk to him in short
Roman Urdu, step by step, one command at a time.

First, read: HANDOFF.md (this hand-off), CLAUDE.md (full notes and the rules that are never bent),
people/session_handoff/night_plan.md (local, the numbered plan: what is approved and open), and the
memory files. Then check:
1. Exactly ONE loop: list python processes with Get-CimInstance Win32_Process (sandbox disabled), command
   line containing room_loop.py; a parent plus its quiet_start child is one loop. Never start a second.
2. The last line of cycles.csv is under 15 minutes old. If no loop runs, start it with Invoke-CimMethod
   Win32_Process Create 'cmd.exe /c "C:\hfm_energy_project\restart_loop.bat --evidence"' (sandbox
   disabled). If a loop runs but cycles.csv is stale, do not start another: check TCP 554 on the
   recorders (no login retries) and tell Shamroze.
3. git pull, git status, and run the 25 test files listed in CLAUDE.md.

Recreate the schedules (they die with each session): the night round every 2 h ("A night on its own" in
CLAUDE.md); a resume check at :07 and :37; the desk naming round (desk_match.py --nightly, then
coverage.py) about every 3 h in office hours; the attendance export about every 12 h (app browser, HR's
Data Studio report; steps in HANDOFF.md section 3 and in local memory).

Then continue HANDOFF.md section 7, in order, one small tested milestone at a time:
(1) cut "not seen" by reading faces where people go once they leave the desk -- measure first and after
    with productivity_view.not_seen per campus; never lower thresholds just to cut "not seen". On the
    first weekday (Mon 30 Nov), compare the live sightings a day (people/sightings/<day>.csv) with
    26-27 Nov's 63-74 now that the sweep is ordered by yield and the references include desk faces;
    read progress/face_funnel/<day>.csv per camera and move the "too small" sub-stream cameras into
    the main-stream sweep;
(2) the real 3D twin of the 140-H ground floor, once Shamroze's Scaniverse scans and fire-exit plan
    photos are in twin_scans/ (local only);
(3) toward six destinations and one Operator Console, gradually.

Never: a camera picture, name, employee ID, face number, password or database URL in git, on the hosted
page or to an outside AI; open the 141 gym camera from 15:00 to 20:00 or keep a picture from those
hours; change recorder settings or retry a refused login; push without every test green; call a camera
measure "productivity" (it is presence; unknown time is neutral). Before each commit run git status and
look at the diff for pictures and names. End each piece of work with 2-3 lines in docs/night_log.md and
an update to people/session_handoff/night_plan.md.
```

---

## 10. The schedules: create these at once, verbatim (CronCreate, recurring)

These are the rounds the last session ran, updated. Each one has its cron and its prompt; paste the
prompt text exactly. They are session-only: a new session must create them again.

### 1. Resume check: cron `7,37 * * * *`

```
EnergyCam resume check. The PowerShell sandbox hides other processes: list them with dangerouslyDisableSandbox (read-only Get-CimInstance Win32_Process). a) Exactly one loop: python processes whose command line has room_loop.py (a parent + its quiet_start child is one loop). b) Last line of cycles.csv under 15 min old. If no loop is running: start it with Invoke-CimMethod Win32_Process Create 'cmd.exe /c "C:\hfm_energy_project\restart_loop.bat --evidence"' (sandbox disabled, so it outlives the session) and check a pass comes within 15 min. If a loop runs but cycles.csv is stale >15 min: do not start a second one -- check TCP 554 on the recorders (no login retries), report to Shamroze in short Roman Urdu. c) Then continue with any open, approved item in people/session_handoff/night_plan.md; if nothing approved is open, stay quiet.
```

### 2. Night round: cron `47 */2 * * *`

```
EnergyCam night round ("A night on its own" in CLAUDE.md). git is at %LOCALAPPDATA%\miniconda3\Library\bin\git.exe; python at %LOCALAPPDATA%\miniconda3\envs\hfm_energy\python.exe. 1) git pull. 2) If a places_replay.py python process is running (check with the sandbox disabled), Stop-Process it first and start it again with the same command after the audit (it resumes from its done-marks). python field_audit.py (run in background, it is long); read field_audit_*/verify.txt and look at the pictures it names; check_room.py --room "<room>" shows what the loop itself counts. 3) Fix only what is clearly wrong (ignore box / room conf, never over a seat people use); leave the uncertain for Shamroze with the picture file name. 4) If anything changed: all tests from CLAUDE.md, git status (no pictures, no names/IDs in the diff), commit, push. 5) If rooms.yaml changed: restart the loop with restart_loop.bat --evidence launched through Invoke-CimMethod Win32_Process Create, sandbox disabled, so it outlives the session; check one loop only. 6) Add 2-3 lines to docs/night_log.md (time, what the audit found, what changed), commit, push. Never open the 141 gym 15:00-20:00, never retry a recorder login, never a camera picture or a name in git.
```

### 3. Desk naming round: cron `23 21,23 * * *`

```
EnergyCam desk-naming round. In C:\hfm_energy_project, python = %LOCALAPPDATA%\miniconda3\envs\hfm_energy\python.exe; steps over 10 min run in the background. 1) people\session_handoff\desk_ada.py embed, then pics, then refs (refreshes people\ada_refs.npz: photo + gate, plus each named desk's camera faces). 2) desk_ada.py measure: bar 0.35 gap 0.10 must stay 90%+ right on the named desks, else name nothing and tell Shamroze. 3) desk_ada.py propose, then people\session_handoff\desk_combine.py --apply. 4) people\session_handoff\agree_eval.py unnamed; name only rows with z >= 5 whose eid is unique and not taken (desks_data.save_desk_name). 5) coverage.py and the star count (productivity_view.complete per campus). 6) Doubtful rows with gate pictures -> people\session_handoff\gate_review_pdf.py; send (SendUserFile) only if 8+ NEW rows. Tell Shamroze in one or two short Roman Urdu lines: desk-camera and star counts per campus. Every time: one loop only, cycles.csv under 15 min. Never a name, ID or picture in git; never retry a refused recorder login; never the 141 gym 15:00-20:00.
```

### 4. Places replay, 140-H: cron `47 21 * * *`

```
EnergyCam nightly places replay, 140-H. DAY = the office day that has just ended (today, or yesterday after midnight); skip a holiday. In C:\hfm_energy_project: if no python process with places_replay.py in its command line is running (check with the sandbox disabled), launch through Invoke-CimMethod Win32_Process Create (sandbox disabled, so it outlives the session): cmd.exe /c "set PYTHONIOENCODING=utf-8&& call %LOCALAPPDATA%\miniconda3\Scripts\activate.bat hfm_energy && cd /d C:\hfm_energy_project && python places_replay.py DAY 09:30 21:00 > people\places_replay_140.log 2>&1". Then check one loop only and cycles.csv under 15 min old. One short Roman Urdu line. Never a name, ID or picture in git; never retry a refused recorder login.
```

### 5. Places replay, 141-C/D: cron `47 23 * * *`

```
EnergyCam nightly places replay, 141-C/D. DAY = the office day that has just ended (today, or yesterday after midnight); skip a holiday. In C:\hfm_energy_project: if no python process with places_replay.py in its command line is running (check with the sandbox disabled; if the 140-H one still runs, leave it and start this one at the next resume check), launch through Invoke-CimMethod Win32_Process Create (sandbox disabled): cmd.exe /c "set PYTHONIOENCODING=utf-8&& call %LOCALAPPDATA%\miniconda3\Scripts\activate.bat hfm_energy && cd /d C:\hfm_energy_project && python places_replay.py DAY 09:30 21:00 --campus 141 --skip cd_nvr3 --one cd_nvr2 > people\places_replay_141.log 2>&1". The 141 gym is never read (places_replay never opens it). Then check one loop only. One short Roman Urdu line. Never a name, ID or picture in git; never retry a refused recorder login.
```

### 6. Attendance export: cron `53 10,22 * * *`

```
EnergyCam attendance export (Shamroze approved, every ~12 h). In the built-in browser (Claude_Browser tools), open HR's "last 24 hour attendance" Data Studio report -- its link is in the local memory file attendance-report.md (never in git). It is signed in already; if a Google sign-in page shows, ask Shamroze to sign in himself. Right-click the table > Refresh data, wait, right-click > Export chart > Export data > CSV > Export. Then: python attendance_import.py "<the newest .tmp in %USERPROFILE%\Downloads>" (it moves the file into people\attendance\, drops repeats). Report the punch count and time range in one Roman Urdu line. Never type a password; never put the link, a name or an ID in git.
```
