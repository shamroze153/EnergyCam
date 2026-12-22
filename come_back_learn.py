"""The night's work for come_back.py: four weeks of rooms emptying, learnt.

    python come_back_learn.py           learn, keep and send to the page
    python come_back_learn.py --show    what the last one says

Reads the room counts (read only); writes come_back.json and the hosted
page's `_come_back` row: rooms and shares, never a person."""
import json
import os
import sys
from datetime import datetime

import come_back as cb


def history(today):
    """{day: {room: emptyings}} of the last DAYS working days the loop was
    awake on, from the database (read only)."""
    import pandas as pd
    import psycopg2

    import day_story as ds
    import ledger_data as ld
    f = ld.rooms_frame()
    names = list(f[f["has_unit"] & f["alerts"]
                   & (f["private_hours"] == "")]["room"])
    midnight = pd.Timestamp(today, tz="Asia/Karachi")
    starts = [midnight - pd.Timedelta(days=i) for i in range(28, 0, -1)]
    starts = [s for s in starts if s.weekday() < 5][-cb.DAYS:]
    end = midnight
    conn = psycopg2.connect(
        os.getenv("DASHBOARD_DATABASE_URL") or os.getenv("DATABASE_URL"),
        sslmode=os.getenv("DB_SSLMODE") or "require", connect_timeout=15)
    try:
        conn.set_session(readonly=True)
        frm = starts[0].tz_convert("UTC")
        events = ld.events_between(conn, frm, end.tz_convert("UTC"))
        beats = ld.beats_between(conn, frm - pd.Timedelta(minutes=15),
                                 end.tz_convert("UTC"))
    finally:
        conn.close()
    by_room = {n: r for n, r in events.groupby("room")}
    none, long = events.iloc[0:0], int((end - starts[0]).total_seconds() // 60)
    out = {s.strftime("%Y-%m-%d"): {} for s in starts}
    for n in names:
        a = ds.by_minute(ds.spells(by_room.get(n, none), starts[0], end,
                                   beats), starts[0], long)
        for s in starts:
            i = int((s - starts[0]).total_seconds() // 60)
            got = cb.emptyings(a[i:i + 1440 + 7 * 60])
            if got:
                out[s.strftime("%Y-%m-%d")][n] = got
    return {d: v for d, v in out.items() if v}


def main(argv):
    from dotenv import load_dotenv
    load_dotenv(os.path.join(os.path.dirname(os.path.abspath(__file__)),
                             ".env"))
    if "--show" not in argv:
        import lights
        today = datetime.now(cb.PKT).strftime("%Y-%m-%d")
        try:
            t = cb.table(history(today), today)
        except Exception as e:                              # noqa: BLE001
            # the kind only: a database error's text can hold its address
            print("come back: %s, nothing written" % type(e).__name__)
            return 1
        lights._write(cb.LOCAL, t)
        try:
            import psycopg2
            lights.publish(lambda: psycopg2.connect(
                os.getenv("DATABASE_URL"), connect_timeout=15,
                sslmode=os.getenv("DB_SSLMODE") or "require"), t, code=cb.CODE)
        except Exception as e:                              # noqa: BLE001
            print("come back: not sent to the hosted page (%s)"
                  % type(e).__name__)
    try:
        with open(cb.LOCAL, encoding="utf-8") as fh:
            t = json.load(fh)
    except (OSError, ValueError):
        print("no table yet: python come_back_learn.py")
        return 1
    print("%d rooms from %d working days, %s; said \"done\" %d times on days it"
          " had not seen, %s came back; %s" % (
              len(t["rooms"]), t["days"], t["day"], t["tried"]["n"],
              "%d%%" % round(100 * (t["tried"]["back"] or 0)),
              "in use" if cb.trusted(t) else "NOT used"))
    print("rooms usually done, by when they empty:")
    for s in range(34, 48, 2):
        got = [r for r, v in t["rooms"].items() if v[s] <= cb.SURE]
        print("  %02d:00  %2d  %s" % (s // 2, len(got), ", ".join(got[:8])
                                     + (" ..." if len(got) > 8 else "")))
    return 0


if __name__ == "__main__":
    os.chdir(os.path.dirname(os.path.abspath(__file__)))
    sys.exit(main(sys.argv))