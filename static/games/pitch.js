// pitch.js -- "Signal ya Shor?" in the Board Room: founders pitch, one after another; which of them is real?
//
// An idea says nothing by itself: the same idea is a company in one run and noise in the next. What tells is the
// evidence, a line at a time. Who calls it early owns more of it; who waits for all four lines owns little.
// * Signal: somebody paid, came back, or it was measured. Shor: big words, prizes, followers, a cousin.
// * Of four lines three are what the founder is and one is not, and that one may well come first (LEVELS.first).
// * Right calls in a row are worth more (streak). From level 2 a real one also needs the right hands: build, sell or run.
const LEVELS = {
  1: {goal: 250, time: 70, clue: 1.45, first: .15, sly: 0, team: false},
  2: {goal: 500, time: 80, clue: 1.2, first: .3, sly: .3, team: true},
  3: {goal: 850, time: 80, clue: .95, first: .42, sly: .75, team: true}};
const OWN = [40, 30, 20, 10], RED = 0xe2604c;
const IDEAS = [['\u2615', 'Chai Radar', 'Finds the nearest fresh kettle.'], ['\ud83c\udf5b', 'Biryani Court', 'Settles who had the last boti.'], ['\ud83d\udc8d', 'Rishta Filter', 'Blocks aunties by keyword.'],
  ['\ud83d\udd26', 'Load-Shed Clock', 'When the light goes, to the minute.'], ['\ud83e\ude74', 'Chappal GPS', 'Finds your chappal after a dawat.'], ['\ud83d\udce7', 'Meeting Saver', 'Turns a meeting into one email.'],
  ['\ud83d\udefa', 'Rickshaw Wi-Fi', 'Fast internet, slow traffic.'], ['\ud83e\udd63', 'Nani\u2019s Recipes', 'Every \u201candaza\u201d, in grams.'], ['\u2744\ufe0f', 'Bijli Buddy', 'AC off when the room is empty.'],
  ['\ud83e\udd6d', 'Mango Club', 'A box of mangoes every Friday.'], ['\ud83d\ude47', 'Excuse Engine', 'A fresh reason for being late.'], ['\ud83c\udd7f\ufe0f', 'Parking Prophet', 'Knows which car leaves next.'],
  ['\ud83c\udfcf', 'Gully Umpire', 'Ends the fight over the last ball.'], ['\ud83d\ude34', 'Desk Nap', 'A chair that looks awake for you.'], ['\ud83e\udd5f', 'Samosa Index', 'The price of one samosa, live.'],
  ['\ud83e\uddf5', 'Tailor Twin', 'Eid clothes that fit, on time.'], ['\ud83d\udca7', 'Water Ping', 'The tank writes before it is dry.'], ['\ud83e\ude91', 'Shaadi Seats', 'Keeps two phuppos apart.'],
  ['\ud83c\udf1e', 'Solar Thela', 'Cold drinks, no generator.'], ['\ud83d\udcb8', 'Bargain Bot', 'Haggles so that you need not.'], ['\ud83e\udeb4', 'Plant Sitter', 'Waters it. Talks to it.'],
  ['\ud83c\udfcb\ufe0f', 'Kal Se Pakka', 'The gym that opens tomorrow.'], ['\ud83d\udc55', 'Pocket Dhobi', 'Shirts back by evening.'], ['\ud83d\udea6', 'Signal Shayar', 'A sher for every red light.'],
  ['\ud83d\ude9b', 'Truck Art Studio', 'Your laptop, painted like a truck.'], ['\ud83c\udfba', 'Silent Shaadi', 'The band plays in headphones.'], ['\ud83d\udcda', 'Homework Hub', 'A teacher on call at 9 pm.']];
const REAL = ['212 people paid. In advance.', '9 of 10 customers came back.', 'Three shops ask for it every day.', 'Sold out twice this month.', 'Costs 40. Sells for 100.', 'Customers send us their friends.', 'We tested it for 60 days.',
  'We asked 100 people. 71 paid.', 'A big client renewed yesterday.', 'We threw two versions away.', 'No ads. It grows every week.', 'Half of them open it daily.', 'Every order makes money.', 'Our first customer is still here.'];
const REAL_SLY = ['The app is ugly. 90% use it daily.', 'The roof leaks. Customers still come.', 'No logo yet. 300 orders.', 'The site crashed. From buyers.', 'We raised the price. Nobody left.', 'Bad name. Good numbers.', 'They complain. And order again.'];
const NOISE = ['It is AI. And blockchain. And vibes.', '40,000 followers. No buyers.', 'My cousin is the CTO.', 'We have no competitors. None.', 'First we need a bigger office.', 'The logo took eight months.', 'Everybody is our customer.',
  'Money? We will see later.', 'My mother loves it.', 'If 1% of the world buys it\u2026', 'We are in stealth. Even from users.', 'The deck has 94 slides.', 'Our beanbags are imported.', 'It is an app for everything.'];
