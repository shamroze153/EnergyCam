"""What an AC left on costs through the evening and the night, by the clock.

The rates and hours of night_mail.py, in a file of their own since 22 Dec:
the CEO's screen wants them on the hosted page too, where there is no OpenCV,
which the night mail's pictures need. Pure: the clock and rooms.yaml's
assumptions, nothing else.
"""
from datetime import time as dtime, timedelta

MORNING = dtime(10, 0)          # the window ends when the office is in


def _clock(s, default):
    try:
        h, m = str(s).split(":")
        return dtime(int(h), int(m))
    except (ValueError, AttributeError):
        return default


def window_start(assumptions):
    return _clock((assumptions or {}).get("peak_start"), dtime(18, 30))


def in_window(now, assumptions=None):
    """From the evening's peak until 10:00."""
    t = now.time()
    return t >= window_start(assumptions) or t < MORNING


def rate_at(t, assumptions=None):
    """Rs a unit at clock time t: the peak rate inside peak_start-peak_end,
    else the off-peak tariff."""
    a = assumptions or {}
    off = float(a.get("tariff_rs_per_kwh", 67) or 67)
    peak = float(a.get("peak_rs_per_kwh", off) or off)
    start = _clock(a.get("peak_start"), dtime(18, 30))
    end = _clock(a.get("peak_end"), dtime(22, 30))
    return peak if start <= t.time() < end else off


def is_peak(t, assumptions=None):
    a = assumptions or {}
    return rate_at(t, a) != float(a.get("tariff_rs_per_kwh", 67) or 67)


def until_morning(now):
    """10:00 next: today's if before it, else tomorrow's."""
    m = now.replace(hour=MORNING.hour, minute=MORNING.minute, second=0,
                    microsecond=0)
    return m if now < m else m + timedelta(days=1)


def cost(kw, start, end, assumptions=None, step=15):
    """Rupees of kw x ac_duty from start to end, a quarter hour at a time,
    each at its own rate."""
    duty = float((assumptions or {}).get("ac_duty", 1) or 1)
    total, t = 0.0, start
    while t < end:
        nxt = min(end, t + timedelta(minutes=step))
        total += kw * duty * rate_at(t, assumptions) * \
            (nxt - t).total_seconds() / 3600.0
        t = nxt
    return total
