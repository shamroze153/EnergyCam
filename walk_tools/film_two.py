"""The games' second film (24 Dec 2026): a voice tells it (story.wav, made first and said yes to), the pictures follow it. People are
shapes against a light, on a stage of our own (film_stage.js): nobody in it is anybody, and nothing in it was filmed by a camera.

    python walk_tools/film_two.py shoot <folder> [scene ...]          the stage's pictures (needs preview.py or light.py; TWIN_PORT)
    python walk_tools/film_two.py make <folder> <story.wav> <out.mp4>  put together; PART=a:b those pictures alone, LOOK=15 a sheet instead
The clips of the games and of the building from outside are games_film.py's, in the same folder.
"""
import os, sys, time
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, os.path.join(HERE, "walk_tools"))
import games_film as G
FPS, W, H = 30, 1080, 1920
# scene: seconds, steps a picture (one over the other, as a shutter has it)
STAGE = {"sweep": (4.7, 3), "stand": (14.0, 1), "chat": (5.8, 2), "two": (8.0, 1), "homes": (2.0, 2), "boy": (5.6, 1), "cars": (3.7, 4), "juicer": (9.4, 1), "line": (8.3, 1), "chair": (4.2, 2)}


def shoot(out, names):
    from playwright.sync_api import sync_playwright
    t0 = time.time(); own = open(os.path.join(HERE, "walk_tools", "film_stage.js"), encoding="utf-8").read(); errs = []
    p = sync_playwright().start(); b = p.chromium.launch(channel="msedge", args=["--use-angle=d3d11", "--enable-gpu"]); pg = b.new_context(viewport={"width": G.VW, "height": G.VH}, device_scale_factor=G.DPR).new_page()
    pg.route("**/games/fix.js*", lambda r: r.fulfill(body=own, content_type="text/javascript")); pg.on("pageerror", lambda e: errs.append(str(e)[:200]))
    pg.goto("http://127.0.0.1:%s/" % os.environ.get("TWIN_PORT", "8702"), wait_until="load"); pg.wait_for_function("window.__rooms && window.twinWalk && window.officeGames && window.twinWalk.folk && window.twinWalk.folk.ready()", timeout=90000)
    pg.evaluate("window.officeGames.open()"); pg.wait_for_function("window.officeGames.film"); pg.evaluate(G.BLUR.replace("n => {", "(n, m) => {").replace("i < 4", "i < m").replace("1 / 120", "1 / 30 / m"))
    for n in names:
        secs, m = STAGE[n]; d = os.path.join(out, n); os.makedirs(d, exist_ok=True); [os.remove(os.path.join(d, x)) for x in os.listdir(d)]
        pg.evaluate("n => { window.filmScene = n; return window.officeGames.film('fix', 1, {seed: 5, hud: false}); }", n); pg.evaluate("r => window.twinScene.R.setPixelRatio(r)", G.DPR); pg.evaluate("() => { for (let i = 0; i < 30; i++) window.officeGames.step(1 / 30); }")
        for i in range(int(secs * FPS)): pg.evaluate("m => window.filmFrame(0, m)", m); pg.screenshot(path=os.path.join(d, "%04d.jpg" % i), type="jpeg", quality=93)
        print(n, "%.0f s" % (time.time() - t0), errs[:2] or "", flush=True)
    sys.stdout.flush(); os._exit(0)


# ---------------------------------------------------------------- the cut. Every time is where the voice says it (story.json, and its silences)
LEN = 89.2
# scene, from, to, its first picture, how fast, pictures it is dissolved in over (0: a hard cut), what it opens with
CUT = [("sweep", 0, 4.2, 0, 1, 0, ""), ("stand", 4.2, 18.18, 0, 1, 12, ""), ("chat", 18.18, 23.5, 0, 1, 0, "hit"), ("two", 23.5, 31.47, 0, 1, 10, ""), ("homes", 31.47, 33.0, 0, 1, 0, "hit"), ("boy", 33.0, 38.53, 0, 1, 10, ""),
       ("cars", 38.53, 41.75, 0, 1, 0, "hit"), ("juicer", 41.75, 51.0, 0, 1, 6, ""), ("open", 51.0, 54.3, 50, 1, 8, ""), ("pitch", 54.3, 60.6, 14, 1, 6, ""), ("early", 60.6, 63.5, 25, .6, 4, ""), ("unicorn", 63.5, 66.1, 10, 1, 0, "zoom"),
       ("line", 66.1, 73.9, 0, 1, 12, ""), ("chair", 73.9, 77.75, 0, 1, 14, ""), ("cricket", 77.75, 79.45, 14, 1, 0, "zoom"), ("chai", 79.45, 80.35, 20, 1, 0, "zoom"), ("jinn", 80.35, 81.85, 16, 1, 0, "zoom"), ("end", 81.85, 89.2, 0, .81, 10, "")]
