"""WhatsApp operations, part 2: the local record (3 Dec 2026).

One SQLite file on the office laptop, whatsapp/ops.sqlite (git-ignored: the
groups' messages carry people's names). It keeps the messages as they came
(the evidence), what each was understood to be, the complaint numbers given
(DW-00001 ...), the decisions a person took on the review queue, the
outbox's drafts and an audit trail. Everything else -- the complaint
register, resolutions, maintenance done, materials, the generator's starts
and stops, diesel, meter readings, what needs review -- is worked out from
those messages each time (derive), so a better rule improves the past too.

A new export of a group repeats its whole history: only what came after
the last message kept is taken, and the minutes where the two overlap are
matched by their words (an Android and an iPhone export of one group put
the same message a minute apart).

Rules that are never bent here:
  * a resolution closes a complaint only when exactly one open complaint
    fits it (place, trade, words); two that fit, or none, go to a person;
  * a reading is never accepted silently when it goes backwards or jumps
    far from the meter's own pace: it is flagged for verification;
  * nothing is filled in that the message did not say.
"""
import json
import os
import re
import sqlite3
from datetime import datetime, timedelta

import wa_chat as wc

DB = os.path.join("whatsapp", "ops.sqlite")
MATCH_DAYS = 21          # a resolution looks back this far for its complaint
REVIEW_DAYS = 14         # older unclear messages are counted, not queued
SLA_DAYS = {"Safety": 1, "default": 3}
OVERLAP = timedelta(minutes=10)
SAME_MSG = timedelta(minutes=3)
STOP = set("the and for are with this that sir bhai plz please kindly ki ka "
           "ke ko hai hain hy ha me main mai mein se par pe or aur ye yeh "
           "wo woh jo bhi kar kr karo kro diya dia deya hoa hua ho done work "
           "issue problem need room floor".split())

SCHEMA = """
CREATE TABLE IF NOT EXISTS messages (
  id TEXT PRIMARY KEY, grp TEXT, ts TEXT, sender TEXT, text TEXT,
  norm TEXT, media INTEGER, files TEXT, edited INTEGER, deleted INTEGER,
  source TEXT, kind TEXT, category TEXT, campuses TEXT, floor TEXT,
  room TEXT, area TEXT, reading REAL, meter TEXT, qty REAL, unit TEXT,
  hour_meter REAL, confidence REAL, how TEXT);
CREATE INDEX IF NOT EXISTS messages_grp_ts ON messages (grp, ts);
CREATE TABLE IF NOT EXISTS complaint_ids (msg_id TEXT PRIMARY KEY,
  cid TEXT UNIQUE);
CREATE TABLE IF NOT EXISTS decisions (msg_id TEXT PRIMARY KEY,
  decision TEXT, target TEXT, by TEXT, at TEXT, note TEXT);
CREATE TABLE IF NOT EXISTS outbox (id INTEGER PRIMARY KEY AUTOINCREMENT,
  kind TEXT, dedupe TEXT UNIQUE, role TEXT, text TEXT, created TEXT,
  status TEXT, reason TEXT);
CREATE TABLE IF NOT EXISTS audit (id INTEGER PRIMARY KEY AUTOINCREMENT,
  at TEXT, actor TEXT, action TEXT, detail TEXT);
"""
COLS = ("id", "grp", "ts", "sender", "text", "norm", "media", "files",
        "edited", "deleted", "source", "kind", "category", "campuses",
        "floor", "room", "area", "reading", "meter", "qty", "unit",
        "hour_meter", "confidence", "how")


def connect(path=DB):
    folder = os.path.dirname(path)
    if folder:
        os.makedirs(folder, exist_ok=True)
    con = sqlite3.connect(path)
    con.row_factory = sqlite3.Row
    con.executescript(SCHEMA)
    return con


def audit(con, actor, action, detail=""):
    con.execute("INSERT INTO audit (at, actor, action, detail) VALUES "
                "(?, ?, ?, ?)", (datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                                 actor, action, str(detail)[:2000]))


