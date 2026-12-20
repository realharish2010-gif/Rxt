// Ready-made 3D blocks built from the kit. Claude can reuse or remix any of these in a scene, or
// string them together with storyScene() (the backup when a from-scratch scene fails).
import {THREE, W, H, $, ui, scene, cam, rim, floorMat, rnd, cl, ease, eio, back, elastic, fmt, numSize, numHTML, THEMES, M, canvasTex, coin,
  shadowed, MOODS, Mascot, jarMesh, text3d, crownMesh, el, esc, wordsHTML, popWords, fade, fit, pin, headline, caption,
  RoundedBoxGeometry, setSeed, setTheme, flash, shake} from './kit.js';

// Each block: build(spec, b) adds 3D objects to b.g and HTML to b.dom, sets b.need (seconds the
// animation needs), b.read (words on screen), and returns update(lt, dur).
const words = (...xs) => xs.flat().filter(Boolean).join(' ').split(/\s+/).filter(Boolean).length;
const MOOD = (m, d = 'happy') => MOODS.includes(m) ? m : d;

const BLOCKS = {
  hook(s, b) {
    b.themes = ['green', 'night'];
    const mas = new Mascot(1.55); b.g.add(mas.g);
    const rain = []; for (let i = 0; i < 34; i++) { const c = coin(.3 + rnd() * .4); c.userData = {x: (rnd() - .5) * 13, z: -2 - rnd() * 6, d: rnd() * 1.2, v: 5 + rnd() * 4, r: rnd() * 6, sp: 1 + rnd() * 2}; b.g.add(c); rain.push(c); }
    const head = headline(b, s.text, s.accent, s.kicker, 210, 520);
    b.need = 1.8; b.read = words(s.text, s.kicker);
    b.events = [{t: 0, kind: 'impact'}, {t: .28, kind: 'boing'}];
    return (lt) => {
      cam.position.set(Math.sin(lt * .3) * 1.5, 2.6, 13.5 - lt * .35); cam.lookAt(0, 2.3, 0);
      const drop = cl(lt, -.1, .3); const sq = lt > .28 ? Math.exp(-(lt - .28) * 9) * Math.sin((lt - .28) * 30) * .25 : 0;
      mas.g.position.set(0, 1.95 + (1 - ease(drop)) * 7, 0); mas.g.scale.set(1.55 * (1 + sq), 1.55 * (1 - sq), 1.55);
      mas.set(MOOD(s.mood, 'shocked'), lt); mas.pose(lt, {up: s.mood === 'excited' || s.mood === 'shocked' ? .5 + Math.sin(lt * 6) * .2 : 0});
      mas.g.rotation.y = Math.sin(lt * 1.4) * .25;
      for (const c of rain) { const u = c.userData, tt = Math.max(lt + .6 - u.d, 0); let y = 14 - tt * u.v; const land = .08 + u.r % .2;
        c.position.set(u.x, Math.max(y, land), u.z); c.rotation.set(y > land ? u.r + tt * u.sp * 3 : 0, u.r, y > land ? tt * u.sp * 2 : 0); }
      popWords(head, lt, -.4, .05);
    };
  },

  phone(s, b) {
    b.themes = ['cream', 'mint', 'night'];
    const ph = new THREE.Group(); b.g.add(ph);
    const body = new THREE.Mesh(new RoundedBoxGeometry(3.3, 6.7, .36, 6, .42), M.black); body.castShadow = true; ph.add(body);
    const scr = canvasTex(600, 1220, () => {}); scr.colorSpace = THREE.SRGBColorSpace;
    const screen = new THREE.Mesh(new THREE.PlaneGeometry(3.06, 6.22), new THREE.MeshBasicMaterial({map: scr, toneMapped: false}));
    screen.position.z = .185; ph.add(screen);
    const notes = (s.notifications || []).slice(0, 4);
    const top = headline(b, s.text, s.accent, s.kicker || 'POV', 170, 300);
    const step = Math.max(.75, Math.min(1.1, 3.2 / Math.max(notes.length, 1)));
    b.need = .8 + notes.length * step + 1; b.read = words(s.text, s.kicker, notes.map(n => [n.title, n.text]));
    b.events = notes.map((n, i) => ({t: .7 + i * step, kind: n.tone === 'bad' ? 'buzz' : 'ding'}));
    const g = scr.userData.g;
    const draw = (lt) => {
      const grd = g.createLinearGradient(0, 0, 0, 1220); grd.addColorStop(0, '#1f3b31'); grd.addColorStop(1, '#0b1612');
      g.fillStyle = grd; g.fillRect(0, 0, 600, 1220);
      g.fillStyle = '#fff'; g.textAlign = 'center';
      g.font = '200 150px Inter'; g.fillText(s.clock || '9:41', 300, 220);
      let y = 270;
      for (let i = notes.length - 1; i >= 0; i--) {
        const p = cl(lt, .7 + i * step, .7 + i * step + .35); if (p <= 0) continue;
        const n = notes[i], e = back(p), h = 214;
        g.save(); g.globalAlpha = Math.min(1, p * 3); g.translate(0, (1 - e) * -120);
        g.fillStyle = 'rgba(255,255,255,.93)'; g.beginPath(); g.roundRect(26, y, 548, h - 18, 34); g.fill();
        g.fillStyle = n.tone === 'bad' ? '#ff4d4d' : n.tone === 'good' ? '#10a56b' : '#F2C94C'; g.beginPath(); g.roundRect(50, y + 26, 84, 84, 22); g.fill();
        g.fillStyle = '#fff'; g.font = '800 46px Inter'; g.fillText((n.title || '•')[0].toUpperCase(), 92, y + 84);
        g.textAlign = 'left'; g.fillStyle = '#555'; g.font = '700 32px Inter'; g.fillText(String(n.title || '').slice(0, 22), 156, y + 60);
        g.fillStyle = '#111'; g.font = '800 42px Inter';
        const t = String(n.text || ''); const cut = t.length > 18 ? t.lastIndexOf(' ', 18) : -1;
        if (cut > 0) { g.fillText(t.slice(0, cut), 156, y + 112); g.fillText(t.slice(cut + 1, cut + 22), 156, y + 160); } else g.fillText(t, 156, y + 120);
        g.textAlign = 'center'; g.restore();
        y += h * e;
      }
      scr.needsUpdate = true;
    };
    return (lt) => {
      cam.position.set(Math.sin(lt * .25) * 2, 3.2, 16.5); cam.lookAt(0, 4.3, 0);
      ph.position.set(0, 3.5 + (1 - back(cl(lt, 0, .5))) * -6, 0);
      ph.rotation.set(-.12 + Math.sin(lt * .8) * .04, Math.sin(lt * .6) * .28 - (1 - ease(cl(lt, 0, .6))) * 1.2, Math.sin(lt * .9) * .03);
      // shake the phone when a "bad" notification lands
      notes.forEach((n, i) => { if (n.tone === 'bad') { const d = lt - (.7 + i * step); if (d > 0 && d < .35) ph.rotation.z += Math.sin(d * 70) * .06 * (1 - d / .35); } });
      draw(lt); popWords(top, lt, 0, .05);
    };
  },

  bars(s, b) {
    b.themes = ['cream', 'green', 'mint', 'night'];
    const items = (s.items || []).slice(0, 4); const n = items.length || 1;
    const max = Math.max(...items.map(i => +i.value || 0), 1);
    const mats = [M.green, M.gold, M.white, M.mint, M.deep];
    const gap = n > 3 ? 2.5 : 3;
    const bars = items.map((it, i) => {
      const geo = new THREE.BoxGeometry(gap * .72, 1, 2.2); geo.translate(0, .5, 0);
      const m = new THREE.Mesh(geo, mats[i % mats.length]); m.position.x = (i - (n - 1) / 2) * gap; m.castShadow = m.receiveShadow = true;
      m.userData.h = Math.max(.25, (+it.value || 0) / max * 6.2); b.g.add(m); return m;
    });
    const hl = Math.max(0, Math.min(n - 1, s.highlight ?? n - 1));
    const drops = []; for (let i = 0; i < 5; i++) { const c = coin(.75); b.g.add(c); drops.push(c); }
    const head = headline(b, s.title, s.accent, s.kicker, 200, 300);
    const labs = items.map(it => el('div', 'lab', b.dom, `<b class="v">0</b><span>${esc(it.label)}</span>`));
    const sub = s.sub ? el('div', 'sub', b.dom, esc(s.sub)) : null; if (sub) sub.style.top = '1540px';
    b.need = 1.2 + n * .3 + 1.2; b.read = words(s.title, s.sub, items.map(i => i.label));
    b.events = items.map((_, i) => ({t: .5 + i * .3, kind: 'pop'})).concat([{t: 1.5 + n * .3, kind: 'clink'}]);
    return (lt) => {
      cam.position.set(Math.sin(lt * .16 - .35) * 27, 8 + lt * .2, Math.cos(lt * .16 - .35) * 27); cam.lookAt(0, 4.4, 0); cam.updateMatrixWorld();
      bars.forEach((m, i) => { m.scale.y = Math.max(.001, back(cl(lt, .4 + i * .3, 1.2 + i * .3)) * m.userData.h); });
      drops.forEach((c, i) => { const p = cl(lt, 1.4 + n * .3 + i * .22, 1.9 + n * .3 + i * .22); const bar = bars[hl];
        c.visible = p > 0; c.position.set(bar.position.x, bar.scale.y + .1 + i * .17 + (1 - ease(p)) * 7, 0); c.rotation.set(0, p * 6, 0); });
      labs.forEach((e, i) => { const m = bars[i]; pin(e, m.position.x, m.scale.y + (i === hl ? 1.2 : .25), 1.1, -200);
        const p = cl(lt, .7 + i * .3, 1.2 + i * .3); e.style.opacity = ease(p);
        e.querySelector('.v').textContent = fmt((+items[i].value || 0) * ease(cl(lt, .4 + i * .3, 1.2 + i * .3)), s.prefix, s.suffix ?? s.unit); });
      popWords(head, lt, 0, .05); if (sub) fade(sub, lt, 1.2);
    };
  },

  stack(s, b) {
    b.themes = ['night', 'green', 'cream'];
    const N = 24, stack = [];
    for (let i = 0; i < N; i++) { const c = coin(1.15); c.userData = {j: (rnd() - .5) * .12, k: (rnd() - .5) * .12, r: rnd() * 6}; b.g.add(c); stack.push(c); }
    for (let sd = 0; sd < 2; sd++) for (let i = 0; i < 7; i++) { const c = coin(1); c.position.set(sd ? 3 : -3, .08 + i * .17, sd ? -1.2 : -.6); c.rotation.y = rnd() * 6; b.g.add(c); }
    const mas = new Mascot(.8); b.g.add(mas.g);
    const head = headline(b, s.text, s.accent, s.kicker, 200, 330);
    const num = el('div', 'num', b.dom, '0'); num.style.top = '1270px'; numSize(num, +s.value || 0, s.prefix);
    const sub = el('div', 'sub', b.dom, esc(s.label || '')); sub.style.top = /[a-z]/i.test(s.suffix || '') ? '1610px' : '1550px';
    b.need = 3.6; b.read = words(s.text, s.label, s.kicker) + 2;
    b.events = Array.from({length: 9}, (_, i) => ({t: .35 + i * .3, kind: 'clink', gain: .5})).concat([{t: 3.0, kind: 'ding'}]);
    return (lt, dur) => {
      const per = Math.min(2.6, dur - 1) / N;
      cam.position.set(Math.sin(lt * .3) * 9, 3 + lt * .45, 17 - lt * .2); cam.lookAt(0, 1.4 + lt * .55, 0);
      let topY = 0;
      stack.forEach((c, i) => { const u = c.userData, st = .2 + i * per, p = cl(lt, st, st + .35), ty = .1 + i * .19;
        c.visible = p > 0; c.position.set(u.j, ty + (1 - ease(p)) * 9, u.k); c.rotation.set((1 - p) * 2, u.r + (1 - p) * 4, 0); if (p > .9) topY = ty; });
      mas.g.position.set(0, topY + 1.4, 0); mas.set(lt > 2.4 ? 'excited' : MOOD(s.mood), lt); mas.pose(lt, {up: lt > 2.4 ? .6 : 0});
      num.innerHTML = numHTML((+s.value || 0) * eio(cl(lt, .3, Math.min(2.9, dur - .6))), s.prefix, s.suffix);
      num.style.transform = `scale(${1 + Math.max(0, Math.sin(cl(lt, 2.9, 3.3) * Math.PI)) * .15})`;
      popWords(head, lt, 0, .05); fade(sub, lt, .6);
    };
  },

  jar(s, b) {
    b.themes = ['mint', 'cream', 'green'];
    const jar = jarMesh(); b.g.add(jar);
    const head = headline(b, s.text, s.accent, s.kicker, 200, 330);
    const sub = el('div', 'sub', b.dom, esc(s.sub || '')); sub.style.top = '1580px';
    b.need = 4.2; b.read = words(s.text, s.sub, s.kicker);
    b.events = Array.from({length: 10}, (_, i) => ({t: .3 + i * .33, kind: 'clink', gain: .45})).concat([{t: 3.5, kind: 'thunk'}]);
    return (lt, dur) => {
      const k = Math.min(1, (dur - .8) / 3.6);
      cam.position.set(Math.sin(lt * .22 + .5) * 18, 8 - lt * .2, Math.cos(lt * .22 + .5) * 18); cam.lookAt(0, 3.7, 0);
      jar.userData.coins.forEach((c, i) => { const u = c.userData, st = .15 + i * .045 * k, p = cl(lt, st, st + .5), e = eio(p);
        c.visible = p > 0; c.position.set(u.tx + u.sx * (1 - e) * (1 - e), u.ty + (12 - u.ty) * (1 - e) * (1 - e), u.tz); c.rotation.set(u.rx + (1 - e) * 8, u.ry, u.rz + (1 - e) * 5); });
      const lid = jar.userData.lid, lp = cl(lt, 3.4 * k, 3.4 * k + .5);
      lid.position.y = 6.25 + (1 - back(lp)) * 4; lid.rotation.y = (1 - lp) * 3;
      popWords(head, lt, 0, .05); fade(sub, lt, .8);
    };
  },

  leak(s, b) {
    b.themes = ['night', 'green'];
    const jar = jarMesh(); jar.position.x = .9; b.g.add(jar); jar.userData.lid.visible = false;
    const mas = new Mascot(.9); mas.g.position.set(-3.2, 1.35, 1.5); b.g.add(mas.g);
    const head = headline(b, s.text, s.accent, s.kicker, 200, 330);
    const num = el('div', 'num', b.dom, '0'); num.style.top = '1300px'; numSize(num, Math.max(+s.from || 0, +s.to || 0), s.prefix);
    const sub = el('div', 'sub', b.dom, esc(s.label || '')); sub.style.top = /[a-z]/i.test(s.suffix || '') ? '1630px' : '1570px';
    b.need = 3.4; b.read = words(s.text, s.label, s.kicker) + 2;
    b.events = [{t: .2, kind: 'whoosh'}, ...Array.from({length: 8}, (_, i) => ({t: .4 + i * .32, kind: 'clink', gain: .35})), {t: 2.8, kind: 'sad'}];
    const from = +s.from || 0, to = +s.to || 0;
    return (lt, dur) => {
      cam.position.set(Math.sin(lt * .2) * 3, 6, 18); cam.lookAt(-.3, 3.2, 0);
      const cs = jar.userData.coins, n = cs.length;
      cs.forEach((c, i) => { const u = c.userData; const out = n - 1 - i; const st = .3 + out * (Math.min(2.6, dur - .8) / n); const p = cl(lt, st, st + .9);
        const x = u.tx + p * (u.sx * 2.5 + (u.sx > 0 ? 6 : -6)), y = u.ty + Math.sin(p * Math.PI) * 6 + p * 8 - p * p * 18;
        c.position.set(x, y, u.tz + u.sz * p); c.rotation.set(u.rx + p * 12, u.ry, u.rz + p * 7); c.visible = y > -3; });
      mas.set(lt < .5 ? 'shocked' : MOOD(s.mood, 'sad'), lt); mas.pose(lt, {up: lt < .8 ? .4 : 0, bob: .6});
      num.innerHTML = numHTML(from + (to - from) * eio(cl(lt, .3, Math.min(2.9, dur - .4))), s.prefix, s.suffix);
      num.style.color = lt > 1 ? '#ff6b6b' : '';
      popWords(head, lt, 0, .05); fade(sub, lt, .5);
    };
  },

  versus(s, b) {
    b.themes = ['cream', 'mint', 'gold'];
    const L = s.left || {}, R = s.right || {};
    const win = s.winner === 'left' ? 0 : s.winner === 'right' ? 1 : -1;
    const sides = [L, R].map((it, i) => {
      const x = (i ? 1 : -1) * 2.25;
      const ped = new THREE.Mesh(new RoundedBoxGeometry(3.2, 1.2, 3, 4, .2), i ? M.gold : M.green); ped.position.set(x, .6, 0); shadowed(ped); b.g.add(ped);
      const mas = new Mascot(.95); mas.g.position.set(x, 2.75, .2); b.g.add(mas.g);
      const lab = el('div', 'lab', b.dom, `<span style="font-size:34px">${esc(it.label)}</span><b style="font-size:60px;margin-top:8px">${esc(it.value)}</b>`);
      lab.style.width = '470px'; lab.style.marginLeft = '-235px';
      return {ped, mas, lab, x, it};
    });
    const crown = crownMesh(); b.g.add(crown); crown.visible = win >= 0;
    const head = headline(b, s.title, s.accent, s.kicker, 200, 300);
    const vs = el('div', 'vs', b.dom, 'VS'); vs.style.top = '1180px';
    const ask = s.prompt ? caption(b, s.prompt, '', 1500) : null;
    b.need = 3.4; b.read = words(s.title, s.prompt, L.label, L.value, R.label, R.value);
    b.events = [{t: .2, kind: 'whoosh'}, {t: .45, kind: 'pop'}, {t: .85, kind: 'pop'}, ...(win >= 0 ? [{t: 2.1, kind: 'ding'}, {t: 2.15, kind: 'boing'}] : [])];
    return (lt) => {
      cam.position.set(Math.sin(lt * .2) * 1.2, 4.6, 20.5); cam.lookAt(0, 2.6, 0); cam.updateMatrixWorld();
      sides.forEach((sd, i) => {
        const p = back(cl(lt, .3 + i * .4, .8 + i * .4));
        sd.ped.position.y = .6 - (1 - p) * 4; sd.mas.g.position.y = 2.75 - (1 - p) * 8;
        sd.mas.g.rotation.y = (i ? -1 : 1) * .35;
        const after = win >= 0 && lt > 2.1;
        sd.mas.set(after ? (win === i ? 'cool' : 'sad') : MOOD(sd.it.mood, i ? 'smirk' : 'happy'), lt, i * 1.3);
        sd.mas.pose(lt + i, {wave: after && win === i ? 1 : 0});
        pin(sd.lab, sd.x, 4.75, 0, -40); sd.lab.style.opacity = ease(cl(lt, .6 + i * .4, 1 + i * .4));
      });
      if (win >= 0) { const w = sides[win]; const p = cl(lt, 1.8, 2.15); crown.position.set(w.x, 4.05 + (1 - ease(p)) * 6 + w.mas.root.position.y * .95, .2); crown.rotation.y = lt * 1.5; crown.visible = p > 0; }
      popWords(head, lt, 0, .05); if (ask) fade(ask, lt, 1.2);
    };
  },

  quiz(s, b) {
    b.themes = ['gold', 'night'];
    const q = text3d('?', 3.2, 1); b.g.add(q);
    const burst = []; for (let i = 0; i < 26; i++) { const c = coin(.45); c.userData = {a: rnd() * 7, e: rnd() * 1.2, v: 6 + rnd() * 6}; b.g.add(c); burst.push(c); }
    const mas = new Mascot(.85); mas.g.position.set(-3, 1.25, 2); b.g.add(mas.g);
    const head = headline(b, s.question, s.accent, s.kicker || 'Guess', 190, 400);
    const ring = el('div', 'ring', b.dom, `<svg viewBox="0 0 220 220" width="220" height="220"><circle cx="110" cy="110" r="96" fill="none" stroke="rgba(0,0,0,.15)" stroke-width="16"/><circle class="arc" cx="110" cy="110" r="96" fill="none" stroke="#087A50" stroke-width="16" stroke-linecap="round" stroke-dasharray="603" transform="rotate(-90 110 110)"/></svg><b>3</b>`);
    const ans = el('div', 'num', b.dom, '0'); ans.style.top = '1270px'; numSize(ans, +(s.answer || {}).value || 0, (s.answer || {}).prefix);
    const note = el('div', 'sub', b.dom, esc(s.note || '')); note.style.top = '1520px';
    const T = 3.0; // countdown
    b.need = T + 2.4; b.read = words(s.question, s.kicker) + words(s.note);
    b.events = [{t: .1, kind: 'whoosh'}, {t: .9, kind: 'tick'}, {t: 1.9, kind: 'tick'}, {t: 1.9, kind: 'riser', len: 1.1}, {t: T, kind: 'reveal'}];
    const a = s.answer || {};
    return (lt) => {
      cam.position.set(Math.sin(lt * .3) * 1.5, 4, 15); cam.lookAt(0, 3.6, 0);
      const rev = lt >= T;
      q.visible = !rev || lt < T + .15; q.position.set(0, 4.3 + Math.sin(lt * 2) * .2, 0); q.rotation.y = lt * 2.2 + (rev ? (lt - T) * 20 : 0);
      q.scale.setScalar(back(cl(lt, 0, .4)) * (rev ? Math.max(.001, 1 - (lt - T) * 7) : 1));
      burst.forEach(c => { const u = c.userData, d = lt - T; c.visible = d > 0; if (d > 0) { c.position.set(Math.cos(u.a) * d * u.v * .6, 4.3 + Math.sin(u.a) * d * u.v * .6 - d * d * 6, u.e); c.rotation.set(d * 9, u.a, d * 5); } });
      mas.set(rev ? 'shocked' : 'thinking', lt); mas.pose(lt, {up: rev ? .6 : 0});
      const left = Math.max(0, T - lt); ring.style.display = rev ? 'none' : 'block';
      ring.querySelector('b').textContent = Math.ceil(left) || 1;
      ring.querySelector('.arc').setAttribute('stroke-dashoffset', String(603 * (1 - left / T)));
      ring.style.opacity = ease(cl(lt, .3, .6));
      ans.style.display = rev ? 'block' : 'none';
      if (rev) { const p = cl(lt, T, T + .8); ans.innerHTML = numHTML((+a.value || 0) * ease(p), a.prefix, a.suffix); ans.style.transform = `scale(${.4 + .6 * back(cl(lt, T, T + .35))})`; }
      note.style.opacity = rev ? ease(cl(lt, T + .5, T + .8)) : 0;
      popWords(head, lt, 0, .05);
    };
  },

  flags(s, b) {
    const red = s.kind !== 'green';
    b.themes = red ? ['night', 'cream'] : ['mint', 'green'];
    const fg = new THREE.Group(); fg.position.x = .4; b.g.add(fg);
    const pole = new THREE.Mesh(new THREE.CylinderGeometry(.09, .09, 7.5, 16), M.white); pole.position.set(-2.1, 3.75, 0); fg.add(pole);
    const ball = new THREE.Mesh(new THREE.SphereGeometry(.2, 20, 16), M.gold); ball.position.set(-2.1, 7.55, 0); fg.add(ball);
    const geo = new THREE.PlaneGeometry(4.2, 2.7, 36, 18); const base = geo.attributes.position.array.slice();
    const cloth = new THREE.Mesh(geo, new THREE.MeshStandardMaterial({color: red ? 0xff1f2d : 0x0fd27f, roughness: .45, emissive: red ? 0x550000 : 0x003d1f, side: THREE.DoubleSide}));
    cloth.position.set(0, 6, 0); fg.add(cloth); shadowed(fg);
    const head = headline(b, s.text || (red ? 'Red flag' : 'Green flag'), s.accent, s.kicker, 200, 300);
    const items = (s.items || []).slice(0, 3);
    const list = el('div', 'list', b.dom, items.map(t => `<div><span class="box">${red ? '🚩' : '✅'} ${esc(t)}</span></div>`).join(''));
    b.need = 1 + items.length * .9 + .6; b.read = words(s.text, items);
    b.events = [{t: .15, kind: 'whoosh'}, ...items.map((_, i) => ({t: .8 + i * .9, kind: red ? 'buzz' : 'ding'}))];
    return (lt) => {
      cam.position.set(Math.sin(lt * .25) * 2, 4.5, 17); cam.lookAt(0, 3.4, 0);
      const p = geo.attributes.position;
      for (let i = 0; i < p.count; i++) { const x = base[i * 3], y = base[i * 3 + 1], u = (x + 2.1) / 4.2;
        p.setXYZ(i, x, y - u * u * .25, Math.sin(x * 1.8 - lt * 7 + y * .4) * .35 * u + Math.sin(x * 3.1 - lt * 11) * .06 * u); }
      p.needsUpdate = true; geo.computeVertexNormals();
      fg.position.y = (1 - back(cl(lt, 0, .5))) * -9;
      list.querySelectorAll('div').forEach((d, i) => fade(d, lt, .8 + i * .9, 99, 30));
      popWords(head, lt, 0, .05);
    };
  },

  checklist(s, b) {
    b.themes = ['cream', 'mint', 'green'];
    const items = (s.items || []).slice(0, 4);
    const cards = items.map((txt, i) => {
      const mk = ticked => canvasTex(1024, 300, g => {
        g.fillStyle = '#fff'; g.fillRect(0, 0, 1024, 300);
        g.fillStyle = ticked ? '#10a56b' : '#e7e2d3'; g.beginPath(); g.roundRect(46, 80, 140, 140, 32); g.fill();
        if (ticked) { g.strokeStyle = '#fff'; g.lineWidth = 22; g.lineCap = 'round'; g.lineJoin = 'round'; g.beginPath(); g.moveTo(80, 152); g.lineTo(108, 182); g.lineTo(156, 116); g.stroke(); }
        g.fillStyle = '#0b2a1c'; g.font = '800 66px Inter'; g.textBaseline = 'middle';
        let t = String(txt), size = 66; while (g.measureText(t).width > 780 && size > 40) { size -= 4; g.font = `800 ${size}px Inter`; }
        const wds = t.split(' '); let l1 = t, l2 = '';
        if (g.measureText(t).width > 780) { for (let k = wds.length - 1; k > 0; k--) { l1 = wds.slice(0, k).join(' '); l2 = wds.slice(k).join(' '); if (g.measureText(l1).width <= 780) break; } }
        if (l2) { g.fillText(l1, 220, 112); g.fillText(l2, 220, 192); } else g.fillText(l1, 220, 152);
      });
      const tx = [mk(false), mk(true)];
      const face = new THREE.MeshStandardMaterial({map: tx[0], roughness: .5});
      const m = new THREE.Mesh(new RoundedBoxGeometry(6.6, 1.95, .25, 4, .12), [M.white, M.white, M.white, M.white, face, M.white]);
      m.castShadow = true; b.g.add(m); return {m, face, tx};
    });
    const head = headline(b, s.title, s.accent, s.kicker, 200, 300);
    const step = .75;
    b.need = .6 + items.length * step + .9; b.read = words(s.title, items);
    b.events = items.flatMap((_, i) => [{t: .3 + i * step, kind: 'whoosh', gain: .4}, {t: .6 + i * step, kind: 'tick'}]);
    return (lt) => {
      cam.position.set(Math.sin(lt * .2) * 1.2, 3.6, 20); cam.lookAt(0, 4.2, 0);
      const n = cards.length;
      cards.forEach((c, i) => { const p = cl(lt, .2 + i * step, .6 + i * step), y = 5.6 - i * 2.3;
        c.m.position.set((1 - back(p)) * 14, y + (n < 4 ? -.4 : 0), 0); c.m.rotation.set(-.08, (1 - ease(p)) * -1.2 + Math.sin(lt * 1.3 + i) * .05, (1 - ease(p)) * .3);
        const tk = lt > .6 + i * step; if (c.face.map !== c.tx[+tk]) { c.face.map = c.tx[+tk]; c.face.needsUpdate = true; }
        c.m.scale.setScalar(1 + (tk ? Math.max(0, Math.sin(cl(lt, .6 + i * step, .9 + i * step) * Math.PI)) * .06 : 0)); });
      popWords(head, lt, 0, .05);
    };
  },

  cta(s, b) {
    b.themes = ['green', 'night'];
    const mas = new Mascot(.95); mas.g.position.set(-3.3, 4.9, 1); b.g.add(mas.g);
    const logo = text3d('RXT', 1.45, .6); logo.position.set(1.2, 4.9, 0); b.g.add(logo);
    const orbit = []; for (let i = 0; i < 12; i++) { const c = coin(.4); c.userData = {a: i / 12 * 7, r: 4 + rnd() * .6, y: (rnd() - .5) * 2.4, s: rnd() * 6}; b.g.add(c); orbit.push(c); }
    const head = headline(b, s.text, s.accent, s.kicker, 200, 330);
    const bub = s.prompt ? el('div', 'bubble', b.dom, `<div class="av"></div><div class="tx"><b>Comment below</b>${esc(s.prompt)}</div>`) : null;
    const pill = el('div', 'pill', b.dom, esc(s.follow || 'Follow ' + (window.STORY_HANDLE || '@rxt_a_financial_health_clinic')));
    pill.style.top = s.prompt ? '1460px' : '1300px'; pill.style.background = '#F2C94C'; pill.style.color = '#08311f'; pill.dataset.base = 'translateX(-50%)';
    const foot = el('div', 'foot', b.dom, 'Educational content only. Not personalised financial advice.');
    b.need = 2.6; b.read = words(s.text, s.prompt) + 2;
    b.events = [{t: .1, kind: 'impact'}, {t: .7, kind: 'pop'}, {t: 1.1, kind: 'pop'}];
    return (lt) => {
      cam.position.set(Math.sin(lt * .15) * 1.2, 3.8, 27 - ease(cl(lt, 0, 1.5)) * 2.5); cam.lookAt(0, 3.6, 0);
      const p = back(cl(lt, 0, .6)); logo.scale.setScalar(Math.max(p, .001)); logo.rotation.set(.08, (1 - ease(cl(lt, 0, 1.2))) * Math.PI * 2 + Math.sin(lt * 1.1) * .15, 0);
      mas.set(MOOD(s.mood, 'happy'), lt); mas.pose(lt, {wave: 1}); mas.g.position.y = 5.1 + (1 - back(cl(lt, .1, .6))) * -7;
      orbit.forEach(c => { const u = c.userData, a = u.a + lt * .7, e = ease(cl(lt, .2, 1)); c.position.set(Math.cos(a) * u.r * e - .6, 4.9 + u.y + Math.sin(lt * 1.6 + u.s) * .2, Math.sin(a) * u.r * e); c.rotation.set(lt * 2 + u.s, u.s, lt); });
      popWords(head, lt, .25, .05); if (bub) fade(bub, lt, .7); fade(pill, lt, 1.1); foot.style.opacity = ease(cl(lt, 1.2, 1.6)) * .75;
    };
  },

  // "What if I saved ₹500 every day?": the total jumps period by period while the pile grows.
  // Totals are computed here from `daily` and each step's `days`, so the maths is always right.
  whatif(s, b) {
    b.themes = ['night', 'green'];
    const daily = +s.daily || 0;
    const steps = (s.steps || []).slice(0, 5).map(x => ({label: x.label, value: x.days != null ? daily * x.days : +x.value || 0}));
    const pile = [];
    for (let i = 0; i < 90; i++) { const layer = Math.floor(Math.sqrt(i)); const a = i * 2.39996; const r = Math.max(0, 3.4 - layer * .38) * Math.sqrt(rnd());
      const c = coin(.55); c.userData = {x: Math.cos(a) * r, z: Math.sin(a) * r * .8, y: .1 + layer * .3 + rnd() * .1, rx: (rnd() - .5) * .8, ry: rnd() * 6, rz: (rnd() - .5) * .8}; b.g.add(c); pile.push(c); }
    const mas = new Mascot(.85); mas.g.position.set(-3.6, 1.3, 2.2); b.g.add(mas.g);
    const head = headline(b, s.question, s.accent, s.kicker || 'What if', 190, 400);
    const pillE = el('div', 'pill', b.dom, ''); pillE.style.top = '1250px'; pillE.dataset.base = 'translateX(-50%)';
    pillE.style.background = '#F2C94C'; pillE.style.color = '#08311f';
    const num = el('div', 'num', b.dom, ''); num.style.top = '1340px'; numSize(num, Math.max(...steps.map(x => x.value), 0), s.prefix ?? '₹');
    const note = el('div', 'sub', b.dom, esc(s.note || '')); note.style.top = '1590px';
    const st = 1.0, step = 1.05;
    b.need = st + steps.length * step + 1.0; b.read = words(s.question, s.kicker, s.note) + steps.length;
    b.events = steps.map((_, i) => ({t: st + i * step, kind: i === steps.length - 1 ? 'reveal' : 'boom'}));
    const maxV = Math.max(...steps.map(x => x.value), 1);
    return (lt) => {
      cam.position.set(Math.sin(lt * .25) * 3, 5.5 + lt * .15, 17); cam.lookAt(0, 2.4, 0);
      const k = Math.max(-1, Math.min(steps.length - 1, Math.floor((lt - st) / step)));
      const cur = k >= 0 ? steps[k] : null, prev = k > 0 ? steps[k - 1].value : 0;
      const frac = cur ? Math.max(.04, Math.log10(1 + cur.value) / Math.log10(1 + maxV)) : 0;
      const show = Math.round(pile.length * frac * frac);
      pile.forEach((c, i) => { const u = c.userData, p = i < show ? cl(lt, st + k * step + (i / pile.length) * .5, st + k * step + (i / pile.length) * .5 + .35) : 0;
        const on = i < show; c.visible = on; if (on) { const e = i < Math.round(pile.length * (k > 0 ? Math.pow(Math.log10(1 + prev) / Math.log10(1 + maxV), 2) : 0)) ? 1 : ease(p);
          c.position.set(u.x, u.y + (1 - e) * 5, u.z); c.rotation.set(u.rx + (1 - e) * 6, u.ry, u.rz); } });
      mas.set(['thinking', 'happy', 'excited', 'shocked', 'love'][Math.min(4, k + 1)], lt); mas.pose(lt, {up: k >= steps.length - 2 ? .6 : 0});
      if (cur) { const p = cl(lt, st + k * step, st + k * step + .4);
        num.innerHTML = numHTML(prev + (cur.value - prev) * ease(p), s.prefix ?? '₹', s.suffix);
        num.style.transform = `scale(${1 + Math.sin(p * Math.PI) * .12})`; num.style.opacity = 1;
        pillE.textContent = 'after ' + cur.label; pillE.style.opacity = 1; pillE.style.transform = `translateX(-50%) scale(${.8 + .2 * back(p)})`;
      } else { num.style.opacity = 0; pillE.style.opacity = 0; }
      note.style.opacity = ease(cl(lt, st + steps.length * step - .3, st + steps.length * step));
      popWords(head, lt, 0, .05);
    };
  },

  // "10 years vs 20 years": two coin towers grow side by side while the year counter runs.
  timeline(s, b) {
    b.themes = ['cream', 'mint', 'night'];
    const per = s.daily ? +s.daily * 365 : s.monthly ? +s.monthly * 12 : +s.yearly || 0;
    const sides = [s.left || {}, s.right || {}].map(x => ({...x, value: x.years != null && per ? per * x.years : +x.value || 0}));
    const maxY = Math.max(...sides.map(x => +x.years || 1)), maxV = Math.max(...sides.map(x => x.value), 1);
    const towers = sides.map((sd, i) => {
      const n = Math.max(3, Math.round(30 * sd.value / maxV)), x = (i ? 1 : -1) * 2.3, cs = [];
      for (let k = 0; k < n; k++) { const c = coin(1.05); c.userData = {j: (rnd() - .5) * .1, r: rnd() * 6}; b.g.add(c); cs.push(c); }
      const lab = el('div', 'lab', b.dom, `<span>${esc(sd.label || (sd.years + ' years'))}</span><b class="v" style="font-size:66px;margin-top:8px">0</b>`);
      lab.style.width = '470px'; lab.style.marginLeft = '-235px';
      return {cs, x, lab, sd, mas: null};
    });
    const masL = new Mascot(.7), masR = new Mascot(.7); b.g.add(masL.g, masR.g);
    const head = headline(b, s.title, s.accent, s.kicker, 190, 300);
    const yr = el('div', 'pill', b.dom, ''); yr.style.top = '1560px'; yr.style.background = '#111'; yr.style.color = '#F2C94C';
    const run = 3.0;
    b.need = run + 1.3; b.read = words(s.title, s.kicker, sides.map(x => x.label)) + 3;
    b.events = [...Array.from({length: 10}, (_, i) => ({t: .3 + i * .3, kind: 'clink', gain: .4})), {t: run + .3, kind: 'ding'}];
    return (lt) => {
      cam.position.set(Math.sin(lt * .2) * 2, 5 + lt * .5, 22); cam.lookAt(0, 3.2 + lt * .5, 0); cam.updateMatrixWorld();
      const yNow = maxY * eio(cl(lt, .3, run));
      yr.textContent = `Year ${Math.round(yNow)}`; yr.style.transform = 'translateX(-50%)';
      towers.forEach((tw, i) => {
        const yrs = +tw.sd.years || maxY, frac = Math.min(1, yNow / yrs), show = tw.cs.length * frac;
        let top = 0;
        tw.cs.forEach((c, k) => { const on = k < show; c.visible = on; const ty = .1 + k * .19; c.position.set(tw.x + c.userData.j, ty + (on && k > show - 1 ? (1 - (show - k)) * 3 : 0), 0); c.rotation.set(0, c.userData.r, 0); if (on) top = ty; });
        const m = i ? masR : masL; m.g.position.set(tw.x, top + 1.1, .2);
        const done = lt > run + .2; m.set(done ? (i ? 'excited' : 'happy') : 'thinking', lt, i); m.pose(lt + i, {up: done && i ? .6 : 0});
        pin(tw.lab, tw.x, top + 2.6, 0, -60); tw.lab.style.opacity = 1;
        tw.lab.querySelector('.v').innerHTML = numHTML(tw.sd.value * frac, s.prefix ?? '₹', s.suffix);
      });
      popWords(head, lt, 0, .05);
    };
  },

  // "In this town, we...": a 3D welcome sign and little houses, house rules pop up one by one
  town(s, b) {
    b.themes = ['mint', 'cream'];
    const name = String(s.town || 'Savings Town');
    const signTex = canvasTex(1024, 512, g => {
      g.fillStyle = '#087A50'; g.fillRect(0, 0, 1024, 512); g.strokeStyle = '#F2C94C'; g.lineWidth = 22; g.strokeRect(24, 24, 976, 464);
      g.fillStyle = '#fff'; g.textAlign = 'center'; g.font = '800 64px Inter'; g.fillText('WELCOME TO', 512, 170);
      let fs = 150; g.font = `400 ${fs}px "Archivo Black"`; while (g.measureText(name.toUpperCase()).width > 900 && fs > 60) { fs -= 6; g.font = `400 ${fs}px "Archivo Black"`; }
      g.fillStyle = '#F2C94C'; g.fillText(name.toUpperCase(), 512, 330 + fs * .2);
      g.fillStyle = 'rgba(255,255,255,.8)'; g.font = '700 40px Inter'; g.fillText('POP. YOU + YOUR SAVINGS', 512, 440);
    });
    const sign = new THREE.Group(); b.g.add(sign);
    const board = new THREE.Mesh(new RoundedBoxGeometry(6, 3, .25, 4, .1), [M.deep, M.deep, M.deep, M.deep, new THREE.MeshStandardMaterial({map: signTex, roughness: .5}), M.deep]);
    board.position.y = 4.6; sign.add(board);
    for (const x of [-2.3, 2.3]) { const post = new THREE.Mesh(new THREE.CylinderGeometry(.13, .13, 4.6, 12), M.white); post.position.set(x, 2.3, -.2); sign.add(post); }
    shadowed(sign);
    const houses = [];
    for (let i = 0; i < 6; i++) { const h = new THREE.Group(); const w = 1.2 + rnd() * .8, hh = 1 + rnd() * 1.4;
      const box = new THREE.Mesh(new THREE.BoxGeometry(w, hh, w), [M.white, M.mint, M.gold][i % 3]); box.position.y = hh / 2; h.add(box);
      const roof = new THREE.Mesh(new THREE.ConeGeometry(w * .82, .9, 4), i % 2 ? M.red : M.deep); roof.position.y = hh + .45; roof.rotation.y = Math.PI / 4; h.add(roof);
      h.position.set((i - 2.5) * 2.4 + (rnd() - .5), 0, -5 - rnd() * 3); shadowed(h); b.g.add(h); houses.push(h); }
    const mas = new Mascot(.85); mas.g.position.set(3.6, 1.3, 1.6); b.g.add(mas.g);
    const head = headline(b, s.text || 'In this town, we...', s.accent, s.kicker, 190, 300);
    const items = (s.items || []).slice(0, 3);
    const list = el('div', 'list', b.dom, items.map(t => `<div><span class="box">${esc(t)}</span></div>`).join(''));
    b.need = 1 + items.length * .95 + .6; b.read = words(s.text, items);
    b.events = [{t: .1, kind: 'thunk'}, ...items.map((_, i) => ({t: .9 + i * .95, kind: 'pop'}))];
    return (lt) => {
      cam.position.set(Math.sin(lt * .2) * 2.5, 4.6, 18); cam.lookAt(0, 3.6, 0);
      sign.position.y = (1 - back(cl(lt, 0, .5))) * -8; sign.rotation.z = Math.sin(lt * 1.5) * .02;
      houses.forEach((h, i) => { h.scale.setScalar(Math.max(.001, back(cl(lt, .1 + i * .07, .5 + i * .07)))); });
      mas.set('cool', lt); mas.pose(lt, {wave: lt > .6 && lt < 1.6 ? 1 : 0});
      list.querySelectorAll('div').forEach((d, i) => fade(d, lt, .9 + i * .95, 99, 30));
      popWords(head, lt, 0, .05);
    };
  },
};
// aliases Claude may use
BLOCKS.compare = BLOCKS.versus; BLOCKS.list = BLOCKS.checklist; BLOCKS.counter = BLOCKS.stack;


