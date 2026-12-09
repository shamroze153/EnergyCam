"""Each asset's history, for the 3D (9 Dec 2026, Shamroze: "genset p click
krun or history ajae uski sb", and for the ACs).

Click 140-H's genset or an AC in the 3D and its card shows what it is, its
service plan and when each task is next due, the FM team's service
records, its run (an AC: the hours a camera saw it on, day by day), and the
facilities WhatsApp groups' complaints, jobs, runs and diesel about it
(office laptop only, where that register is).

Nothing is made up. No record is "no service record yet"; the intervals are
typical until the FM team sets theirs (service_plan.yaml); a genset's hour
meter is known only where somebody wrote it down. Pure: the dashboard
gathers the inputs (rooms_dashboard.twin_asset_history). Every value is a
string or a number, so the 3D can embed it as JSON.
"""
import csv
import os
from datetime import date, datetime

HERE = os.path.dirname(os.path.abspath(__file__))
PLAN = os.path.join(HERE, "service_plan.yaml")
# the FM team's service records: this laptop only (git-ignored)
LOG = os.path.join(HERE, "service_log.csv")
FIELDS = ("asset_id", "date", "task", "work", "hour_meter", "by", "cost_rs",
          "findings", "next_due")
EVENTS = 12            # newest events on a card
SOON_DAYS = 7          # a task this close by date is "due soon"
SOON_SHARE = 0.1       # ... or this share of its run hours left
GENSET = "GS-01"       # the genset's key in its 3D place (twin_rooms.ASSETS)


# ------------------------------------------------------------------ inputs
def load_plan(path=PLAN):
    """{asset type ("AC", "GS"): [{task, every_run_h, every_days, note}]};
    {} without the file."""
    try:
        import yaml
        with open(path, encoding="utf-8") as f:
            return (yaml.safe_load(f) or {}).get("types") or {}
    except Exception:                                       # noqa: BLE001
        return {}


def load_gensets(path=os.path.join(HERE, "gensets.yaml")):
    """gensets.yaml as a dict ({} without it)."""
    try:
        import yaml
        with open(path, encoding="utf-8") as f:
            return yaml.safe_load(f) or {}
    except Exception:                                       # noqa: BLE001
        return {}


# serial numbers off the nameplates: this laptop only (git-ignored)
LOCAL = os.path.join(HERE, "gensets.local.yaml")


def load_local(path=LOCAL):
    """{site: {set_serial, alternator_serial, engine_serial, made}}; {}
    without the file (the hosted page)."""
    return load_gensets(path)


def plan_for(plan, kind, asset_id):
    """The asset's own tasks where service_plan.yaml lists its ID, else
    its type's."""
    return plan.get(asset_id) or plan.get(kind) or []


# A usual diesel set's fuel, litres an hour per kW of its rating, at no /
# quarter / half / three-quarter / full load (chatbot.ENGINE_CURVE's table)
USUAL = ((0.0, 0.0299), (0.25, 0.1086), (0.5, 0.1873), (0.75, 0.2676),
         (1.0, 0.3433))


def _interp(pts, x):
    x = max(pts[0][0], min(pts[-1][0], x))
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        if x <= x1:
            return y0 + (y1 - y0) * (x - x0) / (x1 - x0)
    return pts[-1][1]


def set_curve(gen):
    """[(share of the standby rating, litres an hour)] for a set with its
    maker's table (gensets.yaml fuel_curve_lph): the table where it goes,
    and below its lowest load the usual curve's shape scaled to meet it.
    None without a table."""
    tab = gen.get("fuel_curve_lph") or {}
    kw = float(gen.get("standby_kw") or 0.0)
    if not tab or not kw:
        return None
    pts = sorted((float(k), float(v)) for k, v in tab.items())
    low = pts[0][0]
    k = pts[0][1] / (kw * _interp(USUAL, low))
    return [(f, kw * per * k) for f, per in USUAL if f < low] + pts


def set_litres(gen, load_kw):
    """(litres an hour at load_kw, True where below the maker's table) or
    (None, False) without a table."""
    c = set_curve(gen)
    if not c:
        return None, False
    share = float(load_kw) / float(gen["standby_kw"])
    lowest = min(float(k) for k in gen["fuel_curve_lph"])
    return _interp(c, share), share < lowest


def load_for_litres(gen, lph):
    """The kW at which the set burns `lph` by its curve (None without one,
    or past full load)."""
    c = set_curve(gen)
    if not c or lph > c[-1][1]:
        return None
    inv = [(l, f) for f, l in c]
    return _interp(inv, lph) * float(gen["standby_kw"])


