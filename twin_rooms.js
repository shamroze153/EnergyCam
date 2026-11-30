// EnergyCam: 140-H's Reception and Board Room as they are (twin_rooms.py).
// Shamroze, 30 Nov 2026, with his FM-Twin of 141-C: "mujhe exact bilkul isi
// tarah ka chahiye ... nakli cheezen nahi, asli cheezen". Every piece below
// is placed by eye from the rooms' own cameras (nvr1 ch11, ch16, ch24);
// sizes are the plan's, not yet measured. Numbers and shapes only.
import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { RoundedBoxGeometry } from 'three/addons/geometries/RoundedBoxGeometry.js';

const D = __DATA__;
const wrap = document.getElementById('wrap'), side = document.getElementById('side');
const coarse = matchMedia('(pointer: coarse)').matches;
const phone = (coarse || /Android|iPhone|iPod|Mobile/i.test(navigator.userAgent)) && Math.min(screen.width, screen.height) < 600;
const H = 2.9;          // wall height, m

// ------------------------------------------------------------ renderer
let R;
try { R = new THREE.WebGLRenderer({antialias: !phone, powerPreference: 'high-performance'}); }
catch (e) { document.getElementById('err').style.display = 'flex'; throw e; }
R.setPixelRatio(Math.min(window.devicePixelRatio || 1, phone ? 1.25 : 1.75));
R.setSize(wrap.clientWidth, wrap.clientHeight);
R.outputColorSpace = THREE.SRGBColorSpace;
R.toneMapping = THREE.ACESFilmicToneMapping; R.toneMappingExposure = 1.0;
R.shadowMap.enabled = !phone; R.shadowMap.type = THREE.PCFSoftShadowMap; R.shadowMap.autoUpdate = false;
wrap.insertBefore(R.domElement, wrap.firstChild);
const cv = R.domElement;
const scene = new THREE.Scene();
scene.background = new THREE.Color(0x0d1117);
const cam = new THREE.PerspectiveCamera(42, wrap.clientWidth / wrap.clientHeight, 0.1, 200);
const ctl = new OrbitControls(cam, cv);
ctl.enableDamping = true; ctl.dampingFactor = 0.08; ctl.maxPolarAngle = Math.PI * 0.47;
ctl.minDistance = 2; ctl.maxDistance = 40;
scene.add(new THREE.HemisphereLight(0xf4f6ff, 0x3a3328, 0.85));
const key = new THREE.DirectionalLight(0xfff3e2, 1.15);
key.position.set(-6, 14, -8); key.castShadow = !phone;
key.shadow.mapSize.set(2048, 2048);
Object.assign(key.shadow.camera, {left: -12, right: 12, top: 12, bottom: -12, near: 1, far: 40});
key.shadow.bias = -0.0004;
scene.add(key);

