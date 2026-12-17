"""WhatsApp operations: the command line, the report and the links to the
rest of Digital Workplace (3 Dec 2026, the local operations bot's first
phase -- docs/whatsapp_ops.md).

    python wa_ops.py demo            the proof of concept on test messages
    python wa_ops.py ingest [files]  read the authorised groups' exports
    python wa_ops.py report          the Excel register (whatsapp/reports/)
    python wa_ops.py ac-alerts       draft "AC running, room empty" alerts
                                     from the cameras' latest pass (dry-run)
    python wa_ops.py status          what is kept, the local model, the mode
    python wa_ops.py llm-test [n]    the local model on n unsure messages
    python wa_ops.py pause | resume  stop / allow every draft

Everything stays on this laptop: whatsapp/ (the database, the reports, the
config naming the groups) is git-ignored. Nothing is ever sent: there is
no WhatsApp connector yet, and the mode is dry-run.
"""
import ctypes
import glob
import os
import re
import sys
from datetime import datetime

import yaml

import wa_chat as wc
import wa_outbox as wo
import wa_store as ws
import wa_xlsx

HERE = os.path.dirname(os.path.abspath(__file__))
CONFIG = os.path.join("whatsapp", "config.yaml")
REPORTS = os.path.join("whatsapp", "reports")


def load_config(path=CONFIG):
    """The local config (whatsapp/config.yaml), over the defaults."""
    cfg = dict(wo.DEFAULTS)
    try:
        with open(path, encoding="utf-8") as fh:
            cfg.update(yaml.safe_load(fh) or {})
    except OSError:
        pass
    return cfg


def exports(cfg):
    """The newest export of each authorised group in the export folders
    (a .txt beats the .zip of the same export: the same text, no media)."""
    allowed = cfg.get("groups") or []
    found = {}
    for folder in cfg.get("export_folders") or [
            os.path.join(os.path.expanduser("~"), "Downloads")]:
        folder = os.path.expanduser(folder)
        # the folder and one level down: an export unzipped where it came
        for p in glob.glob(os.path.join(folder, "*.txt")) + \
                glob.glob(os.path.join(folder, "*", "*.txt")) + \
                glob.glob(os.path.join(folder, "WhatsApp Chat*.zip")):
            name = os.path.basename(p)
            if not (name.startswith("WhatsApp Chat") or
                    name.lower() in ("chat.txt", "_chat.txt")):
                continue
            g = wc.group_of(p)
            if g not in allowed:
                continue
            key = (g, p.lower().endswith(".zip"))
            if key not in found or os.path.getmtime(p) > os.path.getmtime(
                    found[key]):
                found[key] = p
    out = {}
    for (g, is_zip), p in sorted(found.items(), key=lambda kv: kv[0][1]):
        out.setdefault(g, p)
    return out


def web_lines(items):
    """WhatsApp Web's messages as export lines. Each message on the page
    carries its own "[10:42 am, 23/09/2026] Name: " (data-pre-plain-text);
    items: [[pre, text], ...]. Returns Android-export lines
    ("23/09/2026, 10:42 am - Name: text"), the text's own lines after."""
    out = []
    rx = re.compile(r"^\[(\d{1,2}[:.]\d{2}(?:\s?[APap]\.?[Mm]\.?)?),\s*"
                    r"(\d{1,2}/\d{1,2}/\d{2,4})\]\s*(.*?):\s?$")
    for pre, text in items:
        m = rx.match(str(pre or "").strip() + (" " if not str(pre or "")
                                               .endswith(" ") else ""))
        if not m:
            m = rx.match(str(pre or "").strip())
        if not m:
            continue
        clock, day, who = m.groups()
        body = str(text or "").replace("\r", "")
        first, _, rest = body.partition("\n")
        out.append("%s, %s - %s: %s" % (day, clock.replace(".", ":"), who,
                                        first))
        out += rest.split("\n") if rest else []
    return out


