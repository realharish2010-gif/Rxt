// The set library for the web 3D Reels: the same scanned objects, photographed surfaces and skies the
// Blender styles use (reel_helpers/set-library), in this style's bright toy-like colours.
//   const L = await import('/reel3d/setlib.js');
//   L.sky('kloofendal_48d_partly_cloudy_puresky', {light: .8});            real light and reflections
//   const m = L.surface('wood_floor_worn', {size: 3, tint: 0xb9875a});     a photographed material
//   L.box(g, [6, .2, 4], [0, 0, -2], m);                                   a softened box, textured at true scale
//   L.prop(g, 'sofa_02', [0, 0, -4], {ry: .2});                            a scanned object, standing on that point
//   L.building(g, {x: -12, z: -9, bays: 3, floors: 3, tint: 0xe9a2a2});    a real house front
// Everything loads in the background: studio.html waits for L.settled() before the first frame, so
// builders stay synchronous. World units: the buddy is 2.5 tall, so 1 metre = U = 1.6 units.
import * as THREE from 'three';
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';
import {EXRLoader} from 'three/addons/loaders/EXRLoader.js';
import {RoundedBoxGeometry} from 'three/addons/geometries/RoundedBoxGeometry.js';

export const U = 1.6;
const LIB = '/reel_helpers/set-library/';
export const CAT = await (await fetch(LIB + 'catalog.json')).json();
const pending = new Set();
const track = p => { pending.add(p); p.finally(() => pending.delete(p)); return p; };
/** resolves when every texture, model and sky asked for so far is in (studio.html calls it) */
export async function settled() { while (pending.size) await Promise.all([...pending]); }

function rng(s) { s = (s >>> 0) || 1; return () => ((s = (s * 16807) % 2147483647) - 1) / 2147483646; }
export {rng};

// ------------------------------------------------------------------ surfaces
const texs = {}, mats = {}, tl = new THREE.TextureLoader();
function tex(sid, kind) {
  const k = sid + kind; if (texs[k]) return texs[k];
  if (!CAT.surfaces[sid]) throw new Error(`no surface "${sid}": see reel_helpers/set-library/SKILL.md`);
  let t; track(new Promise((ok, no) => { t = tl.load(`${LIB}surfaces/${sid}/${kind}.jpg`, ok, undefined, () => no(new Error('texture ' + k))); }));
  t.wrapS = t.wrapT = THREE.RepeatWrapping; t.anisotropy = 8; if (kind === 'col') t.colorSpace = THREE.SRGBColorSpace;
  return texs[k] = t;
}
/** A photographed material. size: world units one copy covers (set by L.box / L.plane / L.cyl, which
 *  lay it out at true scale). tint: a colour the photo is recoloured to (its detail stays).
 *  rough adds to the photo's roughness; bump scales its relief; wet > 0 makes it rain-dark and mirror-like.
 *  matte: one even roughness instead of the photo's (0.5-0.6 stops lamps glittering on a polished floor). */
export function surface(sid, {size = 3.2, tint = null, rough = 0, bump = 1, metal = 0, wet = 0, matte = null} = {}) {
  const key = [sid, size, tint, rough, bump, metal, wet, matte].join('|'); if (mats[key]) return mats[key];
  const m = new THREE.MeshStandardMaterial({map: tex(sid, 'col'), bumpMap: tex(sid, 'hgt'), roughnessMap: tex(sid, 'rough'), bumpScale: 3 * bump * (1 - wet * .7), metalness: metal, roughness: Math.max(.05, 1 + rough - wet * .75)});
  if (matte != null) { m.roughnessMap = null; m.roughness = matte; }
  if (tint != null) {      // photo -> its own grey, divided by its mean, times the tint: keeps every crack and grain
    const mean = CAT.surfaces[sid].mean.map(v => v > .04045 ? ((v + .055) / 1.055) ** 2.4 : v / 12.92), lum = .2126 * mean[0] + .7152 * mean[1] + .0722 * mean[2];
    m.color.set(tint); const gain = Math.min(6, 1 / Math.max(.02, lum));
    m.onBeforeCompile = s => { s.fragmentShader = s.fragmentShader.replace('#include <map_fragment>', `
      #ifdef USE_MAP
        vec3 px = texture2D( map, vMapUv ).rgb; diffuseColor.rgb *= mix(vec3(dot(px, vec3(.2126, .7152, .0722))), px, .35) * ${gain.toFixed(3)};
      #endif`); };
    m.customProgramCacheKey = () => 'tint' + gain.toFixed(3);
  }
  if (wet) m.color.multiplyScalar(1 - .45 * wet);
  m.userData.size = size; return mats[key] = m;
}
const plain = (c, o = {}) => new THREE.MeshStandardMaterial({color: c, roughness: .6, metalness: .05, ...o});
export {plain};
export const glow = (c, i = 1.5) => new THREE.MeshStandardMaterial({color: c, emissive: c, emissiveIntensity: i});

