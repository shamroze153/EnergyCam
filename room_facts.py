"""What a room's rows say: how long it has been empty, what colour that is,
its day in slots, its hours and minutes, its money.

Pure: rows in, answers out; nothing drawn, no database, no clock of its own.
Taken out of rooms_dashboard.py on 23 Dec, unchanged, so that a rule can be
found, tested and changed without the page around it."""
from datetime import timedelta, timezone

import numpy as np
import pandas as pd

from schedule import wait_before_reporting
import come_back

PKT = timezone(timedelta(hours=5))

# The loop beats every five minutes. Two missed beats is a real gap rather than
# a slow cycle, and past that nothing here should be acted on: the tiles would
# still be sitting in their last known state, looking perfectly current.
# The loop beats once a minute, so three missed beats is something to say
# out loud. This used to allow eleven, which was two missed beats when the
# loop beat every five minutes -- the same judgement, at the new cadence.
STALE_AFTER_MINUTES = 3
STRIP_HOURS = 8
STRIP_SLOTS = 96                      # five minutes each
# How long somebody sits in a room with the unit off before it is worth
# mentioning. Short enough to matter, long enough that walking in and not
# having switched it on yet is not a fault.
COLD_AFTER_MINUTES = 30


def private_now(spec, now):
    """Whether "15:00,20:00" (a room's private hours) covers now, Karachi;
    several windows are "15:00,20:00,06:00,07:00" (ledger_data.rooms_frame,
    3 Dec: only the first pair was read, so a second window -- which
    room_loop.parse_private allows -- was ignored on the page).

    The loop's own rule, room_loop.is_private, without importing the loop
    (and OpenCV with it) into the page.
    """
    if not isinstance(spec, str) or "," not in spec:
        return False
    times = [t.strip() for t in spec.split(",")]
    m = now.hour * 60 + now.minute
    for a_, b_ in zip(times[0::2], times[1::2]):
        try:
            a, b = (int(t.split(":")[0]) * 60 + int(t.split(":")[1])
                    for t in (a_, b_))
        except ValueError:
            continue
        if (a <= m < b) if a <= b else (m >= a or m < b):
            return True
    return False


def to_local(series):
    """Series.tz_convert converts the index; the values need .dt."""
    return series.dt.tz_convert("Asia/Karachi")


def minutes_since(when, now):
    if pd.isna(when):
        return None
    return (now - when).total_seconds() / 60.0


def spell(minutes):
    """Forty-five minutes reads as a number; three hours should not."""
    if minutes is None:
        return "—"
    minutes = int(minutes)
    # "reported -1 min ago". The heartbeat is written by the machine at
    # 140-H and this page may be running somewhere else entirely, so the
    # two clocks are not the same clock and a minute of disagreement is
    # ordinary. A negative age is that disagreement, not a reading from
    # the future, and printing it as one makes the whole badge look broken.
    if minutes <= 0:
        return "under a min"
    if minutes < 60:
        return "%d min" % minutes
    hours, rest = divmod(minutes, 60)
    return "%dh" % hours if rest == 0 else "%dh %02dm" % (hours, rest)


def room_rows(recent):
    """{room: its rows in time order, as plain lists}: "status", "ac_state",
    "timestamp" -- cut out of the two days' rows once for every room, where
    each question about each room used to cut and sort them again."""
    out = {}
    if not len(recent):
        return out
    rows = recent.sort_values("timestamp", kind="stable")
    ac = (rows["ac_state"].tolist() if "ac_state" in rows.columns
          else [None] * len(rows))
    for room, status, unit, at in zip(rows["room"].tolist(),
                                      rows["status"].tolist(), ac,
                                      rows["timestamp"].tolist()):
        r = out.setdefault(room, {"status": [], "ac_state": [],
                                  "timestamp": []})
        r["status"].append(status)
        r["ac_state"].append(unit)
        r["timestamp"].append(at)
    return out


def since_the_same(values, stamps):
    """When the last value began, unbroken; NaT with nothing written."""
    if not values:
        return pd.NaT
    i = len(values) - 1
    while i and values[i - 1] == values[-1]:
        i -= 1
    return stamps[i]


def run_started(recent, room, now):
    """When the room's present state began.

    Every change is a row, including a change in how many people are in the
    room, so a room occupied all afternoon has many consecutive occupied rows.
    The start of the state is the first of that run, not the last.
    """
    mine = recent[recent["room"] == room].sort_values("timestamp")
    return since_the_same(mine["status"].tolist(), mine["timestamp"].tolist())


