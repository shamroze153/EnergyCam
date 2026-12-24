"""Check the dashboard holds together, without a database or a browser.

Written after a refactor quietly deleted nine functions. The edit replaced
everything between two markers, the file still parsed, and the page only fell
over when somebody opened it -- on a name that had been fine for a week.

A parse is not a check. Python resolves a global when the line runs, so a
missing function is invisible until the view that needs it is opened, and the
views that break are the ones nobody opens on the way past.

    python test_dashboard.py
"""
import ast
import builtins
import os
import re
import sys
import types

import pandas as pd

STUBS = {
    "streamlit": None,          # built below
    "streamlit_autorefresh": types.SimpleNamespace(st_autorefresh=lambda **k: None),
    "psycopg2": types.SimpleNamespace(Error=Exception, connect=None),
}
FAILURES = []


def check(label, ok, detail=""):
    """ok, and what to say when it is not; or, as the other tests' check, what
    came and what was wanted. 22 Dec: that second kind passed whatever came."""
    if not isinstance(detail, str) and (
            isinstance(detail, bool)
            or type(ok).__name__ not in ("bool", "bool_", "NoneType")):
        ok, detail = ok == detail, "got %r, wanted %r" % (ok, detail)
    print("%-4s %s%s" % ("OK" if ok else "FAIL", label,
                         "" if ok else "  -> %s" % detail))
    if not ok:
        FAILURES.append(label)


def install_stubs():
    class FakePlace:
        def markdown(self, *a, **k):
            pass

        def empty(self):
            pass

    class FakeStreamlit:
        secrets = {}
        session_state = {}
        query_params = {}

        def set_page_config(self, **kw):
            pass

        def empty(self):
            return FakePlace()

        def cache_data(self, **kw):
            return lambda fn: fn

    # 10 Dec: the laptop's .env may carry DEMO_ANON=1 (anon_demo), and the
    # page then imports streamlit.components.v1, which these stubs lack: the
    # check is of the page's own helpers, so the demo overlay stays off here
    os.environ["DEMO_ANON"] = "0"
    import anon_demo                       # 16 Dec: the page reads .env itself (on(live=True))
    anon_demo.on = lambda *a, **k: False
    express = types.ModuleType("plotly.express")
    express.bar = lambda *a, **k: None
    plotly = types.ModuleType("plotly")
    plotly.express = express
    STUBS["streamlit"] = FakeStreamlit()
    for name, module in list(STUBS.items()) + [("plotly", plotly),
                                               ("plotly.express", express)]:
        sys.modules.setdefault(name, module)


def load_helpers(source):
    """Run everything above the layout, which is the part with no side effects."""
    head = source.split("# " + "-" * 74)[0]
    namespace = {}
    exec(compile(head, "rooms_dashboard.py", "exec"), namespace)
    return namespace


# The page's own parts, each a file of plain functions (23 Dec).
PARTS = ("room_facts", "page_look", "db_words", "desk_pages")


def every_name_resolves(source, namespace):
    """The check that would have caught the deletion.

    Collects every name the file binds -- imports, assignments, functions,
    their arguments, comprehension and lambda variables, except-as names --
    and every name it reads, and reports anything read but never bound.
    """
    tree = ast.parse(source)
    known = set(namespace) | set(dir(builtins)) | {
        "st", "pd", "np", "os", "time", "px", "psycopg2", "yaml", "quote",
        "timedelta", "timezone"}
    for node in ast.walk(tree):
        if isinstance(node, ast.Name) and isinstance(node.ctx, ast.Store):
            known.add(node.id)
        elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            known.add(node.name)
            args = node.args
            for arg in (list(args.args) + list(args.kwonlyargs)
                        + list(args.posonlyargs)):
                known.add(arg.arg)
            for extra in (args.vararg, args.kwarg):
                if extra:
                    known.add(extra.arg)
        elif isinstance(node, ast.Lambda):
            args = node.args
            for arg in (list(args.args) + list(args.kwonlyargs)
                        + list(args.posonlyargs)):
                known.add(arg.arg)
        elif isinstance(node, ast.ClassDef):
            known.add(node.name)
        elif isinstance(node, (ast.Import, ast.ImportFrom)):
            for alias in node.names:
                known.add((alias.asname or alias.name).split(".")[0])
        elif isinstance(node, ast.ExceptHandler) and node.name:
            known.add(node.name)
    read = {n.id for n in ast.walk(tree)
            if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Load)}
    return sorted(read - known)


def defined_before_use(source):
    """A function called at module level above its own definition.

    Read from the syntax tree, not by searching the text: the first attempt
    matched the name inside a comment that mentioned it, and a check that
    cries wolf gets switched off. Only calls that actually run at import time
    count -- a call inside a function body is fine wherever it sits.
    """
    tree = ast.parse(source)
    defined = {node.name: node.lineno for node in tree.body
               if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))}
    called = {}
    for statement in tree.body:
        if isinstance(statement, (ast.FunctionDef, ast.AsyncFunctionDef,
                                  ast.ClassDef)):
            continue                      # bodies run later, not now
        for node in ast.walk(statement):
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
                called.setdefault(node.func.id, node.lineno)
    return ["%s defined line %d, called line %d" % (name, defined[name], line)
            for name, line in called.items()
            if name in defined and defined[name] > line]


PACKAGES = {                 # import name -> what installs it
    "dotenv": "python-dotenv", "yaml": "PyYAML", "psycopg2": "psycopg2-binary",
    "streamlit_autorefresh": "streamlit-autorefresh", "PIL": "pillow",
}


def check_requirements():
    """requirements.txt must cover everything the dashboard imports.

    The first deploy to a host died on `import yaml` after a clean install:
    the laptop had PyYAML because something else had pulled it in, and the
    cloud file never listed it. That class of failure cannot be caught by
    running the code, because the machine running it is the one that already
    has the package -- it can only be caught by comparing the two lists.

    So: walk the dashboard and the modules it reaches, collect every
    third-party import, and check each one is named in requirements.txt.
    Packages that another package happens to install are listed too; relying
    on that is how this breaks the next time a dependency is slimmed down.
    """
    local = {f[:-3] for f in os.listdir(".") if f.endswith(".py")}
    seen, need, queue = set(), set(), ["rooms_dashboard"]
    while queue:
        mod = queue.pop()
        if mod in seen or mod not in local:
            continue
        seen.add(mod)
        tree = ast.parse(open(mod + ".py", encoding="utf-8").read())
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                names = [a.name.split(".")[0] for a in node.names]
            elif isinstance(node, ast.ImportFrom):
                names = [(node.module or "").split(".")[0]]
            else:
                continue
            for name in names:
                queue.append(name) if name in local else need.add(name)

    outside = sorted(need - set(sys.stdlib_module_names) - local - {""})
    listed = open("requirements.txt", encoding="utf-8").read().lower()
    missing = [n for n in outside
               if PACKAGES.get(n, n).lower() not in listed]
    check("requirements.txt covers every import the dashboard reaches",
          not missing, "missing: %s" % ", ".join(missing))

    # The cloud set must stay the cloud set: the heavy half belongs to the
    # machine with the cable, and pulling it in here would make a page that
    # counts nobody install a detector to prove it.
    heavy = [n for n in ("opencv-python", "ultralytics", "torch")
             if n in listed]
    check("and does not drag the detector along with it", not heavy,
          ", ".join(heavy))