# from, to, kind, where from the top, words ("$n": counted up to n). Kind: cap (over a dark picture), ink (over the lit wall), hit, num, title, sub
A, B = 168, 290
SAY = [(1.06, 2.75, "cap", A, "He used to sweep"), (1.45, 2.75, "cap", B, "the floor…"), (2.86, 4.3, "cap", A, "of a grocery shop."),
       (4.88, 6.9, "ink", A, "Today, he is standing"), (6.0, 6.9, "ink", B, "in front of you."), (7.02, 7.98, "ink", A, "He has an app."), (8.06, 9.35, "ink", A, "It keeps crashing."), (9.47, 11.0, "ink", A, "He needs your money."),
       (11.16, 15.1, "yes", 200, "Yes?"), (12.33, 15.1, "no", 200, "No?"), (15.55, 16.95, "hit", 230, "You said no."), (17.05, 18.18, "cap", A, "You just said no…"), (18.2, 23.4, "hit", 700, "WhatsApp"), (19.96, 23.4, "num", 960, "$19000000000"),
       (23.85, 25.45, "cap", A, "Okay. Try again."), (25.58, 26.7, "cap", A, "Two designers."), (26.79, 28.1, "cap", A, "They can’t pay"), (27.2, 28.1, "cap", B, "their rent."), (28.21, 31.47, "cap", A, "They want strangers"), (29.58, 31.47, "cap", B, "to sleep on their floor."), (31.5, 33.0, "hit", 760, "Airbnb"),
       (33.15, 34.5, "cap", A, "A boy from Karachi."), (34.61, 36.5, "cap", A, "He says, one day,"), (36.64, 38.5, "cap", A, "you’ll call a car"), (37.1, 38.5, "cap", B, "from your phone."), (38.56, 41.65, "hit", 700, "Careem"), (39.63, 41.65, "num", 960, "$3 billion"),
       (42.05, 44.2, "cap", 70, "So now you say yes"), (43.0, 44.2, "cap", 188, "to everybody."), (44.28, 44.82, "cap", 70, "Good."), (44.89, 46.9, "cap", 70, "Here’s a juicer…"), (45.81, 46.9, "cap", 188, "with Wi-Fi."), (46.99, 48.98, "small", 130, "It raised"), (46.99, 48.98, "num", 190, "$120000000"), (49.16, 50.9, "hit", 700, "It’s gone."),
       (51.25, 54.2, "cap", A, "This is a game."), (52.36, 54.2, "cap", B, "Inside our own building."), (54.55, 56.4, "cap", 44, "They walk in."), (55.53, 56.4, "cap", 146, "They pitch."), (56.47, 57.45, "cap", 44, "And you decide."), (57.55, 60.5, "cap", 44, "Is it a signal…"), (58.75, 60.5, "cap", 146, "or just noise?"),
       (60.86, 62.4, "cap", A, "Build your own."), (62.48, 63.5, "cap", A, "Three minutes."), (63.67, 66.0, "cap", A, "From zero…"), (64.63, 66.0, "hit", B, "to unicorn!"),
       (66.36, 67.6, "cap", A, "A shop cleaner."), (67.69, 69.3, "cap", A, "Two broke designers."), (69.41, 71.4, "cap", A, "A boy from Karachi."), (71.54, 73.8, "cap", A, "None of them looked"), (72.3, 73.8, "cap", B, "like a founder."), (74.17, 77.7, "cap", A, "The next one could be"), (75.6, 77.7, "cap", B, "sitting in your chair."),
       (78.05, 79.45, "cap", A, "Oh, and there’s cricket."), (79.55, 80.35, "cap", A, "And chai."), (80.43, 81.85, "cap", A, "And… jinns."), (82.14, 90, "title", 190, "Recharge"), (82.3, 90, "title", 404, "Hour"),
       (83.52, 84.6, "sub", 676, "Five minutes."), (84.66, 85.7, "sub", 676, "Your own seat."), (85.79, 90, "sub", 676, "Go on… give it a try."), (84.0, 90, "foot", 1440, "")]
