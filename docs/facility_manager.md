# AI Facility Manager (3 Dec 2026)

Phase 1 of the product master prompt ("Digital Workplace — Product Evolution &
Implementation"). The "AI Facility Manager" tab sits second in both campuses'
rows, beside Today. Today says what to do this minute. This tab says what to
fix, and why, with the evidence behind each issue.

## What the page shows

1. **A headline.** It gives the number of issues needing attention (critical,
   high or medium) and how many more are for review (low). Under it come the
   rupees a month and whether monitoring is reduced.
2. **Freshness chips.** These show the last pass, the rooms answering, the
   AC units a camera reads, and where statuses are kept.
3. **The top 5 issues.** They are ranked by severity, then rupees a month.
   Each card shows:
   * where it is, and the period;
   * why it matters;
   * the evidence, each line tagged with its source;
   * what to do, and whose job it is;
   * the confidence, and the reason for it;
   * its history from the register.
4. **Cost-saving opportunities.** Rupees a month, from camera-read units
   only.
5. **The remaining issues by category.** Monitoring, Energy, Operations,
   Workplace, Data quality.
6. **Building health, dimension by dimension.**
   * Monitoring: the rooms answering.
   * Energy: of the AC kWh a camera measured, the share used with people in.
   * AC read by a camera.
   * Maintenance: "unavailable, not zero".
   * No overall score is made up.
7. **Since yesterday.**
   * From the register: new, no longer seen, still open.
   * The AC seen cooling empty rooms today, against yesterday up to the same
     clock.
8. **Recommended actions by owner.** Each action is listed once, with the
   places it applies to.
9. **Resolved or dismissed issues.** Folded away.
10. **How this is worked out.**

## Code

| File | What |
|---|---|
| `facility_manager.py` | The rules (pure: no Streamlit, no database), the ranking, the briefing and its HTML |
| `issue_register.py` | Each issue's history and status, `issues/register.json` on the laptop (git-ignored) |
| `rooms_dashboard.fm_issues` | Gathers the inputs from what the other pages already work out; each source is tried on its own |
| `rooms_dashboard.show_facility_manager` | The page, and the status form behind the management password |
| `test_facility_manager.py` | 72 checks: every rule, the ranking, the page's escaping, the register |

## The rules

Each rule is deterministic, a fixed calculation over the system's own
figures. Nothing is generated text, and nothing is guessed.

| Kind | Severity | When | Sources |
|---|---|---|---|
| `loop_silent` | critical | No pass for 15+ min. Nothing else about "now" is said. | SYSTEM |
| `recorder_down` | high | Two or more rooms seen by that recorder alone, all silent. A room with a camera on another recorder too is counted apart. `watch: false` rooms are ignored. | SYSTEM |
| `rooms_silent` | medium; high after 6 h | Other rooms whose cameras did not answer. Never counted as empty. Private hours are never "silent". | SYSTEM |
| `ac_waste_now` | high; critical at Rs 50+ an hour | Empty past its wait, a unit a camera reads running, alerts on, not private. | CAMERA, ESTIMATE (Rs an hour) |
| `ac_waste_recurring` | medium; high at Rs 3,000+ a month | Seen waste on 2+ of the last whole days, Rs 20+ a day on average. Today so far never counts. Each issue is enriched with the closed-loop log (e-mails, median minutes to off). | HISTORY, CAMERA |
| `hot_room` | medium | People in, the unit read off (the grade "Cool"). | CAMERA |
| `meters_unread` | medium | No reading today, after 12:00. | METER |
| `meter_anomaly` | medium | The last period's units a day under 60% or over 140% of the meter's median of up to 14 periods before it. Needs 6+ periods of 12+ h. | METER |
| `space_*` | medium (shortage, near capacity); low (others) | The 3D's `floor_intel.recommendations`, with their own evidence and confidence. | HISTORY, SHEET, ESTIMATE |
| `meeting_*` | medium (too small, in demand); low (too big, rarely used, used alone) | `meeting_rooms.verdict` over the last working days. | HISTORY, SHEET |
| `unread_ac` | low | The three rooms with the most AC kWh assumed (no camera reads the unit), 5+ kWh a day. | CAMERA, ESTIMATE |
| `night_jobs` | low | Last night's steps not done (`people/night_jobs_last.json`, laptop). | SYSTEM |
| `attendance_stale` | low | The machines' export is 14+ h old. Only where people data is shown; never in the energy edition. | SYSTEM |

Severity and source tags are in the code as constants (`SEVERITY`,
`SOURCES`). The thresholds are module constants too (`WASTE_LEAST_RS`,
`METER_HIGH`, and so on).

## Data trust

* Rupees appear only where the ledger supports them. Waste counts only units
  a camera saw running in an empty room. The all-units estimate is never
  shown as waste.
* A room whose camera did not answer is unknown, never empty.
* A room in its private hours (the 141 gym, 15:00–20:00) is never
  "not answering" and never opened.
* No individual appears anywhere. The issues are about rooms, units, floors,
  meters and the system. The rules use no employee data. The attendance line
  says only how old the export is.
* No maintenance record is invented: maintenance health reads "unavailable".

## The register (statuses and history)

`issues/register.json` holds one entry per issue key. The key stays the same
across days, so an issue seen again is the same issue with one more day.

* **Statuses.** open / reviewed / assigned / resolved / dismissed, set on the
  laptop's page behind the management password (`MANAGEMENT_PASSWORD`, else
  `PROGRESS_PASSWORD`). One issue at a time; it saves only on the button.
