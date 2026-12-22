// Ready-made places for the web 3D Reels, in the toon world's bright colours but richly made: scanned
// furniture and props, photographed wood, plaster, tiles and cobbles, leafy trees, real house fronts
// (all from setlib.js). Each builder fills a group (usually D.place(...) from cine.js) and returns
// {stage, sky}: where the buddy stands and the sky preset that suits it. They are starting points:
// dress each one for the story (move props, add your own from setlib.js), and build others the same
// way. The buddy is ~2.5 tall, so one real metre is 1.6 units.
// `stage` is the floor point where the hero stands: a world.Buddy's centre goes 1.45 above it
// (b.g.position.set(x, y + 1.45, z)). An interior sets g.userData.bounds = [[x0, y0, z0], [x1, y1, z1]]: cine.js keeps the camera inside
// it (and widens the lens instead of backing through a wall). Do the same for your own interiors.
//   const P = await import('/reel3d/places.js');
//   const home = D.place('home', {sky: 'lamplight'}); P.bedroom(home, {seed: 3});
import * as K from './kit.js';
import * as L from './setlib.js';
const {THREE} = K, {surface, prop, box, cyl, row, light, glow, plain, rng, size, FILL} = L;

/** Any room: a floor, a back wall and two side walls with skirting, cornice and (optionally) a deep window
 *  with a frame, a sill, curtains and a lit sky beyond. w wide, h high, back wall at z = back, open to the camera.
 *  window: {x, y, w, h, sky: '#hex' or [top, bottom], curtain: colour}. */
