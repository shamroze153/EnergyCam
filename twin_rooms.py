"""The 3D tab's rooms drawn as they are: 140-H's Reception and Board Room.

Shamroze, 30 Nov 2026, with his own FM-Twin of 141-C (its courtyard, its
reception and two meeting rooms, every asset with a code and what it cost
today): "ye hai asal 3D ... jo tumne 140H ka banaya hai mujhe exact
bilkul isi tarah ka chahiye ... nakli cheezen nahi, asli cheezen".

So each room is what its cameras show, not a box with a count in it:
* the Reception (nvr1 ch11, ch16): the big disrupt.com wall, the blue
  mosaic panel between two rust-red strips, the pale oak L-counter, the
  white sofas with their blue cushions, the rug and the low oak table, the
  orange wall with the TV and the white tower AC, the lit bookshelf, the
  white jali panel, the glass doors with their sliding operator;
* the Board Room (nvr1 ch24): the long dark table, ten orange-and-white
  chairs, the TV on the wall, two black bar pendants, the glass wall onto
  the garden, the coffee cabinet with its machine and blue tiles.

Each asset has an ID that never changes (room ID + kind + number; the FM
asset register's codes go beside them once it is sent), its watts, and
what it cost today:
* the AC from the loop's own reckoning of the room (energy_rooms.room_day,
  the cameras where they read a unit), shared over its units;
* everything else from the hours people were in the room today, as an
  estimate, and said so.

Sizes are the plan's (twin_plan.yaml: drawn from the cameras, not yet
measured) and the furniture is placed by eye from the camera pictures. No
picture leaves this laptop: what is drawn is numbers and shapes only.
"""
import json
import os

import twin_real
import let_pass

JS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "twin_rooms.js")

