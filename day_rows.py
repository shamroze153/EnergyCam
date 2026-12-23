"""The rows of progress_days on their way to the database and back: smaller,
sent once, many to a journey.

23 Dec: the loop's board took 64 s between two passes. Every five minutes 165
rows went to the database one at a time, a journey of 49 ms each, and each
row's words twice over (the camera machine may not read what it wrote, so
EXCLUDED.payload is refused): 11 MB a time, and the phone's page fetched the
same 5.7 MB back. Now a row's words are packed (about a quarter), go once, and
forty rows make one journey. Nothing about the grants changed.

    pack(text)      the JSON as it is stored: {"z": "..."} where that is smaller
    unpack(payload) what was packed, or what never was (older rows)
    send(cur, rows) [(day, code, json)] written, or written over

Pure but for the cursor it is handed: no pandas, no database of its own.
"""
import base64
import json
import zlib

LEAST = 2048                 # shorter than this is sent as it is
PAGE = 40                    # rows to a journey

# The words come once, by the name v: EXCLUDED.payload would need SELECT on
# that column, and the camera machine may read only (day, code) (sql/11).
SEND = ("WITH v AS (SELECT %s::jsonb AS p)"
        " INSERT INTO progress_days (day, code, payload, updated_at)"
        " SELECT %s::date, %s, v.p, now() FROM v"
        " ON CONFLICT (day, code) DO UPDATE SET payload ="
        " (SELECT p FROM v), updated_at = now()")


def pack(text):
    """A row's JSON, squeezed into {"z": "..."} where that is shorter."""
    if len(text) < LEAST:
        return text
    z = '{"z": "%s"}' % base64.b64encode(
        zlib.compress(text.encode("utf-8"), 6)).decode("ascii")
    return z if len(z) < len(text) else text


def unpack(payload):
    """The row as the laptop had it: a dict (psycopg2 reads JSONB so) or
    text, packed or not. None stays None."""
    if isinstance(payload, (str, bytes)):
        payload = json.loads(payload)
    if isinstance(payload, dict) and set(payload) == {"z"} \
            and isinstance(payload["z"], str):
        return json.loads(zlib.decompress(base64.b64decode(payload["z"])))
    return payload


def send(cur, rows, page=PAGE):
    """Write [(day, code, json text)] through `cur`, PAGE to a journey. The
    caller commits. The number written."""
    args = [(j, day, code) for day, code, j in rows]
    if not hasattr(cur, "mogrify"):          # a stand-in: one at a time
        cur.executemany(SEND, args)
        return len(args)
    for i in range(0, len(args), page):
        cur.execute(b";".join(
            s if isinstance(s, bytes) else s.encode("utf-8")
            for s in (cur.mogrify(SEND, a) for a in args[i:i + page])))
    return len(args)
