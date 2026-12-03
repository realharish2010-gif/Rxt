// "Nobody: / Me at 25:" — a calm coin buddy on a night rooftop, sipping chai, watching ₹3,000 a
// month compound (at an ASSUMED 12% a year, compounded monthly) from age 25 to 60. The counter
// and the coin tower beside him crawl, then sprint; his friend panics; he just sips chai.
// One reveal (the crore figure at 60), sunrise, shades drop, "Starting NOW… or LATER?".
// All money maths below is computed in code.
export default async function (kit) {
  const {THREE, scene, cam, flash, shake, fmt, cl, ease, eio, canvasTex} = kit;
  const world = await import('/reel3d/world.js');
  const {Buddy, Tower, Confetti, Shock, HookFX, sky, aim, whipCuts, hud, spring, T} = world;
  kit.post({bloom: .16, threshold: .93, radius: .35});

  // ---------------- the maths: ₹3,000 at the start of every month, 1% a month (12% a year, monthly)
  const SIP = 3000, RATE = .12, MONTHS = 35 * 12;
  const bal = [0], put = [0];
  for (let m = 1; m <= MONTHS; m++) { bal.push((bal[m - 1] + SIP) * (1 + RATE / 12)); put.push(m * SIP); }
  const FINAL = bal[MONTHS], PUT = put[MONTHS];
  const crore = v => (v / 1e7).toFixed(2), lakh = v => +(v / 1e5).toFixed(1);
  const FINAL_TXT = `₹${crore(FINAL)} CRORE`, PUT_TXT = `₹${lakh(PUT)} lakh`;

  // ---------------- timeline
  const S = {hook: [0, 2.7], calm: [2.7, 10], sprint: [10, 12.4], chai: [12.4, 14.4], reveal: [14.4, 17.2], end: [17.2, 21]};
  const duration = 21, cuts = [12.4, 14.4, 17.2];
  const in_ = (t, [a, b]) => t >= a && t < b;
  const lerp = (a, b, p) => a + (b - a) * p;
  // months elapsed: slow at first, faster later (the value itself also speeds up by compounding)
  const KEYS = [[2.7, 0], [5.2, 24], [7.6, 84], [10.0, 180], [12.4, 324], [14.4, 420]];
  const monthAt = t => {
    if (t <= KEYS[0][0]) return 0; if (t >= 14.4) return MONTHS;
    for (let i = 1; i < KEYS.length; i++) if (t < KEYS[i][0]) {
      const [a, ma] = KEYS[i - 1], [b, mb] = KEYS[i]; let p = (t - a) / (b - a); if (i === KEYS.length - 1) p = ease(p) * .3 + p * .7;
      return ma + (mb - ma) * p;
    }
    return MONTHS;
  };
  const valAt = m => { const i = Math.floor(m), f = m - i; return i >= MONTHS ? FINAL : lerp(bal[i], bal[i + 1], f); };
  // milestone crossing times (for pills and sounds)
  const MILES = [[1e6, '₹10 LAKH'], [5e6, '₹50 LAKH'], [1e7, '₹1 CRORE']].map(([v, label]) => {
    let tt = 99; for (let t = 2.7; t < 14.5; t += .01) if (valAt(monthAt(t)) >= v) { tt = t; break; } return {v, label, t: tt};
  });

  // ---------------- the set: a rooftop at night, a city skyline, string lights
  const HX = -.7, TX = 1.75, FX = -2.55;
  const winTex = canvasTex(128, 256, (g, w, h) => {
    g.fillStyle = '#000'; g.fillRect(0, 0, w, h); let s = 7;
    const r = () => ((s = (s * 16807) % 2147483647) - 1) / 2147483646;
    for (let y = 8; y < h - 8; y += 20) for (let x = 8; x < w - 8; x += 20) if (r() > .68) { g.fillStyle = r() > .3 ? '#ffd88a' : '#9fd6ff'; g.fillRect(x, y, 10, 12); }
  });
  winTex.wrapS = winTex.wrapT = THREE.RepeatWrapping;
  const city = new THREE.Group(); scene.add(city);
  const bcols = [0x1e2a55, 0x262d5e, 0x1b2448, 0x2c2a5a, 0x203a5a];
  for (let i = 0; i < 22; i++) {
    const w = 2.5 + (i * 37 % 5) * .6, hgt = 6 + ((i * 53) % 11) * 1.6, x = -30 + i * 2.9 + ((i * 17) % 3) - 1, z = -26 - ((i * 29) % 4) * 3.5;
    const tex = winTex.clone(); tex.needsUpdate = true; tex.repeat.set(w / 3, hgt / 6);
    const m = new THREE.Mesh(new THREE.BoxGeometry(w, hgt, 3), new THREE.MeshStandardMaterial({color: bcols[i % bcols.length], emissive: 0xffffff, emissiveMap: tex, emissiveIntensity: .5, flatShading: true}));
    m.position.set(x, hgt / 2 - 2, z); city.add(m);
  }
  const moon = new THREE.Mesh(new THREE.IcosahedronGeometry(1.8, 1), new THREE.MeshBasicMaterial({color: 0xf4f1e4, fog: false})); moon.position.set(-9, 22, -45); scene.add(moon);
  const spts = []; for (let i = 0; i < 300; i++) spts.push(Math.sin(i * 12.9898) * 50, 10 + Math.abs(Math.sin(i * 78.233)) * 45, -48 - Math.abs(Math.sin(i * 3.1)) * 8);
  const sg = new THREE.BufferGeometry(); sg.setAttribute('position', new THREE.Float32BufferAttribute(spts, 3));
  const stars = new THREE.Points(sg, new THREE.PointsMaterial({color: 0xffffff, size: .18, fog: false, transparent: true, opacity: .9})); scene.add(stars);
  const std = (c, o = {}) => new THREE.MeshStandardMaterial({color: c, roughness: .7, flatShading: true, ...o});
  // parapet wall at the back of the roof
  const wall = new THREE.Mesh(new THREE.BoxGeometry(40, 1.2, .6), std(0x4a4f72)); wall.position.set(0, .6, -3.4); wall.receiveShadow = wall.castShadow = true; scene.add(wall);
  const cap = new THREE.Mesh(new THREE.BoxGeometry(40, .16, .8), std(0x6a6f95)); cap.position.set(0, 1.28, -3.4); scene.add(cap);
  // rug
  const rug = new THREE.Mesh(new THREE.CircleGeometry(2.3, 28), std(0xc0533f)); rug.rotation.x = -Math.PI / 2; rug.position.set(HX + .4, .02, .3); rug.receiveShadow = true; scene.add(rug);
  const rug2 = new THREE.Mesh(new THREE.RingGeometry(1.7, 1.9, 28), std(0xf2c94c)); rug2.rotation.x = -Math.PI / 2; rug2.position.set(HX + .4, .03, .3); scene.add(rug2);
  // potted plants on the roof
  const plants = [[-4.6, -2.4, 1.2], [4.3, -2.5, 1], [-6.4, -2.6, .9]].map(([x, z, s]) => {
    const g = new THREE.Group(); g.position.set(x, 0, z); g.scale.setScalar(s);
    const pot = new THREE.Mesh(new THREE.CylinderGeometry(.5, .38, .8, 8), std(0xb5653a)); pot.position.y = .4; g.add(pot);
    for (let k = 0; k < 5; k++) { const lf = new THREE.Mesh(new THREE.ConeGeometry(.22, 1.3, 5), std(0x2fa866)); lf.position.set(Math.sin(k * 1.3) * .2, 1.3, Math.cos(k * 1.3) * .2); lf.rotation.set(Math.cos(k * 1.3) * .5, 0, -Math.sin(k * 1.3) * .5); g.add(lf); }
    g.traverse(o => { if (o.isMesh) o.castShadow = true; }); scene.add(g); return g;
  });
  // string lights: two drooping strands between poles
  const bulbs = [];
  const bulbCols = [0xffd36b, 0xff8a5c, 0x5cffb0, 0xffd36b, 0x9fd6ff];
  for (const [z, x0, x1, y0, sag] of [[-2.9, -6, 6, 4.6, 1.1], [-6, -10, 10, 6.4, 1.4]]) {
    for (const px of [x0, x1]) { const pole = new THREE.Mesh(new THREE.CylinderGeometry(.07, .07, y0, 6), std(0x2b2b38)); pole.position.set(px, y0 / 2, z); scene.add(pole); }
    const n = 22;
    for (let i = 0; i <= n; i++) {
      const u = i / n, x = lerp(x0, x1, u), y = y0 - sag * 4 * u * (1 - u);
      const m = new THREE.MeshStandardMaterial({color: 0xffffff, emissive: bulbCols[i % bulbCols.length], emissiveIntensity: 0});
      const b = new THREE.Mesh(new THREE.SphereGeometry(.11, 8, 6), m); b.position.set(x, y - .12, z); scene.add(b); bulbs.push({m, u, i});
    }
  }
  // beanbag (RXT green)
  const bean = new THREE.Mesh(new THREE.IcosahedronGeometry(1.25, 2), std(0x15935a, {roughness: .8})); bean.scale.set(1.25, .62, 1.05); bean.position.set(HX, .62, 0); bean.castShadow = bean.receiveShadow = true; scene.add(bean);

  // ---------------- the cast
  const hero = new Buddy({metal: 'gold', shades: true, scale: 1, seed: 1});
  const bro = new Buddy({metal: 'silver', hat: 'beanie', scale: 1, seed: 2});
  scene.add(hero.g, bro.g);
  // chai glass (left hand) with steam, phone (right hand)
  const chai = new THREE.Group();
  const glass = new THREE.Mesh(new THREE.CylinderGeometry(.27, .2, .52, 10, 1, true), new THREE.MeshStandardMaterial({color: 0xffffff, transparent: true, opacity: .35, roughness: .1, side: THREE.DoubleSide})); chai.add(glass);
  const tea = new THREE.Mesh(new THREE.CylinderGeometry(.25, .19, .42, 10), std(0xc9782c, {roughness: .35})); tea.position.y = -.04; chai.add(tea);
  const foam = new THREE.Mesh(new THREE.CylinderGeometry(.25, .25, .04, 10), std(0xe8c38a)); foam.position.y = .18; chai.add(foam);
  chai.position.set(.05, -.86, .28); hero.arms[0].add(chai);
  const steam = [0, 1, 2].map(i => { const s = new THREE.Mesh(new THREE.SphereGeometry(.1, 8, 6), new THREE.MeshBasicMaterial({color: 0xffffff, transparent: true, opacity: .5, depthWrite: false})); scene.add(s); return s; });
  const phoneTex = canvasTex(120, 220, (g, w, h) => {
    g.fillStyle = '#0d3d28'; g.fillRect(0, 0, w, h); g.strokeStyle = '#5CFFB0'; g.lineWidth = 7; g.beginPath();
    for (let i = 0; i <= 20; i++) { const x = 12 + i / 20 * (w - 24), y = h - 30 - Math.pow(i / 20, 3.2) * (h - 70); i ? g.lineTo(x, y) : g.moveTo(x, y); } g.stroke();
    g.fillStyle = '#FFC83D'; g.font = 'bold 34px sans-serif'; g.textAlign = 'center'; g.fillText('₹', w / 2, 40);
  });
  const phone = new THREE.Group();
  const pbody = new THREE.Mesh(new THREE.BoxGeometry(.34, .58, .05), std(0x15181f)); phone.add(pbody);
  const pscr = new THREE.Mesh(new THREE.PlaneGeometry(.29, .52), new THREE.MeshBasicMaterial({map: phoneTex})); pscr.position.z = .03; phone.add(pscr);
  phone.position.set(-.05, -.82, .2); phone.rotation.set(-.2, 0, -.2); hero.arms[1].add(phone);
  hero.g.traverse(o => { if (o.isMesh) o.castShadow = true; });

  const tower = new Tower({max: 210, r: .78, h: .12, seed: 4}); tower.g.position.set(TX, 0, -.5); scene.add(tower.g);
  const LEV0 = 3, levelOf = v => LEV0 + (210 - LEV0 - 2) * v / FINAL;
  const shock = new Shock({color: 0xffe7a0}); scene.add(shock.g);
  const conf = new Confetti({n: 150, seed: 6}); scene.add(conf.g);
  const conf2 = new Confetti({n: 70, seed: 9}); scene.add(conf2.g);
  const hype = new HookFX({hits: [0, .9, 1.8], burst: false, punch: 3.5, flash: .22, shake: .35});

  // ---------------- HUD
  const h = hud();
  const hook = h.slam({top: 300, size: 150});
  const counter = h.counter({top: 215});
  const big = h.slam({top: 300, size: 132});
  const bub = h.bubble();
  const tag = h.tag();
  const disc = h.disclaimer('Illustration at an assumed 12% yearly return (₹3,000 a month, compounded monthly). Real returns vary and aren\'t guaranteed.', {top: 1425});
  const caps = h.captions([
    [2.9, 5.2, '*calmly watching ₹3,000 a month grow*', {hl: ['₹3,000']}],
    [5.2, 7.6, 'Guess the total at 60 👀', {hl: ['60']}],
    [7.6, 10.0, 'Years go by. Still calm.', {green: ['calm.']}],
    [10.0, 12.4, 'Then it starts sprinting…', {hl: ['sprinting…']}],
    [12.4, 14.35, 'Me: *sips chai*', {hl: ['chai*']}],
    [15.3, 17.2, `I only put in ${PUT_TXT}.`, {hl: [PUT_TXT.split(' ')[0]]}],
  ], {top: 1250});
  const endQ = h.slam({top: 250, size: 92, color: '#ffffff'});
  // soft dark band behind the top text so it reads over the lit city
  const shade = document.createElement('div'); shade.style.cssText = 'position:absolute;left:0;right:0;top:0;height:760px;background:linear-gradient(rgba(5,8,30,.55),rgba(5,8,30,0))';
  h.root.prepend(shade);
  const bubEl = h.root.querySelector('.bub');
  h.root.querySelector('.disc').style.cssText += ';opacity:.95;font-weight:600;text-shadow:0 0 6px rgba(0,0,0,.9),0 2px 4px rgba(0,0,0,.8)';
  const pill = h.slam({top: 520, size: 46, color: '#1b1406'});
  pill.el.style.cssText += ';left:170px;right:170px;background:#FFC83D;border-radius:44px;padding:16px 0;font-family:Inter;font-weight:900;letter-spacing:0';
  const follow = h.slam({top: 640, size: 40, color: '#ffffff'});
  follow.el.style.cssText += ';font-family:Inter;font-weight:800;letter-spacing:0;text-shadow:0 3px 12px rgba(0,0,0,.6)';

  // ---------------- sound
  const events = [
    ...hype.events(), {t: .92, kind: 'clink'}, {t: 1.82, kind: 'ding', gain: .6},
    {t: 2.6, kind: 'whoosh', gain: .5}, {t: 2.72, kind: 'pop'}, {t: 2.95, kind: 'pop', gain: .5},
    ...[3.4, 4.1, 4.8, 5.6, 6.3, 7.0, 7.8, 8.5, 9.2].map(t => ({t, kind: 'clink', gain: .45})),
    {t: 5.2, kind: 'tick'}, {t: 5.25, kind: 'pop'}, {t: 7.55, kind: 'whoosh', gain: .5}, {t: 7.65, kind: 'pop'}, {t: 8.45, kind: 'pop'},
    {t: 10.0, kind: 'riser', len: 2.3}, {t: 10.05, kind: 'pop'}, {t: 10.95, kind: 'pop'},
    ...MILES.filter(m => m.t < 14.4).map(m => ({t: +m.t.toFixed(2), kind: 'cash', gain: .7})),
    {t: 12.3, kind: 'whoosh'}, {t: 12.42, kind: 'scratch', gain: .7},
    {t: 13.3, kind: 'riser', len: 1.1}, {t: 14.3, kind: 'whoosh'}, {t: 14.4, kind: 'reveal'}, {t: 14.42, kind: 'boom', gain: .7},
    {t: 15.3, kind: 'pop'}, {t: 16.15, kind: 'whoosh', gain: .4}, {t: 16.45, kind: 'boing', gain: .6},
    {t: 17.1, kind: 'whoosh'}, {t: 17.45, kind: 'pop'}, {t: 18.3, kind: 'pop'}, {t: 19.1, kind: 'ding'}, {t: 19.8, kind: 'pop', gain: .5},
    {t: 20.75, kind: 'whoosh', gain: .5},
  ];

  const tmpV = new THREE.Vector3();
  function frame(t) {
    const m = monthAt(t), v = valAt(m), age = 25 + Math.floor(m / 12);
    const growing = t >= 2.7 && t < 14.4;
    const lev = levelOf(v) + (growing ? (t * (m > 200 ? 9 : 3)) % 1 * .98 : 0);
    const top = tower.at(t < .9 ? 0 : t < 2.7 ? 1 + ease(cl(t, .55, .9)) * 0 : lev);
    const whipX = whipCuts(t, cuts);

    // ---------- sky: night until the payoff, then sunrise
    if (t < S.reveal[0]) sky('night');
    else sky('dusk', {from: 'night', mix: ease(cl(t, 14.4, 15.4))});
    const sunrise = t >= 14.4 ? ease(cl(t, 14.4, 15.4)) : 0;
    stars.material.opacity = .9 * (1 - sunrise); stars.visible = sunrise < 1; moon.visible = sunrise < .6;
    const cityOn = t < 1.8 ? .18 : lerp(.18, 1, ease(cl(t, 1.8, 2.2)));
    city.children.forEach(b => b.material.emissiveIntensity = .5 * cityOn * (1 - sunrise * .6));
    const lightsOn = t < 1.8 ? .05 : 1;
    bulbs.forEach(b => b.m.color.setHex(t < 1.8 ? 0x2a2a3a : 0xffffff));
    bulbs.forEach(b => b.m.emissiveIntensity =lightsOn * (1.4 + .6 * Math.sin(t * 3 + b.i * 1.7)) * (t >= 1.8 && t < 2.1 ? 1 + (2.1 - t) * 4 : 1));
    plants.forEach((p, i) => p.rotation.z = Math.sin(t * 1.2 + i) * .03);

    // ---------- the hook's first coin landing (0.9 s)
    if (t >= .55 && t < 2.7) { const p = cl(t, .55, .9); tower.at(p < 1 ? .2 + p * .78 : 1); if (p >= 1) tower.at(1 + ease(cl(t, .9, 2.7)) * 1.99); }
    shock.at(t, .9, [TX, -.5], {size: 3});

    // ---------- hero (sitting on the beanbag)
    let mood = 'smug', look = [1, 1], sip = 0, shadesP = 0, cheer = 0;
    const sipWave = (a, b) => { const p = cl(t, a, b); return p <= 0 || p >= 1 ? 0 : Math.sin(p * Math.PI); };
    if (in_(t, S.hook)) { mood = t < .9 ? 'smug' : t < 1.8 ? 'happy' : 'smug'; look = t > .9 && t < 1.8 ? [1, 0] : [1, 1]; sip = sipWave(1.85, 2.65); }
    else if (in_(t, S.calm)) { mood = t < 5.2 ? 'bored' : t < 7.6 ? 'smug' : t < 8.4 ? 'bored' : 'smug'; look = t > 8.4 ? [-1, 0] : [1, 1]; sip = sipWave(3.3, 4.3) + sipWave(6.2, 7.2) + sipWave(9.0, 9.9); }
    else if (in_(t, S.sprint)) { mood = 'smug'; look = [1, -1]; sip = sipWave(11.2, 12.1); }
    else if (in_(t, S.chai)) { mood = t < 13.5 ? 'bored' : 'smug'; look = [0, 0]; sip = sipWave(12.5, 13.6); }
    else if (in_(t, S.reveal)) { mood = t < 15.4 ? 'shocked' : t < 16.2 ? 'grin' : 'smug'; look = t < 15.8 ? [1, -1] : [0, 0]; shadesP = cl(t, 16.1, 16.5); cheer = t < 15.0 ? 0 : 0; }
    else { mood = t < 19 ? 'smug' : t < 20.2 ? 'wink' : 'smug'; look = t < 18.6 ? [-1, 0] : [0, 0]; shadesP = 1; sip = sipWave(19.9, 20.9); }
    const sq = h0 => t >= h0 && t < h0 + .5 ? .22 * Math.exp(-(t - h0) * 8) * Math.cos((t - h0) * 26) : 0;
    const hookSquash = sq(.9) + sq(1.8) * .7;
    const revealJump = t >= 14.4 && t < 15.2 ? Math.sin(cl(t, 14.4, 15.0) * Math.PI) * .9 : 0;
    hero.g.position.set(HX, 2.08 + revealJump, .05);
    hero.set(mood, t, {look}).pose(t, {bob: .5, squash: hookSquash, shades: shadesP, cheer: revealJump > .05 ? .8 : 0});
    hero.legs.forEach((l, i) => { l.rotation.x = -1.35 + Math.sin(t * 2.2 + i * 2) * .12; });
    // left arm brings the chai up; right arm holds the phone in view
    hero.arms[0].rotation.z = lerp(hero.arms[0].rotation.z, 1.75, sip); hero.arms[0].rotation.x = -sip * .9;
    chai.rotation.z = -sip * 1.2;
    if (revealJump < .05) { hero.arms[1].rotation.z = .95 + Math.sin(t * 1.3) * .05; hero.arms[1].rotation.x = -.35; }
    bean.scale.set(1.25 + hookSquash * .3, .62 - hookSquash * .25, 1.05);
    hero.g.updateMatrixWorld(true); chai.getWorldPosition(tmpV);
    steam.forEach((s, i) => { const ph = (t * .7 + i / 3) % 1; s.position.set(tmpV.x + Math.sin(ph * 6 + i) * .08, tmpV.y + .25 + ph * .9, tmpV.z); s.scale.setScalar(.6 + ph * 1.4); s.material.opacity = .45 * Math.sin(ph * Math.PI); });

    // ---------- the friend ("bro")
    const broIn = cl(t, 7.6, 8.35);
    let bx = lerp(-7, FX, ease(broIn)), bmood = 'happy', blook = [1, 0], bpose = {};
    if (t < 7.6) bx = -40;
    if (t < 8.35) { bpose = {walk: 1}; }
    else if (t < 10.0) { bmood = 'bored'; blook = [1, 1]; bpose = {lean: .1}; }
    else if (t < 11.0) { bmood = 'worried'; blook = [1, -1]; }
    else if (t < 14.4) { bmood = 'shocked'; blook = [1, -1]; bpose = {cheer: .5 + .5 * Math.sin(t * 9)}; }
    else if (t < 17.2) { bmood = 'shocked'; blook = [1, -1]; bpose = {cheer: 1}; }
    else { bmood = t < 19 ? 'worried' : 'grin'; blook = [1, 0]; bpose = {wave: t > 19 ? 1 : 0}; }
    bro.g.position.set(bx, 1.45, -.7);
    bro.set(bmood, t, {look: blook}).pose(t, bpose);

    // ---------- confetti
    conf.at(t, t >= 14.4 && t < 17.2 ? 14.4 : 99, {center: [TX - .8, Math.max(2, top - 5), -.5], spread: 7, height: 11});
    conf2.at(t, 99);

    // ---------- camera
    hype.rays && (hype.rays.g.visible = false);
    if (in_(t, S.hook)) {
      const p = ease(cl(t, 0, 2.7)); aim([.2 + whipX + Math.sin(t * .8) * .2, 3.4, 17.5 - p * 1.2], [.2, 2.5, 0]);
    } else if (in_(t, S.calm)) {
      const p = eio(cl(t, 2.7, 10)), q = ease(cl(t, 7.4, 8.6));
      const lookY = Math.max(2.5, top * .5 + 1.2);
      // slow push-in on the calm hero, then ease back out as the friend walks in
      const push = eio(cl(t, 2.7, 7.4)) * (1 - eio(cl(t, 7.4, 8.6)));
      aim([lerp(.2, -.75, q) + Math.sin(t * .5) * .25, lookY + .9 - push * .3, lerp(16.6, 17.8, p) - push * 3.4 + Math.max(0, top - 4) * .9], [lerp(.2, -.75, q), lookY - push * .1, 0]);
      cam.fov -= Math.max(0, 1 - Math.abs(t - 5.25) / .3) * 2.5;
    } else if (in_(t, S.sprint)) {
      const lookY = Math.max(2.5, top * .52 + .8), D = Math.max(17.8, top * 1.6 + 8);
      aim([whipX - .6 + Math.sin(t * .6) * .2, lookY + 1, D], [-.6, lookY, 0]);
    } else if (in_(t, S.chai)) {
      const p = ease(cl(t, 12.4, 14.4)); aim([whipX + HX + .5, 2.75, 9.8 - p * .8], [HX + .5, 2.3, 0]);
    } else if (in_(t, S.reveal)) {
      // wide on the giant tower, then tilt and push down to the hero putting his shades on
      const p = eio(cl(t, 14.6, 16.4)); const lookY = lerp(top * .5 + 1, 2.4, p), D = lerp(top * 1.5 + 9, 15, p);
      aim([whipX + lerp(.2, -.3, p) + Math.sin(t * .4) * .3, lookY + lerp(1.2, .6, p), D], [lerp(.2, -.3, p), lookY, 0]);
    } else {
      const p = ease(cl(t, 17.2, 21)); aim([whipX + lerp(-1.65, -1.45, p), 3.1, lerp(15, 13.8, p)], [lerp(-1.65, -1.45, p), 2.45, 0]);
    }
    if (t < 2.7) {
      hype.at(t, {raysAt: [.2, 2.3, -2.8], raysUntil: 2.7});
      hype.rays.mat.opacity *= .55;
    }

    // ---------- HUD
    hook.at(t < 2.7 ? t + .2 : -1, `<span style="color:#fff">Nobody:</span><br>Me at 25:`, {out: 2.9});
    const showCnt = t >= 2.7 && t < 14.4;
    const mile = [...MILES].reverse().find(q => t >= q.t);
    counter.at(showCnt ? t - 2.7 : -1, {label: `AGE ${Math.min(60, age)}`, value: fmt(v, '₹'), sub: `you've put in ${fmt(put[Math.min(MONTHS, Math.ceil(m)) || 1], '₹')}`,
      pill: mile ? mile.label : '', pop: mile ? Math.exp(-(t - mile.t) * 6) : 0});
    big.at(in_(t, S.reveal) ? t - 14.4 + .02 : -1, `${FINAL_TXT}<small>at 60. From ₹3,000 a month.</small>`, {out: 2.8});
    caps.at(t);
    disc.at(t >= 2.7 && t < 17.2);
    bub.at(t >= 8.4 && t < 10 ? t - 8.4 : t >= 10.95 && t < 12.4 ? t - 10.95 : t >= 17.45 && t < 21 ? t - 17.45 : -1,
      t < 10 ? 'bro… it\'s just ₹3,000 😴' : t < 12.4 ? 'BRO. ARE YOU SEEING THIS?!' : 'ok… I\'ll start tomorrow 😅', bro.top(1.75));
    if (bubEl && bubEl.style.display !== 'none') {
      const w = bubEl.offsetWidth, x = parseFloat(bubEl.style.left);
      bubEl.style.left = Math.min(1010 - w / 2, Math.max(70 + w / 2, x)) + 'px';
    }
    tag.at(-1, '', tmpV);
    endQ.at(t >= 18.3 ? t - 18.3 : -1, 'Starting <span style="color:#5CFFB0">NOW</span>…<br>or <span style="color:#FF7A7A">LATER</span>?');
    pill.at(t >= 19.1 ? t - 19.1 : -1, 'Comment NOW or LATER 👇');
    follow.at(t >= 19.8 ? t - 19.8 : -1, 'Follow RXT for better financial health');

    // ---------- finish
    if (t >= 14.4 && t < 14.5) flash(.45 * (1 - (t - 14.4) / .1));
    if (Math.abs(t - 14.42) < .25) shake(.6 * (1 - Math.abs(t - 14.42) / .25));
    for (const c of [12.4, 17.2]) if (t >= c && t < c + .07) flash(.2);
    MILES.forEach(q => { if (t >= q.t && t < q.t + .15) shake(.25); });
  }
  return {duration, bpm: 120, music: {style: 'trap'}, cover: 15.6, cuts, events, frame,
    _facts: {FINAL, PUT, FINAL_TXT, PUT_TXT, MILES: MILES.map(q => [q.label, +q.t.toFixed(2)])}};
}
