"""day_rows.py and one_look.py: a day's rows on their way to the database, and
each file looked at once while a board is made. No database, no network."""
import json
import os
import tempfile
import time

import pandas as pd

import attendance
import day_rows
import one_look
import progress_data as pdx

FAILED = []


def check(what, got, want):
    ok = got == want
    print("  %s %s" % ("ok  " if ok else "FAIL", what))
    if not ok:
        FAILED.append(what)
        print("       got  %r\n       want %r" % (got, want))


def check_pack():
    print("-- a row packed and back")
    small = json.dumps({"a": 1})
    big = json.dumps({"name": "Aé ا", "days": [{"day": "2026-12-%02d" % d,
                                                "first": "ts:2026-12-01"}
                                               for d in range(200)]})
    z = day_rows.pack(big)
    check("a short row goes as it is", day_rows.pack(small), small)
    check("a long one goes smaller, still JSON",
          (len(z) < len(big) / 4, list(json.loads(z))), (True, ["z"]))
    check("and comes back the same: as the database gives it, or as text",
          (day_rows.unpack(json.loads(z)) == json.loads(big),
           day_rows.unpack(z) == json.loads(big)), (True, True))
    check("a row from before is read as it was",
          (day_rows.unpack({"rows": [1]}), day_rows.unpack(small),
           day_rows.unpack(None), day_rows.unpack({"z": 5, "a": 1})),
          ({"rows": [1]}, {"a": 1}, None, {"z": 5, "a": 1}))


class Cur:
    """As psycopg2's: what is handed over, journey by journey."""

    def __init__(self):
        self.sent = []

    def mogrify(self, sql, args):
        return (sql.replace("%s", "{}").format(*map(repr, args))).encode()

    def execute(self, sql, args=None):
        self.sent.append(sql)


def check_send():
    print("-- the rows sent")
    cur = Cur()
    rows = [("2026-12-23", "P%d" % i, '{"n": %d}' % i) for i in range(95)]
    n = day_rows.send(cur, rows)
    check("forty to a journey, every row once",
          (n, len(cur.sent), [s.count(b"INSERT INTO") for s in cur.sent]),
          (95, 3, [40, 40, 15]))
    check("a row's words go once", b"".join(cur.sent).count(b'{"n": 94}'), 1)
    check("nothing is asked that the camera machine may not read (sql/11: "
          "day and code only)", "EXCLUDED" in day_rows.SEND, False)
    cur = Cur()
    check("no rows, no journey", (day_rows.send(cur, []), cur.sent), (0, []))


def check_look():
    print("-- one look at each file")
    folder = tempfile.mkdtemp()
    path = os.path.join(folder, "a.csv")
    check("no file", (one_look.stat(path), one_look.there(path)),
          (None, False))
    asked = []

    def make():
        asked.append(1)
        return len(asked)
    check("outside a look every asking is a new one",
          (one_look.kept("k", make), one_look.kept("k", make), one_look.on()),
          (1, 2, False))
    with one_look.look():
        before = one_look.there(path)
        with open(path, "w", encoding="utf-8") as fh:
            fh.write("x\n1\n")
        with one_look.look():                       # the same look
            inside = one_look.there(path)
        check("inside, the first answer stands, in a look within it too",
              (before, inside, one_look.kept("k", make),
               one_look.kept("k", make), one_look.on()),
              (False, False, 3, 3, True))
    check("and is forgotten after", (one_look.there(path), one_look.on()),
          (True, False))
    try:
        with one_look.look():
            raise ValueError
    except ValueError:
        pass
    check("after something went wrong too", one_look.on(), False)


