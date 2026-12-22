"""The card for lights left on at night (lights.py works it out).

Pure: data in, HTML out, in office_use.py's look. No OpenCV, no Streamlit, no
database: the hosted page imports this and never lights.py. Where the night is
kept (LOCAL, CODE) is here for the same reason, as ac_view_data has it.
"""
import os
from datetime import datetime, timedelta

from office_use import style
from overview import esc

CODE = "_lights"
LOCAL = os.path.join("progress", "lights.json")
LEAST_H = 1.0            # hours lit with nobody in before a room is named
STALE_DAYS = 3           # a night older than this is not shown

CSS = """
.lo-h{font-size:1.45rem;font-weight:400;letter-spacing:-.02em;line-height:1.25;
 color:var(--t1);margin:8px 0 2px}
.lo-h b{font-weight:600}
.lo .ou-l i{font-style:normal;color:var(--t3);font-size:.82rem;
 white-space:nowrap}
.lo .ou-l b{font-weight:600;color:var(--t1)}
.lo small{display:block;color:var(--t3);font-size:.78rem;line-height:1.5;
 margin-top:9px}
@media(max-width:760px){.lo-h{font-size:1.25rem}}
"""


def _date(d):
    return datetime.strptime(d, "%Y-%m-%d")


def _tens(rs):
    """To the nearest ten: the 0.4 kW under it is no better than that."""
    return int(round(rs / 10.0)) * 10


def _money(rs):
    return "Rs&nbsp;%s" % format(_tens(rs), ",")


def _names(rows):
    return ", ".join(esc(r["room"]) for r in rows)


def _count(n, what="room"):
    return "%d %s%s" % (n, what, "" if n == 1 else "s")


def left_on(data, campus=None):
    """The rooms to name: their own lights on with nobody in for LEAST_H
    hours, worst first; one campus's or both."""
    return sorted((r for r in (data or {}).get("rooms") or []
                   if not r["on_purpose"] and r["empty_lit_h"] >= LEAST_H
                   and campus in (None, r["campus"])),
                  key=lambda r: (-r["rs"], -r["empty_lit_h"], r["room"]))


def when(day, today=None):
    """"last night", or the night's date when it is an older one."""
    if today and _date(today) - _date(day) == timedelta(days=1):
        return "last night"
    return "on the night of %s" % _date(day).strftime("%a %d %b")


def card(mode, data, campus=None, today=None):
    """The card, or "" with nothing to say: no night judged, none of this
    campus's rooms in it, or one too old. `campus`: one campus's rooms, None
    for both; `today`: "YYYY-MM-DD", to say "last night" rightly."""
    if not data or not data.get("day"):
        return ""
    if today and (_date(today) - _date(data["day"])).days > STALE_DAYS:
        return ""
    mine = [r for r in data.get("rooms") or []
            if campus in (None, r["campus"])]
    blind = [r for r in data.get("unjudged") or []
             if campus in (None, r["campus"])]
    if not mine:
        return ""
    left, night = left_on(data, campus), when(data["day"], today)
    if left:
        head = "<b>%s</b> lit with nobody in, about <b>%s</b> %s" % (
            _count(len(left)), _money(sum(_tens(r["rs"]) for r in left)),
            night)          # the rows below add up to it
    else:
        head = "No room was left lit with nobody in %s" % night
    rows = "".join(
        "<div><em class=\"mv\">%s%s</em><span>%.1f h &middot; <b>%s</b></span>"
        "</div>" % (esc(r["room"]),
                    "" if campus else " <i>%s</i>" % esc(r["campus"]),
                    r["empty_lit_h"], _money(r["rs"])) for r in left)
    d = _date(data["day"])
    quiet = []
    some = [r for r in mine if not r["on_purpose"] and r not in left
            and r.get("some_empty_h", 0) >= LEAST_H]
    if some:
        quiet.append("Not counted, only some light: a lamp or two, or the "
                     "next room&rsquo;s through the glass: %s." % _names(some))
    meant = [r for r in mine if r["on_purpose"]
             and r["lit_h"] + r.get("some_h", 0) >= LEAST_H]
    if meant:
        quiet.append("Lit on purpose, not counted: %s." % _names(meant))
    if blind:
        quiet.append("%s could not be judged: %s." % (
            _count(len(blind)), "; ".join("%s (%s)" % (
                esc(r["room"]), esc(r["why"])) for r in blind)))
    quiet.append(
        "The %.1f kW a room is assumed, not measured, so the rupees are an "
        "estimate." % float(data.get("kw") or 0.4))
    return (
        style(mode) + "<style>%s</style>\n\n" % CSS.replace("\n", "")
        + '<div class="%s"><div class="box"><div class="lab">Lights left on'
          '</div><div class="lo-h">%s</div><p class="say">%s to %s, 20:00 to '
          '07:00, by the pictures of %s with an AC camera and the room '
          'counts.</p>%s%s</div></div>' % (
              "ec ou lo dk" if mode == "dark" else "ec ou lo", head,
              d.strftime("%a %d %b"),
              (d + timedelta(days=1)).strftime("%a %d %b"),
              _count(len(mine)),
              '<div class="ou-l">%s</div>' % rows if rows else "",
              "".join("<small>%s</small>" % q for q in quiet)))
