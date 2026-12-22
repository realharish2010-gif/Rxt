// RXT 3D Reel kit: the shared toolbox every Reel scene is built with (see DIRECTOR.md).
// Renderer + lights + brand themes, 3D props (coins, the Coinu mascot, jar, crown, 3D text),
// kinetic-text helpers, and the per-frame finish (cut flash, shake, film grain).
// Everything is deterministic: a scene's frame(t) must draw the same picture for the same t.
import * as THREE from 'three';
import {RoomEnvironment} from 'three/addons/environments/RoomEnvironment.js';
import {RoundedBoxGeometry} from 'three/addons/geometries/RoundedBoxGeometry.js';
import {FontLoader} from 'three/addons/loaders/FontLoader.js';
import {TextGeometry} from 'three/addons/geometries/TextGeometry.js';
import {EffectComposer} from 'three/addons/postprocessing/EffectComposer.js';
import {RenderPass} from 'three/addons/postprocessing/RenderPass.js';
import {UnrealBloomPass} from 'three/addons/postprocessing/UnrealBloomPass.js';
import {BokehPass} from 'three/addons/postprocessing/BokehPass.js';
import {OutputPass} from 'three/addons/postprocessing/OutputPass.js';
import {ContactShadows} from './ao.js';

const W = 1080, H = 1920;
const $ = id => document.getElementById(id);
const stage = $('stage'), ui = $('ui');

// ------------------------------------------------------------------ renderer, lights, helpers
const renderer = new THREE.WebGLRenderer({antialias: true, preserveDrawingBuffer: true});
renderer.setSize(W, H); renderer.setPixelRatio(1);
renderer.toneMapping = THREE.ACESFilmicToneMapping; renderer.toneMappingExposure = 1.05;
renderer.shadowMap.enabled = true; renderer.shadowMap.type = THREE.PCFSoftShadowMap;
stage.prepend(renderer.domElement);
const scene = new THREE.Scene();
scene.environment = new THREE.PMREMGenerator(renderer).fromScene(new RoomEnvironment(), 0.04).texture;
const cam = new THREE.PerspectiveCamera(38, W / H, 0.1, 200);
const hemi = new THREE.HemisphereLight(0xffffff, 0x0a3d28, 0.6); scene.add(hemi);
const key = new THREE.DirectionalLight(0xfff3d6, 2.6); key.position.set(6, 12, 9); key.castShadow = true;
key.shadow.mapSize.set(2048, 2048); key.shadow.normalBias = 0.02; key.shadow.bias = -0.0004;  // no shadow acne or peter-panning
Object.assign(key.shadow.camera, {left: -12, right: 12, top: 14, bottom: -10, near: 1, far: 45});
scene.add(key);
const rim = new THREE.DirectionalLight(0x7dffc4, 1.3); rim.position.set(-8, 4, -6); scene.add(rim);
const floorMat = new THREE.ShadowMaterial({opacity: 0.35});
const floor = new THREE.Mesh(new THREE.CircleGeometry(40, 64), floorMat);
floor.rotation.x = -Math.PI / 2; floor.receiveShadow = true; scene.add(floor);

let seed = 7;
export const setSeed = s => { seed = s >>> 0 || 7; };
const rnd = () => ((seed = (seed * 16807) % 2147483647) - 1) / 2147483646;
const cl = (x, a, b) => Math.min(Math.max((x - a) / (b - a), 0), 1);
const ease = x => 1 - Math.pow(1 - cl(x, 0, 1), 3);
const eio = x => { x = cl(x, 0, 1); return x < .5 ? 4 * x * x * x : 1 - Math.pow(-2 * x + 2, 3) / 2; };
const back = x => { x = cl(x, 0, 1); const c1 = 1.9, c3 = c1 + 1; return 1 + c3 * Math.pow(x - 1, 3) + c1 * Math.pow(x - 1, 2); };
const elastic = x => { x = cl(x, 0, 1); return x === 0 || x === 1 ? x : Math.pow(2, -10 * x) * Math.sin((x * 10 - .75) * 2.094) + 1; };
const fmt = (v, pre = '', suf = '') => {
  const n = Math.abs(v) < 10 && v % 1 ? v.toFixed(1) : Math.round(v).toLocaleString('en-IN');
  return `${pre || ''}${n}${suf || ''}`;
};
// size a big number so its longest value fits the width
const numSize = (e, v, pre = '') => { const n = fmt(v, pre).length; e.style.fontSize = (n <= 6 ? 200 : n <= 8 ? 175 : n <= 10 ? 150 : 128) + 'px'; };
// big numbers: a worded suffix (" months") goes on a smaller line so the number never wraps
const numHTML = (v, pre = '', suf = '') => /[a-z]/i.test(suf || '')
  ? `${esc(fmt(v, pre))}<small>${esc(String(suf).trim())}</small>` : esc(fmt(v, pre, suf));

