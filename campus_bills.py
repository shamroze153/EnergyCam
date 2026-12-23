"""K-Electric bills of all three campuses, month by month (17 Dec 2026).

Shamroze: "pta chale k c ka ktna kharcha h d ka ktna h ka ktna, electricity
ka mahine ka avg sardio me ktna garmio me ktna". The bills came from KE's own
chat bot (its "Bill Summary Generation": 24 months a meter, and the latest
duplicate bill), into bills/ on the laptop -- with the account numbers, so
never in git. `python campus_bills.py import` turns them into
campus_bills.csv: campus, meter, covers, sanctioned kW, month, units, rupees,
the latest bill's MDI. No account number, meter serial, name or address.

The meters table (sql/06) is 140-H's two meters and every page reads it as
140-H's, so 141's meters live here instead -- 140-H's two too, so the three
campuses come from one source and are compared like for like.

A KE bill named for month X is the use from about the 7th of X-1 to the 7th
of X. Winter = the use of Dec-Feb (bills Jan-Mar); summer = the use of
May-Aug (bills Jun-Sep). A bill more than three times its meter's usual
month (a catch-up after a meter change, 140-H first floor's July 2026) is
counted in the money paid but left out of the averages, and said so.
"""

import csv
import html
import os
from statistics import median

HERE = os.path.dirname(os.path.abspath(__file__))
CSV = os.path.join(HERE, "campus_bills.csv")
FIELDS = ["campus", "meter", "covers", "sanctioned_kw", "month", "units",
          "rs", "mdi_kw"]
CAMPUSES = ["140-H", "141-C", "141-D"]
WINTER = (1, 2, 3)          # bills of Jan-Mar = the use of Dec-Feb
SUMMER = (6, 7, 8, 9)       # bills of Jun-Sep = the use of May-Aug
MONTHS = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()


def load(path=CSV):
    if not os.path.exists(path):
        return []
    out = []
    for r in csv.DictReader(open(path, encoding="utf-8")):
        out.append(dict(r, units=float(r["units"] or 0), rs=float(r["rs"] or 0),
                        sanctioned_kw=float(r["sanctioned_kw"] or 0),
                        mdi_kw=float(r["mdi_kw"]) if r.get("mdi_kw") else None))
    return out


# 140-H's two meters stand in the database too, typed on the Energy tab from
# the paper bill. 23 Dec: the two had drifted apart -- the November bill was
# only here, December's only there -- so the Energy tab drew no November and
# the CEO view foretold a December bill (Rs 11 lakh) that had come (Rs 7.4).
TYPED = {"gf_basement": "140-H no. 1", "first_cafe": "140-H no. 2"}


def filled(bills, rows=None):
    """The typed bills (a DataFrame) with the months only this file has:
    named by the month, as the back of the bill's rows are."""
    import pandas as pd
    import bill_entry as be
    if bills is None or not len(bills):
        return bills
    have = {(m, "%04d-%02d" % be.ke_month(pd.Timestamp(a), pd.Timestamp(b)))
            for m, a, b in zip(bills["meter"], bills["period_start"],
                               bills["period_end"])}
    codes = {v: k for k, v in TYPED.items() if k in set(bills["meter"])}
    new = []
    for r in load() if rows is None else rows:
        code = codes.get(r["meter"])
        if code and (code, r["month"]) not in have and r["units"] > 0:
            a, b = be.month_period(*map(int, r["month"].split("-")))
            new.append({"meter": code, "period_start": a, "period_end": b,
                        "units": r["units"], "amount_rs": r["rs"],
                        "note": "from K-Electric's list of bills"})
    if not new:
        return bills
    return pd.concat([bills, pd.DataFrame(new)], ignore_index=True)


def with_typed(rows, bills):
    """These rows with the typed bills newer than them, where every one of
    the campus's meters has one: `bills` as analysis_view.enrich_bills gives
    them."""
    rows = [dict(r) for r in rows]
    if bills is None or not len(bills) or not rows:
        return rows
    last = {}
    for r in rows:
        if r["meter"] not in last or r["month"] > last[r["meter"]]["month"]:
            last[r["meter"]] = r
    got = {}
    for m, billed, units, rs in zip(bills["meter"], bills["billed"],
                                    bills["units"], bills["amount_rs"]):
        old = last.get(TYPED.get(m))
        k = billed.strftime("%Y-%m")
        if old and k > old["month"]:
            got.setdefault((old["campus"], k), {})[old["meter"]] = dict(
                old, month=k, units=float(units), rs=float(rs), mdi_kw=None)
    for (campus, k), new in sorted(got.items()):
        if set(new) >= {m for m, r in last.items() if r["campus"] == campus}:
            rows += new.values()
    return rows