def ingest_web(path, cfg=None, con=None):
    """A file of WhatsApp Web messages ({group: [[pre, text], ...]}, made by
    the page script in docs/whatsapp_ops.md) into the register: only the
    authorised groups; an export's rules apply (only what is new)."""
    import json
    cfg = cfg or load_config()
    con = con or ws.connect()
    allowed = set(cfg.get("groups") or [])
    with open(path, encoding="utf-8") as fh:
        data = json.load(fh)
    added = {}
    for group, items in data.items():
        if group not in allowed:
            continue
        msgs = wc.parse_lines(web_lines(items), group)
        added.update(ws.ingest(con, msgs, path, me=cfg.get("me"),
                               groups=allowed))
    return added


def ingest(paths=None, cfg=None, con=None, llm=False):
    cfg = cfg or load_config()
    con = con or ws.connect()
    files = paths or list(exports(cfg).values())
    fn = wc.llm_understand if llm and wc.llm_available() else None
    added = {}
    for p in files:
        got = ws.ingest(con, wc.read_export(p), p, me=cfg.get("me"),
                        groups=set(cfg.get("groups") or []) or None, llm=fn)
        for g, n in got.items():
            added[g] = added.get(g, 0) + n
    return added


# ------------------------------------------------------------------ report
def report(derived, path, groups=None, now=None):
    """The register as an Excel workbook, the way it was made by hand."""
    now = now or datetime.now()
    c_rows = [[c["cid"], c["opened"], "/".join(c["campuses"]), c["floor"],
               c["room"] or c["area"], c["category"], c["text"],
               c["reporter"], c["evidence"], c["status"],
               "yes" if c.get("overdue") else "", c.get("repeats") or "",
               c["resolved"], c["resolved_by"], c["resolution"],
               round(c["hours"], 1) if c["hours"] is not None else None,
               c["grp"]] for c in derived["complaints"]]
    head = ["Complaint ID", "Opened", "Campus", "Floor", "Room / area",
            "Trade", "Complaint (as written)", "Reported by", "Photos",
            "Status", "Overdue", "Same place & trade (30 days)",
            "Resolved", "Resolved by", "Resolution (as written)",
            "Hours to resolve", "Group"]
    open_ = sorted([r for r, c in zip(c_rows, derived["complaints"])
                    if c["status"] != "resolved"], key=lambda r: r[1])
    s = derived["stats"]
    summary = [["Made", now.strftime("%Y-%m-%d %H:%M")],
               ["Groups", ", ".join(groups or [])],
               ["Complaints recorded", s["total"]],
               ["Open", s["open"]], ["In progress", s["in_progress"]],
               ["Resolved (as reported in a group)", s["resolved"]],
               ["Not closed in the chat (no matching 'done' within 21 "
                "days -- may have been done without a message)",
                s.get("unclosed", 0)],
               ["Overdue (open past 3 days; safety 1)", s["overdue"]],
               ["Median hours to resolve",
                round(s["median_hours"], 1) if s["median_hours"] else None],
               ["Places with a repeat complaint", s["repeat_places"]],
               ["Waiting for a person (last 14 days)",
                len(derived["review"])],
               ["Older unclear messages (not queued)",
                derived["unclear_old"]], ["", ""],
               ["How", "A complaint is recorded only when its place and "
                       "trade are written. A job reported done closes a "
                       "complaint only when exactly one open complaint of "
                       "the same place fits; otherwise a person decides. "
                       "Nothing is filled in that the message did not "
                       "say."]]
    summary += [["Trade: " + k, v] for k, v in s["by_category"].items()]
    summary += [["Campus: " + k, v] for k, v in s["by_campus"].items()]
    sheets = [
        ("Summary", ["What", "Figure"], summary, [42, 90]),
        ("Complaints", head, c_rows),
        ("Not resolved", head, open_),
        ("Maintenance done", ["Date", "Campus", "Floor", "Room / area",
                              "Trade", "Kind", "Work (as written)",
                              "Material", "Quantity", "By", "Complaint ID",
                              "Photos"],
         [[m["ts"], "/".join(m["campuses"]), m["floor"],
           m["room"] or m["area"], m["category"], m["what"], m["text"],
           m["material"], m["qty"], m["by"], m["cid"], m["evidence"]]
          for m in derived["maintenance"]]),
        ("Generator", ["Campus", "Started", "Stopped",
                       "Hours (between the messages)",
                       "Hours (hour meter)", "Note", "By"],
         [[g.get("campus"), g.get("start"), g.get("stop"),
           round(g["hours"], 2) if g.get("hours") is not None else None,
           g.get("meter_hours"), g.get("note"), g.get("by")]
          for g in derived["generator"]]),
        ("Diesel", ["Date", "Campus", "Quantity", "Unit", "By",
                    "Message"],
         [[f["ts"], f["campus"], f["qty"], f["unit"], f["by"], f["text"]]
          for f in derived["fuel"]]),
        ("Meter readings", ["Date", "Meter", "Campus", "Reading",
                            "Previous", "Units since", "A day",
                            "To verify", "By"],
         [[r["ts"], r["meter"], r["campus"], r["reading"], r["previous"],
           r["units"], round(r["per_day"], 1) if r["per_day"] else None,
           r["flag"], r["by"]] for r in derived["readings"]]),
        ("Needs review", ["Date", "Group", "Read as", "Why",
                          "Complaints that fit", "Message", "From"],
         [[r["ts"], r["grp"], r["kind"], r["reason"],
           ", ".join(r["candidates"]), r["text"], r["sender"]]
          for r in derived["review"]]),
    ]
    if isinstance(path, str):
        os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    return wa_xlsx.write(path, sheets)


