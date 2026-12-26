"""Watch every room on every recorder, a frame at a time.

The single-room system holds one RTSP stream open and reads it continuously.
That does not survive being multiplied: ninety-six streams would saturate the
recorders, the network and the laptop all at once. So this goes round instead.
Open a channel, take a frame, close it, move on. One pass over every room is
a cycle.

Going round does not mean going round one camera at a time, which is what it
meant at first and what made a pass over ninety-six cameras take minutes.
Almost all of that was waiting: a camera takes seconds to answer and costs
nothing while it does. So the waiting is done several cameras at a time, and
only the counting -- which uses the processor, and which one model can only do
one of at a time -- is done in turn. A cycle is now about as long as its
slowest recorder rather than the sum of every camera on the site, which is the
difference between a dashboard that is live and one that is four minutes
behind.

Each recorder has its own cap on how many of its streams may be open at once.
That half is deliberate: a recorder will only serve so many, and asking for
too many at once is how a machine starts refusing this one altogether.

    python room_loop.py --once                 one pass, then stop
    python room_loop.py --recorder dvr2        just the offices
    python room_loop.py --room "Admin Room"    just one room
    python room_loop.py --workers 4            gentler on the recorders

Credentials come from .env, named by each recorder's user_env and pass_env in
rooms.yaml. --no-db watches and prints without recording anything, so a first
run against a live recorder changes nothing anywhere.
"""
import argparse
import csv
import contextlib
import threading
import json
import os
import socket
import sys
import time
import traceback
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

import let_pass

# Joining a stream part way through means ffmpeg decodes a few frames against a
# reference it never received, and it says so on stderr every single time. Those
# are the frames grab() throws away on purpose, so the complaints are correct
# and useless: over forty-eight cameras they ran to several times the length of
# the report underneath them, and a report nobody scrolls back through is a
# report nobody reads.
#
# Asking OpenCV to quieten ffmpeg did not work. The value for silence is -8, and
# the build here reads this setting as an unsigned number, so a negative one is
# not accepted. 0 is ffmpeg's next quietest level and does get through. It is
# left in because it costs nothing, but it is not what does the work: see
# muffled() below, which closes the door the messages actually come out of.
os.environ.setdefault("OPENCV_FFMPEG_LOGLEVEL", "0")

if __name__ == "__main__":
    # On Windows the decoder only listens to settings it was born with.
    import quiet_start
    quiet_start.relaunch()

import cv2  # noqa: E402  (must follow the env var above)
import psycopg2
import yaml
from dotenv import load_dotenv

from ac_detect import load_units, read_room, read_units  # noqa: F401
from ac_detect import blocks as camera_blocks, read_cameras  # noqa: E402
from ac_detect import all_units  # noqa: E402
import alerts
import empty_hours
import flap_watch
from ac_detect import open_flaps  # noqa: E402
from alerts import Alerter, compose, configured, deliver, why_not_configured
import night_mail
from alerts import compose_closed, log_closed, log_said
from collections import deque  # noqa: E402
from concurrent.futures import (FIRST_COMPLETED,  # noqa: E402
                                ThreadPoolExecutor)
from concurrent.futures import wait as wait_first  # noqa: E402

from privacy_blur import DETECTOR, anonymize, people_boxes
import come_back
from schedule import (WORKING, describe, in_operations, period,  # noqa: F401
                      wait_before_reporting)
from test_camera import build_url, grab, split_host
import view_check

# Progress (23 Nov): the watched employees' desk activity, read from the
# frames this loop already has. Optional: if it cannot load, the loop runs
# exactly as before.
try:
    import progress_track
except Exception:                                           # noqa: BLE001
    let_pass.note()
    progress_track = None
# Following those employees between passes (progress_follow.py, 23 Nov):
# their desk cameras every minute, and the cameras round one who has left
# the desk. Guarded the same way.
try:
    import progress_follow
except Exception:                                           # noqa: BLE001
    let_pass.note()
    progress_follow = None
# Who sits where, by face (seat_faces.py, 24 Nov: HR's approval for the
# campus, staff told): the face of whoever sits at each regular seat of a
# 140-H camera, kept as numbers for that seat. Guarded the same way.
try:
    import seat_faces
except Exception:                                           # noqa: BLE001
    let_pass.note()
    seat_faces = None
# Every desk's sitter, pass by pass (desk_watch.py, 24 Nov): computer,
# phone, talking or away, by the five's rules. Guarded the same way.
try:
    import desk_watch
except Exception:                                           # noqa: BLE001
    let_pass.note()
    desk_watch = None
# The turnstile's faces (entrance_watch.py, 24 Nov): Entry H's main stream
# watched in office hours on a thread of its own. Guarded the same way.
try:
    import entrance_watch
except Exception:                                           # noqa: BLE001
    let_pass.note()
    entrance_watch = None
# Named people seen off their own seat (cctv_faces.py, 24 Nov): the cafe,
# a lobby, a meeting room -- by their faces in our own cameras. Guarded.
try:
    import cctv_faces
except Exception:                                           # noqa: BLE001
    let_pass.note()
    cctv_faces = None
# Faces where people go, at full size (face_sweep.py, 24 Nov): the cafe,
# commons, smoking, parking, prayer and entry cameras the pass reads at
# 640x360, a few at a time from the main stream between batches, for
# cctv_faces. Guarded the same way.
try:
    import face_sweep
except Exception:                                           # noqa: BLE001
    let_pass.note()
    face_sweep = None
# The 3D's own quick look at its cameras (twin_watch.py, 7 Dec): a thread
# that keeps 140-H's 3D a minute or two behind its cameras. Guarded.
try:
    import twin_watch
except Exception:                                           # noqa: BLE001
    let_pass.note()
    twin_watch = None
# The water tank's board (water_tank.py, 9 Dec): a thread that reads its
# /data once a minute when TANK_URL is set. Guarded.
try:
    import water_tank
except Exception:                                           # noqa: BLE001
    let_pass.note()
    water_tank = None
# A recorder found by its network card when DHCP moves it (recorder_find.py,
# 5 Dec): only for recorders with `mac:` in rooms.yaml. Guarded the same way.
try:
    import recorder_find
except Exception:                                           # noqa: BLE001
    let_pass.note()
    recorder_find = None

PKT = timezone(timedelta(hours=5))

# A Dahua recording in 1080N keeps half the horizontal detail and stretches it
# back on playback, so what arrives over RTSP is squashed sideways. A standing
# person in such a frame is a tall thin column, which is not a shape the
# detector was ever shown. Widening it first costs a resize and buys back the
# accuracy. Listed explicitly rather than guessed from the aspect ratio: a
# camera genuinely mounted in portrait would be ruined by the same correction.
# 141-C/D's NVR3 (an HVR, 11 Nov) sends the same 1080N as 960x1088: eight
# rows of padding from the encoder's sixteen-pixel blocks. Squat Wolf's five
# rooms are read from it, so its people were being counted as thin columns.
ANAMORPHIC = {(960, 1080): (1920, 1080), (960, 1088): (1920, 1088)}

STATE_FILE = "room_state.json"
FLAPS = flap_watch.FlapWatch(flap_watch.STATE)
SAID_FILE = "alerts_state.json"         # what has been said (alerts.Alerter)
SNAPSHOT_DIR = "snapshots"
CLOSED = None                # closed_view.Keeper, while the loop runs

# How often to record that the loop is alive. The single-room system beat every
# half hour, which it could afford: it wrote a row every thirty seconds, so a
# gap in those rows already said it had stopped. This one writes only when a
# room changes, and an office at 3am changes nothing for hours, so silence
# proves nothing on its own. The beat is the only thing separating "nothing
# changed" from "nothing was watching", and half an hour of either looking
# identical is too long when the dashboard is meant to show whether the system
# is up. A row is a timestamp, so this costs almost nothing.
#
# It is also what the dashboard's "live" badge counts from. At five minutes
# the badge spent most of its life reporting a system that was working fine
# as having last spoken four minutes ago, which reads as stale however fresh
# the rooms underneath it are. Once a minute matches the cycle, so the badge
# says what is actually true.
# How many passes in a row must see nobody before a room is called empty.
#
# One is not enough. A seated person at the edge of what the detector can
# manage is found in some frames and not others -- measured at Admin Room,
# roughly half -- so a single blank frame flips an occupied room to empty
# and back again on the next pass. Two passes, about five minutes apart in
# practice, against a waste threshold measured in forty-fives.
CONFIRM_EMPTY = 2

HEARTBEAT_SECONDS = 60
RETENTION_DAYS = 90
RETENTION_SECONDS = 24 * 3600

# Same code unified_system uses, so run_system.bat can tell a misconfiguration
# apart from a crash and stop retrying instead of looping on it forever.
EXIT_CONFIG = 78

# How long to wait after a cycle blows up, and the ceiling it backs off to.
# A recorder that has gone away is not helped by being asked every second,
# and a loop that gives up entirely records nothing at all.
RETRY_SECONDS = 15
RETRY_CEILING = 300


def no_quick_edit():
    """Stop a stray click in the console window freezing the loop.

    Windows consoles ship with QuickEdit on. Clicking anywhere in the window
    starts a text selection, and from that moment every write to stdout
    blocks until somebody presses Escape or Enter. The loop has not crashed
    and has not exited; it is simply stopped, silently, and the rooms go
    unrecorded until whoever clicked happens to notice. From the outside
    this is indistinguishable from a hang, which is why it is worth a dozen
    lines to make impossible rather than a paragraph in a document nobody
    reads at the moment it matters.

    Only the console this process owns is touched, and only for as long as
    it runs. Nothing is written to the registry and no other window changes.
    """
    if os.name != "nt":
        return False
    try:
        import ctypes
        kernel = ctypes.windll.kernel32
        handle = kernel.GetStdHandle(-10)            # STD_INPUT_HANDLE
        mode = ctypes.c_uint()
        if not kernel.GetConsoleMode(handle, ctypes.byref(mode)):
            return False                             # not a console at all
        quick_edit, extended = 0x0040, 0x0080
        # The extended flag has to be set for the quick-edit bit to be read.
        wanted = (mode.value & ~quick_edit) | extended
        return bool(kernel.SetConsoleMode(handle, wanted))
    except Exception:                                # noqa: BLE001
        return False


def stay_awake(on=True):
    """Ask Windows not to go to sleep while the loop is running.

    This covers the idle timer, which is what sends an unattended desk
    machine to sleep in the middle of the night -- the hours this system
    exists to measure. It covers nothing else, and the difference matters:
    closing a laptop lid, choosing Sleep from the menu, or a policy that
    suspends on lock will all still stop the machine, and this call will not
    argue. A laptop therefore still needs its lid action set to "do nothing"
    in Power Options; see docs/always_on.md.
    """
    if os.name != "nt":
        return False
    try:
        import ctypes
        continuous, system_required = 0x80000000, 0x00000001
        flags = (continuous | system_required) if on else continuous
        return bool(ctypes.windll.kernel32.SetThreadExecutionState(flags))
    except Exception:                                # noqa: BLE001
        return False

# The two errors here do not cost the same. Counting someone who is not there
# wastes nobody's time: the room reads occupied and no alert goes out, and the
# only loss is a saving not made. Missing someone who is there starts an empty
# clock in a room that is not empty, and three-quarters of an hour later sends
# somebody to switch off an air conditioner over an occupied desk. This system
# has already sent one alert calling an occupied room empty, and that is the
# kind of mistake people remember about a system rather than about an alert.
#
# So where the two trade off, take the more sensitive setting. 640 was chosen
# here to keep a forty-eight camera pass short, which optimised the wrong side
# of that trade: a person at the far end of a room, half behind a desk, is
# perhaps sixty pixels tall once the frame is scaled to 640. The single-room
# system this grew out of ran every detection at 1280 and did not have the
# problem. A pass takes a couple of minutes instead of one, against a question
# measured in forty-five.
# How many cameras may be waited on at once, and how many of those may be on
# the same recorder. Waiting for a frame takes seconds and uses nothing, so
# doing it one camera at a time is what made a pass over ninety-six cameras
# take minutes. The per-recorder cap is the careful half: a recorder will only
# serve so many streams at once, and asking for too many is how a recorder
# starts refusing a machine altogether.
WORKERS = 8
PER_RECORDER = 4
# Rooms are fetched a few ahead rather than all at once: every frame held is
# several megabytes, and holding ninety-six of them buys nothing. Twice this
# many at most; and after this many counted, the heartbeat, the following and
# the 3D's quick look have their turn (sweep).
BATCH = 10
TWIN_TURN = 3.0         # s of the pass the quick look has then, if it waits

# How much of a detection has to sit inside an ignore zone before it counts as
# one of the room's known false people. Not "touches it": a cardboard cutout
# sits inside its zone entirely, while a real person standing in front of that
# cutout is bigger and reaches outside it, and must still be counted.
IGNORE_OVERLAP = 0.8

# Furniture at night (14 Nov, Shamroze: "haan, banao"). In infrared an empty
# black office chair scores 0.35-0.67 as a person, and a real person working
# late or asleep can score as little as 0.28 -- no bar separates them, and a
# chair is a seat, so no zone may cover it. What does separate them is that
# a chair never moves. Measured on the kept frames of the night of 13 Nov,
# 13 minutes apart: chairs, a monitor and a doorway changed 0.0-0.4% of
# their pixels every time; a guard awake in his chair 12-74%; somebody
# asleep on a bean bag as little as 0.1% in one interval, but 19-34% again
# within every 26 minutes. So at night a box whose pixels have not moved
# for STILL_MINUTES is furniture and is not counted. By day nothing changes.
# 23 Dec: of 70 boxes under 0.45 at night, with nobody surer in the room for
# half an hour either side, 9 were people by eye; the rest chairs, a water
# bottle, table legs, a spoilt picture. Eight of those nine scored 0.38-0.93
# within the minute; no thing ever passed 0.26 again (docs/truth.md).
ALONE_SURE = 0.45       # somebody plainly there
ALONE_MINUTES = 30      # and faint ones count this long after
STILL_MINUTES = 40      # still this long, at night: furniture
# 14 Nov 21:10: a chair on 141-D Squat Wolf Room 1's camera changed 1.4%
# of its pixels between two frames a minute apart (infrared noise), and at
# 1% it was never set aside; people moving were 4-74%.
STILL_SHARE = 0.03      # of a box's pixels changed since the last pass: still
STILL_LIGHT = 0.05      # of the whole picture changed: a light switched
STILL_GREY = 12         # grey levels a pixel must move by to count
STILL_WIDTH = 480       # pictures are compared at about this width
STILL_GAP = 15          # minutes: an older picture is no comparison
STILL_IOU = 0.6         # a box this like last pass's is the same thing
STILL_FILE = "still_spots.json"   # what is being left out, for verify_live
STILL_STATE = "still_state.npz"   # the clocks, kept over a restart (local)

# How much evidence to keep. Left alone the folder only grows: a room that
# invents a person once an hour writes a few hundred pictures a month, and
# they are not blurred. Enough to find a pattern, not enough to become an
# archive of the building that nobody meant to keep.
EVIDENCE_KEEP = 400
EVIDENCE_DAYS = 21

# The evidence folder exists to catch the chair that reads as a person at
# three in the morning. On 11 Nov it held nothing from the night at all:
# 10:00 is opening time, so 09:15 counts as after hours, everybody
# arriving between then and ten was photographed every two minutes on
# every camera, the folder hit its 400 cap in three quarters of an hour,
# and the oldest -- the whole night -- were pruned to make room. People
# arriving at work are not the question.
#
# So two limits. Nothing within this margin of the working day, either
# side, where people coming and going is expected and real. And no more
# than one picture per camera per EVIDENCE_EVERY, which is plenty to see
# what a ghost is and keeps one stuck camera from evicting the rest.
EVIDENCE_MARGIN_MINUTES = 60
EVIDENCE_EVERY = 600            # seconds between pictures from one camera
_last_evidence = {}

DETECT_SIZE = 1280

# Lowering this merges two boxes drawn on one person. It is the knob for an
# over-count, and confidence is not: see privacy_blur.DETECT_IOU.
DETECT_IOU = 0.7


@contextlib.contextmanager
def muffled():
    """Silence the decoder for the duration of one capture.

    These messages are written by ffmpeg itself, in C, straight to file
    descriptor 2. Nothing done in Python intercepts them: they are already past
    sys.stderr by the time they appear. So the descriptor itself is pointed at
    nowhere and put back afterwards.

    Deliberately wrapped around the grab alone, and not the whole cycle. A
    Python traceback also goes to stderr, and a loop that hides its own crash
    while continuing to print neat cycle reports would be far worse than a
    noisy one.

    ONE THREAD ONLY. This swaps a file descriptor belonging to the whole
    process, so two overlapping calls interleave into leaving stderr pointed
    at nowhere permanently, or into closing a descriptor the other is still
    holding -- after which the interpreter cannot flush its own output and
    dies at shutdown with code 120, which looks like anything but this. It
    was for a while called from fetch(), which runs eight at a time. The
    caller now wraps the whole parallel grab instead, from one thread, and
    collects what wants printing until the descriptor is back.
    """
    sys.stderr.flush()
    saved = os.dup(2)
    blackhole = os.open(os.devnull, os.O_WRONLY)
    try:
        os.dup2(blackhole, 2)
        yield
    finally:
        os.dup2(saved, 2)
        os.close(blackhole)
        os.close(saved)


def fail_config(message):
    print("\n>> CONFIGURATION PROBLEM\n>> %s\n" % message)
    sys.exit(EXIT_CONFIG)


def safe_error(e):
    """Describe a failure without repeating the driver's message.

    psycopg2 writes the host, port, user and database name into its error text,
    and this prints to a console that gets photographed and pasted into chats.
    The type and the standard error code are enough to act on.
    """
    code = getattr(e, "pgcode", None)
    return type(e).__name__ + (" [%s]" % code if code else "")