def mark_catch_ups(rows):
    """r["catch_up"] = True where a bill is over three times its meter's
    usual month (median of its non-zero months) and over 1,000 units."""
    by = {}
    for r in rows:
        by.setdefault(r["meter"], []).append(r["units"])
    for r in rows:
        usual = median([u for u in by[r["meter"]] if u > 0] or [0])
        r["catch_up"] = bool(usual and r["units"] > 3 * usual
                             and r["units"] > 1000)
    return rows


def label(month):
    y, m = month.split("-")
    return "%s %s" % (MONTHS[int(m) - 1], y[2:])


def _shift(month, k):
    y, m = map(int, month.split("-"))
    m += k
    while m < 1:
        y, m = y - 1, m + 12
    while m > 12:
        y, m = y + 1, m - 12
    return "%04d-%02d" % (y, m)


def summary(rows, bills=None, pace=None):
    """Per campus (and 141-C/D together): the last 12 bills' units and
    rupees, the 12 before, the average month, winter and summer months,
    rupees a unit; the meters' table; the months for a chart. bills, pace:
    for the next bill alone (with_typed, forecast)."""
    typed = with_typed(rows, bills)
    rows = mark_catch_ups([dict(r) for r in rows])
    if not rows:
        return None
    last = max(r["month"] for r in rows)
    y12 = {_shift(last, -k) for k in range(12)}
    p12 = {_shift(last, -k) for k in range(12, 24)}
    groups = {c: [r for r in rows if r["campus"] == c] for c in CAMPUSES}
    groups["141-C/D"] = groups["141-C"] + groups["141-D"]
    camp = {}
    for c, rs in groups.items():
        if not rs:
            continue
        mon = {}
        for r in rs:
            m = mon.setdefault(r["month"], {"units": 0.0, "rs": 0.0,
                                            "catch_up": False})
            m["units"] += r["units"]
            m["rs"] += r["rs"]
            m["catch_up"] |= r["catch_up"]

        def tot(keys, what):
            return sum(mon[k][what] for k in keys if k in mon)

        def avg(test):
            ks = [k for k in mon if test(k) and not mon[k]["catch_up"]]
            if not ks:
                return None
            return {"units": sum(mon[k]["units"] for k in ks) / len(ks),
                    "rs": sum(mon[k]["rs"] for k in ks) / len(ks),
                    "n": len(ks)}
        mo = lambda k: int(k[5:])
        d = {"units": tot(y12, "units"), "rs": tot(y12, "rs"),
             "prev_units": tot(p12, "units"), "prev_rs": tot(p12, "rs"),
             "month": avg(lambda k: k in y12),
             "winter": avg(lambda k: mo(k) in WINTER),
             "summer": avg(lambda k: mo(k) in SUMMER),
             "catch_ups": sorted(k for k in mon if mon[k]["catch_up"]),
             "meters": len({r["meter"] for r in rs})}
        d["rs_unit"] = d["rs"] / d["units"] if d["units"] else None
        # Like for like (17 Dec): the change against the 12 before counts
        # only months billed in both years, and leaves out a catch-up bill
        # (a meter changed; months of low readings came at once) together
        # with its month a year before. 140-H no. 2's July-26 bill of 41,145
        # units had made 140-H's year read +25%.
        cu = {k for k in mon if mon[k]["catch_up"]}
        same = [k for k in y12 if k in mon and _shift(k, -12) in mon
                and k not in cu and _shift(k, -12) not in cu]
        now_u = sum(mon[k]["units"] for k in same)
        then_u = sum(mon[_shift(k, -12)]["units"] for k in same)
        d["change"] = (now_u / then_u - 1) * 100 if then_u else None
        d["skipped"] = sorted(k for k in cu if k in y12 or k in p12)
        camp[c] = d
    meters = []
    for code in sorted({r["meter"] for r in rows},
                       key=lambda m: (m.split(" ")[0], int(m.split("no. ")[1]))):
        rs = sorted((r for r in rows if r["meter"] == code),
                    key=lambda r: r["month"])
        y = [r for r in rs if r["month"] in y12]
        lastb = rs[-1]
        meters.append({"meter": code, "campus": rs[0]["campus"],
                       "covers": rs[0]["covers"],
                       "sanctioned_kw": rs[0]["sanctioned_kw"],
                       "units": sum(r["units"] for r in y),
                       "rs": sum(r["rs"] for r in y),
                       # a meter with no bill for the latest month: none
                       "last_units": lastb["units"] if lastb["month"] == last
                       else None,
                       "last_rs": lastb["rs"] if lastb["month"] == last
                       else None,
                       "mdi_kw": lastb["mdi_kw"],
                       "catch_ups": [r["month"] for r in rs if r["catch_up"]]})
    chart = []
    for c in CAMPUSES:
        mon = {}
        for r in groups[c]:
            mon[r["month"]] = mon.get(r["month"], 0.0) + r["rs"]
        chart += [(k, c, v) for k, v in sorted(mon.items())]
    return {"last": last, "first": min(r["month"] for r in rows),
            "campus": camp, "meters": meters, "chart": chart,
            "next": forecast(typed, pace), "jumps": jumps(rows)}