// -------------------------------------------------------------- textures
function tex(w, h, draw, rep) {
  const c = document.createElement('canvas'); c.width = w; c.height = h;
  draw(c.getContext('2d'), w, h);
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace;
  t.anisotropy = 4;
  if (rep) { t.wrapS = t.wrapT = THREE.RepeatWrapping; t.repeat.set(rep[0], rep[1]); }
  return t;
}
function rnd(s) { return () => { s = (s * 16807) % 2147483647; return s / 2147483647; }; }
const T = {
  // white porcelain floor, large tiles
  tiles: tex(512, 512, (g, w, h) => { g.fillStyle = '#e9e9e6'; g.fillRect(0, 0, w, h);
    const r = rnd(7); for (let i = 0; i < 900; i++) { g.fillStyle = 'rgba(0,0,0,' + (r() * 0.025) + ')'; g.fillRect(r() * w, r() * h, 3, 3); }
    g.strokeStyle = '#cfcfcb'; g.lineWidth = 3; g.strokeRect(0, 0, w, h); }, [1, 1]),
  // grey carpet tiles, laid quarter-turned
  carpet: tex(256, 256, (g, w, h) => { const r = rnd(3);
    for (let y = 0; y < 2; y++) for (let x = 0; x < 2; x++) { g.fillStyle = (x + y) % 2 ? '#7c7f84' : '#86898e'; g.fillRect(x * w / 2, y * h / 2, w / 2, h / 2);
      for (let i = 0; i < 60; i++) { g.strokeStyle = 'rgba(40,40,45,.18)'; g.beginPath(); const a = (x + y) % 2;
        const p = r() * w / 2; if (a) { g.moveTo(x * w / 2 + p, y * h / 2); g.lineTo(x * w / 2 + p, (y + 1) * h / 2); } else { g.moveTo(x * w / 2, y * h / 2 + p); g.lineTo((x + 1) * w / 2, y * h / 2 + p); } g.stroke(); } } }, [1, 1]),
  // the blue mosaic: lace patterns on indigo squares
  mosaic: tex(512, 1024, (g, w, h) => { const r = rnd(11), s = 64;
    for (let y = 0; y < h; y += s) for (let x = 0; x < w; x += s) {
      const v = r(); g.fillStyle = v < 0.45 ? '#1d3f7a' : v < 0.75 ? '#2c5ea8' : v < 0.9 ? '#c9d6ea' : '#0f2550';
      g.fillRect(x + 1, y + 1, s - 2, s - 2);
      g.strokeStyle = v < 0.9 ? 'rgba(235,242,255,.75)' : 'rgba(20,50,110,.7)'; g.lineWidth = 2;
      const k = 2 + Math.floor(r() * 3);
      for (let i = 0; i < k; i++) { g.beginPath(); g.arc(x + s / 2, y + s / 2, 6 + i * 8, 0, Math.PI * 2); g.stroke(); }
      for (let i = 0; i < 6; i++) { const a = i * Math.PI / 3; g.beginPath(); g.arc(x + s / 2 + Math.cos(a) * 16, y + s / 2 + Math.sin(a) * 16, 7, 0, Math.PI * 2); g.stroke(); } } }),
  // rust-red plaster strips beside it
  rust: tex(256, 512, (g, w, h) => { g.fillStyle = '#8e4630'; g.fillRect(0, 0, w, h); const r = rnd(5);
    for (let i = 0; i < 4000; i++) { const c = 100 + r() * 60; g.fillStyle = 'rgba(' + (c + 40) + ',' + (c * 0.45) + ',' + (c * 0.3) + ',.35)'; g.fillRect(r() * w, r() * h, 2 + r() * 3, 2 + r() * 3); } }),
  // whitewashed oak, the counter and the low table
  oak: tex(512, 256, (g, w, h) => { g.fillStyle = '#d9d2c3'; g.fillRect(0, 0, w, h); const r = rnd(9);
    for (let i = 0; i < 70; i++) { g.strokeStyle = 'rgba(120,105,80,' + (0.08 + r() * 0.14) + ')'; g.lineWidth = 1 + r() * 2; g.beginPath();
      const y0 = r() * h; g.moveTo(0, y0); for (let x = 0; x <= w; x += 32) g.lineTo(x, y0 + Math.sin(x / 60 + i) * 6 + (r() - 0.5) * 3); g.stroke(); } }, [1, 1]),
  // the white jali panel: rows of circles
  jali: tex(256, 512, (g, w, h) => { g.fillStyle = '#efeeea'; g.fillRect(0, 0, w, h); g.strokeStyle = '#c9c7c0'; g.lineWidth = 3;
    for (let y = 16; y < h; y += 32) for (let x = (y / 32 % 2) * 16 + 16; x < w; x += 32) { g.beginPath(); g.arc(x, y, 11, 0, Math.PI * 2); g.stroke(); } }),
  // the rug, sand with a loose weave
  rug: tex(256, 256, (g, w, h) => { g.fillStyle = '#b9ab92'; g.fillRect(0, 0, w, h); const r = rnd(13);
    for (let i = 0; i < 1500; i++) { g.strokeStyle = 'rgba(90,75,55,' + r() * 0.25 + ')'; g.beginPath(); const x = r() * w, y = r() * h; g.moveTo(x, y); g.lineTo(x + 6, y + (r() - 0.5) * 4); g.stroke(); } }),
  // the garden through the board room's glass
  garden: tex(512, 256, (g, w, h) => { const gr = g.createLinearGradient(0, 0, 0, h); gr.addColorStop(0, '#9fb7c9'); gr.addColorStop(0.45, '#6f8f5c'); gr.addColorStop(1, '#3b5a2c');
    g.fillStyle = gr; g.fillRect(0, 0, w, h); const r = rnd(21);
    for (let i = 0; i < 80; i++) { g.fillStyle = 'rgba(' + (40 + r() * 40) + ',' + (90 + r() * 60) + ',' + (40 + r() * 30) + ',.8)'; g.beginPath(); g.arc(r() * w, h * 0.45 + r() * h * 0.5, 8 + r() * 22, 0, Math.PI * 2); g.fill(); } }),
  // a TV screen: dark, a faint picture
  screen: tex(256, 144, (g, w, h) => { const gr = g.createLinearGradient(0, 0, w, h); gr.addColorStop(0, '#1b2a44'); gr.addColorStop(1, '#0b0f18');
    g.fillStyle = gr; g.fillRect(0, 0, w, h); g.fillStyle = 'rgba(120,160,230,.25)'; g.fillRect(20, 30, 90, 60); g.fillRect(130, 50, 100, 40); }),
};
function logo(text, color, w, h) {
  return tex(1024, 256, (g, W, Hh) => { g.clearRect(0, 0, W, Hh); g.fillStyle = color;
    g.font = '700 150px Inter, Segoe UI, Arial, sans-serif'; g.textBaseline = 'middle';
    // the mark: three linked dots
    g.beginPath(); g.arc(60, 60, 22, 0, Math.PI * 2); g.arc(60, 190, 22, 0, Math.PI * 2); g.arc(120, 130, 26, 0, Math.PI * 2); g.fill();
    g.lineWidth = 16; g.strokeStyle = color; g.beginPath(); g.moveTo(60, 60); g.lineTo(120, 130); g.lineTo(60, 190); g.stroke();
    g.fillText(text, 170, 140); });
}

