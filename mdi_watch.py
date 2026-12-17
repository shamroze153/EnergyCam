"""MDI watch (17 Dec): when the ACs the cameras read run together.

KE's MDI is the month's highest half hour of demand, and on A2-B the fixed
charge is the MDI x Rs 1,250 a month (the Nov-26 bills: 140-H ground floor
34 kW on 19 sanctioned, 141-C's cafe meter 31 on 19). The cameras know,
pass by pass, how many units each read room has running: this finds, per
meter (140-H) or block (141), the half hour when the most run at once on
working days, how many of those were in empty rooms, and the half hour
when the most switched on together -- the two things that can be moved.

Only units a camera reads are counted, and it says so: a rated-kW guess
is never set beside the meter's MDI as if measured (CLAUDE.md, 1 Dec).
Pure: rows in, figures and chat lines out. Shamroze: "keep it short and
like chatbot me daldo" -- it lives in the chat, not on a page.
"""

from bisect import bisect_right
from collections import Counter

SLOT = 1800                 # KE's MDI half hour, seconds
STEP = 300                  # a look every five minutes
# room_events holds changes only: a reading stands until the room's next
# row, but only while the loop was alive (its beats, `alive`)
FIXED_RS_KW = 1250          # A2-B fixed charge a kW of MDI a month
LABEL = {"gf_basement": "140-H ground + basement",
         "first_cafe": "140-H first floor + cafe"}
BILL_METERS = {"gf_basement": ["140-H no. 1"], "first_cafe": ["140-H no. 2"]}


def group_of(campus, meter, floor, building, name):
    """The meter or block a room's ACs draw on: rooms.yaml's `meter:`,
    else 140-H by floor, else 141's block; None when it cannot be said."""
    def s(v):
        return v.strip() if isinstance(v, str) and v.strip() else None
    meter, floor, building = s(meter), s(floor), s(building)
    if meter:
        return meter
    name = str(name)
    if name.startswith("141") or s(campus) in ("141-C/D", "141"):
        b = building or ("141-C" if name.startswith("141-C") else
                         "141-D" if name.startswith("141-D") else None)
        return b
    if floor in ("Ground floor", "Basement"):
        return "gf_basement"
    if floor in ("First floor", "Cafe", "Second floor"):
        return "first_cafe"
    return None


def units_of(n, state):
    """A row's units seen running: the count where written, 0 for off, 1
    for on without a count, None for no reading."""
    if n is not None and n == n:
        return int(n)
    if state == "off":
        return 0
    if state == "on":
        return 1
    return None


