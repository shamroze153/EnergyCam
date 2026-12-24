"""Check the room state machine without touching a recorder.

This exists because of one specific failure. The single-room system once sent
an alert saying a room was empty while two people were in the snapshot attached
to it. Multiplying that across thirty rooms multiplies the ways it can happen:
a camera that does not answer, a room watched by two cameras where only one
replies, a restart after an hour of downtime.

Every case below is one of those. Run it after changing anything in Room:

    python test_room_loop.py
"""
import datetime
import sys
import types

for name, module in (
        # Enough of OpenCV for the state machine and the evidence catcher.
        # imwrite really writes, because "did it save the frame" is one of
        # the things worth checking and a stub that lies about it would let
        # that break unnoticed.
        ("cv2", types.SimpleNamespace(
            resize=lambda *a, **k: None, INTER_LINEAR=1,
            FONT_HERSHEY_SIMPLEX=0,
            rectangle=lambda *a, **k: None, putText=lambda *a, **k: None,
            imwrite=lambda path, img, *params:
                open(path, "wb").write(b"\xff\xd8") > 0)),
        ("dotenv", types.SimpleNamespace(load_dotenv=lambda: None)),
        # Stubbed so the state machine can be checked anywhere, including on a
        # machine with no database driver installed. Nothing here touches it.
        ("psycopg2", types.SimpleNamespace(Error=Exception, connect=None)),
        ("privacy_blur", types.SimpleNamespace(count_people=lambda *a, **k: 0,
                                               people_boxes=lambda *a, **k: [],
                                               anonymize=lambda f, m: f,
            DETECTOR="yolov8s.pt")),
        ("test_camera", types.SimpleNamespace(build_url=lambda *a, **k: "",
                                              split_host=lambda h, default=554: (h.rsplit(":", 1)[0], int(h.rsplit(":", 1)[1])) if ":" in h else (h, default),
                                              grab=lambda *a, **k: (None, "")))):
    sys.modules.setdefault(name, module)

import room_loop  # noqa: E402
from room_loop import PKT, Room  # noqa: E402
import tempfile as _seat_tmp  # noqa: E402

# The stand-in people these tests count must not land in the real seat notes.
room_loop.SEATS_DIR = _seat_tmp.mkdtemp()
room_loop.AC_KEEP_DIR = _seat_tmp.mkdtemp()
room_loop.STILL_FILE = _seat_tmp.mktemp(suffix=".json")
room_loop.STILL_STATE = _seat_tmp.mktemp(suffix=".npz")
# Nor in the Progress employees' rows and desk pictures (23 Nov: a test
# pass at 21:47:59 wrote "away" for all five into the day's real file).
if getattr(room_loop, "progress_track", None) is not None:
    room_loop.progress_track.OUT = _seat_tmp.mkdtemp()
    room_loop.progress_track.CROPS = _seat_tmp.mkdtemp()
# And every desk's rows and the seats' faces (24 Nov: a test pass wrote
# 1,289 "away" rows into the day's real desks_activity file).
if getattr(room_loop, "desk_watch", None) is not None:
    room_loop.desk_watch.OUT = _seat_tmp.mkdtemp()
    room_loop.desk_watch.CROPS = _seat_tmp.mkdtemp()
if getattr(room_loop, "seat_faces", None) is not None:
    room_loop.seat_faces.OUT = _seat_tmp.mkdtemp()
if getattr(room_loop, "cctv_faces", None) is not None:
    room_loop.cctv_faces.SIGHTINGS = _seat_tmp.mkdtemp()

# The frames these tests hand out are blank, which since 23 Dec is a camera
# with no picture; check_no_picture puts the real rule back for its own.
NO_PICTURE = room_loop.view_check.no_picture
room_loop.view_check.no_picture = lambda frame: False
room_loop.view_check.keep = lambda *a, **k: None

T0 = datetime.datetime(2026, 11, 5, 18, 0, tzinfo=PKT)
FAILURES = []


def at(minutes):
    return T0 + datetime.timedelta(minutes=minutes)


def room(**overrides):
    cfg = dict(name="Marketing", recorder="dvr2", channels=[3, 13],
               ac="visible", empty_after_minutes=45)
    cfg.update(overrides)
    return Room(cfg)


def check(label, got, want):
    ok = got == want
    print("%-4s %s" % ("OK" if ok else "FAIL", label))
    if not ok:
        FAILURES.append("%s: got %r, wanted %r" % (label, got, want))



# ---------------------------------------------------------------- staying up

def check_flicker(check, room, T0):
    """A detector that finds somebody in half the frames must not flip a room.

    Watched live, Admin Room scored a seated person at 0.40, 0.46, 0.53,
    0.31 and 0.54, with nothing at all on four frames in between, over
    ninety seconds, while he sat still. One blank frame used to be enough
    to call the room empty, so the room flipped every few minutes: the
    live view wrong half the time, and first-seen and last-seen reduced to
    the first and last coin toss.
    """
    import datetime as dt

    def later(minutes):
        return T0 + dt.timedelta(minutes=minutes)

    # Seen, then one blank pass: still occupied, and saying why.
    r = room()
    r.observe(people=1, answered=2, now=T0)
    r.observe(people=0, answered=2, now=later(2))
    check("one blank pass does not empty an occupied room", r.status,
          "occupied")
    check("and the room says it is holding", "holding" in r.detail, True)
    check("no empty clock has started", r.empty_since, None)

    # A second blank confirms it.
    r.observe(people=0, answered=2, now=later(4))
    check("a second blank pass does", r.status, "empty")

    # ...and the clock is backdated to the first blank, so nothing is lost.
    check("the empty clock runs from the first blank, not the second",
          r.empty_since, later(2))
    check("so the room is already 2 minutes empty, not 0",
          round(r.empty_minutes(later(4))), 2)

    # Somebody reappearing in between resets it: this is the flicker.
    r = room()
    r.observe(people=1, answered=2, now=T0)
    for minute in (2, 6, 10):
        r.observe(people=0, answered=2, now=later(minute))
        check("blank at %d min holds" % minute, r.status, "occupied")
        r.observe(people=1, answered=2, now=later(minute + 2))
        check("and the person at %d min keeps it occupied" % (minute + 2),
              r.status, "occupied")
    check("ninety seconds of flicker never calls the room empty",
          r.empty_since, None)

    # Somebody being seen must also end the previous run of blanks. Leaving
    # it in place dates the next spell of emptiness from the one before it:
    # the room reads as empty for hours, the alerter takes it for the same
    # episode it has already mentioned, and nobody is ever told.
    r = room()
    r.observe(people=0, answered=2, now=T0)
    check("empty from the start", r.empty_since, T0)
    r.observe(people=2, answered=2, now=later(60))
    r.observe(people=0, answered=2, now=later(62))
    r.observe(people=0, answered=2, now=later(64))
    check("the new empty spell is dated from after they left",
          r.empty_since, later(62))
    check("not from the spell before it",
          r.empty_minutes(later(64)), 2.0)

    # A room that really is empty still gets there, and promptly.
    r = room()
    r.observe(people=0, answered=2, now=T0)
    check("a room not previously occupied is empty at once", r.status,
          "empty")
    check("and dated from that first pass", r.empty_since, T0)

    # A camera dropping out mid-hold says nothing either way. It must not
    # count towards empty, and it must not undo the hold -- a camera
    # blinking once would otherwise empty a room somebody is sitting in.
    r = room()
    r.observe(people=1, answered=2, now=T0)
    r.observe(people=0, answered=1, now=later(2))
    check("a half-answered pass is unknown", r.status, "unknown")
    r.observe(people=0, answered=2, now=later(4))
    check("and it did not count as a blank, so one blank still holds",
          r.status, "occupied")
    r.observe(people=0, answered=2, now=later(6))
    check("the second real blank empties it", r.status, "empty")

    # The same, with no camera answering at all.
    r = room()
    r.observe(people=1, answered=2, now=T0)
    r.observe(people=0, answered=2, now=later(2))
    r.observe(people=0, answered=0, now=later(4))
    check("no camera answering reads as unknown", r.status, "unknown")
    r.observe(people=0, answered=2, now=later(6))
    check("and the hold survived it, so this is the second blank",
          r.status, "empty")


def check_one_stream_rule(check):
    """Everything that grabs a frame must grab the one the loop reads.

    tune_detect and calibrate_room --live chose the stream from the
    recorder alone and ignored the room's own `stream: main`. A room the
    loop reads at 2560x1440 was then calibrated on 640x360, and the loop
    refused every reading from it for ever as a size mismatch -- a
    calibration that looks finished and can never be used. tune_detect
    also fetched a cross-recorder room's second camera from its first
    recorder, so "H First Floor Lobby ch16" came back as Reception.
    """
    import glob
    import re
    import types

    room = types.SimpleNamespace(stream="main")
    check("a room's own main stream wins over a sub-stream recorder",
          room_loop.wants_main(room, {"stream": "sub"}), True)
    room = types.SimpleNamespace(stream=None)
    check("with no room setting the recorder decides",
          room_loop.wants_main(room, {"stream": "main"}), True)
    check("and the default is the sub-stream",
          room_loop.wants_main(room, {}), False)

    offenders = []
    for path in glob.glob("*.py"):
        if path.startswith("test_"):
            continue
        text = open(path, encoding="utf-8").read()
        # Reading the recorder's stream setting is the decision; reading a
        # room's own setting into room.stream is just loading config.
        body = text.split("def wants_main(")[0] + \
            text.split("def wants_main(")[-1].split("\ndef ", 1)[-1] \
            if "def wants_main(" in text else text
        if re.search(r'rec(?:orders\[[^]]+\])?\.get\("stream"', body):
            offenders.append(path)
    check("no file decides the stream for itself", offenders, [])

    tune = open("tune_detect.py", encoding="utf-8").read()
    check("tune_detect walks every camera, recorder included",
          "for rec_name, channel in room.cameras" in tune, True)


def check_evidence_keeps_the_night(check):
    """The night's pictures must survive the morning.

    On 11 Nov the evidence folder held nothing from the night. Opening is
    10:00, so 09:15 counted as after hours; everybody arriving was
    photographed every two minutes on every camera, the 400-picture cap
    filled in three quarters of an hour, and the night -- the only part
    anybody wanted -- was pruned to make room.
    """
    import datetime as dt
    from schedule import PKT

    hours = {"operations": {"days": ["mon", "tue", "wed", "thu", "fri"],
                            "start": "10:00", "end": "20:00"}}
    def at(h, m=0, day=11):                       # 11 Nov 2026 is a Wednesday
        return dt.datetime(2026, 11, day, h, m, tzinfo=PKT)

    worthy = room_loop.evidence_worthy
    check("three in the morning is worth a picture", worthy(at(3), hours), True)
    check("half past nine is people arriving", worthy(at(9, 30), hours), False)
    check("so is nine o'clock", worthy(at(9, 0), hours), False)
    check("ten to nine is still the night", worthy(at(8, 50), hours), True)
    check("half past eight in the evening is people leaving",
          worthy(at(20, 30), hours), False)
    check("ten past nine at night is the night again",
          worthy(at(21, 10), hours), True)
    check("working hours never are", worthy(at(14), hours), False)
    check("a Saturday afternoon is", worthy(at(15, day=14), hours), True)

    # One picture per camera per EVIDENCE_EVERY, so one stuck camera cannot
    # evict every other camera's night.
    import tempfile
    import types
    import numpy as np

    folder = tempfile.mkdtemp()
    room_loop._last_evidence.clear()
    fake_room = types.SimpleNamespace(name="Lobby", cameras=[("dvr2", 12)],
                                      conf=None, ignore={})
    frame = np.zeros((1080, 1920, 3), np.uint8)
    saved_boxes = room_loop.people_boxes
    room_loop.people_boxes = lambda *a, **k: [(10, 10, 60, 160, 0.9)]
    try:
        first = room_loop.keep_evidence(fake_room, {("dvr2", 12): frame},
                                        None, 1280, 0.7, folder, at(3, 0))
        again = room_loop.keep_evidence(fake_room, {("dvr2", 12): frame},
                                        None, 1280, 0.7, folder, at(3, 2))
        later = room_loop.keep_evidence(fake_room, {("dvr2", 12): frame},
                                        None, 1280, 0.7, folder, at(3, 11))
    finally:
        room_loop.people_boxes = saved_boxes
        room_loop._last_evidence.clear()
    check("the first sighting is kept", len(first), 1)
    check("two minutes later the same camera is not photographed again",
          len(again), 0)
    check("ten minutes later it is", len(later), 1)


