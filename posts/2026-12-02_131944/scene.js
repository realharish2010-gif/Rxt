// "₹3,000 vs ₹9,000 a month. Who wins?" Part 2 of Aarav vs Rohan, on a sunny athletics track.
// Meera (gold, green headband) saves ₹3,000 a month from 22. Arjun (silver, backwards cap, phone)
// says "later", then saves 3x more (₹9,000) from 35. Both stop at 60. Their coin towers race on the
// lanes while the sky goes from morning to sunset (a life passing). Reveal: Meera put in about half
// and ends ₹1 crore+ ahead. Growth at an ASSUMED 12% a year, compounded monthly, computed below.
// Loop: Meera jumps off her tower, whip back to the empty start line, and they drop in again.
export default async function (kit) {
  const {THREE, scene, cam, flash, shake, fmt, cl, ease, eio, el, pin, canvasTex} = kit;
  const world = await import('/reel3d/world.js');
  const {Buddy, Tower, Confetti, Shock, FlyBy, land, HookFX, sky, aim, whipCuts, hud, spring, T} = world;
  kit.post({bloom: .16, threshold: .95, radius: .35});
  kit.renderer.toneMappingExposure = .92;
  // deeper skies than the presets, so white/gold text pops at the top of the frame
  const grad = stops => canvasTex(4, 512, (g, w, hh) => { const gr = g.createLinearGradient(0, 0, 0, hh); stops.forEach((c, i) => gr.addColorStop(i / (stops.length - 1), c)); g.fillStyle = gr; g.fillRect(0, 0, w, hh); });
  const SKY_DAY = grad(['#1450a8', '#2f7fd6', '#7fc0f0', '#cdeaff']), SKY_SUN = grad(['#2a1f5c', '#7b3a78', '#e0626a', '#ffb070']);

  // ---------------- the maths (monthly deposits at the end of each month, 1% a month = assumed 12% a year)
  const RATE = .12, r = RATE / 12;
  const fv = (p, n) => n <= 0 ? 0 : p * (Math.pow(1 + r, n) - 1) / r;
  const M_AMT = 3000, A_AMT = 9000, M_START = 22, A_START = 35, END = 60;
  const mVal = age => fv(M_AMT, (age - M_START) * 12), aVal = age => fv(A_AMT, (age - A_START) * 12);
  const mIn = age => M_AMT * Math.max(0, (age - M_START) * 12), aIn = age => A_AMT * Math.max(0, (age - A_START) * 12);
  const M_FINAL = mVal(END), A_FINAL = aVal(END), GAP = M_FINAL - A_FINAL;
  const L = v => v >= 1e7 ? `₹${(v / 1e7).toFixed(2)} Cr` : v >= 1e5 ? `₹${(v / 1e5).toFixed(2).replace(/\.00$/, '')} L` : fmt(v, '₹');

  // ---------------- timeline
  const T0 = 5.0, T1 = 16.0;                       // age 22 -> age 60
  const ageAt = t => M_START + (END - M_START) * cl(t, T0, T1);
  const tAge = a => T0 + (a - M_START) / (END - M_START) * (T1 - T0);
  const T_ARJ = tAge(A_START);                     // 8.76 s
  const T_50L = (() => { let a = 22; while (mVal(a) < 5e6) a += 1 / 120; return tAge(a); })();
  const T_1CR = (() => { let a = 22; while (mVal(a) < 1e7) a += 1 / 120; return tAge(a); })();
  const T_END = 18.8, T_LOOP = 22.45, duration = 23;
  const cuts = [T_END, T_LOOP];
  const lerp = (a, b, p) => a + (b - a) * p;

  // ---------------- the stadium set
  const SC = 1.2, FEET = 1.45 * SC, AX = -1.65, RX = 1.65;
  const mat = (c, o = {}) => new THREE.MeshStandardMaterial({color: c, roughness: .8, flatShading: true, ...o});
  const set = new THREE.Group(); scene.add(set);
  const track = new THREE.Mesh(new THREE.PlaneGeometry(9.4, 150), mat(0x9E3F2A)); track.rotation.x = -Math.PI / 2; track.position.set(0, .012, -5); track.receiveShadow = true; set.add(track);
  const white = new THREE.MeshBasicMaterial({color: 0xffffff});
  for (const x of [-4.4, 0, 4.4]) { const l = new THREE.Mesh(new THREE.PlaneGeometry(.12, 150), white); l.rotation.x = -Math.PI / 2; l.position.set(x, .02, -5); set.add(l); }
  const start = new THREE.Mesh(new THREE.PlaneGeometry(8.8, .35), white); start.rotation.x = -Math.PI / 2; start.position.set(0, .021, 1.6); set.add(start);
  // finish arch with a chequered banner far down the lanes
  const chk = canvasTex(512, 64, g => { for (let i = 0; i < 32; i++) for (let j = 0; j < 4; j++) { g.fillStyle = (i + j) % 2 ? '#111' : '#fff'; g.fillRect(i * 16, j * 16, 16, 16); } });
  const banner = new THREE.Mesh(new THREE.BoxGeometry(10, 1, .2), [mat(0x222222), mat(0x222222), mat(0x222222), mat(0x222222), new THREE.MeshStandardMaterial({map: chk, roughness: .7}), mat(0x222222)]);
  banner.position.set(0, 6.4, -16); set.add(banner);
  for (const x of [-5, 5]) { const p = new THREE.Mesh(new THREE.CylinderGeometry(.16, .16, 6.9, 8), mat(0xeeeeee)); p.position.set(x, 3.45, -16); set.add(p); }
  // bleachers with a cheering crowd (instanced: cheap)
  const tierM = mat(0x3f5f8f), tierM2 = mat(0x35507a);
  for (let k = 0; k < 6; k++) { const b = new THREE.Mesh(new THREE.BoxGeometry(70, 1.2 + k * 1.2, 2.2), k % 2 ? tierM : tierM2); b.position.set(0, (1.2 + k * 1.2) / 2, -24 - k * 2.2); b.receiveShadow = true; set.add(b); }
  const NC = 300, bodyG = new THREE.BoxGeometry(.8, 1, .5), headG = new THREE.BoxGeometry(.55, .55, .5);
  const bodies = new THREE.InstancedMesh(bodyG, mat(0xffffff), NC), heads = new THREE.InstancedMesh(headG, mat(0xffffff), NC);
  bodies.frustumCulled = heads.frustumCulled = false; set.add(bodies, heads);
  const SHIRTS = [0xff5d8f, 0x4fd1c5, 0x8b5cf6, 0xffb020, 0x3b82f6, 0xef4444, 0x22c55e, 0xffffff, 0x1f9e63], SKINS = [0x8d5a3b, 0xc68642, 0xe0ac69, 0x6b4226, 0xf1c27d];
  const crowd = []; const col = new THREE.Color();
  for (let i = 0; i < NC; i++) { const k = i % 6, x = -33 + Math.floor(i / 6) * 1.32 + (k % 2) * .6 + (kit.rnd() - .5) * .3;
    crowd.push({x, y: 1.2 + k * 1.2, z: -24 - k * 2.2 + .3, ph: kit.rnd() * 6, amp: .5 + kit.rnd() * .7});
    bodies.setColorAt(i, col.setHex(SHIRTS[Math.floor(kit.rnd() * SHIRTS.length)])); heads.setColorAt(i, col.setHex(SKINS[Math.floor(kit.rnd() * SKINS.length)])); }
  const dmy = new THREE.Object3D();
  const crowdAt = (t, cheer) => { crowd.forEach((c, i) => { const j = Math.max(0, Math.sin(t * 9 * (.8 + c.amp * .3) + c.ph)) * .45 * cheer * c.amp + Math.sin(t * 2 + c.ph) * .04;
    dmy.position.set(c.x, c.y + .5 + j, c.z); dmy.rotation.set(0, 0, 0); dmy.updateMatrix(); bodies.setMatrixAt(i, dmy.matrix);
    dmy.position.y += .78; dmy.rotation.z = Math.sin(t * 6 + c.ph) * .15 * cheer; dmy.updateMatrix(); heads.setMatrixAt(i, dmy.matrix); });
    bodies.instanceMatrix.needsUpdate = heads.instanceMatrix.needsUpdate = true; };

  // ---------------- the cast
  const meera = new Buddy({metal: 'gold', shades: true, scale: SC, seed: 1});
  const arjun = new Buddy({metal: 'silver', scale: SC, seed: 2});
  scene.add(meera.g, arjun.g);
  // Meera: green sweatband + ponytail
  const band = new THREE.Mesh(new THREE.BoxGeometry(1.5, .2, .52), T.gem.clone()); band.material.transparent = false; band.material.opacity = 1; band.material.color.setHex(0x16a463);
  band.position.set(0, .64, 0); meera.root.add(band);
  const stripe = new THREE.Mesh(new THREE.BoxGeometry(1.52, .05, .54), T.white); stripe.position.set(0, .64, 0); meera.root.add(stripe);
  const hairM = mat(0x2a1a12, {flatShading: false, roughness: .6});
  const tail = new THREE.Group(); tail.position.set(.78, .62, -.12); meera.root.add(tail);
  const tie = new THREE.Mesh(new THREE.SphereGeometry(.13, 10, 8), mat(0x16a463)); tail.add(tie);
  const pony = new THREE.Mesh(new THREE.CapsuleGeometry(.16, .55, 4, 10), hairM); pony.position.set(.22, -.3, 0); pony.rotation.z = .6; tail.add(pony);
  kit.shadowed(tail);
  // Arjun: backwards cap + phone
  const capM = mat(0x2f6fde);
  const cap = new THREE.Group(); cap.position.set(0, .62, 0); arjun.root.add(cap);
  const dome = new THREE.Mesh(new THREE.SphereGeometry(.8, 14, 8, 0, Math.PI * 2, 0, Math.PI / 2), capM); dome.scale.set(1, .72, .5); cap.add(dome);
  const brim = new THREE.Mesh(new THREE.BoxGeometry(.9, .07, .55), capM); brim.position.set(0, .03, -.45); cap.add(brim);
  const btn = new THREE.Mesh(new THREE.SphereGeometry(.08, 8, 6), mat(0xffffff)); btn.position.y = .58; cap.add(btn);
  kit.shadowed(cap);
  const phoneTex = canvasTex(64, 112, (g, w, h) => { const gr = g.createLinearGradient(0, 0, 0, h); gr.addColorStop(0, '#ff5d8f'); gr.addColorStop(1, '#8b5cf6'); g.fillStyle = gr; g.fillRect(0, 0, w, h); g.fillStyle = 'rgba(255,255,255,.8)'; for (let i = 0; i < 4; i++) g.fillRect(8, 14 + i * 24, 48, 12); });
  const phone = new THREE.Mesh(new THREE.BoxGeometry(.3, .5, .05), [mat(0x111111), mat(0x111111), mat(0x111111), mat(0x111111), new THREE.MeshBasicMaterial({map: phoneTex}), mat(0x111111)]);
  phone.position.set(.05, -.78, .16); arjun.arms[1].add(phone);
  const aCoin = world.tcoin(.26); aCoin.rotation.x = Math.PI / 2; aCoin.position.set(.1, -.74, .14); arjun.arms[1].add(aCoin);

  const towerM = new Tower({max: 170, r: 1.0, h: .12, seed: 3}); towerM.g.position.x = AX; scene.add(towerM.g);
  const towerA = new Tower({max: 120, r: 1.0, h: .12, metal: 'silver', seed: 4}); towerA.g.position.x = RX; scene.add(towerA.g);
  const dropMc = world.tcoin(.78), dropAc = world.tcoin(.78, 'silver'); dropMc.scale.y = dropAc.scale.y = .6; scene.add(dropMc, dropAc);
  const PER = M_FINAL / 160;                       // ₹ per coin, same scale for both towers
  const shockM = new Shock(), shockA = new Shock(), shockGo = new Shock({color: 0x5CFFB0}); scene.add(shockM.g, shockA.g, shockGo.g);
  const fly = new FlyBy({n: 16, seed: 21, silver: .4}); scene.add(fly.g);
  const hype = new HookFX({hits: [0, .9, 1.8], burst: false});
  const confetti = new Confetti({n: 150, seed: 8}); scene.add(confetti.g);
  const pop = new Confetti({n: 50, seed: 12}); scene.add(pop.g);

  // ---------------- HUD
  const h = hud();
  const css = document.createElement('style');
  css.textContent = `
  .ol{text-shadow:-4px -4px 0 #0d2a4a,4px -4px 0 #0d2a4a,-4px 4px 0 #0d2a4a,4px 4px 0 #0d2a4a,0 -5px 0 #0d2a4a,0 5px 0 #0d2a4a,-5px 0 0 #0d2a4a,5px 0 0 #0d2a4a,0 12px 30px rgba(0,0,0,.4)!important}
  .hk{display:flex;align-items:baseline;justify-content:center;gap:22px}
  .hk .vsx{font:400 64px 'Archivo Black';color:#fff;background:#E5463E;border-radius:50%;width:104px;height:104px;line-height:104px;display:inline-block;align-self:center;border:6px solid #fff;text-shadow:none}
  .nlab{position:absolute;transform:translate(-50%,-100%);background:#fff;border-radius:26px;padding:12px 26px 14px;text-align:center;box-shadow:0 12px 30px rgba(0,0,0,.3);white-space:nowrap}
  .nlab b{display:block;font:400 48px/1.05 'Archivo Black';color:#12355c;letter-spacing:1px}
  .nlab span{display:block;font:800 32px 'Inter';color:#444}
  .cta{position:absolute;left:150px;right:150px;text-align:center;background:#FFC83D;color:#1b1406;border-radius:46px;padding:18px 0;font:900 48px 'Inter';box-shadow:0 12px 34px rgba(0,0,0,.35)}
  .fol{position:absolute;left:80px;right:80px;text-align:center;font:800 46px 'Inter';color:#fff}
  .wh .disc{opacity:1!important;font-weight:600!important;font-size:25px!important;background:rgba(8,20,40,.55);border-radius:18px;padding:8px 18px;left:110px!important;right:110px!important}
  .panel{position:absolute;left:56px;right:56px;top:198px;height:292px;border-radius:36px;background:rgba(10,24,52,.55);box-shadow:0 10px 40px rgba(0,0,0,.25)}
  .wh .cap2{text-shadow:-3px -3px 0 #0d2a4a,3px -3px 0 #0d2a4a,-3px 3px 0 #0d2a4a,3px 3px 0 #0d2a4a,0 -4px 0 #0d2a4a,0 4px 0 #0d2a4a,-4px 0 0 #0d2a4a,4px 0 0 #0d2a4a,0 10px 26px rgba(0,0,0,.45)!important;-webkit-text-stroke:0!important}
  .wh .duo .n{text-shadow:0 3px 10px rgba(0,0,0,.5)} .wh .cnt .l{color:#fff!important;text-shadow:0 3px 10px rgba(0,0,0,.5)}
  .wh .duo .s{text-shadow:0 2px 8px rgba(0,0,0,.6);opacity:1!important;font-weight:700!important}
  `;
  document.head.appendChild(css);
  const hook = h.slam({top: 250, size: 104});
  hook.el.classList.add('ol');
  const HOOK_HTML = `<div class="hk"><span>₹3,000</span><span class="vsx">vs</span><span style="color:#fff">₹9,000</span></div><small class="ol" style="font-size:62px;margin-top:22px">a month. Who wins?</small>`;
  const go = h.slam({top: 580, size: 190, color: '#5CFFB0'}); go.el.classList.add('ol');
  const labs = [['MEERA', 'starts at 22'], ['ARJUN', 'starts at 35']].map(([n, s]) => el('div', 'nlab', h.root, `<b>${n}</b><span>${s}</span>`));
  const panel = el('div', 'panel', h.root);
  const duo = h.duo({top: 215});
  const caps = h.captions([
    [T0 + .05, 8.55, `Meera saves ₹3,000 a month.`, {hl: ['₹3,000']}],
    [8.7, 11.2, `At 35, Arjun saves ₹9,000.`, {hl: ['₹9,000.']}],
    [11.25, 13.55, 'Surely 3x more wins… right?', {hl: ['right?']}],
    [13.65, 15.95, 'The last 10 years? Ridiculous.', {hl: ['Ridiculous.']}],
    [16.45, T_END, `Half the money. ${L(GAP).replace(' Cr', '')} Cr more.`, {hl: ['Half'], green: [L(GAP).replace(' Cr', ''), 'Cr']}],
  ], {top: 1290});
  const bub = h.bubble();
  const mile = h.tag(), aTag = h.tag();
  const reveal = h.slam({top: 250, size: 128}); reveal.el.classList.add('ol');
  const endHead = h.slam({top: 270, size: 112, color: '#ffffff'}); endHead.el.classList.add('ol');
  const cta = el('div', 'cta', h.root, 'Comment MEERA or ARJUN'); cta.style.top = '1235px';
  const fol = el('div', 'fol', h.root, 'Follow RXT for better financial health'); fol.classList.add('ol'); fol.style.top = '1350px';
  const disc = h.disclaimer('Monthly deposits, compounded monthly. Illustration at an assumed 12% yearly return. Real returns vary and aren\'t guaranteed.', {top: 1462});

  const events = [
    ...hype.events(), {t: .92, kind: 'thunk'}, {t: 1.82, kind: 'thunk'},
    {t: 2.8, kind: 'pop'}, {t: 3.5, kind: 'pop'}, {t: 4.3, kind: 'whoosh', gain: .5}, {t: 4.4, kind: 'ding'}, {t: 4.42, kind: 'impact', gain: .6},
    ...[5.3, 5.9, 6.5, 7.1, 7.7, 8.3].map(t => ({t, kind: 'clink', gain: .45})), {t: 6.0, kind: 'pop'},
    {t: T_ARJ - .1, kind: 'whoosh'}, {t: T_ARJ, kind: 'impact'}, {t: T_ARJ + .05, kind: 'cash'},
    {t: 11.15, kind: 'whoosh', gain: .4}, {t: T_50L, kind: 'ding'}, {t: 13.55, kind: 'whoosh', gain: .4},
    {t: T_1CR, kind: 'cash'}, {t: T_1CR + .02, kind: 'boom', gain: .55},
    {t: 15.0, kind: 'riser', len: 1.0}, {t: 16.0, kind: 'reveal'}, {t: 16.05, kind: 'boom', gain: .7}, {t: 16.5, kind: 'pop'}, {t: 17.3, kind: 'sad', gain: .55},
    {t: T_END - .1, kind: 'whoosh'}, {t: T_END + .1, kind: 'pop'}, {t: 19.6, kind: 'ding'}, {t: 20.8, kind: 'pop', gain: .6},
    {t: 22.1, kind: 'boing'}, {t: T_LOOP - .1, kind: 'whoosh'},
  ];

  function frame(t) {
    const age = ageAt(t), loop = t >= T_LOOP;
    const vM = t < T0 || loop ? 0 : mVal(age), vA = t < T0 || loop ? 0 : aVal(age);
    // towers: the count follows the money; a coin keeps dropping on top like a monthly deposit
    const lvM = vM / PER, lvA = vA / PER;
    const topM = towerM.at(loop ? 0 : Math.floor(lvM));
    const topA = towerA.at(loop ? 0 : Math.floor(lvA));
    // the monthly deposit: a coin drops onto each tower BEHIND the character (never across a face)
    [[dropMc, AX, topM, t >= T0 && t < T1, 0], [dropAc, RX, topA, t >= T_ARJ && t < T1, .5]].forEach(([c, x, top, on, ph]) => {
      c.visible = on; if (!on) return; const f = (t * 3 + ph) % 1;
      c.position.set(x, top + (1 - f * f) * 3.6 + .06, -.95); c.rotation.set(0, f * 3, (1 - f) * 1.1); });
    const whipX = whipCuts(t, cuts);
    const maxTop = Math.max(topM, topA);

    // ---------- sky: morning -> sunset as they age, back to morning for the loop
    if (loop || t < 11.2) { sky('day', {near: 80, far: 200}); scene.background = SKY_DAY; }
    else { const mx = cl(t, 11.2, 11.7); sky('sunset', {from: 'day', mix: mx, near: 80, far: 200}); scene.background = mx < .5 ? SKY_DAY : SKY_SUN; }
    const cheer = t < 2.6 ? 1 : t < 4.4 ? .5 : Math.abs(t - T_1CR) < 1 || (t > 16 && t < T_END) ? 1 : t >= T_LOOP ? .8 : .35;
    crowdAt(t, cheer);

    // ---------- characters
    // intro: they sprint into their lanes from the sides with a hop, and skid-land on the hit
    const lM = land(t - .55, {height: 1.4}), lA = land(t - 1.45, {height: 1.4});
    const runIn = (t0, x0, x1) => { const p = cl(t, t0, t0 + .35); return lerp(x0, x1, 1 - (1 - p) * (1 - p)); };
    const intro = t < 2.6;
    const mX = intro ? runIn(.55, -9, AX) : AX, aX = intro ? runIn(1.45, 9, RX) : RX;
    let mY = topM + FEET + (intro ? lM.y : 0), aY = topA + FEET + (intro ? lA.y : 0);
    // the loop: Meera jumps off the top, then both are gone until they drop in again at t = 0
    if (t > 22.0 && !loop) mY += Math.sin(cl(t, 22.0, 22.5) * Math.PI) * 2.2;
    meera.g.visible = arjun.g.visible = !loop;
    meera.g.position.set(mX, mY, 0); arjun.g.position.set(aX, aY, 0);
    shockM.at(t, .9, [AX, 0]); shockA.at(t, 1.8, [RX, 0]); shockGo.at(t, T_ARJ, [RX, 0], {size: 4});
    phone.visible = t < T_ARJ; aCoin.visible = t >= T_ARJ;

    let mm = 'happy', am = 'happy', ml = [0, 0], al = [0, 0], mp = {}, ap = {}, shades = 0;
    if (t < .9) { mm = 'grin'; am = 'smug'; }
    else if (t < 2.7) { mm = t < 1.9 ? 'grin' : 'happy'; am = 'smug'; ml = [1, 0]; al = [-1, 0]; ap = {wave: t > 2.0 ? 1 : 0}; }
    else if (t < 4.4) { mm = 'determined'; am = t < 3.5 ? 'smug' : 'wink'; ml = [0, 0]; al = [-1, 0]; mp = {lean: -.1}; ap = {hold: 1}; }
    else if (t < T0) { mm = 'determined'; am = 'bored'; al = [0, 1]; mp = {cheer: .4}; ap = {hold: 1}; }
    else if (t < T_ARJ) { mm = t < 6.6 ? 'determined' : 'happy'; ml = t < 6.6 ? [0, 0] : [0, -1];
      am = t < 6.0 ? 'bored' : t < 7.6 ? 'smug' : 'sleepy'; al = t < 6.0 ? [0, 1] : [-1, 0]; ap = {hold: 1, lean: t > 7.6 ? .25 : 0}; }
    else if (t < 11.2) { mm = t < 10 ? 'wink' : 'happy'; ml = [1, 0]; am = 'determined'; al = [0, 0]; ap = {cheer: t < T_ARJ + .6 ? .8 : 0}; mp = {wave: t < 10 ? 1 : 0}; }
    else if (t < 13.55) { mm = t > T_50L && t < T_50L + 1 ? 'grin' : 'happy'; am = 'grin'; ml = [0, -1]; al = [-1, -1]; mp = {cheer: t > T_50L && t < T_50L + .8 ? .7 : 0}; }
    else if (t < 16) { mm = t < 14.6 ? 'shocked' : 'grin'; am = t < 14.6 ? 'worried' : 'shocked'; ml = [0, -1]; al = [-1, -1]; mp = {cheer: t > 14.6 ? 1 : 0}; }
    else if (t < T_END) { mm = 'smug'; am = t < 17.3 ? 'shocked' : 'sad'; ml = [1, 1]; al = [-1, -1]; mp = {cheer: t < 17 ? 1 : 0, wave: t >= 17 ? 1 : 0}; shades = cl(t, 16.2, 16.7); }
    else { mm = t < 20.6 ? 'smug' : 'wink'; ml = t < 20.6 ? [0, 0] : [1, 0]; shades = 1; mp = {wave: t > 19.2 && t < 21.9 ? 1 : 0, cheer: t >= 21.9 ? 1 : 0}; }
    if (intro) { mp = {...mp, squash: lM.squash, walk: t < .9 ? 1 : 0}; ap = {...ap, squash: lA.squash, walk: t < 1.8 ? 1 : 0}; }
    meera.set(mm, t, {look: ml}).pose(t, {...mp, shades});
    arjun.set(am, t, {look: al}).pose(t, ap);
    pony.rotation.z = .6 + Math.sin(t * 7) * .15;

    // ---------- camera
    // hook / loop framing (the loop's last frames match t = 0)
    const hookCam = tt => { const p = ease(cl(tt, 0, T0)); return [[Math.sin(tt * .6) * .4, 3.9, 21 - p * 2], [0, 2.9, 0]]; };
    // race framing: Meera's head ~720 px down, Arjun's never under ~1150 px (captions live below)
    const raceCam = tt => {
      const hM = topM + FEET, hA = topA + FEET, span = Math.max(.01, hM - hA);
      const ppu = Math.min(960 / (21 * .3443), 400 / span), H = 960 / ppu, D = H / .3443, ly = hM - 140 / ppu;
      return [[Math.sin(tt * .5) * .8, ly + 1.2, D], [0, ly, 0]];
    };
    if (t < T0 || loop) {
      const [f, a] = hookCam(loop ? 0 : t);
      aim([whipX + f[0], f[1], f[2]], a);
    } else if (t < T_END) {
      let [f, a] = raceCam(t);
      if (t < T0 + .7) { const [f0, a0] = hookCam(T0), p = eio(cl(t, T0, T0 + .7)); f = f.map((v, i) => lerp(f0[i], v, p)); a = a.map((v, i) => lerp(a0[i], v, p)); }
      if (t >= 16) { const p = eio(cl(t, 16.2, T_END)); f = [f[0] - 3 * p, f[1], a[2] + (f[2] - a[2]) * (1 - .1 * p)]; a = [a[0], a[1] - .8 * p, a[2]]; }
      aim([whipX + f[0], f[1], f[2]], a);
    } else {
      const p = ease(cl(t, T_END, T_END + 1.5)), y = topM + FEET;
      aim([whipX + AX + lerp(1.8, .9, p), y + .9, lerp(17, 15, p) + Math.sin(t * .7) * .2], [AX + .2, y - .45, 0]);
      if (t > 22.0) { const j = cl(t, 22.0, T_LOOP); aim([whipX + AX + .9, y + .9 - j * 3, 15], [AX + .2, y - .45 - j * 5, 0]); }
    }
    if (t < 2.6) hype.at(t, {from: [0, 3, -10], raysAt: [0, 3.2, -9], raysUntil: 2.6});
    else if (loop) hype.rays.at(t * 3, .14 * cl(t, T_LOOP, T_LOOP + .3)), hype.rays.g.position.set(0, 3.2, -9), hype.rays.g.lookAt(cam.position);
    else hype.rays.at(0, 0);
    // hook coins: from down the track, passing the lens LOW (under the hook text)
    fly.at(t, -.25, {from: [0, .6, -12], to: {x: 0, y: cam.position.y - 4.6, z: cam.position.z}, spread: 2.2, dur: .85});

    // reveal juice
    confetti.at(t, t >= 16 && t < T_END + .6 ? 16 : 99, {center: [AX + .8, Math.max(0, topM - 3), 0], spread: 6, height: 12});
    pop.at(t, t >= T_1CR && t < T_1CR + 1.6 ? T_1CR : 99, {center: [AX, topM - 2, 0], spread: 3, height: 6});
    if (t >= 16 && t < 16.4) { flash(.3 * (1 - cl(t, 16, 16.15))); shake(.7 * (1 - cl(t, 16, 16.4))); }
    if (Math.abs(t - T_ARJ) < .25) shake(.35 * (1 - Math.abs(t - T_ARJ) / .25));
    if (Math.abs(t - T_1CR) < .25) shake(.3 * (1 - Math.abs(t - T_1CR) / .25));
    if (Math.abs(t - 4.4) < .2) shake(.3 * (1 - Math.abs(t - 4.4) / .2));

    // ---------- HUD
    hook.at(t < 4.4 ? t + .2 : -1, HOOK_HTML, {out: 4.6});
    go.at(t >= 4.4 && t < 5.15 ? t - 4.4 : -1, 'GO!', {out: .75});
    [[meera, 2.8], [arjun, 3.5]].forEach(([b, t0], i) => { const e = labs[i]; const on = t >= t0 && t < 4.4; e.style.display = on ? '' : 'none';
      if (on) { const v = b.top(1.75); pin(e, v.x, v.y, v.z); e.style.transform = `translate(-50%,-100%) scale(${spring(t - t0, {damping: 10, stiffness: 280})})`; e.style.opacity = Math.min(1, (4.4 - t) * 8); } });
    const showDuo = t >= T0 && t < 16;
    const ia = Math.min(END, Math.floor(age + 1e-6));
    panel.style.display = showDuo ? '' : 'none'; if (showDuo) panel.style.opacity = Math.min(1, (t - T0) * 6);
    duo.at(showDuo ? t - T0 : -1, [
      {name: 'Meera', value: L(vM), sub: `put in ${L(mIn(age))}`, pill: '₹3,000/mo', pillColor: '#1f9e63'},
      {name: 'Arjun', value: L(vA), sub: `put in ${L(aIn(age))}`, pill: t < T_ARJ ? 'NOT YET' : '₹9,000/mo', pillColor: t < T_ARJ ? '#8a94a6' : '#1f9e63', color: '#ffffff'},
    ], {label: `AGE ${ia}`});
    caps.at(t);
    bub.at(t >= 6.0 && t < 8.4 ? t - 6.0 : -1, 'Later, bro 😎', arjun.top(1.7));
    mile.at(t >= T_50L && t < 13.4 ? t - T_50L : t >= T_1CR && t < 16 ? t - T_1CR : -1, t >= T_1CR ? '₹1 CRORE' : '₹50 LAKH',
      new THREE.Vector3(AX, topM + FEET + 2.1, 0), {bg: '#1f9e63', color: '#fff', rot: -8, size: t >= T_1CR ? 56 : 46});
    reveal.at(t >= 16 && t < T_END ? t - 16 : -1, `${L(M_FINAL).replace(' Cr', '')} CRORE<small class="ol">Meera at 60 · put in ${L(mIn(END))}</small>`, {out: T_END - 16});
    aTag.at(t >= 16.5 && t < T_END ? t - 16.5 : -1, `Arjun: ${L(A_FINAL)} · put in ${L(aIn(END))}`, new THREE.Vector3(RX - 1.1, arjun.g.position.y + 2.5, 0), {bg: '#e9edf2', color: '#12355c', rot: 4, size: 36});
    endHead.at(t >= T_END + .1 && t < T_LOOP ? t - T_END - .1 : -1, 'Start small.<br><span style="color:#FFC83D">Start early.</span>', {out: T_LOOP - T_END - .1});
    const ctaOn = t >= 19.6 && t < T_LOOP; cta.style.display = ctaOn ? '' : 'none';
    if (ctaOn) cta.style.transform = `scale(${spring(t - 19.6, {damping: 9, stiffness: 300}) * (1 + Math.max(0, Math.sin((t - 19.6) * 5)) * .03)})`;
    const folOn = t >= 20.8 && t < T_LOOP; fol.style.display = folOn ? '' : 'none'; if (folOn) fol.style.opacity = Math.min(1, (t - 20.8) * 5);
    disc.at(t >= T0 && t < T_END);
  }
  return {duration, bpm: 120, music: {style: 'bounce'}, cover: 16.7, cuts, events, frame};
}