* **Audit trail.** Every change is logged: when, by whom (the name typed;
  there is no named sign-in), from what to what, and the note.
* **A resolved issue seen again on a later day** opens again and says
  "seen again". A dismissed issue stays dismissed.
* **History counts only the days the page was opened** ("on 3 of the last 4
  days checked"). A day nobody looked is never read as a day the issue was
  absent.
* **The evidence carries its own data-derived history**, for example "seen
  on 4 of the last 6 whole days" from the ledger.

## Facility Action Centre (Phase 4, 3 Dec night)

The register carries an issue from detection to verification:

    open (detected, recommended) -> approved -> assigned (work order)
    -> resolved -> verified        (or dismissed; reviewed is a note)

**Approval level** (`issue_register.level`):
* Critical: a critical issue.
* High-cost: Rs 5,000 or more a month at stake.
* Operational: high or medium.
* Informational: low.

Critical and High-cost cannot get a work order before "approved".

**Work order.** "Assigned" needs somebody to assign it to. It gives:
* a number (`WO-00001`, kept for ever);
* a due date by severity: critical 1 day, high 2, medium 5, low 14.

A work order past its due date shows as overdue.

**Verification is the data's** (`issue_register.verify`):
* A resolved issue the rules have not found again on 3 days the page was
  opened is verified, logged by "system".
* Found again (after resolved or verified), it reopens and says so.

**Odoo.** Not connected. `odoo_rows` writes the open work orders in Odoo's
maintenance-request fields as a CSV download ("not sent"), for an
administrator to import. No ticket is created or claimed.

**Where it shows.** The AI Facility Manager tab, under the issues: the
stages as counts, the open work orders with due dates and overdue, how many
wait for approval, and the CSV. The status form shows the issue's level, its
work order and due date, and refuses what the rules refuse (with the reason).

## 3D control centre (Phase 3, 3 Dec night)

* **"Issues & assets" view.** The 3D's tenth view. Places are coloured by
  their worst open issue (critical, high, medium, low), and an AC to inspect
  (attention medium or high) shows in purple. The side panel lists the
  floor's places with issues, their AC attention and their WhatsApp jobs.
* **Room card.** A room's card has a new "Operations" section:
  * its open issues: severity, why, what to do and whose job;
  * its AC's attention score and factors;
  * on the office laptop only, its maintenance history from the facilities
    WhatsApp groups.
* **Data.** `rooms_dashboard.twin_ops`. A place made of several loop rooms
  gathers its members'. On the hosted page there is no history: the messages
  carry names.
* **Checked.** On the laptop's page (3 Dec 23:15) through its HTML: Ground
  floor shows 4 rooms with open issues. Admin Room has high, 3 issues and AC
  attention 35; Reception has medium and 6 WhatsApp jobs. Not checked: the
  hidden browser pane does not redraw the 3D, so the colours themselves were
  not seen.

## Dependencies (not done, and what each needs)

1. **Statuses on the hosted (phone) page.**
   * The dashboard's database role reads, and writes only meter readings, so
     the hosted page shows every issue as open. It says the statuses are
     kept on the office laptop.
   * Sharing them needs a table and a narrow grant from an administrator.
     That widens a grant, so it is Shamroze's decision. The code never does
     it.
2. **A history that does not depend on the page being opened.**
   * Today only the laptop's page records days. Possible fix: the night job
     records the day's issues.
   * That is a follow-up: it needs the dashboard's gathering outside
     Streamlit.
3. **Maintenance and asset history.**
   * There is no source in the system. Odoo access and an API key are
     needed (Phase 2 and 4).
4. **Meter anomalies.**
   * These come from typed readings, and a typo looks the same as an
     anomaly. The issue says so in its confidence.

## Checked on 3 Dec, 22:00 (real data)

**140-H**
* Admin Room's AC was seen cooling it empty on 6 of 6 whole days: about
  Rs 3,407 a month.
* Recorder xvr3: none of its 8 rooms answering since 2 Dec 10:36. Its
  ninth room, "XVR 3 unused channels", is `watch: false`.
* The rupees come from the same ledger (`week_ledgers`) that the Overview's
  "Every room, every day" reads, so the two pages cannot disagree.

**141-C/D**
* 141-C Cafe: Rs 771 a month.
* Near-capacity rooms, and the floors' excess seats.

**Page checks**
* The status form was tested headless on a copy of the register: an empty
  assignee is refused; "reviewed" is saved with its log line; the register
  was put back.
* The phone width (375 px) has no sideways scroll.
* Cold load 37-40 s (every cache empty, the meeting rooms' 21 days and the
  3D's intelligence included; shared with the Desks and 3D tabs); warm
  5-7 s.
