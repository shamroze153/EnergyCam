"""One screen for the CEO: what is being wasted, where, who fixes it.

22 Dec 2026 (the strategy, item 5). Ten seconds on a phone, both campuses
together, and nothing else on it (?only=ceo, "CEO view" on the front page;
rooms_dashboard.ceo_figures brings the figures):

  the verdict    how many empty rooms are being cooled now, and an hour of it
  one figure     what the cameras saw spent on that in the last seven finished
                 days, and each campus's part
  to do          three things at most, dearest first: where, since when, whose
                 job it is
  better?        that week beside the one before it
  next bills     K-Electric's, foreseen, each campus
  how right      one quiet line

Nothing is worked out here that another module works out already: the rooms
and the owners are facility_manager's issues, the weeks
savings.weeks over the AC ledger's seen_waste_rs (a unit a camera SAW running
in an empty room; never the all-units estimate), the bills campus_bills.
forecast, the accuracy trust_view. Three things are chosen here, on purpose:

  * What a room costs is its part of the figure above it, the same seven days
    (`spent`). Until 23 Dec it was the issue's rupees a month: 9,150 for three
    rooms under a week of 2,200 (Shamroze: "ye amount 7 din ki hai?"), and one
    unit left on for 28 hours once was told of as if it did so all month.

  * "Since when" is when the unit was seen to start with nobody in
    (proof.episodes), not when the room emptied: 22 Dec, 141 Room 20 was empty
    from 21:49 the night before and its AC seen on from 11:01.
  * A week is set beside the last only on the rooms whose AC a camera READ in
    both. From 16-17 Dec the cameras read sixteen more rooms, and the week came
    out four times the one before; on the rooms read in both it was about the
    same (savings.read_rooms, which the scoreboard goes by too since).

Pure: figures() picks the numbers out, page() draws them. No Streamlit, no
database, no OpenCV. A figure that is missing is left out, or said to be.
"""
from datetime import datetime

from overview import css, esc, short

MOST = 3                 # things to do
NOW, AGAIN = "ac_waste_now", "ac_waste_recurring"      # facility_manager's
SILENT = "loop_silent"
# What a CEO is told of the cameras themselves, in place of a recorder's name
CAMERAS = {SILENT: "None is reporting, at either campus",
           "recorder_down": "A recorder is down%s: its rooms are not seen",
           "rooms_silent": "Some do not answer%s: their rooms are not seen"}
WORDS = ("No", "One", "Two", "Three", "Four", "Five", "Six", "Seven", "Eight",
         "Nine")


# ------------------------------------------------------------------ figures

def _open(issues):
    """The issues nobody has settled in the register, most urgent first."""
    import facility_manager as fm
    return [i for i in fm.rank(issues or []) if (i.get("state") or {}).get(
        "status", "open") in fm.OPEN]


def week(days, names):
    """What a camera saw spent on cooling empty rooms, the last seven finished
    days: {"days", "whole" (of them watched whole), "camps": [(campus, rupees;
    None where no AC of it was read)]}. None without a finished day."""
    import energy_rooms as er
    import savings
    this = [d for d in savings.weeks(days or [])[0] if d[1]]
    if not this:
        return None
    camps = []
    for n in names:
        rows = [r for d in this for r in d[1] if r.get("campus") == n]
        read = any(r.get("ac_read_h") for r in rows)
        camps.append((n, er.totals(rows)["seen_waste_rs"] if read else None))
    return {"days": len(this), "camps": camps,
            "whole": sum(1 for d in this if savings.whole(d))}


def spent(days):
    """Each room's part of week(): {(campus, room): (rupees, days it was seen
    left on with nobody in, finished days)}."""
    import savings
    this = [d for d in savings.weeks(days or [])[0] if d[1]]
    out = {}
    for d in this:
        for r in d[1]:
            rs = float(r.get("seen_waste_rs") or 0.0)
            was = out.get((r.get("campus"), r["room"]), (0.0, 0))
            out[(r.get("campus"), r["room"])] = (was[0] + rs,
                                                 was[1] + (rs >= 1.0))
    return {k: v + (len(this),) for k, v in out.items()}


