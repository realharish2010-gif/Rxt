// 3D for Analytics: one stack of gold coins per post.
// The chart draws straight into its own WebGL canvas on the page. (It used to draw on a hidden canvas and copy the
// picture across, but that copy made the browser wait for the graphics card every frame.)
// Decoration only: if WebGL is missing, the flat chart stays. Stops when the tab is hidden or the chart is off screen.
// People who ask for less motion get still frames.
import * as THREE from "/vendor/three.module.min.js";

const reduce = window.matchMedia("(prefers-reduced-motion: reduce)");
const fine = window.matchMedia("(hover: hover) and (pointer: fine)");
const still = () => reduce.matches;


let ok = null, M = null;        // WebGL works? shared materials (created on first use)
const views = new Map();        // key -> View
let running = false, raf = 0, last = 0, elapsed = 0;

function init() {
  if (ok !== null) return ok;
  const test = document.createElement("canvas");
  ok = !!(test.getContext("webgl2") || test.getContext("webgl"));
  if (!ok) { console.warn("3D off: no WebGL"); return false; }
  M = materials();
  return true;
}
function makeRenderer(canvas) {
  const r = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: true, premultipliedAlpha: true, powerPreference: "low-power" });
  if (!r.getContext()) throw new Error("no WebGL");
  r.outputColorSpace = THREE.SRGBColorSpace;
  r.toneMapping = THREE.ACESFilmicToneMapping;
  r.toneMappingExposure = 1.05;
  r.setClearColor(0x000000, 0);
  r.setPixelRatio(1);                  // views work in device pixels themselves
  return r;
}

// ================================================================== a view: one scene drawn into one box

class View {
  constructor(key, box, build, { fov = 30, fit = 1.35, dist = null } = {}) {
    this.key = key; this.box = box;
    this.cv = document.createElement("canvas");
    this.cv.setAttribute("aria-hidden", "true");
    this.renderer = makeRenderer(this.cv);
    this.env = studioEnvironment(this.renderer);
    this.cv.addEventListener("webglcontextlost", (e) => { e.preventDefault(); this.box.classList.remove("is-live"); });
    box.appendChild(this.cv);
    this.scene = new THREE.Scene();
    this.scene.environment = this.env;
    addLights(this.scene);
    this.camera = new THREE.PerspectiveCamera(fov, 1, 0.1, 200);
    this.fit = fit; this.dist = dist;
    this.t = 0; this.w = 0; this.h = 0; this.visible = true; this.dirty = true;
    this.pointer = new THREE.Vector2(); this.look = new THREE.Vector2();
    const made = build(this);
    this.root = made.root; this.update = made.update || (() => {}); this.onSize = made.onSize;
    this.scene.add(this.root);
    this.io = new IntersectionObserver(([e]) => { this.visible = e.isIntersecting; kick(); });
    this.io.observe(box);
    this.ro = new ResizeObserver(() => { this.size(); kick(); });
    this.ro.observe(box);
    this.size();
  }
  attach(box) {                              // the page re-rendered: move into the new box, keep the scene
    if (box === this.box) return;
    this.io.unobserve(this.box); this.ro.unobserve(this.box);
    this.box = box; box.appendChild(this.cv);
    this.io.observe(box); this.ro.observe(box);
    this.size(); this.dirty = true;
  }
  size() {
    // 1.5x is as sharp as the eye can tell on these small, soft-lit pieces, and ~45% fewer pixels than 2x
    const dpr = Math.min(window.devicePixelRatio || 1, 1.5) * quality;
    const r = this.box.getBoundingClientRect();
    this.cssW = r.width; this.cssH = r.height;
    this.w = Math.max(1, Math.round(r.width * dpr)); this.h = Math.max(1, Math.round(r.height * dpr));
    if (this.cv.width !== this.w || this.cv.height !== this.h) this.renderer.setSize(this.w, this.h, false);
    this.camera.aspect = this.w / this.h;
    if (this.onSize) this.onSize(this);
    else {
      // frame a sphere of radius `fit` so it fills the box either way round
      const vf = THREE.MathUtils.degToRad(this.camera.fov / 2);
      const hf = Math.atan(Math.tan(vf) * this.camera.aspect);
      const d = this.fit / Math.sin(Math.min(vf, hf));
      this.camera.position.set(0, 0, d);
      this.camera.lookAt(0, 0, 0);
    }
    this.camera.updateProjectionMatrix();
    this.dirty = true;
  }
  live() { return this.visible && this.box.isConnected && this.cssW > 0; }
  draw() {
    this.renderer.render(this.scene, this.camera);
    if (!this.box.classList.contains("is-live")) {
      this.box.classList.add("is-live");
      if (this.key === "chart") this.box.closest(".card")?.classList.add("chart-3d-on");
    }
    this.dirty = false;
  }
  dispose() {
    this.io.disconnect(); this.ro.disconnect(); this.cv.remove();
    this.env.dispose(); this.renderer.dispose(); this.renderer.forceContextLoss();
    this.root.traverse((o) => { if (o.geometry && !o.geometry.userData.shared) o.geometry.dispose(); });
  }
}