def _day(v):
    """A date from '2026-12-01', '01/12/2026' or '1 Dec 2026'; else None."""
    if isinstance(v, datetime):
        return v.date()
    if isinstance(v, date):
        return v
    s = str(v or "").strip()
    for fmt in ("%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y", "%d %b %Y", "%d %B %Y"):
        try:
            return datetime.strptime(s, fmt).date()
        except ValueError:
            continue
    return None


def _num(v):
    try:
        s = str(v).replace(",", "").strip()
        return float(s) if s else None
    except (TypeError, ValueError):
        return None


def load_log(path=LOG):
    """The FM team's records, oldest first: [{asset_id, date (a date),
    task, work, hour_meter, by, cost_rs, findings, next_due}]. A row with no
    asset ID or no readable date is left out; [] without the file."""
    try:
        with open(path, encoding="utf-8-sig", newline="") as f:
            rows = list(csv.DictReader(f))
    except OSError:
        return []
    out = []
    for r in rows:
        d = _day(r.get("date"))
        aid = str(r.get("asset_id") or "").strip()
        if not aid or d is None:
            continue
        out.append({"asset_id": aid, "date": d,
                    "task": str(r.get("task") or "").strip(),
                    "work": str(r.get("work") or "").strip(),
                    "hour_meter": _num(r.get("hour_meter")),
                    "by": str(r.get("by") or "").strip(),
                    "cost_rs": _num(r.get("cost_rs")),
                    "findings": str(r.get("findings") or "").strip(),
                    "next_due": _day(r.get("next_due"))})
    out.sort(key=lambda r: r["date"])
    return out


# ------------------------------------------------------------------ helpers
def _d(d):
    return d.strftime("%d %b %Y") if d else ""


def _rs(v):
    return "Rs {:,.0f}".format(v)


def _h(v):
    return "{:,.0f} h".format(v) if v >= 10 else "%.1f h" % v


def _same_task(a, b):
    a, b = str(a or "").lower().strip(), str(b or "").lower().strip()
    return bool(a and b) and (a in b or b in a)


def due(task, records, today, run_h_since=None, run_basis=""):
    """One plan task against the asset's records: {task, every, last,
    status, text}. status: "no record", "ok", "due soon", "due", "overdue".
    run_h_since(last record's date) -> hours run since it, or None."""
    every = []
    if task.get("every_run_h"):
        every.append("%s run" % _h(float(task["every_run_h"])))
    if task.get("every_days"):
        every.append("%d days" % int(task["every_days"]))
    out = {"task": task.get("task", ""), "every": " or ".join(every),
           "note": task.get("note") or "", "last": None, "status": "no record",
           "text": "no service record yet: the FM team's first entry starts "
                   "the clock"}
    mine = [r for r in records if _same_task(r["task"], task.get("task"))]
    if not mine:
        return out
    last = mine[-1]
    out["last"] = _d(last["date"])
    parts, worst = [], "ok"
    rank = {"ok": 0, "due soon": 1, "due": 2, "overdue": 3}

    def worse(s):
        return s if rank[s] > rank[worst] else worst
    if last.get("next_due") or task.get("every_days"):
        when = last.get("next_due") or date.fromordinal(
            last["date"].toordinal() + int(task["every_days"]))
        left = (when - today).days
        out["left"] = left
        if left < 0:
            worst = worse("overdue")
            parts.append("%d days overdue (was due %s)" % (-left, _d(when)))
        elif left == 0:
            worst = worse("due")
            parts.append("due today")
        else:
            worst = worse("due soon" if left <= SOON_DAYS else "ok")
            parts.append("due %s, in %d days" % (_d(when), left))
    if task.get("every_run_h"):
        ran = run_h_since(last) if run_h_since else None
        if ran is None:
            parts.append("run hours since then not known")
        else:
            cap = float(task["every_run_h"])
            left = cap - ran
            if left < 0:
                worst = worse("overdue")
            elif left <= SOON_SHARE * cap:
                worst = worse("due soon")
            parts.append("%s run since (%s)%s" % (
                _h(ran), run_basis,
                "" if left >= 0 else ", %s over" % _h(-left)))
    out["status"], out["text"] = worst, "; ".join(parts)
    return out


def _event(when, kind, text, status=""):
    return {"t": when.isoformat() if hasattr(when, "isoformat") else "",
            "day": _d(when.date() if isinstance(when, datetime) else when),
            "kind": kind, "text": str(text or "")[:160],
            "status": str(status or "")}


