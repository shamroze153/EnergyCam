"""Tell somebody a room is empty and still being cooled.

The dashboard only works while somebody is looking at it, and the hours
worth money are the ones when nobody is: eight at night, Sunday afternoon.
This is the part that speaks without being asked.

Which makes restraint the whole design. An alert that arrives too often is
not a weaker version of a useful alert, it is a filter rule in somebody's
inbox, and after that the system is off without anyone deciding to turn it
off. So:

  One room, one episode, one mention. A room is mentioned when its empty
  period first passes its threshold, and not again for that period. Walking
  in and out of it starts a new period, which is why there is also a
  cooldown: a chair that reads as a person once an hour would otherwise
  manufacture a fresh episode every hour, all night.

  One email, not one per room. Rooms empty together at the end of the day,
  so they are gathered and sent as a list.

  Nothing is claimed that was not measured. Until a room's unit is
  calibrated, its state is unknown, and the mail says the room is empty and
  asks whether the unit is on -- it does not announce waste it cannot see.
  A room whose unit is known to be OFF is never mentioned at all: that is
  the room that got it right.

Off unless asked for. --alerts turns it on; without it the loop prints what
it would have sent and sends nothing.
"""
import json
import os
import smtplib
import ssl
from datetime import datetime, timedelta
from email.message import EmailMessage
from email.utils import formatdate

from schedule import WORKING, describe, period
import let_pass

# Rooms that become due within this of each other travel in one email.
GATHER_SECONDS = 600
# However the empty periods fall, one room is not mentioned twice inside
# this. A camera that invents a person once an hour would otherwise start a
# fresh episode each time and mention the room all night.
ROOM_COOLDOWN = timedelta(hours=2)
# A floor under the whole thing, whatever happens upstream.
MIN_GAP_SECONDS = 900


def recipients():
    """Who to write to. RECEIVER_EMAIL may hold several, comma separated."""
    raw = os.getenv("ALERT_TO") or os.getenv("RECEIVER_EMAIL") or ""
    return [a.strip() for a in raw.split(",") if a.strip()]


def configured():
    return slack_configured() or bool(
        os.getenv("SENDER_EMAIL") and os.getenv("APP_PASSWORD")
        and recipients())


def why_not_configured():
    missing = [name for name in ("SENDER_EMAIL", "APP_PASSWORD")
               if not os.getenv(name)]
    if not recipients():
        missing.append("ALERT_TO (or RECEIVER_EMAIL)")
    return ", ".join(missing)


def spell_wait(minutes):
    if minutes is None:
        return "a while"
    minutes = int(minutes)
    if minutes < 60:
        return "%d min" % minutes
    hours, rest = divmod(minutes, 60)
    return "%dh" % hours if not rest else "%dh %dm" % (hours, rest)


def looks_on(room):
    """Its flap was seen to open and stands open, its light in no camera
    (24 Dec, flap_watch.py): probably running, for somebody to look at."""
    return room.ac_state != "on" and \
        getattr(room, "flap_since", None) is not None


def began(room):
    return room.flap_since if looks_on(room) else \
        getattr(room, "ac_on_since", None)


def started_later(room):
    """The unit was seen to start well after the room fell empty."""
    on, empty = began(room), room.empty_since
    return bool(on and empty and (on - empty).total_seconds() > 300)


def episode_of(room):
    """What one mention covers: the room empty since then, or its unit seen
    to start since then."""
    return began(room) if started_later(room) else room.empty_since


def line_for(room, now):
    """One room, in one line, saying only what is known about it."""
    waited = spell_wait(room.empty_minutes(now))
    if room.ac_state == "on" and started_later(room):
        # 22 Dec: "empty 9h, and its unit is ON" of a unit switched on ten
        # minutes before was read as on since yesterday
        return ("%s — its AC has been ON for %s with nobody in (on since"
                " %s; the room empty %s). Switch it off."
                % (room.name, spell_wait((now - room.ac_on_since)
                                         .total_seconds() / 60.0),
                   room.ac_on_since.strftime("%H:%M"), waited))
    if room.ac_state == "on":
        return ("%s — empty %s, and its unit is ON. Switch it off."
                % (room.name, waited))
    if looks_on(room):
        return ("%s — empty %s, and its AC looks ON: the flap has been open"
                " since %s. Its light is in no camera, so please look."
                % (room.name, waited, room.flap_since.strftime("%H:%M")))
    if room.ac == "visible":
        return ("%s — empty %s. Its unit has not been calibrated, so nobody"
                " can say whether it is running: please look." % (room.name,
                                                                  waited))
    return ("%s — empty %s. Its unit is not in any camera, so somebody has to"
            " walk past and check it." % (room.name, waited))


