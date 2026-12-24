"""The film of the games, "Recharge Hour" (24 Dec 2026): every one played by the robot in the building's own rooms, and two scenes
of its own (film_scene.js). Nothing in it was filmed by a camera, and nobody in it is anybody.

    python walk_tools/games_film.py shoot <folder> [clip ...]      the pictures and the sound of each clip (needs preview.py or light.py; TWIN_PORT)
    python walk_tools/games_film.py make <folder> <out.mp4> [words]    put together: titles, cuts on the beat, music made here
EVERY=15: every 15th picture only, small, to choose by; LOOK=15 with make: a sheet of the cut instead of the film.
"""
import base64, json, os, sys, time
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FPS, VW, VH, DPR = 30, 432, 768, 2.5
# clip: game, level, seed, from which second, how long, what of its own words is not shown (None: nothing of them is)
TOP = ",".join(".pg-ui ." + x for x in ("h", "t", "f", "fr", "tm", "fl", "w"))
CLIPS = {"jinn": ("jinn", 1, 5, .3, 3, ".pg-ui"), "fix": ("fix", 1, 3, 38.0, 3, TOP + ",.pg-say"), "chai": ("chai", 2, 5, 18.9, 3, TOP + ",.pg-ui .n"),
         "cricket": ("cricket", 3, 6, 36.8, 3, TOP), "seeds": ("seeds", 3, 4, 11.8, 3, TOP), "pitch": ("pitch", 2, 5, 14.7, 3, ".pg-ui .h,.pg-ui .t"),
         "unicorn": ("unicorn", 1, 5, 118.4, 3, TOP + ",.pg-pops"), "hide": ("hide", 1, 5, 10.4, 3, TOP), "tennis": ("tennis", 3, 7, 22.3, 3, TOP),
         "boss": ("jinn", 3, 6, 66.4, 1, TOP), "won": ("cricket", 3, 6, 41.4, 1, TOP), "trees": ("seeds", 1, 9, 33, 1, TOP),
         "alarm": ("scene", 1, 5, 3, 4, ".pg-ui"), "relax": ("scene", 3, 5, 3, 3, ".pg-ui"), "all": ("scene", 2, 5, 3, 6, ".pg-ui")}
# the building from outside: hour from and to, distance from and to (1: as the page opens), a turn in degrees, seconds
SHOTS = {"open": (16.3, 17.35, 1.0, .3, -26, 5), "end": (17.1, 17.6, .72, .9, 20, 6)}
HIDE = "#bar,.hint,#live,#fs,.ab,#side,.kd,.og-play,.askb,.askk,.askn,.askw,[class^=ab-]{display:none!important}#shell{display:block!important;border-radius:0!important}#wrap{width:100vw!important;height:100vh!important;border-radius:0!important}"
# one picture of a clip: four a thirtieth of a second, one over the other, as a real camera's shutter has it
BLUR = """window.filmFrame = n => { const o = window.officeGames, src = window.twinScene.R.domElement; let c = window.filmC; if (!c) { c = window.filmC = document.createElement('canvas'); c.style.cssText = 'position:absolute;left:0;top:0;width:100%;height:100%;pointer-events:none'; src.insertAdjacentElement('afterend', c); }
  if (c.width !== src.width || c.height !== src.height) { c.width = src.width; c.height = src.height; } const x = c.getContext('2d'); for (let i = 0; i < 4; i++) { o.step(1 / 120); x.globalAlpha = 1 / (i + 1); x.drawImage(src, 0, 0); } };"""


