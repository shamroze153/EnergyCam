"""How often the page agrees with the cameras, from every field audit.

    python accuracy.py            write docs/accuracy.md from field_audit_*/
    python accuracy.py --print    print it instead

3 Dec 2026 (Shamroze: "apni ranking khud behtar bnalo"): the product's
accuracy was "checked by eye", never a number. Every field audit since
17 Nov (field_audit.py, about every two hours) ran verify_live: for each
room it looks at the cameras afresh and puts what it sees beside what the
page says, and gives a verdict (MATCH, MISSED, GHOST, ...). Their
verify.txt files are on this laptop (field_audit_*/, git-ignored: their
pictures are of people); the verdicts are room names and words, so the
summary written from them can be public.

What it measures, and what it does not:
  * Agreement between the page and a fresh look by the same detector, a
    minute or two apart -- how stale or wrong the page is in practice.
  * Not a human count. A MISSED is often somebody walking in as we look,
    a GHOST often somebody who just left (the loop a pass behind); both
    are counted as disagreements here all the same: an upper bound.
  * A count by a person in pictures is the next step (said in the
    report); this file states only what the audits measured.

The report is about rooms and people counts only -- no person, desk or
face: it may be shown outside the company.
"""
import glob
import os
import re
import sys
from collections import Counter, defaultdict
from datetime import datetime

AGREE = {"MATCH", "FOLLOWING", "PASSING", "DRIFT", "FAINT", "RECOVERED"}
DISAGREE = {"MISSED", "GHOST"}
LINE = re.compile(r"^(?P<room>\S.*?)\s{2,}(?P<page>occupied \(\d+\)|empty|"
                  r"unknown|private\S*)\s+(?P<vis>\d+/\d+ cam|none)\s+"
                  r"(?P<verdict>[A-Z][A-Z ]*[A-Z])\s*$")
OFFICE_ZONES = {"Offices", "H offices", "Basement"}


def parse(path):
    """[(room, page, verdict)] of one verify.txt."""
    out = []
    try:
        with open(path, encoding="utf-8", errors="replace") as fh:
            for line in fh:
                m = LINE.match(line.rstrip("\n"))
                if m:
                    out.append((m.group("room").strip(), m.group("page"),
                                m.group("verdict")))
    except OSError:
        pass
    return out


def collect(root="."):
    """[(when, room, verdict)] of every field audit under root."""
    rows = []
    for d in sorted(glob.glob(os.path.join(root, "field_audit_*"))):
        m = re.search(r"field_audit_(\d{8})_(\d{4})$", d)
        path = os.path.join(d, "verify.txt")
        if not m or not os.path.isfile(path):
            continue
        when = datetime.strptime(m.group(1) + m.group(2), "%Y%m%d%H%M")
        rows += [(when, room, verdict) for room, _, verdict in parse(path)]
    return rows


def group_of(room, zones):
    zone = zones.get(room, "")
    return "offices" if zone in OFFICE_ZONES else "other places"


def summary(rows, zones, day_from=9, day_to=21):
    """{(group, part): Counter of verdicts} -- group offices / other
    places, part working day (day_from-day_to) / night."""
    out = defaultdict(Counter)
    for when, room, verdict in rows:
        part = "day" if day_from <= when.hour < day_to else "night"
        out[(group_of(room, zones), part)][verdict] += 1
        out[("all", "all")][verdict] += 1
    return out


def rate(c):
    """(judged, agreed, missed, ghost, agreement share) of a Counter."""
    agreed = sum(c[v] for v in AGREE)
    missed, ghost = c["MISSED"], c["GHOST"]
    judged = agreed + missed + ghost
    return judged, agreed, missed, ghost, (agreed / judged if judged else None)