// The chart moves slowly, so 30 frames a second looks the same as 60 and halves the
// work. If the computer still can't keep up (frames keep running late), the 3D drops to a lower
// resolution once or twice: it looks a touch softer instead of making the whole page stutter.
const STEP = 1 / 30;
let acc = 0, quality = 1, slow = 0, seen = 0;
function frame(now) {
  raf = running ? requestAnimationFrame(frame) : 0;
  const dt = Math.min(0.1, (now - (last || now)) / 1000); last = now;
  acc += dt;
  if (acc < STEP - 0.004) return;
  const step = Math.min(0.05, acc);
  acc = acc > STEP * 3 ? 0 : acc % STEP;
  elapsed += step;
  seen++; if (step > STEP * 1.6) slow++;
  if (seen >= 60) {                              // every ~2 s: more than a third of frames late?
    if (slow > 20 && quality > 0.6) { quality = quality > 0.8 ? 0.75 : 0.55; for (const v of views.values()) v.size(); }
    seen = slow = 0;
  }
  renderAll(step);
}
function renderAll(dt) {
  const list = [...views.values()].filter((v) => v.live());
  if (!list.length) return;
  for (const v of list) {
    if (still()) { if (!v.dirty) continue; v.update(v.t = 99, 0, true); }
    else {
      v.t += dt;
      v.look.lerp(v.pointer, Math.min(1, dt * 4));
      v.update(v.t, dt, false);
    }
    v.draw();
  }
}
function kick() {
  if (!ok) return;
  const on = document.body.classList.contains("app") && !document.hidden && [...views.values()].some((v) => v.live());
  if (on && !still()) {
    if (!running) { running = true; last = 0; raf = requestAnimationFrame(frame); }
  } else {
    if (running) { running = false; cancelAnimationFrame(raf); raf = 0; }
    if (on) renderAll(0);                        // still frames for reduced motion
  }
}
document.addEventListener("visibilitychange", kick);
reduce.addEventListener?.("change", () => { for (const v of views.values()) v.dirty = true; kick(); });
// mouse moves are handled once per frame at most, not for every event (they can come 2-4 times a frame)
let moveEv = null, moveRaf = 0;
window.addEventListener("pointermove", (e) => {
  if (e.pointerType !== "mouse") return;
  moveEv = e;
  if (!moveRaf) moveRaf = requestAnimationFrame(() => { moveRaf = 0; onPointer(moveEv); });
}, { passive: true });
function onPointer(e) {
  for (const v of views.values()) {
    if (!v.live()) continue;
    const r = v.box.getBoundingClientRect();
    // the chart leans gently toward the mouse anywhere on the page
    v.pointer.set(THREE.MathUtils.clamp(((e.clientX - (r.left + r.width / 2)) / innerWidth) * 2, -1, 1),
      THREE.MathUtils.clamp((-(e.clientY - (r.top + r.height / 2)) / innerHeight) * 2, -1, 1));
    if (v.onMove) v.onMove(e, r);
  }
}


// ================================================================== Analytics: one stack of gold coins per post

