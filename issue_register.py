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
"""
import datetime as _dt
import json
import os
import tempfile

PATH = os.path.join("issues", "register.json")
STATUSES = ("open", "reviewed", "assigned", "resolved", "dismissed")
KEEP_DAYS = 120          # days of sightings kept per issue
LOG_KEEP = 200           # log lines kept per issue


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


def observe(reg, issues, day):
    """Record today's issues. Returns True when the register changed (the
    caller saves only then). A resolved issue seen on a later day than it
    was resolved opens again."""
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
    for i in issues:
        key = i["key"]
        e = book.get(key)
        room = (i.get("where") or {}).get("room")
        if e is None:
            book[key] = {"title": i["title"], "kind": i["kind"],
                         "category": i["category"],
                         "severity": i["severity"], "room": room,
                         "first_seen": day, "last_seen": day, "days": [day],
                         "status": "open", "status_day": day,
                         "assignee": "", "note": "", "reopened": False,
                         "log": []}
            changed = True
            continue
        for k, v in (("title", i["title"]), ("severity", i["severity"]),
                     ("room", room)):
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
        if e.get("status") == "resolved" and day > (e.get("status_day") or ""):
            e["log"].append({"at": day, "by": "system", "from": "resolved",
                             "to": "open", "note": "seen again",
                             "assignee": ""})
            e["status"], e["status_day"], e["reopened"] = "open", day, True
            changed = True
    return changed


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
    e.setdefault("log", []).append({
        "at": at, "by": str(by or "").strip()[:80] or "management",
        "from": e.get("status", "open"), "to": status, "note": note,
        "assignee": assignee})
    e["log"] = e["log"][-LOG_KEEP:]
    e["status"], e["status_day"] = status, at[:10]
    if status == "assigned":
        e["assignee"] = assignee
    elif status in ("open", "dismissed"):
        e["assignee"] = ""          # reviewed / resolved keep who had it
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
            "log": list(e.get("log", []))}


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
