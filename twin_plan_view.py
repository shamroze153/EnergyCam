"""The "3D" tab's building: 140-H's plan (twin_plan.yaml) in three.js, every
floor and room at its size, coloured by the cameras' latest pass, its AC
lit when it runs, a figure for each person counted -- a count, not where
they sit, until each camera is matched to the plan.

Point at a room for its numbers; tap it for a card with its ID and a link
to the room's own page. "Turn & zoom" frees the view (until then the page
scrolls over it, as a phone needs); "Plan view" looks straight down.

No picture: the scene is drawn from numbers alone, in the viewer's
browser, with three.js from a CDN (pinned, as twin_view).
"""
import json

import twin_plan
import twin_view

THREE = twin_view.THREE
ORBIT = twin_view.ORBIT

_PAGE = r"""<!doctype html><html><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<style>
html,body{margin:0;height:100%;background:transparent;font-family:Inter,
-apple-system,"Segoe UI",Roboto,sans-serif}
#wrap{position:relative;width:100%;height:__H__px;border-radius:16px;
overflow:hidden;background:radial-gradient(ellipse at 50% 30%,__BG1__,__BG2__)}
canvas{display:block}
.bar{position:absolute;left:10px;right:10px;top:10px;display:flex;gap:6px;
z-index:3;overflow-x:auto;scrollbar-width:none;padding-bottom:2px}
.bar::-webkit-scrollbar{display:none}
.bar button{font:600 12px/1 inherit;padding:7px 11px;border-radius:99px;
border:1px solid __LINE__;background:__PANEL__;color:__TEXT__;cursor:pointer;
white-space:nowrap;flex:0 0 auto;backdrop-filter:blur(6px)}
.bar button.on{background:__OCC__;color:#fff;border-color:transparent}
.bar .sp{flex:1 0 8px}
.key{position:absolute;left:10px;bottom:10px;display:flex;flex-wrap:wrap;
gap:5px 11px;padding:7px 10px;border-radius:12px;background:__PANEL__;
color:__MUTED__;font-size:11.5px;z-index:2;backdrop-filter:blur(6px);
max-width:calc(100% - 40px)}
.key i{display:inline-block;width:10px;height:10px;border-radius:3px;
margin-right:5px;vertical-align:-1px}
.tip,.card{position:absolute;padding:8px 10px;border-radius:10px;
background:__PANEL__;color:__TEXT__;font-size:12px;line-height:1.5;
border:1px solid __LINE__;display:none;z-index:4;max-width:250px;
backdrop-filter:blur(6px)}
.tip{pointer-events:none}
.tip b,.card b{font-size:13px}
.card{right:10px;top:50px;z-index:5;min-width:190px}
.card a{color:__OCC__;font-weight:650;text-decoration:none}
.card .x{position:absolute;right:8px;top:4px;cursor:pointer;color:__MUTED__;
font-size:16px}
.mut{color:__MUTED__}
.err{position:absolute;inset:0;display:none;align-items:center;
justify-content:center;color:__MUTED__;font-size:13px;padding:20px;
text-align:center}
</style></head><body>
<div id="wrap">
 <div class="bar" id="bar"></div>
 <div class="key">
  <span><i style="background:__OCC__"></i>people in</span>
  <span><i style="background:__EMPTY__"></i>empty</span>
  <span><i style="background:__WASTE__"></i>AC on, nobody in</span>
  <span><i style="background:__AC__"></i>AC running</span>
  <span><i style="background:__UNK__;outline:1px solid __LINE__"></i>not known</span>
  <span><i style="background:__OUT__"></i>outside</span>
 </div>
 <div class="tip" id="tip"></div>
 <div class="card" id="card"></div>
 <div class="err" id="err">The 3D view needs a browser with WebGL.</div>
</div>
<script src="__THREE__"></script>
<script src="__ORBIT__"></script>
<script>
(function(){
const D = __DATA__;
const C = __COLS__;
const S = 12, WH = 1.5, WT = 0.12;     // storey gap, wall height, wall
let dirty = 3;                          // frames still to draw
const wrap = document.getElementById('wrap');
if (!window.THREE || !THREE.OrbitControls) {
  document.getElementById('err').style.display = 'flex'; return; }
let R;
try { R = new THREE.WebGLRenderer({antialias: true, alpha: true}); }
catch (e) { document.getElementById('err').style.display = 'flex'; return; }
R.setPixelRatio(Math.min(2, window.devicePixelRatio || 1));
R.setSize(wrap.clientWidth, wrap.clientHeight);
R.outputEncoding = THREE.sRGBEncoding;
wrap.insertBefore(R.domElement, wrap.firstChild);
const cv = R.domElement;
const scene = new THREE.Scene();
const cam = new THREE.PerspectiveCamera(38, wrap.clientWidth /
  wrap.clientHeight, 0.3, 900);
const ctl = new THREE.OrbitControls(cam, cv);
ctl.enableDamping = true; ctl.dampingFactor = 0.08;
ctl.maxPolarAngle = Math.PI * 0.49; ctl.minDistance = 8; ctl.maxDistance = 220;
// still until "Turn & zoom": the page scrolls over it; taps still pick
ctl.enabled = false; cv.style.touchAction = 'pan-y';
scene.add(new THREE.HemisphereLight(0xffffff, 0x445566, 0.8));
const sun = new THREE.DirectionalLight(0xffffff, 0.7);
sun.position.set(30, 60, 20); scene.add(sun);

const col = c => new THREE.Color(c);
const mat = (c, o) => new THREE.MeshStandardMaterial(Object.assign(
  {color: col(c), roughness: 0.6, metalness: 0.02}, o || {}));
function label(text, size, color, bg) {
  const pad = 10, fs = 44;
  const c2 = document.createElement('canvas'); const g = c2.getContext('2d');
  g.font = '600 ' + fs + 'px Inter, Segoe UI, sans-serif';
  const w = Math.ceil(g.measureText(text).width) + pad * 2;
  c2.width = w; c2.height = fs + pad * 2;
  g.font = '600 ' + fs + 'px Inter, Segoe UI, sans-serif';
  g.fillStyle = bg || C.panel; const r = 16;
  g.beginPath(); g.moveTo(r, 0); g.arcTo(w, 0, w, c2.height, r);
  g.arcTo(w, c2.height, 0, c2.height, r); g.arcTo(0, c2.height, 0, 0, r);
  g.arcTo(0, 0, w, 0, r); g.fill();
  g.fillStyle = color || C.text; g.textBaseline = 'middle';
  g.fillText(text, pad, c2.height / 2 + 2);
  const tex = new THREE.CanvasTexture(c2); tex.anisotropy = 4;
  const sp = new THREE.Sprite(new THREE.SpriteMaterial({map: tex,
    depthTest: false, transparent: true}));
  sp.scale.set(size * w / c2.height, size, 1); sp.renderOrder = 10;
  return sp;
}
function box(w, h, d, m, x, y, z, g) {
  const o = new THREE.Mesh(new THREE.BoxGeometry(w, h, d), m);
  o.position.set(x, y, z); g.add(o); return o; }

// the building's middle, so it turns about itself
let mx = 0, mz = 0;
D.floors.forEach(f => { mx = Math.max(mx, f.outline[0] + f.outline[2]);
  mz = Math.max(mz, f.outline[1] + f.outline[3]); });
const CX = mx / 2, CZ = mz / 2;
const groups = D.floors.map(() => new THREE.Group());
const tags = D.floors.map(() => []);      // labels shown on one floor only
groups.forEach(g => scene.add(g));
const pick = [], pulses = [];
const WALL = mat(C.glass, {transparent: true, opacity: 0.22, roughness: 0.2,
  depthWrite: false});
const EDGE = new THREE.LineBasicMaterial({color: col(C.edge),
  transparent: true, opacity: 0.75});
const BODY = mat(C.person, {roughness: 0.55});
const bodyGeo = new THREE.CylinderGeometry(0.17, 0.2, 0.75, 10);
const headGeo = new THREE.SphereGeometry(0.17, 14, 10);
D.floors.forEach((f, i) => {
  const g = groups[i], o = f.outline;
  const slab = box(o[2] + 1.0, 0.25, o[3] + 1.0, mat(C.slab, {roughness: 0.95,
    transparent: true, opacity: 0.94}), o[0] + o[2] / 2 - CX, -0.14,
    o[1] + o[3] / 2 - CZ, g);
  slab.userData = {floorOnly: f.name};
  const shell = new THREE.LineSegments(new THREE.EdgesGeometry(
    new THREE.BoxGeometry(o[2], 0.02, o[3])), EDGE);
  shell.position.set(o[0] + o[2] / 2 - CX, 0.02, o[1] + o[3] / 2 - CZ);
  g.add(shell);
  const t = label(f.name, 1.3, C.muted);
  t.position.set(o[0] - CX - 1.5, 0.6, o[1] - CZ - 1.5); g.add(t);
});
D.rooms.forEach(r => {
  const g = groups[r.f]; if (!g) return;
  const x = r.x + r.w / 2 - CX, z = r.y + r.d / 2 - CZ;
  const fill = r.open ? C.outside : (r.waste ? C.waste : (r.st ===
    'occupied' ? C.occupied : (r.st === 'empty' ? C.empty : C.unknown)));
  const tile = box(Math.max(0.2, r.w - 0.06), 0.1, Math.max(0.2, r.d - 0.06),
    mat(fill, {emissive: col(fill), emissiveIntensity: r.st === 'occupied' ?
      0.2 : (r.waste ? 0.4 : 0.03)}), x, 0.05, z, g);
  tile.userData = r; pick.push(tile);
  if (r.waste) pulses.push(tile.material);
  if (!r.open) {          // walls: low, so the room is seen into
    const h = r.k === 'stairs' ? WH * 2 : WH;
    [[r.w, WT, x, r.y - CZ], [r.w, WT, x, r.y + r.d - CZ]].forEach(a =>
      box(a[0], h, a[1], WALL, a[2], h / 2, a[3], g));
    [[WT, r.d, r.x - CX, z], [WT, r.d, r.x + r.w - CX, z]].forEach(a =>
      box(a[0], h, a[1], WALL, a[2], h / 2, a[3], g));
    const e = new THREE.LineSegments(new THREE.EdgesGeometry(
      new THREE.BoxGeometry(r.w, h, r.d)), EDGE);
    e.position.set(x, h / 2, z); g.add(e);
    if (r.k === 'stairs') {
      for (let k = 0; k < 8; k++) box(r.w * 0.8, 0.12, r.d / 9,
        mat(C.edge), x, 0.15 + k * 0.32, r.y - CZ + r.d / 9 * (k + 0.5), g);
    }
  }
  // the AC on the back wall: lit when it runs, grey when off, faint when
  // no camera reads it
  if (r.seen !== 'none' && !r.open) {
    const on = r.ac === 'on', m = mat(on ? (r.waste ? C.waste : C.ac) :
      C.edge, {emissive: on ? col(r.waste ? C.waste : C.ac) : col('#000'),
      emissiveIntensity: on ? 0.9 : 0, transparent: r.ac == null,
      opacity: r.ac == null ? 0.35 : 1});
    box(Math.min(1.4, r.w * 0.4), 0.35, 0.22, m, x, WH * 0.8,
      r.y + r.d - CZ - 0.2, g);
    if (r.waste) pulses.push(m);
  }
  // a figure for each person counted, in rows: the count, not the seats
  const n = Math.min(24, r.p || 0);
  if (n) {
    const cols = Math.max(1, Math.min(n, Math.floor((r.w - 0.6) / 0.8)));
    for (let k = 0; k < n; k++) {
      const px = r.x + 0.5 + (k % cols) * 0.8 + 0.2 - CX;
      const pz = r.y + 0.6 + Math.floor(k / cols) * 0.9 - CZ;
      if (pz > r.y + r.d - CZ - 0.3) break;
      const b = new THREE.Mesh(bodyGeo, BODY); b.position.set(px, 0.48, pz);
      g.add(b);
      const h = new THREE.Mesh(headGeo, BODY); h.position.set(px, 1.02, pz);
      g.add(h);
    }
  }
  // its name: on one floor every room; on all floors only the busy ones
  const busy = (r.p || 0) > 0 || r.waste || r.ac === 'on';
  const text = r.n + ((r.p || 0) > 0 ? '  ' + r.p : '');
  const t = label(text, r.open ? 0.75 : 0.85, r.waste ? C.waste : (r.open ?
    C.muted : C.text));
  t.position.set(x, (r.k === 'stairs' ? WH * 2 : WH) + 0.9, z); g.add(t);
  t.userData = {busy: busy};
  tags[r.f].push(t);
});

// "Real look" (this laptop only): each room's cloud from its own camera's
// picture of it empty (twin_depth.py), fitted into the room's box
const real = [], under = [];
function b64(s, T) { const b = atob(s), u = new Uint8Array(b.length);
  for (let i = 0; i < b.length; i++) u[i] = b.charCodeAt(i);
  return new T(u.buffer); }
(D.clouds || []).forEach(c => {
  const r = D.rooms.find(q => q.n === c.room); if (!r || !c.n) return;
  const p = b64(c.p, Int16Array), k = b64(c.c, Uint8Array);
  const bw = Math.max(0.5, (c.box[2] - c.box[0]) / 100),
    bd = Math.max(0.5, (c.box[3] - c.box[1]) / 100);
  const s0 = Math.min(r.w / bw, r.d / bd), s1 = Math.min(r.w / bd, r.d / bw);
  const turn = s1 > s0 * 1.15, s = Math.max(0.3, Math.min(1.8, turn ? s1 : s0));
  const fw = (turn ? bd : bw) * s, fd = (turn ? bw : bd) * s;
  const ox = r.x + (r.w - fw) / 2 - CX, oz = r.y + (r.d - fd) / 2 - CZ;
  const pos = new Float32Array(c.n * 3), cols = new Float32Array(c.n * 3);
  for (let i = 0; i < c.n; i++) {
    const a = (p[3 * i] - c.box[0]) / 100 * s, b = (p[3 * i + 1] - c.box[1]) / 100 * s;
    pos[3 * i] = ox + (turn ? b : a); pos[3 * i + 2] = oz + (turn ? fd - a : b);
    pos[3 * i + 1] = 0.08 + p[3 * i + 2] / 100 * s;
    cols[3 * i] = k[3 * i] / 255; cols[3 * i + 1] = k[3 * i + 1] / 255;
    cols[3 * i + 2] = k[3 * i + 2] / 255;
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.BufferAttribute(pos, 3));
  g.setAttribute('color', new THREE.BufferAttribute(cols, 3));
  const pts = new THREE.Points(g, new THREE.PointsMaterial({size: 0.17,
    vertexColors: true, sizeAttenuation: true}));
  groups[r.f].add(pts); real.push(pts);
  const tile = pick.find(m => m.userData === r);
  if (tile) { tile.material.transparent = true; under.push(tile); }
});
// the room's state colour stays, faint, under its real look
let realOn = real.length > 0;
function showReal() {
  real.forEach(o => { o.visible = realOn; });
  under.forEach(t => { t.material.opacity = realOn ? 0.28 : 1; });
  dirty = 3;
}
showReal();

// floors: all, stacked apart, or one
let current = D.start;
const bar = document.getElementById('bar');
function show(k) {
  current = k;
  groups.forEach((g, i) => { g.visible = (k < 0 || i === k);
    g.position.y = k < 0 ? i * S : 0; });
  tags.forEach(ts => ts.forEach(t => { t.visible = k >= 0 || t.userData.busy; }));
  buttons(); frame();
}
function bounds() {
  // what is shown, the outside places round it too: [cx, cz, w, d]
  let x0 = 0, z0 = 0, x1 = mx, z1 = mz;
  D.rooms.forEach(r => { if (current >= 0 && r.f !== current) return;
    x0 = Math.min(x0, r.x); z0 = Math.min(z0, r.y);
    x1 = Math.max(x1, r.x + r.w); z1 = Math.max(z1, r.y + r.d); });
  return [(x0 + x1) / 2 - CX, (z0 + z1) / 2 - CZ, x1 - x0, z1 - z0];
}
function frame() {
  const all = current < 0, h = all ? (D.floors.length - 1) * S : 0;
  const aspect = Math.max(0.5, Math.min(2.2, wrap.clientWidth /
    wrap.clientHeight));
  const b = bounds();
  const span = Math.max(b[2], b[3] * 1.2) * (all ? 1.05 : 0.95) /
    Math.min(1.2, Math.sqrt(aspect)) + (all ? h * 0.75 : 0);
  ctl.target.set(b[0], all ? h / 2 : 0, b[1]);
  // all floors from lower down, so the storeys stand apart
  cam.position.set(b[0] + span * 0.42, (all ? h / 2 : 0) + span *
    (all ? 0.5 : 0.8), b[1] + span * (all ? 1.05 : 0.92));
  ctl.update(); dirty = 3;
}
function top() {
  const b = bounds();
  const aspect = Math.max(0.5, wrap.clientWidth / wrap.clientHeight);
  const span = Math.max(b[2] / aspect, b[3]) * 1.25;
  const y = (current < 0 ? (D.floors.length - 1) * S : 0);
  ctl.target.set(b[0], y, b[1]);
  cam.position.set(b[0], y + span * 1.05, b[1] + 0.01);
  ctl.update(); dirty = 3;
}
function buttons() {
  bar.innerHTML = '';
  ['All floors'].concat(D.floors.map(f => f.name)).forEach((name, i) => {
    const b = document.createElement('button'); b.textContent = name;
    b.className = (i - 1 === current) ? 'on' : '';
    b.onclick = () => show(i - 1); bar.appendChild(b); });
  const s = document.createElement('span'); s.className = 'sp';
  bar.appendChild(s);
  if (real.length) {
    const q = document.createElement('button'); q.textContent = 'Real look';
    q.className = realOn ? 'on' : '';
    q.onclick = () => { realOn = !realOn; showReal(); buttons(); };
    bar.appendChild(q);
  }
  const t = document.createElement('button'); t.textContent = 'Plan view';
  t.onclick = top; bar.appendChild(t);
  const x = document.createElement('button');
  x.textContent = ctl.enabled ? 'Done' : 'Turn & zoom';
  x.className = ctl.enabled ? 'on' : '';
  x.onclick = () => { ctl.enabled = !ctl.enabled;
    cv.style.touchAction = ctl.enabled ? 'none' : 'pan-y'; buttons(); };
  bar.appendChild(x);
}

// point at a room for its numbers; tap it for its card
const tip = document.getElementById('tip'), card = document.getElementById('card');
const ray = new THREE.Raycaster(), m2 = new THREE.Vector2();
function hit(ev) {
  const b = cv.getBoundingClientRect();
  m2.x = ((ev.clientX - b.left) / b.width) * 2 - 1;
  m2.y = -((ev.clientY - b.top) / b.height) * 2 + 1;
  ray.setFromCamera(m2, cam);
  const h = ray.intersectObjects(pick.filter(m => m.parent.visible), false)[0];
  return h ? h.object.userData : null;
}
function esc(t) { const d = document.createElement('div');
  d.textContent = t == null ? '' : String(t); return d.innerHTML; }
function lines(r) {
  const ppl = r.open && r.p == null ? (r.st === 'unknown' ? 'not known' : '') :
    (r.p == null ? 'not known' : (r.p === 0 ? 'nobody in' : r.p +
    (r.p === 1 ? ' person' : ' people') + ' counted'));
  const ac = r.seen === 'none' ? 'no AC' : (r.ac === 'on' ? 'AC running' +
    (r.u ? ' (' + r.u + ' unit' + (r.u === 1 ? '' : 's') + ')' : '') :
    (r.ac === 'off' ? 'AC off' : (r.seen === 'hidden' ?
    'AC: no camera sees it' : 'AC not read')));
  return [ppl, r.open ? '' : ac].filter(Boolean).join(' &middot; ');
}
cv.addEventListener('pointermove', ev => {
  const r = hit(ev);
  if (!r) { tip.style.display = 'none'; return; }
  tip.innerHTML = '<b>' + esc(r.n) + '</b><br>' + lines(r) +
    (r.waste ? '<br><b style="color:' + C.waste + '">AC on, nobody in</b>' : '') +
    '<br><span class="mut">' + esc(r.id) + ' &middot; tap for more</span>';
  const b = wrap.getBoundingClientRect(); tip.style.display = 'block';
  tip.style.left = Math.min(b.width - 260, ev.clientX - b.left + 14) + 'px';
  tip.style.top = (ev.clientY - b.top + 14) + 'px';
});
cv.addEventListener('pointerleave', () => { tip.style.display = 'none'; });
let downAt = null;
cv.addEventListener('pointerdown', ev => { downAt = [ev.clientX, ev.clientY]; });
cv.addEventListener('pointerup', ev => {
  if (!downAt || Math.hypot(ev.clientX - downAt[0], ev.clientY - downAt[1]) > 6)
    return;
  const r = hit(ev);
  if (!r) { card.style.display = 'none'; return; }
  const size = r.w.toFixed(1) + ' &times; ' + r.d.toFixed(1) + ' m';
  card.innerHTML = '<span class="x" id="cx">&times;</span><b>' + esc(r.n) +
    '</b><br>' + lines(r) +
    (r.waste ? '<br><b style="color:' + C.waste + '">AC on, nobody in</b>' : '') +
    (r.since ? '<br><span class="mut">since ' + esc(r.since) + '</span>' : '') +
    '<br><span class="mut">' + esc(r.id) + ' &middot; ' +
    esc(D.floors[r.f].name) + ' &middot; ' + size + '<br>' +
    (r.src === 'cameras' ? 'size from the cameras, not measured' :
     'measured (' + esc(r.src) + ')') + '</span>';
  if (r.q) {
    const a = document.createElement('a'); a.href = r.q; a.target = '_top';
    a.innerHTML = 'Open this room &rarr;';
    card.appendChild(document.createElement('br')); card.appendChild(a);
  }
  card.style.display = 'block';
  document.getElementById('cx').onclick = () => { card.style.display = 'none'; };
});

function resize() {
  R.setSize(wrap.clientWidth, wrap.clientHeight);
  cam.aspect = wrap.clientWidth / wrap.clientHeight;
  cam.updateProjectionMatrix(); if (!ctl.enabled) frame();
}
window.addEventListener('resize', resize);
['pointerdown', 'pointermove', 'wheel', 'touchstart'].forEach(e =>
  cv.addEventListener(e, () => { dirty = Math.max(dirty, 2); },
    {passive: true}));
show(D.floors.findIndex(f => f.name === D.start));
const clock = new THREE.Clock();
(function tick() {
  requestAnimationFrame(tick);
  if (!(ctl.enabled || dirty > 0 || pulses.length)) return;
  dirty = Math.max(0, dirty - 1);
  const t = clock.getElapsedTime();
  pulses.forEach(m => { m.emissiveIntensity = 0.35 + 0.35 * Math.sin(t * 3.2); });
  ctl.update(); R.render(scene, cam);
})();
})();
</script></body></html>"""