def trend(days):
    """The week beside the one before it, on the rooms whose AC was read in
    both: {"now", "before" (rupees a usual week, from the days watched whole),
    "rooms", "word": "better" / "worse" / "same" / "none"}. The same within
    proof's 15%, or within what the facility manager takes as worth an issue.
    None with too few whole days on either side, or no room read in both."""
    import facility_manager as fm
    import proof
    import savings
    weeks = savings.weeks(days or [])
    rooms = (savings.read_rooms(weeks[0]) or set()) \
        & (savings.read_rooms(weeks[1]) or set())
    if not rooms or min(sum(1 for d in w if savings.whole(d))
                        for w in weeks) < savings.LEAST_DAYS:
        return None
    now, was = (7 * savings.per_day(w, "seen_waste_rs", savings.whole, rooms)
                for w in weeks)
    little = 7 * fm.WASTE_LEAST_RS
    word = ("none" if max(now, was) < little else
            "same" if abs(now - was) < max(proof.SAME_WITHIN * was, little)
            else "better" if now < was else "worse")
    return {"now": now, "before": was, "rooms": len(rooms), "word": word}


def _other(i, campus):
    """What is urgent and has no rupees: the cameras, or the issue's own words."""
    cam, when = CAMERAS.get(i["kind"]), i.get("period") or ""
    since = " " + when if when.startswith("since") else ""
    return {"place": "Cameras" if cam else campus,
            "campus": campus if cam and i["kind"] != SILENT else "",
            "do": "Bring them back" if cam else "", "on": None,
            "what": i["title"] + since if not cam else
            cam % since if "%s" in cam else cam,
            "owner": i["owner"], "rs": None, "per": ""}


def _room(room, campus, found, live, now, part):
    """One room, from its issues ({kind: issue}), what is known of it now and
    its part of the week (spent)."""
    import facility_manager as fm
    on, again = NOW in found, found.get(AGAIN)
    rs, on_days, n = part or (0.0, 0, 0)
    # what it cost these days, or tonight's to come where that is dearer
    week_rs, left = rs if again else 0, live.get("left") or 0
    return {"place": short(str(room)), "campus": campus,
            "do": "Set an off time" if not on else
            "Switch it off, then set an off time" if again else
            "Switch it off",
            "on": fm._when(live.get("since"), now) if on else None,
            "what": "with nobody in" if on else
            "Left on with nobody in" + (", %d of the last %d days" % (
                on_days, n) if on_days else ""),
            "owner": (found.get(NOW) or again)["owner"],
            "rs": max(week_rs, left) or None,
            "per": "by morning" if left > week_rs else "in %d day%s" % (
                n, "" if n == 1 else "s") if week_rs else ""}


def todo(camps, now=None, most=MOST, days=None):
    """The things to do, dearest first, a room once: [{"place", "campus",
    "do", "on" (since when its AC is on now, "" not known; None: not on now),
    "what", "owner", "rs", "per"}]. A room whose AC is left on again and again
    costs its part of the week's rupees (days: the ledger, as figures' own);
    one left on only now, what it costs till the office is in (10:00). A room
    on now is picked before a dearer one that is
    not: the sentence above says it, and has to be answered here. Silent
    cameras come before any rupees, once for both campuses: nothing else is
    known without them. The rest that has no rupees is here only when it is
    urgent, and last."""

    def dear(t):
        return -(t["rs"] or 0.0)
    silent, out, part = [], [], spent(days)
    for c in camps:
        rooms = {}
        for i in _open(c.get("issues")):
            if i["kind"] in (NOW, AGAIN):
                rooms.setdefault(i["where"].get("room"), {})[i["kind"]] = i
            elif i["severity"] in ("critical", "high"):
                (silent if i["kind"] == SILENT else out).append(
                    _other(i, c["name"]))
        out += [_room(r, c["name"], found, (c.get("live") or {}).get(r) or {},
                      now, part.get((c["name"], r))) for r, found in
                rooms.items()]
    out.sort(key=lambda t: (t["on"] is None, dear(t)))
    return silent[:1] + sorted(out[:most - len(silent[:1])], key=dear)


