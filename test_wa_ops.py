"""The WhatsApp operations bot: reading exports, understanding messages, the
register, the outbox and the Excel file. Made-up messages only.

    python test_wa_ops.py
"""
import os
import shutil
import sys
import tempfile
import zipfile
from datetime import datetime, timedelta
from xml.etree import ElementTree

import wa_chat as wc
import wa_ops
import wa_outbox as wo
import wa_store as ws
import wa_xlsx

FAILED = []


def check(label, got, want):
    ok = got == want
    print("%s %s%s" % ("OK  " if ok else "FAIL", label,
                       "" if ok else "  -> got %r, wanted %r" % (got, want)))
    if not ok:
        FAILED.append(label)


def kind(text, media=False):
    return wc.understand({"text": text, "sender": "A", "media": media})


ANDROID = [
    "24/02/2026, 12:24 pm - Messages and calls are end-to-end encrypted.",
    "24/02/2026, 12:25 pm - Tech One: <Media omitted>",
    "141D A/C connection not covered.",
    "24/02/2026, 1:05 pm - Lead: @\u2068Tech One\u2069 check karo",
    "25/02/2026, 9:00 am - Tech One: done <This message was edited>",
    "25/02/2026, 9:01 pm - Tech Two: IMG-20260225-WA0067.jpg (file "
    "attached)",
]
IOS = [
    "\u200e[8/18/26, 1:03:07 PM] Lead: 140-H generator off kar diya",
    "[8/18/26, 2:55:21 PM] You: <image omitted>",
    "[8/18/26, 2:56:00 PM] You: <attached: 00000012-PHOTO-2026-08-18.jpg>",
]


def test_parse():
    ms = wc.parse_lines(ANDROID, "G")
    check("Android: a message a line, the next lines joined, WhatsApp's own "
          "note without a sender",
          [(m["ts"].strftime("%d/%m %H:%M"), m["sender"]) for m in ms],
          [("24/02 12:24", None), ("24/02 12:25", "Tech One"),
           ("24/02 13:05", "Lead"), ("25/02 09:00", "Tech One"),
           ("25/02 21:01", "Tech Two")])
    check("the photo's caption is its text; the media marker comes off",
          (ms[1]["text"], ms[1]["media"]),
          ("141D A/C connection not covered.", True))
    check("a mention's isolates go; an edit is noted, its marker gone",
          (ms[2]["text"], ms[3]["text"], ms[3]["edited"]),
          ("@Tech One check karo", "done", True))
    check("a file attached is kept by name",
          (ms[4]["files"], ms[4]["media"], ms[4]["text"]),
          (["IMG-20260225-WA0067.jpg"], True, ""))
    io = wc.parse_lines(IOS, "G")
    check("iPhone: month first (18 is no month), seconds, the left-to-right "
          "mark",
          [m["ts"].strftime("%Y-%m-%d %H:%M:%S") for m in io],
          ["2026-08-18 13:03:07", "2026-08-18 14:55:21",
           "2026-08-18 14:56:00"])
    check("iPhone media markers", [(m["media"], m["files"]) for m in io[1:]],
          [(True, []), (True, ["00000012-PHOTO-2026-08-18.jpg"])])
    check("the group from the file or its folder",
          (wc.group_of(r"C:\x\WhatsApp Chat with Ops Team.txt"),
           wc.group_of(r"C:\x\Ops Team\chat.txt")), ("Ops Team", "Ops Team"))
    d = tempfile.mkdtemp()
    try:
        z = os.path.join(d, "WhatsApp Chat with Ops Team.zip")
        with zipfile.ZipFile(z, "w") as f:
            f.writestr("WhatsApp Chat with Ops Team.txt", "\n".join(ANDROID))
            f.writestr("IMG-1.jpg", b"x")
        check("a zip export: its chat read, the group from its name",
              (len(wc.read_export(z)), wc.read_export(z)[0]["group"]),
              (5, "Ops Team"))
    finally:
        shutil.rmtree(d, ignore_errors=True)