def check_xmeye(check):
    """XMeye recorders want the login inside the path, and it must not leak.

    141-C/D's XVR2 is a white-label XMeye/Xiongmai DVR, which none of the
    three known makes describes. Its RTSP path carries user= and password=
    itself, so the console mask that hid "user:pass@" would have printed
    that password in full on every failed grab.
    """
    # The real module, by path: this file puts a stand-in for test_camera
    # in sys.modules so the loop can be run without cameras.
    import importlib.util
    spec = importlib.util.spec_from_file_location("real_test_camera",
                                                  "test_camera.py")
    tc = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(tc)
    url = tc.build_url("192.168.67.59", 3, "admin", "p@ss#1", False, "xmeye")
    check("the XMeye path carries channel and sub-stream",
          "channel=3&stream=1.sdp" in url, True)
    check("and the login, escaped", "password=p%40ss%231" in url, True)
    masked = tc.mask(url)
    check("the mask hides the password in the path too",
          "p%40ss" in masked or "p@ss" in masked, False)
    check("and still shows which recorder and channel",
          "192.168.67.59" in masked and "channel=3" in masked, True)
    hik = tc.mask(tc.build_url("192.168.67.70", 1, "admin", "p@ss", True))
    check("the other makes are masked as before",
          hik, "rtsp://***@192.168.67.70:554/Streaming/Channels/101")

    # The newer XMeye firmware: fields joined by _, and the password sent as
    # the recorder's scramble of it rather than as typed.
    check("the scramble of the empty password is the one in the manuals",
          tc.sofia_hash(""), "tlJwpbo6")
    new = tc.build_url("192.168.67.59", 2, "ad_min", "pa_ss", True,
                       "xmeye-hash")
    check("the newer path carries the scramble, not the password",
          "password=%s_channel=2_stream=0.sdp" % tc.sofia_hash("pa_ss")
          in new, True)
    masked = tc.mask(new)
    check("and the mask hides both, underscores and all",
          "ad_min" in masked.split("@", 1)[1]
          or tc.sofia_hash("pa_ss") in masked, False)
    check("asking for xmeye tries both firmwares",
          tc.FAMILIES["xmeye"], ["xmeye", "xmeye-hash"])
    moved = tc.build_url("192.168.67.59:5540", 1, "a", "b", False, "xmeye")
    check("a recorder whose RTSP was moved keeps its port",
          "@192.168.67.59:5540/" in moved, True)


def check_dead_recorder(check, room):
    # 3 Dec: xvr3 off the network cost every one of its cameras an 8 s open,
    # every pass. The first that will not open asks the port once; a port
    # that does not answer sets the recorder aside, asked again after 1, 2,
    # then 5 minutes. No network here: grab and the port check are stubs.
    import os as _os
    import socket as _socket
    import tempfile as _tf
    import time
    import types as _types
    rl = room_loop
    told, real_note = [], rl.note_ask           # never the laptop's own file
    rl.note_ask = lambda *a, **k: told.append(a)
    real_grab, real_port, real_private = rl.grab, rl.port_open, rl.is_private
    real_url = rl.build_url
    rl.is_private = lambda w, now=None: False
    rl._health.clear()
    del rl._news[:]
    grabbed, probed = [], []
    alive = {"d": False}
    try:
        import numpy as _np
        pic = _np.zeros((360, 640, 3), _np.uint8)
        rl.grab = lambda url, **k: (grabbed.append(url) or
                                    ((None, "no stream") if url.startswith("d")
                                     else (pic, "ok")))
        rl.build_url = lambda host, ch, u, p, main=False, brand="h": \
            "%s/%d" % (host, ch)
        rl.port_open = lambda host, timeout=None: (probed.append(host) or
                                                   alive.get(host, True))
        recs = {"dead": {"host": "d", "user": "u", "password": "p"},
                "live": {"host": "l", "user": "u", "password": "p"}}
        rl.set_gates(recs, 2)
        rooms = [room(name="D%d" % n, recorder="dead", channels=[n])
                 for n in range(6)] + \
                [room(name="L%d" % n, recorder="live", channels=[n])
                 for n in range(6)]
        got = [rl.fetch(r, recs, 1.0) for r in rooms]
        check("a recorder off the network is opened once, not per camera",
              sum(1 for u in grabbed if u.startswith("d")), 1)
        check("and its port is asked once",
              probed.count("d"), 1)
        check("its rooms come back with nothing, so 'unknown'",
              [list(g.values()) for g in got[:6]], [[None]] * 6)
        check("the other recorder's rooms are all read",
              sum(1 for g in got[6:] if list(g.values())[0] is not None), 6)
        check("it is set aside", rl.recorder_is_down("dead"), True)
        check("and said once, with no login",
              sum(1 for s in rl._news if "off the network" in s), 1)
        t = rl._health["dead"]["since"]
        check("not asked again before a minute",
              rl.recorder_down("dead", recs["dead"], now=t + 59), True)
        check("(no probe yet)", probed.count("d"), 1)
        check("asked again at a minute, still off",
              rl.recorder_down("dead", recs["dead"], now=t + 61), True)
        check("(one probe)", probed.count("d"), 2)
        check("then not for two more minutes",
              rl._health["dead"]["next"] - (t + 61), 120)
        alive["d"] = True
        check("back on the network, it is read again",
              rl.recorder_down("dead", recs["dead"], now=t + 182), False)
        check("and said so", any("answers again" in s for s in rl._news), True)
        # a port that answers but a camera that will not open: no setting
        # aside, no retry -- exactly as before
        del grabbed[:]
        rl._health.clear()
        recs["dead"]["host"] = "dz"
        alive["dz"] = True
        rl.fetch(room(name="Z", recorder="dead", channels=[1, 2]), recs, 1.0)
        check("a camera off on a recorder that answers is not set aside",
              rl.recorder_is_down("dead"), False)
        check("and each camera is opened exactly once",
              len(grabbed), 2)
        # 24 Dec: a recorder that answers "500" to a camera that is well is
        # asked once more; never where the login or the camera may be at fault
        real_wait, rl.ASK_AGAIN_AFTER = rl.ASK_AGAIN_AFTER, 0.0
        known = (dict(rl._pictured), dict(rl._camera_well))
        busy, asked = {"left": 0}, []

        def moody(url, **k):
            asked.append(url)
            if busy["left"] > 0:
                busy["left"] -= 1
                return None, "no stream"
            return pic, "ok"
        steady, rl.grab = rl.grab, moody
        recs["moody"] = {"host": "m", "user": "u", "password": "p"}
        rl.set_gates({"moody": recs["moody"]}, 2)
        m1 = room(name="M", recorder="moody", channels=[1])
        look = lambda: list(rl.fetch(m1, recs, 1.0).values())[0] is not None
        busy["left"] = 1
        check("a camera never seen yet is not asked twice",
              (look(), len(asked)), (False, 1))
        check("the next pass reads it", look(), True)
        del asked[:], told[:]
        busy["left"] = 1
        check("a well camera refused once is asked again, and read",
              (look(), len(asked)), (True, 2))
        check("both asks are written down, with what was said",
              [(a[1], a[3], a[4]) for a in told],
              [(1, "no stream", True), (2, "picture", False)])
        del asked[:], told[:]
        check("a camera that is read at once leaves no line",
              (look(), told), (True, []))
        del asked[:]
        busy["left"] = 9
        check("and never a third time", (look(), len(asked)), (False, 2))
        with _tf.TemporaryDirectory() as tmp:
            real_note(("moody", 1), 2, 0.24, "no, stream", False, folder=tmp)
            name = _os.listdir(tmp)[0]
            row = open(_os.path.join(tmp, name)).read().splitlines()[1]
        check("a line of it: numbers and the recorder's own name",
              row.split(",")[1:], ["moody", "1", "2", "0.2", "no  stream", "0"])
        del asked[:]
        busy["left"] = 1
        rl._pictured["moody"] = time.time() - 700
        check("a recorder with no picture for ten minutes: the login may be"
              " refused, so once only", (look(), len(asked)), (False, 1))
        rl._pictured["moody"] = time.time()
        check("silence for eight seconds is not an answer",
              rl.may_ask_again(("moody", 1), 8.0), False)
        check("an answer at once is", rl.may_ask_again(("moody", 1), 0.2), True)
        rl._camera_well[("moody", 1)] = time.time() - 3700
        check("a camera dark for an hour is not asked twice",
              rl.may_ask_again(("moody", 1), 0.2), False)
        rl.ASK_AGAIN_AFTER, rl.grab = real_wait, steady
        for d, was in zip((rl._pictured, rl._camera_well), known):
            d.clear()
            d.update(was)
        # the pulse path: one camera through fetch, nothing opened
        rl._health["dead"] = {"since": 1.0, "next": 1e18, "step": 0,
                              "probed": 1.0}
        del grabbed[:]
        one = _types.SimpleNamespace(name="x", cameras=[("dead", 1)],
                                     private=None, stream=None)
        check("a pulse look at a set-aside recorder opens nothing",
              (rl.fetch(one, recs, 1.0), grabbed), ({("dead", 1): None}, []))
        # the real port check sends nothing and gives up quickly
        srv = _socket.socket()
        srv.bind(("127.0.0.1", 0))
        srv.listen(1)
        port = srv.getsockname()[1]
        check("an open port answers", real_port("127.0.0.1:%d" % port), True)
        conn, _ = srv.accept()
        conn.settimeout(1.0)
        check("and is sent nothing (no login)", conn.recv(16), b"")
        conn.close()
        srv.close()
        began = time.time()
        check("a closed port does not", real_port("127.0.0.1:%d" % port), False)
        check("and says so within the probe's second",
              time.time() - began < 1.5, True)
    finally:
        rl.note_ask = real_note
        rl.grab, rl.port_open, rl.is_private = real_grab, real_port, real_private
        rl.build_url = real_url
        rl._health.clear()
        del rl._news[:]


