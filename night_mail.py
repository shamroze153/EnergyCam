"""The night's AC alert as a picture: the room, what runs, what it costs.

17 Dec, Shamroze: "rat 7 bajay ke baad ... email kar diya karo ... tasveer
ke saath ... jismein sab kuch likha hua ... saving bhi, band karlogey to
itni saving ho jayegi, peak time to must". From the evening's peak
(rooms.yaml `peak_start`, 18:30) until 10:00 the morning after, when a room
is mailed about (the loop's Alerter: a unit a camera SEES running in an
empty room), the mail carries a picture for each room. The picture is the
room's newest kept AC frame (frames/ac_keep, at most WITHIN minutes old),
with the running units boxed. A band on it says:
  * the room and where it is;
  * since when it is empty, and how many units the camera sees running;
  * what that costs an hour now, at the peak or the off-peak rate;
  * what switching off now saves by 10:00.
By day the mail stays the plain list it was.

The money is an estimate and says so: each running unit at its rating
(ledger_data.unit_rating: tons x kw_per_ton, else unit_kw) x ac_duty x the
rate of each quarter hour, as the pages reckon it. A room with no
picture fresh enough still goes in the mail, in words. A room in its
private hours never has a frame (the loop opens none), so never a picture.

To: NIGHT_ALERT_TO (.env, comma separated) and the usual recipients,
each address once. The address lives only in .env.
"""
import glob
import os
from datetime import datetime, time as dtime, timedelta

MORNING = dtime(10, 0)          # the window ends when the office is in
WITHIN = 20                     # minutes: a kept frame older is not "now"
WIDTH = 1280                    # the picture's width in the mail
KEEP = os.path.join("frames", "ac_keep")


def _clock(s, default):
    try:
        h, m = str(s).split(":")
        return dtime(int(h), int(m))
    except (ValueError, AttributeError):
        return default


def window_start(assumptions):
    return _clock((assumptions or {}).get("peak_start"), dtime(18, 30))


def in_window(now, assumptions=None):
    """From the evening's peak until 10:00."""
    t = now.time()
    return t >= window_start(assumptions) or t < MORNING


def rate_at(t, assumptions=None):
    """Rs a unit at clock time t: the peak rate inside peak_start-peak_end,
    else the off-peak tariff."""
    a = assumptions or {}
    off = float(a.get("tariff_rs_per_kwh", 67) or 67)
    peak = float(a.get("peak_rs_per_kwh", off) or off)
    start = _clock(a.get("peak_start"), dtime(18, 30))
    end = _clock(a.get("peak_end"), dtime(22, 30))
    return peak if start <= t.time() < end else off


def is_peak(t, assumptions=None):
    a = assumptions or {}
    return rate_at(t, a) != float(a.get("tariff_rs_per_kwh", 67) or 67)


def until_morning(now):
    """10:00 next: today's if before it, else tomorrow's."""
    m = now.replace(hour=MORNING.hour, minute=MORNING.minute, second=0,
                    microsecond=0)
    return m if now < m else m + timedelta(days=1)


def cost(kw, start, end, assumptions=None, step=15):
    """Rupees of kw x ac_duty from start to end, a quarter hour at a time,
    each at its own rate."""
    duty = float((assumptions or {}).get("ac_duty", 1) or 1)
    total, t = 0.0, start
    while t < end:
        nxt = min(end, t + timedelta(minutes=step))
        total += kw * duty * rate_at(t, assumptions) * \
            (nxt - t).total_seconds() / 3600.0
        t = nxt
    return total


def room_kw(room_cfg, units_on, assumptions=None):
    """(kW the running units draw, units counted). A room read on with no
    count is one unit: a floor, not a guess."""
    import ledger_data
    kw, _ = ledger_data.unit_rating(room_cfg or {}, assumptions or {})
    n = int(units_on) if units_on else 1
    return kw * n, n


def recipients():
    """NIGHT_ALERT_TO, then the usual alert recipients, each once."""
    import alerts
    raw = os.getenv("NIGHT_ALERT_TO") or ""
    out = []
    for a in [x.strip() for x in raw.split(",")] + alerts.recipients():
        if a and a.lower() not in [o.lower() for o in out]:
            out.append(a)
    return out