def test_understand():
    cases = [
        ("140-H Room 21 ka AC cooling nahi kar raha.",
         ("complaint", "HVAC", ["140-H"], "Room 21")),
        ("Room 21 ka AC PCB replace kar diya, cooling normal hai.",
         ("resolution", "HVAC", [], "Room 21")),
        ("140-H first floor ki light change kar di.",
         ("resolution", "Electrical", ["140-H"], None)),
        ("RO plant ka pressure low hai.", ("complaint", "RO plant", [], None)),
        ("140 H GF restrooms hand shower leakage problem solved",
         ("resolution", "Plumbing", ["140-H"], None)),
        ("Water pressure ka problem resolved nahi huwa hai 140-H",
         ("complaint", "Plumbing", ["140-H"], None)),
        ("141- D / SF Meeting Room 2 Plz is ko proper fixed karwa den",
         ("complaint", None, ["141-D"], "Meeting Room 2")),
        ("140 H basement wali bike parking ka kaam done?",
         ("complaint", None, ["140-H"], None)),
    ]
    for text, want in cases:
        u = kind(text)
        got = (u["kind"], u["category"], u["campuses"], u["room"])
        check("reads: %s" % text, got if want[1] is not None else
              (got[0], None, got[2], got[3]), want)
    g = kind("141-C generator started. Reading 2450.5 hours.")
    check("a generator started, its hour meter kept",
          (g["kind"], g["campuses"], g["hour_meter"]),
          ("generator_start", ["141-C"], 2450.5))
    check("two campuses stopped in one message",
          (kind("141 D 140 H genset off kardeya h dono")["kind"],
           kind("141 D 140 H genset off kardeya h dono")["campuses"]),
          ("generator_stop", ["140-H", "141-D"]))
    check("an order, a question, a rule are no generator events",
          [kind(t)["kind"].startswith("generator") for t in (
              "Generator on krdo", "141-C generator off kar diye?",
              "Genset on off electricians k elawa koi nai krega")],
          [False, False, False])
    f = kind("Diesel 50 litre add kiya.")
    check("diesel added, its quantity and unit as written",
          (f["kind"], f["qty"], f["unit"]), ("fuel", 50.0, "litre"))
    check("cans stay cans (never turned into litres)",
          kind("generator refill kar deya hai total 4 cans")["unit"], "can")
    r = kind("Meter 1 KE/ inverter reading. 20629")
    check("a meter reading: the meter and the number on its face",
          (r["kind"], r["meter"], r["reading"]),
          ("meter_reading", "Meter 1", 20629.0))
    check("'140' of 140-H is never a reading",
          kind("140-H KE meter reading pending")["reading"], None)
    check("an acknowledgement is talk", kind("Noted")["kind"], "general")
    check("a photo with nothing said is evidence",
          wc.understand({"text": "", "sender": "A", "media": True})["kind"],
          "media")


def test_grounded():
    text = "140-H Room 21 meter reading 20629"
    check("the local model's reply keeps only what the message says",
          wc._grounded({"kind": "meter_reading", "category": "Electrical",
                        "campus": "141-D", "reading": 99999}, text),
          {"kind": "meter_reading", "category": "Electrical"})
    check("... and keeps what it does say",
          wc._grounded({"kind": "made up", "campus": "140-H",
                        "reading": "20629"}, text),
          {"campuses": ["140-H"], "reading": 20629.0})


def msg(ts, sender, text, group="G", media=False):
    return {"group": group, "ts": ts, "sender": sender, "text": text,
            "media": media, "files": [], "edited": False, "deleted": False}


T0 = datetime(2026, 12, 1, 10, 0)


def at(minutes):
    return T0 + timedelta(minutes=minutes)