# ----------------------------------------------- the cameras' latest pass
def _private(spec, now):
    """rooms.yaml's private hours ("15:00,20:00", flat pairs) at now."""
    vals = [v for v in str(spec or "").split(",") if v.strip()]
    for a, b in zip(vals[::2], vals[1::2]):
        try:
            ta = datetime.strptime(a.strip(), "%H:%M").time()
            tb = datetime.strptime(b.strip(), "%H:%M").time()
        except ValueError:
            continue
        t = now.time()
        if (ta <= t < tb) if ta < tb else (t >= ta or t < tb):
            return True
    return False


def live_rooms(now=None):
    """Every room as the loop last wrote it, for the AC alert: read with
    the dashboard's read-only role, and only while the loop reports (its
    heartbeat under 15 minutes old) -- a silent loop says nothing of now.
    Returns (rooms, minutes since the last pass)."""
    import pandas as pd
    import psycopg2
    from dotenv import load_dotenv
    import campus_view
    import ledger_data
    load_dotenv(os.path.join(HERE, ".env"))
    url = os.getenv("DASHBOARD_DATABASE_URL") or os.getenv("DATABASE_URL")
    now = now or datetime.now()
    con = psycopg2.connect(url, sslmode=os.getenv("DB_SSLMODE", "require"),
                           connect_timeout=10)
    try:
        cur = con.cursor()
        cur.execute("SELECT DISTINCT ON (room) room, status, empty_since, "
                    "ac_state, timestamp FROM room_events"
                    " ORDER BY room, timestamp DESC")
        import ledger_data
        latest = {k: v["row"] for k, v in ledger_data.carry_over_latest(
            {r[0]: {"row": r[1:4], "at": r[4]} for r in cur.fetchall()}
        ).items()}
        cur.execute("SELECT max(timestamp) FROM heartbeat")
        beat = cur.fetchone()[0]
    finally:
        con.close()
    age = None
    if beat is not None:
        age = (pd.Timestamp.now(tz="UTC") - pd.Timestamp(beat)
               ).total_seconds() / 60.0
    read = campus_view.calibrated_counts()
    rooms = []
    for _, r in ledger_data.rooms_frame().iterrows():
        status, empty_since, ac = latest.get(r["room"], (None, None, None))
        since = None
        if empty_since is not None:
            since = pd.Timestamp(empty_since).tz_convert(
                "Asia/Karachi").tz_localize(None).to_pydatetime()
        empty_after = r.get("empty_after")
        rooms.append({
            "room": r["room"], "short": str(r["room"]).replace("140-H ", ""),
            "campus": r.get("campus"), "status": status, "ac_state": ac,
            "empty_since": since,
            "empty_after": int(empty_after) if empty_after == empty_after and
            empty_after else None,
            "private": _private(r.get("private_hours"), now),
            "read_units": int(read.get(r["room"], 0)),
            "alerts": bool(r.get("alerts", True))})
    return rooms, age