def unit_off_started(recent, room):
    """When the room's unit was first read off in its present run of offs.

    11 Dec (Shamroze: "141C cafe 11 ghante se off ... ye possible nahi"):
    the "unit off for" line took the time people had been in the room --
    the cafe, full since 09:13 -- while its towers had run until 17:30. A
    row with no reading (None) ends the run: an off nobody saw is not
    counted as off. NaT when the last reading is not an off.
    """
    if "ac_state" not in recent.columns:
        return pd.NaT
    mine = recent[recent["room"] == room].sort_values("timestamp")
    return off_since(mine["ac_state"].tolist(), mine["timestamp"].tolist())


def off_since(states, stamps):
    if not states or states[-1] != "off":
        return pd.NaT
    return since_the_same(states, stamps)


# The day's mean heat from which people without a running AC want one: at
# 24 C the units no camera reads run nearly as those seen on (day_heat.py).
WARM_DAY = 24.0


def grade(row, now, hours=None):
    """Colour, headline and the line under it, from occupancy and the unit.

    Four outcomes rather than three once a unit has been calibrated:

      unit on, people           in use, nothing to do
      unit on, empty a while    waste, and that is the whole point
      unit off, empty           ideal -- and emphatically not a room to send
                                anybody to, which the old rule did
      unit off, people a while  the opposite problem: somebody sitting in a
                                room whose cooling is off, which nobody hears
                                about until they complain

    Where the unit has not been calibrated its state is None and the first
    pair collapse into the old behaviour, which is what every room does today.
    """
    if row["status"] == "unknown" or pd.isna(row["status"]):
        if pd.isna(row["timestamp"]):
            return "Fault", "Not sampled", "the loop has not reached it"
        return "Fault", "No answer", "camera did not reply"

    unit = row["ac_state"] if pd.notna(row.get("ac_state")) else None

    if row["status"] == "occupied":
        people = int(row["people"]) if pd.notna(row["people"]) else 0
        headline = "%d in here" % people
        if unit == "off" and row.get("has_unit"):
            sitting = minutes_since(row.get("occupied_since"), now)
            # How long the unit itself has been read off (11 Dec: it was
            # the people's time). A row built without it keeps the old rule.
            off_for = (minutes_since(row.get("unit_off_since"), now)
                       if "unit_off_since" in row else sitting)
            both = (min(sitting, off_for)
                    if sitting is not None and off_for is not None else None)
            # 22 Dec: on a cool day an AC that is off is nobody's fault
            heat = row.get("heat")
            if heat is not None and heat == heat and heat < WARM_DAY:
                return "Green", headline, ("unit off, a cool day (%.0f\u00b0C)"
                                           % heat)
            if both is not None and both >= COLD_AFTER_MINUTES:
                return "Cool", headline, ("unit off for %s \u2014 faulty, or"
                                          " nobody switched it on"
                                          % spell(off_for))
        return "Green", headline, row["caption"]

    empty = minutes_since(row["empty_since"], now)
    if unit == "off":
        # Empty and already off. Sending somebody to check this room is the
        # one thing this system must not do: it is the room that got it right.
        return "Green", "Empty %s" % spell(empty), "unit already off"
    headline = "Empty %s" % spell(empty)
    # The same wait the loop uses, from the same file, so this page and the
    # alerts can never disagree about which rooms want attention.
    threshold = come_back.sooner(
        wait_before_reporting(row["empty_after"], now, hours), row.get("room"),
        row["empty_since"], unit == "on")
    if not threshold or empty is None:
        return "Green", headline, row["caption"]
    if empty >= threshold * 2:
        return "Red", headline, "long past %d min — check the AC" % threshold
    if empty >= threshold:
        return "Amber", headline, "past %d min — check the AC" % threshold
    return "Green", headline, row["caption"]


def slot_states(recent, room, now, hours=STRIP_HOURS, slots=STRIP_SLOTS,
                since=None):
    """What each five-minute slot of the window held, oldest first.

    One source of truth: the strip under a room and the hours counted up at
    the top are the same arithmetic, so they cannot drift apart and start
    telling different stories about the same afternoon.
    """
    mine = recent[recent["room"] == room]
    if mine.empty:
        return [None] * slots
    start = since if since is not None else now - pd.Timedelta(hours=hours)
    return slots_of(mine["status"].tolist(), mine["timestamp"].tolist(), start,
                    now, slots)