RECEPTION = "140-H Reception"
BOARD = "140-H Board Room"
ENTRANCE = "140-H Entrance"
LOBBY_AREA = "140-H Lobby Area"
LOBBY = "Lobby"
MARKETING = "Marketing"
ROOMS = (
    # name, plan ID, x, z (m, twin_plan.yaml), width, depth, cameras;
    # `members`: the loop's rooms an area is made of (their people summed)
    # 30 Nov night (Shamroze: "pora campus ka banana shuru kardo"): the way
    # in, as its four cameras show it -- the street and the guard booth
    # (Entry Area, ch1), the gate in the boundary wall with its tripod
    # turnstile (Entry H, ch5), the passage along the white lockers with the
    # attendance machine (Attendance Machine H, ch17), the courtyard -- lawn,
    # the diamond stone path, the planters -- to the Reception's glass
    # (140-H After Entrance, ch14).
    {"name": ENTRANCE, "id": "140H-GF-EN", "x": 21.1, "z": -4.2, "w": 12.6,
     "d": 7.0, "cams": ["nvr1 ch1", "nvr1 ch5", "nvr1 ch17", "nvr1 ch14"],
     "kind": "entrance", "members": ["140-H Entry Area", "Entry H",
                                     "Attendance Machine H",
                                     "140-H After Entrance"]},
    # 5 Dec night, Shamroze: "Reception ka glass front garden ki taraf hy" --
    # and both its cameras see the lawn and the diamond path through the glass
    # (ch16 from the jali end with the glass on its left, so the lounge end is
    # toward the Entrance and the jali end's door leads to the Board Room)
    {"name": RECEPTION, "id": "140H-GF-13", "x": 9.7, "z": -2.2, "w": 11.1,
     "d": 5.0, "cams": ["nvr1 ch11", "nvr1 ch16"], "kind": "reception",
     "opens": "+z"},
    {"name": BOARD, "id": "140H-GF-14", "x": 3.1, "z": -2.7, "w": 6.4,
     "d": 5.6, "cams": ["nvr1 ch24"], "kind": "boardroom"},
    # 30 Nov night: past the Reception's stair end -- the Lobby Area (xvr3
    # ch4: glossy white tiles, two blue armchairs, the glass planter table,
    # the double-hexagon pendant, the opening onto the inner courtyard) and
    # the Lobby (dvr2 ch12: dark grey tiles, the wooden door, a glass side)
    {"name": LOBBY_AREA, "id": "140H-GF-16", "x": 24.0, "z": 10.8, "w": 4.3,
     "d": 5.0, "cams": ["xvr3 ch4"], "kind": "lobbyarea"},
    {"name": LOBBY, "id": "140H-GF-17", "x": 8.7, "z": 21.0, "w": 3.2,
     "d": 3.2, "cams": ["dvr2 ch12"], "kind": "lobby"},
    # dvr2 ch3 + ch13: the open office -- white bench desks in rows, black
    # high-back chairs, two screens a desk, grey roller blinds on the
    # windows, three split ACs, the glass whiteboard, the frosted far wall
    # 5 Dec evening, Shamroze's walk of the ground floor (his words, the
    # order kept): in by the turnstile, the Reception in the middle, the
    # Board Room beside it; then into the lobby (the courtyard, below). On
    # its right: AutoOS first, the kiosk, then Creative; past Creative the
    # Admin room with the UPS room inside it, then the washroom; then the
    # middle, where the TV is: a small meeting room and the IT Head's room
    # beside it. The lane to the left-most: Room 10 (his videos: Wellows,
    # its green pinboard), the HR room, the very big room (Marketing's
    # rows of desks) and, at the corner of that line, the Advisor's room;
    # the GCR right-most, by the stairs. "opens": the side the room's glass
    # front faces (twin_rooms.js local), when not the front.
    # 5 Dec, later: he laid every room out himself on the drag-and-drop page
    # (the "140-H floor layout" artifact, saved per floor) -- the rects below
    # are his, ground, first and cafe floor (his second save, 15:59-16:03);
    # the washroom, which he put at the Admin room's back, stands just behind
    # the building's back wall, entered through it. 5 Dec night, from his
    # walk-through videos (the courtyard's glass offices round it, the
    # first floor's poufs on the void's edge): AutoOS, Creative and the IT
    # Head's room open onto the courtyard, the poufs ledge onto the void.
    # 9 Dec: he laid all four floors out again on the rebuilt layout page
    # (drawn from that day's 3D); every rect and door side here is his.
    {"name": MARKETING, "id": "140H-GF-27", "x": 0.2, "z": 37.3, "w": 15.7,
     "d": 4.0, "cams": ["dvr2 ch3", "dvr2 ch13"], "kind": "openoffice",
     "style": {"layout": "rows", "acs": 3}},
    # 1 Dec night: the other offices of the ground floor, each from its own
    # camera's picture (field audit 30 Nov 19:17)
    {"name": "Admin Room", "id": "140H-GF-30", "x": 27.9, "z": 33.5,
     "w": 3.8, "d": 4.3, "cams": ["dvr2 ch9"], "kind": "admin"},
    {"name": "AutoOS", "id": "140H-GF-28", "x": 28.3, "z": 21.8, "w": 5.5,
     "d": 4.4, "cams": ["dvr2 ch10", "dvr2 ch14"], "kind": "openoffice",
     "opens": "-x",
     # 5 Dec: its own layout, from ch10 / ch14 (twin_rooms.js autoOS)
     "style": {"layout": "autoos", "acs": 2}},
    {"name": "Creative Room", "id": "140H-GF-29", "x": 28.2, "z": 26.4,
     "w": 5.6, "d": 7.0, "cams": ["dvr2 ch4"], "kind": "openoffice",
     "opens": "-x",
     "style": {"layout": "window", "acs": 2, "accent": ["#1f6b3a"]}},
    {"name": "Wellows", "id": "140H-GF-23", "x": 0.2, "z": 23.3, "w": 5.4,
     "d": 9.6, "cams": ["dvr2 ch15", "dvr2 ch16"], "kind": "openoffice",
     "opens": "+x",
     # 5 Dec: its own layout, from ch15 / ch16 (twin_rooms.js wellowsDress)
     "style": {"layout": "wellows", "acs": 2}},
    {"name": "IT Head Room", "id": "140H-GF-26", "x": 10.9, "z": 30.5,
     "w": 5.1, "d": 3.3, "cams": ["dvr2 ch11"], "kind": "openoffice",
     "opens": "+x",
     "style": {"layout": "meeting", "acs": 1}},
    {"name": "HR Room", "id": "140H-GF-18", "x": 0.2, "z": 33.0, "w": 5.4,
     "d": 4.1, "cams": ["dvr2 ch2"], "kind": "openoffice", "opens": "+x",
     "style": {"layout": "perimeter", "acs": 1, "accent": ["#c9b48a"]}},
    # 5 Dec, Shamroze: Cyber Security and Old Finance are on the FIRST floor
    # (rooms.yaml's notes said so since 10 Nov): before the Data Centre a
    # small meeting pod, then Old Finance, then Cyber Security -- a line
    # back from the Data Centre along the right side, fronts to the middle.
    # Their plan IDs became first-floor ones (140H-1F-09, -10); 140H-GF-21
    # and 140H-GF-24 are retired, never to be given again.
    {"name": "Meeting Pod", "id": "140H-1F-91", "x": 30.5, "z": 20.7,
     "w": 3.3, "d": 2.4, "level": 1, "opens": "-x", "cams": [],
     "kind": "openoffice", "style": {"layout": "meeting", "acs": 1}},
    {"name": "Old Finance Room", "id": "140H-1F-09", "x": 27.6, "z": 31.5,
     "w": 6.3, "d": 6.5, "level": 1, "opens": "-x", "cams": ["xvr3 ch7"],
     "kind": "openoffice", "style": {"layout": "perimeter", "acs": 1}},
    {"name": "Cyber Security Room", "id": "140H-1F-10", "x": 27.9, "z": 15.7,
     "w": 6.0, "d": 4.6, "level": 1, "opens": "-x", "cams": ["xvr3 ch2"],
     "kind": "openoffice",
     "style": {"layout": "perimeter", "acs": 1, "floor": "green",
               "accent": ["#d9a95b"]}},
    # the places of his walk no camera reads (IDs in the 90s, beside the
    # Advisor's and the GCR's): the small meeting room where the TV is, the
    # washroom by the Admin room, the lane to the left-most rooms and the
    # passage behind the offices
    {"name": "Small Meeting Room", "id": "140H-GF-94", "x": 11.9, "z": 26.6,
     "w": 3.8, "d": 3.8, "cams": [], "kind": "openoffice",
     "style": {"layout": "meeting", "acs": 1}},
    {"name": "Washroom", "id": "140H-GF-93", "x": 26.9, "z": 37.7, "w": 6.8,
     "d": 3.7, "cams": [], "kind": "washroom"},
    {"name": "Left Lane", "id": "140H-GF-95", "x": 5.8, "z": 23.3, "w": 1.2,
     "d": 13.9, "cams": [], "kind": "lane"},
    # 10 Dec: his 9 Dec rect ran on to the building's right wall, through
    # the Admin Room and the UPS Room (a corridor drawn through two rooms);
    # it now ends at the Admin Room's wall (x 27.9)
    {"name": "Back Passage", "id": "140H-GF-96", "x": 7.2, "z": 35.5,
     "w": 20.7, "d": 1.4, "cams": [], "kind": "lane"},
    # 1 Dec night: the other floors, each stacked at its own level (-1 the
    # basement, 1 the first floor, 2 the cafe floor) -- the basement's grey
    # concrete, bench desks with planters on their dividers, black bar
    # pendants, the brick wall and red poufs (nvr4 ch21, ch24); the
    # first floor's big white tables (xvr3 ch3, ch11); the Prompt Cafe's
    # oak tables, orange and blue shell chairs, track spots and stone wall
    # (nvr4 ch14); the Mosque's prayer lines, green jali and red niche (ch6)
    # 15 Dec (Shamroze: the architect's plan, "plan jaisa, 3 room"): the
    # basement is three rooms side by side, all 21'8" (6.6 m) deep -- 386,
    # 204 and 362 sq ft -- with a 7 ft corridor along their back and the
    # stair beside the corridor's east end (twin_scans/plans_2026-12-15,
    # laptop only). Depths are the plan's; along x the rooms are spread over
    # the 3D's own width from the west wall (the fire-exit window) to the
    # stair, as the ground floor above them is drawn wider than the plan.
    # Which camera room is which of the three is a guess: the meeting room
    # the small one, its glass door into the open office as in photos 16-20.
    {"name": "Basement", "id": "140H-B-02", "x": 15.65, "z": 31.1, "w": 9.95,
     "d": 6.55, "level": -1, "cams": ["nvr4 ch21", "nvr4 ch23", "nvr4 ch24",
                                      "nvr4 ch25"], "kind": "openoffice",
     # the admin sheet's 51 basement seats (seating.yaml): 24 here, 27 in DL
     "style": {"layout": "rows", "acs": 3, "walls": "concrete",
               "pendants": True, "plants": True,
               "seats": 24, "door": [3.3, 4.3],
               "sides": {"back": "door", "front": "open", "left": "open",
                         "right": "open"}}},
    {"name": "DL Department", "id": "140H-B-03", "x": 0.5, "z": 31.1,
     "w": 9.75, "d": 6.55, "level": -1, "cams": ["dvr2 ch1"],
     "kind": "openoffice", "style": {"layout": "rows", "acs": 2,
                                     "accent": ["#2f7d4a", "#b08a5a"],
                                     "seats": 27, "door": [7.4, 8.4],
                                     "sides": {"back": "door", "front": "open",
                                               "right": "open"}}},
    {"name": "Basement Meeting Room", "id": "140H-B-04", "x": 10.4,
     "z": 31.1, "w": 5.1, "d": 6.55, "level": -1, "cams": ["nvr4 ch22"],
     "kind": "openoffice", "style": {"layout": "meeting", "acs": 1,
                                     "walls": "concrete",
                                     # 5 Dec video: curtain, bamboo, flip chart
                                     "plantwall": True,
                                     "sides": {"front": "open", "right": "door"},
                                     "door": [4.6, 5.5]}},
    {"name": "Room 17", "id": "140H-1F-06", "x": 0.1, "z": 27.1, "w": 5.5,
     "d": 14.3,   # 15 Dec: the plan's 14'4" deep (was 18.2)
     "level": 1, "cams": ["xvr3 ch3", "xvr3 ch5", "xvr3 ch8"],
     # 5 Dec: its own layout, from ch3 / ch5 (twin_rooms.js labsRoom)
     "kind": "openoffice", "style": {"layout": "labs", "acs": 3}},
    {"name": "Room 18", "id": "140H-1F-08", "x": 5.7, "z": 36.1,
     "w": 11.9, "d": 5.2, "level": 1, "cams": ["xvr3 ch11", "xvr3 ch13"],
     "kind": "openoffice", "style": {"layout": "rows", "acs": 3,
                                     "accent": ["#e0b020"]}},
    {"name": "Prompt Cafe", "id": "140H-CF-06", "x": 0.4, "z": 33.0,
     "w": 18.9, "d": 8.0, "level": 2, "cams": ["nvr4 ch13", "nvr4 ch14",
                                              "nvr4 ch15", "nvr4 ch20"],
     "kind": "cafe"},
    {"name": "Mosque", "id": "140H-CF-12", "x": 26.5, "z": 34.0, "w": 7.3,
     "d": 7.5, "level": 2, "cams": ["nvr4 ch6"], "kind": "mosque"},
    # 1 Dec 02:30: the rest, from that night's frames -- the Pantry's grey
    # cabinets and black counter (nvr4 ch16-18), the Gaming Area's pool and
    # foosball tables and floor cushions (nvr4 ch2/8/12), the Commons' timber
    # tables and benches by the glass rail (nvr1 ch18/21), the Data Centre's
    # racks behind glass (dvr2 ch6), the ground floor's corridor with its
    # glass doors and water dispenser (xvr3 ch10/14), the first floor
    # lobby's brown armchairs with green bolsters on a timber floor (nvr1
    # ch22), the smoking garden and its steel stair (nvr1 ch12), the UPS
    # room's battery racks and its orange suppression ball (dvr2 ch5)
    {"name": "Pantry", "id": "140H-CF-05", "x": 19.6, "z": 38.0, "w": 5.0,
     "d": 3.0, "level": 2, "cams": ["nvr4 ch16", "nvr4 ch17", "nvr4 ch18"],
     "kind": "pantry"},
    {"name": "Gaming Area", "id": "140H-CF-09", "x": 0.2, "z": 15.8,
     "w": 19.6, "d": 11.1, "level": 2, "cams": ["nvr4 ch2", "nvr4 ch8",
                                             "nvr4 ch12"], "kind": "gaming"},
    # 5 Dec evening, Shamroze: the Reception and the Board Room are a part
    # of their own at the way in, not the building, and the Commons is on
    # top of them -- the terrace on that annex's roof (its steel stair in
    # his video), so the annex's footprint, one level up. 5 Dec night, his
    # Commons video (21-25 s, from the garden): the glass rail, the canopy
    # and its laser-cut screen face the garden -- so the terrace opens to
    # the garden (+z) and its tiled wall and bench back onto the street
    {"name": "140-H Commons", "id": "140H-1F-01", "x": 3.0, "z": -3.4,
     "w": 18.4, "d": 5.8, "level": 1, "cams": ["nvr1 ch18", "nvr1 ch21"],
     "kind": "commons", "opens": "+z"},
    # ... then the garden between the annex and the building: lawn, the
    # diamond-laid stone path, two pools in raised stone walls with plants on
    # their rims (his overview video, 9-30 s); then the building's own way
    # in -- the lobby where the sofas are -- and everything else behind it.
    # The building (every floor) stands 15.5 m further back than it was
    # drawn before (its outline [0, 15.5, 34, 26]; BUILDING in twin_rooms.js).
    {"name": "Garden", "id": "140H-GF-97", "x": 0.4, "z": 3.1, "w": 22.9,
     "d": 12.3, "cams": [], "kind": "garden"},
    {"name": "Main Lobby", "id": "140H-GF-98", "x": 6.8, "z": 16.3,
     "w": 10.2, "d": 4.5, "cams": [], "kind": "hall"},
    # 5 Dec night, his overview video (42-95 s) and the basement one (12-19
    # s): behind the lobby the courtyard -- dark timber-look planks, the
    # artificial grass with its two tree trunks, the park benches, the
    # putting green, the purple booth between AutoOS's door and Creative's,
    # the vending machine at the far end -- open through the first floor to
    # the skylight on the cafe floor (87 s: point-fixed glass on a steel grid;
    # the first floor's rounded white edges and frameless glass rail round
    # the void). It fills the gap his layout left between the middle rooms
    # and AutoOS / Creative; the void (ATRIUM in twin_rooms.js) is where the
    # first floor and the cafe floor have room for it. No camera of its own:
    # H Ground Floor Lobby's cameras (xvr3 ch10/14) look into it.
    {"name": "Courtyard", "id": "140H-GF-99", "x": 17.2, "z": 20.8,
     "w": 11.0, "d": 14.6, "cams": [], "kind": "courtyard"},
    {"name": "Atrium Glass", "id": "140H-CF-04", "x": 7.5, "z": 27.8,
     "w": 7.6, "d": 5.2, "level": 2, "cams": ["nvr4 ch9"], "kind": "skylight"},
    {"name": "Data Centre Operations", "id": "140H-1F-07", "x": 27.9,
     "z": 25.0, "w": 6.1, "d": 5.8, "level": 1, "cams": ["dvr2 ch6"],
     "kind": "datacentre"},
    {"name": "H First Floor Lobby", "id": "140H-1F-04", "x": 10.4, "z": 30.2,
     "w": 6.1, "d": 4.7, "level": 1, "cams": ["nvr1 ch22", "xvr3 ch16"],
     "kind": "lounge"},
    # 5 Dec, Shamroze's first-floor video and nvr1 ch22 (which sees it across
    # the void): the grass ledge behind a glass rail with its round poufs --
    # grey, blue, orange, yellow (rooms.yaml: "a round cushion on the glass
    # ledge"); and the orange coffee alcove at the corridor's end -- blue
    # patterned tiles, an oak shelf, the coffee machine, the built-in water
    # dispenser, a white shell chair. Which plan place holds the alcove is
    # a guess (no camera of ours shows it): First Floor Lobby, dvr2 ch7.
    # 5 Dec, his cafe-floor video: the solar plant's inverter room
    {"name": "Inverter Room", "id": "140H-CF-01", "x": 28.0, "z": 15.3,
     "w": 5.9, "d": 5.5, "level": 2, "cams": [], "kind": "inverter"},
    # 5 Dec, the same video: the stair up to the cafe floor (oak treads, the
    # landing's plaster wall, vase and window), the terracotta-pipe shoe rack,
    # the passage with the washroom doors (its wudu taps estimated), and the
    # "prompt.cafe" sign over the cafe's door. Places and sizes: the plan's.
    {"name": "Cafe Stairs", "id": "140H-CF-02", "x": 22.6, "z": 15.7,
     "w": 3.6, "d": 4.6, "level": 2, "cams": [], "kind": "cafestairs"},
    {"name": "Prompt Cafe Gate", "id": "140H-CF-03", "x": 1.3, "z": 30.0,
     "w": 4.0, "d": 2.8, "level": 2, "cams": [], "kind": "cafegate"},
    # 10 Dec (walk mode): it opens toward the terrace and the Cafe Stairs
    # (building.yaml's way Cafe Stairs -> Shoe Rack -> Mosque), not onto the
    # Inverter Room's back wall 0.2 m in front, where nobody could get in
    {"name": "Cafe Shoe Rack", "id": "140H-CF-07", "x": 29.1, "z": 21.9,
     "w": 4.9, "d": 3.4, "level": 2, "cams": [], "kind": "shoerack",
     "opens": "-x"},
    {"name": "Ablution Area", "id": "140H-CF-10", "x": 28.7, "z": 25.9,
     "w": 5.1, "d": 5.6, "level": 2, "cams": [], "kind": "ablution"},
    {"name": "H First Floor Sitting Area", "id": "140H-1F-02", "x": 12.1,
     "z": 20.2, "w": 5.6, "d": 4.0, "level": 1, "cams": ["xvr3 ch15"],
     "kind": "poufs", "opens": "+z"},
    {"name": "First Floor Lobby", "id": "140H-1F-03", "x": 17.8, "z": 36.9,
     "w": 8.5, "d": 4.3, "level": 1, "cams": ["dvr2 ch7"],
     "kind": "coffee"},
    {"name": "H Ground Floor Lobby", "id": "140H-GF-20", "x": 7.1, "z": 21.7,
     "w": 9.9, "d": 2.8, "cams": ["xvr3 ch10", "xvr3 ch14"],
     "kind": "corridor"},
    {"name": "H Smoking Area", "id": "140H-GF-12", "x": -6.1, "z": 3.7,
     "w": 6.0, "d": 11.5, "cams": ["nvr1 ch12"], "kind": "smoking"},
    {"name": "Genset Area", "id": "140H-GF-32", "x": -5.9, "z": -3.0,
     "w": 6.2, "d": 5.0, "cams": [], "kind": "genset"},
    # 5 Dec, Shamroze: two rooms of his walk-through videos that no camera
    # reads -- so not rooms of rooms.yaml, nor of twin_plan.yaml (whose
    # rooms are rooms.yaml's). The Advisor's room is the corner one at the
    # end of the HR room's line ("HR room ke saath ... uski line me kone
    # wala"), the GCR is under the H stairs ("GCR stairs ke neeche"). IDs
    # in the 90s, so the plan's own numbering never meets them.
    {"name": "Advisor Room", "id": "140H-GF-91", "x": 0.2, "z": 16.3,
     "w": 6.4, "d": 4.3, "cams": [], "kind": "advisor"},
    {"name": "GCR Room", "id": "140H-GF-92", "x": 29.2, "z": 15.7,
     "w": 4.7, "d": 3.4, "cams": [], "kind": "gcr"},
    # inside the Admin room (his walk): its door opens into Admin's left side
    # (10 Dec: 4.2 deep, not his 4.6 -- it ran 0.4 m into the Washroom)
    {"name": "UPS Room", "id": "140H-GF-31", "x": 31.8, "z": 33.5, "w": 2.0,
     "d": 4.2, "cams": ["dvr2 ch5"], "kind": "ups", "opens": "+x"},
)

