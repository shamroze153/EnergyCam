"""The 3D measured the same way before and after a change: opening it, turning the building in every view,
a floor changed, the live figures, nothing moving, the walk, and what the walk leaves behind.
Needs walk_tools/preview.py running (TWIN_PORT if not 8652).
usage: python walk_tools/twin_prof.py <tag> [phone|laptop] [141] [load] [turn] [live] [walk] [leak]
Writes frames/walk_test/twin_<tag>_<phone|laptop>.json (local, git-ignored).  23 Dec 2026.

It hooks the browser and not the 3D (requestAnimationFrame, the WebGL calls), so any version of the page is
measured alike. "cpu" is the script's own time a frame, "gpu" the graphics card's (this laptop's Iris Xe,
where the browser lets it be read); a phone's own graphics are not in this: its run has a phone's screen and
a processor four times slower."""
import json, os, sys, time
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(HERE, "frames", "walk_test"); os.makedirs(OUT, exist_ok=True)
URL = "http://127.0.0.1:%s/frame" % (os.environ.get("TWIN_PORT") or 8652)
TAG = sys.argv[1]; PHONE = "phone" in sys.argv; C141 = "141" in sys.argv; URL += "141" if C141 else ""      # (141-C/D: no outside view and no walk)
PART = [x for x in ("load", "turn", "live", "walk", "leak") if x in sys.argv] or ["load", "turn", "live", "walk", "leak"]
UA = "Mozilla/5.0 (Linux; Android 13; Pixel 7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Mobile Safari/537.36"

