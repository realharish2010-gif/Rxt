// "Lose 50%. Gain 50%. Even!" Money myth, busted.
// A confident coin buddy (red beanie, shades) believes that a 50% drop and a 50% gain cancel out.
// A silver friend and a coin tower (40 coins = ₹1,00,000) show the real picture: ₹50,000 must DOUBLE.
// All numbers are computed below from START. Round-number illustration, no rate, no product.
export default async function (kit) {
  const {THREE, scene, cam, el, cl, ease, eio, fmt, flash, shake, post, pin, rnd} = kit;
  const world = await import('/reel3d/world.js');
  const {Buddy, Tower, Gems, Rays, Confetti, HookFX, Shock, land, spring, hud, T, sky} = world;

  // ---------------------------------------------------------------- the maths (computed, never typed)
  const START = 100000, DROP = .5, GAIN = .5;
  const COINS = 40, PER = START / COINS;                       // one coin = ₹2,500
  const afterDrop = START * (1 - DROP);                        // 50,000
  const afterGain = afterDrop * (1 + GAIN);                    // 75,000
  const short = START - afterGain;                             // 25,000
  const needed = Math.round((START / afterDrop - 1) * 100);    // 100 (%)
  const lvlDrop = afterDrop / PER, lvlGain = afterGain / PER;  // 20, 30 coins
  const lakh = START / 100000;
  const R = v => fmt(v, '₹');

  // ---------------------------------------------------------------- timeline (seconds)
  const T_BEAT = 10.6;                                          // a small punch in the middle of the explanation
  const T_HOOK_END = 2.7, T_DROP = 3.4, T_B = 4.8, T_CLIMB = 5.3, T_UP = 6.1, T_C = 7.0, T_D = 9.0,
        T_REV = 12.4, T_FILL = 12.6, T_DONE = 13.7, T_NEXT = 14.9, T_Q = 17.5, T_CTA = 18.0, DUR = 20.6;

  post({bloom: .12, threshold: .95});

  // ---------------------------------------------------------------- world
  const TX = 2.0, HS = 1.15;
  const gems = new Gems({n: 16, box: [[-9, 9], [0, 14], [-16, -6]], size: [.15, .4]}); scene.add(gems.g);
  const CH = .12;                                             // coin height in the tower
  const tower = new Tower({max: COINS, r: .9, h: CH}); tower.g.position.set(TX, 0, 0); scene.add(tower.g);
  const hero = new Buddy({hat: 'beanie', shades: true, scale: HS, seed: 2}); scene.add(hero.g);
  const friend = new Buddy({metal: 'silver', scale: .78, seed: 5}); scene.add(friend.g);
  const fx = new HookFX({hits: [0, .9, 1.8], burst: false});
  const rays2 = new Rays({color: '#fff2b0'}); scene.add(rays2.g);
  const confetti = new Confetti({n: 90}); scene.add(confetti.g);
  const shock = new Shock(), shock2 = new Shock({color: 0xffd36b}), shock3 = new Shock({color: 0xffd36b}), shock4 = new Shock();
  scene.add(shock.g, shock2.g, shock3.g, shock4.g);

  // coins that fly off the tower when it drops
  const DEB = COINS - lvlDrop;
  const debris = new THREE.InstancedMesh(new THREE.CylinderGeometry(.9, .9, CH * .92, 14), [T.goldRim, T.gold, T.gold], DEB);
  debris.castShadow = true; debris.frustumCulled = false; scene.add(debris);
  const dp = Array.from({length: DEB}, (_, i) => ({i: lvlDrop + i, vx: -1.6 + rnd() * 3, vz: (rnd() - .3) * 3, vy: 3 + rnd() * 5, w: 4 + rnd() * 9, a: rnd() * 6}));
  const dummy = new THREE.Object3D();
  function debrisAt(t) {
    const dt = t - T_DROP; debris.visible = dt >= 0 && dt < 2.1; if (!debris.visible) return;
    dp.forEach((q, k) => {
      const y0 = CH * (q.i + .5), tl = (q.vy + Math.sqrt(q.vy * q.vy + 40 * (y0 - .06))) / 20, c = Math.min(dt, tl);
      dummy.position.set(TX + q.vx * c, Math.max(.06, y0 + q.vy * c - 10 * c * c), q.vz * c);
      dummy.rotation.set(dt < tl ? q.w * c : 0, q.a, dt < tl ? q.w * c * .5 : 0);
      dummy.scale.setScalar(1 - cl(dt, 1.5, 2.0)); dummy.updateMatrix(); debris.setMatrixAt(k, dummy.matrix);
    });
    debris.instanceMatrix.needsUpdate = true;
  }
  // translucent "missing" coins on top of the tower
  const GH = COINS - lvlGain;
  const ghostMat = new THREE.MeshBasicMaterial({color: 0xffe08a, transparent: true, opacity: .4, depthWrite: false});
  const ghost = new THREE.InstancedMesh(new THREE.CylinderGeometry(.9, .9, CH * .92, 14), ghostMat, GH);
  ghost.frustumCulled = false; scene.add(ghost);
  for (let i = 0; i < GH; i++) { dummy.position.set(TX, CH * (lvlGain + i + .5), 0); dummy.rotation.set(0, 0, 0); dummy.scale.setScalar(1); dummy.updateMatrix(); ghost.setMatrixAt(i, dummy.matrix); }

  // ---------------------------------------------------------------- overlays
  const h = hud();
  const brandless = h.root;
  const hook = el('div', '', brandless);
  Object.assign(hook.style, {position: 'absolute', left: '60px', right: '60px', top: '196px', textAlign: 'center', font: "400 104px/1.03 'Archivo Black'",
    color: '#fff', textShadow: '0 8px 0 rgba(0,0,0,.25), 0 14px 40px rgba(0,0,0,.45)', transformOrigin: '50% 30%'});
  hook.innerHTML = `Lose ${DROP * 100}%.<br>Gain ${GAIN * 100}%.<br><span style="color:#FFC83D">Even!</span>`;
  const quest = el('div', '', brandless);
  Object.assign(quest.style, {position: 'absolute', left: '60px', right: '60px', top: '214px', textAlign: 'center', font: "400 104px/1.03 'Archivo Black'",
    color: '#fff', textShadow: '0 8px 0 rgba(0,0,0,.25), 0 14px 40px rgba(0,0,0,.45)', display: 'none', transformOrigin: '50% 30%'});
  quest.innerHTML = `Which myth<br>fooled you<br><span style="color:#FFC83D">longest?</span>`;
  const pill = el('div', '', brandless);
  Object.assign(pill.style, {position: 'absolute', font: "900 66px 'Inter'", padding: '12px 32px', borderRadius: '60px', whiteSpace: 'nowrap',
    boxShadow: '0 12px 30px rgba(0,0,0,.4)', border: '5px solid #fff', display: 'none'});
  const tag = h.tag();
  const slam = h.slam({top: 260, size: 190, color: '#FFFFFF'});
  const disc = h.disclaimer("Round-number example, not a forecast. Real returns vary and aren't guaranteed.", {top: 1500});
  const caps = h.captions([
    [T_HOOK_END, T_B, `Say ₹${lakh} lakh drops ${DROP * 100}%…`, {hr: ['drops']}],
    [T_B, T_C, `Then +${GAIN * 100}%. Back to even?`, {hl: ['even?']}],
    [T_C, T_D, `Wait… it's ${R(short)} short?`, {hr: ['short?']}],
    [T_D, 12.3, `${GAIN * 100}% of ${R(afterDrop)} is just ${R(afterDrop * GAIN)}.`, {hl: [R(afterDrop * GAIN)]}],
    [T_REV, T_NEXT, `From ${R(afterDrop)}, it must double.`, {hg: ['double.']}],
    [T_NEXT, T_Q, `Need it soon? Keep it steady.`, {hl: ['steady.']}],
    [T_CTA, DUR, `Follow RXT for better financial health`, {hl: ['RXT']}],
  ], {top: 1335});

  // ---------------------------------------------------------------- helpers
  const level = t => t < T_DROP ? COINS : t < T_CLIMB ? lvlDrop : t < T_UP ? lvlDrop + (lvlGain - lvlDrop) * (t - T_CLIMB) / (T_UP - T_CLIMB)
    : t < T_REV + .2 ? lvlGain : t < T_FILL ? lvlDrop : t < T_DONE ? lvlDrop + (COINS - lvlDrop) * (t - T_FILL) / (T_DONE - T_FILL) : COINS;
  const SK = [[0, 'studio'], [T_DROP, 'night'], [T_REV, 'studio'], [T_NEXT, 'studio']];
  function skyAt(t) {
    let i = SK.length - 1; while (i > 0 && t < SK[i][0]) i--;
    const [t0, name] = SK[i], p = cl(t, t0, t0 + .5);
    if (i > 0 && p < 1) sky(name, {from: SK[i - 1][1], mix: p}); else sky(name);
  }
  const pillAt = (t) => {
    let txt = '', bg = '#FFC83D', fg = '#14100a', t0 = 0;
    if (t >= .9 && t < T_DROP) { txt = R(START); t0 = .9; }
    else if (t >= T_DROP && t < T_UP) { txt = R(afterDrop); bg = '#E5463E'; fg = '#fff'; t0 = T_DROP; }
    else if (t >= T_UP && t < T_REV) { txt = R(afterGain); t0 = T_UP; }
    else if (t >= T_REV && t < T_DONE) { txt = R(afterDrop); bg = '#E5463E'; fg = '#fff'; t0 = T_REV; }
    else if (t >= T_DONE && t < T_Q) { txt = R(START); t0 = T_DONE; }
    pill.style.display = txt ? '' : 'none'; if (!txt) return;
    pill.textContent = txt; pill.style.background = bg; pill.style.color = fg;
    pin(pill, TX + .1, 1.25, 1.2, 0); pill.style.transform = `translate(-50%,-50%) scale(${spring(t - t0, {damping: 9, stiffness: 300})})`;
  };

  const events = [
    ...fx.events(),
    {t: 1.45, kind: 'whoosh', gain: .4},
    {t: 2.6, kind: 'whoosh', gain: .4}, {t: .95, kind: 'pop'},
    {t: T_DROP - .05, kind: 'boom'}, {t: T_DROP + .15, kind: 'clink', gain: .6}, {t: T_DROP + .4, kind: 'clink', gain: .5}, {t: T_DROP + .35, kind: 'sad', gain: .7},
    {t: T_B - .1, kind: 'whoosh', gain: .4},
    ...Array.from({length: 6}, (_, i) => ({t: T_CLIMB + .1 + i * .14, kind: 'clink', gain: .5})), {t: T_UP, kind: 'ding'},
    {t: T_C, kind: 'scratch'}, {t: T_C + .45, kind: 'pop'},
    {t: T_D - .1, kind: 'whoosh', gain: .4}, {t: T_D + .5, kind: 'tick', gain: .6}, {t: T_BEAT, kind: 'impact', gain: .6}, {t: T_BEAT + .15, kind: 'pop'},
    {t: T_REV - 1, kind: 'riser', len: 1}, {t: T_REV - .1, kind: 'whoosh'}, {t: T_REV, kind: 'reveal'},
    ...Array.from({length: 10}, (_, i) => ({t: T_FILL + .1 + i * .1, kind: 'clink', gain: .5})), {t: T_DONE, kind: 'cash'}, {t: T_DONE + .3, kind: 'boing'},
    {t: T_NEXT - .1, kind: 'whoosh', gain: .4}, {t: T_NEXT + .45, kind: 'pop'},
    {t: T_Q - .1, kind: 'whoosh', gain: .4}, {t: T_Q + .15, kind: 'pop'}, {t: T_CTA + .1, kind: 'pop', gain: .7},
  ];

  return {
    duration: DUR, bpm: 112, music: {style: 'bounce'}, cover: 1.3, events,
    frame(t) {
      skyAt(t);
      // ---- camera: gentle drift, push-in while we check the maths, snap back on the reveal
      let dist = 18 - 1.3 * eio(cl(t, T_D, T_REV - .1)) - 1.2 * (1 - eio(cl(t, 0, 2.7)));
      if (t >= T_REV) dist = 18.6 - 1.2 * cl(t, T_REV, T_NEXT);
      cam.position.set(Math.sin(t * .45) * .55, 3.4 + Math.sin(t * .6) * .12, dist);
      cam.lookAt(.1 + (t >= T_D && t < T_REV ? .15 * eio(cl(t, T_D, T_REV - .1)) : 0), 2.0, 0); cam.fov = 38;
      fx.at(t, {from: [0, 3, -10], raysAt: [0, 3.5, -9]}); fx.rays.mat.opacity *= .6;
      const hit = (t0, a = .5, dur = .3) => { const d = t - t0; if (d >= 0 && d < dur) shake(a * (1 - d / dur)); };
      const punch = (t0, f = 3) => { const d = t - t0; if (d >= 0) { cam.fov -= f * Math.exp(-d * 7); cam.updateProjectionMatrix(); } };
      hit(T_DROP, .7); punch(T_DROP, 4); hit(T_C, .35); punch(T_C, 3); hit(T_REV, .8); punch(T_REV, 5); hit(T_DONE, .4); hit(T_BEAT, .25); punch(T_BEAT, 3);
      { const d = t - T_REV; if (d >= 0 && d < .12) flash(.3 * (1 - d / .12)); }
      cam.updateMatrixWorld(); cam.updateProjectionMatrix();   // so pinned labels use THIS frame's camera

      // ---- tower, debris, ghost coins
      tower.at(level(t));
      debrisAt(t);
      ghost.visible = t >= T_C && t < T_REV; ghostMat.opacity = .28 + .16 * Math.sin(t * 6) + .2 * ease(cl(t, T_C, T_C + .3)) + (t >= T_BEAT ? .35 * Math.exp(-(t - T_BEAT) * 4) : 0);
      { const d = t - .9; tower.g.scale.y = d > 0 && d < 1 ? 1 + .06 * Math.exp(-d * 7) * Math.cos(d * 28) : 1; }
      gems.at(t);
      rays2.g.position.set(1, 3.5, -9); rays2.g.lookAt(cam.position); rays2.at(t * 2, t >= T_REV && t < T_NEXT ? .16 * (1 - cl(t, T_NEXT - .5, T_NEXT)) : 0);
      confetti.at(t, t >= T_DONE && t < 16.2 ? T_DONE : 1e9, {center: [.4, 0, -2], spread: 6.5, height: 9, depth: 2});
      shock.at(t, 1.8, [.1, .6], {size: 4}); shock2.at(t, T_DROP, [TX, 0], {size: 5});
      shock3.at(t, .9, [TX, 0], {size: 4}); shock4.at(t, .12, [-1.55, 0], {size: 3.5, dur: .45});

      // ---- hero
      const hz = -1.55, hy = 1.4 * HS + .08;
      const sp = spring(t, {damping: 10, stiffness: 200});
      const hl = land(t, {height: .9, fall: .12});
      hero.g.position.set(hz, hy + hl.y, 0); hero.g.scale.setScalar(HS * (.7 + .3 * sp)); hero.g.rotation.y = .12;
      let mood = 'smug', look = [1, 0], pose = {bob: 1, shades: 1, squash: t < 1 ? hl.squash : 0};
      if (t >= .9 && t < T_HOOK_END) mood = 'grin';
      if (t >= T_HOOK_END && t < T_DROP) { mood = 'happy'; }
      else if (t >= T_DROP && t < T_DROP + .9) { mood = 'shocked'; pose = {bob: 0, shades: 1 - ease(cl(t - T_DROP, 0, .3)), lean: -.4, squash: -.06}; hero.g.position.y = hy + .5 * Math.max(0, Math.sin((t - T_DROP) * 8)) * Math.exp(-(t - T_DROP) * 3); }
      else if (t >= T_DROP + .9 && t < T_CLIMB) { mood = 'worried'; pose = {bob: .6, shades: 0}; }
      else if (t >= T_CLIMB && t < T_UP) { mood = 'determined'; pose = {bob: 1.4, shades: 0, cheer: .25}; }
      else if (t >= T_UP && t < T_C) { mood = 'grin'; pose = {bob: 1, cheer: 1, shades: 0}; }
      else if (t >= T_C && t < T_C + 1) { mood = 'shocked'; pose = {bob: 0, shades: 0, squash: -.05}; hero.g.position.y = hy + .55 * Math.exp(-(t - T_C) * 3) * Math.max(0, Math.sin((t - T_C) * 8)); }
      else if (t >= T_C + 1 && t < T_D) { mood = 'worried'; pose = {bob: .6, shades: 0}; }
      else if (t >= T_D && t < T_REV) { mood = 'determined'; look = [1, 0]; pose = {bob: .8, shades: 0, point: 1}; }
      else if (t >= T_REV && t < T_FILL + .9) { mood = 'shocked'; pose = {bob: 0, shades: 0, squash: -.05}; hero.g.position.y = hy + .5 * Math.exp(-(t - T_REV) * 3) * Math.max(0, Math.sin((t - T_REV) * 8)); }
      else if (t >= T_FILL + .9 && t < T_NEXT) { mood = 'grin'; pose = {bob: 1.2, cheer: t >= T_DONE ? 1 : 0, shades: 0}; }
      else if (t >= T_NEXT) { mood = 'smug'; pose = {bob: 1, shades: ease(cl(t - T_NEXT, .1, .5))}; }
      if (t >= T_NEXT + .5) pose.shades = 1;
      hero.set(mood, t, {look}); hero.pose(t, pose);

      // ---- friend: lands at 1.8 with a ring, nods along, then checks the maths
      const fl = land(t - 1.5, {height: 9, fall: .3});
      friend.g.visible = t >= 1.5;
      friend.g.position.set(.25, 1.1 + fl.y, .8); friend.g.rotation.y = -.15;
      let fm = 'grin', fp = {bob: 1.2};
      if (t >= T_DROP && t < T_B) { fm = 'shocked'; fp = {bob: 0}; }
      else if (t >= T_B && t < T_C) { fm = 'wink'; fp = {bob: 1.2, wave: t > T_UP ? 1 : 0}; }
      else if (t >= T_C && t < T_REV) { fm = 'smug'; fp = {bob: 1, point: t >= T_D ? 1 : 0}; }
      else if (t >= T_REV && t < T_NEXT) { fm = t < T_FILL + .9 ? 'shocked' : 'grin'; fp = {bob: 1, cheer: t >= T_DONE ? 1 : 0}; }
      else if (t >= T_NEXT) { fm = 'happy'; fp = {bob: 1.2}; }
      fp.squash = fl.landed ? fl.squash : (t >= 1.5 ? -.1 : 0);
      friend.set(fm, t, {look: [-1, 0]}); friend.pose(t, fp);

      // ---- text
      const hk = t < T_HOOK_END ? 1 : 1 - cl(t, T_HOOK_END, T_HOOK_END + .25);
      hook.style.display = hk > 0 ? '' : 'none'; hook.style.opacity = hk;
      hook.style.transform = `scale(${1 + (1 - spring(t, {damping: 12, stiffness: 240})) * .15})`;
      const qt = t - T_Q; quest.style.display = qt >= 0 ? '' : 'none';
      if (qt >= 0) { const p = spring(qt, {damping: 11, stiffness: 240}); quest.style.opacity = Math.min(1, qt * 8); quest.style.transform = `scale(${.7 + .3 * p})`; }
      pillAt(t);
      tag.at(t >= T_C + .3 && t < T_REV ? t - T_C - .3 : -1, `${R(short)} short`, new THREE.Vector3(TX - .1, CH * COINS + .5, 1.2), {size: 40, rot: -6});
      slam.at(t - T_REV, `+${needed}%<small>needed to get back</small>`, {out: T_NEXT - T_REV});
      caps.at(t);
      disc.at(t < T_NEXT);
    },
  };
}