// ------------------------------------------------------------ materials
const M = {
  wall: new THREE.MeshStandardMaterial({color: 0xeeeeea, roughness: 0.92}),
  beige: new THREE.MeshStandardMaterial({color: 0xdcd3c4, roughness: 0.9}),
  orange: new THREE.MeshStandardMaterial({color: 0xc65a35, roughness: 0.85}),
  floor: new THREE.MeshStandardMaterial({map: T.tiles, roughness: 0.35, metalness: 0.02}),
  carpet: new THREE.MeshStandardMaterial({map: T.carpet, roughness: 1}),
  mosaic: new THREE.MeshStandardMaterial({map: T.mosaic, roughness: 0.55, emissive: 0x0a1a38, emissiveIntensity: 0.35}),
  rust: new THREE.MeshStandardMaterial({map: T.rust, roughness: 1}),
  oak: new THREE.MeshStandardMaterial({map: T.oak, roughness: 0.7}),
  jali: new THREE.MeshStandardMaterial({map: T.jali, roughness: 0.9}),
  rug: new THREE.MeshStandardMaterial({map: T.rug, roughness: 1}),
  sofa: new THREE.MeshStandardMaterial({color: 0xf1f0ec, roughness: 0.95}),
  blue: new THREE.MeshStandardMaterial({color: 0x24427a, roughness: 0.95}),
  dark: new THREE.MeshStandardMaterial({color: 0x2e3135, roughness: 0.6, metalness: 0.1}),
  black: new THREE.MeshStandardMaterial({color: 0x15171a, roughness: 0.4, metalness: 0.3}),
  chrome: new THREE.MeshStandardMaterial({color: 0xc9ccd1, roughness: 0.25, metalness: 0.9}),
  white: new THREE.MeshStandardMaterial({color: 0xf6f6f4, roughness: 0.5}),
  chairOrange: new THREE.MeshStandardMaterial({color: 0xe0661f, roughness: 0.8}),
  glass: new THREE.MeshPhysicalMaterial({color: 0xcfe3ee, roughness: 0.05, transmission: 0.0, transparent: true, opacity: 0.18, metalness: 0}),
  frame: new THREE.MeshStandardMaterial({color: 0xb8bec6, roughness: 0.4, metalness: 0.6}),
  screen: new THREE.MeshBasicMaterial({map: T.screen}),
  garden: new THREE.MeshBasicMaterial({map: T.garden}),
  leaf: new THREE.MeshStandardMaterial({color: 0x4f8a4b, roughness: 0.9}),
  shelfLight: new THREE.MeshStandardMaterial({color: 0xffffff, emissive: 0xdde8ff, emissiveIntensity: 0.9}),
};

// ------------------------------------------------------------- helpers
const root = new THREE.Group(); scene.add(root);
const picks = [], glows = [];
function box(w, h, d, mat, x, y, z, parent, round) {
  const g = round ? new RoundedBoxGeometry(w, h, d, 3, round) : new THREE.BoxGeometry(w, h, d);
  const m = new THREE.Mesh(g, mat); m.position.set(x, y, z);
  m.castShadow = m.receiveShadow = true; (parent || root).add(m); return m;
}
function cyl(r1, r2, h, mat, x, y, z, parent, seg) {
  const m = new THREE.Mesh(new THREE.CylinderGeometry(r1, r2, h, seg || 20), mat);
  m.position.set(x, y, z); m.castShadow = m.receiveShadow = true; (parent || root).add(m); return m;
}
function plane(w, h, mat, x, y, z, ry, parent) {
  const m = new THREE.Mesh(new THREE.PlaneGeometry(w, h), mat); m.position.set(x, y, z);
  m.rotation.y = ry || 0; m.receiveShadow = true; (parent || root).add(m); return m;
}
// a glowing marker on an asset (his "click any glowing asset")
const haloTex = tex(128, 128, (g, w) => { const gr = g.createRadialGradient(w / 2, w / 2, 0, w / 2, w / 2, w / 2);
  gr.addColorStop(0, 'rgba(255,255,255,1)'); gr.addColorStop(0.35, 'rgba(255,255,255,.55)'); gr.addColorStop(1, 'rgba(255,255,255,0)');
  g.fillStyle = gr; g.fillRect(0, 0, w, w); });