# What each room holds that draws power: (key, name, count, watts each,
# basis). basis: "ac" (the loop's AC reckoning), "people" (while people
# were in), "day" (office hours, 09:00-21:00), "night" (after dark,
# 18:00-06:00), "all" (round the clock). Watts are typical ratings until
# the FM register's are sent.
ASSETS = {
    LOBBY_AREA: [
        ("LT-01", "Double-hexagon LED pendant", 1, 48, "day"),
        ("LT-02", "Downlights", 6, 12, "day"),
        ("IC-01", "Intercom panel", 1, 5, "all"),
    ],
    LOBBY: [
        ("LT-01", "Downlights", 4, 12, "day"),
    ],
    "Admin Room": [
        ("AC-01", "Split AC (1 ton)", 1, None, "ac"),
        ("MN-01", "CCTV wall monitors", 2, 40, "all"),
        ("PC-01", "Desk laptop", 1, 65, "people"),
        ("LT-01", "Downlights", 4, 12, "day"),
    ],
    "AutoOS": [
        ("AC-01", "Split AC (1 ton)", 1, None, "ac"),
        ("AC-02", "Split AC (1 ton)", 1, None, "ac"),
        # 5 Dec: eight seats in ch10 / ch14, one screen each
        ("PC-01", "Desk screens and PCs", 8, 60, "people"),
        ("LT-01", "Ceiling panel lights", 10, 18, "day"),
    ],
    "Creative Room": [
        ("AC-01", "Split AC", 1, None, "ac"),
        ("AC-02", "Split AC", 1, None, "ac"),
        ("PC-01", "Desk screens and PCs", 12, 60, "people"),
        ("LT-01", "Ceiling panel lights", 10, 18, "day"),
    ],
    "Wellows": [
        ("AC-01", "Split AC", 1, None, "ac"),
        ("AC-02", "Split AC", 1, None, "ac"),
        ("PC-01", "Desk screens and PCs", 12, 60, "people"),
        ("LT-01", "Ceiling panel lights", 10, 18, "day"),
    ],
    "IT Head Room": [
        ("AC-01", "Split AC", 1, None, "ac"),
        ("TV-01", "TV on its stand", 1, 120, "people"),
        ("PC-01", "Table monitor", 1, 40, "people"),
        ("LT-01", "Ceiling panel lights", 4, 18, "day"),
    ],
    # 5 Dec, his walk: "jahan TV laga hua hai ... chhota sa meeting room"
    "Meeting Pod": [
        ("AC-01", "Split AC", 1, None, "ac"),
        ("LT-01", "Ceiling panel lights", 2, 18, "day"),
    ],
    "Small Meeting Room": [
        ("AC-01", "Split AC", 1, None, "ac"),
        ("TV-01", "TV on its stand", 1, 120, "people"),
        ("LT-01", "Ceiling panel lights", 4, 18, "day"),
    ],
    "HR Room": [
        ("AC-01", "Split AC", 1, None, "ac"),
        ("PC-01", "Desk screens and PCs", 5, 60, "people"),
        ("PR-01", "Printer", 1, 30, "day"),
        ("LT-01", "Ceiling panel lights", 6, 18, "day"),
    ],
    "Cyber Security Room": [
        ("AC-01", "Split AC", 1, None, "ac"),
        ("PC-01", "Desk screens and PCs", 5, 60, "people"),
        ("LT-01", "Ceiling panel lights", 6, 18, "day"),
    ],
    "Old Finance Room": [
        ("AC-01", "Split AC", 1, None, "ac"),
        ("PC-01", "Desk screens and PCs", 6, 60, "people"),
        ("LT-01", "Ceiling panel lights", 6, 18, "day"),
    ],
    "Basement": [
        ("AC-01", "Split AC (2 ton)", 1, None, "ac"),
        ("AC-02", "Split AC (1 ton)", 1, None, "ac"),
        ("AC-03", "Split AC (1 ton)", 1, None, "ac"),
        ("PC-01", "Desk screens and PCs", 24, 60, "people"),
        ("LT-01", "Black bar pendants", 8, 36, "day"),
        ("WD-01", "Water dispenser", 1, 80, "all"),
    ],
    "DL Department": [
        ("AC-01", "Split AC", 1, None, "ac"),
        ("AC-02", "Split AC", 1, None, "ac"),
        ("PC-01", "Desk screens and PCs", 16, 60, "people"),
        ("LT-01", "Ceiling panel lights", 10, 18, "day"),
    ],
    "Basement Meeting Room": [
        ("AC-01", "Split AC", 1, None, "ac"),
        ("TV-01", "Wall TV", 1, 120, "people"),
        ("LT-01", "Ceiling panel lights", 4, 18, "people"),
    ],
    "Room 17": [
        ("AC-01", "Split AC", 1, None, "ac"),
        ("AC-02", "Split AC", 1, None, "ac"),
        ("AC-03", "Split AC", 1, None, "ac"),
        ("PC-01", "Desk screens and PCs", 20, 60, "people"),
        ("LT-01", "Ceiling panel lights", 16, 18, "day"),
    ],
    "Room 18": [
        ("AC-01", "Split AC", 1, None, "ac"),
        ("AC-02", "Split AC", 1, None, "ac"),
        ("AC-03", "Split AC", 1, None, "ac"),
        ("PC-01", "Desk screens and PCs", 24, 60, "people"),
        ("LT-01", "Ceiling panel lights", 16, 18, "day"),
    ],
    "Prompt Cafe": [
        ("AC-01", "General split AC (2.5 ton)", 1, None, "ac"),
        ("AC-02", "General split AC (2.5 ton)", 1, None, "ac"),
        ("AC-03", "Kenwood split AC", 1, None, "ac"),
        ("LT-01", "Track spotlights", 10, 15, "day"),
        ("TV-01", "Wall screen", 1, 150, "day"),
        ("FR-01", "Fridge and counter", 1, 150, "all"),
    ],
    "Mosque": [
        ("AC-01", "Kenwood split AC", 1, None, "ac"),
        ("AC-02", "Kenwood split AC", 1, None, "ac"),
        ("LT-01", "Ceiling lights", 8, 12, "day"),
    ],
    "Pantry": [
        ("FR-01", "Fridge", 1, 150, "all"),
        ("KT-01", "Kettle and microwave", 1, 300, "day"),
        ("LT-01", "Downlights", 4, 12, "day"),
    ],
    "Gaming Area": [
        ("LT-01", "Garden and table lights", 8, 15, "day"),
    ],
    "140-H Commons": [
        ("LT-01", "Pendant and garden lights", 8, 15, "day"),
    ],
    "Data Centre Operations": [
        ("AC-01", "Precision AC for the racks", 1, None, "ac"),
        ("SR-01", "Server racks", 4, 800, "all"),
        ("PC-01", "Operator screens and PCs", 3, 60, "people"),
    ],
    "H First Floor Lobby": [
        ("AC-01", "Split AC", 1, None, "ac"),
        ("LT-01", "Downlights", 6, 12, "day"),
    ],
    "Inverter Room": [
        # what the room itself draws, not what the array makes: inverters'
        # own use, the batteries' charge losses, the fan (typical ratings)
        ("INV-01", "Solar inverters (own use)", 2, 30, "day"),
        ("BT-01", "Battery cabinets (charge losses)", 2, 50, "all"),
        ("FN-01", "Exhaust fan", 1, 40, "all"),
        ("LT-01", "Light", 1, 12, "day"),
    ],
    "Cafe Stairs": [
        ("LT-01", "Stair lights", 3, 12, "day"),
    ],
    "Prompt Cafe Gate": [
        ("LT-01", "Sign light and downlights", 3, 15, "day"),
        ("WD-01", "Water dispenser", 1, 80, "all"),
    ],
    "Cafe Shoe Rack": [
        ("LT-01", "Lights", 2, 12, "day"),
    ],
    "Ablution Area": [
        ("LT-01", "Lights", 2, 12, "day"),
    ],
    "H First Floor Sitting Area": [
        ("LT-01", "Downlights", 4, 12, "day"),
    ],
    "First Floor Lobby": [
        ("CM-01", "Coffee machine (standby and brewing, averaged)", 1, 150,
         "day"),
        ("WD-01", "Built-in water dispenser", 1, 80, "all"),
        ("LT-01", "Downlights", 4, 12, "day"),
    ],
    "H Ground Floor Lobby": [
        ("WD-01", "Water dispenser", 1, 80, "all"),
        ("LT-01", "Corridor lights", 10, 12, "day"),
        # 5 Dec, from Shamroze's walk-through videos: the courtyard's snack
        # machine (lit, chilled) and the booth's neon sign
        ("VM-01", "Snack vending machine", 1, 350, "all"),
        ("LT-02", "Neon sign on the purple booth", 1, 30, "day"),
    ],
    "H Smoking Area": [
        ("LT-01", "Garden lights", 4, 10, "night"),
    ],
    # 5 Dec, his "genset area" video: the yard round the standby generator
    # (the set itself runs on diesel, not on the meters)
    "Genset Area": [
        ("LT-01", "Yard lights", 2, 20, "night"),
        # 9 Dec: the set itself, clickable for its history (asset_history);
        # diesel, so no meter's rupees
        ("GS-01", "Cat DE200E0 standby generator (200 kVA)", 1, None,
         "diesel"),
    ],
    # (no camera reads either room: their AC stays "not read", and what
    # runs while people are in counts nothing)
    "Advisor Room": [
        ("AC-01", "Split AC (in no camera)", 1, None, "ac"),
        ("LT-01", "Crystal chandelier", 1, 120, "day"),
        ("LT-02", "Table lamps", 2, 15, "day"),
        ("TV-01", "Wall TV", 1, 100, "people"),
        ("PC-01", "Desk screen and PC", 1, 60, "people"),
    ],
    "GCR Room": [
        ("AC-01", "Split AC (in no camera)", 1, None, "ac"),
        ("LT-01", "Downlights", 4, 12, "day"),
    ],
    "UPS Room": [
        ("UP-01", "UPS and battery racks (losses)", 1, 400, "all"),
        ("LT-01", "Tube light", 1, 20, "day"),
    ],
    MARKETING: [
        ("AC-01", "Split AC, back wall left (2 ton)", 1, None, "ac"),
        ("AC-02", "Split AC, back wall right (2 ton)", 1, None, "ac"),
        ("AC-03", "Kenwood split AC by the blinds (2 ton)", 1, None, "ac"),
        ("PC-01", "Desk screens and PCs", 20, 60, "people"),
        ("LT-01", "Ceiling panel lights", 12, 18, "day"),
    ],
    ENTRANCE: [
        ("TS-01", "Tripod turnstile at the gate", 1, 60, "all"),
        ("AT-01", "Attendance machine (face + card)", 1, 15, "all"),
        ("GB-01", "Guard booth light and fan", 1, 90, "all"),
        ("LT-01", "Garden bollard lights", 6, 10, "night"),
        ("LT-02", "Passage and gate lights", 4, 20, "night"),
    ],
    RECEPTION: [
        ("AC-01", "Split AC above the bookshelf (2 ton)", 1, None, "ac"),
        ("AC-02", "Floor-standing tower AC (2 ton)", 1, None, "ac"),
        ("AC-03", "Third AC unit (2 ton, in no camera)", 1, None, "ac"),
        ("TV-01", "Wall TV on the orange wall", 1, 120, "people"),
        ("LT-01", "Downlights", 12, 12, "day"),
        ("LT-02", "Bookshelf backlight", 1, 40, "day"),
        ("DR-01", "Automatic sliding door", 1, 40, "day"),
        ("PC-01", "Reception laptop", 1, 65, "people"),
    ],
    BOARD: [
        ("AC-01", "AC unit (2 ton, in no camera)", 1, None, "ac"),
        ("TV-01", "Wall TV (large)", 1, 150, "people"),
        ("LT-01", "Bar pendants over the table", 2, 36, "people"),
        ("LT-02", "Downlights", 6, 12, "people"),
        ("CF-01", "Coffee machine", 1, 120, "day"),
    ],
}
DAY = (9.0, 21.0)