/** lays a mesh's UVs out in world units from its positions (a box projection), so any surface() keeps true scale */
export function layout(geo, size, off = 0) {
  const g = geo.index ? geo.toNonIndexed() : geo, p = g.attributes.position, uv = new Float32Array(p.count * 2);
  const a = new THREE.Vector3(), b = new THREE.Vector3(), c = new THREE.Vector3();
  for (let i = 0; i < p.count; i += 3) {
    a.fromBufferAttribute(p, i); b.fromBufferAttribute(p, i + 1); c.fromBufferAttribute(p, i + 2);
    const n = b.clone().sub(a).cross(c.clone().sub(a)); const x = Math.abs(n.x), y = Math.abs(n.y), z = Math.abs(n.z);
    [a, b, c].forEach((v, k) => { const [s, t] = y >= x && y >= z ? [v.x, v.z] : x >= z ? [v.z, v.y] : [v.x, v.y]; uv[(i + k) * 2] = s / size + off; uv[(i + k) * 2 + 1] = t / size + off * .7; });
  }
  g.setAttribute('uv', new THREE.BufferAttribute(uv, 2)); return g;
}
let nth = 0;
function put(g, geo, m, x, y, z, ry = 0) {
  if (m.userData.size) geo = layout(geo, m.userData.size, (nth++ % 7) * .37);
  const o = new THREE.Mesh(geo, m); o.position.set(x, y, z); o.rotation.y = ry; o.castShadow = o.receiveShadow = true; g.add(o); return o;
}
/** a box standing on [x, y, z] (its base centre) with softened edges that catch the light */
export function box(g, [w, h, d], [x, y, z], m, ry = 0, r = null) {
  const lo = Math.min(w, h, d), rr = r ?? Math.min(.05, lo * .2);
  return put(g, lo < .04 || rr <= 0 ? new THREE.BoxGeometry(w, h, d) : new RoundedBoxGeometry(w, h, d, 2, rr), m, x, y + h / 2, z, ry);
}
export function cyl(g, r, h, [x, y, z], m, seg = 28, r2 = null) { return put(g, new THREE.CylinderGeometry(r2 ?? r, r, h, seg), m, x, y + h / 2, z); }
export function ground(g, [w, d], [x, z], m, y = 0) { const geo = new THREE.PlaneGeometry(w, d); geo.rotateX(-Math.PI / 2); const o = put(g, geo, m, x, y, z); o.castShadow = false; return o; }
export function light(g, c, i, [x, y, z], dist = 14) { const l = new THREE.PointLight(c, i, dist, 2); l.position.set(x, y, z); g.add(l); return l; }

// ------------------------------------------------------------------ scanned objects
const gl = new GLTFLoader(), gltfs = {};
function model(mid) {
  if (!CAT.models[mid]) throw new Error(`no model "${mid}": see reel_helpers/set-library/SKILL.md`);
  return gltfs[mid] ||= track(gl.loadAsync(`${LIB}models/${mid}.glb`).then(r => {
    r.scene.traverse(o => { if (o.isMesh) { o.castShadow = o.receiveShadow = true;
      for (const m of [].concat(o.material)) { if (m.map) { m.map.anisotropy = 4; m.color.multiplyScalar(1.18); } if (m.transparent) { m.transparent = false; m.alphaTest = .5; } } } });
    const f = CAT.models[mid].fix; if (f) r.scene.scale.setScalar(f); return r.scene;
  }));
}
/** width, height, depth of a model in world units */
export const size = mid => { const [w, d, h] = CAT.models[mid].size; return [w * U, h * U, d * U]; };
/** Stands a scanned object on [x, y, z], facing the camera (+z) at ry = 0. s scales it; h sets its height in
 *  world units instead. tint washes a colour over it. Returns the group straight away (the model drops in). */