function halo(x, y, z, color, size, parent) {
  const s = new THREE.Sprite(new THREE.SpriteMaterial({map: haloTex, color, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending}));
  s.position.set(x, y, z); s.scale.set(size, size, 1); (parent || root).add(s); glows.push(s); return s;
}
function asset(obj, room, key) {
  const a = room.assets.find(t => t.key === key);
  if (!a) return;
  (obj.isGroup ? obj.children : [obj]).forEach(o => { o.userData.asset = a.id; picks.push(o); });
  obj.userData.asset = a.id;
}
function glassWall(len, x, z, ry, parent, doorFrom, doorTo) {
  const g = new THREE.Group(); g.position.set(x, 0, z); g.rotation.y = ry || 0; (parent || root).add(g);
  plane(len, H, M.glass, len / 2, H / 2, 0, 0, g).castShadow = false;
  box(len, 0.05, 0.06, M.frame, len / 2, H - 0.03, 0, g); box(len, 0.05, 0.06, M.frame, len / 2, 0.03, 0, g);
  for (let p = 0; p <= len + 1e-6; p += Math.max(0.9, len / Math.round(len / 1.1))) box(0.05, H, 0.06, M.frame, Math.min(p, len), H / 2, 0, g);
  if (doorFrom != null) { box(doorTo - doorFrom, 0.08, 0.07, M.frame, (doorFrom + doorTo) / 2, 2.25, 0, g); }
  return g;
}
function wall(len, x, z, ry, mat, parent, h) {
  const m = box(len, h || H, 0.12, mat || M.wall, 0, (h || H) / 2, 0, parent);
  const g = new THREE.Group(); g.position.set(x, 0, z); g.rotation.y = ry || 0; m.position.set(len / 2, (h || H) / 2, 0);
  g.add(m); (parent || root).add(g); return g;
}
function sofa(len, x, z, ry, parent, cushions) {
  const g = new THREE.Group(); g.position.set(x, 0, z); g.rotation.y = ry || 0; (parent || root).add(g);
  box(len, 0.12, 0.9, M.sofa, 0, 0.08, 0, g, 0.03);
  box(len, 0.3, 0.86, M.sofa, 0, 0.3, 0.02, g, 0.06);
  box(len, 0.42, 0.22, M.sofa, 0, 0.62, -0.34, g, 0.08);
  box(0.2, 0.55, 0.9, M.sofa, -len / 2 + 0.1, 0.42, 0, g, 0.06);
  box(0.2, 0.55, 0.9, M.sofa, len / 2 - 0.1, 0.42, 0, g, 0.06);
  for (let i = 0; i < (cushions || 0); i++) {
    const c = box(0.42, 0.42, 0.14, M.blue, -len / 2 + 0.45 + i * (len - 0.9) / Math.max(1, cushions - 1), 0.66, -0.18, g, 0.06);
    c.rotation.x = -0.25; c.rotation.z = (i % 2 ? 0.12 : -0.1);
  }
  return g;
}
function officeChair(x, z, ry, parent, seat, back) {
  const g = new THREE.Group(); g.position.set(x, 0, z); g.rotation.y = ry || 0; (parent || root).add(g);
  cyl(0.03, 0.03, 0.4, M.chrome, 0, 0.25, 0, g);
  for (let i = 0; i < 5; i++) { const a = i * Math.PI * 2 / 5; const l = box(0.3, 0.03, 0.04, M.black, Math.cos(a) * 0.15, 0.05, Math.sin(a) * 0.15, g); l.rotation.y = -a; }
  box(0.5, 0.08, 0.48, seat, 0, 0.47, 0, g, 0.03);
  const b = box(0.48, 0.62, 0.06, back, 0, 0.86, 0.24, g, 0.03); b.rotation.x = 0.12;
  box(0.36, 0.14, 0.05, seat, 0, 1.12, 0.28, g, 0.02);
  return g;
}
function person(x, z, sitting, parent) {
  const g = new THREE.Group(); g.position.set(x, 0, z); (parent || root).add(g);
  const cloth = new THREE.MeshStandardMaterial({color: 0x34495e, roughness: 0.9});
  if (sitting) { box(0.36, 0.5, 0.26, cloth, 0, 0.82, 0.05, g, 0.08); cyl(0.11, 0.11, 0.22, new THREE.MeshStandardMaterial({color: 0xc99b7a}), 0, 1.2, 0.05, g); }
  else { box(0.36, 0.7, 0.24, cloth, 0, 1.15, 0, g, 0.08); box(0.3, 0.8, 0.2, cloth, 0, 0.4, 0, g, 0.06); cyl(0.11, 0.11, 0.22, new THREE.MeshStandardMaterial({color: 0xc99b7a}), 0, 1.65, 0, g); }
  return g;
}

// ------------------------------------------------------------ the rooms
const cx = 13.4, cz = 5.3;     // the two rooms' middle on the plan
const rooms = {}, groups = {};
function roomGroup(r) {
  const g = new THREE.Group(); g.position.set(r.x - cx, 0, r.z - cz); root.add(g); groups[r.name] = g; rooms[r.name] = r; return g;
}
function downlights(r, g, n, cols, key) {
  const rows = Math.ceil(n / cols), grp = new THREE.Group(); g.add(grp);
  for (let i = 0; i < n; i++) { const c = i % cols, w = Math.floor(i / cols);
    const x = r.w * (c + 0.5) / cols, z = r.d * (w + 0.5) / rows;
    cyl(0.07, 0.07, 0.02, M.shelfLight, x, H - 0.01, z, grp); halo(x, H - 0.05, z, 0xfff6e0, 0.55, grp); }
  asset(grp, r, key);
}
for (const r of D.rooms) {
  const g = roomGroup(r);
  const floorMat = r.kind === 'boardroom' ? M.carpet.clone() : M.floor.clone();
  floorMat.map = floorMat.map.clone(); floorMat.map.needsUpdate = true;
  floorMat.map.repeat.set(r.w / (r.kind === 'boardroom' ? 1.0 : 0.8), r.d / (r.kind === 'boardroom' ? 1.0 : 0.8));
  const f = plane(r.w, r.d, floorMat, r.w / 2, 0, r.d / 2, 0, g); f.rotation.x = -Math.PI / 2;
  f.userData.room = r.name; picks.push(f);
  if (r.kind === 'reception') {
    buildReception(r, g);
    // seen from the glass, as ch11 sees it, the lounge is on the left: the
    // room is built lounge-first along x and mirrored into place
    g.scale.x = -1; g.position.x += r.w;
  } else buildBoard(r, g);
}

