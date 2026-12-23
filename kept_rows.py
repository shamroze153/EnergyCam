"""The month's rows, kept beside the page once their days are over.

23 Dec: every tab that looks back asked the database for a month of rows --
60,000, four seconds from the office -- the first time after a start and again
every six hours, though only the newest day of them was new. A day that is over
does not change: what is older than SETTLED is kept in one file, and only what
came after it is asked for.

Rows as the database gave them (room names, counts, AC states; never a name or
a picture), before anything the page reads into them, so a rule that changes is
used on all of them at once. In page_cache/, never in git; a file that cannot be
read is only asked for again. No Streamlit and no database: `fetch` brings them.
"""
import os
import pickle

import pandas as pd

FILE = os.path.join("page_cache", "month.pkl")
SETTLED = pd.Timedelta(days=2)      # a row written late is in by then
SHAPE = 1                           # another shape of file: asked for afresh


def _load(path):
    try:
        with open(path, "rb") as fh:
            got = pickle.load(fh)
        return got if got.get("shape") == SHAPE and len(got["rows"]) else None
    except Exception:                                       # noqa: BLE001
        return None                 # no file yet, or half of one


def _save(path, got):
    tmp = "%s.%d.tmp" % (path, os.getpid())
    try:
        os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
        with open(tmp, "wb") as fh:
            pickle.dump(got, fh, protocol=pickle.HIGHEST_PROTOCOL)
        os.replace(tmp, path)
    except OSError:
        pass                        # a full disk, or another page writing it


def rows(start, end, fetch, path=FILE, whose=""):
    """Every row in [start, end) by room and time, as fetch(a, b) gives them;
    whose: which database (a word of it), so another one's are never read."""
    start, end = pd.Timestamp(start), pd.Timestamp(end)
    kept = _load(path)
    if kept and (kept["whose"] != whose or kept["from"] > start
                 or kept["to"] <= start or kept["to"] > end):
        kept = None
    if kept is None:
        got = fetch(start, end)
    else:
        old = kept["rows"]
        parts = [old[old["timestamp"] >= start], fetch(kept["to"], end)]
        got = pd.concat([p for p in parts if len(p)] or parts[:1],
                        ignore_index=True)
        # by room as the kept ones have them (the database's own order)
        got = (got.assign(_r=pd.factorize(got["room"])[0])
               .sort_values(["_r", "timestamp"], kind="stable")
               .drop(columns="_r").reset_index(drop=True))
    upto = end - SETTLED
    if len(got) and upto > start and (kept is None or upto > kept["to"]):
        _save(path, {"shape": SHAPE, "whose": whose, "from": start,
                     "to": upto, "rows": got[got["timestamp"] < upto]
                     .reset_index(drop=True)})
    return got
