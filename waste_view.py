"""The rooms that waste the most AC, each with a blurred picture, for the chat.

23 Dec 2026 (Shamroze: "bot me bhi daal sakte ho ke konse room sab se zyada
energy waste karte hain, along with picture"). A night job (night_jobs.py):

  * Which rooms: the last seven whole days' rupees of an AC a camera saw
    running with nobody in (ledger_data, as every page has them), the first
    TOP of each campus.
  * Which picture: the newest kept AC frame (frames/ac_keep, three days)
    taken while the room was empty and its unit ran, the unit boxed and
    enlarged. With none of those left, the picture made of it on an earlier
    night (a week at most), else the room as it last stood empty. So never of
    a room somebody was counted in.
  * Blurred by privacy_blur before it is kept or sent, as ac_view's; one whose
    blur fails is dropped. Never a room with private hours, at any hour.

Kept in progress/waste_view.json and the progress_days row "_waste_view",
under yesterday's date, so it never makes a newest day of its own; the row
before it is emptied. The chat's figures are the page's own, worked out when
asked: this holds pictures only.

    python waste_view.py            the pictures, kept and sent
    python waste_view.py --local    kept here, not sent
"""
import glob
import json
import os
import sys
from datetime import datetime, timedelta, timezone

import let_pass
from ac_view_data import WASTE_CODE, WASTE_LOCAL

PKT = timezone(timedelta(hours=5))
KEEP = os.path.join("frames", "ac_keep")
TOP = 8                      # rooms of each campus
KEPT_DAYS = 7                # an earlier night's picture is used this long
SETTLED = 5                  # minutes a room must have been so, either side
LOOKS = 6                    # frames looked at for one with nobody in it
WIDTH, QUALITY = 560, 62     # a phone's chat: about 30 KB


def week(conn, now):
    """{room: rupees} seen wasted over the seven whole days before `now`,
    and the room_events they came from."""
    import pandas as pd
    import ledger_data as ld
    end = pd.Timestamp(now).tz_convert("Asia/Karachi").normalize()
    start = end - pd.Timedelta(days=7)
    pad = pd.Timedelta(minutes=10)
    events = ld.events_between(conn, start.tz_convert("UTC"),
                               pd.Timestamp(now).tz_convert("UTC"))
    beats = ld.beats_between(conn, (start - pad).tz_convert("UTC"),
                             (end + pad).tz_convert("UTC"))
    rooms, a = ld.rooms_frame(), ld.assumptions()
    out = {}
    for k in range(7):
        d0 = start + pd.Timedelta(days=k)
        for r in ld.ledger_for(rooms, events, beats, a, d0.tz_convert("UTC"),
                               (d0 + pd.Timedelta(days=1)).tz_convert("UTC")):
            rs = float(r.get("seen_waste_rs") or 0.0)
            if rs > 0:
                out[r["room"]] = out.get(r["room"], 0.0) + rs
    return out, events, rooms


def chosen(waste, rooms, top=TOP):
    """The `top` rooms of each campus by rupees, private-hours rooms out."""
    out = []
    for _, here in rooms.groupby("campus"):
        names = [r["room"] for _, r in here.iterrows()
                 if waste.get(r["room"], 0) >= 1
                 and not _private(r.get("private_hours"))]
        out += sorted(names, key=lambda n: -waste[n])[:top]
    return out


def _private(v):
    return bool(v) and v == v


def states(events, room):
    """[(time, empty, ac running)] of one room, oldest first."""
    mine = events[events["room"] == room].sort_values("timestamp")
    return [(t.to_pydatetime(), s == "empty", a == "on") for t, s, a in zip(
        mine["timestamp"], mine["status"], mine["ac_state"])]


def stood(rows, at, settled=SETTLED):
    """(empty, running) all through `settled` minutes either side of `at`."""
    lo, hi = at - timedelta(minutes=settled), at + timedelta(minutes=settled)
    before = [r for r in rows if r[0] <= lo]
    if not before:
        return False, False
    held = [before[-1]] + [r for r in rows if lo < r[0] <= hi]
    empty = all(r[1] for r in held)
    return empty, empty and all(r[2] for r in held)


def frames(room, keys, folder=KEEP):
    """[(when, path, key)] of the room's kept AC frames, newest first."""
    slug = "".join(c if c.isalnum() else "_" for c in room)
    out = []
    for rec, ch in keys:
        for p in glob.glob(os.path.join(folder, "*", "*", "%s__%s_ch%02d.jpg"
                                        % (slug, rec, int(ch)))):
            hhmm = os.path.dirname(p)
            day = os.path.basename(os.path.dirname(hhmm))
            try:
                at = datetime.strptime(day + os.path.basename(hhmm),
                                       "%Y-%m-%d%H%M").replace(tzinfo=PKT)
            except ValueError:
                continue
            out.append((at, p, (rec, int(ch))))
    return sorted(out, key=lambda x: x[0], reverse=True)


