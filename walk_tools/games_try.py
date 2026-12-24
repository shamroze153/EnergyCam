"""Play the games of static/games as a robot, win and lose, and look at them.
Needs a fresh walk_tools/preview.py running (TWIN_PORT, 8652 else).
usage: python walk_tools/games_try.py <folder for pictures> [390] [game] [level] [prof] [open5]
prof: the frames with a game running beside the 3D alone, and the game's own work in each; open5: every game opened and
closed five times, what is left in the graphics' memory.  24 Dec 2026."""
import json, os, sys, time
from playwright.sync_api import sync_playwright

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); os.chdir(sys.path[0])
import office_games as og

OUT = sys.argv[1] if len(sys.argv) > 1 and os.path.isdir(sys.argv[1]) else None
A = sys.argv[1:]; PHONE = "390" in A; W, H = (390, 844) if PHONE else (1211, 680); PORT = int(os.environ.get("TWIN_PORT") or 8652)
PICK = [g for g in og.LEVELS if g in A] or list(og.LEVELS); LEV = [int(a) for a in A if a in "1234" and len(a) == 1]
bad = 0

with sync_playwright() as p:
    b = p.chromium.launch(channel="msedge", args=["--use-angle=d3d11", "--enable-gpu"])
    pg = b.new_page(viewport={"width": W, "height": H}, has_touch=PHONE, is_mobile=PHONE); errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)[:300]))
    pg.on("console", lambda m: errs.append(m.text[:300]) if m.text.startswith("play") else None)
    pg.goto("http://127.0.0.1:%s/" % PORT, wait_until="load")
    pg.wait_for_function("window.__rooms && window.twinWalk && window.officeGames", timeout=120000); time.sleep(4)
    pg.evaluate("window.officeGames.open()"); time.sleep(1)

    def words():
        t = pg.evaluate("document.querySelector('.pg').innerText"); return [w for w in ("NaN", "undefined", "Infinity", "[object") if w in t]

    for g in PICK:
        for l in LEV or range(1, og.LEVELS[g] + 1):
            if "prof" in A or "open5" in A: break
            for want in ("win", "lose"):
                r = pg.evaluate("([g, l, w]) => window.officeGames.test(g, l, w, 420)", [g, l, want]); flat = g == "unicorn"
                ok = r.get("done") and (flat or bool(r.get("win")) == (want == "win")) and not errs; bad += not ok
                print("%-8s %d %-4s %s  %s s  stars %s  %s %s" % (g, l, want, "ok  " if ok else "BAD ", r.get("t"), r.get("stars"), r.get("n"), errs or r.get("error") or "")); errs.clear()
            if OUT:
                pg.evaluate("([g, l]) => window.officeGames.film(g, l)", [g, l])
                for i, t in enumerate((1.5, 5, 7)):
                    pg.evaluate("n => { for (let i = 0; i < n; i++) window.officeGames.step(1/60); }", int(t * 60)); w = words(); bad += bool(w); pg.screenshot(path="%s/%s_%d_%d_%d.png" % (OUT, g, l, i, W))
                    if w: print("   on the screen:", w)
                pg.evaluate("window.officeGames.close()"); time.sleep(.6)
        if "prof" in A:
            r = pg.evaluate("""async ([g, l]) => { const o = window.officeGames, T = window.twinScene, st = window.twinWalk.st, wait = s => new Promise(r => setTimeout(r, s * 1000)), run = async s => { const f = []; let q = performance.now(), go = true; const t = n => { f.push(n - q); q = n; if (go) requestAnimationFrame(t); }; requestAnimationFrame(t); await wait(s); go = false; f.shift(); return f.sort((a, b) => a - b); }, sum = f => ({n: f.length, median: +f[f.length >> 1].toFixed(1), p95: +f[Math.floor(f.length * .95)].toFixed(1), worst: +f[f.length - 1].toFixed(1), over120: f.filter(x => x > 120).length});
              if (!await o.play(g, l, {robot: 'win', quiet: true, seed: 5})) return {error: 'did not start'}; await wait(1.2); const own = [], step = st.step; st.step = n => { const a = performance.now(); step(n); own.push(performance.now() - a); }; const w = await run(12); own.sort((a, b) => a - b); const c = T.cam.position.clone(), q = T.cam.quaternion.clone(), view = 'floor:' + st.l; o.close(); await wait(1); T.show(view); T.cam.position.copy(c); T.cam.quaternion.copy(q); T.ctl.enabled = false; T.invalidate(14000); await wait(1.5); const w0 = await run(6); T.ctl.enabled = true;
              return {game: sum(w), without: sum(w0), own: own.length ? {median: +own[own.length >> 1].toFixed(2), p95: +own[Math.floor(own.length * .95)].toFixed(2)} : null}; }""", [g, (LEV or [1])[0]])
            print("%-8s" % g, json.dumps(r), errs or ""); errs.clear(); time.sleep(1)
        if "open5" in A:
            r = pg.evaluate("""async g => { const o = window.officeGames, out = []; for (let i = 0; i < 6; i++) { await o.play(g, 1, {robot: 'win', quiet: true, seed: 5}); await new Promise(r => setTimeout(r, 1500)); const held = o.state().held; o.close(); await new Promise(r => setTimeout(r, 1200)); const m = o.mem(); out.push([m.geometries, m.textures, m.objects, o.state().held, o.state().mine]); } return out; }""", g)
            print("%-8s geometries, textures, objects, listeners, kept:" % g, r); bad += r[-1][0] > r[1][0] + 2 or r[-1][1] > r[1][1] + 2
    print("page errors:", errs or "none"); b.close()
print("ALL GOOD" if not bad and not errs else "%d BAD" % (bad + len(errs))); sys.exit(1 if bad or errs else 0)