CSS = G.CSS + """.cap{font-size:100px}.ink{font-size:104px;color:#0c1424;text-shadow:0 0 34px rgba(255,255,255,.75)}.hit{font-size:212px;letter-spacing:-.04em}.num{font:600 124px/1.3 Geist,'Segoe UI',sans-serif;letter-spacing:-.045em;font-variant-numeric:tabular-nums}
.yes,.no{font-size:200px;color:#0c1424;width:540px;padding:0;text-shadow:0 0 34px rgba(255,255,255,.7)}.no{color:#a3271c}.l.small{font-size:52px;color:#fff}.l.sub{font-size:76px}"""


def money(q, end): return "$%s" % format(int(round(end * min(1, q) ** 2.2 / 1e6)) * 1000000 if q < 1 else end, ",")


def words(out):
    """each line as a picture with nothing behind it; a sum of money as thirty of them"""
    import base64, cv2
    from playwright.sync_api import sync_playwright
    q = cv2.QRCodeEncoder.create().encode(G.GO); ok, png = cv2.imencode(".png", cv2.resize(q, None, fx=10, fy=10, interpolation=cv2.INTER_NEAREST)); qr = "data:image/png;base64," + base64.b64encode(png.tobytes()).decode()
    d = os.path.join(out, "words"); os.makedirs(d, exist_ok=True); [os.remove(os.path.join(d, x)) for x in os.listdir(d)]; body = ""; ids = []
    for i, (_, _, k, _, t) in enumerate(SAY):
        if k == "foot": body += '<div id="w%d_0" class="foot"><img src="%s"><div><b>%s</b><span>Phone or laptop. No login.</span><i>Give it a try</i></div></div>' % (i, qr, G.LINK); ids.append("w%d_0" % i); continue
        for j, x in enumerate([money((n + 1) / 30, int(t[1:])) for n in range(30)] if t[1:].isdigit() else [t]): body += '<div id="w%d_%d" class="l %s">%s</div>' % (i, j, k, x); ids.append("w%d_%d" % (i, j))
    p = sync_playwright().start(); b = p.chromium.launch(channel="msedge"); pg = b.new_page(viewport={"width": 1080, "height": 900}); pg.set_content("<style>%s</style>%s" % (CSS, body)); pg.wait_for_timeout(1500); pg.evaluate("document.fonts.ready.then(() => 1)")
    print("serif:", pg.evaluate("document.fonts.check(\"92px 'Source Serif 4'\")"), "too wide:", pg.evaluate("[...document.querySelectorAll('.l')].filter(e => e.scrollWidth > e.clientWidth + 1).map(e => e.textContent)"))
    for x in ids: pg.locator("#" + x).screenshot(path=os.path.join(d, x + ".png"), omit_background=True)
    b.close(); p.stop()


