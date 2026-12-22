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
* 24 pictures are few. Before the detector is changed: more of them, night
  pictures too (chairs in infrared), and its speed on the laptop's graphics.

## Names of desks -- 22 Dec 2026

name_check.py, 170 named desks, their faces of 14 days against everybody's
photo: 61 proven, 25 backed, 7 against (held), 26 with faces like nobody, 51
with hardly a face. Of 6,759 wrong names given on purpose none came out proven,
0.5% backed, 48% against. By that, about 11 of the 170 were wrong names among
those that can be judged at all; the 77 others are not known either way.
