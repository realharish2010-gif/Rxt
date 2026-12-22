// RXT "toon world" kit: the look of the hand-made RXT Reels (100 a day, In this town).
// Low-poly, flat-shaded, bright and characterful: a coin buddy with real expressions and costumes,
// a rival silver buddy, a night town with a partying crowd, growing coin towers, confetti, floating
// gems, sunburst rays, plus the HUD those videos use (live counters, bottom captions with a
// highlighted word, speech bubbles, tilted tags, text slams, a VHS rewind, a 3-2-1-GO countdown).
// Import it from a scene:  const W = await import('/reel3d/world.js');
// Everything is deterministic in t, like the rest of the kit.
import * as K from './kit.js';
import * as L from './setlib.js';
const {THREE, scene, cam, canvasTex, shadowed, cl, ease, back, el, esc, ui, stage, floor, floorMat, hemi, key, rim} = K;

// seeded random that does not disturb the kit's sequence
function rng(s) { s = (s >>> 0) || 1; return () => ((s = (s * 16807) % 2147483647) - 1) / 2147483646; }
const lerp = (a, b, p) => a + (b - a) * p;
/** analytic damped spring 0 -> 1 (overshoots a little), lt = seconds since start */
export function spring(lt, {damping = 11, stiffness = 170} = {}) {
  if (lt <= 0) return 0;
  const w0 = Math.sqrt(stiffness), z = damping / (2 * w0);
  if (z >= 1) return 1 - Math.exp(-w0 * lt) * (1 + w0 * lt);
  const wd = w0 * Math.sqrt(1 - z * z);
  return 1 - Math.exp(-z * w0 * lt) * (Math.cos(wd * lt) + z * w0 / wd * Math.sin(wd * lt));
}
const std = (color, o = {}) => new THREE.MeshStandardMaterial({color, roughness: .55, metalness: .08, flatShading: true, ...o});

// ------------------------------------------------------------------ toon materials
export const T = {
  gold: std(0xF2B532, {roughness: .32, metalness: .55}), goldRim: std(0xD9971C, {roughness: .3, metalness: .7}),
  silver: std(0xE4E9EF, {roughness: .4, metalness: .2}), silverRim: std(0xA7B1BD, {roughness: .45, metalness: .25}),
  ink: std(0x17181c, {flatShading: false, roughness: .6}), glove: std(0xffffff, {flatShading: false}),
  red: L.surface('waffle_pique_cotton', {size: .5, tint: 0xE5463E, bump: 2}), white: std(0xffffff), lens: std(0x0c0c10, {roughness: .12, metalness: .7}),
  gem: std(0x1f9e63, {roughness: .25, metalness: .1, transparent: true, opacity: .9}),
  gemDark: std(0x0e5c3a, {roughness: .3}),
};

// ------------------------------------------------------------------ skies and ground
const SKIES = {
  // [top, middle, bottom of the sky], ground colour, fog colour, light setup
  studio: {stops: ['#1c7a50', '#145c3c', '#0d3d28'], ground: 0x0f2e1f, fog: 0x0d3d28, sun: 2.2, amb: .9, rim: 0x8affc8, ui: 'dark'},
  night:  {stops: ['#1a2463', '#121a4a', '#0a0f2e'], ground: 0x1d2030, fog: 0x0f1538, sun: 1.3, amb: .75, rim: 0x8fa6ff, ui: 'dark'},
  dusk:   {stops: ['#4a78c9', '#9fb6d8', '#f6c590'], ground: 0x3a3442, fog: 0xe9b98d, sun: 2.4, amb: 1, rim: 0xffd2a0, ui: 'dark'},
  day:    {stops: ['#5aa9f0', '#a9d6f7', '#e8f6ff'], ground: 0x7ac77f, fog: 0xd8efff, sun: 2.6, amb: 1.1, rim: 0xffffff, ui: 'dark'},
  sunset: {stops: ['#ff8a5c', '#ffb36b', '#ffe0a3'], ground: 0x5a3b3b, fog: 0xffc98f, sun: 2.4, amb: 1, rim: 0xffe0b0, ui: 'dark'},
  // skies for the richly built places (places.js, setlib.js), where lamps and windows do the lighting:
  street_night: {stops: ['#0b1030', '#1b2256', '#4a3560'], ground: 0x14161f, fog: 0x232048, sun: .42, amb: .28, rim: 0x86a0ff, sunCol: 0x9db4ff, ui: 'dark'},
  lamplight: {stops: ['#1a1330', '#2a1d3c', '#3a2636'], ground: 0x1a1512, fog: 0x2a1d3c, sun: .75, amb: .42, rim: 0x8fa6ff, sunCol: 0xffd9ae, rimI: .5, ui: 'dark'},
  indoor_day: {stops: ['#cfe4f4', '#e8f2f8', '#f4f4ee'], ground: 0x6a6258, fog: 0xe4eef4, sun: 1.7, amb: .7, rim: 0xffffff, sunCol: 0xfff0d6, rimI: .3, ui: 'dark'},
  acid:   {stops: ['#efe24a', '#e4d43a', '#d3c22a'], ground: 0xc9b82a, fog: 0xe4d43a, sun: 2.4, amb: 1.1, rim: 0xffffff, ui: 'light'},
  blush:  {stops: ['#ffd9e2', '#f7c6d3', '#efb3c4'], ground: 0xe8a9bb, fog: 0xf7c6d3, sun: 2.3, amb: 1.1, rim: 0xffffff, ui: 'light'},
};
for (const s of Object.values(SKIES)) {
  s.tex = canvasTex(4, 512, (g, w, h) => {
    const gr = g.createLinearGradient(0, 0, 0, h); s.stops.forEach((c, i) => gr.addColorStop(i / (s.stops.length - 1), c));
    g.fillStyle = gr; g.fillRect(0, 0, w, h);
  });
}
// photographed skies: they light every surface and show in every reflection; outdoors they are the view too
const ENV = {night: ['potsdamer_platz', .55, null], dusk: ['belfast_sunset_puresky', .55, 'belfast_sunset_puresky'], day: ['kloofendal_48d_partly_cloudy_puresky', .5, 'kloofendal_48d_partly_cloudy_puresky'], sunset: ['the_sky_is_on_fire', .5, 'the_sky_is_on_fire'],
  street_night: ['potsdamer_platz', .5, null], lamplight: ['hotel_room', .4, null], indoor_day: ['lebombo', .55, null]};
for (const [k, [sid, i, view]] of Object.entries(ENV)) SKIES[k].photo = Object.assign(L.env(K.renderer, sid), {i, view: !!view});
const studioEnv = scene.environment;
const ground = new THREE.Mesh(new THREE.CircleGeometry(120, 48), std(0x0f2e1f, {flatShading: false, roughness: .95}));
ground.rotation.x = -Math.PI / 2; ground.position.y = -.01; ground.receiveShadow = true; scene.add(ground);
/** sky preset: studio (RXT green) | night | dusk | day | sunset | acid (pattern-interrupt yellow) | blush.
 *  Blends the whole look (background, ground, fog, lights). mix = 0..1 blends from `from` (cross-fade a cut). */
