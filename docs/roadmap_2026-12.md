# EnergyCam roadmap, December 2026

As of 3 Dec 2026. Within each section, items are ranked by value per rupee and per hour of work. Prices are Pakistani retail listings found in December 2026, without labour.

## Top 5 next steps

1. **Measure and show our own accuracy** (A1): a weekly labelled sample, a confidence badge on every number, a faster counting pass. Rs 0, ~5 days.
2. **Close the loop on what cameras already see** (B1-B3): a ticket or message when a camera-read unit runs in an empty room, closed when the camera sees it off. Rs 0, ~5 days.
3. **Read the meters automatically** (A2), and the solar inverter's own data. Rs 18,000-52,000 a meter plus an electrician; ~3 days.
4. **Meter the costliest units no camera reads** (A4): 5 as a pilot, then 28. About Rs 190,000-250,000 with IR controllers.
5. **Write the DPIA, privacy notice and retention schedule for employee face recognition** (C1, C4). Rs 0, 2-3 days with HR.

## Where we stand

Occupancy checks, from the `verify.txt` summary in every `field_audit_*.zip` (85 rounds) and `cycles.csv` (5,552 passes since 12 Nov):

| Period | Rounds | Room checks | MISSED | GHOST | Page agrees | Office-hours pass (median) |
|---|---|---|---|---|---|---|
| 17-21 Nov | 33 | 4,046 | 8 | 71 | 98.0% | 253 s |
| 24-25 Nov | 17 | 2,088 | 4 | 49 | 97.5% | 326 s |
| 26-30 Nov | 14 | 1,714 | 4 | 63 | 96.1% | 386 s |
| 1-3 Dec | 21 | 2,540 | 8 | 115 | 95.2% | 442 s |
| All | 85 | 10,388 | 24 (0.23%) | 298 (2.9%) | 96.9% | |

"Page agrees" = neither MISSED nor GHOST (FAINT, PASSING, FOLLOWING and DRIFT are not faults in `verify_live.py`).

