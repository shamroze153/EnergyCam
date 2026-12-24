"""Each Monday on Slack: how long each room's AC ran with nobody in.

24 Dec 2026, Shamroze: "report de diya karo weekly ke kitna time ... masjid ka
AC itne time khali chala bagair logon ke, prompt cafe ka itna, ground floor ka
itna". The last seven whole days, floor by floor, a room once:

  * seen on: the unit was seen running (the page's own hours and rupees,
    energy_rooms.seen_week);
  * looks on: its flap was seen to open and stood open, its light in no camera
    (flap_watch.py). Said apart, and never in rupees.

ACs no camera reads are not in it, and it says how many. The Monday mail
(weekly_report.py) has never left this laptop; this goes by the same way as the
alerts. The loop starts it (`start_if_due`); by hand:
  python empty_hours.py            what it would say, nothing sent
  python empty_hours.py --send     send it now
"""
import argparse
import json
import os
import sys
from datetime import datetime, timedelta, timezone

PKT = timezone(timedelta(hours=5))
HERE = os.path.dirname(os.path.abspath(__file__))
STATE = "empty_hours_sent.json"
FROM_HOUR = 9
TRIES = 3
LEAST = 10                  # minutes a week under which a room is left out
DOT = " \u00b7 "


def span(minutes):
    h, m = divmod(int(round(minutes)), 60)
    return "%dh %02dm" % (h, m) if h else "%dm" % m


def table(seen, looks, where):
    """{campus: [(floor, [(room, minutes on, minutes looks on, rupees)])]},
    the longest first. seen: {room: (rupees, hours)}, looks: {room: minutes},
    where: {room: (campus, floor)}."""
    by = {}
    for room in set(seen) | set(looks):
        rs, h = seen.get(room, (0.0, 0.0))
        on, maybe = h * 60.0, float(looks.get(room, 0.0))
        if on + maybe < LEAST or room not in where:
            continue
        campus, floor = where[room]
        by.setdefault(campus, {}).setdefault(floor, []).append(
            (room, on, maybe, rs))
    return {c: sorted(((f, sorted(r, key=lambda x: -(x[1] + x[2])))
                       for f, r in floors.items()),
                      key=lambda x: -sum(r[1] + r[2] for r in x[1]))
            for c, floors in sorted(by.items())}


def short(room, floor):
    """The room without the floor its line already says."""
    name = room.split(" (")[0] if room.endswith("floor)") else room
    return name.strip() or room


def message(got, first, last, unread=0):
    """Slack's text."""
    out = [":bar_chart: *AC on with nobody in*%s%s to %s" % (
        DOT, first.strftime("%a %d"), last.strftime("%a %d %b"))]
    if not got:
        out.append("None seen all week.")
    for campus, floors in got.items():
        rooms = [r for _, rs in floors for r in rs]
        rs = sum(r[3] for r in rooms)
        out.append("*%s*%s%s%s" % (campus, DOT, span(sum(
            r[1] + r[2] for r in rooms)), DOT + "~Rs {:,.0f}".format(rs)
            if rs >= 1 else ""))
        for floor, rs in floors:
            out.append("\u2022 %s, %s: %s" % (
                "Cafe floor" if floor == "Cafe" else floor,
                span(sum(r[1] + r[2] for r in rs)), ", ".join(
                    "%s %s" % (short(r[0], floor), span(r[1]) if not r[2]
                               else "~" + span(r[2]) if r[1] < 1 else
                               "%s + ~%s" % (span(r[1]), span(r[2])))
                    for r in rs)))
    if any(r[2] for f in got.values() for _, rs in f for r in rs):
        out.append("~ = looks on: its flap stood open, its light is in no"
                   " camera. Not in the rupees.")
    if unread:
        out.append("%d ACs are read by no camera and are not in this."
                   % unread)
    return "\n".join(out)


def looks_of(days, path=None):
    """{room: minutes} its AC looked on with nobody in, over those days."""
    try:
        with open(path or os.path.join(HERE, "flap_state.json"),
                  encoding="utf-8") as fh:
            kept = json.load(fh).get("_days") or {}
    except (OSError, ValueError, AttributeError):
        return {}
    out = {}
    for d in days:
        for room, m in (kept.get(d) or {}).items():
            out[room] = out.get(room, 0.0) + float(m)
    return out