export function sky(name, {from = null, mix = 1, fog = true, near = 30, far = 110} = {}) {
  const a = SKIES[name] || SKIES.studio, b = from ? SKIES[from] : null;
  const p = b ? mix : 1;
  const now = p < .5 && b ? b : a, ph = now.photo;
  scene.background = ph && ph.view && ph.tex ? ph.tex : now.tex; scene.backgroundIntensity = ph && ph.view ? .85 : 1;
  scene.environment = ph && ph.env ? ph.env : studioEnv; scene.environmentIntensity = ph ? ph.i : 1;
  const col = (x, y) => b ? new THREE.Color(y).lerp(new THREE.Color(x), p) : new THREE.Color(x);
  ground.material.color.copy(col(a.ground, b && b.ground));
  scene.fog = fog ? new THREE.Fog(col(a.fog, b && b.fog), near, far) : null;
  key.intensity = lerp(b ? b.sun : a.sun, a.sun, p); hemi.intensity = lerp(b ? b.amb : a.amb, a.amb, p);
  key.color.copy(col(a.sunCol ?? 0xfff3d6, b && (b.sunCol ?? 0xfff3d6)));
  rim.intensity = a.rimI ?? 1.3;
  rim.color.copy(col(a.rim, b && b.rim)); floorMat.opacity = .3;
  K.$('brand').style.color = a.ui === 'light' ? '#1b1a10' : '#fff';
  return a;
}
export {SKIES, ground};

// ------------------------------------------------------------------ the coin buddy
export const MOODS = ['happy', 'grin', 'smug', 'determined', 'bored', 'shocked', 'worried', 'sleepy', 'sad', 'wink'];
const faceTex = {};
function buddyFace(mood, blink, lx, ly, metal) {
  const k = [mood, blink, lx, ly, metal].join('|');
  if (faceTex[k]) return faceTex[k];
  const t = canvasTex(512, 512, g => {
    const silver = metal === 'silver';
    const gr = g.createRadialGradient(200, 170, 30, 256, 256, 300);
    gr.addColorStop(0, silver ? '#ffffff' : '#FFE07A'); gr.addColorStop(.6, silver ? '#E6EBF1' : '#F6C23E'); gr.addColorStop(1, silver ? '#C9D1DA' : '#E5A526');
    g.fillStyle = gr; g.fillRect(0, 0, 512, 512);
    g.strokeStyle = silver ? '#AEB8C4' : '#C98A1A'; g.lineWidth = 30; g.beginPath(); g.arc(256, 256, 236, 0, 7); g.stroke();
    const ink = '#1d1410';
    if (!['bored', 'sad'].includes(mood)) {
      g.fillStyle = 'rgba(255,105,120,.5)';
      for (const x of [146, 366]) { g.beginPath(); g.ellipse(x, 300, 34, 20, 0, 0, 7); g.fill(); }
    }
    const E = [192, 320], ey = 222, ox = lx * 12, oy = ly * 10;
    const eye = (x, rx, ry, pr = 15, lid = 0) => {
      g.fillStyle = '#fff'; g.strokeStyle = ink; g.lineWidth = 5;
      g.beginPath(); g.ellipse(x, ey, rx, ry, 0, 0, 7); g.fill(); g.stroke();
      g.fillStyle = ink; g.beginPath(); g.arc(x + ox, ey + oy + 4, pr, 0, 7); g.fill();
      g.fillStyle = '#fff'; g.beginPath(); g.arc(x + ox - pr * .35, ey + oy - pr * .2, pr * .38, 0, 7); g.fill();
      if (lid) { g.fillStyle = silver ? '#E2E8EE' : '#F6C23E'; g.fillRect(x - rx - 4, ey - ry - 4, rx * 2 + 8, (ry * 2 + 8) * lid);
        g.strokeStyle = ink; g.lineWidth = 7; g.beginPath(); g.moveTo(x - rx, ey - ry + (ry * 2 + 8) * lid - 4); g.lineTo(x + rx, ey - ry + (ry * 2 + 8) * lid - 4); g.stroke(); }
    };
    const brow = (x, tilt, y = ey - 62, len = 34) => { // tilt > 0: inner end lower (angry)
      const s = x < 256 ? 1 : -1; g.strokeStyle = ink; g.lineWidth = 12; g.lineCap = 'round';
      g.beginPath(); g.moveTo(x - len * s, y - tilt * 12); g.lineTo(x + len * s, y + tilt * 12); g.stroke();
    };
    const closed = (x, up) => { g.strokeStyle = ink; g.lineWidth = 11; g.lineCap = 'round'; g.beginPath();
      up ? g.arc(x, ey + 16, 26, Math.PI * 1.15, Math.PI * 1.85) : g.arc(x, ey - 10, 26, Math.PI * .15, Math.PI * .85); g.stroke(); };
    if (blink && !['sleepy', 'wink'].includes(mood)) E.forEach(x => closed(x, false));
    else if (mood === 'shocked') E.forEach(x => { eye(x, 40, 48, 11); brow(x, -1, ey - 78); });
    else if (mood === 'sleepy') E.forEach(x => closed(x, false));
    else if (mood === 'wink') { eye(E[0], 30, 38); closed(E[1], true); brow(E[0], -.3); }
    else if (mood === 'bored') E.forEach(x => { eye(x, 30, 32, 14, .5); });
    else if (mood === 'smug') E.forEach(x => { eye(x, 30, 34, 15, .38); brow(x, .2, ey - 56); });
    else if (mood === 'determined') E.forEach(x => { eye(x, 28, 32, 16, .25); brow(x, 1.3, ey - 48, 38); });
    else if (mood === 'worried') E.forEach(x => { eye(x, 32, 40, 14); brow(x, -1.2); });
    else if (mood === 'sad') E.forEach(x => { eye(x, 28, 34, 15, .3); brow(x, -1.1, ey - 50); });
    else E.forEach(x => { eye(x, 30, 38); brow(x, mood === 'grin' ? -.4 : 0, ey - 66, 28); });
    // mouth
    g.lineCap = 'round'; g.strokeStyle = ink; g.lineWidth = 12; const my = 330;
    if (mood === 'grin' || mood === 'wink') {
      g.fillStyle = '#4a130c'; g.beginPath(); g.moveTo(196, my); g.quadraticCurveTo(256, my + 8, 316, my);
      g.quadraticCurveTo(306, my + 78, 256, my + 80); g.quadraticCurveTo(206, my + 78, 196, my); g.fill();
      g.fillStyle = '#ff7b86'; g.beginPath(); g.ellipse(256, my + 56, 30, 16, 0, 0, 7); g.fill();
    } else if (mood === 'shocked') { g.fillStyle = '#4a130c'; g.beginPath(); g.ellipse(256, my + 30, 26, 34, 0, 0, 7); g.fill(); }
    else if (mood === 'sleepy') { g.fillStyle = '#4a130c'; g.beginPath(); g.ellipse(256, my + 22, 14, 16, 0, 0, 7); g.fill(); }
    else if (mood === 'bored' || mood === 'determined') { g.beginPath(); g.moveTo(222, my + 22); g.lineTo(290, my + 22); g.stroke(); }
    else if (mood === 'smug') { g.beginPath(); g.moveTo(210, my + 22); g.quadraticCurveTo(270, my + 42, 312, my + 6); g.stroke(); }
    else if (mood === 'worried') { g.beginPath(); g.moveTo(212, my + 30); g.quadraticCurveTo(234, my + 14, 256, my + 30); g.quadraticCurveTo(278, my + 46, 300, my + 30); g.stroke(); }
    else if (mood === 'sad') { g.beginPath(); g.arc(256, my + 62, 40, Math.PI * 1.2, Math.PI * 1.8); g.stroke(); }
    else { g.beginPath(); g.arc(256, my - 12, 52, Math.PI * .22, Math.PI * .78); g.stroke(); }
  });
  t.center.set(.5, .5); t.rotation = Math.PI / 2;
  return faceTex[k] = t;
}

