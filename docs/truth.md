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

So the better finder misses fewer by day, takes a third of the chairs for people
at night, and is four times quicker. The loop runs it since 22 Dec, 10:30.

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

## Names of desks -- 22 Dec 2026

name_check.py, 170 named desks, their faces of 14 days against everybody's
photo: 61 proven, 25 backed, 7 against (held), 26 with faces like nobody, 51
with hardly a face. Of 6,759 wrong names given on purpose none came out proven,
0.5% backed, 48% against. By that, about 11 of the 170 were wrong names among
those that can be judged at all; the 77 others are not known either way.