// ------------------------------------------------------------------ themes (brand colours)
const THEMES = {
  green: {stops: ['#0e8052', '#06512f', '#021f14'], ui: 'dark', shadow: .45, rim: 0x7dffc4},
  night: {stops: ['#14402f', '#081d15', '#020806'], ui: 'dark', shadow: .5, rim: 0x9affd0},
  cream: {stops: ['#FFFDF5', '#F7EEDA', '#E6D6B0'], ui: 'light', shadow: .22, rim: 0xffe7a3},
  mint:  {stops: ['#EFFFF7', '#C6F1DB', '#86D3AE'], ui: 'light', shadow: .22, rim: 0xffffff},
  gold:  {stops: ['#FFE98F', '#F2C94C', '#D49B17'], ui: 'light', shadow: .25, rim: 0xffffff},
};
for (const th of Object.values(THEMES)) {
  const c = document.createElement('canvas'); c.width = 4; c.height = 512; const g = c.getContext('2d');
  const gr = g.createLinearGradient(0, 0, 0, 512);
  th.stops.forEach((s, i) => gr.addColorStop(i / (th.stops.length - 1), s));
  g.fillStyle = gr; g.fillRect(0, 0, 4, 512);
  th.tex = new THREE.CanvasTexture(c); th.tex.colorSpace = THREE.SRGBColorSpace;
}

// ------------------------------------------------------------------ materials and props
const M = {
  gold: new THREE.MeshStandardMaterial({color: 0xF2C94C, metalness: 1, roughness: .26}),
  goldDark: new THREE.MeshStandardMaterial({color: 0xd9a92a, metalness: 1, roughness: .34}),
  green: new THREE.MeshStandardMaterial({color: 0x10a56b, metalness: .2, roughness: .25}),
  deep: new THREE.MeshStandardMaterial({color: 0x087A50, metalness: .3, roughness: .3}),
  white: new THREE.MeshStandardMaterial({color: 0xf6f8f6, metalness: .05, roughness: .3}),
  mint: new THREE.MeshStandardMaterial({color: 0x7fe0b0, metalness: .1, roughness: .3}),
  red: new THREE.MeshStandardMaterial({color: 0xff4d4d, metalness: .1, roughness: .35}),
  black: new THREE.MeshStandardMaterial({color: 0x15181a, metalness: .6, roughness: .25}),
  glove: new THREE.MeshStandardMaterial({color: 0xffffff, metalness: 0, roughness: .5}),
  glass: new THREE.MeshPhysicalMaterial({color: 0xffffff, roughness: .05, transmission: 1, thickness: .4, ior: 1.4, side: THREE.DoubleSide}),
};
function canvasTex(w, h, draw) {
  const c = document.createElement('canvas'); c.width = w; c.height = h; const g = c.getContext('2d');
  draw(g, w, h); const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8;
  t.userData = {canvas: c, g}; return t;
}
const rupeeTex = canvasTex(512, 512, g => {
  g.fillStyle = '#F2C94C'; g.fillRect(0, 0, 512, 512);
  g.strokeStyle = '#b88a1c'; g.lineWidth = 18; g.beginPath(); g.arc(256, 256, 214, 0, 7); g.stroke();
  g.lineWidth = 5; g.beginPath(); g.arc(256, 256, 190, 0, 7); g.stroke();
  g.fillStyle = '#a87a12'; g.font = 'bold 270px "DejaVu Sans", sans-serif'; g.textAlign = 'center'; g.textBaseline = 'middle';
  g.fillText('₹', 256, 272);
});
M.face = new THREE.MeshStandardMaterial({map: rupeeTex, metalness: 1, roughness: .3, bumpMap: rupeeTex, bumpScale: 2});
const coinGeo = new THREE.CylinderGeometry(1, 1, .16, 72);
function coin(s = 1) {
  const m = new THREE.Mesh(coinGeo, [M.goldDark, M.face, M.face]);
  m.scale.setScalar(s); m.castShadow = m.receiveShadow = true; return m;
}
function shadowed(m) { m.traverse(o => { if (o.isMesh) o.castShadow = o.receiveShadow = true; }); return m; }

