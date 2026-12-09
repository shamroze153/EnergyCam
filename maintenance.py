"""The asset register, ready for maintenance (3 Dec).

Every 3D place's assets with the IDs the 3D already uses (twin_rooms:
room ID + asset key, e.g. 140H-GF-EN-AC-01), its floor and type -- and the
maintenance fields Odoo will fill (status, open complaints, complaint and
repair history, downtime) left empty and said so: "not connected (Odoo)".
No maintenance record is ever made up here; when the Odoo integration
exists, it fills these fields by asset_id.

An asset listed from its room's cameras is "seen in its cameras"; a place's
typical assets (a 141 office's split ACs and screens, drawn by its kind
until its cameras are surveyed) say so.

    python maintenance.py [140-H|141-C/D] > register.csv
"""
import csv
import sys

import floor_intel as fi
import twin_rooms as trm

TYPES = {"AC": "Air conditioner", "LT": "Lighting", "TV": "Display",
         "PC": "Computers", "MN": "Monitors", "DR": "Door",
         "IC": "Intercom", "CF": "Coffee machine", "TS": "Turnstile",
         "AT": "Attendance machine", "GB": "Guard booth", "PR": "Printer",
         "WD": "Water dispenser", "FR": "Fridge", "KT": "Kitchen",
         "SR": "Server rack", "UP": "UPS", "GS": "Generator"}
FIELDS = ("room_id", "room", "campus", "floor", "asset_id", "asset",
          "asset_type", "count", "source", "maintenance_status",
          "open_complaints", "complaint_history", "repair_history",
          "downtime_h", "maintenance_source")
NOT_CONNECTED = "not connected (Odoo)"


def register(campus="140-H"):
    """One row an asset of the campus's 3D places, maintenance fields None."""
    rows = []
    for p in trm.campus_rooms(campus):
        seen = p["name"] in trm.ASSETS
        for key, name, count, _watts, _basis in trm.assets_of(p):
            rows.append({
                "room_id": p["id"], "room": p["name"], "campus": campus,
                "floor": fi.floor_name(p.get("level", 0), campus),
                "asset_id": "%s-%s" % (p["id"], key), "asset": name,
                "asset_type": TYPES.get(key[:2], "Other"), "count": count,
                "source": "seen in its cameras" if seen else
                          "typical for its kind (%s), not yet surveyed"
                          % {"openoffice": "office"}.get(
                              p.get("plan_kind") or p.get("kind"),
                              p.get("plan_kind") or p.get("kind") or "place"),
                "maintenance_status": None, "open_complaints": None,
                "complaint_history": None, "repair_history": None,
                "downtime_h": None, "maintenance_source": NOT_CONNECTED})
    return rows


def main(argv=None):
    args = sys.argv[1:] if argv is None else argv
    campus = args[0] if args else "140-H"
    w = csv.DictWriter(sys.stdout, fieldnames=FIELDS, lineterminator="\n")
    w.writeheader()
    for r in register(campus):
        w.writerow({k: ("" if v is None else v) for k, v in r.items()})


if __name__ == "__main__":
    main()