# What Streamlit and its web server import on the host, whether or not this
# machine has them installed.
STREAMLIT_IMPORTS = {
    "watchdog", "tornado", "toml", "altair", "pydeck", "pyarrow", "uvicorn",
    "starlette", "websockets", "anyio", "h11", "click", "jinja2", "rich",
    "tenacity", "cachetools", "blinker", "packaging", "protobuf", "requests",
    "narwhals", "git", "pillow", "PIL", "numpy", "pandas", "yaml", "dotenv",
    "plotly", "psycopg2", "reportlab", "multipart", "itsdangerous",
}


PLACE = re.compile(r"%(\(\w+\))?[-+ #0]*(\*|\d+)?(?:\.(\*|\d+))?"
                   r"([diouxXeEfFgGcrsa%])")


def places_and_values(source):
    """(line, what is wrong) of each "..." % (...) whose places and values
    do not match: Python says so only when the line runs."""
    wrong = []
    for x in ast.walk(ast.parse(source)):
        if not (isinstance(x, ast.BinOp) and isinstance(x.op, ast.Mod)
                and isinstance(x.left, ast.Constant)
                and isinstance(x.left.value, str)):
            continue
        found = [m for m in PLACE.finditer(x.left.value) if m[4] != "%"]
        names = {m[1][1:-1] for m in found if m[1]}
        want = sum(1 + (m[2] == "*") + (m[3] == "*") for m in found)
        given = x.right
        if names:
            if isinstance(given, ast.Dict) and all(
                    isinstance(k, ast.Constant) for k in given.keys):
                gone = names - {k.value for k in given.keys}
                if gone:
                    wrong.append((x.lineno, "no %s" % ", ".join(sorted(gone))))
        elif isinstance(given, ast.Tuple) and not any(
                isinstance(e, ast.Starred) for e in given.elts):
            if len(given.elts) != want:
                wrong.append((x.lineno, "%d places, %d values"
                              % (want, len(given.elts))))
    return wrong


def check_places():
    """23 Dec: "Who sits where" had a value more than places, so it never
    drew; nobody saw why. Every such line of the project, not that one."""
    import glob
    check("a line with a value too many, or a name not given, is found",
          [w[0] for w in places_and_values(
              'a = "%s %d" % (1, 2, 3)\nb = "%(x)s" % {"y": 1}\n'
              'c = "%s%%" % (1,)\nd = "%*d" % (3, 4)')], [1, 2])
    wrong = ["%s:%d %s" % ((os.path.basename(f),) + w)
             for f in sorted(glob.glob("*.py"))
             for w in places_and_values(open(f, encoding="utf-8-sig").read())]
    check("in every file, as many values as places", wrong, [])


def check_no_shadowing():
    """No module of ours may take the name of a package Python can import.

    On 4 Dec the hosted page stayed grey because of a file called
    watchdog.py. Streamlit's file watcher ran `from watchdog import events`,
    found our file before the library and failed, so every visit's live
    connection closed as it opened. The laptop page kept working, so running
    the code did not find it; comparing the names does.
    """
    import importlib.metadata as md
    taken = set(STREAMLIT_IMPORTS)
    try:
        taken |= set(md.packages_distributions())
    except Exception:                                       # noqa: BLE001
        pass
    ours = {f[:-3] for f in os.listdir(".") if f.endswith(".py")}
    clash = sorted(ours & taken)
    check("no module here takes an installed package's name", not clash,
          ", ".join(clash))


def check_secrets_for_cloud():
    """Converting the credential that works, rather than minting a new one.

    Three deploys went on inventing passwords and retyping strings. The
    office machine already holds one that reads this database every day;
    the job is to carry it across unchanged. These pin the two conversions
    that are invisible when they go wrong -- the password simply appears
    to be wrong -- and the one that silently corrupts it.
    """
    import secrets_for_cloud as sfc

    direct = ("postgresql://energycam_dashboard:Simple123"
              "@db.abcdefgh.supabase.co:5432/postgres")
    pooler = "aws-0-ap-south-1.pooler.supabase.com"

    out, notes = sfc.convert(direct, pooler)
    check("the direct host becomes the pooler host", pooler in out, out)
    check("and the user name gains the project reference",
          "energycam_dashboard.abcdefgh:" in out, out)
    check("the password is carried across untouched", "Simple123@" in out,
          out)

    # Without a pooler to move to, it must not pretend it has fixed
    # anything -- an IPv6-only host that looks converted is worse than one
    # that is obviously not.
    out, notes = sfc.convert(direct, None)
    check("with nowhere to move it, it says so rather than guessing",
          any("IPv6" in n for n in notes), str(notes))
    check("and leaves the string alone", "db.abcdefgh.supabase.co" in out)

    # A password with URL-meaningful characters ends the field early and
    # the result is indistinguishable from a wrong password.
    raw = ("postgresql://energycam_dashboard:p%40ss%3Aword"
           "@db.abcdefgh.supabase.co:5432/postgres")
    out, notes = sfc.convert(raw, pooler)
    check("an already-encoded password is not encoded twice",
          "p%40ss%3Aword@" in out and "%2540" not in out, out)

    plain = ("postgresql://energycam_dashboard:p@ssword"
             "@db.abcdefgh.supabase.co:5432/postgres")
    out, _ = sfc.convert(plain, pooler)
    check("and one that was never encoded is encoded once",
          out is None or "%40" in out or "p@ssword" not in out, str(out))

    already = ("postgresql://energycam_dashboard.abcdefgh:Simple123@"
               "aws-0-ap-south-1.pooler.supabase.com:5432/postgres")
    out, notes = sfc.convert(already, None)
    check("a string already in pooler form passes through unchanged",
          out == already, out)

    # The pooler needs the reference; without it the failure is, again,
    # "password refused".
    missing = ("postgresql://energycam_dashboard:Simple123@"
               "aws-0-ap-south-1.pooler.supabase.com:5432/postgres")
    _, notes = sfc.convert(missing, None)
    check("a pooler string missing the reference is called out",
          any("project reference" in n for n in notes), str(notes))


def check_why_unreachable(namespace):
    """The verdict must be specific, and must not repeat the message.

    Withholding the driver's text entirely was cautious and wrong: it
    carries the host, the user and the database name, so it cannot be
    shown -- but what it says is the only thing separating a wrong password
    from a role that was never created, and those have different answers.
    Several deploys were spent guessing between them.
    """
    why = namespace["why_unreachable"]

    cases = [
        ('connection to server at "db.abcdefgh.supabase.co", port 5432'
         ' failed: FATAL:  password authentication failed for user'
         ' "energycam_dashboard"', "pg_roles"),
        ('FATAL:  database "postgres2" does not exist', "02_roles.sql"),
        ('could not translate host name "aws-0-nowhere.pooler.supabase.com"'
         ' to address', "does not resolve"),
        ("connection timeout expired", "IPv6"),
        ("connection refused\n\tIs the server running on that host?",
         "port"),
        ('FATAL:  no pg_hba.conf entry for host "1.2.3.4"', "DB_SSLMODE"),
        # Seen on the laptop, 11 Nov, with the Wi-Fi off and only the
        # camera cable in: the page said it recognised nothing.
        ('connection to server at "aws-0-nowhere.pooler.supabase.com"'
         ' (1.2.3.4), port 5432 failed: Network is unreachable', "Wi-Fi"),
        ("could not connect: A socket operation was attempted to an"
         " unreachable network (0x00002743/10051)", "Wi-Fi"),
        ("FATAL: (EMAXCONNSESSION) max clients reached in session mode",
         "extra copies"),
        ("server closed the connection unexpectedly", "comes back"),
        ("SSL SYSCALL error: EOF detected", "comes back"),
        ("FATAL: Tenant or user not found", "role.projectref"),
    ]
    for message, wanted in cases:
        verdict = why(Exception(message))
        check("'%s...' is named, not withheld" % message[:34],
              wanted in verdict, verdict[:90])
        # The whole point: the verdict is a verdict, not an echo.
        for secret in ("abcdefgh", "energycam_dashboard", "1.2.3.4",
                       "aws-0-nowhere"):
            check("  and it does not repeat %s" % secret,
                  secret not in verdict, verdict[:90])

    masked = namespace["masked_text"]
    url = ("postgresql://energycam_dashboard.abcdefgh:s3cr%40t@"
           "aws-0-nowhere.pooler.supabase.com:5432/postgres")
    said = masked(Exception(
        'connection to server at "aws-0-nowhere.pooler.supabase.com"'
        ' (13.200.1.7), port 5432 failed: FATAL: password authentication'
        ' failed for user "energycam_dashboard.abcdefgh" s3cr@t'), url)
    for secret in ("aws-0-nowhere", "13.200.1.7", "abcdefgh",
                   "energycam_dashboard", "s3cr@t"):
        check("the shown message hides %s" % secret, secret not in said, said)
    check("and keeps what went wrong",
          "password authentication failed" in said, said)

    unknown = why(Exception("something nobody has seen before"))
    check("an unrecognised failure says so rather than guessing",
          "no cause this page recognises" in unknown)
    check("and points at where the message can safely be read",
          "office machine" in unknown)


