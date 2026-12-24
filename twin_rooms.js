// EnergyCam: 140-H's Reception and Board Room as they are (twin_rooms.py).
// Shamroze, 30 Nov 2026, with his FM-Twin of 141-C: "mujhe exact bilkul isi
// tarah ka chahiye ... nakli cheezen nahi, asli cheezen". Every piece below
// is placed by eye from the rooms' own cameras (nvr1 ch11, ch16, ch24);
// sizes are the plan's, not yet measured. Numbers and shapes only.
import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { RoundedBoxGeometry } from 'three/addons/geometries/RoundedBoxGeometry.js';
import { RoomEnvironment } from 'three/addons/environments/RoomEnvironment.js';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';
import { RGBELoader } from 'three/addons/loaders/RGBELoader.js';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';

const D = __DATA__;
const wrap = document.getElementById('wrap'), side = document.getElementById('side');
const coarse = matchMedia('(pointer: coarse)').matches;
const phone = (coarse || /Android|iPhone|iPod|Mobile/i.test(navigator.userAgent)) && Math.min(screen.width, screen.height) < 600;
const H = 2.9;          // wall height, m
// 24 Dec (Shamroze: on his phone the 3D's button threw him out): a phone's browser shuts a page that asks for too
// much memory, without a word. A phone's 3D that was shut like that opens lighter by itself the next time (SAFE 1:
// no sun shadows, the plain figures, the light trees), and after a second time it asks first (the page round it is
// shut with it: the dashboard could not be opened at all). Kept on the phone; a 3D that ran twenty seconds clears it.
// (a page that opens with its own light start, walk_tools/export_3d.py, lets the 3D begin only when it is asked for)
if (window.__twinGate) await window.__twinGate;
const SAFE = (() => { if (!phone) return 0; try {
  const k = 'twin3d_try', n = +(localStorage.getItem(k) || 0), ok = () => { try { localStorage.setItem(k, '0'); } catch (e) {} };
  localStorage.setItem(k, String(n + 1)); setTimeout(ok, 20000); addEventListener('pagehide', ok); document.addEventListener('visibilitychange', () => { if (document.hidden) ok(); });
  return Math.min(2, n); } catch (e) { return 0; } })();
if (SAFE > 1 && !window.__twinGate) await new Promise(go => { const l = document.getElementById('load'), b = document.createElement('button'), w = document.createElement('div'), t = document.createElement('div'), was = l.textContent;
  l.textContent = ''; t.textContent = 'This phone closed the 3D last time.'; t.style.marginBottom = '14px'; w.style.textAlign = 'center';
  b.type = 'button'; b.textContent = 'Open the light 3D'; b.style.cssText = 'font:600 15px system-ui,sans-serif;color:#fff;background:#2563eb;border:0;border-radius:12px;padding:12px 18px';
  w.append(t, b); l.append(w); b.onclick = () => { l.textContent = was; go(); }; });

// ------------------------------------------------------------ renderer
let R;
// 3 Dec (Shamroze: "cartoonish lag rahi"): phones draw smooth edges too --
// without it every tile joint and wall top was a staircase on a phone, the
// most toy-like thing on the page; the pixel ratio stays capped at 1.25
try { R = new THREE.WebGLRenderer({antialias: !SAFE, powerPreference: phone ? 'default' : 'high-performance'}); }
catch (e) { document.getElementById('err').style.display = 'flex'; throw e; }
R.setPixelRatio(Math.min(window.devicePixelRatio || 1, SAFE ? 1 : phone ? 1.15 : 1.75));
R.setSize(wrap.clientWidth, wrap.clientHeight);
R.outputColorSpace = THREE.SRGBColorSpace;
// 23 Dec: a program's messages are not asked for: asking waits until it is made, a second or two in all
// on a first visit (walk_tools/twin_prof.py; put `true` back to see a shader's error)
R.debug.checkShaderErrors = false;
R.toneMapping = THREE.ACESFilmicToneMapping; R.toneMappingExposure = 1.0;
// 24 Dec: one gentle grade over the whole picture, on top of the same film curve: the shadows a little
// cooler, the lights a little warmer, the colours a touch fuller. It costs no pass of its own (the curve is
// worked out as each point is drawn). Signs and state glows are not tone mapped, so their colours stay.
{
  const at = 'tonemapping_pars_fragment', was = THREE.ShaderChunk[at], now = was.replace(/vec3 CustomToneMapping\(\s*vec3 color\s*\)\s*\{\s*return color;\s*\}/,
    'vec3 CustomToneMapping( vec3 color ) { color = ACESFilmicToneMapping( color ); float l = dot( color, vec3( 0.2126, 0.7152, 0.0722 ) ); color = mix( vec3( l ), color, 1.07 );' +
    ' color += 4.0 * l * ( 1.0 - l ) * mix( vec3( -0.012, 0.0, 0.016 ), vec3( 0.012, 0.004, -0.010 ), smoothstep( 0.15, 0.7, l ) ); return clamp( color, 0.0, 1.0 ); }');
  if (now !== was) { THREE.ShaderChunk[at] = now; R.toneMapping = THREE.CustomToneMapping; }
}
// 3 Dec: phones get the sun's shadows too (a smaller map). They are drawn
// only when a place is built or shown (autoUpdate off), not every frame, so
// the cost is a moment at those times -- and without them nothing on a phone
// stood on its floor
R.shadowMap.enabled = !SAFE; R.shadowMap.type = phone ? THREE.BasicShadowMap : THREE.PCFSoftShadowMap; R.shadowMap.autoUpdate = false;
// 24 Dec, evening (Shamroze opened it on his phone and the whole phone stood still): every surface was drawn by three.js's
// full physical shader, some hundred lines of light for each point, made anew for each of 60 to 140 kinds of surface; while
// a phone's graphics chip makes and runs those, nothing else on the phone is drawn. A phone (LITE) gets a short one in its
// place: the sun, its shadow in four looks, the sky's and the floor's light as two colours (AIR, instead of a picture of a
// room all round), a plain gleam. No reliefs. The surfaces' photographs and colours are the same. At most 30 pictures a second.
const LITE = phone;
if (LITE) {
  const C = THREE.ShaderChunk, F = THREE.ShaderLib.physical, one = 'shadow = texture2DCompare( shadowMap, shadowCoord.xy, shadowCoord.z );';
  if (!C.shadowmap_pars_fragment.includes(one)) console.warn('lite: the shadow is not as expected');
  C.shadowmap_pars_fragment = C.shadowmap_pars_fragment.replace(one, 'vec2 sq = shadowCoord.xy * shadowMapSize - 0.5, sf = fract( sq ), sd = 1.0 / shadowMapSize; sq = ( floor( sq ) + 0.5 ) * sd;\n' +
    'shadow = mix( mix( texture2DCompare( shadowMap, sq, shadowCoord.z ), texture2DCompare( shadowMap, sq + vec2( sd.x, 0.0 ), shadowCoord.z ), sf.x ), mix( texture2DCompare( shadowMap, sq + vec2( 0.0, sd.y ), shadowCoord.z ), texture2DCompare( shadowMap, sq + sd, shadowCoord.z ), sf.x ), sf.y );');
  C.lights_physical_fragment = 'PhysicalMaterial material;\nmaterial.diffuseColor = diffuseColor.rgb * ( 1.0 - metalnessFactor );\nmaterial.roughness = clamp( roughnessFactor, 0.06, 1.0 );\nmaterial.specularColor = mix( vec3( 0.04 ), diffuseColor.rgb, metalnessFactor );\nmaterial.specularF90 = 1.0;';
  const at = 'in vec3 geometryPosition, const in vec3 geometryNormal, const in vec3 geometryViewDir, const in vec3 geometryClearcoatNormal, const in PhysicalMaterial material, inout ReflectedLight reflectedLight ) {\n';
  C.lights_physical_pars_fragment = 'struct PhysicalMaterial { vec3 diffuseColor; float roughness; vec3 specularColor; float specularF90; };\n' +
    'void RE_Direct_Lite( const in IncidentLight directLight, const ' + at + ' float dotNL = saturate( dot( geometryNormal, directLight.direction ) ); vec3 irradiance = dotNL * directLight.color;\n' +
    ' reflectedLight.directDiffuse += irradiance * RECIPROCAL_PI * material.diffuseColor;\n float gl = 1.0 - material.roughness, n = exp2( 1.0 + 8.0 * gl );\n' +
    ' reflectedLight.directSpecular += irradiance * material.specularColor * pow( saturate( dot( geometryNormal, normalize( directLight.direction + geometryViewDir ) ) ), n ) * ( n + 2.0 ) * 0.04; }\n' +
    'void RE_IndirectDiffuse_Lite( const in vec3 irradiance, const ' + at + ' vec3 e = irradiance * RECIPROCAL_PI; reflectedLight.indirectDiffuse += e * material.diffuseColor;\n' +
    ' float gl = 1.0 - material.roughness, f = 1.0 - saturate( dot( geometryNormal, geometryViewDir ) ); f *= f; reflectedLight.indirectSpecular += e * ( material.specularColor + vec3( 0.5 * f * f * gl ) ); }\n' +
    '#define RE_Direct RE_Direct_Lite\n#define RE_IndirectDiffuse RE_IndirectDiffuse_Lite\n';
  F.fragmentShader = '#undef PHYSICAL\n#undef USE_SHEEN\n#undef USE_CLEARCOAT\n#undef USE_IRIDESCENCE\n#undef USE_ANISOTROPY\n#undef USE_TRANSMISSION\n' + F.fragmentShader;
}
wrap.insertBefore(R.domElement, wrap.firstChild);
const cv = R.domElement;
const scene = new THREE.Scene();
scene.background = new THREE.Color(0x0d1117);
// 1 Dec (Shamroze: "mazeed real banana ho to bana lo"): image-based light from
// three.js's own studio room -- the glass, chrome, glossy tiles and screens
// pick up soft reflections and the colours read true. Made once, nothing
// downloaded, so a phone pays for it only at the start.
let env0 = null; if (!LITE) try { const pm = new THREE.PMREMGenerator(R); env0 = pm.fromScene(new RoomEnvironment(), 0.04); scene.environment = env0.texture; pm.dispose(); } catch (e) {}
const cam = new THREE.PerspectiveCamera(42, wrap.clientWidth / wrap.clientHeight, 0.1, 200);
const ctl = new OrbitControls(cam, cv);
ctl.enableDamping = true; ctl.dampingFactor = 0.08; ctl.maxPolarAngle = Math.PI * 0.47;
ctl.minDistance = 2; ctl.maxDistance = 40;
// 3 Dec: a little less fill and a stronger sun, so the shadows read
const hemi = new THREE.HemisphereLight(0xf4f6ff, 0x3a3328, 0.35); scene.add(hemi);   // softer: the environment lights too
const key = new THREE.DirectionalLight(0xfff3e2, 1.6);
key.position.set(-6, 14, -8); key.castShadow = true;
key.shadow.mapSize.set(phone ? 1024 : 2048, phone ? 1024 : 2048);
Object.assign(key.shadow.camera, {left: -12, right: 12, top: 12, bottom: -12, near: 1, far: 40});
key.shadow.bias = -0.0004;
scene.add(key);
// (a phone's light all round: what a floor and what a ceiling see of the studio's picture, art_studio, as two colours)
const AIR0 = [[0.79, 0.88, 0.86], [0.35, 0.36, 0.31]], AIR = LITE ? new THREE.HemisphereLight(0xffffff, 0x888888, Math.PI) : null;
const airSet = (up, low) => { if (!AIR) return; AIR.color.setRGB(...(up || AIR0[0]), THREE.LinearSRGBColorSpace); AIR.groundColor.setRGB(...(low || AIR0[1]), THREE.LinearSRGBColorSpace); };
if (AIR) { airSet(); scene.add(AIR); }
// 24 Dec (Shamroze: "ek dam more real"): the campus stood on a beige sheet in a black void. Now a sky by
// Karachi's own hour, its haze over the far ground, the ground going on to the horizon, and the sun's colour
// with the hour. A place alone and the walk keep the backdrops they had. One quad of sky, drawn last where
// nothing else is; the haze is worked out with each point: nothing more per frame.
const HAZE = new THREE.Fog(0xd3dde2, 1e5, 2e5); scene.fog = HAZE;
const skyU = {zen: {value: new THREE.Color()}, hor: {value: new THREE.Color()}, low: {value: new THREE.Color()}, sun: {value: new THREE.Vector3(0, 1, 0)}, glow: {value: new THREE.Color()}};
const skyDome = new THREE.Mesh(new THREE.SphereGeometry(1, 32, 16), new THREE.ShaderMaterial({uniforms: skyU, side: THREE.BackSide, depthWrite: false, fog: false, toneMapped: false,
  vertexShader: 'varying vec3 vD;\nvoid main() { vD = position; vec4 p = projectionMatrix * vec4(mat3(viewMatrix) * position, 1.0); gl_Position = p.xyww; }',
  fragmentShader: 'uniform vec3 zen; uniform vec3 hor; uniform vec3 low; uniform vec3 sun; uniform vec3 glow; varying vec3 vD;\n' +
    'float h1(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }\n' +
    'float no(vec2 p) { vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f); return mix(mix(h1(i), h1(i + vec2(1.0, 0.0)), f.x), mix(h1(i + vec2(0.0, 1.0)), h1(i + vec2(1.0, 1.0)), f.x), f.y); }\n' +
    'void main() { vec3 d = normalize(vD); float y = max(d.y, 0.0); vec3 c = mix(hor, zen, pow(y, 0.5)); if (d.y < 0.0) c = mix(hor, low, smoothstep(0.0, 0.9, -d.y));\n' +
    ' if (d.y > 0.02) { vec2 q = d.xz / (d.y + 0.12) * 1.3; float n = no(q) * 0.5 + no(q * 2.1 + 7.0) * 0.3 + no(q * 4.3 + 3.0) * 0.2; c = mix(c, mix(hor, vec3(1.0), 0.35), smoothstep(0.52, 0.85, n) * 0.45 * smoothstep(0.02, 0.25, d.y)); }\n' +
    ' c += glow * pow(max(dot(d, sun), 0.0), 24.0) * 0.5; c += (h1(gl_FragCoord.xy) - 0.5) / 255.0; gl_FragColor = vec4(c, 1.0); }'}));
skyDome.frustumCulled = false; skyDome.renderOrder = 1; skyDome.visible = false; skyDome.userData.noAO = true; scene.add(skyDome);
// the sun's height by the hour (-1 midnight, 0 on the horizon, 1 noon): haze, sky, under the horizon, the
// sun's colour and strength, the fill's colour and strength, the bare ground (darker than the walls on it)
const HOURS = [[-0.30, 0x151d2b, 0x090e18, 0x0f1520, 0xdfe6ff, 1.15, 0xcfdcff, 0.34, 0x4a5466], [-0.05, 0x7d6a78, 0x27314f, 0x4c4450, 0xffc9a0, 1.45, 0xd2d4f8, 0.38, 0x868086],
  [0.12, 0xdcbfa6, 0x7188ac, 0xaa9c90, 0xffd9b2, 2.0, 0xd6defa, 0.44, 0xc2b8ae], [0.40, 0xd3dad9, 0x7fa9cd, 0xaeb2ae, 0xffe9cf, 2.1, 0xdbe7ff, 0.44, 0xcdc6be], [1.0, 0xcdd9e0, 0x6c9ecb, 0xacb3b4, 0xfff1de, 2.1, 0xdbe7ff, 0.44, 0xcfcac3]];
let hourSet = null, hourWas = -9;        // (first set as the page opens, below)
function sunUp(h) {        // (the day's length by the date: Karachi 10.7 hours in December, 13.7 in June)
  const now = new Date(), day = (now - new Date(now.getFullYear(), 0, 1)) / 864e5, half = 6.1 - 0.75 * Math.cos((day + 10) / 365 * 2 * Math.PI);
  return Math.cos((h - 12.45) / half * Math.PI / 2);
}
function setHour() {
  const h = hourSet == null ? (Date.now() / 36e5 + 5) % 24 : hourSet, u = Math.max(-0.30, Math.min(1, Math.abs(h - 12.45) > 11 ? -1 : sunUp(h)));
  if (Math.abs(u - hourWas) < 0.01) return false; hourWas = u;
  let i = 0; while (i < HOURS.length - 2 && u > HOURS[i + 1][0]) i++;
  const a = HOURS[i], b = HOURS[i + 1], k = Math.max(0, Math.min(1, (u - a[0]) / (b[0] - a[0]))), A = new THREE.Color(), mixC = (c, j) => c.setHex(a[j]).lerp(A.setHex(b[j]), k), num = j => a[j] + (b[j] - a[j]) * k;
  mixC(HAZE.color, 1); const raw = (c, j) => { mixC(c, j); c.getRGB(c, THREE.SRGBColorSpace); };          // (the sky is written as seen, as the haze is)
  raw(skyU.hor.value, 1); raw(skyU.zen.value, 2); raw(skyU.low.value, 3); mixC(key.color, 4); key.intensity = num(5); mixC(hemi.color, 6); hemi.intensity = num(7);
  if (SM.ground) groundHour(a, b, k);
  skyU.glow.value.setRGB(0.5, 0.36, 0.2).multiplyScalar(u > -0.05 ? Math.max(0.15, 1 - u) : 0);
  return true;
}
function groundHour(a, b, k) {
  const m = SM.ground, c0 = m.userData.c0 || (m.userData.c0 = m.color.clone()), c = new THREE.Color().setHex(a[8]).lerp(new THREE.Color().setHex(b[8]), k);
  m.color.copy(c0).multiply(c); const row = PAL.of.get(m.uuid + '|'); if (row != null) palPut(row, m);
}
function airy() {        // where the sky shows, and how far the haze begins
  const on = !is141 && (view === 'outside' || view === 'both' || view.startsWith('floor:')) && !(walkSt && walkSt.on) && !phOn;
  skyDome.visible = on; const d = cam.position.distanceTo(ctl.target); HAZE.near = on ? d * 1.1 : 1e5; HAZE.far = on ? d * 3.4 : 2e5;
  if (on) skyU.sun.value.copy(key.position).sub(key.target.position).normalize();
}

// -------------------------------------------------------------- textures
function tex(w, h, draw, rep) {
  // (24 Dec: a phone's no longer than 512, drawn by the same strokes)
  const c = document.createElement('canvas'), k = phone ? Math.min(1, 512 / Math.max(w, h)) : 1; c.width = Math.round(w * k); c.height = Math.round(h * k);
  const g = c.getContext('2d'); if (k < 1) g.scale(c.width / w, c.height / h); draw(g, w, h);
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
  // 10 Dec, his photos: a patchwork of indigo block-print squares, mostly
  // deep indigo, the white printed lace on some, a few nearly plain
  mosaic: tex(512, 1024, (g, w, h) => { const r = rnd(11), s = 64;
    for (let y = 0; y < h; y += s) for (let x = 0; x < w; x += s) {
      const v = r(), cx = x + s / 2, cy = y + s / 2, light = v > 0.93;
      g.fillStyle = light ? '#b8c8e2' : ['#101f48', '#15295a', '#1b356e', '#223f80', '#2a4c92'][Math.floor(r() * 5)];
      g.fillRect(x + 1, y + 1, s - 2, s - 2);
      g.strokeStyle = light ? 'rgba(25,45,100,.75)' : 'rgba(225,235,250,' + (0.3 + r() * 0.4) + ')'; g.lineWidth = 1.6;
      const kind = Math.floor(r() * 5);
      if (kind === 0) for (let i = 0; i < 8; i++) { const a = i * Math.PI / 4; g.beginPath(); g.arc(cx + Math.cos(a) * 15, cy + Math.sin(a) * 15, 9, 0, Math.PI * 2); g.stroke(); }
      else if (kind === 1) for (let i = 1; i < 4; i++) { g.beginPath(); g.arc(cx, cy, i * 8, 0, Math.PI * 2); g.stroke(); for (let k = 0; k < 8 * i; k++) { const a = k * Math.PI / (4 * i); g.fillStyle = g.strokeStyle; g.fillRect(cx + Math.cos(a) * i * 8 - 1, cy + Math.sin(a) * i * 8 - 1, 2.5, 2.5); } }
      else if (kind === 2) for (let yy = 8; yy < s; yy += 12) for (let xx = 8; xx < s; xx += 12) { g.beginPath(); g.arc(x + xx, y + yy, 3.5, 0, Math.PI * 2); g.stroke(); }
      for (let i = 0; i < 40; i++) { g.fillStyle = 'rgba(0,10,40,' + r() * 0.18 + ')'; g.fillRect(x + r() * s, y + r() * s, 3, 3); } } }),
  // the orange-red plaster strips beside it (his photos: coral, mottled)
  rust: tex(256, 512, (g, w, h) => { g.fillStyle = '#c65a3a'; g.fillRect(0, 0, w, h); const r = rnd(5);
    for (let i = 0; i < 4000; i++) { const dk = r() < 0.5; g.fillStyle = dk ? 'rgba(150,58,36,' + r() * 0.3 + ')' : 'rgba(' + (215 + r() * 30) + ',' + (100 + r() * 30) + ',' + (70 + r() * 20) + ',' + r() * 0.3 + ')';
      g.fillRect(r() * w, r() * h, 2 + r() * 5, 2 + r() * 5); } }),
  // whitewashed oak, the counter and the low table
  oak: tex(512, 256, (g, w, h) => { g.fillStyle = '#d9d2c3'; g.fillRect(0, 0, w, h); const r = rnd(9);
    for (let i = 0; i < 70; i++) { g.strokeStyle = 'rgba(120,105,80,' + (0.08 + r() * 0.14) + ')'; g.lineWidth = 1 + r() * 2; g.beginPath();
      const y0 = r() * h; g.moveTo(0, y0); for (let x = 0; x <= w; x += 32) g.lineTo(x, y0 + Math.sin(x / 60 + i) * 6 + (r() - 0.5) * 3); g.stroke(); } }, [1, 1]),
  // the white jali panel: rows of circles
  // (10 Dec, his photos: a carved lattice of eight-point stars, not rings)
  jali: tex(256, 512, (g, w, h) => { g.fillStyle = '#f1efea'; g.fillRect(0, 0, w, h); g.strokeStyle = '#b9b5ac'; g.lineWidth = 2.5;
    for (let y = 16; y < h + 16; y += 32) for (let x = 16; x < w + 16; x += 32) for (const a of [0, Math.PI / 4]) {
      g.save(); g.translate(x, y); g.rotate(a); g.strokeRect(-9, -9, 18, 18); g.restore(); }
    g.fillStyle = 'rgba(120,112,100,.35)'; for (let y = 0; y < h; y += 32) for (let x = 0; x < w; x += 32) { g.beginPath(); g.arc(x, y, 4, 0, Math.PI * 2); g.fill(); } }),
  // the rug, sand with a loose weave
  rug: tex(256, 256, (g, w, h) => { g.fillStyle = '#b9ab92'; g.fillRect(0, 0, w, h); const r = rnd(13);
    for (let i = 0; i < 1500; i++) { g.strokeStyle = 'rgba(90,75,55,' + r() * 0.25 + ')'; g.beginPath(); const x = r() * w, y = r() * h; g.moveTo(x, y); g.lineTo(x + 6, y + (r() - 0.5) * 4); g.stroke(); } }),
  // the garden through the board room's glass
  garden: tex(512, 256, (g, w, h) => { const gr = g.createLinearGradient(0, 0, 0, h); gr.addColorStop(0, '#eef3f1'); gr.addColorStop(0.4, '#dbe5d6'); gr.addColorStop(0.72, '#9fb488'); gr.addColorStop(0.8, '#86a268'); gr.addColorStop(1, '#6f8d50');
    g.fillStyle = gr; g.fillRect(0, 0, w, h); const r = rnd(21);          // (23 Dec: as his photos have it -- too bright, out of focus)
    try { g.filter = 'blur(3px)'; } catch (e) {}
    for (let i = 0; i < 420; i++) { const x = r() * w, f = 0.5 + 0.5 * Math.sin(x * 0.045) * Math.sin(x * 0.013 + 2), y = h * (0.78 - r() * 0.5 * (0.35 + 0.65 * f)), k = r();
      g.fillStyle = 'rgba(' + Math.round(96 + k * 90) + ',' + Math.round(130 + k * 80) + ',' + Math.round(70 + k * 90) + ',.5)'; g.beginPath(); g.ellipse(x, y, 3 + r() * 7, 2 + r() * 4, r() * 3, 0, Math.PI * 2); g.fill(); }
    try { g.filter = 'none'; } catch (e) {} }),
  // the street's asphalt
  asphalt: tex(256, 256, (g, w, h) => { g.fillStyle = '#4a4c4f'; g.fillRect(0, 0, w, h); const r = rnd(31);
    for (let i = 0; i < 3000; i++) { const c = 50 + r() * 50; g.fillStyle = 'rgba(' + c + ',' + c + ',' + (c + 4) + ',.6)'; g.fillRect(r() * w, r() * h, 2, 2); } }, [1, 1]),
  // the passage's pavers: brick-red and grey rectangles, staggered
  pavers: tex(256, 256, (g, w, h) => { const r = rnd(41); g.fillStyle = '#5e5650'; g.fillRect(0, 0, w, h);
    for (let y = 0; y < h; y += 32) for (let x = -(y / 32 % 2) * 32; x < w; x += 64) {
      const v = r(); g.fillStyle = v < 0.5 ? '#8a6f5f' : v < 0.8 ? '#9b8676' : '#6f6a66'; g.fillRect(x + 2, y + 2, 60, 28); } }, [1, 1]),
  // the courtyard's path: grey stone laid as diamonds, light joints
  diamond: tex(256, 256, (g, w, h) => { g.fillStyle = '#d9d8d2'; g.fillRect(0, 0, w, h); const r = rnd(51);
    g.save(); g.translate(w / 2, h / 2); g.rotate(Math.PI / 4);
    for (let y = -w; y < w; y += 64) for (let x = -w; x < w; x += 64) { const c = 105 + r() * 40; g.fillStyle = 'rgb(' + c + ',' + c + ',' + (c + 3) + ')'; g.fillRect(x + 3, y + 3, 58, 58); }
    g.restore(); }, [1, 1]),
  // the lawn
  // 2 Dec: a real lawn's muted green, darker in its gaps, with a few dry
  // blades -- the old one read as bright lime, the most cartoon thing outside
  lawn: tex(256, 256, (g, w, h) => { g.fillStyle = '#3b5f2b'; g.fillRect(0, 0, w, h); const r = rnd(61);
    for (let i = 0; i < 5000; i++) { const dry = r() < 0.08;
      g.strokeStyle = dry ? 'rgba(' + (120 + r() * 30) + ',' + (110 + r() * 25) + ',' + (60 + r() * 20) + ',.55)'
        : 'rgba(' + (48 + r() * 34) + ',' + (88 + r() * 44) + ',' + (34 + r() * 22) + ',.7)';
      g.beginPath(); const x = r() * w, y = r() * h; g.moveTo(x, y); g.lineTo(x + (r() - 0.5) * 3, y - 4 - r() * 4); g.stroke(); } }, [1, 1]),
  // a desk screen in use: a light page, its title bar, lines of work
  work: tex(256, 160, (g, w, h) => { g.fillStyle = '#e9eef5'; g.fillRect(0, 0, w, h); g.fillStyle = '#2f5d9b'; g.fillRect(0, 0, w, 16);
    g.fillStyle = '#d5dde8'; g.fillRect(0, 16, 48, h - 16); const r = rnd(71);
    for (let y = 28; y < h - 8; y += 12) { g.fillStyle = 'rgba(60,72,90,' + (0.25 + r() * 0.35) + ')'; g.fillRect(58, y, 60 + r() * 120, 5); }
    g.fillStyle = '#5aa0e6'; g.fillRect(160, 40, 76, 44); }),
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
  mosaic: new THREE.MeshStandardMaterial({map: T.mosaic, roughness: 0.55, emissive: 0x0a1a38, emissiveIntensity: 0.2}),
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
  felt: new THREE.MeshStandardMaterial({color: 0x8d8a85, roughness: 1}),      // the basement's grey desk screens
  glass: new THREE.MeshPhysicalMaterial({color: 0xcfe3ee, roughness: 0.05, transmission: 0.0, transparent: true, opacity: 0.18, metalness: 0}),
  frame: new THREE.MeshStandardMaterial({color: 0xb8bec6, roughness: 0.4, metalness: 0.6}),
  screen: new THREE.MeshBasicMaterial({map: T.screen}),
  garden: new THREE.MeshBasicMaterial({map: T.garden}),
  leaf: new THREE.MeshStandardMaterial({color: 0x4f8a4b, roughness: 0.9}),
  shelfLight: new THREE.MeshStandardMaterial({color: 0xffffff, emissive: 0xdde8ff, emissiveIntensity: 0.9}),
  asphalt: new THREE.MeshStandardMaterial({map: T.asphalt, roughness: 0.95}),
  pavers: new THREE.MeshStandardMaterial({map: T.pavers, roughness: 0.9}),
  diamond: new THREE.MeshStandardMaterial({map: T.diamond, roughness: 0.8}),
  lawn: new THREE.MeshStandardMaterial({map: T.lawn, roughness: 1}),
  steel: new THREE.MeshStandardMaterial({color: 0xd7dade, roughness: 0.2, metalness: 0.95}),
  locker: new THREE.MeshStandardMaterial({color: 0xf3f3f0, roughness: 0.55}),
  soil: new THREE.MeshStandardMaterial({color: 0x4a3a2c, roughness: 1}),
  car: new THREE.MeshStandardMaterial({color: 0xb9bdc2, roughness: 0.35, metalness: 0.5}),
  plastic: new THREE.MeshStandardMaterial({color: 0xe9e6dc, roughness: 0.7}),
  concrete: new THREE.MeshStandardMaterial({map: tex(256, 256, (c, w, h) => { c.fillStyle = '#8e9094'; c.fillRect(0, 0, w, h); const q = rnd(91);
    for (let i = 0; i < 2500; i++) { const v = 120 + q() * 50; c.fillStyle = 'rgba(' + v + ',' + v + ',' + (v + 3) + ',.35)'; c.fillRect(q() * w, q() * h, 3, 3); } }), roughness: 0.95}),
  // (14 Dec, basement ch24: small orange-tan bricks in light mortar, ~0.22 x 0.07 m -- they were
  // drawn a metre long and dark red)
  brick: new THREE.MeshStandardMaterial({map: tex(256, 256, (c, w, h) => { c.fillStyle = '#e2d6c6'; c.fillRect(0, 0, w, h); const q = rnd(93);
    for (let y = 0; y < h; y += 22) for (let x = -(y / 22 % 2) * 30; x < w; x += 60) { const v = q(); c.fillStyle = v < 0.5 ? '#e0803f' : v < 0.8 ? '#ea9257' : '#cc6c3a'; c.fillRect(x + 2, y + 2, 56, 18); } }, [5, 3.5]), roughness: 1}),
};

// ------------------------------------------------------------- helpers
// Seen from the street side (looking +z), +x would fall on the screen's
// left; the cameras show the lounge left of the counter (ch11) and the
// lockers right of the gate (ch5), so the whole scene is mirrored on x
// once -- every place is built in its own natural left-to-right.
const root = new THREE.Group(); root.scale.x = -1; scene.add(root);
const MX = -1;
const picks = [], glows = [];
// 13 Dec (Shamroze: walk mode "bht zada hang"): one geometry per size, shared --
// a rounded box was built afresh for every chair and desk (its UVs alone were a
// tenth of the time a room took to build). Nothing changes a box's geometry in
// place; compactRoom joins copies of it.
const BOXES = new Map();
function box(w, h, d, mat, x, y, z, parent, round) {
  const mu = mat && mat.userData && mat.userData.m, vc = mu && mat.userData.vc;
  const key = (round ? 'r' + round : 'b') + (mu ? vc ? 'v' : 'm' : '') + ':' + w.toFixed(4) + ':' + h.toFixed(4) + ':' + d.toFixed(4);
  let g = BOXES.get(key);
  if (!g) { g = round ? new RoundedBoxGeometry(w, h, d, 3, round) : vc && h > 2.2 ? tallBox(w, h, d) : new THREE.BoxGeometry(w, h, d); if (mu) metreUV(g, vc); BOXES.set(key, g); }
  const m = new THREE.Mesh(g, mat); m.position.set(x, y, z);
  m.castShadow = m.receiveShadow = true; (parent || root).add(m); return m;
}
function cyl(r1, r2, h, mat, x, y, z, parent, seg) {
  const m = new THREE.Mesh(new THREE.CylinderGeometry(r1, r2, h, seg || 20), mat), u = mat && mat.userData;
  if (u && u.m) { const uv = m.geometry.attributes.uv; for (let i = 0; i < uv.count; i++) uv.setXY(i, uv.getX(i) * Math.PI * 2 * r1, uv.getY(i) * h); if (u.vc) whiteOf(m.geometry); }
  m.position.set(x, y, z); m.castShadow = m.receiveShadow = true; (parent || root).add(m); return m;
}
function plane(w, h, mat, x, y, z, ry, parent) {
  const m = new THREE.Mesh(new THREE.PlaneGeometry(w, h), mat); m.position.set(x, y, z);
  if (mat && mat.userData && mat.userData.m) metreUV(m.geometry, mat.userData.vc);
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
  if (!is141 && key.startsWith('AC')) splitShape(obj);
  (obj.isGroup ? obj.children : [obj]).forEach(o => { o.userData.asset = a.id; picks.push(o); });
  obj.userData.asset = a.id;
}
// 5 Dec night: each place's walls and glass are noted as it is built (in
// buildRoom) -- walk mode stops at them and goes through their doors, and the
// name sign goes over the door
let segRec = null;
function glassWall(len, x, z, ry, parent, doorFrom, doorTo) {
  const g = new THREE.Group(); g.position.set(x, 0, z); g.rotation.y = ry || 0; (parent || root).add(g);
  plane(len, H, M.glass, len / 2, H / 2, 0, 0, g).castShadow = false;
  const fr = is141 ? M.frame : RS.frame;           // (140-H's are white, his photos)
  box(len, 0.05, 0.06, fr, len / 2, H - 0.03, 0, g); box(len, 0.05, 0.06, fr, len / 2, 0.03, 0, g);
  for (let p = 0; p <= len + 1e-6; p += Math.max(0.9, len / Math.round(len / 1.1))) box(0.05, H, 0.06, fr, Math.min(p, len), H / 2, 0, g);
  if (doorFrom != null) { box(doorTo - doorFrom, 0.08, 0.07, fr, (doorFrom + doorTo) / 2, 2.25, 0, g);
    if (!is141) glassDoor(g, doorFrom, doorTo); }
  if (segRec) segRec.push({o: g, len, d: doorFrom != null ? [doorFrom, doorTo] : null, glass: 1});
  return g;
}
function wall(len, x, z, ry, mat, parent, h) {
  const m = box(len, h || H, 0.12, mat || M.wall, 0, (h || H) / 2, 0, parent);
  const g = new THREE.Group(); g.position.set(x, 0, z); g.rotation.y = ry || 0; m.position.set(len / 2, (h || H) / 2, 0);
  g.add(m); (parent || root).add(g); if ((h || H) > 2) skirt(0, len, g);
  if (segRec && (h || H) > 0.9) segRec.push({o: g, len, d: null, h: h || H});
  return g;
}
// a solid wall with a doorway from d0 to d1 along it (9 Dec, Shamroze: the
// Board Room is entered from inside the Reception) -- walk mode goes through
// it, and the place's sign goes over it when its front has no door
function doorWall(len, x, z, ry, mat, parent, d0, d1) {
  const g = new THREE.Group(); g.position.set(x, 0, z); g.rotation.y = ry || 0; (parent || root).add(g);
  const m = mat || M.wall, DH = 2.15;
  box(d0, H, 0.12, m, d0 / 2, H / 2, 0, g); box(len - d1, H, 0.12, m, (d1 + len) / 2, H / 2, 0, g);
  box(d1 - d0, H - DH, 0.12, m, (d0 + d1) / 2, (H + DH) / 2, 0, g);
  for (const p of [d0, d1]) box(0.06, DH, 0.15, M.frame, p, DH / 2, 0, g);
  box(d1 - d0 + 0.06, 0.06, 0.15, M.frame, (d0 + d1) / 2, DH, 0, g); skirt(0, d0 - 0.03, g); skirt(d1 + 0.03, len, g);
  if (segRec) segRec.push({o: g, len, d: [d0, d1], h: H});
  return g;
}
function sofa(len, x, z, ry, parent, cushions) {
  const g = new THREE.Group(); g.position.set(x, 0, z); g.rotation.y = ry || 0; (parent || root).add(g);
  g.userData.seatRy = (ry || 0) + Math.PI; g.userData.seatR = len / 2 + 0.25;   // its sitters face +z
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
// ============================================== 23 Dec: what the rooms are made of
// Shamroze: "existing 3D ... real bnade pics video dekh kr ... CCTV se bhi, real walls". Every wall was a
// brown plaster stretched over its whole length and nearly every floor the same blue-grey stone. Now:
//  - RS: the surfaces themselves. photo_*.webp are cut from his own phone photos (his yes, 23 Dec): a bare
//    patch, laid flat, its light taken out; rr_*.webp are drawn (walk_tools/real_tex.py). Each is laid at
//    its real size: a material with userData.m has its geometry's UVs in metres (metreUV);
//  - a wall is a little darker at its foot and under the ceiling (vertex colours, tallBox), has a skirting,
//    and a room has a ceiling, seen only from below (its back is not drawn, so from above nothing hides).
const RS = {}, RT = {files: [], got: {}};
// name, its colour until the picture is there, its tint on it, roughness, the pictures [colour, relief, gloss],
// their size in metres (0 = laid once on the whole piece), how strong the relief, a wall (shaded at foot and top)
function surf(k, flat, tint, rough, tx, unit, ns, vc) {
  const m = new THREE.MeshStandardMaterial({color: flat, roughness: rough, vertexColors: !!vc});
  m.userData = {m: unit ? 1 : 0, vc: vc ? 1 : 0, tx, tint, unit, ns: ns == null ? 1 : ns, flat};
  for (const f of tx) if (f && !RT.files.includes(f)) RT.files.push(f); return (RS[k] = m);
}
const cutOf = n => ['photo_' + n + '_diff', 'photo_' + n + '_nor'];
surf('paint', 0xe2dfd9, [1.02, 1.0, 0.97], 0.86, cutOf('stairs_paint'), [0.78, 0.78], 0.45, 1); M.wall = RS.paint;
surf('cement', 0xb9b3a9, [0.98, 0.97, 0.96], 0.88, cutOf('basement_cement'), [1.65, 1.4], 1.2, 1);
surf('comb', 0xc6cac8, [1, 1, 1], 0.7, ['rr_comb_diff', 'rr_comb_nor'], [1.6, 1.6], 0.8, 1);
surf('porcelain', 0xdcdad5, [0.82, 0.815, 0.81], 0.62, ['rr_porcelain_diff', 'rr_porcelain_nor', 'rr_porcelain_rough'], [2.4, 2.4], 0.5);
surf('cafetile', 0x857b70, [0.27, 0.246, 0.222], 0.8, ['rr_porcelain_diff', 'rr_porcelain_nor', 'rr_porcelain_rough'], [2.4, 2.4], 0.5);
surf('darktile', 0x39322e, [0.8, 0.78, 0.76], 0.5, cutOf('ways_darktile'), [1.8, 1.8], 1);
surf('greytile', 0x8a8782, [1.02, 1, 0.98], 0.95, ['rr_greytile_diff', 'rr_tile60_nor', 'rr_tile60_rough'], [2.4, 2.4], 0.4);
surf('lightplank', 0xa98f78, [1.1, 1.08, 1.04], 0.55, cutOf('lounge_plank'), [2.1, 1.2], 1);
surf('stone', 0xa89a8a, [1.02, 1, 0.97], 0.72, cutOf('basement_stone'), [2.4, 1.2], 1);
surf('stoneD', 0x7d736a, [0.72, 0.68, 0.63], 0.72, cutOf('basement_stone'), [2.4, 1.2], 1);
surf('slat', 0xc49d78, [1.12, 1.1, 1.0], 0.6, cutOf('ways_oak'), [0.6, 1.04], 1);
surf('turf', 0x3f8a33, [1.02, 1.2, 1.1], 1, ['photo_courtyard_turf_diff'], [0.62, 0.76]);
surf('turfD', 0x2f6a28, [0.72, 0.86, 0.72], 1, ['photo_courtyard_turf_diff'], [0.62, 0.76]);      // (24 Dec: Cyber Security's carpet of it, darker by its camera)
surf('felt', 0x1f4a26, [0.55, 0.62, 0.8], 1, ['photo_courtyard_turf_diff'], [0.62, 0.76]);                  // the dark green strips by the doors
surf('ash', 0xe9e4d8, [0.9, 0.87, 0.82], 0.5, cutOf('reception_ash'), [0.576, 0.7], 1);
surf('oakT', 0xc9a77c, [0.8, 0.62, 0.42], 0.5, cutOf('reception_ash'), [0.576, 0.7], 1);                 // the cafe's and the shelves' light oak
surf('carpet', 0x403b38, [1.0, 1.0, 1.02], 1, ['rr_carpet_diff'], [2, 2]);                                 // the Board Room's herringbone carpet planks
surf('stonewall', 0xa39b92, [2.1, 1.94, 1.8], 0.95, ['rr_stonewall_diff', 'rr_stonewall_nor'], [2.4, 2.4], 1.8);   // the cafe's wall of grey stone blocks
surf('brick', 0xcb7453, [0.94, 0.92, 0.92], 0.85, ['rr_brick_diff', 'rr_brick_nor'], [1.6, 1.6], 1.4);       // the basement's terracotta wall
surf('coral', 0xc2503c, [1.12, 1.1, 1.05], 0.6, cutOf('reception_coral'), [0.75, 1.22], 1);
surf('rosette', 0xb9b1a2, [1.4, 1.36, 1.27], 0.9, cutOf('reception_rosette'), [0.66, 0.62], 2.6);
surf('mosaic', 0x223a66, [1.1, 1.1, 1.12], 0.4, cutOf('reception_mosaic'), 0, 1);
surf('rug', 0xb8ada0, [0.92, 0.9, 0.88], 1, cutOf('reception_rug'), 0, 1);
surf('stairwood', 0x9a5a38, [0.74, 0.67, 0.65], 0.5, cutOf('stairs_wood'), 0, 1);
// plain ones: skirtings (white, the offices' grey tile, the corridors' dark), the ceilings
const plainS = (c, r, o) => new THREE.MeshStandardMaterial(Object.assign({color: c, roughness: r}, o || {}));
RS.skW = plainS(0xe6e3dd, 0.5); RS.skG = plainS(0x7d7a75, 0.7); RS.skD = plainS(0x332d2a, 0.6);
RS.ceil = plainS(0xf3f2ee, 0.95, {emissive: 0xf3f2ee, emissiveIntensity: 0.42}); RS.ceilD = plainS(0x1b1c1e, 0.95);
RS.frame = plainS(0xe4e6e5, 0.38, {metalness: 0.25});                              // the glass's white aluminium profiles
RS.chair = plainS(0xffffff, 0.74, {vertexColors: true, side: THREE.FrontSide}); RS.cloth = plainS(0xffffff, 1, {vertexColors: true, side: THREE.FrontSide}); RS.nylon = plainS(0x202225, 0.55);
RS.steel = plainS(0xc3c6c9, 0.28, {metalness: 0.85});
RS.film = plainS(0xc4d2cb, 0.4, {side: THREE.DoubleSide});                     // the frosted film on the meeting rooms' glass
RS.screen = plainS(0x1a1d24, 0.14); RS.velvet = plainS(0x25506f, 0.95); RS.cream = plainS(0xcac3b5, 0.9); RS.black = plainS(0x17181a, 0.5);
RS.joint = plainS(0xa9a49c, 0.9);                                              // the thin lines between wall panels
// the open terrace's tiles, in his cafe video: pale grey, 1.2 x 0.3 m, laid staggered, thin dark joints between
RS.terrace = plainS(0xd2d2d2, 0.7, {map: tex(512, 512, (c, w, h) => { const q = rnd(951); c.fillStyle = '#5a5855'; c.fillRect(0, 0, w, h);
  for (let j = 0; j < 8; j++) for (let i = -1; i < 2; i++) { const v = 188 + q() * 14, x = i * 256 + (j % 3) * 85, y = j * 64; c.fillStyle = 'rgb(' + [v, v - 2, v - 5].map(Math.round) + ')'; for (const s of [0, w]) c.fillRect(x + 1 + s, y + 1, 254, 62);
    for (let k = 0; k < 22; k++) { c.fillStyle = q() < 0.5 ? 'rgba(120,116,110,.07)' : 'rgba(255,255,255,.08)'; c.fillRect(x + q() * 200, y + 2 + q() * 56, 20 + q() * 50, 1 + q() * 3); } } }, [1 / 2.4, 1 / 2.4])}); RS.terrace.userData.m = 1;
function dressSurf(got) {
  RT.files.forEach((n, i) => { if (got && got[i]) RT.got[n] = got[i]; }); const X = RT.got;
  for (const k of Object.keys(RS)) { const m = RS[k], u = m.userData, tx = u.tx; if (!tx || !X[tx[0]]) continue;
    for (const f of tx) if (X[f]) { if (u.unit) X[f].repeat.set(1 / u.unit[0], 1 / u.unit[1]); else { X[f].wrapS = X[f].wrapT = THREE.RepeatWrapping; X[f].repeat.set(-1, 1); } }      // (the building is drawn mirrored)
    m.map = X[tx[0]]; m.color.setRGB(...u.tint);
    if (X[tx[1]]) { m.normalMap = X[tx[1]]; m.normalScale.set(u.ns, u.ns); }
    if (X[tx[2]] && !phone) m.roughnessMap = X[tx[2]];
    u.real = true; m.needsUpdate = true; }
}
// 24 Dec: a phone does not take the forty pictures at its start. What is about to be shown is looked through for the
// surfaces it is made of (a room's own tinted copies too), their pictures are fetched, and put on when they come;
// letGo() lets them go again with the last thing made of them.
const surfAsk = new Map();
function surfOf(f) {
  if (RT.got[f]) return Promise.resolve(RT.got[f]); let p = surfAsk.get(f); if (p) return p;
  p = picture(f, f.endsWith('_diff')).then(t => { surfAsk.delete(f); if (t) { RT.got[f] = t; t.onUpdate = () => { t.onUpdate = null; if (t.image && t.image.close) t.image.close(); }; } return t; });      // (on the graphics card: not kept twice) surfAsk.set(f, p); return p;
}
function surfNeed(tops) {           // -> null when nothing is missing, else a promise of it put on
  if (!phone || SAFE > 1) return null; const mats = new Set();
  for (const g of tops) if (g) g.traverse(o => { const m = o.material; if (m && !Array.isArray(m) && m.userData.tx && !m.map && !m.userData.none) mats.add(m); });
  if (!mats.size) return null; const files = new Set(); for (const m of mats) m.userData.tx.forEach((f, i) => { if (f && i < 1) files.add(f); });      // (their colours; no relief on a phone)
  return Promise.all([...files].map(surfOf)).then(() => { for (const m of mats) surfPut(m); invalidate(300); });
}
function surfPut(m) {
  const u = m.userData, X = RT.got, a = X[u.tx[0]], b = X[u.tx[1]]; if (!a) { u.none = 1; return; }
  for (const t of [a, b]) if (t) { if (u.unit) t.repeat.set(1 / u.unit[0], 1 / u.unit[1]); else t.repeat.set(-1, 1); }
  if (m.color.getHex() === u.flat) m.color.setRGB(...u.tint); m.map = a; if (b) { m.normalMap = b; m.normalScale.set(u.ns, u.ns); } u.real = true; m.needsUpdate = true;
}
const shownTops = () => [...D.rooms.map(r => groups[r.name]), ...Object.values(parts)].filter(g => g.visible);
let surfT = 0;
function surfSoon() { if (phone && !surfT) surfT = setTimeout(() => { surfT = 0; if (!J.drawn) surfNeed(shownTops()); }, 0); }     // (one place, or the walk: its pieces are drawn themselves)
// UVs in metres, by which way each face looks (the pieces are made round their own middle)
function metreUV(geo, vc) {
  const p = geo.attributes.position, n = geo.attributes.normal, uv = geo.attributes.uv;
  for (let i = 0; i < p.count; i++) { const ax = Math.abs(n.getX(i)), ay = Math.abs(n.getY(i)), az = Math.abs(n.getZ(i));
    if (ay > ax && ay > az) uv.setXY(i, p.getX(i), p.getZ(i)); else if (ax > az) uv.setXY(i, p.getZ(i), p.getY(i)); else uv.setXY(i, p.getX(i), p.getY(i)); }
  if (vc && !geo.attributes.color) whiteOf(geo); return geo;
}
function whiteOf(geo) { geo.setAttribute('color', new THREE.BufferAttribute(new Float32Array(geo.attributes.position.count * 3).fill(1), 3)); return geo; }
// a glass door in a glass wall: its white stiles and the long steel pull handles, one each side
function glassDoor(g, a, b) {
  for (const p of [a, b]) box(0.045, 2.22, 0.075, RS.frame, p, 1.11, 0, g);
  for (const s of [-1, 1]) { cyl(0.014, 0.014, 0.52, RS.steel, b - 0.13, 1.12, s * 0.06, g, 8); for (const y of [0.95, 1.29]) box(0.018, 0.018, 0.055, RS.steel, b - 0.13, y, s * 0.032, g); }
}
// a full-height wall or column: rows of vertices where the light falls off, at its foot and under the ceiling
const SHADE = [[0, 0.66], [0.07, 0.82], [0.38, 1], [-0.42, 1], [-0.08, 0.92], [0, 0.8]];
function tallBox(w, h, d) {
  const g = new THREE.BoxGeometry(w, h, d, 1, 5, 1), p = g.attributes.position; whiteOf(g); const c = g.attributes.color;
  for (let i = 0; i < p.count; i++) { const k = Math.round((p.getY(i) / h + 0.5) * 5), [o, v] = SHADE[k];
    p.setY(i, (k < 3 ? -h / 2 : h / 2) + o); c.setXYZ(i, v, v * (k ? 1 : 0.985), v * (k ? 1 : 0.97)); }
  return g;
}
// the place being built, and what it has: its floor, its skirting, its ceiling
let roomNow = null;
const FLOORS_OF = {'140-H Reception': 'porcelain', '140-H Board Room': 'carpet', 'Main Lobby': 'porcelain', 'Marketing': 'greytile', 'Admin Room': 'greytile', 'AutoOS': 'greytile', 'Creative Room': 'greytile', 'Wellows': 'greytile',
  'HR Room': 'greytile', 'IT Head Room': 'greytile', 'Small Meeting Room': 'lightplank', 'Left Lane': 'darktile', 'Back Passage': 'darktile', 'UPS Room': 'greytile', 'H Stairs': 'darktile',
  'Meeting Pod': 'lightplank', 'Old Finance Room': 'greytile', 'Cyber Security Room': 'turfD', 'Courtyard': 'darktile', 'Room 17': 'greytile', 'Room 18': 'greytile', 'Data Centre Operations': 'greytile',
  'DR Rooms Lobby': 'darktile', 'First Floor Corridor': 'darktile', 'First Floor Lobby': 'darktile', 'H First Floor Lobby': 'lightplank', 'H First Floor Sitting Area': 'turf',
  'Basement': 'stone', 'DL Department': 'stone', 'Basement Meeting Room': 'stoneD', 'Prompt Cafe': 'cafetile', 'Pantry': 'cafetile', 'Mosque': 'porcelain', 'Ablution Area': 'porcelain',
  'Cafe Shoe Rack': 'porcelain', 'Prompt Cafe Gate': 'porcelain', 'Cafe Hand Washing': 'porcelain', 'Gaming Area': 'terrace'};
const floorOfRoom = r => is141 ? null : RS[FLOORS_OF[r.name]] || null;
const SKIRT = {porcelain: 'skW', cafetile: 'skW', darktile: 'skD', greytile: 'skG', lightplank: 'skD', turf: 'skD', turfD: 'skD', carpet: 'skD', stone: null, stoneD: null};
function skirt(a, b, g) { if (!roomNow || b - a < 0.05) return; const k = SKIRT[FLOORS_OF[roomNow.name]]; if (!k || is141) return;
  box(b - a, 0.1, 0.146, RS[k], (a + b) / 2, 0.05, 0, g).castShadow = false; }
const CEIL_KIND = new Set(['reception', 'boardroom', 'lobby', 'openoffice', 'admin', 'mosque', 'pantry', 'datacentre', 'lounge', 'corridor', 'ups', 'coffee', 'inverter', 'shoerack', 'ablution', 'advisor', 'gcr', 'washroom', 'hall', 'cafe']);
function ceiling(r, g) {
  if (!is141 && r.kind === 'cafe') return cafeCeiling(r, g);
  if (is141 || !CEIL_KIND.has(r.kind) || (r.kind === 'openoffice' && ((rooms[r.name] || r).level || 0) < 0 && 0)) return;
  const dark = r.kind === 'cafe' || (r.kind === 'openoffice' && ((rooms[r.name] || r).level || 0) < 0);
  const c = plane(r.w, r.d, dark ? RS.ceilD : RS.ceil, r.w / 2, H - 0.004, r.d / 2, 0, g); c.rotation.x = Math.PI / 2; c.receiveShadow = false; c.userData.noAO = true;
}
// a split AC as the pictures show them: a rounded white body, the line under its front panel, the dark
// louvre below, a small mark (the same on both faces: it is hung either way round). Made once and shared
let ACG = null;
function splitShape(o) {
  if (!o.isMesh || !o.geometry.parameters) return; o.geometry.computeBoundingBox(); const s = o.geometry.boundingBox.getSize(new THREE.Vector3());
  if (Math.abs(s.y - 0.3) > 0.03 || Math.abs(Math.max(s.x, s.z) - 1) > 0.06 || Math.min(s.x, s.z) > 0.3) return;
  if (!ACG) { const sh = new THREE.Shape(), pts = [[-0.055, -0.15], [0.055, -0.15], [0.1, -0.125], [0.112, -0.085], [0.112, 0.115], [0.095, 0.145], [0.07, 0.15], [-0.07, 0.15], [-0.095, 0.145], [-0.112, 0.115], [-0.112, -0.085], [-0.1, -0.125]];
    pts.forEach(([a, b], i) => i ? sh.lineTo(a, b) : sh.moveTo(a, b));
    const L = [toned(new THREE.ExtrudeGeometry(sh, {depth: 0.98, bevelEnabled: false}).translate(0, 0, -0.49).rotateY(Math.PI / 2), 1)];
    for (const q of [-1, 1]) L.push(toned(new THREE.BoxGeometry(0.86, 0.006, 0.05).rotateX(q * -1.02).translate(0, -0.107, q * 0.108), 0.09), toned(new THREE.BoxGeometry(0.98, 0.004, 0.002).translate(0, -0.078, q * 0.1125), 0.45),
      toned(new THREE.BoxGeometry(0.05, 0.014, 0.002).translate(0.4, -0.055, q * 0.1125), 0.35), toned(new THREE.BoxGeometry(0.9, 0.003, 0.03).rotateX(q * -0.7).translate(0, -0.12, q * 0.112), 0.75));
    ACG = mergeGeometries(L, false); RS.ac = plainS(0xe6e4de, 0.45, {vertexColors: true}); }
  if (s.z > s.x) o.rotation.y += Math.PI / 2; o.geometry = ACG; o.material = RS.ac;
}
// a piece ready to be joined with others: no index, a uv, one shade (v) or colour (a hex) in its vertices
function toned(geo, v) {
  geo = geo.index ? geo.toNonIndexed() : geo; whiteOf(geo); const c = geo.attributes.color, k = v > 1 ? new THREE.Color(v) : null;
  for (let i = 0; i < c.count; i++) c.setXYZ(i, k ? k.r : v, k ? k.g : v, k ? k.b : v);
  if (!geo.attributes.uv) geo.setAttribute('uv', new THREE.BufferAttribute(new Float32Array(c.count * 2), 2)); return geo;
}
// the lobby's pendant: two black hexagon frames, their light inside, hung aslant on thin wires from a black disc
function hexPendant(x, z, g) {
  const p = new THREE.Group(); g.add(p); cyl(0.2, 0.2, 0.025, M.black, x, H - 0.013, z, p, 28);
  for (const [rad, y, tilt, turn] of [[0.46, 2.32, 0.09, 0.1], [0.34, 2.24, -0.2, 0.55]]) {
    for (const [R, t, m] of [[rad, 0.024, M.black], [rad - 0.022, 0.008, M.shelfLight]]) { const q = new THREE.Mesh(new THREE.TorusGeometry(R, t, 4, 6), m); q.rotation.set(Math.PI / 2 + tilt, tilt, turn); q.position.set(x, y, z); q.castShadow = m === M.black; p.add(q); }
    for (let i = 0; i < 3; i++) { const a = i * 2.1 + turn, w = cyl(0.0025, 0.0025, 1, M.dark, 0, 0, 0, p, 4), A = new THREE.Vector3(x + Math.cos(a) * 0.12, H - 0.02, z + Math.sin(a) * 0.12), B = new THREE.Vector3(x + Math.cos(a) * rad * 0.93, y, z + Math.sin(a) * rad * 0.93);
      w.position.copy(A).lerp(B, 0.5); w.scale.y = A.distanceTo(B); w.quaternion.setFromUnitVectors(new THREE.Vector3(0, 1, 0), B.sub(A).normalize()); w.castShadow = false; } }
  return p;
}
// the lobby's table: warm timber boards round a bed of moss, a sheet of glass over it on square steel legs
function mossTable(x, z, ry, g) {
  const t = new THREE.Group(); t.position.set(x, 0, z); t.rotation.y = ry; g.add(t);
  if (!RS.plankO) RS.plankO = plainS(0xb3683c, 0.55);
  for (const s of [-1, 1]) { for (const y of [0.24, 0.335]) box(1.3, 0.09, 0.025, RS.plankO, 0, y, s * 0.31, t); for (const y of [0.24, 0.335]) box(0.025, 0.09, 0.6, RS.plankO, s * 0.65, y, 0, t); }
  const q = rnd(424), moss = new THREE.PlaneGeometry(1.28, 0.6, 22, 11); moss.rotateX(-Math.PI / 2); { const p = moss.attributes.position; for (let i = 0; i < p.count; i++) p.setY(i, 0.395 + q() * 0.055); } metreUV(moss); moss.computeVertexNormals();
  const mm = new THREE.Mesh(moss, RS.turf); mm.receiveShadow = true; t.add(mm);
  for (let i = 0; i < 46; i++) { const e = q() < 0.7, l = box(0.028, 0.004, 0.02, i % 3 ? RS.turf : RS.moss, e ? (q() - 0.5) * 1.3 : (q() < 0.5 ? -1 : 1) * 0.665, 0.36 + q() * 0.07, e ? (q() < 0.5 ? -1 : 1) * (0.32 + q() * 0.02) : (q() - 0.5) * 0.6, t); l.rotation.set(q() * 2, q() * 3, q() * 2); l.castShadow = false; }
  const top = box(1.36, 0.012, 0.68, M.glass, 0, 0.475, 0, t); top.castShadow = false;
  for (const sx of [-1, 1]) for (const sz of [-1, 1]) { box(0.05, 0.47, 0.05, RS.steel, sx * 0.655, 0.235, sz * 0.315, t); box(0.056, 0.03, 0.056, M.black, sx * 0.655, 0.015, sz * 0.315, t); }
  box(0.2, 0.05, 0.12, M.black, 0.1, 0.505, 0, t);
  return t;
}
RS.moss = plainS(0xa7b13c, 0.95);
// ============================================== (end of 23 Dec's block)
// Its back is on +z: the sitter faces -z (1 Dec: run(), the meeting table,
// the Board Room and the data centre had turned theirs to the desk)
// 23 Dec (Shamroze: "chairs, furniture ... it should look real"), from his photos and the rooms' own cameras.
// Every kind is made once and shared, its colours in its vertices, one material for all: a room's chairs are one
// draw call. Heights: every office chair's seat 0.51 m, the cafe's shell 0.48, desks and tables 0.77.
//   work   the offices' black high back: a tall curved cushioned back with its head roll, T arms
//   loop   the basement's: the same with closed loop arms
//   board  the Board Room's: white frame, white mesh in front and black behind, orange seat and head rest
//   sled   the meeting pods': a bent steel tube, white back, black arm pads
//   mesh   the Small Meeting Room's: a low back of see-through net in a black frame, a ring for the loins, loop arms
function officeChair(x, z, ry, parent, seat, back, kind) {
  const g = new THREE.Group(), low = roomNow && ((rooms[roomNow.name] || roomNow).level || 0) < 0 && !is141, sled = roomNow && SLED.has(roomNow.name), t = still3(x, z, ry);
  g.position.set(x, 0, z); g.rotation.y = ry || 0; (parent || root).add(g); g.userData.seatRy = ry || 0;      // (the sitter's place and facing: the desk's, whatever the chair's own small turn)
  const k = chairKind(kind || sled ? kind || 'sled' : seat !== back ? 'board' : low ? 'loop' : 'work', (seat === M.black || seat === M.dark) ? 0x292a2e : seat.color ? seat.color.getHex() : 0x292a2e);
  for (const [geo, mat] of [[k.g, RS.chair], [k.s, RS.steel], [k.n, RS.net]]) if (geo) { const m = new THREE.Mesh(geo, mat); m.castShadow = m.receiveShadow = true; m.rotation.y = t[0]; m.position.z = t[1]; g.add(m); }
  return g;
}
const SLED = new Set(['Meeting Pod']);
// how a chair was left: most nearly straight, some pushed in to the desk, a few turned away (the same each load)
function still3(x, z, ry) { let h = Math.sin(x * 12.9898 + z * 78.233 + (ry || 0) * 3.7) * 43758.5453; h -= Math.floor(h); let q = Math.sin(h * 991.7) * 7919.1; q -= Math.floor(q);
  return is141 ? [0, 0] : h < 0.55 ? [(q - 0.5) * 0.24, 0] : h < 0.8 ? [(q - 0.5) * 0.14, -0.1] : [(q < 0.5 ? -1 : 1) * (0.28 + 0.22 * q), 0.05]; }
// the normals of corners that lie on each other averaged: a soft edge
function smoothN(geo) { geo.computeVertexNormals(); const p = geo.attributes.position, n = geo.attributes.normal, S = {}, K = [];
  for (let i = 0; i < p.count; i++) { const k = Math.round(p.getX(i) * 2e4) + ',' + Math.round(p.getY(i) * 2e4) + ',' + Math.round(p.getZ(i) * 2e4), s = S[k] || (S[k] = [0, 0, 0]); K.push(s); s[0] += n.getX(i); s[1] += n.getY(i); s[2] += n.getZ(i); }
  for (let i = 0; i < p.count; i++) { const s = K[i], l = Math.hypot(...s) || 1; n.setXYZ(i, s[0] / l, s[1] / l, s[2] / l); } return geo; }
// a cushion: round in plan (c: 0 square, 1 a disc), domed, its edge soft; f then bends it
function pad(w, h, d, nx, nz, c, f) { const g = new THREE.BoxGeometry(w, h, d, nx, 2, nz), p = g.attributes.position;
  for (let i = 0; i < p.count; i++) { const u = p.getX(i) / w * 2, v = p.getZ(i) / d * 2, s = Math.round(p.getY(i) / h * 2), e = Math.pow(Math.max(Math.abs(u), Math.abs(v)), 6), k = s ? 1 - 0.06 * e : 1;
    const q = [w / 2 * u * Math.sqrt(1 - 0.5 * c * v * v) * k, s * h / 2 * (1 - 0.42 * e), d / 2 * v * Math.sqrt(1 - 0.5 * c * u * u) * k]; const r = f ? f(...q, u, v) : q; p.setXYZ(i, r[0], r[1], r[2]); }
  return smoothN(g); }
const curve3 = (pts, closed) => new THREE.CatmullRomCurve3(pts.map(p => new THREE.Vector3(...p)), !!closed, 'catmullrom', 0.5);
const tube = (pts, r, n, seg, closed) => new THREE.TubeGeometry(curve3(pts, closed), n, r, seg || 6, !!closed);
const moved = (geo, x, y, z, rx, ry, rz) => { if (rz) geo.rotateZ(rz); if (rx) geo.rotateX(rx); if (ry) geo.rotateY(ry); return geo.translate(x || 0, y || 0, z || 0); };
// one shade (0..1) or colour (hex) for a piece, darker where it looks down, ready to be joined
function inked(geo, v) { geo = geo.index ? geo.toNonIndexed() : geo; const n = geo.attributes.normal, c = new THREE.Color(v), a = new Float32Array(n.count * 3);
  for (let i = 0; i < n.count; i++) { const k = 0.62 + 0.38 * Math.min(1, n.getY(i) + 1); a[i * 3] = c.r * k; a[i * 3 + 1] = c.g * k; a[i * 3 + 2] = c.b * k; }
  geo.setAttribute('color', new THREE.BufferAttribute(a, 3)); for (const q of Object.keys(geo.attributes)) if (!['position', 'normal', 'uv', 'color'].includes(q)) geo.deleteAttribute(q); return geo; }
const CHK = {};
function chairKind(kind, col) {
  const id = kind + col; if (CHK[id]) return CHK[id]; let N = null;
  const B = (w, h, d, a, b, c) => new THREE.BoxGeometry(w, h, d, a, b, c), C = (a, b, h, n) => new THREE.CylinderGeometry(a, b, h, n || 8), L = [], S = [], add = (geo, v) => L.push(inked(geo, v)), clip = v => Math.max(0, Math.min(1, v));
  const NY = 0x18191b, white = 0xdcdbd7, orange = 0xe0562a;
  const seatPad = v => add(moved(pad(0.52, 0.095, 0.51, 8, 7, 0.62, (X, Y, Z, u) => [X, Y - (Z < -0.12 ? Math.pow((-Z - 0.12) / 0.125, 2) * 0.034 : 0) + 0.012 * u * u, Z]), 0, 0.463, 0), v);
  const star = steel => {                                               // the five-star foot on its castors, the gas lift, the plate under the seat
    const put = steel ? (geo => S.push(geo.toNonIndexed())) : (geo => add(geo, NY));
    for (let i = 0; i < 5; i++) { const a = i * Math.PI * 2 / 5 + 0.31, leg = B(0.29, 0.034, 0.05, 3), p = leg.attributes.position;
      for (let j = 0; j < p.count; j++) { const t = p.getX(j) / 0.29 + 0.5; p.setXYZ(j, p.getX(j) + 0.17, p.getY(j) * (1 - 0.35 * t) + 0.118 - 0.044 * t * t, p.getZ(j) * (1.1 - 0.45 * t)); } leg.computeVertexNormals(); put(moved(leg, 0, 0, 0, 0, a));
      add(moved(C(0.027, 0.027, 0.042, 9), Math.cos(a) * 0.3, 0.027, -Math.sin(a) * 0.3, Math.PI / 2, a + 0.9 * i), 0x121314); add(moved(B(0.022, 0.03, 0.022), Math.cos(a) * 0.3, 0.064, -Math.sin(a) * 0.3), NY); }
    put(moved(C(0.034, 0.045, 0.07, 10), 0, 0.12, 0)); put(moved(C(0.022, 0.022, 0.13, 8), 0, 0.33, 0)); add(moved(C(0.03, 0.032, 0.14, 9), 0, 0.22, 0), NY);
    add(moved(B(0.19, 0.045, 0.27), 0, 0.404, 0.03), NY); add(moved(B(0.13, 0.01, 0.018), 0.2, 0.402, -0.02, 0, 0, -0.12), NY); };
  if (kind === 'work' || kind === 'loop') {
    seatPad(col);
    add(moved(pad(0.52, 0.075, 0.75, 8, 13, 0.2, (X, Y, Z, u, v) => { const t0 = 0.5 - v / 2, t = t0 + 0.1 * Math.sin(Math.PI * t0), e = clip((t - 0.8) / 0.2), w = 0.82 + 0.18 * Math.sin(Math.PI * Math.min(0.5, t * 0.75)) - 0.08 * Math.pow(clip((t - 0.62) / 0.38), 2) - 0.3 * (1 - Math.sqrt(1 - 0.96 * e * e));
      return [X * w, 0.75 * (t - 0.5) - 0.055 * u * u * e * e, -Y + 0.16 * (t - 0.5) - 0.045 * Math.sin(Math.PI * clip(t / 0.6)) - 0.03 * Math.sin(Math.PI * clip((t - 0.63) / 0.42)) - 0.045 * u * u]; }), 0, 0.875, 0.315), col);
    add(moved(B(0.09, 0.3, 0.022, 1, 3, 1), 0, 0.535, 0.3, 0.14), NY); add(moved(B(0.09, 0.022, 0.2), 0, 0.398, 0.2), NY); star(false);
    for (const s of [-1, 1]) if (kind === 'work') { add(moved(B(0.13, 0.018, 0.06), s * 0.225, 0.412, 0.035), NY); add(moved(B(0.028, 0.225, 0.055), s * 0.283, 0.522, 0.035, 0, 0, s * 0.03), NY);
        add(moved(pad(0.082, 0.026, 0.255, 2, 4, 0.55, (X, Y, Z) => [X, Y - 0.5 * Z * Z, Z]), s * 0.283, 0.655, 0.01), 0x222326); }
      else add(tube([[s * 0.235, 0.425, 0.13], [s * 0.285, 0.5, 0.17], [s * 0.292, 0.64, 0.14], [s * 0.292, 0.672, 0.02], [s * 0.292, 0.655, -0.13], [s * 0.285, 0.585, -0.185], [s * 0.275, 0.5, -0.12], [s * 0.235, 0.425, -0.07]], 0.017, 16, 6), 0x202124);
  } else if (kind === 'mesh') {
    seatPad(0x1c1d1f); star(false); const zb = (X, y) => 0.262 + 0.16 * (y - 0.6) - 0.045 * Math.sin(Math.PI * clip((y - 0.6) / 0.44)) - 0.5 * X * X, on = pts => pts.map(([X, y]) => [X, y, zb(X, y)]);
    const rim = [[0, 1.045], [0.13, 1.043], [0.195, 1.028], [0.222, 0.985], [0.212, 0.86], [0.192, 0.72], [0.17, 0.622], [0.13, 0.598], [0, 0.592]];
    add(tube(on(rim.concat(rim.slice(1, -1).reverse().map(([a, b]) => [-a, b]))), 0.0155, 40, 6, true), 0x1b1c1e);
    add(tube(on([[0, 0.79], [0.075, 0.782], [0.1, 0.72], [0.075, 0.66], [0, 0.652], [-0.075, 0.66], [-0.1, 0.72], [-0.075, 0.782]]).map(([a, b, c]) => [a, b, c + 0.02]), 0.011, 24, 5, true), 0x1b1c1e);
    const sh = new THREE.PlaneGeometry(2, 1, 6, 8), p = sh.attributes.position; for (let i = 0; i < p.count; i++) { const y = 0.6 + (p.getY(i) + 0.5) * 0.44, X = p.getX(i) * (0.168 + 0.052 * clip((y - 0.6) / 0.36) - 0.03 * clip((y - 1.0) / 0.045)); p.setXYZ(i, X, y, zb(X, y)); } sh.computeVertexNormals(); N = inked(sh, 0xffffff);
    if (!RS.net) RS.net = plainS(0x26272a, 0.9, {transparent: true, opacity: 0.62, side: THREE.DoubleSide, depthWrite: false});
    add(moved(B(0.075, 0.24, 0.02, 1, 3, 1), 0, 0.5, 0.268, 0.06), NY); add(moved(B(0.075, 0.022, 0.2), 0, 0.398, 0.18), NY);
    for (const s of [-1, 1]) { add(tube([[s * 0.225, 0.425, 0.1], [s * 0.28, 0.5, 0.165], [s * 0.29, 0.6, 0.16], [s * 0.29, 0.652, 0.08], [s * 0.29, 0.652, -0.1], [s * 0.285, 0.58, -0.17], [s * 0.27, 0.49, -0.11], [s * 0.225, 0.425, -0.05]], 0.016, 18, 6), 0x1b1c1e);
      add(moved(pad(0.066, 0.024, 0.25, 2, 4, 0.55), s * 0.29, 0.662, -0.01), 0x202124); }
  } else if (kind === 'board') {
    seatPad(orange); star(true);
    const zb = (X, y) => 0.235 + 0.2 * (y - 0.55) - 0.05 * Math.sin(Math.PI * clip((y - 0.55) / 0.42)) - 0.55 * X * X;     // the back's bend
    const on = pts => pts.map(([X, y]) => [X, y, zb(X, y)]), rim = [[0, 1.13], [0.15, 1.125], [0.215, 1.07], [0.225, 0.95], [0.2, 0.8], [0.165, 0.68], [0.14, 0.585], [0.07, 0.555]];
    add(tube(on(rim.concat(rim.slice(1).reverse().map(([a, b]) => [-a, b]))), 0.016, 34, 6, true), white);
    const half = y => { let k = 0.05; for (let i = 0; i < rim.length - 1; i++) { const [a, b] = rim[i], [c, d] = rim[i + 1]; if (y <= b && y >= d) k = a + (c - a) * (b - y) / Math.max(1e-6, b - d); } return k - 0.004; };
    for (const [s, v] of [[0, 0xe6e6e3], [1, 0x1a1b1d]]) { const sh = new THREE.PlaneGeometry(2, 1, 6, 9), p = sh.attributes.position; for (let i = 0; i < p.count; i++) { const y = 0.56 + (p.getY(i) + 0.5) * 0.565, X = p.getX(i) * half(y); p.setXYZ(i, s ? X : -X, y, zb(X, y) + (s ? 0.006 : -0.004)); }
      sh.computeVertexNormals(); add(sh, v); }
    for (const s of [-1, 1]) add(tube([[s * 0.13, 1.12], [s * 0.075, 0.98], [s * 0.05, 0.84], [s * 0.075, 0.7], [s * 0.12, 0.57]].map(([X, y]) => [X, y, zb(X, y) + 0.022]), 0.011, 10, 5), white);
    add(moved(pad(0.2, 0.026, 0.09, 4, 2, 0.4), 0, 0.79, zb(0, 0.79) + 0.03, Math.PI / 2), 0x26272a); add(moved(B(0.055, 0.24, 0.028), 0, 0.5, 0.262, 0.12), white); add(moved(B(0.06, 0.026, 0.18), 0, 0.395, 0.18), NY);
    add(moved(B(0.05, 0.13, 0.016), 0, 1.165, 0.36, 0.1), white); add(moved(pad(0.28, 0.05, 0.155, 6, 4, 0.4, (X, Y, Z, u) => [X, Y + 0.035 * u * u, Z]), 0, 1.255, 0.335, Math.PI / 2 - 0.12), orange);
    add(moved(pad(0.25, 0.018, 0.13, 5, 3, 0.5, (X, Y, Z, u) => [X, Y + 0.03 * u * u, Z]), 0, 1.252, 0.372, Math.PI / 2 - 0.12), white);
    for (const s of [-1, 1]) { add(moved(B(0.13, 0.02, 0.07), s * 0.225, 0.412, 0.04), white); add(moved(B(0.03, 0.225, 0.07), s * 0.285, 0.522, 0.04, 0, 0, s * 0.04), white); add(moved(pad(0.085, 0.028, 0.25, 2, 4, 0.5), s * 0.287, 0.655, 0.0), 0x222326); }
  } else {                                                              // the sled
    add(moved(pad(0.46, 0.05, 0.45, 5, 5, 0.3), 0, 0.485, -0.01), 0x202124);
    add(moved(pad(0.45, 0.04, 0.42, 5, 5, 0.3, (X, Y, Z, u) => [X, Y + 0.03 * u * u, Z]), 0, 0.78, 0.25, Math.PI / 2 - 0.14), kind === 'sledK' ? 0x202124 : white);
    const path = [[-0.19, 0.93, 0.302], [-0.215, 0.74, 0.275], [-0.245, 0.665, 0.16], [-0.25, 0.655, -0.17], [-0.25, 0.55, -0.23], [-0.25, 0.1, -0.24], [-0.25, 0.014, -0.17], [-0.25, 0.014, 0.2]];
    S.push(tube(path.concat([[-0.2, 0.014, 0.245], [0.2, 0.014, 0.245]]).concat(path.slice().reverse().map(p => [-p[0], p[1], p[2]])), 0.0115, 64, 6).toNonIndexed());
    for (const s of [-1, 1]) add(moved(pad(0.05, 0.022, 0.24, 2, 3, 0.5), s * 0.25, 0.672, -0.02), 0x202124);
    S.push(B(0.5, 0.014, 0.014).translate(0, 0.45, -0.18).toNonIndexed(), B(0.5, 0.014, 0.014).translate(0, 0.45, 0.16).toNonIndexed());
  }
  return (CHK[id] = {g: mergeGeometries(L, false), s: S.length ? mergeGeometries(S, false) : null, n: N});
}
// the cafe's shell on oak legs: one bent sheet with a rim, its seat pad, four tapered legs and their rails (its back on -z)
function shellParts(col) {
  const id = 'shell' + col; if (CHK[id]) return CHK[id];
  const L = [], add = (geo, v) => L.push(inked(geo, v)), prof = curve3([[0, 0.415, 0.235], [0, 0.445, 0.17], [0, 0.438, 0.0], [0, 0.452, -0.12], [0, 0.51, -0.195], [0, 0.63, -0.225], [0, 0.745, -0.25], [0, 0.8, -0.27]]), NX = 9, NT = 12, q = new THREE.Vector3();
  const at = (u, t) => { prof.getPoint(t, q); const w = 0.205 + 0.03 * Math.sin(Math.PI * Math.min(1, t * 1.25)) - 0.075 * Math.pow(Math.max(0, (t - 0.72) / 0.28), 2) - 0.05 * Math.pow(Math.max(0, (0.2 - t) / 0.2), 2), b = Math.max(0, Math.min(1, (t - 0.42) / 0.2)), e = Math.pow(Math.abs(u), 2.6);
    return [w * u, q.y + e * (0.05 * (1 - b) * Math.min(1, 0.35 + t * 4) + 0.02 * b * (1 - t)), q.z + e * b * 0.105]; };
  const sheet = (off, flip) => { const g = new THREE.PlaneGeometry(1, 1, NX, NT), p = g.attributes.position; let i = 0; for (let j = 0; j <= NT; j++) for (let k = 0; k <= NX; k++) { const v = at((k / NX * 2 - 1) * (flip ? -1 : 1), j / NT); p.setXYZ(i++, ...v); }
    g.computeVertexNormals(); const n = g.attributes.normal; for (i = 0; i < p.count; i++) p.setXYZ(i, p.getX(i) + n.getX(i) * off, p.getY(i) + n.getY(i) * off, p.getZ(i) + n.getZ(i) * off); return g; };
  add(sheet(0.005, false), col); add(sheet(0.005, true), col);
  const rim = []; for (let j = 0; j <= NT; j++) rim.push(at(-1, j / NT)); for (let k = 1; k < 6; k++) rim.push(at(-1 + k / 3, 1)); for (let j = NT; j >= 0; j--) rim.push(at(1, j / NT)); for (let k = 5; k > 0; k--) rim.push(at(-1 + k / 3, 0));
  add(tube(rim, 0.0068, 44, 4, true), col); add(moved(pad(0.33, 0.028, 0.32, 4, 4, 0.5), 0, 0.463, 0.01), col);
  for (const sx of [-1, 1]) for (const sz of [-1, 1]) { const A = new THREE.Vector3(sx * 0.115, 0.425, sz * 0.1 + 0.0), Q = new THREE.Vector3(sx * 0.215, 0, sz * 0.205), l = new THREE.CylinderGeometry(0.021, 0.0125, A.distanceTo(Q), 6);
    l.applyQuaternion(new THREE.Quaternion().setFromUnitVectors(new THREE.Vector3(0, 1, 0), A.clone().sub(Q).normalize())); const m = A.add(Q).multiplyScalar(0.5); add(l.translate(m.x, m.y, m.z), 0xc79a68); }
  add(new THREE.BoxGeometry(0.3, 0.032, 0.022).translate(0, 0.395, 0.105), 0xc79a68); add(new THREE.BoxGeometry(0.3, 0.032, 0.022).translate(0, 0.395, -0.105), 0xc79a68); add(new THREE.BoxGeometry(0.022, 0.032, 0.24).translate(0.12, 0.4, 0), 0xc79a68); add(new THREE.BoxGeometry(0.022, 0.032, 0.24).translate(-0.12, 0.4, 0), 0xc79a68);
  return (CHK[id] = mergeGeometries(L, false));
}
// a pouf: a soft drum of cloth, its seam, a little sat in (col); d across, 0.42 high
function pouf(x, z, col, g, d) {
  const id = 'pouf' + col + d; if (!CHK[id]) { const R = (d || 0.62) / 2, pr = [[0, 0.405], [R * 0.6, 0.418], [R * 0.86, 0.405], [R * 0.97, 0.36], [R * 1.005, 0.3], [R * 1.01, 0.2], [R, 0.09], [R * 0.93, 0.03], [R * 0.86, 0.0]].reverse().map(p => new THREE.Vector2(...p));
    const L = [inked(new THREE.LatheGeometry(pr, 24), col)]; L.push(inked(new THREE.TorusGeometry(R * 0.945, 0.006, 4, 26).rotateX(Math.PI / 2).translate(0, 0.382, 0), new THREE.Color(col).multiplyScalar(0.8).getHex())); CHK[id] = mergeGeometries(L, false); }
  const m = new THREE.Mesh(CHK[id], RS.chair); m.position.set(x, 0, z); m.castShadow = m.receiveShadow = true; g.add(m); return m;
}
// the lounge's tub chair: brown cloth, sloping sides, the mustard roll across its back, a steel foot (its back on -z; the seat 0.43)
function tubChair(x, z, ry, g) {
  if (!CHK.tub) { const br = 0x4a3026, side = new THREE.Shape(); [[-0.38, 0.12], [0.38, 0.12], [0.38, 0.52], [0.33, 0.56], [-0.3, 0.66], [-0.38, 0.64]].forEach(([a, b], i) => i ? side.lineTo(a, b) : side.moveTo(a, b));
    const L = []; for (const s of [-1, 1]) L.push(inked(new THREE.ExtrudeGeometry(side, {depth: 0.1, bevelEnabled: true, bevelThickness: 0.018, bevelSize: 0.018, bevelSegments: 2}).rotateY(-Math.PI / 2).translate(s * 0.36 + 0.05, 0, 0), br));
    L.push(inked(moved(pad(0.6, 0.17, 0.68, 5, 5, 0.12), 0, 0.345, 0.03), br), inked(new THREE.BoxGeometry(0.62, 0.17, 0.72).translate(0, 0.205, 0), br), inked(new THREE.BoxGeometry(0.62, 0.32, 0.09).translate(0, 0.42, -0.33), br));
    L.push(inked(new THREE.CapsuleGeometry(0.098, 0.72, 4, 14).rotateZ(Math.PI / 2).translate(0, 0.725, -0.3), 0x81761f));
    CHK.tub = mergeGeometries(L, false); CHK.tubS = mergeGeometries([new THREE.CylinderGeometry(0.035, 0.035, 0.11, 12).translate(0, 0.065, 0), new THREE.BoxGeometry(0.46, 0.012, 0.46).translate(0, 0.007, 0)].map(q => q.toNonIndexed()), false); }
  const c = new THREE.Group(); c.position.set(x, 0, z); c.rotation.y = ry; g.add(c); c.userData.seatRy = ry + Math.PI;
  for (const [geo, mat] of [[CHK.tub, RS.cloth], [CHK.tubS, RS.steel]]) { const m = new THREE.Mesh(geo, mat); m.castShadow = m.receiveShadow = true; c.add(m); } return c;
}
// a sheet of the indigo tiles (0.3 m each, the Reception's), cut from the big wall at (u, v)
function tileSheet(w, h, x, y, z, ry, g, u, v) { const p = new THREE.PlaneGeometry(w, h), a = p.attributes.uv; for (let i = 0; i < 4; i++) a.setXY(i, (u || 0) + a.getX(i) * w / 2.4, (v || 0) + a.getY(i) * h / 2.4);
  const m = new THREE.Mesh(p, RS.mosaic); m.position.set(x, y, z); m.rotation.y = ry; m.receiveShadow = true; g.add(m); return m; }
// a box of tissues, as on every table here
function tissues(x, y, z, ry, g) { if (!CHK.tis) CHK.tis = mergeGeometries([inked(new THREE.BoxGeometry(0.22, 0.075, 0.115).translate(0, 0.038, 0), 0x26282b), inked(new THREE.BoxGeometry(0.222, 0.03, 0.117).translate(0, 0.04, 0), 0xcfcfca), inked(new THREE.ConeGeometry(0.045, 0.07, 5).rotateX(Math.PI).translate(0, 0.1, 0), 0xf2f1ed)], false);
  const m = new THREE.Mesh(CHK.tis, RS.chair); m.position.set(x, y, z); m.rotation.y = ry; m.receiveShadow = true; g.add(m); }
// the cafe's table: light oak tops of 1 to 1.2 m side by side, each on a black steel pedestal -- two flat posts between a foot plate and a head plate
function cafeTable(x, z, w, d, g, ry) { const n = Math.max(1, Math.round(w / 1.2)), m = w / n, t = new THREE.Group(); t.position.set(x, 0, z); t.rotation.y = ry || 0; g.add(t);
  for (let i = 0; i < n; i++) { const X = -w / 2 + (i + 0.5) * m; box(m - 0.006, 0.032, d, RS.oakT, X, 0.754, 0, t); box(m - 0.01, 0.006, d - 0.004, RS.black, X, 0.735, 0, t);
    for (const s of [-1, 1]) box(0.09, 0.71, 0.028, RS.black, X, 0.375, s * 0.13, t); box(0.4, 0.014, 0.62, RS.black, X, 0.008, 0, t); box(0.3, 0.014, 0.5, RS.black, X, 0.725, 0, t); } return t; }
// ---- plants inside: fronds, straps and hanging ferns, soft cards of one drawn sheet (a palm's feather, a long leaf,
// a fern's spray), three of each kind, made once
RS.frond = new THREE.MeshStandardMaterial({color: 0xffffff, roughness: 0.82, vertexColors: true, side: THREE.DoubleSide, alphaTest: 0.42, map: tex(512, 512, (c, w, h) => {
  const q = rnd(2312), leaf = (x, y, a, L, B, v) => { c.save(); c.translate(x, y); c.rotate(a); const gr = c.createLinearGradient(0, -B, 0, B); gr.addColorStop(0, 'rgb(' + [v * 0.72, v, v * 0.5].map(Math.round) + ')'); gr.addColorStop(1, 'rgb(' + [v * 0.5, v * 0.78, v * 0.36].map(Math.round) + ')');
    c.fillStyle = gr; c.beginPath(); c.moveTo(0, 0); c.quadraticCurveTo(L * 0.4, -B, L, 0); c.quadraticCurveTo(L * 0.4, B, 0, 0); c.fill(); c.restore(); };
  for (let i = 0; i < 34; i++) { const t = i / 33, y = h * (0.97 - 0.9 * t), L = 122 * Math.pow(Math.sin(Math.PI * (0.16 + 0.8 * t)), 0.7); for (const s of [-1, 1]) leaf(128, y, s > 0 ? -0.62 - 0.5 * t : Math.PI + 0.62 + 0.5 * t, L * (0.9 + q() * 0.12), 6.5, 140 + q() * 40); }
  c.strokeStyle = '#a3b45c'; c.lineWidth = 4; c.beginPath(); c.moveTo(128, h); c.lineTo(128, h * 0.06); c.stroke();
  leaf(320, h - 4, -Math.PI / 2, h - 12, 74, 150); c.strokeStyle = 'rgba(190,210,120,.55)'; c.lineWidth = 5; c.beginPath(); c.moveTo(320, h - 6); c.lineTo(320, 30); c.stroke();
  for (let i = 0; i < 46; i++) { const t = i / 45, y = h * (0.98 - 0.94 * t), L = 58 * Math.pow(Math.sin(Math.PI * (0.12 + 0.84 * t)), 0.6); for (const s of [-1, 1]) leaf(448, y, s > 0 ? -0.25 - 0.4 * t : Math.PI + 0.25 + 0.4 * t, L, 6, 135 + q() * 55); } })});
const PLG = {};
function plantGeo(kind, k) { const id = kind + k; if (PLG[id]) return PLG[id]; const q = rnd(911 + k * 37 + kind.length * 5), P = [], N = [], U = [], C = [], I = [];
  const leaf = (x, y, z, a, len, up, droop, w, uv, tone, seg) => { const b = P.length / 3, ca = Math.cos(a), sa = Math.sin(a); let r = 0, h = 0, e = up;      // out from (x, y, z) at heading a, rising at `up`, bending down by `droop`
    for (let i = 0; i <= seg; i++) { const t = i / seg; for (const s of [-1, 1]) { P.push(x + ca * r - sa * s * w / 2, y + h, z + sa * r + ca * s * w / 2); N.push(ca * 0.45, 0.85, sa * 0.45); U.push(s < 0 ? uv[0] : uv[1], t * 0.98 + 0.01); const v = 0.62 + 0.38 * t; C.push(tone[0] * v, tone[1] * v, tone[2] * v); }
      if (i < seg) { const j = b + i * 2; I.push(j, j + 1, j + 2, j + 1, j + 3, j + 2); } r += Math.cos(e) * len / seg; h += Math.sin(e) * len / seg; e -= droop / seg; } };
  const FR = [0, 0.5], ST = [0.505, 0.745], VI = [0.76, 0.99], T = () => { const v = 0.8 + q() * 0.35; return [v * (0.9 + q() * 0.2), v, v * 0.95]; };
  if (kind === 'palm') for (let s = 0; s < 4; s++) { const a0 = s * 1.7 + q(), x = Math.cos(a0) * 0.07, z = Math.sin(a0) * 0.07; for (let i = 0; i < 5; i++) leaf(x, 0, z, a0 + (i - 2) * 1.15 + q() * 0.4, 0.85 + q() * 0.55, 1.5 - i * 0.12 - q() * 0.12, 0.9 + q() * 0.9, 0.4, FR, T(), 6); }
  if (kind === 'cane') for (let s = 0; s < 3; s++) { const a0 = s * 2.2 + q(), x = Math.cos(a0) * 0.09, z = Math.sin(a0) * 0.09, H0 = 0.45 + s * 0.3 + q() * 0.15; for (let f = 0; f < 2; f++) leaf(x, 0, z, a0 + f * 1.57, H0 + 0.03, 1.53, 0, 0.022, [0.6, 0.65], [1.15, 0.85, 0.8], 1);
    for (let i = 0; i < 15; i++) leaf(x + Math.cos(a0) * 0.02, H0 - (i % 5) * 0.03, z, i * 2.4 + q() * 0.4, 0.3 + q() * 0.14, 1.25 - (i % 5) * 0.28, 1.1 + q() * 0.5, 0.05, ST, T(), 3); }
  if (kind === 'fern') for (let i = 0; i < 26; i++) leaf(0, 0, 0, i * 2.4 + q() * 0.5, 0.3 + q() * 0.22, 1.35 - (i % 6) * 0.2, 1.5 + q() * 0.7, 0.12, i % 3 ? VI : FR, T(), 4);
  if (kind === 'hang') for (let i = 0; i < 11; i++) leaf((q() - 0.5) * 0.3, q() * 0.05, (q() - 0.5) * 0.08, q() * 6.3, 0.35 + q() * 0.35, 0.7, 2.5 + q() * 0.5, 0.11, VI, T(), 5);
  if (kind === 'bamboo') for (let s = 0; s < 2; s++) { const x = (s - 0.5) * 0.09, z = (q() - 0.5) * 0.1, H0 = 1.45 + s * 0.2; for (let f = 0; f < 2; f++) leaf(x, 0, z, f * 1.57 + q(), H0, 1.545, 0.03, 0.02, [0.6, 0.65], [1.0, 1.05, 0.8], 2);
    for (let i = 0; i < 20; i++) leaf(x + (q() - 0.5) * 0.12, 0.45 + (H0 - 0.45) * (i / 19) - 0.02, z + (q() - 0.5) * 0.1, i * 2.4 + q(), 0.15 + q() * 0.1, 0.7 - q() * 0.6, 1.3, 0.03, ST, T(), 2); }
  if (kind === 'strap') for (let i = 0; i < 18; i++) leaf(0, 0, 0, i * 2.4, 0.38 + q() * 0.16, 1.4 - (i % 5) * 0.2, 1.6, 0.045, ST, T(), 4);
  const o = new THREE.BufferGeometry(); o.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); o.setAttribute('normal', new THREE.Float32BufferAttribute(N, 3)); o.setAttribute('uv', new THREE.Float32BufferAttribute(U, 2)); o.setAttribute('color', new THREE.Float32BufferAttribute(C, 3)); o.setIndex(I); return (PLG[id] = o); }
function green(kind, x, y, z, s, seed, g) { const m = new THREE.Mesh(plantGeo(kind, seed % 3), RS.frond); m.position.set(x, y, z); m.rotation.y = seed * 1.31; m.scale.setScalar(s); m.castShadow = true; m.receiveShadow = true; m.userData.noAO = true; g.add(m); return m; }
// ---- the offices' own things: a glass board on its steel studs, a glass side with the frosted film to 1.95 m, a
// white bench's black steel legs, a bean bag, a cast-iron park bench, a plank on two log ends
RS.gboard = plainS(0xdce6e2, 0.05, {metalness: 0.1});
// a white roller blind down over a bright window, as the first floor's cameras have it: it glows (24 Dec)
const litBlind = c => RS['blind' + (c || '')] || (RS['blind' + (c || '')] = new THREE.MeshStandardMaterial({color: c || 0xf3f2ec, emissive: c ? 0x7d7462 : 0xc4c3bb, roughness: 0.95}));
function blindWindow(w, y0, y1, x, z, ry, g) { const t = new THREE.Group(); t.position.set(x, 0, z); t.rotation.y = ry || 0; g.add(t);
  for (const s of [-1, 1]) box(0.05, y1 - y0 + 0.05, 0.07, M.white, s * (w / 2 + 0.025), (y0 + y1) / 2, 0.02, t); box(w + 0.1, 0.09, 0.1, M.white, 0, y1 + 0.045, 0.035, t);
  box(w, y1 - y0 - 0.05, 0.012, litBlind(), 0, (y0 + y1) / 2 + 0.025, 0.035, t).castShadow = false; box(w + 0.02, 0.028, 0.03, M.white, 0, y0 + 0.014, 0.04, t); box(w + 0.1, 0.03, 0.1, M.white, 0, y0 - 0.05, 0.03, t); }
function glassBoardAt(w, h, x, y, z, ry, g) { const t = new THREE.Group(); t.position.set(x, y, z); t.rotation.y = ry || 0; g.add(t); box(w, h, 0.01, RS.gboard, 0, 0, 0.035, t);
  for (const a of [-1, 1]) for (const b of [-1, 1]) cyl(0.013, 0.013, 0.045, RS.steel, a * (w / 2 - 0.05), b * (h / 2 - 0.05), 0.024, t, 8).rotation.x = Math.PI / 2; return t; }
function filmGlass(len, x, z, ry, g) { const t = new THREE.Group(); t.position.set(x, 0, z); t.rotation.y = ry || 0; g.add(t); const n = Math.max(1, Math.round(len / 1.25));
  box(len, 1.87, 0.012, RS.film, len / 2, 1.0, 0, t); plane(len, H - 2.0, M.glass, len / 2, (H + 1.94) / 2, 0, 0, t).castShadow = false;
  for (let i = 0; i <= n; i++) box(0.05, H, 0.06, RS.frame, i * len / n, H / 2, 0, t); for (const y of [0.03, H - 0.03]) box(len, 0.05, 0.06, RS.frame, len / 2, y, 0, t); return t; }
function deskLegs(along, c, len, w, wall0, g) { const n = Math.max(1, Math.round(len / 1.5));          // under a bench along a wall: posts at both edges, a rail between them
  for (let i = 0; i <= n; i++) { const p = i / n * (len - 0.1) - (len - 0.1) / 2, at = (W, h, D, a, y, b) => box(along ? W : D, h, along ? D : W, RS.black, along ? c[0] + a : c[0] + b, y, along ? c[1] + b : c[1] + a, g);
    for (const s of [-1, 1]) at(0.045, 0.73, 0.045, p, 0.365, s * (w / 2 - 0.05)); at(0.045, 0.04, w - 0.1, p, 0.71, 0); at(0.045, 0.03, w - 0.1, p, 0.02, 0); } }
function cushion(w, h, d, col, x, y, z, rx, ry, g) { const id = 'cu' + [w, h, d, col]; if (!CHK[id]) CHK[id] = inked(pad(w, h, d, 6, 6, 0.1, (X, Y, Z, u, v) => [X, Y * (1 - 0.55 * Math.pow(Math.max(Math.abs(u), Math.abs(v)), 3)), Z]), col);
  const m = new THREE.Mesh(CHK[id], RS.cloth); m.position.set(x, y, z); m.rotation.set(rx || 0, ry || 0, 0); m.castShadow = m.receiveShadow = true; g.add(m); return m; }
function beanBag(x, z, col, g, s) { const id = 'bag' + col; if (!CHK[id]) { const pr = [[0, 0.6], [0.05, 0.6], [0.11, 0.57], [0.19, 0.5], [0.29, 0.38], [0.37, 0.25], [0.405, 0.15], [0.39, 0.06], [0.33, 0.012], [0.15, 0], [0, 0]].reverse().map(p => new THREE.Vector2(...p)), a = new THREE.LatheGeometry(pr, 22), p = a.attributes.position;
    for (let i = 0; i < p.count; i++) { const X = p.getX(i), Y = p.getY(i), Z = p.getZ(i), an = Math.atan2(Z, X), k = 1 + 0.035 * Math.sin(an * 3 + Y * 9) + 0.02 * Math.sin(an * 5 - Y * 14); p.setXYZ(i, X * k + 0.07 * Y * Y, Y * (1 + 0.04 * Math.sin(an * 2)), Z * k); }
    CHK[id] = inked(smoothN(a), col); } const m = new THREE.Mesh(CHK[id], RS.chair); m.position.set(x, 0, z); m.rotation.y = x * 3 + z; m.scale.setScalar(s || 1); m.castShadow = m.receiveShadow = true; g.add(m); return m; }
function parkBench(x, z, ry, g) { if (!CHK.park) { const L = [], sl = 0x7c3f28, ir = 0xd9dad8, B = (w, h, d, a, b, c, rx) => L.push(inked(moved(new THREE.BoxGeometry(w, h, d), a, b, c, rx), sl));
    for (let i = 0; i < 6; i++) B(1.36, 0.026, 0.066, 0, 0.44 - 0.012 * Math.sin(i / 5 * Math.PI), -0.17 + i * 0.078); for (let i = 0; i < 4; i++) B(1.36, 0.062, 0.024, 0, 0.55 + i * 0.082, -0.225 - i * 0.022, -0.26);
    for (const s of [-1, 1]) { const X = s * 0.69; for (const p of [[[X, 0.01, 0.27], [X, 0.12, 0.2], [X, 0.3, 0.22], [X, 0.43, 0.24], [X, 0.42, 0], [X, 0.42, -0.2], [X, 0.62, -0.25], [X, 0.86, -0.32], [X, 0.9, -0.36]], [[X, 0.42, -0.18], [X, 0.24, -0.17], [X, 0.01, -0.31]], [[X, 0.44, 0.24], [X, 0.56, 0.27], [X, 0.655, 0.22], [X, 0.66, 0.05], [X, 0.68, -0.26]], [[X, 0.42, 0.08], [X, 0.52, 0.13], [X, 0.6, 0.06], [X, 0.54, -0.04], [X, 0.46, 0.0]], [[X, 0.36, 0.17], [X, 0.24, 0.05], [X, 0.3, -0.1], [X, 0.4, -0.06]]]) L.push(inked(tube(p, 0.017, 14, 5), ir)); }
    CHK.park = mergeGeometries(L, false); }
  const b = new THREE.Group(), m = new THREE.Mesh(CHK.park, RS.chair); b.position.set(x, 0, z); b.rotation.y = ry; m.castShadow = m.receiveShadow = true; b.add(m); g.add(b); return b; }
function logBench(x, z, ry, g) { if (!CHK.log) { const L = [], w = 0x8a5232, top = pad(1.55, 0.075, 0.36, 12, 4, 0.04, (X, Y, Z) => [X, Y, Z + 0.02 * Math.sin(X * 3)]);
    L.push(inked(moved(top, 0, 0.395, 0), w)); for (const s of [-1, 1]) L.push(inked(new THREE.CylinderGeometry(0.15, 0.17, 0.36, 12).translate(s * 0.5, 0.18, 0), 0x5c3a26)); CHK.log = mergeGeometries(L, false); }
  const m = new THREE.Mesh(CHK.log, RS.chair); m.position.set(x, 0, z); m.rotation.y = ry; m.castShadow = m.receiveShadow = true; g.add(m); return m; }
// ---- a niche of light oak shelves on the indigo tiles, lit under each shelf, a red lacquered frame, the white top
// and four oak doors below; with the coffee machine, or with plates. Its front looks along +z at ry 0
RS.lacq = plainS(0xb03a2c, 0.5); RS.glow = new THREE.MeshBasicMaterial({color: 0xf4f8ff}); RS.navy = plainS(0x162842, 0.6); RS.blueW = plainS(0x22408f, 0.85); RS.jali = new THREE.MeshBasicMaterial({map: jaliTex('#f4f8ff', '#20262c')});
function jaliTex(lit, bar) { return tex(256, 256, (c, w, h) => { c.fillStyle = bar; c.fillRect(0, 0, w, h); c.fillStyle = lit;            // eight-petalled roses, each touching the next: 0.36 m has two
  for (let i = -1; i < 3; i++) for (let j = -1; j < 3; j++) for (const [ox, oy] of [[0, 0], [64, 64]]) { const x = i * 128 + ox, y = j * 128 + oy; c.beginPath(); c.arc(x, y, 12, 0, 7); c.fill();
      for (let k = 0; k < 8; k++) { const a = k * Math.PI / 4; c.save(); c.translate(x + Math.cos(a) * 26, y + Math.sin(a) * 26); c.rotate(a); c.beginPath(); c.ellipse(0, 0, 9, 6, 0, 0, 7); c.fill(); c.restore(); c.beginPath(); c.arc(x + Math.cos(a + 0.39) * 41, y + Math.sin(a + 0.39) * 41, 4.4, 0, 7); c.fill(); } } }, [1, 1]); }
function jali(w, h, x, y, z, ry, g, unit) { const t = new THREE.Group(); t.position.set(x, y, z); t.rotation.y = ry || 0; g.add(t); const p = new THREE.PlaneGeometry(w, h), a = p.attributes.uv; for (let i = 0; i < 4; i++) a.setXY(i, a.getX(i) * w / (unit || 0.36), a.getY(i) * h / (unit || 0.36));
  const m = new THREE.Mesh(p, RS.jali); m.position.z = 0.02; m.userData.noAO = true; t.add(m); for (const s of [-1, 1]) { box(0.05, h + 0.1, 0.09, RS.black, s * (w / 2 + 0.02), 0, 0.03, t); box(w, 0.05, 0.09, RS.black, 0, s * (h / 2 + 0.02), 0.03, t); } return t; }
function coffeeNiche(x, z, ry, w, g, o) { o = o || {}; const t = new THREE.Group(), D = o.d || 0.5, top = o.top || 2.45; t.position.set(x, 0, z); t.rotation.y = ry || 0; g.add(t);
  tileSheet(w, top - 0.92, 0, (top + 0.92) / 2, 0.012, 0, t, o.u || 0, 0.1); if (o.frame !== 0) { for (const s of [-1, 1]) box(0.05, top - 0.92, D, RS.lacq, s * (w / 2 + 0.024), (top + 0.92) / 2, D / 2, t); box(w + 0.1, 0.05, D, RS.lacq, 0, top + 0.02, D / 2, t); }
  for (const y of o.shelves || [1.45, 1.8, 2.12]) { box(w, 0.032, 0.28, RS.oakT, 0, y, 0.15, t); box(w - 0.06, 0.008, 0.02, RS.glow, 0, y - 0.022, 0.05, t).castShadow = false; }
  box(w, 0.77, D - 0.03, RS.oakT, 0, 0.465, D / 2 - 0.02, t); box(w - 0.02, 0.08, D - 0.08, RS.skD, 0, 0.04, D / 2 - 0.04, t); const n = Math.max(2, Math.round(w / 0.42)); for (let i = 1; i < n; i++) box(0.006, 0.77, 0.004, RS.black, -w / 2 + i * w / n, 0.465, D - 0.034, t).castShadow = false;
  box(w + 0.03, 0.055, D + 0.03, RS.skW, 0, 0.887, D / 2, t);
  if (o.machine !== 0) { const X = o.mx == null ? -w * 0.24 : o.mx; box(0.34, 0.5, 0.36, RS.black, X, 1.165, 0.24, t, 0.02); box(0.24, 0.13, 0.008, RS.screen, X, 1.33, 0.424, t); box(0.3, 0.05, 0.012, RS.steel, X, 1.2, 0.424, t); box(0.26, 0.02, 0.1, RS.steel, X, 0.93, 0.44, t); box(0.07, 0.06, 0.05, RS.steel, X, 1.12, 0.44, t); }
  if (o.plates) for (let i = 0; i < o.plates; i++) cyl(0.11, 0.08, 0.16, RS.skW, -w * 0.3 + i * 0.27, 0.995, 0.26, t, 14);
  const q = rnd(77 + Math.round(w * 10)); (o.shelves || [1.45, 1.8, 2.12]).forEach((y, j) => { if (j % 2 === 0) { const X = (q() - 0.3) * w * 0.5; cyl(0.05, 0.038, 0.08, RS.skW, X, y + 0.056, 0.16, t, 12); green('fern', X, y + 0.09, 0.16, 0.3, j + 1, t); } else for (let i = 0; i < 4; i++) cyl(0.032, 0.026, 0.07, i % 2 ? RS.skW : RS.lacq, w * 0.12 + i * 0.09, y + 0.05, 0.16, t, 10); });
  return t; }
// ---- the cafe (23 Dec, his video and nvr4 ch14, ch20): light timber slats over the first tables, navy steel and a
// ribbed deck over the rest
const slatDeck = {};
function cafeCeiling(r, g) {
  const tim = slatDeck.t || (slatDeck.t = new THREE.MeshStandardMaterial({roughness: 0.8, emissive: 0xffffff, emissiveIntensity: 0.16, map: tex(256, 256, (c, w, h) => { const q = rnd(53); for (let i = 0; i < 8; i++) { const v = 186 + q() * 22; c.fillStyle = 'rgb(' + [v, v * 0.87, v * 0.7].map(Math.round) + ')'; c.fillRect(i * 32, 0, 32, h);
    for (let k = 0; k < 26; k++) { c.fillStyle = 'rgba(' + (q() < 0.5 ? '120,86,54' : '235,215,184') + ',.10)'; c.fillRect(i * 32 + q() * 30, 0, 1 + q() * 2, h); } c.fillStyle = '#2b2119'; c.fillRect(i * 32 + 25, 0, 7, h); } }, [1, 1])})); tim.emissiveMap = tim.map;
  const deck = slatDeck.d || (slatDeck.d = new THREE.MeshStandardMaterial({roughness: 0.7, map: tex(256, 64, (c, w, h) => { for (let i = 0; i < 4; i++) { c.fillStyle = '#1a2a47'; c.fillRect(i * 64, 0, 40, h); c.fillStyle = '#0f1a2f'; c.fillRect(i * 64 + 40, 0, 24, h); c.fillStyle = '#26395d'; c.fillRect(i * 64, 0, 3, h); } }, [1, 1])}));
  const X = 7.0, up = (w, x0, mat, u, y) => { const p = plane(w, r.d, mat, x0 + w / 2, y, r.d / 2, 0, g), a = p.geometry.attributes.uv; for (let i = 0; i < 4; i++) a.setXY(i, a.getX(i) * w / u, a.getY(i)); p.rotation.x = Math.PI / 2; p.receiveShadow = false; p.castShadow = false; p.userData.noAO = true; };
  up(X, 0, tim, 1.12, H - 0.06); up(r.w - X, X, deck, 1.0, H - 0.004);
  for (let x = X; x < r.w; x += 3.05) box(0.14, 0.2, r.d - 0.1, RS.navy, x + 0.07, H - 0.12, r.d / 2, g).castShadow = false; for (const z of [2.75, 5.3]) box(r.w - X, 0.12, 0.1, RS.navy, (r.w + X) / 2, H - 0.09, z, g).castShadow = false;
}
// four square steel bars round the top and the foot of a low table, and its legs
function cubeFrame(x, z, w, h, d, t, mat, g) { for (const a of [-1, 1]) { for (const y of [t / 2, h - t / 2]) { box(w, t, t, mat, x, y, z + a * (d - t) / 2, g); box(t, t, d, mat, x + a * (w - t) / 2, y, z, g); } for (const b of [-1, 1]) box(t, h, t, mat, x + a * (w - t) / 2, h / 2, z + b * (d - t) / 2, g); } }
// what stands on a desk beside its screen, at (x, z) facing side sg of axis ax: keyboard and mouse, an open laptop, or
// nothing; now and then a bottle or a cup, a cable -- the same each load. One draw call a room (RS.chair)
function deskThings(x, z, ax, sg, g, y) {
  if (is141) return; const h = still3(x + 3.1, z - 1.7, 0.5)[0] * 97.3, q = h - Math.floor(h), q2 = q * 7.13 - Math.floor(q * 7.13), kind = q < 0.52 ? 0 : q < 0.76 ? 1 : 2, id = 'desk' + kind + (q2 < 0.22 ? 'b' : q2 < 0.36 ? 'c' : '');
  if (!CHK[id]) { const B = (w, hh, d, X, Y, Z, rx) => { const b = new THREE.BoxGeometry(w, hh, d); if (rx) b.rotateX(rx); return b.translate(X, Y, Z); }, L = [];         // (made facing +z: the sitter's side)
    if (kind === 0) { L.push(inked(B(0.43, 0.014, 0.125, -0.04, 0.009, 0.2, 0.03), 0x1c1d20), inked(B(0.40, 0.004, 0.10, -0.04, 0.018, 0.2, 0.03), 0x2c2e33), inked(pad(0.06, 0.03, 0.1, 2, 2, 0.6).translate(0.25, 0.015, 0.2), 0x1c1d20)); }
    if (kind === 1) { L.push(inked(B(0.33, 0.014, 0.23, 0.02, 0.008, 0.19), 0x9fa3a8), inked(B(0.28, 0.002, 0.1, 0.02, 0.0165, 0.16), 0x222327), inked(B(0.33, 0.215, 0.007, 0.02, 0.118, 0.045, -0.22), 0x8e9297), inked(B(0.31, 0.19, 0.002, 0.02, 0.118, 0.0505, -0.22), 0x11151c)); }
    if (q2 < 0.22) L.push(inked(new THREE.CylinderGeometry(0.032, 0.032, 0.17, 10).translate(0.36, 0.085, 0.06), 0x31506b), inked(new THREE.CylinderGeometry(0.018, 0.026, 0.04, 10).translate(0.36, 0.19, 0.06), 0x15171a)); else if (q2 < 0.36) L.push(inked(new THREE.CylinderGeometry(0.037, 0.032, 0.085, 12).translate(-0.34, 0.043, 0.14), 0xdad8d2));
    if (kind < 2) L.push(inked(tube([[0.1, 0.006, 0.0], [0.18, 0.006, -0.05], [0.3, 0.006, -0.03], [0.36, 0.006, -0.12]], 0.004, 8, 4), 0x141516));
    CHK[id] = L.length ? mergeGeometries(L, false) : 1; }
  if (CHK[id] === 1) return; const m = new THREE.Mesh(CHK[id], RS.chair); m.position.set(x, y || 0.771, z); m.rotation.y = ax === 'x' ? (sg > 0 ? Math.PI / 2 : -Math.PI / 2) : (sg > 0 ? 0 : Math.PI); m.castShadow = false; m.receiveShadow = true; g.add(m);
}
// a screen's foot (its neck, a round-cornered plate, the bulge behind the panel): at the desk's top under a panel whose middle is 0.23 m up
function screenFoot(x, z, ax, sg, g, y) {
  if (!CHK.foot) CHK.foot = mergeGeometries([inked(moved(pad(0.23, 0.012, 0.17, 3, 3, 0.4), 0, 0.007, -0.05), 0x1b1c1f), inked(new THREE.BoxGeometry(0.045, 0.2, 0.018).rotateX(0.06).translate(0, 0.11, -0.05), 0x1b1c1f), inked(moved(pad(0.3, 0.035, 0.2, 3, 3, 0.35), 0, 0.23, -0.03, Math.PI / 2), 0x1b1c1f)], false);
  const m = new THREE.Mesh(CHK.foot, RS.chair); m.position.set(x, y || 0.771, z); m.rotation.y = ax === 'x' ? (sg > 0 ? Math.PI / 2 : -Math.PI / 2) : (sg > 0 ? 0 : Math.PI); m.castShadow = false; m.receiveShadow = true; g.add(m);
}
// 1 Dec ("3d bh max krdi effort real bnao"): a figure with a head, hair,
// shoulders, arms, hands and legs instead of a box and a can -- one merged
// mesh a person (a draw call a head, the shapes shared), facing -z. A
// sitter's forearms rest on the desk. Clothes vary; never a face.
const SKIN = [0xc68e6b, 0xa8724f, 0xd8a582, 0x8f5f43],
  SHIRT = [0xf1f1ee, 0x9fbfdf, 0x2e3d5b, 0x8b9097, 0x7b2d3a, 0x24272c, 0xd8ccb2, 0x3e6b55, 0xc9d6e3, 0x5a4636],
  PANTS = [0x2a2d32, 0x1f2a44, 0x8a7c62, 0x3b3e43, 0x24324f], HAIR = [0x1b1816, 0x2a211b, 0x121212];
const figMat = new THREE.MeshStandardMaterial({vertexColors: true, roughness: 0.85});
const figCache = {};
function part(geo, color, x, y, z, rx, rz, sx, sy, sz) {
  if (sx) geo.scale(sx, sy || sx, sz || sx);
  if (rx) geo.rotateX(rx);
  if (rz) geo.rotateZ(rz);
  geo.translate(x, y, z);
  const c = new THREE.Color(color), n = geo.attributes.position.count, a = new Float32Array(n * 3);
  for (let i = 0; i < n; i++) { a[i * 3] = c.r; a[i * 3 + 1] = c.g; a[i * 3 + 2] = c.b; }
  geo.setAttribute('color', new THREE.BufferAttribute(a, 3));
  return geo;
}
// 24 Dec (Shamroze: "characters mujhe bohat weird lag rahe thay, characters ko achha kar dena"): sixteen
// office people and the walker, made on the laptop from MakeHuman's body, hair, shoes and skins (all CC0) with
// clothes cut and hung there by our own small cloth simulation (twin_scans/work/humans/p24) -- nobody in
// particular, from no photo. static/humans/people_hd.bin, read after the first
// frame; until it comes, or if it fails, the drawn figures below stay.
//   - Everybody is ONE mesh in one draw (folk.mesh): each placed person's points are copied once into a pool, a
//     float texture holds each one's 37 bones and colours, and the triangles drawn are chosen by how tall they
//     stand on the screen: full, middle (~900) or far (~300). One more draw is the soft shade under their feet.
//   - A placed person is an empty Object3D (userData.person, .fig, .folk) where the room has them: whoever moves,
//     hides or removes it moves the person (glide, Building Replay, applyLive, the fire drill).
//   - They sit on the chair as it really is and their hands reach the desk as it really is (measureSeats), typing,
//     leaning back, on the phone, with a mug, two talking to each other.
//   - They breathe, blink, look round and type while somebody moves in the scene, and stop ten quiet seconds later.
const HUM = {w: {}};
const folk = {on: false, who: [], mods: [], list: [], ix: {}, NB: 0, rows: 0, t: null, mesh: null, until: 0, pal: null, sit: [], up: []};
// a phone already struggling (its frames over ~90 ms) keeps the drawn figures
function slowNow() {
  return new Promise(res => { const t = []; let last = 0;
    const f = now => { if (last) t.push(now - last); last = now;
      if (t.length < 15) requestAnimationFrame(f); else { t.sort((a, b) => a - b); res(t[7] > 90); } };
    requestAnimationFrame(f); });
}
async function loadHumans() {
  if (SAFE || (phone && await slowNow())) return;
  try {
    const res = await fetch(new URL('app/static/humans/people_hd.bin', document.baseURI).href); if (!res.ok) return;
    const buf = await res.arrayBuffer(), u = new Uint32Array(buf, 0, 3); if (u[0] !== 0x314C5050) return;
    const H_ = JSON.parse(new TextDecoder().decode(new Uint8Array(buf, 12, u[1]))), at = 12 + u[1];
    const bmp = await createImageBitmap(new Blob([new Uint8Array(buf, at + u[2], H_.tex)], {type: 'image/webp'}), Object.assign({premultiplyAlpha: 'none'}, phone ? {resizeWidth: Math.round(H_.size[0] * 0.4), resizeHeight: Math.round(H_.size[1] * 0.4), resizeQuality: 'medium'} : {}));        // (24 Dec: 51 MB on a computer's graphics card, 8 on a phone's)
    folkReady(H_, buf, at, bmp);
  } catch (e) { console.warn('people', e); }
}
function folkReady(H_, buf, at, bmp) {
  const F = folk, take = (T_, off, n) => new T_(buf, at + off, n);
  F.names = H_.bones; F.NB = H_.bones.length; H_.bones.forEach((n, i) => { F.ix[n] = i; }); F.par = H_.par; F.size = H_.size;
  F.mods = H_.mods.map(m => ({n: m.n, k: m.k, v: m.v, tile: m.tile, bi: take(Uint8Array, m.bi, m.v[0] * 4), bw: take(Uint8Array, m.bw, m.v[0] * 4), uv: m.uv == null ? null : take(Uint16Array, m.uv, m.v[0] * 2), t: m.t.map(([o, n]) => take(Uint16Array, o, n))}));
  F.who = H_.people.map((p, i) => Object.assign(p, {i, P: Float32Array.from(p.P), kept: {}, parts: p.parts.map(q => ({m: F.mods[q.m], b: q.b, s: q.s.map(([a, b]) => [take(Int16Array, a, F.mods[q.m].v[0] * 3), take(Int8Array, b, F.mods[q.m].v[0] * 4)])}))}));
  F.cast = F.who.filter(p => p.n !== 'w1').map(p => p.i); F.lead = F.who.find(p => p.n === 'w1') || F.who[0];
  const c = H_.clip; F.clip = {n: c.n, q: Float32Array.from(take(Int16Array, c.q, c.n * F.NB * 4), x => x / 32767), st: Float32Array.from(take(Int16Array, c.st, F.NB * 4), x => x / 32767), rate: c.rate, sway: c.sway, hip: c.hip};
  F.props = folkProps(); F.max = [0, 0];
  for (const p of F.who) for (const sh of [0, 1]) for (const d of [0, 1]) F.max[d] = Math.max(F.max[d], p.parts.reduce((s, q) => s + q.m.v[d], 0) + F.props.n);
  const t = new THREE.Texture(bmp); t.flipY = false; t.premultiplyAlpha = false; t.colorSpace = THREE.SRGBColorSpace; t.generateMipmaps = true; t.minFilter = THREE.LinearMipmapLinearFilter; t.anisotropy = phone ? 2 : 6; t.needsUpdate = true; F.atlas = t;
  folkMesh(); F.on = true;
  for (const n of Object.keys(crowd)) { try { placePeople(n); } catch (e) { console.warn('people', n, e); } }
  if (HUM.onWalker) HUM.onWalker();
  const go = () => { F.mesh.visible = F.foot.visible = true; F.warm = true; R.shadowMap.needsUpdate = true; folkWake(); invalidate(600); };
  try { compile([F.mesh]).then(go, go); } catch (e) { go(); }
}
// a mug and a phone, on two bones of their own (nothing where nobody holds one)
function folkProps() {
  const P = [], N = [], I = [], B = [], add = (g, b) => { const q = g.index ? g : g, o = P.length / 3; P.push(...q.attributes.position.array); N.push(...q.attributes.normal.array); for (const i of q.index.array) I.push(i + o); for (let i = 0; i < q.attributes.position.count; i++) B.push(b); };
  add(new THREE.CylinderGeometry(0.039, 0.034, 0.092, 10, 1), 35); add(new THREE.TorusGeometry(0.024, 0.0055, 4, 6, Math.PI).rotateZ(-Math.PI / 2).translate(0.037, 0, 0), 35); add(new THREE.BoxGeometry(0.072, 0.148, 0.009), 36);
  return {n: P.length / 3, P, N, I, B};
}
// one person's points in one shape (0 sitting, 1 on their feet), whole (d 0) or in the middle size (d 1), as the pool has them
function folkPack(p, sh, d) {
  const key = sh * 2 + d; if (p.kept[key]) return p.kept[key];
  const n = p.parts.reduce((s, q) => s + q.m.v[d], 0) + folk.props.n, o = {n, pos: new Int16Array(n * 4), nor: new Int8Array(n * 4), uv: new Uint16Array(n * 2), bi: new Uint8Array(n * 4), bw: new Uint8Array(n * 4), k: new Uint16Array(n * 2), idx: []}, [W, H] = folk.size;
  let at = 0; const base = [], hid = p.wrap === 'hijab' ? (p.P[folk.ix.neck * 3 + 1] - 0.02) * 16000 : 0;     // (what shows at the throat is the scarf)
  for (const q of p.parts) {
    const m = q.m, c = m.v[d], [P, N] = q.s[Math.min(sh, q.s.length - 1)]; base.push(at);
    for (let i = 0; i < c; i++) { const a = at + i; o.pos[a * 4] = P[i * 3]; o.pos[a * 4 + 1] = P[i * 3 + 1]; o.pos[a * 4 + 2] = P[i * 3 + 2]; o.k[a * 2 + 1] = hid && m.k === 1 && P[i * 3 + 1] > hid && Math.abs(P[i * 3]) < 1500 ? 4 : m.k;
      if (m.uv && q.b) { o.uv[a * 2] = (q.b[0] + 0.5 + m.uv[i * 2] / 65535 * (q.b[2] - 1)) / W * 65535; o.uv[a * 2 + 1] = (q.b[1] + 0.5 + m.uv[i * 2 + 1] / 65535 * (q.b[2] - 1)) / H * 65535; } }
    o.nor.set(N.subarray(0, c * 4), at * 4); o.bi.set(m.bi.subarray(0, c * 4), at * 4); o.bw.set(m.bw.subarray(0, c * 4), at * 4); at += c;
  }
  const R_ = folk.props; for (let i = 0; i < R_.n; i++) { const a = at + i; for (let j = 0; j < 3; j++) { o.pos[a * 4 + j] = R_.P[i * 3 + j] * 16000; o.nor[a * 4 + j] = R_.N[i * 3 + j] * 127; } o.nor[a * 4 + 3] = 127; o.bi[a * 4] = R_.B[i]; o.bw[a * 4] = 255; o.k[a * 2 + 1] = 10; }
  for (const l of d ? [1, 2] : [0]) { const A = []; p.parts.forEach((q, j) => { for (const i of q.m.t[l]) A.push(i + base[j]); }); if (l < 2) for (const i of R_.I) A.push(i + at); o.idx[l] = Uint32Array.from(A); }
  return p.kept[key] = o;
}
// ---- the one mesh
const FOLK_V = `
  attribute vec4 aN; attribute vec2 aU, aS; attribute vec4 aI, aW; uniform highp sampler2D uB;
  void folkAt(out vec4 r0, out vec4 r1, out vec4 r2) { int sl = int(aS.x + 0.5); r0 = r1 = r2 = vec4(0.0);
    for (int i = 0; i < 4; i++) { float w = i == 0 ? aW.x : i == 1 ? aW.y : i == 2 ? aW.z : aW.w; if (w > 0.0) { int b = int((i == 0 ? aI.x : i == 1 ? aI.y : i == 2 ? aI.z : aI.w) + 0.5) * 3;
      r0 += w * texelFetch(uB, ivec2(b, sl), 0); r1 += w * texelFetch(uB, ivec2(b + 1, sl), 0); r2 += w * texelFetch(uB, ivec2(b + 2, sl), 0); } } }
`;
function folkMesh() {
  const F = folk; F.near = phone ? 5 : 10; F.cap = 0;
  const mat = new THREE.MeshStandardMaterial({roughness: 0.8, metalness: 0, side: THREE.DoubleSide}); F.u = {uA: {value: F.atlas}, uB: {value: null}};
  mat.onBeforeCompile = s => { Object.assign(s.uniforms, F.u);
    s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\n' + FOLK_V + 'varying vec3 vBind; varying vec2 vFU; varying float vFold; flat varying float vK; flat varying vec4 vTint, vCut;')
      .replace('#include <beginnormal_vertex>', `vec4 f0, f1, f2; folkAt(f0, f1, f2); int sl = int(aS.x + 0.5), kk = int(aS.y + 0.5);
        vec3 objectNormal = vec3(dot(f0.xyz, aN.xyz), dot(f1.xyz, aN.xyz), dot(f2.xyz, aN.xyz)); vFold = aN.w; vK = aS.y; vFU = aU; vTint = texelFetch(uB, ivec2(112 + kk, sl), 0); vCut = texelFetch(uB, ivec2(123, sl), 0);`)
      .replace('#include <begin_vertex>', 'vec4 fP = vec4(position / 16000.0, 1.0); vBind = fP.xyz; vec3 transformed = vec3(dot(f0, fP), dot(f1, fP), dot(f2, fP));');
    s.fragmentShader = s.fragmentShader.replace('#include <common>', `#include <common>
      uniform sampler2D uA; varying vec3 vBind; varying vec2 vFU; varying float vFold; flat varying float vK; flat varying vec4 vTint, vCut;
      float fH(vec3 p) { p = fract(p * 0.3183099 + 0.1); p *= 17.0; return fract(p.x * p.y * p.z * (p.x + p.y + p.z)); }
      float fN(vec3 x) { vec3 i = floor(x), f = fract(x); f = f * f * (3.0 - 2.0 * f); return mix(mix(mix(fH(i), fH(i + vec3(1, 0, 0)), f.x), mix(fH(i + vec3(0, 1, 0)), fH(i + vec3(1, 1, 0)), f.x), f.y), mix(mix(fH(i + vec3(0, 0, 1)), fH(i + vec3(1, 0, 1)), f.x), mix(fH(i + vec3(0, 1, 1)), fH(i + vec3(1, 1, 1)), f.x), f.y), f.z); }
      float fLine(float d, float w) { float e = fwidth(d) + 1e-5; return (1.0 - smoothstep(w, w + e, abs(d))) * clamp(w / e * 1.6, 0.0, 1.0); }
      float fRough;
      // cloth: the weave, buttons on their placket, stripes, checks, a print, denim, a belt (metres of the pattern)
      vec3 fCloth(vec3 c, vec3 p, float pat) {
        float n = fN(p * vec3(210.0, 210.0, 210.0)), big = fN(p * 9.0), fade = clamp(1.0 - fwidth(p.y) * 260.0, 0.0, 1.0);
        c *= 1.0 + (n - 0.5) * 0.16 * fade + (big - 0.5) * 0.07; float ang = atan(p.x, p.z + 0.02) * 0.17;
        if (vK > 0.5 && vK < 1.5) { float down = vCut.x - p.y, front = step(0.0, p.z), s = pat;
          if (s > 0.5 && s < 1.5) c = mix(c, c * 0.62 + vec3(0.02, 0.03, 0.06), fLine(mod(p.x + 0.009, 0.018) - 0.009, 0.0011));
          else if (s < 2.5 && s > 1.5) { c = mix(c, c * 0.72, fLine(mod(p.x + 0.014, 0.028) - 0.014, 0.0035) * 0.7); c = mix(c, c * 0.72, fLine(mod(p.y + 0.014, 0.028) - 0.014, 0.0035) * 0.7); }
          else if (s < 3.5 && s > 2.5) { float r = mod(p.y, 0.0065) / 0.0065; c *= 1.0 - 0.13 * fade * abs(sin(3.14159 * r)) + 0.03; }
          else if (s < 4.5 && s > 3.5) { float arm = smoothstep(0.155, 0.175, abs(p.x) - 0.12 * max(0.0, vCut.x - 0.16 - p.y)); vec2 q = mix(vec2(ang, p.y), vec2(abs(p.x) * 0.73 + p.y * 0.68, abs(p.x) * 0.63 - p.y * 0.67 + p.z * 0.39), step(0.5, arm)) / 0.034; q.x += 0.5 * floor(mod(q.y, 2.0)); vec2 f = fract(q) - 0.5; float d = length(f), a = atan(f.y, f.x), pet = 0.24 + 0.07 * cos(a * 5.0); c = mix(c, mix(c * 0.55, vec3(0.86, 0.76, 0.62), 0.22), (1.0 - smoothstep(pet, pet + 0.06, d)) * 0.7); c = mix(c, vec3(0.84, 0.74, 0.56), (1.0 - smoothstep(0.06, 0.11, d)) * 0.6); }
          float len = vCut.z;                                             // how far down the placket goes (0: none)
          if (front > 0.5 && down > 0.0 && down < len) { float x = p.x; c *= 1.0 - 0.20 * fLine(x - 0.015, 0.0008) - 0.13 * fLine(x + 0.015, 0.0008); vec2 b = vec2(x, mod(down - 0.012, 0.086) - 0.043); float d = length(b); c = mix(c, mix(vec3(0.85), c * 0.35, step(0.35, dot(c, vec3(0.33)))), 1.0 - smoothstep(0.0045, 0.0058, d)); c *= 1.0 - 0.35 * fLine(d - 0.0062, 0.0007); }
          if (vCut.w > 0.5) { vec2 b = abs(vec2(p.x - 0.075, down - 0.205)) - vec2(0.045, 0.052); float d = max(b.x, b.y); if (front > 0.5) c *= 1.0 - 0.17 * fLine(d, 0.0009); }   // a chest pocket
          if (pat > 3.5 && pat < 4.5) { float hem = p.y - vCut.y; }
        } else if (vK > 1.5 && vK < 2.5) { float up = p.y - vCut.y;
          if (pat > 0.5) { float th = smoothstep(0.10, 0.0, abs(abs(p.x) - 0.09)) * step(0.0, p.z) * smoothstep(-0.5, -0.1, up); c *= 0.86 + 0.42 * th + 0.18 * (big - 0.5); c = mix(c, c * 0.8 + vec3(0.03, 0.02, 0.0), fLine(p.z + 0.004, 0.0016) * step(0.05, abs(p.x))); }
          else c *= 1.0 - 0.13 * fLine(abs(p.x) - 0.095, 0.0012) * step(0.0, p.z) * step(up, 0.0);        // the crease
          if (vCut.w > 1.5 && up > 0.066) { c = vec3(0.030, 0.021, 0.016) * (0.9 + 0.3 * n); fRough = 0.42; float b = max(abs(p.x) - 0.021, abs(up - 0.087) - 0.015); if (p.z > 0.0 && b < 0.0) { c = b > -0.0045 ? vec3(0.55, 0.52, 0.46) : c; fRough = 0.3; } } }
        return c; }`)
      .replace('#include <map_fragment>', `{ vec4 t = texture2D(uA, vFU); fRough = 0.92; vec3 c = vTint.rgb;
        if (vK < 0.5) { c = t.rgb * vTint.rgb; fRough = mix(0.86, 0.60, smoothstep(0.03, 0.16, dot(t.rgb, vec3(0.33)))); }
        else if (vK > 5.5 && vK < 6.5) { if (t.a < 0.38) discard; c = vTint.rgb * min(t.rgb / 0.214, vec3(3.2)) * vFold; fRough = 0.52; }
        else if (vK > 6.5 && vK < 7.5) { c = t.rgb * 0.92; fRough = 0.10; }
        else if (vK > 7.5 && vK < 8.5) { c = vec3(0.02); fRough = 0.28; }
        else if (vK > 9.5) { c = vTint.rgb; fRough = 0.3; }
        else if (vK > 4.5 && vK < 5.5) { c *= vFold * vFold * 1.25; fRough = 0.46; if (vBind.y < 0.012) c = mix(vec3(0.03), vTint.rgb * 0.8, step(0.35, vTint.r)); }
        else c = fCloth(c, vBind, vTint.a) * mix(0.42, 1.0, smoothstep(0.35, 0.95, vFold));
        diffuseColor.rgb = c; }`)
      .replace('#include <roughnessmap_fragment>', 'float roughnessFactor = fRough;')
      .replace('#include <normal_fragment_begin>', '#include <normal_fragment_begin>\n if (vK > 5.5 && vK < 6.5) { normal = normalize(vNormal); if (normal.z < 0.0) normal = normalize(vec3(normal.xy, 0.02)); }')
      .replace('#include <lights_fragment_end>', `#include <lights_fragment_end>
        { float fr = 1.0 - clamp(abs(dot(normal, normalize(vViewPosition))), 0.0, 1.0);
          // light through skin: warm, more at the edges; a bloom of loose fibres on cloth
          if (vK < 0.5) { reflectedLight.indirectDiffuse += diffuseColor.rgb * vec3(0.17, 0.055, 0.028) * (0.7 + fr * fr); reflectedLight.directSpecular *= 0.6; }
          else if (vK > 5.5 && vK < 6.5) { reflectedLight.directSpecular *= 0.40; reflectedLight.indirectSpecular *= 0.30; }
          else if (vK < 4.5 || vK > 8.5) { reflectedLight.indirectDiffuse += diffuseColor.rgb * fr * fr * fr * 0.35; reflectedLight.directSpecular *= 0.35; reflectedLight.indirectSpecular *= 0.45; } }`); };
  mat.customProgramCacheKey = () => 'folk1';
  const dep = new THREE.MeshDepthMaterial({depthPacking: THREE.RGBADepthPacking, side: THREE.DoubleSide});
  dep.onBeforeCompile = s => { Object.assign(s.uniforms, F.u); s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\n' + FOLK_V)
    .replace('#include <begin_vertex>', 'vec4 f0, f1, f2; folkAt(f0, f1, f2); vec4 fP = vec4(position / 16000.0, 1.0); vec3 transformed = vec3(dot(f0, fP), dot(f1, fP), dot(f2, fP));')
    .replace('#include <project_vertex>', '#include <project_vertex>\n if (texelFetch(uB, ivec2(112, int(aS.x + 0.5)), 0).a > 0.5) gl_Position = vec4(2.0, 2.0, 2.0, 1.0);'); };
  dep.customProgramCacheKey = () => 'folk1d';
  const m = F.mesh = new THREE.Mesh(new THREE.BufferGeometry(), mat); m.customDepthMaterial = dep; m.frustumCulled = false; m.castShadow = m.receiveShadow = true; m.raycast = () => {}; m.userData.noAO = true; m.matrixAutoUpdate = false; m.visible = false; root.add(m);
  const f = F.foot = new THREE.InstancedMesh(new THREE.PlaneGeometry(1, 1).rotateX(-Math.PI / 2), new THREE.MeshBasicMaterial({color: 0x000000, alphaMap: haloTex, transparent: true, opacity: 0.34, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -2}), 160);
  f.frustumCulled = false; f.raycast = () => {}; f.userData.noAO = true; f.matrixAutoUpdate = false; f.renderOrder = -1; f.count = 0; f.visible = false; root.add(f);
  folkRoom(phone ? 40 : 64); scene.onBeforeRender = () => { try { folkTick(performance.now()); } catch (e) { if (!F.err) { F.err = e; console.error('people', e); } } };
}
// the pool for `n` people in the middle size and a few whole ones
function folkRoom(n) {
  const F = folk, nv = n * F.max[1] + F.near * F.max[0], g = new THREE.BufferGeometry(), old = F.mesh.geometry, at = (T_, s, norm) => new THREE.BufferAttribute(new T_(nv * s), s, !!norm);
  g.setAttribute('position', at(Int16Array, 4)); g.setAttribute('aN', at(Int8Array, 4, true)); g.setAttribute('aU', at(Uint16Array, 2, true)); g.setAttribute('aS', at(Uint16Array, 2)); g.setAttribute('aI', at(Uint8Array, 4)); g.setAttribute('aW', at(Uint8Array, 4, true));
  g.setIndex(new THREE.BufferAttribute(new Uint32Array(n * 3200), 1)); g.setDrawRange(0, 0); g.boundingSphere = new THREE.Sphere(new THREE.Vector3(), 1e4);
  F.mesh.geometry = g; old.dispose(); F.cap = n; F.free = Array.from({length: n}, (_, i) => n - 1 - i); F.big = new Array(F.near).fill(null); F.sig = ''; F.fresh = true;
  if (F.u.uB.value) F.u.uB.value.dispose(); F.D = new Float32Array(128 * n * 4); const t = new THREE.DataTexture(F.D, 128, n, THREE.RGBAFormat, THREE.FloatType); t.needsUpdate = true; F.u.uB.value = t;
  for (const e of F.list) { e.slot = -1; e.big = -1; e.dirty = true; }
}
function folkFill(o, start, slot) {
  const a = folk.mesh.geometry.attributes, put = (x, s, src) => { x.array.set(src, start * s); if (!folk.fresh) x.addUpdateRange(start * s, src.length); x.needsUpdate = true; };
  put(a.position, 4, o.pos); put(a.aN, 4, o.nor); put(a.aU, 2, o.uv); put(a.aI, 4, o.bi); put(a.aW, 4, o.bw); const k = o.k; for (let i = 0; i < k.length; i += 2) k[i] = slot; put(a.aS, 2, k);
}
// ---- what they wear today: the same person, other colours (hex: cloth, its pattern)
const WEAR = {
  tucked: [[0xf2f3f1], [0xbfd4ea], [0xe9d5d8], [0xdfe8f2, 1], [0x2d3b58], [0xc9ddd2], [0xf0ece2, 1], [0x9fb6cf, 2], [0x55606e], [0xd8d3e6]], polo: [[0x22324d], [0x6d2430], [0x2d4a3c], [0x6b7078], [0x1d1f23], [0xb98a3a]],
  sweater: [[0x5a5f45, 3], [0x3b3f46, 3], [0x27344c, 3], [0xa58058, 3], [0x5e2a31, 3], [0x8b929a, 3]], men: [[0xf1eee6], [0xe6e4de], [0xa9b4bd], [0x7d8fa3], [0x2a2c31], [0x6f5a45], [0xcbbba0], [0x56626e]],
  women: [[0x1f6a6b], [0x7a2438, 4], [0xc08a2b], [0xc77b86, 4], [0x1f6b4c], [0x5b2f57, 4], [0x4f7f86], [0xa8bfd8, 4], [0xe9dfcb, 4], [0x2c4a7a]], abaya: [[0x141417], [0x1a2030], [0x2b2a2c]],
  hijab: [0x1a1a1d, 0xd2bfa6, 0xb98088, 0x2a3754, 0x8b8f94, 0x64242f, 0x4a5a48], scarf: [0xe7c9a8, 0xd98a94, 0xf0e8d8, 0x8f2f3c, 0x3f7f7c, 0xd6b45a, 0xa9b7d0], vest: [0x1c1d20, 0x33363b, 0x232d42, 0x3e3026],
  trousers: [0x232a3a, 0x2e3136, 0x8b7a5d, 0x191a1d, 0x585c62, 0x4a3f35], jeans: [0x3c5478, 0x2b3c58, 0x5a7396, 0x23262c], shoe: [0x1b1613, 0x3d2417, 0x17171a], sneak: [0xe6e6e2, 0x9aa0a6, 0x2a3346]};
const fkFc = new THREE.Color(), folkCol = h => { fkFc.setHex(h); return [fkFc.r, fkFc.g, fkFc.b]; };
function folkWear(e, seed) {
  const p = e.p, r = n => { seed = (Math.imul(seed, 1103515245) + 12345) >>> 0; return (seed >>> 8) % n; }, of = a => a[r(a.length)]; for (let i = 0; i < 3; i++) r(7);
  const top = e.lead ? [0xa9c0d8] : of(p.top === 'abaya' ? WEAR.abaya : p.f ? WEAR.women : p.top === 'kameez' ? WEAR.men : WEAR[p.top]), c = folkCol(top[0]);
  const bot = e.lead ? folkCol(0x2b3242) : p.bottom === 'shalwar' ? (p.f && r(2) ? folkCol(of([0xf0ede6, 0x1c1c20, 0xe5d9c4])) : c.map(x => x * 0.97)) : folkCol(p.top === 'abaya' ? 0x141417 : of(p.jeans ? WEAR.jeans : p.f ? [0x1c1c20, 0x2b2f3a, 0xe8e4da] : WEAR.trousers));
  const h = folkCol((p.hair[0] << 16) + (p.hair[1] << 8) + p.hair[2]), wrap = folkCol(p.wrap === 'hijab' ? of(p.top === 'abaya' ? WEAR.hijab.slice(0, 5) : WEAR.hijab) : of(WEAR.scarf)), over = folkCol(p.over === 'vest' ? of(WEAR.vest) : of(WEAR.scarf));
  const s = 0.94 + r(12) / 100, shoe = folkCol(p.jeans || e.lead ? of(WEAR.sneak) : of(WEAR.shoe)), P = p.P, ix = folk.ix;
  // 0 skin (a = casts no shadow), 1 top, 2 bottom, 3 over, 4 wrap, 5 shoes, 6 hair, 7 eyes, 8 spectacles, 9 collar, 10 what is held, 11 the cut
  e.T = [[s, s, s, e.lead ? 1 : 0], [...c, top[1] || 0], [...bot, p.jeans ? 1 : 0], [...over, 0], [...wrap, 0], [...shoe, 0], [...h.map(x => x * 1.35 + 0.004), 0], [1, 1, 1, 0], [0, 0, 0, 0], [...(p.top === 'sweater' ? folkCol(0xeef0f2) : c), 0], [...folkCol(e.pose && e.pose.phone ? 0x15161a : of([0xf0ece4, 0x9c3d34, 0x2f4d6e, 0xe0b04a])), 0],
    [P[ix.neck * 3 + 1] + 0.022, P[ix.thiL * 3 + 1], p.collar === 'none' && p.top !== 'tucked' ? 0 : p.top === 'polo' ? 0.16 : p.top === 'kameez' || p.top === 'kurti' ? 0.30 : p.top === 'sweater' ? 0 : 1, p.top === 'tucked' ? 2 : 0]];
}
// ---- posing: a turn (3x3, by rows) for each bone, round its joint; at rest everybody stands with the arms a little out (the A)
const mMul = (a, b) => { const o = new Array(9); for (let i = 0; i < 3; i++) for (let j = 0; j < 3; j++) o[i * 3 + j] = a[i * 3] * b[j] + a[i * 3 + 1] * b[3 + j] + a[i * 3 + 2] * b[6 + j]; return o; },
  mT = a => [a[0], a[3], a[6], a[1], a[4], a[7], a[2], a[5], a[8]], mV = (a, v) => [a[0] * v[0] + a[1] * v[1] + a[2] * v[2], a[3] * v[0] + a[4] * v[1] + a[5] * v[2], a[6] * v[0] + a[7] * v[1] + a[8] * v[2]], mI = () => [1, 0, 0, 0, 1, 0, 0, 0, 1],
  vA = (a, b, k) => [a[0] + b[0] * (k == null ? 1 : k), a[1] + b[1] * (k == null ? 1 : k), a[2] + b[2] * (k == null ? 1 : k)], vD = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2], vX = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]], vL = a => Math.hypot(a[0], a[1], a[2]), vN = a => { const l = vL(a) || 1; return [a[0] / l, a[1] / l, a[2] / l]; };
function mRot(a, deg) { a = vN(a); const t = deg * Math.PI / 180, c = Math.cos(t), s = Math.sin(t), k = 1 - c, [x, y, z] = a; return [c + x * x * k, x * y * k - z * s, x * z * k + y * s, y * x * k + z * s, c + y * y * k, y * z * k - x * s, z * x * k - y * s, z * y * k + x * s, c + z * z * k]; }
const mCols = (x, y, z) => [x[0], y[0], z[0], x[1], y[1], z[1], x[2], y[2], z[2]], mFrame = (y, x) => { y = vN(y); const z = vN(vX(x, y)); return mCols(vX(y, z), y, z); };
const fkEx = [1, 0, 0], fkEy = [0, 1, 0], fkEz = [0, 0, 1];
class Pose {
  constructor(p) { this.p = p; this.L = {}; this.r = [0, 0, 0]; }
  j(n) { const i = folk.ix[n] * 3, P = this.p.P; return [P[i], P[i + 1], P[i + 2]]; }
  up(n) { const a = []; for (let i = folk.ix[n]; i >= 0; i = folk.par[i]) a.unshift(i); let R_ = mI(), T_ = null, was = null; for (const i of a) { const nm = folk.names[i], P = this.j(nm), l = this.L[nm]; if (was == null) T_ = vA(P, this.r); else T_ = vA(T_, mV(R_, vA(P, this.j(folk.names[was]), -1))); if (i !== folk.ix[n] && l) R_ = mMul(R_, l); was = i; } return [R_, T_]; }  // its parent's turn, its joint's place
  at(n) { return this.up(n)[1]; }
  hand0(s) { const h = this.j('ha' + s), a = this.j('fa' + s), g = this.j('ga' + s), y = vN(vA([(a[0] + g[0]) / 2, (a[1] + g[1]) / 2, (a[2] + g[2]) / 2], h, -1)), q = vA(a, g, -1); let n = s === 'L' ? vX(q, y) : vX(y, q); n = vN(vA(n, y, -vD(n, y))); return mCols(vX(y, n), y, n); }
  arm(s, wrist, pole, fingers, back, twist) {
    const u = this.j('up' + s), l = this.j('lo' + s), h = this.j('ha' + s), [Rp, o] = this.up('up' + s), a = vL(vA(l, u, -1)), b = vL(vA(h, l, -1)); let d = vA(wrist, o, -1); const D_ = Math.min((a + b) * 0.998, Math.max(Math.abs(a - b) + 1e-3, vL(d))); d = vN(d);
    const q = vN(vA(pole, d, -vD(pole, d))), ca = Math.max(-1, Math.min(1, (a * a + D_ * D_ - b * b) / (2 * a * D_))), e = vA(vA(o, d, a * ca), q, a * Math.sqrt(1 - ca * ca)), w = vA(o, d, D_), d0 = vA(l, u, -1), f0 = vA(h, l, -1), n0 = vX(d0, f0), n1 = vN(vX(vA(e, o, -1), vA(w, e, -1)));
    const A = mMul(mFrame(vA(e, o, -1), n1), mT(mFrame(d0, n0))), B = mMul(mFrame(vA(w, e, -1), n1), mT(mFrame(f0, n0))); this.L['up' + s] = mMul(mT(Rp), A); this.L['lo' + s] = mMul(mT(A), B);
    const f = vN(fingers); let n = back; n = vN(vA(n, f, -vD(n, f))); const H_ = mMul(mCols(vX(f, n), f, n), mT(this.hand0(s))), ax = vN(vA(w, e, -1)), rel = mMul(H_, mT(B)), qw = Math.sqrt(Math.max(0, 1 + rel[0] + rel[4] + rel[8])) / 2, k = [rel[7] - rel[5], rel[2] - rel[6], rel[3] - rel[1]], qv = qw > 1e-3 ? k.map(x => x / (4 * qw)) : ax;
    let an = 2 * Math.atan2(vD(qv, ax), qw) * 180 / Math.PI; an = ((an + 180) % 360 + 360) % 360 - 180; const C = mMul(mRot(ax, an * (twist == null ? 0.5 : twist)), B); this.L['tw' + s] = mMul(mT(B), C); this.L['ha' + s] = mMul(mT(C), H_); return w; }
  leg(s, ankle, knee, toe) {
    const t = this.j('thi' + s), c = this.j('shi' + s), f = this.j('foo' + s), [Rp, o] = this.up('thi' + s), a = vL(vA(c, t, -1)), b = vL(vA(f, c, -1)); let d = vA(ankle, o, -1); const D_ = Math.min((a + b) * 0.9995, Math.max(Math.abs(a - b) + 1e-3, vL(d))); d = vN(d);
    const q = vN(vA(knee, d, -vD(knee, d))), ca = Math.max(-1, Math.min(1, (a * a + D_ * D_ - b * b) / (2 * a * D_))), e = vA(vA(o, d, a * ca), q, a * Math.sqrt(1 - ca * ca)), w = vA(o, d, D_); let sd = vN(vX(vA(e, o, -1), q)); if (sd[0] >= 0) sd = sd.map(x => -x); sd = sd.map(x => -x);
    const A = mMul(mFrame(vA(e, o, -1), sd), mT(mFrame(vA(c, t, -1), fkEx))), B = mMul(mFrame(vA(w, e, -1), sd), mT(mFrame(vA(f, c, -1), fkEx))); this.L['thi' + s] = mMul(mT(Rp), A); this.L['shi' + s] = mMul(mT(A), B); this.L['foo' + s] = mMul(mT(B), mRot(fkEy, Math.atan2(toe[0], toe[2]) * 180 / Math.PI - this.p.foot0[s === 'L' ? 0 : 1])); }
  curl(s, a, b, c, d, th) { const H_ = this.hand0(s), x = [H_[0], H_[3], H_[6]], y = [H_[1], H_[4], H_[7]], g = this.f || (this.f = {}); g[s] = x; this.L['fa' + s] = mRot(x, -a); this.L['fb' + s] = mRot(x, -b); this.L['ga' + s] = mRot(x, -(c == null ? a : c)); this.L['gb' + s] = mRot(x, -(d == null ? b : d)); this.L['th' + s] = mRot(y, s === 'L' ? th || 0 : -(th || 0)); }
}
const fkDist3 = (a, b) => Math.hypot(a[0] - b[0], a[1] - b[1], a[2] - b[2]);
// a hand at its fkEase, the phone at the ear, a mug
function handEar(q, s, g) { const h = q.at('head'), e = q.at('eyeL'), n = [g * 0.088, e[1] - 0.105, h[2] + 0.055]; q.arm(s, n, [g * 0.9, -0.75, 0.25], [g * -0.16, 1, -0.22], [g * 1, 0.1, 0.45], 0.55); q.curl(s, 34, 40, 42, 46, 12); q.hold = {s, b: 36, p: [0, 0.075, -0.024], t: 'ear'}; }
function handMug(q, s, w, g) { q.arm(s, w, [g * 0.55, -0.9, -0.3], [g * -0.45, 0.12, 1], [g * 1, 0.12, 0.45], 0.5); q.curl(s, 52, 48, 56, 50, 24); q.hold = {s, b: 35, p: [0, 0.082, -0.050]}; }
function sitPose(p, c) {           // c: seat (its height), desk (the desk's height over the seat's floor, or null), edge (its near edge ahead of the seat), kind
  const q = new Pose(p), hs = c.seat, hip = q.j('thiL'), an = q.j('foo' + 'L')[1], th = fkDist3(hip, q.j('shiL')), sh = fkDist3(q.j('shiL'), q.j('fooL')), top = hs + p.butt, back = -0.085 - (c.lean ? 0.0 : 0) + (c.fwd || 0);
  q.r = [0, top - hip[1], back - hip[2]]; const sp = c.kind === 'back' ? -7 : c.kind === 'type' ? 2 : 0;
  q.L.spine = mRot(fkEx, sp); q.L.chest = mRot(fkEx, c.kind === 'back' ? -3 : 3); q.L.neck = mRot(fkEx, c.kind === 'back' ? 8 : 4);
  const kn = Math.sqrt(Math.max(0.02, th * th - (top - sh * 0.99 - an) ** 2)), v = c.v || 0;
  [['L', 1], ['R', -1]].forEach(([s, g], i) => { const fw = top - an > sh * 1.05 ? 0 : i === (v & 1) ? 0.035 + 0.05 * ((v >> 1) % 3) : -0.02 * ((v >> 2) % 2); q.leg(s, [g * (0.115 + 0.02 * ((v >> 1) % 3)), an, kn + back + 0.02 + fw], [g * 0.10, 1, 0.7], [g * (0.12 + 0.05 * ((v >> 2) % 3)), 0, 1]); });
  const lap = (s, g) => { const k = q.at('shi' + s), h = q.at('thi' + s); q.arm(s, [h[0] * 0.62 + k[0] * 0.38 + g * 0.012, (h[1] * 0.62 + k[1] * 0.38) + 0.116, h[2] * 0.62 + k[2] * 0.38], [g * 0.7, -0.25, -0.8], [g * -0.22, -0.10, 1], [g * 0.18, 1, 0.12], 0.5); q.curl(s, 16, 22, 20, 26, 6); };
  const sho = q.at('upL'), reach = fkDist3(q.j('upL'), q.j('loL')) + fkDist3(q.j('loL'), q.j('haL'));
  const onDesk = (s, g, x, z, y) => { const zz = Math.min(sho[2] + reach * 0.86, z); q.arm(s, [g * x, c.desk + (y == null ? 0.046 : y), zz], [g * 0.5, -0.6, -0.72], [g * -0.20, -0.07, 1], [g * 0.13, 1, 0.02], 0.5); q.curl(s, 20, 24, 18, 26, 5); };
  if (c.desk != null) { const z = Math.max(sho[2] + 0.30, c.edge + 0.075), k = c.kind;
    if (k === 'type') { onDesk('L', 1, 0.115, z); onDesk('R', -1, 0.115, z); q.types = 1; }
    else if (k === 'mouse') { onDesk('L', 1, 0.13, z); onDesk('R', -1, 0.27, z + 0.02); q.L.faR = mRot(q.f.R, -10); q.mouse = 1; }
    else if (k === 'call') { onDesk('L', 1, 0.12, z); handEar(q, 'R', -1); }
    else if (k === 'mug') { onDesk('L', 1, 0.14, z); handMug(q, 'R', [-0.17, c.desk + 0.058, Math.min(sho[2] + reach * 0.84, z + 0.02)], -1); }
    else { lap('L', 1); onDesk('R', -1, 0.17, z); } }
  else if (c.kind === 'call') { lap('L', 1); handEar(q, 'R', -1); }
  else if (c.kind === 'mug') { lap('L', 1); handMug(q, 'R', [-0.14, hs + 0.33, sho[2] + 0.30], -1); }
  else if (c.kind === 'phone') { lap('L', 1); q.arm('R', [-0.075, hs + 0.29, sho[2] + 0.27], [-0.5, -0.9, -0.3], [0.35, 0.72, 0.62], [-0.25, -0.35, 1], 0.5); q.curl('R', 38, 30, 42, 34, 16); q.hold = {s: 'R', b: 36, p: [0, 0.085, -0.028], t: 'see'}; q.L.neck = mRot(fkEx, 15); q.L.head = mRot(fkEx, 12); q.down = 1; }
  else { lap('L', 1); lap('R', -1); }
  return q;
}
function standPose(p, c) {
  const q = new Pose(p), hip = q.j('thiL'), an = q.j('fooL')[1], leg = fkDist3(hip, q.j('shiL')) + fkDist3(q.j('shiL'), q.j('fooL')), v = c.v || 0, calm = c.kind === 'calm', sd = v & 1 ? 1 : -1, sw = calm ? 0 : 0.028 * sd;
  q.r = [sw, an + leg * (calm ? 0.9965 : 0.990) - hip[1], -hip[2]]; if (!calm) { q.L.hips = mRot(fkEz, 1.8 * sd); q.L.spine = mRot(fkEz, -2.2 * sd); q.L.chest = mRot(fkEy, 4 * sd * ((v >> 1 & 1) ? 1 : -1)); } q.L.neck = mRot(fkEx, 2);
  [['L', 1], ['R', -1]].forEach(([s, g]) => { const free = !calm && g !== sd, fw = /kameez|kurti|abaya/.test(p.top) ? 0.4 : 1; q.leg(s, [g * (free ? 0.098 + 0.03 * fw : 0.098), an, free ? 0.07 * fw - 0.02 : -0.02], [g * (free ? 0.12 + 0.18 * fw : 0.12), 0, 1], [g * (free ? 0.34 : 0.15), 0, 1]); });
  const hang = (s, g) => { const o = q.at('up' + s), a = fkDist3(q.j('up' + s), q.j('lo' + s)) + fkDist3(q.j('lo' + s), q.j('ha' + s)); q.arm(s, [o[0] + g * 0.045, o[1] - a * 0.982, o[2] + 0.055], [g * 0.16, 0, -1], [g * -0.03, -1, 0.14], [g * 1, 0, 0.30], 0.5); q.curl(s, 15, 22, 21, 28, 6); };
  const k = c.kind, sho = q.at('upR'); hang('L', 1);
  if (k === 'call') handEar(q, 'R', -1);
  else if (k === 'mug') handMug(q, 'R', [-0.115, sho[1] - 0.27, sho[2] + 0.27], -1);
  else if (k === 'phone') { q.arm('R', [-0.085, sho[1] - 0.24, sho[2] + 0.27], [-0.5, -0.9, -0.3], [0.32, 0.74, 0.6], [-0.25, -0.35, 1], 0.5); q.curl('R', 38, 30, 42, 34, 16); q.hold = {s: 'R', b: 36, p: [0, 0.085, -0.028], t: 'see'}; q.L.neck = mRot(fkEx, 13); q.L.head = mRot(fkEx, 10); q.down = 1; }
  else if (k === 'say') { q.arm('R', [-0.17, sho[1] - 0.24, sho[2] + 0.27], [-0.5, -0.9, -0.25], [0.25, 0.30, 1], [-0.75, 0.35, 0.15], 0.5); q.curl('R', 14, 16, 22, 24, 4); q.says = 1; }
  else hang('R', -1);
  return q;
}
// how high each seat really is, and the desk before it: measured once, on the room's own furniture, while its pieces are still apart
const fkFr = new THREE.Raycaster(), fkFb = new THREE.Box3(), fkFo = new THREE.Vector3(), fkFd = new THREE.Vector3(0, -1, 0);
function measureSeats(g) {
  try {
    g.updateMatrixWorld(true); root.updateWorldMatrix(true, false); const seats = [], M_ = []; fkFr.layers.enableAll(); fkFr.camera = cam;
    g.traverse(o => { if (o.userData.seatRy != null && !o.userData.sitAt) seats.push(o); }); if (!seats.length) return;
    g.traverse(o => { if (!o.isMesh || o.isInstancedMesh || o.userData.person || !o.geometry || !o.geometry.attributes.position || (o.parent && o.parent.userData.person)) return; const m = Array.isArray(o.material) ? o.material[0] : o.material; if (!m || (m.transparent && m.opacity < 0.2) || m.isShaderMaterial) return; fkFb.setFromObject(o); if (!fkFb.isEmpty()) M_.push({o, b: fkFb.clone()}); });
    const base = g.getWorldPosition(new THREE.Vector3()).y, high = (x, z, y0, lo, hi, only, not) => { let best = null; for (const {o, b} of M_) { if (b.min.x > x || b.max.x < x || b.min.z > z || b.max.z < z || b.max.y < base + lo || b.min.y > base + hi) continue; let mine = false; for (let p = o; p && p !== g; p = p.parent) if (p === (only || not)) { mine = true; break; } if (only ? !mine : mine) continue;
        fkFr.set(fkFo.set(x, base + y0, z), fkFd); fkFr.near = 0; fkFr.far = y0; for (const h of fkFr.intersectObject(o, false)) { const y = h.point.y - base; if (y >= lo && y <= hi && (best == null || y > best)) best = y; } } return best; };
    const w = new THREE.Vector3(), d = new THREE.Vector3();
    for (const s of seats) { s.getWorldPosition(w); const ry = s.userData.seatRy + (s.parent === g ? 0 : 0); d.set(-Math.sin(ry), 0, -Math.cos(ry)).transformDirection(g.matrixWorld); const at = {seat: high(w.x, w.z, 0.75, 0.30, 0.72, s) || high(w.x + d.x * 0.08, w.z + d.z * 0.08, 0.75, 0.30, 0.72, s) || 0.47, desk: null, edge: 0.4};
      if (!s.userData.seatR) for (const e of [0.24, 0.32, 0.40, 0.48, 0.56, 0.64]) { const y = high(w.x + d.x * e, w.z + d.z * e, 1.02, 0.60, 0.98, null, s); if (y != null) { at.desk = y; at.edge = e; break; } }
      s.userData.sitAt = at; }
  } catch (e) { console.warn('seats', e); }
}
// the pose set down on its seat: trousers and cushions differ, so the lowest cloth under them is looked at once
function sitDown(e, c) {
  let q = null; const s0 = e.p.butt; for (let n = 0; n < 2; n++) { q = sitPose(e.p, c); e.sh = 0; folkPose(e, q); folkFK(e); const h = lowHip(e); if (h == null) break; e.p.butt += c.seat - 0.008 - h; } q = sitPose(e.p, c); e.p.butt = s0; folkPose(e, q); return q;
}
// the lowest of the trousers' seat (the points under hips and thighs, found once for each person)
function lowHip(e) {
  const p = e.p, F = folk, O = e.rows; if (!p.seatPts) { const A = [], hip = p.P[F.ix.thiL * 3 + 1], own = [F.ix.hips, F.ix.thiL, F.ix.thiR]; for (const q of p.parts) if (q.m.k === 2) { const m = q.m, P = q.s[0][0]; for (let i = 0; i < m.v[0]; i++) { let w = 0; for (let j = 0; j < 4; j++) if (own.includes(m.bi[i * 4 + j])) w += m.bw[i * 4 + j]; if (w > 200 && P[i * 3 + 1] / 16000 > hip - 0.30) A.push([P[i * 3] / 16000, P[i * 3 + 1] / 16000, P[i * 3 + 2] / 16000, m, i]); } } p.seatPts = A; }
  let lo = 9; for (const [a, b, c, m, i] of p.seatPts) { let y = 0, z = 0; for (let j = 0; j < 4; j++) { const w = m.bw[i * 4 + j] / 255; if (!w) continue; const r = m.bi[i * 4 + j] * 12; y += w * (O[r + 4] * a + O[r + 5] * b + O[r + 6] * c + O[r + 7]); z += w * (O[r + 8] * a + O[r + 9] * b + O[r + 10] * c + O[r + 11]); } if (Math.abs(z + 0.02) < 0.13 && y < lo) lo = y; }
  return lo < 9 ? lo : null;
}
// ---- one placed person
function folkAdd(o, k, sitting, seed, opt) {
  const F = folk, p = opt && opt.lead ? F.lead : F.who[F.cast[k % F.cast.length]], e = Object.assign({o, p, sh: sitting ? 0 : 1, slot: -1, big: -1, lod: 2, dirty: true, m: new Float32Array(16), seed: seed >>> 0, t0: (seed % 977) / 77, seen: false, rows: new Float32Array(37 * 12), yaw: 0, pit: 0, ty: 0, tp: 0, ey: 0, ep: 0, tn: 0, bn: 0}, opt || {});
  o.userData.folk = e; folkPose(e, sitting ? sitPose(p, {seat: 0.47, desk: null, kind: 'back', v: seed >>> 3}) : standPose(p, {kind: 'calm', v: seed >>> 3})); folkWear(e, e.seed); F.list.push(e); F.sig = ''; return e;
}
function folkPose(e, q) { e.pose = q; e.L = {}; for (const n of folk.names) e.L[n] = q.L[n] || null; if (q.hold) { const H_ = q.hand0(q.hold.s); q.hold.H = H_; } if (e.T) e.T[10] = [...folkCol(q.hold && q.hold.b === 36 ? 0x15161a : 0xe9e4da), 0]; e.dirty = true; }
function folkDrop(e) { const F = folk, i = F.list.indexOf(e); if (i >= 0) F.list.splice(i, 1); if (e.slot >= 0) F.free.push(e.slot); if (e.big >= 0) F.big[e.big] = null; e.slot = e.big = -1; F.sig = ''; }
// every bone's place from its turns: rows of 3x4 (person's own frame)
const fkR = new Float32Array(35 * 9), fkTT = new Float32Array(35 * 3), fkOne = mI();
function folkFK(e) {
  const P = e.p.P, par = folk.par, nm = folk.names, r = e.pose.r, O = e.rows;
  for (let i = 0; i < 35; i++) { const l = e.L[nm[i]] || fkOne, a = i * 9, b = i * 3, q = par[i];
    if (q < 0) { for (let j = 0; j < 9; j++) fkR[a + j] = l[j]; for (let j = 0; j < 3; j++) fkTT[b + j] = P[b + j] + r[j]; }
    else { const c = q * 9, d = q * 3, x = P[b] - P[d], y = P[b + 1] - P[d + 1], z = P[b + 2] - P[d + 2];
      for (let j = 0; j < 3; j++) { const u = fkR[c + j * 3], v = fkR[c + j * 3 + 1], w = fkR[c + j * 3 + 2]; fkTT[b + j] = fkTT[d + j] + u * x + v * y + w * z; fkR[a + j * 3] = u * l[0] + v * l[3] + w * l[6]; fkR[a + j * 3 + 1] = u * l[1] + v * l[4] + w * l[7]; fkR[a + j * 3 + 2] = u * l[2] + v * l[5] + w * l[8]; } }
    for (let j = 0; j < 3; j++) { const o = i * 12 + j * 4, u = fkR[a + j * 3], v = fkR[a + j * 3 + 1], w = fkR[a + j * 3 + 2]; O[o] = u; O[o + 1] = v; O[o + 2] = w; O[o + 3] = fkTT[b + j] - u * P[b] - v * P[b + 1] - w * P[b + 2]; } }
  O.fill(0, 35 * 12, 37 * 12);
  const h = e.pose.hold; if (h) { const i = folk.ix['ha' + h.s], a = i * 9, H_ = h.H, R_ = mMul(Array.from(fkR.subarray(a, a + 9)), H_), w = [fkTT[i * 3], fkTT[i * 3 + 1], fkTT[i * 3 + 2]], sx = h.s === 'L' ? 1 : -1, c = mV(R_, [h.p[0] * sx, h.p[1], h.p[2]]); let Q = R_;
    if (h.b === 35) Q = fkOne; const o = h.b * 12; for (let j = 0; j < 3; j++) { O[o + j * 4] = Q[j * 3]; O[o + j * 4 + 1] = Q[j * 3 + 1]; O[o + j * 4 + 2] = Q[j * 3 + 2]; O[o + j * 4 + 3] = w[j] + c[j]; } }
}
// ---- a little life, each at their own time
const fkEase = (a, b, k) => a + (b - a) * k, lidRest = 1;
function folkLive(e, now, dt) {
  const t = now / 1000 + e.t0, q = e.pose, L = e.L, B = q.L, rnd = () => { e.seed = (Math.imul(e.seed, 1664525) + 1013904223) >>> 0; return e.seed / 4294967296; };
  if (t > e.tn) { const z = rnd(); e.tn = t + 2.2 + rnd() * 5.5; if (e.look != null && z < 0.75) { e.ty = e.look; e.tp = 0; } else if (z < (q.types || q.down ? 0.72 : 0.42)) { e.ty = 0; e.tp = q.types && rnd() < 0.4 ? 9 : 0; } else { e.ty = (rnd() - 0.5) * (q.down ? 16 : 62); e.tp = (rnd() - 0.55) * 12; } e.busy = rnd() < 0.72; }
  if (t > (e.en || 0)) { e.en = t + 0.7 + rnd() * 2.6; e.ex = (rnd() - 0.5) * 9; e.ez = (rnd() - 0.5) * 5; }
  const k = 1 - Math.exp(-dt * 3.2), kx = 1 - Math.exp(-dt * 16); e.yaw = fkEase(e.yaw, e.ty, k); e.pit = fkEase(e.pit, e.tp, k); e.ey = fkEase(e.ey, Math.max(-24, Math.min(24, (e.ty - e.yaw) * 0.8 + e.ex)), kx); e.ep = fkEase(e.ep, (e.tp - e.pit) * 0.5 + e.ez, kx);
  if (t > e.bn) { e.b0 = t; e.bn = t + 2.4 + rnd() * 4.2; } const bl = Math.max(0, 1 - Math.abs(t - e.b0 - 0.09) / 0.09), br = Math.sin(t * 6.283 / (3.7 + (e.p.i % 5) * 0.25));
  const mix = (n, r) => { L[n] = B[n] ? mMul(r, B[n]) : r; }; mix('neck', mMul(mRot(fkEy, e.yaw * 0.38), mRot(fkEx, e.pit * 0.4))); const nod = q.says ? Math.sin(t * 2.3) * 2.2 : 0;
  mix('head', mMul(mRot(fkEy, e.yaw * 0.62), mRot(fkEx, e.pit * 0.6 + nod))); mix('chest', mRot(fkEx, -0.7 * br)); L.clavL = mRot(fkEz, 0.8 * br); L.clavR = mRot(fkEz, -0.8 * br);
  L.lids = mRot(fkEx, lidRest + bl * 30 + Math.max(0, e.ep) * 0.6); L.eyeL = L.eyeR = mMul(mRot(fkEy, e.ey), mRot(fkEx, e.ep));
  L.jaw = q.says ? mRot(fkEx, 3.2 * Math.max(0, Math.sin(t * 9.1) * Math.sin(t * 2.7 + e.t0))) : null;
  if (q.types) for (const s of ['L', 'R']) for (const [f, w, a] of [['fa', 12.7, 0], ['ga', 10.9, 2.1]]) { const z = e.busy === false ? 0 : Math.pow(Math.max(0, Math.sin(t * w + a + (s === 'L' ? 1.3 : 0) + 2 * Math.sin(t * 1.7 + a))), 3); L[f + s] = mMul(mRot(q.f[s], -z * 11), B[f + s]); }
  if (q.mouse) L.faR = mMul(mRot(q.f.R, -Math.pow(Math.max(0, Math.sin(t * 2.9)), 12) * 9), B.faR);
  if (q.says) { const g = Math.sin(t * 1.9) + 0.6 * Math.sin(t * 3.1); L.loR = mMul(B.loR, mRot(fkEx, g * 4)); L.haR = mMul(B.haR, mRot(fkEz, g * 5)); }
}
function folkStill(e) { e.L.lids = mRot(fkEx, lidRest); if (e.look != null && !e.yaw) { e.yaw = e.look; e.L.neck = mMul(mRot(fkEy, e.yaw * 0.38), e.pose.L.neck || fkOne); e.L.head = mMul(mRot(fkEy, e.yaw * 0.62), e.pose.L.head || fkOne); } }
// ---- each frame that is drawn: who is seen, how big, where
const fkFm = new THREE.Matrix4(), fkFi = new THREE.Matrix4(), fkFv = new THREE.Vector3(), fkFf = new THREE.Frustum(), fkFs = new THREE.Sphere(), fkFcam = new THREE.Vector3(1e9, 0, 0), fkFcq = new THREE.Quaternion(), fkFq2 = new THREE.Quaternion(), fkFp2 = new THREE.Vector3();
function folkSeen(e) { for (let p = e.o; p; p = p.parent) { if (!p.visible) return false; if (p === root) return true; } return false; }
function folkWake() { folk.until = performance.now() + 10000; if (!folk.beat) { folk.beat = true; requestAnimationFrame(folkBeat); } }
let folkN = 0;
function folkBeat(now) {              // the life: a frame asked for now and then, till nobody has moved for ten seconds
  if (now > folk.until || document.hidden || !folk.on || mode === 'replay') { folk.beat = false; return; }
  if (++folkN % 2 === 0 && folk.alive) invalidate(1); requestAnimationFrame(folkBeat);
}
function folkTick(now) {
  const F = folk; if (!F.on) return; const dt = Math.min(0.1, Math.max(0, (now - (F.last || now)) / 1000)); F.last = now;
  fkFi.copy(root.matrixWorld).invert(); cam.matrixWorld.decompose(fkFp2, fkFq2, fkFv); if (fkFp2.distanceToSquared(fkFcam) > 1e-6 || Math.abs(fkFq2.dot(fkFcq)) < 0.9999995) { fkFcam.copy(fkFp2); fkFcq.copy(fkFq2); folkWake(); }
  fkFm.multiplyMatrices(cam.projectionMatrix, cam.matrixWorldInverse); fkFf.setFromProjectionMatrix(fkFm);
  const tall = cv.clientHeight / (2 * Math.tan(cam.fov * Math.PI / 360)) * 1.7, act = now < F.until; let alive = 0, feet = false; const near = [];
  if (F.list.length > F.cap) folkRoom(Math.ceil(F.list.length * 1.35 / 16) * 16);
  const D_ = F.D; let up = false;
  for (const e of F.list) {
    const lot = J.drawn && e.room ? J.of[e.room] : null, seen = folkSeen(e) && !(lot && !lot.ready); if (seen !== e.seen) { e.seen = seen; F.sig = ''; feet = true; } if (!seen) { e.lod = -1; continue; }
    if (e.slot < 0) { e.slot = F.free.pop(); folkFill(folkPack(e.p, e.sh, 1), e.slot * F.max[1], e.slot); e.dirty = true; if (e.lod > 2) e.lod = 2; }
    const w = e.o.matrixWorld.elements; fkFv.set(w[12], w[13] + 0.9, w[14]); const d = fkFv.distanceTo(fkFcam), px = tall / Math.max(0.3, d); fkFs.center.copy(fkFv); fkFs.radius = 1.6; const inn = fkFf.intersectsSphere(fkFs);
    const was = e.lod < 0 ? 2 : e.lod, a = was === 0 ? 215 : 250, b = was <= 1 ? 62 : 74; e.want = !inn && !e.lead ? 2 : px > a || (e.lead && px > 90) ? 0 : px > b ? 1 : 2; if (e.want === 0) near.push([e.lead ? -1 : d, e]); if (e.want === 2 || !inn) { if (e.want !== e.lod) { e.lod = 2; } }
    if (inn && px > 60 && act && !e.calm) alive++;
    // moved, or alive and near enough to see it
    let moved = e.dirty; fkFm.multiplyMatrices(fkFi, e.o.matrixWorld); const m = fkFm.elements; for (let i = 0; i < 16; i++) if (Math.abs(m[i] - e.m[i]) > 1e-6) { moved = true; e.m[i] = m[i]; feet = true; }
    let bones = e.dirty; let done = false; if (e.drive) { done = e.drive(e, dt, now); bones = true; } else if (act && !e.calm && inn && px > 60) { folkLive(e, now, dt); bones = true; } else if (e.dirty) folkStill(e);
    if (bones && !done) folkFK(e);
    if (bones || moved) { up = true; const o = e.slot * 512, O = e.rows, s = e.front ? 1 : -1;               // (the file's people look along +z, the page's figures along -z)
      const m0 = [m[0] * s, m[4], m[8] * s, m[12], m[1] * s, m[5], m[9] * s, m[13], m[2] * s, m[6], m[10] * s, m[14]];
      for (let i = 0; i < 37; i++) { const r = i * 12; for (let j = 0; j < 3; j++) { const x = m0[j * 4], y = m0[j * 4 + 1], z = m0[j * 4 + 2], q = o + r + j * 4; D_[q] = x * O[r] + y * O[r + 4] + z * O[r + 8]; D_[q + 1] = x * O[r + 1] + y * O[r + 5] + z * O[r + 9]; D_[q + 2] = x * O[r + 2] + y * O[r + 6] + z * O[r + 10]; D_[q + 3] = x * O[r + 3] + y * O[r + 7] + z * O[r + 11] + m0[j * 4 + 3]; } }
      if (e.dirty) for (let i = 0; i < 12; i++) for (let j = 0; j < 4; j++) D_[o + (112 + i) * 4 + j] = e.T[i][j]; e.dirty = false; }
  }
  F.alive = alive; if (up) F.u.uB.value.needsUpdate = true;
  // whole ones for the few nearest
  near.sort((a, b) => a[0] - b[0]); const keep = new Set(near.slice(0, F.near).map(x => x[1])); let fills = 0;
  for (const e of F.list) if (!e.seen && e.big >= 0) { F.big[e.big] = null; e.big = -1; }
  for (const e of F.list) if (e.seen) { if (e.big >= 0 && !keep.has(e) && (e.want > 0 || near.length > F.near)) { F.big[e.big] = null; e.big = -1; } if (keep.has(e) && e.big < 0 && fills < 2) { const i = F.big.indexOf(null); if (i >= 0) { F.big[i] = e; e.big = i; folkFill(folkPack(e.p, e.sh, 0), F.cap * F.max[1] + i * F.max[0], e.slot); fills++; } } const l = e.big >= 0 && e.want === 0 ? 0 : Math.max(1, e.want); if (l !== e.lod) { e.lod = l; F.sig = ''; } }
  if (fills) invalidate(60);
  if (F.sig === '') { F.sig = '1'; let n = 0; for (const e of F.list) if (e.seen) n += folkPack(e.p, e.sh, e.lod ? 1 : 0).idx[e.lod].length; const g = F.mesh.geometry; if (n > g.index.count) g.setIndex(new THREE.BufferAttribute(new Uint32Array(Math.ceil(n * 1.3)), 1));
    const A = g.index.array; let k = 0; for (const e of F.list) if (e.seen) { const I_ = folkPack(e.p, e.sh, e.lod ? 1 : 0).idx[e.lod], b = e.lod ? e.slot * F.max[1] : F.cap * F.max[1] + e.big * F.max[0]; e.i0 = k; e.in = I_.length; for (let i = 0; i < I_.length; i++) A[k++] = I_[i] + b; } g.index.clearUpdateRanges(); if (!F.fresh) g.index.addUpdateRange(0, k); g.index.needsUpdate = true; g.setDrawRange(0, k); }
  if (feet) { let k = 0; const f = F.foot; for (const e of F.list) if (e.seen && !e.lead && k < 160) { const s = e.sh ? 0.62 : 0.80, m = e.m, z = e.sh ? 0 : -0.22; fkFm.set(m[0] * s, 0, m[8] * s, m[12] + m[8] * z, 0, s, 0, m[13] + 0.009, m[2] * s, 0, m[10] * s, m[14] + m[10] * z, 0, 0, 0, 1); f.setMatrixAt(k++, fkFm); } f.count = k; f.instanceMatrix.needsUpdate = true; }
  F.fresh = false; if (F.fall) folkFall();
  for (let i = F.list.length - 1; i >= 0; i--) { const e = F.list[i]; if (!e.loose || e.seen) { e.lost = 0; continue; } let q = e.o; while (q && q !== root) q = q.parent; if (!q && !e.lead && (e.lost = (e.lost || 0) + 1) > 900) folkDrop(e); }          // (a game over: its people let go)
}
// what people_try.py asks: how far each one's lowest sole is from the floor, and a sitter's lowest hip from the seat (metres)
function folkCheck() {
  const out = [], v = [0, 0, 0]; for (const e of folk.list) { if (!e.seen || e.lead) continue; folkFK(e); const pk = folkPack(e.p, e.sh, 0); let feet = 9, hips = 9, bad = false;
    for (let i = 0; i < pk.n; i++) { const kd = pk.k[i * 2 + 1]; if (kd !== 5) continue; let y = 0, z = 0; const P = [0, 1, 2].map(j => pk.pos[i * 4 + j] / 16000); for (let j = 0; j < 4; j++) { const w = pk.bw[i * 4 + j] / 255; if (!w) continue; const r = pk.bi[i * 4 + j] * 12; y += w * (e.rows[r + 4] * P[0] + e.rows[r + 5] * P[1] + e.rows[r + 6] * P[2] + e.rows[r + 7]); z += w * (e.rows[r + 8] * P[0] + e.rows[r + 9] * P[1] + e.rows[r + 10] * P[2] + e.rows[r + 11]); }
      if (!(y === y)) bad = true; feet = Math.min(feet, y); }
    if (!e.sh) hips = lowHip(e);
    out.push({who: e.p.n, room: e.room || '', sit: !e.sh, feet, hips: e.sh ? null : hips - (e.seat || 0.47), nan: bad, kind: e.kind, lod: e.lod}); } return out;
}
// ---- on their feet and going: the captured walk's turns laid over the standing pose, the lower sole on the floor
const fkQa = new THREE.Quaternion(), fkQb = new THREE.Quaternion(), fkQc = new THREE.Quaternion(), fkQm = new THREE.Matrix4();
const mQ = (m, q) => q.setFromRotationMatrix(fkQm.set(m[0], m[1], m[2], 0, m[3], m[4], m[5], 0, m[6], m[7], m[8], 0, 0, 0, 0, 1)), qM = q => { const e = fkQm.makeRotationFromQuaternion(q).elements; return [e[0], e[4], e[8], e[1], e[5], e[9], e[2], e[6], e[10]]; };
folk.legK = e => (e.p.P[folk.ix.thiL * 3 + 1] - e.p.P[folk.ix.fooL * 3 + 1]) / folk.clip.hip;
folk.stride = e => folk.legK(e) * folk.clip.rate.reduce((s, x) => s + x, 0) / folk.clip.n;          // metres in two steps
function soles(p) {              // heel, ball and tip of each shoe, at rest
  if (p.soles) return p.soles; const out = [], q = p.parts.find(x => x.m.k === 5), P = q.s[0][0], n = q.m.v[0];
  for (const [b, g] of [['fooL', 1], ['fooR', -1]]) { let a = 9, z = -9, x = 0, c = 0; for (let i = 0; i < n; i++) if (P[i * 3] * g > 0 && P[i * 3 + 1] < 400) { a = Math.min(a, P[i * 3 + 2]); z = Math.max(z, P[i * 3 + 2]); x += P[i * 3]; c++; } a = 9; for (let i = 0; i < n; i++) if (P[i * 3] * g > 0 && P[i * 3 + 1] < 400) a = Math.min(a, P[i * 3 + 2] / 16000); z /= 16000; x /= 16000 * Math.max(1, c);
    out.push([folk.ix[b], [x, 0, a + 0.012], 0], [folk.ix[b], [x, 0, a + (z - a) * 0.70], 0], [folk.ix[b], [x, 0.012, z - 0.015], 0.012]); }
  return p.soles = out;
}
const ARMS = /^(clav|up|lo|tw|ha|fa|fb|ga|gb|th)[LR]$/;
function folkDrive(e, dt, now) {
  const F = folk, C = F.clip, w = e.wk, q = e.pose, n = C.n, NB = F.NB, x = (((w.ph / (2 * Math.PI)) % 1 + 1) % 1) * n, i0 = Math.floor(x) % n, i1 = (i0 + 1) % n, f = x - Math.floor(x), k = Math.min(1, w.k), far = Math.max(1, w.k);
  folkLive(e, now, dt); if (!q.Q) q.Q = F.names.map(nm => q.L[nm] ? mQ(q.L[nm], new THREE.Quaternion()) : new THREE.Quaternion());
  const live = {neck: 1, head: 1, chest: 1, lids: 1, eyeL: 1, eyeR: 1, jaw: 1}, turn = (w.look || 0) * k;
  if (k > 0.002) for (let b = 0; b < NB; b++) { const nm = F.names[b]; if (nm === 'lids' || nm === 'eyeL' || nm === 'eyeR' || nm === 'jaw') continue;
    fkQa.fromArray(C.q, (i0 * NB + b) * 4); fkQb.fromArray(C.q, (i1 * NB + b) * 4); fkQa.slerp(fkQb, f); if (far > 1) { fkQc.fromArray(C.st, b * 4); fkQc.slerp(fkQa, far); fkQa.copy(fkQc); }
    if (ARMS.test(nm)) { fkQc.fromArray(C.st, b * 4).invert(); fkQa.multiply(fkQc); fkQb.identity().slerp(fkQa, w.hold && w.hold.includes(nm.slice(-1)) ? 0 : k).multiply(q.Q[b]); } else fkQb.copy(q.Q[b]).slerp(fkQa, k);     // (the arms: the capture's swing, laid on how this one holds theirs)
    let m = qM(fkQb); if (nm === 'neck' || nm === 'head') m = mMul(mRot(fkEy, (e.yaw * 0.6 + turn) * (nm === 'head' ? 0.62 : 0.38)), m); if (nm === 'spine' && w.lean) m = mMul(mRot(fkEx, w.lean * 57.3), m); e.L[nm] = m; }
  else for (const nm of F.names) if (!live[nm] && nm !== 'clavL' && nm !== 'clavR') e.L[nm] = q.L[nm] || null;
  const sw = (C.sway[i0] * (1 - f) + C.sway[i1] * f) * (1 - (w.run || 0)), r0 = q.r; q.r = [r0[0] * (1 - k) + sw * w.k, 0, r0[2] * (1 - k)]; folkFK(e); q.r = r0;
  let lo = 9; const O = e.rows; for (const [b, p, s] of soles(e.p)) { const o = b * 12; lo = Math.min(lo, O[o + 4] * p[0] + O[o + 5] * p[1] + O[o + 6] * p[2] + O[o + 7] + s); }
  const up = -lo + (w.lift || 0); for (let b = 0; b < 37; b++) O[b * 12 + 7] += up; return true;
}
// the walker's own shadow, laid flat on the floor along the sun's way
function folkFall() {
  const F = folk, e = F.list.find(x => x.lead); if (!F.shade) {
    const m = new THREE.MeshBasicMaterial({color: 0x000000, transparent: true, opacity: 0.3, depthWrite: false, side: THREE.DoubleSide, stencilWrite: true, stencilRef: 1, stencilFunc: THREE.NotEqualStencilFunc, stencilZPass: THREE.ReplaceStencilOp, polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -2});
    F.uF = {value: new THREE.Matrix4()}; m.onBeforeCompile = s => { Object.assign(s.uniforms, F.u, {uF: F.uF}); s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nuniform mat4 uF;\n' + FOLK_V).replace('#include <begin_vertex>', 'vec4 f0, f1, f2; folkAt(f0, f1, f2); vec4 fP = vec4(position / 16000.0, 1.0); vec3 transformed = (uF * vec4(dot(f0, fP), dot(f1, fP), dot(f2, fP), 1.0)).xyz;'); }; m.customProgramCacheKey = () => 'folk1f';
    F.shade = new THREE.Mesh(new THREE.BufferGeometry(), m); F.shade.frustumCulled = false; F.shade.raycast = () => {}; F.shade.userData.noAO = true; F.shade.matrixAutoUpdate = false; root.add(F.shade); }
  const s = F.shade, on = !!(F.warm && F.fall && e && e.seen && e.slot >= 0); s.visible = on; if (!on) return;
  const g = F.mesh.geometry; if (s.userData.of !== g) { s.userData.of = g; const ge = new THREE.BufferGeometry(); for (const k of ['position', 'aN', 'aU', 'aS', 'aI', 'aW']) ge.setAttribute(k, g.attributes[k]); const I_ = folkPack(e.p, e.sh, 1).idx[1], b = e.slot * F.max[1]; ge.setIndex(new THREE.BufferAttribute(I_.map(i => i + b), 1)); ge.boundingSphere = new THREE.Sphere(new THREE.Vector3(), 1e4); s.geometry.dispose(); s.geometry = ge; }
  const l = fkFv.copy(F.fall.sun.target.position).sub(F.fall.sun.position).normalize(); if (l.y > -0.2) l.set(0.3, -1, 0.3).normalize(); let ax = l.x / l.y, az = l.z / l.y; const hl = Math.hypot(ax, az); if (hl > 0.8) { ax *= 0.8 / hl; az *= 0.8 / hl; } const h = F.fall.h;
  fkFm.set(1, -ax, 0, ax * h, 0, 0, 0, h, 0, -az, 1, az * h, 0, 0, 0, 1); F.uF.value.copy(root.matrixWorld).invert().multiply(fkFm).multiply(root.matrixWorld);
}
// for the layers over the 3D (the fire drill, the games): one of these people in an Object3D of their own, which the
// layer moves; folk.walk(o, phase, 0..1) steps them (a turn of 2 pi is two steps, folk.stride(o) metres), folk.pose(o, 'say')
const folkKit = {ready: () => folk.on, count: () => folk.on ? folk.cast.length : 0, wake: folkWake,
  add: (o, k, sitting, seed) => { if (!folk.on) return null; folkAdd(o, k, !!sitting, seed == null ? k * 977 + 3 : seed, {loose: true, front: true}); return o; }, drop: o => { if (o.userData.folk) folkDrop(o.userData.folk); },
  pose: (o, kind, c) => { const e = o.userData.folk; if (!e) return; e.drive = null; folkPose(e, e.sh ? standPose(e.p, Object.assign({kind}, c)) : sitPose(e.p, Object.assign({seat: 0.47, desk: null, edge: 0.4, kind}, c))); }, look: (o, deg) => { const e = o.userData.folk; if (e) e.look = deg; },
  walk: (o, ph, a, more) => { const e = o.userData.folk; if (!e) return; e.drive = folkDrive; e.wk = Object.assign(e.wk || {}, {ph, k: a}, more); }, stride: o => o.userData.folk ? folk.stride(o.userData.folk) : 1.3,
  // (the games) hands where they are wanted: {L: {p: [x, y, z] in the person's own frame, z ahead}, R: ..}; c: {bend, kind}
  reach: (o, at, c) => { const e = o.userData.folk; if (!e || !e.sh) return; const q = standPose(e.p, Object.assign({kind: 'idle'}, c)); if (c && c.bend) q.L.spine = mRot(fkEx, c.bend); for (const [s, g] of [['L', 1], ['R', -1]]) { const t = at[s]; if (!t) continue; q.arm(s, t.p, t.e || [g * 0.6, -0.8, -0.3], t.f || [0, 0, 1], t.b || [0, 1, 0], 0.5); q.curl(s, ...(t.c || [24, 30, 26, 32, 10])); } folkPose(e, q); },
  // where a hand really is, as last drawn (an arm ends where it ends): the wrist and the fingers' root, in the person's own frame
  hand: (o, s) => { const e = o.userData.folk; if (!e || !e.seen) return null; const O = e.rows, P = e.p.P, at = n => { const i = folk.ix[n], r = i * 12, x = P[i * 3], y = P[i * 3 + 1], z = P[i * 3 + 2]; return [0, 4, 8].map(j => O[r + j] * x + O[r + j + 1] * y + O[r + j + 2] * z + O[r + j + 3]); }; return [at('ha' + s), at('ga' + s)]; },
  // and the eyes' middle (a hat sits by it: not everybody is as tall)
  eyes: o => { const e = o.userData.folk; if (!e || !e.seen) return null; const O = e.rows, P = e.p.P, q = [0, 0, 0]; for (const n of ['eyeL', 'eyeR']) { const i = folk.ix[n], r = i * 12; [0, 4, 8].forEach((j, k) => { q[k] += (O[r + j] * P[i * 3] + O[r + j + 1] * P[i * 3 + 1] + O[r + j + 2] * P[i * 3 + 2] + O[r + j + 3]) / 2; }); } return q; }};
function figure(sitting, k) {
  const key = (sitting ? 's' : 'u') + k;
  if (figCache[key]) return figCache[key];
  const skin = SKIN[k % SKIN.length], shirt = SHIRT[k % SHIRT.length], pants = PANTS[(k * 3 + 1) % PANTS.length],
    hair = HAIR[k % HAIR.length], shoe = 0x1a1a1a;
  const cap = (r, l) => new THREE.CapsuleGeometry(r, l, 4, 10), sph = r => new THREE.SphereGeometry(r, 14, 10);
  const bx = (w, h, d) => new THREE.BoxGeometry(w, h, d), neck = () => new THREE.CylinderGeometry(0.05, 0.055, 0.1, 10);
  const P = [];
  if (sitting) {                                    // on a seat about 0.5 m up
    P.push(part(bx(0.36, 0.15, 0.46), pants, 0, 0.58, -0.08));                 // thighs
    for (const s of [-1, 1]) {
      P.push(part(cap(0.055, 0.36), pants, s * 0.1, 0.30, -0.3));              // shins
      P.push(part(bx(0.1, 0.07, 0.22), shoe, s * 0.1, 0.035, -0.36));          // shoes
      P.push(part(cap(0.05, 0.2), shirt, s * 0.215, 0.93, 0.02, 0.45));        // upper arms
      P.push(part(cap(0.045, 0.22), shirt, s * 0.2, 0.79, -0.2, Math.PI / 2)); // forearms on the desk
      P.push(part(sph(0.045), skin, s * 0.19, 0.79, -0.37));                   // hands
    }
    P.push(part(cap(0.17, 0.26), shirt, 0, 0.93, 0.06, 0.08, 0, 1, 1, 0.66)); // torso, leaning back a little
    P.push(part(neck(), skin, 0, 1.21, 0.06));
    P.push(part(sph(0.1), skin, 0, 1.34, 0.04, 0, 0, 1, 1.12, 1));            // head
    P.push(part(sph(0.104), hair, 0, 1.38, 0.07, 0, 0, 1, 0.85, 1));          // hair
  } else {
    for (const s of [-1, 1]) {
      P.push(part(cap(0.068, 0.7), pants, s * 0.1, 0.46, 0));                  // legs
      P.push(part(bx(0.1, 0.07, 0.24), shoe, s * 0.1, 0.035, -0.04));
      P.push(part(cap(0.048, 0.5), shirt, s * 0.24, 1.12, 0, 0, s * 0.07));     // arms
      P.push(part(sph(0.045), skin, s * 0.265, 0.8, 0));
    }
    P.push(part(bx(0.34, 0.16, 0.21), pants, 0, 0.88, 0));                     // hips
    P.push(part(cap(0.175, 0.3), shirt, 0, 1.2, 0, 0, 0, 1, 1, 0.66));         // torso
    P.push(part(neck(), skin, 0, 1.5, 0));
    P.push(part(sph(0.1), skin, 0, 1.63, -0.01, 0, 0, 1, 1.12, 1));
    P.push(part(sph(0.104), hair, 0, 1.67, 0.02, 0, 0, 1, 0.85, 1));
  }
  return (figCache[key] = mergeGeometries(P) || new THREE.CapsuleGeometry(0.2, sitting ? 0.8 : 1.3, 4, 8));
}
// 7 Dec: a person moves with the cameras now, so their soft shadow is their
// own (a disc under them), not baked into the room's floor where they sat first
let footMat = null;
const footGeo = {};
function person(x, z, sitting, parent, ry, k, seed) {
  if (folk.on) {                     // (24 Dec) only their place: folk.mesh draws them all
    const o = new THREE.Object3D(); o.userData.person = true; o.userData.fig = [!!sitting, k || 0]; o.position.set(x, 0, z); o.rotation.y = ry || 0;
    (parent || root).add(o); folkAdd(o, k || 0, !!sitting, seed == null ? (k || 0) * 7919 + 13 : seed); return o;
  }
  const m = new THREE.Mesh(figure(!!sitting, k || 0), figMat);
  m.userData.person = true;          // the live people: hidden in Building Replay
  m.userData.fig = [!!sitting, k || 0];
  m.userData.noAO = true;
  m.position.set(x, 0, z); m.rotation.y = ry || 0; m.castShadow = m.receiveShadow = true;
  if (!footMat) footMat = new THREE.MeshBasicMaterial({color: 0x000000, alphaMap: haloTex, transparent: true, opacity: 0.3, depthWrite: false,
    polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -2});
  const fs = sitting ? 0.8 : 0.62;
  const f = new THREE.Mesh(footGeo[fs] || (footGeo[fs] = new THREE.PlaneGeometry(fs, fs)), footMat);
  f.rotation.x = -Math.PI / 2; f.position.y = 0.008; f.userData.noAO = true; f.renderOrder = -1; m.add(f);
  (parent || root).add(m); return m;
}
// a monitor in use: its page on the face toward the sitter (axis 'x' or 'z'
// of the monitor's own box, sign +1/-1). 1 Dec: an office's lit screens are
// as many as the people the cameras count there. (Defined before the rooms
// are built: a const used by a builder must exist when the builder runs.)
const workMat = new THREE.MeshBasicMaterial({map: T.work});
// 23 Dec: a room's lit screens are one mesh and follow the live count (they were made once, with the
// people known as the room was built, and stayed so)
const workGeo = new THREE.PlaneGeometry(0.29, 0.26), litOf = {};
function seatScreens(r, g, seatMons, most, lit) {
  delete litOf[r.name]; g.updateMatrixWorld(true);
  const inv = g.matrixWorld.clone().invert(), at = [], upto = [0], p = new THREE.Object3D();
  for (const ms of seatMons.slice(0, most)) {
    for (const [m, ax, sg] of ms || []) {
      if (ax === 'x') { p.rotation.set(0, sg > 0 ? Math.PI / 2 : -Math.PI / 2, 0); p.position.set(sg * 0.017, 0, 0); }
      else { p.rotation.set(0, sg > 0 ? 0 : Math.PI, 0); p.position.set(0, 0, sg * 0.017); }
      if (m.userData.wide) p.scale.set(1.8, 1.2, 1); else p.scale.set(1, 1, 1);       // a single 24-inch screen, not one of a pair
      p.updateMatrix(); at.push(inv.clone().multiply(m.matrixWorld).multiply(p.matrix));
    }
    upto.push(at.length);
  }
  if (!at.length) return;
  const im = new THREE.InstancedMesh(workGeo, workMat, at.length); at.forEach((m, i) => im.setMatrixAt(i, m)); im.computeBoundingSphere();
  im.userData.noAO = true; g.add(im); litOf[r.name] = {im, upto}; lightUp(r.name, lit);
}
function lightUp(name, n) { const s = litOf[name]; if (s) { s.im.count = s.upto[Math.min(s.upto.length - 1, n || 0)]; s.im.visible = s.im.count > 0; } }

// ------------------------------------------------------------ the rooms
const cx = 13.4, cz = 5.3;     // the two rooms' middle on the plan
const LEVEL = 3.6;             // floor to floor, m
// 5 Dec night (his overview video): the courtyard's void, open through the
// first floor and glazed over on the cafe floor (Atrium Glass) -- on the plan
const ATRIUM = [21.8, 24.8, 5.2, 8.2];
// 14 Dec (Shamroze: "vending machine washroom wali deewar ke saath ... uske saath hi basement mein
// jaane ki seedhiyan"): the snack machine's place (plan x, z of its middle) against the washroom's
// side wall, and the stair down to the basement beside it, along the back wall: [x, z, w, d], its
// top at the washroom end, going down westward. From his words; no camera sees this corner.
// (its top step 1.3 m short of the washroom wall: the floor there is the landing it is entered from)
const VEND = [26.45, 38.3], BSTAIR = [19.7, 39.95, 5.85, 1.4];
// 14 Dec (Shamroze, with the cameras nvr4 ch12 -- the door he ringed -- and nvr1 ch12): the cafe
// floor's fire exit, a door in the Gaming Area's tall wall behind the snooker table and the black
// steel stair from it down the west side to the smoking garden (plan metres: the flights' outer
// edge x0, width w, the top landing's garden edge zt, n risers a flight); the basement's, a
// window of the Basement Meeting Room's west wall (z from, to) out to a light well and the garden.
// His words and the cameras, no plan yet -- correct them from the fire-exit plans.
// (15 Dec, the plan: the basement's rooms start at z 31.1, so the window moved with DL Department's west wall)
const CAFE_FS = {x0: -1.25, w: 1.1, zt: 21.0, go: 0.25, n: 20}, B_WIN = [31.9, 33.1];
// 14 Dec (Shamroze: "basement ke stair se utarte hi andar ek fire ka darwaza hai push ka, wahan se
// niklogey to H ke bahar back street pe"): the push-bar door in DL Department's back wall at the
// basement stair's foot, opening straight onto the back street ("direct street mein"), which lies
// at the basement's level there and rises along the back (B_LANE: flat to x0, a ramp to x1) to the
// ground by H Backside Street. Where the slope is, is andaza (fire_drill.yaml basement_exit)
const GATE_LEAVES = [];                 // the genset gate's two leaves (and the bolt between), opened in a drill
const PE_LEAVES = [];                   // the basement's push-bar door, opened onto the back street in a drill
// 15 Dec (his photos 189-194: the door stands straight ahead at the flight's foot, not beside it): the
// push-bar door in a cross wall at the foot (xw, from zd, dw wide), a short lobby behind it, and its
// way out through the back wall (x0, ow wide) onto the street -- the lobby is andaza
const B_FX = {xw: 18.75, zd: 40.2, x0: 17.8, ow: 0.9, dw: 0.95, zw: 41.2, well: [11.9, 41.32, 7.9, 1.1]}, B_LANE = [26.0, 38.0];
// 15 Dec (Shamroze's "Emergency exit" video: "cafe se stairs utar ke ... 2 options, genset wala gate warna 1
// or emergency exit"): from the steel stair's foot the other way -- along the west side (AC outdoor units on
// the wall, the basement's low windows, a planter of marigolds), a yard (a manhole, a yellow water tank, a
// tree), a narrow alley, and a blue steel door out to the back street with a red BREAK GLASS call point
// beside it (nvr1 ch20 "Emergency Exit" sees the alley). How far along the west side: andaza
// (fire_drill.yaml emergency_door). The door swings out while a drill runs (PE_LEAVES)
const W_EX = {wall: -3.1, plant: -2.45, yard: [-5.6, 33.8, 5.5, 4.6], alley: -1.7, door: [-1.55, -0.12, 41.2]};
const W_DOOR = [W_EX.door[0], W_EX.door[2] - 0.08, W_EX.door[1] - W_EX.door[0], 0.16];
// 15 Dec (his photos 96, 103-104, 140-143): the west side lies DROP below the garden -- five slate steps
// down at the passage's head (W_STEPS, z), the passage, the yard and the alley low; past the blue door
// the street is low too until five steps up (W_UP, x) -- those last steps are andaza
const DROP = 0.9, W_STEPS = [15.3, 16.7], W_UP = [0.0, 1.4];
const W_HOLE = [[-2.45, 15.3], [-0.05, 15.3], [-0.05, 41.32], [W_UP[1], 41.32], [W_UP[1], 44.0], [-1.3, 44.0], [-1.3, 41.32],
  [W_EX.alley, 41.32], [W_EX.alley, 38.4], [W_EX.yard[0], 38.4], [W_EX.yard[0], 33.8], [W_EX.plant, 33.8]];
function westY(x, z) {          // the ground's height (plan metres) where the west side is low; 0 elsewhere
  if (z >= 41.32) return z > 44.05 || x < -1.35 || x > W_UP[1] ? 0 : x <= W_UP[0] ? -DROP : -DROP * (1 - (x - W_UP[0]) / (W_UP[1] - W_UP[0]));
  const inP = x >= W_EX.plant && x <= 0 && z >= W_STEPS[0], inY = x >= W_EX.yard[0] && x < W_EX.plant && z >= 33.8 && z <= 38.4;
  if (!inP && !inY) return 0;
  return z < W_STEPS[1] ? -DROP * (z - W_STEPS[0]) / (W_STEPS[1] - W_STEPS[0]) : -DROP;
}
const rooms = {}, groups = {};
// 5 Dec (Shamroze's walk of the ground floor: AutoOS and Creative on the
// lobby's right, the left lane's rooms on its sides): a room may open to the
// side -- its glass front, local z = 0, on the plan's -x or +x side, or at the
// back (+z). r.x, r.z, r.w, r.d stay its footprint on the plan; its builder
// draws it in its own frame, where w runs along the front and d into the room.
function local(r) {
  if (r.opens !== '-x' && r.opens !== '+x') return r;
  return local.c[r.name] || (local.c[r.name] = Object.assign({}, r, {w: r.d, d: r.w}));
}
local.c = {};
function roomGroup(r) {
  // each floor at its own height: -1 the basement, 1 the first, 2 the cafe floor
  const g = new THREE.Group(), y = (r.level || 0) * LEVEL;
  if (r.opens === '-x') { g.position.set(r.x - cx, y, r.z + r.d - cz); g.rotation.y = Math.PI / 2; }
  else if (r.opens === '+x') { g.position.set(r.x + r.w - cx, y, r.z - cz); g.rotation.y = -Math.PI / 2; }
  else if (r.opens === '+z') { g.position.set(r.x + r.w - cx, y, r.z + r.d - cz); g.rotation.y = Math.PI; }
  else g.position.set(r.x - cx, y, r.z - cz);
  g.userData.place = r.name; root.add(g); groups[r.name] = g; rooms[r.name] = r; return g;
}
function downlights(r, g, n, cols, key) {
  const rows = Math.ceil(n / cols), grp = new THREE.Group(); g.add(grp);
  for (let i = 0; i < n; i++) { const c = i % cols, w = Math.floor(i / cols);
    const x = r.w * (c + 0.5) / cols, z = r.d * (w + 0.5) / rows;
    cyl(0.085, 0.085, 0.02, M.shelfLight, x, H - 0.01, z, grp); halo(x, H - 0.05, z, 0x544f46, 0.3, grp); }
  asset(grp, r, key);
}
// 1 Dec (Shamroze: "3d hang ho rahi"): a place is built the first time it is
// shown. The tab opens on the entrance, yet a phone built all fifty-eight
// places before its first frame; a floor or "Whole building" builds the rest
// when chosen. Every place's (empty) group is made now, for the bar and picking.
for (const r of D.rooms) roomGroup(r);
const built = {};
function buildRoom(r) {
  if (built[r.name]) return;
  built[r.name] = 1;
  try { buildPlace(r); } finally { try { dressPlace(groups[r.name]); } catch (e) {} tagStill(groups[r.name]); }      // (23 Dec: its pieces may be drawn joined)
}
function buildPlace(r) {
  const g = groups[r.name];
  r = local(r);                     // a room turned to the side is built in its own frame
  if (r.kind === 'entrance') { buildEntrance(r, g); return; }
  if (r.kind === 'skylight') { buildSkylight(r, g); return; }      // glass over a hole: no floor
  const own = floorOfRoom(r); roomNow = r;           // (23 Dec: the place's own floor, RS)
  const floorMat = own || (r.kind === 'boardroom' ? M.carpet.clone() : M.floor.clone());
  if (!own) {
  floorMat.map = floorMat.map.clone(); floorMat.map.needsUpdate = true;
  if (r.kind === 'boardroom') floorMat.color.setHex(0x8a8c90);    // 10 Dec, his photos: a charcoal carpet, not light grey
  if (r.kind === 'reception' && M.floor.userData.real) floorMat.color.setRGB(2.2, 2.2, 2.15);   // and the Reception's white porcelain
  const unit = floorMat.userData.unit || (r.kind === 'boardroom' ? 1.0 : 0.8);   // metres a texture covers
  floorMat.map.repeat.set(r.w / unit, r.d / unit);
  if (floorMat.normalMap) { floorMat.normalMap = floorMat.normalMap.clone(); floorMat.normalMap.needsUpdate = true; floorMat.normalMap.repeat.set(r.w / unit, r.d / unit); }
  if (floorMat.roughnessMap) { floorMat.roughnessMap = floorMat.roughnessMap.clone(); floorMat.roughnessMap.needsUpdate = true; floorMat.roughnessMap.repeat.set(r.w / unit, r.d / unit); }
  }
  const f = plane(r.w, r.d, floorMat, r.w / 2, 0, r.d / 2, 0, g); f.rotation.x = -Math.PI / 2;
  f.userData.room = r.name; picks.push(f);
  segRec = [];
  try { builderOf(r)(r, g); } finally { roomWalls[r.name] = wallsOf(r, g, segRec); segRec = null; roomNow = null; }
  ceiling(r, g);
  colourRoom(r, g);
  try { roomSign(r, g); } catch (e) {}
  try { doorSlats(r, g); } catch (e) {}
}
// 14 Dec, his phone photos of the first floor (24-90): beside nearly every
// room's glass door stands a tall oak panel of horizontal slats, on the
// corridor side. Drawn for the first floor's rooms only, where it fits.
function doorSlats(r, g) {
  if ((r.level || 0) !== 1 || SIGN_SKIP.has(r.kind) || !['openoffice', 'datacentre'].includes(r.kind)) return;
  const w = roomWalls[r.name]; if (!w || !w.door || !w.door.hw) return;
  const [px, pz] = w.door.p, [nx, nz] = w.door.n, tx = -nz, tz = nx, off = w.door.hw + 0.3;
  const fits = (x, z) => x > 0.25 && x < r.w - 0.25 && z > -0.3 && z < r.d + 0.3 && (Math.abs(nz) > 0.5 || (z > 0.25 && z < r.d - 0.25));
  for (const s of [1, -1]) {
    const x = px + s * tx * off, z = pz + s * tz * off;
    if (!fits(x, z)) continue;
    const b = box(0.45, H, 0.1, oakSlatMat(), x + nx * 0.07, H / 2, z + nz * 0.07, g); b.rotation.y = Math.atan2(nx, nz); b.castShadow = false;
    return;
  }
}
function builderOf(r) {
  return ({reception: buildReception, boardroom: buildBoard, lobbyarea: buildLobbyArea, lobby: buildLobby, openoffice: buildOpenOffice, admin: buildAdmin, cafe: buildCafe, mosque: buildMosque, pantry: buildPantry, gaming: buildGaming, commons: buildCommons,
    datacentre: buildDataCentre, lounge: buildLounge, corridor: buildCorridor, smoking: buildSmoking, ups: buildUPS, poufs: buildPoufs, coffee: buildCoffee, inverter: buildInverter,
    cafestairs: buildCafeStairs, shoerack: buildShoeRack, ablution: buildAblution, cafegate: buildCafeGate, genset: buildGenset, advisor: buildAdvisor, gcr: buildGCR, lane: buildLane, washroom: buildWashroom, garden: buildGarden, hall: buildHall,
    courtyard: buildCourtyard, generic: buildGeneric}[r.kind] || buildGeneric);
}
// a place's walls in its own frame (x along its front, z into it): solid runs
// [x1, z1, x2, z2] and the door its sign goes over. A place with walls but no
// door drawn gets one, 1.2 m in the middle of its front, so it can be walked into.
const roomWalls = {};
function wallsOf(r, g, recs) {
  const lr = r, segs = [], doors = [], v = new THREE.Vector3(); let walls = 0;
  const at = (o, x, z) => { v.set(x, 0, z || 0); for (let p = o; p !== g; p = p.parent) { if (!p) return null; p.updateMatrix(); v.applyMatrix4(p.matrix); } return [v.x, v.z]; };
  for (const s of recs || []) {
    if (s.sq) { const h = s.len / 2, c = [[-h, -h], [h, -h], [h, h], [-h, h]].map(([x, z]) => at(s.o, x, z));
      if (c.every(Boolean)) for (let i = 0; i < 4; i++) segs.push([c[i][0], c[i][1], c[(i + 1) % 4][0], c[(i + 1) % 4][1], 1, s.h]);
      continue; }
    walls++;
    const runs = s.d ? [[0, s.d[0]], [s.d[1], s.len]] : [[0, s.len]];
    for (const [a, b] of runs) { if (b - a < 0.05) continue; const p = at(s.o, a), q = at(s.o, b); if (p && q) segs.push([p[0], p[1], q[0], q[1], s.glass ? 0 : 1, s.h || H]); }
    if (s.d) { const p = at(s.o, (s.d[0] + s.d[1]) / 2), q = at(s.o, s.d[1]); if (p && q) doors.push([p, q]); }
  }
  if (!walls) return {segs, door: null};
  const mid = [lr.w / 2, lr.d / 2];
  let door = doors.find(([p]) => Math.abs(p[1]) < 0.35) || doors[0];
  if (!door) {
    const xm = lr.w / 2, i = segs.findIndex(s => Math.abs(s[1]) < 0.2 && Math.abs(s[3]) < 0.2 && Math.min(s[0], s[2]) < xm - 0.6 && Math.max(s[0], s[2]) > xm + 0.6);
    if (i >= 0) { const s = segs.splice(i, 1)[0], lo = Math.min(s[0], s[2]), hi = Math.max(s[0], s[2]); segs.push([lo, s[1], xm - 0.6, s[1], s[4], s[5]], [xm + 0.6, s[1], hi, s[1], s[4], s[5]]); }
    door = [[xm, 0], [xm + 0.6, 0]];
  }
  const [p, q] = door; let tx = q[0] - p[0], tz = q[1] - p[1]; const tl = Math.hypot(tx, tz) || 1; tx /= tl; tz /= tl;
  let n = [-tz, tx]; if (n[0] * (mid[0] - p[0]) + n[1] * (mid[1] - p[1]) > 0) n = [tz, -tx];
  return {segs, door: {p, n, hw: tl}};
}
// the place's name on a dark sign over its door, outside (5 Dec night,
// Shamroze: "हर रूम के बाहर उसका नाम भी लिख देना ... ये क्रिएटिव है, ये ऑटो")
const SIGN_SKIP = new Set(['garden', 'courtyard', 'lane', 'entrance', 'skylight']);
function signTex(text) {
  const c = document.createElement('canvas'), x = c.getContext('2d'), fh = phone ? 32 : 46, F = '700 ' + fh + 'px system-ui, "Segoe UI", Roboto, Arial, sans-serif';
  x.font = F; const hh = Math.round(fh * 1.7), ww = Math.min(phone ? 600 : 900, Math.ceil(x.measureText(text).width + fh * 1.7));
  c.width = ww; c.height = hh; x.font = F;
  const rr = hh * 0.24, i = 2;
  x.beginPath(); x.moveTo(i + rr, i); x.lineTo(ww - i - rr, i); x.quadraticCurveTo(ww - i, i, ww - i, i + rr); x.lineTo(ww - i, hh - i - rr); x.quadraticCurveTo(ww - i, hh - i, ww - i - rr, hh - i);
  x.lineTo(i + rr, hh - i); x.quadraticCurveTo(i, hh - i, i, hh - i - rr); x.lineTo(i, i + rr); x.quadraticCurveTo(i, i, i + rr, i); x.closePath();
  x.fillStyle = '#132134'; x.fill(); x.lineWidth = 3; x.strokeStyle = 'rgba(255,255,255,.28)'; x.stroke();
  x.fillStyle = '#2dd4bf'; x.fillRect(fh * 0.42, hh * 0.27, fh * 0.13, hh * 0.46);
  x.fillStyle = '#f5f8fc'; x.textBaseline = 'middle'; x.fillText(text, fh * 0.8, hh / 2 + 1, ww - fh * 1.05);
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = phone ? 2 : 4;
  t.wrapS = THREE.RepeatWrapping; t.repeat.x = -1;          // the scene is mirrored into place
  return [t, ww / hh];
}
function roomSign(r, g) {
  const w = roomWalls[r.name]; if (!w || !w.door || SIGN_SKIP.has(r.kind)) return;
  const [t, asp] = signTex(r.name.replace(/^140-H /, '')), h = 0.3;
  const m = new THREE.Mesh(new THREE.PlaneGeometry(h * asp, h), new THREE.MeshBasicMaterial({map: t, transparent: true, toneMapped: false}));
  const [px, pz] = w.door.p, [nx, nz] = w.door.n;
  m.position.set(px + nx * 0.09, H - 0.33, pz + nz * 0.09); m.rotation.y = Math.atan2(nx, nz);
  m.userData.noAO = true; m.userData.sign = true; g.add(m);
}
function buildVisible() {
  D.rooms.forEach(r => { if (inView(r) && !hidden(r)) { try { buildRoom(r); } catch (e) {} } });
}
// 10 Dec: from outside, a place inside the main building is behind its walls
// -- not built for "Outside" (the campus opens there; built all, a phone drew
// 2,360 meshes a frame); its floor or the place itself builds it when chosen
function hidden(r) {
  if (view !== 'outside') return false;
  const x = r.x + r.w / 2, z = r.z + r.d / 2;
  return x > BUILDING[0] && x < BUILDING[0] + BUILDING[2] && z > BUILDING[1] && z < BUILDING[1] + BUILDING[3];
}
// 1 Dec (Shamroze: "reception achha bana tha real color, baqi sab fake"): each
// room's floor, walls and chairs take the colours measured from its own
// camera (twin_colors.yaml); the hand-coloured Reception and Board Room keep theirs
// 5 Dec, the realism pass: the cameras' white balance tints every measured
// colour -- AutoOS's white walls came out sea-green (#c3d7cc), Marketing's
// light grey tiles olive-black (#443f1a, its chairs sampled), and the rooms
// were drawn olive. A painted wall is near-white and these offices' floors
// light grey porcelain, as the frames show: keep a colour's hue, take most of
// its tint away and hold its lightness in the range a wall or floor can be.
function neutral(hex, keep, lo, hi) {
  const c = new THREE.Color(hex), hsl = {}; c.getHSL(hsl);
  c.setHSL(hsl.h, hsl.s * keep, Math.min(hi == null ? 1 : hi, Math.max(lo || 0, hsl.l))); return c;
}
function cementWall() {      // the basement's grey microcement: the plaster texture, tinted
  return RS.cement;
}
function colourRoom(r, g) {
  const c = r.colors; if (!c || r.kind === 'reception' || r.kind === 'boardroom') return;
  const made = {}, furn = (c.furniture || []).filter(h => { const n = parseInt(h.slice(1), 16); return ((n >> 16) + ((n >> 8) & 255) + (n & 255)) < 300; });
  // (23 Dec, all his photos: every office's wall is the same warm white paint; the camera's colour only leans it)
  const wallC = c.wall && (is141 ? neutral(c.wall, 0.1, 0.9) : neutral(c.wall, 0.12, 0.93).lerp(new THREE.Color(1.04, 1.02, 0.99), 0.7)), floorC = c.floor && neutral(c.floor, 0.25, 0.42, 0.8);
  // 10 Dec, his basement photos (b001-b080): light grey cement walls, a light
  // beige-grey stone floor, the meeting room's a darker grey -- the cameras'
  // colours down there come out dim and brown under its lights
  const B = ((rooms[r.name] || r).level || 0) < 0 && r.kind === 'openoffice', meet = B && (r.style || {}).layout === 'meeting';
  g.traverse(o => {
    if (!o.isMesh || (o.userData.room && o.material.userData.m)) return;          // (its own floor, RS: as it is)
    if (B && o.userData.room === r.name) {
      // (14 Dec, ch21/23/24 and DL's dvr2 ch1: a grey stone, lighter than the meeting room's, not near-white)
      if (o.material.userData.real) o.material.color.setRGB(...(meet ? [1.45, 1.36, 1.24] : [2.1, 2.0, 1.82])); else o.material.color.setHex(meet ? 0x8c8780 : 0xa8a298);
      return;
    }
    // (14 Dec, DL's camera dvr2 ch1: its walls and columns are painted white; the cement is the
    // big office's and the meeting room's, the rooms marked walls: concrete)
    if (B && (r.style || {}).walls === 'concrete' && o.material === M.wall) { o.material = cementWall(); return; }
    if (o.userData.room === r.name && floorC) {
      // on a real tile texture the measured colour tints it, lighter (the texture brings its own shade)
      const col = floorC.clone();
      if (o.material.userData.real) col.lerp(new THREE.Color(0xffffff), 0.45);
      o.material.color.copy(col); return;
    }
    // (a little of its own light stands in for the bounce off a white office's ceiling and floor:
    // without it a back wall in the key light's shadow read dark brown, the cameras' walls are white)
    // (14 Dec, his first-floor photos 48-71: the offices' walls are a clean white paint; on the
    // plaster texture the measured colour left them a mottled grey-beige -- lifted there)
    if (o.material === M.wall && wallC) { if (!made.w) { made.w = M.wall.clone(); made.w.color.copy(wallC); made.w.emissive = wallC; made.w.emissiveIntensity = is141 ? 0.18 : 0.27; } o.material = made.w; }
    else if (o.material === M.concrete && c.wall) { if (!made.c) { made.c = M.concrete.clone(); made.c.color.copy(neutral(c.wall, 0.2)); } o.material = made.c; }
    else if (o.material === M.chairOrange && furn[0]) { if (!made.o) { made.o = M.chairOrange.clone(); made.o.color.set(furn[0]); } o.material = made.o; }   // (a clone keeps the real fabric)
  });
}
// 1 Dec ("3d bh max krdi effort real bnao"): soft contact shadows, baked once
// a room into one texture on its floor -- under every desk, chair, sofa,
// cabinet and person, and along the foot of each wall -- so nothing floats,
// on a phone too (which draws no real shadows). Where two overlap the darker
// wins ('lighten' on the mask), so a person in a chair is not doubly dark.
function bakeAO(r, g) {
  if (!g || !(r.w > 0) || !(r.d > 0)) return;
  const PX = phone ? 14 : 22;
  const W = Math.min(1024, Math.max(16, Math.round(r.w * PX))), Hh = Math.min(1024, Math.max(16, Math.round(r.d * PX)));
  const sx = W / r.w, sz = Hh / r.d;
  const c = document.createElement('canvas'); c.width = W; c.height = Hh;
  const q = c.getContext('2d', {willReadFrequently: true}); q.fillStyle = '#000'; q.fillRect(0, 0, W, Hh);
  q.globalCompositeOperation = 'lighten';
  const inv = g.matrixWorld.clone().invert(), bb = new THREE.Box3();
  const soft = (x0, z0, x1, z1, s, a) => {
    for (let k = 6; k >= 0; k--) {
      const e = s * k / 6, v = Math.round(255 * a * Math.pow(1 - k / 7, 1.7));
      q.fillStyle = 'rgb(' + v + ',' + v + ',' + v + ')';
      q.fillRect((x0 - e) * sx, (z0 - e) * sz, (x1 - x0 + 2 * e) * sx, (z1 - z0 + 2 * e) * sz);
    }
  };
  let any = false;
  g.traverse(o => {
    if (!o.isMesh || o.userData.room || o.userData.noAO) return;
    const m = o.material;
    if (!m || Array.isArray(m) || m.transparent || (m.isMeshBasicMaterial && !m.vertexColors)) return;
    bb.setFromObject(o).applyMatrix4(inv);
    const w = bb.max.x - bb.min.x, d = bb.max.z - bb.min.z, h = bb.max.y - bb.min.y, lo = bb.min.y;
    if (lo > 1.25 || lo < -0.2 || h < 0.03) return;
    if (Math.min(w, d) < 0.16) {                       // a wall: shade its foot
      if (h > 2.0 && Math.max(w, d) > 0.6) { soft(bb.min.x, bb.min.z, bb.max.x, bb.max.z, 0.55, 0.26); any = true; }
      return;
    }
    if (w * d > 40 || bb.max.y > 2.5) return;
    soft(bb.min.x, bb.min.z, bb.max.x, bb.max.z, Math.min(0.42, 0.08 + 0.32 * lo), Math.max(0.16, 0.46 * (1 - lo / 1.5)));
    any = true;
  });
  if (!any) return;
  const t = new THREE.CanvasTexture(c);
  const p = new THREE.Mesh(new THREE.PlaneGeometry(r.w, r.d), new THREE.MeshBasicMaterial({color: 0x000000, alphaMap: t,
    transparent: true, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -2}));
  p.rotation.x = -Math.PI / 2; p.position.set(r.w / 2, 0.006, r.d / 2);
  p.userData.noAO = true; p.userData.ao = p.userData.still = 1; p.renderOrder = -1;       // under the glass and the glows
  g.add(p);
}
// baked the first time a room is shown: a phone opening on the entrance pays
// for one room, not fifty-eight
const baked = {};
function bakeVisible() {
  let fresh = true;
  D.rooms.forEach(r0 => {
    if (baked[r0.name] || !built[r0.name] || !inView(r0)) return;
    if (fresh) { root.updateMatrixWorld(true); fresh = false; }
    baked[r0.name] = 1;
    const r = local(r0);            // its own frame, as it was built
    try { bakeAO(r, groups[r.name]); } catch (e) {}
    try { compactRoom(r.name); } catch (e) {}
  });
}
// 10 Dec (Shamroze: walk mode "smooth" on a phone too): once a place's contact
// shadows are baked, its still pieces -- furniture, walls, fittings -- are
// joined by material into a few meshes. The basement drew ~2,200 meshes a
// frame (12 fps on a phone-slow CPU, its time in three.js's per-mesh work).
// What moves, is picked or changes stays apart: the floor, assets, people,
// glows, signs, glass and other see-through things, a tree's crown (walk mode
// fades it alone), a mesh with children, anything hidden. Seats stay as
// (empty) groups, so the live people still find their chairs.
const compacted = {};
function compactRoom(name) {
  const g = groups[name]; if (!g || compacted[name] || window.__noCompact) return; compacted[name] = 1;
  g.updateMatrixWorld(true);
  const pick = new Set(picks), inv = g.matrixWorld.clone().invert(), rel = new THREE.Matrix4(), bx = new THREE.Box3(), y0 = g.matrixWorld.elements[13];
  const still = o => { for (let p = o; p && p !== g; p = p.parent) if (!p.visible || p.userData.asset || p.userData.person || p.userData.backdrop || p.userData.cut) return false; return true; };
  const bins = new Map();
  g.traverse(o => {
    if (!o.isMesh || o.isInstancedMesh || o.isSkinnedMesh || o.children.length || pick.has(o)) return;
    const m = o.material, ge = o.geometry, u = o.userData;
    if (!m || Array.isArray(m) || m.transparent || !ge || !ge.attributes.position || Object.keys(ge.morphAttributes).length) return;
    if (u.room || u.sign || u.scan || u.acGlow || u.rad || INST.has(ge) || !still(o)) return;   // (15 Dec: a leaf clump stays its own, for realPlant)
    rel.multiplyMatrices(inv, o.matrixWorld); if (rel.determinant() <= 0) return;
    bx.setFromObject(o); if (bx.min.y > y0 + 1.0 && bx.max.y > y0 + 3.0) return;
    const sig = m.uuid + '|' + (+o.castShadow) + (+o.receiveShadow) + '|' + o.renderOrder + '|' + (ge.index ? 'i' : 'n') + '|' +
      Object.keys(ge.attributes).sort().map(k => { const a = ge.attributes[k]; return k + a.itemSize + (a.normalized ? 'n' : '') + a.array.constructor.name; }).join(',');
    let b = bins.get(sig); if (!b) bins.set(sig, b = {o, list: [], objs: []});
    // (13 Dec: a plain copy -- clone() ran each shape's own constructor first, a whole
    // rounded box built and thrown away for every chair part)
    b.list.push(new THREE.BufferGeometry().copy(ge).applyMatrix4(rel)); b.objs.push(o);
  });
  for (const b of bins.values()) {
    let geo = null;
    if (b.objs.length > 1) try { geo = mergeGeometries(b.list, false); } catch (e) {}
    b.list.forEach(x => x.dispose());
    if (!geo) continue;
    const mesh = new THREE.Mesh(geo, b.o.material);
    mesh.castShadow = b.o.castShadow; mesh.receiveShadow = b.o.receiveShadow; mesh.renderOrder = b.o.renderOrder; mesh.userData.noAO = true; mesh.userData.still = 1;
    mesh.matrixAutoUpdate = false;           // (13 Dec: never moves -- not recomposed every frame)
    g.add(mesh); for (const o of b.objs) o.parent.remove(o);
  }
}

// the doorway between the Reception and the Board Room, along the Reception's
// stair-end wall (its local z, m from the garden glass)
const RECEP_BOARD = [2.35, 3.25];
function buildReception(r, g) {
  // Laid out from both cameras (30 Nov): ch16 looks along the room from the
  // stair end, ch11 across it from the glass. Local x runs the room's
  // length (0: the lounge end, w: the stair end), z its depth (0: the glass
  // facade, d: the feature wall behind the counter).
  // the glass facade along the front, its sliding doors and their operator
  // 15 Dec, his phone photos (7-9, 33-44): frameless glass -- no mullions, only the floor and head
  // channels -- between square white piers, and over it a dark awning of white lattice (jali) work
  { const fg = glassWall(r.w, 0, 0, 0, g, 2.3, 4.4);
    for (const m of fg.children.slice()) { const p = m.geometry && m.geometry.parameters; if (p && p.width === 0.05 && p.height === H) fg.remove(m); }
    for (const px of [4.62, 7.78]) box(0.32, H, 0.32, M.white, px, H / 2, -0.04, g, 0.01);
    const lat = tex(512, 128, (c, w, h) => { c.fillStyle = '#2d3034'; c.fillRect(0, 0, w, h); c.strokeStyle = '#e8e6e0'; c.lineWidth = 5;
      for (let y = 0; y <= h; y += 32) for (let x = (y / 32 % 2) * 16; x <= w; x += 32) { c.beginPath(); c.arc(x, y, 15, 0, Math.PI * 2); c.stroke(); }
      c.fillStyle = '#e8e6e0'; c.fillRect(0, 0, w, 6); c.fillRect(0, h - 6, w, 6); }, [Math.round(r.w / 1.6), 1]);
    const aw = plane(r.w, 0.75, new THREE.MeshStandardMaterial({map: lat, roughness: 0.6, metalness: 0.3, side: THREE.DoubleSide}), r.w / 2, H + 0.06, -0.36, 0, g);
    aw.rotation.x = -Math.PI / 2 + 0.14; aw.castShadow = false; }
  const op = box(2.3, 0.16, 0.14, M.frame, 3.35, 2.45, 0.08, g); asset(op, r, 'DR-01');
  halo(3.35, 2.3, 0.2, 0xfff6e0, 0.5, g);
  // 10 Dec, Shamroze's photos 1-42: the back wall runs, from the lounge end,
  // the long sofa under the big disrupt.com, the rust strip, the indigo
  // mosaic behind the counter, the rust strip, then the jali alcove with the
  // split AC over it and two armchairs; the bookshelves turn the corner onto
  // the stair-end wall. The orange TV wall is the lounge's end wall, the
  // tower AC in its corner, a tree trunk lit in a niche by the glass. Walls a
  // warm white, the floor white porcelain, the counter white-washed ash with
  // a navy stripe -- the same textures, tinted (never flat colours).
  const real = m => m.userData.real, tint = (m, rr, gg, bb, rep) => { const c = m.clone();
    if (real(m)) { c.color.setRGB(rr, gg, bb); if (rep && c.map) { c.map = c.map.clone(); c.map.repeat.set(rep[0], rep[1]); c.map.needsUpdate = true; } } return c; };
  // 23 Dec: these surfaces are his photos' own now (RS): the paint, the indigo tiles, the rust panels, the
  // carved rosettes, the limed ash of the counter, the rug
  const rw = M.wall, ash = RS.ash, golden = tint(M.oak, 2.3, 2.15, 1.75); if (!real(M.oak)) golden.color.setHex(0xd6aa73);
  const joint = (x, y, z, w, h, d) => { box(w, h, d, RS.joint, x, y, z, g).castShadow = false; };
  const rx = x => Math.min(r.w - 2.4, x);                           // (a shorter plan keeps the order)
  wall(r.w, 0, r.d, 0, rw, g);
  const xs = {sofa: 2.15, rust1: rx(4.2), mos: rx(5.9), rust2: rx(7.6), jali: rx(9.05)};
  const BEAM = 0.42, hb = H - BEAM;             // the beam along the wall: the panels end under it (his photos 14, 33)
  plane(0.9, hb, RS.coral, xs.rust1, hb / 2, r.d - 0.07, Math.PI, g);
  plane(2.5, hb, RS.mosaic, xs.mos, hb / 2, r.d - 0.07, Math.PI, g);
  plane(0.9, hb, RS.coral, xs.rust2, hb / 2, r.d - 0.07, Math.PI, g);
  { const x0 = xs.rust1 - 0.6, x1 = Math.min(r.w - 0.06, xs.jali + 0.97);
    box(x1 - x0, BEAM, 0.26, M.wall, (x0 + x1) / 2, H - BEAM / 2, r.d - 0.19, g);
    for (const px of [xs.rust1 - 0.525, xs.rust2 + 0.525, xs.jali + 0.91]) if (px < r.w - 0.1) box(0.15, hb, 0.2, M.wall, px, hb / 2, r.d - 0.16, g); }
  for (const jx of [0.95, 2.15, 3.35]) joint(jx, H / 2 + 0.05, r.d - 0.062, 0.006, H - 0.1, 0.006);
  joint(xs.sofa - 0.3, H - BEAM, r.d - 0.062, xs.rust1 + 0.0 - 0.6, 0.006, 0.006);
  // the counter in front of the mosaic, its return toward the stairs
  const counter = new THREE.Group(), cx0 = xs.mos; g.add(counter);
  const navy = plainS(0x232c42, 0.45);
  box(3.0, 0.98, 0.55, ash, cx0, 0.57, r.d - 1.55, counter, 0.03);
  box(3.04, 0.045, 0.74, ash, cx0, 1.075, r.d - 1.49, counter, 0.015);
  box(0.55, 0.98, 1.05, ash, cx0 + 1.775, 0.57, r.d - 1.05, counter, 0.03);
  box(2.94, 0.09, 0.5, navy, cx0, 0.045, r.d - 1.54, counter); box(0.5, 0.09, 1.0, navy, cx0 + 1.775, 0.045, r.d - 1.05, counter);
  { const st = plane(1.72, 0.085, navy, cx0 - 0.76, 0.575, r.d - 1.829, Math.PI, counter); st.rotation.z = 0.6; st.castShadow = false; }      // the dark channel across its front
  officeChair(cx0 + 0.3, r.d - 0.85, 0, g, M.white, M.white);
  const lap = new THREE.Group(); g.add(lap);
  box(0.34, 0.02, 0.24, M.black, cx0 + 0.1, 1.1, r.d - 1.45, lap);
  const sc = box(0.34, 0.22, 0.015, M.black, cx0 + 0.1, 1.21, r.d - 1.33, lap); sc.rotation.x = 0.25;
  box(0.5, 0.03, 0.2, M.black, cx0 + 1.0, 1.1, r.d - 1.6, lap);      // the keyboard
  asset(lap, r, 'PC-01');
  // the lounge end: the orange TV wall, the tower AC in its corner, the tree
  // trunk in its lit niche by the glass; the long sofa under the logo
  wall(r.d, 0, r.d, Math.PI / 2, rw, g);
  { const oz = (r.d + 1.1) / 2, ow = r.d - 1.15;                     // its lacquered panels: four across, two high
    plane(ow, H - 0.1, plainS(0xbd4431, 0.45), 0.068, H / 2 + 0.05, oz, Math.PI / 2, g);
    const dk = plainS(0x8f3322, 0.8);
    for (const k of [-0.25, 0, 0.25]) box(0.006, H - 0.1, 0.006, dk, 0.068, H / 2 + 0.05, oz + k * ow, g).castShadow = false;
    box(0.006, 0.006, ow, dk, 0.068, 1.18, oz, g).castShadow = false; box(0.006, 0.006, ow, dk, 0.068, 1.92, oz, g).castShadow = false; }
  const tvz = (r.d + 1.1) / 2 - 0.1, tv = new THREE.Group(); g.add(tv);
  box(0.06, 0.74, 1.3, M.black, 0.1, 1.55, tvz, tv);
  plane(1.24, 0.68, M.screen, 0.135, 1.55, tvz, Math.PI / 2, tv);
  asset(tv, r, 'TV-01');
  const tower = new THREE.Group(); g.add(tower);        // (a round white one, his photo 36)
  cyl(0.2, 0.2, 1.72, M.white, 0.34, 0.9, r.d - 0.34, tower, 28); cyl(0.23, 0.2, 0.1, M.white, 0.34, 1.81, r.d - 0.34, tower, 28); cyl(0.25, 0.25, 0.04, M.white, 0.34, 0.02, r.d - 0.34, tower, 28);
  box(0.02, 1.2, 0.15, RS.joint, 0.535, 1.0, r.d - 0.36, tower, 0.008);
  { const ex = new THREE.MeshStandardMaterial({color: 0xb3271f, roughness: 0.4}); cyl(0.055, 0.055, 0.36, ex, 0.62, 0.19, r.d - 0.18, g, 12); cyl(0.02, 0.045, 0.06, RS.black, 0.62, 0.4, r.d - 0.18, g, 8); box(0.02, 0.12, 0.05, RS.black, 0.665, 0.37, r.d - 0.18, g); }
  asset(tower, r, 'AC-02'); acHalo(r, 'AC-02', 0.6, 1.3, r.d - 0.4, g);
  { const bark = new THREE.MeshStandardMaterial({color: 0x8a7059, roughness: 0.95});     // (the trunk leans and bends, his photo 36)
    box(0.06, 2.45, 0.85, new THREE.MeshStandardMaterial({color: 0x6b655d, roughness: 0.9}), 0.04, 1.225, 0.6, g);
    const C = new THREE.CatmullRomCurve3([[0.18, 0, 0.42], [0.2, 0.55, 0.52], [0.19, 1.1, 0.44], [0.2, 1.65, 0.5], [0.18, 2.05, 0.7], [0.16, 2.42, 0.98]].map(p => new THREE.Vector3(...p)));
    const tr = new THREE.Mesh(new THREE.TubeGeometry(C, 26, 0.062, 9), bark), p = tr.geometry.attributes.position, q = rnd(77); for (let i = 0; i < p.count; i++) { const k = 1.12 - 0.12 * p.getY(i); p.setX(i, p.getX(i) + (q() - 0.5) * 0.012 * k); p.setZ(i, p.getZ(i) + (q() - 0.5) * 0.012); } tr.geometry.computeVertexNormals(); tr.castShadow = true; g.add(tr);
    for (const z of [0.17, 1.03]) box(0.08, 2.5, 0.05, M.wall, 0.06, 1.25, z, g); }
  // the room is mirrored into place, so its lettering is drawn mirrored too
  const lt = logo('disrupt.com', '#16181c'); lt.wrapS = THREE.RepeatWrapping; lt.repeat.x = -1;
  plane(2.1, 0.55, new THREE.MeshBasicMaterial({map: lt, transparent: true}), xs.sofa, 2.05, r.d - 0.075, Math.PI, g);
  // (15 Dec's white arch round the logo is gone, 23 Dec: in his photos taken inside the wall is plain --
  // from the garden it was the arch of the house opposite, seen in the glass)
  const settee = (len, x, z, n) => {                                   // armless, cream, on a limed-ash plinth, its cushions on their points
    const s = new THREE.Group(); s.position.set(x, 0, z); s.rotation.y = Math.PI; g.add(s); s.userData.seatRy = 0; s.userData.seatR = len / 2 + 0.25;
    box(len + 0.08, 0.05, 0.96, ash, 0, 0.105, 0, s, 0.01); for (const lx of [-len / 2 + 0.12, len / 2 - 0.12]) for (const lz of [-0.36, 0.36]) cyl(0.045, 0.045, 0.08, ash, lx, 0.04, lz, s, 12);
    box(len, 0.32, 0.88, RS.cream, 0, 0.29, 0.02, s, 0.045); box(len, 0.44, 0.24, RS.cream, 0, 0.6, -0.3, s, 0.07);
    for (let i = 0; i < n; i++) { const c = box(0.4, 0.4, 0.13, RS.velvet, n > 1 ? -len / 2 + 0.6 + i * (len - 1.2) / (n - 1) : 0, 0.7, -0.1, s, 0.055); c.rotation.set(-0.3, 0, Math.PI / 4); } };
  settee(2.8, xs.sofa, r.d - 0.48, 3);           // under the logo
  const rug = box(2.6, 0.015, 1.9, RS.rug, xs.sofa, 0.008, r.d - 1.85, g); rug.castShadow = false;
  { const tb = cyl(0.52, 0.34, 0.33, ash, xs.sofa, 0.18, r.d - 1.75, g, 4); tb.rotation.y = Math.PI / 4; box(0.9, 0.05, 0.9, ash, xs.sofa, 0.37, r.d - 1.75, g, 0.01); }
  { const oz = (r.d + 1.1) / 2 - 0.4; box(0.62, 0.34, 0.62, RS.velvet, 1.0, 0.27, oz, g, 0.05);          // the blue velvet ottoman on wooden feet
    for (const a of [-0.24, 0.24]) for (const b of [-0.24, 0.24]) cyl(0.03, 0.025, 0.11, ash, 1.0 + a, 0.055, oz + b, g, 8); }
  // the jali alcove: the carved white panel, the split AC over it, two
  // armchairs and the small round table with the framed bird between them
  plane(1.68, hb, RS.rosette, xs.jali, hb / 2, r.d - 0.07, Math.PI, g);
  const split = box(1.0, 0.3, 0.22, M.white, xs.jali, 2.26, r.d - 0.18, g, 0.04);
  box(0.9, 0.012, 0.02, RS.joint, xs.jali, 2.15, r.d - 0.285, g);
  asset(split, r, 'AC-01'); acHalo(r, 'AC-01', xs.jali, 2.26, r.d - 0.45, g);
  settee(0.72, xs.jali - 0.5, r.d - 0.6, 1); settee(0.72, xs.jali + 0.5, r.d - 0.6, 1);
  cyl(0.16, 0.16, 0.03, ash, xs.jali, 0.55, r.d - 0.4, g, 18); cyl(0.05, 0.08, 0.55, ash, xs.jali, 0.27, r.d - 0.4, g, 10);
  { const bird = tex(128, 128, (c, w, h) => { c.fillStyle = '#efe6d6'; c.fillRect(0, 0, w, h); c.fillStyle = '#2f6fb0'; c.beginPath(); c.ellipse(64, 70, 30, 18, -0.4, 0, Math.PI * 2); c.fill();
      c.fillStyle = '#d9533a'; c.beginPath(); c.arc(88, 50, 11, 0, Math.PI * 2); c.fill(); c.fillStyle = '#e8b13a'; c.beginPath(); c.moveTo(97, 50); c.lineTo(110, 54); c.lineTo(97, 56); c.fill();
      c.strokeStyle = '#8a6a48'; c.lineWidth = 8; c.strokeRect(4, 4, w - 8, h - 8); });
    const pf = plane(0.26, 0.26, new THREE.MeshStandardMaterial({map: bird, roughness: 0.6}), xs.jali, 0.7, r.d - 0.42, Math.PI, g); pf.rotation.x = 0.15; }
  // the stair end: the oak bookshelves at the corner, the Board Room's door
  // (9 Dec: it is entered from the Reception), the stair's glass railing
  doorWall(r.d, r.w, 0, -Math.PI / 2, rw, g, RECEP_BOARD[0], RECEP_BOARD[1]);
  const shelf = new THREE.Group(); g.add(shelf);
  // 23 Dec, his photos 19 and 25: three bays of golden oak with a dark upright between, dark shelves, the
  // indigo tiles behind and a few books standing face out
  const dkw = plainS(0x3d3733, 0.7);
  box(0.36, 0.05, 1.68, golden, r.w - 0.24, 2.46, r.d - 1.0, shelf);
  for (const dz of [-0.82, -0.31, -0.23, 0.23, 0.31, 0.82]) box(0.36, 2.46, 0.03, golden, r.w - 0.24, 1.23, r.d - 1.0 + dz, shelf);
  for (const dz of [-0.27, 0.27]) box(0.34, 2.44, 0.05, dkw, r.w - 0.24, 1.22, r.d - 1.0 + dz, g);
  for (const y of [0.55, 1.03, 1.5, 1.98]) box(0.28, 0.025, 1.6, dkw, r.w - 0.21, y, r.d - 1.0, g);
  // the books
  for (let c = 0; c < 3; c++) {
    const bk = tex(128, 640, (q, w, h) => { const rr = rnd(1601 + c), S = h / 2.46; q.fillStyle = '#1c2740'; q.fillRect(0, 0, w, h);
      for (let y = 0; y < h; y += 64) for (let x = 0; x < w; x += 64) {        // the block-printed tiles behind
        const k = rr(); q.fillStyle = k < 0.3 ? '#16203a' : k < 0.6 ? '#27497a' : '#1a2c50'; q.fillRect(x, y, 63, 63); q.strokeStyle = k > 0.75 ? 'rgba(232,232,226,.75)' : 'rgba(150,180,210,.35)'; q.lineWidth = 4;
        for (let i = 0; i < 6; i++) { const a = i * Math.PI / 3; q.beginPath(); q.arc(x + 32 + Math.cos(a) * 15, y + 32 + Math.sin(a) * 15, 13, 0, 7); q.stroke(); } }
      const sh = q.createLinearGradient(0, 0, w, 0); sh.addColorStop(0, 'rgba(0,0,0,.45)'); sh.addColorStop(0.25, 'rgba(0,0,0,.1)'); sh.addColorStop(0.75, 'rgba(0,0,0,.1)'); sh.addColorStop(1, 'rgba(0,0,0,.45)'); q.fillStyle = sh; q.fillRect(0, 0, w, h);
      const PAL = ['#d9892f', '#2f6f9a', '#d8b84a', '#c7402f', '#ecebe4', '#ece6d8', '#1f2f45', '#2d2d30', '#3d7f86', '#b9c3c8'];
      for (const y of [0.55, 1.03, 1.5, 1.98]) { let x = 8 + rr() * 14; const n = 2 + Math.floor(rr() * 3);
        for (let i = 0; i < n && x < w - 26; i++) { const bw = 20 + rr() * 16, bh = (0.2 + rr() * 0.07) * S, y1 = h - (y + 0.012) * S; q.fillStyle = PAL[Math.floor(rr() * PAL.length)]; q.fillRect(x, y1 - bh, bw, bh);
          q.fillStyle = 'rgba(0,0,0,.35)'; q.fillRect(x + bw, y1 - bh + 2, 2, bh); q.fillStyle = 'rgba(255,255,255,.55)'; q.fillRect(x + 4, y1 - bh * 0.8, bw - 8, 3); q.fillRect(x + 4, y1 - bh * 0.68, (bw - 8) * 0.7, 3); x += bw + 1; }
        q.fillStyle = 'rgba(0,0,0,.45)'; q.fillRect(0, h - (y - 0.012) * S, w, 9); } });
    plane(0.47, 2.44, new THREE.MeshStandardMaterial({map: bk, roughness: 0.8}), r.w - 0.13, 1.22, r.d - 1.54 + c * 0.54, -Math.PI / 2, shelf);
  }
  asset(shelf, r, 'LT-02');
  // (the dark hole and rail of a stair by the Board Room's door are gone, 23 Dec: photos 19-24 show the
  // floor there whole.) The door is frameless glass on black patches, a long black pull; a small screen beside it
  { const a = RECEP_BOARD[0], b = RECEP_BOARD[1], zd = a > b ? [b, a] : [a, b], zm = (zd[0] + zd[1]) / 2, dw = zd[1] - zd[0], pane = plane(dw - 0.04, 2.1, M.glass, r.w, 1.06, zm, -Math.PI / 2, g); pane.castShadow = false;
    for (const y of [0.05, 2.1]) for (const z of [zd[0] + 0.12, zd[1] - 0.12]) box(0.03, 0.09, 0.2, RS.black, r.w, y, z, g);
    for (const s of [-1, 1]) box(0.025, 1.3, 0.035, RS.black, r.w + s * 0.045, 1.05, zd[1] - 0.1, g);
    box(0.03, 0.34, 0.22, RS.black, r.w - 0.08, 1.45, zd[0] - 0.24, g, 0.006); plane(0.19, 0.3, new THREE.MeshStandardMaterial({color: 0x14306e, emissive: 0x2a55b8, emissiveIntensity: 0.5, roughness: 0.3}), r.w - 0.097, 1.45, zd[0] - 0.24, -Math.PI / 2, g); }
  // the white discs hanging from the ceiling and the black spots over the counter
  for (const [dx, dz] of [[1.2, 1.6], [2.9, 1.2], [4.4, 2.0], [6.2, 1.2], [7.6, 2.0], [9.0, 1.3]]) if (dx < r.w - 0.5) { const c = cyl(0.17, 0.17, 0.012, M.white, dx, 2.52, Math.min(dz, r.d - 0.8), g, 22); c.rotation.z = Math.PI / 2; box(0.004, 0.24, 0.004, RS.joint, dx, 2.78, Math.min(dz, r.d - 0.8), g).castShadow = false; }
  box(2.2, 0.03, 0.035, RS.black, cx0, H - 0.02, r.d - 1.35, g);
  for (const s of [-0.8, -0.35, 0.1]) { const c = cyl(0.04, 0.04, 0.19, RS.black, cx0 + s, H - 0.16, r.d - 1.3, g, 12); c.rotation.x = -0.6; box(0.015, 0.08, 0.015, RS.black, cx0 + s, H - 0.06, r.d - 1.35, g); }
  // the third unit, which no camera sees and no photo shows: its place is not known, so it is not drawn
  // (23 Dec; it was a wire box in the air) -- the spot still answers a tap
  const ghost = box(1.0, 0.3, 0.22, new THREE.MeshBasicMaterial({color: 0x9aa4b1, visible: false}), 0.9, 2.62, 1.6, g); ghost.castShadow = false;
  asset(ghost, r, 'AC-03');
  downlights(r, g, 12, 4, 'LT-01');
  people(r, g, [[cx0 + 0.3, r.d - 0.85, true], [xs.sofa - 0.7, r.d - 0.6, true], [2.6, 1.3, false], [xs.jali - 0.5, r.d - 0.7, true], [xs.sofa + 0.7, r.d - 0.6, true]]);
}

// 2 Dec (Shamroze: "cartoon type"): foliage was perfect spheres of one green
// and flat star palms -- the most toy-like thing in the scene. Leaf clumps are
// now lumpy (each vertex pushed along its normal), shaded leaf by leaf in a
// few natural greens (vertex colours, one material), and palm fronds droop and
// taper. Lighter geometry on phones.
const leafMat = new THREE.MeshStandardMaterial({vertexColors: true, roughness: 0.95, metalness: 0, envMapIntensity: 0.5});
const LEAF_TONES = [[0.20, 0.34, 0.16], [0.27, 0.42, 0.19], [0.33, 0.47, 0.22], [0.24, 0.36, 0.14], [0.38, 0.46, 0.24]];
const LEAF_M = LEAF_TONES.map(([lr, lg, lb]) => new THREE.MeshStandardMaterial({color: new THREE.Color(lr * 1.1, lg * 1.15, lb), roughness: 0.8}));
const PLAIN_CLUMP = new Map();
function clump(rad, seed) {
  if (anth && (!phone || FAR.size)) {      // (23 Dec: the scanned plant is here already: the drawn one is only its size)
    const k = rad.toFixed(2); let g = PLAIN_CLUMP.get(k);
    if (!g) { g = new THREE.OctahedronGeometry(rad); g.setAttribute('color', new THREE.BufferAttribute(new Float32Array(g.attributes.position.count * 3).fill(0.25), 3)); PLAIN_CLUMP.set(k, g); }
    const m = new THREE.Mesh(g, leafMat); m.castShadow = true; m.userData.rad = rad; m.userData.seed = seed; realPlant(m); return m;
  }
  const geo = new THREE.IcosahedronGeometry(rad, phone ? 1 : 2), p = geo.attributes.position, q = rnd(seed);
  const tone = LEAF_TONES[Math.floor(q() * LEAF_TONES.length)], col = new Float32Array(p.count * 3), v = new THREE.Vector3(), seen = {};
  for (let i = 0; i < p.count; i++) {
    v.fromBufferAttribute(p, i);
    // the same corner shared by several faces moves once, so the clump stays closed
    const k = v.x.toFixed(3) + ',' + v.y.toFixed(3) + ',' + v.z.toFixed(3);
    if (!seen[k]) seen[k] = [0.78 + q() * 0.38, 0.78 + q() * 0.5];
    const [s, shade] = seen[k];
    v.multiplyScalar(s * (v.y < -rad * 0.4 ? 0.85 : 1)); p.setXYZ(i, v.x, v.y, v.z);
    const dark = 0.72 + 0.28 * (v.y / rad + 1) / 2;           // darker underneath, as in shade
    col[i * 3] = tone[0] * shade * dark; col[i * 3 + 1] = tone[1] * shade * dark; col[i * 3 + 2] = tone[2] * shade * dark;
  }
  geo.setAttribute('color', new THREE.BufferAttribute(col, 3)); geo.computeVertexNormals();
  const m = new THREE.Mesh(geo, leafMat); m.castShadow = true; m.userData.rad = rad; m.userData.seed = seed;
  realPlant(m); return m;
}
// 15 Dec ("har cheez real"): every drawn leaf clump in a pot or a bed becomes Poly Haven's
// scanned Anthurium (CC0, static/plants/anthurium), as wide as the clump, sitting where its foot
// was; the clump stays until the plant has loaded, or if it never does. A phone dresses 60.
const PLANTS = []; let anth = null, anthAsked = false;
function realPlant(m) {
  PLANTS.push(m);
  if (anth) setTimeout(() => dressPlant(m), 0); else askAnth();
}
const placeOf = o => { while (o && !(o.userData && o.userData.place)) o = o.parent; return o && o.userData.place; };
function dressPlace(g) { if (anth) g.traverse(o => { if (o.userData.rad) dressPlant(o); }); }      // (a place just built: before it is shaded and joined)
function askAnth() {
  if (anthAsked) return; anthAsked = true;
  let url; try { url = new URL('app/static/plants/anthurium/anthurium.gltf', document.baseURI).href; } catch (e) { return; }
  new GLTFLoader().load(url, gl => {
    const found = []; gl.scene.traverse(o => { if (o.isMesh && /^anthurium/.test(o.name)) found.push(o); });
    const parts = found.map(o => { const v = new THREE.Group(), c = o.clone(); c.position.set(0, 0, 0); v.add(c);
      v.traverse(k => { if (k.isMesh) { k.castShadow = true; if (k.material) k.material.side = THREE.DoubleSide; } });
      const bb = new THREE.Box3().setFromObject(v), ctr = bb.getCenter(new THREE.Vector3()); c.position.sub(new THREE.Vector3(ctr.x, bb.min.y, ctr.z));
      v.userData.w = Math.max(bb.max.x - bb.min.x, bb.max.z - bb.min.z); return v; }).filter(v => v.userData.w > 0.05);
    if (!parts.length) return;
    parts.forEach(v => { const o = v.children[0]; INST.set(o.geometry, 'p:' + o.name); });
    anth = parts; PLANTS.forEach(dressPlant);
    try { R.shadowMap.needsUpdate = true; invalidate(600); } catch (e) {}
  }, undefined, () => {});
}
let plantsDressed = 0;
function dressPlant(m) {
  if (!anth || m.userData.real || m.userData.noReal || !m.parent) return;
  let p = m.parent; while (p) { if (p.userData && p.userData.real) return; p = p.parent; }   // (a tree's canopy: the tree is dressed)
  const r = m.userData.rad, v = anth[(m.userData.seed || 0) % anth.length].clone(), s = r * 2.3 / v.userData.w;
  // (23 Dec: past its sixtieth a phone takes the light copy, not the drawn clump)
  if ((phone && plantsDressed >= 60) || m.userData.light) { const f = FAR.get(INST.get(v.children[0].geometry)); if (!f) return; v.children[0].geometry = f; }
  v.scale.setScalar(s); v.position.copy(m.position); v.position.y -= r * 0.75; v.rotation.y = (m.userData.seed || 0) % 6;
  m.parent.add(v); m.visible = false; m.userData.real = true; plantsDressed++; tagStill(v); joinAgain(placeOf(m));
}
// 24 Dec (Shamroze: the trees absolutely real): the trees are grown, not drawn. Limbs that fork the way their
// kind does, bark with relief, every leaf a small bent card with the leaf's own picture on it and the light
// coming through it (static/trees, made by walk_tools/make_trees.py). The kinds are those of his photos of
// 15 December: the flame tree over the garden's end wall, frangipani, fan palms along the west alley, feather
// palms, the dense upright trees of the street. A tree is only a place here (its kind, size and turn); GROVE
// draws all of a kind at once, the light copy of it past TREE_FAR metres, in the walk too (groveSync).
const TREE_M = {flame0: 5.0, flame1: 4.4, frangi0: 2.6, frangi1: 2.3, street0: 5.0, street1: 4.4, court0: 5.8, feather0: 2.6, feather1: 4.6, fan0: 1.1, cycad0: 0.62, rhapis0: 0.95, sword0: 0.66, fern0: 0.44};      // as tall as each was grown (a palm: its trunk)
const TREES_AT = {      // which stand where, in the order a place plants them
  'Garden': [['frangi0', 2.7], ['feather0', 2.3], ['frangi1', 2.4], ['flame0', 5.2], ['fan0', 1.2], ['feather0', 2.7], ['feather1', 4.0]],
  'H Smoking Area': [['flame1', 4.6]], 'H Street': [['feather1', 5.0]],
};
const GROVE = [], groveG = new THREE.Group(), TREE_FAR = SAFE ? 0 : phone ? 13 : 24, swayU = {value: 0}, seeU = {value: new THREE.Vector4()}, swayT = {at: 0, v: 0};
let groveKey = '', treesAsked = false; const treeShape = new Map(), treeDraw = new Map();
groveG.matrixAutoUpdate = false; root.add(groveG);
function tree(x, z, h, g, palm) {
  const t = new THREE.Group(), o = new THREE.Object3D(); t.position.set(x, 0, z); t.add(o); g.add(t);
  const place = placeOf(g), row = place && (TREES_AT[place] || [])[GROVE.filter(e => e.place === place && !e.low).length], seed = 97 + Math.round(x * 13 + z * 7), q = rnd(Math.abs(seed) + 1); q();
  const kind = typeof palm === 'string' ? palm : row ? row[0] : palm ? (h > 3.4 ? 'feather1' : 'feather0') : seed % 2 ? 'street0' : 'street1';
  const tall = row ? row[1] : palm ? h : h + 1.6;
  o.rotation.y = q() * 6.283; o.scale.setScalar(tall / TREE_M[kind] * (0.94 + q() * 0.12)); GROVE.push({t, o, kind, place, near: false});
  if (segRec) segRec.push({o: t, len: 0.32, d: null, h: Math.max(h, 2.2), sq: 1});   // walk mode goes round the trunk; the camera comes before it
  groveKey = ''; if (treesAsked === 'none') drawnTree(GROVE[GROVE.length - 1]); else askTrees(); return t;
}
// the outdoor beds, as in his photos: lady palms, sago, sword plants and lime ferns stand among the scanned Anthurium
const OUTBEDS = new Set(['140-H Entrance', 'Garden']), LEAFY = new Set(['cycad0', 'sword0', 'fern0']), BEDS = ['', 'rhapis0', 'sword0', 'cycad0', '', 'rhapis0', 'fern0'];
function bed(c, kind) {
  const seed = c.userData.seed || 0, r = c.userData.rad; kind = kind || BEDS[seed % 7]; if (!kind || treesAsked === 'none' || !c.parent) return c;
  const t = new THREE.Group(), o = new THREE.Object3D(); t.position.copy(c.position); t.position.y -= r * 0.75; t.add(o); c.parent.add(t); o.rotation.y = seed % 6; o.scale.setScalar(r / 0.30 * (0.86 + (seed % 5) * 0.07));
  c.visible = false; c.userData.noReal = true; GROVE.push({t, o, kind, place: placeOf(c), low: true, clump: c, near: false}); groveKey = ''; askTrees(); return c;
}
// (where static/trees cannot be had, the drawn ones stand: a trunk, fronds that droop or clumps of leaves)
function frond(len, droop) {
  const geo = new THREE.PlaneGeometry(len, 0.42, 8, 2); geo.rotateX(-Math.PI / 2); geo.translate(len / 2, 0, 0);
  const p = geo.attributes.position, col = new Float32Array(p.count * 3);
  for (let i = 0; i < p.count; i++) { const f = p.getX(i) / len, g = 0.10 + 0.07 * (1 - f);
    p.setZ(i, p.getZ(i) * (1 - f * 0.85) * (0.6 + 0.4 * Math.sin(Math.min(1, f * 3) * Math.PI / 2))); p.setY(i, -droop * f * f * len + Math.abs(p.getZ(i)) * 0.35);
    col[i * 3] = g * 0.75; col[i * 3 + 1] = g * 1.35; col[i * 3 + 2] = g * 0.42; }
  geo.setAttribute('color', new THREE.BufferAttribute(col, 3)); geo.computeVertexNormals(); const m = new THREE.Mesh(geo, leafMat); m.castShadow = true; return m;
}
function drawnTree(e) {
  if (e.clump) { e.clump.visible = true; e.clump.userData.noReal = false; realPlant(e.clump); return; }
  const palm = /^f(ea|an)/.test(e.kind), h = TREE_M[e.kind] * e.o.scale.x * (palm ? 1 : 0.6), q = rnd(97 + GROVE.indexOf(e)); if (e.drawn) return; e.drawn = true;
  cyl(0.09, 0.14, h, new THREE.MeshStandardMaterial({color: 0x6b5a45, roughness: 1}), 0, h / 2, 0, e.t);
  for (let i = 0; i < (palm ? 9 : 5); i++) { const c = palm ? frond(1.5, 0.35 + q() * 0.2) : clump(0.55 - i * 0.05, 97 + i); if (palm) { c.position.y = h; c.rotation.y = i * 0.698 + q() * 0.3; } else c.position.set((q() - 0.5) * 1.1, h + i * 0.24, (q() - 0.5) * 1.1); e.t.add(c); }
  tagStill(e.t); if (e.place) joinAgain(e.place);
}
// a leaf lets the sun through: seen against it, it glows; its light is the crown's, not each card's own side.
// Wood and leaves bend with the same slow wind, by swayU, which runs only while pictures are drawn.
const SWAY = 'uniform float uSway;\n', SWAYS = `#include <begin_vertex>
#ifdef USE_INSTANCING
{ float ph = dot(instanceMatrix[3].xz, vec2(1.7, 2.3)), up = max(0.0, position.y), k = up * up * 0.0021;
  transformed.x += k * (sin(uSway * 0.9 + ph) + 0.5 * sin(uSway * 1.9 + ph * 2.0)); transformed.z += k * 0.8 * sin(uSway * 0.7 + ph * 1.3);
  #ifdef USE_ALPHATEST
  transformed.y += 0.014 * sin(uSway * 2.6 + position.x * 5.0 + position.z * 4.0); transformed.x += 0.010 * sin(uSway * 3.3 + position.y * 6.0);
  #endif
}
#endif`;
function leafShader(s) {
  s.uniforms.uSway = swayU; s.uniforms.uSee = seeU; s.vertexShader = SWAY + s.vertexShader.replace('#include <begin_vertex>', SWAYS);
  s.fragmentShader = 'uniform vec4 uSee;\n' + s.fragmentShader
    // (its edge as wide as a point on the screen, whatever the distance: coverage, where the picture has several samples a point)
    .replace('#include <alphatest_fragment>', `{ vec2 tx = dFdx(vMapUv) * 1024.0, ty = dFdy(vMapUv) * 1024.0; float a = diffuseColor.a * (1.0 + 0.30 * max(0.0, 0.5 * log2(max(dot(tx, tx), dot(ty, ty)))));
  a = clamp((a - 0.45) / max(fwidth(a), 0.001) + 0.5, 0.0, 1.0);
  // in the walk: leaves between the camera and the figure step aside
  if (uSee.w > 0.5) { vec3 p = -vViewPosition; float k = dot(p, uSee.xyz) / dot(uSee.xyz, uSee.xyz), r = length(p - clamp(k, 0.0, 1.0) * uSee.xyz);
    if (k < 1.05) a *= step(fract(52.98 * fract(dot(gl_FragCoord.xy, vec2(0.0671, 0.00584)))), 0.06 + smoothstep(0.55, 1.7, r)); }
  diffuseColor.a = a; if (a < 0.05) discard; }`)
    .replace('#include <normal_fragment_begin>', 'float faceDirection = gl_FrontFacing ? 1.0 : -1.0; vec3 normal = normalize(vNormal); vec3 nonPerturbedNormal = normal;')
    .replace('#include <lights_fragment_begin>', `#include <lights_fragment_begin>
#if NUM_DIR_LIGHTS > 0
{ float thru = pow(saturate(dot(geometryViewDir, -directLight.direction)), 3.0) * 0.70 + 0.24 * saturate(0.45 - 0.55 * dot(geometryNormal, directLight.direction));
  reflectedLight.directDiffuse += directLight.color * thru * diffuseColor.rgb * vec3(1.30, 1.25, 0.45) * RECIPROCAL_PI; }
#endif`);
}
function woodShader(s) {
  s.uniforms.uSway = swayU; s.uniforms.uSee = seeU; s.vertexShader = SWAY + s.vertexShader.replace('#include <begin_vertex>', SWAYS);
  // (a trunk just before the figure is seen through, as a wall there is)
  s.fragmentShader = 'uniform vec4 uSee;\n' + s.fragmentShader.replace('#include <map_fragment>', `if (uSee.w > 0.5) { vec3 p = -vViewPosition; float k = dot(p, uSee.xyz) / dot(uSee.xyz, uSee.xyz), r = length(p - clamp(k, 0.0, 1.0) * uSee.xyz);
    if (k < 0.9 && fract(52.98 * fract(dot(gl_FragCoord.xy, vec2(0.0671, 0.00584)))) > 0.10 + smoothstep(0.45, 1.1, r)) discard; }
  #include <map_fragment>`);
}
const leafStuff = new THREE.MeshStandardMaterial({vertexColors: true, roughness: 0.80, side: THREE.DoubleSide, envMapIntensity: 0.45, alphaTest: 0.45, alphaToCoverage: true,
  blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.ZeroFactor, blendSrcAlpha: THREE.ZeroFactor, blendDstAlpha: THREE.OneFactor});
const woodStuff = new THREE.MeshStandardMaterial({vertexColors: true, roughness: 0.95, envMapIntensity: 0.6, normalScale: new THREE.Vector2(1.3, 1.3)});
leafStuff.onBeforeCompile = leafShader; woodStuff.onBeforeCompile = woodShader;
async function askTrees() {
  if (treesAsked) return; treesAsked = true;
  try {
    const at = f => new URL('app/static/trees/' + f, document.baseURI).href, bm = /Chrome\//.test(navigator.userAgent) && typeof createImageBitmap === 'function' ? new THREE.ImageBitmapLoader().setOptions({imageOrientation: 'flipY', premultiplyAlpha: 'none', colorSpaceConversion: 'none'}) : null;
    const pic = (f, srgb) => new Promise((yes, no) => (bm || new THREE.TextureLoader()).load(at(f), x => { const t = bm ? new THREE.Texture(x) : x; if (bm) t.flipY = false; if (srgb) t.colorSpace = THREE.SRGBColorSpace; t.wrapT = f === 'leaves.webp' ? THREE.ClampToEdgeWrapping : THREE.RepeatWrapping; t.anisotropy = phone ? 2 : 6; t.needsUpdate = true; yes(t); }, undefined, no));
    const [list, leaf, bark, relief] = await Promise.all([readShapes(at(phone ? 'trees.bin' : 'trees_hd.bin')), pic('leaves.webp', true), pic('bark.webp', true), LITE ? null : pic('bark_n.webp', false)]);
    leafStuff.map = leaf; woodStuff.map = bark; woodStuff.normalMap = relief;
    for (const x of [leaf, bark, relief]) if (x) { R.initTexture(x); await new Promise(r => setTimeout(r, 0)); }
    for (const {name, g} of list) treeShape.set(name, g);
    groveKey = ''; invalidate(500);
  } catch (e) { console.warn('trees', e); treesAsked = 'none'; GROVE.forEach(drawnTree); R.shadowMap.needsUpdate = true; invalidate(600); }
}
const _sv = new THREE.Vector3(), _sm = new THREE.Matrix4();
function groveSync(now) {
  // what is shown and which stand near: looked at in every drawn picture, laid out again only when it changes
  const idle = now - swayT.at > 250; swayT.v = idle ? 0 : Math.min(1, swayT.v + 0.02); if (now > dirty - 350) swayT.v *= 0.86; if (!idle) swayU.value += Math.min(0.06, (now - swayT.at) / 1000) * swayT.v; swayT.at = now;
  if (!treeShape.size) return;
  if (walkSt && walkSt.on) { _sv.set(MX * (walkSt.p[0] - cx), walkSt.l * LEVEL + 1.1 + (walkSt.y || 0), walkSt.p[1] - cz).applyMatrix4(_sm.copy(cam.matrixWorld).invert()); seeU.value.set(_sv.x, _sv.y, _sv.z, 1); } else seeU.value.w = 0;
  const X = MX * cam.position.x, Y = cam.position.y, Z = cam.position.z; let key = view;
  for (const e of GROVE) {
    let p = e.t; while (p && p !== root && p.visible) p = p.parent; e.on = p === root;
    if (e.on) { if (!e.m) { e.t.updateWorldMatrix(true, true); e.m = new THREE.Matrix4().multiplyMatrices(root.matrixWorld.clone().invert(), e.o.matrixWorld); }
      const m = e.m.elements, d = Math.hypot(m[12] - X, m[13] + 2 - Y, m[14] - Z); e.near = d < TREE_FAR * (e.low ? 0.4 : 1) * (e.near ? 1.08 : 1); }
    key += e.on ? e.near ? 'n' : 'f' : '-';
  }
  if (key === groveKey) return; groveKey = key;
  const by = new Map();
  for (const e of GROVE) if (e.on) { const k = e.kind + (e.near ? ':near' : ':far'); if (!by.has(k)) by.set(k, []); by.get(k).push(e.m.elements); }
  for (const [k, d] of treeDraw) if (!by.has(k)) d.forEach(m => { m.visible = false; });
  for (const [k, at] of by) {
    let d = treeDraw.get(k); const [kind, far] = k.split(':');
    if (!d || d[0].instanceMatrix.count < at.length) {
      if (d) d.forEach(m => { groveG.remove(m); m.dispose(); });
      d = (LEAFY.has(kind) ? ['leaf'] : ['wood', 'leaf']).map(p => { const m = new THREE.InstancedMesh(treeShape.get(kind + ':' + p + ':' + far), p === 'wood' ? woodStuff : leafStuff, at.length + 2);
        m.frustumCulled = false; m.matrixAutoUpdate = false; m.castShadow = m.receiveShadow = true; m.userData.noAO = true; m.userData.wait = true; groveG.add(m); m.updateMatrixWorld(true);
        const go = () => { m.userData.wait = false; m.visible = m.count > 0; R.shadowMap.needsUpdate = true; invalidate(300); }; compile([m]).then(go, go); return m; });
      treeDraw.set(k, d);
    }
    for (const m of d) { m.count = at.length; at.forEach((e, i) => m.instanceMatrix.array.set(e, i * 16)); m.instanceMatrix.needsUpdate = true; m.visible = !m.userData.wait; }
  }
  R.shadowMap.needsUpdate = true;
}
function bushes(x0, z0, w, d, g, n) {
  const trough = box(w, 0.3, d, M.white, x0 + w / 2, 0.15, z0 + d / 2, g); box(w - 0.1, 0.02, d - 0.1, M.soil, x0 + w / 2, 0.31, z0 + d / 2, g);
  const r = rnd(71 + Math.round(x0 * 10 + z0));
  for (let i = 0; i < n; i++) { const b = clump(0.22 + r() * 0.2, 300 + i + Math.round(x0 * 10 + z0));
    b.position.set(x0 + 0.2 + r() * (w - 0.4), 0.5 + r() * 0.2, z0 + 0.2 + r() * (d - 0.4)); g.add(b); if (OUTBEDS.has(placeOf(g))) bed(b); }
  return trough;
}
function buildEntrance(r, g) {
  // Local x 0..11 is plan x 9..20, z 0..9.1 plan z -6..3.1: the street at
  // the front, the boundary wall at z 1.6 with the gate in line with the
  // Reception's doors (x 6.6..8.7), the passage, then the courtyard.
  const flat = (w, d, mat, x, z, y, rep) => { const m = mat.clone(); m.map = m.map.clone(); m.map.needsUpdate = true; m.map.repeat.set(rep ? w / rep : 1, rep ? d / rep : 1);
    const p = plane(w, d, m, x + w / 2, y || 0, z + d / 2, 0, g); p.rotation.x = -Math.PI / 2; p.castShadow = false; return p; };
  // the street (Entry Area, ch1): asphalt, a kerb, a car, a motorbike, the guard booth, plastic chairs, a striped umbrella
  flat(r.w, 1.6, M.asphalt, 0, 0, -0.01, 2.5);
  box(r.w, 0.12, 0.2, M.wall, r.w / 2, 0.06, 1.5, g);
  const car = new THREE.Group(); g.add(car);
  box(3.9, 0.55, 1.7, M.car, 1.95, 0.5, 0.75, car, 0.15); box(2.3, 0.45, 1.55, M.car, 1.8, 1.0, 0.75, car, 0.12);
  box(2.2, 0.4, 1.58, M.glass, 1.8, 1.0, 0.75, car); for (const [wx, wz] of [[0.8, 0], [3.1, 0], [0.8, 1.5], [3.1, 1.5]]) cyl(0.3, 0.3, 0.2, M.black, wx, 0.3, wz, car).rotation.x = Math.PI / 2;
  const bike = new THREE.Group(); g.add(bike); bike.position.set(4.2, 0, 1.0); bike.rotation.y = 0.3;
  for (const bx of [-0.6, 0.6]) cyl(0.3, 0.3, 0.08, M.black, bx, 0.3, 0, bike).rotation.x = Math.PI / 2;
  box(1.1, 0.35, 0.3, new THREE.MeshStandardMaterial({color: 0x4a4436, roughness: 0.8}), 0, 0.7, 0, bike, 0.05);
  const booth = new THREE.Group(); g.add(booth);
  box(0.75, 1.15, 0.6, M.black, 5.6, 0.575, 1.05, booth, 0.03); box(0.8, 0.04, 0.65, M.dark, 5.6, 1.17, 1.05, booth);
  asset(booth, r, 'GB-01'); halo(5.6, 1.4, 1.05, 0xfff6e0, 0.55, g);
  // 1 Dec: a seat for people() -- the back is on -z, as an armchair's; without
  // it a sitter faced the yard, the third through its backrest
  for (let i = 0; i < 3; i++) { const c = new THREE.Group(); c.position.set(4.9 + i * 0.9, 0, 0.5 + (i % 2) * 0.35); c.rotation.y = i; g.add(c);
    c.userData.seatRy = i + Math.PI;
    box(0.45, 0.04, 0.45, M.plastic, 0, 0.44, 0, c); box(0.45, 0.45, 0.04, M.plastic, 0, 0.68, -0.21, c);
    for (const [lx, lz] of [[-0.2, -0.2], [0.2, -0.2], [-0.2, 0.2], [0.2, 0.2]]) cyl(0.02, 0.02, 0.44, M.plastic, lx, 0.22, lz, c); }
  const um = new THREE.Group(); g.add(um); um.position.set(10.1, 0, 0.8);
  cyl(0.02, 0.02, 2.2, M.chrome, 0, 1.1, 0, um);
  const canopy = new THREE.Mesh(new THREE.ConeGeometry(1.1, 0.45, 12, 1, true), new THREE.MeshStandardMaterial({color: 0x2f5fa8, side: THREE.DoubleSide, roughness: 0.8}));
  canopy.position.y = 2.25; canopy.castShadow = true; um.add(canopy);
  // the boundary wall with its gate; trees over it
  // 15 Dec, his phone photos (1-6, 0, 145-148): the walls at the gate are white paint, not grey
  // plaster; the turnstile stands in a white box -- a flat white roof over the passage on the
  // lockers' wall and a tall white wall on the planters' side -- with a glass door to the street
  const ww = M.wall.clone();
  ww.map = null; ww.color.setHex(0xf1f0ec); if (ww.normalMap) ww.normalScale = new THREE.Vector2(0.35, 0.35);   // (the plaster's relief, not its stains)
  box(6.6, 2.6, 0.22, ww, 3.3, 1.3, 1.7, g); box(r.w - 8.7, 2.6, 0.22, ww, 8.7 + (r.w - 8.7) / 2, 1.3, 1.7, g);
  box(0.3, 2.9, 0.3, ww, 6.5, 1.45, 1.7, g); box(0.3, 2.9, 0.3, ww, 8.8, 1.45, 1.7, g);
  box(2.66, 0.2, 1.8, ww, 7.65, 2.62, 2.5, g);                                 // the gate box's roof
  box(0.14, 3.0, 1.9, ww, 6.43, 1.5, 2.65, g);                                 // its tall side wall by the planters
  { const gd = new THREE.Group(); gd.position.set(6.62, 0, 1.62); gd.rotation.y = 1.45; g.add(gd);   // the street door, standing open by the tall wall
    box(1.0, 2.25, 0.02, M.glass, 0.5, 1.13, 0, gd).castShadow = false;
    for (const [w, h, x, y] of [[1.0, 0.05, 0.5, 2.24], [1.0, 0.05, 0.5, 0.03], [0.05, 2.25, 0.02, 1.13], [0.05, 2.25, 0.98, 1.13]]) box(w, h, 0.04, M.steel, x, y, 0, gd);
    for (const s of [-1, 1]) box(0.03, 1.2, 0.03, M.steel, 0.88, 1.1, s * 0.06, gd); }
  tree(2.6, 2.4, 2.8, g, true); tree(10.3, 2.4, 2.6, g, false);
  const gl = new THREE.Group(); g.add(gl);
  for (const lx of [6.5, 8.8]) { box(0.18, 0.12, 0.18, M.white, lx, 3.0, 1.7, gl); halo(lx, 3.0, 1.85, 0xfff2d0, 0.6, g); }
  // the gate (Entry H, ch5): the tripod turnstile between steel rails
  // (15 Dec, his photos 1-5: a brushed steel body, its top a dark sloped reader with a small light)
  const ts = new THREE.Group(); g.add(ts);
  box(0.32, 1.0, 0.36, M.steel, 7.65, 0.5, 2.4, ts, 0.03);
  { const top = box(0.3, 0.05, 0.3, M.black, 7.65, 1.02, 2.4, ts); top.rotation.x = 0.2; }
  box(0.08, 0.03, 0.05, new THREE.MeshStandardMaterial({color: 0x111111, emissive: 0x22c55e, emissiveIntensity: 0.8}), 7.65, 1.06, 2.3, ts);
  for (let i = 0; i < 3; i++) { const arm = cyl(0.025, 0.025, 0.55, M.steel, 7.65, 0.92, 2.4, ts); arm.rotation.z = Math.PI / 2; arm.rotation.y = i * Math.PI * 2 / 3; arm.position.x = 7.65 - Math.cos(i * Math.PI * 2 / 3) * 0.28; arm.position.z = 2.4 + Math.sin(i * Math.PI * 2 / 3) * 0.28; }
  asset(ts, r, 'TS-01'); halo(7.65, 1.15, 2.4, 0xfff6e0, 0.6, g);
  for (const rx of [6.85, 8.45]) { const rail = cyl(0.03, 0.03, 1.5, M.steel, rx, 1.0, 2.55, g); rail.rotation.x = Math.PI / 2;
    cyl(0.03, 0.03, 1.0, M.steel, rx, 0.5, 1.85, g); cyl(0.03, 0.03, 1.0, M.steel, rx, 0.5, 3.25, g); }
  // the passage (Attendance Machine H, ch17): pavers, the white lockers on
  // the right with the attendance machine, planters on the left
  // (15 Dec, his photos 1-5: the pavers are charcoal grey, not red-brown)
  { const pv = flat(2.1, 2.8, M.pavers, 6.6, 1.8, 0, 0.8); pv.material.color.setRGB(0.32, 0.31, 0.31); }
  const lockers = new THREE.Group(); g.add(lockers);
  box(0.5, 2.3, 2.7, M.locker, 8.95, 1.15, 3.15, lockers, 0.02);
  for (let i = 0; i < 6; i++) box(0.01, 2.2, 0.01, M.dark, 8.695, 1.15, 1.9 + i * 0.5, lockers);
  box(0.01, 0.01, 2.6, M.dark, 8.695, 1.2, 3.15, lockers);
  const at = new THREE.Group(); g.add(at);
  box(0.06, 0.32, 0.2, M.black, 8.67, 1.45, 2.3, at);
  plane(0.14, 0.18, new THREE.MeshBasicMaterial({color: 0x3b82f6}), 8.635, 1.48, 2.3, -Math.PI / 2, at);
  asset(at, r, 'AT-01'); halo(8.45, 1.45, 2.3, 0xfff6e0, 0.5, g);
  bushes(4.9, 1.9, 1.6, 2.6, g, 9);
  // the courtyard (140-H After Entrance, ch14): the diamond stone path to
  // the Reception's glass, the lawn on its right, planters and stone on its left
  // 15 Dec, his photos 0 and 145-148: past the gate the way is big dark riven slate slabs, laid square
  const slate = new THREE.MeshStandardMaterial({roughness: 0.85, map: tex(256, 256, (c, w, h) => { c.fillStyle = '#585a5c'; c.fillRect(0, 0, w, h); const q = rnd(1215);
    for (let y = 0; y < 2; y++) for (let x = 0; x < 2; x++) { const v = 58 + q() * 26; c.fillStyle = 'rgb(' + v + ',' + (v + 2) + ',' + (v + 6) + ')'; c.fillRect(x * 128 + 3, y * 128 + 3, 122, 122);
      c.strokeStyle = 'rgba(200,204,208,.22)'; c.lineWidth = 1.5; for (let k = 0; k < 5; k++) { c.beginPath(); const y0 = y * 128 + 8 + q() * 112; c.moveTo(x * 128 + 4, y0); c.bezierCurveTo(x * 128 + 40, y0 + (q() - 0.5) * 40, x * 128 + 90, y0 + (q() - 0.5) * 40, x * 128 + 124, y0 + (q() - 0.5) * 30); c.stroke(); } } }, [1, 1])});
  flat(2.1, 4.5, slate, 6.6, 4.6, 0, 1.2);
  flat(2.1, r.d - 4.6 - 0.02, M.lawn, 8.9, 4.6, 0, 2);
  flat(6.4, r.d - 4.6 - 1.15, slate, 0.2, 4.6, -0.005, 1.2);
  bushes(4.6, 4.8, 1.8, 0.9, g, 6); bushes(0.4, 4.8, 2.2, 0.8, g, 7); bushes(10.0, 4.7, 0.9, 1.1, g, 4);
  tree(1.2, 6.3, 2.6, g, true);
  const bl = new THREE.Group(); g.add(bl);
  for (let i = 0; i < 6; i++) { const bz = 5.0 + (i >> 1) * 1.4, bx = i % 2 ? 8.8 : 6.5;
    cyl(0.06, 0.06, 0.6, M.dark, bx, 0.3, bz, bl); cyl(0.07, 0.07, 0.06, M.shelfLight, bx, 0.6, bz, bl); halo(bx, 0.62, bz, 0xfff2d0, 0.4, g); }
  asset(bl, r, 'LT-01'); asset(gl, r, 'LT-02');
  // a pot by the Reception's door
  cyl(0.28, 0.22, 0.6, M.white, 9.3, 0.3, 8.6, g); const pb = clump(0.45, 931); pb.position.set(9.3, 0.95, 8.6); g.add(pb); bed(pb, 'fern0');
  // 1 Dec: the 7th stands under the umbrella (no seat there: a sitter hung in the air)
  people(r, g, [[5.0, 0.6, true], [5.9, 0.95, true], [6.8, 0.6, true], [7.7, 6.2, false], [7.4, 3.6, false], [3.4, 0.4, false], [9.6, 1.2, false], [2.4, 6.0, false], [6.0, 7.5, false]]);
}

function cushionTex() {
  return tex(128, 128, (g, w) => { g.fillStyle = '#1e2a4a'; g.fillRect(0, 0, w, w); g.strokeStyle = '#e9ecf2'; g.lineWidth = 5;
    for (let y = 0; y < w; y += 32) for (let x = 0; x < w; x += 32) { g.beginPath(); g.moveTo(x + 16, y + 3); g.lineTo(x + 29, y + 16); g.lineTo(x + 16, y + 29); g.lineTo(x + 3, y + 16); g.closePath(); g.stroke(); } });
}
function armchair(x, z, ry, g) {
  const c = new THREE.Group(); c.position.set(x, 0, z); c.rotation.y = ry; g.add(c);
  c.userData.seatRy = ry + Math.PI;                 // its back is on -z
  // (23 Dec, his lobby video: petrol blue cloth, a raked back, slim arms sloping down to the front, dark
  // splayed legs, a black and white patterned cushion standing on its point; the seat 0.44 m up)
  const blue = RS.velvet, wood = M.dark;
  box(0.6, 0.15, 0.62, blue, 0, 0.365, 0.03, c, 0.06); box(0.66, 0.1, 0.64, blue, 0, 0.26, 0.0, c, 0.03);
  const bk = box(0.66, 0.5, 0.13, blue, 0, 0.64, -0.31, c, 0.05); bk.rotation.x = -0.2;
  for (const s of [-1, 1]) { const a = box(0.09, 0.34, 0.66, blue, s * 0.345, 0.42, 0.0, c, 0.035); a.rotation.x = 0.1; a.rotation.z = -s * 0.06;
    for (const f of [-1, 1]) { const l = cyl(0.022, 0.015, 0.24, wood, s * 0.27, 0.11, f * 0.25, c, 8); l.rotation.x = -f * 0.22; l.rotation.z = s * 0.18; } }
  const k = box(0.33, 0.33, 0.1, new THREE.MeshStandardMaterial({map: cushionTex(), roughness: 0.9}), 0.02, 0.62, -0.13, c, 0.045); k.rotation.set(-0.35, 0, 0.72);
  return c;
}
function buildLobbyArea(r, g) {
  // xvr3 ch4: glossy white floor and walls, two blue armchairs with their
  // patterned cushions beside the glass-topped planter table, the double
  // hexagon pendant, the intercom, and the wide opening onto the inner
  // courtyard (trees, timber benches) at the back
  wall(r.d, r.w, 0, -Math.PI / 2, M.wall, g);
  box(1.3, H, 0.12, M.wall, 0.65, H / 2, r.d, g); box(0.9, H, 0.12, M.wall, r.w - 0.45, H / 2, r.d, g);
  box(0.4, H, 0.4, M.wall, 1.4, H / 2, r.d - 0.2, g);                      // the column in the opening
  const cy = new THREE.Group(); g.add(cy);                                  // the inner courtyard beyond
  const lawn = M.lawn.clone(); lawn.map = lawn.map.clone(); lawn.map.repeat.set(2, 1); lawn.map.needsUpdate = true;
  const gp = plane(r.w, 2.6, lawn, r.w / 2, 0, r.d + 1.3, 0, cy); gp.rotation.x = -Math.PI / 2;
  tree(1.0, r.d + 1.4, 3.0, cy, false); tree(3.4, r.d + 1.9, 2.8, cy, false);
  for (const bx of [1.9, 3.6]) box(1.3, 0.42, 0.4, M.oak, bx, 0.21, r.d + 0.9, cy, 0.03);
  armchair(0.75, 1.0, Math.PI / 2 + 0.25, g); armchair(0.75, 2.0, Math.PI / 2 - 0.05, g);
  mossTable(1.95, 1.75, Math.PI / 2, g);
  const pend = hexPendant(2.6, 2.6, g); asset(pend, r, 'LT-01'); halo(2.6, 2.3, 2.6, 0xfff6e0, 1.0, g);
  const ic = box(0.03, 0.22, 0.15, M.black, r.w - 0.08, 1.4, 2.4, g); asset(ic, r, 'IC-01'); halo(r.w - 0.25, 1.4, 2.4, 0xfff6e0, 0.4, g);
  downlights(r, g, 6, 3, 'LT-02');
  people(r, g, [[0.75, 1.0, true], [0.75, 2.0, true], [3.0, 3.6, false], [3.8, 1.2, false]]);
}
function buildLobby(r, g) {
  // dvr2 ch12: dark grey floor tiles, white walls, a wooden door standing
  // open onto a dark room at the back, a glass side, and through the
  // opening on the left the white-tiled hall with a planter on a stand
  const dark = tex(256, 256, (c, w, h) => { c.fillStyle = '#2f3236'; c.fillRect(0, 0, w, h); c.strokeStyle = '#4a4e53'; c.lineWidth = 3;
    for (let k = 0; k <= w; k += 128) { c.beginPath(); c.moveTo(k, 0); c.lineTo(k, h); c.stroke(); c.beginPath(); c.moveTo(0, k); c.lineTo(w, k); c.stroke(); } }, [r.w / 1.2, r.d / 1.2]);
  const fl = plane(r.w, r.d, new THREE.MeshStandardMaterial({map: dark, roughness: 0.3, metalness: 0.05}), r.w / 2, 0.003, r.d / 2, 0, g);
  fl.rotation.x = -Math.PI / 2;
  wall(r.w, 0, r.d, 0, M.wall, g);
  box(0.12, H, 1.6, M.wall, 0, H / 2, r.d - 0.8, g); box(0.12, H, 1.4, M.wall, 0, H / 2, 0.7, g);
  const door = box(0.9, 2.1, 0.05, M.oak, 2.2, 1.05, r.d - 0.45, g); door.rotation.y = 1.2;
  plane(1.0, 2.1, new THREE.MeshBasicMaterial({color: 0x151719}), 2.6, 1.05, r.d - 0.07, Math.PI, g);
  glassWall(r.d, r.w, 0, -Math.PI / 2, g);
  const st = new THREE.Group(); g.add(st); st.position.set(-1.2, 0, 2.3);        // the planter, seen through the opening
  for (const [lx, lz] of [[-0.4, -0.2], [0.4, -0.2], [-0.4, 0.2], [0.4, 0.2]]) cyl(0.02, 0.02, 0.75, M.chrome, lx, 0.375, lz, st);
  box(1.0, 0.22, 0.5, new THREE.MeshStandardMaterial({color: 0xb5673a, roughness: 0.8}), 0, 0.85, 0, st);
  box(0.92, 0.12, 0.42, M.leaf, 0, 1.0, 0, st);
  downlights(r, g, 4, 2, 'LT-01');
  people(r, g, [[1.6, 2.0, false], [2.6, 1.0, false]]);
}

// 10 Dec, Shamroze's basement photos 71-80: the fire exit -- a grey steel
// door with a push bar under a green EXIT sign, and behind it a narrow
// straight stair up to the outside. Where it stands is a guess
// (fire_drill.yaml, `source: andaza`). [x0, z0, w, d] in the room: the foot
// at z0 + d (the door in the side toward x0), rising toward z0. Its walls
// are plain walls (no doorWall), so the place's own door stays its own.
function fireExit([x0, z0, w, d], g, r) {
  const wm = RS.cement, DW = 0.95, dz = d - 0.3 - DW, n = 15, rise = H / n, go = 0.3, foot = z0 + d - 1.3;
  // 14 Dec (Shamroze: "basement bahut ajeeb ... stairs"): the stair down from the vending machine
  // (BSTAIR) comes in through this passage's far side at its foot -- that side stops short of it
  const xf = r ? r.x + x0 + w : null, keep = r && r.level === -1 && xf > BSTAIR[0] && xf < BSTAIR[0] + BSTAIR[2] && BSTAIR[1] < r.z + z0 + d ? Math.max(0, BSTAIR[1] - (r.z + z0)) : d;
  wall(keep, x0 + w, z0, -Math.PI / 2, wm, g);                     // the far side
  wall(dz, x0, z0, -Math.PI / 2, wm, g); wall(d - dz - DW, x0, z0 + dz + DW, -Math.PI / 2, wm, g);
  box(0.12, H - 2.15, DW, wm, x0, (H + 2.15) / 2, z0 + dz + DW / 2, g);   // over the door
  wall(w, x0, z0, 0, wm, g);                                       // the top end
  for (let i = 1; i <= n; i++) box(w - 0.14, i * rise, go, wm, x0 + w / 2, i * rise / 2, foot - (i - 0.5) * go, g);
  const rail = box(0.04, 0.04, Math.hypot(n * go, H) * 0.7, M.chrome, x0 + w - 0.2, H * 0.35 + 0.9, foot - n * go * 0.35, g);
  rail.rotation.x = Math.atan2(rise, go);
  const steel = new THREE.MeshStandardMaterial({color: 0x8d9296, roughness: 0.45, metalness: 0.4});
  const leaf = new THREE.Group(); leaf.position.set(x0, 0, z0 + dz + DW); leaf.rotation.y = 1.15; g.add(leaf);   // standing open
  box(0.05, 2.1, DW - 0.04, steel, 0, 1.05, -DW / 2, leaf);
  box(0.07, 0.05, DW * 0.75, M.chrome, -0.06, 1.0, -DW / 2, leaf);                 // the push bar
  for (const p of [z0 + dz, z0 + dz + DW]) box(0.14, 2.15, 0.06, steel, x0, 1.075, p, g);
  // the red fire-alarm call point beside the door (his basement video, 14 Dec)
  box(0.05, 0.12, 0.12, new THREE.MeshStandardMaterial({color: 0xd42020, roughness: 0.4}), x0 - 0.06, 1.45, z0 + dz - 0.3, g);
  const sign = tex(192, 64, (c, cw, ch) => { c.fillStyle = '#12a150'; c.fillRect(0, 0, cw, ch);
    c.fillStyle = '#fff'; c.font = 'bold 40px Arial'; c.textAlign = 'center'; c.textBaseline = 'middle'; c.fillText('EXIT', cw / 2, ch / 2 + 2); }, [-1, 1]);
  box(0.06, 0.18, 0.5, new THREE.MeshBasicMaterial({color: 0x12a150}), x0 - 0.05, 2.4, z0 + dz + DW / 2, g);
  plane(0.48, 0.16, new THREE.MeshBasicMaterial({map: sign}), x0 - 0.085, 2.4, z0 + dz + DW / 2, -Math.PI / 2, g);
}

function buildOpenOffice(r, g) {
  // An open office as Marketing's cameras show it (dvr2 ch3, ch13), drawn
  // from its size so the other open offices can share it: rows of white
  // bench desks (two facing sides each), a black high-back chair and two
  // screens a seat, grey roller blinds over the windows on the left, the
  // frosted glass on the right, split ACs high on the walls, a glass board.
  const st0 = r.style || {}, under = !is141 && ((rooms[r.name] || r).level || 0) < 0;
  const wm = st0.walls === 'concrete' ? RS.cement : M.wall;
  // 10 Dec (Shamroze: the basement is one L): a side may be 'open' (the next
  // place's floor goes on), a solid 'wall', or glass with a 'door' (st0.door)
  const SD = st0.sides || {};
  if (SD.back === 'door') glassWall(r.w, 0, r.d, 0, g, ...(st0.door || [1.0, 1.9]));   // (15 Dec: the basement's rooms, glass to the corridor)
  else if (SD.back !== 'open') wall(r.w, 0, r.d, 0, wm, g);
  else if (st0.brick) wall(4.8, r.w - 4.8, r.d, 0, wm, g);      // the brick wall stands on its own
  if (SD.left !== 'open') wall(r.d, 0, r.d, Math.PI / 2, wm, g);
  if (st0.brick) {
    // 5 Dec, the basement video: the orange brick wall carries the floating
    // stair -- white slabs cantilevered from the brick, rising to the left,
    // a thin white rail on the open side
    plane(4.6, H, is141 ? M.brick : RS.brick, r.w - 2.5, H / 2, r.d - 0.075, Math.PI, g);
    const slab = new THREE.MeshStandardMaterial({color: 0xe4e2dc, roughness: 0.6}), n = 12, run_ = 0.27, rise = 0.2;
    for (let i = 0; i < n; i++) { const sx = r.w - 0.6 - i * run_; box(run_ + 0.02, 0.06, 0.9, slab, sx, rise * (i + 1), r.d - 0.53, g); }
    for (let i = 0; i < n; i += 2) cyl(0.012, 0.012, 0.9, M.white, r.w - 0.6 - i * run_, rise * (i + 1) + 0.45, r.d - 1.0, g, 6);
    const hr = box(n * run_ * 1.25, 0.03, 0.03, M.white, r.w - 0.6 - (n - 1) * run_ / 2, rise * (n / 2 + 0.5) + 0.9, r.d - 1.0, g);
    hr.rotation.z = -Math.atan2(rise, run_);
  }
  if (st0.pendants) { const pg = new THREE.Group(); g.add(pg);       // the basement's black bar pendants
    for (let i = 0; i < 4; i++) for (const zz of [r.d * 0.33, r.d * 0.66]) { const px = 1.6 + i * (r.w - 3.2) / 3;
      box(1.8, 0.05, 0.07, M.black, px, 2.45, zz, pg); box(1.7, 0.01, 0.04, M.shelfLight, px, 2.42, zz, pg); } }
  if (st0.brick) for (const [px, pz, col] of [[r.w - 3.3, r.d - 0.55, 0xb8343c], [r.w - 2.5, r.d - 0.6, 0xe0702a]]) {    // the bean bags under the stair, red and orange (ch24)
    beanBag(px, pz, col, g, 0.92); }
  if (st0.brick) {
    // 15 Dec (Shamroze: "camera se dekh ke real touch"; ch24): at the brick wall's end the water
    // dispenser (white, its blue bottle on top), a white cabinet with the printer beside it, and two
    // thin timber shelves on the brick
    const wh = new THREE.MeshStandardMaterial({color: 0xeceae6, roughness: 0.5}), dk = new THREE.MeshStandardMaterial({color: 0x2b2d30, roughness: 0.5});
    const wx = r.w - 5.15, wz = r.d - 0.32;
    box(0.32, 0.95, 0.32, wh, wx, 0.475, wz, g); box(0.2, 0.18, 0.02, dk, wx, 0.82, wz - 0.17, g);
    const bot = cyl(0.13, 0.13, 0.42, new THREE.MeshStandardMaterial({color: 0x5aa7e6, roughness: 0.15, metalness: 0.0, transparent: true, opacity: 0.8}), wx, 1.16, wz, g, 16); bot.castShadow = false;
    box(0.55, 0.85, 0.9, wh, r.w - 5.1, 0.425, r.d - 1.1, g); box(0.45, 0.22, 0.4, new THREE.MeshStandardMaterial({color: 0xd9d9d6, roughness: 0.45}), r.w - 5.1, 0.96, r.d - 1.1, g);
    const shelf = new THREE.MeshStandardMaterial({color: 0x9a6b42, roughness: 0.7});
    for (const y of [1.45, 1.95]) box(1.1, 0.04, 0.18, shelf, r.w - 4.25, y, r.d - 0.17, g);
  }
  const own = (!r.style || r.style.layout === 'rows') && r.name === 'Marketing';      // Marketing's own windows, door and poster
  // 5 Dec, the realism pass, from ch3 and ch13 (13:45): its windows are in the
  // long back wall, not the end -- three, floor to 2.3 m, daylight behind a
  // cream roller blind two-thirds down; at the near end (x = 0) the glass door
  // to the outside, the glass board and the WINNERS poster; the ACs high on
  // the back wall between the windows
  const blind = is141 ? new THREE.MeshStandardMaterial({color: 0xd8cdb0, roughness: 0.95}) : litBlind(0xe2dac4);
  const day = own ? new THREE.MeshBasicMaterial({map: daylightTex(239)}) : null;
  const winX = [2.3, r.w / 2 + 0.2, r.w - 1.9];
  if (own) {
    for (const wx of winX) {
      plane(1.3, 2.2, day, wx, 1.2, r.d - 0.07, Math.PI, g);
      for (const s of [-1, 1]) box(0.05, 2.25, 0.08, M.frame, wx + s * 0.67, 1.17, r.d - 0.09, g);
      box(1.42, 0.09, 0.14, M.white, wx, 2.33, r.d - 0.12, g);
      box(1.32, 1.45, 0.02, blind, wx, 1.58, r.d - 0.13, g);
      box(1.36, 0.03, 0.03, M.white, wx, 0.86, r.d - 0.13, g);
    }
    plane(1.1, 2.3, day, 0.07, 1.15, 1.05, Math.PI / 2, g);                                // the glass door out
    for (const s of [-1, 1]) box(0.08, 2.35, 0.05, M.frame, 0.09, 1.17, 1.05 + s * 0.57, g);
    box(0.02, 0.36, 0.02, M.chrome, 0.12, 1.05, 1.45, g);
  }
  const auto = st0.layout === 'autoos';            // AutoOS, drawn piece by piece from its cameras (autoOS below)
  const well = st0.layout === 'wellows';           // Wellows, likewise (wellowsDress below)
  const labs = st0.layout === 'labs';              // Room 17, likewise (labsRoom below)
  const frost = new THREE.MeshPhysicalMaterial({color: 0xe8f0f4, roughness: 0.6, transparent: true, opacity: 0.55});
  if (auto) wall(r.d, r.w, 0, -Math.PI / 2, M.wall, g);
  else if (SD.right === 'door') glassWall(r.d, r.w, 0, -Math.PI / 2, g, ...(st0.door || [1.0, 1.9]));
  else if (!well && !own && SD.right !== 'open') is141 ? plane(r.d, H, frost, r.w - 0.05, H / 2, r.d / 2, -Math.PI / 2, g) : filmGlass(r.d, r.w - 0.04, 0, -Math.PI / 2, g);
  if (own) {
    // 9 Dec (Shamroze: Marketing's door could not be walked into): its door
    // was the glass front's middle, 0.3 m from the HR room's back, and the
    // frosted side was a picture the figure walked through. The way in is
    // now that frosted side, near the front, where the Left Lane ends.
    const D0 = 0.35, D1 = 1.45, fg = new THREE.Group(); fg.position.set(r.w - 0.05, 0, 0); fg.rotation.y = -Math.PI / 2; g.add(fg);
    plane(D0, H, frost, D0 / 2, H / 2, 0, 0, fg); plane(r.d - D1, H, frost, (D1 + r.d) / 2, H / 2, 0, 0, fg);
    plane(D1 - D0, H - 2.25, frost, (D0 + D1) / 2, (H + 2.25) / 2, 0, 0, fg);
    for (const p of [D0, D1]) box(0.05, 2.25, 0.06, M.frame, p, 1.125, 0, fg);
    box(D1 - D0, 0.06, 0.07, M.frame, (D0 + D1) / 2, 2.25, 0, fg);
    if (segRec) segRec.push({o: fg, len: r.d, d: [D0, D1], glass: 1});
  }
  if (SD.front === 'wall') wall(r.w, 0, 0, 0, wm, g);
  else if (SD.front !== 'open') glassWall(r.w, 0, 0, 0, g, auto ? r.w - 1.25 : undefined, auto ? r.w - 0.3 : undefined);
  // the glass board and the poster on the back wall
  const glassBoard = new THREE.MeshPhysicalMaterial({color: 0xffffff, roughness: 0.1, transparent: true, opacity: 0.7});
  if (own) glassBoardAt(1.3, 0.9, 0.06, 1.6, r.d - 1.9, Math.PI / 2, g);
  else if (!is141 && !auto && !well && !labs && SD.back !== 'open') st0.layout === 'window' ? glassBoardAt(Math.min(4.6, r.w - 2.4), 1.15, r.w * 0.46, 1.72, r.d - 0.06, Math.PI, g) : glassBoardAt(1.3, 0.9, 2.0, 1.6, r.d - 0.06, Math.PI, g);
  else if (!auto && !well && !labs && SD.back !== 'open') box(1.3, 0.9, 0.02, glassBoard, 2.0, 1.6, r.d - 0.08, g);
  const poster = tex(256, 192, (c, w, h) => { c.fillStyle = '#2a3f9c'; c.fillRect(0, 0, w, h); c.fillStyle = '#ffd34d'; c.font = 'bold 34px Arial';
    c.fillText('WINNERS', 40, 80); c.fillStyle = '#fff'; c.font = 'bold 30px Arial'; c.fillText('Rs 20,000', 40, 130); });
  if (own) plane(0.9, 0.65, new THREE.MeshBasicMaterial({map: poster}), 0.075, 1.25, r.d - 3.3, Math.PI / 2, g);
  const st = r.style || {layout: 'rows', acs: 3};
  // accent glass panels (AutoOS's yellow and green, the green strips of
  // Creative and Wellows) on the front wall's right
  (SD.front === 'open' ? [] : st.accent || []).forEach((c, i) => {
    if (!is141) { const cc = new THREE.Color(c); return void box(cc.g > cc.r ? 0.6 : 0.95, H, 0.07, cc.g > cc.r ? RS.felt : RS.slat, r.w - 0.6 - i * 1.0, H / 2, 0.065, g); }      // (the dark green strip, or the oak planks, by the door)
    const m = new THREE.MeshPhysicalMaterial({color: new THREE.Color(c), roughness: 0.3, transparent: true, opacity: 0.75});
    plane(0.9, H, m, r.w - 0.6 - i * 1.0, H / 2, 0.06, 0, g); });
  // split ACs high on the walls: the back wall first, then over the blinds
  const acSpots = own ? [[0.95, r.d - 0.15, 0], [(winX[0] + winX[1]) / 2, r.d - 0.15, 0], [(winX[1] + winX[2]) / 2, r.d - 0.15, 0]]
    : [[r.w * 0.35, r.d - 0.15, 0], [r.w * 0.72, r.d - 0.15, 0], [0.15, r.d * 0.25, Math.PI / 2]];
  // (no back wall: cassettes in the ceiling, the basement meeting room's kind)
  const cass = SD.back === 'open', nAC = Math.min(st.acs || 1, 3);
  for (let i = 0; !auto && !well && !labs && i < nAC; i++) { const k = 'AC-0' + (i + 1);
    if (cass) { const x = r.w * (i + 0.5) / nAC, z = r.d / 2, u = box(0.84, 0.2, 0.84, M.white, x, H - 0.1, z, g, 0.02);
      box(0.6, 0.01, 0.6, M.frame, x, H - 0.205, z, g); asset(u, r, k); acHalo(r, k, x, H - 0.3, z, g); continue; }
    const [x, z, ry] = acSpots[i];
    const u = box(1.0, 0.3, 0.22, M.white, x, 2.6, z, g, 0.04); u.rotation.y = ry; asset(u, r, k);
    acHalo(r, k, x + (ry ? 0.3 : 0), 2.6, z - (ry ? 0 : 0.3), g); }
  const screens = new THREE.Group(); g.add(screens);
  const seats = [], seatMons = [];        // seatMons[i]: seat i's monitors, [mesh, axis, sign]
  // a straight run of desks along x (axis 'x') or z: the chairs on side s
  function run(x0, z0, len, axis, s) {
    const n = Math.max(1, Math.floor(len / 1.2));
    const along = axis === 'x';
    box(along ? len : 0.72, 0.04, along ? 0.72 : len, M.white, along ? x0 + len / 2 : x0, 0.75, along ? z0 : z0 + len / 2, g);
    if (is141) box(along ? len : 0.03, 0.72, along ? 0.03 : len, M.white, along ? x0 + len / 2 : x0 - s * 0.34, 0.37, along ? z0 - s * 0.34 : z0 + len / 2, g);
    else deskLegs(along, [along ? x0 + len / 2 : x0, along ? z0 : z0 + len / 2], len, 0.72, s, g);
    for (let i = 0; i < n; i++) {
      const t = (i + 0.5) * len / n, x = along ? x0 + t : x0, z = along ? z0 : z0 + t;
      const sx = along ? 0 : -s * 0.12, sz = along ? -s * 0.12 : 0;
      const ms = [];
      { const m = box(along ? 0.55 : 0.018, 0.325, along ? 0.018 : 0.55, M.black, x + sx, 1.0, z + sz, screens); m.userData.wide = true; ms.push([m, along ? 'z' : 'x', s]); }     // (23 Dec, the cameras: one 24-inch screen a seat, not a pair)
      screenFoot(x + sx, z + sz, along ? 'z' : 'x', s, screens); deskThings(x + sx, z + sz, along ? 'z' : 'x', s, g);
      seatMons.push(ms);
      const cx_ = along ? x : x0 + s * 0.65, cz_ = along ? z0 + s * 0.65 : z;
      const ch = officeChair(cx_, cz_, along ? (s > 0 ? 0 : Math.PI) : (s > 0 ? Math.PI / 2 : -Math.PI / 2), g, M.black, M.black);
      ch.traverse(o => { o.castShadow = false; });
      seats.push([cx_, cz_, true]);
    }
  }
  if (st.floor === 'green' && is141) {                   // Cyber Security's artificial-grass carpet
    const gm = M.lawn.clone(); gm.map = gm.map.clone(); gm.map.repeat.set(r.w / 1.5, r.d / 1.5); gm.map.needsUpdate = true;
    const gf = plane(r.w - 0.1, r.d - 0.1, gm, r.w / 2, 0.004, r.d / 2, 0, g); gf.rotation.x = -Math.PI / 2;
  }
  if (st.layout === 'meeting') {                // IT Head: a white table with chairs round it, the TV on its stand
    const T_ = r.w - 1.8, z0 = r.d / 2;
    // (14 Dec, the basement's ch22: a light greige top with a cable trough down its middle, and a
    // black rectangular ring light hung over it)
    const TL = Math.max(1.4, r.d - 2.4);         // (23 Dec: as many a side as the table takes -- in the pod six chairs stood in one another)
    const small = r.name === 'Small Meeting Room';         // (his video, 56-68 s: a red-brown marble top with white veins, black loop-armed chairs)
    box(1.2, small ? 0.055 : 0.04, TL, st.plantwall ? RS.ash : small ? redMarble() : M.white, r.w / 2, small ? 0.7425 : 0.75, z0, g);
    for (const s of [-1, 1]) { for (const q of [-0.45, 0.45]) box(0.06, 0.7, 0.05, RS.black, r.w / 2 + q, 0.37, z0 + s * (TL / 2 - 0.3), g); box(0.96, 0.03, 0.05, RS.black, r.w / 2, 0.02, z0 + s * (TL / 2 - 0.3), g); box(0.96, 0.03, 0.05, RS.black, r.w / 2, 0.715, z0 + s * (TL / 2 - 0.3), g); }
    if (st.plantwall) { box(0.12, 0.006, r.d - 3.4, M.dark, r.w / 2, 0.776, z0, g);
      for (const s of [-1, 1]) { box(0.04, 0.05, r.d - 3.0, M.black, r.w / 2 + s * 0.45, 2.35, z0, g); box(0.94, 0.05, 0.04, M.black, r.w / 2, 2.35, z0 + s * (r.d - 3.0) / 2, g);
        box(0.03, 0.03, r.d - 3.02, RS.glow, r.w / 2 + s * 0.458, 2.335, z0, g).castShadow = false; box(0.93, 0.03, 0.03, RS.glow, r.w / 2, 2.335, z0 + s * ((r.d - 3.0) / 2 + 0.008), g).castShadow = false; }
      for (const s of [-1, 1]) cyl(0.004, 0.004, H - 2.35, M.black, r.w / 2, (H + 2.35) / 2, z0 + s * (r.d - 3.4) / 2, g, 4); }
    // (the basement's, his photos 1-13: four a side, the TV on the end wall)
    const per = Math.max(2, Math.min(st.plantwall ? 4 : 3, Math.floor(TL / 0.66)));
    for (const s of [-1, 1]) for (let i = 0; i < per; i++) { const zz = z0 + (i - (per - 1) / 2) * Math.min(0.95, (TL - 0.1) / per);
      const ch = officeChair(r.w / 2 + s * 0.95, zz, s > 0 ? Math.PI / 2 : -Math.PI / 2, g, M.black, M.black, small ? 'mesh' : undefined); ch.traverse(o => { o.castShadow = false; });
      seats.push([r.w / 2 + s * 0.95, zz, true]); seatMons.push([]); }
    const tv = new THREE.Group(); g.add(tv);
    if (st.plantwall) { box(1.45, 0.82, 0.05, M.black, r.w / 2, 1.55, 0.08, tv); plane(1.38, 0.76, M.screen, r.w / 2, 1.55, 0.11, 0, tv); }
    else { box(1.25, 0.72, 0.06, M.black, r.w / 2, 1.3, 0.55, tv); plane(1.2, 0.66, M.screen, r.w / 2, 1.3, 0.59, 0, tv);
      cyl(0.03, 0.03, 1.0, M.dark, r.w / 2, 0.5, 0.5, tv); box(0.7, 0.04, 0.5, M.dark, r.w / 2, 0.03, 0.5, tv); }
    asset(tv, r, 'TV-01'); halo(r.w / 2, 1.3, 0.8, 0xfff6e0, 0.6, g);
    box(0.5, 0.3, 0.03, M.black, r.w / 2, 0.95, z0 + 0.3, screens);
    if (!st.plantwall && !is141) glassBoardAt(1.3, 0.85, 0.06, 1.6, r.d / 2, Math.PI / 2, g);
    else if (!st.plantwall) box(1.3, 0.85, 0.02, new THREE.MeshPhysicalMaterial({color: 0xffffff, roughness: 0.1, transparent: true, opacity: 0.6}), 0.06, 1.6, r.d / 2, g).rotation.y = Math.PI / 2;
    if (st.plantwall) {
      // 5 Dec, the basement video: a sheer white curtain down the back wall,
      // a low grey planter of bamboo in front of it, a flip chart on its easel
      const sheer = tex(256, 64, (c, w, h) => { c.fillStyle = '#ece8df'; c.fillRect(0, 0, w, h); for (let x = 0; x < w; x += 16) { c.fillStyle = 'rgba(150,140,120,.18)'; c.fillRect(x, 0, 6, h); } }, [r.w / 1.5, 1]);
      plane(r.w - 0.2, H - 0.1, new THREE.MeshStandardMaterial({map: sheer, roughness: 1}), r.w / 2, H / 2, r.d - 0.08, Math.PI, g);
      box(r.w - 1.0, 0.36, 0.42, M.concrete, r.w / 2, 0.18, r.d - 0.32, g);
      const stem = new THREE.MeshStandardMaterial({color: 0x6f8a3a, roughness: 0.8});
      for (let i = 0; i < Math.floor((r.w - 1.2) / 0.38); i++) { const px = 0.75 + i * 0.38, hh = 1.4 + ((i * 37) % 5) * 0.12;
        if (!is141) { green('cane', px, 0.34, r.d - 0.36, hh * 0.86, i, g); green(i % 2 ? 'palm' : 'fern', px + 0.17, 0.34, r.d - 0.27, i % 2 ? 1.25 : 1.15, i + 3, g); continue; }
        cyl(0.012, 0.016, hh, stem, px, 0.36 + hh / 2, r.d - 0.32, g, 5);
        // slender bamboo leaves in sprays up the top two-thirds of the stem
        const q = rnd(700 + i);
        for (let k = 0; k < 26; k++) { const y = 0.36 + hh * (0.3 + 0.7 * q()), a = q() * Math.PI * 2;
          const lf = box(0.3, 0.004, 0.065, LEAF_M[k % LEAF_M.length], px + Math.cos(a) * 0.14, y, r.d - 0.32 + Math.sin(a) * 0.14, g);
          lf.rotation.set(0, -a, -0.5 + q() * 0.35); lf.castShadow = false; } }
      const easel = new THREE.Group(); easel.position.set(r.w - 0.9, 0, r.d - 1.1); easel.rotation.y = -0.5; g.add(easel);
      for (const lx of [-0.3, 0.3]) { const l = cyl(0.012, 0.012, 1.8, M.chrome, lx, 0.9, 0, easel, 6); l.rotation.x = 0.12; }
      box(0.7, 0.95, 0.02, M.white, 0, 1.35, 0.1, easel);
    }
  } else if (auto) {
    autoOS(r, g, screens, seats, seatMons);
  } else if (labs) {
    labsRoom(r, g, screens, seats, seatMons);
  } else if (well) {                            // a bench along each long side: its chairs face the windows / the frosted glass
    run(0.8, r.d - 0.45, r.w - 1.4, 'x', -1); run(1.2, 0.45, r.w - 3.0, 'x', 1);
    wellowsDress(r, g, glassBoard);
  } else if (st.layout === 'island') {          // one long double table in the middle (Room 17)
    const L = r.w - 3.4; run(1.7, r.d / 2 - 0.37, L, 'x', -1); run(1.7, r.d / 2 + 0.37, L, 'x', 1);
    box(1.3, 0.85, 0.02, new THREE.MeshPhysicalMaterial({color: 0xffffff, roughness: 0.1, transparent: true, opacity: 0.7}), 4.2, 1.6, r.d - 0.08, g);
    box(0.5, 0.7, 0.6, M.white, r.w - 1.2, 0.35, r.d - 0.5, g);   // the pedestals
  } else if (st.layout === 'perimeter') {       // Wellows: bench desks along the back and left walls
    run(1.2, r.d - 0.45, r.w - 2.0, 'x', -1); run(0.45, 0.9, r.d - 2.2, 'z', 1);
    if (is141) box(0.02, 0.35, r.d, new THREE.MeshStandardMaterial({color: new THREE.Color((st.accent || ['#3c9a52'])[0])}), 0.07, 1.2, r.d / 2, g);
    else { glassBoardAt(1.7, 1.15, 0.06, 1.68, r.d * 0.45, Math.PI / 2, g);            // (24 Dec, xvr3 ch2: no band round the wall; the big glass board, a white cabinet with things on it)
      box(0.55, 0.72, 0.5, M.white, r.w - 0.62, 0.36, r.d - 0.4, g, 0.01); box(0.006, 0.66, 0.004, M.dark, r.w - 0.62, 0.36, r.d - 0.652, g); box(0.12, 0.012, 0.015, M.chrome, r.w - 0.72, 0.6, r.d - 0.66, g);
      box(0.26, 0.09, 0.2, RS.oak || M.oak, r.w - 0.7, 0.765, r.d - 0.42, g, 0.01); cyl(0.045, 0.04, 0.13, M.white, r.w - 0.48, 0.785, r.d - 0.36, g, 12); }
  } else if (st.layout === 'window') {          // Creative: desks under the long window, an island in the middle
    if (is141) plane(r.w - 2.0, 1.5, new THREE.MeshPhysicalMaterial({color: 0xf2f6f8, roughness: 0.5, transparent: true, opacity: 0.8, emissive: 0xffffff, emissiveIntensity: 0.25}), r.w / 2, 1.75, r.d - 0.075, Math.PI, g);
    run(1.0, r.d - 0.45, r.w - 2.0, 'x', -1);
    run(2.0, r.d / 2 - 0.6, r.w - 4.5, 'x', -1); run(2.0, r.d / 2 + 0.14, r.w - 4.5, 'x', 1);
    creativeDress(r, g);
  } else {                                      // Marketing: rows of bench desks
  const L = r.d - 2.2, per = Math.max(1, Math.floor(L / 1.2)), fit = Math.max(1, Math.floor((r.w - 1.6) / 3.1));
  // 10 Dec (Shamroze: "bohat saari seat bana di"): st.seats -- the seats the
  // admin sheet gives the place -- in rows at the usual pitch from the left
  // end; no more chairs than that, the rest of the floor open
  const cap = st.seats || Infinity, rows = isFinite(cap) ? Math.min(fit, Math.ceil(cap / (2 * per))) : fit;
  for (let k = 0; k < rows; k++) {
    const x = isFinite(cap) ? 1.9 + k * 3.1 : rows > 1 ? 1.9 + k * (r.w - 3.8) / (rows - 1) : r.w / 2;
    for (const s of [-1, 1]) {
      box(0.75, 0.04, L, under ? RS.ash : M.white, x + s * 0.4, 0.75, 1.1 + L / 2, g);
      if (!own && s > 0) { if (under || is141) for (const zz of [1.115, 1.085 + L]) box(1.54, 0.72, 0.03, under ? RS.ash : M.white, x, 0.37, zz, g);
        else { const n = Math.max(1, Math.round(L / 1.8)); for (let i = 0; i <= n; i++) benchFrame(g, x, 1.2 + i * (L - 0.2) / n, 1.5); } }

      for (let i = 0; i < per && seats.length < cap; i++) {
        const z = 1.1 + (i + 0.5) * L / per;
        const ms = [];
        { const m = box(0.018, 0.325, 0.55, M.black, x + s * 0.12, 1.0, z, screens); m.userData.wide = true; ms.push([m, 'x', s]); screenFoot(x + s * 0.12, z, 'x', s, screens); deskThings(x + s * 0.12, z, 'x', s, g); }
        seatMons.push(ms);
        const ch = officeChair(x + s * 1.05, z, s < 0 ? -Math.PI / 2 : Math.PI / 2, g, M.black, M.black);
        ch.traverse(o => { o.castShadow = false; });
        seats.push([x + s * 1.05, z, true]);
      }
    }
    // 10 Dec, his basement photos: grey fabric screens between the two
    // sides, and at the row's end on the walkway a white planter cabinet with
    // ferns spilling over it (the planters were drawn on the desks)
    if (st0.plants) { const pz = SD.front === 'open' ? 0.6 : 1.1 + L + 0.45, pl = new THREE.Group(); pl.position.set(x, 0, pz); g.add(pl);
      box(1.5, 0.82, 0.5, is141 ? M.white : RS.ash, 0, 0.41, 0, pl, is141 ? 0.02 : 0);
      for (const dx of [-0.37, 0.37]) box(0.006, 0.7, 0.504, M.dark, dx, 0.41, 0, pl).castShadow = false;
      if (!is141) { box(1.42, 0.01, 0.42, M.soil, 0, 0.822, 0, pl); for (let i = 0; i < 5; i++) green('fern', -0.58 + i * 0.29, 0.82, (i % 2 - 0.5) * 0.12, 0.95 + (i * 3 % 4) * 0.08, i + k, pl); }
      else for (const [dx, rr] of [[-0.46, 0.26], [0, 0.31], [0.46, 0.26]]) { const b = clump(rr, 1700 + k * 7 + Math.round(dx * 10)); b.position.set(dx, 0.84 + rr * 0.7, 0); b.scale.set(1.15, 0.85, 1.1); pl.add(b); } }
    if (is141 || own || st0.plants) box(0.04, st0.plants ? 0.42 : 0.35, L, st0.plants ? M.felt : M.white, x, st0.plants ? 0.98 : 0.95, 1.1 + L / 2, g);   // the screen between the two sides
    else for (let i = 0; i < 3; i++) cyl(0.03, 0.03, 0.005, M.dark, x + (i % 2 ? 0.02 : -0.02), 0.773, 1.1 + L * (i + 0.5) / 3, g, 12).castShadow = false;      // (24 Dec: Room 18 and DL have none, only the cable holes)
    if (own) for (const ze of [1.16, 1.1 + L / 2, 1.04 + L]) benchFrame(g, x, ze, 1.44);   // its black steel frames (ch13)
  }
  }
  if (r.name === 'Room 18' && !is141) for (const x of [4.75, 7.0, 9.4]) blindWindow(1.55, 0.92, 2.3, x, r.d - 0.07, Math.PI, g);      // (24 Dec, xvr3 ch13: the long wall's windows, their blinds down)
  if (r.name === 'DL Department' && !is141) { const d = st0.door || [7.4, 8.4];             // (dvr2 ch1: the glass front's oak planks beside the door, the green strip further on)
    box(0.8, H, 0.07, RS.slat, d[0] - 0.55, H / 2, r.d - 0.075, g); box(0.6, H, 0.07, RS.felt, d[0] - 2.4, H / 2, r.d - 0.075, g); }
  if (st0.exit) fireExit(st0.exit, g, r);
  asset(screens, r, 'PC-01'); halo(r.w / 2, 1.2, r.d / 2, 0xfff6e0, 0.7, g);
  downlights(r, g, 12, 4, 'LT-01');
  people(r, g, seats);
  const lit = Math.min(seatMons.length, seats.length, r.people || 0);   // the counted people's screens are on
  seatScreens(r, g, seatMons, seats.length, lit);
}

// 5 Dec, the realism pass (Shamroze: "real 3d h ab"), from dvr2 ch10 (13:46)
// and ch14: AutoOS as its cameras show it. One long white double table on
// black X frames runs from the camera's end to a desk across the far end (a
// T); black high-back chairs, one white; white cabinets along the back wall,
// the printer on their far end; the far wall solid, two glass boards on it,
// a split AC above and its controller; a second split AC high on the back
// wall by the camera; on the front glass the door at the far end, an oak
// slat column and a green panel; two white drawer pedestals on casters at
// the glass. White walls, light grey floor (colourRoom). Eight seats: five at the table, three at the desk.
// daylight through a window: a pale sky, leaves and a few branches outside (the cameras' windows are
// blown out bright, trees behind) -- drawn unlit, so it reads as the light it is
function daylightTex(seed) {
  return tex(192, 288, (c, w, h) => { const gr = c.createLinearGradient(0, 0, 0, h); gr.addColorStop(0, '#f6f8f5'); gr.addColorStop(0.5, '#e6ecdf'); gr.addColorStop(1, '#b9c8a4');
    c.fillStyle = gr; c.fillRect(0, 0, w, h); const q = rnd(seed);
    try { c.filter = 'blur(2.5px)'; } catch (e) {}      // (24 Dec: out of focus, as his board room photos have the garden)
    c.strokeStyle = 'rgba(110,96,78,.5)'; c.lineWidth = 3;
    for (let i = 0; i < 3; i++) { c.beginPath(); const x = q() * w; c.moveTo(x, h); c.quadraticCurveTo(x + (q() - 0.5) * 20, h * 0.6, x + (q() - 0.5) * 50, h * (0.25 + q() * 0.3)); c.stroke(); }
    for (let i = 0; i < 520; i++) { const x = q() * w, f = 0.5 + 0.5 * Math.sin(x * 0.06 + seed), y = h * (1 - q() * (0.45 + 0.4 * f)), k = q();
      c.fillStyle = 'rgba(' + Math.round(104 + k * 90) + ',' + Math.round(136 + k * 76) + ',' + Math.round(80 + k * 90) + ',.45)';
      c.beginPath(); c.ellipse(x, y, 2 + q() * 6, 1.5 + q() * 3, q() * 3, 0, Math.PI * 2); c.fill(); }
    try { c.filter = 'none'; } catch (e) {} });
}
// 5 Dec, the realism pass, from ch15 and ch16 (13:47): Wellows as its two
// cameras show it -- one long room, a white bench along each long side and
// the floor between open (the benches: buildOpenOffice). The window wall:
// three tall windows from the desk top up, trees outside, the near one's
// blind rolled up; a green pinboard in a light oak frame with the team's
// cards on it and a split AC above, a small glass board between windows,
// the second AC by the door end. The other side's glass frosted from the
// desk up. At the near end the door out with a green panel beside it; the
// far end open round a white column into the rest of the floor.
function wellowsDress(r, g, glassBoard) {
  const W = r.w, D = r.d;
  const dayM = new THREE.MeshBasicMaterial({map: daylightTex(241)});
  for (const [wx, ww] of [[1.9, 0.9], [4.6, 1.0], [8.2, 1.35]]) {
    plane(ww, 1.6, dayM, wx, 1.75, D - 0.07, Math.PI, g);
    for (const s of [-1, 1]) box(0.06, 1.66, 0.08, M.white, wx + s * (ww / 2 + 0.03), 1.75, D - 0.09, g);
    box(ww + 0.12, 0.06, 0.08, M.white, wx, 2.58, D - 0.09, g); box(ww + 0.12, 0.05, 0.1, M.white, wx, 0.93, D - 0.1, g);
  }
  box(1.45, 0.1, 0.12, M.white, 8.2, 2.66, D - 0.12, g);
  const pin = tex(128, 224, (c, w, h) => { c.fillStyle = '#1f5a2e'; c.fillRect(0, 0, w, h); const q = rnd(243);
    const cols = ['#e04a3a', '#f2f2f2', '#49a35b', '#f2c94c', '#3a7bd5', '#ffffff'];
    for (let y = 0; y < 4; y++) for (let x = 0; x < 3; x++) { if (q() < 0.12) continue; c.fillStyle = cols[(x + y * 3) % cols.length]; c.fillRect(18 + x * 34, 24 + y * 34, 28, 28); }
    c.fillStyle = '#e9b949'; c.fillRect(30, 160, 60, 50); });
  box(1.0, 1.65, 0.04, M.oak, 6.4, 1.62, D - 0.08, g);
  plane(0.9, 1.55, new THREE.MeshStandardMaterial({map: pin, roughness: 0.9}), 6.4, 1.62, D - 0.105, Math.PI, g);
  box(0.42, 0.7, 0.02, glassBoard, 3.2, 1.75, D - 0.08, g);
  for (const [k, x] of [['AC-01', 6.4], ['AC-02', 0.75]]) {
    const u = box(1.0, 0.3, 0.22, M.white, x, 2.62, D - 0.17, g, 0.04); asset(u, r, k); acHalo(r, k, x, 2.62, D - 0.47, g); }
  // the front glass frosted from the desk up (seen from both sides)
  plane(W - 0.1, 1.3, new THREE.MeshPhysicalMaterial({color: 0xe8eef0, roughness: 0.7, transparent: true, opacity: 0.5, side: THREE.DoubleSide}), W / 2, 1.45, 0.04, 0, g);
  // the near end: the door out, a green panel beside it
  plane(1.0, 2.2, new THREE.MeshBasicMaterial({map: daylightTex(247)}), 0.07, 1.1, 1.0, Math.PI / 2, g);
  for (const s of [-1, 1]) box(0.08, 2.25, 0.05, M.frame, 0.09, 1.12, 1.0 + s * 0.52, g);
  plane(0.5, 2.3, RS.felt, 0.075, 1.15, 1.95, Math.PI / 2, g);
  // the far end: a wall at each corner, open between round a white column
  wall(1.0, W, 0, -Math.PI / 2, M.wall, g); wall(1.6, W, D - 1.6, -Math.PI / 2, M.wall, g);
  box(0.4, H, 0.4, M.wall, W - 0.2, H / 2, D * 0.45, g);
}
// the oak column of horizontal slats that stands between the offices' glass doors (AutoOS, Creative, HR)
function redMarble() { return RS.redM || (RS.redM = new THREE.MeshStandardMaterial({roughness: 0.22, map: tex(512, 256, (c, w, h) => { c.fillStyle = '#7d5547'; c.fillRect(0, 0, w, h); const q = rnd(6811);
  try { c.filter = 'blur(7px)'; } catch (e) {} for (let i = 0; i < 90; i++) { c.fillStyle = ['rgba(98,58,46,.45)', 'rgba(150,112,96,.4)', 'rgba(70,42,34,.35)'][i % 3]; c.beginPath(); c.ellipse(q() * w, q() * h, 20 + q() * 60, 6 + q() * 16, -0.5, 0, 7); c.fill(); } try { c.filter = 'none'; } catch (e) {}
  for (let i = 0; i < 46; i++) { let x = q() * w * 1.3 - 60, y = -10 - q() * 20; const big = i % 6 === 0; c.strokeStyle = 'rgba(238,226,214,' + (big ? 0.85 : 0.2 + q() * 0.4) + ')'; c.lineWidth = big ? 3 + q() * 5 : 0.6 + q() * 1.4; c.beginPath(); c.moveTo(x, y); while (y < h + 10) { x += -6 + q() * 30 - 4; y += 10 + q() * 22; c.lineTo(x, y); } c.stroke(); } })})); }
function oakSlatMat() {        // made once, kept on the function (hoisted: a room may be built before this line runs)
  if (!is141) return RS.slat;                                              // (23 Dec: the real planks, from his photo)
  if (oakSlatMat.m) return oakSlatMat.m;
  const slats = tex(64, 256, (c, w, h) => { c.fillStyle = '#b07a45'; c.fillRect(0, 0, w, h); const q = rnd(223);
    for (let i = 0; i < 140; i++) { c.fillStyle = 'rgba(90,55,25,' + (0.1 + q() * 0.15) + ')'; c.fillRect(q() * w, q() * h, 1 + q() * 3, 1); }
    for (let y = 0; y < h; y += 16) { c.fillStyle = 'rgba(60,34,12,.6)'; c.fillRect(0, y, w, 3); } }, [1, 2]);
  return (oakSlatMat.m = new THREE.MeshStandardMaterial({map: slats, roughness: 0.7}));
}
// 5 Dec, the realism pass, from ch4 (19 Nov): Creative's front glass to the
// corridor stands between two black square columns, an oak slat column
// between its two doors; a gaming PC glows purple under the desk by the
// camera, a green light strip at the near end
function creativeDress(r, g) {
  const blackM = new THREE.MeshStandardMaterial({color: 0x1d1d1f, roughness: 0.5});
  for (const x of [r.w * 0.37, r.w * 0.8]) box(0.42, H, 0.42, blackM, x, H / 2, 0.24, g);
  box(0.45, H, 0.16, oakSlatMat(), r.w * 0.58, H / 2, 0.1, g);
  for (const x of [r.w * 0.48, r.w * 0.68]) box(0.02, 0.36, 0.02, M.chrome, x, 1.05, 0.06, g);
  const pc = new THREE.Group(); g.add(pc);
  box(0.2, 0.45, 0.45, M.black, 1.3, 0.23, 0.6, pc, 0.01);
  box(0.012, 0.36, 0.02, new THREE.MeshBasicMaterial({color: 0xb04dff}), 1.405, 0.25, 0.6, pc);
  halo(1.3, 0.25, 0.75, 0xa040ff, 0.9, g);
  box(0.03, 1.2, 0.03, new THREE.MeshBasicMaterial({color: 0x39ff6a}), 0.09, 0.9, r.d - 0.6, g);
  halo(0.25, 0.9, r.d - 0.6, 0x39ff6a, 0.6, g);
}
// a seat: the chair, and its one 24-inch screen across the desk facing it (none where mx is null);
// o = {g, screens, seats, seatMons} of buildOpenOffice
function seatAt(o, x, z, ry, mx, mz, ax, sg, cm) {
  officeChair(x, z, ry, o.g, cm || M.black, cm || M.black).traverse(c => { c.castShadow = false; });
  o.seats.push([x, z, true]);
  if (mx == null) { o.seatMons.push([]); return; }
  const m = box(ax === 'x' ? 0.018 : 0.55, 0.325, ax === 'x' ? 0.55 : 0.018, M.black, mx, 1.0, mz, o.screens); m.userData.wide = true;
  screenFoot(mx, mz, ax, sg, o.screens); deskThings(mx, mz, ax, sg, o.g);
  o.seatMons.push([[m, ax, sg]]);
}
// 5 Dec, the realism pass, from xvr3 ch3 and ch5 (13:45): Room 17, Disrupt
// Labs' floor -- big white tables of 1.6 m modules on black X frames, one
// screen a seat; white desks fixed along the two window walls under white
// roller blinds, their chairs facing the windows; a column wrapped in
// artificial grass splitting the back wall's desk; three split ACs high
// between the windows. 46 seats (the seating sheet: 47 desks).
function labsRoom(r, g, screens, seats, seatMons) {
  const W = r.w, D = r.d, o = {g, screens, seats, seatMons};
  // ch3 / ch5 show a screen on about four seats in ten (most bring a laptop), so: a screen
  // on some, an open laptop on some, a bare desk on the rest -- the same seats each load
  const pick = rnd(1717), silver = new THREE.MeshStandardMaterial({color: 0xc9cbcf, roughness: 0.4, metalness: 0.5});
  const sit = (x, z, ry, mx, mz, ax, sg) => {
    const p = pick();
    if (p < 0.42) return seatAt(o, x, z, ry, mx, mz, ax, sg);
    seatAt(o, x, z, ry, null);
    if (p > 0.78 && mx != null) {
      const lx = ax === 'x' ? mx + sg * 0.12 : mx, lz = ax === 'x' ? mz : mz + sg * 0.12;
      box(ax === 'x' ? 0.24 : 0.34, 0.018, ax === 'x' ? 0.34 : 0.24, silver, lx, 0.78, lz, g);
      const lid = box(ax === 'x' ? 0.01 : 0.34, 0.23, ax === 'x' ? 0.34 : 0.01, silver, ax === 'x' ? lx - sg * 0.12 : lx, 0.89, ax === 'x' ? lz : lz - sg * 0.12, g);
      if (ax === 'x') lid.rotation.z = sg * 0.25; else lid.rotation.x = -sg * 0.25;
    }
  };
  for (const [x, z] of [[2.0, 4.9], [5.6, 5.0], [9.2, 8.9], [12.6, 5.0], [1.6, D - 1.5]]) cyl(0.15, 0.13, 0.36, M.black, x, 0.18, z, g, 14);
  const dayM = is141 && new THREE.MeshBasicMaterial({map: daylightTex(251)});
  const blindW = new THREE.MeshStandardMaterial({color: 0xf1efe8, roughness: 0.9});
  // a window from the desk up, its white blind half down; (cx, cz) just off the wall's inner face, ry turning it to the room
  // (24 Dec, ch3, ch5: the blinds are down to the desk, bright with the day behind them)
  const win = (cx, cz, ry, ww) => {
    if (!is141) return blindWindow(ww, 0.92, 2.55, cx, cz, ry, g);
    const wg = new THREE.Group(); wg.position.set(cx, 0, cz); wg.rotation.y = ry; g.add(wg);
    plane(ww, 1.6, dayM, 0, 1.8, 0, 0, wg);
    for (const s of [-1, 1]) box(0.06, 1.66, 0.06, M.white, s * (ww / 2 + 0.03), 1.8, 0.02, wg);
    box(ww + 0.12, 0.1, 0.12, M.white, 0, 2.66, 0.05, wg);
    box(ww, 0.75, 0.015, blindW, 0, 2.24, 0.06, wg);
    box(ww + 0.04, 0.03, 0.03, M.white, 0, 1.86, 0.07, wg);
  };
  for (const x of [2.2, 5.2, 9.6, 13.4]) win(x, D - 0.07, Math.PI, 1.6);
  for (const z of [3.6, 7.6]) win(0.07, z, Math.PI / 2, 1.6);
  // the fixed desks: a white top off the wall, a grey bracket between seats, no legs
  const fixed = (a, b, along) => {
    const len = b - a, n = Math.floor(len / 1.2);
    if (along === 'x') box(len, 0.04, 0.6, M.white, (a + b) / 2, 0.75, D - 0.36, g);
    else box(0.6, 0.04, len, M.white, 0.36, 0.75, (a + b) / 2, g);
    for (let i = 0; i <= n; i++) { const t = a + i * len / n;
      if (along === 'x') box(0.03, 0.16, 0.45, M.dark, t, 0.65, D - 0.3, g); else box(0.45, 0.16, 0.03, M.dark, 0.3, 0.65, t, g); }
    for (let i = 0; i < n; i++) { const t = a + (i + 0.5) * len / n;
      if (along === 'x') sit(t, D - 1.05, Math.PI, t, D - 0.22, 'z', -1);
      else sit(1.05, t, Math.PI / 2, 0.22, t, 'x', 1); }
  };
  fixed(0.75, 6.75, 'x'); fixed(7.65, W - 0.3, 'x'); fixed(1.4, D - 1.0, 'z');
  // the big tables: 1.5 m modules joined, seams showing, a black X frame at each end and every second joint
  const seam = new THREE.MeshStandardMaterial({color: 0xcfcfca, roughness: 0.6});
  const table = (x0, x1, zc) => {
    const L = x1 - x0, mods = Math.max(1, Math.round(L / 1.5)), n = Math.floor(L / 1.2);
    box(L, 0.04, 1.6, M.white, (x0 + x1) / 2, 0.75, zc, g);
    for (let i = 1; i < mods; i++) box(0.006, 0.042, 1.6, seam, x0 + i * L / mods, 0.75, zc, g);
    for (let i = 0; i <= mods; i += (i === mods - 1 ? 1 : 2)) benchFrame(g, x0 + 0.1 + i * (L - 0.2) / mods, zc, 1.46).rotation.y = Math.PI / 2;
    for (let i = 0; i < n; i++) { const x = x0 + (i + 0.5) * L / n;
      cyl(0.03, 0.03, 0.005, M.dark, x, 0.773, zc, g, 12).castShadow = false;
      sit(x, zc - 1.22, Math.PI, x, zc - 0.2, 'z', -1);
      sit(x, zc + 1.22, 0, x, zc + 0.2, 'z', 1); }
  };
  table(2.6, 8.6, 6.8); table(9.8, 14.6, 6.8); table(2.6, 8.6, 3.0);
  // the column in artificial grass, against the back wall between its two desks
  box(0.7, H, 0.7, RS.turf, 7.2, H / 2, D - 0.41, g);
  for (const [k, x, z, ry] of [['AC-01', 3.7, D - 0.17, 0], ['AC-02', 11.5, D - 0.17, 0], ['AC-03', 0.17, 5.6, Math.PI / 2]]) {
    const u = box(1.0, 0.3, 0.22, M.white, x, 2.6, z, g, 0.04); u.rotation.y = ry; asset(u, r, k);
    acHalo(r, k, x + (ry ? 0.3 : 0), 2.6, z - (ry ? 0 : 0.3), g); }
}
// a white bench's black steel end frame: two posts, top and foot rails, an X between (across local x)
function benchFrame(g, x, z, span) {
  const fr = new THREE.Group(); fr.position.set(x, 0, z); g.add(fr);
  for (const s of [-1, 1]) box(0.045, 0.73, 0.045, M.black, s * span / 2, 0.365, 0, fr);
  box(span, 0.045, 0.045, M.black, 0, 0.705, 0, fr); box(span, 0.045, 0.045, M.black, 0, 0.022, 0, fr);
  const L = Math.hypot(span, 0.66), a = Math.atan2(0.66, span);
  for (const s of [-1, 1]) box(L, 0.03, 0.03, M.black, 0, 0.365, 0, fr).rotation.z = s * a;
  return fr;
}
function autoOS(r, g, screens, seats, seatMons) {
  const W = r.w, D = r.d, zc = D * 0.5, half = 0.72;
  const chairWhite = new THREE.MeshStandardMaterial({color: 0xeeeae0, roughness: 0.6});
  // the far wall (x = W): two glass boards with the team's scribbles on chrome standoffs, the AC, its controller
  const scrib = tex(256, 176, (c, w, h) => { c.fillStyle = '#f6f9f8'; c.fillRect(0, 0, w, h); const q = rnd(211);
    c.strokeStyle = 'rgba(40,55,95,.6)'; c.lineWidth = 1.3;
    for (let i = 0; i < 34; i++) { const x = 12 + q() * (w - 70), y = 12 + q() * (h - 24); c.beginPath(); c.moveTo(x, y);
      for (let k = 1; k < 7; k++) c.lineTo(x + k * 7, y + (q() - 0.5) * 5); c.stroke(); }
    c.strokeRect(150, 30, 70, 44); });
  const boardM = new THREE.MeshStandardMaterial({map: scrib, roughness: 0.12, metalness: 0.05});
  for (const z of [D - 1.45, 2.75]) {
    plane(1.4, 0.95, boardM, W - 0.085, 1.55, z, -Math.PI / 2, g);
    for (const [dy, dz] of [[0.42, 0.65], [0.42, -0.65], [-0.42, 0.65], [-0.42, -0.65]]) cyl(0.012, 0.012, 0.03, M.chrome, W - 0.08, 1.55 + dy, z + dz, g, 8).rotation.z = Math.PI / 2;
  }
  const ac1 = box(1.0, 0.3, 0.22, M.white, W - 0.17, 2.55, D * 0.56, g, 0.04); ac1.rotation.y = Math.PI / 2;
  asset(ac1, r, 'AC-01'); acHalo(r, 'AC-01', W - 0.47, 2.55, D * 0.56, g);
  box(0.02, 0.1, 0.15, M.black, W - 0.075, 1.5, D * 0.56, g);
  const ac2 = box(1.0, 0.3, 0.22, M.white, 1.4, 2.55, D - 0.17, g, 0.04);
  asset(ac2, r, 'AC-02'); acHalo(r, 'AC-02', 1.4, 2.55, D - 0.47, g);
  // the white cabinets along the back wall: an oak edge, a door every 0.6 m with a black pull; the printer and a tray on the far end
  const cz = D - 0.31, x0 = 0.35, x1 = W - 2.0, nDoor = Math.round((x1 - x0) / 0.6), dw = (x1 - x0) / nDoor;
  box(x1 - x0, 1.3, 0.5, M.white, (x0 + x1) / 2, 0.65, cz, g, 0.01);
  box(x1 - x0, 0.03, 0.025, M.oak, (x0 + x1) / 2, 1.3, cz - 0.25, g);
  box(0.025, 1.3, 0.5, M.oak, x0 - 0.012, 0.65, cz, g);
  for (let i = 0; i < nDoor; i++) { const x = x0 + i * dw;
    if (i) box(0.008, 1.22, 0.006, M.dark, x, 0.66, cz - 0.252, g);
    box(0.018, 0.14, 0.02, M.black, x + dw - 0.07, 0.98, cz - 0.26, g); }
  box(0.46, 0.24, 0.4, M.dark, x1 - 0.35, 1.42, cz, g, 0.02);
  box(0.4, 0.02, 0.22, M.white, x1 - 0.35, 1.55, cz + 0.02, g);
  box(0.42, 0.13, 0.32, new THREE.MeshStandardMaterial({color: 0xd98a2b, roughness: 0.7}), x1 - 0.9, 1.37, cz, g);
  const o = {g, screens, seats, seatMons};
  const seat = (x, z, ry, mx, mz, ax, sg, white) => seatAt(o, x, z, ry, mx, mz, ax, sg, white ? chairWhite : M.black);
  // the desk across the far end, the T's head: white top and panel ends, drawer pedestals under it (ch14), three seats facing the camera
  const bx = W - 1.5, bz0 = zc - half, bz1 = D - 0.62, bl = bz1 - bz0;
  box(0.75, 0.04, bl, M.white, bx, 0.75, (bz0 + bz1) / 2, g);
  for (const z of [bz0 + 0.03, bz1 - 0.03]) box(0.7, 0.73, 0.03, M.white, bx, 0.365, z, g);
  box(0.03, 0.6, bl - 0.1, M.white, bx - 0.34, 0.42, (bz0 + bz1) / 2, g);
  for (const z of [bz1 - 0.35, bz0 + 1.9]) box(0.42, 0.6, 0.42, M.white, bx - 0.1, 0.31, z, g, 0.01);
  // the long double table: one white top on black X frames, from near the camera to the far desk
  const tx1 = bx - 0.375, tx0 = Math.max(0.15, Math.min(2.1, tx1 - 3.65)), tl = tx1 - tx0;      // (24 Dec: under all its five seats; it had stopped short of the near ones)
  box(tl, 0.04, half * 2, M.white, (tx0 + tx1) / 2, 0.75, zc, g);
  for (let i = 0; i < 4; i++) cyl(0.03, 0.03, 0.005, M.dark, tx0 + 0.6 + i * (tl - 1.2) / 3, 0.773, zc + (i % 2 ? 0.2 : -0.2), g, 12).castShadow = false;
  for (const x of [tx0 + 0.12, (tx0 + tx1) / 2]) benchFrame(g, x, zc, half * 2 - 0.12).rotation.y = Math.PI / 2;
  // its seats as ch10 shows them: three on the glass side, two (one white) on the cabinets' side; a laptop on the near end, two little pots
  for (const x of [tx1 - 0.7, tx1 - 1.9, tx1 - 3.1]) seat(x, zc - half - 0.55, Math.PI, x, zc - 0.14, 'z', -1);
  seat(tx1 - 1.3, zc + half + 0.55, 0, tx1 - 1.3, zc + 0.14, 'z', 1, true);
  seat(tx1 - 2.6, zc + half + 0.55, 0, tx1 - 2.6, zc + 0.14, 'z', 1);
  for (const z of [bz1 - 0.7, (bz0 + bz1) / 2 + 0.2, bz0 + 0.8]) seat(W - 0.72, z, Math.PI / 2, bx - 0.12, z, 'x', 1);
  box(0.36, 0.02, 0.26, M.black, tx0 + 0.65, 0.78, zc - 0.3, g, 0.005);
  for (const [px, col] of [[tx0 + 2.3, 0xff6a1a], [tx0 + 2.55, 0x58c23a]]) {
    cyl(0.04, 0.035, 0.07, M.white, px, 0.805, zc + 0.05, g, 10);
    const b = new THREE.Mesh(new THREE.IcosahedronGeometry(0.06, 1), new THREE.MeshStandardMaterial({color: col, roughness: 0.8})); b.position.set(px, 0.88, zc + 0.05); g.add(b); }
  // two white drawer pedestals on casters against the front glass, a teal tray on one
  for (const [px, pz] of [[0.75, 0.4], [1.33, 0.46]]) { const pd = new THREE.Group(); pd.position.set(px, 0, pz); g.add(pd);
    box(0.5, 0.6, 0.55, M.white, 0, 0.36, 0, pd, 0.01);
    for (const y of [0.26, 0.46]) box(0.46, 0.006, 0.006, M.dark, 0, y, 0.277, pd);
    for (const y of [0.2, 0.4, 0.6]) box(0.12, 0.015, 0.02, M.chrome, 0, y, 0.285, pd);
    for (const [cx_, cz_] of [[-0.2, -0.22], [0.2, -0.22], [-0.2, 0.22], [0.2, 0.22]]) cyl(0.025, 0.025, 0.05, M.black, cx_, 0.03, cz_, pd, 8); }
  box(0.36, 0.08, 0.26, new THREE.MeshStandardMaterial({color: 0x2fa5b5, roughness: 0.6}), 1.33, 0.7, 0.46, g);
  // the front glass: the door at the far end with its pull, the oak slat column, the green panel with its notes
  box(0.02, 0.36, 0.02, M.chrome, W - 1.15, 1.05, 0.05, g);
  box(0.36, H, 0.14, oakSlatMat(), W - 1.45, H / 2, 0.09, g);
  box(0.95, H, 0.06, RS.felt, W - 2.12, H / 2, 0.07, g);
  for (const [nx, ny] of [[-0.2, 1.95], [0.15, 1.8], [-0.05, 1.6]]) plane(0.08, 0.1, M.white, W - 2.12 + nx, ny, 0.102, 0, g);
  // (the oak slat raft in its ceiling is left out: no ceiling is drawn, and from above it hid the cabinets)
}

function buildAdmin(r, g) {
  // dvr2 ch9: a small office -- the desk with its laptop, a gaming chair,
  // two CCTV monitors on the wall above the access-control panel, a fire
  // extinguisher by the door, the split AC
  wall(r.w, 0, r.d, 0, M.wall, g); wall(r.d, r.w, 0, -Math.PI / 2, M.wall, g);
  // 10 Dec: on the plan of 9 Dec its glass front stands 0.1 m behind the
  // Creative Room, so the walk could not get in; a door in the side wall
  // too, onto the Back Passage (the wall in two, a lintel over the gap)
  const A0 = Math.max(0.6, r.d - 2.3), A1 = A0 + 1.0;
  wall(r.d - A1, 0, r.d, Math.PI / 2, M.wall, g); wall(A0, 0, A0, Math.PI / 2, M.wall, g);
  box(0.12, H - 2.2, A1 - A0, M.wall, 0, (H + 2.2) / 2, (A0 + A1) / 2, g);
  for (const z of [A0, A1]) box(0.14, 2.2, 0.05, M.frame, 0, 1.1, z, g);
  glassWall(r.w, 0, 0, 0, g, 0.4, 1.4);
  const cctv = tex(256, 160, (c, w, h) => { c.fillStyle = '#111'; c.fillRect(0, 0, w, h); const q = rnd(81);
    for (let y = 0; y < 4; y++) for (let x = 0; x < 4; x++) { const v = 90 + q() * 90; c.fillStyle = 'rgb(' + v + ',' + v + ',' + (v + 8) + ')'; c.fillRect(x * 64 + 2, y * 40 + 2, 60, 36); } });
  const mons = new THREE.Group(); g.add(mons);
  for (const y of [2.15, 1.5]) { box(0.06, 0.55, 0.9, M.black, r.w - 0.08, y, r.d - 1.0, mons); plane(0.86, 0.5, new THREE.MeshBasicMaterial({map: cctv}), r.w - 0.115, y, r.d - 1.0, -Math.PI / 2, mons); }
  asset(mons, r, 'MN-01'); halo(r.w - 0.35, 1.8, r.d - 1.0, 0xfff6e0, 0.7, g);
  box(0.05, 0.25, 0.18, M.white, r.w - 0.08, 1.1, r.d - 0.25, g);
  // 5 Dec, his "entrance lobby + admin room" video (70-72 s): the white
  // first-aid cabinet with its red cross on the wall beside the monitors
  box(0.14, 0.55, 0.45, M.white, r.w - 0.1, 1.65, r.d - 1.95, g, 0.02);
  const red = new THREE.MeshBasicMaterial({color: 0xd62020});
  plane(0.16, 0.05, red, r.w - 0.175, 1.6, r.d - 1.95, -Math.PI / 2, g); plane(0.05, 0.16, red, r.w - 0.176, 1.6, r.d - 1.95, -Math.PI / 2, g);
  plane(0.3, 0.05, red, r.w - 0.175, 1.82, r.d - 1.95, -Math.PI / 2, g);
  box(1.4, 0.04, 0.7, M.white, r.w - 0.5, 0.75, r.d - 2.2, g); box(1.3, 0.7, 0.03, M.white, r.w - 0.5, 0.38, r.d - 1.88, g);
  const lap = new THREE.Group(); g.add(lap);
  box(0.34, 0.02, 0.24, M.black, r.w - 0.6, 0.78, r.d - 2.2, lap); const sc = box(0.34, 0.22, 0.015, M.black, r.w - 0.6, 0.89, r.d - 2.05, lap); sc.rotation.x = 0.25;
  asset(lap, r, 'PC-01');
  officeChair(r.w - 1.3, r.d - 2.2, -Math.PI / 2, g, M.black, M.black);
  officeChair(1.0, 1.6, Math.PI / 4, g, M.black, M.black);
  cyl(0.08, 0.08, 0.55, new THREE.MeshStandardMaterial({color: 0xc62828}), 0.2, 0.3, 0.4, g);
  const u = box(1.0, 0.3, 0.22, M.white, 0.15, 2.6, r.d / 2, g, 0.04); u.rotation.y = Math.PI / 2; asset(u, r, 'AC-01'); acHalo(r, 'AC-01', 0.45, 2.6, r.d / 2, g);
  downlights(r, g, 4, 2, 'LT-01');
  people(r, g, [[r.w - 1.3, r.d - 2.2, true], [1.0, 1.6, true]]);
}

function shellChair(x, z, ry, color, g) {
  const c = new THREE.Group(); c.position.set(x, 0, z); c.rotation.y = ry; g.add(c);
  c.userData.seatRy = ry + Math.PI;                 // its back is on -z
  const m = new THREE.Mesh(shellParts(color), RS.chair), t = still3(x, z, ry); m.rotation.y = t[0]; m.position.z = -t[1] * 0.5; m.receiveShadow = true; c.add(m);
}
function buildCafe(r, g) {
  // 23 Dec, from his video (57-88 s) and nvr4 ch14 and ch20: the end wall with the big black board, a lit slot of
  // indigo tile and the split ACs; the grey stone wall with its warm light slots; the white lattice window lit from
  // behind; the kitchen block with the coffee shelves, the door and the long white counter under the prompt.cafe
  // sign; the red bench before the fern bed on the blue wall; the palms at the far end. Light oak tables in runs,
  // each across the room, with the amber, coral and navy chairs
  const W = r.w, D = r.d;
  wall(W, 0, D, 0, M.wall, g); wall(D, 0, D, Math.PI / 2, M.wall, g); wall(D, W, 0, -Math.PI / 2, RS.cement, g); glassWall(W, 0, 0, 0, g, 1.0, 2.6);
  // the end wall
  const scr = new THREE.Group(); g.add(scr); box(0.04, 1.55, 3.3, RS.board || (RS.board = plainS(0x232427, 0.85)), 0.085, 1.72, 4.55, scr); asset(scr, r, 'TV-01');
  tileSheet(0.3, 1.0, 0.075, 1.72, 2.45, Math.PI / 2, g, 0.3, 0.3); for (const s of [-1, 1]) { box(0.03, 1.06, 0.02, RS.skW, 0.08, 1.72, 2.45 + s * 0.16, g); box(0.03, 0.02, 0.34, RS.skW, 0.08, 1.72 + s * 0.52, 2.45, g); }
  // the stone wall, its lights let into it
  plane(5.7, H - 0.06, RS.stonewall, 4.15, H / 2 - 0.03, D - 0.068, Math.PI, g);
  for (const [x, y, v] of [[2.0, 1.75, 1], [2.55, 1.15, 0], [3.0, 2.1, 0], [3.35, 1.45, 1], [4.0, 1.9, 1], [4.5, 1.2, 0], [4.95, 2.15, 1], [5.5, 1.6, 0], [6.1, 1.95, 1], [6.45, 1.1, 0]]) { box(v ? 0.03 : 0.3, v ? 0.3 : 0.03, 0.012, RS.slot || (RS.slot = new THREE.MeshBasicMaterial({color: 0xfff1cf})), x, y, D - 0.07, g).castShadow = false; }
  box(0.6, H, 0.03, RS.navy, 7.35, H / 2, D - 0.075, g); jali(0.95, 2.3, 9.1, 1.32, D - 0.07, Math.PI, g, 0.3);
  // the kitchen block along the front
  const X0 = 8.0, X1 = 14.4, Z = 2.3, q0 = X0 + 0.06;
  wall(0.5, X0 + 0.5, 0.06, -Math.PI / 2, M.wall, g); { const s = new THREE.Group(); g.add(s); box(0.12, H, 0.45, M.wall, q0, H / 2, 0.24, s); box(0.12, H, 0.32, M.wall, q0, H / 2, Z - 0.16, s); box(0.12, H - 2.48, 1.6, M.wall, q0, (H + 2.48) / 2, 1.2, s); box(0.5, H, 0.05, M.wall, X0 + 0.55, H / 2, 0.44, s); }
  coffeeNiche(X0 + 0.55, 1.2, -Math.PI / 2, 1.5, g, {d: 0.52, shelves: [1.4, 1.72, 2.04]});
  wall(1.3, X0, Z, 0, M.wall, g); wall(0.45, X0 + 2.15, Z, 0, M.wall, g); box(0.85, H - 2.15, 0.12, M.wall, X0 + 1.72, (H + 2.15) / 2, Z, g); box(3.0, H - 2.55, 0.12, M.wall, X0 + 4.1, (H + 2.55) / 2, Z, g);
  box(0.8, H, Z + 0.05, RS.oakT, X1 - 0.4, H / 2, Z / 2 + 0.03, g); box(0.81, 0.008, 0.01, RS.black, X1 - 0.4, 2.05, Z + 0.056, g); box(0.008, H - 0.1, 0.01, RS.black, X1 - 0.4, H / 2, Z + 0.056, g);
  const fr = new THREE.Group(); g.add(fr); box(3.0, 0.92, 0.72, RS.skW, X0 + 4.1, 0.55, Z + 0.02, fr); box(2.96, 0.09, 0.6, RS.black, X0 + 4.1, 0.045, Z - 0.02, fr); box(2.9, 0.014, 0.012, RS.glow, X0 + 4.1, 0.075, Z + 0.33, fr).castShadow = false;
  box(0.7, 1.85, 0.62, RS.steel, X0 + 1.1, 0.93, 0.5, fr); asset(fr, r, 'FR-01');
  for (let i = 0; i < 3; i++) cyl(0.12, 0.08, 0.05 + 0.03 * i, RS.skW, X0 + 4.9 + i * 0.27, 1.035 + 0.015 * i, Z - 0.05, g, 14); tissues(X0 + 3.4, 1.01, Z + 0.1, 0.2, g);
  coffeeNiche(X0 + 4.6, 0.1, 0, 2.2, g, {machine: 0, plates: 6, shelves: [1.42, 1.74, 2.06]}); box(1.4, H, 0.06, RS.lacq, X0 + 2.7, H / 2, 0.12, g);
  const sg = new THREE.Group(); g.add(sg); box(1.75, 0.34, 0.09, RS.black, X0 + 4.1, 2.28, Z + 0.22, sg);
  const wp = plane(1.6, 0.3, new THREE.MeshBasicMaterial({map: tex(512, 96, (c, w, h) => { c.fillStyle = '#17181a'; c.fillRect(0, 0, w, h); c.fillStyle = '#f4f4f2'; c.font = 'bold 66px "Courier New", monospace'; c.textAlign = 'center'; c.fillText('prompt.cafe', w / 2, 68); })}), X0 + 4.1, 2.28, Z + 0.27, 0, sg); wp.scale.x = -1; wp.castShadow = false;
  for (let i = 0; i < 9; i++) green('hang', X0 + 3.05 + i * 0.27, 2.46, Z + 0.14 + (i % 2) * 0.1, 0.8, i, g); for (let i = 0; i < 4; i++) green('hang', X0 + 3.1 + i * 0.7, 2.14, Z + 0.16, 0.6, i + 2, g);
  // the red bench before the fern bed, on the blue wall
  box(W - X1 - 0.1, H, 0.02, RS.blueW, (W + X1) / 2, H / 2, 0.1, g); box(W - X1 - 0.1, 0.5, 0.06, RS.skW, (W + X1) / 2, 0.25, 0.74, g); box(W - X1 - 0.1, 0.03, 0.6, M.soil, (W + X1) / 2, 0.45, 0.42, g);
  for (let i = 0; i < 9; i++) green(i % 4 === 1 ? 'cane' : 'fern', X1 + 0.3 + i * 0.48, 0.46, 0.32 + (i * 0.37 % 0.3), 1 + (i % 3) * 0.2, i, g);
  const bw = 3.0, bx = X1 + 0.25 + bw / 2; if (!CHK.bench) { const L = [inked(moved(pad(bw, 0.14, 0.52, 20, 5, 0.02), 0, 0.4, 0.02), 0xb8452e), inked(new THREE.BoxGeometry(bw, 0.34, 0.46).translate(0, 0.17, -0.02), 0x3a3230)];
    for (let i = 0; i < 20; i++) L.push(inked(moved(pad(bw / 20 - 0.004, 0.1, 0.46, 3, 4, 0.12), -bw / 2 + (i + 0.5) * bw / 20, 0.7, -0.25, Math.PI / 2 - 0.1), 0xb8452e)); CHK.bench = mergeGeometries(L, false); }
  const bn = new THREE.Mesh(CHK.bench, RS.chair); bn.position.set(bx, 0, 1.08); bn.castShadow = bn.receiveShadow = true; g.add(bn);
  // the palms at the far end, under the light from above
  box(0.06, 0.5, D - 1.7, RS.skW, W - 0.74, 0.25, D / 2 + 0.75, g); box(0.62, 0.03, D - 1.7, M.soil, W - 0.4, 0.45, D / 2 + 0.75, g); halo(W - 0.5, 2.6, D * 0.55, 0xeaf2ff, 2.6, g);
  for (let i = 0; i < 11; i++) { const k = ['cane', 'fern', 'palm', 'cane'][i % 4]; green(k, W - 0.34 - (i * 0.29 % 0.2), 0.46, 2.0 + i * 0.55, k === 'cane' ? 1.25 + (i % 3) * 0.2 : k === 'palm' ? 1.25 : 1.1, i, g); }
  // the tables: [x, z, length, across the room, colours of the two sides, chairs a side]
  const am = 0xda752a, co = 0xc2472f, na = 0x27376a, seats = [];
  for (const [x, z, L, cr, A, B, n] of [[4.5, 2.35, 3.3, 1, [am, co, am], [co, am, co], 3], [2.2, 5.75, 3.3, 1, [co, am, co, am], [na], 4], [5.0, 5.75, 3.3, 1, [am, co, co, am], [na], 4], [9.2, 5.85, 3.3, 1, [na], [na, co, na], 3], [12.6, 5.6, 3.3, 1, [am, co, co], [na, am, co], 3]]) {
    cafeTable(x, z, L, 0.82, g, Math.PI / 2); tissues(x + 0.05, 0.771, z + 0.3, 0.4, g); const st = Math.min(0.98, (L - 0.2) / n);
    for (const s of [-1, 1]) for (let j = 0; j < n; j++) { const zz = z + (j - (n - 1) / 2) * st, cs = s < 0 ? A : B; shellChair(x + s * 0.63, zz, -s * Math.PI / 2, cs[j % cs.length], g); if ((j + (s > 0)) % 3 === 0 && seats.length < 11) seats.push([x + s * 0.63, zz, true]); } }
  cafeTable(bx, 1.86, 2.4, 0.78, g); tissues(bx - 0.4, 0.771, 1.85, 0.1, g); for (let j = 0; j < 3; j++) { shellChair(bx - 0.8 + j * 0.8, 2.48, Math.PI, [am, co, am][j], g); if (j === 1) seats.push([bx, 2.48, true]); }
  // black spotlights on their rails
  const tr = new THREE.Group(); g.add(tr);
  for (let i = 0; i < 10; i++) { const tx = 1.6 + (i % 5) * (W - 3.4) / 4, tz = i < 5 ? 2.6 : 5.6; box(0.9, 0.03, 0.04, RS.black, tx, 2.72, tz, tr); for (const s of [-1, 1]) { const c = cyl(0.045, 0.045, 0.2, RS.black, tx + s * 0.3, 2.58, tz, tr, 12); c.rotation.x = s * 0.42; c.rotation.z = 0.2; box(0.02, 0.1, 0.02, RS.black, tx + s * 0.3, 2.68, tz, tr); }
    halo(tx, 2.5, tz, 0xfff2d0, 0.5, tr); }
  asset(tr, r, 'LT-01');
  // the two big Generals on the end wall, the Kenwood on the long one
  for (const [x, z, k, ry] of [[0.18, 1.25, 'AC-01', Math.PI / 2], [0.18, 7.2, 'AC-02', Math.PI / 2], [14.6, D - 0.18, 'AC-03', 0]]) { const u = box(1.0, 0.3, 0.22, M.white, x, 2.5, z, g, 0.04); u.rotation.y = ry; asset(u, r, k); acHalo(r, k, ry ? x + 0.3 : x, 2.45, ry ? z : z - 0.3, g); }
  people(r, g, seats);
}
function lightTiles(r, g, seed) {
  // 60-cm cream floor tiles with grey grout (the cafe floor's terrace and mosque)
  if (floorOfRoom(r)) return null;
  const t = tex(256, 256, (c, w, h) => { const q = rnd(seed); for (let y = 0; y < h; y += 64) for (let x = 0; x < w; x += 64) { const v = 222 + q() * 14; c.fillStyle = 'rgb(' + v + ',' + (v - 3) + ',' + (v - 8) + ')'; c.fillRect(x, y, 64, 64); }
    c.fillStyle = '#b9b5ad'; for (let i = 0; i <= w; i += 64) { c.fillRect(i - 1, 0, 2, h); c.fillRect(0, i - 1, w, 2); } }, [r.w / 2.4, r.d / 2.4]);
  const f = plane(r.w, r.d, new THREE.MeshStandardMaterial({map: t, roughness: 0.55}), r.w / 2, 0.006, r.d / 2, 0, g); f.rotation.x = -Math.PI / 2; f.castShadow = false;
  return f;
}
function buildMosque(r, g) {
  // nvr4 ch6 (23 Dec, and his video): white tiles ruled with broad black prayer lines, white panelled walls with
  // rounded corners, the great lattice window in its black frame, lit from behind, the red niche with its shelves,
  // the oak-framed door, two split ACs, patterned prayer mats, black folding chairs
  const W = r.w, D = r.d, wm = M.wall;
  wall(W, 0, D, 0, wm, g); wall(D, 0, D, Math.PI / 2, wm, g); wall(D, W, 0, -Math.PI / 2, wm, g);
  // the rounded corners at the back
  for (const s of [0, 1]) { const R0 = 0.9, c = new THREE.CylinderGeometry(R0, R0, H, 10, 1, true, s ? -Math.PI / 2 : 0, Math.PI / 2).scale(-1, 1, 1), nn = c.attributes.normal; for (let i = 0; i < nn.count; i++) nn.setXYZ(i, -nn.getX(i), 0, -nn.getZ(i));      // (turned inside out)
    const m = new THREE.Mesh(whiteOf(c), wm); m.position.set(s ? W - R0 - 0.06 : R0 + 0.06, H / 2, D - R0 - 0.06); m.receiveShadow = true; g.add(m); }
  for (let x = 1.9; x < W - 1.2; x += 1.2) box(0.006, H - 0.12, 0.004, RS.joint, x, H / 2, D - 0.063, g).castShadow = false; for (let z = 0.9; z < D - 1; z += 1.2) for (const s of [0, 1]) box(0.004, H - 0.12, 0.006, RS.joint, s ? W - 0.063 : 0.063, H / 2, z, g).castShadow = false;
  jali(2.3, 2.6, W * 0.52, 1.38, D - 0.08, Math.PI, g, 0.5); box(2.6, 0.12, 0.16, RS.skW, W * 0.52, 0.06, D - 0.12, g);
  for (let x = 1.35; x < W - 0.4; x += 1.3) box(0.13, 0.004, D - 0.5, RS.line || (RS.line = plainS(0x1c1d1f, 0.45)), x, 0.008, D / 2 - 0.05, g).castShadow = false;
  // the red niche with four shelves, the narrow red slot in the wall they pray towards, the door
  const red = RS.lacq; box(0.03, 1.5, 0.75, red, 0.075, 1.75, D * 0.72, g); for (const s of [-1, 1]) { box(0.13, 1.5, 0.02, red, 0.12, 1.75, D * 0.72 + s * 0.375, g); box(0.13, 0.02, 0.77, red, 0.12, 1.75 + s * 0.75, D * 0.72, g); }
  for (const y of [1.3, 1.65, 2.0]) box(0.12, 0.02, 0.73, red, 0.12, y, D * 0.72, g); const bk = [0x6b3b28, 0x33424a, 0x59604a, 0x7a6a55]; for (let i = 0; i < 9; i++) { const y = [1.31, 1.66, 2.01][i % 3], h = 0.12 + (i % 4) * 0.02; const b = new THREE.Mesh(CHK['bk' + i % 4] || (CHK['bk' + i % 4] = inked(new THREE.BoxGeometry(0.09, h, 0.028 + (i % 2) * 0.012), bk[i % 4])), RS.chair); b.position.set(0.12, y + h / 2, D * 0.72 - 0.25 + (i / 3 | 0) * 0.045 + (i % 3) * 0.12); g.add(b); }
  box(0.03, 2.1, 0.17, red, W - 0.075, 1.5, D * 0.6, g); box(0.03, 1.9, 0.17, red, 0.075, 1.4, D * 0.1, g);
  const dz = D * 0.42; box(0.05, 2.08, 0.86, RS.door || (RS.door = plainS(0x8f8f8c, 0.55)), 0.075, 1.04, dz, g); for (const s of [-1, 1]) box(0.1, 2.16, 0.07, RS.oakT, 0.1, 1.08, dz + s * 0.465, g); box(0.1, 0.07, 1.0, RS.oakT, 0.1, 2.13, dz, g); cyl(0.012, 0.012, 0.12, RS.steel, 0.14, 1.0, dz + 0.34, g, 6).rotation.x = Math.PI / 2; box(0.012, 0.08, 0.13, RS.skW, 0.066, 1.2, dz - 0.75, g);
  // prayer mats, laid across the lines, a head's end to the wall with the slot
  const matOf = (f, b, m) => new THREE.MeshStandardMaterial({roughness: 1, map: tex(192, 128, (c, w, h) => { c.fillStyle = b; c.fillRect(0, 0, w, h); const q = rnd(m); for (let i = 0; i < 260; i++) { const e = q() < 0.5, x = e ? q() * w : (q() < 0.5 ? q() * 20 : w - q() * 20), y = e ? (q() < 0.5 ? q() * 18 : h - q() * 18) : q() * h; c.fillStyle = ['#d9d3b8', '#8fae72', '#c7a95d'][i % 3]; c.beginPath(); c.arc(x, y, 1.6 + q() * 1.6, 0, 7); c.fill(); }
      c.fillStyle = f; c.fillRect(24, 22, w - 48, h - 44); c.strokeStyle = '#d9d3b8'; c.lineWidth = 2; c.strokeRect(24, 22, w - 48, h - 44); c.fillStyle = b; for (const s of [0, 1]) { c.beginPath(); c.moveTo(w - 24, s ? h - 22 : 22); c.lineTo(w - 24, h / 2); c.quadraticCurveTo(w - 46, s ? h - 34 : 34, w - 66, s ? h - 22 : 22); c.fill(); }
      for (let i = 0; i < 700; i++) { c.fillStyle = q() < 0.5 ? 'rgba(255,255,255,.05)' : 'rgba(0,0,0,.08)'; c.fillRect(q() * w, q() * h, 2, 1); } })});
  const mt = RS.mats || (RS.mats = [matOf('#3f8a34', '#22301f', 5), matOf('#5e6a3c', '#2e2f22', 9)]);
  for (const [x, z, k] of [[2.65, 3.0, 0], [2.65, 5.0, 1], [5.25, 4.1, 1]]) { const m = box(1.12, 0.012, 0.68, mt[k], x, 0.014, z, g); m.castShadow = false; }
  for (const [z, k] of [[D * 0.72 - 1.1, 'AC-01'], [D * 0.27, 'AC-02']]) { const u = box(0.22, 0.3, 1.0, M.white, 0.18, 2.5, z, g, 0.04); asset(u, r, k); acHalo(r, k, 0.45, 2.45, z, g); }
  if (!CHK.fold) { const L = [inked(moved(pad(0.36, 0.035, 0.34, 4, 4, 0.5), 0, 0.445, 0), 0x202124), inked(moved(pad(0.36, 0.03, 0.17, 4, 3, 0.4, (X, Y, Z, u) => [X, Y + 0.02 * u * u, Z]), 0, 0.76, 0.2, Math.PI / 2 - 0.15), 0x202124)];
    for (const s of [-1, 1]) L.push(inked(tube([[s * 0.19, 0.84, 0.22], [s * 0.19, 0.44, 0.12], [s * 0.19, 0.01, -0.2]], 0.01, 8, 6), 0x2b2c2e), inked(tube([[s * 0.165, 0.43, -0.12], [s * 0.165, 0.01, 0.2]], 0.01, 3, 6), 0x2b2c2e)); L.push(inked(new THREE.CylinderGeometry(0.009, 0.009, 0.38, 6).rotateZ(Math.PI / 2).translate(0, 0.015, -0.2), 0x2b2c2e), inked(new THREE.CylinderGeometry(0.009, 0.009, 0.33, 6).rotateZ(Math.PI / 2).translate(0, 0.015, 0.2), 0x2b2c2e)); CHK.fold = mergeGeometries(L, false); }
  for (let i = 0; i < 3; i++) { const m = new THREE.Mesh(CHK.fold, RS.chair); m.position.set(0.55 + (i % 2) * 0.12, 0, 0.45 + i * 0.5); m.rotation.y = -Math.PI / 2 + (i - 1) * 0.25; m.castShadow = m.receiveShadow = true; g.add(m); }
  downlights(r, g, 8, 4, 'LT-01');
  people(r, g, [[1.5, 1.5, false], [3.5, 1.5, false], [5.5, 1.5, false], [2.5, 3.0, false]]);
}

function buildPantry(r, g) {
  wall(r.w, 0, r.d, 0, M.wall, g); wall(r.d, 0, r.d, Math.PI / 2, M.wall, g); glassWall(r.w, 0, 0, 0, g, 0.4, 1.4);
  // (23 Dec: the cabinets' doors, their steel pulls and the dark kick, the sink with its tap, a tiled strip between)
  const grey = new THREE.MeshStandardMaterial({color: 0x9aa3ab, roughness: 0.42}), LK = r.w - 1.2, nk = Math.round(LK / 0.5), xk = r.w / 2 + 0.3;
  box(LK, 0.78, 0.6, grey, xk, 0.49, r.d - 0.36, g); box(LK, 0.1, 0.54, RS.skD, xk, 0.05, r.d - 0.33, g); box(LK + 0.02, 0.035, 0.65, RS.black, xk, 0.898, r.d - 0.375, g);
  box(LK, 0.8, 0.34, grey, xk, 2.2, r.d - 0.23, g); plane(LK, 0.88, RS.skW, xk, 1.36, r.d - 0.064, Math.PI, g);
  for (let i = 0; i <= nk; i++) { const X = xk - LK / 2 + i * LK / nk; box(0.006, 0.78, 0.005, RS.black, X, 0.49, r.d - 0.661, g).castShadow = false; box(0.006, 0.8, 0.005, RS.black, X, 2.2, r.d - 0.401, g).castShadow = false;
    if (i < nk) { const px = X + (i % 2 ? 0.05 : LK / nk - 0.05); box(0.012, 0.13, 0.018, RS.steel, px, 0.76, r.d - 0.67, g); box(0.012, 0.13, 0.018, RS.steel, px, 1.9, r.d - 0.41, g); } }
  box(0.52, 0.006, 0.4, RS.steel, xk - 1.1, 0.918, r.d - 0.36, g); box(0.44, 0.004, 0.32, RS.skD, xk - 1.1, 0.923, r.d - 0.36, g); g.add(new THREE.Mesh(tube([[xk - 1.1, 0.9, r.d - 0.13], [xk - 1.1, 1.14, r.d - 0.13], [xk - 1.1, 1.2, r.d - 0.2], [xk - 1.1, 1.14, r.d - 0.28]], 0.011, 14, 6), RS.steel));
  const kt = new THREE.Group(); g.add(kt); cyl(0.12, 0.12, 0.35, M.chrome, r.w / 2, 1.1, r.d - 0.35, kt); box(0.5, 0.3, 0.38, M.black, r.w / 2 + 1.0, 1.07, r.d - 0.35, kt);
  asset(kt, r, 'KT-01'); halo(r.w / 2 + 0.5, 1.2, r.d - 0.6, 0xfff6e0, 0.5, g);
  const fr = box(0.7, 1.8, 0.65, M.black, 0.45, 0.9, r.d - 0.45, g); asset(fr, r, 'FR-01'); halo(0.8, 1.2, r.d - 0.45, 0xfff6e0, 0.5, g);
  box(0.9, 2.1, 0.05, RS.oakT, 1.6, 1.05, 0.1, g); box(0.02, 0.1, 0.02, RS.steel, 1.95, 1.02, 0.14, g);
  downlights(r, g, 4, 2, 'LT-01'); people(r, g, [[r.w / 2, r.d - 1.2, false], [2.0, 1.6, false]]);
}
function buildGaming(r, g) {
  // 5 Dec, his cafe-floor video: the open roof terrace -- the pool table
  // under its navy cover and the foosball table under an orange one, tiered
  // concrete seating along the back with orange cushions and navy pillows,
  // palms and grasses in the planter on top, a black steel pergola, white
  // tiles, low parapet walls
  const lt = new THREE.Group(); g.add(lt);
  lightTiles(r, g, 947);
  const navy = new THREE.MeshStandardMaterial({color: 0x232c45, roughness: 1}), orangeCloth = new THREE.MeshStandardMaterial({color: 0xd4561f, roughness: 1});
  // 14 Dec (nvr4 ch12, the door Shamroze ringed): the snooker table stands before the tall grey
  // wall on the garden side, palms in planters along it, and in it the fire-exit door (CAFE_FS)
  // Corrected the same day (his ring on the 3D, "yahan banegi"; the camera looks west, the cafe on
  // its right): the grey wall is the WEST one, the door about halfway along it, the table before it
  const pool = new THREE.Group(); g.add(pool); pool.position.set(2.3, 0, 4.0); pool.rotation.y = Math.PI / 2;
  { const FW = 3.0, d0 = CAFE_FS.zt + 0.15 - r.z, DW = 0.95, steel = new THREE.MeshStandardMaterial({color: 0x9aa0a4, roughness: 0.5, metalness: 0.35});
    const greyR = is141 ? new THREE.MeshStandardMaterial({color: 0xa4a6a5, roughness: 0.92}) : RS.cement, zc = d0 + DW / 2;
    wall(r.d - d0 - DW, 0, r.d, Math.PI / 2, greyR, g, FW); wall(d0, 0, d0, Math.PI / 2, greyR, g, FW);
    box(0.12, FW - 2.15, DW, greyR, 0, (FW + 2.15) / 2, zc, g);
    box(0.05, 2.12, DW - 0.03, steel, 0.03, 1.06, zc, g);                                // the steel door, shut
    box(0.06, 0.05, DW * 0.72, M.chrome, 0.09, 1.0, zc, g);                              // its push bar
    const sign = tex(192, 64, (c, cw, ch) => { c.fillStyle = '#12a150'; c.fillRect(0, 0, cw, ch);
      c.fillStyle = '#fff'; c.font = 'bold 40px Arial'; c.textAlign = 'center'; c.textBaseline = 'middle'; c.fillText('EXIT', cw / 2, ch / 2 + 2); }, [-1, 1]);
    box(0.05, 0.18, 0.5, new THREE.MeshBasicMaterial({color: 0x12a150}), 0.08, 2.4, zc, g);
    plane(0.48, 0.16, new THREE.MeshBasicMaterial({map: sign}), 0.11, 2.4, zc, Math.PI / 2, g);
    for (const pz of [1.0, 2.7, 4.2, d0 + DW + 1.0, d0 + DW + 2.5]) { box(0.5, 0.5, 1.3, greyR, 0.36, 0.25, pz, g);
      for (let i = 0; i < 3; i++) green(['palm', 'strap', 'cane'][(i + Math.round(pz)) % 3], 0.36, 0.48, pz + (i - 1) * 0.4, [1.15, 1.2, 1.3][(i + Math.round(pz)) % 3], i + Math.round(pz * 3), g); } }
  // (14 Dec, ch08 and ch12 by day: the covers are off -- green baize in a dark wood frame, and the
  // foosball table a bright blue cabinet on four legs, its rods across)
  const dkWood = new THREE.MeshStandardMaterial({color: 0x3b2619, roughness: 0.6}), baize = new THREE.MeshStandardMaterial({color: 0x1f7a3c, roughness: 0.95});
  box(2.75, 0.16, 1.55, dkWood, 0, 0.72, 0, pool, 0.03); box(2.45, 0.02, 1.25, baize, 0, 0.81, 0, pool);
  for (const s of [-1, 1]) { box(2.75, 0.06, 0.15, dkWood, 0, 0.83, s * 0.7, pool); box(0.15, 0.06, 1.25, dkWood, s * 1.3, 0.83, 0, pool); }
  for (const [lx, lz] of [[-1.15, -0.6], [1.15, -0.6], [-1.15, 0.6], [1.15, 0.6]]) cyl(0.09, 0.07, 0.64, dkWood, lx, 0.32, lz, pool);
  const fz = new THREE.Group(); g.add(fz); fz.position.set(r.w * 0.76, 0, r.d * 0.3);
  const fBlue = new THREE.MeshStandardMaterial({color: 0x2f62c8, roughness: 0.5});
  box(1.2, 0.28, 0.72, fBlue, 0, 0.76, 0, fz, 0.02); box(1.08, 0.02, 0.62, baize, 0, 0.66, 0, fz);
  for (const lx of [-0.52, 0.52]) for (const lz of [-0.28, 0.28]) box(0.08, 0.62, 0.08, fBlue, lx, 0.31, lz, fz);
  for (let i = 0; i < 8; i++) { const x = -0.47 + i * 0.134, rod = cyl(0.009, 0.009, 1.0, M.chrome, x, 0.86, 0, fz, 6); rod.rotation.x = Math.PI / 2;
    cyl(0.018, 0.018, 0.1, M.black, x, 0.86, i % 2 ? 0.55 : -0.55, fz, 8).rotation.x = Math.PI / 2; }
  // the tiers along the back: two seats high, the planter on top
  const conc = is141 ? new THREE.MeshStandardMaterial({color: 0xd6d3cc, roughness: 0.9}) : RS.cement;
  for (let k = 0; k < 3; k++) box(r.w - 0.8, 0.42 * (k + 1), 0.55, conc, r.w / 2, 0.21 * (k + 1), r.d - 1.375 + k * 0.55, g);
  for (let k = 0; k < 2; k++) for (let i = 0; i < Math.floor((r.w - 1.2) / 1.1); i++) { const x = 0.95 + i * 1.1, z = r.d - 1.4 + k * 0.55, y = 0.42 * (k + 1);
    cushion(0.62, 0.09, 0.46, 0xcf6a26, x, y + 0.05, z, 0, (i * 7 % 5 - 2) * 0.03, g); cushion(0.36, 0.1, 0.36, 0x232c45, x + (i % 2 ? 0.14 : -0.12), y + 0.27, z + 0.17, Math.PI / 2 - 0.3, 0, g); }
  box(r.w - 0.8, 0.06, 0.5, M.soil, r.w / 2, 1.29, r.d - 0.275, g);
  for (let i = 0; i < 12; i++) green(['palm', 'strap', 'cane', 'fern'][i % 4], 0.6 + i * (r.w - 1.2) / 11, 1.31, r.d - 0.3, [1.05, 1.1, 1.2, 1.1][i % 4], i, g);
  for (let i = 0; i < 6; i++) { halo(0.8 + i * (r.w - 1.6) / 5, 1.4, r.d - 0.6, 0xfff2d0, 0.35, lt); }
  // (14 Dec: no back or east wall -- the camera sees the cafe's glass straight past the tiers, and the
  // walk goes on through the open floor (OPEN2): a wall drawn there was walked through)
  // the black steel pergola: posts and the beams of its screen roof
  for (const [px, pz] of [[0.4, 0.4], [r.w - 0.4, 0.4], [0.4, r.d - 1.8], [r.w - 0.4, r.d - 1.8]]) box(0.1, H, 0.1, M.black, px, H / 2, pz, g);
  for (let i = 0; i < 7; i++) box(r.w - 0.6, 0.05, 0.06, M.black, r.w / 2, H - 0.03, 0.4 + i * (r.d - 2.2) / 6, g);
  for (const px of [0.4, r.w - 0.4]) box(0.1, 0.1, r.d - 2.1, M.black, px, H - 0.05, (r.d - 1.4) / 2, g);
  // the laser-cut screen over the front half of the pergola (the video, @24 s)
  const cut = tex(256, 256, (c, w, h) => { c.fillStyle = '#1e2126'; c.fillRect(0, 0, w, h); c.globalCompositeOperation = 'destination-out';
    for (let y = 0; y < h; y += 32) for (let x = 0; x < w; x += 32) { c.beginPath(); c.ellipse(x + 16, y + 16, 15, 10,(x + y) % 64 ? 0.8 : -0.8, 0, Math.PI * 2); c.fill(); } }, [(r.w - 0.8) / 1.2, (r.d - 2.2) / 2.4]);
  const scr = plane(r.w - 0.8, (r.d - 2.2) / 2, new THREE.MeshStandardMaterial({map: cut, transparent: true, opacity: 0.55, alphaTest: 0.3, depthWrite: false, side: THREE.DoubleSide, roughness: 0.7}), r.w / 2, H - 0.07, 0.4 + (r.d - 2.2) / 4, 0, g);
  scr.rotation.x = Math.PI / 2; scr.castShadow = true;
  asset(lt, r, 'LT-01');
  people(r, g, [[pool.position.x + 0.4, pool.position.z + 1.4, false], [1.5, r.d - 1.35, true], [2.6, r.d - 1.35, true], [r.w * 0.76, r.d * 0.3 + 0.8, false]]);
}
function buildCommons(r, g) {
  // the first floor's open commons (nvr1 ch18/21; 5 Dec, his videos): a light
  // terrazzo floor; the back wall of blue-and-white patterned tiles with an
  // orange band, a long built-in bench with an orange cushion and navy
  // pillows, light timber tables with orange and navy shell chairs, white
  // planters; the glass rail with its black top rail; a beige fabric canopy
  // on a black steel frame, a laser-cut screen along its front edge
  const tz = tex(256, 256, (c, w, h) => { c.fillStyle = '#d9d6cf'; c.fillRect(0, 0, w, h); const q = rnd(992);
    for (let i = 0; i < 2600; i++) { const v = 150 + q() * 90; c.fillStyle = 'rgb(' + v + ',' + (v - 4) + ',' + (v - 10) + ')'; c.fillRect(q() * w, q() * h, 2, 2); } }, [r.w / 2, r.d / 2]);
  const fl = plane(r.w, r.d, new THREE.MeshStandardMaterial({map: tz, roughness: 0.7, color: is141 ? 0xffffff : 0xcfc5b8}), r.w / 2, 0.006, r.d / 2, 0, g); fl.rotation.x = -Math.PI / 2; fl.castShadow = false;
  glassWall(r.w, 0, 0, 0, g); const rail = g.children[g.children.length - 1]; rail.scale.y = 0.38;
  box(r.w, 0.05, 0.06, M.black, r.w / 2, H * 0.38, 0, g);
  wall(r.w, 0, r.d, 0, M.wall, g);
  const tw = r.w - 1.7; if (!is141) { tileSheet(tw - 0.9, 2.4, tw / 2 + 0.25, 1.2, r.d - 0.064, Math.PI, g); for (const [w, x] of [[0.6, 0.4], [0.3, tw - 0.05]]) box(w, 2.4, 0.02, RS.coral, x, 1.2, r.d - 0.07, g); }
  else { const tiles = tex(512, 256, (c, w, h) => { const q = rnd(57), t = 32, blues = ['#1f4f9e', '#2e64b8', '#9db8d9', '#e6eef7', '#3a5fa0', '#c9d8ea'];
    for (let y = 0; y < h; y += t) for (let x = 0; x < w; x += t) {
      if (x < 2 * t || x >= w - t) { c.fillStyle = '#d4532c'; c.fillRect(x, y, t, t); c.strokeStyle = '#b8431f'; c.strokeRect(x + 0.5, y + 0.5, t - 1, t - 1); continue; }
      const b = blues[Math.floor(q() * blues.length)]; c.fillStyle = b; c.fillRect(x, y, t, t);
      c.strokeStyle = b === '#e6eef7' || b === '#c9d8ea' ? '#3a5fa0' : '#e9f0f8'; c.lineWidth = 1.5;
      for (let k = 0; k < 4; k++) { c.beginPath(); c.arc(x + t / 2 + (k % 2 ? 6 : -6), y + t / 2 + (k > 1 ? 6 : -6), 6, 0, Math.PI * 2); c.stroke(); }
      c.strokeStyle = '#ffffff22'; c.strokeRect(x + 0.5, y + 0.5, t - 1, t - 1); } });
  plane(tw, 2.4, new THREE.MeshStandardMaterial({map: tiles, roughness: 0.5}), tw / 2 + 0.1, 1.2, r.d - 0.065, Math.PI, g); }
  // the built-in bench along the tiles
  const cush = new THREE.MeshStandardMaterial({color: 0xc9692e, roughness: 0.9}), navy = new THREE.MeshStandardMaterial({color: 0x1e2a48, roughness: 0.95});
  box(tw - 0.2, 0.4, 0.5, M.white, tw / 2 + 0.1, 0.2, r.d - 0.32, g, 0.02); box(tw - 0.25, 0.07, 0.46, cush, tw / 2 + 0.1, 0.435, r.d - 0.33, g, 0.03);
  const seats = [];
  for (let i = 0; i < Math.floor((tw - 0.4) / 0.85); i++) { const x = 0.55 + i * 0.85; cushion(0.4, 0.12, 0.4, 0x1e2a48, x, 0.66, r.d - 0.17, Math.PI / 2 - 0.25, 0, g); seats.push([x, r.d - 0.4, true]); }
  // the planter on the ledge to the right of the tiles, plants on it
  box(1.5, 0.6, 0.55, M.white, r.w - 0.85, 0.3, r.d - 0.33, g, 0.02); box(1.4, 0.02, 0.45, M.soil, r.w - 0.85, 0.61, r.d - 0.33, g);
  for (let i = 0; i < 4; i++) green(['palm', 'fern', 'cane', 'fern'][i], r.w - 1.4 + i * 0.37, 0.62, r.d - 0.33, 0.95, i, g);
  // the tables along the bench, and a square one by the rail
  const cols = [0xd96a28, 0x26355e];
  for (let k = 0; k < 3; k++) { const x = 0.95 + k * (tw - 1.0) / 2;
    cafeTable(x, r.d - 1.05, 1.3, 0.7, g);
    for (const dx of [-0.35, 0.35]) shellChair(x + dx, r.d - 1.7, 0, cols[(k + (dx > 0)) % 2], g); }
  box(0.75, 0.032, 0.75, RS.oakT, 1.4, 0.754, 1.5, g); box(0.07, 0.72, 0.07, RS.black, 1.4, 0.375, 1.5, g); box(0.5, 0.014, 0.5, RS.black, 1.4, 0.008, 1.5, g); box(0.4, 0.014, 0.4, RS.black, 1.4, 0.73, 1.5, g);
  for (const [dx, dz, ry, c] of [[0, -0.6, 0, 0x26355e], [0, 0.6, Math.PI, 0xe0742f], [-0.6, 0, Math.PI / 2, 0xe0742f], [0.6, 0, -Math.PI / 2, 0xe0742f]]) shellChair(1.4 + dx, 1.5 + dz, ry, c, g);
  bushes(r.w - 1.3, 0.2, 1.1, 0.5, g, 4); bushes(0.1, 0.2, 0.6, 0.5, g, 3);
  // the canopy: beige fabric (half see-through from above) on a black frame
  const fab = plane(r.w, r.d, new THREE.MeshStandardMaterial({color: 0xd8c8a6, roughness: 1, transparent: true, opacity: 0.22, depthWrite: false, side: THREE.DoubleSide}), r.w / 2, H - 0.04, r.d / 2, 0, g);
  fab.rotation.x = Math.PI / 2; fab.castShadow = false;
  for (let i = 0; i <= 2; i++) box(r.w, 0.05, 0.05, M.black, r.w / 2, H - 0.06, i * r.d / 2, g);
  for (let i = 0; i <= 3; i++) box(0.05, 0.05, r.d, M.black, i * r.w / 3, H - 0.06, r.d / 2, g);
  for (const px of [0.05, r.w - 0.05]) box(0.06, H, 0.06, M.black, px, H / 2, 0.08, g);
  const cut = tex(256, 256, (c, w, h) => { c.fillStyle = '#1b1e22'; c.fillRect(0, 0, w, h); c.globalCompositeOperation = 'destination-out'; const q = rnd(61);
    for (let i = 0; i < 70; i++) { c.beginPath(); c.arc(q() * w, q() * h, 4 + q() * 10, 0, Math.PI * 2); c.lineWidth = 3; c.stroke(); c.beginPath(); c.arc(q() * w, q() * h, 3 + q() * 5, 0, Math.PI * 2); c.fill(); } }, [2, 1]);
  // (the screen hangs at the canopy's open corner, as in the video at 21 s)
  plane(1.8, 0.9, new THREE.MeshStandardMaterial({map: cut, transparent: true, alphaTest: 0.4, side: THREE.DoubleSide, roughness: 0.6}), r.w - 0.03, H - 0.5, 0.95, -Math.PI / 2, g).castShadow = false;
  const lt = new THREE.Group(); g.add(lt);
  for (let i = 0; i < 4; i++) halo(0.9 + i * (r.w - 1.8) / 3, H - 0.25, r.d / 2, 0xfff2d0, 0.45, lt);
  asset(lt, r, 'LT-01');
  people(r, g, seats.slice(0, 2).concat([[1.4, 0.9, true], [0.95 - 0.35, r.d - 1.7, true], [r.w * 0.6, 1.0, false]]));
}
function buildDataCentre(r, g) {
  wall(r.w, 0, r.d, 0, M.wall, g); wall(r.d, 0, r.d, Math.PI / 2, M.wall, g); wall(r.d, r.w, 0, -Math.PI / 2, M.wall, g);
  glassWall(r.d - 0.4, r.w * 0.55, r.d - 0.2, Math.PI / 2 + Math.PI, g);
  const racks = new THREE.Group(); g.add(racks);
  for (let i = 0; i < 4; i++) { box(0.6, 2.0, 1.0, M.black, 0.5 + i * 0.7, 1.0, r.d - 0.7, racks); for (let k = 0; k < 6; k++) box(0.5, 0.02, 0.01, new THREE.MeshBasicMaterial({color: k % 2 ? 0x22c55e : 0x3b82f6}), 0.5 + i * 0.7, 0.4 + k * 0.28, r.d - 1.21, racks); }
  asset(racks, r, 'SR-01'); halo(1.5, 1.4, r.d - 1.4, 0xbfe3ff, 0.9, g);
  const ac = box(0.7, 1.8, 0.6, M.white, 0.4, 0.9, 0.6, g, 0.04); asset(ac, r, 'AC-01'); acHalo(r, 'AC-01', 0.8, 1.3, 0.6, g);
  const desk = new THREE.Group(); g.add(desk);
  box(0.7, 0.04, 2.4, M.white, r.w - 0.5, 0.75, 1.6, desk); for (let i = 0; i < 3; i++) box(0.03, 0.3, 0.5, M.black, r.w - 0.75, 1.0, 0.8 + i * 0.75, desk);
  asset(desk, r, 'PC-01');
  for (let i = 0; i < 2; i++) officeChair(r.w - 1.2, 1.0 + i * 1.2, -Math.PI / 2, g, M.black, M.black);
  people(r, g, [[r.w - 1.2, 1.0, true], [r.w - 1.2, 2.2, true]]);
}
function buildLounge(r, g) {
  // the first floor lobby: timber-look floor, brown armchairs with green bolsters, a glass table, the slatted wall
  // (14 Dec, his photos: the lounge's platform is a light beige laminate)

  wall(r.w, 0, r.d, 0, M.wall, g); wall(r.d, r.w, 0, -Math.PI / 2, M.wall, g);
  box(1.0, H, 0.03, RS.slat, 1.2, H / 2, r.d - 0.075, g);
  // 14 Dec, his photos 27-30, 66-71: the bolsters are mustard yellow, not lime
  // 1 Dec: each armchair a seat for people() (back on -z), so its sitter faces out of it
  for (const [ax, az, ry] of [[3.2, 1.6, 0.4], [4.2, 1.4, -0.2], [3.4, 3.0, Math.PI - 0.3], [4.8, 2.8, Math.PI + 0.4]]) tubChair(ax, az, ry, g);
  // (24 Dec, the same photos: the table's veined brown stone on its steel cube, a tissue box; the platform's oak edge; the raft of dark wood slats over it)
  if (is141) { box(0.92, 0.035, 0.6, RS.lightplank, 3.9, 0.418, 2.2, g); cubeFrame(3.9, 2.2, 0.86, 0.4, 0.54, 0.022, RS.steel, g); }
  else { box(0.8, 0.032, 0.62, redMarble(), 3.95, 0.436, 2.2, g); cubeFrame(3.95, 2.2, 0.74, 0.42, 0.56, 0.022, RS.steel, g); tissues(4.0, 0.452, 2.25, 0.4, g);
    box(r.w, 0.035, 0.035, RS.slat, r.w / 2, 0.0175, -0.018, g).castShadow = false; box(0.035, 0.035, r.d, RS.slat, -0.018, 0.0175, r.d / 2, g).castShadow = false;
    const sl = RS.raft || (RS.raft = new THREE.MeshStandardMaterial({roughness: 0.8, map: tex(256, 256, (c, w, h) => { const q = rnd(977); c.fillStyle = '#160d09'; c.fillRect(0, 0, w, h);
      for (let i = 0; i < 16; i++) { const v = 0.8 + 0.35 * q(), gr = c.createLinearGradient(0, i * 16, 0, i * 16 + 12); gr.addColorStop(0, 'rgb(' + [48, 24, 17].map(k => Math.round(k * v)) + ')'); gr.addColorStop(0.5, 'rgb(' + [104, 56, 40].map(k => Math.round(k * v)) + ')'); gr.addColorStop(1, 'rgb(' + [50, 26, 18].map(k => Math.round(k * v)) + ')');
        c.fillStyle = gr; c.fillRect(0, i * 16 + 1, w, 12); for (let k = 0; k < 26; k++) { c.fillStyle = 'rgba(20,8,4,.18)'; c.fillRect(q() * w, i * 16 + 2 + q() * 10, 14 + q() * 40, 1); } } }, [(r.w - 1.2) / 0.9, (r.d - 0.7) / 0.9])}));
    const rf = plane(r.w - 1.2, r.d - 0.7, sl, r.w / 2 + 0.4, H - 0.05, r.d / 2, 0, g); rf.rotation.x = Math.PI / 2; rf.receiveShadow = false; rf.userData.noAO = true; }
  const u = box(1.0, 0.3, 0.22, M.white, r.w - 2.0, 2.6, r.d - 0.15, g, 0.04); asset(u, r, 'AC-01'); acHalo(r, 'AC-01', r.w - 2.0, 2.6, r.d - 0.45, g);
  downlights(r, g, 6, 3, 'LT-01'); people(r, g, [[3.2, 1.6, true], [4.2, 1.4, true], [1.6, 1.2, false]]);
}
function turfMat(w, d) {
  if (!is141) return RS.turf;
  // artificial grass, a little lighter at the blade tips
  const t = tex(256, 256, (c, W, Hh) => { c.fillStyle = '#2f6e25'; c.fillRect(0, 0, W, Hh); const q = rnd(137);
    for (let i = 0; i < 6000; i++) { c.strokeStyle = 'rgba(' + (38 + q() * 34) + ',' + (100 + q() * 46) + ',' + (30 + q() * 22) + ',.7)'; c.beginPath(); const x = q() * W, y = q() * Hh; c.moveTo(x, y); c.lineTo(x + (q() - 0.5) * 2, y - 3 - q() * 3); c.stroke(); } }, [w / 1.2, d / 1.2]);
  return new THREE.MeshStandardMaterial({map: t, roughness: 1});
}
function buildInverter(r, g) {
  // 5 Dec, his cafe-floor video: the solar plant's room -- two big white
  // string inverters on the wall with their small displays, black cable
  // runs down to the battery cabinets with green lamps, an exhaust fan
  const f = plane(r.w, r.d, M.concrete, r.w / 2, 0.004, r.d / 2, 0, g); f.rotation.x = -Math.PI / 2; f.castShadow = false;
  const wm = new THREE.MeshStandardMaterial({color: 0xe8e6e1, roughness: 0.9});
  wall(r.w, 0, r.d, 0, wm, g); wall(r.d, 0, r.d, Math.PI / 2, wm, g); wall(r.d, r.w, 0, -Math.PI / 2, wm, g);
  const inv = new THREE.Group(); g.add(inv);
  for (let i = 0; i < 2; i++) { const x = 1.1 + i * 1.4;
    box(0.9, 1.0, 0.28, new THREE.MeshStandardMaterial({color: 0xe9eaec, roughness: 0.5}), x, 1.55, r.d - 0.2, inv, 0.03);
    box(0.22, 0.08, 0.02, M.black, x + 0.15, 1.45, r.d - 0.345, inv, 0.01); box(0.03, 0.03, 0.01, new THREE.MeshBasicMaterial({color: 0x22c55e}), x + 0.06, 1.45, r.d - 0.36, inv);
    for (let k = 0; k < 4; k++) cyl(0.012, 0.012, 1.05, M.black, x - 0.3 + k * 0.05, 0.55, r.d - 0.12, inv, 6); }
  asset(inv, r, 'INV-01');
  const bt = new THREE.Group(); g.add(bt);
  for (let i = 0; i < 2; i++) { const z = 0.6 + i * 0.75; box(0.5, 1.5, 0.65, new THREE.MeshStandardMaterial({color: 0xd5d8dc, roughness: 0.5}), 0.3, 0.75, z, bt, 0.02);
    for (let k = 0; k < 4; k++) box(0.01, 0.025, 0.04, new THREE.MeshBasicMaterial({color: 0x22c55e}), 0.555, 1.2 - k * 0.12, z - 0.2, bt); }
  asset(bt, r, 'BT-01'); halo(0.7, 1.0, 1.0, 0x86efac, 0.5, g);
  const fan = new THREE.Group(); g.add(fan);
  const ring = new THREE.Mesh(new THREE.CircleGeometry(0.22, 24), M.dark); ring.rotation.y = -Math.PI / 2; ring.position.set(r.w - 0.07, 2.3, r.d * 0.4); fan.add(ring);
  box(0.02, 0.5, 0.5, new THREE.MeshStandardMaterial({color: 0xb08a5a}), r.w - 0.06, 2.3, r.d * 0.4, fan);
  asset(fan, r, 'FN-01');
  downlights(r, g, 1, 1, 'LT-01'); people(r, g, [[r.w / 2, 1.4, false]]);
}
function buildCafeStairs(r, g) {
  // 5 Dec, his cafe-floor video (0-18 s): the stair up from the first floor --
  // oak treads on white risers, a black steel rail with glass, the landing's
  // window and its plaster wall with an oak shelf, a red patchwork picture, a
  // blue vase of dry branches, an extinguisher. Drawn as a U going down: the
  // top at the front, the landing half a floor below, the first floor under it.
  const fl = g.children.find(o => o.userData.room === r.name);
  if (fl) { fl.scale.y = 1.1 / r.d; fl.position.z = 0.55; }          // the floor only where the stair starts
  const run = 0.27, rise = 0.18, n = 10, z0 = 1.1, zl = z0 + n * run;
  // 13 Dec: the flights are woodU's (the same U as the H Stairs, his
  // "wese bnao same"), from the first floor (y -LEVEL here) up to this floor;
  // the first floor draws the same U as its piece 'cafeU', walked up in sight
  woodU(g, Object.assign(cafePlan(r), {y0: -LEVEL}));
  // the stairwell's walls, from the first floor up to the cafe floor's ceiling
  const plaster = tex(256, 256, (c, w, h) => { c.fillStyle = '#d6d9d8'; c.fillRect(0, 0, w, h); const q = rnd(311);
    for (let i = 0; i < 900; i++) { const v = 196 + q() * 50; c.fillStyle = 'rgba(' + v + ',' + v + ',' + (v + 3) + ',.55)'; c.beginPath(); c.arc(q() * w, q() * h, 2 + q() * 7, 0, Math.PI * 2); c.fill(); } }, [r.w / 1.5, (H + 3.6) / 1.5]);
  const wm = new THREE.MeshStandardMaterial({color: 0xeeece7, roughness: 0.9});
  // (they cast no shadow: the sun would throw them across the cafe's gate)
  // 10 Dec (walk mode): the top step's landing (local z 0 .. z0) opens on the
  // side toward the terrace -- an estimate; before, the stairwell was closed on
  // three sides with the building's edge in front, and the figure arriving on
  // the cafe floor could not get out of it
  for (const w of [wall(r.w, 0, r.d, 0, new THREE.MeshStandardMaterial({map: plaster, roughness: 0.95}), g, H + 3.6),
    wall(r.d - z0, 0, r.d, Math.PI / 2, wm, g, H + 3.6), wall(r.d, r.w, 0, -Math.PI / 2, wm, g, H + 3.6)]) { w.position.y = -3.6; w.children[0].castShadow = false; }
  // (13 Dec: over this floor they stand H, not H + 3.6 -- the walk's camera took them for 6.5 m
  // walls and came down onto the figure's head on the top landing)
  if (segRec) for (const s of segRec.slice(-3)) s.h = H;
  box(0.12, 3.6, z0, wm, 0, -1.8, z0 / 2, g).castShadow = false;                   // the doorway's wall below the cafe floor
  box(0.12, H - 2.15, z0, wm, 0, (H + 2.15) / 2, z0 / 2, g).castShadow = false;    // and over the doorway
  // on the landing: the shelf and the picture, the vase, the extinguisher, the window
  const yl = -n * rise;
  box(1.0, 0.04, 0.2, M.oak, 1.0, yl + 1.25, r.d - 0.16, g);
  const art = tex(128, 128, (c, w, h) => { const q = rnd(23); for (let y = 0; y < h; y += 16) for (let x = 0; x < w; x += 16) { const v = q(); c.fillStyle = v < 0.08 ? '#3c5fa8' : v < 0.5 ? '#c8452f' : v < 0.8 ? '#d9653a' : '#a83224'; c.fillRect(x, y, 16, 16); } });
  plane(0.55, 0.5, new THREE.MeshStandardMaterial({map: art, roughness: 0.8}), 1.0, yl + 1.55, r.d - 0.065, Math.PI, g);
  cyl(0.13, 0.09, 0.55, new THREE.MeshStandardMaterial({color: 0x3b5fa3, roughness: 0.6}), r.w - 0.35, yl + 0.275, r.d - 0.3, g, 16);
  const twig = new THREE.MeshStandardMaterial({color: 0xcdb79a, roughness: 0.9}), q = rnd(37);
  for (let i = 0; i < 6; i++) { const b = cyl(0.008, 0.012, 0.7, twig, r.w - 0.35, yl + 0.85, r.d - 0.3, g, 5); b.rotation.set((q() - 0.5) * 0.7, 0, (q() - 0.5) * 0.7); }
  cyl(0.075, 0.075, 0.48, new THREE.MeshStandardMaterial({color: 0xc81e1e, roughness: 0.5}), 0.3, yl + 0.26, r.d - 0.25, g, 14);
  plane(1.2, 1.3, new THREE.MeshStandardMaterial({color: 0xcfe6f2, emissive: 0xbfdcec, emissiveIntensity: 0.35, roughness: 0.2}), r.w - 0.065, yl + 1.5, (zl + r.d) / 2, -Math.PI / 2, g);
  for (const dz of [-0.62, 0, 0.62]) box(0.03, 1.32, 0.04, M.dark, r.w - 0.07, yl + 1.5, (zl + r.d) / 2 + dz, g);
  for (const dy of [-0.66, 0, 0.66]) box(0.03, 0.04, 1.28, M.dark, r.w - 0.07, yl + 1.5 + dy, (zl + r.d) / 2, g);
  const lt = new THREE.Group(); g.add(lt); halo(0.8, 2.6, 0.55, 0xfff2d0, 0.5, lt); halo(r.w / 2, yl + 2.4, (zl + r.d) / 2, 0xfff2d0, 0.5, lt); halo(r.w / 2, -3.6 + 2.4, 0.8, 0xfff2d0, 0.4, lt);
  asset(lt, r, 'LT-01');
  people(r, g, [[0.75, 0.55, false]]);
}
function buildShoeRack(r, g) {
  // 5 Dec, his cafe-floor video (31 s, 66-69 s): the shoe rack by the mosque --
  // a honeycomb of terracotta pipes, orange outside and blue inside, in a navy
  // recess; a low oak bench in front of it, shoes on the tiles
  lightTiles(r, g, 707);
  const wm = new THREE.MeshStandardMaterial({color: 0xeceae4, roughness: 0.85}), navy = new THREE.MeshStandardMaterial({color: 0x1f2d55, roughness: 0.85});
  wall(r.w, 0, r.d, 0, wm, g); wall(r.d, 0, r.d, Math.PI / 2, wm, g); wall(r.d, r.w, 0, -Math.PI / 2, wm, g);
  plane(1.8, H, navy, r.w - 1.0, H / 2, r.d - 0.065, Math.PI, g);
  const terra = new THREE.MeshStandardMaterial({color: 0xc4562e, roughness: 0.8}), inner = new THREE.MeshStandardMaterial({color: 0x24427e, roughness: 0.9, side: THREE.BackSide});
  const R = 0.12, L = 0.34, q = rnd(707), outerG = new THREE.CylinderGeometry(R, R, L, 18, 1, true), innerG = new THREE.CylinderGeometry(R - 0.015, R - 0.015, L, 18, 1, true);
  const rack = new THREE.Group(); g.add(rack);
  for (let row = 0; row < 6; row++) for (let col = 0; col < 6 - (row % 2); col++) {
    const x = r.w - 1.53 + col * 2 * R + (row % 2) * R, y = 0.15 + R + row * R * 1.75, z = r.d - 0.07 - L / 2;
    for (const [geo, mat] of [[outerG, terra], [innerG, inner]]) { const m = new THREE.Mesh(geo, mat); m.rotation.x = Math.PI / 2; m.position.set(x, y, z); m.castShadow = true; rack.add(m); }
    if (q() < 0.35) box(0.1, 0.06, 0.22, M.black, x, y - R + 0.045, z + 0.02, rack);
  }
  box(1.0, 0.05, 0.38, M.oak, r.w - 1.0, 0.42, r.d - 0.85, g, 0.01);
  for (const dx of [-0.45, 0.45]) box(0.04, 0.4, 0.34, M.chrome, r.w - 1.0 + dx, 0.2, r.d - 0.85, g);
  for (const [x, z, a] of [[r.w - 1.3, r.d - 1.3, 0.2], [r.w - 0.6, r.d - 1.35, -0.3], [0.7, r.d - 0.6, 0.5]]) for (const s of [-1, 1]) { const sh = box(0.1, 0.07, 0.25, M.black, x + s * 0.07, 0.035, z, g, 0.02); sh.rotation.y = a; }
  const lt = new THREE.Group(); g.add(lt); halo(r.w - 1.0, 2.6, r.d - 0.6, 0xfff2d0, 0.5, lt); halo(0.8, 2.6, r.d / 2, 0xfff2d0, 0.45, lt); asset(lt, r, 'LT-01');
  people(r, g, [[0.8, 1.0, false]]);
}
function buildAblution(r, g) {
  // 5 Dec, his cafe-floor video (48-53 s): the passage past the mosque --
  // cream tiles, two dark grey doors with louvres at its end, a low wooden
  // bench. The wudu taps are an estimate (the video does not show them): a
  // stone trough with taps along the left wall and low seats before it.
  lightTiles(r, g, 1010);
  const wm = new THREE.MeshStandardMaterial({color: 0xece6da, roughness: 0.85}), grey = new THREE.MeshStandardMaterial({color: 0x3d464f, roughness: 0.6});
  wall(r.w, 0, r.d, 0, wm, g); wall(r.d, 0, r.d, Math.PI / 2, wm, g); wall(r.d, r.w, 0, -Math.PI / 2, wm, g);
  for (const x of [r.w - 2.0, r.w - 0.85]) { box(0.85, 2.1, 0.05, grey, x, 1.05, r.d - 0.09, g, 0.01);
    for (let k = 0; k < 5; k++) box(0.6, 0.015, 0.02, M.black, x, 0.22 + k * 0.05, r.d - 0.12, g);
    box(0.03, 0.15, 0.03, M.chrome, x - 0.32, 1.0, r.d - 0.13, g); }
  const stone = new THREE.MeshStandardMaterial({color: 0xb9bcbf, roughness: 0.5});
  box(0.32, 0.18, r.d - 1.0, stone, 0.22, 0.55, (r.d - 1.0) / 2 + 0.2, g, 0.02);
  for (let i = 0; i < 3; i++) { const z = 0.55 + i * (r.d - 1.5) / 2;
    const t = cyl(0.015, 0.015, 0.16, M.chrome, 0.14, 0.88, z, g, 8); t.rotation.z = Math.PI / 2;
    box(0.3, 0.32, 0.3, new THREE.MeshStandardMaterial({color: 0xd9d4ca, roughness: 0.7}), 0.75, 0.16, z, g, 0.03); }
  box(0.36, 0.05, 1.0, M.oak, r.w - 0.25, 0.42, 0.9, g, 0.01); for (const dz of [-0.42, 0.42]) box(0.32, 0.4, 0.04, M.dark, r.w - 0.25, 0.2, 0.9 + dz, g);
  const lt = new THREE.Group(); g.add(lt); for (const x of [0.9, r.w - 1.2]) halo(x, 2.6, r.d / 2, 0xfff2d0, 0.5, lt); asset(lt, r, 'LT-01');
  people(r, g, [[r.w / 2, 0.8, false]]);
}
function buildCafeGate(r, g) {
  // 5 Dec, his cafe-floor video (80-88 s): the way into Prompt Cafe -- the
  // black "prompt.cafe" sign over the door with ferns hanging at its ends,
  // cream walls, the black water dispenser on the white counter by the door
  lightTiles(r, g, 303);
  const wm = new THREE.MeshStandardMaterial({color: 0xeae5da, roughness: 0.85}), gap = 0.6;
  wall(r.w / 2 - gap, 0, r.d, 0, wm, g); wall(r.w / 2 - gap, r.w / 2 + gap, r.d, 0, wm, g);
  box(2 * gap, H - 2.2, 0.12, wm, r.w / 2, (H + 2.2) / 2, r.d, g); wall(r.d, 0, r.d, Math.PI / 2, wm, g);
  for (const s of [-1, 1]) box(0.06, 2.2, 0.16, M.dark, r.w / 2 + s * (gap + 0.03), 1.1, r.d, g); box(2 * gap + 0.12, 0.06, 0.16, M.dark, r.w / 2, 2.23, r.d, g);
  // through the door, a glimpse of the lit cafe: its dark ceiling, cream walls, tables and orange chairs
  const peek = tex(128, 256, (c, w, h) => { c.fillStyle = '#e9e1d2'; c.fillRect(0, 0, w, h); c.fillStyle = '#1d2733'; c.fillRect(0, 0, w, 40); c.fillStyle = '#d8cdb8'; c.fillRect(0, 170, w, 86);
    c.fillStyle = '#c9a77c'; c.fillRect(10, 160, 108, 8); c.fillStyle = '#e0702e'; for (const x of [16, 52, 88]) c.fillRect(x, 172, 22, 30); c.fillStyle = '#2f5aa8'; c.fillRect(70, 150, 18, 22); });
  plane(2 * gap, 2.2, new THREE.MeshBasicMaterial({map: peek}), r.w / 2, 1.1, r.d + 0.25, Math.PI, g).castShadow = false;
  const sg = new THREE.Group(); g.add(sg);
  box(2.2, 0.48, 0.1, M.black, r.w / 2, 2.56, r.d - 0.12, sg, 0.02);
  const words = tex(512, 128, (c, w, h) => { c.fillStyle = '#111'; c.fillRect(0, 0, w, h); c.fillStyle = '#f2f2f2'; c.font = 'bold 76px Arial'; c.textAlign = 'center'; c.fillText('prompt.cafe', w / 2, 90); });
  const wp = plane(2.1, 0.44, new THREE.MeshBasicMaterial({map: words}), r.w / 2, 2.56, r.d - 0.175, Math.PI, sg); wp.scale.x = -1; wp.castShadow = false;
  halo(r.w / 2, 2.56, r.d - 0.4, 0xffffff, 0.9, sg); asset(sg, r, 'LT-01');
  const q = rnd(81);
  for (const ex of [-1.2, -1.0, 1.0, 1.2]) for (let k = 0; k < 7; k++) { const l = box(0.05, 0.35 + q() * 0.3, 0.006, LEAF_M[Math.floor(q() * LEAF_M.length)], r.w / 2 + ex + (q() - 0.5) * 0.14, 2.55, r.d - 0.2 - q() * 0.1, g); l.rotation.z = (q() - 0.5) * 0.7; l.rotation.x = 0.25; }
  for (let i = 0; i < 12; i++) { const l = box(0.04, 0.18 + q() * 0.12, 0.005, LEAF_M[Math.floor(q() * LEAF_M.length)], r.w / 2 - 1.0 + i * 0.18, 2.22, r.d - 0.18, g); l.rotation.z = (q() - 0.5) * 0.6; }
  box(0.55, 1.0, 1.3, M.white, 0.35, 0.5, r.d - 0.9, g, 0.02);
  const wd = new THREE.Group(); g.add(wd); box(0.3, 1.0, 0.3, M.black, 0.35, 1.5, r.d - 0.5, wd, 0.02);
  cyl(0.13, 0.13, 0.42, new THREE.MeshPhysicalMaterial({color: 0x9cc9ff, transparent: true, opacity: 0.6}), 0.35, 2.21, r.d - 0.5, wd);
  asset(wd, r, 'WD-01'); halo(0.6, 1.5, r.d - 0.5, 0xfff6e0, 0.45, g);
  people(r, g, [[r.w / 2, 1.0, false]]);
}
function buildPoufs(r, g) {
  // 5 Dec (his first-floor video, nvr1 ch22 across the void): the first
  // floor's sitting ledge -- artificial grass, round poufs in grey, blue,
  // orange, yellow and black, a white ledge and a low glass rail on the void
  // side, frosted windows behind
  const tf = box(r.w, 0.02, r.d, turfMat(r.w, r.d), r.w / 2, 0.01, r.d / 2, g); tf.castShadow = false; tf.userData.room = r.name; picks.push(tf);
  box(r.w, 0.22, 0.16, M.white, r.w / 2, 0.11, 0.08, g);
  glassWall(r.w, 0, 0.08, 0, g); const rail = g.children[g.children.length - 1]; rail.scale.y = 0.38; rail.position.y = 0.22;
  wall(r.w, 0, r.d, 0, M.wall, g); wall(r.d, 0, r.d, Math.PI / 2, M.wall, g);
  const frost = new THREE.MeshPhysicalMaterial({color: 0xe9f1f4, roughness: 0.5, transparent: true, opacity: 0.8, emissive: 0xffffff, emissiveIntensity: 0.2});
  for (const x of [r.w * 0.28, r.w * 0.72]) plane(1.5, 1.6, frost, x, 1.5, r.d - 0.075, Math.PI, g);
  const seats = [];
  [[1.1, 1.2, 0x6b6f75], [2.3, 1.6, 0x2f7fd8], [3.6, 1.1, 0xd8704a], [4.8, 1.5, 0xf0cf3e], [2.0, 3.0, 0x1d1f22], [3.9, 3.2, 0x1f4fb0]].forEach(([x, z, col]) => {
    pouf(x, z, col, g, 0.66);
    seats.push([x, z, true]); });
  downlights(r, g, 4, 2, 'LT-01');
  people(r, g, seats);
}
function buildCoffee(r, g) {
  // 5 Dec, his first-floor video: the coffee alcove at the corridor's end --
  // dark grey floor tiles, an orange-red recess lined with blue patterned
  // tiles, an oak counter and shelf, the black coffee machine, the built-in
  // water dispenser beside it, a white shell chair, an oak slat panel and a
  // glass door, a fire extinguisher

  wall(r.w, 0, r.d, 0, M.wall, g); wall(r.d, 0, r.d, Math.PI / 2, M.wall, g);
  const red = RS.coralP || surf('coralP', 0xc65340, [0.8, 0.3, 0.215], 0.6, cutOf('stairs_paint'), [0.78, 0.78], 0.3), ax = r.w * 0.45, az = r.d - 0.3;   // (smooth paint here, in his photo: not the Reception's plaster)
  tileSheet(1.8, 0.9, ax, 1.4, r.d - 0.068, Math.PI, g, 0.25, 0.4);
  box(0.2, H, 0.5, red, ax - 1.0, H / 2, az, g); box(0.2, H, 0.5, red, ax + 1.0, H / 2, az, g);
  box(2.2, H - 1.85, 0.5, red, ax, 1.85 + (H - 1.85) / 2, az, g);
  box(1.8, 0.88, 0.5, red, ax, 0.44, az, g);
  box(1.85, 0.04, 0.55, RS.oakT, ax, 0.9, az - 0.02, g); box(1.8, 0.035, 0.24, RS.oakT, ax, 1.62, r.d - 0.18, g); box(1.74, 0.008, 0.02, RS.glow, ax, 1.598, r.d - 0.12, g).castShadow = false;
  for (let i = 0; i < 6; i++) cyl(0.034, 0.028, 0.075, i % 2 ? RS.skW : RS.velvet, ax + 0.05 + (i % 2) * 0.09, 0.958, az - 0.12 + (i >> 1) * 0.09, g, 10); green('fern', ax + 0.55, 1.7, r.d - 0.2, 0.32, 2, g); cyl(0.05, 0.038, 0.08, RS.skW, ax + 0.55, 1.678, r.d - 0.2, g, 12);
  const cm = new THREE.Group(); g.add(cm);
  box(0.36, 0.5, 0.42, M.black, ax - 0.35, 1.17, az, cm, 0.02); box(0.2, 0.08, 0.02, new THREE.MeshBasicMaterial({color: 0x6fb7ff}), ax - 0.35, 1.32, az - 0.22, cm);
  box(0.25, 0.12, 0.2, M.chrome, ax + 0.4, 0.98, az, cm); asset(cm, r, 'CM-01'); halo(ax - 0.35, 1.3, az - 0.4, 0xfff6e0, 0.5, g);
  const wd = new THREE.Group(); g.add(wd);
  box(0.34, 0.55, 0.1, M.black, ax + 1.55, 1.15, r.d - 0.1, wd); box(0.06, 0.04, 0.02, new THREE.MeshBasicMaterial({color: 0xe23b3b}), ax + 1.47, 1.3, r.d - 0.16, wd); box(0.06, 0.04, 0.02, new THREE.MeshBasicMaterial({color: 0x3b7be2}), ax + 1.63, 1.3, r.d - 0.16, wd);
  asset(wd, r, 'WD-01');
  shellChair(ax + 2.3, r.d - 0.9, Math.PI + 0.4, 0xf1f1ee, g);
  box(0.03, H, 1.0, RS.slat, 0.075, H / 2, 1.4, g);
  plane(0.95, 2.2, M.glass, 0.07, 1.1, 2.6, Math.PI / 2, g);
  cyl(0.08, 0.08, 0.55, new THREE.MeshStandardMaterial({color: 0xc62828}), r.w - 0.3, 0.3, r.d - 0.25, g);
  downlights(r, g, 4, 2, 'LT-01');
  people(r, g, [[ax, r.d - 1.3, false], [ax + 2.3, r.d - 0.9, true]]);
}
// dark grey timber-look planks, staggered (the ground floor's ways, his videos)
function plankTex(w, d) {
  return tex(256, 256, (c, W, Hh) => { const q = rnd(131); for (let y = 0; y < Hh; y += 32) for (let x = -(y / 32 % 2) * 96; x < W; x += 192) {
    const v = 62 + q() * 18; c.fillStyle = 'rgb(' + v + ',' + (v - 3) + ',' + (v - 6) + ')'; c.fillRect(x + 1, y + 1, 190, 30); } }, [w / 2.4, d / 2.4]);
}
function buildCorridor(r, g) {
  // 5 Dec night, his second layout: the ground floor's corridor from the
  // lobbies to the courtyard (xvr3 ch10, ch14) -- the same dark timber-look
  // planks, the offices' glass doors on the far side with oak slat panels
  // between them, two white columns on the lobby side, the water dispenser
  // at the lane's end, downlights. The courtyard's things are in the courtyard.
  wall(r.w, 0, r.d, 0, M.wall, g);
  const n = Math.max(2, Math.round(r.w / 3.3)), step = (r.w - 1.6) / (n - 1);
  for (let i = 0; i < n; i++) { const x = 0.8 + i * step;
    plane(1.0, 2.1, M.glass, x, 1.05, r.d - 0.075, Math.PI, g); box(1.05, 0.05, 0.08, M.frame, x, 2.12, r.d - 0.08, g);
    if (i < n - 1) box(Math.min(0.9, step - 1.3), H, 0.03, RS.slat, x + step / 2, H / 2, r.d - 0.075, g); }
  for (const x of [r.w * 0.36, r.w * 0.72]) box(0.32, H, 0.32, M.wall, x, H / 2, 0.18, g);
  const wd = new THREE.Group(); g.add(wd); box(0.32, 1.0, 0.32, M.black, 0.4, 0.5, r.d - 0.4, wd); cyl(0.14, 0.14, 0.45, new THREE.MeshPhysicalMaterial({color: 0x9cc9ff, transparent: true, opacity: 0.6}), 0.4, 1.23, r.d - 0.4, wd);
  asset(wd, r, 'WD-01'); halo(0.7, 1.1, r.d - 0.4, 0xfff6e0, 0.5, g);
  downlights(r, g, 10, 5, 'LT-01'); people(r, g, [[r.w * 0.3, 1.3, false], [r.w * 0.8, 1.6, false]]);
}
function buildCourtyard(r, g) {
  // 5 Dec night (his overview video 42-95 s, the basement one 12-19 s): the
  // ground floor's inner courtyard, between the lobbies and AutoOS's and
  // Creative's glass, open through the first floor to the skylight on the
  // cafe floor -- dark grey timber-look planks round a bed of artificial
  // grass under the void, two trees rising into it, cast-iron park benches
  // with red-brown slats, a half-log bench and a putting green on the grass,
  // the purple slatted booth with its round seat and the pink neon "DEFY THE
  // ODDS", the snack vending machine at the far end, white columns round the
  // void. No camera of ours sees it whole: placed by eye from the videos.
  // (The booth's sign and the machine stay the corridor's assets, as before.)
  const vx0 = ATRIUM[0] - r.x, vz0 = ATRIUM[1] - r.z, vx1 = vx0 + ATRIUM[2], vz1 = vz0 + ATRIUM[3];
  const tx0 = vx0 + 0.3, tx1 = vx1 - 0.3, tz0 = vz0 + 0.4, tz1 = vz1 - 0.4, tcx = (tx0 + tx1) / 2, tcz = (tz0 + tz1) / 2;
  // (23 Dec, his videos: the grass lies loose on the dark tiles, its edge a soft wave, no kerb)
  { const sh = new THREE.Shape(), a = (tx1 - tx0) / 2, b = (tz1 - tz0) / 2; for (let i = 0; i <= 72; i++) { const t = i / 72 * Math.PI * 2, c = Math.cos(t), s = Math.sin(t), k = 1 - 0.028 * (1 + Math.sin(t * 5 + 0.7)) - 0.018 * Math.sin(t * 3), X = Math.sign(c) * Math.pow(Math.abs(c), 0.34) * a * k, Z = Math.sign(s) * Math.pow(Math.abs(s), 0.34) * b * k; i ? sh.lineTo(X, Z) : sh.moveTo(X, Z); }
    const tf = new THREE.Mesh(new THREE.ExtrudeGeometry(sh, {depth: 0.02, bevelEnabled: false}), RS.turf); tf.rotation.x = Math.PI / 2; tf.position.set(tcx, 0.03, tcz); tf.receiveShadow = true; g.add(tf); }
  // the putting green: a lighter mat with its cup
  box(1.6, 0.012, 0.55, new THREE.MeshStandardMaterial({color: 0x6fbf4a, roughness: 0.9}), tcx, 0.046, tz0 + 1.0, g).castShadow = false;
  const cup = new THREE.Mesh(new THREE.CircleGeometry(0.05, 16), M.black); cup.rotation.x = -Math.PI / 2; cup.position.set(tcx + 0.55, 0.053, tz0 + 1.0); g.add(cup);
  // the two trees, grey-brown bark, up into the void (24 Dec: grown, see tree())
  for (const [x, z] of [[vx0 + 1.4, vz0 + 2.0], [vx1 - 1.5, vz1 - 2.2]]) tree(x, z, LEVEL + 3.0, g, 'court0');
  // cast-iron park benches with red-brown slats, facing the grass
  const seats = [];
  for (const [x, z, ry] of [[tx0 - 0.75, tcz - 1.7, Math.PI / 2], [tx0 - 0.75, tcz + 1.9, Math.PI / 2], [tx1 + 0.75, tcz - 1.9, -Math.PI / 2]]) {
    parkBench(x, z, ry, g).userData.seatRy = ry + Math.PI; seats.push([x, z, true]); }
  // the half-log bench on the grass
  logBench(tcx, tz1 - 1.3, 0.15, g);
  // white columns round the void, up to the first floor's slab; planters at two corners
  for (const [x, z] of [[vx0 - 0.35, vz0 - 0.35], [vx1 + 0.35, vz0 - 0.35], [vx0 - 0.35, vz1 + 0.35], [vx1 + 0.35, vz1 + 0.35], [vx0 - 0.35, (vz0 + vz1) / 2], [vx1 + 0.35, (vz0 + vz1) / 2]])
  { const c = box(0.34, H, 0.34, M.wall, x, H / 2, z, g); box(0.36, 0.1, 0.36, RS.skD, x, 0.05, z, g); if (segRec) segRec.push({o: c, len: 0.34, d: null, h: H, sq: 1}); }
  // (14 Dec: the second planter where the booth stood -- the booth took its corner)
  for (const [x, z] of [[vx0 - 0.9, vz0 - 0.9], [0.95, Math.min(r.d - 2.0, vz1 - 1.0)]]) { cyl(0.3, 0.24, 0.6, M.white, x, 0.3, z, g, 18); const c = clump(0.42, 1531 + Math.round(x)); c.position.set(x, 1.05, z); c.scale.y = 1.5; g.add(c); }
  // the purple booth: slatted, a round seat in its face, the neon above it
  const lob = rooms['H Ground Floor Lobby'];
  const pslat = tex(128, 256, (c, w, h) => { c.fillStyle = '#6a2a9a'; c.fillRect(0, 0, w, h); c.fillStyle = '#4e1d74'; for (let x = 0; x < w; x += 16) c.fillRect(x, 0, 3, h); });
  // (14 Dec, Shamroze: "kiosk aayega jahan vending machine hai") in the far corner by the
  // Admin room, where the machine stood, its round seat toward the grass
  const booth = new THREE.Group(); booth.position.set(r.w - 0.8, 0, r.d - 0.95); g.add(booth);
  box(1.3, 2.5, 1.7, new THREE.MeshStandardMaterial({map: pslat, roughness: 0.7}), 0, 1.25, 0, booth);
  const hole = new THREE.Mesh(new THREE.CircleGeometry(0.62, 32), new THREE.MeshStandardMaterial({color: 0x2a0f40, roughness: 0.9})); hole.rotation.y = -Math.PI / 2; hole.position.set(-0.66, 1.0, 0); booth.add(hole);
  const rim = new THREE.Mesh(new THREE.TorusGeometry(0.62, 0.05, 8, 40), new THREE.MeshStandardMaterial({color: 0x9b6fd0, roughness: 0.5})); rim.rotation.y = -Math.PI / 2; rim.position.set(-0.67, 1.0, 0); booth.add(rim);
  const neon = tex(512, 256, (c, w, h) => { c.clearRect(0, 0, w, h); c.font = 'bold 92px Arial'; c.textAlign = 'center'; c.shadowColor = '#ff4fd8'; c.shadowBlur = 24; c.fillStyle = '#ffb3f0';
    c.fillText('DEFY THE', w / 2, 100); c.fillText('ODDS', w / 2, 200); });
  const sign = new THREE.Group(); booth.add(sign);
  const np = plane(1.1, 0.55, new THREE.MeshBasicMaterial({map: neon, transparent: true, depthWrite: false}), -0.67, 2.05, 0, -Math.PI / 2, sign); np.castShadow = false;
  np.scale.x = -1;                      // the scene is mirrored on x once (root): unmirror the words
  halo(-0.9, 2.05, 0, 0xff4fd8, 1.1, sign); if (lob) asset(sign, lob, 'LT-02');
  // the snack vending machine at the far end, its lit glass front
  const goods = tex(128, 256, (c, w, h) => { c.fillStyle = '#dfe8f2'; c.fillRect(0, 0, w, h); const q = rnd(149); const cols = ['#d23b3b', '#f2b631', '#2f7fd8', '#3aa655', '#f07a2a'];
    for (let y = 14; y < h - 30; y += 34) { c.fillStyle = '#9aa7b4'; c.fillRect(0, y + 22, w, 3); for (let x = 6; x < w - 10; x += 20) { c.fillStyle = cols[Math.floor(q() * cols.length)]; c.fillRect(x, y, 14, 22); } } });
  // (14 Dec, Shamroze: "vending machine aayegi washroom wali deewar ke saath, thoda sa pehle")
  // its back to the washroom's side wall, near the wall's front end, facing the back way
  const vm = new THREE.Group(); vm.position.set(VEND[0] - r.x, 0, VEND[1] - r.z); g.add(vm);
  box(0.8, 1.85, 0.85, new THREE.MeshStandardMaterial({color: 0x1f3f8a, roughness: 0.5}), 0, 0.925, 0, vm, 0.03);
  const vf = plane(0.55, 1.2, new THREE.MeshStandardMaterial({map: goods, emissive: 0xffffff, emissiveMap: goods, emissiveIntensity: 0.55, roughness: 0.2}), -0.41, 1.15, -0.08, -Math.PI / 2, vm); vf.castShadow = false;
  box(0.02, 0.5, 0.18, M.black, -0.41, 1.05, 0.3, vm);
  if (lob) asset(vm, lob, 'VM-01'); halo(VEND[0] - r.x - 0.45, 1.2, VEND[1] - r.z, 0xdfe8ff, 0.6, g);
  // its lights under the first floor's edge
  const lt = new THREE.Group(); g.add(lt);
  for (const [x, z] of [[vx0 - 1.6, vz0 - 1.6], [vx1 + 0.8, vz1 + 0.8]]) { cyl(0.07, 0.07, 0.02, M.shelfLight, x, H - 0.01, z, lt); halo(x, H - 0.05, z, 0xfff6e0, 0.55, lt); }
  asset(lt, r, 'LT-01');
  people(r, g, seats.concat([[tcx + 1.2, tz0 + 1.6, false], [1.6, 4.6, false], [r.w - 1.6, r.d - 2.2, false]]));
}
function buildSkylight(r, g) {
  // 5 Dec night: the glass roof over the courtyard's void on the cafe floor
  // (nvr4 ch9; his overview video looks up through it) -- a white upstand
  // round the opening and a ridged glass roof on dark aluminium bars; the
  // courtyard shows through it
  const fr = new THREE.MeshStandardMaterial({color: 0x3b4046, roughness: 0.45, metalness: 0.6});
  const gl = new THREE.MeshPhysicalMaterial({color: 0xd9e8ef, roughness: 0.04, metalness: 0.05, transparent: true, opacity: 0.2, side: THREE.DoubleSide, depthWrite: false});
  const K = 0.25, KH = 0.45, RH = 1.25, w = r.w, d = r.d;
  for (const [bw, bd, x, z] of [[w, K, w / 2, K / 2], [w, K, w / 2, d - K / 2], [K, d - 2 * K, K / 2, d / 2], [K, d - 2 * K, w - K / 2, d / 2]]) {
    const k = box(bw, KH + 0.015, bd, M.white, x, (KH - 0.015) / 2, z, g); k.userData.noAO = true; }
  const run = w / 2 - K, rise = RH - KH, sl = Math.hypot(run, rise), ang = Math.atan2(rise, run), len = d - 2 * K;
  for (const s of [-1, 1]) {
    const side = new THREE.Group(); side.position.set(w / 2 + s * (run / 2), (KH + RH) / 2, d / 2); side.rotation.z = -s * ang; g.add(side);
    const pane = new THREE.Mesh(new THREE.PlaneGeometry(sl, len), gl); pane.rotation.x = -Math.PI / 2; pane.userData.room = r.name; pane.userData.noAO = true; side.add(pane); picks.push(pane);
    const bars = Math.max(2, Math.round(len / 0.9));
    for (let i = 0; i <= bars; i++) { const b = box(sl, 0.05, 0.045, fr, 0, 0.03, -len / 2 + len * i / bars, side); b.userData.noAO = true; }
  }
  for (const [y, x] of [[RH, w / 2], [KH, K], [KH, w - K]]) { const b = box(0.06, 0.06, len, fr, x, y + 0.02, d / 2, g); b.userData.noAO = true; }
  // the glass gables at each end
  const tri = new THREE.Shape([new THREE.Vector2(K, KH), new THREE.Vector2(w / 2, RH), new THREE.Vector2(w - K, KH)]);
  for (const z of [K, d - K]) { const m = new THREE.Mesh(new THREE.ShapeGeometry(tri), gl); m.position.z = z; m.userData.noAO = true; g.add(m); }
  const lt = new THREE.Group(); g.add(lt);
  for (const z of [d * 0.3, d * 0.7]) halo(w / 2, RH - 0.1, z, 0xfff6e0, 0.5, lt);
  asset(lt, r, 'LT-01');
}
function stoneGrass(r, g, seed) {
  // dark slate squares laid with grass in the joints (the garden paths, his videos)
  const t = tex(256, 256, (c, w, h) => { c.fillStyle = '#5d7a3a'; c.fillRect(0, 0, w, h); const q = rnd(seed);
    for (let y = 0; y < h; y += 64) for (let x = 0; x < w; x += 64) { const v = 105 + q() * 40; c.fillStyle = 'rgb(' + v + ',' + (v + 4) + ',' + (v + 10) + ')'; c.fillRect(x + 5, y + 5, 54, 54);
      c.strokeStyle = 'rgba(40,44,50,.22)'; c.lineWidth = 2; for (let k = 0; k < 1; k++) { c.beginPath(); c.moveTo(x + 8 + q() * 46, y + 8); c.quadraticCurveTo(x + 32, y + 32, x + 8 + q() * 46, y + 56); c.stroke(); } } }, [r.w / 2.2, r.d / 2.2]);
  // (14 Dec, the smoking area's ch12 and his video at 70-74 s: the squares are laid on the diagonal)
  t.center.set(0.5, 0.5); t.rotation = Math.PI / 4;
  const f = plane(r.w, r.d, new THREE.MeshStandardMaterial({map: t, roughness: 0.95}), r.w / 2, 0.006, r.d / 2, 0, g); f.rotation.x = -Math.PI / 2; f.castShadow = false;
  return f;
}
// terracotta pots of plants, and the red wheeled extinguisher (the yards in his videos)
function pots(g, x0, z0, len, n, seed) {
  const q = rnd(seed), clay = new THREE.MeshStandardMaterial({color: 0xb0603a, roughness: 0.9});
  for (let i = 0; i < n; i++) { const s = 0.7 + q() * 0.6, x = x0 + q() * 0.5, z = z0 + i * len / n;
    cyl(0.16 * s, 0.11 * s, 0.3 * s, clay, x, 0.15 * s, z, g, 14); const b = clump(0.2 * s + 0.08, seed + i); b.position.set(x, 0.3 * s + 0.2, z); g.add(b); }
}
function trolleyExt(g, x, z) {
  const red = new THREE.MeshStandardMaterial({color: 0xc81e1e, roughness: 0.45});
  cyl(0.14, 0.14, 0.75, red, x, 0.55, z, g, 16); cyl(0.05, 0.05, 0.12, M.black, x, 0.98, z, g, 10);
  for (const s of [-1, 1]) { const w = cyl(0.11, 0.11, 0.05, M.black, x + s * 0.17, 0.11, z, g, 14); w.rotation.z = Math.PI / 2; }
  box(0.04, 0.9, 0.04, M.black, x, 0.55, z + 0.17, g);
}
// a black buttoned-leather (chesterfield) sofa of n seats: its back on -z,
// the sitter facing +z (the Advisor's room)
function chesterfield(g, x, z, ry, n) {
  const s = new THREE.Group(); s.position.set(x, 0, z); s.rotation.y = ry; g.add(s); s.userData.seatRy = ry + Math.PI;
  const W = 0.62 * n + 0.1, id = 'chester' + n;
  if (!CHK[id]) {
    // (24 Dec, his video: the leather itself buttoned in diamonds, the back and the arms rolled over at one height)
    const L = [], bl = 0x24262b, add = (geo, v) => L.push(inked(geo, v || bl));
    // a sheet `len` long, bent along the profile [out, up], puffed between the diamonds' creases
    const roll = (len, prof) => { const cv = curve3(prof.map(([a, b]) => [a, b, 0])), al = cv.getLength(), NX = Math.max(12, Math.round(len / 0.032)), NT = Math.round(al / 0.032), g = new THREE.PlaneGeometry(1, 1, NX, NT), p = g.attributes.position, uv = g.attributes.uv, P = new THREE.Vector3(), T = new THREE.Vector3(), sp = len / Math.round(len / 0.17); let i = 0;
      for (let j = 0; j <= NT; j++) { cv.getPointAt(j / NT, P); cv.getTangentAt(j / NT, T); for (let k = 0; k <= NX; k++) { const a = k / NX * len / sp, b = j / NT * al / 0.17, f = Math.pow(Math.abs(Math.sin(Math.PI * (a + b)) * Math.sin(Math.PI * (a - b))), 0.45), d = 0.026 * f;
        p.setXYZ(i, (0.5 - k / NX) * len, P.y - T.x * d, P.x + T.y * d); uv.setXY(i++, f, 0); } }
      g.computeVertexNormals(); return g; };
    const shade = geo => { const q = inked(geo, bl), c = q.attributes.color, u = q.attributes.uv; for (let i = 0; i < c.count; i++) { const v = 0.45 + 0.65 * u.getX(i); c.setXYZ(i, c.getX(i) * v, c.getY(i) * v, c.getZ(i) * v); } L.push(q); };
    // the profile: up from the seat, over the roll, and down behind (out of the sofa = minus)
    const prof = [[0.02, 0.42], [-0.01, 0.52], [-0.015, 0.6], [0.02, 0.67], [0.01, 0.745], [-0.06, 0.785], [-0.14, 0.765], [-0.175, 0.69], [-0.14, 0.62]];
    shade(roll(W + 0.1, prof).rotateY(0).translate(0, 0, -0.24));
    for (const sx of [-1, 1]) { shade(roll(0.76, prof).rotateY(sx * -Math.PI / 2).translate(sx * (W / 2 - 0.02), 0, -0.02));
      add(moved(new THREE.CylinderGeometry(0.098, 0.098, 0.03, 18), sx * (W / 2 + 0.055), 0.688, 0.352, Math.PI / 2)); add(new THREE.TorusGeometry(0.094, 0.009, 5, 18).translate(sx * (W / 2 + 0.055), 0.688, 0.366), 0x30333a);
      add(moved(pad(0.15, 0.56, 0.72, 2, 5, 0.05), sx * (W / 2 + 0.05), 0.37, 0)); }
    add(moved(pad(W + 0.22, 0.6, 0.16, 8, 2, 0.02), 0, 0.38, -0.32)); add(moved(pad(W, 0.22, 0.74, 8, 5, 0.02), 0, 0.2, 0.0));
    for (let i = 0; i < n; i++) add(moved(pad(0.615, 0.15, 0.62, 7, 7, 0.06), (i - (n - 1) / 2) * 0.62, 0.4, 0.07));
    for (const sx of [-1, 1]) for (const sz of [-1, 1]) add(moved(new THREE.CylinderGeometry(0.036, 0.024, 0.1, 10), sx * (W / 2 - 0.02), 0.05, sz * 0.27), 0x3a2418);
    add(moved(new THREE.BoxGeometry(W + 0.16, 0.12, 0.64), 0, 0.15, 0));
    CHK[id] = mergeGeometries(L, false); if (!RS.leather) RS.leather = plainS(0xffffff, 0.46, {vertexColors: true, side: THREE.FrontSide}); }
  const m = new THREE.Mesh(CHK[id], RS.leather); m.castShadow = m.receiveShadow = true; s.add(m);
  return s;
}
function buildAdvisor(r, g) {
  // 5 Dec, his "Advisor room" video (8-13 s; no camera reads it): polished
  // cream marble, the window wall in warm timber venetian blinds, a black
  // chesterfield set (a three-seater and two armchairs) round a black
  // two-tier table, table lamps either side, the white desk with its
  // executive chair, two visitors' chairs and a screen, the wall TV over a
  // cream console with a glass case, a crystal chandelier, the split AC
  const mb = tex(512, 512, (c, w, h) => { c.fillStyle = '#ebe4d8'; c.fillRect(0, 0, w, h); const q = rnd(2301);
    for (let k = 0; k < 14; k++) { c.strokeStyle = 'rgba(150,128,100,' + (0.12 + q() * 0.22) + ')'; c.lineWidth = 1 + q() * 2; c.beginPath(); let x = q() * w, y = 0; c.moveTo(x, y);
      while (y < h) { x += (q() - 0.5) * 60; y += 20 + q() * 40; c.lineTo(x, y); } c.stroke(); }
    c.strokeStyle = 'rgba(255,255,255,.55)'; c.lineWidth = 2; for (let i = 0; i <= w; i += 256) { c.beginPath(); c.moveTo(i, 0); c.lineTo(i, h); c.stroke(); c.beginPath(); c.moveTo(0, i); c.lineTo(w, i); c.stroke(); } }, [r.w / 1.6, r.d / 1.6]);
  const fl = plane(r.w, r.d, new THREE.MeshStandardMaterial({map: mb, roughness: 0.16, metalness: 0.05}), r.w / 2, 0.006, r.d / 2, 0, g); fl.rotation.x = -Math.PI / 2; fl.castShadow = false;
  wall(r.w, 0, r.d, 0, M.wall, g); wall(r.d, 0, r.d, Math.PI / 2, M.wall, g); wall(r.d, r.w, 0, -Math.PI / 2, M.wall, g);
  glassWall(r.w, 0, 0, 0, g, 0.5, 1.5);
  // the window wall: four panes of timber blinds between white mullions
  const bl = tex(128, 256, (c, w, h) => { c.fillStyle = '#a0612f'; c.fillRect(0, 0, w, h);
    for (let y = 0; y < h; y += 8) { c.fillStyle = 'rgba(60,30,10,.5)'; c.fillRect(0, y, w, 2); c.fillStyle = 'rgba(255,220,170,.2)'; c.fillRect(0, y + 3, w, 2); }
    c.fillStyle = 'rgba(60,30,10,.4)'; c.fillRect(w * 0.3, 0, 2, h); c.fillRect(w * 0.7, 0, 2, h); });
  const blm = new THREE.MeshStandardMaterial({map: bl, roughness: 0.7});
  for (let i = 0; i < 4; i++) plane(r.w / 4 - 0.06, 2.1, blm, (i + 0.5) * r.w / 4, 1.4, r.d - 0.08, Math.PI, g);
  for (let i = 1; i < 4; i++) box(0.06, 2.2, 0.05, M.white, i * r.w / 4, 1.4, r.d - 0.09, g);
  // the chesterfield set round its table, a lamp either side
  chesterfield(g, 2.05, r.d - 0.62, Math.PI, 3);
  chesterfield(g, 0.72, r.d - 1.75, Math.PI / 2, 1);
  chesterfield(g, 3.38, r.d - 1.75, -Math.PI / 2, 1);
  cyl(0.42, 0.42, 0.04, M.black, 2.05, 0.42, r.d - 1.75, g, 32); cyl(0.3, 0.36, 0.36, M.dark, 2.05, 0.2, r.d - 1.75, g, 32);
  const gold = new THREE.MeshStandardMaterial({color: 0xc8a050, roughness: 0.35, metalness: 0.7});
  const lamps = new THREE.Group(); g.add(lamps);
  for (const lx of [0.5, 3.6]) { const lz = r.d - 0.55;
    cyl(0.2, 0.2, 0.03, M.dark, lx, 0.55, lz, lamps); cyl(0.025, 0.025, 0.55, M.dark, lx, 0.27, lz, lamps, 8);
    cyl(0.05, 0.08, 0.28, gold, lx, 0.71, lz, lamps, 12);
    cyl(0.11, 0.15, 0.2, new THREE.MeshStandardMaterial({color: 0xf6f0e2, emissive: 0xfff2d0, emissiveIntensity: 0.5, roughness: 0.9}), lx, 0.95, lz, lamps, 18);
    halo(lx, 0.95, lz, 0xfff2d0, 0.45, lamps); }
  asset(lamps, r, 'LT-02');
  // the desk: the executive's chair behind it, two visitors' chairs before it
  const dx = r.w - 1.45, dz = r.d * 0.42;
  box(0.9, 0.05, 1.9, M.white, dx, 0.75, dz, g, 0.02);
  for (const sz of [-0.85, 0.85]) box(0.05, 0.73, 0.7, M.chrome, dx, 0.37, dz + sz, g);
  const pc = new THREE.Group(); g.add(pc);
  box(0.03, 0.34, 0.56, M.black, dx - 0.12, 1.0, dz + 0.45, pc); plane(0.52, 0.3, M.screen, dx - 0.103, 1.0, dz + 0.45, Math.PI / 2, pc);
  cyl(0.02, 0.02, 0.18, M.dark, dx - 0.15, 0.86, dz + 0.45, pc, 8); asset(pc, r, 'PC-01');
  const exec = officeChair(r.w - 0.62, dz, -Math.PI / 2, g, M.black, M.black); exec.scale.set(1.08, 1.12, 1.08);
  for (const sz of [-0.42, 0.42]) officeChair(dx - 0.85, dz + sz, Math.PI / 2, g, M.black, M.black, 'sledK');          // (chrome sled frames, black leather)
  // the wall TV over the cream console with its glass case, by the door
  const tv = new THREE.Group(); g.add(tv);
  box(0.06, 0.74, 1.3, M.black, 0.09, 1.6, 1.2, tv); plane(1.25, 0.7, M.screen, 0.125, 1.6, 1.2, Math.PI / 2, tv);
  asset(tv, r, 'TV-01');
  const cream = new THREE.MeshStandardMaterial({color: 0xe8dcc0, roughness: 0.4});
  box(0.42, 0.2, 1.5, cream, 0.3, 0.68, 1.2, g, 0.02);
  for (const sz of [-0.7, 0.7]) box(0.38, 0.58, 0.03, M.chrome, 0.3, 0.29, 1.2 + sz, g);
  box(0.28, 0.28, 0.32, M.glass, 0.3, 0.92, 0.75, g);
  // the crystal chandelier
  const ch = new THREE.Group(); g.add(ch); const cx = 2.05, cz = r.d * 0.5;
  cyl(0.01, 0.01, 0.35, gold, cx, H - 0.17, cz, ch, 6);
  const ring = new THREE.Mesh(new THREE.TorusGeometry(0.32, 0.015, 8, 32), gold); ring.rotation.x = Math.PI / 2; ring.position.set(cx, H - 0.42, cz); ch.add(ring);
  const crys = new THREE.MeshStandardMaterial({color: 0xffffff, emissive: 0xfff4dc, emissiveIntensity: 0.6, roughness: 0.1, transparent: true, opacity: 0.85});
  const oct = new THREE.OctahedronGeometry(0.03), q = rnd(2302);
  for (let k = 0; k < 30; k++) { const a = k / 30 * Math.PI * 6, rr = 0.08 + (k % 3) * 0.1;
    const d = new THREE.Mesh(oct, crys); d.position.set(cx + Math.cos(a) * rr, H - 0.5 - q() * 0.35, cz + Math.sin(a) * rr); d.scale.y = 1.8; ch.add(d); }
  for (let k = 0; k < 6; k++) { const a = k / 6 * Math.PI * 2; cyl(0.015, 0.015, 0.08, crys, cx + Math.cos(a) * 0.32, H - 0.38, cz + Math.sin(a) * 0.32, ch, 8); }
  halo(cx, H - 0.6, cz, 0xfff2d0, 0.9, ch); asset(ch, r, 'LT-01');
  const u = box(1.0, 0.3, 0.22, M.white, r.w - 0.15, 2.55, r.d - 0.75, g, 0.04); u.rotation.y = -Math.PI / 2; asset(u, r, 'AC-01'); acHalo(r, 'AC-01', r.w - 0.45, 2.55, r.d - 0.75, g);
}
function buildGCR(r, g) {
  // 5 Dec, his "GCR room" video (21-27 s; no camera reads it), under the H
  // stairs: grey carpet tiles with red ones among them, white walls with a
  // green band, black and brown bean bags and round leather poufs, the
  // carrom board stood against the frosted glass, a white cube shelf of
  // books under the split AC, the doorway to the stair hall and its curtain
  const cp = tex(512, 512, (c, w, h) => { c.fillStyle = '#343b3e'; c.fillRect(0, 0, w, h); const q = rnd(2401);
    // (24 Dec, his video at 24 s: long planks of dark grey-green, dark red ones among them, their ends running into the grey in streaks)
    for (let row = 0; row < 8; row++) for (let k = 0; k < 2; k++) if (row % 4 === 1 && k || row % 4 === 2 && !k || row === 6 && k) { const x0 = k * w / 2 + (row % 2) * 60, L = w * 0.42, y0 = row * h / 8;
        for (let y = y0; y < y0 + h / 8; y += 2) { const a = 34 * q() * q(), b = 34 * q() * q(); c.fillStyle = q() < 0.5 ? '#74191f' : '#7e1d23'; for (const s of [0, -w]) c.fillRect(x0 + a + s, y, L - a - b, 2); } }
    for (let i = 0; i < 9000; i++) { c.fillStyle = q() < 0.6 ? 'rgba(0,0,0,.16)' : 'rgba(255,255,255,.05)'; c.fillRect(q() * w, q() * h, 3 + q() * 9, 1); }
    c.fillStyle = 'rgba(0,0,0,.22)'; for (let row = 0; row < 8; row++) c.fillRect(0, row * h / 8, w, 1); }, [r.w / 2.6, r.d / 2.6]);
  const fl = plane(r.w, r.d, new THREE.MeshStandardMaterial({map: cp, roughness: 1}), r.w / 2, 0.006, r.d / 2, 0, g); fl.rotation.x = -Math.PI / 2; fl.castShadow = false;
  wall(r.d, 0, r.d, Math.PI / 2, M.wall, g); wall(r.d, r.w, 0, -Math.PI / 2, M.wall, g);
  const green = RS.felt, trim = new THREE.MeshStandardMaterial({color: 0xc9b48a, roughness: 0.8});
  for (const [x, ry, s] of [[0.07, Math.PI / 2, 1], [r.w - 0.07, -Math.PI / 2, -1]]) {
    plane(r.d, 0.3, green, x, 0.9, r.d / 2, ry, g); plane(r.d, 0.025, trim, x + s * 0.002, 1.065, r.d / 2, ry, g); }
  // the back: frosted glass onto the stair hall, the doorway at its right with a grey curtain
  filmGlass(r.w - 1.0, 0, r.d - 0.05, 0, g);
  box(0.05, H, 0.06, M.chrome, r.w - 1.0, H / 2, r.d - 0.05, g);
  const ct = tex(128, 64, (c, w, h) => { for (let x = 0; x < w; x++) { const v = Math.round(95 + 25 * Math.sin(x / 5)); c.fillStyle = 'rgb(' + v + ',' + v + ',' + (v + 6) + ')'; c.fillRect(x, 0, 1, h); } });
  plane(0.55, 2.2, new THREE.MeshStandardMaterial({map: ct, roughness: 1, side: THREE.DoubleSide}), r.w - 0.32, 1.12, r.d - 0.1, Math.PI, g).castShadow = false;
  glassWall(r.w, 0, 0, 0, g);
  // the cube shelf of books on the left wall, the AC above it
  const x0 = 0.07, dep = 0.3, zc = 1.1, wz = 0.7, y0 = 1.15, hh = 0.8;
  for (const y of [y0, y0 + hh / 3, y0 + 2 * hh / 3, y0 + hh]) box(dep, 0.02, wz, M.white, x0 + dep / 2, y, zc, g);
  for (const dz of [-wz / 2, 0, wz / 2]) box(dep, hh, 0.02, M.white, x0 + dep / 2, y0 + hh / 2, zc + dz, g);
  const bc = [0x7a2e2e, 0x2e4a7a, 0xc9a24a, 0x3f6b3a, 0x8a5a9a, 0xd8c8a0].map(c => new THREE.MeshStandardMaterial({color: c, roughness: 0.8}));
  for (let row = 0; row < 3; row++) for (let col = 0; col < 2; col++) { const q = rnd(2400 + row * 2 + col);
    for (let k = 0; k < 5; k++) { const bh = 0.13 + q() * 0.08; box(0.2, bh, 0.045, bc[Math.floor(q() * bc.length)], x0 + 0.13, y0 + row * hh / 3 + 0.01 + bh / 2, zc - wz / 2 + col * wz / 2 + 0.05 + k * 0.06, g); } }
  const u = box(1.0, 0.3, 0.22, M.white, 0.15, 2.55, zc, g, 0.04); u.rotation.y = Math.PI / 2; asset(u, r, 'AC-01'); acHalo(r, 'AC-01', 0.45, 2.55, zc, g);
  // bean bags and poufs; the carrom board stood against the glass
  for (const [bx, bz, col] of [[0.75, r.d - 0.75, 0x1b1c1f], [0.55, r.d - 1.6, 0x2b4a8a]]) {
    beanBag(bx, bz, col, g); }
  for (const [px, pz, col] of [[1.6, r.d - 0.85, 0x3b2a22], [r.w - 0.8, 1.0, 0xc8401f]]) {
    pouf(px, pz, col, g, 0.68); }
  const cr = new THREE.Group(); cr.position.set(1.3, 0, r.d - 0.28); cr.rotation.x = 0.12; g.add(cr);
  box(0.9, 0.9, 0.05, new THREE.MeshStandardMaterial({color: 0x6b4423, roughness: 0.6}), 0, 0.46, 0, cr);
  plane(0.76, 0.76, new THREE.MeshStandardMaterial({color: 0xe6dab4, roughness: 0.7}), 0, 0.46, -0.027, Math.PI, cr);
  for (const [qx, qy] of [[-0.34, 0.12], [0.34, 0.12], [-0.34, 0.8], [0.34, 0.8]]) plane(0.06, 0.06, M.black, qx, qy, -0.029, Math.PI, cr);
  downlights(r, g, 2, 2, 'LT-01');
}
function buildGenset(r, g) {
  // 5 Dec, his "genset area" video (16-21 s): the standby generator in its
  // beige canopy (a CAT set, Allied's yellow badge), its exhaust; the black
  // steel stair going up beside it; terracotta pots, the red wheeled
  // extinguisher; the weathered boundary wall under a green shade net
  stoneGrass(r, g, 321);
  const wm = new THREE.MeshStandardMaterial({color: 0xd9d4c8, roughness: 1});
  wall(r.d, 0, r.d, Math.PI / 2, wm, g, 2.4);
  // 13 Dec, Shamroze: "behind the genset there is one more gate, which can
  // serve as an emergency exit"; then "door nai aik double door Wala gate h
  // like bara gate" -- and his genset video (18.8-19.8 s) shows it: a wide
  // two-leaf gate of white-painted steel sheet with horizontal ribs and a
  // bolt where the leaves meet, the green shade net over it. Shut, as there;
  // an EXIT sign over it (fire_drill.yaml exit genset_gate).
  // Same day, his correction ("genset campus me aeg ... genset k Baad exit wall aegi"):
  // the yard opens to the campus (the smoking area's side); the genset stands
  // in it beside the steel stair, where the yard meets the board room; the
  // gate is in the boundary wall behind it, the street side
  // 14 Dec (Shamroze: the cafe's people come down to the smoking garden "aur genset se bahar niklenge"):
  // the gate is a way out -- its gap is no wall to the walk, and its leaves swing open to the street
  // while a fire drill runs (twinWalk.openGate, from fire_drill.js)
  { const G0 = 3.5, G1 = 5.9, gw = new THREE.Group(); gw.position.set(0, 0, 0); g.add(gw); GATE_LEAVES.length = 0; GATE_LEAVES.open = GATE_LEAVES.open || false;
    box(G0, 2.4, 0.12, wm, G0 / 2, 1.2, 0, gw); box(r.w - G1, 2.4, 0.12, wm, (G1 + r.w) / 2, 1.2, 0, gw);
    if (segRec) { const sa = new THREE.Group(), sb = new THREE.Group(); sb.position.x = G1; gw.add(sa, sb);
      segRec.push({o: sa, len: G0, d: null, h: 2.4}, {o: sb, len: r.w - G1, d: null, h: 2.4}); }
    for (const x of [G0, G1]) box(0.16, 2.42, 0.16, M.dark, x, 1.21, 0, gw);
    const sheet = new THREE.MeshStandardMaterial({color: 0xd9d4c6, roughness: 0.65, metalness: 0.25}), Lf = (G1 - G0 - 0.18) / 2;
    for (const [x0, sd] of [[G0 + 0.08, 1], [G1 - 0.08, -1]]) {        // each leaf from its hinge post
      const lv = new THREE.Group(); lv.position.x = x0; gw.add(lv); GATE_LEAVES.push({p: lv, sd}); const xc = sd * Lf / 2;
      box(Lf, 2.2, 0.05, sheet, xc, 1.17, 0, lv);
      for (const y of [0.32, 0.62, 0.92, 1.22, 1.52, 1.82]) for (const dz of [-0.035, 0.035]) box(Lf - 0.04, 0.035, 0.02, sheet, xc, y, dz, lv);
      for (const dz of [-0.04, 0.04]) { box(Lf, 0.06, 0.03, sheet, xc, 2.24, dz, lv); box(Lf, 0.06, 0.03, sheet, xc, 0.1, dz, lv); }
      box(0.05, 0.14, 0.09, M.dark, -sd * 0.01, 0.35, 0, lv); box(0.05, 0.14, 0.09, M.dark, -sd * 0.01, 1.95, 0, lv);   // hinges
      box(0.025, 0.4, 0.025, M.dark, sd * (Lf - 0.08), 0.22, 0.05, lv);                         // the drop bolt
      if (sd > 0) box(0.34, 0.12, 0.012, new THREE.MeshBasicMaterial({color: 0xc8352b}), Lf * 0.45, 1.67, 0.05, lv);    // the red notice (yard side)
    }
    if (GATE_LEAVES.open) for (const L of GATE_LEAVES) L.p.rotation.y = L.sd * 1.45;   // (a floor drawn again mid-drill)
    const mid = new THREE.Group(); gw.add(mid); GATE_LEAVES.push({p: mid, mid: true}); mid.visible = !GATE_LEAVES.open;
    box(0.03, 2.2, 0.07, M.dark, (G0 + G1) / 2, 1.17, 0, mid);                                      // where the leaves meet
    for (const dz of [-0.06, 0.06]) { box(0.34, 0.05, 0.03, M.dark, (G0 + G1) / 2, 1.08, dz, mid); box(0.12, 0.07, 0.05, M.dark, (G0 + G1) / 2 + 0.11, 1.08, dz, mid); }  // the bolt
    const c = document.createElement('canvas'); c.width = 256; c.height = 96; const x2 = c.getContext('2d');
    x2.fillStyle = '#15803d'; x2.fillRect(0, 0, 256, 96); x2.fillStyle = '#fff'; x2.textAlign = 'center'; x2.textBaseline = 'middle';
    x2.font = '800 50px system-ui, Arial, sans-serif'; x2.fillText('EXIT', 128, 40); x2.font = '700 17px system-ui, Arial, sans-serif'; x2.fillText('EMERGENCY', 128, 79);
    const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.wrapS = THREE.RepeatWrapping; t.repeat.x = -1;   // (the scene is mirrored into place)
    const sm = new THREE.MeshBasicMaterial({map: t});
    for (const [dz, ry] of [[-0.075, Math.PI], [0.075, 0]]) plane(0.72, 0.27, sm, (G0 + G1) / 2, 2.62, dz, ry, gw).castShadow = false;
    box(0.74, 0.29, 0.13, M.dark, (G0 + G1) / 2, 2.62, 0, gw); }
  const net = new THREE.MeshStandardMaterial({color: 0x2f7a55, roughness: 1, transparent: true, opacity: 0.8, side: THREE.DoubleSide});
  plane(r.w, 1.1, net, r.w / 2, 2.95, 0.07, 0, g).castShadow = false;
  // 13 Dec, Shamroze: "gate bana di lekin poori deewar complete nahi kari": the boundary
  // runs on past the yard, behind the steel stair's foot, to the annex's corner -- no
  // gap to the street beside the gate
  { const ax = ANNEX[0] - WT - r.x, zb = -0.75;
    wall(-zb, r.w, 0, Math.PI / 2, wm, g, 2.4); wall(ax - r.w, r.w, zb, 0, wm, g, 2.4); wall(-zb - 0.1, ax, zb, -Math.PI / 2, wm, g, 2.4);
    plane(ax - r.w + 0.06, 1.1, net, (r.w + ax) / 2, 2.95, zb + 0.07, 0, g).castShadow = false;
    plane(-zb, 1.1, net, r.w + 0.07, 2.95, zb / 2, Math.PI / 2, g).castShadow = false; }
  const gs = new THREE.Group(); gs.position.set(4.6, 0, 2.3); gs.rotation.y = Math.PI; g.add(gs);    // (its badge to the campus)
  box(2.9, 0.15, 1.3, M.dark, 0, 0.075, 0, gs);
  if (segRec) for (const [x, z, ry, len] of [[-1.45, -0.65, 0, 2.9], [-1.45, 0.65, 0, 2.9], [-1.45, -0.65, -Math.PI / 2, 1.3], [1.45, -0.65, -Math.PI / 2, 1.3]]) {
    const e = new THREE.Group(); e.position.set(x, 0, z); e.rotation.y = ry; gs.add(e); segRec.push({o: e, len, d: null, h: 1.7});   // (14 Dec: the walk goes round the set, not through it)
  }
  box(2.8, 1.55, 1.2, new THREE.MeshStandardMaterial({color: 0xd8cfb6, roughness: 0.7}), 0, 0.92, 0, gs, 0.05);
  for (const dx of [-0.7, 0.7]) box(1.2, 1.2, 0.01, new THREE.MeshStandardMaterial({color: 0xcfc5aa, roughness: 0.7}), dx, 0.95, -0.605, gs);
  box(0.32, 0.12, 0.01, new THREE.MeshBasicMaterial({color: 0xf2c200}), 0.5, 1.35, -0.612, gs);
  for (let k = 0; k < 6; k++) box(0.5, 0.02, 0.01, M.dark, -1.05, 0.6 + k * 0.1, -0.612, gs);
  cyl(0.07, 0.07, 0.5, M.dark, 1.0, 1.95, 0.2, gs, 12); cyl(0.1, 0.07, 0.06, M.dark, 1.0, 2.22, 0.2, gs, 12);
  asset(gs, r, 'GS-01');   // 9 Dec: a click opens its history (asset_history)
  // the stair beside it is the Commons' steel stair, up to the first floor
  // (9 Dec: drawn once, by stair() -- CSTAIR -- just past this yard's right side)
  pots(g, 2.75, 3.4, 0.01, 1, 3201); pots(g, 0.15, 0.4, 2.4, 6, 3202);
  trolleyExt(g, 2.75, 2.5);                           // (13 Dec: beside the genset, off the gate's way)
  const lt = new THREE.Group(); g.add(lt); halo(4.6, 2.2, 3.4, 0xfff2d0, 0.5, lt); halo(r.w - 1.2, 2.2, 1.0, 0xfff2d0, 0.45, lt); asset(lt, r, 'LT-01');
  people(r, g, [[2.6, 1.4, false]]);
}
function buildSmoking(r, g) {
  // the smoking garden (nvr1 ch12; 5 Dec, his videos): slate squares with
  // grass joints, terracotta pots along the wall under the green shade net,
  // the red wheeled extinguisher, the black steel stair, a tree
  stoneGrass(r, g, 335);
  wall(r.d, 0, r.d, Math.PI / 2, M.wall, g, 2.2);
  plane(r.d, 1.0, new THREE.MeshStandardMaterial({color: 0x2f7a55, roughness: 1, transparent: true, opacity: 0.8, side: THREE.DoubleSide}), 0.07, 2.7, r.d / 2, Math.PI / 2, g).castShadow = false;
  pots(g, 0.2, 0.5, r.d - 1.0, 9, 940);
  trolleyExt(g, 0.9, r.d - 0.4);
  // (the black steel stair is the cafe floor's fire exit: fireWays, from the ground floor's slab)
  tree(r.w * 0.45, r.d * 0.6, 3.0, g, false);
  const lt = new THREE.Group(); g.add(lt); for (const z of [1, 3, 5]) halo(0.9, 0.8, z, 0xfff2d0, 0.4, lt); asset(lt, r, 'LT-01');
  people(r, g, [[2.0, 2.0, false], [2.6, 3.4, false]]);
}
function buildUPS(r, g) {
  // the UPS room: battery racks, the yellow-and-black UPS cabinet, the orange suppression ball, white cabinets
  wall(r.w, 0, r.d, 0, M.wall, g); wall(r.d, 0, r.d, Math.PI / 2, M.wall, g); wall(r.d, r.w, 0, -Math.PI / 2, M.wall, g);
  const ups = new THREE.Group(); g.add(ups);
  box(0.6, 1.8, 0.7, new THREE.MeshStandardMaterial({color: 0xe8c22c, roughness: 0.6}), 0.4, 0.9, 0.6, ups); box(0.62, 0.6, 0.72, M.black, 0.4, 1.5, 0.6, ups);
  for (let k = 0; k < 5; k++) for (let j = 0; j < 4; j++) box(0.22, 0.2, 0.3, new THREE.MeshStandardMaterial({color: 0xf08a24}), 0.35, 0.2 + k * 0.32, 1.25 + j * 0.3, ups);
  asset(ups, r, 'UP-01'); halo(0.8, 1.2, 1.2, 0xffd08a, 0.7, g);
  const ball = new THREE.Mesh(new THREE.SphereGeometry(0.28, 16, 12), new THREE.MeshStandardMaterial({color: 0xf0511f, roughness: 0.5})); ball.position.set(0.6, 2.55, 1.0); g.add(ball);
  box(0.55, 2.1, 1.8, M.locker, r.w - 0.3, 1.05, r.d / 2, g, 0.02);
  downlights(r, g, 1, 1, 'LT-01'); people(r, g, [[2.0, 1.2, false]]);
}

// 5 Dec, Shamroze's walk of the ground floor: the lane off the courtyard to the
// left-most rooms and the passage behind the offices -- the courtyard's dark
// timber-look planks, white walls where no room's glass is, downlights
function buildLane(r, g) {
  if (!floorOfRoom(r)) { const planks = tex(256, 256, (c, w, h) => { const q = rnd(171); for (let y = 0; y < h; y += 32) for (let x = -(y / 32 % 2) * 96; x < w; x += 192) {
    const v = 62 + q() * 18; c.fillStyle = 'rgb(' + v + ',' + (v - 3) + ',' + (v - 6) + ')'; c.fillRect(x + 1, y + 1, 190, 30); } }, [r.w / 2.4, r.d / 2.4]);
  const fl = plane(r.w, r.d, new THREE.MeshStandardMaterial({map: planks, roughness: 0.55}), r.w / 2, 0.004, r.d / 2, 0, g); fl.rotation.x = -Math.PI / 2; fl.castShadow = false; }
  const n = Math.max(2, Math.round(Math.max(r.w, r.d) / 2.5));
  downlights(r, g, n, r.w > r.d ? n : 1, 'LT-01');
  people(r, g, [[r.w / 2, r.d / 2, false], [r.w * 0.25, r.d * 0.3, false]]);
}
// 5 Dec, his overview video (9-30 s) and the commons one: the garden between
// the Reception's annex and the building -- lawn, the diamond-laid slate path
// from the annex's back door to the building's, two pools in raised stone
// walls with succulents and pebbles on their rims, palms, a planted bed along
// the building's white front
function buildGarden(r, g) {
  const lawn = M.lawn.clone(); lawn.map = M.lawn.map.clone(); lawn.map.repeat.set(r.w / 2, r.d / 2); lawn.map.needsUpdate = true;
  const f = plane(r.w, r.d, lawn, r.w / 2, 0.005, r.d / 2, 0, g); f.rotation.x = -Math.PI / 2; f.castShadow = false;
  // the path: grey slate squares set on the diagonal, grass in the joints
  // (everything placed as a share of the garden's width, drawn first 29.4 m)
  const W = r.w, px = W * 0.476, pw = 1.8;
  const dia = tex(256, 256, (c, w, h) => { c.fillStyle = '#5d7a3a'; c.fillRect(0, 0, w, h); const q = rnd(977);
    c.save(); c.translate(w / 2, h / 2); c.rotate(Math.PI / 4); for (let y = -h; y < h; y += 58) for (let x = -w; x < w; x += 58) { const v = 120 + q() * 40;
      c.fillStyle = 'rgb(' + v + ',' + (v + 3) + ',' + (v + 8) + ')'; c.fillRect(x + 4, y + 4, 50, 50); } c.restore(); }, [pw / 1.2, r.d / 1.2]);
  const pth = plane(pw, r.d, new THREE.MeshStandardMaterial({map: dia, roughness: 0.9}), px, 0.009, r.d / 2, 0, g); pth.rotation.x = -Math.PI / 2; pth.castShadow = false;
  // the two pools: a raised wall of pale stone, dark still water, plants and pebbles on the rim
  const stone = tex(128, 128, (c, w, h) => { c.fillStyle = '#cfc8ba'; c.fillRect(0, 0, w, h); const q = rnd(981);
    for (let y = 0; y < h; y += 32) for (let x = -(y / 32 % 2) * 32; x < w; x += 64) { const v = 180 + q() * 40; c.fillStyle = 'rgb(' + v + ',' + (v - 6) + ',' + (v - 16) + ')'; c.fillRect(x + 1, y + 1, 62, 30); } }, [3, 1]);
  const stoneM = new THREE.MeshStandardMaterial({map: stone, roughness: 0.95});
  const water = new THREE.MeshStandardMaterial({color: 0x1f4a52, roughness: 0.04, metalness: 0.35, emissive: 0x0b2a33, emissiveIntensity: 0.4});
  const pebble = new THREE.MeshStandardMaterial({color: 0xe8e2d6, roughness: 0.7});
  for (const [x0, x1] of [[W * 0.082, W * 0.36], [W * 0.612, W * 0.891]]) {
    const z1 = r.d - 1.5, z0 = Math.max(1.2, z1 - 3.7), wl = 0.35, hw = 0.6, cxp = (x0 + x1) / 2, czp = (z0 + z1) / 2;
    for (const [w, d, x, z] of [[x1 - x0, wl, cxp, z0 + wl / 2], [x1 - x0, wl, cxp, z1 - wl / 2], [wl, z1 - z0, x0 + wl / 2, czp], [wl, z1 - z0, x1 - wl / 2, czp]])
      box(w, hw, d, stoneM, x, hw / 2, z, g);
    const wp = plane(x1 - x0 - 2 * wl, z1 - z0 - 2 * wl, water, cxp, hw - 0.12, czp, 0, g); wp.rotation.x = -Math.PI / 2; wp.castShadow = false;
    const q = rnd(983 + Math.round(x0));
    for (let i = 0; i < 9; i++) { const t = q(), onLong = q() < 0.7, x = onLong ? x0 + 0.3 + t * (x1 - x0 - 0.6) : (q() < 0.5 ? x0 : x1) + (q() < 0.5 ? 0.17 : -0.17), z = onLong ? (q() < 0.5 ? z0 : z1) + (q() < 0.5 ? 0.17 : -0.17) : z0 + 0.3 + t * (z1 - z0 - 0.6);
      const c = clump(0.16 + q() * 0.1, 985 + i + Math.round(x0)); c.position.set(x, hw + 0.15, z); c.scale.y = 1.3; g.add(c); bed(c); }
    for (let i = 0; i < 14; i++) { const p = new THREE.Mesh(new THREE.SphereGeometry(0.05 + q() * 0.04, 8, 6), pebble); p.scale.y = 0.6; p.position.set(x0 + q() * (x1 - x0), hw + 0.02, q() < 0.5 ? z0 + 0.12 : z1 - 0.12); g.add(p); }
  }
  const palms = [[W * 0.04, 0.9], [W * 0.408, r.d - 0.8], [W * 0.554, 0.9], [W * 0.946, r.d - 0.9], [W * 0.966, 1.4]];
  if (r.d > 9) palms.push([W * 0.2, r.d * 0.32], [W * 0.78, r.d * 0.36]);   // a deep lawn: two more on its front half
  for (const [x, z] of palms) tree(x, z, 2.8, g, true);
  bushes(0.3, r.d - 0.6, W * 0.374, 0.5, g, 6); bushes(W * 0.585, r.d - 0.6, W * 0.401, 0.5, g, 6);
  people(r, g, [[px, r.d / 2, false], [px + 0.4, 1.6, false]]);
}
// the building's own way in from the garden: the lobby "where the sofas are"
// (his walk) -- glass onto the garden with its door, glossy white tiles, two
// sofa sets facing over low oak tables on grey rugs, planters, pendants;
// behind it the courtyard
function buildHall(r, g) {
  if (is141) lightTiles(r, g, 919);
  const mid = r.w / 2;
  { const fw = glassWall(r.w, 0, 0, 0, g, mid - 0.9, mid + 0.9), wf = new THREE.MeshStandardMaterial({color: 0xf0f0ed, roughness: 0.35, metalness: 0.25});
    for (const m of fw.children) if (m.material === M.frame) m.material = wf; }          // (15 Dec, his photos 24-25: white frames)
  // 15 Dec, his phone photos 24-27 and 149-152: in the front's glass the way in is a tall timber
  // pivot door -- horizontal boards, a long steel pull bar -- under a white head; drawn standing
  // open into the building (the front's own 'gap', plan x 11.15-12.65, 0.8-1.05 m before this glass)
  { const X0 = 11.15 - r.x, X1 = 12.65 - r.x, zf = BUILDING[1] - WT / 2 - r.z, dh = 2.42;
    const tg = muv(new THREE.BoxGeometry(X1 - X0, H - dh, WT), -(H - dh) / 2), tr = new THREE.Mesh(tg, SM.render);
    tr.position.set((X0 + X1) / 2, (H + dh) / 2, zf); tr.castShadow = tr.receiveShadow = true; g.add(tr);
    for (const x of [X0 + 0.03, X1 - 0.03]) box(0.06, dh, WT + 0.02, M.chrome, x, dh / 2, zf, g);
    const Lw = X1 - X0 - 0.1, pv = new THREE.Group(); pv.position.set(X1 - 0.2, 0, zf); pv.rotation.y = 1.35; g.add(pv);
    box(Lw, dh - 0.02, 0.06, RS.slat, -Lw / 2 + 0.15, dh / 2, 0, pv);       // (23 Dec: the oak itself, his photo)
    for (const s of [-1, 1]) { box(0.035, 1.75, 0.035, M.chrome, -Lw + 0.45, 1.05, s * 0.1, pv); for (const y of [0.25, 1.85]) box(0.025, 0.025, 0.07, M.chrome, -Lw + 0.45, y, s * 0.065, pv); } }
  wall(r.d, 0, r.d, Math.PI / 2, M.wall, g); wall(r.d, r.w, 0, -Math.PI / 2, M.wall, g);
  // 23 Dec, his photos and lobby video of this very room: no sofas, no rugs, no pots -- on the left as you come
  // in two petrol blue armchairs against the white wall, the glass-topped table with its bed of moss, the
  // hexagon pendant, a black standing screen in the front corner, the split AC over the front, and at the
  // back two openings between white piers onto the courtyard
  armchair(0.72, 1.75, Math.PI / 2 + 0.12, g); armchair(0.72, 2.7, Math.PI / 2 - 0.05, g);
  mossTable(2.05, 2.2, Math.PI / 2, g);
  asset(hexPendant(2.5, 2.1, g), r, 'LT-01');
  { const k = new THREE.Group(); k.position.set(0.72, 0, 0.62); k.rotation.y = 0.35; g.add(k);
    box(0.86, 1.92, 0.07, RS.black, 0, 1.0, 0, k, 0.012); plane(0.76, 1.42, RS.screen, 0, 1.2, 0.037, 0, k); box(0.8, 0.03, 0.42, RS.black, 0, 0.015, 0, k); }
  splitShape(box(1.0, 0.3, 0.22, M.white, 3.2, 2.62, 0.16, g, 0.04));
  for (const [x, w] of [[1.95, 0.46], [5.75, 0.5], [r.w - 0.2, 0.4]]) { box(w, H, 0.4, M.wall, x, H / 2, r.d - 0.2, g); box(w + 0.03, 0.1, 0.43, RS.skG, x, 0.05, r.d - 0.2, g); }
  box(r.w, 0.34, 0.38, M.wall, r.w / 2, H - 0.17, r.d - 0.2, g);
  downlights(r, g, 6, 3, 'LT-02');
  people(r, g, [[0.72, 1.75, true], [0.72, 2.7, true], [mid, 0.9, false]]);
}
// the washroom by the Admin room (his walk; no camera): white wall tiles, grey
// floor tiles, two cubicles in grey laminate, the basin counter with its mirror
function buildWashroom(r, g) {
  lightTiles(r, g, 913);
  const wt = tex(256, 256, (c, w, h) => { c.fillStyle = '#f2f2ef'; c.fillRect(0, 0, w, h); c.fillStyle = '#d6d6d2';
    for (let i = 0; i <= w; i += 32) { c.fillRect(i - 1, 0, 2, h); c.fillRect(0, i - 1, w, 2); } }, [2, 2]);
  const wm = new THREE.MeshStandardMaterial({map: wt, roughness: 0.4});
  wall(r.w, 0, r.d, 0, wm, g); wall(r.d, 0, r.d, Math.PI / 2, wm, g); wall(r.d, r.w, 0, -Math.PI / 2, wm, g);
  wall(r.w - 1.1, 1.1, 0, 0, wm, g);                         // the front wall, its door on the left
  box(0.9, 2.1, 0.05, M.oak, 0.6, 1.05, 0.03, g);
  const lam = new THREE.MeshStandardMaterial({color: 0x8d9399, roughness: 0.5});
  const cw = Math.min(1.1, (r.w - 0.4) / 2), cd = 1.5;
  for (let i = 0; i < 2; i++) { const x0 = r.w - 0.1 - (i + 1) * cw;
    box(0.03, 2.0, cd, lam, x0, 1.05, r.d - cd / 2 - 0.06, g);                       // partition
    box(cw - 0.06, 1.9, 0.03, lam, x0 + cw / 2, 1.05, r.d - cd - 0.06, g);          // door
    box(0.38, 0.4, 0.55, M.white, x0 + cw / 2, 0.2, r.d - 0.4, g, 0.06); }           // WC
  // the basin counter on the left wall, its mirror above
  box(0.55, 0.06, 1.6, M.dark, 0.36, 0.85, 1.6 + 0.4, g);
  for (const z of [1.55, 2.45]) cyl(0.18, 0.12, 0.12, M.white, 0.36, 0.91, z, g, 20);
  box(0.02, 0.9, 1.6, new THREE.MeshPhysicalMaterial({color: 0xdfe8ee, roughness: 0.05, metalness: 0.8}), 0.075, 1.6, 2.0, g);
  box(0.12, 0.3, 0.22, M.white, 0.12, 1.2, 3.1, g, 0.03);                            // the hand dryer
  downlights(r, g, 2, 1, 'LT-01'); people(r, g, [[0.9, 2.0, false]]);
}

// 13 Dec (Shamroze: "pictures Dekho wooden type brown stairs hyn ... wese bnao
// same for gf to 1st then 1st to cafe"; his first-floor video 1-20 s, the cafe
// floor's 0-18 s): the stairs between the floors as they are -- a U of white
// plastered flights clad in reddish-brown timber, treads and risers alike, a
// black steel rail over glass along the well, the half landing between the
// flights. Flight A rises from its foot (z = o.zA, going o.s along z) to the
// landing on the floor below's fill; flight B, a sloped slab, rises back the
// other way to the top, a whole floor (LEVEL) up.
let WOOD = null;
function stairWood() {
  if (!is141) return WOOD || (WOOD = {tread: RS.stairwood, riser: RS.stairwood});
  if (!WOOD) { const tread = M.oak.clone(); tread.color = new THREE.Color(0xb4683c); tread.roughness = 0.45;
    WOOD = {tread, riser: new THREE.MeshStandardMaterial({color: 0x6e3b22, roughness: 0.6})}; }
  return WOOD;
}
function woodU(g, o) {
  const {tread, riser} = stairWood(), {xa, xb, fw, zA, s, n, run} = o, rise = LEVEL / (2 * n + 2), y0 = o.y0 || 0;
  const zB = zA + s * n * run, mid = y0 + (n + 1) * rise, top = y0 + LEVEL, side = Math.sign(xa - xb);
  const step = (x, zc, y, face, solid) => {          // its white core, the timber tread with a nosing, the riser
    const b = solid ? y - 0.035 - y0 : rise + 0.2;
    box(fw, b, run, M.wall, x, y - 0.035 - b / 2, zc, g);
    box(fw, 0.035, run + 0.025, tread, x, y - 0.0175, zc + face * 0.0125, g);
    box(fw, rise - 0.035, 0.014, riser, x, y - 0.035 - (rise - 0.035) / 2, zc + face * (run / 2 + 0.007), g);
  };
  for (let k = 1; k <= n; k++) {
    step(xa, zA + s * (k - 0.5) * run, y0 + k * rise, -s, true);
    step(xb, zB - s * (k - 0.5) * run, mid + k * rise, s, !!o.solidB);
  }
  const xm = (xa + xb) / 2, W = Math.abs(xa - xb) + fw, ld = Math.abs(o.land - zB), lz = (o.land + zB) / 2;
  box(W, mid - 0.035 - y0, ld, M.wall, xm, (y0 + mid - 0.035) / 2, lz, g);           // the half landing
  box(W, 0.035, ld, tread, xm, mid - 0.0175, lz, g);
  const ang = Math.atan2(rise, run), T = 0.16, L = n * run / Math.cos(ang), tc = n * run / 2;
  if (!o.solidB) box(fw, T, L, M.wall, xb, mid - 0.235 + tc * rise / run - T / 2 / Math.cos(ang), zB - s * tc, g).rotation.x = s * ang;   // B's soffit
  if (o.top != null) { const tw = o.topFull ? W : fw, tx = o.topFull ? xm : xb, td = Math.abs(o.top - zA), tz = (o.top + zA) / 2;
    box(tw, 0.22, td, M.wall, tx, top - 0.145, tz, g); box(tw, 0.035, td, tread, tx, top - 0.0175, tz, g); }
  const rail = (x, za, ya, zb, yb) => { if (zb < za) [za, ya, zb, yb] = [zb, yb, za, ya];
    const Lr = Math.hypot(zb - za, yb - ya), grp = new THREE.Group(); grp.position.set(x, (ya + yb) / 2, (za + zb) / 2); grp.rotation.x = -Math.atan2(yb - ya, zb - za); g.add(grp);
    box(0.05, 0.05, Lr, M.black, 0, 0.92, 0, grp); box(0.04, 0.04, Lr, M.black, 0, 0.06, 0, grp);
    box(0.012, 0.8, Lr - 0.08, M.glass, 0, 0.49, 0, grp).castShadow = false;
    for (const t of [0.03, 0.5, 0.97]) box(0.035, 0.92, 0.035, M.black, x, ya + (yb - ya) * t + 0.46, za + (zb - za) * t, g); };
  const wa = xa - side * (fw / 2 - 0.03), wb = xb + side * (fw / 2 - 0.03);
  rail(wa, zA + s * 0.5 * run, y0 + rise, zB - s * 0.5 * run, y0 + n * rise);
  rail(wb, zB - s * 0.5 * run, mid + rise, zA + s * 0.5 * run, mid + n * rise);
  if (o.side) rail(wb, zA, top, o.top, top);                                  // round the well at the top
  if (o.edge) { box(fw, 0.8, 0.012, M.glass, xa, top + 0.49, zA, g).castShadow = false; box(fw, 0.05, 0.05, M.black, xa, top + 0.92, zA, g); }
}
// the H Stairs' U in its own frame: x across from the lobby's side, z from the
// front (the garden side). In at the back from the lobby, A up toward the
// front on the far side, the half landing under the window, B back up on the
// lobby's side to the first floor at the back (his video: the landing's
// window looks onto the garden; the top opens on the corridor by the void)
const HSU = {n: 9, run: 0.28, foot: 1.2, well: 0.2};
function hsuPlan(w, d) {
  const fw = (w - 0.08 - HSU.well) / 2;
  // (B on its fill too: the GCR room, drawn under the stairs, showed through under it)
  return {xa: w - 0.04 - fw / 2, xb: 0.04 + fw / 2, fw, zA: d - HSU.foot, s: -1, n: HSU.n, run: HSU.run, land: 0.12, top: d + 0.55, side: true, solidB: true};
}
// the Cafe Stairs' U (the first floor up to the cafe floor), in that room's frame
function cafePlan(r) {
  const fw = (r.w - 0.32) / 2;
  return {xa: r.w - 0.06 - fw / 2, xb: 0.06 + fw / 2, fw, zA: 1.1, s: 1, n: 9, run: 0.27, land: r.d - 0.06, edge: true};
}

function buildGeneric(r, g) {
  // a place drawn from the plan alone, by its kind, until its camera or the
  // videos give it its real things: parking (bays and cars), streets and
  // yards (asphalt or paving), plant (a pad and its machines), stairs (steps),
  // small rooms (walls and a door)
  const k = r.plan_kind || '', flat = (mat, rep) => { const m = mat.clone(); m.map = m.map.clone(); m.map.repeat.set(r.w / rep, r.d / rep); m.map.needsUpdate = true;
    const p = plane(r.w, r.d, m, r.w / 2, 0.004, r.d / 2, 0, g); p.rotation.x = -Math.PI / 2; p.castShadow = false; };
  const lt = new THREE.Group(); g.add(lt);
  if (k === 'parking') {
    flat(M.asphalt, 2.5);
    for (let i = 0; i <= Math.floor(r.w / 2.6); i++) box(0.08, 0.005, Math.min(4.8, r.d - 0.4), M.white, 0.2 + i * 2.6, 0.01, r.d / 2, g).castShadow = false;
    for (let i = 0; i < Math.min(2, Math.floor(r.w / 2.6)); i++) { const c = new THREE.Group(); g.add(c); c.position.set(1.5 + i * 2.6, 0, r.d / 2);
      box(1.7, 0.55, 3.9, M.car, 0, 0.5, 0, c, 0.15); box(1.55, 0.45, 2.2, M.car, 0, 1.0, -0.1, c, 0.12); }
  } else if (k === 'outside' || k === 'entrance') {
    flat(r.d > 4.5 && r.w > 8 ? M.asphalt : M.pavers, r.d > 4.5 && r.w > 8 ? 2.5 : 0.8);
    if (r.w > 3 && r.d > 3) tree(r.w * 0.7, r.d * 0.5, 2.6, g, r.w > 6);
  } else if (k === 'plant' && !/solar/i.test(r.name)) {
    flat(M.concrete, 2);
    for (let i = 0; i < Math.min(3, Math.floor(r.w / 1.8)); i++) box(1.4, 1.5, 1.0, new THREE.MeshStandardMaterial({color: i ? 0x9aa1a8 : 0xd9b23a, roughness: 0.6, metalness: 0.3}), 1.0 + i * 1.8, 0.75, r.d / 2, g, 0.04);
  } else if (k === 'stairs' && /H Stairs/i.test(r.name) && !(r.level || 0)) {
    woodU(g, hsuPlan(r.w, r.d));                       // (the U above; the walk's hsPath follows it)
    // the window over the half landing, onto the garden
    const wl = r.w - 0.6;
    plane(wl, 0.6, new THREE.MeshStandardMaterial({color: 0xcfe6f2, emissive: 0xbfdcec, emissiveIntensity: 0.35, roughness: 0.2}), r.w / 2, 2.52, 0.15, 0, g).castShadow = false;
    for (const dx of [-wl / 2, 0, wl / 2]) box(0.04, 0.64, 0.05, M.dark, r.w / 2 + dx, 2.52, 0.16, g);
    box(wl + 0.04, 0.04, 0.05, M.dark, r.w / 2, 2.84, 0.16, g); box(wl + 0.1, 0.05, 0.14, M.white, r.w / 2, 2.2, 0.2, g);
  } else if (k === 'stairs') {
    // 13 Dec (Shamroze: "stairs broken h"): the flight rises a whole floor (LEVEL),
    // so its top step is level with the floor above -- it stopped 0.9 m short
    const n = Math.max(6, Math.floor(r.d / 0.3)), rise = LEVEL / n;
    for (let i = 0; i < n; i++) box(r.w - 0.4, rise * (i + 1), 0.3, M.wall, r.w / 2, rise * (i + 1) / 2, 0.2 + i * 0.3, g);
  } else if (/solar/i.test(r.name)) {
    flat(M.concrete, 2);
    for (let i = 0; i < Math.floor(r.w / 1.2); i++) { const p = box(1.0, 0.04, 1.7, new THREE.MeshStandardMaterial({color: 0x1d2b4a, roughness: 0.3, metalness: 0.4}), 0.7 + i * 1.2, 0.8, r.d / 2, g); p.rotation.x = -0.35; }
  } else {
    wall(r.w, 0, r.d, 0, M.wall, g); wall(r.d, 0, r.d, Math.PI / 2, M.wall, g);
    if (/wash|ablution/i.test(r.name)) for (let i = 0; i < Math.min(4, Math.floor(r.w / 0.9)); i++) { box(0.5, 0.15, 0.4, M.white, 0.5 + i * 0.9, 0.85, r.d - 0.3, g); cyl(0.02, 0.02, 0.25, M.chrome, 0.5 + i * 0.9, 1.05, r.d - 0.12, g); }
    if (/shoe/i.test(r.name)) box(r.w - 0.4, 0.9, 0.35, M.oak, r.w / 2, 0.45, r.d - 0.25, g);
  }
  for (let i = 0; i < Math.min(3, Math.max(1, Math.floor(r.w / 3))); i++) halo(0.8 + i * 3, k === 'parking' || k === 'outside' || k === 'plant' ? 2.6 : 2.7, r.d / 2, 0xfff2d0, 0.5, lt);
  asset(lt, r, 'LT-01');
  people(r, g, [[r.w / 2, r.d / 2, false], [r.w / 3, r.d / 3, false]]);
}

function buildBoard(r, g) {
  // walls: beige panels; the TV wall on the left. 5 Dec, his "entrance +
  // reception + boardroom" video (78-87 s): the panels' joints, the black
  // speaker either side of the TV and the camera under it, the long
  // whiteboard with navy bands under the AC, the beige roller blinds
  const pan = tex(256, 256, (c, w, h) => { c.fillStyle = '#ebe6dd'; c.fillRect(0, 0, w, h); const q = rnd(1481);          // (23 Dec, his photos 48-60: off-white felt panels, 0.9 x 0.6 m, a thin joint)
    for (let i = 0; i < 1500; i++) { const v = q() < 0.5 ? 255 : 150; c.fillStyle = 'rgba(' + v + ',' + v + ',' + (v - 12) + ',.10)'; c.fillRect(q() * w, q() * h, 1 + q() * 2, 1); }
    c.fillStyle = 'rgba(130,120,104,.75)'; c.fillRect(0, h - 2, w, 2); c.fillRect(w - 1.4, 0, 1.4, h); }, [r.d / 0.92, H / 0.6]);
  const beige = new THREE.MeshStandardMaterial({map: pan, roughness: 0.85});
  wall(r.d, 0, r.d, Math.PI / 2, beige, g);
  const tv = new THREE.Group(); g.add(tv);
  box(0.07, 1.15, 2.0, M.black, 0.08, 1.6, 2.8, tv);
  plane(1.92, 1.08, M.screen, 0.12, 1.6, 2.8, Math.PI / 2, tv);
  for (const dz of [-1.35, 1.35]) box(0.05, 0.34, 0.11, M.black, 0.09, 1.7, 2.8 + dz, tv, 0.02);
  box(0.09, 0.07, 0.2, M.dark, 0.1, 0.95, 2.8, tv);
  asset(tv, r, 'TV-01'); halo(0.3, 1.6, 2.8, 0xfff6e0, 0.8, g);
  // back: glass onto the garden (its picture only in the room's own view:
  // on a floor or the whole building the real garden is there -- 5 Dec night)
  const bd = plane(r.w + 4, 3.2, M.garden, r.w / 2, 1.5, r.d + 1.6, Math.PI, g);
  bd.userData.noAO = true; bd.userData.backdrop = r.name; backdropList.push(bd); bd.visible = view === r.name;
  glassWall(r.w, r.w, r.d, Math.PI, g);
  for (let i = 0; i < 5; i++) { const p = new THREE.Group(); g.add(p);
    cyl(0.18, 0.15, 0.4, M.white, 0.8 + i * 1.2, 0.2, r.d + 0.5, p);
    const b = clump(0.4, 950 + i); b.position.set(0.8 + i * 1.2, 0.75, r.d + 0.5); p.add(b); }
  // the blinds, a third of the way down the garden glass
  box(r.w - 0.3, 0.1, 0.1, M.white, r.w / 2, H - 0.12, r.d - 0.12, g);
  plane(r.w - 0.4, 0.75, new THREE.MeshStandardMaterial({color: 0xe8decd, roughness: 1, transparent: true, opacity: 0.92, side: THREE.DoubleSide}), r.w / 2, H - 0.55, r.d - 0.1, Math.PI, g).castShadow = false;
  // right: the coffee cabinet with its machine and blue tiles, the door into
  // the Reception (9 Dec, Shamroze: that is the way in -- the front glass has
  // none), then the whiteboard and the AC
  const rc = D.rooms.find(x => x.kind === 'reception' && !(x.level || 0) && x.opens === '+z');
  let bd0 = 2.15, bd1 = 3.05;
  if (rc) { bd0 = rc.z + rc.d - RECEP_BOARD[1] - r.z; bd1 = rc.z + rc.d - RECEP_BOARD[0] - r.z; }
  bd0 = Math.max(2.0, Math.min(r.d - 1.3, bd0)); bd1 = Math.max(bd0 + 0.8, Math.min(r.d - 0.3, bd1));
  doorWall(r.d, r.w, 0, -Math.PI / 2, beige, g, bd0, bd1);
  // 10 Dec, Shamroze's photos 43-63: the long wall across from the garden
  // glass is solid -- beige panels, the whiteboard most of its length with
  // navy bands, the split AC over it (it was drawn as glass, the board on
  // the short wall by the door). It is cut away when the view looks in from
  // its side, as the building's own walls are.
  const pan2 = pan.clone(); pan2.repeat.set(r.w / 0.92, H / 0.6); pan2.needsUpdate = true;
  const fw = wall(r.w, 0, 0, 0, new THREE.MeshStandardMaterial({map: pan2, roughness: 0.85}), g);
  const P0 = rooms[r.name]; if (P0 && !P0.opens) { fw.userData.cut = true; cutWalls.push({g: fw, n: [0, -1], p: [P0.x + P0.w / 2, P0.z]}); }
  const wbx = r.w / 2 - 0.1, wbl = Math.min(4.2, r.w - 2.0);
  const wb = tex(512, 192, (c, w, h) => { c.fillStyle = '#f4f6f6'; c.fillRect(0, 0, w, h); c.strokeStyle = 'rgba(40,110,80,.45)'; c.lineWidth = 2; const q = rnd(1478);
    for (let k = 0; k < 22; k++) { const x = 20 + q() * (w - 80), y = 30 + q() * (h - 60); c.beginPath(); c.moveTo(x, y); c.lineTo(x + 20 + q() * 60, y + (q() - 0.5) * 10); c.stroke(); } });
  plane(wbl, 1.05, new THREE.MeshStandardMaterial({map: wb, roughness: 0.3}), wbx, 1.55, 0.075, 0, g);
  for (const y of [2.1, 1.0]) plane(wbl, 0.11, new THREE.MeshStandardMaterial({color: 0x23356b, roughness: 0.6}), wbx, y, 0.08, 0, g);
  // the small round side table with a plant, and the bin, in the corner
  cyl(0.22, 0.22, 0.03, M.white, r.w - 0.4, 0.6, r.d - 0.55, g); cyl(0.015, 0.015, 0.6, M.black, r.w - 0.4, 0.3, r.d - 0.55, g, 6);
  const sp = clump(0.12, 1479); sp.position.set(r.w - 0.4, 0.72, r.d - 0.55); g.add(sp);
  cyl(0.1, 0.1, 0.3, M.chrome, r.w - 0.3, 0.15, r.d - 0.95, g, 14);
  // (23 Dec, photos 45-47, 63-64: four plain oak doors on a dark kick, a thick white stone top, the tiles right up)
  box(0.55, 0.78, 1.6, RS.oakT, r.w - 0.3, 0.47, 1.1, g); box(0.5, 0.08, 1.58, RS.skD, r.w - 0.28, 0.04, 1.1, g);
  for (let i = 1; i < 4; i++) box(0.006, 0.78, 0.007, RS.black, r.w - 0.576, 0.47, 0.3 + i * 0.4, g);
  box(0.6, 0.06, 1.62, RS.skW, r.w - 0.3, 0.89, 1.1, g);
  // (photos 46-48, 64-66) the niche: blue tiles up to the shelves' top, two
  // oak shelves, its sides a red-orange panel
  tileSheet(1.6, 1.5, r.w - 0.068, 1.67, 1.1, -Math.PI / 2, g, 0.25, 0.25);
  for (const y of [1.5, 1.95]) box(0.3, 0.032, 1.6, RS.oakT, r.w - 0.22, y, 1.1, g);
  const nich = RS.lacq || (RS.lacq = plainS(0xbd4431, 0.5));
  for (const z of [0.28, 1.92]) box(0.62, 2.4, 0.04, nich, r.w - 0.31, 1.2, z, g);
  { const sp2 = clump(0.1, 1480); sp2.position.set(r.w - 0.22, 1.62, 1.6); g.add(sp2);
    for (let i = 0; i < 3; i++) box(0.12, 0.16, 0.1, [M.white, M.dark, M.chairOrange][i], r.w - 0.22, 2.05, 0.6 + i * 0.25, g); }
  const cm = new THREE.Group(); g.add(cm);
  box(0.4, 0.5, 0.32, RS.black, r.w - 0.3, 1.17, 0.72, cm, 0.02); box(0.012, 0.15, 0.24, RS.screen, r.w - 0.505, 1.32, 0.72, cm); box(0.02, 0.05, 0.3, RS.steel, r.w - 0.505, 1.18, 0.72, cm); box(0.12, 0.03, 0.26, RS.steel, r.w - 0.55, 0.935, 0.72, cm); box(0.05, 0.07, 0.08, RS.steel, r.w - 0.53, 1.12, 0.72, cm);
  box(0.28, 0.02, 0.38, RS.black, r.w - 0.32, 0.93, 1.25, g); for (let i = 0; i < 8; i++) cyl(0.034, 0.028, 0.075, i % 3 ? M.white : RS.velvet, r.w - 0.38 + (i % 2) * 0.1, 0.978, 1.12 + (i >> 1) * 0.085, g, 10);
  asset(cm, r, 'CF-01'); halo(r.w - 0.5, 1.25, 0.8, 0xfff6e0, 0.6, g);
  const ac = box(1.0, 0.3, 0.22, new THREE.MeshStandardMaterial({color: 0xf4f4f2, transparent: true, opacity: 0.55}), wbx + wbl / 2 - 0.9, 2.6, 0.13, g, 0.04);
  asset(ac, r, 'AC-01'); acHalo(r, 'AC-01', wbx + wbl / 2 - 0.9, 2.6, 0.4, g);
  // the long dark table and its ten chairs
  // (23 Dec, his photos 53-62: three black tops side by side, a flap over the sockets in the middle of each, black
  // steel loops for legs, a box of tissues or two -- no laptops)
  for (let i = 0; i < 3; i++) { box(4.4 / 3 - 0.005, 0.035, 1.3, RS.tableK || (RS.tableK = plainS(0x1f2022, 0.34)), 1.2 + (i + 0.5) * 4.4 / 3, 0.7525, 2.8, g); box(0.62, 0.004, 0.13, RS.black, 1.2 + (i + 0.5) * 4.4 / 3, 0.772, 2.8, g); }
  for (const dx of [-1.95, 0, 1.95]) { for (const z of [-0.5, 0.5]) box(0.07, 0.72, 0.05, RS.black, 3.4 + dx, 0.375, 2.8 + z, g); box(0.07, 0.03, 1.05, RS.black, 3.4 + dx, 0.018, 2.8, g); box(0.07, 0.04, 1.05, RS.black, 3.4 + dx, 0.71, 2.8, g); }
  tissues(2.4, 0.771, 2.62, 0.3, g); tissues(4.3, 0.771, 2.95, -0.2, g); box(0.26, 0.018, 0.09, RS.black, 3.3, 0.78, 2.6, g).castShadow = false;
  for (let i = 0; i < 5; i++) for (const s of [-1, 1]) {
    officeChair(1.7 + i * 0.85, 2.8 + s * 0.95, s < 0 ? Math.PI : 0, g, M.chairOrange, M.white);

  }
  // the two black bar pendants
  const pend = new THREE.Group(); g.add(pend);
  for (const pz of [2.45, 3.15]) { box(4.0, 0.075, 0.055, M.black, 3.4, 2.56, pz, pend);           // (two long bars side by side over the table)
    for (const px of [1.8, 3.4, 5.0]) cyl(0.004, 0.004, 0.31, M.black, px, 2.75, pz, pend, 5);
    box(3.96, 0.008, 0.04, M.shelfLight, 3.4, 2.52, pz, pend); }
  asset(pend, r, 'LT-01');
  downlights(r, g, 6, 3, 'LT-02');
  people(r, g, [[1.7, 1.85, true], [2.55, 3.75, true], [3.4, 1.85, true], [4.25, 3.75, true], [5.1, 1.85, true], [1.7, 3.75, true], [5.6, 0.6, false]]);
}

// the counted people: as many figures as the loop counted, at the room's
// usual places (anonymous: shapes, never faces). 7 Dec (Shamroze: "jo camera
// picture me arahe hyn unko to 1 dam live krdo"): every one counted, not only
// as many as the room has usual places -- the rest on its free chairs, then
// standing -- and where a camera is joined to the plan, where the camera sees
// their feet (r.pts, plan metres). Kept per place, so the live layer
// (applyLive) can set them again without building the room again.
const crowd = {};
function people(r, g, spots) {
  crowd[r.name] = {r, g, spots}; measureSeats(g);
  placePeople(r.name);
}
function placePeople(name) {
  const c = crowd[name]; if (!c) return;
  const {r, g, spots} = c, src = rooms[name] || r;     // the live numbers are on the plan's own copy
  lightUp(name, src.people);
  const old = []; g.traverse(o => { if (o.userData.person) old.push(o); });
  // 15 Dec (Shamroze's single-camera twin video: "motion filtering"): where each person was, so the
  // new figures walk there from the old places instead of jumping (glide, below)
  const was = old.filter(o => o.visible !== false).map(o => ({x: o.position.x, z: o.position.z, ry: o.rotation.y, s: !!(o.userData.fig || [])[0]}));
  old.forEach(o => { if (o.parent) o.parent.remove(o); if (o.userData.folk) folkDrop(o.userData.folk); });    // (shared geometry and material: nothing to free)
  c.figs = []; c.folk = []; herdDirty = true;          // (figs: the drawn figures, which herdSync draws; folk: the real ones)
  const settle = () => { if (folk.on) folkSettle(name, c); glide(g, was); };
  const n = Math.max(0, Math.min(60, src.people || 0));
  if (!n) return;
  // every seat in the room in the room's own frame: a sitter faces the way
  // their seat does (the nearest chair, sofa or armchair); somebody standing
  // faces into the room, a little turned
  root.updateMatrixWorld(); g.updateMatrixWorld(true);          // (23 Dec: not the whole building's, for every place that changed)
  const inv = g.matrixWorld.clone().invert(), v = new THREE.Vector3();
  const seatsHere = [];
  g.traverse(o => { if (o.userData.seatRy == null) return;
    o.getWorldPosition(v).applyMatrix4(inv);
    seatsHere.push({o, x: v.x, z: v.z, ry: o.userData.seatRy, R: o.userData.seatR, one: !o.userData.seatR}); });
  const used = new Set();
  const nearSeat = (x, z, most) => { let bd = Infinity, best = null;
    for (const s of seatsHere) { if (s.one && used.has(s)) continue;
      const d = Math.hypot(s.x - x, s.z - z); if (d < Math.max(most, s.R || 0) && d < bd) { bd = d; best = s; } }
    return best; };
  let h = 7; for (const ch of r.name) h = (h * 31 + ch.charCodeAt(0)) >>> 0;
  const placed = [];
  const put = (x, z, sitting, seat, i) => {
    // 1 Dec: a single seat (a chair, not a sofa's spread) takes its sitter
    // onto itself -- the entrance's spots were 0.14 m off their chairs
    if (seat && seat.one) { x = seat.x; z = seat.z; used.add(seat); }
    let ry = seat ? seat.ry : null;
    if (ry == null) ry = Math.atan2(-(r.w / 2 - x), -(r.d / 2 - z)) + (((h >>> (i % 16)) % 7) - 3) * 0.15;
    const m = person(x, z, sitting, g, ry, (h + i * 7) % (folk.on ? folk.cast.length : 10), (h ^ Math.imul(i + 1, 2654435761)) >>> 0); m.userData.seat = seat;
    try { m.visible = mode !== 'replay'; } catch (e) {}   // (`mode` is declared further down)
    placed.push([x, z]); (folk.on ? c.folk : c.figs).push(m);
  };
  // 1. where a camera joined to the plan sees their feet. Somebody counted
  // at a desk is nearly always in its chair, and the box's foot under a
  // desk is a little off, and the drawn desks are laid by kind, not
  // measured: each takes the nearest free seat within 3 m, the closest pairs
  // first (7 Dec: Marketing's thirteen stood among the desks); the rest
  // stand where they were seen
  const pts = (src.pts || []).slice(0, n).map(([px, pz]) => {
    v.set(px - cx, 0, pz - cz).applyMatrix4(root.matrixWorld).applyMatrix4(inv);
    return [Math.max(0.25, Math.min(r.w - 0.25, v.x)), Math.max(0.25, Math.min(r.d - 0.25, v.z))]; });
  const pairs = [];
  pts.forEach(([x, z], i) => seatsHere.forEach(s => { const d = Math.hypot(s.x - x, s.z - z);
    if (d < (s.one ? 3.0 : s.R)) pairs.push([d, i, s]); }));          // (a sofa: anywhere along it)
  pairs.sort((a, b) => a[0] - b[0]);
  const took = pts.map(() => null);
  for (const [, i, s] of pairs) { if (took[i] || (s.one && used.has(s))) continue; took[i] = s; if (s.one) used.add(s); }
  pts.forEach(([x, z], i) => put(x, z, !!took[i], took[i], i));
  // 2. the room's usual places, then its free chairs, then standing in a grid
  let i = pts.length;
  for (const sp of spots) { if (i >= n) break;
    const [x, z, sitting] = sp;
    if (placed.some(([a, b]) => Math.hypot(a - x, b - z) < 0.5)) continue;
    const s = sitting ? nearSeat(x, z, 0.4) : null;
    put(x, z, !!sitting, s, i++);
  }
  for (const s of seatsHere) { if (i >= n) break;
    if (!s.one || used.has(s) || placed.some(([a, b]) => Math.hypot(a - s.x, b - s.z) < 0.45)) continue;
    put(s.x, s.z, true, s, i++);
  }
  for (let k = 0; i < n && k < 400; k++) {
    const cols = Math.max(1, Math.floor((r.w - 0.6) / 0.9)), x = 0.6 + (k % cols) * 0.9 + ((Math.floor(k / cols) % 2) * 0.45),
      z = 0.9 + Math.floor(k / cols) * 0.9;
    if (z > r.d - 0.4) break;
    if (x > r.w - 0.3 || placed.some(([a, b]) => Math.hypot(a - x, b - z) < 0.6)) continue;
    put(x, z, false, null, i++);
  }
  settle();
}
// (24 Dec) what each is doing: at a desk they type, use the mouse, lean back, are on the phone or hold a mug; on a
// sofa they look at a phone or talk to whoever sits beside them; two standing near each other turn to each other.
// In the Mosque everybody stands quietly, as they always have.
function folkSettle(name, c) {
  const calm = /mosque|prayer/i.test(name), L = c.folk, D2 = 180 / Math.PI, turnTo = (a, b) => { let t = Math.atan2(b.position.x - a.position.x, b.position.z - a.position.z) - a.rotation.y - Math.PI; t = Math.atan2(Math.sin(t), Math.cos(t)); return t * D2; };
  const with_ = new Map(), near = []; L.forEach((o, i) => L.forEach((q, j) => { if (j > i) near.push([Math.hypot(o.position.x - q.position.x, o.position.z - q.position.z), o, q]); })); near.sort((a, b) => a[0] - b[0]);
  const desk = o => { const s = o.userData.seat, at = s && s.o.userData.sitAt; return at && at.desk != null && at.desk < 0.86 ? at : null; };
  if (!calm) for (const [d, a, b] of near) { if (d > 1.75 || with_.has(a) || with_.has(b)) continue; const sa = a.userData.fig[0], sb = b.userData.fig[0];
    if (sa !== sb && d > 1.3) continue; if (sa && sb && (desk(a) || desk(b))) { if ((a.userData.folk.seed >>> 9) % 4) continue; } if ((sa && Math.abs(turnTo(a, b)) > 100) || (sb && Math.abs(turnTo(b, a)) > 100)) continue; with_.set(a, b); with_.set(b, a); }
  L.forEach((o, i) => { const e = o.userData.folk, v = e.seed >>> 5, z = v % 20, other = with_.get(o), first = other && L.indexOf(other) > i; e.room = name; let kind;
    if (o.userData.fig[0]) { const s = o.userData.seat, at = (s && s.o.userData.sitAt) || {seat: 0.47, desk: null, edge: 0.4}, dk = desk(o);
      kind = dk ? (other ? 'back' : z < 10 ? 'type' : z < 13 ? 'mouse' : z < 16 ? 'back' : z < 18 ? 'call' : 'mug') : calm ? 'lap' : other ? (z < 8 ? 'mug' : 'lap') : z < 8 ? 'phone' : z < 12 ? 'mug' : z < 14 ? 'call' : 'lap';
      e.seat = at.seat; sitDown(e, {seat: at.seat, desk: dk ? dk.desk : null, edge: at.edge, fwd: dk ? Math.max(0, Math.min(0.12, at.edge - 0.42)) : 0, kind, v}); if (other) { e.look = Math.max(-62, Math.min(62, turnTo(o, other))); } }
    else { if (other && !other.userData.fig[0]) o.rotation.y += turnTo(o, other) / D2 + (first ? 0.16 : -0.12); kind = calm ? 'calm' : other ? (first ? 'say' : z < 6 ? 'mug' : 'idle') : z < 5 ? 'phone' : z < 8 ? 'call' : z < 11 ? 'mug' : 'idle';
      folkPose(e, standPose(e.p, {kind, v})); if (other && other.userData.fig[0]) e.look = Math.max(-62, Math.min(62, turnTo(o, other))); else if (other) e.look = first ? -9 : 7; e.calm = calm; }
    e.kind = kind; });
}
// 15 Dec (Shamroze: "smoothing krdo"): the live people move, never jump. Each new figure is matched to
// the nearest place somebody stood a moment ago (the closest pairs first, within 4 m) and walks from
// there; standing, under 0.35 m it stays where it was (a box's foot wobbles from one look to the next:
// no shuffling on the spot -- the filter); a sitter slides only into a chair close by, else it is there
const GLIDE = []; let glideOn = false;
function glide(g, was) {
  try { if (!was.length || mode === 'replay') return; } catch (e) { return; }
  const now = []; g.traverse(o => { if (o.userData.person) now.push(o); });
  const pairs = [];
  now.forEach((o, i) => was.forEach((w, j) => { const d = Math.hypot(o.position.x - w.x, o.position.z - w.z); if (d < 4) pairs.push([d, i, j]); }));
  pairs.sort((a, b) => a[0] - b[0]);
  const ti = new Set(), tj = new Set();
  for (const [d, i, j] of pairs) {
    if (ti.has(i) || tj.has(j)) continue; ti.add(i); tj.add(j);
    const o = now[i], w = was[j], sits = !!(o.userData.fig || [])[0];
    if (d < 0.35 && !sits && !w.s) { o.position.x = w.x; o.position.z = w.z; o.rotation.y = w.ry; continue; }
    if (d < 0.05 || (sits && d > 1.5)) continue;
    const x1 = o.position.x, z1 = o.position.z;
    GLIDE.push({o, x0: w.x, z0: w.z, x1, z1, ry1: o.rotation.y, t0: performance.now(), dur: 700 + 450 * Math.min(4, d)});
    o.position.x = w.x; o.position.z = w.z;
    if (!sits) o.rotation.y = Math.atan2(w.x - x1, w.z - z1);   // (a figure faces -z: toward where it goes)
    if (!sits && o.userData.folk && d > 0.5) GLIDE[GLIDE.length - 1].d = d;     // (24 Dec) and walks there on their feet
  }
  if (GLIDE.length && !glideOn) { glideOn = true; requestAnimationFrame(glideStep); }
}
function glideStep(now) {
  for (let k = GLIDE.length - 1; k >= 0; k--) {
    const q = GLIDE[k], u = Math.min(1, (now - q.t0) / q.dur), e = u * u * (3 - 2 * u);
    q.o.position.x = q.x0 + (q.x1 - q.x0) * e; q.o.position.z = q.z0 + (q.z1 - q.z0) * e;
    const f = q.d && q.o.userData.folk; if (f) { f.drive = folkDrive; f.wk = Object.assign(f.wk || {}, {ph: e * q.d / folk.stride(f) * 2 * Math.PI, k: Math.min(1, u * 7, (1 - u) * 7)}); }
    if (u >= 1) { q.o.rotation.y = q.ry1; if (f) { f.drive = null; folkPose(f, f.pose); } GLIDE.splice(k, 1); }
  }
  herdDirty = true; invalidate(150);
  if (GLIDE.length) requestAnimationFrame(glideStep); else { glideOn = false; R.shadowMap.needsUpdate = true; }
}
function acHalo(r, key, x, y, z, g) {
  const a = r.assets.find(t => t.key === key);
  const s = halo(x, y, z, acColour(r.ac), 0.8, g);
  s.userData.acGlow = true;           // 7 Dec: recoloured by the live layer (applyLive)
  return s;
}
function acColour(ac) { return ac === 'on' ? 0x2dd4bf : ac === 'off' ? 0x9aa4b1 : 0xf2b631; }

// ---------------------------------------------------------- the panel
const fmt = n => n == null ? '&ndash;' : 'Rs ' + Math.round(n).toLocaleString('en');
const icon = k => ({AC: '&#10052;', TV: '&#128250;', LT: '&#128161;', DR: '&#128682;', PC: '&#128187;', CF: '&#9749;', TS: '&#128679;', AT: '&#128100;', GB: '&#128110;', IC: '&#128222;', MN: '&#128421;', PR: '&#128424;', WD: '&#128167;', FR: '&#129482;', KT: '&#9749;', SR: '&#128452;', UP: '&#128267;', GS: '&#9981;'})[k.slice(0, 2)] || '&#9632;';
// 10 Dec (Shamroze: "jb 3d open hoti to wo entry dekhati usko chayye pora
// campus view dekhae"): 140-H opens on the whole campus from outside; 141,
// which has no Outside view, on the whole campus. The 1 Dec phone rule
// holds: the first frame is the campus's shell and its outdoor places, the
// places inside are built after it, a little at a time (lazyBuild)
let view = window.__twinFirst ? window.__twinFirst : D.rooms.length > 3 && !String(D.campus || '').startsWith('141') ? 'outside' : 'both', selected = null;
// "Whole building" and (5 Dec night) "Outside": every place at once
const wide = v => v === 'both' || v === 'outside';
// 7 Dec: the rooms with a Camera view (this laptop only; see cameraView)
const PH = D.photos || {};
let phOn = null, phG = null, phSaved = null, phTex = null, phJpg = null;
function esc(s) { const d = document.createElement('div'); d.textContent = s == null ? '' : String(s); return d.innerHTML; }
function why(a) {
  if (a.basis === 'ac') return a.rs == null ? 'no AC figures yet today' : 'the cameras: on ' + (a.on_h || 0).toFixed(1) + ' h today, shared over the room’s units';
  if (a.basis === 'diesel') return 'runs on diesel when KE is off: not on the meters';
  return 'estimated: ' + a.count + ' × ' + a.watts + ' W for ' + (a.hours || 0).toFixed(1) + ' h (' + ({people: 'while people were in', day: 'office hours', night: 'after dark', all: 'round the clock'}[a.basis] || a.basis) + ')';
}
// 9 Dec (Shamroze: "genset p click krun or history ajae uski sb"): the
// selected genset's or AC's history -- asset_history's card, D.hist[id]
// (a function, not a const: panel() can run before this line is reached)
function hist(id) { return id ? (D.hist || {})[id] : null; }
function histHtml(id) {
  const HCOL = {overdue: '#f87171', due: '#f87171', 'due soon': '#f2b631', ok: '#22c55e', 'no record': '#7d8b9b'};
  const HLAB = {overdue: 'Service overdue', due: 'Service due', 'due soon': 'Service due soon', ok: 'Service OK', 'no record': 'No service record yet'};
  const c = hist(id);
  if (!c) return '';
  // 9 Dec (Shamroze: "bohat lambi row aa jati hai", then "ye bhi bara hy
  // ... bs point to point ... details k lea nichey details dedo button"):
  // a few short points, and everything else under one Details button
  const t0 = c.top || {};
  let h = '<div class="hi">';
  if (t0.status) h += '<span class="hc" style="background:' + (HCOL[t0.status] || '#7d8b9b') + '22;color:' + (HCOL[t0.status] || '#9aa4b1') + '"><i style="background:' + (HCOL[t0.status] || '#7d8b9b') + '"></i>' + esc(HLAB[t0.status] || t0.status) + '</span>';
  const pt = (k, v) => '<div class="hp"><b>' + esc(k) + '</b><span>' + esc(v) + '</span></div>';
  if (t0.next) h += pt('Next service', t0.next);
  if (t0.today) h += pt('Today', t0.today);
  if (t0.key) h += pt(t0.key[0], t0.key[1]);
  h += '<details class="hx"><summary><span class="sh">Details &#9662;</span><span class="hd2">Hide details &#9652;</span></summary>';
  const part = (title, n, body) => '<div class="hh">' + title + (n !== '' ? ' <small>' + n + '</small>' : '') + '</div>' + body;
  h += part('Facts', c.facts.length, c.facts.map(([k, v]) => '<div class="hk"><b>' + esc(k) + '</b><span>' + esc(v) + '</span></div>').join(''));
  if (c.tasks.length) {
    h += part('Service plan', c.tasks.length + ' task' + (c.tasks.length > 1 ? 's' : ''), '<div class="mut">Typical intervals until the FM team sets theirs.</div>' +
      c.tasks.map(t => '<div class="ht"><i style="background:' + (HCOL[t.status] || '#7d8b9b') + '"></i><div><b>' + esc(t.task) + '</b> · every ' + esc(t.every) +
      (t.note ? ' <small>(' + esc(t.note) + ')</small>' : '') + '<br><small>' + (t.last ? 'last ' + esc(t.last) + ' · ' : '') + esc(t.text) + '</small></div></div>').join(''));
  }
  if (c.run && c.run.length) {
    const mx = Math.max(1, ...c.run.map(r => r[1]));
    h += part('Running, day by day', c.run.length + ' days', '<div class="mut">The camera; grey: the room empty.</div><div class="hr">' + c.run.map(([d, on, em, sf]) =>
      '<div title="' + esc(d) + ': on ' + on + ' h, ' + em + ' h empty' + (sf ? ' (so far)' : '') + '"><span style="height:' + Math.round(48 * on / mx) + 'px"><em style="height:' + Math.round(48 * Math.min(em, on) / mx) + 'px"></em></span><small>' + esc(d.split(' ')[1]) + '</small><small>' + on.toFixed(0) + 'h</small></div>').join('') + '</div>');
  }
  const ev = e => '<div class="he"><small>' + esc(e.day) + ' · ' + esc(e.kind) + (e.status ? ' · ' + esc(e.status) : '') + '</small><br>' + esc(e.text) + '</div>';
  const svc = c.events.filter(e => e.kind === 'service'), grp = c.events.filter(e => e.kind !== 'service');
  h += part('Service records', svc.length, svc.length ? svc.map(ev).join('') : '<div class="mut">No service record from the FM team yet.</div>');
  h += part('WhatsApp', c.wa ? grp.length : '', !c.wa ? '<div class="mut">The facilities groups’ complaints and jobs are on the office laptop.</div>' :
    grp.length ? grp.map(ev).join('') : '<div class="mut">Nothing in the facilities groups about it yet.</div>');
  h += '</details></div>';
  return h;
}
function panel() {
  // an asset with a history opens it, whichever view is on
  if (typeof intelPanel === 'function' && mode !== 'live' && !hist(selected)) { intelPanel(); return; }
  livePanel();
}
function livePanel() {
  const show = D.rooms.filter(inView);
  const many = wide(view) || view.startsWith('floor:');
  if (many) show.sort((a, b) => b.rs - a.rs);     // 23 Dec: the dearest places first
  const title = view === 'both' ? (D.campus || '140-H') + ' · whole campus' : view === 'outside' ? (D.campus || '140-H') + ' · whole building' : view.startsWith('floor:') ? (D.campus || '140-H') + ' · ' + ({'-1': 'Basement', 0: 'Ground floor', 1: 'First floor', 2: is141 ? 'Second floor' : 'Cafe floor', 3: 'Roof'})[view.slice(6)] : view;
  const rs = show.reduce((s, r) => s + r.rs, 0), kwh = show.reduce((s, r) => s + r.kwh, 0);
  let h = '<div style="font-size:16px;font-weight:800">' + esc(title) + '</div>' +
    '<div class="mut">' + (many ? show.length + ' places — click any asset' : 'assets — click for detail') + '</div>' +
    '<div class="tot"><div class="k">' + esc(title).toUpperCase() + ' · WHAT IS LISTED HERE, TODAY</div>' +
    '<div class="v">' + fmt(rs) + '</div><div class="s"><span>' + kwh.toFixed(1) + ' units, an estimate</span><span>@ Rs ' + Math.round(D.tariff) + '/unit</span></div></div>';
  for (const r of show) {
    const st = (r.people == null ? 'people: not known' : r.people + (r.people === 1 ? ' person' : ' people') + ' counted now' +
      (r.src === 'camera' && r.age != null ? ' <small>(camera, ' + Math.round(r.age) + ' s ago)</small>' : '')) +
      (r.ac === 'none' ? '' : ' · AC ' + (r.ac === 'on' ? '<b style="color:#2dd4bf">running</b>' : r.ac === 'off' ? 'off' : 'not read')) + ' · in use ' + r.occ_h.toFixed(1) + ' h today';
    h += '<h3>' + esc(r.name.replace('140-H ', '')).toUpperCase() + ' · ' + fmt(r.rs) + ' TODAY</h3><div class="st">' + st + '</div>';
    for (const a of r.assets) {
      h += '<div class="a' + (selected === a.id ? ' sel' : '') + '" data-id="' + a.id + '"><div class="ic">' + icon(a.key) + '</div><div class="n">' + esc(a.name) +
        (a.count > 1 ? ' ×' + a.count : '') + '<small>' + esc(a.id) + '</small>' + (selected === a.id ? '<div class="mut">' + esc(why(a)) + '</div>' : '') +
        (hist(a.id) && selected !== a.id ?'<div class="mut">tap for its history</div>' : '') +
        '</div><div class="r' + (a.rs == null ? ' m' : '') + '">' + fmt(a.rs) + '</div></div>';
      if (selected === a.id) h += histHtml(a.id);
    }
  }
  h += '<div class="mut" style="margin-top:12px">Drawn from the rooms’ own cameras; sizes from the plan, not yet measured. ' +
    'AC by the cameras; other things estimated from their watts. Asset IDs are the plan’s until the FM register’s codes are added.</div>';
  side.innerHTML = modeBar() + h;
  wireModes();
  side.querySelectorAll('.a').forEach(el => el.onclick = () => select(el.dataset.id));
}
// 1 Dec: only the old and the new selection are touched. The base glow was
// kept as `if (!base)`, and a black base (0, nearly all of them) was read
// again from the blue copy, so a tapped asset stayed blue; and every tap
// cloned every pickable piece's material (thousands on a floor), never freed.
// Each piece now takes its own copy once, the first time it is selected.
function select(id, from3d) {
  const prev = selected; selected = selected === id ? null : id;
  picks.forEach(o => { const a = o.userData.asset, m = o.material;
    if (!a || (a !== prev && a !== selected) || !m || !m.emissive) return;
    if (!o.userData.own) { o.userData.base = m.emissive.getHex(); o.material = m.clone(); o.userData.own = true; }
    o.material.emissive.setHex(a === selected ? 0x3b82f6 : o.userData.base); if (o.userData.pal != null) palPut(o.userData.pal, o.material); });
  panel(); popAsset(from3d); invalidate(600);
  // the selected row in view (a floor's list is long; a phone's panel short)
  const row = selected && side.querySelector('.a.sel');
  if (row) side.scrollTop = Math.max(0, row.offsetTop - side.offsetTop - 50);
}
// 9 Dec (Shamroze: "click kr rhaa kch nai arha genset p"): the history was
// only in the side panel -- hidden while walking, far down a floor's list,
// under the 3D on a phone. A tap on an asset with a history in the 3D now
// opens it on the 3D too, as a card (the video's popover).
function popAsset(from3d) {
  const el = document.getElementById('apop');
  if (!el) return;
  const c = hist(selected);
  if (!c || !from3d) { el.classList.remove('on'); el.innerHTML = ''; return; }
  let a = null, room = '';
  for (const r of D.rooms) { const x = (r.assets || []).find(t => t.id === selected); if (x) { a = x; room = r.name; break; } }
  el.innerHTML = '<button class="x" type="button" aria-label="Close">&#10005;</button><div class="pt">' + icon((a && a.key) || 'GS') + ' ' + esc(a ? a.name : selected) + '</div>' +
    '<div class="mut">' + esc(selected) + (room ? ' · ' + esc(room.replace('140-H ', '')) : '') + '</div>' + histHtml(selected);
  el.classList.add('on'); el.scrollTop = 0;
  el.querySelector('.x').onclick = ev => { ev.stopPropagation(); select(selected); };
  // a part opened by a tap comes into view (a phone's card is short)
  el.querySelectorAll('details').forEach(dt => dt.addEventListener('toggle', () => {
    if (dt.open) el.scrollTo({top: Math.max(0, dt.offsetTop - 36), behavior: 'smooth'});
  }));
}

// ------------------------------------------------------- views and bar
const bar = document.getElementById('bar');
// 1 Dec: 58 places would be 59 buttons; the bar is by floor instead -- a
// floor shows all its places together, and under it that floor's places
const is141 = String(D.campus || '').startsWith('141');
const FLOORS = [[-1, 'Basement'], [0, 'Ground'], [1, 'First'], [2, is141 ? 'Second' : 'Cafe floor'], [3, 'Roof']].filter(([l]) => D.rooms.some(r => (r.level || 0) === l));
const levelOf = v => wide(v) ? null : v.startsWith('floor:') ? +v.slice(6) : (rooms[v] ? (rooms[v].level || 0) : 0);
function inView(r) { return wide(view) || (view.startsWith('floor:') ? (r.level || 0) === +view.slice(6) : r.name === view); }
// 5 Dec night (Shamroze: "पूरी बिल्डिंग का स्ट्रक्चर बनाओ ... बहुत ज़्यादा
// रियलिस्टिक"; "रिसेप्शन के ऊपर वाले फ्लोर पे कॉमन से ... मुझे कहीं नज़र नहीं
// आया"): 140-H as a building, from his videos. Slabs with a ceiling under
// each floor; the main block's white walls (fine horizontal grooves, as at
// 28 s of his Commons video) with white-framed windows, high windows in the
// basement, the way in from the garden set back under the first floor; the
// cafe floor's parapet with its brown timber slat screen to the street; the
// atrium cut through the first floor round the courtyard's trees and glazed
// over on the cafe floor; the Reception's annex in front, red brick at its
// ends, its roof the Commons' floor with a dark fascia, glass rails and the
// black steel stair down to the garden (his video at 5 s). A floor shows its
// own slab and walls -- the walls on the camera's side cut away, so the rooms
// stay in sight -- and the storeys under it as a plain block, so nothing
// floats: the Commons stands on its annex. "Whole building" stacks every
// floor; "Outside" is the building whole: walls all round, the ground, roofs
// and solar panels on the cafe floor's rooms. Built the first time shown.
const BUILDING = [0, 15.5, 34, 26], ANNEX = [2.8, -3.1, 18.0, 6.0];
// 10 Dec: the basement lies under the back of the building only (Shamroze's
// own layout, 10 Dec 10:38, took the parking out of its front): its floor,
// walls and walk end 0.3 m in front of its rooms
// the basement's shell: from its rooms' front to the building's back, and (15 Dec, the plan) from the
// west wall only as far east as its rooms and its stair go -- not under the whole building
const BASE = (() => { const rs = D.rooms.filter(r => r.level === -1 && r.z > BUILDING[1] && r.z < BUILDING[1] + BUILDING[3]);
  if (!rs.length) return BUILDING; const z0 = Math.max(BUILDING[1], Math.min(...rs.map(r => r.z)) - 0.3);
  const x1 = Math.min(BUILDING[0] + BUILDING[2], Math.max(BSTAIR[0] + BSTAIR[2], ...rs.map(r => r.x + r.w)) + 0.15);
  return [BUILDING[0], z0, x1 - BUILDING[0], BUILDING[1] + BUILDING[3] - z0]; })();
const WT = 0.25, CEIL = LEVEL - H;        // wall thickness; slab and ceiling under each floor
const SM = {};
{
  const noisy = (c, w, h, base, n, a, seed) => { c.fillStyle = base; c.fillRect(0, 0, w, h); const q = rnd(seed);
    for (let i = 0; i < n; i++) { c.fillStyle = (q() < 0.5 ? 'rgba(0,0,0,' : 'rgba(255,255,255,') + (q() * a) + ')'; c.fillRect(q() * w, q() * h, 1 + q() * 3, 1 + q() * 3); } };
  const T2 = (draw, U) => tex(256, 256, draw, [1 / U, 1 / U]);        // a texture laid in metres
  const std = (o) => new THREE.MeshStandardMaterial(o);
  SM.render = std({map: T2((c, w, h) => { noisy(c, w, h, '#ebeae5', 2400, 0.045, 1601);
    // 14 Dec, his garden video: the walls are white boards with a clear dark line every 0.3 m
    for (let y = 0; y < h; y += 32) { c.fillStyle = 'rgba(0,0,0,.13)'; c.fillRect(0, y, w, 2); c.fillStyle = 'rgba(255,255,255,.35)'; c.fillRect(0, y + 2, w, 1); } }, 2.4), roughness: 0.9});
  SM.band = std({map: T2((c, w, h) => noisy(c, w, h, '#d3d1ca', 2000, 0.06, 1603), 2), roughness: 0.85});
  SM.ceil = std({color: 0xf1f0ec, roughness: 0.95});
  SM.glass = new THREE.MeshPhysicalMaterial({color: 0x3b5060, roughness: 0.05, metalness: 0.15, transparent: true, opacity: 0.6, side: THREE.DoubleSide, depthWrite: false});
  SM.frame = std({color: 0xf0f0ed, roughness: 0.35, metalness: 0.25});
  SM.dark = std({color: 0x2a2e33, roughness: 0.45, metalness: 0.5});
  SM.door = std({color: 0x8b9298, roughness: 0.5, metalness: 0.45});
  SM.cap = std({color: 0xdcdad3, roughness: 0.8});
  SM.slat = std({color: 0x8c4a2f, roughness: 0.75}); SM.slat2 = std({color: 0x713a22, roughness: 0.8});     // the reed fence's red-brown (his video)
  SM.tread = std({color: 0x3a3e43, roughness: 0.6, metalness: 0.5});
  SM.steel = std({color: 0x99a0a6, roughness: 0.4, metalness: 0.7});
  SM.brick = std({map: T2((c, w, h) => { c.fillStyle = '#c4b8a8'; c.fillRect(0, 0, w, h); const q = rnd(1607), ch = h / 12, bw = w / 4;
    for (let y = 0; y < 12; y++) for (let x = -(y % 2) * bw / 2; x < w; x += bw) { const v = q();
      c.fillStyle = v < 0.3 ? '#9a4e34' : v < 0.6 ? '#a95a3b' : v < 0.85 ? '#8b472f' : '#b4673f'; c.fillRect(x + 2, y * ch + 2, bw - 4, ch - 3);
      c.fillStyle = 'rgba(0,0,0,' + q() * 0.12 + ')'; c.fillRect(x + 2, y * ch + 2, bw - 4, ch - 3); } }, 0.92), roughness: 0.95});
  SM.roof = std({map: T2((c, w, h) => noisy(c, w, h, '#b8b5ad', 3000, 0.07, 1623), 3), roughness: 0.95});
  SM.ground = std({map: T2((c, w, h) => noisy(c, w, h, '#a29c91', 4000, 0.07, 1621), 6), roughness: 0.95});
  // the storeys under a floor as one block: per 3.2 m bay and 3.6 m storey a
  // slab band, white wall and a white-framed window (its own view)
  SM.ghost = std({map: tex(256, 288, (c, w, h) => { const s = w / 3.2, Y = m => h - m * s;
    noisy(c, w, h, '#e8e7e2', 1800, 0.04, 1609);
    c.fillStyle = '#cfcdc6'; c.fillRect(0, Y(0.715), w, 0.715 * s); c.fillStyle = 'rgba(0,0,0,.18)'; c.fillRect(0, Y(0.715), w, 2);
    c.fillStyle = '#d9d7d1'; c.fillRect(0.6 * s, Y(1.6), 2.0 * s, 0.05 * s);
    c.fillStyle = '#f4f4f2'; c.fillRect(0.65 * s, Y(3.15), 1.9 * s, 1.55 * s);
    const gr = c.createLinearGradient(0.7 * s, Y(3.1), 2.5 * s, Y(1.65)); gr.addColorStop(0, '#5a6f7e'); gr.addColorStop(0.5, '#34444f'); gr.addColorStop(1, '#2a3842');
    c.fillStyle = gr; c.fillRect(0.705 * s, Y(3.095), 1.79 * s, 1.44 * s);
    c.fillStyle = '#f4f4f2'; c.fillRect(1.58 * s, Y(3.1), 0.04 * s, 1.45 * s); }, [1 / 3.2, 1 / 3.6]), roughness: 0.8});
  // the Reception under the Commons, as a block: floor-to-ceiling glass on
  // dark mullions to the street and the garden (from 0.3 m under the ground)
  SM.shop = std({map: T2((c, w, h) => { const s = w / 3.2, Y = m => h - m * s;
    c.fillStyle = '#2f3438'; c.fillRect(0, 0, w, h);
    const gr = c.createLinearGradient(0, Y(2.9), w * 0.6, Y(0.3)); gr.addColorStop(0, '#5d7383'); gr.addColorStop(0.55, '#33434e'); gr.addColorStop(1, '#27323a');
    c.fillStyle = gr; c.fillRect(0, Y(2.9), w, 2.6 * s);
    c.fillStyle = 'rgba(255,236,200,.10)'; c.fillRect(0, Y(1.3), w, 0.95 * s);
    c.fillStyle = '#23272b'; for (const x of [0.8, 2.4]) c.fillRect((x - 0.03) * s, Y(2.9), 0.06 * s, 2.6 * s);
    c.fillRect(0, Y(2.55), w, 0.05 * s); c.fillRect(0, Y(0.37), w, 0.07 * s);
    c.fillStyle = '#3a3e43'; c.fillRect(0, Y(0.3), w, 0.3 * s); }, 3.2), roughness: 0.25, metalness: 0.35});
  SM.pv = std({map: tex(128, 216, (c, w, h) => { c.fillStyle = '#c9cdd1'; c.fillRect(0, 0, w, h); c.fillStyle = '#18264a'; c.fillRect(4, 4, w - 8, h - 8);
    c.strokeStyle = 'rgba(120,150,200,.45)'; c.lineWidth = 1;
    for (let i = 1; i < 6; i++) { c.beginPath(); c.moveTo(4 + i * (w - 8) / 6, 4); c.lineTo(4 + i * (w - 8) / 6, h - 4); c.stroke(); }
    for (let i = 1; i < 10; i++) { c.beginPath(); c.moveTo(4, 4 + i * (h - 8) / 10); c.lineTo(w - 4, 4 + i * (h - 8) / 10); c.stroke(); } }), roughness: 0.2, metalness: 0.4});
  // between the drawn places, each floor's own finish (his videos): the
  // basement's grey microcement, the ground floor's dark timber-look planks,
  // the first floor's warm wood-look tiles, the cafe floor's cream terrace tiles
  const planks = (c, w, h, seed, lo, hi, rows, sh) => { const q = rnd(seed); for (let y = 0; y < h; y += rows) for (let x = -(Math.round(y / rows) % 2) * sh; x < w; x += 2 * sh) {
    const v = lo + q() * (hi - lo); c.fillStyle = 'rgb(' + v + ',' + (v - (hi > 100 ? 20 : 3)) + ',' + (v - (hi > 100 ? 42 : 6)) + ')'; c.fillRect(x + 1, y + 1, 2 * sh - 2, rows - 2); } };
  SM.fin = {
    '-1': std({map: T2((c, w, h) => { noisy(c, w, h, '#8f9194', 3000, 0.06, 1617); const q = rnd(1619);
      for (let i = 0; i < 40; i++) { c.strokeStyle = 'rgba(255,255,255,' + q() * 0.05 + ')'; c.lineWidth = 6 + q() * 10; c.beginPath(); c.arc(q() * w, q() * h, 30 + q() * 60, q() * 6, q() * 6 + 1.2); c.stroke(); } }, 4), roughness: 0.6}),
    '0': std({map: T2((c, w, h) => planks(c, w, h, 1611, 62, 80, 32, 96), 2.4), roughness: 0.55}),
    // 14 Dec, his 170 phone photos of the first floor: its ways are near-black
    // brown wood-look tiles (~rgb 45,38,32 in the photos), not warm light ones
    '1': std({map: T2((c, w, h) => { const q = rnd(1613); for (let y = 0; y < h; y += 21) for (let x = -(Math.round(y / 21) % 2) * 64; x < w; x += 128) {
      const v = 50 + q() * 20; c.fillStyle = 'rgb(' + v + ',' + (v - 8) + ',' + (v - 15) + ')'; c.fillRect(x + 1, y + 1, 126, 19); } }, 1.6), roughness: 0.35}),
    '2': std({map: T2((c, w, h) => { const q = rnd(1615), t = w / 4; c.fillStyle = '#b9b1a1'; c.fillRect(0, 0, w, h);
      for (let y = 0; y < 4; y++) for (let x = 0; x < 4; x++) { const v = 214 + q() * 14; c.fillStyle = 'rgb(' + v + ',' + (v - 6) + ',' + (v - 18) + ')'; c.fillRect(x * t + 1.5, y * t + 1.5, t - 3, t - 3); } }, 2.4), roughness: 0.75}),
  };
  if (!is141) Object.assign(SM.fin, {'-1': RS.stone, '0': RS.darktile, '1': RS.darktile, '2': RS.terrace});                  // (23 Dec: the ways' own floors, from his photos)
  SM.terrazzo = std({map: T2((c, w, h) => { c.fillStyle = '#d9d6cf'; c.fillRect(0, 0, w, h); const q = rnd(1625);
    for (let i = 0; i < 2600; i++) { const v = 150 + q() * 90; c.fillStyle = 'rgb(' + v + ',' + (v - 4) + ',' + (v - 10) + ')'; c.fillRect(q() * w, q() * h, 2, 2); } }, 2), roughness: 0.7});
}
// UVs in metres from each vertex's place (x along a wall, y up, from y0), so
// a texture runs on unbroken over the pieces a wall is made of
function muv(geo, y0) {
  const p = geo.attributes.position, n = geo.attributes.normal, uv = geo.attributes.uv;
  for (let i = 0; i < p.count; i++) {
    const x = p.getX(i), y = p.getY(i) - (y0 || 0), z = p.getZ(i);
    if (Math.abs(n.getY(i)) > 0.5) uv.setXY(i, x, z); else if (Math.abs(n.getX(i)) > 0.5) uv.setXY(i, z, y); else uv.setXY(i, x, y);
  }
  uv.needsUpdate = true; return geo;
}
function sbx(w, h, d, x, y, z) { const g = new THREE.BoxGeometry(w, h, d); g.translate(x, y, z); return g; }
// pieces gathered by material and merged: a wall is a handful of draw calls
function bucket() {
  const m = new Map();
  return {
    add(mat, geo, y0) { muv(geo, y0); if (!m.has(mat)) m.set(mat, []); m.get(mat).push(geo); },
    flush(parent) {
      for (const [mat, list] of m) { const geo = mergeGeometries(list, false); list.forEach(x => x.dispose()); if (!geo) continue;
        const mesh = new THREE.Mesh(geo, mat); mesh.castShadow = !mat.transparent; mesh.receiveShadow = true; mesh.userData.noAO = true; parent.add(mesh); }
      m.clear();
    },
  };
}
// a plan rectangle as a 2-D path for slabs (shape x = plan x - cx, y = -(plan z - cz)), corners rounded by r
function rectPath(p, x, z, w, d, r) {
  const X0 = x - cx, X1 = x + w - cx, Y0 = -(z - cz), Y1 = -(z + d - cz);
  if (!r) { p.moveTo(X0, Y0); p.lineTo(X1, Y0); p.lineTo(X1, Y1); p.lineTo(X0, Y1); p.lineTo(X0, Y0); return p; }
  p.moveTo(X0 + r, Y0); p.lineTo(X1 - r, Y0); p.quadraticCurveTo(X1, Y0, X1, Y0 - r); p.lineTo(X1, Y1 + r); p.quadraticCurveTo(X1, Y1, X1 - r, Y1);
  p.lineTo(X0 + r, Y1); p.quadraticCurveTo(X0, Y1, X0, Y1 + r); p.lineTo(X0, Y0 - r); p.quadraticCurveTo(X0, Y0, X0 + r, Y0); return p;
}
function slabMesh(parent, [x, z, w, d], holes, top, th) {
  const s = rectPath(new THREE.Shape(), x, z, w, d);
  for (const h of holes) s.holes.push(rectPath(new THREE.Path(), h[0], h[1], h[2], h[3], h[4] || 0));
  const geo = new THREE.ExtrudeGeometry(s, {depth: th, bevelEnabled: false, curveSegments: 6});
  geo.rotateX(-Math.PI / 2); geo.translate(0, top - th, 0);
  const m = new THREE.Mesh(geo, [SM.ceil, SM.render]); m.castShadow = m.receiveShadow = true; m.userData.noAO = true; parent.add(m);
}
function finishMesh(parent, [x, z, w, d], holes, y, mat) {
  const s = rectPath(new THREE.Shape(), x, z, w, d);
  for (const h of holes) s.holes.push(rectPath(new THREE.Path(), h[0], h[1], h[2], h[3], h[4] || 0));
  const geo = new THREE.ShapeGeometry(s, 6); geo.rotateX(-Math.PI / 2); geo.translate(0, y, 0);
  const m = new THREE.Mesh(geo, mat); m.receiveShadow = true; m.userData.noAO = true; parent.add(m);
}
// a band standing on a path (the void's glass): its points in shape space
function ribbon(pts, y0, y1) {
  const pos = [], uv = [], idx = []; let s = 0;
  pts.forEach((p, i) => { if (i) s += p.distanceTo(pts[i - 1]); pos.push(p.x, y0, -p.y, p.x, y1, -p.y); uv.push(s, 0, s, y1 - y0); });
  for (let i = 0; i < pts.length - 1; i++) { const a = 2 * i; idx.push(a, a + 2, a + 1, a + 1, a + 2, a + 3); }
  const geo = new THREE.BufferGeometry(); geo.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
  geo.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2)); geo.setIndex(idx); geo.computeVertexNormals(); return geo;
}
// ---- walls: one wall in its own frame -- x along it from 0 to len, y up from
// its floor, z from the outer face (0) in to the inner (WT); segs [a, b, kind, opts]
function winAt(B, xc, ww, y0, y1) {
  const F = 0.055, wh = y1 - y0, ym = (y0 + y1) / 2;
  const p = new THREE.PlaneGeometry(ww - 2 * F, wh - 2 * F); p.translate(xc, ym, 0.1); B.add(SM.glass, p);
  B.add(SM.frame, sbx(ww, F, 0.07, xc, y0 + F / 2, 0.1)); B.add(SM.frame, sbx(ww, F, 0.07, xc, y1 - F / 2, 0.1));
  B.add(SM.frame, sbx(F, wh - 2 * F, 0.07, xc - ww / 2 + F / 2, ym, 0.1)); B.add(SM.frame, sbx(F, wh - 2 * F, 0.07, xc + ww / 2 - F / 2, ym, 0.1));
  if (ww > 1.2) B.add(SM.frame, sbx(0.04, wh - 2 * F, 0.05, xc, ym, 0.1));
  B.add(SM.cap, sbx(ww + 0.12, 0.04, 0.16, xc, y0 - 0.02, -0.02));
}
function doorAt(B, a, b) {
  const xc = (a + b) / 2, w = b - a;
  B.add(SM.dark, sbx(0.06, 2.2, 0.1, a + 0.03, 1.1, 0.1)); B.add(SM.dark, sbx(0.06, 2.2, 0.1, b - 0.03, 1.1, 0.1)); B.add(SM.dark, sbx(w, 0.06, 0.1, xc, 2.17, 0.1));
  B.add(SM.door, sbx(w - 0.12, 2.12, 0.05, xc, 1.07, 0.1)); B.add(SM.steel, sbx(0.14, 0.03, 0.04, b - 0.2, 1.05, 0.06));
}
function railAt(B, a, b, y0) {
  const y1 = y0 + 1.05, p = new THREE.PlaneGeometry(b - a, y1 - y0 - 0.06); p.translate((a + b) / 2, (y0 + y1 - 0.06) / 2, 0.12); B.add(M.glass, p);
  B.add(SM.dark, sbx(b - a, 0.05, 0.07, (a + b) / 2, y1 - 0.025, 0.12));
  const n = Math.max(1, Math.round((b - a) / 1.5));
  for (let i = 0; i <= n; i++) B.add(SM.dark, sbx(0.05, y1 - y0, 0.05, a + (b - a) * i / n, (y0 + y1) / 2, 0.12));
}
function slatsAt(B, a, b, y0, y1) {
  B.add(SM.dark, sbx(b - a, 0.05, 0.05, (a + b) / 2, y0 + 0.025, 0.07)); B.add(SM.dark, sbx(b - a, 0.05, 0.05, (a + b) / 2, y1 - 0.025, 0.07));
  let k = 0; for (let x = a + 0.06; x < b - 0.03; x += 0.12) B.add(k++ % 3 ? SM.slat : SM.slat2, sbx(0.055, y1 - y0 - 0.1, 0.035, x, (y0 + y1) / 2, 0.04));
  for (let x = a + 1.2; x < b; x += 2.4) B.add(SM.dark, sbx(0.05, y1 - y0, 0.05, x, (y0 + y1) / 2, 0.11));
}
function facade(len, segs, yb, top, band) {
  const B = bucket(), g = new THREE.Group(), mid = (a, b) => (a + b) / 2;
  const [b0, b1, bk] = band || [Math.max(yb, -0.35), 0.01, null], bm = bk === 'dark' ? SM.dark : SM.band;
  const solid = (a, b, y0, y1, m) => { if (b - a > 0.004 && y1 - y0 > 0.004) B.add(m || SM.render, sbx(b - a, y1 - y0, WT, mid(a, b), mid(y0, y1), WT / 2)); };
  solid(0, len, yb, b0);
  B.add(bm, sbx(len, b1 - b0, WT + 0.04, len / 2, mid(b0, b1), (WT - 0.04) / 2));      // the floor line, 4 cm proud
  for (const [a, b, kind, o] of segs) {
    if (kind === 'open') continue;
    if (kind === 'solid' || kind === 'brick') { solid(a, b, b1, top, kind === 'brick' ? SM.brick : null); continue; }
    if (kind === 'gap') { solid(a, b, H, top); continue; }
    // 14 Dec, his garden video (64 s): the Main Lobby's way in is glass from the floor up, on white mullions
    if (kind === 'glassgap') { solid(a, b, H, top); const n = Math.max(1, Math.round((b - a) / 1.25)), gp = new THREE.PlaneGeometry(b - a, H - 0.08);
      gp.translate(mid(a, b), H / 2, 0.12); B.add(SM.glass, gp);
      for (let i = 0; i <= n; i++) B.add(SM.frame, sbx(0.07, H, 0.1, a + (b - a) * i / n, H / 2, 0.12));
      for (const y of [0.04, H - 0.04]) B.add(SM.frame, sbx(b - a, 0.08, 0.1, mid(a, b), y, 0.12));
      continue; }
    if (kind === 'door') { solid(a, b, 2.2, top); doorAt(B, a, b); continue; }
    if (kind === 'rail') { railAt(B, a, b, b1); continue; }
    // the basement's fire-exit window (B_WIN): big enough to climb out of, sill 1.25, head 2.75
    if (kind === 'exitwin') { solid(a, b, b1, 1.25); solid(a, b, 2.75, top); solid(a, a + 0.05, 1.25, 2.75); solid(b - 0.05, b, 1.25, 2.75); winAt(B, mid(a, b), b - a - 0.1, 1.25, 2.75); continue; }
    if (kind === 'parapet') { solid(a, b, b1, 1.1); B.add(SM.cap, sbx(b - a, 0.06, WT + 0.1, mid(a, b), 1.13, WT / 2)); if (o && o.slats) slatsAt(B, a, b, 1.16, 2.75); continue; }
    // windows: 'win' (sill 0.9, head 2.45) or the basement's 'high' (2.1 to 2.65)
    const [sill, head, wmax] = kind === 'high' ? [2.1, 2.65, 1.6] : [0.9, 2.45, 1.9];
    const n = Math.max(1, Math.round((b - a) / 3.2)), bw = (b - a) / n, ww = Math.min(wmax, bw - 0.7);
    if (ww < 0.6) { solid(a, b, b1, top); continue; }
    solid(a, b, b1, sill); solid(a, b, head, top);
    let e = a;
    for (let i = 0; i < n; i++) { const xc = a + (i + 0.5) * bw; solid(e, xc - ww / 2, sill, head); winAt(B, xc, ww, sill, head); e = xc + ww / 2; }
    solid(e, b, sill, head);
  }
  B.flush(g);
  return g;
}
// the four walls of a block: each side a kind, or {fill, parts: [[from, to, kind]]} in plan metres
const cutWalls = [];
function blockWalls(g, l, X, Z, W, D, sides, yb, top, band) {
  const defs = {
    front: [X - WT, Z - WT, 0, W + 2 * WT, p => p - (X - WT), [0, -1], [X + W / 2, Z]],
    back: [X + W + WT, Z + D + WT, Math.PI, W + 2 * WT, p => X + W + WT - p, [0, 1], [X + W / 2, Z + D]],
    left: [X - WT, Z + D, Math.PI / 2, D, p => Z + D - p, [-1, 0], [X, Z + D / 2]],
    right: [X + W + WT, Z, -Math.PI / 2, D, p => p - Z, [1, 0], [X + W, Z + D / 2]],
  };
  for (const side of Object.keys(sides)) {
    const [ox, oz, ry, len, toL, n, p] = defs[side], s = sides[side], fill = typeof s === 'string' ? s : s.fill, segs = [];
    const cuts = (typeof s === 'string' ? [] : s.parts || []).map(([p0, p1, k]) => { const u = toL(p0), v = toL(p1); return [Math.max(0, Math.min(u, v)), Math.min(len, Math.max(u, v)), k]; }).sort((a, b) => a[0] - b[0]);
    let at = 0;
    for (const q of cuts) { if (q[0] > at) segs.push([at, q[0], fill, s]); segs.push(q); at = q[1]; }
    if (at < len) segs.push([at, len, fill, s]);
    const w = facade(len, segs, yb, top, band);
    w.position.set(ox - cx, l * LEVEL, oz - cz); w.rotation.y = ry; g.add(w);
    cutWalls.push({g: w, n, p});
    for (const [a, b, kind] of segs) if (!PASS.has(kind)) structSegs.push({o: w, l, a, b, top});
  }
}
// walk mode walks through these; every other run of a facade stops it
const PASS = new Set(['open', 'gap', 'door', 'glassgap']), structSegs = [];
// 14 Dec, his garden video (60-87 s): the garden front is no plain box. The H stairs' tower (plan x
// from, width) stands TP proud with a column of small windows from the first floor up past the cafe
// floor's fence, under a flat cap; left of it the cafe floor's parapet is a white band BANDP proud
// with a sloped underside, the reed fence on its edge (frontFeatures)
const HTOWER = [23.9, 3.0], TP = 0.35, BANDP = 0.45;
// [underside, top, sides, floor band] by floor: the main block and the annex
const MAINW = {
  '-1': [-0.3, H, {front: 'high', back: {fill: 'high', parts: [[B_FX.x0, B_FX.x0 + B_FX.ow, 'gap']]}, left: {fill: 'high', parts: [[B_WIN[0], B_WIN[1], 'exitwin']]}, right: 'high'}, [-0.3, 0.01, null]],
  // the way in from the garden (the Main Lobby's glass, 0.6 m back) and the
  // Lobby Area's door are openings; the back's two doors: the washroom's and
  // the emergency exit's
  // (15 Dec, his phone photos 24-27, 149-152: the way in is a timber pivot door in the glass,
  // its opening a 'gap' -- walked through as the glass was; the door is drawn by buildHall)
  '0': [-CEIL, H, {front: {fill: 'win', parts: [[6.9, 11.15, 'glassgap'], [11.15, 12.65, 'gap'], [12.65, 17.1, 'glassgap'], [24.0, 28.3, 'gap']]},
    back: {fill: 'win', parts: [[27.75, 28.65, 'door'], [30.6, 31.7, 'door']]}, left: 'win', right: 'win'}],
  '1': [-CEIL, H, {front: 'win', back: 'win', left: 'win', right: 'win'}],
  '2': [-CEIL, 1.16, {front: {fill: 'parapet', slats: true, parts: [[BUILDING[0] - WT, HTOWER[0] + HTOWER[1], 'parapet']]}, back: 'parapet', left: {fill: 'parapet', parts: [[CAFE_FS.zt + 0.1, CAFE_FS.zt + 1.25, 'open']]}, right: 'parapet'}],
};
// 9 Dec (Shamroze: "जनरेटर साइड की सीढ़ियाँ हैं कॉमन्स के लिए ... ग्राउंड फ्लोर से
// रास्ता है ऊपर का फर्स्ट फ्लोर का कॉमन से"): the Commons' black steel stair is on
// the genset's side of the annex, not the entrance's -- the stair of his genset
// video, rising beside the genset from the street end to a landing at the
// Commons' garden corner. Plan metres: x0 its outer edge, w its width, n
// risers, go a tread, zt the landing's street edge (the landing zt..zt+1.2),
// foot where the bottom tread ends.
const CSTAIR = (() => { const w = 1.15, n = 18, go = 0.27, x0 = ANNEX[0] - WT - 0.05 - w, zt = ANNEX[1] + ANNEX[3] - 1.2;
  return {x0, w, n, go, zt, foot: zt - (n - 1) * go - 0.15}; })();
const ANNEXW = {
  '0': [-0.3, H, {front: 'open', back: 'open', left: 'brick', right: 'brick'}, [-0.3, 0.01, null]],
  // the Commons' edge: a dark fascia, glass rails at the ends, the stair's landing open
  '1': [-CEIL, 1.13, {front: 'open', back: 'open', left: {fill: 'rail', parts: [[CSTAIR.zt, CSTAIR.zt + 1.2, 'open']]}, right: 'rail'}, [-0.42, 0.08, 'dark']],
};
// the glass round the void on the first floor, its steel handrail
function voidRail(g) {
  const pts = rectPath(new THREE.Path(), ...ATRIUM, 0.8).getSpacedPoints(96), y0 = LEVEL - 0.015, y1 = LEVEL + 1.05;
  const gm = new THREE.Mesh(ribbon(pts, y0, y1), M.glass); gm.userData.noAO = true; g.add(gm);
  const curve = new THREE.CatmullRomCurve3(pts.slice(0, -1).map(p => new THREE.Vector3(p.x, y1 + 0.02, -p.y)), true);
  const tube = new THREE.Mesh(new THREE.TubeGeometry(curve, 120, 0.025, 6, true), M.steel); tube.castShadow = true; tube.userData.noAO = true; g.add(tube);
}
// the black steel stair from the Commons down by the genset (his videos, 5 s
// and the genset's 16-21 s): a landing at the terrace's garden corner, open
// treads down toward the street, stringers, handrails (CSTAIR). Its own piece,
// seen from the ground floor as well, so the figure is seen climbing it.
function stair(g) {
  const B = bucket(), {x0, w, n, go, zt} = CSTAIR, xm = x0 + w / 2 - cx, yt = LEVEL - 0.015, rise = yt / n, z0 = zt, ze = zt + 1.2;
  B.add(SM.tread, sbx(w, 0.06, 1.2, xm, yt - 0.03, zt + 0.6 - cz));
  for (const px of [x0 + 0.05, x0 + w - 0.05]) B.add(SM.dark, sbx(0.08, yt - 0.06, 0.08, px - cx, (yt - 0.06) / 2, ze - 0.05 - cz));
  for (let i = 1; i < n; i++) B.add(SM.tread, sbx(w - 0.12, 0.04, go + 0.03, xm, yt - i * rise, z0 - (i - 0.5) * go - cz));
  const run = (n - 1) * go + 0.15, len = Math.hypot(run, yt), ang = Math.atan2(yt, run);
  const along = (dx, dy, h, t, mat) => { const geo = new THREE.BoxGeometry(t, h, len); geo.rotateX(-ang); geo.translate(x0 + dx - cx, yt / 2 + dy, z0 - run / 2 - cz); B.add(mat, geo); };
  along(0.03, -0.12, 0.24, 0.05, SM.dark); along(w - 0.03, -0.12, 0.24, 0.05, SM.dark);
  along(0, 0.95, 0.045, 0.045, SM.dark); along(w, 0.95, 0.045, 0.045, SM.dark);
  for (let i = 0; i <= n; i += 3) for (const dx of [0, w]) B.add(SM.dark, sbx(0.035, 0.95, 0.035, x0 + dx - cx, yt - i * rise + 0.475, z0 - i * go - cz));
  B.add(SM.dark, sbx(0.045, 0.045, 1.2, x0 - cx, yt + 1.0, zt + 0.6 - cz)); B.add(SM.dark, sbx(w, 0.045, 0.045, xm, yt + 1.0, ze - cz));
  for (const [px, pz] of [[x0, ze], [x0, zt], [x0 + w, ze]]) B.add(SM.dark, sbx(0.04, 1.0, 0.04, px - cx, yt + 0.5, pz - cz));
  B.flush(g);
}
// 13 Dec: the cafe floor is open over its stair's flights (they were under the slab), and
// the first floor draws the same U (woodU, cafePlan) from its floor up to the cafe floor
const cafeRoom = () => D.rooms.find(q => q.kind === 'cafestairs' && q.level === 2 && !q.opens);
function buildCafeU(g) {
  const r = cafeRoom(); if (!r) return;
  const s = new THREE.Group(); s.position.set(r.x - cx, LEVEL, r.z - cz); g.add(s);
  woodU(s, Object.assign(cafePlan(r), {top: 0, topFull: true}));
}
// the straight flight in BSTAIR's opening: the H stairs' timber treads on a white core, from the
// ground floor at the washroom end down to the basement floor at the far end; a glass rail on a
// black bar round the opening's open sides (the back wall is the building's)
function basementStair(g) {
  // (15 Dec, his phone photos 187-195: its treads and risers are a light tan-brown, not the H stairs' red timber)
  const tread = is141 ? stairWood().tread.clone() : RS.lightplank, riser = new THREE.MeshStandardMaterial({color: 0x8c735a, roughness: 0.75});
  if (is141) tread.color = new THREE.Color(0xa48a6c);
  const [x0, z0, w, d] = BSTAIR, n = 20, rise = LEVEL / n, run = (w - 0.3) / (n - 1);
  const fw = d - 0.06, zc = z0 + d / 2 - cz, xt = x0 + w - 0.15;
  for (let k = 1; k < n; k++) {
    const y = -k * rise, xc = xt - (k - 0.5) * run - cx, b = y - 0.035 + LEVEL;
    box(run, b, fw, M.wall, xc, -LEVEL + b / 2, zc, g);
    box(run + 0.025, 0.035, fw, tread, xc - 0.0125, y - 0.0175, zc, g);
    box(0.014, rise - 0.035, fw, riser, xc + run / 2 + 0.007, y + rise / 2 - 0.0175, zc, g);
  }
  const gl = (bw, bd, x, z) => { box(bw, 0.8, bd, M.glass, x - cx, 0.49, z - cz, g).castShadow = false; box(Math.max(bw, 0.05), 0.05, Math.max(bd, 0.05), M.black, x - cx, 0.92, z - cz, g); };
  gl(w, 0.012, x0 + w / 2, z0); gl(0.012, d, x0, z0 + d / 2);
  for (const [px, pz] of [[x0, z0], [x0 + w / 2, z0], [x0 + w, z0], [x0, z0 + d]]) box(0.035, 0.92, 0.035, M.black, px - cx, 0.46, pz - cz, g);
}
// the fire exits off the west side (CAFE_FS, B_WIN): on the ground, the black steel stair from the
// cafe floor's door down to the smoking garden (two flights, a landing between, the top landing
// outside the door), the basement window's light well with its rungs and the slate path from it
// to the garden; in the basement, steps up to the window and its EXIT board
const B_WELL = [-1.3, B_WIN[0] - 0.1, 1.3 - 0.12, B_WIN[1] - B_WIN[0] + 0.2];
function fireWays(g, l) {
  const X = v => v - cx, Z = v => v - cz, steelM = new THREE.MeshStandardMaterial({color: 0x2a2d31, roughness: 0.6, metalness: 0.5});
  const exitSign = (x, y, z, ry, text) => { const t = tex(192, 64, (c, cw, ch) => { c.fillStyle = '#12a150'; c.fillRect(0, 0, cw, ch);
    c.fillStyle = '#fff'; c.font = 'bold 34px Arial'; c.textAlign = 'center'; c.textBaseline = 'middle'; c.fillText(text, cw / 2, ch / 2 + 2); }, [-1, 1]);
    plane(0.5, 0.17, new THREE.MeshBasicMaterial({map: t}), x, y, z, ry, g); };
  if (l === -1) {
    // the window as the room sees it (the Basement Meeting Room's own wall stands at x 0.5, in front
    // of the facade's), three steel steps up to its sill, and the board over it
    const zc = (B_WIN[0] + B_WIN[1]) / 2, ww = B_WIN[1] - B_WIN[0], xi = 0.57, y0 = -LEVEL;
    box(0.02, 1.5, ww, new THREE.MeshStandardMaterial({color: 0x1d2a33, roughness: 0.15, metalness: 0.3}), X(xi), y0 + 2.0, Z(zc), g);
    for (const [h, d, y, dz] of [[0.05, ww + 0.1, 1.25, 0], [0.05, ww + 0.1, 2.75, 0], [1.55, 0.05, 2.0, -ww / 2], [1.55, 0.05, 2.0, ww / 2], [1.5, 0.04, 2.0, 0]])
      box(0.05, h, d, M.black, X(xi + 0.02), y0 + y, Z(zc + dz), g);
    for (let k = 1; k <= 3; k++) box(0.32, k * 0.36, 0.9, steelM, X(xi + (3 - k) * 0.3 + 0.17), y0 + k * 0.18, Z(zc), g);
    box(0.04, 0.19, 0.52, new THREE.MeshBasicMaterial({color: 0x12a150}), X(xi + 0.03), y0 + 2.95, Z(zc), g);
    exitSign(X(xi + 0.06), y0 + 2.95, Z(zc), Math.PI / 2, 'EXIT ▲');
    // the push-bar door at the basement stair's foot (B_FX), its EXIT board and the red call point
    // (15 Dec, his phone photo 194: the door and its frame are painted cream, its sign the red
    // EMERGENCY EXIT board with the running man, an arrow down and the Urdu under it)
    const steelD = new THREE.MeshStandardMaterial({color: 0xd2c5a6, roughness: 0.5, metalness: 0.15}), xw = B_FX.xw, z0 = B_FX.zd, z1 = z0 + B_FX.dw, zf = (z0 + z1) / 2;
    const zn = BSTAIR[1], zb = B_FX.zw, xl = B_FX.x0 - 0.05, wh = H, wM = new THREE.MeshStandardMaterial({color: 0xe8e6e1, roughness: 0.9});
    // the cross wall at the flight's foot (the door's), and the lobby's north and west walls
    box(0.15, wh, z0 - zn, wM, X(xw), y0 + wh / 2, Z((zn + z0) / 2), g);
    box(0.15, wh, zb - z1, wM, X(xw), y0 + wh / 2, Z((z1 + zb) / 2), g);
    box(0.15, wh - 2.2, z1 - z0, wM, X(xw), y0 + 2.2 + (wh - 2.2) / 2, Z(zf), g);
    box(xw - xl, wh, 0.15, wM, X((xl + xw) / 2), y0 + wh / 2, Z(zn), g);
    // 15 Dec (the plan): the corridor's back wall west of the lobby (earth behind it), and the stair's
    // back wall in the camera's small orange bricks (nvr4 ch24), its treads against them
    box(xl - BASE[0], wh, 0.15, wM, X((BASE[0] + xl) / 2), y0 + wh / 2, Z(zn), g);
    plane(BSTAIR[2], wh, is141 ? M.brick : RS.brick, X(BSTAIR[0] + BSTAIR[2] / 2), y0 + wh / 2, Z(BSTAIR[1] + BSTAIR[3] - 0.01), Math.PI, g);
    box(0.15, wh, zb - zn, wM, X(xl), y0 + wh / 2, Z((zn + zb) / 2), g);
    { // the leaf on its hinge (at z1): it swings away from the stair into the lobby while a drill runs
      // (twinWalk.openGate) -- 14 Dec, Shamroze: "push bar direct back street pe khulega"
      const pv = new THREE.Group(); pv.position.set(X(xw), 0, Z(z1)); g.add(pv);
      const lz = Z(zf) - Z(z1), side = Math.sign(X(xw + 1) - X(xw)) || 1;
      box(0.12, 2.12, B_FX.dw, steelD, 0, y0 + 1.06, lz, pv);
      box(0.07, 0.05, B_FX.dw * 0.75, M.chrome, side * 0.09, y0 + 1.0, lz, pv);
      PE_LEAVES.length = 0; PE_LEAVES.push({p: pv, a: Math.sign(lz) * side * 1.45});
      if (GATE_LEAVES.open) pv.rotation.y = PE_LEAVES[0].a;
    }
    for (const pz of [z0 - 0.03, z1 + 0.03]) box(0.12, 2.15, 0.06, steelD, X(xw + 0.02), y0 + 1.075, Z(pz), g);
    box(0.12, 0.12, 0.05, new THREE.MeshStandardMaterial({color: 0xd42020, roughness: 0.4}), X(xw + 0.45), y0 + 1.45, Z(zb - 0.08), g);
    { const rs = tex(384, 128, (c, w, h) => { c.fillStyle = '#d3322c'; c.fillRect(0, 0, w, h); c.strokeStyle = '#f4f4f2'; c.lineWidth = 4; c.strokeRect(5, 5, w - 10, h - 10);
        c.fillStyle = '#fff'; c.textAlign = 'center'; c.textBaseline = 'middle'; c.font = 'bold 30px Arial'; c.fillText('EMERGENCY', 118, 30); c.fillText('EXIT', 118, 60);
        c.font = 'bold 26px "Segoe UI", Tahoma, Arial, sans-serif'; c.fillText('ہنگامی اخراج', 118, 96);
        c.strokeStyle = '#fff'; c.lineWidth = 7; c.lineCap = 'round'; c.beginPath(); c.arc(262, 30, 9, 0, 7); c.fillStyle = '#fff'; c.fill();
        c.beginPath(); c.moveTo(258, 44); c.lineTo(250, 74); c.moveTo(250, 74); c.lineTo(268, 92); c.lineTo(262, 110); c.moveTo(250, 74); c.lineTo(234, 98);
        c.moveTo(256, 52); c.lineTo(276, 62); c.moveTo(256, 52); c.lineTo(238, 60); c.stroke();
        c.lineWidth = 8; c.beginPath(); c.moveTo(330, 22); c.lineTo(330, 100); c.moveTo(308, 78); c.lineTo(330, 104); c.lineTo(352, 78); c.stroke(); }, [-1, 1]);
      box(0.03, 0.25, 0.7, M.chrome, X(xw + 0.09), y0 + 2.42, Z(zf), g);
      plane(0.66, 0.22, new THREE.MeshBasicMaterial({map: rs}), X(xw + 0.11), y0 + 2.42, Z(zf), Math.PI / 2, g); }
  { // outside (14 Dec, corrected -- Shamroze: "darwaza kholenge to direct back street mein niklenge"): the back
      // street behind H lies at the basement's level by the door (B_FX), and rises along the back to the
      // ground by H Backside Street (B_LANE); a retaining wall on its far side, a rail along the top
      const wz = B_FX.well[1], xL = B_FX.well[0], zS = 44.0, xA = -1.3, xB = 41.4, [x0, x1] = B_LANE, y0 = -LEVEL;
      const pav = new THREE.MeshStandardMaterial({color: 0x8f8d87, roughness: 0.95}), cw = new THREE.MeshStandardMaterial({color: 0xbcbab4, roughness: 0.9});
      box(x0 - xL, 0.3, zS - wz, pav, X((xL + x0) / 2), y0 - 0.15, Z((wz + zS) / 2), g);                       // the street, low
      const run = x1 - x0, ramp = box(Math.hypot(run, LEVEL), 0.3, zS - wz, pav, X((x0 + x1) / 2), y0 / 2 - 0.15, Z((wz + zS) / 2), g);
      ramp.rotation.z = Math.atan2(LEVEL, run);                                                                // rising to the ground
      box(xB - x1, 0.3, zS - wz, pav, X((x1 + xB) / 2), -0.15, Z((wz + zS) / 2), g);
      box(xL - W_UP[1], 0.3, zS - wz, pav, X((W_UP[1] + xL) / 2), -0.15, Z((wz + zS) / 2), g);   // (west of W_UP: westExit's)
      void xA;
      box(x1 - xL, LEVEL + 0.9, 0.2, cw, X((xL + x1) / 2), (0.9 - LEVEL) / 2, Z(zS + 0.1), g);                 // its far side
      box(0.2, LEVEL + 0.9, zS - wz, cw, X(xL - 0.1), (0.9 - LEVEL) / 2, Z((wz + zS) / 2), g);                  // its low end
      for (const xr of [xL, (xL + x1) / 2]) box(x1 - xL, 0.04, 0.04, M.black, X((xL + x1) / 2), 1.0, Z(zS + 0.1), g), void xr;
      const dc = B_FX.x0 + B_FX.ow / 2, lt = MAINW['-1'][1] - 2.2;
      box(B_FX.ow + 0.1, lt, 0.5, cw, X(dc), y0 + 2.2 + lt / 2, Z(wz + 0.05), g);                        // over the way out
      box(0.52, 0.19, 0.04, new THREE.MeshBasicMaterial({color: 0x12a150}), X(dc), y0 + 2.45, Z(wz + 0.32), g);
    }
    return;
  }
  const S = CAFE_FS, rise = LEVEL / S.n, run = (S.n - 1) * S.go, xc = X(S.x0 + S.w / 2), xo = 1.6;
  const flight = (zTop, yTop) => {
    for (let i = 1; i < S.n; i++) box(S.w, 0.04, S.go - 0.02, steelM, xc, yTop - i * rise - 0.02, Z(zTop - (i - 0.5) * S.go), g);
    const L = Math.hypot(run, LEVEL), a = Math.atan2(LEVEL, run), zm = Z(zTop - run / 2), ym = yTop - LEVEL / 2 - rise / 2;
    for (const dx of [-S.w / 2 - 0.02, S.w / 2 + 0.02]) {
      box(0.04, 0.22, L, M.black, xc + dx, ym, zm, g).rotation.x = -a;                  // the stringers
      box(0.035, 0.035, L, M.black, xc + dx, ym + 0.95, zm, g).rotation.x = -a;         // the rails
      for (const t of [0.15, 0.5, 0.85]) box(0.025, 0.95, 0.025, M.black, xc + dx, yTop - LEVEL * t + 0.45 - rise / 2, Z(zTop - run * t), g);
    }
  };
  const top = 2 * LEVEL, zMid = S.zt - run - 1.0;
  flight(S.zt, top); flight(zMid, LEVEL);
  // the landings: between the flights, and at the top (outside the door, to the building)
  box(S.w, 0.06, 1.0, steelM, xc, LEVEL - 0.03, Z(zMid + 0.5), g);
  // 14 Dec, corrected: the stair runs down the WEST facade, its top landing outside the Gaming
  // Area's door in that wall (xo: the room's wall), down toward the smoking garden
  const zE = S.zt + 1.3; void xo;
  box(0.2 - S.x0, 0.06, zE - S.zt, steelM, X((S.x0 + 0.2) / 2), top - 0.03, Z((S.zt + zE) / 2), g);
  const rail = (x0, z0, x1, z1, y) => { const L = Math.hypot(x1 - x0, z1 - z0), b = box(0.035, 0.035, L, M.black, X((x0 + x1) / 2), y + 1.0, Z((z0 + z1) / 2), g); b.rotation.y = Math.atan2(x1 - x0, z1 - z0);
    for (const [px, pz] of [[x0, z0], [x1, z1]]) box(0.035, 1.0, 0.035, M.black, X(px), y + 0.5, Z(pz), g); };
  rail(S.x0, S.zt, S.x0, zE, top); rail(S.x0, zE, 0.1, zE, top); rail(S.x0 + S.w, S.zt, 0.1, S.zt, top);
  rail(S.x0, zMid, S.x0, zMid + 1.0, LEVEL); rail(S.x0, zMid, S.x0 + S.w, zMid, LEVEL);
  // its steel posts down to the garden
  for (const [px, pz, y] of [[S.x0, S.zt, top], [S.x0, zE, top], [0.1, zE, top], [S.x0, zMid, LEVEL], [S.x0 + S.w, zMid, LEVEL], [S.x0 + S.w, zMid + 1.0, LEVEL]])
    box(0.08, y, 0.08, M.black, X(px), y / 2, Z(pz), g);
  // the basement window's light well: three walls down to under the sill, rungs up its outer wall
  // (15 Dec: its rim at the west side's low ground, DROP down; the passage to it is concrete -- westExit)
  const [wx, wz, ww, wd] = B_WELL, yb = -LEVEL + 1.15, yt = -DROP + 0.12, cw = new THREE.MeshStandardMaterial({color: 0xbcbab4, roughness: 0.9});
  box(0.12, yt - yb, wd, cw, X(wx + 0.06), (yb + yt) / 2, Z(wz + wd / 2), g);
  for (const z of [wz, wz + wd]) box(ww, yt - yb, 0.12, cw, X(wx + ww / 2), (yb + yt) / 2, Z(z), g);
  box(ww, 0.05, wd, cw, X(wx + ww / 2), yb, Z(wz + wd / 2), g);
  for (let k = 0; k < 3; k++) box(0.05, 0.04, 0.45, M.chrome, X(wx + 0.17), yb + 0.4 + k * 0.33, Z(wz + wd / 2), g);
  exitSign(X(wx - 0.2), 0.9 - DROP, Z(wz + wd / 2), -Math.PI / 2, 'EXIT');
  try { westExit(g, X, Z, tex); } catch (e) { console.warn('west exit', e); }
}
function westExit(g, X, Z, tex) {
  const E = W_EX, [yx, yz, yw, yd] = E.yard, [dx0, dx1, dz] = E.door, H = 2.5;
  // 15 Dec, his phone photos 128-143: the yard's and the alley's walls are whitewash, weathered --
  // grey-brown stains and peeling patches, dirt along the foot, a cap line along the top
  const weathered = tex(256, 256, (c, w, h) => { c.fillStyle = '#e0ddd5'; c.fillRect(0, 0, w, h); const q = rnd(1219);
    for (let i = 0; i < 26; i++) { const x = q() * w, y = q() * h, rr = 10 + q() * 34, gr = c.createRadialGradient(x, y, 0, x, y, rr);
      gr.addColorStop(0, 'rgba(140,128,110,' + (0.06 + q() * 0.1) + ')'); gr.addColorStop(1, 'rgba(140,128,110,0)'); c.fillStyle = gr; c.fillRect(x - rr, y - rr, 2 * rr, 2 * rr); }
    for (let i = 0; i < 30; i++) { c.strokeStyle = 'rgba(' + (110 + q() * 30) + ',' + (100 + q() * 25) + ',' + (88 + q() * 20) + ',' + (0.12 + q() * 0.16) + ')'; c.lineWidth = 0.8 + q() * 1.6;
      c.beginPath(); let x = q() * w, y = 40 + q() * (h - 70); c.moveTo(x, y); for (let k = 0; k < 4; k++) { x += (q() - 0.3) * 9; y += (q() - 0.5) * 5; c.lineTo(x, y); } c.stroke(); }
    for (let i = 0; i < 40; i++) { c.fillStyle = 'rgba(120,112,100,' + q() * 0.08 + ')'; c.fillRect(q() * w, 12, 1 + q() * 2, 30 + q() * 90); }
    const ft = c.createLinearGradient(0, h - 26, 0, h); ft.addColorStop(0, 'rgba(110,100,86,0)'); ft.addColorStop(1, 'rgba(110,100,86,.45)'); c.fillStyle = ft; c.fillRect(0, h - 26, w, 26);
    c.fillStyle = 'rgba(90,85,78,.35)'; c.fillRect(0, 9, w, 2); }, [1 / 2.5, 1 / 2.5]);
  const conc = new THREE.MeshStandardMaterial({color: 0x8e8c87, roughness: 0.95}), wallM = new THREE.MeshStandardMaterial({map: weathered, roughness: 0.92});
  // (each wall its own box, its texture laid in metres from its foot -- not stretched over its length)
  const wb = (w, h, d, x, y, z) => { const m = new THREE.Mesh(muv(new THREE.BoxGeometry(w, h, d), -h / 2), wallM); m.position.set(x, y, z); m.castShadow = m.receiveShadow = true; g.add(m); return m; };
  const ac = new THREE.MeshStandardMaterial({color: 0xeceae5, roughness: 0.5}), dark = new THREE.MeshStandardMaterial({color: 0x30353a, roughness: 0.6});
  // the ground, DROP below the garden: five slate steps down at the head, the passage, the yard, the alley
  const yl = -DROP, [s0, s1] = W_STEPS, slate = new THREE.MeshStandardMaterial({color: 0x4b5157, roughness: 0.85});
  for (let i = 0; i < 5; i++) { const zt = s0 + i * (s1 - s0) / 5, top = -DROP * (i + 1) / 5;
    box(-0.05 - E.plant, top + DROP + 0.04, (s1 - s0) / 5 + 0.02, slate, X((E.plant - 0.05) / 2), (top + yl) / 2 + 0.02, Z(zt + (s1 - s0) / 10), g); }
  box(-0.05 - E.plant, 0.04, B_WELL[1] - s1, conc, X((E.plant - 0.05) / 2), yl + 0.02, Z((s1 + B_WELL[1]) / 2), g);
  box(B_WELL[0] - E.plant, 0.04, B_WELL[3], conc, X((E.plant + B_WELL[0]) / 2), yl + 0.02, Z(B_WELL[1] + B_WELL[3] / 2), g);
  box(-0.05 - E.plant, 0.04, 33.8 - B_WELL[1] - B_WELL[3], conc, X((E.plant - 0.05) / 2), yl + 0.02, Z((B_WELL[1] + B_WELL[3] + 33.8) / 2), g);
  box(yw, 0.04, yd, conc, X(yx + yw / 2), yl + 0.02, Z(yz + yd / 2), g);
  box(-0.05 - E.alley, 0.04, dz + 0.12 - (yz + yd), conc, X((E.alley - 0.05) / 2), yl + 0.02, Z((yz + yd + dz + 0.12) / 2), g);
  // the boundary walls (white, weathered) round the passage, the yard and the alley -- from the low ground up
  const Hw = H + DROP, yw0 = (H - DROP) / 2;
  wb(0.15, Hw, 33.8 - 15.2, X(E.wall), yw0, Z((15.2 + 33.8) / 2));
  wb(E.wall - yx, Hw, 0.15, X((yx + E.wall) / 2), yw0, Z(yz));
  wb(0.15, Hw, yd, X(yx), yw0, Z(yz + yd / 2));
  wb(E.alley - yx, Hw, 0.15, X((yx + E.alley) / 2), yw0, Z(yz + yd));
  wb(0.15, Hw, dz - (yz + yd), X(E.alley), yw0, Z((yz + yd + dz) / 2));
  { // past the blue door the street is low too, then five steps up (W_UP, andaza), walls round the low part
    const [u0, u1] = W_UP, xA = -1.3, wz = 41.32, zS = 44.0, pav = new THREE.MeshStandardMaterial({color: 0x8f8d87, roughness: 0.95});
    const cw = new THREE.MeshStandardMaterial({color: 0xbcbab4, roughness: 0.9});
    box(u0 - xA, 0.3, zS - wz, pav, X((xA + u0) / 2), -DROP - 0.15, Z((wz + zS) / 2), g);
    for (let i = 0; i < 5; i++) { const top = -DROP + DROP * (i + 1) / 5, xs = u0 + i * (u1 - u0) / 5;
      box((u1 - u0) / 5 + 0.02, top + DROP + 0.3, zS - wz, pav, X(xs + (u1 - u0) / 10), (top - DROP - 0.3) / 2, Z((wz + zS) / 2), g); }
    box(0.2, DROP + 0.9, zS - wz, cw, X(xA - 0.1), (0.9 - DROP) / 2, Z((wz + zS) / 2), g);
    box(u1 - xA, DROP + 0.9, 0.2, cw, X((xA + u1) / 2), (0.9 - DROP) / 2, Z(zS + 0.1), g);
  }
  // the alley's raised concrete ledge along its boundary wall (photos 140-142)
  box(0.42, 0.5, dz - 0.3 - (yz + yd), new THREE.MeshStandardMaterial({color: 0x9a9893, roughness: 0.95}), X(E.alley + 0.29), yl + 0.25, Z((yz + yd + dz - 0.3) / 2), g);
  // the planter: a white kerb (from the low passage up), earth, palms and marigolds
  const pl = E.plant - 0.55, pz0 = 15.4, pz1 = 33.6;
  box(0.55, 0.45 + DROP, pz1 - pz0, new THREE.MeshStandardMaterial({color: 0xe6e3dc, roughness: 0.9}), X(pl + 0.275), (0.45 - DROP) / 2, Z((pz0 + pz1) / 2), g);
  box(0.45, 0.02, pz1 - pz0 - 0.1, new THREE.MeshStandardMaterial({color: 0x4a3a2c, roughness: 1}), X(pl + 0.275), 0.455, Z((pz0 + pz1) / 2), g);
  const leaf = new THREE.MeshStandardMaterial({color: 0x3f7a3a, roughness: 0.8, flatShading: true}), mari = new THREE.MeshStandardMaterial({color: 0xf2b416, roughness: 0.7});
  for (let z = pz0 + 0.4, k = 0; z < pz1 - 0.2; z += 0.55, k++) {
    const s = clump(0.24 + (k % 3) * 0.05, 700 + k); s.userData.light = 1; s.position.set(X(pl + 0.27), 0.66 + (k % 2) * 0.06, Z(z)); g.add(s); if (k % 3) bed(s);
    for (let m = 0; m < 3; m++) { const f = new THREE.Mesh(new THREE.SphereGeometry(0.05, 6, 4), mari); f.position.set(X(pl + 0.12 + m * 0.14), 0.52, Z(z + 0.22)); g.add(f); }
    if (k % 6 === 2) { const sr = segRec; segRec = null; const f = tree(X(pl + 0.27), Z(z), 0.9 + (k % 4) * 0.12, g, 'fan0'); f.position.y = 0.42; segRec = sr; }
  }
  // the building's side: AC outdoor units on brackets, the basement's low windows under them
  for (let z = 16.2, k = 0; z < 33.2; z += 2.3, k++) {
    if (z > 27.8 && z < 30.0) continue;                                  // (the light well)
    const y = k % 2 ? 3.1 : 2.4;
    box(0.3, 0.6, 0.82, ac, X(-0.2), y, Z(z), g);
    const fan = new THREE.Mesh(new THREE.CircleGeometry(0.22, 20), dark); fan.rotation.y = -Math.PI / 2; fan.position.set(X(-0.355), y, Z(z - 0.08)); g.add(fan);
    for (const o of [-0.3, 0.3]) box(0.36, 0.04, 0.04, M.black, X(-0.18), y - 0.33, Z(z + o), g);
    box(0.02, 0.42, 1.6, new THREE.MeshStandardMaterial({color: 0x26313a, roughness: 0.15, metalness: 0.3}), X(-0.02), -DROP + 0.4, Z(z), g);
  }
  // the yard: a manhole, a yellow water tank, a wooden pump box, a tree
  box(0.75, 0.02, 0.75, dark, X(yx + 2.6), -DROP + 0.045, Z(yz + 2.6), g);
  const tank = new THREE.Mesh(new THREE.CylinderGeometry(0.5, 0.5, 1.15, 20), new THREE.MeshStandardMaterial({color: 0xe0b23a, roughness: 0.6}));
  tank.position.set(X(yx + 0.65), -DROP + 0.6, Z(yz + 0.65)); g.add(tank);
  box(0.6, 0.5, 0.5, new THREE.MeshStandardMaterial({color: 0x9a6b3f, roughness: 0.8}), X(yx + 1.9), -DROP + 0.27, Z(yz + 0.45), g);
  { const sr = segRec; segRec = null; const y = tree(X(yx + 0.8), Z(yz + yd - 0.8), 5.2, g, 'street1'); y.position.y = -DROP; segRec = sr; }
  // the blue steel door at the alley's end (on its hinge by the building, out onto the street in a drill)
  // (15 Dec, his photos 140-143: nothing over it -- no wall, no sign, open to the sky)
  wb(0.18, H + DROP, 0.18, X(dx0 - 0.09), (H - DROP) / 2, Z(dz));
  const pv = new THREE.Group(); pv.position.set(X(dx1), -DROP, Z(dz)); g.add(pv); PE_LEAVES.push({p: pv, a: 1.4});
  // (15 Dec, his photos 140-143: a plain sheet of steel blue in a frame of angle, shut by a hasp and padlock at its free edge)
  const blue = new THREE.MeshStandardMaterial({color: 0x5f90b8, roughness: 0.55, metalness: 0.35}), w = dx1 - dx0;
  const rim = new THREE.MeshStandardMaterial({color: 0x527fa3, roughness: 0.6, metalness: 0.35});
  box(w, 2.12, 0.05, blue, -w / 2, 1.07, 0, pv);
  for (const s of [-1, 1]) { for (const y of [0.04, 2.1]) box(w, 0.06, 0.02, rim, -w / 2, y, s * 0.035, pv); for (const x of [-0.03, -w + 0.03]) box(0.06, 2.12, 0.02, rim, x, 1.07, s * 0.035, pv); }
  const brass = new THREE.MeshStandardMaterial({color: 0x8a6d2b, metalness: 0.6, roughness: 0.4});
  box(0.05, 0.2, 0.02, M.chrome, -w + 0.06, 1.1, -0.045, pv); box(0.12, 0.04, 0.03, M.chrome, -w + 0.08, 1.15, -0.06, pv);   // the hasp
  box(0.06, 0.07, 0.03, brass, -w + 0.06, 1.04, -0.075, pv);                                                                   // its padlock
  if (GATE_LEAVES.open) pv.rotation.y = 1.4;
  // the red BREAK GLASS call point on the building's wall by the door
  const bg = new THREE.Mesh(new THREE.CylinderGeometry(0.1, 0.1, 0.05, 24), new THREE.MeshStandardMaterial({color: 0xd31d1d, roughness: 0.4})); bg.rotation.z = Math.PI / 2; bg.position.set(X(-0.04), 1.45 - DROP, Z(dz - 0.55)); g.add(bg);
  const bt = tex(64, 64, (c, cw) => { c.fillStyle = '#7a1414'; c.beginPath(); c.arc(cw / 2, cw / 2, cw / 2 - 2, 0, 7); c.fill(); c.fillStyle = '#fff'; c.font = 'bold 10px Arial'; c.textAlign = 'center'; c.fillText('BREAK', cw / 2, 27); c.fillText('GLASS', cw / 2, 40); }, [-1, 1]);
  plane(0.15, 0.15, new THREE.MeshBasicMaterial({map: bt, transparent: true}), X(-0.075), 1.45 - DROP, Z(dz - 0.55), -Math.PI / 2, g);
  // at the steel stair's foot: which way -- the genset gate, or the emergency door
  const sg = tex(384, 128, (c, cw, ch) => { c.fillStyle = '#12a150'; c.fillRect(0, 0, cw, ch); c.fillStyle = '#fff'; c.font = 'bold 30px Arial'; c.textBaseline = 'middle';
    c.textAlign = 'left'; c.fillText('← EXIT  Genset gate', 14, ch * 0.3); c.textAlign = 'right'; c.fillText('Emergency door  EXIT →', cw - 14, ch * 0.72); }, [-1, 1]);
  box(0.06, 1.7, 0.06, M.black, X(-0.6), 0.85, Z(11.4), g);
  plane(0.9, 0.3, new THREE.MeshBasicMaterial({map: sg, side: THREE.DoubleSide}), X(-0.6), 1.85, Z(11.4), -Math.PI / 2, g);
}
function buildSlab(l, g) {
  const cr = l === 2 && cafeRoom(), well = cr ? [[cr.x + 0.04, cr.z + 1.1, cr.w - 0.08, cr.d - 1.14]] : [];
  const top = l * LEVEL - 0.015, th = l < 0 ? 0.285 : CEIL - 0.015, holes = l === 1 ? [[...ATRIUM, 0.8]] : l === 2 ? [ATRIUM, ...well] : l === 0 ? [BSTAIR] : [];
  const F = l < 0 ? BASE : BUILDING;
  slabMesh(g, F, holes, top, th);
  finishMesh(g, F, holes, l * LEVEL - 0.008, SM.fin[String(l)]);
  if (l === 0) try { basementStair(g); } catch (e) { console.warn('basement stair', e); }
  if (l === 0 || l === -1) try { fireWays(g, l); } catch (e) { console.warn('fire ways', e); }
  if (l === 0) slabMesh(g, ANNEX, [], top, 0.285);
  if (l === 1) { slabMesh(g, ANNEX, [], top, th); finishMesh(g, ANNEX, [], l * LEVEL - 0.008, SM.terrazzo); }
}
// the H stairs' tower and the cafe floor's band on the garden front (HTOWER), by floor, cut away with the front
function frontFeatures(l, g) {
  if (l < 1) return;
  const B = bucket(), w = new THREE.Group(), [X, Z] = BUILDING, zf = Z - WT, Zc = v => v - cz, [tx, tw] = HTOWER, xm = tx + tw / 2 - cx;
  const y0 = l === 1 ? LEVEL - 0.3 : 2 * LEVEL, y1 = l === 1 ? 2 * LEVEL : 2 * LEVEL + 3.2, zo = zf - TP;
  B.add(SM.render, sbx(tw, y1 - y0, TP, xm, (y0 + y1) / 2, Zc(zf - TP / 2)));
  for (let y = LEVEL + 0.15; y + 0.56 < 2 * LEVEL + 2.85; y += 0.68) {                        // the stacked windows, one column up both floors
    if (y < y0 - 0.01 || y >= y1) continue;
    const gp = new THREE.PlaneGeometry(1.9, 0.5); gp.translate(xm, y + 0.27, Zc(zo - 0.01)); B.add(SM.glass, gp);
    for (const yy of [y, y + 0.54]) B.add(SM.frame, sbx(2.02, 0.05, 0.06, xm, yy, Zc(zo - 0.02)));
    for (const dx of [-0.98, 0, 0.98]) B.add(SM.frame, sbx(0.05, 0.54, 0.06, xm + dx, y + 0.27, Zc(zo - 0.02)));
  }
  if (l === 2) {
    B.add(SM.cap, sbx(tw + 0.3, 0.14, TP + 0.3, xm, y1 + 0.07, Zc(zf - TP / 2)));               // the tower's flat cap
    const x0 = X - WT, len = tx - x0, xb = x0 + len / 2 - cx, yb = 2 * LEVEL, ze = zf - BANDP;
    B.add(SM.render, sbx(len, 1.85, BANDP, xb, yb + 0.175, Zc(zf - BANDP / 2)));                 // the band, -0.75 to 1.1
    B.add(SM.cap, sbx(len, 0.06, BANDP + 0.05, xb, yb + 1.13, Zc(zf - BANDP / 2)));
    const tri = new THREE.Shape(); tri.moveTo(0, -0.75); tri.lineTo(BANDP, -0.75); tri.lineTo(0, -1.35); tri.lineTo(0, -0.75);
    const wedge = new THREE.ExtrudeGeometry(tri, {depth: len, bevelEnabled: false}); wedge.rotateY(Math.PI / 2); wedge.translate(x0 - cx, yb, Zc(zf));
    const wm = new THREE.Mesh(muv(wedge), SM.render); wm.castShadow = wm.receiveShadow = true; wm.userData.noAO = true; w.add(wm);   // its sloped underside (unindexed: its own mesh)
    const fy0 = yb + 1.16, fy1 = yb + 2.75, fz = Zc(ze + 0.06);                                // the reed fence on its edge
    for (const y of [fy0 + 0.025, fy1 - 0.025]) B.add(SM.dark, sbx(len, 0.05, 0.05, xb, y, fz + 0.03));
    let k = 0; for (let x = x0 + 0.06; x < tx - 0.03; x += 0.11) B.add(k++ % 3 ? SM.slat : SM.slat2, sbx(0.06, fy1 - fy0 - 0.1, 0.035, x - cx, (fy0 + fy1) / 2, fz));
    for (let x = x0 + 1.2; x < tx; x += 2.4) B.add(SM.dark, sbx(0.05, fy1 - fy0, 0.05, x - cx, (fy0 + fy1) / 2, fz + 0.06));
    // 14 Dec, his genset / smoking / commons video at 60-90 s: over the reed fence the solar panels
    // stand raised on a black steel frame -- posts up from the terrace, a beam along the front and
    // the back, two rows of panels tilted to the garden, the back row higher
    const pf = Z + 0.15, pb = Z + 3.35, hf = yb + 4.0, hb = yb + 4.45, ang = Math.atan2(hb - hf, pb - pf);
    for (let x = x0 + 0.5; x < tx - 0.2; x += 2.4) for (const [pz, ph] of [[pf, hf], [pb, hb]]) B.add(SM.dark, sbx(0.08, ph - yb, 0.08, x - cx, yb + (ph - yb) / 2, Zc(pz)));
    for (const [pz, ph] of [[pf, hf], [pb, hb]]) B.add(SM.dark, sbx(tx - x0 - 0.3, 0.1, 0.08, xb, ph + 0.05, Zc(pz)));
    for (let x = x0 + 0.5; x < tx - 0.2; x += 2.4) { const rg = new THREE.BoxGeometry(0.06, 0.08, Math.hypot(pb - pf, hb - hf) + 0.3); rg.rotateX(-ang); rg.translate(x - cx, (hf + hb) / 2 + 0.1, Zc((pf + pb) / 2)); B.add(SM.dark, rg); }
    for (const [zc, yc] of [[pf + 0.8, hf + 0.32], [pf + 2.45, hf + 0.55]]) for (let x = x0 + 0.65; x + 0.5 < tx - 0.1; x += 1.06) {
      const pg = new THREE.BoxGeometry(1.0, 0.04, 1.7); pg.rotateX(-ang - 0.1); pg.translate(x - cx, yc, Zc(zc)); B.add(SM.pv, pg); }
  }
  if (l === 1) {
    // 14 Dec, his video at 66 s and the Cyber Security Room's camera (xvr3 ch2, the curve in its
    // foreground): right of the H tower, at the front's east end, the first floor's curved glass
    // bay -- a half drum of glass between white slab bands, frosted to about a metre
    const R = 1.9, bx = X + BUILDING[2] - R - 0.1 - cx, bz = Zc(zf), A0 = Math.PI / 2, AL = Math.PI;
    const frost = new THREE.MeshStandardMaterial({color: 0xe6ecef, roughness: 0.5, transparent: true, opacity: 0.82});
    const drum = (rr, h, y, open, mat) => { const c = new THREE.CylinderGeometry(rr, rr, h, 40, 1, open, A0, AL); c.translate(bx, y + h / 2, bz); B.add(mat, c); };
    drum(R + 0.14, 0.3, LEVEL - 0.3, false, SM.cap); drum(R + 0.18, 0.32, LEVEL + H, false, SM.cap);
    drum(R, H, LEVEL, true, SM.glass); drum(R - 0.02, 0.95, LEVEL, true, frost);
    for (let i = 0; i <= 6; i++) { const a = A0 + i * AL / 6; B.add(SM.frame, sbx(0.05, H, 0.05, bx + R * Math.sin(a), LEVEL + H / 2, bz + R * Math.cos(a))); }
  }
  B.flush(w); g.add(w); cutWalls.push({g: w, n: [0, -1], p: [X + BUILDING[2] / 2, Z]});
}
function buildWalls(l, g) {
  const m = MAINW[l], a = ANNEXW[l];
  if (m) blockWalls(g, l, ...(l < 0 ? BASE : BUILDING), m[2], m[0], m[1], m[3]);
  if (m) try { frontFeatures(l, g); } catch (e) { console.warn('front', e); }
  if (a) blockWalls(g, l, ...ANNEX, a[2], a[0], a[1], a[3]);
  if (l === 1) voidRail(g);          // (the Commons' stair is a piece of its own, 'cstair')
}
// the storeys under floor l as a block, open round the void (and the annex under the Commons)
function buildGhost(l, g) {
  const B = bucket(), y0 = -0.3, top = l * LEVEL - CEIL, [ax, az, aw, ad] = ATRIUM, [X, Z, W, D] = BUILDING;
  for (const [x, z, w, d] of [[X, Z, W, az - Z], [X, az + ad, W, Z + D - az - ad], [X, az, ax - X, ad], [ax + aw, az, X + W - ax - aw, ad]])
    B.add(SM.ghost, sbx(w, top - y0, d, x + w / 2 - cx, (y0 + top) / 2, z + d / 2 - cz), -CEIL);
  B.flush(g);
  // under the Commons, the Reception: its glass to the garden (Shamroze, 5 Dec
  // night), its feature wall's back to the street, red brick at its ends
  if (l === 1) { const geo = muv(sbx(ANNEX[2], H - y0, ANNEX[3], ANNEX[0] + ANNEX[2] / 2 - cx, (y0 + H) / 2, ANNEX[1] + ANNEX[3] / 2 - cz), y0);
    const m = new THREE.Mesh(geo, [SM.brick, SM.brick, SM.ceil, SM.ceil, SM.shop, SM.render]); m.castShadow = m.receiveShadow = true; m.userData.noAO = true; g.add(m); }
}
function buildGround(g) {
  // (14 Dec: open over the basement stair's opening, BSTAIR, so its flight shows going down)
  const S = new THREE.Shape(), [hx, hz, hw, hd] = BSTAIR, P = (s, pts) => { s.moveTo(pts[0][0] - cx, -(pts[0][1] - cz)); for (const q of pts.slice(1)) s.lineTo(q[0] - cx, -(q[1] - cz)); };
  P(S, [[-22, -25.5], [54, -25.5], [54, 56.5], [-22, 56.5]]);
  for (const [hx, hz, hw, hd] of [BSTAIR]) { const hole = new THREE.Path(); P(hole, [[hx, hz], [hx, hz + hd], [hx + hw, hz + hd], [hx + hw, hz]]); S.holes.push(hole); }
  { const hole = new THREE.Path(); P(hole, W_HOLE.slice().reverse()); S.holes.push(hole); }     // the west side, low (B_WELL inside it)
  const p = new THREE.ShapeGeometry(S); p.rotateX(-Math.PI / 2); p.translate(0, -0.03, 0); muv(p);
  const m = new THREE.Mesh(p, SM.ground); m.receiveShadow = true; m.userData.noAO = true; g.add(m);
  // (24 Dec: and on to the horizon, into the haze)
  const F = new THREE.Shape(), hole = new THREE.Path(); P(F, [[-684, -684], [716, -684], [716, 716], [-684, 716]]); P(hole, [[-22, -25.5], [-22, 56.5], [54, 56.5], [54, -25.5]]); F.holes.push(hole);
  const q = new THREE.ShapeGeometry(F); q.rotateX(-Math.PI / 2); q.translate(0, -0.03, 0); muv(q); const far = new THREE.Mesh(q, SM.ground); far.receiveShadow = true; far.userData.noAO = true; g.add(far);
  // (the west side's opening has its own floor on the ground floor only: from the storeys above, earth)
  { const w = new THREE.Shape(); P(w, [[-6, 12], [3, 12], [3, 47], [-6, 47]]); const e = new THREE.ShapeGeometry(w); e.rotateX(-Math.PI / 2); e.translate(0, -DROP - 0.4, 0); muv(e); const m = new THREE.Mesh(e, SM.ground); m.receiveShadow = true; m.userData.noAO = true; g.add(m); }
  // the soft dark where the walls meet the ground (light that does not get in between)
  const pos = [], col = [], idx = [];
  for (const [x, z, w, d] of [BUILDING, ANNEX]) { const S_ = [[0, 0.36], [0.35, 0.2], [1.0, 0.07], [2.2, 0]], b0 = pos.length / 3;
    for (const [o, a] of S_) for (const [sx, sz] of [[-1, -1], [1, -1], [1, 1], [-1, 1]]) { pos.push(x + w / 2 + sx * (w / 2 + o) - cx, 0.014, z + d / 2 + sz * (d / 2 + o) - cz); col.push(0, 0, 0, a); }
    for (let i = 0; i < S_.length - 1; i++) for (let k = 0; k < 4; k++) { const a = b0 + i * 4 + k, b = b0 + i * 4 + (k + 1) % 4; idx.push(a, b, a + 4, b, b + 4, a + 4); } }
  const sk = new THREE.BufferGeometry(); sk.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); sk.setAttribute('color', new THREE.Float32BufferAttribute(col, 4)); sk.setIndex(idx); sk.computeVertexNormals();
  const dark = new THREE.Mesh(sk, new THREE.MeshBasicMaterial({vertexColors: true, transparent: true, depthWrite: false, side: THREE.DoubleSide, polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -2}));
  dark.renderOrder = -1; dark.userData.noAO = true; dark.userData.own = 1; g.add(dark);
}
// "Outside": roofs on the cafe floor's rooms and the two outbuildings, solar
// panels on the Prompt Cafe's and the Mosque's (his video at 28 s)
function buildRoofs(g) {
  const B = bucket(), pv = [], COVER = ['Prompt Cafe', 'Pantry', 'Mosque', 'Ablution Area', 'Cafe Shoe Rack', 'Inverter Room', 'Cafe Stairs', 'Prompt Cafe Gate', 'Cafe Hand Washing', 'Washroom', '140-H Lobby Area'];
  for (const n of COVER) { const r = rooms[n]; if (!r) continue;
    const y = (r.level || 0) * LEVEL + H, o = 0.15, xm = r.x + r.w / 2 - cx, zm = r.z + r.d / 2 - cz, W2 = r.w + 2 * o, D2 = r.d + 2 * o;
    B.add(SM.roof, sbx(W2, 0.22, D2, xm, y + 0.11, zm));
    for (const s of [-1, 1]) { B.add(SM.cap, sbx(W2, 0.18, 0.12, xm, y + 0.31, zm + s * (D2 / 2 - 0.06))); B.add(SM.cap, sbx(0.12, 0.18, D2 - 0.24, xm + s * (W2 / 2 - 0.06), y + 0.31, zm)); }
    if (n === 'Prompt Cafe' || n === 'Mosque') for (let z = r.z + 0.9; z < r.z + r.d - 1.0; z += 2.1) {
      const xs = []; for (let x = r.x + 0.6; x < r.x + r.w - 0.5; x += 1.06) { xs.push(x); pv.push([x - cx, y + 0.55, z - cz]); }
      if (!xs.length) continue;
      const a = xs[0] - 0.5, b = xs[xs.length - 1] + 0.5;
      for (const [dz, h] of [[-0.78, 0.4], [0.78, 0.72]]) { B.add(SM.steel, sbx(b - a, 0.04, 0.05, (a + b) / 2 - cx, y + h, z + dz - cz));
        for (let x = a + 0.1; x <= b; x += 2.12) B.add(SM.steel, sbx(0.04, h - 0.22, 0.04, x - cx, y + 0.22 + (h - 0.22) / 2, z + dz - cz)); }
    }
  }
  B.flush(g);
  if (pv.length) {
    const im = new THREE.InstancedMesh(new THREE.BoxGeometry(1.0, 0.04, 1.7), SM.pv, pv.length), m4 = new THREE.Matrix4(), q = new THREE.Quaternion().setFromEuler(new THREE.Euler(-0.21, 0, 0)), one = new THREE.Vector3(1, 1, 1);
    pv.forEach((p, i) => im.setMatrixAt(i, m4.compose(new THREE.Vector3(p[0], p[1], p[2]), q, one)));
    im.castShadow = im.receiveShadow = true; im.userData.noAO = true; g.add(im);
  }
}
// a place up on a floor but out past the building (the AC units, the solar
// array behind) stands on a steel frame down to the ground, not in the air
function buildStilts(l, g) {
  const B = bucket(), ov = (r, A) => Math.max(0, Math.min(r.x + r.w, A[0] + A[2]) - Math.max(r.x, A[0])) * Math.max(0, Math.min(r.z + r.d, A[1] + A[3]) - Math.max(r.z, A[1]));
  for (const r of D.rooms) {
    if ((r.level || 0) !== l || l < 1 || !(r.w > 0) || (ov(r, BUILDING) + ov(r, ANNEX)) / (r.w * r.d) > 0.5) continue;
    const top = l * LEVEL, nx = Math.max(1, Math.round(r.w / 4)), nz = Math.max(1, Math.round(r.d / 4));
    B.add(SM.steel, sbx(r.w, 0.14, r.d, r.x + r.w / 2 - cx, top - 0.08, r.z + r.d / 2 - cz));
    for (const z of [r.z + 0.1, r.z + r.d - 0.1]) B.add(SM.steel, sbx(r.w, 0.25, 0.12, r.x + r.w / 2 - cx, top - 0.28, z - cz));
    for (let i = 0; i <= nx; i++) for (let j = 0; j <= nz; j++) { if (i && j && i < nx && j < nz) continue;
      const x = r.x + 0.1 + (r.w - 0.2) * i / nx, z = r.z + 0.1 + (r.d - 0.2) * j / nz;
      B.add(SM.steel, sbx(0.16, top - 0.15, 0.16, x - cx, (top - 0.15) / 2, z - cz)); }
  }
  B.flush(g);
}
const parts = {};
function piece(key) {
  if (parts[key]) return parts[key];
  const g = new THREE.Group(); root.add(g); g.visible = false; parts[key] = g;
  const [k, a] = key.split(':'), l = +a;
  try {
    if (k === 'slab') buildSlab(l, g); else if (k === 'walls') buildWalls(l, g); else if (k === 'ghost') buildGhost(l, g);
    else if (k === 'ground') buildGround(g); else if (k === 'roofs') buildRoofs(g); else if (k === 'stilts') buildStilts(l, g);
    else if (k === 'cstair') stair(g); else if (k === 'cafeU') buildCafeU(g);
  } catch (e) { console.warn('structure', key, e); }
  tagStill(g); lotPart(key);
  return g;
}
// the walls between the camera and the inside are hidden (not in "Outside")
// (walking: only a wall between the camera and the figure, so outdoors the building stays whole)
let walkSt = null;
function cutaway() {
  const all = view === 'outside', ex = cx - cam.position.x, ez = cam.position.z + cz, P = walkSt && walkSt.on ? walkSt.p : null;
  let changed = false;
  for (const w of cutWalls) {
    let keep = all || (ex - w.p[0]) * w.n[0] + (ez - w.p[1]) * w.n[1] <= 0 || (P && (P[0] - w.p[0]) * w.n[0] + (P[1] - w.p[1]) * w.n[1] > 0);
    // (out of the walk that reads null, which three.js still draws: the
    // building's walls have always stayed so, in the views as approved; a
    // place's own solid front -- the Board Room's -- is hidden for real)
    if (w.g.userData.cut) keep = !!keep;
    if (w.g.visible !== keep) { w.g.visible = keep; changed = true; }
  }
  // (mid-stride the sun's shadows wait until the figure stands: never a hitch while walking)
  if (changed) { if (walkSt && walkSt.on && walkSt.moving) walkSt.shadowLater = true; else if (J.drawn) J.shade = performance.now(); else R.shadowMap.needsUpdate = true; invalidate(300); }     // (23 Dec: nor while the building is turned)
}
function showShells() {
  if (is141) return;
  const fl = view.startsWith('floor:') ? +view.slice(6) : null, out = view === 'outside', want = new Set();
  // an upper floor stands on the storeys under it, and they on the ground -- not in the dark
  if (fl != null) { want.add('slab:' + fl); want.add('walls:' + fl); if (fl >= 1) { want.add('ghost:' + fl); want.add('stilts:' + fl); } if (fl >= 0) want.add('ground'); }
  if (wide(view)) for (const [l] of FLOORS) { if (out && l < 0) continue; want.add('slab:' + l); want.add('walls:' + l); if (l >= 1) want.add('stilts:' + l); }
  if (out) { want.add('ground'); want.add('roofs'); }
  // the Commons' steel stair: from the ground floor too (the walk climbs it in sight)
  if ((fl === 0 || fl === 1 || wide(view)) && FLOORS.some(f => f[0] === 1)) want.add('cstair:1');
  if (fl === 1 && !is141) want.add('cafeU:1');      // the stair up to the cafe floor, seen from the first floor
  for (const k of want) piece(k);
  for (const k of Object.keys(parts)) parts[k].visible = want.has(k);
  cutaway();
}
// the courtyard is seen through the void from the first and cafe floors
const THROUGH = {1: ['Courtyard'], 2: ['Courtyard']};
function through() {
  const l = view.startsWith('floor:') ? +view.slice(6) : null;
  for (const n of THROUGH[l] || []) { const r = rooms[n]; if (!r) continue;
    if (joined()) { groups[n].visible = true; continue; }          // (the worker builds it)
    try { buildRoom(r); } catch (e) {}
    if (!baked[n]) { root.updateMatrixWorld(true); baked[n] = 1; try { bakeAO(local(r), groups[n]); } catch (e) {} try { compactRoom(n); } catch (e) {} }
    groups[n].visible = true; }
}
const backdropList = [];
function backdrops() { backdropList.forEach(m => { m.visible = view === m.userData.backdrop; }); }
function show(v) { if (phOn) leaveCameraView(true);
  if (walkSt && walkSt.on && v !== 'floor:' + walkSt.l) walkSt.exit(true);
  // 23 Dec: a floor or the whole building answers at once and fills in (work); a place alone is built here
  view = v; if (!(walkSt && walkSt.on)) setHour(); const jn = joined(); if (!jn) buildVisible(); D.rooms.forEach(r => { groups[r.name].visible = inView(r) && !hidden(r); }); through(); backdrops(); showShells(); if (!jn) bakeVisible();
  drawSet(); letGo(); drawBar(); panel(); frame(); paint(); R.shadowMap.needsUpdate = true; surfSoon(); poke(30); }
function frame() {
  if (view === 'none') return;         // (nothing is shown: the 3D is only there for a game)
  // from the front, through the glass (as his FM-Twin looks in)
  // 5 Dec night: "Outside" -- the annex, the garden and the building from the
  // street's corner on the Entrance side, a little above head height
  // (fitted: the main block to its roofs and the annex to the Commons' rails, so the Commons is never cut off)
  if (view === 'outside') { const pts = [], dir = [-0.55, 0.42, -0.75];
    for (const [[x, z, w, d], top] of [[BUILDING, 2 * LEVEL + H + 0.4], [ANNEX, LEVEL + 1.2]])
      for (const [px, pz] of [[x, z], [x + w, z], [x, z + d], [x + w, z + d]]) for (const py of [0, top]) pts.push([MX * (px - cx), py, pz - cz]);
    const [tx, tz, dist] = fitFrame(pts, 3.2, dir); look(tx, 3.2, tz, dir, dist, 56); return; }
  if (wide(view) || view.startsWith('floor:')) {
    // 5 Dec night: fitted to the frame, not guessed from the floor's size --
    // in perspective the near edge (the Commons on its annex, the parking)
    // spread under the frame while the far one left a band empty. Every
    // place's corners, at its floor and its wall tops, and on an upper floor
    // down to the ground too, so the storeys it stands on are in sight.
    const rs = D.rooms.filter(inView), fl = wide(view) ? null : +view.slice(6), y = fl == null ? 0 : fl * LEVEL, pts = [], dir = [0.12, 0.95, -0.85];
    for (const r of rs) { const l = (r.level || 0) * LEVEL, ys = fl != null && fl >= 1 ? [l, l + H, 0] : [l, l + H];
      for (const [px, pz] of [[r.x, r.z], [r.x + r.w, r.z], [r.x, r.z + r.d], [r.x + r.w, r.z + r.d]]) for (const py of ys) pts.push([MX * (px - cx), py, pz - cz]); }
    const span = Math.hypot(Math.max(...rs.map(r => r.x + r.w)) - Math.min(...rs.map(r => r.x)), Math.max(...rs.map(r => r.z + r.d)) - Math.min(...rs.map(r => r.z)));
    const [tx, tz, dist] = fitFrame(pts, 0.4 + y, dir);
    look(tx, 0.4 + y, tz, dir, dist, span);
  }
  else { const r = rooms[view], out = r.kind === 'entrance';
    // a room turned to the side is looked into through its own glass, not over its back wall
    const dir = out ? [0.2, 1.35, -0.75] : r.opens === '+x' ? [MX * 0.8, 0.85, -0.3] : r.opens === '-x' ? [-MX * 0.8, 0.85, -0.3] : r.opens === '+z' ? [0.3, 0.85, 0.8] : [0.3, 0.85, -0.8];
    look(MX * (r.x - cx + r.w / 2), 0.7 + (r.level || 0) * LEVEL, r.z - cz + r.d / 2, dir, (out ? 0.95 : 0.98) * Math.hypot(r.w, r.d)); }
}
const _d = new THREE.Vector3();
// 1 Dec: the zoom-out limit follows the framing -- a fixed 40 m cut "Whole
// building" (75 m for 140-H) and "Ground" (72 m) back to the middle of the
// campus. A room view puts it back to 40 m (its framing is far less).
// `span` given: dist is already fitted to this frame's shape (fitFrame), and
// span sizes the sun's shadow box
function look(tx, ty, tz, dir, dist, span) {
  const a = wrap.clientWidth / wrap.clientHeight, k = span || a >= 1 ? 1 : 1 / Math.max(a, 0.55), far = dist * k;
  ctl.maxDistance = Math.max(40, far * 1.3);
  ctl.target.set(tx, ty, tz); _d.set(dir[0], dir[1], dir[2]).normalize().multiplyScalar(far);
  cam.position.set(tx + _d.x, ty + _d.y, tz + _d.z); ctl.update(); depthFit(); sunFit(tx, ty, tz, span || dist); cutaway(); invalidate(900);
}
// the aim and distance at which world points [x, y, z] all sit inside the
// frame (a margin left for the pills on top and the hint below): the aim
// slides toward the side that overflows and the distance follows the spread
const _fc = new THREE.PerspectiveCamera(), _fv = new THREE.Vector3(), _fu = new THREE.Vector3(), _fr = new THREE.Vector3(), _fd = new THREE.Vector3();
function fitFrame(pts, ty, dir) {
  const a = wrap.clientWidth / Math.max(1, wrap.clientHeight), t = Math.tan(THREE.MathUtils.degToRad(cam.fov / 2));
  _fc.fov = cam.fov; _fc.aspect = a; _fc.near = 0.05; _fc.far = 5000; _fc.updateProjectionMatrix();
  _fd.set(dir[0], dir[1], dir[2]).normalize();
  const xs = pts.map(p => p[0]), zs = pts.map(p => p[2]);
  let x = (Math.min(...xs) + Math.max(...xs)) / 2, z = (Math.min(...zs) + Math.max(...zs)) / 2,
    dist = Math.max(4, Math.hypot(Math.max(...xs) - Math.min(...xs), Math.max(...zs) - Math.min(...zs)));
  for (let i = 0; i < 24; i++) {
    _fc.position.set(x + _fd.x * dist, ty + _fd.y * dist, z + _fd.z * dist); _fc.lookAt(x, ty, z); _fc.updateMatrixWorld();
    let lo = 9, hi = -9, l = 9, r = -9;
    for (const p of pts) { _fv.set(p[0], p[1], p[2]).project(_fc); lo = Math.min(lo, _fv.y); hi = Math.max(hi, _fv.y); l = Math.min(l, _fv.x); r = Math.max(r, _fv.x); }
    _fu.set(0, 1, 0).applyQuaternion(_fc.quaternion); _fr.set(1, 0, 0).applyQuaternion(_fc.quaternion);
    z += ((lo + hi) / 2 - 0.02) * dist * t / Math.max(0.25, _fu.z);
    if (Math.abs(_fr.x) > 0.25) x += (l + r) / 2 * dist * t * a / _fr.x;
    dist *= Math.max((hi - lo) / 1.7, (r - l) / 1.8);
  }
  return [x, z, dist];
}
// 3 Dec: the sun's shadow box follows what is shown. It was a fixed 24 m
// square on the campus's middle, so most places -- the entrance included --
// lay outside it and cast no shadow at all, on desktops as on phones.
scene.add(key.target);
function sunFit(tx, ty, tz, span, low) {
  const s = Math.max(1, span / 18), h = Math.max(7, span * 0.62);
  key.target.position.set(tx, ty, tz);
  // a lower sun from the side and a little behind: every view looks in from
  // -z, and a sun behind the viewer (as it was) laid each shadow behind its
  // object, out of sight, and lit everything flat -- the toy look
  // (walking: lower still, an evening sun with long shadows)
  if (low) key.position.set(tx + 11 * s, ty + 7.5 * s, tz + 4 * s);
  // (24 Dec: from the street the sun stood behind the building and its front lay flat in the shade: there it
  // comes from the side of the street, along the front; and lower towards the evening)
  else if (view === 'outside') key.position.set(tx - 10 * s, ty + (6 + 4 * Math.max(0, hourWas)) * s, tz - 5.5 * s);
  else key.position.set(tx + 8 * s, ty + (9 + 2 * Math.max(0, hourWas)) * s, tz + 5 * s);
  Object.assign(key.shadow.camera, {left: -h, right: h, top: h, bottom: -h, near: 0.5, far: 40 * s + span});
  key.shadow.camera.updateProjectionMatrix();
  key.shadow.bias = span > 40 ? -0.0008 : -0.0004;
  R.shadowMap.needsUpdate = true;
}
// 1 Dec: from far off a near plane of 0.1 m leaves the depth buffer too coarse
// for the floors laid 3-4 mm over the base (lobby, carpet, lounge, generic
// places) -- they would shimmer. The near plane moves out with the distance
// (never past 0.6 m, so nothing close is cut) and the far plane grows with it;
// the far plane goes in 50 m steps so a drag does not rebuild it every frame.
function depthFit() {
  const d = cam.position.distanceTo(ctl.target), n = THREE.MathUtils.clamp(d / 150, 0.1, 0.6),
    f = Math.max(200, Math.ceil(d * 4 / 50) * 50);
  if (Math.abs(n - cam.near) > 0.02 || f !== cam.far) { cam.near = n; cam.far = f; cam.updateProjectionMatrix(); }
  airy();
}
function drawBar() {
  bar.innerHTML = '';
  const lvl = levelOf(view);
  const add = (t, on, fn, cls) => { const b = document.createElement('button'); b.textContent = t; b.className = (on ? 'on ' : '') + (cls || ''); b.onclick = fn; bar.appendChild(b); };
  // walking: a floor's button takes the figure there, a place's name to its door
  const wk = !!(walkSt && walkSt.on);
  // 7 Dec: a room with a 3D photo can be seen as its camera sees it
  if (phOn) add('✕ Exit camera view', true, () => leaveCameraView(), 'fl');
  else if (PH[view]) add('📷 Camera view', false, () => cameraView(view), 'fl wkb');
  if (!is141 && walkSt) add(wk ? '✕ Exit walk' : '🚶 Walk', wk, () => walkSt.toggle(), 'fl wkb');
  FLOORS.forEach(([l, t]) => add(t, view === 'floor:' + l, () => wk ? walkSt.floor(l) : show('floor:' + l), 'fl'));
  add('Whole building', view === 'both', () => show('both'), 'fl');
  if (!is141) add('Outside view', view === 'outside', () => show('outside'), 'fl');   // (a place is called "Outside")
  if (lvl !== null) {
    const sp = document.createElement('span'); sp.className = 'sep'; bar.appendChild(sp);
    D.rooms.filter(r => (r.level || 0) === lvl).forEach(r => add(r.name.replace('140-H ', ''), view === r.name, () => wk ? walkSt.toRoom(r.name) : show(r.name)));
  }
}
// with many places the chip is one line: everybody counted, in how many of the
// places a camera read. 23 Dec: a place nobody reads is said, never a zero, and
// with none read at all (the loop stopped) the chip does not say Live
function chipText() {
  const read = D.rooms.filter(r => r.people != null), off = D.rooms.length - read.length;
  if (!read.length) return '<b style="color:#9aa4b1">&#9679; Not live</b> · no camera reading now';
  // 23 Dec: the street and the car parks are said apart, as the page counts them
  const sum = a => a.reduce((s, r) => s + r.people, 0), inn = read.filter(r => !r.out), out = sum(read.filter(r => r.out)), n = sum(inn);
  return '<b>&#9679; Live</b> · ' + (n ? n + (n === 1 ? ' person' : ' people') + ' in ' + inn.filter(r => r.people).length + ' of ' : 'nobody in ') +
    inn.length + ' places' + (out ? ' · ' + out + ' outside' : '') + (off ? ' · ' + off + ' not read' : '');
}
document.getElementById('live').innerHTML = chipText();
// 1 Dec: a touch screen's words (a phone has no scroll wheel and no click)
const how = document.getElementById('how');
if (coarse && how) how.innerHTML = 'Drag to turn &middot; pinch to zoom &middot; <b>tap a glow</b>';

// ------------------------------------------------------------- picking
const ray = new THREE.Raycaster(), m2 = new THREE.Vector2();
let down = null;
cv.addEventListener('pointerdown', e => { down = [e.clientX, e.clientY]; });
cv.addEventListener('pointerup', e => {
  if (phOn || !down || Math.hypot(e.clientX - down[0], e.clientY - down[1]) > 6) return;
  const b = cv.getBoundingClientRect(); m2.x = ((e.clientX - b.left) / b.width) * 2 - 1; m2.y = -((e.clientY - b.top) / b.height) * 2 + 1;
  ray.setFromCamera(m2, cam);
  const hit = ray.intersectObjects(picks.filter(o => o.visible && (!o.parent || o.parent.visible)), false)[0];
  if (!hit) return;
  let o = hit.object; while (o && !o.userData.asset && !o.userData.room) o = o.parent;
  // 3 Dec: in the intelligence views a click on a room opens its panel
  if (mode !== 'live' && o && o.userData.room) { selRoom = o.userData.room; panel(); markSel(); return; }
  if (o && o.userData.asset) select(o.userData.asset, true);
  else if (o && o.userData.room && (wide(view) || view.startsWith('floor:'))) show(o.userData.room);
});

// ================================================= 23 Dec: one drawing
// Shamroze: "3d behtar karo ... chez hang na ho, smooth chale". From outside, a floor or the whole
// building was drawn piece by piece: 1,650 draws a frame on the ground floor, 2,800 for the whole
// building (450 ms a frame on a slow phone), and each place was built in one go when its floor was
// chosen (2.2 s without an answer). In those views the still pieces are now drawn as joined copies:
//  - the places of a floor in lots of a few (`J.list`), and each part of the building's shell; a lot's
//    pieces are joined by what their surface is made of. A piece's colour, gloss, glow and texture
//    size come from a small table (PAL, a row a material), so a hundred materials are one draw;
//  - plants and people are drawn as many of one shape at once (herdSync), a light copy of the shape
//    (static/far, walk_tools/far_shapes.py) where they are far from the eye;
//  - the glows of a lot are one draw, its contact shadows and its name signs one picture each.
// The pieces themselves stay where they were, on the layer the camera does not draw but the finger
// still finds (JL): clicks, seats, live figures and colours work on them as before. One place alone,
// the walk and the camera view draw the pieces themselves, as before. Nothing is built in one go: the
// worker (`work`) builds, shades and joins in steps of ~12 ms, what is on screen first, then, while
// nobody turns it, the other floors. Any builder's pieces are joined: nothing here knows a room.
const JL = 1, J = {on: !!R.capabilities.isWebGL2, list: [], of: {}, drawn: false, walk: false, shade: false, touch: 0, slow: [], uber: new Map()};
ray.layers.enable(JL);
const PAL = (() => { const rows = phone ? 32 : 64, a = new Float32Array(1024 * rows * 4), t = new THREE.DataTexture(a, 1024, rows, THREE.RGBAFormat, THREE.FloatType);
  t.needsUpdate = true; return {a, t, max: rows * 256, n: 0, of: new Map(), pic: new Set(), free: []}; })();
// a texture's size and place on its piece: [repeat x, y, offset x, y]; null where it is turned
function uvOf(t) { if (!t) return [1, 1, 0, 0]; if (t.channel) return null; if (t.matrixAutoUpdate) t.updateMatrix();
  const e = t.matrix.elements; return Math.abs(e[1]) + Math.abs(e[3]) > 1e-6 ? null : [e[0], e[4], e[6], e[7]]; }
function palPut(k, m) {
  const a = PAL.a, o = k * 16, c = m.color, e = m.emissive, g = m.emissiveIntensity == null ? 1 : m.emissiveIntensity, u = PAL.pic.has(k) ? null : uvOf(m.map || m.roughnessMap), n = uvOf(m.normalMap);
  a[o] = c.r; a[o + 1] = c.g; a[o + 2] = c.b; a[o + 3] = m.roughness == null ? 1 : m.roughness;
  a[o + 4] = e ? e.r * g : 0; a[o + 5] = e ? e.g * g : 0; a[o + 6] = e ? e.b * g : 0; a[o + 7] = m.metalness || 0;
  a.set(u || [1, 1, 0, 0], o + 8); a[o + 12] = n ? n[0] : 1; a[o + 13] = n ? n[1] : 1; a[o + 14] = m.normalScale ? m.normalScale.x : 1; a[o + 15] = m.transparent ? m.opacity : 1;
  PAL.t.needsUpdate = true;
}
function palRow(m, asset, pic) {        // (an asset's pieces have rows of their own: a tapped one turns blue)
  const k = m.uuid + '|' + (asset || '') + (pic ? '|p' : ''); let r = PAL.of.get(k);
  if (r == null) { if (PAL.free.length) r = PAL.free.pop(); else if (PAL.n >= PAL.max) return -1; else r = PAL.n++; PAL.of.set(k, r); if (pic) PAL.pic.add(r); }
  palPut(r, m); return r;
}
function palShader(s) {
  s.uniforms.tPal = {value: PAL.t};
  s.vertexShader = 'attribute float aM;\nuniform highp sampler2D tPal;\nvarying vec4 vPC;\nvarying vec4 vPE;\nvarying vec2 vPN;\n' +
    'vec4 palAt(int k) { int i = int(aM + 0.5) * 4 + k; return texelFetch(tPal, ivec2(i % 1024, i / 1024), 0); }\n' +
    s.vertexShader.replace('#include <uv_vertex>', '#include <uv_vertex>\nvPC = palAt(0); vPE = palAt(1); { vec4 pa = palAt(2), pb = palAt(3); vPN = pb.zw;\n' +
      '#ifdef USE_MAP\nvMapUv = uv * pa.xy + pa.zw;\n#endif\n#ifdef USE_ROUGHNESSMAP\nvRoughnessMapUv = uv * pa.xy + pa.zw;\n#endif\n#ifdef USE_NORMALMAP\nvNormalMapUv = uv * pb.xy;\n#endif\n}');
  const ch = THREE.ShaderChunk;
  s.fragmentShader = 'varying vec4 vPC;\nvarying vec4 vPE;\nvarying vec2 vPN;\n' + s.fragmentShader
    .replace('vec4 diffuseColor = vec4( diffuse, opacity );', 'vec4 diffuseColor = vec4( vPC.rgb, vPN.y );')
    .replace('vec3 totalEmissiveRadiance = emissive;', 'vec3 totalEmissiveRadiance = vPE.rgb;')
    .replace('#include <roughnessmap_fragment>', ch.roughnessmap_fragment.replace('= roughness;', '= vPC.a;'))
    .replace('#include <metalnessmap_fragment>', ch.metalnessmap_fragment.replace('= metalness;', '= vPE.a;'))
    .replace('#include <normal_fragment_maps>', ch.normal_fragment_maps.replace(/normalScale/g, 'vec2(vPN.x)'));
}
const texSig = t => t ? [t.source.uuid, t.wrapS, t.wrapT, t.colorSpace, t.anisotropy, t.minFilter, t.magFilter].join() : '-';
const ODD_MAPS = ['aoMap', 'lightMap', 'bumpMap', 'displacementMap', 'emissiveMap', 'metalnessMap', 'alphaMap', 'envMap'];
const INST = new Map();            // a scanned plant's shape -> its name among the light copies
const FAR = new Map(), farOf = new Map();          // the light copies by name; a person's full shape -> its name
const plainHook = THREE.Material.prototype.onBeforeCompile;
// what a piece can be joined with: the same key, the same draw; null = it is drawn by itself
function classOf(o) {
  const m = o.material, ge = o.geometry, u = o.userData;
  if (!m || Array.isArray(m) || !ge || !ge.attributes.position || !ge.attributes.normal || Object.keys(ge.morphAttributes).length || m.wireframe || !m.color || m.onBeforeCompile !== plainHook) return null;
  const std = m.type === 'MeshStandardMaterial', base = m.type === 'MeshBasicMaterial', cast = +o.castShadow, sh = cast + '|' + o.renderOrder + '|' + m.side + '|' + (m.polygonOffset ? m.polygonOffsetFactor + ',' + m.polygonOffsetUnits : ''),
    bare = !ODD_MAPS.some(k => m[k]) && !m.flatShading && m.depthTest && m.blending === THREE.NormalBlending, plain = bare && !m.transparent && m.depthWrite;
  if (u.ao && m.alphaMap && m.alphaMap.image) return {kind: 'ao', key: 'ao'};
  if (u.sign && m.map && m.map.image && uvOf(m.map)) return {kind: 'sign', key: 'sign'};
  if (plain && (std || base) && uvOf(m.map) && uvOf(m.normalMap)) {
    // a small picture used once on a piece (a poster, a screen, a panel): on one sheet with the lot's others
    if (m.map && !m.normalMap && !m.roughnessMap && small(m.map) && once(ge, uvOf(m.map))) return {kind: 'pic', key: ['p', base ? 'b' : 's', sh, m.vertexColors, m.toneMapped, m.envMapIntensity, m.alphaTest].join('|')};
    if (base) return {kind: 'pal', key: ['b', sh, texSig(m.map), m.vertexColors, m.toneMapped, m.alphaTest].join('|')};
    const nu = uvOf(m.normalMap), ru = uvOf(m.roughnessMap), mu = uvOf(m.map || m.roughnessMap);
    if ((!m.normalMap || (m.normalScale.x === m.normalScale.y && !nu[2] && !nu[3])) && (!m.roughnessMap || (ru && ru.every((v, i) => v === mu[i]))))
      return {kind: 'pal', key: ['s', sh, texSig(m.map), texSig(m.normalMap), texSig(m.roughnessMap), m.vertexColors, m.envMapIntensity, m.alphaTest].join('|')};
  }
  // glass and other tinted sheets with no picture on them: their tint and how clear they are, from the table
  if (bare && m.transparent && !m.map && !m.normalMap && !m.roughnessMap && !m.vertexColors && !m.alphaTest && (std || base || (m.type === 'MeshPhysicalMaterial' && !m.transmission && !m.clearcoat && !m.sheen)))
    return {kind: 'tint', key: ['t', base ? 'b' : 's', sh, m.toneMapped, m.envMapIntensity].join('|')};
  if (u.asset) return null;        // (its own material may change: it stays itself)
  const maps = m.map || ODD_MAPS.some(k => m[k]) || m.normalMap || m.roughnessMap;
  return {kind: 'own', key: ['o', sh, o.receiveShadow, m.vertexColors, !!ge.attributes.color, maps ? m.uuid : [m.type, m.color.getHex(), m.opacity, m.roughness, m.metalness, m.emissive ? m.emissive.getHex() : 0, m.emissiveIntensity,
    m.transparent, m.depthWrite, m.blending, m.transmission, m.clearcoat, m.ior, m.envMapIntensity, m.alphaTest, m.toneMapped, m.polygonOffset, m.flatShading].join()].join('|')};
}
// (a picture with no relief gets a level one: one program on the graphics card less to wait for)
const FLATN = new THREE.DataTexture(new Uint8Array([128, 128, 255, 255]), 1, 1), FLATR = LITE ? null : FLATN; FLATN.needsUpdate = true;
const small = x => { const im = x.image; return !!im && im.width <= 512 && im.height <= 512 && im.width * im.height > 4 && x.colorSpace === THREE.SRGBColorSpace; };
function once(ge, w) {        // is the picture laid on it once, not repeated? (mirrored, it may run -1..0)
  const U = ge.attributes.uv; if (!U || U.count > 4000) return false; let a = Infinity, b = -Infinity, c = Infinity, d = -Infinity;
  for (let i = 0; i < U.count; i++) { const x = U.getX(i), y = U.getY(i); if (x < a) a = x; if (x > b) b = x; if (y < c) c = y; if (y > d) d = y; }
  const s = w[0] < 0 ? 1 : 0, x0 = Math.min(a * w[0], b * w[0]) + w[2] + s, x1 = Math.max(a * w[0], b * w[0]) + w[2] + s, y0 = Math.min(c * w[1], d * w[1]) + w[3], y1 = Math.max(c * w[1], d * w[1]) + w[3];
  return x0 > -0.002 && x1 < 1.002 && y0 > -0.002 && y1 < 1.002;
}
function uberOf(key, m, pic) {
  let u = pic ? null : J.uber.get(key); if (u) return u; const k0 = key[0];
  const common = {side: m.side, polygonOffset: m.polygonOffset, polygonOffsetFactor: m.polygonOffsetFactor, polygonOffsetUnits: m.polygonOffsetUnits, vertexColors: m.vertexColors, alphaTest: m.alphaTest};
  if (k0 === 'p') u = key[2] === 'b' ? new THREE.MeshBasicMaterial(Object.assign({map: pic, toneMapped: m.toneMapped}, common)) : new THREE.MeshStandardMaterial(Object.assign({map: pic, normalMap: FLATR, envMapIntensity: m.envMapIntensity}, common));
  else if (k0 === 't') { u = key[2] === 'b' ? new THREE.MeshBasicMaterial(Object.assign({toneMapped: m.toneMapped}, common)) : new THREE.MeshStandardMaterial(Object.assign({envMapIntensity: m.envMapIntensity}, common));
    u.transparent = true; u.depthWrite = false; u.forceSinglePass = true; }        // (panes behind panes, in any order)
  else if (k0 === 'b') u = new THREE.MeshBasicMaterial(Object.assign({map: m.map, toneMapped: m.toneMapped}, common));
  else u = new THREE.MeshStandardMaterial(Object.assign({map: m.map, normalMap: m.normalMap || (m.map ? FLATR : null), roughnessMap: m.roughnessMap, envMapIntensity: m.envMapIntensity}, common));
  u.onBeforeCompile = palShader; if (!pic) J.uber.set(key, u); return u;
}
// one piece written into its lot's arrays, in the building's own frame
function fillPiece(A, it, vo, io) {
  const ge = it.o.geometry, at = ge.attributes, P = at.position, N = at.normal, U = at.uv, C = at.color, I = ge.index, n = P.count, e = it.e;
  const a = e[0], b = e[1], c = e[2], d = e[4], f = e[5], g = e[6], h = e[8], i = e[9], j = e[10], tx = e[12], ty = e[13], tz = e[14];
  const k0 = f * j - g * i, k1 = g * h - d * j, k2 = d * i - f * h, k3 = i * c - j * b, k4 = j * a - h * c, k5 = h * b - i * a, k6 = b * g - c * f, k7 = c * d - a * g, k8 = a * f - b * d;
  const flip = a * k0 + b * k1 + c * k2 < 0, s = flip ? -127 : 127, raw = P.array instanceof Float32Array && !P.isInterleavedBufferAttribute ? P.array : null;
  const pos = A.pos, nor = A.nor, bb = A.bb;
  for (let v = 0, q = vo * 3, r = vo * 4; v < n; v++, q += 3, r += 4) {
    let x, y, z; if (raw) { x = raw[v * 3]; y = raw[v * 3 + 1]; z = raw[v * 3 + 2]; } else { x = P.getX(v); y = P.getY(v); z = P.getZ(v); }
    const X = a * x + d * y + h * z + tx, Y = b * x + f * y + i * z + ty, Z = c * x + g * y + j * z + tz;
    pos[q] = X; pos[q + 1] = Y; pos[q + 2] = Z;
    if (X < bb[0]) bb[0] = X; if (X > bb[3]) bb[3] = X; if (Y < bb[1]) bb[1] = Y; if (Y > bb[4]) bb[4] = Y; if (Z < bb[2]) bb[2] = Z; if (Z > bb[5]) bb[5] = Z;
    x = N.getX(v); y = N.getY(v); z = N.getZ(v);
    const nx = k0 * x + k3 * y + k6 * z, ny = k1 * x + k4 * y + k7 * z, nz = k2 * x + k5 * y + k8 * z, l = s / (Math.sqrt(nx * nx + ny * ny + nz * nz) || 1);
    nor[r] = nx * l; nor[r + 1] = ny * l; nor[r + 2] = nz * l;
  }
  if (U) { const w = it.uv; for (let v = 0, q = vo * 2; v < n; v++, q += 2) { const x = U.getX(v), y = U.getY(v); A.uv[q] = w ? x * w[0] + w[2] : x; A.uv[q + 1] = w ? y * w[1] + w[3] : y; } }
  if (A.row) A.row.fill(it.row, vo, vo + n);
  if (A.col) for (let v = 0, q = vo * 4; v < n; v++, q += 4) { A.col[q] = C ? C.getX(v) * 65535 : 65535; A.col[q + 1] = C ? C.getY(v) * 65535 : 65535; A.col[q + 2] = C ? C.getZ(v) * 65535 : 65535; A.col[q + 3] = 65535; }
  const m = I ? I.count : n, x1 = flip ? 2 : 1, x2 = flip ? 1 : 2, ia = I && I.array;
  for (let t = 0; t + 2 < m; t += 3) { A.idx[io + t] = vo + (ia ? ia[t] : t); A.idx[io + t + 1] = vo + (ia ? ia[t + x1] : t + x1); A.idx[io + t + 2] = vo + (ia ? ia[t + x2] : t + x2); }
}
const freeUp = at => { at.onUpload(function () { this.array = null; }); return at; };        // (on the graphics card: not kept twice)
// several small pictures laid on one sheet: each piece's texture place on it
function sheet(list, texOf) {
  const W = phone ? 1024 : 2048, pad = 4, by = list.slice().sort((p, q) => texOf(q.o).image.height - texOf(p.o).image.height); let x = 0, y = 0, row = 0;
  const on = new Map();
  for (const it of by) { const im = texOf(it.o).image, had = on.get(im); if (had) { it.at = had; it.dup = true; continue; } if (im.width + 2 * pad > W) return null; if (x + im.width + 2 * pad > W) { x = 0; y += row; row = 0; } it.at = [x + pad, y + pad, im.width, im.height]; on.set(im, it.at); x += im.width + 2 * pad; row = Math.max(row, im.height + 2 * pad); }
  const Hh = y + row, w = y ? W : x; if (Hh > 4096) return null;
  const c = document.createElement('canvas'); c.width = w; c.height = Hh; const g = c.getContext('2d', {willReadFrequently: true});      // (kept in memory: read back from the graphics card it took 0.35 s)
  for (const it of by) { const [ax, ay, aw, ah] = it.at, im = texOf(it.o).image, t = uvOf(texOf(it.o));
    if (!it.dup) { g.drawImage(im, 0, 0, aw, 1, ax, ay - pad, aw, pad); g.drawImage(im, 0, ah - 1, aw, 1, ax, ay + ah, aw, pad);       // (the edge goes on a little, so the small mips do not bleed)
    g.drawImage(im, 0, 0, 1, ah, ax - pad, ay, pad, ah); g.drawImage(im, aw - 1, 0, 1, ah, ax + aw, ay, pad, ah); g.drawImage(im, ax, ay); }
    const sx = t[0] < 0 ? 1 : 0;   // a mirrored sign: -u is 1 - u
    it.uv = [t[0] * aw / w, t[1] * ah / Hh, (ax + (t[2] + sx) * aw) / w, 1 - (ay + ah) / Hh + t[3] * ah / Hh]; }
  const t = new THREE.CanvasTexture(c); t.anisotropy = phone ? 2 : 4; t.onUpdate = () => { c.width = c.height = 1; t.onUpdate = null; }; return t;
}
const haloU = {uK: {value: 0.9}, map: {value: haloTex}};
const haloMat = new THREE.ShaderMaterial({uniforms: haloU, transparent: true, depthWrite: false, side: THREE.DoubleSide, blending: THREE.AdditiveBlending,
  vertexShader: 'attribute vec4 aP;\nattribute vec3 aC;\nvarying vec2 vU;\nvarying vec3 vC;\nvoid main() { vU = uv; vC = aC; vec4 mv = modelViewMatrix * vec4(aP.xyz, 1.0); mv.xy += position.xy * aP.w; gl_Position = projectionMatrix * mv; }',
  fragmentShader: 'uniform float uK;\nuniform sampler2D map;\nvarying vec2 vU;\nvarying vec3 vC;\nvoid main() { vec4 t = texture2D(map, vU); gl_FragColor = vec4(vC * t.rgb, uK * t.a);\n#include <tonemapping_fragment>\n#include <colorspace_fragment>\n}'});
function haloMesh(list) {
  const g = new THREE.InstancedBufferGeometry(), q = new THREE.PlaneGeometry(1, 1), P = new Float32Array(list.length * 4), C = new Float32Array(list.length * 3);
  g.index = q.index; g.setAttribute('position', q.attributes.position); g.setAttribute('uv', q.attributes.uv);
  list.forEach((it, i) => { const e = it.e, c = it.o.material.color; P.set([e[12], e[13], e[14], Math.hypot(e[0], e[1], e[2])], i * 4); C.set([c.r, c.g, c.b], i * 3); });
  g.setAttribute('aP', new THREE.InstancedBufferAttribute(P, 4)); g.setAttribute('aC', new THREE.InstancedBufferAttribute(C, 3)); g.instanceCount = list.length;
  const m = new THREE.Mesh(g, haloMat); m.frustumCulled = false; m.renderOrder = 0.3;
  list.forEach((it, i) => { it.o.userData.glowAt = [g.attributes.aC, i]; }); return m;
}
// a changed colour (an AC's glow, a tapped asset) on the joined copies too
function reGlow(o) { const w = o.userData.glowAt; if (w) { const c = o.material.color; w[0].setXYZ(w[1], c.r, c.g, c.b); w[0].needsUpdate = true; } }
function tagStill(g) { g.traverse(o => { if (!o.userData.person && !(o.parent && o.parent.userData.person)) o.userData.still = 1; }); }

// ---- the lots: a floor's places (inside the building and round it apart), and the parts of the shell
function lotKey(r) {
  for (const l of Object.keys(THROUGH)) if (THROUGH[l].includes(r.name)) return r.name;         // (seen from other floors too)
  const x = r.x + r.w / 2, z = r.z + r.d / 2, inn = is141 || (x > BUILDING[0] && x < BUILDING[0] + BUILDING[2] && z > BUILDING[1] && z < BUILDING[1] + BUILDING[3]);
  return (r.level || 0) + (inn ? ' in' : ' out');
}
function makeLots() {
  const by = {}; for (const r of D.rooms) (by[lotKey(r)] || (by[lotKey(r)] = [])).push(r);
  const most = phone ? 7 : 12;
  for (const k of Object.keys(by).sort((p, q) => Math.abs(parseInt(p) || 0) - Math.abs(parseInt(q) || 0))) {
    const rs = by[k].sort((p, q) => p.z - q.z), n = Math.ceil(rs.length / most), each = Math.ceil(rs.length / n);
    for (let i = 0; i < rs.length; i += each) { const lot = {key: k + ':' + i, rooms: rs.slice(i, i + each).map(r => r.name), todo: true, L: 0}; J.list.push(lot); lot.rooms.forEach(n2 => { J.of[n2] = lot; }); }
  }
}
if (J.on) makeLots();
function lotPart(key) { if (!J.on || J.of['#' + key]) return; const lot = {key: '#' + key, part: key, todo: true, L: 0}; J.of['#' + key] = lot; J.list.push(lot); }
const topsOf = lot => lot.part ? [parts[lot.part]] : lot.rooms.map(n => groups[n]);
const lotShown = lot => topsOf(lot).some(g => g.visible);
const joined = () => J.on && !phOn && !(walkSt && walkSt.on) && (wide(view) || view.startsWith('floor:'));
function* makeLot(lot) {
  for (const n of lot.rooms || []) {
    if (!built[n]) { try { buildRoom(rooms[n]); } catch (e) {} if (J.drawn) layLot(lot, true); yield 'build ' + n; }
    if (!baked[n]) { baked[n] = 1; groups[n].updateMatrixWorld(true); try { bakeAO(local(rooms[n]), groups[n]); } catch (e) {} if (J.drawn) layLot(lot, true); yield 'shade ' + n; }
    if (!compacted[n]) { try { compactRoom(n); } catch (e) {} if (J.drawn) layLot(lot, true); yield 'compact ' + n; }
  }
  if (!J.shadowKit) { J.shadowKit = []; if (!SAFE) yield* warmShadows(); }
  { const p = surfNeed(topsOf(lot)); if (p) { let left = true; p.then(() => { left = false; }, () => { left = false; }); for (let i = 0; left && i < 500; i++) yield 'wait'; } }      // (a phone's pictures, at most some six seconds)
  lot.joining = true; lot.rowsN = new Set(); yield* joinLot(lot); lot.joining = false;
}
function* joinLot(lot) {
  const RI = root.matrixWorld.clone().invert(), rel = new THREE.Matrix4(), bins = new Map(), glow = [], herd = [], hid = [], cut = new Set(cutWalls.map(w => w.g));
  for (const L of [...GATE_LEAVES, ...PE_LEAVES]) L.p.userData.moves = 1;
  const at = o => rel.multiplyMatrices(RI, o.matrixWorld).elements.slice();
  const take = o => {
    const u = o.userData;
    if (!u.still || u.person || u.cut || u.backdrop || u.moves || (o.visible === false && !cut.has(o))) return;
    if (o.isSprite) glow.push({o, e: at(o)});
    else if (o.isMesh && INST.has(o.geometry)) { herd.push({g: o.geometry, m: o.material, e: at(o), cast: o.castShadow}); hid.push(o); }
    else if (o.isMesh && !o.isInstancedMesh && !o.isSkinnedMesh) {
      const c = classOf(o);
      if (c) { let b = bins.get(c.key); if (!b) bins.set(c.key, b = {key: c.key, kind: c.kind, list: [], nv: 0, ni: 0}); u.pal = null;
        b.list.push({o, e: at(o), row: 0}); b.nv += o.geometry.attributes.position.count; b.ni += o.geometry.index ? o.geometry.index.count : o.geometry.attributes.position.count; }
    }
    for (const k of o.children) take(k);
  };
  for (const g of topsOf(lot)) { g.updateMatrixWorld(true); for (const o of g.children) take(o); yield 'gather ' + lot.key; }
  const out = new THREE.Group(); out.matrixAutoUpdate = false; out.visible = false;
  for (const b of bins.values()) {
    if (b.list.length < 2 && b.kind !== 'pal' && b.kind !== 'pic') continue;
    const o0 = b.list[0].o, tab = b.kind === 'pal' || b.kind === 'pic' || b.kind === 'tint'; let mat;
    if (b.kind === 'pic') { const t = sheet(b.list, o => o.material.map); if (!t) continue; t.colorSpace = THREE.SRGBColorSpace; b.sheet = t; mat = uberOf(b.key, o0.material, t); yield 'sheet ' + lot.key; }
    else if (b.kind === 'ao' || b.kind === 'sign') {
      const t = sheet(b.list, o => b.kind === 'ao' ? o.material.alphaMap : o.material.map); if (!t) continue;
      if (b.kind === 'ao') mat = new THREE.MeshBasicMaterial({color: 0x000000, alphaMap: t, transparent: true, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -2});
      else { t.colorSpace = THREE.SRGBColorSpace; mat = new THREE.MeshBasicMaterial({map: t, transparent: true, toneMapped: false}); }
      b.sheet = t; yield 'sheet ' + lot.key;
    } else if (tab) mat = uberOf(b.key, o0.material);
    else { mat = o0.material; if (mat.transparent && mat.depthWrite) { mat = mat.clone(); mat.depthWrite = false; b.mine = mat; } }       // (panes behind panes, in any order)
    const A = {pos: new Float32Array(b.nv * 3), nor: new Int8Array(b.nv * 4), uv: new Float32Array(b.nv * 2), idx: new (b.nv > 65535 ? Uint32Array : Uint16Array)(b.ni), row: tab ? new Float32Array(b.nv) : null,
      col: mat.vertexColors ? new Uint16Array(b.nv * 4) : null, bb: [Infinity, Infinity, Infinity, -Infinity, -Infinity, -Infinity]};
    let vo = 0, io = 0, k = 0;
    if (tab) { for (const it of b.list) lot.rowsN.add(it.row = palRow(it.o.material, it.o.userData.asset, b.kind === 'pic')); if (b.list.some(it => it.row < 0)) continue; }
    for (const it of b.list) { it.o.userData.pal = tab ? it.row : null; fillPiece(A, it, vo, io); vo += it.o.geometry.attributes.position.count; io += it.o.geometry.index ? it.o.geometry.index.count : it.o.geometry.attributes.position.count; hid.push(it.o); if (++k % 8 === 0) yield 'join ' + lot.key; }
    const ge = new THREE.BufferGeometry();
    ge.setAttribute('position', freeUp(new THREE.BufferAttribute(A.pos, 3))); ge.setAttribute('normal', freeUp(new THREE.BufferAttribute(A.nor, 4, true))); ge.setAttribute('uv', freeUp(new THREE.BufferAttribute(A.uv, 2)));
    if (A.row) ge.setAttribute('aM', freeUp(new THREE.BufferAttribute(A.row, 1))); if (A.col) ge.setAttribute('color', freeUp(new THREE.BufferAttribute(A.col, 4, true)));
    ge.setIndex(freeUp(new THREE.BufferAttribute(A.idx, 1)));
    ge.boundingBox = new THREE.Box3(new THREE.Vector3(A.bb[0], A.bb[1], A.bb[2]), new THREE.Vector3(A.bb[3], A.bb[4], A.bb[5])); ge.boundingSphere = ge.boundingBox.getBoundingSphere(new THREE.Sphere());
    const m = new THREE.Mesh(ge, mat); m.castShadow = b.kind !== 'ao' && b.kind !== 'sign' && o0.castShadow; m.receiveShadow = tab ? !!mat.isMeshStandardMaterial : o0.receiveShadow; m.matrixAutoUpdate = false; m.userData.noAO = true;
    m.userData.free = b.sheet || b.mine ? [b.sheet, b.mine || mat] : null;
    m.renderOrder = b.kind === 'ao' ? -1 : b.kind === 'sign' ? 0.2 : mat.transparent && !o0.renderOrder ? 0.5 : o0.renderOrder; out.add(m);
    yield 'joined ' + lot.key;
  }
  if (glow.length) { const m = haloMesh(glow); out.add(m); glow.forEach(it => hid.push(it.o)); }
  // its programs are made ready beside the page (a link waited for in a frame stopped everything for a
  // second or two on a first visit), and its pictures sent one by one
  const put = new Set(hid), left = [];
  for (const g of topsOf(lot)) g.traverse(o => { if ((o.isMesh || o.isSprite) && o.userData.still && o.visible !== false && !put.has(o)) left.push(o); });
  yield* warm([...out.children, ...left], lot.key);
  // the new copy takes the old one's place in one frame
  const old = lot.g2; lot.g2 = out; lot.herd = herd; lot.hid = hid; lot.rows = lot.rowsN; root.add(out); out.updateMatrixWorld(true); if (old) dropG2(old);
  const H_ = new Set(hid); for (const o of hid) o.matrixAutoUpdate = false;                 // (still: not worked out again every frame)
  for (const g of topsOf(lot)) g.traverse(o => { if (o.userData.still) o.layers.set(J.drawn && H_.has(o) ? JL : 0); });
  if (J.first && lotShown(lot)) J.first();
  lot.ready = true; lot.L = J.drawn ? JL : 0; out.visible = J.drawn && lotShown(lot); herdDirty = true;
}
const sent = new WeakSet(), warmed = new Set();
// the lights alone stand for the scene (compile looks through all of it for them)
const LAMPS = AIR ? [hemi, key, AIR] : [hemi, key]; let litBy = LAMPS;                // (a game has lamps of its own: allReady looks for them)
const lit = {isScene: true, traverseVisible: f => litBy.forEach(f), get environment() { return scene.environment; }, get fog() { return scene.fog; }, get background() { return null; }};
const compile = list => R.compileAsync({traverse: f => list.forEach(f), traverseVisible: () => {}}, cam, lit);
let linking = 0; const more = [];
// everything on screen made ready beside the page, before its first picture (the walk's floors, under the
// loading card): waited for in the picture itself, the graphics card's programs stopped a cold first walk for seconds
async function allReady(most) { try { await readyAll(most); } finally { litBy = LAMPS; } }
async function readyAll(most) {
  const list = [], lamps = [], end = performance.now() + most, rest = ms => new Promise(r => setTimeout(r, ms)); scene.traverseVisible(o => { if ((o.isMesh || o.isSprite) && o.material) list.push(o); else if (o.isLight) lamps.push(o); });
  litBy = lamps;
  for (const s of warm(list.concat(more.splice(0)), 'walk')) { if (performance.now() > end) return; await rest(s === 'wait' ? 12 : 0); }
  while (linking > 0 && performance.now() < end) await rest(12);
  // then drawn a few dozen at a time behind the card (it covers all), so that shapes, pictures and shadows go to
  // the graphics card in pieces; each waited for before the next
  const gl = R.getContext(), eye = cam.clone(), news = list.filter(o => o.geometry && !sentG.has(o.geometry) && o.layers.test(cam.layers)), was = R.shadowMap.needsUpdate, W = 5, each = phone ? 10 : 24;
  eye.layers.set(W); for (const l of lamps) l.layers.enable(W);
  try {
    for (let i = 0; i < news.length && performance.now() < end; i += each) {
      const some = news.slice(i, i + each), m = some.map(o => o.layers.mask); for (const o of some) { o.layers.set(W); sentG.add(o.geometry); }
      try { R.shadowMap.needsUpdate = true; R.render(scene, eye); } finally { some.forEach((o, j) => { o.layers.mask = m[j]; }); }
      const f = gl.fenceSync ? gl.fenceSync(gl.SYNC_GPU_COMMANDS_COMPLETE, 0) : null; gl.flush();
      do await rest(4); while (f && performance.now() < end && gl.clientWaitSync(f, 0, 0) === gl.TIMEOUT_EXPIRED); if (f) gl.deleteSync(f);
    }
  } finally { for (const l of lamps) l.layers.disable(W); R.shadowMap.needsUpdate = was || news.length > 0; }
}
const sentG = new WeakSet();
// (a few programs asked for at a time, at rest one lot: a hundred at once kept the graphics card from any picture)
function* warm(list, name, most) {
  let left = 0; const by = new Map(), done = () => { left--; linking--; };
  for (const o of list) { const m = o.material; if (!m || Array.isArray(m)) continue; const k = m.uuid + (o.isInstancedMesh ? 'i' : '') + (o.receiveShadow ? 's' : ''); if (!warmed.has(k)) { warmed.add(k); by.set(k, o); } }
  const all = [...by.values()];
  for (let i = 0; i < all.length; i += 3) { left++; linking++; compile(all.slice(i, i + 3)).then(done, done); yield 'programs ' + name; for (let k = 0; left >= (most || 10) && k < 400; k++) yield 'wait'; }
  for (const o of all) for (const k of ['map', 'normalMap', 'roughnessMap', 'alphaMap']) { const x = o.material[k];
    if (x && x.image && !sent.has(x.source)) { sent.add(x.source); R.initTexture(x); yield 'picture ' + name; } }
  for (let i = 0; left && i < 400; i++) yield 'wait';
}
// the shadows' own programs (three.js makes these in the frame that first needs them): a shut piece, an
// open one, one with holes in its picture -- each alone and as many at once
function* warmShadows() {
  const g = new THREE.BufferGeometry(), rt = new THREE.WebGLRenderTarget(4, 4), list = [];
  for (const o of [{side: THREE.BackSide}, {side: THREE.DoubleSide}, {side: THREE.DoubleSide, map: FLATN, alphaTest: 0.5}]) for (const many of [false, true]) {
    const m = new THREE.MeshDepthMaterial(Object.assign({depthPacking: THREE.RGBADepthPacking}, o)); list.push(many ? new THREE.InstancedMesh(g, m, 1) : new THREE.Mesh(g, m)); }
  const S = THREE.ShaderLib.background, sky = new THREE.ShaderMaterial({name: 'BackgroundMaterial', uniforms: THREE.UniformsUtils.clone(S.uniforms), vertexShader: S.vertexShader, fragmentShader: S.fragmentShader, side: THREE.FrontSide, depthTest: false, depthWrite: false, fog: false, toneMapped: false});
  sky.map = FLATN; const back = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), sky);
  let left = 1; const done = () => { left--; }; compile([back]).then(done, done); yield 'programs sky';
  for (const o of list) { left++; R.setRenderTarget(rt); const p = compile([o]); R.setRenderTarget(null); p.then(done, done); yield 'programs shadows'; }
  for (let i = 0; left && i < 400; i++) yield 'wait';
  J.shadowKit = [...list, back]; rt.dispose();       // (kept: a program is thrown away with its last material)
}
function dropG2(g) { root.remove(g); g.traverse(m => { if (m.geometry) m.geometry.dispose(); for (const x of (m.userData.free || [])) if (x) x.dispose(); }); }
function layLot(lot, fresh) {
  // drawn joined: the pieces go to the finger's layer (what is still being built shows once it is joined)
  const L = J.drawn ? JL : 0; if (lot.L === L && !fresh) return; lot.L = L;
  if (lot.ready && !fresh) { for (const o of lot.hid) o.layers.set(L); return; }
  const h = lot.ready ? new Set(lot.hid) : null;
  for (const g of topsOf(lot)) g.traverse(o => { if (o.userData.still) o.layers.set(h && !h.has(o) ? 0 : L); });
}
function drawSet() {
  if (!J.on) return;
  const b = joined(); J.drawn = b; herdG.visible = b; herdDirty = true;
  for (const lot of J.list) { if (lot.g2) lot.g2.visible = b && lotShown(lot); layLot(lot); }
  if (!b) for (const n of Object.keys(crowd)) for (const o of crowd[n].figs || []) { o.layers.set(0); o.children.forEach(c => c.layers.set(0)); }
}
function joinAgain(name) { const lot = J.of[name]; if (!lot || !(lot.ready || lot.joining)) return; lot.gen = null; lot.joining = false; lot.todo = true; poke(200); }
// ---- the worker: a step at a time, what is on screen first
// last of all, the programs one place alone and the walk will draw with
let later2 = {key: 'alone', gen: (function* () { for (const r of D.rooms) { const list = []; groups[r.name].traverse(o => { if ((o.isMesh || o.isSprite) && o.material) list.push(o); }); yield* warm(list, r.name, 1); } later2 = null; })()};
let jT = 0;
function poke(ms) { if (J.on && !jT) jT = setTimeout(work, ms || 0); }
function work() {
  jT = 0; const t0 = performance.now();
  if ((walkSt && walkSt.on) || phOn || document.hidden) { poke(1500); return; }        // (the walk builds its own floors)
  let lot = J.drawn ? J.list.find(c => c.todo && c.part && lotShown(c)) || J.list.find(c => c.todo && lotShown(c)) : null; const need = !!lot;
  if (!lot && phone) return;           // (24 Dec: nothing is built ahead on a phone: it filled its memory with rooms nobody looked at)
  if (!lot) { lot = J.list.find(c => c.todo) || later2; if (!lot) return; if (t0 - J.touch < 1200) { poke(700); return; } }
  if (!lot.gen) lot.gen = makeLot(lot);
  const most = need ? 11 : 5; let wait = 0;
  do {
    const a = performance.now(), g = lot.gen; let s; try { s = g.next(); } catch (e) { console.warn('join', lot.key, e); lot.todo = false; lot.gen = null; break; }
    const d = performance.now() - a; if (d > 25) { J.slow.push([Math.round(d), s.value || 'end ' + lot.key]); if (J.slow.length > 80) J.slow.shift(); }
    if (s.value === 'wait') { wait = 12; break; }
    if (lot.gen !== g) break;          // (a plant came in meanwhile: joined again)
    if (s.done) { lot.todo = false; lot.gen = null; if (need) { cutaway(); if (mode !== 'live') paint(); R.shadowMap.needsUpdate = true; invalidate(400); } break; }
  } while (performance.now() - t0 < most);
  poke(wait || (need ? 0 : phone ? 60 : 30));
}
// ---- 24 Dec (Shamroze: "3D mobile par chal hi nahi rahi ... games mein purani cheezein phir load nahi hoti, jitni aane
// wali hoti hai"): what a phone keeps is what is on screen. When the view changes, the joined copies, the places, their
// people and the pictures only they used are let go, before the next are made; the programs stay, so coming back is
// quick. Before: 390 MB on a phone and rising, a few seconds after the first picture.
const MAPS = ['map', 'normalMap', 'roughnessMap', 'alphaMap', 'aoMap', 'emissiveMap', 'metalnessMap', 'bumpMap', 'lightMap'];
const eachTex = (m, f) => { for (const k of MAPS) if (m[k] && m[k].isTexture) f(m[k]); };
const matsOf = o => !o.material ? [] : Array.isArray(o.material) ? o.material : [o.material];
let holdGo = false;                  // (a layer that shows several floors in turn holds them: twinScene.hold)
function letGo() {
  if (!phone || !J.on || holdGo) return; const on = J.drawn, gone = new Set();
  for (const lot of J.list) { if (on && lotShown(lot)) continue;
    if (lot.hid) for (const o of lot.hid) o.userData.pal = null;
    if (lot.g2) dropG2(lot.g2); lot.g2 = lot.herd = lot.hid = lot.rows = lot.rowsN = lot.gen = null; lot.ready = lot.joining = false; lot.todo = true; }
  for (const n of Object.keys(built)) { const g = groups[n]; if (g.visible) continue;
    g.traverse(o => { if (o === g) return; gone.add(o); if (o.userData.folk) folkDrop(o.userData.folk); }); g.clear();
    delete built[n]; delete baked[n]; delete compacted[n]; delete crowd[n]; delete litOf[n]; delete deskM[n]; if (gone.has(ovl[n])) delete ovl[n]; }
  { const used = new Set(); for (const lot of J.list) for (const s of [lot.rows, lot.rowsN]) if (s) for (const r of s) used.add(r);
    for (const [k, r] of PAL.of) if (!used.has(r)) { PAL.of.delete(k); PAL.pic.delete(r); PAL.free.push(r); } }
  if (gone.size) {
    const stay = a => { const keep = a.filter(x => !gone.has(x) && !gone.has(x.g) && !gone.has(x.t) && !gone.has(x.p)); if (keep.length !== a.length) { a.length = 0; a.push(...keep); } };
    [picks, glows, cutWalls, GROVE, PLANTS, backdropList, GATE_LEAVES, PE_LEAVES].forEach(stay); plantsDressed = PLANTS.filter(m => m.userData.real).length; groveKey = '';
  }
  const G = new Set(), X = new Set(), M_ = new Set(); scene.traverse(o => { if (o.geometry) G.add(o.geometry); for (const m of matsOf(o)) if (!M_.has(m)) { M_.add(m); eachTex(m, t => X.add(t)); } });
  const free = t => { if (!X.has(t)) { t.dispose(); sent.delete(t.source); } };
  for (const o of gone) { if (o.isInstancedMesh) o.dispose(); if (o.geometry && !G.has(o.geometry)) o.geometry.dispose(); for (const m of matsOf(o)) if (!M_.has(m)) eachTex(m, free); }
  for (const [k, m] of J.uber) if (!M_.has(m)) { eachTex(m, free); J.uber.delete(k); }
  // the surfaces' photographs that nothing here is made of
  for (const m of Object.values(RS)) if (m && m.userData && m.userData.tx && m.map && !M_.has(m)) { m.map = m.normalMap = null; m.color.setHex(m.userData.flat); m.userData.real = false; m.needsUpdate = true; }
  for (const f of Object.keys(RT.got)) { const t = RT.got[f]; if (X.has(t)) continue; t.dispose(); sent.delete(t.source); if (t.image && t.image.close) t.image.close(); delete RT.got[f]; }
  herdDirty = true;
}
// ---- plants and people: many of a shape in one draw, a light copy of it beyond NEAR metres
const herdG = new THREE.Group(), HERD = new Map(), NEAR = phone ? 9 : 14; let herdDirty = true; const herdAt = new THREE.Vector3(1e9, 0, 0), _hm = new THREE.Matrix4(), _hf = new THREE.Matrix4();
herdG.visible = false; herdG.matrixAutoUpdate = false; root.add(herdG);
function herdSync() {
  if (!herdDirty && cam.position.distanceToSquared(herdAt) < 1) return;
  herdDirty = false; herdAt.copy(cam.position);
  for (const p of HERD.values()) p.n = p.f = 0;
  const X = MX * cam.position.x, Y = cam.position.y, Z = cam.position.z, near = NEAR * NEAR;
  const put = (geo, mat, far, e, cast, ro) => {
    let p = HERD.get(geo); if (!p) HERD.set(geo, p = {geo, mat, a: [], b: [], n: 0, f: 0, cast, ro}); p.mat = mat; p.far = far;
    const dx = e[12] - X, dy = e[13] - Y, dz = e[14] - Z; if (far && dx * dx + dy * dy + dz * dz > near) p.b[p.f++] = e; else p.a[p.n++] = e;
  };
  for (const lot of J.list) if (lot.herd && lot.herd.length && lotShown(lot)) for (const h of lot.herd) put(h.g, h.m, FAR.get(INST.get(h.g)), h.e, h.cast, 0);
  for (const n of Object.keys(crowd)) {
    const g = groups[n], c = crowd[n]; if (!g || !g.visible || !built[n]) continue; const lot = J.of[n], wait = lot && !lot.ready;
    g.updateMatrix();
    for (const o of c.figs || []) {
      o.layers.set(JL); const foot = o.children[0]; if (foot) foot.layers.set(JL);
      if (wait || o.visible === false) continue;            // (a place still being built: its people come with it)
      o.updateMatrix(); _hm.multiplyMatrices(g.matrix, o.matrix); put(o.geometry, o.material, FAR.get(farOf.get(o.geometry)), _hm.elements.slice(), true, 0);
      if (foot) { foot.updateMatrix(); put(foot.geometry, foot.material, null, _hf.multiplyMatrices(_hm, foot.matrix).elements.slice(), false, -1); }
    }
  }
  const draw = (p, k, geo, list, n) => {
    let m = p[k];
    if (n && (!m || m.instanceMatrix.count < n)) { if (m) { herdG.remove(m); m.dispose(); } m = p[k] = new THREE.InstancedMesh(geo, p.mat, Math.ceil(n * 1.4 / 8) * 8); m.frustumCulled = false; m.matrixAutoUpdate = false; m.castShadow = p.cast; m.receiveShadow = p.cast; m.renderOrder = p.ro; m.userData.noAO = true; herdG.add(m); m.updateMatrixWorld(true);
      const w = m; w.userData.wait = true; compile([w]).then(() => { w.userData.wait = false; w.visible = w.count > 0; R.shadowMap.needsUpdate = true; invalidate(300); }, () => {}); }
    if (!m) return; m.count = n; m.visible = n > 0 && !m.userData.wait; if (!n) return; m.geometry = geo; m.material = p.mat;
    for (let i = 0; i < n; i++) m.instanceMatrix.array.set(list[i], i * 16); m.instanceMatrix.needsUpdate = true;
  };
  for (const p of HERD.values()) { draw(p, 'mn', p.geo, p.a, p.n); draw(p, 'mf', p.far || p.geo, p.b, p.f); }
}
async function readShapes(url) {
    const res = await fetch(url), out = []; if (!res.ok) throw new Error(url);
    const buf = await res.arrayBuffer(), n = new DataView(buf).getUint32(0, true), head = JSON.parse(new TextDecoder().decode(new Uint8Array(buf, 4, n))); let off = 4 + n;
    const take = (T_, len, size) => { const a = new T_(buf, off, len); off += (len * size + 3) & ~3; return a; };
    for (const it of head) {
      const P = take(Int16Array, it.v * 3, 2), N = take(Int8Array, it.v * 3, 1), U = it.uv === 'u2' ? take(Uint16Array, it.v * 2, 2) : take(Float32Array, it.v * 2, 4), C = it.col ? take(Uint8Array, it.v * 3, 1) : null, I_ = take(Uint16Array, it.i, 2);
      const pos = new Float32Array(it.v * 3); for (let j = 0; j < pos.length; j++) { const a = j % 3; pos[j] = it.min[a] + (P[j] + 32768) / 65535 * (it.max[a] - it.min[a]); }
      const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(pos, 3)); g.setAttribute('normal', new THREE.BufferAttribute(N, 3, true)); g.setAttribute('uv', new THREE.BufferAttribute(U, 2, it.uv === 'u2'));
      if (C) g.setAttribute('color', new THREE.BufferAttribute(C, 3, true)); g.setIndex(new THREE.BufferAttribute(I_, 1)); out.push({name: it.name, g});
    }
    return out;
}
async function loadFar() {
  try {
    for (const {name, g} of await readShapes(new URL('app/static/far/' + (phone ? 'far.bin' : 'far_hd.bin'), document.baseURI).href)) FAR.set(name, g);
    herdDirty = true; invalidate(300);
  } catch (e) {}
}
// the graphics card forgot everything (a phone's page long in the background): the copies are made again
cv.addEventListener('webglcontextrestored', () => { PAL.t.needsUpdate = true;
  if (phone) { for (const m of Object.values(RS)) if (m && m.userData && m.userData.tx) { m.map = m.normalMap = null; m.userData.real = false; m.color.setHex(m.userData.flat); m.needsUpdate = true; } RT.got = {}; J.uber.clear(); setTimeout(() => { rebuildBuilt(); surfSoon(); }, 0); }
  for (const lot of J.list) { if (lot.g2) { dropG2(lot.g2); lot.g2 = null; } lot.ready = false; lot.gen = null; lot.todo = true; } drawSet(); poke(50); });

// =================================================== 3 Dec: intelligence
// Shamroze's brief: a manager enters the building, picks a floor and at once
// sees the people, the seats installed and needed, the under-used rooms, the
// ACs and what they cost, when the space is used, where seating and energy
// can be saved and what to do next. All from D.intel (floor_intel.py) and
// D.replay; each figure labelled live / history / estimate / sheet /
// simulation, and "Data unavailable" where there is none. A room the cameras
// did not read is "not watched", never empty. Rooms and floors, never a person.
const I = D.intel || null, RP = D.replay || null;
// 3 Dec (Phase 3, the operational control centre): each place's open issues
// (the AI Facility Manager's), its AC's attention score (the Assets tab's)
// and, on the office laptop, its maintenance history from the facilities
// WhatsApp groups (rooms_dashboard.twin_ops)
const OPS = D.ops || null;
const MODES = [['live', 'Live view'], ['floor', 'Floor intelligence'], ['seats', 'Seating occupancy'],
  ['space', 'Space optimization'], ['whatif', 'What-if simulator'], ['replay', 'Building replay'],
  ['energy', 'Energy waste map'], ['ops', 'Issues & assets'], ['health', 'Building health'], ['brief', 'Briefing']];
const SEVC = {critical: 0xdc2626, high: 0xf97316, medium: 0xf2b631, low: 0x60a5fa};
const SEVR = {critical: 0, high: 1, medium: 2, low: 3};
const SEVBG = {critical: '#991b1b', high: '#9a3412', medium: '#854d0e', low: '#1e40af'};
function worst(name) {
  const o = OPS && OPS[name];
  if (!o || !o.issues || !o.issues.length) return null;
  return o.issues.reduce((a, b) => SEVR[b.sev] < SEVR[a.sev] ? b : a).sev;
}
function sevTag(s) { return '<span class="tg" style="background:' + (SEVBG[s] || '#334155') + ';color:#fff;border-color:transparent">' + esc(s) + '</span>'; }
let mode = 'live', selRoom = null, rpStep = null, rpTimer = null, wi = {add: 0, occ: 0, k: 0, from: '', to: '', close: '', cpct: 0, conv: ''};
const NA = '<span class="na">Data unavailable</span>';
const num = (v, d) => v == null ? NA : (d ? (+v).toFixed(d) : Math.round(v).toLocaleString('en'));
const pc = v => v == null ? NA : Math.round(v) + '%';
const rup = v => v == null ? NA : 'Rs ' + Math.round(v).toLocaleString('en');
const hh = h => h == null ? NA : ((h % 12) || 12) + (h < 12 ? ' am' : ' pm');
const tg = t => '<span class="tg tg-' + t + '">' + t + '</span>';
const kv = (k, v, t) => '<div class="kv"><span>' + k + '</span><b>' + v + '</b>' + (t ? tg(t) : '') + '</div>';
const card = (title, body) => '<div class="card"><div class="ct">' + title + '</div>' + body + '</div>';
function modeBar() {
  return '<div class="modes">' + MODES.map(([k, t]) => '<button data-m="' + k + '" class="' + (mode === k ? 'on' : '') + '">' + t + '</button>').join('') + '</div>';
}
function wireModes() {
  side.querySelectorAll('.modes button').forEach(b => b.onclick = () => setMode(b.dataset.m));
}
function setMode(m) {
  mode = m; selRoom = null;
  if (rpTimer) { clearInterval(rpTimer); rpTimer = null; }
  if (m === 'replay' && RP && rpStep == null) rpStep = Math.max(0, RP.steps.indexOf(nowStep()));
  panel(); paint();
}
function nowStep() { const h = Math.floor(D.now_h || 12), q = Math.floor(((D.now_h || 12) % 1) * 4) * 15;
  return String(h).padStart(2, '0') + ':' + String(q).padStart(2, '0'); }
function curLevel() { return wide(view) ? null : levelOf(view); }
function floorOf(level) { return I && level != null ? I.floors[String(level)] : null; }
function stale() {
  return I && I.stale_min != null ? '<div class="warn">The cameras’ last pass was ' + Math.round(I.stale_min) +
    ' min ago: nothing is shown as live until the loop reports again.</div>' : '';
}
function foot() {
  if (!I) return '';
  const p = I.period ? I.days + ' working days, ' + I.period[0] + ' to ' + I.period[1] : 'no days watched yet';
  const lp = I.last_pass_min != null ? ' (' + Math.round(I.last_pass_min) + ' min ago)' : '';
  return '<div class="mut" style="margin-top:10px"><b>live</b> the cameras’ last pass' + lp + ' &middot; <b>history</b> ' + esc(p) +
    ', office hours &middot; <b>estimate</b> the AC ledger (rated kW &times; duty where no camera reads a unit; not a meter reading) &middot; <b>sheet</b> HR’s seating sheet. Updated ' + esc(I.as_of || '') + '.</div>';
}
function spark(vals, lab) {
  if (!vals || !vals.some(v => v != null)) return '';
  const top = Math.max(...vals.filter(v => v != null), 0.01), w = 100 / vals.length;
  const bars = vals.map((v, i) => v == null ? '<rect x="' + (i * w + 0.5) + '" y="27" width="' + (w - 1) + '" height="3" fill="#3a4554"/>' :
    '<rect x="' + (i * w + 0.5) + '" y="' + (30 - 28 * v / top).toFixed(1) + '" width="' + (w - 1) + '" height="' + (28 * v / top).toFixed(1) + '" fill="#60a5fa" rx="0.6"/>').join('');
  const h0 = I ? I.work[0] : 10;
  return '<div class="mut" style="margin-top:6px">' + (lab || 'Average people, hour by hour') + ' ' + tg('history') + '</div><svg viewBox="0 0 100 31" preserveAspectRatio="none" class="spk" role="img" aria-label="' + esc(lab || 'hourly') + '">' + bars +
    '</svg><div class="mut spkx"><span>' + hh(h0) + '</span><span>' + hh(h0 + vals.length - 1) + '</span></div>';
}
function floorCard(f) {
  if (!f) return card('Floor', NA);
  return card(esc(f.name) + ' &middot; overview',
    kv('Rooms', num(f.rooms)) + kv('Watched now', num(f.watched_now) + ' of ' + f.rooms, 'live') +
    kv('Seats on HR’s sheet, this floor', f.sheet_seats == null ? NA : num(f.sheet_seats) + (f.seats_no_camera ? ' <small>(' + f.seats_no_camera + ' in rooms no camera sees)</small>' : ''), 'sheet') +
    kv('Seats in rooms the cameras watch', num(f.seats), 'sheet') + kv('Seats needed (busiest 4 days in 5 +15%)', num(f.seats_needed), 'history') +
    kv('Seats occupied now', num(f.occupied_seats), 'live') + kv('Seats empty now', num(f.empty_seats), 'live') +
    (f.unwatched_seats ? kv('Seats not watched now (not empty)', num(f.unwatched_seats), 'live') : '') +
    kv('People now', num(f.people), 'live') + kv('Peak recorded, usual day', num(f.peak), 'history') + kv('Most recorded', num(f.top), 'history') +
    kv('Average people', num(f.avg, 1), 'history') + kv('Desk occupancy, average', pc(f.occupancy_pct), 'history') +
    kv('Desk occupancy, busiest', pc(f.peak_pct), 'history') +
    kv('AC units', num(f.ac_units) + ' <small>(' + f.ac_read + ' read by camera)</small>') + kv('AC seen running now', num(f.ac_on_seen), 'live') +
    kv('AC hours today', num(f.ac_h_today, 1), 'estimate') + kv('AC energy today', f.kwh_today == null ? NA : num(f.kwh_today, 1) + ' kWh', 'estimate') +
    kv('AC cost today', rup(f.rs_today), 'estimate') + kv('AC cost, average day', rup(f.rs_day), 'estimate') +
    kv('AC cost, a month at this pace', rup(f.month_rs), 'estimate') +
    kv('Rooms with AC running empty now', f.waste_now && f.waste_now.length ? esc(f.waste_now.join(', ')) : 'none seen', 'live') +
    kv('Busiest hour', hh(f.busiest_h), 'history') + kv('Quietest hour', hh(f.quietest_h), 'history') + spark(f.hourly));
}
function roomCard(name) {
  const r = I && I.rooms[name];
  if (!r) return card(esc(name), NA);
  const h = r.hist, e = r.energy || {}, t = e.today, w = e.week;
  const est = x => x && x.basis === 'read' ? 'live' : 'estimate';
  const pctNow = r.seats && r.occupied_seats != null ? 100 * r.occupied_seats / r.seats : null;
  let s = kv('Floor', esc(r.floor)) + kv('Status now', r.status === 'not watched' ? '<span class="na">not watched</span>' : esc(r.status), 'live') +
    kv('People now', num(r.people), 'live') + kv('Seats installed', r.seats == null ? NA : r.seats + (r.shared ? ' <small>(shared space)</small>' : ''), 'sheet') +
    kv('Occupancy now', pc(pctNow), 'live') + kv('Empty seats now', r.seats != null && r.occupied_seats != null ? num(r.seats - r.occupied_seats) : NA, 'live');
  const o = OPS && OPS[name];
  if (o && o.empties) s += kv('Empties for the day', esc(o.empties), 'history');
  s += h ? kv('Peak recorded, usual day', num(h.peak), 'history') + kv('Most recorded', num(h.top), 'history') +
    kv('Average people', num(h.avg, 1), 'history') + kv('In use (share of the day)', pc(100 * h.busy), 'history') +
    kv('Busiest / quietest hour', hh(h.busiest_h) + ' / ' + hh(h.quietest_h), 'history') +
    kv('Seats needed vs installed', r.need == null ? NA : r.need + ' needed of ' + r.seats, 'history') + spark(h.hourly) +
    '<div class="mut">' + esc(h.days + ' working days, ' + h.period[0] + ' to ' + h.period[1]) + '</div>' : kv('History', NA);
  let a = '';
  if (r.ac_units) {
    a = kv('AC units', r.ac_units + ' <small>(' + r.ac_read + ' read by camera)</small>') +
      kv('Running now', r.ac_read ? (r.ac_on_seen ? r.ac_on_seen + ' seen on' : 'seen off') : '<span class="na">not read by a camera</span>', 'live') +
      (r.waste_now ? '<div class="warn">AC running with nobody in, now</div>' : '') +
      (o && o.ac_hours ? kv('Its hours', esc(o.ac_hours), 'history') : '') +
      kv('Hours today', t ? num(t.hours != null ? t.hours : t.on_h, 1) + (t.assumed_on_h ? ' <small>(read units ' + num(t.on_h, 1) + ' h; unread units assumed ' + num(t.assumed_on_h, 1) + ' h)</small>' : '') : NA, est(t)) +
      kv('Energy today', t ? num(t.kwh, 1) + ' kWh' : NA, est(t)) +
      kv('Cost today', t ? rup(t.rs) : NA, est(t)) + kv('Peak hours (18:30–22:30) today', t ? rup(t.peak_rs) : NA, est(t)) +
      kv('Running with nobody in today', t ? rup(t.seen_waste_rs) : NA, 'live') +
      kv('Average day (' + (w ? w.days : 0) + ' days)', w ? num(w.hours, 1) + ' h &middot; ' + num(w.kwh, 1) + ' kWh &middot; ' + rup(w.rs) : NA, est(w)) +
      kv('A month at this pace', w ? rup(w.month_rs) + ' &middot; ' + num(w.hours * 30, 0) + ' h' : NA, 'estimate');
  } else a = '<div class="mut">No AC unit on record for this room.</div>';
  let d = '';
  if (r.desks) { const c = k => r.desks.filter(x => x[2] === k).length;
    d = card('Desks the cameras find', kv('Occupied', c('occupied'), 'live') + kv('Empty', c('empty'), 'live') + kv('Not watched', c('unwatched'), 'live')); }
  // maintenance-ready: the room's assets with their IDs; the maintenance
  // fields wait for Odoo -- never filled in here (maintenance.py)
  const spec = D.rooms.find(x => x.name === name);
  const hasHist = OPS && OPS[name] && OPS[name].history && OPS[name].history.length;
  const mt = spec && spec.assets && spec.assets.length ? card('Maintenance',
    spec.assets.map(x => '<div class="kv"><span>' + esc(x.name) + (x.count > 1 ? ' &times;' + x.count : '') +
      '<br><small>' + esc(x.id) + '</small></span><b><span class="na">not connected</span></b></div>').join('') +
    '<div class="mut">Each asset’s status, repairs and downtime come from Odoo once it is connected; nothing is made up.' +
    (hasHist ? ' The room’s history as the facilities WhatsApp groups reported it is under Operations.' : '') + '</div>') : '';
  return card(esc(name.replace('140-H ', '')), s) + card('AC intelligence', a) + opsCard(name) + d + mt +
    '<button class="btn" id="goroom">Fly to this room</button>';
}
// the Operations card of a room: its open issues, its AC's attention and,
// on the laptop, its maintenance history -- each said where it comes from
function opsCard(name) {
  const o = OPS && OPS[name];
  if (!OPS) return '';
  let s = '';
  if (o && o.issues && o.issues.length) s += o.issues.map(i => '<div class="rec"><div>' + sevTag(i.sev) + ' ' + esc(i.title) +
    '</div><div class="mut">' + esc(i.why) + '</div><div><b>Do:</b> ' + esc(i.action) + ' <small>(' + esc(i.owner) +
    (i.status !== 'open' ? ', ' + esc(i.status) : '') + ')</small></div></div>').join('');
  else s += '<div class="mut">No open issue from the AI Facility Manager.</div>';
  const a = o && o.asset;
  if (a) s += a.score != null ? kv('AC attention', a.score + ' of 100 <small>(' + esc(a.band) + ')</small>', 'history') +
      a.factors.filter(f => f[1]).map(f => '<div class="mut">' + esc(f[0]) + ': ' + esc(f[2]) + ' (+' + f[1] + ')</div>').join('') :
    kv('AC attention', '<span class="na">not scored</span>') + '<div class="mut">' + esc(a.no_score || '') + '</div>';
  if (o && o.history && o.history.length) s += '<div class="mut" style="margin-top:6px"><b>Maintenance history</b> — the facilities WhatsApp groups, as reported</div>' +
    o.history.map(h => '<div class="kv"><span>' + esc(h.day) + ' &middot; ' + esc(h.kind) + (h.cid ? ' ' + esc(h.cid) : '') +
      (h.category ? ' &middot; ' + esc(h.category) : '') + '<br><small>' + esc(h.text) + '</small></span></div>').join('');
  return card('Operations', s);
}
function opsPanel(level) {
  if (!OPS) return card('Issues & assets', NA);
  const rs = roomsOf(level).map(r => [r.name, OPS[r.name]]).filter(([n, o]) => o && (worst(n) ||
    (o.asset && (o.asset.band === 'high' || o.asset.band === 'medium')) || (o.history && o.history.length)));
  rs.sort((a, b) => ((SEVR[worst(a[0])] ?? 9) - (SEVR[worst(b[0])] ?? 9)) || ((b[1].asset && b[1].asset.score || 0) - (a[1].asset && a[1].asset.score || 0)));
  const cnt = {}; rs.forEach(([n]) => { const w = worst(n); if (w) cnt[w] = (cnt[w] || 0) + 1; });
  const rows = rs.map(([n, o]) => '<tr data-r="' + esc(n) + '"><td>' + esc(n.replace('140-H ', '')) + '</td><td>' + (worst(n) ? sevTag(worst(n)) : '–') +
    '</td><td>' + (o.issues ? o.issues.length : 0) + '</td><td>' + (o.asset && o.asset.score != null ? o.asset.score : '–') + '</td><td>' + (o.history ? o.history.length : 0) + '</td></tr>').join('');
  return card('Issues & assets' + (level == null ? '' : ' &middot; ' + esc((floorOf(level) || {}).name || '')),
    kv('Rooms with an open issue', rs.filter(([n]) => worst(n)).length, 'live') +
    Object.keys(SEVR).filter(k => cnt[k]).map(k => kv(sevTag(k), cnt[k])).join('') +
    (rows ? '<table class="tb"><tr><th>Room</th><th>Worst</th><th>Issues</th><th>AC</th><th>Jobs</th></tr>' + rows + '</table>' :
      '<div class="mut">Nothing open here.</div>') +
    '<div class="mut">Issues are the AI Facility Manager’s (its tab has each one’s evidence and history). AC is the Assets tab’s attention score of measured use, not a failure prediction. Jobs: the facilities WhatsApp groups’ complaints and jobs for the room (office laptop only). Click a room for its card.</div>');
}
function wireRoom() { const b = document.getElementById('goroom'); if (b) b.onclick = () => show(selRoom); }
function roomsOf(level) { return D.rooms.filter(r => level == null || (r.level || 0) === level); }
function seatsPanel(level) {
  const rs_ = roomsOf(level).map(r => [r.name, I.rooms[r.name]]).filter(([, x]) => x && x.seats);
  let occ = 0, seats = 0, unw = 0;
  const rows = rs_.map(([n, x]) => { seats += x.seats; if (x.status === 'not watched') unw += x.seats; else occ += x.occupied_seats || 0;
    const c = x.status === 'not watched' ? '#f2b631' : x.occupied_seats ? '#22c55e' : '#9aa4b1';
    return '<tr data-r="' + esc(n) + '"><td><i class="dot" style="background:' + c + '"></i>' + esc(n.replace('140-H ', '')) + '</td><td>' +
      (x.status === 'not watched' ? 'not watched' : (x.occupied_seats || 0) + ' / ' + x.seats) + '</td><td>' + (x.status === 'not watched' ? '' : pc(100 * (x.occupied_seats || 0) / x.seats)) + '</td></tr>'; }).join('');
  const f = floorOf(level);
  return card('Seating occupancy' + (f ? ' &middot; ' + esc(f.name) : ' &middot; whole campus'),
    kv('Seats', num(seats), 'sheet') + kv('Occupied now', num(occ), 'live') + kv('Empty now', num(seats - occ - unw), 'live') +
    kv('Not watched now', num(unw), 'live') + kv('Use now', seats - unw ? pc(100 * occ / (seats - unw)) : NA, 'live') +
    (f ? kv('Peak seating demand (4 days in 5)', num(f.desk_peak), 'history') + kv('Floor desk use, busiest', pc(f.peak_pct), 'history') : '') +
    '<table class="tb"><tr><th>Room</th><th>Occupied</th><th>Use</th></tr>' + rows + '</table>' +
    '<div class="lg"><i style="background:#22c55e"></i>occupied <i style="background:#9aa4b1"></i>empty <i style="background:#f2b631"></i>not watched</div>' +
    '<div class="mut">' + (I.desks_mapped ? I.desks_mapped + ' rooms show each desk the cameras find (discs on the desks).' :
      'Desk positions are mapped only on the office laptop (the cameras’ desk finding); here each room is shaded by its seats in use.') +
    ' Seats come from HR’s sheet; a room not watched is never counted empty.</div>');
}
function spacePanel(level) {
  const f = floorOf(level), recs = (I.recs || []).filter(r => !f || r.floor === f.name);
  const body = recs.length ? recs.map(r => '<div class="rec"><div><b class="k k-' + r.kind.replace(/ /g, '-') + '">' + esc(r.kind) + '</b> ' +
    esc(r.room ? r.room.replace('140-H ', '') + ' (' + r.floor + ')' : r.floor) + ' ' + tg('history') + '</div>' +
    '<div><b>Now:</b> ' + esc(r.situation) + '</div><div><b>Evidence:</b> ' + esc(r.evidence) + '</div>' +
    '<div><b>Demand:</b> ' + (r.demand == null ? NA : r.demand + ' seats') + '</div><div><b>Suggested:</b> ' + esc(r.action) + '</div>' +
    '<div><b>Benefit:</b> ' + esc(r.benefit) + '</div><div><b>Confidence:</b> ' + esc(r.confidence) + '</div></div>').join('') :
    '<div class="mut">Nothing to suggest' + (f ? ' on this floor' : '') + ' from the days watched.</div>';
  const how = card('How the seats are counted',
    kv('Installed', 'HR’s seating sheet, rooms the cameras watch', 'sheet') +
    kv('Occupied now', 'people the cameras count now, up to the seats', 'live') +
    kv('Needed', 'the busiest moment (held 10 min) reached on 4 working days in 5, +15%', 'history') +
    '<div class="mut">A suggestion needs ' + (I.least_days || 5) + '+ working days watched. Where the cameras find under 60% of a room’s desks its confidence is low, and no move between floors is suggested from it.</div>');
  return card('Space optimization' + (f ? ' &middot; ' + esc(f.name) : ''), body +
    '<div class="mut">Suggestions only: nothing is changed. Whether a layout is possible (sizes, routes, fire exits, furniture) is not verified. Use the What-if simulator to try a move.</div>') + how;
}
function simulate() {
  const fl = Object.values(I.floors).filter(f => f.seats);
  const total = fl.reduce((s, f) => s + (f.seats_needed || 0), 0);
  const peak = fl.reduce((s, f) => s + (f.desk_peak || 0), 0), share = I.headcount ? Math.min(1, peak / I.headcount) : 1;
  return fl.map(f => {
    let seats = f.seats, need = f.seats_needed;
    if (need == null) return {f, seats, need: null};
    need = need * (1 + (+wi.occ || 0) / 100) + (total ? (+wi.add || 0) * share * (f.seats_needed / total) : 0);
    if (wi.from === f.name) seats -= +wi.k || 0;
    if (wi.to === f.name) seats += +wi.k || 0;
    let saved = null;
    if (wi.close === f.name && wi.cpct) { seats -= Math.round(f.seats * wi.cpct / 100); saved = f.rs_day != null ? f.rs_day * wi.cpct / 100 : null; }
    if (wi.conv) { const r = I.rooms[wi.conv]; if (r && r.floor === f.name && r.seats) seats -= r.seats; }
    return {f, seats, need: Math.ceil(need), saved};
  });
}
function simTable() {
  const rows = simulate().map(({f, seats, need, saved}) => '<tr><td>' + esc(f.name) + '</td><td>' + f.seats + ' &rarr; <b>' + seats + '</b></td><td>' +
    (f.seats_needed == null ? NA : f.seats_needed + ' &rarr; <b>' + need + '</b>') + '</td><td>' +
    (need == null ? '' : (seats - need >= 0 ? '<span style="color:#34d399">' + (seats - need) + ' spare</span>' : '<span style="color:#f87171">' + (need - seats) + ' short</span>')) +
    '</td><td>' + (need == null || !seats ? '' : pc(100 * need / seats)) + '</td></tr>' +
    (saved != null ? '<tr><td colspan="5" class="mut">AC on the closed part: about ' + rup(saved) + ' a day less (estimate, from its average day)</td></tr>' : '')).join('');
  return '<table class="tb"><tr><th>Floor</th><th>Seats</th><th>Needed</th><th>Spare</th><th>Use</th></tr>' + rows + '</table>';
}
function whatifPanel() {
  const fl = Object.values(I.floors).filter(f => f.seats);
  const opt = (sel) => '<option value=""></option>' + fl.map(f => '<option' + (sel === f.name ? ' selected' : '') + '>' + esc(f.name) + '</option>').join('');
  const rooms_ = Object.entries(I.rooms).filter(([, r]) => r.seats).map(([n]) => n);
  return card('What-if simulator', '<div class="sim">SIMULATION &mdash; not an observation</div>' +
    '<label>New employees join <input type="number" id="w_add" min="0" max="500" value="' + wi.add + '"></label>' +
    '<label>Occupancy rises by % <input type="number" id="w_occ" min="-90" max="200" value="' + wi.occ + '"></label>' +
    '<label>Move <input type="number" id="w_k" min="0" max="500" value="' + wi.k + '"> seats from <select id="w_from">' + opt(wi.from) + '</select> to <select id="w_to">' + opt(wi.to) + '</select></label>' +
    '<label>Close <input type="number" id="w_cpct" min="0" max="100" value="' + wi.cpct + '">% of <select id="w_close">' + opt(wi.close) + '</select></label>' +
    '<label>Turn into a meeting room (its desks go) <select id="w_conv"><option value=""></option>' + rooms_.map(n => '<option' + (wi.conv === n ? ' selected' : '') + '>' + esc(n) + '</option>').join('') + '</select></label>' +
    '<div id="wires">' + simTable() + '</div>' +
    '<div class="mut">Needed = the busiest moment 4 days in 5 +15%, scaled by the change. New people are spread like today’s demand' +
    (I.headcount ? ', each one at the busiest moment as today’s ' + Math.round(100 * Math.min(1, fl.reduce((s, f) => s + (f.desk_peak || 0), 0) / I.headcount)) + '%' : ' (headcount not known: each counted at the busiest moment)') +
    '. Energy is shown only for closing part of a floor. Layout feasibility is not checked.</div>');
}
function wireWhatif() {
  // only the result is redrawn: the form keeps its focus while typing
  const redo = () => { const t = document.getElementById('wires'); if (t) t.innerHTML = simTable(); };
  ['add', 'occ', 'k', 'cpct'].forEach(k => { const el = document.getElementById('w_' + k); if (el) el.oninput = () => { wi[k] = el.value; redo(); }; });
  ['from', 'to', 'close', 'conv'].forEach(k => { const el = document.getElementById('w_' + k); if (el) el.onchange = () => { wi[k] = el.value; redo(); }; });
}
function rpCell(name, i) {
  const s = RP && RP.rooms[name]; if (!s) return null;
  const c = s.split(';')[i]; if (!c) return null; const [st, p, a] = c.split(','); return {st, p: +p || 0, a};
}
function replayPanel(level) {
  if (!RP || !RP.steps) return card('Building replay', NA);
  const i = rpStep == null ? 0 : rpStep, gap = RP.gaps.indexOf(i) >= 0;
  let ppl = 0, occ = 0, unw = 0, ac = 0, n = 0;
  roomsOf(level).forEach(r => { const c = rpCell(r.name, i); if (!c) return; n++;
    if (c.st === 'u') unw++; else { ppl += c.p; if (c.st === 'o') occ++; } if (c.a === '1') ac++; });
  return card('Building replay &middot; ' + esc(RP.day), '<div class="sim">RECORDED &mdash; what the cameras wrote down, every 15 minutes</div>' +
    '<input type="range" id="rp" min="0" max="' + (RP.steps.length - 1) + '" value="' + i + '" style="width:100%">' +
    '<div class="rpt"><button class="btn" id="rpplay">' + (rpTimer ? 'Pause' : 'Play') + '</button> <b>' + RP.steps[i] + '</b>' +
    (gap ? ' <span class="na">not watched at this time</span>' : '') + '</div>' +
    kv('People counted', gap ? NA : ppl, 'history') + kv('Places in use', gap ? NA : occ + ' of ' + (n - unw), 'history') +
    kv('Places not watched', unw, 'history') + kv('ACs seen running', ac, 'history') +
    '<div class="lg"><i style="background:#22c55e"></i>in use <i style="background:#9aa4b1"></i>empty <i style="background:#f2b631"></i>not watched</div>' +
    '<div class="mut">Pick another day above the 3D. Gaps are never filled in. The live people are hidden while replaying.</div>');
}
function wireReplay() {
  const el = document.getElementById('rp'); if (el) el.oninput = () => { rpStep = +el.value; intelPanel(); paint(); };
  const b = document.getElementById('rpplay'); if (b) b.onclick = () => {
    if (rpTimer) { clearInterval(rpTimer); rpTimer = null; }
    else rpTimer = setInterval(() => { rpStep = (rpStep + 1) % RP.steps.length; intelPanel(); paint(); }, 700);
    intelPanel(); };
}
function energyPanel(level) {
  const fl = Object.values(I.floors);
  const frow = fl.map(f => '<tr><td>' + esc(f.name) + '</td><td>' + rup(f.rs_today) + '</td><td>' + rup(f.rs_day) + '</td><td>' + rup(f.waste_rs_today) + '</td></tr>').join('');
  const rooms_ = roomsOf(level).map(r => [r.name, I.rooms[r.name]]).filter(([, x]) => x && x.energy && (x.energy.week || x.energy.today))
    .map(([n, x]) => [n, x, (x.energy.week || x.energy.today)]).sort((a, b) => b[2].rs - a[2].rs).slice(0, 10);
  const rrow = rooms_.map(([n, x, e]) => '<tr data-r="' + esc(n) + '"><td>' + esc(n.replace('140-H ', '')) + (x.waste_now ? ' <b style="color:#f87171">&#9679;</b>' : '') + '</td><td>' + rup(e.rs) + '</td><td>' + num(e.hours != null ? e.hours : e.on_h, 1) + ' h</td><td>' + rup(e.peak_rs) + '</td><td>' + (e.basis === 'read' ? tg('live') : tg('estimate')) + '</td></tr>').join('');
  return card('Energy waste map', '<table class="tb"><tr><th>Floor</th><th>Today</th><th>Avg day</th><th>Seen waste today</th></tr>' + frow + '</table>' +
    '<div class="mut" style="margin:8px 0 2px">Rooms by AC cost, average day</div><table class="tb"><tr><th>Room</th><th>Rs</th><th>On</th><th>Peak</th><th></th></tr>' + rrow + '</table>' +
    '<div class="lg"><i style="background:#fde68a"></i>lower <i style="background:#ef4444"></i>higher AC cost <i style="background:#dc2626;outline:2px solid #fff"></i>running empty now</div>' +
    '<div class="mut">AC ledger estimates (rated kW &times; duty where no camera reads a unit) — not meter readings; the meters are on the Energy page. Waste counts only ACs a camera saw running with nobody in. Peak tariff 18:30–22:30.</div>');
}
function healthPanel(level) {
  const lv = level == null ? Object.keys(I.health) : [String(level)];
  return lv.map(k => { const h = I.health[k], f = I.floors[k];
    const dim = (t, d) => kv(t, d ? (d.value + d.unit + (d.band ? ' <small>(' + d.band + ')</small>' : '')) : NA) + (d ? '<div class="mut">' + esc(d.how) + '</div>' : '');
    return card(esc(f.name) + ' &middot; health', dim('Space utilization', h.utilization) + dim('Energy efficiency', h.energy) +
      kv('Maintenance status', NA) + '<div class="mut">' + esc(h.maintenance_note) + '</div>' + dim('Data health / coverage', h.data)); }).join('') +
    '<div class="mut">Four dimensions, each from its own data; no single score is made up from them.</div>';
}
function briefPanel(level) {
  const key = level == null ? 'campus' : String(level), t = I.brief[key] || '';
  const ps = (I.problems || {})[key] || [];
  const list = ps.length ? ps.map(p => '<div class="rec"><div><b>' + p.rank + '.</b> ' + esc(p.title) + ' ' + tg(p.kind === 'data' ? 'live' : p.kind) +
    (p.spent_rs ? ' <b style="color:#f87171">' + rup(p.spent_rs) + ' in ' + p.spent_days + ' days</b>' : '') + '</div>' +
    '<div class="mut">' + esc(p.evidence) + '</div><div><b>Do:</b> ' + esc(p.action) + '</div></div>').join('') :
    '<div class="mut">No problem found in the figures.</div>';
  return card('Building intelligence briefing' + (level == null ? ' &middot; campus' : ' &middot; ' + esc(floorOf(level).name)),
    '<div class="brief">' + esc(t) + '</div>') +
    card('Problems, most pressing first', list +
      '<div class="mut">Rupees only where a camera saw an AC running in an empty room, what it cost on those days; other figures are counts. Written from the figures on these pages only.</div>');
}
function intelPanel() {
  if (!I) { side.innerHTML = modeBar() + card('Intelligence', NA + '<div class="mut">The figures could not be worked out just now.</div>'); wireModes(); return; }
  const level = curLevel();
  let h = modeBar() + stale();
  if (selRoom && mode !== 'whatif' && mode !== 'replay') h += roomCard(selRoom);
  if (mode === 'floor') h += level == null ? Object.values(I.floors).map(f => card(esc(f.name), kv('People now', num(f.people), 'live') +
      kv('Seats', num(f.seats) + ' &middot; needed ' + (f.seats_needed == null ? '–' : f.seats_needed), 'sheet') + kv('AC cost today', rup(f.rs_today), 'estimate'))).join('') +
      '<div class="mut">Pick a floor in the bar for its full overview; click a room for its own.</div>' : floorCard(floorOf(level));
  else if (mode === 'seats') h += seatsPanel(level);
  else if (mode === 'space') h += spacePanel(level);
  else if (mode === 'whatif') h += whatifPanel();
  else if (mode === 'replay') h += replayPanel(level);
  else if (mode === 'energy') h += energyPanel(level);
  else if (mode === 'ops') h += opsPanel(level);
  else if (mode === 'health') h += healthPanel(level);
  else if (mode === 'brief') h += briefPanel(level);
  side.innerHTML = h + foot();
  wireModes(); wireRoom(); if (mode === 'whatif') wireWhatif(); if (mode === 'replay') wireReplay();
  side.querySelectorAll('tr[data-r]').forEach(tr => tr.onclick = () => { selRoom = tr.dataset.r; intelPanel(); markSel(); });
}
// the room shades and desk discs of the map views
const ovl = {}, deskM = {};
function overlayFor(name) {
  const g = groups[name], r = rooms[name];
  if (!g || !built[name] || !(r.w > 0)) return null;
  let o = ovl[name];
  if (!o || o.parent !== g) {
    o = new THREE.Mesh(new THREE.PlaneGeometry(r.w, r.d), new THREE.MeshBasicMaterial({color: 0xffffff, transparent: true, opacity: 0.4, depthWrite: false}));
    o.rotation.x = -Math.PI / 2; o.position.set(r.w / 2, 0.04, r.d / 2); o.renderOrder = 2; o.userData.noAO = true; g.add(o); ovl[name] = o;
  }
  return o;
}
const ECOL = [new THREE.Color(0xfde68a), new THREE.Color(0xef4444)];
let eMax = null;
function colourFor(name) {
  const x = I && I.rooms[name];
  if (mode === 'seats') { if (!x || !x.seats) return null;
    if (x.status === 'not watched') return [0xf2b631, 0.45];
    const r = x.occupied_seats ? x.occupied_seats / x.seats : 0; return r ? [0x22c55e, 0.25 + 0.45 * Math.min(1, r)] : [0x9aa4b1, 0.4]; }
  if (mode === 'energy') { if (!x || !x.energy) return null; const e = x.energy.week || x.energy.today; if (!e || !e.rs) return null;
    if (x.waste_now) return [0xdc2626, 0.6];
    if (eMax == null) eMax = Math.max(1, ...Object.values(I.rooms).map(y => y.energy ? ((y.energy.week || y.energy.today || {}).rs || 0) : 0));
    return ['#' + ECOL[0].clone().lerp(ECOL[1], Math.min(1, e.rs / eMax)).getHexString(), 0.55]; }
  if (mode === 'space') { const k = (I.recs || []).find(r => r.room === name); if (!k) return null;
    return k.kind === 'under-used' ? [0x60a5fa, 0.45] : k.kind === 'near capacity' ? [0xf97316, 0.5] : null; }
  if (mode === 'replay') { const c = rpCell(name, rpStep || 0); if (!c) return null;
    return c.st === 'u' ? [0xf2b631, 0.4] : c.st === 'o' ? [0x22c55e, 0.25 + Math.min(0.5, c.p / 12)] : [0x9aa4b1, 0.35]; }
  if (mode === 'ops') { const w = worst(name); if (w) return [SEVC[w], w === 'low' ? 0.38 : 0.58];
    const a = OPS && OPS[name] && OPS[name].asset;
    return a && (a.band === 'high' || a.band === 'medium') ? [0xa855f7, 0.45] : null; }
  return null;
}
function deskDiscs(name) {
  const x = I && I.rooms[name], g = groups[name];
  if (x && x.desks && g && built[name] && (!deskM[name] || deskM[name].parent !== g)) {
    const grp = new THREE.Group(); grp.userData.noAO = true;
    const col = {occupied: 0x22c55e, empty: 0x9aa4b1, unwatched: 0xf2b631};
    // on the floor where the camera finds the desk's seat: the drawn desks
    // are furniture laid by kind, the camera's seats are the real places
    x.desks.forEach(([dx, dz, st]) => { const m = new THREE.Mesh(new THREE.CylinderGeometry(0.32, 0.32, 0.03, 20), new THREE.MeshBasicMaterial({color: col[st] || 0xf2b631, transparent: true, opacity: 0.9}));
      m.position.set(dx, 0.05, dz); m.userData.noAO = true; m.renderOrder = 3; grp.add(m); });
    g.add(grp); deskM[name] = grp;
  }
  if (deskM[name]) deskM[name].visible = mode === 'seats';
}
// the canvas legend follows the view; the chosen room gets a white outline
const kd = document.querySelector('.hint .kd'), kdLive = kd ? kd.innerHTML : '';
const LEG = {
  seats: [['#22c55e', 'occupied'], ['#9aa4b1', 'empty'], ['#f2b631', 'not watched']],
  replay: [['#22c55e', 'in use'], ['#9aa4b1', 'empty'], ['#f2b631', 'not watched']],
  energy: [['#fde68a', 'lower AC cost'], ['#ef4444', 'higher'], ['#dc2626', 'AC on, nobody in']],
  space: [['#60a5fa', 'under-used'], ['#f97316', 'near capacity']],
  ops: [['#dc2626', 'critical'], ['#f97316', 'high'], ['#f2b631', 'medium'], ['#60a5fa', 'low'], ['#a855f7', 'AC to inspect']]};
function legend() {
  if (!kd) return;
  kd.innerHTML = LEG[mode] ? LEG[mode].map(([c, t]) => '<span><i style="background:' + c + '"></i>' + t + '</span>').join('') : kdLive;
}
let ring = null;
function markSel() {
  if (ring && ring.parent) ring.parent.remove(ring);
  const r = selRoom && rooms[selRoom], g = selRoom && groups[selRoom];
  if (!r || !g || !(r.w > 0)) return;
  const pts = [[0, 0], [r.w, 0], [r.w, r.d], [0, r.d], [0, 0]].map(([x, z]) => new THREE.Vector3(x, 0.07, z));
  ring = new THREE.Line(new THREE.BufferGeometry().setFromPoints(pts), new THREE.LineBasicMaterial({color: 0xffffff}));
  ring.userData.noAO = true; ring.renderOrder = 4; g.add(ring); invalidate(500);
}
function paint() {
  legend(); markSel();
  if (!I && !RP) return;
  D.rooms.forEach(r => {
    if (!built[r.name]) return;
    const c = colourFor(r.name), o = c ? overlayFor(r.name) : ovl[r.name];
    if (o) { if (c) { o.material.color.set(c[0]); o.material.opacity = c[1]; o.visible = true; } else o.visible = false; }
    deskDiscs(r.name);
    groups[r.name].traverse(p => { if (p.userData.person) p.visible = mode !== 'replay'; });
  });
  herdDirty = true;
  invalidate(700);
}

// --------------------------------------------- drawing only when needed
let dirty = 0;
function invalidate(ms) { dirty = Math.max(dirty, performance.now() + (ms || 500)); }
ctl.addEventListener('change', () => { J.touch = performance.now(); depthFit(); cutaway(); invalidate(300); });
['pointerdown', 'wheel', 'touchstart'].forEach(e => cv.addEventListener(e, () => invalidate(1200), {passive: true}));
function resize() { const w = wrap.clientWidth, h = wrap.clientHeight; if (!w || !h) return;
  R.setSize(w, h); cam.aspect = w / h; cam.updateProjectionMatrix(); invalidate(800); }
window.addEventListener('resize', resize);
if (window.ResizeObserver) new ResizeObserver(resize).observe(wrap);
if (window.IntersectionObserver) new IntersectionObserver(es => { if (es.some(x => x.isIntersecting)) invalidate(900); }).observe(wrap);
document.addEventListener('visibilitychange', () => { if (!document.hidden) invalidate(900); });

// ------------------------------------------------------------ full screen
// 3 Dec (Shamroze: "3d full screen krne ka option"): the 3D and its panel
// over the whole screen. The browser's own full screen where it allows one
// (the page's frame carries allow="fullscreen"); an iPhone has none for a
// page, so there the frame itself is laid over the whole page instead
// (window.frameElement: the same origin), and Escape or the button puts it
// back exactly as it was.
const fsBtn = document.getElementById('fs'), shell = document.getElementById('shell');
const host = (() => { try { return window.frameElement; } catch (e) { return null; } })();
let pseudo = false, hostStyle = null, pageOverflow = '';
const nativeFs = () => document.fullscreenElement || document.webkitFullscreenElement;
const isFs = () => !!nativeFs() || pseudo;
function fsLabel() {
  if (!fsBtn) return;
  // the words hidden on a phone (twin_rooms.py .fst), the sign always
  fsBtn.innerHTML = isFs() ? '&#x2715;<span class="fst"> Exit full screen</span>'
    : '&#x26F6;<span class="fst"> Full screen</span>';
  fsBtn.title = isFs() ? 'Exit full screen (Esc)' : 'Full screen';
  fsBtn.setAttribute('aria-label', fsBtn.title);
}
function setPseudo(on) {
  pseudo = on;
  document.documentElement.classList.toggle('fsx', on);
  if (host) {
    const pd = host.ownerDocument;
    if (on) {
      hostStyle = host.style.cssText;
      host.style.cssText ='position:fixed;left:0;top:0;width:100vw;height:100vh;height:100dvh;' +
        'z-index:2147483000;border:0;background:#0d1117';
      pageOverflow = pd.body.style.overflow; pd.body.style.overflow = 'hidden';
    } else {
      host.style.cssText = hostStyle || '';
      pd.body.style.overflow = pageOverflow;
    }
  }
  fsLabel(); resize();
}
let fsBusy = false;                 // a second tap while the first is asked
async function toggleFs() {
  if (fsBusy) return;
  fsBusy = true;
  try {
    if (pseudo) { setPseudo(false); return; }
    if (nativeFs()) { await (document.exitFullscreen || document.webkitExitFullscreen).call(document); return; }
    const req = shell.requestFullscreen || shell.webkitRequestFullscreen;
    if (req && (document.fullscreenEnabled || document.webkitFullscreenEnabled)) {
      try { await req.call(shell); return; } catch (e) { /* refused: lay the frame over */ }
    }
    setPseudo(true);
  } finally { fsBusy = false; }
}
if (fsBtn) fsBtn.addEventListener('click', toggleFs);
['fullscreenchange', 'webkitfullscreenchange'].forEach(ev =>
  document.addEventListener(ev, () => { fsLabel(); setTimeout(resize, 60); }));
document.addEventListener('keydown', e => { if (e.key === 'Escape' && pseudo) setPseudo(false); });

// ------------------------------------------------------------ walk mode
// 5 Dec night (Shamroze: "वॉक इन कर देना ... एक गेम की तरह ... विजिट कर सकता हूँ
// सब फ्लोर्स का ... कुछ भी हैंग ना हो ... बहुत प्यारा सा"): our own little
// figure, walked by W A S D / the arrows (a stick on a phone). The places'
// walls and glass stop it and their doors let it through (wallsOf); the
// facades too, but for their openings. Up and down: the ▲ ▼ buttons (E / Q),
// a floor's button, or the Commons' steel stair.
// 6 Dec (Shamroze: "3d walking mazay ka nai h ajeeb hang horaha ... JB walk kr
// raha Hun Uper se overview ana chayye kch interesting ... boring lgra hy"):
// * the camera rides high behind the figure -- an overview (V or the camera
//   button for the close one) -- and follows it smoothly, a little ahead of
//   where it is going, a touch wider on a run;
// * no hitch while walking: the sun's shadows are drawn when a floor opens and
//   caught up only once the figure stands, never mid-stride; the floors above
//   and below are built while it stands; a loading card covers what a floor
//   still takes; a slow device walks at full speed (the step cut into short
//   pieces, never through a wall) and draws fewer pixels when it lags;
// * our own evening look: a low golden sun and a violet fill, a sunset haze
//   over the screen, a radar, every place a pink beacon to find (kept in this
//   browser), each place's name as you walk in, a clock.
if (!is141) {
  const OVER = {pitch: 0.98, dist: 12.5}, CLOSE = {pitch: 0.36, dist: 4.3};    // (11 Dec night: close in a little, lower, as a game's follow view)
  const st = walkSt = {on: false, l: 0, p: [30, 0], yaw: Math.PI, pitch: OVER.pitch, dist: OVER.dist, mode: 'over', fov: 42, keys: {}, joy: [0, 0], segs: [],
    anim: 0, head: 0, v: [0, 0], as: 0, lookT: 0, cam: true, cool: 0, last: 0, fitAt: null, near: null, nearName: null, nearT: 0, frames: 0, cf: null, cp: null, cd: null,
    ahead: [0, 0], aim: [0, 0], idle: 0, moving: false, shadowLater: false, busy: false, adapt: true, ema: 0.016, adaptT: 0};
  // the Commons' steel stair (CSTAIR, by the genset): its landing on the first
  // floor, the top tread's edge (walk on: down) and the ground before its foot (walk on: up)
  const CS = CSTAIR, RAD = 0.26, LANDING = [CS.x0 - 0.05, CS.zt, ANNEX[0] + 0.15 - CS.x0, 1.2],
    STAIR_TOP = [CS.x0, CS.zt - 0.1, CS.w, 0.5], STAIR_FOOT = [CS.x0 - 0.15, CS.foot - 0.9, CS.w + 0.3, 1.0];
  // 9 Dec (Shamroze: "सीढ़ियों के ऊपर लोग नहीं जा रहे होते, तो कोशिश करना वॉकइन में
  // सीढ़ियों के ऊपर भी दिखा दो"): between the ground and first floors the figure is
  // seen walking the stairs, tread by tread -- the Commons' steel stair, and the H
  // Stairs' flight (buildGeneric's steps; its sides and top end are walls, its
  // foot open on the lobby's side). Each a path of [x, z, y over the ground].
  const CS_UP = (() => { const xm = CS.x0 + CS.w / 2, yt = LEVEL - 0.015, rise = yt / CS.n;
    return [[xm, CS.zt - (CS.n - 0.5) * CS.go, 0], [xm, CS.zt - (CS.n - 1.5) * CS.go, rise], [xm, CS.zt - 0.5 * CS.go, yt - rise], [xm, CS.zt + 0.6, yt]]; })();
  const HS = D.rooms.find(r => r.plan_kind === 'stairs' && !(r.level || 0) && !r.opens && /H Stairs/i.test(r.name));
  // 13 Dec (Shamroze: "stairs weird hyn ... floor ajae pora"): the H Stairs are
  // the U of his video (woodU, hsuPlan), walked tread by tread -- level across
  // each tread, up between them -- from the foot at the back, round the half
  // landing, to the first floor where the flight ends (no jump: before, the
  // first floor opened 4.8 m away, under the Cafe Stairs)
  const uPath = (R, o) => { const rise = LEVEL / (2 * o.n + 2), X = x => R.x + x, Z = z => R.z + z, zB = o.zA + o.s * o.n * o.run, mid = (o.n + 1) * rise, zl = (zB + o.land) / 2;
    const out = [[X(o.xa), Z(o.zA - o.s * 0.3), 0]];
    for (let k = 1; k <= o.n; k++) { const zc = o.zA + o.s * (k - 0.5) * o.run; out.push([X(o.xa), Z(zc - o.s * 0.07), k * rise], [X(o.xa), Z(zc + o.s * 0.07), k * rise]); }
    out.push([X(o.xa), Z(zl), mid], [X((o.xa + o.xb) / 2), Z(zl + o.s * 0.15), mid], [X(o.xb), Z(zl), mid]);
    for (let k = 1; k <= o.n; k++) { const zc = zB - o.s * (k - 0.5) * o.run; out.push([X(o.xb), Z(zc + o.s * 0.07), mid + k * rise], [X(o.xb), Z(zc - o.s * 0.07), mid + k * rise]); }
    out.push([X(o.xb), Z(o.zA - o.s * 0.3), LEVEL]); return out; };
  const HSP = HS ? hsuPlan(HS.w, HS.d) : null, HS_FOOT = HS ? [HS.x, HS.z + HS.d - HSU.foot, HS.w, HSU.foot] : null;
  const HS_UP_AT = HS ? [HS.x + HSP.xb, HS.z + HS.d + 0.35] : null;     // off the top, onto the first floor's corridor
  const HS_OUT = HS ? [HS.x - 0.45, HS.z + HS.d - 0.6] : null;            // the lobby, beside the foot
  const hsPath = () => uPath(HS, HSP).concat([[HS_UP_AT[0], HS_UP_AT[1], LEVEL]]);
  const HS_WALLS = HS ? [[HS.x, HS.z, HS.x, HS.z + HS.d - HSU.foot], [HS.x, HS.z + HS.d, HS.x + HS.w, HS.z + HS.d], [HS.x + HS.w, HS.z, HS.x + HS.w, HS.z + HS.d]] : [];
  // 10 Dec: the basement is reached at the main stair's foot, by the orange
  // brick wall and its bean bags (his basement video at 60 s)
  const BRK = D.rooms.find(r => r.level === -1 && r.style && r.style.brick), BFOOT = BRK ? [BRK.x + BRK.w - 1.6, BRK.z + BRK.d - 1.5] : null;
  const SPAWN = new Proxy({'-1': BFOOT || [BSTAIR[0] - 0.6, BSTAIR[1] - 0.9], 0: [28.6, 3.6], 1: [14.0, 22.4], 2: [25.4, 22.0]},
    {get: (o, k) => o[k] || [BUILDING[0] + BUILDING[2] / 2, BUILDING[1] + BUILDING[3] / 2]});
  const lv = D.rooms.filter(r => !(r.level || 0));
  const SITE = [Math.min(...lv.map(r => r.x)) - 2, Math.min(...lv.map(r => r.z)) - 2, Math.max(...lv.map(r => r.x + r.w)) + 2, Math.max(...lv.map(r => r.z + r.d)) + 2];
  const inR = (x, z, R, m) => x > R[0] + (m || 0) && x < R[0] + R[2] - (m || 0) && z > R[1] + (m || 0) && z < R[1] + R[3] - (m || 0);
  // 10 Dec: the cafe floor is reached at the top of the Cafe Stairs (their
  // landing, 1.1 m deep, opens toward the terrace); the flights beyond it go
  // down, so no floor there to walk on
  const CSR = D.rooms.find(r => r.kind === 'cafestairs' && r.level === 2 && !r.opens);
  const NOGO = CSR ? {2: [[CSR.x, CSR.z + 1.1, CSR.w, CSR.d - 1.1]]} : {};
  // 15 Dec (Shamroze: "basement stairs not working"): walked at from the courtyard's side, the figure
  // went out over the basement stair's opening on the ground floor and never down it -- the openings
  // of a stair going down are no floor to walk on (the basement stair's, the H Stairs' on the first
  // floor); walking at one takes the figure round to its top and down it
  NOGO[0] = [[BSTAIR[0], BSTAIR[1], BSTAIR[2] - 0.15, BSTAIR[3]]];
  // 15 Dec: the west side's walls, planter, tank and tree (westExit); its blue door shut but in a drill
  { const E = W_EX, [yx, yz, yw, yd] = E.yard, dz = E.door[2], dr = W_DOOR.slice();
    dr.when = () => !GATE_LEAVES.open;
    NOGO[0].push([E.wall - 0.1, 15.2, 0.2, 33.8 - 15.2], [E.plant - 0.6, 15.3, 0.6, 18.4], [yx - 0.1, yz - 0.1, E.wall - yx + 0.1, 0.2],
      [yx - 0.1, yz, 0.2, yd], [yx, yz + yd - 0.1, E.alley - yx + 0.1, 0.2], [E.alley - 0.1, yz + yd, 0.2, dz - yz - yd],
      [yx + 0.1, yz + 0.1, 1.15, 1.15], [yx + 1.55, yz + 0.15, 0.7, 0.6], [yx + 0.5, yz + yd - 1.1, 0.6, 0.6], dr,
      [E.alley, yz + yd, 0.55, dz - 0.3 - (yz + yd)]); }                                   // (the alley's ledge)
  if (HS) NOGO[1] = [[HS.x, HS.z, HS.w, HS.d - 0.05]];
  // 13 Dec ("1st to cafe"): the Cafe Stairs walked up from the first floor the same
  // way (cafePlan; the first floor draws them, piece 'cafeU'): in at the foot from the
  // open side toward the Cyber Security room, off on the top landing as before
  const CUP = CSR ? cafePlan(CSR) : null, CAFE_FOOT = CSR ? [CSR.x + CSR.w / 2 + 0.1, CSR.z + 0.1, CSR.w / 2 - 0.1, 1.0] : null;
  const CAFE_IN = CSR ? [CSR.x + CSR.w + 0.5, CSR.z + 0.55] : null, CAFE_AT = CSR ? [CSR.x + CSR.w / 2, CSR.z + 0.55] : null;
  // the top landing over the way down -- (15 Dec) its whole width: the floor opens at CAFE_AT, on the
  // old strip's very edge, and walking back down from there only slid along the opening
  const CAFE_TOP = CSR ? [CSR.x, CSR.z + 0.3, CSR.w, 0.8] : null;
  const cafePath = () => uPath(CSR, CUP).concat([[CAFE_AT[0], CAFE_AT[1], LEVEL]]);
  const CAFE_WALLS = CSR ? [[CSR.x, CSR.z, CSR.x, CSR.z + CSR.d], [CSR.x, CSR.z + CSR.d, CSR.x + CSR.w, CSR.z + CSR.d],
    [CSR.x + CSR.w, CSR.z + 1.1, CSR.x + CSR.w, CSR.z + CSR.d], [CSR.x, CSR.z, CSR.x + CSR.w, CSR.z]] : [];
  function walkable(l, x, z) {
    if (NOGO[l] && NOGO[l].some(R => (!R.when || R.when()) && inR(x, z, R))) return false;
    if (l === 0) return x > SITE[0] && x < SITE[2] && z > SITE[1] && z < SITE[3];
    if (l < 0) return inR(x, z, BASE, 0.05);
    if (inR(x, z, BUILDING, 0.05)) return true;
    if (l === 1) return inR(x, z, ANNEX, 0.05) || inR(x, z, LANDING);
    if (l === 2) return D.rooms.some(r => r.level === 2 && inR(x, z, [r.x, r.z, r.w, r.d]));
    return false;
  }
  const WALK_LEVELS = FLOORS.map(f => f[0]).filter(l => l >= -1 && l <= 2);
  const short = n => n.replace(/^140-H /, '');
  const floorName = l => (FLOORS.find(f => f[0] === l) || [0, ''])[1];
  const floorTitle = l => ({'-1': 'Basement', 0: 'Ground floor', 1: 'First floor', 2: 'Cafe floor'})[l] || floorName(l);
  // the figure: our own -- a teal jacket, an amber backpack, a simple walk
  const fig = new THREE.Group(); fig.visible = false; root.add(fig);
  // (11 Dec) the body in a rig of its own, so it dips and leans in the walk while the shadow and ring stay on the floor
  const rig = new THREE.Group(); fig.add(rig);
  const mat = c => new THREE.MeshStandardMaterial({color: c, roughness: 0.62});
  const FM = {skin: mat(0xe2b48c), coat: mat(0x14a89a), pants: mat(0x223150), shoe: mat(0x15171a), hair: mat(0x2a1c14), bag: mat(0xf2a03d)};
  const part = (geo, m, x, y, z, parent) => { const o = new THREE.Mesh(geo, m); o.position.set(x, y, z); (parent || rig).add(o); return o; };
  const torso = part(new THREE.CapsuleGeometry(0.17, 0.34, 4, 12), FM.coat, 0, 1.1, 0); torso.scale.z = 0.72;
  const head0 = part(new THREE.SphereGeometry(0.135, 20, 14), FM.skin, 0, 1.56, 0.01);
  const hair0 = part(new THREE.SphereGeometry(0.142, 20, 10, 0, Math.PI * 2, 0, Math.PI * 0.55), FM.hair, 0, 1.575, -0.01);
  const bag0 = part(new RoundedBoxGeometry(0.27, 0.32, 0.13, 2, 0.04), FM.bag, 0, 1.13, -0.16);
  const limb = (x, y, len, r, m, foot) => { const p = new THREE.Group(); p.position.set(x, y, 0); rig.add(p);
    part(new THREE.CapsuleGeometry(r, len, 3, 8), m, 0, -len / 2 - r, 0, p);
    if (foot) part(new RoundedBoxGeometry(0.12, 0.08, 0.22, 2, 0.03), FM.shoe, 0, -len - 2 * r + 0.02, 0.04, p);
    else part(new THREE.SphereGeometry(r * 1.15, 10, 8), FM.skin, 0, -len - 2 * r, 0, p);
    return p; };
  const legL = limb(0.085, 0.8, 0.56, 0.066, FM.pants, true), legR = limb(-0.085, 0.8, 0.56, 0.066, FM.pants, true);
  const armL = limb(0.235, 1.33, 0.42, 0.05, FM.coat, false), armR = limb(-0.235, 1.33, 0.42, 0.05, FM.coat, false);
  const blob = new THREE.Mesh(new THREE.CircleGeometry(0.46, 28), new THREE.MeshBasicMaterial({map: haloTex, color: 0x000000, transparent: true, opacity: 0.42, depthWrite: false}));
  blob.rotation.x = -Math.PI / 2; blob.position.y = 0.014; fig.add(blob);
  // a neon ring round its feet and a cyan arrowhead the way it faces: easy to find from above
  const glow = c => new THREE.MeshBasicMaterial({color: c, transparent: true, opacity: 0.9, depthWrite: false, toneMapped: false, side: THREE.DoubleSide});
  const ringMat = glow(0xff4fb0), chevMat = glow(0x5ff6ff);
  const ringGeo = new THREE.RingGeometry(0.42, 0.56, 40); ringGeo.rotateX(-Math.PI / 2);
  const ring = new THREE.Mesh(ringGeo, ringMat); ring.position.y = 0.07; fig.add(ring);
  const chevGeo = new THREE.CircleGeometry(0.17, 3); chevGeo.rotateZ(-Math.PI / 2); chevGeo.rotateX(-Math.PI / 2); chevGeo.scale(0.8, 1, 1);
  const chev = new THREE.Mesh(chevGeo, chevMat); chev.position.set(0, 0.072, 0.78); fig.add(chev);
  fig.traverse(o => { if (o.isMesh) { o.castShadow = false; o.receiveShadow = o !== blob && o !== ring && o !== chev; o.userData.noAO = true; } });
  // (10 Dec night) the real-looking person, when loadHumans has one: its body,
  // legs and arms on the same pivots, so the same simple walk swings them;
  // the amber backpack, ring and arrow stay (easy to find from above)
  let kneeL = null, kneeR = null, elbowL = null, elbowR = null, ankleL = null, ankleR = null;
  // the leg's measures, to plant the feet (y up, z ahead): the hip's height, the knee from the hip, the
  // shoe's heel and toe from the knee (from the hip where the file has no knee); the capsule figure's till a person loads
  const LEGM = {hip: 0.8, knee: [0, 0], ankle: [0, 0], heel: [-0.712, -0.07], toe: [-0.712, 0.15]};    // (ankle: from the knee; heel and toe: from the ankle)
  const G = {ph: 0, v: 0, dps: 0, lean: 0, bank: 0, y0: null, as0: 0, iw: 0, it: 0};    // the walk: phase (2π a stride), speed, leans; standing (iw, it)
  // (11 Dec night, Shamroze: "bht hi ziada real") the person's own shadow on the floor: the scene's sun shadows are
  // drawn once and the person moves, so their shape is laid flat along the sun's way each frame (folkFall)
  function shadowFall() { fig.updateMatrixWorld(true); if (SK) folk.fall = {h: fig.matrixWorld.elements[13] + 0.012, sun: key}; }
  // (11 Dec night, Shamroze's video of free tools: "real bna skte ho") the walker in one piece, as a game's
  // lead is: MakeHuman's own skeleton under the skin (each vertex on up to four bones), moved by the motion-
  // capture walk on every bone it has -- the hips' turn and sway, the spine and chest, the neck and head, the
  // shoulders, arms, legs, feet and toes (twin_scans retarget.py: CMU subject 35 onto this skeleton, one stride
  // from the left heel's landing, the feet kept on the floor)
  // (24 Dec) the walker is one of the page's own people now (folk, above): the same capture, on their 35 bones
  let SK = null;
  function skinWalker() {
    const o = new THREE.Object3D(); rig.add(o); const C = folk.clip, e = folkAdd(o, 0, false, 5, {lead: true, front: true, loose: true}), k = folk.legK(e);
    folkPose(e, standPose(e.p, {kind: 'idle', v: 1})); e.drive = folkDrive; e.wk = {ph: 0, k: 0}; SK = {e, n: C.n, rate: C.rate.map(x => x * k)};
  }
  // 15 Dec (Shamroze: "dusre character b run kr rahe ho"): another person moved by the same capture at its own
  // step -- the fire drill's colleagues (null until the people have loaded)
  function npcWalker(k) {
    if (!folk.on) return null; const g = new THREE.Group(), o = new THREE.Object3D(), able = folk.cast.filter(i => /tucked|polo|sweater/.test(folk.who[i].top)); g.add(o);
    const e = folkAdd(o, folk.cast.indexOf(able[(k * 3 + 1) % able.length]), false, k * 977 + 5, {front: true, loose: true}); folkPose(e, standPose(e.p, {kind: 'idle', v: k})); e.drive = folkDrive; e.wk = {ph: 0, k: 0};
    return {obj: g, set(ph, a) { e.wk.ph = ph; e.wk.k = a; }};
  }
  // (the capture is a walk: a quicker pace takes the same movements further -- a brisk walk, not a run)
  const skAmp = (a, v) => a * (1 + 0.9 * runOf(v));
  function poseSkin(a) {
    const w = runOf(G.v), c = G.ph / (2 * Math.PI);
    // the lean (with the pace, setting off, into a turn) from the waist up; the head turned the way they are going first
    Object.assign(SK.e.wk, {ph: G.ph, k: skAmp(a, G.v), a, lean: G.lean, run: w, look: Math.max(-28, Math.min(28, (G.turn || 0) * 9)), lift: w * a * 0.05 * Math.max(0, Math.sin(4 * Math.PI * (c - 0.3)))});
    rig.position.set(0, 0, 0); rig.rotation.set(0, 0, G.bank);
  }
  HUM.onWalker = () => {
    if (SK || !folk.on) return; try { skinWalker(); } catch (e) { SK = null; console.warn('walker', e); return; }
    for (const o of [torso, head0, hair0, legL, legR, armL, armR]) o.visible = false;
    blob.material.opacity = 0.3; bag0.position.z = -0.2; marks();
  };
  if (folk.on) HUM.onWalker();
  // an evening sky while walking (the page's dark backdrop stays for the views)
  const SKY = (() => { const c = document.createElement('canvas'); c.width = 2; c.height = 256; const x = c.getContext('2d'), gr = x.createLinearGradient(0, 0, 0, 256);
    gr.addColorStop(0, '#24104a'); gr.addColorStop(0.4, '#6d2479'); gr.addColorStop(0.68, '#f0588a'); gr.addColorStop(0.86, '#ffa45e'); gr.addColorStop(1, '#ffdca4');
    x.fillStyle = gr; x.fillRect(0, 0, 2, 256);
    const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; return t; })();
  // the evening light: a low warm sun, a violet fill (put back on leaving)
  const look0 = {};
  function evening(on) {
    if (on && look0.kc == null) {
      Object.assign(look0, {kc: key.color.getHex(), ki: key.intensity, hc: hemi.color.getHex(), hg: hemi.groundColor.getHex(), hi: hemi.intensity, ex: R.toneMappingExposure});
      // (13 Dec, Shamroze: "overall 3D ko ek achhi look"): the same evening, its violet softer --
      // the floors and walls read in their own colours, not lilac
      key.color.set(0xffc69c); key.intensity = 2.2; hemi.color.set(0xd2c8ff); hemi.groundColor.set(0x4a3a40); hemi.intensity = 0.55; R.toneMappingExposure = 1.04;
    } else if (!on && look0.kc != null) {
      key.color.setHex(look0.kc); key.intensity = look0.ki; hemi.color.setHex(look0.hc); hemi.groundColor.setHex(look0.hg); hemi.intensity = look0.hi;
      R.toneMappingExposure = look0.ex; look0.kc = null;
    }
  }
  // on screen: the haze, where you are, the radar, the clock and the count, a place's
  // name as you enter, the loading card, the stick, camera / up / down, the keys
  const ui = document.createElement('div');
  ui.innerHTML = '<div class="wk wk-grade"></div><div class="wk wk-at" id="wkAt"></div>' +
    '<canvas class="wk wk-radar" id="wkRadar" width="300" height="300"></canvas>' +
    '<div class="wk wk-hud"><b id="wkClock"></b><span id="wkFound"></span></div>' +
    '<div class="wk wk-zone" id="wkZone"><b></b><span></span></div>' +
    '<div class="wk wk-load" id="wkLoad"><i></i><b></b><span></span></div>' +
    '<div class="wk wk-joy" id="wkJoy"><i></i></div>' +
    '<div class="wk wk-fl"><button type="button" id="wkCam" title="Camera: from above / close (V)"><svg viewBox="0 0 24 24" width="24" height="24" fill="none" stroke="#fff" stroke-width="2" stroke-linejoin="round"><rect x="2.5" y="7" width="13" height="10" rx="2"/><path d="M15.5 10.5l6-3.5v10l-6-3.5z"/></svg></button>' +
    '<button type="button" id="wkUp" title="Up a floor (E)">&#9650;</button><button type="button" id="wkDn" title="Down a floor (Q)">&#9660;</button></div>' +
    '<div class="wk wk-tip" id="wkTip">' + (coarse ? 'Left stick: walk (push far to run) &middot; drag: look &middot; pinch: zoom &middot; find the pink beacons'
      : '<b>W A S D</b> / arrows: walk &middot; <b>Shift</b>: run &middot; drag: look &middot; wheel: zoom &middot; <b>V</b>: camera &middot; <b>E Q</b>: floors &middot; find the pink beacons &middot; <b>Esc</b>: exit') + '</div>';
  while (ui.firstChild) wrap.appendChild(ui.firstChild);
  document.documentElement.classList.toggle('touch', coarse);
  const atEl = document.getElementById('wkAt'), joy = document.getElementById('wkJoy'), knob = joy.firstChild, tipEl = document.getElementById('wkTip');
  const zone = document.getElementById('wkZone'), load = document.getElementById('wkLoad'), clk = document.getElementById('wkClock'), foundEl = document.getElementById('wkFound');
  function label(t) { atEl.textContent = t || (floorTitle(st.l) + (st.near ? ' · ' + st.near : '')); }
  function popup(title, sub, fresh) {
    zone.firstChild.textContent = title; zone.lastChild.textContent = sub || '';
    zone.classList.remove('show', 'new'); void zone.offsetWidth; zone.classList.add('show'); if (fresh) zone.classList.add('new');
  }
  function tick() { const d = new Date(); let h = d.getHours(); const ap = h >= 12 ? 'PM' : 'AM'; h = h % 12 || 12;
    clk.textContent = h + ':' + String(d.getMinutes()).padStart(2, '0') + ' ' + ap; }
  setInterval(() => { if (st.on) tick(); }, 15000);
  // every place to find (each floor walked, not the garden, lanes or courtyard): kept in this browser
  const FKEY = 'energycam_walk_found';
  const reach = r => [[0.5, 0.5], [0.2, 0.5], [0.8, 0.5], [0.5, 0.2], [0.5, 0.8]].some(([a, b]) => walkable(r.level || 0, r.x + a * r.w, r.z + b * r.d));
  // (not the streets, parkings, plant yards or stairs drawn plain from the plan)
  const OUTDOOR = new Set(['outside', 'parking', 'plant', 'stairs']);
  const GOAL = D.rooms.filter(r => WALK_LEVELS.includes(r.level || 0) && r.w > 0 && !SIGN_SKIP.has(r.kind) && !(r.kind === 'generic' && OUTDOOR.has(r.plan_kind || '')) && reach(r)).map(r => r.name), GOALS = new Set(GOAL);
  const found = new Set((() => { try { return JSON.parse(localStorage.getItem(FKEY) || '[]'); } catch (e) { return []; } })().filter(n => GOALS.has(n)));
  const saveFound = () => { try { localStorage.setItem(FKEY, JSON.stringify([...found])); } catch (e) {} };
  function counter() { foundEl.innerHTML = '&#9670; ' + found.size + ' / ' + GOAL.length + ' <small>places found</small>'; }
  // the beacons: a soft pink column just inside each door still to find
  const bTex = (() => { const c = document.createElement('canvas'); c.width = 4; c.height = 128; const x = c.getContext('2d'), gr = x.createLinearGradient(0, 0, 0, 128);
    gr.addColorStop(0, 'rgba(255,255,255,0)'); gr.addColorStop(0.55, 'rgba(255,255,255,.32)'); gr.addColorStop(1, 'rgba(255,255,255,1)');
    x.fillStyle = gr; x.fillRect(0, 0, 4, 128); const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; return t; })();
  const bMat = new THREE.MeshBasicMaterial({map: bTex, color: 0xff3fa4, transparent: true, opacity: 0.8, blending: THREE.AdditiveBlending, depthWrite: false, toneMapped: false, side: THREE.DoubleSide});
  const bGeo = new THREE.CylinderGeometry(0.34, 0.34, 2.6, 20, 1, true); bGeo.translate(0, 1.3, 0);
  const bRing = new THREE.RingGeometry(0.26, 0.42, 32); bRing.rotateX(-Math.PI / 2); bRing.translate(0, 0.03, 0);
  const beacons = new THREE.Group(); root.add(beacons); let beaconList = [];
  function doorPt(name, k) { const w = roomWalls[name]; if (!w || !w.door) return null; const g = groups[name]; g.updateMatrix();
    const v = new THREE.Vector3(w.door.p[0] + w.door.n[0] * k, 0, w.door.p[1] + w.door.n[1] * k).applyMatrix4(g.matrix); return [v.x + cx, v.z + cz]; }
  function placeBeacons(l) {
    beacons.clear(); beaconList = [];
    for (const r of D.rooms) {
      if ((r.level || 0) !== l || !GOALS.has(r.name) || found.has(r.name)) continue;
      let q = doorPt(r.name, -0.75); if (!q || !inR(q[0], q[1], [r.x, r.z, r.w, r.d])) q = [r.x + r.w / 2, r.z + r.d / 2];
      const g = new THREE.Group(); g.add(new THREE.Mesh(bGeo, bMat), new THREE.Mesh(bRing, ringMat));
      g.position.set(q[0] - cx, l * LEVEL, q[1] - cz); g.traverse(o => { o.userData.noAO = true; }); beacons.add(g);
      beaconList.push({name: r.name, x: q[0], z: q[1], g});
    }
  }
  // the radar: the floor round the figure, turned with the camera, the beacons pink
  const rcv = document.getElementById('wkRadar'), rx = rcv.getContext('2d'); let radarT = 0;
  function radar(now) {
    if (now && now < radarT) return; radarT = (now || 0) + 90;
    const S = rcv.width, c = S / 2, R0 = c - 8, k = R0 / 24, sy = Math.sin(st.yaw), cy = Math.cos(st.yaw), [px, pz] = st.p;
    const P = (x, z) => { const dx = x - px, dz = z - pz; return [c + (-cy * dx - sy * dz) * k, c - (sy * dx - cy * dz) * k]; };
    const box = (x, z, w, d, fill, stroke, lw) => { rx.beginPath(); [[x, z], [x + w, z], [x + w, z + d], [x, z + d]].forEach((q, i) => { const [a, b] = P(q[0], q[1]); if (i) rx.lineTo(a, b); else rx.moveTo(a, b); });
      rx.closePath(); if (fill) { rx.fillStyle = fill; rx.fill(); } if (stroke) { rx.strokeStyle = stroke; rx.lineWidth = lw || 1.5; rx.stroke(); } };
    rx.clearRect(0, 0, S, S); rx.save(); rx.beginPath(); rx.arc(c, c, R0, 0, 7); rx.fillStyle = 'rgba(20,8,40,.78)'; rx.fill(); rx.clip();
    if (st.l === 0) box(SITE[0], SITE[1], SITE[2] - SITE[0], SITE[3] - SITE[1], 'rgba(60,140,90,.18)');
    box(BUILDING[0], BUILDING[1], BUILDING[2], BUILDING[3], 'rgba(255,255,255,.06)', 'rgba(125,249,255,.75)', 3);
    if (st.l === 0 || st.l === 1) box(ANNEX[0], ANNEX[1], ANNEX[2], ANNEX[3], 'rgba(255,255,255,.06)', 'rgba(125,249,255,.75)', 3);
    for (const r of D.rooms) if ((r.level || 0) === st.l && r.w > 0 && r.kind !== 'skylight')
      box(r.x, r.z, r.w, r.d, found.has(r.name) ? 'rgba(45,212,191,.30)' : 'rgba(255,255,255,.10)', 'rgba(255,255,255,.32)', 1.5);
    for (const b of beaconList) if (!found.has(b.name)) { const [a, bb] = P(b.x, b.z);
      rx.beginPath(); rx.arc(a, bb, 7, 0, 7); rx.fillStyle = 'rgba(255,63,164,.35)'; rx.fill(); rx.beginPath(); rx.arc(a, bb, 4, 0, 7); rx.fillStyle = '#ff3fa4'; rx.fill(); }
    rx.restore();
    rx.beginPath(); rx.arc(c, c, R0, 0, 7); rx.lineWidth = 6; rx.strokeStyle = '#ff4fb0'; rx.stroke();
    // the figure, an arrow the way it faces
    const hx = Math.sin(st.head), hz = Math.cos(st.head), ax = -cy * hx - sy * hz, ay = -(sy * hx - cy * hz), L = Math.hypot(ax, ay) || 1, ux = ax / L, uy = ay / L;
    rx.beginPath(); rx.moveTo(c + ux * 15, c + uy * 15); rx.lineTo(c - ux * 9 - uy * 9, c - uy * 9 + ux * 9); rx.lineTo(c - ux * 4, c - uy * 4); rx.lineTo(c - ux * 9 + uy * 9, c - uy * 9 - ux * 9); rx.closePath();
    rx.fillStyle = '#fff'; rx.fill(); rx.lineWidth = 2.5; rx.strokeStyle = '#2e0854'; rx.stroke();
  }
  // the walls of floor l, in plan metres
  // 14 Dec (Shamroze: "gaming area, cafe, masjid ... boundary walls kyun aa rahi hain ... sab ek
  // hi khuli jagah"): the cafe floor is one open roof terrace -- its open places' own walls do not
  // stop the walk (the mosque, pantry, inverter room and ablution keep theirs, and their doors)
  const OPEN2 = new Set(['Gaming Area', 'Prompt Cafe', 'Prompt Cafe Gate', 'Cafe Hand Washing', 'Cafe Shoe Rack']);
  function floorSegs(l) {
    const out = [], v = new THREE.Vector3(), put = (m, x1, z1, x2, z2, solid, top) => {
      v.set(x1, 0, z1).applyMatrix4(m); const a = v.x + cx, b = v.z + cz; v.set(x2, 0, z2).applyMatrix4(m); out.push([a, b, v.x + cx, v.z + cz, solid, top]); };
    for (const r of D.rooms) { const w = roomWalls[r.name]; if ((r.level || 0) !== l || !w || (l === 2 && OPEN2.has(r.name))) continue;
      const g = groups[r.name]; g.updateMatrix(); for (const s of w.segs) put(g.matrix, s[0], s[1], s[2], s[3], s[4], s[5]); }
    for (const s of structSegs) if (s.l === l) { s.o.updateMatrix(); put(s.o.matrix, s.a, WT / 2, s.b, WT / 2, 1, s.top); }
    if (l === 0) for (const s of HS_WALLS) out.push([s[0], s[1], s[2], s[3], 1, H]);     // the H Stairs' sides: in only at the foot
    if (l === 1) for (const s of CAFE_WALLS) out.push([s[0], s[1], s[2], s[3], 1, H]);   // the Cafe Stairs' too
    if (l === -1) { const {xw, zw} = B_FX, xl = B_FX.x0 - 0.05, zn = BSTAIR[1];       // the fire door's wall at the flight's foot, its lobby
      out.push([xw, zn, xw, zw, 1, H], [xl, zn, xw, zn, 1, H], [xl, zn, xl, zw, 1, H], [BASE[0], zn, xl, zn, 1, H]); }
    if (l === 1 || l === 2) { const [x, z, w, d] = ATRIUM; out.push([x, z, x + w, z, 0, 1], [x + w, z, x + w, z + d, 0, 1], [x + w, z + d, x, z + d, 0, 1], [x, z + d, x, z, 0, 1]); }
    // [x1, z1, x2, z2, its box (4), solid, its top over the floor]
    return out.map(s => s.slice(0, 4).concat([Math.min(s[0], s[2]) - 0.5, Math.max(s[0], s[2]) + 0.5, Math.min(s[1], s[3]) - 0.5, Math.max(s[1], s[3]) + 0.5, s[4] ? 1 : 0, s[5] || H]));
  }
  // pushed out of every wall within the figure's radius
  function resolve(x, z) {
    for (let it = 0; it < 3; it++) for (const s of st.segs) {
      if (x < s[4] || x > s[5] || z < s[6] || z > s[7]) continue;
      const ux = s[2] - s[0], uz = s[3] - s[1], L2 = ux * ux + uz * uz || 1e-9, t = Math.max(0, Math.min(1, ((x - s[0]) * ux + (z - s[1]) * uz) / L2));
      const qx = x - (s[0] + ux * t), qz = z - (s[1] + uz * t), d = Math.hypot(qx, qz);
      if (d < RAD) { if (d > 1e-6) { x += qx / d * (RAD - d); z += qz / d * (RAD - d); } else { x += -uz / Math.sqrt(L2) * RAD; z += ux / Math.sqrt(L2) * RAD; } }
    }
    return [x, z];
  }
  function move(dx, dz) {
    const [x, z] = st.p;
    for (const [mx, mz] of [[dx, dz], [dx, 0], [0, dz]]) { const p = resolve(x + mx, z + mz);
      if (walkable(st.l, p[0], p[1]) && Math.hypot(p[0] - x, p[1] - z) < 0.6) { st.p = p; if (st.l === 0 && !st.climb) st.y = westY(p[0], p[1]); return true; } }
    return false;
  }
  // the camera comes in front of a solid wall that would hide the figure
  // (glass is seen through; a wall's top is H, the line of sight may pass over it)
  function camRoom(c, pitch) {
    // 13 Dec (Shamroze: "stairs broken h hang hojati"): on a flight the stair's walls pulled the
    // camera into the figure's back -- a screen of jacket or plaster that looked frozen. On a
    // flight the camera keeps its distance and the walls in the way are cut away (cutaway)
    if (st.climb) return st.dist;
    const s0 = Math.sin(pitch), ox = MX * Math.sin(st.yaw) * c * st.dist, oz = Math.cos(st.yaw) * c * st.dist, [px, pz] = st.p;
    let best = 1;
    for (const s of st.segs) {
      if (!s[8] || Math.max(px, px + ox) < s[4] || Math.min(px, px + ox) > s[5] || Math.max(pz, pz + oz) < s[6] || Math.min(pz, pz + oz) > s[7]) continue;
      const ex = s[2] - s[0], ez = s[3] - s[1], den = ox * ez - oz * ex; if (Math.abs(den) < 1e-9) continue;
      const t = ((s[0] - px) * ez - (s[1] - pz) * ex) / den, u = ((s[0] - px) * oz - (s[1] - pz) * ox) / den;
      // hidden: the line from the camera to the figure's chest passes under this wall's top
      if (t > 0.02 && t < best && u >= 0 && u <= 1 && 1.1 + (0.2 + s0 * st.dist) * t < s[9]) best = t;
    }
    return best < 1 ? Math.max(1.4, st.dist * best - 0.3) : st.dist;
  }
  function nearFit() { const n = Math.min(0.3, Math.max(0.1, st.dist / 110)); if (Math.abs(cam.near - n) > 0.01) { cam.near = n; cam.updateProjectionMatrix(); } }
  // the camera glides after the figure (a little ahead of where it goes); straight there with no dt
  function placeCam(dt) {
    const snap = dt == null || !st.cf, kf = snap ? 1 : 1 - Math.exp(-dt * 9), ka = snap ? 1 : 1 - Math.exp(-dt * 12);
    // (13 Dec) on a flight the close view looks down over the stair's walls, not into them
    const pt = st.climb && st.mode === 'close' ? Math.max(st.pitch, 0.85) : st.pitch;
    st.cp = snap || st.cp == null ? pt : st.cp + (pt - st.cp) * ka;
    const c = Math.cos(st.cp), want = camRoom(c, st.cp);
    // in at once before a wall, out (or a zoom) gently
    st.cd = snap || st.cd == null || (want < st.dist - 0.01 && want < st.cd) ? want : st.cd + (want - st.cd) * ka;
    const close = st.mode === 'close', tx = MX * (st.p[0] + st.ahead[0] - cx), ty = st.l * LEVEL + (st.y || 0) + (close ? 1.3 : 0.8), tz = st.p[1] + st.ahead[1] - cz;
    if (snap) st.cf = [tx, ty, tz]; else { st.cf[0] += (tx - st.cf[0]) * kf; st.cf[1] += (ty - st.cf[1]) * kf; st.cf[2] += (tz - st.cf[2]) * kf; }
    if (Math.abs(cam.fov - st.fov) > 0.05) { cam.fov = snap ? st.fov : cam.fov + (st.fov - cam.fov) * ka * 0.5; cam.updateProjectionMatrix(); }
    st.cam = Math.abs(tx - st.cf[0]) + Math.abs(ty - st.cf[1]) + Math.abs(tz - st.cf[2]) + Math.abs(st.cp - pt) + Math.abs(st.cd - want) + Math.abs(cam.fov - st.fov) > 0.004;
    // (11 Dec night) the close view over the right shoulder, the person a little left of the middle, as a
    // third-person game frames its lead (less on a narrow phone screen)
    const so = close ? 0.4 * Math.min(1, cam.aspect) * Math.min(1, st.cd / CLOSE.dist) : 0, rx = Math.cos(st.yaw) * so, rz = -Math.sin(st.yaw) * so;
    cam.position.set(st.cf[0] + rx + Math.sin(st.yaw) * c * st.cd, st.cf[1] + Math.sin(st.cp) * st.cd, st.cf[2] + rz + Math.cos(st.yaw) * c * st.cd);
    cam.lookAt(st.cf[0] + rx, st.cf[1] + 0.5, st.cf[2] + rz);
  }
  // a tall thing between the camera and the figure (a tree's crown) fades while it is in the way
  const _ray = new THREE.Ray(), _bx = new THREE.Box3(), _hp = new THREE.Vector3(), _fp = new THREE.Vector3();
  let tall = [], fadeT = 0; const seen = new WeakMap();
  function unfade() { for (const t of tall) t.o.material = t.mat; tall = []; st.fading = false; }
  function findTall(l) {
    unfade(); root.updateMatrixWorld(true); const y0 = l * LEVEL;
    for (const r of D.rooms) { const g = groups[r.name]; if (!g || !g.visible) continue;
      g.traverse(o => { if (!o.isMesh || !o.visible || Array.isArray(o.material) || o.material.transparent) return; _bx.setFromObject(o);
        if (_bx.max.y > y0 + 3.0 && _bx.min.y > y0 + 1.0 && _bx.max.y - _bx.min.y < 12) tall.push({o, mat: o.material, box: _bx.clone(), a: 1, want: 1}); }); }
    // their see-through look made ready now (under the loading card), not at the first crown in the way
    // (24 Dec: beside the page, with the rest that is new (allReady); each kept with its piece, not made again a floor change)
    for (const t of tall) { const k = seen.get(t.o); if (k && k.of === t.mat) t.fm = k.fm; else { t.fm = t.mat.clone(); t.fm.transparent = true; t.fm.depthWrite = false; seen.set(t.o, {of: t.mat, fm: t.fm}); more.push(Object.create(t.o, {material: {value: t.fm}})); } }
  }
  function fadeCheck(now, dt) {
    if (tall.length && now > fadeT) { fadeT = now + 100;
      _fp.set(MX * (st.p[0] - cx), st.l * LEVEL + 1.0, st.p[1] - cz);
      _ray.origin.copy(cam.position); _ray.direction.copy(_fp).sub(cam.position); const far = _ray.direction.length() - 0.3; _ray.direction.normalize();
      for (const t of tall) t.want = _ray.intersectBox(t.box, _hp) && _hp.distanceTo(cam.position) < far ? 0.22 : 1; }
    st.fading = false;
    const k = 1 - Math.exp(-dt * 10);
    for (const t of tall) {
      if (Math.abs(t.a - t.want) < 0.01) continue;
      t.a += (t.want - t.a) * k; if (Math.abs(t.a - t.want) < 0.01) t.a = t.want; else st.fading = true;
      if (t.a > 0.995) t.o.material = t.mat; else { t.o.material = t.fm; t.fm.opacity = t.a; }
    }
  }
  // the sun's shadow box round the figure (a big one: it is moved only when the figure stands)
  function fitSun() { st.fitAt = st.p.slice(); sunFit(MX * (st.p[0] - cx), st.l * LEVEL, st.p[1] - cz, 34, true); invalidate(250); }
  function nearRoom() {
    let best = null, ba = 1e9;
    for (const r of D.rooms) if ((r.level || 0) === st.l && r.w > 0 && inR(st.p[0], st.p[1], [r.x, r.z, r.w, r.d]) && r.w * r.d < ba) { best = r; ba = r.w * r.d; }
    return best;
  }
  // a place's name as the figure walks in; a place still to find is found
  let zoneLast = null, zoneT = 0;
  function here(now) {
    const r = nearRoom(), n = r ? r.name : null;
    if (n === st.nearName) return;
    st.nearName = n; st.near = n ? short(n) : null; label();
    if (!n) return;
    if (GOALS.has(n) && !found.has(n)) {
      found.add(n); saveFound(); counter(); const b = beaconList.find(x => x.name === n); if (b) b.g.visible = false; radarT = 0;
      popup(short(n), found.size >= GOAL.length ? 'Every place found! ' + found.size + ' of ' + GOAL.length : 'New place found · ' + found.size + ' of ' + GOAL.length, true);
    } else if (n !== zoneLast || now > zoneT) popup(short(n), floorTitle(st.l));
    zoneLast = n; zoneT = now + 8000;
  }
  // in front of a place's door, facing in (just inside, if outside is no floor: the Commons over the garden)
  function doorSpot(name) {
    const r = rooms[name], w = roomWalls[name]; if (!r || !w || !w.door) return null;
    const g = groups[name]; g.updateMatrix(); const l = r.level || 0, v = new THREE.Vector3();
    const n = new THREE.Vector3(w.door.n[0], 0, w.door.n[1]).transformDirection(g.matrix), yaw = Math.atan2(MX * n.x, n.z);
    // not inside the next place either (a narrow lane)
    const other = (x, z) => D.rooms.some(o => o.name !== name && (o.level || 0) === l && roomWalls[o.name] && roomWalls[o.name].door && inR(x, z, [o.x, o.z, o.w, o.d], 0.05));
    // outside the door; else just inside it (its door gives onto another place's wall)
    for (const k of [1.9, 1.4, 1.0, 0.7, -1.4, -1.0]) {
      v.set(w.door.p[0] + w.door.n[0] * k, 0, w.door.p[1] + w.door.n[1] * k).applyMatrix4(g.matrix);
      if (walkable(l, v.x + cx, v.z + cz) && !other(v.x + cx, v.z + cz)) return {p: [v.x + cx, v.z + cz], yaw};
    }
    return null;
  }
  // where a floor is opened: the way in on the ground, else before its biggest place's door
  function bestSpot(l) {
    if (l === 0) return {p: SPAWN[0], yaw: Math.PI};
    // 15 Dec (Shamroze: "JB cafe click kren to start cafe se hona chayye masjid se nai, like entry se"):
    // a floor's tab opens it at its way in -- the cafe floor at the Prompt Cafe's gate, the others at
    // the top or the foot of their stair -- not at its biggest place's door (the cafe floor opened at
    // the Mosque)
    if (l === 2) { const s = doorSpot('Prompt Cafe Gate') || doorSpot('Prompt Cafe'); if (s) return s; if (CSR) return {p: CAFE_AT, yaw: -Math.PI / 2}; }
    if (l === 1 && HS) return {p: HS_UP_AT, yaw: Math.PI / 2};
    if (l === -1) return {p: [BSTAIR[0] - 0.45, BSTAIR[1] - 0.6], yaw: -Math.PI / 2};      // (off the landing, clear of the fire door's wall)
    const rs = D.rooms.filter(r => (r.level || 0) === l && !SIGN_SKIP.has(r.kind) && r.w * r.d < 150).sort((a, b) => b.w * b.d - a.w * a.d);
    for (const r of rs) { const s = doorSpot(r.name); if (s) return s; }
    return {p: SPAWN[l], yaw: st.yaw};
  }
  let pre = null, preT = 0;
  function go(l, p, yaw, turn) {
    st.climb = null; st.y = 0; st.v = [0, 0]; st.as = 0;
    st.l = l;
    if (view !== 'floor:' + l) show('floor:' + l); else { buildVisible(); bakeVisible(); }
    st.segs = floorSegs(l);
    if (!p) { const s = bestSpot(l); p = s.p; yaw = s.yaw; }
    st.p = resolve(p[0], p[1]);
    if (yaw != null) { st.yaw = yaw + (turn || 0); st.head = Math.atan2(MX * -Math.sin(yaw), -Math.cos(yaw)); }
    cam.far = 260; cam.updateProjectionMatrix(); nearFit(); scene.background = l >= 0 ? SKY : st.bg;
    fig.visible = true; st.cool = performance.now() + 1200; st.cf = null; st.ahead = [0, 0]; st.aim = [0, 0]; pre = null;
    const r = nearRoom(); st.nearName = r ? r.name : null; st.near = r ? short(r.name) : null; label(); zoneLast = st.nearName; zoneT = performance.now() + 8000;
    // opened inside a place still to find: found
    const fresh = r && GOALS.has(r.name) && !found.has(r.name); if (fresh) { found.add(r.name); saveFound(); counter(); }
    placeBeacons(l); pose(0); placeCam(); findTall(l); fadeT = 0; fadeCheck(performance.now(), 1); fitSun(); cutaway(); st.shadowLater = false; R.shadowMap.needsUpdate = true; radarT = 0; radar(); invalidate(900);
    popup(floorTitle(l), fresh ? st.near + ' · new place found · ' + found.size + ' of ' + GOAL.length : st.near || '', fresh);
  }
  // the loading card while a floor (or a far place) is made ready: one at a time
  // a floor's places built one step at a time, the page free between them (a walk opened before the floor behind
  // it was filled in stood in empty rooms)
  // (24 Dec) a phone lets the floor behind go before it makes the next (the last picture stays on screen meanwhile)
  function leaving(l) { for (const r of D.rooms) if ((r.level || 0) !== l) groups[r.name].visible = false; J.walk = true; drawSet(); letGo(); }
  st.make = floorReady;             // (a game's floor is made the same way, a place at a time: static/games/shell.js)
  async function floorReady(l) {
    const rest = () => new Promise(r => setTimeout(r, 0));
    for (const r of D.rooms) { const n = r.name; if ((r.level || 0) !== l) continue;
      try { if (!built[n]) { buildRoom(r); await rest(); }
        if (!baked[n]) { baked[n] = 1; groups[n].updateMatrixWorld(true); bakeAO(local(r), groups[n]); await rest(); }
        if (!compacted[n]) { compactRoom(n); await rest(); } } catch (e) {} }
  }
  function later(title, fn, sub, l) {
    if (st.busy) return; st.busy = true; st.hold = true;      // (the last picture stays until everything new is ready)
    load.children[1].textContent = title; load.children[2].textContent = sub || 'loading…'; load.classList.add('on'); invalidate(200);
    requestAnimationFrame(() => setTimeout(async () => {
      try { if (l != null) { if (phone && st.l !== l) leaving(l); await floorReady(l); } if (st.on) fn(); if (phone) await Promise.race([surfNeed(shownTops()), new Promise(r => setTimeout(r, 5000))]); if (st.on) await allReady(8000); } catch (e) { console.warn('walk', e); }
      st.hold = false; invalidate(900); st.busy = false; setTimeout(() => load.classList.remove('on'), 90);
    }, 30));
  }
  function floor(l) {
    if (l === st.l || !WALK_LEVELS.includes(l)) return;
    later(floorTitle(l), () => go(l, null), null, l);
  }
  // ▲ ▼: straight up or down where you stand when that floor has floor there
  function stepFloor(dir) {
    const i = WALK_LEVELS.indexOf(st.l) + dir;
    if (i < 0 || i >= WALK_LEVELS.length) return;
    const l = WALK_LEVELS[i], keep = walkable(l, st.p[0], st.p[1]) && inR(st.p[0], st.p[1], BUILDING, 0.3);
    // 14 Dec (Shamroze: "enter basement it takes us weird place and started walking itself"): the
    // buttons are a quick way to the next floor -- the figure stands at that floor's end of the
    // stair, facing away from it, and walks only when you walk it (walking into a stair climbs it)
    if (st.climb) return;
    if (HS && st.l === 0 && l === 1) { later(floorTitle(1), () => go(1, HS_UP_AT, Math.PI / 2), null, 1); return; }
    if (HS && st.l === 1 && l === 0) { later(floorTitle(0), () => go(0, HS_OUT, 0), null, 0); return; }
    if (CSR && st.l === 1 && l === 2) { later(floorTitle(2), () => go(2, CAFE_AT, -Math.PI / 2), null, 2); return; }
    if (CSR && st.l === 2 && l === 1) { later(floorTitle(1), () => go(1, CAFE_IN, Math.PI), null, 1); return; }
    if (l === 2 && CSR) { later(floorTitle(2), () => go(2, CAFE_AT, -Math.PI / 2), null, 2); return; }
    if (st.l === 0 && l === -1) { later(floorTitle(-1), () => go(-1, [BXB - 0.9, BZ], -Math.PI / 2), null, -1); return; }
    if (st.l === -1 && l === 0) { later(floorTitle(0), () => go(0, [BXT + 0.6, BSTAIR[1] - 0.4], 0), null, 0); return; }
    later(floorTitle(l), () => go(l, keep ? st.p : null), dir > 0 ? 'going up…' : 'going down…', l);
  }
  function toRoom(name) {
    const r = rooms[name]; if (!r) return;
    later(short(name), () => {
      const l = r.level || 0;
      if (view !== 'floor:' + l) { st.l = l; show('floor:' + l); }
      try { buildRoom(r); } catch (e) {}
      const s = doorSpot(name);
      // a look at the door and its sign, from the side no column or tree stands in
      if (s) { if (st.mode === 'close') st.pitch = 0.36; st.segs = floorSegs(l); st.p = s.p;
        const turn = [0.38, -0.38, 0.75, -0.75, 0].find(t => { st.yaw = s.yaw + t; return camRoom(Math.cos(st.pitch), st.pitch) >= st.dist - 0.01; });
        go(l, s.p, s.yaw, turn == null ? 0.38 : turn); }
      else go(l, [r.x + r.w / 2, r.z + r.d / 2]);
      popup(short(name), floorTitle(l));
    }, 'on the way…', r.level || 0);
  }
  // (a tall phone screen sees little to the sides: from a little higher)
  const overDist = () => OVER.dist / Math.sqrt(Math.max(0.6, Math.min(1, wrap.clientWidth / Math.max(1, wrap.clientHeight))));
  function camMode(m) {
    st.mode = m || (st.mode === 'over' ? 'close' : 'over'); const c = st.mode === 'over' ? OVER : CLOSE;
    st.pitch = c.pitch; st.dist = st.mode === 'over' ? overDist() : c.dist; nearFit(); st.cam = true; camBtn.classList.toggle('on', st.mode === 'close'); marks(); invalidate(400);
  }
  // (11 Dec, Shamroze: "GTA wali look") close behind the person: no neon ring, arrow or backpack --
  // just the person; from above they stay, to find the figure
  function marks() { const over = st.mode !== 'close'; ring.visible = chev.visible = over; bag0.visible = over || !(HUM.w && (HUM.w.walker_body || SK)); }
  // 11 Dec (Shamroze: "3D की जो वॉक है ... अजीब लग रहा है ... बहुत अच्छा स्मूथ कर देना"): a walk
  // cycle from the speed the figure really makes -- the stride longer and the legs quicker as it
  // speeds up (feet do not slide), the knee bending on the leg that swings through, the body
  // dipping as the legs part (so the foot it stands on stays on the floor), arms swinging with
  // the elbows a little bent, and a run leaning in with its elbows up
  //
  // 11 Dec night (Shamroze: "3d me walk thori ajeb kr raha tha character usko mazeed pyara krna chahiye
  // ... sb kch or real"): the walk is people's own -- the thigh and the knee through a step as gait
  // studies measure them (heel down, weight on, toe off, swing), not a sine; the feet planted: the legs
  // keep pace with the foot on the floor, which stays where it was put, rolling heel to toe, while the
  // body goes over it; the body as high as the legs hold it (a walk's double dip); an everyday pace
  // (1.75 m/s; Shift runs); the arms swing less and more behind than in front, close to the body, the
  // elbow bending as the hand comes forward; a little sway over the standing foot and a turn of the
  // shoulders; a lean with the pace, into a turn, forward when setting off; stopping finishes the step
  const D2R = Math.PI / 180;
  const gaitCurve = a => c => { const n = a.length, x = (((c % 1) + 1) % 1) * n, i = Math.floor(x) % n, f = x - Math.floor(x),
      p0 = a[(i + n - 1) % n], p1 = a[i], p2 = a[(i + 1) % n], p3 = a[(i + 2) % n];
    return D2R * 0.5 * (2 * p1 + (p2 - p0) * f + (2 * p0 - 5 * p1 + 4 * p2 - p3) * f * f + (3 * p1 - p0 - 3 * p2 + p3) * f * f * f); };
  // (11 Dec night, "bht hi ziada real") the walk is a real person's: a motion-capture walk (CMU Graphics Lab
  // Motion Capture Database, subject 35 take 01, free for any use; 1.29 m/s, 107 steps a minute, 0.73 m a
  // step), its four strides averaged, a twentieth of a stride at a time from the heel's landing: the thigh
  // (degrees ahead of upright), the knee's bend, the upper arm (ahead of upright), the elbow's bend and the
  // foot's pitch (toe up, 0 flat on the floor)
  const GWT = gaitCurve([29.2, 29.7, 28.7, 26.2, 21.5, 16.7, 12.5, 8.2, 2.5, -4.4, -9.5, -11.9, -9.8, -2.2, 8.7, 18.2, 26.2, 31.8, 33.8, 31.8]),
    GWK = gaitCurve([13.5, 20.7, 26.0, 30.3, 30.5, 30.0, 30.1, 29.8, 26.8, 21.8, 20.1, 24.4, 35.4, 51.1, 66.6, 73.3, 72.0, 63.7, 48.2, 27.1]),
    GWA = gaitCurve([-8.7, -8.9, -8.1, -7.3, -6.1, -4.4, -2.9, -1.4, 0.1, 1.9, 3.2, 3.6, 3.0, 1.1, 0, -1.1, -2.8, -4.8, -6.8, -7.9]),
    GWE = gaitCurve([26.6, 25.2, 23.0, 22.7, 22.5, 23.3, 25.4, 28.5, 31.2, 32.6, 33.2, 32.9, 31.9, 31.5, 30.3, 29.0, 28.9, 29.4, 29.7, 28.3]),
    GFP = gaitCurve([28.5, 20.0, 7.6, 3.2, 0.9, 0.0, -0.8, -1.3, -2.0, -3.5, -7.0, -15.8, -35.3, -58.5, -69.7, -56.8, -39.4, -20.6, -3.9, 13.1]);
  const GRT = gaitCurve([24, 14, 1, -14, -22, -12, 14, 40, 49, 38]), GRK = gaitCurve([22, 38, 32, 18, 24, 58, 92, 100, 70, 32]);
  const runOf = sp => Math.min(1, Math.max(0, (sp - 2.2) / 1.2));
  const stepNom = v => { const w = runOf(v); return (1 - w) * (0.42 + 0.24 * v) + w * (0.75 + 0.19 * v); };   // m a step
  const rotX = (a, p) => [p[0] * Math.cos(a) - p[1] * Math.sin(a), p[0] * Math.sin(a) + p[1] * Math.cos(a)];
  function angles(ph, v, a) {           // [thigh, knee, ankle] of the left and the right leg, a = 0 standing .. 1
    const w = runOf(v), g = Math.min(1.15, 0.35 + 0.5 * v), kg = Math.min(1, 0.45 + 0.55 * g), c = ph / (2 * Math.PI);
    return [0, 0.5].map(o => { const t = a * ((1 - w) * g * GWT(c + o) + w * GRT(c + o)), k = kneeL ? a * ((1 - w) * kg * GWK(c + o) + w * GRK(c + o)) : 0;
      // the ankle turns the foot to the captured pitch (flat through the stance, off the toes, toe up to land); a run keeps it stiff
      return [t, k, ankleL ? (1 - w) * (t - k - a * GFP(c + o)) : 0]; }); }
  function feet(t, k, lean, q) {        // a leg's heel and toe ([y, z]) for its thigh, knee, ankle and the body's lean
    const h = rotX(lean, [LEGM.hip, 0]), kn = rotX(-t, LEGM.knee), an = rotX(k - t, LEGM.ankle), he = rotX(k - t + (q || 0), LEGM.heel), to = rotX(k - t + (q || 0), LEGM.toe);
    return [[h[0] + kn[0] + an[0] + he[0], h[1] + kn[1] + an[1] + he[1]], [h[0] + kn[0] + an[0] + to[0], h[1] + kn[1] + an[1] + to[1]]]; }
  function contactRate(ph, v, a, lean) { // how far back the point on the floor goes for a unit of phase
    if (SK) { const i = Math.floor((((ph / (2 * Math.PI)) % 1 + 1) % 1) * SK.n) % SK.n;
      return skAmp(a, v) * SK.rate[i] / (2 * Math.PI); }     // (the rate of the stretch it is in: the floor goes back evenly between two samples)
    const e = 0.02, A0 = angles(ph, v, a), A1 = angles(ph + e, v, a); let lo = Infinity, li = 0, lj = 0;
    A0.forEach(([t, k, q], i) => feet(t, k, lean, q).forEach((p, j) => { if (p[0] < lo) { lo = p[0]; li = i; lj = j; } }));
    return (feet(...A0[li].slice(0, 2), lean, A0[li][2])[lj][1] - feet(...A1[li].slice(0, 2), lean, A1[li][2])[lj][1]) / e; }
  function advance(d, dt) {             // the legs keep pace with the ground really covered (d m in dt s)
    const v = G.v, w = runOf(v), nom = d / stepNom(v) * Math.PI; let dp = nom;
    if (w < 1 && amp > 0.25 && d > 0) { const r = contactRate(G.ph, v, amp, G.lean); if (r > 0.01) dp = (1 - w) * Math.min(1.6 * nom, Math.max(0.6 * nom, d / r)) + w * nom; }
    G.ph = (G.ph + dp) % (2 * Math.PI); if (dt > 0) G.dps += (dp / dt - G.dps) * Math.min(1, dt * 12);
  }
  function lean(dt, accel, turn) {      // forward with the pace and when setting off, into a turn
    const w = runOf(G.v), k = 1 - Math.exp(-dt * 5);
    G.lean += (amp * ((1 - w) * 0.022 + w * 0.15) + Math.max(-0.05, Math.min(0.07, accel * 0.03)) - G.lean) * k;
    G.bank += (Math.max(-0.15, Math.min(0.15, -turn * G.v * 0.045)) - G.bank) * k;
  }
  function pose(a) {
    if (SK) { poseSkin(a); fig.position.set(st.p[0] - cx, st.l * LEVEL + (st.y || 0), st.p[1] - cz); fig.rotation.y = st.head; shadowFall(); return; }
    const v = G.v, w = runOf(v), A = angles(G.ph, v, a), L = G.lean, c = G.ph / (2 * Math.PI), sL = Math.sign(legL.position.x) || 1;
    // the body as high as the lower foot lets it (a run's flight lifts it a little)
    if (G.y0 == null) { const r = feet(0, 0, 0); G.y0 = Math.min(r[0][0], r[1][0]); }
    let lo = Infinity; for (const [t, k, q] of A) for (const p of feet(t, k, L, q)) lo = Math.min(lo, p[0]);
    rig.position.y = G.y0 - lo + w * a * 0.05 * Math.max(0, Math.sin(4 * Math.PI * (c - 0.3)));
    legL.rotation.x = -(A[0][0] + L); legR.rotation.x = -(A[1][0] + L);
    if (kneeL) { kneeL.rotation.x = A[0][1]; kneeR.rotation.x = A[1][1]; }
    if (ankleL) { ankleL.rotation.x = A[0][2]; ankleR.rotation.x = A[1][2]; }
    // the arms: the left back as the left heel lands, forward as the right one does (the capture's swing and bend)
    const g = Math.min(1.15, 0.35 + 0.5 * v), sA = Math.sign(armL.position.x) || 1;
    [[armL, elbowL, 0], [armR, elbowR, 0.5]].forEach(([arm, el, o], i) => {
      const cc = Math.cos(2 * Math.PI * (c + o - 0.04)), fw = (1 - cc) / 2;
      arm.rotation.x = -a * ((1 - w) * g * GWA(c + o) + w * D2R * (-8 - 24 * cc));
      // (11 Dec night) the arms hang close to the body, a little bent, not held out as the file's pose has them
      arm.rotation.z = (i ? 1 : -1) * sA * (0.1 + a * (0.035 - 0.01 * w + 0.025 * fw * (1 - w)));
      if (el) { el.rotation.x = -(D2R * 12 * (1 - a) + a * ((1 - w) * GWE(c + o) + w * D2R * (55 + 14 * fw))); el.rotation.z = (i ? 1 : -1) * sA * a * 0.08; } });
    // over the standing foot a little, the shoulders turning with the arms (a confident walk's roll: chest up,
    // a fuller turn and sway); the leans
    rig.position.x = sL * 0.02 * a * (1 - w) * Math.sin(2 * Math.PI * c);
    rig.rotation.set(L, sL * (0.055 - 0.02 * w) * a * Math.cos(2 * Math.PI * (c - 0.04)), -sL * 0.03 * a * (1 - w) * Math.sin(2 * Math.PI * c) + G.bank);
    // standing still a while: the weight goes slowly from foot to foot (the feet stay put) and the chest
    // rises and falls with the breath
    const iw = G.iw, sw = iw * 0.016 * Math.sin(2 * Math.PI * G.it / 7.5), br = Math.sin(2 * Math.PI * G.it / 4.2);
    rig.position.x += sw; legL.rotation.z = legR.rotation.z = -sw / LEGM.hip;
    rig.scale.y = 1 + iw * 0.0025 * br; armL.rotation.z += -sA * iw * 0.012 * (1 + br); armR.rotation.z += sA * iw * 0.012 * (1 + br);
    fig.position.set(st.p[0] - cx, st.l * LEVEL + (st.y || 0), st.p[1] - cz); fig.rotation.y = st.head;
  }
  // a flight walked in sight: the figure goes along pts ([x, z, y]) at a stair's
  // pace, the camera after it, no keys taken; then done()
  // 14 Dec (Shamroze: "walk in banda khud chal ke jaye ... started walking itself"): a stair is
  // walked by you, not played -- the figure goes along it only while you push (forward along the
  // flight, back down it if you push the other way), stands on the tread when you let go, and steps
  // off at either end: the far end opens the next floor, the near end leaves it where it was
  function climb(pts, done, back) {
    const cum = [0]; for (let i = 1; i < pts.length; i++) cum.push(cum[i - 1] + Math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1], pts[i][2] - pts[i - 1][2]));
    st.climb = {pts, cum, t: 0, v: 0, dir: 1, done, back}; st.p = [pts[0][0], pts[0][1]]; st.y = pts[0][2]; st.ahead = [0, 0]; st.aim = [0, 0]; invalidate(200);
  }
  function climbStep(dt) {
    const c = st.climb, P = c.pts, T = c.cum[c.cum.length - 1];
    let i = 0; while (i < P.length - 2 && c.cum[i + 1] <= c.t) i++;
    const a = P[i], b = P[i + 1] || a;
    const k = st.keys; let f = -st.joy[1], s = st.joy[0];
    if (k.KeyW || k.ArrowUp) f += 1; if (k.KeyS || k.ArrowDown) f -= 1; if (k.KeyD || k.ArrowRight) s += 1; if (k.KeyA || k.ArrowLeft) s -= 1;
    const m = Math.hypot(f, s), run = k.ShiftLeft || k.ShiftRight;
    // forward (W, the stick pushed) goes on the way you came onto the stair -- round its landings
    // and turns too; back (S, the stick pulled) goes back the other way
    const want = m > 0.08 ? (f < -0.2 ? -c.dir : c.dir) : 0;
    // on the level (round to a stair's foot, a landing) a walk's pace; on the treads a stair's
    const flat = Math.abs(b[2] - a[2]) < 1e-3, V = (flat ? 2.3 : 1.7) * (run ? 1.5 : 1);
    c.v += (want * V - c.v) * (1 - Math.exp(-dt * (want ? 7 : 10)));
    if (!want && Math.abs(c.v) < 0.03) c.v = 0;
    const t0 = c.t; c.t = Math.max(0, Math.min(T, c.t + c.v * dt));
    let j = 0; while (j < P.length - 2 && c.cum[j + 1] <= c.t) j++;
    const A = P[j], B = P[j + 1] || A, L = c.cum[j + 1] - c.cum[j] || 1e-6, u = Math.min(1, Math.max(0, (c.t - c.cum[j]) / L));
    st.p = [A[0] + (B[0] - A[0]) * u, A[1] + (B[1] - A[1]) * u]; st.y = A[2] + (B[2] - A[2]) * u;
    const hx = (B[0] - A[0]) * (c.v < 0 ? -1 : 1), hz = (B[1] - A[1]) * (c.v < 0 ? -1 : 1);
    if (Math.abs(c.v) > 0.05 && Math.hypot(hx, hz) > 1e-3) { let d = Math.atan2(hx, hz) - st.head; d = Math.atan2(Math.sin(d), Math.cos(d)); st.head += d * Math.min(1, dt * 10); }
    // pushing on, the camera comes round behind as on the level
    if (want && f > 0.2 && performance.now() > st.lookT) { let dy = Math.atan2(-MX * Math.sin(st.head), -Math.cos(st.head)) - st.yaw; dy = Math.atan2(Math.sin(dy), Math.cos(dy)); st.yaw += dy * (1 - Math.exp(-dt * 1.5)); }
    const gone = Math.abs(c.t - t0), sp = dt > 0 ? gone / dt : 0;
    st.as = G.v = sp; amp = want || sp > 0.05 ? Math.min(1, amp + dt * 6) : Math.max(0, amp - dt * 3.2); advance(gone, dt); lean(dt, 0, 0);
    pose(amp); placeCam(dt); if (gone > 0 && ++cutN % 6 === 0) cutaway(); invalidate(160);
    // 13 Dec (Shamroze: "hang hojati"): the floor it is going to is built a little at a time
    // while it climbs, not all at once at the top (a phone froze there)
    { const t = performance.now(); if ((!pre || pre.length) && t > preT) { preT = t + (phone ? 300 : 150); prebuild(); } }    // (not every frame)
    if (c.t >= T - 1e-4 && c.v > 0) { st.climb = null; st.cool = performance.now() + 900; if (c.done) c.done(); }
    else if (c.t <= 1e-4 && c.v < 0) { st.climb = null; st.y = P[0][2]; st.cool = performance.now() + 1500; st.v = [0, 0]; if (c.back) c.back(); }
  }
  // up or down a flight: up is walked on this floor, then the floor above opens;
  // down opens the floor below at the flight's top and is walked down (back up: the floor above again)
  function upFlight(pts, l, at, yaw, title, after) {
    climb([[st.p[0], st.p[1], st.y || 0]].concat(pts), () => later(title, () => { st.y = 0; go(l, at, yaw); if (after) after(); }, 'up the stair…', l));
  }
  // 15 Dec (Shamroze: "Sb stairs ko apas me milado ... k Banda Uper nichey aram se asake"): a way
  // walked on the level the same way as a flight (only while you push), then the next thing --
  // the stairs joined: off the H Stairs on the first floor and still pushing, on to the Cafe Stairs'
  // foot and up; down the Cafe Stairs and still pushing, on to the H Stairs and down
  const pushing = () => !!(st.keys.KeyW || st.keys.ArrowUp || -st.joy[1] > 0.2 || Math.hypot(st.joy[0], st.joy[1]) > 0.35);
  function walkTo(pts, then) { climb(pts.map(q => [q[0], q[1], 0]), then); }
  function downFlight(pts, l, yaw, title, arrive) {
    const top = pts[0], from = st.l, back = st.p.slice(), byaw = st.yaw, ftitle = floorTitle(from);
    later(title, () => { go(l, [top[0], top[1]], yaw);
      // (the path runs bottom-to-top; the figure starts at its top end, going down: the bottom end
      // stands it on this floor, the top end takes it back to the floor it came from)
      climb(pts.slice().reverse(), () => later(ftitle, () => { st.y = 0; go(from, back, byaw); }, 'up the stair…', from), () => { st.y = 0; pose(0); placeCam(); if (arrive) arrive(); });
      const c = st.climb; c.t = c.cum[c.cum.length - 1]; c.dir = -1; st.p = [top[0], top[1]]; st.y = top[2]; }, 'down the stair…', l);
  }
  // the H Stairs from the foot to the first floor (seen from the lobby's side there:
  // from behind, the Cyber Security room's back wall stood between the camera and the figure)
  // the first floor's way between the two stairs: off the H Stairs' top, along the gap between the two
  // stairwells, to the Cafe Stairs' foot
  const XM = HS && CSR ? (CSR.x + CSR.w + HS.x) / 2 : 0;
  const hsToCafe = () => [HS_UP_AT, [XM, HS_UP_AT[1]], [XM, CAFE_IN[1]], CAFE_IN];
  function hsUp(lead) { upFlight((lead || []).concat(hsPath()), 1, HS_UP_AT, Math.PI / 2, floorTitle(1), () => {
    if (CSR && pushing()) { popup(floorTitle(1), 'keep walking: on up to the Cafe floor · let go to stay'); walkTo(hsToCafe(), () => cafeUp()); } }); }
  function hsDown() {         // the first floor down the H Stairs: off at the foot, into the lobby
    downFlight(hsPath().reverse().concat([[HS.x + 0.3, HS_OUT[1], 0], [HS_OUT[0], HS_OUT[1], 0]]), 0, 0, floorTitle(0));
  }
  // the H Stairs' top on the first floor (walk on heading down them)
  const HS_TOP1 = HS ? [HS_UP_AT[0] - 0.75, HS.z + HS.d - 0.1, 1.5, 0.85] : null;
  function cafeUp(lead) { upFlight((lead || []).concat(cafePath()), 2, CAFE_AT, -Math.PI / 2, floorTitle(2)); }   // the first floor up the Cafe Stairs
  // 13 Dec (Shamroze: "stairs p nai Chara jaraha"): only a strip at the foot started a
  // climb, and the stair's other open sides stopped the figure at an unseen line. Now
  // walking at a stair from any side it can be reached from (heading in, within 0.45 m)
  // starts it: the figure walks round to the foot by itself and climbs
  function towards(Rr, dx, dz, m = 0.45) {
    const [x, z] = st.p, qx = Math.min(Math.max(x, Rr[0]), Rr[0] + Rr[2]), qz = Math.min(Math.max(z, Rr[1]), Rr[1] + Rr[3]);
    const ex = qx - x, ez = qz - z, e = Math.hypot(ex, ez), L = Math.hypot(dx, dz);
    if (e > m || L < 1e-6) return false;
    return e < 1e-3 || (ex * dx + ez * dz) / (e * L) > 0.5;
  }
  const roundTo = (ox, oz) => [[ox, st.p[1], 0], [ox, oz, 0]];
  // the genset's black steel stair, the way up to the Commons (13 Dec, Shamroze: "us se common
  // ka raste nikalra h ... charhen uspe to Commons me land hon"): its foot is at the street end,
  // past the genset yard -- walking at it from the yard or the garden, the figure goes round
  // to the foot and up, and lands in the Commons
  const CS_RECT = [CS.x0, CS.foot, CS.w, CS.zt + 1.2 - CS.foot];
  function csUp(lead) { upFlight((lead || []).concat(CS_UP), 1, [ANNEX[0] + 0.7, CS.zt + 0.6], Math.PI / 2, 'Commons'); }
  function cafeDown() {
    downFlight(cafePath().reverse().concat([[CSR.x + CUP.xa, CAFE_IN[1], 0], [CAFE_IN[0], CAFE_IN[1], 0]]), 1, Math.PI, floorTitle(1), () => {
      if (HS && pushing()) { popup(floorTitle(1), 'keep walking: on down to the Ground floor · let go to stay'); walkTo(hsToCafe().reverse(), hsDown); } });
  }
  // 14 Dec (Shamroze: "haan, chalne wali"): the basement stair by the vending machine (BSTAIR,
  // basementStair) walked both ways: down from its landing at the washroom end, heading into it;
  // up from the basement walking at its flight from any side (round to its foot first)
  const BZ = BSTAIR[1] + BSTAIR[3] / 2, BXT = BSTAIR[0] + BSTAIR[2] - 0.15, BXB = BXT - (BSTAIR[2] - 0.3);
  const BS_BLOCK = [BXB, BSTAIR[1], BXT - BXB, BSTAIR[3]];
  const bsPath = () => [[BXB - 0.6, BZ, 0], [BXB, BZ, 0], [BXT, BZ, LEVEL], [BXT + 0.5, BZ, LEVEL]];   // y from the basement floor
  function bsDown() { downFlight(bsPath().reverse(), -1, -Math.PI / 2, floorTitle(-1)); }
  function bsUp(lead) { upFlight((lead || []).concat(bsPath()), 0, [BXT + 0.6, BSTAIR[1] - 0.4], 0, floorTitle(0)); }
  // 15 Dec (Shamroze: "basement stairs not working"; camera nvr4 ch24): the floating stair on the
  // orange brick wall -- the one the basement's camera sees, white slabs rising off the brick -- could
  // not be climbed. Walked at, the figure goes round to its foot and up its slabs; the ground floor
  // opens at the basement stair's landing by the vending machine
  const BK = BRK ? {x1: BRK.x + BRK.w - 0.6, x0: BRK.x + BRK.w - 0.6 - 11 * 0.27, z: BRK.z + BRK.d - 0.53} : null;
  const BK_RECT = BK ? [BK.x0 - 0.15, BK.z - 0.47, BK.x1 - BK.x0 + 0.3, 0.94] : null;
  const bkPath = () => { const out = [[BK.x1 + 0.45, BK.z, 0]]; for (let i = 0; i < 12; i++) out.push([BK.x1 - i * 0.27, BK.z, 0.2 * (i + 1)]);
    out.push([BK.x0 - 0.35, BK.z, 2.75]); return out; };
  function bkUp(lead) { upFlight((lead || []).concat(bkPath()), 0, [BXT + 0.6, BSTAIR[1] - 0.4], 0, floorTitle(0)); }
  // 14 Dec (Shamroze: "cafe exit area not working, exit gate me enter hi nai ho pa rahe"): the cafe
  // floor's fire-exit door (the Gaming Area's wall, CAFE_FS) walked through, along its landing and
  // down the black steel stair's two flights to the smoking garden -- and up it again; y from the ground
  const CF_X = CAFE_FS.x0 + CAFE_FS.w / 2, CF_RUN = (CAFE_FS.n - 1) * CAFE_FS.go, CF_MID = CAFE_FS.zt - CF_RUN - 1.0, CF_Z0 = CF_MID - CF_RUN;
  const CF_DOOR = [0.2, CAFE_FS.zt + 0.15, 1.1, 0.95], CF_FOOT = [CAFE_FS.x0, CF_Z0 - 0.35, CAFE_FS.w, 0.5], CF_IN = CAFE_FS.zt + 0.62;
  const cfStair = () => [[CF_X, CF_Z0 - 0.3, 0], [CF_X, CF_Z0, 0], [CF_X, CF_MID, LEVEL], [CF_X, CF_MID + 1.0, LEVEL], [CF_X, CAFE_FS.zt, 2 * LEVEL],
    [CF_X, CF_IN, 2 * LEVEL], [0.6, CF_IN, 2 * LEVEL], [1.5, CF_IN, 2 * LEVEL]];
  function cfDown() { downFlight(cfStair().reverse(), 0, 0, 'Fire exit · ' + floorTitle(0)); }
  function cfUp() { upFlight(cfStair(), 2, [1.8, CF_IN], Math.PI / 2, floorTitle(2)); }
  // 14 Dec (Shamroze: "basement ka emergency exit ... han bnao"; his video: the push-bar door at the
  // stair's foot, "H ke bahar back street pe"): through the door (B_FX), up the well's stair along
  // the building's back to the back street -- and down it again from the street
  // (15 Dec: the door straight ahead at the flight's foot, B_FX.xw -- walked at going west, through
  // it, across the lobby and out through the back wall)
  const PE_X = B_FX.x0 + B_FX.ow / 2, PE_Z = 42.7, [PE_X0, PE_X1] = B_LANE, PE_ZC = B_FX.zd + B_FX.dw / 2;
  const PE_ZONE = [B_FX.xw, B_FX.zd - 0.2, 0.9, B_FX.dw + 0.4], PE_TOP = [PE_X1 - 0.2, 41.4, 1.6, 2.6], PE = true;
  const peStair = () => [[B_FX.xw + 0.45, PE_ZC, 0], [PE_X, PE_ZC, 0], [PE_X, PE_Z, 0], [PE_X0, PE_Z, 0], [PE_X1, PE_Z, LEVEL], [PE_X1 + 1.2, PE_Z, LEVEL]];
  function peUp() { upFlight(peStair(), 0, [PE_X1 + 1.5, PE_Z], Math.PI / 2, 'Back street · ' + floorTitle(0)); }
  function peDown() { downFlight(peStair().reverse(), -1, -Math.PI / 2, floorTitle(-1)); }
  // standing: the sun's shadows catch up, and the floors above and below are built (a little at a time)
  function prebuild() {
    if (phone) { pre = []; return; }            // (24 Dec: the next floor is made ready under its loading card)
    if (!pre) { pre = [];
      for (const l of [st.l + 1, st.l - 1]) { if (!WALK_LEVELS.includes(l)) continue;
        pre.push(['piece', 'slab:' + l], ['piece', 'walls:' + l]); if (l >= 1) pre.push(['piece', 'ghost:' + l], ['piece', 'stilts:' + l]);
        for (const r of D.rooms) if ((r.level || 0) === l && !built[r.name]) pre.push(['room', r]); } }
    // 13 Dec (Shamroze: "hang horaha"): a place is built in one go and baked and joined in
    // the next, one of them a call -- together they froze a phone-slow frame 0.3-0.7 s
    const t0 = performance.now();
    while (pre.length && performance.now() - t0 < (phone ? 6 : 10)) {
      const [k, a] = pre.shift();
      try {
        if (k === 'piece') piece(a);
        else if (k === 'bake') { if (!baked[a.name]) { baked[a.name] = 1; groups[a.name].updateMatrixWorld(true); bakeAO(local(a), groups[a.name]); compactRoom(a.name); } break; }
        else if (!built[a.name]) { buildRoom(a); if (!baked[a.name]) pre.unshift(['bake', a]); break; }
      } catch (e) {}
    }
  }
  function settle(now) {
    if (st.fitAt && Math.hypot(st.p[0] - st.fitAt[0], st.p[1] - st.fitAt[1]) > 9) fitSun();
    if (st.shadowLater) { st.shadowLater = false; R.shadowMap.needsUpdate = true; invalidate(200); }
    if (st.idle > 1.2 && !st.busy && now > preT && (!pre || pre.length)) { preT = now + (phone ? 300 : 150); prebuild(); }
  }
  // a device that lags draws fewer pixels while walking (and more again when it can)
  const PR = phone ? 1 : Math.min(window.devicePixelRatio || 1, 1.25), PR_MIN = phone ? 0.75 : 0.85;
  function adapt(now, dt) {
    st.ema += (dt - st.ema) * 0.08;
    if (!st.adapt || now < st.adaptT) return;
    const pr = R.getPixelRatio();
    if (st.ema > 0.045 && pr > PR_MIN + 0.01) { R.setPixelRatio(Math.max(PR_MIN, pr - 0.15)); st.adaptT = now + 2500; }
    else if (st.ema < 0.02 && pr < PR - 0.01) { R.setPixelRatio(Math.min(PR, pr + 0.15)); st.adaptT = now + 4000; }
  }
  let amp = 0, cutN = 0;
  st.step = now => {
    const raw = (now - (st.last || now)) / 1000, dt = Math.min(0.1, raw); st.last = now;
    if (st.climb) { climbStep(dt); return; }
    const k = st.keys; let f = -st.joy[1], s = st.joy[0];
    if (k.KeyW || k.ArrowUp) f += 1; if (k.KeyS || k.ArrowDown) f -= 1; if (k.KeyD || k.ArrowRight) s += 1; if (k.KeyA || k.ArrowLeft) s -= 1;
    const m = Math.hypot(f, s), stick = Math.hypot(st.joy[0], st.joy[1]) > 0.05, run = k.ShiftLeft || k.ShiftRight || (stick && m > 0.92);
    let moved = false, breath = false;
    st.moving = m > 0.08 && !st.busy;
    // 11 Dec: the figure gathers speed and slows to a stop (no full speed at a touch, no dead stop)
    let tv = [0, 0];
    if (st.moving) {
      // (11 Dec night) an everyday walk, 1.55 m/s -- a brisk version of the captured walk (2.4 made the legs
      // lunge); the stick walks slower or faster with the push and runs at its edge
      // (13 Dec, Shamroze: "thoda sa fast kar do walk") a quicker step: 1.75 m/s, running 3.1
      // (14 Dec, Shamroze: "character ki speed b tez kro ... bht slow chal raha") a brisk walk, 2.5 m/s,
      // running 4.2 -- the gait above quickens its legs with the speed, so the feet still keep up
      // (14 Dec, Shamroze: "character walk is weird ... make his walk smooth"): 2.5 m/s was past where
      // the gait starts blending into a run (runOf, 2.2) -- a half-walk, half-run lope. The walk is
      // 2.15, the quickest pure walk; Shift / the stick's edge runs
      const n = Math.max(1, m), top = SK ? 4.2 : 5.2, sp = stick ? (m > 0.9 ? top : 1.3 + 0.85 * Math.min(1, m / 0.9)) : run ? top : 2.15;
      const wx = (-Math.sin(st.yaw) * f + Math.cos(st.yaw) * s) / n, wz = (-Math.cos(st.yaw) * f - Math.sin(st.yaw) * s) / n;
      tv = [MX * wx * sp, wz * sp];
    }
    const kv = 1 - Math.exp(-dt * (st.moving ? 6 : 9));
    st.v[0] += (tv[0] - st.v[0]) * kv; st.v[1] += (tv[1] - st.v[1]) * kv;
    if (!st.busy && (st.moving || Math.hypot(st.v[0], st.v[1]) > 0.06)) {
      st.idle = 0; if (raw > 0 && raw < 0.5) adapt(now, raw);
      const dx = st.v[0] * dt, dz = st.v[1] * dt, L = Math.hypot(dx, dz), pieces = Math.max(1, Math.ceil(L / 0.12)), p0 = st.p.slice();
      for (let i = 0; i < pieces; i++) move(dx / pieces, dz / pieces);
      // what a wall stops is lost (sliding along it keeps the rest); the legs go by the ground really made
      const gx = st.p[0] - p0[0], gz = st.p[1] - p0[1], gone = Math.hypot(gx, gz);
      if (dt > 0 && gone < L * 0.98) { st.v[0] = gx / dt; st.v[1] = gz / dt; }
      st.as += ((dt > 0 ? gone / dt : 0) - st.as) * (1 - Math.exp(-dt * 10));
      let turn = 0;
      if (L > 1e-4) { let d = Math.atan2(dx, dz) - st.head; d = Math.atan2(Math.sin(d), Math.cos(d)); turn = d * Math.min(1, dt * 8); st.head += turn; }
      G.v = st.as; amp += (Math.min(1, st.as) - amp) * (1 - Math.exp(-dt * 8)); advance(gone, dt); G.iw = Math.max(0, G.iw - dt * 4);
      if (dt > 0) { lean(dt, (st.as - G.as0) / dt, turn / dt); G.turn = (G.turn || 0) + (turn / dt - (G.turn || 0)) * Math.min(1, dt * 6); } G.as0 = st.as; moved = true;
      const la = st.mode === 'over' ? (st.as > 3.5 ? 2.0 : 1.4) * Math.min(1, st.as / 2) : 0; st.aim = L > 1e-6 ? [dx / L * la, dz / L * la] : [0, 0];
      st.fov = st.as > 3.5 ? 47 : 42;
      // (GTA-like) walking on, the camera swings round behind the person; a drag of your own leads for 1.5 s
      if (st.moving && f > 0.2 && now > st.lookT && !st.climb) {
        let dy = Math.atan2(-MX * Math.sin(st.head), -Math.cos(st.head)) - st.yaw; dy = Math.atan2(Math.sin(dy), Math.cos(dy));
        st.yaw += dy * (1 - Math.exp(-dt * (st.mode === 'over' ? 0.7 : 1.5) * Math.min(1, f))); st.cam = true;
      }
      if (!st.moving) st.aim = [0, 0];
      // the Commons' steel stair: down from its landing, up from its foot; the
      // H Stairs up from their foot -- each walked in sight (climb)
      else if (now > st.cool && !st.busy) {
        if (st.l === 1 && dz < 0 && inR(st.p[0], st.p[1], STAIR_TOP)) { downFlight(CS_UP.slice().reverse().concat([[CS_UP[0][0], CS.foot - 0.4, 0]]), 0, 0, 'Genset side'); return; }
        if (st.l === 0 && dz > 0 && inR(st.p[0], st.p[1], STAIR_FOOT)) { csUp(); return; }
        if (st.l === 0 && towards(CS_RECT, dx, dz, 1.2)) { csUp(roundTo(CS.x0 - 0.35, CS.foot - 0.35)); return; }
        if (HS && st.l === 0 && inR(st.p[0], st.p[1], HS_FOOT)) { hsUp(); return; }
        if (HS && st.l === 0 && st.p[0] < HS.x + HS.w && towards([HS.x, HS.z, HS.w, HS.d], dx, dz)) { hsUp(roundTo(HS.x - 0.35, HS_OUT[1])); return; }
        if (CSR && st.l === 1 && inR(st.p[0], st.p[1], CAFE_FOOT)) { cafeUp(); return; }
        if (CSR && st.l === 1 && st.p[0] > CSR.x + CSR.w / 2 && towards([CSR.x, CSR.z, CSR.w, CSR.d], dx, dz)) { cafeUp(roundTo(CAFE_IN[0], CAFE_IN[1])); return; }
        if (CSR && st.l === 2 && dz > 0 && inR(st.p[0], st.p[1], CAFE_TOP)) { cafeDown(); return; }
        if (st.l === 0 && dx < 0 && st.p[0] > BSTAIR[0] + BSTAIR[2] - 0.2 && towards(BSTAIR, dx, dz, 0.35)) { bsDown(); return; }
        // (15 Dec) the basement stair walked at from its side or its far end: round to its top, then down
        if (st.l === 0 && st.p[0] < BXT && towards(BS_BLOCK, dx, dz, 0.4)) { const zl = Math.min(st.p[1], BSTAIR[1] - 0.45);
          walkTo([st.p, [st.p[0], zl], [BXT + 0.45, zl], [BXT + 0.45, BZ]], bsDown); return; }
        // (15 Dec) the H Stairs walked down from the first floor: at their top heading in, or at them from
        // the way between the two stairwells (round to the top first)
        if (HS && st.l === 1 && dz < 0 && inR(st.p[0], st.p[1], HS_TOP1)) { hsDown(); return; }
        if (HS && CSR && st.l === 1 && st.p[0] < HS.x && st.p[0] > CSR.x + CSR.w && towards([HS.x, HS.z, HS.w, HS.d], dx, dz, 0.45)) {
          walkTo([st.p, [XM, st.p[1]], [XM, HS_UP_AT[1]], HS_UP_AT], hsDown); return; }
        if (st.l === -1 && dx < 0 && -dx > Math.abs(dz) * 0.7 && inR(st.p[0], st.p[1], PE_ZONE)) { peUp(); return; }
        if (st.l === 0 && dx < 0 && -dx > Math.abs(dz) * 0.7 && inR(st.p[0], st.p[1], PE_TOP)) { peDown(); return; }
        // 15 Dec (Shamroze: "emergency gate ... kaam nai kr ra"): the west alley's blue door, walked at, opens
        if (st.l === 0 && !GATE_LEAVES.open && dz > 0 && dz > Math.abs(dx) * 0.7 && inR(st.p[0], st.p[1], [W_DOOR[0], W_DOOR[1] - 0.9, W_DOOR[2], 0.95])) {
          openGate(true); popup('Emergency door', 'opened · out to the back street'); }
        if (BK && st.l === -1 && towards(BK_RECT, dx, dz, 0.45)) { const zf = Math.min(st.p[1], BK_RECT[1] - 0.3), atFoot = st.p[0] > BK.x1 + 0.2;
          bkUp(atFoot ? [[BK.x1 + 0.45, st.p[1], 0]] : [[st.p[0], zf, 0], [BK.x1 + 0.45, zf, 0]]); return; }
        if (st.l === -1 && dx > 0 && towards(BS_BLOCK, dx, dz, 0.45)) { const zf = Math.min(st.p[1], BSTAIR[1] - 0.35);
          bsUp(st.p[0] < BXB ? null : [[st.p[0], zf, 0], [BXB - 0.6, zf, 0]]); return; }
        if (st.l === 2 && dx < 0 && -dx > Math.abs(dz) * 0.7 && inR(st.p[0], st.p[1], CF_DOOR)) { cfDown(); return; }
        if (st.l === 0 && st.p[1] < CF_Z0 + 1.4 && towards(CF_FOOT, dx, dz, 0.9)) { cfUp(); return; }
      }
      if (now > st.nearT) { st.nearT = now + 250; here(now); }
    } else {
      st.aim = [0, 0]; st.fov = 42; st.idle += dt; st.v = [0, 0]; st.as = 0; G.as0 = 0;
      // stopping finishes the step: the legs go on a little, slowing, as they come together
      if (amp > 0 || Math.abs(G.lean) + Math.abs(G.bank) > 2e-3) {
        amp = Math.max(0, amp - dt * 3.2); G.dps *= Math.exp(-dt * 2.5); G.ph = (G.ph + G.dps * dt) % (2 * Math.PI); lean(dt, 0, 0);
        if (!amp && Math.abs(G.lean) + Math.abs(G.bank) <= 2e-3) { G.lean = G.bank = G.dps = 0; }
        moved = true; }
      // (11 Dec night) standing, the person breathes and shifts their weight: a computer, the close view
      // (a phone draws nothing while nobody moves, to spare its battery)
      // (24 Dec: a phone too, for ten seconds after the last step or touch, then nothing is drawn)
      else if (SK && !st.busy && st.idle < 10) { G.turn = (G.turn || 0) * Math.exp(-dt * 6); G.it += dt; G.iw = Math.min(1, G.iw + dt * 0.7); breath = true; }
    }
    // the look-ahead glides in and out
    const kl = 1 - Math.exp(-dt * 2.4); st.ahead[0] += (st.aim[0] - st.ahead[0]) * kl; st.ahead[1] += (st.aim[1] - st.ahead[1]) * kl;
    if (Math.abs(st.aim[0] - st.ahead[0]) + Math.abs(st.aim[1] - st.ahead[1]) > 0.01) st.cam = true;
    if (moved || st.cam || st.fading) {
      pose(amp); placeCam(dt); fadeCheck(now, dt);
      if (++cutN % 6 === 0) cutaway();
      bMat.opacity = 0.62 + 0.28 * Math.sin(now / 240); ringMat.opacity = 0.6 + 0.3 * Math.sin(now / 300);
      radar(now);
      invalidate(160);
    } else { if (breath) { pose(0); invalidate(160); } if (st.idle > 0.35) settle(now); }
  };
  function enter() {
    st.on = true; st.prev = view; st.keys = {}; ctl.enabled = false;
    const c = st.mode === 'over' ? OVER : CLOSE; st.pitch = c.pitch; st.fov = 42;
    document.documentElement.classList.add('walk'); drawBar(); evening(true); counter(); tick();
    R.setPixelRatio(PR);
    if (coarse && !isFs()) { st.autoFs = true; toggleFs(); }          // a phone walks on the whole screen
    let l = view.startsWith('floor:') ? +view.slice(6) : 0; if (!WALK_LEVELS.includes(l)) l = 0;
    st.bg = scene.background; if (l >= 0) scene.background = SKY;
    tipEl.classList.remove('gone'); clearTimeout(st.tipT); st.tipT = setTimeout(() => tipEl.classList.add('gone'), 12000);
    st.l = null; later(floorTitle(l), () => { st.dist = st.mode === 'over' ? overDist() : c.dist; go(l, null); }, null, l);
    try { cv.focus({preventScroll: true}); } catch (e) {}
  }
  st.exit = noShow => {
    if (!st.on) return;
    if (st.plOff) st.plOff();        // (Phone look is off again on the next walk)
    st.on = false; st.moving = false; ctl.enabled = true; fig.visible = false; beacons.clear(); beaconList = []; unfade(); st.keys = {}; st.joy = [0, 0];
    if (st.bg) scene.background = st.bg;
    document.documentElement.classList.remove('walk'); load.classList.remove('on'); evening(false);
    if (cam.fov !== 42) { cam.fov = 42; cam.updateProjectionMatrix(); }
    R.setPixelRatio(Math.min(window.devicePixelRatio || 1, phone ? 1.25 : 1.75));
    if (st.autoFs) { st.autoFs = false; if (isFs()) toggleFs(); }
    if (!noShow) show(st.l == null ? st.prev : 'floor:' + st.l); else drawBar();
    if (phone && !noShow) setTimeout(() => { if (!st.on) { frame(); invalidate(400); } }, 350);        // (24 Dec: fitted once the screen is the page's again)
    R.shadowMap.needsUpdate = true;
  };
  st.toggle = () => st.on ? st.exit() : enter();
  st.tryMove = (x, z, dx, dz, n) => { st.p = [x, z]; for (let i = 0; i < n; i++) move(dx, dz); pose(0); placeCam(); fadeT = 0; fadeCheck(performance.now(), 1); invalidate(300); return st.p.map(v => +v.toFixed(2)); };
  st.floor = floor; st.toRoom = toRoom; st.camMode = camMode;
  // 9 Dec: the fire drill (fire_drill.js, a layer of its own) is handed the walk
  const openGate = o => { GATE_LEAVES.open = !!o; for (const L of GATE_LEAVES) { if (L.mid) L.p.visible = !o; else L.p.rotation.y = o ? L.sd * 1.45 : 0; } for (const L of PE_LEAVES) L.p.rotation.y = o ? L.a : 0; invalidate(600); };
  window.twinWalk = {st, THREE, root, D, cx, cz, cam, ctl, openGate, LEVEL, BUILDING, ANNEX, wrap, fig, gait: () => ({G, SK, amp}), beacons, walkable, floorSegs, groundY: westY, popup, floorTitle, invalidate: ms => invalidate(ms),
  npc: k => { try { return npcWalker(k); } catch (e) { return null; } },
  person: k => { if (!folk.on) return null; const o = new THREE.Object3D(), able = folk.cast.filter(i => /tucked|polo|sweater/.test(folk.who[i].top)); o.scale.setScalar(1.585 / folk.who[able[k % able.length]].P[folk.ix.eyeL * 3 + 1]); folkAdd(o, folk.cast.indexOf(able[k % able.length]), false, k * 977 + 3, {loose: true, front: true}); return o; }, people: folkCheck, folk: folkKit, go: (l, p, yaw, sub, after) => later(floorTitle(l), () => { go(l, p, yaw); if (after) after(); }, sub, l)};
  // 23 Dec: "Ask the building" (ask_building.js) draws the way to a place: the stairs people use (never the
  // fire exits), each its two ends on the plan and its treads between; the Cafe floor is reached from the first
  // floor's stair (Shamroze: "cafe stair b 1st floor se"). ready(l): a floor's places and walls there to go by.
  st.ways = () => { const out = [];
    if (HS) out.push({id: 'hs', name: 'H Stairs', lo: 0, hi: 1, foot: HS_OUT, top: HS_UP_AT, path: hsPath()});
    if (CSR) out.push({id: 'cafe', name: 'Cafe Stairs', lo: 1, hi: 2, foot: CAFE_IN, top: CAFE_AT, path: cafePath()});
    out.push({id: 'base', name: 'Basement stair', lo: -1, hi: 0, foot: [BXB - 0.9, BZ], top: [BXT + 0.6, BSTAIR[1] - 0.4], path: bsPath()},
      {id: 'commons', name: 'Commons steel stair', lo: 0, hi: 1, foot: [CS_UP[0][0], CS.foot - 0.4], top: [ANNEX[0] + 0.7, CS.zt + 0.6], path: CS_UP.slice(), far: 15});
    return out; };
  st.ready = l => { try { piece('slab:' + l); piece('walls:' + l); } catch (e) {}
    for (const r of D.rooms) if ((r.level || 0) === l && !built[r.name]) { try { buildRoom(r); } catch (e) {} groups[r.name].visible = inView(r) && !hidden(r); }
    showShells(); };
  st.doorSpot = doorSpot;
  st.info = () => ({mode: st.mode, dist: +st.dist.toFixed(1), pitch: +st.pitch.toFixed(2), found: found.size, goal: GOAL.length, beacons: beaconList.length, busy: st.busy});
  cv.tabIndex = 0;
  const KEYS = new Set(['KeyW', 'KeyA', 'KeyS', 'KeyD', 'ArrowUp', 'ArrowDown', 'ArrowLeft', 'ArrowRight', 'ShiftLeft', 'ShiftRight']);
  document.addEventListener('keydown', e => {
    if (!st.on || (e.target && e.target.closest && e.target.closest('input,select,textarea'))) return;
    if (KEYS.has(e.code)) { st.keys[e.code] = true; e.preventDefault(); }
    else if (e.repeat) return;
    else if (e.code === 'KeyE' || e.code === 'PageUp') stepFloor(1);
    else if (e.code === 'KeyQ' || e.code === 'PageDown') stepFloor(-1);
    else if (e.code === 'KeyV' || e.code === 'KeyC') camMode();
    else if (e.key === 'Escape') st.exit();
  });
  document.addEventListener('keyup', e => { st.keys[e.code] = false; });
  window.addEventListener('blur', () => { st.keys = {}; });
  window.addEventListener('resize', () => { if (st.on && st.mode === 'over') { st.dist = overDist(); nearFit(); st.cam = true; invalidate(300); } });
  const camBtn = document.getElementById('wkCam');
  camBtn.onclick = () => camMode();
  document.getElementById('wkUp').onclick = () => stepFloor(1);
  document.getElementById('wkDn').onclick = () => stepFloor(-1);
  // 13 Dec (Shamroze approved "Phone look", docs/idea_phone_camera.md option 1): on a phone,
  // a button lets turning the phone turn the walk's camera -- its turn only (the browser's
  // DeviceOrientation), read on the phone, nothing sent anywhere. Off by default; an iPhone
  // asks leave on the tap. A drag, a floor change or the camera key still turn it: the phone
  // then carries on from there. No button on a computer.
  const PL = {on: false, got: false, h0: null};
  if (coarse && 'DeviceOrientationEvent' in window) {
    const pb = document.createElement('button'); pb.type = 'button'; pb.id = 'wkPh'; pb.title = 'Phone look: turn the phone to look round';
    pb.innerHTML = '<svg viewBox="0 0 24 24" width="24" height="24" fill="none" stroke="#fff" stroke-width="2" stroke-linejoin="round"><rect x="7" y="2.5" width="10" height="19" rx="2"/><path d="M11 18.5h2M3 9a9 9 0 0 0 0 6M21 9a9 9 0 0 1 0 6"/></svg>';
    camBtn.parentNode.insertBefore(pb, camBtn);
    const q = new THREE.Quaternion(), eu = new THREE.Euler(), q1 = new THREE.Quaternion(-Math.sqrt(0.5), 0, 0, Math.sqrt(0.5)), zee = new THREE.Vector3(0, 0, 1),
      q0 = new THREE.Quaternion(), fw = new THREE.Vector3(), D2R = Math.PI / 180, wrap = a => Math.atan2(Math.sin(a), Math.cos(a));
    const say = t => { tipEl.textContent = t; tipEl.classList.remove('gone'); clearTimeout(st.tipT); st.tipT = setTimeout(() => tipEl.classList.add('gone'), 5000); };
    const onOri = e => {
      if (!PL.on || !st.on || e.alpha == null || e.beta == null) return;
      PL.got = true;
      // the phone's facing, as three.js's DeviceOrientationControls had it: the camera looks out of its back
      const so = ((screen.orientation && screen.orientation.angle) || window.orientation || 0) * D2R;
      eu.set(e.beta * D2R, e.alpha * D2R, -(e.gamma || 0) * D2R, 'YXZ'); q.setFromEuler(eu).multiply(q1).multiply(q0.setFromAxisAngle(zee, -so));
      fw.set(0, 0, -1).applyQuaternion(q);
      const h = Math.atan2(-fw.x, -fw.z), el = Math.asin(Math.max(-1, Math.min(1, fw.y)));
      if (PL.h0 == null) Object.assign(PL, {h0: h, e0: el, y0: st.yaw, p0: st.pitch, ly: st.yaw, lp: st.pitch});
      PL.y0 += wrap(st.yaw - PL.ly); PL.p0 += st.pitch - PL.lp;          // turned meanwhile by a drag, a key, a floor: start from there
      const ty = PL.y0 + wrap(h - PL.h0), tp = Math.max(0.12, Math.min(1.35, PL.p0 - (el - PL.e0)));
      st.yaw += wrap(ty - st.yaw) * 0.5; st.pitch += (tp - st.pitch) * 0.5;
      PL.ly = st.yaw; PL.lp = st.pitch; st.lookT = performance.now() + 1500; st.cam = true; radarT = 0; invalidate(200);
    };
    const plOff = () => { PL.on = false; pb.classList.remove('on'); window.removeEventListener('deviceorientation', onOri); };
    pb.onclick = async () => {
      if (PL.on) { plOff(); return; }
      if (!window.isSecureContext) { say('Phone look needs the https page'); return; }
      try {
        if (typeof DeviceOrientationEvent.requestPermission === 'function' && await DeviceOrientationEvent.requestPermission() !== 'granted') { say('Motion not allowed on this phone'); return; }
      } catch (err) { say('Motion not allowed here'); return; }
      Object.assign(PL, {on: true, got: false, h0: null}); pb.classList.add('on'); window.addEventListener('deviceorientation', onOri);
      say('Phone look on: turn the phone to look round');
      setTimeout(() => { if (PL.on && !PL.got) { plOff(); say("This phone's motion cannot be read here"); } }, 2000);
    };
    st.plOff = plOff;
  }
  // drag to look (any pointer but the stick's), two fingers or the wheel to zoom
  let lk = null, pinch = null; const pts = new Map();
  const zoom = d => { st.dist = Math.max(2.2, Math.min(28, d)); nearFit(); st.cam = true; };
  cv.addEventListener('pointerdown', e => { if (!st.on) return; pts.set(e.pointerId, [e.clientX, e.clientY]);
    if (pts.size === 2) { const [a, b] = [...pts.values()]; pinch = {d: Math.hypot(a[0] - b[0], a[1] - b[1]) || 1, dist: st.dist}; lk = null; }
    else if (pts.size === 1) lk = {id: e.pointerId, x: e.clientX, y: e.clientY}; });
  window.addEventListener('pointermove', e => { if (!st.on) return;
    if (pts.has(e.pointerId)) pts.set(e.pointerId, [e.clientX, e.clientY]);
    if (pinch && pts.size === 2) { const [a, b] = [...pts.values()]; zoom(pinch.dist * pinch.d / Math.max(20, Math.hypot(a[0] - b[0], a[1] - b[1]))); return; }
    if (!lk || e.pointerId !== lk.id) return;
    st.yaw -= (e.clientX - lk.x) * 0.0055; st.pitch = Math.max(0.12, Math.min(1.35, st.pitch + (e.clientY - lk.y) * 0.004)); st.lookT = performance.now() + 1500;
    lk.x = e.clientX; lk.y = e.clientY; st.cam = true; radarT = 0; });
  const pend = e => { pts.delete(e.pointerId); if (pts.size < 2) pinch = null; if (lk && e.pointerId === lk.id) lk = null; };
  window.addEventListener('pointerup', pend); window.addEventListener('pointercancel', pend);
  cv.addEventListener('wheel', e => { if (!st.on) return; e.preventDefault(); zoom(st.dist * (e.deltaY > 0 ? 1.1 : 0.91)); }, {passive: false});
  let jid = null;
  const jmove = e => { const b = joy.getBoundingClientRect(), r0 = b.width / 2; let x = (e.clientX - b.left - r0) / r0, y = (e.clientY - b.top - r0) / r0; const m = Math.hypot(x, y);
    if (m > 1) { x /= m; y /= m; } st.joy = [x, y]; knob.style.transform = 'translate(' + (x * r0 * 0.55) + 'px,' + (y * r0 * 0.55) + 'px)'; };
  joy.addEventListener('pointerdown', e => { e.preventDefault(); e.stopPropagation(); jid = e.pointerId; try { joy.setPointerCapture(jid); } catch (x) {} jmove(e); });
  joy.addEventListener('pointermove', e => { if (e.pointerId === jid) jmove(e); });
  const jend = e => { if (e.pointerId !== jid) return; jid = null; st.joy = [0, 0]; knob.style.transform = ''; };
  joy.addEventListener('pointerup', jend); joy.addEventListener('pointercancel', jend);
}

// 1 Dec (Shamroze: "cartoonish lag raha hai ... bilkul real lage ... hang na ho"):
// real CC0 materials from Poly Haven (static/tex/, served at app/static/tex/)
// -- porcelain tiles, plaster, white oak, concrete, asphalt, paving -- put on
// before the first place is built. They are waited for at most a few seconds:
// a slow first visit opens on the drawn textures and has them cached for the
// next. The studio light (HDRI) comes after the first frame, on desktops only.
// 23 Dec: unpacked beside the page where the browser can (as an <img> a picture is unpacked in the
// frame that first draws it: up to 0.2 s each on a busy laptop)
// (24 Dec: a phone's no wider than 512, a relief 256: a quarter of the memory)
function picture(name, srgb) {
  const most = !phone ? 0 : srgb ? 512 : 256, fit = most && !/_512$|_(coral|wood)_/.test(name) ? {resizeWidth: most, resizeQuality: 'medium'} : {};
  const bm = /Chrome\//.test(navigator.userAgent) && typeof createImageBitmap === 'function' ? new THREE.ImageBitmapLoader().setOptions(Object.assign({imageOrientation: 'flipY', premultiplyAlpha: 'none', colorSpaceConversion: 'none'}, fit)) : null;
  return new Promise(res => { let at; try { at = new URL('app/static/tex/' + name + '.webp', document.baseURI).href; } catch (e) { res(null); return; }
    const go = n => (bm || new THREE.TextureLoader()).load(at, x => {
      const t = bm ? new THREE.Texture(x) : x; if (bm) { t.flipY = false; t.needsUpdate = true; }
      else if (fit.resizeWidth && x.image.width > most) { const c = document.createElement('canvas'); c.width = most; c.height = Math.round(x.image.height * most / x.image.width); c.getContext('2d').drawImage(x.image, 0, 0, c.width, c.height); x.image = c; }
      if (srgb) t.colorSpace = THREE.SRGBColorSpace;
      t.wrapS = t.wrapT = THREE.RepeatWrapping; t.anisotropy = phone ? 2 : 6; res(t);
    }, undefined, () => n ? setTimeout(go, 900, n - 1) : res(null)); go(bm ? 0 : 2); });          // (where the browser fetches by itself: twice more)
}
async function useRealMaterials() {
  const one = picture;
  // 13 Dec (Shamroze: "Han kro Zara kr k Dekho"): the board room's carpet, the
  // lawns and the chairs' and sofas' fabric are Poly Haven's too (CC0). Their
  // colour maps were evened to the drawn colours, so each room's tint stays.
  const names = ['large_floor_tiles_02', 'white_oak_veneer', 'concrete_floor_02', 'asphalt_02', 'rectangular_paving',
    'dirty_carpet', 'leafy_grass', 'poly_wool_herringbone'];
  // and on a computer the tiles' and the oak's own sheen (shiny tile, matt grout)
  const roughs = phone ? [] : ['large_floor_tiles_02', 'white_oak_veneer'];
  // 3 Dec: a phone takes 512-px colour maps (376 KB in all against 1.47 MB),
  // so the real look usually comes inside the wait instead of after it
  const diff = phone ? '_diff_512' : '_diff';
  const all = Promise.all([...names.flatMap(n => [one(n + diff, true), one(n + '_nor', false)]), ...roughs.map(n => one(n + '_rough', false)),
    ...(phone ? [] : RT.files.map(n => one(n, n.endsWith('_diff'))))]);          // (23 Dec: what the rooms are made of, RS)
  const got = await Promise.race([all, new Promise(r => setTimeout(() => r(null), phone ? 3500 : 2500))]);
  // 3 Dec (Shamroze: "kabhi real lagti hai, ab achanak cartoonish"): a set
  // that came after the wait was never put on, so a slow visit -- a phone's
  // network, the host waking up -- stayed on the drawn colours for good. A
  // late set is now put on when it comes, and the places already built are
  // built again with it (a second or two after the first frame).
  if (!got) { all.then(late => { if (late.some(Boolean)) { realOn(names, late, roughs); rebuildBuilt(); } }); return; }
  realOn(names, got, roughs);
}
// a roughness map's material roughness: the map's mean over the tiles / the oak
// is 0.84 / 0.73, so these keep the old overall sheen (0.28, 0.55)
const ROUGH = {large_floor_tiles_02: 0.33, white_oak_veneer: 0.75};
function realOn(names, got, roughs) {
  dressSurf(got.slice(2 * names.length + (roughs || []).length));
  const X = {}; names.forEach((n, i) => { X[n] = got[2 * i]; X[n + '_n'] = got[2 * i + 1]; });
  (roughs || []).forEach((n, i) => { X[n + '_r'] = got[2 * names.length + i]; });
  const put = (mat, n, rep, rough, keepColor) => {
    if (!mat || !X[n]) return;
    mat.map = X[n].clone(); mat.map.needsUpdate = true; mat.map.repeat.set(rep, rep);
    if (X[n + '_n']) { mat.normalMap = X[n + '_n'].clone(); mat.normalMap.needsUpdate = true; mat.normalMap.repeat.set(rep, rep); }
    if (!keepColor) mat.color.set(0xffffff);
    if (rough != null) mat.roughness = rough;
    if (X[n + '_r'] && ROUGH[n]) { mat.roughnessMap = X[n + '_r'].clone(); mat.roughnessMap.needsUpdate = true; mat.roughnessMap.repeat.set(rep, rep); mat.roughness = ROUGH[n]; }
    mat.userData.real = true; mat.needsUpdate = true;
  };
  put(M.floor, 'large_floor_tiles_02', 1, 0.28); M.floor.userData.unit = 2.4;
  M.floor.color.setRGB(1.3, 1.3, 1.3);     // the grey stone texture brought to the white porcelain of 140-H

  put(M.oak, 'white_oak_veneer', 1, 0.55);
  put(M.concrete, 'concrete_floor_02', 2, 0.95, true);
  put(M.asphalt, 'asphalt_02', 6, 0.95);
  put(M.pavers, 'rectangular_paving', 6, 0.85);
  put(M.carpet, 'dirty_carpet', 1, 1); if (M.carpet.userData.real) M.carpet.userData.unit = 1.5;
  put(M.lawn, 'leafy_grass', 1, 1);
  for (const m of [M.sofa, M.blue, M.chairOrange, M.felt]) put(m, 'poly_wool_herringbone', 2, null, true);
}
// every place built so far, built again (after the real materials came late):
// its pieces leave the pick and glow lists, its contact shadows are baked anew
function rebuildBuilt() {
  const gone = new Set();
  for (const name of Object.keys(built)) {
    const g = groups[name];
    g.traverse(o => { if (o !== g) gone.add(o); });
    g.clear(); delete built[name]; delete baked[name]; delete compacted[name];
  }
  { const keep = GROVE.filter(e => !gone.has(e.t)); GROVE.length = 0; GROVE.push(...keep); groveKey = ''; }
  for (const arr of [picks, glows]) { const keep = arr.filter(o => !gone.has(o)); arr.length = 0; arr.push(...keep); }
  { const keep = cutWalls.filter(w => !gone.has(w.g)); cutWalls.length = 0; cutWalls.push(...keep); }
  for (const lot of J.list) { lot.ready = false; lot.gen = null; lot.todo = true; }      // (the old copies stay on screen until the new are joined)
  if (joined()) poke(0); else { buildVisible(); bakeVisible(); }
  drawSet(); R.shadowMap.needsUpdate = true;
  if (selected) { const s = selected; selected = null; select(s); }
  paint();
  invalidate(900);
}
loadFar().then(() => PLANTS.forEach(dressPlant)); if (wide(view)) { askAnth(); askTrees(); }        // (with the textures, not after them)
await useRealMaterials();
// 13 Dec: a phone gets the same studio light, from a 256-px copy (~0.1 MB); (24 Dec) as two colours now, AIR
if (!LITE) {
  try {
    new RGBELoader().load(new URL('app/static/tex/' + (phone ? 'art_studio_256.hdr' : 'art_studio_1k.hdr'), document.baseURI).href, t => {
      const pm = new THREE.PMREMGenerator(R);
      if (t.image.width === 1024) scene.environment = pm.fromEquirectangular(t).texture;
      else { const s = new THREE.Scene(), ball = new THREE.Mesh(new THREE.SphereGeometry(10, 48, 24), new THREE.MeshBasicMaterial({map: t, side: THREE.BackSide, toneMapped: false}));
        t.mapping = THREE.UVMapping; ball.scale.x = -1; ball.rotation.y = Math.PI / 2; s.add(ball); scene.environment = pm.fromScene(s, 0, 0.1, 100).texture; ball.geometry.dispose(); ball.material.dispose(); }
      t.dispose(); pm.dispose(); if (env0) { env0.dispose(); env0 = null; }        // (24 Dec: the first one let go)
      invalidate(800);
    });
  } catch (e) {}
}

// opening on the whole campus: its shell first, then (lazyBuild) the places
// seen from outside
// (23 Dec: by the worker, in steps; lazyBuild is for a browser that cannot draw joined copies)
let lazyQ = !J.on && wide(view) ? D.rooms.filter(r => !hidden(r)) : null;
if (!lazyQ && !joined()) buildVisible();
D.rooms.forEach(r => { groups[r.name].visible = inView(r) && !hidden(r); });
setHour(); through(); backdrops(); showShells();
if (!joined()) bakeVisible();
drawSet(); drawBar(); panel(); frame(); poke(60);
R.shadowMap.needsUpdate = true;
{ const shown = () => { J.first = null; document.getElementById('load').style.display = 'none'; }; if (joined()) { J.first = shown; setTimeout(shown, 9000); } else shown(); }      // (23 Dec: once there is something to see)
// ~12 ms of building at a time, so a phone keeps drawing and can be turned
// meanwhile; a place shown already (a view chosen meanwhile) is skipped
function lazyBuild() {
  if (!lazyQ) return;
  // 13 Dec: not while walking (the walk builds its own floors; this built the whole campus
  // under the figure, a place every 60 ms on a phone, each a stutter); one place a go
  if (walkSt && walkSt.on) { setTimeout(lazyBuild, 1500); return; }
  const t0 = performance.now(); let n = 0;
  while (lazyQ.length && performance.now() - t0 < 12) {
    const r = lazyQ.shift(); if (built[r.name] || hidden(r)) continue;
    try { buildRoom(r); n++; groups[r.name].visible = inView(r) && !hidden(r);
      if (inView(r) && !baked[r.name]) { baked[r.name] = 1; groups[r.name].updateMatrixWorld(true); bakeAO(local(r), groups[r.name]); compactRoom(r.name); }
    } catch (e) {}
    if (phone) break;
  }
  if (n) { R.shadowMap.needsUpdate = true; invalidate(400); }
  if (!lazyQ.length) { lazyQ = null; cutaway(); paint(); return; }
  setTimeout(lazyBuild, phone ? 60 : 30);
}
if (lazyQ) requestAnimationFrame(() => setTimeout(lazyBuild, 250));
requestAnimationFrame(() => setTimeout(loadHumans, phone ? 3000 : 1200));     // the real-looking people, after the first frame
// 24 Dec: where a turning picture takes over ~28 ms a frame its points are fewer until it stands (never under
// 0.8 of the screen's); what it came down to is where the next turn begins
const PR0 = R.getPixelRatio(), PR1 = Math.min(PR0, 0.8); let prNow = PR0, prTurn = PR0, prT = 0, prE = 16;
function points(now) {
  const turning = J.touch && now - J.touch < 220, dt = now - prT; prT = now;
  if (turning && dt < 250) { prE += (dt - prE) * 0.18; if (prE > 28 && prTurn > PR1 + 0.01) { prTurn = Math.max(PR1, prTurn * 0.82); prE = 18; } }
  const want = turning ? prTurn : PR0; if (want !== prNow) { prNow = want; R.setPixelRatio(want); }
}
let t0 = performance.now();
// (LITE: a phone draws 30 pictures a second at most, a 120 Hz screen's too; in the walk and the games one that cannot keep
// up draws fewer points, a step at a time)
let loopT = 0, loopE = 33;
(function loop(now) {
  requestAnimationFrame(loop);
  if (document.hidden) return;
  if (LITE) { const d = now - loopT; if (d < 27) return; loopT = now;
    if (walkSt && walkSt.on && !walkSt.hold && d < 400) { loopE += (Math.min(d, 90) - loopE) * 0.08; const p = R.getPixelRatio(); if (loopE > 48 && p > 0.71) { R.setPixelRatio(Math.max(0.7, p - 0.15)); loopE = 33; } } }
  const walking = !!(walkSt && walkSt.on);
  if (walking !== J.walk) { J.walk = walking; drawSet(); letGo(); airy(); }
  if (walking) walkSt.step(now);
  if (J.shade && now - J.shade > 350) { J.shade = 0; R.shadowMap.needsUpdate = true; invalidate(60); }      // (the picture stands: the sun's shadows with it)
  if (now > dirty || (walking && walkSt.hold)) return;
  const k = 0.75 + 0.25 * Math.sin((now - t0) / 380);
  groveSync(now);
  if (J.drawn) { haloU.uK.value = k; herdSync(); } else glows.forEach(s => { s.material.opacity = k; });
  if (!walking) { ctl.update(); points(now); } else prNow = LITE ? R.getPixelRatio() : PR0;
  R.render(scene, cam); if (walking) walkSt.frames++;
})(performance.now());
// (23 Dec: the halos breathe while the picture moves. They had been drawn again every 1.6 s with nothing
// moving, on a computer: its fan ran for a tab nobody touched)

// ------------------------------------------- 7 Dec: live, not a pass behind
// Shamroze: "3d shayad live nai h ... jese x room e 2 banday dekhara 3d me
// zero thay ... jo camera picture me arahe hyn unko to 1 dam live krdo". The
// page round this frame puts every place's state on window.parent.__twinLive
// every 20 s (rooms_dashboard.twin_live: the loop's quick look at the 3D's
// cameras, twin_watch.py, else the latest pass) and this frame looks for it
// every two seconds; only what changed is touched -- a room's figures, its
// AC's glow, the chip and the panel. Nothing is built again, the view stays.
let liveV = null, liveL = null;
function liveData() { try { return window.parent && window.parent !== window ? window.parent.__twinLive : null; } catch (e) { return null; } }
function liveChip() {
  const el = document.getElementById('live'); if (!el) return;
  if (phOn) { const p = liveL && liveL.photos && liveL.photos[phOn];
    el.innerHTML = '<b>&#9679; Camera</b> · ' + esc(phOn) + ' · ' + (p && phJpg === p.jpg ? 'picture of ' + esc(p.at) : 'the empty room (its 3D photo)'); return; }
  const cam = D.rooms.filter(r => r.src === 'camera').length;
  el.innerHTML = chipText() +
    (liveL ? ' · ' + (cam ? 'cameras ' : 'last pass ') + esc(cam ? liveL.at : (liveL.pass_at || liveL.at)) : '');
}
function acGlow(name) {
  const g = groups[name], r = rooms[name]; if (!g || !r) return;
  g.traverse(o => { if (o.userData.acGlow) { o.material.color.setHex(acColour(r.ac)); reGlow(o); } });
}
function liveIntel(r) {
  // the intelligence views' "People now": the room's, its floor's
  const x = I && I.rooms && I.rooms[r.name]; if (!x) return;
  x.people = r.people; x.status = r.status === 'unknown' ? 'not watched' : r.status;
  if (x.seats != null && r.people != null) x.occupied_seats = Math.min(r.people, x.seats);
  const f = I.floors && I.floors[String(r.level || 0)]; if (!f) return;
  const mine = D.rooms.filter(q => (q.level || 0) === (r.level || 0)).map(q => I.rooms[q.name]).filter(q => q && q.status !== 'not watched');
  f.people = mine.length ? mine.reduce((s, q) => s + (q.people || 0), 0) : null;
  f.watched_now = mine.length;
}
// 24 Dec: the figures of the places that changed are set a few milliseconds at a time, what is on screen
// first: a morning's worth of changes at once had stopped a phone for a second or two
const liveQ = new Map(); let liveT = 0;
function liveLater(name, what) { liveQ.set(name, (liveQ.get(name) || 0) | what); if (!liveT) liveT = setTimeout(liveStep, 0); }
function liveStep() {
  liveT = 0; const t0 = performance.now(), seen = n => { const g = groups[n], l = J.of[n]; return g && g.visible && !(l && !l.ready); };
  do {
    let n = null; for (const k of liveQ.keys()) if (seen(k)) { n = k; break; } if (n == null) n = liveQ.keys().next().value;
    const what = liveQ.get(n); liveQ.delete(n); if (!built[n]) continue;
    if (what & 1) placePeople(n); if (what & 2) acGlow(n);
  } while (liveQ.size && performance.now() - t0 < 7);
  if (liveQ.size) liveT = setTimeout(liveStep, 12); else R.shadowMap.needsUpdate = true;
  invalidate(liveQ.size ? 120 : 900);
}
function applyLive() {
  const L = liveData();
  // a page left over from an earlier visit to the tab is older than this 3D
  if (!L || !L.rooms || L.v === liveV || (D.built_v && L.v < D.built_v - 5)) return;
  liveV = L.v; liveL = L;
  let moved = false, any = false;
  for (const r of D.rooms) {
    const x = L.rooms[r.name]; if (!x) continue;
    const key = (x.pts || []).map(p => p.join(',')).join(';');
    const was = [r.people, r.status, r.ac, r.ptsKey];
    r.people = x.p; r.status = x.st; r.src = x.src; r.age = x.age;
    if (r.ac !== 'none' && x.ac) r.ac = x.ac;
    r.pts = x.pts || []; r.ptsKey = key;
    const lc = local.c[r.name];
    if (lc) Object.assign(lc, {people: r.people, status: r.status, ac: r.ac, pts: r.pts, src: r.src, age: r.age});
    if (was[0] !== r.people || was[1] !== r.status) { any = true; liveIntel(r); }
    if (!built[r.name]) continue;
    if (was[0] !== r.people || was[3] !== key) { liveLater(r.name, 1); moved = true; }
    if (was[2] !== r.ac) { liveLater(r.name, 2); moved = true; any = true; }
  }
  liveChip(); if (!(walkSt && walkSt.on) && setHour()) moved = true;
  if (moved) invalidate(300);
  // the panel's numbers, where it only shows them (never under a hand
  // typing in the What-if, never in Replay's own day)
  if (any || moved) setTimeout(() => { if (!['live', 'floor', 'seats', 'health', 'brief'].includes(mode)) return;
    const top = side.scrollTop; panel(); side.scrollTop = top;
    if (mode === 'seats') paint(); }, 0);
}
// ------------------------------------- 7 Dec: Camera view (this laptop only)
// Shamroze: "asal 3d view ae asal araha ho 3d pe". A room with a 3D photo
// (twin_depth.py: its camera's picture of the empty room laid over the
// room's depth) is seen from where the CCTV hangs, and the camera's newest
// picture (the loop's quick look, every couple of minutes) is laid over it:
// the real room and its real people, as the camera sees them now. Turn a
// little and it is 3D; far from the camera's place it stretches.
function b64i16(s) { const b = atob(s), u = new Uint8Array(b.length); for (let i = 0; i < b.length; i++) u[i] = b.charCodeAt(i); return new Int16Array(u.buffer); }
function photoMesh(name) {
  const c = PH[name], gw = c.gw, gh = c.gh, q = b64i16(c.g), n = gw * gh, mid = Math.floor(gh / 2) * gw;
  // the picture's right is the photo's right: its "across" may run either way
  const sx = q[3 * (mid + gw - 1)] >= q[3 * mid] ? -1 : 1;
  const P = k => [sx * q[3 * k] / 100, q[3 * k + 2] / 100, q[3 * k + 1] / 100];   // across, up, deep (m)
  const pos = new Float32Array(n * 3), uv = new Float32Array(n * 2), idx = [];
  for (let k = 0; k < n; k++) { pos.set(P(k), 3 * k); uv[2 * k] = (k % gw) / (gw - 1); uv[2 * k + 1] = 1 - Math.floor(k / gw) / (gh - 1); }
  for (let j = 0; j < gh - 1; j++) for (let i = 0; i < gw - 1; i++) { const a = j * gw + i, b = a + 1, d = a + gw, e = d + 1; idx.push(a, d, b, b, d, e); }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.BufferAttribute(pos, 3)); g.setAttribute('uv', new THREE.BufferAttribute(uv, 2)); g.setIndex(idx);
  const mesh = new THREE.Mesh(g, new THREE.MeshBasicMaterial({side: THREE.DoubleSide, toneMapped: false}));
  const eye = new THREE.Vector3(sx * c.eye[0] / 100, c.eye[2] / 100, c.eye[1] / 100);
  const at = new THREE.Vector3(...P(mid + Math.floor(gw / 2)));
  return {mesh, eye, at, aspect: gw / gh};
}
function photoTexture(b64, mesh) {
  new THREE.TextureLoader().load('data:image/jpeg;base64,' + b64, t => {
    t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 4;
    const old = mesh.material.map; mesh.material.map = t; mesh.material.needsUpdate = true;
    if (old) old.dispose();
    invalidate(900);
  });
}
function cameraView(name) {
  if (!PH[name]) return;
  if (walkSt && walkSt.on) walkSt.exit(true);
  if (!phG) { phG = new THREE.Group(); scene.add(phG); }
  phG.clear();
  const m = photoMesh(name); phG.add(m.mesh); phG.visible = true; phTex = m.mesh; phJpg = null;
  phSaved = {pos: cam.position.clone(), tgt: ctl.target.clone(), fov: cam.fov};
  root.visible = false; phOn = name;
  // the CCTV's own place and direction; its 100-degree width fitted to the frame
  const fit = 2 * Math.atan(Math.tan(THREE.MathUtils.degToRad(50)) / Math.max(0.5, cam.aspect));
  cam.fov = Math.min(80, THREE.MathUtils.radToDeg(fit));
  cam.position.copy(m.eye); ctl.target.copy(m.at); cam.updateProjectionMatrix(); ctl.update();
  photoTexture(PH[name].photo, m.mesh);          // the empty room first, then the live picture
  livePhoto(); drawBar(); liveChip(); invalidate(1500);
}
function leaveCameraView(quiet) {
  if (!phOn) return;
  phOn = null; if (phG) { phG.visible = false; phG.clear(); }
  if (phTex && phTex.material.map) phTex.material.map.dispose(); phTex = null;
  root.visible = true;
  if (phSaved) { cam.position.copy(phSaved.pos); ctl.target.copy(phSaved.tgt); cam.fov = phSaved.fov; cam.updateProjectionMatrix(); ctl.update(); }
  if (!quiet) { drawBar(); liveChip(); }
  invalidate(900);
}
function livePhoto() {
  const p = phOn && liveL && liveL.photos && liveL.photos[phOn];
  if (!p || !phTex || p.jpg === phJpg) return;
  phJpg = p.jpg; photoTexture(p.jpg, phTex); liveChip();
}
applyLive();
setInterval(() => { applyLive(); livePhoto(); }, 2000);
// 23 Dec: "Ask the building" (ask_building.js, a layer of its own) is handed the 3D
window.twinScene = {air: LITE ? airSet : null, allReady, hold: on => { holdGo = !!on; }, pictures: () => Promise.race([Promise.resolve(surfNeed(shownTops())), new Promise(r => setTimeout(r, 5000))]), THREE, D, root, cam, ctl, cv, wrap, rooms, groups, MX, cx, cz, LEVEL, is141, phone, coarse, esc, ops: OPS, sev: SEVBG,
  view: () => view, live: () => liveL, show, invalidate: ms => invalidate(ms), level: r => r.level || 0, walk: () => walkSt, photoOn: () => !!phOn, hour: h => { hourSet = h == null ? null : h; hourWas = -9; setHour(); invalidate(400); }, R};
window.__rooms = {rooms: D.rooms.length, trees: () => GROVE.map(e => [e.place || '', e.kind, e.on, e.near, e.m ? [e.m.elements[12] + cx, e.m.elements[13], e.m.elements[14] + cz].map(v => +v.toFixed(2)) : 0]), picks: () => picks.length, draws: () => ({calls: R.info.render.calls, tris: R.info.render.triangles}),
  live: () => ({v: liveV, camera: D.rooms.filter(r => r.src === 'camera').map(r => [r.name, r.people, (r.pts || []).length]),
    people: D.rooms.reduce((s, r) => s + (r.people || 0), 0)}), view: () => view, parts: () => Object.keys(parts).filter(k => parts[k].visible), real: () => !!M.floor.userData.real, rebuild: rebuildBuilt, show: v => show(v),
  // where the shown places' floor corners fall in the frame (-1..1 each way)
  fit: () => { cam.updateMatrixWorld(); const v = new THREE.Vector3(), a = [9, 9, -9, -9], rs = D.rooms.filter(inView);
    for (const r of rs) for (const [px, pz] of [[r.x, r.z], [r.x + r.w, r.z], [r.x, r.z + r.d], [r.x + r.w, r.z + r.d]]) {
      v.set(MX * (px - cx), (r.level || 0) * LEVEL, pz - cz).project(cam); a[0] = Math.min(a[0], v.x); a[1] = Math.min(a[1], v.y); a[2] = Math.max(a[2], v.x); a[3] = Math.max(a[3], v.y); }
    return {ndc: a.map(n => +n.toFixed(2)), w: wrap.clientWidth, h: wrap.clientHeight, n: rs.length,
      box: [Math.min(...rs.map(r => r.x)), Math.max(...rs.map(r => r.x + r.w)), Math.min(...rs.map(r => r.z)), Math.max(...rs.map(r => r.z + r.d))].map(n => +n.toFixed(1)),
      far: rs.slice().sort((p, q) => (q.z + q.d) - (p.z + p.d)).slice(0, 3).map(r => r.name), near: rs.slice().sort((p, q) => p.z - q.z).slice(0, 3).map(r => r.name)}; },
  sun: () => { let c = 0, r = 0; root.traverse(o => { if (o.isMesh && o.visible) { if (o.castShadow) c++; if (o.receiveShadow) r++; } });
    return {map: !!key.shadow.map, casters: c, receivers: r, box: key.shadow.camera.right, at: key.target.position.toArray().map(v => +v.toFixed(1)),
            env: !!scene.environment, intensity: key.intensity, pending: R.shadowMap.needsUpdate,
            mapsize: key.shadow.map ? key.shadow.map.width : 0, pos: key.position.toArray().map(v => +v.toFixed(1)),
            floorRecv: (() => { let n = 0, t = 0; root.traverse(o => { if (o.isMesh && o.visible && o.userData.room) { t++; if (o.receiveShadow) n++; } }); return n + '/' + t; })()}; },
  walk: () => walkSt && Object.assign({on: walkSt.on, l: walkSt.l, p: walkSt.p.map(v => +v.toFixed(2)), segs: walkSt.segs.length, frames: walkSt.frames, near: walkSt.near,
    calls: R.info.render.calls, tris: R.info.render.triangles, pr: R.getPixelRatio()}, walkSt.info ? walkSt.info() : {}),
  join: () => ({lots: J.list.map(l => [l.key, !!l.ready, l.g2 ? l.g2.children.length : 0]), rows: PAL.n, slow: J.slow, todo: J.list.filter(l => l.todo && lotShown(l)).length}),
  walkCam: m => walkSt && walkSt.camMode && walkSt.camMode(m), walkAdapt: on => { if (walkSt) walkSt.adapt = !!on; },
  walkMove: (x, z, dx, dz, n) => walkSt && walkSt.on ? walkSt.tryMove(x, z, dx, dz, n) : null,
  // a built place's door on the plan: its middle and the way out (checks)
  door: n => { const w = roomWalls[n], g = groups[n]; if (!w || !w.door || !g) return null; g.updateMatrix();
    const v = new THREE.Vector3(w.door.p[0], 0, w.door.p[1]).applyMatrix4(g.matrix), u = new THREE.Vector3(w.door.n[0], 0, w.door.n[1]).transformDirection(g.matrix);
    return {p: [+(v.x + cx).toFixed(2), +(v.z + cz).toFixed(2)], n: [+u.x.toFixed(2), +u.z.toFixed(2)]}; }};