def _service_events(records):
    out = []
    for r in records:
        bits = [r["task"] or "service", r["work"]]
        if r["hour_meter"] is not None:
            bits.append("hour meter %s" % _h(r["hour_meter"]))
        if r["cost_rs"]:
            bits.append(_rs(r["cost_rs"]))
        if r["findings"]:
            bits.append("found: " + r["findings"])
        if r["by"]:
            bits.append("by " + r["by"])
        out.append(_event(r["date"], "service",
                          " · ".join(b for b in bits if b), "done"))
    return out


def _newest(events):
    events.sort(key=lambda e: e["t"], reverse=True)
    return events[:EVENTS]


RANK = {"no record": -1, "ok": 0, "due soon": 1, "due": 2, "overdue": 3}


def top(tasks, today_line, key=""):
    """The card's head (9 Dec, Shamroze: "bohat lambi row aa jati hai ...
    main cheezen aani chahiye, headings aani chahiye, un ke peeche"): the
    worst task's status, the next service, today's hours and one key
    line; the rest of the card opens under its headings."""
    seen = [t for t in tasks if t["status"] != "no record"]
    status = max((t["status"] for t in seen), key=RANK.get) if seen \
        else ("no record" if tasks else "")
    if seen:
        nxt = min(seen, key=lambda t: (-RANK[t["status"]],
                                       t.get("left", 10 ** 6)))
        nxt = "%s: %s" % (nxt["task"], nxt["text"])
    elif tasks:
        nxt = "not known until the FM team's first entry starts the clock"
    else:
        nxt = ""
    return {"status": status, "next": nxt, "today": today_line, "key": key}