def _seen(con, group, msg, norm):
    lo = (msg["ts"] - SAME_MSG).isoformat(sep=" ")
    hi = (msg["ts"] + SAME_MSG).isoformat(sep=" ")
    if norm:
        q = con.execute("SELECT 1 FROM messages WHERE grp = ? AND ts BETWEEN "
                        "? AND ? AND norm = ? LIMIT 1", (group, lo, hi, norm))
    else:
        q = con.execute("SELECT 1 FROM messages WHERE grp = ? AND ts BETWEEN "
                        "? AND ? AND norm = '' AND media = 1 LIMIT 1",
                        (group, lo, hi))
    return q.fetchone() is not None


def ingest(con, msgs, source, me=None, groups=None, llm=None):
    """Keep an export's new messages and what they are. groups: the
    authorised groups (None: all given -- the caller chooses the files);
    me: the name to give "You" (an iPhone export's own messages); llm: a
    function msg -> grounded dict (wa_chat.llm_understand) asked only where
    the rules are unsure. Returns {group: messages added}."""
    added = {}
    by_group = {}
    for m in msgs:
        if groups is not None and m["group"] not in groups:
            continue
        by_group.setdefault(m["group"], []).append(m)
    for group, ms in by_group.items():
        last = con.execute("SELECT max(ts) FROM messages WHERE grp = ?",
                           (group,)).fetchone()[0]
        last = datetime.fromisoformat(last) if last else None
        n = 0
        # several photos in one minute from one person are several
        # messages: each its own id, by its place in the export
        seen_here = {}
        for m in ms:
            if last is not None and m["ts"] < last - OVERLAP:
                continue                     # an export repeats its history
            norm = wc.normalize(m["text"])
            if last is not None and m["ts"] <= last + OVERLAP and \
                    _seen(con, group, m, norm):
                continue
            if m.get("sender") == "You" and me:
                m = dict(m, sender=me)
            u = wc.understand(m)
            if llm is not None and u["kind"] != "general" and \
                    0.3 <= u["confidence"] < 0.6:
                got = llm(m)
                if got:
                    u.update(got)
                    u["how"] = "rules + local model"
            base = (m["ts"], m.get("sender"), m["text"])
            k = seen_here.get(base, 0)
            seen_here[base] = k + 1
            mid = wc.message_id(dict(m, text="%s|%s|%d" % (
                m["text"], m.get("sender"), k))) + m["ts"].strftime("%H%M%S")
            row = {"id": mid, "grp": group,
                   "ts": m["ts"].isoformat(sep=" "), "sender": m["sender"],
                   "text": m["text"], "norm": norm, "media": int(m["media"]),
                   "files": json.dumps(m.get("files") or []),
                   "edited": int(m.get("edited", False)),
                   "deleted": int(m.get("deleted", False)), "source": source,
                   "kind": u["kind"], "category": u["category"],
                   "campuses": ",".join(u["campuses"]), "floor": u["floor"],
                   "room": u["room"], "area": u["area"],
                   "reading": u["reading"], "meter": u["meter"],
                   "qty": u["qty"], "unit": u["unit"],
                   "hour_meter": u["hour_meter"],
                   "confidence": u["confidence"], "how": u["how"]}
            con.execute("INSERT OR IGNORE INTO messages (%s) VALUES (%s)" % (
                ",".join(COLS), ",".join("?" * len(COLS))),
                [row[c] for c in COLS])
            n += 1
        added[group] = n
    audit(con, "ingest", "export read", json.dumps(
        {"source": os.path.basename(source), "added": added}))
    con.commit()
    return added


# ------------------------------------------------------------ derivation
def _msgs(con):
    out = []
    for r in con.execute("SELECT * FROM messages ORDER BY ts, id"):
        d = dict(r)
        d["ts"] = datetime.fromisoformat(d["ts"])
        d["campuses"] = [c for c in (d["campuses"] or "").split(",") if c]
        out.append(d)
    return out


def _located(m):
    return bool(m["campuses"] or m["floor"] or m["room"] or m["area"])


def _words(m):
    return {w for w in (m.get("norm") or "").split()
            if len(w) >= 4 and w not in STOP and not w.isdigit()}