HOOK = r"""(() => {
  const P = window.__P = {ft: [], cpu: [], gpu: [], long: [], calls: [], tris: [], tex: 0, texB: 0, buf: 0, bufB: 0, on: false, c: 0, t: 0, drawn: 0, usable: null};
  try { new PerformanceObserver(l => { for (const e of l.getEntries()) P.long.push([e.startTime, e.duration]); }).observe({entryTypes: ['longtask']}); } catch (e) {}
  const raf = window.requestAnimationFrame.bind(window); let gl = null, ext = null, qs = [], cur = -1;
  const get = HTMLCanvasElement.prototype.getContext;
  HTMLCanvasElement.prototype.getContext = function (k, a) { const c = get.call(this, k, a);
    if (c && /webgl/.test(k) && !gl) { gl = c; ext = gl.getExtension('EXT_disjoint_timer_query_webgl2'); hook(c); } return c; };
  function hook(g) {
    const wrap = (n, f) => { const o = g[n].bind(g); g[n] = (...a) => { f(...a); return o(...a); }; };
    const T = new Map(), B = new Map(); let unit = 0; const bound = {}, bb = {};
    wrap('activeTexture', u => { unit = u; });
    wrap('bindTexture', (t, x) => { bound[unit + ':' + t] = x; });
    const mk = g.createTexture.bind(g); g.createTexture = () => { const t = mk(); T.set(t, 0); P.tex++; return t; };
    wrap('deleteTexture', t => { if (T.has(t)) { P.tex--; P.texB -= T.get(t); T.delete(t); } });
    wrap('texStorage2D', (t, lv, f, w, h) => { const k = bound[unit + ':' + t], cube = t === g.TEXTURE_CUBE_MAP ? 6 : 1; let b = 0; for (let i = 0; i < lv; i++) b += Math.max(1, w >> i) * Math.max(1, h >> i) * 4 * cube;
      if (T.has(k)) { P.texB += b - T.get(k); T.set(k, b); } });
    const mb = g.createBuffer.bind(g); g.createBuffer = () => { const t = mb(); B.set(t, 0); P.buf++; return t; };
    wrap('deleteBuffer', t => { if (B.has(t)) { P.buf--; P.bufB -= B.get(t); B.delete(t); } });
    wrap('bindBuffer', (t, x) => { bb[t] = x; });
    wrap('bufferData', (t, d) => { const k = bb[t], b = typeof d === 'number' ? d : d && d.byteLength || 0; if (B.has(k)) { P.bufB += b - B.get(k); B.set(k, b); } });
    const n = (m, c, i) => { P.c++; P.t += m === 4 ? c * (i || 1) / 3 : 0; };
    wrap('drawElements', (m, c) => n(m, c)); wrap('drawArrays', (m, f, c) => n(m, c));
    wrap('drawElementsInstanced', (m, c, t, o, i) => n(m, c, i)); wrap('drawArraysInstanced', (m, f, c, i) => n(m, c, i));
  }
  window.requestAnimationFrame = cb => raf(t => {
    const a = performance.now(), c0 = P.c, t0 = P.t; let q = null;
    if (P.on && ext && gl && !gl.getQuery(ext.TIME_ELAPSED_EXT, gl.CURRENT_QUERY)) { q = gl.createQuery(); gl.beginQuery(ext.TIME_ELAPSED_EXT, q); }
    try { cb(t); } finally {
      if (q) { gl.endQuery(ext.TIME_ELAPSED_EXT); if (P.c > c0) qs.push(q); else gl.deleteQuery(q); }
      const d = performance.now() - a;
      if (P.c > c0) P.drawn++;
      if (P.on) { if (cur !== t) { cur = t; P.cpu.push(d); P.calls.push(P.c - c0); P.tris.push(P.t - t0); }
        else { const i = P.cpu.length - 1; P.cpu[i] += d; P.calls[i] += P.c - c0; P.tris[i] += P.t - t0; } }
      qs = qs.filter(x => { if (!gl.getQueryParameter(x, gl.QUERY_RESULT_AVAILABLE)) return true;
        if (P.on) P.gpu.push(gl.getQueryParameter(x, gl.QUERY_RESULT) / 1e6); gl.deleteQuery(x); return false; });
    } });
  (function f(t) { if (P.on) P.ft.push(t); raf(f); })(0);
  P.start = () => { P.ft = []; P.cpu = []; P.gpu = []; P.calls = []; P.tris = []; P.from = performance.now(); P.on = true; };
  P.stop = () => { P.on = false; const s = a => a.slice().sort((x, y) => x - y), q = (a, f) => a.length ? +a[Math.min(a.length - 1, Math.floor(a.length * f))].toFixed(1) : null;
    const g = s(P.ft.slice(1).map((t, i) => t - P.ft[i])), dr = P.calls.map((c, i) => [c, i]).filter(x => x[0] > 0).map(x => x[1]), c = s(dr.map(i => P.cpu[i])), u = s(P.gpu), k = s(dr.map(i => P.calls[i])), r = s(dr.map(i => P.tris[i]));
    return {n: g.length, med: q(g, .5), p95: q(g, .95), max: q(g, .9999), cpu: q(c, .5), cpu95: q(c, .95), gpu: q(u, .5), gpu95: q(u, .95), calls: q(k, .5), tris: Math.round(q(r, .5) || 0),
      long: Math.round(Math.max(0, ...P.long.filter(e => e[0] + e[1] > P.from).map(e => e[1])))}; };
  P.mem = () => ({tex: P.tex, texMB: Math.round(P.texB / 1e6), buf: P.buf, bufMB: Math.round(P.bufB / 1e6), heapMB: performance.memory ? Math.round(performance.memory.usedJSHeapSize / 1e6) : null});
  const w = setInterval(() => { const l = document.getElementById('load'); if (l && window.__rooms && l.style.display === 'none') { P.usable = performance.now(); clearInterval(w); } }, 20);
})()"""

# the building turned about its middle, as a finger or a mouse would, for `ms`
TURN = """([ms, rate]) => new Promise(res => { const T = window.twinScene, c = T.cam, o = T.ctl, t0 = performance.now(); let last = t0; window.__P.start();
  (function f(now) { const dt = Math.min(0.1, (now - last) / 1000) || 0.016; last = now; if (performance.now() - t0 > ms) { res(window.__P.stop()); return; }
    const x = c.position.x - o.target.x, z = c.position.z - o.target.z, a = rate * dt; c.position.x = o.target.x + x * Math.cos(a) - z * Math.sin(a); c.position.z = o.target.z + x * Math.sin(a) + z * Math.cos(a); o.update();
    requestAnimationFrame(f); })(t0); })"""