# ------------------------------------------------- before and after (17 Dec)
# Shamroze: "energy cam ac band krwana wla na is software se islea pehle k
# bills vs after k tm bnaogy". The alerts that get ACs switched off began
# on 3 Dec 2026 (proof.ALERTS_SINCE). A KE bill named for month X is read
# about the 7th of X, so the first bill wholly after a start on the 1st-7th
# is the next month's, after the 7th the one after that.
SINCE = "2026-12-03"
READ_DAY = 7


def first_after(since=SINCE):
    y, m, d = map(int, since.split("-"))
    return _shift("%04d-%02d" % (y, m), 1 if d <= READ_DAY else 2)


def before_after(rows, since=SINCE):
    """Each campus's bills from the first one wholly after `since`, beside
    the same month a year before. -> {"since", "first", "campus": {c:
    {"pairs": [(month, units_before, rs_before, units_after, rs_after)],
    "target": (month, units, rs) -- the year-before bill of the first after
    month, the one to beat}}}"""
    first = first_after(since)
    out = {"since": since, "first": first, "campus": {}}
    for c in CAMPUSES:
        mon = {}
        for r in rows:
            if r["campus"] == c:
                m = mon.setdefault(r["month"], [0.0, 0.0])
                m[0] += r["units"]
                m[1] += r["rs"]
        if not mon:
            continue
        ago = _shift(first, -12)
        pairs = [(k, mon[_shift(k, -12)][0], mon[_shift(k, -12)][1],
                  mon[k][0], mon[k][1]) for k in sorted(mon)
                 if k >= first and _shift(k, -12) in mon]
        out["campus"][c] = {"pairs": pairs, "target": (
            ago, mon[ago][0], mon[ago][1]) if ago in mon else None}
    return out


def _pct(a, b):
    return (a / b - 1) * 100 if b else None


