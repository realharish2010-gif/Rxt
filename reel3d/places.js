// Ready-made places for the web 3D Reels, in the toon world's look (flat-shaded, bright, low-poly).
// Each builder fills a group (usually D.place(...) from cine.js) and returns {stage, sky}: where the
// buddy stands and the sky preset that suits it. They are starting points: dress each one for the
// story (move props, add your own meshes), and build others the same way. The buddy is ~2.5 tall.
// `stage` is the floor point where the hero stands: a world.Buddy's centre goes 1.45 above it
// (b.g.position.set(x, y + 1.45, z)). An interior sets g.userData.bounds = [[x0, y0, z0], [x1, y1, z1]]: cine.js keeps the camera inside
// it (and widens the lens instead of backing through a wall). Do the same for your own interiors.
//   const P = await import('/reel3d/places.js');
//   const home = D.place('home', {sky: 'night'}); P.bedroom(home, {seed: 3});
import * as K from './kit.js';
const {THREE} = K;

const std = (c, o = {}) => new THREE.MeshStandardMaterial(Object.assign({color: c, roughness: .7, metalness: .05, flatShading: true}, o));
const glow = (c, i = 1.5) => new THREE.MeshStandardMaterial({color: c, emissive: c, emissiveIntensity: i, flatShading: true});
function rng(s) { s = (s >>> 0) || 1; return () => ((s = (s * 16807) % 2147483647) - 1) / 2147483646; }
function box(g, [w, h, d], [x, y, z], m, ry = 0) {
  const o = new THREE.Mesh(new THREE.BoxGeometry(w, h, d), m); o.position.set(x, y + h / 2, z); o.rotation.y = ry;
  o.castShadow = o.receiveShadow = true; g.add(o); return o;
}
function cyl(g, r, h, [x, y, z], m, seg = 10, r2 = null) {
  const o = new THREE.Mesh(new THREE.CylinderGeometry(r2 ?? r, r, h, seg), m); o.position.set(x, y + h / 2, z);
  o.castShadow = o.receiveShadow = true; g.add(o); return o;
}
function light(g, c, i, [x, y, z], dist = 14) { const l = new THREE.PointLight(c, i, dist, 2); l.position.set(x, y, z); g.add(l); return l; }

/** A cosy bedroom at night: bed, desk with a glowing laptop, lamp, shelf, poster frames, rug, window. */
export function bedroom(g, {seed = 1, wall = 0x6d6fb8, floor = 0xb9875a} = {}) {
  const r = rng(seed);
  box(g, [14, .1, 12], [0, -.105, -2], std(floor));
  box(g, [14, 7, .3], [0, 0, -8], std(wall)); box(g, [.3, 7, 12], [-7, 0, -2], std(wall)); box(g, [.3, 7, 12], [7, 0, -2], std(wall));
  box(g, [3.2, .1, 2.2], [-4.2, 4.2, -7.8], glow(0x2b3f8f, .6));                       // window: night sky
  for (let i = 0; i < 9; i++) box(g, [.08, .08, .02], [-5.6 + r() * 2.8, 3.4 + r() * 1.6, -7.7], glow(0xfff1b0, 2));
  box(g, [4.6, 1, 3], [4.2, 0, -5.8], std(0x4a5aa8)); box(g, [4.6, .5, 3], [4.2, 1, -5.8], std(0xf3efe6));   // bed
  box(g, [1.4, .4, .9], [3, 1.5, -6.6], std(0xffffff));
  box(g, [3.2, .15, 1.4], [-3.6, 1.9, -6.8], std(0x8a5a3a));                            // desk
  for (const x of [-5, -2.2]) box(g, [.15, 1.9, 1.3], [x, 0, -6.8], std(0x6e452c));
  box(g, [1.3, .06, .9], [-3.4, 2.05, -6.7], std(0x2b2b33)); box(g, [1.3, .9, .06], [-3.4, 2.1, -7.15], glow(0x9fd6ff, 1.2));   // laptop
  cyl(g, .3, .1, [-4.8, 2.05, -7], std(0x333333)); cyl(g, .05, 1, [-4.8, 2.1, -7], std(0x333333));
  cyl(g, .25, .4, [-4.8, 3.0, -7], glow(0xffd28a, 1.6), 8, .45);
  light(g, 0xffc98a, 14, [-4.6, 3, -6.4]); light(g, 0x9fd6ff, 6, [-3.4, 2.6, -6.2], 8);
  box(g, [2.6, .1, .7], [5, 4, -7.7], std(0x8a5a3a));                                    // shelf + books
  for (let i = 0; i < 7; i++) box(g, [.25, .6 + r() * .3, .5], [4 + i * .3, 4.1, -7.7], std([0xe5463e, 0x2bd97f, 0xf2b532, 0x3a7bd5][i % 4]));
  for (let i = 0; i < 3; i++) box(g, [1.2, 1.5, .05], [-1.2 + i * 1.6, 3.6 + (i % 2) * .3, -7.8], std([0xf2b532, 0xe5463e, 0x2bd97f][i]));
  cyl(g, 2.4, .04, [0, 0, -2.5], std(0xc44b5a), 24);                                    // rug
  g.userData.bounds = [[-6.7, .3, -7.7], [6.7, 6.6, 9]];   // the camera stays inside (cine.js)
  return {stage: [0, 0, -2.5], sky: 'night', bounds: [[-6.7, .3, -7.7], [6.7, 6.6, 9]]};
}

