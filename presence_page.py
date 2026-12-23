"""The Presence page's front, as HTML: the campus, its departments, its people.

21 Dec 2026 (Shamroze: "abhi page dekho to weird lagta hai ... jin ki ho
gayi unke achay andaaz mein pesh karni hai"). What was wrong with it:

* It opened on a paragraph about the attendance machines, whose data ends on
  2 Dec, and its figures were of those days.
* Its one number was a score. A person nobody's camera sees is scored on the
  machines alone and came out at 70-86; a person measured all day at their
  own desk at 47-61. The less was known of somebody, the higher they stood.

So the front says what is known in plain units, over the last working days
the cameras watched: days seen, hours from first seen to last, the usual in
and out -- and how well each person is known. The score stays on the report
card, where its parts are beside it.

Pure: employees (productivity_view.employees) in, HTML out. No Streamlit, no
OpenCV, no camera picture; names and directory icons only as passed in.
"""
from datetime import datetime, timedelta
from statistics import median

import productivity_view as prv
from overview import esc

DAYS = 10                # working days on the page
HOURS_LEAST = 3          # days with hours before "hours known" is said
DAY_LEAST = 0.10         # a day is on the page once this share were seen

# how well a person is known, best first: (key, word, what it means)
LEVELS = (
    ("full", "Whole day known",
     "their own desk is in a camera and the cameras place them for at least "
     "half of their day"),
    ("hours", "Hours known",
     "first seen and last seen on %d days or more" % HOURS_LEAST),
    ("some", "Seen now and then",
     "a camera named them, on too few days for usual hours"),
    ("none", "Not seen lately",
     "no camera named them on these days: on leave, at the other campus, or "
     "their face is not caught yet"))
_ORDER = {k: i for i, (k, _, _) in enumerate(LEVELS)}