def figures(camps, days, now, age_min=None, bills=None, trust=None,
            units=None):
    """The dict page() draws, from what the other pages have worked out.

    camps: [{"name", "issues": facility_manager.gather()'s, "live": {room:
    {"since": its open proof.episodes start, "rs_hour", "left": night_rates.
    cost till the morning}}}]; days: the AC ledger's last fourteen finished
    days or more, both campuses in one, [(date, rows, so_far)]; now: a
    Timestamp; age_min: minutes since the cameras last reported, None for
    never; bills: campus_bills.forecast(); trust: trust_view.load(); units:
    (ACs a camera reads, all of them)."""
    import facility_manager as fm
    cost = [((c.get("live") or {}).get(i["where"].get("room")) or {}).get(
        "rs_hour") for c in camps for i in _open(c.get("issues"))
        if i["kind"] == NOW]
    names = [c["name"] for c in camps]
    fresh = age_min is not None and age_min <= fm.STALE_MIN
    return {
        "when": now.tz_convert("Asia/Karachi").strftime("%a %d %b, %H:%M"),
        "silent": None if fresh else fm._span(age_min),
        # an hour of it only where every room's is known: no sum without one
        "now": {"rooms": len(cost), "rs_hour": sum(cost) if cost and all(cost)
                else None} if fresh else None,
        "week": week(days, names), "trend": trend(days),
        "todo": todo(camps, now, days=days),
        "bills": [(n, bills[n]) for n in names if n in (bills or {})],
        # no gate on this screen: only the rows that are both campuses'
        "trust": [r for r in trust or [] if not r.get("campus")],
        "units": units if units and units[1] else None}


# ------------------------------------------------------------------ drawing

