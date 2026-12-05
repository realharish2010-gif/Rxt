// "₹10 lakh wedding vs ₹2 lakh wedding": same love, same ₹10 lakh saved. Dev (silver, turban) spends
// it all on a big wedding. Arjun (gold, flower wreath) spends ₹2 lakh and keeps ₹8 lakh. Ten years later
// (illustration at an ASSUMED 12% a year, compounded yearly) Arjun's ₹8 lakh is ₹24,84,679. Both say
// "best day ever": same love, different counters. All maths computed in code.
export default async function (kit) {
  const {THREE, scene, cam, flash, shake, fmt, rnd, cl, ease, eio, el, canvasTex} = kit;
  const world = await import('/reel3d/world.js');
  const {Buddy, Tower, Confetti, Gems, Person, Shock, land, HookFX, sky, aim, whipCuts, hud, spring, SKIES, T} = world;
  kit.post({bloom: .18, threshold: .95, radius: .35});

  // ------------------------------------------------ the money (all computed here)
  const SAVED = 1000000, BIG = 1000000, SMALL = 200000, KEPT = SAVED - SMALL, RATE = 1.12, YEARS = 10;
  const arjFinal = Math.round(KEPT * Math.pow(RATE, YEARS));
  const lakh1 = v => (v / 1e5).toFixed(1);
  const COIN = 20000;                         // one coin on a tower = ₹20,000
  const DISC = 'Hypothetical example. Illustration at an assumed 12% yearly return, compounded yearly. Real returns vary and aren\'t guaranteed.';

  // ------------------------------------------------ timeline
  const S = {hook: [0, 2.7], setup: [2.7, 6.8], dev: [6.8, 9.0], arj: [9.0, 11.2], lapse: [11.2, 15.4], reveal: [15.4, 18.4], end: [18.4, 21.8]};
  const duration = 21.8, cuts = [6.8, 9.0, 11.2, 18.4];
  const in_ = (t, [a, b]) => t >= a && t < b;
  const lerp = (a, b, p) => a + (b - a) * p;
  const yrs = t => YEARS * cl(t, 12, 15.2);
  const devVal = t => SAVED - BIG * eio(cl(t, 7.3, 8.7));
  const arjVal = t => t < 9.6 ? SAVED : t < 10.5 ? SAVED - SMALL * eio(cl(t, 9.6, 10.5)) : KEPT * Math.pow(RATE, yrs(t));
  const tYear = y => 12 + (y / YEARS) * 3.2;
  const tMile1 = tYear(Math.log(SAVED / KEPT) / Math.log(RATE));   // back to ₹10 lakh
  const tMile2 = tYear(Math.log(2 * SAVED / KEPT) / Math.log(RATE)); // past ₹20 lakh

  // ------------------------------------------------ materials
  const std = (color, o = {}) => new THREE.MeshStandardMaterial({color, roughness: .55, metalness: .08, flatShading: true, ...o});
  const orange = std(0xff5a00, {roughness: .8}), marigold = std(0xffa81f), pink = std(0xff5d8f), cream = std(0xfff1d6), gold = T.gold;

  // ------------------------------------------------ the cast
  const SC = 1.2, FEET = 1.45 * SC;
  const DX = -2.25, AX = 2.25;
  const dev = new Buddy({metal: 'silver', scale: SC, seed: 2});
  const arj = new Buddy({metal: 'gold', shades: true, scale: SC, seed: 1});
  scene.add(dev.g, arj.g);
  // Dev's costume: saffron turban with a gem and plume, plus a gold-and-orange garland ring
  {
    const g = new THREE.Group();
    const dome = new THREE.Mesh(new THREE.SphereGeometry(.88, 14, 9, 0, Math.PI * 2, 0, Math.PI / 2), orange); g.add(dome);
    const band = new THREE.Mesh(new THREE.TorusGeometry(.86, .13, 6, 18), gold); band.rotation.x = Math.PI / 2; g.add(band);
    const jewel = new THREE.Mesh(new THREE.IcosahedronGeometry(.17, 0), T.gem); jewel.position.set(0, .12, .58); g.add(jewel);
    const plume = new THREE.Mesh(new THREE.ConeGeometry(.12, .7, 6), gold); plume.position.set(0, .55, .1); plume.rotation.z = -.35; g.add(plume);
    g.position.set(0, .64, 0); g.scale.set(1, .8, .58); dev.root.add(g);
    const ring = new THREE.Group();
    for (let i = 0; i < 18; i++) { const a = i / 18 * Math.PI * 2; const f = new THREE.Mesh(new THREE.SphereGeometry(.15, 8, 6), i % 2 ? marigold : orange); f.position.set(Math.cos(a) * 1.04, Math.sin(a) * 1.04, .06); ring.add(f); }
    dev.root.add(ring);
  }
  // Arjun's costume: a simple pink-and-white flower wreath
  {
    const ring = new THREE.Group();
    for (let i = 0; i < 14; i++) { const a = i / 14 * Math.PI * 2; const f = new THREE.Mesh(new THREE.SphereGeometry(.14, 8, 6), i % 2 ? pink : cream); f.position.set(Math.cos(a) * 1.03, Math.sin(a) * 1.03, .06); ring.add(f); }
    arj.root.add(ring);
  }

  // towers: 1 coin = ₹20,000 (₹10 lakh = 50 coins)
  const towerD = new Tower({max: 140, r: 1.05, h: .07, metal: 'silver', seed: 5}); towerD.g.position.set(DX, .08, 0);
  const towerA = new Tower({max: 140, r: 1.05, h: .07, metal: 'gold', seed: 3}); towerA.g.position.set(AX, .08, 0);
  scene.add(towerD.g, towerA.g);

  // ------------------------------------------------ the wedding set
  const set = new THREE.Group(); scene.add(set);
  // rug
  const rugGold = new THREE.Mesh(new THREE.PlaneGeometry(12.6, 7.6), std(0xd9a21f, {flatShading: false})); rugGold.rotation.x = -Math.PI / 2; rugGold.position.set(0, .015, -.4); rugGold.receiveShadow = true;
  const rug = new THREE.Mesh(new THREE.PlaneGeometry(12, 7), std(0x8a1230, {flatShading: false})); rug.rotation.x = -Math.PI / 2; rug.position.set(0, .025, -.4); rug.receiveShadow = true;
  set.add(rugGold, rug);
  // arches (mandap): Dev's is huge and packed with flowers, Arjun's is small and simple
  function arch(x, r, flowers, hh) {
    const g = new THREE.Group(); g.position.set(x, 0, -2.6);
    const ring = new THREE.Mesh(new THREE.TorusGeometry(r, .13, 6, 28, Math.PI), gold); ring.position.y = hh; g.add(ring);
    for (const s of [-1, 1]) { const p = new THREE.Mesh(new THREE.CylinderGeometry(.13, .13, hh, 8), gold); p.position.set(s * r, hh / 2, 0); g.add(p); }
    for (let i = 0; i < flowers; i++) {
      const u = i / (flowers - 1); const a = u * Math.PI;
      const f = new THREE.Mesh(new THREE.SphereGeometry(.2 + (i % 3) * .04, 8, 6), [orange, marigold, pink][i % 3]);
      f.position.set(Math.cos(a) * r, hh + Math.sin(a) * r, .1); g.add(f);
    }
    return g;
  }
  set.add(arch(DX, 3.1, 30, 4.4), arch(AX, 2.3, 11, 3.6));
  // fairy lights
  const LN = 3 * 26, lights = new THREE.InstancedMesh(new THREE.SphereGeometry(.1, 6, 5), new THREE.MeshBasicMaterial({color: 0xffffff}), LN);
  { const d = new THREE.Object3D(), c = new THREE.Color(); let k = 0;
    for (const [y0, sag, ph] of [[8.6, 1.3, 0], [7.8, 1.1, .5], [7.0, 1.0, .25]]) for (let i = 0; i < 26; i++) {
      const u = i / 25, x = -11 + u * 22; d.position.set(x, y0 - Math.sin(((u * 3 + ph) % 1) * Math.PI) * sag, -9.5 + ph); d.updateMatrix(); lights.setMatrixAt(k, d.matrix);
      c.set([0xffe08a, 0xff9ec0, 0xfff3c4][(i + k) % 3]); lights.setColorAt(k, c); k++; }
    lights.instanceMatrix.needsUpdate = true; set.add(lights); }
  // balloons (lots for Dev, three for Arjun)
  const BAL = 11, balloons = new THREE.InstancedMesh(new THREE.SphereGeometry(.42, 10, 8), std(0xffffff, {flatShading: false, roughness: .3}), BAL);
  const balPos = []; { const c = new THREE.Color(); for (let i = 0; i < BAL; i++) {
    const dv = i < 8, x = dv ? DX + (i % 2 ? 1 : -1) * (1.9 + rnd() * 1.4) : AX + (i % 2 ? 1 : -1) * (1.7 + (i - 8) * .5); balPos.push({x, y: 4.4 + rnd() * 2.4, z: -1 - rnd() * 1.2, p: rnd() * 6});
    c.set([0xff4d6d, 0xffb020, 0xff8fb1, 0xffd23f, 0xe5463e][i % 5]); balloons.setColorAt(i, c); } }
  set.add(balloons);
  // hearts: same love (rise above whoever the camera is on)
  const heartShape = new THREE.Shape(); heartShape.moveTo(0, -.5); heartShape.bezierCurveTo(-.95, .1, -.5, .85, 0, .38); heartShape.bezierCurveTo(.5, .85, .95, .1, 0, -.5);
  const hGeo = new THREE.ExtrudeGeometry(heartShape, {depth: .25, bevelEnabled: true, bevelSize: .06, bevelThickness: .05, bevelSegments: 2}); hGeo.center();
  const HN = 7, hearts = new THREE.InstancedMesh(hGeo, new THREE.MeshStandardMaterial({color: 0xff4d7d, emissive: 0xff2d63, emissiveIntensity: .5, roughness: .35}), HN);
  hearts.frustumCulled = false; scene.add(hearts);
  // guests
  const crowd = [];
  [[-4.7, .6], [-3.9, 1.6], [-.55, 1.0], [.3, 2.0], [-4.3, -.9], [-.2, -.8]].forEach(([x, z], i) => { const p = new Person({seed: i + 3, scale: 1.1}); p.g.position.set(x, 0, z); scene.add(p.g); crowd.push(p); });
  const guestsA = [[4.9, 1.2], [1.0, 1.4]].map(([x, z], i) => { const p = new Person({seed: i + 20, scale: 1.1}); p.g.position.set(x, 0, z); scene.add(p.g); return p; });

  const gems = new Gems({n: 26}); scene.add(gems.g);
  const hype = new HookFX({hits: [0, .9, 1.8], burst: false});
  const shockD = new Shock(), shockA = new Shock(); scene.add(shockD.g, shockA.g);
  const partyDev = new Confetti({n: 60, seed: 4});
  const rays = new world.Rays({color: '#fff6c8'}); scene.add(rays.g); scene.add(partyDev.g);
  const miniBurst = new Confetti({n: 40, seed: 12}); scene.add(miniBurst.g);
  const bigBurst = new Confetti({n: 150, seed: 7}); scene.add(bigBurst.g);

  // ------------------------------------------------ the sky: a new warm mandap look, then RXT green for the money
  SKIES.mandap = {stops: ['#4a0d3a', '#7a1646', '#b3304f'], ground: 0x3a1030, fog: 0x7a1646, sun: 2.2, amb: .95, rim: 0xffb3d1, ui: 'dark'};
  SKIES.mandap.tex = canvasTex(4, 512, (g, w, h) => { const gr = g.createLinearGradient(0, 0, 0, h); SKIES.mandap.stops.forEach((c, i) => gr.addColorStop(i / 2, c)); g.fillStyle = gr; g.fillRect(0, 0, w, h); });

  // ------------------------------------------------ HUD
  const h = hud();
  const css = document.createElement('style');
  css.textContent = `.wh .duo .v{font-size:66px;letter-spacing:-2px}.wh .duo .n{font-size:38px}.wh .duo .s{font-size:30px}.wh .pl{font-size:24px;padding:8px 16px}
  .hk{position:absolute;left:30px;right:30px;top:190px;text-align:center;font-family:'Archivo Black';color:#fff;text-shadow:0 8px 0 rgba(0,0,0,.28),0 14px 40px rgba(0,0,0,.5);transform-origin:50% 30%}
  .hk .k{font:900 54px Inter;letter-spacing:8px;color:#ffe9b0}.hk .a{font-size:150px;line-height:1.02;color:#FFC83D}.hk .b{font-size:118px;line-height:1.05}.hk .b i{font-style:normal;font-size:64px;color:#ff9ec0;margin-right:14px}
  .pillx{position:absolute;left:0;right:0;text-align:center}.pillx span{display:inline-block;font:900 50px Inter;padding:16px 38px;border-radius:44px;background:#FFC83D;color:#1b1406;box-shadow:0 10px 30px rgba(0,0,0,.35)}
  .pillx.f span{font-size:36px;background:#fff;padding:12px 30px}`;
  document.head.appendChild(css);
  const hk = el('div', 'hk', h.root, `<div class="k">WEDDING:</div><div class="a">₹10 LAKH</div><div class="b"><i>vs</i>₹2 LAKH</div>`);
  const duo = h.duo({top: 215}); h.root.querySelector('.duo').style.top = '282px';
  const vs = h.vs(), tag = h.tag(), bubD = h.bubble(), bubA = h.bubble();
  const rw = h.rewind('▶▶ 10 YEARS LATER'); h.root.querySelector('.rw').style.top = '540px';
  const disc = h.disclaimer(DISC, {top: 1440}); const discEl = h.root.querySelector('.disc'); discEl.style.fontSize = '26px'; discEl.style.opacity = '.9';
  const slam = h.slam({top: 250, size: 128});
  const caps = h.captions([
    [2.8, 4.8, 'Same love. Same ₹10 lakh.', {hl: ['love.', '₹10', 'lakh.']}],
    [4.8, 6.8, 'Who\'s richer in 10 years?', {hl: ['richer']}],
    [6.9, 9.0, 'Dev goes BIG.', {hl: ['BIG.']}],
    [9.1, 11.1, 'Arjun keeps it small.', {green: ['small.']}],
    [15.7, 18.2, `₹${lakh1(arjFinal)} lakh apart.`, {hl: [`₹${lakh1(arjFinal)}`]}],
  ], {top: 1290});
  const capEnd = h.captions([[18.5, 21.8, 'Which wedding are you?', {hl: ['wedding']}]], {top: 1160});
  const cta = el('div', 'pillx', h.root, '<span>Comment DEV or ARJUN</span>'); cta.style.top = '1450px';
  const fol = el('div', 'pillx f', h.root, '<span>Follow RXT for better financial health</span>'); fol.style.top = '1560px';
  fol.style.top = '1410px'; cta.style.top = '1290px';

  // ------------------------------------------------ sound
  const events = [
    ...hype.events(), {t: .25, kind: 'thunk'}, {t: .9, kind: 'thunk'}, {t: 1.8, kind: 'pop'},
    {t: 2.62, kind: 'whoosh', gain: .5}, {t: 2.7, kind: 'pop'}, {t: 2.85, kind: 'tick'}, {t: 4.8, kind: 'pop'},
    {t: 6.7, kind: 'whoosh'}, {t: 6.85, kind: 'impact', gain: .6}, {t: 7.3, kind: 'cash'}, {t: 7.7, kind: 'cash', gain: .6}, {t: 8.1, kind: 'cash', gain: .6},
    {t: 8.75, kind: 'sad', gain: .6}, {t: 8.9, kind: 'whoosh'}, {t: 9.05, kind: 'thunk'}, {t: 9.7, kind: 'cash', gain: .6}, {t: 10.4, kind: 'pop'},
    {t: 10.95, kind: 'whoosh'}, {t: 11.0, kind: 'riser', len: .9},
    ...Array.from({length: 10}, (_, i) => ({t: tYear(i + 1) - .02, kind: 'tick', gain: .35})),
    {t: tMile1, kind: 'ding'}, {t: tMile2, kind: 'ding'}, {t: 13.0, kind: 'pop'},
    {t: 14.85, kind: 'riser', len: .55}, {t: 15.4, kind: 'reveal'}, {t: 15.45, kind: 'boom', gain: .6}, {t: 15.9, kind: 'cash'}, {t: 16.5, kind: 'pop'},
    {t: 18.3, kind: 'whoosh'}, {t: 18.5, kind: 'pop'}, {t: 19.2, kind: 'pop'}, {t: 20.0, kind: 'ding', gain: .6},
  ];

  // ------------------------------------------------ frame
  const dm = new THREE.Object3D();
  function frame(t) {
    const whipX = whipCuts(t, cuts);
    const dv = devVal(t), av = arjVal(t), y = yrs(t);
    const mandap = t < S.lapse[0];

    // sky and set visibility
    if (t < S.lapse[0]) sky('mandap'); else sky('studio', {from: 'mandap', mix: cl(t, S.lapse[0], S.lapse[0] + .25)});
    set.visible = mandap; gems.at(t); gems.g.visible = true;
    crowd.forEach(p => { p.g.visible = t >= 6.8 && t < 9.0; p.at(t, {dance: 1}); });
    guestsA.forEach(p => { p.g.visible = t >= 9.0 && t < 11.2; p.at(t, {dance: .4}); });
    // balloons bob
    for (let i = 0; i < BAL; i++) { const b = balPos[i]; dm.position.set(b.x, b.y + Math.sin(t * 1.5 + b.p) * .2, b.z); dm.rotation.set(0, 0, 0); dm.scale.setScalar(1); dm.updateMatrix(); balloons.setMatrixAt(i, dm.matrix); }
    balloons.instanceMatrix.needsUpdate = true;

    // towers
    const lvD = dv / COIN, lvA = av / COIN;
    const growing = t >= 12 && t < 15.2;
    const topD = towerD.at(Math.floor(lvD + 1e-6));
    const topA = towerA.at(growing ? lvA : Math.floor(lvA + 1e-6) + (t > 10.5 && t < 12 ? 0 : 0));
    // characters
    const ld = land(t + .15, {height: 1.3, fall: .4}), la = land(t - .5, {height: 1.2, fall: .4});
    const slideA = t < .9 ? (1 - ease(cl(t, .5, .9))) * 7 : 0;
    const devY = (t < 2 ? ld.y : 0) + (topD + FEET);
    const arjY = (t < 2 ? la.y : 0) + (topA + FEET);
    dev.g.position.set(DX, devY, 0); arj.g.position.set(AX + slideA, arjY, 0);
    shockD.at(t, .25, [DX, 0], {size: 3}); shockA.at(t, .9, [AX, 0], {size: 3});

    // moods
    let dMood = 'happy', aMood = 'happy', dLook = [0, 0], aLook = [0, 0], dPose = {}, aPose = {}, shadesP = 0;
    if (t < 2.7) { dMood = t < 1 ? 'grin' : 'happy'; aMood = 'grin'; dLook = [1, 0]; aLook = [-1, 0]; }
    else if (t < 4.8) { dMood = 'happy'; aMood = 'happy'; dLook = [1, 0]; aLook = [-1, 0]; dPose = {wave: 1}; }
    else if (t < 6.8) { dMood = 'wink'; aMood = 'smug'; dLook = [1, 1]; aLook = [-1, 1]; }
    else if (t < 9.0) { dMood = t < 8.1 ? 'grin' : t < 8.9 ? 'shocked' : 'happy'; dLook = [0, 0]; dPose = {cheer: t < 8.0 ? 1 : 0}; }
    else if (t < 11.2) { aMood = t < 9.6 ? 'happy' : t < 10.5 ? 'worried' : 'determined'; aLook = [0, 0]; aPose = {hold: 0}; }
    else if (t < 15.4) {
      dMood = t < 12.6 ? 'bored' : t < 14.5 ? 'worried' : 'shocked'; dLook = [1, 1];
      aMood = t < tMile1 ? 'determined' : t < tMile2 ? 'happy' : 'smug'; aLook = [-1, 0];
      aPose = {cheer: Math.abs(t - tMile1) < .5 || Math.abs(t - tMile2) < .5 ? 1 : 0};
      dPose = {bob: .5};
    }
    else if (t < 18.4) { dMood = 'shocked'; aMood = t < 16.2 ? 'grin' : 'smug'; aPose = {cheer: t < 16.2 ? 1 : 0}; shadesP = cl(t, 15.9, 16.3); aLook = [0, 1]; dLook = [1, 1]; }
    else { dMood = 'sad'; aMood = t < 20.4 ? 'smug' : 'wink'; shadesP = 1; aPose = {wave: t > 20.4 ? 1 : 0}; }
    if (t < 2) { dPose = {...dPose, squash: ld.squash}; aPose = {...aPose, squash: la.squash}; }
    if (t > 6.8 && t < 9.0 && lvD < 1) dPose = {...dPose, bob: .6};
    dev.set(dMood, t, {look: dLook}).pose(t, dPose);
    arj.set(aMood, t, {look: aLook}).pose(t, {...aPose, shades: shadesP});

    // camera
    let focusX = 0;
    if (in_(t, S.hook)) { const p = ease(cl(t, 0, 2.7)); aim([whipX, 6.2, 23 - p * 1.4], [0, 5.6, 0]); }
    else if (in_(t, S.setup)) { const p = eio(cl(t, 2.7, 6.8)); aim([whipX, 6.0 - p * .3, 21.6 - p * 1.2], [0, 5.5, 0]); }
    else if (in_(t, S.dev)) { const p = ease(cl(t, 6.8, 9)); const ly = lerp(5.6, topD + 1.3, p); focusX = DX; aim([whipX + DX + .6 - p * .6, ly + .6, 15 - p * 1.0], [DX, ly, 0]); }
    else if (in_(t, S.arj)) { const p = ease(cl(t, 9, 11.2)); const ly = 4.8 + (topA - 3.2) * .5; focusX = AX; aim([whipX + AX - .5 + p * .5, ly + .7, 15.6 - p * .8], [AX, ly, 0]); }
    else if (in_(t, S.lapse)) { const look = 4.4 + topA * .5, D = 20 + topA * 1.0; focusX = 0; aim([whipX, look + .6, D], [0, look, 0]); }
    else if (in_(t, S.reveal)) { const p = eio(cl(t, 15.4, 16.8)); const look = lerp(4.4 + topA * .5, topA + .3, p), D = lerp(20 + topA * 1.0, 17.5, p); focusX = AX; aim([whipX + lerp(0, AX - .8, p), look + .6, D], [lerp(0, AX, p), look, 0]); }
    else { const p = eio(cl(t, 18.4, 19.3)); const yy = topA + FEET; focusX = AX; aim([whipX + AX + lerp(.4, .2, p), yy + .3, lerp(17.5, 15, p)], [AX, yy - .5, 0]); }
    cam.updateMatrixWorld();

    // hearts (same love)
    const hOn = t >= 2.7 && t < 6.8, hx = t < 6.8 ? 0 : focusX;
    hearts.visible = hOn;
    if (hOn) for (let i = 0; i < HN; i++) {
      const ph = ((t * .42 + i / HN) % 1), side = i % 2 ? 1 : -1;
      dm.position.set(hx + side * (t < 6.8 ? 2.25 : 1.9) + Math.sin(ph * 6 + i) * .5, (t < 6.8 ? 7.4 : topD + 4.8 + (t >= 9 ? topA - topD : 0)) + ph * 2.4 - 1.5, 1.2); dm.rotation.set(0, Math.sin(t * 2 + i) * .6, side * .15);
      dm.scale.setScalar(.55 * Math.sin(ph * Math.PI) * Math.min(1, (t - 2.7) * 2)); dm.updateMatrix(); hearts.setMatrixAt(i, dm.matrix); }
    hearts.instanceMatrix.needsUpdate = true;

    // confetti
    partyDev.at(t, in_(t, S.dev) ? 6.9 : 99, {center: [DX, 0, 0], spread: 4.2, height: 7.5});
    rays.g.position.set(AX, topA + 1, -7); rays.g.lookAt(cam.position); rays.at(t * 2, t >= 15.4 ? .13 : t >= 11.4 ? .08 : 0); partyDev.g.visible = in_(t, S.dev);
    bigBurst.at(t, t >= 15.4 ? 15.4 : 99, {center: [lerp(.4, AX, .5), topA + 2, 0], spread: 5.5, height: 11}); bigBurst.g.visible = t >= 15.4 && t < 18.4;
    const mt = t >= tMile2 ? tMile2 : tMile1;
    miniBurst.at(t, t >= tMile1 && t < tMile1 + 2 || t >= tMile2 && t < tMile2 + 2 ? mt : 99, {center: [AX, topA + 1, 1], spread: 3, height: 5});
    miniBurst.g.visible = (t >= tMile1 && t < tMile1 + 1.8) || (t >= tMile2 && t < tMile2 + 1.8);

    // the opening hits
    hype.at(t);
    // ---- text
    // hook (text is up at 0.0, springs in from 1.12 scale, stays still after)
    hk.style.display = t < 2.7 ? '' : 'none';
    hk.style.transform = `scale(${1 + .12 * Math.max(0, 1 - t / .25)})`;
    vs.at(t >= 1.8 && t < 6.8 ? t - 1.8 : -1, new THREE.Vector3(0, 5.9, 0.5));
    // duo counters
    const done = t >= 15.4;
    const showDuo = t >= 2.7 && t < 15.4;
    let label = 'SAVED FOR THE WEDDING';
    if (t >= 6.8 && t < 11.2) label = 'AFTER THE WEDDING'; else if (t >= 11.2) label = `YEAR ${Math.floor(y + 1e-6)}`;
    const aPill = t < 9.6 ? '' : t < 11.2 ? 'KEEPS ₹8 LAKH' : av >= 2 * SAVED ? 'PAST ₹20 LAKH' : av >= SAVED ? 'BACK TO ₹10 LAKH' : 'GROWING';
    const dPill = t < 6.8 ? '' : dv < 1 ? 'ALL SPENT' : 'PARTY MODE';
    duo.at(showDuo ? t - 2.7 : -1, [
      {name: 'DEV', value: fmt(Math.round(dv), '₹'), sub: t < 6.8 ? '' : 'wedding: ₹10 lakh', pill: dPill, pillColor: dv < 1 ? '#FF5A5A' : '#8b5cf6', color: '#ffffff'},
      {name: 'ARJUN', value: fmt(Math.round(av), '₹'), sub: t < 9.0 ? '' : 'wedding: ₹2 lakh', pill: aPill, pillColor: '#1f9e63'},
    ], {label});
    rw.at(t >= 11.2 && t < 12 ? 1 - cl(t, 11.55, 12.0) : 0, t);
    discEl.style.top = t < 15.4 ? '590px' : '1450px';
    disc.at(t >= 12 && t < 18.4);
    caps.at(t); capEnd.at(t);
    slam.at(t >= 15.4 && t < 18.4 ? t - 15.4 : -1, `${fmt(arjFinal, '₹')}<small>Arjun's ₹8 lakh, 10 years later</small>`, {out: 3.0});
    tag.at(t >= 16.5 && t < 18.4 ? t - 16.5 : -1, 'DEV: ₹0', new THREE.Vector3(AX, topA - 1.3, 1.3), {bg: '#FF4D4D', rot: -8, size: 46});
    bubD.at(t >= 12.2 && t < 14.4 ? t - 12.2 : -1, 'Best day ever!', dev.top(2.0));
    bubA.at(t >= 19.7 ? t - 19.7 : -1, 'Same here!', arj.top(1.5));
    const ct = t - 19.2, ft = t - 20.0;
    cta.style.display = t >= 19.2 ? '' : 'none'; cta.style.transform = `scale(${spring(ct, {damping: 10, stiffness: 260})})`;
    fol.style.display = t >= 20.0 ? '' : 'none'; fol.style.transform = `scale(${spring(ft, {damping: 11, stiffness: 240})})`;

    // juice
    if (t >= 6.8 && t < 7.0) shake(.5 * (1 - (t - 6.8) / .2));
    if (t >= 8.7 && t < 8.9) shake(.3);
    if (Math.abs(t - 15.4) < .05) { shake(.9); flash(.4); }
    if (t >= 11.2 && t < 11.3) flash(.25);
    if (t >= 9.0 && t < 9.1) flash(.15);
  }
  return {duration, bpm: 120, music: {style: 'bounce'}, cover: 1.95, cuts, events, frame};
}
