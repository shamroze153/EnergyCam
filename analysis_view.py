"""What the bills, the meters and the cameras say when put beside each other.

Three sources, and they are not equal. The bills are measured and settled.
The meter readings are measured and ours. What the cameras produce is a
count of people and, where a unit has been calibrated, whether it was
running -- turned into money through one assumption that has not yet been
replaced.

This file keeps those apart, because the whole value of the project rests on
not letting the third quietly wear the authority of the first.
"""
from datetime import time

import pandas as pd

import bill_entry
from schedule import PKT, in_operations

# A reading is only ever as good as the hours a loop was running, so every
# figure here that comes from cameras is reported with the hours behind it.
MINUTES = 60.0


def peak_window(assumptions):
    """The time-of-use window, as hours past midnight."""
    def parse(text, fallback):
        try:
            hh, mm = str(text).split(":")
            return int(hh) + int(mm) / 60.0
        except Exception:                                   # noqa: BLE001
            return fallback
    return (parse(assumptions.get("peak_start"), 18.5),
            parse(assumptions.get("peak_end"), 22.5))


# Karachi keeps no daylight saving: its clock is UTC + 5 all year.
PKT_SECONDS = PKT.utcoffset(None).total_seconds()
DAY_SECONDS = 86400.0


def local_seconds(t):
    """A moment as seconds on Karachi's clock (seconds since 1 Jan 1970 as
    the wall clock here reads). A time with no zone is taken as Karachi's
    already, as split_peak always took it."""
    t = pd.Timestamp(t)
    if t.tzinfo is not None:
        return t.value / 1e9 + PKT_SECONDS
    return t.value / 1e9