def check_connection_hint(namespace):
    """The unreachable message has to point somewhere, without leaking.

    "Database unreachable" on its own sends somebody hunting through
    firewall rules, when the cause is nearly always one of two things that
    can be seen from the string itself. Neither hint may print any part of
    the credential: this page gets photographed.
    """
    hint = namespace["connection_hint"]

    nothing = hint("")
    check("with no connection string at all, it says so", "No connection"
          in nothing)

    example = hint("postgresql://energycam_dashboard:...@...supabase.com"
                   ":5432/postgres")
    check("an unfilled example is named as an unfilled example",
          "`...`" in example and ".env" in example)

    direct = hint("postgresql://energycam_dashboard:realpw@db.abcdefgh"
                  ".supabase.co:5432/postgres")
    check("a direct Supabase host warns about IPv6 when hosted",
          "pooler" in direct and "IPv6" in direct)

    pooled = hint("postgresql://energycam_dashboard.abcdefgh:realpw@"
                  "aws-0-ap-south-1.pooler.supabase.com:5432/postgres")
    check("a pooler string is left alone", pooled == "")

    # Nothing it returns may carry the credential it was handed.
    for text in (example, direct, pooled, nothing):
        check("the hint never repeats the connection string",
              "realpw" not in text and "abcdefgh" not in text)


def check_guard(namespace):
    """The door that has to exist before this page leaves the office WiFi.

    What is behind it is not a chart of kilowatts: it is which rooms people
    sat in, when each arrived and when they left, by department -- a record
    about identified people at work -- and the page can now be written to as
    well. On the office network that needs no door, because whoever is on
    the WiFi is already in the building. Reachable from home, it does.
    """
    guard = namespace["guard"]
    source = open("rooms_dashboard.py", encoding="utf-8").read()

    class FakeStop(Exception):
        pass

    class Fake:
        def __init__(self, typed=None):
            self.session_state, self.typed = {}, typed
            self.stopped = self.reran = False
            self.errors = []
            self.query_params = {}

        def markdown(self, *a, **k): pass
        def caption(self, *a, **k): pass
        def text_input(self, *a, **k): return self.typed
        def error(self, m): self.errors.append(m)
        def rerun(self): self.reran = True; raise FakeStop()
        def stop(self): self.stopped = True; raise FakeStop()

        # The door is a form (25 Nov: a real Enter button): the button is
        # "pressed" whenever something was typed and sent.
        def form(self, *a, **k):
            import contextlib
            return contextlib.nullcontext()

        def form_submit_button(self, *a, **k):
            self.button = a[0] if a else k.get("label")
            return self.typed is not None

        def empty(self): return self

    def run(password, typed=None, already=False, ticket=None):
        fake = Fake(typed)
        if already:
            fake.session_state["let_in"] = True
        if ticket:
            fake.query_params["k"] = ticket
        saved_st, saved_setting = namespace["st"], namespace["_setting"]
        namespace["st"] = fake
        namespace["_setting"] = lambda n: (password
                                           if n == "DASHBOARD_PASSWORD"
                                           else None)
        try:
            guard()
        except FakeStop:
            pass
        finally:
            namespace["st"] = saved_st
            namespace["_setting"] = saved_setting
        return fake

    # No password: the laptop on the office desk, where a door would only be
    # one more thing to type. Open, and openly so.
    opened = run(None)
    check("with no password set the page is open", not opened.stopped)

    # Set: nothing is drawn until the word is right.
    shut = run("hunter2")
    check("with one set, the page stops before drawing anything",
          shut.stopped)
    check("and says nothing about what was wrong", not shut.errors)
    check("the door has a button to press, not only Enter",
          "Enter" in (getattr(shut, "button", "") or ""))
    check("  and Enter still sends it (a form that submits on Enter)",
          "enter_to_submit=True" in source)
    empty = run("hunter2", typed="")
    check("pressing it with nothing typed asks for the word",
          empty.stopped and bool(empty.errors)
          and not empty.session_state.get("let_in"))

    wrong = run("hunter2", typed="letmein")
    check("a wrong word does not open it",
          wrong.stopped and not wrong.session_state.get("let_in"))
    check("and it says so", bool(wrong.errors))

    right = run("hunter2", typed="hunter2")
    check("the right word opens it",
          right.session_state.get("let_in") is True)
    check("and the page is reloaded rather than half drawn", right.reran)

    back = run("hunter2", already=True)
    check("and it is not asked for again in the same session",
          not back.stopped)

    check("the right word writes the entry ticket into the address",
          right.query_params.get("k")
          == namespace["entry_ticket"]("hunter2"))
    carried = run("hunter2", ticket=namespace["entry_ticket"]("hunter2"))
    check("a new page carrying the ticket is let in without asking",
          not carried.stopped and carried.session_state.get("let_in"))
    forged = run("hunter2", ticket="0123456789abcdef0123")
    check("a made-up ticket is not", forged.stopped)
    stale = run("newword", ticket=namespace["entry_ticket"]("hunter2"))
    check("and a ticket from the old word stops working when it changes",
          stale.stopped)
    # 17 Dec audit: a ticket runs out by itself -- this week's and last
    # week's open, one from three weeks ago does not
    import time as time_
    week = 7 * 86400
    last_wk = run("hunter2", ticket=namespace["entry_ticket"](
        "hunter2", time_.time() - week))
    check("last week's link still opens", not last_wk.stopped)
    old_wk = run("hunter2", ticket=namespace["entry_ticket"](
        "hunter2", time_.time() - 3 * week))
    check("a link three weeks old asks for the word again", old_wk.stopped)
    # ... and guessing is limited over every visitor (door_tries)
    import door_tries
    door_tries.reset()
    for _ in range(door_tries.MOST):
        run("hunter2", typed="guess")
    resting = run("hunter2", typed="hunter2")
    check("after %d wrong words even the right one waits" % door_tries.MOST,
          resting.stopped and not resting.session_state.get("let_in")
          and any("Too many" in e for e in resting.errors))
    with_link = run("hunter2", ticket=namespace["entry_ticket"]("hunter2"))
    check("while a link with the ticket still opens", not with_link.stopped)
    door_tries.reset()
    check("and after the rest the right word opens again",
          run("hunter2", typed="hunter2").session_state.get("let_in") is True)
    check("door_tries counts within its window only",
          (door_tries.wrong(0), door_tries.resting(0),
           [door_tries.wrong(10 * k) for k in range(door_tries.MOST - 2)][-1],
           door_tries.wrong(10 * door_tries.MOST), door_tries.resting(
               10 * door_tries.MOST) > 0),
          (False, 0, False, True, True))
    door_tries.reset()

    # Comparing with == leaks how much of the word was right in the time it
    # takes, which is the whole of a guessing attack.
    check("the comparison does not leak the answer in its timing",
          "hmac.compare_digest" in source)
    # The gate must run before anything draws, not after the first chart.
    check("the door is before the page, not after it",
          source.index("guard()\n") < source.index("def load_state"))