def flaky(rows, least=8, top=8):
    """[(room, judged, disagreements, share)] -- the rooms that disagree
    most often, at least `least` looks."""
    by = defaultdict(Counter)
    for _, room, verdict in rows:
        by[room][verdict] += 1
    out = []
    for room, c in by.items():
        judged, _, missed, ghost, _ = rate(c)
        if judged >= least and missed + ghost:
            out.append((room, judged, missed + ghost,
                        (missed + ghost) / float(judged)))
    out.sort(key=lambda r: (-r[3], -r[2], r[0]))
    return out[:top]


def report(rows, zones):
    if not rows:
        return "# Accuracy\n\nNo field audit found.\n"
    s = summary(rows, zones)
    audits = len({w for w, _, _ in rows})
    first = min(w for w, _, _ in rows).strftime("%d %b")
    last = max(w for w, _, _ in rows).strftime("%d %b %Y")
    lines = [
        "# Accuracy: the page against the cameras",
        "",
        "Written by `python accuracy.py` from %d field audits, %s to %s "
        "(about one every two hours, day and night). Each audit looked "
        "at every room's cameras afresh and set what it saw beside what "
        "the page said." % (audits, first, last),
        "",
        "| Rooms | Part of day | Looks | Agreed | Missed a person | Person "
        "not there | Agreement |",
        "|---|---|---|---|---|---|---|"]
    for key in (("offices", "day"), ("offices", "night"),
                ("other places", "day"), ("other places", "night"),
                ("all", "all")):
        judged, agreed, missed, ghost, share = rate(s.get(key, Counter()))
        if not judged:
            continue
        lines.append("| %s | %s | %d | %d | %d | %d | **%s** |" % (
            key[0], {"day": "09:00-21:00", "night": "21:00-09:00",
                     "all": "all"}[key[1]], judged, agreed, missed, ghost,
            "%.1f%%" % (100 * share)))
    tot = s[("all", "all")]
    lines += [
        "",
        "*Agreed*: the same answer (MATCH), or the loop changing the room "
        "while we looked (FOLLOWING), somebody passing between two looks "
        "(PASSING), both saying people with a different count (DRIFT: "
        "occupancy is yes or no), or a score too faint for either to "
        "count (FAINT). *Missed a person* / *person not there*: MISSED / "
        "GHOST -- counted as errors here although most are the page a pass "
        "(a few minutes) behind somebody arriving or leaving, so the true "
        "error is lower. Not judged: %d looks with no camera answering, "
        "never counted as right or wrong." % tot["NO CAMERA"],
        "",
        "## Rooms that disagree most",
        "",
        "| Room | Looks | Disagreed | Share |",
        "|---|---|---|---|"]
    for room, judged, bad, share in flaky(rows):
        lines.append("| %s | %d | %d | %.0f%% |" % (room, judged, bad,
                                                     100 * share))
    lines += [
        "",
        "Each is looked at in the night rounds (docs/night_log.md): an "
        "object read as a person gets an ignore box where nobody sits; a "
        "seat people use never does.",
        "",
        "## What these numbers are not",
        "",
        "- The audit's fresh look uses the same detector as the page, so a "
        "person the detector cannot see at all (behind a pillar, under a "
        "desk) is missed by both and counted as agreement.",
        "- AC on/off is not in this table: a unit is read only after it is "
        "calibrated against frames checked by eye, and each calibration is "
        "replayed over every kept frame before it is used "
        "(docs/ac_camera_audit.md).",
        "- Not yet a count by a person: the next step is a set of a few "
        "hundred pictures, people counted by hand, against the page -- "
        "precision and recall of the head count itself.",
        ""]
    return "\n".join(lines)


def main(argv):
    here = os.path.dirname(os.path.abspath(__file__))
    os.chdir(here)
    try:
        import ledger_data
        frame = ledger_data.rooms_frame("rooms.yaml")
        zones = dict(zip(frame["room"], frame["zone"]))
    except Exception:                                       # noqa: BLE001
        zones = {}
    text = report(collect("."), zones)
    if "--print" in argv:
        print(text)
        return 0
    with open(os.path.join("docs", "accuracy.md"), "w", encoding="utf-8") as fh:
        fh.write(text)
    print("docs/accuracy.md written")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
