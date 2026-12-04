// "Same ₹50 lakh. Two lives." Kabir (silver, red beanie) spends it: a big wedding plus two cars.
// Meera (gold) has a small wedding and leaves ₹40 lakh alone for 20 years at an ASSUMED 12% a year,
// compounded yearly (computed below, never typed). The live counters race, the reveal is ₹3.86 crore
// vs ₹0, and the end asks "Kabir or Meera?". The last frame flows back into the first.
export default async function (kit) {
  const {THREE, scene, cam, flash, shake, rnd, cl, ease, eio, shadowed} = kit;
  const world = await import('/reel3d/world.js');
  const {Buddy, Tower, Confetti, Gems, Rays, Town, Person, Shock, HookFX, sky, aim, whipCuts, hud, spring} = world;
  kit.post({bloom: .22, threshold: .96, radius: .35});

  // ---------------- the maths (all computed)
  const POT = 50e5, WED_K = 35e5, CARS = POT - WED_K, WED_M = 10e5, KEPT = POT - WED_M;
  const RATE = .12, YEARS = 20;
  const grow = y => KEPT * Math.pow(1 + RATE, y);          // compounded yearly
  const END = grow(YEARS);
  const inr = v => v >= 1e7 ? `₹${(v / 1e7).toFixed(2)} Cr` : v <= 0 ? '₹0' : `₹${Number((v / 1e5).toFixed(1))} L`;
  const lakhTxt = v => `₹${Math.round(v / 1e5)} L`;
  const yCross = target => Math.log(target / KEPT) / Math.log(1 + RATE);
  const DISC = `Illustration at an assumed ${Math.round(RATE * 100)}% yearly return, compounded yearly. Real returns vary and aren't guaranteed.`;

  // ---------------- timeline
  const T = {hook: [0, 2.8], q: [2.8, 5.2], kab: [5.2, 10], mee: [10, 16.2], rev: [16.2, 19], end: [19, 23]};
  const duration = 23, cuts = [5.2, 10, 16.2, 19];
  const G0 = 12.5, G1 = 15.9;                               // the 20 years tick by here
  const in_ = (t, [a, b]) => t >= a && t < b;
  const lerp = (a, b, p) => a + (b - a) * p;
  const yf = t => YEARS * cl(t, G0, G1);

  // ---------------- cast and set
  const SC = 1.3, FEET = 1.45 * SC;
  const kabir = new Buddy({metal: 'silver', hat: 'beanie', scale: SC, seed: 2});
  const meera = new Buddy({metal: 'gold', shades: true, coin: true, scale: SC, seed: 1});
  scene.add(kabir.g, meera.g);
  const HX = 1.9;                                           // stage x for the hook / question / end
  const tower = new Tower({max: 48, r: 1.0, h: .12}); scene.add(tower.g);
  const gems = new Gems({n: 30}); scene.add(gems.g);
  const hype = new HookFX({hits: [0, .9, 1.8], burst: false, rays: true});
  const rays = new Rays({color: '#fff3c4'}); scene.add(rays.g);
  const party = new Confetti({n: 45, seed: 8}); scene.add(party.g);
  const win = new Confetti({n: 110, seed: 3}); scene.add(win.g);
  const shK = new Shock(), shM = new Shock(), shC1 = new Shock(), shC2 = new Shock(); scene.add(shK.g, shM.g, shC1.g, shC2.g);
  const town = new Town({houses: 9}); scene.add(town.g); town.moon.position.set(9, 12, -30);
  const crowd = [0, 1, 2, 3, 4, 5].map(i => { const p = new Person({seed: i + 4, scale: 1.1}); scene.add(p.g); return p; });

  function makeCar(color) {
    const g = new THREE.Group();
    const m = new THREE.MeshStandardMaterial({color, roughness: .45, metalness: .15, flatShading: true});
    const glass = new THREE.MeshStandardMaterial({color: 0xaedcff, roughness: .2, metalness: .3, flatShading: true});
    const ink = new THREE.MeshStandardMaterial({color: 0x15161a, roughness: .7});
    const body = new THREE.Mesh(new THREE.BoxGeometry(3.1, .8, 1.5), m); body.position.y = .65; g.add(body);
    const cab = new THREE.Mesh(new THREE.BoxGeometry(1.7, .7, 1.3), glass); cab.position.set(-.1, 1.35, 0); g.add(cab);
    for (const x of [-1, 1]) for (const z of [-.75, .75]) {
      const w = new THREE.Mesh(new THREE.CylinderGeometry(.36, .36, .26, 10), ink); w.rotation.x = Math.PI / 2; w.position.set(x, .36, z); g.add(w);
    }
    shadowed(g); return g;
  }
  const car1 = makeCar(0xe5463e), car2 = makeCar(0x3b82f6);
  scene.add(car1, car2);

  // ---------------- HUD
  const h = hud();
  const hookSlam = h.slam({top: 300, size: 150});
  const whoSlam = h.slam({top: 410, size: 120, color: '#ffffff'});
  const duo = h.duo({top: 200});
  const vsb = h.vs(), bub = h.bubble(), tagW = h.tag(), tagC = h.tag(), tagM = h.tag();
  const revSlam = h.slam({top: 240, size: 165});
  const endSlam = h.slam({top: 330, size: 130, color: '#ffffff'});
  const disc = h.disclaimer(DISC, {top: 1305});
  const caps = h.captions([
    [5.3, 7.7, 'Kabir: the BIG wedding.', {hl: ['BIG']}],
    [7.7, 10.0, 'Then two car loans.', {red: ['loans.']}],
    [10.1, 12.4, 'Meera: a small wedding.', {hl: ['small']}],
    [12.4, 14.3, 'The rest? Untouched.', {hl: ['Untouched.']}],
    [14.3, 16.15, 'Wait for it…', {hl: ['it…']}],
    [16.5, 19.0, "Who's smiling now?", {hl: ['smiling']}],
    [20.3, 23.0, 'Follow RXT for better financial health', {hg: ['RXT']}],
  ], {top: 1400});
  const discEl = h.root.querySelector('.disc');
  discEl.style.cssText += ';font-size:28px;opacity:1;font-weight:600;text-shadow:0 2px 8px rgba(0,0,0,.6)';
  const capEl = h.root.querySelector('.cap2');
  const cta = h.slam({top: 1250, size: 44, color: '#1b1406'});
  cta.el.style.cssText += ';left:170px;right:170px;background:#FFC83D;border-radius:40px;padding:14px 0;font-family:Inter;font-weight:900;letter-spacing:0';

  const miles = [[1e7, '₹1 CRORE'], [2e7, '₹2 CRORE'], [3e7, '₹3 CRORE']].map(([v, s]) => ({t: G0 + (yCross(v) / YEARS) * (G1 - G0), s}));

  // live counters
  const kabVal = t => t < 5.9 ? POT : t < 7.0 ? lerp(POT, CARS, eio(cl(t, 5.9, 7.0))) : t < 8.2 ? CARS : lerp(CARS, 0, eio(cl(t, 8.2, 9.2)));
  const meeVal = t => t < 10.9 ? POT : t < G0 ? lerp(POT, KEPT, eio(cl(t, 10.9, 11.6))) : t < G1 ? grow(Math.floor(yf(t))) : END;

  const events = [
    ...hype.events(), {t: .9, kind: 'thunk'}, {t: 1.8, kind: 'thunk'},
    {t: 2.8, kind: 'pop'}, {t: 3.0, kind: 'tick'}, {t: 3.6, kind: 'tick'},
    {t: 5.1, kind: 'whoosh'}, {t: 5.2, kind: 'impact', gain: .7}, {t: 5.9, kind: 'cash'}, {t: 6.1, kind: 'pop'}, {t: 6.6, kind: 'clink'},
    {t: 7.7, kind: 'thunk'}, {t: 8.2, kind: 'thunk'}, {t: 8.5, kind: 'buzz'}, {t: 9.2, kind: 'sad', gain: .7},
    {t: 9.9, kind: 'whoosh'}, {t: 10.0, kind: 'ding'}, {t: 10.9, kind: 'pop'}, {t: 11.0, kind: 'clink'},
    ...Array.from({length: 8}, (_, i) => ({t: G0 + .1 + i * .42, kind: 'clink', gain: .5})),
    ...miles.map(m => ({t: m.t, kind: 'ding'})),
    {t: 16.0, kind: 'riser', len: .3}, {t: 16.1, kind: 'whoosh'}, {t: 16.2, kind: 'reveal'}, {t: 16.25, kind: 'boom', gain: .6},
    {t: 17.4, kind: 'pop'}, {t: 18.9, kind: 'whoosh'}, {t: 19.0, kind: 'impact', gain: .7}, {t: 19.3, kind: 'pop'}, {t: 19.8, kind: 'pop'},
    {t: 20.3, kind: 'ding', gain: .6}, {t: 22.4, kind: 'pop', gain: .5},
  ];

  // a hop that lands at tL with a squash
  function hop(t, tL, ht = 1.6, air = .45) {
    const t0 = tL - air;
    if (t < t0) return {y: 0, squash: 0};
    if (t < tL) { const p = (t - t0) / air; return {y: ht * 4 * p * (1 - p), squash: 0}; }
    const a = t - tL; return {y: 0, squash: .28 * Math.exp(-a * 9) * Math.cos(a * 22)};
  }

  function frame(t) {
    const hookOn = in_(t, T.hook), qOn = in_(t, T.q), kOn = in_(t, T.kab), mOn = in_(t, T.mee), rOn = in_(t, T.rev), eOn = in_(t, T.end);
    const stage = hookOn || qOn || eOn;
    const whipX = whipCuts(t, cuts);

    // ---------- sky
    if (t < 5.2) sky('studio');
    else if (kOn) sky('night', {from: 'studio', mix: cl(t, 5.2, 5.45)});
    else if (mOn) sky('dusk', {from: 'night', mix: cl(t, 10, 10.25)});
    else if (rOn) sky('sunset', {from: 'dusk', mix: cl(t, 16.2, 16.45)});
    else sky('studio', {from: 'sunset', mix: cl(t, 19, 19.25)});
    town.g.visible = kOn || mOn || rOn;
    town.at(t, {party: kOn ? cl(t, 5.3, 5.6) * (t < 7.7 ? 1 : .35) : 0, stars: kOn ? 1 : 0});
    gems.g.visible = !kOn; gems.at(t);

    // ---------- the rival's story: guests and cars
    const nCrowd = kOn ? 6 : mOn ? 3 : 0;
    crowd.forEach((p, i) => {
      p.g.visible = i < nCrowd;
      if (kOn) p.g.position.set(2.0 + (i % 3) * 1.1 + (i > 2 ? .55 : 0), 0, -1.6 - (i > 2 ? 1.5 : 0));
      else p.g.position.set(-2.4 + i * 1.1, 0, -1.3);
      p.at(t, {dance: kOn ? (t < 7.7 ? 1 : .35) : (mOn ? .35 : 0)});
    });
    const c1 = kOn && t > 7.5 ? hop(t, 7.7, 5, .35) : {y: 0, squash: 0}, c2 = kOn && t > 8 ? hop(t, 8.2, 5, .35) : {y: 0, squash: 0};
    car1.visible = kOn && t >= 7.35 && t < 10; car2.visible = kOn && t >= 7.85 && t < 10;
    car1.position.set(3.0, (t < 7.7 ? 5 * (1 - cl(t, 7.35, 7.7) ** 2) : 0), 1.0); car1.rotation.y = -.45;
    car2.position.set(-2.9, (t < 8.2 ? 5 * (1 - cl(t, 7.85, 8.2) ** 2) : 0), .8); car2.rotation.y = .5;
    shC1.at(t, 7.7, [3.0, 1.0], {size: 3}); shC2.at(t, 8.2, [-2.9, .8], {size: 3});

    // ---------- tower (Meera's ₹40 lakh, growing)
    const tOn = mOn || rOn;
    tower.g.visible = tOn; tower.g.position.x = 1.7;
    const base = 8;
    const prog = Math.pow(cl((meeVal(t) - KEPT) / (END - KEPT), 0, 1), .75);
    const level = t < 10.9 ? base * ease(cl(t, 10.05, 10.9)) : base + 38 * (t < G0 ? 0 : prog);
    const topY = tOn ? tower.at(level) : 0;
    const tY = level * .12;

    // ---------- characters
    const hK = hop(t, .9), hM = hop(t, 1.8);
    kabir.g.visible = stage || kOn || rOn; meera.g.visible = stage || mOn || rOn;
    let kx = -HX, ky = FEET, mx = HX, my = FEET;
    if (kOn) { kx = .3; }
    if (rOn) { kx = -1.5; }
    if (mOn || rOn) { mx = 1.7; my = FEET + tY; }
    if (hookOn) { ky += hK.y; my += hM.y; }
    kabir.g.position.set(kx, ky, kOn ? .5 : 0); meera.g.position.set(mx, my, 0);
    shK.at(t, .9, [-HX, 0]); shM.at(t, 1.8, [HX, 0]);

    let km = 'happy', mm = 'happy', kl = [0, 0], ml = [0, 0], kp = {}, mp = {}, shades = 0;
    if (hookOn) { km = t < .9 ? 'happy' : 'grin'; mm = t < 1.8 ? 'happy' : 'grin'; kl = [1, 0]; ml = [-1, 0]; kp = {wave: t < .9 ? 1 : 0, squash: hK.squash}; mp = {wave: t < 1.8 && t > .9 ? 1 : 0, squash: hM.squash}; }
    else if (qOn) { km = t < 4.2 ? 'smug' : 'worried'; mm = t < 4.2 ? 'smug' : 'worried'; kl = [1, 0]; ml = [-1, 0]; km = 'smug'; mm = 'smug'; if (t > 4.3) { km = 'worried'; mm = 'worried'; } }
    else if (kOn) {
      km = t < 5.9 ? 'grin' : t < 7.7 ? 'grin' : t < 9.2 ? 'worried' : 'sad'; kl = t < 7.7 ? [1, 0] : [1, 1];
      kp = {cheer: t < 7.5 ? 1 : 0};
    }
    else if (mOn) {
      mm = t < 10.9 ? 'happy' : t < G0 ? 'smug' : t < 14.5 ? 'determined' : 'shocked'; ml = t < G0 ? [-1, 0] : [0, 1];
      mp = {cheer: t > 14.8 ? .8 : 0, wave: t < 12 ? 1 : 0};
    }
    else if (rOn) {
      mm = t < 16.9 ? 'shocked' : t < 18.2 ? 'smug' : 'wink'; shades = cl(t, 16.8, 17.2); mp = {cheer: t < 16.9 || t > 18.2 ? 1 : 0};
      km = t < 17.4 ? 'shocked' : 'sad'; kl = [1, 1]; kp = {wave: t > 17.4 ? 1 : 0};
    }
    else if (eOn) {
      const reset = t > 22.2;
      mm = reset ? 'happy' : 'smug'; km = reset ? 'happy' : t > 21.2 ? 'sad' : 'worried'; shades = reset ? 1 - cl(t, 22.2, 22.5) : 1;
      kl = reset ? [1, 0] : [-1, 0]; ml = reset ? [-1, 0] : [1, 0];
      mp = {wave: t > 19.6 && !reset ? 1 : 0}; kp = {wave: t > 20.2 && !reset ? 1 : 0};
    }
    kabir.set(km, t, {look: kl}).pose(t, kp);
    meera.set(mm, t, {look: ml}).pose(t, {...mp, shades});

    // ---------- camera and rays
    rays.g.visible = false;
    if (hookOn) { const p = ease(cl(t, 0, 2.8)); aim([whipX, 4.1, 25 - p * 1.5], [0, 3.0, 0]); }
    else if (qOn) { aim([whipX, 3.9, 23.5 - cl(t, 2.8, 5.2) * 1], [0, 2.8, 0]); rays.g.position.set(0, 3, -8); rays.at(t, .1); }
    else if (kOn) { const p = ease(cl(t, 5.2, 10)); aim([whipX + .6 - p * .3, 4.3, 22.5 - p * 1.2], [.4, 3.2, 0]); }
    else if (mOn) { const ym = tY + FEET; const D = 22 + tY * 1.2, V = .6887 * D, ly = ym - .0208 * V; aim([whipX + .8, ly + 1.1, D], [.8, ly, 0]); }
    else if (rOn) {
      const p = eio(cl(t, 16.2, 17.2)); const top = 38 * .12 + 8 * .12 + FEET;
      aim([whipX + .2, 6.3, lerp(29, 27.5, p) - cl(t, 17.4, 19) * 1.2], [.2, 5.2, 0]); rays.g.position.set(1.7, top, -6); rays.at(t, .22);
    }
    else { const e = ease(cl(t, 22.2, 23)); aim([whipX, lerp(3.0, 4.1, e), 24 + e * 1], [0, lerp(1.9, 3.0, e), 0]); rays.g.position.set(0, 3, -8); rays.at(t, .1); }
    hype.at(t, {from: [0, 3, -10], raysAt: [0, 3, -9]});

    // ---------- confetti
    const mile = miles.filter(m => t >= m.t).pop();
    party.at(t, kOn && t < 7.7 ? 5.3 : 99, {center: [.6, 1, -1], spread: 4, height: 9});
    if (!(kOn && t < 7.7)) party.g.visible = false;
    const wt0 = t >= 16.2 && t < 19 ? 16.2 : mile && t < G1 + .4 ? mile.t : 99;
    win.at(t, wt0, {center: [1.7, tY + 2, -1], spread: 5, height: 7});
    if (mOn && mile && t > mile.t + 1.3 && t < 16.2) win.g.visible = false;
    if (t >= 19) win.g.visible = false;

    // ---------- HUD
    if (t < .3) shake(.3 * (1 - t / .3));
    hookSlam.at(hookOn ? t + .2 : -1, 'SAME<br>₹50 LAKH<small>Two lives.</small>', {out: 3.0});
    whoSlam.at(qOn && t < 5.0 ? t - 2.8 : -1, "WHO'S<br>SMILING?<small>in 20 years</small>", {out: 2.2});
    vsb.at(qOn ? t - 3.0 : -1, new THREE.Vector3(0, 2.2, 0));
    const yrNow = Math.floor(yf(t));
    const label = t < G0 ? 'TODAY' : `YEAR ${t >= G1 ? YEARS : yrNow}`;
    const duoOn = t >= T.q[0] && t < T.rev[0];
    duo.at(duoOn ? t - T.q[0] : -1, [
      {name: 'Kabir', value: inr(kabVal(t)), color: '#ffffff'},
      {name: 'Meera', value: inr(meeVal(t))},
    ], {label});
    capEl.style.top = (eOn ? 1340 : 1400) + 'px';
    discEl.style.top = (rOn ? 1490 : 1305) + 'px'; discEl.style.fontSize = rOn ? '24px' : '28px';
    caps.at(t);
    tagW.at(kOn && t > 6.0 && t < 7.7 ? t - 6.0 : mOn && t > 10.6 && t < 12.4 ? t - 10.6 : -1,
      kOn ? `WEDDING −${lakhTxt(WED_K)}` : `WEDDING −${lakhTxt(WED_M)}`,
      kOn ? new THREE.Vector3(2.6, 5.0, 0) : new THREE.Vector3(-1.2, 4.6, 0), {bg: kOn ? '#FF4D4D' : '#1f9e63', rot: kOn ? -7 : 6, size: 40});
    tagC.at(kOn && t > 8.4 ? t - 8.4 : -1, `CARS + EMIs −${lakhTxt(CARS)}`, new THREE.Vector3(1.6, 5.4, 0), {rot: -8, size: 40});
    tagM.at(mOn && mile && t >= mile.t && t < mile.t + 1.3 ? t - mile.t : -1, mile ? mile.s : '', new THREE.Vector3(1.7, tY + 3.6, 0), {bg: '#FFC83D', color: '#1b1406', rot: -5, size: 44});
    bub.at(rOn && t > 17.4 ? t - 17.4 : -1, 'bro… borrow ₹5 lakh? 🥲', kabir.top(2.4).add(new THREE.Vector3(1.4, 0, 0)));
    revSlam.at(rOn ? t - 16.2 : -1, `${inr(END).replace(' Cr', '<br>CRORE')}<small>vs Kabir's ₹0</small>`, {out: 2.8});
    endSlam.at(eOn ? t - 19 : -1, 'KABIR<br>or MEERA?', {out: 99});
    cta.at(t >= 19.8 && t < 23 ? t - 19.8 : -1, 'Comment KABIR or MEERA');
    disc.at(t >= G0 - .2 && t < T.end[0]);
    if (Math.abs(t - 16.2) < .05) { shake(.7); flash(.3); }
    if (Math.abs(t - 5.2) < .04) shake(.3);
    for (const c of cuts) if (t >= c && t < c + .07 && c !== 16.2) flash(.25);
  }
  return {duration, bpm: 120, music: {style: 'bounce'}, cover: 16.9, cuts, events, frame};
}