function buildReception(r, g) {
  // Laid out from both cameras (30 Nov): ch16 looks along the room from the
  // stair end, ch11 across it from the glass. Local x runs the room's
  // length (0: the lounge end, w: the stair end), z its depth (0: the glass
  // facade, d: the feature wall behind the counter).
  // the glass facade along the front, its sliding doors and their operator
  glassWall(r.w, 0, 0, 0, g, 2.3, 4.4);
  const op = box(2.3, 0.16, 0.14, M.frame, 3.35, 2.45, 0.08, g); asset(op, r, 'DR-01');
  halo(3.35, 2.3, 0.2, 0xfff6e0, 0.5, g);
  // the feature wall behind the counter: rust strip, blue mosaic, rust strip
  wall(r.w, 0, r.d, 0, M.wall, g);
  plane(0.75, H, M.rust, 1.9, H / 2, r.d - 0.07, Math.PI, g);
  plane(2.5, H, M.mosaic, 3.52, H / 2, r.d - 0.07, Math.PI, g);
  plane(0.75, H, M.rust, 5.15, H / 2, r.d - 0.07, Math.PI, g);
  // the oak counter, parallel to the feature wall, its return toward the stairs
  const counter = new THREE.Group(); g.add(counter);
  box(2.7, 1.05, 0.55, M.oak, 3.3, 0.525, r.d - 1.55, counter, 0.02);
  box(2.8, 0.04, 0.72, M.oak, 3.3, 1.07, r.d - 1.5, counter);
  box(0.55, 1.05, 1.05, M.oak, 4.92, 0.525, r.d - 1.05, counter, 0.02);
  box(2.7, 0.07, 0.07, M.blue, 3.3, 0.035, r.d - 1.84, counter);
  officeChair(3.6, r.d - 0.85, 0, g, M.white, M.white);
  const lap = new THREE.Group(); g.add(lap);
  box(0.34, 0.02, 0.24, M.black, 3.4, 1.1, r.d - 1.45, lap);
  const sc = box(0.34, 0.22, 0.015, M.black, 3.4, 1.21, r.d - 1.33, lap); sc.rotation.x = 0.25;
  box(0.5, 0.03, 0.2, M.black, 4.3, 1.1, r.d - 1.6, lap);      // the keyboard
  asset(lap, r, 'PC-01'); halo(3.4, 1.25, r.d - 1.4, 0xfff6e0, 0.5, g);
  // the lounge end: the orange wall with the TV (glass side), the tower AC,
  // the white wall with the big disrupt.com, the L-sofa, ottoman, rug, table
  wall(r.d, 0, r.d, Math.PI / 2, M.wall, g);
  plane(2.4, H, M.orange, 0.07, H / 2, 1.25, Math.PI / 2, g);
  const tv = new THREE.Group(); g.add(tv);
  box(0.06, 0.72, 1.24, M.black, 0.1, 1.7, 1.25, tv);
  plane(1.18, 0.66, M.screen, 0.135, 1.7, 1.25, Math.PI / 2, tv);
  asset(tv, r, 'TV-01'); halo(0.3, 1.7, 1.25, 0xfff6e0, 0.7, g);
  const tower = new THREE.Group(); g.add(tower);
  box(0.42, 1.85, 0.42, M.white, 0.3, 0.925, 2.72, tower, 0.08);
  box(0.12, 1.15, 0.06, M.dark, 0.3, 1.15, 2.5, tower);
  asset(tower, r, 'AC-02'); acHalo(r, 'AC-02', 0.55, 1.3, 2.72, g);
  // the room is mirrored into place, so its lettering is drawn mirrored too
  const lt = logo('disrupt.com', '#16181c'); lt.wrapS = THREE.RepeatWrapping; lt.repeat.x = -1;
  plane(2.1, 0.55, new THREE.MeshBasicMaterial({map: lt, transparent: true}), 0.075, 2.05, 4.05, Math.PI / 2, g);
  sofa(2.2, 0.48, 4.05, Math.PI / 2, g, 3);                          // along the logo wall
  sofa(1.2, 1.35, r.d - 0.48, Math.PI, g, 0);                         // its short leg
  const rug = box(2.0, 0.015, 2.2, M.rug, 1.65, 0.008, 3.2, g); rug.castShadow = false;
  box(0.9, 0.36, 0.9, M.oak, 1.6, 0.2, 3.25, g, 0.02);
  box(0.8, 0.42, 0.55, M.blue, 1.0, 0.21, 1.75, g, 0.06);            // the blue ottoman
  // the stair end: the lit bookshelf with the split AC above it, the jali
  // panel with its lounge chair, the stair's glass railing at the facade
  wall(r.d, r.w, 0, -Math.PI / 2, M.wall, g);
  const shelf = new THREE.Group(); g.add(shelf);
  box(0.35, 2.4, 1.5, M.white, r.w - 0.25, 1.2, r.d - 1.0, shelf);
  for (let c = 0; c < 3; c++) for (let w = 0; w < 5; w++) {
    box(0.02, 0.38, 0.42, M.shelfLight, r.w - 0.42, 0.35 + w * 0.45, r.d - 1.5 + c * 0.5, shelf);
    box(0.03, 0.26, 0.3, new THREE.MeshStandardMaterial({color: [0xd94f3d, 0x3d7dd9, 0xe8c547, 0x5bb26b, 0xffffff][(c + w) % 5]}), r.w - 0.45, 0.33 + w * 0.45, r.d - 1.5 + c * 0.5, shelf);
  }
  asset(shelf, r, 'LT-02'); halo(r.w - 0.5, 1.4, r.d - 1.0, 0xdde8ff, 0.9, g);
  const split = box(0.22, 0.3, 1.0, M.white, r.w - 0.2, 2.62, r.d - 1.0, g, 0.04);
  asset(split, r, 'AC-01'); acHalo(r, 'AC-01', r.w - 0.5, 2.62, r.d - 1.0, g);
  plane(1.7, H, M.jali, r.w - 0.07, H / 2, 2.35, -Math.PI / 2, g);
  sofa(0.85, r.w - 0.6, 2.35, -Math.PI / 2, g, 1);
  const hole = box(1.2, 0.02, 1.5, new THREE.MeshBasicMaterial({color: 0x1a1d22}), r.w - 0.7, 0.012, 0.85, g); hole.castShadow = false;
  const rail = glassWall(1.5, r.w - 1.3, 0.1, -Math.PI / 2, g); rail.scale.y = 0.38;
  // the third unit, which no camera sees: a dashed outline, place unknown
  const ghost = box(1.0, 0.3, 0.22, new THREE.MeshBasicMaterial({color: 0x9aa4b1, wireframe: true}), 2.0, 2.62, r.d - 0.2, g);
  asset(ghost, r, 'AC-03');
  downlights(r, g, 12, 4, 'LT-01');
  people(r, g, [[3.6, r.d - 0.85, true], [0.5, 3.6, true], [2.6, 1.3, false], [r.w - 0.6, 2.35, true], [1.2, 4.3, true]]);
}