* MISSED (somebody in a room the page calls empty) holds at 0.2-0.3%. GHOSTs track pass length: faults were 2.4% of checks when a pass took up to 260 s, 4.1% at 300-400 s, 6.4% above 400 s; the night log settles most as "the loop a pass behind". Rounds outside office hours rose too (1.6% to 4.1%) with passes unchanged, so part of the drift is unexplained. (3 Dec: a recorder off the network no longer slows every pass -- `room_loop.recorder_down` -- the night's first passes went from 336 s to 236 s.)
* `verify_live.py` re-runs the loop's own detector: it finds staleness and objects, never the detector's blind spots.
* 93.2% of minutes since 12 Nov had a pass within 20 minutes (gaps: ~15 h on 17-18 Nov, 7 h with the laptop asleep, 4.5 h with the camera cable out).
* AC (`rooms.yaml`, `ac_units.yaml`): of 131 surveyed units, 24 are read by a camera (18%; 25 calibrated, one set unread), 24 more are in view but unreadable so far, and 83 are in no camera's view, 26 of them where no camera watches. About a quarter of 140-H's ~75 tons is read.
* Meters: 140-H's two meters and the solar inverter are typed in daily (65 readings by 3 Dec); 141-C/D has no meter in the system. On 1 Dec the assumed AC figure for 140-H's first floor and cafe exceeded that floor's whole meter (`HANDOFF.md`). Since 3 Dec waste and savings count only units a camera reads, on every page and in the Monday mail.

## A. Measure more, more accurately

**A1. Our own accuracy, measured and shown.** Rs 0; ~5 days, then 10 minutes a week.
* *Measures:* 50 random room-minutes a week, stratified by campus, hour and zone (office hours and AC rooms oversampled; never the gym in its private hours), labelled on the laptop one at a time and compared with what the loop recorded for that minute. Monthly, each calibrated unit's kept frames replayed against the eye, as on 26 Nov.
* *Gains:* "agrees with itself 95-98%" becomes "right X% ± 2.5 points" against human eyes (rolling 30 days, 200 labels). Every number gets a badge (measured, typed or estimated) and its last measured accuracy, beside the presence figures already measured (desk naming 86% right at the bar in use, 5-fold on 69 desks). Taking face and desk work out of the counting pass removes the slower-pass part of the rise (office-hours faults went from 2.3% to 7.3% as the pass grew from 253 s to 442 s).
* *Who:* us; one Facilities person labels. Frames stay on the laptop and are deleted after labelling.

**A2. Meters read automatically.** Rs 18,000-52,000 a meter; ~3 days.
* *Measures:* a three-phase meter on each incoming supply: Modbus RS485 (Eastron SDM630, ~Rs 52,000) read every minute through a USB adapter on the loop machine, or Wi-Fi (~Rs 18,150) where cabling is hard; later, one per distribution board. The solar inverter read through its own portal API or Modbus TCP.
* *Gains:* 15-minute kWh instead of one typed figure a day; peak hours (18:30-22:30) measured, not "a rough split"; night base load; the assumed `ac_duty` (0.5) fitted against a meter; 141-C/D metered at all.
* *Who:* Admin buys; an electrician fits them after hours; IT only for Modbus TCP; the solar installer opens the inverter's data.

**A3. Lights left on, from camera brightness.** Rs 0; 1-2 days.
* *Measures:* a camera in infrared (a grey picture) sees a dark room; colour and bright after sunset means lights on. `ac_config.detect_light_mode` and `ac_detect.is_infrared` already tell them apart. Write `lights` per room per pass; show "lights on, nobody in" after hours; add it to B2.
* *Gains:* new data from frames already fetched; check it on kept frames first (glass rooms lit from a corridor need a rule).
* *Who:* us.

**A4. AC state where no camera reads.** About Rs 3,000-9,000 a unit; 3-5 days.
* *Options, best value first:* (1) the office boy's one-tap list, approved for later: "switched off / was already off" for an emptied room (Rs 0; records the action, not the state). (2) A Wi-Fi breaker with energy metering per unit: on/off and kW, Rs 5,450-6,999. (3) A supply-air temperature sensor: cooling or not, no electrician, Rs 2,800-8,800. (4) One IR controller per room, Rs 3,500-5,000: the only option that switches units off; IR is one-way, so pair it with (2) or (3). (5) The units' own Wi-Fi: inverter units only (5 of 57 at 140-H). Not proposed: reading outdoor condensers by camera (non-inverter compressors cycle while the unit is on).
* *Rooms first:* the three highest estimated peak-hour AC costs in the 11-17 Nov weekly report, none camera-read: 140-H Room 18 (5 units), 141 Room 11 (5), 140-H Room 17 (4). Then 140-H's Prompt Cafe (three unread units) and Creative Room (2), 141 Room 6 (4) and the five 141-D Squat Wolf rooms (5): 28 units in 11 rooms. At rated power (1 kW a ton, Rs 67 off-peak) Room 11 costs ~Rs 470 a running hour, Rooms 17 and 18 ~Rs 335. Pilot 5 units for two weeks beside a camera-read unit (~Rs 31,000-40,000).
* *Gains:* "unknown" or "assumed" becomes measured in the costliest rooms, and the AC model is fitted to real kW.
* *Who:* Admin buys; an electrician (one circuit per unit); IT for 2.4 GHz Wi-Fi or a Zigbee coordinator. Prefer devices that report locally, not only through a vendor cloud.

**A5. Temperature and comfort.** Rs 2,800-8,800 a sensor; 2 days.
* *Measures:* a sensor per main room at desk height (A4's supply-air sensors double for it), replacing "not measured". Server rooms first: the UPS room and both data centres are cooled round the clock, and a high-temperature alarm protects equipment. Outdoor temperature from a free weather API, for cooling degree days.
* *Gains:* over-cooling and comfort complaints shown with evidence; months compared fairly across weather (C10).
* *Who:* Admin buys; Facilities places them; IT for Wi-Fi or Zigbee.

## B. New uses of what already exists

Always: rooms and teams only, never a ranking of people; the 141 gym never opened 15:00-20:00 (those hours show as private, not empty); no camera picture in any message or ticket.

| # | Use | Data | Missing | Build | Effort | Value |
|---|---|---|---|---|---|---|
| B1 | Ticket when "AC on, nobody in" lasts N minutes | camera-read units, occupancy (`energy_rooms` `seen_waste_*`) | Odoo API key; a ticket owner | `odoo_tickets.py` from the loop's publish: open after the room's `empty_after_minutes`, close when the unit reads off, log time-to-off | 2-3 days | savings realised, and the "record of somebody acting on an alert" `rooms.yaml` asks for |
| B2 | Guard's after-hours alert: AC, lights, people | read units, A3, night counts | a channel (Telegram or SMS) | a sender beside `alerts.deliver`; one list per round, one-tap acknowledge | 1-2 days | night waste stopped the same night |
| B3 | Daily digest, 08:30 | `today_view` | reliable mail: the 30 Nov Monday mail failed twice (SMTPServerDisconnected); since 3 Dec a dropped connection is retried on port 587 | a mail service with delivery reports | 1 day | reaches people who never open the page |
| B4 | Emergency headcount per floor | the latest pass's counts | a muster plan | a printable page: people per floor, the pass's age | 0.5 day | safety |
| B5 | AC schedule per room from real arrival and leaving | `day_story.visits` / `story` over 20 working days; `energy_rooms.unit_spans` | A4 for unread rooms | `ac_schedule.py`: P10 first arrival, P90 last leave per weekday; suggested on/off; minutes run outside it | 2 days | timer or IR schedules Facilities can set |
| B6 | Close a floor on quiet days | people per floor (`floors_view.usual_days`), free desks (`seating.yaml`) | a per-floor meter (A2); a management decision | `floor_close.py`: days a floor's peak fits in the other floors' free desks, and the rupees of its measured kWh on those days | 2 days | possibly the largest single saving |
| B7 | AC service by run-hours | read units' running minutes | service dates and asset numbers; A4 | `ac_service.yaml`; "service due" on Today and a B1 ticket | 1-2 days | clean filters cut AC energy use 5-15% (US DOE) |
| B8 | Meeting rooms: use, right size, no-shows | counts in the 10 meeting rooms | seats per room; bookings (calendar access, IT consent) | built 3 Dec (`meeting_rooms.py`, the Desks tab): use, meetings a day, usual group, how many at once; next: group size against seats, then booked-but-empty after 15 minutes: ask, release | 4 days | rooms freed, fewer empty rooms cooled |
| B9 | Cafe, prayer and parking peaks | counts; cars (the detector's car class, unused today) | nothing | 15-minute weekday profiles: staggered lunch, the mosque cooled before prayers, parking full times | 1-2 days | comfort and service |

## C. International level: what a buyer will expect

- [ ] **C1. DPIA and privacy notice for face recognition.** Identifying workers by face is special-category biometric data (GDPR Art. 9). Expected: a DPIA before processing, a necessity case, an alternative for staff who object, a written notice, retention limits, human review of matches and accuracy checked across groups (UK ICO); in 2024 the ICO stopped an employer's facial-recognition attendance monitoring. The EU AI Act makes AI that monitors or evaluates workers high-risk and bans emotion recognition at work: stay "presence", never productivity or mood.
- [ ] **C2. "How we measure" page.** Each number's source (camera, meter, typed, estimated), accuracy (A1), confidence and last check, linked from its tile.
- [ ] **C3. CO2e with a source.** `rooms.yaml`'s 0.45 kg/kWh is unsourced. The IFI harmonised dataset gives Pakistan 0.453 kg CO2/kWh for efficiency savings and 0.594 for solar output (v2.0, July 2019; check the 2021 update). Store it per site with source and year; report the footprint (GHG Protocol Scope 2, location-based) apart from avoided emissions.
- [ ] **C4. Data retention.** A written schedule per kind of data (counts, AC states, presence, face templates, pictures), automatic deletion, and a monthly CSV archive of counts.
- [ ] **C5. Site settings in config.** Currency, units, time zone, work week, holidays, tariff and grid factor per site in a `sites.yaml`. Today "Rs" is hard-coded in 120 lines of 16 files, the Karachi time zone in 188 lines of 39, campus names in 63 lines of 17.
- [ ] **C6. Strings in one place.** `strings/en.yaml`, `strings/ur.yaml`, a `t()` helper and right-to-left styles; there is no translation layer today.
- [ ] **C7. Roles and audit log.** Named sign-in (SSO) with roles (viewer, facilities, HR, admin); a log of who opened person-level pages and who changed desk names, readings or calibrations.
- [ ] **C8. Monthly management PDF.** The Monday mail's figures (`ledger_data`, `savings`) for the month; rooms and teams only.
- [ ] **C9. A third site by configuration only.** A site registry, and a test that adds a dummy site and renders every page.
- [ ] **C10. Savings that stand up.** Baseline, weather and solar adjustments; only acted-on savings claimed (IPMVP-style).
- [ ] **C11. Reliability.** The loop on a small PC with a UPS, auto-start and a heartbeat alert; monthly uptime published (93.2% since 12 Nov).

## Envoy, feature by feature (3 Dec)

Envoy's workplace analytics come from badges, bookings and check-ins; ours from the cameras. What Envoy has that we did not, and what we build next from data we already have:

* **Room analytics and right-sizing** -- built 3 Dec as "Meeting rooms" on the Desks tab (B8).
* **Space plan** (Envoy's Strategic Insights): desks needed (the usual busiest moment plus 15%) against desks, how many more hires fit, the quiet weekday, and up to three actions -- repurpose a hardly-used room, move a room's usual people into free desks on a quiet weekday (with the rupees of its read units), add desks where people outnumber them. From `seating.yaml` and the daily held peaks; next.
* **Team attendance patterns** (Envoy's attendance analytics and on-site policy): per department of 5 or more, the share in on each weekday, the weekly trend, days a week people usually come, the share in by 11:00 -- teams only, never a person. From the attendance export; next.
* **Busiest days and hours**: a weekday x hour heatmap for the campus.
* Out of scope without new access: room booking, check-in and auto-release (needs the calendars), desk booking, visitors.

Where EnergyCam already goes beyond Envoy: real presence in every room every few minutes with no badges or bookings; the AC read by the cameras with rupees; the meters, the bill forecast and solar; the time at the desk HR approved; "unwatched is never empty"; the Experiment Lab; the live 3D twin.

## Sources

* Metering breakers: [Onyx, Rs 5,450](https://onyxsmartsolutions.com/?p=16504); [Smarteshop, Rs 6,999](https://smarteshop.pk/product/tomzn-63a-wifi-smart-switch-tuya-energy-meter-kwh-metering-circuit-breaker-timer-with-voltage-current-and-leakage-protection/)
* Three-phase meters: [Digilog Wi-Fi, Rs 18,150, out of stock](https://digilog.pk/products/wifi-electricity-meter-3-phase-100-a-tuya-compatible-smart-energy-meter-with-safety-features-for-home-use-price-in-pakistan); [W11Stop Eastron SDM630, Rs 52,000](https://w11stop.com/meters-and-export-managers/growatt-zero-export-devic)
* IR controllers: [W11Stop, Rs 3,500](https://w11stop.com/mux-life-stx-tt-ir-remote); [Powerhouse Express, Rs 5,000](https://powerhouseexpress.com.pk/products/bluedot-smart-remote)
* Temperature sensors: [Tejar Zigbee, Rs 8,799](https://www.tejar.pk/aqara-temperature-and-humidity-sensor); [Powerhouse Express Wi-Fi, Rs 2,790, discontinued](https://powerhouseexpress.com.pk/collections/vendors/products/okasha-temperature-humidity-sensor)
* Grid factor: [IFI Dataset of Default Grid Factors v2.0](https://unfccc.int/sites/default/files/resource/Harmonized_Grid_Emission_factor_data_set.pdf)
* Biometrics at work: [ICO guidance](https://ico.org.uk/for-organisations/uk-gdpr-guidance-and-resources/employment/monitoring-workers/can-we-use-biometric-data-for-time-and-access-control-and-monitoring/); [ICO enforcement, 2024](https://ico.org.uk/about-the-ico/media-centre/news-and-blogs/2024/02/ico-orders-serco-leisure-to-stop-using-facial-recognition-technology/); [EU AI Act](https://eur-lex.europa.eu/eli/reg/2024/1689/oj)
* Filters: [US DOE, Home Cooling 101](https://www.energy.gov/sites/prod/files/2014/06/f16/HomeCooling101.pdf)
* Envoy: envoy.com (workplace analytics, workplace utilization, Rooms, Desks) and envoy.help (Occupancy Analytics, Strategic Insights, On-site Policy, Space Planning).
