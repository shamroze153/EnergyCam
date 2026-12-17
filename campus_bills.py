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


def summary(rows):
    """Per campus (and 141-C/D together): the last 12 bills' units and
    rupees, the 12 before, the average month, winter and summer months,
    rupees a unit; the meters' table; the months for a chart."""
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
        d["change"] = (d["units"] / d["prev_units"] - 1) * 100 \
            if d["prev_units"] else None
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
            "campus": camp, "meters": meters, "chart": chart}


# ------------------------------------------------------------------ words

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
    out.append({"chart": [(c, round(s["campus"][c]["month"]["rs"]))
                          for c in CAMPUSES if c in s["campus"]],
                "title": "Average month, Rs", "unit": "Rs"})
    return out


def page_html(s, mode="dark"):
    """The cards and tables (the chart is drawn by the page)."""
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
           "border-collapse:collapse;font-size:.85rem}.cb td,.cb th{padding:5px 6px;"
           "border-bottom:1px solid %s;text-align:right}.cb td:first-child,"
           ".cb th:first-child,.cb td.l,.cb th.l{text-align:left}"
           ".cb td:first-child{white-space:nowrap}.cb .w{color:#4aa3ff}"
           ".cb .s{color:#ff7a45}.cb .bad{color:#ff5a5a;font-weight:700}</style>"
           % (fg, card, line, acc, mute, line))
    out = [css, '<div class="cb">']
    out.append('<div class="m">K-Electric bills %s to %s, every meter of the '
               'three campuses. Last 12 bills against the 12 before.</div>'
               % (label(s["first"]), label(s["last"])))
    out.append('<div class="g">')
    for c in CAMPUSES + ["141-C/D"]:
        d = s["campus"].get(c)
        if not d:
            continue
        ch = d["change"]
        chs = "" if ch is None else ('%s%.0f%% units' % ("+" if ch >= 0 else "",
                                                         ch))
        out.append(
            '<div class="k"><h4>%s</h4><div class="big">Rs %s lakh</div>'
            '<div class="m">last 12 bills · %s units · %s</div>'
            '<div>Average month: <b>Rs %s lakh</b> (%s units)</div>'
            '<div>Rs %.1f a unit, all in · %d meter%s</div>'
            '<div><span class="w">Winter</span> Rs %s lakh · '
            '<span class="s">Summer</span> Rs %s lakh a month</div></div>'
            % (e(c), lakh(d["rs"]), n(d["units"]), chs, lakh(d["month"]["rs"]),
               n(d["month"]["units"]), d["rs_unit"] or 0, d["meters"],
               "" if d["meters"] == 1 else "s",
               lakh((d["winter"] or {}).get("rs")),
               lakh((d["summer"] or {}).get("rs"))))
    out.append("</div>")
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
    else:
        s = summary(load())
        for c, d in (s or {}).get("campus", {}).items():
            print(c, n(d["units"]), "units, Rs", lakh(d["rs"]), "lakh")