def connect():
    # 22 Dec: with no limit a line that has gone dead held the pass for as
    # long as Windows waits (minutes to connect, two hours for an answer);
    # what was not written goes with the next pass
    return psycopg2.connect(os.environ["DATABASE_URL"],
                            sslmode=os.getenv("DB_SSLMODE", "require"),
                            connect_timeout=15, keepalives=1,
                            keepalives_idle=30, keepalives_interval=10,
                            keepalives_count=3)


def verify_database():
    """Fail now, loudly, rather than silently recording nothing for a week."""
    if not os.getenv("DATABASE_URL"):
        fail_config("DATABASE_URL is not set in .env. Run with --no-db to"
                    " watch the rooms without recording anything.")
    try:
        conn = connect()
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT to_regclass('public.room_events')")
            missing = cursor.fetchone()[0] is None
            cursor.close()
        finally:
            conn.close()
    except psycopg2.Error as e:
        fail_config("Cannot reach the database (%s). Check DATABASE_URL in"
                    " .env. The driver's own message is withheld because it"
                    " contains connection details." % safe_error(e))
    if missing:
        fail_config("The room_events table does not exist. An administrator"
                    " runs sql/04_rooms.sql once in the Supabase SQL editor;"
                    " this machine deliberately cannot create tables.")


# Whether room_events has the ac_units_on column, which an administrator
# adds once with sql/09_ac_units.sql. None until the first write finds out.
# This machine cannot add a column, and must not stop recording for the lack
# of one: without it the rooms are written as before, without the count.
UNITS_COLUMN = {"present": None}


def record(rows):
    """Insert one cycle's changes. False means they did not land.

    Each row is (timestamp, recorder, room, status, people, empty_since,
    ac_state, ac_units_on); the last is dropped where the table has no
    column for it.
    """
    if not rows:
        return True
    try:
        conn = connect()
        try:
            cursor = conn.cursor()
            if UNITS_COLUMN["present"] is not False:
                try:
                    cursor.executemany(
                        "INSERT INTO room_events (timestamp, recorder, room,"
                        " status, people, empty_since, ac_state, ac_units_on)"
                        " VALUES (%s, %s, %s, %s, %s, %s, %s, %s)", rows)
                    conn.commit()
                    cursor.close()
                    UNITS_COLUMN["present"] = True
                    return True
                except psycopg2.Error as e:
                    if getattr(e, "pgcode", None) != "42703":  # no column
                        raise
                    conn.rollback()
                    UNITS_COLUMN["present"] = False
                    print(">> room_events has no ac_units_on column yet: rooms"
                          " are recorded without the count of units running."
                          " An administrator runs sql/09_ac_units.sql once,"
                          " then this loop is restarted.")
            cursor.executemany(
                "INSERT INTO room_events (timestamp, recorder, room, status,"
                " people, empty_since, ac_state)"
                " VALUES (%s, %s, %s, %s, %s, %s, %s)",
                [tuple(r[:7]) for r in rows])
            conn.commit()
            cursor.close()
        finally:
            conn.close()
        return True
    except psycopg2.Error as e:
        print(">> database write failed: %s" % safe_error(e))
        return False


def beat():
    try:
        conn = connect()
        try:
            cursor = conn.cursor()
            cursor.execute("INSERT INTO heartbeat (timestamp) VALUES (%s)",
                           (datetime.now(PKT),))
            conn.commit()
            cursor.close()
        finally:
            conn.close()
        return True
    except psycopg2.Error as e:
        print(">> heartbeat failed: %s" % safe_error(e))
        return False


def prune_old_rows():
    """Delete room_events older than the retention window.

    Named for what it does, because it used to be called sweep() -- and so
    did the pass over the cameras, defined four hundred lines further down.
    Python keeps the last definition, so `sweep()` here reached the camera
    pass with none of its eleven arguments and raised a TypeError on the
    first cycle of every single run, which is what had been stopping the
    loop all along. Two functions, one name, and the one that loses is the
    one defined first.
    """
    try:
        conn = connect()
        try:
            cursor = conn.cursor()
            cursor.execute("DELETE FROM room_events WHERE timestamp <"
                           " NOW() - make_interval(days => %s)",
                           (RETENTION_DAYS,))
            gone = cursor.rowcount
            conn.commit()
            cursor.close()
        finally:
            conn.close()
        print(">> retention: %d row(s) older than %d days removed"
              % (gone, RETENTION_DAYS))
        return True
    except psycopg2.Error as e:
        print(">> retention sweep failed: %s" % safe_error(e))
        return False


def parse_private(spec, name="room"):
    """rooms.yaml's private_hours, ["15:00", "20:00"] or a list of such
    pairs, as [(start minute, end minute)] of the Karachi day."""
    if not spec:
        return []
    pairs = spec if isinstance(spec[0], (list, tuple)) else [spec]
    out = []
    for pair in pairs:
        if len(pair) != 2:
            raise ValueError("%s: private_hours wants [\"15:00\", \"20:00\"]"
                             % name)
        a, b = (int(str(t).split(":")[0]) * 60 + int(str(t).split(":")[1])
                for t in pair)
        out.append((a, b))
    return out


def is_private(windows, now=None):
    """Whether a Karachi-clock moment falls in any of the windows."""
    if not windows:
        return False
    now = now or datetime.now(PKT)
    minute = now.astimezone(PKT).hour * 60 + now.astimezone(PKT).minute
    for a, b in windows:
        if (a <= minute < b) if a <= b else (minute >= a or minute < b):
            return True
    return False


def private_cameras(path="rooms.yaml", now=None, by_host=False):
    """Every (recorder, channel) that must not be opened right now.

    For the tools that open a channel without a room -- scan_channels,
    doctor, ac_survey, calibrate_room, tune_detect -- so the gym's camera
    stays closed in its private hours whichever tool is asking. by_host
    gives (host, channel) instead, for scan_channels, which knows only the
    recorder's address.
    """
    cfg = yaml.safe_load(open(path, encoding="utf-8"))
    if by_host:
        hosts = {k: str(v.get("host", "")).split(":")[0]
                 for k, v in (cfg.get("recorders") or {}).items()}
        return {(hosts.get(rec, rec), ch)
                for rec, ch in private_cameras(path, now)}
    out = set()
    for spec in cfg.get("rooms") or []:
        windows = parse_private(spec.get("private_hours"), spec.get("name"))
        if not is_private(windows, now):
            continue
        if spec.get("cameras"):
            out |= {(c["recorder"], int(c["channel"]))
                    for c in spec["cameras"]}
        else:
            out |= {(spec["recorder"], int(ch)) for ch in spec["channels"]}
    return out


class Room:
    """One room, and what the last pass over its cameras established."""

    def __init__(self, cfg):
        self.name = cfg["name"]
        # A room is a list of cameras, and a camera is a recorder and a
        # channel together. It has to be the pair, not the channel alone:
        # two recorders both have a channel 16, and one place at 140-H is
        # watched by nvr1 and xvr3 at once. Before this, such a place had to
        # be two rooms -- and two rooms meant one of them could sit there
        # calling itself empty for forty-five minutes while the other
        # watched somebody sitting in it, which is a false alert waiting to
        # be sent.
        #
        # The old spelling still works and is what nearly every room uses:
        #   recorder: nvr1
        #   channels: [22]
        # The new one is for a place two recorders can see:
        #   cameras:
        #     - {recorder: nvr1, channel: 22}
        #     - {recorder: xvr3, channel: 16}
        # Which stream this room's cameras are read from, overriding the
        # recorder's own setting. nvr1 and nvr4 hand back 640x360 on the sub
        # stream, which is enough to see that somebody is in a corridor and
        # nowhere near enough to read an air conditioner's display: at that
        # size the display is a handful of pixels. So the rooms that matter
        # ask for the main stream and the car park does not.
        self.stream = cfg.get("stream")
        # A room nobody should spend time on. The three dead channels on
        # xvr3 cost six seconds each, every cycle, for a black frame.
        self.watch = cfg.get("watch", True)
        if cfg.get("cameras"):
            self.cameras = [(c["recorder"], int(c["channel"]))
                            for c in cfg["cameras"]]
        else:
            self.cameras = [(cfg["recorder"], int(ch))
                            for ch in cfg["channels"]]
        if not self.cameras:
            raise ValueError("%s has no cameras" % cfg["name"])
        # The recorder a room is filed under. Several things want one name
        # for a room -- the database column, the report, --recorder -- and
        # for the ninety-odd rooms on a single recorder this is simply it.
        self.recorder = self.cameras[0][0]
        self.channels = [ch for _, ch in self.cameras]
        self.ac = cfg["ac"]
        # 17 Dec: another room's camera that looks through the glass at this
        # room's air conditioner (141 Room 20's unit stands in no frame but
        # the lobby's). Only the unit is read from it. Its people are the
        # other room's and are never counted here, and it has no say in
        # whether this room was looked at in full.
        #   ac_from: [1]
        # On one of this room's own recorders, so its login is there already.
        self.ac_from = [k for k in map(self.camera_key,
                                       cfg.get("ac_from") or [])
                        if k not in self.cameras]
        for rec, ch in self.ac_from:
            if rec not in {c[0] for c in self.cameras}:
                raise ValueError("%s: ac_from %s:%d is not on one of the"
                                 " room's recorders" % (cfg["name"], rec, ch))
        self.alerts = cfg.get("alert") != "never"
        # How many of the room's units some camera shows, read or not (the
        # 19 Nov audit). While it is more than the calibration reads, the
        # loop keeps frames of all the room's cameras, so the rest can be
        # calibrated from them (ac_cameras).
        self.in_view = int(cfg.get("in_view") or 0)
        # A room may need a stricter confidence than the rest of the building:
        # one camera's angle, lighting or clutter can produce a person out of
        # a coat on a chair while every other camera is fine. Raising it for
        # the whole building to fix one room would cost real people elsewhere.
        self.conf = cfg.get("conf")
        # Stricter only when nobody should be here. Creative Room needed a
        # high bar at night, when its chairs scored like people, and the
        # normal one by day: at 17:10 on 11 November six people sat at its
        # desks and not one scored the night's 0.40 under the purple light.
        # A number holds for every camera on the room; a mapping, keyed like
        # ignore below, for the cameras it names only. A chair that scores
        # like a person sits in one camera's picture, and a bar across the
        # whole room costs the people the other cameras see: on 12 Nov a
        # person working late on Room 17's ch 8 scored 0.37-0.57.
        after = cfg.get("conf_after_hours")
        if isinstance(after, dict):
            after = {self.camera_key(ch): float(bar)
                     for ch, bar in after.items()}
        self.conf_after_hours = after
        # Boxes where a camera reliably sees a person who is not there. On
        # this site that is mostly a doorway or a pane of glass: the camera
        # looks straight through into a corridor, and the people it finds are
        # perfectly real but in a different room. Keyed "16" for a room on
        # one recorder, or "xvr3:16" where it could be either's channel 16.
        self.ignore = {self.camera_key(ch):
                       [[int(v) for v in box] for box in boxes]
                       for ch, boxes in (cfg.get("ignore") or {}).items()}
        # Seats inside a zone that belong to this room (ignored()'s keep).
        self.keep = {self.camera_key(ch):
                     [[float(v) for v in pt[:2]] for pt in pts]
                     for ch, pts in (cfg.get("keep") or {}).items()}
        # Far parts of a camera's picture, read again at twice the size
        # (detect(): 24 Nov, a Basement desk at the far end was counted in
        # 17 of 58 passes with its sitter there all day).
        self.zoom = {self.camera_key(ch):
                     [[int(v) for v in box[:4]] for box in boxes]
                     for ch, boxes in (cfg.get("zoom") or {}).items()}
        # 10 Dec (Shamroze, before the showcase in Prompt Cafe: the page must
        # say how many are really there): a room whose cameras each see a
        # different part of it. `count: sum` adds its cameras up instead of
        # taking the busiest one, and `elsewhere:` gives each camera the
        # parts of its picture another camera counts (boxes in its own frame
        # pixels; a person is where their feet are), so nobody counts twice.
        # The busiest camera alone said 14 with ~18 in the cafe (10 Dec,
        # 14:04, all four frames counted by eye).
        self.count_sum = str(cfg.get("count") or "").lower() == "sum"
        self.elsewhere = {self.camera_key(ch):
                          [[int(v) for v in box[:4]] for box in boxes]
                          for ch, boxes in (cfg.get("elsewhere") or {}).items()}
        # 21 Dec: the same person counted in two ROOMS. DL Department's
        # camera and Marketing's ch 3 look at one table of the same open
        # office. `also_in:` gives a camera the parts of its picture that
        # another room counts: whoever stands there keeps this room in use
        # (its air conditioner has somebody to cool) and is not added to its
        # people. head_count() does it.
        self.also_in = {self.camera_key(ch):
                        [[int(v) for v in box[:4]] for box in boxes]
                        for ch, boxes in (cfg.get("also_in") or {}).items()}
        self.empty_after = cfg.get("empty_after_minutes")
        # Hours in which this room's cameras are never opened: no frame, no
        # count, no picture. 141's gym is ladies-only 15:00-20:00 (Shamroze,
        # 12 Nov: "take no data from there then"). The room reads unknown
        # for those hours, the honest answer to a question not asked.
        self.private = parse_private(cfg.get("private_hours"), self.name)
        self.status = "unknown"         # occupied / empty / unknown
        self.people = None
        self.empty_since = None
        self.detail = "not sampled yet"
        self.ac_state = None            # on / off / None when unmeasured
        self.ac_on_since = None         # first seen running, till seen off
        self.off_once = None            # running, then one look said off: when
        self.ac_detail = "not calibrated"
        # a flap seen to open and standing open, its light in no camera
        # (flap_watch.py): since when, and whether all such flaps are shut
        self.flap_since, self.flaps_shut = None, False
        self.ac_units_on = None         # units seen running; None = not read
        self.recorded = None            # what the database last heard
        # At night, each camera's last picture (small, grey) and the boxes
        # in it with since when they have not moved: see drop_still.
        self.still = {}
        self.blank = 0                  # passes in a row with nobody seen
        self.first_blank = None         # when that run of passes began
        self.was_occupied = False       # somebody was seen, and not yet
                                        # disproved by CONFIRM_EMPTY passes

    def conf_for(self, after_hours, key=None):
        """The confidence this room's camera `key` is read at, at this hour."""
        bar = self.conf_after_hours if after_hours else None
        if isinstance(bar, dict):
            bar = bar.get(key)
        return bar or self.conf

    def camera_key(self, spec):
        """Turn 16 or "xvr3:16" into the (recorder, channel) pair it means."""
        if isinstance(spec, str) and ":" in spec:
            recorder, channel = spec.split(":", 1)
            return (recorder.strip(), int(channel))
        return (self.recorder, int(spec))

    def state(self):
        # The air conditioner belongs in here. A unit coming on in a room that
        # was already empty changes nothing about the occupancy, and if state
        # were occupancy alone that moment -- the exact moment the waste
        # starts -- would never be written down. The count of units running
        # too: the cafe going from two towers to six is the same state, "on",
        # and four times the load.
        return (self.status, self.people, self.ac_state, self.ac_units_on)

    @property
    def watched_for_waste(self):
        return self.ac in ("visible", "hidden") and self.alerts

    def observe(self, people, answered, now, ac_state=None,
                ac_detail="not calibrated"):
        """Fold one pass's readings into this room's state.

        The asymmetry here is deliberate. Seeing a person proves the room is
        occupied, and one camera is enough to prove it. Seeing nobody proves
        the room is empty only if every camera on it looked -- a room is not
        established as empty on the strength of the cameras that happened to
        answer. Getting that backwards is what produces an alert saying a room
        is empty while somebody sits in the part of it nobody could see.
        """
        # 26 Dec, 10:51: one smeared picture of 141 Room 20 (its unit running
        # since Wednesday) read "off". Its alert was closed as "switched off"
        # and the next one said "on since 10:57". An off after running is
        # believed at the second look; until then the unit is unread. (Half
        # an hour with no second look, and the first one stands.)
        first, self.off_once = self.off_once, None if ac_state else \
            self.off_once
        if ac_state == "off" and self.ac_on_since and first is None:
            self.off_once, ac_state = now, None
            ac_detail = "off for one look, not read this time"
        elif ac_state == "on" and first is not None and \
                now - first > timedelta(minutes=30):
            self.ac_on_since = None
        self.ac_state, self.ac_detail = ac_state, ac_detail
        self.clock_ac(now)
        total = len(self.cameras)
        if answered == 0:
            self.status, self.people, self.empty_since = "unknown", None, None
            # The hold is not reset here. A pass that saw nothing because
            # no camera answered is not evidence that the room is empty,
            # and it is not evidence that it is occupied either: it says
            # nothing, so it changes nothing about what is being counted.
            # Resetting would let a camera blinking once undo a hold and
            # empty a room somebody is sitting in.
            #
            # The clock is a different matter. It may not be backdated
            # across a stretch nobody could see, so the run it would be
            # dated from ends here and the next full pass starts a new one.
            self.first_blank = None
            self.detail = "no camera answered"
            return
        if people > 0:
            self.status, self.people, self.empty_since = "occupied", people, None
            # first_blank too, or the next spell of emptiness is dated
            # from the one before it: the room then looks as though it has
            # been empty for hours, the alerter reads it as the same
            # episode it has already mentioned, and says nothing at all.
            self.blank, self.first_blank, self.was_occupied = 0, None, True
            self.detail = "%d %s" % (people, "person" if people == 1 else "people")
            return
        if answered < total:
            # Nobody in the frames that came back, but the room has not been
            # looked at in full, so the empty clock does not start or continue.
            self.status, self.people, self.empty_since = "unknown", 0, None
            self.first_blank = None     # see above: no backdating over a gap
            self.detail = "%d of %d cameras answered" % (answered, total)
            return

        # Every camera looked and nobody was in any of them. That is still
        # not proof on its own.
        #
        # Watched live, Admin Room scored a seated person at 0.40, 0.46,
        # 0.53, 0.31, 0.54 -- and nothing at all on four frames in between,
        # over ninety seconds, while he sat still. The detector finds that
        # person in roughly half the frames. Sampling once a cycle, the
        # room then flips between occupied and empty every few minutes: the
        # live view is wrong half the time, and first-seen and last-seen
        # become the first and last coin toss rather than the first and
        # last person.
        #
        # So the asymmetry above is extended one step. Seeing somebody once
        # proves the room is occupied. Seeing nobody once does not prove it
        # is empty; it takes CONFIRM_EMPTY consecutive passes with every
        # camera answering. A room that is genuinely empty reaches that in
        # a few minutes, against a threshold measured in forty-fives.
        #
        # The clock is backdated to the first of those passes, so nothing
        # is lost: a room empty since six o'clock is still empty since six
        # o'clock, it is simply not announced until the second pass agrees.
        self.blank += 1
        if self.first_blank is None:
            self.first_blank = now
        # was_occupied, not status == "occupied": a camera dropping out for
        # one pass turns the status to unknown, and keying the hold off the
        # status would let that blink end the hold and empty a room with
        # somebody sitting in it.
        if self.blank < CONFIRM_EMPTY and self.was_occupied:
            self.status, self.people = "occupied", self.people or 1
            self.detail = ("nobody seen, %d of %d passes \u2014 holding"
                           % (self.blank, CONFIRM_EMPTY))
            return
        if self.status != "empty" or self.empty_since is None:
            self.empty_since = self.first_blank or now
        self.status, self.people, self.was_occupied = "empty", 0, False
        self.detail = "%d min" % int(self.empty_minutes(now))

    def empty_minutes(self, now):
        if self.status != "empty" or self.empty_since is None:
            return 0.0
        return (now - self.empty_since).total_seconds() / 60.0

    def clock_ac(self, now):
        """Keep since when the unit has been seen running. A look that could
        not read it neither starts nor stops the clock."""
        if self.ac_state == "on":
            self.ac_on_since = self.ac_on_since or now
        elif self.ac_state == "off":
            self.ac_on_since = None

    def cooled_minutes(self, now):
        """Minutes the room has been empty with its unit seen running."""
        empty = self.empty_minutes(now)
        began = self.ac_on_since if self.ac_state == "on" else self.flap_since
        if began is None:
            return empty
        return min(empty, max(0.0, (now - began).total_seconds()
                              / 60.0))

    def due_for_check(self, now, hours=None):
        if not self.watched_for_waste:
            return False
        if self.ac_state == "off":
            # Empty with the unit already off is the state we want rooms to be
            # in, not something to send anybody upstairs about. Only a room
            # that is empty with the unit running, or empty with the unit
            # unread, is worth a look.
            return False
        # 22 Dec, 10:32: 141 Finance Room, empty since 01:31, had its unit
        # switched on at 10:22 for the day, and the alert went out ten minutes
        # later saying "empty 9h, and its unit is ON" -- read as an AC on
        # since yesterday. The wait counts from when both were true.
        # 22 Dec: sooner where the room's own weeks say nobody comes back now
        wait = come_back.sooner(
            wait_before_reporting(self.empty_after, now, hours), self.name,
            self.empty_since,
            self.ac_state == "on" or self.flap_since is not None)
        return wait is not None and self.cooled_minutes(now) >= wait


