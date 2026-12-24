"""The people of the 3D, looked at and measured the same way any time.  24 Dec 2026.

Needs walk_tools/preview.py running (TWIN_PORT if not 8652).
usage: python walk_tools/people_try.py <folder> [390] [dark] [prof] [only=arm,desk,...]
  pictures   one at arm's length, a desk row, two standing, the cafe, the walker from behind and from the front,
             into <folder> (local, never in git); 390 = a phone's width, dark = the dark theme
  prof       no pictures: 40 people on the ground floor, the floor turned and walked, the frames measured
             (390: a phone's screen and a processor four times slower), written to <folder>/people_prof_*.json
It fails (exit 1) on an error of the page, a NaN in a place or a bone, feet more than 2 cm off the floor, or hips
more than 3 cm off the seat they are on.  No camera picture, nobody's name: rooms are filled with a number."""
import json, os, re, sys, time
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
ARGS = sys.argv[1:]
OUT = os.path.abspath([a for a in ARGS if a not in ("390", "dark", "prof") and not a.startswith("only=") and not a.startswith("tag=")][0])
PHONE, DARK, PROF = "390" in ARGS, "dark" in ARGS, "prof" in ARGS
ONLY = [x for a in ARGS if a.startswith("only=") for x in a[5:].split(",")]
TAG = "".join("_" + a[4:] for a in ARGS if a.startswith("tag="))
os.makedirs(OUT, exist_ok=True)
URL = "http://127.0.0.1:%s/frame" % (os.environ.get("TWIN_PORT") or 8652)
UA = "Mozilla/5.0 (Linux; Android 13; Pixel 7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Mobile Safari/537.36"
SRC = open(os.path.join(HERE, "twin_prof.py"), encoding="utf-8").read()          # the same hook and the same turn as twin_prof
HOOK = re.search(r'HOOK = r"""(.*?)"""', SRC, re.S).group(1)
TURN = re.search(r'TURN = """(.*?)"""', SRC, re.S).group(1)

FILL = {"Creative Room": 9, "Basement": 14, "140-H Reception": 5, "140-H Board Room": 6, "Prompt Cafe": 12, "Marketing": 9, "AutoOS": 6, "Mosque": 3}
LIVE = """over => { const el = document.querySelector('iframe'), f = el ? el.contentWindow : window, D = f.twinScene.D, rooms = {};
  for (const r of D.rooms) { const n = over[r.name] || 0; rooms[r.name] = {p: n, st: n ? 'occupied' : 'empty', ac: r.ac === 'none' ? 'none' : 'off', src: 'camera', age: 20, pts: []}; }
  window.__twinLive = {v: Date.now() / 1000, at: '21:40', pass_at: '21:38', rooms, on: {}, photos: {}}; }"""
# n people on the floor of level l, over its places by their size
FLOOR = """([l, n]) => { const D = window.twinScene.D, R = D.rooms.filter(r => (r.level || 0) === l && r.w > 0 && !['skylight', 'outdoor', 'garden'].includes(r.kind) && r.w * r.d > 6 && r.w * r.d < 160).sort((a, b) => a.name < b.name ? -1 : 1);
  const a = R.map(r => r.w * r.d), s = a.reduce((x, y) => x + y, 0), out = {}; let left = n; R.forEach((r, i) => { const k = Math.min(left, Math.round(n * a[i] / s)); out[r.name] = k; left -= k; }); for (let i = 0; left > 0; i = (i + 1) % R.length) { out[R[i].name]++; left--; } return out; }"""
# the camera before figure k of a room, `dist` metres off, turned `side` to it, at its own eyes' height
LOOK = """([room, k, dist, up, side, aim, stand]) => { const T = window.twinScene, g = T.groups[room], V = T.THREE.Vector3; let L = []; g.traverse(o => { if (o.userData.person) L.push(o); });
  if (stand != null) { const s = L.filter(o => !!o.userData.fig[0] === !stand); if (s.length) L = s; }
  if (!L.length) return null; const o = L[k % L.length]; g.updateMatrixWorld(true); const p = new V().setFromMatrixPosition(o.matrixWorld), a = side * Math.PI / 180;
  const f = new V(Math.sin(a), 0, -Math.cos(a)).applyMatrix4(new T.THREE.Matrix4().extractRotation(o.matrixWorld)).normalize(), sit = o.userData.fig[0], hy = p.y + (sit ? 1.17 : 1.55) + (aim || 0);
  T.ctl.minDistance = 0.2; T.ctl.maxPolarAngle = 3; T.ctl.target.set(p.x, hy, p.z); T.cam.position.set(p.x + f.x * dist, hy + up, p.z + f.z * dist); T.ctl.update(); T.invalidate(2500); return [L.length, sit, o.userData.fig[1]]; }"""
