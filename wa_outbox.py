"""WhatsApp operations, part 3: the outbox (3 Dec 2026).

What the bot would say in a group -- an AC seen cooling an empty room, a
complaint received, a job reported done, a generator stopped -- is drafted
here from the templates Shamroze set out, and kept in the outbox with why
it was or was not let through. Nothing is sent from here: there is no
WhatsApp connector yet (its choice is his, and every way to send from his
own account is unofficial -- docs/whatsapp_ops.md). Until one is set up and
the mode is changed, every draft stays a draft ("dry-run").

The rules a draft passes, in order:
  * the bot is not paused (whatsapp/PAUSED, or `paused: true`);
  * the same incident is never drafted twice (a dedupe key: the AC alert's
    is its room and the moment it went empty);
  * quiet hours hold all but an emergency;
  * a group gets at most `rate_per_hour` drafts an hour;
  * only the kinds in `auto_kinds` may ever go out by themselves; the rest
    wait for approval (complaint replies, resolutions, anything with money).
No template names a camera: the groups are staff, and how a room is known
to be empty is not theirs to read in an alert (the presence work is
confidential -- the AC wording is the one Shamroze wrote).
"""
import os
from datetime import datetime, timedelta

import wa_store as ws

TEMPLATES = {
    "ac_waste": (
        "⚠️ DIGITAL WORKPLACE ALERT\n\n"
        "Campus: {campus}\nLocation: {room}\n"
        "Issue: AC observed running while room appears empty\n"
        "Observation: {observed}\nStatus: Requires verification\n\n"
        "Please check and switch off the AC if the room is not in use."),
    "complaint_new": (
        "\U0001f527 NEW MAINTENANCE COMPLAINT\n\n"
        "Location: {place}\nCategory: {category}\nIssue: {issue}\n"
        "Reported by: {reporter}\nComplaint ID: {cid}\nStatus: Open"),
    "complaint_resolved": (
        "✅ COMPLAINT RESOLVED\n\n"
        "Location: {place}\nWork: {work}\nResolution: as reported\n"
        "Technician: {by}\nComplaint ID: {cid}"),
    "generator": (
        "⚡ GENERATOR UPDATE\n\n"
        "Location: {campus}\nEvent: {event}\nHour-meter: {meter}\n"
        "Runtime: {runtime}\nRecord: Saved successfully"),
}
DEFAULTS = {"mode": "dry-run", "paused": False,
            "quiet_hours": ["22:00", "08:00"], "rate_per_hour": 6,
            "auto_kinds": ["ac_waste"], "roles": {},
            "ac_alert": {"min_empty_minutes": 30}}
PAUSE_FILE = os.path.join("whatsapp", "PAUSED")


def render(kind, **fields):
    """A template filled from fields that were given; a field nobody gave
    reads "not stated", never a guess."""
    class Safe(dict):
        def __missing__(self, key):
            return "not stated"
    clean = {k: ("not stated" if v is None or v == "" else v)
             for k, v in fields.items()}
    return TEMPLATES[kind].format_map(Safe(clean))


def _quiet(now, window):
    try:
        a, b = [datetime.strptime(x, "%H:%M").time() for x in window]
    except (TypeError, ValueError):
        return False
    t = now.time()
    return (a <= t or t < b) if a > b else (a <= t < b)


def paused(cfg):
    return bool(cfg.get("paused")) or os.path.exists(PAUSE_FILE)


