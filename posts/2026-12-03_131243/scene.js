// "₹60,000 surprise bill. Who's still smiling?" The ₹0 balance club (Vikram, silver, party hat, a
// partying crowd under a neon sign) vs the 6-month buffer club (Anaya, gold, members: 1) who moves
// ₹6,000 a month into a buffer: one coin per month on her tower, a live counter climbing to
// ₹1,80,000 (6 months of ₹30,000 costs). Then a giant bill slams down. Who's still smiling?
// Ten coins (₹60,000) fly off her tower, PAID, shades on; Vikram asks to borrow.
// Plain saving maths, no returns. Computed below.
export default async function (kit) {
  const {THREE, scene, cam, flash, shake, fmt, rnd, cl, ease, eio, el, canvasTex, shadowed} = kit;
  const world = await import('/reel3d/world.js');
  const {Buddy, Tower, Confetti, Gems, Rays, Town, Person, Shock, land, sky, aim, whipCuts, hud, spring, tcoin, T} = world;
  kit.post({bloom: .2, threshold: .95, radius: .35});

  // ---------------- the money (computed, never typed)
  const SALARY = 36000, COSTS = 30000, SAVE = SALARY - COSTS;      // ₹6,000 a month into the buffer
  const MONTHS_COVER = 6, BUFFER = COSTS * MONTHS_COVER;            // ₹1,80,000
  const MONTHS = BUFFER / SAVE;                                     // 30 months, one coin each
  const BILL = 2 * COSTS;                                           // ₹60,000 surprise bill
  const PAID_COINS = BILL / SAVE;                                   // 10 coins fly to the bill
  const LEFT = BUFFER - BILL;                                       // ₹1,20,000 left
  const lakh = v => `₹${+(v / 1e5).toFixed(1)} lakh`;

  const S = {hook: [0, 2.6], intro: [2.6, 5.0], months: [5.0, 11.2], bill: [11.2, 13.7], guess: [13.7, 15.5], reveal: [15.5, 18.8], end: [18.8, 22]};
  const duration = 22, cuts = [5.0, 18.8];
  const in_ = (t, [a, b]) => t >= a && t < b;
  const lerp = (a, b, p) => a + (b - a) * p;
  const V = (x, y, z) => new THREE.Vector3(x, y, z);

  // ---------------- the cast
  const SC = 1.2, FEET = 1.45 * SC, VX = -2.3, AX = 2.3;
  const vik = new Buddy({metal: 'silver', scale: SC, seed: 2});
  const ana = new Buddy({metal: 'gold', shades: true, coin: true, scale: SC, seed: 1});
  scene.add(vik.g, ana.g);
  // Vikram's party hat (striped cone + pom)
  const hatTex = canvasTex(256, 256, g => { for (let i = 0; i < 8; i++) { g.fillStyle = i % 2 ? '#ff4fa3' : '#3ad1ff'; g.fillRect(i * 32, 0, 32, 256); } });
  const hat = new THREE.Group();
  const cone = new THREE.Mesh(new THREE.ConeGeometry(.5, 1.15, 16), new THREE.MeshStandardMaterial({map: hatTex, roughness: .5}));
  cone.position.y = .57; hat.add(cone);
  const pom = new THREE.Mesh(new THREE.IcosahedronGeometry(.17, 1), T.white); pom.position.y = 1.18; hat.add(pom);
  hat.position.set(.25, .82, 0); hat.rotation.z = -.32; shadowed(hat); vik.root.add(hat);

  const tower = new Tower({max: 34, r: 1.1, h: .14}); tower.g.position.x = AX; scene.add(tower.g);
  const gems = new Gems({n: 26}); scene.add(gems.g);
  const rays = new Rays({color: '#fff3c4'}); scene.add(rays.g);
  const shockV = new Shock(), shockA = new Shock(), shockB = new Shock({color: 0xff6b6b}); scene.add(shockV.g, shockA.g, shockB.g);
  const party = new Confetti({n: 140, seed: 8}); scene.add(party.g);
  const mini = new Confetti({n: 50, seed: 4}); scene.add(mini.g);

  // hook fountain: coins erupting behind the pair (kept low, never over the hook text)
  const fount = Array.from({length: 26}, (_, i) => { const c = tcoin(.32 + rnd() * .14); scene.add(c);
    return {c, vx: (rnd() - .5) * 9, vy: 6.5 + rnd() * 2.2, z: -3.5 - rnd() * 2.5, d: rnd() * .25, w: 4 + rnd() * 8}; });
  // the 10 coins that pay the bill
  const payCoins = Array.from({length: PAID_COINS}, () => { const c = tcoin(1.1 * .92); c.scale.set(1.1, .7, 1.1); scene.add(c); return c; });

  // the town, the crowd, the neon sign
  const town = new Town({houses: 9, seed: 6}); scene.add(town.g); town.moon.position.set(-6.5, 8.5, -30); town.moon.scale.setScalar(.8);
  const crowd = [0, 1, 2, 3, 4].map(i => { const p = new Person({seed: i + 3, scale: 1.05});
    p.g.position.set(-5.2 + i * 1.15 + (i % 2) * .3, 0, -2.2 - (i % 2) * 1.1); scene.add(p.g); return p; });
  const signTex = canvasTex(1024, 300, g => {
    g.fillStyle = '#1a0f2e'; g.beginPath(); g.roundRect(8, 8, 1008, 284, 40); g.fill();
    g.strokeStyle = '#ff4fa3'; g.lineWidth = 14; g.shadowColor = '#ff4fa3'; g.shadowBlur = 30; g.beginPath(); g.roundRect(22, 22, 980, 256, 32); g.stroke();
    g.fillStyle = '#ffd1ea'; g.shadowBlur = 40; g.font = '900 120px Inter'; g.textAlign = 'center'; g.textBaseline = 'middle';
    const tw = g.measureText('₹0 BALANCE CLUB').width; g.font = `900 ${Math.floor(120 * Math.min(1, 900 / tw))}px Inter`; g.fillText('₹0 BALANCE CLUB', 512, 156);
  });
  const signMat = new THREE.MeshBasicMaterial({map: signTex, transparent: true, toneMapped: false});
  const sign = new THREE.Mesh(new THREE.PlaneGeometry(4.6, 1.35), signMat); sign.position.set(-2.0, 4.9, -3.4); sign.scale.setScalar(.7); scene.add(sign);
  const board = new THREE.Group();
  const boardTex = canvasTex(512, 380, g => {
    g.fillStyle = '#0f6b45'; g.beginPath(); g.roundRect(0, 0, 512, 380, 30); g.fill();
    g.strokeStyle = '#F2C94C'; g.lineWidth = 12; g.beginPath(); g.roundRect(14, 14, 484, 352, 22); g.stroke();
    g.fillStyle = '#fff'; g.textAlign = 'center'; g.font = '900 64px Inter'; g.fillText('BUFFER', 256, 120); g.fillText('CLUB', 256, 196);
    g.fillStyle = '#FFC83D'; g.font = '800 52px Inter'; g.fillText('MEMBERS: 1', 256, 300);
  });
  const bp = new THREE.Mesh(new THREE.BoxGeometry(1.5, 1.12, .08), [T.gemDark, T.gemDark, T.gemDark, T.gemDark, new THREE.MeshStandardMaterial({map: boardTex, roughness: .6}), T.gemDark]);
  bp.position.y = 1.05; board.add(bp);
  const leg = new THREE.Mesh(new THREE.BoxGeometry(.1, .6, .1), T.goldRim); leg.position.y = .25; board.add(leg);
  board.position.set(4.0, 0, -1.6); board.rotation.y = -.35; shadowed(board); scene.add(board);

  // the surprise bill (a giant invoice that slams down between them)
  const billTex = canvasTex(600, 800, g => {
    g.fillStyle = '#ffffff'; g.fillRect(0, 0, 600, 800);
    g.fillStyle = '#E5463E'; g.fillRect(0, 0, 600, 170);
    g.fillStyle = '#fff'; g.textAlign = 'center'; g.font = '900 66px Inter'; g.fillText('SURPRISE', 300, 80); g.fillText('BILL', 300, 150);
    g.fillStyle = '#333'; g.font = '700 50px Inter'; g.fillText('Laptop repair', 300, 290);
    g.strokeStyle = '#ccc'; g.lineWidth = 4; for (const y of [340, 600]) { g.beginPath(); g.moveTo(50, y); g.lineTo(550, y); g.stroke(); }
    g.fillStyle = '#111'; g.font = '900 128px Inter'; g.fillText(fmt(BILL, '₹'), 300, 500);
    g.fillStyle = '#E5463E'; g.font = '800 50px Inter'; g.fillText('DUE: TODAY', 300, 700);
    for (let x = 0; x < 600; x += 40) { g.fillStyle = '#ddd'; g.beginPath(); g.moveTo(x, 800); g.lineTo(x + 20, 780); g.lineTo(x + 40, 800); g.fill(); }
  });
  // the same bill lands in front of each of them
  const billGeo = new THREE.BoxGeometry(1.4, 1.87, .06), billMats = [T.white, T.white, T.white, T.white, new THREE.MeshStandardMaterial({map: billTex, roughness: .7}), T.white];
  const bills = [-1, 1].map(() => { const b = new THREE.Mesh(billGeo, billMats); shadowed(b); scene.add(b); return b; });
  const BILLX = [-.76, .76], BILLZ = 1.3, BILLY = .98, BILLA = BILLX[1];

  // ---------------- HUD
  const h = hud();
  const hook = h.slam({top: 300, size: 190});
  const endHead = h.slam({top: 300, size: 112, color: '#ffffff'});
  const reveal = h.slam({top: 250, size: 140});
  const duo = h.duo({top: 210});
  const tagV = h.tag(), tagA = h.tag(), paid = h.tag();
  const bubCrowd = h.bubble(), bubV = h.bubble(), crowdBub = h.root.querySelectorAll('.bub')[0];
  const disc = h.disclaimer(`Example numbers: ${fmt(SAVE, '₹')} a month, plain saving, no returns.`, {top: 1478});
  const caps = h.captions([
    [2.7, 5.0, 'Same salary. Two clubs.', {hl: ['clubs.']}],
    [5.15, 7.4, "Vikram's club: spend it all.", {red: ['all.']}],
    [7.4, 9.4, `Anaya's club: ${fmt(SAVE, '₹')} saved first.`, {hl: [fmt(SAVE, '₹')]}],
    [9.4, 11.25, `${MONTHS} months later…`, {green: ['later…']}],
    [11.45, 13.7, 'Then… the laptop dies.', {red: ['dies.']}],
    [13.75, 15.5, "Who's still smiling?", {hl: ['smiling?']}],
    [15.6, 17.4, 'Anaya? Pays it. Calmly.', {green: ['Calmly.']}],
  ], {top: 1290});
  const mkPill = (top, bg, color, size) => { const b = el('div', '', h.root); b.style.cssText = `position:absolute;left:50%;top:${top}px;white-space:nowrap;font:900 ${size}px Inter;padding:16px 40px;border-radius:60px;background:${bg};color:${color};box-shadow:0 12px 30px rgba(0,0,0,.3)`; return b; };
  const guessPill = mkPill(1385, '#ffffff', '#111', 44);
  const ctaPill = mkPill(1250, '#FFC83D', '#1b1406', 50);
  const follow = el('div', '', h.root); follow.style.cssText = 'position:absolute;left:80px;right:80px;top:1380px;text-align:center;font:800 42px Inter;color:#fff;text-shadow:0 4px 14px rgba(0,0,0,.5)';
  guessPill.textContent = 'Comment your guess'; ctaPill.textContent = 'Comment ZERO or BUFFER'; follow.textContent = 'Follow RXT for better financial health';
  const popEl = (e, lt) => { e.style.display = lt < 0 ? 'none' : ''; if (lt < 0) return; const k = spring(lt, {damping: 10, stiffness: 260});
    e.style.opacity = Math.min(1, lt * 6); e.style.transform = `translateX(-50%) scale(${k})`; };
  const popFollow = lt => { follow.style.display = lt < 0 ? 'none' : ''; if (lt < 0) return; follow.style.opacity = Math.min(1, lt * 4); follow.style.transform = `translateY(${(1 - ease(cl(lt, 0, .35))) * 30}px)`; };

  // ---------------- story clocks
  const monthAt = t => t < S.months[0] + .3 ? 0 : 1 + eio(cl(t, S.months[0] + .3, 9.4)) * (MONTHS - 1);   // float, 1..30
  const PAY0 = 15.7, PAYSTEP = .1;   // coin i leaves at PAY0 + i*PAYSTEP, lands .45 s later
  const coinsLeft = t => t < PAY0 ? MONTHS : MONTHS - Math.min(PAID_COINS, Math.max(0, Math.floor((t - PAY0) / PAYSTEP) + 1));
  const paidAt = PAY0 + (PAID_COINS - 1) * PAYSTEP + .45;   // the last coin hits the bill

  const events = [
    {t: 0, kind: 'boom'}, {t: .05, kind: 'clink', gain: .6}, {t: .82, kind: 'whoosh', gain: .5}, {t: .9, kind: 'impact'}, {t: .95, kind: 'boing', gain: .6},
    {t: 1.72, kind: 'whoosh', gain: .5}, {t: 1.8, kind: 'impact'}, {t: 1.85, kind: 'cash', gain: .7},
    {t: 2.75, kind: 'pop'}, {t: 3.3, kind: 'pop'}, {t: 3.9, kind: 'pop', gain: .6},
    {t: 4.9, kind: 'whoosh'}, {t: 5.05, kind: 'scratch', gain: .5}, {t: 6.0, kind: 'pop', gain: .7},
    ...[5.6, 6.2, 6.8, 7.4, 7.9, 8.4, 8.8, 9.1].map(t => ({t, kind: 'clink', gain: .55})),
    {t: 9.4, kind: 'ding'}, {t: 9.45, kind: 'cash', gain: .7},
    {t: 10.8, kind: 'riser', len: .4}, {t: 11.2, kind: 'whoosh'}, {t: 11.55, kind: 'boom'}, {t: 11.6, kind: 'buzz', gain: .7}, {t: 12.4, kind: 'whoosh', gain: .6}, {t: 12.6, kind: 'sad', gain: .6},
    {t: 13.7, kind: 'tick'}, {t: 13.75, kind: 'riser', len: 1.7}, {t: 14.2, kind: 'tick'}, {t: 14.7, kind: 'tick'}, {t: 15.2, kind: 'tick'},
    {t: 15.5, kind: 'reveal'},
    ...Array.from({length: PAID_COINS}, (_, i) => ({t: PAY0 + i * PAYSTEP + .45, kind: 'clink', gain: .5})),
    {t: paidAt + .05, kind: 'thunk'}, {t: paidAt + .1, kind: 'cash'},
    {t: 17.4, kind: 'pop'}, {t: 17.45, kind: 'sad', gain: .5},
    {t: 18.7, kind: 'whoosh'}, {t: 18.9, kind: 'impact', gain: .6}, {t: 19.6, kind: 'pop'}, {t: 20.3, kind: 'ding', gain: .6}, {t: 21.0, kind: 'boing', gain: .5},
  ];

  function frame(t) {
    const m = monthAt(t), whole = Math.floor(m + 1e-6);
    const town_ = t >= S.months[0] && t < S.end[0];
    const whipX = whipCuts(t, cuts);

    // ---------- sky
    if (t < S.months[0]) sky('studio');
    else if (t < S.reveal[0]) sky('night', {from: 'studio', mix: cl(t, S.months[0], S.months[0] + .2)});
    else if (t < S.end[0]) sky('dusk', {from: 'night', mix: cl(t, S.reveal[0], S.reveal[0] + .5)});
    else sky('studio', {from: 'dusk', mix: cl(t, S.end[0], S.end[0] + .2)});
    town.g.visible = town_; sign.visible = town_; board.visible = town_;
    const partying = t < S.bill[0] + .3;
    town.at(t, {party: partying ? 1 : 0, lights: partying ? 1 : t < S.reveal[0] ? .35 : .8, stars: t < S.reveal[0] ? 1 : 0});
    signMat.opacity = partying ? .85 + .15 * Math.sin(t * 20) : t < S.reveal[0] ? (Math.sin(t * 31) > .6 ? .9 : .25) : .5;
    crowd.forEach((p, i) => { p.g.visible = town_; p.at(t, {dance: partying ? 1 : 0, look: partying ? 0 : (i < 3 ? .5 : -.3)}); });
    gems.g.visible = !town_ || t >= S.reveal[0]; gems.at(t);

    // ---------- tower and coins
    let level = 0;
    // one coin per month pops in under her feet (whole coins only, so nothing falls across her face)
    if (in_(t, S.months)) level = whole;
    else if (t >= S.bill[0]) level = coinsLeft(t);
    const top = tower.at(level);
    tower.g.visible = t >= S.months[0];
    payCoins.forEach((c, i) => {
      const t0 = PAY0 + i * PAYSTEP, p = cl(t, t0, t0 + .45);
      c.visible = t >= t0 && t < S.end[0];
      if (!c.visible) return;
      const from = V(AX, tower.h * (MONTHS - 1 - i) + tower.h / 2, 0), to = V(BILLA + (i % 2 - .5) * .7, .05 + Math.floor(i / 2) * .09, BILLZ + .7);
      if (p < 1) { c.position.lerpVectors(from, to, ease(p)); c.position.y += Math.sin(p * Math.PI) * 2.5; c.rotation.set(p * 9, 0, p * 6); }
      else { c.position.copy(to); c.rotation.set(0, i, 0); }
      c.scale.set(.42, .45, .42);
    });

    // hook fountain
    fount.forEach(f => { const dt = t - f.d; f.c.visible = dt > 0 && t < S.months[0];
      if (!f.c.visible) return; const y = f.vy * dt - 7 * dt * dt;
      f.c.position.set(f.vx * dt * .55, Math.max(.08, y), f.z); f.c.rotation.set(dt * f.w, f.w, dt * f.w * .6); });

    // ---------- characters
    // short drops that start below the hook text (they pop in mid-air, then land with a ring)
    const lv = land(t - .55, {height: 1.6}), la = land(t - 1.45, {height: 1.6});
    vik.g.scale.setScalar(SC * (.35 + .65 * ease(cl(t, .55, .7))));
    ana.g.scale.setScalar(SC * (.35 + .65 * ease(cl(t, 1.45, 1.6))));
    const hookish = t < S.months[0];
    vik.g.position.set(VX, FEET + (t < 2.6 ? lv.y : 0), 0);
    const hop = in_(t, S.months) && whole >= 1 && whole < MONTHS ? Math.sin(Math.min(1, (m - whole) * 2.5) * Math.PI) * .25 : 0;
    ana.g.position.set(AX, (hookish ? 0 : top) + FEET + (t < 2.6 ? la.y : 0) + hop, 0);
    vik.g.visible = t >= .55; ana.g.visible = t >= 1.45;
    shockV.at(t, .9, [VX, 0]); shockA.at(t, 1.8, [AX, 0]);

    // bill drop
    const lb = land(t - 11.2, {height: 12, fall: .35});
    bills.forEach((b, i) => { const s = i ? -1 : 1;
      b.visible = t >= 11.2 && t < S.end[0];
      b.position.set(BILLX[i], BILLY + lb.y, BILLZ); b.rotation.set(-.08, s * .18, (t < 11.55 ? (1 - cl(t, 11.2, 11.55)) * .6 : Math.sin((t - 11.55) * 20) * .05 * Math.exp(-(t - 11.55) * 4)) * s);
      b.scale.set(1 + lb.squash * .3, 1 - lb.squash * .3, 1); });
    shockB.at(t, 11.55, [0, BILLZ], {size: 6, dur: .6});

    let vm = 'happy', am = 'happy', vl = [0, 0], al = [0, 0], vp = {}, ap = {}, shadesP = 0;
    if (t < S.hook[1]) { vm = t < 1.6 ? 'grin' : 'happy'; am = 'happy'; vl = t < 1.8 ? [0, 1] : [1, 0]; al = [-1, 0]; vp = {squash: lv.squash, cheer: t > 1.2 && t < 1.8 ? .6 : 0}; ap = {squash: la.squash}; }
    else if (in_(t, S.intro)) { vm = 'grin'; am = 'determined'; vl = [0, 0]; al = [0, 0]; vp = {cheer: t > 2.8 && t < 3.6 ? 1 : 0, wave: t > 3.8 ? 1 : 0}; ap = {hold: 1, lean: -.1}; }
    else if (in_(t, S.months)) {
      vm = t < 9.4 ? 'grin' : 'happy'; vp = {cheer: 1}; vl = [-1, 0];
      am = t < 7.4 ? 'determined' : t < 9.4 ? 'happy' : 'smug'; al = t < 9.4 ? [0, -1] : [0, 0]; ap = {hold: 1};
      if (t > 9.4) ap = {cheer: t < 10.3 ? 1 : 0, hold: t >= 10.3 ? 1 : 0};
    } else if (in_(t, S.bill)) { vm = t < 11.55 ? 'grin' : 'shocked'; am = t < 11.55 ? 'smug' : 'shocked'; vl = [1, 1]; al = [-1, 1]; vp = {squash: t > 11.55 && t < 11.9 ? .15 : 0}; ap = {squash: t > 11.55 && t < 11.9 ? .15 : 0}; }
    else if (in_(t, S.guess)) { vm = 'worried'; am = t < 14.6 ? 'worried' : 'determined'; vl = [1, 1]; al = t < 14.6 ? [-1, 1] : [0, 0]; }
    else if (in_(t, S.reveal)) {
      am = t < paidAt ? 'determined' : 'grin'; al = t < paidAt ? [-1, 1] : [0, 0]; ap = {point: t < paidAt ? 1 : 0, cheer: t >= paidAt ? 1 : 0}; shadesP = cl(t, paidAt + .1, paidAt + .5);
      vm = t < paidAt ? 'shocked' : 'sad'; vl = [1, 0]; vp = {wave: t > 17.4 ? .6 : 0};
    } else { am = t < 20.8 ? 'smug' : 'wink'; al = [0, 0]; shadesP = 1; ap = {wave: t > 21.0 ? 1 : 0}; vm = 'worried'; vl = [1, 1]; vp = {}; }
    if (t > 12.5 && t < S.guess[0]) { vm = 'worried'; vp = {lean: Math.sin(t * 40) * .12, bob: 0}; }   // trembling
    vik.set(vm, t, {look: vl}).pose(t, vp);
    ana.set(am, t, {look: al}).pose(t, {...ap, shades: shadesP});

    // ---------- confetti
    mini.at(t, t >= 9.4 && t < 11 ? 9.4 : 99, {center: [AX, top - .5, 0], spread: 2.2, height: 4.5});
    party.at(t, t >= paidAt && t < S.end[0] ? paidAt : 99, {center: [AX - .8, .5, 0], spread: 4.5, height: 7.5});
    if (t >= S.end[0]) party.g.visible = false;

    // ---------- camera
    // two-shot framing: ground at ~y 1270 px (above the captions), Anaya's head below the counters (~560 px)
    const twoShot = (ytop, {x = 0, minD = 20.5, push = 0} = {}) => {
      const D = Math.max(minD, ytop / .2546) - push, cy = .111 * D;
      aim([whipX + x + Math.sin(t * .5) * .3, cy + .5, D], [x * .5, cy + .05, 0]);
    };
    const headTop = lv => lv * tower.h + FEET + 1.5;
    let pr = 0;
    if (t < S.intro[1]) {
      twoShot(headTop(0), {minD: 21.5, push: ease(cl(t, 0, 5)) * 1.2});
      for (const hh of [0, .9, 1.8]) { const d = t - hh; if (d >= 0 && d < .6) pr = Math.max(pr, Math.exp(-d * 7)); }
      cam.fov -= pr * 4;
      rays.g.position.set(0, 3, -9); rays.g.lookAt(cam.position); rays.at(t * 2, .14 * (1 + pr));
    } else if (in_(t, S.months)) {
      twoShot(headTop(level), {x: lerp(0, .4, eio(cl(t, 7.2, 8.2))), minD: 22}); rays.at(t, 0);
    } else if (in_(t, S.bill)) {
      // after the slam, a snap dolly onto Vikram's panic
      const q = eio(cl(t, 12.5, 12.9));
      twoShot(headTop(MONTHS), {push: eio(cl(t, 11.6, 12.5)) * 1 + q * 2.2 + cl(t, 12.9, 13.7) * .5, x: -q * 1.1});
      const d = t - 11.55; if (d >= 0 && d < .6) pr = Math.exp(-d * 7); cam.fov -= pr * 5; rays.at(t, 0);
    } else if (in_(t, S.guess)) {
      // the freeze: a slow dolly in towards the two bills, slight dutch angle
      const q = eio(cl(t, 13.7, 15.5)), D = 26.5 - q * 5.5, cy = .111 * D;
      aim([.5 + Math.sin(t * 1.1) * .3, cy + .5, D], [.4, cy + .05, 0]); cam.rotateZ(.02 + Math.sin(t * .9) * .01); rays.at(t, 0);
    } else if (in_(t, S.reveal)) {
      twoShot(headTop(MONTHS), {push: 5 - eio(cl(t, 15.5, 16.4)) * 5});
      const d = t - paidAt; if (d >= 0 && d < .6) pr = Math.exp(-d * 7); cam.fov -= pr * 4;
      rays.g.position.set(AX, top + 3, -6); rays.g.lookAt(cam.position); rays.at(t, t > paidAt ? .16 : 0);
    } else {
      // close on Anaya: body centre ~850 px, headline above, CTA below
      const p = ease(cl(t, 18.8, 19.6)), D = lerp(21, 17, p) - cl(t, 19.6, 22) * .8, yc = top + FEET;
      const cy = yc - .115 * D * .3443;
      aim([whipX + AX + Math.sin(t * .7) * .25, cy + .3, D], [AX, cy, 0]);
      rays.g.position.set(AX, yc, -6); rays.g.lookAt(cam.position); rays.at(t, .2);
    }

    // ---------- HUD
    hook.at(t < S.hook[1] ? t + .2 : -1, `${fmt(BILL, '₹')}<small>surprise bill. Who's still smiling?</small>`, {out: S.hook[1] + .2});
    if (t < .12) flash(.3 * (1 - t / .12));
    for (const hh of [0, .9, 1.8]) { const d = t - hh; if (d >= 0 && d < .3) shake((hh ? .4 : .3) * (1 - d / .3)); }
    tagV.at(in_(t, S.intro) ? t - 2.95 : -1, '₹0 BALANCE CLUB', V(VX + .2, FEET + 2.0, 0), {bg: '#FF4D4D', rot: -7, size: 38});
    tagA.at(in_(t, S.intro) ? t - 3.5 : -1, '6-MONTH BUFFER CLUB', V(AX - .5, FEET + 2.9, 0), {bg: '#1f9e63', rot: 5, size: 38});

    const showDuo = t >= S.months[0] && t < S.end[0] && !in_(t, S.guess);
    const coins = t < S.bill[0] ? whole : coinsLeft(t), buffer = coins * SAVE;
    const full = t >= 9.4, monthsCovered = Math.floor(buffer / COSTS);
    // the duo hands over to the big "₹1,20,000 still in her buffer" slam when the bill is paid
    duo.at(showDuo && t < paidAt ? t - S.months[0] : -1, [
      {name: 'Vikram', value: '₹0', sub: 'salary in, salary out', pill: '₹0 CLUB', pillColor: '#FF5A5A', color: '#ffffff'},
      {name: 'Anaya', value: fmt(buffer, '₹'), sub: `${fmt(SAVE, '₹')} a month`, pill: full ? `${monthsCovered} MONTHS COVERED` : 'BUFFER CLUB', pillColor: '#1f9e63'},
    ], {label: t < S.bill[0] ? `MONTH ${Math.max(1, whole)}` : `SURPRISE BILL: ${fmt(BILL, '₹')}`});
    caps.at(t);
    disc.at(t >= S.months[0] && t < S.end[0]);
    bubCrowd.at(t > 5.9 && t < 7.3 ? t - 5.9 : -1, 'one more round!', V(-4.3, 3.4, -2.2));
    if (crowdBub.style.display !== 'none') crowdBub.style.left = Math.max(parseFloat(crowdBub.style.left), 70 + crowdBub.offsetWidth / 2) + 'px';
    reveal.at(t >= paidAt && t < S.end[0] ? t - paidAt : -1, `${fmt(LEFT, '₹')}<small>still in her buffer</small>`);
    bubV.at(t > 17.4 && t < S.end[0] ? t - 17.4 : -1, `bro… lend me ${fmt(BILL / 1000, '₹')}k?`, V(VX + .9, FEET + 1.9, 0));
    paid.at(t >= paidAt && t < S.end[0] ? t - paidAt : -1, 'PAID', V(BILLA, BILLY + .2, BILLZ + .1), {bg: '#1f9e63', rot: -14, size: 80});
    popEl(guessPill, in_(t, S.guess) ? t - 14.1 : -1);
    endHead.at(t >= S.end[0] ? t - S.end[0] + .05 : -1, 'Which club<br>are <span style="color:#FFC83D">you</span> in?');
    popEl(ctaPill, t >= 19.6 ? t - 19.6 : -1);
    popFollow(t >= 20.3 ? t - 20.3 : -1);

    if (Math.abs(t - 11.55) < .04) flash(.25);
    const ds = t - 11.55; if (ds >= 0 && ds < .4) shake(.7 * (1 - ds / .4));
    const dp = t - paidAt; if (dp >= 0 && dp < .3) shake(.5 * (1 - dp / .3));
    if (t >= 18.8 && t < 18.88) flash(.3);
  }
  return {duration, bpm: 120, music: {style: 'bounce'}, cover: 17.0, cuts, events, frame};
}