def slots_of(states, stamps, start, now, slots=STRIP_SLOTS):
    """slot_states from a room's rows as lists."""
    if not states:
        return [None] * slots
    # Seconds from the window start on both sides. Doing this in epoch
    # integers looks tidier and is a trap: in pandas 3 a Series of timestamps
    # converts to int64 in microseconds while Timestamp.value is nanoseconds,
    # so the two scales differ by a thousand. Nothing raises -- every mark
    # lands past every event, every slot takes the last known state, and the
    # strip comes out one convincing block of a single colour. A wrong picture
    # that looks right is worse than one that fails.
    seconds = np.array([(t - start).total_seconds() for t in stamps])
    span = (now - start).total_seconds()
    marks = np.linspace(0, span, slots, endpoint=False)
    where = np.searchsorted(seconds, marks, side="right") - 1
    return [None if i < 0 else states[i] for i in where]


def slot_people(recent, room, now, slots, since, until=None):
    """People in each five-minute slot: the count written, 0 when empty,
    None when nobody was watching, "later" for a slot still to come.

    until: where the strip ends; the whole day (Shamroze, 12 Nov: "the full
    24 hours, not a line that stops at now"). Without it, now.
    """
    end = until if until is not None else now
    span = (end - since).total_seconds()
    marks = np.linspace(0, span, slots, endpoint=False)
    later = marks >= (now - since).total_seconds()
    mine = recent[recent["room"] == room]
    if mine.empty:
        return ["later" if f else None for f in later]
    stamps = (mine["timestamp"] - since).dt.total_seconds().to_numpy()
    where = np.searchsorted(stamps, marks, side="right") - 1
    status, people = mine["status"].tolist(), mine["people"].tolist()
    out = []
    for k, i in enumerate(where):
        if later[k]:
            out.append("later")
        elif i < 0:
            out.append(None)
        elif status[i] == "occupied":
            p = people[i]
            out.append(int(p) if p is not None and p == p and p > 0 else 1)
        elif status[i] == "empty":
            out.append(0)
        else:
            out.append(None)
    return out


# Shamroze, 12 Nov, on One room's strip: few people red -- little movement --
# more people another colour, and the count on it.
HEADCOUNT = {"light": [(1, "#e5484d"), (2, "#f59e0b"), (4, "#5cc27a"),
                       (7, "#1f8a4c")],
             "dark": [(1, "#f0666b"), (2, "#f5a524"), (4, "#4fb873"),
                      (7, "#2fa862")]}


def headcount_colour(n, mode):
    """1 red, 2-3 amber, 4-6 light green, 7+ dark green."""
    colour = None
    for least, c in HEADCOUNT.get(mode, HEADCOUNT["dark"]):
        if n >= least:
            colour = c
    return colour


def status_minutes(recent, room, start, now):
    """Minutes spent in each state inside a window, by the clock.

    The strips count five-minute slots, which is right for drawing and wrong
    for arithmetic: a room occupied for seven minutes rounds to five or ten
    depending on where the boundaries fall, and that error accumulates across
    thirty rooms and a day. Figures that get multiplied into kilowatt-hours and
    rupees are measured from the events themselves.
    """
    mine = recent[recent["room"] == room].sort_values("timestamp")
    if mine.empty:
        return {}
    edges = list(mine["timestamp"]) + [now]
    totals = {}
    for index, state in enumerate(mine["status"]):
        began, ended = max(edges[index], start), edges[index + 1]
        if ended <= began:
            continue
        totals[state] = totals.get(state, 0.0) + \
            (ended - began).total_seconds() / 60.0
    return totals


def room_kind(row):
    """What the Rooms tab's key calls a room: people / waste (a unit a
    camera reads running, nobody in) / off / unread / none / silent."""
    if row.get("status") == "unknown":
        p = row.get("private_now")
        return "private" if p is not None and pd.notna(p) and bool(p) \
            else "silent"
    people = row.get("people")
    if row.get("status") == "occupied" and pd.notna(people) and people:
        return "people"
    if not row.get("has_unit"):
        return "none"
    state = row.get("ac_state")
    if state == "on":
        return "waste"
    if state == "off":
        return "off"
    return "unread"


