"""A small .xlsx writer, standard library only (3 Dec 2026).

The WhatsApp operations report is an Excel workbook, as Shamroze has always
had it made. The dashboard's environment has no openpyxl, and a dependency
for one table is not worth it: an .xlsx is a zip of a few XML files. Each
sheet: a bold, frozen header row with a filter, text wrapped, numbers as
numbers, dates as text ("2026-09-30 21:00").

    write("report.xlsx", [("Complaints", ["ID", "Opened"], rows), ...])
"""
import re
import zipfile
from datetime import date, datetime
from xml.sax.saxutils import escape

NS = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
REL = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
PKG = "http://schemas.openxmlformats.org/package/2006/relationships"
CT = "http://schemas.openxmlformats.org/package/2006/content-types"
BAD = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f￾￿]")

STYLES = (
    '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
    '<styleSheet xmlns="%s"><fonts count="2"><font><sz val="11"/><name '
    'val="Calibri"/></font><font><b/><sz val="11"/><name val="Calibri"/>'
    '</font></fonts><fills count="2"><fill><patternFill patternType="none"/>'
    '</fill><fill><patternFill patternType="gray125"/></fill></fills>'
    '<borders count="1"><border><left/><right/><top/><bottom/><diagonal/>'
    '</border></borders><cellStyleXfs count="1"><xf numFmtId="0" fontId="0"'
    ' fillId="0" borderId="0"/></cellStyleXfs><cellXfs count="3"><xf '
    'numFmtId="0" fontId="0" fillId="0" borderId="0" xfId="0"/><xf '
    'numFmtId="0" fontId="1" fillId="0" borderId="0" xfId="0" applyFont="1"'
    '/><xf numFmtId="0" fontId="0" fillId="0" borderId="0" xfId="0" '
    'applyAlignment="1"><alignment wrapText="1" vertical="top"/></xf>'
    '</cellXfs><cellStyles count="1"><cellStyle name="Normal" xfId="0" '
    'builtinId="0"/></cellStyles></styleSheet>' % NS)


def col(n):
    """1 -> A, 27 -> AA."""
    s = ""
    while n:
        n, r = divmod(n - 1, 26)
        s = chr(65 + r) + s
    return s


def _cell(ref, v, style=0):
    if v is None or v == "":
        return ""
    if isinstance(v, bool):
        v = "yes" if v else "no"
    if isinstance(v, (int, float)) and v == v and abs(v) != float("inf"):
        return '<c r="%s"%s><v>%s</v></c>' % (
            ref, ' s="%d"' % style if style else "", repr(float(v)) if
            isinstance(v, float) else str(v))
    if isinstance(v, datetime):
        v = v.strftime("%Y-%m-%d %H:%M")
    elif isinstance(v, date):
        v = v.isoformat()
    text = BAD.sub("", str(v))[:32000]
    return ('<c r="%s" t="inlineStr" s="%d"><is><t xml:space="preserve">%s'
            '</t></is></c>' % (ref, style or 2, escape(text)))


def _sheet(header, rows, widths=None):
    n = max([len(header)] + [len(r) for r in rows] or [1])
    widths = widths or [min(60, max(10, max([len(str(header[i])) if
                                              i < len(header) else 0] +
                                             [len(str(r[i])) if i < len(r)
                                              and r[i] is not None else 0
                                              for r in rows[:200]]) + 2))
                        for i in range(n)]
    cols = "".join('<col min="%d" max="%d" width="%d" customWidth="1"/>'
                   % (i + 1, i + 1, w) for i, w in enumerate(widths))
    out = ['<row r="1">%s</row>' % "".join(
        _cell("%s1" % col(i + 1), h, 1) for i, h in enumerate(header))]
    for k, r in enumerate(rows, 2):
        out.append('<row r="%d">%s</row>' % (k, "".join(
            _cell("%s%d" % (col(i + 1), k), v) for i, v in enumerate(r))))
    return ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<worksheet xmlns="%s"><sheetViews><sheetView workbookViewId="0">'
            '<pane ySplit="1" topLeftCell="A2" activePane="bottomLeft" '
            'state="frozen"/></sheetView></sheetViews><cols>%s</cols>'
            '<sheetData>%s</sheetData><autoFilter ref="A1:%s%d"/>'
            '</worksheet>' % (NS, cols, "".join(out), col(max(1, len(header))),
                              max(1, len(rows) + 1)))


def _name(s, taken):
    s = re.sub(r"[\[\]:*?/\\]", " ", str(s)).strip()[:31] or "Sheet"
    base, k = s, 2
    while s.lower() in taken:
        s = "%s %d" % (base[:28], k)
        k += 1
    taken.add(s.lower())
    return s


def write(path, sheets):
    """sheets: [(name, header, rows)] or [(name, header, rows, widths)]."""
    taken = set()
    names = [_name(s[0], taken) for s in sheets]
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<Types xmlns="%s"><Default Extension="rels" ContentType="'
            'application/vnd.openxmlformats-package.relationships+xml"/>'
            '<Default Extension="xml" ContentType="application/xml"/>'
            '<Override PartName="/xl/workbook.xml" ContentType="application/'
            'vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>'
            '<Override PartName="/xl/styles.xml" ContentType="application/'
            'vnd.openxmlformats-officedocument.spreadsheetml.styles+xml"/>%s'
            '</Types>' % (CT, "".join(
                '<Override PartName="/xl/worksheets/sheet%d.xml" ContentType'
                '="application/vnd.openxmlformats-officedocument.spreadsheetml'
                '.worksheet+xml"/>' % (i + 1) for i in range(len(sheets))))))
        z.writestr("_rels/.rels", (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<Relationships xmlns="%s"><Relationship Id="rId1" Type="%s/'
            'officeDocument" Target="xl/workbook.xml"/></Relationships>'
            % (PKG, REL)))
        z.writestr("xl/workbook.xml", (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<workbook xmlns="%s" xmlns:r="%s"><sheets>%s</sheets></workbook>'
            % (NS, REL, "".join('<sheet name="%s" sheetId="%d" r:id="rId%d"/>'
                                % (escape(n, {'"': "&quot;"}), i + 1, i + 1)
                                for i, n in enumerate(names)))))
        z.writestr("xl/_rels/workbook.xml.rels", (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<Relationships xmlns="%s">%s<Relationship Id="rId%d" Type="%s/'
            'styles" Target="styles.xml"/></Relationships>' % (
                PKG, "".join('<Relationship Id="rId%d" Type="%s/worksheet" '
                             'Target="worksheets/sheet%d.xml"/>'
                             % (i + 1, REL, i + 1)
                             for i in range(len(sheets))),
                len(sheets) + 1, REL)))
        z.writestr("xl/styles.xml", STYLES)
        for i, s in enumerate(sheets):
            z.writestr("xl/worksheets/sheet%d.xml" % (i + 1),
                       _sheet(s[1], s[2], s[3] if len(s) > 3 else None))
    return path