export function room(g, {w = 14, h = 7, back = -8, front = 9, wall = ['painted_plaster_wall', 0x6d6fb8], floor = ['wood_floor_worn', null], panel = null, window: win = null} = {}) {
  const wm = surface(wall[0], {size: 5, tint: wall[1], bump: .45}), wood = surface('dark_wood', {size: 2.4}), d = front - back, zc = (front + back) / 2, white = surface('white_plaster_02', {size: 5});
  L.ground(g, [w, d], [0, zc], surface(floor[0], {size: 4.4, tint: floor[1], bump: .5, matte: .52}), .004);
  for (const s of [-1, 1]) { box(g, [.3, h, d], [s * (w / 2 + .15), 0, zc], wm, 0, 0).castShadow = false; box(g, [.1, .3, d], [s * (w / 2 - .05), 0, zc], wood); box(g, [.16, .16, d], [s * (w / 2 - .08), h - .16, zc], white); }
  const cm = surface('painted_plaster_wall', {size: 6, tint: 0xe9e2d6, bump: .4}), top = box(g, [w, .2, d], [0, h, zc], cm, 0, 0); top.castShadow = false;
  for (let z = back + 2.2; z < back + 8; z += 2.6) box(g, [w, .24, .28], [0, h - .24, z], wood).castShadow = false;
  if (win) {
    const {x, y, w: ww, h: wh} = win, L0 = -w / 2, R0 = w / 2;
    for (const [a, b, c, e] of [[L0, x - ww / 2, 0, h], [x + ww / 2, R0, 0, h], [x - ww / 2, x + ww / 2, 0, y - wh / 2], [x - ww / 2, x + ww / 2, y + wh / 2, h]]) box(g, [b - a, e - c, .4], [(a + b) / 2, c, back - .2], wm, 0, 0);
    const [t, b] = Array.isArray(win.sky) ? win.sky : [win.sky || '#24356e', win.sky || '#5b4a7a'], r = rng(5), night = new THREE.Color(t).getHSL({}).l < .45;
    const pane = new THREE.Mesh(new THREE.PlaneGeometry(ww + 3, wh + 2), new THREE.MeshBasicMaterial({map: K.canvasTex(512, 512, (q, W, H) => { const gr = q.createLinearGradient(0, 0, 0, H); gr.addColorStop(0, t); gr.addColorStop(1, b); q.fillStyle = gr; q.fillRect(0, 0, W, H);
      for (let i = 0; i < 26; i++) { const bw = 24 + r() * 50, bh = 60 + r() * 190, bx = r() * W; q.fillStyle = night ? `rgba(12,16,38,${.55 + r() * .4})` : `rgba(${150 + r() * 50},${165 + r() * 40},${190 + r() * 30},.9)`; q.fillRect(bx, H - bh, bw, bh); for (let k = 0; k < 14; k++) if (r() < .5) { q.fillStyle = !night ? '#8fa6c0' : r() < .7 ? '#ffd58a' : '#cfe0ff'; q.fillRect(bx + 4 + Math.floor(r() * (bw - 10) / 9) * 9, H - bh + 6 + Math.floor(r() * bh / 13) * 13, 4, 6); } } }), fog: false}));
    pane.position.set(x, y, back - 1.2); g.add(pane);
    for (const dx of [-ww / 2, 0, ww / 2]) box(g, [.12, wh, .16], [x + dx, y - wh / 2, back - .1], white); for (const dy of [-wh / 2, .1, wh / 2 - .12]) box(g, [ww, .12, .16], [x, y + dy, back - .1], white);
    box(g, [ww + .5, .1, .5], [x, y - wh / 2 - .1, back + .15], wood); const rod = cyl(g, .035, ww + 2, [x, y + wh / 2 + .3, back + .3], plain(0xb98a3a, {metalness: .9, roughness: .3})); rod.rotation.z = Math.PI / 2; rod.position.y = y + wh / 2 + .3;
    for (const s of [-1, 1]) curtain(g, [x + s * (ww / 2 + .25), y + wh / 2 + .3, back + .3], 1.1, y + wh / 2, win.curtain || 0xd8653a);
  } else box(g, [w, h, .3], [0, 0, back - .15], wm, 0, 0);
  box(g, [w, .3, .1], [0, 0, back + .05], wood); box(g, [w, .16, .16], [0, h - .16, back + .08], white);
  if (panel) { const pm = surface(panel, {size: 2.6}); box(g, [w, 1.9, .08], [0, .3, back + .04], pm); box(g, [w, .1, .14], [0, 2.2, back + .07], wood); }
  g.userData.bounds = [[-w / 2 + .3, .3, back + .3], [w / 2 - .3, h - .4, front]];
}
/** a hanging pleated curtain, its top centre at [x, y, z] */
export function curtain(g, [x, y, z], w, drop, col) {
  const geo = new THREE.PlaneGeometry(w, drop, 60, 8), p = geo.attributes.position;
  for (let i = 0; i < p.count; i++) { const u = p.getX(i) / w, v = .5 - p.getY(i) / drop; p.setZ(i, Math.sin(u * 6.283 * 6) * .085 * (.7 + .5 * v)); }
  geo.computeVertexNormals(); const m = surface('rough_linen', {size: 1.1, tint: col}).clone(); m.side = THREE.DoubleSide;
  const o = new THREE.Mesh(geo, m); o.position.set(x, y - drop / 2, z); o.castShadow = o.receiveShadow = true; g.add(o); return o;
}
/** a picture or anything flat hung on the back wall, its centre at [x, y, z] */
const hang = (g, mid, [x, y, z], h) => prop(g, mid, [x, y - h / 2, z], {h});
function rug(g, [x, z], [w, d], a = 0xa83246, b = 0xe2b14a, c = 0x24406e) {
  box(g, [w, .04, d], [x, .004, z], surface('fabric_pattern_05', {size: 1.6, tint: a}), 0, .015); const f = c => surface('rough_linen', {size: .8, tint: c});
  for (const s of [-1, 1]) { box(g, [w - .3, .012, .16], [x, .044, z + s * (d / 2 - .25)], f(c), 0, 0); box(g, [w - .3, .012, .07], [x, .044, z + s * (d / 2 - .5)], f(b), 0, 0); }
  for (let i = -3; i <= 3; i++) { const q = box(g, [.42, .012, .42], [x + i * w / 8.5, .044, z], f(i % 2 ? b : c), Math.PI / 4, 0); q.receiveShadow = true; }
  const fr = f(0xf0e4c8); for (const s of [-1, 1]) for (let i = 0; i < 30; i++) box(g, [.18, .012, .03], [x + s * (w / 2 + .08), .012, z - d / 2 + .1 + i * (d - .2) / 29], fr, (i % 3 - 1) * .2, 0);
}

