"""The 3D walk and the fire drill as a page of their own, to share as a link (15 Dec, Shamroze: "agar
mjhe ksi ko 3d deni ho to pora portal link dun? ... individual page"):

    python walk_tools/export_3d.py [out_dir] [--text]       (default frames/share/twin3d, git-ignored)

Writes index.html (twin_rooms.page) and app/static/ (the textures, the people, the games) beside it.
Nothing live goes in: no head counts, no AC states, no rupees, no camera names, no 3D photos -- the
building, its rooms, the drill and (24 Dec) the games. The question box and the bill's coins, which
stand on live figures, stay on the dashboard. A "Play" button opens the games' menu; the page's address
with ?play at its end opens it by itself: that is the link for somebody who is only to play.
--text: for a host that serves only common file types (Claude's artifact pages).
"""
import os, re, shutil, sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)


def scrub(data):
    """The scene without anything the cameras or the meters said."""
    statuses = {r.get("status") for r in data["rooms"]}
    quiet = "unknown" if "unknown" in statuses else None
    for r in data["rooms"]:
        r.update(people=0, occ_h=0, rs=0, kwh=0, cams=[])
        if quiet is not None:
            r["status"] = quiet
        r.pop("members", None)
        if isinstance(r.get("ac"), dict):
            r["ac"] = {k: v for k, v in r["ac"].items() if k in ("units", "tons", "ids")}
        elif r.get("ac") not in (None, "hidden", "none"):
            r["ac"] = None
    data.update(rs=0, kwh=0)
    data.pop("photos", None)
    return data


def quiet(js):
    """The code's notes name the owner and the recorders: whole-line notes go, the rest are blanked."""
    js = "\n".join(l for l in js.split("\n") if not l.lstrip().startswith("//"))
    return re.sub(r"\b(nvr|xvr|dvr)(\d)", r"rec\2", js.replace("Shamroze", "owner"))


# nothing here is live, so what says so (the chip, the colours' key, the side's figures) is not shown;
# the games' button: there while the building stands as a whole, away in the walk, the drill and a game
PLAY = """<style>
.og-play{position:fixed;left:50%;bottom:max(18px,env(safe-area-inset-bottom));transform:translateX(-50%);z-index:20;border:0;border-radius:999px;padding:14px 34px;font:600 17px Geist,Inter,system-ui,sans-serif;background:#f3d5ba;color:#2a1a0e;box-shadow:0 10px 30px rgba(0,0,0,.35);cursor:pointer}
.og-play[hidden]{display:none}
#live,#side,.hint .kd{display:none!important}#shell{display:block!important}#wrap{width:100%!important;height:100vh!important;height:100dvh!important;border-radius:0!important}.hint{bottom:calc(max(18px,env(safe-area-inset-bottom)) + 62px)!important}
</style>
<button class="og-play" type="button" hidden>Play the games</button>
<script>(()=>{const b=document.querySelector('.og-play'),go=()=>window.officeGames.open(),want=/[?&#]play\\b/.test(location.search+location.hash);b.onclick=go;
let n=0,up=false;setInterval(()=>{const T=window.twinScene;if(!T||!window.twinWalk||!window.officeGames)return;const w=T.walk();b.hidden=!!(w&&w.on)||document.documentElement.classList.contains('drill')||document.documentElement.classList.contains('play');if(!up){up=true;if(want)setTimeout(go,900);}},400);})();</script>
"""


def main(out, as_text=False):
    import ask_building
    import cut_bill
    import twin_rooms
    data = scrub(twin_rooms.scene())
    for k in ("ask", "bill", "hist", "intel", "ops"):
        data.pop(k, None)
    layers = [(m, m.script_tag) for m in (ask_building, cut_bill)]
    try:
        for m, _ in layers:
            m.script_tag = lambda: ""
        html = twin_rooms.page(data, height=900, phone_height=700)
    finally:
        for m, f in layers:
            m.script_tag = f
    # no company name on a page that may go to people outside it (its reception logo, the drill's
    # certificate); a title, and the page's dark ground behind the 3D
    for a, b in (("logo('disrupt.com'", "logo('welcome'"), ("Disrupt Workplace", "Digital Workplace"),
                 ("Disrupt // Labs", "Labs"), ("big disrupt.com", "big logo")):
        html = html.replace(a, b)
    html = html.replace("<head>", "<head><title>Campus 140: the office in 3D, and its games</title>"
                        "<meta name=\"claude:search\" content=\"A 3D model of an office building to walk through, "
                        "floor by floor, with a fire-drill game that shows the way out to the assembly point. "
                        "Drag to look round, use the arrow keys or the stick to walk. Seven small games are played in it.\">", 1)
    html = html.replace("html,body{margin:0;height:100%;background:transparent;", "html,body{margin:0;height:100%;background:#0d1117;", 1)
    html = quiet(html).replace("</body>", PLAY + "</body>")
    os.makedirs(out, exist_ok=True)
    with open(os.path.join(out, "index.html"), "w", encoding="utf-8") as f:
        f.write(html)
    dst = os.path.join(out, "app", "static")
    if os.path.isdir(dst):
        shutil.rmtree(dst)
    shutil.copytree(os.path.join(HERE, "static"), dst)
    for n in os.listdir(os.path.join(dst, "games")):
        p = os.path.join(dst, "games", n)
        with open(p, encoding="utf-8") as f:
            code = quiet(f.read())
        with open(p, "w", encoding="utf-8", newline="") as f:
            f.write(code)
    if as_text:             # the people (.bin) and the light (.hdr) as base64 text, read back by a shim at the page's top
        import base64
        for root, _, files in os.walk(dst):
            for n in files:
                if n.endswith((".bin", ".hdr")):
                    p = os.path.join(root, n)
                    with open(p, "rb") as f, open(p + ".txt", "w", encoding="ascii") as g:
                        g.write(base64.b64encode(f.read()).decode())
                    os.remove(p)
        html = html.replace("<head>", "<head><script>{const F=window.fetch.bind(window);window.fetch=(u,o)=>{const s=String(u&&u.url||u);"
                            "if(/\\.(bin|hdr)$/.test(s.split('?')[0]))return F(s+'.txt',o).then(r=>r.ok?r.text():Promise.reject(r))"
                            ".then(t=>{const b=atob(t.trim()),a=new Uint8Array(b.length);for(let i=0;i<b.length;i++)a[i]=b.charCodeAt(i);"
                            "return new Response(a.buffer,{status:200});});return F(u,o);};}</script>", 1)
    with open(os.path.join(out, "index.html"), "w", encoding="utf-8") as f:
        f.write(html)
    print("written", out, round(len(html) / 1e6, 2), "MB html")


if __name__ == "__main__":
    where = [a for a in sys.argv[1:] if a != "--text"]
    main(where[0] if where else os.path.join(HERE, "frames", "share", "twin3d"), "--text" in sys.argv)