def check_quiet_night(namespace):
    """A room that changed nothing for days still has a night to draw.

    room_events records changes, so a room empty since Friday has no row at
    all inside the window the dashboard loads. The strip drew that as
    unwatched -- a grey night that says "nobody looked" over the exact hours
    this system is for. The dashboard now hands in each room's last event
    from before the window, and these checks pin the two halves: the query
    asks for that row, and day_slots draws an empty night from it.
    """
    import campus_view

    source = open("rooms_dashboard.py", encoding="utf-8").read()
    check("the history query carries the state in from before the window",
          "UNION ALL" in source and "DISTINCT ON (room) timestamp" in source)

    now = pd.Timestamp("2026-11-10 14:00", tz="UTC")
    anchor = now.normalize() - pd.Timedelta(days=3)      # before the window

    # Empty since Friday, nothing since: the whole night so far is empty.
    recent = pd.DataFrame([{"timestamp": anchor, "room": "Lobby",
                            "status": "empty", "people": 0,
                            "ac_state": None}])
    slots, first, last = campus_view.day_slots(recent, "Lobby", now)
    # 14:00 is slot 56, and the slot standing exactly at now is drawn, so
    # 57 marks are behind us and the remaining 39 are still to happen.
    drawn = [v for v in slots if v is not None]
    check("a room quiet for days still draws its night", len(drawn) == 57,
          "%d of 57 slots drawn" % len(drawn))
    check("and draws it as empty, not as occupied", set(drawn) == {0},
          str(set(drawn)))
    check("nobody arrived, so there is no first seen", first is None)
    check("the future is still left blank", slots[-1] is None)

    # Occupied when the day began: drawn as occupied, but not as an arrival.
    overnight = pd.DataFrame([{"timestamp": anchor, "room": "Data Centre",
                               "status": "occupied", "people": 2,
                               "ac_state": None}])
    slots, first, last = campus_view.day_slots(overnight, "Data Centre", now)
    check("a room occupied since before midnight is drawn occupied",
          slots[0] == 1 and slots[40] == 1)
    check("but midnight is not recorded as an arrival", first is None,
          str(first))
    check("and it still counts as last seen", last == 56, str(last))

    # The other half of the same truth. Carrying the state in says what the
    # room was doing; the heartbeat says whether anybody was there to see it.
    # Without this, a night when the laptop was shut draws as a peacefully
    # empty building -- which is the more dangerous of the two wrong answers,
    # because it looks like a measurement.
    # Beats every two minutes from 09:00 until 11:28, then nothing.
    watched = [now.normalize() + pd.Timedelta(hours=9)
               + pd.Timedelta(minutes=m) for m in range(0, 150, 2)]
    slots, first, last = campus_view.day_slots(recent, "Lobby", now, watched)
    check("hours with no heartbeat are unknown, not empty",
          all(v is None for v in slots[:36]), str(slots[:36]))
    check("and hours with one are drawn", slots[36] == 0 and slots[46] == 0,
          "%r %r" % (slots[36], slots[46]))
    check("the hours after the beats stop are unknown again",
          slots[47] is None and slots[55] is None,
          "%r %r" % (slots[47], slots[55]))

    # A slot is watched if a beat lands in it; a cycle takes over two
    # minutes, so the quarter hour just entered counts on the last beat.
    edge = [now.normalize() + pd.Timedelta(hours=13, minutes=59)]
    cover = campus_view.watched_slots(edge, now)
    check("a beat near the end of a slot also vouches for the next",
          cover[55] and cover[56], "%r %r" % (cover[55], cover[56]))
    check("and not for the rest of the day",
          not cover[0] and not cover[57], "%r %r" % (cover[0], cover[57]))
    check("no heartbeats at all means nothing is claimed",
          not any(campus_view.watched_slots([], now)))
    check("and beats of None keeps the old, database-free behaviour",
          all(campus_view.watched_slots(None, now)))

    # The curve must not invent a quiet building out of an absent loop either.
    df = pd.DataFrame([{"room": "Lobby", "zone": "First floor"}])
    inside, _ = campus_view.building_curve(recent, df, now, watched)
    check("the building curve leaves unwatched hours blank",
          inside[0] is None and inside[36] == 0,
          "%r %r" % (inside[0], inside[36]))

    # Without that carried-in row the night is unknown, which is the bug.
    bare = pd.DataFrame(columns=["timestamp", "room", "status", "people",
                                 "ac_state"])
    slots, _, _ = campus_view.day_slots(bare, "Lobby", now)
    check("with nothing carried in, the night is unknown rather than empty",
          all(v is None for v in slots))


def check_unit_off_time(namespace):
    """11 Dec: "unit off for 11h" in a cafe full since morning whose towers
    ran until 17:30 -- the line took the people's time, not the unit's."""
    print("-- \"unit off for\" is the unit's own time")
    grade, started = namespace["grade"], namespace["unit_off_started"]
    now = pd.Timestamp("2026-12-11 16:00", tz="UTC")

    def ago(mins):
        return now - pd.Timedelta(minutes=mins)

    recent = pd.DataFrame([
        {"timestamp": ago(700), "room": "Cafe", "status": "occupied",
         "people": 3, "ac_state": "on"},
        {"timestamp": ago(210), "room": "Cafe", "status": "occupied",
         "people": 13, "ac_state": "off"},
        {"timestamp": ago(20), "room": "Cafe", "status": "occupied",
         "people": 4, "ac_state": "off"},
        {"timestamp": ago(300), "room": "Den", "status": "occupied",
         "people": 2, "ac_state": None},
        {"timestamp": ago(40), "room": "Den", "status": "occupied",
         "people": 2, "ac_state": "off"},
    ])
    check("the off run starts at the first off after an on",
          started(recent, "Cafe") == ago(210), str(started(recent, "Cafe")))
    check("an unread row ends the run", started(recent, "Den") == ago(40),
          str(started(recent, "Den")))
    check("no off now, no start",
          pd.isna(started(recent.iloc[:1], "Cafe")))

    row = {"status": "occupied", "people": 4, "ac_state": "off",
           "has_unit": True, "timestamp": now, "caption": "",
           "occupied_since": ago(700), "unit_off_since": ago(210)}
    level, _, sub = grade(pd.Series(row), now)
    check("people in 11h40m, unit off 3h30m: says 3h 30m",
          level == "Cool" and "3h 30m" in sub, "%s %s" % (level, sub))
    for heat, want in ((19.8, "Green"), (24.0, "Cool"), (float("nan"), "Cool")):
        level, _, sub = grade(pd.Series(dict(row, heat=heat)), now)
        check("  a day of %s C: %s" % (heat, want), level == want,
              "%s %s" % (level, sub))
    row["unit_off_since"] = ago(10)
    level, _, sub = grade(pd.Series(row), now)
    check("unit off ten minutes: not a cool room yet", level == "Green",
          "%s %s" % (level, sub))
    row["unit_off_since"] = pd.NaT
    level, _, sub = grade(pd.Series(row), now)
    check("unit off since unknown: no claim", level == "Green",
          "%s %s" % (level, sub))


