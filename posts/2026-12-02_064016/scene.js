// "Bank closed tomorrow? 3 steps." A step-by-step how-to tied to the bank strike news.
// Kabir (gold coin buddy with a wallet pouch) gets ready the day before: branch work done early,
// a backup way to pay, and a small cash buffer (guess first, the reveal is ₹500 × 3 days).
// Dev (silver, glued to his phone) does none of it. Next morning the shutter is down, the chai
// stall is cash only, and guess who's buying the chai. Plain maths, no returns.
export default async function (kit) {
  const {THREE, scene, cam, flash, shake, fmt, cl, ease, eio, canvasTex, RoundedBoxGeometry} = kit;
  const world = await import('/reel3d/world.js');
  const {Buddy, Confetti, Gems, Rays, Shock, land, HookFX, sky, aim, whipCuts, hud, spring, T} = world;
  kit.post({bloom: .22, threshold: .95, radius: .35});

  // ---------------- the maths (computed, never typed)
  const DAILY = 500, DAYS = 3, BUFFER = DAILY * DAYS, CHAI = 20, AFTER = BUFFER - CHAI;

  // ---------------- timeline
  const S = {hook: [0, 3.4], s1: [3.4, 6.6], s2: [6.6, 9.8], s3: [9.8, 14.0], reveal: [14.0, 16.5], day: [16.5, 19.4], end: [19.4, 22.4]};
  const duration = 22.4;
  const cuts = [3.4, 6.6, 9.8, 14.0, 16.5, 19.4];
  const in_ = (t, [a, b]) => t >= a && t < b;
  const lerp = (a, b, p) => a + (b - a) * p;
  const std = (color, o = {}) => new THREE.MeshStandardMaterial({color, roughness: .6, metalness: .05, flatShading: true, ...o});

  // ---------------- the bank (the stage)
  const bank = new THREE.Group(); bank.position.set(0, 0, -6.5); bank.scale.setScalar(.82); scene.add(bank);
  const wallM = std(0xf3e7c9), trimM = std(0xd9c79c), darkM = std(0x1c2a24), roofM = std(0x0f6a45);
  const box = (w, h, d, m, x, y, z) => { const b = new THREE.Mesh(new THREE.BoxGeometry(w, h, d), m); b.position.set(x, y, z); b.castShadow = b.receiveShadow = true; bank.add(b); return b; };
  box(10, 5.2, 3, wallM, 0, 2.6, 0);                  // body
  box(10.6, .45, 3.4, trimM, 0, 5.4, 0);              // cornice
  box(10.8, .35, 4, trimM, 0, .17, .3);               // plinth
  box(10.8, .3, 4.6, trimM, 0, .45, .2).scale.set(.94, 1, 1);
  const ped = new THREE.Shape(); ped.moveTo(-5.4, 0); ped.lineTo(5.4, 0); ped.lineTo(0, 1.9); ped.closePath();
  const pedM = new THREE.Mesh(new THREE.ExtrudeGeometry(ped, {depth: 3.2, bevelEnabled: false}), roofM);
  pedM.position.set(0, 5.6, -1.6); pedM.castShadow = true; bank.add(pedM);
  for (const x of [-4.3, -3, 3, 4.3]) {
    const c = new THREE.Mesh(new THREE.CylinderGeometry(.3, .34, 4.7, 10), std(0xfaf3e2)); c.position.set(x, 2.95, 1.8); c.castShadow = true; bank.add(c);
  }
  box(2.9, 3.4, .2, darkM, 0, 2.3, 1.45);             // doorway (dark)
  // sign board
  const signTex = canvasTex(1024, 256, g => {
    g.fillStyle = '#0f6a45'; g.beginPath(); g.roundRect(0, 0, 1024, 256, 40); g.fill();
    g.strokeStyle = '#FFC83D'; g.lineWidth = 14; g.beginPath(); g.roundRect(12, 12, 1000, 232, 32); g.stroke();
    g.fillStyle = '#FFC83D'; g.font = '400 150px "Archivo Black"'; g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillText('₹ BANK', 512, 136);
  });
  const sign = new THREE.Mesh(new THREE.PlaneGeometry(4.4, 1.1), new THREE.MeshBasicMaterial({map: signTex})); sign.position.set(0, 4.55, 1.56); bank.add(sign);
  // rolling shutter, anchored at the top of the doorway
  const shutTex = canvasTex(256, 512, g => {
    g.fillStyle = '#9aa3a8'; g.fillRect(0, 0, 256, 512);
    for (let y = 0; y < 512; y += 32) { g.fillStyle = '#c3cacd'; g.fillRect(0, y, 256, 14); g.fillStyle = '#6f777c'; g.fillRect(0, y + 28, 256, 4); }
  });
  const shutGeo = new THREE.PlaneGeometry(3.1, 3.5); shutGeo.translate(0, -1.75, 0);
  const shutter = new THREE.Mesh(shutGeo, new THREE.MeshStandardMaterial({map: shutTex, metalness: .5, roughness: .45})); shutter.position.set(0, 4.0, 1.6); bank.add(shutter);
  const closedTex = canvasTex(512, 200, g => {
    g.fillStyle = '#E5463E'; g.beginPath(); g.roundRect(0, 0, 512, 200, 26); g.fill();
    g.strokeStyle = '#fff'; g.lineWidth = 10; g.beginPath(); g.roundRect(14, 14, 484, 172, 18); g.stroke();
    g.fillStyle = '#fff'; g.font = '400 104px "Archivo Black"'; g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillText('CLOSED', 256, 106);
  });
  const closed = new THREE.Mesh(new THREE.PlaneGeometry(2.3, .9), new THREE.MeshBasicMaterial({map: closedTex, transparent: true})); closed.position.set(0, -2.05, .04); shutter.add(closed);
  // p = how far down (0..1); the CLOSED board rides near the bottom edge without stretching
  const setShutter = p => { const q = Math.max(.02, p); shutter.scale.y = q; closed.scale.y = 1 / q; closed.visible = p > .75;
    closed.position.y = (-3.5 * q + 1.45) / q; };

  // ---------------- chai stall (strike day)
  const stall = new THREE.Group(); stall.position.set(3.4, 0, -1.8); stall.scale.setScalar(.85); stall.rotation.y = -.3; scene.add(stall);
  const sb = (w, h, d, m, x, y, z) => { const b = new THREE.Mesh(new THREE.BoxGeometry(w, h, d), m); b.position.set(x, y, z); b.castShadow = b.receiveShadow = true; stall.add(b); return b; };
  sb(2.6, 1.6, 1.4, std(0xb5562c), 0, .8, 0);
  sb(2.8, .12, 1.6, std(0x7a3a1c), 0, 1.66, 0);
  for (const x of [-1.25, 1.25]) sb(.1, 1.7, .1, std(0x3a2a20), x, 2.5, .6);
  const awnTex = canvasTex(512, 128, g => { for (let i = 0; i < 8; i++) { g.fillStyle = i % 2 ? '#ffffff' : '#E5463E'; g.fillRect(i * 64, 0, 64, 128); } });
  const awn = new THREE.Mesh(new THREE.BoxGeometry(3, .14, 1.9), [std(0xE5463E), std(0xE5463E), new THREE.MeshStandardMaterial({map: awnTex}), std(0xE5463E), std(0xE5463E), std(0xE5463E)]);
  awn.position.set(0, 3.4, .2); awn.rotation.x = .12; awn.castShadow = true; stall.add(awn);
  const kettle = new THREE.Mesh(new THREE.CylinderGeometry(.28, .36, .5, 10), std(0xc9ccd0, {metalness: .5})); kettle.position.set(-.6, 1.97, 0); stall.add(kettle);
  const stallSignTex = canvasTex(512, 220, g => {
    g.fillStyle = '#fff6dc'; g.beginPath(); g.roundRect(0, 0, 512, 220, 24); g.fill();
    g.fillStyle = '#7a3a1c'; g.font = '400 84px "Archivo Black"'; g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillText(`CHAI ₹${CHAI}`, 256, 72);
    g.fillStyle = '#E5463E'; g.font = '900 58px Inter'; g.fillText('CASH ONLY', 256, 160);
  });
  const stallSign = new THREE.Mesh(new THREE.PlaneGeometry(2.3, 1), new THREE.MeshBasicMaterial({map: stallSignTex})); stallSign.position.set(0, .85, .72); stall.add(stallSign);

  // ---------------- the cast
  const SC = 1.25, FEET = 1.45 * SC;
  const kabir = new Buddy({metal: 'gold', shades: true, scale: SC, seed: 1});
  const dev = new Buddy({metal: 'silver', hat: 'beanie', scale: SC, seed: 2});
  scene.add(kabir.g, dev.g);
  // Kabir's costume: a green wallet pouch on a strap
  const pouch = new THREE.Mesh(new RoundedBoxGeometry(.62, .5, .2, 3, .07), std(0x0f6a45, {flatShading: false}));
  pouch.position.set(-.78, -.62, .3); pouch.rotation.z = .15; kabir.root.add(pouch);
  const strap = new THREE.Mesh(new THREE.TorusGeometry(1.06, .045, 6, 24, Math.PI * .62), std(0x0b4a30)); strap.position.set(0, 0, .2); strap.rotation.z = Math.PI * .73; kabir.root.add(strap);
  const pRupee = new THREE.Mesh(new THREE.CircleGeometry(.13, 16), T.gold); pRupee.position.set(0, 0, .105); pouch.add(pRupee);
  // Dev's prop: his phone
  const phone = new THREE.Mesh(new RoundedBoxGeometry(.36, .62, .06, 2, .05), std(0x15181a, {flatShading: false}));
  const scrTex = canvasTex(128, 220, g => { g.fillStyle = '#3b82f6'; g.fillRect(0, 0, 128, 220); g.fillStyle = '#fff'; g.font = '900 40px Inter'; g.textAlign = 'center'; g.fillText('UPI', 64, 120); });
  const scr = new THREE.Mesh(new THREE.PlaneGeometry(.3, .54), new THREE.MeshBasicMaterial({map: scrTex})); scr.position.z = .035; phone.add(scr);
  phone.position.set(.05, -.78, .18); dev.arms[1].add(phone);
  // Kabir's chai cup (strike day)
  const cup = new THREE.Group();
  const cupB = new THREE.Mesh(new THREE.CylinderGeometry(.17, .13, .32, 12), std(0xffffff)); cup.add(cupB);
  const tea = new THREE.Mesh(new THREE.CircleGeometry(.15, 12), std(0xb8773c)); tea.rotation.x = -Math.PI / 2; tea.position.y = .15; cup.add(tea);
  cup.position.set(.05, -.86, .15); kabir.arms[1].add(cup);
  // step-1 paper (a deposit slip) in Kabir's hand
  const slipTex = canvasTex(256, 160, g => { g.fillStyle = '#fff'; g.fillRect(0, 0, 256, 160); g.fillStyle = '#0f6a45'; g.fillRect(0, 0, 256, 34);
    g.fillStyle = '#ccc'; for (let i = 0; i < 4; i++) g.fillRect(20, 54 + i * 24, 216 - i * 30, 8); });
  const slip = new THREE.Mesh(new THREE.PlaneGeometry(.75, .48), new THREE.MeshStandardMaterial({map: slipTex, side: THREE.DoubleSide})); slip.position.set(.1, -.9, .2); kabir.arms[1].add(slip);

  // ---------------- step 2: two account cards
  const cardTex = (bg, ink, label) => canvasTex(512, 320, g => {
    g.fillStyle = bg; g.beginPath(); g.roundRect(0, 0, 512, 320, 34); g.fill();
    g.fillStyle = '#e9c46a'; g.beginPath(); g.roundRect(44, 100, 84, 64, 10); g.fill();
    g.fillStyle = ink; g.font = '900 52px Inter'; g.textAlign = 'left'; g.fillText(label, 44, 250);
    g.font = '800 30px Inter'; g.globalAlpha = .7; g.fillText('•••• •••• ••••', 160, 146); g.globalAlpha = 1;
  });
  const cards = [['#0f6a45', '#ffffff', 'ACCOUNT 1'], ['#FFC83D', '#1b1406', 'ACCOUNT 2']].map(([bg, ink, l]) => {
    const m = new THREE.Mesh(new RoundedBoxGeometry(1.9, 1.19, .06, 3, .1), [std(0x222222), std(0x222222), std(0x222222), std(0x222222), new THREE.MeshStandardMaterial({map: cardTex(bg, ink, l), roughness: .35}), std(0x222222)]);
    m.castShadow = true; scene.add(m); return m;
  });

  // ---------------- step 3: three ₹500 notes
  const noteTex = canvasTex(512, 240, g => {
    g.fillStyle = '#cfd8c4'; g.fillRect(0, 0, 512, 240);
    g.strokeStyle = '#6d7f62'; g.lineWidth = 10; g.strokeRect(10, 10, 492, 220);
    g.fillStyle = '#e6ecdc'; g.beginPath(); g.arc(380, 120, 70, 0, 7); g.fill();
    g.fillStyle = '#3f5236'; g.font = '400 96px "Archivo Black"'; g.textAlign = 'left'; g.textBaseline = 'middle'; g.fillText('₹500', 34, 124);
  });
  const notes = [0, 1, 2].map(() => { const m = new THREE.Mesh(new THREE.BoxGeometry(1.5, .7, .02), [std(0xcfd8c4), std(0xcfd8c4), std(0xcfd8c4), std(0xcfd8c4), new THREE.MeshStandardMaterial({map: noteTex, roughness: .7}), std(0xcfd8c4)]); m.castShadow = true; scene.add(m); return m; });

  // ---------------- fx
  const gems = new Gems({n: 28}); scene.add(gems.g);
  const rays = new Rays({color: '#fff3c4'}); scene.add(rays.g);
  const party = new Confetti({n: 140, seed: 8}); scene.add(party.g);
  const hype = new HookFX({hits: [0, .5, 1.0, 1.5, 2.05], rays: false});
  const shockK = new Shock(), shockD = new Shock(), shockS = new Shock({color: 0xffd36b}); scene.add(shockK.g, shockD.g, shockS.g);
  const KX = -1.75, DX = 1.75;

  // ---------------- HUD
  const h = hud();
  const slam = h.slam({top: 300, size: 112});
  const steps3 = h.slam({top: 300, size: 150, color: '#ffffff'});
  const big = h.slam({top: 520, size: 190});
  const endHead = h.slam({top: 250, size: 120, color: '#ffffff'});
  const duo = h.duo({top: 200});
  const stepTag = h.tag(), doneTag = h.tag(), paidTag = h.tag(), qTag = h.tag();
  const bub = h.bubble(), bubEl = h.root.querySelector('.bub'), zz = h.zzz();
  const cd = h.countdown({step: .42, top: 520});
  const disc = h.disclaimer(`Example: ₹${DAILY} a day of essentials × ${DAYS} days. Plain cash, no returns. Your needs may differ.`, {top: 1480});
  const caps = h.captions([
    [S.s1[0] + .05, S.s1[1], 'Do branch work today.', {hl: ['today.']}],
    [S.s2[0] + .05, S.s2[1], 'Keep a second way to pay.', {hl: ['second']}],
    [S.s3[0] + .05, 11.95, `Keep cash for ${DAYS} days.`, {hl: ['cash']}],
    [11.95, S.s3[1], 'How much? Guess!', {hl: ['Guess!']}],
    [S.reveal[0] + .35, S.reveal[1], 'Chai. Auto. Groceries.', {green: ['Groceries.']}],
    [S.day[0] + .05, S.day[1], 'Next day: bank CLOSED.', {red: ['CLOSED.']}],
  ], {top: 1345});
  const css = document.createElement('style');
  css.textContent = '.wh .cap2{font-size:64px} .wh .disc{opacity:1;font-weight:600;font-size:26px;text-shadow:0 0 3px #000,0 2px 8px rgba(0,0,0,.8)}'; document.head.appendChild(css);
  // step badge under the counter
  const badge = kit.el('div', '', h.root);
  badge.style.cssText = "position:absolute;left:0;right:0;top:455px;text-align:center;font:400 52px 'Archivo Black';color:#1b1406";
  const badgeIn = kit.el('span', '', badge);
  badgeIn.style.cssText = 'display:inline-block;background:#FFC83D;padding:4px 32px;border-radius:18px;box-shadow:0 10px 30px rgba(0,0,0,.3);border:5px solid #fff';
  const stepAt = t => in_(t, S.s1) ? 1 : in_(t, S.s2) ? 2 : in_(t, S.s3) ? 3 : 0;
  const stepStart = [0, S.s1[0], S.s2[0], S.s3[0]];
  const cta = h.slam({top: 1250, size: 46, color: '#1b1406'});
  cta.el.style.cssText += ';left:150px;right:150px;background:#FFC83D;border-radius:40px;padding:16px 0;font-family:Inter;font-weight:900;letter-spacing:0';
  const follow = h.slam({top: 1370, size: 40, color: '#ffffff'});
  follow.el.style.cssText += ';font-family:Inter;font-weight:800;letter-spacing:0';

  // live clock for the duo label
  const clock = t => {
    if (t >= S.day[0]) return 'NEXT DAY · CASH IN HAND';
    const m = Math.round(lerp(11 * 60, 21 * 60 + 30, cl(t, S.s1[0], S.reveal[1])));
    const hh = Math.floor(m / 60), mm = m % 60, ap = hh >= 12 ? 'PM' : 'AM';
    return `CASH IN HAND · ${((hh + 11) % 12) + 1}:${String(mm).padStart(2, '0')} ${ap}`;
  };
  const noteT = [S.reveal[0], S.reveal[0] + .2, S.reveal[0] + .4];
  const PAY = 17.75;
  const cashAt = t => t < S.reveal[0] ? null : t < PAY ? noteT.filter(x => t >= x).length * DAILY : AFTER;
  const ready = t => t >= S.reveal[0] ? 3 : t >= 8.3 ? 2 : t >= 5.0 ? 1 : 0;

  const events = [
    ...hype.events(), {t: .5, kind: 'thunk'}, {t: .52, kind: 'buzz', gain: .5}, {t: 1.0, kind: 'boing', gain: .5}, {t: 1.5, kind: 'boing', gain: .5},
    {t: .25, kind: 'clink'}, {t: 1.25, kind: 'clink'}, {t: 2.4, kind: 'pop'}, {t: 2.7, kind: 'pop'}, {t: 3.0, kind: 'pop'},
    ...cuts.map(c => ({t: c - .1, kind: 'whoosh', gain: .6})),
    {t: 3.6, kind: 'pop'}, {t: 5.0, kind: 'ding'}, {t: 5.5, kind: 'pop', gain: .6},
    {t: 6.9, kind: 'pop'}, {t: 7.5, kind: 'pop'}, {t: 8.3, kind: 'ding'}, {t: 8.8, kind: 'pop', gain: .6},
    {t: 10.0, kind: 'pop'}, {t: 10.7, kind: 'pop', gain: .6}, {t: 12.6, kind: 'tick'}, {t: 13.02, kind: 'tick'}, {t: 13.44, kind: 'tick'},
    {t: 13.0, kind: 'riser', len: .95}, {t: 14.0, kind: 'reveal'}, {t: 14.02, kind: 'boom', gain: .6},
    {t: 14.2, kind: 'cash'}, {t: 14.4, kind: 'cash'}, {t: 15.5, kind: 'pop'},
    {t: 16.6, kind: 'thunk'}, {t: PAY, kind: 'cash'}, {t: 18.0, kind: 'pop'}, {t: 18.55, kind: 'boing', gain: .6},
    {t: 19.6, kind: 'impact', gain: .6}, {t: 20.2, kind: 'pop'}, {t: 20.7, kind: 'ding'}, {t: 22.0, kind: 'whoosh', gain: .5},
  ];

  const V = (x, y, z) => new THREE.Vector3(x, y, z);

  function frame(t) {
    const whipX = whipCuts(t, cuts);
    const hook = in_(t, S.hook), end = t >= S.end[0];

    // ---------- sky
    if (hook) sky('studio');
    else if (in_(t, S.s1)) sky('day', {from: 'studio', mix: cl(t, 3.4, 3.6)});
    else if (in_(t, S.s2)) sky('sunset', {from: 'day', mix: cl(t, 6.6, 6.8)});
    else if (in_(t, S.s3)) sky('night', {from: 'sunset', mix: cl(t, 9.8, 10.0)});
    else if (in_(t, S.reveal)) sky('night');
    else if (in_(t, S.day)) sky('day', {from: 'night', mix: cl(t, 16.5, 16.75)});
    else sky('studio', {from: 'day', mix: cl(t, 19.4, 19.6)});
    gems.g.visible = hook || end || in_(t, S.reveal); gems.at(t);

    // ---------- shutter: falls in the hook (slams at .5), open for steps 1-2, down at night and next day, lifts at the end and falls again into the loop
    let sh = 1;
    if (hook) sh = t < .5 ? 0.35 + .65 * (t / .5) ** 2 : 1 - Math.abs(Math.sin((t - .5) * 14)) * .05 * Math.exp(-(t - .5) * 7);
    else if (in_(t, S.s1) || in_(t, S.s2)) sh = .02;
    else if (end) sh = t < 21.8 ? lerp(1, .02, ease(cl(t, 19.4, 20.0))) : lerp(.02, .35, cl(t, 21.8, 22.4));
    setShutter(sh);
    shockS.at(t, .5, [0, -3.4], {size: 5});
    stall.visible = in_(t, S.day);

    // ---------- characters: positions
    let kx = KX, kz = 0, dx = DX, dz = 0, ky = 0, dy = 0, kRot = 0, dRot = 0;
    const lk = land(t - .65), ld = land(t - 1.15);
    if (hook) { ky = lk.y; dy = ld.y; }
    if (end && t > 21.75) { const j = (t - 21.75) / .65; ky = dy = j * j * 14; }
    if (in_(t, S.s1)) { const w = eio(cl(t, 3.6, 4.9)); kx = lerp(-2.6, -.8, w); kz = lerp(.6, -1.6, w); kRot = t < 4.9 ? .5 : -.2; dx = 1.5; dz = -.4; }
    if (in_(t, S.day)) { const w = eio(cl(t, 16.8, 17.6)); kx = lerp(-3.6, .75, w); kz = lerp(1.6, 1.0, w); kRot = t < 17.6 ? 1.1 : -.3; dx = lerp(-4.4, -2.6, eio(cl(t, 17.1, 17.7))); dz = -.4; dRot = .35; }
    if (end) { kx = -.5; dx = 1.9; dz = -1.9; dRot = -.3; }
    kabir.g.position.set(kx, FEET + ky, kz); kabir.g.rotation.y = kRot;
    dev.g.position.set(dx, FEET + dy, dz); dev.g.rotation.y = dRot;
    shockK.at(t, .65 + .35, [KX, 0]); shockD.at(t, 1.15 + .35, [DX, 0]);

    // ---------- characters: acting
    let km = 'happy', dm = 'happy', kl = [0, 0], dl = [0, 0], kp = {}, dp = {}, shades = 0;
    if (hook) { km = t < 1.6 ? 'shocked' : 'determined'; dm = t < 2.2 ? 'worried' : 'shocked'; kl = [0, 1]; dl = [-1, 1];
      if (t < 1.6) kp = {squash: lk.squash}; dp = {squash: ld.squash}; if (t > 2.3) kp = {point: 1}; }
    else if (in_(t, S.s1)) { km = t < 5.0 ? 'determined' : 'grin'; dm = 'sleepy'; kl = [0, 0]; kp = {walk: t > 3.6 && t < 4.9 ? 1 : 0, hold: 1, cheer: t > 5.1 ? .5 : 0}; dp = {bob: .3}; }
    else if (in_(t, S.s2)) { km = t < 8.3 ? 'happy' : 'wink'; dm = t < 8.6 ? 'grin' : 'smug'; kl = [0, -1]; dl = [-1, 0]; kp = {point: t < 8.3 ? 1 : 0, cheer: t >= 8.3 ? .6 : 0}; dp = {hold: 1}; }
    else if (in_(t, S.s3)) { km = t < 11.95 ? 'determined' : 'worried'; dm = t < 11.6 ? 'grin' : 'bored'; kl = t < 11.95 ? [1, 0] : [0, -1]; dl = [-1, 0]; dp = {hold: 1, lean: t < 11.6 ? .3 : 0}; }
    else if (in_(t, S.reveal)) { km = t < 15.5 ? 'grin' : 'smug'; dm = 'shocked'; kl = [0, -1]; dl = [-1, 0]; kp = {cheer: t < 15.5 ? 1 : .2}; dp = {hold: 1}; }
    else if (in_(t, S.day)) { km = t < PAY ? 'happy' : t < 18.5 ? 'grin' : 'smug'; dm = t < 17.9 ? 'shocked' : 'sad'; kl = [1, 0]; dl = [1, 0];
      kp = {walk: t > 16.8 && t < 17.6 ? 1 : 0, hold: t > PAY ? 1 : 0}; dp = {hold: 1}; shades = cl(t, 18.5, 18.9); }
    else { km = t < 20.8 ? 'smug' : 'wink'; dm = t < 20.5 ? 'worried' : 'grin'; kl = [0, 0]; dl = [-1, 0]; shades = t < 21.6 ? 1 : 1 - cl(t, 21.6, 21.8); kp = {wave: t > 20.4 && t < 21.6 ? 1 : 0}; dp = {hold: 1}; }
    kabir.set(km, t, {look: kl}).pose(t, {...kp, shades});
    dev.set(dm, t, {look: dl}).pose(t, dp);
    pouch.scale.setScalar(t >= S.reveal[0] + 1.0 ? 1.25 : 1);
    slip.visible = in_(t, S.s1) && t < 5.1;
    cup.visible = in_(t, S.day) && t >= PAY;
    phone.visible = !in_(t, S.s1);

    // ---------- step 2 cards
    cards.forEach((c, i) => {
      const lt = t - (6.9 + i * .6), on = in_(t, S.s2) && lt > 0; c.visible = on; if (!on) return;
      const k = spring(lt, {damping: 9, stiffness: 220});
      c.position.set(KX + (i ? 1.45 : -.55), FEET + 2.4 + i * .35 + Math.sin(t * 2 + i) * .08, .4 + i * .2);
      c.rotation.set(-.1, (1 - k) * 3 + (i ? -.25 : .25), (i ? -.12 : .1)); c.scale.setScalar(Math.max(.01, k));
    });
    // ---------- notes: fly in one per day at the reveal, fan above Kabir, tuck away next day
    notes.forEach((n, i) => {
      const lt = t - noteT[i], on = t >= noteT[i] && t < S.day[0]; n.visible = on; if (!on) return;
      const p = ease(cl(lt, 0, .35));
      const tx = KX + .7 + (i - 1) * 1.05, ty = FEET + 2.35 + (i === 1 ? .3 : 0), tz = .5;
      n.position.set(lerp(tx + 4, tx, p), lerp(ty + 6, ty, p) + Math.sin(t * 2.4 + i) * .06, tz + i * .05);
      n.rotation.set(0, (1 - p) * 4, (i - 1) * -.22 + (1 - p) * 2);
      n.scale.setScalar(lerp(.6, 1, p));
    });

    // ---------- confetti
    party.at(t, t >= S.reveal[0] && t < S.day[0] ? S.reveal[0] : 99, {center: [KX + .8, 1, 0], spread: 5, height: 10});

    // ---------- camera
    const p = (a, b) => ease(cl(t, a, b));
    const HC = [.3, 3.4, 21], HL = [0, 2.3, -1];
    if (hook) { const q = p(0, 3.4); aim([whipX + HC[0], HC[1], HC[2] - q * 1.8], HL); }
    else if (in_(t, S.s1)) { const q = p(3.4, 6.6); aim([whipX - 4 + q * 1.2, 3.2, 18 - q * 1.2], [-.3, 1.9, -1.2]); }
    else if (in_(t, S.s2)) { const q = p(6.6, 9.8); aim([whipX + 1.8 - q * .8, 2.4, 17 - q * 1.2], [-.4, 2.2, 0]); }
    else if (in_(t, S.s3)) { const q = eio(cl(t, 9.8, 14.0)); aim([whipX - 1.4 + q * .8, 3.0, 16 - q * 3], [-.6, 1.8, 0]); }
    else if (in_(t, S.reveal)) { const q = p(14.0, 14.7); aim([whipX - .4, lerp(2.8, 3.2, q), lerp(13, 17.5, q)], [-.3, 2.3, 0]); }
    else if (in_(t, S.day)) { const q = eio(cl(t, 16.9, 17.7)), z = p(17.7, 19.4);
      aim([whipX + lerp(0, .7, q), lerp(2.1, 3.2, q), lerp(3.6, 20, q) - z * 1.2], [lerp(0, .5, q), lerp(2.0, 1.9, q), lerp(-5, -1, q)]); }
    else { const q = p(19.4, 20.2), r = eio(cl(t, 21.6, 22.4)); aim([whipX + lerp(-.3, HC[0], r), lerp(2.9, HC[1], r), lerp(lerp(17, 14.5, q), HC[2], r)], [lerp(-.3, HL[0], r), lerp(1.8, HL[1], r), lerp(0, HL[2], r)]); }
    // rays behind the action in the hook, the reveal and the end card
    const raysOn = hook ? .13 : in_(t, S.reveal) ? .16 : end ? .12 : 0;
    rays.g.position.set(hook ? 0 : KX + .5, hook ? 4 : 3.2, -3); rays.g.lookAt(cam.position); rays.at(t, raysOn);

    if (t < 2.6) hype.at(t, {from: [0, 3, -8]});
    else hype.fly.at(t, end ? 22.15 : 99, {from: [0, 3, -8]});
    // reveal punch
    if (in_(t, S.reveal)) { const d = t - S.reveal[0]; if (d < .5) { flash(.6 * Math.max(0, 1 - d / .12)); shake(.8 * Math.max(0, 1 - d / .35)); cam.fov -= Math.exp(-d * 8) * 6; } }
    if (Math.abs(t - PAY) < .2) shake(.3 * (1 - Math.abs(t - PAY) / .2));
    if (end) { const d = t - 19.6; if (d > 0 && d < .4) { flash(.3 * (1 - d / .1)); shake(.5 * (1 - d / .4)); } }
    for (const c of cuts) if (t >= c && t < c + .07) flash(.3);

    // ---------- HUD (pinned labels need this frame's camera, frames render out of order)
    cam.updateProjectionMatrix(); cam.updateMatrixWorld(true);
    slam.at(t < 2.05 ? t + .2 : -1, 'BANK CLOSED<br>TOMORROW?<small>3 steps to stay ready.</small>', {out: 2.2});
    steps3.at(t >= 2.05 && hook ? t - 2.05 : -1, '3 STEPS<small style="color:#FFC83D">Kabir did all 3. Dev?</small>', {out: 1.35});
    stepTag.at(hook && t > .55 && t < 2.1 ? t - .55 : -1, 'STRIKE DAY', V(2.4, 3.4, -3), {bg: '#E5463E', rot: -8, size: 60});
    const closeUp = t >= S.day[0] && t < 17.5;   // clean shot of the CLOSED shutter, then the counter pops back
    const showDuo = t >= S.s1[0] && t < S.end[0] && !closeUp;
    const cash = cashAt(t), rd = ready(t);
    duo.at(showDuo ? t - (t >= S.day[0] ? 17.5 : S.s1[0]) : -1, [
      {name: 'Kabir', value: cash == null ? '₹ ???' : fmt(cash, '₹'), sub: '', pill: rd >= 3 ? 'READY 3/3 ✓' : `READY ${rd}/3`, pillColor: rd >= 3 ? '#FFC83D' : '#1f9e63'},
      {name: 'Dev', value: '₹0', sub: '', pill: t >= S.day[0] ? 'STUCK' : 'READY 0/3', pillColor: '#FF5A5A', color: '#ffffff'},
    ], {label: clock(t)});
    const st = stepAt(t); badge.style.display = st ? '' : 'none';
    if (st) {
      const doneAt = [0, 5.0, 8.3, 99][st], done = t >= doneAt;
      const k = done ? 1 + .25 * (1 - spring(t - doneAt, {damping: 8, stiffness: 300})) : spring(t - stepStart[st] - .05, {damping: 9, stiffness: 300});
      badgeIn.textContent = done ? `STEP ${st} DONE ✓` : `STEP ${st} OF 3`;
      badgeIn.style.background = done ? '#1f9e63' : '#FFC83D'; badgeIn.style.color = done ? '#fff' : '#1b1406';
      badgeIn.style.transform = `rotate(${done ? 3 : -3}deg) scale(${Math.max(0, k)})`;
    }
    caps.at(t);
    // step 1
    doneTag.at(in_(t, S.s1) && t > 5.0 ? t - 5.0 : -1, 'DEPOSITED ✓', V(-.9, 4.0, -1.8), {bg: '#1f9e63', rot: -6, size: 52});
    zz.at(t, in_(t, S.s1), dev.top(1.6));
    let bt = -1, btxt = '';
    if (in_(t, S.s1) && t > 5.4) { bt = t - 5.4; btxt = "I'll go tomorrow…"; }
    else if (in_(t, S.s2) && t > 8.6) { bt = t - 8.6; btxt = 'one app is enough'; }
    else if (in_(t, S.s3) && t > 10.4 && t < 11.6) { bt = t - 10.4; btxt = 'who carries cash?'; }
    else if (in_(t, S.day) && t > 18.0) { bt = t - 18.0; btxt = 'bro… pay for my chai?'; }
    bub.at(bt, btxt, dev.top(in_(t, S.day) ? 1.75 : 1.7));
    if (bt >= 0) { const w = bubEl.offsetWidth, x = parseFloat(bubEl.style.left); bubEl.style.left = Math.min(1000 - w / 2, Math.max(80 + w / 2, x)) + 'px';
      bubEl.style.top = Math.max(620, parseFloat(bubEl.style.top)) + 'px'; }
    // step 3 guess
    const ci = cd.at(in_(t, S.s3) ? t - 12.6 : -1);
    if (ci === 3) cd.at(-1);
    qTag.at(in_(t, S.s3) && t > 10.1 ? t - 10.1 : -1, '₹ ???', V(-.1, FEET - .55, 1.4), {bg: '#FFC83D', color: '#1b1406', rot: -6, size: 80});
    big.at(in_(t, S.reveal) && t < 16.4 ? t - S.reveal[0] : -1, `${fmt(BUFFER, '₹')}<small>₹${DAILY} a day × ${DAYS} days</small>`, {out: 2.3});
    paidTag.at(in_(t, S.day) && t > PAY ? t - PAY : -1, `PAID ₹${CHAI} IN CASH ✓`, V(2.6, FEET + 1.4, 1.2), {bg: '#1f9e63', rot: -7, size: 46});
    disc.at(t >= S.reveal[0] && t < S.end[0]);
    // end card
    endHead.at(end && t < 22.25 ? t - 19.55 : -1, 'READY…<br>or RUSHING?', {out: 2.65});
    cta.at(end && t > 20.1 && t < 22.25 ? t - 20.1 : -1, 'Comment READY or RUSH', {out: 2.1});
    follow.at(end && t > 20.6 && t < 22.25 ? t - 20.6 : -1, 'Follow RXT for better financial health', {out: 1.6});
  }
  return {duration, bpm: 120, music: {style: 'bounce'}, cover: 14.8, cuts, events, frame};
}