let chartReq = null;
function mountChart() {
  const req = window.rxtChart3d;
  if (!req || !req.el || !req.el.isConnected) return;
  if (!init()) return;
  const flat = req.el;                       // the flat SVG chart; it stays for screen readers and the "Flat" view
  const card = flat.closest(".card");
  let box = card.querySelector(".chart3d");
  if (!box) {
    box = document.createElement("div");
    box.className = "chart3d";
    flat.before(box);
    const head = card.querySelector(".card-head");
    const seg = document.createElement("div");
    seg.className = "seg seg-sm chart3d-seg";
    seg.setAttribute("aria-label", "Chart style");
    seg.innerHTML = '<button type="button" data-v="3d" class="on">3D</button><button type="button" data-v="flat">Flat</button>';
    head.appendChild(seg);
    seg.addEventListener("click", (e) => {
      const b = e.target.closest("button"); if (!b) return;
      const flatOn = b.dataset.v === "flat";
      try { localStorage.setItem("rxt-chart", flatOn ? "flat" : "3d"); } catch {}
      setFlat(card, flatOn);
    });
    let pref = "3d"; try { pref = localStorage.getItem("rxt-chart") || "3d"; } catch {}
    setFlat(card, pref === "flat");
  }
  let v = views.get("chart");
  if (v && v.box !== box) { v.dispose(); views.delete("chart"); v = null; }
  if (!v) {
    try { v = new View("chart", box, coinChart, { fov: 20 }); } catch (e) { console.warn("3D off:", e); return; }
    views.set("chart", v);
  }
  v.setData(req);
  kick();
}
function setFlat(card, flatOn) {
  card.classList.toggle("chart-flat", flatOn);
  card.querySelectorAll(".chart3d-seg button").forEach((x) => x.classList.toggle("on", (x.dataset.v === "flat") === flatOn));
  for (const v of views.values()) v.dirty = true;
  kick();
}