def page(data, mode="dark", height=680):
    """The plan as one HTML page (for st.components.v1.html)."""
    c = dict(twin_view.PALETTE.get(mode, twin_view.PALETTE["dark"]))
    out = _PAGE
    for k, v in (("__H__", str(int(height))), ("__BG1__", c["bg1"]),
                 ("__BG2__", c["bg2"]), ("__LINE__", c["line"]),
                 ("__PANEL__", c["panel"]), ("__TEXT__", c["text"]),
                 ("__MUTED__", c["muted"]), ("__OCC__", c["occupied"]),
                 ("__EMPTY__", c["empty"]), ("__WASTE__", c["waste"]),
                 ("__AC__", c["ac"]), ("__UNK__", c["unknown"]),
                 ("__OUT__", c["outside"]), ("__THREE__", THREE),
                 ("__ORBIT__", ORBIT)):
        out = out.replace(k, v)
    # the data last: a room's name can never be read as a placeholder
    out = out.replace("__COLS__", json.dumps(c))
    return out.replace("__DATA__", json.dumps(data).replace("</", "<\\/"))


def scene_data(plan, latest=None, ac_of=None, links=None, start=None,
               clouds=None, desks=None, people_at=None, desks_at=None):
    """twin_plan.scene plus each room's link, the floor to open on (by
    name; None = all floors) and -- on this laptop only, never the hosted
    page -- the rooms' clouds from their cameras (twin_look.clouds), where
    the cameras see people and desks (twin_seats: plan metres)."""
    data = twin_plan.scene(plan, latest, ac_of, desks)
    links = links or {}
    people_at, desks_at = people_at or {}, desks_at or {}
    for r in data["rooms"]:
        r["q"] = links.get(r["n"], "")
        r["pos"] = people_at.get(r["n"], [])
        r["dpos"] = desks_at.get(r["n"], [])
    names = [f["name"] for f in data["floors"]]
    data["start"] = start if start in names else None
    on_plan = {r["n"] for r in data["rooms"]}
    data["clouds"] = [c for c in (clouds or {}).values()
                      if c.get("room") in on_plan]
    return data