function buildBoard(r, g) {
  // walls: beige panels; the TV wall on the left
  wall(r.d, 0, r.d, Math.PI / 2, M.beige, g);
  const tv = new THREE.Group(); g.add(tv);
  box(0.07, 1.15, 2.0, M.black, 0.08, 1.6, 2.8, tv);
  plane(1.92, 1.08, M.screen, 0.12, 1.6, 2.8, Math.PI / 2, tv);
  asset(tv, r, 'TV-01'); halo(0.3, 1.6, 2.8, 0xfff6e0, 0.8, g);
  // back: glass onto the garden
  plane(r.w + 4, 3.2, M.garden, r.w / 2, 1.5, r.d + 1.6, Math.PI, g);
  glassWall(r.w, r.w, r.d, Math.PI, g);
  for (let i = 0; i < 5; i++) { const p = new THREE.Group(); g.add(p);
    cyl(0.18, 0.15, 0.4, M.white, 0.8 + i * 1.2, 0.2, r.d + 0.5, p);
    const b = new THREE.Mesh(new THREE.IcosahedronGeometry(0.4, 1), M.leaf); b.position.set(0.8 + i * 1.2, 0.75, r.d + 0.5); b.castShadow = true; p.add(b); }
  // right: the coffee cabinet with its machine and blue tiles, then the AC
  wall(r.d, r.w, 0, -Math.PI / 2, M.beige, g);
  box(0.55, 0.9, 1.6, M.oak, r.w - 0.3, 0.45, 1.1, g, 0.02);
  box(0.6, 0.04, 1.65, M.white, r.w - 0.3, 0.92, 1.1, g);
  plane(1.6, 0.7, M.mosaic, r.w - 0.07, 1.3, 1.1, -Math.PI / 2, g);
  const cm = new THREE.Group(); g.add(cm);
  box(0.36, 0.5, 0.34, M.black, r.w - 0.3, 1.19, 0.8, cm, 0.03);
  plane(0.16, 0.1, new THREE.MeshBasicMaterial({color: 0x3b82f6}), r.w - 0.475, 1.3, 0.8, -Math.PI / 2, cm);
  asset(cm, r, 'CF-01'); halo(r.w - 0.5, 1.25, 0.8, 0xfff6e0, 0.6, g);
  const ac = box(1.0, 0.3, 0.22, new THREE.MeshStandardMaterial({color: 0xf4f4f2, transparent: true, opacity: 0.55}), r.w - 0.13, 2.6, 3.6, g, 0.04);
  ac.rotation.y = -Math.PI / 2; asset(ac, r, 'AC-01'); acHalo(r, 'AC-01', r.w - 0.4, 2.6, 3.6, g);
  // front: glass with the door at the right
  glassWall(r.w, 0, 0, 0, g, 5.0, 6.1);
  // the long dark table and its ten chairs
  box(4.4, 0.05, 1.3, M.dark, 3.4, 0.75, 2.8, g, 0.02);
  for (const dx of [-1.9, 1.9]) box(0.08, 0.72, 1.0, M.black, 3.4 + dx, 0.37, 2.8, g);
  for (let i = 0; i < 5; i++) for (const s of [-1, 1]) {
    officeChair(1.7 + i * 0.85, 2.8 + s * 0.95, s < 0 ? 0 : Math.PI, g, M.chairOrange, M.white);
    if (i % 2 === 0) { const l = box(0.32, 0.02, 0.22, M.chrome, 1.7 + i * 0.85, 0.79, 2.8 + s * 0.35, g); l.castShadow = false; }
  }
  // the two black bar pendants
  const pend = new THREE.Group(); g.add(pend);
  for (const px of [2.4, 4.4]) { box(1.7, 0.06, 0.08, M.black, px, 2.35, 2.8, pend);
    cyl(0.006, 0.006, 0.55, M.black, px - 0.7, 2.62, 2.8, pend); cyl(0.006, 0.006, 0.55, M.black, px + 0.7, 2.62, 2.8, pend);
    box(1.6, 0.01, 0.05, M.shelfLight, px, 2.315, 2.8, pend); halo(px, 2.3, 2.8, 0xfff6e0, 0.9, g); }
  asset(pend, r, 'LT-01');
  downlights(r, g, 6, 3, 'LT-02');
  people(r, g, [[1.7, 1.85, true], [2.55, 3.75, true], [3.4, 1.85, true], [4.25, 3.75, true], [5.1, 1.85, true], [1.7, 3.75, true], [5.6, 0.6, false]]);
}