def shot(frame, marks, blur):
    """The blurred frame, its running units boxed and enlarged, as a small
    base64 JPEG; None when the blur gave nothing."""
    import cv2
    import ac_view
    import closed_view
    out = blur(frame, [b for b, _ in marks])
    if out is None:
        return None
    clean = out.copy()
    for box, _ in marks:
        x1, y1, x2, y2 = (int(v) for v in box)
        cv2.rectangle(out, (x1 - 6, y1 - 6), (x2 + 6, y2 + 6), (0, 0, 255),
                      max(2, out.shape[1] // 480))
    if marks:
        out = ac_view.with_zoom(out, [(clean, b) for b, _ in marks],
                                own=[b for b, _ in marks])
    out = cv2.resize(out, (WIDTH, WIDTH * 9 // 16),
                     interpolation=cv2.INTER_AREA)
    import base64
    return base64.b64encode(closed_view.pack(out, QUALITY)).decode("ascii")


def picture(room, blocks, rows, blur, folder=KEEP, people=None):
    """{"at", "on", "jpg"} of one room: the newest frame of it empty with a
    unit seen running, else the newest of it empty ("on": False), of the
    last LOOKS of those the first with no `people`(frame) in it; None."""
    import cv2
    import night_mail
    bare, tried = None, 0
    for at, path, key in frames(room, list(blocks), folder):
        empty, on = stood(rows, at)
        if not empty or (not on and tried >= LOOKS):
            continue
        img = cv2.imread(path)
        if img is None:
            continue
        marks = night_mail.running_marks(img, blocks.get(key) or {}) \
            if on else []
        if on and marks:
            jpg = shot(img, marks, blur)
            if jpg:
                return {"at": at.isoformat(), "on": True, "jpg": jpg}
        elif tried < LOOKS:
            tried += 1
            if not (people and people(img)):
                bare, tried = (at, img), LOOKS
            elif bare is None:
                bare = (at, img)
    if bare is None:
        return None
    jpg = shot(bare[1], [], blur)
    return {"at": bare[0].isoformat(), "on": False, "jpg": jpg} if jpg \
        else None


def build(names, now, ac_units, events, blur, before=None, folder=KEEP,
          people=None):
    """{"at", "rooms": {room: picture}}; `before`: what an earlier night kept."""
    import ac_detect as ad
    old = (before or {}).get("rooms") or {}
    oldest = now - timedelta(days=KEPT_DAYS)
    out = {}
    for room in names:
        cfg = (ac_units or {}).get(room)
        if not cfg:
            continue
        got = None
        try:
            rec = cfg.get("recorder")
            got = picture(room, dict(ad.blocks(cfg, rec)),
                          states(events, room), blur, folder, people)
        except Exception:                                   # noqa: BLE001
            let_pass.note()             # unblurred is never kept or sent
        was = old.get(room)
        if (not got or not got["on"]) and was and was.get("on") and \
                datetime.fromisoformat(was["at"]) >= oldest:
            got = was
        if got:
            out[room] = got
    return {"at": now.isoformat(), "rooms": out}


def main(argv):
    import psycopg2
    import yaml
    from dotenv import load_dotenv
    import ac_view
    import people_finder
    import privacy_blur
    load_dotenv()

    def connect(name="DATABASE_URL"):
        return psycopg2.connect(os.getenv(name) or os.getenv("DATABASE_URL"),
                                sslmode=os.getenv("DB_SSLMODE") or "require",
                                connect_timeout=15)
    now = datetime.now(PKT)
    conn = connect("DASHBOARD_DATABASE_URL")
    try:
        waste, events, rooms = week(conn, now)
    finally:
        conn.close()
    names = chosen(waste, rooms)
    with open("ac_units.yaml", encoding="utf-8") as fh:
        ac_units = (yaml.safe_load(fh) or {}).get("rooms") or {}
    where = dict(zip(rooms["room"], rooms["recorder"]))
    for n in names:
        if n in ac_units:
            ac_units[n].setdefault("recorder", where.get(n))
    try:
        with open(WASTE_LOCAL, encoding="utf-8") as fh:
            before = json.load(fh)
    except (OSError, ValueError):
        before = None
    model = people_finder.load(privacy_blur.DETECTOR)
    data = build(names, now, ac_units, events, lambda f, keep=():
                 privacy_blur.anonymize(f, model, keep=keep), before,
                 people=lambda f: len(privacy_blur.people_boxes(f, model)))
    ac_view.save(data, WASTE_LOCAL)
    size = os.path.getsize(WASTE_LOCAL) // 1024
    print("%d rooms wasted something, %d looked at, %d pictures (%d of them "
          "with the unit running), %d KB" % (
              len(waste), len(names), len(data["rooms"]),
              sum(1 for v in data["rooms"].values() if v["on"]), size))
    if "--local" in argv:
        return 0
    day = (now - timedelta(days=1)).strftime("%Y-%m-%d")
    sent = ac_view.publish(connect, data, WASTE_CODE, day)
    print("sent" if sent else "NOT sent")
    return 0 if sent else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))