def draft(con, kind, dedupe, role, text, now, cfg, emergency=False):
    """Put one message in the outbox, or say why not. Returns (status,
    reason). Status: 'duplicate' (not kept), 'paused', 'held',
    'awaiting approval' or 'draft (dry-run)'; a connector would send only
    a 'ready' one, which this module never makes while mode is dry-run."""
    cfg = dict(DEFAULTS, **(cfg or {}))
    old = con.execute("SELECT id, status FROM outbox WHERE dedupe = ?",
                      (dedupe,)).fetchone()
    # held (quiet hours, the rate) or paused: looked at again, so an
    # incident still going on at 08:00 is said then, once
    if old is not None and old["status"] not in ("held", "paused"):
        return "duplicate", "already drafted for this incident"
    if paused(cfg):
        status, reason = "paused", "the bot is paused"
    elif _quiet(now, cfg.get("quiet_hours")) and not emergency:
        status, reason = "held", "quiet hours"
    elif con.execute(
            "SELECT count(*) FROM outbox WHERE role = ? AND created >= ? AND "
            "status NOT IN ('duplicate')", (role, (now - timedelta(hours=1))
                                           .strftime("%Y-%m-%d %H:%M:%S"))
            ).fetchone()[0] >= int(cfg.get("rate_per_hour", 6)):
        status, reason = "held", "rate limit: %s an hour to this group" % (
            cfg.get("rate_per_hour"))
    elif kind not in (cfg.get("auto_kinds") or []):
        status, reason = "awaiting approval", "this kind is never sent by " \
            "itself"
    elif cfg.get("mode") != "live":
        status, reason = "draft (dry-run)", "dry-run: no connector, nothing " \
            "is sent"
    else:
        status, reason = "ready", "approved kind, live mode"
    if old is not None:
        if status == old["status"]:
            return status, reason            # still held: nothing new
        con.execute("UPDATE outbox SET status = ?, reason = ?, created = ?, "
                    "text = ? WHERE id = ?", (status, reason, now.strftime(
                        "%Y-%m-%d %H:%M:%S"), text, old["id"]))
    else:
        con.execute("INSERT INTO outbox (kind, dedupe, role, text, created, "
                    "status, reason) VALUES (?, ?, ?, ?, ?, ?, ?)",
                    (kind, dedupe, role, text, now.strftime(
                        "%Y-%m-%d %H:%M:%S"), status, reason))
    ws.audit(con, "outbox", "drafted %s" % kind, "%s -> %s (%s)" % (
        dedupe, status, reason))
    con.commit()
    return status, reason


def ac_candidates(rooms, now, hours=None, min_empty=30):
    """Rooms whose AC a camera sees running while they have been empty past
    their wait (schedule.wait_before_reporting, as the e-mail alerts use).
    rooms: [{room, short, campus, status, ac_state, empty_since (datetime,
    naive local), empty_after, private, read_units, alerts}]. A room whose
    unit no camera reads, in its private hours, or with alerts off is
    never one."""
    import schedule
    from datetime import timezone
    # the schedule reads the working day in Karachi; the outbox's clock is
    # Karachi's, without a zone
    aware = now if now.tzinfo else now.replace(
        tzinfo=timezone(timedelta(hours=5)))
    out = []
    for r in rooms:
        if r.get("status") != "empty" or r.get("ac_state") != "on":
            continue
        if not r.get("read_units") or r.get("private") or \
                r.get("alerts") is False or r.get("empty_since") is None:
            continue
        wait = schedule.wait_before_reporting(
            r.get("empty_after") or min_empty, aware, hours)
        empty = (now - r["empty_since"]).total_seconds() / 60.0
        if wait is not None and empty >= max(wait, min_empty):
            out.append(dict(r, empty_min=empty))
    return out


def ac_alerts(con, rooms, now, cfg, hours=None, role="fm_ops"):
    """Draft the AC alert for every room due one. Returns [(room,
    status, reason)]."""
    cfg = dict(DEFAULTS, **(cfg or {}))
    least = int((cfg.get("ac_alert") or {}).get("min_empty_minutes", 30))
    done = []
    for r in ac_candidates(rooms, now, hours, least):
        text = render("ac_waste", campus=r.get("campus"),
                      room=r.get("short") or r["room"],
                      observed="%s (empty since %s)" % (
                          now.strftime("%d %b %Y, %H:%M"),
                          r["empty_since"].strftime("%H:%M")))
        key = "ac_waste|%s|%s" % (r["room"], r["empty_since"].strftime(
            "%Y-%m-%d %H:%M"))
        done.append((r["room"],) + draft(con, "ac_waste", key, role, text,
                                         now, cfg))
    return done


def complaint_drafts(con, derived, now, cfg, within_hours=24,
                     role="fm_ops"):
    """The replies the bot would post for complaints recorded, and jobs
    reported done, in the last `within_hours`: always awaiting approval."""
    out = []
    since = now - timedelta(hours=within_hours)
    for c in derived["complaints"]:
        if c["opened"] >= since:
            text = render("complaint_new", place=ws.place(c),
                          category=c["category"], issue=c["text"][:160],
                          reporter=c["reporter"], cid=c["cid"])
            out.append(draft(con, "complaint_new", "new|" + c["cid"], role,
                             text, now, cfg))
        if c["status"] == "resolved" and c["resolved"] >= since:
            text = render("complaint_resolved", place=ws.place(c),
                          work=(c["resolution"] or "")[:160],
                          by=c["resolved_by"], cid=c["cid"])
            out.append(draft(con, "complaint_resolved", "done|" + c["cid"],
                             role, text, now, cfg))
    return out
