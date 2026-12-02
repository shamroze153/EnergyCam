// EnergyCam: 140-H as a building, live (twin_real.py puts this in a page).
// Shamroze, 30 Nov 2026: "is tarah ka real chayye (his 141-C viewer) ...
// is se b zada real ... lag b na kre na hang".
//
// The plan is twin_plan.yaml (rooms in metres, fixed IDs); the people and
// the ACs are the cameras' latest pass. From his 141-C viewer: walls with
// windows, materials with a little noise and darker near the floor, the
// sun and its shadows, furniture, people; quality by device, a lower
// resolution when frames are slow, drawing only when something changed,
// shadows only when the scene changed, a fixed number of lights.
// No picture: numbers only -- except "Real look" (this laptop only).
import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';

const D = __DATA__;
const C = __COLS__;
const H = 3.6, WALL = 3.0, CUT = 1.35, PT = 0.12, ET = 0.25, GAP = 9;
const wrap = document.getElementById('wrap');

// ------------------------------------------------------------- quality
// pulse: ms between frames of the "AC on, nobody in" blink (0: no blink)
const QP = {
  high: {pr: 2.0, sh: true, size: 2048, soft: true, pulse: 66, clouds: true},
  medium: {pr: 1.5, sh: true, size: 1024, soft: false, pulse: 140, clouds: true},
  low: {pr: 1.0, sh: false, size: 512, soft: false, pulse: 0, clouds: false}};
const coarse = matchMedia('(pointer: coarse)').matches;
const minSide = Math.min(screen.width, screen.height);
const phone = (coarse || /Android|iPhone|iPod|Mobile/i.test(navigator.userAgent)) && minSide < 600;
const mem = navigator.deviceMemory || (phone ? 4 : 8), cores = navigator.hardwareConcurrency || 4;
const autoLevel = phone ? (mem >= 8 && cores >= 8 ? 'medium' : 'low') :
  (coarse ? 'medium' : (mem <= 4 || cores <= 4 ? 'medium' : 'high'));
let qpick = 'auto';
try { qpick = localStorage.getItem('ec.twin.q') || 'auto'; } catch (e) {}
if (!(qpick in QP) && qpick !== 'auto') qpick = 'auto';
let level = qpick === 'auto' ? autoLevel : qpick;
let Q = QP[level];
const target = phone || coarse ? 30 : 55;
const DR = {scale: 1, frames: [], lastEval: 0, lastAdj: 0};

// ------------------------------------------------------------ renderer
let R;
try {
  R = new THREE.WebGLRenderer({antialias: level !== 'low', powerPreference: 'high-performance'});
} catch (e) { document.getElementById('err').style.display = 'flex'; throw e; }
R.outputColorSpace = THREE.SRGBColorSpace;
R.toneMapping = THREE.ACESFilmicToneMapping; R.toneMappingExposure = 1.05;
R.shadowMap.enabled = Q.sh; R.shadowMap.autoUpdate = false;
R.shadowMap.type = Q.soft ? THREE.PCFSoftShadowMap : THREE.PCFShadowMap;
R.localClippingEnabled = true;
function basePR() { return Math.min(window.devicePixelRatio || 1, Q.pr); }
R.setPixelRatio(basePR());
R.setSize(wrap.clientWidth, wrap.clientHeight);
wrap.insertBefore(R.domElement, wrap.firstChild);
const cv = R.domElement;
const scene = new THREE.Scene();
const cam = new THREE.PerspectiveCamera(40, wrap.clientWidth / wrap.clientHeight, 0.6, 1200);
const ctl = new OrbitControls(cam, cv);
ctl.enableDamping = true; ctl.dampingFactor = 0.09;
ctl.maxPolarAngle = Math.PI * 0.495; ctl.minDistance = 4; ctl.maxDistance = 260;
// a finger scrolls the page until "Turn & zoom"; a mouse turns at once, and
// its wheel zooms only once the scene was clicked
ctl.enabled = !coarse; ctl.enableZoom = false;
cv.style.touchAction = coarse ? 'pan-y' : 'none';
cv.addEventListener('pointerdown', () => { if (!coarse) ctl.enableZoom = true; });
cv.addEventListener('pointerleave', () => { if (!coarse) ctl.enableZoom = false; });

// the sky: a soft gradient, the haze of a Karachi afternoon
(function sky() {
  const c = document.createElement('canvas'); c.width = 4; c.height = 256;
  const g = c.getContext('2d'), gr = g.createLinearGradient(0, 0, 0, 256);
  gr.addColorStop(0, '#8fb3d6'); gr.addColorStop(0.55, '#cddbe6'); gr.addColorStop(1, '#ece4d6');
  g.fillStyle = gr; g.fillRect(0, 0, 4, 256);
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace;
  scene.background = t;
  scene.fog = new THREE.Fog(0xe4e2dc, 140, 420);
})();
scene.add(new THREE.HemisphereLight(0xe2efff, 0x8b8070, 1.25));
const sun = new THREE.DirectionalLight(0xfff0d8, 2.4);
// an afternoon sun from the street's side, a little to the left (the
// building's true north is not known yet: the entrance is taken to face
// the sun, as his 141-C viewer takes it to face south)
const el = THREE.MathUtils.degToRad(40);
sun.position.set(0.55 * Math.cos(el), Math.sin(el), -0.84 * Math.cos(el)).multiplyScalar(80);
sun.castShadow = Q.sh;
sun.shadow.mapSize.set(Q.size, Q.size);
Object.assign(sun.shadow.camera, {left: -48, right: 48, top: 48, bottom: -48, near: 10, far: 220});
sun.shadow.bias = -0.0004; sun.shadow.normalBias = 0.03;
scene.add(sun); scene.add(sun.target);

