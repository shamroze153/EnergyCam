"""The 3D walk and the fire drill as a page of their own, to share as a link (15 Dec, Shamroze: "agar
mjhe ksi ko 3d deni ho to pora portal link dun? ... individual page"):

    python walk_tools/export_3d.py [out_dir] [--text]       (default frames/share/twin3d, git-ignored)

Writes index.html (twin_rooms.page) and app/static/ (the textures, the people, the games) beside it.
Nothing live goes in: no head counts, no AC states, no rupees, no camera names, no 3D photos -- the
building, its rooms, the drill and (24 Dec) the games. The question box and the bill's coins, which
stand on live figures, stay on the dashboard. A "Play" button opens the games' menu; the page's address
with ?play at its end opens it by itself: that is the link for somebody who is only to play. On a phone the page is
the list of games, and no 3D until one is tapped (START below).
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
<script>(()=>{const b=document.querySelector('.og-play'),go=()=>window.__twinStart?window.__twinStart():window.officeGames.open(),want=!window.__twinStart&&/[?&#]play\\b/.test(location.search+location.hash);b.onclick=go;
let n=0,up=false;setInterval(()=>{const T=window.twinScene;if(!T||!window.twinWalk||!window.officeGames)return;const w=T.walk();b.hidden=!!(w&&w.on)||document.documentElement.classList.contains('drill')||document.documentElement.classList.contains('play');if(!up){up=true;if(want)setTimeout(go,900);}},400);})();</script>
"""


# 24 Dec, evening (Shamroze: "poora mobile hi hang ho gaya ... light banao, mobile mein khul jaye"): on a phone the page
# used to build the whole building before anything could be touched. There it now opens as a plain list of the games,
# with no 3D at all (the page's first few kilobytes); the 3D begins when a game is tapped, and then makes only that
# game's floor (__twinFirst 'none'). Left again, the list is back and the rooms are let go. A computer sees none of this.
# The list, its pictures and its look are the games' own menu, cut out of static/games/shell.js.
START = """<style>__CSS__
#go{position:fixed;inset:0;z-index:300;display:none;background:#faf6ef}#go.on{display:block}#go .pg-over{-webkit-backdrop-filter:none;backdrop-filter:none;background:#faf6ef}
#go .walk{display:block;width:100%;margin:16px 0 0;min-height:56px;border-radius:18px;border:1px solid var(--line);background:var(--card);color:var(--ink);font-size:16px;font-weight:550}
</style>
<div id="go" class="pg lt"><div class="pg-over on"></div><div class="pg-w"><b class="sf"></b><span></span><i></i></div></div>
<script>(() => {
const small = (matchMedia('(pointer: coarse)').matches || /Android|iPhone|iPod|Mobile/i.test(navigator.userAgent)) && Math.min(screen.width, screen.height) < 600;
if (!small) return;
__GAMES__
__ART__
__STAR__
const go = document.getElementById('go'), list = go.children[0], wait = go.children[1], HTML = document.documentElement; let open, mode = '';
window.__twinGate = new Promise(ok => { open = ok; });
const kept = () => { try { return JSON.parse(localStorage.getItem('officeGames')) || {}; } catch (e) { return {}; } };
function menu() {
  const S = kept().stars || {}, has = (g, l) => (S[g] || [])[l - 1] || 0;
  list.innerHTML = '<div class="pg-m"><div class="pg-h"><div class="g"><h2 class="sf">Recharge Hour</h2><p>Nine small games inside a 3D office.</p></div></div><div class="pg-g">' + GAMES.map(g => { const n = g.levels.findIndex((t, i) => !has(g.id, i + 1));
    return '<section class="pg-c"><div class="a">' + ART[g.id] + '</div><div class="b"><h3 class="sf">' + g.name + '</h3><p>' + g.line + '</p><div class="pg-l">' + g.levels.map((t, i) => g.flat ? '<button type="button" class="fl' + (i ? '' : ' nx') + '" data-g="' + g.id + '" data-l="' + (i + 1) + '">' + t + '<small>' + g.flat[i] + '</small></button>'
      : '<button type="button" data-g="' + g.id + '" data-l="' + (i + 1) + '"' + (n === i ? ' class="nx"' : '') + ' aria-label="' + g.name + ', ' + t + '">' + (i + 1) + '<i>' + [1, 2, 3].map(k => star(has(g.id, i + 1) >= k)).join('') + '</i></button>').join('') + '</div></div></section>'; }).join('') +
    '</div><button type="button" class="walk" data-g="">Look round the building in 3D</button><p class="pg-n">Just games. Nothing is sent.</p></div>';
}
const show = on => go.classList.toggle('on', on), card = (a, b) => { wait.children[0].textContent = a; wait.children[1].textContent = b; wait.classList.toggle('on', !!a); };
// back on the list: the rooms are let go, nothing is drawn behind it
window.__twinStart = () => { mode = ''; card(''); menu(); show(true); const T = window.twinScene; if (T && T.view() !== 'none') T.show('none'); };
const here = test => new Promise(ok => { const t = setInterval(() => { if (test()) { clearInterval(t); ok(); } }, 120); });
go.onclick = async e => { const b = e.target.closest('[data-g]'); if (!b || mode) return; const g = GAMES.find(x => x.id === b.dataset.g), l = +b.dataset.l || 1;
  mode = g ? 'game' : 'walk'; card(g ? g.name : 'The building', g ? g.levels[l - 1] : 'In 3D'); await new Promise(r => setTimeout(r, 60));
  if (!window.twinScene) { window.__twinFirst = g ? 'none' : 'outside'; open(); await here(() => window.twinScene && window.twinWalk && window.officeGames); }
  if (g) { window.officeGames.play(g.id, l); await here(() => HTML.classList.contains('play')); }
  else { if (window.twinScene.view() === 'none') window.twinScene.show('outside'); const L = document.getElementById('load'); await here(() => L.style.display === 'none'); }
  show(false); };
new MutationObserver(() => { if (mode === 'game' && !go.classList.contains('on') && !HTML.classList.contains('play')) window.__twinStart(); }).observe(HTML, {attributes: true, attributeFilter: ['class']});
menu(); show(true);
})();</script>
"""