def test_store():
    d = tempfile.mkdtemp()
    try:
        con = ws.connect(os.path.join(d, "t.sqlite"))
        batch = [
            msg(at(0), "A", "140-H Room 21 ka AC cooling nahi kar raha."),
            msg(at(1), "A", "", media=True), msg(at(1), "A", "", media=True),
            msg(at(30), "B", "141-D 2nd floor washroom tap leak hai"),
            msg(at(40), "C", "141-D 2nd floor washroom flush leak hai"),
            msg(at(200), "D", "Room 21 ka AC PCB replace kar diya, cooling "
                              "normal hai."),
            msg(at(300), "E", "141-D 2nd floor washroom leakage problem "
                              "solved"),
            msg(at(310), "F", "AC ka PCB replace kar diya, ab working hai."),
            msg(at(320), "G1", "141-D 1st floor UPS room AC leak solved"),
        ]
        check("an export kept, every message", ws.ingest(con, batch, "x"),
              {"G": 9})
        check("the same export again adds nothing", ws.ingest(con, batch, "x"),
              {"G": 0})
        moved = [dict(m, ts=m["ts"] + timedelta(minutes=1),
                      sender="You") for m in batch[-2:]]
        check("an iPhone export of the same group (a minute apart, 'You'): "
              "nothing twice", ws.ingest(con, moved, "y"), {"G": 0})
        out = ws.derive(con, now=at(400))
        cs = {c["cid"]: c for c in out["complaints"]}
        check("complaints numbered in order, kept by message",
              sorted(cs), ["DW-00001", "DW-00002", "DW-00003"])
        check("two photos in one minute are two pieces of evidence",
              cs["DW-00001"]["evidence"], 2)
        check("the AC resolved by the one message naming its room",
              (cs["DW-00001"]["status"], cs["DW-00001"]["resolved_by"],
               round(cs["DW-00001"]["hours"], 2)),
              ("resolved", "D", round(200 / 60.0, 2)))
        check("two open complaints fit 'washroom leakage solved': neither "
              "closes, a person decides",
              (cs["DW-00002"]["status"], cs["DW-00003"]["status"],
               [sorted(r["candidates"]) for r in out["review"]
                if r["reason"].startswith("more than one")]),
              ("open", "open", [["DW-00002", "DW-00003"]]))
        check("a job done with no place waits for a person",
              any(r["reason"].startswith("done -- but where")
                  for r in out["review"]), True)
        check("a different place never closes a complaint (UPS room is not "
              "Room 21)", cs["DW-00001"]["resolution"].startswith("Room 21"),
              True)
        again = ws.derive(con, now=at(400))
        check("numbers do not move on a second working-out",
              sorted(c["cid"] for c in again["complaints"]), sorted(cs))
        rv = [r for r in out["review"] if r["reason"].startswith("more")][0]
        ws.decide(con, rv["msg_id"], "resolution", "DW-00002", by="Lead")
        d2 = ws.derive(con, now=at(400))
        c2 = {c["cid"]: c for c in d2["complaints"]}
        check("a person's decision closes the one chosen, and is logged",
              (c2["DW-00002"]["status"], c2["DW-00003"]["status"],
               con.execute("SELECT count(*) FROM audit WHERE action = "
                           "'review decision'").fetchone()[0]),
              ("resolved", "open", 1))
        try:
            ws.decide(con, rv["msg_id"], "close it")
            check("an unknown decision is refused", False, True)
        except ValueError:
            check("an unknown decision is refused", True, True)
        late = ws.derive(con, now=at(60 * 24 * 30))
        c3 = {c["cid"]: c for c in late["complaints"]}
        check("past 21 days with no 'done': not closed in the chat, never "
              "'overdue for ever'",
              (c3["DW-00003"]["status"], c3["DW-00003"]["overdue"]),
              ("not closed in the chat", False))
        mid = ws.derive(con, now=at(60 * 24 * 5))
        check("open past 3 days: overdue",
              {c["cid"]: c["overdue"] for c in mid["complaints"]}["DW-00003"],
              True)
    finally:
        shutil.rmtree(d, ignore_errors=True)


def test_generator_and_readings():
    runs = ws._generator_runs([
        {"ts": at(0), "event": "start", "campus": "141-C",
         "hour_meter": 2450.5, "by": "O", "text": "", "msg_id": "1"},
        {"ts": at(160), "event": "stop", "campus": None,
         "hour_meter": 2453.2, "by": "O", "text": "", "msg_id": "2"},
        {"ts": at(300), "event": "stop", "campus": "140-H",
         "hour_meter": None, "by": "O", "text": "", "msg_id": "3"},
        {"ts": at(400), "event": "start", "campus": "140-H",
         "hour_meter": 10.0, "by": "O", "text": "", "msg_id": "4"},
        {"ts": at(500), "event": "stop", "campus": "140-H",
         "hour_meter": 90.0, "by": "O", "text": "", "msg_id": "5"}])
    check("a stop naming no campus closes the one generator running; its "
          "hours from the hour meter",
          (runs[0]["campus"], round(runs[0]["meter_hours"], 1),
           round(runs[0]["hours"], 2)), ("141-C", 2.7, round(160 / 60, 2)))
    check("a stop with no start says so; hour meters that cannot be right "
          "are not used",
          (runs[1]["note"], runs[2]["meter_hours"],
           runs[2]["note"].startswith("hour-meter readings do not fit")),
          ("a stop with no start reported", None, True))
    rs = [{"ts": at(0), "meter": "Meter 1", "campus": None, "reading": 100.0},
          {"ts": at(60 * 24), "meter": "Meter 1", "campus": None,
           "reading": 300.0},
          {"ts": at(60 * 48), "meter": "Meter 1", "campus": None,
           "reading": 250.0},
          {"ts": at(60 * 72), "meter": "Meter 1", "campus": None,
           "reading": 2000.0}]
    ws._check_readings(rs)
    check("units and a day's pace from the reading before; backwards and a "
          "jump are flagged for a person",
          [(r["units"], r["flag"]) for r in rs],
          [(None, ""), (200.0, ""), (-50.0, "lower than the reading before"),
           (1750.0, "over three times the usual day")])