LEVELS = {"Basement": -1, "Ground floor": 0, "First floor": 1, "Cafe floor": 2}
# lights for a place drawn from the plan alone, by its kind (outdoors after
# dark, indoors in office hours)
GENERIC_LIGHTS = {"parking": ("night", 4, 20), "outside": ("night", 3, 20),
                  "plant": ("night", 2, 20), "stairs": ("day", 3, 12)}


def plan_rest(plan=None):
    """1 Dec night (Shamroze: "pora 3D bana dena A-Z"): every place of
    twin_plan.yaml not yet drawn in detail -- the parkings, streets, plant
    yards, stairs, the cafe floor's small rooms -- as a plain place of its
    kind (kind "generic", its plan kind kept), until its camera or his
    videos give it its real things. Never a place an area already holds."""
    import twin_plan
    plan = twin_plan.load() if plan is None else plan
    have = {r["id"] for r in ROOMS} | {r["name"] for r in ROOMS}
    have |= {m for r in ROOMS for m in r.get("members") or []}
    out = []
    for p in (plan or {}).get("rooms") or []:
        if p.get("id") in have or p.get("name") in have or not p.get("rect"):
            continue
        x, z, w, d = p["rect"]
        out.append({"name": p["name"], "id": p["id"], "x": x, "z": z, "w": w,
                    "d": d, "level": LEVELS.get(p.get("floor"), 0),
                    "cams": [], "kind": "generic",
                    "plan_kind": p.get("kind") or ""})
    return out


