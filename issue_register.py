"""The issue register: each AI Facility Manager issue's history and status.

3 Dec 2026 (the master prompt's Phase 1: "show history rather than repeating
an issue daily" and "management can mark an insight reviewed, assigned,
resolved or dismissed"). One JSON file on the office laptop,
issues/register.json (git-ignored: the office's working state, not code):

  {"version": 1, "issues": {key: {
      "title", "kind", "category", "severity", "room",
      "first_seen", "last_seen", "days": ["YYYY-MM-DD", ...],
      "status", "status_day", "assignee", "note", "reopened",
      "log": [{"at", "by", "from", "to", "note", "assignee"}]}}}

The key is facility_manager's issue key, stable across days ("ac_waste_
recurring|140-H Creative Room"), so an issue seen again is the same issue
with one more day, not a new one. Every status change is a line in its log
(the audit trail): when, by whom (as typed -- there is no named sign-in),
from what to what, and the note. A resolved issue seen again on a later day
opens again, and says so; a dismissed one stays dismissed (management chose
to set it aside) but keeps counting its days.

The dashboard's database role reads only, so the hosted page cannot keep
statuses: it shows the issues without them and says where they are kept.

3 Dec night (the master prompt's Phase 4, the Facility Action Centre): an
issue goes Detection -> Recommendation (open) -> Approval -> Work order ->
Assignment (assigned: a WO number and a due date by its severity) ->
Resolution -> Verification. Its approval level follows what it is:
Critical (a critical issue), High-cost (Rs 5,000+ a month at stake),
Operational (high or medium), Informational (low). Critical and High-cost
need "approved" before a work order. Verification is the data's: a
resolved issue the rules have not found again on 3 days the page was
opened since is verified by the system; found again, it reopens. Odoo is
not connected: odoo_rows() is the file an administrator could import --
no ticket is ever created or claimed.
"""
import csv
import datetime as _dt
import json
import os
import tempfile

PATH = os.path.join("issues", "register.json")
STATUSES = ("open", "reviewed", "approved", "assigned", "resolved",
            "verified", "dismissed")
KEEP_DAYS = 120          # days of sightings kept per issue
LOG_KEEP = 200           # log lines kept per issue
SLA_DAYS = {"critical": 1, "high": 2, "medium": 5, "low": 14}
HIGH_COST_RS = 5000      # rupees a month at stake: High-cost approval
VERIFY_DAYS = 3          # checked days without the issue, after resolving
LEVELS = ("Critical", "High-cost", "Operational", "Informational")


def level(e):
    """The approval level of an issue (a register entry or an issue)."""
    sev = e.get("severity")
    if sev == "critical":
        return "Critical"
    if (e.get("rs_month") or 0) >= HIGH_COST_RS:
        return "High-cost"
    if sev in ("high", "medium"):
        return "Operational"
    return "Informational"


def empty():
    return {"version": 1, "issues": {}}


def load(path=PATH):
    """The register, or an empty one (no file yet, or a damaged file: a
    damaged file is kept aside as .bad, never silently overwritten)."""
    try:
        with open(path, encoding="utf-8") as fh:
            reg = json.load(fh)
        if not isinstance(reg, dict) or not isinstance(reg.get("issues"),
                                                         dict):
            raise ValueError("not a register")
        return reg
    except OSError:
        return empty()
    except ValueError:
        try:
            os.replace(path, path + ".bad")
        except OSError:
            pass
        return empty()


def save(reg, path=PATH):
    """Written whole to a temporary file beside it, then swapped in: a page
    stopped half-way never leaves half a register."""
    folder = os.path.dirname(path) or "."
    os.makedirs(folder, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=".register_", suffix=".json",
                               dir=folder)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            json.dump(reg, fh, indent=1, sort_keys=True, ensure_ascii=False)
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp):
            os.remove(tmp)


def _day(d):
    return d if isinstance(d, str) else d.strftime("%Y-%m-%d")


def _minus(day, n):
    d = _dt.date.fromisoformat(day) - _dt.timedelta(days=n)
    return d.isoformat()