function coinChart(v) {
  const root = new THREE.Group(), tilt = new THREE.Group();
  root.add(tilt);
  const WW = 16, HH = 4.6;                    // world size of the chart
  // a dark, glossy plinth the stacks stand on, and faint gold lines at the tick values
  const plinth = new THREE.Mesh(extrude(roundedRect(WW + 1.2, 2.4, 0.3), 0.22, 0.05), M.plinth);
  plinth.rotation.x = -Math.PI / 2; plinth.position.y = -0.24;
  tilt.add(plinth);
  const lineMat = new THREE.MeshBasicMaterial({ color: 0xf2c94c, transparent: true, opacity: 0.18, depthWrite: false });
  const lines = [0, 1, 2].map(() => { const l = new THREE.Mesh(new THREE.PlaneGeometry(WW + 0.6, 0.012), lineMat); l.position.z = -0.75; tilt.add(l); return l; });
  const labels = document.createElement("div"); labels.className = "chart3d-ticks"; v.box.appendChild(labels);

  let mesh = null, stacks = [], data = null, hover = -1, buildT = 0, n = 0, coinR = 0.3, th = 0.06, maxCoins = 0;
  const dummy = new THREE.Object3D(), col = new THREE.Color();

  v.setData = (req) => {
    data = req;
    n = req.values.length;
    const sp = WW / Math.max(n, 1);
    coinR = Math.min(0.46, sp * 0.42);
    th = Math.max(coinR * 0.2, HH / 46);     // at most ~46 coins in the tallest stack
    const max = req.max || Math.max(...req.values, 1);
    stacks = req.values.map((val, i) => {
      const h = Math.max(0, val / max) * HH;
      const full = Math.floor(h / th), rest = h / th - full;
      const count = full + (rest > 0.08 ? 1 : 0);
      return { x: -WW / 2 + sp * (i + 0.5), h, count, rest: rest > 0.08 ? rest : 1, seed: i * 7.13 };
    });
    const total = stacks.reduce((s, x) => s + x.count, 0);
    maxCoins = Math.max(...stacks.map((s) => s.count), 1);
    if (mesh) { tilt.remove(mesh); mesh.dispose(); }
    mesh = new THREE.InstancedMesh(M.coinGeo, [M.coinEdge, M.coinFace, M.coinFace], Math.max(1, total));
    mesh.count = total;
    mesh.instanceMatrix.setUsage(THREE.DynamicDrawUsage);
    for (let i = 0; i < total; i++) mesh.setColorAt(i, col.setRGB(1, 1, 1));
    tilt.add(mesh);
    lines.forEach((l, i) => { l.position.y = (HH * i) / 2; });
    labels.innerHTML = req.ticks.map((t) => `<span>${t}</span>`).join("");
    buildT = 0; hover = -1;
    v.t = 0; v.dirty = true;
    place(still() ? 99 : 0);
    v.onSize(v);
  };

  function place(t) {
    if (!mesh) return;
    let idx = 0;
    stacks.forEach((s, i) => {
      const lift = i === hover ? 0.12 : 0;
      for (let j = 0; j < s.count; j++) {
        const start = i * (1.1 / Math.max(n, 1)) + j * (0.9 / maxCoins);   // left to right, bottom to top
        const p = Math.min(1, Math.max(0, (t - start) / 0.45));
        const drop = (1 - bounce(p)) * 2.2;
        const last = j === s.count - 1;
        const tk = last ? th * s.rest : th;
        const y = j * th + tk / 2 + drop + lift;
        const wob = Math.sin(s.seed + j * 1.7) * 0.025 * coinR;
        dummy.position.set(s.x + wob, y, Math.cos(s.seed + j * 2.3) * 0.02 * coinR);
        dummy.rotation.set(0, (s.seed + j) * 0.9, Math.sin(s.seed * 3 + j) * 0.03);
        dummy.scale.set(coinR / 0.25, (tk * 0.96) / 0.05, coinR / 0.25);
        if (p <= 0) dummy.scale.setScalar(0.00001);
        dummy.updateMatrix();
        mesh.setMatrixAt(idx, dummy.matrix);
        const dim = hover >= 0 && i !== hover ? 0.2 : i === hover ? 1.5 : 1;
        mesh.setColorAt(idx, col.setRGB(dim, dim, dim));
        idx++;
      }
    });
    mesh.instanceMatrix.needsUpdate = true;
    if (mesh.instanceColor) mesh.instanceColor.needsUpdate = true;
  }

  v.onSize = (v) => {
    const cam = v.camera;
    // look from the front and a little above; fit the chart's width (and height) in the box
    const vf = THREE.MathUtils.degToRad(cam.fov / 2);
    const needW = WW + 3.4, needH = HH + 1.2;     // room on the left for the value labels
    const dW = (needW / 2) / (Math.tan(vf) * cam.aspect), dH = (needH / 2) / Math.tan(vf);
    const d = Math.max(dW, dH) + 1.2;
    const el = THREE.MathUtils.degToRad(13);
    cam.position.set(-0.6, HH * 0.45 + Math.sin(el) * d, Math.cos(el) * d);
    cam.lookAt(-0.6, HH * 0.42, 0);
    cam.updateProjectionMatrix();
    placeLabels();
  };
  const tmp = new THREE.Vector3();
  function placeLabels() {
    if (!data) return;
    v.camera.updateMatrixWorld();
    [...labels.children].forEach((s, i) => {
      tmp.set(-WW / 2 - 0.35, (HH * i) / 2, -0.75).applyMatrix4(tilt.matrixWorld).project(v.camera);
      s.style.transform = `translate(${((tmp.x + 1) / 2) * v.cssW}px, ${((1 - tmp.y) / 2) * v.cssH}px) translate(-100%, -50%)`;
    });
  }

  // hover: the stack under the mouse lifts and brightens, the rest dim, and the tooltip shows its numbers
  const tip = document.getElementById("tooltip");
  v.onMove = (e, r) => {
    if (!data || !fine.matches || v.box.closest(".chart-flat")) return;
    const inside = e.clientX >= r.left && e.clientX <= r.right && e.clientY >= r.top && e.clientY <= r.bottom;
    let best = -1;
    if (inside) {
      let bd = Infinity;
      stacks.forEach((s, i) => {
        tmp.set(s.x, s.h / 2, 0).applyMatrix4(tilt.matrixWorld).project(v.camera);
        const sx = r.left + ((tmp.x + 1) / 2) * r.width;
        const d = Math.abs(sx - e.clientX);
        if (d < bd) { bd = d; best = i; }
      });
      const colW = r.width / Math.max(n, 1);
      if (bd > Math.max(colW, 14)) best = -1;
    }
    if (best !== hover) { hover = best; v.dirty = true; if (still()) kick(); }
    if (!tip) return;
    if (best >= 0) {
      tip.innerHTML = data.tips[best];
      tip.hidden = false;
      tip.dataset.from3d = "1";
      const tr = tip.getBoundingClientRect();
      let x = e.clientX + 14, y = e.clientY + 14;
      if (x + tr.width > innerWidth - 8) x = e.clientX - tr.width - 14;
      if (y + tr.height > innerHeight - 8) y = e.clientY - tr.height - 14;
      tip.style.left = `${Math.max(8, x)}px`; tip.style.top = `${Math.max(8, y)}px`;
    } else if (tip.dataset.from3d) { tip.hidden = true; delete tip.dataset.from3d; }
  };
  v.box.addEventListener("pointerleave", () => {
    if (hover !== -1) { hover = -1; v.dirty = true; kick(); }
    if (tip && tip.dataset.from3d) { tip.hidden = true; delete tip.dataset.from3d; }
  });

  return {
    root, onSize: v.onSize,
    update(t, dt, isStill) {
      if (!isStill) buildT = t;
      place(isStill ? 99 : buildT);
      tilt.rotation.y = isStill ? 0 : v.look.x * 0.12;
      tilt.rotation.x = isStill ? 0 : -v.look.y * 0.04;
      root.updateMatrixWorld();
      placeLabels();
    },
  };
}
function bounce(p) {
  if (p >= 1) return 1;
  const n1 = 7.5625, d1 = 2.75;
  if (p < 1 / d1) return n1 * p * p;
  if (p < 2 / d1) return n1 * (p -= 1.5 / d1) * p + 0.75;
  if (p < 2.5 / d1) return n1 * (p -= 2.25 / d1) * p + 0.9375;
  return n1 * (p -= 2.625 / d1) * p + 0.984375;
}