def _kind_141(name):
    """(kind, style, width, depth) for a 141-C/D room, by its name."""
    n = name.lower()
    if "cafe" in n:
        return "cafe", None, 12.0, 9.0
    if "pantry" in n:
        return "pantry", None, 5.0, 4.0
    if "data centre" in n:
        return "datacentre", None, 6.0, 5.0
    if "ups" in n:
        return "ups", None, 4.0, 3.0
    if "mr" in n.split() or "mr0" in n or "meeting" in n:
        return "openoffice", {"layout": "meeting", "acs": 1}, 6.0, 4.6
    if any(w in n for w in ("lobby", "corridor", "stairs", "reception roof",
                            "ablution", "first aid", "entrance")):
        return "generic", "lobby", 8.0, 3.0
    if any(w in n for w in ("street", "outside", "genset", "roof")):
        return "generic", "outside" if "genset" not in n else "plant", 10.0, 6.0
    if any(w in n for w in ("store", "workshop")):
        return "generic", "lobby", 5.0, 4.0
    if "gym" in n:
        return "generic", "gym", 9.0, 6.0
    return "openoffice", {"layout": "rows" if "room" in n else "perimeter",
                          "acs": 2}, 9.0, 6.5


def _level_141(room):
    """The floor of a 141 room: its own `floor:`, else its name's."""
    f = str(room.get("floor") or "").lower()
    n = room["name"].lower()
    if "roof" in n:
        return 3
    if "2nd" in f or "2nd floor" in n or "second" in f:
        return 2
    if "first" in f or "1st floor" in n:
        return 1
    return 0


def campus_141(path="rooms.yaml"):
    """1 Dec (Shamroze: "C/D ki bhi banani shuru kardo"): 141-C/D as its
    rooms.yaml rooms, each a place of the kind its name says, laid in rows
    floor by floor (no floor plan yet: sizes typical, places by order).
    IDs never change: the floor and the room's order by name."""
    import yaml
    cfg = yaml.safe_load(open(path, encoding="utf-8")) or {}
    rooms = [r for r in cfg.get("rooms") or []
             if str(r.get("recorder") or "").startswith("cd_")
             and r.get("watch") is not False]
    # 3 Dec: rooms written with a `cameras:` list (several recorders) were
    # left out -- the Learning Center, the Main Entrance, 141-D's outside
    # area -- and with them the Learning Center's AC from the floors' sums.
    # They come last on their floor, so no room drawn before changes its ID.
    later = [r for r in cfg.get("rooms") or []
             if r.get("watch") is not False and not r.get("recorder")
             and any(str((c or {}).get("recorder") or "").startswith("cd_")
                     for c in r.get("cameras") or [])]
    out, by_level, later_by = [], {}, {}
    for r in sorted(rooms, key=lambda r: r["name"]):
        by_level.setdefault(_level_141(r), []).append(r)
    for r in sorted(later, key=lambda r: r["name"]):
        later_by.setdefault(_level_141(r), []).append(r)
    for level in sorted(set(by_level) | set(later_by)):
        x = z = row_d = 0.0
        # the reception and lobbies first, so a floor opens on its way in
        group = sorted(by_level.get(level, []), key=lambda r: (
            0 if "reception" in r["name"].lower() or "lobby" in
            r["name"].lower() else 1, r["name"])) + later_by.get(level, [])
        for i, r in enumerate(group):
            kind, style, w, d = _kind_141(r["name"])
            if x + w > 40.0:
                x, z, row_d = 0.0, z + row_d + 1.5, 0.0
            cams = ["%s ch%s" % (r.get("recorder"), c)
                    for c in r.get("channels") or []] if r.get("recorder") \
                else ["%s ch%s" % (c.get("recorder"), c.get("channel"))
                      for c in r.get("cameras") or []]
            spec = {"name": r["name"], "id": "141-L%d-%02d" % (level, i + 1),
                    "x": x, "z": z, "w": w, "d": d, "level": level,
                    "cams": cams, "kind": kind}
            if kind == "generic":
                spec["plan_kind"] = style
            elif style:
                spec["style"] = style
            out.append(spec)
            x += w + 1.0
            row_d = max(row_d, d)
    return out


def assets_of(room):
    """A room's asset list: its own, a 141 room's by its kind, or a plain
    place's lights."""
    if room["name"] in ASSETS:
        return ASSETS[room["name"]]
    k = room.get("kind")
    if k == "openoffice":
        n = int((room.get("style") or {}).get("acs", 1))
        return ([("AC-%02d" % (i + 1), "Split AC", 1, None, "ac")
                 for i in range(n)] +
                [("PC-01", "Desk screens and PCs", 8, 60, "people"),
                 ("LT-01", "Ceiling panel lights", 8, 18, "day")])
    if k == "cafe":
        return [("AC-01", "AC unit", 1, None, "ac"),
                ("AC-02", "AC unit", 1, None, "ac"),
                ("LT-01", "Lights", 10, 15, "day"),
                ("FR-01", "Fridge and counter", 1, 150, "all")]
    if k in ("pantry", "datacentre", "ups"):
        return {"pantry": [("FR-01", "Fridge", 1, 150, "all"),
                           ("LT-01", "Downlights", 4, 12, "day")],
                "datacentre": [("AC-01", "Precision AC", 1, None, "ac"),
                               ("SR-01", "Server racks", 2, 800, "all")],
                "ups": [("UP-01", "UPS and battery losses", 1, 400, "all")]}[k]
    basis, n, watts = GENERIC_LIGHTS.get(room.get("plan_kind"),
                                         ("day", 2, 12))
    return [("LT-01", "Lights", n, watts, basis)]


def asset_id(room, key):
    """The asset's ID: its room's plan ID and its own key."""
    rid = room["id"] if isinstance(room, dict) else \
        next(r["id"] for r in ROOMS if r["name"] == room)
    return "%s-%s" % (rid, key)


def removed_3d(plan=None):
    """9 Dec, Shamroze on the layout page ("DELETED" lines of his four
    floors): the places taken out of the 3D -- `removed: true` in
    twin_plan.yaml. Only the 3D: rooms.yaml, the loop, the AC ledger and the
    plan keep them (their ROOMS entries stay too, so an ID is never given
    again), and the 3D's live look (twin_watch reads campus_rooms) no longer
    shows their people. Take the flag off to draw one again."""
    import twin_plan
    plan = twin_plan.load() if plan is None else plan
    return {p.get("id") for p in (plan or {}).get("rooms") or []
            if p.get("removed")}


def all_rooms():
    """The detailed places, then every other place of the plan -- but none
    Shamroze took out of the 3D (removed_3d)."""
    try:
        rest, gone = plan_rest(), removed_3d()
    except Exception:                                       # noqa: BLE001
        let_pass.note()
        rest, gone = [], set()
    return [r for r in list(ROOMS) + rest if r.get("id") not in gone]


def day_hours(now_h):
    """Office hours so far today (09:00-21:00), for things left on all day."""
    return max(0.0, min(now_h, DAY[1]) - DAY[0])


