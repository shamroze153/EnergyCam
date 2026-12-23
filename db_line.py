"""A line to the database for reading, used again while it is warm.

23 Dec: every question of the page opened a connection of its own -- nine on a
cold front door, three or four whenever the minute's figures had run out.
Opening one is six or seven journeys there and back before the first word is
asked: 0.34 s from the office, and the hosted page stands in America with the
database in Mumbai, where each journey is a quarter of a second.

    conn = db_line.read(DATABASE_URL, DB_SSLMODE)
    try: ...
    finally: conn.close()       # goes back on the shelf, not away

For reading only: it is in autocommit (no BEGIN before a question, one journey
less), so whatever writes keeps psycopg2.connect and its commit. A line is kept
KEEP seconds at most and MOST at a time (the pooler gives this role few), and
one that has lain longer than FRESH is asked a word first; one that does not
answer is let go and a new one opened. No Streamlit.
"""
import threading
import time

KEEP = 90           # s a line may lie unused; then it is closed
FRESH = 5           # s after which it is asked whether it still answers
MOST = 2            # lines lying unused, for one address

_LOCK = threading.Lock()
_IDLE = {}          # address -> [(line, since when)]
_FACTS = {}         # address -> what is true of that database (see units_column)
_KIND = []
_CLOCK = []


def _kind():
    """psycopg2's own connection, whose close() puts it back on the shelf."""
    if _KIND:
        return _KIND[0]
    import psycopg2.extensions as ext

    class Line(ext.connection):
        address = facts = None

        def close(self):
            if self.closed:
                return
            if self.info.transaction_status != ext.TRANSACTION_STATUS_IDLE:
                self.let_go()           # in the middle of something: not again
            else:
                _shelve(self)

        def let_go(self):
            try:
                ext.connection.close(self)
            except Exception:                               # noqa: BLE001
                pass                    # it was gone already

    _KIND.append(Line)
    return Line


def _shelve(line):
    with _LOCK:
        idle = _IDLE.setdefault(line.address, [])
        idle.append((line, time.monotonic()))
        over = [idle.pop(0)[0] for _ in range(len(idle) - MOST)]
    for old in over:
        old.let_go()
    _wind()


def _wind():
    """One clock at a time to close what lies too long."""
    with _LOCK:
        if _CLOCK or not any(_IDLE.values()):
            return
        clock = threading.Timer(KEEP + 1, _ring)
        clock.daemon = True
        _CLOCK.append(clock)
    clock.start()


def _ring():
    with _LOCK:
        _CLOCK.clear()
    sweep()
    _wind()


def sweep(now=None):
    """Close the lines that have lain too long; how many."""
    now = time.monotonic() if now is None else now
    old = []
    with _LOCK:
        for address, idle in _IDLE.items():
            old += [x for x, since in idle if now - since > KEEP]
            _IDLE[address] = [(x, s) for x, s in idle if now - s <= KEEP]
    for line in old:
        line.let_go()
    return len(old)


def _answers(line):
    try:
        cur = line.cursor()
        cur.execute("SELECT 1")
        cur.fetchone()
        cur.close()
        return True
    except Exception:                                       # noqa: BLE001
        return False


def read(address, sslmode="require", timeout=10):
    """A line to ask on: a warm one, or a new one (psycopg2.Error as ever)."""
    while True:
        with _LOCK:
            idle = _IDLE.get(address)
            line, since = idle.pop() if idle else (None, 0)
        if line is None:
            break
        lain = time.monotonic() - since
        if lain <= KEEP and (lain <= FRESH or _answers(line)):
            return line
        line.let_go()
    import psycopg2
    line = psycopg2.connect(address, sslmode=sslmode, connect_timeout=timeout,
                            connection_factory=_kind(),
                            # a line cut on the way is noticed in 20 s
                            keepalives=1, keepalives_idle=10,
                            keepalives_interval=5, keepalives_count=2)
    line.autocommit = True
    line.address = address
    line.facts = _FACTS.setdefault(address, {})
    return line