CHECK = "() => window.twinWalk.people ? window.twinWalk.people() : null"
SHOTS = [("arm", "Creative Room", 0, 0.95, 0.04, 20, -0.02, None), ("arm2", "Marketing", 2, 0.95, 0.04, -25, -0.02, None), ("two_m", "Marketing", 4, 2.0, 0.2, 35, -0.25, None),
         ("desk", "Creative Room", 4, 3.4, 0.9, 40, -0.35, None), ("typing", "Basement", 3, 1.5, 0.5, 80, -0.35, None), ("back", "Creative Room", 2, 1.7, 0.35, 160, -0.2, None),
         ("stand", "140-H Reception", 0, 3.0, 0.1, 15, -0.55, True), ("stand2", "Prompt Cafe", 1, 2.6, 0.1, 30, -0.45, True), ("sofa", "140-H Reception", 1, 2.4, 0.2, 15, -0.45, False),
         ("board", "140-H Board Room", 1, 2.4, 0.5, 20, -0.25, None), ("cafe", "Prompt Cafe", 1, 2.6, 0.4, 25, -0.3, None), ("cafe2", "Prompt Cafe", 5, 4.2, 1.2, -35, -0.45, None), ("base", "Basement", 5, 4.0, 1.3, 35, -0.4, None)]
fails = []


def fail(s):
    fails.append(s); print("FAIL", s, flush=True)


def check(fr, where):
    """feet on the floor, hips on the seat, no NaN: the page's own figures as they are posed (none in an older page)"""
    c = fr.evaluate(CHECK)
    if not c: return
    bad = [x for x in c if x.get("nan") or abs(x["feet"]) > 0.02 or (x["sit"] and abs(x["hips"]) > 0.03)]
    print("  %s: %d people looked at, %d wrong" % (where, len(c), len(bad)), flush=True)
    for x in bad[:6]: fail("%s: %s" % (where, json.dumps(x)))


