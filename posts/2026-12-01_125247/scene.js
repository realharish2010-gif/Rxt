// "5% a month. Guaranteed!" A flashy Tip Uncle (silver, shades, gold chain, megaphone) sells a
// ₹4,999 tips group. Our gold buddy runs his claim on a live counter: ₹1 lakh at 5% a month rides
// a coin tower to crores in 10 years. Payoff: if it were true, why would he sell tips? The tower
// bursts, and the fix is one step: check the adviser's SEBI registration first.
// All numbers computed below (5% a month, compounded monthly), labelled as an illustration of the claim.
export default async function (kit) {
  const {THREE, scene, cam, flash, shake, fmt, cl, ease, eio, el, ui} = kit;
  const world = await import('/reel3d/world.js');
  const {Buddy, Tower, Confetti, Gems, Rays, FlyBy, Shock, land, HookFX, sky, aim, whipCuts, hud, spring, T} = world;
  kit.post({bloom: .22, threshold: .95, radius: .35});

  // ---------------- the maths (never typed by hand)
  const P = 100000, RATE = .05, MONTHS = 120, FEE = 4999;
  const val = m => P * Math.pow(1 + RATE, m);
  const VMAX = val(MONTHS);
  const YEARLY = ((Math.pow(1 + RATE, 12) - 1) * 100).toFixed(1);          // 79.6
  const firstAt = x => { let m = 0; while (val(m) < x) m++; return m; };
  const M_10L = firstAt(1e6), M_1CR = firstAt(1e7);
  const crore = v => `₹${(v / 1e7).toFixed(2)} CRORE`;
  const feeTxt = fmt(FEE, '₹');

  const duration = 24, cuts = [3.0, 7.6, 17.0, 19.4, 21.6];
  const REVEAL = 14.4, BURST = 17.0;
  const lerp = (a, b, p) => a + (b - a) * p;

  // ---------------- cast and set
  const SC = 1.3, FEET = 1.45 * SC, AX = -2.2, UX = 2.2;
  const hero = new Buddy({metal: 'gold', shades: true, scale: SC, seed: 1});
  const uncle = new Buddy({metal: 'silver', shades: true, scale: SC, seed: 2});
  scene.add(hero.g, uncle.g);
  uncle.g.rotation.y = -.35;
  // uncle's gold chain
  const chain = new THREE.Mesh(new THREE.TorusGeometry(.62, .07, 6, 22), T.gold);
  chain.position.set(0, -.5, .22); chain.rotation.x = 1.25; chain.castShadow = true; uncle.root.add(chain);
  const pend = world.tcoin(.2); pend.rotation.x = Math.PI / 2; pend.position.set(0, -1.08, .48); uncle.root.add(pend);
  // megaphone (narrow end at his face, wide end pointing at our hero)
  const mega = new THREE.Group();
  const horn = new THREE.Mesh(new THREE.CylinderGeometry(.16, .55, 1.05, 18, 1, true), new THREE.MeshStandardMaterial({color: 0xE5463E, roughness: .5, side: THREE.DoubleSide, flatShading: true}));
  horn.rotation.z = Math.PI / 2; mega.add(horn);
  const lip = new THREE.Mesh(new THREE.TorusGeometry(.55, .05, 6, 18), T.white); lip.rotation.y = Math.PI / 2; lip.position.x = -.53; mega.add(lip);
  const grip = new THREE.Mesh(new THREE.BoxGeometry(.14, .4, .14), T.ink); grip.position.set(.2, -.28, 0); mega.add(grip);
  mega.position.set(-1.25, -.05, .45); mega.rotation.y = .2; uncle.root.add(mega);
  mega.traverse(o => { if (o.isMesh) o.castShadow = true; });
  // sound rings out of the megaphone
  const ringMat = new THREE.MeshBasicMaterial({color: 0xffffff, transparent: true, opacity: 0, depthWrite: false});
  const rings = [0, 1, 2].map(() => { const r = new THREE.Mesh(new THREE.TorusGeometry(.6, .045, 6, 28), ringMat.clone()); r.rotation.y = Math.PI / 2; uncle.root.add(r); return r; });

  const tower = new Tower({max: 150, r: 1.05, h: .09}); tower.g.position.x = AX; scene.add(tower.g);
  const gems = new Gems({n: 30}); scene.add(gems.g);
  const rays = new Rays({color: '#fff3c4'}); scene.add(rays.g);
  const party = new Confetti({n: 150, seed: 8}); scene.add(party.g);
  const hype = new HookFX({hits: [0, .4, .8, 1.2, 1.6, 2.3], rays: false});
  const payFX = new HookFX({hits: [REVEAL, BURST, 19.65], burst: false, rays: false, punch: 5});
  const burst = new FlyBy({n: 40, seed: 21, silver: 0}); scene.add(burst.g);
  const shockU = new Shock(), shockH = new Shock(), shockF = new Shock(); scene.add(shockU.g, shockH.g, shockF.g);

  // ---------------- HUD
  const h = hud();
  const slam = h.slam({top: 250, size: 160});
  const big = h.slam({top: 300, size: 150});
  const counter = h.counter({top: 215});
  const flag = h.tag(), stamp = h.tag(), ok = h.tag(), bub = h.bubble();
  const cd = h.countdown({step: .45, top: 520}); h.root.lastChild.style.fontSize = '230px';
  const disc = h.disclaimer(`Illustration at an assumed ${YEARLY}% yearly return (the claimed 5% a month, compounded monthly). Real returns vary and aren't guaranteed.`, {top: 1440});
  const caps = h.captions([
    [3.05, 5.2, '5% sounds small, right?', {hl: ['small,']}],
    [5.25, 7.6, 'Guess: ₹1 lakh after 10 years?', {hl: ['Guess:']}],
    [7.65, 9.8, `5% a month = ${YEARLY}% a year.`, {hl: [`${YEARLY}%`]}],
    [9.85, 12.0, 'Then it gets ridiculous.', {hl: ['ridiculous.']}],
    [12.05, 14.3, "Surely that's legit… right?", {hl: ['legit…']}],
    [14.55, 17.0, '…IF the claim were true.', {hl: ['…IF']}],
    [17.05, 19.4, `Then why sell tips for ${feeTxt}?`, {red: [`${feeTxt}?`]}],
    [19.45, 21.6, 'Check SEBI registration first.', {green: ['SEBI']}],
    [21.65, 23.75, "Ever got a 'guaranteed' tip?", {hl: ["'guaranteed'"]}],
  ], {top: 1250});
  const cta = h.slam({top: 1375, size: 50, color: '#1b1406'});
  cta.el.style.cssText += ';left:230px;right:230px;background:#FFC83D;border-radius:44px;padding:16px 0;font-family:Inter;font-weight:900;letter-spacing:0';
  const follow = el('div', '', h.root, 'Follow <b style="color:#FFC83D">RXT</b> for better financial health');
  follow.style.cssText = "position:absolute;left:90px;right:90px;top:220px;text-align:center;font:900 62px/1.12 'Inter';letter-spacing:-1px;text-shadow:0 4px 0 rgba(0,0,0,.4),0 8px 30px rgba(0,0,0,.4)";

  // ---------------- the claim's month counter across the story
  const monthAt = t => {
    if (t < 5.6) return 0;
    if (t < 7.6) return Math.floor(cl(t, 5.6, 7.4) * 2);
    if (t < 9.8) return 2 + Math.round(eio(cl(t, 7.7, 9.4)) * 10);
    if (t < 12.0) return 12 + Math.round(eio(cl(t, 9.9, 11.8)) * 60);
    if (t < REVEAL - .3) return 72 + Math.round(eio(cl(t, 12.1, 13.9)) * 36);
    return 108 + Math.round(ease(cl(t, REVEAL - .3, REVEAL)) * 12);
  };
  const levelOf = m => m <= 0 ? 2 : 2 + 148 * Math.pow((val(m) - P) / (VMAX - P), .55);

  const events = [
    ...hype.events(), {t: .4, kind: 'thunk'}, {t: .8, kind: 'thunk'}, {t: 1.2, kind: 'buzz'}, {t: 1.6, kind: 'pop'}, {t: .2, kind: 'clink'},
    {t: 2.3, kind: 'cash', gain: .7},
    {t: 2.9, kind: 'whoosh'}, {t: 3.1, kind: 'pop'}, {t: 4.2, kind: 'clink', gain: .5},
    {t: 3.6, kind: 'pop'}, {t: 5.3, kind: 'pop'}, ...[5.9, 6.35, 6.8].map(t => ({t, kind: 'tick'})), {t: 7.25, kind: 'impact', gain: .6}, {t: 6.4, kind: 'boing', gain: .4},
    {t: 7.5, kind: 'whoosh'}, {t: 7.7, kind: 'impact', gain: .7},
    ...[8.0, 8.4, 8.8, 9.2].map(t => ({t, kind: 'clink', gain: .55})),
    {t: 9.85, kind: 'riser', len: 2.1}, ...[10.2, 10.7, 11.2, 11.6].map(t => ({t, kind: 'clink', gain: .5})),
    {t: 12.05, kind: 'pop'}, {t: 13.2, kind: 'boing', gain: .6}, {t: 13.5, kind: 'riser', len: .85},
    {t: REVEAL, kind: 'reveal'}, {t: REVEAL + .05, kind: 'boom', gain: .6}, {t: REVEAL + .4, kind: 'cash'},
    {t: 16.9, kind: 'whoosh'}, {t: BURST, kind: 'scratch'}, {t: BURST + .05, kind: 'boom', gain: .7}, {t: 17.5, kind: 'thunk'},
    {t: 18.0, kind: 'pop'}, {t: 18.6, kind: 'sad', gain: .6},
    {t: 19.3, kind: 'whoosh'}, {t: 19.65, kind: 'ding'}, {t: 20.2, kind: 'impact', gain: .6}, {t: 20.6, kind: 'pop'},
    {t: 21.5, kind: 'whoosh'}, {t: 21.8, kind: 'pop'}, {t: 22.3, kind: 'pop'}, {t: 23.1, kind: 'boing', gain: .5},
  ];

  function frame(t) {
    const whipX = whipCuts(t, cuts);
    const hook = t < 3, climb = t >= 3 && t < BURST, turn = t >= BURST && t < 19.4, fix = t >= 19.4 && t < 21.6, end = t >= 21.6;
    const m = monthAt(t);
    // tower level, with a coin always dropping on top while it grows
    let level = 0;
    if (climb) { level = Math.round(levelOf(m)); }
    const top = tower.at(level);

    // ---------- sky
    if (hook || end) sky('studio');
    else if (t < 7.6) sky('studio');
    else if (t < 12) sky('dusk', {from: 'studio', mix: cl(t, 7.6, 7.85)});
    else if (t < BURST) sky('sunset', {from: 'dusk', mix: cl(t, 12, 12.6)});
    else if (turn) sky('night', {from: 'sunset', mix: cl(t, BURST, BURST + .15)});
    else sky('studio', {from: 'night', mix: cl(t, 19.4, 19.6)});
    gems.g.visible = !turn; gems.at(t);
    if (t < BURST) party.at(t, t >= REVEAL ? REVEAL : 99, {center: [AX, Math.max(4, top - 4), 0], spread: 6, height: 12});
    else party.at(t, turn ? BURST : 99, {center: [0, 0, -1], spread: 7, height: 12});
    burst.at(t, BURST - .05, {from: [AX, 6, 0], dur: .9});

    // ---------- characters
    const lu = land(t - .1, {height: 9, fall: .3}), lh = land(t - .5, {height: 9, fall: .3});
    shockU.at(t, .4, [UX, 0]); shockH.at(t, .8, [AX, 0]);
    // hero: rides the tower during the climb, falls when it bursts
    let hy = FEET, hsq = 0;
    if (hook) { hy = FEET + lh.y; hsq = lh.squash; }
    else if (climb) hy = top + FEET;
    else if (turn) { const f = land(t - BURST, {height: 13.5, fall: .5}); hy = FEET + f.y; hsq = f.squash; }
    shockF.at(t, BURST + .5, [AX, 0]);
    hero.g.position.set(AX, hy, 0);
    hero.g.rotation.y = climb ? .12 : .2;
    uncle.g.position.set(UX, FEET + (hook ? lu.y : 0), 0);

    let hm = 'happy', hl = [0, 0], hp = {}, hs = 0;
    let um = 'grin', ul = [-1, 0], up = {};
    if (t < .8) { hm = 'shocked'; hl = [1, 0]; }
    else if (t < 1.7) { hm = 'shocked'; hl = [1, 0]; hp = {cheer: .3}; }
    else if (hook) { hm = 'grin'; hl = [1, 1]; }
    else if (t < 5.2) { hm = 'happy'; hl = [0, 1]; hp = {wave: .4}; um = 'smug'; }
    else if (t < 6.4) { hm = 'determined'; hl = [0, 1]; hp = {}; um = 'smug'; }
    else if (t < 7.6) { hm = 'wink'; hl = [0, 0]; hp = {point: .6}; um = 'smug'; }
    else if (t < 8.8) { hm = 'shocked'; hl = [0, 1]; hp = {cheer: .4}; }
    else if (t < 9.8) { hm = 'grin'; hl = [0, 1]; hp = {cheer: .6}; }
    else if (t < 12) { hm = t < 11 ? 'grin' : 'happy'; hl = [0, -1]; hp = {cheer: 1}; }
    else if (t < 13.2) { hm = 'happy'; hl = [1, -1]; hp = {lean: .15}; }
    else if (t < REVEAL) { hm = 'worried'; hl = [1, -1]; }
    else if (t < BURST) { hm = t < 15.8 ? 'shocked' : 'grin'; hl = [0, 0]; hp = {cheer: 1}; }
    else if (turn) { hm = t < 18.2 ? 'shocked' : 'sad'; hl = [1, 0]; um = t < 17.6 ? 'shocked' : 'worried'; ul = [-1, 0]; up = {lean: .2}; }
    else if (fix) { hm = t < 19.65 ? 'determined' : 'smug'; hl = [0, 0]; hs = cl(t, 19.45, 19.75); hp = {point: t > 20.3 ? 1 : 0}; um = 'shocked'; ul = [-1, -1]; }
    else { hm = t < 23 ? 'smug' : 'wink'; hl = [1, 0]; hs = 1; um = 'grin'; ul = [-1, 0]; up = {}; }
    if (hook) { hp = {...hp, squash: hsq}; up = {...up, squash: lu.squash}; }
    if (turn) hp = {...hp, squash: hsq};
    hero.set(hm, t, {look: hl}).pose(t, {...hp, shades: hs});
    uncle.set(um, t, {look: ul}).pose(t, {...up, shades: 1});
    // megaphone rings while he shouts
    const shouting = t < 3 || (t > 21.6);
    rings.forEach((r, i) => { const ph = ((t * 1.6) + i / 3) % 1; r.visible = shouting;
      r.position.set(-1.85 - ph * .8, -.05, .55); r.scale.setScalar(.6 + ph * 1.1); r.material.opacity = .5 * (1 - ph); });

    // ---------- camera
    rays.at(t, 0);
    if (hook || end) {
      const p = ease(cl(t, 0, 3)), q = ease(cl(t, 21.6, 24));
      const z = hook ? 23 - p * 2 : 22.5 - q * 1.5;
      aim([whipX + Math.sin(t * .6) * .4, 3.7, z], [0, 2.5, 0]);
      rays.g.position.set(0, 3.5, -8); rays.g.lookAt(cam.position); rays.at(t, end ? .16 : .12);
    } else if (climb && t < REVEAL) {
      const look = 2.6 + top * .75, D = 21 + top * 1.05, cx = AX * .6 * cl(top, 0, 5);
      aim([whipX + cx + Math.sin(t * .5) * .5, look + .9, D], [cx, look, 0]);
    } else if (climb) {
      const p = eio(cl(t, REVEAL, REVEAL + 1.2));
      const look = lerp(2.6 + top * .75, top + 2.3, p), D = lerp(21 + top * 1.05, 17, p), cx = AX * lerp(.6, .8, p);
      aim([whipX + cx + Math.sin(t * .5) * .5, look + lerp(.9, 3.5, p), D], [cx, look, 0]);
      rays.g.position.set(AX, top + 1, -6); rays.g.lookAt(cam.position); rays.at(t, .22);
    } else if (turn) {
      const p = ease(cl(t, BURST, 19.4));
      aim([whipX + .3 + p * .4, 3.7, 22 - p * 2], [0, 2.6, 0]);
    } else {
      const p = ease(cl(t, 19.4, 21.6));
      aim([whipX - .9 - p * .2, 3.5, 19 - p * 1.5], [-.9, 2.5, 0]);
      rays.g.position.set(AX, FEET, -6); rays.g.lookAt(cam.position); rays.at(t, .18);
    }
    if (t < 2.6) hype.at(t); else hype.fly.g.visible = false;
    if (t >= REVEAL - .1) payFX.at(t);

    // ---------- HUD (update matrices first so pinned labels use this frame's camera)
    cam.updateMatrixWorld(); scene.updateMatrixWorld();
    slam.at(hook ? t + .2 : t > 23.75 ? t - 23.75 + .05 : -1, `5% A MONTH<small style="color:#FF5A5A">"GUARANTEED!"</small>`, {out: hook ? 2.85 + .2 : 9});
    if (t < .05) shake(1);
    const showCnt = t >= 3.1 && t < REVEAL;
    const yr = Math.floor(m / 12);
    let pill = '5% EVERY MONTH';
    if (t < 7.6 && t >= 5.25) pill = 'COMMENT YOUR GUESS 👇';
    else if (t < 5.25) pill = '';
    else if (m >= M_1CR) pill = '₹1 CRORE';
    else if (m >= M_10L) pill = '₹10 LAKH';
    const popM = m >= M_1CR && m < M_1CR + 6 ? 1 - (m - M_1CR) / 6 : m >= M_10L && m < M_10L + 6 ? 1 - (m - M_10L) / 6 : 0;
    counter.at(showCnt ? t - 3.1 : -1, {label: `THE CLAIM · ${m < 12 ? `MONTH ${m}` : `YEAR ${yr}`}`, value: fmt(val(m), '₹'), sub: `you put in ${fmt(P, '₹')}`, pill, pop: popM});
    big.at(t >= REVEAL && t < BURST ? t - REVEAL : -1, `${crore(VMAX)}<small>from ₹1 lakh in 10 years</small>`, {out: BURST - REVEAL});
    if (Math.abs(t - REVEAL) < .05) shake(.9);
    caps.at(t);
    flag.at(t >= 1.2 && t < 3 ? t - 1.2 : -1, '🚩 RED FLAG?', new THREE.Vector3(AX + .6, FEET + 1.6, 0), {bg: '#FF4D4D', rot: -8, size: 54});
    const trust = t >= 3.6 && t < 5.15;
    bub.at(t >= 1.6 && t < 3 ? t - 1.6 : trust ? t - 3.6 : turn && t > 17.8 ? t - 17.8 : end && t > 22.4 && t < 23.7 ? t - 22.4 : -1,
      turn ? 'uhh… limited offer? 😅' : end ? 'psst… 5% a month? 😎' : trust ? 'trust me, bro 😎' : `VIP tips: only ${feeTxt} 😎`,
      uncle.top(hook ? 1.45 : turn ? 1.7 : 1.75).add(new THREE.Vector3(-1.0, 0, 0)));
    const ci = cd.at(t >= 5.9 && t < 7.6 ? t - 5.9 : -1);
    if (ci === 3) flash(.3 * (1 - cl(t, 7.25, 7.4)));
    stamp.at(fix && t > 20.2 ? t - 20.2 : -1, 'UNREGISTERED 🚩', new THREE.Vector3(.3, FEET + 3.2, 0), {bg: '#FF4D4D', rot: 7, size: 48});
    ok.at(fix && t > 20.6 ? t - 20.6 : -1, 'VERIFY ON sebi.gov.in ✓', new THREE.Vector3(AX + .6, FEET + 1.9, 0), {bg: '#1f9e63', rot: -4, size: 40});
    disc.at(t >= 3.1 && t < BURST);
    cta.at(end && t > 22.3 ? t - 22.3 : -1, 'Comment YES or NO', {out: 23.75 - 22.3});
    const fo = end ? spring(t - 21.75) : 0; follow.style.display = end && t < 23.75 ? '' : 'none';
    follow.style.opacity = Math.min(1, (t - 21.7) * 6); follow.style.transform = `scale(${.7 + .3 * fo})`;
    for (const c of cuts) if (t >= c && t < c + .08) flash(.35);
  }
  return {duration, bpm: 120, music: {style: 'bounce'}, cover: 0.9, cuts, events, frame};
}