def head_count_parts(df, beat_age):
    """How many people the cameras can see in the campus, right now.

    This was already on the campus page and nowhere else, under a label that
    said "the cameras can see inside" -- true, but it never says the word
    people, so sitting between two rupee figures it read as a third money
    number and the one figure everybody actually wants was invisible. It now
    says what it is, in words, and it says it on every view.

    Three honesty rules, because a headcount is the easiest number on this
    page to believe without thinking:

      * A room nobody looked at contributes nobody. So the count is a floor,
        not a total, and when any indoor room failed to answer it says so and
        calls itself "at least".
      * Outside is not inside. The gate and the car park are counted, but
        separately -- a guard at the gate is not somebody leaving an air
        conditioner running in a room.
      * If the loop has gone quiet the figure is the last thing it saw, not
        the present, and saying "right now" over a stale number would be a
        lie the page tells on its own.
    """
    import campus_view

    # Two headcounts: the office, which is everything indoors, and the
    # perimeter. The street, the car parks and the smoking area used to be
    # added into the one figure, which read 35 at night with a dozen people
    # actually inside.
    where = [campus_view.place(r, z) for r, z in zip(df["room"], df["zone"])]
    df = df.assign(_place=where)
    busy = df[df["status"] == "occupied"]
    office = int(busy[busy["_place"] == "office"]["people"].fillna(0).sum())
    outside = int(busy[busy["_place"] == "outside"]["people"].fillna(0).sum())
    rooms_busy = int((busy["_place"] == "office").sum())
    indoors = df[df["_place"] == "office"]
    quiet = int((indoors["status"].isna()
                 | (indoors["status"] == "unknown")).sum())

    live = (beat_age is not None and beat_age <= STALE_AFTER_MINUTES)
    label = "IN OFFICE RIGHT NOW" if live else "IN OFFICE WHEN LAST SEEN"
    value = ("at least %d" % office) if quiet else str(office)

    bits = ["%d room%s busy" % (rooms_busy, "" if rooms_busy == 1 else "s"),
            "%d outside, not counted" % outside]
    if quiet:
        bits.append("%d room%s did not answer"
                    % (quiet, "" if quiet == 1 else "s"))
    return label, value, " \u00b7 ".join(bits)


def head_count(df, beat_age):
    """The same figure as a tile for the band at the top of the other views."""
    label, value, note = head_count_parts(df, beat_age)
    note = note.replace("\u00b7", "&#183;")

    return """
<div style="text-align:right;">
  <div style="color:#6E7B82;font-size:.56rem;letter-spacing:.14em;">
    %s</div>
  <div style="color:#8FC7F0;font-size:1.34rem;font-weight:760;
              line-height:1.15;">%s <span style="font-size:.78rem;
              font-weight:600;color:#6E7B82;">people</span></div>
  <div style="color:#5E6A70;font-size:.58rem;">%s</div>
</div>
<div style="width:1px;background:#2A3034;"></div>""" % (label, value, note)


def hour_pattern(week, room, now, days=7):
    """For each hour of the day, on what share of days was this room in use?

    Sampled at the middle of every hour of every day rather than counted from
    events, because only changes are recorded: a room occupied from nine to six
    leaves two rows, and counting rows would call it busy twice and idle for
    the other seven hours. Sampling asks the state, which is the question.
    """
    mine = week[week["room"] == room]
    if mine.empty:
        return [None] * 24, 0
    start = (now - pd.Timedelta(days=days)).normalize()
    stamps = (mine["timestamp"] - start).dt.total_seconds().to_numpy()
    states = mine["status"].tolist()
    local_offset = 5 * 3600          # Pakistan, fixed, no daylight saving
    counted = [0] * 24
    busy = [0] * 24
    for day in range(days):
        for hour in range(24):
            # middle of that hour, in local time, expressed as seconds since
            # the window began
            at = day * 86400 + hour * 3600 + 1800 - local_offset
            if at < 0 or at > (now - start).total_seconds():
                continue
            index = int(np.searchsorted(stamps, at, side="right")) - 1
            if index < 0:
                continue
            counted[hour] += 1
            if states[index] == "occupied":
                busy[hour] += 1
    share = [None if counted[h] == 0 else busy[h] / counted[h]
             for h in range(24)]
    return share, max(counted)