// --------------------------------------------------------------- materials
function noise(mat, kind) {
  // his realism layer: a little world-space noise, walls darker near the floor
  mat.onBeforeCompile = (sh) => {
    sh.vertexShader = sh.vertexShader
      .replace('#include <common>', '#include <common>\nvarying vec3 vWP; varying float vLY;')
      .replace('#include <project_vertex>', '#include <project_vertex>\nvWP = (modelMatrix * vec4(transformed, 1.0)).xyz; vLY = transformed.y;');
    let body = '{ float n = fract(sin(dot(floor(vWP * 9.0), vec3(12.9898, 78.233, 37.719))) * 43758.5453);' +
      ' float m = fract(sin(dot(floor(vWP * 1.7), vec3(39.34, 11.13, 83.17))) * 23421.631);' +
      ' diffuseColor.rgb *= 0.95 + 0.05 * n + 0.04 * m;';
    if (kind === 'wall') body += ' float h = mod(vLY, ' + H.toFixed(2) + '); diffuseColor.rgb *= mix(0.72, 1.0, smoothstep(0.0, 1.6, h)); if (h < 0.1) diffuseColor.rgb *= 0.55;';
    body += ' }';
    sh.fragmentShader = sh.fragmentShader
      .replace('#include <common>', '#include <common>\nvarying vec3 vWP; varying float vLY;')
      .replace('#include <color_fragment>', '#include <color_fragment>\n' + body);
  };
  mat.customProgramCacheKey = () => 'ec-' + kind + (mat.transparent ? 't' : '') + (mat.clippingPlanes ? mat.clippingPlanes.length : 0);
  return mat;
}
const std = (c, o) => new THREE.MeshStandardMaterial(Object.assign({color: new THREE.Color(c), roughness: 0.8, metalness: 0.0}, o || {}));
function tex(draw, size, rep) {
  const c = document.createElement('canvas'); c.width = c.height = size || 256;
  draw(c.getContext('2d'), c.width);
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace;
  t.wrapS = t.wrapT = THREE.RepeatWrapping; t.anisotropy = 4;
  t.userData = {rep: rep || 2};
  return t;
}
let seed = 11; const rnd = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
function speckle(g, n, base, spread, a) {
  for (let i = 0; i < n; i++) {
    const s = rnd(); g.fillStyle = 'rgba(' + (base[0] + s * spread | 0) + ',' + (base[1] + s * spread | 0) + ',' + (base[2] + s * spread | 0) + ',' + a + ')';
    g.fillRect(rnd() * 256, rnd() * 256, 1 + rnd() * 2, 1 + rnd() * 2);
  }
}
const FIN = {
  carpet: tex((g, s) => { g.fillStyle = '#6f7682'; g.fillRect(0, 0, s, s); speckle(g, 9000, [90, 96, 108], 40, 0.35);
    g.strokeStyle = 'rgba(40,44,52,.35)'; g.lineWidth = 2; for (let i = 0; i <= s; i += 64) { g.beginPath(); g.moveTo(i, 0); g.lineTo(i, s); g.stroke(); g.beginPath(); g.moveTo(0, i); g.lineTo(s, i); g.stroke(); } }, 256, 2.0),
  marble: tex((g, s) => { g.fillStyle = '#e9e4da'; g.fillRect(0, 0, s, s); speckle(g, 5000, [205, 198, 186], 40, 0.3);
    g.strokeStyle = 'rgba(150,140,125,.55)'; g.lineWidth = 2; for (let i = 0; i <= s; i += 128) { g.beginPath(); g.moveTo(i, 0); g.lineTo(i, s); g.stroke(); g.beginPath(); g.moveTo(0, i); g.lineTo(s, i); g.stroke(); } }, 256, 1.2),
  wood: tex((g, s) => { for (let y = 0; y < s; y += 32) { const t = 140 + rnd() * 30; g.fillStyle = 'rgb(' + (t | 0) + ',' + (t * 0.72 | 0) + ',' + (t * 0.48 | 0) + ')'; g.fillRect(0, y, s, 31);
    for (let k = 0; k < 40; k++) { g.fillStyle = 'rgba(60,40,25,.18)'; g.fillRect(rnd() * s, y + rnd() * 30, 20 + rnd() * 60, 1); } g.fillStyle = 'rgba(40,25,15,.5)'; g.fillRect(0, y + 31, s, 1); } }, 256, 1.6),
  prayer: tex((g, s) => { g.fillStyle = '#2f5d4a'; g.fillRect(0, 0, s, s); speckle(g, 4000, [40, 90, 70], 30, 0.3);
    for (let x = 0; x < s; x += 64) { g.fillStyle = '#7a1f2b'; g.fillRect(x + 4, 0, 56, s); g.fillStyle = '#c9a54a'; g.fillRect(x + 8, 10, 48, 4); g.fillRect(x + 8, s - 14, 48, 4);
      g.beginPath(); g.moveTo(x + 32, 18); g.lineTo(x + 52, 50); g.lineTo(x + 12, 50); g.fill(); } }, 256, 1.1),
  tiles: tex((g, s) => { g.fillStyle = '#d6dadd'; g.fillRect(0, 0, s, s); speckle(g, 3000, [190, 196, 200], 30, 0.3);
    g.strokeStyle = 'rgba(120,128,134,.6)'; g.lineWidth = 2; for (let i = 0; i <= s; i += 43) { g.beginPath(); g.moveTo(i, 0); g.lineTo(i, s); g.stroke(); g.beginPath(); g.moveTo(0, i); g.lineTo(s, i); g.stroke(); } }, 256, 1.5),
  concrete: tex((g, s) => { g.fillStyle = '#a9a69f'; g.fillRect(0, 0, s, s); speckle(g, 12000, [140, 138, 132], 50, 0.25); }, 256, 3),
  asphalt: tex((g, s) => { g.fillStyle = '#3d3f43'; g.fillRect(0, 0, s, s); speckle(g, 14000, [50, 52, 56], 50, 0.35); }, 256, 4),
  grass: tex((g, s) => { g.fillStyle = '#5b7d3a'; g.fillRect(0, 0, s, s);
    for (let i = 0; i < 5000; i++) { const x = rnd() * s, y = rnd() * s, k = rnd(); g.fillStyle = 'rgba(' + (60 + k * 60 | 0) + ',' + (95 + k * 70 | 0) + ',' + (35 + k * 30 | 0) + ',' + (0.35 + rnd() * 0.4) + ')'; g.fillRect(x, y, 1 + rnd() * 2, 2 + rnd() * 4); } }, 256, 4),
  paving: tex((g, s) => { g.fillStyle = '#c8bfae'; g.fillRect(0, 0, s, s); speckle(g, 6000, [175, 166, 150], 40, 0.3);
    g.strokeStyle = 'rgba(120,110,95,.6)'; g.lineWidth = 2; for (let y = 0; y <= s; y += 32) { g.beginPath(); g.moveTo(0, y); g.lineTo(s, y); g.stroke(); for (let x = (y / 32) % 2 ? 0 : 32; x <= s; x += 64) { g.beginPath(); g.moveTo(x, y); g.lineTo(x, y + 32); g.stroke(); } } }, 256, 3),
};
const FINISH = {office: 'carpet', meeting: 'carpet', lobby: 'marble', entrance: 'marble', stairs: 'concrete',
  server: 'tiles', cafe: 'wood', prayer: 'prayer', wash: 'tiles', parking: 'asphalt', terrace: 'paving',
  plant: 'concrete', outside: 'paving'};
const finMat = {};
function finish(name) {
  if (!finMat[name]) finMat[name] = std('#ffffff', {map: FIN[name], roughness: name === 'marble' || name === 'tiles' ? 0.45 : 0.92});
  return finMat[name];
}
const M = {
  glass: std('#8fb8d4', {roughness: 0.06, metalness: 0.2, transparent: true, opacity: 0.32, depthWrite: false}),
  frame: std('#3e4349', {roughness: 0.38, metalness: 0.45}),
  slab: noise(std('#d8d3ca', {roughness: 0.95}), 'slab'),
  desk: std('#e9e3d6', {roughness: 0.55}), dark: std('#2a2e35', {roughness: 0.6}),
  screen: std('#11151b', {roughness: 0.3, emissive: new THREE.Color('#5d8fd6'), emissiveIntensity: 0.0}),
  screenOn: std('#11151b', {roughness: 0.3, emissive: new THREE.Color('#7fb2ff'), emissiveIntensity: 0.55}),
  chair: std('#24282f', {roughness: 0.7}), sofa: std('#556070', {roughness: 0.9}),
  table: std('#7b5a3c', {roughness: 0.5}), counter: std('#d9d2c4', {roughness: 0.4}),
  rack: std('#2f3540', {roughness: 0.5, metalness: 0.3}), pot: std('#8a6a4e', {roughness: 0.9}),
  leaf: std('#4d7a36', {roughness: 0.85, flatShading: true}), bark: std('#5b4632', {roughness: 0.95}),
  car: std('#ffffff', {roughness: 0.35, metalness: 0.4}), carGlass: std('#1b2430', {roughness: 0.1, metalness: 0.5}),
  ac: std('#f3f5f7', {roughness: 0.35}), wallSite: noise(std('#d9cfbf', {roughness: 0.95}), 'site'),
  skin: std('#c58c62', {roughness: 0.7}), shirt: std('#ffffff', {roughness: 0.85}),
  step: noise(std('#bdb8ae', {roughness: 0.9}), 'step'),
};

// ------------------------------------------------------------- geometry
function boxesGeo(list) {
  // many boxes [x0, y0, z0, x1, y1, z1] as one geometry: one draw call
  const t = new THREE.BoxGeometry(1, 1, 1).toNonIndexed(), tp = t.attributes.position.array, tn = t.attributes.normal.array;
  const P = new Float32Array(list.length * 108), N = new Float32Array(list.length * 108), U = new Float32Array(list.length * 72);
  const tu = t.attributes.uv.array;
  list.forEach((b, i) => {
    const sx = b[3] - b[0], sy = b[4] - b[1], sz = b[5] - b[2], cx = (b[0] + b[3]) / 2, cy = (b[1] + b[4]) / 2, cz = (b[2] + b[5]) / 2;
    for (let v = 0; v < 36; v++) { const o = i * 108 + v * 3;
      P[o] = tp[v * 3] * sx + cx; P[o + 1] = tp[v * 3 + 1] * sy + cy; P[o + 2] = tp[v * 3 + 2] * sz + cz;
      N[o] = tn[v * 3]; N[o + 1] = tn[v * 3 + 1]; N[o + 2] = tn[v * 3 + 2];
      U[i * 72 + v * 2] = tu[v * 2]; U[i * 72 + v * 2 + 1] = tu[v * 2 + 1]; }
  });
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.BufferAttribute(P, 3));
  g.setAttribute('normal', new THREE.BufferAttribute(N, 3));
  g.setAttribute('uv', new THREE.BufferAttribute(U, 2));
  return g;
}
function plane(w, d, mat, rep, x, y, z, parent) {
  // a flat piece of floor; its texture repeats every `rep` m, per piece
  const g = new THREE.PlaneGeometry(w, d), uv = g.attributes.uv;
  for (let i = 0; i < uv.count; i++) uv.setXY(i, uv.getX(i) * w / rep, uv.getY(i) * d / rep);
  const m = new THREE.Mesh(g, mat); m.rotation.x = -Math.PI / 2; m.position.set(x, y, z); m.receiveShadow = true;
  parent.add(m); return m;
}
function mesh(list, mat, parent, shadow) {
  if (!list.length) return null;
  const m = new THREE.Mesh(boxesGeo(list), mat);
  m.castShadow = shadow !== false; m.receiveShadow = true; parent.add(m); return m;
}
// plan (x across the front from the left, y deep from the street) -> scene
// (x, z): seen from the street (the camera at -z looking +z, whose right
// is -x) the plan's left stays on the left
const X = (x) => CX - x, Z = (y) => y - CZ;
// (x turned to scene first, then ordered: X runs the other way, and a box
// of negative width is drawn inside out)
function pbox(x0, y0, x1, y1, h0, h1) {
  const a = X(x0), b = X(x1);
  return [Math.min(a, b), h0, Z(Math.min(y0, y1)), Math.max(a, b), h1, Z(Math.max(y0, y1))];
}

