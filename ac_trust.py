"""Is every calibrated AC camera still reading? A nightly self-check.

17 Dec audit: 141 Room 27's camera (cd_xvr1 ch 7) had been swapped or set
again -- its picture 1280x720 with another view, the boxes drawn on
1920x1080 -- and both its units had been refused on every frame for at least
three days. Nothing said so. The reading was right to refuse (a box on the
wrong picture gives a confident wrong answer), but a refusal nobody hears
of is a blind spot that looks like a calibrated room.

This reads the day's kept frames (frames/ac_keep/<day>/<HHMM>/, the loop's
picture of every AC camera every ten minutes) through the same reading the
loop uses (ac_detect._read_block) and counts, per camera of each calibrated
room, in office hours: frames read, frames refused and why. A camera dark
in office hours (infrared where the block wants colour) is a dark room, not
a fault, and is counted apart. It writes ac_trust.json (laptop only,
git-ignored); the Facility Manager turns a camera refused on most of the
day into an issue with the reason in plain words.

Pure apart from reading the pictures; no network, no database.

    python ac_trust.py [YYYY-MM-DD]      # default: today so far
"""
import glob
import json
import os
import sys
from collections import Counter
from datetime import datetime, timedelta, timezone

from facility_manager import TRUST_PATH as OUT       # noqa: E402
from facility_manager import load_trust as load      # noqa: E402,F401
from facility_manager import trust_problems as problems  # noqa: E402
from facility_manager import trust_reason as reason  # noqa: E402
from facility_manager import trust_weak as weak      # noqa: E402,F401

# The reading of the file (load, problems, reason) lives in the pure
# facility_manager, which the hosted page imports; this module, which reads
# pictures, is the laptop's night job only.
PKT = timezone(timedelta(hours=5))
KEEP = os.path.join("frames", "ac_keep")
OFFICE = ("0900", "2000")       # HHMM, the kept frames' folder names


def slug(room):
    return "".join(c if c.isalnum() else "_" for c in room)


def read_frame(frame, block, ad, each=None):
    """One kept frame through the loop's own reading: 'read', 'dark', or a
    refusal's text."""
    each = [] if each is None else each
    lit, astray, why = ad._read_block(frame, block, each)
    if why:
        return "dark" if reason(why)[0] == "dark" else why
    if lit and any(v is not None for v in lit):
        return "read"
    # 22 Dec: a unit whose own view check matched but gave no answer (washed
    # out, or its flap open with no light read) shows the camera has not
    # moved, whatever another unit's check said. AutoOS each afternoon: its
    # left unit refused with the lamps on (meant), its back unit's louvre open
    # with no light in view -- 29 of 45 office pictures were called "moved"
    # and the Facility Manager would have said its AC camera stopped reading.
    if astray and not any(how == "lit" for _, how, _, _ in each):
        return "the camera has moved"
    return "unread"             # every unit washed out or ajar: not a fault


EDGE_BAND = 0.15      # contrast this share of the line from it: on the edge


def edge(frame, unit, ad):
    """Whether a unit's reading sat on its line in this frame (20 Dec,
    Shamroze: "AC ki calibration bahut weak hai"): its contrast within
    EDGE_BAND of its line, or a louvre's
    darkness within 0.05 of its dark_max. A reading on the edge flips with
    a cloud or a lamp; a strong calibration has its frames well apart.
    None where the unit has no box or measurement to judge by."""
    box, line = unit.get("led_roi"), unit.get("led_std_threshold")
    if not box or line is None:
        return None
    value = ad.contrast(frame, box)
    if value is None:
        return None
    if unit.get("dark_max") is not None:
        # running needs both: dark enough AND contrasty enough (min_std,
        # else half the line). Off is safe while either is plainly off;
        # running while both are plainly on.
        dark = ad.darkness(frame, box, ref=unit.get("dark_ref"),
                           pct=float(unit.get("dark_pct", 10)))
        if dark is None:
            return None
        need = unit.get("min_std")
        need = float(line) / 2.0 if need is None else float(need)
        d_dark = (dark - float(unit["dark_max"])) / 0.05
        d_con = (need - value) / max(EDGE_BAND * need, 1.0)
        if d_dark <= 0 and d_con <= 0:
            return min(-d_dark, -d_con) < 1.0
        return max(d_dark, d_con) < 1.0
    # EDGE_BAND of the line either side (a line moved after its first
    # measurement, as most were, no longer sits mid-way between on and off)
    return abs(value - float(line)) < max(EDGE_BAND * float(line), 1.0)


def steadiness(seq):
    """(flips, blips) of a unit's day, frame by frame (True / False / None):
    flips, changes between on and off over the frames read; blips, a lone
    frame unlike both its neighbours -- an AC that ran ten minutes between
    two off frames is rare, a reading that wavers is not."""
    read = [s for s in seq if s is not None]
    flips = sum(1 for a, b in zip(read, read[1:]) if a != b)
    blips = sum(1 for a, b, c in zip(read, read[1:], read[2:])
                if a == c and b != a)
    return flips, blips