# ------------------------------------------------------------------ genset
def genset_card(asset_id, gen, fuel_rs, fuel_date, records, plan, today,
                wa=None, serials=None):
    """The genset's card. gen: its gensets.yaml entry; records: its rows of
    the service log; wa: {"complaints", "maintenance", "generator", "fuel"}
    of wa_store.derive, this campus's only, or None (the hosted page);
    serials: its gensets.local.yaml entry (this laptop only) or None."""
    lph = float(gen.get("litres_per_hour") or 0.0)
    rate = float(fuel_rs or 0.0)
    facts = []
    if gen.get("model"):
        age = today.year - int(gen["made"]) if gen.get("made") else None
        facts.append(["Set", "%s, made %s%s" % (
            gen["model"], gen.get("made", "?"),
            " (%d years old)" % age if age is not None else "")])
        facts.append(["Rating", "standby %s kVA / %s kW · prime %s" % (
            gen.get("kva", "?"), gen.get("standby_kw", "?"),
            gen.get("prime", "?"))])
        for k, label in (("electrical", "Electrical"), ("engine", "Engine"),
                         ("alternator", "Alternator"),
                         ("dealer", "Service")):
            if gen.get(k):
                facts.append([label, str(gen[k])])
        hy = gen.get("standby_hours_year")
        if hy:
            facts.append(["Standby duty", "Cat: typically %s h a year, at "
                          "most %s; more than that is prime duty (%s)"
                          % (hy[0], hy[1], gen.get("prime", "a lower rating"))])
    else:
        facts.append(["Set", "%s kVA diesel standby generator"
                      % gen.get("kva", "?")])
    curve = set_curve(gen)
    if curve:
        tab = sorted((float(k), float(v))
                     for k, v in gen["fuel_curve_lph"].items())
        facts.append(["Fuel (Cat)", ", ".join(
            "%g L/h at %d%%" % (v, round(100 * k)) for k, v in
            reversed(tab)) + " of its rating"])
    if lph:
        at = load_for_litres(gen, lph) if curve else None
        facts.append(["Fuel (sheet)", "%.1f L every hour run (the Hard FM "
                      "sheet's rule, 0.144 L per kVA; not measured)%s" % (
                          lph, "" if at is None else
                          " -- what this engine burns at about %.0f kW, %d%% "
                          "of its rating" % (at, round(100 * at /
                                                      float(gen["standby_kw"]))
                                             ))])
    load = {k: float(v) for k, v in (gen.get("load_kw") or {}).items() if v}
    if load and rate and (curve or lph):
        parts = []
        for season, kw in load.items():
            if curve:
                l, est = set_litres(gen, kw)
                parts.append("%s ~%.0f kW (%d%%): ~%.1f L/h%s, %s an hour, "
                             "%s a unit" % (
                                 season, kw,
                                 round(100 * kw / float(gen["standby_kw"])),
                                 l, " (estimated below Cat's 50%)" if est
                                 else "", _rs(l * rate), _rs(l * rate / kw)))
            else:
                parts.append("%s %s a unit (%.0f kW)" % (
                    season, _rs(lph * rate / kw), kw))
        facts.append(["At 140-H's load" if curve else "A unit",
                      " · ".join(parts)])
        if curve and lph:
            facts.append(["By the sheet", "%s an hour at Rs %.2f a litre (%s)"
                          ": %s" % (
                              _rs(lph * rate), rate,
                              _d(_day(fuel_date)) or fuel_date or "",
                              " · ".join("%s %s a unit" % (
                                  s, _rs(lph * rate / kw))
                                  for s, kw in load.items()))])
            share = max(load.values()) / float(gen["standby_kw"])
            if share < 0.3:
                facts.append(["Light load", "%d%% of its rating at most: a "
                              "diesel run long under ~30%% glazes and wet-"
                              "stacks, so a monthly run on load is in its plan"
                              % round(100 * share)])
            facts.append(["To settle", "a fuel-dip test at the next outage: "
                          "litres before and after, the hours, and the kW "
                          "on its control panel"])
    elif lph and rate:
        facts.append(["An hour run", "%s at Rs %.2f a litre"
                      % (_rs(lph * rate), rate)])
    if gen.get("tank_litres") and (lph or curve):
        t = float(gen["tank_litres"])
        bits = []
        if curve and load:
            l, _e = set_litres(gen, max(load.values()))
            bits.append("about %.0f h at %s's load (Cat)" % (
                t / l, max(load, key=load.get)))
        if lph:
            bits.append("%.0f h at the sheet's rate" % (t / lph))
        facts.append(["Tank", "%s L: %s" % (gen["tank_litres"],
                                             ", ".join(bits))])
    if serials:
        facts.append(["Serials", " · ".join(
            "%s %s" % (k.replace("_serial", ""), v)
            for k, v in serials.items() if k.endswith("serial") and v) +
            " (this laptop only)"])
    meters = [(r["date"], r["hour_meter"]) for r in records
              if r["hour_meter"] is not None]
    for g in (wa or {}).get("generator") or []:
        m = g.get("stop_meter")
        if m is not None and g.get("stop"):
            meters.append((g["stop"].date(), float(m)))
    meters.sort()
    if meters:
        facts.append(["Hour meter", "%s on %s (the last one written down)"
                      % (_h(meters[-1][1]), _d(meters[-1][0]))])
    else:
        facts.append(["Hour meter", "not known: write it in each service "
                                    "record"])

    def ran(last):
        if last.get("hour_meter") is None or not meters:
            return None
        # only a reading written after the service tells how far it ran
        later = [m for d, m in meters if d > last["date"]]
        return max(0.0, max(later) - last["hour_meter"]) if later else None
    tasks = [due(t, records, today, ran, "hour meter")
             for t in plan_for(plan, "GS", asset_id)]
    events = _service_events(records)
    for c in (wa or {}).get("complaints") or []:
        events.append(_event(c["opened"], "complaint", c.get("text"),
                             c.get("status")))
    for m in (wa or {}).get("maintenance") or []:
        events.append(_event(m["ts"], "job done", m.get("text"),
                             "done (reported)"))
    for g in (wa or {}).get("generator") or []:
        when = g.get("start") or g.get("stop")
        if not when:
            continue
        txt = "ran %s" % _h(g["hours"]) if g.get("hours") is not None \
            else "run: " + (g.get("note") or "")
        events.append(_event(when, "run", txt))
    # the head: today's runs (the groups) or the hour meter, and the fuel
    runs = [g for g in (wa or {}).get("generator") or []
            if (g.get("start") or g.get("stop"))
            and (g.get("start") or g.get("stop")).date() == today]
    if runs:
        hs = [g["hours"] for g in runs if g.get("hours") is not None]
        now = "ran %s today (the WhatsApp groups)" % _h(sum(hs)) if hs \
            else "%d run%s reported today" % (len(runs), "s" * (len(runs) > 1))
    elif meters:
        now = "no run reported today · hour meter %s on %s" % (
            _h(meters[-1][1]), _d(meters[-1][0]))
    else:
        now = "today's run hours not known: no hour meter written down yet"
    key = ""
    if curve and lph and load:
        season = max(load, key=load.get)
        key = "Fuel: the sheet charges %.1f L/h; Cat's table gives ~%.0f L/h " \
              "at 140-H's %s load" % (lph, set_litres(gen, load[season])[0],
                                      season)
    elif lph:
        key = "Fuel: %.1f L every hour run (the sheet)" % lph
    for f in (wa or {}).get("fuel") or []:
        qty = f.get("qty")
        events.append(_event(f["ts"], "diesel", "%s %s added" % (
            "" if qty is None else ("%g" % qty), f.get("unit") or "litres")
            if qty is not None else f.get("text")))
    return {"id": asset_id, "kind": "genset", "facts": facts, "tasks": tasks,
            "events": _newest(events), "run": [],
            "records": len(records), "wa": wa is not None,
            "top": top(tasks, now, key)}


