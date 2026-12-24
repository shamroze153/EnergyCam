"""The film of the games (24 Dec 2026): every one played by the robot in the building's own rooms, and nothing filmed by a camera.

    python walk_tools/games_film.py shoot <folder> [clip ...]      the pictures and the sound of each clip (needs preview.py or light.py; TWIN_PORT)
    python walk_tools/games_film.py make <folder> <out.mp4> [words]    put together: titles, cuts on the beat, music made here
"""
import base64, json, os, sys, time
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FPS, VW, VH, DPR = 30, 400, 584, 2.5
# clip: game, level, seed, from which second, how long
CLIPS = {"hide": ("hide", 1, 5, 10.4, 4), "jinn": ("jinn", 1, 5, .3, 4), "pitch": ("pitch", 2, 3, 5.1, 4), "cricket": ("cricket", 3, 6, 36.6, 4),
         "chai": ("chai", 2, 5, 18.9, 4), "unicorn": ("unicorn", 1, 5, 39.4, 4), "tennis": ("tennis", 3, 7, 22.3, 4),
         "boss": ("jinn", 3, 6, 66.4, 2.5), "won": ("cricket", 3, 6, 41.4, 1.5), "cheer": ("unicorn", 1, 5, 120.6, 1.5)}
# the building from outside: hour from and to, distance from and to (1: as the page opens), a turn in degrees, seconds
SHOTS = {"open": (16.3, 17.35, 1.08, .68, -18, 6), "end": (17.1, 17.6, .72, .9, 20, 6)}
HIDE = "#bar,.hint,#live,#fs,.ab,#side,.kd,.og-play,.askb,.askk,.askn,.askw,[class^=ab-]{display:none!important}#shell{display:block!important;border-radius:0!important}#wrap{width:100vw!important;height:100vh!important;border-radius:0!important}"


def shoot(out, names):
    from playwright.sync_api import sync_playwright
    os.makedirs(out, exist_ok=True); t0 = time.time()
    p = sync_playwright().start(); b = p.chromium.launch(channel="msedge", args=["--use-angle=d3d11", "--enable-gpu"])
    for part in ([n for n in names if n in CLIPS], [n for n in names if n in SHOTS]):
        if not part: continue
        full = part[0] in SHOTS; c = b.new_context(viewport={"width": 432, "height": 768} if full else {"width": VW, "height": VH}, device_scale_factor=DPR); pg = c.new_page(); errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)[:200])); pg.goto("http://127.0.0.1:%s/" % os.environ.get("TWIN_PORT", "8702"), wait_until="load")
        pg.wait_for_function("window.__rooms && window.twinWalk && window.officeGames && window.twinWalk.folk && window.twinWalk.folk.ready()", timeout=90000)
        if full: pg.add_style_tag(content=HIDE); pg.wait_for_timeout(5000)
        else: pg.evaluate("window.officeGames.open()"); pg.wait_for_function("window.officeGames.film")
        for n in part:
            d = os.path.join(out, n); os.makedirs(d, exist_ok=True); shot = lambda i: pg.screenshot(path=os.path.join(d, "%04d.jpg" % i), type="jpeg", quality=92)
            if full:
                h0, h1, k0, k1, turn, secs = SHOTS[n]; N = secs * FPS; every = int(os.environ.get("EVERY", "1"))
                pg.evaluate("() => { const T = window.twinScene; T.show('outside'); if (!window.filmAt) window.filmAt = {p: T.cam.position.clone(), t: T.ctl.target.clone()}; T.ctl.enabled = false; T.R.setPixelRatio(window.devicePixelRatio); }")
                for i in range(0, N, every):
                    q = i / (N - 1); e = q * q * (3 - 2 * q)
                    pg.evaluate("""([h, k, a, lift]) => { const T = window.twinScene, A = window.filmAt, v = A.p.clone().sub(A.t).applyAxisAngle(new T.THREE.Vector3(0, 1, 0), a).multiplyScalar(k); v.y *= lift;
                        T.hour(h); T.ctl.target.copy(A.t); T.cam.position.copy(A.t).add(v); T.cam.lookAt(A.t); T.cam.setViewOffset(432, 768, 34, -70, 432, 768); T.ctl.update(); T.invalidate(200); return new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r))); }""",
                        [h0 + (h1 - h0) * q, k0 + (k1 - k0) * e, turn * (e - .5) * 3.14159 / 180, 1 - .3 * e if n == "open" else .72]); shot(i)
            else:
                g, l, s, a, secs = CLIPS[n]; pg.evaluate("([g, l, o]) => window.officeGames.film(g, l, o)", [g, l, {"seed": s, "robot": "win", "skip": max(0, a - 1.6)}]); warm = min(a, 1.6)           # (what a skip leaves hanging in the air fades first)
                pg.evaluate("r => window.twinScene.R.setPixelRatio(r)", DPR)
                for i in range(int(warm * FPS)): pg.evaluate("d => { window.officeGames.step(d); }", 1 / FPS)
                for i in range(int(secs * FPS)): pg.evaluate("d => { window.officeGames.step(d); }", 1 / FPS); shot(i)
                snd = pg.evaluate("window.officeGames.sound()"); open(os.path.join(out, n + ".wav"), "wb").write(base64.b64decode(snd.split(",")[-1])) if snd else None
            print(n, "%.0f s" % (time.time() - t0), errs[:2] or "", flush=True)
        c.close()
    sys.stdout.flush(); os._exit(0)


