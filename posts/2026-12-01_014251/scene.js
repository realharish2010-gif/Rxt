// "Your savings need a BODYGUARD." Insurance basics as a 3-step how-to.
// Kabir (gold coin buddy) has stacked ₹3 lakh. A surprise ₹2 lakh hospital bill slams his tower flat.
// VHS rewind: redo it with a bodyguard (silver buddy, "INSURANCE") hired the right way:
// 1) know your cover amount, 2) check the waiting period, 3) know your share (co-pay).
// Payoff: the same bill bounces off the shield; Kabir only pays the co-pay.
// Plain example maths in code, no returns.
export default async function (kit) {
  const {THREE, scene, cam, flash, shake, fmt, cl, ease, eio, canvasTex} = kit;
  const world = await import('/reel3d/world.js');
  const {Buddy, Tower, Confetti, Gems, Rays, Shock, land, HookFX, sky, aim, whipCuts, hud, spring, tcoin} = world;
  kit.post({bloom: .22, threshold: .95, radius: .4});

  // ---------------- the money (all computed)
  const COIN = 10000;                 // one coin in the tower = ₹10,000
  const SAVED = 300000;               // Kabir's savings
  const BILL = 200000;                // the surprise bill
  const COVER = 500000;               // example cover amount (sum insured)
  const COPAY = .10;                  // example co-pay
  const YOU_PAY = BILL * COPAY;       // ₹20,000
  const LEFT_NO = SAVED - BILL;       // ₹1,00,000
  const LEFT_YES = SAVED - YOU_PAY;   // ₹2,80,000
  const DIFF = LEFT_YES - LEFT_NO;    // ₹1,80,000
  const N0 = SAVED / COIN, N_NO = LEFT_NO / COIN, N_YES = LEFT_YES / COIN;
  const lakh = v => `₹${v / 100000} lakh`;
  if (BILL > COVER) throw new Error('bill must be within cover for this story');

  const S = {hook: [0, 2], wo: [2, 5.6], rw: [5.6, 6.6], s1: [6.6, 9.2], s2: [9.2, 11.8], s3: [11.8, 14.4], pay: [14.4, 17], end: [17, 20]};
  const duration = 20, cuts = [2, 6.6, 9.2, 11.8, 14.4, 17];
  const in_ = (t, [a, b]) => t >= a && t < b;
  const lerp = (a, b, p) => a + (b - a) * p;
  const L3 = (a, b, p) => a.map((v, i) => lerp(v, b[i], p));

  // ---------------- cast and set
  const SC = 1.0, FEET = 1.45 * SC, HX = -2.2, BX = 2.2;
  const hero = new Buddy({metal: 'gold', shades: true, coin: true, scale: SC, seed: 1});
  const guard = new Buddy({metal: 'silver', shades: true, scale: SC * 1.06, seed: 2});
  scene.add(hero.g, guard.g);
  const tower = new Tower({max: N0, r: .9, h: .12}); scene.add(tower.g);
  const gems = new Gems({n: 26}); scene.add(gems.g);
  const rays = new Rays({color: '#fff3c4'}); scene.add(rays.g);
  const party = new Confetti({n: 140, seed: 8}); scene.add(party.g);
  const hype = new HookFX({hits: [0, .4, .8, 1.25]});
  const shockG = new Shock(), shockB = new Shock({color: 0xffd36b}); scene.add(shockG.g, shockB.g);

  // the shield dome (low-poly force field)
  const R = 4.3;
  const domeGeo = new THREE.SphereGeometry(R, 14, 7, 0, Math.PI * 2, 0, Math.PI / 2);
  const domeMat = new THREE.MeshStandardMaterial({color: 0x2fd08a, emissive: 0x0e5c3a, emissiveIntensity: .2, transparent: true, opacity: .08, flatShading: true, depthWrite: false, side: THREE.DoubleSide});
  const edgeMat = new THREE.LineBasicMaterial({color: 0xb8ffe0, transparent: true, opacity: .55});
  const dome = new THREE.Group(); dome.add(new THREE.Mesh(domeGeo, domeMat), new THREE.LineSegments(new THREE.EdgesGeometry(domeGeo), edgeMat));
  scene.add(dome);

  // the bill: a big paper card
  const billTex = canvasTex(512, 640, g => {
    g.fillStyle = '#fffdf6'; g.fillRect(0, 0, 512, 640);
    g.fillStyle = '#E5463E'; g.fillRect(0, 0, 512, 150);
    g.fillStyle = '#fff'; g.textAlign = 'center'; g.font = '400 58px "Archivo Black"'; g.fillText('HOSPITAL', 256, 72); g.fillText('BILL', 256, 132);
    g.fillStyle = '#9aa0a6'; g.font = '800 34px Inter'; g.fillText('AMOUNT', 256, 230);
    g.fillStyle = '#17181c'; g.font = '900 104px Inter'; g.fillText(fmt(BILL, '₹'), 256, 340);
    g.fillStyle = '#d9dde2'; for (let i = 0; i < 4; i++) g.fillRect(60, 410 + i * 44, 392 - (i % 2) * 120, 16);
    g.save(); g.translate(360, 560); g.rotate(-.2); g.strokeStyle = '#E5463E'; g.lineWidth = 8; g.strokeRect(-90, -40, 180, 80);
    g.fillStyle = '#E5463E'; g.font = '400 48px "Archivo Black"'; g.fillText('DUE', 0, 18); g.restore();
  });
  const paper = new THREE.MeshStandardMaterial({color: 0xf1ece0, roughness: .8});
  const billMesh = new THREE.Mesh(new THREE.BoxGeometry(2.2, 2.75, .22), [paper, paper, paper, paper, new THREE.MeshStandardMaterial({map: billTex, roughness: .7}), paper]);
  billMesh.castShadow = true; const bill = new THREE.Group(); bill.add(billMesh); scene.add(bill);

  // coins sprayed out of the tower when the bill lands
  const SPRAY = 18, spray = [];
  for (let i = 0; i < SPRAY; i++) {
    const c = tcoin(.8); scene.add(c); const a = (i / SPRAY) * Math.PI * 2 + kit.rnd() * .3;
    spray.push({c, x0: Math.cos(a) * .6, y0: 1.0 + kit.rnd() * 2.4, z0: Math.sin(a) * .4, vx: Math.cos(a) * (2.5 + kit.rnd() * 3), vy: 3 + kit.rnd() * 4, vz: Math.abs(Math.sin(a)) * 2 + 1, w: 5 + kit.rnd() * 8});
  }
  // the clock for the waiting period
  const clockTex = canvasTex(512, 512, g => {
    g.fillStyle = '#E5463E'; g.beginPath(); g.arc(256, 256, 256, 0, 7); g.fill();
    g.fillStyle = '#fffdf6'; g.beginPath(); g.arc(256, 256, 222, 0, 7); g.fill();
    g.fillStyle = '#17181c'; for (let i = 0; i < 12; i++) { const a = i / 12 * Math.PI * 2; g.beginPath(); g.arc(256 + Math.cos(a) * 185, 256 + Math.sin(a) * 185, i % 3 ? 9 : 16, 0, 7); g.fill(); }
  });
  clockTex.center.set(.5, .5); clockTex.rotation = Math.PI / 2;
  const clock = new THREE.Group();
  const clockFace = new THREE.Mesh(new THREE.CylinderGeometry(1.25, 1.25, .25, 40), [new THREE.MeshStandardMaterial({color: 0xb8322c}), new THREE.MeshStandardMaterial({map: clockTex}), new THREE.MeshStandardMaterial({color: 0xb8322c})]);
  clockFace.rotation.x = Math.PI / 2; clock.add(clockFace);
  const handMat = new THREE.MeshStandardMaterial({color: 0x17181c});
  const handL = new THREE.Group(), handS = new THREE.Group();
  const hl = new THREE.Mesh(new THREE.BoxGeometry(.09, .95, .05), handMat); hl.position.y = .42; handL.add(hl);
  const hs = new THREE.Mesh(new THREE.BoxGeometry(.13, .6, .05), handMat); hs.position.y = .26; handS.add(hs);
  handL.position.z = handS.position.z = .15; clock.add(handL, handS);
  for (const x of [-.75, .75]) { const b = new THREE.Mesh(new THREE.SphereGeometry(.35, 12, 8, 0, Math.PI * 2, 0, Math.PI / 2), new THREE.MeshStandardMaterial({color: 0xF2B532, metalness: .3, roughness: .4})); b.position.set(x, 1.12, 0); b.rotation.z = x > 0 ? -.5 : .5; clock.add(b); }
  scene.add(clock); world.T && clock.traverse(o => { if (o.isMesh) o.castShadow = true; });

  // the co-pay split: 10 coins pay the bill, 9 from the bodyguard, 1 from Kabir
  const split = Array.from({length: 10}, (_, i) => { const c = tcoin(.42, i === 9 ? 'gold' : 'silver'); scene.add(c); return c; });

  // ---------------- HUD
  const h = hud();
  const css = document.createElement('style');
  css.textContent = `.wh .stp{display:block;width:max-content;margin:0 auto 16px;font:900 38px 'Inter';letter-spacing:5px;background:#FFC83D;color:#1b1406;padding:10px 28px;border-radius:40px;text-shadow:none}
  .wh .gd{color:#FFC83D} .wh .gr{color:#5CFFB0}
  .wh .cap2{font-size:64px} .wh .cap2 .w{margin:0 .1em}
  .wh .cnt .s{text-shadow:0 2px 8px rgba(0,0,0,.6);font-weight:800}
  .wh .slam small.k{font:900 62px/1.1 'Inter';margin:0 0 8px}`;
  document.head.appendChild(css);
  const hookSlam = h.slam({top: 250, size: 118});
  const stepSlam = h.slam({top: 200, size: 100, color: '#ffffff'});
  const endQ = h.slam({top: 240, size: 92, color: '#ffffff'});
  const cta = h.slam({top: 560, size: 50, color: '#1b1406'});
  cta.el.style.cssText += ';left:200px;right:200px;background:#FFC83D;border-radius:50px;padding:18px 0;font-family:Inter;font-weight:900;letter-spacing:0';
  const counter = h.counter({top: 200});
  const tagIns = h.tag(), tagCover = h.tag(), tagUs = h.tag(), tagYou = h.tag(), tagNo = h.tag(), tagPaid = h.tag();
  const zz = h.zzz(), bub = h.bubble();
  const rw = h.rewind('◀◀ REDO. WITH COVER.'); h.root.querySelector('.rw').style.top = '640px';
  const disc = h.disclaimer('Example numbers. Premiums not shown. Policies differ: read yours.', {top: 1478});
  const caps = h.captions([
    [2.15, 3.4, `Kabir saved ${lakh(SAVED)}.`, {hl: [`₹${SAVED / 100000}`]}],
    [3.4, 4.7, `Then: ${lakh(BILL)} hospital bill.`, {red: [`₹${BILL / 100000}`, 'bill.']}],
    [4.7, 5.6, 'No cover? Savings pay it all.', {red: ['all.']}],
    [5.65, 6.6, 'Redo it. Hire the bodyguard.', {hl: ['bodyguard.']}],
    [6.7, 7.95, 'Cover = max it pays a year.', {hl: ['Cover']}],
    [7.95, 9.2, `Bill ${lakh(BILL)}. Cover ${lakh(COVER)}.`, {green: [`₹${COVER / 100000}`]}],
    [9.3, 10.55, 'Some cover starts only after a wait.', {hl: ['wait.']}],
    [10.55, 11.8, 'Read it BEFORE you need it.', {hl: ['BEFORE']}],
    [11.9, 13.15, `${COPAY * 100}% co-pay? You pay ${COPAY * 100}%.`, {hl: [`${COPAY * 100}%.`]}],
    [13.15, 14.4, `On ${lakh(BILL)}, that's ${fmt(YOU_PAY, '₹')}.`, {hl: [fmt(YOU_PAY, '₹') + '.']}],
    [14.45, 15.05, 'Same bill again…', {red: ['bill']}],
    [15.05, 17, `Kept ${fmt(DIFF, '₹')} more.`, {green: [fmt(DIFF, '₹')]}],
    [17.1, 20, 'Follow RXT for better financial health', {hl: ['RXT']}],
  ], {top: 1330});

  // ---------------- the "without cover" timeline, replayable backwards for the rewind
  const woT = t => t < 5.6 ? t : t < 6.45 ? 5.6 - (t - 5.6) * 2.6 : 3.0;
  const T_LAND = 3.9;
  const levelWO = tt => tt < 3.0 ? lerp(N0 * .55, N0, cl(tt, 2.1, 3.0)) : tt < T_LAND ? N0 :lerp(N0, N_NO, ease(cl(tt, T_LAND, T_LAND + .6)));

  const events = [
    ...hype.events(), {t: .4, kind: 'thunk'}, {t: .8, kind: 'pop'}, {t: 1.25, kind: 'ding'}, {t: 1.9, kind: 'whoosh'},
    ...[2.3, 2.5, 2.7, 2.9].map(t => ({t, kind: 'clink', gain: .5})), {t: 3.0, kind: 'cash', gain: .7}, {t: 7.95, kind: 'pop'}, {t: 8.05, kind: 'boing', gain: .6}, {t: 9.0, kind: 'thunk', gain: .6},{t: 18.1, kind: 'pop'}, {t: 3.0, kind: 'riser', len: .9}, {t: 3.5, kind: 'whoosh'}, {t: T_LAND, kind: 'boom'},
    {t: 4.0, kind: 'clink'}, {t: 4.25, kind: 'clink'}, {t: 4.5, kind: 'clink', gain: .6}, {t: 4.75, kind: 'sad', gain: .8},
    {t: 5.6, kind: 'scratch'}, {t: 5.7, kind: 'riser', len: .8}, {t: 6.5, kind: 'whoosh'},
    {t: 6.9, kind: 'impact'}, {t: 7.15, kind: 'reveal'}, {t: 8.0, kind: 'ding'},
    {t: 9.1, kind: 'whoosh'}, ...[9.4, 9.65, 9.9, 10.15, 10.4].map(t => ({t, kind: 'tick'})), {t: 10.55, kind: 'boing'},
    {t: 11.7, kind: 'whoosh'}, {t: 12.0, kind: 'pop'}, ...[12.6, 12.7, 12.8, 12.9, 13.0].map(t => ({t, kind: 'clink', gain: .5})), {t: 13.2, kind: 'cash'},
    {t: 14.3, kind: 'whoosh'}, {t: 14.4, kind: 'riser', len: .6}, {t: 15.0, kind: 'reveal'}, {t: 15.02, kind: 'boing'}, {t: 15.1, kind: 'impact', gain: .7},
    {t: 15.6, kind: 'pop'}, {t: 16.2, kind: 'cash'},
    {t: 16.9, kind: 'whoosh'}, {t: 17.2, kind: 'pop'}, {t: 17.7, kind: 'pop'}, {t: 19.85, kind: 'whoosh', gain: .5},
  ];

  const V = (x, y, z) => new THREE.Vector3(x, y, z);

  function frame(t) {
    const whipX = whipCuts(t, cuts);
    const hook = in_(t, S.hook), wo = in_(t, S.wo) || in_(t, S.rw), steps = t >= S.s1[0] && t < S.pay[0];
    const pay = in_(t, S.pay), end = t >= S.end[0];

    // ---------- sky
    if (hook) sky('studio');
    else if (wo) sky('dusk', {from: 'studio', mix: cl(t, 2, 2.2)});
    else if (steps) sky('studio', {from: 'dusk', mix: cl(t, 6.6, 6.8)});
    else if (pay) sky('sunset', {from: 'studio', mix: cl(t, 14.4, 14.6)});
    else sky('studio', {from: 'sunset', mix: cl(t, 17, 17.25)});
    gems.g.visible = hook || steps || end; gems.at(t);

    // ---------- tower level
    let level = N0;
    if (wo) { level = levelWO(woT(t)); if (woT(t) < 3.0) level = Math.floor(level); }
    else if (pay) level = lerp(N0, N_YES, ease(cl(t, 15.15, 15.5)));
    else if (end) level = N_YES;
    const top = tower.at(level);

    // ---------- spray coins (without cover + rewind)
    const sd = wo ? woT(t) - T_LAND : -1;
    spray.forEach(q => {
      q.c.visible = sd > 0; if (sd <= 0) return;
      const tl = (q.vy + Math.sqrt(q.vy * q.vy + 2 * 9.8 * (q.y0 - .09))) / 9.8, d = Math.min(sd, tl);
      q.c.position.set(q.x0 + q.vx * d, Math.max(.09, q.y0 + q.vy * d - 4.9 * d * d), q.z0 + q.vz * d);
      q.c.rotation.set(sd < tl ? d * q.w : 0, d * 2, sd < tl ? d * q.w * .6 : 0);
    });

    // ---------- bill
    bill.visible = false; bill.scale.setScalar(1); bill.rotation.set(0, 0, 0);
    if (wo) {
      const tt = woT(t);
      if (tt >= 3.3) { bill.visible = true;
        const rest = top + 1.4, a = ease(cl(tt, 3.3, 3.68)), p = cl(tt, 3.68, T_LAND);
        bill.position.set(0, tt < 3.68 ? lerp(12, 6.2, a) + Math.sin(tt * 14) * .12 : tt < T_LAND ? lerp(6.2, rest, p * p) : rest, .2);
        bill.rotation.z = tt < 3.68 ? Math.sin(tt * 11) * .15 : tt < T_LAND ? (1 - p) * .3 :Math.sin((tt - T_LAND) * 18) * .06 * Math.exp(-(tt - T_LAND) * 4); }
    } else if (in_(t, S.s1) && t > 8.0) {
      // the bill pops in, then drops inside the dome: it fits within the cover
      bill.visible = true; const k = spring(t - 8.0, {damping: 9, stiffness: 260}), d = eio(cl(t, 8.5, 9.05));
      bill.scale.setScalar(.42 * k * (1 - .25 * d)); bill.position.set(-1.5 + d * 1.5, 3.35 - d * .9, 1.6 + d * .6);
      bill.rotation.z = (.25 * Math.sin(t * 5)) * (1 - d);
    } else if (in_(t, S.s3)) {
      bill.visible = true; const k = spring(t - 11.85, {damping: 10, stiffness: 200});
      bill.scale.setScalar(.75 * k); bill.position.set(0, 5.2 + Math.sin(t * 3) * .1, .4); bill.rotation.z = Math.sin(t * 2) * .05;
      if (t > 13.0) { const p = cl(t, 13.0, 13.3); bill.rotation.y = p * Math.PI * 2; }
      if (t > 14.1) bill.scale.setScalar(.75 * (1 - ease(cl(t, 14.1, 14.35))));
    } else if (pay) {
      const rest = R + 1.4;
      if (t >= 14.5) { bill.visible = true;
        if (t < 15.0) { const p = cl(t, 14.5, 15.0); bill.position.set(0, lerp(18, rest, p * p), .2); bill.rotation.z = (1 - p) * -.4; }
        else { const d = t - 15.0; bill.position.set(d * 9, rest + d * 7 - 6 * d * d, .2 + d * 2); bill.rotation.set(d * 3, d * 2, -d * 9); bill.scale.setScalar(Math.max(.01, 1 - d * .5)); bill.visible = d < 1.5; }
      }
    }

    // ---------- dome
    let domeK = 0, domeGlow = 0;
    if (hook) domeK = spring(t - 1.25, {damping: 9, stiffness: 220});
    else if (t >= S.s1[0]) domeK = spring(t - 7.1, {damping: 9, stiffness: 160});
    if (in_(t, S.s1) && t > 7.95) { const d = t - 7.95; domeGlow = Math.exp(-d * 4); domeK *= 1 + .06 * Math.sin(d * 22) * Math.exp(-d * 5); }
    if (pay) { const d = t - 15.0; if (d > 0) { domeGlow = .7 * Math.exp(-d * 3); domeK *= 1 - .08 * Math.sin(d * 25) * Math.exp(-d * 5); } }
    if (hook) domeGlow = Math.max(domeGlow, Math.exp(-Math.max(0, t - 1.25) * 4) * (t > 1.25 ? 1 : 0));
    dome.visible = domeK > .01; dome.scale.set(domeK, domeK, domeK);
    domeMat.opacity = .08 + domeGlow * .22; edgeMat.opacity = .35 + domeGlow * .5; domeMat.emissiveIntensity = .2 + domeGlow * 1.0;
    dome.rotation.y = t * .15;

    // ---------- clock (step 2)
    clock.visible = in_(t, S.s2);
    if (clock.visible) { const k = spring(t - 9.25, {damping: 9, stiffness: 240}); clock.scale.setScalar(k);
      clock.position.set(-.1, 3.15 + Math.sin(t * 2.5) * .1, 1.4); clock.scale.multiplyScalar(.68); clock.rotation.z = Math.sin(t * 22) * .05 * (t < 10.5 ? 1 : 0);
      handL.rotation.z = -t * 9; handS.rotation.z = -t * .75; }

    // ---------- co-pay coins (step 3)
    split.forEach((c, i) => {
      c.visible = in_(t, S.s3) && t > 12.1 && t < 13.15;
      if (!c.visible) return;
      const fromP = i === 9 ? [HX, 3.4, .6] : [BX + (i % 3 - 1) * .5, 3.2 + Math.floor(i / 3) * .4, .6];
      const p = ease(cl(t, 12.35 + i * .06, 12.75 + i * .06));
      const aa = (i / 9 - .5) * 2.2, slot = [Math.sin(aa) * 1.1, 5.2 + Math.cos(aa) * .3 - .3, 1.0];
      const pos = L3(fromP, slot, p); pos[1] += Math.sin(p * Math.PI) * 1.5;
      const k = spring(t - (12.1 + i * .03), {damping: 10, stiffness: 300});
      c.position.set(...pos); c.rotation.set(Math.PI / 2, 0, t * 4 + i); c.scale.setScalar(.42 * k * (1 - cl(t, 13.0, 13.15)));
    });

    // ---------- characters
    let gOn = hook || t >= S.s1[0], gl = {y: 0, squash: 0};
    if (hook) gl = land(t - .1, {height: 9, fall: .3});
    else if (in_(t, S.s1)) gl = land(t - 6.6, {height: 10, fall: .3});
    guard.g.visible = gOn;
    hero.g.position.set(HX, FEET, 0);
    guard.g.position.set(BX, FEET * 1.06 + gl.y, 0);
    shockG.at(t, t < 2 ? .4 : 6.9, [BX, 0]);
    shockB.at(t, pay ? 15.0 : 1.25, [0, 0], {size: 6, dur: .6});

    let hm = 'grin', hlook = [1, 0], hp = {}, hsh = 0, gm = 'determined', glook = [-1, 0], gp = {};
    if (hook) { hm = t < .4 ? 'shocked' : 'grin'; hlook = [1, t < .4 ? 1 : 0]; hp = {cheer: t > 1.25 ? 1 : 0}; gm = t < .8 ? 'determined' : 'smug'; gp = {squash: gl.squash, point: t > .8 ? 1 : 0}; }
    else if (wo) { const tt = woT(t);
      if (t >= 5.6) { hm = 'shocked'; hlook = [0, 1]; }
      else if (tt < 3.4) { hm = 'smug'; hlook = [1, 0]; hp = {hold: 1}; }
      else if (tt < T_LAND) { hm = 'worried'; hlook = [1, 1]; }
      else if (tt < 4.7) { hm = 'shocked'; hlook = [1, 0]; hp = {cheer: .3}; }
      else { hm = 'sad'; hlook = [1, -1]; hp = {bob: .3, lean: .2}; } }
    else if (in_(t, S.s1)) { hm = t < 7.1 ? 'shocked' : t < 8 ? 'happy' : 'grin'; hlook = t < 7.1 ? [1, 0] : [1, 1]; gm = 'determined'; glook = [-1, 1]; gp = {squash: gl.squash, point: t > 7.2 ? 1 : 0}; hp = {cheer: t > 8 ? .7 : 0}; }
    else if (in_(t, S.s2)) { hm = t < 10.55 ? 'sleepy' : t < 11 ? 'shocked' : 'determined'; hlook = t < 10.55 ? [0, 0] : [1, 1]; hp = t < 10.55 ? {bob: .3, lean: .25} : {}; gm = t < 10.55 ? 'bored' : 'smug'; glook = [-1, 1]; gp = {point: 1}; }
    else if (in_(t, S.s3)) { hm = t < 12.6 ? 'determined' : t < 13.2 ? 'worried' : 'happy'; hlook = [1, 1]; gm = 'determined'; glook = [-1, 1]; gp = {cheer: t > 12.3 && t < 13 ? .5 : 0}; hp = {wave: t > 13.2 ? 1 : 0}; }
    else if (pay) { hm = t < 15 ? 'worried' : t < 15.6 ? 'grin' : 'smug'; hlook = t < 15 ? [0, 1] : [1, 0]; hp = {cheer: t > 15 && t < 15.7 ? 1 : 0}; hsh = cl(t, 15.6, 16.0);
      gm = t < 15 ? 'determined' : 'grin'; glook = [-1, 1]; gp = {cheer: t > 15 ? 1 : 0}; }
    else { hm = t > 18.5 && t < 19.2 ? 'wink' : 'smug'; hlook = [1, 0]; hsh = 1; hp = {wave: t > 17.3 && t < 18.4 ? 1 : 0}; gm = 'smug'; glook = [-1, 0]; gp = {point: 1}; }
    hero.set(hm, t, {look: hlook}).pose(t, {...hp, shades: hsh});
    guard.set(gm, t, {look: glook}).pose(t, {...gp, shades: 1});

    // ---------- confetti
    party.at(t, pay && t >= 15.0 ? 15.0 : 99, {center: [0, 2, 0], spread: 6, height: 11});
    if (t >= 17.2) party.g.visible = false;

    // ---------- camera
    const HOOKCAM = [[0, 2.5, 19.5], [0, 1.9, 0]];
    rays.at(t, 0);
    if (hook) { const p = ease(cl(t, 0, 2)); aim([whipX, 2.5, 19.5 - p * 1.2], [0, 1.9, 0]); }
    else if (wo) { const p = eio(cl(t, 2, 5.6)); const sh = in_(t, S.rw) ? Math.sin(t * 40) * .06 : 0;
      const drop = Math.exp(-Math.pow((woT(t) - 3.95) / .5, 2));
      aim([whipX - 3.4 + p * 1.2, 2.2 + sh + drop * .8, 16.5 - p * 1.2 + drop * 3], [-.5, 2.0 + drop * 1.3, 0]); }
    else if (in_(t, S.s1)) { const p = ease(cl(t, 6.6, 8.0)), q = eio(cl(t, 7.95, 9.2)); aim([whipX + 2.4 - p * 2 - q * 1.2, 3.6 - p * .9, 20.5 - p * 1.5 - q * 1.5], [-q * .15, 2.1, 0]); }
    else if (in_(t, S.s2)) { const p = ease(cl(t, 9.2, 11.8)); aim([whipX - .6 + p * .8, 2.7, 18.4 - p * 1.4], [.1, 2.3, 0]); }
    else if (in_(t, S.s3)) { const p = ease(cl(t, 11.8, 14.4)); aim([whipX + 1.2 - p * 1.2, 3.0, 20.5 - p], [0, 2.6, 0]); }
    else if (pay) { const p = eio(cl(t, 14.4, 15.0)), q = eio(cl(t, 15.7, 17)); aim([whipX + lerp(0, -1.2, q), lerp(lerp(3.2, 3.5, p), 2.3, q), lerp(22, 15.5, q)], [lerp(0, -1.3, q), lerp(lerp(3.0, 3.2, p), 1.85, q), 0]);
      rays.g.position.set(0, 4, -8); rays.g.lookAt(cam.position); rays.at(t, t > 15 ? .16 : 0); }
    else { const p = eio(cl(t, 18.6, 19.9)); const orb = Math.sin(cl(t, 17, 18.6) * Math.PI) * 1.6;
      aim(L3([whipX - 1.2 + orb, 2.3, 15.5 - orb * .6], HOOKCAM[0], p), L3([-1.3, 1.85, 0], HOOKCAM[1], p)); }
    hype.at(t, {from: [0, 3, -8], raysAt: [0, 3, -9]});

    // ---------- HUD (pins need this frame's matrices)
    cam.updateProjectionMatrix(); cam.updateMatrixWorld(); scene.updateMatrixWorld();
    hookSlam.at(hook ? t + .25 : -1, `<small class="k">Your savings need a</small>BODYGUARD.`, {out: 2.15});
    tagIns.at(hook && t >= .8 ? t - .8 : steps && t >= 7.0 ? t - 7.0 : end ? t - 17.3 : -1, 'INSURANCE', guard.top(1.75), {bg: '#1f9e63', rot: 7, size: 40});

    const showCnt = wo || pay;
    let cv = SAVED, pill = '', sub = '';
    if (wo) { cv = Math.round(levelWO(woT(t))) * COIN; if (woT(t) > T_LAND + .1) { pill = 'NO COVER'; } }
    if (pay) { cv = Math.round(level) * COIN; if (t > 15.2) { pill = 'COVERED'; sub = `you paid only ${fmt(YOU_PAY, '₹')}`; } }
    counter.at(showCnt ? (wo ? t - 2.05 : t - 14.45) : -1, {label: "KABIR'S SAVINGS", value: fmt(cv, '₹'), sub, pill, pop: wo && Math.abs(woT(t) - T_LAND - .1) < .3 ? .6 : pay && Math.abs(t - 15.2) < .3 ? .6 : 0});
    const pl = counter.el.querySelector('.pl'); if (pl) { pl.style.background = pill === 'NO COVER' ? '#FF4D4D' : '#5CFFB0'; pl.style.color = pill === 'NO COVER' ? '#fff' : '#0b2a1c'; }
    counter.el.querySelector('.v').style.color = wo && woT(t) > T_LAND ? '#FF7A6E' : '#FFC83D';

    rw.at(in_(t, S.rw) ? Math.min(1, (t - 5.6) * 6) * (1 - cl(t, 6.45, 6.6)) : 0, t);

    const stepHTML = [
      ['STEP 1 OF 3', 'Know your <span class="gd">COVER</span>'],
      ['STEP 2 OF 3', 'Check the <span class="gd">WAITING</span> period'],
      ['STEP 3 OF 3', 'Know <span class="gd">YOUR</span> share'],
    ];
    const si = in_(t, S.s1) ? 0 : in_(t, S.s2) ? 1 : in_(t, S.s3) ? 2 : -1;
    stepSlam.at(si >= 0 ? t - [6.6, 9.2, 11.8][si] : -1, si >= 0 ? `<span class="stp">${stepHTML[si][0]}</span>${stepHTML[si][1]}` : '');

    tagCover.at(in_(t, S.s1) && t > 7.5 ? t - 7.5 : -1, `COVER ${fmt(COVER, '₹')}`, V(0, R + .7, 0), {bg: '#5CFFB0', color: '#0b2a1c', rot: -5, size: 44});
    zz.at(t, in_(t, S.s2) && t > 9.4 && t < 10.55, hero.top(1.4));
    tagUs.at(in_(t, S.s3) && t > 12.2 && t < 14.35 ? t - 12.2 : -1, `INSURER ${100 - COPAY * 100}%`, guard.top(1.7), {bg: '#5CFFB0', color: '#0b2a1c', rot: 6, size: 38});
    const youPaid = t > 13.15;
    tagYou.at(in_(t, S.s3) && t > 12.35 && t < 14.35 ? (youPaid ? t - 13.15 : t - 12.35) : -1, youPaid ? `YOU PAY ${fmt(YOU_PAY, '₹')}` : `YOU ${COPAY * 100}%`, V(HX + .9, FEET + 1.75, .5), {bg: '#FFC83D', color: '#1b1406', rot: -6, size: youPaid ? 44 : 38});
    tagPaid.at(in_(t, S.s3) && t > 13.25 && t < 14.2 ? t - 13.25 : -1, 'PAID ✓', V(.6, 5.0, 1.2), {bg: '#1f9e63', rot: -12, size: 54});
    tagNo.at(wo && t < 5.6 && woT(t) > 4.75 ? woT(t) - 4.75 : -1, 'NO BODYGUARD', V(1.1, 2.6, 1), {rot: 8, size: 40});

    endQ.at(end ? t - 17.05 : -1, `Do you know your <span class="gd">cover amount?</span>`);
    cta.at(end && t > 17.6 ? t - 17.6 : -1, 'Comment YES or NO');
    bub.at(end && t > 18.1 && t < 19.5 ? t - 18.1 : -1, 'Checking mine tonight!', hero.top(1.5));
    caps.at(t);
    disc.at(t >= 2.1);

    // ---------- hits
    const hit = (t0, f = .5, s = .8) => { const d = t - t0; if (d >= 0 && d < .35) { flash(f * Math.max(0, 1 - d / .1)); shake(s * (1 - d / .35)); } };
    if (wo && t < 5.6) hit(T_LAND, .6, 1);
    hit(6.9, .3, .6); hit(15.0, .5, .9); hit(7.95, .15, .3);
    kit.post.bloom(pay ? .1 : .22);
    for (const c of cuts) if (t >= c && t < c + .07) flash(.35);
    if (in_(t, S.rw)) flash(.12 + .08 * Math.sin(t * 50));
  }
  return {duration, bpm: 120, music: {style: 'bounce'}, cover: 15.3, cuts, events, frame};
}
