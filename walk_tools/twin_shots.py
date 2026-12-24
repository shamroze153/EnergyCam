"""The same views of the 3D as pictures, to lay a change beside what was there (same camera, same size, same
made-up people and ACs). Needs walk_tools/preview.py running (TWIN_PORT if not 8652).
usage: python walk_tools/twin_shots.py <folder> <tag> [phone|laptop] [part of a view's name ...]
Keep the folder under frames/ (local, git-ignored).  23 Dec 2026."""
import os, sys
from playwright.sync_api import sync_playwright

URL = "http://127.0.0.1:%s/frame" % (os.environ.get("TWIN_PORT") or 8652)
OUT, TAG = sys.argv[1], sys.argv[2]; PHONE = "phone" in sys.argv; ONLY = [a for a in sys.argv[3:] if a not in ("phone", "laptop")]
os.makedirs(OUT, exist_ok=True)
UA = "Mozilla/5.0 (Linux; Android 13; Pixel 7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Mobile Safari/537.36"
# [name, the view, the camera and what it looks at in plan metres (x, height, z), or None for the view's own]
VIEWS = [("outside", "outside", None), ("outside_near", "outside", [[-9.0, 6.5, -13.0], [12.0, 3.0, 6.0]]), ("garden", "outside", [[4.0, 3.2, 5.0], [16.0, 1.4, 13.0]]),
         ("whole", "both", None), ("ground", "floor:0", None), ("ground_near", "floor:0", [[14.0, 9.0, 12.0], [22.0, 0.5, 26.0]]),
         ("first", "floor:1", None), ("basement", "floor:-1", None), ("cafe", "floor:2", None),
         ("room_creative", "Creative Room", None), ("room_basement", "Basement", None), ("room_reception", "140-H Reception", None), ("room_low", "Marketing", "low")]
LIVE = """() => { const f = document.querySelector('iframe').contentWindow, D = f.twinScene.D, rooms = {}; let k = 5;
  for (const r of D.rooms) { k = (k * 7919 + 13) % 104729; const n = r.w > 0 && r.kind !== 'skylight' ? k % 6 : 0; rooms[r.name] = {p: n, st: n ? 'occupied' : 'empty', ac: r.ac === 'none' ? 'none' : ['on', 'off', 'unknown'][(k >> 3) % 3], src: 'camera', age: 20, pts: []}; }
  window.__twinLive = {v: Date.now() / 1000, at: '21:40', pass_at: '21:38', rooms, on: {}, photos: {}}; }"""
CAM = """([c, room]) => { const T = window.twinScene, P = p => [T.MX * (p[0] - T.cx), p[1], p[2] - T.cz];
  if (c === 'low') { const r = T.rooms[room], y = (r.level || 0) * T.LEVEL; c = [[r.x + r.w * 0.12, y + 1.9, r.z + r.d * 0.1], [r.x + r.w * 0.6, y + 0.8, r.z + r.d * 0.62]]; }
  T.ctl.minDistance = 0.5; T.cam.position.set(...P(c[0])); T.ctl.target.set(...P(c[1])); T.ctl.update(); T.invalidate(1500); }"""

with sync_playwright() as p:
    b = p.chromium.launch(channel="msedge", args=["--use-angle=d3d11", "--enable-gpu"])
    ctx = b.new_context(viewport={"width": 390, "height": 800}, device_scale_factor=2, is_mobile=True, has_touch=True, user_agent=UA) if PHONE \
        else b.new_context(viewport={"width": 1211, "height": 900})
    pg = ctx.new_page(); errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)[:300])); pg.on("console", lambda m: errs.append(m.text[:200]) if m.type in ("error", "warning") else None)
    pg.goto(URL, wait_until="load"); fr = pg.frames[1]
    fr.wait_for_function("window.__rooms && window.twinWalk", timeout=300000); pg.wait_for_timeout(6000)
    pg.evaluate(LIVE); pg.wait_for_timeout(4500)
    name = lambda n: os.path.join(OUT, "%s_%s_%s.png" % (n, TAG, "phone" if PHONE else "laptop"))
    for n, v, c in VIEWS:
        if ONLY and not any(o in n for o in ONLY): continue
        fr.evaluate("v => window.twinScene.show(v)", v); pg.wait_for_timeout(3500)
        if c: fr.evaluate(CAM, [c, v]); pg.wait_for_timeout(2500)
        pg.screenshot(path=name(n)); print(name(n), fr.evaluate("window.__rooms.draws()"), flush=True)
    if not ONLY or any("walk" in o for o in ONLY):
        fr.evaluate("window.twinScene.show('floor:0')"); pg.wait_for_timeout(2500)
        fr.evaluate("window.twinWalk.st.toggle()"); pg.wait_for_timeout(5000)
        for n, l, at, yaw, m in (("walk_over", 0, [12.0, 9.0], 1.5708, "over"), ("walk_close", 0, [12.0, 9.0], 1.5708, "close"), ("walk_office", 0, [21.0, 23.5], 1.2, "close"), ("walk_basement", -1, [14.0, 38.5], 1.5708, "close"), ("walk_cafe", 2, [14.0, 24.0], 0.6, "close")):
            if ONLY and not any(o in n for o in ONLY): continue
            fr.evaluate("([l, p, y]) => window.twinWalk.go(l, p, y)", [l, at, yaw]); pg.wait_for_timeout(4500); fr.evaluate("m => window.twinWalk.st.camMode(m)", m); pg.wait_for_timeout(4500)
            pg.screenshot(path=name(n)); print(name(n), fr.evaluate("window.__rooms.draws()"), flush=True)
    print("errors", errs[:6]); b.close()