def latest_frames(room_name, keys, now, folder=KEEP, within=WITHIN):
    """Each of the room's AC cameras' newest kept frame no older than
    `within` minutes: [(path, key, when)], newest first."""
    slug = "".join(c if c.isalnum() else "_" for c in room_name)
    best = {}
    days = {now.strftime("%Y-%m-%d"),
            (now - timedelta(minutes=within)).strftime("%Y-%m-%d")}
    for rec, ch in keys:
        key = (rec, int(ch))
        name = "%s__%s_ch%02d.jpg" % (slug, rec, int(ch))
        for day in days:
            for p in glob.glob(os.path.join(folder, day, "*", name)):
                hhmm = os.path.basename(os.path.dirname(p))
                try:
                    at = datetime.strptime(day + hhmm, "%Y-%m-%d%H%M").replace(
                        tzinfo=now.tzinfo)
                except ValueError:
                    continue
                age = (now - at).total_seconds() / 60.0
                if -2 <= age <= within and (key not in best
                                            or at > best[key][2]):
                    best[key] = (p, key, at)
    return sorted(best.values(), key=lambda b: b[2], reverse=True)


def latest_frame(room_name, keys, now, folder=KEEP, within=WITHIN):
    """The newest kept frame of any of the room's AC cameras: (path, key)
    or (None, None)."""
    got = latest_frames(room_name, keys, now, folder, within)
    return (got[0][0], got[0][1]) if got else (None, None)


def best_frame(room_name, blocks, now, folder=KEEP, within=WITHIN):
    """(frame, [(box, kind)], when) -- the room's newest kept AC frame
    that shows the most units running (141 Room 20: the running split is
    on ch 1, the one on ch 29 is off), else the newest; (None, [], None)."""
    import cv2
    frame, boxes, at = None, [], None
    for path, key, when in latest_frames(room_name, [k for k, _ in blocks],
                                         now, folder, within):
        img = cv2.imread(path)
        if img is None:
            continue
        here = running_marks(img, dict(blocks).get(key) or {})
        if frame is None or len(here) > len(boxes):
            frame, boxes, at = img, here, when
    return frame, boxes, at


def running_boxes(frame, block):
    """The boxes of the block's units read running on this frame (only to
    draw them: the verdict is the loop's)."""
    return [box for box, _ in running_marks(frame, block)]


def running_marks(frame, block):
    """[(box, "flap" / "display")] of the units read running on this frame,
    in the light it was taken in (a block's `infrared:` / `colour:`)."""
    import ac_detect as ad
    h, w = frame.shape[:2]
    size = block.get("frame_size")
    if size and [w, h] != list(size):
        return []
    # the night's own boxes where the frame is infrared (20 Dec: 141 Room
    # 21's night block has its own box)
    expect = block.get("expect")
    if expect in ("colour", "infrared"):
        ir = ad.is_infrared(frame)
        if ir != (expect == "infrared"):
            other = block.get("infrared" if ir else "colour")
            if not other:
                return []
            block = dict(other, frame_size=size)
    out = []
    for u in block.get("units") or []:
        if u.get("unread") or not u.get("led_roi"):
            continue
        try:
            how, val = ad._read_unit(frame, u, w, h)
        except Exception:                                   # noqa: BLE001
            continue
        if how == "lit" and val:
            kind = ad.read_by(u)
            light = u.get("light") if kind == "flap" else None
            if light and light.get("led_roi"):
                # 21 Dec: read by its flap AND its light -- both boxed
                out.append((list(u["led_roi"]), "flap+light"))
                out.append((list(light["led_roi"]), "light"))
            else:
                out.append((list(u["led_roi"]), kind))
    return out


FLAP_NOTE = ("FLAP OPEN = read by the unit's open flap, no display in view: "
             "an AC switched off at the breaker can leave it open.")