def longest_on(seq, times):
    """Hours of the day's longest stretch read running: from its first
    running frame to its last, unread frames between them not breaking it
    (only an "off" does). times: each frame's HHMM."""
    best, start, last = 0.0, None, None
    for value, hhmm in zip(seq, times):
        try:
            m = int(hhmm[:2]) * 60 + int(hhmm[2:4])
        except (TypeError, ValueError):
            continue
        if value is True:
            start = m if start is None else start
            last = m
            best = max(best, (last - start) / 60.0)
        elif value is False:
            start = last = None
    return round(best, 1)


def unit_label(unit, index):
    return str(unit.get("label") or unit.get("name") or "unit %d"
               % (index + 1))


def scan(day=None, keep=KEEP, units=None, imread=None):
    """Every calibrated camera's day: a list of dicts, worst first."""
    import ac_detect as ad
    if imread is None:
        import cv2
        imread = cv2.imread
    units = ad.load_units() if units is None else units
    day = day or datetime.now(PKT).strftime("%Y-%m-%d")
    out = []
    for room, cfg in sorted(units.items()):
        for (rec, ch), block in ad.blocks(cfg):
            if not any(not u.get("unread") for u in block.get("units") or []):
                continue
            name = "%s__%s_ch%02d.jpg" % (slug(room), rec, int(ch))
            paths = sorted(glob.glob(os.path.join(keep, day, "*", name)))
            got, whys, first, last = Counter(), Counter(), None, None
            seqs, edges, labels, kinds, times = {}, Counter(), {}, {}, {}
            for p in paths:
                hhmm = os.path.basename(os.path.dirname(p))
                frame = imread(p)
                if frame is None:
                    continue
                # every kept frame, day and night, for each unit's steadiness
                each = []
                r = read_frame(frame, block, ad, each)
                for index, how, value, unit in each:
                    labels[index] = unit_label(unit, index)
                    kinds[index] = ad.read_by(unit)
                    seqs.setdefault(index, []).append(
                        value if how == "lit" else None)
                    times.setdefault(index, []).append(hhmm)
                    if how == "lit" and value is not None:
                        e = edge(frame, unit, ad)
                        edges[(index, "n")] += e is not None
                        edges[(index, "edge")] += bool(e)
                if not (OFFICE[0] <= hhmm < OFFICE[1]):
                    continue
                if r in ("read", "dark", "unread"):
                    got[r] += 1
                    continue
                got["refused"] += 1
                whys[r] += 1
                first = first or hhmm
                last = hhmm
            office = sum(got.values())
            if not office:
                continue
            top = whys.most_common(1)[0][0] if whys else None
            each_unit = []
            for index in sorted(seqs):
                seq = seqs[index]
                flips, blips = steadiness(seq)
                n = edges[(index, "n")]
                each_unit.append({
                    "unit": labels[index], "frames": len(seq),
                    "on": sum(1 for s in seq if s is True),
                    "off": sum(1 for s in seq if s is False),
                    "flips": flips, "blips": blips,
                    "edge": round(edges[(index, "edge")] / n, 2) if n
                    else None,
                    # 20 Dec (Shamroze: "flap khule reh jaye"): how it is
                    # read, and its longest stretch read running
                    "reads": kinds.get(index, "display"),
                    "on_h": longest_on(seq, times.get(index, []))})
            out.append({"room": room, "recorder": rec, "channel": int(ch),
                        "office": office, "read": got["read"],
                        "refused": got["refused"], "dark": got["dark"],
                        "unread": got["unread"], "why": top,
                        "first": first, "last": last, "units": each_unit})
    out.sort(key=lambda b: -b["refused"] / max(1, b["office"] - b["dark"]))
    return out


def save(blocks, day, path=OUT, now=None):
    now = now or datetime.now(PKT)
    payload = {"day": day, "made": now.isoformat(timespec="minutes"),
               "blocks": blocks}
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(payload, fh, indent=1)
    os.replace(tmp, path)
    return payload


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    day = argv[0] if argv else datetime.now(PKT).strftime("%Y-%m-%d")
    blocks = scan(day)
    save(blocks, day)
    bad = problems(blocks)
    print("ac_trust %s: %d cameras, %d refused most of the day"
          % (day, len(blocks), len(bad)))
    for b in bad:
        print("  %s (%s ch %d): %d of %d refused -- %s"
              % (b["room"], b["recorder"], b["channel"], b["refused"],
                 b["office"] - b["dark"], reason(b["why"])[1]))
    shaky = weak(blocks)
    print("%d units read unsteadily" % len(shaky))
    for b, u in shaky:
        print("  %s (%s ch %d) %s: on %d / off %d of %d, %d flips, %d lone,"
              " edge %s" % (b["room"], b["recorder"], b["channel"], u["unit"],
                            u["on"], u["off"], u["frames"], u["flips"],
                            u["blips"], u["edge"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
