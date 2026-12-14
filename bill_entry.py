"""A paper electricity bill, typed on the Energy tab (9 Dec, Shamroze: "bill
ka option ... kaun si rate, kitne rupay, kitne units, kaun si tareekh se
kaun si tareekh tak ... bill ke peeche bhi ... Claude na ho to bhi bill
daal sakun").

Pure: no Streamlit, no database. The page (rooms_dashboard.bill_form) and
log_meter's command line write the same `meter_bills` row: meter, the
period, units, amount. What the table has no column for -- the tariff, the
peak and off-peak units, the MDI (the month's highest kW) -- goes at the
head of the row's `note` in one fixed shape, which `parse_note` reads back:

    tariff A-2(c) | peak 1200 units | off-peak 5400 units | MDI 45 kW | ...

The back of a KE bill lists the last twelve months' units and rupees: those
go in as one calendar-month row each (the table's months are calendar
months already, 1st to the last day).
"""
import calendar
import re
from datetime import date, timedelta

KEYS = (("tariff", "tariff %s", r"tariff ([^|]+?)"),
        ("peak", "peak %s units", r"peak ([\d.,]+) units"),
        ("offpeak", "off-peak %s units", r"off-peak ([\d.,]+) units"),
        ("mdi", "MDI %s kW", r"MDI ([\d.,]+) kW"))
SEP = " | "
RATE_LOW, RATE_HIGH = 20.0, 150.0      # Rs a unit: outside this, a typo?


def _num(x):
    try:
        v = float(str(x).replace(",", "").strip())
    except (TypeError, ValueError):
        return None
    return v if v == v else None


def _fmt(v):
    v = _num(v)
    if v is None:
        return None
    return ("%d" % v) if v == int(v) else ("%g" % v)


def compose_note(tariff=None, peak=None, offpeak=None, mdi=None, note=None):
    """The row's note: the fixed fields first (only those given), then the
    free note. '' when nothing."""
    parts = []
    for (key, shape, _), v in zip(KEYS, (tariff, peak, offpeak, mdi)):
        if key == "tariff":
            v = re.sub(r"\s+", " ", str(v or "").replace("|", "/")).strip()
            if v:
                parts.append(shape % v)
        else:
            v = _fmt(v)
            if v is not None:
                parts.append(shape % v)
    free = str(note or "").strip()
    if free:
        parts.append(free)
    return SEP.join(parts)


def parse_note(note):
    """{"tariff", "peak", "offpeak", "mdi", "note"} from a row's note --
    missing fields None; a note written before 9 Dec is all "note"."""
    out = {k: None for k, _, _ in KEYS}
    rest = []
    for part in str(note or "").split(SEP):
        part = part.strip()
        if not part:
            continue
        for key, _, pat in KEYS:
            m = re.fullmatch(pat, part)
            if m and out[key] is None:
                out[key] = (m.group(1).strip() if key == "tariff"
                            else _num(m.group(1)))
                break
        else:
            rest.append(part)
    out["note"] = SEP.join(rest)
    return out


def month_period(year, month):
    """(1st, last day) of a calendar month."""
    return (date(year, month, 1),
            date(year, month, calendar.monthrange(year, month)[1]))


def last_month(today):
    """The calendar month before `today`'s: the bill that usually comes."""
    y, m = (today.year, today.month - 1) if today.month > 1 \
        else (today.year - 1, 12)
    return month_period(y, m)


def _day(d):
    """A plain date from a date, a datetime or a pandas Timestamp."""
    return d.date() if hasattr(d, "hour") else d