// the counted people: as many figures as the loop counted, at the room's
// usual places (anonymous: shapes, never faces)
function people(r, g, spots) {
  const n = Math.max(0, Math.min(spots.length, r.people || 0));
  for (let i = 0; i < n; i++) person(spots[i][0], spots[i][1], spots[i][2], g);
}
function acHalo(r, key, x, y, z, g) {
  const a = r.assets.find(t => t.key === key);
  const col = r.ac === 'on' ? 0x2dd4bf : r.ac === 'off' ? 0x9aa4b1 : 0xf2b631;
  halo(x, y, z, col, 0.8, g);
}

// ---------------------------------------------------------- the panel
const fmt = n => n == null ? '&ndash;' : 'Rs ' + Math.round(n).toLocaleString('en');
const icon = k => ({AC: '&#10052;', TV: '&#128250;', LT: '&#128161;', DR: '&#128682;', PC: '&#128187;', CF: '&#9749;'})[k.slice(0, 2)] || '&#9632;';
let view = 'both', selected = null;
function esc(s) { const d = document.createElement('div'); d.textContent = s == null ? '' : String(s); return d.innerHTML; }
function why(a) {
  if (a.basis === 'ac') return a.rs == null ? 'no AC figures yet today' : 'the cameras: on ' + (a.on_h || 0).toFixed(1) + ' h today, shared over the room’s units';
  return 'estimated: ' + a.count + ' × ' + a.watts + ' W for ' + (a.hours || 0).toFixed(1) + ' h (' + (a.basis === 'people' ? 'while people were in' : 'office hours') + ')';
}
function panel() {
  const show = D.rooms.filter(r => view === 'both' || r.name === view);
  const rs = show.reduce((s, r) => s + r.rs, 0), kwh = show.reduce((s, r) => s + r.kwh, 0);
  let h = '<div style="font-size:16px;font-weight:800">' + (view === 'both' ? '140-H · Reception &amp; Board Room' : esc(view)) + '</div>' +
    '<div class="mut">' + (view === 'both' ? 'both rooms — click any asset' : 'room assets — click for detail') + '</div>' +
    '<div class="tot"><div class="k">' + (view === 'both' ? 'BOTH ROOMS' : esc(view).toUpperCase()) + ' · ELECTRICITY TODAY</div>' +
    '<div class="v">' + fmt(rs) + '</div><div class="s"><span>' + kwh.toFixed(1) + ' units</span><span>@ Rs ' + Math.round(D.tariff) + '/unit</span></div></div>';
  for (const r of show) {
    const st = (r.people == null ? 'people: not known' : r.people + (r.people === 1 ? ' person' : ' people') + ' counted now') +
      ' · AC ' + (r.ac === 'on' ? '<b style="color:#2dd4bf">running</b>' : r.ac === 'off' ? 'off' : 'not read') + ' · in use ' + r.occ_h.toFixed(1) + ' h today';
    h += '<h3>' + esc(r.name.replace('140-H ', '')).toUpperCase() + ' · ' + fmt(r.rs) + ' TODAY</h3><div class="st">' + st + '</div>';
    for (const a of r.assets) {
      h += '<div class="a' + (selected === a.id ? ' sel' : '') + '" data-id="' + a.id + '"><div class="ic">' + icon(a.key) + '</div><div class="n">' + esc(a.name) +
        (a.count > 1 ? ' ×' + a.count : '') + '<small>' + esc(a.id) + '</small>' + (selected === a.id ? '<div class="mut">' + esc(why(a)) + '</div>' : '') +
        '</div><div class="r' + (a.rs == null ? ' m' : '') + '">' + fmt(a.rs) + '</div></div>';
    }
  }
  h += '<div class="mut" style="margin-top:12px">Drawn from the rooms’ own cameras; sizes from the plan, not yet measured. ' +
    'AC by the cameras; other things estimated from their watts. Asset IDs are the plan’s until the FM register’s codes are added.</div>';
  side.innerHTML = h;
  side.querySelectorAll('.a').forEach(el => el.onclick = () => select(el.dataset.id));
}
function select(id) {
  selected = selected === id ? null : id;
  picks.forEach(o => { if (o.material && o.material.emissive && o.userData.asset) {
    if (!o.userData.base) o.userData.base = o.material.emissive.getHex();
    o.material = o.material.clone(); o.material.emissive.setHex(o.userData.asset === selected ? 0x3b82f6 : o.userData.base); } });
  panel(); invalidate(600);
}

