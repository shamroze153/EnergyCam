"""Reports (3 Dec 2026 night, the master prompt's Phase 6): a day, a week, a
month or a quarter of the campus, against the period before it of the same
length, as a page, an Excel workbook and a PDF.

Every figure comes from what the other pages already keep -- the meters and
bills typed in, the AC ledger (camera-read units measured, the rest an
estimate), the closed-loop alerts, the AI Facility Manager's register, the
assets' scores and, on the office laptop, the facilities WhatsApp register
-- and says which. A section with no data says "no data"; nothing is
filled in. The AC ledger is worked out for periods up to a month (a
quarter's would be read day by day for minutes): a quarter's report says so
and leaves it to its months.

Pure apart from the PDF (reportlab) and the workbook (wa_xlsx); the
dashboard gathers (rooms_dashboard.show_reports).
"""
import calendar
from datetime import date, timedelta

KINDS = (("day", "Yesterday"), ("week", "Last 7 days"),
         ("month", "Last month"), ("mtd", "This month so far"),
         ("quarter", "Last quarter"))
LEDGER_MAX_DAYS = 31


def period(kind, today):
    """(start, end, label, prev_start, prev_end): dates, end exclusive; the
    period before it of the same length (a month: the month before)."""
    if kind == "day":
        s = today - timedelta(days=1)
        return s, today, s.strftime("%a %d %b %Y"), s - timedelta(days=1), s
    if kind == "week":
        s = today - timedelta(days=7)
        return (s, today, "%s to %s" % (s.strftime("%d %b"), (
            today - timedelta(days=1)).strftime("%d %b %Y")),
            s - timedelta(days=7), s)
    if kind == "mtd":
        s = today.replace(day=1)
        ps = (s - timedelta(days=1)).replace(day=1)
        pe = ps + (today - s)
        return s, today, "%s so far" % s.strftime("%B %Y"), ps, pe
    if kind == "month":
        e = today.replace(day=1)
        s = (e - timedelta(days=1)).replace(day=1)
        ps = (s - timedelta(days=1)).replace(day=1)
        return s, e, s.strftime("%B %Y"), ps, s
    if kind == "quarter":
        q0 = date(today.year, 3 * ((today.month - 1) // 3) + 1, 1)
        e = q0
        sm = e.month - 3
        s = date(e.year + (sm - 1) // 12, (sm - 1) % 12 + 1, 1)
        pm = s.month - 3
        ps = date(s.year + (pm - 1) // 12, (pm - 1) % 12 + 1, 1)
        return s, e, "Q%d %d" % ((s.month - 1) // 3 + 1, s.year), ps, s
    raise ValueError("unknown period %r" % kind)


def days_of(start, end):
    return (end - start).days


def meter_units(daily, start, end):
    """{meter: units} from meters_view.daily_units rows whose period ends
    inside [start, end) (local dates), and {meter: days with a reading}."""
    units, days = {}, {}
    for d in daily or []:
        to = d["to"]
        day = to.date() if hasattr(to, "date") else to
        if start <= day < end and d.get("units") is not None:
            units[d["meter"]] = units.get(d["meter"], 0.0) + float(d["units"])
            days.setdefault(d["meter"], set()).add(day)
    return units, {k: len(v) for k, v in days.items()}


def ledger_sums(days):
    """The AC ledger over whole days: {kwh, rs, measured_kwh,
    seen_waste_rs, seen_waste_kwh, days, rooms [(room, seen_waste_rs)]}."""
    out = {"kwh": 0.0, "rs": 0.0, "measured_kwh": 0.0, "seen_waste_rs": 0.0,
           "seen_waste_kwh": 0.0, "days": 0}
    per = {}
    for rows in days or []:
        out["days"] += 1
        for r in rows or []:
            for k in ("kwh", "rs", "measured_kwh", "seen_waste_rs",
                      "seen_waste_kwh"):
                out[k] += float(r.get(k) or 0.0)
            per[r["room"]] = per.get(r["room"], 0.0) + float(
                r.get("seen_waste_rs") or 0.0)
    out["rooms"] = sorted(((k, v) for k, v in per.items() if v >= 1),
                          key=lambda kv: -kv[1])
    return out


def register_activity(reg, start, end):
    """From the issue register: issues first seen in the period, resolved
    and verified in it (by their logs), open and work orders now."""
    s, e = start.isoformat(), end.isoformat()
    book = (reg or {}).get("issues", {})
    new = sum(1 for x in book.values() if s <= (x.get("first_seen") or "")
              < e)
    moved = {"resolved": 0, "verified": 0, "dismissed": 0, "assigned": 0}
    for x in book.values():
        for line in x.get("log", []):
            if s <= str(line.get("at", ""))[:10] < e and \
                    line.get("to") in moved:
                moved[line["to"]] += 1
    open_now = sum(1 for x in book.values() if x.get("status") in (
        "open", "reviewed", "approved", "assigned"))
    return dict(moved, new=new, open_now=open_now,
                work_orders=sum(1 for x in book.values()
                                if x.get("status") == "assigned"))


def whatsapp_activity(derived, start, end):
    """The facilities groups' complaints opened in the period and those
    resolved in it, with the median hours to resolve (as reported)."""
    if not derived:
        return None
    cs = derived["complaints"]
    opened = [c for c in cs if start <= c["opened"].date() < end]
    done = [c for c in cs if c["resolved"] is not None and
            start <= c["resolved"].date() < end]
    hours = sorted(c["hours"] for c in done if c["hours"] is not None)
    by = {}
    for c in opened:
        by[c["category"] or "-"] = by.get(c["category"] or "-", 0) + 1
    return {"opened": len(opened), "resolved": len(done),
            "median_h": hours[len(hours) // 2] if hours else None,
            "by_trade": sorted(by.items(), key=lambda kv: -kv[1]),
            "jobs": sum(1 for m in derived["maintenance"]
                        if start <= m["ts"].date() < end)}


def alerts_activity(rows, start, end):
    """The closed-loop alerts (alerts_log.csv rows) closed in the period."""
    got = [float(r["minutes"]) for r in rows or []
           if r.get("how") == "switched off" and
           start.isoformat() <= str(r.get("closed_at", ""))[:10] <
           end.isoformat()]
    got.sort()
    return {"closed": len(got),
            "median_min": got[len(got) // 2] if got else None}


def _ch(a, b):
    """A change said as words: '+12% on the period before'."""
    if a is None or b is None or not b:
        return ""
    d = 100.0 * (a - b) / b
    return "%+d%% on the period before" % round(d) if round(d) else \
        "about the same as the period before"


def build(kind, label, cur, prev, campus, notes=None):
    """The report: [{title, rows: [(what, value, compared, source)]}].
    cur / prev: {meters: {meter: units}, meter_days, bills, ledger, alerts,
    register, whatsapp, assets, health, days} for each period."""
    secs = []
    n = cur.get("days") or 1
    m_rows = []
    for meter, u in sorted((cur.get("meters") or {}).items()):
        p = (prev.get("meters") or {}).get(meter)
        m_rows.append((meter, "%s units (%d of %d days read)" % (
            format(int(round(u)), ","), (cur.get("meter_days") or {}).get(
                meter, 0), n), _ch(u, p), "METER"))
    total = sum((cur.get("meters") or {}).values()) if cur.get("meters") \
        else None
    if total:
        import carbon
        m_rows.append(("All meters", "%s units, %s" % (
            format(int(round(total)), ","), carbon.label(total)),
            _ch(total, sum((prev.get("meters") or {}).values()) or None),
            "METER"))
    for b in cur.get("bills") or []:
        m_rows.append(("Bill: %s (%s)" % (b["meter"], b["period"]),
                       "Rs %s for %s units" % (
                           format(int(round(b["amount_rs"])), ","),
                           format(int(round(b["units"] or 0)), ",")), "",
                       "METER"))
    secs.append({"title": "Electricity", "rows": m_rows or [
        ("Meters", "no reading in this period", "", "METER")]})
    led, pled = cur.get("ledger"), prev.get("ledger")
    if led and led.get("days"):
        rows = [("AC energy, all units", "%s kWh, Rs %s" % (
            format(int(round(led["kwh"])), ","),
            format(int(round(led["rs"])), ",")),
            _ch(led["rs"], (pled or {}).get("rs")), "ESTIMATE"),
            ("Of it measured by a camera", "%s kWh" % format(
                int(round(led["measured_kwh"])), ","),
             _ch(led["measured_kwh"], (pled or {}).get("measured_kwh")),
             "CAMERA"),
            ("AC seen running in empty rooms", "Rs %s (%s kWh)" % (
                format(int(round(led["seen_waste_rs"])), ","),
                format(int(round(led["seen_waste_kwh"])), ",")),
             _ch(led["seen_waste_rs"], (pled or {}).get("seen_waste_rs")),
             "CAMERA")]
        rows += [("  " + r, "Rs %s" % format(int(round(v)), ","), "",
                  "CAMERA") for r, v in led["rooms"][:5]]
    else:
        rows = [("AC ledger", "worked out for periods up to %d days: see "
                 "this quarter's months" % LEDGER_MAX_DAYS if kind ==
                 "quarter" else "no whole day in this period", "",
                 "SYSTEM")]
    al = cur.get("alerts")
    if al is not None:
        rows.append(("Alerts closed (AC seen switched off)", "%d, median %s"
                     % (al["closed"], ("%d min" % round(al["median_min"]))
                        if al["median_min"] is not None else "-"),
                     _ch(al["closed"], (prev.get("alerts") or {}).get(
                         "closed")), "HISTORY"))
    secs.append({"title": "Air conditioning", "rows": rows})
    rg = cur.get("register")
    if rg is not None:
        secs.append({"title": "Issues and work orders (both campuses: one "
                              "register)", "rows": [
            ("New issues found", rg["new"], _ch(rg["new"], (prev.get(
                "register") or {}).get("new")), "SYSTEM"),
            ("Resolved / verified", "%d / %d" % (rg["resolved"],
                                                 rg["verified"]), "",
             "SYSTEM"),
            ("Work orders made", rg["assigned"], "", "SYSTEM"),
            ("Open now / work orders open now", "%d / %d" % (
                rg["open_now"], rg["work_orders"]),
             "the register began on 3 Dec 2026", "SYSTEM")]})
    wa = cur.get("whatsapp")
    if wa is not None:
        secs.append({"title": "Facilities complaints (WhatsApp groups)",
                     "rows": [
                         ("Complaints recorded", wa["opened"], _ch(
                             wa["opened"], (prev.get("whatsapp") or {}).get(
                                 "opened")), "HISTORY"),
                         ("Resolved as reported", "%d, median %s" % (
                             wa["resolved"], ("%d h" % round(wa["median_h"]))
                             if wa["median_h"] is not None else "-"), "",
                          "HISTORY"),
                         ("Jobs reported done", wa["jobs"], "", "HISTORY")]
                     + [("  " + k, v, "", "HISTORY")
                        for k, v in wa["by_trade"][:6]]})
    a = cur.get("assets")
    if a:
        secs.append({"title": "Assets (now)", "rows": [
            ("AC rooms with a camera / their units / read by it", "%d / %d / %d" % (
                a["rooms"], a["units"], a["read"]), "", "CAMERA"),
            ("Scored / need a look", "%d / %d" % (
                a["scored"], a["high"] + a["medium"]), "", "CAMERA"),
            ("Maintenance history", "from the facilities WhatsApp groups "
             "where rooms are named; Odoo not connected", "", "SYSTEM")]})
    h = cur.get("health")
    if h:
        secs.append({"title": "Building health (now)", "rows": [
            (k, ("%d%%" % h[k]["value"]) if h.get(k) else "unavailable",
             (h.get(k) or {}).get("how", ""), "SYSTEM")
            for k in ("monitoring", "energy", "ac_coverage")] + [
            ("maintenance", "unavailable", h.get("maintenance_note", ""),
             "SYSTEM")]})
    return {"kind": kind, "label": label, "campus": campus,
            "sections": secs, "notes": list(notes or [])}


# ---------------------------------------------------------------- outputs
def _esc(s):
    return (str("" if s is None else s).replace("&", "&amp;")
            .replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;"))


def html(mode, rep):
    import today_view as tv
    t = tv._t(mode)
    out = ['<div style="font-size:clamp(19px,5vw,24px);font-weight:700;'
           'margin:6px 0 4px;color:%s">%s &middot; %s</div>' % (
               t["t1"], _esc(rep["campus"]), _esc(rep["label"]))]
    for s in rep["sections"]:
        rows = "".join(
            '<div style="display:flex;justify-content:space-between;gap:10px;'
            'padding:5px 0;border-bottom:1px solid %s;font-size:13.5px"><span>'
            '%s<br><span style="font-size:11.5px;color:%s">%s</span></span>'
            '<span style="text-align:right"><b>%s</b><br><span style="font-'
            'size:11px;color:%s">%s</span></span></div>'
            % (t["line"], _esc(w), t["muted"], _esc(c), _esc(v), t["muted"],
               _esc(src)) for w, v, c, src in s["rows"])
        out.append('<div style="font-size:16px;font-weight:720;margin:16px 0 '
                   '6px;color:%s">%s</div>%s' % (t["t1"], _esc(s["title"]),
                                                 tv._card(t, rows)))
    for n in rep["notes"]:
        out.append('<div style="font-size:12.5px;color:%s;margin:6px 0">%s'
                   '</div>' % (t["muted"], _esc(n)))
    return "".join(out)


def xlsx(rep, path):
    import wa_xlsx
    rows = [[s["title"], w, v, c, src] for s in rep["sections"]
            for w, v, c, src in s["rows"]]
    rows += [["Note", n, "", "", ""] for n in rep["notes"]]
    return wa_xlsx.write(path, [("%s %s" % (rep["campus"], rep["label"]),
                                 ["Section", "What", "Figure",
                                  "Against the period before / how",
                                  "Source"], rows, [26, 44, 30, 44, 10])])


def _plain(s):
    """reportlab's built-in fonts have no subscript digits: CO2, not CO₂."""
    return _esc(str("" if s is None else s).replace("₂", "2"))


def pdf(rep, out):
    """The report as an A4 PDF (reportlab)."""
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import getSampleStyleSheet
    from reportlab.lib.units import mm
    from reportlab.platypus import (Paragraph, SimpleDocTemplate, Spacer,
                                    Table, TableStyle)
    styles = getSampleStyleSheet()
    doc = SimpleDocTemplate(out, pagesize=A4, leftMargin=16 * mm,
                            rightMargin=16 * mm, topMargin=14 * mm,
                            bottomMargin=14 * mm,
                            title="Disrupt Workplace report")
    story = [Paragraph("Disrupt Workplace - %s - %s" % (
        _plain(rep["campus"]), _plain(rep["label"])), styles["Title"])]
    small = styles["BodyText"].clone("small", fontSize=8.5, leading=10.5)
    for s in rep["sections"]:
        story.append(Paragraph(_esc(s["title"]), styles["Heading2"]))
        data = [[Paragraph("<b>What</b>", small), Paragraph("<b>Figure</b>",
                                                            small),
                 Paragraph("<b>Compared / how</b>", small),
                 Paragraph("<b>Source</b>", small)]]
        data += [[Paragraph(_plain(w), small), Paragraph(_plain(v), small),
                  Paragraph(_plain(c), small), Paragraph(_plain(src), small)]
                 for w, v, c, src in s["rows"]]
        # 178 mm of A4 inside the margins; "ESTIMATE" fits its column
        tb = Table(data, colWidths=[52 * mm, 48 * mm, 55 * mm, 23 * mm])
        tb.setStyle(TableStyle([
            ("GRID", (0, 0), (-1, -1), 0.25, colors.HexColor("#cbd2d9")),
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#eef1f4")),
            ("VALIGN", (0, 0), (-1, -1), "TOP")]))
        story += [tb, Spacer(1, 4 * mm)]
    for n in rep["notes"]:
        story.append(Paragraph(_plain(n), small))
    story.append(Spacer(1, 3 * mm))
    story.append(Paragraph(
        "Sources: METER the readings and bills typed in; CAMERA what a "
        "camera measured; ESTIMATE the AC ledger where no camera reads a "
        "unit (never a meter reading); HISTORY recorded days; SYSTEM the "
        "system's own records. Nothing is filled in.", small))
    doc.build(story)
    return out


def month_days(d):
    return calendar.monthrange(d.year, d.month)[1]
