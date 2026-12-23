"""AI Facility Manager: the building's issues, ranked, each with its evidence.

3 Dec 2026 (the product master prompt's Phase 1, Shamroze: "AI Facility
Manager ... the central decision-support feature"). Management should not
have to walk through ten pages to find what matters today. This module looks
at what the other pages already work out -- the live room grades, the AC
ledger's last days, the meters, the 3D's floor intelligence, the meeting
rooms, the heartbeat and the night's work -- and turns it into one ranked
list of issues.

Every issue is deterministic: a rule over the system's own figures, never a
generated guess. Each carries
  * where (campus, floor, room) and when (since / the period looked at);
  * why it matters and the recommended action, and whose job it is;
  * its evidence, each line tagged with where it comes from -- CAMERA (seen
    by a camera now), HISTORY (recorded days), METER (typed readings),
    ESTIMATE (worked out from assumptions), SHEET (HR's seating sheet),
    SYSTEM (the system's own health);
  * a confidence and the reason for it;
  * rupees a month only where the ledger supports them: waste counts units
    a camera saw running in an empty room (the energy rule of 1 Dec).
Not enough data -> no issue, or the issue says so. Unwatched is never empty.

Pure: no Streamlit, no database. The dashboard gathers the inputs
(rooms_dashboard.show_facility_manager), issue_register keeps statuses and
history on the office laptop.
"""
from datetime import datetime
from statistics import median

SEVERITY = ("critical", "high", "medium", "low")
SEV_RANK = {s: i for i, s in enumerate(SEVERITY)}
CATEGORY = ("monitoring", "energy", "operations", "workplace", "data")
CAT_RANK = {c: i for i, c in enumerate(CATEGORY)}
CAT_LABEL = {"monitoring": "Monitoring", "energy": "Energy",
             "operations": "Operations", "workplace": "Workplace",
             "data": "Data quality"}
SOURCES = ("CAMERA", "HISTORY", "METER", "ESTIMATE", "SHEET", "SYSTEM")

STALE_MIN = 15           # the loop silent this long: nothing is live
WASTE_LEAST_RS = 20.0    # seen waste a day, on average, worth an issue
WASTE_LEAST_DAYS = 2     # ... on at least this many of the days looked at
STRETCH = 2              # clock hours of people that do not part it in two
WASTE_HIGH_MONTH = 3000  # rupees a month at that pace: high, not medium
METER_HIGH, METER_LOW = 1.4, 0.6   # a meter's day against its usual day
METER_LEAST_DAYS = 5     # periods needed before a meter has a "usual"
METER_DUE_HOUR = 12      # no reading today by noon: say so
NOW_HIGH_RS_H = 50.0     # AC seen cooling an empty room: critical above this
TOP = 5
OPEN = ("open", "reviewed", "approved", "assigned")


def ev(label, value, source, at=None):
    """One line of evidence, tagged with its source (SOURCES)."""
    return {"label": label, "value": value, "source": source, "at": at}


def issue(key, kind, severity, category, title, why, action, owner,
          evidence, confidence, where=None, rs_month=None, period=None):
    """An issue. key: stable across days (the register keeps its history by
    it); confidence: (word, reason)."""
    assert severity in SEV_RANK and category in CAT_RANK
    return {"key": key, "kind": kind, "severity": severity,
            "category": category, "title": title, "why": why,
            "action": action, "owner": owner, "evidence": evidence,
            "confidence": confidence, "where": where or {},
            "rs_month": rs_month, "period": period}


def _clock(t):
    """A timestamp as its Karachi clock time ('14:05'), or ''."""
    if t is None:
        return ""
    try:
        import pandas as pd
        t = pd.Timestamp(t)
        if t != t:
            return ""
        if t.tzinfo is not None:
            t = t.tz_convert("Asia/Karachi")
        return t.strftime("%H:%M")
    except (TypeError, ValueError):
        return ""


def _when(t, now=None):
    """A timestamp in Karachi: '14:05' on the same day as now, else
    '2 Dec 14:05' (a recorder silent since yesterday is not 'since 14:05')."""
    if t is None:
        return ""
    try:
        import pandas as pd
        t = pd.Timestamp(t)
        if t != t:
            return ""
        if t.tzinfo is not None:
            t = t.tz_convert("Asia/Karachi")
        if now is not None:
            n = pd.Timestamp(now)
            if n.tzinfo is not None:
                n = n.tz_convert("Asia/Karachi")
            if n.date() == t.date():
                return t.strftime("%H:%M")
        return "%d %s %s" % (t.day, t.strftime("%b"), t.strftime("%H:%M"))
    except (TypeError, ValueError):
        return ""


def _day(t):
    """A timestamp's Karachi date, '2 Dec'."""
    try:
        import pandas as pd
        t = pd.Timestamp(t)
        if t.tzinfo is not None:
            t = t.tz_convert("Asia/Karachi")
        return "%d %s" % (t.day, t.strftime("%b"))
    except (TypeError, ValueError):
        return ""


def _mins(now, t):
    if t is None or now is None:
        return None
    try:
        import pandas as pd
        m = (pd.Timestamp(now) - pd.Timestamp(t)).total_seconds() / 60.0
        return None if m != m else m
    except (TypeError, ValueError):
        return None


def _span(minutes):
    if minutes is None:
        return ""
    m = int(round(minutes))
    if m < 60:
        return "%d min" % m
    h, m = divmod(m, 60)
    return "%d h %02d min" % (h, m) if m else "%d h" % h


def _rs(v):
    return "Rs " + format(int(round(v)), ",")


def _short(room):
    return str(room or "").replace("140-H ", "")


# ---------------------------------------------------------------- monitoring
def _silent(r):
    """A room whose camera did not answer (and is not shut on purpose)."""
    return (r.get("status") == "unknown" or r.get("level") == "Fault") \
        and not r.get("private")


SILENT_HIGH_H = 6        # rooms silent this long: high, not medium


def recorders_by_room(cfg):
    """{room: (the recorders of all its cameras)} from rooms.yaml's parsed
    config. A room the loop does not watch (`watch: false`, xvr3's unused
    channels) has none: its last state is weeks old and says nothing of
    now, so it can neither prove a recorder alive nor be counted silent."""
    out = {}
    for r in (cfg or {}).get("rooms") or []:
        if r.get("watch") is False:
            out[r["name"]] = ()
            continue
        if r.get("cameras"):
            recs = {c.get("recorder") for c in r["cameras"]}
        else:
            recs = {r.get("recorder")}
        out[r["name"]] = tuple(sorted(x for x in recs if x))
    return out


