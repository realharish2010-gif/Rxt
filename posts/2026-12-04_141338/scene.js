// "Same salary, part 2: the comeback." Aarav saved ₹10,000 a month for 10 years and stopped; Rohan
// spent it all and only starts at 35 with ₹30,000 a month. Can he catch up by 50?
// Growth at an ASSUMED 12% a year, compounded monthly, computed below. Two coin towers race, a live
// age + twin counters, Rohan overtakes at ~47, then the twist: he put in 4.5x more.
export default async function (kit) {
  const {THREE, scene, cam, flash, shake, fmt, cl, ease, eio} = kit;
  const world = await import('/reel3d/world.js');
  const {Buddy, Tower, Confetti, Gems, Rays, Shock, land, sky, aim, whipCuts, hud, spring} = world;
  kit.post({bloom: .22, threshold: .96, radius: .35});

  // ---------------- the maths (assumed 12% a year = 1% a month, compounded monthly)
  const G = 1.01;
  const A_SAVE = 10000, A_MONTHS = 120, R_SAVE = 30000, R_MONTHS = 180;
  const A35 = A_SAVE * (Math.pow(G, A_MONTHS) - 1) / .01;              // Aarav at 35 (stops saving)
  const aVal = m => A35 * Math.pow(G, m);                              // m = months after 35
  const rVal = m => R_SAVE * (Math.pow(G, m) - 1) / .01;
  const aPut = A_SAVE * A_MONTHS, rPut = m => R_SAVE * m;
  const A50 = aVal(R_MONTHS), R50 = rVal(R_MONTHS);
  const MULT = (R_SAVE * R_MONTHS / aPut).toFixed(1);                  // 4.5
  const L = v => v < 1 ? '₹0' : v >= 1e7 ? '₹' + (v / 1e7).toFixed(2) + ' Cr' : '₹' + (v / 1e5).toFixed(1) + ' L';
  const VMAX = Math.max(A50, R50), MAXC = 80;
  const lvl = v => MAXC * Math.pow(Math.max(0, v) / VMAX, .6);

  // ---------------- timeline
  const duration = 22;
  const T_DUO = 2.6, T_RACE = [5.4, 13.2], T_PASS = 11.8, T_REVEAL = 13.9, T_PUT = 16.4, T_END = 19.2;
  const mAt = t => R_MONTHS * cl(t, T_RACE[0], T_RACE[1]);
  const cuts = [T_DUO, T_REVEAL, T_PUT, T_END];
  const lerp = (a, b, p) => a + (b - a) * p;

  // ---------------- cast and set
  const SC = 1.1, FEET = 1.45 * SC;
  const aarav = new Buddy({metal: 'gold', shades: true, scale: SC, seed: 1});
  const rohan = new Buddy({metal: 'silver', hat: 'beanie', shades: true, scale: SC, seed: 2});
  scene.add(aarav.g, rohan.g);
  const AX = -1.9, RX = 1.9;
  const tA = new Tower({max: MAXC + 2, r: .9, h: .1}); tA.g.position.x = AX;
  const tR = new Tower({max: MAXC + 2, r: .9, h: .1, metal: 'silver', seed: 7}); tR.g.position.x = RX;
  scene.add(tA.g, tR.g);
  const gems = new Gems({n: 26}); scene.add(gems.g);
  const rays = new Rays({color: '#fff3c4'}); scene.add(rays.g);
  const rain = new Confetti({n: 90, seed: 3}); scene.add(rain.g);
  const boom = new Confetti({n: 90, seed: 8}); scene.add(boom.g);
  const hype = new world.HookFX({hits: [0, .9, 1.8], burst: false, rays: false});
  const shockA = new Shock(), shockR = new Shock(); scene.add(shockA.g, shockR.g);

  // ---------------- HUD
  const h = hud();
  const slam = h.slam({top: 300, size: 150});
  const duo = h.duo({top: 200});
  const bub = h.bubble(), bub2 = h.bubble();
  const disc = h.disclaimer('Illustration at an assumed 12% yearly return, compounded monthly. Real returns vary and aren\'t guaranteed.', {top: 1478});
  const caps = h.captions([
    [T_DUO + .1, 5.2, 'Aarav saved ₹10,000 a month.', {hl: ['₹10,000']}],
    [5.2, 7.7, 'Rohan starts: ₹30,000 a month.', {hg: ['₹30,000']}],
    [7.7, 9.9, 'Aarav lets it grow.', {hl: ['grow.']}],
    [9.9, 11.8, 'Closer… and closer…', {hl: ['closer…']}],
    [T_PASS, T_REVEAL, 'Rohan passes him!', {hg: ['passes']}],
    [T_PUT + .1, T_END, `…but he put in ${MULT}x more.`, {hr: [`${MULT}x`]}],
  ], {top: 1290});
  const cap = h.root.querySelector('.cap2');
  cap.style.cssText += ';left:100px;right:100px;background:rgba(8,36,24,.62);border-radius:34px;padding:12px 10px;font-size:62px';
  h.root.querySelector('.disc').style.cssText += ';text-shadow:0 1px 6px #000,0 0 3px #000;opacity:.95;font-weight:600';
  const zz = h.zzz(), bub3 = h.bubble();
  const cta = h.slam({top: 1190, size: 46, color: '#1b1406'});
  cta.el.style.cssText += ';left:150px;right:150px;background:#FFC83D;border-radius:40px;padding:14px 0;font-family:Inter;font-weight:900;letter-spacing:0';
  const fol = h.slam({top: 1325, size: 42, color: '#ffffff'});
  fol.el.style.cssText += ';left:110px;right:110px;font-size:38px;font-family:Inter;font-weight:800;letter-spacing:0;text-shadow:0 3px 14px rgba(0,0,0,.6)';

  const events = [
    ...hype.events(), {t: .25, kind: 'clink', gain: .6}, {t: .55, kind: 'clink', gain: .6},
    {t: 1.3, kind: 'thunk', gain: .6}, {t: 2.5, kind: 'whoosh'}, {t: 2.7, kind: 'pop'},
    {t: 5.1, kind: 'riser', len: .5}, {t: 5.2, kind: 'impact'}, {t: 5.3, kind: 'pop'},
    ...[5.8, 6.6, 7.4, 8.2, 9.0, 9.8, 10.6, 11.3].map(t => ({t, kind: 'clink', gain: .5})),
    {t: 7.8, kind: 'pop'}, {t: 17.9, kind: 'pop'}, {t: 10.0, kind: 'tick'}, {t: 10.6, kind: 'tick'}, {t: 11.2, kind: 'tick'},
    {t: 11.7, kind: 'whoosh'}, {t: T_PASS, kind: 'reveal', gain: .8}, {t: 12.4, kind: 'pop'},
    {t: 13.7, kind: 'riser', len: .2}, {t: T_REVEAL - .05, kind: 'whoosh'}, {t: T_REVEAL + .05, kind: 'reveal'}, {t: T_REVEAL + .1, kind: 'boom', gain: .6},
    {t: 14.6, kind: 'cash'}, {t: T_PUT - .1, kind: 'whoosh'}, {t: T_PUT, kind: 'ding'}, {t: 17.4, kind: 'buzz', gain: .6},
    {t: T_END - .1, kind: 'whoosh'}, {t: T_END, kind: 'pop'}, {t: 20.1, kind: 'pop'}, {t: 20.9, kind: 'ding', gain: .6},
  ];

  function frame(t) {
    const whipX = whipCuts(t, cuts);
    const inHook = t < T_DUO, inReveal = t >= T_REVEAL && t < T_PUT, inEnd = t >= T_END;
    const m = t < T_RACE[0] ? 0 : mAt(t);
    const aV = t < T_RACE[0] ? A35 : aVal(m), rV = rVal(m);
    const passed = rV > aV;

    // ----- towers (hook: Aarav's builds from 0 as the hook starts, coins stack on frame 1)
    const aLevel = t < .9 ? lvl(A35) * (.3 + .7 * ease(cl(t, 0, .85))) : lvl(aV);
    const aTop = tA.at(Math.floor(aLevel));
    const rTop = tR.at(Math.floor(lvl(rV)));

    // ----- sky
    if (inHook) sky('night');
    else if (t < T_REVEAL) sky('studio', {from: 'night', mix: cl(t, T_DUO, T_DUO + .25)});
    else sky('dusk', {from: 'studio', mix: cl(t, T_REVEAL, T_REVEAL + .3)});
    gems.at(t); gems.g.visible = true;
    rain.g.visible = false;
    boom.at(t, t >= T_PASS ? T_PASS : 999, {center: [0, 8, -2], spread: 6, height: 12, depth: 1});
    if (t >= T_PUT) boom.g.visible = false;
    if (t >= T_REVEAL && t < T_PUT) { boom.g.visible = true; boom.at(t, T_REVEAL, {center: [RX, Math.max(5, rTop), 0], spread: 6, height: 11}); }

    // ----- characters
    const la = land(t - .6, {height: 9, fall: .3}), lr = land(t - 1.5, {height: 9, fall: .3});
    aarav.g.position.set(AX, aTop + FEET + (t < 2 ? la.y : 0), 0);
    rohan.g.position.set(RX, rTop + FEET + (t < 2.3 ? lr.y : 0), 0);
    aarav.g.visible = t >= .5; rohan.g.visible = t >= 1.4;
    shockA.at(t, 1.15, [AX, 0], {size: 4}); shockR.at(t, 2.08, [RX, 0], {size: 4});

    let am = 'smug', rm = 'sad', alook = [1, 0], rlook = [-1, 0], apose = {shades: 1}, rpose = {shades: 0};
    if (inHook) { am = 'smug'; rm = 'sad'; alook = [1, 0]; rlook = [-1, 1]; rpose = {shades: 0}; apose = {shades: 1, squash: t >= .9 ? la.squash : 0}; rpose.squash = t >= 1.8 ? lr.squash : 0; }
    else if (t < 5.2) { am = 'happy'; rm = t < 4.9 ? 'sleepy' : 'shocked'; alook = [1, 0]; rlook = [0, 1]; apose = {shades: 0, wave: t > 3.2 ? 1 : 0}; rpose = {shades: 0}; }
    else if (t < 7.7) { am = 'smug'; rm = 'determined'; alook = [1, 0]; rlook = [0, -1]; apose = {shades: 0}; rpose = {shades: 0, cheer: t < 5.9 ? 1 : 0}; }
    else if (t < 9.9) { am = 'smug'; rm = 'determined'; alook = [1, 0]; rlook = [-1, 0]; apose = {shades: 0, lean: -.05}; rpose = {shades: 0}; }
    else if (t < T_PASS) { am = 'worried'; rm = 'determined'; alook = [1, 0]; rlook = [-1, 0]; apose = {shades: 0}; rpose = {shades: 0}; }
    else if (t < T_REVEAL) { am = 'shocked'; rm = 'grin'; alook = [1, 0]; rlook = [-1, 0]; apose = {shades: 0}; rpose = {shades: 0, cheer: 1}; }
    else if (inReveal) { am = 'shocked'; rm = t < T_REVEAL + 1 ? 'grin' : 'smug'; alook = [1, 1]; rlook = [-1, 0]; apose = {shades: 0}; rpose = {shades: cl(t, T_REVEAL + .4, T_REVEAL + .8), cheer: t < T_REVEAL + 1.2 ? 1 : 0}; }
    else if (t < T_END) { am = t < 17.4 ? 'worried' : 'sad'; rm = t < 17.9 ? 'smug' : 'worried'; alook = [1, 0]; rlook = [-1, 0]; apose = {shades: 0}; rpose = {shades: t < 17.9 ? 1 : 0}; }
    else { am = t < 20.4 ? 'sad' : 'worried'; rm = t < 20.4 ? 'smug' : 'wink'; alook = [1, 0]; rlook = [-1, 0]; apose = {shades: 0}; rpose = {shades: 1, wave: t > 20.4 ? 1 : 0}; }
    aarav.set(am, t, {look: alook}).pose(t, apose);
    rohan.set(rm, t, {look: rlook}).pose(t, rpose);

    // ----- camera: floor stays near y=1450px, the taller tower stays below the counters
    const H = Math.max(aTop, rTop) + 2.6;
    const D = Math.max(20, 3.3 * H), ly = .176 * D;
    if (inHook) { const p = ease(cl(t, 0, 2.6)); aim([whipX, ly + .8, 21.5 - p * 1.5], [0, ly, 0]); rays.g.position.set(0, 3, -8); rays.at(t, .14); }
    else if (!inReveal && !inEnd) { const dr = t >= T_PUT ? ease(cl(t, T_PUT, T_END)) * .02 : 0; aim([whipX, ly + .8, D * (1 - dr)], [0, ly, 0]); rays.at(t, 0); }
    else if (inReveal) { const p = ease(cl(t, T_REVEAL, T_REVEAL + .9)); const y = lerp(ly, rTop + 1.2, p);
      aim([whipX + lerp(0, RX * .12, p), y + .6, lerp(D, D * .8, p)], [lerp(0, RX * .15, p), y, 0]);
      rays.g.position.set(RX, rTop + 2, -6); rays.at(t, .2); }
    else { const p = ease(cl(t, T_END, T_END + .8)); const y = lerp(rTop + 1.2, rTop - 1, p);
      aim([whipX, y + .5, lerp(18 + rTop * .5, D * .78, p)], [lerp(RX * .45, .2, p), y, 0]);
      rays.g.position.set(0, rTop, -6); rays.at(t, .18); }

    if (inHook) hype.at(t);
    // ----- HUD
    slam.at(inHook ? t + .35 : -1, `Can <span style="color:#fff">ROHAN</span> catch up?<small>${L(A35)} vs ₹0</small>`, {out: T_DUO});
    const showDuo = (t >= T_DUO && t < T_REVEAL) || (t >= T_PUT && t < T_END);
    const age = 35 + Math.floor(m / 12 + 1e-9);
    const final = t >= T_PUT;
    duo.at(showDuo ? t - (t >= T_PUT ? T_PUT : T_DUO) : -1, [
      {name: 'Aarav', value: L(aV), sub: `put in ${L(aPut)}`, pill: final ? 'STOPPED AT 35' : 'GROWING', pillColor: '#1f9e63', color: passed ? '#ffffff' : '#FFC83D'},
      {name: 'Rohan', value: L(rV), sub: `put in ${L(t < T_RACE[0] ? 0 : rPut(m))}`, pill: final ? 'WINNER' : (t < T_RACE[0] ? 'STARTS AT 35' : 'SAVING'), pillColor: final ? '#FFC83D' : '#FF8A3D', color: passed ? '#FFC83D' : '#ffffff'},
    ], {label: `AGE ${final ? 50 : age}`});
    caps.at(t);
    cap.style.display = cap.textContent.trim() ? '' : 'none';
    zz.at(t, t >= 2.8 && t < 5.2, rohan.top(1.9));
    bub3.at(t >= 17.9 && t < 19.2 ? t - 17.9 : -1, 'Phew. Hard work!', rohan.top(2.2));
    bub.at(t >= 5.3 && t < 7.5 ? t - 5.3 : -1, 'Day 1. Let\'s go!', rohan.top(2.2));
    bub2.at(t >= 12.3 && t < 13.8 ? t - 12.3 : -1, 'Hey! My spot!', aarav.top(2.2));
    slam.el.style.top = (inReveal ? 225 : inEnd ? 215 : 300) + 'px';
    slam.el.style.fontSize = (inEnd ? 120 : inReveal ? 140 : 150) + 'px';
    if (inReveal) slam.at(t - T_REVEAL, `${L(R50).replace(' Cr', '')} CRORE<small>Rohan caught up. Aarav: ${L(A50).replace(' Cr', '')} crore.</small>`, {out: T_PUT - T_REVEAL});
    if (inEnd) slam.at(t - T_END, 'Early is easier.<small>Late can still work.</small>');
    cta.at(t >= T_END + .5 ? t - T_END - .5 : -1, 'Comment EARLY or LATE');
    fol.el.style.fontSize = '38px';
    fol.at(t >= T_END + 1.2 ? t - T_END - 1.2 : -1,'Follow RXT for better financial health');
    disc.at(true);
    if (Math.abs(t - T_PASS) < .05) shake(.6);
    if (Math.abs(t - T_REVEAL) < .06) shake(.8);
    if (t >= T_REVEAL && t < T_REVEAL + .1) flash(.3 * (1 - (t - T_REVEAL) / .1));
    for (const c of [T_DUO, T_PUT, T_END]) if (t >= c && t < c + .06) flash(.2);
  }
  return {duration, bpm: 120, music: {style: 'bounce'}, cover: 14.4, cuts, events, frame};
}