CSS = """
.prs{--p-full:#1f6feb;--p-hours:#7fb0f7;--p-some:#c9d6ea;--p-none:#e6e8ec;
 --p-star:#c98a00;color:var(--t1);font-variant-numeric:tabular-nums}
.prs.dk{--p-full:#5b9bff;--p-hours:#3f6fb5;--p-some:#3a4658;--p-none:#2b313a;
 --p-star:#f0b429}
.prs .box{background:var(--s1);border:1px solid var(--line);
 border-radius:20px;padding:18px 20px;box-shadow:0 1px 2px rgba(16,24,40,.04),
 0 8px 24px rgba(16,24,40,.05)}
.prs h2{margin:0;font-size:1.7rem;font-weight:500;letter-spacing:-.01em}
.prs .sub{color:var(--t3);font-size:.86rem;margin:3px 0 0;line-height:1.45}
.pp-top{display:grid;grid-template-columns:1.15fr 1fr;gap:14px;margin:10px 0
 14px}
.pp-big{display:flex;align-items:baseline;gap:9px;margin-top:6px}
.pp-big b{font-size:3.3rem;font-weight:300;letter-spacing:-.045em;
 line-height:1}
.pp-big span{color:var(--t2);font-size:.95rem}
.prs .lab{font-size:.8rem;font-weight:600;color:var(--t2)}
.pp-days{display:flex;gap:5px;align-items:flex-end;margin-top:16px}
.pp-days>div{flex:1 1 0;min-width:0;text-align:center;font-size:.66rem;
 color:var(--t3);line-height:1.25}
.pp-days .c{height:64px;display:flex;align-items:flex-end;margin:3px 0 4px}
.pp-days .c i{display:block;width:100%;background:var(--p-hours);
 border-radius:4px 4px 0 0;min-height:2px}
.pp-days .now .c i{background:var(--p-full)}
.pp-days b{font-weight:600;color:var(--t2);font-size:.72rem}
.pp-seg{display:flex;gap:2px;height:14px;margin:16px 0 12px}
.pp-seg i{display:block;border-radius:3px;min-width:3px}
.pp-lv{display:grid;grid-template-columns:auto 1fr auto;gap:7px 10px;
 align-items:baseline;font-size:.88rem}
.pp-lv i{width:10px;height:10px;border-radius:3px;display:block}
.pp-lv b{font-weight:600}
.pp-lv em{display:block;font-style:normal;color:var(--t3);font-size:.75rem;
 line-height:1.35}
.pp-lv u{text-decoration:none;font-weight:600;font-size:1rem}
.pp-h{display:flex;justify-content:space-between;align-items:baseline;
 margin:20px 0 8px;gap:10px}
.pp-h div{font-family:var(--serif);font-size:1.35rem;font-weight:400;
 color:var(--t1);line-height:1.2}
.pp-h span{color:var(--t3);font-size:.8rem}
.pp-r{display:flex;align-items:center;gap:13px;padding:13px 15px;
 border-radius:16px;background:var(--s1);border:1px solid var(--line);
 min-height:74px;box-sizing:border-box;transition:border-color .15s}
.pp-r .m{flex:1 1 auto;min-width:0}
.pp-r .n{font-weight:600;font-size:.98rem;white-space:nowrap;overflow:hidden;
 text-overflow:ellipsis}
@media (max-width:560px){.pp-r .n{white-space:normal;line-height:1.25;
 display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical}}
.pp-r .d{color:var(--t3);font-size:.78rem;white-space:nowrap;overflow:hidden;
 text-overflow:ellipsis;margin-top:1px}
.pp-r .f{text-align:right;flex:0 0 auto}
.pp-r .f b{font-size:1.32rem;font-weight:400;letter-spacing:-.02em}
.pp-r .f small{color:var(--t3);font-size:.76rem;display:block;
 white-space:nowrap}
.pp-r .go{color:var(--t3);flex:0 0 auto;font-size:1.15rem;margin-left:-3px}
.pp-r .seg{display:flex;gap:2px;height:6px;margin-top:8px}
.pp-r .seg i{border-radius:2px;min-width:2px}
.pp-r .av{width:46px;height:46px;border-radius:50%;object-fit:cover;
 flex:0 0 auto;background:var(--p-none);display:flex;align-items:center;
 justify-content:center;font-weight:600;color:var(--t2);font-size:.95rem}
.pp-r.full .av{box-shadow:0 0 0 2px var(--s1),0 0 0 4px var(--p-star)}
.pp-r .st{color:var(--p-star);margin-left:4px}
.pp-r .wk{display:flex;gap:3px;align-items:flex-end;height:22px;
 margin-top:6px}
.pp-r .wk i{flex:0 0 9px;border-radius:2px;background:var(--p-full)}
.pp-r .wk i.faces{background:var(--p-hours)}
.pp-r .wk i.seen{background:var(--p-some)}
.pp-r .wk i.no{background:var(--p-none);height:3px!important}
.pp-key{display:flex;flex-wrap:wrap;gap:4px 14px;font-size:.76rem;
 color:var(--t3);margin:2px 0 10px}
.pp-key i{display:inline-block;width:9px;height:9px;border-radius:2px;
 margin-right:5px}
.pp-avs{display:flex;margin-top:0;flex:0 0 auto}
.pp-avs>*{width:30px;height:30px;border-radius:50%;object-fit:cover;
 margin-left:-9px;border:2px solid var(--s1);background:var(--p-none);
 display:flex;align-items:center;justify-content:center;font-size:.68rem;
 font-weight:600;color:var(--t2);box-sizing:content-box}
.pp-avs>*:first-child{margin-left:0}
.pp-4{display:grid;grid-template-columns:repeat(4,1fr);gap:14px;
 margin-top:14px}
.pp-4 b{display:block;font-size:1.7rem;font-weight:300;letter-spacing:-.03em}
.pp-4 span{color:var(--t3);font-size:.78rem;line-height:1.3;display:block}
[class*="st-key-ppc_"]{position:relative;margin-bottom:8px}
[class*="st-key-ppc_"]>[data-testid="stElementContainer"]:has(
 [data-testid="stButton"]){position:absolute!important;inset:0;width:100%!important;
 height:100%!important;z-index:3}
[class*="st-key-ppc_"] [data-testid="stButton"],
[class*="st-key-ppc_"] [data-testid="stButton"] button{width:100%!important;
 height:100%!important;min-height:0}
div[data-testid="stMainBlockContainer"] [class*="st-key-ppc_"]
 div[data-testid="stButton"] button[kind="secondary"]{background:transparent
 !important;border-color:transparent!important;box-shadow:none!important;
 color:transparent!important;border-radius:16px!important}
div[data-testid="stMainBlockContainer"] [class*="st-key-ppc_"]
 div[data-testid="stButton"] button[kind="secondary"] *{color:transparent
 !important;font-size:0!important}
[class*="st-key-ppc_"]:hover .pp-r{border-color:var(--p-full,#1f6feb)}
[class*="st-key-ppc_"] button:focus-visible{outline:2px solid #1f6feb
 !important}
.pp-tg{width:100%;border-collapse:separate;border-spacing:3px;
 font-size:.84rem;table-layout:fixed}
.pp-tg th{font-weight:600;color:var(--t3);font-size:.74rem;text-align:center}
.pp-tg th:first-child,.pp-tg td:first-child{text-align:left;width:38%;
 white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.pp-tg td{text-align:center;border-radius:6px;padding:6px 2px}
.pp-tg td.b{font-weight:700;box-shadow:inset 0 0 0 2px var(--p-full)}
.pp-tg small{color:var(--t3);font-size:.72rem}
@media(max-width:760px){.pp-top{grid-template-columns:1fr}
 .prs .box{padding:16px}.pp-4{grid-template-columns:1fr 1fr}
 .pp-avs{display:none}}
"""