let mx = 0, mz = 0;
D.floors.forEach(f => { mx = Math.max(mx, f.outline[0] + f.outline[2]); mz = Math.max(mz, f.outline[1] + f.outline[3]); });
const CX = mx / 2, CZ = mz / 2;
const gi = Math.max(0, D.floors.findIndex(f => f.name === 'Ground floor'));
const elev = (i) => (i - gi) * H;
const floors = D.floors.map((f, i) => ({f, i, g: new THREE.Group(), plane: new THREE.Plane(new THREE.Vector3(0, -1, 0), 1e5)}));
floors.forEach(F => { F.g.position.y = elev(F.i); scene.add(F.g); });
const site = new THREE.Group(); scene.add(site);

// ------------------------------------------------------------- the floors
const pick = [], pulses = [], labels = [], real = [];
const STATE = {occupied: C.occupied, empty: C.empty, unknown: C.unknown};
function wallMats(F) {
  const clip = [F.plane];
  F.m = {
    wall: noise(std('#f2eee7', {roughness: 0.9, clippingPlanes: clip}), 'wall'),
    ext: noise(std('#e6ddcf', {roughness: 0.95, clippingPlanes: clip}), 'wall'),
    glass: M.glass.clone(), frame: M.frame.clone(), roomGlass: M.glass.clone()};
  F.m.glass.clippingPlanes = clip; F.m.frame.clippingPlanes = clip; F.m.roomGlass.clippingPlanes = clip;
}
const rooms = D.rooms;
const byFloor = floors.map(F => rooms.filter(r => r.f === F.i));

function seats(r) {
  // the desks drawn in an office: benches of two rows facing, aisles between
  const n = r.desks || Math.max(2, Math.round(r.w * r.d / 7));
  const dw = 1.4, dd = 0.75, aisle = 1.25, m = 0.7;
  const cols = Math.max(1, Math.floor((r.w - 2 * m) / dw));
  const bench = dd * 2 + aisle;
  const rows = Math.max(1, Math.floor((r.d - 2 * m + aisle) / bench));
  const out = [];
  for (let b = 0; b < rows && out.length < n; b++)
    for (let side = 0; side < 2 && out.length < n; side++)
      for (let c = 0; c < cols && out.length < n; c++) {
        const x = r.x + m + (r.w - 2 * m - cols * dw) / 2 + c * dw + dw / 2;
        const y = r.y + m + b * bench + (side ? dd * 1.5 : dd / 2) + 0.35;
        out.push({x, y, face: side ? 1 : -1});
      }
  return out;
}

function buildFloor(F) {
  wallMats(F);
  const o = F.f.outline, g = F.g, inside = byFloor[F.i].filter(r => !r.out);
  const walls = [], ext = [], glass = [], frames = [], roomGlass = [], steps = [];
  // slab under the floor
  mesh([pbox(o[0] - 0.3, o[1] - 0.3, o[0] + o[2] + 0.3, o[1] + o[3] + 0.3, -0.25, 0)], M.slab, g);
  // the outside walls, with windows on every floor above ground
  const above = elev(F.i) >= 0;
  const sides = [[o[0], o[1], o[0] + o[2], o[1], 'x'], [o[0], o[1] + o[3], o[0] + o[2], o[1] + o[3], 'x'],
                 [o[0], o[1], o[0], o[1] + o[3], 'y'], [o[0] + o[2], o[1], o[0] + o[2], o[1] + o[3], 'y']];
  const entrance = F.i === gi ? rooms.find(r => r.f === F.i && r.k === 'entrance' && !r.out) : null;
  sides.forEach(([ax, ay, bx, by, al], si) => {
    const L = al === 'x' ? bx - ax : by - ay, sill = 0.9, head = 2.7, top = H - 0.25;
    const seg = (u0, u1, h0, h1, list) => list.push(al === 'x' ? pbox(ax + u0, ay - ET / 2, ax + u1, ay + ET / 2, h0, h1)
                                                               : pbox(ax - ET / 2, ay + u0, ax + ET / 2, ay + u1, h0, h1));
    if (!above) { seg(0, L, 0, top, ext); return; }
    const bay = 3.2, n = Math.max(1, Math.floor(L / bay)), bw = L / n, ww = Math.min(2.0, bw - 0.9);
    for (let k = 0; k < n; k++) {
      const u = k * bw, w0 = u + (bw - ww) / 2, w1 = w0 + ww;
      let door = false;
      if (entrance && si === 0) { const ex = entrance.x + entrance.w / 2 - ax; door = ex >= u && ex < u + bw; }
      seg(u, w0, 0, top, ext); seg(w1, u + bw, 0, top, ext);
      seg(w0, w1, door ? 2.5 : head, top, ext);
      if (!door) seg(w0, w1, 0, sill, ext);
      const g0 = door ? 0 : sill;
      seg(w0, w1, g0, door ? 2.5 : head, glass);
      // frames: around, and a mullion in the middle
      const fw = 0.06;
      seg(w0, w1, g0, g0 + fw, frames); seg(w0, w1, (door ? 2.5 : head) - fw, door ? 2.5 : head, frames);
      seg(w0, w0 + fw, g0, door ? 2.5 : head, frames); seg(w1 - fw, w1, g0, door ? 2.5 : head, frames);
      seg((w0 + w1) / 2 - fw / 2, (w0 + w1) / 2 + fw / 2, g0, door ? 2.5 : head, frames);
    }
  });
  // the rooms: floor finish, a live colour over it, partitions with a door
  // terraces and roof places on an upper floor stand on a slab of their own
  byFloor[F.i].filter(r => r.out && F.i !== gi).forEach(r =>
    mesh([pbox(r.x, r.y, r.x + r.w, r.y + r.d, -0.25, 0)], M.slab, g));
  byFloor[F.i].filter(r => r.out && F.i !== gi).forEach(r => {
    const k = FINISH[r.k] || 'paving'; plane(r.w, r.d, finish(k), FIN[k].userData.rep, X(r.x + r.w / 2), 0.02, Z(r.y + r.d / 2), g); });
  inside.forEach(r => {
    const k = FINISH[r.k] || 'paving';
    plane(r.w, r.d, finish(k), FIN[k].userData.rep, X(r.x + r.w / 2), 0.02, Z(r.y + r.d / 2), g);
    if (r.k === 'stairs') {
      const along = r.d >= r.w, n = 16, L = along ? r.d : r.w;
      for (let k = 0; k < n; k++) {
        const u0 = L * k / n, u1 = L * (k + 1) / n, h = (k + 1) * (H / n);
        steps.push(along ? pbox(r.x + 0.1, r.y + u0, r.x + r.w / 2 - 0.05, r.y + u1, 0, h) : pbox(r.x + u0, r.y + 0.1, r.x + u1, r.y + r.d / 2 - 0.05, 0, h));
        steps.push(along ? pbox(r.x + r.w / 2 + 0.05, r.y + r.d - u1, r.x + r.w - 0.1, r.y + r.d - u0, 0, Math.max(0.15, H / 2 - k * H / 2 / n)) :
          pbox(r.x + r.w - u1, r.y + r.d / 2 + 0.05, r.x + r.w - u0, r.y + r.d - 0.1, 0, Math.max(0.15, H / 2 - k * H / 2 / n)));
      }
    }
    if (r.k === 'lobby' || r.k === 'entrance' || r.k === 'terrace') return;    // open areas
    const dlen = 1.0;
    [['front', r.x, r.y, r.x + r.w, r.y, 'x'], ['back', r.x, r.y + r.d, r.x + r.w, r.y + r.d, 'x'],
     ['left', r.x, r.y, r.x, r.y + r.d, 'y'], ['right', r.x + r.w, r.y, r.x + r.w, r.y + r.d, 'y']].forEach(([side, ax, ay, bx, by, al]) => {
      const L = al === 'x' ? bx - ax : by - ay, list = (r.k === 'meeting' && side === r.door) ? roomGlass : walls;
      const seg = (u0, u1, h0, h1, li) => (li || list).push(al === 'x' ? pbox(ax + u0, ay - PT / 2, ax + u1, ay + PT / 2, h0, h1)
                                                                       : pbox(ax - PT / 2, ay + u0, ax + PT / 2, ay + u1, h0, h1));
      if (side === r.door && L > dlen + 0.6) {
        const d0 = L / 2 - dlen / 2, d1 = L / 2 + dlen / 2;
        seg(0, d0, 0, WALL); seg(d1, L, 0, WALL); seg(d0, d1, 2.15, WALL, walls);
      } else seg(0, L, 0, WALL);
    });
  });
  mesh(walls, F.m.wall, g); mesh(ext, F.m.ext, g); mesh(steps, M.step, g);
  mesh(frames, F.m.frame, g, false);
  const gl = mesh(glass, F.m.glass, g, false), rg = mesh(roomGlass, F.m.roomGlass, g, false);
  // the roof over the top floor, with its parapet
  if (F.i === floors.length - 1) {
    F.roof = new THREE.Group(); g.add(F.roof);
    mesh([pbox(o[0] - 0.3, o[1] - 0.3, o[0] + o[2] + 0.3, o[1] + o[3] + 0.3, H - 0.25, H)], M.slab, F.roof);
    mesh([pbox(o[0] - 0.3, o[1] - 0.3, o[0] + o[2] + 0.3, o[1] - 0.05, H, H + 1.0), pbox(o[0] - 0.3, o[1] + o[3] + 0.05, o[0] + o[2] + 0.3, o[1] + o[3] + 0.3, H, H + 1.0),
          pbox(o[0] - 0.3, o[1] - 0.3, o[0] - 0.05, o[1] + o[3] + 0.3, H, H + 1.0), pbox(o[0] + o[2] + 0.05, o[1] - 0.3, o[0] + o[2] + 0.3, o[1] + o[3] + 0.3, H, H + 1.0)], F.m.ext, F.roof);
    // water tanks and the AC outdoor units on the roof
    mesh([pbox(o[0] + 2, o[1] + o[3] - 5, o[0] + 3.4, o[1] + o[3] - 3.6, H, H + 1.6), pbox(o[0] + 3.8, o[1] + o[3] - 5, o[0] + 5.2, o[1] + o[3] - 3.6, H, H + 1.6)], M.dark, F.roof);
  }
  furnish(F, inside);
  people(F, byFloor[F.i]);
  F.overlays = [];
  byFloor[F.i].forEach(r => overlay(F, r));
}