// ---- the mascot: "Coinu", a gold rupee coin with a face, arms and moods
const MOODS = ['happy', 'excited', 'shocked', 'sad', 'cool', 'smirk', 'thinking', 'love'];
const faceCache = {};
const FACE_ROT = Math.PI / 2;
function drawFace(mood, blink) {
  const k = mood + (blink ? '_b' : '');
  if (faceCache[k]) return faceCache[k];
  const t = canvasTex(512, 512, g => {
    const gr = g.createRadialGradient(190, 160, 20, 256, 256, 330);
    gr.addColorStop(0, '#FFF2B0'); gr.addColorStop(.5, '#F4CB4E'); gr.addColorStop(1, '#C48C17');
    g.fillStyle = gr; g.fillRect(0, 0, 512, 512);
    g.strokeStyle = '#B9861A'; g.lineWidth = 22; g.beginPath(); g.arc(256, 256, 232, 0, 7); g.stroke();
    g.globalAlpha = .5; g.lineWidth = 6; g.beginPath(); g.arc(256, 256, 200, 0, 7); g.stroke(); g.globalAlpha = 1;
    const ink = '#2a1606';
    // cheeks
    if (!['sad', 'cool'].includes(mood)) {
      g.fillStyle = 'rgba(255,120,110,.45)';
      for (const x of [150, 362]) { g.beginPath(); g.ellipse(x, 300, 40, 24, 0, 0, 7); g.fill(); }
    }
    const ovalEye = (x, y, rx, ry, lx = 0, ly = 0) => {
      g.fillStyle = ink; g.beginPath(); g.ellipse(x + lx, y + ly, rx, ry, 0, 0, 7); g.fill();
      g.fillStyle = '#fff'; g.beginPath(); g.ellipse(x + lx - rx * .3, y + ly - ry * .4, rx * .32, ry * .26, 0, 0, 7); g.fill();
    };
    const closed = (x, y, up = true) => {
      g.strokeStyle = ink; g.lineWidth = 14; g.lineCap = 'round'; g.beginPath();
      up ? g.arc(x, y + 10, 30, Math.PI * 1.15, Math.PI * 1.85) : g.arc(x, y - 14, 30, Math.PI * .15, Math.PI * .85); g.stroke();
    };
    const E = [190, 322], ey = 215;
    if (blink && !['cool', 'love', 'excited'].includes(mood)) E.forEach(x => closed(x, ey, false));
    else if (mood === 'happy') E.forEach(x => ovalEye(x, ey, 26, 38));
    else if (mood === 'excited') E.forEach(x => { g.fillStyle = '#087A50'; g.font = '900 120px "DejaVu Sans", sans-serif'; g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillText('₹', x, ey + 6); });
    else if (mood === 'love') E.forEach(x => { g.fillStyle = '#ff3b5c'; g.beginPath(); const s = 34;
      g.moveTo(x, ey + s); g.bezierCurveTo(x - s * 2, ey - s * .2, x - s * .8, ey - s * 1.6, x, ey - s * .5);
      g.bezierCurveTo(x + s * .8, ey - s * 1.6, x + s * 2, ey - s * .2, x, ey + s); g.fill(); });
    else if (mood === 'shocked') E.forEach(x => {
      g.fillStyle = '#fff'; g.strokeStyle = ink; g.lineWidth = 8; g.beginPath(); g.ellipse(x, ey, 46, 56, 0, 0, 7); g.fill(); g.stroke();
      g.fillStyle = ink; g.beginPath(); g.arc(x, ey + 6, 16, 0, 7); g.fill(); });
    else if (mood === 'sad') { E.forEach(x => ovalEye(x, ey + 12, 22, 30, 0, 8));
      g.strokeStyle = ink; g.lineWidth = 12; g.lineCap = 'round';
      g.beginPath(); g.moveTo(150, 168); g.lineTo(220, 150); g.stroke(); g.beginPath(); g.moveTo(362, 168); g.lineTo(292, 150); g.stroke();
      g.fillStyle = '#6cc4ff'; g.beginPath(); g.moveTo(340, 262); g.quadraticCurveTo(318, 300, 340, 312); g.quadraticCurveTo(362, 300, 340, 262); g.fill(); }
    else if (mood === 'cool') { g.fillStyle = '#111';
      for (const x of E) { g.beginPath(); g.roundRect(x - 68, ey - 40, 136, 80, 24); g.fill(); }
      g.fillRect(250, ey - 30, 14, 14); g.fillStyle = 'rgba(255,255,255,.45)';
      for (const x of E) { g.beginPath(); g.moveTo(x - 40, ey - 30); g.lineTo(x - 10, ey - 30); g.lineTo(x - 40, ey + 20); g.fill(); } }
    else if (mood === 'smirk') { E.forEach(x => ovalEye(x, ey + 8, 26, 26));
      g.fillStyle = '#E9B83A'; E.forEach(x => g.fillRect(x - 40, ey - 40, 80, 38));
      g.strokeStyle = ink; g.lineWidth = 12; E.forEach(x => { g.beginPath(); g.moveTo(x - 36, ey - 2); g.lineTo(x + 36, ey - 2); g.stroke(); }); }
    else if (mood === 'thinking') { E.forEach(x => { g.fillStyle = '#fff'; g.strokeStyle = ink; g.lineWidth = 7;
      g.beginPath(); g.ellipse(x, ey, 36, 44, 0, 0, 7); g.fill(); g.stroke(); g.fillStyle = ink; g.beginPath(); g.arc(x + 14, ey - 16, 15, 0, 7); g.fill(); });
      g.strokeStyle = ink; g.lineWidth = 12; g.lineCap = 'round'; g.beginPath(); g.moveTo(290, 140); g.quadraticCurveTo(322, 122, 356, 140); g.stroke(); }
    // mouth
    g.lineCap = 'round'; g.strokeStyle = ink; g.fillStyle = '#5b1a10';
    const my = 320;
    if (['happy', 'excited', 'love'].includes(mood)) {
      g.beginPath(); g.moveTo(186, my); g.quadraticCurveTo(256, my + 4, 326, my); g.quadraticCurveTo(318, my + 92, 256, my + 94);
      g.quadraticCurveTo(194, my + 92, 186, my); g.fill();
      g.fillStyle = '#ff7b86'; g.beginPath(); g.ellipse(256, my + 66, 36, 20, 0, 0, 7); g.fill();
    } else if (mood === 'shocked') { g.beginPath(); g.ellipse(256, my + 36, 34, 44, 0, 0, 7); g.fill(); }
    else if (mood === 'sad') { g.lineWidth = 14; g.beginPath(); g.arc(256, my + 70, 52, Math.PI * 1.2, Math.PI * 1.8); g.stroke(); }
    else if (mood === 'cool' || mood === 'smirk') { g.lineWidth = 14; g.beginPath(); g.moveTo(206, my + 26); g.quadraticCurveTo(280, my + 40, 324, my); g.stroke(); }
    else { g.lineWidth = 13; g.beginPath(); g.moveTo(214, my + 30); g.quadraticCurveTo(236, my + 18, 256, my + 30); g.quadraticCurveTo(276, my + 42, 298, my + 30); g.stroke(); }
  });
  t.center.set(.5, .5); t.rotation = FACE_ROT;
  return faceCache[k] = t;
}
class Mascot {
  constructor(s = 1) {
    this.g = new THREE.Group(); this.root = new THREE.Group(); this.g.add(this.root);
    this.faceMat = new THREE.MeshStandardMaterial({metalness: .55, roughness: .38});
    const body = new THREE.Mesh(new THREE.CylinderGeometry(1, 1, .3, 72), [M.goldDark, this.faceMat, M.face]);
    body.rotation.x = Math.PI / 2; this.root.add(body);
    this.arms = [-1, 1].map(sd => {
      const p = new THREE.Group(); p.position.set(sd * .98, -.15, 0);
      const arm = new THREE.Mesh(new THREE.CapsuleGeometry(.09, .55, 6, 12), M.gold); arm.position.y = -.36; p.add(arm);
      const hand = new THREE.Mesh(new THREE.SphereGeometry(.17, 20, 16), M.glove); hand.position.y = -.72; p.add(hand);
      this.root.add(p); return p;
    });
    this.legs = [-1, 1].map(sd => {
      const l = new THREE.Mesh(new THREE.CapsuleGeometry(.09, .32, 6, 12), M.gold); l.position.set(sd * .38, -1.12, 0); this.root.add(l);
      const f = new THREE.Mesh(new THREE.SphereGeometry(.2, 20, 12, 0, 7, 0, Math.PI / 2), M.deep); f.position.set(sd * .38, -1.38, .06); f.scale.set(1, .8, 1.4); this.root.add(f);
      return l;
    });
    shadowed(this.g); this.g.scale.setScalar(s); this.set('happy', 0);
  }
  set(mood, t, blinkSeed = 0) {
    const ph = (t + blinkSeed) % 3.1; const blink = ph > 2.95;
    const tex = drawFace(MOODS.includes(mood) ? mood : 'happy', blink);
    if (this.faceMat.map !== tex) { this.faceMat.map = tex; this.faceMat.needsUpdate = true; }
  }
  pose(t, {wave = 0, up = 0, bob = 1} = {}) {
    // idle bounce, plus wave (right arm) or both arms up (excited / shocked)
    this.root.position.y = Math.abs(Math.sin(t * 4.2)) * .12 * bob;
    this.root.rotation.z = Math.sin(t * 2.1) * .05 * bob;
    const sw = Math.sin(t * 9) * .5;
    this.arms[0].rotation.z = -.25 - up * 2.4 + Math.sin(t * 3) * .08;
    this.arms[1].rotation.z = .25 + up * 2.4 + wave * (2.3 + sw) - Math.sin(t * 3) * .08;
    this.legs.forEach((l, i) => l.rotation.z = Math.sin(t * 8 + i * 3) * .12 * bob);
  }
}

