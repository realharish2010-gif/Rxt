// "The Raise": a mini drama with a twist. Buddy gets a ₹10,000 monthly raise and a silver friend
// talks him into a nicer flat, a daily food app and a phone EMI. Month-end: ₹0 left. Rewind: what if
// ₹5,000 had gone to savings FIRST? Plain saving maths only (₹5,000 x 12 months), no returns.
export default async function (kit) {
  const {THREE, scene, cam, layer, headline, canvasTex, flash, shake, fmt, RoundedBoxGeometry, shadowed, ease, eio, el} = kit;
  const cl = (x, a = 0, b = 1) => Math.min(Math.max((x - a) / (b - a), 0), 1);
  const W = await import('/reel3d/world.js');
  kit.post({bloom: .15, threshold: .96});

  // ------------------------------------------------------------------ the maths (computed, never typed)
  const RAISE = 10000, COIN = 1000, MONTHS = 12;
  const ITEMS = [{cost: 4000, t: 4.8}, {cost: 3000, t: 7.0}, {cost: 3000, t: 9.2}];
  const LEFT = RAISE - ITEMS.reduce((a, i) => a + i.cost, 0);          // 0
  const SAVE_FIRST = RAISE / 2, YEAR = SAVE_FIRST * MONTHS;           // 5,000 and 60,000
  const PER_DAY = ITEMS[1].cost / 30;                                  // 100
  const RC = RAISE / COIN, SC = SAVE_FIRST / COIN;                     // 10 coins, 5 coins
  const TH = .28, TH2 = .075, SAVE_MAX = YEAR / SAVE_FIRST * SC; // savings tower: 60 thin coins (5 per month x 12)
  const T_G = 13.4, T_REW = 15.8, T_REV = 18.6, T_END = 20.6, DUR = 23.8;

  // ------------------------------------------------------------------ world
  const gems = new W.Gems({n: 28}); scene.add(gems.g);
  const fx = new W.HookFX({hits: [0, .9, 1.8], burst: false, punch: 3, rays: false});
  const rays2 = new W.Rays({color: '#fff2b8'}); scene.add(rays2.g);
  const conf = new W.Confetti({n: 90}); scene.add(conf.g);
  const shock = [0, 1, 2, 3, 4, 5].map(() => { const s = new W.Shock(); scene.add(s.g); return s; });
  const std = (c, o = {}) => new THREE.MeshStandardMaterial({color: c, roughness: .55, metalness: .05, flatShading: true, ...o});

  // heroes
  const hero = new W.Buddy({hat: 'beanie', coin: true, shades: true, scale: 1, seed: 2});
  hero.hat.children[0].material = std(0x1fa7a0); hero.hat.children[1].material = std(0x1fa7a0);
  scene.add(hero.g);
  const sil = new W.Buddy({metal: 'silver', shades: true, scale: .8, seed: 5}); scene.add(sil.g);

  // coin towers: the raise (10 coins of ₹1,000) and the savings tower (thin coins)
  const tower = new W.Tower({max: RC, r: .5, h: TH}); tower.g.position.set(.75, 0, 0); scene.add(tower.g);
  const ped = new THREE.Group(); ped.position.set(1.9, 0, 0); scene.add(ped);
  { const b = new THREE.Mesh(new THREE.CylinderGeometry(.85, .85, .7, 24), std(0x10a56b)); b.position.y = .35; ped.add(b);
    const r = new THREE.Mesh(new THREE.TorusGeometry(.86, .07, 6, 24), W.T.gold); r.rotation.x = Math.PI / 2; r.position.y = .7; ped.add(r);
    const tx = canvasTex(256, 128, (g, w, h) => { g.fillStyle = '#10a56b'; g.fillRect(0, 0, w, h); g.fillStyle = '#fff'; g.font = '400 72px "Archivo Black"';
      g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillText('SAVE', 128, 68); });
    const lab = new THREE.Mesh(new THREE.PlaneGeometry(1, .5), new THREE.MeshBasicMaterial({map: tx})); lab.position.set(0, .35, .87); ped.add(lab);
    shadowed(ped); }
  const stower = new W.Tower({max: 60, r: .55, h: TH2, seed: 8}); stower.g.position.set(1.9, .7, 0); scene.add(stower.g);

  // temptation props (one at a time, on the right, behind the silver friend)
  const PX = .9, PZ = -2.4, FLOATY = 3.5;   // props hover above the characters so nothing hides them
  function mkHouse() {
    const g = new THREE.Group(), box = (w, h, d, m, x, y, z) => { const b = new THREE.Mesh(new THREE.BoxGeometry(w, h, d), m); b.position.set(x, y, z); g.add(b); return b; };
    box(2.4, 1.8, 1.8, std(0xf4e3c1), 0, .9, 0);
    const roof = new THREE.Mesh(new THREE.ConeGeometry(1.95, 1.1, 4), std(0xd9553b)); roof.rotation.y = Math.PI / 4; roof.position.y = 2.35; roof.scale.z = .8; g.add(roof);
    box(.55, 1, .1, std(0x7a4a2b), -.55, .5, .91); box(.6, .6, .1, std(0x7fc8ff, {emissive: 0x2a6fa8, emissiveIntensity: .5}), .6, .55, .91);
    box(1, .1, .7, std(0xcfc2a2), .5, 1.3, 1.1); box(1, .38, .05, std(0xF2B532), .5, 1.54, 1.42);
    box(.6, .6, .06, std(0x7fc8ff, {emissive: 0x2a6fa8, emissiveIntensity: .5}), .5, 1.35, .92);
    return shadowed(g);
  }
  function mkBag() {
    const g = new THREE.Group(), red = std(0xE5463E);
    const tx = canvasTex(256, 256, (c, w, h) => { c.fillStyle = '#E5463E'; c.fillRect(0, 0, w, h); c.fillStyle = '#fff'; c.beginPath(); c.arc(128, 108, 66, 0, 7); c.fill();
      c.fillStyle = '#E5463E'; c.font = '400 40px "Archivo Black"'; c.textAlign = 'center'; c.textBaseline = 'middle'; c.fillText('FOOD', 128, 112);
      c.fillStyle = '#fff'; c.font = '400 34px "Archivo Black"'; c.fillText('APP', 128, 210); });
    const b = new THREE.Mesh(new THREE.BoxGeometry(1.8, 1.9, 1.2), [red, red, red, red, new THREE.MeshStandardMaterial({map: tx, roughness: .6}), red]); b.position.y = .95; g.add(b);
    for (const x of [-.45, .45]) { const h = new THREE.Mesh(new THREE.TorusGeometry(.32, .06, 6, 14, Math.PI), std(0xffffff)); h.position.set(x, 1.9, 0); g.add(h); }
    return shadowed(g);
  }
  function mkPhone() {
    const g = new THREE.Group();
    const b = new THREE.Mesh(new RoundedBoxGeometry(1.3, 2.4, .22, 3, .12), std(0x15181a, {flatShading: false, metalness: .5, roughness: .3})); b.position.y = 1.3; g.add(b);
    const tx = canvasTex(256, 480, (c, w, h) => { const gr = c.createLinearGradient(0, 0, 0, h); gr.addColorStop(0, '#0e8052'); gr.addColorStop(1, '#06512f'); c.fillStyle = gr; c.fillRect(0, 0, w, h);
      c.fillStyle = '#F2C94C'; c.font = '400 92px "Archivo Black"'; c.textAlign = 'center'; c.textBaseline = 'middle'; c.fillText('EMI', 128, 230);
      c.fillStyle = 'rgba(255,255,255,.25)'; for (let i = 0; i < 3; i++) c.fillRect(40, 320 + i * 40, 176, 18); });
    const sc = new THREE.Mesh(new THREE.PlaneGeometry(1.14, 2.2), new THREE.MeshBasicMaterial({map: tx})); sc.position.set(0, 1.3, .12); g.add(sc);
    return shadowed(g);
  }
  const props = [mkHouse(), mkBag(), mkPhone()].map((g, i) => { const p = new THREE.Group(); p.add(g); p.scale.setScalar([1.15, 1.2, 1.15][i]); scene.add(p); return p; });

  // flying coins (raise tower -> prop, raise tower -> savings)
  const F1 = []; ITEMS.forEach((it, i) => { for (let k = 0; k < it.cost / COIN; k++) F1.push({item: i, t0: it.t + 1.0 + k * .2, dur: .5}); });
  const F2 = Array.from({length: SC}, (_, k) => ({t0: T_REW + .75 + k * .13, dur: .45}));
  F1.forEach((f, j) => { f.from = [.75, TH * (RC - j - .5), 0]; f.to = [PX, FLOATY + 1.2, PZ]; });
  F2.forEach((f, j) => { f.from = [.75, TH * (RC - j - .5), 0]; f.to = [1.9, .85 + j * TH2, 0]; });
  const flyCoins = [...F1, ...F2].map(f => { const m = W.tcoin(.5); m.visible = false; scene.add(m); f.m = m; return f; });
  const arrive1 = ITEMS.map((it, i) => Math.max(...F1.filter(f => f.item === i).map(f => f.t0 + f.dur)));

  // ------------------------------------------------------------------ HTML overlays
  const hook = layer('dark');
  const hookBox = headline(hook, 'He got a ₹10,000 raise.', '₹10,000 raise.', null, 215, 380); hook.fit();
  const h = W.hud();
  const capMain = h.captions([
    [2.6, 4.8, 'Plan: save it ALL.', {hl: ['ALL']}],
    [4.8, 7.0, 'Month 1: nicer flat.', {hl: ['flat']}],
    [7.0, 9.2, 'Month 2: food app.', {hl: ['food']}],
    [9.2, 11.4, 'Month 3: phone EMI.', {hl: ['EMI']}],
    [11.4, 13.4, "Surely something's left?", {hl: ['left']}],
    [16.0, 18.5, `Day 1: ${fmt(SAVE_FIRST, '₹')} saved first.`, {green: ['saved']}],
  ], {top: 1300});
  const capEnd = h.captions([[T_END, DUR, 'SAVE first or SPEND?', {green: ['SAVE'], red: ['SPEND']}]], {top: 1290});
  const slam0 = h.slam({top: 330, size: 210, color: '#FF5A5A'});
  const slamY = h.slam({top: 330, size: 170, color: '#FFC83D'});
  const rew = h.rewind('◀◀ WHAT IF…');
  const tagT = h.tag(), tagP = h.tag();
  const disc = el('div', 'disc', h.root, `Plain saving: ${fmt(SAVE_FIRST, '₹')} × ${MONTHS} months. No returns added.`);
  disc.style.top = '1470px'; disc.style.fontSize = '30px'; disc.style.opacity = .9;
  const pill = (txt, bg, col) => { const p = el('div', 'pill', h.root, txt); p.style.top = '1430px'; p.style.background = bg; p.style.color = col; p.style.display = 'none'; return p; };
  const pillC = pill('Comment SAVE or SPEND', '#FFC83D', '#1b1406');
  const pillF = pill('Follow RXT for better financial health', '#ffffff', '#08311f'); pillF.style.fontSize = '36px';
  const showPill = (p, lt) => { p.style.display = lt < 0 ? 'none' : ''; if (lt < 0) return; const k = W.spring(lt, {damping: 9, stiffness: 300});
    p.style.transform = `translateX(-50%) scale(${k})`; };
  // custom speech bubble that stays inside the safe zone
  const bubEl = el('div', 'bub', h.root); bubEl.style.fontSize = '48px';
  const pinXY = v => { const p = v.clone().project(cam); return [(p.x + 1) / 2 * 1080, (1 - p.y) / 2 * 1920]; };
  function bubble(lt, text, v) {
    bubEl.style.display = lt < 0 ? 'none' : ''; if (lt < 0) return;
    bubEl.textContent = text; const w = bubEl.offsetWidth; let [x, y] = pinXY(v);
    const nx = Math.min(1010 - w / 2, Math.max(70 + w / 2, x)); const k = W.spring(lt, {damping: 10, stiffness: 260});
    bubEl.style.left = nx + 'px'; bubEl.style.top = y + 'px'; bubEl.style.transform = `translate(-50%,-100%) scale(${k})`; bubEl.style.transformOrigin = `${50 + (x - nx) / w * 100}% 100%`;
  }
  const BUB = [[5.5, `It has a BALCONY, bro!`], [7.7, `Just ₹${PER_DAY} a day, bro.`], [9.9, `It's only ${fmt(ITEMS[2].cost, '₹')} a month.`]];

  // ------------------------------------------------------------------ helpers
  const KF = [ // t, distance, lookX, lookY, camY
    [0, 13, -.5, 2.4, 2.0], [2.5, 13.2, -.4, 2.4, 2.0], [3.2, 16, .1, 1.8, 2.4], [11.4, 16, .1, 1.8, 2.4], [13.4, 11.8, -.9, 2.0, 2.0],
    [T_REW, 11.8, -.9, 2.0, 2.0], [16.2, 16, .4, 1.4, 2.4], [17.2, 16, .5, 1.4, 2.6], [T_REV, 19, .5, 3.4, 3.0], [T_END, 19, .5, 3.4, 3.0], [21.5, 16, .2, 1.2, 2.4], [22.6, 16, .2, 1.2, 2.4], [DUR, 13, -.5, 2.4, 2.0],
  ];
  function camState(t) {
    let i = KF.findIndex(k => k[0] > t); if (i < 0) return KF[KF.length - 1].slice(1); if (i === 0) return KF[0].slice(1);
    const a = KF[i - 1], b = KF[i], p = eio(cl((t - a[0]) / (b[0] - a[0]), 0, 1));
    return [1, 2, 3, 4].map(n => a[n] + (b[n] - a[n]) * p);
  }
  const lerp = (a, b, p) => a + (b - a) * p;
  const track = (list, t) => { let v = list[0][1]; for (const [a, x] of list) if (t >= a) v = x; return v; };
  const MOOD = [[0, 'grin'], [2.6, 'determined'], [4.8, 'happy'], [6.3, 'worried'], [8.2, 'worried'], [9.2, 'worried'], [10.3, 'shocked'], [11.4, 'worried'], [12.7, 'shocked'],
    [T_G, 'sad'], [14.6, 'bored'], [16.0, 'determined'], [17.1, 'wink'], [T_REV, 'smug'], [T_END, 'grin'], [22.2, 'smug']];
  const SMOOD = [[0, 'smug'], [4.8, 'grin'], [6.4, 'wink'], [7.7, 'grin'], [9.0, 'smug'], [9.9, 'grin'], [11.4, 'wink']];
  const LOOK = [[0, [0, 0]], [2.6, [1, 0]], [4.8, [1, 0]], [11.4, [1, -1]], [T_G, [0, -1]], [16.0, [1, 0]], [T_REV, [0, 0]]];
  const skyStages = [[0, 'studio'], [T_G, 'night'], [T_REW, 'studio'], [T_REV, 'sunset'], [22.9, 'studio']];

  const events = [
    ...fx.events(), {t: 0, kind: 'boing', gain: .6},
    ...Array.from({length: 5}, (_, i) => ({t: 1.9 + i * .14, kind: 'clink', gain: .4})), {t: 2.55, kind: 'pop', gain: .6},
    {t: 3.65, kind: 'boing', gain: .6}, {t: 4.5, kind: 'whoosh', gain: .5},
    ...ITEMS.flatMap((it, i) => [{t: it.t + .42, kind: 'thunk'}, {t: it.t + .7, kind: 'pop', gain: .6}, {t: it.t + 1.0, kind: 'pop', gain: .7}]),
    ...F1.map(f => ({t: f.t0 + f.dur, kind: 'clink', gain: .45})),
    {t: 11.6, kind: 'riser', len: 1.7}, {t: T_G - .02, kind: 'thunk'}, {t: T_G, kind: 'boom'}, {t: T_G + .25, kind: 'sad'},
    {t: T_REW - .1, kind: 'scratch'}, {t: T_REW, kind: 'whoosh'}, {t: 16.55, kind: 'thunk', gain: .7},
    ...F2.map(f => ({t: f.t0 + f.dur, kind: 'clink', gain: .5})),
    ...Array.from({length: 8}, (_, i) => ({t: 17.25 + i * .17, kind: 'clink', gain: .35})),
    {t: 17.6, kind: 'riser', len: 1.0}, {t: T_REV, kind: 'reveal'}, {t: T_REV + .2, kind: 'cash'}, {t: T_REV + .6, kind: 'ding', gain: .7},
    {t: T_END, kind: 'pop'}, {t: 22.2, kind: 'pop'},
  ];

  return {
    duration: DUR, bpm: 120, music: {style: 'bounce'}, cover: 19.2, events,
    frame(t) {
      // ---- sky
      let si = 0; skyStages.forEach(([a], i) => { if (t >= a) si = i; });
      const [sa, sn] = skyStages[si], mixP = si ? cl((t - sa) / .3, 0, 1) : 1;
      W.sky(sn, si && mixP < 1 ? {from: skyStages[si - 1][1], mix: mixP} : {});
      gems.at(t);

      // ---- camera
      const [d, lx, ly, cy] = camState(t); const off = W.whipCuts(t, [T_G], {dur: .1, dist: 1.2});
      cam.position.set(lx + Math.sin(t * .5) * .35 + off, cy + Math.sin(t * .7) * .12, d); cam.lookAt(lx, ly, 0); cam.fov = 38;
      fx.at(t);

      // ---- hero
      const loopOut = cl((t - 23.15) / .5, 0, 1);
      const inHook = 1 - ease(cl((t - 2.4) / .6)), toEnd = ease(cl((t - 22.9) / .6));
      const hx = lerp(-1.0, -1.25, 1 - inHook), hs = lerp(1.1, 1.2, inHook);
      const jp = cl((t - .4) / .5), jp2 = cl((t - 3.6) / .5);
      const jump = (t < .9 ? .8 * 4 * jp * (1 - jp) : 0) + (t > 3.6 && t < 4.1 ? .55 * 4 * jp2 * (1 - jp2) : 0);
      const la = Math.max(0, t - .9), sq = t >= .9 ? .14 * Math.exp(-la * 9) * Math.cos(la * 22) : 0;
      const popS = .85 + .15 * W.spring(t, {damping: 12, stiffness: 300});
      const sc = lerp(hs, 1.2, toEnd) * (t < .6 ? popS : 1);
      const xPos = lerp(hx, -1.0, toEnd);
      const rv = W.land(t - T_REV, {height: 0, fall: .01}), revSq = t >= T_REV ? .25 * Math.exp(-(t - T_REV) * 8) * Math.cos((t - T_REV) * 20) : 0;
      hero.g.scale.setScalar(sc); hero.g.position.set(xPos, 1.5 * sc + jump, 0);
      const sad = t >= T_G && t < T_REW ? 1 : 0;
      hero.set(track(MOOD, t), t, {look: track(LOOK, t)});
      hero.pose(t, {bob: sad ? .25 : 1, cheer: t < 2.5 ? 1 : (t >= T_REV + .1 && t < T_REV + 1.2 ? .7 : 0), point: t >= 2.7 && t < 4.7 ? 1 : 0, hold: t < 2.5 ? 0 : 0,
        lean: sad ? -.5 : (t >= 11.4 && t < T_G ? .4 : 0), squash: sq + revSq,
        shades: ease(cl((t - (T_REV + .2)) / .4)) * (1 - ease(cl((t - 23.15) / .35)))});

      // ---- silver friend
      const sIn = ease(cl((t - 4.3) / .5)), sOut = ease(cl((t - T_REW) / .5));
      const sx = lerp(5, 2.0, sIn) + sOut * 4;
      sil.g.visible = t >= 4.3 && t < T_REW + .5; sil.g.position.set(sx, 1.2, 0.2);
      sil.set(track(SMOOD, t), t, {look: [-1, 0]});
      sil.pose(t, {bob: 1, walk: sIn > 0 && sIn < 1 || sOut > 0 ? .8 : 0, shades: 1});

      // ---- coin towers + flights
      const grow = t < T_REW ? RC * cl((t - 1.8) / .75) : RC * ease(cl((t - T_REW) / .6));
      let level = grow;
      if (t >= T_G && t < T_REW) level = 0;
      const gone = (t < T_REW ? F1 : F2).filter(f => t >= f.t0).length;
      if (!(t >= T_G && t < T_REW)) level = Math.max(0, level - gone);
      const keepScale = 1 - ease(cl((t - 23.15) / .5));
      tower.g.scale.setScalar(Math.max(.001, keepScale)); tower.at(level);
      const arr = F2.filter(f => t >= f.t0 + f.dur).length;
      const sLevel = t < 17.2 ? arr : SC + (SAVE_MAX - SC) * eio(cl((t - 17.2) / 1.3));
      const pl = W.land(t - 16.3, {height: 6, fall: .3});
      ped.visible = t >= 16.3 && keepScale > 0; ped.position.y = pl.y; ped.scale.setScalar(Math.max(.001, keepScale)); ped.scale.y *= 1 - pl.squash * .5;
      stower.g.visible = ped.visible; stower.g.position.y = .7 + pl.y; stower.g.scale.setScalar(Math.max(.001, keepScale));
      stower.at(t >= 16.3 ? sLevel : 0);
      flyCoins.forEach(f => {
        const p = (t - f.t0) / f.dur; f.m.visible = p >= 0 && p < 1 && !(f.item === undefined && t < T_REW); if (!f.m.visible) return;
        const e = ease(p); f.m.position.set(lerp(f.from[0], f.to[0], e), lerp(f.from[1], f.to[1], e) + 2.2 * Math.sin(Math.PI * p), lerp(f.from[2], f.to[2], e));
        f.m.rotation.set(p * 9, 0, p * 6); f.m.scale.setScalar(.5);
      });

      // ---- props
      props.forEach((p, i) => {
        const start = ITEMS[i].t + .1, next = i < 2 ? ITEMS[i + 1].t - .15 : T_G - .1;
        const lt = t - start, L = W.land(lt, {height: 7, fall: .3});
        p.visible = t >= start && t < next + .5;
        const pulse = F1.filter(f => f.item === i).reduce((a, f) => a + (t >= f.t0 + f.dur ? .07 * Math.exp(-(t - f.t0 - f.dur) * 14) : 0), 0);
        const out = eio(cl((t - next) / .35)), sy = 1 - L.squash * .6 + pulse, sxz = 1 + L.squash * .4 + pulse * .5;
        const base = [1.15, 1.2, 1.15][i];
        p.position.set(PX + out * 8, FLOATY + L.y + Math.sin(t * 2.2 + i) * .12, PZ); p.rotation.y = -.3 + Math.sin(t * 1.5 + i) * .05;
        p.scale.set(base * sxz, base * sy, base * sxz);
      });
      const landT = ITEMS.map(it => it.t + .1 + .3);
      const shT = [.9, -9, -9, -9, 16.6, T_REV], shP = [[hx, 0], [0, 0], [0, 0], [0, 0], [1.9, 0], [.5, 0]];
      shock.forEach((s, i) => s.at(t, shT[i], shP[i], {size: i === 5 ? 5 : (i === 4 ? 1.6 : 2.4)}));

      // ---- reveal fx
      rays2.g.position.set(.6, 3, -8); rays2.g.lookAt(cam.position);
      rays2.at(t * 2, t >= T_REV && t < T_END + .6 ? .2 * (1 - cl((t - T_END) / .6)) : (t < 2.6 ? .06 * (1 - cl((t - 2.0) / .6)) : 0));
      conf.at(t, T_REV, {center: [.5, 0, -2.5], spread: 4.8, height: 10, depth: 2});
      conf.g.visible = t >= T_REV && t < T_END + 1.2;
      if (t >= T_REV && t < T_REV + .3) { flash(.35 * (1 - (t - T_REV) / .3)); shake(.5 * (1 - (t - T_REV) / .3)); }
      if (t >= T_G && t < T_G + .3) shake(.6 * (1 - (t - T_G) / .3));
      kit.post.bloom(t >= T_REV && t < T_END ? .3 : .15);

      // ---- overlays
      hook.show(t < 2.9);
      const pulseH = [0, .9, 1.8].reduce((a, ht) => a + (t >= ht ? .035 * Math.exp(-(t - ht) * 10) : 0), 0);
      hookBox.style.opacity = 1 - cl((t - 2.45) / .3); hookBox.style.transform = `scale(${1 + pulseH})`;
      capMain.at(t); capEnd.at(t);
      const v3 = (x, y, z) => new THREE.Vector3(x, y, z);
      tagT.at(t - 2.0, fmt(RAISE, '₹'), v3(.75, 3.55, 0), {bg: '#FFC83D', color: '#1b1406', rot: -6, size: 46});
      if (t >= 4.8) tagT.at(-1, '', v3(0, 0, 0));
      let ai = -1; ITEMS.forEach((it, i) => { if (t >= it.t + 1.0) ai = i; });
      tagP.at(ai >= 0 && t < (ai < 2 ? ITEMS[ai + 1].t - .15 : T_G - .1) ? t - ITEMS[ai].t - 1.0 : -1, `-${fmt(ITEMS[Math.max(ai, 0)].cost, '₹')}`, v3(.5, 3.35, 0), {bg: '#FF4D4D', rot: -6, size: 48});
      let bi = -1; BUB.forEach(([a], i) => { if (t >= a) bi = i; });
      const sv = sil.g.localToWorld(new THREE.Vector3(0, 1.5, 0));
      if (bi >= 0 && t < BUB[bi][0] + 1.5 + (bi === 2 ? .4 : 0)) bubble(t - BUB[bi][0], BUB[bi][1], sv); else bubble(-1, '', sv);
      slam0.at(t - T_G, `${fmt(LEFT, '₹')}<small>left from the raise</small>`, {out: T_REW - T_G - .2});
      rew.at(t >= T_REW - .05 && t < T_REW + .7 ? 1 - cl((t - T_REW - .35) / .35, 0, 1) : 0, t);
      slamY.at(t - T_REV, `${fmt(YEAR, '₹')}<small>saved in one year</small>`, {out: T_END - T_REV - .05});
      disc.style.display = t >= 17.0 && t < T_END ? '' : 'none';
      showPill(pillC, t - (T_END + .25)); showPill(pillF, t - 22.2);
      if (t >= 22.2) pillC.style.display = 'none';
      pillF.style.display = t >= 22.2 ? '' : 'none';
    },
  };
}
