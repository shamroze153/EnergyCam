# How right it is, against people looking

Not one machine against another (that is docs/accuracy.md): pictures counted
by eye first, blind, the machine's figure opened only after.

## People in the picture -- 22 Dec 2026

24 rooms with an AC camera, one random picture each of Monday 21 Dec, 11:30 to
19:00, raw; 71 people by eye (a few unsure by one, and taken so).

| Detector, confidence | people of 71 | missed | too many | exact | empty / occupied right | s a picture |
|---|---|---|---|---|---|---|
| YOLOv8s, 0.25 (what runs) | 61 | 7 | 1 | 17 of 24 | 23 of 24 | 0.8 |
| the same, contrast evened out | 58 | 10 | 1 | 15 | 23 | 1.0 |
| YOLO11m, 0.20 | 63 | 6 | 2 | 17 | 24 | 2.0 |
| YOLO26m, 0.20 | 66 | 4 | 1 | 19 | 24 | 1.5 |

* What runs counts about one person in seven too few, and hardly ever one too
  many: people in the dark, from behind over a chair's back, at the edge.
* The one room read empty with people in it: 141 Room 32 (green carpet), two
  people against dark chairs. Such a miss is what a false "AC on, nobody in"
  would come from.
* One camera's picture, not the room's figure on the page: a room of several
  cameras has more chances.
* 24 pictures are few. Before the detector is changed: more of them.

The same day, both on the laptop's Intel graphics (OpenVINO, 1280x736):

| | YOLOv8s | YOLO26m |
|---|---|---|
| a picture on the graphics (on the processor, as the loop does: 800 ms) | 65 ms | 193 ms |
| people in the 24 pictures, 0.25, no zones | 62 | 66 |
| boxes in 126 pictures of 00:30 to 04:30, hardly anybody in, 0.25, no zones | 33 | 11 |
| cameras of 50 with such a box | 14 | 3 |

Then 295 kept day pictures (21-22 Dec) through both: 546 people against 578, the
same count in 218. Seventy boxes only one of them drew, cut out and looked at
before knowing whose: 36 of the new one's 43 were real people in the room (4 of
the 7 others the reflections in 141-C Cafe's glass), 14 of the old one's 27. In
the loop's own path: 64 of 71, empty / occupied right in 24 of 24, 0.22 s.

So the better finder misses fewer by day, and is four times quicker. The loop
runs it since 22 Dec, 10:30.

### Who is still missed, and the second look (22 Dec, noon)

130 day pictures of 21 Dec, 344 people counted. Four other ways of looking (a
lower bar, tiles, the mirrored picture, more contrast) proposed 58 more boxes;
by eye 38 were real people: about one in ten was missed. Of the 344 the 76 least
sure were looked at too: 4 were nobody (balloons, a chair, a reflection, a red
jacket).

| Counted beside the sure ones | brings back, of 38 | wrongly |
|---|---|---|
| faint (0.18) beside somebody sure, or very faint (0.10) where somebody sure sat minutes ago | 18 | 3 |
| the same, and sure (0.25) in the mirrored picture: what runs | 26 | 6 |
| tiles at 0.25 instead of the mirror | 27 | 8 |

Then on 327 pictures of 22 Dec, not used to choose it: 145 people as before and
14 more, 10 of them real (two of the others one helmet, which fixed_things
learns). On the 24 counted pictures: 67 of 71 (YOLOv8s 61), exact in 20, empty or
occupied right in 24. By night nothing of this: only the sure ones.

At night, 00:00 to 05:30 on 20-22 Dec, 320 pictures of the AC cameras: 14 boxes at
0.25 or more, every one a person (the CCTV room, guards). And in 34 night pictures
where YOLOv8s had counted somebody past the rooms' stricter bars, 17 were empty and
the new finder says so. So the bars set for it are read as 0.30 at most.

### A room about to be read empty (23 Dec)

Four rooms had far fewer people on 22 Dec than on any day of the four weeks before.
One was the finder's fault: at 141 Room 21's right-hand desk somebody sat from 10:16
to at least 15:34, from behind and dark on dark, and the room was read empty most of
the day (known since the 22nd; no way of reading tried sees them, and YOLOv8s, read
larger, calls the empty chair there a person too: the camera needs another angle).
141 MR 01 was empty in every one of 24 pictures. The other two keep no pictures.