def widen(frame):
    """Undo an anamorphic recording mode before anything looks at the picture."""
    target = ANAMORPHIC.get((frame.shape[1], frame.shape[0]))
    if target is None:
        return frame
    return cv2.resize(frame, target, interpolation=cv2.INTER_LINEAR)


def load_rooms(path, only_recorders=None, only_rooms=None):
    cfg = yaml.safe_load(open(path))
    rooms = [Room(r) for r in cfg["rooms"]]
    # A private room's camera is never opened in its hours, and another room
    # reading its unit from that camera would open it: refused outright.
    closed = {k for r in rooms if r.private for k in r.cameras}
    for r in rooms:
        if closed & set(r.ac_from):
            raise ValueError("%s: ac_from names a private room's camera"
                             % r.name)
    skipped = [r.name for r in rooms if not r.watch]
    rooms = [r for r in rooms if r.watch]
    if skipped:
        print(">> not watching %d room(s), as rooms.yaml asks: %s"
              % (len(skipped), ", ".join(skipped)))
    if only_recorders:
        # A room watched by two recorders belongs to both, so --recorder keeps
        # it but narrows it to that recorder's cameras. Fetching the others
        # would mean "just the offices" quietly opening streams on nvr1.
        kept = []
        for r in rooms:
            mine = [c for c in r.cameras if c[0] in only_recorders]
            if mine:
                r.cameras = mine
                r.ac_from = [c for c in r.ac_from if c[0] in only_recorders]
                r.channels = [ch for _, ch in mine]
                r.recorder = mine[0][0]
                kept.append(r)
        rooms = kept
    if only_rooms:
        wanted = {n.lower() for n in only_rooms}
        rooms = [r for r in rooms if r.name.lower() in wanted]
    if not rooms:
        sys.exit("no rooms matched")
    if recorder_find is not None:
        # where a recorder's card was last found, if DHCP has moved it
        try:
            for line in recorder_find.apply_saved(cfg["recorders"]):
                print(line)
        except Exception as e:                              # noqa: BLE001
            print(">> recorder_hosts.json could not be read (%s)" % e)
    return cfg["recorders"], rooms


def spell_cameras(room):
    """A room's cameras in words, named by recorder only where it helps."""
    if len({rec for rec, _ in room.cameras}) == 1:
        return ", ".join(str(ch) for _, ch in room.cameras)
    return ", ".join("%s:%d" % c for c in room.cameras)


def check_ac_units(units, rooms):
    """Make sure every calibrated room is somewhere the loop will actually look.

    A box measured on channel 9 is only ever read if channel 9 is one of that
    room's cameras. Get the number wrong and nothing errors: the room simply
    reports an unknown air conditioner forever, which looks exactly like a room
    nobody has calibrated yet. So it is checked once, out loud, at startup.
    """
    by_name = {r.name: r for r in rooms}
    problems = []
    for name, cfg in sorted(units.items()):
        room = by_name.get(name)
        if room is None:
            continue            # another recorder's room, not in this run
        if cfg.get("channel") is None:
            problems.append("%s: no channel given" % name)
            continue
        for (recorder, channel), _ in camera_blocks(cfg, room.recorder):
            if (recorder, channel) not in room.cameras \
                    and (recorder, channel) not in getattr(room, "ac_from",
                                                           ()):
                problems.append("%s: calibrated on %s channel %s, but the"
                                " room's cameras are %s"
                                % (name, recorder, channel,
                                   spell_cameras(room)))
    if problems:
        fail_config("ac_units.yaml does not match rooms.yaml:\n   - "
                    + "\n   - ".join(problems))
    return sum(1 for n in units if n in by_name)


def set_gates(recorders, per_recorder=PER_RECORDER):
    """Cap how many streams may be open on each recorder at once.

    Each recorder gets its own. Without it, every worker could land on one
    recorder while the other three sit idle -- both slower, and the way to
    get a machine locked out, which happened once already.
    """
    for rec in recorders.values():
        rec["gate"] = threading.Semaphore(per_recorder)
        rec["health_lock"] = threading.Lock()


# 3 Dec: a recorder off the network (xvr3, from 2 Dec 10:36) cost every one of
# its cameras OpenCV's whole 8 s open, every pass and every pulse -- passes
# went from about 340 s to 530-560 s. Nothing remembered it was off. Now the
# first camera that will not open asks the recorder's RTSP port once (a TCP
# connect and close: no RTSP request, no user, no password -- never a login,
# rule 4); if the port does not answer the recorder is set aside, its rooms
# read "unknown" as before, and the port is asked again after 1, 2, then
# every 5 minutes. A port that answers is never set aside: a camera that is
# off, or a refused login, behaves exactly as it did.
PROBE_SECONDS = 1.0
DOWN_BACKOFF = (60, 120, 300)
_health = {}            # recorder -> {"since", "next", "step", "probed"}
_news = []              # lines for the pass to print, outside the muffle


def port_open(host, timeout=PROBE_SECONDS):
    """Does the recorder's RTSP port take a connection? Nothing is sent."""
    name, port = split_host(host)
    try:
        with socket.create_connection((name, port), timeout):
            return True
    except OSError:
        return False


def recorder_is_down(name):
    return _health.get(name, {}).get("since") is not None


def _lock(rec):
    return rec.get("health_lock") or contextlib.nullcontext()


def _answers(name, rec, probe=None, find=None):
    """Does this recorder answer? Where rooms.yaml gives its `mac:`, it must
    be that very card (5 Dec: DHCP moved dvr2 onto xvr3's old address and
    the loop locked dvr2 with xvr3's password): a card found elsewhere moves
    rec["host"] there; another card at its address and its own nowhere is
    "no" -- set aside, never logged in to. Only the ARP table and TCP
    connects (recorder_find), never a login."""
    up = (probe or port_open)(rec["host"])
    if find is None and recorder_find is not None and rec.get("mac"):
        find = recorder_find.locate
    if find is None:
        return up
    try:
        verdict, where = find(name, rec, up)
    except Exception as e:                                  # noqa: BLE001
        _news.append(">> %s: its network card could not be checked (%s)"
                     % (name, e))
        return up
    if verdict == "moved":
        old = rec["host"]
        rec["host"] = where
        rec.pop("said_other", None)
        _news.append(">> %s has moved: DHCP gave it %s (rooms.yaml / last: %s)"
                     " -- found by its network card; reading it there"
                     % (name, where, old))
        if recorder_find is not None:
            try:
                recorder_find.save_host(name, rec)
            except Exception:                               # noqa: BLE001
                pass
        return True
    if verdict == "other":
        if rec.get("said_other") != rec["host"]:
            rec["said_other"] = rec["host"]
            _news.append(">> %s: another machine answers at %s and %s's own"
                         " card is not on the network -- set aside, no login"
                         " (rule 4)" % (name, rec["host"], name))
        return False
    return up


def verify_cards(recorders, names, read=None):
    """Once a pass, from the cached ARP table: a recorder whose address now
    shows another card gets the full look before any camera of it is
    opened, so a swapped address is never logged in to."""
    if recorder_find is None:
        return
    for name in sorted(names):
        rec = recorders.get(name)
        if not rec or not rec.get("mac") or recorder_is_down(name):
            continue
        try:
            odd = (recorder_find.odd_card(rec) if read is None
                   else recorder_find.odd_card(rec, read))
        except Exception:                                   # noqa: BLE001
            let_pass.note()
            continue
        if odd:
            note_open_failed(name, rec)
    say_news()


# 5 Dec: xvr3 read nothing from 2 Dec and dvr2 from 4 Dec, and nobody was
# told -- the page said "22 not answering" to whoever happened to look. Now
# a recorder none of whose cameras has given a picture for SILENT_MINUTES
# is mailed about once (with the --alerts mail), and again when it is back.
SILENT_MINUTES = 15
_tried = {}             # recorder -> when a camera of it was first asked for
_pictured = {}          # recorder -> when a camera of it last gave a picture


def note_camera(name, got, now=None):
    now = time.time() if now is None else now
    _tried.setdefault(name, now)
    if got:
        _pictured[name] = now


# 24 Dec: cd_nvr3 (141-D's Squat Wolf rooms) now and then answers "500 Internal
# Server Error" to a camera that is well: 32 looks went unread on 23 Dec, up to
# six an hour in the evening. The recorder says it at once, and gives the
# picture a moment later. So such a camera is asked once more, and only when
# neither rule can be broken: its recorder gave a picture with this very login
# within ten minutes (so it is no refused login: never asked again, rule 4), and
# the camera itself within the hour (so it is not one that is unplugged).
ASK_AGAIN_AFTER = 3.0           # seconds, with the recorder's gate let go
SAID_AT_ONCE = 4.0              # longer than this is silence, not an answer
LOGIN_KNOWN, CAMERA_KNOWN = 600, 3600
_camera_well = {}               # (recorder, channel) -> its last picture


def may_ask_again(key, took, now=None):
    """Whether a camera that would not open is worth one more ask. Pure but
    for what this run has seen."""
    now = time.time() if now is None else now
    return (took < SAID_AT_ONCE and not recorder_is_down(key[0])
            and now - _pictured.get(key[0], -1e18) < LOGIN_KNOWN
            and now - _camera_well.get(key, -1e18) < CAMERA_KNOWN)


def silent_recorders(names, now=None, minutes=SILENT_MINUTES):
    """{recorder: since} for each recorder asked for and silent this long."""
    now = time.time() if now is None else now
    out = {}
    for n in names:
        if n not in _tried:
            continue
        since = _pictured.get(n, _tried[n])
        if now - since >= minutes * 60:
            out[n] = since
    return out


def why_silent(name, rec):
    if rec.get("said_other") == rec.get("host"):
        return ("another machine answers at %s and its own network card is"
                " nowhere on the network" % rec.get("host"))
    if recorder_is_down(name):
        return "off the network: nothing answers at %s" % rec.get("host")
    return ("its address %s answers, but no camera opens -- a refused or"
            " locked login, or its streams are off" % rec.get("host"))


def compose_recorders(gone, back, recorders, cameras, now):
    """(subject, body) for recorders gone silent / answering again, or None.
    gone: {name: since (epoch)}, back: {name: minutes off}."""
    if not gone and not back:
        return None
    clock = lambda t: datetime.fromtimestamp(t, PKT).strftime("%d %b %H:%M")
    lines = []
    for n in sorted(gone):
        rec = recorders.get(n, {})
        lines.append("NOT ANSWERING: %s (%s, %d camera%s) since %s -- %s."
                     % (n, rec.get("campus", "?"), cameras.get(n, 0),
                        "" if cameras.get(n, 0) == 1 else "s",
                        clock(gone[n]), why_silent(n, rec)))
    for n in sorted(back):
        lines.append("Back: %s answers again (silent %d min)." % (n, back[n]))
    if gone:
        subject = "Cameras not answering: %s" % ", ".join(sorted(gone))
    else:
        subject = "Cameras back: %s" % ", ".join(sorted(back))
    body = "\n".join(
        ["Disrupt Workplace, %s" % datetime.fromtimestamp(now, PKT).strftime(
            "%d %b %Y %H:%M"), ""] + lines +
        ["", "Their rooms read \"unknown\" on the page until then. The loop asks"
         " again by itself (a TCP check, never a repeated login) and finds a"
         " recorder DHCP has moved by its network card."
         if gone else "Their rooms are read again from this pass."])
    return subject, body


def brief_recorders(gone, back, recorders, cameras):
    """The same for Slack: a line a recorder."""
    out = []
    for n in sorted(gone):
        k = cameras.get(n, 0)
        out.append(":warning: *%s* (%s)%s%d camera%s not answering%ssince %s"
                   % (n, recorders.get(n, {}).get("campus", "?"), alerts.DOT,
                      k, "" if k == 1 else "s", alerts.DOT,
                      datetime.fromtimestamp(gone[n], PKT).strftime("%H:%M")))
    for n in sorted(back):
        out.append(":white_check_mark: *%s* is back%swas off %s" % (
            n, alerts.DOT, alerts.spell_wait(back[n])))
    return "\n".join(out)