def check_recorder_moves(check):
    """5 Dec: DHCP moved dvr2 onto xvr3's old address; the loop opened it
    with xvr3's password until dvr2 locked. A recorder with `mac:` is now
    found by its network card -- and never logged in to on another card."""
    import json as _json
    import os
    import tempfile as _tf
    import types as _types
    import recorder_find as rf
    rl = room_loop
    arp_text = ("Interface: 192.168.67.150 --- 0x5\n"
                "  Internet Address      Physical Address      Type\n"
                "  192.168.67.23         fc-b6-9d-72-8f-48     dynamic\n"
                "  192.168.67.86         fc-b6-9d-72-8e-08     dynamic\n"
                "  192.168.67.255        ff-ff-ff-ff-ff-ff     static\n"
                "  224.0.0.22            01-00-5e-00-00-16     static\n")
    check("ARP: Windows' table read, broadcast and multicast left out",
          rf.parse_arp(arp_text), {"192.168.67.23": "fcb69d728f48",
                                   "192.168.67.86": "fcb69d728e08"})
    check("ARP: the Linux form too",
          rf.parse_arp("? (10.0.0.5) at aa:bb:cc:dd:ee:0f [ether] on eth0"),
          {"10.0.0.5": "aabbccddee0f"})
    check("a MAC however it is written", (rf.norm_mac("FC:B6:9D:72:8F:48"),
          rf.norm_mac("fc-b6-9d-72-8f-48"), rf.norm_mac("12:34")),
          ("fcb69d728f48", "fcb69d728f48", ""))

    table = {"192.168.67.23": "fcb69d728f48", "192.168.67.86": "fcb69d728e08"}
    swept, touched = [], []

    def read(fresh=False):
        return dict(table)

    def touch(ip, port=554, timeout=None):
        touched.append(ip)
        return True

    def sweep(ip, touch=None):
        swept.append(ip)
        return 0

    rf._swept.clear()
    xvr3 = {"host": "192.168.67.23", "mac": "fc:b6:9d:72:8e:08"}
    check("xvr3 at its old address, now dvr2's card: moved to where its own is",
          rf.locate("xvr3", xvr3, True, read=read, touch=touch, sweep=sweep),
          ("moved", "192.168.67.86"))
    dvr2 = {"host": "192.168.67.74", "mac": "fc:b6:9d:72:8f:48"}
    check("dvr2 gone from .74: found at .23",
          rf.locate("dvr2", dvr2, False, read=read, touch=touch, sweep=sweep),
          ("moved", "192.168.67.23"))
    check("a port with a host part keeps it", rf.locate(
        "x", {"host": "192.168.67.74:8554", "mac": "fcb69d728f48"}, False,
        read=read, touch=touch, sweep=sweep), ("moved", "192.168.67.23:8554"))
    check("the right card where rooms.yaml says: ok", rf.locate(
        "dvr2", {"host": "192.168.67.23", "mac": "fcb69d728f48"}, True,
        read=read, touch=touch, sweep=sweep), ("ok", None))
    check("no sweep was needed for any of that", swept, [])
    lost = {"host": "192.168.67.23", "mac": "aa:aa:aa:aa:aa:aa"}
    check("another card answers and its own is nowhere: other (no login)",
          rf.locate("lost", lost, True, read=read, touch=touch, sweep=sweep),
          ("other", None))
    check("looked for once on the whole network first", len(swept), 1)
    rf.locate("lost", lost, True, read=read, touch=touch, sweep=sweep)
    check("and not swept again within five minutes", len(swept), 1)
    check("nothing at the address and its card nowhere: missing", rf.locate(
        "lost", {"host": "192.168.67.99", "mac": "aaaaaaaaaaaa"}, False,
        read=read, touch=touch, sweep=sweep), ("missing", None))
    check("the port answers but the ARP table cannot tell: as before",
          rf.locate("r", {"host": "10.1.1.1", "mac": "aaaaaaaaaaaa"}, True,
                    read=read, touch=touch, sweep=sweep), ("unknown", None))
    check("no mac: in rooms.yaml: as before", rf.locate(
        "r", {"host": "192.168.67.23"}, True, read=read), ("unknown", None))
    check("odd_card: another card at the address, from the cached table",
          (rf.odd_card(xvr3 | {"host": "192.168.67.23"}, read),
           rf.odd_card({"host": "192.168.67.86", "mac": "fcb69d728e08"}, read),
           rf.odd_card({"host": "192.168.67.86"}, read)), (True, False, False))

    # through the loop: the port check says "open", but it is not this card
    real_port, real_find = rl.port_open, rl.recorder_find
    real_save = rf.save_host
    rl._health.clear()
    del rl._news[:]
    saved = []
    try:
        rl.port_open = lambda host, timeout=None: True
        rf.save_host = lambda name, rec, path=None: saved.append(
            (name, rec["host"]))
        rec = {"host": "192.168.67.23", "mac": "aaaaaaaaaaaa"}
        verdicts = {"v": ("other", None)}
        check("a port that answers on another card: set aside, no login",
              rl._answers("x", rec, find=lambda n, r, up: verdicts["v"]),
              False)
        check("said once, naming rule 4",
              sum(1 for s in rl._news if "rule 4" in s), 1)
        rl._answers("x", rec, find=lambda n, r, up: verdicts["v"])
        check("not said again while nothing changes",
              sum(1 for s in rl._news if "rule 4" in s), 1)
        verdicts["v"] = ("moved", "192.168.67.86")
        check("found elsewhere: read there",
              (rl._answers("x", rec, find=lambda n, r, up: verdicts["v"]),
               rec["host"]), (True, "192.168.67.86"))
        check("kept for the next start", saved, [("x", "192.168.67.86")])
        check("and said", any("has moved" in s for s in rl._news), True)
        check("a broken check behaves as before", rl._answers(
            "x", rec, find=lambda n, r, up: 1 / 0), True)
        # note_open_failed: port open but another card -> set aside
        rl.recorder_find = _types.SimpleNamespace(
            locate=lambda n, r, up: ("other", None), save_host=rf.save_host,
            odd_card=lambda r, read=None: True)
        rec2 = {"host": "192.168.67.23", "mac": "aaaaaaaaaaaa"}
        rl.set_gates({"y": rec2}, 1)
        rl.note_open_failed("y", rec2, now=1000.0)
        check("a camera that will not open on a swapped address: set aside",
              rl.recorder_is_down("y"), True)
        rl._health.clear()
        rl.verify_cards({"y": rec2}, ["y"])
        check("the pass's ARP look sets a swapped recorder aside before any"
              " camera is opened", rl.recorder_is_down("y"), True)
        rl._health.clear()
        rl.verify_cards({"z": {"host": "h"}}, ["z"])
        check("a recorder with no mac: is never looked at", rl._health, {})
    finally:
        rl.port_open, rl.recorder_find = real_port, real_find
        rf.save_host = real_save
        rl._health.clear()
        del rl._news[:]

    # recorder_hosts.json: the next start uses where the card was found
    tmp = _tf.mkdtemp()
    try:
        p = os.path.join(tmp, "recorder_hosts.json")
        rf.save_host("dvr2", {"host": "192.168.67.23",
                              "mac": "FC:B6:9D:72:8F:48"}, p)
        recs = {"dvr2": {"host": "192.168.67.74", "mac": "fc:b6:9d:72:8f:48"},
                "nvr1": {"host": "192.168.67.80"}}
        said = rf.apply_saved(recs, p)
        check("a saved address is used for the same card",
              (recs["dvr2"]["host"], recs["dvr2"]["yaml_host"], len(said)),
              ("192.168.67.23", "192.168.67.74", 1))
        recs2 = {"dvr2": {"host": "192.168.67.74", "mac": "aa:aa:aa:aa:aa:aa"}}
        rf.apply_saved(recs2, p)
        check("never for a different card", recs2["dvr2"]["host"],
              "192.168.67.74")
        check("the file holds no login", sorted(_json.load(open(p))["dvr2"]),
              ["host", "mac", "since"])
    finally:
        import shutil as _sh
        _sh.rmtree(tmp)
    check("recorder_hosts.json stays on this machine",
          "recorder_hosts.json" in open(".gitignore").read(), True)
    import yaml as _yaml
    cfg = _yaml.safe_load(open("rooms.yaml"))
    macs = [r.get("mac") for r in cfg["recorders"].values() if r.get("mac")]
    check("every mac: in rooms.yaml is a whole MAC, read as text",
          all(isinstance(m, str) and rf.norm_mac(m) for m in macs) and
          len(macs) >= 2, True)
    check("no two recorders share a card",
          len({rf.norm_mac(m) for m in macs}), len(macs))

    # a recorder silent 15 min is mailed about once, and once when back
    rl._tried.clear()
    rl._pictured.clear()
    tmpw = _tf.mkdtemp()
    try:
        wpath = os.path.join(tmpw, "recorder_watch.json")
        w = rl.RecorderWatch(wpath)
        t0 = 1_000_000.0
        rl.note_camera("dvr2", False, now=t0)
        rl.note_camera("nvr1", True, now=t0)
        check("silent 14 min: not yet", w.step(["dvr2", "nvr1"], t0 + 840),
              ({}, {}))
        rl.note_camera("nvr1", True, now=t0 + 880)
        gone, back = w.step(["dvr2", "nvr1"], t0 + 900)
        check("silent 15 min: said, with since when", (gone, back),
              ({"dvr2": t0}, {}))
        rl.note_camera("nvr1", True, now=t0 + 1990)
        check("not said again", w.step(["dvr2", "nvr1"], t0 + 2000), ({}, {}))
        w2 = rl.RecorderWatch(wpath)
        check("a restart remembers it was said", w2.told, {"dvr2": t0})
        check("and does not call it back before a picture",
              w2.step(["dvr2"], t0 + 2100), ({}, {}))
        rl.note_camera("dvr2", True, now=t0 + 2400)
        check("a picture again: back, with minutes off",
              w2.step(["dvr2"], t0 + 2460), ({}, {"dvr2": 41}))
        recs = {"dvr2": {"host": "192.168.67.23", "campus": "140-H"}}
        subj, body = rl.compose_recorders({"dvr2": t0}, {}, recs,
                                          {"dvr2": 16}, t0 + 900)
        check("the mail names the recorder, its cameras and why",
              (subj, "16 cameras" in body, "140-H" in body,
               "answers, but no camera opens" in body),
              ("Cameras not answering: dvr2", True, True, True))
        check("nothing to say: no mail",
              rl.compose_recorders({}, {}, recs, {}, t0), None)
        check("back: its own mail", rl.compose_recorders(
            {}, {"dvr2": 41}, recs, {}, t0)[0], "Cameras back: dvr2")
        check("no password or login in it", "pass" in body.lower(), False)
    finally:
        import shutil as _sh2
        _sh2.rmtree(tmpw)
        rl._tried.clear()
        rl._pictured.clear()
    src = open("room_loop.py", encoding="utf-8").read()
    check("the loop mails a silent recorder with the --alerts mail",
          "watch.step(used)" in src and "compose_recorders(" in src, True)
    check("every camera asked for is noted, read or not",
          src.count("note_camera(name, ") >= 2, True)
    check("recorder_watch.json stays on this machine",
          "recorder_watch.json" in open(".gitignore").read(), True)


def check_stays_up():
    """The loop must survive the night, not just start it.

    Three ways it used to stop without crashing -- each of which loses the
    hours this system exists to measure, and none of which announces itself:
    a cycle throwing, a click in the console window, and the machine going to
    sleep. The first is structure, so it is read out of the source; the other
    two only do anything on Windows, so what is checked here is that they are
    safe to call anywhere and never become the reason the loop will not start.
    """
    source = open("room_loop.py", encoding="utf-8").read()

    check("a failing cycle is caught rather than ending the loop",
          "except Exception as e:" in source and "RETRY_CEILING" in source,
          True)
    check("and a hand on Ctrl+C still stops it",
          "except KeyboardInterrupt:\n            raise" in source, True)
    check("the retry backs off rather than hammering the recorders",
          "wait = min(wait * 2, RETRY_CEILING)" in source, True)
    check("and one good cycle clears the count",
          "trouble, wait = 0, RETRY_SECONDS" in source, True)

    check("turning off click-to-select is safe to call anywhere",
          room_loop.no_quick_edit() in (True, False), True)
    check("so is asking the machine to stay awake",
          room_loop.stay_awake() in (True, False), True)
    check("and handing the sleep timer back",
          room_loop.stay_awake(False) in (True, False), True)
    check("the sleep timer is handed back on the way out",
          "stay_awake(False)" in source.split('__main__')[-1], True)

    # Two functions called sweep() -- the camera pass and the retention
    # delete -- and Python keeps the last one. The retention call therefore
    # reached the camera pass with none of its arguments and raised a
    # TypeError on the first cycle of every run. That was what had been
    # stopping the loop. Names are checked, not behaviour, because the
    # behaviour was perfectly fine in isolation; it was the collision that
    # did it, and a collision is invisible to any test of either half.
    names = [line.split("(")[0][4:] for line in source.splitlines()
             if line.startswith("def ")]
    check("no two top-level functions share a name",
          len(names), len(set(names)))
    check("the retention delete still exists under its own name",
          callable(getattr(room_loop, "prune_old_rows", None)), True)

    # muffled() swaps file descriptor 2 for the whole process. fetch() runs
    # in eight threads, so calling it there raced stderr into /dev/null for
    # good and took the interpreter's own shutdown with it.
    fetch_src = source.split("def fetch(")[1].split("\ndef ")[0]
    # The call, not the word: fetch() carries a comment saying why muffled()
    # must not be used there, and a check that cannot tell the two apart
    # would go green the moment somebody deleted the comment.
    check("the grab does not muffle from inside a worker thread",
          "with muffled():" in fetch_src, False)
    sweep_src = source.split("\ndef sweep(")[1].split("\ndef ")[0]
    check("the camera pass muffles once, around the whole grab",
          "with muffled():" in sweep_src, True)
    check("and failures are printed after the descriptor is back",
          sweep_src.index("with muffled():")
          < sweep_src.index("could not be read"), True)

