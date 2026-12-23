"""How right the page's numbers are, said on the page itself.

22 Dec 2026 (the strategy Shamroze approved: "har page ke saath likha ho ke wo
kitne % sahi hai"). One quiet line under every tab, opened by a tap: each thing
the page counts, held against somebody looking at the pictures, with the day it
was measured. The figures are truth.yaml's, never worked out here: a number
nobody checked by eye is not on it, and an estimate says it is one.

Pure: no Streamlit. rows: load().
"""
import os
from datetime import date

from brand import FONT
from overview import esc

FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "truth.yaml")
_read = {}

INKS = {"light": ("#0f172a", "#5b6675", "#e6ebf3", "#1f5fd0", "#e3e8ef"),
        "dark": ("#f3f5f8", "#a3adbd", "#2c3646", "#84b2ff", "#313b4b")}


def _day(d):
    return d if isinstance(d, date) else date.fromisoformat(str(d))


def load(path=FILE, presence=False):
    """The rows of truth.yaml that can be read; [] without the file. One
    marked `presence:` (who is at a desk) comes only where it is asked for:
    the Presence page, behind its own password."""
    return [r for r in _load(path) if presence or not r.get("presence")]


def _load(path):
    try:
        stamp = (path, os.stat(path).st_mtime_ns)
    except OSError:
        return []
    if stamp not in _read:
        import yaml
        out = []
        try:
            with open(path, encoding="utf-8") as fh:
                raw = yaml.safe_load(fh) or []
        except (OSError, yaml.YAMLError):
            raw = []
        for r in raw if isinstance(raw, list) else []:
            try:
                row = dict(r, day=_day(r["day"]))
                if not row.get("estimate"):
                    row.update(right=int(r["right"]), of=int(r["of"]))
                    if not 0 <= row["right"] <= row["of"] or not row["of"]:
                        continue
                if row["what"] and row["said"] and row["short"]:
                    out.append(row)
            except (KeyError, TypeError, ValueError):
                continue
        _read.clear()
        _read[stamp] = out
    return _read[stamp]


def percent(r):
    """98.6 is 98 and 99.9 is 99: 100 only where nothing was wrong."""
    return 100 * r["right"] // r["of"]


def for_campus(rows, campus=None):
    return [r for r in rows or []
            if campus is None or r.get("campus") in (None, campus)]


def brief(rows):
    """"People 94%, AC 100%, Gate 94%, Rupees estimated"."""
    return ", ".join("%s %s" % (r["short"], "estimated" if r.get("estimate")
                                else "%d%%" % percent(r)) for r in rows)


def lines(rows):
    """The chat's answer: a line a thing."""
    return ["**%s:** %s" % (r["what"] + (" (%s)" % r["campus"]
                                         if r.get("campus") else ""),
                            "an estimate" if r.get("estimate") else
                            "%d%% right (%d of %d, %s)" % (
                                percent(r), r["right"], r["of"],
                                r.get("by") or "by eye"))
            for r in rows]


def fold(mode, rows, campus=None):
    """The line under a tab, and what it opens; "" with nothing measured."""
    rows = for_campus(rows, campus)
    if not rows:
        return ""
    ink, soft, track, fill, line = INKS["dark" if mode == "dark" else "light"]
    css = (
        "<style>.trv{max-width:760px;margin:40px auto 0;font-family:%s;"
        "border-top:1px solid %s;padding-top:14px}"
        ".trv summary{cursor:pointer;font-size:.86rem;font-weight:600;color:%s;"
        "list-style-position:inside}"
        ".trv summary span{font-weight:400;color:%s;margin-left:8px}"
        ".trv .r{padding:14px 0 0}"
        ".trv .r div.h{display:flex;justify-content:space-between;gap:12px;"
        "font-size:.9rem;color:%s}.trv .r div.h b{font-weight:600}"
        ".trv .bar{height:6px;border-radius:3px;background:%s;margin:7px 0 6px;"
        "overflow:hidden}.trv .bar i{display:block;height:100%%;"
        "border-radius:3px;background:%s}"
        ".trv p{margin:0;font-size:.8rem;line-height:1.5;color:%s}"
        "@media(max-width:760px){.trv summary span{display:block;"
        "margin:3px 0 0}}</style>"
        % (FONT, line, ink, soft, ink, track, fill, soft)).replace("\n", "")
    out = []
    for r in rows:
        if r.get("estimate"):
            head, bar = "an estimate", ""
        else:
            head = "%d%% &middot; %d of %d" % (percent(r), r["right"], r["of"])
            bar = '<div class="bar"><i style="width:%d%%"></i></div>' \
                % percent(r)
        out.append('<div class="r"><div class="h"><span>%s</span><b>%s</b>'
                   '</div>%s<p>%s%s</p></div>' % (
                       esc(r["what"]), head, bar, esc(r["said"]),
                       "" if r.get("estimate") else " Measured %s." %
                       r["day"].strftime("%d %b").lstrip("0")))
    return (css + '<details class="trv"><summary>How right are these numbers?'
            '<span>%s</span></summary>%s</details>' % (
                esc(brief(rows)), "".join(out)))