/** A coin character in the hand-made RXT Reel style.
 *  new Buddy({metal: 'gold'|'silver', hat: 'beanie'|null, shades: false, coin: false, scale: 1})
 *  .set(mood, t, {look: [x, y]})   mood: happy grin smug determined bored shocked worried sleepy sad wink
 *  .pose(t, {bob, wave, cheer, walk, point, squash, lean, shades: 0..1 (drops the sunglasses on)})
 *  .g is the group to position; .top() is the world point above its head (for bubbles and tags). */
export class Buddy {
  constructor({metal = 'gold', hat = null, shades = false, coin = false, scale = 1, seed = 1} = {}) {
    this.metal = metal; this.seed = seed;
    const body = metal === 'silver' ? T.silver : T.gold, rimM = metal === 'silver' ? T.silverRim : T.goldRim;
    this.g = new THREE.Group(); this.root = new THREE.Group(); this.g.add(this.root);
    this.faceMat = new THREE.MeshStandardMaterial({roughness: .5, metalness: .05});
    const disc = new THREE.Mesh(new THREE.CylinderGeometry(1, 1, .34, 72), [rimM, this.faceMat, body]);
    disc.rotation.x = Math.PI / 2; this.root.add(disc);
    const bevel = new THREE.Mesh(new THREE.TorusGeometry(1, .1, 20, 72), rimM); bevel.position.z = .12; this.root.add(bevel);
    this.arms = [-1, 1].map(sd => {
      const p = new THREE.Group(); p.position.set(sd * .97, -.1, 0);
      const a = new THREE.Mesh(new THREE.CapsuleGeometry(.055, .5, 4, 8), T.ink); a.position.y = -.3; p.add(a);
      const h = new THREE.Mesh(new THREE.SphereGeometry(.15, 14, 10), T.glove); h.position.y = -.62; p.add(h);
      this.root.add(p); return p;
    });
    this.legs = [-1, 1].map(sd => {
      const p = new THREE.Group(); p.position.set(sd * .36, -.95, 0);
      const l = new THREE.Mesh(new THREE.CapsuleGeometry(.06, .34, 4, 8), T.ink); l.position.y = -.2; p.add(l);
      const f = new THREE.Mesh(new THREE.SphereGeometry(.16, 14, 8), T.ink); f.scale.set(1, .6, 1.5); f.position.set(0, -.44, .07); p.add(f);
      this.g.add(p); return p;
    });
    if (hat === 'beanie') {
      const b = new THREE.Group();
      const dome = new THREE.Mesh(L.layout(new THREE.SphereGeometry(.78, 40, 20, 0, Math.PI * 2, 0, Math.PI / 2), .5), T.red); b.add(dome);
      const cuff = new THREE.Mesh(L.layout(new THREE.CylinderGeometry(.82, .82, .26, 40), .5), T.red); cuff.position.y = .02; b.add(cuff);
      const pom = new THREE.Mesh(new THREE.IcosahedronGeometry(.2, 1), T.white); pom.position.y = .82; b.add(pom);
      b.position.set(0, .66, 0); b.scale.set(1, .85, .55); b.rotation.z = -.08; this.root.add(b); this.hat = b;
    }
    if (shades) {
      const s = new THREE.Group();
      for (const x of [-.36, .36]) { const l = new THREE.Mesh(new THREE.CylinderGeometry(.3, .3, .06, 6), T.lens); l.rotation.x = Math.PI / 2; l.rotation.y = Math.PI / 6; l.position.x = x; s.add(l); }
      const br = new THREE.Mesh(new THREE.BoxGeometry(.2, .05, .05), T.lens); s.add(br);
      s.position.set(0, .26, .24); this.root.add(s); this.shades = s;
    }
    if (coin) {
      const c = new THREE.Mesh(new THREE.CylinderGeometry(.26, .26, .06, 14), T.gold); c.rotation.x = Math.PI / 2;
      c.position.set(.12, -.72, .12); this.arms[1].add(c); this.held = c;
    }
    shadowed(this.g); this.g.scale.setScalar(scale); this.set('happy', 0);
  }
  set(mood, t = 0, {look = [0, 0]} = {}) {
    const ph = (t + this.seed * .77) % 3.3, blink = ph > 3.16;
    const q = v => Math.max(-1, Math.min(1, Math.round(v)));
    const tex = buddyFace(MOODS.includes(mood) ? mood : 'happy', blink, q(look[0]), q(look[1]), this.metal);
    if (this.faceMat.map !== tex) { this.faceMat.map = tex; this.faceMat.needsUpdate = true; }
    this.mood = mood; return this;
  }
  pose(t, {bob = 1, wave = 0, cheer = 0, walk = 0, point = 0, squash = 0, lean = 0, shades = 1, hold = 0} = {}) {
    const ph = t + this.seed;
    const hop = walk ? Math.abs(Math.sin(ph * 9)) * .18 * walk : Math.abs(Math.sin(ph * 3.6)) * .07 * bob;
    this.root.position.y = hop;
    const sq = squash || (walk ? 0 : Math.sin(ph * 7.2) * .025 * bob);
    this.root.scale.set(1 + sq * .6, 1 - sq, 1 + sq * .6);
    this.root.rotation.z = Math.sin(ph * 1.8) * .05 * bob + lean * .3 + (walk ? Math.sin(ph * 9) * .06 : 0);
    const sw = Math.sin(ph * 10) * .45;
    this.arms[0].rotation.z = -.2 - cheer * 2.6 + Math.sin(ph * 3) * .08 + (walk ? Math.sin(ph * 9) * .5 * walk : 0) - cheer * Math.sin(ph * 12) * .2;
    this.arms[1].rotation.z = .2 + cheer * 2.6 + wave * (2.2 + sw) + point * 1.4 + hold * .9 - Math.sin(ph * 3) * .08
      - (walk ? Math.sin(ph * 9) * .5 * walk : 0) + cheer * Math.sin(ph * 12) * .2;
    this.arms[1].rotation.x = -point * .5;
    this.legs.forEach((l, i) => { l.rotation.x = walk ? Math.sin(ph * 9 + i * Math.PI) * .6 * walk : 0; l.rotation.z = Math.sin(ph * 7 + i * 3) * .05 * bob; });
    if (this.shades) { const p = ease(shades); this.shades.position.y = .26 + (1 - p) * 2.4; this.shades.visible = shades > 0; this.shades.rotation.z = (1 - p) * .6; }
  }
  top(dy = 1.5) { return this.g.localToWorld(new THREE.Vector3(0, dy, 0)); }
}

// ------------------------------------------------------------------ low-poly coins, towers, confetti
const tCoinGeo = new THREE.CylinderGeometry(1, 1, .2, 48);
/** a single flat-shaded coin mesh */
export function tcoin(s = 1, metal = 'gold') {
  const m = new THREE.Mesh(tCoinGeo, metal === 'silver' ? [T.silverRim, T.silver, T.silver] : [T.goldRim, T.gold, T.gold]);
  m.scale.setScalar(s); m.castShadow = m.receiveShadow = true; return m;
}
/** A coin tower that grows: tower = new Tower({max: 400, r: .9, metal}); scene.add(tower.g);
 *  tower.at(level, t): level is a float coin count (the fraction is a coin dropping on top).
 *  Returns the y of the top (stand a Buddy there). */