# ---------------------------------------------------------------- the cut: 120 beats a minute, every change on a beat
LINK, GO = "campus140h.vercel.app", "https://campus140h.vercel.app/?play"
SHOW = [("hide", 0, 4), ("open", 4, 5), ("jinn", 9, 4), ("cricket", 13, 4), ("pitch", 17, 4), ("chai", 21, 4), ("unicorn", 25, 4), ("tennis", 29, 4),
        ("boss", 33, .5), ("won", 33.5, .5), ("cheer", 34, .5), ("hide", 34.5, .5), ("end", 35, 6)]
LEN = 41
SAY = [(0, 2, "card", "", "When someone says:<br>“Quick chat?”"), (2, 4, "card", "Chhupan Chhupai", "Be a dustbin."),
       (4, 5.5, "sky", "", "Introvert?"), (5.5, 7, "sky", "", "Stay at your seat."), (7, 9, "sky", "", "There are seven games<br>in this building."),
       (9, 13, "card", "Counter Jinn", "Jinns run the ACs<br>at night."), (13, 17, "card", "Corridor Cricket", "Hit the six. Not the<br>boss’s window."),
       (17, 21, "card", "Signal ya Shor?", "Real founder,<br>or just noise?"), (21, 25, "card", "Chai Express", "Six cups. One tray.<br>Run."),
       (25, 29, "card", "Zero to Unicorn", "Three minutes<br>to a billion."), (29, "dark", "card", "Table Tennis", "One last rally…"), ("dark", 33, "night", "Table Tennis", "Load-shedding."),
       (33, 33.5, "word", "", "Catch."), (33.5, 34, "word", "", "Hit."), (34, 34.5, "word", "", "Pitch."), (34.5, 35, "word", "", "Hide."),
       (35, 41, "sky", "", "Seven games.<br>One office."), (36, 41, "foot", "", "")]