def check_furniture_at_night(check, room):
    """At night a box that never moves is furniture; anything that moves
    is counted. 14 Nov: empty black chairs in infrared scored 0.35-0.67
    while real people at night scored 0.28-0.57, so no bar could tell
    them apart -- but a chair's pixels do not change between passes, and
    a person's do, even asleep, within every half hour or so."""
    import numpy as np
    rng = np.random.default_rng(1)
    base = rng.integers(40, 200, size=(360, 640, 3)).astype(np.uint8)
    chair = (100, 100, 180, 260, 0.5)
    key = ("dvr2", 3)

    def night(r, frame, minutes, boxes=(chair,), after=True):
        return room_loop.drop_still(r, key, frame, list(boxes), after,
                                    now=at(minutes))

    r = room()
    seen = [len(night(r, base, m)) for m in range(0, 61, 4)]
    check("a chair that never moves is counted for the first 40 minutes",
          seen[:10], [1] * 10)
    check("  and from then on left out as furniture", seen[11:], [0] * 5)
    check("  and the loop says which box it is leaving out",
          room_loop.still_now(r), {key: [[100, 100, 180, 260]]})

    r = room()
    seen = []
    for n, m in enumerate(range(0, 121, 4)):
        frame = base.copy()
        if n % 6 == 5:                       # every 24 minutes he shifts
            frame[120:240, 110:170] = 255 - frame[120:240, 110:170]
        seen.append(len(night(r, frame, m)))
    check("somebody asleep who stirs every 24 minutes is always counted",
          min(seen), 1)

    r = room()
    check("by day nothing is left out, however still",
          [len(night(r, base, m, after=False)) for m in range(0, 81, 4)],
          [1] * 21)
    check("  and nothing is kept about the day", r.still, {})

    r = room()
    for m in range(0, 37, 4):
        night(r, base, m)
    check("a pass missed for longer than the gap starts the clock again",
          len(night(r, base, 37 + room_loop.STILL_GAP + 1)), 1)

    r = room()
    for m in range(0, 37, 4):
        night(r, base, m)
    bright = np.clip(base.astype(np.int16) + 60, 0, 255).astype(np.uint8)
    check("a light switching neither starts nor stops a chair's clock",
          len(night(r, bright, 44)), 0)

    r = room()
    for m in range(0, 37, 4):
        night(r, base, m)
    # A lamp on the far side (half the picture brighter) while somebody
    # sits up in the chair: the box changed far beyond the picture around.
    moved = base.copy()
    moved[:, 320:] = np.clip(base[:, 320:].astype(np.int16) + 60, 0,
                             255).astype(np.uint8)
    moved[100:260, 100:180] = 255 - base[100:260, 100:180]
    check("  but a box that moved beyond the light's change is counted",
          len(night(r, moved, 44)), 1)

    r = room()
    for m in range(0, 45, 4):
        night(r, base, m)
    check("somebody new in a different place is counted at once",
          len(night(r, base, 48, boxes=(chair, (400, 50, 470, 250, 0.8)))),
          1)

    r = room()
    seen = []
    for n, m in enumerate(range(0, 61, 4)):
        boxes = () if n in (3, 7) else (chair,)  # missed in two passes
        seen.append(len(night(r, base, m, boxes=boxes)))
    check("a chair the detector misses now and then keeps its clock",
          seen[11:], [0] * 5)

    r = room()
    noisy = base.copy()
    noise = np.random.default_rng(2).integers(-14, 15, size=base.shape)
    noisy = np.clip(base.astype(np.int16) + noise, 0, 255).astype(np.uint8)
    brighter = np.clip(base.astype(np.int16) + 10, 0, 255).astype(np.uint8)
    frames = [base, noisy, brighter, noisy, base] * 4
    seen = [len(night(r, f, m)) for f, m in zip(frames, range(0, 80, 4))]
    check("infrared noise and the exposure stepping do not keep a chair"
          " counted all night", seen[-5:], [0] * 5)

    r = room()
    for m in range(0, 49, 4):
        night(r, base, m)                   # the chair, set aside by 40
    inner = (120, 150, 160, 240, 0.3)       # the same thing, boxed smaller
    check("furniture boxed smaller inside what is set aside stays aside",
          len(night(r, base, 52, boxes=(inner,))), 0)
    sitting = (80, 60, 220, 300, 0.8)       # somebody in that chair
    moved = base.copy()
    moved[60:300, 80:220] = 255 - base[60:300, 80:220]
    check("  but somebody sitting in that chair is counted",
          len(night(r, moved, 56, boxes=(sitting,))), 1)

    r = room()
    check("a frame that is not a picture is left alone",
          room_loop.drop_still(r, key, "frame", [chair], True, now=at(0)),
          [chair])

    import json
    import os
    import tempfile
    r = room()
    for m in range(0, 49, 4):
        night(r, base, m)
    path = os.path.join(tempfile.mkdtemp(), "still.json")
    room_loop.write_still([r], path=path, now=at(48))
    written = json.load(open(path, encoding="utf-8"))
    check("the furniture is written down for verify_live, numbers only",
          written["rooms"], {"Marketing": {"dvr2:3": [[100, 100, 180, 260]]}})

    # A restart keeps the clocks (15 Nov 05:03: every fix restarted the
    # loop and the night's chairs counted for forty more minutes).
    state = os.path.join(tempfile.mkdtemp(), "still_state.npz")
    check("the clocks are kept for the next run",
          room_loop.save_still_state([r], path=state, now=at(48)), 1)
    again = room()
    check("  and taken back by it",
          room_loop.load_still_state([again], path=state, now=at(50)), 1)
    check("  so a chair set aside before a restart stays aside",
          len(night(again, base, 52)), 0)
    sat = room()
    room_loop.load_still_state([sat], path=state, now=at(50))
    check("  and somebody sitting down in it after the restart is counted",
          len(night(sat, moved, 52, boxes=(sitting,))), 1)
    late = room()
    check("clocks older than the gap are not taken back",
          room_loop.load_still_state(
              [late], path=state, now=at(48 + room_loop.STILL_GAP + 1)), 0)
    check("  and that chair is counted again, as before",
          len(night(late, base, 48 + room_loop.STILL_GAP + 2)), 1)
    other = room(name="Creative Room")
    check("a room by another name takes nothing back",
          room_loop.load_still_state([other], path=state, now=at(50)), 0)

    gym = room(name="141 Gym", private_hours=["15:00", "20:00"])
    for m in range(0, 49, 4):
        night(gym, base, m)
    check("a room with private hours is never kept, at any hour",
          room_loop.save_still_state([gym], path=state, now=at(48)), 0)
    check("  and the file goes when nothing is timed",
          os.path.exists(state), False)
    room_loop.save_still_state([r], path=state, now=at(48))
    day = room()
    night(day, base, 0, after=False)
    room_loop.save_still_state([day], path=state, now=at(60))
    check("by day the file of pictures is removed", os.path.exists(state),
          False)
    check("a missing or broken file is no trouble",
          room_loop.load_still_state([room()], path=state + ".x"), 0)


def check_units_count(check, room):
    """How many units run is recorded, with or without the column for it."""
    r = room()
    r.ac_units_on = 2
    before = r.state()
    r.ac_units_on = 6
    check("two towers to six is a change worth writing",
          before != r.state(), True)

    class Cursor:
        def __init__(self, log, fail):
            self.log, self.fail = log, fail

        def executemany(self, sql, rows):
            if self.fail and "ac_units_on" in sql:
                err = Exception("column does not exist")
                err.pgcode = "42703"
                raise err
            self.log.append((sql, list(rows)))

        def close(self):
            pass

    class Conn:
        def __init__(self, log, fail):
            self.c = Cursor(log, fail)

        def cursor(self):
            return self.c

        def commit(self):
            pass

        def rollback(self):
            pass

        def close(self):
            pass

    row = (T0, "dvr2", "Cafe", "occupied", 3, None, "on", 5)
    for fail, want_cols, want_len in ((False, 8, 8), (True, 7, 7)):
        log = []
        room_loop.UNITS_COLUMN["present"] = None
        saved = room_loop.connect
        room_loop.connect = lambda: Conn(log, fail)
        try:
            ok = room_loop.record([row])
        finally:
            room_loop.connect = saved
        sql, rows = log[-1]
        check("%s the column: the write lands" % ("without" if fail
                                                    else "with"), ok, True)
        check("  and carries %d values" % want_len, len(rows[0]), want_len)
        check("  and remembers whether the column is there",
              room_loop.UNITS_COLUMN["present"], not fail)
    room_loop.UNITS_COLUMN["present"] = None


def check_no_picture(check, room):
    """23 Dec: an unplugged camera's recorder answers with its maker's name on
    black. 141-D Squat Wolf Room 2 read "empty" for days by it."""
    import numpy as np
    card = np.full((90, 160, 3), 16, np.uint8)
    card[40:50, 60:100] = 120
    real = np.random.RandomState(1).randint(0, 200, (90, 160, 3), np.uint8)
    kept = []
    was = room_loop.grab, room_loop.widen, room_loop.view_check.keep
    room_loop.view_check.no_picture = NO_PICTURE
    room_loop.view_check.keep = lambda key, frame, **k: kept.append(
        (key, frame is None))
    room_loop.widen = lambda f: f
    try:
        r = room(name="R", recorder="n1", channels=[6])
        recs = {"n1": {"host": "h", "user": "u", "password": "p"}}
        room_loop.grab = lambda url, **kw: (card, "ok")
        got = room_loop.fetch(r, recs, 1.0)
        check("a recorder's card is no picture: the camera is not read",
              got, {("n1", 6): None})
        check("and the night's look at every view is told", kept,
              [(("n1", 6), True)])
        r.observe(people=0, answered=0, now=at(0))
        check("so the room is unknown, never empty", r.status, "unknown")
        room_loop.grab = lambda url, **kw: (real, "ok")
        check("a picture goes through as it came",
              room_loop.fetch(r, recs, 1.0)[("n1", 6)] is real, True)
    finally:
        room_loop.grab, room_loop.widen, room_loop.view_check.keep = was
        room_loop.view_check.no_picture = lambda frame: False


def check_ac_from(check, room):
    """A camera that only reads a room's unit, through the glass (17 Dec)."""
    import os
    import tempfile
    from types import SimpleNamespace as NS
    import numpy as np
    r = room(name="Glass", recorder="n1", channels=[29], ac_from=[1])
    check("ac_from is not one of the room's cameras",
          (r.cameras, r.ac_from), ([("n1", 29)], [("n1", 1)]))
    check("a room without it has none", room().ac_from, [])
    try:
        room(ac_from=["other:1"])
        said = False
    except ValueError:
        said = True
    check("a recorder that is not the room's is refused", said, True)

    real = room_loop.grab
    opened = []
    room_loop.grab = lambda url, max_seconds=0: (
        opened.append(url), (np.zeros((8, 8, 3), np.uint8), None))[1]
    try:
        frames = room_loop.fetch(r, {"n1": {"host": "h", "user": "u",
                                            "password": "p"}}, 1.0)
    finally:
        room_loop.grab = real
    check("both are fetched", sorted(frames), [("n1", 1), ("n1", 29)])

    looked = []
    was = room_loop.detect
    room_loop.detect = lambda wide, model, rm, key, **k: (
        looked.append(key), [(0, 0, 4, 8, .9)] if key == ("n1", 1) else [])[1]
    try:
        people, answered, _, _, _ = room_loop.examine(r, frames, None, 640, .5)
    finally:
        room_loop.detect = was
    check("nobody is looked for through the glass", looked, [("n1", 29)])
    check("its people are not this room's", (people, answered), (0, 1))
    r.observe(people, answered, T0)
    check("and the room is read in full without it", r.status, "empty")

    units = {"Glass": {"recorder": "n1", "channel": 1, "units": [{}]}}
    check("a unit may be calibrated on it",
          room_loop.check_ac_units(units, [r]), 1)
    check("and its frames are kept", room_loop.ac_cameras(r, units),
          [("n1", 1)])

    with tempfile.TemporaryDirectory() as folder:
        path = os.path.join(folder, "rooms.yaml")
        with open(path, "w") as fh:
            fh.write("recorders: {n1: {host: h}}\nrooms:\n"
                     "  - {name: Gym, recorder: n1, channels: [3], ac: hidden,"
                     " private_hours: ['15:00', '20:00']}\n"
                     "  - {name: Next, recorder: n1, channels: [4], ac: hidden,"
                     " ac_from: [3]}\n")
        try:
            room_loop.load_rooms(path)
            said = False
        except ValueError:
            said = True
    check("a private room's camera is never read for another room", said, True)