class RecorderWatch:
    """Which silent recorders have been told about, so each is mailed once
    when it goes quiet and once when it is back -- kept in a small local
    file, so a restart in the middle of an outage does not mail it again."""

    def __init__(self, path="recorder_watch.json"):
        self.path = path
        self.told = {}
        try:
            with open(path, encoding="utf-8") as f:
                self.told = {k: float(v) for k, v in json.load(f).items()}
        except (OSError, ValueError, TypeError, AttributeError):
            self.told = {}

    def _save(self):
        if not self.path:
            return
        try:
            with open(self.path, "w", encoding="utf-8") as f:
                json.dump(self.told, f)
        except OSError:
            pass

    def step(self, names, now=None, minutes=SILENT_MINUTES):
        now = time.time() if now is None else now
        silent = silent_recorders(names, now, minutes)
        gone = {n: s for n, s in silent.items() if n not in self.told}
        # back only once a camera of it has given a picture in this run --
        # not merely "not silent long enough yet" after a restart
        back = {n: int((now - self.told[n]) // 60) for n in list(self.told)
                if n not in silent and n in _pictured}
        for n in back:
            self.told.pop(n)
        self.told.update(gone)
        if gone or back:
            self._save()
        return gone, back

    def forget(self, names):
        for n in names:
            self.told.pop(n, None)
        self._save()


def recorder_down(name, rec, now=None, probe=None):
    """True while a recorder is set aside; asks its port again when due."""
    h = _health.get(name)
    if not h or h.get("since") is None:
        return False
    now = time.time() if now is None else now
    if now < h["next"]:
        return True
    with _lock(rec):
        if h.get("since") is None:
            return False
        if now < h["next"]:
            return True
        h["probed"] = now
        if _answers(name, rec, probe):
            _news.append(">> %s answers again (off %d min)"
                         % (name, max(0, now - h["since"]) // 60))
            h["since"] = None
            return False
        h["step"] += 1
        h["next"] = now + DOWN_BACKOFF[min(h["step"], len(DOWN_BACKOFF) - 1)]
        return True


def note_open_failed(name, rec, now=None, probe=None, cameras=None):
    """A camera would not open: is the whole recorder off the network?"""
    now = time.time() if now is None else now
    with _lock(rec):
        h = _health.setdefault(name, {"since": None, "next": 0.0, "step": 0,
                                      "probed": -1e18})
        if h["since"] is not None or now - h["probed"] < 30:
            return
        h["probed"] = now
        if _answers(name, rec, probe):
            return
        h.update(since=now, next=now + DOWN_BACKOFF[0], step=0)
        _news.append(">> %s (%s) is off the network since %s -- its %scameras"
                     " read unknown; asked again every 1-5 min with a TCP"
                     " check, no login"
                     % (name, split_host(rec["host"])[0],
                        datetime.now(PKT).strftime("%H:%M"),
                        "%d " % cameras if cameras else ""))


def say_news():
    while _news:
        print(_news.pop(0))


def recorder_login(key, rec):
    user = os.getenv(rec.get("user_env", ""))
    password = os.getenv(rec.get("pass_env", ""))
    if not user or not password:
        sys.exit(
            "recorder %s needs %s and %s in .env.\n"
            "Put the view-only account there, not the administrator one, and\n"
            "keep .env out of git -- it is already in .gitignore."
            % (key, rec.get("user_env"), rec.get("pass_env")))
    return user, password


def overlap_fraction(box, zone):
    """How much of `box` lies inside `zone`, from 0 to 1."""
    bx1, by1, bx2, by2 = box[:4]
    zx1, zy1, zx2, zy2 = zone
    width = max(0, min(bx2, zx2) - max(bx1, zx1))
    height = max(0, min(by2, zy2) - max(by1, zy1))
    area = (bx2 - bx1) * (by2 - by1)
    return 0.0 if area <= 0 else (width * height) / float(area)


def bar_text(bar):
    """A room's confidence for the start-up line: 0.40, or ch10 0.70."""
    if isinstance(bar, dict):
        return ", ".join("%s:%d %.2f" % (rec, ch, v)
                         for (rec, ch), v in sorted(bar.items()))
    return "%.2f" % bar


KEEP_REACH = 70             # px: a box ending this near a `keep:` seat stays
ZOOM_SCALE = 2.0            # a zoom region is read at twice its size
ZOOM_SAME = 0.3             # IoU at which a box from a zoom is one seen already
TWICE_INSIDE = 0.95         # share of a box inside another: one person twice


ZOOM_OVERLAP = 0.25         # tiles of a zoom region overlap by this share
ZOOM_MIN = (16, 24)         # px: a zoomed box smaller than this is no person


def zoom_tiles(region, width, height, size):
    """A region (x1, y1, x2, y2) cut into tiles no bigger than `size` px a
    side, overlapping by ZOOM_OVERLAP, held inside the frame. A region read
    larger than the detector's own size is shrunk back by it: 1,350 px at
    twice is 2,700 px, read at 1,280 -- no larger than the frame read it
    (24 Nov, a far sitter found in a 600 px region and not in a 1,350)."""
    x1, y1 = max(0, int(region[0])), max(0, int(region[1]))
    x2, y2 = min(width, int(region[2])), min(height, int(region[3]))
    if x2 - x1 < 16 or y2 - y1 < 16:
        return []

    def cuts(a, b):
        if b - a <= size:
            return [(a, b)]
        step = max(1, int(size * (1 - ZOOM_OVERLAP)))
        out, s = [], a
        while True:
            e = min(b, s + size)
            out.append((max(a, e - size), e))
            if e >= b:
                return out
            s += step
    return [(xa, ya, xb, yb) for ya, yb in cuts(y1, y2)
            for xa, xb in cuts(x1, x2)]


def zoom_boxes(frame, regions, model, conf=None, imgsz=None, iou=None,
               scale=None, find=None):
    """People inside each region (frame pixels), each tile of it read at
    `scale` (ZOOM_SCALE) times its size, as boxes in the frame's own pixels.
    find: people_boxes, or a stand-in for a test."""
    find = find or people_boxes
    scale = scale or ZOOM_SCALE
    out = []
    if frame is None or not hasattr(frame, "shape"):
        return out
    H, W = frame.shape[:2]
    size = int((imgsz or DETECT_SIZE) / scale)
    for region in regions or []:
        for x1, y1, x2, y2 in zoom_tiles(region, W, H, size):
            big = cv2.resize(frame[y1:y2, x1:x2], None, fx=scale, fy=scale,
                             interpolation=cv2.INTER_CUBIC)
            for b in find(big, model, conf=conf, imgsz=imgsz, iou=iou):
                box = (int(round(x1 + b[0] / scale)),
                       int(round(y1 + b[1] / scale)),
                       int(round(x1 + b[2] / scale)),
                       int(round(y1 + b[3] / scale)), float(b[4]))
                # a sliver is no person (24 Nov: 5 x 13 px, a chair's edge)
                if box[2] - box[0] >= ZOOM_MIN[0] and \
                        box[3] - box[1] >= ZOOM_MIN[1]:
                    out.append(box)
    # one person seen in two overlapping tiles is one person, the surer box
    return merge_boxes([], sorted(out, key=lambda b: -b[4]))


def _iou(a, b):
    ix = max(0.0, min(a[2], b[2]) - max(a[0], b[0]))
    iy = max(0.0, min(a[3], b[3]) - max(a[1], b[1]))
    inter = ix * iy
    union = ((a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1])
             - inter)
    return inter / union if union > 0 else 0.0


def merge_boxes(boxes, extra, same=ZOOM_SAME):
    """The frame's boxes, and each zoomed box that is nobody already found:
    not overlapping one by `same` or more, its middle not inside one (a
    person cut by the region's edge is one person)."""
    out = list(boxes)
    for e in extra:
        cx, cy = (e[0] + e[2]) / 2.0, (e[1] + e[3]) / 2.0
        if any(_iou(e, b) >= same or (b[0] <= cx <= b[2] and b[1] <= cy <= b[3])
               for b in out):
            continue
        out.append(e)
    return out


def twice(a, b):
    """Two boxes round one person: the smaller wholly inside the larger (the
    body, the head or an arm in the box with the legs or the chair as well).

    21 Dec: 755 of the day's 15,532 counted people were somebody already
    counted. NMS lets the pair through -- it asks how much of BOTH they
    share, and a body inside body-and-chair is 0.3 to 0.7 of that. Lowering
    `--iou` instead would merge neighbours who overlap; here one must hold
    the other. 23 Dec: it asked for half the larger one's size, or its top
    part at 85% of its width, and left 159 of 22 Dec's counted twice. Every
    pair it left over two days that had its picture (126): one person, or the
    second one had a box of his own, but for five or six."""
    small, big = sorted((a, b), key=lambda q: (q[2] - q[0]) * (q[3] - q[1]))
    w, h = small[2] - small[0], small[3] - small[1]
    W, H = big[2] - big[0], big[3] - big[1]
    if min(w, h, W, H) <= 0:
        return False
    ix = max(0.0, min(a[2], b[2]) - max(a[0], b[0]))
    iy = max(0.0, min(a[3], b[3]) - max(a[1], b[1]))
    return ix * iy >= TWICE_INSIDE * w * h


def one_each(boxes):
    """The boxes with each person once: of two that are `twice`, the surer
    one stays. In the order they came."""
    kept = []
    for i in sorted(range(len(boxes)), key=lambda i: -float(boxes[i][4])):
        if not any(twice(boxes[i], boxes[k]) for k in kept):
            kept.append(i)
    return [boxes[i] for i in sorted(kept)]


def remembered(room, key, when, sure=None):
    """Where somebody sure was on this camera within people_finder.REMEMBER
    of `when` (seconds): their boxes. With `sure`, this look's are kept."""
    import people_finder
    kept = getattr(room, "sure_at", None)
    if kept is None:
        kept = {}
        try:
            room.sure_at = kept
        except AttributeError:
            pass
    near = [(t, b) for t, b in kept.get(key) or []
            if abs(when - t) <= people_finder.REMEMBER]
    if sure is not None:
        kept[key] = near + [(when, list(sure))]
    return [b for _, boxes in near for b in boxes]


def with_faint(frame, model, room, key, boxes, conf, when=None):
    """By day: the people found, and the faint ones the finder is right to
    count beside them (people_finder.faint). Only with the graphics' finder,
    and never in a room whose own bar was raised."""
    import people_finder
    if not isinstance(model, people_finder.Finder) \
            or (conf or people_finder.SURE) > people_finder.SURE:
        return boxes
    here = [b for b in boxes if not ignored(
        b, (getattr(room, "ignore", None) or {}).get(key),
        (getattr(room, "keep", None) or {}).get(key))]
    before = remembered(room, key, time.time() if when is None else when,
                        here)
    # every one counted is written down as at least COUNTED: this finder's
    # 0.25 is a person nearly always, and a desk's notes count from 0.30
    out = [tuple(b[:4]) + (max(float(b[4]), people_finder.COUNTED),)
           for b in boxes] + model.more(frame, here, before)
    if not here and len(out) == len(boxes) and getattr(room, "alerts", False):
        out += model.alone(frame)       # an empty office: the other one looks too
    return out


def detect(frame, model, room, key, conf=None, imgsz=None, iou=None,
           after_hours=False, find=None, when=None):
    """The people in one camera's picture: the whole frame, and in office
    hours each of the room's `zoom:` regions for this camera, read larger
    (far desks: a seated person half behind a chair is a few dozen pixels).
    Not at night: a far chair in infrared read larger is a person too.

    Without the camera's known things (fixed_things.py, 22 Dec: a fire
    extinguisher, the picture's own clock), whose box never moves. And by
    day with the faint ones beside them (with_faint); when: the picture's
    own time in seconds, for a recording."""
    import fixed_things
    find = find or people_boxes
    if after_hours and hasattr(type(model), "night_bar"):
        conf = model.night_bar(conf)
    boxes = one_each(find(frame, model, conf=conf, imgsz=imgsz, iou=iou))
    regions = (getattr(room, "zoom", None) or {}).get(key)
    if not after_hours and regions:
        boxes = one_each(merge_boxes(boxes, zoom_boxes(
            frame, regions, model, conf, imgsz, iou, find=find)))
    shape = getattr(frame, "shape", (0, 0))
    boxes = fixed_things.drop(boxes, shape, key)
    if after_hours or find is not people_boxes:
        return boxes
    return fixed_things.drop(with_faint(frame, model, room, key, boxes, conf,
                                        when), shape, key)


def outside(boxes, zones):
    """The boxes whose feet stand in none of these parts of the picture."""
    if not zones:
        return list(boxes)
    out = []
    for b in boxes:
        fx, fy = (float(b[0]) + float(b[2])) / 2.0, float(b[3])
        if not any(z[0] <= fx <= z[2] and z[1] <= fy <= z[3] for z in zones):
            out.append(b)
    return out


def owned(room, key, boxes):
    """The people this camera counts for a `count: sum` room: all its boxes
    less those whose feet stand in one of its `elsewhere` parts, which
    another of the room's cameras counts."""
    return outside(boxes, (getattr(room, "elsewhere", None) or {}).get(key))


def head_count(room, by_camera):
    """How many people are in the room, from {camera: its counted boxes}.

    The busiest camera, since two cameras on one room see the same people
    twice. A `count: sum` room adds its cameras up, each its own part, and is
    never fewer than the busiest sees by itself (a queue at the counter that
    one camera's part leaves to another, which misses it). Whoever stands in
    an `also_in` part is counted by another room: not here, but somebody in
    sight is never an empty room, so the least is one.
    """
    also = getattr(room, "also_in", None) or {}
    mine = {k: outside(boxes, also.get(k)) for k, boxes in by_camera.items()}
    people = max([len(b) for b in mine.values()] or [0])
    if getattr(room, "count_sum", False):
        people = max(people, sum(len(owned(room, k, b))
                                 for k, b in mine.items()))
    return max(people, 1 if any(by_camera.values()) else 0)


def ignored(box, zones, keep=None):
    """Is this detection one of the room's known false people?

    Judged by how much of the box lies inside the zone, not by whether it
    touches it. Blanking the pixels instead would be simpler and wrong: a real
    person who walks in front of the poster would vanish with it.

    `keep`: seats ([x, y], where a sitter's box ends) inside a zone whose
    sitter belongs to this room after all. 24 Nov, HR Room: the frosted
    glass's far side is zoned (the next room's people, 19 Nov), but one of
    its desks is an HR employee's (Shamroze: "HR ka banda hai ... HR me le
    ao") -- the zone stays for everybody else.
    """
    if keep:
        bx, by = (box[0] + box[2]) / 2.0, box[3]
        if any((bx - x) ** 2 + (by - y) ** 2 <= KEEP_REACH ** 2
               for x, y in keep):
            return False
    for zone in zones or []:
        if overlap_fraction(box, zone) >= IGNORE_OVERLAP:
            return True
    return False


def small_grey(frame, width=STILL_WIDTH):
    """The picture in grey, as block means about `width` across, and the
    block size. The averaging is the blur: camera noise goes, a moved arm
    does not."""
    import numpy as np
    h, w = frame.shape[:2]
    k = max(1, w // width)
    h2, w2 = h // k, w // k
    a = np.asarray(frame[:h2 * k, :w2 * k], dtype=np.float32)
    if a.ndim == 3:
        a = a.mean(axis=2)
    return a.reshape(h2, k, w2, k).mean(axis=(1, 3)), k


def changed_share(now_grey, before_grey, box=None, k=1, outside=None):
    """Share of the picture -- of one box in it, or of everything outside
    the boxes given -- that moved.

    The whole picture's shift in brightness is taken out first: a camera's
    exposure steps up and down on its own at night (14 Nov 21:15, Squat
    Wolf Room 1's mean grey went 119 -> 129 between two frames a minute
    apart, and 86% of the pixels "moved" with nothing in the room moving).
    """
    import numpy as np
    diff = now_grey - before_grey
    moved = abs(diff - float(np.median(diff))) > STILL_GREY
    if box is not None:
        x0, y0, x1, y1 = (max(0, int(v // k)) for v in box[:4])
        moved = moved[y0:max(y0 + 1, y1), x0:max(x0 + 1, x1)]
    elif outside:
        keep = moved.copy()
        keep[:] = True
        for b in outside:
            x0, y0, x1, y1 = (max(0, int(v // k)) for v in b[:4])
            keep[y0:max(y0 + 1, y1), x0:max(x0 + 1, x1)] = False
        moved = moved[keep]
    return float(moved.mean()) if moved.size else 0.0


def box_iou(a, b):
    x0, y0 = max(a[0], b[0]), max(a[1], b[1])
    x1, y1 = min(a[2], b[2]), min(a[3], b[3])
    inter = max(0, x1 - x0) * max(0, y1 - y0)
    union = ((a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1])
             - inter)
    return inter / float(union) if union > 0 else 0.0


_sure_notes = {"day": None, "at": {}}


def sure_before(name, now, folder=None):
    """When somebody was last plainly seen in a room, from today's seat notes:
    what a loop just started does not remember. None when nobody was."""
    day = now.strftime("%Y-%m-%d")
    if _sure_notes["day"] is None:          # once, at the start
        _sure_notes["day"], at = day, {}
        try:
            with open(os.path.join(folder or SEATS_DIR, day + ".csv"),
                      encoding="utf-8") as fh:
                for r in csv.DictReader(fh):
                    if float(r.get("score") or 0) >= ALONE_SURE:
                        at[r["room"]] = r["time"]
        except (OSError, ValueError, KeyError):
            pass
        _sure_notes["at"] = at
    got = _sure_notes["at"].get(name)
    if got is None or _sure_notes["day"] != day:
        return None
    try:
        h, m, s = (int(v) for v in got.split(":"))
        return now.replace(hour=h, minute=m, second=s, microsecond=0)
    except ValueError:
        return None


def drop_alone(room, by_camera, after_hours, now=None):
    """{camera: boxes} of a room, at night without the faint ones where nobody
    has been plainly seen in the room for half an hour: a chair in the dark.
    Whoever comes in is counted as soon as one look has them plainly, and
    from then on their faint looks count too. By day it only remembers."""
    now = now or datetime.now(PKT)
    if any((b[4] if len(b) > 4 else 1.0) >= ALONE_SURE
           for boxes in by_camera.values() for b in boxes):
        # not `sure_at`: that is remembered()'s, by day (23 Dec, 10:01: the
        # night's time stood in the day's place, and a room failed)
        room.plain_at = now
        return by_camera
    if not after_hours or not any(by_camera.values()):
        return by_camera
    at = getattr(room, "plain_at", None) or sure_before(
        getattr(room, "name", None), now)
    if at is not None and 0 <= (now - at).total_seconds() <= \
            ALONE_MINUTES * 60:
        return by_camera
    return {k: [] for k in by_camera}


def drop_still(room, key, frame, boxes, after_hours, now=None):
    """At night, the boxes left once furniture is taken out.

    A box is furniture when the pixels inside it have changed by less than
    STILL_SHARE from one pass to the next, without a break, for
    STILL_MINUTES. Anything that moves -- a person shifting in a chair,
    turning a page, rolling over in their sleep -- starts its clock again
    and is counted. A pass with no usable picture before it (the camera
    missed a pass, or it is the first of the night) starts every clock
    again too; one where a light switched (most of the picture changed at
    once) neither starts nor stops them, since nothing can be told from it
    -- unless the box changed well beyond the picture around it, which is
    something moving, not the light. "The picture" means outside the boxes:
    a guard getting up near the camera changes a tenth of the frame by
    himself, and must not pass for a light switching.
    By day this does nothing and keeps nothing.
    """
    try:
        store = room.still
    except AttributeError:
        store = {}
        try:
            room.still = store
        except AttributeError:
            pass
    if not after_hours or len(getattr(frame, "shape", ())) < 2:
        store.pop(key, None)
        return boxes
    now = now or datetime.now(PKT)
    grey, k = small_grey(frame)
    prev = store.get(key)
    usable = (prev is not None and prev["grey"].shape == grey.shape
              and prev["k"] == k
              and (now - prev["when"]).total_seconds() <= STILL_GAP * 60)
    around = (changed_share(grey, prev["grey"], k=k, outside=boxes)
              if usable else 0.0)
    light = usable and around > STILL_LIGHT
    kept, spots = [], []
    # What is already set aside: a box mostly inside one of these, with
    # nothing moved there, is the same piece of furniture boxed smaller
    # (15 Nov 04:50, 141 Room 29: one object boxed 63x171 and set aside,
    # then 22x66 inside it, counted afresh each time). Like an ignore
    # zone, and for the same reason safe: somebody sitting in that chair
    # is a bigger box that reaches outside it.
    aside = [s[0] for s in (prev["spots"] if prev else [])
             if s[1] is not None and (now - s[1]).total_seconds()
             >= STILL_MINUTES * 60] if usable else []
    for b in boxes:
        if aside and any(overlap_fraction(b, s) >= IGNORE_OVERLAP
                         for s in aside):
            share = changed_share(grey, prev["grey"], b, k)
            if (light and share <= around * 1.5 + 0.02) or \
                    (not light and share < STILL_SHARE):
                continue                    # furniture, boxed again
        old = None
        if prev:
            score, best = max(((box_iou(b, s[0]), s) for s in prev["spots"]),
                              key=lambda m: m[0], default=(0.0, None))
            old = best if score >= STILL_IOU else None
        since = None
        share = changed_share(grey, prev["grey"], b, k) if usable else 1.0
        if light:
            # The light changed: carry the clock on, unless this box moved
            # well beyond everything around it.
            if share <= around * 1.5 + 0.02:
                since = old[1] if old else None
        elif usable and share < STILL_SHARE:
            since = (old[1] if old and old[1] else prev["when"])
        spots.append((tuple(int(v) for v in b[:4]), since))
        if since is not None and (now - since).total_seconds() \
                >= STILL_MINUTES * 60:
            continue                        # furniture
        kept.append(b)
    # A spot the detector missed this pass keeps its clock if nothing there
    # moved: a chair scoring 0.49 once against a 0.50 night bar is still the
    # same chair (14 Nov, 141 Admin Room ch5, one pass in nine missed and the
    # 40 minutes started again each time).
    if prev and usable:
        for old_box, since in prev["spots"]:
            if since is None or any(box_iou(old_box, s[0]) >= STILL_IOU
                                    for s in spots):
                continue
            share = changed_share(grey, prev["grey"], old_box, k)
            if (light and share <= around * 1.5 + 0.02) or \
                    (not light and share < STILL_SHARE):
                spots.append((old_box, since))
    store[key] = {"grey": grey, "k": k, "when": now, "spots": spots}
    return kept


def still_now(room):
    """{(recorder, channel): [box, ...]} this room is leaving out as
    furniture as of its last pass."""
    out = {}
    for key, s in (getattr(room, "still", None) or {}).items():
        boxes = [list(b) for b, since in s["spots"]
                 if since is not None and (s["when"] - since).total_seconds()
                 >= STILL_MINUTES * 60]
        if boxes:
            out[key] = boxes
    return out


def write_still(rooms, path=STILL_FILE, now=None):
    """What every room is leaving out as furniture, for verify_live: a
    chair the loop has set aside is not a person the page missed. Numbers
    only, this machine only (git-ignored)."""
    now = now or datetime.now(PKT)
    out = {}
    for r in rooms:
        for (rec, ch), boxes in still_now(r).items():
            out.setdefault(r.name, {})["%s:%d" % (rec, ch)] = boxes
    try:
        with open(path, "w", encoding="utf-8") as f:
            json.dump({"at": now.isoformat(), "rooms": out}, f)
    except OSError:
        pass
    return out


def save_still_state(rooms, path=None, now=None):
    """Keep the movement check's clocks for the next run.

    Every fix at night restarts the loop, and a restart used to start every
    clock again: the night's chairs were counted as people for forty more
    minutes each time (15 Nov, 05:03-05:45). So the clocks are kept, with
    the small grey picture each was last compared against -- the next pass
    needs it to tell whether anything moved.

    Those grey pictures are pictures: this machine only, git-ignored, only
    for cameras with a clock running (night, after hours), never for a room
    with private hours, and the file is removed once nothing is timed (by
    day). Returns how many cameras were kept."""
    import numpy as np
    path = path or STILL_STATE
    now = now or datetime.now(PKT)
    cams, arrays = [], {}
    for r in rooms:
        if getattr(r, "private", None):
            continue
        for (rec, ch), s in (getattr(r, "still", None) or {}).items():
            if not any(since is not None for _, since in s["spots"]):
                continue
            name = "g%d" % len(cams)
            arrays[name] = np.clip(np.rint(s["grey"]), 0, 255).astype(np.uint8)
            cams.append({"room": r.name, "rec": rec, "ch": int(ch),
                         "k": int(s["k"]), "when": s["when"].isoformat(),
                         "grey": name,
                         "spots": [[list(b), since.isoformat() if since
                                    else None] for b, since in s["spots"]]})
    try:
        if not cams:
            if os.path.exists(path):
                os.remove(path)
            return 0
        tmp = path + ".tmp"
        with open(tmp, "wb") as fh:
            np.savez_compressed(fh, meta=np.array(json.dumps(
                {"at": now.isoformat(), "cams": cams})), **arrays)
        os.replace(tmp, path)       # never a half-written file after a kill
    except OSError:
        return 0
    return len(cams)


def load_still_state(rooms, path=None, now=None):
    """Take back the clocks the last run kept, for every camera whose last
    picture is recent enough to compare against (STILL_GAP). Anything older,
    unreadable, renamed or private starts afresh, as it always did. Returns
    how many cameras' clocks were taken back."""
    import numpy as np
    path = path or STILL_STATE
    now = now or datetime.now(PKT)
    if not os.path.exists(path):
        return 0
    by_name = {r.name: r for r in rooms if not getattr(r, "private", None)}
    n = 0
    try:
        with np.load(path, allow_pickle=False) as z:
            info = json.loads(str(z["meta"]))
            for c in info["cams"]:
                r = by_name.get(c["room"])
                key = (c["rec"], int(c["ch"]))
                if r is None or key not in r.cameras:
                    continue
                when = datetime.fromisoformat(c["when"])
                if (now - when).total_seconds() > STILL_GAP * 60:
                    continue
                if not hasattr(r, "still"):
                    r.still = {}
                r.still[key] = {
                    "grey": z[c["grey"]].astype(np.float32),
                    "k": int(c["k"]), "when": when,
                    "spots": [(tuple(int(v) for v in b),
                               datetime.fromisoformat(since) if since
                               else None) for b, since in c["spots"]]}
                n += 1
    except (OSError, ValueError, KeyError, TypeError):
        return n
    return n


def wants_main(room, rec):
    """Whether this room is read from the recorder's main stream.

    One answer, used by everything that grabs a frame. The room's own
    `stream:` wins over the recorder's, because some rooms on a sub-stream
    recorder are too far from their camera to be read at 640x360.

    This used to be worked out separately in three places, and two of them
    -- tune_detect and calibrate_room --live -- looked only at the
    recorder. So a room the loop reads at 2560x1440 was calibrated on a
    640x360 frame, and the loop refused every reading from it for ever,
    quietly, as "frame size does not match". A calibration that can never
    be used is worse than none: it looks finished.
    """
    return (room.stream or rec.get("stream", "sub")) == "main"


def fetch(room, recorders, timeout):
    """Every one of a room's cameras, as {(recorder, channel): frame or None},
    and the camera its air conditioner alone is read from (`ac_from`).

    Only the waiting happens here. No detector is run, because this is called
    from several threads at once and one model cannot be asked two things at
    the same time.
    """
    frames = {}
    # A room in its private hours is not looked at: no stream is opened,
    # so nothing is seen, counted or kept. Every tool that reads a room
    # comes through here -- the loop, check_room, verify_live, collect_pack.
    if is_private(getattr(room, "private", None)):
        return frames
    for key in list(room.cameras) + list(getattr(room, "ac_from", ())):
        name, channel = key
        rec = recorders[name]
        if recorder_down(name, rec):        # off the network: no 8 s open
            frames[key] = None
            note_camera(name, False)
            continue
        want_main = wants_main(room, rec)
        gate = rec.get("gate")
        url = build_url(rec["host"], channel, rec["user"], rec["password"],
                        want_main, rec.get("brand", "hikvision"))
        for last in (False, True):
            if gate is not None:
                gate.acquire()
            began = time.time()
            try:
                # No muffled() here. It swaps file descriptor 2 for the whole
                # process, and this function runs in eight threads at once: two
                # threads overlapping would leave stderr pointed at nowhere for
                # good, or close a descriptor the other still held. The caller
                # muffles once, around the whole grab, from one thread.
                frame, why = grab(url, max_seconds=timeout)
            finally:
                if gate is not None:
                    gate.release()
            took = time.time() - began
            again = (frame is None and why == "no stream" and not last
                     and may_ask_again(key, took))
            if frame is None or last:
                note_ask(key, 2 if last else 1, took,
                         "picture" if frame is not None else why, again)
            if frame is not None or why != "no stream":
                break
            note_open_failed(name, rec)
            if not again:
                break
            time.sleep(ASK_AGAIN_AFTER)
        note_camera(name, frame is not None)
        if frame is not None:
            _camera_well[key] = time.time()
        # 23 Dec: a recorder whose camera is unplugged goes on answering, with
        # its maker's name on black, and 141-D Squat Wolf Room 2 read "empty"
        # for days. No picture is not an empty room: it is not read.
        if frame is not None and view_check.no_picture(frame):
            view_check.keep(key, None)
            frame = None
        frames[key] = widen(frame) if frame is not None else None
    return frames


def examine(room, frames, model, imgsz, iou, ac_units=None,
            after_hours=False):
    """Count the people in a room's frames and read its air conditioner.

    Returns the count, how many cameras answered, the frame worth keeping --
    the one with the most people in it, since a room is best shown by the
    camera that can see somebody rather than the one that happens to be first
    -- and what the unit's own display said.

    The unit is read from one named channel, not from whichever frame
    arrives. Its box is a position in one camera's picture, so measuring it
    on another camera's would give a number with nothing behind it.
    """
    seen, answered, keep, busiest = {}, 0, None, 0
    ac_config = (ac_units or {}).get(room.name) or {}
    ac_state = None
    ac_detail = "not calibrated"
    # How many of its units were seen running, kept on the room itself so the
    # tuple this returns keeps its shape for everything that unpacks it.
    room.ac_units_on = None
    if ac_config:
        # Every camera the calibration names, each read on its own picture:
        # 141-C Cafe reads five towers on ch 14 and the sixth on ch 2.
        ac_state, ac_detail, room.ac_units_on = read_cameras(
            frames, room.name, ac_units, room.recorder)
    private = is_private(getattr(room, "private", None))
    for key in room.cameras:
        wide = frames.get(key)
        if wide is None:
            if not private:
                note_unread(key)
            continue
        answered += 1
        if not private and hasattr(wide, "shape"):
            # Four small pictures a day, for the night's "every camera's view".
            view_check.keep(key, wide)
        if face_sweep is not None and hasattr(wide, "shape"):
            # the pass's picture size, to scale zones and seats by
            face_sweep.PASS_SIZE[(key[0], int(key[1]))] = wide.shape[:2]
        boxes = detect(wide, model, room, key,
                       conf=room.conf_for(after_hours, key),
                       imgsz=imgsz, iou=iou, after_hours=after_hours)
        counted = [b for b in boxes if not ignored(b, room.ignore.get(key), getattr(room, "keep", {}).get(key))]
        seen[key] = drop_still(room, key, wide, counted, after_hours)
    seen = drop_alone(room, seen, after_hours)
    for key, counted in seen.items():
        wide = frames.get(key)
        here = len(counted)
        note_seats(room.name, key, counted, getattr(wide, "shape", (0, 0)))
        if progress_track is not None:
            # Never raises; does nothing unless progress.yaml names a desk
            # on this camera (or, later, tracking elsewhere is switched on).
            progress_track.observe(room.name, key, wide, counted, model)
        if seat_faces is not None:
            # Never raises; only 140-H's cameras, in office hours.
            seat_faces.observe(room.name, key, wide, counted)
        if desk_watch is not None:
            desk_watch.observe(room.name, key, wide, counted, model)
        if cctv_faces is not None:
            cctv_faces.observe(room.name, key, wide, counted)
        if keep is None or here > busiest:
            keep = wide
        busiest = max(busiest, here)
    return head_count(room, seen), answered, keep, ac_state, ac_detail


SEATS_DIR = "seats"
SEATS_DAYS = 14


def note_seats(room, key, boxes, shape, folder=None, now=None):
    """Where in the picture each counted person was: numbers, no picture.

    12 Nov, Shamroze: "see where people sit, so we know they sit here and
    here". A day of these is a map of each camera's seats -- where a zone
    must never go, and where a room is really used. One line a person,
    seats/<date>.csv on this machine only (git-ignored), kept SEATS_DAYS.
    Never written for a room in its private hours: no frame reaches here.
    """
    if not boxes:
        return
    # Read at call time, so a test can point it somewhere harmless.
    folder = folder or SEATS_DIR
    now = now or datetime.now(PKT)
    try:
        os.makedirs(folder, exist_ok=True)
        path = os.path.join(folder, now.strftime("%Y-%m-%d") + ".csv")
        new = not os.path.exists(path)
        with open(path, "a", encoding="utf-8") as fh:
            if new:
                fh.write("time,room,recorder,channel,cx,cy,w,h,score,"
                         "frame_w,frame_h\n")
            for b in boxes:
                x1, y1, x2, y2 = (float(v) for v in b[:4])
                fh.write("%s,\"%s\",%s,%d,%.0f,%.0f,%.0f,%.0f,%.2f,%d,%d\n"
                         % (now.strftime("%H:%M:%S"), room.replace('"', "'"),
                            key[0], int(key[1]), (x1 + x2) / 2, (y1 + y2) / 2,
                            x2 - x1, y2 - y1,
                            float(b[4]) if len(b) > 4 else 0.0,
                            shape[1], shape[0]))
        if new:
            # A new day's file: let the old ones go.
            cutoff = time.time() - SEATS_DAYS * 86400
            for name in os.listdir(folder):
                p = os.path.join(folder, name)
                if name.endswith(".csv") and os.path.getmtime(p) < cutoff:
                    os.remove(p)
    except (OSError, ValueError, IndexError):
        pass        # a seat note that cannot be written must not stop a pass


def note_unread(key, folder=None, now=None):
    """A camera this pass could not read: seats/unread/<date>.csv, numbers
    only, kept SEATS_DAYS. 3 Dec: with xvr3 off the network its desks had no
    seat notes, which read exactly like empty chairs -- 31 people were "Not
    in today". progress_data leaves such a pass out of their day: not
    watched, never away."""
    folder = folder or os.path.join(SEATS_DIR, "unread")
    now = now or datetime.now(PKT)
    try:
        os.makedirs(folder, exist_ok=True)
        path = os.path.join(folder, now.strftime("%Y-%m-%d") + ".csv")
        new = not os.path.exists(path)
        with open(path, "a", encoding="utf-8") as fh:
            if new:
                fh.write("time,recorder,channel\n")
            fh.write("%s,%s,%d\n" % (now.strftime("%H:%M:%S"), key[0],
                                     int(key[1])))
        if new:
            cutoff = time.time() - SEATS_DAYS * 86400
            for name in os.listdir(folder):
                p = os.path.join(folder, name)
                if name.endswith(".csv") and os.path.getmtime(p) < cutoff:
                    os.remove(p)
    except (OSError, ValueError, IndexError):
        pass


def note_ask(key, ask, took, said, again, folder=None, now=None):
    """What a camera that gave no picture said, and how the second ask of it
    went: seats/asks/<date>.csv, no address in it, kept SEATS_DAYS. 24 Dec:
    cd_nvr3's cameras went unread as often with a second ask as without one,
    and nothing said whether it was made at all."""
    folder = folder or os.path.join(SEATS_DIR, "asks")
    now = now or datetime.now(PKT)
    try:
        os.makedirs(folder, exist_ok=True)
        path = os.path.join(folder, now.strftime("%Y-%m-%d") + ".csv")
        new = not os.path.exists(path)
        with open(path, "a", encoding="utf-8") as fh:
            if new:
                fh.write("time,recorder,channel,ask,seconds,said,again\n")
            fh.write("%s,%s,%d,%d,%.1f,%s,%d\n" % (
                now.strftime("%H:%M:%S"), key[0], int(key[1]), ask, took,
                str(said).replace(",", " ")[:40], bool(again)))
        if new:
            cutoff = time.time() - SEATS_DAYS * 86400
            for name in os.listdir(folder):
                p = os.path.join(folder, name)
                if name.endswith(".csv") and os.path.getmtime(p) < cutoff:
                    os.remove(p)
    except (OSError, ValueError, IndexError):
        let_pass.note()


# Frames of every camera that can see an air conditioner, every ten minutes,
# day and night, kept three days on this machine (frames/ is git-ignored).
# 13 Nov, Shamroze: "calibrate them yourself -- you have the data, watch
# when an AC went on and off". A unit is calibrated from a frame either side
# of its switching; the loop already holds these frames every pass, so it
# keeps one now and then instead of a second program asking the recorders.
# The night's infrared frames are what the night calibrations need.
AC_KEEP_DIR = os.path.join("frames", "ac_keep")
AC_KEEP_EVERY = 600          # seconds, per camera
AC_KEEP_DAYS = 3
_last_ac_keep = {}


def ac_cameras(room, ac_units):
    """The cameras a room's units are seen on: every camera its calibration
    names, or for a unit marked visible and not calibrated yet, all of the
    room's cameras (which one shows the unit is what is being found out).

    A room part calibrated keeps all its cameras too, while it has more
    units in view (rooms.yaml's `in_view`) than its calibration reads. 20
    Nov: the Basement's first unit was calibrated on ch 25, and from the
    restart the loop kept ch 25 alone -- not ch 23 and 24, where its other
    three units were waiting to be seen switching. Room 32's second split,
    on ch 26, had never been kept for the same reason."""
    cfg = (ac_units or {}).get(room.name)
    keys = [k for k, _ in camera_blocks(cfg, room.recorder)] if cfg else []
    if room.ac == "visible" and room.alerts:
        read = (sum(1 for u in all_units(cfg) if not u.get("unread"))
                if cfg else 0)
        if not cfg or getattr(room, "in_view", 0) > read:
            keys += [k for k in room.cameras if k not in keys]
    return keys


def keep_ac_frames(room, frames, ac_units, folder=None, now=None):
    """Save this pass's AC-camera frames, at most one per camera per
    AC_KEEP_EVERY, as <folder>/<date>/<HHMM>/<room>__<rec>_chNN.jpg -- the
    layout ac_watch used, so the same tools read both. A room in its private
    hours sends no frame and so saves none."""
    folder = folder or AC_KEEP_DIR
    now = now or datetime.now(PKT)
    saved = 0
    for key in ac_cameras(room, ac_units):
        last = _last_ac_keep.get((room.name, key))
        if last is not None and (now - last).total_seconds() < AC_KEEP_EVERY:
            continue
        frame = frames.get(key)
        if frame is None:
            continue
        try:
            here = os.path.join(folder, now.strftime("%Y-%m-%d"),
                                now.strftime("%H%M"))
            os.makedirs(here, exist_ok=True)
            name = "%s__%s_ch%02d.jpg" % (
                "".join(c if c.isalnum() else "_" for c in room.name),
                key[0], key[1])
            if cv2.imwrite(os.path.join(here, name), frame,
                           [getattr(cv2, "IMWRITE_JPEG_QUALITY", 1), 80]):
                saved += 1
                _last_ac_keep[(room.name, key)] = now
        except Exception:                               # noqa: BLE001
            let_pass.note()
            pass        # a frame that cannot be kept must not stop a pass
    return saved


def prune_ac_keep(folder=None, days=AC_KEEP_DAYS, today=None):
    """Remove day folders older than `days`. Returns how many went."""
    import shutil
    folder = folder or AC_KEEP_DIR
    today = today or datetime.now(PKT).date()
    gone = 0
    try:
        names = os.listdir(folder)
    except OSError:
        return 0
    for name in names:
        try:
            day = datetime.strptime(name, "%Y-%m-%d").date()
        except ValueError:
            continue
        if (today - day).days >= days:
            shutil.rmtree(os.path.join(folder, name), ignore_errors=True)
            gone += 1
    return gone


def prune_evidence(folder, keep=EVIDENCE_KEEP, days=EVIDENCE_DAYS):
    """Throw away the oldest, so the folder stops growing.

    Two limits, because they fail differently. The age limit is the one that
    matters: a picture of a corridor from a month ago is nobody's business
    and answers no question anybody is still asking. The count is the
    backstop for a camera that goes wrong and writes a picture every cycle
    all night.
    """
    try:
        names = [n for n in os.listdir(folder) if n.endswith(".jpg")]
    except OSError:
        return 0
    paths = []
    for name in names:
        path = os.path.join(folder, name)
        try:
            paths.append((os.path.getmtime(path), path))
        except OSError:
            continue
    paths.sort()
    cutoff = time.time() - days * 86400
    doomed = [p for when, p in paths if when < cutoff]
    spare = len(paths) - len(doomed) - keep
    if spare > 0:
        doomed += [p for _, p in paths if p not in set(doomed)][:spare]
    gone = 0
    for path in doomed:
        try:
            os.remove(path)
            gone += 1
        except OSError:
            pass
    return gone


def evidence_worthy(now, hours=None):
    """Is a person counted now worth photographing?

    Only when the building is well away from its working day on both
    sides: an hour before opening is people arriving, an hour after
    closing is people leaving, and neither is a ghost.
    """
    margin = timedelta(minutes=EVIDENCE_MARGIN_MINUTES)
    return not (in_operations(now, hours)
                or in_operations(now - margin, hours)
                or in_operations(now + margin, hours))


def keep_evidence(room, frames, model, imgsz, iou, folder, now):
    """Write down what was counted as a person, when nobody should be there.

    An intermittent false person cannot be caught by hand. By the time
    anybody looks at the room it is empty again, the camera agrees it is
    empty, and the only trace is a number on a page that nobody can argue
    with. A chair that reads as a person once an hour, in one light, is
    invisible to every check that runs when somebody is watching.

    So the loop keeps the frame itself, with the boxes and scores drawn on,
    and only outside working hours -- when a counted person is worth
    explaining. During the day they are simply people.

    These frames are NOT blurred, because the whole question they answer is
    whether the thing in the box is a person at all. They stay on this
    machine.
    """
    os.makedirs(folder, exist_ok=True)
    written = []
    for key in room.cameras:
        last = _last_evidence.get((room.name, key))
        if last is not None and (now - last).total_seconds() < EVIDENCE_EVERY:
            continue
        wide = frames.get(key)
        if wide is None:
            continue
        # Evidence is only taken out of hours, so the night's bar applies.
        night = getattr(room, "conf_for", None)
        bar = night(True) if night else room.conf
        if hasattr(type(model), "night_bar"):
            bar = model.night_bar(bar)
        boxes = [b for b in one_each(people_boxes(
            wide, model, conf=bar, imgsz=imgsz, iou=iou))
                 if not ignored(b, room.ignore.get(key), getattr(room, "keep", {}).get(key))]
        if not boxes:
            continue
        shot = wide.copy()
        for n, (x1, y1, x2, y2, score) in enumerate(boxes, 1):
            cv2.rectangle(shot, (x1, y1), (x2, y2), (80, 220, 90), 2)
            cv2.putText(shot, "%d: %.2f" % (n, score), (x1, max(14, y1 - 7)),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.6, (80, 220, 90), 2)
        name = "%s_%s_ch%02d_%s.jpg" % (room.name.replace(" ", "_"), key[0],
                                        key[1], now.strftime("%Y%m%d_%H%M%S"))
        cv2.imwrite(os.path.join(folder, name), shot)
        written.append(name)
        _last_evidence[(room.name, key)] = now
    return written


def interleaved(rooms):
    """The rooms taking turns between recorders: one from each, then again.

    rooms.yaml lists rooms recorder by recorder, so a batch of ten was ten
    rooms on one recorder -- which serves PER_RECORDER streams at a time,
    leaving the other workers idle. 12 Nov, first pass with the time split
    written down: 151 seconds waiting on cameras, 60 counting. Taking turns,
    a batch spreads over every recorder and every worker has a camera.
    """
    queues = {}
    for room in rooms:
        queues.setdefault(room.recorder, []).append(room)
    out = []
    lanes = list(queues.values())
    while any(lanes):
        for lane in lanes:
            if lane:
                out.append(lane.pop(0))
    return out


# When the last heartbeat was written, for pulse() in main().
BEAT_AT = [0.0]
# 21 Dec: when the loop last got somewhere (a batch read, a step done). The
# Presence numbers and the board are worked out between passes, 2 to 11
# minutes each time, and the page said "silent" in red at every one of them.
MOVED_AT = [0.0]
# ... so a thread beats meanwhile, and only while the loop has moved within
# this long: a loop really stuck still falls silent on the page.
STUCK_SECONDS = 15 * 60
_beat_lock = threading.Lock()


def beat_wanted(now, beat_at, moved_at, every=HEARTBEAT_SECONDS,
                stuck=STUCK_SECONDS):
    """Whether a heartbeat is due: the last one is old enough, and the loop
    has moved lately. Pure."""
    return now - beat_at >= every and now - moved_at <= stuck


def beat_if_due(clock=time.time, send=None):
    """One heartbeat when one is due, from the loop or from its thread, never
    both at once. True when one was written."""
    with _beat_lock:
        if not beat_wanted(clock(), BEAT_AT[0], MOVED_AT[0]) \
                or not (send or beat)():
            return False
        BEAT_AT[0] = clock()
        return True


def beat_on_the_side():
    """The heartbeat's own thread (a daemon: it ends with the loop)."""
    def run():
        while True:
            time.sleep(20)
            try:
                beat_if_due()
            except Exception as e:                          # noqa: BLE001
                print(">> heartbeat: %s" % safe_error(e))
    t = threading.Thread(target=run, daemon=True, name="heartbeat")
    t.start()
    return t

# Where the last pass's time went: seconds spent waiting on cameras that the
# counting could not hide, and seconds counting. Written to cycles.csv.
PASS_TIMES = {"waiting": 0.0, "counting": 0.0, "pulse": 0.0}

# 9 Dec: the pulse's following and face looks (progress_follow, face_sweep)
# run between the pass's batches and are paced by the clock, so the longer
# the pass, the more of them -- the office-hour pass reached 10-20 min with
# ~300 s of it theirs. At most this much of a pass is theirs; past it they
# wait for the next pass. The rooms (AC alerts) come first.
PULSE_MOST = 120.0


def pulse_allowed(times=PASS_TIMES, most=None):
    """True while this pass's following and face looks are under budget."""
    return times.get("pulse", 0.0) < (PULSE_MOST if most is None else most)


def sweep(rooms, recorders, model, imgsz, iou, timeout, ac_units=None,
          workers=WORKERS, on_frame=None, evidence=None, hours=None,
          on_batch=None):
    """One pass over every room, waiting on many cameras at once.

    This is the difference between a dashboard that is live and one that is
    four minutes behind. Waiting for a camera costs seconds and no effort;
    counting people costs effort and no waiting. So the waiting is done many
    rooms at a time and the counting one room at a time, and the pass takes
    about as long as its slowest recorder rather than the sum of every camera
    on the site.

    A kept frame is handed to on_frame and then let go, rather than collected
    and returned: holding one per room is most of a gigabyte for no reason.
    """
    out = {}
    todo = deque(interleaved(rooms))
    PASS_TIMES["waiting"] = PASS_TIMES["counting"] = PASS_TIMES["pulse"] = 0.0
    # 12 Nov: a pass took four to seven minutes, a batch's cameras waited on
    # and then its rooms counted, one after the other; since then the next
    # batch was fetched while this one was counted. 23 Dec: still 160 of 490
    # seconds by day, 200 of 256 at night, were waiting, because a batch ends
    # with its slowest camera: of 201 grabs half took 4 s, six 18 to 57, and
    # every room behind one of those stood still. So no batches any more: a
    # room is counted as soon as its own frames are in, and a slow camera
    # holds up one worker and nobody else. At most two batches of rooms are
    # asked for or held at once, as before.
    jobs = {}
    with ThreadPoolExecutor(max_workers=workers) as pool:
        def ask():
            while todo and len(jobs) < 2 * BATCH:
                room = todo.popleft()
                jobs[pool.submit(fetch, room, recorders, timeout)] = room

        ask()
        counted = 0
        while jobs:
            began = time.time()
            job = next((j for j in jobs if j.done()), None)
            if job is None:
                if twin_watch is not None:
                    twin_watch.BUSY.clear()
                # Muffle once, here, around the waiting -- not inside fetch(),
                # which runs in several threads and would race itself into
                # leaving stderr permanently pointed at nowhere; and not
                # around the counting, where a traceback must be seen. Nothing
                # inside this block is meant to print. (Grabs run on during
                # the counting, unmuffled: at worst decoder noise in the
                # window, never a hidden crash.)
                with muffled():
                    wait_first(jobs, return_when=FIRST_COMPLETED)
                job = next(j for j in jobs if j.done())
            PASS_TIMES["waiting"] += time.time() - began
            room = jobs.pop(job)
            try:
                frames = job.result()
            except Exception as e:                      # noqa: BLE001
                let_pass.note()
                # One camera misbehaving must not take the pass down with it:
                # the room reports nothing, which already means "unknown", and
                # the rest are still counted.
                print(">> %s: could not be read (%s)" % (room.name, e))
                frames = {}
            del job                     # its frames go with the room's
            ask()
            say_news()
            began = time.time()
            if twin_watch is not None:      # the 3D's quick look gives way
                twin_watch.BUSY.set()
            after = not in_operations(datetime.now(PKT), hours)
            people, answered, keep, ac, why = examine(
                room, frames, model, imgsz, iou, ac_units, after_hours=after)
            if CLOSED is not None:
                try:
                    CLOSED.offer(room, keep, people, datetime.now(PKT))
                except Exception:                       # noqa: BLE001
                    let_pass.note()
                    pass                # a picture less, never a pass
            keep_ac_frames(room, frames, ac_units)
            try:
                room.flap_since, room.flaps_shut = FLAPS.step(
                    room.name, open_flaps(frames, room.name, ac_units or {},
                                          room.recorder), datetime.now(PKT))
                FLAPS.spent(room.name, datetime.now(PKT), bool(
                    answered and not people and ac != "on"
                    and room.flap_since is not None))
            except Exception:                           # noqa: BLE001
                let_pass.note()
                room.flap_since, room.flaps_shut = None, False
            if on_frame is not None and keep is not None:
                on_frame(room, keep)
            now = datetime.now(PKT)
            if evidence and people and evidence_worthy(now, hours):
                for name in keep_evidence(room, frames, model, imgsz, iou,
                                          evidence, now):
                    print(">> kept %s" % name)
                gone = prune_evidence(evidence)
                if gone:
                    print(">> and removed %d older than %d days"
                          % (gone, EVIDENCE_DAYS))
            out[room.name] = (people, answered, ac, why)
            frames, keep = None, None
            PASS_TIMES["counting"] += time.time() - began
            counted += 1
            if counted % BATCH and jobs:
                continue
            # 9 Dec: the 3D's quick look gives way to the pulse too
            # (progress_follow, face_sweep). Running beside them it made the
            # office-hour pass 10-14 min from 7 Dec, against ~5 before: the
            # time outside waiting and counting went from ~110 s to 340-510.
            try:
                if on_batch is not None:
                    try:
                        on_batch()
                    except Exception as e:              # noqa: BLE001
                        # A heartbeat that fails is reported at the pass's
                        # end; it must never take the pass down.
                        print(">> heartbeat during the pass failed: %s" % e)
            finally:
                if twin_watch is not None:
                    twin_watch.BUSY.clear()
                    # 23 Dec: its turn, which used to be the waiting
                    if TWIN_TURN and twin_watch.waiting():
                        time.sleep(TWIN_TURN)
    prune_ac_keep()
    write_still(rooms)
    return out


def save_snapshot(room, frame, model, folder=SNAPSHOT_DIR):
    """Keep one blurred still per room, overwritten each pass.

    Deliberately narrow. It is blurred with the same pass the alert snapshots
    use, so faces and screens are gone before it touches the disk; it is a
    still rather than a stream; only the rooms with a unit get one, because
    those are the ones somebody has a reason to look at before going home; it
    is overwritten rather than accumulated, so there is no archive of the
    building to lose; and it never goes near the database, which holds counts
    and nothing else by design.

    That design was reviewed. Pictures are a different kind of data from
    counts, so this stays off unless rooms.yaml turns it on.
    """
    os.makedirs(folder, exist_ok=True)
    safe = "".join(c if c.isalnum() else "_" for c in room.name)
    path = os.path.join(folder, "%s.jpg" % safe)
    temp = path + ".tmp"
    cv2.imwrite(temp, anonymize(frame, model))
    os.replace(temp, path)   # never leave a half-written picture to be read


def save_state(rooms, path, now):
    """Update this run's rooms in the state file, leaving the others alone.

    A run is often a subset -- one recorder, or one room, while something is
    being checked. Writing only that subset would drop every other room's
    empty-since time, so a quick --room check would silently reset the clocks
    on twenty-nine rooms it never looked at.
    """
    known = {}
    if os.path.exists(path):
        try:
            known = json.load(open(path)).get("rooms", {})
        except (ValueError, json.JSONDecodeError):
            pass
    for room in rooms:
        known[room.name] = {
            "status": room.status,
            "people": room.people,
            "empty_since": (room.empty_since.isoformat()
                            if room.empty_since else None),
            "ac_state": room.ac_state,
            "ac_on_since": (room.ac_on_since.isoformat()
                            if room.ac_on_since else None),
            "ac_units_on": room.ac_units_on,
            "blank": room.blank,
            "first_blank": (room.first_blank.isoformat()
                            if room.first_blank else None),
            "was_occupied": room.was_occupied,
        }
    payload = {"saved_at": now.isoformat(), "rooms": known}
    tmp = path + ".tmp"
    with open(tmp, "w") as fh:
        json.dump(payload, fh, indent=2)
    os.replace(tmp, path)          # never leave a half-written state file


def load_state(rooms, path, max_gap_minutes):
    """Pick up where the last run left off, but only if it stopped recently.

    An empty-since time is a claim that nobody has been in the room since then,
    and that claim is only as good as the watching behind it. If the loop was
    down for an hour, nobody knows what happened in that hour, and carrying the
    old time forward would let a room come back claiming it has been empty all
    along -- possibly straight past its threshold and into an alert about a
    period nothing was watching. So a long gap starts the clocks again.
    """
    if not os.path.exists(path):
        return
    try:
        payload = json.load(open(path))
        saved_at = datetime.fromisoformat(payload["saved_at"])
    except (ValueError, KeyError, json.JSONDecodeError):
        print(">> state file unreadable; starting fresh")
        return
    gap = (datetime.now(PKT) - saved_at).total_seconds() / 60.0
    if gap > max_gap_minutes:
        print(">> last run ended %.0f min ago; nobody was watching in between,"
              " so the empty clocks start again" % gap)
        return
    restored = 0
    for room in rooms:
        saved = payload["rooms"].get(room.name)
        if not saved:
            continue
        room.status = saved["status"]
        room.people = saved["people"]
        room.empty_since = (datetime.fromisoformat(saved["empty_since"])
                            if saved["empty_since"] else None)
        # .get, because a state file written before air conditioners were read
        # has no such key and should still load.
        room.ac_state = saved.get("ac_state")
        room.ac_on_since = (datetime.fromisoformat(saved["ac_on_since"])
                            if saved.get("ac_on_since") else None)
        room.ac_units_on = saved.get("ac_units_on")
        # 22 Dec: the hold too (Room.observe: one pass with nobody seen does
        # not empty a room). It was forgotten, so the first pass after a
        # restart emptied every room whose people it happened to miss: 23
        # rooms at 20:43, where a pass empties six or seven.
        room.blank = int(saved.get("blank") or 0)
        room.first_blank = (datetime.fromisoformat(saved["first_blank"])
                            if saved.get("first_blank") else None)
        room.was_occupied = bool(saved.get("was_occupied",
                                           saved["status"] == "occupied"))
        restored += 1
    print(">> carried %d room(s) over from %.0f min ago" % (restored, gap))


#: A pass takes 5-7 minutes, 15 at its slowest in 1,684 passes; one that
#: took longer than this slept in the middle (the machine on battery) and
#: holds pictures from before the sleep.
STALE_PASS_SECONDS = 30 * 60


def stale_pass(seconds):
    """True for a pass too long to be anything but a sleep inside it."""
    return seconds > STALE_PASS_SECONDS


# The weekly report (weekly_report.py, Shamroze 18 Nov): started from here
# once a week, Monday from nine, in a process of its own -- two weeks of
# rooms take a minute to add up, and a pass is not held up by it, nor the
# loop taken down if it fails. [week, when started]; tried again after
# WEEKLY_RETRY if the week's report still has not gone.
WEEKLY_STARTED = [None, 0.0]
WEEKLY_RETRY = 3 * 3600


def weekly_mail(now, started=WEEKLY_STARTED, clock=time.time, start=None):
    """Start this week's report if it is due. Returns the week started, or
    None."""
    import weekly_report
    week = weekly_report.due(now)
    if not week:
        return None
    if started[0] == week and clock() - started[1] < WEEKLY_RETRY:
        return None
    started[0], started[1] = week, clock()
    if start is None:
        import subprocess
        here = os.path.dirname(os.path.abspath(__file__))

        def start():
            log = open(os.path.join(here, "weekly_report.log"), "a")
            subprocess.Popen([sys.executable, "weekly_report.py", "--due"],
                             cwd=here, stdout=log, stderr=log)
    try:
        start()
        print(">> weekly report: started for %s" % week)
    except OSError as e:
        print(">> weekly report could not start: %s" % safe_error(e))
    return week


# The night's work (night_jobs.py; 25 Nov the desk check alone, Shamroze:
# "khud check karte raho, poori raat"; 1 Dec all of it -- faces to
# numbers, the day's gaps from the recordings, the desk check, the
# one-to-one names, the gate's evening -- so nobody has to run it): once a
# night, after DESK_MATCH_AFTER, in a process of its own, never inside a
# pass. night_jobs.py itself refuses to start beside a run under way.
DESK_MATCH_AFTER = "23:30"
DESK_MATCH_STARTED = {"day": None}


def desk_match_nightly(now, state=DESK_MATCH_STARTED, start=None):
    """Start `night_jobs.py <day>` once a day after DESK_MATCH_AFTER.
    Returns the day started, or None."""
    day = now.strftime("%Y-%m-%d")
    if now.strftime("%H:%M") < DESK_MATCH_AFTER or state["day"] == day:
        return None
    state["day"] = day
    if start is None:
        import subprocess
        here = os.path.dirname(os.path.abspath(__file__))

        def start():
            os.makedirs(os.path.join(here, "people"), exist_ok=True)
            log = open(os.path.join(here, "people", "night_jobs.out"), "a")
            subprocess.Popen([sys.executable, "night_jobs.py", day],
                             cwd=here, stdout=log, stderr=log)
    try:
        start()
        print(">> the night's work: started for %s" % day)
    except OSError as e:
        print(">> the night's work could not start: %s" % safe_error(e))
    return day


# 21 Dec: the gates' unknown faces were read again with the strong model only
# at night, so all day long "Seen today" and In / Out showed two thirds of
# the people (84 at 23:00 where a finished day has 105). The same job, for
# today alone, now runs by day too: a process of its own, below normal,
# never two at once, only the faces since the last run (gate_ada's cache).
# 22 Dec (Shamroze: "jaise jaise log aayen milate jao, dono campus"): from
# 08:00, every 20 minutes, the desks' own faces with it (gate_ada.desks_too)
GATE_NAMES_EVERY = 20 * 60
GATE_NAMES_HOURS = ("08:00", "23:00")
GATE_NAMES = {"at": 0.0, "proc": None}


def gate_names_today(now, state=GATE_NAMES, start=None, clock=time.time):
    """Start `gate_ada.py <today>` when it is due. True when started."""
    if not GATE_NAMES_HOURS[0] <= now.strftime("%H:%M") <= GATE_NAMES_HOURS[1] \
            or clock() - state["at"] < GATE_NAMES_EVERY:
        return False
    p = state.get("proc")
    if p is not None and p.poll() is None:
        return False                    # the last one is still at it
    state["at"] = clock()
    if start is None:
        import subprocess
        here = os.path.dirname(os.path.abspath(__file__))

        def start():
            if not os.path.exists(os.path.join(here, "people",
                                               "roster.csv")):
                return None             # no names on this machine
            low = getattr(subprocess, "BELOW_NORMAL_PRIORITY_CLASS", 0)
            with open(os.path.join(here, "people", "gate_ada.out"),
                      "w") as log:
                return subprocess.Popen(
                    [sys.executable, "gate_ada.py", now.strftime("%Y-%m-%d"),
                     "--threads", "3", "--seats"],
                    cwd=here, stdout=log, stderr=log, creationflags=low)
    try:
        state["proc"] = start()
    except OSError as e:
        print(">> the gates' names could not start: %s" % safe_error(e))
        return False
    return True


# 22 Dec: which rooms' lights burned at night with nobody in (lights.py, from
# the frames kept for the ACs), judged once each morning after 07:00 in a
# process of its own (about half a minute, below normal), for the Office use
# tab. Tried again half an hour later if it failed.
LIGHTS_EVERY = 1800
LIGHTS = {"at": 0.0, "proc": None}


def lights_morning(now, state=LIGHTS, start=None, clock=time.time, due=None):
    """Start `lights.py --publish` while last night is not judged yet. True
    when started."""
    p = state.get("proc")
    if clock() - state["at"] < LIGHTS_EVERY or (
            p is not None and p.poll() is None):
        return False
    if due is None:
        import lights
        due = lights.due
    if not due(now):
        return False
    state["at"] = clock()
    if start is None:
        import subprocess
        here = os.path.dirname(os.path.abspath(__file__))

        def start():
            low = getattr(subprocess, "BELOW_NORMAL_PRIORITY_CLASS", 0)
            os.makedirs(os.path.join(here, "progress"), exist_ok=True)
            with open(os.path.join(here, "progress", "lights.out"),
                      "w") as log:
                return subprocess.Popen(
                    [sys.executable, "lights.py", "--publish"],
                    cwd=here, stdout=log, stderr=log, creationflags=low)
    state["proc"] = start()
    return True


# What the loop does between two passes, a line for every step that took
# STEP_LEAST s or more: time, step, seconds (this machine only). On 22 Dec it
# had grown to twenty minutes, and only the holes in cycles.csv said so.
STEPS_LOG = "steps.csv"
STEP_LEAST = 5.0


def timed(what, work, path=None, clock=time.time):
    """work(), and its line in STEPS_LOG when it was slow."""
    t = clock()
    try:
        return work()
    finally:
        s = clock() - t
        if s >= STEP_LEAST:
            path = path or STEPS_LOG
            try:
                new = not os.path.exists(path)
                with open(path, "a", encoding="utf-8") as fh:
                    if new:
                        fh.write("time,step,seconds\n")
                    fh.write("%s,%s,%.0f\n" % (datetime.now(PKT).strftime(
                        "%Y-%m-%d %H:%M:%S"), what, s))
            except OSError:
                pass


CYCLE_LOG = "cycles.csv"
CYCLE_HEADER = ("time,cycle,seconds,rooms,occupied,empty,unknown,"
                "waiting_s,counting_s")


def log_cycle(rooms, now, cycle, seconds, path=CYCLE_LOG):
    """One line a pass: when, how long, and how the rooms came out.

    "Walk into a room and the page says so" is only as quick as one pass
    over every camera, and that number was only ever on the console, gone
    when the window closed. Written down, it can be looked at later -- and
    sent -- without anybody having watched the window.
    """
    try:
        if os.path.exists(path):
            with open(path, encoding="utf-8") as fh:
                head = fh.readline().strip()
            if head != CYCLE_HEADER:
                # Written before the columns changed (12 Nov added where the
                # time goes): kept beside it, not mixed into one table.
                os.replace(path, path.replace(".csv", "_before_%s.csv"
                                              % now.strftime("%Y%m%d_%H%M")))
        new = not os.path.exists(path)
        with open(path, "a", encoding="utf-8") as fh:
            if new:
                fh.write(CYCLE_HEADER + "\n")
            states = [r.status for r in rooms]
            fh.write("%s,%d,%.0f,%d,%d,%d,%d,%.0f,%.0f\n" % (
                now.strftime("%Y-%m-%d %H:%M:%S"), cycle, seconds, len(rooms),
                states.count("occupied"), states.count("empty"),
                states.count("unknown"), PASS_TIMES["waiting"],
                PASS_TIMES["counting"]))
    except OSError:
        pass        # a log that cannot be written must not stop the loop


def report(rooms, now, cycle, seconds, hours=None):
    print("\n>> cycle %d  %s  (%.0fs: %.0fs waiting on cameras, %.0fs "
          "counting, %.0fs following and faces)  %s"
          % (cycle, now.strftime("%H:%M:%S"), seconds, PASS_TIMES["waiting"],
             PASS_TIMES["counting"], PASS_TIMES.get("pulse", 0.0),
             describe(now, hours)))
    for room in sorted(rooms, key=lambda r: (r.status != "unknown", r.name)):
        flag = "  "
        if room.due_for_check(now, hours):
            flag = "!!"
        elif room.status == "unknown":
            flag = " ?"
        air = {"on": "AC on ", "off": "AC off"}.get(room.ac_state, "      ")
        print("   %s %-9s %-26s %s  %s"
              % (flag, room.status, room.name[:26], air, room.detail))
    due = [r for r in rooms if r.due_for_check(now, hours)]
    if due:
        print(">> %d room(s) worth checking: %s"
              % (len(due), ", ".join(r.name for r in due)))
    for name in sorted(n for n in _health if recorder_is_down(n)):
        off = sum(1 for r in rooms if any(k[0] == name for k in r.cameras))
        print("!! %s off the network since %s -- %d room(s) unknown"
              % (name, datetime.fromtimestamp(_health[name]["since"], PKT)
                 .strftime("%H:%M"), off))


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--config", default="rooms.yaml")
    ap.add_argument("--recorder", action="append",
                    help="only this recorder (repeatable)")
    ap.add_argument("--room", action="append",
                    help="only this room (repeatable)")
    ap.add_argument("--once", action="store_true", help="one cycle, then stop")
    ap.add_argument("--imgsz", type=int, default=DETECT_SIZE,
                    help="detector input size (default %d); lower is faster"
                         % DETECT_SIZE)
    ap.add_argument("--iou", type=float, default=DETECT_IOU,
                    help="box overlap allowed (default %s); lower merges"
                         " duplicates" % DETECT_IOU)
    ap.add_argument("--timeout", type=float, default=5.0,
                    help="seconds to wait for a frame (default 5)")
    ap.add_argument("--workers", type=int, default=WORKERS,
                    help="cameras waited on at once (default %d); lower this"
                         " if a recorder starts refusing" % WORKERS)
    ap.add_argument("--per-recorder", type=int, default=PER_RECORDER,
                    help="of those, how many on one recorder (default %d)"
                         % PER_RECORDER)
    ap.add_argument("--min-cycle", type=float, default=60.0,
                    help="shortest gap between cycles, seconds (default 60)")
    ap.add_argument("--state", default=STATE_FILE)
    ap.add_argument("--no-db", action="store_true",
                    help="watch and print, but record nothing")
    ap.add_argument("--alerts", action="store_true",
                    help="email when a room is empty past its threshold."
                         " Without it the loop prints what it would have"
                         " sent and sends nothing")
    ap.add_argument("--evidence", nargs="?", const="evidence", default=None,
                    metavar="DIR",
                    help="outside working hours, save a frame of anyone"
                         " counted, boxes and scores drawn on (default"
                         " evidence/). For catching a room that reports a"
                         " person at three in the morning. NOT blurred, and"
                         " kept for %d days or %d pictures, whichever comes"
                         " first: keep the folder on this machine"
                         % (EVIDENCE_DAYS, EVIDENCE_KEEP))
    args = ap.parse_args()

    load_dotenv()
    recorders, rooms = load_rooms(args.config, args.recorder, args.room)

    if args.no_db:
        print(">> --no-db: nothing will be recorded")
    else:
        verify_database()

    used = {rec for r in rooms for rec, _ in r.cameras}
    for key in used:
        if key not in recorders:
            sys.exit("rooms.yaml has rooms on recorder %r but no such recorder"
                     % key)
        user, password = recorder_login(key, recorders[key])
        recorders[key]["user"], recorders[key]["password"] = user, password
    set_gates(recorders, args.per_recorder)
    # A recorder already off the network is set aside before the first pass
    # (one TCP connect each, at once: about a second in all)
    with ThreadPoolExecutor(max_workers=max(1, len(used))) as pool:
        for key in used:
            pool.submit(note_open_failed, key, recorders[key])
    say_news()
    if entrance_watch is not None and not args.once:
        started = entrance_watch.start(recorders, build_url)
        if started:
            print(">> watching %d turnstile camera(s) for faces (people/"
                  "entrance/)" % started)
    # everybody over each gate's line, no names (gate_count.py, 21 Dec);
    # threads of their own, guarded: they can never stop a pass
    if not args.once:
        try:
            import gate_count
            started = gate_count.start(recorders, build_url,
                                       None if args.no_db else connect)
            if started:
                print(">> counting people in and out at %d gate(s) (people/"
                      "gate/)" % started)
        except Exception as e:                              # noqa: BLE001
            print(">> gate counter: %s" % safe_error(e))

    ac_units = load_units()
    calibrated = check_ac_units(ac_units, rooms)
    if calibrated:
        print(">> %d room(s) have a calibrated air conditioner; the rest"
              " report its state as unknown" % calibrated)
    else:
        print(">> no air conditioner is calibrated yet, so every unit's state"
              " stays unknown. To calibrate one:"
              " python calibrate_room.py --help")

    muted = 0
    for room in rooms:
        for key in room.ignore:
            if key not in room.cameras:
                fail_config("%s has an ignore zone on %s channel %d, which is"
                            " not one of its cameras (%s). Nothing would ever"
                            " be filtered."
                            % (room.name, key[0], key[1], spell_cameras(room)))
        muted += sum(len(b) for b in room.ignore.values())
    if muted:
        print(">> %d ignore zone(s) in place: detections that sit inside one"
              " are known false people and are not counted" % muted)
    strict = [r for r in rooms if r.conf or r.conf_after_hours]
    if strict:
        print(">> %d room(s) use their own confidence: %s"
              % (len(strict), ", ".join(
                  "%s %s" % (r.name, " / ".join(
                      bit for bit in (
                          ("%.2f" % r.conf) if r.conf else "",
                          ("%s after hours" % bar_text(r.conf_after_hours))
                          if r.conf_after_hours else "") if bit))
                  for r in strict)))

    # 3 Dec: only a unit a camera SEES running in an empty room, and a second
    # mail when the camera sees it off -- the loop closed
    alerter = Alerter(send=args.alerts, seen_only=True)
    if args.alerts:
        # 22 Dec: a restart says nothing twice
        n = alerter.take_back(SAID_FILE, datetime.now(PKT))
        if n:
            print(">> %d room(s) already told about are not told again" % n)
    # 5 Dec: a recorder silent for SILENT_MINUTES is mailed about, once
    watch = RecorderWatch()
    cams_per = {}
    for r in rooms:
        for rec_name, ch in r.cameras:
            cams_per.setdefault(rec_name, set()).add(ch)
    cams_per = {k: len(v) for k, v in cams_per.items()}
    if args.alerts:
        if not configured():
            fail_config("--alerts needs %s in .env. SENDER_EMAIL is the"
                        " account that sends, APP_PASSWORD is a Google app"
                        " password for it (not the account password), and"
                        " ALERT_TO is who receives -- several addresses"
                        " separated by commas." % why_not_configured())
        print(">> alerts ON: mail goes to %s"
              % ", ".join(__import__("alerts").recipients()))
    else:
        print(">> alerts off. The loop will print what it would have sent;"
              " add --alerts to send it")

    hours = yaml.safe_load(open(args.config)).get("hours")
    print(">> %s" % describe(datetime.now(PKT), hours))
    # 17 Dec: the night's alert with pictures (night_mail); without it the
    # plain mail goes as before
    try:
        night_setup = night_mail.load(args.config)
        # 23 Dec: one more word as the peak begins about a room told of by day
        # and still running. Off until Shamroze says yes (PEAK_REMINDER=1 in
        # .env): it is a message he has not asked for
        if os.getenv("PEAK_REMINDER") == "1":
            alerter.evening = night_mail.window_start(
                night_setup["assumptions"])
        if args.alerts:
            print(">> night alerts (%s-10:00) with pictures to %s" % (
                night_setup["assumptions"].get("peak_start", "18:30"),
                ", ".join(night_mail.recipients())))
    except Exception as e:                                  # noqa: BLE001
        night_setup = None
        print(">> night picture mail off: %s" % safe_error(e))
    import ac_view
    ac_view_step = ac_view.Step()
    # 22 Dec (Shamroze: "camera se tasveer bhi aani chahiye"): each room once
    # it has emptied for the evening, blurred (closed_view.py)
    global CLOSED
    import closed_view
    come_back.load(today=datetime.now(PKT).strftime("%Y-%m-%d"))
    CLOSED = None if args.once else closed_view.Keeper(lambda: {
        r for c in ((come_back.TABLE or {}).get("closing") or {}).values()
        for r in c["rooms"]})
    # 22 Dec: the AC remotes (ir_control.py). Without an ir_rooms.yaml it does
    # nothing at all; without IR_LIVE=1 in .env it only says what it would do.
    import ir_control
    ir_step = None if args.once else ir_control.Step(args.config)

    snapshots = bool(yaml.safe_load(open(args.config))
                     .get("snapshots", {}).get("enabled", False))
    if snapshots:
        print(">> snapshots on: one blurred still per air-conditioned room,"
              " in %s/, overwritten each pass" % SNAPSHOT_DIR)

    cameras = sum(len(r.cameras) for r in rooms)
    print(">> %d rooms, %d cameras, %d recorder(s): %s"
          % (len(rooms), cameras, len(used), ", ".join(sorted(used))))
    watched = [r for r in rooms if r.watched_for_waste]
    print(">> %d room(s) can raise an air-conditioner check; the rest are"
          " counted but never alert" % len(watched))

    # Two Windows habits that stop this loop without stopping the process,
    # and without saying anything. Both are turned off for this console and
    # this process only.
    if no_quick_edit():
        print(">> click-to-select is off in this window; a stray click"
              " cannot freeze the loop now")
    if not args.once and stay_awake():
        print(">> asked Windows not to idle-sleep while this runs (a closed"
              " lid or a chosen Sleep will still stop it)")

    # 22 Dec: on the laptop's graphics where it can be (people_finder)
    import people_finder
    model = people_finder.load(DETECTOR)
    print(">> people found by: %s" % type(model).__name__)

    load_state(rooms, args.state, max_gap_minutes=max(10.0,
                                                      args.min_cycle / 60 * 3))
    kept = load_still_state(rooms)
    if kept:
        print(">> took back the movement check's clocks for %d camera(s) from"
              " the last run: furniture already set aside stays aside" % kept)

    def keeper(room, frame):
        if room.ac in ("visible", "hidden"):
            save_snapshot(room, frame, model)

    keeper = keeper if snapshots else None

    cycle = 0
    # Sweep on the first pass rather than a day in: a machine restarted daily
    # would otherwise never reach the interval and never delete anything.
    last_sweep = 0.0

    def grab_one(room, key):
        # One camera of a room, through the same gates and private hours
        # as the pass (fetch), for progress_follow.
        return fetch(SimpleNamespace(name=room.name, cameras=[key],
                                     private=room.private,
                                     stream=room.stream),
                     recorders, args.timeout).get(key)

    def look_again(room, key, wide):
        # Counted as examine() counts it, but only handed to progress_track:
        # the room's own count and its seat notes are the pass's.
        after = not in_operations(datetime.now(PKT), hours)
        boxes = detect(wide, model, room, key, conf=room.conf_for(after, key),
                       imgsz=args.imgsz, iou=args.iou, after_hours=after)
        counted = [b for b in boxes if not ignored(b, room.ignore.get(key), getattr(room, "keep", {}).get(key))]
        progress_track.observe(room.name, key, wide, counted, model)

    def grab_main(room, key):
        # One camera at full size, through the same gates and private hours
        # as the pass (fetch), for face_sweep.
        return fetch(SimpleNamespace(name=room.name, cameras=[key],
                                     private=room.private, stream="main"),
                     recorders, args.timeout).get(key)

    def look_faces(room, key, big):
        # People in the full-size picture; the pass's zones and seats are
        # in its own pixels, so scaled. Only cctv_faces hears of them: the
        # room's count and its seat notes are the pass's.
        s = face_sweep.scale_to(key, big)
        if s is None or cctv_faces is None:
            return
        after = not in_operations(datetime.now(PKT), hours)
        boxes = people_boxes(big, model, conf=room.conf_for(after, key),
                             imgsz=args.imgsz, iou=args.iou)
        zones = room.ignore.get(key)
        keep_ = getattr(room, "keep", {}).get(key)
        counted = [b for b in boxes if not ignored(
            (b[0] * s[0], b[1] * s[1], b[2] * s[0], b[3] * s[1]) + tuple(b[4:]),
            zones, keep_)]
        spots = []
        if progress_track is not None:
            day = datetime.now(PKT).strftime("%Y-%m-%d")
            spots = [(x / s[0], y / s[1]) for x, y in
                     progress_track.regular_seats(day).get(
                         (key[0], int(key[1]))) or []]
        cctv_faces.observe(room.name, key, big, counted, spots=spots)

    if water_tank is not None and not args.once:
        # The water tank (9 Dec): its own thread, a reading a minute, mails
        # (low / full / pump / night drop / silent) only with --alerts
        if water_tank.start(send=args.alerts) is not None:
            print(">> water tank: reading %s every minute (tank/)"
                  % water_tank.url())

    if twin_watch is not None and not args.once:
        # The 3D's own quick look (7 Dec): 140-H's 3D places' cameras round
        # and round in office hours, so the 3D is a minute or two behind
        # its cameras rather than a pass. A model of its own (one model is
        # not safe on two threads); counted as the pass counts.
        def twin_count(m, room, key, frame):
            after = not in_operations(datetime.now(PKT), hours)
            boxes = detect(frame, m, room, key, conf=room.conf_for(after, key),
                           imgsz=args.imgsz, iou=args.iou, after_hours=after)
            return [b for b in boxes if not ignored(
                b, room.ignore.get(key), getattr(room, "keep", {}).get(key))]

        def twin_usable(rec):
            seen = _pictured.get(rec)
            return (seen is not None and time.time() - seen <
                    twin_watch.PICTURED_WITHIN and not recorder_is_down(rec))

        tw = twin_watch.start(
            rooms, grab_one, twin_count,
            lambda: people_finder.load(DETECTOR),
            lambda: in_operations(datetime.now(PKT), hours), twin_usable,
            connect=None if args.no_db else connect,
            # the 3D's Camera view: these rooms' newest pictures, this
            # laptop only (frames/twin_live/)
            photos=twin_watch.photo_cameras())
        if tw is not None:
            print(">> the 3D's quick look: %d camera(s) of %d place(s), in"
                  " office hours (progress/twin_live.json)"
                  % (len(tw.todo), len(tw.plist)))

    def beat_due():
        # The heartbeat, at most once a HEARTBEAT_SECONDS, from inside the
        # pass as well as after it. A pass takes about four minutes, and a
        # beat only at its end had the page saying "silent for 3 min" every
        # cycle while the loop was hard at work (12 Nov). Since 21 Dec a
        # thread beats too (beat_on_the_side), as long as this is called.
        MOVED_AT[0] = time.time()
        if not args.no_db:
            beat_if_due()

    MOVED_AT[0] = time.time()
    if not args.no_db and not args.once:
        beat_on_the_side()

    def pulse():
        beat_due()
        if not pulse_allowed():
            return
        began = time.time()
        if progress_follow is not None and progress_track is not None:
            # Never raises; does nothing without progress.yaml, or out of
            # its hours.
            progress_follow.step(rooms, recorders, grab_one, look_again,
                                 muffle=muffled,
                                 up=lambda rec: not recorder_is_down(rec))
        if face_sweep is not None and cctv_faces is not None:
            # Never raises; in office hours, a few cameras a minute.
            face_sweep.step(rooms,
                            lambda r, rec: wants_main(r, recorders[rec]),
                            grab_main, look_faces, muffle=muffled)
        PASS_TIMES["pulse"] += time.time() - began
    # A cycle that throws used to end the process, and with it the night. A
    # recorder rebooting, a switch dropping a packet, the database refusing a
    # connection for ten seconds -- any of them was the whole building
    # unrecorded until somebody noticed the window had closed. None of those
    # is a reason to stop watching; they are reasons to wait and look again.
    # Configuration errors still exit, because they are caught before the
    # loop and restarting cannot fix them.
    trouble, wait = 0, RETRY_SECONDS
    while True:
        try:
            cycle += 1
            started = time.time()
            verify_cards(recorders, used)
            readings = sweep(rooms, recorders, model, args.imgsz, args.iou,
                             args.timeout, ac_units, args.workers, keeper,
                             args.evidence, hours, on_batch=pulse)
            now = datetime.now(PKT)
            if stale_pass(time.time() - started):
                # The laptop slept in the middle of the pass (17-18 Nov:
                # on battery, 19:54 to 10:33). Its pictures are from
                # before the sleep; written now they would be last night's
                # rooms and ACs under this morning's time. Throw it away
                # and look again.
                print(">> this pass took %.0f min -- the machine slept in"
                      " it; its pictures are old, so nothing is written"
                      % ((time.time() - started) / 60))
                continue
            for room in rooms:
                people, answered, ac, why = readings[room.name]
                room.observe(people, answered, now, ac, why)
            elapsed = time.time() - started
            report(rooms, now, cycle, elapsed, hours)
            log_cycle(rooms, now, cycle, elapsed)
            save_state(rooms, args.state, now)
            FLAPS.keep()
            save_still_state(rooms, now=now)
            if ir_step:
                try:
                    said = timed("AC remotes",
                                 lambda: ir_step(rooms, now, hours))
                    if said:
                        print(">> AC remotes:\n" + said)
                        if args.alerts and ir_step.live:
                            deliver("AC remotes", said, brief=said)
                except Exception as e:                      # noqa: BLE001
                    print(">> AC remotes: %s" % safe_error(e))
            # 21 Dec (Shamroze: "view ... to verify", "phone par bhi
            # (blur)"): each act-now room's blurred picture for the Today
            # tab; guarded, it can never stop a pass
            if night_setup:
                try:
                    timed("AC view pictures", lambda: ac_view_step(
                        rooms, now, ac_units, night_setup,
                        lambda f, keep=(): anonymize(f, model, keep=keep),
                        None if args.no_db else connect))
                except Exception as e:                      # noqa: BLE001
                    print(">> AC view pictures: %s" % safe_error(e))
            if CLOSED is not None:
                try:
                    timed("emptied rooms' pictures", lambda: CLOSED.step(
                        rooms, now, lambda f: anonymize(f, model),
                        None if args.no_db else connect))
                except Exception as e:                      # noqa: BLE001
                    print(">> emptied rooms' pictures: %s" % safe_error(e))

            if not args.no_db:
                changed = [r for r in rooms if r.state() != r.recorded]
                if record([(now, r.recorder, r.name, r.status, r.people,
                            r.empty_since, r.ac_state, r.ac_units_on)
                           for r in changed]):
                    # Only once the insert has landed. Marking them recorded on a
                    # failed write would drop the change silently, and the next
                    # cycle, seeing no difference, would never write it either:
                    # the room would simply go missing from its own history.
                    for room in changed:
                        room.recorded = room.state()
                    if changed:
                        print(">> recorded %d change(s)" % len(changed))
                pulse()
                if (time.time() - last_sweep >= RETENTION_SECONDS
                        and prune_old_rows()):
                    last_sweep = time.time()

            come_back.load(today=now.strftime("%Y-%m-%d"))
            worth = alerter.consider(rooms, now, hours)
            if worth:
                subject, body = compose(worth, now, hours)
                pictures, to = None, None
                short = alerts.brief(worth, now)
                # 17 Dec (Shamroze): from the evening's peak to 10:00 the
                # mail carries each room's picture, its cost an hour and the
                # saving by morning, to NIGHT_ALERT_TO as well (night_mail)
                try:
                    if night_setup and night_mail.in_window(
                            now, night_setup.get("assumptions")):
                        subject, body, pictures = night_mail.compose(
                            worth, now, ac_units, night_setup,
                            blur=lambda f, keep=(): anonymize(f, model, keep=keep))
                        to = night_mail.recipients()
                        short = night_mail.brief(worth, now, night_setup)
                except Exception as e:                      # noqa: BLE001
                    # the plain mail still goes
                    print(">> night picture mail could not be made: %s"
                          % safe_error(e))
                    subject, body = compose(worth, now, hours)
                    pictures, to = None, None
                    short = alerts.brief(worth, now)
                if args.alerts:
                    try:
                        sent_to = deliver(subject, body, to=to,
                                          pictures=pictures, brief=short)
                        print(">> alert sent to %d address(es): %s"
                              % (sent_to, subject))
                    except Exception as e:                  # noqa: BLE001
                        # A mail server refusing is not a reason to stop
                        # watching the building. It is a reason to say so and
                        # to let the room be mentioned again, rather than
                        # marking it told when nobody was told.
                        print(">> COULD NOT SEND ALERT: %s" % safe_error(e))
                        alerter.unsaid(worth)
                    else:
                        log_said(worth, now)
                else:
                    print(">> would have sent: %s" % subject)
                    for line in body.splitlines()[2:2 + len(worth)]:
                        print("   %s" % line)
            done = alerter.closed(rooms, now)
            if done:
                log_closed(done, now)
                subject, body = compose_closed(done, now)
                if args.alerts:
                    try:
                        deliver(subject, body, brief=alerts.brief_closed(done))
                        print(">> sent: %s" % subject)
                    except Exception as e:                  # noqa: BLE001
                        print(">> COULD NOT SEND: %s" % safe_error(e))
                else:
                    print(">> would have sent: %s" % subject)
            if args.alerts:
                alerter.keep(SAID_FILE)
            gone, back = watch.step(used)
            told = compose_recorders(gone, back, recorders, cams_per,
                                     time.time())
            if told:
                subject, body = told
                if args.alerts:
                    try:
                        deliver(subject, body, brief=brief_recorders(
                            gone, back, recorders, cams_per))
                        print(">> sent: %s" % subject)
                    except Exception as e:                  # noqa: BLE001
                        print(">> COULD NOT SEND: %s" % safe_error(e))
                        watch.forget(gone)      # said next pass instead
                else:
                    print(">> would have sent: %s" % subject)

            # C: kept from filling (disk_guard, 17 Dec: it had filled to 0 MB
            # unnoticed): leftovers removed when low, a mail when still low.
            try:
                import disk_guard
                disk_told = disk_guard.step()
                if disk_told:
                    if args.alerts:
                        deliver(*disk_told, brief=":warning: *%s*"
                                % disk_told[0])
                        print(">> sent: %s" % disk_told[0])
                    else:
                        print(">> would have sent: %s" % disk_told[0])
            except Exception as e:                          # noqa: BLE001
                print(">> disk guard: %s" % safe_error(e))

            if not args.no_db:
                try:
                    weekly_mail(now)
                except Exception as e:                      # noqa: BLE001
                    print(">> weekly report: %s" % safe_error(e))
                if args.alerts:
                    try:
                        empty_hours.start_if_due(now)
                    except Exception:                       # noqa: BLE001
                        let_pass.note()
                # Progress's numbers for the hosted page (23 Nov), every ten
                # minutes; never a name or a picture. Guarded like the mail:
                # a failure here is reported, never a stopped loop.
                if progress_track is not None:
                    try:
                        timed("the board and the hosted page", lambda:
                              progress_track.publish(connect))
                    except Exception as e:                  # noqa: BLE001
                        print(">> progress numbers: %s" % safe_error(e))
                    beat_due()      # 21 Dec: these two took 8 min on the
                    #                 first pass, and the page said "silent"
                # Every desk's days (progress/desks.csv) worked out again,
                # at most hourly (desk_watch.rebuild; ~40 s): the Progress
                # tab's "Every desk" stays within the hour.
                if desk_watch is not None:
                    try:
                        timed("every desk", lambda: desk_watch.rebuild())
                    except Exception as e:                  # noqa: BLE001
                        print(">> every desk: %s" % safe_error(e))
                    beat_due()
                gate_names_today(now)
                try:
                    lights_morning(now)
                except Exception as e:                      # noqa: BLE001
                    print(">> lights left on: %s" % safe_error(e))
                try:
                    timed("desk check", lambda: desk_match_nightly(now))
                except Exception as e:                      # noqa: BLE001
                    print(">> desk check: %s" % safe_error(e))

            if args.once:
                return
            spare = args.min_cycle - elapsed
            if spare > 0:
                # 9 Dec: nothing of the pass runs while it sleeps -- the 3D's
                # quick look counts without resting (twin_watch.IDLE)
                if twin_watch is not None:
                    twin_watch.IDLE.set()
                try:
                    time.sleep(spare)
                finally:
                    if twin_watch is not None:
                        twin_watch.IDLE.clear()


        except KeyboardInterrupt:
            raise
        except SystemExit:
            raise
        except Exception as e:                      # noqa: BLE001
            trouble += 1
            print("\n>> CYCLE %d FAILED (%s). Waiting %ds, then looking"
                  " again. This is failure %d in a row."
                  % (cycle, safe_error(e), wait, trouble))
            traceback.print_exc()
            if args.once:
                return 1          # a crash, not a misconfiguration
            time.sleep(wait)
            wait = min(wait * 2, RETRY_CEILING)
            continue
        trouble, wait = 0, RETRY_SECONDS


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        print("\n>> stopped by hand. Nothing is watching the rooms now.")
        sys.exit(0)
    finally:
        # Hand the sleep timer back. Leaving a machine unable to sleep
        # because a loop exited badly is somebody else's problem later.
        stay_awake(False)