def place(m):
    """The place as written: campus, floor, room or area."""
    bits = ["/".join(m["campuses"])] if m["campuses"] else []
    bits += [x for x in (m["floor"], m["room"] or m["area"]) if x]
    return ", ".join(bits)


def _fits(c, r):
    """Whether resolution r can be about complaint c: nothing they both say
    disagrees (trade, campus, floor, room, area)."""
    if r["category"] and c["category"] and r["category"] != c["category"]:
        return False
    if r["campuses"] and c["campuses"] and not set(r["campuses"]) & set(
            c["campuses"]):
        return False
    for k in ("floor", "room", "area"):
        if r[k] and c[k] and r[k] != c[k]:
            return False
    # each names a place, and not the same one: "UPS room ... solved" does
    # not close "room 29 ... water dropping" (3 Dec)
    rp, cp = r["room"] or r["area"], c["room"] or c["area"]
    return not (rp and cp and rp != cp)


def _anchored(c, r):
    """The same place said on both sides: the room, the area, or the
    floor of the same campus. A shared trade alone is never enough (3 Dec:
    'door frame out of alignment, Room 10' was closed by 'lcd screen issue
    solved' on trade and group alone)."""
    if r["room"] and r["room"] == c["room"]:
        return True
    if r["area"] and r["area"] == c["area"]:
        return True
    return bool(r["floor"] and r["floor"] == c["floor"] and r["campuses"]
                and set(r["campuses"]) & set(c["campuses"]))


def _score(c, r):
    s = 0.0
    s += 3 if r["room"] and r["room"] == c["room"] else 0
    s += 2 if r["area"] and r["area"] == c["area"] else 0
    s += 1 if r["floor"] and r["floor"] == c["floor"] else 0
    s += 1 if r["campuses"] and set(r["campuses"]) & set(c["campuses"]) else 0
    s += 1 if r["category"] and r["category"] == c["category"] else 0
    s += 1 if r["grp"] == c["grp"] else 0
    s += min(2.0, 0.5 * len(_words(r) & _words(c)))
    return s


def _cid(con, msg_id):
    row = con.execute("SELECT cid FROM complaint_ids WHERE msg_id = ?",
                      (msg_id,)).fetchone()
    if row:
        return row[0]
    n = con.execute("SELECT count(*) FROM complaint_ids").fetchone()[0] + 1
    cid = "DW-%05d" % n
    con.execute("INSERT INTO complaint_ids (msg_id, cid) VALUES (?, ?)",
                (msg_id, cid))
    return cid


MATERIAL = re.compile(r"(?:new\s+)?([a-z][a-z0-9 /.-]{2,30}?)\s+(?:replace\w*|"
                      r"change\w*|cheng\w*|laga\w*|lga\w*|lagwa\w*|install\w*|"
                      r"fit)\b", re.I)