with sync_playwright() as p:
    b = p.chromium.launch(channel="msedge", args=["--use-angle=d3d11", "--enable-gpu", "--enable-precise-memory-info", "--enable-webgl-developer-extensions", "--enable-privileged-webgl-extension"])
    ctx = b.new_context(viewport={"width": 390, "height": 800}, device_scale_factor=2, is_mobile=True, has_touch=True, user_agent=UA) if PHONE else b.new_context(viewport={"width": 1211, "height": 900})
    pg = ctx.new_page(); errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)[:300]))
    pg.on("console", lambda m: errs.append(m.text[:300]) if m.type in ("error", "warning") and "404" not in m.text and "GPU stall" not in m.text else None)
    if PROF:
        pg.add_init_script(HOOK)
        if PHONE: ctx.new_cdp_session(pg).send("Emulation.setCPUThrottlingRate", {"rate": 4})
    pg.goto(URL + ("?dark=1" if DARK else ""), wait_until="commit")
    t0 = time.time()
    while time.time() - t0 < 180:
        fr = pg.frames[1] if len(pg.frames) > 1 else None
        try:
            if fr and fr.evaluate("!!(window.__rooms && window.twinWalk && document.getElementById('load').style.display === 'none')"): break
        except Exception:
            pass
        pg.wait_for_timeout(200)
    pg.wait_for_timeout(12000 if PHONE else 7000)                       # the people, the plants, the studio light
    if PROF:
        out = {}

        def row(name, m):
            out[name] = m; print("%-16s" % name, "  ".join("%s %s" % (k, m[k]) for k in ("n", "med", "p95", "cpu", "cpu95", "gpu", "gpu95", "calls", "tris", "long") if k in m), flush=True)
        for n in (0, 40):
            pg.evaluate(LIVE, fr.evaluate(FLOOR, [0, n])); fr.evaluate("window.twinScene.show('floor:0')"); time.sleep(11 if PHONE and not n else 7)
            fr.evaluate(TURN, [400, 0.7]); row("floor, %d" % n, fr.evaluate(TURN, [5000, 0.5])); row("floor, %d again" % n, fr.evaluate(TURN, [5000, 0.5]))
            fr.evaluate("window.__P.start()"); time.sleep(4); m = fr.evaluate("window.__P.stop()"); row("stands, %d" % n, m)
        fr.evaluate("window.twinWalk.st.toggle()"); time.sleep(7 if PHONE else 4)
        for name, l, room in (("walk, creative", 0, "Creative Room"), ("walk, marketing", 0, "Marketing")):
            at = fr.evaluate("n => { const r = window.twinScene.rooms[n]; return [r.x + r.w * 0.5, r.z + r.d * 0.5]; }", room)
            fr.evaluate("([l, p, y]) => window.twinWalk.go(l, p, y)", [l, at, 1.5708]); time.sleep(6 if PHONE else 3)
            fr.evaluate("window.__P.start()"); fr.evaluate("window.twinWalk.st.keys.KeyW = true"); time.sleep(2); fr.evaluate("window.twinWalk.st.keys.KeyA = true"); time.sleep(2)
            fr.evaluate("window.twinWalk.st.keys = {}"); row(name, fr.evaluate("window.__P.stop()"))
        out["mem"] = fr.evaluate("window.__P.mem()"); print("memory", out["mem"])
        json.dump(out, open(os.path.join(OUT, "people_prof%s_%s.json" % (TAG, "390" if PHONE else "1211")), "w"), indent=1)
    else:
        name = lambda n: os.path.join(OUT, "%s%s%s%s.png" % (n, TAG, "_390" if PHONE else "", "_dark" if DARK else ""))
        pg.evaluate(LIVE, FILL); pg.wait_for_timeout(3500); last = None
        for n, room, k, dist, up, side, aim, stand in SHOTS:
            if ONLY and n not in ONLY: continue
            if room != last: fr.evaluate("v => window.twinScene.show(v)", room); pg.wait_for_timeout(2600); last = room
            got = fr.evaluate(LOOK, [room, k, dist, up, side, aim, stand]); pg.wait_for_timeout(1500)
            pg.screenshot(path=name(n)); print(n, got, fr.evaluate("window.__rooms.draws()"), flush=True); check(fr, n)
        if not ONLY or "floor" in ONLY:
            fr.evaluate("window.twinScene.show('floor:0')"); pg.wait_for_timeout(5000); pg.screenshot(path=name("floor")); print("floor", fr.evaluate("window.__rooms.draws()"), flush=True); check(fr, "floor")
        if not ONLY or "walk" in ONLY:
            fr.evaluate("window.twinScene.show('floor:0')"); pg.wait_for_timeout(1500)
            fr.evaluate("window.twinWalk.st.toggle()"); pg.wait_for_timeout(5000)
            fr.evaluate("([l, p, y]) => window.twinWalk.go(l, p, y)", [0, [12.0, 9.0], 1.5708]); pg.wait_for_timeout(4000); fr.evaluate("m => window.twinWalk.st.camMode(m)", "close"); pg.wait_for_timeout(2500)
            pg.screenshot(path=name("walk_back"))
            for n, turn, dist, pitch in (("walk_front", 0.5, 2.6, 0.1), ("walk_face", 0.45, 1.3, 0.05)):
                fr.evaluate("([t, d, p]) => { const s = window.twinWalk.st; s.head0 = s.head0 == null ? s.head : s.head0; s.head = s.head0 + Math.PI - t; s.dist = d; s.pitch = p; s.cam = true; window.twinWalk.invalidate(1200); }", [turn, dist, pitch]); pg.wait_for_timeout(2300)
                pg.screenshot(path=name(n))
            fr.evaluate("() => { const s = window.twinWalk.st; s.head = s.head0; s.dist = 3.2; s.pitch = 0.2; s.cam = true; s.keys.KeyW = true; }"); pg.wait_for_timeout(900); pg.screenshot(path=name("walk_going")); fr.evaluate("window.twinWalk.st.keys = {}")
            at = fr.evaluate("n => { const r = window.twinScene.rooms[n]; return [r.x + r.w * 0.5, r.z + r.d * 0.45]; }", "Marketing")
            fr.evaluate("([l, p, y]) => window.twinWalk.go(l, p, y)", [0, at, 0]); pg.wait_for_timeout(5000); pg.screenshot(path=name("walk_office")); print("walk", fr.evaluate("window.__rooms.draws()"), flush=True); check(fr, "walk")
    for e in errs[:8]: fail("the page: " + e)
    b.close()
print("wrong: %d" % len(fails) if fails else "all right")
sys.exit(1 if fails else 0)
