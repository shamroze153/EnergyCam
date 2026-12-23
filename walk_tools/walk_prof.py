"""Walk mode as a phone sees it (390x800, touch, CPU 4x slower): frame times per phase, draw calls,
and a CPU profile (self time by function; the busy stretches with hitch_stacks.py).
Needs walk_tools/preview.py running.  usage: python walk_tools/walk_prof.py <tag> [desktop]
Writes frames/walk_test/prof_<tag>.json and prof_<tag>_cpu.json (local, git-ignored).
13 Dec 2026 (after the fixes): walking phases had no frame over 120 ms; floor changes 0.4-0.6 s
under the loading card."""
import sys, os, time, json, collections
from playwright.sync_api import sync_playwright

OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "frames", "walk_test")
os.makedirs(OUT, exist_ok=True)
TAG = sys.argv[1]; DESK = len(sys.argv) > 2
UA = "Mozilla/5.0 (Linux; Android 13; Pixel 7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Mobile Safari/537.36"
marks, draws = [], []


def mark(pg, name):
    marks.append((name, pg.evaluate("performance.now()")))
    draws.append((name, pg.evaluate("[window.__rooms.draws(), window.twinWalk.st.l]")))


def hold(pg, keys, secs):
    for k in keys: pg.keyboard.down(k)
    time.sleep(secs)
    for k in keys: pg.keyboard.up(k)


with sync_playwright() as p:
    b = p.chromium.launch(channel="msedge", args=["--use-angle=d3d11", "--enable-gpu"])
    ctx = b.new_context(viewport={"width": 1000, "height": 700}) if DESK else b.new_context(
        viewport={"width": 390, "height": 800}, device_scale_factor=2, is_mobile=True, has_touch=True, user_agent=UA)
    pg = ctx.new_page(); errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto("http://127.0.0.1:%s/" % (os.environ.get("TWIN_PORT") or 8652), wait_until="load")
    pg.wait_for_function("window.__rooms && window.twinWalk", timeout=300000); time.sleep(6)
    cdp = ctx.new_cdp_session(pg)
    if not DESK: cdp.send("Emulation.setCPUThrottlingRate", {"rate": 4})
    pg.evaluate("window.__ft = []; (function f(t) { window.__ft.push(t); requestAnimationFrame(f); })(performance.now());")
    cdp.send("Profiler.enable"); cdp.send("Profiler.setSamplingInterval", {"interval": 500}); cdp.send("Profiler.start")
    mark(pg, "enter"); pg.evaluate("window.twinWalk.st.toggle()"); time.sleep(6)
    pg.locator("canvas").first.focus()
    mark(pg, "gf walk"); pg.evaluate("window.twinWalk.go(0, [12.0, 9.0], 1.5708)"); time.sleep(3)
    hold(pg, ["KeyW"], 3); hold(pg, ["KeyW", "KeyA"], 2); hold(pg, ["KeyW", "ShiftLeft"], 3); hold(pg, ["KeyW", "KeyD"], 2)
    mark(pg, "gf lobby"); pg.evaluate("window.twinWalk.go(0, [26.0, 19.8], 1.5708)"); time.sleep(3)
    mark(pg, "H up"); hold(pg, ["KeyW"], 1.5); time.sleep(13)
    mark(pg, "f1 walk"); hold(pg, ["KeyA"], 0.6); hold(pg, ["KeyW"], 3); hold(pg, ["KeyW", "KeyD"], 2); time.sleep(1)
    mark(pg, "cafe up"); pg.keyboard.press("KeyE"); time.sleep(14)
    mark(pg, "cf walk"); hold(pg, ["KeyW"], 3); hold(pg, ["KeyW", "KeyA"], 2); time.sleep(1)
    mark(pg, "end")
    prof = cdp.send("Profiler.stop")["profile"]
    ft = pg.evaluate("window.__ft")
    b.close()

print("errors", errs[:4]); print("draws at marks", draws)
bounds = marks + [("_", 1e12)]
for (name, t0), (_, t1) in zip(bounds, bounds[1:]):
    ts = [t for t in ft if t0 <= t < t1]
    if len(ts) < 2: continue
    d = sorted(b2 - a for a, b2 in zip(ts, ts[1:]))
    big = [(round(a - t0), round(b2 - a)) for a, b2 in zip(ts, ts[1:]) if b2 - a > 120]
    print("%-9s fps %4.1f median %4.0f p90 %4.0f max %5.0f  >120ms: %d %s" % (name, (len(ts) - 1) / ((ts[-1] - ts[0]) / 1000),
          d[len(d) // 2], d[int(len(d) * .9)], d[-1], len(big), big[:8]))
nodes = {n["id"]: n for n in prof["nodes"]}; tot = collections.Counter(); dt = collections.Counter()
for sid, delta in zip(prof["samples"], prof["timeDeltas"]): dt[sid] += delta
for n in prof["nodes"]:
    cf = n["callFrame"]; tot["%s %s:%d" % (cf["functionName"] or "(anon)", cf["url"].split("/")[-1][:20], cf["lineNumber"] + 1)] += dt[n["id"]] / 1000
allms = sum(tot.values())
for k, v in tot.most_common(25): print("%7.0f ms %5.1f%%  %s" % (v, 100 * v / allms, k))
json.dump({"marks": marks, "ft": ft}, open(os.path.join(OUT, "prof_%s.json" % TAG), "w"))
json.dump(prof, open(os.path.join(OUT, "prof_%s_cpu.json" % TAG), "w"))
