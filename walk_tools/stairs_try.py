"""Walk at every stair from several sides, holding W as a person would, and check the climb starts
and ends on the next floor; then the genset yard walked into and the fire drill's reach check.
Needs walk_tools/preview.py running.  usage: python walk_tools/stairs_try.py
13 Dec 2026: all nine approaches reached the next floor (H 8.5 s, Commons 6 s, Cafe 7 s).
14 Dec: W is held all the way up (a stair is walked by the player now, not played)."""
import os, time, json
from playwright.sync_api import sync_playwright

TRIES = [("H west side", 0, [27.4, 17.5], 1.5708), ("H front", 0, [29.6, 14.9], 3.1416), ("H back", 0, [29.6, 21.0], 0.0),
         ("H foot", 0, [27.0, 19.8], 1.5708), ("Cafe east", 1, [27.5, 16.25], -1.5708), ("Cafe back", 1, [25.5, 21.0], 0.0),
         ("Steel stair, yard", 0, [-0.3, -1.0], 1.5708), ("Steel stair, garden", 0, [1.9, 3.7], 0.0),
         ("Steel stair, street", 0, [1.9, -3.45], 3.1416)]
# (24 Dec: the floor is made ready while the page stays free: waited for, not guessed)
def READY(pg): pg.wait_for_timeout(300); pg.wait_for_function("window.twinWalk.st.on && !window.twinWalk.st.busy", timeout=60000); pg.wait_for_timeout(1500)


with sync_playwright() as p:
    b = p.chromium.launch(channel="msedge", args=["--use-angle=d3d11", "--enable-gpu"])
    pg = b.new_page(viewport={"width": 1000, "height": 700}); errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto("http://127.0.0.1:%s/" % (os.environ.get("TWIN_PORT") or 8652), wait_until="load")
    pg.wait_for_function("window.__rooms && window.twinWalk", timeout=300000); time.sleep(5)
    pg.evaluate("window.twinWalk.st.toggle()"); READY(pg); pg.locator("canvas").first.focus()
    pg.evaluate("window.__ft = []; (function f(t) { window.__ft.push(t); requestAnimationFrame(f); })(performance.now());")
    for name, l, at, yaw in TRIES:
        pg.evaluate("([l, p, y]) => window.twinWalk.go(l, p, y)", [l, at, yaw]); READY(pg)
        t0 = pg.evaluate("performance.now()"); pg.keyboard.down("KeyW"); started = None
        for k in range(40):
            time.sleep(0.1)
            if pg.evaluate("!!window.twinWalk.st.climb"): started = round((k + 1) * 0.1, 1); break
        done = None
        if started:
            for k in range(60):
                time.sleep(0.5)
                if pg.evaluate("(() => { const s = window.twinWalk.st; return !s.climb && !s.busy && s.l === %d; })()" % (l + 1)): done = (k + 1) * 0.5; break
        pg.keyboard.up("KeyW")   # (14 Dec: a stair is walked while W is held -- it no longer climbs by itself)
        end = pg.evaluate("(() => { const s = window.twinWalk.st; return [s.l, +s.p[0].toFixed(2), +s.p[1].toFixed(2)]; })()")
        ft = pg.evaluate("window.__ft.filter(t => t > %f)" % t0); gaps = sorted((b2 - a for a, b2 in zip(ft, ft[1:])), reverse=True)[:3]
        print("%-20s climb starts after %s s, on floor %s after %s s more, at %s; worst frames %s" % (
            name, started, l + 1, done, end, [round(g) for g in gaps]))
    pg.evaluate("window.twinWalk.go(0, [-1.8, 3.2], 0)"); READY(pg)
    pg.keyboard.down("KeyW"); time.sleep(1.2); pg.keyboard.up("KeyW"); time.sleep(2)
    print("genset yard walked into from the campus, now at", pg.evaluate("window.twinWalk.st.p.map(v => +v.toFixed(2))"))
    print("drill check", json.dumps(pg.evaluate("window.fireDrill && window.fireDrill.check ? window.fireDrill.check() : null")))
    print("errors", errs[:5])
    b.close()