def test_outbox():
    d = tempfile.mkdtemp()
    cwd = os.getcwd()
    try:
        os.chdir(d)
        con = ws.connect("t.sqlite")
        cfg = dict(wo.DEFAULTS)
        check("a field nobody gave reads 'not stated'",
              "Reported by: not stated" in wo.render(
                  "complaint_new", place="140-H", category="HVAC",
                  issue="x", cid="DW-1"), True)
        check("no template names a camera",
              [k for k, v in wo.TEMPLATES.items() if "camera" in v.lower()],
              [])
        noon = datetime(2026, 12, 2, 11, 30)
        room = {"room": "Room 21", "short": "Room 21", "campus": "140-H",
                "status": "empty", "ac_state": "on",
                "empty_since": datetime(2026, 12, 2, 10, 45),
                "empty_after": 30, "private": False, "read_units": 1,
                "alerts": True}
        got = wo.ac_alerts(con, [room], noon, cfg)
        check("the AC alert: drafted, and only drafted (dry-run)",
              got, [("Room 21", "draft (dry-run)",
                     "dry-run: no connector, nothing is sent")])
        check("the same incident is never drafted twice",
              wo.ac_alerts(con, [room], noon + timedelta(minutes=10), cfg),
              [("Room 21", "duplicate", "already drafted for this "
                                        "incident")])
        check("not a candidate: a unit no camera reads, private hours, "
              "alerts off, empty too briefly, people in",
              [len(wo.ac_candidates([dict(room, **kw)], noon)) for kw in (
                  {"read_units": 0}, {"private": True}, {"alerts": False},
                  {"empty_since": datetime(2026, 12, 2, 11, 20)},
                  {"status": "occupied"})], [0, 0, 0, 0, 0])
        night = datetime(2026, 12, 2, 23, 30)
        late = dict(room, empty_since=datetime(2026, 12, 2, 22, 40))
        check("quiet hours hold it",
              wo.ac_alerts(con, [late], night, cfg)[0][1], "held")
        check("... and still going on at 08:10, it is drafted then, once",
              (wo.ac_alerts(con, [late], datetime(2026, 12, 3, 8, 10),
                            cfg)[0][1],
               wo.ac_alerts(con, [late], datetime(2026, 12, 3, 8, 20),
                            cfg)[0][1],
               con.execute("SELECT count(*) FROM outbox WHERE dedupe LIKE "
                           "'ac_waste|Room 21|2026-12-02 22:40'")
               .fetchone()[0]),
              ("draft (dry-run)", "duplicate", 1))
        check("a kind not cleared to go by itself waits for approval",
              wo.draft(con, "complaint_new", "k1", "fm", "x", noon, cfg)[0],
              "awaiting approval")
        for i in range(6):
            wo.draft(con, "ac_waste", "r%d" % i, "busy", "x", noon, cfg)
        check("the rate limit holds the seventh in an hour",
              wo.draft(con, "ac_waste", "r7", "busy", "x", noon, cfg),
              ("held", "rate limit: 6 an hour to this group"))
        os.makedirs("whatsapp", exist_ok=True)
        open(wo.PAUSE_FILE, "w").close()
        check("paused: nothing passes",
              wo.draft(con, "ac_waste", "p1", "fm", "x", noon, cfg)[0],
              "paused")
        con.close()
    finally:
        os.chdir(cwd)
        shutil.rmtree(d, ignore_errors=True)


