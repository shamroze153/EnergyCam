"""The rooms, and what their air conditioners cost, without Streamlit.

The page (rooms_dashboard.py) and the weekly mail (weekly_report.py) read
rooms.yaml and the database through this one file, so a figure in the mail
is the figure on the page. Until 18 Nov all of it lived inside the page,
which a script cannot import without drawing the page.
"""
import pandas as pd
import yaml

import analysis_view as av
import campus_view
import day_heat
import energy_rooms as er


def unit_rating(room, assumptions):
    """kW one of this room's units draws while it cools, and a room's load.

    A unit with its size written down (`ac_tons` in rooms.yaml, one unit's
    tons) draws tons x kw_per_ton; any other is the site's typical split
    unit, unit_kw. The load is the room's units in typical-unit terms --
    what every money figure multiplies by. Until 12 Nov it was the plain
    count, and 141-C Cafe's six 2-ton towers cost the same as six small
    splits.
    """
    base = float(assumptions.get("unit_kw", 1.2) or 1.2)
    per_ton = float(assumptions.get("kw_per_ton", 1.0) or 1.0)
    tons = room.get("ac_tons")
    if isinstance(tons, (list, tuple)) and tons:
        # Each unit's own size, as surveyed: Room 17 is 1.5 + 1.5 + 1 + 1.
        total = sum(float(t) for t in tons) * per_ton
        return total / len(tons), total / base
    kw = float(tons) * per_ton if tons else base
    count = int(room.get("ac_count", 1) or 1)
    return kw, count * kw / base


def unit_count(room):
    """How many units a room has: its list of sizes, else ac_count, else 1."""
    tons = room.get("ac_tons")
    if isinstance(tons, (list, tuple)) and tons:
        return len(tons)
    return int(room.get("ac_count", 1) or 1)


def sizes_text(room):
    """Each unit's tons as "2+1", where rooms.yaml has them; else ""."""
    tons = room.get("ac_tons")
    if isinstance(tons, (list, tuple)) and tons:
        return "+".join("%g" % float(t) for t in tons)
    if tons:
        return "+".join(["%g" % float(tons)] * unit_count(room))
    return ""


def tons_of(room):
    """A room's cooling in tons, where its units' sizes are written down."""
    tons = room.get("ac_tons")
    if isinstance(tons, (list, tuple)) and tons:
        return sum(float(t) for t in tons)
    return float(tons) * unit_count(room) if tons else None


def _flat_hours(spec):
    """rooms.yaml private_hours, ["15:00", "20:00"] or a list of such
    pairs, as one flat list of times."""
    if not spec:
        return []
    if isinstance(spec[0], (list, tuple)):
        return [t for pair in spec for t in pair]
    return list(spec)


def rooms_frame(path="rooms.yaml"):
    """Every room in rooms.yaml, one row each, as the page reads them."""
    cfg = yaml.safe_load(open(path, encoding="utf-8"))
    recorders = cfg["recorders"]
    site = cfg.get("assumptions", {}) or {}
    rows = []
    for room in cfg["rooms"]:
        # A room is a list of cameras, and one place at 140-H is watched by
        # two recorders at once. Spelled either way in rooms.yaml, and read
        # the same way here as the loop reads it -- the page and the loop
        # disagreeing about which cameras a room has is the kind of thing
        # nobody notices until a figure is wrong.
        if room.get("cameras"):
            cameras = [(c["recorder"], int(c["channel"]))
                       for c in room["cameras"]]
        else:
            cameras = [(room["recorder"], int(ch)) for ch in room["channels"]]
        recorder = cameras[0][0]
        alerts = room.get("alert") != "never"
        has_unit = room["ac"] in ("visible", "hidden")
        if room["ac"] == "visible":
            unit_note = "unit in frame"
        elif room["ac"] == "hidden":
            unit_note = "unit out of frame"
        else:
            unit_note = "no unit"
        caption = unit_note if has_unit else "nothing to switch off"
        unit_kw, load = unit_rating(room, site) if has_unit else (0.0, 0.0)
        rows.append({
            "room": room["name"],
            "recorder": recorder,
            "campus": recorders[recorder].get("campus", "unknown"),
            "zone": room.get("zone", "Other"),
            "floor": room.get("floor"),
            # Which of 141's buildings, where the name does not say: 141-D's
            # ground-floor rooms are "141 Room 3 (ground floor)" and the
            # like, named before the survey placed them (13 Nov). A name is
            # the key of every row in the database, so it stays.
            "building": room.get("building") or "",
            # Whose space it is. Empty when nobody has said; a blank rather
            # than None so that "dept or something" reads the same on every
            # row, and never NaN, which is true.
            "dept": room.get("dept") or "",
            "cameras": len(cameras),
            "ac": room["ac"],
            "ac_count": 0 if not has_unit else unit_count(room),
            # How many of them some camera shows, read yet or not (`in_view`,
            # 19 Nov audit): the follow-up of in camera -> calibrated.
            "in_view": 0 if not has_unit else int(room.get("in_view") or 0),
            # One unit's size where they are all alike; the room's total
            # where they differ is in tons_total.
            "ac_tons": (None if isinstance(room.get("ac_tons"), list)
                        else room.get("ac_tons")),
            "tons_total": tons_of(room) if has_unit else None,
            # Each unit's tons, "1.5+1.5+1+1", for overview.ac_size to say
            # in full. Text, not a list: a list in a cell breaks hashing.
            "ac_sizes": sizes_text(room) if has_unit else "",
            "unit_kw": unit_kw,
            # How many people one of its units is there for: more units
            # running than the people in need is waste too (Shamroze, 17
            # Nov: the cafe ran four towers for three people).
            "people_per_unit": room.get("people_per_unit"),
            "ac_load": load,
            "meter": room.get("meter"),
            "alerts": alerts,
            "caption": caption,
            "has_unit": has_unit,
            "unit_note": unit_note if alerts else "cooled on purpose",
            "empty_after": room.get("empty_after_minutes"),
            # Hours its cameras are not opened on purpose (the 141 gym,
            # ladies' hours): "private_now" is worked out per page view.
            # several windows ([[a, b], [c, d]]) flat, as private_now reads
            # them (3 Dec: a list of pairs made the join fail)
            "private_hours": ",".join(str(t) for t in _flat_hours(
                room.get("private_hours"))),
        })
    return pd.DataFrame(rows)


