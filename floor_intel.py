"""3D Floor Intelligence (3 Dec): what the 3D's floor, room, seating,
space, what-if, replay, energy, health and briefing views say.

Shamroze's brief: a manager enters the 3D building, picks a floor and at
once sees how many people work there, how many seats there are and are
needed, which rooms are under-used, how many ACs there are and what they
cost, when the space is used, where seating and energy can be saved, and
what to do next. Every number comes from data the system already has --
the loop's room counts (live and the history), HR's seating sheet
(seating.yaml), the AC ledger (energy_rooms, via ledger_data) and the
desks the cameras find -- and says which it is:

  live      the cameras' latest pass
  history   the last working days the cameras watched, office hours
  estimate  the AC ledger (rated kW x duty for units no camera reads)
  sheet     HR's seating sheet

A figure there is no data for is None, and the page says "Data
unavailable". A room the cameras did not read is "not watched", never
empty. Rooms and floors only -- never a person.

Pure: no Streamlit, no database. rooms_dashboard gathers the inputs.
"""
from bisect import bisect_right

import seating

NEED_BUFFER = 0.15        # seats needed: the 4-in-5-days busiest moment +15%
UNDER = 0.25              # busiest moment under this share of seats: under-used
FULL = 0.90               # this share or more: approaching capacity
LEAST_DAYS = 5            # fewer working days watched: no recommendation
FLOOR_NAMES = {-1: "Basement", 0: "Ground floor", 1: "First floor",
               2: "Cafe floor", 3: "Roof"}
FLOOR_NAMES_141 = {0: "Ground floor", 1: "First floor", 2: "Second floor",
                   3: "Roof"}


def floor_name(level, campus="140-H"):
    names = FLOOR_NAMES_141 if str(campus).startswith("141") else FLOOR_NAMES
    return names.get(level, "Level %s" % level)


def members(place):
    """The loop's rooms a 3D place is made of (an area's members, or itself)."""
    return list(place.get("members") or [place["name"]])


# ----------------------------------------------------------------- seats
def seats_by_room(spaces):
    """{room: {"seats", "space", "shared"}} from seating.yaml's spaces: a
    space's desks over its rooms (shared evenly where it has several, and
    said so). The sheet is the one source of truth for installed seats."""
    out = {}
    for s in spaces or []:
        rooms = list(s.get("rooms") or [])
        if not rooms:
            continue
        n = sheet_seats(s)
        # whole seats that add up to the sheet's (3 Dec: 51 over two rooms
        # came to 52, each rounded up)
        base, extra = divmod(int(n), len(rooms))
        for i, r in enumerate(rooms):
            out[r] = {"seats": base + (1 if i < extra else 0),
                      "space": s.get("name"), "shared": len(rooms) > 1}
    return out


def sheet_seats(space):
    ov = space.get("override")
    return int((ov.get("seats") if isinstance(ov, dict) else None) or
               space.get("seats") or 0)


SHEET_FLOORS = {"Basement": -1, "Ground floor": 0, "First floor": 1,
                "Second floor": 2, "Cafe": 2, "Cafe floor": 2}


def sheet_by_floor(spaces, campus):
    """{level: {"seats", "no_camera"}}: the sheet's seats on each floor of a
    campus, and those in spaces no camera sees (left out of the 3D's
    rooms, never guessed into them)."""
    out = {}
    for s in spaces or []:
        if str(s.get("campus")) != str(campus):
            continue
        lv = SHEET_FLOORS.get(str(s.get("floor") or "").strip())
        if lv is None:
            continue
        x = out.setdefault(lv, {"seats": 0, "no_camera": 0})
        x["seats"] += sheet_seats(s)
        if not s.get("rooms"):
            x["no_camera"] += sheet_seats(s)
    return out