def night_hours(now_h):
    """Hours of dark so far today: midnight to 06:00, and from 18:00."""
    return min(now_h, 6.0) + max(0.0, now_h - 18.0)


def basis_hours(basis, now_h, occ_h):
    """The hours a non-AC asset counts as on today, by its basis."""
    return {"people": occ_h, "day": day_hours(now_h),
            "night": night_hours(now_h), "all": max(0.0, now_h)}[basis]


def occupied_hours(events, room, start, end):
    """Hours the room was counted occupied in [start, end). The loop
    writes a room only when it changes (ledger_data.events_between, with
    the row before the window as its opening state), so each status holds
    until the room's next row."""
    if events is None or not len(events):
        return 0.0
    import pandas as pd
    e = events[events["room"] == room].copy()
    if not len(e):
        return 0.0
    start, end = pd.Timestamp(start), pd.Timestamp(end)
    e["timestamp"] = pd.to_datetime(e["timestamp"], utc=True)
    e = e[e["timestamp"] < end].sort_values("timestamp")
    t = list(e["timestamp"]) + [end]
    busy = list(e["status"] == "occupied")
    total = 0.0
    for i, on in enumerate(busy):
        a, b = max(t[i], start), min(t[i + 1], end)
        if on and b > a:
            total += (b - a).total_seconds()
    return total / 3600.0


def costs(room, ac_today, occ_h, now_h, tariff):
    """[asset dicts] for one room with today's kWh and rupees.
    ac_today: energy_rooms.room_day's dict for the room, or None."""
    out = []
    spec = room if isinstance(room, dict) else next(
        (r for r in ROOMS if r["name"] == room), {"name": room, "id": room})
    items = assets_of(spec)
    n_ac = sum(1 for it in items if it[4] == "ac")
    for key, name, count, watts, basis in items:
        a = {"id": asset_id(spec, key), "key": key, "name": name,
             "count": count, "watts": watts, "basis": basis,
             "kwh": None, "rs": None}
        if basis == "ac":
            if ac_today:
                a["kwh"] = float(ac_today.get("kwh") or 0.0) / max(1, n_ac)
                a["rs"] = float(ac_today.get("rs") or 0.0) / max(1, n_ac)
                a["on_h"] = float(ac_today.get("on_h") or 0.0)
                a["kw"] = float(ac_today.get("kw") or 0.0) / max(1, n_ac)
        elif basis == "diesel":
            pass                  # burns diesel, not the meters' units
        else:
            hours = basis_hours(basis, now_h, occ_h)
            a["hours"] = hours
            a["kwh"] = count * watts * hours / 1000.0
            a["rs"] = a["kwh"] * tariff
        out.append(a)
    return out


COLORS = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                      "twin_colors.yaml")


def room_colours(path=COLORS):
    """{room: {"floor", "wall", "furniture"}} measured from each room's own
    camera (twin_colors.py); {} without the file."""
    try:
        import yaml
        return yaml.safe_load(open(path, encoding="utf-8")) or {}
    except Exception:                                       # noqa: BLE001
        let_pass.note()
        return {}


def campus_rooms(campus="140-H"):
    """The places of a campus: 140-H's plan, or 141-C/D's rooms."""
    if str(campus).startswith("141"):
        try:
            return campus_141()
        except Exception:                                   # noqa: BLE001
            let_pass.note()
            return []
    return all_rooms()


def scene(live=None, ac_today=None, occ=None, now_h=12.0, tariff=74.0,
          campus="140-H"):
    """Everything the page draws: the rooms (live people and AC state)
    and their assets with today's cost. live: {room: {"people", "status",
    "ac"}}; ac_today: {room: room_day dict}; occ: {room: hours occupied}."""
    live, ac_today, occ = live or {}, ac_today or {}, occ or {}
    rooms = []
    cmap = room_colours()
    for r in campus_rooms(campus):
        if r["name"] in cmap:
            r = dict(r, colors=cmap[r["name"]])
        name = r["name"]
        lv = live.get(name) or {}
        assets = costs(r, ac_today.get(name), float(occ.get(name) or 0.0),
                       now_h, tariff)
        rooms.append(dict(r, people=lv.get("people"), status=lv.get("status"),
                          ac=lv.get("ac") or "unknown",
                          out=bool(lv.get("out")),
                          occ_h=float(occ.get(name) or 0.0),
                          rs=sum(a["rs"] or 0.0 for a in assets),
                          kwh=sum(a["kwh"] or 0.0 for a in assets),
                          assets=assets))
    return {"rooms": rooms, "tariff": tariff, "now_h": now_h,
            "campus": "141-C/D" if str(campus).startswith("141") else "140-H",
            "rs": sum(r["rs"] for r in rooms),
            "kwh": sum(r["kwh"] for r in rooms)}