// ---- other props
function jarMesh() {
  const g = new THREE.Group(); const pts = [];
  for (let i = 0; i <= 20; i++) { const y = i / 20 * 6; let r = 2.4; if (y > 5.1) r = 2.4 - (y - 5.1) * .7; if (y < .3) r = 2.4 - (.3 - y) * 1.5; pts.push(new THREE.Vector2(r, y)); }
  g.add(new THREE.Mesh(new THREE.LatheGeometry(pts, 72), M.glass));
  const lid = new THREE.Mesh(new THREE.CylinderGeometry(1.95, 1.95, .45, 64), M.deep); lid.position.y = 6.25; lid.castShadow = true; g.add(lid);
  g.userData.lid = lid;
  const coins = [];
  for (let i = 0; i < 70; i++) {
    const c = coin(.62); const layer = Math.floor(i / 7), k = i % 7; const a = k / 7 * Math.PI * 2 + layer * .7; const rr = k === 0 ? 0 : 1.35;
    c.userData = {tx: Math.cos(a) * rr + (rnd() - .5) * .2, tz: Math.sin(a) * rr + (rnd() - .5) * .2, ty: .25 + layer * .36,
                  rx: (rnd() - .5) * .6, rz: (rnd() - .5) * .6, ry: rnd() * 6, sx: (rnd() - .5) * 5, sz: (rnd() - .5) * 4};
    g.add(c); coins.push(c);
  }
  g.userData.coins = coins; return g;
}
let font3d = null;
const fontP = new Promise(r => new FontLoader().load(new URL('./node_modules/three/examples/fonts/helvetiker_bold.typeface.json', import.meta.url).href, f => { font3d = f; r(); }));
function text3d(str, size = 1.7, depth = .6) {
  const geo = new TextGeometry(str, {font: font3d, size, depth, curveSegments: 12, bevelEnabled: true, bevelThickness: .12, bevelSize: .07, bevelSegments: 5});
  geo.center(); const m = new THREE.Mesh(geo, [M.gold, M.goldDark]); m.castShadow = true; return m;
}
function crownMesh() {
  const g = new THREE.Group();
  const band = new THREE.Mesh(new THREE.CylinderGeometry(.62, .55, .42, 40, 1, true), M.gold); g.add(band);
  for (let i = 0; i < 5; i++) { const a = i / 5 * Math.PI * 2; const c = new THREE.Mesh(new THREE.ConeGeometry(.17, .5, 16), M.gold);
    c.position.set(Math.cos(a) * .55, .42, Math.sin(a) * .55); g.add(c);
    const j = new THREE.Mesh(new THREE.SphereGeometry(.08, 12, 10), i % 2 ? M.red : M.green); j.position.set(Math.cos(a) * .6, 0, Math.sin(a) * .6); g.add(j); }
  return shadowed(g);
}