# --------------------------------------------------------------- history
def profile(day_minutes, work):
    """One room (or a floor's rooms added up) over the days watched.

    day_minutes: [(date, 1440 values)] -- people each minute, None where
    not watched. Returns None when no day was watched enough, else
    {days, period: (first, last), peak (the usual day's busiest moment,
    held 10 min), top, p80, avg (people on average in the office hours),
    busy (share of watched minutes with somebody in), hourly [avg people
    per office hour], busiest_h, quietest_h, weekday {Mon: avg}}."""
    figs, hours, dates, wk = [], [], [], {}
    for d, m in day_minutes or []:
        f = seating.day_figures(m, work)
        if not f:
            continue
        figs.append(f)
        dates.append(d)
        hours.append(seating.hourly(m, work))
        wk.setdefault(str(getattr(d, "strftime", lambda x: d)("%a"))[:3],
                      []).append(f["mean"])
    s = seating.summary(figs)
    if not s:
        return None
    n = max(len(h) for h in hours)
    hourly = []
    for i in range(n):
        vals = [h[i] for h in hours if i < len(h) and h[i] is not None]
        hourly.append(round(sum(vals) / len(vals), 2) if vals else None)
    known = [(v, i) for i, v in enumerate(hourly) if v is not None]
    h0 = int(work[0])
    return {"days": s["days"], "period": (str(min(dates)), str(max(dates))),
            "peak": s["peak"], "top": s["top"], "p80": s.get("p80", s["peak"]),
            "avg": round(s["mean"], 2), "busy": round(s["busy"], 3),
            "hourly": hourly,
            # a tie goes to the earliest hour
            "busiest_h": h0 + max(known, key=lambda t: (t[0], -t[1]))[1]
            if known else None,
            "quietest_h": h0 + min(known)[1] if known else None,
            "weekday": {k: round(sum(v) / len(v), 2) for k, v in wk.items()}}


