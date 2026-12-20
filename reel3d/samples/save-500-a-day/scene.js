// "What if I saved ₹500 every day?" A coin pile grows from day 1 to 10 years while a flip
// calendar counts the days and Coinu reacts. Plain saving maths, no returns.
export default async function (kit) {
  const {THREE, scene, cam, setTheme, coin, Mascot, layer, headline, caption, el, esc, popWords, fade,
         cl, ease, eio, back, rnd, fmt, canvasTex, crownMesh, text3d, M, flash, shake, RoundedBoxGeometry, shadowed} = kit;
  const DAILY = 500;
  const bpm = 120, beat = 60 / bpm;
  // shots: [name, start, end]
  const S = {hook: [0, 2], day: [2, 4], month: [4, 6.5], year: [6.5, 9.5], ten: [9.5, 13.5], cta: [13.5, 16.5]};
  const duration = 16.5;

  // ---------- the pile: coins on cone shells, so every prefix of the list is a smaller heap
  const pos = [];
  for (let s = 1; s <= 9; s++) {
    const n = Math.round(4 * Math.pow(s, 1.5)), R = s * .42, Hh = s * .34;
    for (let k = 0; k < n; k++) {
      const a = rnd() * Math.PI * 2, u = Math.sqrt(rnd());
      pos.push({x: Math.cos(a) * R * (1 - u), z: Math.sin(a) * R * (1 - u) * .9, y: .08 + Hh * u, rx: (rnd() - .5) * .7, rz: (rnd() - .5) * .7, ry: rnd() * 6});
    }
  }
  const N = pos.length;
  // which coins arrive in which shot (cumulative): day 1 = 1 coin, month ~ 2 shells, year ~ 5, ten = all
  const stages = [[S.day, 1], [S.month, 40], [S.year, 170], [S.ten, N]];
  let prev = 0;
  for (const [[a, b], upTo] of stages) {
    for (let i = prev; i < upTo; i++) pos[i].drop = a + .35 + (i - prev) / Math.max(1, upTo - prev) * (b - a - 1.1) + rnd() * .1;
    prev = upTo;
  }
  const face = new THREE.MeshStandardMaterial({map: M.face.map, metalness: 1, roughness: .3});
  const pile = new THREE.InstancedMesh(new THREE.CylinderGeometry(1, 1, .16, 40), [M.goldDark, face, face], N);
  pile.castShadow = pile.receiveShadow = true; scene.add(pile);
  const mtx = new THREE.Matrix4(), q = new THREE.Quaternion(), e3 = new THREE.Euler(), v3 = new THREE.Vector3(), sc = new THREE.Vector3();
  function pileFrame(t) {
    for (let i = 0; i < N; i++) {
      const p = pos[i], f = cl(t, p.drop, p.drop + .35), on = t >= p.drop;
      e3.set(p.rx + (1 - f) * 5, p.ry, p.rz + (1 - f) * 3); q.setFromEuler(e3);
      v3.set(p.x, p.y + (1 - ease(f)) * 4.5, p.z); sc.setScalar(on ? .42 : 0);
      mtx.compose(v3, q, sc); pile.setMatrixAt(i, mtx);
    }
    pile.instanceMatrix.needsUpdate = true;
  }

  // ---------- the hero ₹500 coin for the hook
  const t500 = canvasTex(512, 512, g => {
    const gr = g.createRadialGradient(200, 180, 20, 256, 256, 300); gr.addColorStop(0, '#FFF1A6'); gr.addColorStop(1, '#D9A21F');
    g.fillStyle = gr; g.fillRect(0, 0, 512, 512);
    g.strokeStyle = '#B8861A'; g.lineWidth = 20; g.beginPath(); g.arc(256, 256, 226, 0, 7); g.stroke();
    g.fillStyle = '#8a5f0c'; g.textAlign = 'center'; g.textBaseline = 'middle'; g.font = '400 150px "Archivo Black"'; g.fillText('₹500', 256, 268);
  });
  t500.center.set(.5, .5); t500.rotation = Math.PI / 2;
  const heroMat = new THREE.MeshStandardMaterial({map: t500, metalness: .9, roughness: .3});
  const hero = new THREE.Mesh(new THREE.CylinderGeometry(1, 1, .2, 72), [M.goldDark, heroMat, heroMat]);
  hero.castShadow = true; hero.rotation.x = Math.PI / 2; const heroG = new THREE.Group(); heroG.add(hero); scene.add(heroG);

  // ---------- flip calendar: shows the day count
  const calCache = {};
  const calTex = d => calCache[d] || (calCache[d] = canvasTex(512, 600, g => {
    g.fillStyle = '#fff'; g.fillRect(0, 0, 512, 600);
    g.fillStyle = '#087A50'; g.fillRect(0, 0, 512, 150);
    g.fillStyle = '#fff'; g.font = '800 70px Inter'; g.textAlign = 'center'; g.fillText('DAY', 256, 100);
    g.fillStyle = '#0b2a1c'; const s = String(d); g.font = `400 ${s.length > 3 ? 170 : 240}px "Archivo Black"`; g.fillText(s, 256, s.length > 3 ? 420 : 450);
  }));
  const calFront = new THREE.MeshStandardMaterial({map: calTex(1), roughness: .6});
  const cal = new THREE.Mesh(new RoundedBoxGeometry(2.2, 2.6, .3, 4, .1), [M.white, M.white, M.white, M.white, calFront, M.white]);
  shadowed(cal); scene.add(cal);
  const flip = new THREE.Mesh(new THREE.PlaneGeometry(2.1, 2.45), new THREE.MeshStandardMaterial({color: 0xffffff, side: THREE.DoubleSide, roughness: .7}));
  flip.geometry.translate(0, -1.22, 0); scene.add(flip);

  // ---------- Coinu
  const coinu = new Mascot(1); scene.add(coinu.g);
  const crown = crownMesh(); crown.scale.setScalar(1.1); scene.add(crown);

  // ---------- end card
  const logo = text3d('RXT', 1.3, .5); scene.add(logo);

  // ---------- overlays per shot
  const L = {};
  const mk = (k, theme) => (L[k] = layer(theme));
  mk('hook', 'dark'); const hookH = headline(L.hook, 'What if I saved ₹500 every day?', '₹500', 'Wait for it', 200, 470);
  mk('day', 'light'); const dayH = headline(L.day, 'Day 1', '1', null, 220, 200);
  const dayN = el('div', 'num', L.day.dom, ''); dayN.style.top = '1270px';
  const dayC = caption(L.day, 'Skip one food order. Done.', 'Done.', 1520);
  mk('month', 'light'); const moH = headline(L.month, '1 month later', 'month', null, 220, 200);
  const moN = el('div', 'num', L.month.dom, ''); moN.style.top = '1270px';
  const moC = caption(L.month, 'A weekend trip, sorted', 'sorted', 1520);
  mk('year', 'dark'); const yrH = headline(L.year, '1 year later', 'year', null, 220, 200);
  const yrN = el('div', 'num', L.year.dom, ''); yrN.style.top = '1270px'; yrN.style.fontSize = '175px';
  const yrC = caption(L.year, 'No raise. No side hustle.', 'No', 1520);
  mk('ten', 'dark'); const tenH = headline(L.ten, '10 years later…', '10 years', null, 220, 200);
  const tenN = el('div', 'num', L.ten.dom, ''); tenN.style.top = '1250px'; tenN.style.fontSize = '150px';
  const tenS = el('div', 'sub', L.ten.dom, 'Plain saving. Zero returns added.'); tenS.style.top = '1450px';
  mk('cta', 'dark'); const ctaH = headline(L.cta, 'Just ₹500 a day.', '₹500', null, 200, 250);
  const bub = el('div', 'bubble', L.cta.dom, '<div class="av"></div><div class="tx"><b>Comment below</b>Comment 500 if you’re starting today</div>');
  bub.style.top = '1180px';
  const pill = el('div', 'pill', L.cta.dom, 'Follow @rxt_a_financial_health_clinic for more'); pill.style.top = '1420px';
  pill.style.background = '#F2C94C'; pill.style.color = '#08311f'; pill.dataset.base = 'translateX(-50%)';
  const foot = el('div', 'foot', L.cta.dom, 'Educational content only. Not personalised financial advice.'); foot.style.top = '1520px';
  Object.values(L).forEach(l => l.fit());

  const counter = (elm, lt, from, to, a = .1, b = .7) => { elm.textContent = fmt(from + (to - from) * eio(cl(lt, a, b)), '₹'); };
  const shotAt = t => Object.keys(S).find(k => t >= S[k][0] && t < S[k][1]) || 'cta';
  const camTo = (d, h, ty, swing, lt) => { cam.position.set(Math.sin(lt * .35 + swing) * d * .25, h, d); cam.lookAt(0, ty, 0); };

  const events = [
    {t: 0, kind: 'impact'}, {t: .35, kind: 'boing'},
    {t: S.day[0] - .1, kind: 'whoosh'}, {t: S.day[0] + .35, kind: 'cash'}, {t: S.day[0] + .2, kind: 'pop'},
    {t: S.month[0] - .1, kind: 'whoosh'}, ...Array.from({length: 6}, (_, i) => ({t: S.month[0] + .4 + i * .22, kind: 'clink', gain: .5})), {t: S.month[0] + 1.3, kind: 'ding'},
    {t: S.year[0] - .1, kind: 'whoosh'}, ...Array.from({length: 8}, (_, i) => ({t: S.year[0] + .4 + i * .22, kind: 'clink', gain: .45})), {t: S.year[0] + 1.4, kind: 'cash'},
    {t: S.ten[0] - .1, kind: 'whoosh'}, {t: S.ten[0] + .1, kind: 'riser', len: 1.3}, {t: S.ten[0] + 1.4, kind: 'reveal'}, {t: S.ten[0] + 2.1, kind: 'boing'},
    {t: S.cta[0] - .1, kind: 'whoosh'}, {t: S.cta[0] + .6, kind: 'pop'}, {t: S.cta[0] + 1, kind: 'pop'},
  ];

  return {
    duration, bpm, music: {style: 'bounce'}, cover: 1.0, events,
    frame(t) {
      const k = shotAt(t), [a, b] = S[k], lt = t - a;
      Object.entries(L).forEach(([n, l]) => l.show(n === k));
      setTheme({hook: 'green', day: 'cream', month: 'mint', year: 'night', ten: 'green', cta: 'night'}[k]);
      pileFrame(t);
      pile.visible = k !== 'hook' && k !== 'cta';
      heroG.visible = k === 'hook';
      cal.visible = flip.visible = ['day', 'month', 'year'].includes(k);
      crown.visible = k === 'ten' && lt > 1.4;
      logo.visible = k === 'cta';
      // cut punch + flash on every cut
      if (k !== 'hook') { cam.fov = 38 * (1 - (1 - ease(cl(lt, 0, .3))) * .14); flash(Math.max(0, 1 - lt / .12)); }
      if (k === 'hook') {
        camTo(11, 2.6, 2.4, 0, lt);
        const d = back(cl(lt, -.05, .35));
        heroG.position.set(.15, 2.5 + (1 - d) * 6, 0); heroG.scale.setScalar(1.55); hero.rotation.z = 0; heroG.rotation.y = Math.sin(lt * 2.2) * .5 + (1 - ease(cl(lt, 0, .6))) * 6;
        coinu.g.position.set(-.9, .55, 3.2); coinu.g.scale.setScalar(.5); coinu.g.rotation.y = .5;
        coinu.set(lt < 1 ? 'thinking' : 'excited', t); coinu.pose(t, {up: lt > 1 ? .5 : 0});
        if (lt < .3) shake(1 - lt / .3);
        popWords(hookH, lt, -1);
      } else if (k === 'day' || k === 'month' || k === 'year') {
        // the frame is narrow (half-width ~0.19 x camera distance), so everything stays near the middle
        const cfg = {day: [9, 2.6, 1.0, 1], month: [11, 3.2, 1.3, 30], year: [15, 4.6, 1.8, 365]}[k];
        camTo(cfg[0], cfg[1], cfg[2], .3, lt);
        const lay = {day: {cal: [-.8, 2.1, 0, .55], co: [.95, .78, .8, .5]}, month: {cal: [-1.1, 2.75, -.5, .65], co: [1.3, .86, 1, .55]},
                     year: {cal: [-1.75, 3.9, -1, .8], co: [1.7, 1.0, 1.5, .65]}}[k];
        const days = cfg[3], prevDays = {day: 0, month: 1, year: 30}[k];
        const shown = Math.round(prevDays + (days - prevDays) * eio(cl(lt, .1, .9)));
        const tex = calTex(Math.max(1, shown)); if (calFront.map !== tex) { calFront.map = tex; calFront.needsUpdate = true; }
        const [cx, cy, cz, cs] = lay.cal;
        cal.position.set(cx, cy + Math.sin(lt * 2) * .05, cz); cal.scale.setScalar(cs * back(cl(lt, 0, .35))); cal.rotation.set(0, .3, Math.sin(lt * 1.7) * .04);
        // a page flips over the top on each new number
        const fp = (lt * 9) % 1, flipping = lt > .1 && lt < .9;
        flip.position.set(cx, cy + 1.22 * cs, cz + .17 * cs); flip.scale.setScalar(cs); flip.rotation.set(-fp * Math.PI, .3, 0); flip.visible = flipping;
        const [mx, my, mz, ms] = lay.co;
        coinu.g.position.set(mx, my, mz); coinu.g.scale.setScalar(ms); coinu.g.rotation.y = -.4;
        coinu.set({day: 'happy', month: 'excited', year: 'love'}[k], t); coinu.pose(t, {up: k === 'year' ? .6 : 0});
        const N = {day: dayN, month: moN, year: yrN}[k], H = {day: dayH, month: moH, year: yrH}[k], C = {day: dayC, month: moC, year: yrC}[k];
        counter(N, lt, prevDays * DAILY, days * DAILY, .1, .9);
        N.style.transform = `scale(${1 + Math.sin(cl(lt, .85, 1.15) * Math.PI) * .12})`;
        popWords(H, lt, 0); fade(C, lt, 1.0);
      } else if (k === 'ten') {
        const up = eio(cl(lt, 0, 1.6));
        cam.position.set(Math.sin(lt * .3) * 3, 3 + up * 4, 21 - up * 1.5); cam.lookAt(0, 1.0 + up * 1.0, 0);
        const p = cl(lt, 1.4, 1.75);
        coinu.g.position.set(0, 3.06 + 1.05 + (1 - back(p)) * 5, 0); coinu.g.scale.setScalar(.75); coinu.g.rotation.y = Math.sin(lt * 1.5) * .3;
        coinu.set(lt < 1.4 ? 'shocked' : 'cool', t); coinu.pose(t, {wave: lt > 1.8 ? 1 : 0, up: lt < 1.4 ? .6 : 0});
        crown.position.set(0, coinu.g.position.y + .95 + coinu.root.position.y * .75 + (1 - ease(cl(lt, 1.7, 2.0))) * 3, 0); crown.rotation.y = lt * 1.4;
        tenN.textContent = fmt(lt < 1.4 ? 365 * DAILY + (3650 - 365) * DAILY * eio(cl(lt, .2, 1.4)) * .97 : 3650 * DAILY, '₹');
        tenN.style.transform = `scale(${lt > 1.4 ? 1 + Math.sin(cl(lt, 1.4, 1.8) * Math.PI) * .2 : 1})`;
        tenN.style.color = lt > 1.4 ? '#F2C94C' : ''; tenN.style.textShadow = '0 6px 30px rgba(0,0,0,.6)';
        popWords(tenH, lt, 0); fade(tenS, lt, 2.0);
      } else {
        cam.position.set(Math.sin(lt * .2) * 1, 4.2, 22); cam.lookAt(0, 3.9, 0);
        logo.position.set(1.15, 4.6, 0); logo.scale.setScalar(Math.max(.001, back(cl(lt, .1, .6)))); logo.rotation.y = Math.sin(lt * 1.3) * .2 + (1 - ease(cl(lt, .1, .9))) * 6;
        coinu.g.position.set(-2.75, 4.5 + (1 - back(cl(lt, 0, .45))) * -6, .8); coinu.g.scale.setScalar(.8); coinu.g.rotation.y = .35;
        // ends in the "thinking" pose of the hook so the loop feels continuous
        coinu.set(lt > 2.4 ? 'thinking' : 'happy', t); coinu.pose(t, {wave: lt < 2.4 ? 1 : 0});
        popWords(ctaH, lt, 0); fade(bub, lt, .5); fade(pill, lt, .9); foot.style.opacity = ease(cl(lt, 1.2, 1.5)) * .75;
      }
    },
  };
}