IDLE = "ms => new Promise(res => { const P = window.__P, d = P.drawn; setTimeout(() => res(P.drawn - d), ms); })"
LIVE = """v => { const f = document.querySelector('iframe').contentWindow, D = f.twinScene.D, rooms = {}; let k = v;
  for (const r of D.rooms) { k = (k * 7919 + 13) % 104729; const n = r.w > 0 && r.kind !== 'skylight' ? k % 7 : 0; rooms[r.name] = {p: n, st: n ? 'occupied' : 'empty', ac: r.ac === 'none' ? 'none' : ['on', 'off'][(k >> 3) % 2], src: 'camera', age: 20, pts: []}; }
  window.__twinLive = {v: Date.now() / 1000, at: '21:40', pass_at: '21:38', rooms, on: {}, photos: {}}; }"""
# the longest blocks of the main thread since then, ms, and how many were over 100
BLOCKS = "t => { const a = window.__P.long.filter(e => e[0] + e[1] > t).map(e => Math.round(e[1])).sort((x, y) => y - x); return [a[0] || 0, a[1] || 0, a[2] || 0, a.filter(v => v > 100).length]; }"
out = {}


def row(name, m):
    out[name] = m
    print("%-18s" % name, "  ".join("%s %s" % (k, m[k]) for k in ("n", "med", "p95", "max", "cpu", "cpu95", "gpu", "gpu95", "calls", "tris", "long") if k in m), {k: v for k, v in m.items() if k in ("show", "idle")} or "", flush=True)