/** A cosy bedroom at night: a made bed with cushions, a desk with a laptop and lamp, bookshelf, pictures, plants, rug, window over the city. */
export function bedroom(g, {seed = 1, wall = 0x6d6fb8, floor = null} = {}) {
  room(g, {wall: ['painted_plaster_wall', wall], floor: ['wood_floor_worn', floor], window: {x: -3.6, y: 4.2, w: 3.4, h: 2.6, sky: ['#141d52', '#6a4a86'], curtain: 0xe08a3c}});
  const wood = surface('oak_veneer_01', {size: 2.4}), lin = surface('waffle_pique_cotton', {size: 1.2, tint: 0xf3ead8}), duvet = surface('rough_linen', {size: 1.6, tint: 0x3f63c4}), cush = surface('velour_velvet', {size: 1, tint: 0xe2a22e});
  box(g, [4.7, .75, 3.6], [4.4, 0, -5.9], wood); box(g, [.22, 2.6, 3.7], [6.75, 0, -5.9], wood); box(g, [4.5, .5, 3.4], [4.4, .75, -5.9], lin, 0, .16); box(g, [3.2, .3, 3.62], [3.75, 1.1, -5.9], duvet, 0, .13); box(g, [.7, .12, 3.64], [5.2, 1.34, -5.9], lin, 0, .05);
  for (const [x, z, a, m] of [[6.1, -6.7, .1, lin], [6.1, -5.1, -.12, lin], [5.6, -6.2, .3, cush], [5.6, -5.4, -.3, duvet]]) { const p = box(g, [.36, .8, 1.15], [x, 1.25, z], m, a, .17); p.rotation.z = -.35; }
  prop(g, 'painted_wooden_cabinet', [1.35, 0, -7.35], {h: 2.2}); prop(g, 'desk_lamp_arm_01', [1.2, 2.2, -7.3], {ry: .5, h: 1.0}); prop(g, 'alarm_clock_01', [1.75, 2.2, -7.2], {h: .34, ry: -.3});
  box(g, [3.7, .14, 1.5], [-4.1, 1.95, -7.0], wood); for (const x of [-5.8, -2.4]) for (const z of [-7.6, -6.4]) box(g, [.16, 1.95, .16], [x, 0, z], wood);
  prop(g, 'classic_laptop', [-4.0, 2.09, -6.9], {ry: .15, s: 1.15}); prop(g, 'book_encyclopedia_set_01', [-5.4, 2.09, -7.2], {s: .9}); prop(g, 'stationery_supplies', [-2.8, 2.09, -7.1], {s: 1.1}); prop(g, 'potted_plant_04', [-5.0, 2.09, -6.6], {h: .7}); prop(g, 'painted_wooden_chair_01', [-3.9, 0, -5.6], {ry: Math.PI + .4, h: 2.6});
  prop(g, 'wooden_bookshelf_worn', [-6.3, 0, -3.6], {ry: Math.PI / 2, h: 4.4}); for (const [y, s] of [[1.05, 3], [2.1, 4], [3.1, 5]]) { const q = new THREE.Group(); q.position.set(-6.3, y, -3.6); q.rotation.y = Math.PI / 2; g.add(q); row(q, FILL.home, [-1, 0, .1], 2, {max: .8, seed: seed + s}); }
  hang(g, 'fancy_picture_frame_01', [.1, 4.6, -7.9], 1.5); hang(g, 'hanging_picture_frame_01', [2.4, 4.9, -7.9], 1.2); hang(g, 'fancy_picture_frame_02', [4.4, 4.5, -7.9], 1.6); hang(g, 'wall_clock', [-.9, 5.6, -7.9], .9);
  prop(g, 'pachira_aquatica_01', [-1.1, 0, -7.1], {h: 3.2}); prop(g, 'wicker_basket_01', [5.9, 0, -2.9], {s: 1.1, ry: .4}); prop(g, 'Ukulele_01', [-6.2, 0, -1.2], {h: 1.5, ry: 1.4, rz: -.15}); prop(g, 'boombox', [1.75, 0, -4.4], {s: 1.1, ry: -.5});
  prop(g, 'vintage_suitcase', [3.0, 0, -7.4], {ry: .2}); rug(g, [0, -2.6], [5.4, 3.4]);
  light(g, 0xffc98a, 26, [1.3, 3.5, -6.3], 13); light(g, 0x9fc6ff, 9, [-4, 2.9, -6.0], 8); light(g, 0xffb070, 14, [5.6, 5.2, -1], 14);
  for (let i = 0; i < 22; i++) { const b = new THREE.Mesh(new THREE.SphereGeometry(.045, 8, 6), glow(0xffd890, 3)); b.position.set(-6.4 + i * .61, 6.35 - .3 * Math.sin((i % 7) / 7 * 3.14), -7.8); g.add(b); }
  return {stage: [0, 0, -2.5], sky: 'lamplight', bounds: g.userData.bounds};
}