/** An open office: desks in rows with monitors, chairs, a water cooler, plants, ceiling lights. */
export function office(g, {seed = 2, wall = 0xd9dfe6, floor = 0x8e98a6} = {}) {
  const r = rng(seed);
  box(g, [30, .1, 24], [0, -.105, -6], std(floor));
  box(g, [30, 8, .3], [0, 0, -18], std(wall)); box(g, [.3, 8, 24], [-15, 0, -6], std(wall));
  for (let i = 0; i < 6; i++) box(g, [3.4, 3.2, .1], [-12 + i * 4.6, 3, -17.8], glow(0xcfe6ff, .9));     // windows
  for (let row = 0; row < 3; row++) for (let k = 0; k < 4; k++) {
    const x = -9 + k * 5.4, z = -5 - row * 4.2;
    box(g, [3.6, .12, 1.6], [x, 1.9, z], std(0xf1ede4));
    for (const dx of [-1.6, 1.6]) box(g, [.1, 1.9, 1.5], [x + dx, 0, z], std(0x9aa3ad));
    box(g, [1.2, .8, .08], [x, 2.05, z - .5], std(0x222630)); box(g, [1.1, .7, .02], [x, 2.1, z - .45], glow(0x7fd4ff, .8));
    box(g, [.9, 1.3, .9], [x, 0, z + 1.4], std([0x2b2f3a, 0x3a7bd5, 0xe5463e][(row + k) % 3]));
    if (r() < .5) box(g, [.3, .4, .3], [x + 1.1, 2, z + .2], std(0xffffff));
  }
  cyl(g, .5, 2.4, [12, 0, -14], std(0xeaf2ff)); cyl(g, .45, .9, [12, 2.4, -14], std(0x9fd6ff, {transparent: true, opacity: .7}));
  for (const [x, z] of [[-13, -15], [13, -4], [-13, 2]]) { cyl(g, .5, 1, [x, 0, z], std(0x8a5a3a)); cyl(g, 1, 2, [x, 1, z], std(0x2e8b4f), 6, .2); }
  for (let i = 0; i < 4; i++) { box(g, [6, .1, .6], [-9 + i * 6, 7.6, -8], glow(0xffffff, 1.2)); light(g, 0xf4f8ff, 10, [-9 + i * 6, 7, -8], 20); }
  g.userData.bounds = [[-14.7, .3, -17.6], [14.7, 7.3, 12]];   // the camera stays inside (cine.js)
  return {stage: [0, 0, -1], sky: 'day', bounds: [[-14.7, .3, -17.6], [14.7, 7.3, 12]]};
}

/** A kirana shop: shelves of plain packets and jars, a counter with a scale, a shutter, a hanging bulb. */
export function shop(g, {seed = 3, wall = 0xf2c94c, floor = 0x9b8a74} = {}) {
  const r = rng(seed);
  box(g, [16, .1, 12], [0, -.105, -3], std(floor));
  box(g, [16, 7, .3], [0, 0, -9], std(wall)); box(g, [.3, 7, 12], [-8, 0, -3], std(wall)); box(g, [.3, 7, 12], [8, 0, -3], std(wall));
  for (let s = 0; s < 4; s++) {                                                           // shelves full of packets
    box(g, [14, .12, 1.2], [0, 1 + s * 1.4, -8.4], std(0x7a4a2c));
    for (let i = 0; i < 18; i++) {
      const c = [0xe5463e, 0x2bd97f, 0x3a7bd5, 0xffffff, 0xf28c28, 0x9b5de5][Math.floor(r() * 6)];
      if (r() < .3) cyl(g, .25, .7, [-6.5 + i * .76, 1.12 + s * 1.4, -8.4], std(0xd9e2ea, {metalness: .6, roughness: .3}));
      else box(g, [.5, .7 + r() * .3, .4], [-6.5 + i * .76, 1.12 + s * 1.4, -8.4], std(c));
    }
  }
  box(g, [9, 2.2, 1.6], [0, 0, -3.2], std(0x8a5a3a)); box(g, [9.2, .12, 1.8], [0, 2.2, -3.2], std(0x6b4428));   // counter
  cyl(g, .6, .1, [2.6, 2.32, -3.2], std(0xc9cdd2, {metalness: .7, roughness: .3}), 20); box(g, [.8, .3, .6], [2.6, 2.32, -3.2], std(0x2b2b33));
  for (let i = 0; i < 4; i++) cyl(g, .35, .9, [-3 + i * .9, 2.32, -3.2], std(0xe8f0f5, {transparent: true, opacity: .8}), 12);
  cyl(g, .02, 1.5, [0, 5.5, -3], std(0x222222)); cyl(g, .3, .4, [0, 5.3, -3], glow(0xffe1a0, 2), 10);
  light(g, 0xffd08a, 26, [0, 5, -3], 18);
  for (let i = 0; i < 12; i++) box(g, [16, .12, .05], [0, 6.2 + i * .06, 2.9 - i * .01], std(0x7d8894, {metalness: .5}));   // rolled shutter
  g.userData.bounds = [[-7.7, .3, -7.6], [7.7, 6.6, 2.7]];   // the camera stays inside (cine.js)
  return {stage: [0, 0, 0], sky: 'dusk', bounds: [[-7.7, .3, -7.6], [7.7, 6.6, 2.7]]};
}

