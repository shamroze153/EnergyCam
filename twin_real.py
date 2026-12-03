"""The "3D" tab's building, made to look real: twin_real.js in a page.

Shamroze, 30 Nov 2026, with his 141-C viewer (disruptrenovation.vercel.app)
as the bar: "is tarah ka real chayye ... is se b zada real ... asli
graphics and lag b na kre na hang".

What makes it look real is from his viewer: walls with windows and frames,
materials with a little noise and darker near the floor, the sun of a
Karachi afternoon and its shadows, desks, chairs, screens, sofas, cars,
trees, a figure for each person counted. What keeps it light, also from
his: a quality level by device (and a button), a lower resolution while
frames are slow, drawing only when something changed, the shadows drawn
again only when the scene changed, no lights that come and go.

The geometry is twin_plan.yaml's -- drawn from the cameras until the
fire-exit plans and the videos measure it; the numbers are the cameras'
latest pass (twin_plan.scene). No picture, except "Real look" on this
laptop (twin_depth). three.js r160 from jsDelivr, pinned.
"""
import json
import os
import re

import twin_view

THREE_VERSION = "0.160.0"
IMPORTS = {
    # 3 Dec: the minified build (655 KB against 1,243 KB): half the script a
    # phone downloads and parses before the first frame
    "three": "https://cdn.jsdelivr.net/npm/three@%s/build/three.module.min.js"
    % THREE_VERSION,
    "three/addons/": "https://cdn.jsdelivr.net/npm/three@%s/examples/jsm/"
    % THREE_VERSION,
}
JS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "twin_real.js")

_PAGE = r"""<!doctype html><html><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<style>
html,body{margin:0;height:100%;background:transparent;font-family:Inter,
-apple-system,"Segoe UI",Roboto,sans-serif}
#wrap{position:relative;width:100%;height:__H__px;border-radius:16px;
overflow:hidden;background:#dfe6ec}
canvas{display:block}
.bar{position:absolute;left:10px;right:10px;top:10px;display:flex;gap:6px;
z-index:3;overflow-x:auto;scrollbar-width:none;padding-bottom:2px}
.bar::-webkit-scrollbar{display:none}
.bar button{font:600 12px/1 inherit;padding:8px 12px;border-radius:99px;
border:1px solid rgba(11,11,11,.12);background:rgba(252,252,251,.9);
color:#16202c;cursor:pointer;white-space:nowrap;flex:0 0 auto;
backdrop-filter:blur(6px);box-shadow:0 1px 3px rgba(0,0,0,.12)}
.bar button.on{background:#2f5d7c;color:#fff;border-color:transparent}
.bar .sp{flex:1 0 8px}
.key{position:absolute;left:10px;bottom:10px;display:flex;flex-wrap:wrap;
gap:5px 11px;padding:7px 10px;border-radius:12px;background:rgba(252,252,251,.9);
color:#3b4552;font-size:11.5px;z-index:2;max-width:calc(100% - 40px);
box-shadow:0 1px 3px rgba(0,0,0,.12)}
.key i{display:inline-block;width:10px;height:10px;border-radius:3px;
margin-right:5px;vertical-align:-1px}
.tip,.card{position:absolute;padding:8px 10px;border-radius:10px;
background:rgba(252,252,251,.96);color:#16202c;font-size:12px;line-height:1.5;
border:1px solid rgba(11,11,11,.12);display:none;z-index:4;max-width:260px;
box-shadow:0 4px 14px rgba(0,0,0,.18)}
.tip{pointer-events:none}
.tip b,.card b{font-size:13px}
.card{right:10px;top:52px;z-index:5;min-width:200px}
.card a{color:#2f5d7c;font-weight:650;text-decoration:none}
.card .x{position:absolute;right:8px;top:4px;cursor:pointer;color:#6b7480;
font-size:16px}
.mut{color:#6b7480}
.err,.load{position:absolute;inset:0;display:none;align-items:center;
justify-content:center;color:#3b4552;font-size:13px;padding:20px;
text-align:center;z-index:6}
.load{display:flex;background:#dfe6ec}
</style>
<script type="importmap">__IMPORTS__</script>
</head><body>
<div id="wrap">
 <div class="bar" id="bar"></div>
 <div class="key">
  <span><i style="background:__OCC__"></i>people in</span>
  <span><i style="background:__EMPTY__"></i>empty</span>
  <span><i style="background:__WASTE__"></i>AC on, nobody in</span>
  <span><i style="background:__AC__"></i>AC running</span>
  <span><i style="background:__UNK__;outline:1px solid rgba(0,0,0,.15)"></i>not known</span>
 </div>
 <div class="tip" id="tip"></div>
 <div class="card" id="card"></div>
 <div class="load" id="load">Building 140-H&hellip;</div>
 <div class="err" id="err">The 3D view needs a browser with WebGL.</div>
</div>
<script type="module">
__JS__
</script>
<script>
// a browser too old for the modules says so instead of a blank box
setTimeout(function () { if (!window.__twin) { var l = document.getElementById('load');
  if (l) l.textContent = 'The 3D view could not start in this browser.'; } }, 20000);
</script>
</body></html>"""

# Light colours for the live states (the dashboard's palette, light mode):
# the scene is a sunlit building, so its overlays are drawn light.
COLS = dict(twin_view.PALETTE["light"])


# 30 Nov (Shamroze on his phone: the 3D "nazar nahi aa raha"): a 680-px frame
# below the tabs showed a phone only sky and grass on its first screen. A
# phone gets a shorter frame, so the building is in sight at once.
PHONE_HEIGHT = 460
DESK_HEIGHT = 680
_PHONE = re.compile(r"Android|iPhone|iPod|Mobile", re.I)


def is_phone(user_agent):
    """True for a phone's browser, by its User-Agent header."""
    return bool(_PHONE.search(str(user_agent or "")))


def height_for(user_agent):
    """The 3D frame's height in px for this browser."""
    return PHONE_HEIGHT if is_phone(user_agent) else DESK_HEIGHT


def page(data, height=680, js=None):
    """The building as one HTML page (for st.components.v1.html)."""
    if js is None:
        with open(JS, encoding="utf-8") as fh:
            js = fh.read()
    c = COLS
    out = _PAGE
    for k, v in (("__H__", str(int(height))), ("__OCC__", c["occupied"]),
                 ("__EMPTY__", c["empty"]), ("__WASTE__", c["waste"]),
                 ("__AC__", c["ac"]), ("__UNK__", c["unknown"]),
                 ("__IMPORTS__", json.dumps({"imports": IMPORTS}))):
        out = out.replace(k, v)
    js = js.replace("__COLS__", json.dumps(c))
    # the data last, and no "</" in it: a room's name can never end the
    # script or be read as a placeholder
    js = js.replace("__DATA__", json.dumps(data).replace("</", "<\\/"))
    return out.replace("__JS__", js)
