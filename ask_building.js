// ask_building.js -- "Ask the building": a question box in the 3D that answers by going there.
// ask_building.py puts it on the page with the words it knows.
// 23 Dec 2026, Shamroze: a building you talk to, and the way to a room drawn on its plan, "dono
// compile" in one -- and "cafe stair b 1st floor se": the Cafe floor is reached from the first floor.
//
// A layer of its own over twin_rooms.js, as the fire drill is: it reaches the 3D only through
// window.twinScene (and the walk through window.twinWalk), and puts its own things in one group.
// * Five questions, or a room's name typed. The answer is a place: the 3D flies there, the room
//   glows, a card says what the cameras say now. Whatever it says of a room is the page's own figure
//   (D.ask, and `on` in the page's live feed), never one worked out here.
// * "Show the way": from the Reception, by the walk's own floors, walls, doors and stairs.
//   "Walk it" sets the walk's figure at its start, the line still on the floor.
// * An AC seen on in an empty room that a camera then sees off: the card, or a note, turns green.
// * The night round (office_use.night_round): one line past its rooms, in the order to walk them.
// Rooms only, never a person or a desk; nothing kept, nothing sent.
// window.askBuilding: ask(text), way(room), state() (walk_tools/ask_try.py).
(() => {
const el = document.getElementById('askData');
if (!el) return;
let KNOW;
try { KNOW = JSON.parse(el.textContent); } catch (e) { return; }
let tries = 0;
const wait = setInterval(() => {
  const T = window.twinScene;
  if (T || ++tries > 400) { clearInterval(wait); if (T) { try { init(T); } catch (e) { console.warn('ask', e); } } }
}, 250);

function init(T) {
const {THREE, D, root, cam, ctl, cv, wrap, rooms, MX, cx, cz, LEVEL, is141, esc} = T;
const A = D.ask = D.ask || {}, W = is141 ? null : window.twinWalk, SQ = Math.SQRT2;
const FLOOR = l => ({'-1': 'Basement', 0: 'Ground floor', 1: 'First floor', 2: is141 ? 'Second floor' : 'Cafe floor', 3: 'Roof'})[l] || '';
const short = n => String(n || '').replace(/^14[01](-[CDH](?!\/))? /, '');
const title = n => short(n).replace(/ \((1st|2nd) floor\)$/, '');      // its floor is said beside it
const under = n => { const f = FLOOR((rooms[n] || {}).level || 0); return f === short(n) ? '' : f; };       // "Basement", not twice
const rs = v => 'Rs ' + Math.round(v).toLocaleString('en');
const tens = v => rs(v < 10 ? v : Math.round(v / 10) * 10);           // a week's rupees, as the CEO view and the chat round them
const ORANGE = 0xf59e0b, GREEN = 0x22c55e, BLUE = 0x3b82f6;
const small = () => wrap.clientWidth < 620;

// ---------------------------------------------------------------- what is known of a room now
let onSeen = {}, onV = null, onAt = 0;
// the ACs a camera sees running: {place: {rs, on, of, min}}, the page's figures, as old as the live feed
function running() {
  const L = T.live();                  // what the 3D itself has taken from it last
  if (L && L.on && L.v !== onV) { onV = L.v; onSeen = L.on; onAt = Date.now(); }
  else if (onV == null) { onV = 0; onSeen = A.on || {}; onAt = Date.now(); }
  return onSeen;
}
const mins = o => o.min == null ? null : o.min + Math.floor((Date.now() - onAt) / 60000);
const spell = m => m < 1 ? 'a moment' : m < 60 ? m + ' min' : Math.floor(m / 60) + ' h' + (m % 60 ? ' ' + m % 60 + ' min' : '');
const idle = n => { const r = rooms[n], o = running()[n]; return r && r.people === 0 && r.ac === 'on' && o ? o : null; };
const intel = n => (D.intel && D.intel.rooms && D.intel.rooms[n]) || {};
const ppl = n => n + (n === 1 ? ' person' : ' people');
// a room's own lines: how it stands now
function facts(n) {
  const r = rooms[n], o = idle(n), run = running()[n], x = intel(n), op = (T.ops || {})[n] || {}, out = [];
  if (o) { const m = mins(o);
    out.push('<b class="o">AC on, nobody in</b>' + (m == null ? '' : ' for ' + spell(m)));
    out.push((o.on && o.of > 1 ? o.on + ' of ' + o.of + ' units · ' : '') + (o.rs ? 'about ' + rs(o.rs) + ' an hour' : 'seen by a camera')); }
  else {
    out.push(r.people == null ? '<b class="g">No camera reading now</b>' : r.people ? '<b class="b">' + ppl(r.people) + '</b> in it now' + (x.seats ? ' · ' + x.seats + ' seats' : '') : '<b class="b">Empty now</b>');
    if (r.ac !== 'none' && (x.ac_units || r.ac === 'on' || r.ac === 'off')) out.push(r.ac === 'on' ? 'AC running' + (run && run.on && run.of > 1 ? ' (' + run.on + ' of ' + run.of + ' units)' : '') :
      r.ac === 'off' ? 'AC off' : x.ac_read ? 'AC not read just now' : 'AC in no camera’s sight, so not known');
  }
  if (op.empties && r.people) out.push('Usually empties for the day: ' + esc(op.empties));
  return out;
}

// ---------------------------------------------------------------- the answers
// each: {rooms: [{n, lines?, tone?}], head, none}
const RANK = {critical: 0, high: 1};
function answer(k) {
  const all = D.rooms.map(r => r.name);
  if (k === 'now') {
    const on = all.filter(idle).sort((a, b) => (idle(b).rs || 0) - (idle(a).rs || 0)), out = on.map(n => ({n, tone: ORANGE}));
    const sum = on.reduce((s, n) => s + (idle(n).rs || 0), 0);
    const more = [];
    for (const n of all) for (const i of ((T.ops || {})[n] || {}).issues || []) if (RANK[i.sev] != null && !i.ac_now && !on.includes(n) && rooms[n]) more.push([RANK[i.sev], n, i]);
    more.sort((a, b) => a[0] - b[0]);
    for (const [, n, i] of more) if (!out.some(x => x.n === n)) out.push({n, tone: ORANGE, lines: ['<b class="o">' + esc(i.title) + '</b>', esc(i.why), '<b>Do:</b> ' + esc(i.action) + ' (' + esc(i.owner) + ')']});
    return {rooms: out.slice(0, 9), head: on.length ? (on.length === 1 ? '1 room is' : on.length + ' rooms are') + ' cooling nobody' + (sum ? ' · ' + rs(sum) + ' an hour' : '') : 'To look at',
      none: 'Nothing needs you. No AC a camera reads is running in an empty room.' + (done.length ? ' Switched off while you were here: ' + done.map(d => esc(short(d.n)) + ' ' + d.at).join(', ') + '.' : '')};
  }
  if (k === 'people') {
    const inn = D.rooms.filter(r => !r.out && r.people > 0).sort((a, b) => b.people - a.people);
    return {rooms: inn.slice(0, 8).map(r => ({n: r.name, tone: BLUE})), head: ppl(inn.reduce((s, r) => s + r.people, 0)) + ' in ' + inn.length + ' places', none: 'No camera sees anybody inside now.'};
  }
  if (k === 'free') {
    const all_ = (A.free || []).filter(([n]) => rooms[n]), f = all_.filter(([n]) => rooms[n].people === 0);
    return {rooms: f.map(([n, s]) => ({n, tone: GREEN, lines: ['<b class="n">Free now</b>' + (s ? ' · ' + s + ' chairs' : ''), 'By the camera, not a booking list']})), head: f.length + ' of ' + all_.length + ' meeting rooms free',
      none: all_.length ? 'No meeting room is seen empty now: ' + all_.map(([n]) => esc(short(n)) + ' (' + (rooms[n].people == null ? 'not read' : ppl(rooms[n].people)) + ')').join(', ') + '.' : 'No meeting room is known here.'};
  }
  if (k === 'waste') {
    const w = (A.week || []).filter(([n]) => rooms[n]), sum = w.reduce((s, x) => s + x[1], 0);
    return {rooms: w.slice(0, 8).map(([n, v, h]) => ({n, tone: ORANGE, lines: ['<b class="o">about ' + tens(v) + '</b> in 7 days' + (A.span ? ' (' + esc(A.span) + ')' : ''), 'Its AC ran ' + (h >= 1 ? Math.round(h) + ' h' : 'under an hour') + ' with nobody in', 'Now: ' + facts(n)[0].replace(/<\/?b[^>]*>/g, '')]})),
      head: 'About ' + tens(sum) + ' in ' + w.length + ' room' + (w.length === 1 ? '' : 's'), none: 'No AC a camera reads ran in an empty room in the last seven days.'};
  }
  return null;
}

// ---------------------------------------------------------------- what is typed
const SP = KNOW.spelt || {}, AL = KNOW.alias || {}, STOP = new Set(KNOW.stop || []);
function wordsOf(t) {
  t = String(t || '').normalize('NFD').replace(/\u093c/g, '').replace(/\u0901/g, '\u0902')
    .replace(/[\u0900-\u097f]+/g, m => ' ' + ((KNOW.hindi || {})[m] || ' ') + ' ').normalize('NFKD').replace(/[\u0300-\u036f]/g, '');
  return (t.toLowerCase().match(/[a-z0-9]+/g) || []);
}
const spelt = ws => ws.map(w => SP[w] || w);
function hits(list, said) {
  let best = 0;
  for (const p of list || []) { const w = spelt(wordsOf(p)); if (w.length && w.every(x => said.has(x))) best = Math.max(best, w.length); }
  return best;
}
const TELL = {}; for (const r of D.rooms) TELL[r.name] = wordsOf(r.name).filter(w => !STOP.has(w) && w.length > 1);
// the rooms the words name: one, or a few to choose from
function roomsNamed(ws) {
  const typed = ws.join(' '), said = new Set(ws.map(w => AL[w] || w));
  const same = D.rooms.find(r => wordsOf(r.name).join(' ') === typed || wordsOf(short(r.name)).join(' ') === typed);
  if (same) return [same.name];
  let top = 0; const got = [];
  for (const n in TELL) { const t = TELL[n], k = t.filter(w => said.has(w) || (w.length > 4 && [...said].some(s => s.length > 3 && w.startsWith(s)))).length;
    if (!k) continue; const v = k + (k === t.length ? 0.5 : 0); got.push([v, n]); top = Math.max(top, v); }
  const best = got.filter(g => g[0] === top).map(g => g[1]), main = best.filter(n => said.has(TELL[n][TELL[n].length - 1]));
  return (main.length === 1 ? main : best).slice(0, 6);
}
function ask(text) {
  const ws = wordsOf(text), said = new Set(spelt(ws));
  close();
  if (KNOW.chips.some(c => c[0] === text)) return run(text);
  if (rooms[text]) return room(text);
  if (!ws.length) return null;
  const named = roomsNamed(ws), way = hits(KNOW.way, said) > 0;
  let k = null, top = 0;
  for (const c of KNOW.chips) { const v = hits(KNOW.words[c[0]], said); if (v > top) { top = v; k = c[0]; } }
  // a room named in full beats a question's word ("board room free?" is about the Board Room)
  if (named.length === 1 && (!k || TELL[named[0]].length >= top)) return way && W ? wayTo(named[0]) : room(named[0]);
  if (k) return run(k);
  if (named.length) return pick(named, way);
  note('I know the rooms by name (“cafe”, “creative”) and the questions on the buttons.');
  return null;
}

// ---------------------------------------------------------------- what is drawn in the 3D
const G = new THREE.Group(), gGlow = new THREE.Group(), gWay = new THREE.Group(); G.add(gGlow, gWay); G.userData.noAO = true; root.add(G);
function empty(g) { g.traverse(o => { if (o.geometry) o.geometry.dispose(); if (o.material && !o.userData.keep) { if (o.material.map && o.userData.map) o.material.map.dispose(); o.material.dispose(); } }); g.clear(); }
function tex(w, h, draw) { const c = document.createElement('canvas'); c.width = w; c.height = h; draw(c.getContext('2d'), w, h); const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; return t; }
const FADE = tex(4, 128, (x, w, h) => { const g = x.createLinearGradient(0, 0, 0, h); g.addColorStop(0, 'rgba(255,255,255,0)'); g.addColorStop(0.55, 'rgba(255,255,255,.22)'); g.addColorStop(1, 'rgba(255,255,255,.85)'); x.fillStyle = g; x.fillRect(0, 0, w, h); });
const basic = (color, o) => new THREE.MeshBasicMaterial(Object.assign({color, transparent: true, depthWrite: false, toneMapped: false, side: THREE.DoubleSide}, o));
const roomY = r => (r.level || 0) * LEVEL + (W && !(r.level || 0) && W.groundY ? W.groundY(r.x + r.w / 2, r.z + r.d / 2) : 0);
let glowT = 0, glowName = null;
// a curtain of light round the room and a bright line on its floor's edge
function glow(n, color) {
  empty(gGlow); glowName = n; const r = rooms[n]; if (!r) return;
  const y = roomY(r) + 0.05, x0 = r.x - cx, z0 = r.z - cz, h = 2.7, side = basic(color, {map: FADE, opacity: 0.8}), edge = basic(color, {opacity: 1, depthTest: false});
  for (const [ax, az, bx, bz] of [[0, 0, r.w, 0], [r.w, 0, r.w, r.d], [r.w, r.d, 0, r.d], [0, r.d, 0, 0]]) {
    const g = new THREE.BufferGeometry(), a = [x0 + ax, z0 + az], b = [x0 + bx, z0 + bz];
    g.setAttribute('position', new THREE.BufferAttribute(new Float32Array([a[0], y, a[1], b[0], y, b[1], b[0], y + h, b[1], a[0], y + h, a[1]]), 3));
    g.setAttribute('uv', new THREE.BufferAttribute(new Float32Array([0, 0, 1, 0, 1, 1, 0, 1]), 2)); g.setIndex([0, 1, 2, 0, 2, 3]);
    const m = new THREE.Mesh(g, side); m.renderOrder = 5; gGlow.add(m);
    const e = new THREE.Mesh(new THREE.BoxGeometry(Math.abs(bx - ax) + 0.14, 0.03, Math.abs(bz - az) + 0.14), edge); e.position.set((a[0] + b[0]) / 2, y, (a[1] + b[1]) / 2); e.renderOrder = 6; gGlow.add(e);
  }
  gGlow.userData.side = side; glowT = performance.now() + 6000; wake();
}
// a pin that keeps its size on the screen, with a word or a number in it
function pin(txt, color, size) {
  const m = new THREE.SpriteMaterial({map: tex(96, 120, (x) => { x.fillStyle = color; x.strokeStyle = '#fff'; x.lineWidth = 6; x.beginPath(); x.arc(48, 46, 38, Math.PI * 0.8, Math.PI * 0.2); x.lineTo(48, 114); x.closePath(); x.fill(); x.stroke();
    x.fillStyle = '#fff'; x.textAlign = 'center'; x.textBaseline = 'middle'; x.font = '800 ' + (String(txt).length > 1 ? 40 : 46) + 'px system-ui,sans-serif'; x.fillText(txt, 48, 49); }), depthTest: false, depthWrite: false, toneMapped: false, sizeAttenuation: false});
  const s = new THREE.Sprite(m), k = (size || 1) * (small() ? 0.062 : 0.048); s.scale.set(k * 0.8, k, 1); s.center.set(0.5, 0.03); s.renderOrder = 9; s.userData.map = 1; return s;
}

// ---------------------------------------------------------------- the camera
const DIR = new THREE.Vector3(0.12, 0.95, -0.74).normalize(), _p = new THREE.Vector3(), _t = new THREE.Vector3(), _v = new THREE.Vector3();
let fly = null;
const wide = () => { const a = wrap.clientWidth / Math.max(1, wrap.clientHeight); return a >= 1 ? 1 : 1 / Math.max(a, 0.55); };
function goal(x, y, z, dist) { _t.set(MX * (x - cx), y, z - cz); if (card.dataset.dock) _t.z -= dist * 0.17;      // the card lies under the room on a phone: the room a little higher
  _p.copy(_t).addScaledVector(DIR, dist); }
function flyTo(x, y, z, dist, ms, then) { goal(x, y, z, dist); flyNow(dist, ms, then); }
function flyNow(dist, ms, then) {                 // to _p, looking at _t
  fly = {p0: cam.position.clone(), t0: ctl.target.clone(), p1: _p.clone(), t1: _t.clone(), at: performance.now(), ms: ms || 1500, then};
  ctl.maxDistance = Math.max(ctl.maxDistance, cam.position.distanceTo(ctl.target) * 1.05, dist * 1.3); wake();
}
function flyStep(now) {
  const f = fly, u = Math.min(1, (now - f.at) / f.ms), k = u < 0.5 ? 4 * u * u * u : 1 - Math.pow(-2 * u + 2, 3) / 2;
  cam.position.lerpVectors(f.p0, f.p1, k); ctl.target.lerpVectors(f.t0, f.t1, k);
  cam.position.y += Math.sin(Math.PI * k) * Math.min(8, f.p0.distanceTo(f.p1) * 0.12); ctl.update(); T.invalidate(160);
  if (u >= 1) { fly = null; place(); if (f.then) f.then(); }
}
// a floor shown without a jump: the camera stays where it was, and flies on from there
function floorView(l) {
  const v = 'floor:' + l; if (T.view() === v) return;
  const p = cam.position.clone(), t = ctl.target.clone(); T.show(v);
  ctl.maxDistance = Math.max(ctl.maxDistance, p.distanceTo(t) * 1.05); cam.position.copy(p); ctl.target.copy(t); ctl.update();
}
function seeRoom(n, ms, then) { const r = rooms[n]; floorView(r.level || 0);
  flyTo(r.x + r.w / 2, roomY(r) + 0.6, r.z + r.d / 2, Math.min(30, Math.max(11, Math.hypot(r.w, r.d) * 1.15 + 7)) * wide(), ms, then); }

// ---------------------------------------------------------------- the box, the card
const css = document.createElement('style');
css.textContent = `
.askb{position:absolute;left:50%;bottom:12px;transform:translateX(-50%);z-index:6;width:min(700px,calc(100% - 20px));display:flex;flex-direction:column;gap:8px;font-family:inherit}
.askc{display:flex;gap:6px;overflow-x:auto;scrollbar-width:none;justify-content:safe center}.askc::-webkit-scrollbar{display:none}
.askc button{flex:0 0 auto;font:600 12.5px/1 inherit;font-family:inherit;padding:9px 12px;border-radius:99px;border:1px solid #2f3b4c;background:rgba(18,24,33,.92);color:#dbe4ee;cursor:pointer;white-space:nowrap}
.askc button:hover{background:#223047}.askc button.on{background:#e8edf2;color:#0f1722;border-color:transparent}
.aski{display:flex;align-items:center;gap:6px;background:rgba(250,251,253,.97);border-radius:99px;padding:5px 5px 5px 16px;box-shadow:0 6px 22px rgba(0,0,0,.35)}
.aski input{flex:1;min-width:0;border:0;outline:0;background:none;color:#0f1722;font:500 14.5px/1.2 inherit;font-family:inherit;padding:8px 0}
.aski:focus-within{box-shadow:0 0 0 2px #3b82f6,0 6px 22px rgba(0,0,0,.35)}
.aski input::placeholder{color:#64748b;opacity:1}
.aski button{width:36px;height:36px;flex:0 0 36px;border:0;border-radius:50%;background:#1f2a38;color:#fff;font-size:17px;line-height:1;cursor:pointer}
.askk{position:absolute;z-index:6;width:276px;box-sizing:border-box;background:rgba(18,24,33,.96);border:1px solid #2f3b4c;border-radius:14px;padding:12px 14px;color:#e8edf2;box-shadow:0 10px 30px rgba(0,0,0,.45);font-size:13px;line-height:1.5;display:none}
.askk.on{display:block}.askk[data-dock="1"]{left:10px!important;right:10px;width:auto;top:auto!important;bottom:62px;padding:10px 12px}
.askk .h{color:#9fb0c3;font-size:12px;padding-right:26px}.askk .t{font-size:16px;font-weight:750;padding-right:26px;line-height:1.3}
.askk .t small{color:#9fb0c3;font-weight:500;font-size:12px;margin-left:6px}
.askk .o{color:#fbbf24}.askk .n{color:#4ade80}.askk .b{color:#93c5fd}.askk .g{color:#9fb0c3}
.askk .x{position:absolute;right:6px;top:6px;width:32px;height:32px;border:0;border-radius:9px;background:none;color:#9fb0c3;font-size:15px;cursor:pointer}
.askk .x:hover{background:#223047;color:#fff}
.askk .r{display:flex;flex-wrap:wrap;gap:6px;margin-top:9px}
.askk .r button{font:650 12.5px/1 inherit;font-family:inherit;padding:9px 12px;border-radius:9px;border:1px solid #2f3b4c;background:#1f2a38;color:#e8edf2;cursor:pointer}
.askk .r button.p{background:#3b82f6;border-color:transparent;color:#fff}.askk .r button:hover{filter:brightness(1.15)}
.askk .r button.on{background:#e8edf2;color:#0f1722}
.askk .s{display:flex;flex-wrap:wrap;gap:4px 6px;align-items:center;margin-top:7px;color:#cfd8e3;font-size:12.5px}
.askk .s button{font:600 12.5px/1.2 inherit;font-family:inherit;padding:5px 8px;border-radius:7px;border:0;background:#1f2a38;color:#dbe4ee;cursor:pointer}
.askk[data-dock="1"] .s{flex-wrap:nowrap;overflow-x:auto;scrollbar-width:none;white-space:nowrap}.askk[data-dock="1"] .s>*{flex:0 0 auto}.askk[data-dock="1"] .l{display:flex;gap:4px 14px;overflow-x:auto;white-space:nowrap;scrollbar-width:none;margin-top:6px}.askk[data-dock="1"] .l b{min-width:12px}.askk[data-dock="1"] .l .g,.askk[data-dock="1"] .w{display:none}.askk.rd .s{display:none}.askk .l [data-f]{cursor:pointer}.askk[data-dock="1"] .r{margin-top:7px}.askk[data-dock="1"] .r button{padding:8px 11px}
.askk .s button:hover,.askk .s button.on{background:#2b3a50}.askk .s i{font-style:normal;color:#7f90a5}
.askk .l{margin-top:7px;max-height:170px;overflow-y:auto;font-size:12.5px}.askk .l b{color:#93c5fd;display:inline-block;min-width:19px}
.askk.ok{border-color:#22c55e;box-shadow:0 0 0 1px #22c55e,0 10px 30px rgba(0,0,0,.45)}
.askl{position:absolute;inset:0;z-index:5;pointer-events:none;width:100%;height:100%}
.askn{position:absolute;left:50%;top:96px;transform:translate(-50%,-8px);z-index:8;max-width:calc(100% - 28px);background:rgba(18,24,33,.96);border:1px solid #2f3b4c;color:#e8edf2;border-radius:12px;padding:10px 14px;font-size:13px;line-height:1.45;opacity:0;transition:opacity .25s,transform .25s;pointer-events:none;text-align:center;box-sizing:border-box}
.askn.on{opacity:1;transform:translate(-50%,0)}.askn.ok{border-color:#22c55e}.askn b{color:#4ade80}
.askw{position:absolute;left:50%;top:94px;transform:translateX(-50%);z-index:6;display:none;background:#1d4ed8;color:#fff;font:700 13px/1.25 system-ui,sans-serif;padding:9px 14px;border-radius:99px;white-space:nowrap;pointer-events:none;box-shadow:0 4px 16px rgba(29,78,216,.5)}
html.walk .askb,html.walk .askk,html.walk .askl{display:none!important}html.walk .askw.on{display:block}html.walk.askgo .wk-tip{display:none!important}
html.asks .hint{left:10px;top:88px;bottom:auto;transform:none;padding:5px 10px;border-radius:99px;font-size:11.5px;width:auto;max-width:calc(100% - 20px)}
html.asks .hint #how{display:none}html.asks .hint .kd{margin:0;gap:2px 10px;flex-wrap:nowrap}
@media (max-width:760px){.askb{bottom:8px;gap:6px}.aski input{font-size:16px;padding:6px 0}.askc{justify-content:flex-start}html.asks.askcard .askc{display:none}html.asks .hint{white-space:nowrap;font-size:11px}html.asks.askcard .hint,html.asks.askcard .live{display:none}html.asks .live{max-width:calc(100% - 66px);box-sizing:border-box}}
@media (prefers-reduced-motion:reduce){.askn{transition:none}}`;
document.head.appendChild(css);
const box = document.createElement('div'); box.className = 'askb';
box.innerHTML = '<div class="askc" role="group" aria-label="Questions">' + KNOW.chips.filter(c => c[0] !== 'night' || W).filter(c => c[0] !== 'bill' || D.bill).filter(c => c[0] !== 'play' || (W && window.officeGames)).map(c => '<button type="button" data-k="' + c[0] + '">' + esc(c[1]) + '</button>').join('') +
  '</div><form class="aski"><input type="text" enterkeyhint="search" autocomplete="off" maxlength="80" aria-label="Ask the building" placeholder="' + (small() ? 'Ask, or a room: cafe, ' + (W ? 'masjid…' : 'gym…') : 'Ask the building, or type a room: cafe, ' + (W ? 'masjid, creative…' : 'finance, gym…')) +
  '"><button type="submit" aria-label="Ask">&#8593;</button></form>';
const card = document.createElement('div'); card.className = 'askk'; card.setAttribute('role', 'status');
const line = document.createElementNS('http://www.w3.org/2000/svg', 'svg'); line.setAttribute('class', 'askl'); line.innerHTML = '<path fill="none" stroke="#e8edf2" stroke-width="1.5" opacity=".75"/><circle r="4" fill="#e8edf2"/>';
const toast = document.createElement('div'); toast.className = 'askn'; const going = document.createElement('div'); going.className = 'askw';
wrap.append(line, box, card, toast, going); document.documentElement.classList.add('asks');
const input = box.querySelector('input'), HTML = document.documentElement;
box.querySelectorAll('.askc button').forEach(b => b.onclick = () => ask(b.dataset.k));
box.querySelector('form').onsubmit = e => { e.preventDefault(); const t = input.value.trim(); if (!t) return; input.blur(); ask(t); };
let toastT = 0;
function note(html, ok, ms) { toast.innerHTML = html; toast.classList.toggle('ok', !!ok); toast.classList.add('on'); clearTimeout(toastT); toastT = setTimeout(() => toast.classList.remove('on'), ms || 5200); }
const chip = k => box.querySelectorAll('.askc button').forEach(b => b.classList.toggle('on', b.dataset.k === k));

// the card's place: beside the room, a line to it; on a phone at the foot, over the box
let anchor = null;       // [x, y, z] on the plan, or null (a corner)
function open(html, at, ok) {
  card.innerHTML = '<button class="x" type="button" aria-label="Close">&#10005;</button>' + html; card.classList.toggle('ok', !!ok); card.classList.remove('rd'); card.classList.add('on'); HTML.classList.add('askcard');
  anchor = at || null; dock(); card.querySelector('.x').onclick = close; place();
}
function dock() { if (small()) card.dataset.dock = '1'; else delete card.dataset.dock; }
let onView = null;
function place() {
  if (onView !== T.view()) { onView = T.view(); showLegs(); }             // another floor: what is drawn on it
  const p = line.querySelector('path'), c = line.querySelector('circle'), on = card.classList.contains('on') && !card.dataset.dock;
  line.style.display = on && anchor ? 'block' : 'none';
  if (!on) return;
  const w = wrap.clientWidth, h = wrap.clientHeight, cw = card.offsetWidth, ch = card.offsetHeight, low = h - box.offsetHeight - 24;
  if (!anchor) { card.style.left = '10px'; card.style.top = Math.max(120, low - ch) + 'px'; return; }
  cam.updateMatrixWorld(); _v.set(MX * (anchor[0] - cx), anchor[1], anchor[2] - cz).project(cam);
  const x = (_v.x + 1) / 2 * w, y = (1 - _v.y) / 2 * h, right = x + 70 + cw < w - 10 || x < w / 2;
  const left = Math.min(w - cw - 10, Math.max(10, right ? x + 70 : x - 70 - cw)), top = Math.min(Math.max(120, low - ch), Math.max(120, y - ch * 0.7));
  card.style.left = left + 'px'; card.style.top = top + 'px';
  const seen = _v.z < 1 && x > 0 && x < w && y > 0 && y < h && !(x > left && x < left + cw && y > top && y < top + ch); line.style.display = seen ? 'block' : 'none';
  const ex = right ? left : left + cw, ey = top + 26; p.setAttribute('d', 'M' + x.toFixed(1) + ' ' + y.toFixed(1) + 'L' + ((x + ex) / 2).toFixed(1) + ' ' + ey + 'L' + ex.toFixed(1) + ' ' + ey); c.setAttribute('cx', x.toFixed(1)); c.setAttribute('cy', y.toFixed(1));
}
ctl.addEventListener('change', place); window.addEventListener('resize', () => { dock(); place(); });
if (window.ResizeObserver) new ResizeObserver(() => { dock(); place(); }).observe(wrap);
const atRoom = n => { const r = rooms[n]; return [r.x + r.w / 2, roomY(r) + 1.2, r.z + r.d / 2]; };

// ---------------------------------------------------------------- one room, one question, a choice
let cur = null;          // what the card is about: {k, list, i, head} or {n}
function close() {
  cur = null; stopWay(); empty(gGlow); glowName = null; card.classList.remove('on', 'ok'); HTML.classList.remove('askcard'); line.style.display = 'none'; chip(null); fly = null; T.invalidate(300);
}
function leaveWalk() { const st = T.walk(); if (st && st.on) st.exit(true); }
function tone(n) { return idle(n) ? ORANGE : BLUE; }
function draw(again) {
  const c = cur; if (!c) return;
  const it = c.list ? c.list[c.i] : {n: c.n}, n = it.n, r = rooms[n], many = c.list && c.list.length > 1;
  const lines = it.lines && !(c.k === 'now' && idle(n)) ? it.lines : facts(n);
  const buttons = (W ? '<button type="button" class="p" data-a="way">Show the way</button>' : '') + (many ? '<button type="button" data-a="prev" aria-label="Before">&#8249;</button><button type="button" data-a="next">Next &#8250;</button>' : '');
  open((c.head ? '<div class="h">' + c.head + (many ? ' · ' + (c.i + 1) + ' of ' + c.list.length : '') + '</div>' : '') +
    '<div class="t">' + esc(title(n)) + '<small>' + under(n) + '</small></div>' + lines.map(x => '<div>' + x + '</div>').join('') + (buttons ? '<div class="r">' + buttons + '</div>' : ''), atRoom(n));
  const q = a => card.querySelector('[data-a="' + a + '"]');
  if (q('way')) q('way').onclick = () => wayTo(n);
  if (q('next')) { q('next').onclick = () => { c.i = (c.i + 1) % c.list.length; draw(); }; q('prev').onclick = () => { c.i = (c.i + c.list.length - 1) % c.list.length; draw(); }; }
  if (!again) { leaveWalk(); glow(n, it.tone || tone(n)); seeRoom(n); }
}
function room(n) { chip(null); cur = {n}; draw(); return n; }
function run(k) {
  if (k === 'bill') return bill(0);
  if (k === 'play') { chip(null); if (W && window.officeGames) window.officeGames.open(); return k; }        // office_games.py: the games, a layer of their own
  chip(k);
  if (k === 'night') return round(0);
  const a = answer(k);
  if (!a.rooms.length) { chip(null); note(a.none, k === 'now', 7000); return []; }
  cur = {k, list: a.rooms, i: 0, head: a.head}; draw(); return a.rooms.map(x => x.n);
}
// "Cut the bill" is a layer of its own (cut_bill.js), ready a moment after this one
function bill(n) { chip(null); if (window.cutBill) return window.cutBill.open() ? 'bill' : null; if (n > 20 || !D.bill) { note('The bills are not on this page now.'); return null; } setTimeout(() => bill(n + 1), 300); return 'bill'; }
function pick(names, way) {
  open('<div class="h">Which one?</div><div class="r">' + names.map((n, i) => '<button type="button" data-i="' + i + '">' + esc(short(n)) + '</button>').join('') + '</div>');
  card.querySelectorAll('[data-i]').forEach(b => b.onclick = () => { const n = names[+b.dataset.i]; close(); if (way && W) wayTo(n); else room(n); });
  return names;
}

// ---------------------------------------------------------------- the way: floors as cells
// as the fire drill's (fire_drill.js makeGrid): where the walk's figure can stand, its walls and doors
const CELL = 0.2, CLEAR = 0.24, NEAR = 0.55, grids = {};
function bounds(l) {
  let b = l > 0 || l < 0 ? [W.BUILDING[0], W.BUILDING[1], W.BUILDING[0] + W.BUILDING[2], W.BUILDING[1] + W.BUILDING[3]] : [1e9, 1e9, -1e9, -1e9];
  const add = (x, z, w, d) => { b = [Math.min(b[0], x), Math.min(b[1], z), Math.max(b[2], x + w), Math.max(b[3], z + d)]; };
  if (l === 1) add(W.ANNEX[0] - 1.8, W.ANNEX[1], W.ANNEX[2] + 1.8, W.ANNEX[3]);
  D.rooms.filter(r => (r.level || 0) === l && r.w > 0).forEach(r => add(r.x, r.z, r.w, r.d));
  return [b[0] - 1, b[1] - 1, b[2] + 1, b[3] + 1];
}
function grid(l) {
  if (grids[l]) return grids[l];
  T.walk().ready(l); const segs = W.floorSegs(l);
  const [x0, z0, x1, z1] = bounds(l), nx = Math.ceil((x1 - x0) / CELL), nz = Math.ceil((z1 - z0) / CELL), free = new Uint8Array(nx * nz);      // 0 no floor, 1 floor, 2 floor close by a wall
  for (let j = 0; j < nz; j++) for (let i = 0; i < nx; i++) free[j * nx + i] = W.walkable(l, x0 + (i + 0.5) * CELL, z0 + (j + 0.5) * CELL) ? 1 : 0;
  for (const r of D.rooms) if ((r.level || 0) === l && /glass/i.test(r.name))      // nobody walks over a skylight
    for (let j = 0; j < nz; j++) for (let i = 0; i < nx; i++) { const x = x0 + (i + 0.5) * CELL, z = z0 + (j + 0.5) * CELL; if (x > r.x - 0.1 && x < r.x + r.w + 0.1 && z > r.z - 0.1 && z < r.z + r.d + 0.1) free[j * nx + i] = 0; }
  for (const s of segs) {
    const ax = s[0], az = s[1], ux = s[2] - ax, uz = s[3] - az, L2 = ux * ux + uz * uz || 1e-9;
    const i0 = Math.max(0, Math.floor((Math.min(s[0], s[2]) - NEAR - x0) / CELL)), i1 = Math.min(nx - 1, Math.floor((Math.max(s[0], s[2]) + NEAR - x0) / CELL));
    const j0 = Math.max(0, Math.floor((Math.min(s[1], s[3]) - NEAR - z0) / CELL)), j1 = Math.min(nz - 1, Math.floor((Math.max(s[1], s[3]) + NEAR - z0) / CELL));
    for (let j = j0; j <= j1; j++) for (let i = i0; i <= i1; i++) {
      const px = x0 + (i + 0.5) * CELL - ax, pz = z0 + (j + 0.5) * CELL - az, t = Math.max(0, Math.min(1, (px * ux + pz * uz) / L2)), d = Math.hypot(px - ux * t, pz - uz * t), k = j * nx + i;
      if (d < CLEAR) free[k] = 0; else if (d < NEAR && free[k]) free[k] = 2;
    }
  }
  return (grids[l] = {l, x0, z0, nx, nz, free});
}
const centre = (g, c) => [g.x0 + (c % g.nx + 0.5) * CELL, g.z0 + (Math.floor(c / g.nx) + 0.5) * CELL];
function cellNear(g, x, z, rmax) {
  const i0 = Math.floor((x - g.x0) / CELL), j0 = Math.floor((z - g.z0) / CELL), n = Math.ceil((rmax || 2.5) / CELL); let best = -1, bd = 1e9;
  for (let dj = -n; dj <= n; dj++) for (let di = -n; di <= n; di++) { const i = i0 + di, j = j0 + dj; if (i < 0 || j < 0 || i >= g.nx || j >= g.nz) continue;
    const d = di * di + dj * dj; if (d < bd && g.free[j * g.nx + i]) { bd = d; best = j * g.nx + i; } }
  return best;
}
const D8 = [[1, 0, 1], [-1, 0, 1], [0, 1, 1], [0, -1, 1], [1, 1, SQ], [1, -1, SQ], [-1, 1, SQ], [-1, -1, SQ]];
// metres from one cell to every other, and where each was come to from (a wall's side costs more: the way keeps off it)
function field(g, src) {
  const N = g.nx * g.nz, nx = g.nx, dist = new Float64Array(N).fill(Infinity), from = new Int32Array(N).fill(-1), hd = [], hc = [];
  const push = (d, c) => { let i = hd.length; hd.push(d); hc.push(c); while (i > 0) { const p = (i - 1) >> 1; if (hd[p] <= d) break; hd[i] = hd[p]; hc[i] = hc[p]; i = p; } hd[i] = d; hc[i] = c; };
  const pop = () => { const c = hc[0], ld = hd.pop(), lc = hc.pop(), n = hd.length; if (n) { let i = 0; for (;;) { let m = 2 * i + 1; if (m >= n) break; if (m + 1 < n && hd[m + 1] < hd[m]) m++; if (hd[m] >= ld) break; hd[i] = hd[m]; hc[i] = hc[m]; i = m; } hd[i] = ld; hc[i] = lc; } return c; };
  if (src >= 0) { dist[src] = 0; push(0, src); }
  while (hd.length) {
    const d = hd[0], c = pop(); if (d > dist[c]) continue;
    const i = c % nx, j = (c - i) / nx;
    for (const [di, dj, w] of D8) { const ii = i + di, jj = j + dj; if (ii < 0 || jj < 0 || ii >= nx || jj >= g.nz) continue;
      const k = jj * nx + ii, f = g.free[k]; if (!f || (di && dj && (!g.free[j * nx + ii] || !g.free[jj * nx + i]))) continue;
      const nd = d + w * CELL * (f === 2 ? 1.8 : 1); if (nd < dist[k]) { dist[k] = nd; from[k] = c; push(nd, k); } }
  }
  return {g, src, dist, from};
}
// the cells back to the field's start, straightened where nothing is in between, its corners rounded
function pathTo(f, c) {
  const g = f.g; if (c < 0 || !isFinite(f.dist[c])) return null;
  const cs = []; for (let k = c; k >= 0; k = f.from[k]) cs.push(k); cs.reverse();
  const P = cs.map(k => centre(g, k)), tight = cs.map(k => g.free[k] === 2), out = [P[0]];
  const clear = (a, b, near) => { const n = Math.ceil(Math.hypot(b[0] - a[0], b[1] - a[1]) / 0.1); for (let i = 1; i < n; i++) { const x = a[0] + (b[0] - a[0]) * i / n, z = a[1] + (b[1] - a[1]) * i / n,
    q = g.free[Math.floor((z - g.z0) / CELL) * g.nx + Math.floor((x - g.x0) / CELL)]; if (!q || (q === 2 && !near)) return false; } return true; };
  for (let i = 0; i < P.length - 1;) { let j = Math.min(P.length - 1, i + 160), near = false; for (let k = i; k <= j; k++) if (tight[k]) { near = true; break; }
    while (j > i + 1 && !clear(P[i], P[j], near && (tight[i] || tight[j] || j - i < 14))) j -= j - i > 24 ? 4 : 1;
    out.push(P[j]); i = j; }
  const R2 = [out[0]];
  for (let i = 1; i < out.length - 1; i++) { const a = out[i - 1], b = out[i], d = out[i + 1], la = Math.hypot(a[0] - b[0], a[1] - b[1]), lb = Math.hypot(d[0] - b[0], d[1] - b[1]), r = Math.min(0.55, la / 2.2, lb / 2.2);
    const p = [b[0] + (a[0] - b[0]) * r / la, b[1] + (a[1] - b[1]) * r / la], q = [b[0] + (d[0] - b[0]) * r / lb, b[1] + (d[1] - b[1]) * r / lb];
    for (let t = 0; t <= 1; t += 0.25) R2.push([(1 - t) * (1 - t) * p[0] + 2 * t * (1 - t) * b[0] + t * t * q[0], (1 - t) * (1 - t) * p[1] + 2 * t * (1 - t) * b[1] + t * t * q[1]]); }
  if (out.length > 1) R2.push(out[out.length - 1]);
  return R2;
}
const floorY = (l, x, z) => l * LEVEL + (l === 0 && W.groundY ? W.groundY(x, z) : 0) + 0.09;
const lengthOf = pts => { let m = 0; for (let i = 1; i < pts.length; i++) m += Math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1], pts[i][2] - pts[i - 1][2]); return m; };
const fields = {};
function fieldAt(l, x, z) { const g = grid(l), c = cellNear(g, x, z), k = l + ':' + c; return fields[k] || (fields[k] = field(g, c)); }
// where a room is entered to: its middle where a door leads there, else before its door
function inside(n) { const r = rooms[n], l = r.level || 0, g = grid(l), s = T.walk().doorSpot(n); return {l, tries: [cellNear(g, r.x + r.w / 2, r.z + r.d / 2, Math.max(1.5, Math.min(r.w, r.d) / 2)), s ? cellNear(g, s.p[0], s.p[1], 1) : -1]}; }
function reach(f, spot) { return spot.tries.find(c => c >= 0 && isFinite(f.dist[c])); }
// a way ends a step and a half inside its room, not on the table in its middle
function short_(pts, r) {
  const at = p => p[0] > r.x && p[0] < r.x + r.w && p[2] > r.z && p[2] < r.z + r.d; let i = pts.length - 1; while (i >= 0 && at(pts[i])) i--;
  if (i < 0) return pts;
  const out = pts.slice(0, i + 1); let m = 0, a = pts[i];
  for (let k = i + 1; k < pts.length; k++) { const b = pts[k], L = Math.hypot(b[0] - a[0], b[2] - a[2]), n = Math.max(1, Math.ceil(L / 0.2)); let end = null;
    for (let q = 1; q <= n; q++) { const p = a.map((v, j) => v + (b[j] - v) * q / n); if (at(p)) m += L / n; if (m >= 1.5) { end = p; break; } }
    if (end) { out.push(end); return out; } out.push(b); a = b; }
  return out;
}
// legs from a point on floor l to a room: over the floors by the stairs people use, the shortest of the ways
function legsTo(l, p, n) {
  const to = inside(n), ways = T.walk().ways(); let best = null;
  const flat = (l0, a, c) => { const pts = pathTo(fieldAt(l0, a[0], a[1]), c); return pts && {k: 'floor', l: l0, pts: pts.map(q => [q[0], floorY(l0, q[0], q[1]), q[1]])}; };
  (function go(l0, a, legs, m, used) {
    if (best && m >= best.m) return;
    const f = fieldAt(l0, a[0], a[1]);
    if (l0 === to.l) { const c = reach(f, to); if (c != null) { const g = flat(l0, a, c); if (g && (!best || m + f.dist[c] < best.m)) { g.pts = short_(g.pts, rooms[n]); const e = g.pts[g.pts.length - 1]; best = {m: m + f.dist[c], legs: legs.concat(g), end: [e[0], e[2]]}; } } }
    if (used.length > 2) return;
    for (const w of ways) { if (used.includes(w.id) || (w.lo !== l0 && w.hi !== l0)) continue;
      const up = w.lo === l0, at = up ? w.foot : w.top, off = up ? w.top : w.foot, l1 = up ? w.hi : w.lo;
      if (Math.abs(l1 - to.l) > Math.abs(l0 - to.l)) continue;                      // never away from the floor it is going to
      const c = cellNear(f.g, at[0], at[1], 1.2); if (c < 0 || !isFinite(f.dist[c])) continue;
      const g = flat(l0, a, c); if (!g) continue;
      const y0 = w.lo * LEVEL + 0.1, tr = [[w.foot[0], y0, w.foot[1]]].concat(w.path.map(q => [q[0], y0 + q[2], q[1]]), [[w.top[0], y0 + LEVEL, w.top[1]]]);
      if (!up) tr.reverse();
      go(l1, off, legs.concat(g, {k: 'stair', lo: w.lo, hi: w.hi, up, name: w.name, pts: tr}), m + f.dist[c] + 8 + (w.far && n !== '140-H Commons' ? w.far : 0), used.concat(w.id)); }
  })(l, p, [], 0, []);
  return best;
}

// ---------------------------------------------------------------- the way: its line
const ARROWS = tex(128, 64, (x, w, h) => { x.fillStyle = '#2f7bff'; x.fillRect(0, 0, w, h); x.fillStyle = '#1d55d6'; x.fillRect(0, 0, w, 5); x.fillRect(0, h - 5, w, 5); x.strokeStyle = '#fff'; x.lineWidth = 11; x.lineCap = x.lineJoin = 'round'; x.beginPath(); x.moveTo(50, 17); x.lineTo(68, 32); x.lineTo(50, 47); x.stroke(); });
ARROWS.wrapS = THREE.RepeatWrapping; ARROWS.anisotropy = 8;
let wayMat = null;
function ribbon(leg) {
  const P = [leg.pts[0]]; for (let i = 1; i < leg.pts.length; i++) { const a = leg.pts[i - 1], b = leg.pts[i], n = Math.max(1, Math.ceil(Math.hypot(b[0] - a[0], b[1] - a[1], b[2] - a[2]) / 0.3)); for (let k = 1; k <= n; k++) P.push(a.map((v, q) => v + (b[q] - v) * k / n)); }
  const n = P.length, w = 0.21, pos = new Float32Array(n * 6), uv = new Float32Array(n * 4), idx = [], cum = [0]; let nx = 0, nz = 1;
  for (let k = 0; k < n; k++) { const a = P[Math.max(0, k - 1)], b = P[Math.min(n - 1, k + 1)], dx = b[0] - a[0], dz = b[2] - a[2], L = Math.hypot(dx, dz); if (L > 1e-3) { nx = -dz / L; nz = dx / L; }
    if (k) cum.push(cum[k - 1] + Math.hypot(P[k][0] - P[k - 1][0], P[k][1] - P[k - 1][1], P[k][2] - P[k - 1][2]));
    pos.set([P[k][0] - cx + nx * w, P[k][1], P[k][2] - cz + nz * w, P[k][0] - cx - nx * w, P[k][1], P[k][2] - cz - nz * w], 6 * k); uv.set([cum[k] / 0.85, 0, cum[k] / 0.85, 1], 4 * k);
    if (k < n - 1) idx.push(2 * k, 2 * k + 1, 2 * k + 2, 2 * k + 1, 2 * k + 3, 2 * k + 2); }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(pos, 3)); g.setAttribute('uv', new THREE.BufferAttribute(uv, 2)); g.setIndex(idx);
  const m = new THREE.Mesh(g, wayMat); m.frustumCulled = false; m.renderOrder = 7; gWay.add(m); return Object.assign(leg, {P, cum, m: cum[n - 1], mesh: m});
}
function along(leg, s) { const c = leg.cum; let a = 0, b = c.length - 1; while (b - a > 1) { const k = (a + b) >> 1; if (c[k] <= s) a = k; else b = k; } const u = Math.min(1, Math.max(0, (s - c[a]) / ((c[b] - c[a]) || 1)));
  return {i: a, p: leg.P[a].map((v, q) => v + (leg.P[b][q] - v) * u)}; }