export class Tower {
  constructor({max = 400, r = .9, h = .2, metal = 'gold', seed = 3} = {}) {
    const R = rng(seed); this.h = h; this.max = max;
    const mats = metal === 'silver' ? [T.silverRim, T.silver, T.silver] : [T.goldRim, T.gold, T.gold];
    this.mesh = new THREE.InstancedMesh(new THREE.CylinderGeometry(r, r, h * .92, 14), mats, max);
    this.mesh.castShadow = this.mesh.receiveShadow = true; this.mesh.frustumCulled = false;
    this.j = Array.from({length: max}, () => [(R() - .5) * .07 * r, (R() - .5) * .07 * r, R() * 6]);
    this.g = new THREE.Group(); this.g.add(this.mesh); this.dummy = new THREE.Object3D();
  }
  at(level) {
    level = Math.max(0, Math.min(this.max, level));
    const n = Math.floor(level), f = level - n, d = this.dummy;
    for (let i = 0; i < Math.min(this.max, n + 1); i++) {
      const [jx, jz, ry] = this.j[i];
      let y = this.h * (i + .5), rz = 0;
      if (i === n) { if (f <= 0) break; const p = f; y += (1 - p * p) * 3.5; rz = (1 - p) * 1.2; }
      d.position.set(jx, y, jz); d.rotation.set(0, ry, rz); d.updateMatrix(); this.mesh.setMatrixAt(i, d.matrix);
    }
    this.mesh.count = Math.min(this.max, f > 0 ? n + 1 : n); this.mesh.instanceMatrix.needsUpdate = true;
    return this.g.position.y + n * this.h * this.g.scale.y;
  }
}
/** Falling confetti of coins and green gems. c = new Confetti({n: 160}); scene.add(c.g);
 *  c.at(t, t0, {center: [x, y, z], spread: 7, height: 9}) rains from t0 (hidden before t0). */
export class Confetti {
  constructor({n = 160, seed = 5} = {}) {
    const R = rng(seed); this.n = n;
    this.coins = new THREE.InstancedMesh(new THREE.CylinderGeometry(.22, .22, .05, 10), [T.goldRim, T.gold, T.gold], n);
    this.gems = new THREE.InstancedMesh(new THREE.OctahedronGeometry(.2, 0), T.gem, n);
    for (const m of [this.coins, this.gems]) m.frustumCulled = false;
    this.p = Array.from({length: n * 2}, () => ({x: R() * 2 - 1, z: R() * 2 - 1, y: R(), v: 2.2 + R() * 2.5, s: .6 + R() * .8, w: R() * 9, a: R() * 6, wob: R() * 6}));
    this.g = new THREE.Group(); this.g.add(this.coins, this.gems); this.d = new THREE.Object3D();
  }
  at(t, t0, {center = [0, 0, 0], spread = 7, height = 10, depth = 3} = {}) {
    const on = t >= t0, dt = t - t0; this.g.visible = on; if (!on) return;
    [this.coins, this.gems].forEach((m, k) => {
      for (let i = 0; i < this.n; i++) {
        const q = this.p[i + k * this.n], d = this.d;
        const fall = (q.y * height + dt * q.v) % (height + 2);
        d.position.set(center[0] + q.x * spread + Math.sin(dt * 2 + q.wob) * .3, center[1] + height - fall + (dt < .5 ? (1 - dt * 2) * 2 : 0), center[2] + q.z * depth);
        d.rotation.set(q.a + dt * q.w, q.a * 2 + dt * q.w * .7, dt * 3); d.scale.setScalar(q.s * Math.min(1, dt * 4));
        d.updateMatrix(); m.setMatrixAt(i, d.matrix);
      }
      m.instanceMatrix.needsUpdate = true;
    });
  }
}
/** Slowly floating low-poly green gems that fill the background (the RXT look).
 *  gems = new Gems({n: 26, box: [[-12, 12], [-1, 22], [-22, -7]]}); scene.add(gems.g); gems.at(t). */
export class Gems {
  constructor({n = 26, box = [[-12, 12], [-1, 22], [-22, -7]], seed = 9, size = [.18, .5]} = {}) {
    const R = rng(seed);
    this.mesh = new THREE.InstancedMesh(new THREE.IcosahedronGeometry(1, 0), T.gem, n); this.mesh.frustumCulled = false;
    this.p = Array.from({length: n}, () => ({x: lerp(...box[0], R()), y: lerp(...box[1], R()), z: lerp(...box[2], R()), s: lerp(...size, R()), r: R() * 6, w: .2 + R() * .6}));
    this.g = new THREE.Group(); this.g.add(this.mesh); this.d = new THREE.Object3D(); this.n = n;
  }
  at(t, {drift = 1} = {}) {
    this.p.forEach((q, i) => { const d = this.d;
      d.position.set(q.x + Math.sin(t * .4 + q.r) * .4 * drift, q.y + Math.sin(t * .7 + q.r * 2) * .35 * drift, q.z);
      d.rotation.set(q.r + t * q.w, q.r + t * q.w * .8, 0); d.scale.setScalar(q.s); d.updateMatrix(); this.mesh.setMatrixAt(i, d.matrix); });
    this.mesh.instanceMatrix.needsUpdate = true;
  }
}
/** A spinning sunburst behind the action (hooks, VS screens, reveals).
 *  r = new Rays({color: '#ffffff', count: 18}); scene.add(r.g); r.at(t, opacity) and place r.g behind the subject. */
export class Rays {
  constructor({color = '#ffffff', count = 18, size = 60} = {}) {
    const tex = canvasTex(1024, 1024, g => { g.translate(512, 512); g.fillStyle = color;
      for (let i = 0; i < count; i++) { g.rotate(Math.PI * 2 / count); g.beginPath(); g.moveTo(0, 0); g.lineTo(-40, -720); g.lineTo(40, -720); g.closePath(); g.fill(); } });
    const grad = canvasTex(256, 256, g => { const r = g.createRadialGradient(128, 128, 0, 128, 128, 128); r.addColorStop(0, '#fff'); r.addColorStop(.25, '#fff'); r.addColorStop(1, '#000'); g.fillStyle = r; g.fillRect(0, 0, 256, 256); });
    this.mat = new THREE.MeshBasicMaterial({map: tex, alphaMap: grad, transparent: true, opacity: .15, depthWrite: false, fog: false});
    this.g = new THREE.Mesh(new THREE.PlaneGeometry(size, size), this.mat);
  }
  at(t, opacity = .15) { this.g.rotation.z = t * .25; this.mat.opacity = opacity; this.g.visible = opacity > 0; }
}

/** Coins (and gems) bursting out from a point and flying PAST the camera: the hook opener of the
 *  reference Reels. f = new FlyBy({n: 40}); scene.add(f.g); f.at(t, t0, {from: [x, y, z], to: cam.position}) */