_PAGE = r"""<!doctype html><html><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<style>
html,body{margin:0;height:100%;background:transparent;font-family:Inter,
-apple-system,"Segoe UI",Roboto,sans-serif;color:#e8edf2}
#shell{display:flex;height:__H__px;border-radius:16px;overflow:hidden;
background:#0d1117}
#wrap{position:relative;flex:1 1 auto;min-width:0}
canvas{display:block}
#side{width:330px;flex:0 0 330px;overflow-y:auto;background:#121821;
border-left:1px solid #222c38;padding:14px 14px 20px;box-sizing:border-box}
@media (max-width:760px){#shell{flex-direction:column}
#wrap{height:__HP__px;flex:0 0 auto}#side{width:auto;flex:1 1 auto;min-height:0;
border-left:0;border-top:1px solid #222c38}}
.bar{position:absolute;left:10px;right:10px;top:10px;display:flex;gap:6px;
z-index:3;overflow-x:auto;scrollbar-width:none}
.bar::-webkit-scrollbar{display:none}
.bar button{font:600 12.5px/1 inherit;padding:9px 13px;border-radius:9px;
border:1px solid #2a3442;background:rgba(18,24,33,.88);color:#cfd8e3;
cursor:pointer;white-space:nowrap;flex:0 0 auto}
.bar button.on{background:#3b82f6;color:#fff;border-color:transparent}
.bar button.fl{font-weight:800}
.bar .sep{flex:0 0 1px;background:#2a3442;margin:2px 4px}
.live{position:absolute;left:10px;top:54px;z-index:3;font-size:12px;
padding:7px 11px;border-radius:99px;background:rgba(18,24,33,.88);
border:1px solid #2a3442;color:#9fb0c3}
.live b{color:#34d399}
/* 3 Dec (Shamroze: "3d full screen p aya kre"): the 3D and its panel
   over the whole screen -- the browser's own full screen where it allows
   one, else (an iPhone) the frame laid over the page (html.fsx) */
.fs{position:absolute;right:10px;top:54px;z-index:4;font:700 12.5px/1 inherit;
padding:8px 12px;border-radius:99px;border:1px solid #2a3442;
background:rgba(18,24,33,.88);color:#e8edf2;cursor:pointer}
.fs:hover{background:#1f2a38}
@media (max-width:760px){.fs{padding:8px 11px}.fs .fst{display:none}}
#shell:fullscreen,#shell:-webkit-full-screen,html.fsx #shell{height:100vh;
height:100dvh;border-radius:0;width:100vw}
html.fsx,html.fsx body{height:100%;overflow:hidden;background:#0d1117}
@media (max-width:760px){#shell:fullscreen #wrap,#shell:-webkit-full-screen #wrap,
html.fsx #wrap{height:auto;flex:1 1 auto;min-height:0}
#shell:fullscreen #side,#shell:-webkit-full-screen #side,html.fsx #side{flex:0 0 34vh}}
.hint{position:absolute;left:50%;bottom:12px;transform:translateX(-50%);
z-index:3;font-size:12px;padding:8px 14px;border-radius:12px;
background:rgba(18,24,33,.88);border:1px solid #2a3442;color:#9fb0c3;
white-space:nowrap}
.hint b{color:#60a5fa}
.kd{display:flex;flex-wrap:wrap;justify-content:center;gap:4px 10px;margin-top:4px}
.kd i{display:inline-block;width:9px;height:9px;border-radius:50%;margin-right:4px;
vertical-align:-1px}
@media (max-width:760px){.hint{white-space:normal;width:max-content;
max-width:calc(100% - 24px);text-align:center;font-size:11.5px}}
.tot{border-radius:14px;padding:14px;background:#f2b631;color:#1b1405;
margin:4px 0 14px}
.tot .k{font-size:11px;font-weight:800;letter-spacing:.06em}
.tot .v{font-size:30px;font-weight:850;margin:4px 0}
.tot .s{font-size:12px;font-weight:650;display:flex;justify-content:space-between}
h3{font-size:12px;letter-spacing:.06em;color:#60a5fa;margin:14px 0 6px}
.a{display:flex;gap:10px;align-items:center;padding:9px 8px;border-radius:10px;
cursor:pointer}
.a:hover,.a.sel{background:#1b2431}
.a .ic{width:30px;height:30px;border-radius:8px;background:#1f2a38;display:flex;
align-items:center;justify-content:center;font-size:15px;flex:0 0 30px}
.a .n{flex:1;font-size:13.5px}
.a .n small{display:block;font:11px/1.4 ui-monospace,Consolas,monospace;
color:#7d8b9b}
.a .r{font-size:13px;font-weight:750;color:#f2b631;white-space:nowrap}
.a .r.m{color:#7d8b9b;font-weight:500}
.mut{color:#7d8b9b;font-size:11.5px;line-height:1.5}
.hi{margin:2px 0 10px 8px;padding:8px 10px;border-left:2px solid #3b82f6;
background:#0f151d;border-radius:0 8px 8px 0;font-size:12px;color:#cfd8e3}
.hk{display:flex;gap:8px;padding:2px 0}.hk b{flex:0 0 88px;color:#9aa4b1;
font-weight:600}.hk span{flex:1}
.hh{font-size:11px;letter-spacing:.05em;text-transform:uppercase;color:#60a5fa;
margin:10px 0 4px}.hh small{text-transform:none;letter-spacing:0;color:#7d8b9b}
.ht{display:flex;gap:7px;padding:3px 0}.ht i{flex:0 0 8px;height:8px;
border-radius:50%;margin-top:4px}.ht small,.he small{color:#9aa4b1}
.hr{display:flex;gap:4px;align-items:flex-end}.hr div{flex:1;display:flex;
flex-direction:column;align-items:center}.hr span{width:100%;max-width:22px;
background:#2dd4bf;border-radius:3px 3px 0 0;display:flex;align-items:flex-end;
min-height:1px}.hr em{display:block;width:100%;background:#7d8b9b;
border-radius:3px 3px 0 0}.hr small{font-size:10px;color:#7d8b9b}
.he{padding:4px 0;border-top:1px solid #1b2431}
.hc{display:inline-flex;align-items:center;gap:6px;font-size:12px;
font-weight:700;padding:3px 9px;border-radius:999px;margin:2px 0 6px}
.hc i{width:8px;height:8px;border-radius:50%}
.hp{display:flex;gap:8px;padding:3px 0;font-size:13px}.hp b{flex:0 0 92px;
color:#9aa4b1;font-weight:600}.hp span{flex:1;font-weight:600}
.hx{margin-top:8px}.hx summary{list-style:none;cursor:pointer;
touch-action:manipulation;text-align:center;padding:7px;border-radius:8px;
background:#1f2a38;color:#60a5fa;font-size:12px;font-weight:700}
.hx summary::-webkit-details-marker{display:none}
.hx .hd2,.hx[open] .sh{display:none}.hx[open] .hd2{display:inline}
.hx .hh small{color:#7d8b9b;text-transform:none;letter-spacing:0}
#apop{position:absolute;right:10px;top:54px;z-index:7;width:310px;
max-width:calc(100% - 20px);max-height:calc(100% - 120px);overflow-y:auto;
background:rgba(18,24,33,.96);border:1px solid #2a3442;border-radius:12px;
padding:10px 12px;display:none;color:#e8edf2;box-shadow:0 8px 24px
rgba(0,0,0,.45)}#apop.on{display:block}
#apop .pt{font-size:14px;font-weight:800;padding-right:28px}
#apop .x{position:sticky;top:0;float:right;background:#1f2a38;color:#cfd8e3;
border:0;border-radius:8px;width:26px;height:26px;cursor:pointer}
#apop .hi{margin:8px 0 0;border-left:0;padding:0;background:none}
@media (max-width:420px){#apop{left:4px;right:4px;width:auto;max-width:none;
top:50px;max-height:calc(100% - 56px)}}
.st{font-size:12.5px;margin:2px 0 8px;color:#cfd8e3}
.err,.load{position:absolute;inset:0;display:none;align-items:center;
justify-content:center;color:#9fb0c3;font-size:13px;padding:20px;
text-align:center;z-index:6}
.load{display:flex;background:#0d1117}
/* 3 Dec: the intelligence views (twin_rooms.js intelPanel) */
.modes{display:flex;gap:6px;overflow-x:auto;scrollbar-width:none;margin:-2px 0 10px;
position:sticky;top:-14px;background:#121821;padding:6px 0;z-index:2}
.modes::-webkit-scrollbar{display:none}
.modes button{font:600 12px/1 inherit;padding:8px 11px;border-radius:99px;border:1px solid #2a3442;
background:#1a2230;color:#cfd8e3;cursor:pointer;white-space:nowrap;flex:0 0 auto}
.modes button.on{background:#3b82f6;color:#fff;border-color:transparent}
.card{background:#161e2a;border:1px solid #222c38;border-radius:12px;padding:10px 12px;margin:0 0 10px}
.ct{font-size:13.5px;font-weight:800;margin-bottom:6px;color:#e8edf2}
.kv{display:flex;align-items:baseline;gap:6px;padding:4px 0;border-bottom:1px solid #1f2834;font-size:12.5px}
.kv>span:first-child{flex:1;color:#9fb0c3}.kv b{font-weight:700;color:#e8edf2;text-align:right}
.kv small{color:#7d8b9b;font-weight:500}
.tg{font:700 9.5px/1 inherit;letter-spacing:.04em;text-transform:uppercase;padding:3px 5px;border-radius:5px;
flex:0 0 auto}
.tg-live{background:#12372b;color:#34d399}.tg-history{background:#1a2b47;color:#60a5fa}
.tg-estimate{background:#3a2c0e;color:#f2b631}.tg-sheet{background:#2a2438;color:#c4b5fd}
.na{color:#7d8b9b;font-weight:500;font-style:italic}
.warn{background:#3b1414;color:#fca5a5;border-radius:8px;padding:6px 8px;margin:6px 0;font-size:12.5px;font-weight:700}
.btn{font:600 12.5px/1 inherit;padding:9px 12px;border-radius:9px;border:1px solid #2a3442;background:#1f2a38;
color:#e8edf2;cursor:pointer;margin:0 0 10px}
.tb{width:100%;border-collapse:collapse;font-size:12px;margin-top:6px}
.tb th{text-align:left;color:#7d8b9b;font-weight:600;padding:4px 3px;border-bottom:1px solid #2a3442}
.tb td{padding:5px 3px;border-bottom:1px solid #1f2834}
.tb tr[data-r]{cursor:pointer}.tb tr[data-r]:hover{background:#1b2431}
.dot{display:inline-block;width:8px;height:8px;border-radius:50%;margin-right:6px}
.lg{font-size:11.5px;color:#9fb0c3;margin:8px 0 4px}
.lg i{display:inline-block;width:10px;height:10px;border-radius:3px;margin:0 4px 0 8px;vertical-align:-1px}
.lg i:first-child{margin-left:0}
.rec{border-left:3px solid #3b82f6;padding:6px 8px;margin:0 0 8px;background:#121821;border-radius:6px;font-size:12.5px;
line-height:1.5}
.k{text-transform:uppercase;font-size:10.5px;letter-spacing:.05em}
.k-under-used{color:#60a5fa}.k-near-capacity,.k-shortage{color:#f97316}.k-excess-seats{color:#34d399}.k-relocate{color:#c4b5fd}
.sim{background:#2a2438;color:#c4b5fd;font:800 10.5px/1.3 inherit;letter-spacing:.05em;border-radius:6px;padding:6px 8px;
margin-bottom:8px}
#side label{display:block;font-size:12.5px;color:#cfd8e3;margin:6px 0}
#side input[type=number],#side select{background:#0d1117;color:#e8edf2;border:1px solid #2a3442;border-radius:6px;
padding:4px 6px;font:inherit;font-size:12.5px;max-width:150px}
#side input[type=number]{width:64px}
.spk{width:100%;height:34px;display:block;margin-top:2px}
.spkx{display:flex;justify-content:space-between}
.brief{font-size:13.5px;line-height:1.6;color:#e8edf2}
.rpt{display:flex;align-items:center;gap:8px;margin:6px 0}
/* 5 Dec night: walk mode (twin_rooms.js, "walk mode"); 6 Dec: the camera from
   above, the evening look, the radar, the beacons, a place's name, the loading card */
.bar button.wkb{background:#db2777;color:#fff;border-color:transparent;box-shadow:0 0 10px rgba(219,39,119,.45)}
.bar button.wkb.on{background:#b91c1c;box-shadow:none}
.wk{position:absolute;z-index:5;display:none;user-select:none;-webkit-user-select:none}
html.walk .wk-at,html.walk .wk-tip,html.walk .wk-grade,html.walk .wk-radar,html.walk .wk-hud,html.walk .wk-zone{display:block}
html.walk .wk-fl{display:flex}
html.walk .wk-load{display:flex;flex-direction:column;align-items:center;justify-content:center}
html.walk.touch .wk-joy{display:block}
html.walk .hint,html.walk .live,html.walk #side{display:none}
.wk-grade{inset:0;z-index:1;pointer-events:none;
background:radial-gradient(circle at 96% 0%,rgba(255,186,110,.24) 0%,rgba(255,140,120,.07) 26%,rgba(0,0,0,0) 46%),
radial-gradient(ellipse at 50% 56%,rgba(0,0,0,0) 56%,rgba(42,6,64,.32) 100%),
linear-gradient(180deg,rgba(255,94,160,.07) 0%,rgba(0,0,0,0) 30%,rgba(0,0,0,0) 74%,rgba(70,24,130,.08) 100%)}
.wk-at{left:50%;top:56px;transform:translateX(-50%);background:rgba(28,8,46,.8);color:#fdf2ff;
font:700 13px/1 inherit;padding:8px 13px;border-radius:99px;border:1px solid rgba(255,79,176,.6);white-space:nowrap;
pointer-events:none;box-shadow:0 0 12px rgba(255,79,176,.28)}
.wk-tip{left:50%;top:92px;transform:translateX(-50%);background:rgba(28,8,46,.74);color:#f3e8ff;
font-size:12px;padding:7px 12px;border-radius:10px;white-space:nowrap;pointer-events:none;transition:opacity .8s}
.wk-tip.gone{opacity:0}
.wk-tip b{color:#7df9ff}
.wk-radar{left:16px;bottom:16px;width:150px;height:150px;border-radius:50%;pointer-events:none;
filter:drop-shadow(0 0 10px rgba(255,79,176,.5))}
html.touch .wk-radar{left:10px;top:100px;bottom:auto;width:96px;height:96px}
.wk-hud{right:12px;top:96px;text-align:right;pointer-events:none}
.wk-hud b{display:block;font:900 26px/1 "Arial Black",Impact,system-ui,sans-serif;letter-spacing:.02em;color:#fff;
text-shadow:0 0 6px #ff4fb0,0 0 14px rgba(255,79,176,.8),2px 2px 0 #3b0764}
.wk-hud span{display:block;margin-top:5px;font:800 13px/1.2 system-ui,sans-serif;color:#7df9ff;
text-shadow:0 0 8px rgba(125,249,255,.8),1px 1px 0 #0b1530}
.wk-hud small{font-weight:600;opacity:.85}
.wk-zone{right:22px;bottom:214px;text-align:right;pointer-events:none;opacity:0;max-width:72%}
.wk-zone b{display:block;font:italic 900 34px/1.05 "Arial Black",Impact,system-ui,sans-serif;color:#ff6ec7;
text-shadow:0 0 8px rgba(255,46,151,.9),0 0 22px rgba(255,46,151,.55),3px 3px 0 #2e0854;transform:skewX(-6deg)}
.wk-zone span{display:block;margin-top:6px;font:800 14px/1.2 system-ui,sans-serif;color:#7df9ff;
text-shadow:0 0 8px rgba(125,249,255,.8),1px 1px 0 #0b1530}
.wk-zone.new span{color:#ffd166;text-shadow:0 0 8px rgba(255,209,102,.9),1px 1px 0 #3b2300}
.wk-zone.show{animation:wkz 3.2s ease-out forwards}
@keyframes wkz{0%{opacity:0;transform:translateX(46px)}10%{opacity:1;transform:translateX(0)}
78%{opacity:1;transform:translateX(0)}100%{opacity:0;transform:translateX(0)}}
.wk-load{inset:0;z-index:7;opacity:0;pointer-events:none;transition:opacity .35s;
background:linear-gradient(180deg,#1d0b3a 0%,#5b1a6e 46%,#e8547a 80%,#ffa25f 100%)}
.wk-load.on{opacity:1;transition:none;pointer-events:auto}
.wk-load i{width:170px;height:170px;border-radius:50%;margin-bottom:-58px;
background:linear-gradient(180deg,#ffe29a 0%,#ff9a6b 48%,#ff4f9a 100%);
-webkit-mask:repeating-linear-gradient(180deg,#000 0 13px,transparent 13px 18px);
mask:repeating-linear-gradient(180deg,#000 0 13px,transparent 13px 18px)}
.wk-load b{position:relative;font:italic 900 40px/1 "Arial Black",Impact,sans-serif;color:#fff;
text-shadow:0 0 12px #ff2e97,3px 3px 0 #2e0854;padding:0 12px;text-align:center}
.wk-load span{margin-top:14px;font:700 12.5px/1 system-ui,sans-serif;color:#fde68a;letter-spacing:.22em;text-transform:uppercase}
.wk-joy{left:18px;bottom:22px;width:118px;height:118px;border-radius:50%;background:rgba(28,8,46,.42);
border:2px solid rgba(255,79,176,.55);touch-action:none;box-shadow:0 0 14px rgba(255,79,176,.3)}
.wk-joy i{position:absolute;left:34px;top:34px;width:50px;height:50px;border-radius:50%;
background:rgba(255,79,176,.88);box-shadow:0 0 12px rgba(255,79,176,.7);pointer-events:none}
.wk-fl{right:14px;bottom:22px;flex-direction:column;gap:10px}
.wk-fl button{width:52px;height:52px;border-radius:14px;border:1px solid rgba(255,79,176,.6);background:rgba(30,10,52,.86);
color:#fff;font-size:20px;cursor:pointer;touch-action:manipulation;box-shadow:0 0 10px rgba(255,79,176,.3)}
.wk-fl button:active,.wk-fl button.on{background:#db2777}
@media (max-width:760px){.wk-tip{display:none!important}.wk-zone{bottom:210px}.wk-zone b{font-size:24px}
.wk-hud b{font-size:19px}.wk-hud span{font-size:11.5px}.wk-load b{font-size:28px}}
</style>
<script>
// 24 Dec: the office's network drops a connection now and then, and every file on it with it: each of the page's own files is
// asked for up to four times, and is handed on only once it is here whole
(() => { const F = window.fetch.bind(window), wait = n => new Promise(r => setTimeout(r, n));
  window.fetch = (u, o) => { const s = String(u && u.url || u); if (!s.includes('app/static/') || o && o.method && o.method !== 'GET') return F(u, o);
    const go = async n => { try { const r = await F(u, o); if (r.status !== 200) return r; return new Response(await r.blob(), {status: 200, headers: r.headers}); }
      catch (e) { if (n < 1 || o && o.signal && o.signal.aborted) throw e; await wait((4 - n) * 700); return go(n - 1); } }; return go(3); }; })();
</script>
<script type="importmap">__IMPORTS__</script>
</head><body>
<div id="shell">
 <div id="wrap">
  <div class="bar" id="bar"></div>
  <div class="live" id="live"></div>
  <button class="fs" id="fs" type="button" title="Full screen" aria-label="Full screen">&#x26F6;<span class="fst"> Full screen</span></button>
  <!-- 1 Dec: what the glows mean (acHalo's colours in twin_rooms.js); a
       phone's hint wraps to the canvas and says pinch / tap (set in the JS) -->
  <div class="hint"><span id="how">Drag to turn &middot; scroll to zoom &middot; <b>click any glowing asset</b></span><div class="kd"><span><i style="background:#2dd4bf"></i>AC running</span><span><i style="background:#9aa4b1"></i>AC off</span><span><i style="background:#f2b631"></i>AC not read</span></div></div>
  <div class="load" id="load">Drawing the rooms&hellip;</div>
  <div class="err" id="err">The 3D view needs a browser with WebGL.</div>
  <!-- 9 Dec: a tapped asset's history over the 3D (twin_rooms.js popAsset) -->
  <div id="apop"></div>
 </div>
 <div id="side"></div>
</div>
<script type="module">
__JS__
</script>
</body></html>"""


