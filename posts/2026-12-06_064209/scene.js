// "Where does your ₹200 actually go?" How a UPI-style payment really works. Follow the rupee:
// a little paper message (not a coin) hops from the phone to a middle network to the chai wala's bank,
// while the gold coin buddy (your ₹200, suitcase packed) stands still in front of his own bank.
// Twist: no coin travelled, only a message; two bank notebooks changed. Plain explanation, no growth maths.
export default async function (kit) {
  const {THREE, scene, cam, key, flash, shake, rnd, cl, ease, eio, back, el, canvasTex, RoundedBoxGeometry, stage} = kit;
  const world = await import('/reel3d/world.js');
  const {Buddy, Person, Confetti, Gems, Shock, land, HookFX, sky, aim, whipCuts, hud, spring, SKIES, T} = world;
  kit.post({bloom: .16, threshold: .95, radius: .35}); kit.renderer.toneMappingExposure = .82;

  // ------------------------------------------------ the amount (one number, typed once, shown everywhere)
  const AMT = 200, RS = `₹${AMT}`;

  // ------------------------------------------------ timeline
  const duration = 23.8, cuts = [12.75, 18.4];
  const T_TAP = 3.3, T_FLY1 = 4.4, T_LAND1 = 5.6, T_STAMP = 6.3, T_FLY2 = 7.0, T_LAND2 = 8.6, T_REV = 15.6;

  // ------------------------------------------------ helpers
  const std = (color, o = {}) => new THREE.MeshStandardMaterial({color, roughness: .55, metalness: .08, flatShading: true, ...o});
  const lerp = (a, b, p) => a + (b - a) * p;
  const box = (w, h, d, m, x, y, z) => { const b = new THREE.Mesh(new THREE.BoxGeometry(w, h, d), m); b.position.set(x, y, z); b.castShadow = b.receiveShadow = true; return b; };
  const signTex = (txt, bg, fg) => canvasTex(1024, 256, (g, w, h) => {
    g.fillStyle = bg; g.fillRect(0, 0, w, h); g.strokeStyle = fg; g.lineWidth = 12; g.strokeRect(16, 16, w - 32, h - 32);
    let fs = 120; g.font = `400 ${fs}px "Archivo Black"`; while (g.measureText(txt).width > w - 100 && fs > 40) { fs -= 4; g.font = `400 ${fs}px "Archivo Black"`; }
    g.fillStyle = fg; g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillText(txt, w / 2, h / 2 + 6);
  });

  // ------------------------------------------------ buildings
  function building(x, {w = 5.2, h = 4.4, wall, roof, label, signBg, signFg, tall = 0}) {
    const g = new THREE.Group(); g.position.set(x, 0, -3);
    g.add(box(w, h, 2.6, wall, 0, h / 2, 0));
    g.add(box(w + .5, .35, 3.0, roof, 0, h + .17, 0));
    const ped = new THREE.Mesh(new THREE.ConeGeometry(w * .62, 1.2, 4), roof); ped.rotation.y = Math.PI / 4; ped.scale.z = .55; ped.position.y = h + .95; ped.castShadow = true; g.add(ped);
    g.add(box(w * .72, .25, .9, std(0xd8d2c2), 0, .12, 1.55));
    for (const cx of [-.36, -.13, .13, .36]) { const c = new THREE.Mesh(new THREE.CylinderGeometry(.2, .22, 2.7, 10), std(0xf4efe2)); c.position.set(cx * w, 1.6, 1.45); c.castShadow = true; g.add(c); }
    g.add(box(1.0, 1.9, .1, std(0x2a1f18, {flatShading: false}), 0, 1.2, 1.31));
    const sign = new THREE.Mesh(new THREE.PlaneGeometry(w * .94, w * .94 / 4), new THREE.MeshBasicMaterial({map: signTex(label, signBg, signFg)}));
    sign.position.set(0, h - .62, 1.32); g.add(sign);
    scene.add(g); return g;
  }
  const bankMine = building(-7.0, {w: 4.8, wall: std(0xf1ead6), roof: std(0x06583a), label: 'YOUR BANK', signBg: '#0d7a4e', signFg: '#ffe9a0'});
  const netB = building(4.0, {w: 5.4, wall: std(0xdbe6f7), roof: std(0x4a58d6), label: 'PAYMENT NETWORK', signBg: '#4a58d6', signFg: '#ffffff'});
  const bankChai = building(12.8, {wall: std(0xf6e3c8), roof: std(0xb4531f), label: 'CHAI WALA\'S BANK', signBg: '#b4531f', signFg: '#fff1d0'});
  // an antenna on the network building that blinks
  const ant = new THREE.Group(); ant.position.set(4.0, 5.9, -3);
  ant.add(box(.12, 1.6, .12, std(0x333a66), 0, .8, 0));
  const bulb = new THREE.Mesh(new THREE.SphereGeometry(.22, 10, 8), new THREE.MeshBasicMaterial({color: 0x7dffc4})); bulb.position.y = 1.7; ant.add(bulb);
  scene.add(ant);
  // the road the message travels on
  const road = new THREE.Mesh(new THREE.PlaneGeometry(60, 1.6), std(0x2f3340, {flatShading: false})); road.rotation.x = -Math.PI / 2; road.position.set(3, .01, 3.3); road.receiveShadow = true; scene.add(road);
  const dashes = new THREE.InstancedMesh(new THREE.PlaneGeometry(.9, .12), new THREE.MeshBasicMaterial({color: 0xf2c94c}), 36);
  { const d = new THREE.Object3D(); for (let i = 0; i < 36; i++) { d.position.set(-24 + i * 1.8, .02, 3.3); d.rotation.x = -Math.PI / 2; d.updateMatrix(); dashes.setMatrixAt(i, d.matrix); } scene.add(dashes); }

  // ------------------------------------------------ the phone
  const screenTex = (pressed) => canvasTex(512, 1024, (g, w, h) => {
    g.fillStyle = '#f7fbf8'; g.fillRect(0, 0, w, h);
    g.fillStyle = '#0d7a4e'; g.fillRect(0, 0, w, 150);
    g.fillStyle = '#fff'; g.font = '800 54px Inter'; g.textAlign = 'center'; g.fillText('Pay Chai wala', w / 2, 98);
    g.fillStyle = '#0b2a1c'; g.font = '400 190px "Archivo Black"'; g.fillText(RS, w / 2, 470);
    g.fillStyle = pressed ? '#9bd9b9' : '#10a56b'; g.beginPath(); g.roundRect(70, 640, 372, 190, 50); g.fill();
    g.fillStyle = '#fff'; g.font = '400 100px "Archivo Black"'; g.fillText(pressed ? 'SENT' : 'PAY', w / 2, 770);
  });
  const texIdle = screenTex(false), texSent = screenTex(true);
  const phone = new THREE.Group();
  phone.add(new THREE.Mesh(new RoundedBoxGeometry(2.0, 3.9, .28, 4, .2), std(0x16191d, {flatShading: false, roughness: .3, metalness: .3})));
  const scrMat = new THREE.MeshBasicMaterial({map: texIdle});
  const scr = new THREE.Mesh(new THREE.PlaneGeometry(1.78, 3.56), scrMat); scr.position.z = .15; phone.add(scr);
  phone.traverse(o => { if (o.isMesh) o.castShadow = true; });
  phone.position.set(-3.6, 2.1, 1.2); phone.rotation.y = .22; scene.add(phone);
  // a glove that taps PAY
  const hand = new THREE.Group();
  const hSph = new THREE.Mesh(new THREE.SphereGeometry(.34, 14, 10), T.glove); hand.add(hSph);
  const hArm = new THREE.Mesh(new THREE.CapsuleGeometry(.14, 1.2, 4, 8), T.ink); hArm.position.set(.6, .6, 0); hArm.rotation.z = -.9; hand.add(hArm);
  hand.traverse(o => { if (o.isMesh) o.castShadow = true; }); scene.add(hand);
  const tapRing = new THREE.Mesh(new THREE.RingGeometry(.8, 1, 32), new THREE.MeshBasicMaterial({color: 0xffe9a0, transparent: true, opacity: 0, side: THREE.DoubleSide, depthWrite: false}));
  scene.add(tapRing);

  // ------------------------------------------------ the message (envelope)
  const envTex = canvasTex(512, 340, (g, w, h) => {
    g.fillStyle = '#fff7e0'; g.fillRect(0, 0, w, h); g.strokeStyle = '#d9a21f'; g.lineWidth = 12; g.strokeRect(6, 6, w - 12, h - 12);
    g.lineWidth = 8; g.beginPath(); g.moveTo(6, 6); g.lineTo(w / 2, h * .52); g.lineTo(w - 6, 6); g.stroke();
    g.fillStyle = '#0d7a4e'; g.font = '400 120px "Archivo Black"'; g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillText(RS, w / 2, h * .76);
  });
  const paper = std(0xfff2cc, {flatShading: false});
  const env = new THREE.Group();
  const envBody = new THREE.Mesh(new THREE.BoxGeometry(1.6, 1.06, .1), [paper, paper, paper, paper, new THREE.MeshStandardMaterial({map: envTex, roughness: .6}), paper]);
  envBody.castShadow = true; env.add(envBody);
  const stampTex = canvasTex(256, 256, (g) => {
    g.strokeStyle = '#12a15e'; g.lineWidth = 22; g.beginPath(); g.arc(128, 128, 104, 0, 7); g.stroke();
    g.lineWidth = 30; g.lineCap = 'round'; g.lineJoin = 'round'; g.beginPath(); g.moveTo(70, 134); g.lineTo(112, 176); g.lineTo(188, 84); g.stroke();
  });
  const stampMark = new THREE.Mesh(new THREE.PlaneGeometry(.7, .7), new THREE.MeshBasicMaterial({map: stampTex, transparent: true})); stampMark.position.set(.45, -.12, .07); stampMark.rotation.z = -.2; env.add(stampMark);
  scene.add(env);
  const TRAIL = 9, trail = new THREE.InstancedMesh(new THREE.SphereGeometry(.13, 8, 6), new THREE.MeshBasicMaterial({color: 0xffd66b}), TRAIL); trail.frustumCulled = false; scene.add(trail);
  const A = [-3.6, 3.4, 1.8], B = [3.6, 2.05, 2.0], C = [12.9, 3.9, 1.9];
  function envState(t) {
    if (t < 3.35 || t > 9.35) return null;
    let p, s = 1.15, rx = 0, rz = 0;
    if (t < 3.85) { const k = back(cl(t, 3.35, 3.8)); s *= k; p = [A[0] + .1, A[1] - .8 + ease(cl(t, 3.35, 3.85)) * 1.0, A[2]]; }
    else if (t < T_FLY1) { p = [A[0] + .1, A[1] + .2 + Math.sin((t - 3.85) * 5) * .12, A[2]]; rz = Math.sin(t * 6) * .06; }
    else if (t < T_LAND1) { const q = eio(cl(t, T_FLY1, T_LAND1)); p = [lerp(A[0] + .1, B[0], q), lerp(A[1] + .2, B[1], q) + Math.sin(q * Math.PI) * 1.8, lerp(A[2], B[2], q)]; rz = (q - .5) * -.4 + Math.sin(q * 12) * .06; rx = -.9 * q; }
    else if (t < T_FLY2) { p = [B[0], B[1] + Math.sin(t * 5) * .03, B[2]]; rx = -.9; }
    else if (t < T_LAND2) { const q = eio(cl(t, T_FLY2, T_LAND2)); p = [lerp(B[0], C[0], q), lerp(B[1], C[1], q) + Math.sin(q * Math.PI) * 2.2, lerp(B[2], C[2], q)]; rx = -.9 * (1 - q); rz = Math.sin(q * 10) * .08; }
    else { const q = ease(cl(t, T_LAND2, 9.3)); p = [C[0], C[1] - q * 2.3, C[2]]; s *= 1 - q; }
    return {p, s, rx, rz};
  }
  const pathPos = t => { const e = envState(t); return e ? e.p : null; };
  const dm = new THREE.Object3D();

  // ------------------------------------------------ the post-office clerk (the network) and desk
  const desk = new THREE.Group(); desk.position.set(3.9, 0, 2.0);
  desk.add(box(2.6, 1.55, 1.4, std(0x7b4a2b), 0, .78, 0)); desk.add(box(2.8, .14, 1.6, std(0xd9a21f), 0, 1.58, 0)); scene.add(desk);
  const clerk = new Person({seed: 5, scale: 1.2}); clerk.g.position.set(1.9, 0, 1.9); scene.add(clerk.g);
  const stampTool = new THREE.Group();
  stampTool.add(box(.5, .16, .5, std(0xe5463e), 0, 0, 0)); { const hd = new THREE.Mesh(new THREE.CylinderGeometry(.1, .1, .4, 8), std(0xe5463e)); hd.position.y = .26; stampTool.add(hd); }
  scene.add(stampTool);
  const handW = new THREE.Vector3();

  // ------------------------------------------------ the cast
  const SC = 1.15, FEET = 1.45 * SC;
  const hero = new Buddy({metal: 'gold', hat: 'beanie', shades: true, scale: SC, seed: 1}); hero.g.position.set(-7.0, FEET, 0.4); scene.add(hero.g);
  const chai = new Buddy({metal: 'silver', scale: SC, seed: 2}); chai.g.position.set(12.4, FEET, .4); scene.add(chai.g);
  // suitcase: our hero packed for a trip
  const suit = new THREE.Group();
  suit.add(new THREE.Mesh(new RoundedBoxGeometry(1.35, .95, .5, 3, .08), std(0x9a5b2e, {flatShading: false})));
  for (const x of [-.4, .4]) suit.add(box(.14, .22, .05, std(0xf2b532), x, .1, .27));
  const handle = new THREE.Mesh(new THREE.TorusGeometry(.26, .045, 6, 12, Math.PI), std(0x3b2414)); handle.position.y = .48; suit.add(handle);
  suit.add(box(.5, .3, .04, std(0xfff2cc), -.25, -.2, .27));
  suit.traverse(o => { if (o.isMesh) o.castShadow = true; });
  suit.position.set(-5.6, .5, 1.5); suit.rotation.y = -.25; scene.add(suit);
  // chai cup with steam
  const cup = new THREE.Group(); cup.position.set(14.6, 0, 1.4);
  { const base = new THREE.Mesh(new THREE.CylinderGeometry(.5, .4, .7, 12), std(0xfff6e6)); base.position.y = .45; cup.add(base);
    const sauc = new THREE.Mesh(new THREE.CylinderGeometry(.75, .75, .1, 14), std(0xb4531f)); sauc.position.y = .05; cup.add(sauc);
    const tea = new THREE.Mesh(new THREE.CylinderGeometry(.42, .42, .05, 12), std(0xa4612a)); tea.position.y = .79; cup.add(tea);
    cup.traverse(o => { if (o.isMesh) o.castShadow = true; }); }
  scene.add(cup);
  const steam = new THREE.InstancedMesh(new THREE.SphereGeometry(.14, 8, 6), new THREE.MeshBasicMaterial({color: 0xffffff, transparent: true, opacity: .55}), 6); steam.frustumCulled = false; scene.add(steam);

  const gems = new Gems({n: 28, box: [[-16, 26], [1, 14], [-18, -9]]}); scene.add(gems.g);
  const hype = new HookFX({hits: [0, .9, 1.8], burst: false});
  const shockHero = new Shock(), shockPhone = new Shock(), shockEnv = new Shock(); scene.add(shockHero.g, shockPhone.g, shockEnv.g);
  const popC = new Confetti({n: 70, seed: 6}); scene.add(popC.g);
  const bigC = new Confetti({n: 130, seed: 9}); scene.add(bigC.g);
  scene.add(key.target);

  // ------------------------------------------------ skies
  SKIES.journey = {stops: ['#2a86d4', '#62b8ea', '#cdeeff'], ground: 0x4c9a5f, fog: 0xcdeeff, sun: 2.4, amb: 1.05, rim: 0xffffff, ui: 'dark'};
  SKIES.journey.tex = canvasTex(4, 512, (g, w, h) => { const gr = g.createLinearGradient(0, 0, 0, h); SKIES.journey.stops.forEach((c, i) => gr.addColorStop(i / 2, c)); g.fillStyle = gr; g.fillRect(0, 0, w, h); });

  // ------------------------------------------------ HUD
  const h = hud();
  const css = document.createElement('style');
  css.textContent = `
  .hk{position:absolute;left:50px;right:50px;top:185px;text-align:center;font-family:'Archivo Black';font-size:118px;line-height:1.04;color:#fff;
      text-shadow:0 8px 0 rgba(0,0,0,.28),0 14px 40px rgba(0,0,0,.5);transform-origin:50% 30%}
  .hk b{color:#FFC83D;font-weight:400}
  .eh{position:absolute;left:50px;right:50px;top:200px;text-align:center;font-family:'Archivo Black';font-size:104px;line-height:1.05;color:#fff;
      text-shadow:0 8px 0 rgba(0,0,0,.28),0 14px 40px rgba(0,0,0,.5);transform-origin:50% 30%}
  .eh b{color:#FFC83D;font-weight:400}
  .pillx{position:absolute;left:0;right:0;text-align:center}
  .pillx span{display:inline-block;font:900 52px/1.15 Inter;padding:16px 38px;border-radius:44px;background:#FFC83D;color:#1b1406;box-shadow:0 10px 30px rgba(0,0,0,.35)}
  .pillx.f span{font-size:36px;background:#fff;padding:12px 28px}
  .led{position:absolute;left:90px;right:90px;border-radius:34px;padding:22px 20px 18px;text-align:center;box-shadow:0 14px 40px rgba(0,0,0,.4);transform-origin:50% 50%}
  .led .n{font:900 36px Inter;letter-spacing:3px;text-transform:uppercase}
  .led .v{font:400 130px/1.05 'Archivo Black'}
  .led.a{background:#fff;color:#16301f}.led.a .v{color:#E5463E}
  .led.b{background:#12a15e;color:#fff}.led.b .v{color:#fff}`;
  document.head.appendChild(css);
  const hk = el('div', 'hk', h.root, `Where does<br>your <b>${RS}</b><br>actually go?`);
  const eh = el('div', 'eh', h.root, `What should<br>we <b>explain</b><br>next?`);
  const ledA = el('div', 'led a', h.root, `<div class="n">Your bank's notebook</div><div class="v">−${RS}</div>`); ledA.style.top = '215px';
  const ledB = el('div', 'led b', h.root, `<div class="n">Chai wala's bank's notebook</div><div class="v">+${RS}</div>`); ledB.style.top = '505px';
  const cta = el('div', 'pillx', h.root, '<span>Comment <b>CREDIT SCORE</b><br>or <b>CHEQUE</b></span>'); cta.style.top = '1215px';
  const fol = el('div', 'pillx f', h.root, '<span>Follow RXT for better financial health</span>'); fol.style.top = '1420px';
  const disc = h.disclaimer('Educational content only. Not personalised advice.', {top: 1500});
  h.root.querySelector('.disc').style.fontSize = '28px';
  const caps = h.captions([
    [2.75, 5.25, 'Tap Pay. A message leaves.', {hl: ['message']}],
    [5.4, 7.9, 'Network checks with your bank.', {hl: ['Network']}],
    [7.95, 10.4, 'Chai wala\'s bank says: got it.', {green: ['got']}],
    [10.45, 12.7, 'Paid! But where\'s the coin?', {hl: ['coin?']}],
    [12.9, 15.5, 'No coin travelled. Just a message.', {hl: ['message.']}],
    [18.5, 20.85, 'Stuck payment? Check your statement.', {hl: ['statement.']}],
  ], {top: 1290});
  const capsRev = h.captions([[15.75, 18.35, 'Two notebooks. Banks settle later.', {hl: ['notebooks.']}]], {top: 1370});
  const bub = h.bubble(), tagNet = h.tag(), tagPaid = h.tag(), zz = h.zzz();

  // ------------------------------------------------ sound
  const events = [
    ...hype.events(), {t: .28, kind: 'thunk'}, {t: 1.0, kind: 'pop'}, {t: 1.85, kind: 'tick'},
    {t: 2.55, kind: 'whoosh', gain: .5}, {t: 2.78, kind: 'pop'}, {t: T_TAP, kind: 'tick'}, {t: T_TAP + .1, kind: 'pop'}, {t: 3.4, kind: 'boing', gain: .6},
    {t: T_FLY1 - .1, kind: 'whoosh'}, {t: 5.45, kind: 'pop', gain: .6}, {t: T_LAND1 + .05, kind: 'thunk', gain: .6},
    {t: T_STAMP + .12, kind: 'thunk'}, {t: T_STAMP + .2, kind: 'ding', gain: .7}, {t: T_STAMP + .3, kind: 'pop'},
    {t: T_FLY2 - .1, kind: 'whoosh'}, {t: 8.5, kind: 'pop', gain: .6}, {t: T_LAND2 + .2, kind: 'cash'}, {t: 9.1, kind: 'ding'}, {t: 9.2, kind: 'pop'},
    {t: 10.45, kind: 'pop', gain: .6},
    {t: 12.65, kind: 'whoosh'}, {t: 12.78, kind: 'scratch', gain: .7}, {t: 13.4, kind: 'pop'},
    {t: 14.95, kind: 'riser', len: .65}, {t: T_REV, kind: 'reveal'}, {t: T_REV + .05, kind: 'boom', gain: .6}, {t: 16.25, kind: 'pop'}, {t: 16.9, kind: 'ding'},
    {t: 18.3, kind: 'whoosh'}, {t: 18.5, kind: 'pop'}, {t: 20.8, kind: 'whoosh', gain: .5}, {t: 21.1, kind: 'pop'}, {t: 21.8, kind: 'pop'}, {t: 22.4, kind: 'ding', gain: .6},
  ];

  // ------------------------------------------------ camera: [centre x, camera y, distance, look y]
  const SEG = [
    [0, 2.6, [-5.8, 3.4, 19.2, 3.0], [-5.8, 3.4, 18.2, 3.0], 'lin'],
    [2.6, 3.3, [-5.8, 3.4, 18.2, 3.0], [-5.5, 3.0, 14.6, 2.4], 'eio'],
    [3.3, 4.4, [-5.5, 3.0, 14.6, 2.4], [-5.0, 3.0, 14.0, 2.5], 'lin'],
    [4.4, 5.6, [-5.0, 3.0, 14.0, 2.5], [3.3, 3.4, 15.0, 2.8], 'eio'],
    [5.6, 7.0, [3.3, 3.4, 15.0, 2.8], [3.5, 3.4, 14.2, 2.8], 'lin'],
    [7.0, 8.4, [3.5, 3.4, 14.2, 2.8], [12.6, 3.2, 15.0, 2.6], 'eio'],
    [8.4, 10.4, [12.6, 3.2, 15.0, 2.6], [13.0, 3.2, 14.4, 2.6], 'lin'],
    [10.4, 12.75, [13.0, 3.2, 14.4, 2.6], [13.2, 3.0, 12.6, 2.4], 'lin'],
    [12.75, 15.6, [-7.0, 2.4, 12.4, 1.8], [-7.0, 2.4, 11.4, 1.8], 'lin'],
    [15.6, 18.4, [-6.6, 3.8, 19.5, 3.0], [-6.6, 3.8, 18.5, 3.0], 'lin'],
    [18.4, 20.9, [-7.0, 2.4, 13.6, 1.67], [-7.0, 2.4, 12.8, 1.67], 'lin'],
    [20.9, 22.9, [-6.6, 2.4, 17.0, 2.0], [-6.6, 2.4, 16.4, 2.0], 'eio'],
    [22.9, 23.8, [-6.6, 2.4, 16.4, 2.0], [-5.8, 3.4, 19.2, 3.0], 'eio'],
  ];
  function camAt(t) {
    const s = SEG.find(([a, b]) => t >= a && t < b) || SEG[SEG.length - 1];
    const p = s[4] === 'eio' ? eio(cl(t, s[0], s[1])) : s[4] === 'out' ? ease(cl(t, s[0], s[1])) : cl(t, s[0], s[1]);
    return s[2].map((v, i) => lerp(v, s[3][i], p));
  }

  // ------------------------------------------------ frame
  function frame(t) {
    const whipX = whipCuts(t, cuts, {dist: 5});
    const [cx, cyy, D, ly] = camAt(t);
    // sky
    if (t < 2.6) sky('studio');
    else if (t < 3.3) sky('journey', {from: 'studio', mix: cl(t, 2.6, 3.3)});
    else if (t < 12.75) sky('journey');
    else if (t < 18.4) sky('dusk', {from: t < 13.1 ? 'journey' : null, mix: cl(t, 12.75, 13.1)});
    else sky('studio', {from: t < 18.9 ? 'dusk' : null, mix: cl(t, 18.4, 18.9)});
    gems.at(t);
    const sway = Math.sin(t * .6) * .25;
    aim([cx + whipX + sway, cyy, D], [cx + whipX + sway * .5, ly, 0]);
    key.position.set(cx + 6, 12, 9); key.target.position.set(cx, 0, 0); key.target.updateMatrixWorld();

    // ---- hero: lands at 0.25, then reacts
    const L = land(t + .1, {height: 1.2, fall: .35});
    const hy = FEET + (t < 1.6 ? L.y : 0);
    hero.g.position.y = hy;
    shockHero.at(t, .22, [-7.0, 0.4], {size: 4});
    let hm = 'grin', hl = [1, 0], hp = {bob: 1};
    if (t < 1.0) { hm = 'grin'; hl = [1, 0]; hp = {squash: L.squash}; }
    else if (t < 2.7) { hm = 'worried'; hl = [1, 0]; }
    else if (t < 3.3) { hm = 'happy'; hl = [1, 0]; hp = {cheer: .3}; }
    else if (t < 4.4) { hm = 'grin'; hl = [1, 1]; hp = {wave: 1}; }
    else if (t < 12.75) { hm = 'worried'; hl = [1, 1]; }
    else if (t < 13.7) { hm = 'shocked'; hl = [0, 0]; hp = {cheer: 0, squash: -.08 * Math.exp(-(t - 12.75) * 5) * Math.cos((t - 12.75) * 20)}; }
    else if (t < 15.0) { hm = 'bored'; hl = [-1, 0]; }
    else if (t < 15.6) { hm = 'worried'; hl = [0, 0]; }
    else if (t < 16.6) { hm = 'grin'; hl = [0, 1]; hp = {cheer: 1}; }
    else if (t < 18.4) { hm = 'smug'; hl = [0, 0]; }
    else if (t < 22.2) { hm = 'smug'; hl = [0, 0]; }
    else { hm = 'wink'; hp = {wave: 1}; }
    const shadesP = t < 16.2 ? 0 : t < 16.7 ? cl(t, 16.2, 16.7) : t >= 22.9 ? 1 : 1;
    hero.set(hm, t, {look: hl}).pose(t, {...hp, shades: t >= 22.8 ? 0 + (1 - cl(t, 22.8, 23.6)) : shadesP});

    // ---- chai wala's silver buddy (sleeps until the message arrives)
    let cm = 'sleepy', cp = {bob: .5};
    if (t >= 8.55 && t < 9.1) { cm = 'shocked'; cp = {squash: -.1}; }
    else if (t >= 9.1 && t < 10.6) { cm = 'grin'; cp = {cheer: 1}; }
    else if (t >= 10.6) { cm = 'happy'; cp = {wave: 1}; }
    chai.set(cm, t, {look: [-1, 0]}).pose(t, cp);
    chai.g.position.y = FEET + (t >= 8.55 && t < 9.7 ? Math.abs(Math.sin((t - 8.55) * 8)) * .35 * Math.exp(-(t - 8.55) * 1.6) : 0);
    zz.at(t, t < 8.55 && t > 5.3, new THREE.Vector3(chai.g.position.x + 1.1, chai.g.position.y + 1.2, .6));

    // ---- phone, hand, tap
    const bounce = t < 1.0 ? back(cl(t, .9, 1.25)) : 1;
    const phoneIn = t < .9 ? 1 : 1;
    phone.position.y = 2.1 + Math.sin(t * 2) * .06 + (t < 1.25 && t > .9 ? (1 - bounce) * 2 : 0);
    phone.scale.setScalar(t < .9 ? 1 : .85 + .15 * Math.min(1.1, back(cl(t, .9, 1.25))));
    phone.rotation.z = Math.sin(t * 1.3) * .03 + (t >= 1.8 && t < 2.15 ? Math.sin((t - 1.8) * 55) * .06 * (1 - (t - 1.8) / .35) : 0);
    bankMine.visible = !(t >= T_REV && t < 18.4);
    phone.visible = t < 12.75 || t >= 23.2;
    const sent = t >= T_TAP + .08;
    if ((scrMat.map === texSent) !== sent) { scrMat.map = sent ? texSent : texIdle; scrMat.needsUpdate = true; }
    shockPhone.at(t, .95, [-3.6, 1.2], {size: 3});
    // hand hovers (hook) then taps at T_TAP and leaves
    const btn = [-3.55, 1.2, 1.55];
    let hv = [btn[0] + .45, btn[1] + 1.3 + Math.sin(t * 5) * .1, btn[2] + .4], hs = 1;
    if (t >= 2.7 && t < T_TAP) { const q = eio(cl(t, 2.75, T_TAP)); hv = [lerp(hv[0], btn[0] + .15, q), lerp(hv[1], btn[1] + .2, q), lerp(hv[2], btn[2] + .1, q)]; }
    else if (t >= T_TAP && t < 3.7) { hv = [btn[0] + .15, btn[1] + .15 - .1 * Math.sin(cl(t, T_TAP, 3.45) * Math.PI), btn[2] + .1]; }
    else if (t >= 3.7) { const q = ease(cl(t, 3.7, 4.2)); hv = [btn[0] + .15 + q * 1.5, btn[1] + .2 + q * 2.5, btn[2] + .3]; hs = 1 - cl(t, 3.9, 4.25); }
    if (t < 2.75) hv[1] += (1 - ease(cl(t, 1.7, 2.3))) * 2.6;
    hand.position.set(...hv); hand.scale.setScalar(Math.max(.001, hs)); hand.visible = t >= 1.7 && t < 4.3;
    tapRing.position.set(btn[0] + .05, btn[1] + .05, btn[2] + .3); tapRing.rotation.y = .22;
    const rp = (t - T_TAP) / .5; tapRing.visible = rp >= 0 && rp < 1; tapRing.material.opacity = .9 * (1 - rp); tapRing.scale.setScalar(.3 + rp * 1.6);

    // ---- envelope
    const es = envState(t); env.visible = !!es; trail.visible = !!es;
    stampMark.visible = t >= T_STAMP + .12 && t < 9.2;
    if (es) {
      env.position.set(...es.p); env.scale.setScalar(Math.max(.001, es.s)); env.rotation.set(es.rx, 0, es.rz);
      if (stampMark.visible) stampMark.scale.setScalar(back(cl(t, T_STAMP + .12, T_STAMP + .4)));
      let n = 0;
      for (let i = 0; i < TRAIL; i++) { const tt = t - (i + 1) * .045, q = pathPos(tt); const flying = (t >= T_FLY1 && t < T_LAND1 + .1) || (t >= T_FLY2 && t < T_LAND2 + .1);
        if (q && flying) { dm.position.set(q[0], q[1], q[2] - .1); dm.scale.setScalar(1 - i / TRAIL); } else dm.scale.setScalar(.001);
        dm.rotation.set(0, 0, 0); dm.updateMatrix(); trail.setMatrixAt(i, dm.matrix); n++; }
      trail.instanceMatrix.needsUpdate = true;
    }
    shockEnv.at(t, T_LAND1, [B[0], B[2]], {size: 2.5});

    // ---- network: antenna blink, clerk stamps
    bulb.material.color.setHex(Math.sin(t * 9) > 0 ? 0x7dffc4 : 0x1f7a56);
    const stampP = t < T_STAMP - .35 ? 0 : t < T_STAMP ? ease(cl(t, T_STAMP - .35, T_STAMP)) : 1 - ease(cl(t, T_STAMP + .15, T_STAMP + .6));
    const down = t >= T_STAMP - .02 && t < T_STAMP + .18 ? 1 : 0;
    clerk.at(t, {dance: t >= T_LAND1 && t < 7.6 ? .0 : 0});
    const armUp = t < T_STAMP - .7 ? .15 : t < T_STAMP - .25 ? lerp(.15, 1.95, eio(cl(t, T_STAMP - .7, T_STAMP - .25))) : t < T_STAMP ? lerp(1.95, 1.6, cl(t, T_STAMP - .25, T_STAMP)) : t < T_STAMP + .3 ? lerp(1.6, 1.95, cl(t, T_STAMP, T_STAMP + .3)) : lerp(1.95, .15, eio(cl(t, T_STAMP + .3, T_STAMP + .9)));
    clerk.arms[1].rotation.z = armUp; clerk.arms[1].rotation.x = 0;
    clerk.arms[0].rotation.z = -.2;
    clerk.g.updateMatrixWorld(true);
    clerk.arms[1].localToWorld(handW.set(0, -.62, 0));
    stampTool.position.set(handW.x, handW.y - .1, handW.z); stampTool.visible = t > 5.0 && t < 7.4;
    stampTool.scale.setScalar(1.2);

    // ---- steam from the chai
    for (let i = 0; i < 6; i++) { const ph = (t * .5 + i / 6) % 1; dm.position.set(cup.position.x + Math.sin(ph * 8 + i) * .12, 1 + ph * 1.4, cup.position.z); dm.scale.setScalar(Math.sin(ph * Math.PI) * 1.1 + .01); dm.rotation.set(0, 0, 0); dm.updateMatrix(); steam.setMatrixAt(i, dm.matrix); }
    steam.instanceMatrix.needsUpdate = true;

    // ---- confetti and rays
    popC.at(t, t >= 9.1 && t < 11.6 ? 9.1 : 99, {center: [12.8, 0, 0], spread: 4.2, height: 7.5}); popC.g.visible = t >= 9.1 && t < 11.6;
    bigC.at(t, t >= T_REV && t < 18.4 ? T_REV : 99, {center: [-6.6, 0, 0], spread: 5.5, height: 10}); bigC.g.visible = t >= T_REV && t < 18.4;
    suit.position.y = .5 + (t >= 12.8 && t < 13.5 ? Math.abs(Math.sin((t - 12.8) * 9)) * .15 * Math.exp(-(t - 12.8) * 3) : 0);
    cam.updateProjectionMatrix(); cam.updateMatrixWorld();
    hype.at(t, {raysAt: [-6.4, 3.6, -1.1]});
    cam.updateMatrixWorld();

    // ---- text
    hk.style.display = t < 2.65 ? '' : 'none'; hk.style.transform = `scale(${1 + .1 * Math.max(0, 1 - t / .25)})`;
    caps.at(t); capsRev.at(t);
    const lt = t - 12.9;
    bub.at(t >= 13.4 && t < 15.5 ? t - 13.4 : -1, '…I never left?!', hero.top(1.9));
    tagNet.at(t >= T_STAMP + .25 && t < 7.6 ? t - T_STAMP - .25 : -1, 'BALANCE OK', new THREE.Vector3(3.0, 4.5, 1.2), {bg: '#12a15e', rot: -7, size: 46});
    tagPaid.at(t >= 9.3 && t < 12.6 ? t - 9.3 : -1, 'PAID', chai.top(2.3), {bg: '#12a15e', rot: 7, size: 56});
    ledA.style.display = t >= T_REV && t < 18.4 ? '' : 'none'; ledB.style.display = t >= T_REV + .6 && t < 18.4 ? '' : 'none';
    ledA.style.transform = `scale(${spring(t - T_REV, {damping: 9, stiffness: 240})})`; ledB.style.transform = `scale(${spring(t - T_REV - .6, {damping: 9, stiffness: 240})})`;
    eh.style.display = t >= 21.0 ? '' : 'none'; eh.style.transform = `scale(${spring(t - 21.0, {damping: 11, stiffness: 240})})`;
    cta.style.display = t >= 21.75 ? '' : 'none'; cta.style.transform = `scale(${spring(t - 21.75, {damping: 10, stiffness: 260})})`;
    fol.style.display = t >= 22.35 ? '' : 'none'; fol.style.transform = `scale(${spring(t - 22.35, {damping: 11, stiffness: 240})})`;
    // end texts leave in the last moment so the loop restarts on the hook
    const outA = 1 - cl(t, 23.5, 23.8); eh.style.opacity = cta.style.opacity = fol.style.opacity = outA;
    disc.at(t >= 21.0);

    // ---- juice
    if (t >= 12.75 && t < 12.85) flash(.18 * (1 - (t - 12.75) / .1));
    if (t >= 12.78 && t < 13.05) shake(.5 * (1 - (t - 12.78) / .27));
    if (t >= T_STAMP + .1 && t < T_STAMP + .3) shake(.3);
    if (t >= T_REV && t < T_REV + .12) { flash(.35 * (1 - (t - T_REV) / .12)); }
    if (t >= T_REV && t < T_REV + .35) shake(.7 * (1 - (t - T_REV) / .35));
    if (t >= 8.55 && t < 8.75) shake(.25);
  }
  return {duration, bpm: 120, music: {style: 'bounce'}, cover: 1.0, cuts, events, frame};
}