// the live colour of a room, and what is picked with the pointer
function overlay(F, r) {
  const col = r.waste ? C.waste : (STATE[r.st] || C.unknown);
  const m = new THREE.MeshBasicMaterial({color: new THREE.Color(col), transparent: true, opacity: 0.3, depthWrite: false,
    polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -2, toneMapped: false});
  const o = new THREE.Mesh(new THREE.PlaneGeometry(Math.max(0.2, r.w - 0.1), Math.max(0.2, r.d - 0.1)), m);
  o.rotation.x = -Math.PI / 2; o.position.set(X(r.x + r.w / 2), 0.05, Z(r.y + r.d / 2)); o.renderOrder = 2;
  o.userData = r; F.g.add(o); pick.push(o); F.overlays.push(o);
  if (r.waste) pulses.push(m);
  // the AC: a split unit on the wall opposite the door; its strip lit when it runs
  if (r.seen !== 'none' && !r.out && r.k !== 'stairs') {
    const back = {front: 'back', back: 'front', left: 'right', right: 'left', '': 'back'}[r.door || ''];
    const along = back === 'front' || back === 'back';
    const px = back === 'left' ? r.x + 0.2 : back === 'right' ? r.x + r.w - 0.2 : r.x + r.w / 2;
    const pz = back === 'front' ? r.y + 0.2 : back === 'back' ? r.y + r.d - 0.2 : r.y + r.d / 2;
    const unit = new THREE.Mesh(new THREE.BoxGeometry(along ? 1.0 : 0.24, 0.32, along ? 0.24 : 1.0), M.ac);
    unit.position.set(X(px), 2.45, Z(pz)); unit.castShadow = true; F.g.add(unit);
    const on = r.ac === 'on', lit = on ? (r.waste ? C.waste : C.ac) : '#5b6068';
    const sm = new THREE.MeshStandardMaterial({color: new THREE.Color(lit), emissive: new THREE.Color(on ? lit : '#000000'),
      emissiveIntensity: on ? 1.4 : 0, transparent: r.ac == null, opacity: r.ac == null ? 0.4 : 1});
    const strip = new THREE.Mesh(new THREE.BoxGeometry(along ? 0.9 : 0.26, 0.05, along ? 0.26 : 0.9), sm);
    strip.position.set(X(px), 2.31, Z(pz)); F.g.add(strip);
    if (r.waste) pulses.push(sm);
  }
  const busy = (r.p || 0) > 0 || r.waste;
  const t = label(r.n + ((r.p || 0) > 0 ? '  ·  ' + r.p : ''), r.out ? 0.7 : 0.8, r.waste ? C.waste : '#1b2230');
  t.position.set(X(r.x + r.w / 2), WALL + 0.7, Z(r.y + r.d / 2)); t.userData = {busy, waste: r.waste, F};
  F.g.add(t); labels.push(t);
}

function label(text, size, color) {
  const pad = 12, fs = 46, c = document.createElement('canvas'), g = c.getContext('2d');
  g.font = '600 ' + fs + 'px Inter, Segoe UI, sans-serif';
  const w = Math.ceil(g.measureText(text).width) + pad * 2; c.width = w; c.height = fs + pad * 2;
  g.font = '600 ' + fs + 'px Inter, Segoe UI, sans-serif';
  g.fillStyle = 'rgba(255,255,255,.88)'; const r = 18;
  g.beginPath(); g.moveTo(r, 0); g.arcTo(w, 0, w, c.height, r); g.arcTo(w, c.height, 0, c.height, r); g.arcTo(0, c.height, 0, 0, r); g.arcTo(0, 0, w, 0, r); g.fill();
  g.fillStyle = color; g.textBaseline = 'middle'; g.fillText(text, pad, c.height / 2 + 2);
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace;
  const s = new THREE.Sprite(new THREE.SpriteMaterial({map: t, depthTest: false, transparent: true, fog: false, toneMapped: false}));
  s.scale.set(size * w / c.height, size, 1); s.renderOrder = 10; return s;
}