def facts(room, now, room_cfg, assumptions, where=""):
    """What the picture and the mail say about one room."""
    kw, n = room_kw(room_cfg, getattr(room, "ac_units_on", None), assumptions)
    total = len((room_cfg or {}).get("ac_tons") or []) or int(
        (room_cfg or {}).get("ac_count", 0) or 0)
    since = getattr(room, "empty_since", None)
    empty_min = room.empty_minutes(now) if since else None
    import alerts
    on = room.ac_on_since if since and alerts.started_later(room) else None
    end = until_morning(now)
    rate = rate_at(now, assumptions)
    duty = float((assumptions or {}).get("ac_duty", 1) or 1)
    return {"room": room.name, "where": where, "kw": kw, "units_on": n,
            "units": total or None, "since": since, "empty_min": empty_min,
            "on_since": on,
            "rs_hour": kw * duty * rate, "rate": rate,
            "peak": is_peak(now, assumptions),
            "save": cost(kw, now, end, assumptions), "until": end,
            "duty": duty}


def _money(v):
    return "Rs {:,}".format(int(round(v)))


def lines_for(f, now, assumptions=None):
    """The words, one line each (also the mail's text)."""
    a = assumptions or {}
    running = ("%d of %d unit%s" % (f["units_on"], f["units"],
                                    "" if f["units"] == 1 else "s")
               if f["units"]
               else "%d unit%s" % (f["units_on"], "" if f["units_on"] == 1
                                   else "s"))
    empty = ("empty since %s (%s)" % (f["since"].strftime("%H:%M"),
                                      _span(f["empty_min"]))
             if f["since"] else "empty")
    if f["peak"]:
        rate = "peak rate Rs %g a unit, %s-%s" % (
            f["rate"], a.get("peak_start", "18:30"), a.get("peak_end", "22:30"))
    else:
        rate = "Rs %g a unit" % f["rate"]
    morning = "10:00 tomorrow" if f["until"].date() > now.date() else "10:00"
    return [
        "%s%s" % (f["room"], (" - " + f["where"]) if f["where"] else ""),
        "Room %s. The camera sees %s running%s." % (
            empty, running, ", on since %s" % f["on_since"].strftime("%H:%M")
            if f.get("on_since") else ""),
        "Costing about %s an hour now (%s)." % (_money(f["rs_hour"]), rate),
        "Switched off now, it saves about %s by %s." % (_money(f["save"]),
                                                        morning),
    ]


def picture_lines(f, now):
    """The picture's own words, three short lines (20 Dec, Shamroze: "bs
    picture or location bhjdo na simple sa like picture mehi Sb ho"): where,
    since when and how many run, the money."""
    running = ("%d of %d AC running" % (f["units_on"], f["units"])
               if f["units"] else "%d AC running" % f["units_on"])
    empty = ("Empty since %s (%s)" % (f["since"].strftime("%H:%M"),
                                      _span(f["empty_min"]))
             if f["since"] else "Empty")
    morning = "10:00 tomorrow" if f["until"].date() > now.date() else "10:00"
    return [
        "%s%s" % (f["room"], ("  -  " + f["where"]) if f["where"] else ""),
        "%s  |  %s%s" % (empty, running, " since %s" % f[
            "on_since"].strftime("%H:%M") if f.get("on_since") else ""),
        "About %s an hour  |  switch off now: save ~%s by %s" % (
            _money(f["rs_hour"]), _money(f["save"]), morning),
    ]


def _span(minutes):
    if minutes is None:
        return "?"
    m = int(minutes)
    return "%d min" % m if m < 60 else "%dh %02dm" % divmod(m, 60)