/** A night street: the toon town, a road with lane marks, streetlights, a parked scooter, a chai cart. */
export function street(g, {seed = 4, houses = 9} = {}) {
  const r = rng(seed);
  box(g, [60, .05, 9], [0, -.05, -2], std(0x2b2d36));
  for (let i = 0; i < 12; i++) box(g, [2, .02, .2], [-26 + i * 5, 0, -2], glow(0xf2f0e6, .4));
  box(g, [60, .25, 4], [0, -.05, -8.5], std(0x8b8f99)); box(g, [60, .25, 4], [0, -.05, 4.5], std(0x8b8f99));
  for (let i = 0; i < 9; i++) {                                                         // shopfronts
    const x = -24 + i * 6, h = 6 + r() * 5;
    box(g, [5.6, h, 4], [x, 0, -12.5], std([0xe9a2a2, 0x9fc5e8, 0xf6d58e, 0xb6d7a8, 0xd5a6bd][i % 5]));
    box(g, [4.2, 2.6, .1], [x, .3, -10.45], glow([0xffe1a0, 0x9fd6ff, 0xffb3c7][i % 3], .9));
    box(g, [5, .2, 1.4], [x, 3.2, -10], std([0xe5463e, 0x2bd97f, 0x3a7bd5][i % 3]));
    for (let k = 0; k < 2; k++) box(g, [1, 1, .1], [x - 1.4 + k * 2.8, h - 2, -10.45], glow(0xfff1b0, r() < .6 ? 1.4 : .1));
  }
  for (const x of [-18, -6, 6, 18]) {                                                   // streetlights
    cyl(g, .12, 6, [x, 0, -7], std(0x30343c)); box(g, [1.6, .15, .3], [x + .7, 6, -7], std(0x30343c));
    box(g, [.5, .15, .4], [x + 1.4, 5.85, -7], glow(0xffd89a, 3)); light(g, 0xffcf8a, 30, [x + 1.4, 5.4, -6.6], 16);
  }
  box(g, [1.8, 1, .7], [-3, 0, -7.2], std(0x3a7bd5)); cyl(g, .4, .2, [-3.8, 0, -7.2], std(0x111111)); cyl(g, .4, .2, [-2.2, 0, -7.2], std(0x111111));
  box(g, [2.2, 1.6, 1.4], [5, 0, -8], std(0x8a5a3a)); cyl(g, .3, .6, [4.5, 1.6, -8], std(0xc9cdd2, {metalness: .7}));   // chai cart
  g.userData.bounds = [[-30, .3, -10], [30, 30, 4.2]];   // the camera stays inside (cine.js)
  return {stage: [0, 0, -2], sky: 'night', bounds: [[-30, .3, -10], [30, 30, 4.2]]};
}

/** A park in daylight: grass, a path, benches, round trees, a pond, lamp posts. */
export function park(g, {seed = 5} = {}) {
  const r = rng(seed);
  cyl(g, 30, .1, [0, -.106, -8], std(0x7ac77f), 32);   // grass, path and pond sit just above the global ground (-.01)
  box(g, [3, .1, 40], [0, -.103, -8], std(0xd9c7a3));
  cyl(g, 5, .1, [-9, -.102, -12], std(0x5fb3d9, {roughness: .2}), 24);
  for (let i = 0; i < 16; i++) {
    const x = (r() < .5 ? -1 : 1) * (5 + r() * 18), z = -2 - r() * 26;
    cyl(g, .25, 1.6, [x, 0, z], std(0x6b4428)); const top = new THREE.Mesh(new THREE.IcosahedronGeometry(1.4 + r(), 0), std([0x2e8b4f, 0x4aa35a, 0x3f7f45][i % 3]));
    top.position.set(x, 2.6, z); top.castShadow = true; g.add(top);
  }
  for (const z of [-4, -12]) { box(g, [2.6, .15, .8], [2.6, .9, z], std(0x8a5a3a)); box(g, [2.6, .8, .12], [2.6, 1, z - .35], std(0x8a5a3a)); }
  for (const z of [-2, -14]) { cyl(g, .1, 4, [-2, 0, z], std(0x30343c)); cyl(g, .3, .4, [-2, 4, z], glow(0xfff1c8, .8)); }
  return {stage: [0, 0, -2], sky: 'day'};
}
