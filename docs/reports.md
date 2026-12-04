# Reports (3 Dec 2026 night)

Phase 6 of the product master prompt. The "Reports" tab is after Simulator
in both campuses' rows.

**Periods.** Yesterday, the last 7 days, last month, this month so far, and
last quarter. Each is set against the period before it of the same length
(a month against the month before).

**Downloads.** Excel (`wa_xlsx`, standard library) and PDF (reportlab, now in
`requirements.txt`).

## Sections

| Section | From | Source tag |
|---|---|---|
| Electricity | The meters' units in the period (readings typed in, the days read out of the period's days), CO2 at the IFI factor, and the bills that end in it | METER |
| Air conditioning | The AC ledger over the period's whole days, for periods up to 31 days: all units (ESTIMATE), measured by a camera (CAMERA), seen running in empty rooms (CAMERA) with the top rooms. Also the alerts closed, with the median minutes to off. | ESTIMATE / CAMERA / HISTORY |
| Issues and work orders | The issue register's logs: issues found, resolved and verified, work orders made, and what is open now. It is one register for both campuses and began on 3 Dec. Office laptop only. | SYSTEM |
| Facilities complaints | The WhatsApp register: complaints opened and resolved in the period (median hours), jobs done, and complaints by trade. Office laptop only. | HISTORY |
| Assets (now) | The Assets tab's figures | CAMERA |
| Building health (now) | The AI Facility Manager's dimensions; maintenance is unavailable | SYSTEM |

## What it does not do

* **A quarter's AC ledger.** It would mean reading 90 days of events and
  working them out day by day. The report says so, and leaves the AC to the
  quarter's months.
* **Filling in missing figures.** A section with no data says so ("no
  reading in this period"). Nothing is filled in.

## Checked on 3 Dec 23:50 (real data, 140-H, last 7 days)

**Meters**
* 1,762 units in all, about 798 kg CO2.
* First floor + cafe: 788 units, 27% below the week before.
* Ground floor + basement: 974 units, 2% above.

**AC**
* All units: Rs 1.43 lakh (an estimate).
* Seen running in empty rooms: Rs 1,864. Admin Room is the largest share,
  Rs 743.

**Register**
* 29 issues open, across both campuses.

**PDF**
* A PDF is made (`test_reports.py`).
* Its look was not checked by eye: the check was stopped when the page was
  opened in the browser pane.