/** An open office at midday: timber desks with screens, chairs, shelves of files, plants, brick, tall windows. */
export function office(g, {seed = 2, wall = 0xd9dfe6, floor = null} = {}) {
  const r = rng(seed); room(g, {w: 26, h: 8, back: -15, front: 12, wall: ['whitewashed_brick', null], floor: ['herringbone_parquet', floor], window: {x: 0, y: 4.8, w: 12, h: 4, sky: ['#8cc8f4', '#eaf6ff'], curtain: 0x5f8f8a}});
  const top = surface('oak_veneer_01', {size: 3}), steel = plain(0x2a2e36, {metalness: .7, roughness: .35});
  for (let rw = 0; rw < 3; rw++) for (const x of [-9.4, -5, 5, 9.4]) { const z = -4.5 - rw * 3.7;
    box(g, [3.6, .13, 1.7], [x, 1.9, z], top); for (const dx of [-1.6, 1.6]) for (const dz of [-.7, .7]) box(g, [.09, 1.9, .09], [x + dx, 0, z + dz], steel);
    box(g, [1.55, .95, .08], [x - .2, 2.35, z - .45], steel); box(g, [1.43, .82, .02], [x - .2, 2.41, z - .4], glow([0x7fd4ff, 0x9ff0c8, 0xffd9a0][Math.floor(r() * 3)], .75), 0, 0); box(g, [.1, .35, .1], [x - .2, 2.03, z - .48], steel); box(g, [.6, .03, .4], [x - .2, 2.03, z - .45], steel);
    prop(g, ['binder_notebook', 'office_notepads', 'stationery_supplies', 'potted_plant_04'][Math.floor(r() * 4)], [x + 1.15, 2.03, z], {ry: r(), s: 1}); prop(g, 'SchoolChair_01', [x + (r() - .5) * .4, 0, z + 1.35], {ry: Math.PI + (r() - .5) * .7, h: 2.3}); }
  for (const [x, z, a] of [[-12.4, -9, Math.PI / 2], [-12.4, -3.4, Math.PI / 2], [12.4, -7, -Math.PI / 2]]) { const q = new THREE.Group(); q.position.set(x, 0, z); q.rotation.y = a; g.add(q); for (let k = 0; k < 5; k++) { box(q, [3.6, .08, .8], [0, k * 1.15, 0], top); if (k < 4) row(q, FILL.office, [-1.7, k * 1.15 + .08, 0], 3.4, {max: .85, seed: seed + k * 3 + Math.round(x)}); } for (const s of [-1.8, 1.8]) box(q, [.08, 4.7, .8], [s, 0, 0], steel); }
  for (const [x, z, m] of [[-11.8, -13.6, 'potted_plant_02'], [11.8, -13.4, 'pachira_aquatica_01'], [-11.8, .6, 'pachira_aquatica_01'], [7.6, -14, 'potted_plant_01'], [3.2, -2.6, 'potted_plant_02']]) prop(g, m, [x, 0, z], {h: 3.2, ry: x});
  prop(g, 'metal_trash_can', [2.9, 0, -5.6], {h: 1.1}); prop(g, 'standing_chalkboard_01', [-2.6, 0, -13.2], {h: 3.4, ry: .2}); prop(g, 'cardboard_box_01', [11.4, 0, -2.2], {s: 1.2, ry: .3}); hang(g, 'wall_clock', [8.4, 6.2, -14.9], 1.2);
  for (const x of [-7.2, 0, 7.2]) for (const z of [-4, -10]) { prop(g, 'hanging_industrial_lamp', [x, 5.4, z], {h: 2.4}); light(g, 0xfff0d8, 11, [x, 5.0, z], 14); }
  return {stage: [0, 0, -1], sky: 'indoor_day', bounds: g.userData.bounds};
}