# ------------------------------------------- the rest of Digital Workplace
def room_history(derived, rooms):
    """{rooms.yaml room: [entries]} -- the groups' complaints and jobs done
    placed on the room they name: the same campus and the room's number
    ("Room 17") or its kind of place (reception, mosque, cafe ...) in its
    name, and only where exactly one room of the campus fits. rooms:
    [{room, campus}] (rooms.yaml)."""
    by_campus = {}
    floor_of = {}
    std = {"Basement", "Ground floor", "First floor", "Second floor",
           "Top floor"}
    for r in rooms:
        by_campus.setdefault(str(r.get("campus") or ""), []).append(r["room"])
        f = r.get("floor")
        # rooms.yaml's floor, else the one in the name ("(2nd floor)")
        floor_of[r["room"]] = f if f in std else wc.where(r["room"])["floor"]

    def campus_rooms(camps):
        out = []
        for c in camps:
            key = "141-C/D" if c in ("141-C", "141-D") else c
            out += by_campus.get(key, [])
        return out

    # 10 Dec: a room's name normalised once, not once per entry (73,000
    # calls, 2.5 s of each 3D open)
    normed = {}

    def norm(x):
        if x not in normed:
            normed[x] = wc.normalize(x)
        return normed[x]

    def fit(e):
        names = campus_rooms(e["campuses"])
        if e.get("floor"):
            names = [x for x in names if floor_of.get(x) in (None,
                                                             e["floor"])]
        if not names:
            return None
        want = e.get("room")
        hits = []
        if want:
            n = int(want.split()[-1])
            if want.startswith("Meeting"):
                rx = r"(?:\bMR\s*0?%d\b|meeting (?:room|space)\s*0?%d\b)" % (
                    n, n)
            else:
                rx = r"(?<!meeting )(?<!MR )\broom\s*0?%d(?!\d)" % n
            hits = [x for x in names if re.search(rx, x, re.I)]
        elif e.get("area"):
            a = wc.normalize(e["area"])
            hits = [x for x in names if a and a in norm(x)]
        return hits[0] if len(hits) == 1 else None
    out = {}
    for c in derived["complaints"]:
        room = fit(c)
        if room:
            out.setdefault(room, []).append({
                "ts": c["opened"], "kind": "complaint", "cid": c["cid"],
                "category": c["category"], "text": c["text"],
                "status": c["status"], "resolved": c["resolved"]})
    for m in derived["maintenance"]:
        room = fit(m)
        if room:
            out.setdefault(room, []).append({
                "ts": m["ts"], "kind": m["what"], "cid": m["cid"],
                "category": m["category"], "text": m["text"],
                "status": "done (reported)", "resolved": m["ts"]})
    for v in out.values():
        v.sort(key=lambda e: e["ts"], reverse=True)
    return out


# --------------------------------------------------------------- the demo
DEMO = [
    ("Tech A", "11:02", "140-H Room 21 ka AC cooling nahi kar raha."),
    ("Tech B", "11:05", "140-H first floor ki light change kar di."),
    ("Operator", "11:10", "141-C generator started. Reading 2450.5 hours."),
    ("Operator", "11:12", "Diesel 50 litre add kiya."),
    ("Tech C", "11:20", "RO plant ka pressure low hai."),
    ("Tech A", "13:44", "Room 21 ka AC PCB replace kar diya, cooling normal "
                        "hai."),
    ("Tech D", "13:50", "AC ka PCB replace kar diya, ab working hai."),
    ("Operator", "13:52", "Generator stopped. Reading 2453.2 hours."),
    ("Electrician", "17:30", "Meter 1 KE reading 20629"),
    ("Manager", "17:35", "Noted"),
]


