"""The games as a page of their own, to give to colleagues or to show (24 Dec, Shamroze: "here is the
link, give it a try"):

    python walk_tools/export_games.py [out_dir]       (default frames/share/games, git-ignored)

Writes index.html and app/static/ beside it. The building only: scrub() of export_3d takes out every
head count, AC state, rupee and camera, and here the departments' names go too, on the doors, in the
page and in the games' own code alike (NAMES), so nothing on it says whose office it is. No question
box, no bill, no drill: a "Play" button and the games. It asks for nothing and sends nothing; three.js
comes from its usual address, so the reader needs the internet the first time.
"""
import json
import os
import re
import shutil
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "walk_tools"))

# a place's name in the plan -> what this page calls it; the longer ones first
NAMES = [("Data Centre Operations", "Long Room"), ("Cyber Security Room", "Corner Lab"), ("Cyber Security", "Corner Lab"),
         ("Basement Meeting Room", "Lower Meeting Room"), ("Small Meeting Room", "Glass Meeting Room"),
         ("Old Finance Room", "Quiet Room"), ("IT Head Room", "Middle Room"), ("DL Department", "Lower Studio"),
         ("Creative Room", "Drawing Room"), ("DR Rooms Lobby", "Upper Lobby"), ("Admin Room", "Front Office"),
         ("Advisor Room", "Guest Room"), ("Marketing", "Studio"), ("HR Room", "Small Office"), ("AutoOS", "Workshop"),
         ("Wellows", "Library"), ("Prompt Cafe", "Cafe"), ("140-H", "Office"), ("Disrupt Workplace", "Office Games"),
         ("disrupt.com", "welcome"), ("Disrupt", "Office"), ("Shamroze", "owner")]
TITLE = "Office Games"
SHIM = ("<script>{const F=window.fetch.bind(window);window.fetch=(u,o)=>{const s=String(u&&u.url||u);"
        "if(/\\.(bin|hdr)$/.test(s.split('?')[0]))return F(s+'.txt',o).then(r=>r.ok?r.text():Promise.reject(r))"
        ".then(t=>{const b=atob(t.trim()),a=new Uint8Array(b.length);for(let i=0;i<b.length;i++)a[i]=b.charCodeAt(i);"
        "return new Response(a.buffer,{status:200});});return F(u,o);};}</script>")
# the menu comes up by itself once the building stands; closed, a button brings it back
START = """<style>
.og-play{position:fixed;left:50%;bottom:max(22px,env(safe-area-inset-bottom));transform:translateX(-50%);z-index:40;border:0;border-radius:999px;padding:15px 38px;font:600 17px Geist,Inter,system-ui,sans-serif;background:#f3d5ba;color:#2a1a0e;box-shadow:0 10px 30px rgba(0,0,0,.28);cursor:pointer}
</style>
<button class="og-play" type="button" hidden>Play</button>
<script>(()=>{const b=document.querySelector('.og-play'),go=()=>window.officeGames&&window.officeGames.open();b.onclick=go;
let n=0;const t=setInterval(()=>{if(window.twinWalk&&window.twinScene&&window.officeGames){clearInterval(t);b.hidden=false;setTimeout(go,900);}else if(++n>400)clearInterval(t);},250);})();</script>
"""


def neutral(text):
    for a, b in NAMES:
        text = text.replace(a, b)
    return text


def quiet(js):
    """Whole-line notes name the owner and the recorders: they stay at home."""
    js = "\n".join(line for line in js.split("\n") if not line.lstrip().startswith("//"))
    return re.sub(r"\b(nvr|xvr|dvr)(\d)", r"rec\2", js)


def html():
    import ask_building
    import cut_bill
    import export_3d
    import fire_drill
    import twin_rooms
    data = export_3d.scrub(twin_rooms.scene())
    for k in ("ask", "bill", "hist", "intel", "ops"):
        data.pop(k, None)
    layers = [(m, m.script_tag) for m in (ask_building, cut_bill, fire_drill)]
    try:                                    # those three layers are the dashboard's
        for m, _ in layers:
            m.script_tag = lambda: ""
        page = twin_rooms.page(data, height=900, phone_height=700)
    finally:
        for m, f in layers:
            m.script_tag = f
    page = neutral(quiet(page))
    page = page.replace("<head>", "<head><title>%s</title>" % TITLE + SHIM, 1)
    page = page.replace("html,body{margin:0;height:100%;background:transparent;", "html,body{margin:0;height:100%;background:#0d1117;", 1)
    return page.replace("</body>", START + "</body>")


def main(out):
    page = html()
    os.makedirs(out, exist_ok=True)
    dst = os.path.join(out, "app", "static")
    if os.path.isdir(dst):
        shutil.rmtree(dst)
    shutil.copytree(os.path.join(HERE, "static"), dst)
    for n in os.listdir(os.path.join(dst, "games")):
        p = os.path.join(dst, "games", n)
        with open(p, encoding="utf-8") as fh:
            code = fh.read()
        with open(p, "w", encoding="utf-8", newline="") as fh:
            fh.write(neutral(quiet(code)))
    import base64                           # a host that serves only common file types: export_3d says why
    for root, _, files in os.walk(dst):
        for n in files:
            if n.endswith((".bin", ".hdr")):
                p = os.path.join(root, n)
                with open(p, "rb") as f, open(p + ".txt", "w", encoding="ascii") as g:
                    g.write(base64.b64encode(f.read()).decode())
                os.remove(p)
    with open(os.path.join(out, "index.html"), "w", encoding="utf-8") as fh:
        fh.write(page)
    left = sorted({a for a, _ in NAMES if a in page})
    print("written", out, round(len(page) / 1e6, 2), "MB html;", "still named: " + ", ".join(left) if left else "no name left")
    return json.dumps(left)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "frames", "share", "games"))
