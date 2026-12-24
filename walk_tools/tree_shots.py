"""The 3D's trees as pictures, at eye height and from the walk (needs walk_tools/preview.py; TWIN_PORT if not 8652).
usage: python walk_tools/tree_shots.py <folder> <tag> [phone] [hour=16] [part of a view's name ...]
Keep the folder under frames/ (local, git-ignored).  24 Dec 2026."""
import os, sys
from playwright.sync_api import sync_playwright

URL = "http://127.0.0.1:%s/frame" % (os.environ.get("TWIN_PORT") or 8652)
OUT, TAG = sys.argv[1], sys.argv[2]; PHONE = "phone" in sys.argv; HOUR = next((float(a[5:]) for a in sys.argv if a.startswith("hour=")), 16.0)
ONLY = [a for a in sys.argv[3:] if a != "phone" and not a.startswith("hour=")]; os.makedirs(OUT, exist_ok=True)
# name, the view, the eye and what it looks at in plan metres (x, height, z)
VIEWS = [("under", "outside", [19.0, 1.65, 9.4], [21.8, 3.3, 14.5]), ("trunk", "outside", [20.9, 1.6, 13.3], [22.06, 1.9, 14.5]), ("lawn", "outside", [2.2, 1.7, 8.8], [20.0, 2.0, 11.0]),
         ("street", "outside", [9.4, 1.7, -11.8], [2.5, 2.2, -6.4]), ("alley", "outside", [-1.6, 1.6, 14.4], [-2.75, 1.3, 20.0]), ("courtyard", "floor:0", [20.2, 1.7, 24.4], [23.6, 3.2, 27.6]), ("beds", "outside", [23.6, 1.6, 6.4], [27.2, 0.5, 2.0]), ("pool", "outside", [16.9, 1.6, 9.0], [20.6, 0.6, 12.2]), ("above", "outside", None, None), ("ground", "floor:0", None, None)]
WALK = [("walk_under", 0, [19.4, 10.2], 2.6, "close"), ("walk_street", 0, [5.6, -9.6], -2.4, "close"), ("walk_court", 0, [20.9, 24.2], 2.5, "close")]
CAM = """([eye, at]) => { const T = window.twinScene, P = p => [T.MX * (p[0] - T.cx), p[1], p[2] - T.cz]; T.ctl.minDistance = 0.1; T.ctl.maxPolarAngle = 3.1; T.cam.position.set(...P(eye)); T.ctl.target.set(...P(at)); T.ctl.update(); T.invalidate(1500); }"""

with sync_playwright() as p:
    b = p.chromium.launch(channel="msedge", args=["--use-angle=d3d11", "--enable-gpu"])
    ctx = b.new_context(viewport={"width": 390, "height": 800}, device_scale_factor=2, is_mobile=True, has_touch=True) if PHONE else b.new_context(viewport={"width": 1211, "height": 900})
    pg = ctx.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)[:300])); pg.on("console", lambda m: errs.append(m.text[:300]) if m.type in ("error", "warning") and "404" not in m.text else None)
    pg.goto(URL, wait_until="load"); fr = pg.frames[1]; fr.wait_for_function("window.__rooms && window.twinWalk", timeout=300000); pg.wait_for_timeout(4000)
    name = lambda n: os.path.join(OUT, "tree_%s_%s_%s.png" % (n, TAG, "phone" if PHONE else "laptop"))
    for n, v, eye, at in VIEWS:
        if ONLY and not any(o in n for o in ONLY): continue
        fr.evaluate("v => window.twinScene.show(v)", v); pg.wait_for_timeout(900)
        try: fr.wait_for_function("!window.__rooms.join || window.__rooms.join().todo === 0", timeout=60000)
        except Exception: print("still filling", n)
        fr.evaluate("h => window.twinScene.hour && window.twinScene.hour(h)", HOUR); pg.wait_for_timeout(2600)
        if eye: fr.evaluate(CAM, [eye, at]); pg.wait_for_timeout(1800)
        pg.screenshot(path=name(n)); print(name(n), fr.evaluate("window.__rooms.draws()"), flush=True)
    todo = [w for w in WALK if not ONLY or any(o in w[0] for o in ONLY)]
    if todo:
        fr.evaluate("window.twinScene.show('floor:0')"); pg.wait_for_timeout(1500); fr.evaluate("window.twinWalk.st.toggle()"); pg.wait_for_timeout(5000)
        for n, l, at, yaw, m in todo:
            fr.evaluate("([l, p, y]) => window.twinWalk.go(l, p, y)", [l, at, yaw]); pg.wait_for_timeout(3000); fr.evaluate("m => window.twinWalk.st.camMode(m)", m); pg.wait_for_timeout(3000)
            pg.screenshot(path=name(n)); print(name(n), fr.evaluate("window.__rooms.draws()"), flush=True)
    print("errors", errs[:6]); b.close()
