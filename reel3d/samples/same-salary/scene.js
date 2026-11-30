// "Same salary. Who has more in a year?" Aarav (gold) saves ₹200 a day, Rohan (silver) treats
// himself. A cold-open slam, a WHO WINS countdown, a live race (tower vs delivery boxes), a night
// party in town, the reveal with confetti and sunglasses, and a comment-bait ending.
// Plain saving maths (₹200 × 365), no returns. A showcase of reel3d/world.js.
export default async function (kit) {
  const {THREE, scene, cam, flash, shake, fmt, rnd, cl, ease, eio} = kit;
  const world = await import('/reel3d/world.js');
  const {Buddy, Tower, Confetti, Gems, Rays, Town, Person, FlyBy, Shock, land, sky, aim, whipCuts, hud, spring} = world;
  kit.post({bloom: .22, threshold: .96, radius: .35});

  const DAILY = 200, DAYS = 365, TOTAL = DAILY * DAYS;
  const S = {hook: [0, 2], vs: [2, 4], race: [4, 9], night: [9, 12.5], reveal: [12.5, 15.5], end: [15.5, 19]};
  const duration = 19, cuts = [9, 12.5, 15.5];
  const in_ = (t, [a, b]) => t >= a && t < b;
  const lerp = (a, b, p) => a + (b - a) * p;

  // ---------------- the cast and the set
  const SC = 1.3, FEET = 1.45 * SC;
  const aarav = new Buddy({metal: 'gold', shades: true, coin: true, scale: SC, seed: 1});
  const rohan = new Buddy({metal: 'silver', hat: 'beanie', scale: SC, seed: 2});
  scene.add(aarav.g, rohan.g);
  const AX = -1.7, RX = 1.7;
  const tower = new Tower({max: 110, r: 1.05, h: .08}); tower.g.position.x = AX; scene.add(tower.g);
  // Rohan's pile of delivery boxes (one per few days), heaped beside him
  const boxMat = new THREE.MeshStandardMaterial({color: 0xc8955a, roughness: .8, flatShading: true});
  const BOXES = 46, boxes = new THREE.InstancedMesh(new THREE.BoxGeometry(.62, .46, .5), boxMat, BOXES);
  boxes.castShadow = boxes.receiveShadow = true; scene.add(boxes);
  const bpos = []; for (let i = 0; i < BOXES; i++) { const lay = Math.floor(Math.sqrt(i * 1.4)); bpos.push([RX + 1.05 + (rnd() - .5) * (2.2 - lay * .3), .23 + lay * .44, -.6 + (rnd() - .5) * 1.4, rnd() * .6 - .3]); }
  const gems = new Gems({n: 30}); scene.add(gems.g);
  const rays = new Rays({color: '#fff3c4'}); scene.add(rays.g);
  const rain = new Confetti({n: 90, seed: 3}); scene.add(rain.g);
  const party = new Confetti({n: 150, seed: 8}); scene.add(party.g);
  const burst = new FlyBy({n: 36}); scene.add(burst.g);
  const shockA = new Shock(), shockR = new Shock(); scene.add(shockA.g, shockR.g);
  const town = new Town({houses: 9}); scene.add(town.g); town.moon.position.set(9, 12, -30);
  const crowd = [0, 1, 2, 3, 4, 5].map(i => { const p = new Person({seed: i + 1, scale: 1.1}); p.g.position.set(RX - 1.2 + (i % 3) * 1.5 + (i > 2 ? .7 : 0), 0, -1.6 - (i > 2 ? 1.6 : 0)); scene.add(p.g); return p; });

  // ---------------- HUD
  const h = hud();
  const slam = h.slam({top: 330, size: 190});
  const who = h.slam({top: 250, size: 120, color: '#ffffff'});
  const duo = h.duo({top: 210});
  const vs = h.vs(), cd = h.countdown({top: 640});
  const bub = h.bubble(), tag = h.tag(), zz = h.zzz();
  const disc = h.disclaimer(`Illustration: ₹${DAILY} a day, plain saving, no returns added.`, {top: 500});
  const caps = h.captions([
    [S.race[0] + .1, 6.5, `Aarav saves ₹${DAILY} a day…`, {hl: [`₹${DAILY}`]}],
    [6.5, 9, 'Rohan? "Treat yourself."', {red: ['"Treat']}],
    [9.05, 10.8, 'Every weekend: new plans.', {red: ['plans.']}],
    [10.8, 12.5, 'Aarav? Still stacking.', {hl: ['stacking.']}],
    [12.9, 15.5, `${fmt(TOTAL, "₹")} apart.`, {hl: [fmt(TOTAL, '₹')]}],
    [15.7, 19, 'Saver or treater?', {hl: ['Saver'], red: ['treater?']}],
  ], {top: 1400});
  const cta = h.slam({top: 1270, size: 46, color: '#1b1406'});
  cta.el.style.cssText += ';left:180px;right:180px;background:#FFC83D;border-radius:40px;padding:14px 0;font-family:Inter;font-weight:900;letter-spacing:0';

  // day counter across the race
  const dayAt = t => t < S.race[0] ? 0 : t < S.night[0] ? 1 + Math.round(eio(cl(t, S.race[0] + .2, S.night[0])) * 119)
    : t < S.reveal[0] ? 120 + Math.round(cl(t, S.night[0], S.reveal[0]) * 180) : 300 + Math.round(ease(cl(t, S.reveal[0], S.reveal[0] + .8)) * 65);

  const events = [
    {t: 0, kind: 'impact'}, {t: .02, kind: 'boom', gain: .7}, {t: .05, kind: 'whoosh'}, {t: .5, kind: 'thunk'}, {t: .8, kind: 'thunk'}, {t: .3, kind: 'clink'}, {t: 1.1, kind: 'clink'},
    {t: 1.9, kind: 'whoosh'}, {t: 2.05, kind: 'pop'}, {t: 2.45, kind: 'pop'},
    {t: 2.7, kind: 'tick'}, {t: 3.1, kind: 'tick'}, {t: 3.5, kind: 'tick'}, {t: 3.9, kind: 'impact'},
    ...[4.6, 5.2, 5.8, 6.4, 7.0, 7.6, 8.2].map(t => ({t, kind: 'clink', gain: .6})),
    {t: 6.6, kind: 'cash'}, {t: 7.2, kind: 'pop'}, {t: 7.8, kind: 'pop'},
    {t: 8.9, kind: 'whoosh'}, {t: 9.05, kind: 'scratch', gain: .6}, {t: 11.3, kind: 'buzz'}, {t: 11.7, kind: 'sad', gain: .7},
    {t: 12.0, kind: 'riser', len: .5}, {t: 12.4, kind: 'whoosh'}, {t: 13.3, kind: 'reveal'}, {t: 13.35, kind: 'boom', gain: .6},
    {t: 13.9, kind: 'pop'}, {t: 15.4, kind: 'whoosh'}, {t: 15.7, kind: 'ding'}, {t: 16.6, kind: 'whoosh', gain: .5}, {t: 17.2, kind: 'pop'},
  ];

  function frame(t) {
    const day = dayAt(t), saved = day * DAILY;
    const level = in_(t, S.hook) ? 0 : (day / DAYS) * 110;
    const top = tower.at(in_(t, S.hook) || in_(t, S.vs) ? 0 : level + (day > 0 && day < DAYS ? (t * 4) % 1 * .99 : 0));
    const night = in_(t, S.night);
    const whipX = whipCuts(t, cuts);

    // ---------- sky and set dressing
    if (night) sky('night', {from: 'studio', mix: cl(t, S.night[0], S.night[0] + .25)});
    else if (t >= S.reveal[0]) sky('studio', {from: 'night', mix: cl(t, S.reveal[0], S.reveal[0] + .25)});
    else sky('studio');
    town.g.visible = night; town.at(t, {party: cl(t, 9.2, 9.6)});
    crowd.forEach(p => { p.g.visible = night; p.at(t, {dance: 1}); });
    gems.g.visible = !night; gems.at(t);
    rain.at(t, in_(t, S.hook) ? 0 : 99, {center: [0, 0, -1], spread: 5, height: 9});
    party.at(t, t >= 13.3 ? 13.3 : 99, {center: [AX, Math.max(4, top - 3), 0], spread: 5, height: 10});
    if (t >= 16.5) party.g.visible = false;

    // ---------- characters
    const la = land(t - .15, {height: 9}), lr = land(t - .45, {height: 9});
    aarav.g.position.set(AX, top + FEET + (t < 2 ? la.y : 0), 0);
    rohan.g.position.set(RX, FEET + (t < 2 ? lr.y : 0), 0);
    burst.at(t, -.25, {from: [0, 3, -10], spread: 6});
    shockA.at(t, .5, [AX, 0]); shockR.at(t, .8, [RX, 0]);
    const nb = Math.min(BOXES, Math.floor(day / DAYS * BOXES * 1.15)); const d = new THREE.Object3D();
    for (let i = 0; i < nb; i++) { const [x, y, z, r] = bpos[i]; const pop = spring((t - (S.race[0] + i * .1)) * 1, {damping: 9, stiffness: 300});
      d.position.set(x, y, z); d.rotation.set(0, r, 0); d.scale.setScalar(Math.min(1.1, Math.max(.01, pop))); d.updateMatrix(); boxes.setMatrixAt(i, d.matrix); }
    boxes.count = nb; boxes.instanceMatrix.needsUpdate = true;

    let am = 'happy', rm = 'happy', alook = [0, 0], rlook = [0, 0], apose = {}, rpose = {}, shadesP = 0;
    if (in_(t, S.hook)) { am = 'grin'; rm = 'happy'; alook = [1, 0]; rlook = [-1, 0]; }
    else if (in_(t, S.vs)) { am = 'determined'; rm = 'grin'; alook = [1, 0]; rlook = [-1, 0]; apose = {lean: -.1}; rpose = {wave: t < 3 ? 1 : 0}; }
    else if (in_(t, S.race)) { am = t < 6.5 ? 'determined' : 'happy'; rm = t < 6.5 ? 'happy' : 'grin'; alook = [0, -1]; rlook = t > 6.5 ? [1, 0] : [0, 0]; apose = {hold: 1}; rpose = {cheer: t > 6.6 ? .6 : 0}; }
    else if (night) { am = 'determined'; rm = t < 11.3 ? 'grin' : 'worried'; alook = [1, 0]; rlook = t < 11.3 ? [0, 0] : [0, 1]; rpose = {cheer: t < 11.3 ? 1 : 0}; }
    else if (in_(t, S.reveal)) { am = t < 13.8 ? 'grin' : 'smug'; rm = 'shocked'; alook = [1, 1]; rlook = [-1, -1]; apose = {cheer: t < 13.8 ? 1 : 0}; shadesP = cl(t, 13.6, 14.0); }
    else { am = t < 17.2 ? 'smug' : 'wink'; rm = 'worried'; alook = t < 16.8 ? [0, 0] : [1, 1]; rlook = [-1, -1]; shadesP = 1; apose = {wave: t > 17.6 ? 1 : 0}; rpose = {wave: t > 16.8 ? 1 : 0}; }
    if (t < 2) { apose = {...apose, squash: la.squash}; rpose = {...rpose, squash: lr.squash}; }
    aarav.set(am, t, {look: alook}).pose(t, {...apose, shades: shadesP});
    rohan.set(rm, t, {look: rlook}).pose(t, rpose);

    // ---------- camera
    if (in_(t, S.hook)) { const p = ease(cl(t, 0, 2)); aim([whipX, 5.2, 19 - p * 2], [0, 4.4, 0]); rays.g.position.set(0, 3, -8); rays.at(t, .12); }
    else if (in_(t, S.vs)) { const p = ease(cl(t, 2, 4)); aim([0, 5, 17.5 - p * 1], [0, 4.4, 0]); rays.g.position.set(0, 2.5, -8); rays.at(t, .1); }
    else if (in_(t, S.race)) { const look = 3.6 + top * .5, D = 17.5 + top * 1.2; aim([whipX + .4, look + .8, D], [0, look, 0]); rays.at(t, 0); }
    else if (night) { const p = ease(cl(t, 9, 12.5)); const look = 3.4 + top * .5; aim([whipX + 1.6 - p * .8, look + .6, 19.5 + top * .9 - p * 1.5], [.4, look, -1]); rays.at(t, 0); }
    else if (in_(t, S.reveal)) { const p = eio(cl(t, 12.5, 13.6)); const look = lerp(3.4 + top * .5, 9.2, p); aim([whipX + .3, look + .8, lerp(20, 26, p)], [0, look, 0]);
      rays.g.position.set(AX, top + 2, -6); rays.at(t, .2); }
    else { const p = ease(cl(t, 15.5, 16.3)), q = eio(cl(t, 16.6, 17.4)); const y = top + FEET; aim([whipX + lerp(AX + lerp(1.5, .4, p), 1.2, q), lerp(y + .1, 3.2, q), lerp(lerp(14, 11, p), 13, q)], [lerp(AX, 1.2, q), lerp(y - 1.1, 2.6, q), 0]);
      rays.g.position.set(AX, y, -5); rays.at(t, .22); }

    // ---------- HUD
    slam.at(in_(t, S.hook) ? t + .2 : -1, `${fmt(TOTAL, '₹')}<small>Same salary. Only ONE has it.</small>`, {out: 2.2});
    if (t < .05) shake(1); else if (t < .3) shake(.6 * (1 - t / .3));
    if (t < .1) flash(.5 * (1 - t / .1));
    if (Math.abs(t - .5) < .06 || Math.abs(t - .8) < .06) shake(.5);
    who.at(in_(t, S.vs) && t < 3.9 ? t - 1.9 : -1, 'WHO<br>WINS?', {out: 1.9});
    const ci = cd.at(in_(t, S.vs) ? t - 2.3 : -1);
    if (ci === 3) { flash(.5 * (1 - cl(t, 3.9, 4.1))); }
    vs.at(in_(t, S.vs) ? t - 2.05 : -1, new THREE.Vector3(0, 1.8, 0));
    const showDuo = t >= S.race[0] && t < S.end[0];
    const done = day >= DAYS;
    duo.at(showDuo ? t - S.race[0] : -1, [
      {name: 'Aarav', value: fmt(saved, '₹'), sub: `₹${DAILY} a day`, pill: done ? 'WINNER' : 'SAVING', pillColor: done ? '#FFC83D' : '#1f9e63'},
      {name: 'Rohan', value: '₹0', sub: `${day} order${day === 1 ? '' : 's'}`, pill: 'TREATING', pillColor: '#FF5A5A', color: '#ffffff'},
    ], {label: done ? 'DAY 365' : `DAY ${day}`});
    caps.at(t);
    bub.at(night && t > 9.4 && t < 11.2 ? t - 9.4 : t > 17.2 ? t - 17.2 : -1, t > 17 ? 'bro… can I borrow ₹500? 🥲' : 'weekend sorted! 🎉', rohan.top(1.9));
    tag.at(night && t > 11.3 ? t - 11.3 : -1, 'CARD BILL DUE', new THREE.Vector3(RX + .2, FEET + 2.3, 0), {rot: -9});
    zz.at(t, false, rohan.top(2));
    disc.at(t >= S.race[0] && t < S.end[0]);
    cta.at(t >= 16 ? t - 16 : -1, 'Comment AARAV or ROHAN');
    if (Math.abs(t - 13.3) < .05) shake(.8);
    for (const c of cuts) if (t >= c && t < c + .08) flash(.35);
  }
  return {duration, bpm: 120, music: {style: 'bounce'}, cover: 14.2, cuts, events, frame};
}