let route = null, play = null, walkOn = null;
function stopWay() { play = null; route = null; walkOn = null; going.classList.remove('on'); HTML.classList.remove('askgo'); empty(gWay); if (wayMat) { wayMat.dispose(); wayMat = null; } }
// the parts of the line on the floor shown
function showLegs() {
  const v = T.view(), l = v.startsWith('floor:') ? +v.slice(6) : rooms[v] ? rooms[v].level || 0 : null;
  gGlow.visible = l == null || !rooms[glowName] || (rooms[glowName].level || 0) === l; if (!route) return;
  for (const g of route.legs) g.mesh.visible = l == null || (g.k === 'stair' ? l === g.lo || l === g.hi : g.l === l);
  for (const s of route.pins || []) s.visible = l == null || s.userData.l === l;
}
function lay(r) {
  route = r; wayMat = basic(0xffffff, {map: ARROWS, opacity: 0.96, depthTest: false}); wayMat.userData.keep = 1;
  r.legs.forEach(ribbon); r.m = r.legs.reduce((s, g) => s + g.m, 0); r.legs.forEach(g => g.mesh.geometry.setDrawRange(0, 0));
  r.head = pin('●', '#1d4ed8', 1.05); gWay.add(r.head); r.head.visible = false;
}
const legView = g => g.k === 'stair' ? g.lo : g.l;
const dist = () => (small() ? 19 : 17) * wide();
function start(r, secs) {
  play = {i: 0, s: 0, v: r.m / secs, follow: true, view: null}; const p = r.legs[0].P[0]; floorView(legView(r.legs[0])); play.view = T.view(); showLegs();
  r.legs.forEach(g => g.mesh.geometry.setDrawRange(0, 0)); r.head.visible = true; r.head.position.set(p[0] - cx, p[1], p[2] - cz);
  const q = play; q.wait = true; flyTo(p[0], p[1], p[2], dist(), 1100, () => { q.wait = false; }); wake();
}
function playStep(dt) {
  const q = play, r = route; if (!q || q.wait) return;
  if (T.view() !== q.view) { settle(); return; }                      // somebody chose another floor: the line stands as it is
  const g = r.legs[q.i]; q.s += q.v * dt; const h = along(g, Math.min(q.s, g.m)); g.mesh.geometry.setDrawRange(0, 6 * (h.i + (q.s >= g.m ? 1 : 0)));
  r.head.position.set(h.p[0] - cx, h.p[1], h.p[2] - cz);
  if (q.follow) { goal(h.p[0], h.p[1], h.p[2], dist()); const k = 1 - Math.exp(-dt * 4.5); ctl.target.lerp(_t, k); cam.position.lerp(_p, k); ctl.update(); }
  T.invalidate(160);
  if (q.s < g.m) return;
  q.s = 0; if (++q.i >= r.legs.length) { settle(); if (r.end) r.end(); return; }
  floorView(legView(r.legs[q.i])); q.view = T.view(); showLegs();
}
function settle() { play = null; if (!route) return; route.legs.forEach(g => g.mesh.geometry.setDrawRange(0, Infinity)); route.head.visible = false; showLegs(); T.invalidate(500); arrowsT = performance.now() + (T.phone ? 9000 : 25000); wake(); }
let arrowsT = 0;
const said = m => m < 95 ? Math.max(5, Math.round(m / 5) * 5) + ' m' : Math.round(m / 10) * 10 + ' m';
const minutes = r => { const f = r.legs.filter(g => g.k === 'stair').length, s = r.legs.reduce((a, g) => a + (g.k === 'floor' ? g.m / 1.2 : 12), 0); return s < 50 ? 'under a minute' : 'about ' + Math.max(1, Math.round(s / 60)) + ' min'; };
function pills(r) {
  const out = []; r.legs.forEach((g, i) => { if (g.k === 'stair') out.push('<i>' + (g.up ? '&#8599; ' : '&#8600; ') + esc(g.name) + '</i>');
    else if (!i || r.legs[i - 1].k === 'stair') { let m = 0; for (let k = i; k < r.legs.length && r.legs[k].k === 'floor'; k++) m += r.legs[k].m; out.push('<button type="button" data-f="' + g.l + '">' + FLOOR(g.l) + (m > 3 ? ' ' + said(m) : '') + '</button>'); } });
  return '<div class="s">' + out.join('') + '</div>';
}
// one floor's part of the line, all of it in the frame
function seeFloor(l) {
  settle(); floorView(l); showLegs(); let x0 = 1e9, x1 = -1e9, z0 = 1e9, z1 = -1e9; const P = [];
  for (const g of route.legs) if (g.k === 'floor' && g.l === l) for (const p of g.P) { P.push(p); x0 = Math.min(x0, p[0]); x1 = Math.max(x1, p[0]); z0 = Math.min(z0, p[2]); z1 = Math.max(z1, p[2]); }
  if (!P.length) return;
  // clear of the card: over it on a phone, to its right on a laptop
  const c = cam.clone(), y = l * LEVEL, dock = !!card.dataset.dock, low = dock ? -0.2 : -0.6, left = dock ? -0.9 : 2 * (card.offsetWidth + 24) / wrap.clientWidth - 1, r = new THREE.Vector3(); let far = 13;
  for (; far < 110; far *= 1.08) { goal((x0 + x1) / 2, y, (z0 + z1) / 2, far); c.position.copy(_p); c.up.set(0, 1, 0); c.lookAt(_t); c.updateMatrixWorld();
    r.setFromMatrixColumn(c.matrixWorld, 0).multiplyScalar(-(left + 0.9) / 2 * far * Math.tan(cam.fov * Math.PI / 360) * cam.aspect); _p.add(r); _t.add(r); c.position.copy(_p); c.updateMatrixWorld();
    if (P.every(p => { _v.set(MX * (p[0] - cx), p[1], p[2] - cz).project(c); return _v.x > left && _v.x < 0.9 && _v.y > low && _v.y < 0.66; })) break; }
  flyNow(far, 1100);
}
function wire() {
  card.querySelectorAll('[data-f]').forEach(b => b.onclick = () => seeFloor(+b.dataset.f));
  const q = a => card.querySelector('[data-a="' + a + '"]');
  if (q('walk')) q('walk').onclick = walkIt;
  if (q('again')) q('again').onclick = () => { if (route) start(route, route.secs); };
}
const FROM = '140-H Reception';
function wayTo(n) {
  if (!W || !rooms[n]) return null;
  close(); leaveWalk(); cur = {way: n};
  if (n === FROM) { room(n); note('The way starts here, at the Reception.'); return null; }
  open('<div class="h">Finding the way…</div><div class="t">' + esc(short(n)) + '</div>');
  setTimeout(() => {
    if (!cur || cur.way !== n) return;
    const s = inside(FROM), g = grid(0), p = centre(g, s.tries.find(c => c >= 0)), got = legsTo(0, p, n);
    if (!got) { room(n); note('No way to ' + esc(short(n)) + ' is drawn on the plan yet.'); return; }
    lay({legs: got.legs, to: n}); const r = route; r.secs = Math.min(13, Math.max(5, r.m / 9));
    const show = () => { open('<div class="h">From the Reception · ' + said(r.m) + ', ' + minutes(r) + ' on foot</div><div class="t">' + esc(title(n)) + '<small>' + under(n) + '</small></div>' + pills(r) + '<div class="w">' + facts(n)[0] + '</div>' +
      '<div class="r"><button type="button" class="p" data-a="walk">Walk it</button><button type="button" data-a="again">Show again</button></div>', null); wire(); };
    show(); r.end = () => { if (route !== r) return; glow(n, tone(n)); seeRoom(n, 1200); };
    start(r, r.secs);
  }, 40);
  return n;
}