def monitoring(beat_age, rooms, recorder_of, now):
    """The system's own eyes. rooms: [{room, status, level, private, since}]
    -- since: when the room's present state began (rooms_dashboard's
    run_started: a room gone 'unknown' began then); recorder_of: {room:
    the recorders of all its cameras} (a single name is taken as one). A
    recorder is down when two or more rooms seen by it alone are all
    silent -- a room with a camera on another recorder too can still
    answer through that one."""
    out = []
    if beat_age is None or beat_age > STALE_MIN:
        out.append(issue(
            "loop_silent", "loop_silent", "critical", "monitoring",
            ("The cameras have not reported for %s" % _span(beat_age))
            if beat_age is not None else "The cameras have never reported",
            "Every live figure is as it was at the last pass: rooms, AC "
            "states and alerts are stale until the loop reports again.",
            "Check the office laptop is on and on the camera network, and "
            "that one loop runs (restart_loop.bat --evidence --alerts).",
            "IT", [ev("last pass", "%s ago" % _span(beat_age)
                      if beat_age is not None else "none", "SYSTEM")],
            ("certain", "the loop's own heartbeat")))
        return out              # nothing below can be read as now
    silent = {r["room"] for r in rooms if _silent(r)}
    per_rec = {}
    for r in rooms:
        recs = recorder_of.get(r["room"])
        recs = {recs} if isinstance(recs, str) else set(recs or ())
        if len(recs) == 1 and not r.get("private"):
            per_rec.setdefault(recs.pop(), []).append(r)
    down = []
    for rec, members in sorted(per_rec.items()):
        if len(members) >= 2 and all(r["room"] in silent for r in members):
            down.append((rec, members))
    in_down = {r["room"] for _, q in down for r in q}
    rest = [r for r in rooms if r["room"] in silent
            and r["room"] not in in_down]

    def first(rs):
        ts = [r.get("since") for r in rs if r.get("since") is not None
              and r.get("since") == r.get("since")]
        return min(ts) if ts else None
    for rec, quiet in down:
        since = first(quiet)
        out.append(issue(
            "recorder_down|%s" % rec, "recorder_down", "high", "monitoring",
            "Recorder %s: none of its %d rooms answering" % (rec, len(quiet)),
            "Its rooms read 'not watched' — not empty: their people, AC and "
            "alerts are unknown until it is back.",
            "Check the recorder's power and network cable on site. Never "
            "retry a refused login (the recorders lock the account).",
            "IT", [ev("rooms", ", ".join(_short(r["room"]) for r in quiet[:6])
                      + (" and %d more" % (len(quiet) - 6)
                         if len(quiet) > 6 else ""), "SYSTEM"),
                   ev("silent since", "%s (%s)" % (
                       _when(since, now), _span(_mins(now, since)))
                      if since is not None else "unknown", "SYSTEM", since)],
            ("certain", "every room on it went unanswered"),
            period=("since %s" % _when(since, now)) if since is not None
            else None))
    if rest:
        rest = sorted(rest, key=lambda r: r["room"])
        oldest = _mins(now, first(rest))
        out.append(issue(
            "rooms_silent", "rooms_silent",
            "high" if oldest is not None and oldest >= SILENT_HIGH_H * 60
            else "medium", "monitoring",
            "%d room%s not answering" % (len(rest), "" if len(rest) == 1
                                         else "s"),
            "Their cameras did not reply: they are unknown, never counted "
            "as empty.",
            "Camera health shows when each last answered; check the camera "
            "or its cable.", "IT",
            [ev("rooms", ", ".join("%s (since %s)" % (
                _short(r["room"]), _when(r.get("since"), now) or "?")
                for r in rest[:8]) + (" and %d more" % (len(rest) - 8)
                                      if len(rest) > 8 else ""), "SYSTEM")],
            ("certain", "the loop's last pass")))
    return out


# -------------------------------------------------------------------- energy
def energy_now(rooms, kw_on, rate, now=None):
    """A camera sees a unit running in a room empty past its own wait --
    now. rooms: graded rows {room, floor, level, has_unit, alerts,
    ac_state, empty_since}; kw_on: {room: kW drawn (rated x duty)}."""
    out = []
    for r in rooms:
        if not (r.get("level") in ("Red", "Amber") and r.get("has_unit")
                and r.get("alerts", True) and r.get("ac_state") == "on"
                and not r.get("private")):
            continue
        kw = kw_on.get(r["room"])
        rs_h = kw * rate if kw else None
        since = r.get("empty_since")
        out.append(issue(
            "ac_waste_now|%s" % r["room"], "ac_waste_now",
            "critical" if rs_h and rs_h >= NOW_HIGH_RS_H else "high",
            "energy", "AC running with nobody in: %s" % _short(r["room"]),
            "Money spent cooling an empty room right now"
            + (", about %s an hour" % _rs(rs_h) if rs_h else "") + ".",
            "Switch it off; the next pass (about 10 min) shows whether it "
            "went off, and the closed-loop e-mail records it.", "Facilities",
            [ev("empty since", _when(since, now) or "?", "CAMERA", since),
             ev("unit", "read running by a camera", "CAMERA"),
             ev("cost", ("about %s an hour (rated kW x duty x tariff)"
                         % _rs(rs_h)) if rs_h else "not worked out",
                "ESTIMATE")],
            ("high", "a camera reads both the unit and the room"),
            where={"floor": r.get("floor"), "room": r["room"]},
            period=("since %s" % _when(since, now)) if _when(since, now)
            else None))
    return out


def left_on(days):
    """What a camera saw each room's AC cost with nobody in over the finished
    days given: {room: {"rs", "kwh", "h", "days" (with a rupee of it or more),
    "n" (days looked at), "once"}}. once: all of it one stretch, midnights
    and up to STRETCH clock hours of people between -- 23 Dec: 141 Room 20 ran from Monday noon to Tuesday
    evening, one slip, and stood here as "again", on "2 of the last 6 days",
    with its rupees multiplied up to a month (Shamroze: "ese to har digit
    shak mein hai"). So what was spent is told, and in how many hours: hours
    x a unit's rupees an hour is a sum the reader can do."""
    whole = [rows for _, rows, so_far in days or [] if not so_far]
    out, last = {}, {}
    for k, rows in enumerate(whole):
        for r in rows or []:
            p = out.setdefault(r["room"], {"rs": 0.0, "kwh": 0.0, "h": 0.0,
                                           "days": 0, "n": len(whole),
                                           "parts": 0})
            w = float(r.get("seen_waste_rs") or 0.0)
            p["rs"] += w
            p["kwh"] += float(r.get("seen_waste_kwh") or 0.0)
            p["h"] += float(r.get("empty_on_h") or 0.0)
            if w < 1.0:
                continue
            p["days"] += 1
            if not r.get("hourly"):
                p["parts"] += 2             # not known: never "once"
            for h, (_, lost) in enumerate(r.get("hourly") or []):
                if lost > 0:
                    at, was = 24 * k + h, last.get(r["room"])
                    p["parts"] += was is None or at - was - 1 > STRETCH
                    last[r["room"]] = at
    for p in out.values():
        p["once"] = p.pop("parts") == 1
    return out


def for_hours(h):
    """The hours of it, for a sentence: "27 h", "40 min", "" not known."""
    return "" if not h else "%d h" % round(h) if h >= 1 else \
        "%d min" % max(1, round(h * 60))


def energy_recurring(days, alerts=None):
    """Rooms where a camera saw the AC run with nobody in on several of the
    last days. days: [(date, ledger rows, so_far)] (week_ledgers); a day
    still running is left out. alerts: {room: [minutes to switch off]} from
    the closed-loop log, the same days."""
    whole = [(d, rows) for d, rows, so_far in days or [] if not so_far]
    if not whole:
        return []
    per = left_on(days)
    for d, rows in whole:
        for r in rows or []:
            # the latest day's units and reads (a unit calibrated mid-week
            # counts from then); days come oldest first
            per[r["room"]].update(units=r.get("units"), read=r.get("read"),
                                  floor=r.get("floor"))
    n = len(whole)
    out = []
    for room, p in per.items():
        avg = p["rs"] / n
        if p["days"] < WASTE_LEAST_DAYS or avg < WASTE_LEAST_RS:
            continue
        month = avg * 30            # to rank by and for the approval; not shown
        took = for_hours(p["h"])
        units, read = int(p["units"] or 0), int(p["read"] or 0)
        evid = [ev("seen on", "%d of the last %d whole days" % (p["days"], n),
                   "HISTORY"),
                ev("cost", "%s over those days, %s a day on average"
                   % (_rs(p["rs"]), _rs(avg)), "HISTORY"),
                ev("units read by a camera", "%d of %d" % (read, units),
                   "CAMERA")]
        mins = (alerts or {}).get(room)
        if mins:
            evid.append(ev("alerts", "%d e-mail%s; switched off a median %s "
                           "after it" % (len(mins), "" if len(mins) == 1
                                         else "s", _span(median(mins))),
                           "HISTORY"))
        out.append(issue(
            "ac_waste_recurring|%s" % room, "ac_waste_recurring",
            "high" if month >= WASTE_HIGH_MONTH else "medium", "energy",
            "%s: AC left running in an empty room%s" % (
                _short(room), ", once and long" if p["once"] else ", again"),
            "%s: %s spent%s with nobody in over the last %d whole days, by "
            "the units a camera reads alone."
            % ("One long stretch" if p["once"] else "A habit, not a slip"
               if p["days"] * 2 >= n else "Not the first time", _rs(p["rs"]),
               " in " + took if took else "", n),
            "Agree an off time with the room's team (or a timer); the "
            "closed-loop e-mail will show whether it holds.", "Facilities",
            evid, ("high", "every unit is read by a camera") if read >= units
            else ("medium", "%d of %d units read; the rest are not counted"
                  % (read, units)),
            where={"floor": p.get("floor"), "room": room}, rs_month=month,
            period="last %d whole days" % n))
        out[-1]["spent"] = {k: p[k] for k in ("rs", "h", "days", "n", "once")}
    return out