def check_rows_once():
    """Every room's rows cut out once (23 Dec) say what a room at a time says."""
    import room_facts as rf
    now = pd.Timestamp("2026-12-23 09:00", tz="UTC")
    rows = [("A", 200, "empty", "off"), ("B", 190, "occupied", None),
            ("A", 120, "occupied", "off"), ("A", 60, "occupied", "on"),
            ("B", 50, "empty", "off"), ("A", 20, "occupied", "off"),
            ("B", 10, "empty", "off")]
    df = pd.DataFrame([{"room": r, "status": s, "ac_state": u,
                        "timestamp": now - pd.Timedelta(minutes=m)}
                       for r, m, s, u in rows])
    kept = rf.room_rows(df)
    start = now - pd.Timedelta(hours=rf.STRIP_HOURS)
    same = lambda a, b: (pd.isna(a) and pd.isna(b)) or a == b
    for room in ("A", "B", "nobody"):
        m = kept.get(room, {"status": [], "ac_state": [], "timestamp": []})
        check("rows cut once, %s: its state's start" % room, same(
            rf.since_the_same(m["status"], m["timestamp"]),
            rf.run_started(df, room, now)))
        check("rows cut once, %s: its unit's off" % room, same(
            rf.off_since(m["ac_state"], m["timestamp"]),
            rf.unit_off_started(df, room)))
        check("rows cut once, %s: its strip" % room, rf.slots_of(
            m["status"], m["timestamp"], start, now)
            == rf.slot_states(df, room, now))
    check("A has been in use for two hours", rf.since_the_same(
        kept["A"]["status"], kept["A"]["timestamp"])
        == now - pd.Timedelta(minutes=120))
    text = open(os.path.join(os.path.dirname(os.path.abspath(__file__)),
                             ".streamlit", "config.toml"),
                encoding="utf-8").read()
    check("Streamlit's magic is off (a second an opening)",
          "magicEnabled = false" in text)


def check_cached_draw_nothing(source):
    """22 Dec: a decorator left behind when a function was moved made the
    whole Facility Manager tab a cached function: three error boxes on it, and
    buttons that did nothing."""
    found = []
    for f in ast.walk(ast.parse(source)):
        if not isinstance(f, ast.FunctionDef) or not any(
                "cache_data" in ast.unparse(d)
                or "cache_resource" in ast.unparse(d)
                for d in f.decorator_list):
            continue
        for part in f.body:
            for n in ast.walk(part):
                if (isinstance(n, ast.Attribute)
                        and isinstance(n.value, ast.Name)
                        and n.value.id == "st" and n.attr not in (
                            "session_state", "query_params", "secrets")):
                    found.append("%s: st.%s" % (f.name, n.attr))
    check("no cached function draws anything", not found, ", ".join(found[:5]))


def check_head_count(namespace):
    """How many people are in the campus, and what the figure is allowed to claim.

    This is the number everybody looks at first, so it is the easiest one to
    believe without reading. Three things it must never do: count the car
    park as indoors, present the last thing a stopped loop saw as "right
    now", or report a flat total when some rooms were never looked at.
    """
    parts = namespace["head_count_parts"]
    stale = namespace["STALE_AFTER_MINUTES"] + 1

    # Last night, roughly: the campus total said 35 and a dozen were inside.
    # The perimeter -- street, car parks, smoking area, plant -- is counted
    # apart and left out of the headline. Everything indoors is the office,
    # lobbies and cafe included, which is how the campus is run.
    df = pd.DataFrame([
        {"room": "Marketing", "zone": "Offices", "status": "occupied",
         "people": 4},
        {"room": "Room 18", "zone": "H offices", "status": "occupied",
         "people": 3},
        {"room": "First Floor Lobby", "zone": "Offices", "status": "occupied",
         "people": 2},
        {"room": "Prompt Cafe", "zone": "Cafe & common", "status": "occupied",
         "people": 5},
        {"room": "HR Room", "zone": "Offices", "status": "empty",
         "people": 0},
        {"room": "Solar Array", "zone": "Outside & plant",
         "status": "occupied", "people": 9},
        {"room": "H Street", "zone": "H perimeter", "status": "occupied",
         "people": 12},
    ])
    label, value, note = parts(df, 1.0)
    check("the headline counts everyone indoors", value == "14", value)
    check("and says office", label == "IN OFFICE RIGHT NOW", label)
    check("the lobby and the cafe are in it",
          "4 rooms busy" in note, note)
    check("the perimeter and the plant are counted apart",
          "21 outside, not counted" in note, note)

    quiet = pd.concat([df, pd.DataFrame([
        {"room": "Admin Room", "zone": "Offices", "status": "unknown",
         "people": None}])], ignore_index=True)
    label, value, note = parts(quiet, 1.0)
    check("an indoor room that did not answer makes the count a floor",
          value == "at least 14", value)
    check("and the page says how many did not answer",
          "1 room did not answer" in note, note)
    street = pd.concat([df, pd.DataFrame([
        {"room": "Genset Area", "zone": "H perimeter", "status": "unknown",
         "people": None}])], ignore_index=True)
    check("a silent perimeter camera says nothing about the office",
          parts(street, 1.0)[1] == "14", parts(street, 1.0)[1])

    nan = quiet.copy()
    nan.loc[nan["room"] == "Admin Room", "status"] = float("nan")
    check("a missing status counts as not answered",
          parts(nan, 1.0)[1] == "at least 14", parts(nan, 1.0)[1])

    check("a silent loop stops the figure claiming the present",
          parts(df, stale)[0] == "IN OFFICE WHEN LAST SEEN")
    check("and never having reported counts as silent",
          parts(df, None)[0] == "IN OFFICE WHEN LAST SEEN")

    none = df.copy()
    none["status"] = "empty"
    check("an empty campus reads nought, not a dash", parts(none, 1.0)[1] == "0")

    # The band renders the same three strings, so the two cannot drift.
    html = namespace["head_count"](quiet, 1.0)
    check("the band prints the headcount it was given",
          "at least 14" in html and "IN OFFICE RIGHT NOW" in html
          and "did not answer" in html)
    check("and the word people is on the page",
          ">people<" in html.replace("</span>", "<"))


def check_sections(source):
    """9 Dec: the views as six sections (nav_sections). Every view the page
    offers sits in exactly one section, Today first, and the CSS keeps its
    literal percent signs."""
    print("-- the six sections")
    import re
    import nav_sections as ns
    block = source.split("\nPRIMARY = ", 1)[1].split("\nVIEWS = ", 1)[0]
    consts = dict(re.findall(r'^(\w+_VIEW) = "([^"]+)"', source, re.M))
    offered = re.findall(r'"([^"]+)"', block) + [
        consts[c] for c in re.findall(r"\b(\w+_VIEW)\b", block)]
    offered = [v for v in dict.fromkeys(offered)
               if v not in ("campus", "Section", "Part")]
    secs = ns.sections(offered)
    placed = [v for _, _, vs in secs for v in vs]
    check("every view the page offers is in exactly one section",
          sorted(placed) == sorted(offered)
          and len(placed) == len(set(placed)) and len(offered) >= 20,
          offered)
    named = {v for _, _, vs in ns.SECTIONS for v in vs}
    stray = [v for v in offered if v not in named]
    check("none of them only by the stray rule (a section names each)",
          not stray, stray)
    check("Today first, and the page still opens on it",
          (secs[0][0], secs[0][2][0],
           'st.session_state["view"] = "Today"' in source)
          == ("Today", "Today", True), secs[0])
    check("a view keeps its name: section_of finds it, ?view= still routes",
          (ns.section_of("Savings & peak", secs),
           ns.section_of("Progress", secs), "wanted_view in VIEWS" in source)
          == ("Energy", "Presence", True))
    lean = ns.sections([v for v in offered if v not in (
        "Management Preview", "Progress", "Look at the rooms")])
    check("without the people pages (energy edition) no empty section, "
          "and no Presence", all(s[2] for s in lean)
          and "Presence" not in [s[0] for s in lean], lean)
    t = {"page": "#f4f4f1", "surface": "#fcfcfb", "sunken": "#f0efec",
         "line": "#e1e0d9", "text": "#0b0b0b", "muted": "#6b6a64",
         "ink": {"Cool": {"bg": "#edf3fa", "fg": "#184f95",
                          "bar": "#2a78d6"}}}
    css = ns.css(t)
    check("the CSS is filled in: no %( left, 100% said once, a phone's "
          "tab bar", ("%(" in css, "%%" in css, "100%" in css,
                      "position: fixed" in css) == (False, False, True, True))