def shoot(out, names):
    from playwright.sync_api import sync_playwright
    os.makedirs(out, exist_ok=True); t0 = time.time(); every = int(os.environ.get("EVERY", "1")); dpr = 1 if every > 1 else DPR; own = open(os.path.join(HERE, "walk_tools", "film_scene.js"), encoding="utf-8").read()
    p = sync_playwright().start(); b = p.chromium.launch(channel="msedge", args=["--use-angle=d3d11", "--enable-gpu"])
    for kind, part in enumerate(([n for n in names if n in CLIPS and CLIPS[n][0] != "scene"], [n for n in names if n in CLIPS and CLIPS[n][0] == "scene"], [n for n in names if n in SHOTS])):
        if not part: continue
        c = b.new_context(viewport={"width": VW, "height": VH}, device_scale_factor=dpr); pg = c.new_page(); errs = []
        if kind == 1: pg.route("**/games/fix.js*", lambda r: r.fulfill(body=own, content_type="text/javascript"))          # (the film's own scenes, in a game's place)
        pg.on("pageerror", lambda e: errs.append(str(e)[:200])); pg.goto("http://127.0.0.1:%s/" % os.environ.get("TWIN_PORT", "8702"), wait_until="load")
        pg.wait_for_function("window.__rooms && window.twinWalk && window.officeGames && window.twinWalk.folk && window.twinWalk.folk.ready()", timeout=90000)
        if kind == 2: pg.add_style_tag(content=HIDE); pg.wait_for_timeout(5000)
        else: pg.evaluate("window.officeGames.open()"); pg.wait_for_function("window.officeGames.film"); pg.evaluate(BLUR)
        for n in part:
            d = os.path.join(out, n); os.makedirs(d, exist_ok=True); [os.remove(os.path.join(d, x)) for x in os.listdir(d)]; shot = lambda i: pg.screenshot(path=os.path.join(d, "%04d.jpg" % i), type="jpeg", quality=93)
            if kind == 2:
                h0, h1, k0, k1, turn, secs = SHOTS[n]; N = secs * FPS
                pg.evaluate("() => { const T = window.twinScene; T.show('outside'); if (!window.filmAt) window.filmAt = {p: T.cam.position.clone(), t: T.ctl.target.clone()}; T.ctl.enabled = false; T.R.setPixelRatio(window.devicePixelRatio); }")
                for i in range(0, N, every):
                    q = i / (N - 1); e = q * q * (3 - 2 * q) if n == "end" else .25 * q + .75 * q ** 3.2          # (the first one dives in)
                    pg.evaluate("""([h, k, a, lift]) => { const T = window.twinScene, A = window.filmAt, v = A.p.clone().sub(A.t).applyAxisAngle(new T.THREE.Vector3(0, 1, 0), a).multiplyScalar(k); v.y *= lift;
                        T.hour(h); T.ctl.target.copy(A.t); T.cam.position.copy(A.t).add(v); T.cam.lookAt(A.t); T.cam.setViewOffset(432, 768, 34, -70, 432, 768); T.ctl.update(); T.invalidate(200); return new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r))); }""",
                        [h0 + (h1 - h0) * q, k0 + (k1 - k0) * e, turn * (e - .5) * 3.14159 / 180, 1 - .5 * e if n == "open" else .72]); shot(i)
            else:
                g, l, s, a, secs, hide = CLIPS[n]; pg.evaluate("([g, l, o]) => window.officeGames.film(g, l, o)", ["fix" if g == "scene" else g, l, {"seed": s, "robot": "win", "skip": max(0, a - 1.6), "hud": True}]); warm = min(a, 1.6)           # (what a skip leaves hanging in the air fades first)
                pg.evaluate("([r, h]) => { window.twinScene.R.setPixelRatio(r); let q = document.getElementById('filmcss'); if (!q) { q = document.createElement('style'); q.id = 'filmcss'; document.head.append(q); } q.textContent = h ? h + '{display:none!important}' : ''; }", [dpr, hide or ""])
                pg.evaluate("n => { for (let i = 0; i < n; i++) window.officeGames.step(1 / 30); }", int(warm * FPS))
                for i in range(int(secs * FPS)):
                    pg.evaluate("window.filmFrame()")
                    if i % every == 0: shot(i)
                snd = pg.evaluate("window.officeGames.sound()") if g != "scene" else None; open(os.path.join(out, n + ".wav"), "wb").write(base64.b64decode(snd.split(",")[-1])) if snd else None
            print(n, "%.0f s" % (time.time() - t0), errs[:2] or "", flush=True)
        c.close()
    sys.stdout.flush(); os._exit(0)


# ---------------------------------------------------------------- the cut: 120 beats a minute, every change on a beat
LINK, GO = "campus140h.vercel.app", "https://campus140h.vercel.app/?play"
# clip, when, how long, from which of its pictures
SHOW = [("alarm", 0, 4, 0), ("relax", 4, 2.5, 0), ("open", 6.5, 3.5, 45), ("jinn", 10, 3, 0), ("fix", 13, 3, 0), ("chai", 16, 3, 0), ("cricket", 19, 3, 0), ("seeds", 22, 3, 0), ("pitch", 25, 3, 0),
        ("unicorn", 28, 3, 0), ("hide", 31, 3, 0), ("tennis", 34, 3, 0), ("boss", 37, .5, 6), ("won", 37.5, .5, 0), ("trees", 38, .5, 0), ("fix", 38.5, .5, 36), ("all", 39, 6, 0), ("end", 45, 6, 0)]