def hhmm(slot):
    m = slot * 30
    return "%02d:%02d" % (m // 60, m % 60)


def _alive_test(alive):
    """alive: [(start, end)] epoch spans the loop was alive (in order), or
    None for always. -> t -> bool."""
    if alive is None:
        return lambda t: True
    spans = sorted(alive)
    starts = [a for a, _ in spans]

    def test(t):
        i = bisect_right(starts, t) - 1
        return i >= 0 and t < spans[i][1]
    return test


def watch(rows, rooms, days, alive=None):
    """rows: [(room, t, units, people)] -- t in epoch seconds, units from
    units_of (None = no reading), changes only (a row stands till the
    next); rooms: {room: (group, kw_each)}; days: the working days' local
    midnights, epoch seconds; alive: the loop's live spans (None = always).
    -> {group: {"days", "peak_slot", "peak_units",
    "max_units", "empty_units", "empty_kw", "rush_slot", "rush_starts",
    "rush_rooms" [(room, days)]}}"""
    by = {}
    for room, t, u, p in sorted(rows, key=lambda r: (r[0], r[1])):
        if room in rooms:
            by.setdefault(room, []).append((t, u, p))
    times = {r: [x[0] for x in v] for r, v in by.items()}
    groups = sorted({g for g, _ in rooms.values()})
    live = _alive_test(alive)
    out = {}
    for g in groups:
        mine = [r for r in by if rooms[r][0] == g]
        if not mine:
            continue
        peaks, empties, empty_kw, maxes = [], [], [], []
        starts = Counter()
        started = Counter()
        for d0 in days:
            n = SLOT // STEP
            units = [0.0] * 48
            empty = [0.0] * 48
            ekw = [0.0] * 48
            seen = [0] * 48
            for k in range(48 * n):
                t = d0 + k * STEP
                if not live(t):
                    continue
                tot = emp = kw = 0.0
                known = False
                for r in mine:
                    i = bisect_right(times[r], t) - 1
                    if i < 0:
                        continue
                    _, u, p = by[r][i]
                    if u is None:
                        continue
                    known = True
                    tot += u
                    if u and p is not None and p == p and int(p) == 0:
                        emp += u
                        kw += u * rooms[r][1]
                if known:
                    s = k // n
                    units[s] += tot
                    empty[s] += emp
                    ekw[s] += kw
                    seen[s] += 1
            avg = [units[s] / seen[s] if seen[s] else None for s in range(48)]
            if not any(a for a in avg if a):
                continue
            top = max(range(48), key=lambda s: (avg[s] or 0, -s))
            peaks.append(top)
            maxes.append(avg[top])
            empties.append(empty[top] / seen[top])
            empty_kw.append(ekw[top] / seen[top])
            # switch-ons: a room's units rising from one row to the next,
            # the loop alive just before (else when it rose is not known)
            for r in mine:
                rs = by[r]
                lo = max(0, bisect_right(times[r], d0) - 1)
                hi = bisect_right(times[r], d0 + 86400)
                for (t0, u0, _), (t1, u1, _) in zip(rs[lo:hi], rs[lo + 1:hi]):
                    if t1 < d0 or u0 is None or u1 is None or \
                            not live(t1 - STEP):
                        continue
                    if u1 > u0:
                        s = int((t1 - d0) // SLOT)
                        starts[s] += u1 - u0
                        started[(r, s, d0)] = 1
        nd = len(peaks)
        if not nd:
            continue
        usual = Counter(peaks).most_common()
        best = max(c for _, c in usual)
        peak_slot = min(s for s, c in usual if c == best)
        rush = max(starts, key=lambda s: (starts[s], -s)) if starts else None
        rr = Counter(r for (r, s, _) in started if s == rush)
        out[g] = {"days": nd, "peak_slot": peak_slot,
                  "peak_units": sum(maxes) / nd, "max_units": max(maxes),
                  "empty_units": sum(empties) / nd,
                  "empty_kw": sum(empty_kw) / nd,
                  "rush_slot": rush,
                  "rush_starts": starts[rush] / nd if rush is not None else 0,
                  "rush_rooms": sorted(((r, c) for r, c in rr.items()
                                        if c >= max(2, nd * 0.3)),
                                       key=lambda x: (-x[1], x[0]))}
    return out


def bill_line(group, meters):
    """The latest bill's MDI against the sanctioned load for a group, from
    campus_bills.summary's meters."""
    names = BILL_METERS.get(group) or [m["meter"] for m in meters
                                       if m["campus"] == group]
    got = [m for m in meters if m["meter"] in names and m.get("mdi_kw")]
    if not got:
        return None
    # short: the meter furthest over its sanctioned load
    m = max(got, key=lambda m: (m["mdi_kw"] - (m["sanctioned_kw"] or 0),
                                m["mdi_kw"]))
    return "MDI %.0f kW on %.0f sanctioned" % (m["mdi_kw"], m["sanctioned_kw"])


def short_room(name):
    for cut in (" (1st floor)", " (2nd floor)", " (ground floor)"):
        name = name.replace(cut, "")
    return name


def chat_lines(w, meters=None):
    """Short, the chat's way: a line a meter, then what to do."""
    if not w:
        return ["Not enough camera readings of the ACs yet for the peak."]
    out = ["**Peak half hour (MDI)** — ACs the cameras read, last %d "
           "working days:" % max(x["days"] for x in w.values())]
    kw = 0.0
    rush = None
    order = ["gf_basement", "first_cafe", "141-C", "141-D"]
    for g in sorted(w, key=lambda g: (order.index(g) if g in order else 9,
                                      g)):
        x = w[g]
        line = "• %s: %s–%s, ~%.0f running" % (
            LABEL.get(g, g), hhmm(x["peak_slot"]), hhmm(x["peak_slot"] + 1),
            x["peak_units"])
        if x["empty_units"] >= 0.5:
            line += " (%.0f in empty rooms)" % x["empty_units"]
        b = bill_line(g, meters or [])
        if b:
            line += ". Bill: %s" % b
        out.append(line + ".")
        kw += x["empty_kw"]
        if x["rush_rooms"] and (rush is None or x["rush_starts"] >
                                rush[1]["rush_starts"]):
            rush = (g, x)
    if kw >= 1:
        out.append("Empty rooms' ACs off at that hour: ~%.0f kW off the "
                   "peak, about Rs %s a month on the fixed charge (estimate)."
                   % (kw, "{:,.0f}".format(kw * FIXED_RS_KW)))
    if rush:
        g, x = rush
        names = ", ".join(short_room(r) for r, _ in x["rush_rooms"][:4])
        out.append("Most switch on together at %s (%s): %s. Start them "
                   "15 min apart." % (hhmm(x["rush_slot"]), LABEL.get(g, g),
                                      names))
    return out