def start():
    """The phone's first page, from the games' own menu (static/games/shell.js)."""
    with open(os.path.join(HERE, "static", "games", "shell.js"), encoding="utf-8") as f:
        js = f.read()

    def cut(a, b):
        i = js.index(a)
        return js[i:js.index(b, i) + len(b)]
    look = cut("css.textContent = `", "`;")[len("css.textContent = `"):-2]
    look = "\n".join(l for l in look.split("\n") if not l.startswith("html.play"))
    out = START
    for k, v in (("__CSS__", look), ("__GAMES__", cut("const GAMES = [", "\n];")),
                 ("__ART__", cut("const ART = {", "'};")), ("__STAR__", cut("const star = ", "</svg>';"))):
        out = out.replace(k, v)
    return out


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
    html = html.replace("<head>", "<head><link rel=\"icon\" href=\"data:,\"><title>Campus 140: the office in 3D, and its games</title>"
                        "<meta name=\"claude:search\" content=\"A 3D model of an office building to walk through, "
                        "floor by floor, with a fire-drill game that shows the way out to the assembly point. "
                        "Drag to look round, use the arrow keys or the stick to walk. Nine small games are played in it.\">", 1)
    html = html.replace("html,body{margin:0;height:100%;background:transparent;", "html,body{margin:0;height:100%;background:#0d1117;", 1)
    html = quiet(html).replace("</body>", PLAY + "</body>")
    # the phone's list stands first in the page: there before the rest of it has come. (the layers wait for the 3D as
    # long as it takes: it begins only when it is asked for)
    html = html.replace("</head><body>", "</head><body>" + quiet(start()), 1).replace("++tries > 400", "++tries > 4e6")
    if 'id="go"' not in html:
        raise SystemExit("the phone's first page did not find its place")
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