export function prop(g, mid, [x, y, z], {ry = 0, s = 1, h = null, tint = null, rx = 0, rz = 0} = {}) {
  const o = new THREE.Group(); o.position.set(x, y, z); o.rotation.set(rx, ry, rz); o.scale.setScalar(h ? h / (CAT.models[mid].size[2]) : s * U); g.add(o);
  track(model(mid).then(src => { const c = src.clone(); if (tint != null) c.traverse(q => { if (q.isMesh) { q.material = q.material.clone(); q.material.color.multiply(new THREE.Color(tint)); } }); o.add(c); }));
  return o;
}
/** props side by side along a shelf or wall from [x0, y, z] for `w` units, each scaled to fit under `max` height */
export function row(g, mids, [x0, y, z], w, {max = 1.2, seed = 1, gap = .08, ry = 0} = {}) {
  const r = rng(seed); let x = x0;
  for (let i = 0; i < 60; i++) { const mid = mids[Math.floor(r() * mids.length)], [pw, ph] = size(mid), k = Math.min(1, max * (.75 + r() * .25) / ph, w * .5 / pw);
    if (x + pw * k > x0 + w) break; prop(g, mid, [x + pw * k / 2, y, z], {ry: ry + (r() - .5) * .4, s: k}); x += pw * k + gap * (.4 + r()); }
}
export const FILL = {
  home: ['book_encyclopedia_set_01', 'brass_vase_01', 'ceramic_vase_01', 'carved_wooden_elephant', 'alarm_clock_01', 'standing_picture_frame_01', 'potted_plant_04', 'mantel_clock_01', 'ceramic_vase_03'],
  shop: ['oil_tin', 'cardboard_box_01', 'plastic_thermos', 'wicker_basket_02', 'metal_jug', 'jug_01', 'pot_enamel_01', 'wooden_crate_01', 'plastic_container', 'brass_pot_01'],
  office: ['book_encyclopedia_set_01', 'binder_notebook', 'cardboard_box_01', 'potted_plant_04', 'alarm_clock_01'],
};

// ------------------------------------------------------------------ buildings, trees, skies
/** A real house front from scanned facade bays (deep windows, sills, cornice), 4.8 units a bay and a floor,
 *  its left end at (x, z), facing +z at ry = 0. lit: share of windows lit. tint: wall colour. */