# What Slack shows (22 Dec, Shamroze: "slack bht lambay msgs ja rahe ...
# point to point bheja karo"): a line a room -- what, since when, how long.
# The mail keeps the whole text.
DOT = " \u00b7 "


def room_brief(room, now):
    """One room for Slack: "red dot  Finance Room . AC ON, nobody in . 48 min
    (since 10:22)"."""
    since = episode_of(room)
    waited = spell_wait((now - since).total_seconds() / 60.0) if since \
        else spell_wait(room.empty_minutes(now))
    when = "%s%s" % (waited, " (since %s)" % since.strftime("%H:%M")
                     if since else "")
    if room.ac_state == "on":
        import come_back
        return ":red_circle: *%s*%sAC ON, nobody in%s%s%s" % (
            room.name, DOT, DOT, when, DOT + come_back.WORDS
            if come_back.done(room.name, room.empty_since) else "")
    if looks_on(room):
        return (":large_orange_circle: *%s*%sAC looks ON (flap open), nobody"
                " in%s%s%splease check" % (room.name, DOT, DOT, when, DOT))
    return ":large_yellow_circle: *%s*%sempty %s%scheck the AC by hand" % (
        room.name, DOT, when, DOT)


def brief(rooms, now):
    return "\n".join(room_brief(r, now) for r in rooms)


def brief_closed(done):
    """"green tick  Finance Room . AC off . 18 min after the alert"."""
    return "\n".join(":white_check_mark: *%s*%s%s%s%s" % (
        name, DOT, "AC off" if how == "switched off" else how, DOT,
        spell_wait(minutes) + " after the alert")
        for name, minutes, how in done)


def seen_off(room):
    """Every unit of the room a camera reads is off, though the room has
    others in no camera: its own state is never "off" then (Prompt Cafe,
    whose alerts could only end by people coming back)."""
    if room.ac_state is not None or looks_on(room):
        return False
    return bool(getattr(room, "flaps_shut", False)) or (
        room.ac_units_on == 0
        and "not read this time" not in str(room.ac_detail or ""))