def style(mode):
    """The page's own CSS, one block (two on a line swallow the page)."""
    return "<style>%s</style>" % CSS.replace("\n", "")


def _cls(mode):
    return "ec prs dk" if mode == "dark" else "ec prs"


def _wk(day):
    return datetime.strptime(day, "%Y-%m-%d")


def page_days(emps, today, most=DAYS):
    """The last working days before `today` on which a fair share of the
    campus was seen or punched: the days the page is about. Never today (it
    is not over) and never a day the cameras or the export missed."""
    n = max(1, len(emps))
    count = {}
    for e in emps:
        for d in set(e.get("seen_days") or ()) | set(e.get("days") or ()):
            if d < today and _wk(d).weekday() < 5:
                count[d] = count.get(d, 0) + 1
    got = sorted(d for d, k in count.items() if k >= DAY_LEAST * n)[-most:]
    if not got:
        return []
    # nothing older than three weeks before the newest: a gap in the data
    # is not bridged by last month
    oldest = (_wk(got[-1]) - timedelta(days=21)).strftime("%Y-%m-%d")
    return [d for d in got if d >= oldest]


def _hour(x):
    t = prv._when(x)
    return None if t is None else t.hour + t.minute / 60.0


def stat(e, days):
    """What is known of one person over `days`: {"level", "seen" (days),
    "of", "hours" (first to last seen, a day) | None, "n_hours", "in",
    "out", "bars": [(day, how, hours)]}. `how`: "desk" (their own desk's
    camera, or the machines), "faces", "seen" (that day, hours not known) or
    "no" -- not seen, which is never "away"."""
    bars, hours, ins, outs, seen = [], [], [], [], 0
    marks = set(e.get("seen_days") or ())
    for d in days:
        s = (e.get("days") or {}).get(d) or {}
        inside = s.get("inside_min")
        how = s.get("how") or ("desk" if s else "")
        if s and s.get("first_in") is not None and inside \
                and s.get("closed", True) and how != "seen":
            h = float(inside) / 60.0
            hours.append(h)
            seen += 1
            bars.append((d, "faces" if how == "faces" else "desk", h))
            if how != "faces":       # first seen by face is no arrival
                a, b = _hour(s.get("first_in")), _hour(s.get("last_out"))
                if a is not None:
                    ins.append(a)
                if b is not None:
                    outs.append(b)
        elif s or d in marks:
            seen += 1
            bars.append((d, "seen", None))
        else:
            bars.append((d, "no", None))
    if e.get("staff") != "workforce" and len(hours) >= HOURS_LEAST \
            and prv.complete(e):
        level = "full"
    elif len(hours) >= HOURS_LEAST:
        level = "hours"
    else:
        level = "some" if seen else "none"
    return {"level": level, "seen": seen, "of": len(days),
            "hours": sum(hours) / len(hours) if hours else None,
            "n_hours": len(hours),
            "in": median(ins) if len(ins) >= HOURS_LEAST else None,
            "out": median(outs) if len(outs) >= HOURS_LEAST else None,
            "bars": bars}