const NOISE_SLY = ['Sales up 300%. From one to four.', 'A million installs. We paid for each.', 'Profitable. No product yet.', 'We won an award. We paid for it.', '5,000 on the list. Mostly bots.', 'Growing fast. So is the loss.', 'A famous man liked our post.'];
const NEED = [['10,000 waiting. The app keeps crashing.', 'It works if you hold the wire.', 'It works. On one phone.', 'Eleven clicks to buy one thing.'],
  ['A great thing. Twelve people know.', 'Loved in one street, unknown in the next.', 'Nobody can say what it does.', 'The best kept secret in Karachi.'],
  ['Orders pour in. Boxes go out wrong.', 'Stock finished on Monday.', 'One person answers 400 messages.', 'Good sales. The books are a mess.']];
const HANDS = [['Build', 'product'], ['Sell', 'customers'], ['Run', 'operations']];
const GREW = ['Year 5: forty cities.', 'Year 5: a queue round the block.', 'Year 5: sold. Still calls daily.', 'Year 5: your phuppo uses it.', 'Year 5: they copy it abroad.'];
const DIED = ['Year 1: it is a podcast now.', 'Year 1: they sell candles now.', 'Year 1: the logo is still lovely.', 'Year 1: the beanbags are for sale.', 'Year 1: still in stealth.'];
const WAVE = '<svg viewBox="0 0 48 20"><path d="M2 10c4-11 8-11 11 0s7 11 11 0 7-11 11 0 7 11 11 0"/></svg>', FUZZ = '<svg viewBox="0 0 48 20"><path d="M2 11l3-6 2 10 3-13 3 15 2-9 3 5 3-10 3 14 3-12 2 8 3-9 3 13 3-10 2 6 3-8 3 7 2-4"/></svg>';
const CSS = `<style>
.sg .h{position:absolute;left:0;right:0;top:max(12px,env(safe-area-inset-top));text-align:center;pointer-events:none;text-shadow:0 1px 3px rgba(0,0,0,.5),0 2px 20px rgba(0,0,0,.45)}
.sg .h b{display:block;font-size:58px;font-weight:200;line-height:1;letter-spacing:-.04em;font-variant-numeric:tabular-nums}.sg .h b.up{animation:sgu .45s cubic-bezier(.2,1.7,.4,1)}.sg .h b.dn{animation:sgd .4s}
@keyframes sgu{0%{transform:scale(.8)}50%{transform:scale(1.14)}100%{transform:none}}@keyframes sgd{20%{transform:translateX(-8px)}50%{transform:translateX(7px)}80%{transform:translateX(-4px)}}
.sg .h small{font-size:14px;font-weight:550;color:#f3d5ba}.sg .h i{display:block;width:180px;height:5px;border-radius:9px;background:rgba(255,255,255,.22);margin:7px auto 0;overflow:hidden}.sg .h i u{display:block;height:100%;width:100%;background:#f3d5ba;border-radius:9px;transform-origin:0 0;transform:scaleX(0);transition:transform .4s}
.sg .t{position:absolute;left:max(16px,env(safe-area-inset-left));top:max(14px,env(safe-area-inset-top));font-size:30px;font-weight:300;font-variant-numeric:tabular-nums;text-shadow:0 1px 4px rgba(0,0,0,.6);pointer-events:none}.sg .t.hot{color:#ff9f86;font-weight:500}
.sg .c{position:absolute;left:50%;bottom:calc(max(18px,env(safe-area-inset-bottom)) + 92px);width:min(430px,calc(100% - 28px));margin-left:calc(min(430px,100% - 28px) / -2);box-sizing:border-box;border-radius:24px;padding:15px 18px 13px;background:rgba(14,19,28,.88);color:#eef2f7;box-shadow:0 18px 50px rgba(0,0,0,.35);opacity:0;transform:translateY(26px) scale(.97);will-change:transform}
.sg .c.on{opacity:1;transform:none;transition:opacity .16s,transform .3s cubic-bezier(.2,1.3,.4,1)}.sg .c.drag{transition:none}.sg .c.ask{padding:20px 20px 22px}.sg .c.ask ol,.sg .c.ask .o{display:none}.sg .c.ask p{margin:0 0 7px;color:#8fe0b1;font-weight:550}.sg .c.ask h3{font-size:28px}.sg .c.ask{display:flex;flex-direction:column}.sg .c.ask p{order:-1}
.sg .c h3{margin:0;font-size:25px;line-height:1.1;font-weight:400}.sg .c p{margin:3px 0 9px;font-size:15px;color:#b4c1d0}
.sg .c ol{list-style:none;margin:0;padding:0;min-height:128px}.sg .c li{display:flex;align-items:center;gap:10px;height:32px;font-size:16.5px;font-weight:500;white-space:nowrap;opacity:0;transform:translateX(-14px)}.sg .c li.on{opacity:1;transform:none;transition:opacity .14s,transform .25s cubic-bezier(.2,1.4,.4,1)}
.sg .c li em{flex:none;width:9px;height:9px;border-radius:50%;background:#7f8fa3}.sg .c li.s em{background:#7fd6a5}.sg .c li.n em{background:#e2604c}.sg .c li.s{color:#c9f2da}.sg .c li.n{color:#f2b9ad}
.sg .o{position:absolute;right:18px;top:17px;font-size:13px;color:#b4c1d0;text-align:right}.sg .o b{display:block;font-size:25px;font-weight:300;color:#f3d5ba;line-height:1;font-variant-numeric:tabular-nums}
.sg .b{position:absolute;left:50%;bottom:max(18px,env(safe-area-inset-bottom));width:min(430px,calc(100% - 28px));transform:translateX(-50%);display:flex;gap:10px;opacity:0;pointer-events:none;transition:opacity .16s}.sg .b.on{opacity:1;pointer-events:auto}
.sg .b button{flex:1;height:78px;border-radius:22px;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:4px;font-size:20px;font-weight:600;line-height:1.1;box-shadow:0 10px 30px rgba(0,0,0,.3);transition:transform .12s}.sg .b button:active,.sg .b button.hit{transform:scale(.94)}
.sg .b svg{width:52px;height:20px;fill:none;stroke:currentColor;stroke-width:2.4;stroke-linecap:round;stroke-linejoin:round}.sg .b small{font-size:13px;font-weight:450;opacity:.8}
.sg .b .x{background:rgba(14,19,28,.88);color:#fff}.sg .b .y{background:#f3d5ba;color:#241607}.sg .b.tm button{background:#f3d5ba;color:#241607}
.sg .z{position:absolute;inset:0;display:flex;flex-direction:column;justify-content:center;align-items:center;text-align:center;border-radius:24px;background:rgba(14,19,28,.94);opacity:0;pointer-events:none;padding:0 16px}.sg .z.on{opacity:1;transition:opacity .12s}
.sg .z b{font-size:40px;font-weight:400;line-height:1.05}.sg .z b.g{color:#8fe0b1}.sg .z b.r{color:#ff9f86}.sg .z span{font-size:17px;margin-top:7px;color:#d5deea}.sg .z i{font-style:normal;font-size:29px;font-weight:300;margin-top:8px;font-variant-numeric:tabular-nums}
@media (max-width:759px) and (min-height:561px){.sg .h{left:calc(max(16px,env(safe-area-inset-left)) + 50px);right:auto;text-align:left}.sg .h b{font-size:40px}.sg .h i{margin-left:0;width:150px}}
@media (min-width:760px),(max-height:560px){.sg .c,.sg .b{left:max(28px,env(safe-area-inset-left));right:auto;margin-left:0;width:390px}.sg .b{transform:none}.sg .h{left:max(28px,env(safe-area-inset-left));right:auto;text-align:left}.sg .h i{margin-left:0}.sg .t{left:50%;transform:translateX(-50%);font-size:38px}}
@media (max-height:560px){.sg .h b{font-size:36px}.sg .h i{margin-top:3px;height:4px}.sg .c{bottom:calc(max(10px,env(safe-area-inset-bottom)) + 70px);padding:11px 16px 8px}.sg .c h3{font-size:21px}.sg .c p{margin:1px 0 4px;font-size:14px}.sg .c ol{min-height:108px}.sg .c li{height:27px;font-size:15.5px}.sg .b{bottom:max(10px,env(safe-area-inset-bottom))}.sg .b button{height:60px}}
</style>`;