// ------------------------------------------------------------- furniture
function inst(geo, mat, list, parent, shadow) {
  if (!list.length) return;
  const m = new THREE.InstancedMesh(geo, mat, list.length), o = new THREE.Object3D();
  list.forEach((p, i) => { o.position.set(p[0], p[1], p[2]); o.rotation.set(0, p[3] || 0, 0); o.scale.set(p[4] || 1, p[5] || 1, p[6] || 1); o.updateMatrix(); m.setMatrixAt(i, o.matrix); });
  m.castShadow = shadow !== false; m.receiveShadow = true; parent.add(m); return m;
}
const G = {
  desk: new THREE.BoxGeometry(1.3, 0.05, 0.7), leg: new THREE.BoxGeometry(0.05, 0.72, 0.6),
  monitor: new THREE.BoxGeometry(0.6, 0.36, 0.03), seat: new THREE.BoxGeometry(0.48, 0.08, 0.46),
  back: new THREE.BoxGeometry(0.46, 0.5, 0.06), post: new THREE.CylinderGeometry(0.03, 0.03, 0.42, 6),
  table: new THREE.CylinderGeometry(0.45, 0.45, 0.04, 20), stem: new THREE.CylinderGeometry(0.05, 0.08, 0.72, 8),
  rack: new THREE.BoxGeometry(0.6, 2.0, 1.0), sofa: new THREE.BoxGeometry(1.8, 0.45, 0.8), sofaBack: new THREE.BoxGeometry(1.8, 0.45, 0.18),
  pot: new THREE.CylinderGeometry(0.22, 0.17, 0.45, 12), bush: new THREE.IcosahedronGeometry(0.42, 1),
  basin: new THREE.BoxGeometry(0.55, 0.12, 0.42),
};
function furnish(F, inside) {
  const P = {desk: [], leg: [], mon: [], monOn: [], seat: [], back: [], post: [], table: [], stem: [], rack: [], sofa: [], sofaBack: [],
             pot: [], bush: [], counter: [], basin: [], longTable: [], cars: [], carGlass: [], bays: []};
  inside.forEach(r => {
    const cx = X(r.x + r.w / 2), cz = Z(r.y + r.d / 2), busy = (r.p || 0) > 0;
    if (r.k === 'office' || (r.k === 'server' && r.desks)) {
      r._seats = [];
      // where the cameras see the desks (twin_seats), else a tidy layout:
      // the chair at the seat, the desk toward the room's middle
      // (a desk: x, y its middle on the plan; the chair `face` (+1/-1) of it
      // along plan y, or along plan x when `along`)
      const real = (r.dpos || []).length >= 2 ? r.dpos.map(p => {
        const along = r.w <= r.d, mid = along ? r.x + r.w / 2 : r.y + r.d / 2, v = along ? p[0] : p[1];
        const t = v < mid ? 1 : -1;            // the desk is toward the middle
        return along ? {x: p[0] + 0.6 * t, y: p[1], face: -t, along} : {x: p[0], y: p[1] + 0.6 * t, face: -t};
      }) : null;
      (real || seats(r)).forEach(s => {
        const x = X(s.x), z = Z(s.y), al = !!s.along, rot = al ? Math.PI / 2 : 0;
        // a step of +1 along plan x is -1 along the scene's x (X runs back)
        const ux = al ? -1 : 0, uz = al ? 0 : 1;
        P.desk.push([x, 0.74, z, rot]);
        P.leg.push(al ? [x, 0.36, z - 0.6, rot] : [x - 0.6, 0.36, z]); P.leg.push(al ? [x, 0.36, z + 0.6, rot] : [x + 0.6, 0.36, z]);
        (busy ? P.monOn : P.mon).push([x - ux * 0.22 * s.face, 0.97, z - uz * 0.22 * s.face,
          al ? (s.face > 0 ? -Math.PI / 2 : Math.PI / 2) : (s.face > 0 ? Math.PI : 0)]);
        const cx2 = x + ux * 0.62 * s.face, cz2 = z + uz * 0.62 * s.face; r._seats.push([cx2, cz2, s.face, al]);
        P.seat.push([cx2, 0.46, cz2, rot]); P.back.push([cx2 + ux * 0.22 * s.face, 0.75, cz2 + uz * 0.22 * s.face, rot]);
        P.post.push([cx2, 0.21, cz2]);
      });
    } else if (r.k === 'meeting') {
      const tl = Math.max(1.6, r.w * 0.55), tw = Math.min(1.3, r.d * 0.35);
      P.longTable.push([cx, 0.74, cz, 0, tl, 1, tw]);
      const n = Math.max(2, Math.floor(tl / 0.8)); r._seats = [];
      for (let k = 0; k < n; k++) { const x = cx - tl / 2 + (k + 0.5) * tl / n;
        [-1, 1].forEach(sd => { const z = cz + sd * (tw / 2 + 0.45); P.seat.push([x, 0.46, z]); P.back.push([x, 0.75, z + sd * 0.22]); P.post.push([x, 0.21, z]); r._seats.push([x, z, sd]); }); }
    } else if (r.k === 'cafe' && r.w > 3 && r.d > 3) {
      for (let x = r.x + 1.4; x < r.x + r.w - 1.0; x += 2.4) for (let y = r.y + 1.4; y < r.y + r.d - 1.0; y += 2.4) {
        P.table.push([X(x), 0.74, Z(y)]); P.stem.push([X(x), 0.37, Z(y)]);
        [[0.7, 0], [-0.7, 0], [0, 0.7], [0, -0.7]].forEach(([a, b]) => { P.seat.push([X(x + a), 0.46, Z(y + b)]); P.post.push([X(x + a), 0.21, Z(y + b)]); });
      }
      if (/pantry/i.test(r.n)) P.counter.push([cx, 0.45, Z(r.y + r.d - 0.4), 0, r.w - 0.6, 0.9, 0.6]);
    } else if (r.k === 'server') {
      for (let x = r.x + 0.8; x < r.x + r.w - 0.5; x += 0.75) P.rack.push([X(x), 1.0, cz]);
    } else if (r.k === 'wash') {
      for (let x = r.x + 0.5; x < r.x + r.w - 0.4; x += 0.8) P.basin.push([X(x), 0.82, Z(r.y + 0.35)]);
    } else if (r.k === 'parking') {
      parking(r, P);
    } else if (r.k === 'lobby' || r.k === 'entrance') {
      if (/reception/i.test(r.n)) P.counter.push([cx, 0.55, Z(r.y + r.d * 0.35), 0, Math.min(3.2, r.w * 0.5), 1.1, 0.7]);
      if (r.w * r.d > 14 && !/attendance/i.test(r.n)) { P.sofa.push([cx, 0.22, Z(r.y + r.d - 0.7)]); P.sofaBack.push([cx, 0.45, Z(r.y + r.d - 0.25)]); }
      [[r.x + 0.4, r.y + 0.4], [r.x + r.w - 0.4, r.y + r.d - 0.4]].forEach(([x, y]) => { P.pot.push([X(x), 0.22, Z(y)]); P.bush.push([X(x), 0.75, Z(y)]); });
    }
  });
  const g = F.g;
  inst(G.desk, M.desk, P.desk, g); inst(G.leg, M.dark, P.leg, g, false);
  inst(G.monitor, M.screen, P.mon, g, false); inst(G.monitor, M.screenOn, P.monOn, g, false);
  inst(G.seat, M.chair, P.seat, g); inst(G.back, M.chair, P.back, g); inst(G.post, M.dark, P.post, g, false);
  inst(G.table, M.table, P.table, g); inst(G.stem, M.dark, P.stem, g, false);
  inst(G.rack, M.rack, P.rack, g); inst(G.sofa, M.sofa, P.sofa, g); inst(G.sofaBack, M.sofa, P.sofaBack, g);
  inst(G.pot, M.pot, P.pot, g); inst(G.bush, M.leaf, P.bush, g); inst(G.basin, M.counter, P.basin, g);
  inst(new THREE.BoxGeometry(1, 1, 1), M.counter, P.counter, g);
  inst(new THREE.BoxGeometry(1, 0.05, 1), M.table, P.longTable, g);
  cars(P, g);
}

// parked cars, about two in three bays taken, the same each time
function parking(r, P) {
  let s = r.n.length * 7 + 3; const rr = () => (s = (s * 16807) % 2147483647) / 2147483647;
  const along = r.w >= r.d, L = along ? r.w : r.d, n = Math.max(1, Math.floor(L / 2.6));
  for (let k = 0; k <= n; k++) P.bays.push(along ? pbox(r.x + k * L / n - 0.04, r.y + 0.3, r.x + k * L / n + 0.04, r.y + r.d - 0.3, 0.03, 0.04) :
    pbox(r.x + 0.3, r.y + k * L / n - 0.04, r.x + r.w - 0.3, r.y + k * L / n + 0.04, 0.03, 0.04));
  for (let k = 0; k < n; k++) {
    if (rr() > 0.66) continue;
    const u = (k + 0.5) * L / n, bx = along ? r.x + u : r.x + r.w / 2, by = along ? r.y + r.d / 2 : r.y + u;
    const hw = 0.88, hl = Math.min(2.15, (along ? r.d : r.w) / 2 - 0.3);
    const c = along ? [bx - hw, by - hl, bx + hw, by + hl] : [bx - hl, by - hw, bx + hl, by + hw];
    P.cars.push(pbox(c[0], c[1], c[2], c[3], 0.28, 0.95));
    const ix = along ? 0.12 : 0.9, iy = along ? 0.9 : 0.12;
    // the windows a band, the roof the car's colour
    P.carGlass.push(pbox(c[0] + ix, c[1] + iy, c[2] - ix, c[3] - iy, 0.95, 1.3));
    P.cars.push(pbox(c[0] + ix + 0.05, c[1] + iy + 0.05, c[2] - ix - 0.05, c[3] - iy - 0.05, 1.3, 1.42));
  }
}
const CAR = std('#c9cdd3', {roughness: 0.32, metalness: 0.55}), BAY = std('#efefef', {roughness: 0.6});
function cars(P, g) { mesh(P.cars, CAR, g); mesh(P.carGlass, M.carGlass, g); mesh(P.bays, BAY, g, false); }

// --------------------------------------------------------------- people
// a figure for each person the cameras count: at a chair where the room has
// them, standing elsewhere -- a count, never who, never a face
const SHIRTS = ['#2f5d7c', '#8c3b3b', '#3f6b4a', '#d0c7b5', '#4b4f8a', '#7a6a55', '#24282f', '#a2643a', '#e8e6e1', '#5a7d9a'];
const PG = {torso: new THREE.CapsuleGeometry(0.19, 0.42, 4, 10), head: new THREE.SphereGeometry(0.12, 14, 10),
            legs: new THREE.CapsuleGeometry(0.15, 0.5, 4, 8)};
