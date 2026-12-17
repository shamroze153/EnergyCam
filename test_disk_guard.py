"""Checks for disk_guard: what it removes, what it keeps, when it mails."""
import os
import tempfile
import time

import disk_guard


def check(cond, what):
    if not cond:
        raise SystemExit("FAILED: " + what)


def test_tidy():
    now = time.time()
    with tempfile.TemporaryDirectory() as d:
        temp = os.path.join(d, "Temp")
        os.makedirs(os.path.join(temp, "claude"))
        os.makedirs(os.path.join(temp, "sub"))
        old, new = os.path.join(temp, "sub", "old.tmp"), os.path.join(temp, "new.tmp")
        mine = os.path.join(temp, "claude", "old.png")
        for p in (old, new, mine):
            with open(p, "wb") as f:
                f.write(b"x" * 1000)
        for p in (old, mine):
            os.utime(p, (now - 10 * 86400, now - 10 * 86400))
        cache = os.path.join(d, "pipcache")
        os.makedirs(cache)
        with open(os.path.join(cache, "wheel"), "wb") as f:
            f.write(b"y" * 500)
        root = os.path.join(d, "project")
        os.makedirs(os.path.join(root, "field_audit_1"))
        for z in ("field_audit_1.zip", "field_audit_2.zip"):
            with open(os.path.join(root, z), "wb") as f:
                f.write(b"z" * 100)
        freed = disk_guard.tidy([(temp, 7, ("claude",)), (cache, 0, ())],
                                root=root, clock=lambda: now)
        check(not os.path.exists(old), "an old Temp file is removed")
        check(os.path.exists(new), "a new Temp file is kept")
        check(os.path.exists(mine), "Claude's folder in Temp is left alone")
        check(not os.listdir(cache), "pip's cache is emptied")
        check(not os.path.exists(os.path.join(root, "field_audit_1.zip")),
              "a zip whose folder is beside it goes")
        check(os.path.exists(os.path.join(root, "field_audit_2.zip")),
              "a zip without its folder stays")
        check(freed == 1000 + 500 + 100, "freed bytes add up: %d" % freed)


def test_step():
    calls = []
    state = {"tidied": 0.0, "told": 0.0}
    free = iter([20.0])
    check(disk_guard.step(free=lambda: next(free), clean=lambda: calls.append(1) or 0,
                          clock=lambda: 1e6, state=state) is None, "plenty: nothing")
    check(not calls, "plenty: no tidying")
    frees = iter([10.0, 12.0])
    check(disk_guard.step(free=lambda: next(frees), clean=lambda: calls.append(1) or 0,
                          clock=lambda: 1e6, state=state) is None, "low: tidy, no mail")
    check(calls == [1], "low: tidied once")
    frees = iter([3.0, 3.5])
    told = disk_guard.step(free=lambda: next(frees), clean=lambda: 0,
                           clock=lambda: 1e6 + 7200, state=state)
    check(told and "3.5 GB" in told[0], "very low after tidying: a mail")
    check(disk_guard.step(free=lambda: 3.0, clean=lambda: 0,
                          clock=lambda: 1e6 + 9000, state=state) is None,
          "no second mail within the cooldown, no second tidy within the hour")


if __name__ == "__main__":
    test_tidy()
    test_step()
    print("all checks passed")
