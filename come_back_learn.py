"""The night's work for come_back.py: four weeks of rooms emptying, learnt.

    python come_back_learn.py           learn, keep and send to the page
    python come_back_learn.py --show    what the last one says

Reads the room counts (read only); writes come_back.json and the hosted
page's `_come_back` row: rooms and shares, never a person. When each room and
floor empties for the day (closing_time.py) is learnt from the same read and
kept in the same file, under "closing", and each room's AC hours (ac_hours.py)
under "ac_hours"; and the days' temperatures (day_heat.py) under "heat"."""
import json
import os
import sys
from datetime import datetime

import come_back as cb


def history(today):
    """({day: {room: emptyings}}, closing_time.learn's table, ac_hours.learn's)
    of the last DAYS working days the loop was awake on, from the database
    (read only)."""
    import pandas as pd
    import psycopg2

    import ac_hours
    import campus_view
    import closing_time
    import day_story as ds
    import empty_view
    import floors_view
    import ledger_data as ld
    import overview
    f = ld.rooms_frame()
    f = f[~f["zone"].isin(overview.OUTSIDE_ZONES) & (f["zone"] != "Unused")]
    told = f["has_unit"] & f["alerts"] & (f["private_hours"] == "")
    names = set(f[told]["room"])
    # every indoor room: those with no AC only fill their floor
    rooms = {}
    for _, r in f.iterrows():
        floor = floors_view.floor_of(r)
        rooms[r["room"]] = {
            "campus": r["campus"], "dept": r["dept"], "floor": floor,
            "rank": floors_view.floor_rank(floor), "units": r["ac_count"],
            "ac": r["room"] in names and r["zone"] != "Server rooms"}
    midnight = pd.Timestamp(today, tz="Asia/Karachi")
    starts = [midnight - pd.Timedelta(days=i) for i in range(28, 0, -1)]
    starts = [s for s in starts if s.weekday() < 5][-cb.DAYS:]
    # yesterday's night too: it ends this morning at 07:00
    end = min(midnight + pd.Timedelta(hours=7),
              pd.Timestamp.now(tz="Asia/Karachi").floor("min"))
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
    whole = [{} for _ in starts]
    # the units a camera reads, a minute at a time, over the same days
    ran, read = [{} for _ in starts], campus_view.calibrated_counts()
    alive = empty_view.watched(beats, starts[0], end)
    for n in rooms:
        a = ds.by_minute(ds.spells(by_room.get(n, none), starts[0], end,
                                   beats), starts[0], long)
        for s, day in zip(starts, whole):
            i = int((s - starts[0]).total_seconds() // 60)
            day[n] = a[i:i + 1440 + 7 * 60]
            got = cb.emptyings(day[n]) if n in names else None
            if got:
                out[s.strftime("%Y-%m-%d")][n] = got
        if read.get(n) and n in by_room:
            g = by_room[n].sort_values("timestamp")
            stamps = list(g["timestamp"])
            on = [int(u) if u is not None and u == u
                  else {"off": 0, "on": 1}.get(s)
                  for u, s in zip(g["ac_units_on"], g["ac_state"])]
            for s, day in zip(starts, ran):
                both = []
                for d in (s, s + pd.Timedelta(days=1)):
                    e = d + pd.Timedelta(days=1)
                    i = max(0, sum(t < d for t in stamps) - 1)
                    j = sum(t < e for t in stamps)
                    both += ac_hours.units_minutes(
                        stamps[i:j], on[i:j], d,
                        [(a_, b_) for a_, b_ in alive if b_ > d and a_ < e])
                day[n] = both[:1440 + 7 * 60]
    return ({d: v for d, v in out.items() if v},
            closing_time.learn(whole, rooms),
            ac_hours.learn(whole, rooms, ran))


def heat():
    """The last weeks' temperatures, today's and the next two days'
    (day_heat.py), over what was kept: a night without them loses nothing."""
    import day_heat
    try:
        with open(cb.LOCAL, encoding="utf-8") as fh:
            kept = json.load(fh).get("heat") or {}
    except (OSError, ValueError):
        kept = {}
    try:
        kept.update(day_heat.fetch())
    except Exception as e:                                  # noqa: BLE001
        print("come back: no temperatures (%s)" % type(e).__name__)
    return dict(sorted(kept.items())[-120:])


def main(argv):
    from dotenv import load_dotenv
    load_dotenv(os.path.join(os.path.dirname(os.path.abspath(__file__)),
                             ".env"))
    if "--show" not in argv:
        import lights
        today = datetime.now(cb.PKT).strftime("%Y-%m-%d")
        try:
            emptied, closing, hours = history(today)
            t = cb.table(emptied, today)
            t["closing"], t["ac_hours"] = closing, hours
            t["heat"] = heat()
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
    for campus, got in sorted((t.get("closing") or {}).items()):
        print("%s: %d rooms' usual time, %d floors, %d departments; empty by"
              " \"8 of 10\" on %s of %d evenings not seen" % (
                  campus, len(got["rooms"]), len(got["floors"]),
                  len(got["depts"]), "%d%%" % round(
                      100 * (got["tried"][0] or 0)), got["tried"][1]))
    for campus, got in sorted((t.get("ac_hours") or {}).items()):
        print("%s: AC hours of %d rooms; on days not seen %s" % (
            campus, len(got["rooms"]), "they hold %d of 100 hours people spend "
            "there, %d with the one-unit hours (10:00 to 20:00: %d), %.1f h a "
            "day, %d room-days" % tuple(got["tried"]) if got["tried"]
            else "not tried"))
    return 0


if __name__ == "__main__":
    os.chdir(os.path.dirname(os.path.abspath(__file__)))
    sys.exit(main(sys.argv))