def split_seconds(s, e, window):
    """split_peak on Karachi-clock seconds: (minutes off-peak, minutes peak).

    Plain arithmetic: the ledger asks this some thirteen thousand times a
    day of rooms, and with Timestamps it was half of a page's load (18 Nov,
    2.6 of 5.8 seconds a day)."""
    if e <= s:
        return 0.0, 0.0
    lo, hi = window[0] * 3600.0, window[1] * 3600.0
    day = (s // DAY_SECONDS) * DAY_SECONDS
    peak = 0.0
    while day < e:
        overlap = min(e, day + hi) - max(s, day + lo)
        if overlap > 0:
            peak += overlap
        day += DAY_SECONDS
    total = (e - s) / 60.0
    peak /= 60.0
    return max(0.0, total - peak), min(peak, total)


def split_peak(start, end, window):
    """Minutes of one interval inside and outside the peak window.

    An interval can run over midnight and over several days -- a room left
    cooled from Friday evening to Monday morning is one interval -- so this
    walks it a day at a time rather than assuming it fits in one.
    """
    if end <= start:
        return 0.0, 0.0
    # The window is Karachi's clock. The events arrive in UTC, and a UTC
    # midnight plus 18.5 hours is 23:30 here: until 11 Nov the "peak"
    # hours counted were half past eleven at night to half past three.
    return split_seconds(local_seconds(start), local_seconds(end), window)


def by_hours(start, end, hours):
    """[start, end) cut where the working day begins and ends.

    Returns (from, to, working) pieces. Walked in half hours, which is as
    fine as any operating window here turns over.
    """
    out = []
    cursor = start
    while cursor < end:
        nxt = min(end, cursor.floor("30min") + pd.Timedelta(minutes=30))
        working = in_operations(cursor, hours)
        if out and out[-1][2] == working and out[-1][1] == cursor:
            out[-1] = (out[-1][0], nxt, working)
        else:
            out.append((cursor, nxt, working))
        cursor = nxt
    return out


def cooled_while_empty(recent, rooms, since, until, window, hours=None,
                       part=None):
    """Minutes rooms sat empty, split by whether the hour was peak.

    Only rooms with a unit that can be switched off, because a corridor's
    empty hours are not money. Where a unit has been calibrated and read as
    off, those minutes are left out: the room was empty and already dealt
    with, and counting it would invent waste that did not happen.

    part: None for every hour; "working" or "after" for only the hours
    inside or outside the working day. The two are not alike. An empty
    room at three in the afternoon very likely has its unit running; at
    three in the morning, with no calibration to say, nobody knows.
    """
    off_total = peak_total = 0.0
    wanted = set(rooms)
    for room, rows in recent[recent["room"].isin(wanted)].groupby("room"):
        rows = rows.sort_values("timestamp")
        stamps = list(rows["timestamp"]) + [until]
        states = list(rows["status"])
        acs = (list(rows["ac_state"]) if "ac_state" in rows.columns
               else [None] * len(states))
        for i, state in enumerate(states):
            if state != "empty":
                continue
            if acs[i] == "off":
                continue
            began, ended = max(stamps[i], since), min(stamps[i + 1], until)
            if ended <= began:
                continue
            if part is None:
                pieces = [(began, ended)]
            else:
                want = part == "working"
                pieces = [(a, b) for a, b, w in by_hours(began, ended, hours)
                          if w == want]
            for a, b in pieces:
                off, peak = split_peak(a, b, window)
                off_total += off
                peak_total += peak
    return off_total, peak_total


def cooled_while_empty_windows(recent, rooms, windows, window):
    """cooled_while_empty(recent, rooms, since, until, window) for each
    (since, until) of windows, as [(off, peak)] -- the same figures, with
    the rows split by room once and each window reading only the rows that
    reach into it. 3 Dec: the Energy tab's 23 windows each walked the
    whole month of every room's rows (3 s of the tab)."""
    from bisect import bisect_left, bisect_right
    wanted = set(rooms)
    per_room = []
    for room, rows in recent[recent["room"].isin(wanted)].groupby("room"):
        rows = rows.sort_values("timestamp")
        per_room.append((list(rows["timestamp"]), list(rows["status"]),
                         list(rows["ac_state"]) if "ac_state" in rows.columns
                         else [None] * len(rows)))
    out = []
    for since, until in windows:
        off_total = peak_total = 0.0
        for stamps, states, acs in per_room:
            n = len(stamps)
            lo = max(0, bisect_right(stamps, since) - 1)
            hi = bisect_left(stamps, until)
            for i in range(lo, hi):
                if states[i] != "empty" or acs[i] == "off":
                    continue
                nxt = stamps[i + 1] if i + 1 < n else until
                began, ended = max(stamps[i], since), min(nxt, until)
                if ended <= began:
                    continue
                off, peak = split_peak(began, ended, window)
                off_total += off
                peak_total += peak
        out.append((off_total, peak_total))
    return out


def money(off_minutes, peak_minutes, assumptions):
    """Rupees, at the marginal rate for each kind of hour.

    Marginal, not average: fixed charges do not change when a unit goes off,
    so the average on a bill overstates what a switch is worth.
    """
    kw = float(assumptions.get("unit_kw", 1.2) or 1.2)
    off_rate = float(assumptions.get("tariff_rs_per_kwh", 67) or 67)
    peak_rate = float(assumptions.get("peak_rs_per_kwh", off_rate) or off_rate)
    off_kwh = off_minutes / MINUTES * kw
    peak_kwh = peak_minutes / MINUTES * kw
    return (off_kwh, peak_kwh, off_kwh * off_rate + peak_kwh * peak_rate)


def enrich_bills(bills):
    """The two columns every reader of a bill wants, added once.

    `month` and `rs_per_unit` are not in the table; they are derived. They
    used to be derived inside load_bills, which meant a caller that got its
    bills from anywhere else -- meters_view.load, as the dashboard's
    analysis page does -- held a frame missing both, and found out by
    raising KeyError halfway down a rendered page.

    Idempotent, so it is safe to call on a frame that has been through it.
    """
    if bills.empty:
        return bills
    bills = bills.copy()
    s, e = (pd.to_datetime(bills[k]) for k in ("period_start", "period_end"))
    # 23 Dec: a row that is a whole calendar month is K-Electric's name for a
    # bill, not its days (bill_entry.real_period). `billed`: the first of the
    # month K-Electric calls it by -- what a bill is named and matched by.
    if "typed_start" not in bills.columns:
        bills["typed_start"], bills["typed_end"] = s, e
    real = [bill_entry.real_period(a, b) for a, b in zip(s, e)]
    bills["period_start"] = pd.to_datetime([r[0] for r in real])
    bills["period_end"] = pd.to_datetime([r[1] for r in real])
    bills["billed"] = pd.to_datetime([r[1].replace(day=1) for r in real])
    # the same bill once by its name and once with its dates: the dates
    named = pd.Series([bill_entry.by_name(a, b) for a, b in zip(
        bills["typed_start"], bills["typed_end"])], index=bills.index)
    if "meter" in bills.columns and named.any() and not named.all():
        dated = set(zip(bills["meter"][~named], bills["billed"][~named]))
        twice = [n and (m, b) in dated for n, m, b in zip(
            named, bills["meter"], bills["billed"])]
        bills = bills[[not t for t in twice]].copy()
    bills["month"] = bills["billed"].dt.strftime("%b %y")
    bills["rs_per_unit"] = (bills["amount_rs"].astype(float)
                            / bills["units"].astype(float))
    return bills


def load_bills(conn):
    return enrich_bills(pd.read_sql_query(
        "SELECT meter, period_start, period_end, units, amount_rs, note"
        " FROM meter_bills ORDER BY period_start", conn))


def impossible_months(bills, meters):
    """Bills that ask for more than the connection can physically deliver."""
    if bills.empty or meters.empty:
        return bills.iloc[0:0]
    loads = dict(zip(meters["code"], meters.get("sanctioned_kw",
                                                [None] * len(meters))))
    flags = []
    for _, b in bills.iterrows():
        kw = loads.get(b["meter"])
        if not kw or pd.isna(kw):
            flags.append(False)
            continue
        days = (pd.to_datetime(b["period_end"])
                - pd.to_datetime(b["period_start"])).days + 1
        flags.append(float(b["units"]) > float(kw) * 24 * days * 1.02)
    return bills[pd.Series(flags, index=bills.index)]


def tariff_from_bills(bills, skip_impossible=True, meters=None):
    """Rupees a unit, from the bills, with the impossible months left out."""
    if bills.empty:
        return None, 0
    use = bills
    if skip_impossible and meters is not None:
        bad = impossible_months(bills, meters)
        use = bills[~bills.index.isin(bad.index)]
    if use.empty:
        return None, 0
    units = use["units"].astype(float).sum()
    amount = use["amount_rs"].astype(float).sum()
    return (amount / units if units else None), len(use)
