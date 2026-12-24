// shell.js -- "Play": a few small games inside the 3D (office_games.py; 24 Dec 2026).
//
// Fetched only when somebody asks for a game; each game's own file comes when it is chosen. It reaches
// the 3D through window.twinScene and window.twinWalk alone. There is no drawing loop of its own: while a
// game runs it stands where the walk's step stands, so the page's one loop calls it, and paused, closed or
// in a hidden tab nothing runs. The game's clock is fixed (120 a second), whatever the screen can draw.
// * open(): the menu. play(id, level): straight in. X or Esc: the 3D exactly as it was, everything of a
//   game's given back (S.g and S.keep), its listeners gone (S.on).
// * film(id, level, {seed, hud}): a robot plays, nothing moves by itself; step(1/60) goes one frame on
//   and draws it; sound() is that film's sound as a WAV (base64).
// * test(id, level, 'win' | 'lose', seconds): the robot, as fast as the machine can, without drawing. {log: 3}: what was, every 3 seconds.
// Just games: no live figure, nobody's name; the stars stay in this browser, nothing is sent.
import {RoundedBoxGeometry} from 'three/addons/geometries/RoundedBoxGeometry.js';
import {mergeGeometries} from 'three/addons/utils/BufferGeometryUtils.js';

const GAMES = [
  {id: 'jinn', name: 'Counter Jinn', line: 'Catch them. Save the bill.', levels: ['One floor', 'Two floors', 'Load-shedding']},
  {id: 'unicorn', name: 'Zero to Unicorn', line: 'Idea, team, pitch. Three minutes.', levels: ['New run', 'Today'], flat: ['Go', 'Same for all']},
  {id: 'pitch', name: 'Signal ya Shor?', line: 'Real founders. Who will last?', levels: ['First pitches', 'Build it', 'Demo day']},
  {id: 'seeds', name: 'Seed Round', line: 'Water what grows. Pull the rest.', levels: ['First seeds', 'Dry spell', 'Goat season']},
  {id: 'fix', name: 'Unresolved', line: 'Run, mend, close. And again.', levels: ['Monday morning', 'Month end', 'Demo day']},
  {id: 'chai', name: 'Chai Express', line: 'Six cups. Do not spill.', levels: ['The terrace', 'Down one floor', 'The Board Room']},
  {id: 'hide', name: 'Chhupan Chhupai', line: 'Be a chair. Do not move.', levels: ['First floor', 'Ground floor', 'The terrace']},
  {id: 'cricket', name: 'Corridor Cricket', line: 'Swipe. Mind the glass.', levels: ['The corridor', 'The garden', 'Night match']},
  {id: 'tennis', name: 'Table Tennis', line: 'Follow the ball, flick to smash.', levels: ['Warm up', 'Office rival', 'Load-shedding']},
];
// 24 Dec, Shamroze: "hum har aik ko venture builder banana chahte hain, janitorial se le ke koi bhi": one true line under
// every card. From the companies' own histories; a new one only if it can be looked up.
const TRUE_ONES = ['WhatsApp’s founder once swept a shop’s floor.', 'Canva began with a 19-year-old teaching design.', 'Spanx began with $5,000 of savings.', 'IKEA began with a boy selling matches.', 'Airbnb began with three air beds.', 'Dyson’s vacuum worked on try 5,127.', 'Khaadi began as one small shop in Karachi.', 'Careem began with two friends and no taxi.', 'Grameen Bank began with 27 dollars.', 'Post-it began as a glue that did not stick.', 'Shopify began as a shop for snowboards.', 'YouTube began as a dating site. Nobody came.', 'Slack began inside a game that failed.', 'Zappos began with photos of another shop’s shoes.', 'M-Pesa began when people sent airtime as money.'];
const KEY = 'officeGames', DT = 1 / 120;