# ---------------------------------------------------------------- operations
def assets_to_inspect(profiles):
    """'Assets to inspect' (the brief's daily list): an AC whose measured
    use scores medium or high attention (asset_intel.score), its scoring
    factors as the evidence. Not a failure prediction: no service history
    exists to make one."""
    out = []
    for p in profiles or []:
        if p.get("band") not in ("high", "medium") or p.get("score") is None:
            continue
        evid = [ev(name, "%s (+%d)" % (shown, pts), "CAMERA")
                for name, pts, shown, _why in p.get("factors") or [] if pts]
        days = ((p.get("usage") or {}).get("days")) or 0
        out.append(issue(
            "asset_attention|%s" % p["room"], "asset_attention",
            "medium" if p["band"] == "high" else "low", "operations",
            "Inspect the AC: %s (attention %d of 100)"
            % (_short(p["room"]), p["score"]),
            "A camera measured %s. Service work follows run hours, and a "
            "unit that seldom rests wears sooner." % "; ".join(
                shown for _n, pts, shown, _w in p.get("factors") or []
                if pts),
            "Check its filters and coils, and whether it has to run this "
            "long (the Assets tab has every factor).", "Facilities", evid,
            ("medium", "rule-based from its measured run; no service history "
             "exists"),
            where={"floor": p.get("floor"), "room": p["room"]},
            period=("last %d whole days" % days) if days else None))
    return out


def hot_rooms(rooms, now):
    """People in, the unit read off for a while (the room's grade 'Cool')."""
    out = []
    for r in rooms:
        if r.get("level") != "Cool" or r.get("private"):
            continue
        since = r.get("occupied_since")
        people = r.get("people")
        people = int(people) if people is not None and people == people \
            else None
        out.append(issue(
            "hot_room|%s" % r["room"], "hot_room", "medium", "operations",
            "People in, AC off: %s" % _short(r["room"]),
            "People may be working without cooling — a faulty unit, or "
            "nobody switched it on.",
            "Ask the room; if the unit will not run, raise a repair.",
            "Facilities",
            [ev("people in", "%s since %s" % (people if people else "some",
                                              _when(since, now) or "?"),
                "CAMERA", since),
             ev("unit", "read off by a camera" + (
                 " (people in for %s)" % _span(_mins(now, since))
                 if _mins(now, since) is not None else ""), "CAMERA")],
            ("medium", "a unit off may be a choice"),
            where={"floor": r.get("floor"), "room": r["room"]}))
    return out


def meters(daily, names, latest, now, local_hour):
    """The meters: a day far from the meter's usual, and readings not in
    yet. daily: [{meter, to, units, hours}] (meters_view.daily_units, one
    per period); names: {code: label}; latest: {code: Timestamp} the last
    reading of each meter; local_hour: the hour now in Karachi."""
    out = []
    names = names or {}

    def today(t):
        if t is None:
            return False
        try:
            import pandas as pd
            a, b = pd.Timestamp(t), pd.Timestamp(now)
            if a.tzinfo is not None:
                a = a.tz_convert("Asia/Karachi")
            if b.tzinfo is not None:
                b = b.tz_convert("Asia/Karachi")
            return a.date() == b.date()
        except (TypeError, ValueError):
            return False
    late = sorted(c for c, t in (latest or {}).items() if not today(t))
    if late and local_hour >= METER_DUE_HOUR:
        out.append(issue(
            "meters_unread", "meters_unread", "medium", "operations",
            "Meter reading%s not in today" % ("" if len(late) == 1 else "s"),
            "Without the day's reading the bill's pace and every check "
            "against the meters fall behind.",
            "Read the meter%s and type the number%s on the Energy tab "
            "(Enter saves)." % ("" if len(late) == 1 else "s",
                                "" if len(late) == 1 else "s"),
            "Admin", [ev(names.get(c, c), "last read %s" % (
                _when(latest.get(c), now) if latest.get(c) is not None
                else "never"), "METER", latest.get(c)) for c in late],
            ("certain", "the readings table")))
    if hasattr(daily, "to_dict"):           # meters_view.daily_units' frame
        daily = daily.to_dict("records")
    by = {}
    for d in daily or []:
        if d.get("hours") and d["hours"] >= 12 and d.get("units") is not None:
            by.setdefault(d["meter"], []).append(d)
    for code, ds in by.items():
        ds = sorted(ds, key=lambda d: d["to"])
        if len(ds) < METER_LEAST_DAYS + 1:
            continue
        rate = [float(d["units"]) / d["hours"] * 24.0 for d in ds]
        last, usual = rate[-1], median(rate[-15:-1])
        if not usual:
            continue
        ratio = last / usual
        if METER_LOW < ratio < METER_HIGH:
            continue
        high = ratio >= METER_HIGH
        out.append(issue(
            "meter_anomaly|%s" % code, "meter_anomaly", "medium", "energy",
            "%s: %s day than usual" % (names.get(code, code),
                                        "a much heavier" if high
                                        else "a much lighter"),
            "A day %d%% %s than the meter's usual: a load left on, a "
            "fault, a holiday — or a mistyped reading."
            % (round(abs(ratio - 1) * 100), "above" if high else "below"),
            "Check the reading on the meter first; if it is right, look for "
            "what ran (the AC room by room, the night's rooms).",
            "Admin",
            [ev("last period", "%s units a day (%s to %s)" % (
                format(int(round(last)), ","), _when(ds[-1].get("from")),
                _when(ds[-1]["to"])), "METER", ds[-1]["to"]),
             ev("usual", "%s units a day (median of the %d days before)"
                % (format(int(round(usual)), ","), len(rate[-15:-1])),
                "METER")],
            ("medium", "one typed reading; a typo looks the same"),
            period="the last reading period"))
    return out


# ----------------------------------------------------------------- workplace
def workplace(recs, meeting_rows=None, verdict=None, seats_of=None,
              label=None):
    """Space and meeting rooms, from the 3D's recommendations
    (floor_intel.recommendations: each with evidence and confidence) and
    the meeting rooms' verdicts (meeting_rooms.verdict)."""
    out = []
    sev = {"shortage": "medium", "near capacity": "medium",
           "relocate": "low", "excess seats": "low", "under-used": "low"}
    for r in recs or []:
        kind = r.get("kind")
        if kind not in sev:
            continue
        where = r.get("room") or r.get("floor")
        out.append(issue(
            "space|%s|%s" % (kind, where), "space_" + kind.replace(" ", "_"),
            sev[kind], "workplace", "%s: %s" % (_short(where), kind),
            r.get("situation", ""), r.get("action", ""), "Admin",
            [ev("evidence", r.get("evidence", ""), "HISTORY"),
             ev("seats needed", r.get("demand"), "SHEET")]
            + ([ev("benefit", r["benefit"], "ESTIMATE")]
               if r.get("benefit") else []),
            (r.get("confidence", "low"), "working days watched; part of a "
             "room may be out of view" if r.get("confidence") == "low"
             else "working days watched"),
            where={"floor": r.get("floor"), "room": r.get("room")}))
    for name, _short_name, f in meeting_rows or []:
        if not verdict:
            break
        seats = seats_of(name) if seats_of else None
        word, why = verdict(f, seats)
        if word not in ("too small", "in demand", "too big", "rarely used",
                        "used alone"):
            continue
        shown, cam = (label(name) if label else name), _short(name)
        title = ("%s (camera: %s)" % (shown, cam)) if shown not in (name, cam) \
            else cam
        out.append(issue(
            "meeting|%s|%s" % (word, name), "meeting_" + word.replace(" ", "_"),
            "medium" if word in ("too small", "in demand") else "low",
            "workplace", "Meeting room %s: %s" % (title, word), why,
            {"too small": "Book a bigger room for these meetings, or move "
                          "more chairs in.",
             "in demand": "Add a meeting room or release booked rooms that "
                          "stay empty.",
             "too big": "Offer it to bigger meetings; small ones fit a "
                        "smaller room.",
             "rarely used": "Give the room another use, or stop cooling it "
                            "on quiet days.",
             "used alone": "It is used as a quiet desk: decide whether that "
                           "is its use."}[word], "Admin",
            [ev("use", "%d%% of the office day over %d working days"
                % (round(f["used_pct"]), f["days"]), "HISTORY"),
             ev("usual group", "%s people%s" % (
                 "%g" % f["group"] if f.get("group") is not None else "-",
                 (" in %d chairs" % seats) if seats else ""),
                "HISTORY" if not seats else "SHEET")],
            ("medium" if f["days"] >= 5 else "low", "%d working days "
             "watched; bookings not connected" % f["days"]),
            where={"room": name}))
    return out


