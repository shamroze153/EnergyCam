"""Checks for kept_rows.py: python test_kept_rows.py (no database needed)."""
import os
import sys
import tempfile

import pandas as pd

import kept_rows

FAILED = []


def check(label, ok):
    print("%s %s" % ("OK  " if ok else "FAIL", label))
    if not ok:
        FAILED.append(label)


T0 = pd.Timestamp("2026-12-01", tz="UTC")
H = pd.Timedelta(hours=1)
DB = pd.DataFrame([{"timestamp": T0 + (i * 7 + k) * H / 2, "room": r,
                    "status": "occupied" if (i + k) % 2 else "empty",
                    "people": i % 5, "ac_state": [None, "on", "off"][i % 3],
                    "ac_units_on": None if i % 3 == 0 else i % 2}
                   for k, r in enumerate(["B room", "a room", "C room"])
                   for i in range(200)]).sort_values(["room", "timestamp"],
                                                     ignore_index=True)
ASKED = []


def fetch(a, b):
    ASKED.append((a, b))
    return DB[(DB["timestamp"] >= a) & (DB["timestamp"] < b)].reset_index(
        drop=True)


def same(got, a, b):
    want = DB[(DB["timestamp"] >= a) & (DB["timestamp"] < b)].reset_index(
        drop=True)
    return got.astype(object).where(got.notna(), None).equals(
        want.astype(object).where(want.notna(), None))


path = os.path.join(tempfile.mkdtemp(), "page_cache", "month.pkl")
D = pd.Timedelta(days=1)
a, b = T0, T0 + 10 * D
check("the first time: everything is asked for",
      same(kept_rows.rows(a, b, fetch, path, "x"), a, b)
      and ASKED == [(a, b)] and os.path.exists(path))
ASKED.clear()
check("again: only the two days that may still change",
      same(kept_rows.rows(a, b, fetch, path, "x"), a, b)
      and ASKED == [(b - 2 * D, b)])
ASKED.clear()
check("the next day: from where the kept ones end, and the oldest day gone",
      same(kept_rows.rows(a + D, b + D, fetch, path, "x"), a + D, b + D)
      and ASKED == [(b - 2 * D, b + D)])
ASKED.clear()
kept_rows.rows(a + D, b + D, fetch, path, "x")
check("and the file has moved on a day", ASKED == [(b - D, b + D)])
ASKED.clear()
check("an earlier start than is kept: asked for afresh",
      same(kept_rows.rows(a, b + D, fetch, path, "x"), a, b + D)
      and ASKED == [(a, b + D)])
ASKED.clear()
kept_rows.rows(a, b + D, fetch, path, "another")
check("another database's rows are never read", ASKED == [(a, b + D)])
open(path, "wb").write(b"half a file")
ASKED.clear()
check("a file that cannot be read is asked for again",
      same(kept_rows.rows(a, b, fetch, path, "x"), a, b) and len(ASKED) == 1)
late = DB.iloc[[0]].assign(room="late", timestamp=b - 6 * H)
DB = pd.concat([DB, late], ignore_index=True)
check("a row written late, within two days, is in",
      "late" in set(kept_rows.rows(a, b, fetch, path, "x")["room"]))
ASKED.clear()
check("nothing new: the kept ones alone", len(kept_rows.rows(
    a, b, lambda x, y: DB.iloc[:0], path, "x")) > 0)
check("kept out of git", "page_cache/" in open(".gitignore").read())

print("\n%s" % ("%d FAILED: %s" % (len(FAILED), FAILED) if FAILED
                else "all checks passed"))
sys.exit(1 if FAILED else 0)