export class FlyBy {
  constructor({n = 40, seed = 11, silver = .3} = {}) {
    const R = rng(seed); this.n = n;
    this.gold = new THREE.InstancedMesh(new THREE.CylinderGeometry(.5, .5, .1, 14), [T.goldRim, T.gold, T.gold], n);
    this.silver = new THREE.InstancedMesh(new THREE.CylinderGeometry(.5, .5, .1, 14), [T.silverRim, T.silver, T.silver], n);
    for (const m of [this.gold, this.silver]) { m.frustumCulled = false; m.castShadow = true; }
    this.p = Array.from({length: n}, () => ({dx: (R() - .5) * 2, dy: (R() - .5) * 2, delay: R() * .35, sp: .7 + R() * .6, w: 4 + R() * 10, a: R() * 6, s: .6 + R() * .9, ag: R() < silver}));
    this.g = new THREE.Group(); this.g.add(this.gold, this.silver); this.d = new THREE.Object3D();
  }
  at(t, t0, {from = [0, 2, -6], to = null, spread = 7, dur = 1.1} = {}) {
    const tgt = to || cam.position, dt = t - t0; this.g.visible = dt >= 0 && dt < dur + .4; if (!this.g.visible) return;
    let gi = 0, si = 0;
    for (const q of this.p) {
      const p = Math.min(1.2, Math.max(0, (dt - q.delay) / dur * q.sp)), d = this.d;
      const x = lerp(from[0], tgt.x + q.dx * spread, p), y = lerp(from[1], tgt.y + q.dy * spread * 1.4, p), z = lerp(from[2], tgt.z + 2, p);
      d.position.set(x, y, z); d.rotation.set(q.a + dt * q.w, q.a, dt * q.w * .5); d.scale.setScalar(p > 0 ? q.s : .001); d.updateMatrix();
      if (q.ag) this.silver.setMatrixAt(si++, d.matrix); else this.gold.setMatrixAt(gi++, d.matrix);
    }
    this.gold.count = gi; this.silver.count = si; this.gold.instanceMatrix.needsUpdate = this.silver.instanceMatrix.needsUpdate = true;
  }
}
/** A shockwave ring on the floor when something lands. r = new Shock(); scene.add(r.g); r.at(t, t0, [x, z]) */
export class Shock {
  constructor({color = 0xffffff} = {}) {
    this.mat = new THREE.MeshBasicMaterial({color, transparent: true, opacity: 0, depthWrite: false, side: THREE.DoubleSide});
    this.g = new THREE.Mesh(new THREE.RingGeometry(.86, 1, 48), this.mat); this.g.rotation.x = -Math.PI / 2; this.g.position.y = .03;
  }
  at(t, t0, [x, z] = [0, 0], {size = 3.5, dur = .5} = {}) {
    const p = (t - t0) / dur; this.g.visible = p >= 0 && p < 1; if (!this.g.visible) return;
    this.g.position.x = x; this.g.position.z = z; this.g.scale.setScalar(.3 + ease(p) * size); this.mat.opacity = .8 * (1 - p);
  }
}
/** Drop-and-land for a character or prop: returns {y, squash} for lt seconds since the drop
 *  started (falls from `height`, lands at `fall` s with a squash and a little bounce). */
export function land(lt, {height = 8, fall = .35} = {}) {
  if (lt < 0) return {y: height, squash: 0, landed: false};
  if (lt < fall) { const p = lt / fall; return {y: height * (1 - p * p), squash: -.12 * p, landed: false}; }
  const a = lt - fall; return {y: Math.abs(Math.sin(a * 9)) * .35 * Math.exp(-a * 6), squash: .3 * Math.exp(-a * 9) * Math.cos(a * 22), landed: true};
}

/** The opening hype kit: every "hit" (a slam, a landing, a reveal) gets a flash, a screen shake, a
 *  camera punch-in and a sound; coins burst past the lens from the first frame; rays spin behind.
 *  fx = new HookFX({hits: [0, .9, 1.8]}); call fx.at(t) every frame AFTER you aim the camera;
 *  add ...fx.events() to your events. Hits can be anywhere (use it again for the payoff).
 *  Harish (2026-12-02): the intro was "too flashy and fast to understand", so hits are softer by
 *  default (a light flash, a small shake, a gentle punch-in, fewer coins past the lens) and spaced
 *  ~0.9 s apart so the hook text stays readable. Only the first hit flashes (flashAll: true flashes
 *  every hit, e.g. for the payoff). Raise flash/shake only for the big payoff. */
export class HookFX {
  constructor({hits = [0, .9, 1.8], burst = true, rays = true, punch = 4, flash = .25, shake = .4, coins = 22, flashAll = false} = {}) {
    this.hits = hits; this.punch = punch; this.fl = flash; this.sh = shake; this.flashAll = flashAll;
    if (burst) { this.fly = new FlyBy({n: coins}); scene.add(this.fly.g); }
    if (rays) { this.rays = new Rays({color: '#fff6c8'}); scene.add(this.rays.g); }
  }
  at(t, {from = [0, 3, -10], raysAt = [0, 3, -9], raysUntil = 2.2} = {}) {
    if (this.fly) this.fly.at(t, this.hits[0] - .25, {from});
    let p = 0;
    for (const [i, h] of this.hits.entries()) { const d = t - h; if (d >= 0 && d < .6) {
      if (i === 0 || this.flashAll) K.flash(this.fl * Math.max(0, 1 - d / .12)); K.shake(this.sh * Math.max(0, 1 - d / .3)); p = Math.max(p, Math.exp(-d * 7)); } }
    cam.fov -= p * this.punch; cam.updateProjectionMatrix();
    if (this.rays) { this.rays.g.position.set(...raysAt); this.rays.g.lookAt(cam.position); this.rays.at(t * 3, t < raysUntil ? .14 * (1 + p) : 0); }
    return p;
  }
  events() {
    return this.hits.flatMap((h, i) => [{t: Math.max(0, h - .08), kind: 'whoosh', gain: .5}, {t: h, kind: i ? 'impact' : 'boom'}]);
  }
}

// ------------------------------------------------------------------ the town and its people
/** A low-poly town street: two rows of houses with lit windows, a road with a centre line, a moon
 *  and stars. town = new Town({houses: 9, seed}); scene.add(town.g); town.at(t, {lights: 0..1, party: 0..1})
 *  (party makes the windows flash colours). Houses sit at z = -5 (front) and -11 (back), x from -14 to 14. */