// ================================================================== wiring to the dashboard (app.js)

function onPage() {
  if (!document.body.classList.contains("app")) return;
  if (!init()) return;
  if (views.has("chart") && !views.get("chart").box.isConnected) { views.get("chart").dispose(); views.delete("chart"); }
}
document.addEventListener("rxt:page", onPage);
let pend = 0;
const pageEl = document.getElementById("page");
if (pageEl) new MutationObserver(() => {
  if (pend) return;
  pend = requestAnimationFrame(() => { pend = 0; const h = document.querySelector("#page .page-head"); if (h) onPage(); });
}).observe(pageEl, { childList: true });
document.addEventListener("rxt:chart", mountChart);
new MutationObserver(() => {
  if (!document.body.classList.contains("app")) {        // signed out: drop everything
    for (const v of views.values()) v.dispose();
    views.clear();
  }
  kick();
}).observe(document.body, { attributes: true, attributeFilter: ["class"] });
// app.js may have drawn a page before this file arrived
if (document.querySelector("#page .page-head")) onPage();
if (window.rxtChart3d) mountChart();

// ================================================================== materials, shapes, environment

function materials() {
  const plinth = new THREE.MeshPhysicalMaterial({ color: 0x0b1410, roughness: 0.25, metalness: 0.2, clearcoat: 1, clearcoatRoughness: 0.08, envMapIntensity: 0.8 });
  const coinGeo = new THREE.CylinderGeometry(0.25, 0.25, 0.05, 48, 1);
  coinGeo.userData.shared = true;
  const coinFace = new THREE.MeshPhysicalMaterial({ color: 0xf0c25a, metalness: 1, roughness: 0.24, bumpMap: coinFaceTexture(), bumpScale: 2.2, envMapIntensity: 1.4 });
  const coinEdge = new THREE.MeshPhysicalMaterial({ color: 0xd9a838, metalness: 1, roughness: 0.32, bumpMap: reedTexture(), bumpScale: 1.2, envMapIntensity: 1.2 });
  return { plinth, coinGeo, coinFace, coinEdge };
}

function addLights(scene) {
  const key = new THREE.DirectionalLight(0xffffff, 2.2); key.position.set(3, 5, 6);
  const rim = new THREE.DirectionalLight(0x5dffb6, 2.2); rim.position.set(-5, 2, -4);
  const warm = new THREE.DirectionalLight(0xffc46b, 1.4); warm.position.set(5, -2, -3);
  const fill = new THREE.DirectionalLight(0xfff0d0, 1.1); fill.position.set(-4, -3, 5);
  scene.add(key, rim, warm, fill);
}