/** A kirana shop: timber shelves packed with tins, jars, baskets and crates, a worn counter with a till, sacks, hanging lamps. */
export function shop(g, {seed = 3, wall = 0xe8b94a, floor = null} = {}) {
  room(g, {w: 15, h: 7, back: -9, front: 3, wall: ['yellow_plaster', wall], floor: ['terracotta_floor_tiles', floor]});
  const wood = surface('wood_table_worn', {size: 2.6}), dark = surface('dark_wood', {size: 2.4});
  for (let s = 0; s < 5; s++) { box(g, [13.6, .1, 1.1], [0, .9 + s * 1.12, -8.4], wood); if (s < 4) row(g, FILL.shop, [-6.7, 1.0 + s * 1.12, -8.35], 13.4, {max: .92, seed: seed + s * 5, gap: .05}); }
  for (let i = 0; i <= 5; i++) box(g, [.12, 5.6, 1.1], [-6.8 + i * 2.72, 0, -8.4], dark); row(g, ['wooden_crate_01', 'wicker_basket_01', 'plastic_crate_02', 'wooden_crate_02'], [-6.6, 0, -8.3], 13, {max: .85, seed});
  box(g, [8.6, 2.05, 1.5], [.6, 0, -4.4], wood); box(g, [9, .14, 1.8], [.6, 2.05, -4.4], dark, 0, .05); for (let i = 0; i < 7; i++) box(g, [1.05, 1.6, .06], [-3 + i * 1.2, .22, -3.62], dark, 0, .02);
  prop(g, 'CashRegister_01', [3.6, 2.19, -4.4], {ry: -.25, h: 1.1}); prop(g, 'brass_pot_01', [-1.7, 2.19, -4.5], {h: .7}); prop(g, 'jug_01', [-2.5, 2.19, -4.3], {h: .8}); prop(g, 'croissant', [.6, 2.24, -4.1], {s: 1.4}); prop(g, 'wooden_bowl_01', [.0, 2.19, -4.5], {s: 1.6}); prop(g, 'food_apple_01', [.0, 2.34, -4.5], {s: 1.5}); prop(g, 'bananas', [1.6, 2.19, -4.4], {s: 1.5, ry: .5}); prop(g, 'book_encyclopedia_set_01', [2.5, 2.19, -4.6], {s: .8});
  const jar = plain(0xeaf6ff, {transparent: true, opacity: .32, roughness: .04, metalness: 0}), tin = plain(0xc98a2e, {metalness: .85, roughness: .3}), r = rng(seed + 40);
  for (let i = 0; i < 4; i++) { const x = -3.4 + i * .0 - i * .02, X = [-3.2, 4.6, 5.0, -.8][i], Z = [-4.7, -4.6, -4.1, -4.8][i]; cyl(g, .24, .62, [X, 2.19, Z], jar); cyl(g, .25, .09, [X, 2.81, Z], tin); const c = plain([0xe5463e, 0xf2b532, 0x2fae6a, 0xf28c28][i], {roughness: .3}); for (let k = 0; k < 26; k++) { const a = r() * 6.28, q = Math.sqrt(r()) * .17, o = new THREE.Mesh(new THREE.SphereGeometry(.058, 10, 8), c); o.position.set(X + Math.cos(a) * q, 2.25 + r() * .42, Z + Math.sin(a) * q); g.add(o); } }
  const jute = surface('rough_linen', {size: 1, tint: 0xb9935a}), grain = [surface('gravel_floor', {size: .9, tint: 0xf0dca8}), surface('gravel_floor', {size: .9, tint: 0xc4562c}), surface('gravel_floor', {size: .9, tint: 0x7a8f3a})];
  [[-6.2, -5.7], [-6.4, -4.2], [-5.2, -4.9], [6.3, -5.8], [6.5, -4.3]].forEach(([x, z], i) => { cyl(g, .6, 1.15, [x, 0, z], jute, 22, .55); const t = new THREE.Mesh(new THREE.TorusGeometry(.55, .1, 10, 26), jute); t.rotation.x = Math.PI / 2; t.position.set(x, 1.17, z); t.castShadow = true; g.add(t); const d = new THREE.Mesh(new THREE.SphereGeometry(.52, 24, 10, 0, 6.29, 0, 1.4), grain[i % 3]); d.scale.y = .45; d.position.set(x, 1.1, z); g.add(d); });
  prop(g, 'hand_truck', [6.6, 0, -1.2], {ry: -1.1}); prop(g, 'metal_stool_01', [-4.6, 0, -1.6], {ry: .3}); prop(g, 'wooden_barrels_01', [6.4, 0, -2.6], {}); prop(g, 'small_lpg_tank', [-6.5, 0, -2.2], {}); prop(g, 'plastic_broom', [-7.1, 0, -.8], {ry: 1.2, rz: .1});
  for (const x of [-3.6, .6, 4.8]) { prop(g, 'caged_hanging_light', [x, 5.3, -4], {h: 1.7}); const b = new THREE.Mesh(new THREE.SphereGeometry(.14, 14, 10), glow(0xffe1a0, 4)); b.position.set(x, 5.55, -4); g.add(b); light(g, 0xffd08a, 24, [x, 5.1, -3.8], 14); }
  for (const s of [-1, 1]) {   // the side walls: hanging racks of stock, framed notices, brooms and a ladder below
    const q = new THREE.Group(); q.position.set(s * 7.4, 0, -3.6); q.rotation.y = -s * Math.PI / 2; g.add(q);
    for (const [k, y] of [[0, 3.1], [1, 4.3]]) { box(q, [6.4, .09, .75], [0, y, .35], wood); for (const x of [-3, 0, 3]) box(q, [.09, .45, .6], [x, y - .45, .3], dark); row(q, FILL.shop, [-3.1, y + .09, .36], 6.2, {max: .9, seed: seed + k * 7 + s + 20, gap: .05}); }
    for (const [x, m] of [[4.4, 'hanging_picture_frame_02'], [5.6, 'hanging_picture_frame_01']]) hang(q, m, [x * -s, 4.2, .08], 1.1);
    prop(q, 'wooden_ladder', [-s * 5, 0, .5], {h: 2.8}); prop(q, 'wooden_crate_01', [-s * 3.6, 0, .6], {s: .9}); prop(q, 'wooden_crate_02', [-s * 2.4, 0, .8], {s: .9, ry: 1.57});
  }
  g.userData.bounds = [[-7.2, .3, -3.4], [7.2, 6.4, 2.7]];
  return {stage: [0, 0, 0], sky: 'lamplight', bounds: g.userData.bounds};
}