# ---------------------------------------------------------- data and health
def parts_failing(passed):
    """23 Dec: the parts that fail and are let pass (let_pass.keeps: the same
    place in three hours of the last day or more), as one issue -- before,
    only somebody reading the code could find them."""
    if not passed:
        return []
    one = len(passed) == 1
    return [issue(
        "parts_failing", "parts_failing", "low", "data",
        "%s of the system keep%s failing behind the page" % (
            "One part" if one else "%d parts" % len(passed),
            "s" if one else ""),
        "The rest carries on without %s, so nothing else shows it." % (
            "it" if one else "them"),
        "The evidence says where; on the laptop `python let_pass.py` lists "
        "them all. It needs a look at the code.", "IT",
        [ev("%s, %s" % (p.get("file"), p.get("function")),
            "%s, %d times in %d hours" % (p.get("kind"), p.get("times") or 0,
                                          p.get("hours") or 0), "SYSTEM",
            p.get("last")) for p in passed[:4]],
        ("certain", "each failure was written down as it came"))]


def gone_quiet(fallen):
    """23 Dec: rooms that held far fewer people yesterday than on any day of
    four weeks (office_use.fallen). Perhaps the team was away; perhaps the
    camera was turned, or no longer finds whoever sits there."""
    return [issue(
        "gone_quiet|%s" % r["room"], "gone_quiet", "low", "data",
        "%s: hardly anybody seen on %s, a first in %d working days" % (
            _short(r["room"]), _day(r["day"]), r["of"]),
        "Either the team was away, or its camera no longer sees whoever "
        "sits there. An occupied room read as empty would have its AC "
        "called waste.",
        "Ask the team if they were in. If they were, look at the camera's "
        "picture: turned, covered or too dark.", "IT",
        [ev("hours of people that day", "%.0f" % r["hours"], "CAMERA"),
         ev("a usual day", "%.0f, never under %.0f in %d days" % (
             r["usual"], r["least"], r["of"]), "HISTORY")],
        ("medium", "from the room's own counts; the reason is not known"),
        where={"room": r["room"]}) for r in fallen or []]


def data_quality(days, night=None, attendance_h=None, people=True):
    """What the system cannot see well: the costliest AC no camera reads
    (from the ledger's estimate), last night's work not done, and -- where
    people data is shown -- an attendance export that has gone stale."""
    out = []
    whole = [rows for d, rows, so_far in days or [] if not so_far]
    if whole:
        per = {}
        for rows in whole:
            for r in rows or []:
                unread = max(0.0, float(r.get("kwh") or 0.0)
                             - float(r.get("measured_kwh") or 0.0))
                if int(r.get("read") or 0) >= int(r.get("units") or 0):
                    continue
                p = per.setdefault(r["room"], {"kwh": 0.0, "units":
                                               r.get("units"), "read":
                                               r.get("read"),
                                               "floor": r.get("floor")})
                p["kwh"] += unread
        top = sorted(per.items(), key=lambda kv: -kv[1]["kwh"])[:3]
        for room, p in top:
            a_day = p["kwh"] / len(whole)
            if a_day < 5:
                continue
            out.append(issue(
                "unread_ac|%s" % room, "unread_ac", "low", "data",
                "%s: AC not read by a camera" % _short(room),
                "%d of its %d units are out of every camera's reading: its "
                "AC use is assumed from people, about %s kWh a day — one of "
                "the campus's largest blind spots." % (
                    int(p["units"] or 0) - int(p["read"] or 0),
                    int(p["units"] or 0), format(int(round(a_day)), ",")),
                "Calibrate a unit from the kept frames, move a camera to see "
                "a display or louvre, or meter the circuit (roadmap A4).",
                "Facilities",
                [ev("units read", "%d of %d" % (int(p["read"] or 0),
                                                int(p["units"] or 0)),
                    "CAMERA"),
                 ev("assumed AC", "about %s kWh a day over %d days"
                    % (format(int(round(a_day)), ","), len(whole)),
                    "ESTIMATE")],
                ("high", "the units read are counted in ac_units.yaml"),
                where={"floor": p.get("floor"), "room": room}))
    steps = (night or {}).get("steps") or []
    bad = night_failed(steps)
    if bad and (night or {}).get("state") != "running":
        out.append(issue(
            "night_jobs", "night_jobs", "low", "data",
            "Last night's work: %d of %d steps not done" % (len(bad),
                                                            len(steps)),
            "Desk names and the day's places are a night behind.",
            "Nothing to do unless it repeats: steps cut at morning resume "
            "the next night (people/night_jobs.log on the laptop).", "IT",
            [ev(s.get("step", "?"), s.get("result", "?"), "SYSTEM")
             for s in bad[:4]], ("certain", "night_jobs_last.json")))
    if people and attendance_h is not None and attendance_h > 14:
        out.append(issue(
            "attendance_stale", "attendance_stale", "low", "data",
            "Attendance export %d hours old" % round(attendance_h),
            "Presence pages work from the attendance machines' export; "
            "hours without it are lost for good.",
            "Export the attendance report again on the laptop (the report's "
            "sign-in may have lapsed).", "Admin",
            [ev("latest punch", "%d hours ago" % round(attendance_h),
                "SYSTEM")], ("certain", "the export's newest punch")))
    return out


def night_failed(steps):
    """The night's steps that failed. A step cut at its time limit or at
    morning is not one: it resumes the next night where it stopped (the
    recordings' replays do so every night, by design -- 20 Dec, the Today
    page called them "3 of 12 steps not done" every morning)."""
    out = []
    for s in steps or []:
        r = str(s.get("result") or "")
        if r == "ok" or "time limit" in r or "resumes" in r:
            continue
        out.append(s)
    return out


TRUST_PATH = "ac_trust.json"   # ac_trust.py writes it nightly (laptop only)
TRUST_LEAST = 12               # light office frames needed to say anything
TRUST_SHARE = 0.5              # refused on at least this share: an issue


def trust_reason(why):
    """An AC camera's refusal as plain words, and its kind: size / view /
    dark / box / other."""
    w = why or ""
    if w.startswith("frame is"):
        return "size", ("the camera's picture changed size (%s): the camera "
                        "was swapped or its stream set again" % w)
    if w.startswith("the camera has moved"):
        return "view", ("the view round the unit no longer matches: the "
                        "camera moved, or something stands in front of it")
    if "infrared" in w or "colour" in w:
        return "dark", "the room was dark (infrared)"
    if "box" in w:
        return "box", w
    return "other", w or "not readable"


def trust_problems(blocks, least=TRUST_LEAST, share=TRUST_SHARE):
    """The cameras refused on most of the office hours they were light."""
    bad = []
    for b in blocks or []:
        lit = b["office"] - b.get("dark", 0)
        if lit >= least and b["refused"] >= share * lit:
            bad.append(b)
    return bad


TRUST_BLIPS = 3                # lone flips in a day: the reading wavers
TRUST_EDGE = 0.25              # share of read frames sitting on the line


def trust_weak(blocks, blips=TRUST_BLIPS, edge=TRUST_EDGE, least=12):
    """[(block, unit)] whose day's reading wavered (20 Dec, ac_trust's
    steadiness): `blips` lone flips or more -- a single frame unlike both
    its neighbours -- or `edge` of its read frames on its line (`least`
    read at least). A calibration to look at again, not a fault seen."""
    out = []
    for b in blocks or []:
        for u in b.get("units") or []:
            read = u.get("on", 0) + u.get("off", 0)
            if u.get("blips", 0) >= blips or (
                    read >= least and (u.get("edge") or 0) >= edge):
                out.append((b, u))
    return out