def stats(emps, today):
    """({eid: stat}, the page's days)."""
    days = page_days(emps, today)
    return {e["eid"]: stat(e, days) for e in emps}, days


def seen_today(emps, today):
    """How many a camera has seen today: a named face, or their own desk
    with them at it."""
    n = 0
    for e in emps:
        if today in (e.get("seen_days") or ()):
            n += 1
            continue
        h = ((e.get("board") or {}).get("history") or [{}])[-1]
        if h.get("day") == today and (h.get("desk_min") or 0) > 0:
            n += 1
    return n


def levels(emps, st):
    """{level: how many}."""
    out = {k: 0 for k, _, _ in LEVELS}
    for e in emps:
        out[st[e["eid"]]["level"]] += 1
    return out


def order(emps, st):
    """The best known first, then the longest days; nobody's score."""
    return sorted(emps, key=lambda e: (
        _ORDER[st[e["eid"]]["level"]], -(st[e["eid"]]["hours"] or 0),
        e["name"]))


def _med(xs):
    xs = [x for x in xs if x is not None]
    return median(xs) if xs else None


def _seg(lv, cls):
    return '<div class="%s">%s</div>' % (cls, "".join(
        '<i style="flex:%d 1 0;background:var(--p-%s)" title="%s: %d"></i>'
        % (lv[k], k, w, lv[k]) for k, w, _ in LEVELS if lv[k]))


def _h(x):
    return "&ndash;" if x is None else "%.1f h" % x


def top_html(mode, emps, st, days, today, campus, made="", crew=0,
             visitors=0, other=""):
    """The campus: who was seen today and on each day before, how well each
    person is known, and the usual day."""
    n = len(emps)
    if not n:
        return ""
    now = seen_today(emps, today)
    per = [(d, sum(1 for e in emps for b in st[e["eid"]]["bars"]
                   if b[0] == d and b[1] != "no")) for d in days]
    big, label, tail, mark = now, "Seen today", " so far", today
    if now and _wk(today).weekday() < 5:
        per = (per + [(today, now)])[-DAYS:]
    elif not now and per:
        # nobody yet (the night, the early morning, a weekend): the last
        # working day, never a page that opens on 0
        mark, big = per[-1]
        label = "Seen on %s" % _wk(mark).strftime("%A, %d %b")
        tail = ""
    hi = max([k for _, k in per] + [1])
    cols = "".join(
        '<div%s title="%s: %d of %d seen"><b>%d</b><div class="c"><i style="'
        'height:%.0f%%"></i></div>%s<br>%d</div>' % (
            ' class="now"' if d == mark else "", d, k, n, k,
            100.0 * k / hi, _wk(d).strftime("%a")[:2 if len(per) > 7 else 3],
            _wk(d).day) for d, k in per)
    lv = levels(emps, st)
    # 23 Dec: "Not seen lately: on leave, at the other campus" stood over 141's
    # 70, and read as 70 people away: most of them came every day the machines
    # can tell of, and no camera there sees a face.
    unseen, last = came_unseen(emps, st)
    said = {}
    if unseen:
        said["none"] = (
            "%d of these came to work on most days while the attendance "
            "machines still told (to %s): not away, but no camera catches "
            "their face" % (len(unseen), _wk(last).strftime("%d %b")))
    rows = "".join(
        '<i style="background:var(--p-%s);align-self:center"></i><div><b>%s'
        '</b>%s<em>%s</em></div><u>%d</u>' % (
            k, w, ' <span style="color:var(--p-star)">%s</span>' % prv.STAR
            if k == "full" else "", said.get(k, why), lv[k])
        for k, w, why in LEVELS if lv[k])
    known = lv["full"] + lv["hours"]
    allst = [st[e["eid"]] for e in emps]
    hrs = [s["hours"] for s in allst if s["n_hours"] >= HOURS_LEAST]
    span = ("%s to %s" % (_wk(days[0]).strftime("%d %b"),
                          _wk(days[-1]).strftime("%d %b")) if days else "")
    return (
        '<div class="%s"><h2>Presence &middot; %s</h2><p class="sub">Who the '
        'cameras saw, and for how long. Not a judgement of anybody\'s work.'
        '%s</p><div class="pp-top"><div class="box"><div class="lab">%s'
        '</div><div class="pp-big"><b>%d</b><span>of %d office staff%s</span>'
        '</div><div class="pp-days">%s</div></div><div class="box"><div class='
        '"lab">How well each person is known</div><div class="pp-big"><b>%d%%'
        '</b><span>%d of %d with known hours</span></div>%s<div class="pp-lv">'
        '%s</div></div></div><div class="box"><div class="lab">The usual day%s'
        '</div><div class="pp-4" style="margin-top:10px"><div><b>%s</b><span>'
        'from first to last seen, a day</span></div><div><b>%s</b><span>usually '
        'first seen</span></div><div><b>%s</b><span>usually last seen</span>'
        '</div>'
        '<div><b>%d</b><span>support staff, in their own section%s</span></div>'
        '</div></div></div>' % (
            _cls(mode), esc(campus), " As of %s." % esc(made) if made else "",
            label, big, n, tail, cols, round(100.0 * known / n), known, n,
            _seg(lv, "pp-seg"), rows,
            ", %s" % span if span else "", _h(_med(hrs)),
            prv._hhmm(_med([s["in"] for s in allst])),
            prv._hhmm(_med([s["out"] for s in allst])), crew,
            ". %d visitors from %s are not counted here" % (
                visitors, esc(other)) if visitors else ""))


