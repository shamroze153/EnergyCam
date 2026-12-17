"""Wrong passwords at the page's doors, counted over every visitor (17 Dec).

The 17 Dec audit: the doors (the front door, Progress, Management, the
FM and WhatsApp doors) compared the word safely (hmac.compare_digest) but
let anybody try words without end -- a script could guess at the hosted
page all day. Now MOST wrong words within WINDOW seconds, from whoever,
rest every door for REST seconds; the right word is not taken while they
rest either, so a guesser learns nothing. A link that already carries the
entry ticket is not a door and still opens.

Kept in an imported module, not in rooms_dashboard.py: Streamlit runs the
page script afresh on every click, so its own globals would forget; an
imported module lives for the whole server, across visitors. Pure.
"""
import threading
import time

WINDOW = 600      # ten minutes
MOST = 10         # wrong words in the window before the doors rest
REST = 300        # five minutes

_lock = threading.Lock()
_wrong = []
_until = [0.0]


def resting(now=None):
    """Whole seconds before the doors take a word again; 0 when open."""
    now = time.time() if now is None else now
    return max(0, int(round(_until[0] - now)))


def wrong(now=None):
    """Count one wrong word. True when this one sets the doors resting."""
    now = time.time() if now is None else now
    with _lock:
        _wrong[:] = [t for t in _wrong if now - t < WINDOW] + [now]
        if len(_wrong) >= MOST:
            _until[0] = now + REST
            del _wrong[:]
            return True
    return False


def reset():
    with _lock:
        del _wrong[:]
        _until[0] = 0.0