function extrude(shape, depth, bevel) {
  const g = new THREE.ExtrudeGeometry(shape, { depth, bevelEnabled: true, bevelThickness: bevel, bevelSize: bevel, bevelSegments: 5, curveSegments: 24 });
  g.translate(0, 0, -depth / 2);
  return g;
}
function roundedRect(w, h, r) {
  const s = new THREE.Shape(), x = -w / 2, y = -h / 2;
  s.moveTo(x + r, y); s.lineTo(x + w - r, y); s.quadraticCurveTo(x + w, y, x + w, y + r);
  s.lineTo(x + w, y + h - r); s.quadraticCurveTo(x + w, y + h, x + w - r, y + h);
  s.lineTo(x + r, y + h); s.quadraticCurveTo(x, y + h, x, y + h - r);
  s.lineTo(x, y + r); s.quadraticCurveTo(x, y, x + r, y);
  return s;
}
function canvas(w, h) { const c = document.createElement("canvas"); c.width = w; c.height = h; return [c, c.getContext("2d")]; }
function coinFaceTexture() {
  const s = 512, [c, g] = canvas(s, s), cx = s / 2;
  g.fillStyle = "#808080"; g.fillRect(0, 0, s, s);
  g.fillStyle = "#e6e6e6"; g.beginPath(); g.arc(cx, cx, s * 0.5, 0, 7); g.fill();
  g.fillStyle = "#5a5a5a"; g.beginPath(); g.arc(cx, cx, s * 0.43, 0, 7); g.fill();
  g.fillStyle = "#b0b0b0";
  for (let i = 0; i < 72; i++) { const a = (i / 72) * Math.PI * 2; g.beginPath(); g.arc(cx + Math.cos(a) * s * 0.395, cx + Math.sin(a) * s * 0.395, s * 0.009, 0, 7); g.fill(); }
  g.save(); g.translate(cx, cx); g.rotate(-Math.PI / 6); g.scale((s / 24) * 0.62, (s / 24) * 0.62); g.translate(-12, -12);
  g.fillStyle = "#f2f2f2";
  g.beginPath(); g.arc(7.3, 3.2, 1.45, 0, 7); g.fill();
  g.beginPath(); g.roundRect(5.5, 4.7, 3.6, 14.6, 1.8); g.fill();
  g.beginPath(); g.roundRect(14.9, 4.7, 3.6, 14.6, 1.8); g.fill();
  g.beginPath(); g.arc(16.7, 20.8, 1.45, 0, 7); g.fill();
  g.restore();
  const t = new THREE.CanvasTexture(c); t.anisotropy = 4; return t;
}
function reedTexture() {
  const [c, g] = canvas(512, 8);
  for (let x = 0; x < 512; x++) { const v = 128 + 110 * Math.sin((x / 512) * Math.PI * 2 * 90); g.fillStyle = `rgb(${v},${v},${v})`; g.fillRect(x, 0, 1, 8); }
  return new THREE.CanvasTexture(c);
}
// little carousel slides in the brand style: dark green with a gold rule, a headline block and the RXT mark
function studioEnvironment(renderer) {
  const scene = new THREE.Scene();
  scene.add(new THREE.Mesh(new THREE.BoxGeometry(20, 20, 20), new THREE.MeshBasicMaterial({ color: 0x050706, side: THREE.BackSide })));
  const panel = (w, h, color, strength, pos) => {
    const m = new THREE.Mesh(new THREE.PlaneGeometry(w, h), new THREE.MeshBasicMaterial({ color: new THREE.Color(color).multiplyScalar(strength), side: THREE.DoubleSide }));
    m.position.set(...pos); m.lookAt(0, 0, 0); scene.add(m);
  };
  panel(8, 3, 0xffffff, 6, [0, 7, 3]);
  panel(3, 7, 0xffffff, 4, [-8, 1, 4]);
  panel(2.5, 6, 0xfff1d6, 3.5, [8, 0, 3]);
  panel(6, 2, 0x37d98f, 2.4, [0, -6, -4]);
  panel(4, 4, 0xffffff, 1.2, [0, 1, 9]);
  panel(5, 3, 0xfff4e0, 2.2, [-6, -5, 5]);
  const pmrem = new THREE.PMREMGenerator(renderer);
  const tex = pmrem.fromScene(scene, 0.02).texture;
  pmrem.dispose();
  return tex;
}