def derive(con, now=None, review_days=REVIEW_DAYS):
    """Everything worked out from the kept messages: {complaints,
    maintenance, generator, fuel, readings, review, unclear_old, stats}.
    Complaint numbers are kept in the database (a complaint keeps its
    number for ever); nothing else is stored."""
    now = now or datetime.now()
    msgs = _msgs(con)
    decided = {r["msg_id"]: dict(r) for r in con.execute(
        "SELECT * FROM decisions")}
    media = {}
    for m in msgs:
        if m["kind"] == "media" or (m["media"] and not m["text"]):
            media.setdefault((m["grp"], m["sender"]), []).append(m)
    recent = now - timedelta(days=review_days)
    complaints, maintenance, review, unclear_old = [], [], [], 0
    gens, fuel, readings = [], [], []
    by_msg = {}

    def evidence(m):
        near = [x for x in media.get((m["grp"], m["sender"]), [])
                if abs((x["ts"] - m["ts"]).total_seconds()) <= 180]
        files = [f for x in near for f in json.loads(x["files"] or "[]")]
        return len(near) + (1 if m["media"] else 0), files

    def queue(m, reason, candidates=()):
        if m["ts"] >= recent and m["id"] not in decided:
            review.append({"msg_id": m["id"], "ts": m["ts"], "grp": m["grp"],
                           "sender": m["sender"], "text": m["text"],
                           "kind": m["kind"], "reason": reason,
                           "candidates": list(candidates)})
            return True
        return False

    for m in msgs:
        d = decided.get(m["id"], {})
        if d.get("decision") in ("ignore", "general"):
            continue
        kind = d.get("decision") if d.get("decision") in (
            "complaint", "resolution", "general") else m["kind"]
        if kind == "complaint":
            ok = d.get("decision") == "complaint" or (
                m["confidence"] >= 0.6 and _located(m) and m["category"])
            if not ok:
                if not queue(m, "a complaint? its place or trade is not "
                                "clear"):
                    unclear_old += 1
                continue
            n_ev, files = evidence(m)
            c = {"cid": _cid(con, m["id"]), "msg_id": m["id"],
                 "grp": m["grp"], "opened": m["ts"], "reporter": m["sender"],
                 "campuses": m["campuses"], "floor": m["floor"],
                 "room": m["room"], "area": m["area"],
                 "category": m["category"], "text": m["text"],
                 "norm": m["norm"], "evidence": n_ev, "files": files,
                 "status": "open", "progress": [], "resolved": None,
                 "resolved_by": None, "resolution": None, "hours": None,
                 "how": m["how"]}
            complaints.append(c)
            by_msg[m["id"]] = c
        elif kind in ("resolution", "in_progress"):
            if m["confidence"] < 0.45 and d.get("decision") != "resolution":
                continue
            target = d.get("target")
            cand = []
            if target:
                cand = [c for c in complaints if c["cid"] == target]
            elif _located(m):
                lo = m["ts"] - timedelta(days=MATCH_DAYS)
                cand = sorted(
                    ((_score(c, m), c) for c in complaints
                     if c["status"] != "resolved" and lo <= c["opened"]
                     < m["ts"] and _fits(c, m) and _anchored(c, m)),
                    key=lambda sc: -sc[0])
                if cand and (cand[0][0] < 3 or (len(cand) > 1 and
                                                cand[1][0] >= cand[0][0] - 1)):
                    if kind == "resolution":
                        queue(m, "more than one open complaint fits" if
                              len(cand) > 1 else "the one complaint that "
                              "fits matches weakly",
                              [c["cid"] for _s, c in cand[:4]])
                    cand = []
                else:
                    cand = [c for _s, c in cand[:1]]
            elif kind == "resolution" and m["confidence"] >= 0.45:
                # a job done with no place can close no complaint by itself
                queue(m, "done -- but where? no place in it")
            if kind == "in_progress":
                for c in cand:
                    c["progress"].append((m["ts"], m["sender"], m["text"]))
                    if c["status"] == "open":
                        c["status"] = "in progress"
                continue
            for c in cand:
                c.update(status="resolved", resolved=m["ts"],
                         resolved_by=m["sender"], resolution=m["text"],
                         hours=(m["ts"] - c["opened"]).total_seconds() / 3600)
            if m["confidence"] >= 0.65 or cand:
                text = m["text"]
                low = text.lower()
                what = ("service" if re.search(r"servic", low) else
                        "replacement" if re.search(
                            r"replac|chang|cheng|new |laga|lga|install", low)
                        else "repair")
                mat = MATERIAL.search(text)
                qty = wc.QTY.search(text)
                maintenance.append({
                    "ts": m["ts"], "grp": m["grp"], "by": m["sender"],
                    "campuses": m["campuses"], "floor": m["floor"],
                    "room": m["room"] or (cand[0]["room"] if cand else None),
                    "area": m["area"] or (cand[0]["area"] if cand else None),
                    "category": m["category"] or (cand[0]["category"]
                                                  if cand else None),
                    "what": what, "text": text,
                    "material": mat.group(1).strip() if mat else None,
                    "qty": ("%s %s" % (qty.group(1), wc._unit(qty.group(2))))
                    if qty else None,
                    "cid": cand[0]["cid"] if cand else None,
                    "evidence": evidence(m)[0]})
        elif kind in ("generator_start", "generator_stop"):
            # "141 D 140 H genset off kardeya h dono": one event a campus
            for camp in m["campuses"] or [None]:
                gens.append({"ts": m["ts"], "event": kind.split("_")[1],
                             "campus": camp, "hour_meter": m["hour_meter"],
                             "by": m["sender"], "text": m["text"],
                             "msg_id": m["id"]})
        elif kind == "fuel":
            fuel.append({"ts": m["ts"], "campus": (m["campuses"] or [None])[0],
                         "qty": m["qty"], "unit": m["unit"],
                         "by": m["sender"], "text": m["text"]})
        elif kind == "meter_reading" and m["reading"] is not None:
            readings.append({"ts": m["ts"], "meter": m["meter"] or "meter ?",
                             "campus": (m["campuses"] or [None])[0],
                             "reading": m["reading"], "by": m["sender"],
                             "text": m["text"], "msg_id": m["id"]})
    runs = _generator_runs(gens)
    _check_readings(readings)
    for r in readings:
        if r["flag"]:
            queue({"id": r["msg_id"], "ts": r["ts"], "grp": "",
                   "sender": r["by"], "text": r["text"],
                   "kind": "meter_reading"}, "reading to verify: " + r["flag"])
    for c in complaints:
        # past the window a resolution is looked for in, a complaint with
        # none is not "still open" -- the chat never said; it says so
        if c["status"] != "resolved" and \
                now - c["opened"] > timedelta(days=MATCH_DAYS):
            c["status"] = "not closed in the chat"
        sla = SLA_DAYS.get(c["category"], SLA_DAYS["default"])
        c["overdue"] = c["status"] in ("open", "in progress") and \
            now - c["opened"] > timedelta(days=sla)
    _repeats(complaints)
    # what a person should look at first: a job reported done that could
    # close more than one complaint, then readings, then the rest; newest
    # first within each
    order = {"more than one": 0, "the one": 1, "reading": 2, "done": 3}
    review.sort(key=lambda r: (next((v for k, v in order.items()
                                     if r["reason"].startswith(k)), 4),
                               -r["ts"].timestamp()))
    con.commit()
    return {"complaints": complaints, "maintenance": maintenance,
            "generator": runs, "fuel": fuel, "readings": readings,
            "review": review, "unclear_old": unclear_old,
            "stats": stats(complaints, now)}