class Alerter:
    """Decides what is worth saying, and refuses to say it twice.

    seen_only (3 Dec, Shamroze: waste only for ACs a camera sees): a room
    is mentioned only when a camera SEES its unit running -- never "please
    look" for a unit nobody reads. And the loop is closed: a room mentioned
    stays open until the camera sees its unit off (or people back), and
    closed() says so, with how long it took."""

    def __init__(self, send=True, gather_seconds=GATHER_SECONDS,
                 min_gap_seconds=MIN_GAP_SECONDS, cooldown=ROOM_COOLDOWN,
                 seen_only=False, evening=None):
        self.send = send
        # a time of day (the peak tariff's start): a room told of before it
        # and still running in its empty room then is told of once more
        self.evening = evening
        self.gather_seconds = gather_seconds
        self.min_gap_seconds = min_gap_seconds
        self.cooldown = cooldown
        self.seen_only = seen_only
        self.episode = {}        # room -> the empty_since already mentioned
        self.last_said = {}      # room -> when it was last mentioned
        self.waiting = []        # rooms gathered but not yet sent
        self.first_waited = None
        self.last_sent = None
        self.open = {}           # room -> when it was mentioned, still on
        self.done = []           # (room, minutes, how) not yet told
        self.last_done_sent = None

    # 22 Dec: all of this lived in the loop's memory only, and the loop was
    # restarted 53 times in three weeks: each time every room already told
    # about was told about again, and one switched off after it was never
    # written down as switched off -- the "how long until somebody acts" that
    # the savings are judged by.
    TIMES = ("episode", "last_said", "open")
    ONCE = ("last_sent", "last_done_sent")

    def keep(self, path):
        """Write down what has been said, for the next run. Never raises."""
        def iso(t):
            return t.isoformat() if t is not None else None
        d = {k: {r: iso(t) for r, t in getattr(self, k).items()}
             for k in self.TIMES}
        d.update({k: iso(getattr(self, k)) for k in self.ONCE})
        d["done"] = [list(x) for x in self.done]
        try:
            with open(path + ".tmp", "w", encoding="utf-8") as fh:
                json.dump(d, fh)
            os.replace(path + ".tmp", path)
        except (OSError, TypeError, ValueError):
            pass

    def take_back(self, path, now, within=timedelta(hours=24)):
        """What the last run said, but for what is a day old: how many rooms.
        A file that is not there or cannot be read is nothing said."""
        def when(s):
            return datetime.fromisoformat(s) if s else None
        try:
            with open(path, encoding="utf-8") as fh:
                d = json.load(fh)
            said = {r: when(t) for r, t in d["last_said"].items()}
            fresh = {r for r, t in said.items() if t and now - t <= within}
            got = {k: {r: when(t) for r, t in d[k].items() if r in fresh}
                   for k in self.TIMES}
            once = {k: when(d.get(k)) for k in self.ONCE}
            done = [(str(r), float(m), str(how)) for r, m, how in
                    d.get("done") or []]
        except (OSError, ValueError, KeyError, TypeError, AttributeError):
            return 0
        for k, v in list(got.items()) + list(once.items()):
            setattr(self, k, v)
        self.done = done
        return len(fresh)

    def unsaid(self, rooms):
        """The message did not go: the rooms may be mentioned again, and are
        not waited for as if somebody had been told."""
        for room in rooms:
            for k in self.TIMES:
                getattr(self, k).pop(room.name, None)

    def worth_saying(self, room, now, hours=None):
        if self.seen_only and room.ac_state != "on" and not looks_on(room):
            return False
        if not room.due_for_check(now, hours):
            return False
        if self.episode.get(room.name) == episode_of(room) and \
                not self.evening_again(room, now):
            return False                      # already said, same episode
        last = self.last_said.get(room.name)
        if last is not None and now - last < self.cooldown:
            return False                      # said recently, whatever the episode
        return True

    def evening_again(self, room, now):
        """Told of by day, and still seen running as the peak begins. 23 Dec:
        141 Room 20 was told of at two in the afternoon of 21 December, and
        its unit ran on for a night and a day with not a word more -- through
        the dearest hours, the ones Shamroze had asked for by name ("peak time
        to must", 17 Dec). Once an evening; it would have been one message in
        those two weeks."""
        last = self.last_said.get(room.name)
        if self.evening is None or last is None or not (
                room.ac_state == "on" or looks_on(room)):
            return False
        begins = now.replace(hour=self.evening.hour, second=0, microsecond=0,
                             minute=self.evening.minute)
        return last < begins <= now

    def consider(self, rooms, now, hours=None):
        """Gather what is due. Returns the rooms to write about, or []."""
        for room in rooms:
            if self.worth_saying(room, now, hours) and \
                    room.name not in [r.name for r in self.waiting]:
                self.waiting.append(room)
                if self.first_waited is None:
                    self.first_waited = now
        # 22 Dec, 20:35: a room's unit was seen running once, could not be
        # read from the next pass on, and the alert went out twelve minutes
        # later as if it still ran. What waits is looked at again: a room no
        # longer due (people back, its unit off) is dropped, and one whose
        # unit is not seen running at this very pass waits on, unsaid.
        self.waiting = [r for r in self.waiting if r.due_for_check(now, hours)]
        if not self.waiting:
            self.first_waited = None
            return []
        ready = [r for r in self.waiting if self.worth_saying(r, now, hours)]
        if not ready:
            return []
        if self.last_sent is not None and \
                (now - self.last_sent).total_seconds() < self.min_gap_seconds:
            return []
        # Hold briefly so rooms emptying together arrive together, but never
        # hold the first one so long that the message is stale.
        if (now - self.first_waited).total_seconds() < self.gather_seconds \
                and len(ready) < 6:
            return []
        self.waiting = [r for r in self.waiting if r not in ready]
        self.first_waited = now if self.waiting else None
        for room in ready:
            self.episode[room.name] = episode_of(room)
            self.last_said[room.name] = now
            if room.ac_state == "on" or looks_on(room):
                # from the first word on: how long until somebody acted
                self.open.setdefault(room.name, now)
        self.last_sent = now
        return ready

    def closed(self, rooms, now, give_up=timedelta(hours=12)):
        """Rooms told about whose unit the camera now sees OFF, or that
        people came back to: [(room, minutes since the mail, how)] -- held
        until min_gap_seconds since the last such mail, then all at once.
        A room still on after `give_up` is dropped without a word."""
        by_name = {r.name: r for r in rooms}
        for name, at in list(self.open.items()):
            r = by_name.get(name)
            how = None
            if r is not None and (r.ac_state == "off" or seen_off(r)):
                how = "switched off"
            elif r is not None and r.status == "occupied":
                how = "people came back"
            elif now - at > give_up:
                self.open.pop(name, None)
                continue
            if how:
                self.open.pop(name, None)
                self.done.append((name, (now - at).total_seconds() / 60.0,
                                  how))
        if not self.done:
            return []
        if self.last_done_sent is not None and \
                (now - self.last_done_sent).total_seconds() < \
                self.min_gap_seconds:
            return []
        out, self.done = self.done, []
        self.last_done_sent = now
        return out