def main():
    check_ac_from(check, room)
    check_no_picture(check, room)
    # Seeing a person settles it. One camera is enough to prove occupancy.
    r = room()
    r.observe(people=1, answered=1, now=T0)
    check("a person on one of two cameras means occupied", r.status, "occupied")

    # Seeing nobody settles nothing unless every camera looked.
    r = room()
    r.observe(0, 1, T0)
    check("nobody, on one camera of two, is not empty", r.status, "unknown")
    check("  and starts no empty clock", r.empty_since, None)

    r = room()
    r.observe(0, 2, T0)
    check("nobody, on both cameras, is empty", r.status, "empty")
    check("  and starts the clock", r.empty_since, T0)
    r.observe(0, 2, at(44))
    check("44 minutes is not yet 45", r.due_for_check(at(44)), False)
    r.observe(0, 2, at(46))
    check("46 minutes is", r.due_for_check(at(46)), True)

    # A camera dropping out mid-count must stop the clock, not freeze it.
    r = room()
    r.observe(0, 2, T0)
    r.observe(0, 1, at(20))
    check("a camera dropping out clears the clock", r.empty_since, None)
    r.observe(0, 2, at(21))
    check("  and the clock restarts when it returns", r.empty_since, at(21))
    check("  so no alert inherits the earlier minutes",
          r.due_for_check(at(30)), False)

    r = room()
    r.observe(0, 2, T0)
    r.observe(2, 2, at(30))
    check("somebody walking in clears the clock", r.empty_since, None)

    r = room()
    r.observe(0, 2, T0)
    r.observe(0, 0, at(10))
    check("a recorder going away leaves the room unknown", r.status, "unknown")
    check("  with no clock running", r.empty_since, None)

    # The server rooms are cooled on purpose and are empty nearly always.
    r = room(name="UPS Room", channels=[5], alert="never",
             empty_after_minutes=None)
    r.observe(0, 1, T0)
    r.observe(0, 1, at(600))
    check("ten hours empty never makes a server room due",
          r.due_for_check(at(600)), False)

    r = room(name="Cafe Stairs", channels=[1], ac="none",
             empty_after_minutes=None)
    r.observe(0, 1, T0)
    check("a room with no unit is never due", r.due_for_check(at(600)), False)
    check("  but is still counted", r.status, "empty")

    # Operating hours. A room empty for half an hour in the afternoon has
    # somebody in a meeting; the same room empty for half an hour at midnight
    # has nobody coming back, and should not wait the same forty-five minutes.
    afternoon = datetime.datetime(2026, 11, 5, 14, 0, tzinfo=PKT)   # Thursday
    night = datetime.datetime(2026, 11, 5, 23, 30, tzinfo=PKT)
    saturday = datetime.datetime(2026, 11, 7, 14, 0, tzinfo=PKT)
    for label, start in (("a weekday afternoon", afternoon),
                         ("a weekday night", night),
                         ("a Saturday afternoon", saturday)):
        r = room()
        r.observe(0, 2, start)
        r.observe(0, 2, start + datetime.timedelta(minutes=20))
        due = r.due_for_check(start + datetime.timedelta(minutes=20))
        check("20 min empty on %s%s" % (label,
                                        " is due" if due else " is not due"),
              due, label != "a weekday afternoon")

    # The air conditioner. Four states matter, not two: the alert the whole
    # system exists to send is "empty AND still running", and a room that is
    # empty with its unit already off is the outcome we want, not a fault.
    r = room()
    r.observe(0, 2, T0, "off", "1 unit(s) read")
    r.observe(0, 2, at(60), "off", "1 unit(s) read")
    check("empty an hour with the unit off is not due",
          r.due_for_check(at(60)), False)

    r = room()
    r.observe(0, 2, T0, "on", "1 unit(s) read")
    r.observe(0, 2, at(60), "on", "1 unit(s) read")
    check("empty an hour with the unit running is due",
          r.due_for_check(at(60)), True)

    r = room()
    r.observe(0, 2, T0, None, "not calibrated")
    r.observe(0, 2, at(60), None, "not calibrated")
    check("empty an hour with the unit unread is still due",
          r.due_for_check(at(60)), True)

    r = room()
    r.observe(3, 2, T0, "on", "1 unit(s) read")
    check("somebody in the room with the unit on is never due",
          r.due_for_check(at(0)), False)

    # A unit coming on in a room that is already empty has to be written down.
    # If state carried occupancy alone, that moment -- the moment the waste
    # begins -- would look like no change at all and never reach the database.
    r = room()
    r.observe(0, 2, T0, "off", "1 unit(s) read")
    before = r.state()
    r.observe(0, 2, at(5), "on", "1 unit(s) read")
    check("the unit switching on in an empty room is a change",
          r.state() != before, True)

    r = room()
    r.observe(0, 2, T0, "off", "1 unit(s) read")
    before = r.state()
    r.observe(0, 2, at(5), "off", "1 unit(s) read")
    check("nothing changing is not a change", r.state(), before)

    # A calibration pointing at a channel the room does not have would never be
    # read, and a room whose unit is never read looks exactly like a room
    # nobody has calibrated. So it is caught at startup instead.
    from room_loop import check_ac_units
    rooms = [room(name="Admin Room", recorder="dvr2", channels=[9])]
    check("a calibration on a channel the room has is counted",
          check_ac_units({"Admin Room": {"recorder": "dvr2", "channel": 9}},
                         rooms), 1)
    for label, bad in (
            ("a channel the room does not have",
             {"Admin Room": {"recorder": "dvr2", "channel": 11}}),
            ("no channel at all", {"Admin Room": {"recorder": "dvr2"}}),
            ("the wrong recorder",
             {"Admin Room": {"recorder": "nvr4", "channel": 9}})):
        try:
            check_ac_units(bad, rooms)
            check("%s is refused" % label, "accepted", "refused")
        except SystemExit:
            check("%s is refused" % label, "refused", "refused")
    check("a calibrated room not in this run is ignored",
          check_ac_units({"Somewhere Else": {"recorder": "nvr1", "channel": 4}},
                         rooms), 0)

    # Ignore zones. A camera that sees a person in a poster, a mannequin or a
    # reflection reports that room occupied for ever, and the room quietly
    # stops being watched for waste. The cure must not be worse: a real person
    # standing in front of the same poster still has to be counted.
    poster = [100, 100, 200, 300]
    check("a box sitting exactly on the poster is ignored",
          room_loop.ignored((100, 100, 200, 300, 0.4), [poster]), True)
    check("a box well inside it is ignored",
          room_loop.ignored((120, 140, 180, 260, 0.4), [poster]), True)
    check("a person standing in front of it is not",
          room_loop.ignored((90, 60, 210, 420, 0.8), [poster]), False)
    check("somebody elsewhere in the room is not",
          room_loop.ignored((600, 100, 700, 300, 0.9), [poster]), False)
    check("a room with no zones ignores nothing",
          room_loop.ignored((100, 100, 200, 300, 0.4), None), False)
    check("a box with no area is not ignored",
          room_loop.ignored((100, 100, 100, 100, 0.4), [poster]), False)
    check("half in, half out is kept",
          room_loop.ignored((100, 100, 300, 300, 0.4), [poster]), False)
    # 25 Nov: far desks read again, larger (room_loop.detect's zoom).
    import numpy as _np
    import types as _types
    tiles = room_loop.zoom_tiles([150, 120, 1500, 600], 1920, 1080, 640)
    check("a wide zoom region is cut into tiles the detector reads larger",
          (len(tiles), all(t[2] - t[0] <= 640 and t[3] - t[1] <= 640
                           for t in tiles),
           min(t[0] for t in tiles), max(t[2] for t in tiles)),
          (3, True, 150, 1500))
    calls = []

    def fake_find(img, model, conf=None, imgsz=None, iou=None):
        calls.append(img.shape[:2])
        if img.shape[0] == 1080:                 # the whole frame
            return [(100, 100, 200, 300, 0.9)]
        # in each tile: one person at the same place, one sliver
        return [(40, 40, 120, 200, 0.5), (300, 300, 304, 310, 0.3)]
    frame = _np.zeros((1080, 1920, 3), _np.uint8)
    zroom = _types.SimpleNamespace(zoom={("nvr4", 25): [[600, 380, 1200,
                                                         700]]})
    # this file's OpenCV is a stub whose resize returns nothing: a real one
    # for the zoom, by repeating pixels
    _cv2 = room_loop.cv2
    room_loop.cv2 = _types.SimpleNamespace(
        INTER_CUBIC=2, resize=lambda img, dsize, fx=1, fy=1, interpolation=0:
        _np.repeat(_np.repeat(img, int(fy), 0), int(fx), 1))
    got = room_loop.detect(frame, None, zroom, ("nvr4", 25), conf=0.25,
                           imgsz=1280, find=fake_find)
    room_loop.cv2 = _cv2
    check("zoom: the frame's people, and a far one found larger, mapped "
          "back; a sliver is no person",
          [tuple(b[:4]) for b in got], [(100, 100, 200, 300), (620, 400, 660, 480)])
    check("zoom: not after hours (a far chair in infrared, larger, is a "
          "person too)",
          len(room_loop.detect(frame, None, zroom, ("nvr4", 25), conf=0.25,
                               imgsz=1280, after_hours=True, find=fake_find)),
          1)
    check("a zoomed box that is somebody already found is not counted twice",
          room_loop.merge_boxes([(100, 100, 200, 300, 0.9)],
                                [(110, 120, 190, 290, 0.5),
                                 (400, 100, 450, 200, 0.4)]),
          [(100, 100, 200, 300, 0.9), (400, 100, 450, 200, 0.4)])
    # 21 Dec: one person boxed twice, body and body-with-chair.
    body, chair = (100, 100, 180, 200, 0.6), (98, 100, 182, 290, 0.4)
    check("a body inside its own body-and-chair box is one person, the "
          "surer box", room_loop.one_each([chair, body]), [body])
    check("a box half as big inside another is the same person",
          len(room_loop.one_each([(100, 100, 160, 200, 0.5),
                                  (100, 100, 200, 210, 0.7)])), 1)
    # 23 Dec: of 126 small boxes wholly inside a larger one, looked at one by
    # one, five or six were somebody else
    check("a head in the box of the whole body is the same person",
          len(room_loop.one_each([
              (100, 100, 200, 300, 0.8), (150, 100, 200, 160, 0.5)])), 1)
    check("the top of somebody a little narrower than the box with the chair",
          len(room_loop.one_each([
              (100, 100, 200, 200, 0.66), (100, 100, 183, 148, 0.3)])), 1)
    check("somebody behind, partly outside the nearer one's box, is counted",
          len(room_loop.one_each([
              (100, 100, 200, 300, 0.8), (150, 80, 200, 160, 0.5)])), 2)
    check("two side by side who overlap are two", len(room_loop.one_each([
        (100, 100, 200, 300, 0.8), (150, 100, 250, 300, 0.7)])), 2)
    check("three round one person leave one", len(room_loop.one_each([
        (100, 100, 200, 300, 0.8), (100, 100, 200, 260, 0.7),
        (102, 100, 198, 220, 0.5)])), 1)
    check("detect counts a person once",
          len(room_loop.detect(frame, None, _types.SimpleNamespace(zoom={}),
                               ("x", 1), find=lambda *a, **k: [chair, body])),
          1)
    import yaml as _yaml
    _b = next(r for r in _yaml.safe_load(open("rooms.yaml", encoding="utf-8"))
              ["rooms"] if r["name"] == "Basement")
    check("the Basement's far rows are zoomed on ch 23 and 25",
          sorted((_b.get("zoom") or {}).keys()), [23, 25])
    # 24 Nov, HR Room: a seat inside a zone that is the room's own.
    check("a box ending at a keep seat inside the zone is counted",
          room_loop.ignored((120, 140, 180, 260, 0.4), [poster], [[150, 255]]),
          False)
    check("one ending elsewhere in the zone is still left out",
          room_loop.ignored((120, 140, 180, 200, 0.4), [poster], [[150, 300]]),
          True)
    import yaml
    hr = yaml.safe_load(open("rooms.yaml", encoding="utf-8"))
    hr = next(r for r in hr["rooms"] if r["name"] == "HR Room")
    # The keep seat tried there (dvr2.2-2) was the next room's desk.
    check("HR Room counts nobody beyond the glass: zones, no keep seat",
          (hr.get("keep"), len(hr["ignore"][2]) >= 5), (None, True))

    # And the same rule where it actually runs.
    seen = []

    def fake_boxes(frame, model, conf=None, imgsz=None, iou=None):
        seen.append(conf)
        return [(100, 100, 200, 300, 0.4),      # the poster
                (600, 100, 700, 300, 0.9)]      # a real person

    real = room_loop.people_boxes
    room_loop.people_boxes = fake_boxes
    try:
        r = room(channels=[10], ignore={10: [poster]})
        people, answered, _, _, _ = room_loop.examine(
            r, {("dvr2", 10): "frame"}, model=None, imgsz=1280, iou=0.7)
        check("the poster is not counted, the person is", people, 1)
        check("and the camera still counts as having answered", answered, 1)

        plain = room(channels=[10])
        people, _, _, _, _ = room_loop.examine(
            plain, {("dvr2", 10): "frame"}, model=None, imgsz=1280, iou=0.7)
        check("without a zone both are counted", people, 2)

        # A room's own confidence has to reach the detector, or setting it
        # does nothing at all and the room goes on miscounting.
        seen[:] = []
        strict = room(channels=[10], conf=0.55)
        room_loop.examine(strict, {("dvr2", 10): "frame"}, model=None,
                          imgsz=1280, iou=0.7)
        check("a room's own confidence reaches the detector", seen, [0.55])

        seen[:] = []
        room_loop.examine(plain, {("dvr2", 10): "frame"}, model=None,
                          imgsz=1280, iou=0.7)
        check("and a room without one leaves it alone", seen, [None])

        # Creative Room: strict at night, when its chairs score like people;
        # the normal bar by day, when its people score like chairs.
        nightly = room(channels=[10], conf_after_hours=0.40)
        seen[:] = []
        room_loop.examine(nightly, {("dvr2", 10): "frame"}, model=None,
                          imgsz=1280, iou=0.7, after_hours=True)
        room_loop.examine(nightly, {("dvr2", 10): "frame"}, model=None,
                          imgsz=1280, iou=0.7, after_hours=False)
        check("a night-only bar applies at night and not by day", seen,
              [0.40, None])

        # 23 Dec: at night a faint box alone in a room is a chair (61 of 70
        # by eye); once somebody is plainly there, the faint ones count too
        dark, both = room(channels=[10]), room(channels=[10, 14])
        look = {"boxes": [(600, 100, 700, 300, 0.41)]}
        room_loop.people_boxes = lambda frame, *a, **k: list(
            look["boxes"] if frame == "frame" else [(0, 0, 50, 90, 0.8)])
        one_cam = {("dvr2", 10): "frame"}

        def night(r, frames=one_cam, after=True):
            return room_loop.examine(r, frames, model=None, imgsz=1280,
                                     iou=0.7, after_hours=after)[:2]

        room_loop._sure_notes.update(day="2000-01-01", at={})
        check("a faint box alone at night: nobody, and the camera answered",
              night(dark), (0, 1))
        check("by day it counts", night(dark, after=False), (1, 1))
        check("another camera of the room is sure: it counts", night(
            both, {("dvr2", 10): "frame", ("dvr2", 14): "sure"}), (1, 2))
        look["boxes"].append((100, 100, 200, 300, 0.5))
        check("one plainly there: both", night(dark), (2, 1))
        look["boxes"].pop()
        check("and the faint one alone, just after", night(dark), (1, 1))
        dark.plain_at -= datetime.timedelta(minutes=31)
        check("half an hour later: nobody", night(dark), (0, 1))
        now = datetime.datetime(2026, 12, 23, 3, 0, tzinfo=PKT)
        with _seat_tmp.TemporaryDirectory() as d:
            with open(d + "/2026-12-23.csv", "w") as fh:
                fh.write("time,room,score\n02:40:00,A,0.8\n02:50:00,A,0.3\n"
                         "02:55:00,B,0.3\n")
            room_loop._sure_notes.update(day=None, at={})
            check("after a restart, from the day's own notes",
                  [room_loop.sure_before(n, now, d) for n in "AB"],
                  [now.replace(hour=2, minute=40), None])
        room_loop._sure_notes.update(day=None, at={})

        # 23 Dec, 10:01: the first pass of the day after a night. Both the
        # night's rule and the day's faint ones kept something on the room
        # under one name, and every room with somebody in it failed
        import people_finder

        class Graphics(people_finder.Finder):
            def __init__(self):
                pass

            def more(self, frame, here, before):
                return []

            def alone(self, frame):
                return []

        look["boxes"] = [(100, 100, 200, 300, 0.8)]
        turn = room(channels=[10])
        check("night, then day after day: somebody plainly there each time", [
            room_loop.examine(turn, one_cam, model=Graphics(), imgsz=1280,
                              iou=0.7, after_hours=a)[:2]
            for a in (True, False, False, True, False)], [(1, 1)] * 5)
        room_loop.people_boxes = fake_boxes

        # A night bar for one camera only: Room 17's chairs are on ch 3,
        # and a person working late on its ch 8 scored 0.37-0.57.
        one = room(channels=[3, 8], conf=0.30, conf_after_hours={3: 0.60})
        seen[:] = []
        room_loop.examine(one, {("dvr2", 3): "frame", ("dvr2", 8): "frame"},
                          model=None, imgsz=1280, iou=0.7, after_hours=True)
        check("a camera's own night bar holds for that camera only",
              sorted(seen), [0.30, 0.60])
        seen[:] = []
        room_loop.examine(one, {("dvr2", 3): "frame", ("dvr2", 8): "frame"},
                          model=None, imgsz=1280, iou=0.7, after_hours=False)
        check("and not by day", seen, [0.30, 0.30])
        two = room(channels=[3], conf_after_hours={"dvr2:3": 0.6})
        check("keyed by recorder too", two.conf_for(True, ("dvr2", 3)), 0.6)
        check("a camera it does not name keeps the normal bar",
              two.conf_for(True, ("dvr2", 4)), None)
        check("the start-up line shows it",
              room_loop.bar_text(one.conf_after_hours), "dvr2:3 0.60")

        # A camera that did not answer must not be counted as having answered
        # with nobody in it -- that is the reading that empties a room nobody
        # looked at.
        people, answered, _, _, _ = room_loop.examine(
            room(channels=[10, 14]),
            {("dvr2", 10): "frame", ("dvr2", 14): None}, model=None,
            imgsz=1280, iou=0.7)
        check("a camera that sent nothing does not answer", answered, 1)

        # A place two recorders can see. Before this it had to be two rooms,
        # and two rooms meant one could call itself empty for forty-five
        # minutes while the other watched somebody sitting in it. That is
        # exactly what nvr1 ch22 and xvr3 ch16 were doing at 140-H: the same
        # lobby, the same person, and only one of them saw him.
        lobby = Room(dict(name="H First Floor Lobby", ac="visible",
                          empty_after_minutes=45,
                          cameras=[{"recorder": "nvr1", "channel": 22},
                                   {"recorder": "xvr3", "channel": 16}]))
        check("both cameras belong to the room", lobby.cameras,
              [("nvr1", 22), ("xvr3", 16)])
        check("and it is filed under the first", lobby.recorder, "nvr1")

        room_loop.people_boxes = lambda f, m, **k: (
            [(600, 100, 700, 300, 0.9)] if f == "has him" else [])
        people, answered, _, _, _ = room_loop.examine(
            lobby, {("nvr1", 22): "has him", ("xvr3", 16): "empty"},
            model=None, imgsz=1280, iou=0.7)
        check("one camera seeing him is enough", people, 1)
        check("and both answered", answered, 2)

        lobby.observe(people, answered, T0)
        check("so the room is occupied, not empty", lobby.status, "occupied")

        # And the other half of the asymmetry still holds across recorders.
        lobby.observe(0, 1, T0)
        check("one of two recorders answering cannot prove it empty",
              lobby.status, "unknown")
        lobby.observe(0, 2, T0)
        check("both answering holds once, because one blank frame is not"
              " proof", lobby.status, "occupied")
        lobby.observe(0, 2, T0)
        check("and a second blank pass with both answering does prove it",
              lobby.status, "empty")

        # An ignore zone on a shared room has to say which recorder.
        split = Room(dict(name="Split", ac="none",
                          cameras=[{"recorder": "nvr1", "channel": 16},
                                   {"recorder": "xvr3", "channel": 16}],
                          ignore={"xvr3:16": [poster]}))
        check("a zone written xvr3:16 lands on xvr3",
              list(split.ignore), [("xvr3", 16)])
    finally:
        room_loop.people_boxes = real

    # Speed, because "live" is a claim and claims get checked. Waiting on
    # ninety-six cameras one at a time is what put the dashboard minutes
    # behind; this is the fix, so it has to be shown to work rather than
    # asserted in a commit message.
    import threading
    import time

    import numpy as np

    stub_frame = np.zeros((10, 10, 3), dtype=np.uint8)
    live = {"now": 0, "most": 0}
    guard = threading.Lock()

    def slow_grab(url, **kw):
        with guard:
            live["now"] += 1
            live["most"] = max(live["most"], live["now"])
        time.sleep(0.2)
        with guard:
            live["now"] -= 1
        return stub_frame, "ok"

    real_grab = room_loop.grab
    room_loop.grab = slow_grab
    try:
        many = [room(name="Room %d" % i, channels=[i]) for i in range(12)]
        recs = {"dvr2": {"host": "x", "user": "u", "password": "p"}}

        started = time.time()
        one = room_loop.sweep(many, recs, None, 1280, 0.7, 5.0, None,
                              workers=1)
        serial = time.time() - started

        started = time.time()
        eight = room_loop.sweep(many, recs, None, 1280, 0.7, 5.0, None,
                                workers=8)
        parallel = time.time() - started

        check("every room is read either way",
              (len(one), len(eight)), (12, 12))
        check("and reads the same", one, eight)
        check("eight at a time beats one at a time by more than half"
              " (%.1fs vs %.1fs)" % (serial, parallel),
              parallel < serial / 2, True)

        # The cap is the careful half. A recorder will only serve so many
        # streams at once, and asking for more is how a machine starts
        # refusing this one altogether -- which already happened once.
        live["most"] = 0
        capped = {"dvr2": dict(recs["dvr2"], gate=threading.Semaphore(2))}
        room_loop.sweep(many, capped, None, 1280, 0.7, 5.0, None, workers=8)
        check("never more than 2 streams open on a capped recorder",
              live["most"] <= 2, True)

        # A camera that throws must not take the other sixty-two with it.
        def angry_grab(url, **kw):
            raise RuntimeError("recorder said no")

        room_loop.grab = angry_grab
        out = room_loop.sweep(many, recs, None, 1280, 0.7, 5.0, None,
                              workers=4)
        check("a recorder refusing still returns every room", len(out), 12)
        check("and each reads as nobody having answered",
              {people for people, answered, _, _ in out.values()}
              | {answered for _, answered, _, _ in out.values()}, {0})

        # 12 Nov: passes of four to seven minutes, each batch's cameras
        # waited on and only then counted. The next batch is now fetched
        # while this one is counted. Three batches, 0.3s of waiting and
        # 0.3s of counting each: one after the other is 1.8s; overlapped,
        # 0.3s of waiting shows and the rest hides behind the counting.
        def steady_grab(url, **kw):
            time.sleep(0.3)
            return stub_frame, "ok"

        real_examine, real_batch = room_loop.examine, room_loop.BATCH

        def slow_examine(room, frames, *a, **k):
            time.sleep(0.075)
            return 0, len(frames), None, None, ""

        room_loop.grab, room_loop.examine = steady_grab, slow_examine
        room_loop.BATCH = 4
        try:
            started = time.time()
            out = room_loop.sweep(many, recs, None, 1280, 0.7, 5.0, None,
                                  workers=8)
            took = time.time() - started
        finally:
            room_loop.examine, room_loop.BATCH = real_examine, real_batch
        check("every room still read with the fetching overlapped",
              len(out), 12)
        check("the next batch is fetched while this one is counted"
              " (%.2fs, one after the other would be 1.8s)" % took,
              took < 1.55, True)
        check("and the pass says where its time went",
              room_loop.PASS_TIMES["counting"] > 0.8
              and room_loop.PASS_TIMES["waiting"] < 0.7, True)
        check("a pass starts with its following budget unspent",
              room_loop.PASS_TIMES["pulse"], 0.0)
        check("following and faces wait once a pass's budget is spent",
              (room_loop.pulse_allowed({"pulse": 30.0}, most=120),
               room_loop.pulse_allowed({"pulse": 121.0}, most=120)),
              (True, False))

        # 23 Dec: a batch ended with its slowest camera, and every room behind
        # it stood still (six of 201 grabs took 18 to 57 s). Now a slow one
        # holds up one worker, and is counted when it comes.
        order, held = [], {"now": 0, "most": 0, "asked": 0}

        def one_slow(url, **kw):
            with guard:
                held["asked"] += 1
                first = held["asked"] == 1
            time.sleep(1.0 if first else 0.05)
            with guard:
                held["now"] += 1
                held["most"] = max(held["most"], held["now"])
            return stub_frame, "ok"

        def noting(room, frames, *a, **k):
            with guard:
                held["now"] -= len(frames)
            order.append(room.name)
            time.sleep(0.03)
            return 0, len(frames), None, None, ""

        room_loop.grab, room_loop.examine = one_slow, noting
        room_loop.BATCH = 3
        try:
            started = time.time()
            out = room_loop.sweep(many, recs, None, 1280, 0.7, 5.0, None,
                                  workers=4)
            took = time.time() - started
        finally:
            room_loop.examine, room_loop.BATCH = real_examine, real_batch
        check("a slow camera is counted last and the rest did not wait for it"
              " (%.2fs)" % took,
              (len(out), order[-1], took < 1.4), (12, many[0].name, True))
        check("and no more than two batches of rooms are held meanwhile",
              held["most"] <= 6, True)

        # 12 Nov: 151s of a 211s pass was waiting. rooms.yaml lists rooms
        # recorder by recorder, so each batch sat on one recorder, two or
        # four streams at a time, while the other workers idled. Taking
        # turns, eight rooms on two recorders capped at two streams each
        # are fetched four at a time, not two.
        live["most"] = 0
        room_loop.grab = slow_grab
        two = {"nvr1": {"host": "a", "user": "u", "password": "p",
                        "gate": threading.Semaphore(2)},
               "dvr2": {"host": "b", "user": "u", "password": "p",
                        "gate": threading.Semaphore(2)}}
        grouped = ([room(name="A%d" % i, recorder="nvr1", channels=[i])
                    for i in range(4)]
                   + [room(name="B%d" % i, recorder="dvr2", channels=[i])
                      for i in range(4)])
        check("rooms take turns between recorders",
              [r.name for r in room_loop.interleaved(grouped)],
              ["A0", "B0", "A1", "B1", "A2", "B2", "A3", "B3"])
        room_loop.BATCH = 4
        try:
            out = room_loop.sweep(grouped, two, None, 1280, 0.7, 5.0, None,
                                  workers=4)
        finally:
            room_loop.BATCH = real_batch
        check("every room read", len(out), 8)
        # 12 Nov: the page said "silent for 3 min" every pass, because the
        # loop only beat at the end of a four-minute pass. The pass now
        # calls back after each batch, and the loop beats from there.
        calls = []
        room_loop.BATCH = 4
        try:
            room_loop.sweep(grouped, two, None, 1280, 0.7, 5.0, None,
                            workers=4, on_batch=lambda: calls.append(1))
        finally:
            room_loop.BATCH = real_batch
        check("the pass calls back after every batch, for the heartbeat",
              len(calls), 2)
        source = open(room_loop.__file__, encoding="utf-8").read()
        check("and the loop passes its heartbeat in",
              "on_batch=pulse" in source, True)
        check("a batch uses both recorders at once (%d streams open)"
              % live["most"], live["most"] >= 3, True)
    finally:
        room_loop.grab = real_grab

    # 12 Nov, Shamroze: the 141 gym is ladies-only 3 to 8 in the afternoon;
    # take no data from there then. The camera is not opened at all.
    gym = room(name="141 Gym", recorder="cd_nvr2", channels=[7],
               private_hours=["15:00", "20:00"])
    pk = lambda h, m=0: datetime.datetime(2026, 11, 12, h, m, tzinfo=PKT)  # noqa: E731
    check("private at 3 in the afternoon", room_loop.is_private(gym.private,
                                                                pk(15)), True)
    check("private at 7:59", room_loop.is_private(gym.private, pk(19, 59)),
          True)
    check("not at 8 in the evening", room_loop.is_private(gym.private,
                                                          pk(20)), False)
    check("not at 2:59", room_loop.is_private(gym.private, pk(14, 59)),
          False)
    check("a window over midnight works too",
          room_loop.is_private(room_loop.parse_private(["22:00", "06:00"]),
                               pk(2)), True)
    check("a room with no private hours never is",
          room_loop.is_private(room().private, pk(16)), False)
    opened = []
    real_grab, real_private = room_loop.grab, room_loop.is_private
    room_loop.grab = lambda url, **k: opened.append(url) or (None, "x")
    try:
        room_loop.is_private = lambda w, now=None: bool(w)
        got = room_loop.fetch(gym, {"cd_nvr2": {"host": "h", "user": "u",
                                                "password": "p"}}, 1.0)
    finally:
        room_loop.grab, room_loop.is_private = real_grab, real_private
    check("in its private hours no stream is opened, nothing comes back",
          (opened, got), ([], {}))
    import os as _os2
    import tempfile as _tf2
    cfg = _os2.path.join(_tf2.mkdtemp(), "rooms.yaml")
    with open(cfg, "w", encoding="utf-8") as fh:
        fh.write("recorders:\n  cd_nvr2: {host: '192.168.67.168'}\n"
                 "rooms:\n  - {name: 141 Gym, recorder: cd_nvr2,"
                 " channels: [7], ac: none,"
                 " private_hours: ['15:00', '20:00']}\n"
                 "  - {name: Lobby, recorder: cd_nvr2, channels: [8],"
                 " ac: none}\n")
    check("the tools that open a channel directly get the gym's camera",
          room_loop.private_cameras(cfg, pk(16)), {("cd_nvr2", 7)})
    check("  by address, for scan_channels",
          room_loop.private_cameras(cfg, pk(16), by_host=True),
          {("192.168.67.168", 7)})
    check("  and nothing outside the hours",
          room_loop.private_cameras(cfg, pk(21)), set())
    for tool in ("scan_channels.py", "doctor.py", "ac_survey.py",
                 "calibrate_room.py", "tune_detect.py"):
        text = open(tool, encoding="utf-8").read()
        check("%s keeps private cameras closed" % tool,
              "private_cameras" in text or "is_private" in text, True)

    # 12 Nov: where people sit, as numbers, for a seat map.
    import os as _os3
    import tempfile as _tf3
    seat_dir = _tf3.mkdtemp()
    at_noon = datetime.datetime(2026, 11, 12, 12, 0, tzinfo=PKT)
    room_loop.note_seats("Marketing", ("dvr2", 3),
                         [(100, 200, 160, 360, 0.81)], (1080, 1920, 3),
                         folder=seat_dir, now=at_noon)
    room_loop.note_seats("Marketing", ("dvr2", 3), [], (1080, 1920, 3),
                         folder=seat_dir, now=at_noon)
    with open(_os3.path.join(seat_dir, "2026-11-12.csv"),
              encoding="utf-8") as fh:
        seat_lines = fh.read().splitlines()
    check("a counted person is noted as numbers: centre, size, score, frame",
          seat_lines[1], '12:00:00,"Marketing",dvr2,3,130,280,60,160,0.81,'
                         '1920,1080')
    check("and nobody seen notes nothing", len(seat_lines), 2)
    check("the seat notes stay off git",
          "seats/" in open(".gitignore", encoding="utf-8").read(), True)

    # 13 Nov: the AC cameras' frames, every ten minutes, for calibrating
    # units from the data -- night ones too.
    import numpy as _np
    keep_dir = _tf3.mkdtemp()
    room_loop._last_ac_keep.clear()
    cafe = room(name="141-C Cafe", recorder="cd_nvr1", channels=[2, 14, 9],
                ac="visible")
    units = {"141-C Cafe": {"recorder": "cd_nvr1", "channel": 14,
                            "units": [{}],
                            "also": [{"channel": 2, "units": [{}]}]}}
    check("a calibrated room keeps the cameras its calibration names",
          room_loop.ac_cameras(cafe, units),
          [("cd_nvr1", 14), ("cd_nvr1", 2)])
    check("a visible unit not calibrated yet keeps all its cameras",
          room_loop.ac_cameras(cafe, {}), cafe.cameras)
    check("a room with no unit in view keeps none",
          room_loop.ac_cameras(room(ac="hidden"), {}), [])
    # 20 Nov: the Basement, one unit of four calibrated, kept ch 25 alone.
    base = room(name="Basement", recorder="nvr4", channels=[21, 23, 24, 25],
                in_view=4)
    one = {"Basement": {"recorder": "nvr4", "channel": 25, "units": [{}]}}
    check("a room part calibrated keeps all its cameras, the calibrated first",
          room_loop.ac_cameras(base, one),
          [("nvr4", 25), ("nvr4", 21), ("nvr4", 23), ("nvr4", 24)])
    check("  until every unit in view is read",
          room_loop.ac_cameras(room(name="Basement", recorder="nvr4",
                                    channels=[21, 23, 24, 25], in_view=1),
                               one), [("nvr4", 25)])
    unread = {"Basement": {"recorder": "nvr4", "channel": 25,
                           "units": [{}, {"unread": True}]}}
    check("  a unit marked unread is not read",
          room_loop.ac_cameras(room(name="Basement", recorder="nvr4",
                                    channels=[21, 23, 24, 25], in_view=2),
                               unread),
          [("nvr4", 25), ("nvr4", 21), ("nvr4", 23), ("nvr4", 24)])
    pic = _np.zeros((576, 704, 3), _np.uint8)
    shots = {("cd_nvr1", 14): pic, ("cd_nvr1", 2): pic, ("cd_nvr1", 9): pic}
    check("a pass keeps one frame per AC camera",
          room_loop.keep_ac_frames(cafe, shots, units, folder=keep_dir,
                                   now=at_noon), 2)
    check("  in <date>/<HHMM>/<room>__<rec>_chNN.jpg",
          sorted(_os3.listdir(_os3.path.join(keep_dir, "2026-11-12", "1200"))),
          ["141_C_Cafe__cd_nvr1_ch02.jpg", "141_C_Cafe__cd_nvr1_ch14.jpg"])
    check("and not again within ten minutes",
          room_loop.keep_ac_frames(
              cafe, shots, units, folder=keep_dir,
              now=at_noon + datetime.timedelta(minutes=5)), 0)
    check("a camera that sent nothing keeps nothing",
          room_loop.keep_ac_frames(
              cafe, {}, units, folder=keep_dir,
              now=at_noon + datetime.timedelta(minutes=30)), 0)
    _os3.makedirs(_os3.path.join(keep_dir, "2026-11-08"))
    check("days older than three go",
          (room_loop.prune_ac_keep(folder=keep_dir,
                                   today=datetime.date(2026, 11, 12)),
           sorted(_os3.listdir(keep_dir))), (1, ["2026-11-12"]))
    check("and they stay off git",
          "frames/" in open(".gitignore", encoding="utf-8").read(), True)

    # cycles.csv gained two columns; a file with the old header is set
    # aside rather than mixed into one table with rows of two shapes.
    import os as _os
    import tempfile as _tf
    folder = _tf.mkdtemp()
    log = _os.path.join(folder, "cycles.csv")
    with open(log, "w", encoding="utf-8") as fh:
        fh.write("time,cycle,seconds,rooms,occupied,empty,unknown\n"
                 "2026-11-12 14:00:00,1,250,105,50,55,0\n")
    when = datetime.datetime(2026, 11, 12, 15, 0, tzinfo=PKT)
    room_loop.log_cycle([room()], when, 1, 120.0, path=log)
    with open(log, encoding="utf-8") as fh:
        lines = fh.read().splitlines()
    check("cycles.csv starts afresh with the new columns",
          lines[0], room_loop.CYCLE_HEADER)
    check("one row, as wide as its header",
          (len(lines), len(lines[1].split(","))),
          (2, len(room_loop.CYCLE_HEADER.split(","))))
    check("the old one is kept beside it",
          _os.path.exists(_os.path.join(folder,
                                        "cycles_before_20261112_1500.csv")),
          True)

    # The evidence catcher. Its whole point is that it stays quiet while
    # people are in the building and only speaks outside working hours, so
    # that is the part worth checking -- a catcher that fired all day would
    # bury the one frame that mattered under a thousand that did not.
    import os
    import tempfile

    import numpy as np

    shot = np.zeros((120, 200, 3), dtype=np.uint8)
    room_loop.people_boxes = lambda f, m, **k: [(10, 10, 60, 100, 0.33)]
    folder = tempfile.mkdtemp()
    try:
        night = datetime.datetime(2026, 11, 5, 23, 30, tzinfo=PKT)
        got = room_loop.keep_evidence(room(channels=[10]),
                                      {("dvr2", 10): shot}, None, 1280, 0.7,
                                      folder, night)
        check("a counted person at night is written down", len(got), 1)
        check("and the file is really there",
              os.path.exists(os.path.join(folder, got[0])), True)
        check("named so the room and the moment are both in it",
              got[0].startswith("Marketing_dvr2_ch10_20261105_2330"), True)

        # A detection the room already knows about is not evidence of
        # anything -- that is the zone doing its job.
        quiet = room(channels=[10], ignore={10: [[5, 5, 70, 110]]})
        check("a filtered detection is not written down",
              room_loop.keep_evidence(quiet, {("dvr2", 10): shot}, None, 1280,
                                      0.7, folder, night), [])

        room_loop.people_boxes = lambda f, m, **k: []
        check("nor is a camera that saw nobody",
              room_loop.keep_evidence(room(channels=[10]),
                                      {("dvr2", 10): shot}, None, 1280, 0.7,
                                      folder, night), [])
    finally:
        room_loop.people_boxes = real

    # The evidence folder only grows unless something takes things out of
    # it, and what it holds are unblurred pictures of the building.
    # Its own folder: the one above already has a frame in it, and counting
    # against a folder somebody else wrote to proves nothing.
    folder = tempfile.mkdtemp()
    old = time.time() - 40 * 86400
    for n in range(6):
        p = os.path.join(folder, "old_%d.jpg" % n)
        open(p, "wb").write(b"x")
        os.utime(p, (old, old))
    for n in range(4):
        open(os.path.join(folder, "new_%d.jpg" % n), "wb").write(b"x")
    gone = room_loop.prune_evidence(folder, keep=100, days=21)
    left = sorted(f for f in os.listdir(folder) if f.endswith(".jpg"))
    check("everything older than three weeks goes", gone, 6)
    check("and nothing recent does", len(left), 4)

    # And a camera gone wrong, writing all night, is capped by count.
    for n in range(30):
        open(os.path.join(folder, "flood_%02d.jpg" % n), "wb").write(b"x")
    room_loop.prune_evidence(folder, keep=12, days=365)
    check("a flood is capped at the count",
          len([f for f in os.listdir(folder) if f.endswith(".jpg")]), 12)
    check("pruning a folder that is not there does not raise",
          room_loop.prune_evidence(os.path.join(folder, "nope")), 0)

    check_xmeye(check)
    check_evidence_keeps_the_night(check)
    check_one_stream_rule(check)
    check_flicker(check, room, T0)
    check_stays_up()
    check_units_count(check, room)
    check_furniture_at_night(check, room)
    check_dead_recorder(check, room)
    check_recorder_moves(check)

    # 18 Nov: the laptop slept on battery mid-pass (19:54 to 10:33) and the
    # pass, finished on waking, wrote last night's Mosque AC as this
    # morning's. A pass that long is thrown away; the slowest real one
    # took 15 minutes.
    import room_loop as rl
    check("a 6-minute pass is kept", rl.stale_pass(381), False)
    check("the slowest real pass (15 min) is kept", rl.stale_pass(888), False)
    check("a pass the machine slept in is thrown away",
          rl.stale_pass(52775), True)

    # The weekly report (18 Nov): started once a week, Monday from nine,
    # and tried again three hours later if it still has not gone.
    import os
    import weekly_report as wr
    saved = (os.environ.get("REPORT_TO"), wr.last_sent, wr.failures)
    os.environ["REPORT_TO"] = "someone"
    wr.last_sent = lambda path=None: None
    wr.failures = lambda week, path=None: 0
    try:
        runs, box, clock = [], [None, 0.0], [1000.0]
        monday = datetime.datetime(2026, 11, 23, 9, 30, tzinfo=PKT)
        go = lambda: runs.append(1)                         # noqa: E731
        check("Monday 9:30: the week's report is started",
              rl.weekly_mail(monday, box, lambda: clock[0], go), "2026-W48")
        check("and not again on the next pass",
              rl.weekly_mail(monday, box, lambda: clock[0], go), None)
        clock[0] += rl.WEEKLY_RETRY + 1
        check("three hours on, still not sent: tried again",
              rl.weekly_mail(monday, box, lambda: clock[0], go), "2026-W48")
        check("Monday before nine: nothing", rl.weekly_mail(
            monday.replace(hour=8), [None, 0.0], lambda: clock[0], go), None)
        check("two starts in all", len(runs), 2)
    finally:
        if saved[0] is None:
            os.environ.pop("REPORT_TO", None)
        else:
            os.environ["REPORT_TO"] = saved[0]
        wr.last_sent, wr.failures = saved[1], saved[2]

    # 3 Dec: the watchdog -- decides only; nothing is restarted here
    import shutil
    import tempfile
    from datetime import datetime as _dtw
    import loop_watchdog as wd
    check("watchdog: a loop passing every few minutes is left alone",
          wd.decide(True, 6, None)[0], "ok")
    check("watchdog: no loop and no pass for 12 min: restart",
          wd.decide(False, 15, None)[0], "restart")
    check("watchdog: a slow loop is left alone, one with no pass for three "
          "quarters of an hour is stuck: restart",
          (wd.decide(True, 41, None)[0], wd.decide(True, 46, None)[0]),
          ("ok", "restart"))
    check("watchdog: not twice in 20 min, and never on a guess",
          (wd.decide(False, 40, 5)[0], wd.decide(None, 99, None)[0],
           wd.decide(False, 3, None)[0]), ("ok", "ok", "ok"))
    check("watchdog: it restarts with the loop's flags, through "
          "restart_loop.bat (every loop stopped first)",
          (wd.FLAGS, "restart_loop.bat" in open("loop_watchdog.py").read()),
          (["--evidence", "--alerts"], True))
    # 22 Dec: found by its command line, without a PowerShell
    py = lambda *a: {"name": "python.exe", "cmdline": ["python"] + list(a)}
    check("watchdog: the loop is seen; its test, another program's file and "
          "nothing at all are not it; a python it may not look at is a doubt",
          (wd.among([py("C:\\x\\room_loop.py", "--alerts")]),
           wd.among([py("test_room_loop.py")]),
           wd.among([{"name": "notepad.exe", "cmdline": ["room_loop.py"]}]),
           wd.among([]), wd.among([{"name": "python.exe", "cmdline": None}]),
           wd.among([{"name": "python.exe", "cmdline": None},
                     py("room_loop.py")])),
          (True, False, False, False, None, True))
    real = (wd.loop_running, wd.stale_minutes, wd._since_restart,
            wd.restart, wd._log, wd.time.sleep)
    did = []
    try:
        seen = [False, True, False, False]
        wd.loop_running = lambda: seen.pop(0)
        wd.stale_minutes = lambda **k: 15
        wd._since_restart = lambda now: None
        wd.restart = lambda: did.append("restart")
        wd._log = lambda text: None
        wd.time.sleep = lambda s: did.append(s)
        wd.main([])
        first = list(did)
        wd.main([])
        check("watchdog: no loop is looked for twice: one that somebody is "
              "just starting is not started again",
              (first, did[1:]), ([wd.AGAIN], [wd.AGAIN, "restart"]))
    finally:
        (wd.loop_running, wd.stale_minutes, wd._since_restart,
         wd.restart, wd._log, wd.time.sleep) = real
    import xml.etree.ElementTree as _ET
    got = _ET.fromstring(wd.task_xml("D&T\\me", "C:\\p\\pythonw.exe", _dtw(
        2026, 12, 22, 20, 5)).split("?>", 1)[1])
    ns = "{http://schemas.microsoft.com/windows/2004/02/mit/task}"
    one = lambda name: next(got.iter(ns + name)).text
    check("watchdog: Windows' task runs every ten minutes, on battery too, at "
          "normal priority, as the user, one at a time",
          [one(n) for n in ("Interval", "StartBoundary", "UserId", "RunLevel",
                            "StopIfGoingOnBatteries", "Priority",
                            "DisallowStartIfOnBatteries",
                            "MultipleInstancesPolicy")],
          ["PT10M", "2026-12-22T20:05:00", "D&T\\me", "LeastPrivilege",
           "false", "5", "false", "IgnoreNew"])
    tmpc = tempfile.mkdtemp()
    try:
        cp = os.path.join(tmpc, "cycles.csv")
        with open(cp, "w") as fh:
            fh.write("time,cycle\n2026-12-03 17:28:03,1\n")
        check("watchdog: the last pass's age from cycles.csv",
              round(wd.stale_minutes(cp, _dtw(2026, 12, 3, 17, 38, 3))),
              10)
        check("watchdog: no file, no age",
              wd.stale_minutes(os.path.join(tmpc, "none.csv")), None)
    finally:
        shutil.rmtree(tmpc)

    # 10 Dec: a `count: sum` room adds its cameras, each its own part
    from types import SimpleNamespace as _NS
    cafe = _NS(count_sum=True, elsewhere={("nvr4", 20): [[0, 0, 1920, 380]]})
    near, far = [100, 500, 200, 900], [1000, 100, 1080, 300]
    check("sum room: a camera counts only its own part (feet)",
          len(room_loop.owned(cafe, ("nvr4", 20), [near, far])), 1)
    check("sum room: a camera with no parts given counts everybody",
          len(room_loop.owned(cafe, ("nvr4", 14), [near, far])), 2)
    plain = _NS(elsewhere={})
    check("a room without elsewhere: owned() leaves every box",
          len(room_loop.owned(plain, ("nvr4", 1), [near])), 1)

    # 21 Dec: a beat of its own while the Presence numbers are worked out,
    # and none from a loop that is stuck
    want = room_loop.beat_wanted
    check("a beat is due a minute after the last",
          [want(1000, 939, 990), want(1000, 960, 990)], [True, False])
    check("no beat from a loop that has not moved for a quarter of an hour",
          want(10000, 0, 10000 - room_loop.STUCK_SECONDS - 1), False)
    kept = room_loop.BEAT_AT[0], room_loop.MOVED_AT[0]
    try:
        room_loop.BEAT_AT[0], room_loop.MOVED_AT[0] = 0.0, 1000.0
        sent = []
        ok = lambda: sent.append(1) or True               # noqa: E731
        got = [room_loop.beat_if_due(lambda: 1000.0, ok),
               room_loop.beat_if_due(lambda: 1030.0, ok),
               room_loop.beat_if_due(lambda: 1061.0, lambda: False),
               room_loop.beat_if_due(lambda: 1062.0, ok)]
        check("one beat a minute whoever asks; a failed one is tried again",
              (got, len(sent)), ([True, False, False, True], 2))
    finally:
        room_loop.BEAT_AT[0], room_loop.MOVED_AT[0] = kept

    # 21 Dec: the gates' faces named by day too, one run at a time
    class _Proc:
        def __init__(self, busy):
            self.busy = busy

        def poll(self):
            return None if self.busy else 0
    st, runs = {"at": 0.0, "proc": None}, []
    go = lambda: runs.append(1) or _Proc(False)            # noqa: E731
    noon = datetime.datetime(2026, 12, 21, 12, 0)
    check("the gates' names start by day",
          room_loop.gate_names_today(noon, st, go, lambda: 9000.0), True)
    check("... not again before their time",
          room_loop.gate_names_today(noon, st, go, lambda: 9060.0), False)
    st["proc"] = _Proc(True)
    check("... nor beside a run still at it",
          room_loop.gate_names_today(noon, st, go, lambda: 99000.0), False)
    st["proc"] = _Proc(False)
    check("... nor at night, when the night's work reads them",
          room_loop.gate_names_today(datetime.datetime(2026, 12, 21, 23, 40), st, go,
                                     lambda: 99000.0), False)
    check("... and then again", (room_loop.gate_names_today(
        noon, st, go, lambda: 99000.0), len(runs)), (True, 2))

    # 22 Dec: a slow step between two passes is written down
    with tempfile.TemporaryDirectory() as tmp_:
        log_ = os.path.join(tmp_, "steps.csv")
        ticks = iter([0.0, 2.0, 10.0, 71.0, 80.0, 99.0])
        tick = lambda: next(ticks)                           # noqa: E731
        got_ = [room_loop.timed("quick", lambda: 1, log_, tick),
                room_loop.timed("every desk", lambda: 2, log_, tick)]
        try:
            room_loop.timed("broken", lambda: 1 / 0, log_, tick)
        except ZeroDivisionError:
            got_.append("raised")
        with open(log_, encoding="utf-8") as fh_:
            lines_ = [x.split(",")[1:] for x in fh_.read().splitlines()]
        check("a step of five seconds or more is written down, a quick one "
              "not, and an error still comes through",
              (got_, lines_), ([1, 2, "raised"],
                               [["step", "seconds"], ["every desk", "61"],
                                ["broken", "19"]]))

    # 22 Dec: last night's lights, judged once in the morning
    st, runs = {"at": 0.0, "proc": None}, []
    morning = datetime.datetime(2026, 12, 22, 7, 20)
    light = lambda t, owed="2026-12-21", s=st: room_loop.lights_morning(  # noqa: E731,E501
        morning, s, go, lambda: t, lambda now: owed)
    check("last night's lights are judged in the morning, half an hour "
          "between tries, and not again once they are",
          (light(9000.0), light(9600.0), light(11000.0),
           light(99000.0, None), len(runs)), (True, False, True, False, 2))
    st["proc"] = _Proc(True)
    check("... nor beside a run still at it", light(199000.0), False)

    # 21 Dec: one count for the loop and for verify_live
    a, b = ("nvr4", 14), ("nvr4", 20)
    check("two cameras on one room: the busiest, never the sum",
          room_loop.head_count(plain, {a: [near, far], b: [near]}), 2)
    check("sum room: each camera's own part added up",
          room_loop.head_count(cafe, {a: [near, far], b: [near, far]}), 3)
    check("sum room: never fewer than its busiest camera",
          room_loop.head_count(cafe, {a: [], b: [far, far, near]}), 3)
    check("nobody on any camera: nobody",
          room_loop.head_count(cafe, {a: [], b: []}), 0)
    next_door = _NS(also_in={a: [[0, 0, 1920, 380]]})
    check("somebody another room counts is not counted here as well",
          room_loop.head_count(next_door, {a: [near, far]}), 1)
    check("... but the room is not empty while they are in sight",
          room_loop.head_count(next_door, {a: [far, far]}), 1)

    # 21 Dec: the parts in rooms.yaml belong to cameras the room has
    import contextlib as _cl
    import io as _io
    with _cl.redirect_stdout(_io.StringIO()):
        _recs, _rooms = room_loop.load_rooms("rooms.yaml", None, None)
    wrong = []
    for r in _rooms:
        for what in ("elsewhere", "also_in", "ignore"):
            for k, zones in (getattr(r, what, None) or {}).items():
                if k not in r.cameras or any(
                        z[2] <= z[0] or z[3] <= z[1] for z in zones):
                    wrong.append((r.name, what, k))
        if r.elsewhere and not r.count_sum:
            wrong.append((r.name, "elsewhere without count: sum"))
        if r.count_sum and not r.elsewhere:
            wrong.append((r.name, "count: sum with no parts"))
    check("rooms.yaml: every part is a real box on the room's own camera",
          wrong, [])

    # 22 Dec: a restart in the middle of a hold does not empty the room
    import tempfile as _tf
    folder = _tf.mkdtemp()
    path = os.path.join(folder, "room_state.json")
    start = datetime.datetime.now(room_loop.PKT)
    mins = lambda m: start + datetime.timedelta(minutes=m)
    fresh = lambda: [room_loop.Room(dict(name=n, recorder="dvr2",
                                         channels=[3], ac="none"))
                     for n in ("Seen", "Missed once", "Empty")]
    rooms = fresh()
    for m, seen in ((-20, (2, 3, 0)), (-14, (2, 3, 0)), (-7, (2, 0, 0))):
        for r, n in zip(rooms, seen):
            r.observe(n, 1, mins(m))
    before = [r.status for r in rooms]
    room_loop.save_state(rooms, path, mins(-7))
    again = fresh()
    room_loop.load_state(again, path, 10)
    for r in again:
        r.observe(0, 1, mins(0))
    check("the first pass after a restart holds a room somebody was in, and "
          "empties one already missed once, from the first miss",
          (before, [r.status for r in again],
           [r.empty_since for r in again]),
          (["occupied", "occupied", "empty"], ["occupied", "empty", "empty"],
           [None, mins(-7), mins(-20)]))
    import json as _json
    with open(path) as fh:
        old = _json.load(fh)
    for v in old["rooms"].values():
        for k in ("blank", "first_blank", "was_occupied"):
            v.pop(k)
    with open(path, "w") as fh:
        _json.dump(old, fh)
    again = fresh()
    room_loop.load_state(again, path, 10)
    check("a state written before that: in use is held, empty is empty",
          [r.was_occupied for r in again], [True, True, False])

    print()
    if FAILURES:
        print("%d FAILURE(S):" % len(FAILURES))
        for line in FAILURES:
            print("  %s" % line)
        return 1
    print("all checks passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