CSS = """@import url('https://fonts.googleapis.com/css2?family=Source+Serif+4:opsz,wght@8..60,400;8..60,500&family=Geist:wght@500;600&display=swap');
*{margin:0;box-sizing:border-box}body{width:1080px;background:transparent;text-align:center;font-family:'Source Serif 4',Georgia,serif;color:#1d1a16;-webkit-font-smoothing:antialiased}
.t{width:1080px;padding:0 40px}.t small{display:block;font:600 34px Geist,'Segoe UI',sans-serif;color:#8a5a32;margin:0 0 14px}.t p{font-size:92px;line-height:1.02;letter-spacing:-.02em;text-wrap:balance}
.sky p{font-size:112px}.word p{font-size:190px}.night{color:#f3d5ba}.night small{color:#b9a48f}
.foot{width:1000px;margin:0 40px;background:#fbf6ee;border-radius:44px;padding:44px;display:flex;align-items:center;gap:44px;text-align:left}.foot img{width:300px;height:300px;image-rendering:pixelated;border-radius:14px}
.foot b{display:block;font-weight:400;font-size:58px;line-height:1.05;letter-spacing:-.02em}.foot span{display:block;font:500 34px/1.4 Geist,'Segoe UI',sans-serif;color:#6d5a48;margin-top:18px}.foot i{display:inline-block;font:600 36px Geist,'Segoe UI',sans-serif;background:#8a5a32;color:#fff;border-radius:99px;padding:18px 34px;margin-top:26px}"""
Y = {"card": 66, "night": 66, "sky": 210, "word": 100, "foot": 1440}


def words(out):
    """each line of words as a picture with nothing behind it"""
    import cv2
    from playwright.sync_api import sync_playwright
    q = cv2.QRCodeEncoder.create().encode(GO); ok, png = cv2.imencode(".png", cv2.resize(q, None, fx=10, fy=10, interpolation=cv2.INTER_NEAREST)); qr = "data:image/png;base64," + base64.b64encode(png.tobytes()).decode()
    p = sync_playwright().start(); b = p.chromium.launch(channel="msedge"); pg = b.new_page(viewport={"width": 1080, "height": 700}); os.makedirs(os.path.join(out, "words"), exist_ok=True)
    body = "".join('<div id="w%d" class="t %s">%s</div>' % (i, k, ("<small>%s</small>" % a if a else "") + "<p>%s</p>" % t) if k != "foot" else
                   '<div id="w%d" class="foot"><img src="%s"><div><b>%s</b><span>Phone or laptop. No login.</span><i>Give it a try</i></div></div>' % (i, qr, LINK) for i, (_, _, k, a, t) in enumerate(SAY))
    pg.set_content("<style>%s</style>%s" % (CSS, body)); pg.wait_for_timeout(1500); pg.evaluate("document.fonts.ready.then(() => 1)")
    print("serif:", pg.evaluate("document.fonts.check(\"92px 'Source Serif 4'\")"))
    for i in range(len(SAY)): pg.locator("#w%d" % i).screenshot(path=os.path.join(out, "words", "%02d.png" % i), omit_background=True)
    b.close(); p.stop()