So the AC rooms' kept day pictures of 21-22 Dec in which the finder saw nobody at all
were given to YOLOv8s as well, and every box looked at: 216 to choose the bar, then
120 others.

| YOLOv8s's own certainty | boxes | people | nobody |
|---|---|---|---|
| 0.55 and over: what runs, by day, in a room read empty | 8 | 6 | 2 (one bag, twice) |
| 0.30 to 0.55 | 9 | 2, perhaps 4 | chairs, a chair behind glass, balloons |

One reading in fifty of "nobody here" was wrong, and is put right now
(`people_finder.ALONE`). At night it is not asked: there it takes chairs for people.
In use, 23 Dec, 10:00 to 10:35: five looks at 141's offices that rest on boxes written as 0.30 alone (this one's, or the
finder's own faintest: the notes do not say which) were looked up in the recordings, and all five were somebody sitting.

### One person alone in a room (20-22 Dec, judged on 23 Dec)

The reading that hides waste if it is wrong: a room "in use" by one box alone. 924 such looks (08:30 to 23:30, 48 AC
cameras) had their picture kept in the same pass, at 263 places. One picture of each of the 96 commonest places, 699 of
the looks: 91 were somebody there. The other five places, 23 looks, 3 of 100: a corridor and a wooden post behind AutoOS'
glass (zoned since), a dark empty desk in infrared (141 Room 7; `drop_alone` has it now), chairs behind the First Floor
Lobby's glass at night (the same), somebody outside the Learning Center's glass door (no zone: whoever sits at that end
of its table stands in the same place of the picture). The 167 rarer places, 225 looks, were not looked at.
One of the faint ones written as 0.30 was right 30 times: somebody from behind in 141 Room 7.
The Board Room's garden was found the same morning: 11 looks in two weeks, 8 with nobody in the room; zoned.

## ACs on or off -- 22 Dec 2026