def assumptions(path="rooms.yaml"):
    return yaml.safe_load(open(path, encoding="utf-8")).get("assumptions", {})


def rates_of(a):
    """(off-peak, peak) rupees a unit, from rooms.yaml's assumptions."""
    return (float(a.get("tariff_rs_per_kwh", 67) or 67),
            float(a.get("peak_rs_per_kwh", 81) or 81))


_RENAMED = {}


def renamed(path="rooms.yaml"):
    """{old name: name now}, from the `was:` list of a renamed room.

    The database keys every row by the room's name, and the camera
    machine's role cannot UPDATE room_events (nor is it to be widened), so
    a renamed room's past rows keep its old name. 17 Dec: 141's ch16 room
    stopped being a "meeting room" (Shamroze).
    """
    import os
    try:
        key = (path, os.path.getmtime(path))
    except OSError:
        return {}
    if key not in _RENAMED:
        cfg = yaml.safe_load(open(path, encoding="utf-8")) or {}
        _RENAMED.clear()
        _RENAMED[key] = {str(old): room["name"]
                         for room in cfg.get("rooms") or []
                         for old in room.get("was") or []}
    return _RENAMED[key]


def carry_over(df, names=None, latest=False):
    """A renamed room's rows under its name now, in time order.

    Rooms keep the order they came in (the database's collation); `latest`
    keeps one row a room, the newest -- a DISTINCT ON (room) read brings
    one row for each name.
    """
    names = renamed() if names is None else names
    if (df is None or not len(df) or not names or "room" not in df.columns
            or not df["room"].isin(list(names)).any()):
        return df
    df = df.assign(room=df["room"].replace(names))
    rank = {}
    for name in df["room"]:
        rank.setdefault(name, len(rank))
    df = (df.assign(_r=df["room"].map(rank))
          .sort_values(["_r", "timestamp"], kind="stable").drop(columns="_r"))
    if latest:
        df = df.drop_duplicates("room", keep="last")
    return df.reset_index(drop=True)


# Until this moment an open flap alone was written down as the unit running;
# since then its light has to be lit too (ac_detect.with_light).
FLAP_RULE = pd.Timestamp("2026-12-21 13:31", tz="Asia/Karachi")
# Read by their louvres alone, and right: every verdict of 15-17 Dec was
# looked at beside the recordings.
FLAP_CHECKED = ("141-C Cafe", "Prompt Cafe")
_FLAPS = {}


def flap_rooms(path="ac_units.yaml"):
    """The rooms in which every unit a camera reads is read by its flap."""
    import os

    import asset_intel
    try:
        key = (path, os.path.getmtime(path))
    except OSError:
        return frozenset()
    if key not in _FLAPS:
        loader = getattr(yaml, "CSafeLoader", yaml.SafeLoader)
        with open(path, encoding="utf-8") as fh:
            book = asset_intel.unit_book(
                (yaml.load(fh, Loader=loader) or {}).get("rooms"))
        words = ("flap", "louvre", "slot", "vane", "outlet")
        _FLAPS.clear()
        _FLAPS[key] = frozenset(
            room for room, units in book.items()
            if units and room not in FLAP_CHECKED
            and all(any(w in u["label"].lower() for w in words)
                    for u in units))
    return _FLAPS[key]