CSS = """
.cv{--bad:#d03b3b;--ok:#136c42;--c1:#9dbff5;--c2:#1f5fd0;--was:#c9ced6;
 max-width:1040px;margin:0 auto;font-variant-numeric:tabular-nums}
.cv.dk{--bad:#f87171;--ok:#4cc38a;--c1:#3f6cab;--c2:#84b2ff;--was:#5a6473}
.cv i{font-style:normal}
.cv-top{display:flex;justify-content:space-between;align-items:baseline;gap:12px;
 padding:2px 0 9px;position:relative;font-size:12.5px;color:var(--t2)}
.cv-top b{color:var(--brand);font-size:11.5px;font-weight:600;
 letter-spacing:.16em;text-transform:uppercase}
.cv-top::after{content:"";position:absolute;left:0;right:0;bottom:0;height:1px;
 background:var(--horizon);opacity:.75}
.cv-hero{position:relative;isolation:isolate;padding:15px 0 17px}
.cv-hero::before{content:"";position:absolute;z-index:-1;inset:-30px 0 0 -70px;
 background:var(--glow);pointer-events:none;
 -webkit-mask-image:linear-gradient(90deg,transparent,#000 30%);
 mask-image:linear-gradient(90deg,transparent,#000 30%)}
.cv-say{font-family:var(--serif);font-size:24px;font-weight:400;line-height:1.24;
 letter-spacing:-.02em;text-wrap:balance}
.cv-say b{font-weight:500}.cv-say .bad{color:var(--bad)}
.cv-n{font-size:58px;font-weight:300;letter-spacing:-.04em;line-height:1;
 margin-top:17px;color:var(--hero)}
.cv-l{font-size:14.5px;line-height:1.4;color:var(--t2);margin-top:6px}
.cv-split{display:flex;gap:3px;margin-top:12px}
.cv-split i{height:8px;min-width:4px;border-radius:4px;background:var(--c1)}
.cv-split .b,.cv-key .b{background:var(--c2)}
.cv-key{display:flex;flex-wrap:wrap;justify-content:space-between;gap:2px 14px;
 margin-top:7px;font-size:13.5px;color:var(--t2)}
.cv-key i{display:inline-block;width:8px;height:8px;border-radius:50%;
 background:var(--c1);margin-right:6px}
.cv-key b{font-weight:600;color:var(--t1);margin-left:3px}
.cv-card{background:var(--s1);border:1px solid var(--line);border-radius:20px;
 box-shadow:var(--shadow);padding:14px 16px}
.cv-h{display:flex;flex-wrap:wrap;justify-content:space-between;
 align-items:baseline;gap:0 12px}
.cv-h b{font-family:var(--serif);font-size:18.5px;font-weight:450;
 letter-spacing:-.015em}
.cv-h span{font-size:12px;color:var(--t2)}
.cv-do{display:flex;gap:12px;align-items:baseline;padding:10px 0;
 margin-top:10px;border-top:1px solid var(--line)}
.cv-do>div{flex:1 1 0;min-width:0}.cv-do>div+div{flex:none;text-align:right}
.cv-do+.cv-do{margin-top:0}
.cv-do:last-child{padding-bottom:0}
.cv-do .p{font-size:15.5px;font-weight:600;line-height:1.3}
.cv-do small{font-size:12.5px;font-weight:400;letter-spacing:0;color:var(--t2);
 white-space:nowrap}
.cv-do .r{font-size:19px;font-weight:400;letter-spacing:-.025em;line-height:1.3;
 white-space:nowrap}
.cv-do .r small{display:block}
.cv-do .w{font-size:13.5px;line-height:1.4;color:var(--t2);margin-top:3px;
 text-wrap:pretty}
.cv-do .w b{font-weight:500;color:var(--t1)}
.cv-do .w i{color:var(--bad)}
.cv-do .o{display:inline-block;font-size:12px;font-weight:600;line-height:1.45;
 padding:2px 10px;margin-top:3px;border-radius:99px;background:var(--pill-bg);
 color:var(--pill-fg)}
.cv-2{display:grid;grid-template-columns:1fr 1fr;gap:10px;margin-top:10px}
.cv-2>:only-child{grid-column:1/-1}
.cv-2 .cv-card{padding:12px 13px}
.cv-2 .k{font-size:12px;color:var(--t2)}
.cv-2 .g{font-family:var(--serif);font-size:18.5px;font-weight:450;
 letter-spacing:-.015em;line-height:1.2;margin:3px 0 8px}
.cv-2 .g.ok{color:var(--ok)}.cv-2 .g.bad{color:var(--bad)}
.cv-2 small{display:block;font-size:12px;line-height:1.4;color:var(--t2);
 margin-top:7px;text-wrap:pretty}
.cv-b{display:grid;grid-template-columns:auto minmax(0,1fr) auto;gap:5px 8px;
 align-items:center;font-size:12.5px;color:var(--t2)}
.cv-b i{display:block;height:8px;min-width:3px;border-radius:4px;
 background:var(--c2)}
.cv-b i.was{background:var(--was)}
.cv-b b{font-weight:600;color:var(--t1);text-align:right}
.cv-m{display:flex;justify-content:space-between;align-items:baseline;gap:4px;
 font-size:12px;color:var(--t2);padding-top:3px;white-space:nowrap}
.cv-m b{font-size:clamp(15px,4.3vw,17px);font-weight:400;letter-spacing:-.025em;
 color:var(--t1)}
.cv-back{display:inline-block;margin:10px 0 0;padding:8px 2px;font-size:13px;
 color:var(--t2)!important;text-decoration:none}
.cv-q{font-size:12px;line-height:1.5;color:var(--t2);margin:12px 2px 0;
 text-wrap:pretty}
@media(min-width:860px){.cv-g{display:grid;grid-template-columns:5fr 6fr;
 gap:36px;align-items:center;margin-top:18px}
 .cv-say{font-size:34px}.cv-n{font-size:92px;margin-top:26px}
 .cv-l{font-size:16px;margin-top:10px}.cv-split{margin-top:22px}
 .cv-key{font-size:15px}.cv-card{padding:20px 24px}
 .cv-h b,.cv-2 .g{font-size:21px}.cv-do{padding:14px 0;margin-top:14px}
 .cv-do .p{font-size:17px}.cv-do .r{font-size:22px}.cv-do .w{font-size:14.5px}
 .cv-2{grid-template-columns:5fr 6fr;gap:36px;margin-top:24px}
 .cv-2 .cv-card{padding:18px 24px}
 .cv-2 .k,.cv-2 small,.cv-h span{font-size:13px}.cv-b{font-size:14px}
 .cv-ms{display:flex;gap:44px}.cv-m{display:block;font-size:14px}
 .cv-m b{display:block;font-size:30px;font-weight:300;line-height:1.25}
 .cv-q{font-size:13px;margin-top:18px}}
"""


