# Maintenance integration readiness (3 Dec 2026)

`maintenance.py` is the asset register the Odoo integration will fill. It
uses the IDs the 3D already shows, so a ticket, the 3D and the AC ledger all
point at the same asset.

| Field | Today | From Odoo (when connected) |
|---|---|---|
| room_id | the 3D place ID (`140H-GF-EN`, `141-L0-02`) | location |
| room, campus, floor | rooms.yaml / the 3D | -- |
| asset_id | room_id + key (`140H-GF-EN-AC-01`) | `maintenance.equipment` (serial or reference) |
| asset, asset_type, count | the 3D's asset list | equipment name and category |
| source | "seen in its cameras" or "typical for its kind, not yet surveyed" | replaced by the register's own record |
| maintenance_status | empty, "not connected (Odoo)" | open request's stage |
| open_complaints, complaint_history | empty | `maintenance.request` (corrective) |
| repair_history | empty | closed requests: dates, what was done |
| downtime_h | empty | request open -> close |

Rules:
* No maintenance record is ever made up. Until Odoo is connected every
  maintenance field is empty and the 3D says "not connected"; Building
  Health's maintenance dimension says "Data unavailable".
* A ticket opened by the closed-loop AC alert (alerts.py) will carry the
  room's AC asset_id, so the camera's "switched off" closes the same asset's
  request.

What is needed to connect: an Odoo API key with read and create rights on
Maintenance (Shamroze), and one mapping run of `python maintenance.py` per
campus to match the register's asset_id to Odoo's equipment.

    python maintenance.py 140-H > register_140H.csv