def demo(day=None, out=print):
    """The proof of concept, start to end, on test messages: each message
    understood into JSON, kept in a database of its own
    (whatsapp/demo.sqlite), the records worked out, the replies drafted --
    and the Room 21 AC alert from a test room state, at 11:30 (drafted, a
    dry-run) and at 23:30 (held: quiet hours). Nothing is sent."""
    import json
    day = day or datetime.now().strftime("%Y-%m-%d")
    path = os.path.join("whatsapp", "demo.sqlite")
    if os.path.exists(path):
        os.remove(path)
    con = ws.connect(path)
    lines = ["%s, %s - %s: %s" % (
        datetime.strptime(day, "%Y-%m-%d").strftime("%d/%m/%Y"),
        datetime.strptime(t, "%H:%M").strftime("%I:%M %p").lstrip("0")
        .lower(), who, text) for who, t, text in DEMO]
    msgs = wc.parse_lines(lines, "FM Operations (test)")
    out("1. Each message, understood on this laptop (rules; JSON):")
    for m in msgs:
        u = wc.understand(m)
        keep = {k: u[k] for k in ("kind", "category", "campuses", "floor",
                                  "room", "area", "reading", "meter", "qty",
                                  "unit", "hour_meter", "confidence")
                if u[k] not in (None, [], "")}
        out("   %s  %s\n      %s" % (m["ts"].strftime("%H:%M"), m["text"],
                                     json.dumps(keep)))
    ws.ingest(con, msgs, "demo")
    d = ws.derive(con, now=datetime.strptime(day + " 18:00",
                                             "%Y-%m-%d %H:%M"))
    out("\n2. Records worked out:")
    for c in d["complaints"]:
        out("   %s %s, %s: %s -- %s%s" % (
            c["cid"], ws.place(c), c["category"], c["text"], c["status"],
            (" (%s, %.1f h)" % (c["resolution"], c["hours"]))
            if c["resolved"] else ""))
    for g in d["generator"]:
        out("   generator %s: %s to %s, %s h by the hour meter %s" % (
            g.get("campus"), g.get("start") and g["start"].strftime("%H:%M"),
            g.get("stop") and g["stop"].strftime("%H:%M"),
            g.get("meter_hours") if g.get("meter_hours") is None
            else round(g["meter_hours"], 1), g.get("note") or ""))
    for f in d["fuel"]:
        out("   diesel: %s %s" % (f["qty"], f["unit"]))
    for r in d["readings"]:
        out("   reading: %s %s" % (r["meter"], r["reading"]))
    for r in d["review"]:
        out("   for a person: \"%s\" -- %s" % (r["text"], r["reason"]))
    out("\n3. Replies drafted (nothing is sent):")
    noon = datetime.strptime(day + " 13:55", "%Y-%m-%d %H:%M")
    cfg = dict(wo.DEFAULTS)
    wo.complaint_drafts(con, d, noon, cfg, within_hours=6)
    for g in d["generator"]:
        if g.get("stop"):
            text = wo.render("generator", campus=g.get("campus"),
                             event="Generator stopped",
                             meter=g.get("stop_meter"),
                             runtime=("%.1f hours" % g["meter_hours"])
                             if g.get("meter_hours") is not None else None)
            wo.draft(con, "generator", "gen|%s" % g["stop"], "generator",
                     text, noon, cfg)
    test_room = {"room": "Room 21", "short": "Room 21", "campus": "140-H",
                 "status": "empty", "ac_state": "on",
                 "empty_since": datetime.strptime(day + " 10:45",
                                                  "%Y-%m-%d %H:%M"),
                 "empty_after": 30, "private": False, "read_units": 1,
                 "alerts": True}
    wo.ac_alerts(con, [test_room], datetime.strptime(
        day + " 11:30", "%Y-%m-%d %H:%M"), cfg)
    late = dict(test_room, empty_since=datetime.strptime(
        day + " 22:40", "%Y-%m-%d %H:%M"))
    wo.ac_alerts(con, [late], datetime.strptime(
        day + " 23:30", "%Y-%m-%d %H:%M"), cfg)
    wo.ac_alerts(con, [test_room], datetime.strptime(
        day + " 11:40", "%Y-%m-%d %H:%M"), cfg)       # the same incident
    for r in con.execute("SELECT kind, status, reason, text FROM outbox "
                         "ORDER BY id"):
        out("   [%s] %s -- %s\n      %s" % (r["kind"], r["status"],
                                           r["reason"],
                                           r["text"].replace("\n", "\n      ")))
    dup = con.execute("SELECT count(*) FROM audit WHERE action LIKE "
                      "'drafted%'").fetchone()[0]
    out("   (the same Room 21 incident asked again at 11:40: not drafted "
        "twice -- %d drafts in all)" % dup)
    return d