def music(out, dark):
    """made here from sums: a sneaking start, the building, a beat with a dhol in it, and the light that goes at `dark`"""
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
    # 0-4: on tiptoe
    for i, m in enumerate((50, None, 53, None, 56, None, 53, None, 50, None, 53, None, 57, 56, 53, None)):
        if m: put(dry, pluck(m, .7, .4), i * .25, .34, -.2 + .1 * (i % 5), .3)
    for i in range(4): put(dry, SNAP, .5 + i, .5, .25, .5)
    # 4-9: the building, and something is coming
    for t0, ms, d in ((4, (50, 57, 62, 65), 2.4), (6, (46, 58, 62, 65), 1.9), (7.5, (48, 55, 60, 64), 1.7)): put(dry, padd(ms, d), t0, .055, 0, .5)
    for i, m in enumerate((74, 77, 81, 77, 74, 69, 72, 77, 81, 84)): put(dry, pluck(m, 1, 1.1), 4 + i * .5, .15, .3 * (-1) ** i, .6)
    for i in range(8): put(dry, NA, 8 + i * s, .1 + .035 * i, .2, .2)
    climb(6.6, 2.35, .5); hit(9, .8)
    # 9-33: six games
    ROOT = (38, 38, 34, 36, 38, 38, 41, 36, 38, 38, 34, 36); A = (74, 0, 0, 77, 0, 74, 0, 72, 0, 0, 69, 0, 72, 0, 74, 0); C = (81, 0, 79, 77, 0, 0, 74, 0, 77, 0, 74, 72, 0, 69, 0, 0); DHOL = "G..NG.N.G.GNG.NN"
    for bar in range(12):
        t0 = 9 + bar * 2; clip = bar // 2; r = ROOT[bar]
        for i in range(16):
            u = t0 + i * s
            if u >= dark: continue
            chai = clip == 3
            if i % 4 == 0 and not (chai and i % 8): put(low, KICK, u, .95)
            if i % 8 == 4: put(dry, CLAP, u, .34, 0, .25)
            if clip >= 1 and i % 4 == 2: put(dry, HAT, u, .3, .3)
            if clip >= 2 and i % 2: put(dry, HAT, u, .1, -.3)
            if i % 4 != 0 and i % 2 == 0 or i % 16 in (7, 15): put(low, bass(r + (12 if i % 16 == 15 else 0), .2), u, .42)
            if clip in (2, 3, 4, 5) or bar % 2:
                c = DHOL[i]
                if c == "G": put(dry, GE, u, .3, -.15, .1)
                if c == "N": put(dry, NA, u, .2, .25, .15)
            m = (A if (bar % 2 == 0) else C)[i]
            if m: put(dry, pluck(m + (12 if clip == 4 and i % 4 else 0), 1.5 if chai else 1.1, .7), u, .2, .25 * (-1) ** i, .3)
        if t0 < dark: put(dry, padd((r + 24, r + 31, r + 36), min(2.2, dark - t0)), t0, .035, 0, .3)
    # the light goes: everything runs down, then only a heart and the ball
    t = T(.9); put(dry, np.tanh(2 * np.sin(2 * np.pi * np.cumsum(300 * np.exp(-t * 4.2) + 28) / SR)) * np.exp(-t * 2.2), dark, .3, 0, .3)
    k = dark + .75
    while k < 32.4:
        for d, g in ((0, .5), (.17, .33)): put(low, np.sin(2 * np.pi * 52 * T(.2)) * np.exp(-T(.2) * 22), k + d, g)
        k += .75
    climb(32.0, .95, .3)
    # 33-35: four blows; 35: home
    for i in range(4):
        hit(33 + i * .5, .6); put(dry, CLAP, 33 + i * .5, .3, 0, .3)
        for j, c in enumerate("GNNN"): put(dry, GE if c == "G" else NA, 33 + i * .5 + j * s, .3 if c == "G" else .16 + .04 * i, .2 * (-1) ** j, .1)
    hit(35, .85); put(dry, padd((50, 57, 62, 66, 69), 6), 35, .05, 0, .6)
    for i, m in enumerate((62, 66, 69, 74, 78, 81, 86)): put(dry, pluck(m, 1.2, 2.6), 35 + i * .125, .2, -.45 + .15 * i, .6)
    for bar in range(2):
        for i in range(16):
            u = 36 + bar * 2 + i * s; c = DHOL[i]
            if i % 4 == 0: put(low, KICK, u, .6)
            if c == "G": put(dry, GE, u, .18, -.15, .1)
            if c == "N": put(dry, NA, u, .11, .25, .15)
            if i % 4 != 0 and i % 2 == 0: put(low, bass((38, 43)[bar], .2), u, .28)
        for i, m in enumerate((78, 0, 0, 81, 0, 78, 0, 76, 0, 0, 74, 0, 76, 0, 78, 0) if bar == 0 else (79, 0, 0, 78, 0, 76, 0, 74, 0, 0, 0, 0, 0, 0, 0, 0)):
            if m: put(dry, pluck(m, 1.1, .9), 36 + bar * 2 + i * s, .16, .2 * (-1) ** i, .4)
    hit(40, .5); [put(dry, pluck(m, 1.2, 2.4), 40, .16, p, .6) for m, p in ((62, -.3), (69, 0), (74, .2), (78, .4))]
    for a, t0, d in SHOW[2:8]: w = nz(.3) * np.hanning(len(T(.3))); put(dry, band(w, 700, 3500), t0 - .16, .35, 0, .2)
    # each game's own sounds, from the film itself
    for n, t0, d in SHOW:
        f = os.path.join(out, n + ".wav")
        if not os.path.exists(f): continue
        w = wave.open(f); x = np.frombuffer(w.readframes(w.getnframes()), "<i2").reshape(-1, 2) / 32768.0; r0 = w.getframerate(); a = int((min(CLIPS[n][3], 1.6) + (1.5 if t0 == 34.5 else 0)) * r0)
        x = x[a:a + int((d + .15) * r0)]; k = np.arange(int(len(x) * SR / r0)) * r0 / SR; y = np.stack([np.interp(k, np.arange(len(x)), x[:, c]) for c in (0, 1)], 1); y *= np.clip((len(y) - np.arange(len(y))) / (.12 * SR), 0, 1)[:, None]
        i = int(t0 * SR); pk = np.sqrt((y ** 2).mean()) + 1e-4; g = min(3.0, .085 / pk) * (1.5 if n == "hide" else 1); game[i:i + len(y)] += y * g
    # the beat pushes the rest down a little; a room round it; and one loudness
    e = np.ones(N + pad)
    for b in np.arange(9, min(dark, 33), .5): i = int(b * SR); q = T(.26); e[i:i + len(q)] = np.minimum(e[i:i + len(q)], .55 + .45 * (q / .26) ** .7)
    ir = np.exp(-T(1.1) * 5) * np.clip(T(1.1) / .008, 0, 1); rv = np.zeros_like(wet); n = len(wet) + len(ir)
    for c in (0, 1): h = band(rng.normal(0, 1, len(ir)), 300, 6000) * ir; h /= np.sqrt((h ** 2).sum()); rv[:, c] = np.fft.irfft(np.fft.rfft(wet[:, c], n) * np.fft.rfft(h, n), n)[:len(wet)]
    o = ((dry + .5 * rv) * e[:, None] + low + game)[:N]; o *= np.clip((LEN - np.arange(N) / SR) / .5, 0, 1)[:, None]; o = np.tanh(o / np.percentile(np.abs(o), 99.5) * .95) * .9
    f = os.path.join(out, "film.wav"); w = wave.open(f, "wb"); w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((o * 32767).astype("<i2").tobytes()); w.close()
    db = lambda x: [round(20 * np.log10(np.sqrt((x[int(a * SR):int((a + 1) * SR)] ** 2).mean()) + 1e-6)) for a in range(LEN)]; print("dB by second", db(o)); print("games alone ", db(game)); return f