// ---------------------------------------------------------------- the night round
function round(i) {
  const N = A.night;
  if (!N || !N.walks.length) { chip(null); note('Not enough nights are watched yet to plan a round.'); return null; }
  close(); leaveWalk(); chip('night'); cur = {night: i}; const w = N.walks[i];
  open('<div class="h">Drawing the round…</div><div class="t">' + w.at + '</div>');
  setTimeout(() => {
    if (!cur || cur.night !== i) return;
    const left = w.rooms.filter(n => rooms[n]), order = [], off = [], legs = [], ways = T.walk().ways(), entry = {0: null, '-1': 'base', 1: 'hs', 2: 'cafe'};
    let l = 0, p = centre(grid(0), inside('140-H Entrance').tries.find(c => c >= 0));
    for (const f of [0, -1, 1, 2]) {
      let mine = left.filter(n => (rooms[n].level || 0) === f), e = ways.find(x => x.id === entry[f]), at = f === l ? p : e ? (f === e.lo ? e.foot : e.top) : null;
      while (mine.length && at) {
        const F = fieldAt(f, at[0], at[1]); let best = null, bd = Infinity;
        for (const n of mine) { const c = reach(F, inside(n)); if (c != null && F.dist[c] < bd) { bd = F.dist[c]; best = n; } }
        if (!best) { off.push(...mine); break; }
        const got = legsTo(l, p, best); mine = mine.filter(n => n !== best); if (!got) { off.push(best); continue; }
        legs.push(...got.legs); order.push({n: best, p: got.end, l: f, leg: legs.length - 1}); l = f; p = at = got.end;
      }
    }
    if (!order.length) { close(); note('No way past these rooms is drawn on the plan yet.'); return; }
    lay({legs, stops: order}); const r = route; r.secs = Math.min(26, Math.max(9, r.m / 14));
    r.pins = order.map((o, k) => { const hot = idle(o.n), s = pin(String(k + 1), hot ? '#d97706' : '#1d4ed8', 0.95); s.position.set(o.p[0] - cx, floorY(o.l, o.p[0], o.p[1]), o.p[1] - cz); s.userData.l = o.l; gWay.add(s); return s; });
    const list = order.map((o, k) => '<div data-f="' + o.l + '"><b>' + (k + 1) + '</b> ' + esc(short(o.n)) + ' <span class="g">' + under(o.n) + '</span>' + (idle(o.n) ? ' <b class="o" style="min-width:0;color:#fbbf24">AC on now</b>' : '') + '</div>').join('');
    const walk = '<button type="button" class="p" data-a="walk">Walk it</button>';
    open('<div class="h">Night round · ' + order.length + ' room' + (order.length === 1 ? '' : 's') + ' · ' + said(r.m) + ', ' + minutes(r) + ' on foot</div><div class="r" style="margin:4px 26px 0 0">' + N.walks.map((x, k) => '<button type="button" data-w="' + k + '" class="' + (k === i ? 'on' : '') + '">' + x.at + '</button>').join('') + (card.dataset.dock ? walk : '') + '</div>' +
      pills(r) + '<div class="l">' + list + '</div>' + (off.length ? '<div class="g w">Also: ' + off.map(n => esc(short(n))).join(', ') + '</div>' : '') +
      (card.dataset.dock ? '' : '<div class="r">' + walk + '<button type="button" data-a="again">Show again</button></div>'), null);
    card.classList.add('rd'); card.querySelectorAll('[data-w]').forEach(b => b.onclick = () => round(+b.dataset.w)); wire();
    r.end = () => { if (route === r) seeFloor(order[0].l); };
    start(r, r.secs);
  }, 40);
  return w.rooms;
}

