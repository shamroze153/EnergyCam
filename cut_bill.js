// Cut the bill (23 Dec 2026, cut_bill.py): a real K-Electric bill as piles of coins before the building,
// four levers that send them over to a second pile. A layer over the 3D (twin_rooms.js), which it takes only
// through window.twinScene. The figures are cut_bill.data()'s; what is worked out here is their sum
// (cut_bill.saved, the same line for line). Nothing kept, nothing sent, never a person.
// window.cutBill: open(), close(), set({t, kw, idle, peak, p}), show(), state() (walk_tools/cut_try.py).
(() => {
let tries = 0;
const wait = setInterval(() => {
  const T = window.twinScene;
  if (T || ++tries > 400) { clearInterval(wait); if (T && T.D.bill) { try { init(T); } catch (e) { console.warn('cut', e); } } }
}, 250);

function init(T) {
const {THREE, D, root, cam, ctl, cv, wrap, rooms, MX, cx, cz, LEVEL, is141, esc} = T, B = Object.assign({day: 0.5}, D.bill), HTML = document.documentElement;
const NOW = 24, N = B.months.length, ROOFS = B.of.length, FULL = Math.round(B.kwp * ROOFS), CALM = matchMedia('(prefers-reduced-motion:reduce)').matches;
const START = {p: 'y', t: NOW, kw: 0, idle: false, peak: false};
let S = Object.assign({}, START), on = false, home = null, before = null;

// ---------------------------------------------------------------- the sums (cut_bill.saved)
const months = p => p === 'y' ? B.months.map((_, i) => i) : [p];
function sums(s) {
  const o = {bill: 0, ac: 0, sun: 0, idle: 0, peak: 0, cool: 0};
  for (const c of B.of) for (const i of months(s.p)) {
    const m = c.months[i], cool = m.cool[s.t], ac = m.cool[NOW] - cool, no = s.idle && B.idle ? B.idle.share * cool : 0;
    const pv = m.sun == null ? 0 : Math.max(0, Math.min(s.kw / ROOFS * m.sun, B.day * (m.u - ac - no)));
    o.bill += m.rs; o.ac += ac * m.rate; o.idle += no * m.rate; o.sun += pv * m.rate; o.peak += s.peak ? c.over : 0; o.cool += cool - no;
  }
  o.saved = o.ac + o.sun + o.idle + o.peak; return o;
}
const said = v => { const a = Math.abs(v); return (v < 0 ? '−' : '') + 'Rs ' + (a >= 9.95e6 ? (a / 1e7).toFixed(2) + ' crore' : a >= 99500 ? (a / 1e5).toFixed(1) + ' lakh' : (Math.round(a / 100) * 100).toLocaleString('en')); };
const near_ = o => Math.abs(o.saved) < o.bill * 0.0005;
const period = p => p === 'y' ? 'the last ' + N + ' bills' : B.months[p].name + '’s bill';
const COINS = [2e3, 5e3, 1e4, 2e4, 5e4, 1e5, 2e5, 5e5, 1e6];
const coinOf = bill => COINS.find(c => bill / c <= 180) || 2e6;
const medal = share => share >= 0.4 ? 3 : share >= 0.25 ? 2 : share >= 0.1 ? 1 : 0;

// ---------------------------------------------------------------- the panel, the figures over the 3D
const css = document.createElement('style');
css.textContent = `
.cutp{display:none;width:330px;flex:0 0 330px;overflow-y:auto;background:#121821;border-left:1px solid #222c38;padding:14px 14px 18px;box-sizing:border-box;color:#e8edf2;font-size:13px;line-height:1.45}
html.cutb #side{display:none}html.cutb .cutp{display:block}
html.cutb .askb,html.cutb .askk,html.cutb .askl,html.cutb .hint,html.cutb .live,html.cutb .key{display:none!important}
.cutp .t{display:flex;align-items:center;gap:8px;margin-bottom:8px}.cutp .t b{font-size:16px;font-weight:750;white-space:nowrap}
.cutp .x{width:32px;height:32px;border:0;border-radius:9px;background:none;color:#9fb0c3;font-size:15px;cursor:pointer}.cutp .x:hover{background:#223047;color:#fff}
.cutp select{flex:1;min-width:0;box-sizing:border-box;font:600 13px/1.2 inherit;font-family:inherit;color:#e8edf2;background:#1a2230;border:1px solid #2f3b4c;border-radius:10px;padding:9px 10px}
.cutp .res{margin:10px 0 4px;padding:11px 13px;border-radius:12px;background:#0f2a1c;border:1px solid #1f5136;transition:background .4s,border-color .4s}
.cutp .res.none{background:#1a2230;border-color:#2a3442}.cutp .res.more{background:#33201a;border-color:#6b3a27}
.cutp .res .big{font-size:22px;font-weight:300;letter-spacing:-.01em;display:flex;justify-content:space-between;align-items:baseline;gap:8px}
.cutp .res .st{font-size:17px;color:#fbbf24;letter-spacing:2px}.cutp .res .st i{font-style:normal;color:#3a4658}.cutp .res small{color:#a9bccb;font-size:12.5px;display:block}
.cutp .lv{padding:10px 0 9px;border-top:1px solid #222c38}.cutp .lv:first-of-type{border-top:0}
.cutp .lv .h{display:flex;align-items:baseline;gap:8px}.cutp .lv .h b{font-weight:650;flex:1}.cutp .lv .v{color:#dbe4ee;font-weight:650;white-space:nowrap}
.cutp .lv .s{display:flex;justify-content:space-between;gap:8px;color:#9fb0c3;font-size:12px}.cutp .lv .s em{font-style:normal;font-weight:700;color:#4ade80;white-space:nowrap}.cutp .lv .s em.o{color:#fb923c}.cutp .lv .s em.z{color:#64748b;font-weight:500}
.cutp input[type=range]{width:100%;margin:7px 0 3px;height:22px;accent-color:#3b82f6;cursor:pointer;touch-action:pan-y}
.cutp .sw{appearance:none;-webkit-appearance:none;width:42px;height:24px;border-radius:99px;background:#334155;position:relative;cursor:pointer;margin:0;flex:0 0 42px;transition:background .2s;align-self:center}
.cutp .sw:before{content:"";position:absolute;left:3px;top:3px;width:18px;height:18px;border-radius:50%;background:#e8edf2;transition:left .2s}.cutp .sw:checked{background:#16a34a}.cutp .sw:checked:before{left:21px}
.cutp .sw:focus-visible,.cutp button:focus-visible,.cutp select:focus-visible{outline:2px solid #60a5fa;outline-offset:2px}
.cutp .r{display:flex;gap:8px;margin:8px 0 10px}.cutp .r button{font:700 13px/1 inherit;font-family:inherit;padding:12px 14px;border-radius:10px;border:1px solid #2f3b4c;background:#1f2a38;color:#e8edf2;cursor:pointer}
.cutp .r button.p{flex:1;background:#f5b431;border-color:transparent;color:#1b1303}.cutp .r button:hover{filter:brightness(1.1)}
.cutp details{color:#9fb0c3;font-size:12px}.cutp summary{cursor:pointer;padding:4px 0}.cutp details p{margin:5px 0}
.cuth{position:absolute;left:0;right:0;bottom:12px;z-index:6;display:none;flex-direction:column;align-items:center;gap:7px;pointer-events:none;padding:0 10px;box-sizing:border-box}
html.cutb .cuth{display:flex}
.cuth .c{background:rgba(18,24,33,.92);border:1px solid #2f3b4c;border-radius:12px;padding:8px 14px;font-size:14px;line-height:1.35;color:#e8edf2;text-align:center;max-width:min(520px,100%);box-sizing:border-box;opacity:0;transform:translateY(6px);transition:opacity .3s,transform .3s}
.cuth .c.on{opacity:1;transform:none}.cuth .c b{color:#4ade80}.cuth .c b.w{color:#fdba74}
.cuth .o{display:flex;align-items:baseline;gap:9px;background:rgba(250,251,253,.97);color:#0f1722;border-radius:16px;padding:9px 18px 8px;box-shadow:0 8px 26px rgba(0,0,0,.38);white-space:nowrap}
.cuth .o small{font-size:12px;color:#51606f;font-weight:600}.cuth .o .n{display:flex;font-size:27px;line-height:32px;font-weight:300;font-variant-numeric:tabular-nums;letter-spacing:-.01em}
.cuth .o .u{font-size:17px;color:#51606f;margin-right:-4px}.cuth .n .d{display:inline-block;height:32px;overflow:hidden}.cuth .n .d i{display:block;font-style:normal;transition:transform .75s cubic-bezier(.2,.8,.2,1)}.cuth .n .d i span{display:block;height:32px;text-align:center}
.cutl{position:absolute;left:0;top:0;z-index:4;display:none;pointer-events:none;font:700 13px/1.25 system-ui,sans-serif;padding:6px 11px;border-radius:99px;white-space:nowrap;background:rgba(18,24,33,.92);color:#fcd34d;border:1px solid #5b4a1d}
.cutl.s{color:#86efac;border-color:#1f5136}html.cutb .cutl.on{display:block}
html.walk .cuth,html.walk .cutl{display:none!important}
@media (max-width:760px){.cutp{width:auto;flex:1 1 auto;min-height:0;border-left:0;border-top:1px solid #222c38}.cutp{padding-top:9px}.cutp .res{margin-top:4px;padding:8px 12px}.cutp .r{margin:6px 0}.cutp .r button{padding:11px 14px}.cutp input[type=range]{height:28px}.cuth{bottom:8px;gap:5px}.cuth .c{font-size:13px;padding:6px 11px}.cuth .o{padding:6px 14px}.cuth .o .n{font-size:22px;line-height:27px}.cuth .n .d,.cuth .n .d i span{height:27px}.cutl{font-size:12px;padding:4px 9px}
#shell:fullscreen .cutp,#shell:-webkit-full-screen .cutp,html.fsx .cutp{flex:0 0 46vh}}
@media (prefers-reduced-motion:reduce){.cuth .n .d i,.cuth .c{transition:none}}`;
document.head.appendChild(css);

const have = i => B.of.every(c => c.months[i].sun == null);         // the panels are in this bill already
const pane = document.createElement('div'); pane.className = 'cutp'; pane.setAttribute('role', 'region'); pane.setAttribute('aria-label', 'Cut the bill');
const lever = (k, name, ctl_, v) => '<div class="lv" data-l="' + k + '"><div class="h"><b>' + name + '</b>' + (v ? '<span class="v"></span>' : ctl_) + '</div>' + (v ? ctl_ : '') + '<div class="s"><span></span><em></em></div></div>';
const sw = (k, name) => '<input type="checkbox" class="sw" role="switch" data-i="' + k + '" aria-label="' + name + '">';
pane.innerHTML = '<div class="t"><b>Cut the bill</b><select aria-label="Which bill"><option value="y">' + N + ' bills to ' + B.months[N - 1].name + '</option>' + B.months.map((m, i) => '<option value="' + i + '">' + m.name + '</option>').reverse().join('') + '</select><button class="x" type="button" aria-label="Close">&#10005;</button></div>' +
  '<div class="res none" aria-live="polite"><div class="big"><span class="amt"></span><span class="st"></span></div><small></small></div>' +
  '<div class="r"><button type="button" class="p" data-a="show">&#9654; Show me</button><button type="button" data-a="reset">Start again</button></div>' +
  lever('t', 'ACs set at', '<input type="range" data-i="t" min="22" max="28" step="1" value="24" aria-label="ACs set at">', 1) +
  (B.yield ? is141 ? lever('kw', 'Solar on the roofs', '<input type="range" data-i="kw" min="0" max="' + FULL + '" step="' + Math.round(FULL / 8) + '" value="0" aria-label="Solar on the roofs">', 1) : lever('kw', 'The roof’s solar, ' + FULL + ' kW', sw('kw', 'Solar on the roof')) : '') +
  (B.idle ? lever('idle', 'No AC in an empty room', sw('idle', 'No AC in an empty room')) : '') +
  (B.over_kw ? lever('peak', 'Peak kept under the sanctioned load', sw('peak', 'Peak kept under the sanctioned load')) : '') +
  '<details><summary>Where these figures come from</summary><div></div></details>';
document.getElementById('side').after(pane);
const hud = document.createElement('div'); hud.className = 'cuth';
hud.innerHTML = '<div class="c" role="status"></div><div class="o"><small></small><span class="u">Rs</span><span class="n" role="img"></span></div>';
const tags = ['', ' s'].map(c => { const e = document.createElement('div'); e.className = 'cutl' + c; return e; });
wrap.append(hud, ...tags);
const q = s => pane.querySelector(s), row = k => q('[data-l="' + k + '"]'), inp = k => q('[data-i="' + k + '"]');
const capt = hud.querySelector('.c'); let captT = 0;
function caption(html, ms) { clearTimeout(captT); if (!html) { capt.classList.remove('on'); return; } capt.innerHTML = html; capt.classList.add('on'); if (ms) captT = setTimeout(() => capt.classList.remove('on'), ms); }

// the bill, its digits rolling to the next thousand
const num = hud.querySelector('.n'); let drawn = '';
function digits(v) {
  const s = (Math.round(v / 1000) * 1000).toLocaleString('en-IN'), shape = s.replace(/\d/g, '0');
  if (shape !== drawn) { drawn = shape; num.innerHTML = [...s].map(c => /\d/.test(c) ? '<span class="d"><i>' + '0123456789'.split('').map(x => '<span>' + x + '</span>').join('') + '</i></span>' : '<span>' + c + '</span>').join(''); }
  const ds = s.replace(/\D/g, ''); num.querySelectorAll('.d i').forEach((e, i) => { e.style.transform = 'translateY(-' + ds[i] * 10 + '%)'; });
  num.setAttribute('aria-label', 'Rs ' + s);
}

// ---------------------------------------------------------------- what stands in the 3D
// in the world's own metres (the building's group is mirrored, and so would be the writing on a coin)
const G = new THREE.Group(); G.visible = false; G.userData.noAO = true; (root.parent || root).add(G);
const X = x => MX * (x - cx), Z = z => z - cz, TOP = is141 ? 3 * LEVEL : 2 * LEVEL + 3.2;
const PILE = is141 ? [[11.5, -9.5], [28.5, -9.5]] : [[28.6, 9], [39.7, 13.6]];         // the bill, what is saved (plan)
const BLOCK = is141 ? [0, 0, 39, 28.5] : [0, 15.5, 34, 26];
const rnd = (() => { let s = 7; return () => (s = (s * 16807) % 2147483647) / 2147483647; })();
function tex(w, h, draw) { const c = document.createElement('canvas'); c.width = w; c.height = h; draw(c.getContext('2d'), w, h); const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 4; return t; }

const BIG = is141 ? 1.4 : 1, H = 0.27 * BIG, RAD = 0.74 * BIG, HIGH = 12, POOL = 300;      // (141 is seen from further off)
const SPOT = (() => { const a = []; for (let i = -4; i <= 4; i++) for (let j = -4; j <= 4; j++) { const x = (i + (j & 1) / 2) * 1.62, z = j * 1.42; a.push([x * BIG, z * BIG, Math.hypot(x, z)]); } return a.sort((p, r) => p[2] - r[2]).slice(0, Math.ceil(POOL / HIGH)); })();
let coins = null, under = [], beams = [], roof = null, pv = null, puffs = null, dots = [];
const cur = new Float32Array(POOL * 3), from = new Float32Array(POOL * 3), to = new Float32Array(POOL * 3), t0 = new Float64Array(POOL), long = new Float32Array(POOL), at = new Int8Array(POOL).fill(2), JIT = [...Array(POOL)].map(() => [(rnd() - 0.5) * 0.1, (rnd() - 0.5) * 0.1, rnd() * 6.28]);
const M4 = new THREE.Matrix4(), Q = new THREE.Quaternion(), E = new THREE.Euler(), V = new THREE.Vector3(), ONE = new THREE.Vector3(1, 1, 1), NONE = new THREE.Vector3(0.0001, 0.0001, 0.0001);
function build() {
  const face = tex(128, 128, (x, w) => { const g = x.createRadialGradient(48, 40, 8, 64, 64, 66); g.addColorStop(0, '#ffe9a3'); g.addColorStop(0.55, '#f2c14a'); g.addColorStop(1, '#c78d1e'); x.fillStyle = g; x.fillRect(0, 0, w, w);
    x.strokeStyle = 'rgba(120,78,8,.75)'; x.lineWidth = 4; x.beginPath(); x.arc(64, 64, 51, 0, 7); x.stroke(); x.fillStyle = 'rgba(112,70,6,.9)'; x.font = '800 50px system-ui,sans-serif'; x.textAlign = 'center'; x.textBaseline = 'middle'; x.fillText('Rs', 64, 68); });
  const edge = tex(256, 8, (x, w, h) => { x.fillStyle = '#e2ab39'; x.fillRect(0, 0, w, h); x.fillStyle = 'rgba(105,66,6,.55)'; for (let i = 0; i < w; i += 6) x.fillRect(i, 0, 2, h); });
  const gold = o => new THREE.MeshStandardMaterial(Object.assign({metalness: 0.62, roughness: 0.36}, o)), cap = gold({map: face});
  coins = new THREE.InstancedMesh(new THREE.CylinderGeometry(RAD, RAD, H, 30), [gold({map: edge}), cap, cap], POOL); coins.frustumCulled = false; coins.userData.noAO = true; G.add(coins);
  for (let i = 0; i < POOL; i++) coins.setMatrixAt(i, M4.compose(V.set(0, -50, 0), Q.identity(), NONE));
  // the ground under each pile: a soft shadow and a ring
  const soft = tex(128, 128, (x, w) => { const g = x.createRadialGradient(64, 64, 6, 64, 64, 64); g.addColorStop(0, 'rgba(0,0,0,.62)'); g.addColorStop(0.62, 'rgba(0,0,0,.4)'); g.addColorStop(1, 'rgba(0,0,0,0)'); x.fillStyle = g; x.fillRect(0, 0, w, w); });
  PILE.forEach((p, i) => { const flat = (geo, mat, y) => { const m = new THREE.Mesh(geo, mat); m.rotation.x = -Math.PI / 2; m.position.set(X(p[0]), y, Z(p[1])); m.renderOrder = 3; G.add(m); return m; };
    if (is141) flat(new THREE.CircleGeometry(5.3 * BIG, 64), new THREE.MeshStandardMaterial({color: 0x39424d, roughness: 0.95}), 0.02);
    under.push(flat(new THREE.PlaneGeometry(10.4 * BIG, 10.4 * BIG), new THREE.MeshBasicMaterial({map: soft, transparent: true, opacity: 0, depthWrite: false}), 0.05));
    flat(new THREE.RingGeometry(4.72 * BIG, 4.95 * BIG, 72), new THREE.MeshBasicMaterial({color: i ? 0x22c55e : 0xf5b431, transparent: true, opacity: 0.9, depthWrite: false}), 0.07); });
  // panels: 141's come down on a roof laid over its top floor; 140-H's are up, and the sun finds them
  const areas = is141 ? [[0.5, 5.4, 38.5, 22.6, TOP + 0.6]] : ['Prompt Cafe', 'Mosque'].filter(n => rooms[n]).map(n => { const r = rooms[n]; return [r.x + 0.2, r.z + 0.4, r.w - 0.4, r.d - 0.8, TOP + 0.7]; }).concat([[0.4, 15.7, 19, 3.4, TOP + 1.1]]);
  if (is141) {
    roof = new THREE.Mesh(new THREE.BoxGeometry(40, 0.24, 24), new THREE.MeshStandardMaterial({color: 0x9d9b95, roughness: 0.96, transparent: true, opacity: 0})); roof.position.set(X(19.6), TOP - 0.1, Z(16.7)); roof.visible = false; G.add(roof);
    const cell = tex(128, 256, (x, w, h) => { x.fillStyle = '#16244a'; x.fillRect(0, 0, w, h); x.strokeStyle = 'rgba(150,175,225,.38)'; x.lineWidth = 1.5; for (let i = 0; i <= 6; i++) { x.beginPath(); x.moveTo(i * w / 6, 0); x.lineTo(i * w / 6, h); x.stroke(); } for (let i = 0; i <= 12; i++) { x.beginPath(); x.moveTo(0, i * h / 12); x.lineTo(w, i * h / 12); x.stroke(); } x.strokeStyle = '#c3ccd6'; x.lineWidth = 7; x.strokeRect(0, 0, w, h); });
    const side = new THREE.MeshStandardMaterial({color: 0xaab4bf, roughness: 0.6}), top = new THREE.MeshStandardMaterial({map: cell, metalness: 0.35, roughness: 0.22});
    pv = new THREE.InstancedMesh(new THREE.BoxGeometry(1.1, 0.05, 2.25), [side, side, top, side, side, side], 7 * 33); pv.frustumCulled = false; pv.visible = false; G.add(pv);
    pv.userData.at = []; for (let r = 0; r < 7; r++) for (let c = 0; c < 33; c++) pv.userData.at.push([X(1.4 + c * 1.15), TOP + 0.62, Z(6.9 + r * 3.22)]);
    pv.userData.born = new Float64Array(7 * 33); pv.userData.n = 0;
  }
  // (soft on every side: shafts of light that face the reader, and a shine lying on the glass)
  const shaft = tex(64, 256, (x, w, h) => { const im = x.createImageData(w, h); for (let j = 0; j < h; j++) for (let i = 0; i < w; i++) { const u = (i - w / 2) / (w / 2), v = j / h, a = Math.exp(-u * u * 5) * (1 - u * u) * Math.pow(v, 0.8) * Math.min(1, (1 - v) * 9), k = (j * w + i) * 4; im.data[k] = im.data[k + 1] = im.data[k + 2] = 255; im.data[k + 3] = 255 * a; } x.putImageData(im, 0, 0); });
  const shine = tex(128, 128, (x, w) => { const g = x.createRadialGradient(64, 64, 2, 64, 64, 64); g.addColorStop(0, 'rgba(255,255,255,.95)'); g.addColorStop(0.45, 'rgba(255,255,255,.4)'); g.addColorStop(1, 'rgba(255,255,255,0)'); x.fillStyle = g; x.fillRect(0, 0, w, w); });
  const lightOf = (map, o) => Object.assign({map, color: 0xffcb6b, transparent: true, opacity: 0, blending: THREE.AdditiveBlending, depthWrite: false}, o);
  for (const [x, z, w, d, y] of areas) {
    const f = new THREE.Mesh(new THREE.PlaneGeometry(w * 1.15, d * 1.3), new THREE.MeshBasicMaterial(lightOf(shine))); f.rotation.x = -Math.PI / 2; f.position.set(X(x + w / 2), y + 0.5, Z(z + d / 2)); f.userData.k = is141 ? 0.1 : 0.34; f.renderOrder = 5; beams.push(f); G.add(f);
    const many = Math.max(1, Math.round(w / 6.5)); for (let i = 0; i < many; i++) { const s = new THREE.Sprite(new THREE.SpriteMaterial(lightOf(shaft, {rotation: -0.42}))); s.center.set(0.5, 0.04); s.scale.set(5.2 + (i % 3), 13 + (i % 2) * 3, 1); s.position.set(X(x + w * (i + 0.5) / many), y, Z(z + d * (0.35 + 0.3 * (i % 2)))); s.userData.k = 0.3 + 0.07 * (i % 3); s.renderOrder = 5; beams.push(s); G.add(s); } }
  beams.forEach(b => { b.visible = false; });
  // the heat the ACs carry out, over the roof: fewer sparks, fewer units
  const n = 170, geo = new THREE.BufferGeometry(); geo.setAttribute('position', new THREE.BufferAttribute(new Float32Array(n * 3), 3)); geo.setAttribute('color', new THREE.BufferAttribute(new Float32Array(n * 3), 3));
  const spark = tex(64, 64, (x, w) => { const g = x.createRadialGradient(32, 32, 1, 32, 32, 32); g.addColorStop(0, 'rgba(255,255,255,1)'); g.addColorStop(0.4, 'rgba(255,255,255,.35)'); g.addColorStop(1, 'rgba(255,255,255,0)'); x.fillStyle = g; x.fillRect(0, 0, w, w); });
  puffs = new THREE.Points(geo, new THREE.PointsMaterial({map: spark, size: 2.3, vertexColors: true, transparent: true, opacity: 0.85, blending: THREE.AdditiveBlending, depthWrite: false})); puffs.frustumCulled = false; puffs.renderOrder = 6; G.add(puffs);
  puffs.userData.seed = [...Array(n)].map(() => [X(BLOCK[0] + 1 + rnd() * (BLOCK[2] - 2)), Z(BLOCK[1] + 1 + rnd() * (BLOCK[3] - 2)), rnd(), 0.16 + rnd() * 0.12, rnd() * 6.28]); puffs.userData.n = 0;
  // the rooms whose ACs ran most with nobody in (the page's own week)
  const mark = (txt, bg) => tex(64, 64, x => { x.fillStyle = bg; x.strokeStyle = '#fff'; x.lineWidth = 5; x.beginPath(); x.arc(32, 32, 27, 0, 7); x.fill(); x.stroke(); x.fillStyle = '#fff'; x.font = '800 34px system-ui,sans-serif'; x.textAlign = 'center'; x.textBaseline = 'middle'; x.fillText(txt, 32, 35); });
  const bad = mark('!', '#ea7a1f'), ok = mark('✓', '#16a34a');
  for (const [name] of ((D.ask || {}).week || []).slice(0, 8)) { const r = rooms[name]; if (!r) continue;
    const s = new THREE.Sprite(new THREE.SpriteMaterial({map: bad, transparent: true, depthTest: false, depthWrite: false})); s.scale.setScalar(1.9); s.position.set(X(r.x + r.w / 2), (r.level || 0) * LEVEL + 2.2, Z(r.z + r.d / 2)); s.visible = false; s.renderOrder = 9; s.userData = {bad, ok}; dots.push(s); G.add(s); }
}

// ---------------------------------------------------------------- what moves
const pose = {bill: 0, coin: 1, n: 0, hop: -1e9, stars: 0, idleAt: 0, beam: 0, beamTo: 0, roof: 0};
let raf = 0, last = 0, busy = 0;                      // drawn until `busy`
const wake = ms => { busy = Math.max(busy, performance.now() + (ms || 1500)); if (!raf && on) { last = performance.now(); raf = requestAnimationFrame(tick); } };
function slot(i, where, n) {                          // coin i of n: on the bill, among the saved, or up in the sky
  const p = PILE[where === 1 ? 1 : 0], k = where === 1 ? n - 1 - i : i, s = SPOT[Math.min(SPOT.length - 1, Math.floor(k / HIGH))];
  return [X(p[0]) + s[0] + JIT[i][0], where === 2 ? 34 : 0.08 + H * (k % HIGH + 0.5), Z(p[1]) + s[1] + JIT[i][1]];
}
function lay(o, now, quick) {
  const coin = coinOf(o.bill), n = Math.min(POOL, Math.round(o.bill / coin)), left = Math.max(0, Math.min(POOL, Math.round((o.bill - o.saved) / coin)));
  const other = coin !== pose.coin || n !== pose.n; pose.coin = coin; pose.n = n; let k = 0;
  const seq = [...Array(POOL).keys()]; if (left < n) seq.reverse();                 // from the top of the pile
  for (const i of seq) { const w = i < left ? 0 : i < n && o.saved > 0 ? 1 : 2; if (w === at[i] && !other) continue;
    const p = slot(i, w, n), new_ = at[i] === 2; at[i] = w; to.set(p, i * 3);
    if (new_ && w !== 2) { cur[i * 3] = p[0]; cur[i * 3 + 1] = 26 + rnd() * 8; cur[i * 3 + 2] = p[2]; }
    from.set(cur.subarray(i * 3, i * 3 + 3), i * 3); t0[i] = now + (CALM || quick ? 0 : Math.min(1500, k++ * 22)); long[i] = CALM ? 1 : quick ? 420 : 850 + rnd() * 250; }
  coins.count = POOL; wake(3200);
}
function coinStep(now) {
  const hop = now - pose.hop;
  for (let i = 0; i < POOL; i++) { const j = i * 3; if (at[i] === 2 && cur[j + 1] > 33) { continue; }
    const u = Math.min(1, Math.max(0, (now - t0[i]) / long[i])), k = u < 0.5 ? 2 * u * u : 1 - Math.pow(-2 * u + 2, 2) / 2, dx = to[j] - from[j], dz = to[j + 2] - from[j + 2], side = Math.hypot(dx, dz);
    cur[j] = from[j] + dx * k; cur[j + 2] = from[j + 2] + dz * k; cur[j + 1] = from[j + 1] + (to[j + 1] - from[j + 1]) * (side > 2 ? k : u * u) + (side > 2 ? Math.sin(Math.PI * u) * 5.5 : 0);
    let y = cur[j + 1], turn = side > 2 && u > 0 && u < 1 ? u * 12.56 : 0;
    if (hop > 0 && at[i] === 1 && u >= 1) { const h = Math.min(1, Math.max(0, (hop - (i % HIGH) * 12) / 620)); y += Math.sin(Math.PI * h) * (0.5 + (i % 5) * 0.35); }
    E.set(turn, JIT[i][2], 0); coins.setMatrixAt(i, M4.compose(V.set(cur[j], y, cur[j + 2]), Q.setFromEuler(E), at[i] === 2 && u >= 1 ? NONE : ONE)); }
  coins.instanceMatrix.needsUpdate = true;
}
function pvStep(now) {
  if (!pv) return; const a = pv.userData, tilt = Q.setFromEuler(E.set(-0.24, 0, 0));
  roof.visible = pose.roof > 0.02; roof.material.opacity = pose.roof; pv.visible = a.n > 0; pv.count = a.at.length;
  a.at.forEach((p, i) => { const u = i < a.n ? Math.min(1, Math.max(0, (now - a.born[i]) / 700)) : 0, b = u < 1 ? 1 - Math.pow(1 - u, 3) : 1;
    pv.setMatrixAt(i, M4.compose(V.set(p[0], p[1] + (1 - b) * 13, p[2]), tilt, u > 0 ? ONE : NONE)); }); pv.instanceMatrix.needsUpdate = true;
}
function puffStep(now) {
  const P = puffs.geometry.attributes.position.array, C = puffs.geometry.attributes.color.array, a = puffs.userData, y0 = is141 && pose.roof < 0.5 ? TOP - 0.8 : TOP + 0.4;
  a.seed.forEach((s, i) => { const u = (s[2] + now / 1000 * s[3]) % 1, f = i < a.n ? Math.sin(Math.PI * u) * 0.75 : 0, j = i * 3;
    P[j] = s[0] + Math.sin(s[4] + u * 5) * 0.8; P[j + 1] = y0 + u * 8; P[j + 2] = s[1] + Math.cos(s[4] + u * 4) * 0.5; C[j] = f; C[j + 1] = f * 0.4; C[j + 2] = f * 0.14; });
  puffs.geometry.attributes.position.needsUpdate = puffs.geometry.attributes.color.needsUpdate = true;
}
function dotStep(now) { dots.forEach((s, i) => { const age = now - pose.idleAt - i * 160; s.visible = S.idle && age > 0; if (!s.visible) return; const ok = age > 1100; if (s.material.map !== (ok ? s.userData.ok : s.userData.bad)) { s.material.map = ok ? s.userData.ok : s.userData.bad; } s.scale.setScalar(1.9 * (1 + 0.35 * Math.max(0, 1 - Math.abs(age - 1100) / 220))); }); }

// ---------------------------------------------------------------- the camera
let fly = null, sway = null;
const _c = new THREE.PerspectiveCamera(), _v = new THREE.Vector3();
function aim() {                                      // the block and both piles in the frame, clear of the bar and the figure
  const pts = [], box = (x, z, w, d, y0, y1) => { for (const a of [x, x + w]) for (const b of [z, z + d]) for (const y of [y0, y1]) pts.push([X(a), y, Z(b)]); };
  box(BLOCK[0], BLOCK[1], BLOCK[2], BLOCK[3], 0, TOP + 2); PILE.forEach(p => box(p[0] - 4.9 * BIG, p[1] - 4.9 * BIG, 9.8 * BIG, 9.8 * BIG, 0, 4.6 * BIG));
  const dir = _v.fromArray(is141 ? [0.2, 0.52, -0.83] : [-0.5, 0.44, -0.75]).normalize().clone(), w = wrap.clientWidth, h = Math.max(1, wrap.clientHeight), lowY = -1 + 2 * (small() ? 58 : 92) / h, highY = 1 - 2 * 62 / h;
  _c.fov = cam.fov; _c.aspect = w / h; _c.near = 0.1; _c.far = 2000; _c.updateProjectionMatrix();
  const mean = k => pts.reduce((s, p) => s + p[k], 0) / pts.length, t = new THREE.Vector3(mean(0), 3, mean(2)); let dist = 60;
  for (let i = 0; i < 30; i++) { _c.position.copy(t).addScaledVector(dir, dist); _c.lookAt(t); _c.updateMatrixWorld(); let l = 9, r = -9, lo = 9, hi = -9;
    for (const p of pts) { _v.set(p[0], p[1], p[2]).project(_c); l = Math.min(l, _v.x); r = Math.max(r, _v.x); lo = Math.min(lo, _v.y); hi = Math.max(hi, _v.y); }
    const th = Math.tan(THREE.MathUtils.degToRad(cam.fov / 2)) * dist, right = new THREE.Vector3(1, 0, 0).applyQuaternion(_c.quaternion), up = new THREE.Vector3(0, 1, 0).applyQuaternion(_c.quaternion);
    t.addScaledVector(right, (l + r) / 2 * th * _c.aspect * 0.8).addScaledVector(up, ((lo + hi) / 2 - (lowY + highY) / 2) * th * 0.8); dist *= 0.35 + 0.65 * Math.max((r - l) / 1.86, (hi - lo) / (highY - lowY)); }
  return {p: t.clone().addScaledVector(dir, dist), t};
}
const small = () => wrap.clientWidth < 620;
function flyTo(a, ms) { fly = {p0: cam.position.clone(), q0: ctl.target.clone(), p1: a.p, q1: a.t, at: performance.now(), ms: CALM ? 1 : ms || 1600}; ctl.maxDistance = Math.max(ctl.maxDistance, a.p.distanceTo(a.t) * 1.4, cam.position.distanceTo(ctl.target)); wake(ms + 300); }
function flyStep(now) { const f = fly, u = Math.min(1, (now - f.at) / f.ms), k = u < 0.5 ? 4 * u * u * u : 1 - Math.pow(-2 * u + 2, 3) / 2; cam.position.lerpVectors(f.p0, f.p1, k); ctl.target.lerpVectors(f.q0, f.q1, k); ctl.update(); if (u >= 1) fly = null; }
function swayStep(now) { const a = 0.13 * Math.sin((now - sway.at) / 4200), o = _v.copy(sway.p).sub(sway.t).applyAxisAngle(new THREE.Vector3(0, 1, 0), a); cam.position.copy(sway.t).add(o); ctl.target.copy(sway.t); ctl.update(); }
const mine = () => { fly = null; sway = null; };       // a hand on the 3D has the camera
cv.addEventListener('pointerdown', mine); cv.addEventListener('wheel', mine, {passive: true});

function place() {                                    // the words over the piles
  if (!on) return; cam.updateMatrixWorld(); const w = wrap.clientWidth, h = wrap.clientHeight;
  tags.forEach((e, i) => { if (!e.classList.contains('on')) return; const n = i ? pose.n - pose.left : pose.left, tall = Math.min(HIGH, Math.max(1, n)) * H; _v.set(X(PILE[i][0]), tall + 0.9, Z(PILE[i][1])).project(cam);
    const half = e.offsetWidth / 2; e.style.transform = 'translate(' + Math.round(Math.min(w - half - 6, Math.max(half + 6, (_v.x + 1) / 2 * w)) - half) + 'px,' + Math.round(Math.max(56, (1 - _v.y) / 2 * h - 26)) + 'px)'; });
}
function tick(now) {
  raf = 0; const dt = Math.min(0.1, (now - last) / 1000); last = now; if (!on) return;
  if (T.view() !== home) { close(true); return; }      // another floor was asked for: that is where the reader is
  if (document.hidden) { raf = requestAnimationFrame(tick); return; }
  if (fly) flyStep(now); else if (sway) swayStep(now);
  const ease = (a, b, s) => a + (b - a) * Math.min(1, dt * s);
  pose.beam = ease(pose.beam, pose.beamTo, 2.4); beams.forEach(b => { b.visible = pose.beam > 0.02; b.material.opacity = pose.beam * b.userData.k * (1 + 0.16 * Math.sin(now / 800 + b.position.x)); });
  pose.roof = pv && (S.kw > 0 || pv.userData.n > 0) ? ease(pose.roof, 1, 5) : ease(pose.roof, 0, 5);
  under.forEach((m, i) => { const n = i ? Math.max(0, pose.n - pose.left) : pose.left; m.material.opacity = ease(m.material.opacity, Math.min(1, n / 60), 3); const k = 0.45 + 0.55 * Math.min(1, n / 90); m.scale.set(k, k, 1); });
  coinStep(now); pvStep(now); puffStep(now); dotStep(now); place(); T.invalidate(80);
  if (now < busy || fly || sway) raf = requestAnimationFrame(tick);
}
ctl.addEventListener('change', place); window.addEventListener('resize', () => { if (on && !fly) { place(); } });

// ---------------------------------------------------------------- the levers
function set(next, quick) {
  const old = S; S = Object.assign({}, S, next); const o = sums(S), now = performance.now(), share = o.saved / o.bill;
  pose.left = Math.max(0, Math.round((o.bill - o.saved) / coinOf(o.bill))); lay(o, now, quick);
  if (S.idle && !old.idle) pose.idleAt = now;
  const days = S.p === 'y' ? 365 : 30; puffs.userData.n = Math.min(puffs.userData.seed.length, Math.round(o.cool / days / (is141 ? 3 : 1.5)));
  const lit = S.kw > 0 && o.sun > 0; pose.beamTo = lit ? is141 ? 0.35 + 0.65 * S.kw / FULL : 1 : 0;
  if (pv) { const a = pv.userData, n = Math.min(a.at.length, Math.round(S.kw / 0.585)); for (let i = a.n; i < n; i++) a.born[i] = now + 250 + (CALM ? 0 : (i - a.n) * 9); a.n = n; }
  const st = medal(share); if (st > pose.stars) pose.hop = now + 1900; pose.stars = st; wake(9000);
  // said
  digits(o.bill - o.saved); hud.querySelector('.o small').textContent = near_(o) ? S.p === 'y' ? N + ' bills, as billed' : B.months[S.p].name + ', as billed' : S.p === 'y' ? N + ' bills, so' : B.months[S.p].name + ', so';
  const near = near_(o), res = q('.res'); res.className = 'res' + (near ? ' none' : o.saved < 0 ? ' more' : '');
  q('.res .amt').textContent = near ? said(o.bill) : said(Math.abs(o.saved)) + (o.saved < 0 ? ' more' : ' less');
  q('.res .st').innerHTML = near || o.saved < 0 ? '' : '★'.repeat(st) + '<i>' + '★'.repeat(3 - st) + '</i>';
  q('.res small').innerHTML = near ? 'as K-Electric billed it. Move a lever, or let it show you.' : o.saved < 0 ? 'on ' + period(S.p) + ', ' + Math.round(-share * 100) + '% over what was billed' :
    Math.round(share * 100) + '% of ' + period(S.p) + (S.p === 'y' ? ': like ' + (share * N).toFixed(1) + ' of the ' + N + ' months free' : ': like ' + Math.round(share * 30) + ' days of it free');
  tags[0].textContent = 'The bill · ' + said(o.bill - o.saved); tags[1].textContent = 'Saved · ' + said(o.saved); tags[0].classList.add('on'); tags[1].classList.toggle('on', o.saved > 0 && !near); place();
  const line = (k, v, text, rs) => { const e = row(k); if (!e) return; if (v != null && e.querySelector('.v')) e.querySelector('.v').textContent = v; e.querySelector('.s span').textContent = text; const m = e.querySelector('.s em'); m.textContent = Math.abs(rs) < 50 ? '' : (rs > 0 ? '−' : '+') + said(Math.abs(rs)); m.className = rs < 0 ? 'o' : ''; };
  line('t', S.t + ' °C', S.t === NOW ? '24 °C now (taken as so)' : S.t > NOW ? (S.t - NOW) + '° warmer than now' : (NOW - S.t) + '° colder than now', o.ac);
  const mine_ = !is141 && months(S.p).every(have);
  line('kw', S.kw ? S.kw + ' kW' : 'none', is141 ? (S.kw ? 'about ' + Math.round(S.kw / 0.585) + ' panels; their price is not in it' : '140-H’s roof has ' + Math.round(B.kwp) + ' kW') : mine_ ? 'up already: this bill has it' : 'up since ' + B.have + ': had it been up all along', o.sun);
  if (row('kw') && !is141) inp('kw').disabled = mine_;
  if (B.idle) line('idle', null, 'now ' + (B.idle.share * 100).toFixed(1) + '% of their running (' + B.idle.span + ')', o.idle);
  if (B.over_kw) line('peak', null, B.over_kw + ' kW over on ' + B.over_m + ' meter' + (B.over_m === 1 ? '' : 's') + ' (' + B.peak + ')', o.peak);
  for (const k of ['t', 'kw', 'idle', 'peak']) { const e = inp(k); if (e) { if (e.type === 'range') e.value = S[k]; else e.checked = !!S[k]; } }
  q('select').value = String(S.p);
  q('details div').innerHTML = [
    'All of it is an estimate, on ' + (S.p === 'y' ? 'the bills of ' + B.months[0].name + ' to ' + B.months[N - 1].name : 'the bill of ' + B.months[S.p].name) + '. One coin is ' + said(coinOf(o.bill)) + '. The bills are K-Electric’s' + (months(S.p).some(i => B.months[i].catch) ? '; ' + B.months.filter((m, i) => m.catch && months(S.p).includes(i)).map(m => m.name).join(', ') + ' also held units of earlier months' : '') + '.',
    '<b>ACs:</b> how the campus’s own bills rose with Karachi’s heat. The sparks over the roof are the heat the ACs carry out: fewer sparks, fewer units.',
    B.yield ? '<b>Solar:</b> what 140-H’s ' + Math.round(B.kwp) + ' kW made in ' + B.yield + ' (' + B.made.toLocaleString('en') + ' units), put to each month’s own sun, and at most half of a bill’s units. ' + (B.proof ? '140-H’s meter behind the panels went from ' + B.proof[0].toLocaleString('en') + ' units to ' + B.proof[1].toLocaleString('en') + ' in a year. ' : '') + 'What panels cost is not in it.' : '',
    B.idle ? '<b>Empty rooms:</b> of what the ACs a camera reads used in seven days, the part with nobody in.' : '',
    B.over_kw ? '<b>Peak:</b> the kW over the sanctioned load, at Rs 1,250 a kW each month.' : ''].filter(Boolean).map(x => '<p>' + x + '</p>').join('');
  return o;
}

// ---------------------------------------------------------------- "Show me": one lever after another
let run = 0;
function stop() { run++; sway = null; caption(''); q('[data-a="show"]').innerHTML = '&#9654; Show me'; }
async function show() {
  const me = ++run, rest = ms => new Promise(r => setTimeout(r, ms)), on_ = () => on && run === me, p = S.p;
  q('[data-a="show"]').innerHTML = '&#9632; Stop'; set(Object.assign({}, START, {p}));
  if (!CALM) { const a = aim(); flyTo(a, 1500); setTimeout(() => { if (on_()) { sway = {p: a.p, t: a.t, at: performance.now()}; wake(); } }, 1550); }
  let o = sums(S), was = 0; caption(p === 'y' ? 'A year of electricity: <b class="w">' + said(o.bill) + '</b>' : B.months[p].name + ': <b class="w">' + said(o.bill) + '</b>');
  await rest(3400);
  const steps = [['ACs at 26 °C, not 24', {t: 26}], [is141 ? 'Panels on both roofs, ' + FULL + ' kW' : 'The roof’s ' + FULL + ' kW of panels, all along', {kw: FULL}], ['No AC running in an empty room', {idle: true}], ['The peak under the sanctioned load', {peak: true}]];
  for (const [text, s] of steps) { if (!on_()) return; const k = Object.keys(s)[0]; if (!row(k) || (k === 'kw' && inp('kw').disabled)) continue;
    set(s); o = sums(S); caption(text + ': <b>−' + said(o.saved - was) + '</b>'); was = o.saved; await rest(4300); }
  if (!on_()) return;
  caption('<b>' + said(o.saved) + ' less</b> ' + (p === 'y' ? 'in a year' : 'on ' + B.months[p].name + '’s bill') + ', about ' + Math.round(o.saved / o.bill * 100) + '%', 9000); pose.hop = performance.now(); wake(6000);
  await rest(5000); if (on_()) { sway = null; q('[data-a="show"]').innerHTML = '&#9654; Show me'; }
}

// ---------------------------------------------------------------- open, close
function open(play) {
  if (on) return true; const st = T.walk(); if (st && st.on) st.exit(true);
  if (T.photoOn()) return false;
  before = T.view(); home = is141 ? 'both' : 'outside'; if (before !== home) T.show(home);
  if (!coins) build(); on = true; G.visible = true; HTML.classList.add('cutb'); pane.scrollTop = 0; at.fill(2); for (let i = 0; i < POOL; i++) cur[i * 3 + 1] = 34; pose.coin = 0;
  set(Object.assign({}, START)); flyTo(aim(), 1700); if (play) setTimeout(() => { if (on) show(); }, 2600); return true;
}
function close(stay) {
  if (!on) return; stop(); on = false; fly = null; G.visible = false; HTML.classList.remove('cutb'); tags.forEach(e => e.classList.remove('on')); if (raf) { cancelAnimationFrame(raf); raf = 0; }
  if (!stay) T.show(before && before !== home ? before : home); T.invalidate(400);
}
q('.x').onclick = () => close(); q('select').onchange = e => { stop(); set({p: e.target.value === 'y' ? 'y' : +e.target.value}); };
q('[data-a="reset"]').onclick = () => { stop(); set(Object.assign({}, START, {p: S.p})); };
q('[data-a="show"]').onclick = () => { if (q('[data-a="show"]').textContent.includes('Stop')) stop(); else show(); };
pane.querySelectorAll('[data-i]').forEach(e => { const k = e.dataset.i; e.addEventListener('input', () => { if (run) stop(); const v = e.type === 'range' ? (k === 'kw' && +e.value > FULL * 0.97 ? FULL : +e.value) : k === 'kw' ? (e.checked ? FULL : 0) : e.checked; if (v !== S[k]) set({[k]: v}, e.type === 'range'); }); });
document.addEventListener('keydown', e => { if (on && e.key === 'Escape') close(); });
setInterval(() => { if (on && T.view() !== home) close(true); }, 500);

window.cutBill = {open, close, set, show, sums, state: () => ({on, S: Object.assign({}, S), sums: sums(S), coins: {n: pose.n, left: pose.left, one: pose.coin}, panels: pv ? pv.userData.n : null, sparks: puffs ? puffs.userData.n : 0, said: q('.res').innerText, caption: capt.classList.contains('on') ? capt.innerText : '', moving: !!raf})};
}
})();