def _generator_runs(events):
    """Starts and stops paired by campus: a start and the next stop of the
    same campus within a day is a run (its hours from the two messages,
    and from the hour meter where both readings were written); a stop with
    no start, or a start never stopped, says so."""
    out, open_ = [], {}
    for e in sorted(events, key=lambda e: e["ts"]):
        key = e["campus"] or "?"
        if e["event"] == "start":
            if key in open_:
                out.append(dict(open_.pop(key), stop=None, hours=None,
                                meter_hours=None,
                                note="started again before a stop was "
                                     "reported"))
            open_[key] = {"campus": e["campus"], "start": e["ts"],
                          "start_meter": e["hour_meter"],
                          "by": e["by"], "text": e["text"]}
            continue
        s = open_.pop(key, None)
        if s is None and e["campus"] is None and len(open_) == 1:
            # "Generator stopped. Reading 2453.2" after "141-C generator
            # started": the one generator running is the one stopped
            s = open_.pop(next(iter(open_)))
        if s is None or e["ts"] - s["start"] > timedelta(hours=24):
            if s is not None:
                out.append(dict(s, stop=None, hours=None, meter_hours=None,
                                note="no stop within a day"))
            out.append({"campus": e["campus"], "start": None,
                        "start_meter": None, "stop": e["ts"],
                        "hours": None, "meter_hours": None, "by": e["by"],
                        "text": e["text"], "note": "a stop with no start "
                                                   "reported"})
            continue
        meter = None
        if s["start_meter"] is not None and e["hour_meter"] is not None:
            meter = e["hour_meter"] - s["start_meter"]
        note = ""
        if meter is not None and not (0 <= meter <= 24):
            note, meter = "hour-meter readings do not fit; to verify", None
        out.append(dict(s, stop=e["ts"], stop_meter=e["hour_meter"],
                        hours=(e["ts"] - s["start"]).total_seconds() / 3600,
                        meter_hours=meter, note=note))
    for s in open_.values():
        out.append(dict(s, stop=None, hours=None, meter_hours=None,
                        note="no stop reported yet"))
    return sorted(out, key=lambda r: r["start"] or r["stop"])