/** A night street in the old town: real house fronts with lit rooms and open shops, wet cobbles, lamps, planters, benches, trees, bulbs overhead. */
export function street(g, {seed = 4, houses = 5, wet = .75} = {}) {
  const r = rng(seed), tints = [0xe39a86, 0x8fb4d6, 0xe9c676, 0x9dc79a, 0xc99ab4], S = 3 * L.U;
  L.ground(g, [90, 12], [0, -2.5], surface('cobblestone_floor_08', {size: 4.4, tint: 0x8b86a0, wet, bump: 1.6}), .002); L.ground(g, [90, 30], [0, 18], surface('cobblestone_floor_08', {size: 4.4, tint: 0x8b86a0, wet, bump: 1.6}), .001);
  const kerb = surface('concrete_pavement', {size: 3, tint: 0xa7a2a8}); for (let i = -22; i < 22; i++) box(g, [1.96, .2, 3], [i * 2 + 1, 0, -8.6], kerb, 0, .03);
  const n = Math.max(3, Math.min(7, houses)); let x = -n * 1.5 * S / 1.25;
  for (let i = 0; i < n; i++) { const b = 2 + Math.floor(r() * 2); L.building(g, {x, z: -10.2 + (r() - .5) * .3, y: .2, bays: b, floors: 2 + Math.floor(r() * 2), tint: tints[(i + seed) % 5], wall: ['beige_wall_001', 'painted_brick', 'painted_plaster_wall'][i % 3], lit: .6, seed: seed + i, shop: i % 2 === 0 }); x += b * S + .05; }
  const s0 = -n * 1.5 * S / 1.25; for (const lx of [-15, -5.6, 5.6, 15]) { prop(g, 'street_lamp_01', [lx, .2, -7.4], {h: 5.6}); const q = new THREE.Mesh(new THREE.SphereGeometry(.2, 14, 10), glow(0xffd89a, 4)); q.position.set(lx, 5.35, -7.4); g.add(q); light(g, 0xffc67a, 46, [lx, 5.0, -6.6], 17); }
  row(g, ['planter_box_01', 'planter_box_02', 'painted_wooden_bench', 'wooden_barrels_01', 'wooden_crate_01', 'potted_plant_02', 'planter_pot_clay'], [-16, .2, -9.2], 32, {max: 1.7, seed: seed + 3, gap: 1.6});
  prop(g, 'CoffeeCart_01', [3.4, .2, -7.8], {ry: -.3, h: 3.2}); prop(g, 'outdoor_table_chair_set_01', [-9.4, .2, -7.8], {ry: .5}); prop(g, 'fire_hydrant', [9, .2, -7.4], {}); prop(g, 'metal_trash_can', [-3.6, .2, -7.5], {});
  for (const tx of [-11.6, 11]) L.tree(g, [tx, .2, -7.8], {h: 7.5, col: 0x4f8f4a, seed: seed + tx, n: 1100});
  for (let k = 0; k < 3; k++) for (let i = 0; i < 26; i++) { const u = i / 25, b = new THREE.Mesh(new THREE.SphereGeometry(.07, 8, 6), glow([0xffd890, 0xffb35a, 0xfff0c8][k], 3.2)); b.position.set(-13 + u * 26, 6.9 + k * .9 - 1.1 * Math.sin(u * 9.42) ** 2, -7.2 + k * 1.5); g.add(b); }
  g.userData.bounds = [[-26, .3, -7], [26, 30, 30]];
  return {stage: [0, 0, -2], sky: 'street_night', bounds: g.userData.bounds};
}