def _initials(name):
    p = [x for x in str(name or "").split() if x]
    return esc((p[0][0] + (p[-1][0] if len(p) > 1 else "")).upper()) \
        if p else "?"


def _photo(e, cls="av"):
    src = str(e.get("photo") or "")
    if src and not src.startswith(("data:", "http")):
        src = "data:image/jpeg;base64," + src
    return ('<img class="%s" alt="" src="%s">' % (cls, src) if src else
            '<div class="%s">%s</div>' % (cls, _initials(e.get("name"))))


def dept_row(mode, name, es, st):
    """A department as one line to tap: its people's faces, how many are
    known and how well, and its usual hours."""
    lv = levels(es, st)
    known = lv["full"] + lv["hours"]
    hrs = _med([st[e["eid"]]["hours"] for e in es
                if st[e["eid"]]["n_hours"] >= HOURS_LEAST])
    faces = [e for e in order(es, st) if e.get("photo")][:4]
    return (
        '<div class="%s"><div class="pp-r"><div class="m"><div class="n" '
        'title="%s">%s</div><div class="d">%d %s &middot; hours known for %d'
        '%s</div>%s</div>%s<div class="f"><b>%s</b><small>a day</small></div>'
        '<div class="go">&rsaquo;</div></div></div>' % (
            _cls(mode), esc(name), esc(name), len(es),
            "person" if len(es) == 1 else "people", known,
            " &middot; %s %d" % (prv.STAR, lv["full"]) if lv["full"] else "",
            _seg(lv, "seg"),
            '<div class="pp-avs">%s</div>' % "".join(
                _photo(e, "x") for e in faces) if len(faces) > 1 else "",
            _h(hrs)))


def head_html(mode, name, es, st, days):
    """A department opened: its own four figures and what the bars mean."""
    lv = levels(es, st)
    ss = [st[e["eid"]] for e in es]
    return (
        '<div class="%s"><h2>%s</h2><p class="sub">%d %s. The best known '
        'first; tap one for the report card.</p><div class="box" style="margin:'
        '12px 0"><div class="pp-4" style="margin:0"><div><b>%s</b><span>from '
        'first to last seen, a day</span></div><div><b>%s</b><span>usually '
        'first seen</span></div><div><b>%s</b><span>usually last seen</span>'
        '</div>'
        '<div><b>%d of %d</b><span>with known hours</span></div></div></div>%s'
        '</div>' % (
            _cls(mode), esc(name), len(es),
            "person" if len(es) == 1 else "people",
            _h(_med([s["hours"] for s in ss
                     if s["n_hours"] >= HOURS_LEAST])),
            prv._hhmm(_med([s["in"] for s in ss])),
            prv._hhmm(_med([s["out"] for s in ss])),
            lv["full"] + lv["hours"], len(es), key_html(days)))