def make(out, snd, mp4):
    import subprocess
    import cv2, imageio_ffmpeg
    import numpy as np
    cv2.setNumThreads(2); N = int(round(LEN * FPS)); part = [int(x) for x in os.environ.get("PART", "0:%d" % N).split(":")]; look = int(os.environ.get("LOOK", 0)); pics = {c[0]: sorted(os.path.join(out, c[0], x) for x in os.listdir(os.path.join(out, c[0]))) for c in CUT}
    say = []
    for i, (a, b, k, y, t) in enumerate(SAY):
        ps = []
        for j in range(30 if t[1:].isdigit() else 1): p = cv2.imread(os.path.join(out, "words", "w%d_%d.png" % (i, j)), cv2.IMREAD_UNCHANGED).astype(np.float32); ps.append((p[:, :, :3], p[:, :, 3:] / 255))
        say.append((a, b, k, y, ps))
    x = np.arange(256) / 255.0; c = x + .05 * np.sin((x - .5) * 2 * np.pi) * (x * (1 - x) * 4); lut = np.stack([np.clip(c * k + o * (1 - x) ** 3, 0, 1) for k, o in ((.975, .02), (1.0, .006), (1.02, .002))], 1); lut = (lut * 255).round().astype(np.uint8).reshape(1, 256, 3)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); vg = 1 - .34 * np.clip(((xx / W - .5) ** 2 * 2.4 + (yy / H - .5) ** 2 * 1.9), 0, 1); vig = {q: np.repeat((z * 255).astype(np.uint8)[:, :, None], 3, 2) for q, z in (("ink", vg), ("top", vg * (1 - .55 * np.clip(1 - yy / 700, 0, 1) ** 1.1)))}
    rng = np.random.default_rng(7); GR = [cv2.GaussianBlur(rng.normal(0, 7, (H + 64, W + 64)).astype(np.float32), (0, 0), .7) for _ in range(3)]; GR = [(np.repeat(np.clip(g, 0, 40).astype(np.uint8)[:, :, None], 3, 2), np.repeat(np.clip(-g, 0, 40).astype(np.uint8)[:, :, None], 3, 2)) for g in GR]
    dark = {q: np.repeat(((1 - g * np.exp(-((yy - y0) / hi) ** 2)) * 255).astype(np.uint8)[:, :, None], 3, 2) for q, g, y0, hi in (("chat", .68, 880, 360), ("cars", .55, 880, 360), ("homes", .3, 880, 360), ("two", .5, 250, 190))}          # (a name stands there)
    glow = {"two": (185, .5), "juicer": (185, .55), "homes": (70, 2.1), "end": (190, .6), "open": (190, .6)}                 # from which brightness light spills over, and how much
    def grade(im, kind, n):
        cut, more = glow.get(n, (150, 1)); im = cv2.multiply(im, dark[n], scale=1 / 255) if n in dark else im
        im = cv2.LUT(im, lut); sm = cv2.resize(im, (135, 240), interpolation=cv2.INTER_AREA); sm = cv2.subtract(sm, (cut, cut, cut, 0)); sm = cv2.addWeighted(cv2.GaussianBlur(sm, (0, 0), 3), .6 * more, cv2.GaussianBlur(sm, (0, 0), 13), .9 * more, 0)
        return cv2.multiply(cv2.add(im, cv2.resize(sm, (W, H), interpolation=cv2.INTER_LINEAR)), vig[kind], scale=1 / 255)
    def grain(im, f): p, q = GR[f % 3]; a, b = f * 29 % 64, f * 47 % 64; return cv2.subtract(cv2.add(im, p[a:a + H, b:b + W]), q[a:a + H, b:b + W])
    def pic(k, t):                                                      # that scene's picture at that moment
        n, t0, _, fr, v, _, _ = CUT[k]; P = pics[n]; j = min(len(P) - 1.0, max(0, fr + (t - t0) * FPS * v)); i = int(j + 1e-4); im = cv2.imread(P[i])
        if v != 1 and i + 1 < len(P) and j - i > .02: im = cv2.addWeighted(im, 1 - (j - i), cv2.imread(P[i + 1]), j - i, 0)
        if im.shape[:2] != (H, W): im = cv2.resize(im, (W, H), interpolation=cv2.INTER_LINEAR)
        if n == "pitch":                                                  # (the game's whole screen, its buttons too, under the words)
            sm = cv2.resize(im, (940, 1671), interpolation=cv2.INTER_AREA)[:H - 262]; bg = cv2.convertScaleAbs(cv2.resize(cv2.GaussianBlur(cv2.resize(im, (108, 192), interpolation=cv2.INTER_AREA), (0, 0), 7), (W, H), interpolation=cv2.INTER_CUBIC), alpha=.55); bg[262:, 70:1010] = np.where(card, sm, bg[262:, 70:1010]); im = bg
        if n == "stand" and t > 15.1: im = cv2.convertScaleAbs(im, alpha=1 + 1.3 * min(1, (t - 15.1) / .6))                                     # (he goes, in the dark)
        return grade(im, "ink" if n == "stand" and t < 15.1 else "top", n)
    card = np.zeros((H - 262, 940), np.uint8); cv2.rectangle(card, (44, 0), (895, H), 255, -1); cv2.rectangle(card, (0, 44), (939, H), 255, -1); [cv2.circle(card, (x, 44), 44, 255, -1) for x in (44, 895)]; card = card[:, :, None] > 0
    ease = lambda q: 1 - (1 - min(1, max(0, q))) ** 3; keep = []
    ff = None if look else subprocess.Popen([imageio_ffmpeg.get_ffmpeg_exe(), "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", "%dx%d" % (W, H), "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-pix_fmt", "yuv420p", mp4], stdin=subprocess.PIPE)
    for f in range(part[0], min(part[1], N)):
        if look and f % look: continue
        t = f / FPS; k = [i for i, c in enumerate(CUT) if c[1] <= t + 1e-6][-1]; n, t0, t1, _, _, dis, how = CUT[k]; j = (t - t0) * FPS; im = pic(k, t)
        if j < dis: q = (j + 1) / (dis + 1); im = cv2.addWeighted(im, q, pic(k - 1, t), 1 - q, 0)
        z = 1 + {"hit": .14, "zoom": .08}.get(how, 0) * (1 - ease(j / 12)) + (.05 * (t - t0) / (t1 - t0) if n in ("pitch", "chat") else 0)
        if z > 1.001: im = cv2.warpAffine(im, cv2.getRotationMatrix2D((W / 2, H * .46), 0, z), (W, H), flags=cv2.INTER_LINEAR)
        if how == "hit" and j < 7: im = cv2.addWeighted(im, 1 - .85 * (1 - j / 7) ** 2, np.full_like(im, 255), .85 * (1 - j / 7) ** 2, 0)
        im = grain(im, f)
        if 12.9 <= t < 15.1: w = int(760 * (1 - (t - 12.9) / 2.2)); cv2.rectangle(im, (540 - w // 2, 486), (540 + w // 2, 494), (36, 20, 12), -1, cv2.LINE_AA)            # (the time to answer in)
        for a, b, kd, y, ps in say:
            if not a <= t + 1e-6 < b: continue
            i = (t - a) * FPS; big = kd in ("hit", "yes", "no"); o = ease((i + 1) / (4 if big else 7)) * min(1, (b - t) * FPS / 4); rgb, al = ps[min(len(ps) - 1, int(i / (2.1 if t < 30 else 1.5)))]; y1 = y + (0 if big else int(round(34 * (1 - ease((i + 1) / 11)))))
            if big and i < 9: M = cv2.getRotationMatrix2D((rgb.shape[1] / 2, rgb.shape[0] / 2), 0, 1 + .3 * (1 - ease((i + 1) / 8))); rgb = cv2.warpAffine(rgb, M, rgb.shape[1::-1]); al = cv2.warpAffine(al, M, al.shape[1::-1])[:, :, None]
            h, w = rgb.shape[:2]; x1 = 0 if kd == "yes" else 540 if kd == "no" else (W - w) // 2; h = min(h, H - y1); s = im[y1:y1 + h, x1:x1 + w].astype(np.float32); s += (rgb[:h] - s) * al[:h] * o; im[y1:y1 + h, x1:x1 + w] = np.clip(s, 0, 255).astype(np.uint8)
        if t > LEN - .5: im = cv2.convertScaleAbs(im, alpha=max(0, (LEN - t) / .5))
        if look: keep.append(cv2.resize(im, (180, 320), interpolation=cv2.INTER_AREA))
        else: ff.stdin.write(im.tobytes())
    if look: R = 15; keep += [np.zeros_like(keep[0])] * (-len(keep) % R); cv2.imwrite(mp4 + ".jpg", np.vstack([np.hstack(keep[i:i + R]) for i in range(0, len(keep), R)]), [1, 88]); return
    ff.stdin.close(); ff.wait()
    if part == [0, N]: join([mp4], snd, mp4[:-4] + "_sound.mp4")


def join(parts, snd, mp4):
    """the parts one after the other, with the voice"""
    import subprocess, imageio_ffmpeg
    lst = mp4 + ".txt"; open(lst, "w").write("".join("file '%s'\n" % os.path.abspath(p).replace("\\", "/") for p in parts))
    subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(), "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", lst, "-i", snd, "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", "-shortest", mp4], check=True); os.remove(lst)


if __name__ == "__main__":
    if sys.argv[1] == "shoot": shoot(sys.argv[2], sys.argv[3:] or list(STAGE))
    elif sys.argv[1] == "words": words(sys.argv[2])
    elif sys.argv[1] == "join": join(sys.argv[4:], sys.argv[2], sys.argv[3])
    else: make(sys.argv[2], sys.argv[3], sys.argv[4])
