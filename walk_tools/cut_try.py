"""Play "Cut the bill" (cut_bill.js) as a person would, and hold its sums against cut_bill.saved.
Needs a fresh walk_tools/preview.py running.  usage: python walk_tools/cut_try.py [folder for pictures] [390] [141] [show] [prof] [nosums]
show: "Show me" to its end; prof: the longest frame while the levers move.  23 Dec 2026."""
import os, sys, time
from playwright.sync_api import sync_playwright

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); os.chdir(sys.path[0])
import campus_bills, cut_bill, karachi_heat as kh

OUT = sys.argv[1] if len(sys.argv) > 1 and os.path.isdir(sys.argv[1]) else None
PHONE, C = "390" in sys.argv, "141" if "141" in sys.argv else "140"
W, H = (390, 980) if PHONE else (1211, 640)     # as the page has it: 640 high, on a phone 400 for the 3D
PORT = int(os.environ.get("TWIN_PORT") or 8652)
D = cut_bill.data("141-C/D" if C == "141" else "140-H", campus_bills.load(), kh.load(), kh.load_sun(), {"2026-11": 6380.0}, {"share": 0.07, "span": "16–22 Dec"})
FULL = round(D["kwp"] * len(D["of"]))

with sync_playwright() as p:
    b = p.chromium.launch(channel="msedge", args=["--use-angle=d3d11", "--enable-gpu"])
    pg = b.new_page(viewport={"width": W, "height": H}, has_touch=PHONE, is_mobile=PHONE); errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)[:300]))
    pg.on("console", lambda m: errs.append(m.text[:300]) if m.text.startswith("cut") else None)
    pg.on("response", lambda r: r.status >= 400 and "favicon" not in r.url and errs.append("%d %s" % (r.status, r.url)))
    pg.goto("http://127.0.0.1:%s/%s" % (PORT, "141" if C == "141" else ""), wait_until="load")
    pg.wait_for_function("window.__rooms && window.cutBill && window.askBuilding", timeout=120000); time.sleep(3)
    pg.add_style_tag(content="#shell{height:%dpx!important}" % H + ("#wrap{height:400px!important}" if PHONE else ""))
    pg.evaluate("window.dispatchEvent(new Event('resize'))"); time.sleep(1)
    pg.evaluate("() => { const D = window.twinScene.D, n = D.rooms.filter(r => /Board|Creative|Basement|Mosque|Room 2|Finance|MR/.test(r.name)).slice(0, 7).map(r => r.name); D.ask = D.ask || {}; D.ask.week = n.map((x, i) => [x, 600 - i * 50, 5]); }")

    def shot(name):
        if OUT:
            pg.screenshot(path="%s/cut_%s_%s_%d.png" % (OUT, C, name, W))

    def state():
        return pg.evaluate("cutBill.state()")

    pg.evaluate("askBuilding.ask('bill kam karo')"); time.sleep(4.5); s = state()
    print("opened:", s["on"], "|", s["said"].replace("\n", " / "), "|", s["coins"]); shot("0")
    n = bad = 0                                 # the sums, both ways
    for pick in [] if "nosums" in sys.argv else ["y"] + list(range(len(D["months"]))):
        for t in (22, 24, 26, 28):
            for kw in (0, FULL / 2, FULL):
                for idle, peak in ((False, False), (True, True)):
                    js = pg.evaluate("s => cutBill.sums(s)", {"p": pick, "t": t, "kw": kw, "idle": idle, "peak": peak})
                    py = cut_bill.saved(D, None if pick == "y" else [pick], t, kw, idle, peak); n += 1
                    bad += any(abs(js[k] - py[k]) > 0.5 for k in py)
    print("sums: %d put side by side, %d differ" % (n, bad))
    for name, st in (("ac26", {"t": 26}), ("sun", {"kw": FULL}), ("all", {"idle": True, "peak": True})):
        pg.evaluate("s => cutBill.set(s)", st); time.sleep(1.1); shot(name + "_mid"); time.sleep(3.4); shot(name); s = state()
        print("%-5s %s | coins %s panels %s sparks %s" % (name, s["said"].replace("\n", " / "), s["coins"], s["panels"], s["sparks"]))
    pg.evaluate("cutBill.set({t: 22, kw: 0, idle: false, peak: false})"); time.sleep(3.5); print("22 C:", state()["said"].replace("\n", " / ")); shot("22")
    pg.evaluate("cutBill.set({p: 6, t: 26})"); time.sleep(3.5); print("one month:", state()["said"].replace("\n", " / ")); shot("month")
    if "prof" in sys.argv:
        r = pg.evaluate("""async () => { const f = []; let l = performance.now(), go = true; const t = n => { f.push(n - l); l = n; if (go) requestAnimationFrame(t); }; requestAnimationFrame(t);
          for (const s of [{p: 'y', t: 26}, {kw: %d}, {t: 28}, {kw: 0}, {t: 24}]) { cutBill.set(s); await new Promise(r => setTimeout(r, 1800)); } go = false; f.sort((a, b) => a - b);
          return {frames: f.length, median: f[f.length >> 1], p95: f[Math.floor(f.length * .95)], worst: f[f.length - 1], draws: window.__rooms.draws()}; }""" % FULL)
        print("frames:", {k: round(v, 1) if isinstance(v, float) else v for k, v in r.items()})
    if "show" in sys.argv:
        pg.evaluate("cutBill.set({p: 'y'}); void cutBill.show()")
        for i in range(6):
            time.sleep(4.2); print("show:", state()["caption"].replace("\n", " ")); shot("show%d" % i)
    time.sleep(10); print("still drawing after ten quiet seconds:", state()["moving"])
    pg.evaluate("cutBill.close()"); time.sleep(1); print("closed:", not state()["on"], pg.evaluate("[twinScene.view(), getComputedStyle(document.getElementById('side')).display]")); shot("closed")
    said = pg.evaluate("document.querySelector('.cutp').innerText + document.querySelector('.cuth').innerText"); errs += ["NaN on the page"] if "NaN" in said or "undefined" in said else []
    print("errors:", errs or "none"); b.close()