// ------------------------------------------------------------------ text overlays
function el(tag, cls, parent, html) { const e = document.createElement(tag); if (cls) e.className = cls; if (html != null) e.innerHTML = html; parent && parent.appendChild(e); return e; }
const esc = s => String(s ?? '').replace(/[&<>"]/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;'}[c]));
function wordsHTML(text, accent) {
  const acc = String(accent || '').toLowerCase().split(/\s+/).map(w => w.replace(/[^\p{L}\p{N}₹%]/gu, '')).filter(Boolean);
  return String(text || '').split(/\s+/).filter(Boolean).map(w => {
    const bare = w.toLowerCase().replace(/[^\p{L}\p{N}₹%]/gu, '');
    return `<span class="w${acc.includes(bare) ? ' acc' : ''}">${esc(w)}</span>`;
  }).join(' ');
}
// pop words in one after another starting at `start` (seconds into the block)
function popWords(root, lt, start, per = .07) {
  root.querySelectorAll('.w').forEach((w, i) => {
    const p = cl(lt, start + i * per, start + i * per + .28);
    w.style.opacity = Math.min(1, p * 2.5);
    w.style.transform = `translateY(${(1 - ease(p)) * 40}px) scale(${.6 + .4 * back(p)})`;
  });
}
function fade(e, lt, a, b = 99, dy = 50) {
  const i = ease(cl(lt, a, a + .3)), o = 1 - cl(lt, b - .25, b);
  e.style.opacity = Math.min(i, o); e.style.transform = (e.dataset.base || '') + ` translateY(${(1 - i) * dy}px) scale(${.92 + .08 * back(cl(lt, a, a + .35))})`;
}
function fit(e, maxH, minPx = 40) {
  let fs = parseFloat(getComputedStyle(e).fontSize);
  while ((e.scrollHeight > maxH || e.scrollWidth > e.clientWidth + 2) && fs > minPx) { fs -= 3; e.style.fontSize = fs + 'px'; }
}
const proj = new THREE.Vector3();
function pin(e, x, y, z, dy = 0) {
  proj.set(x, y, z).project(cam);
  e.style.left = ((proj.x + 1) / 2 * W) + 'px'; e.style.top = ((1 - proj.y) / 2 * H + dy) + 'px';
}
function headline(b, text, accent, kicker, top = 200, maxH = 420) {
  const box = el('div', 'top', b.dom); box.style.top = top + 'px';
  if (kicker) el('div', 'kick', box, esc(kicker));
  const h = el('div', 'head', box, wordsHTML(text, accent));
  b.fits.push(() => fit(h, maxH));
  return box;
}
function caption(b, text, accent, top) {
  const c = el('div', 'cap', b.dom); c.style.top = top + 'px';
  el('span', 'box', c, wordsHTML(text, accent));
  return c;
}

// ------------------------------------------------------------------ per-frame finish
const flashEl = $('flash');
const gc = $('grain').getContext('2d'); const gimg = gc.createImageData(540, 960);
function grain(f) { let s = (f * 9301 + 49297) % 233280; for (let i = 0; i < gimg.data.length; i += 4) { s = (s * 9301 + 49297) % 233280; const v = s / 233280 * 255; gimg.data[i] = gimg.data[i + 1] = gimg.data[i + 2] = v; gimg.data[i + 3] = 255; } gc.putImageData(gimg, 0, 0); }
let fx = {flash: 0, shake: 0};
/** white flash over the frame this frame (0..1), e.g. on a cut */
export const flash = a => { fx.flash = Math.max(fx.flash, a); };
/** camera-shake the whole frame this frame (0..1), e.g. on an impact */
export const shake = a => { fx.shake = Math.max(fx.shake, a); };
/** background, floor shadow and rim light for a brand theme: green | night | cream | mint | gold */
export function setTheme(name) {
  const th = THEMES[name] || THEMES.green;
  scene.background = th.tex; floorMat.opacity = th.shadow; rim.color.setHex(th.rim);
  $('brand').style.color = th.ui === 'dark' ? '#fff' : '#0b2a1c';
  return th;
}
/** shows the small "RXT • FINANCIAL HEALTH CLINIC" line at the top (on by default) */
export const showBrand = on => { $('brand').style.display = on ? '' : 'none'; };
export function beginFrame() { fx = {flash: 0, shake: 0}; cam.fov = 38; }
// ---- optional film finish: bloom (glow on bright gold, lights, confetti) and depth of field
let composer = null, bloomPass = null, bokehPass = null;
/** post({bloom: 0..1.5, threshold: .75, dof: false}) once at build time turns on the film finish
 *  (ao: soft contact shadows, 0 turns them off).
 *  Change it per shot from frame(t) with post.bloom(v) and post.focus(distance, aperture). */
export function post({bloom = .45, threshold = .78, radius = .5, dof = false, focus = 12, aperture = .0006, maxblur = .006, ao = .9} = {}) {
  // the composer's own target, half-float (bloom sees real highlight energy) with 4x MSAA so edges
  // stay anti-aliased like the plain renderer's (a default composer target has no MSAA)
  const rt = new THREE.WebGLRenderTarget(W, H, {type: THREE.HalfFloatType, samples: 4});
  composer = new EffectComposer(renderer, rt); composer.setPixelRatio(1); composer.setSize(W, H);
  composer.addPass(new RenderPass(scene, cam));
  if (ao) composer.addPass(new ContactShadows(scene, cam, W / 2, H / 2, {strength: ao}));   // soft shade in corners and under objects
  if (dof) { bokehPass = new BokehPass(scene, cam, {focus, aperture, maxblur}); composer.addPass(bokehPass); }
  bloomPass = new UnrealBloomPass(new THREE.Vector2(W / 2, H / 2), bloom, radius, threshold); composer.addPass(bloomPass);
  composer.addPass(new OutputPass());
}
post.bloom = v => { if (bloomPass) bloomPass.strength = v; };
post.focus = (d, a) => { if (bokehPass) { bokehPass.uniforms.focus.value = d; if (a != null) bokehPass.uniforms.aperture.value = a; } };
export function endFrame(t) {
  cam.updateProjectionMatrix();
  flashEl.style.opacity = Math.min(1, fx.flash) * .6;
  const sh = fx.shake; stage.style.transform = sh ? `translate(${Math.sin(t * 90) * 14 * sh}px,${Math.cos(t * 77) * 10 * sh}px)` : '';
  grain(Math.round(t * 30));
  draw();
}
/** Draws the 3D scene as it stands (cine.js also uses it for the second picture of a blend). */
export function draw() { cam.updateProjectionMatrix(); composer ? composer.render() : renderer.render(scene, cam); }
/** an HTML overlay layer for one shot: {dom, fits, show(on)}; theme 'dark' = white text, 'light' = dark green text */
export function layer(theme = 'dark') {
  const dom = el('div', 'blk ' + (theme === 'light' ? 'light' : 'dark'), ui);
  return {dom, fits: [], show(on) { dom.classList.toggle('on', !!on); }, fit() { const was = dom.classList.contains('on'); dom.classList.add('on'); this.fits.forEach(f => f()); dom.classList.toggle('on', was); }};
}
/** fonts and the 3D font loaded; call before building anything with text */
export async function ready() {
  await document.fonts.load('800 60px Inter'); await document.fonts.load('400 60px "Archivo Black"'); await document.fonts.ready; await fontP;
}

export {THREE, W, H, $, stage, ui, renderer, scene, cam, hemi, key, rim, floor, floorMat, rnd, cl, ease, eio, back, elastic, fmt, numSize, numHTML,
  THEMES, M, canvasTex, coin, coinGeo, shadowed, MOODS, drawFace, Mascot, jarMesh, text3d, crownMesh,
  el, esc, wordsHTML, popWords, fade, fit, pin, headline, caption, RoundedBoxGeometry, TextGeometry};