def check_same_answers():
    print("-- the same answers inside a look as outside")
    at = pd.Timestamp("2026-12-21 10:00")
    notes = pd.DataFrame(
        [{"at": at + pd.Timedelta(minutes=k), "recorder": rec, "channel": ch,
          "cx": x, "cy": 400.0, "w": 60.0, "h": 80.0, "frame_w": 1920.0,
          "score": 0.2 + 0.1 * (k % 7)}
         for k in range(12) for rec, ch, x in (
             ("nvr1", 3, 500.0), ("nvr1", 4, 500.0), ("dvr2", 3, 900.0))])
    who = [{"code": "a", "recorder": "nvr1", "channel": 3,
            "seat": [505, 440]},
           {"code": "b", "recorder": "dvr2", "channel": 3,
            "seat": [900, 440], "also": [["nvr1", 4, 500, 440]]},
           {"code": "c", "recorder": "xvr3", "channel": 9, "seat": [1, 1]}]
    out = [pdx.desk_notes(p, notes, hints=True) for p in who]
    with one_look.look():
        ins = [pdx.desk_notes(p, notes, hints=True) for p in who]
    check("a desk's notes",
          ([a.equals(b) for a, b in zip(out, ins)], [len(a) for a in out]),
          ([True] * 3, [12 - sum(k % 7 == 0 for k in range(12)),
                        2 * (12 - sum(k % 7 == 0 for k in range(12))), 0]))

    folder = tempfile.mkdtemp()
    pd.DataFrame([{"time": "10:0%d:00" % (k % 10), "code": "abc"[k % 3],
                   "kind": "desk" if k % 2 else "seen", "n": k}
                  for k in range(10)]).to_csv(
        os.path.join(folder, "2026-12-21.csv"), index=False)
    whole = pdx.load_activity("2026-12-21", folder)
    moved = {"code": "a", "seat_days": {"2026-12-21": {
        "desk_codes": ["c"]}}}
    with one_look.look():
        one = pdx.activity_of({"code": "b"}, "2026-12-21", folder)
        two = pdx.activity_of(moved, "2026-12-21", folder)
        none = pdx.activity_of({"code": "zz"}, "2026-12-21", folder)
        gone = pdx.activity_of({"code": "a"}, "2026-12-22", folder)
    check("a person's rows, in order, and those of the desk they moved to",
          (list(one["n"]), list(two["n"]), list(none["n"]), len(gone)),
          (list(whole[whole["code"] == "b"]["n"]),
           list(whole[whole["code"].isin(["a", "c"])]["n"]), [], 0))

    attendance_folder = tempfile.mkdtemp()
    pd.DataFrame([{"id": i, "machine_id": "M", "emp_code": e,
                   "date_time": t, "machine_location": p, "status": s}
                  for i, (e, t, p, s) in enumerate([
                      ("0012", "2026-12-01 10:00:00", "140-H IN", 0),
                      ("0012", "2026-12-01 19:00:00", "140-H OUT", 1),
                      ("0012", "2026-12-02 00:00:00", "140-H IN", 0),
                      ("0034", "2026-12-01 11:00:00", "141-D IN", 0)])]
                 ).to_csv(os.path.join(attendance_folder, "x.csv"),
                          index=False)
    data = attendance.load(attendance_folder)
    held, attendance.load = attendance.load, lambda folder=None: data
    try:
        got = [attendance.day(e, d) for e, d in (
            ("0012", "2026-12-01"), ("12", "2026-12-02"),
            ("0034", "2026-12-01"), ("99", "2026-12-01"))]
        copy = data.copy()                          # not the one kept
        want = [attendance.day(e, d, data=copy) for e, d in (
            ("0012", "2026-12-01"), ("12", "2026-12-02"),
            ("0034", "2026-12-01"), ("99", "2026-12-01"))]
    finally:
        attendance.load = held
    check("a day's punches: midnight is the next day's, another campus's "
          "left out, nobody's none",
          (got == want, got[0]["inside_min"], got[1]["first_in"],
           got[2], got[3]),
          (True, 540.0, pd.Timestamp("2026-12-02"), None, None))


def check_icon():
    print("-- a photo's icon")
    from PIL import Image
    folder = tempfile.mkdtemp()
    path = os.path.join(folder, "077.jpg")
    Image.new("RGB", (200, 260), (200, 30, 30)).save(path)
    a, b = pdx.photo_icon("077", folder), pdx.photo_icon("077", folder)
    time.sleep(0.02)
    Image.new("RGB", (210, 260), (30, 30, 200)).save(path)
    c = pdx.photo_icon("077", folder)
    check("drawn once, and again when the photo is another",
          (a is b, a != c, pdx.photo_icon("077", folder, size=20) != c),
          (True, True, True))
    os.remove(path)
    check("none when it is taken away", pdx.photo_icon("077", folder), "")


if __name__ == "__main__":
    check_pack()
    check_send()
    check_look()
    check_same_answers()
    check_icon()
    print("\n%s" % ("all passed" if not FAILED
                    else "%d FAILED: %s" % (len(FAILED), FAILED)))
    raise SystemExit(1 if FAILED else 0)