// ---------------------------------------------------------------- walked by the figure
function walkIt() {
  const r = route, st = T.walk(); if (!r || !st) return;
  settle(); wayMat.depthTest = true; wayMat.needsUpdate = true; const g = r.legs[0], a = g.P[0], b = along(g, 1.5).p, yaw = Math.atan2(b[0] - a[0], -(b[2] - a[2]));
  if (!st.on) st.toggle();
  let n = 0; const t = setInterval(() => { if (++n > 150 || route !== r) { clearInterval(t); return; } if (!st.on || st.busy || st.l == null) return; clearInterval(t);
    W.go(g.l, [a[0], a[2]], yaw, 'follow the blue line', () => { walkOn = {r, next: 0}; HTML.classList.add('askgo'); going.classList.add('on'); showLegs(); walkSay(); }); }, 120);
}
function walkSay() {
  const w = walkOn, st = T.walk(); if (!w) return;
  if (!st.on) { walkOn = null; going.classList.remove('on'); HTML.classList.remove('askgo'); if (route && wayMat) { wayMat.depthTest = false; wayMat.needsUpdate = true; } showLegs(); return; }
  showLegs();
  const r = w.r, stops = r.stops, to = stops ? stops[w.next] : null, last = to ? to.leg : r.legs.length - 1; let bi = -1, bs = 0, bd = 1e9;
  for (let i = 0; i <= last; i++) { const g = r.legs[i]; if (g.k === 'stair' ? !st.climb || (st.l !== g.lo && st.l !== g.hi) : g.l !== st.l) continue; g.P.forEach((p, k) => { const d = Math.hypot(p[0] - st.p[0], p[2] - st.p[1]); if (d < bd - 1e-6) { bd = d; bi = i; bs = g.cum[k]; } }); }
  let m = 0; if (bi >= 0) { m = bd + r.legs[bi].m - bs; for (let i = bi + 1; i <= last; i++) m += r.legs[i].m; }
  const name = to ? to.n : r.to;
  if (bi === last && m < 2.6) {
    if (to && ++w.next < stops.length) { W.popup(short(name), 'Looked at · ' + w.next + ' of ' + stops.length, true); return; }
    W.popup(to ? 'Round done' : short(name), to ? stops.length + ' rooms' : 'You are there', true); walkOn = null; going.classList.remove('on'); HTML.classList.remove('askgo'); return;
  }
  going.innerHTML = 'Follow the blue line' + (to ? ' · ' + (w.next + 1) + '. ' : ' to ') + esc(short(name)) + (bi >= 0 ? ' · ' + Math.max(1, Math.round(m)) + ' m' : '');
}

