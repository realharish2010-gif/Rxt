// "52-week challenge: save ₹100 MORE each week. Guess the year-end total."
// Week 1: ₹100, week 2: ₹200 ... week 52: ₹5,200. Plain saving, computed in code: ₹1,37,800.
// Hero (gold buddy, shades) climbs a coin tower; Sid (silver, beanie) guesses low, then naps
// ("I'll start next week"). Loop: the end card is the opening frame again.
export default async function (kit) {
  const {THREE, scene, cam, flash, shake, fmt, rnd, cl, ease, eio} = kit;
  const world = await import('/reel3d/world.js');
  const {Buddy, Tower, Confetti, Gems, Rays, FlyBy, Shock, land, HookFX, sky, aim, whipCuts, hud, spring} = world;
  kit.post({bloom: .22, threshold: .96, radius: .35});

  // ---------------- the maths (never typed by hand)
  const STEP = 100, WEEKS = 52;
  const savedAt = w => STEP * w * (w + 1) / 2;          // 100 + 200 + ... + 100*w
  const TOTAL = savedAt(WEEKS);                          // 1,37,800
  const LAST = STEP * WEEKS;                             // 5,200 in week 52 alone
  const MILES = [[10000, '₹10,000 SAVED'], [50000, '₹50,000 SAVED'], [100000, '₹1 LAKH SAVED']];

  const S = {hook: [0, 2.6], guess: [2.6, 5], race: [5, 13.4], reveal: [13.4, 16.4], end: [16.4, 21.4]};
  const duration = 21.4, cuts = [5, 16.4];
  const in_ = (t, [a, b]) => t >= a && t < b;
  const lerp = (a, b, p) => a + (b - a) * p;
  // week as a float: accelerates, so the last weeks fly
  const RACE_END = 13.0;
  const wf = t => t < S.race[0] ? 0 : 1 + (WEEKS - 1e-6) * Math.pow(cl(t, S.race[0] + .1, RACE_END), 1.35);
  const wkOf = t => Math.min(WEEKS, Math.floor(wf(t)));
  const timeOfWeek = w => { for (let t = S.race[0]; t < 14; t += .005) if (wkOf(t) >= w) return t; return RACE_END; };
  const mileT = MILES.map(([v]) => { for (let w = 1; w <= WEEKS; w++) if (savedAt(w) >= v) return timeOfWeek(w); return RACE_END; });

  // ---------------- the cast and the set
  const SC = 1.3, FEET = 1.45 * SC;
  const hero = new Buddy({metal: 'gold', shades: true, coin: true, scale: SC, seed: 1});
  const sid = new Buddy({metal: 'silver', hat: 'beanie', scale: SC, seed: 2});
  scene.add(hero.g, sid.g);
  const AX = -1.7, RX = 1.6;
  const tower = new Tower({max: 150, r: 1.05, h: .065}); tower.g.position.x = AX; scene.add(tower.g);
  const gems = new Gems({n: 30}); scene.add(gems.g);
  const rays = new Rays({color: '#fff3c4'}); scene.add(rays.g);
  const hype = new HookFX({hits: [0, .9, 1.8], rays: false, coins: 12});
  const party = new Confetti({n: 100, seed: 8}); scene.add(party.g);
  const shockA = new Shock(), shockR = new Shock(); scene.add(shockA.g, shockR.g);

  // ---------------- HUD
  const h = hud();
  const slam = h.slam({top: 300, size: 165});
  const ask = h.slam({top: 250, size: 118, color: '#ffffff'});
  const counter = h.counter({top: 215});
  const bub = h.bubble(), zz = h.zzz(), sidTag = h.tag();
  const disc = h.disclaimer('Illustration: plain saving, no returns added.', {top: 1470});
  h.root.querySelector('.disc').style.fontSize = '30px';
  const reveal = h.slam({top: 300, size: 138});
  counter.el.querySelector('.s').style.fontSize = '44px'; counter.el.querySelector('.pl').style.fontSize = '38px';
  const caps = h.captions([
    [5.15, 7.2, 'Week 1: just ₹100. Boring.', {hl: ['boring.']}],
    [7.2, 9.4, 'Tiny steps. Still going.', {hl: ['going.']}],
    [9.4, 11.5, 'Wait… it is getting heavy.', {red: ['heavy.']}],
    [11.5, 13.35, `Week 52 alone: ${fmt(LAST, '₹')}!`, {hl: [fmt(LAST, '₹') + '!']}],
    [16.7, 18.8, 'Week 1 is just ₹100.', {hl: ['₹100.']}],
    [18.9, 21.4, 'Follow RXT for better financial health', {green: ['RXT']}],
  ], {top: 1360});
  const capsReveal = h.captions([[14.4, 16.4, 'Small steps. Giant total.', {hl: ['Giant']}]], {top: 610});
  const cta = h.slam({top: 330, size: 62, color: '#1b1406'});
  cta.el.style.cssText += ';left:110px;right:110px;background:#FFC83D;border-radius:50px;padding:20px 0;font-family:Inter;font-weight:900;letter-spacing:0';

  // sound: ticks along the weeks, a clink at every milestone
  const weekTicks = []; for (let w = 4; w <= WEEKS; w += 4) weekTicks.push({t: timeOfWeek(w), kind: 'tick', gain: .35});
  const events = [
    ...hype.events(), {t: .4, kind: 'clink'}, {t: 1.3, kind: 'clink'},
    {t: 2.5, kind: 'whoosh'}, {t: 2.62, kind: 'pop'}, {t: 3.5, kind: 'pop'}, {t: 4.35, kind: 'boing', gain: .6},
    {t: 4.9, kind: 'whoosh'}, {t: 5.15, kind: 'thunk'},
    ...weekTicks, ...mileT.map(t => ({t, kind: 'cash'})),
    {t: 8.0, kind: 'pop'}, {t: 11.5, kind: 'impact', gain: .6}, {t: 12.8, kind: 'riser', len: .6},
    {t: 13.4, kind: 'reveal'}, {t: 13.45, kind: 'boom', gain: .6}, {t: 14.0, kind: 'pop'}, {t: 14.4, kind: 'clink'},
    {t: 16.3, kind: 'whoosh'}, {t: 16.5, kind: 'ding'}, {t: 17.1, kind: 'pop'}, {t: 17.9, kind: 'pop'}, {t: 20.7, kind: 'boing', gain: .5},
  ];

  function frame(t) {
    const wk = t < S.race[0] ? 0 : t >= S.reveal[0] ? WEEKS : wkOf(t);
    const frac = t >= RACE_END || t < S.race[0] ? 0 : wf(t) - wk;
    const saved = wk ? savedAt(wk) : 0;
    const raceOrAfter = t >= S.race[0] && t < S.end[0];
    const level = Math.floor(saved / 1000) + frac;
    const top = tower.at(raceOrAfter ? level : 0);
    tower.g.visible = raceOrAfter;
    const whipX = whipCuts(t, cuts);

    // ---------- sky and set
    if (in_(t, S.guess)) sky('night', {from: 'studio', mix: cl(t, 2.6, 2.8)});
    else if (t >= S.race[0] && t < S.race[0] + .25) sky('studio', {from: 'night', mix: cl(t, 5, 5.25)});
    else sky('studio');
    gems.at(t);
    party.at(t, t >= S.reveal[0] && t < S.end[0] ? S.reveal[0] : 99, {center: [AX, Math.max(4, top - 3), 0], spread: 5, height: 10});

    // ---------- characters
    const lh = land(t - .15, {height: 9}), ls = land(t - .9, {height: 9});
    const loopIn = t > 20.2 ? 0 : 1;
    hero.g.position.set(AX, (raceOrAfter ? top : 0) + FEET + (t < 2 ? lh.y : 0), 0);
    const back = t >= S.race[0] && t < S.end[0] ? ease(cl(t, S.race[0], S.race[0] + .5)) : 0;   // Sid steps back so the captions stay clear of his face
    sid.g.position.set(lerp(RX, 2.6, back), FEET + (t < 2 ? ls.y : 0), -6 * back);
    sid.g.visible = !(t >= S.reveal[0] && t < S.end[0]);   // the reveal zoom belongs to the hero
    shockA.at(t, .5, [AX, 0]); shockR.at(t, 1.25, [RX, 0]);

    let hm = 'grin', sm = 'happy', hl = [0, 0], sl = [0, 0], hp = {}, sp = {}, shadesP = 0;
    if (in_(t, S.hook)) { hm = 'grin'; sm = 'happy'; hl = [1, 0]; sl = [-1, 0]; }
    else if (in_(t, S.guess)) {
      hm = t < 3.9 ? 'worried' : 'wink'; sm = 'grin'; hl = [1, 0]; sl = [-1, 0];
      hp = {lean: -.1}; sp = {wave: t > 3.5 && t < 4.2 ? 1 : 0, cheer: t > 4.3 ? .5 : 0};
    } else if (in_(t, S.race)) {
      hm = t < 7.2 ? 'bored' : t < 9.4 ? 'determined' : t < 11.5 ? 'worried' : 'shocked';
      hl = t < 11.5 ? [0, -1] : [0, 1]; hp = {hold: 1, ...(t > 11.5 ? {cheer: .5} : {})};
      sm = t < 7.2 ? 'happy' : 'sleepy'; sl = [0, 0];
    } else if (in_(t, S.reveal)) {
      hm = t < 14 ? 'grin' : 'smug'; hl = [0, 0]; hp = {cheer: t < 14 ? 1 : 0}; shadesP = cl(t, 13.8, 14.2);
      sm = 'shocked'; sl = [-1, 1];
    } else {
      hm = t < 20.8 ? (t < 17.9 ? 'smug' : 'wink') : 'grin'; shadesP = t < 20.7 ? 1 : 1 - cl(t, 20.7, 21.2);
      sm = t < 17.8 ? 'worried' : 'happy'; hl = [1, 0]; sl = [-1, 0];
      sp = {wave: t > 18 && t < 20.8 ? 1 : 0}; hp = {wave: t > 18.4 && t < 20.8 ? 1 : 0};
    }
    if (t < 2) { hp = {...hp, squash: lh.squash}; sp = {...sp, squash: ls.squash}; }
    hero.set(hm, t, {look: hl}).pose(t, {...hp, shades: shadesP});
    sid.set(sm, t, {look: sl}).pose(t, sp);

    // ---------- camera
    if (in_(t, S.hook)) { const p = ease(cl(t, 0, 2.6)); aim([whipX, 3.2, 22 - p * 1.5], [0, 2.0, 0]); rays.g.position.set(0, 3, -8); rays.at(t, .12); }
    else if (in_(t, S.guess)) { const p = ease(cl(t, 2.6, 5)); aim([whipX, 3.2, 21 - p * 1], [0, 2.0, 0]); rays.g.position.set(0, 2.5, -8); rays.at(t, .06); }
    else if (in_(t, S.race)) { const look = 2.0 + top * .6, D = 20 + top * 1.2; aim([whipX + .4, look + 1.2, D], [0, look, 0]); rays.at(t, 0); }
    else if (in_(t, S.reveal)) {
      const p = eio(cl(t, 13.4, 14.4)), d0 = 2.0 + top * .6, D0 = 20 + top * 1.2;
      const look = lerp(d0, top + 1.7, p), D = lerp(D0, 20, p);
      aim([lerp(.4, 1.2, p), look + .8, D], [lerp(0, -.6, p), look, 0]);
      rays.g.position.set(AX, top + 2, -6); rays.at(t, .22);
    } else { aim([whipX, 3.2, lerp(20.5, 22, ease(cl(t, 20.7, 21.4)))], [0, 2.0, 0]);
      rays.g.position.set(0, 3, -8); rays.at(t, .1); }

    if (t < 2.6) hype.at(t);
    cam.updateMatrixWorld(); scene.updateMatrixWorld(true);   // so pinned bubbles use this frame's camera
    // ---------- HUD
    slam.at(in_(t, S.hook) ? t + .2 : -1, `52 WEEKS<small>+₹100 more every week</small>`, {out: 2.85});
    if (t < .3) shake(.3 * (1 - t / .3));
    ask.at(in_(t, S.guess) && t >= 2.65 ? t - 2.65 : -1, 'GUESS THE<br>TOTAL!', {out: 2.35});
    const nextMile = MILES.findIndex(([v]) => saved < v);
    const lastM = (nextMile < 0 ? MILES.length : nextMile) - 1;
    const popT = lastM >= 0 ? t - mileT[lastM] : 99;
    counter.at(t >= S.race[0] && t < S.reveal[0] + .02 ? t - S.race[0] : -1, {
      label: `WEEK ${wk}`, value: fmt(saved, '₹'), sub: `this week: +${fmt(wk * STEP, '₹')}`,
      pill: lastM >= 0 ? MILES[lastM][1] : '', pop: Math.max(0, 1 - popT * 4) * (popT >= 0 ? 1 : 0) + (wk && frac < .25 ? (1 - frac * 4) * .25 : 0),
    });
    caps.at(t); capsReveal.at(t);
    reveal.at(in_(t, S.reveal) ? t - S.reveal[0] + .02 : -1, `${fmt(TOTAL, '₹')}<small>saved in 52 weeks</small>`, {out: 3});
    const sidHead = sid.top(1.9);
    const bt = in_(t, S.guess) && t > 3.5 ? t - 3.5 : t >= 8 && t < 9.6 ? t - 8 : t >= 17.9 ? t - 17.9 : -1;
    const btxt = in_(t, S.guess) ? '₹20,000?' : t < 10 ? 'Next week!' : t < 16.4 ? 'wait… WHAT?!' : "I'm IN!";
    bub.at(bt, btxt, sidHead);
    zz.at(t, t >= 7.3 && t < 13.4 && !(t >= 8 && t < 9.6), sid.top(2.1));
    sidTag.at(-1, '', sidHead);
    disc.at(t >= S.race[0] && t < S.reveal[0]);
    cta.at(t >= 17.2 && t < 21.1 ? t - 17.2 : -1, 'Comment IN or LATER', {out: 3.9});
    if (Math.abs(t - 13.4) < .05) { shake(.8); }
    if (t >= 13.4 && t < 13.5) flash(.35 * (1 - cl(t, 13.4, 13.5)));
    for (const c of cuts) if (t >= c && t < c + .08) flash(.3);
  }
  return {duration, bpm: 120, music: {style: 'bounce'}, cover: 14.2, cuts, events, frame};
}
