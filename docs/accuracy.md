# Accuracy: the page against the cameras

Written by `python accuracy.py` from 90 field audits, 17 Nov to 03 Dec 2026 (about one every two hours, day and night). Each audit looked at every room's cameras afresh and set what it saw beside what the page said.

| Rooms | Part of day | Looks | Agreed | Missed a person | Person not there | Agreement |
|---|---|---|---|---|---|---|
| offices | 09:00-21:00 | 2178 | 2101 | 4 | 73 | **96.5%** |
| offices | 21:00-09:00 | 2086 | 2049 | 2 | 35 | **98.2%** |
| other places | 09:00-21:00 | 3049 | 2912 | 17 | 120 | **95.5%** |
| other places | 21:00-09:00 | 2936 | 2840 | 6 | 90 | **96.7%** |
| all | all | 10249 | 9902 | 29 | 318 | **96.6%** |

*Agreed*: the same answer (MATCH), or the loop changing the room while we looked (FOLLOWING), somebody passing between two looks (PASSING), both saying people with a different count (DRIFT: occupancy is yes or no), or a score too faint for either to count (FAINT). *Missed a person* / *person not there*: MISSED / GHOST -- counted as errors here although most are the page a pass (a few minutes) behind somebody arriving or leaving, so the true error is lower. Not judged: 101 looks with no camera answering, never counted as right or wrong.

## Rooms that disagree most

| Room | Looks | Disagreed | Share |
|---|---|---|---|
| 140-H Lobby Area | 80 | 8 | 10% |
| 141 Lobby (ground floor) | 90 | 8 | 9% |
| 141-D MR01 (2nd floor) | 90 | 8 | 9% |
| Attendance Machine H | 90 | 8 | 9% |
| P1 Parking | 90 | 8 | 9% |
| Pantry | 90 | 8 | 9% |
| 140-H Reception | 90 | 7 | 8% |
| Cafe Stairs | 90 | 7 | 8% |

Each is looked at in the night rounds (docs/night_log.md): an object read as a person gets an ignore box where nobody sits; a seat people use never does.

## What these numbers are not

- The audit's fresh look uses the same detector as the page, so a person the detector cannot see at all (behind a pillar, under a desk) is missed by both and counted as agreement.
- AC on/off is not in this table: a unit is read only after it is calibrated against frames checked by eye, and each calibration is replayed over every kept frame before it is used (docs/ac_camera_audit.md).
- Not yet a count by a person: the next step is a set of a few hundred pictures, people counted by hand, against the page -- precision and recall of the head count itself.
