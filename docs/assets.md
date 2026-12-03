# Asset intelligence (3 Dec 2026)

Phase 2 of the product master prompt ("Predictive Maintenance & Asset
Intelligence"). The **Assets** tab is in both campuses' rows, after
"Savings & peak".

## What it shows

1. **A headline.** The AC rooms, how many need a look, the units a camera
   reads, the rooms that can be scored, and the assets in the 3D's register.
   Maintenance history reads "not connected (Odoo), never made up".
2. **Air conditioners by attention.** Each card shows:
   * the room, floor and zone;
   * its units and tons;
   * whether it runs now;
   * each unit a camera reads, by its survey label, with what is read (its
     display, louvre, flap, front outlet or indicator light) and the
     recorder and channel;
   * the score bar and its four factors, each with its points, its measured
     value and why it counts;
   * its use (hours seen running, kWh measured, hours its state was read);
   * its IDs in the 3D.
3. **Not scored.** Rooms no camera reads, or whose state was read too few
   hours. They are "unknown, never fine", with the ledger's assumed kWh
   tagged as an estimate.
4. **Energy assets.**
   * The solar array: 63.85 kW, since 1 Oct, in full from 1 Nov.
   * The campus's meters: label, what they cover, sanctioned load, behind
     solar, and their usual day.
   * Never an account or serial number.
5. **The register.** Every asset in the 3D (`maintenance.register`) as a
   table, filtered by type, with a CSV download. The maintenance fields read
   "not connected (Odoo)".

## The attention score

The score is rule-based, over what a camera measured, and every factor is
shown with its points. It is **not a failure prediction**: the system has
no failure or service history to learn one from.

| Factor | Points | Why |
|---|---|---|
| Run hours a day, for each read unit | 14 h+ → 30; 9 h+ → 15 | filter and coil service follows run hours |
| Share of its energy between 23:00 and 07:00 | 25%+ → 20 | running while the building is closed |
| Days on 23 h or more | 10 each, at most 30 | a compressor that never rests |
| Hours a day cooling an empty room | 2 h+ → 20 | wear with nobody served |

50+ is high, 25+ is medium. The Facility Manager lists high as a medium
issue and medium as a low one ("Inspect the AC: …", `assets_to_inspect`).

**When it is scored.** A score is given only where all of these hold:
* a camera reads the unit;
* there are 3+ whole days of data;
* the unit's state was read 12+ hours a day on average;
* the room is not cooled on purpose (alerts "never").

Otherwise the card says why there is no score.

**What it cannot count.** There is no source in the system for these, so
they are listed as unavailable:
* age (no install date);
* service, repair and complaint history (Odoo);
* electrical and refrigerant readings (no sensors).

## The data

| What | From |
|---|---|
| Room, floor, units, tons, rated kW | rooms.yaml (`ledger_data.rooms_frame`) |
| Units a camera reads, by label | ac_units.yaml, read as YAML (not through ac_detect: no OpenCV on the hosted page); `also:` blocks count, `infrared:`/`colour:` blocks are the same units again |
| Run hours, kWh, empty hours, night share | the AC ledger's last whole days (`week_ledgers`), today so far left out |
| How long the room was watched and its unit read | new on 3 Dec: `energy_rooms.room_day`'s `room_seen_h` and `ac_read_h` (`watched_h` was already the loop's hours) |
| Running now | the loop's latest pass |
| 3D IDs | `maintenance.register` (cached an hour) |

Two things about the run hours:
* **Unit-hours** are the measured kWh divided by the rated kW × `ac_duty`,
  which gives each read unit's hours.
* **Night share** comes from the read units' rupees between 23:00 and 07:00
  at the off-peak rate. These hours are all off-peak, so rupees convert back
  to kWh exactly.

## Code

`asset_intel.py` is pure. The dashboard side is in `rooms_dashboard.py`:
`cached_unit_book`, `cached_asset_register`, `asset_profiles`,
`energy_assets` and `show_assets`. Tests: `test_assets.py`.

## Checked on 3 Dec, 22:30 (real data)

**140-H**
* 21 AC rooms and 46 units; a camera reads 13.
* 2 rooms can be scored:
  * Admin Room: 35, medium. It runs 11.1 h a day and cools an empty room
    3.3 h a day.
  * Mosque: 0.
* Reception, Marketing, AutoOS, Basement and Prompt Cafe have their state
  read only 4–7 h a day (louvres in the dark), so they are not scored.
  That is said on each card.

**141-C/D**
* 36 AC rooms; 141-C Cafe is scored (0).

**Page checks**
* At phone width there is no sideways scroll.
* The register table and the CSV button are there.
* Cold load 11 s; warm 1.9 s.
* Hosted mode (no progress.yaml) draws without a warning.