with sync_playwright() as p:
    b = p.chromium.launch(channel="msedge", args=["--use-angle=d3d11", "--enable-gpu", "--enable-precise-memory-info", "--enable-webgl-developer-extensions", "--enable-privileged-webgl-extension"])
    ctx = b.new_context(viewport={"width": 390, "height": 800}, device_scale_factor=2, is_mobile=True, has_touch=True, user_agent=UA) if PHONE \
        else b.new_context(viewport={"width": 1211, "height": 900})
    pg = ctx.new_page(); errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)[:300]))
    pg.on("console", lambda m: errs.append(m.text[:200]) if m.type == "error" else None)
    pg.add_init_script(HOOK)
    if PHONE:
        ctx.new_cdp_session(pg).send("Emulation.setCPUThrottlingRate", {"rate": 4})
    pg.goto(URL, wait_until="commit")
    t0 = time.time()
    while time.time() - t0 < 120:
        fr = pg.frames[1] if len(pg.frames) > 1 else None
        try:
            if fr and fr.evaluate("!!(window.__P && window.__P.usable)"): break
        except Exception:
            pass
        pg.wait_for_timeout(200)
    time.sleep(12 if PHONE else 7)                    # the places seen from outside, the people, the studio light
    if "load" in PART:
        o = fr.evaluate("""() => { const P = window.__P, u = P.usable; return {usable: Math.round(u), before: Math.round(Math.max(0, ...P.long.filter(e => e[0] < u).map(e => e[1]))),
          after: P.long.filter(e => e[0] >= u).map(e => Math.round(e[1])).sort((a, b) => b - a).slice(0, 8), over100: P.long.filter(e => e[0] >= u && e[1] > 100).length, mem: P.mem()}; }""")
        out["load"] = o; print("load", json.dumps(o), flush=True)
    fr.evaluate(TURN, [500, 0.7]) if "turn" in PART else None
    views = fr.evaluate("[...new Set(window.twinScene.D.rooms.map(r => r.level || 0))].map(l => 'floor:' + l)") + ["both"] if C141 else ["floor:0", "floor:-1", "floor:1", "floor:2", "both"]
    if "turn" in PART:
        row("turn " + ("as opened" if C141 else "outside"), fr.evaluate(TURN, [4000, 0.7])); time.sleep(1)
        for v in views:        # (each floor opened for the first time)
            n0 = fr.evaluate("performance.now()")
            fr.evaluate("v => { setTimeout(() => window.twinScene.show(v), 0); }", v); time.sleep(7 if PHONE else 3.5)
            lg = fr.evaluate(BLOCKS, n0)
            m = fr.evaluate(TURN, [3500, 0.7]); m["show"] = lg; row("turn " + v, m); time.sleep(0.6)
        n0 = fr.evaluate("performance.now()"); fr.evaluate("setTimeout(() => window.twinScene.show('floor:0'), 0)"); time.sleep(3); out["show again"] = fr.evaluate(BLOCKS, n0); print("floor:0 shown again:", out["show again"], flush=True)
        time.sleep(4); out["idle5s"] = fr.evaluate(IDLE, 5000); print("frames drawn in 5 s with nothing moving:", out["idle5s"], flush=True)
        fr.evaluate("window.twinScene.show(window.twinScene.rooms['140-H Board Room'] ? '140-H Board Room' : window.twinScene.D.rooms[0].name)"); time.sleep(1.5); row("turn a room", fr.evaluate(TURN, [2500, 0.7]))
        out["mem turned"] = fr.evaluate("window.__P.mem()"); print("memory", out["mem turned"], flush=True)
    if "live" in PART:
        fr.evaluate("window.twinScene.show('floor:0')"); time.sleep(3)
        for i in (1, 2):
            fr.evaluate("window.__P.start()"); pg.evaluate(LIVE, i); time.sleep(5); row("live figures %d" % i, fr.evaluate("window.__P.stop()"))
    if "walk" in PART and not C141:
        fr.evaluate("window.twinScene.show('floor:0')"); time.sleep(1)
        n0 = fr.evaluate("performance.now()"); fr.evaluate("setTimeout(() => window.twinWalk.st.toggle(), 0)"); time.sleep(6 if PHONE else 4)
        out["walk opens"] = fr.evaluate(BLOCKS, n0); print("walk opens, longest blocks", out["walk opens"], flush=True)
        for name, l, at, yaw in (("walk ground", 0, [12.0, 9.0], 1.5708), ("walk basement", -1, [14.0, 38.5], 1.5708), ("walk first", 1, [14.0, 22.4], 1.5708), ("walk cafe", 2, [12.0, 22.0], 0)):
            n0 = fr.evaluate("performance.now()"); fr.evaluate("([l, p, y]) => window.twinWalk.go(l, p, y)", [l, at, yaw]); time.sleep(5 if PHONE else 3); lg = fr.evaluate(BLOCKS, n0)
            fr.evaluate("window.__P.start()"); fr.evaluate("window.twinWalk.st.keys.KeyW = true"); time.sleep(2.5); fr.evaluate("window.twinWalk.st.keys.KeyA = true"); time.sleep(1.5)
            fr.evaluate("window.twinWalk.st.keys = {}"); m = fr.evaluate("window.__P.stop()"); m["show"] = lg; row(name, m)
        fr.evaluate("window.twinWalk.st.exit()"); time.sleep(2)
    if "leak" in PART and not C141:
        fr.evaluate("window.twinScene.show('floor:0')"); time.sleep(2); mem = []
        for i in range(6):
            fr.evaluate("window.twinWalk.st.toggle()"); time.sleep(3); fr.evaluate("window.twinWalk.st.exit()"); time.sleep(1.5); mem.append(fr.evaluate("window.__P.mem()"))
        out["leak"] = mem; print("walk opened and closed:", *mem, sep="\n   ", flush=True)
    out["errors"] = errs; print("errors", errs[:5])
    b.close()
json.dump(out, open(os.path.join(OUT, "twin_%s_%s.json" % (TAG, "phone" if PHONE else "laptop")), "w"), indent=1)