const OUT = /Mosque|Ablution|Washroom|Cafe Shoe|Hand Washing|Gym/i;
export default S => ({async start(level, o) {
const {THREE, clamp, mix, cam, wx, wz} = S, W = S.W, L_ = LEVELS[level], G = S.g, V = (x, y, z) => new THREE.Vector3(x, y, z), TAU = Math.PI * 2; let robot = S.robot;
S.sounds({
  // a founder talks: a few syllables of nobody's language, the same for the real and the not
  talk: (c, o_, t, x) => { for (let i = 0; i < 5; i++) { const f = (x.f || 170) * (1 + ((i * 37 + (x.n || 0) * 53) % 40) / 100); S.tone(c, o_, t + i * .085, f, .08, .13, {type: 'sawtooth', to: f * (i % 2 ? .88 : 1.12), bp: 700 + ((i * 211 + (x.n || 0) * 97) % 900), q: 2.2, a: .012}); } },
  yes: (c, o_, t, x) => { const k = Math.pow(1.122, Math.min(8, x.n || 0)); [523, 784, 1047].forEach((f, i) => S.tone(c, o_, t + i * .06, f * k, .4, .15, {type: 'triangle'})); },
  cash: (c, o_, t) => { S.hiss(c, o_, t, .06, .25, 4200); S.tone(c, o_, t + .05, 1568, .5, .13); S.tone(c, o_, t + .12, 2093, .6, .11); },
  no: (c, o_, t) => { S.tone(c, o_, t, 210, .32, .24, {to: 120, type: 'sawtooth', lp: 900}); S.tone(c, o_, t + .1, 160, .4, .22, {to: 82, type: 'sawtooth', lp: 700}); },
  fuzz: (c, o_, t) => { S.hiss(c, o_, t, .3, .2, 2600, {q: .5, hold: .12}); },
  meh: (c, o_, t) => { S.tone(c, o_, t, 330, .16, .16, {to: 262, type: 'triangle'}); },
  tock: (c, o_, t) => { S.tone(c, o_, t, 880, .05, .1, {type: 'triangle', to: 700}); },
});
S.ui.className = 'pg-ui sg sc'; S.ui.innerHTML = CSS;
const F = await S.floors([0], OUT, {0: [-1, -4.6, 35.5, 47]}), m = F.m[0]; F.show(0); S.whole(6.3, .1);
// the room by day, whatever the hour outside and whatever was played before
S.light({hemi: [0xe6ecff, 0xb7a390, .6], key: [0xffecd6, 2.1], ex: 1.04, bg: new THREE.Color(0xcfdadf), fog: new THREE.Fog(0xd9dcd8, 26, 70)}); S.sun(S.wx(6.3), 0, S.wz(.1), 9, 14, 7, 9);

// ---------------------------------------------------------------- the place: s metres from the table's near end towards the screen, q to the right
const A = [8.6, .1], Z = [4.1, .1], fx = wx(Z[0]) - wx(A[0]), fz = wz(Z[1]) - wz(A[1]), fl = Math.hypot(fx, fz), ux = fx / fl, uz = fz / fl, at = (s, q, y) => V(wx(A[0]) + ux * s - uz * q, y || 0, wz(A[1]) + uz * s + ux * q), back = Math.atan2(-ux, -uz), RB = S.RoundedBoxGeometry;
const POST = 4.72, SIDE = 1.95;                         // where a founder stands, and how far to the side they come in and go

// the screen behind: the slide, and the wave under it
const cw = S.phone ? 320 : 512, ch = cw * .5625, cv = document.createElement('canvas'); cv.width = cw; cv.height = ch; const g2 = cv.getContext('2d'), scT = S.keep(new THREE.CanvasTexture(cv)); scT.colorSpace = THREE.SRGBColorSpace;
const scr = new THREE.Group(), pane = new THREE.Mesh(new THREE.PlaneGeometry(2.05, 2.05 * .5625), S.keep(new THREE.MeshBasicMaterial({map: scT, toneMapped: false}))), rim = new THREE.Mesh(S.build([[new RB(2.12, 2.05 * .5625 + .07, .05, 3, .02), 0x15181f, {p: [0, 0, -.03]}]]), S.clay()); scr.add(rim, pane); scr.position.copy(at(5.02, 0, 1.98)); scr.rotation.y = back; G.add(scr);
let clear = .5, clearTo = .5, scN = 0;
function slide(t) { const e = who && who.idea, w = cw, h = ch, x = g2; x.fillStyle = '#0d1424'; x.fillRect(0, 0, w, h);
  const y0 = h * .78, k = clear; x.lineWidth = w / 130; x.lineJoin = 'round'; x.strokeStyle = k > .7 ? '#8fe0b1' : k < .3 ? '#ff8a70' : '#7ea8e8'; x.beginPath(); let r = 1 + (scN * 7919) % 9973; for (let i = 0; i <= 90; i++) { r = (r * 16807) % 2147483647; const a = i / 90, env = Math.sin(a * Math.PI), y = Math.sin(a * TAU * 3.2 - t * 5) * k + (r / 1073741823.5 - 1) * (1 - k); x[i ? 'lineTo' : 'moveTo'](a * w, y0 + y * env * h * .15); } x.stroke();
  x.textAlign = 'center'; x.textBaseline = 'middle'; if (e) { x.font = Math.round(h * .3) + 'px "Segoe UI Emoji","Apple Color Emoji","Noto Color Emoji",sans-serif'; x.fillText(e[0], w / 2, h * .23); x.fillStyle = '#fff'; x.font = '400 ' + Math.round(h * .125) + 'px "Source Serif 4",Georgia,serif'; x.fillText(e[1], w / 2, h * .5); }
  else { x.fillStyle = '#f3d5ba'; x.font = '400 ' + Math.round(h * .16) + 'px "Source Serif 4",Georgia,serif'; x.fillText('Signal ya Shor?', w / 2, h * .36); } scT.needsUpdate = true; }

// what was built stands on the table: a small tower each
const TOP = .76, towers = [], toneOf = [0xf3d5ba, 0x7ea8e8, 0xf0a36b, 0x8fc7a4, 0xd9c7f0], clay = S.clay();
const towerG = toneOf.map(c => S.build([[new RB(.11, 1, .11, 2, .012), c, {p: [0, .5, 0]}], [new RB(.14, .05, .14, 2, .01), 0xffffff, {p: [0, .025, 0]}], ...[.24, .42, .6, .78].map(y => [new THREE.BoxGeometry(.114, .05, .114), 0x26324a, {p: [0, y, 0]}])]));
function tower(v, idea, falls) { const n = towers.length, row = n % 4, col = Math.floor(n / 4), t = {g: new THREE.Mesh(towerG[n % 5], clay), h: clamp(.09 + v * .0021, .1, .52), k: 0}; if (n > 23) return; const p = at(3.0 - col * .33, [-.44, .44, -.27, .27][row], TOP); t.g.position.copy(p); t.g.scale.set(1, .001, 1); G.add(t.g); if (!falls) towers.push(t);
  const top = S.tex(64, 64, x => { x.font = '46px "Segoe UI Emoji","Apple Color Emoji","Noto Color Emoji",sans-serif'; x.textAlign = 'center'; x.textBaseline = 'middle'; x.fillText(idea[0], 32, 35); }), s = new THREE.Sprite(new THREE.SpriteMaterial({map: top, transparent: true, depthWrite: false, toneMapped: false})); s.scale.setScalar(.15); s.position.set(p.x, TOP, p.z); G.add(s);
  const up = k => { t.g.scale.y = Math.max(.001, t.h * k); s.position.y = TOP + t.h * k + .09; };
  S.tween(.45, up, () => { if (!falls) return; S.after(.12, () => S.tween(.4, k => { up(1 - k); t.g.rotation.z = k * .5; }, () => { S.drop(t.g); s.visible = false; S.fx.burst(12, {x: p.x, y: TOP + .1, z: p.z, sp: .7, v: .4, d: .9, s: .12, s1: .3, k: 0, c: [0x8a8f99, 0x6d727c], a: .6}); }, k => k * k)); }, S.back); }

// ---------------------------------------------------------------- people: the founders in turn, and three who build
const cast = [...Array(15).keys()]; for (let i = 14; i > 0; i--) { const j = Math.floor(S.rnd() * (i + 1)); [cast[i], cast[j]] = [cast[j], cast[i]]; }
const crew = [[4.2, -1.32], [4.2, 1.32], [3.7, 1.85]].map(([s, q], i) => { const f = S.figure(cast.pop()); f.home = at(s, q); f.g.position.copy(f.home); f.yaw = Math.atan2(at(POST, 0).x - f.home.x, at(POST, 0).z - f.home.z); f.g.rotation.y = f.yaw; f.pose(['fold', 'mug', 'idle'][i]); f.hop = 0; G.add(f.g); return f; });
const pool = cast.slice(0, S.phone ? 5 : 8).map(k => { const f = S.figure(k); f.g.visible = false; f.q = -SIDE; f.ph = 0; f.v = 0; G.add(f.g); f.busy = false; f.voice = 120 + (k * 41) % 120; return f; });
const shade = S.shades(pool.length + 3, .45);

// ---------------------------------------------------------------- on the screen
const hud = S.el('<b>$0M</b><small>of $' + L_.goal + 'M</small><i><u></u></i>', 'h'), clock = S.el('', 't'), card = S.el('<h3 class="sf"></h3><p></p><ol>' + '<li><em></em><span></span></li>'.repeat(4) + '</ol><div class="o">You own<b></b></div><div class="z"><b class="sf"></b><span></span><i></i></div>', 'c'),
  bar = S.el('<button type="button" class="x" data-d="0">' + FUZZ + 'Shor</button><button type="button" class="y" data-d="1">' + WAVE + 'Signal</button>', 'b'), team = S.el(HANDS.map((h, i) => '<button type="button" data-r="' + i + '">' + h[0] + '<small>' + h[1] + '</small></button>').join(''), 'b tm');
const nameE = card.querySelector('h3'), lineE = card.querySelector('p'), rows = [...card.querySelectorAll('li')], ownE = card.querySelector('.o'), ownB = ownE.querySelector('b'), zE = card.querySelector('.z'), [z1, z2, z3] = zE.children, moneyE = hud.firstChild, goalE = hud.querySelector('small'), barE = hud.querySelector('u');
const shown = {}, set = (k, e, v) => { if (shown[k] !== v) { shown[k] = v; e.textContent = v; } }, again = (e, c) => { e.classList.remove('up', 'dn'); void e.offsetWidth; e.classList.add(c); };

// ---------------------------------------------------------------- the pitches
let phase = 'wait', phT = 0, left = L_.time, money = 0, shownM = 0, streak = 0, bestRun = 0, right = 0, calls = 0, n = 0, who = null, last = null, top = null, cheer = 0, seen = 0, row_ = 0, was = null, beat = 0, over = false;
const shuffle = a => { a = a.slice(); for (let i = a.length - 1; i > 0; i--) { const j = Math.floor(S.rnd() * (i + 1)); [a[i], a[j]] = [a[j], a[i]]; } return a; };
const bag = list => { let b = []; return () => { if (!b.length) b = shuffle(list); return b.pop(); }; }, idea = bag(IDEAS), real = bag(REAL), realS = bag(REAL_SLY), noise = bag(NOISE), noiseS = bag(NOISE_SLY), grew = bag(GREW), died = bag(DIED);
function make() { let good = S.rnd() < .56; if (good === was) { if (++row_ > 2) { good = !good; row_ = 1; } } else row_ = 1; was = good;
  const odd = S.rnd() < L_.first ? 0 : 1 + Math.floor(S.rnd() * 3), clues = [0, 1, 2, 3].map(i => { const g = i === odd ? !good : good, sly = S.rnd() < L_.sly; return {g, t: g ? (sly ? realS() : real()) : sly ? noiseS() : noise()}; });
  return {idea: idea(), good, clues, base: Math.round(S.r(170, 430)), need: Math.floor(S.rnd() * 3)}; }
function next() { if (left <= 0) return finish(); const f = pool[n % pool.length]; n++; who = Object.assign(make(), {f}); f.busy = true; f.g.visible = true; f.q = -SIDE; f.to = 0; f.away = 0; f.pose('idle'); phase = 'in'; phT = 0; seen = 0; clearTo = .5;
  nameE.textContent = who.idea[1]; lineE.textContent = who.idea[2]; rows.forEach((r, i) => { r.className = ''; r.lastChild.textContent = who.clues[i].t; }); ownE.style.visibility = 'hidden'; zE.classList.remove('on'); card.style.transform = ''; card.classList.remove('drag'); card.classList.add('on'); }
const own = () => OWN[clamp(seen - 1, 0, 3)], mult = () => 1 + .15 * Math.min(8, streak), usd = v => '$' + Math.round(v).toLocaleString('en') + 'M';
function stamp(big, good, small, sum) { z1.textContent = big; z1.className = 'sf ' + (good ? 'g' : 'r'); z2.textContent = small; z3.textContent = sum || ''; zE.classList.add('on'); }
// yes: a signal; no: noise; null: nobody said anything in time
function call(yes) { if (phase !== 'pitch' || seen < 1) return; const w = who, f = w.f; calls++; bar.classList.remove('on'); rows.forEach((r, i) => { if (i < seen) r.classList.add(w.clues[i].g ? 's' : 'n'); }); clearTo = w.good ? 1 : 0; w.own = own(); card.classList.remove('drag'); card.style.transform = '';
  if (yes === w.good) { streak++; right++; bestRun = Math.max(bestRun, streak); if (yes) { if (L_.team) return ask(); return won(false); } S.play('fuzz'); S.play('tock'); S.buzz(12); f.sad = 1; stamp('Shor!', true, 'Good ears.', streak > 1 ? streak + ' right in a row' : ''); out(1.05); return; }
  streak = 0; if (yes) { const v = Math.min(money, Math.round(25 + w.base * .12)); money -= v; again(moneyE, 'dn'); S.play('no'); S.shake(.5); S.buzz([30, 40, 30]); tower(90, w.idea, true); f.sad = 1; stamp('It was shor.', false, died(), v ? '\u2212' + usd(v) : ''); return out(1.5); }
  S.play('meh'); S.buzz(20); f.away = 1; stamp(yes === null ? 'Too slow.' : 'It was real.', false, 'Somebody else built it: ' + usd(w.base) + '.', ''); out(1.5); }
function ask() { phase = 'team'; phT = 0; S.play('yes', {n: streak - 1}); nameE.textContent = NEED[who.need][Math.floor(S.rnd() * 4)]; lineE.textContent = 'Signal! What does it need?'; card.classList.add('ask'); team.classList.add('on'); }
function hands(i) { if (phase !== 'team') return; team.classList.remove('on'); card.classList.remove('ask'); nameE.textContent = who.idea[1]; lineE.textContent = who.idea[2]; const ok = i === who.need; if (i >= 0) { crew[i].hop = .8; } if (!ok) streak = Math.max(0, streak - 1); won(ok, !ok); }
function won(twice, half) { const w = who, v = Math.round(w.base * w.own / 100 * mult() * (twice ? 1.5 : half ? .5 : 1)); money += v; again(moneyE, 'up'); w.f.hop = 1; cheer = .9; S.play('cash'); if (!twice) S.play('yes', {n: streak - 1}); S.buzz([14, 30, 14]); tower(v, w.idea, false); if (!top || v > top.v) top = {v, name: w.idea[1]};
  const p = at(POST, 0, 1.5); S.fx.burst(S.phone ? 22 : 40, {x: p.x, y: p.y, z: p.z, sp: 2.2, v: 1.8, d: 1.3, s: .09, k: 3, c: [0xf3d5ba, 0x7ea8e8, 0xf0a36b, 0x8fc7a4, 0xffffff], gr: 3.4, dr: 1.2, vr: 9});
  stamp(half ? 'Half a chance.' : 'Signal!', !half, half ? 'It needed ' + ['building.', 'selling.', 'running.'][w.need] : grew(), '+' + usd(v)); out(1.25); }
function out(s) { phase = 'out'; phT = 0; last = who; who.stay = s; }
function finish() { if (over) return; over = true; phase = 'over'; phT = 0; card.classList.remove('on'); bar.classList.remove('on'); team.classList.remove('on'); const win = money >= L_.goal; S.say(win ? 'Portfolio: ' + usd(money) : 'Time!', '', 1.6); S.play(win ? 'dhol' : 'meh', {p: 'D.kDkD.kD.D'}); if (win) cheer = 3; }

// ---------------------------------------------------------------- the thumb, the mouse, the keys, the self-playing hand
{ let id = null, x0 = 0, dx = 0; const drop = () => { id = null; card.classList.remove('drag'); if (phase === 'pitch') card.style.transform = ''; };
  S.on(S.ui, 'pointerdown', e => { const b = e.target.closest('button'); if (b) { e.preventDefault(); b.classList.add('hit'); setTimeout(() => b.classList.remove('hit'), 140); if (b.dataset.d != null) call(b.dataset.d === '1'); else if (b.dataset.r != null) hands(+b.dataset.r); return; } if (phase === 'go' && phT > .7) { phT = 9; return; } if (phase !== 'pitch' || id !== null) return; id = e.pointerId; x0 = e.clientX; dx = 0; });
  S.on(S.ui, 'pointermove', e => { if (e.pointerId !== id) return; if (phase !== 'pitch') return drop(); dx = e.clientX - x0; card.classList.add('drag'); card.style.transform = 'translateX(' + dx + 'px) rotate(' + dx * .035 + 'deg)'; });
  const up = e => { if (e.pointerId !== id) return; const d = dx; drop(); if (Math.abs(d) > 70) call(d > 0); }; S.on(S.ui, 'pointerup', up); S.on(S.ui, 'pointercancel', drop); }
let think = 0; function bot(dt) { if (phase === 'pitch') { let go = null; if (robot === 'lose') { if (seen > 1) go = !who.good; } else if (robot === 'human') { const a = who.clues.slice(0, seen), g = a.filter(c => c.g).length, b = seen - g; if (Math.abs(g - b) > 1 || seen > 2) go = S.rnd() < .06 ? g < b : g > b; } else if (seen > 1) go = who.good; if (go !== null) { think += dt; if (think > (robot === 'human' ? .55 : .35)) { think = 0; call(go); } } else think = 0; }
  else if (phase === 'team') { think += dt; if (think > .75) { think = 0; hands(robot === 'lose' || (robot === 'human' && S.rnd() < .15) ? (who.need + 1) % 3 : who.need); } } }

let camK = null; const cp = V(0, 0, 0), cl = V(0, 0, 0);
return {
  begin() { phase = 'go'; phT = 0; S.play('go'); nameE.textContent = 'Which founder is real?'; lineE.textContent = 'An idea says nothing. Listen for proof.'; ownE.style.visibility = 'hidden'; ['Somebody paid, or came back: Signal', 'Big words, prizes, followers: Shor', 'Call it early: you own more', L_.team ? 'Then give it the hands it needs' : 'One line in four may fool you'].forEach((t, i) => { rows[i].lastChild.textContent = t; rows[i].className = ['s', 'n', '', ''][i]; S.after(.15 + i * .16, () => rows[i].classList.add('on')); }); card.classList.add('on'); },
  key(k, d) { if (!d) return; if (phase === 'go' && phT > .7) phT = 9; else if (phase === 'pitch') { if (k === 'ArrowLeft' || k === 'KeyA') call(false); if (k === 'ArrowRight' || k === 'KeyD') call(true); } else if (phase === 'team') { const i = {ArrowLeft: 0, ArrowDown: 1, ArrowUp: 1, ArrowRight: 2, Digit1: 0, Digit2: 1, Digit3: 2}[k]; if (i != null) hands(i); } },
  lift() {},
  tick(dt) { phT += dt; if (robot) bot(dt); if (cheer > 0) cheer -= dt;
    if (phase === 'go') { if (phT > (robot ? 1.6 : 5)) next(); }
    else if (phase !== 'over' && phase !== 'wait') { left -= dt; if (left < 9.5 && left > 0 && Math.ceil(left) !== beat) { beat = Math.ceil(left); S.play('tock', {v: .7}); } }
    if (phase === 'in' && phT > .42) { phase = 'pitch'; phT = 0; }
    if (phase === 'pitch') { const want = Math.min(4, 1 + Math.floor(Math.max(0, phT - .1) / L_.clue)); if (phT > .1 && want > seen) { rows[seen].classList.add('on'); seen++; who.f.pose('say'); S.play('talk', {n: n * 4 + seen, f: who.f.voice, v: .7}); ownB.textContent = own() + '%'; ownE.style.visibility = ''; if (seen === 1) bar.classList.add('on'); } if (seen === 4 && phT > L_.clue * 3 + 2.3) call(null); }
    if (phase === 'team' && phT > 3.4) hands(-1);
    if (phase === 'out') { if (phT > .35 && who && !who.gone) { who.gone = true; who.f.to = who.f.sad || who.f.away ? -SIDE : SIDE; } if (phT > who.stay) { card.classList.remove('on'); who = null; phase = 'gap'; phT = 0; } }
    if (phase === 'gap' && phT > .16) next();
    if (phase === 'over' && phT > (robot ? 1.2 : 1.9)) { const win = money >= L_.goal; S.end({win, stars: money >= L_.goal * 2.2 ? 3 : money >= L_.goal * 1.5 ? 2 : 1, title: win ? 'You heard it!' : 'Bohat shor!', kick: win ? 'You did not buy ideas. You built companies.' : 'It took $' + L_.goal + 'M this time.', n: Math.round(money), big: usd(money), u: 'portfolio', w: [[right + '/' + calls, 'right calls'], [bestRun, 'in a row'], ...(top ? [[usd(top.v), top.name]] : [])]}); }
    for (const f of pool) { if (!f.busy) continue; const d = f.to - f.q, sp = f.sad ? 1.5 : 3.4, mv = clamp(d, -sp * dt, sp * dt); f.q += mv; f.v = Math.abs(mv) / dt; f.ph += Math.abs(mv) / f.stride * TAU; f.dir = Math.sign(mv); if (f.hop > 0) f.hop -= dt; if (Math.abs(f.q) >= SIDE - .01 && f.to) { f.busy = false; f.g.visible = false; f.sad = 0; f.hop = 0; } }
    for (const f of crew) if (f.hop > 0) f.hop -= dt;
    clear += (clearTo - clear) * Math.min(1, dt * 7); shownM += (money - shownM) * Math.min(1, dt * 8); if (Math.abs(money - shownM) < .6) shownM = money; },
  draw(k, dt) { const T = S.t;
    pool.forEach((f, i) => { if (!f.busy) { shade.put(i, 0, -9, 0, .01); return; } const p = at(POST, f.q), y = f.hop > 0 ? Math.abs(Math.sin(f.hop * 9)) * .13 : 0, on = f.v > .15, face = on ? Math.atan2(-uz * f.dir, ux * f.dir) : back; f.g.position.set(p.x, y, p.z); f.yaw = f.yaw == null ? face : f.yaw + Math.atan2(Math.sin(face - f.yaw), Math.cos(face - f.yaw)) * Math.min(1, dt * 11); f.g.rotation.y = f.yaw; if (f.hop > 0 && f.arm !== 1) { f.arm = 1; f.reach && f.reach({L: {p: [.32, 1.9, .1]}, R: {p: [-.32, 1.9, .1]}}); } else if (!(f.hop > 0) && f.arm) { f.arm = 0; f.pose && f.pose('idle'); } if (f.look) f.look(0); f.walk(f.ph, clamp(f.v / 2.4, 0, 1), {lean: f.sad ? .12 : 0}); shade.put(i, p.x, .012, p.z, .72); });
    const tall = W.wrap.clientHeight > W.wrap.clientWidth * 1.1;                      // (upright there is no room beside the founder: the three would be an arm at the edge)
    crew.forEach((f, i) => { const up = cheer > 0 || f.hop > 0; if (up !== f.c) { f.c = up; if (up && f.reach) f.reach({L: {p: [.3, 1.85, .12]}, R: {p: [-.3, 1.85, .12]}}); else if (f.pose) f.pose(['fold', 'mug', 'idle'][i]); } f.g.position.y = up ? Math.abs(Math.sin(T * 8 + i)) * .1 : 0; f.g.visible = !tall; if (tall) return shade.put(pool.length + i, 0, -9, 0, .01); f.walk(0, 0); shade.put(pool.length + i, f.home.x, .012, f.home.z, .72); });
    if (++scN % (S.phone ? 4 : 2) === 0 || S.film) slide(T);
    const port = tall, b = port ? .1 : .45, h = port ? 1.98 : 1.9, fov = port ? 62 : 46; cp.copy(at(b, 0, h)); const lk = at(POST, port ? 0 : -.62, port ? .5 : 1.05);           // (on a wide screen the card stands at the left)
     cl.copy(lk); if (cam.fov !== fov) { cam.fov = fov; cam.updateProjectionMatrix(); } const sw = Math.sin(T * .4) * .04; cam.up.set(0, 1, 0); cam.position.set(cp.x - uz * sw, cp.y, cp.z + ux * sw); cam.lookAt(cl);
    set('m', moneyE, usd(shownM)); set('g', goalE, (money >= L_.goal ? 'Goal reached' : 'of $' + L_.goal + 'M') + (streak > 1 ? '  \u00d7' + mult().toFixed(2).replace(/0$/, '') : '')); const pr = clamp(money / L_.goal, 0, 1).toFixed(3); if (shown.p !== pr) { shown.p = pr; barE.style.transform = 'scaleX(' + pr + ')'; } const s_ = Math.max(0, Math.ceil(left)); set('t', clock, String(s_)); if (shown.hot !== (s_ < 10)) { shown.hot = s_ < 10; clock.classList.toggle('hot', s_ < 10); } },
  end() {},
  state: () => ({phase, money: Math.round(money), left: +left.toFixed(1), right, calls, streak, seen, n, towers: towers.length}),
  dbg: {at, crew, pool, call, hands, hand: v => { robot = v; }}};
}});