VIEWS_PATH = "views.json"      # view_check.py writes it nightly (laptop only)


def camera_views(found, now=None, stale_days=2):
    """A camera that gives no picture, or shows another place than it did
    (views.json, the nightly check). 23 Dec: an unplugged one had left its
    room reading "empty" for four days, and two that changed places on their
    recorder had each room counting the other's people."""
    out = []
    if not found or not found.get("day"):
        return out
    if now is not None:
        try:
            age = (now.date() - datetime.strptime(found["day"],
                                                  "%Y-%m-%d").date()).days
        except (TypeError, ValueError):
            return out
        if age > stale_days:
            return out
    for r in found.get("changes") or []:
        rec, ch = r["camera"].rsplit(".", 1)
        name, cam = _short(r["room"]), "%s ch %s" % (rec, ch)
        if r["kind"] == "blind":
            sev, title = "medium", "%s: its camera gives no picture" % name
            why = ("The recorder answers with a blank card instead of the "
                   "room. The room is \"not watched\" until it is back -- "
                   "never empty.")
            do = "Check the camera's cable and power on site."
            who = "IT"
        elif r["kind"] == "swapped":
            sev = "high"
            title = "%s: its camera shows %s" % (
                name, _short(r.get("with_room") or r.get("with") or "another"
                             " place"))
            why = ("The two cameras changed places on the recorder, so each "
                   "room is told the other's people and AC.")
            do = ("Put the cables back, or change the two channels in "
                  "rooms.yaml, then look at their zones and desks.")
            who = "IT"
        elif r["kind"] == "moved":
            sev, title = "medium", "%s: its camera looks elsewhere" % name
            why = ("Its picture is unlike every day before at the same "
                   "hours: the camera was turned, or the room was rebuilt. "
                   "What is drawn on it (zones, desks, AC boxes) no longer "
                   "fits.")
            do = ("Look at the picture (frames/views/changed), then draw its "
                  "zones again.")
            who = "Facilities"
        else:
            continue
        evid = [ev("camera", cam, "CAMERA"), ev("since", r["day"], "CAMERA")]
        if r.get("own") is not None:
            evid.append(ev("like its days before", "%.2f of 1" % r["own"],
                           "CAMERA"))
        if r.get("other") is not None:
            evid.append(ev("like %s" % r["with"], "%.2f of 1" % r["other"],
                           "CAMERA"))
        out.append(issue(
            "camera_view|%s|%s" % (r["kind"], r["camera"]), "camera_view",
            sev, "data", title, why, do, who, evid,
            ("high", "its pictures of the day beside the days before"),
            where={"room": r["room"]}))
    return out


def load_views(path=VIEWS_PATH):
    """The last nightly look at every camera's view, or None."""
    return load_trust(path)