def old_flaps(df, end=None, rooms=None):
    """Rows from before FLAP_RULE read as they would be now: an empty room's
    unit that was "on" by its open flap alone is unread.

    22 Dec: a unit switched off can keep its flap open. 141 Rooms 20 and 21
    were written down as cooling nobody for two days (kept frames: the flap
    open, the display dark), and last week's waste stood beside this week's,
    which is read by the light. A row that lasts past the rule begins again
    at it, as it was: the loop writes only changes. end: the window's."""
    if (df is None or not len(df) or "ac_state" not in df.columns
            or df["timestamp"].min() >= FLAP_RULE):
        return df
    rooms = flap_rooms() if rooms is None else rooms
    old = (df["room"].isin(list(rooms)) & (df["timestamp"] < FLAP_RULE)
           & (df["status"] == "empty") & (df["ac_state"] == "on"))
    if not old.any():
        return df
    last = df.index.isin(df[df["timestamp"] < FLAP_RULE]
                         .drop_duplicates("room", keep="last").index)
    again = df[old & last].assign(timestamp=FLAP_RULE.tz_convert("UTC"))
    if end is not None and pd.Timestamp(end) <= FLAP_RULE:
        again = again.iloc[:0]
    out = df.copy()
    out["ac_state"] = out["ac_state"].astype(object)
    out.loc[old, "ac_state"] = None
    if "ac_units_on" in out.columns:
        out.loc[old, "ac_units_on"] = None
    if len(again):
        rank = {room: i for i, room in enumerate(out["room"].unique())}
        out = pd.concat([out, again])
        out = (out.assign(_r=out["room"].map(rank))
               .sort_values(["_r", "timestamp"], kind="stable")
               .drop(columns="_r"))
    return out.reset_index(drop=True)


def carry_over_latest(rows, names=None):
    """The same for {room: {..., "at": time}} of each room's newest row."""
    names = renamed() if names is None else names
    out = {}
    for room, row in rows.items():
        now = names.get(room, room)
        if now not in out or (row.get("at") is not None and (
                out[now].get("at") is None or row["at"] > out[now]["at"])):
            out[now] = row
    return out


def units_column(conn):
    """The column holding how many units run, or NULL where there is none.

    sql/09_ac_units.sql adds room_events.ac_units_on; until an administrator
    runs it the page asks for a NULL in its place, and reads exactly as it
    did before. Asked once of a database that has it (db_line's `facts`).
    """
    facts = getattr(conn, "facts", None)
    if isinstance(facts, dict) and facts.get("units"):
        return "ac_units_on"
    cur = conn.cursor()
    try:
        cur.execute("SELECT 1 FROM information_schema.columns"
                    " WHERE table_name = 'room_events'"
                    " AND column_name = 'ac_units_on'")
        found = cur.fetchone() is not None
    finally:
        cur.close()
    if isinstance(facts, dict):
        facts["units"] = found
    return "ac_units_on" if found else "NULL::smallint AS ac_units_on"


def events_between(conn, start, end):
    """Every change in a window, plus each room's state as it opened.

    Only changes are written, so a room empty since last night has no row
    in today at all; the one row before the window says what it was doing
    when the window opened, and the morning reads empty rather than blank.
    """
    units = units_column(conn).replace("%", "%%")
    events = pd.read_sql_query(
        "(SELECT timestamp, room, status, people, ac_state, " + units +
        "   FROM room_events WHERE timestamp >= %s AND timestamp < %s)"
        " UNION ALL "
        "(SELECT DISTINCT ON (room) timestamp, room, status, people,"
        "        ac_state, " + units +
        "   FROM room_events WHERE timestamp < %s"
        "  ORDER BY room, timestamp DESC)"
        " ORDER BY room, timestamp", conn,
        params=(start.to_pydatetime(), end.to_pydatetime(),
                start.to_pydatetime()))
    events["timestamp"] = pd.to_datetime(events["timestamp"], utc=True)
    return old_flaps(carry_over(events), end)


def beats_between(conn, start, end):
    """Every heartbeat in a window: when the loop was running."""
    beats = pd.read_sql_query(
        "SELECT timestamp FROM heartbeat WHERE timestamp >= %s"
        " AND timestamp < %s ORDER BY timestamp", conn,
        params=(start.to_pydatetime(), end.to_pydatetime()))
    return list(pd.to_datetime(beats["timestamp"], utc=True))


def floor_level(row):
    """The floor inside its building, for pages that name the building."""
    import floors_view
    fl = floors_view.floor_of(row)
    if fl in ("Main building", "141-C", "141-D", "Not placed on a floor yet"):
        return ""
    return fl.partition(" · ")[2] if " · " in fl else fl


def ledger_for(rooms, events, beats, a, start, end, campus=None, unread=None):
    """energy_rooms.ledger over [start, end) for one campus, or all (None),
    from rooms_frame(), a window's events and beats, and the assumptions.
    unread: what a unit no camera reads draws on those days
    (day_heat.unread_duty); None = by the heat this machine knows."""
    if unread is None:
        unread = day_heat.unread_duty(a, day_heat.temps(), start, end)
    rooms = rooms[rooms["has_unit"].astype(bool)]
    if campus:
        rooms = rooms[rooms["campus"] == campus]
    rooms = rooms.copy()
    rooms["floor"] = [floor_level(r) for _, r in rooms.iterrows()]
    return er.ledger(events, rooms, start, end, beats,
                     campus_view.calibrated_counts(), rates_of(a),
                     av.peak_window(a), float(a.get("ac_duty", 1.0) or 1.0),
                     unread)