def key_html(days):
    """What a person's little bars are."""
    if not days:
        return ""
    return (
        '<div class="pp-key"><span>Bars: hours each working day, %s to %s'
        '</span><span><i style="background:var(--p-full)"></i>at their own '
        'desk</span><span><i style="background:var(--p-hours)"></i>by face, '
        'first to last</span><span><i style="background:var(--p-some)"></i>'
        'seen, hours not known</span><span><i style="background:var(--p-none)'
        '"></i>not seen</span></div>' % (_wk(days[0]).strftime("%d %b"),
                                         _wk(days[-1]).strftime("%d %b")))


BAR_TOP = 11.0           # hours: a bar of full height


def person_row(mode, e, s):
    """One person as one line to tap: their hours, days seen, usual in and
    out, a bar a day. A gold ring where the whole day is known."""
    words = {"desk": "at their desk", "faces": "by face",
             "seen": "seen, hours not known", "no": "not seen"}
    bars = "".join(
        '<i class="%s" style="height:%.0f%%" title="%s: %s%s"></i>' % (
            how, 100.0 * min(1.0, h / BAR_TOP) if h else 36,
            _wk(d).strftime("%a %d %b"), "%.1f h, " % h if h else "",
            words[how]) for d, how, h in s["bars"])
    if s["in"] is not None and s["out"] is not None:
        usual = "%s to %s" % (prv._hhmm(s["in"]), prv._hhmm(s["out"]))
    elif s["level"] == "none":
        usual = "not seen lately"
    else:
        usual = "%d of %d days" % (s["seen"], s["of"])
    full = s["level"] == "full"
    return (
        '<div class="%s"><div class="pp-r%s">%s<div class="m"><div class="n">'
        '%s%s</div><div class="d">%s</div><div class="wk">%s</div></div><div '
        'class="f"><b>%s</b><small>%s</small></div><div class="go">&rsaquo;'
        '</div></div></div>' % (
            _cls(mode), " full" if full else "", _photo(e), esc(e["name"]),
            '<span class="st" title="Whole day known">%s</span>' % prv.STAR
            if full else "", esc(e.get("role") or e.get("dept") or ""), bars,
            _h(s["hours"]) if s["n_hours"] >= HOURS_LEAST else "&ndash;",
            usual))


def crew_row(mode, crew, st):
    """The support staff's section as one line to tap."""
    groups = {}
    for e in crew:
        groups[e["dept"]] = groups.get(e["dept"], 0) + 1
    lv = levels(crew, st)
    return (
        '<div class="%s"><div class="pp-r"><div class="m"><div class="n">'
        'Support staff</div><div class="d">%s</div>%s</div><div class="f"><b>'
        '%d</b><small>people</small></div><div class="go">&rsaquo;</div></div>'
        '</div>' % (_cls(mode), esc(", ".join(
            "%s %d" % (g, k) for g, k in sorted(groups.items(),
                                                key=lambda t: -t[1]))),
            _seg(lv, "seg"), len(crew)))


WEEK = ("Mon", "Tue", "Wed", "Thu", "Fri")
TEAM_LEAST = 4           # people in a team before its days are shown
TOGETHER_DAYS = 20       # working days looked back over


def together(emps, today, most=TOGETHER_DAYS, least=TEAM_LEAST):
    """22 Dec (the big companies' "the day your team is in", Shamroze: "jo
    internationally bari companies mein hota hai"): for each team, the share
    of its people a camera saw on each weekday, over the last working days.
    [(team, people, [share Mon..Fri or None], best weekday index)], the
    campus first, then the teams by size. Shares are of everybody, also those
    no camera knows yet, so read the days against each other."""
    days = page_days(emps, today, most)
    if not days:
        return []
    by = {}
    for d in days:
        by.setdefault(_wk(d).weekday(), []).append(d)

    def row(name, es):
        got = []
        for w in range(5):
            ds = by.get(w) or []
            if not ds:
                got.append(None)
                continue
            n = sum(1 for e in es for d in ds
                    if d in (e.get("seen_days") or ())
                    or d in (e.get("days") or {}))
            got.append(n / float(len(es) * len(ds)))
        have = [(s, w) for w, s in enumerate(got) if s is not None]
        return (name, len(es), got, max(have)[1] if have else None)
    teams = {}
    for e in emps:
        teams.setdefault(e.get("dept") or "Other", []).append(e)
    out = [row("Whole campus", emps)]
    out += [row(n, es) for n, es in sorted(teams.items(),
                                           key=lambda kv: (-len(kv[1]),
                                                           kv[0]))
            if len(es) >= least]
    return out