function people(F, rs) {
  const torso = [], head = [], legs = [], cols = [];
  rs.forEach(r => {
    const n = Math.min(60, r.p || 0); if (!n) return;
    let s = 0; for (const ch of r.n) s = (s * 31 + ch.charCodeAt(0)) % 100003;
    const rr = () => (s = (s * 16807) % 2147483647) / 2147483647;
    // where a camera saw them (twin_seats) first: on the chair nearest
    // (within 1.2 m) if there is one, else standing there; the rest of the
    // count at free chairs, then about the room
    const pos = r.pos || [], seatsL = r._seats || [], used = new Set();
    const seatRot = (s) => s[3] ? (s[2] > 0 ? -Math.PI / 2 : Math.PI / 2) : (s[2] > 0 ? Math.PI : 0);
    const nearest = (x, z) => { let best = -1, bd = 1.44;
      seatsL.forEach((s, i) => { if (used.has(i)) return; const d = (s[0] - x) ** 2 + (s[1] - z) ** 2; if (d < bd) { bd = d; best = i; } });
      return best; };
    for (let k = 0; k < n; k++) {
      let x, z, sit = false, rot = rr() * Math.PI * 2, i = -1;
      if (k < pos.length) { x = X(pos[k][0]); z = Z(pos[k][1]); i = nearest(x, z); }
      else i = seatsL.findIndex((s, j) => !used.has(j));
      if (i >= 0) { used.add(i); x = seatsL[i][0]; z = seatsL[i][1]; sit = true; rot = seatRot(seatsL[i]); }
      else if (k >= pos.length) { x = X(r.x + 0.4 + rr() * Math.max(0.2, r.w - 0.8)); z = Z(r.y + 0.4 + rr() * Math.max(0.2, r.d - 0.8)); }
      const y = sit ? 0.5 : 0.0;
      torso.push([x, y + (sit ? 0.42 : 1.12), z, rot]); head.push([x, y + (sit ? 0.95 : 1.62), z, rot]);
      if (!sit) legs.push([x, 0.45, z, rot]);
      cols.push(SHIRTS[(k + r.n.length) % SHIRTS.length]);
    }
  });
  const t = inst(PG.torso, M.shirt, torso, F.g);
  if (t) cols.forEach((c, i) => t.setColorAt(i, new THREE.Color(c)));
  [t, inst(PG.head, M.skin, head, F.g), inst(PG.legs, M.dark, legs, F.g)].forEach(m => { if (m) m.userData.people = true; });
}

// ----------------------------------------------------------------- the site
function buildSite() {
  const gf = floors[gi].f.outline;
  plane(300, 300, std('#ffffff', {map: FIN.grass, roughness: 1}), 4, X(gf[0] + gf[2] / 2), -0.12, Z(gf[1] + gf[3] / 2), site);
  // the street in front (beyond the outside places), its middle line, the pavement
  const zs = Math.min(...rooms.filter(r => r.out && r.f === gi).map(r => r.y), gf[1] - 10) - 7;
  plane(300, 12, finish('asphalt'), FIN.asphalt.userData.rep, X(gf[0] + gf[2] / 2), -0.06, Z(zs), site);
  const lines = [];
  for (let x = -140; x < 140; x += 6) lines.push([x, -0.05, Z(zs) - 0.08, x + 3, -0.04, Z(zs) + 0.08]);
  mesh(lines, std('#f2f2f2', {roughness: 0.6}), site, false);
  plane(gf[2] + 40, gf[1] - zs - 6, finish('paving'), FIN.paving.userData.rep, X(gf[0] + gf[2] / 2), -0.03, Z((zs + 6 + gf[1]) / 2), site);
  // the outside places of the ground floor, as the ground they are
  const P = {cars: [], carGlass: [], bays: []};
  rooms.filter(r => r.out && r.f === gi).forEach(r => {
    const k = FINISH[r.k] || 'paving';
    plane(r.w, r.d, finish(k), FIN[k].userData.rep, X(r.x + r.w / 2), 0.02, Z(r.y + r.d / 2), site);
    if (r.k === 'parking') parking(r, P);
  });
  cars(P, site);
  // trees along the street's edge
  const o = gf, trunks = [], crowns = [];
  for (let x = o[0] - 14; x < o[0] + o[2] + 14; x += 7.5) {
    trunks.push([X(x), 1.3, Z(zs + 6.6)]); crowns.push([X(x), 3.6, Z(zs + 6.6), rnd() * 3, 1 + rnd() * 0.3, 0.9 + rnd() * 0.2, 1 + rnd() * 0.3]);
  }
  inst(new THREE.CylinderGeometry(0.16, 0.24, 2.6, 8), M.bark, trunks, site);
  inst(new THREE.IcosahedronGeometry(1.7, 1), M.leaf, crowns, site);
}

// ------------------------------------------------------------ real look
const realOK = (D.clouds || []).length > 0;
function b64(s, T) { const b = atob(s), u = new Uint8Array(b.length); for (let i = 0; i < b.length; i++) u[i] = b.charCodeAt(i); return new T(u.buffer); }
function buildReal() {
  (D.clouds || []).forEach(c => {
    const r = rooms.find(q => q.n === c.room); if (!r || !c.n || !floors[r.f]) return;
    // the cloud's own axes (cm: across, deep from the camera, up) fitted
    // into the room's box on the plan
    const bw = Math.max(0.5, (c.box[2] - c.box[0]) / 100), bd = Math.max(0.5, (c.box[3] - c.box[1]) / 100);
    const s0 = Math.min(r.w / bw, r.d / bd), s1 = Math.min(r.w / bd, r.d / bw);
    const turn = s1 > s0 * 1.15, s = Math.max(0.3, Math.min(1.8, turn ? s1 : s0));
    const fw = (turn ? bd : bw) * s, fd = (turn ? bw : bd) * s;
    const ox = r.x + (r.w - fw) / 2, oz = r.y + (r.d - fd) / 2;
    const place = (px, py, pz, out, o) => {
      const a = (px - c.box[0]) / 100 * s, b = (py - c.box[1]) / 100 * s;
      out[o] = X(ox + (turn ? b : a)); out[o + 1] = 0.05 + pz / 100 * s; out[o + 2] = Z(oz + (turn ? fd - a : b));
    };
    let obj;
    if (c.g && c.photo) {
      // the 3D photo: the camera's own picture of the empty room laid over
      // its depth; a jump in depth (a desk's edge against the far wall)
      // is left open rather than stretched
      const gw = c.gw, gh = c.gh, gq = b64(c.g, Int16Array), n = gw * gh;
      const pos = new Float32Array(n * 3), uv = new Float32Array(n * 2), dist = new Float32Array(n);
      for (let k = 0; k < n; k++) {
        place(gq[3 * k], gq[3 * k + 1], gq[3 * k + 2], pos, 3 * k);
        uv[2 * k] = (k % gw) / (gw - 1); uv[2 * k + 1] = 1 - Math.floor(k / gw) / (gh - 1);
        dist[k] = Math.hypot(gq[3 * k] - c.eye[0], gq[3 * k + 1] - c.eye[1], gq[3 * k + 2] - c.eye[2]);
      }
      // two ways to join the grid: whole, for the camera's own place (where
      // a stretched joint lies along the line of sight and cannot be seen),
      // and cut at the jumps, for any other place
      const whole = [], cut = [];
      for (let j = 0; j < gh - 1; j++) for (let i = 0; i < gw - 1; i++) {
        const a = j * gw + i, b = a + 1, d = a + gw, e = d + 1;
        const lo = Math.min(dist[a], dist[b], dist[d], dist[e]), hi = Math.max(dist[a], dist[b], dist[d], dist[e]);
        whole.push(a, d, b, b, d, e);
        if (hi - lo <= 0.18 * lo + 15) cut.push(a, d, b, b, d, e);
      }
      const g = new THREE.BufferGeometry();
      g.setAttribute('position', new THREE.BufferAttribute(pos, 3)); g.setAttribute('uv', new THREE.BufferAttribute(uv, 2));
      g.setIndex(cut);
      g.userData = {whole, cut};
      const t = new THREE.TextureLoader().load('data:image/jpeg;base64,' + c.photo, () => invalidate(800));
      t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 4;
      // seen from outside it is cut to its room and the floor's cut height
      // (its far walls and ceiling would hang over the plan); seen through
      // the camera it is whole
      const xa = X(r.x), xb = X(r.x + r.w), za = Z(r.y), zb = Z(r.y + r.d);
      const clips = [floors[r.f].plane,
        new THREE.Plane(new THREE.Vector3(1, 0, 0), -Math.min(xa, xb)), new THREE.Plane(new THREE.Vector3(-1, 0, 0), Math.max(xa, xb)),
        new THREE.Plane(new THREE.Vector3(0, 0, 1), -Math.min(za, zb)), new THREE.Plane(new THREE.Vector3(0, 0, -1), Math.max(za, zb))];
      obj = new THREE.Mesh(g, new THREE.MeshBasicMaterial({map: t, side: THREE.DoubleSide, toneMapped: false, clippingPlanes: clips}));
      obj.userData.clips = clips;
      const eye = new Float32Array(3), ahead = new Float32Array(3);
      place(c.eye[0], c.eye[1], c.eye[2], eye, 0);
      const m = gq.length / 3, mid = (Math.floor(gh / 2) * gw + Math.floor(gw / 2)) % m;
      place(gq[3 * mid], gq[3 * mid + 1], gq[3 * mid + 2], ahead, 0);
      r._photo = {eye: [...eye], at: [...ahead], f: r.f, rough: !!c.rough};
    } else {
      const p = b64(c.p, Int16Array), k = b64(c.c, Uint8Array);
      const pos = new Float32Array(c.n * 3), col = new Float32Array(c.n * 3);
      for (let i = 0; i < c.n; i++) {
        place(p[3 * i], p[3 * i + 1], p[3 * i + 2], pos, 3 * i);
        col[3 * i] = k[3 * i] / 255; col[3 * i + 1] = k[3 * i + 1] / 255; col[3 * i + 2] = k[3 * i + 2] / 255;
      }
      const g = new THREE.BufferGeometry();
      g.setAttribute('position', new THREE.BufferAttribute(pos, 3)); g.setAttribute('color', new THREE.BufferAttribute(col, 3));
      obj = new THREE.Points(g, new THREE.PointsMaterial({size: 0.07, vertexColors: true, sizeAttenuation: true, toneMapped: false}));
    }
    obj.visible = false; obj.userData.real = true; floors[r.f].g.add(obj); real.push(obj);
    if (r._photo) r._photo.obj = obj;
  });
}
// "through the camera": stand where the camera hangs, look where it looks;
// only that room's 3D photo is drawn (the figures stand on the plan, which
// the photo matches only roughly; the count is on the card)
let eyeOn = null;
function throughCamera(r) {
  const P = r._photo; if (!P) return;
  view = 'floor'; cur = P.f; eyeOn = r; apply();
  const F = floors[P.f], y = F.g.position.y;
  F.g.children.forEach(o => { if (o !== P.obj) { o.userData.was = o.visible; o.visible = false; } });
  floors.forEach(G => { if (G !== F) G.g.visible = false; });     // apply() shows them again
  site.visible = false; card.style.display = 'none'; tip.style.display = 'none';
  if (P.obj) { P.obj.geometry.setIndex(P.obj.geometry.userData.whole); P.obj.material.clippingPlanes = []; P.obj.material.needsUpdate = true; }
  cam.fov = 64; cam.updateProjectionMatrix();
  ctl.target.set(P.at[0], P.at[1] + y, P.at[2]); cam.position.set(P.eye[0], P.eye[1] + y, P.eye[2]);
  ctl.minDistance = 0.5; ctl.update(); bar(); invalidate(1500);
}
function leaveCamera() {
  if (!eyeOn) return;
  const P = eyeOn._photo, F = floors[P.f];
  F.g.children.forEach(o => { if (o.userData.was !== undefined) { o.visible = o.userData.was; delete o.userData.was; } });
  if (P.obj) { P.obj.geometry.setIndex(P.obj.geometry.userData.cut); P.obj.material.clippingPlanes = P.obj.userData.clips; P.obj.material.needsUpdate = true; }
  eyeOn = null; cam.fov = 40; cam.updateProjectionMatrix(); ctl.minDistance = 4;
}