def before_after_html(ba, camera=None, mode="dark"):
    """The short card: a line a campus, before and after, and the cameras'
    own before and after (`camera`, a sentence) under it."""
    dark = mode != "light"
    fg, mute, card, line = (("#e8eef8", "#9fb0c8", "#16213a", "#2a3a5c")
                            if dark else
                            ("#1b2638", "#5b6b82", "#ffffff", "#dfe6f0"))
    y, m, d = ba["since"].split("-")
    rows = []
    for c in CAMPUSES:
        x = ba["campus"].get(c)
        if not x:
            continue
        if x["pairs"]:
            ub = sum(p[1] for p in x["pairs"])
            rb = sum(p[2] for p in x["pairs"])
            ua = sum(p[3] for p in x["pairs"])
            ra = sum(p[4] for p in x["pairs"])
            ch = _pct(ra, rb) or 0.0
            cu = _pct(ua, ub) or 0.0
            col = "#2ea36b" if ch < 0 else "#e0533d"
            rows.append(
                "<tr><td><b>%s</b></td><td>Rs %s lakh<br><span>%s units</span>"
                "</td><td>Rs %s lakh<br><span>%s units</span></td>"
                '<td style="color:%s;font-weight:700">%s%.0f%%<br><span>%s%.0f%% '
                "units</span></td></tr>"
                % (c, lakh(rb), n(ub), lakh(ra), n(ua), col,
                   "+" if ch >= 0 else "", ch, "+" if cu >= 0 else "", cu))
        elif x["target"]:
            t = x["target"]
            rows.append("<tr><td><b>%s</b></td><td>Rs %s lakh<br><span>%s "
                        "units</span></td><td colspan=2><span>waiting for "
                        "the %s bill</span></td></tr>"
                        % (c, lakh(t[2]), n(t[1]), label(ba["first"])))
    head = (("Bills of the same months a year before" if any(
        x["pairs"] for x in ba["campus"].values()) else
        "%s bill, a year before" % label(_shift(ba["first"], -12))))
    return (
        "<style>.ba{background:%s;border:1px solid %s;border-radius:14px;"
        "padding:14px 16px;color:%s;margin:4px 0 14px}.ba .t{margin:0 0 4px;"
        "font-size:1.2rem;font-weight:700}.ba .m{color:%s;font-size:.85rem}.ba table{width:100%%;"
        "border-collapse:collapse;margin-top:8px}.ba td,.ba th{padding:6px;"
        "border-bottom:1px solid %s;text-align:left;font-size:.95rem}"
        ".ba th{color:%s;font-weight:600;font-size:.8rem}.ba span{color:%s;"
        "font-size:.8rem}</style>"
        '<div class="ba"><div class="t">Before and after the camera alerts</div>'
        '<div class="m">The camera alerts to switch off ACs in empty rooms '
        "began on %d %s %s. KE's first bill wholly after that is the %s bill "
        "(meters read about the 7th).</div>"
        "<table><tr><th>Campus</th><th>Before: %s</th><th>After</th>"
        "<th>Change</th></tr>%s</table>%s</div>"
        % (card, line, fg, mute, line, mute, mute, int(d),
           MONTHS[int(m) - 1], y, label(ba["first"]), head, "".join(rows),
           ('<div class="m" style="margin-top:8px">%s</div>'
            % html.escape(camera)) if camera else ""))


def before_after_chat(ba, camera=None):
    out = ["**Before vs after the camera alerts**",
           "Alerts since %s. First whole bill after: **%s**." % (
               "3 Dec 2026" if ba["since"] == SINCE else ba["since"],
               label(ba["first"]))]
    for c in CAMPUSES:
        x = ba["campus"].get(c)
        if not x:
            continue
        if x["pairs"]:
            rb = sum(p[2] for p in x["pairs"])
            ra = sum(p[4] for p in x["pairs"])
            out.append("• %s: Rs %s → Rs %s lakh (%+.0f%%)"
                       % (c, lakh(rb), lakh(ra), _pct(ra, rb) or 0.0))
        elif x["target"]:
            out.append("• %s: to beat Rs %s lakh (%s)" % (
                c, lakh(x["target"][2]), label(x["target"][0])))
    if camera:
        out.append(camera)
    return out


# ------------------------------------------------------------------ words

# ------------------------------------- next bill and bills that jump (17 Dec)
# Shamroze: "kro na ye sb bhi" (Claude's idea 4: each campus's next bill
# before KE's comes, and a word when a bill jumps). From the bills alone:
# the same month a year before, times how the last three months ran
# against the same three a year before; rupees at the last three months'
# rupees a unit. Back-tested on every month that had a year before: the
# typical miss is said beside it (17 Dec 2026: 141-C/D 4%, 140-H 14% --
# the solar and the first floor's new meter moved 140-H's year).
JUMP = 1.2           # a bill 20% over the bigger of last month and a year ago
JUMP_UNITS = 300     # ... and by this many units (small meters move a lot)


def _months(rows, campus):
    mon = {}
    for r in rows:
        if campus == r["campus"] or (campus == "141-C/D"
                                     and r["campus"] != "140-H"):
            m = mon.setdefault(r["month"], [0.0, 0.0, False])
            m[0] += r["units"]
            m[1] += r["rs"]
            m[2] |= bool(r.get("catch_up"))
    return mon


