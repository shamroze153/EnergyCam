# Technical assessment for the product master prompt (3 Dec 2026)

Read first: HANDOFF.md 00, CLAUDE.md, docs/roadmap_2026-12.md, the local queue
(people/session_handoff/queue_2026-12-03.md). This is what the code holds today,
measured on the live system, and what each phase of the master prompt builds on.

## Working (production, tested)

| Area | Modules | Notes |
|---|---|---|
| CCTV pipeline | `room_loop.py` (YOLOv8s, zones, ignore boxes, still-object filter, dead-recorder skip, private hours) | one loop on the office laptop, a pass every 5-6 min, 123 rooms |
| Occupancy, live and history | `room_events` (Supabase), `day_story`, `empty_view`, `floors_view` | 96.6% agreement with a fresh camera look over 10,249 checks (`accuracy.py`) |
| AC state and energy | `ac_detect`, `ac_units.yaml`, `energy_rooms` (ledger: seen vs estimate), `live_ac` | 24 units read by a camera of ~105; waste counts seen units only |
| Meters, bills, solar | `meters_view`, `energy_view`, the readings form | two 140-H meters typed daily; 141-C/D has no meter in the system |
| Alerts | `alerts.py` (closed loop: on in an empty room, then off) | mail to the owner; `alerts_log.csv` (laptop) |
| Reports | `weekly_report.py` (Monday), `proof.py` (before/after), `accuracy.py` | no monthly/quarterly yet |
| Workplace | `seating` (space plan), `meeting_rooms` (Envoy-style), `today_view` (team hours) | seating sheet of 13 Nov |
| 3D twin | `twin_rooms.py/.js` (three.js, real materials), `floor_intel` (nine views: floor, room, seating, space, what-if, replay, energy, health, briefing) | room click opens a panel; full screen |
| Management | `management_view` (discoveries with evidence and confidence), Today's "Do now" | password-protected |
| Trust | `field_audit`, `verify_live`, 28 test suites, `profile_view` | night rounds every 2 h |

## Partly there

* **Insights** exist in three places that do not share a register: Today's "Do now"
  (`today_view.summary`), Management's discoveries (`management_view.discover`) and the 3D's
  problems (`floor_intel.problems`). None keeps an issue's history or a status.
* **Building health**: `floor_intel.health` has utilization, energy and data per floor;
  maintenance is "not connected"; no campus view, no trend.
* **What-if**: the 3D's simulator covers seats (new staff, moves, closing part of a floor);
  no energy or tariff scenarios.
* **Assets**: `maintenance.register` lists every 3D asset with its ID; maintenance fields
  are empty (no records exist; Odoo not connected). AC units have room, count, tons, and
  run time from the ledger.

## Missing

* An issue register with statuses, owners, history and an audit trail (Phase 1, 4).
* Maintenance history, complaints, service dates (no source in the system: Odoo access
  and an API key are needed; nothing may be invented).
* Monthly and quarterly reports; PDF/spreadsheet export of them.
* Role-based access beyond passwords; named sign-in.

## Reuse for each phase

1. **AI Facility Manager**: `floor_intel.build` (problems, recommendations, health),
   `week_ledgers` (recurring seen waste), `live_ac` + the graded rooms (waste now),
   `meters_view.daily_units` (meter anomalies), `meeting_rooms` verdicts, `alerts_log.csv`
   (time to switch off), the heartbeat and room states (monitoring).
2. **Asset intelligence**: `maintenance.register`, `ac_units.yaml`, the ledger's run hours.
3. **3D control centre**: `twin_rooms.js` intelPanel and the room panel; the issue register
   to highlight rooms.
4. **Action centre**: the issue register (Phase 1) grows assignment, due dates and SLA;
   Odoo behind an adapter once access exists.
5. **Simulator**: the 3D what-if plus the ledger and tariffs.
6. **Reports**: `weekly_report`, `savings`, `ledger_data`.

## Risks

* **Shared state on the hosted page**: the dashboard's database role reads; it writes only
  meter readings. Statuses kept by the dashboard live on the laptop (`issues/`) until an
  administrator adds a table and a narrow grant (never widened by the code).
* **One laptop** runs the loop; `watchdog.py` is ready but not scheduled.
* **xvr3 offline** since 2 Dec: 9 rooms at 140-H unwatched.
* **The AC estimate** for unread units (`ac_duty` 0.5, one day's fit) runs high against a
  meter: any rupee figure from it is labelled an estimate.
* **People data** is confidential from staff: nothing employee-related enters the new
  modules beyond what exists, and the energy edition hides it.