def together_html(mode, rows):
    """together() as a table: each team's busiest weekday ringed."""
    if len(rows) < 2:
        return ""
    body = []
    for name, n, got, best in rows:
        top = max([s for s in got if s is not None] + [0.01])
        cells = "".join(
            '<td>&ndash;</td>' if s is None else
            '<td class="%s" style="background:rgba(31,111,235,%.2f)" title='
            '"%s: %d%% seen">%d%%</td>' % (
                "b" if w == best else "", 0.08 + 0.42 * s / top,
                WEEK[w], round(100 * s), round(100 * s))
            for w, s in enumerate(got))
        body.append('<tr><td title="%s">%s <small>%d</small></td>%s</tr>'
                    % (esc(name), esc(name), n, cells))
    return ('<div class="%s"><div class="box"><table class="pp-tg"><tr><th>'
            '</th>%s</tr>%s</table><div class="sub" style="margin-top:8px">'
            'The share of each team a camera saw on that weekday; the ring is '
            'its busiest day, when most of it is in together. Those no camera '
            'knows yet count as not seen, so read the days against each '
            'other.</div></div></div>' % (
                _cls(mode), "".join("<th>%s</th>" % w for w in WEEK),
                "".join(body)))


def heading(mode, title, note=""):
    return ('<div class="%s"><div class="pp-h"><div role="heading" aria-level="3">%s</div><span>%s'
            '</span></div>'
            '</div>' % (_cls(mode), esc(title), note))


CAME_LEAST = 5           # machine days of the export's last ten: still came


def _machine_days(e):
    return {d for d, s in (e.get("days") or {}).items()
            if (s or {}).get("source") != "camera"}


def came_unseen(emps, st):
    """(ids, last day): those no camera named who came to the machines on most
    of their last ten working days: at work, their face not caught."""
    ends = sorted({d for e in emps for d in _machine_days(e)
                   if _wk(d).weekday() < 5})[-10:]
    return ({e["eid"] for e in emps if ends
             and st[e["eid"]]["level"] == "none"
             and len(_machine_days(e) & set(ends)) >= CAME_LEAST},
            ends[-1] if ends else None)


def waiting(emps, st):
    """[(why, [names])]: everybody whose hours are not known yet, by what it
    would take -- the list that brings the page to 100%.
    22 Dec: of 141's 71 "not seen", 61 punched on most of the machines' last
    ten working days (to 2 Dec) -- they come; no camera catches their face
    (141's turnstile kept ~140 faces a day for ~230 people, and these were
    hardly ever even the nearest match). They are told apart from those the
    machines had stopped seeing too, whom HR can account for."""
    unseen, last = came_unseen(emps, st)
    out = {}
    for e in order(emps, st):
        s = st[e["eid"]]
        if s["level"] in ("full", "hours"):
            continue
        if e["eid"] in unseen:
            why = ("Came daily to the machines' last day (%s), no face "
                   "caught since" % _wk(last).strftime("%d %b"),
                   "they still come, most likely: the gate's camera does not "
                   "catch their faces. A camera at face height at the "
                   "turnstile would name them")
        elif s["level"] == "none":
            why = ("Not seen by any camera on these days",
                   "HR can say who is on leave, has left, or sits at the "
                   "other campus")
        elif not e.get("board"):
            why = ("Seen, but their desk is in no camera yet",
                   "name their desk once a camera shows their face at it")
        else:
            why = ("Desk named, but seldom seen at it",
                   "they may have moved: check the desk")
        out.setdefault(why, []).append(e["name"])
    return sorted(out.items(), key=lambda kv: -len(kv[1]))


def waiting_html(mode, rows):
    if not rows:
        return ""
    return '<div class="%s">%s</div>' % (_cls(mode), "".join(
        '<div style="margin:4px 0 12px"><b>%s &middot; %d</b><div class="sub" '
        'style="margin:1px 0 4px">%s</div><div style="font-size:.88rem;'
        'line-height:1.6">%s</div></div>' % (
            esc(w[0]), len(ns), esc(w[1]), esc(", ".join(ns)))
        for w, ns in rows))