export class Town {
  constructor({houses = 9, seed = 4, moon = true} = {}) {
    const R = rng(seed); this.g = new THREE.Group(); this.windows = [];
    const walls = [0x4f7fae, 0x6d69ad, 0x4f9a8c, 0x8470b8, 0xb5705f, 0xb9944f].map((c, i) => L.surface(['beige_wall_001', 'painted_brick', 'painted_plaster_wall'][i % 3], {size: 2.6, tint: c}));
    const roofs = [0x7a3b34, 0x4a4468, 0x35595a].map(c => L.surface('clay_roof_tiles_02', {size: 1.7, tint: c, bump: 2}));
    const trim = L.surface('oak_veneer_01', {size: 1.4, tint: 0xe9dcc0}), wood = L.surface('dark_wood', {size: 1.2});
    const winOn = () => new THREE.MeshStandardMaterial({color: 0xffe6a0, emissive: 0xffd36b, emissiveIntensity: 1, flatShading: true});
    for (const [zRow, sc] of [[-5, 1], [-11, 1.25]]) {
      for (let i = 0; i < houses; i++) {
        const w = 2.4 + R() * 1.4, hgt = (2.6 + R() * 3) * sc, x = -14 + i * (28 / (houses - 1)) + (R() - .5) * 1.2 + (zRow === -11 ? 1.4 : 0);
        const h = new THREE.Group(); h.position.set(x, 0, zRow + (R() - .5));
        L.box(h, [w, hgt, 2.4], [0, 0, 0], walls[Math.floor(R() * walls.length)], 0, .04); L.box(h, [w + .12, .34, 2.5], [0, 0, 0], L.surface('stone_block_wall', {size: 1.4})); L.box(h, [w + .2, .12, 2.6], [0, hgt - .06, 0], trim);
        if (w > 2.9) { L.box(h, [.4, 1.2, .4], [w * .28, hgt + .5, -.3], L.surface('red_brick_03', {size: 1.3})); }
        const roof = new THREE.Mesh(L.layout(new THREE.ConeGeometry(w * .82, 1.5 * sc, 4), 1.7), roofs[Math.floor(R() * roofs.length)]);
        roof.rotation.y = Math.PI / 4; roof.position.y = hgt + .74 * sc; roof.scale.z = .7; h.add(roof);
        const cols = w > 3 ? 2 : 1, rows = Math.max(1, Math.floor(hgt / 1.6));
        for (let r = 0; r < rows; r++) for (let c = 0; c < cols; c++) {
          const m = winOn(); const win = new THREE.Mesh(new THREE.PlaneGeometry(.62, .72), m);
          const wx = cols === 1 ? 0 : (c - .5) * w * .45, wy = 1.1 + r * 1.5; win.position.set(wx, wy, 1.225); h.add(win);
          for (const d of [-.35, .35]) L.box(h, [.08, .86, .1], [wx + d, wy - .43, 1.23], trim); L.box(h, [.9, .08, .16], [wx, wy - .46, 1.26], trim); L.box(h, [.9, .1, .14], [wx, wy + .36, 1.25], trim); L.box(h, [.04, .72, .05], [wx, wy - .36, 1.24], trim); L.box(h, [.62, .04, .05], [wx, wy, 1.24], trim);
          for (const d of [-.56, .56]) L.box(h, [.3, .8, .05], [wx + d, wy - .4, 1.23], wood);
          this.windows.push({m, on: R() > .3, hue: R()});
        }
        shadowed(h); this.g.add(h);
      }
    }
    L.ground(this.g, [120, 60], [0, 27], L.surface('cobblestone_floor_08', {size: 3.4, tint: 0x6f6d85, wet: .7, bump: 1.6}), .005);
    for (let i = -14; i <= 14; i += 4.7) if (Math.abs(i) > 3) { L.prop(this.g, 'street_lamp_01', [i, 0, -2.6], {h: 4.6}); const q = new THREE.Mesh(new THREE.SphereGeometry(.17, 12, 8), L.glow(0xffd89a, 4)); q.position.set(i, 4.4, -2.6); this.g.add(q); }
    L.row(this.g, ['planter_box_01', 'wooden_barrels_01', 'painted_wooden_bench', 'potted_plant_02', 'wooden_crate_01'], [-14, 0, -3.2], 28, {max: 1.3, seed, gap: 1.8});
    const line = new THREE.Mesh(new THREE.PlaneGeometry(120, .12), new THREE.MeshBasicMaterial({color: 0xf2c94c})); line.rotation.x = -Math.PI / 2; line.position.set(0, .01, 3.6); this.g.add(line);
    if (moon) {
      this.moon = new THREE.Mesh(new THREE.IcosahedronGeometry(1.6, 1), new THREE.MeshBasicMaterial({color: 0xf4f1e4, fog: false})); this.moon.position.set(5, 17, -30); this.g.add(this.moon);
      const pts = []; for (let i = 0; i < 260; i++) pts.push((R() - .5) * 90, 8 + R() * 40, -34 - R() * 10);
      const sg = new THREE.BufferGeometry(); sg.setAttribute('position', new THREE.Float32BufferAttribute(pts, 3));
      this.stars = new THREE.Points(sg, new THREE.PointsMaterial({color: 0xffffff, size: .16, fog: false, transparent: true, opacity: .9})); this.g.add(this.stars);
    }
  }
  at(t, {lights = 1, party = 0, stars = 1} = {}) {
    const pc = new THREE.Color();
    this.windows.forEach((w, i) => {
      const on = w.on ? lights : lights * .15;
      if (party > 0) { pc.setHSL((w.hue + t * .6 + i * .07) % 1, .9, .62); w.m.emissive.copy(new THREE.Color(0xffd36b).lerp(pc, party)); }
      else w.m.emissive.setHex(0xffd36b);
      w.m.emissiveIntensity = on * (party ? .8 + .6 * Math.max(0, Math.sin(t * 8 + i)) : 1); w.m.color.setHex(on > .3 ? 0xffe6a0 : 0x223044);
    });
    if (this.stars) { this.stars.material.opacity = .9 * stars; this.stars.visible = stars > 0; }
    if (this.moon) this.moon.visible = stars > 0;
  }
}
const SKIN = [0x8d5a3b, 0xc68642, 0xe0ac69, 0x6b4226, 0xf1c27d], SHIRT = [0xff5d8f, 0x4fd1c5, 0x8b5cf6, 0xffb020, 0x3b82f6, 0xef4444, 0x22c55e];
/** A blocky partygoer. p = new Person({seed}); p.g.position.set(x, 0, z); p.at(t, {dance: 0..1, walk: 0..1, look: 0}). */
export class Person {
  constructor({seed = 1, scale = 1} = {}) {
    const R = rng(seed * 31 + 7); this.ph = R() * 6;
    const skin = std(SKIN[Math.floor(R() * SKIN.length)]), shirt = std(SHIRT[Math.floor(R() * SHIRT.length)]), pants = std([0x1f2a44, 0x2b2b2b, 0x3b3f6b][Math.floor(R() * 3)]), hair = std(0x1b1410);
    this.g = new THREE.Group(); this.body = new THREE.Group(); this.g.add(this.body);
    const box = (w, h, d, m, x, y, z) => { const b = new THREE.Mesh(new THREE.BoxGeometry(w, h, d), m); b.position.set(x, y, z); return b; };
    this.legs = [-1, 1].map(s => { const p = new THREE.Group(); p.position.set(s * .17, .9, 0); p.add(box(.26, .9, .3, pants, 0, -.45, 0)); this.body.add(p); return p; });
    this.body.add(box(.72, .85, .4, shirt, 0, 1.32, 0));
    this.head = new THREE.Group(); this.head.position.y = 1.75; this.body.add(this.head);
    this.head.add(box(.52, .52, .48, skin, 0, .28, 0)); this.head.add(box(.56, .16, .52, hair, 0, .6, 0));
    this.arms = [-1, 1].map(s => { const p = new THREE.Group(); p.position.set(s * .46, 1.68, 0); p.add(box(.2, .75, .24, shirt, 0, -.34, 0)); p.add(box(.18, .18, .2, skin, 0, -.78, 0)); this.body.add(p); return p; });
    shadowed(this.g); this.g.scale.setScalar(scale * (.9 + R() * .2));
  }
  at(t, {dance = 0, walk = 0, look = 0} = {}) {
    const ph = t + this.ph;
    this.body.position.y = dance * Math.abs(Math.sin(ph * 7)) * .25 + walk * Math.abs(Math.sin(ph * 8)) * .08;
    this.arms.forEach((a, i) => { const s = i ? 1 : -1;
      a.rotation.z = s * (.15 + dance * (2.4 + Math.sin(ph * 7 + i * 1.6) * .6));
      a.rotation.x = walk * Math.sin(ph * 8 + i * Math.PI) * .7; });
    this.legs.forEach((l, i) => l.rotation.x = walk * Math.sin(ph * 8 + i * Math.PI) * .6);
    this.body.rotation.y = look + dance * Math.sin(ph * 3.5) * .4; this.head.rotation.z = dance * Math.sin(ph * 7) * .15;
  }
}

// ------------------------------------------------------------------ camera helpers
/** place the camera: from [x, y, z] looking at [x, y, z], optional fov */
export function aim(from, at, fov) { cam.position.set(...from); cam.lookAt(...at); if (fov) cam.fov = fov; }
/** Whip-pan cut. Call every frame with the list of cut times. Around each cut (+-dur) it blurs the
 *  frame sideways and returns a camera x offset (add it to the camera position) for a fast swipe. */
export function whipCuts(t, cuts, {dur = .14, dist = 6} = {}) {
  let off = 0, blur = 0;
  for (const c of cuts) { const d = t - c; if (Math.abs(d) < dur) { const p = d / dur; off = (d < 0 ? (1 + p) : (p - 1)) * -dist * Math.sign(d || 1) * (d < 0 ? -1 : 1); blur = (1 - Math.abs(p)) * 26; } }
  stage.style.filter = blur > .5 ? `blur(${blur.toFixed(1)}px)` : '';
  return off;
}

