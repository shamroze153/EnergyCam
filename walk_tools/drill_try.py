"""Plays the fire drill from many starts: follows the drill's own way out with the walk's moves
(walls and all), takes each stair it reaches, and says where it ends."""
import os, time, json, sys
from playwright.sync_api import sync_playwright
errs = []
STEP = """() => { const D = window.fireDrill, W = window.twinWalk, st = W.st, s = D.state();
  if (s.phase !== 'run' || st.busy || st.climb) return {s, wait: true};
  const p = D.path(); if (!p) return {s, nopath: true, at: [st.l, st.p[0], st.p[1]]};
  if (p.length < 2) { if (st.l !== 0) { D.stair(st.l > 0 ? -1 : 1); return {s, stair: st.l}; } return {s, end: true}; }
  const t = p[Math.min(4, p.length - 1)], dx = t[0] - st.p[0], dz = t[1] - st.p[1], L = Math.hypot(dx, dz) || 1;
  const before = st.p.slice(); st.tryMove(st.p[0], st.p[1], dx / L * 0.12, dz / L * 0.12, 5);
  return {s, moved: Math.hypot(st.p[0] - before[0], st.p[1] - before[1]), at: [st.l, +st.p[0].toFixed(1), +st.p[1].toFixed(1)]}; }"""
with sync_playwright() as p:
    b = p.chromium.launch(channel="msedge", args=["--use-angle=d3d11", "--enable-gpu"])
    pg = b.new_page(viewport={"width": 800, "height": 650})
    pg.on("pageerror", lambda e: errs.append(str(e)[:200]))
    pg.on("console", lambda m: errs.append(m.text[:160]) if m.type == "error" else None)
    pg.goto("http://127.0.0.1:%s/" % (os.environ.get("TWIN_PORT") or 8652), wait_until="load")
    pg.wait_for_function("window.__rooms && window.twinWalk && window.fireDrill", timeout=300000); time.sleep(5)
    starts = [("random", None)] * 10 + [("here", (2, [10.0, 21.0])), ("here", (-1, [5.0, 31.0])), ("here", (2, [30.0, 38.0])), ("here", (1, [14.0, 22.4])), ("here", (-1, [25.0, 37.0]))]
    for i, (kind, at) in enumerate(starts):
        if at: pg.evaluate("([l, p]) => window.twinWalk.go(l, p, 0)", [at[0], at[1]]); pg.wait_for_timeout(300); pg.wait_for_function("!window.twinWalk.st.busy", timeout=60000)
        pg.evaluate("(k) => window.fireDrill.start(k)", kind); pg.wait_for_timeout(1000); pg.wait_for_function("window.twinWalk.st.on && !window.twinWalk.st.busy", timeout=60000); time.sleep(4)
        s0 = pg.evaluate("window.fireDrill.state()"); start = pg.evaluate("[window.twinWalk.st.l, ...window.twinWalk.st.p.map(v => +v.toFixed(1))]")
        stuck, last, log, t0 = 0, None, [], time.time()
        while time.time() - t0 < 120:
            r = pg.evaluate(STEP)
            if r["s"]["phase"] != "run": break
            if r.get("nopath"): log.append("NO PATH at %s" % r["at"]); break
            if r.get("stair") is not None:
                log.append("stair from %s" % r["stair"]); time.sleep(2.5)
                if pg.evaluate("window.twinWalk.st.l") == r["stair"]:
                    # a stair the walk takes itself (the cafe floor's fire exit, the basement's door): walk at its door and down it, holding W
                    pg.locator("canvas").first.focus(); pg.keyboard.down("KeyW"); t1 = time.time()
                    while time.time() - t1 < 30:
                        w = pg.evaluate("""() => { const s = window.twinWalk.st; const T = {2: [-0.3, 21.62], "-1": [18.3, 40.675]}[s.l]; if (!s.climb && T) { const dx = T[0] - s.p[0], dz = T[1] - s.p[1]; s.yaw = Math.atan2(dx, -dz); }
                          s.lookT = performance.now() + 5000; return [s.l, !!s.climb, !!s.busy]; }""")
                        if w[0] == 0 and not w[1] and not w[2]: break
                        time.sleep(0.15)
                    pg.keyboard.up("KeyW"); log.append("walked it down to %s" % pg.evaluate("window.twinWalk.st.l"))
                continue
            if r.get("moved") is not None:
                stuck = stuck + 1 if r["moved"] < 0.02 else 0
                if stuck > 40: log.append("STUCK at %s" % r["at"]); break
            time.sleep(0.04)
        s = pg.evaluate("window.fireDrill.state()")
        print("%2d %-6s start %s fire %s blocked %s -> %s t=%ss hp=%s %s" % (i, kind, start, s0.get("fire"), s0.get("blocked"), s["phase"], s["t"], s["hp"], "; ".join(log)))
        pg.evaluate("window.fireDrill.end()"); time.sleep(1.5)
    b.close()
print("errors", errs[:6])