export default async function shell(load) {
const T = await new Promise((ok, no) => { let n = 0; const see = () => window.twinScene && window.twinWalk && window.twinScene.R;
  if (see()) return ok(window.twinScene);
  const t = setInterval(() => { if (see()) { clearInterval(t); ok(window.twinScene); } else if (++n > 240) { clearInterval(t); no(Error('the 3D is not here')); } }, 250); });
const W = window.twinWalk, {THREE, root, cam, ctl, wrap, R} = T, scene = root.parent, HTML = document.documentElement, st = W.st;
const clamp = (x, a, b) => x < a ? a : x > b ? b : x, mix = (a, b, k) => a + (b - a) * k;
const touch = !!T.coarse;

// ---------------------------------------------------------------- what is kept: stars and the mute, here only
const kept = (() => { try { return JSON.parse(localStorage.getItem(KEY)) || {}; } catch (e) { return {}; } })();
const keepIt = () => { try { localStorage.setItem(KEY, JSON.stringify(kept)); } catch (e) {} };
// (a game without stars keeps its own line for the menu, {t: the text, d: the day it holds for}, and its own drawer)
const note = (id, l, v) => { const k = kept.notes = kept.notes || {}; if (v !== undefined) { k[id + l] = v; keepIt(); } const q = k[id + l]; return q && (!q.d || q.d === today()) ? q.t : ''; };
const today = () => { const d = new Date(); return d.getFullYear() + '-' + ('0' + (d.getMonth() + 1)).slice(-2) + '-' + ('0' + d.getDate()).slice(-2); };
const drawer = (id, v) => { const k = kept.own = kept.own || {}; if (v !== undefined) { k[id] = v; keepIt(); } return k[id] || null; };
const stars = (id, l) => ((kept.stars || {})[id] || [])[l - 1] || 0;

// ---------------------------------------------------------------- chance: one row of numbers, so a film is the same twice
let seed = 1;
const S = {T, W, THREE, R, scene, cam, root, touch, phone: !!T.phone, RoundedBoxGeometry, clamp, mix, DT, t: 0, film: false, robot: null, hudOn: true,
  seed(n) { seed = (n >>> 0) || 1; },
  rnd() { seed = (seed + 0x6D2B79F5) | 0; let t = Math.imul(seed ^ seed >>> 15, 1 | seed); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; },
  r: (a, b) => a + (b - a) * S.rnd(), pick: a => a[Math.floor(S.rnd() * a.length)],
  note, today, drawer,
  smooth: (a, b, x) => { const k = clamp((x - a) / (b - a), 0, 1); return k * k * (3 - 2 * k); }};

// ---------------------------------------------------------------- what a game owns, all given back at its end
let subs = [], mine = new Set(), jobs = [], cur = null;
S.on = (el, ev, fn, o) => { el.addEventListener(ev, fn, o); subs.push(() => el.removeEventListener(ev, fn, o)); return fn; };
S.keep = x => { mine.add(x); return x; };
S.after = (s, fn) => { const j = {t: s, fn}; jobs.push(j); return j; };
S.tween = (d, fn, done, ease) => { const j = {t: d, d, tick: fn, fn: done, ease: ease || (k => k * k * (3 - 2 * k))}; jobs.push(j); return j; };
S.stop = j => { jobs = jobs.filter(x => x !== j); };
S.back = k => { const c = 1.70158; return 1 + (c + 1) * Math.pow(k - 1, 3) + c * Math.pow(k - 1, 2); };       // a little past, and home
S.out = k => 1 - Math.pow(1 - k, 3);
function work(dt) {
  for (const j of jobs.slice()) { j.t -= dt; if (j.tick) j.tick(j.ease(clamp(1 - j.t / j.d, 0, 1))); if (j.t <= 0) { jobs = jobs.filter(x => x !== j); if (j.fn) j.fn(); } }
}
// (a figure of the 3D's own keeps its shape and its pictures: only its copy of the material and its bones go)
function drop(o) {
  o.traverse(m => {
    const far = m.userData.lent;
    if (m.geometry && !far) m.geometry.dispose();
    if (m.isInstancedMesh) m.dispose();
    if (m.isSkinnedMesh && m.skeleton) m.skeleton.dispose();
    for (const a of [].concat(m.material || [])) { if (!a || (far && !m.userData.copied)) continue;
      if (!far) for (const k in a) if (a[k] && a[k].isTexture) a[k].dispose();
      if (a.uniforms) for (const k in a.uniforms) { const v = a.uniforms[k].value; if (v && v.isTexture) v.dispose(); }
      a.dispose(); }
  });
  o.removeFromParent();
}
S.drop = drop;

// ---------------------------------------------------------------- things made alike in every game
S.tex = (w, h, draw, o = {}) => { const c = document.createElement('canvas'); c.width = w; c.height = h; draw(c.getContext('2d'), w, h);
  const t = new THREE.CanvasTexture(c); if (!o.data) t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 4; if (o.wrap) t.wrapS = t.wrapT = THREE.RepeatWrapping; return S.keep(t); };
// coloured pieces as one mesh: [geometry, colour, {p, r, s}]
S.build = (parts, uv) => { const list = parts.map(([g0, c, o = {}]) => {
  const g = g0.index ? g0.toNonIndexed() : g0.clone(); g0.dispose();
  const m = new THREE.Matrix4().compose(new THREE.Vector3(...(o.p || [0, 0, 0])), new THREE.Quaternion().setFromEuler(new THREE.Euler(...(o.r || [0, 0, 0]), o.o || 'XYZ')),
    new THREE.Vector3(...(Array.isArray(o.s) ? o.s : [o.s || 1, o.s || 1, o.s || 1])));
  g.applyMatrix4(m); if (m.determinant() < 0) { const a = g.attributes.position.array, n = g.attributes.normal.array, u = g.attributes.uv && g.attributes.uv.array;
    for (let i = 0; i < a.length; i += 9) for (let k = 0; k < 3; k++) { [a[i + k], a[i + 3 + k]] = [a[i + 3 + k], a[i + k]]; [n[i + k], n[i + 3 + k]] = [n[i + 3 + k], n[i + k]]; }
    if (u) for (let i = 0; i < u.length; i += 6) for (let k = 0; k < 2; k++) [u[i + k], u[i + 2 + k]] = [u[i + 2 + k], u[i + k]]; }
  const n = g.attributes.position.count, col = new Float32Array(n * 3), q = new THREE.Color(c); for (let i = 0; i < n; i++) col.set([q.r, q.g, q.b], i * 3);
  g.setAttribute('color', new THREE.BufferAttribute(col, 3)); for (const k of Object.keys(g.attributes)) if (!['position', 'normal', 'color'].includes(k) && !(uv && k === 'uv')) g.deleteAttribute(k);
  return g; }); const out = mergeGeometries(list, false); list.forEach(g => g.dispose()); return out; };
// a soft studio's light painted on a ball: things held in the hand look the same in any room, day or night
let clayTex = null;
S.clay = (o = {}) => { if (!clayTex) clayTex = S.tex(256, 256, (x, w) => {
    let g = x.createLinearGradient(0, 0, 0, w); g.addColorStop(0, '#f4f6fb'); g.addColorStop(0.5, '#b9bcc6'); g.addColorStop(1, '#5b5a68'); x.fillStyle = g; x.fillRect(0, 0, w, w);
    g = x.createRadialGradient(w * .36, w * .27, 0, w * .36, w * .27, w * .42); g.addColorStop(0, 'rgba(255,255,255,1)'); g.addColorStop(.25, 'rgba(255,252,246,.75)'); g.addColorStop(1, 'rgba(255,255,255,0)'); x.fillStyle = g; x.fillRect(0, 0, w, w);
    g = x.createRadialGradient(w / 2, w / 2, w * .36, w / 2, w / 2, w * .5); g.addColorStop(0, 'rgba(120,150,210,0)'); g.addColorStop(.7, 'rgba(150,180,240,.35)'); g.addColorStop(1, 'rgba(190,210,255,.6)'); x.fillStyle = g; x.fillRect(0, 0, w, w); });
  return S.keep(new THREE.MeshMatcapMaterial(Object.assign({matcap: clayTex, vertexColors: true}, o))); };
S.matt = (o = {}) => S.keep(new THREE.MeshStandardMaterial(Object.assign({vertexColors: true, roughness: .7}, o)));
let softTex = null;
S.soft = () => softTex || (softTex = S.tex(128, 128, (x, w) => { const g = x.createRadialGradient(w / 2, w / 2, 0, w / 2, w / 2, w / 2);
  g.addColorStop(0, 'rgba(255,255,255,1)'); g.addColorStop(.35, 'rgba(255,255,255,.55)'); g.addColorStop(.7, 'rgba(255,255,255,.14)'); g.addColorStop(1, 'rgba(255,255,255,0)'); x.fillStyle = g; x.fillRect(0, 0, w, w); }));
S.glow = (color, size, o = {}) => { const s = new THREE.Sprite(new THREE.SpriteMaterial({map: S.soft(), color, transparent: true, opacity: o.a == null ? .8 : o.a, blending: THREE.AdditiveBlending, depthWrite: false, depthTest: o.test !== false, fog: false}));
  s.scale.setScalar(size); return s; };
// a small sign in the world: {bg, fg, h: its height in metres}
S.label = (text, o = {}) => { const px_ = 44, c = document.createElement('canvas'), x = c.getContext('2d'), f = '600 ' + px_ + 'px "Geist","Inter","Segoe UI",system-ui,sans-serif', L = [].concat(text); x.font = f; const w = Math.ceil(Math.max(...L.map(t => x.measureText(t).width))) + 56, h = 26 + L.length * 52; c.width = w; c.height = h; x.font = f; x.textBaseline = 'middle'; x.textAlign = 'center';
  if (o.bg !== null) { x.fillStyle = o.bg || '#ffffff'; x.beginPath(); x.roundRect(2, 2, w - 4, h - 4, 30); x.fill(); } x.fillStyle = o.fg || '#1a1f2b'; L.forEach((t, i) => x.fillText(t, w / 2, 40 + i * 52)); const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace;
  const s = new THREE.Sprite(new THREE.SpriteMaterial({map: t, transparent: true, depthWrite: false, depthTest: o.test !== false, fog: false, toneMapped: false})), k = (o.h || .34) * L.length; s.scale.set(k * w / h, k, 1); s.renderOrder = 12; return s; };
// the soft dark under what moves (the sun's own shadows are drawn once): one mesh for all of a game's
S.shades = (n, dark) => { const g = new THREE.PlaneGeometry(1, 1); g.rotateX(-Math.PI / 2);
  const m = new THREE.InstancedMesh(g, new THREE.MeshBasicMaterial({map: S.soft(), color: 0x000000, transparent: true, opacity: dark || .5, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -2}), n);
  m.frustumCulled = false; m.renderOrder = 1; const M = new THREE.Matrix4(); for (let i = 0; i < n; i++) m.setMatrixAt(i, M.makeScale(0, 0, 0)); S.g.add(m);
  m.put = (i, x, y, z, w, d) => { M.makeScale(w, 1, d || w); M.setPosition(x, y, z); m.setMatrixAt(i, M); m.instanceMatrix.needsUpdate = true; }; return m; };

// ---------------------------------------------------------------- particles: one draw for all, foam and frost, sparks and paper
// kind: 0 soft, 1 a foam ball, 2 a spark, 3 paper, 4 a snowflake, 5 a ring; add: 0 covers .. 1 only lightens
function makeFx(n) {
  const pos = new Float32Array(n * 3), col = new Float32Array(n * 4), dat = new Float32Array(n * 4), P = [];
  const g = new THREE.BufferGeometry(), at = (k, a, s) => { const b = new THREE.BufferAttribute(a, s); b.setUsage(THREE.DynamicDrawUsage); g.setAttribute(k, b); return b; };
  const ap = at('position', pos, 3), ac = at('aCol', col, 4), ad = at('aDat', dat, 4);
  const mat = new THREE.ShaderMaterial({transparent: true, depthWrite: false, blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneMinusSrcAlphaFactor, uniforms: {k: {value: 500}},
    vertexShader: 'attribute vec4 aCol,aDat;varying vec4 c;varying vec3 d;uniform float k;void main(){c=aCol;d=aDat.yzw;vec4 m=modelViewMatrix*vec4(position,1.);gl_Position=projectionMatrix*m;gl_PointSize=min(420.,aDat.x*k/max(.12,-m.z));}',
    fragmentShader: `varying vec4 c;varying vec3 d;
void main(){vec2 p=gl_PointCoord-.5;float s=sin(d.x),q=cos(d.x);p=mat2(q,-s,s,q)*p;float r=length(p)*2.,a=0.;vec3 o=c.rgb;int k=int(d.y+.5);
if(k==0){a=max(0.,1.-r);a=a*a*(3.-2.*a);}
else if(k==1){a=1.-smoothstep(.86,.98,r);vec2 u=gl_PointCoord*2.-1.;float z=sqrt(max(0.,1.-dot(u,u)));o*=.62+.42*clamp(dot(vec3(u.x,-u.y,z),normalize(vec3(-.4,.8,.6))),0.,1.)+.12*pow(1.-z,2.);}
else if(k==2){vec2 u=abs(p)*2.;a=clamp(.055/(u.x*u.y*9.+.05)-.2,0.,1.)*max(0.,1.-r);a=clamp(a*1.6+max(0.,.5-r),0.,1.);}
else if(k==3){a=step(abs(p.x),.34)*step(abs(p.y),.2);o*=.8+.2*sin(d.x*3.);}
else if(k==4){float t=atan(p.y,p.x),w=mod(t+.5236,1.0472)-.5236;vec2 u=vec2(cos(w),abs(sin(w)))*r;a=(1.-smoothstep(.03,.09,u.y))*step(u.x,.95);float b=abs(u.y-abs(u.x-.6)*.9);a=max(a,(1.-smoothstep(.02,.07,b))*step(abs(u.x-.68),.16));}
else{a=smoothstep(.74,.86,r)*(1.-smoothstep(.9,1.,r));}
a*=c.a;if(a<.004)discard;gl_FragColor=vec4(o,1.);
#include <tonemapping_fragment>
#include <colorspace_fragment>
gl_FragColor=vec4(gl_FragColor.rgb*a,a*(1.-d.z));}`});
  const m = new THREE.Points(g, mat); m.frustumCulled = false; m.renderOrder = 20; g.setDrawRange(0, 0);
  const C = new THREE.Color();
  return {m, P, room: () => n - P.length,
    // one: where, how fast, for how long, how big (from, to), its colour, its kind; drag, gravity
    add(o) { if (P.length >= n) P.shift(); C.set(o.c == null ? 0xffffff : o.c); P.push({x: o.x, y: o.y, z: o.z, u: o.u || 0, v: o.v || 0, w: o.w || 0, t: 0, d: o.d || 1, s0: o.s || .1, s1: o.s1 == null ? (o.s || .1) : o.s1,
      r: C.r, g: C.g, b: C.b, a: o.a == null ? 1 : o.a, rot: o.rot == null ? S.rnd() * 6 : o.rot, vr: o.vr || 0, k: o.k || 0, add: o.add || 0, dr: o.dr || 0, gr: o.gr || 0, in: o.in || 0, fl: o.fl}); },
    burst(n, o) { for (let i = 0; i < n; i++) { const a = S.rnd() * 6.283, e = Math.acos(1 - 2 * S.rnd()), v = (o.sp || 1) * (.35 + .65 * S.rnd()), se = Math.sin(e);
      this.add(Object.assign({}, o, {x: o.x + (o.jit || 0) * (S.rnd() - .5), y: o.y + (o.jit || 0) * (S.rnd() - .5), z: o.z + (o.jit || 0) * (S.rnd() - .5),
        u: (o.u || 0) + Math.cos(a) * se * v, v: (o.v || 0) + Math.cos(e) * v, w: (o.w || 0) + Math.sin(a) * se * v, d: (o.d || 1) * (.6 + .8 * S.rnd()), s: (o.s || .1) * (.6 + .8 * S.rnd()), c: Array.isArray(o.c) ? S.pick(o.c) : o.c, vr: (o.vr || 0) * (S.rnd() - .5) * 2})); } },
    tick(dt) { for (let i = P.length - 1; i >= 0; i--) { const p = P[i]; p.t += dt; if (p.t >= p.d) { P[i] = P[P.length - 1]; P.pop(); continue; }
      const k = p.dr ? Math.exp(-p.dr * dt) : 1; p.u *= k; p.v = p.v * k - p.gr * dt; p.w *= k; p.x += p.u * dt; p.y += p.v * dt; p.z += p.w * dt; p.rot += p.vr * dt; if (p.fl != null && p.y < p.fl) { p.y = p.fl; p.v = 0; p.u *= .9; p.w *= .9; p.vr = 0; } } },
    draw() { mat.uniforms.k.value = R.domElement.height / (2 * Math.tan(cam.fov * Math.PI / 360));
      for (let i = 0; i < P.length; i++) { const p = P[i], f = p.t / p.d, i3 = i * 3, i4 = i * 4; pos[i3] = p.x; pos[i3 + 1] = p.y; pos[i3 + 2] = p.z; col[i4] = p.r; col[i4 + 1] = p.g; col[i4 + 2] = p.b;
        col[i4 + 3] = p.a * (p.in && f < p.in ? f / p.in : 1 - Math.max(0, (f - .45) / .55)); dat[i4] = p.s0 + (p.s1 - p.s0) * (1 - (1 - f) * (1 - f)); dat[i4 + 1] = p.rot; dat[i4 + 2] = p.k; dat[i4 + 3] = p.add; }
      g.setDrawRange(0, P.length); if (P.length || m.userData.had) { ap.needsUpdate = ac.needsUpdate = ad.needsUpdate = true; } m.userData.had = P.length > 0; m.visible = P.length > 0; }};
}

// ---------------------------------------------------------------- people: the 3D's own, whatever they come to look like
// (24 Dec: everybody is one mesh there, drawn for whoever hangs under the building's root, which is mirrored: g is
// the game's own group, in the world's metres, facing +z; the person is set to it before each picture)
const folk = W.folk || null, crowd = new THREE.Group(); let figs = [];
function follow() { for (const f of figs) { let v = f.g.visible; for (let p = f.g.parent; p && v; p = p.parent) v = p.visible; f.o.visible = v; if (!v) continue; f.g.updateWorldMatrix(true, false); const e = f.g.matrixWorld.elements, s = Math.hypot(e[0], e[1], e[2]); f.o.position.set(-e[12], e[13], e[14]); f.o.rotation.set(0, Math.atan2(-e[8], e[10]), 0); f.o.scale.setScalar(s); } }
// (the 3D is mirrored on x once, and a person with it: what a game calls the right hand, at -x of the group it moves, is the
// left one of whoever is drawn there -- until 24 Dec, 14:00 a bat, a can and a spanner hung beside the other hand)
const OTHER = {L: 'R', R: 'L'}, mx = p => p && [-p[0], p[1], p[2]], crossed = at => { const q = {}; for (const h of ['L', 'R']) if (at[h]) { const a = at[h], b = Object.assign({}, a); for (const n of ['p', 'e', 'f', 'b']) if (a[n]) b[n] = mx(a[n]); q[OTHER[h]] = b; } return q; };
S.figure = (k, opt = {}) => {
  const g = new THREE.Group(), n = folk && folk.ready() ? folk.count() : 0;
  if (n) { const o = new THREE.Object3D(); folk.add(o, ((k % n) + n) % n, false, opt.seed == null ? k * 977 + 3 : opt.seed); crowd.add(o); const f = {g, o, kind: 'folk', stride: folk.stride(o), held: false,
      walk(ph, a, more) { folk.walk(o, ph, a, more && more.hold ? Object.assign({}, more, {hold: [...more.hold].map(h => OTHER[h] || h).join('')}) : more); }, pose(kind, c) { folk.pose(o, kind, c); f.held = false; }, look(d) { folk.look(o, d); }, reach(at, c) { if (folk.reach) folk.reach(o, crossed(at), c); f.held = true; }, hand: s => { const h = folk.hand && folk.hand(o, OTHER[s]); return h ? h.map(mx) : null; }, eyes: () => mx(folk.eyes ? folk.eyes(o) : null), drop() { folk.drop(o); o.removeFromParent(); figs = figs.filter(x => x !== f); g.removeFromParent(); }};
    f.walk(0, 0); figs.push(f); return f; }
  let o = null; { const c = [0x2f6f8f, 0x8a5a32, 0x4b7a4b, 0x6b4b8a][k % 4], q = [];
    for (const s of [-1, 1]) q.push([new THREE.CapsuleGeometry(.075, .62, 4, 10), 0x2a3244, {p: [s * .1, .42, 0]}], [new THREE.CapsuleGeometry(.055, .46, 4, 10), c, {p: [s * .27, 1.1, 0], r: [0, 0, s * .12]}], [new RoundedBoxGeometry(.13, .09, .27, 2, .04), 0xf0ece4, {p: [s * .1, .05, .05]}]);
    q.push([new THREE.CapsuleGeometry(.2, .36, 6, 18), c, {p: [0, 1.14, 0], s: [1, 1, .72]}], [new THREE.SphereGeometry(.135, 24, 18), 0xc99a74, {p: [0, 1.6, 0]}], [new THREE.SphereGeometry(.145, 24, 14, 0, 6.3, 0, 1.6), 0x2a1c14, {p: [0, 1.62, -.012]}]);
    o = new THREE.Mesh(S.build(q), S.matt()); }
  g.add(o); const nil = () => {}; return {g, o, kind: 'plain', stride: 1.4, held: false, walk(ph, a) { o.position.y = Math.abs(Math.sin(ph)) * .035 * a; }, pose: nil, look: nil, reach: nil, hand: () => null, drop() { drop(g); }};
};

// ---------------------------------------------------------------- sound: made here, nothing fetched
const A = {c: null, out: null, noise: null}, book = {}, reel = [];
function wake() { if (S.film || S.quick) return null; if (!A.c) { const C = window.AudioContext || window.webkitAudioContext; if (!C) return null;
    try { A.c = new C(); } catch (e) { return null; } desk(A, A.c); }
  if (A.c.state === 'suspended') A.c.resume().catch(() => {}); return A.c; }
function desk(a, c) { const k = c.createDynamicsCompressor(); k.threshold.value = -16; k.ratio.value = 5; a.out = c.createGain(); a.out.gain.value = kept.mute && !S.film ? 0 : .85; a.out.connect(k); k.connect(c.destination);
  const n = c.createBuffer(1, c.sampleRate, c.sampleRate), d = n.getChannelData(0); let s = 7; for (let i = 0; i < d.length; i++) { s = (s * 16807) % 2147483647; d[i] = s / 1073741823.5 - 1; } a.noise = n; }
// what the recipes are made of: a tone and a breath of noise
function tone(c, o, t, f, d, v, x = {}) { const s = c.createOscillator(), g = c.createGain(); s.type = x.type || 'sine'; s.frequency.setValueAtTime(f, t); if (x.to) s.frequency.exponentialRampToValueAtTime(x.to, t + (x.glide || d)); if (x.via) x.via.forEach(([k, q]) => s.frequency.linearRampToValueAtTime(q, t + k * d));
  g.gain.setValueAtTime(.0001, t); g.gain.linearRampToValueAtTime(v, t + (x.a || .004)); if (x.hold) g.gain.setValueAtTime(v, t + x.hold); g.gain.exponentialRampToValueAtTime(.0001, t + d); let e = s;
  if (x.lp || x.bp) { const q = c.createBiquadFilter(); q.type = x.bp ? 'bandpass' : 'lowpass'; q.frequency.value = x.bp || x.lp; q.Q.value = x.q || .8; e.connect(q); e = q; } e.connect(g); g.connect(o); s.start(t); s.stop(t + d + .03); }
function hiss(c, o, t, d, v, f, x = {}) { const s = c.createBufferSource(), q = c.createBiquadFilter(), g = c.createGain(); s.buffer = (c === A.c ? A : S.tape).noise; s.loop = true; q.type = x.type || 'bandpass'; q.Q.value = x.q || 1; q.frequency.setValueAtTime(f, t); if (x.to) q.frequency.exponentialRampToValueAtTime(x.to, t + d);
  g.gain.setValueAtTime(.0001, t); g.gain.linearRampToValueAtTime(v, t + (x.a || .003)); if (x.hold) g.gain.setValueAtTime(v, t + x.hold); g.gain.exponentialRampToValueAtTime(.0001, t + d); s.connect(q); q.connect(g); g.connect(o); s.start(t, (f * 7.13 + d * 31) % .8); s.stop(t + d + .03); }
S.tone = tone; S.hiss = hiss; S.sounds = o => Object.assign(book, o);
S.sounds({
  tap: (c, o, t) => { tone(c, o, t, 620, .07, .16, {to: 860}); },
  go: (c, o, t) => { [392, 523, 784].forEach((f, i) => tone(c, o, t + i * .07, f, .28, .13, {type: 'triangle'})); },
  star: (c, o, t, x) => { const f = 660 * Math.pow(1.26, x.n || 0); tone(c, o, t, f, .5, .2, {type: 'triangle'}); tone(c, o, t, f * 2, .35, .08); hiss(c, o, t, .12, .05, 6000); },
  // a small dhol: the deep side and the sharp side
  dhol: (c, o, t, x) => { const p = x.p || 'D.kD.k.D'; [...p].forEach((h, i) => { const q = t + i * (x.b || .11); if (h === 'D') { tone(c, o, q, 150, .26, .5, {to: 62, glide: .12}); hiss(c, o, q, .03, .12, 900); } else if (h === 'k') { tone(c, o, q, 420, .09, .16, {to: 330, type: 'triangle'}); hiss(c, o, q, .05, .16, 2600, {q: 2}); } }); },
  win: (c, o, t) => { [523, 659, 784, 1047].forEach((f, i) => { tone(c, o, t + i * .1, f, .5, .15, {type: 'triangle'}); tone(c, o, t + i * .1, f / 2, .4, .08); }); },
  lose: (c, o, t) => { [392, 370, 349, 262].forEach((f, i) => tone(c, o, t + i * .17, f, .4, .15, {type: 'triangle', to: f * .97})); },
  tick: (c, o, t) => { tone(c, o, t, 1500, .03, .06, {type: 'square'}); },
});
// at: where in the world (then it comes from there, duller from behind or past a wall); v: how loud
S.play = (name, x = {}) => { if (S.quick || !book[name]) return;
  let pan = 0, v = x.v == null ? 1 : x.v, lp = 0;
  if (x.at) { const e = cam.matrixWorld.elements, dx = x.at.x - cam.position.x, dy = x.at.y - cam.position.y, dz = x.at.z - cam.position.z, d = Math.hypot(dx, dy, dz) || .01;
    pan = clamp((dx * e[0] + dy * e[1] + dz * e[2]) / d, -1, 1) * Math.min(1, d / 1.2) * .92; const ahead = -(dx * e[8] + dy * e[9] + dz * e[10]) / d; v *= Math.min(1, 1 / (1 + Math.pow(d / (x.far || 5), 1.6)));
    if (ahead < -.2) lp = 2600; if (x.wall) lp = lp ? 900 : 1300; if (v < .012) return; }
  const ev = {name, t: S.t, pan, v, lp, x};
  if (S.film) { reel.push(ev); return; }
  const c = wake(); if (!c || kept.mute || c.state === 'closed') return; sound(c, A.out, c.currentTime + .004 + (x.wait || 0), ev); };
function sound(c, out, t, ev) { const g = c.createGain(); g.gain.value = ev.v; let e = g; if (ev.lp) { const q = c.createBiquadFilter(); q.type = 'lowpass'; q.frequency.value = ev.lp; e.connect(q); e = q; }
  if (ev.pan && c.createStereoPanner) { const p = c.createStereoPanner(); p.pan.value = ev.pan; e.connect(p); e = p; } e.connect(out); try { book[ev.name](c, g, t, ev.x); } catch (er) {} }
S.buzz = p => { if (S.film || S.quick || S.robot) return; try { if (navigator.vibrate && !kept.mute) navigator.vibrate(p); } catch (e) {} };
async function sound64() {                             // the film's own sound, as a WAV
  const rate = 44100, n = Math.max(1, Math.ceil((S.t - S.t0 + 1.2) * rate)), c = new OfflineAudioContext(2, n, rate); S.tape = {}; desk(S.tape, c); S.tape.out.gain.value = .85;
  for (const ev of reel) sound(c, S.tape.out, ev.t - S.t0 + (ev.x.wait || 0), ev);
  const b = await c.startRendering(), L = b.getChannelData(0), Q = b.getChannelData(1), u = new Uint8Array(44 + n * 4), d = new DataView(u.buffer), w = (o, s) => [...s].forEach((h, i) => d.setUint8(o + i, h.charCodeAt(0)));
  w(0, 'RIFF'); d.setUint32(4, 36 + n * 4, true); w(8, 'WAVEfmt '); d.setUint32(16, 16, true); d.setUint16(20, 1, true); d.setUint16(22, 2, true); d.setUint32(24, rate, true); d.setUint32(28, rate * 4, true); d.setUint16(32, 4, true); d.setUint16(34, 16, true); w(36, 'data'); d.setUint32(40, n * 4, true);
  for (let i = 0; i < n; i++) { d.setInt16(44 + i * 4, clamp(L[i], -1, 1) * 32767, true); d.setInt16(46 + i * 4, clamp(Q[i], -1, 1) * 32767, true); }
  let s = ''; for (let i = 0; i < u.length; i += 32768) s += String.fromCharCode.apply(null, u.subarray(i, i + 32768)); return btoa(s); }
// ---------------------------------------------------------------- a floor, measured once: where one can stand, what stops foam or a ball
// (cells of 15 cm: h what is solid and how high, g what is glass, u what hangs high on a wall, wall 1 solid 2 glass)
const {MX, cx, cz, LEVEL, D} = T, C = .15, maps = {};
const wx = x => MX * (x - cx), wz = z => z - cz, px = X => cx + MX * X, pz = Z => Z + cz;
Object.assign(S, {wx, wz, px, pz});
function measure(l, out_, box) {
  const id = l + ':' + (box || ''); if (maps[id]) return maps[id];
  const [bx, bz, bw, bd] = box || W.BUILDING, xa = Math.min(wx(bx), wx(bx + bw)) - .6, za = wz(bz) - .6, nx = Math.ceil((bw + 1.2) / C), nz = Math.ceil((bd + 1.2) / C), N = nx * nz;
  const h = new Float32Array(N), g = new Float32Array(N), u = new Uint8Array(N), wall = new Uint8Array(N), out = new Uint8Array(N), at = (X, Z) => { const i = Math.floor((X - xa) / C), j = Math.floor((Z - za) / C); return i < 0 || j < 0 || i >= nx || j >= nz ? -1 : j * nx + i; };
  const y0 = l * LEVEL, rooms = D.rooms.filter(r => (r.level || 0) === l && r.w > 0), shut = rooms.filter(r => out_ && out_.test(r.name));
  for (let j = 0; j < nz; j++) for (let i = 0; i < nx; i++) { const x = px(xa + (i + .5) * C), z = pz(za + (j + .5) * C), k = j * nx + i;
    if (x < bx || x > bx + bw || z < bz || z > bz + bd || !W.walkable(l, x, z) || shut.some(r => x > r.x && x < r.x + r.w && z > r.z && z < r.z + r.d)) out[k] = 1; }
  // walls and glass, as the walk has them
  const segs = W.floorSegs(l);
  for (const s of segs) { const X1 = wx(s[0]), Z1 = wz(s[1]), X2 = wx(s[2]), Z2 = wz(s[3]), L = Math.hypot(X2 - X1, Z2 - Z1), n = Math.max(1, Math.ceil(L / (C * .5)));
    for (let i = 0; i <= n; i++) { const k = at(X1 + (X2 - X1) * i / n, Z1 + (Z2 - Z1) * i / n); if (k < 0) continue; if (s[8]) { wall[k] = 1; h[k] = Math.max(h[k], s[9]); } else { wall[k] = wall[k] || 2; g[k] = Math.max(g[k], s[9]); } } }
  // what stands on the floor: every triangle between the ankle and the head
  const doors = rooms.map(r => { try { return Object.assign({name: r.name}, window.__rooms.door(r.name)); } catch (e) { return {}; } }).filter(q => q.p);
  const v = new THREE.Vector3(), M = new THREE.Matrix4(), IM = new THREE.Matrix4(); let P = new Float32Array(3000);
  T.root.updateMatrixWorld(true); const X0 = Math.min(wx(bx), wx(bx + bw)) - .3, X1 = X0 + bw + .6, Z0 = wz(bz) - .3, Z1 = Z0 + bd + .6, bb = new THREE.Box3();
  T.root.traverseVisible(o => { if (!o.isMesh || !o.geometry || !o.geometry.attributes.position || o.userData.person || o.isSkinnedMesh || o.geometry.attributes.aW) return; const m = Array.isArray(o.material) ? o.material[0] : o.material; if (!m || m.blending === THREE.AdditiveBlending || (m.transparent && m.opacity < .12) || m.visible === false) return;
    if (!o.isInstancedMesh) { if (!o.geometry.boundingBox) o.geometry.computeBoundingBox(); bb.copy(o.geometry.boundingBox).applyMatrix4(o.matrixWorld); if (bb.max.y - y0 < .24 || bb.min.y - y0 > 2.9 || bb.max.x < X0 || bb.min.x > X1 || bb.max.z < Z0 || bb.min.z > Z1) return; }
    const T_ = m.transparent && m.opacity < .75 ? g : h, p = o.geometry.attributes.position, ix = o.geometry.index, n = p.count, tn = (ix ? ix.count : n) / 3; if (n * 3 > P.length) P = new Float32Array(n * 3);
    for (let q = 0; q < (o.isInstancedMesh ? o.count : 1); q++) { M.copy(o.matrixWorld); if (o.isInstancedMesh) { o.getMatrixAt(q, IM); M.multiply(IM); }
      for (let i = 0; i < n; i++) { v.fromBufferAttribute(p, i).applyMatrix4(M); P[i * 3] = v.x; P[i * 3 + 1] = v.y - y0; P[i * 3 + 2] = v.z; }
      for (let t = 0; t < tn; t++) { const a = (ix ? ix.getX(t * 3) : t * 3) * 3, b = (ix ? ix.getX(t * 3 + 1) : t * 3 + 1) * 3, c = (ix ? ix.getX(t * 3 + 2) : t * 3 + 2) * 3;
        const lo = Math.min(P[a + 1], P[b + 1], P[c + 1]), hi = Math.max(P[a + 1], P[b + 1], P[c + 1]); if (lo > 2.88 || hi < .24) continue; if (lo > 1.7) { if (hi > 1.95) { const k = at((P[a] + P[b] + P[c]) / 3, (P[a + 2] + P[b + 2] + P[c + 2]) / 3); if (k >= 0) u[k] = 1; for (const e of [a, b, c]) { const k2 = at(P[e], P[e + 2]); if (k2 >= 0) u[k2] = 1; } } continue; }
        const e = Math.max(Math.abs(P[a] - P[b]) + Math.abs(P[a + 2] - P[b + 2]), Math.abs(P[b] - P[c]) + Math.abs(P[b + 2] - P[c + 2]), Math.abs(P[a] - P[c]) + Math.abs(P[a + 2] - P[c + 2]), (hi - lo) * .5), w = Math.min(160, Math.ceil(e / (C * .8)));
        if (w <= 1) { const k = at((P[a] + P[b] + P[c]) / 3, (P[a + 2] + P[b + 2] + P[c + 2]) / 3); if (k >= 0) T_[k] = Math.max(T_[k], Math.min(2.9, hi)); continue; }
        for (let i = 0; i <= w; i++) for (let j = 0; j <= w - i; j++) { const s = i / w, r = j / w, y = P[a + 1] + (P[b + 1] - P[a + 1]) * s + (P[c + 1] - P[a + 1]) * r; if (y < .24 || y > 2.95) continue;
          const k = at(P[a] + (P[b] - P[a]) * s + (P[c] - P[a]) * r, P[a + 2] + (P[b + 2] - P[a + 2]) * s + (P[c + 2] - P[a + 2]) * r); if (k >= 0) T_[k] = Math.max(T_[k], lo < 1.7 && hi > 1.7 && y > 1.4 ? 2.9 : y); } } } });
  // the doors stand open: whatever leaf is drawn in a doorway is no wall
  const clear = (X, Z, r) => { for (let dz = -r; dz <= r; dz += C * .6) for (let dx = -r; dx <= r; dx += C * .6) { if (dx * dx + dz * dz > r * r) continue; const k = at(X + dx, Z + dz); if (k >= 0 && !wall[k]) h[k] = g[k] = 0; } };
  for (const q of doors) for (let s = -.8; s <= .8; s += .1) for (const e of [-.2, 0, .2]) clear(wx(q.p[0] + q.n[0] * s - q.n[1] * e), wz(q.p[1] + q.n[1] * s + q.n[0] * e), .2);
  const m = maps[id] = {l, y0, xa, za, nx, nz, N, h, g, u, wall, out, at, clear, rooms, doors, segs, d: new Float32Array(N), f: new Float32Array(N)};
  m.h0 = h.slice(); remeasure(m); return m;
}
// how far every point is from what stops a walker (d) and a jinn, who floats over the desks (f)
function far(m, solid, to) { const {nx, nz, N} = m, D1 = 1, D2 = 1.4142; for (let k = 0; k < N; k++) to[k] = solid(k) ? 0 : 1e4;
  for (let j = 0; j < nz; j++) for (let i = 0; i < nx; i++) { const k = j * nx + i; let v = to[k]; if (!v) continue; if (i) v = Math.min(v, to[k - 1] + D1); else v = Math.min(v, D1); if (j) { v = Math.min(v, to[k - nx] + D1); if (i) v = Math.min(v, to[k - nx - 1] + D2); if (i < nx - 1) v = Math.min(v, to[k - nx + 1] + D2); } else v = Math.min(v, D1); to[k] = v; }
  for (let j = nz - 1; j >= 0; j--) for (let i = nx - 1; i >= 0; i--) { const k = j * nx + i; let v = to[k]; if (v) { if (i < nx - 1) v = Math.min(v, to[k + 1] + D1); else v = Math.min(v, D1); if (j < nz - 1) { v = Math.min(v, to[k + nx] + D1); if (i) v = Math.min(v, to[k + nx - 1] + D2); if (i < nx - 1) v = Math.min(v, to[k + nx + 1] + D2); } else v = Math.min(v, D1); } to[k] = v; }
  for (let k = 0; k < N; k++) to[k] = Math.max(0, to[k] * C - C * .5); }
function remeasure(m) { const {h, g, wall, out} = m; far(m, k => out[k] || wall[k] || h[k] > .3 || g[k] > .3, m.d); far(m, k => out[k] || wall[k] === 1 || h[k] > 1.5 || g[k] > 1.5 || (wall[k] === 2 && g[k] > 1.2), m.f); }
const cell = (m, X, Z) => m.at(X, Z);
// a field's value between its cells, and which way it grows
function lerpAt(m, a, X, Z) { const u = (X - m.xa) / C - .5, w = (Z - m.za) / C - .5, i = Math.floor(u), j = Math.floor(w); if (i < 0 || j < 0 || i >= m.nx - 1 || j >= m.nz - 1) return 0; const s = u - i, t = w - j, k = j * m.nx + i;
  return (a[k] * (1 - s) + a[k + 1] * s) * (1 - t) + (a[k + m.nx] * (1 - s) + a[k + m.nx + 1] * s) * t; }
function pushOut(m, a, p, r) { for (let n = 0; n < 4; n++) { const v = lerpAt(m, a, p.x, p.z); if (v >= r) return; const e = C * .9; let gx = lerpAt(m, a, p.x + e, p.z) - lerpAt(m, a, p.x - e, p.z), gz = lerpAt(m, a, p.x, p.z + e) - lerpAt(m, a, p.x, p.z - e); const L = Math.hypot(gx, gz); if (L < 1e-5) return; const s = Math.min(.08, r - v + .002); p.x += gx / L * s; p.z += gz / L * s; } }
// is the way between two points clear of what is taller than the line (glass is seen through, foam is not)
function clearLine(m, x0, y0, z0, x1, y1, z1, glassStops) { const L = Math.hypot(x1 - x0, z1 - z0), n = Math.ceil(L / .11); for (let i = 1; i < n; i++) { const s = i / n, k = m.at(x0 + (x1 - x0) * s, z0 + (z1 - z0) * s); if (k < 0) return false; const y = y0 + (y1 - y0) * s; if (m.h[k] > y || (glassStops && m.g[k] > y)) return false; } return true; }
// the way to a place from everywhere: the steps to it, spread cell by cell
function flow(m, a, r, X, Z, dist) { const {nx, nz, N} = m, F = dist && dist.length === N ? dist : new Uint16Array(N); F.fill(65535); let q = [], k0 = m.at(X, Z); if (k0 < 0) return F;
  if (a[k0] < r) { let bd = 1e9, b = k0; const i0 = k0 % nx, j0 = (k0 - i0) / nx; for (let dj = -14; dj <= 14; dj++) for (let di = -14; di <= 14; di++) { const i = i0 + di, j = j0 + dj; if (i < 1 || j < 1 || i >= nx - 1 || j >= nz - 1) continue; const k = j * nx + i, e = di * di + dj * dj; if (a[k] >= r && e < bd) { bd = e; b = k; } } k0 = b; }
  const B = []; F[k0] = 0; (B[0] = []).push(k0); const st = [[1, 2], [-1, 2], [nx, 2], [-nx, 2], [nx + 1, 3], [nx - 1, 3], [-nx + 1, 3], [-nx - 1, 3]];
  for (let v = 0; v < B.length; v++) { const c = B[v]; if (!c) continue; for (let e = 0; e < c.length; e++) { const k = c[e]; if (F[k] !== v) continue; for (let s = 0; s < 8; s++) { const q2 = k + st[s][0]; if (q2 < 0 || q2 >= N || a[q2] < r) continue; const w = v + st[s][1] + (a[q2] < r + .16 ? 2 : 0); if (w < F[q2]) { F[q2] = w; (B[w] || (B[w] = [])).push(q2); } } } B[v] = null; }
  return F; }
// which way to go from here: some steps down the field, the furthest that is straight
function steer(m, a, r, F, x, z, out, reach) { let k = m.at(x, z); if (k < 0) return 65535; const nx = m.nx;
  if (F[k] === 65535) { let b = 65535, bk = k; for (let dj = -4; dj <= 4; dj++) for (let di = -4; di <= 4; di++) { const q = k + dj * nx + di; if (q >= 0 && q < m.N && F[q] < b) { b = F[q]; bk = q; } } if (b === 65535) return b; k = bk; }
  const d0 = F[k]; let bx = m.xa + (k % nx + .5) * C, bz = m.za + (Math.floor(k / nx) + .5) * C;
  for (let s = 0; s < (reach || 12) && F[k] > 0; s++) { let b = F[k], bk = -1; for (const q of [k + 1, k - 1, k + nx, k - nx, k + nx + 1, k + nx - 1, k - nx + 1, k - nx - 1]) if (q >= 0 && q < m.N && F[q] < b) { b = F[q]; bk = q; } if (bk < 0) break; k = bk; const X = m.xa + (k % nx + .5) * C, Z = m.za + (Math.floor(k / nx) + .5) * C;
    let ok = true; const L = Math.hypot(X - x, Z - z), n = Math.ceil(L / .14); for (let i = 1; i <= n && ok; i++) ok = lerpAt(m, a, x + (X - x) * i / n, z + (Z - z) * i / n) >= r * .82; if (!ok) break; bx = X; bz = Z; }
  const L = Math.hypot(bx - x, bz - z) || 1; out.x = (bx - x) / L; out.z = (bz - z) / L; return d0; }
S.map = {C, measure, remeasure, lerpAt, pushOut, clearLine, flow, steer};
// a way through the rooms by some points (world metres), kept to the middle of what is free: points every 20 cm, the
// way it goes there (tx, tz) and how far one may stray to the left (lo, under 0) and to the right (hi)
S.route = (m, pts, o = {}) => { const P = [], room = o.room || 1.05, foot = o.foot || .33, F = new Uint16Array(m.N);
  for (let s = 0; s + 1 < pts.length; s++) { const [ax, az] = P.length ? P[P.length - 1] : pts[s], [bx, bz] = pts[s + 1]; let ok = false;
    for (const r of [.95, .75, .6, .48, .4, .34, .29]) { flow(m, m.d, r, bx, bz, F); let k = m.at(ax, az); if (k < 0) break; const nx = m.nx; let bk = -1, bd = 1e9; const R_ = r > .5 ? 8 : 14; for (let b = -R_; b <= R_; b++) for (let a = -R_; a <= R_; a++) { const q = k + b * nx + a, e = a * a + b * b; if (q >= 0 && q < m.N && F[q] < 65535 && e < bd) { bd = e; bk = q; } } if (bk < 0) continue;
      k = bk; if (!P.length) P.push([ax, az]); let left = 6000; while (F[k] > 0 && left--) { let b = F[k], q = -1; for (const e of [1, -1, nx, -nx, nx + 1, nx - 1, -nx + 1, -nx - 1]) if (k + e >= 0 && k + e < m.N && F[k + e] < b) { b = F[k + e]; q = k + e; } if (q < 0) break; k = q; P.push([m.xa + (k % nx + .5) * C, m.za + (Math.floor(k / nx) + .5) * C]); } ok = true; break; }
    if (!ok) { P.push([ax, az]); P.push([bx, bz]); if (o.miss) o.miss(s); } else if (lerpAt(m, m.d, bx, bz) > .25) P.push([bx, bz]); }
  const p = {x: 0, z: 0}, e = C, n0 = P.length; for (let it = 0; it < 90; it++) for (let i = 1; i < n0 - 1; i++) { p.x = P[i][0] * .5 + (P[i - 1][0] + P[i + 1][0]) * .25; p.z = P[i][1] * .5 + (P[i - 1][1] + P[i + 1][1]) * .25; const d = lerpAt(m, m.d, p.x, p.z); if (d < room) { let gx = lerpAt(m, m.d, p.x + e, p.z) - lerpAt(m, m.d, p.x - e, p.z), gz = lerpAt(m, m.d, p.x, p.z + e) - lerpAt(m, m.d, p.x, p.z - e); const L = Math.hypot(gx, gz); if (L > 1e-5) { const q = Math.min(.05, (room - d) * .1); p.x += gx / L * q; p.z += gz / L * q; } } P[i][0] = p.x; P[i][1] = p.z; }
  for (const q of P) { p.x = q[0]; p.z = q[1]; pushOut(m, m.d, p, foot * .95); q[0] = p.x; q[1] = p.z; }
  return S.track(P.map(q => [q[0], m.y0, q[1]]), (x, z, sx, sz) => { let w = 0; while (w < 2.3 && lerpAt(m, m.d, x + sx * (w + .1), z + sz * (w + .1)) >= foot) w += .1; return w; }); };
S.track = (P, wide) => { const D_ = .2, x = [], y = [], z = []; let left = 0; for (let i = 0; i + 1 < P.length; i++) { const a = P[i], b = P[i + 1], L = Math.hypot(b[0] - a[0], b[2] - a[2], b[1] - a[1]); let s = left; for (; s < L; s += D_) { const k = s / L; x.push(mix(a[0], b[0], k)); y.push(mix(a[1], b[1], k)); z.push(mix(a[2], b[2], k)); } left = s - L; }
  const n = x.length, tx = [], tz = [], lo = [], hi = []; for (let i = 0; i < n; i++) { const a = Math.max(0, i - 4), b = Math.min(n - 1, i + 4), L = Math.hypot(x[b] - x[a], z[b] - z[a]) || 1; tx.push((x[b] - x[a]) / L); tz.push((z[b] - z[a]) / L); }
  for (let i = 0; i < n; i++) { lo.push(wide ? -wide(x[i], z[i], tz[i], -tx[i]) : -.25); hi.push(wide ? wide(x[i], z[i], -tz[i], tx[i]) : .25); }
  const ease = (a, f) => { const b = a.map((v, i) => { let q = v; for (let j = -3; j <= 3; j++) if (a[i + j] !== undefined) q = f(q, a[i + j] + (f === Math.min ? 1 : -1) * Math.abs(j) * .06); return q; }); return b; };
  return {n, D: D_, len: (n - 1) * D_, x, y, z, tx, tz, lo: ease(lo, Math.max), hi: ease(hi, Math.min)}; };
// a surface looked for once, as a level starts (never while playing): how far from a point, going that way, something stands
const ray = new THREE.Raycaster();
S.surface = () => { const list = []; root.traverseVisible(o => { if (o.isMesh && !o.isSkinnedMesh && !o.userData.person && o.geometry && o.geometry.attributes.position && o.geometry.attributes.position.array && !o.geometry.attributes.aW && !(o.material && o.material.transparent && o.material.opacity < .12)) list.push(o); });
  return (x, y, z, dx, dy, dz, most) => { ray.set(new THREE.Vector3(x, y, z), new THREE.Vector3(dx, dy, dz).normalize()); ray.far = most || 3; ray.near = 0; const h = ray.intersectObjects(list, false)[0]; return h ? h.distance : null; }; };

// ---------------------------------------------------------------- the 3D lent to a game, and given back as it was
let was = null, hid = new Map(), hidT = 0, liveSeen = null;
const lights = () => [scene.children.find(o => o.isHemisphereLight), scene.children.find(o => o.isDirectionalLight)];
function takeStage() {
  if (was) return true;
  if (T.photoOn()) return false;
  if (st.on) st.exit(true);
  const [hemi, key] = lights();
  was = {view: T.view(), pos: cam.position.clone(), quat: cam.quaternion.clone(), fov: cam.fov, near: cam.near, far: cam.far, tgt: ctl.target.clone(), maxD: ctl.maxDistance, minD: ctl.minDistance, en: ctl.enabled,
    bg: scene.background, env: scene.environment, fog: scene.fog, ex: R.toneMappingExposure, pr: R.getPixelRatio(), step: st.step, l: st.l, p: st.p, hemi, key,
    h: hemi && [hemi.color.getHex(), hemi.groundColor.getHex(), hemi.intensity], k: key && [key.color.getHex(), key.intensity, key.position.clone(), key.target.position.clone(), Object.assign({}, key.shadow.camera)]};
  ctl.enabled = false; st.on = true; st.step = frame; last = 0; root.add(crowd); castOf(false);
  if (S.phone && R.getPixelRatio() > 1.15) R.setPixelRatio(1.15); return true;
}
// (the sun's shadows are drawn once a level: nobody who will move may leave theirs on the floor)
function castOf(on) { for (const m of root.children) if (m.isMesh && m.geometry.attributes && m.geometry.attributes.aW) m.castShadow = on; }
// people, their glows and what the live layer sets again meanwhile: out of sight for the length of a game
function hideLive() { root.traverse(o => { if (!o.visible || hid.has(o) || o.parent === crowd) return; if (o.userData.person || o.isSprite) { hid.set(o, 1); o.visible = false; } }); }
S.hideLive = hideLive;
// a floor (or a place) as the 3D shows it, without leaving the stage
// (a phone lets go of what is not shown; a level of several floors holds them until its end)
const hold = S.hold = on => { if (T.hold) T.hold(on); };
S.scene = view => { const fl = view.startsWith('floor:'), l = fl ? +view.slice(6) : (T.rooms[view] ? T.rooms[view].level || 0 : 0); st.on = fl; st.l = l; try { T.show(view); if (st.ready) st.ready(l); } finally { st.on = true; } hideLive(); };       // (on: the pieces themselves are drawn, as in the walk)
// the building's own walls stand again (from afar those before the camera are cut away)
S.whole = (x, z) => { const X = T.MX * (x - T.cx), Z = z - T.cz, y = st.l * T.LEVEL + 1.6; cam.position.set(X, y, Z); ctl.target.set(X, y, Z - 1); st.p = [x, z]; ctl.dispatchEvent({type: 'change'}); };
S.light = o => { const {hemi, key} = was; if (hemi && o.hemi) { hemi.color.set(o.hemi[0]); hemi.groundColor.set(o.hemi[1]); hemi.intensity = o.hemi[2]; }
  if (key && o.key) { key.color.set(o.key[0]); key.intensity = o.key[1]; } if (o.ex) R.toneMappingExposure = o.ex; if (o.bg !== undefined) scene.background = o.bg; if (o.fog !== undefined) scene.fog = o.fog; };
S.sun = (x, y, z, dx, dy, dz, box) => { const {key} = was; if (!key) return; key.target.position.set(x, y, z); key.position.set(x + dx, y + dy, z + dz); key.target.updateMatrixWorld();
  Object.assign(key.shadow.camera, {left: -box, right: box, top: box, bottom: -box, near: .5, far: Math.hypot(dx, dy, dz) + box * 2.5}); key.shadow.camera.updateProjectionMatrix(); R.shadowMap.needsUpdate = true; };
S.shadowsNow = () => { R.shadowMap.needsUpdate = true; };
// for a camera above the heads: what is long and hangs over them (a pergola's beams, its screen, rails of lamps) is taken away
const beamM = new THREE.Matrix4();
function beams(l) { const b = new THREE.Box3(), y = l * LEVEL; root.updateMatrixWorld(true); const lamp = o => { if (!o.count || o.userData.person || o.geometry.attributes.aW) return; for (let i = 0; i < o.count; i++) { o.getMatrixAt(i, beamM); beamM.premultiply(o.matrixWorld); if (beamM.elements[13] < y + 2.25 || beamM.elements[13] > y + 3.75) return; } if (!hid.has(o)) hid.set(o, 1); };
  root.traverseVisible(o => { if (o.isInstancedMesh && o.parent !== crowd) return lamp(o); if (!o.isMesh || o.isInstancedMesh || o.isSkinnedMesh || o.parent === crowd || !o.geometry || !o.geometry.attributes.position || o.geometry.attributes.aW) return; if (!o.geometry.boundingBox) o.geometry.computeBoundingBox(); b.copy(o.geometry.boundingBox).applyMatrix4(o.matrixWorld);
  if (b.min.y > y + 2.15 && b.max.y < y + 3.75 && (Math.max(b.max.x - b.min.x, b.max.z - b.min.z) > 1.9 || b.max.y - b.min.y < .14) && !hid.has(o)) hid.set(o, 1); }); for (const o of hid.keys()) o.visible = false; }
// a floor's places made one at a time under the waiting card, before it is shown (in one go they held a phone still for
// seconds). first: what the last level held may go as it is shown
S.make = async (l, first) => { hold(true); if (st.make) await st.make(l); if (first) hold(false); };
// several floors for one level: each measured once, then only what differs between them is switched
S.floors = async (list, out_, boxes, high) => { const seen = {}, m = {}, diff = []; let first = true; for (const l of list.slice().reverse()) { await S.make(l, first); first = false; S.scene('floor:' + l); hold(true); if (T.pictures) await T.pictures(); S.whole(17, 28.5); if (high) beams(l); if (list.length > 1) { const a = seen[l] = new Map(); root.traverse(q => { if (q !== crowd && q.parent !== crowd && !(q.geometry && q.geometry.attributes && q.geometry.attributes.aW)) a.set(q, q.visible); }); }
    root.updateMatrixWorld(true); const q = m[l] = measure(l, out_, boxes && boxes[l]); q.h.set(q.h0); remeasure(q); await new Promise(r => setTimeout(r, 0)); }
  if (list.length > 1) for (const q of seen[list[0]].keys()) { const v = {}; let same = true; for (const l of list) { v[l] = !!(seen[l].get(q)); if (v[l] !== v[list[0]]) same = false; } if (!same) diff.push([q, v]); }
  return {m, l: list[0], show(l) { this.l = l; for (const [q, v] of diff) q.visible = v[l]; st.l = l; R.shadowMap.needsUpdate = true; }}; };
// the outer walls between a high camera and whom it follows step aside, looked at some times a second
let seeT = 0; S.see = (x, y, z) => { st.moving = true; ctl.target.set(x, y, z); if (S.t - seeT > .2 || S.t < seeT) { seeT = S.t; ctl.dispatchEvent({type: 'change'}); } };
// the clearest spot in the middle of a room
S.spot = (m, name, o = {}) => { const r = m.rooms.find(q => q.name.replace(/^140-H /, '') === name); if (!r) return null; let b = null, bd = -1e9; for (let z = r.z + .4; z < r.z + r.d - .3; z += .2) for (let x = r.x + .4; x < r.x + r.w - .3; x += .2) { const d = lerpAt(m, m.d, wx(x), wz(z)); if (d < .3) continue; const v = Math.min(o.most || 1.2, d) - Math.hypot(x - (o.x == null ? r.x + r.w / 2 : o.x), z - (o.z == null ? r.z + r.d / 2 : o.z)) * (o.pull || .06); if (v > bd) { bd = v; b = {x: wx(x), z: wz(z), px: x, pz: z, d}; } } return b; };
// a high camera that sees over the walls: from (x, z) turned by yaw, back and up; steeper where something stands between
// (k: 0 as asked .. 1 nearly from above), eased from call to call by the game
S.over_ = (m, x, y, z, yaw, back, up, b1, u1) => { const s = Math.sin(yaw), c = Math.cos(yaw); for (let i = 0; i <= 6; i++) { const k = i / 6, b = mix(back, b1 == null ? .9 : b1, k), u = mix(up, u1 == null ? 7.2 : u1, k); if (clearLine(m, x - s * b, u, z - c * b, x, 1.25, z) && clearLine(m, x - s * b, u, z - c * b, x, .3, z)) return k; } return 1; };
// the side from which a spot is seen best, near a wanted one: tries all round
S.side_ = (m, x, z, yaw, back, up, lows) => { let b = yaw, bd = -1e9; for (let i = 0; i < 24; i++) { const a = yaw + (i % 2 ? 1 : -1) * Math.ceil(i / 2) * Math.PI / 12, X = x - Math.sin(a) * back, Z = z - Math.cos(a) * back; let v = -Math.abs(Math.atan2(Math.sin(a - yaw), Math.cos(a - yaw))) * .35; for (const h of lows) for (const e of [-.4, 0, .4]) if (clearLine(m, X, up, Z, x + Math.cos(a) * e, h, z - Math.sin(a) * e)) v += 1; if (v > bd) { bd = v; b = a; } } return b; };
// the light all round: a small painted sky as large as the 3D's own, so no material is made anew
// (a phone: two colours of it, what a floor and what a ceiling would see; T.air)
S.around = draw => { const w = T.air ? 64 : S.phone ? 256 : 1024, c = document.createElement('canvas'); c.width = w; c.height = w / 2; const g2 = c.getContext('2d', {willReadFrequently: !!T.air}); draw(g2, w, w / 2);
  if (T.air) { const h = w / 2, d = g2.getImageData(0, 0, w, h).data, s = [[0, 0, 0, 0], [0, 0, 0, 0]], lin = v => { v /= 255; return v < .04045 ? v / 12.92 : Math.pow((v + .055) / 1.055, 2.4); };
    for (let y = 0; y < h; y++) { const a = (y + .5) / h * Math.PI, k = Math.abs(Math.sin(a) * Math.cos(a)), q = s[y < h / 2 ? 0 : 1]; for (let x = 0; x < w; x++) { const i = (y * w + x) * 4; for (let j = 0; j < 3; j++) q[j] += lin(d[i + j]) * k; q[3] += k; } }
    T.air(...s.map(q => [q[0] / q[3], q[1] / q[3], q[2] / q[3]])); return; }
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.mapping = THREE.EquirectangularReflectionMapping; const pm = new THREE.PMREMGenerator(R), rt = pm.fromEquirectangular(t); t.dispose(); pm.dispose(); S.keep(rt); scene.environment = rt.texture; };
function giveBack() {
  const w = was; if (!w) return; was = null; crowd.removeFromParent(); castOf(true);
  st.step = w.step; st.on = false; st.hold = false; st.moving = false; st.l = w.l; st.p = w.p; st.keys = {}; st.last = 0; ctl.enabled = w.en;
  if (w.hemi) { w.hemi.color.setHex(w.h[0]); w.hemi.groundColor.setHex(w.h[1]); w.hemi.intensity = w.h[2]; }
  if (w.key) { w.key.color.setHex(w.k[0]); w.key.intensity = w.k[1]; }
  if (T.air) T.air(); scene.background = w.bg; scene.environment = w.env; scene.fog = w.fog; R.toneMappingExposure = w.ex; if (!S.phone && R.getPixelRatio() !== w.pr) R.setPixelRatio(w.pr);
  for (const o of hid.keys()) o.visible = true; hid = new Map();
  cam.fov = w.fov; cam.near = w.near; cam.far = w.far; cam.up.set(0, 1, 0); cam.updateProjectionMatrix();
  hold(false); T.show(w.view);
  if (w.key) { w.key.position.copy(w.k[2]); w.key.target.position.copy(w.k[3]); const b = w.k[4], q = w.key.shadow.camera; for (const k of ['left', 'right', 'top', 'bottom', 'near', 'far']) q[k] = b[k]; q.updateProjectionMatrix(); }
  ctl.minDistance = w.minD; ctl.maxDistance = w.maxD; ctl.target.copy(w.tgt); cam.position.copy(w.pos); cam.quaternion.copy(w.quat); ctl.update();
  R.shadowMap.needsUpdate = true; T.invalidate(1200);
}

// ---------------------------------------------------------------- the clock
let last = 0, acc = 0, still = 0, paused = false, ready = false, quake = 0;
S.freeze = s => { still = Math.max(still, s); };
S.shake = a => { quake = Math.max(quake, a); };
S.slow = 1;                                             // a moment made longer (1: as it is)
function tick(dt) {
  if (still > 0) { still -= dt; return; }
  dt *= S.slow; S.t += dt; work(dt); if (cur) { cur.game.tick(dt); if (S.fx) S.fx.tick(dt); }
}
const _e = new THREE.Euler();
function draw(k, dt) {
  if (!cur) return;
  if (S.who) st.p = [px(S.who.x), pz(S.who.z)]; else st.p = [px(cam.position.x), pz(cam.position.z)];        // (leaves between the camera and them step aside)
  cur.game.draw(k, dt); follow();
  if (quake > .0005) { quake *= Math.exp(-dt * 9); const q = quake, t = S.t * 47; cam.position.x += Math.sin(t) * q * .06; cam.position.y += Math.sin(t * 1.37 + 1) * q * .06; _e.setFromQuaternion(cam.quaternion, 'YXZ'); _e.z += Math.sin(t * .83) * q * .02; _e.x += Math.sin(t * 1.21) * q * .012; cam.quaternion.setFromEuler(_e); }
  popDraw(dt);
  if (S.fx) S.fx.draw();
}
// the page's own loop calls this in the walk's place; nothing is asked to be drawn while the game waits
function frame(now) {
  const raw = Math.min(.1, (now - (last || now)) / 1000); last = now;
  if (!cur || !ready || paused || S.film) return;
  if (now > hidT) { hidT = now + 700; const L = T.live(); if (L !== liveSeen) { liveSeen = L; hideLive(); } }
  acc += raw; let n = 0; while (acc >= DT && n < 12) { tick(DT); acc -= DT; n++; if (!cur || paused) break; } if (n >= 12) acc = 0;
  if (cur) { draw(acc / DT, raw); T.invalidate(1); }
}

// ---------------------------------------------------------------- on the screen
const LIGHT = (() => { try { if (window.parent && window.parent !== window) { const d = window.parent.document, e = d.querySelector('.stApp') || d.body, m = getComputedStyle(e).backgroundColor.match(/[\d.]+/g).map(Number); if (m[3] !== 0) return m[0] * .3 + m[1] * .59 + m[2] * .11 > 150; } } catch (e) {}
  return !!(window.matchMedia && matchMedia('(prefers-color-scheme: light)').matches); })();
const css = document.createElement('style');
css.textContent = `
html.play #side,html.play #wrap>*:not(canvas):not(.pg){display:none!important}
html.play #wrap{position:fixed!important;inset:0;width:100vw!important;height:100vh!important;height:100dvh!important;max-width:none;border-radius:0!important;z-index:50;background:#0b0f16}
.pg{position:absolute;inset:0;z-index:60;overflow:hidden;color:#fff;font-family:"Geist","Inter","Segoe UI Variable Text","Segoe UI",-apple-system,system-ui,sans-serif;-webkit-user-select:none;user-select:none;-webkit-touch-callout:none;-webkit-tap-highlight-color:transparent;touch-action:none;overscroll-behavior:none;font-size:15px;line-height:1.35;
--ink:#eef2f7;--dim:#9fb0c3;--card:#141b26;--line:#273243;--bg:rgba(11,15,22,.9);--sand:#f3d5ba;--on:#1a1410;--soft:#1d2735}
.pg.lt{--ink:#1c1a17;--dim:#6d665d;--card:#fffdf9;--line:#e9e0d4;--bg:rgba(250,246,239,.93);--sand:#8a5a32;--on:#fffaf3;--soft:#f3ebdf}
.pg h2,.pg h3{color:inherit}.pg .sf{font-family:"Source Serif 4","Source Serif Pro","Iowan Old Style",Georgia,"Times New Roman",serif;font-weight:400;letter-spacing:-.012em}
.pg button{font-family:inherit;color:inherit;border:0;background:none;cursor:pointer;padding:0;margin:0;touch-action:manipulation}
.pg-ui,.pg-top,.pg-over{position:absolute;inset:0}.pg-ui{overflow:hidden}
.pg-over{display:none;color:var(--ink);background:var(--bg);-webkit-backdrop-filter:blur(14px);backdrop-filter:blur(14px);overflow-y:auto;overflow-x:hidden;touch-action:pan-y;scrollbar-width:none}.pg-over.on{display:block}.pg.ph .pg-over{-webkit-backdrop-filter:none;backdrop-filter:none}.pg-over::-webkit-scrollbar{display:none}
.pg-top{pointer-events:none;z-index:5}.pg-top .r{position:absolute;right:max(10px,env(safe-area-inset-right));top:max(10px,env(safe-area-inset-top));display:flex;gap:8px}
.pg-i{pointer-events:auto;width:42px;height:42px;border-radius:50%;background:rgba(12,17,25,.42)!important;color:#fff!important;display:grid;place-items:center}.pg-i svg{width:19px;height:19px;stroke:currentColor;fill:none;stroke-width:2;stroke-linecap:round;stroke-linejoin:round}
.pg-over .pg-i{background:var(--soft)!important;color:var(--ink)!important}
.pg-m{max-width:1040px;margin:0 auto;padding:max(18px,env(safe-area-inset-top)) 18px 26px;box-sizing:border-box;min-height:100%;display:flex;flex-direction:column}
.pg-h{display:flex;align-items:flex-start;gap:10px;margin:2px 2px 16px}.pg-h h2{font-size:min(44px,9.4vw);line-height:1.1;margin:0;font-weight:400;white-space:nowrap}.pg-h p{margin:7px 0 0;color:var(--dim);font-size:14px}.pg-h .g{flex:1}
.pg-g{display:grid;gap:12px;grid-template-columns:1fr}
.pg-c{background:var(--card);border:1px solid var(--line);border-radius:22px;overflow:hidden;display:grid;grid-template-columns:128px 1fr;min-height:150px;position:relative}
.pg-c .a{position:relative;overflow:hidden}.pg-c .a svg{position:absolute;inset:0;width:100%;height:100%;display:block}
.pg-c .b{padding:13px 14px 12px;display:flex;flex-direction:column;min-width:0}.pg-c h3{font-size:22px;line-height:1.1;margin:0;font-weight:400}.pg-c p{margin:4px 0 0;color:var(--dim);font-size:13.5px}
.pg-l{display:flex;gap:7px;margin-top:auto;padding-top:11px}.pg-l button{flex:1 1 0;min-width:0;min-height:52px;border-radius:14px;background:var(--soft);color:var(--ink);display:flex;flex-direction:column;align-items:center;justify-content:center;gap:4px;font-size:17px;font-weight:500;line-height:1}
.pg-l button.nx{background:var(--sand);color:var(--on)}.pg-l i{display:flex;gap:2px}.pg-l svg{width:11px;height:11px}
.st{fill:currentColor;opacity:.2}.st.y{opacity:1}
.pg-f{margin:16px 2px 0;color:var(--dim);font-size:12.5px;text-align:center}
@media (min-width:760px){.pg-m{padding:34px 30px;justify-content:center}.pg-h h2{font-size:60px}.pg-h{margin-bottom:22px}.pg-g{grid-template-columns:1fr 1fr;gap:16px}.pg-c{grid-template-columns:210px 1fr;min-height:196px}.pg-c .b{padding:20px 20px 18px}.pg-c h3{font-size:28px}.pg-c p{font-size:15px}.pg-l button{min-height:56px}}
@media (hover:hover){.pg button:hover{filter:brightness(1.08)}}
.pg-k{position:absolute;left:50%;top:50%;transform:translate(-50%,-50%);width:min(360px,calc(100% - 36px));text-align:center;box-sizing:border-box}
@media (max-width:759px){.pg-k{top:auto;bottom:max(34px,env(safe-area-inset-bottom));transform:translateX(-50%)}}
.pg-n{margin:18px 6px 6px;text-align:center;font-size:14px;line-height:1.45;color:var(--dim)}.pg-n b{color:var(--ink);font-weight:600}
.pg-k h2{font-size:42px;line-height:1.05;margin:0 0 8px;font-weight:400}.pg-k .n{font-size:64px;font-weight:200;letter-spacing:-.035em;line-height:1;margin:10px 0 2px;font-variant-numeric:tabular-nums}.pg-k .u{color:var(--dim);font-size:14px;margin:0 0 14px}
.pg-k .s{display:flex;justify-content:center;gap:10px;margin:14px 0 6px}.pg-k .s svg{width:46px;height:46px;color:var(--sand);transform:scale(.6);opacity:.35;transition:transform .3s cubic-bezier(.2,1.6,.4,1),opacity .2s}.pg-k .s svg.on{transform:none;opacity:1}
.pg-k .w{display:flex;justify-content:center;gap:22px;color:var(--dim);font-size:13px;margin:0 0 18px}.pg-k .w b{display:block;color:var(--ink);font-size:20px;font-weight:300}
.pg-k .z{display:flex;flex-direction:column;gap:9px}.pg-b{min-height:54px;border-radius:16px;font-size:17px;font-weight:550;background:var(--soft)!important;color:var(--ink)!important;width:100%}.pg-b.p{background:var(--sand)!important;color:var(--on)!important}
.pg-w{position:absolute;inset:0;display:none;align-items:center;justify-content:center;flex-direction:column;gap:6px;background:#0b0f16;color:#f3d5ba;z-index:9;text-align:center;opacity:1;transition:opacity .35s}.pg-w.on{display:flex}.pg-w.go{opacity:0}.pg-w b{font-size:38px;font-weight:400;line-height:1.1}.pg-w span{color:#9fb0c3;font-size:15px}.pg-w i{width:120px;height:2px;border-radius:2px;background:#273243;margin-top:18px;overflow:hidden;position:relative}.pg-w i:after{content:"";position:absolute;inset:0;background:#f3d5ba;transform:translateX(-100%);animation:pgw 1.2s infinite cubic-bezier(.5,0,.3,1)}@keyframes pgw{to{transform:translateX(100%)}}
.pg-say{position:absolute;left:0;right:0;top:23%;text-align:center;pointer-events:none;opacity:0;transform:translateY(10px) scale(.97);transition:opacity .16s,transform .32s cubic-bezier(.2,1.4,.4,1);padding:0 22px;text-shadow:0 2px 22px rgba(0,0,0,.55),0 1px 3px rgba(0,0,0,.5);z-index:4}.pg-say.on{opacity:1;transform:none}.pg-say b{display:block;font-size:clamp(34px,10.5vw,62px);line-height:1.04;font-weight:400}.pg-say span{display:block;font-size:17px;margin-top:7px;color:#f3e6d8}
.pg-tip{position:absolute;left:50%;bottom:27%;transform:translateX(-50%);display:flex;align-items:center;gap:12px;background:rgba(12,17,25,.55);border-radius:99px;padding:10px 18px 10px 12px;font-size:16px;font-weight:500;pointer-events:none;opacity:0;transition:opacity .3s;white-space:nowrap;z-index:4}.pg-tip.on{opacity:1}
.pg-tip em{width:34px;height:34px;border-radius:50%;background:#f3d5ba;display:block;position:relative;animation:pgt 1.1s infinite cubic-bezier(.4,0,.3,1)}@keyframes pgt{0%,100%{transform:scale(1);box-shadow:0 0 0 0 rgba(243,213,186,.5)}45%{transform:scale(.72)}70%{box-shadow:0 0 0 14px rgba(243,213,186,0)}}.pg-tip em.sw{animation:pgs 1.25s infinite cubic-bezier(.5,0,.3,1)}@keyframes pgs{0%{transform:translateX(-16px)}70%,100%{transform:translateX(16px)}}
.pg-ui.sc:before{content:"";position:absolute;left:0;right:0;top:0;height:170px;background:linear-gradient(rgba(10,14,24,.62),rgba(10,14,24,.36) 45%,rgba(10,14,24,0));pointer-events:none}
.pg-pops{position:absolute;inset:0;pointer-events:none;overflow:hidden;z-index:3}.pg-pop{position:absolute;left:0;top:0;opacity:0;font-size:20px;font-weight:650;letter-spacing:-.01em;white-space:nowrap;text-shadow:0 1px 2px rgba(0,0,0,.55),0 3px 16px rgba(0,0,0,.45);will-change:transform}.pg-pop.big{font-size:30px}.pg-pop.bub{background:#fff;color:#1a1f2b!important;text-shadow:none;border-radius:14px;padding:6px 12px;font-size:15px;font-weight:600;box-shadow:0 4px 18px rgba(0,0,0,.3)}
.pg-st{position:absolute;width:116px;height:116px;margin:-58px 0 0 -58px;border-radius:50%;background:rgba(255,255,255,.09);border:1px solid rgba(255,255,255,.28);opacity:0;transition:opacity .15s;pointer-events:none}.pg-st.on{opacity:1}.pg-st i{position:absolute;left:50%;top:50%;width:48px;height:48px;margin:-24px 0 0 -24px;border-radius:50%;background:rgba(255,255,255,.5)}
.pg-l button.fl{align-items:flex-start;padding:0 12px;font-size:15px;gap:5px}.pg-l button.fl small{font-size:12.5px;font-weight:400;opacity:.75;white-space:nowrap}
.pg-b.xl{min-height:64px;font-size:20px}.pg-k .kk{color:var(--sand);font-size:14.5px;font-weight:550;margin:0 0 4px}.pg-k .row{display:flex;gap:9px}.pg-k .row .pg-b{flex:1}
.pg.cl .pg-top,.pg.cl .pg-tip,.pg.cl .noclip{display:none!important}
@media (prefers-reduced-motion:reduce){.pg-say,.pg-w{transition:none}.pg-tip em{animation:none}}`;
document.head.appendChild(css);
const box = document.createElement('div'); box.className = 'pg' + (LIGHT ? ' lt' : '') + (T.phone ? ' ph' : ''); box.style.display = 'none';
const IC = {x: '<path d="M6 6l12 12M18 6L6 18"/>', pause: '<path d="M8 5v14M16 5v14"/>', snd: '<path d="M4 9.5v5h3.5L12 18V6L7.5 9.5zM15.5 9a4.2 4.2 0 0 1 0 6M18 6.5a8 8 0 0 1 0 11"/>', off: '<path d="M4 9.5v5h3.5L12 18V6L7.5 9.5zM16 9.5l5 5M21 9.5l-5 5"/>'};
const ico = (k, t, a) => '<button type="button" class="pg-i" data-a="' + a + '" aria-label="' + t + '"><svg viewBox="0 0 24 24">' + IC[k] + '</svg></button>';
const star = (on, c) => '<svg class="st' + (on ? ' y' : '') + (c || '') + '" viewBox="0 0 24 24"><path d="M12 2.6l2.8 6 6.5.8-4.8 4.5 1.3 6.5L12 17.2l-5.8 3.2 1.3-6.5L2.7 9.4l6.5-.8z"/></svg>';
box.innerHTML = '<div class="pg-ui"></div><div class="pg-pops"></div><div class="pg-say" aria-live="polite"><b class="sf"></b><span></span></div><div class="pg-tip"><em></em><span></span></div><div class="pg-top"><div class="r"></div></div><div class="pg-over"></div><div class="pg-w"><b class="sf"></b><span></span><i></i></div>';
wrap.appendChild(box);
const [uiEl, popEl, sayEl, tipEl, topEl, overEl, waitEl] = [...box.children];
S.ui = uiEl; S.box = box; S.star = star;
S.el = (html, cls) => { const d = document.createElement('div'); if (cls) d.className = cls; d.innerHTML = html; uiEl.appendChild(d); return d; };
let sayJ = null, tipJ = null;
S.say = (big, small, s) => { sayEl.firstChild.textContent = big; sayEl.lastChild.textContent = small || ''; sayEl.classList.remove('on'); void sayEl.offsetWidth; sayEl.classList.add('on'); if (sayJ) S.stop(sayJ); sayJ = S.after(s || 1.5, () => { sayEl.classList.remove('on'); sayJ = null; }); };
S.hush = () => { sayEl.classList.remove('on'); };
S.tip = (t, s, sw) => { if (S.film) return; tipEl.lastChild.textContent = t; tipEl.firstChild.className = sw ? 'sw' : ''; tipEl.classList.add('on'); if (tipJ) S.stop(tipJ); tipJ = S.after(s || 5, () => { tipEl.classList.remove('on'); tipJ = null; }); };
S.untip = () => tipEl.classList.remove('on');
// a few words that rise where something happened: on the game's own clock, so a film has them too
const pops = []; for (let i = 0; i < 12; i++) { const e = document.createElement('div'); e.className = 'pg-pop'; popEl.appendChild(e); pops.push({e, t: 0, d: 0, on: false}); }
S.pop = (x, y, z, text, o = {}) => { if (S.quick) return null; let p = pops.find(q => !q.on) || pops.reduce((a, b) => a.t / a.d > b.t / b.d ? a : b); Object.assign(p, {on: true, x, y, z, t: 0, d: o.d || 1.1, up: o.up == null ? .7 : o.up, big: o.big || 1, stay: !!o.stay}); p.e.textContent = text; p.e.style.color = o.c || '#fff'; p.e.className = 'pg-pop' + (o.cls ? ' ' + o.cls : ''); p.w = p.e.offsetWidth / 2 + 10; return p; };
const _p = new THREE.Vector3();
function popDraw(dt) { const w = wrap.clientWidth, h = wrap.clientHeight; for (const p of pops) { if (!p.on) continue; if (!p.stay) p.t += dt; const k = p.t / p.d; if (k >= 1) { p.on = false; p.e.style.opacity = 0; continue; } _p.set(p.x, p.y + p.up * (1 - Math.pow(1 - k, 2)), p.z).project(cam); if (_p.z > 1) { p.e.style.opacity = 0; continue; }
  const s = p.big * (k < .12 ? .5 + k / .12 * .62 : 1.12 - Math.min(.12, (k - .12) * 1.2)); p.e.style.opacity = k > .7 ? (1 - k) / .3 : 1; p.e.style.transform = 'translate(' + clamp((_p.x + 1) * w / 2, Math.min(p.w, w / 2), Math.max(w - p.w, w / 2)).toFixed(1) + 'px,' + ((1 - _p.y) * h / 2).toFixed(1) + 'px) translate(-50%,-50%) scale(' + s.toFixed(3) + ')'; } }
S.popsOff = () => { for (const p of pops) { p.on = false; p.stay = false; p.e.style.opacity = 0; } };
// the thumb's stick, wherever the thumb comes down; and the keys: x to the right, y up, m how far (0..1)
S.stick = (o = {}) => { const s = {x: 0, y: 0, m: 0, id: null, tap: o.tap || null}, e = S.el('<i></i>', 'pg-st'), R_ = 54; let ox = 0, oy = 0, t0 = 0, far_ = 0; const rest = () => { s.id = null; s.tx = s.ty = 0; e.classList.remove('on'); };
  rest(); S.on(uiEl, 'pointerdown', q => { if (q.target.closest('button,.nost')) return; if (s.id != null) { if (s.tap) s.tap(q); return; } s.id = q.pointerId; ox = q.clientX; oy = q.clientY; t0 = performance.now(); far_ = 0; const b = wrap.getBoundingClientRect(); e.style.left = ox - b.left + 'px'; e.style.top = oy - b.top + 'px'; e.firstChild.style.transform = ''; e.classList.add('on'); try { uiEl.setPointerCapture(q.pointerId); } catch (er) {} });
  S.on(uiEl, 'pointermove', q => { if (q.pointerId !== s.id) return; let dx = q.clientX - ox, dy = q.clientY - oy; const L = Math.hypot(dx, dy); far_ = Math.max(far_, L); if (L > R_ * 1.5) { ox += dx * (1 - R_ * 1.5 / L); oy += dy * (1 - R_ * 1.5 / L); dx = q.clientX - ox; dy = q.clientY - oy; } const k = Math.min(1, L / R_), a = L || 1; s.tx = dx / a * k; s.ty = -dy / a * k; e.firstChild.style.transform = 'translate(' + (s.tx * 34).toFixed(1) + 'px,' + (-s.ty * 34).toFixed(1) + 'px)'; });
  const up = q => { if (q.pointerId !== s.id) return; if (s.tap && far_ < 9 && performance.now() - t0 < 260) s.tap(q); rest(); }; S.on(uiEl, 'pointerup', up); S.on(uiEl, 'pointercancel', up);
  s.read = () => { let x = s.tx, y = s.ty; const K = held; if (K.KeyA || K.ArrowLeft) x -= 1; if (K.KeyD || K.ArrowRight) x += 1; if (K.KeyW || K.ArrowUp) y += 1; if (K.KeyS || K.ArrowDown) y -= 1; const L = Math.hypot(x, y); s.m = L > .12 ? Math.min(1, L) : 0; s.x = L > .12 ? x / L : 0; s.y = L > .12 ? y / L : 0; return s; }; s.lift = rest; return s; };
function topBar() { topEl.firstChild.innerHTML = ico(kept.mute ? 'off' : 'snd', 'Sound', 'mute') + ico('pause', 'Pause', 'pause') + ico('x', 'Close', 'x'); }
function over(html, on) { overEl.innerHTML = html || ''; overEl.classList.toggle('on', !!html); if (html) { overEl.scrollTop = 0; overEl.querySelectorAll('[data-a]').forEach(b => { b.onclick = e => { e.stopPropagation(); act(b.dataset.a, b.dataset); }; }); if (on) on(overEl); } }
topEl.onclick = e => { const b = e.target.closest('[data-a]'); if (b) act(b.dataset.a, b.dataset); };
function mute() { kept.mute = !kept.mute; keepIt(); if (A.out) A.out.gain.value = kept.mute ? 0 : .85; if (!kept.mute) { wake(); S.play('tap'); } topBar(); box.querySelectorAll('.pg-over [data-a=mute]').forEach(b => { b.innerHTML = '<svg viewBox="0 0 24 24">' + IC[kept.mute ? 'off' : 'snd'] + '</svg>'; }); }
function act(a, d) { wake(); if (a !== 'mute') S.play('tap');
  if (a === 'mute') mute(); else if (a === 'x') close(); else if (a === 'menu') { quit(); menu(); } else if (a === 'pause') pause(); else if (a === 'on') resume();
  else if (a === 'again') play(cur.id, cur.level); else if (a === 'next') play(cur.id, cur.level + 1); else if (a === 'play') play(d.g, +d.l); }

// ---------------------------------------------------------------- the menu
const ART = {
  jinn: '<svg viewBox="0 0 160 150" preserveAspectRatio="xMidYMid slice"><defs><linearGradient id="pj0" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#1b2450"/><stop offset="1" stop-color="#0d1130"/></linearGradient><linearGradient id="pj1" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#f2fdff"/><stop offset=".55" stop-color="#8fe3f5"/><stop offset="1" stop-color="#6a8cf0" stop-opacity="0"/></linearGradient><radialGradient id="pj2"><stop offset="0" stop-color="#8ff0ff" stop-opacity=".55"/><stop offset="1" stop-color="#8ff0ff" stop-opacity="0"/></radialGradient></defs><rect width="160" height="150" fill="url(#pj0)"/><circle cx="82" cy="70" r="74" fill="url(#pj2)"/><path d="M0 128h160v22H0z" fill="#0a0d24"/><rect x="100" y="18" width="50" height="17" rx="5" fill="#e9eef6"/><path d="M106 30h38" stroke="#9db0c8" stroke-width="2.4" stroke-linecap="round"/><circle cx="143" cy="24" r="1.8" fill="#6bf0b0"/><path d="M110 40c-3 6 3 8 0 14M124 40c-3 6 3 8 0 14M138 40c-3 6 3 8 0 14" stroke="#9beaff" stroke-width="2" fill="none" stroke-linecap="round" opacity=".7"/><path d="M78 26c10-10 20-2 14 6 16 5 25 19 23 37-2 25-14 41-24 50-6 5-11 2-14-3-4 6-10 5-13-1-12-9-24-24-23-47 1-20 13-33 29-37-3-3 3-8 8-5z" fill="url(#pj1)"/><g fill="#1d2250"><ellipse cx="66" cy="66" rx="7.5" ry="10"/><ellipse cx="94" cy="66" rx="7.5" ry="10"/><path d="M62 85c8 16 28 16 36 0-10 5-26 5-36 0z"/></g><path d="M71 91c5 5 13 5 18 0-4-3-14-3-18 0z" fill="#ff8fa3"/><circle cx="68.500" cy="62" r="2.800" fill="#fff"/><circle cx="96.500" cy="62" r="2.800" fill="#fff"/><g fill="#ffb5c8" opacity=".7"><circle cx="54" cy="80" r="5"/><circle cx="106" cy="80" r="5"/></g><g><path d="M52 128c-9 0-13 6-11 9 5 4 20 4 25 1 2-5-5-10-14-10z" fill="#f7f9fc"/><path d="M47 135l8-6 6 7" stroke="#2f7de1" stroke-width="3.200" fill="none" stroke-linecap="round"/><path d="M104 122c-9 0-14 6-12 9 6 4 21 4 26 1 2-5-5-10-14-10z" fill="#f7f9fc"/><path d="M99 129l8-6 6 7" stroke="#2f7de1" stroke-width="3.200" fill="none" stroke-linecap="round"/></g></svg>',
  cricket: '<svg viewBox="0 0 160 150" preserveAspectRatio="xMidYMid slice"><defs><linearGradient id="pc0" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#ffd9a8"/><stop offset=".62" stop-color="#ffb27d"/><stop offset=".63" stop-color="#7fa35a"/><stop offset="1" stop-color="#5c8246"/></linearGradient><linearGradient id="pc1" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#f3d9a4"/><stop offset="1" stop-color="#d9ac68"/></linearGradient><radialGradient id="pc2" cx=".35" cy=".3" r=".8"><stop offset="0" stop-color="#fff"/><stop offset=".6" stop-color="#e9edf0"/><stop offset="1" stop-color="#b9c2c9"/></radialGradient></defs><rect width="160" height="150" fill="url(#pc0)"/><circle cx="124" cy="34" r="17" fill="#fff3d8"/><path d="M62 94h36l22 56H34z" fill="#b8b3aa"/><path d="M70 94l-8 56M90 94l8 56" stroke="#a29c92" stroke-width="1.500"/><g fill="#c4683f"><rect x="102" y="92" width="24" height="11" rx="2"/><rect x="104" y="80" width="24" height="11" rx="2"/><rect x="102" y="68" width="24" height="11" rx="2"/><rect x="104" y="56" width="24" height="11" rx="2"/></g><g fill="#fff" opacity=".18"><rect x="104" y="93" width="20" height="3"/><rect x="106" y="81" width="20" height="3"/><rect x="104" y="69" width="20" height="3"/><rect x="106" y="57" width="20" height="3"/></g><g transform="rotate(28 62 84)"><rect x="50" y="48" width="25" height="76" rx="9" fill="url(#pc1)"/><path d="M62.500 52v68" stroke="#c4934f" stroke-width="2"/><rect x="57.500" y="14" width="10" height="38" rx="5" fill="#2f3b55"/><path d="M57.500 22h10M57.500 29h10M57.500 36h10" stroke="#5b6b8c" stroke-width="2"/></g><circle cx="26" cy="58" r="14" fill="url(#pc2)"/><path d="M14 51c9 5 18 5 25 0M13 63c9-4 18-4 26 1" stroke="#e0533d" stroke-width="4" fill="none" stroke-linecap="round"/><path d="M4 38l8 6M2 54h7" stroke="#fff" stroke-width="3" stroke-linecap="round" opacity=".8"/></svg>',
  tennis: '<svg viewBox="0 0 160 150" preserveAspectRatio="xMidYMid slice"><defs><linearGradient id="pt0" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#2b2350"/><stop offset=".55" stop-color="#c25a63"/><stop offset="1" stop-color="#f2a566"/></linearGradient><linearGradient id="pt1" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#ea5a47"/><stop offset="1" stop-color="#b93431"/></linearGradient></defs><rect width="160" height="150" fill="url(#pt0)"/><g fill="#1c1838" opacity=".75"><rect x="0" y="70" width="18" height="34"/><rect x="22" y="58" width="14" height="46"/><rect x="118" y="62" width="16" height="42"/><rect x="138" y="74" width="22" height="30"/></g><path d="M18 98h124l18 52H0z" fill="#1f7a78"/><path d="M80 98v52M18 98h124" stroke="#e8f5f1" stroke-width="2.500"/><path d="M8 106h144v15H8z" fill="#fff" opacity=".28"/><path d="M8 106h144" stroke="#fff" stroke-width="3"/><g transform="rotate(-24 62 66)"><circle cx="62" cy="58" r="33" fill="url(#pt1)"/><path d="M36 74c14 8 38 8 52 0" stroke="#8e2624" stroke-width="3" fill="none"/><rect x="54" y="86" width="16" height="34" rx="7" fill="#e3b97e"/></g><circle cx="118" cy="44" r="10" fill="#fff"/><path d="M134 34l12-7M136 46l14-2M130 24l7-9" stroke="#fff" stroke-width="3" stroke-linecap="round" opacity=".75"/></svg>',
  unicorn: '<svg viewBox="0 0 160 150" preserveAspectRatio="xMidYMid slice"><defs><linearGradient id="pu0" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#ffd7b0"/><stop offset=".6" stop-color="#f6a58c"/><stop offset="1" stop-color="#c9727f"/></linearGradient><linearGradient id="pu1" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#ffffff"/><stop offset="1" stop-color="#e6e2f0"/></linearGradient><linearGradient id="pu2" x1="0" y1="1" x2="1" y2="0"><stop offset="0" stop-color="#f2a93a"/><stop offset="1" stop-color="#ffe9a0"/></linearGradient></defs><rect width="160" height="150" fill="url(#pu0)"/><circle cx="104" cy="62" r="52" fill="#fff" opacity=".2"/><g fill="#fff" opacity=".36"><rect x="6" y="112" width="17" height="38" rx="4"/><rect x="28" y="98" width="17" height="52" rx="4"/><rect x="50" y="80" width="17" height="70" rx="4"/></g><path d="M58 150c2-30 8-48 22-62 10-10 26-14 40-8 5 2 14 14 20 24 4 7 0 13-7 13-10 1-16-2-22 1-7 4-5 18-3 32z" fill="url(#pu1)"/><path d="M96 82l22-56 2 58z" fill="url(#pu2)"/><path d="M104 66l14-5M108 54l11-5M112 43l7-3" stroke="#d98a2b" stroke-width="2.600" stroke-linecap="round"/><path d="M88 84c-2-10 0-18 5-24 6 5 9 12 9 21z" fill="#fff"/><path d="M91 80c-1-6 0-10 2-14 3 4 5 8 5 13z" fill="#ffb9c4"/><g fill="none" stroke-linecap="round" stroke-width="8.500"><path d="M90 82c-22 6-36 26-39 58" stroke="#f0705a"/><path d="M84 80c-22 5-38 24-42 52" stroke="#f7bf52"/><path d="M80 75c-22 4-40 21-47 46" stroke="#5fb58e"/><path d="M78 69c-20 2-38 15-48 36" stroke="#5d9bd8"/></g><path d="M112 95c2-5 9-6 12-1" stroke="#2a2440" stroke-width="3.600" fill="none" stroke-linecap="round"/><circle cx="133" cy="108" r="1.900" fill="#c9a3b4"/><circle cx="112" cy="106" r="5.500" fill="#ffb9c4" opacity=".8"/><g fill="#fff"><path d="M139 30l2.500 6.500 6.500 2.500-6.500 2.500-2.500 6.500-2.500-6.500-6.500-2.500 6.500-2.500z"/><path d="M22 34l1.800 4.700 4.700 1.800-4.700 1.800L22 47l-1.800-4.700-4.700-1.800 4.700-1.800z"/><path d="M62 18l1.300 3.300 3.300 1.300-3.300 1.300L62 27l-1.300-3.100-3.300-1.300 3.300-1.300z"/></g></svg>',
  hide: '<svg viewBox="0 0 160 150" preserveAspectRatio="xMidYMid slice"><defs><linearGradient id="pi0" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#1b2450"/><stop offset="1" stop-color="#3a3f7a"/></linearGradient><linearGradient id="pi1" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#ffe9b0" stop-opacity=".95"/><stop offset="1" stop-color="#ffe9b0" stop-opacity="0"/></linearGradient><linearGradient id="pi2" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#ffffff"/><stop offset="1" stop-color="#cfd3e6"/></linearGradient><radialGradient id="pi3" cx=".35" cy=".25" r="1"><stop offset="0" stop-color="#8fd6a0"/><stop offset="1" stop-color="#2f7d5b"/></radialGradient></defs><rect width="160" height="150" fill="url(#pi0)"/><path d="M0 126h160v24H0z" fill="#4a4f8c"/><path d="M-6 58 160 6v104z" fill="url(#pi1)" opacity=".55"/><ellipse cx="92" cy="129" rx="44" ry="7" fill="#14193c" opacity=".55"/><g fill="url(#pi3)"><path d="M92 82C70 78 50 62 48 38c22 0 42 16 44 44z"/><path d="M92 82c22-4 42-20 44-44-22 0-42 16-44 44z"/><path d="M92 84C76 66 74 38 92 16c18 22 16 50 0 68z"/><path d="M90 86C72 92 52 88 40 74c18-8 40-6 50 12z"/><path d="M94 86c18 6 38 2 50-12-18-8-40-6-50 12z"/></g><path d="M92 24v52M56 44c14 8 26 20 34 34M128 44c-14 8-26 20-34 34" stroke="#d6f3dc" stroke-width="1.800" fill="none" opacity=".5" stroke-linecap="round"/><path d="M64 84h56l-7 40a7 7 0 0 1-7 6H78a7 7 0 0 1-7-6z" fill="url(#pi2)"/><rect x="60" y="79" width="64" height="11" rx="5.500" fill="#fff"/><g><ellipse cx="82" cy="105" rx="7.500" ry="8.500" fill="#1d2144"/><ellipse cx="104" cy="105" rx="7.500" ry="8.500" fill="#1d2144"/><circle cx="79.500" cy="102" r="2.800" fill="#fff"/><circle cx="101.500" cy="102" r="2.800" fill="#fff"/></g><path d="M88 119q5 3.500 10 0" stroke="#1d2144" stroke-width="2.600" fill="none" stroke-linecap="round"/><path d="M129 60c6 8 6 13 0 14-6-1-6-6 0-14z" fill="#9fd0f0"/></svg>',
  pitch: '<svg viewBox="0 0 160 150" preserveAspectRatio="xMidYMid slice"><defs><linearGradient id="pp0" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#172344"/><stop offset="1" stop-color="#0c1428"/></linearGradient><linearGradient id="pp1" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#ff8a70"/><stop offset=".48" stop-color="#ff8a70"/><stop offset=".56" stop-color="#8fe0b1"/><stop offset="1" stop-color="#8fe0b1"/></linearGradient></defs><rect width="160" height="150" fill="url(#pp0)"/><rect x="24" y="20" width="112" height="62" rx="7" fill="#0a101f" stroke="#2d3b60" stroke-width="2"/><path d="M30 52l4-9 3 17 4-22 4 27 3-18 4 12 4-20 4 26 3-19 4 11 3-9 4 6c6-22 12-22 18 0s12 22 18 0 11-20 16-2" fill="none" stroke="url(#pp1)" stroke-width="3.4" stroke-linecap="round" stroke-linejoin="round"/><g><circle cx="80" cy="84" r="9.500" fill="#c98f6b"/><path d="M70.500 82c0-9 4-12.500 9.500-12.500S89.500 73 89.500 82c-3-3-5-4.500-9.500-4.500S73 79 70.500 82z" fill="#2a1c14"/><path d="M61 132v-20c0-10 7-16 19-16s19 6 19 16v20z" fill="#f3d5ba"/><path d="M97 104l17-15 5 5-17 19z" fill="#f3d5ba"/><circle cx="118" cy="90" r="4.500" fill="#c98f6b"/></g><path d="M0 128h160v22H0z" fill="#8a5a32"/><path d="M0 128h160v5H0z" fill="#a9743f"/><g><rect x="16" y="104" width="13" height="25" rx="2" fill="#7ea8e8"/><rect x="33" y="92" width="13" height="37" rx="2" fill="#8fc7a4"/><rect x="127" y="110" width="13" height="19" rx="2" fill="#f0a36b"/></g></svg>',
  seeds: '<svg viewBox="0 0 160 150" preserveAspectRatio="xMidYMid slice"><defs><linearGradient id="ps0" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#8fc6ea"/><stop offset="1" stop-color="#ffe3b5"/></linearGradient><linearGradient id="ps1" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#8ec45f"/><stop offset="1" stop-color="#5c9440"/></linearGradient><linearGradient id="ps2" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#dd8458"/><stop offset="1" stop-color="#b95f39"/></linearGradient><radialGradient id="ps3" cx=".35" cy=".3" r=".8"><stop offset="0" stop-color="#fff1a8"/><stop offset="1" stop-color="#ffb52b"/></radialGradient></defs><rect width="160" height="150" fill="url(#ps0)"/><path d="M0 34h160v34H0z" fill="#f7f4ee"/><g fill="#a9c3d4"><path d="M10 42h16v16H10zM34 42h16v16H34zM110 42h16v16h-16zM134 42h16v16h-16z"/></g><path d="M0 66h160v16H0z" fill="#e9e5dc"/><path d="M6 70h148v11H6z" fill="#3fb4cf"/><path d="M14 74h22M58 77h26M112 74h28" stroke="#c9f2fa" stroke-width="1.800" stroke-linecap="round"/><path d="M0 82h160v68H0z" fill="url(#ps1)"/><ellipse cx="82" cy="136" rx="36" ry="6" fill="#39602a" opacity=".5"/><path d="M80 108c0-14-2-24 0-38" stroke="#7a5535" stroke-width="5" stroke-linecap="round" fill="none"/><g fill="#4f9c4c"><circle cx="80" cy="50" r="22"/><circle cx="61" cy="61" r="14"/><circle cx="99" cy="61" r="14"/></g><g fill="#76bd5c"><circle cx="74" cy="43" r="12"/><circle cx="94" cy="53" r="9"/><circle cx="60" cy="57" r="8"/></g><g fill="url(#ps3)"><circle cx="66" cy="66" r="6.500"/><circle cx="83" cy="58" r="7"/><circle cx="98" cy="67" r="6.500"/><circle cx="84" cy="36" r="5.500"/></g><path d="M60 106h42l-6 28a5 5 0 0 1-5 4H71a5 5 0 0 1-5-4z" fill="url(#ps2)"/><rect x="57" y="100" width="48" height="10" rx="4" fill="#e6946a"/><path d="M129 118c0-8-1-12 0-20" stroke="#6ea653" stroke-width="3" fill="none"/><g fill="#ff5c93"><ellipse cx="129" cy="86" rx="5" ry="9"/><ellipse cx="129" cy="104" rx="5" ry="8"/><ellipse cx="119" cy="95" rx="9" ry="5"/><ellipse cx="139" cy="95" rx="9" ry="5"/></g><circle cx="129" cy="95" r="5.500" fill="#ffd83d"/><path d="M115 118h28l-4 17a4 4 0 0 1-4 3h-12a4 4 0 0 1-4-3z" fill="url(#ps2)"/><rect x="113" y="114" width="32" height="7" rx="3" fill="#e6946a"/><g transform="rotate(16 28 106)"><path d="M14 96h24v20a4 4 0 0 1-4 4H18a4 4 0 0 1-4-4z" fill="#2f86b8"/><path d="M37 108l16-14" stroke="#2f86b8" stroke-width="5" stroke-linecap="round"/><path d="M50 88l8 9" stroke="#7fc4e6" stroke-width="5" stroke-linecap="round"/><path d="M14 101c-11-2-11 14 1 14" fill="none" stroke="#1f6a96" stroke-width="4"/></g><g fill="#4fb8ee"><circle cx="57" cy="106" r="2.200"/><circle cx="54" cy="113" r="2"/><circle cx="61" cy="99" r="1.800"/></g></svg>',
  fix: '<svg viewBox="0 0 160 150" preserveAspectRatio="xMidYMid slice"><defs><linearGradient id="pf0" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#ffcf8a"/><stop offset="1" stop-color="#ef8b62"/></linearGradient><linearGradient id="pf1" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#ffffff"/><stop offset="1" stop-color="#dde3ea"/></linearGradient><radialGradient id="pf2" cx=".4" cy=".25" r=".9"><stop offset="0" stop-color="#ffe27a"/><stop offset="1" stop-color="#f5b312"/></radialGradient></defs><rect width="160" height="150" fill="url(#pf0)"/><circle cx="84" cy="70" r="58" fill="#fff" opacity=".17"/><path d="M0 126h160v24H0z" fill="#c4623f"/><g fill="#fff"><path d="M30 40l19-9 8 18-19 8z"/><path d="M118 22l18 7-7 18-18-7z"/><path d="M96 34l13-12 11 13-13 11z" opacity=".85"/></g><g stroke="#c9d1db" stroke-width="2"><path d="M35 43l11-5M38 49l11-5M122 29l10 4M119 35l10 4"/></g><path d="M62 66l8-28h34l-4 28z" fill="#fff"/><path d="M75 45h20M73 53h20" stroke="#c9d1db" stroke-width="3"/><rect x="38" y="64" width="86" height="56" rx="9" fill="url(#pf1)"/><rect x="38" y="64" width="86" height="15" rx="7" fill="#39414e"/><rect x="54" y="88" width="54" height="7" rx="3.500" fill="#1b2028"/><path d="M58 94h46l5 24H53z" fill="#fff" stroke="#d5dbe3" stroke-width="1.500"/><circle cx="113" cy="71.500" r="4" fill="#ff4a35"/><rect x="46" y="118" width="12" height="10" rx="3" fill="#39414e"/><rect x="104" y="118" width="12" height="10" rx="3" fill="#39414e"/><g transform="rotate(-10 40 108)"><path d="M14 113c0-17 10-27 25-27s25 10 25 27z" fill="url(#pf2)"/><rect x="8" y="110" width="62" height="8" rx="4" fill="#e8a30c"/><path d="M35 86h8v24h-8z" fill="#fff" opacity=".5"/></g><g transform="rotate(38 128 112)"><rect x="123" y="98" width="10" height="38" rx="4" fill="#8f9bab"/><path d="M118 88a11 11 0 1 0 20 0l-6 8h-8z" fill="#a9b5c4"/></g></svg>',
  chai: '<svg viewBox="0 0 160 150" preserveAspectRatio="xMidYMid slice"><defs><linearGradient id="ph0" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#2f6f72"/><stop offset="1" stop-color="#174448"/></linearGradient><linearGradient id="ph1" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#ffffff"/><stop offset="1" stop-color="#dfe5e6"/></linearGradient><linearGradient id="ph2" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#f2f5f9"/><stop offset=".5" stop-color="#b9c3cf"/><stop offset="1" stop-color="#e8edf3"/></linearGradient></defs><rect width="160" height="150" fill="url(#ph0)"/><circle cx="86" cy="62" r="58" fill="#f3d5ba" opacity=".16"/><g transform="rotate(-9 84 104)"><g stroke="#fff" stroke-width="4" stroke-linecap="round" fill="none" opacity=".55"><path d="M50 46c-6-8 6-13 0-23M86 38c-6-8 6-13 0-23M122 46c-6-8 6-13 0-23"/></g><g><path d="M64 66c11-3 14 15 2 17" stroke="url(#ph1)" stroke-width="5" fill="none"/><path d="M32 58h34l-5 38a6 6 0 0 1-6 5H43a6 6 0 0 1-6-5z" fill="url(#ph1)"/><ellipse cx="49" cy="58" rx="17" ry="4.600" fill="#c98549"/><path d="M34.500 73h29" stroke="#e0705a" stroke-width="3.400"/></g><g><path d="M138 66c11-3 14 15 2 17" stroke="url(#ph1)" stroke-width="5" fill="none"/><path d="M106 58h34l-5 38a6 6 0 0 1-6 5h-12a6 6 0 0 1-6-5z" fill="url(#ph1)"/><ellipse cx="123" cy="58" rx="17" ry="4.600" fill="#c98549"/><path d="M108.500 73h29" stroke="#e0705a" stroke-width="3.400"/></g><g><path d="M101 60c12-3 15 17 2 19" stroke="url(#ph1)" stroke-width="5.500" fill="none"/><path d="M67 51h38l-5.500 44a7 7 0 0 1-7 6h-13a7 7 0 0 1-7-6z" fill="url(#ph1)"/><ellipse cx="86" cy="51" rx="19" ry="5" fill="#d08b4e"/><path d="M69.500 68h33" stroke="#e0705a" stroke-width="3.600"/></g><rect x="10" y="100" width="150" height="8" rx="4" fill="url(#ph2)"/><path d="M58 108h56c4 0 5 5 1 7l-13 7H72l-14-7c-4-2-4-7 0-7z" fill="#c98f6b"/><path d="M72 121h30l4 44H68z" fill="#f3d5ba"/></g><g fill="#d08b4e"><path d="M148 34c5 7 5 11 0 12-5-1-5-5 0-12zM136 22c3.500 5 3.500 8 0 8.500-3.500-.5-3.500-3.500 0-8.500z"/></g></svg>'};
let open_ = false;
function menu() {
  const next = g => { for (let l = 1; l <= g.levels.length; l++) if (!stars(g.id, l)) return l; return 0; };
  over('<div class="pg-m"><div class="pg-h"><div class="g"><h2 class="sf">Recharge Hour</h2><p>Everyone here is a venture builder.</p></div>' + ico(kept.mute ? 'off' : 'snd', 'Sound', 'mute') + ico('x', 'Close', 'x') + '</div><div class="pg-g">' +
    GAMES.map(g => { const n = next(g); return '<section class="pg-c"><div class="a">' + ART[g.id] + '</div><div class="b"><h3 class="sf">' + g.name + '</h3><p>' + g.line + '</p><div class="pg-l">' +
      g.levels.map((t, i) => g.flat ? '<button type="button" class="fl' + (i ? '' : ' nx') + '" data-a="play" data-g="' + g.id + '" data-l="' + (i + 1) + '">' + t + '<small>' + (S.note(g.id, i + 1) || g.flat[i]) + '</small></button>' : '<button type="button" data-a="play" data-g="' + g.id + '" data-l="' + (i + 1) + '" title="' + t + '"' + (n === i + 1 ? ' class="nx"' : '') + ' aria-label="' + g.name + ', ' + t + '">' + (i + 1) + '<i>' + [1, 2, 3].map(k => star(stars(g.id, i + 1) >= k)).join('') + '</i></button>').join('') + '</div></div></section>'; }).join('') + '</div><p class="pg-n">The guard, the driver, the accountant: everybody here has seen a problem worth solving.<br>Just games. Nothing is sent.</p></div>');
  topEl.style.display = 'none';
}
function open(id, level) {
  if (open_ && !id) { if (!cur) menu(); return true; }
  if (T.photoOn()) return false;
  if (st.on && !was) st.exit(true);
  if (!open_) { open_ = true; box.style.display = ''; HTML.classList.add('play'); window.dispatchEvent(new Event('resize'));
    window.addEventListener('keydown', keys, true); window.addEventListener('keyup', keysUp, true); window.addEventListener('wheel', wheel, {passive: false, capture: true}); document.addEventListener('visibilitychange', away); window.addEventListener('blur', away); document.addEventListener('fullscreenchange', fsMoved); }
  if (id) play(id, level || 1); else menu();
  return true;
}
// everything of the games off the page again; the 3D as it was
function close() {
  if (!open_) return; quit(); over(''); open_ = false;
  window.removeEventListener('keydown', keys, true); window.removeEventListener('keyup', keysUp, true); window.removeEventListener('wheel', wheel, {capture: true}); document.removeEventListener('visibilitychange', away); window.removeEventListener('blur', away); document.removeEventListener('fullscreenchange', fsMoved);
  box.style.display = 'none'; box.classList.remove('cl'); HTML.classList.remove('play'); giveBack(); full(false); S.film = false; S.quick = false; S.robot = null;
  window.dispatchEvent(new Event('resize')); if (A.c) { const c = A.c; A.c = null; A.out = null; setTimeout(() => { try { c.close(); } catch (e) {} }, 350); }
}
// the whole screen, as the 3D's own button does it; left again only if it was the game that asked
const isFull = () => !!(document.fullscreenElement || document.webkitFullscreenElement) || HTML.classList.contains('fsx');
let myFull = false;
function full(on) { const b = document.getElementById('fs'); if (!b) return; if (on && !isFull()) { myFull = true; b.click(); } else if (!on && myFull) { myFull = false; if (isFull()) b.click(); } }
function fsMoved() { if (myFull && !isFull()) { myFull = false; if (cur && ready && !paused) pause(); } }

// ---------------------------------------------------------------- keys: a game's own while one is open, never the walk's
const held = S.keys = {};
function keys(e) {
  if (e.ctrlKey || e.metaKey || e.altKey) return; if (e.target && e.target.closest && e.target.closest('input,textarea')) { e.stopImmediatePropagation(); if (e.key !== 'Escape') return; }
  e.stopImmediatePropagation();
  if (e.key === 'Escape') { e.preventDefault(); if (cur && ready && !paused && !cur.done) pause(); else close(); return; }
  if (e.key === 'Tab' || e.key === 'Enter') { if (!cur || paused || cur.done) return; }
  if (!cur || paused || !ready) return;
  e.preventDefault(); if (e.code === 'KeyP') { pause(); return; } if (e.code === 'KeyM') { mute(); return; }
  if (e.repeat) return; held[e.code] = true; if (cur.game.key) cur.game.key(e.code, true);
}
function keysUp(e) { e.stopImmediatePropagation(); if (held[e.code]) { held[e.code] = false; if (cur && cur.game.key) cur.game.key(e.code, false); } }
function wheel(e) { if (!overEl.classList.contains('on')) e.preventDefault(); }
function away() { if ((document.hidden || !document.hasFocus()) && cur && ready && !paused && !S.robot && !cur.done) pause(); }
function lift() { for (const k in held) held[k] = false; if (cur && cur.game.lift) cur.game.lift(); }

// ---------------------------------------------------------------- one game: in, waiting, over
const got = {};
const games = id => got[id] || (got[id] = load(id).then(m => m.default(S)).catch(e => { delete got[id]; throw e; }));
const paint_ = () => new Promise(ok => { let d = 0; const go = () => { if (!d) { d = 1; ok(); } }; requestAnimationFrame(() => setTimeout(go, 24)); setTimeout(go, 200); });
let turn = 0, gaveUp = false;
async function play(id, level, o = {}) {
  const me = ++turn, g = GAMES.find(x => x.id === id); if (!g) return false; level = clamp(level | 0 || 1, 1, g.levels.length);
  if (!open_) open();
  if (!o.quiet && !S.film && (touch || wrap.clientHeight < 700)) full(true);
  quit(); over(''); wake();
  waitEl.firstChild.textContent = g.name; waitEl.children[1].textContent = g.levels[level - 1]; waitEl.classList.remove('go'); waitEl.classList.add('on');
  await paint_(); let mod;
  if (folk && !folk.ready() && !gaveUp) { for (let i = 0; i < 60 && !folk.ready() && me === turn; i++) await new Promise(r => setTimeout(r, 100)); gaveUp = !folk.ready(); if (me !== turn) return false; }
  try { mod = await games(id); } catch (e) { console.warn('play', e); waitEl.classList.remove('on'); menu(); return false; }
  if (me !== turn || !open_ || !takeStage()) return false;
  st.hold = !S.quick && !S.film;                 // (the page's loop draws nothing until all is ready: a half-ready picture waited for every program at once)
  S.seed(o.seed || Math.floor(performance.now() * 997) || 1); S.t = S.t0 = 0; S.slow = 1; still = quake = acc = 0; paused = false; ready = false; reel.length = 0; S.robot = o.robot || null;
  S.g = new THREE.Group(); scene.add(S.g); S.fx = makeFx(S.phone ? 340 : 700); S.g.add(S.fx.m); topBar(); topEl.style.display = '';
  cur = {id, level, o, done: false, game: null};
  if (was) scene.environment = was.env; if (T.air) T.air();           // (the last game's own sky went with it)
  try { cur.game = await mod.start(level, o); if (T.pictures) await T.pictures(); if (me !== turn) return false; hideLive(); cur.game.draw(1, 0); follow(); if (S.fx) S.fx.draw();
    if (!S.quick && S.phone && T.allReady) await T.allReady(12000);           // (a few programs and shapes at a time)
    else if (!S.quick && R.compileAsync) await Promise.race([R.compileAsync(scene, cam).catch(() => {}), new Promise(r => setTimeout(r, 9000))]);
    if (me !== turn) return false; if (!S.quick) { S.fx.m.visible = true; R.render(scene, cam); await paint_(); R.render(scene, cam); } } catch (e) { console.warn('play', id, e); S.broke = String(e && e.stack || e); quit(); waitEl.classList.remove('on'); menu(); return false; }
  if (me !== turn) return false;
  st.hold = false; ready = true; last = 0; waitEl.classList.add('go'); const hideWait = () => { if (me === turn) waitEl.classList.remove('on'); }; if (S.film || S.quick) hideWait(); else setTimeout(hideWait, 380);
  if (cur.game.begin) cur.game.begin(); return true;
}
function pause() { if (!cur || paused || !ready || cur.done) return; paused = true; lift(); if (document.exitPointerLock && document.pointerLockElement) document.exitPointerLock(); if (A.c) A.c.suspend().catch(() => {}); topEl.style.display = 'none';
  over('<div class="pg-k"><h2 class="sf">Chai break</h2><p class="u">' + GAMES.find(g => g.id === cur.id).name + '</p><div class="z"><button type="button" class="pg-b p" data-a="on">Resume</button><button type="button" class="pg-b" data-a="again">Start again</button><button type="button" class="pg-b" data-a="menu">All games</button></div></div>'); }
function resume() { if (!cur || !paused) return; over(''); topEl.style.display = ''; paused = false; last = 0; acc = 0; wake(); if ((touch || wrap.clientHeight < 700) && !S.robot) full(true); if (cur.game.back) cur.game.back(); T.invalidate(60); }
S.paused = () => paused;
// a level's end: {win, stars, title, n (the big number), u (what it is), w: [[a figure, its word]]}
S.end = o => { if (!cur || cur.done) return; cur.done = true; cur.result = o; lift(); S.untip(); S.hush();
  const g = GAMES.find(x => x.id === cur.id), s = o.win ? clamp(o.stars || 1, 1, 3) : 0, best = kept.best = kept.best || {}, k = cur.id + cur.level, was_ = best[k] || 0, top = o.win && o.n > was_ && !S.robot;
  if (!S.robot) { kept.stars = kept.stars || {}; const a = kept.stars[cur.id] = kept.stars[cur.id] || []; a[cur.level - 1] = Math.max(a[cur.level - 1] || 0, s); if (top) best[k] = o.n; keepIt(); }
  if (document.exitPointerLock && document.pointerLockElement) document.exitPointerLock();
  if (S.quick || S.film) return;
  S.play(o.win ? 'win' : 'lose'); topEl.style.display = 'none'; const more = o.win && cur.level < g.levels.length && !g.flat;
  over('<div class="pg-k"><h2 class="sf">' + o.title + '</h2>' + (o.kick ? '<p class="kk">' + o.kick + '</p>' : '') + (o.win && !g.flat ? '<div class="s">' + [1, 2, 3].map(() => star(true)).join('') + '</div>' : '') + (o.n == null ? '' : '<div class="n">' + (o.big || o.n.toLocaleString('en')) + '</div><p class="u">' + (o.u || '') + (top && was_ ? ' · your best' : '') + '</p>') +
    (o.w ? '<div class="w">' + o.w.map(x => '<span><b>' + x[0] + '</b>' + x[1] + '</span>').join('') + '</div>' : '') + (o.html || '') +
    '<div class="z">' + (more ? '<button type="button" class="pg-b p" data-a="next">Next: ' + g.levels[cur.level] + '</button>' : '') + '<button type="button" class="pg-b' + (more ? '' : ' p') + (g.flat ? ' xl' : '') + '" data-a="again">' + (g.flat ? 'Again' : o.win ? 'Play again' : 'Phir se') + '</button>' + (o.more || '') + '<button type="button" class="pg-b" data-a="menu">All games</button></div><p class="pg-n">' + TRUE_ONES[Math.floor(Math.random() * TRUE_ONES.length)] + '<br><b>You could be next.</b></p></div>',
    el => { const all = [...el.querySelectorAll('.pg-k .s svg')], me = turn; all.forEach((x, i) => setTimeout(() => { if (me !== turn) return; if (i < s) { x.classList.add('on'); S.play('star', {n: i}); S.buzz(14); } }, 420 + i * 260)); if (o.then) o.then(el); }); };
// the game's things given back: what hangs in its group, what it kept, its listeners, its clocks
function quit() {
  const c = cur; cur = null; ready = false; paused = false; if (!c) return; st.hold = false;
  if (document.exitPointerLock && document.pointerLockElement) document.exitPointerLock();
  try { if (c.game && c.game.end) c.game.end(); } catch (e) { console.warn('play', e); }
  subs.forEach(f => { try { f(); } catch (e) {} }); subs = []; jobs = []; sayJ = tipJ = null; sayEl.classList.remove('on'); tipEl.classList.remove('on'); S.popsOff(); uiEl.innerHTML = ''; uiEl.className = 'pg-ui'; uiEl.removeAttribute('style');
  figs.slice().forEach(f => f.drop()); figs = []; S.who = null; if (S.g) drop(S.g); mine.forEach(x => { try { x.dispose(); } catch (e) {} }); mine = new Set(); clayTex = softTex = null; S.g = S.fx = null; for (const k in held) held[k] = false;
  if (R.renderLists) R.renderLists.dispose();
}

// ---------------------------------------------------------------- a film, and a quick try
async function film(id, level, o = {}) {
  S.film = true; S.quick = false; S.hudOn = o.hud !== false; if (!open_) { open(); } over(''); box.classList.add('cl');
  const ok = await play(id, level, Object.assign({robot: 'win', quiet: true, seed: 11}, o)); if (ok && o.skip) { for (let i = 0; i < o.skip / DT && cur && !cur.done; i++) { tick(DT); if (i % 4 === 3) cur.game.draw(1, DT * 4); } reel.length = 0; S.t0 = S.t; } T.invalidate(1); return ok; }
function step(dt) { if (!cur || !ready) return null; const n = Math.max(1, Math.round((dt || 1 / 60) / DT)); for (let i = 0; i < n && cur; i++) tick(DT); if (!cur) return null; draw(1, n * DT); R.render(scene, cam); return {t: +S.t.toFixed(3), done: cur.done}; }
async function test(id, level, want, seconds, o = {}) {
  S.quick = true; S.film = false; if (!open_) open(); over(''); const t0 = performance.now();
  if (!await play(id, level, Object.assign({robot: want || 'win', quiet: true, seed: 5}, o))) { S.quick = false; return {error: S.broke || 'did not start'}; }
  let n = Math.round((seconds || 300) / DT), k = 0; const log = []; while (n-- > 0 && cur && !cur.done) { tick(DT); if (o.log && k % Math.round(o.log / DT) === 0 && cur && cur.game.state) log.push([+S.t.toFixed(1), cur.game.state()]); if (++k % 1200 === 0) { cur.game.draw(1, .016); await new Promise(r => setTimeout(r, 0)); } }
  const out = Object.assign({done: !!(cur && cur.done), t: +S.t.toFixed(1), ms: Math.round(performance.now() - t0)}, cur && cur.result ? {win: !!cur.result.win, stars: cur.result.stars, n: cur.result.n} : {}, cur && cur.game.state ? {state: cur.game.state()} : {}, o.log ? {log} : {});
  S.quick = false; quit(); menu(); return out; }
const api = {game: () => cur && cur.game, open: async (...a) => open(...a), play: (id, l, o) => { if (!open_) { open_ || open(); } return play(id, l, o); }, close, film, step, test, sound: sound64, pause, resume,
  state: () => ({on: open_, game: cur && cur.id, level: cur && cur.level, ready, paused, done: !!(cur && cur.done), result: cur && cur.result || null, t: +S.t.toFixed(2), held: subs.length, mine: mine.size, full: isFull(), muted: !!kept.mute, light: LIGHT, broke: S.broke || null, in: cur && cur.game && cur.game.state ? cur.game.state() : null}),
  mem: () => ({geometries: R.info.memory.geometries, textures: R.info.memory.textures, programs: R.info.programs.length, objects: (() => { let n = 0; scene.traverse(() => n++); return n; })()}), S};
if (window.officeGames) Object.assign(window.officeGames, api);
return api;
}