// ------------------------------------------------------------------ HUD (HTML over the 3D)
const css = document.createElement('style');
css.textContent = `
.wh{position:absolute;inset:0;pointer-events:none;color:#fff}
.wh .cnt{position:absolute;left:60px;right:60px;text-align:center;transform-origin:50% 50%}
.wh .cnt .l{font:800 34px 'Inter';letter-spacing:5px;color:#d9f7e8;text-transform:uppercase}
.wh .cnt .v{font:900 104px/1.05 'Inter';letter-spacing:-2px;color:#FFC83D;text-shadow:0 6px 0 rgba(0,0,0,.18),0 10px 40px rgba(0,0,0,.35)}
.wh .cnt .s{font:600 32px 'Inter';color:#e6f4ec;opacity:.9}
.wh .pl{display:inline-block;margin-top:12px;font:900 26px 'Inter';letter-spacing:2px;padding:8px 20px;border-radius:30px;background:#FFC83D;color:#1b1406;text-transform:uppercase}
.wh .duo{position:absolute;left:60px;right:60px;display:flex;justify-content:space-between;text-align:center}
.wh .duo>div{width:46%}
.wh .duo .n{font:800 34px 'Inter';letter-spacing:4px;text-transform:uppercase;color:#fff}
.wh .duo .v{font:900 84px/1.05 'Inter';letter-spacing:-2px;color:#FFC83D;text-shadow:0 8px 30px rgba(0,0,0,.35)}
.wh .duo .s{font:600 26px 'Inter';opacity:.85}
.wh .cap2{position:absolute;left:70px;right:70px;text-align:center;font:900 70px/1.12 'Inter';letter-spacing:-1px;
  text-shadow:0 0 2px #000,0 4px 0 rgba(0,0,0,.55),0 8px 30px rgba(0,0,0,.45);-webkit-text-stroke:2px rgba(0,0,0,.35)}
.wh .cap2 .w{display:inline-block;white-space:pre}
.wh .cap2 .hl{color:#FFC83D} .wh .cap2 .hr{color:#FF5A5A} .wh .cap2 .hg{color:#5CFFB0}
.wh .bub{position:absolute;transform:translate(-50%,-100%);background:#fff;color:#111;font:800 46px/1.2 'Inter';padding:18px 30px;border-radius:30px;white-space:nowrap;box-shadow:0 12px 30px rgba(0,0,0,.3)}
.wh .bub:after{content:'';position:absolute;left:50%;bottom:-18px;margin-left:-14px;border:14px solid transparent;border-top:18px solid #fff;border-bottom:0}
.wh .tag{position:absolute;transform:translate(-50%,-50%);font:900 34px 'Inter';letter-spacing:1px;padding:10px 20px;border-radius:10px;background:#FF4D4D;color:#fff;white-space:nowrap;box-shadow:0 10px 24px rgba(0,0,0,.3);text-transform:uppercase}
.wh .slam{position:absolute;left:40px;right:40px;text-align:center;font:400 170px/1 'Archivo Black';letter-spacing:-3px;color:#FFC83D;text-shadow:0 10px 0 rgba(0,0,0,.2),0 20px 60px rgba(0,0,0,.4)}
.wh .slam .g{position:absolute;inset:0;opacity:.25}
.wh .slam small{display:block;font:900 54px 'Inter';letter-spacing:-1px;color:#fff;margin-top:14px}
.wh .vhs{position:absolute;inset:0;background:repeating-linear-gradient(0deg,rgba(255,255,255,.0) 0 22px,rgba(255,255,255,.12) 22px 26px);mix-blend-mode:screen}
.wh .vhs i{position:absolute;left:0;right:0;height:14px;background:rgba(255,255,255,.55);filter:blur(2px)}
.wh .rw{position:absolute;left:0;right:0;top:230px;text-align:center;font:900 64px 'Inter';letter-spacing:2px;text-shadow:0 0 18px rgba(120,160,255,.9)}
.wh .cd{position:absolute;left:0;right:0;top:560px;text-align:center;font:400 300px/1 'Archivo Black';color:#fff;text-shadow:0 20px 60px rgba(0,0,0,.4)}
.wh .vsb{position:absolute;width:130px;height:130px;margin:-65px 0 0 -65px;border-radius:50%;background:#E5463E;color:#fff;font:400 58px 'Archivo Black';display:flex;align-items:center;justify-content:center;border:7px solid #fff;box-shadow:0 10px 40px rgba(0,0,0,.35)}
.wh .zz{position:absolute;font:900 46px 'Inter';color:#fff;text-shadow:0 4px 14px rgba(0,0,0,.4)}
.wh .disc{position:absolute;left:80px;right:80px;top:1470px;text-align:center;font:500 24px/1.3 'Inter';opacity:.75}
.wh.light{color:#1b1406} .wh.light .cnt .l,.wh.light .cnt .s{color:#2b2a12} .wh.light .cap2{color:#fff}
`;
document.head.appendChild(css);

const hl = (text, marks = {}) => String(text).split(/\s+/).filter(Boolean).map(w => {
  const bare = w.toLowerCase().replace(/[^\p{L}\p{N}₹%]/gu, '');
  const cls = Object.entries(marks).find(([, ws]) => ws.some(x => x.toLowerCase().replace(/[^\p{L}\p{N}₹%]/gu, '') === bare));
  return `<span class="w${cls ? ' ' + cls[0] : ''}">${esc(w)}</span>`;
}).join(' ');
const pinXY = v => { const p = v.clone().project(cam); return [(p.x + 1) / 2 * 1080, (1 - p.y) / 2 * 1920]; };

/** The HUD layer. h = hud(); then build pieces with its methods. Each piece has .at(...) to call per
 *  frame, and is hidden unless .at shows it. */