# ---------------------------------------------------------------------- AC
def ac_card(asset_id, profile, run_days, records, plan, today,
            wa_hist=None):
    """An AC unit's card. profile: asset_intel.ac_profiles' row for its
    room (or None); run_days: [(date, on_h, empty_on_h, so_far)] for the
    room from the ledger; wa_hist: wa_ops.room_history's entries for the
    room, or None (the hosted page). The room's units share the camera's
    hours: the ledger counts the room, not each unit."""
    p = profile or {}
    facts = []
    if p:
        facts.append(["The room's units", "%d%s" % (
            p.get("units") or 1,
            (", %s tons" % ("%g" % p["tons"])) if p.get("tons") else "")])
        if p.get("read"):
            how = ", ".join("%s by %s" % (x.get("label"), x.get("how"))
                            for x in p.get("labels") or [] if x.get("label"))
            facts.append(["A camera reads", "%d of %d%s" % (
                p["read"], p.get("units") or 1, (": " + how) if how else "")])
        else:
            facts.append(["A camera reads", "none of them: its run is not "
                                            "measured"])
        u = p.get("usage") or {}
        if u:
            facts.append(["Last %d days" % u["days"],
                          "on %.1f h a day, %.1f h of it with the room empty"
                          % (u.get("on_h") or 0.0, u.get("empty_on_h") or 0.0)])
        if p.get("score") is not None:
            facts.append(["Attention", "%d, %s (measured use, not a failure "
                                       "prediction)" % (p["score"], p["band"])])
        elif p.get("no_score"):
            facts.append(["Attention", "not scored: " + p["no_score"]])
        if p.get("now"):
            facts.append(["Now", "running" if p["now"] == "on" else "off"])
    whole = [(d, h) for d, h, _e, so_far in run_days or [] if not so_far]
    seen = bool(p.get("read"))

    def ran(last):
        if not seen or not whole:
            return None
        since = [h for d, h in whole if d >= last["date"]]
        if whole[0][0] <= last["date"]:
            return sum(since)
        # the service is older than the ledger days read here: the days
        # before them at the same pace (said in the text)
        pace = sum(h for _d0, h in whole) / len(whole)
        gap = (whole[0][0] - last["date"]).days
        return sum(since) + pace * gap
    basis = "the camera" if seen else ""
    tasks = [due(t, records, today, ran, basis)
             for t in plan_for(plan, "AC", asset_id)]
    events = _service_events(records)
    for e in wa_hist or []:
        if e.get("category") not in (None, "HVAC"):
            continue
        events.append(_event(e["ts"], e.get("kind") or "complaint",
                             e.get("text"), e.get("status")))
    run = [[d.strftime("%a %d"), round(float(h), 1), round(float(eh), 1),
            bool(so_far)] for d, h, eh, so_far in run_days or []] \
        if seen else []
    # the head: now, today's hours by the camera, the attention score
    td = [(h, eh) for d, h, eh, _s in run_days or [] if d == today]
    if not seen:
        now = "not measured: no camera reads this room's units"
    elif td:
        now = "on %s today so far, %s of it with the room empty" % (
            _h(td[-1][0]), _h(td[-1][1]))
    else:
        now = "no camera reading today yet"
    if p.get("now") and seen:
        now = ("running now" if p["now"] == "on" else "off now") + " · " + now
    key = ""
    if p.get("score") is not None:
        key = "Attention %d, %s (measured use, not a failure prediction)" % (
            p["score"], p["band"])
    return {"id": asset_id, "kind": "ac", "facts": facts, "tasks": tasks,
            "events": _newest(events), "run": run, "records": len(records),
            "wa": wa_hist is not None, "top": top(tasks, now, key)}


def for_asset(records, asset_id):
    return [r for r in records if r["asset_id"] == asset_id]