/** A park on a sunny day: thick grass, a gravel path, leafy trees, flower beds, benches, a pond with rocks. */
export function park(g, {seed = 5} = {}) {
  const r = rng(seed); L.ground(g, [90, 90], [0, -12], surface('leafy_grass', {size: 6, tint: 0x5b8f36}), .002); L.ground(g, [3.6, 60], [0, -12], surface('gravel_floor', {size: 3, tint: 0xd8bf94}), .02);
  L.grass(g, [-16, -1.9, -18, 9], {n: 38000, seed}); L.grass(g, [1.9, 16, -18, 9], {n: 38000, seed: seed + 1});
  for (let i = 0; i < 26; i++) L.tree(g, [-46 + i * 3.7 + r() * 2, -.4, -34 - r() * 9], {h: 9 + r() * 6, col: [0x4f8a45, 0x5f9a4c, 0x3f7a48][i % 3], seed: seed + 60 + i, n: 260});   // the wood that closes the view
  const pond = new THREE.Mesh(new THREE.CircleGeometry(4.6, 48), plain(0x2f6f8c, {roughness: .04, metalness: .35})); pond.rotation.x = -Math.PI / 2; pond.scale.y = .7; pond.position.set(-9, .05, -12); g.add(pond);
  for (let i = 0; i < 22; i++) { const a = i / 22 * 6.283, q = .8 + r() * .5; prop(g, 'stone_01', [-9 + Math.cos(a) * 4.7, -.05, -12 + Math.sin(a) * 3.3], {h: q * .8, ry: r() * 6}); }
  for (let i = 0; i < 15; i++) { const sd = i % 2 ? 1 : -1, x = sd * (4.6 + r() * 15), z = -4 - r() * 26; if (Math.hypot(x + 9, z + 12) < 6) continue; L.tree(g, [x, 0, z], {h: 6.5 + r() * 4, col: [0x5fa345, 0x7bb04a, 0x4c8f45, 0xa8b344][i % 4], seed: seed + i, n: z > -14 ? 1500 : 700}); }
  for (const [x, z, a] of [[3.1, -4.4, -.5], [-3.1, -9, .5], [3.1, -14, -.5]]) { prop(g, 'painted_wooden_bench', [x, 0, z], {ry: a, s: 1.15}); L.tree(g, [x * 1.5, 0, z - 1.2], {h: 1.3, seed: z + 40, n: 420, col: 0x5d9a48, trunk: false}); }
  for (let i = 0; i < 90; i++) { const sd = i % 2 ? 1 : -1, f = new THREE.Mesh(new THREE.IcosahedronGeometry(.075, 1), plain([0xf6d24a, 0xe8587a, 0xffffff, 0xa88be8][i % 4])); f.position.set(sd * (2.1 + r() * 1.0), .26 + r() * .16, 3 - r() * 20); g.add(f); }
  for (const z of [-3, -13]) prop(g, 'street_lamp_01', [-2.5, 0, z], {h: 5.4}); prop(g, 'planter_box_01', [2.6, 0, -.8], {s: 1.1}); prop(g, 'wicker_basket_01', [-2.7, .02, -7.4], {s: 1.4});
  return {stage: [0, 0, -2], sky: 'day'};
}