export function hud(theme = 'dark') {
  const root = el('div', 'wh' + (theme === 'light' ? ' light' : ''), ui);
  return {
    root,
    /** big live counter at the top: c.at(lt, {label, value, sub, pill, pop}) ; lt < 0 hides it */
    counter({top = 230} = {}) {
      const b = el('div', 'cnt', root); b.style.top = top + 'px';
      const l = el('div', 'l', b), v = el('div', 'v', b), s = el('div', 's', b), p = el('div', 'pl', b);
      let last = '';
      return {el: b, at(lt, {label = '', value = '', sub = '', pill = '', pop = 0} = {}) {
        b.style.display = lt < 0 ? 'none' : ''; if (lt < 0) return;
        l.textContent = label; v.textContent = value; s.textContent = sub; p.textContent = pill; p.style.display = pill ? '' : 'none';
        const k = spring(lt, {damping: 12, stiffness: 220});
        b.style.opacity = Math.min(1, lt * 6); b.style.transform = `scale(${(.7 + .3 * k) * (1 + pop * .12)})`;
      }};
    },
    /** two counters side by side (rivals): d.at(lt, [{name, value, sub, pill, pillColor}, {...}], {label}) */
    duo({top = 220} = {}) {
      const lab = el('div', 'cnt', root); lab.style.top = (top - 4) + 'px'; const ll = el('div', 'l', lab);
      const b = el('div', 'duo', root); b.style.top = (top + 48) + 'px';
      const cols = [0, 1].map(() => { const c = el('div', '', b); return {n: el('div', 'n', c), v: el('div', 'v', c), s: el('div', 's', c), p: el('div', 'pl', c)}; });
      return {at(lt, sides = [], {label = ''} = {}) {
        const on = lt >= 0; b.style.display = lab.style.display = on ? '' : 'none'; if (!on) return;
        ll.textContent = label; const k = spring(lt, {damping: 12, stiffness: 220});
        b.style.opacity = lab.style.opacity = Math.min(1, lt * 6); b.style.transform = `scale(${.8 + .2 * k})`;
        sides.forEach((sd, i) => { const c = cols[i]; c.n.textContent = sd.name || ''; c.v.textContent = sd.value || ''; c.s.textContent = sd.sub || '';
          c.p.textContent = sd.pill || ''; c.p.style.display = sd.pill ? '' : 'none'; c.p.style.background = sd.pillColor || '#FFC83D';
          c.p.style.color = sd.pillColor && sd.pillColor !== '#FFC83D' ? '#fff' : '#1b1406'; c.v.style.color = sd.color || '#FFC83D'; });
      }};
    },
    /** bottom captions on a timeline: cap.at(t) with lines [[start, end, text, {hl: [...words], red: [...], green: [...]}], ...]
     *  Words spring in one by one. Keep each line short (2-7 words). */
    captions(lines, {top = 1300} = {}) {
      const b = el('div', 'cap2', root); b.style.top = top + 'px'; let cur = -1;
      return {at(t) {
        const i = lines.findIndex(([a, z]) => t >= a && t < z);
        if (i !== cur) { cur = i; if (i >= 0) { const [, , txt, m = {}] = lines[i]; b.innerHTML = hl(txt, {hl: m.hl || [], hr: m.red || [], hg: m.green || []}); } else b.innerHTML = ''; }
        if (i < 0) return; const lt = t - lines[i][0], end = lines[i][1] - t;
        b.querySelectorAll('.w').forEach((w, k) => { const p = spring(lt - k * .05, {damping: 13, stiffness: 260});
          w.style.opacity = Math.min(1, Math.max(0, (lt - k * .05) * 8)) * Math.min(1, end * 8);
          w.style.transform = `translateY(${(1 - p) * 30}px) scale(${.5 + .5 * p})`; });
      }};
    },
    /** speech bubble pinned over a 3D point: b.at(lt, text, worldVec3) ; lt < 0 hides */
    bubble() { const b = el('div', 'bub', root); return {at(lt, text, v) {
      b.style.display = lt < 0 ? 'none' : ''; if (lt < 0) return; b.textContent = text; const [x, y] = pinXY(v);
      const k = spring(lt, {damping: 10, stiffness: 260}); b.style.left = x + 'px'; b.style.top = y + 'px';
      b.style.transform = `translate(-50%,-100%) scale(${k})`; b.style.transformOrigin = '50% 100%'; }}; },
    /** tilted label pinned to a 3D point (e.g. "EMI OVERDUE"): g.at(lt, text, worldVec3, {bg, rot}) */
    tag() { const b = el('div', 'tag', root); return {at(lt, text, v, {bg = '#FF4D4D', color = '#fff', rot = -8, size = 34} = {}) {
      b.style.fontSize = size + 'px';
      b.style.display = lt < 0 ? 'none' : ''; if (lt < 0) return; b.textContent = text; b.style.background = bg; b.style.color = color;
      const [x, y] = pinXY(v); const k = spring(lt, {damping: 9, stiffness: 300});
      b.style.left = x + 'px'; b.style.top = y + 'px'; b.style.transform = `translate(-50%,-50%) rotate(${rot}deg) scale(${k})`; }}; },
    /** big text that slams in from huge with motion ghosts. s.at(lt, html) ; call kit.shake on the impact frame yourself */
    slam({top = 380, size = 170, color = '#FFC83D'} = {}) {
      const b = el('div', 'slam', root); b.style.top = top + 'px'; b.style.fontSize = size + 'px'; b.style.color = color;
      return {el: b, at(lt, html, {out = 99} = {}) {
        b.style.display = lt < 0 || lt > out ? 'none' : ''; if (lt < 0 || lt > out) return;
        const p = Math.min(1, lt / .2), sc = lt < .2 ? 2 - p * p : 1 + (1 - spring(lt - .2, {damping: 10, stiffness: 260})) * .1;
        b.innerHTML = html + (lt < .25 ? `<div class="g" style="transform:scale(${1 + (.25 - lt) * 1.6})">${html}</div>` : '');
        b.style.opacity = Math.min(1, lt * 10) * Math.min(1, (out - lt) * 6); b.style.transform = `scale(${sc})`;
      }};
    },
    /** VHS rewind overlay with a label ("◀◀ 10 YEARS AGO"): r.at(p) p = 0..1 strength ; 0 hides */
    rewind(label = '◀◀ 10 YEARS AGO') {
      const v = el('div', 'vhs', root), l = el('div', 'rw', root, esc(label)); const bars = [0, 1, 2].map(() => el('i', '', v));
      return {at(p, t = 0) { const on = p > 0; v.style.display = l.style.display = on ? '' : 'none'; if (!on) return;
        v.style.opacity = p; l.style.opacity = Math.min(1, p * 1.4); l.style.transform = `translateX(${Math.sin(t * 60) * 4 * p}px)`;
        bars.forEach((b, i) => b.style.top = ((t * (900 + i * 400) + i * 600) % 1920) + 'px'); }};
    },
    /** 3, 2, 1, GO! countdown: c.at(lt) one number per `step` seconds; returns the index showing (0..3) or -1 */
    countdown({step = .55, top = 560} = {}) {
      const b = el('div', 'cd', root); b.style.top = top + 'px';
      return {at(lt) { const i = Math.floor(lt / step); if (lt < 0 || i > 3) { b.style.display = 'none'; return -1; }
        b.style.display = ''; b.textContent = ['3', '2', '1', 'GO!'][i]; const p = (lt - i * step) / step;
        b.style.transform = `scale(${1.6 - .6 * spring(p * step, {damping: 10, stiffness: 400})})`; b.style.opacity = 1 - Math.max(0, p - .75) * 4;
        b.style.color = i === 3 ? '#5CFFB0' : '#fff'; return i; }};
    },
    /** round VS badge pinned to a 3D point: v.at(lt, worldVec3) */
    vs() { const b = el('div', 'vsb', root, 'VS'); return {at(lt, v) { b.style.display = lt < 0 ? 'none' : ''; if (lt < 0) return;
      const [x, y] = pinXY(v); b.style.left = x + 'px'; b.style.top = y + 'px'; b.style.transform = `scale(${spring(lt, {damping: 8, stiffness: 320})}) rotate(${Math.sin(lt * 3) * 6}deg)`; }}; },
    /** floating "z Z z" over a sleeping character: z.at(t, on, worldVec3) */
    zzz() { const b = el('div', 'zz', root); return {at(t, on, v) { b.style.display = on ? '' : 'none'; if (!on) return; const [x, y] = pinXY(v);
      b.innerHTML = ['z', 'Z', 'z'].map((c, i) => `<span style="display:inline-block;transform:translateY(${-((t * 40 + i * 25) % 70)}px);opacity:${1 - ((t * 40 + i * 25) % 70) / 90}">${c}</span>`).join(' ');
      b.style.left = x + 'px'; b.style.top = y + 'px'; }}; },
    /** small disclaimer line near the bottom of the safe zone */
    disclaimer(text, {top = 1470} = {}) { const b = el('div', 'disc', root, esc(text)); b.style.top = top + 'px'; return {at(on) { b.style.display = on ? '' : 'none'; }}; },
    show(on) { root.style.display = on ? '' : 'none'; },
  };
}
