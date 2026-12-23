"""Checks for db_line.py: python test_db_line.py (no database needed)."""
import sys
import types

FAILED = []


def check(label, ok):
    print("%s %s" % ("OK  " if ok else "FAIL", label))
    if not ok:
        FAILED.append(label)


class Base:
    """psycopg2's connection, as far as db_line uses it."""
    opened = 0
    gone = False            # the line was cut on the way
    refuse = False

    def __init__(self):
        Base.opened += 1
        self.closed = 0
        self.info = types.SimpleNamespace(transaction_status=0)
        self.asked = []

    def close(self):
        self.closed = 1

    def cursor(self):
        line = self

        class Cursor:
            def execute(self, sql, *a):
                if line.gone:
                    raise RuntimeError("server closed the connection")
                line.asked.append(sql)

            def fetchone(self):
                return (1,)

            def close(self):
                pass
        return Cursor()


def connect(address, connection_factory=None, **kw):
    if Base.refuse:
        raise RuntimeError("could not connect")
    line = connection_factory()
    line.kw = kw
    return line


fake = types.ModuleType("psycopg2")
fake.connect = connect
ext = types.ModuleType("psycopg2.extensions")
ext.connection, ext.TRANSACTION_STATUS_IDLE = Base, 0
fake.extensions = ext
sys.modules["psycopg2"], sys.modules["psycopg2.extensions"] = fake, ext

import db_line  # noqa: E402
import ledger_data  # noqa: E402

a = db_line.read("here")
check("a new line is opened, for reading", Base.opened == 1 and a.autocommit
      and a.kw["sslmode"] == "require" and a.kw["keepalives"] == 1)
a.close()
check("closing it puts it on the shelf", not a.closed)
b = db_line.read("here")
check("the next question goes on the same line", b is a and Base.opened == 1)
check("one just put back is not asked first", b.asked == [])
c = db_line.read("here")
check("two at once are two lines", c is not a and Base.opened == 2)
d = db_line.read("elsewhere")
check("another address has a line of its own", d is not a and d is not c)

idle = db_line._IDLE["here"]
b.close()
idle[0] = (b, idle[0][1] - 20)
check("one that has lain is asked a word first",
      db_line.read("here") is b and b.asked == ["SELECT 1"])
b.close()
idle = db_line._IDLE["here"]
idle[0] = (b, idle[0][1] - 20)
b.gone = True
e = db_line.read("here")
check("one that does not answer is let go, and a new one opened",
      e is not b and b.closed and not e.closed)

e.close()
idle = db_line._IDLE["here"]
idle[0] = (e, idle[0][1] - 1000)
f = db_line.read("here")
check("one that lay too long is not used", f is not e and e.closed)

lines = [db_line.read("many") for _ in range(4)]
for x in lines:
    x.close()
check("two lie on the shelf at most",
      len(db_line._IDLE["many"]) == 2 and sum(x.closed for x in lines) == 2)
check("one clock is running, not one for each", len(db_line._CLOCK) == 1)
db_line._ring()
check("and it is wound again while a line lies there",
      len(db_line._CLOCK) == 1 and len(db_line._IDLE["many"]) == 2)
now = db_line.time.monotonic()
check("nothing is swept before its time", db_line.sweep(now + 10) == 0)
check("and all of it after", db_line.sweep(now + 200) == 2
      and all(x.closed for x in lines))

f.info.transaction_status = 3
f.close()
check("one left in the middle of something is really closed", f.closed)
g = db_line.read("here")
g.close()
g.close()
g.let_go()
check("closing twice does no harm", g.closed)
db_line._IDLE.clear()
Base.refuse = True
try:
    db_line.read("here")
    check("a refusal is raised as ever", False)
except RuntimeError:
    check("a refusal is raised as ever", True)
Base.refuse = False

h = db_line.read("facts")
check("the units column is asked for", ledger_data.units_column(h)
      == "ac_units_on" and len(h.asked) == 1)
h.close()
h = db_line.read("facts")
check("and only once", ledger_data.units_column(h) == "ac_units_on"
      and len(h.asked) == 1)

src = open("rooms_dashboard.py", encoding="utf-8").read()
for part in src.split("psycopg2.connect(")[1:]:
    check("what opens its own line writes, and commits",
          "conn.commit()" in part.split("conn.close()")[0])

print("\n%s" % ("%d FAILED: %s" % (len(FAILED), FAILED) if FAILED
                else "all checks passed"))
sys.exit(1 if FAILED else 0)
