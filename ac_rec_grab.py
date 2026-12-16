"""Frames from a recorder's recording (playback, read only; one login try,
one session at a time) of one channel over a window, for calibrating an AC
from a clean switch. Local only: frames/ac_rec/<rec>_ch<ch>/<day>_<HHMMSS>.jpg
usage: rec_grab.py <room> <rec> <ch> <YYYY-MM-DD> <HH:MM> <HH:MM> <step_s>"""
import os, sys, time
from datetime import datetime, timedelta
sys.path.insert(0, r"C:\hfm_energy_project"); os.chdir(r"C:\hfm_energy_project")
import cv2
from dotenv import load_dotenv
import room_loop as rl
import replay_day as rd
load_dotenv(".env")
room, rec, ch, day, a, b, step = sys.argv[1:8]
ch, step = int(ch), int(step)
recs, rooms = rl.load_rooms("rooms.yaml", None, [room])
r = recs[rec]
user, password = rl.recorder_login(rec, r)      # one try; SystemExit if refused
out = os.path.join("frames", "ac_rec", "%s_ch%02d" % (rec, ch)); os.makedirs(out, exist_ok=True)
t = datetime.strptime(day + " " + a, "%Y-%m-%d %H:%M")
end = datetime.strptime(day + " " + b, "%Y-%m-%d %H:%M")
got = miss = 0
while t <= end:
    fn = os.path.join(out, "%s_%s.jpg" % (day, t.strftime("%H%M%S")))
    if not os.path.exists(fn):
        cap = cv2.VideoCapture(rd.playback_url(r, ch, t, user, password), cv2.CAP_FFMPEG)
        frame, t0 = None, time.time()
        if not cap.isOpened():
            print("playback refused at", t, "-- stopping (never retried)"); break
        while time.time() - t0 < 12:
            ok, f = cap.read()
            if ok and f is not None:
                frame = f; break
        cap.release()
        if frame is None:
            miss += 1
        else:
            cv2.imwrite(fn, rl.widen(frame)); got += 1
    t += timedelta(seconds=step)
print("got", got, "missed", miss, "->", out)