// ------------------------------------------------------- views and bar
const bar = document.getElementById('bar');
function frame() {
  // from the front, through the glass (as his FM-Twin looks in)
  if (view === 'both') look(0, 0.6, 0.3, [-0.12, 0.95, -0.85], 12.0);
  else { const r = rooms[view]; look(r.x - cx + r.w / 2, 0.7, r.z - cz + r.d / 2, [-0.3, 0.85, -0.8], 8.0); }
}
const _d = new THREE.Vector3();
function look(tx, ty, tz, dir, dist) {
  const a = wrap.clientWidth / wrap.clientHeight, k = a < 1 ? 1 / Math.max(a, 0.55) : 1;
  ctl.target.set(tx, ty, tz); _d.set(dir[0], dir[1], dir[2]).normalize().multiplyScalar(dist * k);
  cam.position.set(tx + _d.x, ty + _d.y, tz + _d.z); ctl.update(); invalidate(900);
}
function drawBar() {
  bar.innerHTML = '';
  [['both', 'Both rooms'], [D.rooms[0].name, 'Reception'], [D.rooms[1].name, 'Board Room']].forEach(([v, t]) => {
    const b = document.createElement('button'); b.textContent = t; b.className = view === v ? 'on' : '';
    b.onclick = () => { view = v; Object.entries(groups).forEach(([n, g]) => { g.visible = v === 'both' || n === v; });
      drawBar(); panel(); frame(); R.shadowMap.needsUpdate = true; };
    bar.appendChild(b); });
}
document.getElementById('live').innerHTML = '<b>&#9679; Live</b> · ' +
  D.rooms.map(r => r.name.replace('140-H ', '') + ' ' + (r.people == null ? '?' : r.people)).join(' · ');

// ------------------------------------------------------------- picking
const ray = new THREE.Raycaster(), m2 = new THREE.Vector2();
let down = null;
cv.addEventListener('pointerdown', e => { down = [e.clientX, e.clientY]; });
cv.addEventListener('pointerup', e => {
  if (!down || Math.hypot(e.clientX - down[0], e.clientY - down[1]) > 6) return;
  const b = cv.getBoundingClientRect(); m2.x = ((e.clientX - b.left) / b.width) * 2 - 1; m2.y = -((e.clientY - b.top) / b.height) * 2 + 1;
  ray.setFromCamera(m2, cam);
  const hit = ray.intersectObjects(picks.filter(o => o.visible && (!o.parent || o.parent.visible)), false)[0];
  if (!hit) return;
  let o = hit.object; while (o && !o.userData.asset && !o.userData.room) o = o.parent;
  if (o && o.userData.asset) select(o.userData.asset);
  else if (o && o.userData.room && view === 'both') { view = o.userData.room; Object.entries(groups).forEach(([n, g]) => { g.visible = n === view; }); drawBar(); panel(); frame(); }
});

// --------------------------------------------- drawing only when needed
let dirty = 0;
function invalidate(ms) { dirty = Math.max(dirty, performance.now() + (ms || 500)); }
ctl.addEventListener('change', () => invalidate(300));
['pointerdown', 'wheel', 'touchstart'].forEach(e => cv.addEventListener(e, () => invalidate(1200), {passive: true}));
function resize() { const w = wrap.clientWidth, h = wrap.clientHeight; if (!w || !h) return;
  R.setSize(w, h); cam.aspect = w / h; cam.updateProjectionMatrix(); invalidate(800); }
window.addEventListener('resize', resize);
if (window.ResizeObserver) new ResizeObserver(resize).observe(wrap);
if (window.IntersectionObserver) new IntersectionObserver(es => { if (es.some(x => x.isIntersecting)) invalidate(900); }).observe(wrap);
document.addEventListener('visibilitychange', () => { if (!document.hidden) invalidate(900); });

drawBar(); panel(); frame();
R.shadowMap.needsUpdate = true;
document.getElementById('load').style.display = 'none';
let t0 = performance.now();
(function loop(now) {
  requestAnimationFrame(loop);
  if (document.hidden || now > dirty) return;
  const k = 0.75 + 0.25 * Math.sin((now - t0) / 380);
  glows.forEach(s => { s.material.opacity = k; });
  ctl.update(); R.render(scene, cam);
})(performance.now());
// the halos breathe slowly even when nothing moves, so they read as "glowing"
if (!phone) setInterval(() => invalidate(400), 1600);
window.__rooms = {rooms: D.rooms.length, picks: () => picks.length, view: () => view};