def guess_period(daily, units, year, month, lengths=range(28, 34),
                 cover=0.8, tol=0.08):
    """14 Dec (Shamroze: "bill daalun to wo khud hi adjust kar le ke itna
    aaya to is tareekh se is tareekh tak aaya hoga" -- he does not know
    K-Electric's reading days, the 7th, the 13th or the 14th): the dates a
    bill of `units` most likely covers, from the meter's own daily units.

    daily: {date: units that day} for one meter (None / NaN where not read).
    The bill is for `month`: the window's middle falls in that month. Every
    window of 28-33 days with 80%+ of its days read is summed (an unread day
    at the window's own mean) and the closest to `units` wins, if within 8%.
    Returns {"start", "end", "units" (the readings' sum), "off" (fraction),
    "read" (share of days read)} or None."""
    units = _num(units)
    if not units or units <= 0 or not daily:
        return None
    vals = {}
    for d, v in daily.items():
        try:
            v = float(v)
        except (TypeError, ValueError):
            continue
        if v == v and v >= 0:
            vals[_day(d)] = v
    if not vals:
        return None
    m0, m1 = month_period(year, month)
    best = None
    for n in lengths:
        # every start whose window's middle lies in the month
        s = m0 - timedelta(days=n // 2)
        while s + timedelta(days=n // 2) <= m1:
            days = [s + timedelta(days=i) for i in range(n)]
            got = [vals[d] for d in days if d in vals]
            if len(got) >= cover * n:
                total = sum(got) + (n - len(got)) * (sum(got) / len(got))
                off = abs(total - units) / units
                key = (round(off, 3), abs(n - 30.5))
                if best is None or key < best[0]:
                    best = (key, {"start": days[0], "end": days[-1],
                                  "units": total, "off": off,
                                  "read": len(got) / n})
            s += timedelta(days=1)
    return best[1] if best and best[1]["off"] <= tol else None


def bill_day_from(bills):
    """The day K-Electric's cycle starts, from the latest bill whose dates
    are not a calendar month (dates typed off the bill, or worked out by
    guess_period): its end + 1 day. None while every bill is a calendar
    month (the back of the bill's rows) -- then the page keeps its own."""
    best = None
    for b in bills or []:
        s, e = b.get("period_start"), b.get("period_end")
        if not s or not e:
            continue
        s, e = _day(s), _day(e)
        if (s.day, e) == (1, month_period(e.year, e.month)[1]):
            continue
        if best is None or e > best:
            best = e
    return (best + timedelta(days=1)).day if best else None


def check_bill(start, end, units, amount, peak=None, offpeak=None,
               existing=()):
    """(errors, warnings) for one bill. errors stop the save; warnings are
    said and the save goes ahead. `existing`: (start, end) of the meter's
    bills already in the table."""
    errors, warns = [], []
    units, amount = _num(units), _num(amount)
    if not start or not end:
        errors.append("Give both dates: from and to.")
    elif end <= start:
        errors.append("The 'to' date must be after the 'from' date.")
    else:
        days = (end - start).days + 1
        if not 25 <= days <= 35:
            warns.append("The bill covers %d days; a month is 28-31." % days)
    if units is None or units <= 0:
        errors.append("Units must be a number above zero.")
    if amount is None or amount <= 0:
        errors.append("Rupees must be a number above zero.")
    if not errors:
        rate = amount / units
        if not RATE_LOW <= rate <= RATE_HIGH:
            warns.append("That is Rs %.1f a unit -- check the units and the "
                         "rupees (a KE bill is usually Rs %d-%d)."
                         % (rate, RATE_LOW, RATE_HIGH))
        p, o = _num(peak), _num(offpeak)
        if p is not None and o is not None and units \
                and abs(p + o - units) > max(2.0, 0.02 * units):
            warns.append("Peak + off-peak = %s units, the bill says %s."
                         % (format(int(round(p + o)), ","),
                            format(int(round(units)), ",")))
        if start and end and (start, end) in set(existing or ()):
            warns.append("This meter already has a bill for these dates: "
                         "saving replaces it.")
    return errors, warns


def back_rows(rows):
    """The back of the bill: [{"month": "YYYY-MM" or a date, "units",
    "amount"}] -> ([(start, end, units, amount)], [problems]). A row with
    no month, units or rupees is skipped quietly (the editor's empty rows);
    a row with only some of them is a problem."""
    out, problems = [], []
    for i, r in enumerate(rows or [], 1):
        mon, units, amount = (r.get("month"), _num(r.get("units")),
                              _num(r.get("amount")))
        blank = (mon is None or str(mon).strip() in ("", "None", "NaT")) \
            and units is None and amount is None
        if blank:
            continue
        y = m = None
        if hasattr(mon, "year") and hasattr(mon, "month"):
            y, m = mon.year, mon.month
        else:
            g = re.fullmatch(r"\s*(\d{4})-(\d{1,2})(?:-\d{1,2})?\s*",
                             str(mon or ""))
            if g:
                y, m = int(g.group(1)), int(g.group(2))
        if not y or not 1 <= (m or 0) <= 12:
            problems.append("Row %d: the month should look like 2026-10." % i)
            continue
        if units is None or units <= 0 or amount is None or amount <= 0:
            problems.append("Row %d (%04d-%02d): give both units and rupees."
                            % (i, y, m))
            continue
        a, b = month_period(y, m)
        out.append((a, b, units, amount))
    return out, problems
