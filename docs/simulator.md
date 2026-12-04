# Scenario simulator (3 Dec 2026 night)

Phase 5 of the product master prompt. The "Simulator" tab is after Assets
in both campuses' rows. Every result sits under the banner **SIMULATION —
NOT ACTUAL BUILDING DATA**. Nothing is written anywhere: `simulator.py` is
pure, and `test_simulator.py` checks that it holds no `open(`, database or
Streamlit call.

| Scenario | Baseline (recorded) | How the scenario is worked out |
|---|---|---|
| AC off within N minutes of a room going empty | Every stretch in the last 28 days in which a camera saw a unit running in an empty room (`proof.episodes`; read units, alerts on) | Each stretch is cut to N minutes. The minutes saved are priced at one unit's draw (the room's rated kW × `ac_duty`, the ledger's cautious count) at the off-peak rate. Peak hours would save more. A month is reckoned at the same pace. |
| Tariff change | Each meter's latest K-Electric bill as typed in | The same units at the changed tariff. Taxes and fixed charges are scaled alike, a simplification. With no bill, it says so. It deliberately uses the bills, not the AC estimate (which runs high where no camera reads a unit). |
| N more employees | Each floor's seats needed: the busiest moment 4 days in 5, +15% (`floor_intel`) | Scaled by (headcount + N) / headcount, then set against the floor's seats. Headcount is today's office staff, from the attendance machines. With no headcount, nothing is guessed. Layout and fire routes are not checked. |

## Checked on 3 Dec, 23:40 (real data)

**140-H**
* AC policy at 15 minutes: 120.6 h of AC recorded running in empty rooms
  over 27 days (346 stretches, 7 rooms). Under the policy: 61.7 h.
* Saving: about Rs 2,486 a month. The largest share is Admin Room, about
  Rs 1,150.
* Tariff +10% on the October bills: Rs 14.6 lakh becomes Rs 16.1 lakh, a
  difference of about Rs 1.46 lakh a month.
* 20 more employees: no floor runs short.

**141-C/D**
* AC policy: about Rs 980 a month (5 rooms).
* No bill is typed in for its meters, and the page says so.