export function building(g, {x = 0, z = 0, y = 0, bays = 3, floors = 3, ry = 0, tint = 0xe9a2a2, wall = 'worn_plaster_wall', lit = .4, seed = 1, door = true, shop = false} = {}) {
  const r = rng(seed * 977 + 5), b = new THREE.Group(); b.position.set(x, y, z); b.rotation.y = ry; g.add(b); const S = 3 * U;
  const wm = surface(wall, {size: 4, tint}), dark = plain(0x16202c, {roughness: .08, metalness: .4}), on = [glow(0xffd48a, .95), glow(0xffc070, .7), glow(0xcfe4ff, .7)];
  box(b, [bays * S, floors * S + .3, 5], [bays * S / 2, 0, -3.0], wm, 0, 0);
  const style = ['bay_window_large', 'bay_window_double', 'bay_window_small'][Math.floor(r() * 3)];
  const bay = (mid, bx, by) => { const glass = r() < lit ? on[Math.floor(r() * 3)] : dark, o = new THREE.Group(); o.position.set(bx, by, 0); o.scale.setScalar(U); b.add(o);
    track(model(mid).then(src => { const c = src.clone(); c.traverse(q => { if (!q.isMesh) return; const n = q.material.name; if (n.includes('glass')) q.material = glass; else if (n.includes('plaster')) { q.material = wm; if (!q.geometry.userData.laid) { q.geometry = layout(q.geometry, 2.5); q.geometry.userData.laid = 1; } } }); o.add(c); })); };
  for (let f = 0; f < floors; f++) for (let k = 0; k < bays; k++) {
    if (f === 0 && shop) { shopfront(b, (k + .5) * S, S, wm, r); continue; }
    bay(f === 0 && door && k === (bays >> 1) ? 'bay_door' : style, (k + .5) * S, f * S);
    if (f && r() < .2) prop(b, 'exterior_aircon_unit', [(k + .5) * S + 1.6, f * S + .3, .5], {s: .85});
  }
  for (let k = 0; k < bays; k++) bay('bay_crown', (k + .5) * S, floors * S);
  return b;
}
function shopfront(b, cx, S, wm, r) {
  const wood = surface('wood_table_worn', {size: 2.4}), room = surface('beige_wall_001', {size: 3, tint: [0xf0dcb0, 0xc7dccb, 0xe8c2a0][Math.floor(r() * 3)]});
  for (const s of [-1, 1]) box(b, [.36, S, .8], [cx + s * (S / 2 - .18), 0, 0], wm);
  box(b, [S, .7, .8], [cx, S - .7, 0], wm); box(b, [S - .7, S - .7, .1], [cx, 0, -.46], room, 0, 0);
  for (const h of [1.2, 2.2, 3.2]) { box(b, [S - .8, .07, .7], [cx, h, -.15], wood); row(b, FILL.shop, [cx - S / 2 + .5, h + .07, -.12], S - 1, {max: .85, seed: Math.floor(r() * 999) + 1}); }
  box(b, [S - 1.2, 1.1, .7], [cx, 0, .35], wood);
  const c = [0xd8453c, 0x2f9e68, 0x3a6fd5, 0xe0a030][Math.floor(r() * 4)];                  // a striped awning
  for (let i = 0; i < 8; i++) { const w = (S - .3) / 8, q = box(b, [w, .06, 1.8], [cx - S / 2 + .15 + (i + .5) * w, S - .95, 1.1], surface('rough_linen', {size: 1, tint: i % 2 ? 0xf6efe0 : c})); q.rotation.x = .32;
    box(b, [w * .96, .32, .04], [cx - S / 2 + .15 + (i + .5) * w, S - 1.5, 1.97], surface('rough_linen', {size: 1, tint: i % 2 ? 0xf6efe0 : c}), 0, .015); }
  box(b, [S * .5, .08, .12], [cx, S - .85, .1], glow(0xffe2ae, 2.4));
}
/** Leaves by the thousand (one instanced mesh): a round tree (or a bush with trunk: false). */
export function tree(g, [x, y, z], {h = 7, col = 0x5fa345, seed = 1, n = 1500, trunk = true} = {}) {
  const r = rng(seed * 31 + 7), t = new THREE.Group(); t.position.set(x, y, z); g.add(t); const R = trunk ? h * .3 : h * .5, cy = trunk ? h * .68 : h * .4;
  const gs = () => { const u = Math.sqrt(-2 * Math.log(r() + 1e-6)); return u * Math.cos(6.283 * r()); };
  if (trunk) { const bark = surface('weathered_brown_planks', {size: 1.6, tint: 0x7a5c42}); cyl(t, h * .035, h * .55, [0, 0, 0], bark, 12, h * .022);
    for (let i = 0; i < 5; i++) { const b = cyl(t, h * .016, h * .3, [0, h * .4, 0], bark, 8, h * .008); const a = i * 1.26; b.rotation.set(Math.cos(a) * .7, 0, Math.sin(a) * .7); b.position.set(-Math.sin(a) * h * .09, h * .52, Math.cos(a) * h * .09); } }
  const lobes = Array.from({length: trunk ? 9 : 5}, () => { const a = r() * 6.283, u = r() * 2 - 1, q = Math.sqrt(1 - u * u); return [Math.cos(a) * q * R * .62, cy + u * R * .5, Math.sin(a) * q * R * .62, R * (.42 + r() * .22)]; });
  const dark = plain(new THREE.Color(col).multiplyScalar(.45)); lobes.forEach(([a, b, c, q]) => { const m = new THREE.Mesh(new THREE.IcosahedronGeometry(q * .86, 1), dark); m.position.set(a, b, c); m.castShadow = true; t.add(m); });
  const geo = new THREE.BufferGeometry(); geo.setAttribute('position', new THREE.Float32BufferAttribute([0, 0, 0, .3, .5, .08, 0, 1, 0, -.3, .5, .08], 3)); geo.setIndex([0, 1, 2, 0, 2, 3]); geo.computeVertexNormals();
  const m = new THREE.InstancedMesh(geo, new THREE.MeshStandardMaterial({color: 0xffffff, roughness: .55, side: THREE.DoubleSide}), n), d = new THREE.Object3D(), c = new THREE.Color();
  for (let i = 0; i < n; i++) { const [a, b, e, q] = lobes[i % lobes.length], v = new THREE.Vector3(gs(), gs(), gs()).normalize(), k = q * (.88 + r() * .22);
    d.position.set(a + v.x * k, b + v.y * k, e + v.z * k); d.lookAt(d.position.clone().add(v).add(new THREE.Vector3((r() - .5), (r() - .2), (r() - .5)))); d.rotateZ(r() * 6); d.scale.setScalar(h * .05 * (.7 + r() * .7)); d.updateMatrix(); m.setMatrixAt(i, d.matrix);
    c.set(col).offsetHSL((r() - .5) * .05, 0, (r() - .5) * .16 + v.y * .05); m.setColorAt(i, c); }
  m.castShadow = m.receiveShadow = true; m.frustumCulled = false; t.add(m); return t;
}
/** Tufts of grass over [x0, x1, z0, z1]: n blades in one mesh. */
export function grass(g, [x0, x1, z0, z1], {n = 6000, h = .3, col = 0x79b04a, seed = 1, keep = []} = {}) {
  const r = rng(seed * 13 + 3), p = [], c = [], k = new THREE.Color(), nrm = [];
  for (let i = 0; i < n; i++) { const x = x0 + r() * (x1 - x0), z = z0 + r() * (z1 - z0); if (keep.some(([a, b, q]) => Math.hypot(x - a, z - b) < q)) continue;
    const a = r() * 3.14, w = h * .09, dx = Math.cos(a) * w, dz = Math.sin(a) * w, hh = h * (.5 + r()); p.push(x - dx, 0, z - dz, x + dx, 0, z + dz, x + (r() - .5) * hh * .7, hh, z + (r() - .5) * hh * .7);
    k.set(col).offsetHSL((r() - .5) * .04, 0, (r() - .5) * .14); for (let q = 0; q < 3; q++) { const f = q === 2 ? 1.2 : .55; c.push(k.r * f, k.g * f, k.b * f); nrm.push(0, 1, 0); } }
  const geo = new THREE.BufferGeometry(); geo.setAttribute('position', new THREE.Float32BufferAttribute(p, 3)); geo.setAttribute('color', new THREE.Float32BufferAttribute(c, 3)); geo.setAttribute('normal', new THREE.Float32BufferAttribute(nrm, 3));
  const m = new THREE.Mesh(geo, new THREE.MeshStandardMaterial({vertexColors: true, roughness: .8, side: THREE.DoubleSide})); m.receiveShadow = true; g.add(m); return m;
}
const exr = new EXRLoader(), envs = {};
/** Loads a photographed 360 sky: returns {tex, env} holders, filled in once loaded. */
export function env(renderer, sid) {
  return envs[sid] ||= (() => { const o = {tex: null, env: null};
    track(exr.loadAsync(`${LIB}skies/${sid}.exr`).then(t => { t.mapping = THREE.EquirectangularReflectionMapping; o.tex = t; const pm = new THREE.PMREMGenerator(renderer); o.env = pm.fromEquirectangular(t).texture; pm.dispose(); })); return o; })();
}