// -------------------------------------------------------------- the views
let view = D.start == null ? 'building' : 'floor', cur = D.start == null ? gi : Math.max(0, D.floors.findIndex(f => f.name === D.start));
let realOn = false, liveOn = true;
function apply() {
  floors.forEach(F => {
    // the building from outside: what stands above the ground; one floor:
    // it and those under it down to the ground floor (the basement alone)
    const show = (view === 'building' && F.i >= gi) || view === 'exploded' ||
      (view === 'floor' && F.i <= cur && (cur >= gi ? F.i >= gi : F.i === cur));
    F.g.visible = show;
    F.g.position.y = elev(F.i) + (view === 'exploded' ? (F.i - gi) * GAP : 0);
    const cut = (view === 'floor' && F.i === cur) || view === 'exploded';
    F.plane.constant = cut ? F.g.position.y + CUT : 1e5;
    if (F.roof) F.roof.visible = view === 'building';
    F.overlays.forEach(o => { o.material.opacity = liveOn ? (realOn ? 0.18 : 0.3) : 0.0; });
  });
  // the ground would hide the basement when the floors stand apart
  site.visible = view === 'building' || (view === 'floor' && cur >= gi);
  labels.forEach(t => {
    const F = t.userData.F;
    t.visible = F.g.visible && (view === 'floor' ? F.i === cur : t.userData.waste);
  });
  // the 3D photos on the floor shown (or every floor, standing apart)
  real.forEach(p => { p.visible = realOn && Q.clouds && p.parent.visible &&
    (view === 'exploded' || (view === 'floor' && p.parent === floors[cur].g)); });
  frame(); bar(); shadowsDirty();
}
function bounds() {
  let x0 = 0, z0 = 0, x1 = mx, z1 = mz;
  if (view === 'floor') rooms.forEach(r => { if (r.f === cur && !r.out) { x0 = Math.min(x0, r.x); z0 = Math.min(z0, r.y); x1 = Math.max(x1, r.x + r.w); z1 = Math.max(z1, r.y + r.d); } });
  return [X((x0 + x1) / 2), Z((z0 + z1) / 2), x1 - x0, z1 - z0];
}
function fit(ext) {
  // how far back the camera stands for `ext` metres to fill the narrower
  // of its two angles (a phone held upright is narrow)
  const v = THREE.MathUtils.degToRad(cam.fov), a = wrap.clientWidth / wrap.clientHeight;
  const h = 2 * Math.atan(Math.tan(v / 2) * a);
  return (ext / 2) / Math.tan(Math.min(v, h) / 2);
}
const _d = new THREE.Vector3();
function look(tx, ty, tz, dir, dist) {
  ctl.target.set(tx, ty, tz); _d.set(dir[0], dir[1], dir[2]).normalize().multiplyScalar(dist);
  cam.position.set(tx + _d.x, ty + _d.y, tz + _d.z); ctl.update(); invalidate(1200);
}
function frame() {
  const b = bounds(), diag = Math.hypot(b[2], b[3]);
  // 2 Dec (Shamroze: "whole building thek nai chal ri"): the building's height
  // was left out of its framing, so four floors and the near corner spilled
  // out of the frame and the roof filled the screen. Its height counts now,
  // with a margin, and the camera aims at its middle.
  if (view === 'building') { const tall = floors.length * H;
    look(b[0], tall * 0.45, b[1], [-0.55, 0.42, -0.75], fit(Math.hypot(diag, tall) * 1.3)); }
  else if (view === 'exploded') { const top = (floors.length - 1) * (H + GAP);
    look(b[0], top / 2 - gi * (H + GAP), b[1], [-0.55, 0.38, -0.75], fit(Math.max(diag, top) * 1.4)); }
  else look(b[0], elev(cur), b[1], [-0.22, 0.85, -0.6], fit(diag * 0.92));
}
function top() {
  // straight down, the front at the bottom: the width across the screen,
  // the depth up it
  const b = bounds(), y = view === 'floor' ? elev(cur) : 0;
  const v = THREE.MathUtils.degToRad(cam.fov), a = wrap.clientWidth / wrap.clientHeight;
  const h = 2 * Math.atan(Math.tan(v / 2) * a);
  const dist = 1.08 * Math.max((b[3] / 2) / Math.tan(v / 2), (b[2] / 2) / Math.tan(h / 2));
  look(b[0], y, b[1], [0, 1, -0.001], dist);
}
const barEl = document.getElementById('bar');
function btn(text, on, fn, cls) { const b = document.createElement('button'); b.textContent = text; b.className = (on ? 'on ' : '') + (cls || ''); b.onclick = fn; barEl.appendChild(b); return b; }
function bar() {
  barEl.innerHTML = '';
  const go = (fn) => () => { leaveCamera(); fn(); };
  if (eyeOn) btn('← Back', true, go(() => apply()));
  btn('Building', view === 'building' && !eyeOn, go(() => { view = 'building'; apply(); }));
  btn('Exploded', view === 'exploded', go(() => { view = 'exploded'; apply(); }));
  D.floors.forEach((f, i) => btn({Basement: 'Basement', 'Ground floor': 'Ground', 'First floor': '1st floor', 'Cafe floor': 'Cafe & mosque'}[f.name] || f.name,
    view === 'floor' && cur === i && !eyeOn, go(() => { view = 'floor'; cur = i; apply(); })));
  const sp = document.createElement('span'); sp.className = 'sp'; barEl.appendChild(sp);
  btn('Plan', false, go(() => { apply(); top(); }));
  btn('Live colours', liveOn, go(() => { liveOn = !liveOn; apply(); }));
  if (realOK && Q.clouds) btn('Real look', realOn, go(() => { realOn = !realOn; apply(); }));
  btn('Quality: ' + (qpick === 'auto' ? 'Auto (' + level + ')' : level), false, go(() => {
    const order = ['auto', 'high', 'medium', 'low']; setQuality(order[(order.indexOf(qpick) + 1) % order.length]); }));
  if (coarse) btn(ctl.enabled ? 'Done' : 'Turn & zoom', ctl.enabled, () => {
    ctl.enabled = !ctl.enabled; ctl.enableZoom = ctl.enabled; cv.style.touchAction = ctl.enabled ? 'none' : 'pan-y'; bar(); });
}
function setQuality(p) {
  qpick = p; level = p === 'auto' ? autoLevel : p; Q = QP[level];
  try { localStorage.setItem('ec.twin.q', p); } catch (e) {}
  DR.scale = 1; R.setPixelRatio(basePR());
  R.shadowMap.enabled = Q.sh; R.shadowMap.type = Q.soft ? THREE.PCFSoftShadowMap : THREE.PCFShadowMap;
  sun.castShadow = Q.sh;
  if (sun.shadow.mapSize.x !== Q.size) { sun.shadow.mapSize.set(Q.size, Q.size); if (sun.shadow.map) { sun.shadow.map.dispose(); sun.shadow.map = null; } }
  scene.traverse(o => { if (o.material) [].concat(o.material).forEach(m => { m.needsUpdate = true; }); });
  apply();
}

