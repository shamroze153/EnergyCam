"""Ask the 3D (ask_building.js) what a person would: the five questions, rooms by name, the way to every
place, an AC that goes off while its card is open, the night round, the way walked.
Needs a fresh walk_tools/preview.py running.  usage: python walk_tools/ask_try.py [folder for pictures] [390] [ask] [way] [night] [walk]
23 Dec 2026."""
import json, os, sys, time
from playwright.sync_api import sync_playwright

OUT = sys.argv[1] if len(sys.argv) > 1 else None
W, H = (390, 700) if "390" in sys.argv else (1100, 900)
PART = [x for x in ("ask", "way", "night", "walk") if x in sys.argv] or ["ask", "way", "night", "walk"]
LIVE = """([on, over]) => { const f = document.querySelector('iframe').contentWindow, D = f.twinScene.D, rooms = {};
  for (const r of D.rooms) rooms[r.name] = {p: r.out ? 3 : 0, st: r.out ? 'occupied' : 'empty', ac: r.ac === 'none' ? 'none' : 'off', src: 'camera', age: 20, pts: []};
  for (const n in over) Object.assign(rooms[n], over[n]);
  window.__twinLive = {v: Date.now() / 1000, at: '21:40', pass_at: '21:38', rooms, on, photos: {}}; }"""
ASK = {"free": [["140-H Board Room", 10], ["Basement Meeting Room", 7]], "span": "16–22 Dec",
       "week": [["140-H Board Room", 640, 9.4], ["Basement", 410, 4.1], ["Creative Room", 95, 1.2]],
       "night": {"walks": [{"at": "22:30", "rooms": ["140-H Board Room", "Creative Room", "Basement", "Prompt Cafe"]},
                           {"at": "01:00", "rooms": ["Basement", "140-H Reception"]}], "none": 7.3, "hours": 2.6}}
OVER = {"140-H Board Room": {"ac": "on"}, "Creative Room": {"p": 6, "st": "occupied", "ac": "on"},
        "Basement": {"p": 14, "st": "occupied", "ac": "on"}, "Prompt Cafe": {"p": 9, "st": "occupied", "ac": "on"}}
SHOTS = ("now", "free", "waste", "cafe ka rasta")
ON = {"140-H Board Room": {"rs": 81, "on": 1, "of": 2, "min": 63}, "Basement": {"rs": 320, "on": 4, "of": 8, "min": None}}

with sync_playwright() as p:
    b = p.chromium.launch(channel="msedge", args=["--use-angle=d3d11", "--enable-gpu"])
    pg = b.new_page(viewport={"width": W, "height": H}, has_touch=W < 500, is_mobile=W < 500); errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)[:300]))
    pg.on("console", lambda m: errs.append(m.text[:300]) if m.type in ("error",) or m.text.startswith("ask") else None)
    pg.on("response", lambda r: r.status >= 400 and errs.append("%d %s" % (r.status, r.url)))
    pg.goto("http://127.0.0.1:%s/frame" % (os.environ.get("TWIN_PORT") or 8652), wait_until="load"); fr = pg.frames[1]
    fr.wait_for_function("window.__rooms && window.twinWalk && window.askBuilding", timeout=300000); time.sleep(4)
    fr.evaluate("a => { const D = window.twinScene.D; D.ask = Object.assign(D.ask || {}, a); }", ASK)
    pg.evaluate(LIVE, [ON, OVER]); time.sleep(3)

    def shot(name):
        if OUT:
            pg.screenshot(path="%s/%s_%d.png" % (OUT, name, W))

    def state():
        return fr.evaluate("askBuilding.state()")

    shot("ask_0")
    if "way" in PART:
        t = time.time(); ways = fr.evaluate("askBuilding.ways()")
        print("ways worked out in %.1f s" % (time.time() - t))
        for n, w in sorted(ways.items(), key=lambda x: (x[1] or [1e9])[0]):
            print("   %-34s %s" % (n, "NO WAY" if not w else "%d m  %s" % (w[0], ", ".join(w[1]))))
        fr.evaluate("askBuilding.close(); askBuilding.way('Prompt Cafe')"); time.sleep(5); shot("way_mid"); time.sleep(12)
        s = state(); print("way", json.dumps(s["route"]), "|", s["card"].replace("\n", " / ")); shot("way_end")
        fr.evaluate("document.querySelector('.askk [data-f=\"1\"]').click()"); time.sleep(2.5); shot("way_first")
    if "ask" in PART:
        for q in ["now", "people", "free", "waste", "board room", "cafe", "masjid", "basement", "kahan ac on hai", "log kahan hain",
                  "कैफे", "cafe ka rasta", "xyzzy", "free room"]:
            fr.evaluate("q => { askBuilding.close(); askBuilding.ask(q); }", q); time.sleep(3 if OUT and q in SHOTS else 0.6); s = state()
            print("%-18s -> %s | %s%s" % (q, s["view"], " / ".join(s["card"].split("\n")[:7]), ("  NOTE " + s["note"]) if s["note"] else ""))
            if q in SHOTS:
                shot("ask_" + q.split()[0] + ("_way" if "rasta" in q else ""))
        # the camera's word: its AC goes off while the card is open
        fr.evaluate("askBuilding.close(); askBuilding.ask('now')"); time.sleep(3)
        OVER["140-H Board Room"]["ac"] = "off"; pg.evaluate(LIVE, [{}, OVER]); time.sleep(6)
        print("off:", state()["card"].replace("\n", " / ")); shot("ask_off")
        fr.evaluate("askBuilding.ask('now')"); time.sleep(1); print("now again:", state()["note"]); shot("ask_none")
    if "night" in PART:
        fr.evaluate("askBuilding.close(); askBuilding.round(0)"); time.sleep(6); shot("night_mid"); time.sleep(24)
        s = state(); print("night", json.dumps(s["route"]), "|", s["card"].replace("\n", " / ")); shot("night_end")
    if "walk" in PART and W > 500:
        # walked by the figure
        fr.evaluate("askBuilding.way('Basement Meeting Room')"); time.sleep(16)
        fr.evaluate("document.querySelector('.askk [data-a=\"walk\"]').click()"); time.sleep(9); shot("walk")
        print("walk", fr.evaluate("[window.twinWalk.st.on, window.twinWalk.st.l, document.querySelector('.askw').innerText]"))
        fr.evaluate("(() => { const g = window.askBuilding.legs().pop(), p = g.P[g.P.length - 1]; window.twinWalk.go(g.l, [p[0], p[2]], 0); })()"); time.sleep(4)
        print("at the end of it: still going there?", state()["walking"])
        fr.evaluate("window.twinWalk.st.exit(true)"); time.sleep(2)
        print("after the walk", state()["view"], fr.evaluate("document.querySelector('.askw').className"))
    print("errors", errs[:6])
    b.close()