def observe(reg, issues, day, campus=None):
    """Record today's issues. Returns True when the register changed (the
    caller saves only then). A resolved issue seen on a later day than it
    was resolved opens again. campus: whose page was opened -- the register
    is both campuses', and a day only 140-H's was looked at says nothing of
    141's issues (22 Dec)."""
    day = _day(day)
    changed = False
    book = reg.setdefault("issues", {})
    # the days the page was opened at all: "on 3 of the last 4 days checked"
    # never counts a day nobody looked as a day the issue was absent
    looked = reg.setdefault("looked", [])
    if day not in looked:
        looked.append(day)
        reg["looked"] = sorted(looked)[-KEEP_DAYS:]
        changed = True
    if campus:
        mine = reg.setdefault("looked_at", {}).setdefault(campus, [])
        if day not in mine:
            mine.append(day)
            reg["looked_at"][campus] = sorted(mine)[-KEEP_DAYS:]
            changed = True
    for i in issues:
        key = i["key"]
        e = book.get(key)
        room = (i.get("where") or {}).get("room")
        if e is None:
            book[key] = {"title": i["title"], "kind": i["kind"],
                         "category": i["category"],
                         "severity": i["severity"], "room": room,
                         "rs_month": i.get("rs_month"),
                         "action": i.get("action"), "owner": i.get("owner"),
                         "first_seen": day, "last_seen": day, "days": [day],
                         "status": "open", "status_day": day,
                         "assignee": "", "note": "", "reopened": False,
                         "log": []}
            changed = True
            continue
        for k, v in (("title", i["title"]), ("severity", i["severity"]),
                     ("room", room), ("rs_month", i.get("rs_month")),
                     ("action", i.get("action")), ("owner", i.get("owner"))):
            if e.get(k) != v:
                e[k] = v
                changed = True
        if day not in e.setdefault("days", []):
            e["days"].append(day)
            e["days"] = sorted(e["days"])[-KEEP_DAYS:]
            changed = True
        if (e.get("last_seen") or "") < day:
            e["last_seen"] = day
            changed = True
        if e.get("status") in ("resolved", "verified") and \
                day > (e.get("status_day") or ""):
            e["log"].append({"at": day, "by": "system",
                             "from": e["status"], "to": "open",
                             "note": "seen again", "assignee": ""})
            e["status"], e["status_day"], e["reopened"] = "open", day, True
            changed = True
    return changed


def _looked(reg, e, campus_of):
    """The days an issue's own campus was looked at; any look, for one that
    is of no campus (the night's jobs) or before looks were kept apart."""
    c = campus_of(e.get("room")) if campus_of and e.get("room") else None
    return reg.get("looked_at", {}).get(c, []) if c else reg.get("looked", [])


def verify(reg, day, campus_of=None):
    """The data's check of a resolved issue: not found again on
    VERIFY_DAYS days the page was opened since it was resolved -> verified
    (by the system, logged). Returns the keys moved now. And one nobody
    took up (open, reviewed) that is not found on as many days any more is
    over by itself -> resolved (22 Dec: 27 of the 58 "open now" were such, a
    recorder back for a fortnight among them); found again, it opens again."""
    day = _day(day)
    done = []
    for key, e in reg.get("issues", {}).items():
        looked = _looked(reg, e, campus_of)
        if e.get("status", "open") in ("open", "reviewed"):
            since = max(e.get("last_seen") or "", e.get("status_day") or "")
            after = [d for d in looked if d > since]
            if since and len(after) >= VERIFY_DAYS:
                e.setdefault("log", []).append({
                    "at": day, "by": "system", "from": e.get("status", "open"),
                    "to": "resolved", "assignee": e.get("assignee", ""),
                    "note": "not found any more on %d checked days" % len(
                        after)})
                e["status"], e["status_day"] = "resolved", day
                done.append(key)
            continue
        if e.get("status") != "resolved":
            continue
        since = e.get("status_day") or ""
        after = [d for d in looked if d > since]
        seen = [d for d in e.get("days", []) if d > since]
        if len(after) >= VERIFY_DAYS and not seen:
            e.setdefault("log", []).append({
                "at": day, "by": "system", "from": "resolved",
                "to": "verified", "assignee": e.get("assignee", ""),
                "note": "not found again on %d checked days since" % len(
                    after)})
            e["status"], e["status_day"] = "verified", day
            done.append(key)
    return done


def overdue(e, day):
    """A work order past its due date, still not resolved."""
    return bool(e.get("due")) and e.get("status") == "assigned" and \
        _day(day) > e["due"]


def odoo_rows(reg):
    """The open work orders in Odoo's maintenance-request fields (name,
    description, request_date, schedule_date, maintenance_type, priority,
    and the register's own keys) -- for an administrator to import while
    Odoo is not connected. Nothing is sent anywhere."""
    prio = {"critical": "3", "high": "2", "medium": "1", "low": "0"}
    out = []
    for key, e in sorted(reg.get("issues", {}).items()):
        if e.get("status") != "assigned" or not e.get("wo"):
            continue
        out.append({"name": "%s %s" % (e["wo"], e.get("title", "")),
                    "description": "%s\nAction: %s\nRoom: %s\nIssue key: %s"
                    % (e.get("note", ""), e.get("action") or "",
                       e.get("room") or "", key),
                    "request_date": e.get("assigned_day") or e.get(
                        "status_day"),
                    "schedule_date": e.get("due"),
                    "maintenance_type": "corrective",
                    "priority": prio.get(e.get("severity"), "0"),
                    "x_work_order": e["wo"], "x_assignee": e.get("assignee"),
                    "x_approval_level": level(e)})
    return out