def compose(rooms, now, hours=None):
    after = period(now, hours) != WORKING
    subject = "%s%d room%s empty%s" % (
        "[after hours] " if after else "",
        len(rooms), "" if len(rooms) == 1 else "s",
        " and cooled" if any(r.ac_state == "on" for r in rooms) else "")
    lines = ["%s, %s." % (now.strftime("%A %d %B, %H:%M"), describe(now, hours)),
             ""]
    lines += ["  - " + line_for(r, now) for r in rooms]
    lines += ["",
              "Nothing here is a reading of an electricity meter. It is a"
              " count of people from the cameras already on the building, and"
              " where a unit has not been calibrated its state is unknown"
              " rather than assumed.",
              "",
              "Sent by Disrupt Workplace. To stop these, run the loop without"
              " --alerts."]
    return subject, "\n".join(lines)


def compose_closed(done, now):
    """The loop closed: which rooms' units the camera saw go off (or that
    people came back to), and how long after the mail."""
    subject = "Done: %s" % (done[0][0] if len(done) == 1 else
                            "%d rooms" % len(done))
    lines = ["%s." % now.strftime("%A %d %B, %H:%M"), ""]
    lines += ["  - %s — %s, %s after the alert."
              % (name, how, spell_wait(minutes)) for name, minutes, how in done]
    lines += ["", "Seen by the cameras. Sent by Disrupt Workplace."]
    return subject, "\n".join(lines)


def log_said(rooms, now, path="alerts_said.csv"):
    """Each alert that reached somebody as a line: the room, since when its
    unit was seen on with nobody in, how many units (alerts_log.csv has when
    it went off). Never raises."""
    try:
        new = not os.path.exists(path)
        with open(path, "a", encoding="utf-8") as fh:
            if new:
                fh.write("said_at,room,on_since,units_on\n")
            for r in rooms:
                since = episode_of(r)
                fh.write('%s,"%s",%s,%s\n' % (
                    now.strftime("%Y-%m-%d %H:%M"),
                    str(r.name).replace('"', "'"),
                    since.strftime("%Y-%m-%d %H:%M") if since else "",
                    r.ac_units_on if r.ac_units_on is not None else ""))
    except OSError:
        pass


def log_closed(done, now, path="alerts_log.csv"):
    """Each closed alert as a line (room, when, minutes to off, how): how
    fast rooms are switched off, week by week. Never raises."""
    try:
        new = not os.path.exists(path)
        with open(path, "a", encoding="utf-8") as fh:
            if new:
                fh.write("closed_at,room,minutes,how\n")
            for name, minutes, how in done:
                fh.write('%s,"%s",%.0f,%s\n' % (now.strftime(
                    "%Y-%m-%d %H:%M"), str(name).replace('"', "'"), minutes,
                    how))
    except OSError:
        pass


def deliver(subject, body, to=None, host="smtp.gmail.com", port=465,
            pictures=None, brief=None):
    """Send it. Raises on failure -- the caller decides what that means.
    A connection dropped on 465 is tried once on 587 (STARTTLS), as the
    Monday mail is; a refused login is not tried again. pictures: [(file
    name, JPEG bytes)] attached (17 Dec: the night's mail, night_mail).
    brief: all that Slack shows, in place of the subject and body."""
    # 18 Dec: the laptop's Kaspersky cuts every Gmail login, so no mail has
    # ever left it. Slack first, where set; the mail is still tried, and
    # either one reaching somebody is a success.
    slack_n, slack_err = 0, None
    if slack_configured():
        try:
            slack_n = slack_post(subject, body, pictures, brief=brief) \
                if brief else slack_post(subject, body, pictures)
        except Exception as e:                              # noqa: BLE001
            let_pass.note()
            slack_err = e
    if not (os.getenv("SENDER_EMAIL") and os.getenv("APP_PASSWORD")):
        if slack_n:
            return slack_n
        raise slack_err or RuntimeError("no mail account and no Slack")
    try:
        return slack_n + _mail(subject, body, to, host, port, pictures)
    except Exception:
        if slack_n:
            return slack_n
        raise


def slack_configured():
    return bool(os.getenv("SLACK_BOT_TOKEN") and os.getenv("SLACK_CHANNEL"))


