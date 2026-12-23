"""While one board is made, each file is looked at once.

A board asks of the same few files, for each of 162 people, whether they have
changed since: ten thousand small questions to the disk, and on this laptop
the antivirus answers each of them -- a third of the board's time (23 Dec).
Inside look() the first answer stands until the board is done, so everybody
on it is worked out from the same state of the files too: the loop goes on
writing the day's while the board is made.

    with one_look.look():
        ...
    stat(path)        os.stat, or None where there is no such file
    kept(key, make)   make()'s result, once a look

Outside look() nothing is kept: each asking goes to the disk, as before. Each
thread has its own.
"""
import functools
import os
import threading
from contextlib import contextmanager

_look = threading.local()


@contextmanager
def look():
    """What is asked inside is asked once. One inside another is the same."""
    if on():
        yield
        return
    _look.kept = {}
    try:
        yield
    finally:
        _look.kept = None


def looked(fn):
    """fn, all of it inside one look: @one_look.looked."""
    @functools.wraps(fn)
    def inside(*args, **kwargs):
        with look():
            return fn(*args, **kwargs)
    return inside


def on():
    """True inside look()."""
    return getattr(_look, "kept", None) is not None


def kept(key, make):
    """make(), or what it gave this look. The very thing, not a copy: whoever
    asks does not change it."""
    have = getattr(_look, "kept", None)
    if have is None:
        return make()
    if key not in have:
        have[key] = make()
    return have[key]


def _stat(path):
    try:
        return os.stat(path)
    except OSError:
        return None


def stat(path):
    return kept(("stat", path), lambda: _stat(path))


def there(path):
    return stat(path) is not None