def picture(frame, f, now, assumptions=None, boxes=(), width=WIDTH,
            words=None, quality=82):
    """The frame with the running units boxed and a band of words: JPEG
    bytes. `words`: the band's lines (default picture_lines)."""
    import cv2
    import numpy as np
    h, w = frame.shape[:2]
    scale = width / float(w)
    img = cv2.resize(frame, (width, int(h * scale)),
                     interpolation=cv2.INTER_AREA)
    flaps = False
    for box in boxes:
        # (box, "flap" / "display") from running_marks, or a bare box
        kind = "display"
        if len(box) == 2 and isinstance(box[1], str):
            box, kind = box
        flaps = flaps or kind == "flap"
        x1, y1, x2, y2 = (int(round(v * scale)) for v in box)
        pad = max(8, (x2 - x1) // 3)
        a, b = (max(0, x1 - pad), max(0, y1 - pad))
        c, d = (min(width - 1, x2 + pad), min(img.shape[0] - 1, y2 + pad))
        cv2.rectangle(img, (a, b), (c, d), (0, 0, 255), 3)
        if kind == "flap+light":
            continue                 # its light's box, beside it, names both
        label = {"flap": "FLAP OPEN",
                 "light": "AC ON: LIGHT + FLAP"}.get(kind, "AC ON")
        (tw, th), _ = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.7, 2)
        lx = min(max(0, a), width - tw - 8)
        ly = b - 8 if b - th - 12 > 0 else d + th + 10
        cv2.rectangle(img, (lx, ly - th - 6), (lx + tw + 8, ly + 6),
                      (0, 0, 255), -1)
        cv2.putText(img, label, (lx + 4, ly), cv2.FONT_HERSHEY_SIMPLEX, 0.7,
                    (255, 255, 255), 2, cv2.LINE_AA)
    words = list(words) if words else picture_lines(f, now)
    top = np.zeros((64, width, 3), np.uint8)
    top[:] = (30, 30, 190)                      # red, in BGR
    cv2.putText(top, "AC ON - ROOM EMPTY", (18, 44), cv2.FONT_HERSHEY_DUPLEX,
                1.2, (255, 255, 255), 2, cv2.LINE_AA)
    stamp = now.strftime("%a %d %b %Y, %H:%M")
    (tw, _), _ = cv2.getTextSize(stamp, cv2.FONT_HERSHEY_SIMPLEX, 0.8, 2)
    cv2.putText(top, stamp, (width - tw - 18, 42), cv2.FONT_HERSHEY_SIMPLEX,
                0.8, (255, 255, 255), 2, cv2.LINE_AA)
    band = np.zeros((48 + 48 * len(words) + (56 if flaps else 30), width, 3),
                    np.uint8)
    band[:] = (32, 32, 32)
    for i, text in enumerate(words):
        size, col = (1.1, (0, 215, 255)) if i == 0 else (0.95, (255, 255, 255))
        if i == len(words) - 1:
            col = (110, 230, 110)                   # the money, in green
        # never past the edge: a long room name is set smaller
        (tw, _), _ = cv2.getTextSize(text, cv2.FONT_HERSHEY_SIMPLEX, size, 2)
        if tw > width - 36:
            size *= (width - 36) / float(tw)
        cv2.putText(band, text, (18, 48 + 48 * i), cv2.FONT_HERSHEY_SIMPLEX,
                    size, col, 2, cv2.LINE_AA)
    note = "Money is an estimate (rating x compressor time x KE rate), not a meter."
    cv2.putText(band, note, (18, 48 + 48 * len(words) - 4),
                cv2.FONT_HERSHEY_SIMPLEX, 0.55, (170, 170, 170), 1, cv2.LINE_AA)
    if flaps:
        size = 0.55
        (tw, _), _ = cv2.getTextSize(FLAP_NOTE, cv2.FONT_HERSHEY_SIMPLEX,
                                     size, 1)
        if tw > width - 36:
            size *= (width - 36) / float(tw)
        cv2.putText(band, FLAP_NOTE, (18, 48 + 48 * len(words) + 22),
                    cv2.FONT_HERSHEY_SIMPLEX, size, (120, 200, 255), 1,
                    cv2.LINE_AA)
    out = np.vstack([top, img, band])
    ok, data = cv2.imencode(".jpg", out, [cv2.IMWRITE_JPEG_QUALITY, quality])
    return data.tobytes() if ok else None


def load(config_path="rooms.yaml"):
    """What the mail needs from rooms.yaml, read once: assumptions, each
    room's entry, and where it is."""
    import yaml
    cfg = yaml.safe_load(open(config_path, encoding="utf-8")) or {}
    recs = cfg.get("recorders") or {}
    rooms = {}
    for r in cfg.get("rooms") or []:
        campus = (recs.get(r.get("recorder")) or {}).get("campus") or ""
        where = ", ".join(str(x) for x in (r.get("building") or campus,
                                          r.get("floor")) if x)
        rooms[r["name"]] = dict(r, _where=where)
    return {"assumptions": cfg.get("assumptions") or {}, "rooms": rooms}