def style(mode):
    return css(mode) + "\n\n<style>%s</style>\n\n" % CSS.replace("\n", "")


def _tens(rs):
    """To the nearest ten: a rating at half duty is no better than that."""
    return int(round(rs / 10.0)) * 10


def _rs(v):
    return "Rs&nbsp;%s" % format(int(round(v)), ",")


def _count(n, what):
    return "%s %s%s" % (WORDS[n] if n < len(WORDS) else n, what,
                        "" if n == 1 else "s")


def verdict(f):
    """The day in one sentence (HTML)."""
    if not f["now"]:
        return ("The cameras have <b>%s</b>, so right now is not known." % (
            "been silent for " + f["silent"] if f["silent"]
            else "not reported yet"))
    n, cost = f["now"]["rooms"], f["now"]["rs_hour"]
    if not n:
        return "No camera sees an empty room being cooled right now."
    return '<b class="bad">%s</b> %s being cooled right now%s.' % (
        _count(n, "empty room"), "is" if n == 1 else "are",
        ", at about <b>%s&nbsp;an&nbsp;hour</b>" % _rs(cost) if cost else "")


def _week_html(w):
    parts = [(n, None if rs is None else _tens(rs))
             for n, rs in (w or {}).get("camps") or []]
    known = [rs for _, rs in parts if rs is not None]
    if not known:
        return ('<div class="cv-l">What the last days cost is not known: %s.'
                '</div>' % ("no camera could read an AC" if w else
                            "no finished day was watched"))
    bar = "".join('<i class="%s" style="flex:%d 1 0"></i>' % ("ab"[k % 2], rs)
                  for k, (_, rs) in enumerate(parts) if rs)
    return (
        '<div class="cv-n">%s</div><div class="cv-l">spent cooling empty '
        'rooms, last %s%s (estimate)</div>%s<div class="cv-key">%s</div>' % (
            _rs(sum(known)),                 # the parts below add up to it
            "day" if w["days"] == 1 else "%d days" % w["days"],
            "" if w["whole"] == w["days"] else
            ", %d of them watched whole" % w["whole"],
            '<div class="cv-split">%s</div>' % bar if bar else "",
            "".join('<span><i class="%s"></i>%s <b>%s</b></span>' % (
                "ab"[k % 2], esc(n), "not read" if rs is None else _rs(rs))
                for k, (n, rs) in enumerate(parts))))


def _todo_html(rows, known=True):
    """known: the cameras report and the week was watched -- an empty list is
    "nothing to do" only then, and else no card at all."""
    if not rows:
        return ('<div class="cv-card"><div class="cv-h"><b>Nothing to do</b>'
                '<span>No AC a camera can read is left on often enough to '
                'chase.</span></div></div>') if known else ""
    # the unit is said once, over the column, unless the rows' differ
    pers = {t["per"] for t in rows if t["rs"]}
    one = len(pers) == 1 and pers != {"by morning"}
    out = []
    for t in rows:
        why = esc(t["what"])
        if t["on"] is not None:
            why = "<i>On %s</i> %s" % ("since " + esc(t["on"]) if t["on"]
                                       else "now", why)
        out.append(
            '<div class="cv-do"><div><div class="p">%s%s</div><div class="w">'
            '%s%s.</div></div><div>%s<span class="o">%s</span></div></div>' % (
                esc(t["place"]),
                "&ensp;<small>%s</small>" % esc(t["campus"])
                if t["campus"] else "",
                "<b>%s.</b> " % esc(t["do"]) if t["do"] else "", why,
                '<div class="r">%s%s</div>' % (
                    _rs(_tens(t["rs"])), "" if one else
                    "<small>%s</small>" % esc(t["per"])) if t["rs"] else "",
                esc(t["owner"])))
    return ('<div class="cv-card"><div class="cv-h"><b>%s to do</b><span>%s'
            '</span></div>%s</div>' % (
                _count(len(rows), "thing"), "spent %s" % esc(
                    min(pers).replace("in ", "in the same ")) if one
                else "estimated cost" if pers else "",
                "".join(out)))