def test_xlsx():
    d = tempfile.mkdtemp()
    try:
        p = wa_xlsx.write(os.path.join(d, "r.xlsx"), [
            ("Complaints", ["ID", "Text", "Hours"],
             [["DW-1", "a < b & c \x07", 2.5], ["DW-2", None, 3]]),
            ("Complaints", ["x"], [])])
        with zipfile.ZipFile(p) as z:
            names = set(z.namelist())
            sheet = z.read("xl/worksheets/sheet1.xml").decode("utf-8")
            book = z.read("xl/workbook.xml").decode("utf-8")
        check("an .xlsx's parts are all there",
              {"[Content_Types].xml", "_rels/.rels", "xl/workbook.xml",
               "xl/_rels/workbook.xml.rels", "xl/styles.xml",
               "xl/worksheets/sheet1.xml", "xl/worksheets/sheet2.xml"} <=
              names, True)
        ElementTree.fromstring(sheet)
        check("text escaped, a control character dropped, a number a number",
              ("a &lt; b &amp; c </t>" in sheet, "<v>2.5</v>" in sheet),
              (True, True))
        check("two sheets of one name stay apart",
              'name="Complaints 2"' in book, True)
        check("columns past Z", (wa_xlsx.col(1), wa_xlsx.col(27),
                                 wa_xlsx.col(53)), ("A", "AA", "BA"))
    finally:
        shutil.rmtree(d, ignore_errors=True)


def test_room_history():
    rooms = [{"room": "141-D Squat Wolf Room 2", "campus": "141-C/D",
              "floor": None},
             {"room": "141-D MR02 (2nd floor)", "campus": "141-C/D",
              "floor": None},
             {"room": "141 Room 29 (2nd floor)", "campus": "141-C/D",
              "floor": None},
             {"room": "Room 17", "campus": "140-H", "floor": "First floor"},
             {"room": "140-H Reception", "campus": "140-H",
              "floor": "Ground floor"}]

    def c(text, **kw):
        base = {"opened": T0, "cid": "DW-1", "category": "HVAC",
                "text": text, "status": "open", "resolved": None,
                "floor": None, "room": None, "area": None, "campuses": []}
        base.update(kw)
        return base
    d = {"complaints": [
        c("a", campuses=["141-D"], floor="Second floor",
          room="Meeting Room 2"),
        c("b", campuses=["140-H"], room="Room 17", floor="First floor"),
        c("c", campuses=["140-H"], area="reception"),
        c("d", campuses=["140-H"], room="Room 17", floor="Ground floor")],
        "maintenance": []}
    h = wa_ops.room_history(d, rooms)
    check("a meeting room goes to the meeting room, a room by its number, "
          "an area by its kind; a floor that disagrees, nowhere",
          {k: [e["text"] for e in v] for k, v in h.items()},
          {"141-D MR02 (2nd floor)": ["a"], "Room 17": ["b"],
           "140-H Reception": ["c"]})


def test_web_lines():
    items = [["[10:42 am, 23/09/2026] Tech One: ", "140-H room 17 AC "
              "kharab hai\nplease check"],
             ["[14:05, 24/09/2026] Lead: ", "noted"],
             ["not a message", "x"]]
    lines = wa_ops.web_lines(items)
    check("WhatsApp Web's own stamps become export lines, a message's "
          "further lines after it; anything else is dropped",
          lines, ["23/09/2026, 10:42 am - Tech One: 140-H room 17 AC kharab "
                  "hai", "please check", "24/09/2026, 14:05 - Lead: noted"])
    ms = wc.parse_lines(lines, "G")
    check("... and read as an export is",
          [(m["ts"].strftime("%d/%m %H:%M"), m["sender"], m["text"])
           for m in ms],
          [("23/09 10:42", "Tech One", "140-H room 17 AC kharab hai\nplease "
                                       "check"),
           ("24/09 14:05", "Lead", "noted")])


def test_wiring():
    src = open("rooms_dashboard.py", encoding="utf-8").read()
    check("the tab only where the register is (the laptop)",
          "[WA_VIEW] if os.path.exists(WA_DB) else []" in src, True)
    ignored = open(".gitignore", encoding="utf-8").read().splitlines()
    check("the messages, the config and every SQLite file stay out of git",
          ("whatsapp/" in ignored, "*.sqlite" in ignored), (True, True))
    import inspect
    check("the bot's modules never touch Streamlit",
          [m.__name__ for m in (wc, ws, wo, wa_xlsx)
           if "import streamlit" in inspect.getsource(m)], [])
    check("no paid or cloud AI anywhere in the bot",
          [m.__name__ for m in (wc, ws, wo, wa_ops) for word in (
              "openai", "anthropic", "gemini", "api.x.ai")
           if word in inspect.getsource(m).lower()], [])


def main():
    test_parse()
    test_understand()
    test_grounded()
    test_store()
    test_generator_and_readings()
    test_outbox()
    test_xlsx()
    test_room_history()
    test_web_lines()
    test_wiring()
    print("\n%d failed" % len(FAILED) if FAILED else "\nall passed")
    return 1 if FAILED else 0


if __name__ == "__main__":
    sys.exit(main())