// ---------------------------------------------------------------- the camera's word
// an AC seen on in an empty room, looked at every two seconds: off by the camera, or people came back
const was = {}, done = [];
function watch() {
  for (const r of D.rooms) { const n = r.name, o = idle(n), b = was[n];
    if (o) { was[n] = {rs: o.rs, min: mins(o)}; continue; }
    if (!b) continue;
    if (r.ac === 'off') { delete was[n]; const at = new Date().toLocaleTimeString('en-GB', {hour: '2-digit', minute: '2-digit'}); done.push({n, at});
      const here_ = cur && (cur.n === n || (cur.list && cur.list[cur.i].n === n)), text = 'The camera sees its AC off now' + (b.rs ? ': ' + rs(b.rs) + ' an hour saved' : '') + '.';
      if (here_) { cur = {n}; glow(n, GREEN); open('<div class="h">' + at + '</div><div class="t">&#10003; ' + esc(short(n)) + '</div><div><b class="n">Switched off.</b> ' + text + '</div>' + (b.min ? '<div>It had run ' + spell(b.min) + ' with nobody in.</div>' : ''), atRoom(n), true); }
      else note('<b>&#10003; ' + esc(short(n)) + '</b> ' + text, true, 9000); }
    else if (r.people > 0) delete was[n];
    // not read just now says nothing: it is waited for
  }
}
let sig = '';
setInterval(() => {
  watch(); showLegs(); if (walkOn) walkSay();
  // a card left open keeps saying what is so now
  if (cur && !cur.way && cur.night == null && !card.classList.contains('ok') && !T.photoOn()) { const it = cur.list ? cur.list[cur.i] : {n: cur.n}, s = it.n + facts(it.n).join('|'); if (s !== sig) { const first = !sig.startsWith(it.n); sig = s; if (!first) draw(true); } }
}, 2000);
setInterval(() => { if (walkOn) walkSay(); }, 400);