def main():
    install_stubs()
    source = open("rooms_dashboard.py", encoding="utf-8").read()

    try:
        namespace = load_helpers(source)
        check("the helper half of the file imports", True)
    except Exception as e:
        check("the helper half of the file imports", False, repr(e))
        return 1

    unresolved = every_name_resolves(source, namespace)
    check("every name the file reads is bound somewhere", not unresolved,
          ", ".join(unresolved))

    late = defined_before_use(source)
    check("nothing is called above where it is defined", not late,
          "; ".join(late))
    for part in PARTS:          # 23 Dec: what was taken out of the page
        text = open(part + ".py", encoding="utf-8").read()
        bare = [n for n in every_name_resolves(text, {})
                if not n.startswith("__")]
        check("%s stands by itself: every name it reads is its own" % part,
              not bare, ", ".join(bare))
        check("%s: only the pages draw, the rules know no Streamlit" % part,
              ("import streamlit" in text) == part.endswith("_pages"))

    # The entry ticket: what lets a link through the door without asking
    # for the password again (12 Nov, "Enter campus" asked every time).
    if "entry_ticket" in namespace:
        t = namespace["entry_ticket"]
        check("a ticket is the same for the same word",
              t("word") == t("word") and len(t("word")) == 20, True)
        check("and changes with the word, so a new word voids old links",
              t("word") != t("other"), True)
        check("and does not contain the word", "word" not in t("word"), True)
    else:
        check("entry_ticket is defined", False)
    check("every link carries the ticket", '"k": current_ticket()' in source,
          True)
    # 3 Dec (Q14): a phone's curly quote or an Urdu letter in the password
    # box is a wrong word, never a traceback; and a room's second private
    # window counts on the page as it does in the loop.
    if "same_word" in namespace:
        sw = namespace["same_word"]
        try:
            got = (sw("pass’word", "password"), sw("é", "e"),
                   sw("hunter2", "hunter2"), sw("اب", "اب"))
        except TypeError as e:
            got = repr(e)
        check("a word outside ASCII is compared, not a crash", got,
              (False, False, True, True))
    else:
        check("same_word is defined", False)
    if "private_now" in namespace:
        pn = namespace["private_now"]
        at = pd.Timestamp("2026-12-03 06:30", tz="Asia/Karachi")
        check("a second private window counts; outside both does not",
              (pn("15:00,20:00,06:00,07:00", at),
               pn("15:00,20:00", at),
               pn("15:00,20:00", at.replace(hour=16)),
               pn("", at)), (True, False, True, False))
    import ledger_data as _ld
    check("rooms.yaml private hours as a list of pairs read flat",
          (_ld._flat_hours([["15:00", "20:00"], ["06:00", "07:00"]]),
           _ld._flat_hours(["15:00", "20:00"]), _ld._flat_hours(None)),
          (["15:00", "20:00", "06:00", "07:00"], ["15:00", "20:00"], []))
    check("the Rooms search echoes what was typed escaped",
          "html.escape(hunt)" in source, True)
    # 24 Dec: two weeks side by side were seven days and six (days=14 is
    # thirteen finished days and today)
    import re as _re
    asked = [int(x) for x in _re.findall(r"week_ledgers\([^)]*days=(\d+)\)",
                                         source)]
    check("two weeks are seven days, the seven before and today",
          (int(_re.search(r"^TWO_WEEKS = (\d+)", source, _re.M).group(1)),
           source.count("days=TWO_WEEKS)"), [d for d in asked if d != 8]),
          (15, 2, []))
    # 22 Dec: Camera health called the month's 240 silences "this week"
    if "unanswered" in namespace:
        at = pd.Timestamp("2026-12-01", tz="UTC")
        seen = pd.DataFrame(
            {"timestamp": [at + pd.Timedelta(days=d)
                           for d in (0, 1, 2, 9, 10, 11, 12)],
             "status": ["unknown", "empty", "unknown", "unknown", "empty",
                        "unknown", "occupied"]})
        un, end = namespace["unanswered"], at + pd.Timedelta(days=13)
        got = (un(seen, None, at, end),
               un(seen, "", at + pd.Timedelta(days=8), end))
        check("a room's silences are counted from the day asked for, and"
              " its minutes with them",
              got == ((10 * 1440.0, 3), (3 * 1440.0, 1)), repr(got))
        # 23 Dec: the gym, shut to the camera 15:00 to 20:00, stood first
        # among the broken cameras with 34 hours of the week
        k = pd.Timestamp("2026-12-21", tz="Asia/Karachi")
        gym = pd.DataFrame([
            (k + pd.Timedelta(hours=h), s) for h, s in (
                (0, "empty"), (15, "unknown"), (20.2, "empty"),
                (34, "unknown"), (36, "empty"), (38, "unknown"),
                (45, "occupied"))], columns=["timestamp", "status"])
        got = un(gym, "14:55,20:05", k, k + pd.Timedelta(days=2))
        check("private hours are no fault: only the two hours at ten, and"
              " what lies outside them on either side",
              (round(got[0]), got[1]) == (120 + 40 + 40, 2), repr(got))
        check("a room of its own hours, silent since yesterday's: nothing"
              " while they last",
              un(gym.iloc[:2], "14:55,20:05", k,
                 k + pd.Timedelta(hours=17)) == (0.0, 0))
    else:
        check("unanswered is up there to be tested", False)
    # 22 Dec: every finished day of the AC ledger is kept by itself, so a new
    # morning works out one day, not the whole fortnight
    if check("cached_past_days is up there to be tested",
             "cached_past_days" in namespace, True) is not False:
        ns = namespace
        real = {k: ns[k] for k in ("cached_past_day", "load_events_between",
                                   "load_beats", "unread_duty")}
        kept, asked = {}, []

        def past_day(day, version, unread, _rows):
            if (day, version) not in kept:
                ev, _ = _rows(pd.Timestamp(day).tz_convert("UTC"))
                kept[(day, version)] = [{"campus": c, "from": ev}
                                        for c in ("A", "B")]
            return kept[(day, version)]

        def events(start, end):
            asked.append((start.tz_convert("Asia/Karachi").day,
                          end.tz_convert("Asia/Karachi").day))
            return start
        ns.update(cached_past_day=past_day, load_events_between=events,
                  unread_duty=lambda a, b: (0.3, 22.7),
                  load_beats=lambda a, b: None)
        try:
            go = ns["cached_past_days"]
            days = [go("2026-12-0%dT00:00:00+05:00" % d, 3, c, "v")
                    for d, c in ((1, None), (1, "A"), (2, "B"))]
            check("a stretch is read once; the next day's reads its own day "
                  "only, and a campus asks for nothing more",
                  (asked, [[len(d) for d in x] for x in days],
                   {r["campus"] for d in days[2] for r in d}),
                  ([(1, 4), (4, 5)], [[2, 2, 2], [1, 1, 1], [1, 1, 1]], {"B"}))
        finally:
            ns.update(real)
    # 3 Dec: the energy-only edition (DISRUPT_EDITION=energy): no people
    # pages, no attendance machines, no departments' hours
    check("the energy edition leaves out the people pages and both "
          "attendance sources",
          ('EDITION = str(_setting("DISRUPT_EDITION")' in source,
           '("Management Preview", "Progress", "Look at the rooms")' in source,
           "PRIMARY = [v for v in PRIMARY if v not in PEOPLE_VIEWS]" in source,
           source.count("return None if ENERGY_ONLY else prv.present_now(")
           + source.count('if ENERGY_ONLY and what != "arrivals":\n'
                          "        return {}")),
          (True, True, True, 2))

    # 12 Nov, Shamroze, One room's strip: one person red, more greener, the
    # count each hour above it, a 12-hour clock every hour below.
    if "people_strip" in namespace:
        hc = namespace["headcount_colour"]
        check("one person is red, seven are dark green, all different",
              len({hc(1, "light"), hc(3, "light"), hc(5, "light"),
                   hc(9, "light")}) == 4 and hc(1, "light") == "#e5484d",
              True)
        mid = pd.Timestamp("2026-11-12", tz="Asia/Karachi").tz_convert("UTC")
        ev = pd.DataFrame([
            {"timestamp": mid + pd.Timedelta(hours=9), "room": "R",
             "status": "occupied", "people": 1},
            {"timestamp": mid + pd.Timedelta(hours=10), "room": "R",
             "status": "occupied", "people": 5},
            {"timestamp": mid + pd.Timedelta(hours=11), "room": "R",
             "status": "empty", "people": 0}])
        slots = namespace["slot_people"](ev, "R", mid + pd.Timedelta(hours=12),
                                         144, mid)
        check("before anybody was written: not watched",
              slots[0] is None, True)
        check("9 to 10 one person, 10 to 11 five, then empty",
              (slots[9 * 12], slots[10 * 12], slots[11 * 12]) == (1, 5, 0),
              True)
        namespace["use_theme"]("light")
        html = namespace["people_strip"](slots, mid, "light")
        check("each hour's most people is written above the strip",
              ">1</span>" in html and ">5</span>" in html, True)
        check("the clock is 12-hour, every hour",
              ">12am<" in html and ">9<" in html and ">11<" in html, True)
        check("and a key says what the colours mean",
              "1 person" in html and "7+" in html and "not watched" in html,
              True)
        # The whole day, not a line that stops at now.
        day = namespace["slot_people"](ev, "R", mid + pd.Timedelta(hours=12),
                                       288, mid, mid + pd.Timedelta(days=1))
        check("the strip runs the whole day: 288 slots, the rest not yet",
              (len(day), day[11 * 12], day[13 * 12], day[-1]),
              (288, 0, "later", "later"))
        full = namespace["people_strip"](day, mid, "light")
        check("and marks now and what is still to come",
              "<title>now</title>" in full and "not yet" in full, True)
        namespace["use_theme"]("dark")
    else:
        check("people_strip is defined", False)

    # Each unit's size, from the 140-H survey of 12 Nov.
    if "unit_rating" in namespace:
        rate = namespace["unit_rating"]
        site = {"unit_kw": 1.2, "kw_per_ton": 1.0}
        kw, load = rate({"ac_tons": [1.5, 1.5, 1, 1]}, site)
        check("Room 17's four units are five tons, five kW",
              round(kw * 4, 2) == 5.0 and round(load, 2) == round(5 / 1.2, 2),
              (kw, load))
        kw, load = rate({"ac_tons": 2, "ac_count": 6}, site)
        check("six 2-ton towers are twelve kW",
              round(kw, 2) == 2.0 and round(load * 1.2, 2) == 12.0,
              (kw, load))
        kw, load = rate({"ac_count": 3}, site)
        check("units of no stated size are the typical one",
              kw == 1.2 and load == 3.0, (kw, load))
        check("a list of sizes is the count",
              namespace["unit_count"]({"ac_tons": [2, 2, 2],
                                       "ac_count": 9}), 3)
    else:
        check("unit_rating is defined", False)

    # 140-H's AC survey (Shamroze, 12 Nov): 57 units, 74.5 tons, by size
    # 39 x 1, 3 x 1.5, 13 x 2, 2 x 2.5 -- plus IT Head Room's one 1.5 t
    # unit, which the survey list left out (Shamroze, from the room, the
    # same afternoon): 58 units, 76 tons. Every room with a unit carries its
    # sizes, and with the units no camera watches they add up to that.
    import collections
    import yaml
    cfg = yaml.safe_load(open("rooms.yaml", encoding="utf-8"))
    recs = cfg["recorders"]
    sizes, bare = collections.Counter(), []
    for r in cfg["rooms"]:
        first = (r["cameras"][0]["recorder"] if r.get("cameras")
                 else r["recorder"])
        if recs[first].get("campus") != "140-H" or r.get("ac") not in (
                "visible", "hidden"):
            continue
        if isinstance(r.get("ac_tons"), list):
            sizes.update(float(t) for t in r["ac_tons"])
        else:
            bare.append(r["name"])
    for item in cfg.get("unwatched_units") or []:
        if item.get("campus") == "140-H":
            sizes.update(float(t) for t in item["ac_tons"])
    check("every 140-H room with a unit lists its units' sizes", not bare,
          bare)
    check("140-H adds up to the survey and IT Head Room: 58 units, 76 tons",
          (sum(sizes.values()), sum(k * v for k, v in sizes.items())),
          (58, 76.0))
    check("  and by size", dict(sizes), {1.0: 39, 1.5: 4, 2.0: 13, 2.5: 2})

    # 23 Dec: the rooms' own rules live in room_facts.py; six helpers of
    # designs long gone, which nothing called, were taken out
    wanted = ["figure_row", "money", "hour_pattern", "pattern_row",
              "settles_at", "day_calendar", "status_row", "ac_pill",
              "wordmark", "grade", "show_room_day", "show_arrivals",
              "show_cameras", "show_stills", "show_numbers", "head_count",
              "head_count_parts"]
    parts = source + open("room_facts.py", encoding="utf-8").read()
    missing = [n for n in wanted if "def %s(" % n not in parts]
    check("every view and helper is still here", not missing,
          ", ".join(missing))

    check_requirements()
    check_no_shadowing()
    check_places()
    check_secrets_for_cloud()
    check_why_unreachable(namespace)
    check_connection_hint(namespace)
    check_guard(namespace)
    spell = namespace["spell"]
    # The heartbeat is written at 140-H; this page may run elsewhere, so
    # the two clocks differ by a minute or so and the age can come out
    # negative. "reported -1 min ago" reads as a broken badge.
    check("a clock a minute apart does not report the future",
          spell(-1) == "under a min", spell(-1))
    check("nor does a dead heat", spell(0) == "under a min", spell(0))
    check("an ordinary age still reads normally", spell(7) == "7 min", spell(7))
    check("and so does a long one", spell(185) == "3h 05m", spell(185))
    check("no reading at all is still a dash", spell(None) == "\u2014",
          spell(None))

    check_quiet_night(namespace)
    check_cached_draw_nothing(source)
    check_head_count(namespace)
    check_unit_off_time(namespace)

    # Both palettes have to carry every key, or a theme switch dies on a
    # KeyError the first time somebody picks the other one.
    themes = namespace["THEMES"]
    keys = {name: set(t) for name, t in themes.items()}
    check("both palettes carry the same keys",
          keys["dark"] == keys["light"],
          str(keys["dark"] ^ keys["light"]))
    levels = {name: set(t["ink"]) for name, t in themes.items()}
    check("both palettes carry the same levels",
          levels["dark"] == levels["light"],
          str(levels["dark"] ^ levels["light"]))

    # And every level the grader can return must exist in the palette.
    produced = {"Red", "Amber", "Green", "Cool", "Fault"}
    check("every level the grader returns has a colour",
          produced <= levels["dark"], str(produced - levels["dark"]))
    check("every level has a place in the sort order",
          produced <= set(namespace["RANK"]),
          str(produced - set(namespace["RANK"])))

    # A room can be drawn in either theme without raising.
    rooms = namespace["load_rooms_config"]()
    now = pd.Timestamp("2026-11-06 13:00", tz="UTC")
    for mode in ("dark", "light"):
        namespace["use_theme"](mode)
        try:
            for level in produced:
                row = rooms.iloc[0].to_dict()
                row.update(dict(status="empty", people=0, ac_state=None,
                                level=level, headline="Empty 14 min",
                                sub="", age="1 min ago",
                                slots=["empty"] * 96, empty_since=now,
                                occupied_since=pd.NaT, timestamp=now,
                                empty_after=45))
                namespace["status_row"](pd.Series(row))
                namespace["ac_pill"](pd.Series(row))
            namespace["wordmark"](mode)
            check("a room draws in %s" % mode, True)
        except Exception as e:
            check("a room draws in %s" % mode, False, repr(e))

    print("-- the campus view builds from real-shaped data")
    # The layout was settled from mock-ups; what has to be checked is the
    # join between the database and that layout. A page that silently grades
    # every room the same looks perfectly fine and says nothing.
    import json

    import campus_view

    now = pd.Timestamp("2026-11-05 20:15", tz="UTC")

    def ago(mins):
        return now - pd.Timedelta(minutes=mins)

    spec = [
        ("Marketing",   True,  True,  "empty",    0, 74,  "on"),
        ("Wellows",     True,  True,  "empty",    0, 96,  "off"),
        ("AutoOS",      True,  True,  "empty",    0, 130, "off"),
        ("Admin Room",  True,  True,  "occupied", 2, 0,   "on"),
        ("Old Finance", True,  True,  "occupied", 1, 0,   "off"),
        ("Board Room",  True,  True,  "empty",    0, 43,  None),
        ("UPS Room",    True,  False, "empty",    0, 200, "on"),
        ("H Stairs",    False, True,  "occupied", 1, 0,   None),
        ("P2 Parking",  False, True,  "empty",    0, 88,  None),
        ("Dead Camera", False, True,  "unknown",  0, 0,   None),
    ]
    df = pd.DataFrame([{
        "room": r, "zone": "Offices", "campus": "140-H", "has_unit": u,
        "alerts": a,
        "caption": "unit in frame" if u else "nothing to switch off",
        "ac": "visible" if u else "none",
        "empty_after": 45 if u else None,
        "status": s, "people": p,
        "empty_since": None if s != "empty" else ago(e),
        "ac_state": ac, "timestamp": ago(1),
        "occupied_since": ago(30) if s == "occupied" else None,
    } for r, u, a, s, p, e, ac in spec])

    # Wellows was seen running after it emptied and off later: somebody went.
    # AutoOS was off the whole time, so nobody did, and it must not be
    # credited with a visit that never happened.
    ev = []
    for r, u, a, s, p, e, ac in spec:
        if r == "Wellows":
            ev += [{"timestamp": ago(96), "room": r, "status": "empty",
                    "people": 0, "ac_state": "on"},
                   {"timestamp": ago(23), "room": r, "status": "empty",
                    "people": 0, "ac_state": "off"}]
        elif r == "AutoOS":
            ev += [{"timestamp": ago(130), "room": r, "status": "empty",
                    "people": 0, "ac_state": "off"}]
        else:
            ev += [{"timestamp": ago(max(e, 1) if s == "empty" else 240),
                    "room": r, "status": s, "people": p, "ac_state": ac}]
    recent = pd.DataFrame(ev)
    recent["timestamp"] = pd.to_datetime(recent["timestamp"], utc=True)

    rows = campus_view.rows(df, recent, now, namespace["grade"], namespace["spell"],
                            namespace["minutes_since"], None)
    by = {r["name"]: r for r in rows}
    check("every room comes through", len(rows) == len(spec))
    check("empty and cooling wants doing", by["Marketing"]["grade"] == "act")
    check("somebody went and switched Wellows off",
       by["Wellows"]["grade"] == "sorted")
    check("and the note says when",
       bool(by["Wellows"]["note"]) and "switched off" in by["Wellows"]["note"])
    check("a unit off all along is not credited with a visit",
       by["AutoOS"]["grade"] == "good" and by["AutoOS"]["note"] is None)
    check("a room in use is not flagged", by["Admin Room"]["grade"] == "busy")
    check("sitting with the unit off is a comfort problem",
       by["Old Finance"]["grade"] == "cold")
    check("an uncalibrated unit is unknown, not off",
       by["Board Room"]["grade"] == "unknown")
    # The distinction that matters: a camera that did not answer is not a
    # unit nobody has calibrated. Conflating them hides a dead camera behind
    # a sentence about air conditioners, and sends somebody to a room when
    # what needs looking at is a recorder.
    check("a room no camera answered for is silent, not unknown",
       by["Dead Camera"]["grade"] == "silent")
    check("and it is not reported as empty",
       by["Dead Camera"]["state"] == "unknown")
    check("a room cooled on purpose is never flagged",
       by["UPS Room"]["grade"] == "onpurpose")

    # Asked for twice: a room with no unit carries no air conditioner
    # anywhere on the page, not even a question mark.
    for name in ("H Stairs", "P2 Parking", "Dead Camera"):
        check("%s: no unit, no AC state" % name,
           by[name]["unit"] is False and by[name]["ac"] is None)
    check("and no such room is graded as a unit",
       {by[n]["grade"] for n in ("H Stairs", "P2 Parking")}
       <= {"busy", "watch"})

    # 96 marks, not 64: the strip runs midnight to midnight now. The count
    # is taken from the module rather than written out, so that moving the
    # window again cannot leave this check passing against the old day.
    want = ((campus_view.DAY_END_HOUR - campus_view.DAY_START_HOUR) * 60
            // campus_view.SLOT_MINUTES)
    check("the day strip has one mark per quarter hour, all day",
       len(by["Marketing"]["slots"]) == want == 96,
       "%d marks, wanted %d" % (len(by["Marketing"]["slots"]), want))
    check("first seen never comes after last seen",
       all(r["first"] is None or r["last"] is None or r["first"] <= r["last"]
           for r in rows))

    html = campus_view.page(rows, {"campus": "140-H", "live": "live",
                                   "healthy": True, "stake": "Rs 0",
                                   "stake_label": "x", "saved": "Rs 0",
                                   "saved_label": "y", "when": "now"})
    check("no placeholder is left in the page",
       "__DATA__" not in html and "__BANNER__" not in html)
    check("and its data is valid JSON",
       bool(json.loads(html.split("const PAGE = ", 1)[1]
                       .split(";\nconst ROOMS", 1)[0].replace("<\\/", "</"))))

    check_sections(source)
    check_rows_once()

    print()
    if FAILURES:
        print("%d FAILURE(S): %s" % (len(FAILURES), ", ".join(FAILURES)))
        return 1
    print("all checks passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