def need(prof):
    """Seats needed: the busiest moment 4 days in 5 reach, plus 15%."""
    if not prof:
        return None
    return int(-(-prof["p80"] * (1 + NEED_BUFFER) // 1))


# ---------------------------------------------------------------- energy
def energy_of(rows_by_day):
    """A room's AC from the ledger: {"today": {...}, "week": {...}} --
    today so far, and the average day over the finished days. Estimated
    unless basis is "read" (a camera reads every unit); waste is only what
    a camera saw."""
    def pick(r):
        # on_h: hours its units ran (read by a camera, or, in a room nobody
        # reads, taken to run while people were in); assumed_on_h: a part-
        # read room's unread units, taken to run. The room's AC hours are
        # the longer of the two (they overlap; added, a day passed 24 h)
        return {"on_h": r.get("on_h", 0.0),
                "assumed_on_h": r.get("assumed_on_h", 0.0),
                "hours": max(r.get("on_h", 0.0), r.get("assumed_on_h", 0.0)),
                "kwh": r.get("kwh", 0.0),
                "rs": r.get("rs", 0.0), "peak_kwh": r.get("peak_kwh", 0.0),
                "peak_rs": r.get("peak_rs", 0.0),
                "seen_waste_rs": r.get("seen_waste_rs", 0.0),
                "measured_kwh": r.get("measured_kwh", 0.0),
                "basis": r.get("basis")}
    today, past = None, []
    for day, row, so_far in rows_by_day or []:
        if row is None:
            continue
        if so_far:
            today = pick(row)
        else:
            past.append(pick(row))
    week = None
    if past:
        week = {k: sum(p[k] for p in past) / len(past)
                for k in ("on_h", "assumed_on_h", "hours", "kwh", "rs",
                          "peak_kwh", "peak_rs", "seen_waste_rs",
                          "measured_kwh")}
        week["days"] = len(past)
        week["basis"] = past[-1]["basis"]
        week["month_rs"] = week["rs"] * 30
    return {"today": today, "week": week} if (today or week) else None


# ------------------------------------------------------------------ build
def profiles(places, history, seats, work):
    """The history's part of build(), which does not move inside a day:
    {"rooms": {place: profile}, "floors": {level: (all places' profile,
    desk rooms' profile)}} -- the slow part (every room, every minute of
    every day watched), so the dashboard keeps it."""
    rooms, floors = {}, {}
    for p in places:
        names = members(p)
        rooms[p["name"]] = profile(
            [(d, seating.combined([m[n] for n in names if n in m])
              if any(n in m for n in names) else [None] * 1440)
             for d, m in history or []], work)
        floors.setdefault(p.get("level", 0), []).append(p)
    out_f = {}
    for level, ps in floors.items():
        names = [n for p in ps for n in members(p)]
        desk_names = [n for p in ps for n in members(p)
                      if any(x in seats for x in members(p))]
        fh = profile([(d, seating.combined([m[n] for n in names if n in m]))
                      for d, m in history or []
                      if any(n in m for n in names)], work)
        dh = profile([(d, seating.combined([m[n] for n in desk_names
                                             if n in m]))
                      for d, m in history or []
                      if any(n in m for n in desk_names)], work) \
            if desk_names else None
        out_f[level] = (fh, dh)
    return {"rooms": rooms, "floors": out_f}


def build(places, live, history, seats, ledgers, work, campus="140-H",
          desks=None, people_at=None, units=None, now=None, sheet=None,
          stale_min=None, prof=None):
    """Everything the 3D's intelligence views need, for one campus.

    places: the 3D's places (twin_rooms.campus_rooms); live: {room:
    {"status", "people", "ac", "units_on"}}; history: [(date, {room:
    minutes})] over the working days; seats: seats_by_room(); ledgers:
    [(date, [ledger rows], so_far)] (rooms_dashboard.week_ledgers); work:
    the office hours; desks / people_at: {room: [[x, y]]} on the plan
    (this laptop only, else None); units: {room: (installed, read)}."""
    desks, people_at, units = desks or {}, people_at or {}, units or {}
    if stale_min is not None:
        # the loop silent: nothing is live -- every room "not watched", never
        # the last state carried on as if it were now
        live, people_at = {}, {}
    prof = prof or profiles(places, history, seats, work)
    by_led = {}
    for day, rows, so_far in ledgers or []:
        for r in rows or []:
            by_led.setdefault(r["room"], []).append((day, r, so_far))
    rooms, floors = {}, {}
    for p in places:
        names = members(p)
        lv = [live.get(n) or {} for n in names]
        known = [x for x in lv if x.get("status") in ("occupied", "empty")]
        people = sum(int(x.get("people") or (1 if x.get("status") ==
                                             "occupied" else 0))
                     for x in known) if known else None
        status = ("occupied" if people else "empty") if known else \
            "not watched"
        hist = prof["rooms"].get(p["name"])
        st = [seats[n] for n in names if n in seats]
        n_seats = sum(s["seats"] for s in st) if st else None
        inst, read = 0, 0
        for n in names:
            a, b = (units or {}).get(n, (0, 0))
            inst, read = inst + int(a or 0), read + int(b or 0)
        on_seen = sum(int(x.get("units_on") or (1 if x.get("ac") == "on"
                                                 else 0))
                      for x in lv) if inst else 0
        en = None
        for n in names:
            e = energy_of(by_led.get(n))
            if e:
                en = e if en is None else _add_energy(en, e)
        mine_desks = []
        if p["name"] in desks:
            pts = people_at.get(p["name"])
            for x, y in desks[p["name"]]:
                if status == "not watched" or pts is None:
                    state = "unwatched"
                else:
                    near = any((x - a) ** 2 + (y - b) ** 2 <= 0.9 ** 2
                               for a, b in pts)
                    state = "occupied" if near else "empty"
                mine_desks.append([round(x - p["x"], 2), round(y - p["z"], 2),
                                   state])
        rooms[p["name"]] = {
            "level": p.get("level", 0), "floor": floor_name(p.get("level", 0),
                                                            campus),
            "status": status, "people": people,
            "seats": n_seats, "space": st[0]["space"] if st else None,
            "shared": any(s["shared"] for s in st),
            "occupied_seats": min(people, n_seats) if n_seats is not None
            and people is not None else None,
            "ac_units": inst, "ac_read": read,
            "ac_on_seen": on_seen if inst else None,
            "waste_now": bool(inst and status == "empty" and any(
                x.get("ac") == "on" for x in lv)),
            # cooled round the clock: a room of machines, whatever desks the
            # sheet gives it (22 Dec: "141 Data Centre: under-used")
            "machines": any(r.get("basis") == "always" for n in names
                            for _d, r, _s in by_led.get(n) or []),
            "hist": hist, "need": need(hist) if n_seats else None,
            "energy": en, "desks": mine_desks or None,
            # the desks the cameras find here (this laptop), against the
            # sheet: far fewer means part of the room is out of view
            "cam_desks": len(desks[p["name"]]) if p["name"] in desks
            else None}
        floors.setdefault(p.get("level", 0), []).append(p)
    out_floors = {}
    for level, ps in sorted(floors.items()):
        out_floors[str(level)] = floor_overview(
            level, ps, rooms, prof["floors"].get(level, (None, None)), work,
            campus)
        sh = (sheet or {}).get(level)
        out_floors[str(level)]["sheet_seats"] = sh["seats"] if sh else None
        out_floors[str(level)]["seats_no_camera"] = sh["no_camera"] if sh \
            else None
    recs = recommendations(rooms, out_floors)
    out = {"campus": campus, "work": list(work),
           "days": max((r["hist"]["days"] for r in rooms.values()
                        if r["hist"]), default=0),
           "period": _period(rooms), "rooms": rooms, "floors": out_floors,
           "recs": recs, "as_of": str(now) if now is not None else None,
           "stale_min": stale_min, "least_days": LEAST_DAYS,
           "desks_mapped": sum(1 for r in rooms.values() if r["desks"])}
    out["health"] = {lv: health(f, [rooms[p["name"]] for p in floors[int(lv)]])
                     for lv, f in out_floors.items()}
    out["brief"] = {lv: briefing(f, [r for r in recs if r["floor"] ==
                                     f["name"]], out["health"][lv])
                    for lv, f in out_floors.items()}
    out["brief"]["campus"] = briefing(campus_overview(out_floors, campus),
                                      recs, None)
    out["problems"] = {
        lv: problems(f, [(p["name"], rooms[p["name"]])
                         for p in floors[int(lv)]],
                     [r for r in recs if r["floor"] == f["name"]])
        for lv, f in out_floors.items()}
    every = [dict(p, floor=out_floors[lv]["name"])
             for lv, ps in out["problems"].items() for p in ps
             if p["kind"] != "data"]
    every.sort(key=lambda p: (p["rank"] > 2, -(p["spent_rs"] or 0),
                              p["rank"]))
    out["problems"]["campus"] = [dict(p, rank=i) for i, p in
                                 enumerate(every[:8], 1)]
    return out


def _add_energy(a, b):
    out = {}
    for part in ("today", "week"):
        x, y = a.get(part), b.get(part)
        if not x or not y:
            out[part] = x or y
            continue
        out[part] = {k: (x.get(k) or 0) + (y.get(k) or 0) for k in x
                     if isinstance(x.get(k), (int, float))}
        out[part]["basis"] = x.get("basis")
    return out


def _period(rooms):
    ps = [r["hist"]["period"] for r in rooms.values() if r["hist"]]
    return (min(p[0] for p in ps), max(p[1] for p in ps)) if ps else None


def floor_overview(level, places, rooms, hists, work, campus):
    """One floor's numbers (see the module's labels). hists: (all places'
    profile, desk rooms' profile), from profiles()."""
    mine = [rooms[p["name"]] for p in places]
    floor_hist, desk_hist = hists
    watched = [r for r in mine if r["status"] != "not watched"]
    seat_rooms = [r for r in mine if r["seats"]]
    seats = sum(r["seats"] for r in seat_rooms) if seat_rooms else None
    occ = sum(r["occupied_seats"] or 0 for r in seat_rooms
              if r["occupied_seats"] is not None) if seat_rooms else None
    empty = sum(r["seats"] - (r["occupied_seats"] or 0) for r in seat_rooms
                if r["status"] != "not watched") if seat_rooms else None
    unwatched_seats = sum(r["seats"] for r in seat_rooms
                          if r["status"] == "not watched") if seat_rooms \
        else None
    units = sum(r["ac_units"] for r in mine)
    read = sum(r["ac_read"] for r in mine)
    on_seen = sum(r["ac_on_seen"] or 0 for r in mine if r["ac_units"])
    today = [r["energy"]["today"] for r in mine
             if r["energy"] and r["energy"].get("today")]
    week = [r["energy"]["week"] for r in mine
            if r["energy"] and r["energy"].get("week")]
    return {
        "level": level, "name": floor_name(level, campus),
        "rooms": len(mine), "watched_now": len(watched),
        "seats": seats, "seats_needed": need(desk_hist) if seats else None,
        "occupied_seats": occ, "empty_seats": empty,
        "unwatched_seats": unwatched_seats,
        "people": sum(r["people"] or 0 for r in watched) if watched else None,
        "peak": floor_hist["peak"] if floor_hist else None,
        "top": floor_hist["top"] if floor_hist else None,
        "avg": floor_hist["avg"] if floor_hist else None,
        "desk_peak": desk_hist["p80"] if desk_hist else None,
        "occupancy_pct": round(100.0 * desk_hist["avg"] / seats, 1)
        if desk_hist and seats else None,
        "peak_pct": round(100.0 * desk_hist["p80"] / seats, 1)
        if desk_hist and seats else None,
        "busiest_h": floor_hist["busiest_h"] if floor_hist else None,
        "quietest_h": floor_hist["quietest_h"] if floor_hist else None,
        "hourly": floor_hist["hourly"] if floor_hist else None,
        "days": floor_hist["days"] if floor_hist else 0,
        "ac_units": units, "ac_read": read, "ac_on_seen": on_seen,
        "ac_h_today": sum(t.get("hours", t["on_h"]) for t in today)
        if today else None,
        "kwh_today": sum(t["kwh"] for t in today) if today else None,
        "rs_today": sum(t["rs"] for t in today) if today else None,
        "peak_rs_today": sum(t["peak_rs"] for t in today) if today else None,
        "waste_rs_today": sum(t["seen_waste_rs"] for t in today)
        if today else None,
        "rs_day": sum(w["rs"] for w in week) if week else None,
        "kwh_day": sum(w["kwh"] for w in week) if week else None,
        "ac_h_day": sum(w.get("hours", w["on_h"]) for w in week)
        if week else None,
        "waste_rs_day": sum(w["seen_waste_rs"] for w in week) if week else None,
        "month_rs": sum(w["rs"] for w in week) * 30 if week else None,
        "waste_now": [p["name"] for p in places if rooms[p["name"]]["waste_now"]],
    }


def campus_overview(floors, campus):
    """The floors added up, for the campus briefing."""
    fs = list(floors.values())

    def tot(k):
        v = [f[k] for f in fs if f.get(k) is not None]
        return sum(v) if v else None
    return {"name": "the whole campus (%s)" % campus, "rooms": tot("rooms"),
            "watched_now": tot("watched_now"), "seats": tot("seats"),
            "seats_needed": tot("seats_needed"), "people": tot("people"),
            "peak": None, "avg": None, "occupancy_pct": None,
            "days": max([f["days"] for f in fs] or [0]),
            "waste_now": [n for f in fs for n in f["waste_now"]],
            "waste_rs_today": tot("waste_rs_today"),
            "rs_today": tot("rs_today"), "ac_units": tot("ac_units"),
            "ac_read": tot("ac_read"), "ac_on_seen": tot("ac_on_seen")}


# ----------------------------------------------------- space optimisation
def recommendations(rooms, floors):
    """Evidence-based suggestions, rooms and floors (never a person): each
    {floor, room, kind, situation, evidence, demand, action, benefit,
    confidence}. Physical feasibility (dimensions, routes, fire exits,
    furniture) is never assumed."""
    out = []

    def conf(days, partial=False):
        if partial:
            return "low"
        return "high" if days >= 8 else "medium" if days >= 5 else "low"

    def seen_part(r):
        """The cameras find under 60% of the sheet's desks: part of the
        room may be out of view, so a low count proves little."""
        c, s = r.get("cam_desks"), r.get("seats")
        return c is not None and s and c < 0.6 * s
    for name, r in rooms.items():
        h, s = r["hist"], r["seats"]
        if (not h or not s or h["days"] < LEAST_DAYS or s < 4
                or r.get("machines")):
            continue
        ev = ("%d working days watched (%s to %s); the busiest moment 4 days "
              "in 5: %s people" % (h["days"], h["period"][0], h["period"][1],
                                  _n(h["p80"])))
        if seen_part(r):
            ev += ("; the cameras find only %d of its %d desks — part of the "
                   "room may be out of view" % (r["cam_desks"], s))
        if h["p80"] < UNDER * s:
            out.append({"floor": r["floor"], "room": name, "kind": "under-used",
                        "situation": "%d seats; usually %s at once at the "
                                     "busiest" % (s, _n(h["peak"])),
                        "evidence": ev, "demand": need(h),
                        "action": "Review: consolidate its desks or give the "
                                  "room another use (meeting, training, "
                                  "storage).",
                        "benefit": "about %d desks free%s" % (
                            s - need(h), "; its AC need not run for few"
                            if r["ac_units"] else ""),
                        "confidence": conf(h["days"], seen_part(r))})
        elif h["p80"] >= FULL * s:
            out.append({"floor": r["floor"], "room": name, "kind": "near capacity",
                        "situation": "%d seats; %s at once 4 days in 5 (most "
                                     "%s)" % (s, _n(h["p80"]), _n(h["top"])),
                        "evidence": ev, "demand": need(h),
                        "action": "Review: add desks here or move a team to a "
                                  "floor with spare seats.",
                        "benefit": "seats for the people who come on the busy "
                                   "days",
                        "confidence": conf(h["days"])})
    spare = []
    short = []
    for lv, f in floors.items():
        if f["seats"] is None or f["seats_needed"] is None or \
                f["days"] < LEAST_DAYS:
            continue
        gap = f["seats"] - f["seats_needed"]
        ev = ("%d working days watched; desk rooms' busiest moment 4 days in "
              "5: %s people" % (f["days"], _n(f["desk_peak"])))
        mine = [r for r in rooms.values() if r["floor"] == f["name"]
                and r.get("seats")]
        part = [r for r in mine if seen_part(r)]
        if part:
            ev += ("; in %d of its desk rooms the cameras find under 60%% of "
                   "the sheet's desks — part may be out of view" % len(part))
        if gap >= max(4, 0.15 * f["seats"]):
            if not part:
                spare.append((f, gap))      # only a floor fully seen gives
            out.append({"floor": f["name"], "room": None, "kind": "excess seats",
                        "situation": "%d seats installed; about %d needed"
                                     % (f["seats"], f["seats_needed"]),
                        "evidence": ev, "demand": f["seats_needed"],
                        "action": "Review reallocating %d-%d seats or closing "
                                  "part of the floor on quiet days."
                                  % (max(1, int(gap * 0.6)), gap),
                        "benefit": "%d seats free at the busiest moment" % gap,
                        "confidence": conf(f["days"], bool(part))})
        elif gap < 0:
            if not part:
                short.append((f, -gap))
            out.append({"floor": f["name"], "room": None, "kind": "shortage",
                        "situation": "%d seats installed; about %d needed"
                                     % (f["seats"], f["seats_needed"]),
                        "evidence": ev, "demand": f["seats_needed"],
                        "action": "Review adding %d seats here." % -gap,
                        "benefit": "a seat for everyone at the busiest moment",
                        "confidence": conf(f["days"])})
    for f, n in short:
        for g, m in spare:
            k = min(n, m)
            if k:
                out.append({"floor": f["name"], "room": None, "kind": "relocate",
                            "situation": "%s is short of %d seats; %s has %d "
                                         "spare" % (f["name"], n, g["name"], m),
                            "evidence": "the two floors' figures above",
                            "demand": f["seats_needed"],
                            "action": "Review moving %d seats from %s to %s "
                                      "(layout, routes and fire exits not "
                                      "verified)." % (k, g["name"], f["name"]),
                            "benefit": "%s's shortage covered" % f["name"],
                            # both floors watched 5+ days and fully seen;
                            # the layout itself is never verified
                            "confidence": "medium" if min(f["days"],
                                                          g["days"]) >= 8
                            else "low"})
    order = {"shortage": 0, "near capacity": 1, "relocate": 2,
             "excess seats": 3, "under-used": 4}
    return sorted(out, key=lambda r: (order.get(r["kind"], 9), r["floor"],
                                      r["room"] or ""))


# ------------------------------------------------------------------ health
def health(f, rooms):
    """Four dimensions for a floor, each with its inputs and how it is
    worked out; None where the data does not support it. No overall score
    is made up from them."""
    util = None
    if f["seats"] and f.get("peak_pct") is not None:
        util = {"value": f["peak_pct"], "unit": "%",
                "how": "seats in use at the busiest moment (4 days in 5) / "
                       "seats installed; 50-85% is a well-used floor",
                "band": "under-used" if f["peak_pct"] < 35 else
                        "crowded" if f["peak_pct"] > 90 else "well used"}
    read_rs = sum((r["energy"]["week"] or {}).get("rs", 0) for r in rooms
                  if r["energy"] and r["energy"].get("week") and r["ac_read"])
    waste = sum((r["energy"]["week"] or {}).get("seen_waste_rs", 0)
                for r in rooms if r["energy"] and r["energy"].get("week"))
    energy = None
    if read_rs > 0:
        energy = {"value": round(100.0 * (1 - waste / read_rs), 1), "unit": "%",
                  "how": "share of the camera-read ACs' rupees spent with "
                         "people in (100% = none in empty rooms), average day"}
    data = None
    if f["rooms"]:
        data = {"value": round(100.0 * f["watched_now"] / f["rooms"], 1),
                "unit": "%", "how": "places whose cameras answered the last "
                                    "pass; AC units a camera reads: %d of %d"
                                    % (f["ac_read"], f["ac_units"])}
    return {"utilization": util, "energy": energy,
            "maintenance": None, "data": data,
            "maintenance_note": "no maintenance records in the system yet "
                                "(Odoo tickets are planned)"}


# ---------------------------------------------------------------- problems
def problems(f, rooms, recs):
    """A floor's problems, the most pressing and costly first: [{rank,
    title, kind (live / history / estimate / data), spent_rs (over spent_days
    finished days; None where no rupees are known), evidence, action}]. Rupees only where the ledger
    supports them: waste only for units a camera saw running empty."""
    out = []
    for name, r in rooms:
        e = r.get("energy") or {}
        w, t = e.get("week") or {}, e.get("today") or {}
        short = name.replace("140-H ", "")
        if r.get("waste_now"):
            out.append({"sev": 1, "kind": "live",
                        "title": "%s: AC running with nobody in, now" % short,
                        "spent_rs": (w.get("seen_waste_rs") or 0)
                        * w.get("days", 0) or None,
                        "spent_days": w.get("days", 0),
                        "evidence": "a camera sees the unit on and the room "
                                    "empty; Rs %s seen wasted today so far"
                                    % format(int(round(t.get("seen_waste_rs")
                                                       or 0)), ","),
                        "action": "Switch it off now; ask the room's team to "
                                  "switch off when they leave."})
        elif (w.get("seen_waste_rs") or 0) >= 20:
            out.append({"sev": 2, "kind": "history",
                        "title": "%s: AC seen running with nobody in" % short,
                        "spent_rs": w["seen_waste_rs"] * w.get("days", 0)
                        or None, "spent_days": w.get("days", 0),
                        "evidence": "Rs %s a day on average over %d days "
                                    "(camera-read units only)"
                                    % (format(int(round(w["seen_waste_rs"])),
                                              ","), w.get("days", 0)),
                        "action": "Agree an off time with the room's team; "
                                  "the closed-loop email will follow it."})
    by_room = dict(rooms)
    for rec in recs:
        r = by_room.get(rec["room"]) if rec["room"] else None
        ac = ((r or {}).get("energy") or {}).get("week") or {}
        if rec["kind"] in ("shortage", "near capacity"):
            out.append({"sev": 3, "kind": "history",
                        "title": "%s: %s" % ((rec["room"] or rec["floor"])
                                             .replace("140-H ", ""),
                                             rec["kind"]),
                        "spent_rs": None, "evidence": rec["evidence"],
                        "action": rec["action"]})
        elif rec["kind"] == "under-used":
            out.append({"sev": 4, "kind": "history",
                        "title": "%s: under-used" % rec["room"]
                        .replace("140-H ", ""),
                        "spent_rs": None, "ac_month_rs": ac.get("rs", 0) * 30
                        if ac else None,
                        "evidence": rec["evidence"] + (
                            "; its AC costs about Rs %s a month (estimate)"
                            % format(int(round(ac["rs"] * 30)), ",")
                            if ac and ac.get("rs") else ""),
                        "action": rec["action"]})
        elif rec["kind"] in ("excess seats", "relocate"):
            out.append({"sev": 5, "kind": "history",
                        "title": "%s: %s" % (rec["floor"], rec["kind"]),
                        "spent_rs": None, "evidence": rec["evidence"],
                        "action": rec["action"]})
    if f.get("rooms") and f.get("watched_now") is not None and \
            f["watched_now"] < f["rooms"]:
        out.append({"sev": 6, "kind": "data",
                    "title": "%d place%s not watched now"
                    % (f["rooms"] - f["watched_now"],
                       "" if f["rooms"] - f["watched_now"] == 1 else "s"),
                    "spent_rs": None,
                    "evidence": "their cameras did not answer the last pass",
                    "action": "Check the recorder or camera (Camera health)."})
    out.sort(key=lambda p: (p["sev"], -(p["spent_rs"] or 0)))
    for i, p in enumerate(out, 1):
        p["rank"] = i
        p.pop("sev", None)
    return out


# ---------------------------------------------------------------- briefing
def briefing(f, recs, h):
    """A short briefing from the figures only -- no fact that is not in
    them. Unwatched rooms are said, never called empty."""
    if not f:
        return ""
    parts = []
    if f.get("people") is not None:
        parts.append("%s: %d people counted now in %d of %d places watched"
                     % (f["name"][0].upper() + f["name"][1:], f["people"],
                        f["watched_now"], f["rooms"]))
    else:
        parts.append("%s: no camera answered the last pass" % f["name"])
    if f.get("occupancy_pct") is not None:
        parts.append("desk rooms %.0f%% used on average, %.0f%% at the "
                     "busiest moment over %d working days"
                     % (f["occupancy_pct"], f.get("peak_pct") or 0, f["days"]))
    if f.get("seats") and f.get("seats_needed") is not None:
        parts.append("%d seats installed, about %d needed"
                     % (f["seats"], f["seats_needed"]))
    under = [r["room"] for r in recs if r["kind"] == "under-used"][:2]
    if under:
        parts.append("under-used: %s" % ", ".join(under))
    full = [r["room"] for r in recs if r["kind"] == "near capacity"][:2]
    if full:
        parts.append("near capacity: %s" % ", ".join(full))
    if f.get("waste_now"):
        parts.append("%d camera-read AC%s running in an empty room now (%s)"
                     % (len(f["waste_now"]), "" if len(f["waste_now"]) == 1
                        else "s", ", ".join(f["waste_now"][:3])))
    if f.get("waste_rs_today"):
        parts.append("Rs %s of AC seen running with nobody in today"
                     % format(int(round(f["waste_rs_today"])), ","))
    if f.get("rooms") and f.get("watched_now") is not None and \
            f["watched_now"] < f["rooms"]:
        parts.append("%d place%s not watched now (not counted as empty)"
                     % (f["rooms"] - f["watched_now"],
                        "" if f["rooms"] - f["watched_now"] == 1 else "s"))
    acts = [r["action"] for r in recs][:2]
    text = ". ".join(p[0].upper() + p[1:] for p in parts) + "."
    if acts:
        text += " Next: " + " ".join(acts)
    return text


def _n(v):
    if v is None:
        return "-"
    return ("%d" % v) if float(v).is_integer() else ("%.1f" % v)


# ------------------------------------------------------------------ replay
def replay(places, day_events, beats, day_start, ds, step_min=15):
    """The recorded state of every place through one day, every `step_min`
    minutes: {"steps": ["HH:MM"], "rooms": {place: "s,p,a;..."}, "gaps":
    [step indices nobody watched]}. s: o(ccupied) / e(mpty) / u(nwatched);
    p: people; a: 1 AC seen on, 0 seen off, - not read. Never filled in:
    an unwatched step stays "u"."""
    import pandas as pd
    steps = [day_start + pd.Timedelta(minutes=step_min * i)
             for i in range(24 * 60 // step_min)]
    out, watched_any = {}, [False] * len(steps)
    for p in places:
        names = members(p)
        per = []
        for n in names:
            ev = day_events[day_events["room"] == n] if len(day_events) else \
                day_events
            mins = ds.by_minute(ds.spells(ev, day_start, day_start +
                                          pd.Timedelta(days=1), beats),
                                day_start)
            acs = None
            if len(ev) and "ac_state" in ev.columns:
                o = ev.sort_values("timestamp")
                acs = (list(o["timestamp"]), list(o["ac_state"]))
            per.append((mins, acs))
        cells = []
        for i, t in enumerate(steps):
            k = int((t - day_start).total_seconds() // 60)
            vals = [m[k] for m, _ in per if m[k] is not None]
            if not vals:
                cells.append("u,,-")
                continue
            watched_any[i] = True
            ppl = sum(vals)
            a = "-"
            for _, acs in per:
                if acs is None:
                    continue
                j = bisect_right(acs[0], t) - 1
                if j >= 0:
                    s = acs[1][j]
                    if s == "on":
                        a = "1"
                    elif s == "off" and a != "1":
                        a = "0"
            cells.append("%s,%d,%s" % ("o" if ppl else "e", ppl, a))
        out[p["name"]] = ";".join(cells)
    return {"steps": [t.strftime("%H:%M") for t in steps], "rooms": out,
            "gaps": [i for i, w in enumerate(watched_any) if not w]}
