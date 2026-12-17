# 141-C/D air conditioners: the FM team's survey (13 Nov 2026)

The FM team's room-by-room list of air conditioners, sent on WhatsApp on
13 Nov 2026 and sent again by Shamroze on 17 Dec. For each room it gives
the brand, the size in tons, and whether the unit works. No person's name or
number is kept here.

The "Camera room" column is the room's name in rooms.yaml:

* **blank:** no camera sees the room yet. Its units are in `unwatched_units`,
  so they count on the bill, but they are never read.
* **?:** not matched to a camera room yet (see "Open" at the end).

The units of a camera room are in that room's `ac_tons`. A unit that no
camera sees is in ac_units.yaml as `unseen_units`. Such a room's "off" is
"unknown", never a guess.

## 141-C, ground floor (14 units, 21 t)

| Room | Units | Camera room |
|---|---|---|
| Cafe | 6 Haier 2 t | 141-C Cafe |
| Mosque | Kenwood 1.5 t | |
| MMD | Dawlance 1.5 t | 141 IT Sub Store (filed as "IT Store" on 13 Nov) |
| Ladies prayer area | Kenwood 1 t | |
| Reception | Haier 1 t | |
| Meeting room | TCL 1 t | 141 Reception Meeting Room |
| Meeting room (the second) | TCL 1 t | |
| Assembly area meeting room 1 | Haier 1 t | 141 Assembly Meeting Room |
| Assembly area meeting room 2 | Haier 1 t | |

## 141-D, ground floor (28 units working, 31.5 t)

| Room | Units | Camera room |
|---|---|---|
| R1 Admin | Haier 1 t (on); Daikin 2 t, "working off" (not counted) | 141 Admin Room |
| R2 Security | Haier 1 t | |
| Admin UPS | Haier 1 t | |
| Procurement | Haier 1 t | |
| R3 IT | 2 Kenwood 1 t, TCL 1 t | 141 Room 3 (ground floor) |
| R4 | 2 Kenwood 1 t | |
| R5 | 2 TCL 1 t | 141 Room 5 (ground floor) |
| R6 | 2 Kenwood 1 t, 2 TCL 1 t | 141 Room 6 (ground floor) |
| R7 | Kenwood 1 t, Haier 1 t | 141 Room 7 (ground floor) |
| R8 | 2 Kenwood 1 t | 141 Room 8 (ground floor) |
| R9 | TCL 1.5 t | |
| R10 | TCL 1 t | |
| R11 | TCL 1.5 t, Haier 1.5 t, 2 Kenwood 1.5 t, TCL 1 t | 141 Room 11 (ground floor) |
| Waiting area | TCL 1 t | |
| Tree room | Kenwood 2 t | |

## 141-C, first floor (2 units, 2 t)

| Room | Units | Camera room |
|---|---|---|
| R3 | Haier 1 t, TCL 1 t | 141-C Room 3 (1st floor) |

## 141-D, first floor (29 units, 34 t)

| Room | Units | Camera room |
|---|---|---|
| R12 | 3 Haier 1 t | ? |
| R13 | 2 Haier 1 t | ? |
| R14 | 2 Haier 1 t | ? |
| R15 | Kenwood 1 t | 141 Data Centre (Shamroze 13 Nov: Rooms 15 and 16) |
| R16 | Midea 2 t, Kenwood 2 t | 141 Data Centre |
| R17 | 2 TCL 1.5 t, Haier 1.5 t | ? |
| R18 | 2 TCL 1.5 t | ? |
| MR | Kenwood 1 t | ? |
| R19 | 4 Haier 1 t, Midea 1.5 t | 141 Finance Room (Shamroze 13 Nov: Room 19) |
| R20 | 2 Haier 1 t | 141 Room 20 (1st floor) |
| MR1 | Haier 1 t | 141 MR 01 (1st floor) |
| MR2 | Haier 1 t | 141 MR 02 (1st floor) |
| R21 | 4 Haier 1 t | 141 Room 21 (1st floor): one in camera (ch 23), three in none |

All four sections add up to 73 working units and 88.5 t. The Daikin in R1
is the 74th, but it is off and not counted.

The survey does not cover:

* the second floor (Rooms 22–32, MR01/MR02 on the 2nd floor, Learning Center);
* the First Aid Room, unless it is one of the R rooms still open;
* the five Squat Wolf rooms.

Those rooms keep what rooms.yaml says.

## Open

On 17 Dec, two matches were found in rooms.yaml's own notes of Shamroze's
words from 13 Nov:

* R19 = 141 Finance Room. It now has 5 units, 2 in camera and 1 read.
* R15 + R16 = 141 Data Centre. It now has 3 units.

R12, R13, R14, R17, R18 (HR, by the same note) and MR are still not matched.
The candidates are the five Squat Wolf rooms (cd_nvr3 ch 4–8) and the First
Aid Room. Shamroze has the numbered sheet, `frames/share/r_numbers_141D_1F.jpg`
(local), to answer on.

Until he answers, these units are not in `unwatched_units`. A room listed
there and in `rooms` would be counted twice.