def collect(now):
    import pandas as pd
    import psycopg2
    import energy_rooms as er
    import floors_view
    import ledger_data as ld
    end = pd.Timestamp(now).tz_convert("Asia/Karachi").normalize()
    start = end - pd.Timedelta(days=7)
    rooms, a = ld.rooms_frame(), ld.assumptions()
    conn = psycopg2.connect(os.getenv("DASHBOARD_DATABASE_URL"),
                            sslmode=os.getenv("DB_SSLMODE") or "require",
                            connect_timeout=15)
    try:
        events = ld.events_between(conn, start.tz_convert("UTC"),
                                   end.tz_convert("UTC"))
        ten = pd.Timedelta(minutes=10)
        beats = ld.beats_between(conn, start.tz_convert("UTC") - ten,
                                 end.tz_convert("UTC") + ten)
    finally:
        conn.close()
    days = []
    for k in range(7):
        d0 = start + pd.Timedelta(days=k)
        days.append((d0.date(), ld.ledger_for(
            rooms, events, beats, a, d0.tz_convert("UTC"),
            (d0 + pd.Timedelta(days=1)).tz_convert("UTC")), False))
    seen = er.seen_week(days, lambda t0, t1: {"all": 60.0})
    where = {r["room"]: (r["campus"], floors_view.floor_of(r))
             for _, r in rooms.iterrows()}
    looks = looks_of([str(d[0]) for d in days])
    return (table(seen["rooms"], looks, where), days[0][0], days[-1][0],
            max(0, seen["units"] - seen["read"]))


def _state():
    try:
        with open(os.path.join(HERE, STATE), encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return {}


def due(now, state=None):
    """This ISO week's name when it is Monday 09:00 or later and it has not
    gone, else None. A laptop off on Monday sends it when it is next on."""
    s = _state() if state is None else state
    monday = (now - timedelta(days=now.weekday())).replace(
        hour=FROM_HOUR, minute=0, second=0, microsecond=0)
    y, w, _ = now.isocalendar()
    week = "%d-W%02d" % (y, w)
    if now < monday or s.get("sent") == week or (
            s.get("week") == week and int(s.get("tries") or 0) >= TRIES):
        return None
    return week


def start_if_due(now, began={}, start=None):
    """The loop's: a process of its own, once an hour at most. Never raises."""
    week = due(now)
    last = began.get(week)
    if not week or (last and now - last < timedelta(hours=1)):
        return None
    began[week] = now
    try:
        if start is None:
            import subprocess
            log = open(os.path.join(HERE, "weekly_report.log"), "a")
            subprocess.Popen([sys.executable, "empty_hours.py", "--due"],
                             cwd=HERE, stdout=log, stderr=log)
        else:
            start()
    except OSError:
        return None
    return week


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("--send", action="store_true")
    p.add_argument("--due", action="store_true")
    args = p.parse_args(argv)
    os.chdir(HERE)
    from dotenv import load_dotenv
    load_dotenv(os.path.join(HERE, ".env"))
    now = datetime.now(PKT)
    week = due(now)
    if args.due and not week:
        print("empty hours: not due")
        return 0
    text = message(*collect(now))
    if not (args.send or args.due):
        print(text)
        return 0
    import alerts
    s = _state()
    y, w, _ = now.isocalendar()
    name = "%d-W%02d" % (y, w)
    try:
        alerts.slack_post("AC on with nobody in", text, brief=text)
        s["sent"] = name
    except Exception as e:                                  # noqa: BLE001
        s["tries"] = 1 + (int(s.get("tries") or 0)
                          if s.get("week") == name else 0)
        s["week"] = name
        print("empty hours: could not send (%s)" % type(e).__name__)
    with open(os.path.join(HERE, STATE), "w", encoding="utf-8") as fh:
        json.dump(s, fh)
    return 0 if s.get("sent") == name else 1


if __name__ == "__main__":
    sys.exit(main())