# ------------------------------------------------------- the dashboard page
def _esc(s):
    return (str("" if s is None else s).replace("&", "&amp;")
            .replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;"))


def page(mode, d, health, campus=None, when=""):
    """The WhatsApp operations page's HTML (laptop only): the register in
    figures, what waits for a person, the complaints not resolved, jobs
    done, the generator, diesel, readings, the outbox and the bot's
    health. campus: only complaints that name it (None: all)."""
    import today_view as tv
    t = tv._t(mode)
    s = d["stats"]

    def title(text, sub=""):
        return ('<div style="display:flex;gap:10px;align-items:baseline;'
                'flex-wrap:wrap;margin:18px 0 8px"><span style="font-size:17px;'
                'font-weight:720;color:%s">%s</span><span style="font-size:'
                '12px;color:%s">%s</span></div>' % (t["t1"], _esc(text),
                                                    t["muted"], _esc(sub)))

    def tile(label, value, sub=""):
        return ('<div style="flex:1 1 140px;min-width:0">%s</div>'
                % tv._card(t, '<div style="font-size:12px;color:%s">%s</div>'
                           '<div style="font-size:24px;font-weight:720">%s'
                           '</div><div style="font-size:11.5px;color:%s">%s'
                           '</div>' % (t["muted"], _esc(label), _esc(value),
                                       t["muted"], _esc(sub))))
    out = ['<div style="font-size:12px;color:%s;margin:2px 0 6px">WhatsApp '
           'operations &middot; %s &middot; this laptop only</div>'
           % (t["muted"], _esc(when)),
           '<div style="font-size:clamp(19px,5vw,24px);font-weight:700;'
           'line-height:1.3;margin:6px 0 6px;color:%s">%s</div>' % (
               t["t1"], _esc("%d complaints recorded from the groups; %d "
                             "resolved as reported" % (s["total"],
                                                       s["resolved"]))),
           '<div style="font-size:14px;color:%s;margin:0 0 10px">%s</div>'
           % (t["t2"], _esc(
               "Newest message kept: %s. Read from the groups' exports; "
               "nothing is sent -- every reply is a draft."
               % (health.get("newest") or "none")))]
    out.append('<div style="display:flex;flex-wrap:wrap;gap:10px">%s</div>'
               % "".join([
                   tile("Open", s["open"], "%d in progress" % s["in_progress"]),
                   tile("Overdue", s["overdue"], "open past 3 days (safety "
                        "1)"),
                   tile("Resolved", s["resolved"], "median %s h" % (
                       round(s["median_hours"]) if s["median_hours"]
                       else "-")),
                   tile("Not closed in the chat", s.get("unclosed", 0),
                        "no matching 'done' in 21 days"),
                   tile("For a person", len(d["review"]), "last 14 days")]))
    if s["by_category"]:
        out.append(title("By trade", "complaints recorded"))
        out.append(tv._card(t, " &middot; ".join(
            "%s <b>%d</b>" % (_esc(k), v) for k, v in
            s["by_category"].items())))
    rows = [c for c in d["complaints"] if c["status"] in ("open",
                                                          "in progress")]
    if campus:
        # the groups say 141-C or 141-D; the dashboard's campus is 141-C/D
        home = {"141-C": "141-C/D", "141-D": "141-C/D"}
        rows = [c for c in rows if not c["campuses"] or campus in
                [home.get(x, x) for x in c["campuses"]]]
    out.append(title("Open complaints", "newest first"))
    if rows:
        out.append(tv._card(t, "".join(
            '<div style="padding:6px 0;border-bottom:1px solid %s;font-size:'
            '13.5px"><b>%s</b> &middot; %s &middot; %s%s<br>%s<div style="'
            'font-size:12px;color:%s">%s &middot; %s</div></div>' % (
                t["line"], _esc(c["cid"]), _esc(ws.place(c) or "?"),
                _esc(c["category"]), " &middot; <b>overdue</b>"
                if c.get("overdue") else "", _esc(c["text"][:220]),
                t["muted"], c["opened"].strftime("%d %b %H:%M"),
                _esc(c["reporter"]))
            for c in sorted(rows, key=lambda c: c["opened"],
                            reverse=True)[:40])))
    else:
        out.append(tv._card(t, "No complaint is open in the messages kept "
                               "(the newest export decides what is known)."))
    gen = [g for g in d["generator"] if g.get("hours") is not None
           or g.get("meter_hours") is not None]
    if d["generator"]:
        out.append(title("Generator", "runs paired from the groups' on/off "
                         "messages"))
        out.append(tv._card(t, "".join(
            '<div style="font-size:13px;padding:3px 0">%s &middot; %s to %s'
            ' &middot; %s%s</div>' % (
                _esc(g.get("campus") or "campus not said"),
                g["start"].strftime("%d %b %H:%M") if g.get("start") else "?",
                g["stop"].strftime("%H:%M") if g.get("stop") else "?",
                ("%.1f h" % (g["meter_hours"] if g.get("meter_hours")
                             is not None else g["hours"]))
                if g in gen else "-",
                (" &middot; " + _esc(g["note"])) if g.get("note") else "")
            for g in d["generator"][-12:])))
    if d["readings"]:
        out.append(title("Meter readings", "from the groups; flagged ones "
                         "wait for a person"))
        out.append(tv._card(t, "".join(
            '<div style="font-size:13px;padding:3px 0">%s &middot; %s &middot;'
            ' <b>%s</b>%s%s</div>' % (
                r["ts"].strftime("%d %b"), _esc(r["meter"]),
                format(int(r["reading"]), ","),
                (" &middot; %s a day since the last" % format(
                    int(round(r["per_day"])), ",")) if r["per_day"] else "",
                (" &middot; <b>%s</b>" % _esc(r["flag"])) if r["flag"]
                else "") for r in d["readings"][-12:])))
    out.append(title("The bot's health"))
    out.append(tv._card(t, "<br>".join(_esc(x) for x in (
        "Connector: none yet -- the groups' exports are read; nothing is "
        "sent (mode: %s%s)" % (health.get("mode"), ", paused" if
                               health.get("paused") else ""),
        "Groups read: %s" % ", ".join(health.get("groups") or []),
        "Local model: %s" % health.get("model"),
        "Outbox: %s" % (health.get("outbox") or "empty")))))
    return "".join(out)


# ---------------------------------------------------------- the local model
def free_gb():
    """Memory free for a new program now (Windows), in GB."""
    class MS(ctypes.Structure):
        _fields_ = [("len", ctypes.c_ulong), ("load", ctypes.c_ulong),
                    ("total", ctypes.c_ulonglong),
                    ("avail", ctypes.c_ulonglong),
                    ("tpf", ctypes.c_ulonglong), ("apf", ctypes.c_ulonglong),
                    ("tv", ctypes.c_ulonglong), ("av", ctypes.c_ulonglong),
                    ("ext", ctypes.c_ulonglong)]
    s = MS()
    s.len = ctypes.sizeof(MS)
    try:
        ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(s))
        return s.avail / 1024.0 ** 3
    except (AttributeError, OSError):
        return None