35 readings of 21 Dec 09:00 to 22 Dec 10:45, over the 49 units a camera read in
that time: every one read "on" (15) and 20 read "off", each unit cut out and
judged by eye before the machine's word was opened. The same in 34. The other,
141 Room 20's near split at 00:59, was the eye's mistake: a bright plate on the
unit that shines in infrared alike with the unit on and off (155 pictures over
three nights; the display's own box stayed dark in all of them). So no reading
was found wrong. Five of the "off" were too dark or small for the eye to be sure.

It says nothing of the units no camera reads (about 85 of 134), nor of the hours
a unit is unread: at dusk, in infrared without a night calibration, in glare.

## Who is at the gate -- 22 Dec 2026, afternoon

The gates kept 59,600 faces since 3 December. Sorted with no names first (gate_groups.py: faces
of one person fall together) they are 280 people often there: 217 plainly on the list by the
average of all their faces against the directory photos, 49 plainly nobody on it (guards,
visitors, riders), 14 unsure and used for nothing; 60 more are known from a few faces. Where the
attendance machines had named faces of the same group by people's own OUT punches, it was the same
person in 150 groups of 150.

On 1,269 faces the machines named between 17 Nov and 2 Dec, with references learnt from 3 to 22
December alone:

| A person is known by | named | right |
| --- | --- | --- |
| the directory photo | 65.9% | 99.3% |
| and their last six gate faces (until today) | 90.5% | 99.2% |
| and the middle of their own group | 96.3% | 99.3% |

The eye was wrong here, not the machine: of 40 people newly named on a day, looked at beside
their photo, several seemed somebody else -- long hair where the photo has short, white where it
is black. The machines' punches say they are who the group says.

Found by it: two people's references held a stranger's face, and that stranger went in and out
under their names on 16 days and on 9. Gone. And 3 to 5 December had no gate names left at all (a
day's names went with its pictures after two weeks): back, 161, 158 and 36 people. People named at
the gates on 21 December: 127 before, 141 now; 17 December 132 and 146.

## Names of desks -- 22 Dec 2026

Afternoon, with those references: 75 proven, 21 backed, 8 against, 31 like nobody, 35 with hardly
a face; 12 held in all. 2,026 wrong names on purpose: none proven, 0.6% backed. A name is held only
where the faces are somebody's in particular: "not like the person named" alone would have held 2
to 4% of right names at desks with 5 to 10 faces. A desk named by its faces' average (0.45 by 0.10):
42 of the known desks, all 42 right (37 before); the desk of the day 216 named, 211 the desk's owner
(198 and 194 before; the others may well have sat there).

14:00, after the desks were judged day by day as well: 84 proven of 171, 21 backed, 7 against, 26
like nobody, 33 with hardly a face, 9 held. Ten desks got a name, five of them from the wrong
desk: people whose face was at another desk on 4 of 5, 7 of 7, 11 of 11 days and never at the one
that bore their name.

Noon: desks with few faces are judged on their older days too: 68 proven, 27
backed, 9 against (held), 32 like nobody, 34 with hardly a face. The morning:

name_check.py, 170 named desks, their faces of 14 days against everybody's
photo: 61 proven, 25 backed, 7 against (held), 26 with faces like nobody, 51
with hardly a face. Of 6,759 wrong names given on purpose none came out proven,
0.5% backed, 48% against. By that, about 11 of the 170 were wrong names among
those that can be judged at all; the 77 others are not known either way.

## 141's gate, why it had more out than in -- 22-23 Dec 2026, night

At the end of 22 December 141's gate said 72 more out than in; the rooms' cameras said the building was as
it had been at midnight. Its turnstile was read again on recordings, every crossing by eye.

* Missed: people who stop at the bar with their card, or stand behind the guard. They were out of sight for
  longer than a track is kept (2 s), and were somebody new when they went on, first seen past the line. In the
  morning 3 of 27 who came in. `gate_count.Counter._again` remembers one lost at the bar for 8 s there.
* Counted twice: whoever comes round the end of the low wall and over the turnstile's own line in the same
  step (2 of 470). Once now (`ONCE`).

| | was | now | by eye |
|---|---|---|---|
| eight recordings it was made on (2 h 25 min) | 92 in, 110 out | 104 in, 110 out | 12 in and 2 out missed, 1 out twice |
| 22 Dec 14:55, never seen by it | 27 / 22 | 27 / 22 | 27 / 22 |
| 22 Dec 12:15, never seen by it | 20 / 13 | 21 / 11 | 21 / 11 (79 of 83 with the first) |

What is wrong still, all in the 12:15 one: a woman in a shawl close under the camera, going round the wall
and back (the finder is half sure of her); and one who came out and went round the wall 12 seconds later was
an OUT and an IN, not a walk between the buildings. Tried and left out: carrying a person on by the finder's
faint boxes (0.25-0.40): one more OUT, one true IN less. 140-H's two recordings: the same as before.

### The rooms' newer finder at the gates: tried, and left (23 Dec 2026, night)

YOLO26m at 480 px in place of YOLOv8 small, the same counter behind it, on 14 recordings of both gates (18 and 22 December,
day, evening, night). At 140-H's gate the two say the same, crossing for crossing. At 141's, of 295 crossings, the
places where they differ by more than the second it is written down, looked at by eye:

| | |
|---|---|
| right, and only the new one had them | 5 (two running through, one at the wall, two who came in by the turnstile) |
| right, and only the old one had them | 4 (two in by the turnstile, two out of it) |
| said by the new one, and nobody went | 3 OUT |
| said by the new one, not settled by the pictures | 1 IN, 1 OUT |

No nearer, and 60 to 85 ms a look for 57. The old finder at a softer bar (0.30, 0.35) finds none of the runners and loses
one at the turnstile: `gate_count.CONF` stays 0.40. What is still missed is people hidden behind another at the turnstile:
a camera's place, not a network's.

## One person counted twice, and the faint ones on a full day -- 23 Dec 2026, night

From the seat notes of 21 and 22 December and the pictures kept beside them.

* A box wholly inside a larger one (95% of it): 159 left as two people on the 22nd (1,065 on the 21st, before
  there was a rule at all). All 126 that had their
  picture were looked at: a head, an arm or a back in the box of the same person with the chair; five or six
  were somebody else with no other box. So any such box is one person now (`room_loop.twice`), 1% of a day's
  count fewer. The 24 pictures counted by hand: 67 of 71 as before, nobody lost.
* The second look (`people_finder.faint`), on 22 December from noon, with what is written down as 0.30: 48 drawn
  at random, 30 of them people (62%; docs above: 26 of 32 when it was made). The rest: coats on chairs, chairs,
  one person twice. It stays: it adds about 5% of the people there are and 3% that are not, and never makes an
  empty room occupied. The finder's own score, the mirror, and whether somebody sure sat there before tell the
  two apart no better than chance.
* Which of the two boxes is kept makes no difference to the desks: of 2,378 pairs beside desks, 861 stand at the
  same one, 400 only the larger at any, 255 only the smaller, and where they differ it is even. The surer stays.
* Tried and left out: a place that has not changed since the picture before is a thing. Among the faint it is
  (18 of 19 under 0.15), but that is one in twenty; among the sure ones it is a person as often as not (somebody
  still, half behind a screen). Of the boxes over 0.30, still things are 3 in 1,000.

## At the desk or not -- 22 Dec 2026, judged on 23 Dec, night

57 looks at 39 of the named desks, on the 12 cameras that also see an AC (their frames are kept every ten
minutes, so the very picture the desk was read from is there). Only the desk's place was ringed. By eye before
the machine's word was opened: 53 sure, 51 of them the same; 4 not sure and left out of the figure.

* "Sat at", 24 of the 53: all right. "Empty", 29: 27 right.
* The two missed: somebody behind a tall chair, only a head and an arm to be seen, and somebody in black before
  a dark desk. So 24 of the 26 who sat were seen: hours at a desk come out rather short than long.
* The four not sure, looked at again with the machine's boxes drawn (so no longer blind): its word fits all four.
* It says nothing of the desks on cameras without an AC, nor of whose desk it is (the names, above).
* On 24 Nov the same was about 80%, of 36. The people finder, one desk a person, and codes kept by place
  came since.
* Looked for, one chair under two codes: over 12 days, 40 pairs of codes lie on each other in the picture, and
  every pair used often enough to tell is sat at by two people at once at times. So none was found. Eight pairs
  with a named desk among them are taken together less often than two far desks of the same camera: there the
  sitter may now and then be given to the chair behind. Not measured further.

### The page's own line, and why its hours were too short

The 51 of 53 above is the camera's word at that moment (progress/desks_activity). The page's hours come from
another road: the seat notes, pass by pass (`progress_data.timeline`). Put to the same looks, that line had 47 of 52
right -- but the strips between two looks, taken where it said somebody had left for one or two passes, were bad:

| by eye (blind)                           | before              | now                 |
|------------------------------------------|---------------------|---------------------|
| 52 looks at random: sat, empty           | 22 of 26, 25 of 26  | 23 of 26, 25 of 26  |
| 42 looks inside gaps of two: sat, empty  | 3 of 19, 23 of 23   | 12 of 19, 23 of 23  |
| 32 looks inside gaps of one: sat, empty  | 0 of 13, 19 of 19   | 3 of 13, 19 of 19   |

* Why: the line leans on one pass touching the next (`JOINED`, two minutes). In November they did. Since 7 December
  the loop needs three or four minutes between two, so nearly every look stood alone: a missed one was not filled, a
  right one scored under 0.60 was let go as somebody passing, a break was never counted (3.6 a day in November, under one in
  December), and the minutes between two passes were nobody's. Now a pass stands from the end of the one before it,
  up to ten minutes (`BETWEEN`); further apart, the loop had stopped, and nothing is said.
* Hours at a named desk, 15 to 22 Dec: 2.6-3.5 a day before, 4.0-4.9 now (November, with the passes touching: 3.7-4.5).
  Breaks 3.0-3.6 a day (November 3.3-3.9). Share of the watched time at the desk: 43-56% before, 49-61% now.
* The gaps were what the rules were fitted to. So 60 other looks, on desks' days not used before, where the old line and the
  new one differ, mixed and judged blind: of 40 now "at the desk", 33 were, 2 were not, 5 could not be told. Of 20 now
  "away" that were not, 10 were empty and 9 were sat at: there it errs as often as not, but it is 41 looks in two days
  against 455 the other way.
* What is still missed: in five of those gaps of one the camera had noted nobody near the desk though somebody sat
  there in plain view. Four were of 21 December, before the new people finder (22 Dec, 10:30); put to the same
  pictures it finds all four, one a little off the desk's point. The fifth, a man leaning on his hand, it misses too.
* The seat notes are kept two weeks, so days before 9 December stay as they were kept: about a third too short from
  7 December, less from 27 November.

### People at no desk

48 people whom the camera found in full view and no desk was given, by eye: 30 were at a desk, 14 were not, 4 unclear.
A person is given to a desk by the foot of their box, and that edge moves with what hides it. `settle.py` gives them to
a free desk whose own sitters that day had a box like theirs with the head at the same place: 19 of the 30, none of the
14. It is 215 to 392 notes of 16-19,000 a day, 4% more hours at the named desks. (Fitted to these 48; the blind 60 above
include what it adds.)

### What they do at the desk -- 23 Dec, night: not read any more

80 of the week's hourly desk pictures, mixed and judged blind, then put beside what the loop had read of the very same
moment:

| the loop had read | pictures | right          | what the others were                                 |
|-------------------|----------|----------------|------------------------------------------------------|
| "phone"           | 32       | 8, 3 more maybe | a phone lying on the desk, a hand at the chin        |
| "talking"         | 24       | 9, 6 more maybe | somebody walking past, or working at the next desk   |
| "computer"        | 12       | -              | says the camera sees a screen, not that it is in use |
| "desk"            | 12       | -              | one of them was on a call, the phone at the ear      |

* So the cards gave people 11% of their desk time "on the phone" (the middle one) and 41% to one in ten; a person's
  "talking" on odd days had next to nothing to do with the same person's on even days (0.19, where time at the desk has
  0.79 and first seen 0.86). It was a fifth of the score, and a "weak point". It is out of both
  (`progress_data.AT_DESK_READ`).
* YOLO26m over 900 pictures taken at random: a phone in the sitter's box in 35, and in a hand in 13 to 15 of those. With
  the ones it misses (it found 6 of 11), a phone is in a hand in 2 to 4 of 100 looks at a desk. At a dozen looks a day
  that is a look every other day or so: nothing to say of one person from it.
* Each pass is spared a close look at every third sitter and a pose network (YOLOv8 on the processor).

## Every camera at once, at night -- 23 Dec 2026, 04:50

`check_room.py --all`: 200 of 200 cameras answered, 9 boxes drawn. By eye 8 were people (guards in the street and at the
gates, two of them in two cameras each, and somebody walking through 141's first floor lobby) and one a leg of the pool
table, zoned since. Whom no camera drew was not looked for.

## Faint and alone at night -- 23 Dec 2026, 05:30

The boxes of 22 and 23 December (21:00 to 07:30) under 0.45, in a room where nobody surer was seen for half an hour
before or after: 78 looked for on the recorders' recordings, 70 found. By eye 9 were people and 61 were not (chairs in the
dark, a water bottle, a pool table's leg, plants, a spoilt picture, a camera's own clock). Eight of the nine people scored
0.38 to 0.93 within the same minute; none of the 61 passed 0.26 again.

* So at night a faint box alone in a room is nobody until somebody has been plainly seen there (0.45) within the last
  half hour (`room_loop.drop_alone`). Between 03:00 and 07:30 that was 84 of the 276 times an indoor room read "in use".
  From 20:00 to 05:30 it takes away 116 of 1,825.
* What it costs: a guard sitting half out of the picture at 140-H's machine, 4 looks of 90; the one who worked all night
  in 141 Room 22, 3 of 57. A room is called empty only after more misses than that.
* By day such boxes are as often people as things: of 33 looked at the same way (09:00-18:30, 50 in 9 hours of 8,971
  boxes) about half were somebody, dark behind glass or half hidden. So nothing changes by day.
* A box of 0.45 or more alone at night: 38 looked at, nearly all of those over 0.55 somebody walking through; of the
  seven between 0.45 and 0.55 one was a person. The bar stays at 0.45 all the same: at 0.55 the one who worked all night
  in 141 Room 22 would have been lost 7 times, not 3.
* The recorders refuse a second reader of their recordings while the night's replay runs ("453 Not Enough Bandwidth"):
  do such a look by day, or after the replay.

## ACs, every unit -- 22 Dec 2026, judged on 23 Dec, night

57 pictures: every calibrated unit's "on" and "off" of the day, as far as it had both. None wrong; 8 units ran.
