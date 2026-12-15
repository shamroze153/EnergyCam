// fire_drill.js -- the 140-H fire drill, a game on the 3D tab's walk mode.
// fire_drill.py puts it on the page with fire_drill.yaml's numbers.
// 9 Dec 2026, Shamroze: "140H Fire drill ham virtually krwana chahte hyn game
// wale mode me". A Drill / Training Simulation, never a replacement for the
// building's real fire drill: the label is on screen the whole time.
//
// A layer of its own over twin_rooms.js: it reaches the walk only through
// window.twinWalk (one line there) and wraps the walk's step and exit.
// * The alarm (a siren made here, no sound file), and a fire in a room of
//   your floor (the UPS, inverter, data centre, pantry and kitchen more
//   often). Its smoke spreads through the doors: a distance field over the
//   walk's own walls, the same walls the figure bumps into.
// * One way out is blocked by a barrier the figure cannot pass. Another
//   always stays open.
// * Floors change only on a stair's landing (E/Q, ▲ ▼ or the stair button),
//   and only toward the ground. There is no lift.
// * C or ⬇ crouches: slower, and smoke hurts far less.
// * Green EXIT signs mark the stairs and the ways out. 💡 shows the way, and
//   costs points.
// * At the assembly point: the time, a medal, the points, the way walked on
//   a map, and a certificate the player names themself (nothing is kept).
// Rooms and places only, never a person or a desk: it may go on the hosted page.
// window.fireDrill: state(), start('here'|'random'), end(), routes() (each
// floor's longest way out), check() (what the figure's floor can reach).
(() => {
const el = document.getElementById('drillData');
if (!el) return;
let DATA;
try { DATA = JSON.parse(el.textContent); } catch (e) { return; }
let tries = 0;
const wait = setInterval(() => {
  const W = window.twinWalk;
  if (W || ++tries > 400) { clearInterval(wait); if (W) { try { init(W); } catch (e) { console.warn('drill', e); } } }
}, 250);

function init(W) {
const {THREE, st, root, D, cx, cz, LEVEL, BUILDING, ANNEX} = W;
const CELL = 0.2, CLEAR = 0.24, CROUCH_K = 0.55, SQ = Math.SQRT2;
// 9 Dec, Shamroze on his phone: "hang bht horaha h" -- a phone draws one smoke
// layer, the fire at 12 frames a second, and nothing at all while it stands still
const PHONE = matchMedia('(pointer: coarse)').matches || /Android|iPhone|iPod|Mobile/i.test(navigator.userAgent);
const WALK = DATA.walk_mps || 1.2, FLIGHT = DATA.flight_s || 10;
const NOT = new Set(DATA.not_rooms || []);
const inR = (x, z, r, m) => x > r[0] + (m || 0) && x < r[0] + r[2] - (m || 0) && z > r[1] + (m || 0) && z < r[1] + r[3] - (m || 0);
const mid = r => [r[0] + r[2] / 2, r[1] + r[3] / 2];
const rr = r => [r.x, r.z, r.w, r.d];
const short = n => String(n || '').replace(/^140-H /, '');
const esc = s => { const d = document.createElement('div'); d.textContent = s == null ? '' : String(s); return d.innerHTML; };
const LV = DATA.drill_floors || [-1, 0, 1];          // the floors a drill starts on (not yet the Cafe floor)
const floorTitle = l => W.floorTitle ? W.floorTitle(l) : ({'-1': 'Basement', 0: 'Ground floor', 1: 'First floor', 2: 'Cafe floor'})[l];
const indoor = (r, l) => inR(...mid(rr(r)), BUILDING) || ((l === 0 || l === 1) && inR(...mid(rr(r)), ANNEX));
const roomOK = r => r.w > 0 && !NOT.has(r.kind) && indoor(r, r.level || 0);

// ---------------------------------------------------------------- the floor as cells
// the cells the figure's middle can stand on: the walk's own floor and walls
function bounds(l) {
  if (l === 0) {
    const lv = D.rooms.filter(r => !(r.level || 0));
    return [Math.min(...lv.map(r => r.x)) - 2, Math.min(...lv.map(r => r.z)) - 2, Math.max(...lv.map(r => r.x + r.w)) + 2, Math.max(...lv.map(r => r.z + r.d)) + 2];
  }
  let b = [BUILDING[0], BUILDING[1], BUILDING[0] + BUILDING[2], BUILDING[1] + BUILDING[3]];
  const add = r => { b = [Math.min(b[0], r[0]), Math.min(b[1], r[1]), Math.max(b[2], r[0] + r[2]), Math.max(b[3], r[1] + r[3])]; };
  if (l === 1) add([ANNEX[0], ANNEX[1], ANNEX[2] + 1.8, ANNEX[3]]);
  D.rooms.filter(r => (r.level || 0) === l).forEach(r => add(rr(r)));
  return [b[0] - 0.5, b[1] - 0.5, b[2] + 0.5, b[3] + 0.5];
}
function makeGrid(l, segs) {
  const [x0, z0, x1, z1] = bounds(l), nx = Math.ceil((x1 - x0) / CELL), nz = Math.ceil((z1 - z0) / CELL), free = new Uint8Array(nx * nz);
  for (let j = 0; j < nz; j++) for (let i = 0; i < nx; i++) free[j * nx + i] = W.walkable(l, x0 + (i + 0.5) * CELL, z0 + (j + 0.5) * CELL) ? 1 : 0;
  for (const s of segs || []) {
    const ax = s[0], az = s[1], ux = s[2] - ax, uz = s[3] - az, L2 = ux * ux + uz * uz || 1e-9;
    const i0 = Math.max(0, Math.floor((Math.min(s[0], s[2]) - CLEAR - x0) / CELL)), i1 = Math.min(nx - 1, Math.floor((Math.max(s[0], s[2]) + CLEAR - x0) / CELL));
    const j0 = Math.max(0, Math.floor((Math.min(s[1], s[3]) - CLEAR - z0) / CELL)), j1 = Math.min(nz - 1, Math.floor((Math.max(s[1], s[3]) + CLEAR - z0) / CELL));
    for (let j = j0; j <= j1; j++) for (let i = i0; i <= i1; i++) {
      const px = x0 + (i + 0.5) * CELL - ax, pz = z0 + (j + 0.5) * CELL - az, t = Math.max(0, Math.min(1, (px * ux + pz * uz) / L2));
      if (Math.hypot(px - ux * t, pz - uz * t) < CLEAR) free[j * nx + i] = 0;
    }
  }
  return {l, x0, z0, nx, nz, free};
}
const cellOf = (g, x, z) => { const i = Math.floor((x - g.x0) / CELL), j = Math.floor((z - g.z0) / CELL); return i < 0 || j < 0 || i >= g.nx || j >= g.nz ? -1 : j * g.nx + i; };
const centre = (g, c) => [g.x0 + (c % g.nx + 0.5) * CELL, g.z0 + (Math.floor(c / g.nx) + 0.5) * CELL];
// the nearest free cell (a room's middle may be its table; the figure stands beside it)
function freeNear(g, x, z, rmax) {
  const c = cellOf(g, x, z);
  if (c >= 0 && g.free[c]) return c;
  const i0 = Math.floor((x - g.x0) / CELL), j0 = Math.floor((z - g.z0) / CELL), R = Math.ceil((rmax || 2) / CELL);
  let best = -1, bd = 1e9;
  for (let dj = -R; dj <= R; dj++) for (let di = -R; di <= R; di++) {
    const i = i0 + di, j = j0 + dj;
    if (i < 0 || j < 0 || i >= g.nx || j >= g.nz) continue;
    const k = j * g.nx + i;
    if (g.free[k] && di * di + dj * dj < bd) { bd = di * di + dj * dj; best = k; }
  }
  return best;
}
function rectCells(g, r, d0, out) {
  for (let z = r[1] + CELL / 2; z < r[1] + r[3]; z += CELL) for (let x = r[0] + CELL / 2; x < r[0] + r[2]; x += CELL) {
    const c = cellOf(g, x, z);
    if (c >= 0 && g.free[c]) out.push([c, d0 || 0]);
  }
  return out;
}
// metres over free cells from the sources [[cell, metres to start]], eight ways, never across a corner
const D8 = [[1, 0, 1], [-1, 0, 1], [0, 1, 1], [0, -1, 1], [1, 1, SQ], [1, -1, SQ], [-1, 1, SQ], [-1, -1, SQ]];
function field(g, sources, mask) {
  // (Float64: a Float32 distance rounds below the heap's own and its cell is never opened)
  const N = g.nx * g.nz, nx = g.nx, dist = new Float64Array(N).fill(Infinity), hd = [], hc = [];
  const push = (d, c) => {
    let i = hd.length; hd.push(d); hc.push(c);
    while (i > 0) { const p = (i - 1) >> 1; if (hd[p] <= d) break; hd[i] = hd[p]; hc[i] = hc[p]; i = p; }
    hd[i] = d; hc[i] = c;
  };
  const pop = () => {
    const c = hc[0], ld = hd.pop(), lc = hc.pop(), n = hd.length;
    if (n) {
      let i = 0;
      for (;;) { let m = 2 * i + 1; if (m >= n) break; if (m + 1 < n && hd[m + 1] < hd[m]) m++; if (hd[m] >= ld) break; hd[i] = hd[m]; hc[i] = hc[m]; i = m; }
      hd[i] = ld; hc[i] = lc;
    }
    return c;
  };
  for (const [c, d0] of sources) if (c >= 0 && g.free[c] && (!mask || mask[c]) && d0 < dist[c]) { dist[c] = d0; push(d0, c); }
  while (hd.length) {
    const d = hd[0], c = pop();
    if (d > dist[c]) continue;
    const i = c % nx, j = (c - i) / nx;
    for (const [di, dj, w] of D8) {
      const ii = i + di, jj = j + dj;
      if (ii < 0 || jj < 0 || ii >= nx || jj >= g.nz) continue;
      const k = jj * nx + ii;
      if (!g.free[k] || (mask && !mask[k])) continue;
      if (di && dj && (!g.free[j * nx + ii] || !g.free[jj * nx + i])) continue;
      const nd = d + w * CELL;
      if (nd < dist[k]) { dist[k] = nd; push(nd, k); }
    }
  }
  return dist;
}
// downhill from a cell to the nearest target
function pathFrom(g, dist, c) {
  const out = [];
  for (let n = 0; c >= 0 && n < 6000; n++) {
    out.push(centre(g, c));
    if (dist[c] < 0.01) break;
    const i = c % g.nx, j = (c - i) / g.nx;
    let best = c, bd = dist[c];
    for (const [di, dj] of D8) {
      const ii = i + di, jj = j + dj;
      if (ii < 0 || jj < 0 || ii >= g.nx || jj >= g.nz) continue;
      const k = jj * g.nx + ii;
      if (dist[k] < bd) { bd = dist[k]; best = k; }
    }
    if (best === c) break;
    c = best;
  }
  return out;
}
// the way out from floor l: the assembly point on the ground, else a stair toward the ground
// (14 Dec: a stair may pass a floor by -- the cafe floor's fire-exit stair runs outside from the
// cafe floor to the garden -- so the next floor it serves, not simply the next floor)
function nextAt(s, l, dir) { const ks = Object.keys(s.at).map(Number).filter(k => dir < 0 ? k < l : k > l); return ks.length ? (dir < 0 ? Math.max(...ks) : Math.min(...ks)) : null; }
function towardGround(s, l) { if (l === 0 || !s.at[String(l)]) return null; const to = nextAt(s, l, l > 0 ? -1 : 1); return to != null && Math.abs(to) < Math.abs(l) ? to : null; }
function targets(g, l, base) {
  const src = [];
  if (l === 0) return rectCells(g, DATA.assembly.rect, 0, src);
  for (const s of DATA.stairs) {
    const to = towardGround(s, l);
    if (to == null) continue;
    // (14 Dec, Shamroze: the basement window is the backup -- "asal emergency gate woi hy", the door at
    // the stair's foot) a backup way counts as 40 m further, so the way shown is the real exit
    const b = (base ? base(s, to) : 0) + (s.backup ? 40 : 0);
    if (isFinite(b)) rectCells(g, s.at[String(l)], b, src);
  }
  return src;
}
function buildingMask(g) {
  const m = new Uint8Array(g.nx * g.nz);
  for (let j = 0; j < g.nz; j++) for (let i = 0; i < g.nx; i++) m[j * g.nx + i] = inR(g.x0 + (i + 0.5) * CELL, g.z0 + (j + 0.5) * CELL, BUILDING, 0.05) ? 1 : 0;
  return m;
}

// ---------------------------------------------------------------- what is drawn
const drillG = new THREE.Group(); drillG.visible = false; root.add(drillG);
const glowMat = (c, o) => new THREE.MeshBasicMaterial({color: c, transparent: true, opacity: o == null ? 0.85 : o, blending: THREE.AdditiveBlending, depthWrite: false, toneMapped: false, side: THREE.DoubleSide});
function canvasTex(w, h, draw) {
  const c = document.createElement('canvas'); c.width = w; c.height = h; draw(c.getContext('2d'), w, h);
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; return t;
}
function signTex(top, sub, bg, fg) {
  return canvasTex(512, 176, (x, w, h) => {
    x.fillStyle = bg; x.beginPath(); x.roundRect ? x.roundRect(6, 6, w - 12, h - 12, 22) : x.rect(6, 6, w - 12, h - 12); x.fill();
    x.lineWidth = 8; x.strokeStyle = 'rgba(255,255,255,.9)'; x.stroke();
    x.fillStyle = fg; x.textAlign = 'center'; x.textBaseline = 'middle';
    x.font = '900 ' + (sub ? 74 : 92) + 'px "Arial Black",Impact,system-ui,sans-serif'; x.fillText(top, w / 2, sub ? 70 : h / 2 + 4);
    if (sub) { x.font = '800 40px system-ui,sans-serif'; x.fillText(sub, w / 2, 136); }
  });
}
function sign(l, x, z, y, tex, s) {
  const sp = new THREE.Sprite(new THREE.SpriteMaterial({map: tex, depthWrite: false, toneMapped: false}));
  sp.scale.set(1.9 * (s || 1), 0.65 * (s || 1), 1); sp.position.set(x - cx, l * LEVEL + y, z - cz); sp.userData.l = l; sp.renderOrder = 3;
  drillG.add(sp); return sp;
}
const haloTex = canvasTex(128, 128, (x, w) => { const g = x.createRadialGradient(w / 2, w / 2, 0, w / 2, w / 2, w / 2);
  g.addColorStop(0, 'rgba(255,255,255,1)'); g.addColorStop(0.45, 'rgba(255,255,255,.45)'); g.addColorStop(1, 'rgba(255,255,255,0)'); x.fillStyle = g; x.fillRect(0, 0, w, w); });
function floorGlow(l, x, z, size, color, o) {
  const m = new THREE.Mesh(new THREE.PlaneGeometry(size, size), new THREE.MeshBasicMaterial({map: haloTex, color, transparent: true, opacity: o || 0.8, blending: THREE.AdditiveBlending, depthWrite: false, toneMapped: false, side: THREE.DoubleSide}));
  m.rotation.x = -Math.PI / 2; m.position.set(x - cx, l * LEVEL + 0.04, z - cz); m.userData.l = l; drillG.add(m); return m;
}
// the fixed marks: EXIT signs at the stairs (not on the ground: there you leave) and the ways out,
// the assembly point, the extinguishers seen so far
const marks = new THREE.Group(); drillG.add(marks);
function drawMarks() {
  marks.clear();
  const add = o => { drillG.remove(o); marks.add(o); return o; };
  for (const s of DATA.stairs) for (const k of Object.keys(s.at)) {
    const l = +k, to = towardGround(s, l);
    if (to == null) continue;
    const [x, z] = mid(s.at[k]);
    add(sign(l, x, z, 2.55, signTex(l < 0 ? 'EXIT ▲' : 'EXIT ▼', s.sign || (s.walk ? 'steel stair' : 'stairs'), '#15803d', '#fff')));
    add(floorGlow(l, x, z, 3.2, 0x22c55e, 0.55));
    // (beside the stair, never over its opening: the first side of it the walk can stand on)
    const r = s.at[k], wp = [[r[0] - 0.55, r[1] + r[3] / 2], [r[0] + r[2] + 0.55, r[1] + r[3] / 2], [r[0] + r[2] / 2, r[1] - 0.55], [r[0] + r[2] / 2, r[1] + r[3] + 0.55]]
      .find(q => !W.walkable || W.walkable(l, q[0], q[1])) || [x + 0.7, z];
    warden(l, wp[0], wp[1], 'THIS WAY!', l < 0 ? 'Stairs up ▲' : 'Stairs down ▼');
  }
  for (const e of DATA.exits) {
    const [x, z] = mid(e.rect), blocked = G.blocked && G.blocked.id === e.id;
    add(sign(0, x, z, 2.6, blocked ? signTex('BLOCKED ✕', 'raasta band', '#b91c1c', '#fff') : signTex('EXIT', short(e.name).replace(/ \(.*\)/, ''), '#15803d', '#fff')));
    if (blocked) barrier(e.rect);
    else warden(0, x + 0.7, z, 'EXIT HERE!', 'Keep going, don\'t stop');
  }
  const a = DATA.assembly, [ax, az] = mid(a.rect);
  add(sign(0, ax, az, 2.4, signTex('ASSEMBLY', 'POINT', '#15803d', '#fff'), 1.25));
  warden(0, ax + 1.3, az, 'ASSEMBLY POINT', 'Wait here · stay calm');
  const ring = new THREE.Mesh(new THREE.RingGeometry(Math.min(a.rect[2], a.rect[3]) / 2 - 0.35, Math.min(a.rect[2], a.rect[3]) / 2, 48), glowMat(0x22c55e, 0.85));
  ring.rotation.x = -Math.PI / 2; ring.position.set(ax - cx, 0.05, az - cz); ring.userData.l = 0; marks.add(ring);
  add(floorGlow(0, ax, az, Math.min(a.rect[2], a.rect[3]) * 1.1, 0x22c55e, 0.35));
  exts.length = 0;
  for (const xt of DATA.extinguishers || []) {
    const [x, z] = xt.at, l = xt.level, m = extMesh();
    m.position.set(x - cx, l * LEVEL, z - cz); m.userData.l = l; marks.add(m);
    const sg = add(sign(l, x, z, 1.25, signTex('FIRE EXT.', 'F: pick up', '#b91c1c', '#fff'), 0.5));
    exts.push({l, x, z, m, sg});
  }
}
// 15 Dec (Shamroze: "dusre character b run kr rahe ho or help kr re ho k is taraf run there, like
// English me"): people in the drill -- a fire warden in a yellow vest and white helmet at every stair
// and way out, waving and telling the way (in English), and a few colleagues on your floor running
// out along the way the drill knows; follow them. Simple figures, no person of the office: a drill.
const crew = new THREE.Group(); drillG.add(crew);
const NPC_M = {}, npcMat = c => NPC_M[c] || (NPC_M[c] = new THREE.MeshStandardMaterial({color: c, roughness: 0.75}));
function person(shirt, isWarden) {
  const g = new THREE.Group(), top = npcMat(isWarden ? 0xfacc15 : shirt); g.userData.legs = []; g.userData.arms = [];
  for (const sx of [-0.09, 0.09]) { const leg = new THREE.Mesh(new THREE.BoxGeometry(0.13, 0.8, 0.15), npcMat(0x2f3440)); leg.geometry.translate(0, -0.4, 0); leg.position.set(sx, 0.8, 0); leg.castShadow = true; g.add(leg); g.userData.legs.push(leg); }
  const body = new THREE.Mesh(new THREE.CylinderGeometry(0.17, 0.2, 0.68, 12), top); body.position.y = 1.14; body.castShadow = true; g.add(body);
  for (const sx of [-0.25, 0.25]) { const arm = new THREE.Mesh(new THREE.BoxGeometry(0.09, 0.6, 0.1), top); arm.geometry.translate(0, -0.27, 0); arm.position.set(sx, 1.44, 0); g.add(arm); g.userData.arms.push(arm); }
  const head = new THREE.Mesh(new THREE.SphereGeometry(0.12, 14, 10), npcMat(0xc68e6a)); head.position.y = 1.62; g.add(head);
  if (isWarden) { const hat = new THREE.Mesh(new THREE.SphereGeometry(0.14, 14, 8, 0, Math.PI * 2, 0, Math.PI / 2), npcMat(0xf8fafc)); hat.position.y = 1.64; g.add(hat); }
  return g;
}
function bubble(top, sub, y, s) {
  const sp = new THREE.Sprite(new THREE.SpriteMaterial({map: signTex(top, sub, '#ffffff', '#0f172a'), depthWrite: false, toneMapped: false}));
  sp.scale.set(1.45 * (s || 1), 0.5 * (s || 1), 1); sp.position.y = y; sp.renderOrder = 3; return sp;
}
// a warden: one of the office's real-looking people (MakeHuman, as the 3D's) in a hi-vis vest and a white
// helmet; the drawn figure until the people have loaded
let wardenK = 0;
function warden(l, x, z, top, sub) {
  const real = W.person && W.person(7 + wardenK++);
  let g;
  if (real) {
    g = new THREE.Group(); real.castShadow = true; g.add(real);
    const vest = new THREE.Mesh(new THREE.CylinderGeometry(0.2, 0.19, 0.46, 16, 1, true), new THREE.MeshStandardMaterial({color: 0xfde047, emissive: 0x6b5d00, roughness: 0.6, side: THREE.DoubleSide}));
    vest.position.y = 1.2; g.add(vest);
    for (const y of [1.06, 1.3]) { const band = new THREE.Mesh(new THREE.CylinderGeometry(0.205, 0.2, 0.035, 16, 1, true), new THREE.MeshStandardMaterial({color: 0xe5e7eb, emissive: 0x555555, metalness: 0.4, roughness: 0.3, side: THREE.DoubleSide})); band.position.y = y; g.add(band); }
    const hat = new THREE.Mesh(new THREE.SphereGeometry(0.135, 16, 8, 0, Math.PI * 2, 0, Math.PI / 2), npcMat(0xf8fafc)); hat.position.y = 1.66; g.add(hat);
    g.userData.arms = null;
  } else g = person(0, true);
  g.position.set(x - cx, l * LEVEL + gy(l, x, z), z - cz); g.userData.l = l; g.userData.warden = 1; g.add(bubble(top, sub, 2.1, 0.8)); marks.add(g); return g;
}
// the ground's height where the walk has it low (twinWalk.groundY: the west side, 15 Dec)
const gy = (l, x, z) => (l === 0 && W && W.groundY ? W.groundY(x, z) : 0);
const SHIRTS = [0x2563eb, 0xdb2777, 0x0d9488, 0x7c3aed, 0xea580c, 0x475569];
function spawnRunners() {
  crew.clear(); if (!G.grid || !G.route) return;
  const want = PHONE ? 2 : 3;
  for (let tries = 0; tries < 60 && crew.children.length < want; tries++) {
    const c = freeNear(G.grid, st.p[0] + (Math.random() - 0.5) * 18, st.p[1] + (Math.random() - 0.5) * 18, 1.5);
    if (c < 0 || !isFinite(G.route[c]) || G.route[c] < 4) continue;
    const [x, z] = centre(G.grid, c); if (Math.hypot(x - st.p[0], z - st.p[1]) < 2.5) continue;
    const path = pathFrom(G.grid, G.route, c); if (path.length < 6) continue;
    const k = crew.children.length, wk = W.npc && W.npc(k), g = wk ? wk.obj : person(SHIRTS[k % SHIRTS.length]);
    if (!k) g.add(bubble('FOLLOW ME!', 'This way out', 2.1, 0.75));
    g.position.set(x - cx, st.l * LEVEL + gy(st.l, x, z), z - cz); g.userData = Object.assign(g.userData, {l: st.l, path, i: 0, sp: 2.5 + Math.random() * 0.6, ph: Math.random() * 6, wait: 0.6 + Math.random() * 1.2, wk});
    crew.add(g);
  }
}
let crewT = 0;
function crewFrame(now, dt) {
  let busy = false;
  for (const g of crew.children.slice()) {
    const u = g.userData; if (u.l !== st.l) continue;
    if (u.wait > 0) { u.wait -= dt; continue; }          // a moment to notice the alarm, then off
    let go = u.sp * dt;
    while (go > 0 && u.i < u.path.length - 1) {
      const [tx, tz] = u.path[u.i + 1], px = g.position.x + cx, pz = g.position.z + cz, d = Math.hypot(tx - px, tz - pz);
      if (d <= go) { g.position.x = tx - cx; g.position.z = tz - cz; go -= d; u.i++; }
      else { g.position.x += (tx - px) / d * go; g.position.z += (tz - pz) / d * go; g.rotation.y = Math.atan2(tx - px, tz - pz); go = 0; }
    }
    if (u.wk) { u.ph += u.sp * dt / (1.3 + 0.25 * u.sp) * 2 * Math.PI; u.wk.set(u.ph, 1.45); g.position.y = st.l * LEVEL + gy(st.l, g.position.x + cx, g.position.z + cz); }   // a stride (two steps) a turn of the capture
    else { u.ph += dt * u.sp * 3.2; const s = Math.sin(u.ph);
      u.legs[0].rotation.x = 0.75 * s; u.legs[1].rotation.x = -0.75 * s; u.arms[0].rotation.x = -0.8 * s; u.arms[1].rotation.x = 0.8 * s;
      g.position.y = st.l * LEVEL + gy(st.l, g.position.x + cx, g.position.z + cz) + 0.04 * Math.abs(Math.cos(u.ph)); }
    if (u.i >= u.path.length - 1) crew.remove(g); else busy = true;
  }
  // the wardens on this floor face you and wave
  for (const g of marks.children) {
    if (!g.userData.warden || g.userData.l !== st.l) continue;
    const dx = st.p[0] - (g.position.x + cx), dz = st.p[1] - (g.position.z + cz);
    if (dx * dx + dz * dz > 400) continue;
    g.rotation.y = Math.atan2(dx, dz); busy = true;
    if (g.userData.arms) g.userData.arms[1].rotation.z = 2.5 + 0.45 * Math.sin(now / 160);
  }
  if (busy && now > crewT) { crewT = now + (PHONE ? 66 : 33); W.invalidate(1); }
}
// 15 Dec (Shamroze: "fire extinguisher use krna b seekha skte ho ... hath me leker use krna seekhle"):
// the drill's extinguishers can be picked up (F, or the 🧯 button) and used on the fire the way a
// course teaches it -- PASS: Pull the pin, Aim at the base, Squeeze, Sweep side to side -- from 2-4 m,
// facing the fire. A small fire goes out; the lesson after it stays: leave, and tell the warden.
const exts = [];
function extMesh() {
  const g = new THREE.Group(), red = new THREE.MeshStandardMaterial({color: 0xd61f1f, roughness: 0.35, metalness: 0.1}), blk = npcMat(0x1f2937);
  const body = new THREE.Mesh(new THREE.CylinderGeometry(0.085, 0.085, 0.46, 18), red); body.position.y = 0.25; body.castShadow = true; g.add(body);
  const top = new THREE.Mesh(new THREE.SphereGeometry(0.085, 14, 8, 0, Math.PI * 2, 0, Math.PI / 2), red); top.position.y = 0.48; g.add(top);
  const head = new THREE.Mesh(new THREE.BoxGeometry(0.05, 0.07, 0.12), blk); head.position.set(0, 0.57, 0.02); g.add(head);
  const hose = new THREE.Mesh(new THREE.CylinderGeometry(0.012, 0.012, 0.36, 8), blk); hose.position.set(0.08, 0.38, 0.06); hose.rotation.z = 0.25; g.add(hose);
  const pin = new THREE.Mesh(new THREE.TorusGeometry(0.025, 0.006, 6, 12), npcMat(0xfacc15)); pin.position.set(0, 0.57, 0.09); g.add(pin); g.userData.pin = pin;
  const label = new THREE.Mesh(new THREE.CylinderGeometry(0.0865, 0.0865, 0.14, 18, 1, true), npcMat(0xf8fafc)); label.position.y = 0.26; g.add(label);
  return g;
}
const sprayTex = puffTexOf();
function puffTexOf() { return canvasTex(64, 64, (x, w) => { const g = x.createRadialGradient(w / 2, w / 2, 0, w / 2, w / 2, w / 2); g.addColorStop(0, 'rgba(255,255,255,.95)'); g.addColorStop(1, 'rgba(255,255,255,0)'); x.fillStyle = g; x.fillRect(0, 0, w, w); }); }
const spray = new THREE.Group(); spray.visible = false; drillG.add(spray);
for (let i = 0; i < 16; i++) { const s = new THREE.Sprite(new THREE.SpriteMaterial({map: sprayTex, color: 0xf1f5f9, transparent: true, opacity: 0.85, depthWrite: false})); s.userData.ph = i / 16; spray.add(s); }
let held = null, extKey = false, extT = 0;
function extNear() { return exts.find(e => e.l === st.l && e.m.visible && Math.hypot(st.p[0] - e.x, st.p[1] - e.z) < 1.6); }
function fireNear() { const f = G.fire; return f && f.l === st.l && Math.hypot(st.p[0] - f.x, st.p[1] - f.z) < 7 ? f : null; }
function extAction() {                           // a tap of F / the button: pick up, then pull the pin
  if (G.phase !== 'run') return;
  if (!G.ext) { const e = extNear(); if (!e) return;
    G.ext = {e, pulled: false, charge: 100}; e.m.visible = false; e.sg.visible = false;
    held = extMesh(); held.position.set(0.24, 0.42, 0.05); held.scale.setScalar(0.95); W.fig.add(held);
    W.popup('🧯 Extinguisher uthaya', 'Aag ke paas jao (2-4 m) · phir F: Pull the pin'); W.invalidate(300); return; }
  if (!G.ext.pulled && fireNear()) { G.ext.pulled = true; if (held && held.userData.pin) held.userData.pin.visible = false;
    W.popup('📌 P — Pin nikaal di', 'A — Aim: aag ki jad (base) ki taraf muh karo · S — Squeeze: F dabaye rakho · S — Sweep'); W.invalidate(200); }
}
function extFrame(now, dt) {
  const b = $('fdExtBtn'), f = fireNear(), e = !G.ext && extNear();
  let label = '';
  if (e) label = '🧯 Uthao' + (coarse() ? '' : '  (F)');
  else if (G.ext && f && !G.ext.pulled) label = '📌 Pull the pin' + (coarse() ? '' : '  (F)');
  else if (G.ext && f && G.ext.pulled && G.ext.charge > 0) label = '💨 Squeeze & sweep' + (coarse() ? ' (daba ke rakho)' : '  (F daba ke rakho)');
  if (label) { if (b.textContent !== label) b.textContent = label; on('fdExt', true); } else on('fdExt', false);
  const spraying = extKey && G.ext && G.ext.pulled && f && G.ext.charge > 0;
  spray.visible = !!spraying;
  if (!spraying) return;
  const d = Math.hypot(f.x - st.p[0], f.z - st.p[1]), hx = Math.sin(st.head || 0), hz = Math.cos(st.head || 0);   // (the figure faces +z at head 0)
  const cosA = ((f.x - st.p[0]) * hx + (f.z - st.p[1]) * hz) / Math.max(d, 0.01), aimed = cosA > Math.cos(40 * Math.PI / 180) || d < 1.2;
  G.ext.charge = Math.max(0, G.ext.charge - dt * 8);
  if (now > extT) {
    if (!aimed) { extT = now + 2500; W.popup('A — Aim', 'Aag ki taraf muh karo, jad (base) par nishana'); }
    else if (d > 4.5) { extT = now + 2500; W.popup('Thora qareeb', '2-4 m se chalao'); }
  }
  if (aimed && d <= 4.5) f.k = Math.max(0, (f.k == null ? 1 : f.k) - dt * 0.2);
  // the cloud from the nozzle to the fire's base, sweeping side to side
  const n0 = new THREE.Vector3(); held.getWorldPosition(n0); n0.y += 0.3;
  const tx = f.x - cx, ty = f.l * LEVEL + 0.25, tz = f.z - cz, sw = Math.sin(now / 260) * 0.7, px = -(tz - n0.z), pz = tx - n0.x, pl = Math.hypot(px, pz) || 1;
  for (const s of spray.children) {
    const u = (now / 650 + s.userData.ph) % 1, k = aimed ? 1 : 0.6;
    s.position.set(n0.x + (tx - n0.x) * u * k + px / pl * sw * u, n0.y + (ty - n0.y) * u * k, n0.z + (tz - n0.z) * u * k + pz / pl * sw * u);
    s.scale.setScalar(0.25 + 1.1 * u); s.material.opacity = 0.95 * (1 - u * 0.7);
  }
  W.invalidate(1);
  if (f.k <= 0) {                                 // out
    drillG.remove(f.g); G.fire = null; G.fireOut = true; spray.visible = false; extKey = false;
    W.popup('✅ Aag bujh gayi! (PASS sahi)', 'Ab bhi bahar niklo aur warden ko batao', true);
  } else if (G.ext.charge <= 0) W.popup('Extinguisher khali', 'Aag nahi bujhi: foran bahar niklo');
}
// a red and white barrier across a blocked way out (its four sides are walls for the figure)
function barrier(r) {
  const g = new THREE.Group(), red = new THREE.MeshStandardMaterial({color: 0xdc2626, roughness: 0.5}), white = new THREE.MeshStandardMaterial({color: 0xf5f5f5, roughness: 0.5});
  const along = r[2] >= r[3], len = along ? r[2] : r[3], n = Math.max(2, Math.round(len / 0.5));
  for (let i = 0; i < n; i++) for (const y of [0.55, 0.95]) {
    const b = new THREE.Mesh(new THREE.BoxGeometry(along ? len / n : 0.08, 0.16, along ? 0.08 : len / n), (i + (y > 0.6 ? 1 : 0)) % 2 ? red : white);
    const t = (i + 0.5) / n; b.position.set(along ? r[0] + t * r[2] : r[0] + r[2] / 2, y, along ? r[1] + r[3] / 2 : r[1] + t * r[3]); g.add(b);
  }
  for (const t of [0, 1]) { const p = new THREE.Mesh(new THREE.CylinderGeometry(0.05, 0.05, 1.1, 8), red); p.position.set(along ? r[0] + t * r[2] : r[0] + r[2] / 2, 0.55, along ? r[1] + r[3] / 2 : r[1] + t * r[3]); g.add(p); }
  g.position.set(-cx, 0, -cz); g.userData.l = 0; marks.add(g);
}
function barrierSegs(r) {
  const [x0, z0] = r, x1 = r[0] + r[2], z1 = r[1] + r[3];
  return [[x0, z0, x1, z0], [x1, z0, x1, z1], [x1, z1, x0, z1], [x0, z1, x0, z0]].map(s =>
    s.concat([Math.min(s[0], s[2]) - 0.5, Math.max(s[0], s[2]) + 0.5, Math.min(s[1], s[3]) - 0.5, Math.max(s[1], s[3]) + 0.5, 1, 1.1]));
}
// the fire: flickering cones over a glow (no light of its own: a new light would recompile every material)
function makeFire(l, x, z, k) {
  const g = new THREE.Group(), flames = [];
  g.position.set(x - cx, l * LEVEL, z - cz); g.userData.l = l;
  for (let i = 0; i < 8; i++) {
    const h = 0.9 + Math.random() * 1.2, r = 0.22 + Math.random() * 0.3, geo = new THREE.ConeGeometry(r, h, 10, 1, true); geo.translate(0, h / 2, 0);
    const m = new THREE.Mesh(geo, glowMat([0xffd23f, 0xff8a1a, 0xff3d14][i % 3], 0.8));
    const a = i / 8 * Math.PI * 2, d = i ? 0.2 + Math.random() * 0.55 : 0;
    m.position.set(Math.cos(a) * d, 0, Math.sin(a) * d); m.userData.ph = Math.random() * 6; m.renderOrder = 4; g.add(m); flames.push(m);   // over the smoke
  }
  const glow = new THREE.Mesh(new THREE.PlaneGeometry(5, 5), new THREE.MeshBasicMaterial({map: haloTex, color: 0xff6a1a, transparent: true, opacity: 0.9, blending: THREE.AdditiveBlending, depthWrite: false, toneMapped: false, side: THREE.DoubleSide}));
  glow.rotation.x = -Math.PI / 2; glow.position.y = 0.05; g.add(glow);
  // 14 Dec, Shamroze: "thora dhuan ... bhi dikhao": a column of smoke rising off the fire and
  // spreading under the ceiling, and sparks
  const puffs = [], embers = [];
  for (let i = 0; i < 12; i++) {
    const sp = new THREE.Sprite(new THREE.SpriteMaterial({map: puffTex, color: i % 3 ? 0x3f3d3c : 0x6a6662, transparent: true, opacity: 0, depthWrite: false}));
    sp.userData = {ph: i / 12, dx: (Math.random() - 0.5) * 0.6, dz: (Math.random() - 0.5) * 0.6}; sp.renderOrder = 3; g.add(sp); puffs.push(sp);
  }
  for (let i = 0; i < 10; i++) {
    const e = new THREE.Sprite(new THREE.SpriteMaterial({map: haloTex, color: 0xffa020, transparent: true, blending: THREE.AdditiveBlending, depthWrite: false, toneMapped: false}));
    e.scale.setScalar(0.09); e.userData = {ph: Math.random(), a: Math.random() * 6.28}; e.renderOrder = 4; g.add(e); embers.push(e);
  }
  g.scale.setScalar(k || 1); drillG.add(g);
  return {g, flames, glow, puffs, embers, l, x, z};
}
const puffTex = canvasTex(128, 128, (x, w) => {
  for (let i = 0; i < 9; i++) {
    const px = w * (0.3 + 0.4 * Math.random()), py = w * (0.3 + 0.4 * Math.random()), r = w * (0.18 + 0.14 * Math.random()), g = x.createRadialGradient(px, py, 0, px, py, r);
    g.addColorStop(0, 'rgba(255,255,255,.55)'); g.addColorStop(1, 'rgba(255,255,255,0)'); x.fillStyle = g; x.fillRect(0, 0, w, w);
  }
});
function animFire(f, now, t) {
  if (!f) return;
  const grow = Math.min(1.7, 0.75 + t / 70);
  f.g.scale.setScalar(grow * (f.k == null ? 1 : Math.max(0.04, f.k)));   // (an extinguisher shrinks it)
  for (const m of f.flames) { const p = m.userData.ph; m.scale.y = 0.75 + 0.3 * Math.sin(now / 85 + p) + 0.12 * Math.sin(now / 37 + p * 2); m.scale.x = m.scale.z = 0.9 + 0.12 * Math.sin(now / 63 + p); }
  f.glow.material.opacity = 0.7 + 0.25 * Math.sin(now / 70);
  const T = now / 1000;
  for (const s of f.puffs || []) {      // up for the first half of its life, then out under the ceiling
    const u = (T * 0.16 + s.userData.ph) % 1, up = Math.min(u / 0.55, 1), sp = u > 0.55 ? (u - 0.55) / 0.45 * 1.5 : 0;
    s.position.set(s.userData.dx * (1 + sp * 2.6), 0.5 + 1.7 * up, s.userData.dz * (1 + sp * 2.6));
    s.scale.setScalar(0.7 + 1.9 * u); s.material.opacity = 0.78 * Math.sin(Math.PI * u);
  }
  for (const e of f.embers || []) {
    const u = (T * 0.5 + e.userData.ph) % 1, a = e.userData.a + u * 3;
    e.position.set(Math.cos(a) * 0.3 * u, 0.3 + 1.4 * u, Math.sin(a) * 0.3 * u); e.material.opacity = 1 - u;
  }
}
// the smoke: a canvas of the floor's cells as two grey layers, 1.5 and 2.3 m up
const smoke = {cv: document.createElement('canvas'), tex: null, planes: [], box: null, a: null, noise: null};
function smokeLayers(g, l) {
  for (const p of smoke.planes) { drillG.remove(p); p.geometry.dispose(); p.material.dispose(); }
  smoke.planes = []; if (smoke.tex) smoke.tex.dispose(); smoke.tex = null;
  const cl = (v, n) => Math.max(0, Math.min(n, v));
  const i0 = cl(Math.floor((BUILDING[0] - g.x0) / CELL), g.nx), i1 = cl(Math.ceil((BUILDING[0] + BUILDING[2] - g.x0) / CELL), g.nx);
  const j0 = cl(Math.floor((BUILDING[1] - g.z0) / CELL), g.nz), j1 = cl(Math.ceil((BUILDING[1] + BUILDING[3] - g.z0) / CELL), g.nz);
  const w = i1 - i0, h = j1 - j0;
  smoke.box = {i0, j0, w, h}; if (w < 2 || h < 2) return;
  smoke.cv.width = w; smoke.cv.height = h; smoke.ctx = smoke.cv.getContext('2d'); smoke.img = smoke.ctx.createImageData(w, h);
  smoke.a = new Float32Array(w * h);
  // a soft cloud: value noise about 2 m across
  const hash = (a, b) => { const s = Math.sin(a * 127.1 + b * 311.7) * 43758.5453; return s - Math.floor(s); };
  const vn = (x, z) => { const xi = Math.floor(x), zi = Math.floor(z), fx = x - xi, fz = z - zi, u = fx * fx * (3 - 2 * fx), v = fz * fz * (3 - 2 * fz);
    return (hash(xi, zi) * (1 - u) + hash(xi + 1, zi) * u) * (1 - v) + (hash(xi, zi + 1) * (1 - u) + hash(xi + 1, zi + 1) * u) * v; };
  // worked out once a floor (it was every tick: 8 sines a cell, a phone's stutter)
  smoke.noise = new Float32Array(w * h); smoke.b = new Float32Array(w * h); smoke.walls = [];
  for (let j = 0; j < h; j++) for (let i = 0; i < w; i++) {
    const x = (i0 + i) * CELL, z = (j0 + j) * CELL;
    smoke.noise[j * w + i] = 0.3 + 0.5 * vn(x / 2.4, z / 2.4) + 0.2 * vn(x / 0.9, z / 0.9 + 7);
    if (i && j && i < w - 1 && j < h - 1 && !g.free[(j0 + j) * g.nx + i0 + i]) smoke.walls.push(j * w + i);
  }
  smoke.full = false;
  smoke.tex = new THREE.CanvasTexture(smoke.cv); smoke.tex.colorSpace = THREE.SRGBColorSpace;
  const x = g.x0 + (i0 + w / 2) * CELL, z = g.z0 + (j0 + h / 2) * CELL;
  // light grey billows read as smoke over the dark floors (a dark layer only looked like dusk)
  for (const [y, o, c] of PHONE ? [[1.6, 0.8, 0xa9a9b3]] : [[1.5, 0.72, 0x8d8d99], [2.3, 0.62, 0xc9c9d2]]) {
    const geo = new THREE.PlaneGeometry(w * CELL, h * CELL); geo.rotateX(-Math.PI / 2);
    const m = new THREE.Mesh(geo, new THREE.MeshBasicMaterial({map: smoke.tex, color: c, transparent: true, opacity: o, depthWrite: false, side: THREE.DoubleSide}));
    m.position.set(x - cx, l * LEVEL + y, z - cz); m.userData.l = l; m.visible = false; m.renderOrder = 2; drillG.add(m); smoke.planes.push(m);
  }
}
function smokeTick(g, T) {
  const S = G.smoke, B = smoke.box;
  if (!S || !B || !smoke.a || !smoke.planes.length) { smoke.planes.forEach(p => { p.visible = false; }); return; }
  const front = S.v * (T - S.delay);
  if (front <= 0) { smoke.planes.forEach(p => { p.visible = false; }); smoke.a.fill(0); return; }
  if (smoke.full) return false;                    // every cell already thick: nothing to redraw
  const {i0, j0, w, h} = B, a = smoke.a, d = smoke.img.data;
  let full = true;
  for (let j = 0; j < h; j++) for (let i = 0; i < w; i++) {
    const ds = S.dist[(j0 + j) * g.nx + i0 + i];
    const v = ds < Infinity ? Math.max(0, Math.min(1, (front - ds) / 1.6)) : 0;
    if (ds < Infinity && v < 1) full = false;
    a[j * w + i] = v;
  }
  // the walls' own cells take their neighbours' smoke (twice), so the layer has no seams
  const b = smoke.b;
  for (let pass = 0; pass < 2; pass++) {
    b.set(a);
    for (const k of smoke.walls) if (!b[k]) a[k] = Math.max(b[k - 1], b[k + 1], b[k - w], b[k + w]) * 0.92;
  }
  const n = smoke.noise;
  for (let k = 0; k < w * h; k++) { const o = k * 4; d[o] = d[o + 1] = d[o + 2] = 255; d[o + 3] = Math.round(Math.min(1, a[k] * n[k] * 1.25) * 255); }
  smoke.ctx.putImageData(smoke.img, 0, 0); smoke.tex.needsUpdate = true;
  smoke.planes.forEach(p => { p.visible = true; });
  smoke.full = full;
  return true;
}
function smokeAt(g, x, z) {
  const B = smoke.box; if (!B || !smoke.a) return 0;
  const i = Math.floor((x - g.x0) / CELL) - B.i0, j = Math.floor((z - g.z0) / CELL) - B.j0;
  return i < 0 || j < 0 || i >= B.w || j >= B.h ? 0 : smoke.a[j * B.w + i];
}
// the smoke of floor l: from the fire on its floor; up the stairwell to the floors above, later
function smokeField(g, l) {
  const f = G.fire; if (!f) return null;
  const mask = buildingMask(g);
  if (l === f.l) { const c = freeNear(g, f.x, f.z, 3); return c < 0 ? null : {dist: field(g, [[c, 0]], mask), v: 0.3, delay: 4}; }
  if (l > f.l) {
    const src = [];
    for (const s of DATA.stairs) if (!s.walk && s.at[String(l)] && Object.keys(s.at).some(k => +k < l)) rectCells(g, s.at[String(l)], 0, src);
    return src.length ? {dist: field(g, src, mask), v: 0.2, delay: 22 + 12 * (l - f.l - 1)} : null;
  }
  return null;
}
// the way shown by 💡: glowing dots for a few seconds
const hintG = new THREE.Group(); drillG.add(hintG);
const dotGeo = new THREE.CircleGeometry(0.16, 14); dotGeo.rotateX(-Math.PI / 2);
// (not additive: on the light smoke an additive dot turns white)
const dotMat = new THREE.MeshBasicMaterial({color: 0x22d3ee, transparent: true, opacity: 0.95, depthTest: false, depthWrite: false, toneMapped: false, side: THREE.DoubleSide});
function showPath(pts, l) {
  hintG.clear();
  let acc = 0;
  for (let i = 1; i < pts.length && acc < 60; i++) {
    const [x, z] = pts[i], [px, pz] = pts[i - 1]; acc += Math.hypot(x - px, z - pz);
    if (i % 3) continue;
    const m = new THREE.Mesh(dotGeo, dotMat); m.position.set(x - cx, l * LEVEL + 0.06, z - cz); m.renderOrder = 9; hintG.add(m);
  }
  hintG.userData.l = l; hintG.visible = true; G.hintUntil = performance.now() + 7000;
}

// ---------------------------------------------------------------- on screen
const css = document.createElement('style');
css.textContent = `
.fd{position:absolute;z-index:6;display:none;user-select:none;-webkit-user-select:none;font-family:system-ui,-apple-system,"Segoe UI",sans-serif}
html.walk #fdGo{display:block}
html.drill #fdGo{display:none}
html.drill .fd.on{display:block}
html.drill #fdBtns.on{display:flex}
html.drill .bar,html.drill .wk-hud,html.drill .wk-tip,html.drill .wk-at{display:none!important}
#fdGo{left:14px;top:60px;background:#dc2626;color:#fff;border:0;border-radius:12px;padding:10px 14px;font:800 14px/1 system-ui,sans-serif;
box-shadow:0 0 14px rgba(220,38,38,.65);cursor:pointer}
html.touch #fdGo{left:10px;top:206px;padding:9px 11px;font-size:13px}
#fdTag{left:50%;top:8px;transform:translateX(-50%);padding:3px;border-radius:10px;
background:repeating-linear-gradient(135deg,#fbbf24 0 12px,#111 12px 24px);max-width:calc(100% - 20px)}
#fdTag>div{background:#111;color:#fde68a;font:800 12px/1.25 system-ui,sans-serif;padding:6px 10px;border-radius:7px;display:flex;gap:8px;align-items:center}
#fdTag button{background:#27272a;color:#fff;border:1px solid #52525b;border-radius:7px;padding:4px 8px;font:700 12px system-ui;cursor:pointer;white-space:nowrap}
#fdHud{right:12px;top:100px;width:230px;background:rgba(15,15,18,.82);border:1px solid #ef4444;border-radius:12px;padding:10px 12px;color:#fff;
box-shadow:0 0 16px rgba(239,68,68,.35)}
#fdHud .t{font:900 30px/1 "Arial Black",Impact,system-ui,sans-serif;letter-spacing:.02em}
#fdHud .t small{font:700 11px system-ui;color:#a1a1aa;letter-spacing:0;margin-left:6px}
#fdHud .hp{height:10px;background:#3f3f46;border-radius:6px;overflow:hidden;margin:8px 0 7px}
#fdHud .hp i{display:block;height:100%;width:100%;background:#22c55e;transition:width .2s}
#fdHud .obj{font:700 13px/1.35 system-ui,sans-serif;color:#fde68a}
#fdHud .fire{font:600 11.5px/1.35 system-ui,sans-serif;color:#fca5a5;margin-top:5px}
#fdBtns{left:50%;bottom:22px;transform:translateX(-50%);gap:10px}
#fdBtns button,#fdStair button{height:56px;min-width:70px;border-radius:14px;border:1px solid rgba(255,255,255,.35);background:rgba(15,15,18,.85);
color:#fff;font:800 13px/1.1 system-ui,sans-serif;cursor:pointer;touch-action:manipulation;padding:0 12px}
#fdBtns button.on{background:#f59e0b;color:#111;border-color:#fbbf24}
#fdStair{left:50%;bottom:92px;transform:translateX(-50%)}
#fdExt{left:50%;bottom:162px;transform:translateX(-50%)}
#fdExt button{height:52px;padding:0 16px;border-radius:14px;border:1px solid #fca5a5;background:#b91c1c;color:#fff;font:800 15px system-ui,sans-serif;box-shadow:0 0 16px rgba(239,68,68,.6);cursor:pointer;touch-action:none}
html.touch #fdExt{left:auto;right:78px;transform:none;bottom:160px}
#fdStair button{background:#15803d;border-color:#4ade80;font-size:15px;box-shadow:0 0 16px rgba(34,197,94,.6)}
html.touch #fdBtns{left:auto;right:78px;transform:none}
html.touch #fdStair{left:auto;right:78px;transform:none;bottom:90px}
html.touch #fdHud{width:170px;right:8px;top:96px;padding:8px 9px}
html.touch #fdTag{left:8px;top:6px;transform:none;max-width:calc(100% - 16px)}
html.touch #fdTag>div{font-size:11px;padding:5px 8px;white-space:nowrap}
html.touch #fdTag .more,html.touch #fdBtns .k{display:none}
html.touch #fdHud .t{font-size:24px}
#fdFlash{inset:0;z-index:4;pointer-events:none;display:none;background:rgba(220,38,38,.0)}
#fdFlash.go{display:block;animation:fdf .65s ease-in-out 4}
@keyframes fdf{0%,100%{background:rgba(220,38,38,0)}50%{background:rgba(220,38,38,.42)}}
#fdCard{inset:0;z-index:8;background:rgba(8,8,12,.72);align-items:center;justify-content:center}
html #fdCard.on{display:flex}
#fdCard .in{background:#17171f;color:#f4f4f5;border:1px solid #3f3f46;border-radius:16px;max-width:560px;width:calc(100% - 28px);
max-height:calc(100% - 28px);overflow:auto;padding:18px 18px 16px;box-shadow:0 10px 40px rgba(0,0,0,.5)}
#fdCard h2{margin:0 0 8px;font:900 24px/1.15 "Arial Black",Impact,system-ui,sans-serif}
#fdCard .sim{background:repeating-linear-gradient(135deg,#fbbf24 0 10px,#111 10px 20px);padding:3px;border-radius:8px;margin:0 0 10px}
#fdCard .sim div{background:#111;color:#fde68a;font:800 12px/1.3 system-ui;padding:6px 9px;border-radius:6px}
#fdCard p,#fdCard li{font-size:13.5px;line-height:1.5;color:#d4d4d8}
#fdCard ol{padding-left:20px;margin:6px 0 10px}
#fdCard .note{font-size:12px;color:#a1a1aa}
#fdCard .row{display:flex;flex-wrap:wrap;gap:8px;margin-top:12px}
#fdCard .row button{border:0;border-radius:10px;padding:10px 14px;font:800 13.5px/1 system-ui;cursor:pointer;background:#3f3f46;color:#fff}
#fdCard .row button.go{background:#dc2626}
#fdCard .row button.ok{background:#15803d}
#fdCard .medal{font:900 30px/1.1 "Arial Black",Impact,system-ui,sans-serif;margin:6px 0}
#fdCard table{width:100%;border-collapse:collapse;font-size:13px;margin:6px 0}
#fdCard td{padding:4px 2px;border-bottom:1px solid #27272a}
#fdCard td:last-child{text-align:right;font-weight:800}
#fdCard .maps{display:flex;flex-wrap:wrap;gap:8px;margin:8px 0}
#fdCard .maps figure{margin:0;flex:1 1 220px}
#fdCard .maps canvas{width:100%;border-radius:10px;background:#0c0c12;border:1px solid #27272a}
#fdCard figcaption{font-size:11.5px;color:#a1a1aa;margin-top:2px}
#fdCard input{background:#0c0c12;color:#fff;border:1px solid #52525b;border-radius:8px;padding:9px 10px;font:600 14px system-ui;width:100%;box-sizing:border-box}
#fdCard img{width:100%;border-radius:8px;margin-top:10px}
#fdCard a{color:#7df9ff}
`;
document.head.appendChild(css);
const ui = document.createElement('div');
ui.innerHTML = '<button type="button" class="fd" id="fdGo">🔥 Fire drill</button>' +
  // (a phone shows the label's first part, one line: the rest is on the brief and the card)
  '<div class="fd" id="fdTag"><div><span>⚠ ' + esc(DATA.label || 'Drill / Training Simulation').replace(' -- ', '<i class="more"> -- ') + (/ -- /.test(DATA.label || '') ? '</i>' : '') + '</span>' +
  '<button type="button" id="fdMute">🔊</button><button type="button" id="fdStop">■ Stop</button></div></div>' +
  '<div class="fd" id="fdHud"><div class="t" id="fdTime">0:00<small>time</small></div><div class="hp"><i id="fdHp"></i></div>' +
  '<div class="obj" id="fdObj"></div><div class="fire" id="fdFire"></div></div>' +
  '<div class="fd" id="fdStair"><button type="button" id="fdStairBtn"></button></div>' +
  '<div class="fd" id="fdExt"><button type="button" id="fdExtBtn"></button></div>' +
  '<div class="fd" id="fdBtns"><button type="button" id="fdCrouch">⬇ Jhuko<small class="k"><br>C</small></button><button type="button" id="fdHint">💡 Raasta<br><small><span class="k">H · </span>−150</small></button></div>' +
  '<div class="fd" id="fdFlash"></div><div class="fd" id="fdCard"><div class="in" id="fdIn"></div></div>';
const wrap = W.wrap;
while (ui.firstChild) wrap.appendChild(ui.firstChild);
const $ = id => document.getElementById(id);
const on = (id, v) => $(id).classList.toggle('on', !!v);

// ---------------------------------------------------------------- the game
const G = {phase: 'off'};
let AC = null, siren = null, muted = false;
function sirenOn(v, loud) {
  try {
    if (v && !muted) {
      if (!AC) AC = new (window.AudioContext || window.webkitAudioContext)();
      if (AC.state === 'suspended') AC.resume();
      if (!siren) {
        const o = AC.createOscillator(), g = AC.createGain(), lfo = AC.createOscillator(), lg = AC.createGain();
        o.type = 'sawtooth'; o.frequency.value = 820; lfo.frequency.value = 1.7; lg.gain.value = 300;
        lfo.connect(lg); lg.connect(o.frequency); o.connect(g); g.connect(AC.destination); o.start(); lfo.start(); siren = {o, lfo, g};
      }
      siren.g.gain.value = loud ? 0.05 : 0.018;
    } else if (siren) { siren.o.stop(); siren.lfo.stop(); siren = null; }
  } catch (e) { siren = null; }
}
function setCrouch(v) {
  G.crouch = !!v && G.phase === 'run'; W.fig.scale.y = G.crouch ? 0.7 : 1; on('fdCrouch', G.crouch); W.invalidate(200);
}
function onStair() {
  for (const s of DATA.stairs) { const r = s.at[String(st.l)]; if (!s.walk && r && inR(st.p[0], st.p[1], r)) return s; }
  return null;
}
function stairGo(dir) {
  if (G.phase !== 'run' || st.busy) return;
  const s = onStair(), l = st.l;
  if (!s) { W.popup('Floor sirf stairs se', 'Hara EXIT board wali stairs dhoondo'); return; }
  if (Math.abs(l + dir) > Math.abs(l) || l === 0) { G.wrong++; W.popup(l === 0 ? 'Bahar niklo!' : 'Aag me upar nahi!', l === 0 ? 'Ground floor se building ke bahar' : 'Neeche, ground floor ki taraf'); return; }
  const to = nextAt(s, l, dir), r = to == null ? null : s.at[String(to)];
  if (!r) { W.popup('Ye stairs yahin tak', s.name); return; }
  // off the stair at its foot (the treads are drawn on the ground floor)
  W.go(to, (s.arrive || {})[String(to)] || mid(r), st.yaw, dir < 0 ? 'neeche ja rahe hain…' : 'upar ja rahe hain…');
}
function hint() {
  if (G.phase !== 'run' || !G.grid || !G.route) return;
  const c = freeNear(G.grid, st.p[0], st.p[1], 2);
  if (c < 0 || !isFinite(G.route[c])) { W.popup('Raasta nahi mila', 'Naqsha andaze se hai: khud dhoondo'); return; }
  G.hints++; showPath(pathFrom(G.grid, G.route, c), st.l); W.popup('💡 Raasta', 'Neele nishaan · −150 points'); W.invalidate(300);
}
function insideNow() { return st.l !== 0 || inR(st.p[0], st.p[1], BUILDING, -0.1) || inR(st.p[0], st.p[1], ANNEX); }
function objective() {
  if (st.l === 1 && inR(st.p[0], st.p[1], ANNEX, -0.3)) return 'Steel stair se garden me utro';
  if (st.l > 0) return 'Neeche jao: hara EXIT ▼ board, stairs';
  if (st.l < 0) return 'Upar jao: hara EXIT ▲ board, stairs';
  if (insideNow()) return 'Building se bahar niklo (EXIT)';
  return 'Assembly Point par jao (hara gol)';
}
// floors' grids, the way out and the smoke, made again whenever the walk's walls change (a floor change)
function floorChanged() {
  G.segs = st.segs;
  const l = st.l;
  G.grid = makeGrid(l, st.segs);
  G.route = field(G.grid, targets(G.grid, l));
  G.smoke = G.phase === 'run' || G.phase === 'done' ? smokeField(G.grid, l) : null;
  smokeLayers(G.grid, l);
  levelVis(l);
  if (G.phase === 'run' && G.lastL != null && l !== G.lastL) {
    G.flights += Math.abs(l - G.lastL);
    const c = freeNear(G.grid, st.p[0], st.p[1], 2);
    if (c >= 0 && isFinite(G.route[c])) G.idealM += G.route[c];
  }
  G.lastL = l;
}
// the blocked way out's barrier among the ground floor's walls (true when just put there)
function withBarrier() {
  if (st.l !== 0 || !st.segs || st.segs.drillBar || !G.barSegs) return false;
  for (const b of G.barSegs) st.segs.push(b);
  st.segs.drillBar = 1; return true;
}
function levelVis(l) { drillG.traverse(o => { if (o.userData.l != null) o.visible = o.userData.l === l && (o !== hintG || performance.now() < (G.hintUntil || 0)); }); smoke.planes.forEach(p => { p.visible = false; }); }
let hudT = 0, smokeT = 0, warnT = 0;
function frame(now) {
  if (G.phase === 'off' || st.busy) return;
  if (withBarrier()) G.segs = null;
  if (st.segs !== G.segs) floorChanged();
  const dt = Math.min(0.1, (now - (G.last || now)) / 1000); G.last = now;
  if (G.phase !== 'run') { fireFrame(now, G.t || 0); return; }
  G.t = (now - G.t0) / 1000;
  if (G.t > 3 && !G.calm) { G.calm = true; if (siren) sirenOn(true, false); }
  // the way walked
  const tr = G.trail[st.l] || (G.trail[st.l] = [[]]), seg = tr[tr.length - 1], last = seg[seg.length - 1];
  if (!last || Math.hypot(st.p[0] - last[0], st.p[1] - last[1]) > 0.4) seg.push([st.p[0], st.p[1]]);
  if (now > smokeT) { smokeT = now + (PHONE ? 600 : 400); if (smokeTick(G.grid, G.t)) W.invalidate(1); }
  // smoke and heat
  const dens = smokeAt(G.grid, st.p[0], st.p[1]);
  if (dens > 0.12) {
    G.smokeT += dt; if (G.crouch) G.crouchT += dt;
    G.hp -= (G.crouch ? 1.3 : 6.5) * dens * dt;
    if (!G.crouch && now > warnT) { warnT = now + 6000; W.popup('Dhuan! Jhuko', 'C dabao ya ⬇ Jhuko · saaf hawa neeche hoti hai'); }
  }
  const f = G.fire;
  if (f && f.l === st.l && Math.hypot(st.p[0] - f.x, st.p[1] - f.z) < 2.4 * Math.min(1.7, 0.75 + G.t / 70) * (f.k == null ? 1 : f.k)) {
    G.hp -= 18 * dt;
    if (now > warnT) { warnT = now + 4000; W.popup('Bohat garam!', 'Aag se door raho'); }
  }
  if (G.hp <= 0) { G.hp = 0; finish('dead'); return; }
  // out of the building, then the assembly point
  const inside = insideNow();
  if (G.wasIn && !inside && G.outT == null) { G.outT = G.t; sirenOn(false); W.popup('Building se bahar!', 'Ab Assembly Point par jao'); }
  G.wasIn = inside;
  if (st.l === 0 && inR(st.p[0], st.p[1], DATA.assembly.rect)) { finish('done'); return; }
  // a stair underfoot: its button
  const s = onStair(), sb = $('fdStairBtn');
  if (s && st.l !== 0) { sb.textContent = st.l > 0 ? '🪜 ▼ Neeche jao' + (coarse() ? '' : '  (Q)') : '🪜 ▲ Upar jao' + (coarse() ? '' : '  (E)'); sb.dataset.dir = st.l > 0 ? '-1' : '1'; on('fdStair', true); }
  else on('fdStair', false);
  if (hintG.visible && now > (G.hintUntil || 0)) { hintG.visible = false; W.invalidate(1); }
  crewFrame(now, dt);
  extFrame(now, dt);
  fireFrame(now, G.t);
  if (now > hudT) { hudT = now + 120; hud(); }   // the HUD is the page's, not the 3D's: no redraw
}
// the 3D is redrawn for the fire only when it is on this floor, and not every frame
// (the walk redraws by itself while moving; it was redrawn non-stop, standing still too)
let fireT = 0;
function fireFrame(now, t) {
  const f = G.fire;
  if (!f || f.l !== st.l || now < fireT) return;
  fireT = now + (PHONE ? 83 : 33);
  animFire(f, now, t); W.invalidate(1);
}
const mmss = s => Math.floor(s / 60) + ':' + String(Math.floor(s % 60)).padStart(2, '0');
function hud() {
  $('fdTime').innerHTML = mmss(G.t) + '<small>time</small>';
  const hp = Math.max(0, G.hp), bar = $('fdHp');
  bar.style.width = hp + '%'; bar.style.background = hp > 60 ? '#22c55e' : hp > 30 ? '#f59e0b' : '#ef4444';
  $('fdObj').textContent = objective();
  // (the blocked way out is not told: it is found, by its red sign, as in a real fire)
  $('fdFire').textContent = G.fire ? '🔥 Aag: ' + short(G.fire.name) + ' (' + floorTitle(G.fire.l) + ')' : '';
}
// ---------------------------------------------------------------- start and end
function pickRoom(rs, weight) {
  const tot = rs.reduce((s, r) => s + weight(r), 0);
  let k = Math.random() * tot;
  for (const r of rs) { k -= weight(r); if (k <= 0) return r; }
  return rs[rs.length - 1];
}
function placeFire() {
  const l = st.l, [px, pz] = st.p;
  const here = D.rooms.find(r => (r.level || 0) === l && inR(px, pz, rr(r)));
  let rs = D.rooms.filter(r => (r.level || 0) === l && roomOK(r) && r !== here && inR(...mid(rr(r)), BUILDING));
  for (const m of [7, 4, 0]) { const near = rs.filter(r => Math.hypot(r.x + r.w / 2 - px, r.z + r.d / 2 - pz) >= m); if (near.length) { rs = near; break; } }
  if (!rs.length) return null;
  const r = pickRoom(rs, r => (DATA.fire_weight || {})[r.kind] || 1);
  const c = freeNear(G.grid, r.x + r.w / 2, r.z + r.d / 2, 2.5), [x, z] = c >= 0 ? centre(G.grid, c) : mid(rr(r));
  return Object.assign(makeFire(l, x, z), {name: r.name});
}
function chooseBlocked() {
  const can = DATA.exits.filter(e => e.can_block);
  return can.length && DATA.exits.length >= 3 ? can[Math.floor(Math.random() * can.length)] : null;
}
function begin() {
  closeCard();
  Object.assign(G, {phase: 'run', t0: performance.now(), t: 0, hp: 100, crouch: false, hints: 0, wrong: 0, smokeT: 0, crouchT: 0,
    flights: 0, idealM: 0, trail: {}, outT: null, wasIn: true, calm: false, last: 0, lastL: null, segs: null, hintUntil: 0, ext: null, fireOut: false});
  if (held) { W.fig.remove(held); held = null; } extKey = false; spray.visible = false;
  G.blocked = chooseBlocked(); G.barSegs = G.blocked ? barrierSegs(G.blocked.rect) : null;
  drawMarks();
  st.segs = W.floorSegs(st.l);                      // fresh walls (no barrier of an old drill)
  withBarrier();
  // the genset gate and the emergency doors open before the way out is worked out (15 Dec: the grid was
  // made with the west alley's blue door shut, so no way ever went through it)
  if (W.openGate) W.openGate(true);
  floorChanged();
  if (G.fire) { drillG.remove(G.fire.g); }
  G.fire = placeFire();
  spawnRunners();
  G.smoke = smokeField(G.grid, st.l); levelVis(st.l);
  const c = freeNear(G.grid, st.p[0], st.p[1], 2);
  G.idealM = c >= 0 && isFinite(G.route[c]) ? G.route[c] : 0;
  G.start = {l: st.l, p: st.p.slice(), name: (D.rooms.find(r => (r.level || 0) === st.l && inR(st.p[0], st.p[1], rr(r))) || {}).name};
  G.wasIn = insideNow();
  document.documentElement.classList.add('drill'); drillG.visible = true; if (W.beacons) W.beacons.visible = false;
  ['fdTag', 'fdHud', 'fdBtns'].forEach(id => on(id, true));
  hookButtons(true); setCrouch(false); hud();
  sirenOn(true, true);
  const fl = $('fdFlash'); fl.classList.remove('go'); void fl.offsetWidth; fl.classList.add('go');
  W.popup('🔥 FIRE ALARM!', G.fire ? 'Aag: ' + short(G.fire.name) + ' · foran niklo, lift nahi' : 'Foran niklo, lift nahi', true);
  W.invalidate(800);
}
function start(where, n) {
  if (!st.on || st.busy) {                          // the walk first, and its floor ready
    if (!st.on && !n) st.toggle();
    if ((n || 0) < 40) setTimeout(() => start(where, (n || 0) + 1), 400);
    return;
  }
  if (where !== 'random' && !LV.includes(st.l)) { W.popup(floorTitle(st.l) + ' abhi nahi', 'Is floor ka raasta 3D me abhi juda nahi · 🎲 Random lein'); return; }
  if (where === 'random') {
    const rs = D.rooms.filter(r => LV.includes(r.level || 0) && roomOK(r) && inR(...mid(rr(r)), BUILDING));
    const r = rs[Math.floor(Math.random() * rs.length)];
    closeCard();
    W.go(r.level || 0, mid(rr(r)), st.yaw, 'drill: ' + short(r.name), () => {
      // a room the 3D's walls leave no way out of: the nearest one with a way
      const g = makeGrid(st.l, st.segs), route = field(g, targets(g, st.l)), c = freeNear(g, st.p[0], st.p[1], 2);
      if (c < 0 || !isFinite(route[c])) {
        const ok = D.rooms.filter(o => (o.level || 0) === st.l && roomOK(o)).map(o => [o, freeNear(g, o.x + o.w / 2, o.z + o.d / 2, 2)]).filter(([, k]) => k >= 0 && isFinite(route[k]));
        if (ok.length) st.tryMove(...centre(g, ok[Math.floor(Math.random() * ok.length)][1]), 0, 0, 0);
      }
      begin();
    });
    return;
  }
  begin();
}
function points() {
  const ideal = G.idealM / WALK + G.flights * FLIGHT, over = Math.max(0, G.t - ideal * 1.2);
  const crouchOk = G.smokeT > 2 && G.crouchT / G.smokeT >= 0.7;
  const rows = [['Shuru', 1000], ['Waqt (andazan ' + mmss(ideal) + ' ka raasta)', -Math.round(over * 4)], ['Sehat ' + Math.round(G.hp) + '%', -Math.round((100 - G.hp) * 3)],
    ['Hints ' + G.hints, -150 * G.hints], ['Upar jaane ki koshish ' + G.wrong, -50 * G.wrong]].filter((r, i) => !i || r[1]);
  if (crouchOk) rows.push(['Dhuan me jhuk kar chale', 100]);
  if (G.fireOut) rows.push(['Extinguisher sahi chalaya (PASS)', 150]);
  const tot = Math.max(0, rows.reduce((s, r) => s + r[1], 0));
  const medal = tot >= 850 ? ['🥇 Gold', '#fbbf24'] : tot >= 650 ? ['🥈 Silver', '#d4d4d8'] : tot >= 400 ? ['🥉 Bronze', '#d97706'] : ['🔁 Phir practice', '#a1a1aa'];
  return {rows, tot, medal, ideal};
}
const LESSONS = ['Alarm suno, kaam chhoro, foran niklo. Saaman ke liye wapas mat jao.', 'Lift kabhi nahi, sirf stairs.',
  'Dhuan me jhuk kar chalo: saaf hawa neeche hoti hai.', 'Darwaza kholne se pehle haath ki pusht se chhoo kar dekho; garam ho to doosra raasta.',
  'Hara EXIT board dekho. Raasta band ho to doosra lo.',
  'Aag chhoti ho to hi extinguisher: PASS -- Pin nikaalo, jad par Aim, Squeeze, Sweep; 2-4 m se. Bari aag: bas niklo.', 'Bahar Assembly Point par jao aur warden ko batao ke aap bahar hain.'];
function finish(kind) {
  G.phase = kind === 'done' ? 'done' : 'dead'; sirenOn(false); setCrouch(false); hookButtons(false);
  ['fdHud', 'fdBtns', 'fdStair'].forEach(id => on(id, false));
  let h;
  if (kind === 'done') {
    const P = points();
    h = '<h2>✅ Assembly Point pohanch gaye</h2>' + simTag() +
      '<div class="medal" style="color:' + P.medal[1] + '">' + P.medal[0] + ' · ' + P.tot + ' points</div>' +
      '<p>Waqt <b>' + mmss(G.t) + '</b>' + (G.outT != null ? ' (building se bahar ' + mmss(G.outT) + ' par)' : '') + ' · sehat <b>' + Math.round(G.hp) + '%</b> · ' +
      (G.smokeT > 1 ? 'dhuan me ' + Math.round(G.smokeT) + ' s, jhuk kar ' + Math.round(G.crouchT) + ' s' : 'dhuan se bache') + '</p>' +
      '<table>' + P.rows.map(r => '<tr><td>' + esc(r[0]) + '</td><td>' + (r[1] > 0 && r[0] !== 'Shuru' ? '+' : '') + r[1] + '</td></tr>').join('') + '<tr><td><b>Kul</b></td><td>' + P.tot + '</td></tr></table>' +
      '<div class="maps" id="fdMaps"></div>' + lessons() +
      '<div class="row"><button class="ok" id="fdCert">🎓 Certificate</button><button class="go" id="fdAgain">↻ Phir khelo</button><button id="fdClose">Band karo</button></div><div id="fdCertBox"></div>';
  } else {
    h = '<h2>😵 Dhuan ne gher liya</h2>' + simTag() +
      '<p>Asal me dhuan aag se zyada jaanen leta hai. Dhuan me <b>jhuk kar</b> chalo (C / ⬇), aur jo raasta dhuan se bhara ho us ke bajaye doosra lo.</p>' +
      '<div class="maps" id="fdMaps"></div>' + lessons() +
      '<div class="row"><button class="go" id="fdAgain">↻ Phir khelo</button><button id="fdClose">Band karo</button></div>';
  }
  card(h);
  drawMaps();
  $('fdAgain').onclick = () => { endDrill(true); card(briefHtml()); wireBrief(); };
  $('fdClose').onclick = () => endDrill();
  if ($('fdCert')) $('fdCert').onclick = certForm;
}
function simTag() { return '<div class="sim"><div>⚠ ' + esc(DATA.label || 'Drill / Training Simulation') + '</div></div>'; }
function lessons() { return '<p style="margin:8px 0 2px"><b>Yaad rakhein</b></p><ol>' + LESSONS.map(t => '<li>' + esc(t) + '</li>').join('') + '</ol>'; }
function endDrill(keepCard) {
  G.phase = 'off'; sirenOn(false); setCrouch(false); hookButtons(false); if (W.openGate) W.openGate(false);
  ['fdTag', 'fdHud', 'fdBtns', 'fdStair', 'fdExt'].forEach(id => on(id, false));
  if (held) { W.fig.remove(held); held = null; } extKey = false; spray.visible = false; crew.clear();
  document.documentElement.classList.remove('drill');
  if (G.fire) { drillG.remove(G.fire.g); G.fire = null; }
  hintG.clear(); marks.clear(); drillG.visible = false; G.barSegs = null; G.smoke = null;
  for (const p of smoke.planes) p.visible = false;
  if (W.beacons) W.beacons.visible = true;
  if (st.on) { st.segs = W.floorSegs(st.l); }
  G.segs = null;
  if (!keepCard) closeCard();
  W.invalidate(400);
}
// the walk's ▲ ▼ go only by the stairs while a drill runs
let saved = null;
function hookButtons(v) {
  const up = $('wkUp'), dn = $('wkDn');
  if (!up || !dn) return;
  if (v && !saved) { saved = {up: up.onclick, dn: dn.onclick}; up.onclick = () => stairGo(1); dn.onclick = () => stairGo(-1); }
  else if (!v && saved) { up.onclick = saved.up; dn.onclick = saved.dn; saved = null; }
}
window.addEventListener('keydown', e => {
  if (G.phase !== 'run') return;
  if (e.target && e.target.closest && e.target.closest('input,select,textarea')) return;
  const c = e.code, stop = () => { e.stopImmediatePropagation(); e.preventDefault(); };
  if (c === 'KeyE' || c === 'PageUp' || c === 'KeyQ' || c === 'PageDown') { stop(); if (!e.repeat) stairGo(c === 'KeyE' || c === 'PageUp' ? 1 : -1); }
  else if (c === 'KeyC') { stop(); if (!e.repeat) setCrouch(!G.crouch); }
  else if (c === 'KeyH') { stop(); if (!e.repeat) hint(); }
  else if (c === 'KeyF') { stop(); if (G.ext && G.ext.pulled && fireNear()) extKey = true; else if (!e.repeat) extAction(); }
  else if (e.key === 'Escape') { stop(); endDrill(); }
}, true);
window.addEventListener('keyup', e => { if (e.code === 'KeyF') extKey = false; }, true);
// the walk's own step and exit, wrapped: crouching walks slower (its clock runs slower), and leaving the walk ends a drill
const step0 = st.step;
st.step = now => {
  if (G.phase === 'run' && G.crouch && st.last) st.last = now - (now - st.last) * CROUCH_K;
  step0(now);
  try { frame(now); } catch (e) { console.warn('drill', e); }
};
const exit0 = st.exit;
st.exit = noShow => { if (G.phase !== 'off') endDrill(); exit0(noShow); };
// ---------------------------------------------------------------- cards
function card(h) { $('fdIn').innerHTML = h; on('fdCard', true); }
function closeCard() { on('fdCard', false); }
function briefHtml() {
  const r = D.rooms.find(o => (o.level || 0) === st.l && inR(st.p[0], st.p[1], rr(o)));
  return '<h2>🔥 Fire Drill · 140-H</h2>' + simTag() +
    '<p>Alarm bajega aur aap ke floor par kahin aag lagegi; dhuan darwazon se phailega. Building se nikal kar <b>Assembly Point</b> tak pohanchna hai. Ek raasta band hoga.</p>' +
    '<ol>' + LESSONS.slice(0, 5).map(t => '<li>' + esc(t) + '</li>').join('') + '</ol>' +
    '<p class="note">' + (coarse() ? 'Stick: chalo · ⬇ Jhuko · stairs par 🪜 button · 💡 raasta (points kam)' :
      '<b>W A S D</b>: chalo · <b>Shift</b>: daudo · <b>C</b>: jhuko · stairs par <b>Q</b> neeche / <b>E</b> upar · <b>H</b>: raasta (−150) · <b>Esc</b>: band') + '</p>' +
    '<p class="note">Naqsha andaze se hai: stairs, exits aur assembly point fire-exit plan aane par theek honge. Lift abhi drill me nahi.</p>' +
    '<div class="row"><button class="go" id="fdHere">▶ Yahin se' + (r ? ' (' + esc(short(r.name)) + ')' : '') + '</button>' +
    '<button class="go" id="fdRand">🎲 Random jagah se</button><button id="fdBack">Wapas</button></div>';
}
const coarse = () => document.documentElement.classList.contains('touch');
function wireBrief() {
  $('fdHere').onclick = () => start('here');
  $('fdRand').onclick = () => start('random');
  $('fdBack').onclick = closeCard;
}
$('fdGo').onclick = () => { if (G.phase !== 'off') return; card(briefHtml()); wireBrief(); };
$('fdStop').onclick = () => endDrill();
$('fdMute').onclick = () => { muted = !muted; $('fdMute').textContent = muted ? '🔇' : '🔊'; if (muted) sirenOn(false); else if (G.phase === 'run' && G.outT == null) sirenOn(true, false); };
$('fdCrouch').onclick = () => setCrouch(!G.crouch);
$('fdHint').onclick = hint;
$('fdStairBtn').onclick = () => stairGo(+$('fdStairBtn').dataset.dir || -1);
{ const eb = $('fdExtBtn'), down = e => { e.preventDefault(); if (G.ext && G.ext.pulled && fireNear()) extKey = true; else extAction(); }, up = () => { extKey = false; };
  eb.addEventListener('pointerdown', down); eb.addEventListener('pointerup', up); eb.addEventListener('pointerleave', up); eb.addEventListener('pointercancel', up); }
// the way walked, floor by floor (the street at the bottom, as you walk in)
function drawMaps() {
  const box = $('fdMaps'); if (!box) return;
  const levels = Object.keys(G.trail).map(Number).sort((a, b) => b - a);
  for (const l of levels) {
    const pts = G.trail[l].flat();
    let b = [BUILDING[0], BUILDING[1], BUILDING[0] + BUILDING[2], BUILDING[1] + BUILDING[3]];
    const add = (x, z) => { b = [Math.min(b[0], x), Math.min(b[1], z), Math.max(b[2], x), Math.max(b[3], z)]; };
    pts.forEach(p => add(p[0], p[1]));
    if (l === 0) { const a = DATA.assembly.rect; add(a[0], a[1]); add(a[0] + a[2], a[1] + a[3]); }
    b = [b[0] - 2, b[1] - 2, b[2] + 2, b[3] + 2];
    const fig = document.createElement('figure'), cv = document.createElement('canvas'), Wd = 440, k = Wd / (b[2] - b[0]), Hd = Math.round((b[3] - b[1]) * k);
    cv.width = Wd; cv.height = Hd; fig.appendChild(cv);
    const cap = document.createElement('figcaption'); cap.textContent = floorTitle(l); fig.appendChild(cap); box.appendChild(fig);
    const x = cv.getContext('2d'), X = v => (v - b[0]) * k, Y = v => Hd - (v - b[1]) * k;
    const rect = (r, fill, stroke) => { x.beginPath(); x.rect(X(r[0]), Y(r[1] + r[3]), r[2] * k, r[3] * k); if (fill) { x.fillStyle = fill; x.fill(); } if (stroke) { x.strokeStyle = stroke; x.lineWidth = 1.5; x.stroke(); } };
    rect(BUILDING, 'rgba(255,255,255,.04)', 'rgba(125,249,255,.6)');
    if (l <= 1) rect(ANNEX, 'rgba(255,255,255,.04)', 'rgba(125,249,255,.45)');
    for (const r of D.rooms) if ((r.level || 0) === l && r.w > 0 && r.kind !== 'skylight') rect(rr(r), 'rgba(255,255,255,.07)', 'rgba(255,255,255,.22)');
    for (const s of DATA.stairs) { const r = s.at[String(l)]; if (r) rect(r, 'rgba(34,197,94,.45)', '#22c55e'); }
    if (l === 0) {
      for (const e of DATA.exits) rect(e.rect, G.blocked && G.blocked.id === e.id ? 'rgba(239,68,68,.7)' : 'rgba(34,197,94,.6)', null);
      rect(DATA.assembly.rect, 'rgba(34,197,94,.25)', '#22c55e');
    }
    if (G.fire && G.fire.l === l) { x.beginPath(); x.arc(X(G.fire.x), Y(G.fire.z), 7, 0, 7); x.fillStyle = '#f97316'; x.fill(); }
    x.strokeStyle = '#7df9ff'; x.lineWidth = 3; x.lineJoin = x.lineCap = 'round';
    for (const seg of G.trail[l]) { x.beginPath(); seg.forEach((p, i) => i ? x.lineTo(X(p[0]), Y(p[1])) : x.moveTo(X(p[0]), Y(p[1]))); x.stroke(); }
    if (G.start && G.start.l === l) { x.beginPath(); x.arc(X(G.start.p[0]), Y(G.start.p[1]), 6, 0, 7); x.fillStyle = '#ff4fb0'; x.fill(); }
  }
}
// the certificate: the name typed here only (never kept or sent)
function certForm() {
  $('fdCertBox').innerHTML = '<p style="margin-top:12px">Certificate par naam (sirf is picture me, kahin save nahi hota):</p>' +
    '<input id="fdName" maxlength="40" placeholder="Apna naam"><div class="row"><button class="ok" id="fdMake">Banao</button></div><div id="fdCertOut"></div>';
  $('fdMake').onclick = () => {
    const name = ($('fdName').value || '').trim().slice(0, 40), P = points(), c = document.createElement('canvas'); c.width = 1400; c.height = 990;
    const x = c.getContext('2d');
    x.fillStyle = '#fffdf7'; x.fillRect(0, 0, 1400, 990);
    x.strokeStyle = '#b91c1c'; x.lineWidth = 18; x.strokeRect(30, 30, 1340, 930); x.strokeStyle = '#fbbf24'; x.lineWidth = 4; x.strokeRect(58, 58, 1284, 874);
    x.textAlign = 'center'; x.fillStyle = '#7f1d1d'; x.font = '900 64px Georgia,serif'; x.fillText('Certificate of Completion', 700, 190);
    x.fillStyle = '#111'; x.font = '600 32px system-ui,sans-serif'; x.fillText('Fire Safety Drill · 140-H · Disrupt Workplace', 700, 260);
    x.font = 'italic 30px Georgia,serif'; x.fillStyle = '#444'; x.fillText('This is to certify that', 700, 360);
    x.font = '900 72px Georgia,serif'; x.fillStyle = '#111'; x.fillText(name || '_'.repeat(16), 700, 460);
    x.font = '30px Georgia,serif'; x.fillStyle = '#333';
    x.fillText('completed the virtual evacuation drill on ' + new Date().toLocaleDateString('en-GB', {day: 'numeric', month: 'long', year: 'numeric'}), 700, 545);
    x.fillText('Time ' + mmss(G.t) + '  ·  ' + P.medal[0].replace(/^\S+ /, '') + '  ·  ' + P.tot + ' points', 700, 600);
    x.fillStyle = '#b45309'; x.font = '800 26px system-ui,sans-serif'; x.fillText('DRILL / TRAINING SIMULATION — not a replacement for the building\'s real fire drill', 700, 720);
    x.fillStyle = '#555'; x.font = '24px system-ui,sans-serif'; x.fillText('Lift nahi · dhuan me jhuko · EXIT dekho · Assembly Point par report karo', 700, 775);
    const url = c.toDataURL('image/png');
    $('fdCertOut').innerHTML = '<img alt="certificate" src="' + url + '"><p class="note"><a download="fire_drill_certificate.png" href="' + url + '">⬇ Download PNG</a> · phone par picture ko daba kar save karein</p>';
  };
}
// ---------------------------------------------------------------- checks (for the docs and the tests)
const goFloor = l => new Promise(res => W.go(l, null, null, 'checking…', res));
async function routes() {
  if (!st.on) { st.toggle(); await new Promise(r => setTimeout(r, 2500)); }
  const done = {}, out = [];
  for (const l of [0, -1, 1, 2]) {
    await goFloor(l);
    const g = makeGrid(l, st.segs);
    const base = (s, to) => { const T = done[to]; if (!T) return Infinity; const k = freeNear(T.g, ...mid(s.at[String(to)]), 3); return k >= 0 ? T.dist[k] + FLIGHT * WALK : Infinity; };
    const dist = field(g, targets(g, l, base));
    done[l] = {g, dist};
    const rows = D.rooms.filter(r => (r.level || 0) === l && roomOK(r)).map(r => { const k = freeNear(g, r.x + r.w / 2, r.z + r.d / 2, 2.5); return {room: r.name, m: k >= 0 ? dist[k] : Infinity}; });
    const ok = rows.filter(r => isFinite(r.m)).sort((a, b) => b.m - a.m);
    out.push({level: l, floor: floorTitle(l), longest: ok[0] ? {room: ok[0].room, seconds: Math.round(ok[0].m / WALK)} : null,
      rooms: ok.map(r => [r.room, Math.round(r.m / WALK)]), no_way: rows.filter(r => !isFinite(r.m)).map(r => r.room)});
  }
  return out;
}
function check() {
  const g = makeGrid(st.l, st.segs), c = freeNear(g, st.p[0], st.p[1], 2), from = c >= 0 ? field(g, [[c, 0]]) : null, res = {};
  const reach = r => { const s = rectCells(g, r, 0, []); return from && s.some(([k]) => isFinite(from[k])); };
  for (const s of DATA.stairs) { const r = s.at[String(st.l)]; if (r) res['stair:' + s.id] = reach(r); }
  if (st.l === 0) { for (const e of DATA.exits) res['exit:' + e.id] = reach(e.rect); res.assembly = reach(DATA.assembly.rect); }
  return {floor: st.l, at: st.p.map(v => +v.toFixed(1)), reach: res};
}
window.fireDrill = {state: () => ({phase: G.phase, t: +(G.t || 0).toFixed(1), hp: Math.round(G.hp || 0), l: st.l, fire: G.fire && G.fire.name,
  fireAt: G.fire && [+G.fire.x.toFixed(1), +G.fire.z.toFixed(1)], blocked: G.blocked && G.blocked.id,
  crouch: !!G.crouch, smoke: G.grid ? +smokeAt(G.grid, st.p[0], st.p[1]).toFixed(2) : 0, idealM: Math.round(G.idealM || 0), hints: G.hints, out: G.outT}),
  start, end: endDrill, routes, check, stair: stairGo,
  // (14 Dec, for the checks: the way out from where the figure stands, as the hint shows it)
  path: () => { if (!G.grid || !G.route) return null; const c = freeNear(G.grid, st.p[0], st.p[1], 2); return c < 0 || !isFinite(G.route[c]) ? null : pathFrom(G.grid, G.route, c); }, crouch: setCrouch, hint, brief: () => { card(briefHtml()); wireBrief(); },
  // the way out from where the figure stands (for the checks: a test walks it)
  path: () => { if (!G.grid || !G.route) return null; const c = freeNear(G.grid, st.p[0], st.p[1], 2); return c >= 0 && isFinite(G.route[c]) ? pathFrom(G.grid, G.route, c) : null; }};
}
})();