def write_odoo_csv(reg, path):
    rows = odoo_rows(reg)
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=["name", "description",
                                           "request_date", "schedule_date",
                                           "maintenance_type", "priority",
                                           "x_work_order", "x_assignee",
                                           "x_approval_level"])
        w.writeheader()
        w.writerows(rows)
    return len(rows)


def set_status(reg, key, status, note="", assignee="", by="", at=None):
    """Management's decision on an issue, logged. Raises KeyError for an
    issue the register does not hold and ValueError for a status it does
    not know. at: 'YYYY-MM-DD HH:MM' (now when None)."""
    if status not in STATUSES:
        raise ValueError("unknown status %r" % status)
    e = reg["issues"][key]
    at = at or _dt.datetime.now().strftime("%Y-%m-%d %H:%M")
    note = str(note or "").strip()[:500]
    assignee = str(assignee or "").strip()[:80]
    if status == "assigned" and level(e) in ("Critical", "High-cost") and \
            not e.get("approved"):
        raise ValueError("a %s issue needs approval before a work order"
                         % level(e))
    if status == "assigned" and not assignee:
        raise ValueError("a work order needs somebody to assign it to")
    if status == "verified" and e.get("status") != "resolved":
        raise ValueError("only a resolved issue can be verified")
    e.setdefault("log", []).append({
        "at": at, "by": str(by or "").strip()[:80] or "management",
        "from": e.get("status", "open"), "to": status, "note": note,
        "assignee": assignee})
    e["log"] = e["log"][-LOG_KEEP:]
    e["status"], e["status_day"] = status, at[:10]
    if status == "approved":
        e["approved"] = at
    if status == "assigned":
        e["assignee"] = assignee
        if not e.get("wo"):
            n = sum(1 for x in reg["issues"].values() if x.get("wo")) + 1
            e["wo"] = "WO-%05d" % n
        e["assigned_day"] = at[:10]
        e["due"] = (_dt.date.fromisoformat(at[:10]) + _dt.timedelta(
            days=SLA_DAYS.get(e.get("severity"), 5))).isoformat()
    elif status in ("open", "dismissed"):
        e["assignee"] = ""          # reviewed / resolved keep who had it
        if status == "open":
            e.pop("approved", None)  # back to the start: approve again
    e["note"] = note
    if status != "open":
        e["reopened"] = False
    return e


def view(reg, key, day):
    """What the page shows of an issue's history: {first_seen, today,
    seen_7 (days it was seen of the last seven), looked_7 (days the page was
    opened of the last seven), days_total, status, status_day, assignee,
    note, reopened, log} -- None when the register does not hold it."""
    e = (reg or {}).get("issues", {}).get(key)
    if not e:
        return None
    day = _day(day)
    week = {_minus(day, n) for n in range(7)}
    return {"first_seen": e.get("first_seen"), "today": day,
            "seen_7": sum(1 for d in e.get("days", []) if d in week),
            "looked_7": sum(1 for d in reg.get("looked", []) if d in week),
            "days_total": len(e.get("days", [])),
            "status": e.get("status", "open"),
            "status_day": e.get("status_day"),
            "assignee": e.get("assignee", ""), "note": e.get("note", ""),
            "reopened": bool(e.get("reopened")),
            "level": level(e), "approved": bool(e.get("approved")),
            "wo": e.get("wo"), "due": e.get("due"),
            "overdue": overdue(e, day),
            "log": list(e.get("log", []))}


def action_centre(reg, day):
    """The Facility Action Centre's board: each stage's count and the work
    orders open, oldest due first."""
    day = _day(day)
    book = (reg or {}).get("issues", {})
    stage = {s: 0 for s in STATUSES}
    for e in book.values():
        stage[e.get("status", "open")] = stage.get(e.get("status", "open"),
                                                   0) + 1
    wos = [dict(e, key=k, level=level(e), overdue=overdue(e, day))
           for k, e in book.items() if e.get("status") == "assigned"]
    wos.sort(key=lambda e: (e.get("due") or "9999", e.get("wo") or ""))
    return {"stages": stage, "work_orders": wos,
            "overdue": sum(1 for e in wos if e["overdue"]),
            "awaiting_approval": sum(
                1 for e in book.values() if e.get("status") in (
                    "open", "reviewed") and level(e) in (
                        "Critical", "High-cost") and not e.get("approved"))}


def compare(reg, keys_today, day):
    """Since yesterday, from the register: {new, gone, still} -- issues
    first seen today; issues seen yesterday and not today; issues today
    already seen before. None for a register with no day before today."""
    day = _day(day)
    yday = _minus(day, 1)
    book = (reg or {}).get("issues", {})
    if not any(d < day for d in (reg or {}).get("looked", [])):
        return None
    keys_today = set(keys_today)
    new = sum(1 for k in keys_today
              if (book.get(k) or {}).get("first_seen") == day)
    still = len(keys_today) - new
    gone = sum(1 for k, e in book.items() if k not in keys_today
               and yday in e.get("days", []))
    return {"new": new, "gone": gone, "still": still}