def brief(worth, now, setup):
    """Slack's words beside the pictures: a line a room, with where it is and
    what it costs an hour."""
    import alerts
    a = (setup or {}).get("assumptions") or {}
    entries = (setup or {}).get("rooms") or {}
    out = []
    for room in worth:
        rc = entries.get(room.name) or {}
        f = facts(room, now, rc, a, rc.get("_where", ""))
        line = alerts.room_brief(room, now)
        if f["where"]:
            line = line.replace("*%s*" % room.name, "*%s* (%s)" % (
                room.name, f["where"]), 1)
        if room.ac_state == "on" and f["rs_hour"]:
            line += alerts.DOT + "~%s/h" % _money(f["rs_hour"])
        out.append(line)
    return "\n".join(out)


def compose(worth, now, ac_units, setup, folder=KEEP, blur=None):
    """(subject, body, [(file name, JPEG bytes)]) for the rooms due. blur:
    the loop's privacy_blur.anonymize -- anybody the empty room's count
    missed (a sleeper set aside as still) is blurred before it is sent."""
    import ac_detect as ad
    import cv2
    a = (setup or {}).get("assumptions") or {}
    entries = (setup or {}).get("rooms") or {}
    pictures, parts, total_hour, total_save = [], [], 0.0, 0.0
    for room in worth:
        rc = entries.get(room.name) or {}
        f = facts(room, now, rc, a, rc.get("_where", ""))
        words = lines_for(f, now, a)
        # 20 Dec: summed by the units the line says run, not by ac_state --
        # a room gathered while "on" can be read unknown by the pass the
        # mail goes out on (sun on the unit), and the mail said "1 of 2
        # running, Rs 40 an hour" over "All together: Rs 0 an hour"
        if f["units_on"] or room.ac_state == "on":
            total_hour += f["rs_hour"]
            total_save += f["save"]
        cfg = (ac_units or {}).get(room.name)
        blocks = ad.blocks(cfg, room.recorder) if cfg else []
        # the camera that shows a unit running, else the newest
        frame, boxes, _ = best_frame(room.name, blocks, now, folder)
        if boxes and all(kind == "flap" for _, kind in boxes):
            # 20 Dec (Shamroze: "flap khule reh jaye"): said in words too
            words.append("Seen by an open flap only, no display in view: an "
                         "AC switched off at the breaker can leave its flap "
                         "open. If it has stood open for hours, check by hand.")
        got = None
        if frame is not None and blur is not None:
            try:
                frame = blur(frame)
            except Exception:                               # noqa: BLE001
                frame = None                # unblurred is never sent
        if frame is not None:
            got = picture(frame, f, now, a, boxes)
        if got:
            # readable: Slack shows the file's name as the picture's title
            title = ("%s - %s" % (room.name, f["where"]) if f["where"]
                     else room.name)
            title = "".join(c if c.isalnum() or c in " ()-," else " "
                            for c in title).strip()[:60]
            name = "%s %s.jpg" % (title, now.strftime("%H-%M"))
            pictures.append((name, got))
            words.append("(picture attached: %s)" % name)
        else:
            words.append("(no picture from the last %d minutes)" % WITHIN)
        parts.append("\n".join(words))
    n = len(worth)
    # 20 Dec: the subject is all Slack shows beside the pictures, so it
    # says where and what it costs, short
    first = entries.get(worth[0].name) or {}
    subject = "[night] AC on in %s - about %s an hour" % (
        ("%s (%s)" % (worth[0].name, first["_where"])
         if first.get("_where") else worth[0].name)
        if n == 1 else "%d empty rooms" % n, _money(total_hour))
    body = "\n\n".join(
        ["%s. Seen by the cameras: these rooms are empty and their AC is "
         "running." % now.strftime("%A %d %B, %H:%M")] + parts +
        ["All together: about %s an hour now; switched off now, about %s "
         "saved by 10:00." % (_money(total_hour), _money(total_save)),
         "Money is an estimate (each unit's rating x the share of time a "
         "compressor runs x the KE rate of each hour), not a meter reading. "
         "A mail follows when the camera sees it off.",
         "Sent by Disrupt Workplace."])
    return subject, body, pictures