def make(out, mp4):
    import subprocess
    import cv2, imageio_ffmpeg
    import numpy as np
    pics = {n: sorted(os.path.join(out, n, x) for x in os.listdir(os.path.join(out, n))) for n, _, _ in SHOW}
    m = np.array([cv2.imread(x, cv2.IMREAD_REDUCED_GRAYSCALE_8).mean() for x in pics["tennis"]]); at = int(np.argmax(m < m[:15].mean() * .6)); dark = 29 + at / FPS; print("the light goes at %.2f" % dark)
    if not os.path.exists(os.path.join(out, "words", "%02d.png" % (len(SAY) - 1))) or "words" in sys.argv: words(out)
    snd = music(out, dark); say = []
    for i, (a, b, k, _, _) in enumerate(SAY):
        p = cv2.imread(os.path.join(out, "words", "%02d.png" % i), cv2.IMREAD_UNCHANGED).astype(np.float32); say.append((dark if a == "dark" else a, dark if b == "dark" else b, k, p[:, :, :3], p[:, :, 3:] / 255))
    W, H, cx, cy, cw, ch = 1080, 1920, 40, 400, 1000, 1460
    def ground(c, sh):                                                  # the paper, with the card's shadow on it
        g = np.zeros((H, W), np.float32); cv2.rectangle(g, (cx + 10, cy + 34), (cx + cw - 10, cy + ch + 16), 1, -1); g = cv2.GaussianBlur(g, (0, 0), 30)[:, :, None] * sh; return np.array(c, np.float32) * (1 - g)
    paper, night = ground((228, 239, 246), .28), ground((26, 18, 14), .5)
    mask = np.zeros((ch * 2, cw * 2), np.uint8); r = 88; cv2.rectangle(mask, (r, 0), (cw * 2 - r, ch * 2), 255, -1); cv2.rectangle(mask, (0, r), (cw * 2, ch * 2 - r), 255, -1)
    for x, y in ((r, r), (cw * 2 - r - 1, r), (r, ch * 2 - r - 1), (cw * 2 - r - 1, ch * 2 - r - 1)): cv2.circle(mask, (x, y), r, 255, -1)
    mask = cv2.resize(mask, (cw, ch), interpolation=cv2.INTER_AREA)[:, :, None].astype(np.float32) / 255
    ff = subprocess.Popen([imageio_ffmpeg.get_ffmpeg_exe(), "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", "%dx%d" % (W, H), "-r", str(FPS), "-i", "-", "-i", snd, "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", "-shortest", mp4], stdin=subprocess.PIPE)
    look = os.environ.get("LOOK"); keep = []; ease = lambda q: 1 - (1 - min(1, max(0, q))) ** 3
    for f in range(LEN * FPS):
        t = f / FPS; n, t0, d = [x for x in SHOW if x[1] <= t + 1e-6][-1]; j = f - int(round(t0 * FPS)); full = n in SHOTS
        if look and f % int(look): continue
        P = pics[n]; q = P[min(len(P) - 1, j + (45 if t0 == 34.5 else 0) + (30 if n == "open" else 0))]; im = cv2.imread(q)
        if full: fr = im.astype(np.float32) if im.shape[:2] == (H, W) else cv2.resize(im, (W, H)).astype(np.float32)
        else:
            z = 1 + .05 * (1 - ease(j / 9)); a = cv2.getRotationMatrix2D((cw / 2, ch / 2), 0, z); im = cv2.warpAffine(im, a, (cw, ch), flags=cv2.INTER_LINEAR) if z > 1.001 else im
            k = min(1, max(0, (t - dark) / .3)) if 29 <= t < 33 else 0; fr = (paper if k == 0 else night if k == 1 else paper * (1 - k) + night * k).copy()
            c = fr[cy:cy + ch, cx:cx + cw]; c += (im.astype(np.float32) - c) * mask
        if j < 3 and f and not full: fr += (255 - fr) * (.28 * (1 - j / 3)) if t < 29.1 or t >= 33 else 0
        for a, b, k, rgb, al in say:
            if not a <= t + 1e-6 < b: continue
            i = (t - a) * FPS; o = 1 if k == "word" else ease((i + 1) / 8); lift = 0 if k == "word" else int(round(46 * (1 - ease((i + 1) / 11)))); out_ = 1 if b >= LEN else min(1, (b - t) * FPS / 4) if k != "word" else 1
            h, w = rgb.shape[:2]; y, x = Y[k] + lift, (W - w) // 2
            if k in ("card", "night"): y += max(0, (320 - h) // 2)
            h = min(h, H - y); s = fr[y:y + h, x:x + w]; s += (rgb[:h] - s) * al[:h] * (o * out_)
        fr = np.clip(fr, 0, 255).astype(np.uint8)
        if look: keep.append(cv2.resize(fr, (216, 384), interpolation=cv2.INTER_AREA))
        else: ff.stdin.write(fr.tobytes())
    ff.stdin.close(); ff.wait()
    if look: R = 14; keep += [np.zeros_like(keep[0])] * (-len(keep) % R); cv2.imwrite(mp4 + ".jpg", np.vstack([np.hstack(keep[i:i + R]) for i in range(0, len(keep), R)]), [1, 88])


if __name__ == "__main__":
    if sys.argv[1] == "shoot": shoot(sys.argv[2], sys.argv[3:] or list(CLIPS) + list(SHOTS))
    else: make(sys.argv[2], sys.argv[3])
