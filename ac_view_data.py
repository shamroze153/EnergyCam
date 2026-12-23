"""The page's side of ac_view (21 Dec): where the act-now pictures are kept
and which are fresh enough to show. Pure (json and datetime only), so the
hosted dashboard reaches no camera code (test_dashboard: requirements.txt
must cover every import it reaches, and cv2 is not on the hosted page)."""
import os

CODE = "_ac_view"
LOCAL = os.path.join("progress", "ac_view.json")
FRESH_MIN = 30           # the page shows a picture no older than this
WASTE_CODE = "_waste_view"  # the most wasting rooms' (waste_view.py, nightly)
WASTE_LOCAL = os.path.join("progress", "waste_view.json")


def fresh(data, now_ts, within=FRESH_MIN):
    """{room: (base64 JPEG, "HH:MM")} of the pictures no older than
    `within` minutes at `now_ts` (seconds since the epoch)."""
    from datetime import datetime
    out = {}
    for room, v in ((data or {}).get("rooms") or {}).items():
        try:
            at = datetime.fromisoformat(v["at"])
        except (KeyError, TypeError, ValueError):
            continue
        if at.tzinfo is None:
            continue
        age = (now_ts - at.timestamp()) / 60.0
        if -5 <= age <= within and v.get("jpg"):
            out[room] = (v["jpg"], at.strftime("%H:%M"))
    return out