LEN, GAMES_AT, GAMES_TO = 51, 10, 37
SAY = [(0, 4, "tag", "", ["Drill / Training Simulation"]), (1, 3.9, "mid", "", ["Here we go", "again…"]), (4.05, 5, "huge", "", ["Relax."]), (5, 6.5, "top", "", ["Not a drill", "this time."]),
       (7, 10, "title", "", ["Recharge", "Hour"]), (8, 10, "sub", "", ["Nine games. Inside our own building."]),
       (10, 13, "game", "Counter Jinn", ["Jinns run the ACs", "at night."]), (13, 16, "game", "Unresolved", ["The printer.", "Again."]), (16, 19, "game", "Chai Express", ["Six cups. One tray.", "Run."]),
       (19, 22, "game", "Corridor Cricket", ["Hit the six. Mind", "the boss’s window."]), (22, 25, "game", "Seed Round", ["Water what grows.", "Mind the goat."]), (25, 28, "game", "Signal ya Shor?", ["Real founder,", "or just noise?"]),
       (28, 31, "game", "Zero to Unicorn", ["Three minutes", "to a billion."]), (31, 34, "game", "Chhupan Chhupai", ["Introvert?", "Be a chair."]), (34, "dark", "game", "Table Tennis", ["One last rally."]), ("dark", 37, "game", "Table Tennis", ["And the light", "goes."]),
       (37, 37.5, "word", "", ["Catch."]), (37.5, 38, "word", "", ["Hit."]), (38, 38.5, "word", "", ["Grow."]), (38.5, 39, "word", "", ["Close."]),
       (39.2, 40, "top", "", ["The guard."]), (40, 40.8, "top", "", ["The janitor."]), (40.8, 41.6, "top", "", ["The accountant."]), (41.6, 42.6, "huge", "", ["You."]), (42.9, 45, "top", "", ["Everyone here is", "a venture builder."]),
       (45.3, 51, "title", "", ["Recharge", "Hour"]), (46, 51, "foot", "", [])]
CSS = """@import url('https://fonts.googleapis.com/css2?family=Source+Serif+4:opsz,wght@8..60,400;8..60,500&family=Geist:wght@500;600&display=swap');
*{margin:0;box-sizing:border-box}body{width:1080px;background:transparent;text-align:center;font-family:'Source Serif 4',Georgia,serif;color:#fff;-webkit-font-smoothing:antialiased}
.l{display:block;width:1080px;padding:0 30px;margin-bottom:60px;white-space:nowrap;line-height:1.34;letter-spacing:-.02em;text-shadow:0 2px 6px rgba(0,0,0,.35),0 6px 40px rgba(0,0,0,.45)}
.game{font-size:100px}.mid{font-size:172px}.top{font-size:124px}.huge{font-size:250px}.title{font-size:246px;letter-spacing:-.035em}.word{font-size:250px}.small{font:600 44px/1.5 Geist,'Segoe UI',sans-serif;letter-spacing:0;color:#ffd9b0}
.sub{font:500 48px/1.5 Geist,'Segoe UI',sans-serif;letter-spacing:0}.tag{font:600 34px/1.6 Geist,'Segoe UI',sans-serif;letter-spacing:.02em}
.foot{width:1000px;margin:0 40px 60px;background:#fbf6ee;color:#1d1a16;border-radius:48px;padding:44px;display:flex;align-items:center;gap:44px;text-align:left}.foot img{width:300px;height:300px;image-rendering:pixelated;border-radius:14px}
.foot b{display:block;font-weight:400;font-size:58px;line-height:1.05;letter-spacing:-.02em}.foot span{display:block;font:500 34px/1.4 Geist,'Segoe UI',sans-serif;color:#6d5a48;margin-top:18px}.foot i{display:inline-block;font:600 38px Geist,'Segoe UI',sans-serif;background:#8a5a32;color:#fff;border-radius:99px;padding:19px 38px;margin-top:26px}"""
# from the top; and how far one line is under the other
Y = {"tag": (70, 0), "mid": (640, 172), "huge": (190, 0), "top": (170, 132), "title": (230, 214), "sub": (150, 0), "game": (166, 104), "word": (1240, 0), "foot": (1440, 0), "small": (92, 0)}


def words(out):
    """each line of words as a picture with nothing behind it"""
    import cv2
    from playwright.sync_api import sync_playwright
    q = cv2.QRCodeEncoder.create().encode(GO); ok, png = cv2.imencode(".png", cv2.resize(q, None, fx=10, fy=10, interpolation=cv2.INTER_NEAREST)); qr = "data:image/png;base64," + base64.b64encode(png.tobytes()).decode()
    p = sync_playwright().start(); b = p.chromium.launch(channel="msedge"); pg = b.new_page(viewport={"width": 1080, "height": 900}); d = os.path.join(out, "words"); os.makedirs(d, exist_ok=True); body = ""; ids = []
    for i, (_, _, k, a, ls) in enumerate(SAY):
        if k == "foot": body += '<div id="w%d_0" class="foot"><img src="%s"><div><b>%s</b><span>Phone or laptop. No login.</span><i>Give it a try</i></div></div>' % (i, qr, LINK); ids.append("w%d_0" % i); continue
        for j, t in enumerate(ls): body += '<div id="w%d_%d" class="l %s">%s</div>' % (i, j, k, t); ids.append("w%d_%d" % (i, j))
        if a: body += '<div id="w%d_s" class="l small">%s</div>' % (i, a); ids.append("w%d_s" % i)
    pg.set_content("<style>%s</style>%s" % (CSS, body)); pg.wait_for_timeout(1500); pg.evaluate("document.fonts.ready.then(() => 1)")
    print("serif:", pg.evaluate("document.fonts.check(\"92px 'Source Serif 4'\")"))
    for x in ids: pg.locator("#" + x).screenshot(path=os.path.join(d, x + ".png"), omit_background=True)
    b.close(); p.stop()