def _windows_trust_session():
    """A requests session that checks certificates against Windows' own store
    (truststore), for Slack's calls only. The office laptop's Kaspersky signs
    every TLS connection with its own root, which Windows trusts and certifi
    does not (18 Dec: CERTIFICATE_VERIFY_FAILED). Verification stays on.
    Without truststore it is a plain session."""
    import requests
    session = requests.Session()
    try:
        import ssl
        import truststore
        from requests.adapters import HTTPAdapter

        class _Adapter(HTTPAdapter):
            def init_poolmanager(self, *args, **kwargs):
                kwargs["ssl_context"] = truststore.SSLContext(
                    ssl.PROTOCOL_TLS_CLIENT)
                return super().init_poolmanager(*args, **kwargs)
        session.mount("https://", _Adapter())
    except ImportError:
        pass
    return session


def slack_post(subject, body, pictures=None, post=None, brief=None):
    """The alert as a Slack message from the app's bot (SLACK_BOT_TOKEN,
    scopes chat:write and files:write) to SLACK_CHANNEL (a channel ID the
    bot is in), the pictures attached. Raises on any refusal. The token
    lives only in .env and is never printed."""
    import json
    if post is None:
        post = _windows_trust_session().post
    head = {"Authorization": "Bearer " + os.getenv("SLACK_BOT_TOKEN", "")}
    channel = os.getenv("SLACK_CHANNEL")
    # 20 Dec (Shamroze: "slack p weird bhjte ho ... bs picture or location
    # bhjdo na simple sa like picture mehi Sb ho"): with pictures, one line
    # -- the subject (room, where, Rs an hour) -- and the pictures carry the
    # rest; the long text stays in the mail
    text = brief or ("*%s*" % subject if pictures
                     else "*%s*\n%s" % (subject, body))

    def ok(r, what):
        r = r.json()
        if not r.get("ok"):
            raise RuntimeError("Slack %s: %s" % (what, r.get("error")))
        return r
    if not pictures:
        ok(post("https://slack.com/api/chat.postMessage", headers=head,
                json={"channel": channel, "text": text}, timeout=30),
           "message")
        return 1
    files = []
    for name, data in pictures:
        r = ok(post("https://slack.com/api/files.getUploadURLExternal",
                    headers=head, data={"filename": name,
                                        "length": len(data)}, timeout=30),
               "upload")
        up = post(r["upload_url"], files={"file": (name, data, "image/jpeg")},
                  timeout=60)
        if getattr(up, "status_code", 200) != 200:
            raise RuntimeError("Slack upload: HTTP %s" % up.status_code)
        files.append({"id": r["file_id"], "title": name})
    ok(post("https://slack.com/api/files.completeUploadExternal",
            headers=head, data={"files": json.dumps(files),
                                "channel_id": channel,
                                "initial_comment": text}, timeout=30),
       "post")
    return 1


def _mail(subject, body, to, host, port, pictures):
    sender = os.getenv("SENDER_EMAIL")
    password = os.getenv("APP_PASSWORD")
    to = to or recipients()
    message = EmailMessage()
    message["From"] = "Disrupt Workplace <%s>" % sender
    message["To"] = ", ".join(to)
    message["Subject"] = subject
    message["Date"] = formatdate(localtime=True)
    message.set_content(body)
    for name, data in pictures or []:
        message.add_attachment(data, maintype="image", subtype="jpeg",
                               filename=name)
    last = None
    for p in (port, 587 if port != 587 else 465):
        try:
            if p == 465:
                with smtplib.SMTP_SSL(host, p,
                                      context=ssl.create_default_context(),
                                      timeout=30) as server:
                    server.login(sender, password)
                    server.send_message(message)
            else:
                with smtplib.SMTP(host, p, timeout=30) as server:
                    server.ehlo()
                    server.starttls(context=ssl.create_default_context())
                    server.ehlo()
                    server.login(sender, password)
                    server.send_message(message)
            return len(to)
        except (smtplib.SMTPServerDisconnected, smtplib.SMTPConnectError,
                ConnectionError, TimeoutError, ssl.SSLError) as e:
            last = e
    raise last


if __name__ == "__main__":
    # python alerts.py --slack-test: one test message to SLACK_CHANNEL, to
    # see the Slack set-up works before the loop is restarted
    import sys
    from dotenv import load_dotenv
    load_dotenv()
    if "--slack-test" in sys.argv:
        if not slack_configured():
            sys.exit("SLACK_BOT_TOKEN and SLACK_CHANNEL are not both in .env")
        try:
            slack_post("Disrupt Workplace: Slack works",
                       "Alerts about empty rooms with the AC on will come "
                       "here.")
            print("sent: look in the Slack channel")
        except Exception as e:                              # noqa: BLE001
            let_pass.note()
            sys.exit("Slack refused: %s" % e)