def settles_at(share, from_hour=12):
    """The hour after which a room is reliably empty, or None if it never is.

    "Reliably" is under one day in five. A room used on two afternoons out of
    seven has no switch-off time worth setting, and saying otherwise would get
    somebody's air conditioning turned off while they were sitting under it.
    """
    last = None
    for hour in range(23, from_hour - 1, -1):
        if share[hour] is None:
            continue
        if share[hour] >= 0.2:
            return hour + 1 if hour < 23 else None
        last = hour
    return last if last is not None else None


def money(minutes, assumptions):
    kwh = minutes / 60.0 * assumptions.get("unit_kw", 1.2)
    return kwh, kwh * assumptions.get("tariff_rs_per_kwh", 55)


def split_by_day(start, end):
    """Minutes between two moments, split across the local days they fall in."""
    out = {}
    if end <= start:
        return out
    cursor = start
    while cursor < end:
        local = to_local(pd.Series([cursor])).iloc[0]
        midnight = (local.normalize() + pd.Timedelta(days=1)).tz_convert("UTC")
        step = min(midnight, end)
        out[local.date()] = out.get(local.date(), 0.0) + \
            (step - cursor).total_seconds() / 60.0
        cursor = step
    return out


def unanswered(mine, spec, start, now, pad=15):
    """(minutes, times) a room's cameras did not answer between start and
    now, from its rows in order; a silence is one however many rows it has
    (22 Dec: the page called the whole month's 240 "this week"). Without its
    private hours (`spec`, as
    private_now reads it), when nobody asks them. 23 Dec: the gym, never
    opened 15:00 to 20:00, stood first among the broken cameras with 34
    hours. pad: minutes either side of them that are not a fault (the pass
    that finds the door shut, and the first one after)."""
    rows = list(zip(mine["timestamp"], mine["status"]))
    spells, k = [], 0
    while k < len(rows):
        if rows[k][1] != "unknown":
            k += 1
            continue
        a = rows[k][0]
        while k < len(rows) and rows[k][1] == "unknown":
            k += 1
        spells.append((a, rows[k][0] if k < len(rows) else now))
    shut = []
    times = [t.strip() for t in spec.split(",")] \
        if isinstance(spec, str) and "," in spec else []
    day = pd.Timestamp(start).tz_convert(PKT).normalize() \
        - pd.Timedelta(days=1)
    while times and day <= pd.Timestamp(now).tz_convert(PKT):
        for a_, b_ in zip(times[0::2], times[1::2]):
            try:
                a, b = (day + pd.Timedelta(hours=int(t.split(":")[0]),
                                           minutes=int(t.split(":")[1]))
                        for t in (a_, b_))
            except ValueError:
                continue
            if b <= a:
                b += pd.Timedelta(days=1)
            shut.append((a - pd.Timedelta(minutes=pad),
                         b + pd.Timedelta(minutes=pad)))
        day += pd.Timedelta(days=1)
    minutes, count = 0.0, 0
    for a, b in spells:
        began = a >= start
        parts = [(max(a, start), min(b, now))]
        for s, e in shut:
            parts = [p for x, y in parts for p in
                     ((x, min(y, s)), (max(x, e), y)) if p[1] > p[0]]
        parts = [(x, y) for x, y in parts if y > x]
        minutes += sum((y - x).total_seconds() / 60.0 for x, y in parts)
        count += bool(parts and began)
    return minutes, count


def _h12(h):
    h = int(h) % 24
    return "12am" if h == 0 else "12pm" if h == 12 else str(h % 12)


def _clock12(ts):
    return ts.tz_convert("Asia/Karachi").strftime("%I:%M %p").lstrip("0")


def _to_10min(t):
    t = pd.Timestamp(t)
    return t.floor("10min")


def stretch(widget, *args, **kwargs):
    """A widget as wide as its column, on old Streamlit and new alike.

    use_container_width is on its way out and width="stretch" is how newer
    versions say it; the laptop and the cloud do not run the same version,
    and a TypeError on either takes the whole page down.
    """
    try:
        return widget(*args, width="stretch", **kwargs)
    except TypeError:
        return widget(*args, use_container_width=True, **kwargs)


def _to_5min(t):
    """Now, to the five minutes before: so a cache can hold for a while."""
    return pd.Timestamp(t).floor("5min")