MODEL_GB = {"qwen2.5:7b": 6.0, "qwen2.5:3b": 3.0, "qwen2.5:1.5b": 2.0}


def llm_test(n=5, out=print):
    """The local model on n messages the rules were unsure of -- only when
    the laptop has the memory for it, so the camera loop never waits."""
    import time
    if not wc.llm_available():
        out("The local model (%s) is not answering in Ollama." % wc.MODEL)
        return None
    need = MODEL_GB.get(wc.MODEL, 6.0)
    free = free_gb()
    if free is not None and free < need:
        out("Not run: %.1f GB free, %s needs about %.0f GB -- it would push "
            "the camera loop out of memory. Run it at night, or use a "
            "smaller model." % (free, wc.MODEL, need))
        return None
    con = ws.connect()
    rows = con.execute("SELECT * FROM messages WHERE confidence >= 0.3 AND "
                       "confidence < 0.6 AND kind != 'general' ORDER BY ts "
                       "DESC LIMIT ?", (int(n),)).fetchall()
    res = []
    for r in rows:
        m = {"text": r["text"]}
        t = time.time()
        got = wc.llm_understand(m)
        res.append((r["kind"], got.get("kind"), time.time() - t, r["text"]))
        out("rules %-12s model %-12s %4.0f s  %s" % (
            r["kind"], got.get("kind"), res[-1][2], r["text"][:70]))
    return res