// ------------------------------------------------------- tap for a room
const tip = document.getElementById('tip'), card = document.getElementById('card');
const ray = new THREE.Raycaster(), m2 = new THREE.Vector2();
function hit(ev) {
  const b = cv.getBoundingClientRect();
  m2.x = ((ev.clientX - b.left) / b.width) * 2 - 1; m2.y = -((ev.clientY - b.top) / b.height) * 2 + 1;
  ray.setFromCamera(m2, cam);
  const h = ray.intersectObjects(pick.filter(o => o.visible && o.parent.visible), false)[0];
  return h ? h.object.userData : null;
}
const esc = (t) => { const d = document.createElement('div'); d.textContent = t == null ? '' : String(t); return d.innerHTML; };
function lines(r) {
  const ppl = r.p == null ? 'not known' : (r.p === 0 ? 'nobody in' : r.p + (r.p === 1 ? ' person' : ' people') + ' counted');
  const ac = r.seen === 'none' ? 'no AC' : (r.ac === 'on' ? 'AC running' + (r.u ? ' (' + r.u + ' unit' + (r.u === 1 ? '' : 's') + ')' : '') :
    (r.ac === 'off' ? 'AC off' : (r.seen === 'hidden' ? 'AC: no camera sees it' : 'AC not read')));
  return [ppl, r.out ? '' : ac].filter(Boolean).join(' &middot; ');
}
cv.addEventListener('pointermove', ev => {
  const r = eyeOn ? null : hit(ev); if (!r) { tip.style.display = 'none'; return; }
  tip.innerHTML = '<b>' + esc(r.n) + '</b><br>' + lines(r) + (r.waste ? '<br><b style="color:' + C.waste + '">AC on, nobody in</b>' : '') +
    '<br><span class="mut">' + esc(r.id) + ' &middot; tap for more</span>';
  const b = wrap.getBoundingClientRect(); tip.style.display = 'block';
  tip.style.left = Math.min(b.width - 260, ev.clientX - b.left + 14) + 'px'; tip.style.top = (ev.clientY - b.top + 14) + 'px';
});
cv.addEventListener('pointerleave', () => { tip.style.display = 'none'; });
let downAt = null;
cv.addEventListener('pointerdown', ev => { downAt = [ev.clientX, ev.clientY]; });
cv.addEventListener('pointerup', ev => {
  if (eyeOn || !downAt || Math.hypot(ev.clientX - downAt[0], ev.clientY - downAt[1]) > 6) return;
  const r = hit(ev); if (!r) { card.style.display = 'none'; return; }
  card.innerHTML = '<span class="x" id="cx">&times;</span><b>' + esc(r.n) + '</b><br>' + lines(r) +
    (r.waste ? '<br><b style="color:' + C.waste + '">AC on, nobody in</b>' : '') +
    (r.since ? '<br><span class="mut">since ' + esc(r.since) + '</span>' : '') +
    '<br><span class="mut">' + esc(r.id) + ' &middot; ' + esc(D.floors[r.f].name) + ' &middot; ' + r.w.toFixed(1) + ' &times; ' + r.d.toFixed(1) +
    ' m<br>' + (r.src === 'cameras' ? 'size from the cameras, not measured' : 'measured (' + esc(r.src) + ')') + '</span>';
  if (r._photo && realOn && Q.clouds) {
    const a = document.createElement('a'); a.href = '#'; a.innerHTML = 'See it through the camera &rarr;' +
      (r._photo.rough ? ' <span class="mut">(placed roughly)</span>' : '');
    a.onclick = (e) => { e.preventDefault(); card.style.display = 'none'; throughCamera(r); };
    card.appendChild(document.createElement('br')); card.appendChild(a);
  }
  if (r.q) { const a = document.createElement('a'); a.href = r.q; a.target = '_top'; a.innerHTML = 'Open this room &rarr;';
    card.appendChild(document.createElement('br')); card.appendChild(a); }
  card.style.display = 'block';
  document.getElementById('cx').onclick = () => { card.style.display = 'none'; };
});

// --------------------------------------------- drawing only when needed
let dirtyUntil = 0, shadowSig = '';
function invalidate(ms) { dirtyUntil = Math.max(dirtyUntil, performance.now() + (ms || 600)); }
function shadowsDirty() { shadowSig = ''; }
['pointerdown', 'pointerup', 'wheel', 'touchstart', 'touchend', 'click'].forEach(e => wrap.addEventListener(e, () => invalidate(1500), {passive: true, capture: true}));
wrap.addEventListener('pointermove', () => invalidate(400), {passive: true, capture: true});
ctl.addEventListener('change', () => invalidate(300));
document.addEventListener('visibilitychange', () => { if (!document.hidden) invalidate(1500); });
// 30 Nov (Shamroze on his phone: the 3D "nazar nahi aa raha"): the frame is
// sized again whenever its box changes (a phone's page settles after the
// scene was framed), framed again while nobody has turned it yet, and drawn
// again when it scrolls back into sight
let moved = false;
['pointerdown', 'wheel', 'touchstart'].forEach(e => cv.addEventListener(e, () => { moved = true; }, {passive: true}));
let lastW = 0, lastH = 0;
function resize() {
  const w = wrap.clientWidth, h = wrap.clientHeight;
  if (!w || !h || (w === lastW && h === lastH)) { invalidate(600); return; }
  lastW = w; lastH = h;
  R.setSize(w, h); cam.aspect = w / h; cam.updateProjectionMatrix();
  if (!moved && !eyeOn) frame();
  invalidate(1200);
}
window.addEventListener('resize', resize);
if (window.ResizeObserver) new ResizeObserver(resize).observe(wrap);
if (window.IntersectionObserver) new IntersectionObserver(es => { if (es.some(x => x.isIntersecting)) invalidate(1200); }).observe(wrap);

floors.forEach(buildFloor);
buildSite();
buildReal();
apply();
document.getElementById('load').style.display = 'none';
let last = performance.now(), lastPulse = 0;
(function loop(now) {
  requestAnimationFrame(loop);
  if (document.hidden) return;
  const pulsing = Q.pulse && pulses.length && now - lastPulse > Q.pulse;
  if (now > dirtyUntil && !pulsing) { last = now; return; }
  if (pulsing) { lastPulse = now; const k = 0.5 + 0.5 * Math.sin(now / 260);
    pulses.forEach(m => { if (m.isMeshBasicMaterial) m.opacity = (liveOn ? 0.18 : 0) + 0.32 * k; else m.emissiveIntensity = 0.6 + 1.2 * k; }); }
  const sig = floors.map(F => (F.g.visible ? 1 : 0) + ':' + F.g.position.y + ':' + F.plane.constant).join(',') + Q.sh;
  if (sig !== shadowSig) { shadowSig = sig; R.shadowMap.needsUpdate = true; }
  ctl.update(); R.render(scene, cam);
  // a slow frame lowers the resolution a little; a fast one raises it back
  const dt = now - last; last = now;
  if (now <= dirtyUntil) { DR.frames.push([now, dt]); while (DR.frames.length && now - DR.frames[0][0] > 1500) DR.frames.shift(); }
  if (now - DR.lastEval > 1000 && DR.frames.length > 8) {
    DR.lastEval = now;
    const span = (DR.frames[DR.frames.length - 1][0] - DR.frames[0][0]) / 1000, fps = (DR.frames.length - 1) / Math.max(span, 1e-3);
    // 30 Nov: a new pixel ratio resizes the canvas, which wipes it -- draw
    // again, or a phone (slow, so often adjusted) is left with a blank canvas
    if (fps < target * 0.8 && DR.scale > 0.55) { DR.scale = Math.max(0.55, DR.scale * 0.87); R.setPixelRatio(basePR() * DR.scale); DR.lastAdj = now; invalidate(300); }
    else if (fps > target * 1.15 && DR.scale < 1 && now - DR.lastAdj > 2500) { DR.scale = Math.min(1, DR.scale * 1.07); R.setPixelRatio(basePR() * DR.scale); DR.lastAdj = now; invalidate(300); }
  }
})(performance.now());
window.__twin = {floors: floors.length, rooms: rooms.length, level: () => level, view: () => view,
  calls: () => R.info.render.calls, tris: () => R.info.render.triangles,
  shadows: (on) => { sun.castShadow = on; R.shadowMap.needsUpdate = true; invalidate(800); },
  dbg: () => ({scene, sun, R, cam, floors, invalidate})};
