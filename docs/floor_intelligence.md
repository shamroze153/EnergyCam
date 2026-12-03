# 3D Floor Intelligence (3 Dec 2026)

The 3D tab's side panel now has nine views over the same 3D model (the model,
its materials, shadows, navigation and phone layout are unchanged):

| View | What it shows | Where the figures come from |
|---|---|---|
| Live view | the model as before: people, AC glows, each asset's cost today | loop + AC ledger |
| Floor intelligence | per floor: rooms, seats installed / needed / occupied / empty / not watched, people now, peak and average, desk occupancy, AC units (read by camera), AC seen running, AC hours / kWh / Rs today, average day and a month at that pace, rooms with AC running empty now, busiest and quietest hour, hourly profile | `floor_intel.floor_overview` |
| Room panel (click a room in any view but Live) | status, people, seats, occupancy now, empty seats, peak / most / average, share of the day in use, busiest and quietest hour, seats needed, hourly profile; AC units, running now (camera), hours / kWh / Rs / peak-hour Rs today, waste today, average day, a month; desks the cameras find | `floor_intel.build` rooms |
| Seating occupancy | each room shaded by seats in use (green), empty (grey), not watched (yellow); on the laptop a disc on the floor at every desk the cameras find; floor table | rooms + `twin_seats.desk_positions` (laptop) |
| Space optimization | under-used rooms, rooms near capacity, floors with excess seats or a shortage, relocation between floors -- each with situation, evidence and period, demand, action, benefit, confidence | `floor_intel.recommendations` |
| What-if simulator | new employees, occupancy +/-%, seats moved between floors, part of a floor closed, a room turned into a meeting room -> seats, needed, spare/short, use, per floor; AC saved only for a closed part | `twin_rooms.js simulate()` over the floors' figures |
| Building replay | a chosen day (picker above the 3D), every 15 minutes: rooms in use / empty / not watched, people, ACs seen on; Play; gaps stay gaps; live people hidden | `floor_intel.replay` |
| Energy waste map | floors: AC Rs today, average day, seen waste; rooms by AC cost with hours and peak-hour Rs; rooms shaded by cost, red where running empty now | AC ledger (`energy_rooms`) |
| Building health | per floor: space utilization, energy efficiency, maintenance, data coverage -- each with how it is worked out; no overall score | `floor_intel.health` |
| Briefing | a short text per floor and for the campus, from the figures only | `floor_intel.briefing` |

Labels on every figure: **live** (the cameras' last pass), **history** (the
last working days watched, office hours), **estimate** (the AC ledger: rated
kW x ac_duty where no camera reads a unit -- never a meter reading), **sheet**
(HR's seating sheet). "Data unavailable" where there is none. A room the
cameras did not read is "not watched", never empty. Rooms and floors only.

Definitions:
* Seats needed = the desk rooms' busiest moment (held 10 min) reached on 4
  working days in 5, plus 15%.
* Under-used: that moment under 25% of the room's seats; near capacity: 90%+.
  A floor has excess seats when installed - needed >= max(4, 15%).
* Confidence: high 8+ days watched, medium 5+, low otherwise -- and low
  wherever the cameras find under 60% of the sheet's desks in a room.

## Missing data and blockers

* **Maintenance records**: none in the system, so Building Health's
  maintenance dimension is "Data unavailable" (Odoo tickets are planned).
* **Room capacity** (a room's legal or design capacity) is not recorded; only
  the seats on HR's sheet. Rooms not on the sheet show "Data unavailable".
* **Desk positions** exist only on the office laptop (`progress/desks.csv`,
  `twin_cameras.yaml` floor maps): the hosted page shades rooms by seats in
  use and says so. 141-C/D has no floor plan and no desk positions yet.
* **AC**: about 24 units are read by a camera; the rest are estimated and
  labelled so. Waste counts only units a camera saw running in an empty room.
* **Layout feasibility** of any move (dimensions, routes, fire exits,
  furniture) is not verified; every suggestion says so.
* **What-if "new employees"** uses the office staff seen in the attendance
  export as the headcount; without it each new person is counted at the
  busiest moment.