/** A whole Reel from a list of blocks: [{block: "hook", ...}, ..., {block: "cta", ...}]. */
export function storyScene(story) {
  setSeed(story.seed || 7);
  window.STORY_HANDLE = story.handle;
  const beat = 60 / (story.bpm || 120), pace = story.pace || 1;
  const blocks = []; let t = 0, lastTheme = null;
  for (const [i, spec] of story.blocks.entries()) {
    const type = BLOCKS[spec.block] ? spec.block : 'checklist';
    const b = {spec, type, g: new THREE.Group(), dom: el('div', 'blk', ui), fits: [], events: [], need: 2, read: 4, themes: ['green']};
    scene.add(b.g);
    b.update = BLOCKS[type](spec, b);
    const pick = spec.theme && THEMES[spec.theme] ? spec.theme : b.themes.find(x => x !== lastTheme) || b.themes[0];
    b.theme = pick; lastTheme = pick; b.dom.classList.add(THEMES[pick].ui);
    let d = Math.max(b.need, (.9 + b.read * .27) * pace);
    if (i === 0) d = Math.max(b.need, Math.min(d, 2.6));
    d = Math.ceil(d / beat - .15) * beat;
    b.start = t; b.dur = d; t += d; b.g.visible = false; blocks.push(b);
  }
  for (const b of blocks) { b.dom.classList.add('on'); b.fits.forEach(f => f()); b.dom.classList.remove('on'); }
  const events = [];
  blocks.forEach((b, i) => { if (i) events.push({t: +(b.start - .12).toFixed(3), kind: 'whoosh', gain: .8});
    b.events.forEach(e => { if (e.t < b.dur) events.push({...e, t: +(b.start + e.t).toFixed(3)}); }); });
  const duration = t;
  return {
    duration, bpm: story.bpm || 120, events, cover: Math.min(.8, blocks[0].dur / 2),
    cuts: blocks.map(b => ({type: b.type, start: +b.start.toFixed(3), dur: +b.dur.toFixed(3), theme: b.theme})),
    frame(t) {
      t = Math.min(t, duration - 1e-3);
      const i = blocks.findIndex(b => t >= b.start && t < b.start + b.dur); const b = blocks[i], lt = t - b.start;
      blocks.forEach((x, k) => { x.g.visible = k === i; x.dom.classList.toggle('on', k === i); });
      setTheme(b.theme);
      b.update(lt, b.dur);
      const punch = i ? (1 - ease(cl(lt, 0, .35))) * .16 : 0;
      const exit = i < blocks.length - 1 ? ease(cl(lt, b.dur - .15, b.dur)) * .1 : 0;
      cam.fov = 38 * (1 - punch - exit);
      if (i) flash(Math.max(0, 1 - lt / .14));
      for (const e of b.events) if (['impact', 'reveal', 'thunk', 'buzz'].includes(e.kind)) { const d = lt - e.t; if (d > 0 && d < .3) shake(1 - d / .3); }
    },
  };
}
export {BLOCKS};