def status(out=print):
    cfg = load_config()
    out("mode: %s%s" % (cfg.get("mode"), " (PAUSED)" if wo.paused(cfg)
                        else ""))
    out("connector: none -- chat exports only; nothing is sent")
    out("groups authorised: %s" % ", ".join(cfg.get("groups") or []))
    if os.path.exists(ws.DB):
        con = ws.connect()
        n = con.execute("SELECT count(*), max(ts) FROM messages").fetchone()
        out("messages kept: %d, newest %s" % (n[0], n[1]))
        out("outbox: %s" % dict(con.execute(
            "SELECT status, count(*) FROM outbox GROUP BY status").fetchall()))
    out("local model %s: %s; %.1f GB free" % (
        wc.MODEL, "answering" if wc.llm_available() else "not answering",
        free_gb() or 0))


def main(argv=None):
    args = sys.argv[1:] if argv is None else argv
    os.chdir(HERE)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    cmd = args[0] if args else "status"
    if cmd == "demo":
        demo()
    elif cmd == "ingest":
        added = ingest([a for a in args[1:] if not a.startswith("--")]
                       or None, llm="--llm" in args)
        print("added:", added)
    elif cmd == "ingest-web":
        print("added:", ingest_web(args[1]))
    elif cmd == "report":
        cfg = load_config()
        d = ws.derive(ws.connect())
        path = os.path.join(REPORTS, "FM_register_%s.xlsx"
                            % datetime.now().strftime("%Y-%m-%d"))
        print(report(d, path, cfg.get("groups")))
    elif cmd == "ac-alerts":
        cfg = load_config()
        rooms, age = live_rooms()
        if age is None or age > 15:
            print("The cameras have not reported for %s min: no alert is "
                  "drafted on an old picture." % (
                      "?" if age is None else round(age)))
            return 1
        for r in wo.ac_alerts(ws.connect(), rooms, datetime.now(), cfg):
            print(r)
    elif cmd == "llm-test":
        llm_test(int(args[1]) if len(args) > 1 else 5)
    elif cmd in ("pause", "resume"):
        os.makedirs("whatsapp", exist_ok=True)
        if cmd == "pause":
            open(wo.PAUSE_FILE, "w").close()
        elif os.path.exists(wo.PAUSE_FILE):
            os.remove(wo.PAUSE_FILE)
        status()
    else:
        status()
    return 0


if __name__ == "__main__":
    sys.exit(main())