def load_trust(path=TRUST_PATH):
    """The last nightly AC cameras' check, or None (the hosted page has
    none). Never raises."""
    import json
    try:
        with open(path, encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return None


def ac_cameras(trust, now=None, stale_days=2):
    """A calibrated AC camera refused most of a day (ac_trust.json, the
    nightly check through the loop's own reading). 17 Dec: 141 Room 27's
    camera had been swapped -- another picture size and view -- and both its
    units went unread for days with nothing said. Its "off" is unknown since,
    never a reading; the fix is a person's (calibrate again, or put the
    camera back)."""
    out = []
    if not trust or not trust.get("day"):
        return out
    if now is not None:
        try:
            age = (now.date() - datetime.strptime(trust["day"],
                                                  "%Y-%m-%d").date()).days
        except (TypeError, ValueError):
            return out
        if age > stale_days:
            return out
    for b in trust_problems(trust.get("blocks")):
        kind, words = trust_reason(b.get("why"))
        lit = b["office"] - b.get("dark", 0)
        out.append(issue(
            "ac_camera|%s|%s|%d" % (b["room"], b["recorder"], b["channel"]),
            "ac_camera", "medium", "data",
            "%s: its AC camera stopped reading" % _short(b["room"]),
            "The units this camera reads were refused on %d of %d office-hour "
            "pictures on %s: %s. Until it is fixed the room's AC is unknown "
            "-- never counted as off, never as waste." % (
                b["refused"], lit, trust["day"], words),
            ("Calibrate the units again on the new picture, from the kept "
             "frames." if kind == "size" else
             "Look at the camera: put it back, or clear what stands in front "
             "of the unit; then check the unit's view check."),
            "Facilities",
            [ev("pictures refused", "%d of %d (%s ch %d)" % (
                b["refused"], lit, b["recorder"], b["channel"]), "CAMERA"),
             ev("why", b.get("why") or "?", "SYSTEM"),
             ev("first and last refused", "%s - %s" % (
                 _hhmm(b.get("first")), _hhmm(b.get("last"))), "CAMERA")],
            ("high", "the loop's own reading over the day's kept frames"),
            where={"room": b["room"]}))
    refused = {(b["room"], b["recorder"], b["channel"])
               for b in trust_problems(trust.get("blocks"))}
    for b, u in trust_weak(trust.get("blocks")):
        if (b["room"], b["recorder"], b["channel"]) in refused:
            continue
        out.append(issue(
            "ac_unsteady|%s|%s|%d|%s" % (b["room"], b["recorder"],
                                         b["channel"], u["unit"]),
            "ac_unsteady", "low", "data",
            "%s: an AC reading wavers" % _short(b["room"]),
            "%s read on %d and off %d of %d pictures on %s, %d flip%s, %d of "
            "them a lone picture; %s of its pictures sat close to its line. "
            "A steady calibration keeps on and off well apart, so this one "
            "may call a unit on or off wrongly." % (
                u["unit"], u["on"], u["off"], u["frames"], trust["day"],
                u["flips"], "" if u["flips"] == 1 else "s", u["blips"],
                "%d%%" % round(100 * (u.get("edge") or 0))),
            "Look at the kept frames of the flips and calibrate the unit "
            "again (a clearer box, a view check, or doubt_std).",
            "Facilities",
            [ev("lone flips", "%d (%s ch %d)" % (u["blips"], b["recorder"],
                                                 b["channel"]), "CAMERA"),
             ev("on the line", "%d%% of read pictures"
                % round(100 * (u.get("edge") or 0)), "CAMERA")],
            ("medium", "the loop's own reading, picture by picture"),
            where={"room": b["room"]}))
    out += flaps_long(trust, refused)
    return out


FLAP_LONG_H = 16     # a unit read by its flap, read running this long a day


def flaps_long(trust, refused=()):
    """20 Dec (Shamroze: "masjid ka AC off hota, but flap khule reh jaye
    uska b kch kro"): a unit read only by its open flap or louvre, read
    running FLAP_LONG_H hours or more in a day. An AC switched off at the
    breaker leaves its flap where it was, and a camera cannot tell that from
    one running all night: a person looks once. Never a fault seen, never
    counted as anything but what the reading already says."""
    out = []
    for b in (trust or {}).get("blocks") or []:
        if (b["room"], b["recorder"], b["channel"]) in refused:
            continue
        for u in b.get("units") or []:
            if u.get("reads") != "flap" or (u.get("on_h") or 0) < FLAP_LONG_H:
                continue
            out.append(issue(
                "flap_long|%s|%s|%d|%s" % (b["room"], b["recorder"],
                                           b["channel"], u["unit"]),
                "flap_long", "low", "energy",
                "%s: a flap open %d hours" % (_short(b["room"]),
                                              round(u["on_h"])),
                "%s is read by its flap, which stood open for %d hours on %s. "
                "Either the AC ran all that time, or it was switched off at "
                "the breaker and its flap was left open — the camera cannot "
                "tell the two apart." % (u["unit"], round(u["on_h"]),
                                         trust["day"]),
                "Look once at the unit (its display, or the remote). Running "
                "in an empty room: switch it off. Off: switch it on and off "
                "with the remote so the flap closes, and it reads right again.",
                "Facilities",
                [ev("read running", "%.0f h on %s (%s ch %d)" % (
                    u["on_h"], trust["day"], b["recorder"], b["channel"]),
                    "CAMERA"),
                 ev("read by", "its flap only, no display in view", "SYSTEM")],
                ("medium", "the camera sees the flap open; not whether the "
                 "unit has power"),
                where={"room": b["room"]}))
    return out


def _hhmm(s):
    s = s or ""
    return "%s:%s" % (s[:2], s[2:4]) if len(s) == 4 else (s or "?")


def health(rooms, days, beat_age, ac_read=None):
    """The campus's health by dimension, each with its value, how it is
    worked out and its coverage -- None where the data does not support it.
    No overall score is made up from them. ac_read: (units a camera reads,
    all units) as the campus page counts them (the units no camera watches
    included); else the ledger's own."""
    out = {}
    judged = [r for r in rooms if not r.get("private")]
    if judged and beat_age is not None and beat_age <= STALE_MIN:
        ok = sum(1 for r in judged if r.get("status") in ("occupied", "empty"))
        out["monitoring"] = {"value": round(100.0 * ok / len(judged)),
                             "unit": "%", "how": "rooms whose cameras "
                             "answered the last pass (%d of %d)"
                             % (ok, len(judged))}
    else:
        out["monitoring"] = None
    whole = [rows for d, rows, so_far in days or [] if not so_far]
    measured = waste = 0.0
    units = read = 0
    for rows in whole:
        for r in rows or []:
            measured += float(r.get("measured_kwh") or 0.0)
            waste += float(r.get("seen_waste_kwh") or 0.0)
    if ac_read:
        read, units = int(ac_read[0]), int(ac_read[1])
    elif whole:
        for r in whole[-1] or []:
            units += int(r.get("units") or 0)
            read += int(r.get("read") or 0)
    # kWh a camera measured, and of them the kWh it saw run in empty rooms
    out["energy"] = ({"value": round(100.0 * max(0.0, 1 - waste / measured)),
                      "unit": "%", "how": "of the AC energy a camera measured "
                      "(%s kWh, last %d whole days), the share used with "
                      "people in" % (format(int(round(measured)), ","),
                                     len(whole))}
                     if measured >= 1.0 else None)
    out["ac_coverage"] = ({"value": round(100.0 * read / units), "unit": "%",
                           "how": "AC units a camera reads (%d of %d)"
                           % (read, units)} if units else None)
    out["maintenance"] = None
    out["maintenance_note"] = ("no maintenance records in the system (Odoo "
                               "not connected): unavailable, not zero")
    return out


def alert_minutes(path, since_day):
    """{room: [minutes from the e-mail to the unit seen off]} from the
    closed-loop log (alerts.log_closed: closed_at, room, minutes, how), from
    since_day ('YYYY-MM-DD') on. {} without the file (the hosted page)."""
    import csv
    out = {}
    try:
        with open(path, encoding="utf-8", newline="") as fh:
            for row in csv.DictReader(fh):
                if (row.get("how") or "").strip() != "switched off":
                    continue
                if str(row.get("closed_at") or "")[:10] < since_day:
                    continue
                try:
                    out.setdefault(row["room"], []).append(
                        float(row["minutes"]))
                except (KeyError, TypeError, ValueError):
                    continue
    except OSError:
        return {}
    return out


def gather(rooms, beat_age, now, recorder_of=None, kw_on=None, rate=67.0,
           days=None, alerts=None, daily=None, meter_names=None,
           meter_latest=None, local_hour=0, recs=None, meeting_rows=None,
           verdict=None, seats_of=None, label=None, night=None,
           attendance_h=None, people=True, assets=None, ac_trust=None,
           passed=None, fallen=None, views=None):
    """Every rule over what the dashboard gathered, one issue per key. With
    the loop silent, nothing is said about now (no waste now, no hot room):
    what the cameras last saw is not now. assets: asset_intel.ac_profiles.
    ac_trust: the nightly AC cameras' check (ac_trust.load()); passed:
    let_pass.keeps(...); fallen: office_use.fallen(...); views:
    load_views()."""
    out = monitoring(beat_age, rooms, recorder_of or {}, now)
    if beat_age is not None and beat_age <= STALE_MIN:
        out += energy_now(rooms, kw_on or {}, rate, now)
        out += hot_rooms(rooms, now)
    out += energy_recurring(days, alerts)
    out += assets_to_inspect(assets)
    out += meters(daily, meter_names, meter_latest, now, local_hour)
    out += workplace(recs, meeting_rows, verdict, seats_of, label)
    out += data_quality(days, night, attendance_h, people)
    out += parts_failing(passed)
    out += gone_quiet(fallen)
    out += ac_cameras(ac_trust, now)
    out += camera_views(views, now)
    seen, uniq = set(), []
    for i in out:
        if i["key"] not in seen:
            seen.add(i["key"])
            uniq.append(i)
    return uniq


# --------------------------------------------------------------- the briefing
def rank(issues):
    return sorted(issues, key=lambda i: (SEV_RANK[i["severity"]],
                                         -(i.get("rs_month") or 0.0),
                                         CAT_RANK[i["category"]],
                                         i["title"]))


def build(issues, states=None, compare=None, health_=None, freshness=None,
          proof_line=None):
    """The briefing: {issues (ranked, each with its register state), top,
    sections, summary, actions, compare, health, freshness}. states:
    {key: issue_register.view(...)} -- None on the hosted page."""
    states = states or {}
    ranked = []
    for i in rank(issues):
        i = dict(i)
        i["state"] = states.get(i["key"]) or {"status": "open"}
        ranked.append(i)
    live = [i for i in ranked if i["state"].get("status") in OPEN]
    put_aside = [i for i in ranked if i["state"].get("status") not in OPEN]
    top = live[:TOP]
    sections = {c: [i for i in live if i["category"] == c] for c in CATEGORY}
    month = sum(i["rs_month"] or 0.0 for i in live
                if i["kind"] in ("ac_waste_recurring",))
    crit = sum(1 for i in live if i["severity"] == "critical")
    # "need attention" is critical, high and medium; a low one is a review
    # (a space suggestion, a blind spot), never counted as an alarm
    urgent = sum(1 for i in live if i["severity"] != "low")
    review = len(live) - urgent
    parts = []
    if not live:
        parts.append("Nothing needs attention now")
    else:
        bits = []
        if urgent:
            bits.append("%d issue%s need%s attention%s" % (
                urgent, "" if urgent == 1 else "s",
                "s" if urgent == 1 else "",
                " (%d critical)" % crit if crit else ""))
        else:
            bits.append("nothing urgent")
        if review:
            bits.append("%d more to review" % review)
        parts.append("; ".join(bits))
    cost = [i["spent"] for i in live if i.get("spent")]
    if cost:
        parts.append("%s spent in %d room%s left cooling with nobody in, over "
                     "the last %d whole days (estimate)"
                     % (_rs(sum(s["rs"] for s in cost)), len(cost),
                        "" if len(cost) == 1 else "s", cost[0]["n"]))
    down = [i for i in live if i["kind"] in ("recorder_down", "rooms_silent",
                                             "loop_silent")]
    if down:
        parts.append("monitoring reduced (%s)" % "; ".join(
            i["title"] for i in down[:2]))
    if proof_line:
        parts.append(proof_line)
    summary = ". ".join(p[0].upper() + p[1:] for p in parts) + "."
    # the page's big line is the first part alone; the rest goes under it
    headline = parts[0][0].upper() + parts[0][1:] + "."
    detail = ". ".join(p[0].upper() + p[1:] for p in parts[1:]) + "." \
        if len(parts) > 1 else ""
    # whose job, what to do, and where: one line per action, its places
    actions = {}
    for i in top + [x for x in live if x not in top][:5]:
        acts = actions.setdefault(i["owner"], [])
        w = i.get("where") or {}
        place = _short(w.get("room")) or w.get("floor") or ""
        for a in acts:
            if a[0] == i["action"]:
                if place and place not in a[1]:
                    a[1].append(place)
                break
        else:
            acts.append((i["action"], [place] if place else []))
    return {"issues": ranked, "live": live, "put_aside": put_aside,
            "top": top, "sections": sections, "summary": summary,
            "headline": headline, "detail": detail,
            "actions": actions, "compare": compare or {},
            "health": health_ or {}, "freshness": freshness or {},
            "rs_month": month, "critical": crit, "urgent": urgent,
            "review": review}


def action_html(mode, board, day):
    """The Facility Action Centre (Phase 4): Detection -> Recommendation ->
    Approval -> Work order -> Resolution -> Verification, as counts, and
    the work orders open with their due dates. board:
    issue_register.action_centre()."""
    import today_view as tv
    t = tv._t(mode)
    s = board["stages"]
    steps = (("Open (detected)", s.get("open", 0) + s.get("reviewed", 0)),
             ("Approved", s.get("approved", 0)),
             ("Work orders", s.get("assigned", 0)),
             ("Resolved", s.get("resolved", 0)),
             ("Verified", s.get("verified", 0)),
             ("Dismissed", s.get("dismissed", 0)))
    chips = "".join(
        '<div style="flex:1 1 110px;min-width:0;padding:8px 10px;border:1px '
        'solid %s;border-radius:10px"><div style="font-size:11.5px;color:%s">'
        '%s</div><div style="font-size:20px;font-weight:720">%d</div></div>'
        % (t["line"], t["muted"], _esc(k), v) for k, v in steps)
    rows = "".join(
        '<tr><td style="padding:5px 6px"><b>%s</b></td><td style="padding:5px '
        '6px">%s</td><td style="padding:5px 6px">%s</td><td style="padding:5px'
        ' 6px;white-space:nowrap">%s%s</td><td style="padding:5px 6px">%s</td>'
        '</tr>' % (_esc(w.get("wo")), _esc(w.get("title")),
                   _esc(w.get("assignee")), _esc(w.get("due")),
                   ' <b style="color:%s">overdue</b>' % t["crit"][0]
                   if w.get("overdue") else "", _esc(w.get("level")))
        for w in board["work_orders"])
    table = ('<div style="overflow-x:auto;margin-top:10px"><table style="width:'
             '100%%;border-collapse:collapse;font-size:13px"><tr style="color:%s;'
             'font-size:12px"><th style="text-align:left;padding:4px 6px">WO'
             '</th><th style="text-align:left;padding:4px 6px">Issue</th><th '
             'style="text-align:left;padding:4px 6px">Assigned to</th><th '
             'style="text-align:left;padding:4px 6px">Due</th><th style="text-'
             'align:left;padding:4px 6px">Level</th></tr>%s</table></div>'
             % (t["muted"], rows)) if rows else (
        '<div style="font-size:13px;color:%s;margin-top:8px">No work order '
        'open.</div>' % t["muted"])
    note = ("%d waiting for approval (Critical or High-cost). %d overdue. "
            "A resolved issue the rules do not find again on %d checked days "
            "is verified by the system; found again, it reopens. Odoo is not "
            "connected: the work orders can be downloaded in its fields, "
            "nothing is sent." % (board.get("awaiting_approval", 0),
                                  board.get("overdue", 0), 3))
    return ('<div style="display:flex;gap:10px;align-items:baseline;flex-wrap:'
            'wrap;margin:18px 0 8px"><span style="font-size:17px;font-weight:'
            '720;color:%s">Facility Action Centre</span><span style="font-size:'
            '12px;color:%s">detection to verification</span></div>%s'
            % (t["t1"], t["muted"], tv._card(t, '<div style="display:flex;'
                                             'flex-wrap:wrap;gap:8px">%s</div>'
                                             '%s<div style="font-size:12px;'
                                             'color:%s;margin-top:8px">%s</div>'
                                             % (chips, table, t["muted"],
                                                _esc(note)))))


# ---------------------------------------------------------------------- HTML
def _esc(s):
    return (str("" if s is None else s).replace("&", "&amp;")
            .replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;"))


TAG = {"CAMERA": "#1f63b8", "HISTORY": "#3d5a80", "METER": "#136c42",
       "ESTIMATE": "#8a5a00", "SHEET": "#6b4e9b", "SYSTEM": "#64635d"}
# the same tags on a dark card: lighter, so each still reads (3 Dec check)
TAG_DARK = {"CAMERA": "#7fb2f0", "HISTORY": "#a9bfdf", "METER": "#6fcf97",
            "ESTIMATE": "#e3b25e", "SHEET": "#bfa8e8", "SYSTEM": "#bdbab0"}
SEV_KIND = {"critical": "crit", "high": "crit", "medium": "warn",
            "low": "info"}


def _tag(src, dark=False):
    c = (TAG_DARK if dark else TAG).get(src, "#bdbab0" if dark else "#64635d")
    return ('<span style="display:inline-block;font-weight:700;font-size:9.5px;'
            'line-height:1.6;letter-spacing:.04em;padding:0 5px;border-radius:4px;'
            'border:1px solid %s;color:%s;margin-right:4px">%s</span>'
            % (c, c, _esc(src)))


def _history(state):
    """The register's line for an issue: since when, how often, its status."""
    if not state or not state.get("first_seen"):
        return ""
    first = state["first_seen"]
    bits = ["first flagged %s" % ("today" if first == state.get("today")
                                  else _day(first))]
    # only the days this page was opened count: a day nobody looked is
    # not a day the issue was absent
    if (state.get("looked_7") or 0) > 1:
        bits.append("on %d of the last %d days checked"
                    % (state.get("seen_7") or 0, state["looked_7"]))
    st = state.get("status", "open")
    if st != "open":
        who = (" to %s" % state["assignee"]) if st == "assigned" and \
            state.get("assignee") else ""
        bits.append("%s%s on %s" % (st.capitalize(), who,
                                    _day(state.get("status_day")) or "?"))
    if state.get("wo"):
        bits.append("work order %s, due %s%s" % (
            state["wo"], _day(state.get("due")) or "?",
            " — OVERDUE" if state.get("overdue") else ""))
    if state.get("level") in ("Critical", "High-cost") and st in (
            "open", "reviewed"):
        bits.append("%s: needs approval before a work order" % state["level"])
    if state.get("reopened"):
        bits.append("seen again after it was resolved")
    if state.get("note"):
        bits.append("note: “%s”" % state["note"])
    return " &middot; ".join(_esc(b) for b in bits)


def card(t, i, n=None, dark=False):
    """One issue as a card, in today_view's look (t: today_view._t(mode))."""
    import today_view as tv
    where = " &middot; ".join(_esc(x) for x in (
        (i.get("where") or {}).get("floor"),
        _short((i.get("where") or {}).get("room"))) if x)
    ev_html = "".join(
        '<div style="font-size:12.5px;margin:2px 0;color:%s">%s<b>%s</b>: %s'
        '</div>' % (t["t1"], _tag(e["source"], dark), _esc(e["label"]),
                    _esc(e["value"])) for e in i["evidence"])
    conf = i.get("confidence") or ("", "")
    hist = _history(i.get("state"))
    head = ('<div style="display:flex;gap:8px;align-items:flex-start;'
            'justify-content:space-between;flex-wrap:wrap"><div style="font-'
            'weight:700;font-size:15px;min-width:0">%s%s</div>%s</div>'
            % ("%d. " % n if n else "", _esc(i["title"]),
               tv._badge(t, SEV_KIND[i["severity"]], i["severity"].capitalize())))
    meta = ('<div style="font-size:12px;color:%s;margin:2px 0 6px">%s%s%s'
            '</div>' % (t["muted"], CAT_LABEL[i["category"]],
                        (" &middot; " + where) if where else "",
                        (" &middot; " + _esc(i["period"])) if i.get("period")
                        else ""))
    body = ('<div style="font-size:13.5px;margin-bottom:6px"><b>Why it '
            'matters.</b> %s</div>%s<div style="font-size:13.5px;margin-top:'
            '6px"><b>Do:</b> %s <span style="color:%s">(%s)</span></div>'
            '<div style="font-size:12px;color:%s;margin-top:4px">Confidence: '
            '<b>%s</b> &middot; %s</div>'
            % (_esc(i["why"]), ev_html, _esc(i["action"]), t["muted"],
               _esc(i["owner"]), t["muted"], _esc(conf[0]), _esc(conf[1])))
    if hist:
        body += ('<div style="font-size:12px;color:%s;margin-top:4px">%s</div>'
                 % (t["muted"], hist))
    return tv._card(t, head + meta + body)


def page(mode, b, campus, when, hosted=False):
    """The AI Facility Manager page."""
    import today_view as tv
    t = tv._t(mode)
    dark = mode == "dark"
    fr = b.get("freshness") or {}
    chips = []
    if fr.get("last_pass_min") is not None:
        ok = fr["last_pass_min"] <= STALE_MIN
        chips.append(tv._badge(t, "good" if ok else "crit", "last pass %s ago"
                               % _span(fr["last_pass_min"])))
    if fr.get("answering"):
        a, n = fr["answering"]
        chips.append(tv._badge(t, "good" if a == n else "warn",
                               "%d of %d rooms and places answering"
                               % (a, n)))
    if fr.get("ac_read"):
        a, n = fr["ac_read"]
        chips.append(tv._badge(t, "info", "%d of %d AC units read by a "
                               "camera" % (a, n)))
    chips.append(tv._badge(t, "info", "statuses kept on the office laptop"
                           if hosted else "statuses and history: this laptop"))
    head = ('<div style="font-size:12px;color:%s;margin:2px 0 6px">AI Facility '
            'Manager &middot; %s &middot; %s</div><div style="font-size:clamp('
            '19px,5vw,24px);font-weight:700;line-height:1.3;margin:6px 0 6px;'
            'color:%s">%s</div>%s<div style="display:flex;flex-wrap:wrap;gap:6px;'
            'margin:8px 0 14px">%s</div>'
            % (t["muted"], _esc(campus), _esc(when), t["t1"],
               _esc(b.get("headline") or b["summary"]),
               ('<div style="font-size:14.5px;line-height:1.5;color:%s;margin:'
                '0 0 4px">%s</div>' % (t["t2"], _esc(b["detail"])))
               if b.get("detail") else "", "".join(chips)))
    out = [head]

    def title(text, sub=""):
        return ('<div style="display:flex;gap:10px;align-items:baseline;'
                'flex-wrap:wrap;margin:18px 0 8px"><span style="font-size:17px;'
                'font-weight:720;color:%s">%s</span><span style="font-size:'
                '12px;color:%s">%s</span></div>' % (t["t1"], _esc(text),
                                                    t["muted"], _esc(sub)))
    out.append(title("Top %d issues requiring attention" % TOP,
                     "ranked by severity, then rupees"))
    if b["top"]:
        out.append('<div style="display:grid;gap:10px">%s</div>' % "".join(
            card(t, i, n, dark) for n, i in enumerate(b["top"], 1)))
    else:
        out.append(tv._card(t, "Nothing needs attention right now."))
    cost = [i for i in b["live"] if i.get("spent")]
    if cost:
        rows = "".join(
            '<tr><td style="padding:6px 8px">%s</td><td style="padding:6px 8px;'
            'text-align:right">%s</td><td style="padding:6px 8px;text-align:'
            'right;font-weight:650">%s</td><td style="padding:6px '
            '8px;color:%s">%s</td></tr>' % (
                _esc(_short((i["where"] or {}).get("room")) or i["title"]),
                _esc(for_hours(i["spent"]["h"])),
                _rs(i["spent"]["rs"]), t["muted"], _esc(i["confidence"][0]))
            for i in cost)
        out.append(title("Cost-saving opportunities", "spent with nobody in, "
                         "the last %d whole days; camera-read units only"
                         % cost[0]["spent"]["n"]))
        out.append(tv._card(t, '<div style="overflow-x:auto"><table style="'
                            'width:100%%;border-collapse:collapse;font-size:'
                            '13.5px"><tr style="color:%s;font-size:12px"><th '
                            'style="text-align:left;padding:4px 8px">Room</th>'
                            '<th style="text-align:right;padding:4px 8px">'
                            'Hours</th><th style="text-align:right;padding:'
                            '4px 8px">Spent</th><th style="text-align:left;padding:4px '
                            '8px">Confidence</th></tr>%s</table></div>'
                            % (t["muted"], rows)))
    for cat in CATEGORY:
        rest = [i for i in b["sections"][cat] if i not in b["top"]]
        if not rest:
            continue
        out.append(title(CAT_LABEL[cat], "%d more" % len(rest)))
        out.append('<div style="display:grid;gap:10px">%s</div>'
                   % "".join(card(t, i, dark=dark) for i in rest))
    h = b.get("health") or {}
    if h:
        names = (("monitoring", "Monitoring"), ("energy", "Energy (AC with "
                 "people in)"), ("ac_coverage", "AC read by a camera"),
                 ("maintenance", "Maintenance"))
        rows = "".join(
            '<div style="display:flex;gap:10px;justify-content:space-between;'
            'padding:6px 0;border-bottom:1px solid %s;font-size:13.5px"><span>'
            '%s<br><span style="font-size:11.5px;color:%s">%s</span></span>'
            '<b style="white-space:nowrap">%s</b></div>' % (
                t["line"], _esc(lab), t["muted"],
                _esc((h.get(k) or {}).get("how") or (
                    h.get("maintenance_note") if k == "maintenance"
                    else "not enough data")),
                ("%d%%" % h[k]["value"]) if h.get(k) else "unavailable")
            for k, lab in names)
        out.append(title("Building health", "each dimension apart; no "
                         "overall score is made up"))
        out.append(tv._card(t, rows))
    c = b.get("compare") or {}
    lines = []
    if c.get("new") is not None:
        lines.append("New today: <b>%d</b> &middot; no longer seen since "
                     "yesterday: <b>%d</b> &middot; still open from before: "
                     "<b>%d</b>" % (c["new"], c["gone"], c["still"]))
    if c.get("waste_today") is not None and c.get("waste_yday") is not None:
        lines.append("AC seen cooling empty rooms today so far %s, "
                     "yesterday by this time %s" % (_rs(c["waste_today"]),
                                                    _rs(c["waste_yday"])))
    if lines:
        out.append(title("Since yesterday"))
        out.append(tv._card(t, "<br>".join(lines)))
    if b["actions"]:
        out.append(title("Recommended actions", "by whose job it is"))
        out.append(tv._card(t, "".join(
            '<div style="margin:4px 0 8px"><b>%s</b><ul style="margin:4px 0 0 '
            '18px;padding:0">%s</ul></div>' % (
                _esc(owner), "".join(
                    '<li style="margin:2px 0">%s%s</li>' % (
                        _esc(a), (' <span style="color:%s">&middot; %s</span>'
                                  % (t["muted"], _esc(", ".join(where))))
                        if where else "") for a, where in acts))
            for owner, acts in b["actions"].items())))
    if b["put_aside"]:
        out.append('<details style="margin:14px 0"><summary style="cursor:'
                   'pointer;font-weight:650">Resolved or dismissed (%d)'
                   '</summary><div style="display:grid;gap:10px;margin-top:8px">'
                   '%s</div></details>' % (len(b["put_aside"]), "".join(
                       card(t, i, dark=dark) for i in b["put_aside"])))
    out.append(
        '<details style="margin:10px 0 4px"><summary style="cursor:pointer;'
        'font-weight:650">How this is worked out</summary><div style="font-'
        'size:13px;line-height:1.6;color:%s;margin-top:6px">Every issue is a '
        'rule over the system’s own figures — no generated guess. Each '
        'evidence line says its source: %s. Rupees only where a camera reads '
        'the unit; a room whose camera did not answer is unknown, never '
        'empty. Thresholds: AC waste on %d+ of the last whole days at Rs '
        '%d+ a day; a meter day under %d%% or over %d%% of its usual; the '
        'loop silent %d+ min makes nothing live.</div></details>'
        % (t["muted"], " ".join(_tag(s, dark) for s in SOURCES),
           WASTE_LEAST_DAYS,
           WASTE_LEAST_RS, METER_LOW * 100, METER_HIGH * 100, STALE_MIN))
    return "".join(out)
