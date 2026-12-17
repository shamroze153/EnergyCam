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

# The reading of the file (load, problems, reason) lives in the pure
# facility_manager, which the hosted page imports; this module, which reads
# pictures, is the laptop's night job only.
PKT = timezone(timedelta(hours=5))
KEEP = os.path.join("frames", "ac_keep")
OFFICE = ("0900", "2000")       # HHMM, the kept frames' folder names


def slug(room):
    return "".join(c if c.isalnum() else "_" for c in room)


def read_frame(frame, block, ad):
    """One kept frame through the loop's own reading: 'read', 'dark', or a
    refusal's text."""
    lit, astray, why = ad._read_block(frame, block)
    if why:
        return "dark" if reason(why)[0] == "dark" else why
    if lit and any(v is not None for v in lit):
        return "read"
    if astray:
        return "the camera has moved"
    return "unread"             # every unit washed out or ajar: not a fault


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
            for p in paths:
                hhmm = os.path.basename(os.path.dirname(p))
                if not (OFFICE[0] <= hhmm < OFFICE[1]):
                    continue
                frame = imread(p)
                if frame is None:
                    continue
                r = read_frame(frame, block, ad)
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
            out.append({"room": room, "recorder": rec, "channel": int(ch),
                        "office": office, "read": got["read"],
                        "refused": got["refused"], "dark": got["dark"],
                        "unread": got["unread"], "why": top,
                        "first": first, "last": last})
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
    return 0


if __name__ == "__main__":
    sys.exit(main())