def _guess(mon, target, k=3):
    """(units, rs a unit) for `target` from the months before it, or None."""
    ago = _shift(target, -12)
    if ago not in mon or mon[ago][2]:
        return None
    pairs = [(mon[m], mon[_shift(m, -12)]) for m in
             (_shift(target, -i) for i in range(1, k + 1))
             if m in mon and _shift(m, -12) in mon and not mon[m][2]
             and not mon[_shift(m, -12)][2]]
    if len(pairs) < 2 or not sum(b[0] for _, b in pairs):
        return None
    ratio = sum(a[0] for a, _ in pairs) / sum(b[0] for _, b in pairs)
    units_now = sum(a[0] for a, _ in pairs)
    rate = sum(a[1] for a, _ in pairs) / units_now if units_now else None
    return mon[ago][0] * ratio, rate


def forecast(rows, pace=None):
    """{campus: {"month", "units", "rs", "miss" (typical %, back-tested),
    "tested"}} for the bill after each campus's latest one. pace: {campus:
    {"month", "units", "rs"}} where the meters are read daily: that bill is
    what they say (`by` "meters"), not what other years do."""
    rows = mark_catch_ups([dict(r) for r in rows])
    if not rows:
        return {}
    out = {}
    for c in CAMPUSES + ["141-C/D"]:
        mon = _months(rows, c)
        if not mon:
            continue
        nxt = _shift(max(mon), 1)
        p = (pace or {}).get(c)
        if p and p.get("rs") and p["month"] >= nxt:
            out[c] = {"month": p["month"], "units": p["units"],
                      "rs": p["rs"], "miss": None, "tested": 0,
                      "by": "meters"}
            continue
        g = _guess(mon, nxt)
        if not g or g[1] is None:
            continue
        misses = sorted(abs(t[0] / mon[k][0] - 1) * 100 for k, t in (
            (k, _guess(mon, k)) for k in mon) if t and mon[k][0]
            and not mon[k][2])
        out[c] = {"month": nxt, "units": g[0], "rs": g[0] * g[1],
                  "miss": misses[len(misses) // 2] if misses else None,
                  "tested": len(misses)}
    return out


def jumps(rows, month=None):
    """The latest bill's meters 20%+ (and 300+ units) over the bigger of the
    month before and the same month a year before: [{"meter", "covers",
    "month", "units", "base", "pct"}], biggest first."""
    if not rows:
        return []
    month = month or max(r["month"] for r in rows)
    by = {}
    for r in rows:
        by.setdefault(r["meter"], {})[r["month"]] = r
    out = []
    for m, mon in by.items():
        r = mon.get(month)
        if not r:
            continue
        base = max((mon[k]["units"] for k in (_shift(month, -1),
                                               _shift(month, -12)) if k in mon),
                   default=0.0)
        if r["units"] > JUMP * base and r["units"] - base >= JUMP_UNITS:
            out.append({"meter": m, "covers": r["covers"], "month": month,
                        "units": r["units"], "base": base,
                        "pct": (r["units"] / base - 1) * 100 if base else None})
    return sorted(out, key=lambda j: -(j["units"] - j["base"]))


def jump_text(j):
    return "%s (%s): %s units, %s" % (
        j["meter"], j["covers"], n(j["units"]),
        "was %s" % n(j["base"]) if j["pct"] is None
        else "+%.0f%% on %s" % (j["pct"], n(j["base"])))


def mail_lines(rows, bills=None, pace=None):
    """The Monday mail's KE lines: each campus's next bill and the latest
    bill's jumps (weekly_report). bills, pace: with_typed, forecast."""
    fc, js = forecast(with_typed(rows, bills), pace), jumps(rows)
    out = []
    for c in CAMPUSES:
        f = fc.get(c)
        if f:
            out.append("%s, %s bill: about %s units, Rs %s lakh (%s)"
                       % (c, label(f["month"]), n(f["units"]), lakh(f["rs"]),
                          basis(f)))
    for j in js:
        out.append("Jumped in the %s bill: %s" % (label(j["month"]),
                                                  jump_text(j)))
    return out


def basis(f):
    """What a next bill rests on, in three or four words."""
    if f.get("by") == "meters":
        return "its meters' pace so far"
    return "estimate" + (", usually within %.0f%%" % f["miss"]
                         if f.get("miss") is not None else "")


def lakh(v):
    return "%.1f" % (v / 1e5) if v is not None else "?"


def n(v):
    return "{:,.0f}".format(v) if v is not None else "?"


def chat_lines(s):
    """Short, Kineto's way: a line a campus, the season, a chart."""
    if not s:
        return ["No K-Electric bills on the page yet."]
    out = ["**Last 12 bills** (to %s):" % label(s["last"])]
    for c in CAMPUSES:
        d = s["campus"].get(c)
        if d:
            out.append("• **%s**: Rs %s lakh — about Rs %s lakh a month"
                       % (c, lakh(d["rs"]), lakh(d["month"]["rs"])))
    for c in CAMPUSES:
        d = s["campus"].get(c)
        if d and d["winter"] and d["summer"]:
            out.append("• %s: winter Rs %s lakh, summer Rs %s lakh a month"
                       % (c, lakh(d["winter"]["rs"]), lakh(d["summer"]["rs"])))
    fc = s.get("next") or {}
    if fc:
        out.append("**Next bills, estimates:** %s" % " · ".join(
            "%s (%s) Rs %s lakh" % (c, label(fc[c]["month"]),
                                    lakh(fc[c]["rs"]))
            for c in CAMPUSES if c in fc))
    for j in (s.get("jumps") or [])[:3]:
        out.append("⚠️ Jumped: %s" % jump_text(j))
    out.append({"chart": [(c, round(s["campus"][c]["month"]["rs"]))
                          for c in CAMPUSES if c in s["campus"]],
                "title": "Average month, Rs", "unit": "Rs"})
    return out


def page_html(s, mode="dark", part="all"):
    """The cards and tables (the chart is drawn by the page). part: "cards"
    (the four cards), "detail" (the tables under them) or "all"."""
    if not s:
        return ("<p>No K-Electric bills yet: run "
                "<code>python campus_bills.py import</code> on the laptop.</p>")
    dark = mode != "light"
    fg, mute, card, line, acc = (("#e8eef8", "#9fb0c8", "#16213a", "#2a3a5c",
                                  "#f08a24") if dark else
                                 ("#1b2638", "#5b6b82", "#ffffff", "#dfe6f0",
                                  "#e8710a"))
    e = html.escape
    css = ("<style>.cb{color:%s;font-family:inherit}.cb .g{display:grid;"
           "grid-template-columns:repeat(4,1fr);gap:10px;margin:6px 0 14px}"
           "@media(max-width:700px){.cb .g{grid-template-columns:1fr 1fr}}"
           ".cb .k{background:%s;border:1px solid %s;"
           "border-radius:12px;padding:12px 14px}.cb .k h4{margin:0 0 4px;"
           "color:%s;font-size:1.05rem}.cb .big{font-size:1.35rem;font-weight:700;line-height:1.3;white-space:nowrap}"
           ".cb .m{color:%s;font-size:.85rem}.cb table{width:100%%;"
           "border-collapse:collapse;font-size:.85rem}"
           "@media(max-width:760px){.cb table{display:block;overflow-x:auto}}"
           ".cb td,.cb th{padding:5px 6px;"
           "border-bottom:1px solid %s;text-align:right}.cb td:first-child,"
           ".cb th:first-child,.cb td.l,.cb th.l{text-align:left}"
           ".cb td:first-child{white-space:nowrap}.cb .w{color:#4aa3ff}"
           ".cb .s{color:#ff7a45}.cb .bad{color:#ff5a5a;font-weight:700}</style>"
           % (fg, card, line, acc, mute, line))
    out = [css, '<div class="cb">']
    # 17 Dec, Shamroze: "bht zada content na dekhe energy p" -- a card says
    # the year, the month, winter and summer; the rest is "detail"
    out.append('<div class="g">')
    fc = s.get("next") or {}
    for c in CAMPUSES + ["141-C/D"]:
        d = s["campus"].get(c)
        if not d:
            continue
        f = fc.get(c)
        nxt = ('<div class="m" title="%s">Next (%s) ≈ <b>Rs %s lakh</b>%s'
               '</div>' % (
                   "the bill under way, at the pace its meters are read at"
                   if f.get("by") == "meters" else
                   "an estimate from the bills: the same month a year "
                   "before, as the last three months ran%s" % (
                       ", back-tested on %d months" % f["tested"]
                       if f["tested"] else ""),
                   label(f["month"]), lakh(f["rs"]),
                   ", by its meters" if f.get("by") == "meters" else
                   " ±%.0f%%" % f["miss"] if f["miss"] is not None else "")
               if f else "")
        out.append(
            '<div class="k"><h4>%s</h4><div class="big">Rs %s lakh</div>'
            '<div class="m">a year (last 12 bills)</div>'
            '<div><b>Rs %s lakh</b> a month</div>'
            '<div class="m"><span class="w">Winter</span> %s · '
            '<span class="s">Summer</span> %s lakh</div>%s</div>'
            % (e(c), lakh(d["rs"]), lakh(d["month"]["rs"]),
               lakh((d["winter"] or {}).get("rs")),
               lakh((d["summer"] or {}).get("rs")), nxt))
    out.append("</div>")
    js = s.get("jumps") or []
    if js:
        out.append('<div class="m" style="margin:-6px 0 12px">⚠️ <b>Jumped in '
                   'the %s bill</b> (20%%+ over last month and a year ago): %s'
                   '</div>' % (label(js[0]["month"]),
                               "; ".join(e(jump_text(j)) for j in js[:4])))
    if part == "cards":
        return "".join(out) + "</div>"
    if part == "detail":
        out = [css, '<div class="cb">']
    out.append('<div class="m">K-Electric bills %s to %s, every meter of the '
               'three campuses.</div>' % (label(s["first"]), label(s["last"])))
    out.append('<table><tr><th>Campus</th><th>Last 12: units</th>'
               '<th>Against the 12 before</th><th>Rs a unit, all in</th>'
               '<th>Meters</th></tr>')
    skipped = set()
    for c in CAMPUSES + ["141-C/D"]:
        d = s["campus"].get(c)
        if d:
            skipped |= set(d.get("skipped") or [])
            out.append('<tr><td>%s</td><td>%s</td><td>%s</td><td>%.1f</td>'
                       '<td>%d</td></tr>' % (
                           e(c), n(d["units"]), "" if d["change"] is None
                           else "%+.0f%% units%s" % (
                               d["change"], "*" if d.get("skipped") else ""),
                           d["rs_unit"] or 0, d["meters"]))
    out.append("</table>")
    if skipped:
        out.append('<div class="m">* Like for like: %s left out, with the same '
                   'month a year before — a catch-up bill (a meter changed and '
                   'months of low readings came at once). The months before it '
                   'read low, so this change is less sure.</div>'
                   % ", ".join(label(k) for k in sorted(skipped)))
    # summer against winter, units a month
    out.append('<h4 style="color:%s;margin:4px 0">Winter against summer, '
               'a month</h4>' % acc)
    out.append('<table><tr><th>Campus</th><th class="w">Winter units</th>'
               '<th class="w">Winter Rs</th><th class="s">Summer units</th>'
               '<th class="s">Summer Rs</th><th>Summer ÷ winter</th></tr>')
    for c in CAMPUSES + ["141-C/D"]:
        d = s["campus"].get(c)
        if not d or not d["winter"] or not d["summer"]:
            continue
        w, su = d["winter"], d["summer"]
        out.append('<tr><td>%s</td><td>%s</td><td>%s L</td><td>%s</td>'
                   '<td>%s L</td><td>%.1f×</td></tr>'
                   % (e(c), n(w["units"]), lakh(w["rs"]), n(su["units"]),
                      lakh(su["rs"]), su["units"] / w["units"] if w["units"]
                      else 0))
    out.append('</table><div class="m">Winter = the use of Dec–Feb (bills of '
               'Jan–Mar), summer = the use of May–Aug (bills of Jun–Sep), '
               'over both years.</div>')
    cu = [(c, s["campus"][c]["catch_ups"]) for c in CAMPUSES
          if c in s["campus"] and s["campus"][c]["catch_ups"]]
    if cu:
        out.append('<div class="m">Left out of the averages (a bill over '
                   'three times its meter\'s usual month, still in the money '
                   'paid): %s.</div>' % "; ".join(
                       "%s %s" % (c, ", ".join(label(k) for k in ks))
                       for c, ks in cu))
    # meter by meter
    out.append('<h4 style="color:%s;margin:14px 0 4px">Meter by meter</h4>'
               % acc)
    out.append('<table><tr><th>Meter</th><th class="l">Covers</th>'
               '<th>Sanctioned kW</th><th>MDI kW (%s)</th><th>Last 12: units'
               '</th><th>Rs lakh</th><th>%s bill, Rs</th></tr>'
               % (label(s["last"]), label(s["last"])))
    for m in s["meters"]:
        over = m["mdi_kw"] and m["sanctioned_kw"] and \
            m["mdi_kw"] > m["sanctioned_kw"]
        mdi = "" if m["mdi_kw"] is None else (
            '<span class="bad">%.0f</span>' % m["mdi_kw"] if over
            else "%.0f" % m["mdi_kw"])
        note = (' <span class="bad">· %s catch-up</span>'
                % ", ".join(label(k) for k in m["catch_ups"])
                if m["catch_ups"] else "")
        out.append('<tr><td>%s</td><td class="l">%s%s</td><td>%.0f</td>'
                   '<td>%s</td><td>%s</td><td>%s</td><td>%s</td></tr>'
                   % (e(m["meter"]), e(m["covers"]), note, m["sanctioned_kw"],
                      mdi, n(m["units"]), lakh(m["rs"]),
                      "—" if m["last_rs"] is None else n(m["last_rs"])))
    out.append('</table><div class="m">MDI in red: above the sanctioned load. '
               'KE bills fixed charges on the MDI (Rs 1,250 a kW a month on '
               'A2-B), so every kW of peak taken off saves about Rs 1,700 a '
               'month with tax.</div></div>')
    return "".join(out)


# ---------------------------------------------------------- the laptop side

def build(bills_dir=os.path.join(HERE, "bills"), path=CSV):
    """bills/ke_months.csv + ke_nov26.csv (laptop only) -> campus_bills.csv,
    with nothing that names an account."""
    cal = {m: i for i, m in enumerate(
        "January February March April May June July August September "
        "October November December".split(), 1)}
    nov = {r["sno"]: r for r in csv.DictReader(
        open(os.path.join(bills_dir, "ke_nov26.csv")))}
    rows = []
    for r in csv.DictReader(open(os.path.join(bills_dir, "ke_months.csv"))):
        name, yy = r["month"].split("-")
        month = "20%s-%02d" % (yy, cal[name])
        b = nov.get(r["sno"], {})
        rows.append({"campus": r["campus"], "meter": "%s no. %s" % (
            r["campus"], r["sno"]), "covers": r["covers"],
            "sanctioned_kw": b.get("sanc_kw") or "",
            "month": month, "units": r["units"],
            "rs": "%.0f" % float(r["bill_rs"]), "mdi_kw": ""})
    last = max(x["month"] for x in rows)
    for x in rows:              # the MDI is the latest bill's only
        b = nov.get(x["meter"].split("no. ")[1], {})
        mdis = [float(b[k]) for k in ("off_mdi_kw", "peak_mdi_kw") if b.get(k)]
        if x["month"] == last and mdis:
            x["mdi_kw"] = "%.0f" % max(mdis)
    rows.sort(key=lambda x: (x["campus"], int(x["meter"].split("no. ")[1]),
                             x["month"]))
    with open(path, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=FIELDS)
        w.writeheader()
        w.writerows(rows)
    return len(rows)


if __name__ == "__main__":
    import sys
    if sys.argv[1:2] == ["import"]:
        print(build(), "bills written to", CSV)
        try:                   # Karachi's temperatures to the bills' end
            import karachi_heat
            print(karachi_heat.fetch(), "days of Karachi's heat")
            print(karachi_heat.fetch_sun(), "days of its sun")
        except Exception as e:                              # noqa: BLE001
            print("Karachi's heat not refreshed:", e)
        for line in mail_lines(load()):
            print(" ", line.encode("ascii", "replace").decode())
    else:
        s = summary(load())
        for c, d in (s or {}).get("campus", {}).items():
            print(c, n(d["units"]), "units, Rs", lakh(d["rs"]), "lakh")
