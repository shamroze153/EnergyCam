"""The 3D walk and the fire drill as a page of their own, to share as a link (15 Dec, Shamroze: "agar
mjhe ksi ko 3d deni ho to pora portal link dun? ... individual page"):

    python walk_tools/export_3d.py [out_dir]       (default frames/share/twin3d, git-ignored)

Writes index.html (twin_rooms.page) and app/static/ (the textures, the people) beside it. Nothing live
goes in: no head counts, no AC states, no rupees, no camera names, no 3D photos -- the building, its
rooms and the drill only.
"""
import os, shutil, sys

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


def main(out):
    import twin_rooms
    html = twin_rooms.page(scrub(twin_rooms.scene()), height=900, phone_height=700)
    # no company name on a page that may go to people outside it (its reception logo, the drill's
    # certificate); a title, and the page's dark ground behind the 3D
    for a, b in (("logo('disrupt.com'", "logo('welcome'"), ("Disrupt Workplace", "Digital Workplace"),
                 ("Disrupt // Labs", "Labs"), ("big disrupt.com", "big logo")):
        html = html.replace(a, b)
    html = html.replace("<head>", "<head><title>Office 3D walk and fire drill</title>"
                        "<meta name=\"claude:search\" content=\"A 3D model of an office building to walk through, "
                        "floor by floor, with a fire-drill game that shows the way out to the assembly point. "
                        "Drag to look round, use the arrow keys or the stick to walk.\">", 1)
    html = html.replace("html,body{margin:0;height:100%;background:transparent;", "html,body{margin:0;height:100%;background:#0d1117;", 1)
    # the code's notes name the owner and the recorders: whole-line notes go, the rest are blanked
    import re
    html = "\n".join(l for l in html.split("\n") if not l.lstrip().startswith("//"))
    html = re.sub(r"Shamroze", "owner", html)
    html = re.sub(r"\b(nvr|xvr|dvr)(\d)", r"rec\2", html)
    os.makedirs(out, exist_ok=True)
    with open(os.path.join(out, "index.html"), "w", encoding="utf-8") as f:
        f.write(html)
    dst = os.path.join(out, "app", "static")
    if os.path.isdir(dst):
        shutil.rmtree(dst)
    shutil.copytree(os.path.join(HERE, "static"), dst)
    # a host that serves only common file types (Claude's artifact pages): the people (.bin) and the
    # light (.hdr) go as base64 text, and a fetch shim at the top of the page reads them back
    import base64
    for root, _, files in os.walk(dst):
        for n in files:
            if n.endswith((".bin", ".hdr")):
                p = os.path.join(root, n)
                with open(p, "rb") as f, open(p + ".txt", "w", encoding="ascii") as g:
                    g.write(base64.b64encode(f.read()).decode())
                os.remove(p)
    shim = ("<script>{const F=window.fetch.bind(window);window.fetch=(u,o)=>{const s=String(u&&u.url||u);"
            "if(/\\.(bin|hdr)$/.test(s.split('?')[0]))return F(s+'.txt',o).then(r=>r.ok?r.text():Promise.reject(r))"
            ".then(t=>{const b=atob(t.trim()),a=new Uint8Array(b.length);for(let i=0;i<b.length;i++)a[i]=b.charCodeAt(i);"
            "return new Response(a.buffer,{status:200});});return F(u,o);};}</script>")
    with open(os.path.join(out, "index.html"), "w", encoding="utf-8") as f:
        f.write(html.replace("<head>", "<head>" + shim, 1))
    print("written", out, round(len(html) / 1e6, 2), "MB html")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "frames", "share", "twin3d"))