def _trend_html(t):
    card = ('<div class="cv-card"><div class="k">Against last week</div>'
            '<div class="g%s">%s</div>%s</div>')
    if not t:
        return card % ("", "Too early to say", "<small>Too few days watched in "
                       "both weeks.</small>")
    now, was = _tens(t["now"]), _tens(t["before"])
    pct = " %d%%" % abs(round(100.0 * (t["now"] / t["before"] - 1))) \
        if t["before"] else ""
    cls, say = {"none": ("", "Next to nothing"), "same": ("", "About the same"),
                "better": (" ok", "Better:%s less" % pct),
                "worse": (" bad", "Worse:%s more" % pct)}[t["word"]]
    bars = "".join(
        '<span>%s</span><i class="%s" style="width:%.0f%%"></i><b>%s</b>' % (
            name, c, 100.0 * v / max(now, was, 1), _rs(v))
        for name, c, v in (("This", "", now), ("Last", "was", was)))
    return card % (cls, say, '<div class="cv-b">%s</div><small>Estimates, for '
                   'the %s cameras read in both weeks.</small>' % (
                       bars, "room" if t["rooms"] == 1
                       else "%d rooms" % t["rooms"]))


def _bills_html(bills):
    if not bills:
        return ""
    import campus_bills as cb
    names = [datetime.strptime(b["month"], "%Y-%m").strftime("%B")
             for _, b in bills]
    # 23 Dec: 140-H's December bill had come while this foretold it, so the
    # campuses may wait for bills of different months
    month = names[0] if len(set(names)) == 1 else "The next"
    how = [n + (" by its meters" if b.get("by") == "meters" else
                " from past bills" + (
                    ", usually within %.0f%%" % b["miss"]
                    if b["miss"] is not None else "")) for n, b in bills]
    return (
        '<div class="cv-card"><div class="k">K-Electric, foreseen</div><div '
        'class="g">%s bills</div><div class="cv-ms">%s</div><small>%s</small>'
        '</div>' % (
            month, "".join(
                '<div class="cv-m"><span>%s</span><b>Rs&nbsp;%s&nbsp;lakh</b>'
                '</div>' % (esc(n) + ("" if month in names else ", " + m[:3]),
                            cb.lakh(b["rs"]))
                for (n, b), m in zip(bills, names)),
            esc("Estimates: %s." % "; ".join(how))))


def _quiet(f):
    import trust_view
    bits = []
    if f["trust"]:
        bits.append("How right, checked by eye: %s." % esc(
            trust_view.brief(f["trust"])))
    if f["units"]:
        bits.append("Counts the %d of %d ACs a camera can read." % tuple(
            f["units"]))
    return '<div class="cv-q">%s</div>' % " ".join(bits) if bits else ""


def page(mode, f, back=None):
    """The screen, from figures()'s dict; back: the way to the other pages."""
    return style(mode) + (
        '<div class="ec cv%s"><div class="cv-top"><b>Both campuses</b><span>%s'
        '</span></div><div class="cv-g"><div class="cv-hero"><div class='
        '"cv-say">%s</div>%s</div>%s</div><div class="cv-2">%s%s</div>%s%s</div>'
        % (" dk" if mode == "dark" else "", esc(f["when"]), verdict(f),
           _week_html(f["week"]),
           _todo_html(f["todo"], bool(f["now"] and f["week"])),
           _trend_html(f["trend"]), _bills_html(f["bills"]), _quiet(f),
           '<a class="cv-back" target="_self" href="%s">&larr; All pages</a>'
           % esc(back) if back else ""))