def page(data, height=640, phone_height=420, js=None):
    """The rooms as one HTML page (for st.components.v1.html)."""
    if js is None:
        with open(JS, encoding="utf-8") as fh:
            js = fh.read()
    out = _PAGE
    for k, v in (("__H__", str(int(height))), ("__HP__", str(int(phone_height))),
                 ("__IMPORTS__", json.dumps({"imports": twin_real.IMPORTS}))):
        out = out.replace(k, v)
    try:  # 9 Dec: the fire drill (fire_drill.py), never in the 3D's way
        out = out.replace("</body>", __import__("fire_drill").script_tag() + "</body>")
    except Exception:  # noqa: BLE001
        let_pass.note()
    try:  # 23 Dec: "Ask the building" (ask_building.py), the same way
        out = out.replace("</body>", __import__("ask_building").script_tag() + "</body>")
    except Exception:  # noqa: BLE001
        let_pass.note()
    try:  # 23 Dec: "Cut the bill" (cut_bill.py), the same way
        out = out.replace("</body>", __import__("cut_bill").script_tag() + "</body>")
    except Exception:  # noqa: BLE001
        let_pass.note()
    try:  # 24 Dec: "Play", the games in the 3D (office_games.py), fetched only when asked for
        out = out.replace("</body>", __import__("office_games").script_tag() + "</body>")
    except Exception:  # noqa: BLE001
        let_pass.note()
    js = js.replace("__DATA__", json.dumps(data).replace("</", "<\\/"))
    return out.replace("__JS__", js)