// ---------------------------------------------------------------- drawn only while something moves
let raf = 0, last = 0;
function wake() { if (!raf) { last = performance.now(); raf = requestAnimationFrame(tick); } }
function tick(now) {
  raf = 0; const dt = Math.min(0.2, Math.max(0, (now - last) / 1000)); last = now;
  if (document.hidden) { raf = requestAnimationFrame(tick); return; }
  const st = T.walk(), walking = !!(st && st.on);
  if (fly && !walking) flyStep(now); else if (walking) fly = null;
  if (play) { if (walking) settle(); else playStep(dt); }
  const beat = now < glowT, flow = route && (play || now < arrowsT || walkOn);
  if (gGlow.userData.side) { gGlow.userData.side.opacity = beat ? 0.62 + 0.3 * Math.sin(now / 260) : 0.72; if (beat) T.invalidate(120); }
  if (flow) { ARROWS.offset.x = -(now / 900) % 1; if (!walking) T.invalidate(120); }
  if (fly || play || beat || flow) raf = requestAnimationFrame(tick);
}
// a hand on the 3D takes the camera: the line goes on by itself
const mine = () => { if (fly && fly.then) { const f = fly.then; fly = null; f(); } else fly = null; if (play) play.follow = false; };
cv.addEventListener('pointerdown', mine); cv.addEventListener('wheel', mine, {passive: true});

window.askBuilding = {ask, legs: () => route ? route.legs.slice() : [], way: wayTo, round, close, state: () => ({cur, view: T.view(), glow: glowName, playing: !!play, walking: !!walkOn, done: done.slice(), card: card.classList.contains('on') ? card.innerText : '', note: toast.classList.contains('on') ? toast.innerText : '',
  route: route && {m: Math.round(route.m), to: route.to, legs: route.legs.map(g => [g.k, g.k === 'stair' ? g.name : g.l, +g.m.toFixed(1)]), stops: route.stops && route.stops.map(s => s.n)}}),
  // every place's way from the Reception: metres, or null where none is drawn (walk_tools/ask_try.py)
  ways: () => { const p = centre(grid(0), inside(FROM).tries.find(c => c >= 0)); return Object.fromEntries(D.rooms.map(r => { const g = legsTo(0, p, r.name); return [r.name, g && [Math.round(g.legs.reduce((s, x) => s + lengthOf(x.pts), 0)), g.legs.filter(x => x.k === 'stair').map(x => x.name)]]; })); }};
running();
// asked for by a link (the chat's "Show it in the 3D")
if (A.open) setTimeout(() => ask(A.open), 1200);
}
})();
