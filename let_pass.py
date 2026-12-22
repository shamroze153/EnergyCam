"""What went wrong and was let pass, written down.

The loop never stops for a part that fails: seventy places catch whatever
comes and carry on. That is right -- and it hid things. On 23 Dec "Who sits
where" turned out to have failed on every visit for weeks, and nobody could
have known. So each of those places now calls note() first, and what it
caught is a line in let_pass.csv (this laptop only, git-ignored):

    when, program, file, line, function, kind, times, message

The first time at once, the same again at most once an hour with how often it
came. A file that is not there yet is no failure. A message with an address or
a password in it is not written. The AI Facility Manager says so when the same
place keeps failing (keeps).

    python let_pass.py              the last day's, the most often first
"""
import csv
import os
import sys
import threading
import time
from datetime import datetime, timedelta

FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                    "let_pass.csv")
FIELDS = ["when", "program", "file", "line", "function", "kind", "times",
          "message"]
EVERY = 3600.0           # the same place and kind again: once an hour
BIGGEST = 512 * 1024     # bytes; past it the older half goes
KEEPS = 3                # different hours of a day: it keeps failing
SECRET = ("://", "passw", "pwd=", "token", "secret", "user=", "@")

_said = {}               # (file, line, kind) -> [when last written, since]
_lock = threading.Lock()


def safe(text):
    """The message in one line, or that it was left out."""
    text = " ".join(str(text).split())
    if any(w in text.lower() for w in SECRET):
        return "(left out: an address or a key in it)"
    return text[:160]


def place(tb, here):
    """(file, line, function) of our own code nearest to the failure."""
    got = ("?", 0, "?")
    while tb is not None:
        code = tb.tb_frame.f_code
        if os.path.dirname(os.path.abspath(code.co_filename)) == here:
            got = (os.path.basename(code.co_filename), tb.tb_lineno,
                   code.co_name)
        tb = tb.tb_next
    return got


def note(path=None, now=None):
    """First thing in an `except` that carries on: what was caught, kept.
    Never raises, whatever happens; says whether it wrote a line."""
    try:
        kind, e, tb = sys.exc_info()
        if kind is None or issubclass(kind, FileNotFoundError):
            return False
        program = os.path.basename(sys.argv[0] or "?")
        if path is None and program.startswith("test_"):
            return False                 # a test fails things on purpose
        f, line, name = place(tb, os.path.dirname(os.path.abspath(__file__)))
        key, now = (f, line, kind.__name__), now or time.time()
        with _lock:
            last = _said.get(key)
            if last and now - last[0] < EVERY:
                last[1] += 1
                return False
            times = (last[1] if last else 0) + 1
            _said[key] = [now, 0]
            _write(path or FILE, [
                datetime.fromtimestamp(now).strftime("%Y-%m-%d %H:%M:%S"),
                program, f, line, name, kind.__name__, times, safe(e)])
        return True
    except Exception:                                       # noqa: BLE001
        return False


def _write(path, row):
    new = not os.path.exists(path)
    if not new and os.path.getsize(path) > BIGGEST:
        with open(path, encoding="utf-8", newline="") as fh:
            lines = fh.readlines()
        with open(path, "w", encoding="utf-8", newline="") as fh:
            fh.writelines(lines[:1] + lines[len(lines) // 2:])
    with open(path, "a", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh)
        if new:
            w.writerow(FIELDS)
        w.writerow(row)


def load(path=None):
    """Every line kept, or none (the hosted page has no such file)."""
    try:
        with open(path or FILE, encoding="utf-8", newline="") as fh:
            return list(csv.DictReader(fh))
    except (OSError, ValueError, csv.Error):
        return []


def last_day(rows, now, hours=24):
    """[{file, function, line, kind, message, times, hours, last}] of the
    last day, one for each place and kind, the most often first."""
    since = (now - timedelta(hours=hours)).strftime("%Y-%m-%d %H:%M:%S")
    till = (now + timedelta(minutes=5)).strftime("%Y-%m-%d %H:%M:%S")
    out = {}
    for r in rows or []:
        when = r.get("when") or ""
        if not since <= when <= till:
            continue
        g = out.setdefault((r.get("file"), r.get("function"), r.get("kind")), {
            "file": r.get("file"), "function": r.get("function"),
            "kind": r.get("kind"), "times": 0, "hours": set(), "last": ""})
        try:
            g["times"] += int(r.get("times") or 1)
        except ValueError:
            g["times"] += 1
        g["hours"].add(when[:13])
        if when >= g["last"]:
            g.update(last=when, line=r.get("line"), message=r.get("message"))
    got = [dict(g, hours=len(g["hours"])) for g in out.values()]
    return sorted(got, key=lambda g: (-g["times"], g["file"] or ""))


def keeps(rows, now, least=KEEPS):
    """Those that failed in `least` different hours of the last day."""
    return [g for g in last_day(rows, now) if g["hours"] >= least]


if __name__ == "__main__":
    today = last_day(load(), datetime.now())
    for g in today:
        print("%4d times in %2d hours, last %s  %s %s (line %s): %s, %s" % (
            g["times"], g["hours"], g["last"][11:16], g["file"],
            g["function"], g["line"], g["kind"], g["message"]))
    print("%d kinds of failure let pass in the last day" % len(today))