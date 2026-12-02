// "11:47 PM. Thumb on BUY NOW…" A late-night sale cart meets a 4-question checklist.
// The hero (gold buddy in a nightcap, phone in hand) runs each check, one item gets yeeted out of
// the cart per check and the live cart counter drops. Check 4 ("still want it tomorrow?") sleeps
// on it: the room turns to morning. Payoff: what that keeps in a YEAR (plain saving, ×12).
// Roommate Rishi tapped BUY and is buried in boxes. Next night, 11:47 again: loops to the start.
// Plain-saving maths only (no returns): every number is computed below.
export default async function (kit) {
  const {THREE, scene, cam, flash, shake, fmt, cl, ease, eio, canvasTex} = kit;
  const world = await import('/reel3d/world.js');
  const {Buddy, Confetti, Gems, Shock, land, HookFX, sky, aim, whipCuts, hud, spring} = world;
  kit.post({bloom: .3, threshold: .9, radius: .4});

  const lerp = (a, b, p) => a + (b - a) * p;
  const std = (c, o = {}) => new THREE.MeshStandardMaterial({color: c, roughness: .6, metalness: .05, flatShading: true, ...o});
  const box = (w, h, d, m) => { const b = new THREE.Mesh(new THREE.BoxGeometry(w, h, d), m); b.castShadow = b.receiveShadow = true; return b; };
  const cyl = (rt, rb, h, m, s = 16) => { const c = new THREE.Mesh(new THREE.CylinderGeometry(rt, rb, h, s), m); c.castShadow = c.receiveShadow = true; return c; };

  // ------------------------------------------------------------ the money (computed, never typed)
  const ITEMS = [
    {key: 'watch', name: 'Smartwatch', price: 1499},
    {key: 'shoes', name: 'Sneakers', price: 1999},
    {key: 'outfit', name: 'Party outfit', price: 999},
    {key: 'gun', name: 'Massage gun', price: 1299},
    {key: 'lamp', name: 'Desk lamp', price: 699},
    {key: 'stand', name: 'Phone stand', price: 299},
  ];
  const CART = ITEMS.reduce((s, i) => s + i.price, 0);
  const CHECKS = [
    {q: 'In this month\'s budget?', hl: ['budget?'], item: 0, stamp: 'NOT IN BUDGET'},
    {q: 'Do I already own one?', hl: ['own'], item: 1, stamp: 'I OWN 3 PAIRS'},
    {q: 'Would I pay full price?', hl: ['full'], item: 2, stamp: 'ONLY FOR THE SALE'},
    {q: 'Still want it tomorrow?', hl: ['tomorrow?'], item: 3, stamp: 'MEH. NOPE.'},
  ];
  const KEPT = CHECKS.reduce((s, c) => s + ITEMS[c.item].price, 0);
  const LEFT = CART - KEPT, YEAR = KEPT * 12;
  const SURV = ITEMS.length - CHECKS.length;

  // ------------------------------------------------------------ timeline
  const C0 = 5.2, CL = 2.45;                      // checks start, length of checks 1-3
  const ck = i => C0 + i * CL;                    // start of check i
  const C4X = ck(3) + 2.8;                        // check 4 (sleeps on it) ends here
  const REV = C4X, YR = REV + .9, RISHI = REV + 3.0, END = RISHI + 2.4, duration = END + 2.85;
  const MORN = [ck(3) + .8, ck(3) + 1.4];         // night -> morning
  const yeetAt = i => (i < 3 ? ck(i) + 1.6 : ck(3) + 2.15);
  const stampAt = i => (i < 3 ? ck(i) + 1.0 : ck(3) + 1.65);
  const cuts = [1.6, 3.0, RISHI, END];

  // ------------------------------------------------------------ the room
  const wallMat = std(0x232a5c, {flatShading: false, roughness: .9});
  const wall = new THREE.Mesh(new THREE.PlaneGeometry(70, 30), wallMat); wall.position.set(0, 15, -6); wall.receiveShadow = true; scene.add(wall);
  const skirt = box(70, .4, .2, std(0x171c3f)); skirt.position.set(0, .2, -5.9); scene.add(skirt);
  const winTex = night => canvasTex(512, 640, (g, w, h) => {
    const gr = g.createLinearGradient(0, 0, 0, h);
    if (night) { gr.addColorStop(0, '#0b1240'); gr.addColorStop(1, '#2b3a8a'); } else { gr.addColorStop(0, '#7cc4ff'); gr.addColorStop(.6, '#ffd8a0'); gr.addColorStop(1, '#ff9f6e'); }
    g.fillStyle = gr; g.fillRect(0, 0, w, h);
    if (night) { g.fillStyle = '#fff'; for (let i = 0; i < 60; i++) { const x = (i * 197) % w, y = (i * 131) % (h * .7); g.globalAlpha = .4 + (i % 5) * .12; g.fillRect(x, y, 4, 4); }
      g.globalAlpha = 1; g.fillStyle = '#f6f1d8'; g.beginPath(); g.arc(360, 170, 70, 0, 7); g.fill(); g.fillStyle = '#0d1546'; g.beginPath(); g.arc(395, 150, 62, 0, 7); g.fill(); }
    else { g.fillStyle = '#fff2b0'; g.beginPath(); g.arc(256, 470, 110, 0, 7); g.fill(); g.fillStyle = 'rgba(255,255,255,.8)';
      for (const [x, y] of [[110, 140], [380, 230]]) { g.beginPath(); g.ellipse(x, y, 80, 26, 0, 0, 7); g.fill(); } }
  });
  const winNight = winTex(true), winDay = winTex(false);
  const winMat = new THREE.MeshBasicMaterial({map: winNight, fog: false});
  const win = new THREE.Group(); win.position.set(3.6, 6.6, -5.85); scene.add(win);
  win.add(new THREE.Mesh(new THREE.PlaneGeometry(3.4, 4.2), winMat));
  const frameMat = std(0xf3efe6);
  for (const [w, h, x, y] of [[3.8, .25, 0, 2.2], [3.8, .25, 0, -2.2], [.25, 4.6, -1.8, 0], [.25, 4.6, 1.8, 0], [3.4, .12, 0, 0], [.12, 4.2, 0, 0]]) {
    const b = box(w, h, .2, frameMat); b.position.set(x, y, .08); win.add(b); }
  // wall clock (digital)
  const clockTex = {};
  const clockFace = s => clockTex[s] || (clockTex[s] = canvasTex(512, 200, (g, w, h) => {
    g.fillStyle = '#0c0d12'; g.fillRect(0, 0, w, h); g.fillStyle = '#ff4d4d'; g.shadowColor = '#ff4d4d'; g.shadowBlur = 24;
    g.font = '900 120px Inter'; g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillText(s, w / 2, h / 2 + 6); }));
  const clockMat = new THREE.MeshBasicMaterial({map: clockFace('11:47'), fog: false});
  const clock = new THREE.Group(); clock.position.set(-3.3, 5.7, -5.8); scene.add(clock);
  clock.add(box(3.1, 1.4, .3, std(0x2a2d36)));
  const cf = new THREE.Mesh(new THREE.PlaneGeometry(2.8, 1.1), clockMat); cf.position.z = .16; clock.add(cf);
  // bed (far left)
  const bed = new THREE.Group(); bed.position.set(-6.2, 0, -2.6); scene.add(bed);
  { const fr = box(4.4, .8, 3.2, std(0x6b4a2e)); fr.position.y = .4; bed.add(fr);
    const mat = box(4.2, .5, 3.0, std(0xf2f2f2)); mat.position.y = 1.05; bed.add(mat);
    const blanket = box(3.0, .56, 3.1, std(0x1f9e63)); blanket.position.set(.7, 1.1, 0); bed.add(blanket);
    const pil = box(1.0, .4, 2.0, std(0xffffff)); pil.position.set(-1.6, 1.45, 0); bed.add(pil);
    const head = box(.3, 2.4, 3.2, std(0x5a3c24)); head.position.set(-2.2, 1.2, 0); bed.add(head); }
  const lampLight = new THREE.PointLight(0xffb45c, 14, 14, 1.6); lampLight.position.set(-5, 3.4, -1); scene.add(lampLight);

  // ------------------------------------------------------------ Rishi's giant BUY NOW button
  const btn = new THREE.Group(); scene.add(btn);
  const ped = cyl(.85, 1.0, 1.7, std(0x2b2f3a)); ped.position.y = .85; btn.add(ped);
  const ring = cyl(1.0, 1.0, .18, std(0xd9d9d9, {metalness: .5, roughness: .3}), 24); ring.position.y = 1.76; btn.add(ring);
  const capMat = std(0xff3b3b, {flatShading: false, roughness: .3, emissive: 0x550000});
  const cap = cyl(.78, .82, .4, capMat, 28); cap.position.y = 2.0; btn.add(cap);
  const buyTex = canvasTex(512, 170, (g, w, h) => {
    g.fillStyle = '#ff3b3b'; g.beginPath(); g.roundRect(6, 6, w - 12, h - 12, 30); g.fill(); g.fillStyle = '#fff'; g.font = '900 96px Inter'; g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillText('BUY NOW', w / 2, h / 2 + 4); });
  const lab = new THREE.Mesh(new THREE.PlaneGeometry(1.5, .5), new THREE.MeshBasicMaterial({transparent: true, map: buyTex}));
  lab.position.set(0, 1.05, .93); btn.add(lab);

  // ------------------------------------------------------------ the shopping cart
  const cart = new THREE.Group(); cart.position.set(1.55, 0, .2); scene.add(cart);
  const wire = std(0xd8dde6, {metalness: .6, roughness: .3});
  { const W = 3.0, D = 2.0, y0 = 1.0, y1 = 2.6;
    for (const x of [-W / 2, -W / 4, 0, W / 4, W / 2]) for (const z of [-D / 2, D / 2]) { const b = box(.07, y1 - y0, .07, wire); b.position.set(x, (y0 + y1) / 2, z); cart.add(b); }
    for (const y of [y0, (y0 + y1) / 2, y1]) { for (const z of [-D / 2, D / 2]) { const b = box(W, .08, .08, wire); b.position.set(0, y, z); cart.add(b); }
      for (const x of [-W / 2, W / 2]) { const b = box(.08, .08, D, wire); b.position.set(x, y, 0); cart.add(b); } }
    const bot = box(W, .06, D, std(0xaab2bf, {metalness: .5})); bot.position.y = y0; cart.add(bot);
    const handle = box(.12, .12, D + .3, std(0xff3b3b)); handle.position.set(W / 2 + .55, y1 + .35, 0); cart.add(handle);
    for (const z of [-D / 2, D / 2]) { const a = box(.07, .9, .07, wire); a.position.set(W / 2 + .3, y1, z); a.rotation.z = -.6; cart.add(a); }
    for (const x of [-W / 2 + .2, W / 2 - .2]) { const leg = box(.08, y0 - .3, .08, wire); leg.position.set(x, (y0 + .3) / 2, 0); cart.add(leg);
      for (const z of [-D / 2 + .2, D / 2 - .2]) { const wh = cyl(.22, .22, .16, std(0x1b1d22), 12); wh.rotation.x = Math.PI / 2; wh.position.set(x, .22, z); cart.add(wh); } } }

  // ------------------------------------------------------------ the six products
  const mk = {
    watch() { const g = new THREE.Group(); const strap = std(0x111318);
      g.add(box(.55, 1.5, .18, strap)); const face = box(.95, .95, .3, std(0x22252c, {metalness: .4})); face.position.z = .1; g.add(face);
      const scr = new THREE.Mesh(new THREE.PlaneGeometry(.78, .78), new THREE.MeshBasicMaterial({color: 0x34e3a0})); scr.position.z = .26; g.add(scr); return g; },
    shoes() { const g = new THREE.Group(); for (const z of [-.3, .3]) { const sole = box(1.5, .18, .5, std(0xffffff)); sole.position.set(0, 0, z); g.add(sole);
      const up = box(1.0, .5, .5, std(0xff4d6d)); up.position.set(-.18, .33, z); g.add(up); const toe = box(.5, .3, .5, std(0xff4d6d)); toe.position.set(.5, .23, z); g.add(toe);
      const sw = box(.6, .08, .52, std(0xffffff)); sw.position.set(-.1, .3, z); g.add(sw); } return g; },
    outfit() { const g = new THREE.Group(); const m = std(0x9b5cff, {metalness: .3, roughness: .35});
      g.add(box(1.1, 1.3, .3, m)); for (const s of [-1, 1]) { const sl = box(.55, .4, .28, m); sl.position.set(s * .7, .38, 0); sl.rotation.z = s * -.5; g.add(sl); }
      const tagb = box(.5, .3, .05, std(0xffc83d)); tagb.position.set(.3, -.3, .18); g.add(tagb); return g; },
    gun() { const g = new THREE.Group(); const m = std(0x3a3f4b);
      const hnd = box(.35, 1.1, .35, m); hnd.position.y = -.4; g.add(hnd); const bar = cyl(.3, .3, 1.3, std(0x5a6170), 12); bar.rotation.z = Math.PI / 2; bar.position.set(.2, .25, 0); g.add(bar);
      const head = new THREE.Mesh(new THREE.SphereGeometry(.3, 12, 8), std(0xff9f2e)); head.position.set(1.0, .25, 0); g.add(head); return g; },
    lamp() { const g = new THREE.Group(); const m = std(0x1f9e63);
      const base = cyl(.45, .5, .15, m); base.position.y = -.6; g.add(base); const arm = box(.1, 1.0, .1, m); arm.position.set(.1, -.1, 0); arm.rotation.z = -.25; g.add(arm);
      const hd = cyl(.15, .4, .45, m, 12); hd.position.set(.35, .45, 0); hd.rotation.z = -.9; g.add(hd); return g; },
    stand() { const g = new THREE.Group(); const m = std(0xf2b532);
      g.add(box(.9, .1, .6, m)); const back = box(.9, .9, .1, m); back.position.set(0, .35, -.15); back.rotation.x = -.35; g.add(back);
      const ph = box(.5, .85, .06, std(0x15181a)); ph.position.set(0, .45, -.05); ph.rotation.x = -.35; g.add(ph); return g; },
  };
  // resting spots in the cart (cart-local), peeking over the rim
  const SPOT = [[-1.0, 2.75, -.3, .25], [.1, 2.55, -.4, -.2], [1.0, 2.8, -.2, .3], [-.6, 2.4, .45, -.3], [.75, 2.6, .5, .4], [-.05, 2.45, .45, .1]];
  const items = ITEMS.map((it, i) => { const g = mk[it.key](); g.traverse(o => { if (o.isMesh) o.castShadow = true; }); scene.add(g); return {...it, g, spot: SPOT[i]}; });
  const cartLocal = (x, y, z) => new THREE.Vector3(cart.position.x + x, cart.position.y + y, cart.position.z + z);
  const TRIAL = new THREE.Vector3(.35, 4.75, 1.2);   // where an item floats while on trial

  // ------------------------------------------------------------ the cast
  const SC = 1.2, FEET = 1.45 * SC;
  const me = new Buddy({metal: 'gold', shades: true, scale: SC, seed: 1});
  { const capG = new THREE.Group(); const nc = std(0x1f9e63);   // nightcap costume
    const base = new THREE.Mesh(new THREE.CylinderGeometry(.32, .78, .9, 12), nc); base.position.set(0, .45, 0); capG.add(base);
    const flop = new THREE.Group(); flop.position.set(0, .88, 0); flop.rotation.z = 2.0; capG.add(flop);   // the floppy end hangs to the side
    const tip = new THREE.Mesh(new THREE.ConeGeometry(.32, 1.2, 10), nc); tip.position.y = .55; flop.add(tip);
    const pom = new THREE.Mesh(new THREE.IcosahedronGeometry(.22, 1), std(0xffffff)); pom.position.y = 1.18; flop.add(pom);
    const cuff = new THREE.Mesh(new THREE.TorusGeometry(.74, .14, 8, 20), std(0xffffff)); cuff.rotation.x = Math.PI / 2; capG.add(cuff);
    me.flop = flop;
    capG.position.set(0, .78, 0); capG.scale.set(1, 1, .6); capG.traverse(o => { if (o.isMesh) o.castShadow = true; }); me.root.add(capG); }
  { const ph = new THREE.Group();   // phone in the right hand, screen shows BUY NOW
    ph.add(box(.62, 1.05, .08, std(0x15181a, {metalness: .4})));
    const scr = new THREE.Mesh(new THREE.PlaneGeometry(.54, .95), new THREE.MeshBasicMaterial({map: canvasTex(200, 350, (g, w, h) => {
      g.fillStyle = '#f4f6fb'; g.fillRect(0, 0, w, h); g.fillStyle = '#c9cfdb'; for (let i = 0; i < 3; i++) g.fillRect(16, 26 + i * 70, w - 32, 50);
      g.fillStyle = '#ff3b3b'; g.beginPath(); g.roundRect(14, h - 86, w - 28, 62, 16); g.fill(); g.fillStyle = '#fff'; g.font = '900 36px Inter'; g.textAlign = 'center'; g.fillText('BUY NOW', w / 2, h - 44); })}));
    scr.position.z = .05; ph.add(scr); ph.position.set(0, -.75, .2); ph.rotation.z = -.2; me.arms[1].add(ph); me.phone = ph; }
  const rishi = new Buddy({metal: 'silver', hat: 'beanie', scale: SC, seed: 2});
  scene.add(me.g, rishi.g);
  const ME_X = -1.45, RISHI_X = 12;
  btn.position.set(RISHI_X - 1.35, 0, 2.7); btn.scale.setScalar(.8);
  { const w2 = win.clone(); w2.position.set(RISHI_X + 1.6, 7.0, -5.85); scene.add(w2); }
  // Rishi's delivery boxes, heaped into a pile he sits on
  const boxMat = std(0xa86e3a, {roughness: .85}), tapeMat = std(0xd9b77a);
  const NB = 14, boxes = new THREE.InstancedMesh(new THREE.BoxGeometry(1, .7, .8), boxMat, NB);
  const tape = new THREE.InstancedMesh(new THREE.BoxGeometry(1.02, .72, .14), tapeMat, NB);
  for (const m of [boxes, tape]) { m.castShadow = m.receiveShadow = true; m.frustumCulled = false; scene.add(m); }
  const BP = []; for (let i = 0; i < NB; i++) { const row = i < 6 ? 0 : i < 10 ? 1 : i < 13 ? 2 : 3, k = [0, 6, 10, 13][row], n = [6, 4, 3, 1][row];
    BP.push([RISHI_X + ((i - k) - (n - 1) / 2) * 1.08 + (row % 2 ? .12 : 0), .35 + row * .68, (i % 2 ? .3 : -.2) + row * .08, ((i * 37) % 10 - 5) * .06]); }
  const PILE_TOP = .35 + 3 * .68 + .35;

  const gems = new Gems({n: 22, box: [[-10, 16], [3, 16], [-5.5, -4.5]], size: [.15, .35]}); scene.add(gems.g);
  const confetti = new Confetti({n: 140, seed: 6}); scene.add(confetti.g);
  const hype = new HookFX({hits: [0, .4, .8, 1.2], punch: 6, burst: false});
  const fly = new world.FlyBy({n: 44, seed: 13}); scene.add(fly.g);
  const shockMe = new Shock(), shockCart = new Shock(), shockR = new Shock(); scene.add(shockMe.g, shockCart.g, shockR.g);

  // ------------------------------------------------------------ HUD
  const h = hud();
  const clockSlam = h.slam({top: 240, size: 190, color: '#FF5A5A'});
  const wait = h.slam({top: 300, size: 230, color: '#FF5A5A'});
  const counter = h.counter({top: 170});
  const yearSlam = h.slam({top: 250, size: 150});
  const caps = h.captions([
    [-1, 1.6, 'Thumb on BUY NOW…', {red: ['BUY', 'NOW…']}],
    [1.65, 3.0, '4 checks before I tap.', {hl: ['4', 'checks']}],
    [3.05, C0, 'Guess what I keep in a YEAR.', {hl: ['YEAR.']}],
    ...CHECKS.map((c, i) => [ck(i) + .05, i < 3 ? ck(i + 1) : C4X, `${i + 1}. ${c.q}`, {hl: c.hl}]),
    [REV + .05, RISHI, 'Every month like this?', {hl: ['month']}],
    [RISHI + .1, END, 'Rishi tapped BUY at 11:48.', {red: ['BUY']}],
    [END + .1, duration + 1, 'BUY NOW or SLEEP ON IT?', {red: ['BUY', 'NOW'], green: ['SLEEP', 'ON', 'IT?']}],
  ], {top: 1320});
  const bub = h.bubble(), itemTag = h.tag(), stamp = h.tag(), okA = h.tag(), okB = h.tag();
  const zz = h.zzz();
  const disc = h.disclaimer(`Example prices. Illustration: ${fmt(KEPT, '₹')} kept every month × 12. Plain saving, no returns.`, {top: 1470});
  Object.assign(counter.el.style, {left: '230px', right: '230px', background: 'rgba(12,16,44,.55)', borderRadius: '34px', padding: '14px 0 18px'});
  const guessEl = kit.el('div', '', h.root, 'Comment your guess 👇');
  guessEl.style.cssText = 'position:absolute;left:220px;right:220px;top:490px;text-align:center;background:#5CFFB0;color:#0b2a1c;border-radius:40px;padding:14px 0;font:900 44px Inter;box-shadow:0 12px 30px rgba(0,0,0,.35)';
  counter.el.querySelector('.s').style.cssText = 'font:800 44px Inter;color:#5CFFB0;margin-top:2px';
  counter.el.querySelector('.pl').style.fontSize = '30px';
  const ctaEl = kit.el('div', '', h.root, 'Comment BUY or WAIT');
  ctaEl.style.cssText = 'position:absolute;left:190px;right:190px;top:1440px;text-align:center;background:#FFC83D;color:#1b1406;border-radius:40px;padding:16px 0;font:900 46px Inter;box-shadow:0 12px 30px rgba(0,0,0,.35)';
  const cta = {at(lt) { ctaEl.style.display = lt < 0 ? 'none' : ''; if (lt < 0) return;
    ctaEl.style.transform = `scale(${spring(lt, {damping: 9, stiffness: 300})}) rotate(${Math.sin(lt * 4) * 1.5}deg)`; }};
  const follow = h.slam({top: 240, size: 64, color: '#ffffff'});
  follow.el.style.fontFamily = 'Inter'; follow.el.style.fontWeight = '900'; follow.el.style.letterSpacing = '-1px';

  // cart total at time t (drops at each yeet)
  const cartAt = t => CART - CHECKS.reduce((s, c, i) => s + (t >= yeetAt(i) ? ITEMS[c.item].price * ease(cl(t, yeetAt(i), yeetAt(i) + .45)) : 0), 0);

  const events = [
    ...hype.events(), {t: .45, kind: 'thunk'}, {t: .85, kind: 'clink'}, {t: 1.05, kind: 'pop'},
    {t: 1.55, kind: 'whoosh'}, {t: 1.6, kind: 'scratch'}, {t: 1.62, kind: 'impact', gain: .7},
    {t: 2.9, kind: 'whoosh', gain: .6}, {t: 3.05, kind: 'ding'}, {t: 3.4, kind: 'cash', gain: .5}, {t: 3.9, kind: 'pop'},
    ...CHECKS.flatMap((c, i) => { const t0 = ck(i); return [{t: t0 + .05, kind: 'pop'}, {t: t0 + .15, kind: 'whoosh', gain: .5}, {t: stampAt(i), kind: 'buzz', gain: .8},
      {t: stampAt(i) + .02, kind: 'thunk'}, {t: yeetAt(i), kind: 'boing'}, {t: yeetAt(i) + .2, kind: 'cash', gain: .6}]; }),
    {t: ck(3) + .7, kind: 'tick', gain: .5}, {t: MORN[0] - .1, kind: 'riser', len: .6}, {t: MORN[1], kind: 'ding'},
    {t: REV + .2, kind: 'pop'}, {t: REV + .45, kind: 'pop'},
    {t: YR - .05, kind: 'reveal'}, {t: YR, kind: 'boom', gain: .6},
    {t: RISHI - .1, kind: 'whoosh'}, {t: RISHI + .3, kind: 'thunk'}, {t: RISHI + .55, kind: 'thunk', gain: .6}, {t: RISHI + .9, kind: 'sad', gain: .6},
    {t: END - .1, kind: 'whoosh'}, {t: END + .2, kind: 'ding'}, {t: END + .8, kind: 'pop'}, {t: END + 1.4, kind: 'pop'},
  ];

  const mood = (t, list) => { let m = list[0][1]; for (const [a, v] of list) if (t >= a) m = v; return m; };

  function frame(t) {
    const whipX = whipCuts(t, cuts);
    const morning = t >= MORN[0] && t < END;
    const mm = cl(t, MORN[0], MORN[1]);
    const isEnd = t >= END;

    // ---------- sky, room light, clock
    if (morning) sky('dusk', {from: 'night', mix: mm}); else if (isEnd) sky('night', {from: 'dusk', mix: cl(t, END, END + .2)}); else sky('night');
    const day = morning ? mm : 0;
    wallMat.color.setHex(0x232a5c).lerp(new THREE.Color(0xc98a6a), day);
    winMat.map = day > .5 ? winDay : winNight;
    lampLight.intensity = lerp(14, 2, day);
    kit.post.bloom(lerp(.3, .1, day));
    clockMat.map = clockFace(morning ? (mm < .5 ? '3:12' : '8:30') : '11:47');
    gems.at(t);

    // ---------- the cart lands, items in the cart / on trial / yeeted
    const lc = land(t - .5, {height: 9, fall: .3});
    cart.position.y = t < 2 ? lc.y : 0;
    shockCart.at(t, .8, [cart.position.x, cart.position.z], {size: 4});
    items.forEach((it, i) => {
      const ci = CHECKS.findIndex(c => c.item === i);
      const [sx, sy, sz, rot] = it.spot; const rest = cartLocal(sx, sy, sz);
      const pin = spring(t - (.7 + i * .08), {damping: 10, stiffness: 260});
      let p = rest.clone(), s = .85 * Math.max(.001, pin), ry = rot + Math.sin(t * 1.3 + i) * .15, rz = 0;
      if (ci >= 0 && !isEnd) {
        const t0 = ck(ci), y0 = yeetAt(ci);
        const up = eio(cl(t, t0, t0 + .45));
        if (t >= t0 && t < y0) { p.lerpVectors(rest, TRIAL, up); s = lerp(.85, 1.35, up); ry = Math.sin(t * 2.2 + i) * .6; rz = Math.sin(t * 3) * .12; }
        if (t >= y0) { const q = t - y0, dir = ci % 2 ? 1 : -1;
          p.set(TRIAL.x + dir * q * 14, TRIAL.y + q * 6 - q * q * 9, TRIAL.z + q * 3); s = 1.35; ry = t * 9; rz = q * 12 * dir; }
      }
      if (isEnd) { s = .85 * Math.max(.001, spring(t - END - .15 - i * .07, {damping: 10, stiffness: 260})); }
      it.g.visible = s > .01 && p.y > -3;
      it.g.position.copy(p); it.g.rotation.set(0, ry, rz); it.g.scale.setScalar(s);
    });

    // ---------- the hero
    const lm = land(t - .1, {height: 9});
    let my = FEET + (t < 2 ? lm.y : 0);
    shockMe.at(t, .4, [ME_X, .6]);
    const meMood = mood(t, [[0, 'grin'], [1.6, 'shocked'], [2.2, 'determined'], [3.0, 'wink'], [4.0, 'grin'],
      ...CHECKS.flatMap((c, i) => i < 3 ? [[ck(i), 'worried'], [stampAt(i), 'determined'], [yeetAt(i) + .15, i === 1 ? 'grin' : 'smug']] : []),
      [ck(3), 'worried'], [ck(3) + .6, 'sleepy'], [MORN[1], 'bored'], [yeetAt(3) + .1, 'happy'],
      [REV, 'happy'], [YR, 'shocked'], [YR + .5, 'smug'], [RISHI, 'smug'], [END, 'grin'], [END + 1.2, 'wink'], [END + 2.1, 'smug']]);
    let look = [0, 0];
    if (t < 1.6) look = [0, 1]; else if (t >= C0 && t < REV) look = [1, -1]; else if (t >= REV && t < RISHI) look = [1, 0];
    const sleeping = t > ck(3) + .6 && t < MORN[1];
    const pose = {bob: sleeping ? .3 : 1, squash: t < 2 ? lm.squash : 0, hold: t < 1.6 || isEnd ? 1 : 0,
      point: (t >= C0 && t < REV && !sleeping) ? .6 : 0, lean: sleeping ? -.35 : 0,
      cheer: (t > YR && t < YR + .9) ? 1 : 0, wave: (t > END + 1.0 && t < END + 2.0) ? 1 : 0,
      shades: t >= YR + .3 && t < END ? cl(t, YR + .3, YR + .7) : (t >= END + 2.1 ? cl(t, END + 2.1, END + 2.5) : 0)};
    if (t >= 1.6 && t < 2.1) my += Math.sin(cl(t, 1.6, 2.1) * Math.PI) * .8;   // jumps at WAIT
    me.phone.visible = t < 3.0 || isEnd;
    me.flop.rotation.z = 2.0 + Math.sin(t * 3.4) * .15 + (sleeping ? .3 : 0);
    me.g.position.set(ME_X, my, .6); me.set(meMood, t, {look}).pose(t, pose);

    // ---------- Rishi
    const rIn = spring(t - .95, {damping: 11, stiffness: 200});
    const rishiOnHook = t < 1.6;
    rishi.g.visible = rishiOnHook || (t >= RISHI && t < END);
    if (rishiOnHook) { rishi.g.position.set(lerp(5.5, 1.25, rIn), FEET, 2.6); rishi.set('grin', t, {look: [-1, 0]}).pose(t, {wave: 1}); }
    else { const lr = land(t - RISHI - .3, {height: 6, fall: .3});
      rishi.g.position.set(RISHI_X + .1, FEET + PILE_TOP + lr.y, .1); rishi.set(t < RISHI + .9 ? 'shocked' : 'worried', t, {look: [-1, 0]}).pose(t, {bob: .5, squash: lr.squash}); }
    const d = new THREE.Object3D(); let nbx = 0;
    if (t >= RISHI && t < END) { for (let i = 0; i < NB; i++) { const [x, y, z, r] = BP[i]; const lt = t - RISHI - .1 - i * .025; const ld = land(lt, {height: 7, fall: .22});
      d.position.set(x, y + ld.y, z); d.rotation.set(0, r, 0); d.scale.setScalar(1); d.updateMatrix(); boxes.setMatrixAt(i, d.matrix); tape.setMatrixAt(i, d.matrix); nbx++; } }
    boxes.count = tape.count = nbx; boxes.instanceMatrix.needsUpdate = tape.instanceMatrix.needsUpdate = true;
    shockR.at(t, RISHI + .35, [RISHI_X, .8], {size: 5});
    cap.position.y = 2.0; capMat.emissiveIntensity = 1 + Math.sin(t * 8) * .4;

    // ---------- camera
    if (t < 1.6) { const p = ease(cl(t, 0, 1.6)); aim([whipX + lerp(.6, 0, p), 3.4, lerp(19.5, 17.5, p)], [0, 2.7, 0]); }
    else if (t < 3.0) { const p = ease(cl(t, 1.6, 3.0)); aim([whipX + ME_X + .4, 2.3, lerp(10, 11, p)], [ME_X + .2, 1.9, 0]); }
    else if (t < REV) { const p = eio(cl(t, 3.0, REV)); aim([whipX + lerp(.4, -.2, p) + Math.sin(t * .6) * .25, 3.1, lerp(18.5, 17, p)], [.1, 2.55, 0]); }
    else if (t < RISHI) { const p = ease(cl(t, REV, RISHI)); aim([.2, 3.1, lerp(17.5, 16.2, p)], [.1, 2.55, 0]); }
    else if (t < END) { const p = ease(cl(t, RISHI, END)); aim([whipX + RISHI_X + lerp(.5, 0, p), 3.9, lerp(15, 13.8, p)], [RISHI_X - .15, 3.0, 0]); }
    else { const p = ease(cl(t, END, duration)); aim([whipX + lerp(.4, .6, p), 3.4, lerp(17.2, 19.5, p)], [0, 2.7, 0]); }
    hype.at(t, {from: [0, 4, -4], raysAt: [0, 4, -5.5], raysUntil: 1.6});
    fly.at(t, -.25, {from: [0, 4, -4], spread: 11, dur: .95});
    // payoff hit
    const rv = t - YR; if (rv >= 0 && rv < .5) { flash(.5 * Math.max(0, 1 - rv / .1)); shake(.7 * Math.max(0, 1 - rv / .35)); cam.fov -= Math.exp(-rv * 8) * 5; }
    for (const c of cuts) if (t >= c && t < c + .07) flash(.35);
    confetti.at(t, t >= YR && t < RISHI ? YR : 999, {center: [0, 1, 0], spread: 5, height: 9});

    // ---------- HUD
    clockSlam.at(t < 1.6 ? t + .2 : -1, `11:47 PM<small>${ITEMS.length} items · ${fmt(CART, '₹')} in cart</small>`, {out: 1.8});
    if (t < .06) shake(1);
    wait.at(t >= 1.6 && t < 3.0 ? t - 1.6 : -1, 'WAIT.', {out: 1.4});
    if (t >= 1.6 && t < 1.66) shake(1);
    const cur = cartAt(t), kept = CART - cur;
    const done = t >= REV;
    let label = 'IN MY CART', sub = kept > 0 ? `kept ${fmt(kept, '₹')}` : `${ITEMS.length} items`, pill = '';
    for (let i = 0; i < 4; i++) if (t >= ck(i) && t < (i < 3 ? ck(i + 1) : C4X)) pill = `CHECK ${i + 1} OF 4`;
    if (done) { label = 'LEFT IN CART'; sub = `${SURV} items · kept ${fmt(KEPT, '₹')}`; }
    const yearOn = t >= YR && t < RISHI;
    counter.at(t >= 3.0 && t < YR ? t - 3.0 : -1, {label, value: fmt(cur, '₹'), sub, pill, pop: done ? Math.exp(-(t - REV) * 5) : 0});
    yearSlam.at(yearOn ? t - YR : -1, `${fmt(YEAR, '₹')}<small>kept in a year 🤯</small>`);
    caps.at(t);
    // item on trial: name tag + verdict stamp
    let ti = -1; CHECKS.forEach((c, i) => { if (t >= ck(i) + .25 && t < yeetAt(i)) ti = i; });
    if (ti >= 0) { const it = items[CHECKS[ti].item], t0 = ck(ti);
      itemTag.at(t - t0 - .25, `${it.name} ${fmt(it.price, '₹')}`, TRIAL.clone().add(new THREE.Vector3(0, -1.35, 0)), {bg: '#ffffff', color: '#1b1406', rot: -3, size: 44});
      stamp.at(t >= stampAt(ti) ? t - stampAt(ti) : -1, '✕ ' + CHECKS[ti].stamp, TRIAL.clone().add(new THREE.Vector3(0, .1, 0)), {bg: '#FF4D4D', rot: -10, size: 56});
    } else { itemTag.at(-1); stamp.at(-1); }
    // survivors at the reveal
    const surv = t >= REV + .15 && t < RISHI;
    okA.at(surv ? t - REV - .15 : -1, `✓ ${items[4].name}`, cartLocal(.15, 4.35, .5), {bg: '#1f9e63', rot: -6, size: 40});
    okB.at(surv ? t - REV - .4 : -1, `✓ ${items[5].name}`, cartLocal(-.2, 3.55, .5), {bg: '#1f9e63', rot: 4, size: 40});
    // speech bubbles
    if (t >= 1.0 && t < 1.6) bub.at(t - 1.0, 'just buy it bro 😎', rishi.top(1.7));
    else if (t >= RISHI + .9 && t < END) bub.at(t - RISHI - .9, 'where do I keep all this? 😅', rishi.top(1.7));
    else bub.at(-1);
    zz.at(t, sleeping, me.top(2.6));
    disc.at(t >= REV && t < RISHI);
    cta.at(t >= END + .7 ? t - END - .7 : -1);
    const gl = t - 3.9; guessEl.style.display = gl >= 0 && t < C0 ? '' : 'none';
    if (gl >= 0) guessEl.style.transform = `scale(${spring(gl, {damping: 9, stiffness: 300})}) rotate(${Math.sin(gl * 5) * 2}deg)`;
    follow.at(t >= END + 1.3 ? t - END - 1.3 : -1, 'Follow RXT for better<br>financial health');
  }
  return {duration, bpm: 120, music: {style: 'bounce'}, cover: YR + .8, cuts, events, frame};
}