def _check_readings(readings):
    """Each reading against the meter's previous one: the units between,
    a day on average, and a flag when it goes backwards, repeats, or a day
    comes out over three times the meter's usual."""
    series = {}
    for r in sorted(readings, key=lambda r: r["ts"]):
        series.setdefault((r["campus"], r["meter"]), []).append(r)
    for rs in series.values():
        days_ = []
        prev = None
        for r in rs:
            r.update(previous=None, units=None, per_day=None, flag="")
            if prev is not None:
                d = (r["ts"] - prev["ts"]).total_seconds() / 86400.0
                u = r["reading"] - prev["reading"]
                r.update(previous=prev["reading"], units=u,
                         per_day=u / d if d > 0.25 else None)
                if u < 0:
                    r["flag"] = "lower than the reading before"
                elif u == 0 and d > 0.9:
                    r["flag"] = "the same as the reading before"
                elif r["per_day"] is not None and days_ and \
                        r["per_day"] > 3 * sorted(days_)[len(days_) // 2]:
                    r["flag"] = "over three times the usual day"
                if r["per_day"] is not None and not r["flag"]:
                    days_.append(r["per_day"])
            prev = r


def _repeats(complaints):
    """A complaint about the same place and trade as another within 30
    days is a repeat: each says how many in its stretch."""
    for c in complaints:
        key = (tuple(c["campuses"]), c["room"] or c["area"], c["category"])
        if not key[1]:
            c["repeats"] = 0
            continue
        c["repeats"] = sum(
            1 for o in complaints if o is not c and
            (tuple(o["campuses"]), o["room"] or o["area"], o["category"])
            == key and abs((o["opened"] - c["opened"]).days) <= 30)


def stats(complaints, now):
    """The register in figures: totals by status, overdue, resolution time,
    by trade and by campus."""
    hours = sorted(c["hours"] for c in complaints if c["hours"] is not None)
    by = {}
    for c in complaints:
        by.setdefault(c["category"] or "-", 0)
        by[c["category"] or "-"] += 1
    camp = {}
    for c in complaints:
        for k in c["campuses"] or ["-"]:
            camp[k] = camp.get(k, 0) + 1
    return {"total": len(complaints),
            "open": sum(1 for c in complaints if c["status"] == "open"),
            "in_progress": sum(1 for c in complaints
                               if c["status"] == "in progress"),
            "resolved": sum(1 for c in complaints
                            if c["status"] == "resolved"),
            "unclosed": sum(1 for c in complaints
                            if c["status"] == "not closed in the chat"),
            "overdue": sum(1 for c in complaints if c.get("overdue")),
            "median_hours": hours[len(hours) // 2] if hours else None,
            "by_category": dict(sorted(by.items(), key=lambda kv: -kv[1])),
            "by_campus": dict(sorted(camp.items(), key=lambda kv: -kv[1])),
            "repeat_places": len({(tuple(c["campuses"]), c["room"] or
                                   c["area"], c["category"])
                                  for c in complaints if c.get("repeats")})}


def decide(con, msg_id, decision, target=None, by="", note=""):
    """A person's answer on a review item: 'complaint', 'resolution' (with
    target = the complaint number it closes), 'general' (not operational)
    or 'ignore'. Logged."""
    if decision not in ("complaint", "resolution", "general", "ignore"):
        raise ValueError("unknown decision %r" % decision)
    con.execute("INSERT OR REPLACE INTO decisions (msg_id, decision, target,"
                " by, at, note) VALUES (?, ?, ?, ?, ?, ?)",
                (msg_id, decision, target, by or "management",
                 datetime.now().strftime("%Y-%m-%d %H:%M"), note))
    audit(con, by or "management", "review decision",
          json.dumps({"msg": msg_id, "decision": decision,
                      "target": target}))
    con.commit()