def music(out, dark):
    """made here from sums: an alarm, the building, a beat with a dhol in it, and the light that goes at `dark`"""
    import wave
    import numpy as np
    SR = 48000; N = SR * LEN; pad = SR * 3; rng = np.random.default_rng(140)
    dry, wet, low, game = (np.zeros((N + pad, 2)) for _ in range(4))
    T = lambda d: np.arange(int(d * SR)) / SR; hz = lambda m: 440 * 2 ** ((m - 69) / 12)
    def put(to, x, t, g=1.0, pan=0.0, send=0.0):
        i = int(round(t * SR)); n = min(len(x), len(to) - i)
        if n <= 0: return
        y = x[:n, None] * g * np.array([np.cos((pan + 1) * np.pi / 4), np.sin((pan + 1) * np.pi / 4)]) * 1.41; to[i:i + n] += y
        if send: wet[i:i + n] += y * send
    def band(x, a, b): X = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / SR); return np.fft.irfft(X * np.exp(-((np.log(np.maximum(f, 1) / np.sqrt(a * b))) / np.log(b / a) * 1.7) ** 2), len(x))
    nz = lambda d: rng.normal(0, 1, len(T(d)))
    t = T(.34); KICK = np.sin(2 * np.pi * np.cumsum(46 + 120 * np.exp(-t * 34)) / SR) * np.exp(-t * 9) + .25 * band(nz(.34), 1500, 6000) * np.exp(-t * 320)
    t = T(.22); CLAP = band(nz(.22), 900, 5200) * (np.exp(-t * 28) * .8 + sum(np.exp(-np.maximum(t - d, 0) * 260) * (t >= d) for d in (0, .011, .022)))
    t = T(.06); HAT = band(nz(.06), 6500, 14000) * np.exp(-t * 90); t = T(.09); SNAP = band(nz(.09), 1400, 4200) * np.exp(-t * 95) + .4 * np.sin(2 * np.pi * 1750 * t) * np.exp(-t * 120)
    t = T(.42); GE = np.sin(2 * np.pi * np.cumsum(82 + 34 * np.exp(-t * 16) + 10 * np.exp(-((t - .1) / .05) ** 2)) / SR) * np.exp(-t * 8.5) + .12 * band(nz(.42), 300, 1400) * np.exp(-t * 90)
    t = T(.16); NA = (np.sin(2 * np.pi * 392 * t) + .6 * np.sin(2 * np.pi * 784 * t + 1) + .35 * np.sin(2 * np.pi * 1190 * t)) * np.exp(-t * 34) + .5 * band(nz(.16), 1200, 5200) * np.exp(-t * 150)
    pl = {}
    def pluck(m, bright=1.0, d=.9):
        k = (m, bright, d)
        if k not in pl:
            t = T(d); f = hz(m); pl[k] = sum(np.sin(2 * np.pi * f * h * (1 + .0002 * h * h) * t + .3 * h) * np.exp(-t * (3 + 1.5 * h / bright)) / h ** (1.15 / bright ** .3) for h in range(1, 15) if f * h < 15000) * np.clip(t / .002, 0, 1) * np.clip((d - t) / .05, 0, 1)
        return pl[k]
    def bass(m, d): t = T(d); f = hz(m); return np.tanh(1.6 * sum(np.sin(2 * np.pi * f * h * t) * np.exp(-t * (1 + 2.2 * h)) / h for h in range(1, 7))) * np.clip(t / .004, 0, 1) * np.clip((d - t) / .03, 0, 1)
    def padd(ms, d): t = T(d); return sum(np.sin(2 * np.pi * hz(m) * (1 + e) * t + i) + .3 * np.sin(4 * np.pi * hz(m) * (1 - e) * t) for i, m in enumerate(ms) for e in (-.0018, .0021)) * np.clip(t / .5, 0, 1) * np.clip((d - t) / .5, 0, 1)
    def climb(t0, d, g):                                                # a wind that rises, in slices
        n = 28; L = d / n
        for i in range(n): w = nz(L * 2) * np.hanning(len(T(L * 2))); put(dry, band(w, 300 * 1.13 ** i, 900 * 1.13 ** i), t0 + i * L - L / 2 if i else t0, g * ((i + 1) / n) ** 1.6, 0, .25)
    def hit(t0, g): t = T(1.6); put(low, np.sin(2 * np.pi * np.cumsum(38 + 70 * np.exp(-t * 9)) / SR) * np.exp(-t * 3), t0, g); put(dry, band(nz(1.2), 2500, 12000) * np.exp(-T(1.2) * 4.5), t0, g * .22, 0, .5)
    s = .125                                                            # a sixteenth
    # 0-4: an alarm down the corridor, a heart, something burning
    t = T(4.12); w = np.where((t % 1) < .5, 660, 523) * np.where(t > 3.72, np.exp(-(t - 3.72) * 6), 1.0); w = np.convolve(w, np.ones(700) / 700, "same"); ph = 2 * np.pi * np.cumsum(w) / SR
    put(dry, band(sum(np.sin(ph * h) / h for h in range(1, 9)), 420, 2600) * np.clip(t / .3, 0, 1) * np.clip((4.12 - t) / .06, 0, 1), 0, .15, .2, .7)
    for i in range(4):
        for d, g in ((0, .8), (.19, .5)): put(low, np.sin(2 * np.pi * np.cumsum(44 + 30 * np.exp(-T(.3) * 30)) / SR) * np.exp(-T(.3) * 13), i + d, g)
    put(dry, padd((26, 33, 38), 4.1), 0, .10, 0, .2); x = nz(4) * (rng.random(4 * SR) < .0016); put(dry, band(x, 900, 5200), 0, 2.2, -.4, .15); put(dry, band(nz(4), 120, 500), 0, .07)
    # 4: the light comes on, and somebody drinks chai
    hit(4, .42)
    for i, m in enumerate((62, 66, 69, 74)): put(dry, pluck(m, 1.3, 1.6), 4 + i * .03, .24, -.3 + .2 * i, .5)
    for i, m in enumerate((74, None, 69, None, 71, None, 66, 67, 69, None)):
        if m: put(dry, pluck(m - 12, .8, .45), 4.5 + i * .2, .3, -.2 + .1 * (i % 5), .3)
    for i in range(3): put(dry, SNAP, 5 + i * .5, .5, .25, .5)
    # 6.5-10: the building, and something is coming
    for t0, ms, d in ((6.5, (50, 57, 62, 66), 1.9), (8, (46, 58, 62, 65), 1.3), (9, (48, 55, 60, 64), 1.2)): put(dry, padd(ms, d), t0, .06, 0, .5)
    for i, m in enumerate((74, 78, 81, 77, 74, 72, 77)): put(dry, pluck(m, 1, 1.1), 6.5 + i * .5, .16, .3 * (-1) ** i, .6)
    for i in range(8): put(dry, NA, 9 + i * s, .1 + .035 * i, .2, .2)
    climb(7.6, 2.35, .5); hit(10, .8)
    # 10-37: nine games, three seconds each
    ROOT = (38, 38, 34, 36, 38, 38, 41, 36, 38, 38, 34, 36); A = (74, 0, 0, 77, 0, 74, 0, 72, 0, 0, 69, 0, 72, 0, 74, 0); C = (81, 0, 79, 77, 0, 0, 74, 0, 77, 0, 74, 72, 0, 69, 0, 0); DHOL = "G..NG.N.G.GNG.NN"
    for bar in range(14):
        t0 = 10 + bar * 2; r = ROOT[bar % 12]
        for i in range(16):
            u = t0 + i * s
            if u >= dark: continue
            clip = int((u - 10 + .01) // 3); chai = clip == 2
            if i % 4 == 0 and not (chai and i % 8): put(low, KICK, u, .95)
            if i % 8 == 4: put(dry, CLAP, u, .34, 0, .25)
            if clip >= 1 and i % 4 == 2: put(dry, HAT, u, .3, .3)
            if clip >= 2 and i % 2: put(dry, HAT, u, .1, -.3)
            if i % 4 != 0 and i % 2 == 0 or i % 16 in (7, 15): put(low, bass(r + (12 if i % 16 == 15 else 0), .2), u, .42)
            if clip in (1, 2, 3, 4, 6, 7) or bar % 2:
                c = DHOL[i]
                if c == "G": put(dry, GE, u, .3, -.15, .1)
                if c == "N": put(dry, NA, u, .2, .25, .15)
            m = (A if (bar % 2 == 0) else C)[i]
            if m: put(dry, pluck(m + (12 if clip in (4, 6) and i % 4 else 0), 1.5 if chai else 1.1, .7), u, .2, .25 * (-1) ** i, .3)
        if t0 < dark: put(dry, padd((r + 24, r + 31, r + 36), min(2.2, dark - t0)), t0, .035, 0, .3)
    # the light goes: everything runs down, then only a heart and the ball
    t = T(.9); put(dry, np.tanh(2 * np.sin(2 * np.pi * np.cumsum(300 * np.exp(-t * 4.2) + 28) / SR)) * np.exp(-t * 2.2), dark, .3, 0, .3)
    k = dark + .75
    while k < 36.3:
        for d, g in ((0, .5), (.17, .33)): put(low, np.sin(2 * np.pi * 52 * T(.2)) * np.exp(-T(.2) * 22), k + d, g)
        k += .75
    climb(36.0, .95, .3)
    # 37-39: four blows; 39: everybody, slowly; 45: home
    for i in range(4):
        hit(37 + i * .5, .6); put(dry, CLAP, 37 + i * .5, .3, 0, .3)
        for j, c in enumerate("GNNN"): put(dry, GE if c == "G" else NA, 37 + i * .5 + j * s, .3 if c == "G" else .16 + .04 * i, .2 * (-1) ** j, .1)
    hit(39, .9)
    for t0, ms, d, r in ((39, (50, 57, 62, 66, 69), 1.8, 38), (40.5, (47, 54, 59, 62, 66), 1.4, 35), (41.6, (43, 55, 59, 62, 67), 1.2, 31), (42.9, (45, 57, 61, 64, 69), 1.1, 33), (43.9, (50, 57, 62, 66, 74), 1.3, 38)): put(dry, padd(ms, d + .5), t0, .075, 0, .6); put(low, bass(r, d), t0, .5)
    for i in range(6): put(low, KICK, 39 + i, .9); put(dry, GE, 39 + i + .5, .32, -.15, .3); put(dry, CLAP, 39.5 + i, .16, 0, .6)
    for t0, m in ((39.2, 74), (40, 78), (40.8, 81), (41.6, 86), (42.9, 81), (43.4, 83), (43.9, 86), (44.4, 90)): put(dry, pluck(m, 1.2, 1.8), t0, .26, 0, .7); put(dry, pluck(m - 12, 1.2, 1.8), t0, .18, .2, .5)
    hit(42.9, .6); climb(43.9, 1.05, .35)
    hit(45, .85); put(dry, padd((50, 57, 62, 66, 69), 6), 45, .05, 0, .6)
    for i, m in enumerate((62, 66, 69, 74, 78, 81, 86)): put(dry, pluck(m, 1.2, 2.6), 45 + i * .125, .2, -.45 + .15 * i, .6)
    for bar in range(2):
        for i in range(16):
            u = 46 + bar * 2 + i * s; c = DHOL[i]
            if i % 4 == 0: put(low, KICK, u, .6)
            if c == "G": put(dry, GE, u, .18, -.15, .1)
            if c == "N": put(dry, NA, u, .11, .25, .15)
            if i % 4 != 0 and i % 2 == 0: put(low, bass((38, 43)[bar], .2), u, .28)
        for i, m in enumerate((78, 0, 0, 81, 0, 78, 0, 76, 0, 0, 74, 0, 76, 0, 78, 0) if bar == 0 else (79, 0, 0, 78, 0, 76, 0, 74, 0, 0, 0, 0, 0, 0, 0, 0)):
            if m: put(dry, pluck(m, 1.1, .9), 46 + bar * 2 + i * s, .16, .2 * (-1) ** i, .4)
    hit(50, .5); [put(dry, pluck(m, 1.2, 2.4), 50, .16, p, .6) for m, p in ((62, -.3), (69, 0), (74, .2), (78, .4))]
    for a, t0, d, _ in SHOW[3:12]: w = nz(.3) * np.hanning(len(T(.3))); put(dry, band(w, 700, 3500), t0 - .16, .35, 0, .2)
    # each game's own sounds, from the film itself
    for n, t0, d, fr in SHOW:
        f = os.path.join(out, n + ".wav")
        if not os.path.exists(f): continue
        w = wave.open(f); x = np.frombuffer(w.readframes(w.getnframes()), "<i2").reshape(-1, 2) / 32768.0; r0 = w.getframerate(); a = int((min(CLIPS[n][3], 1.6) + fr / FPS) * r0)
        x = x[a:a + int((d + .15) * r0)]; k = np.arange(int(len(x) * SR / r0)) * r0 / SR; y = np.stack([np.interp(k, np.arange(len(x)), x[:, c]) for c in (0, 1)], 1); y *= np.clip((len(y) - np.arange(len(y))) / (.12 * SR), 0, 1)[:, None]
        i = int(t0 * SR); pk = np.sqrt((y ** 2).mean()) + 1e-4; g = min(3.0, .085 / pk) * (1.5 if n == "hide" else 1); game[i:i + len(y)] += y * g
    # the beat pushes the rest down a little; a room round it; and one loudness
    e = np.ones(N + pad)
    for b in np.arange(10, min(dark, 37), .5): i = int(b * SR); q = T(.26); e[i:i + len(q)] = np.minimum(e[i:i + len(q)], .55 + .45 * (q / .26) ** .7)
    ir = np.exp(-T(1.1) * 5) * np.clip(T(1.1) / .008, 0, 1); rv = np.zeros_like(wet); n = len(wet) + len(ir)
    for c in (0, 1): h = band(rng.normal(0, 1, len(ir)), 300, 6000) * ir; h /= np.sqrt((h ** 2).sum()); rv[:, c] = np.fft.irfft(np.fft.rfft(wet[:, c], n) * np.fft.rfft(h, n), n)[:len(wet)]
    o = ((dry + .5 * rv) * e[:, None] + low + game)[:N]; o *= np.clip((LEN - np.arange(N) / SR) / .5, 0, 1)[:, None]; o = np.tanh(o / np.percentile(np.abs(o), 99.5) * .95) * .9
    f = os.path.join(out, "film.wav"); w = wave.open(f, "wb"); w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((o * 32767).astype("<i2").tobytes()); w.close()
    db = lambda x: [round(20 * np.log10(np.sqrt((x[int(a * SR):int((a + 1) * SR)] ** 2).mean()) + 1e-6)) for a in range(LEN)]; print("dB by second", db(o)); print("games alone ", db(game)); return f


def make(out, mp4):
    import subprocess
    import cv2, imageio_ffmpeg
    import numpy as np
    W, H = 1080, 1920; pics = {n: sorted(os.path.join(out, n, x) for x in os.listdir(os.path.join(out, n))) for n, _, _, _ in SHOW}
    m = np.array([cv2.imread(x, cv2.IMREAD_REDUCED_GRAYSCALE_8).mean() for x in pics["tennis"]]); at = int(np.argmax(m < m[:15].mean() * .6)); dark = 34 + at / FPS; print("the light goes at %.2f" % dark)
    if not os.path.exists(os.path.join(out, "words", "w0_0.png")) or "words" in sys.argv: words(out)
    part = [int(x) for x in os.environ.get("PART", "0:%d" % (LEN * FPS)).split(":")]                  # (PART=1155:1170: those pictures alone, to put into a film already made)
    snd = music(out, dark) if part[1] - part[0] == LEN * FPS else os.path.join(out, "film.wav"); say = []
    for i, (a, b, k, sm, ls) in enumerate(SAY):
        for j in ([-1] if sm else []) + list(range(max(1, len(ls)))):
            p = cv2.imread(os.path.join(out, "words", "w%d_%s.png" % (i, "s" if j < 0 else j)), cv2.IMREAD_UNCHANGED).astype(np.float32); y, dy = Y["small" if j < 0 else k]
            say.append((dark if a == "dark" else a, dark if b == "dark" else b, k, max(0, j) + (1 if sm and j >= 0 else 0), y + dy * max(0, j) - (330 if ls == ["Close."] else 0), p[:, :, :3], p[:, :, 3:] / 255, a == "dark" and j < 0))
    # the look of it: a little contrast, warm in the light and cool in the dark, corners darker, and light that spills over
    x = np.arange(256) / 255.0; c = x + .10 * np.sin((x - .5) * 2 * np.pi) * -1 * -(x * (1 - x) * 4) * .5; lut = np.stack([np.clip(c * k + o * (1 - x) ** 3, 0, 1) for k, o in ((.965, .018), (1.0, .004), (1.025, 0))], 1).astype(np.float32); lut = (lut * 255).round().astype(np.uint8).reshape(1, 256, 3)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); vg = 1 - .30 * np.clip(((xx / W - .5) ** 2 * 2.4 + (yy / H - .5) ** 2 * 1.9), 0, 1); topd = 1 - .70 * np.clip(1 - yy / 760, 0, 1) ** 1.15; vig = {}
    for q, z in (("plain", vg), ("top", vg * topd)): vig[q] = np.repeat((z * 255).astype(np.uint8)[:, :, None], 3, 2)
    def grade(im, top):
        im = cv2.LUT(im, lut); sm = cv2.resize(im, (135, 240), interpolation=cv2.INTER_AREA); sm = cv2.subtract(sm, (168, 168, 168, 0)); sm = cv2.GaussianBlur(sm, (0, 0), 5); im = cv2.add(im, cv2.convertScaleAbs(cv2.resize(sm, (W, H), interpolation=cv2.INTER_LINEAR), alpha=1.1)); return cv2.multiply(im, vig["top" if top else "plain"], scale=1 / 255)
    def whip(im, d):                                                    # the camera thrown to the side: moved on and smeared
        n = int(abs(d)); return im if n < 3 else cv2.blur(np.roll(im, int(d), 1), (min(2 * (n // 2) + 1, 501), 1))
    ff = None if os.environ.get("LOOK") else subprocess.Popen([imageio_ffmpeg.get_ffmpeg_exe(), "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", "%dx%d" % (W, H), "-r", str(FPS), "-i", "-", "-i", snd, "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", "-shortest", mp4], stdin=subprocess.PIPE)
    look = os.environ.get("LOOK"); keep = []; ease = lambda q: 1 - (1 - min(1, max(0, q))) ** 3; back = lambda q: 1 + 2.2 * (min(1, max(0, q)) - 1) ** 3 + 1.2 * (min(1, max(0, q)) - 1) ** 2
    def sharp(im, z): a = cv2.getRotationMatrix2D((W / 2, H * .46), 0, z); return cv2.warpAffine(im, a, (W, H), flags=cv2.INTER_LINEAR)
    for f in range(LEN * FPS):
        if look and f % int(look) or not part[0] <= f < part[1]: continue
        t = f / FPS; k = [i for i, x in enumerate(SHOW) if x[1] <= t + 1e-6][-1]; n, t0, d, fr = SHOW[k]; j = f - int(round(t0 * FPS)); left = int(round((t0 + d) * FPS)) - f; P = pics[n]; im = cv2.imread(P[min(len(P) - 1, j + fr)])
        if im.shape[:2] != (H, W): im = cv2.resize(im, (W, H), interpolation=cv2.INTER_LINEAR)
        if n == "pitch": im = np.vstack([cv2.GaussianBlur(np.repeat(im[:1], 300, 0), (0, 0), 30), im[:H - 300]])          # (room for the words over its own screen)
        if n == "alarm": im = cv2.convertScaleAbs(im, alpha=1.45)
        game = GAMES_AT <= t < GAMES_TO; z = 1 + (.10 * (1 - ease(j / 10)) if game or 37 <= t < 39 else 0) + (.10 * j / FPS / d if n == "relax" else 0) + (.02 * j / FPS / d if game else 0)
        if z > 1.001: im = sharp(im, z)
        if game and j < 5 and k > 3: im = whip(im, (1 - j / 5) ** 2 * 520 * (-1) ** k)
        if game and left <= 3 and t0 + d < GAMES_TO: im = whip(im, (1 - (left - 1) / 3) ** 2 * 420 * (-1) ** k + 60 * (-1) ** k)
        im = grade(im, n not in ("alarm",) and not (37 <= t < 39)); fl = {0: .85, 1: .6, 2: .36, 3: .18, 4: .07}.get(j, 0) if t0 in (4, 10, 39, 45) else {0: .4, 1: .2}.get(j, 0) if 37 <= t < 39 else 0
        if fl: im = cv2.addWeighted(im, 1 - fl, np.full_like(im, 255), fl, 0)
        for a, b, kd, o_, y, rgb, al, still in say:
            if not a <= t + 1e-6 < b: continue
            i = (t - a) * FPS - o_ * 3; o = 1 if kd == "word" or still else ease((i + 1) / 7); gone = 1 if b >= LEN or kd == "word" else min(1, (b - t) * FPS / 4); lift = 0 if kd == "word" or still else int(round(70 * (1 - ease((i + 1) / 10))))
            if o <= 0: continue
            if kd in ("huge", "word") and i < 8: q = 1 + .35 * (1 - ease((i + 1) / 7)); M = cv2.getRotationMatrix2D((rgb.shape[1] / 2, rgb.shape[0] / 2), 0, q); rgb = cv2.warpAffine(rgb, M, rgb.shape[1::-1]); al = cv2.warpAffine(al, M, al.shape[1::-1])[:, :, None]
            h, w = rgb.shape[:2]; y1 = y + lift; x1 = (W - w) // 2; h = min(h, H - y1); s = im[y1:y1 + h, x1:x1 + w].astype(np.float32); s += (rgb[:h] - s) * al[:h] * (o * gone); im[y1:y1 + h, x1:x1 + w] = np.clip(s, 0, 255).astype(np.uint8)
        if look: keep.append(cv2.resize(im, (216, 384), interpolation=cv2.INTER_AREA))
        else: ff.stdin.write(im.tobytes())
    if look: R = 14; keep += [np.zeros_like(keep[0])] * (-len(keep) % R); cv2.imwrite(mp4 + ".jpg", np.vstack([np.hstack(keep[i:i + R]) for i in range(0, len(keep), R)]), [1, 88])
    else: ff.stdin.close(); ff.wait()


if __name__ == "__main__":
    if sys.argv[1] == "shoot": shoot(sys.argv[2], sys.argv[3:] or list(CLIPS) + list(SHOTS))
    else: make(sys.argv[2], sys.argv[3])
