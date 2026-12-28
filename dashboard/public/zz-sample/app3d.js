// 3D for the signed-in pages: a small emblem in every page's header, the RXT prescription bottle on the
// Overview, and coin-stack charts on Analytics.
// Each emblem or chart draws straight into its own WebGL canvas on the page. (It used to draw on one
// hidden canvas and copy the picture into a 2D canvas per piece, but that copy made the browser wait
// for the graphics card every frame, which was the main cause of lag on the signed-in pages.) Only one
// or two pieces are ever on screen, since a page's emblem is dropped when you leave the page.
// Decoration only: if WebGL is missing, the pages look exactly as before (the flat chart stays).
// Stops when the tab is hidden or nothing 3D is on screen. People who ask for less motion get still frames.
import * as THREE from "./vendor/three.module.min.js";

const reduce = window.matchMedia("(prefers-reduced-motion: reduce)");
const fine = window.matchMedia("(hover: hover) and (pointer: fine)");
const still = () => reduce.matches;
const GREEN = 0x0b6e45, GOLD = 0xf0c050;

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

// The emblems and charts move slowly, so 30 frames a second looks the same as 60 and halves the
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
    // emblems lean gently toward the mouse anywhere on the page
    v.pointer.set(THREE.MathUtils.clamp(((e.clientX - (r.left + r.width / 2)) / innerWidth) * 2, -1, 1),
      THREE.MathUtils.clamp((-(e.clientY - (r.top + r.height / 2)) / innerHeight) * 2, -1, 1));
    if (v.onMove) v.onMove(e, r);
  }
}

// ================================================================== page emblems

const EMBLEMS = {
  overview: capsuleEmblem,
  new: newPostEmblem,
  queue: queueEmblem,
  slots: queueEmblem,
  posts: postsEmblem,
  analytics: donutEmblem,
  runs: gearsEmblem,
  alerts: bellEmblem,
  reports: reportsEmblem,
  audit: shieldEmblem,
};

function mountEmblem(name) {
  const head = document.querySelector("#page .page-head");
  // drop emblems of other pages
  for (const [k, v] of views) if (k.startsWith("emblem:") && k !== "emblem:" + name) { v.dispose(); views.delete(k); }
  if (!head || !EMBLEMS[name]) return;
  let box = head.querySelector(".ph3d");
  if (!box) {
    // it sits just left of the page title, so it never meets the buttons on the right of the header
    const title = head.firstElementChild;
    if (!title) return;
    box = document.createElement("div");
    box.className = "ph3d";
    box.setAttribute("aria-hidden", "true");
    title.classList.add("ph-title");
    title.prepend(box);
  }
  const key = "emblem:" + name;
  const v = views.get(key);
  if (v) v.attach(box);
  else {
    try { views.set(key, new View(key, box, EMBLEMS[name], { fov: 26, fit: 1.08 })); }
    catch (e) { console.warn("3D off:", e); return; }
  }
  kick();
}

// --- shared pieces

function lean(v, group, k = 1) {
  group.rotation.y = v.look.x * 0.45 * k;
  group.rotation.x = -v.look.y * 0.3 * k;
}
const ease = (t) => 1 - Math.pow(1 - Math.min(1, Math.max(0, t)), 3);
const easeIO = (t) => { t = Math.min(1, Math.max(0, t)); return t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2; };
// every emblem grows in once, the first time its page opens
const intro = (t) => (t > 50 ? 1 : ease(t / 0.9));

function coin(scale = 1) {
  const m = new THREE.Mesh(M.coinGeo, [M.coinEdge, M.coinFace, M.coinFace]);
  m.scale.setScalar(scale);
  return m;
}

function capsuleEmblem(v) {
  const root = new THREE.Group(), tilt = new THREE.Group(), cap = new THREE.Group();
  const geo = capsuleHalf(0.42, 0.62);
  const a = new THREE.Mesh(geo, M.emerald), b = new THREE.Mesh(geo, M.gold);
  b.rotation.z = Math.PI;
  a.position.y = 0.06; b.position.y = -0.06;
  const glow = M.glowSprite(); glow.scale.setScalar(1.3); cap.add(glow);
  cap.add(a, b);
  const coins = [0, 1, 2].map((i) => { const c = coin(0.6); cap.add(c); return c; });
  tilt.rotation.z = THREE.MathUtils.degToRad(-58);
  tilt.add(cap); root.add(tilt);
  return {
    root, update(t) {
      const k = intro(t);
      root.scale.setScalar(0.6 + 0.4 * k);
      cap.rotation.y = t * 0.5;
      root.position.y = Math.sin(t * 1.2) * 0.04;
      coins.forEach((c, i) => {
        const ang = t * 0.9 + (i / 3) * Math.PI * 2;
        c.position.set(Math.cos(ang) * 0.82 * k, (i - 1) * 0.25, Math.sin(ang) * 0.82 * k);
        c.rotation.set(t * 1.3 + i, 0.4, t * 0.8 + i * 2);
      });
      lean(v, root);
    },
  };
}

function newPostEmblem(v) {
  const root = new THREE.Group();
  const s = 1.7, r = 0.42, wall = 0.17;
  const outer = roundedRect(s, s, r), hole = roundedRect(s - wall * 2, s - wall * 2, r - wall * 0.7);
  outer.holes.push(new THREE.Path(hole.getPoints(48).reverse()));
  const frame = new THREE.Mesh(extrude(outer, 0.16, 0.05), M.gold);
  const plusShape = plus(0.9, 0.24);
  const p = new THREE.Mesh(extrude(plusShape, 0.22, 0.06), M.emerald);
  p.position.z = 0.04;
  const dot = new THREE.Mesh(new THREE.SphereGeometry(0.09, 32, 16), M.emerald);
  dot.position.set(s / 2 - 0.32, s / 2 - 0.32, 0.08);
  root.add(frame, p, dot);
  return {
    root, update(t) {
      const k = intro(t);
      root.scale.setScalar(0.62 * (0.7 + 0.3 * k));
      root.rotation.z = Math.sin(t * 0.8) * 0.06;
      p.rotation.z = (1 - k) * Math.PI + Math.sin(t * 0.6) * 0.08;
      p.position.z = 0.04 + 0.12 * (0.5 + 0.5 * Math.sin(t * 1.6));
      lean(v, root, 1.2);
      root.rotation.y += Math.sin(t * 0.5) * 0.25;
    },
  };
}

function queueEmblem(v) {
  const root = new THREE.Group();
  const cardGeo = extrude(roundedRect(1.3, 0.95, 0.12), 0.07, 0.025);
  const stripGeo = extrude(roundedRect(1.3, 0.24, 0.1), 0.075, 0.025);
  const ringGeo = new THREE.TorusGeometry(0.07, 0.022, 12, 32);
  const cards = [0, 1, 2, 3].map(() => {
    const g = new THREE.Group();
    const body = new THREE.Mesh(cardGeo, M.frost);
    const strip = new THREE.Mesh(stripGeo, M.emerald); strip.position.set(0, 0.36, 0.005);
    const r1 = new THREE.Mesh(ringGeo, M.gold); r1.position.set(-0.32, 0.48, 0.05); r1.rotation.x = Math.PI / 2 * 0.0;
    const r2 = r1.clone(); r2.position.x = 0.32;
    // little gold "slots" on the card
    for (let i = 0; i < 3; i++) {
      const d = new THREE.Mesh(M.pillGeo, i === 0 ? M.gold : M.goldDim);
      d.position.set(-0.35 + i * 0.35, -0.12, 0.08); d.scale.set(0.9, 0.9, 0.9);
      g.add(d);
    }
    g.add(body, strip, r1, r2);
    root.add(g);
    return g;
  });
  return {
    root, update(t) {
      const k = intro(t);
      root.scale.setScalar(0.7 + 0.12 * k);
      root.position.y = -0.12;
      // the cards move forward one place every 2.4 s; the front one lifts away and returns at the back
      const cycle = 2.4, ph = (t % cycle) / cycle, step = Math.floor(t / cycle);
      const mv = easeIO((ph - 0.55) / 0.45);
      cards.forEach((c, i) => {
        let slot = (i - step) % 4; if (slot < 0) slot += 4;           // 0 = front
        let pos = slot - mv;                                          // moving toward the front
        if (slot === 0) {                                             // front card flies up and away
          c.position.set(0.0 + mv * 0.7, -0.25 + mv * 0.7, 0.45 + mv * 0.3);
          c.rotation.set(-mv * 0.8, 0.0, -mv * 0.5);
          c.scale.setScalar(1 - mv);
          return;
        }
        c.scale.setScalar(slot === 3 ? Math.max(0.001, ease(ph * 2)) : 1);
        c.position.set(-pos * 0.06, -0.25 + pos * 0.27, 0.45 - pos * 0.3);
        c.rotation.set(-0.12, 0, 0);
      });
      root.rotation.y = -0.45 + v.look.x * 0.4;
      root.rotation.x = 0.15 - v.look.y * 0.25;
    },
  };
}

function postsEmblem(v) {
  const root = new THREE.Group();
  const slabGeo = extrude(roundedRect(1.0, 1.25, 0.09), 0.04, 0.015);
  const faceGeo = new THREE.PlaneGeometry(0.94, 1.19);
  const slides = [0, 1, 2, 3].map((i) => {
    const g = new THREE.Group();
    const slab = new THREE.Mesh(slabGeo, M.gold);
    const face = new THREE.Mesh(faceGeo, M.slideFace(i));
    face.position.z = 0.062;
    g.add(slab, face);
    root.add(g);
    return g;
  });
  return {
    root, update(t) {
      const k = intro(t);
      const spread = (0.55 + 0.45 * k) * (0.92 + 0.08 * Math.sin(t * 1.1));
      slides.forEach((g, i) => {
        const j = i - 1.5;
        g.position.set(j * 0.3 * spread, -Math.abs(j) * 0.06, -Math.abs(j) * 0.12 + i * 0.01);
        g.rotation.set(0, -j * 0.12, -j * 0.16 * spread);
      });
      root.position.y = 0.05 + Math.sin(t * 1.3) * 0.03;
      root.scale.setScalar(0.86);
      lean(v, root);
    },
  };
}

function donutEmblem(v) {
  const root = new THREE.Group(), ring = new THREE.Group();
  const parts = [[0.46, M.emerald, 0.17], [0.3, M.gold, 0.21], [0.24, M.frost, 0.14]];
  let a0 = 0;
  const segs = parts.map(([frac, mat, tube], i) => {
    const arc = frac * Math.PI * 2 - 0.09;
    const m = new THREE.Mesh(new THREE.TorusGeometry(0.78, tube, 32, 96, arc), mat);
    const mid = a0 + arc / 2;
    m.rotation.z = a0;
    m.userData = { mid };
    a0 += frac * Math.PI * 2;
    ring.add(m);
    return m;
  });
  const c = coin(1.1); c.rotation.x = Math.PI / 2; ring.add(c);
  ring.rotation.x = -0.95;
  root.add(ring);
  return {
    root, update(t) {
      const k = intro(t);
      ring.scale.setScalar(0.5 + 0.5 * k);
      ring.rotation.z = t * 0.35;
      segs.forEach((m, i) => {
        const out = 0.06 * (0.5 + 0.5 * Math.sin(t * 1.4 + i * 2));
        m.position.set(Math.cos(m.userData.mid) * out, Math.sin(m.userData.mid) * out, 0);
      });
      c.rotation.y = t * 0.9;
      lean(v, root);
    },
  };
}

function gearsEmblem(v) {
  const root = new THREE.Group();
  const big = new THREE.Mesh(extrude(gear(0.78, 0.6, 14, 0.24), 0.22, 0.04), M.gold);
  const small = new THREE.Mesh(extrude(gear(0.5, 0.36, 9, 0.16), 0.24, 0.04), M.emerald);
  big.position.set(-0.38, 0.12, 0); small.position.set(0.68, -0.4, 0.05);
  const hubA = new THREE.Mesh(new THREE.CylinderGeometry(0.13, 0.13, 0.3, 32), M.emerald); hubA.rotation.x = Math.PI / 2; big.add(hubA);
  const hubB = new THREE.Mesh(new THREE.CylinderGeometry(0.1, 0.1, 0.32, 32), M.gold); hubB.rotation.x = Math.PI / 2; small.add(hubB);
  root.add(big, small);
  return {
    root, update(t) {
      const k = intro(t);
      root.scale.setScalar(0.9 * (0.6 + 0.4 * k));
      big.rotation.z = t * 0.6;
      small.rotation.z = -t * 0.6 * (14 / 9) + 0.18;
      root.rotation.y = -0.35 + v.look.x * 0.45;
      root.rotation.x = 0.2 - v.look.y * 0.3;
    },
  };
}

function bellEmblem(v) {
  const root = new THREE.Group(), swing = new THREE.Group();
  const pts = [];
  const prof = [[0.0, 0.62], [0.12, 0.6], [0.22, 0.52], [0.3, 0.38], [0.34, 0.15], [0.38, -0.08], [0.48, -0.28], [0.62, -0.4], [0.64, -0.46], [0.0, -0.46]];
  for (const [x, y] of prof) pts.push(new THREE.Vector2(x, y));
  const spline = new THREE.SplineCurve(pts.slice(0, 9)).getPoints(60);
  spline.push(new THREE.Vector2(0.0001, -0.46));
  spline[0].x = 0.0001;
  const bell = new THREE.Mesh(new THREE.LatheGeometry(spline, 96), M.gold);
  const knob = new THREE.Mesh(new THREE.TorusGeometry(0.1, 0.035, 16, 32), M.gold); knob.position.y = 0.7;
  const clap = new THREE.Mesh(new THREE.SphereGeometry(0.11, 32, 16), M.emerald); clap.position.y = -0.55;
  swing.add(bell, knob, clap);
  swing.position.y = 0.05;
  const orb = new THREE.Mesh(new THREE.SphereGeometry(0.17, 32, 16), new THREE.MeshPhysicalMaterial({ color: 0xff5a4e, emissive: 0xff3b30, emissiveIntensity: 0.9, roughness: 0.2, clearcoat: 1 }));
  orb.position.set(0.5, 0.5, 0.25);
  root.add(swing, orb);
  return {
    root, update(t) {
      const k = intro(t);
      root.scale.setScalar(0.92 * (0.6 + 0.4 * k));
      const open = Number(document.getElementById("alert-count")?.textContent || 0) > 0 && !document.getElementById("alert-count")?.hidden;
      // with open alerts the bell rings in short bursts and a red light shows; otherwise it rests, with a green light
      const burst = open ? Math.max(0, Math.sin((t % 3.2) / 3.2 * Math.PI * 2)) : 0;
      swing.rotation.z = open ? Math.sin(t * 14) * 0.28 * burst : Math.sin(t * 1.2) * 0.05;
      clap.position.x = open ? -Math.sin(t * 14) * 0.08 * burst : 0;
      orb.material.color.set(open ? 0xff5a4e : 0x2fcf88);
      orb.material.emissive.set(open ? 0xff3b30 : 0x1fb273);
      orb.material.emissiveIntensity = open ? 0.7 + 0.5 * (0.5 + 0.5 * Math.sin(t * 5)) : 0.6;
      orb.visible = k > 0.6;
      lean(v, root);
      root.rotation.y += 0.3;
    },
  };
}

function reportsEmblem(v) {
  const root = new THREE.Group(), stack = new THREE.Group();
  const sheetGeo = extrude(roundedRect(1.05, 1.36, 0.07), 0.025, 0.008);
  const faceGeo = new THREE.PlaneGeometry(1.0, 1.31);
  const sheets = [0, 1, 2].map((i) => {
    const g = new THREE.Group();
    g.add(new THREE.Mesh(sheetGeo, M.frost));
    if (i === 2) { const f = new THREE.Mesh(faceGeo, M.reportFace); f.position.z = 0.038; g.add(f); }
    stack.add(g);
    return g;
  });
  const seal = coin(1.0);
  seal.rotation.x = Math.PI / 2; seal.position.set(0.36, -0.46, 0.1);
  stack.add(seal);
  root.add(stack);
  return {
    root, update(t) {
      const k = intro(t);
      sheets.forEach((g, i) => {
        const fan = (2 - i) * (0.1 + 0.03 * Math.sin(t * 1.2)) * k;
        g.position.set(-(2 - i) * 0.05, (2 - i) * 0.03, i * 0.05);
        g.rotation.z = fan;
      });
      seal.rotation.y = Math.sin(t * 0.9) * 0.4;
      seal.scale.setScalar(ease((t - 0.4) / 0.5));
      stack.rotation.y = -0.3 + Math.sin(t * 0.5) * 0.15;
      root.position.y = Math.sin(t * 1.1) * 0.03;
      lean(v, root);
    },
  };
}

function shieldEmblem(v) {
  const root = new THREE.Group();
  const back = new THREE.Mesh(extrude(shield(1.0), 0.16, 0.04), M.gold);
  const front = new THREE.Mesh(extrude(shield(0.84), 0.2, 0.04), M.emerald);
  front.position.set(0, 0.01, 0.06);
  const tick = new THREE.Mesh(extrude(check(), 0.12, 0.03), M.gold);
  tick.position.set(0, 0.03, 0.26);
  root.add(back, front, tick);
  return {
    root, update(t) {
      const k = intro(t);
      root.scale.setScalar(0.88 * (0.6 + 0.4 * k));
      tick.scale.setScalar(ease((t - 0.35) / 0.6));
      root.position.y = Math.sin(t * 1.2) * 0.03;
      lean(v, root);
      root.rotation.y += Math.sin(t * 0.6) * 0.3;
    },
  };
}

// ================================================================== the signature piece: RXT's prescription bottle
// On the Overview masthead (wide screens): a green glass pill bottle with a gold cap, an RXT label and a
// pile of gold coins inside. It leans toward the mouse, spins when you drag it, and a click or tap gives
// a "dose": the cap twists off, a few coins hop out and drop back in, and the cap goes back on.
// Decoration only, like everything in this file. It is built only when the Overview is open on a screen
// wide enough for it, after the page has settled; phones, data saver and very small computers keep the
// small capsule emblem instead. People who ask for less motion get a still bottle they can still turn.

const SIG_MIN_W = 760;
function sigAllowed() {
  return false;   // Dec 19: the Overview pill bottle is retired at Harish's ask; the code stays in case it comes back
  if (innerWidth < SIG_MIN_W) return false;
  if (navigator.connection && navigator.connection.saveData) return false;
  if ((navigator.hardwareConcurrency || 8) <= 2) return false;
  return true;
}

let sigPending = 0;
function mountSignature(name) {
  const head = document.querySelector("#page .page-head");
  const want = name === "overview" && head && sigAllowed();
  if (!want) {
    if (views.has("signature")) { views.get("signature").dispose(); views.delete("signature"); }
    document.querySelectorAll("#page .sig3d").forEach((b) => b.remove());
    return false;
  }
  let box = head.querySelector(".sig3d");
  if (!box) {
    box = document.createElement("div");
    box.className = "sig3d";
    box.setAttribute("aria-hidden", "true");
    head.appendChild(box);
  }
  const v = views.get("signature");
  if (v) { v.attach(box); bindSigPointer(v); kick(); return true; }
  // build it once the page has drawn, so it never slows the page itself down
  if (!sigPending) {
    const idle = window.requestIdleCallback || ((f) => setTimeout(f, 200));
    sigPending = idle(() => {
      sigPending = 0;
      const b = document.querySelector("#page .page-head .sig3d");
      if (!b || views.has("signature") || currentPage() !== "overview") return;
      try {
        const view = new View("signature", b, signatureBottle, { fov: 24, fit: 1.45 });
        views.set("signature", view);
        bindSigPointer(view);
      } catch (e) { console.warn("3D off:", e); b.remove(); return; }
      kick();
    }, { timeout: 900 });
  }
  return true;
}

// drag to spin, click or tap for a dose (bound to whichever box the bottle lives in now)
function bindSigPointer(v) {
  const box = v.box;
  if (box.dataset.bound) return;
  box.dataset.bound = "1";
  let down = null;
  box.addEventListener("pointerdown", (e) => {
    if (e.button !== 0) return;
    down = { x: e.clientX, y: e.clientY, last: e.clientX, moved: 0, id: e.pointerId };
    box.classList.add("grabbing");
    v.dragging = true;
  });
  box.addEventListener("pointermove", (e) => {
    if (!down || e.pointerId !== down.id) return;
    const dx = e.clientX - down.last;
    down.last = e.clientX;
    down.moved = Math.max(down.moved, Math.hypot(e.clientX - down.x, e.clientY - down.y));
    if (down.moved > 6 && !box.hasPointerCapture?.(e.pointerId)) { try { box.setPointerCapture(e.pointerId); } catch {} }
    if (down.moved > 6) { v.spinBy?.(dx); if (still()) { v.dirty = true; kick(); } }
  });
  const up = (e) => {
    if (!down || e.pointerId !== down.id) return;
    const tap = down.moved <= 6 && e.type === "pointerup";
    down = null;
    v.dragging = false;
    box.classList.remove("grabbing");
    if (tap) { v.dose?.(); kick(); }
  };
  box.addEventListener("pointerup", up);
  box.addEventListener("pointercancel", up);
}

function signatureBottle(v) {
  const root = new THREE.Group(), turn = new THREE.Group(), body = new THREE.Group();
  root.add(turn); turn.add(body);
  const R = 0.62, NECK = 0.45, Y0 = -0.95, SHOULDER = 0.42, Y1 = 0.74;

  // the glass: one lathe for the outside, a slightly smaller one seen from inside for thickness
  const prof = [];
  prof.push(new THREE.Vector2(0.0001, Y0));
  for (let i = 0; i <= 8; i++) { const a = (i / 8) * (Math.PI / 2); prof.push(new THREE.Vector2(R - 0.1 + Math.sin(a) * 0.1, Y0 + 0.1 - Math.cos(a) * 0.1)); }
  prof.push(new THREE.Vector2(R, SHOULDER - 0.02));
  for (let i = 1; i <= 14; i++) { const a = (i / 14) * (Math.PI / 2); prof.push(new THREE.Vector2(NECK + (R - NECK) * Math.cos(a), SHOULDER + Math.sin(a) * 0.2)); }
  prof.push(new THREE.Vector2(NECK, Y1));
  const glassGeo = new THREE.LatheGeometry(prof, 96);
  const innerGeo = new THREE.LatheGeometry(prof.map((p) => new THREE.Vector2(Math.max(0.0001, p.x * 0.93), p.y * 0.97 + 0.01)), 96);
  const glass = new THREE.Mesh(glassGeo, new THREE.MeshPhysicalMaterial({
    color: 0x48d79a, roughness: 0.05, metalness: 0, transparent: true, opacity: 0.26, depthWrite: false,
    clearcoat: 1, clearcoatRoughness: 0.02, envMapIntensity: 2.4, specularIntensity: 1, ior: 1.5,
  }));
  const inner = new THREE.Mesh(innerGeo, new THREE.MeshPhysicalMaterial({
    color: 0x0b6e45, roughness: 0.1, transparent: true, opacity: 0.22, depthWrite: false, side: THREE.BackSide, envMapIntensity: 1.2,
  }));
  inner.renderOrder = 1; glass.renderOrder = 2;
  // a green glass base, thick like a real bottle's
  const base = new THREE.Mesh(new THREE.CylinderGeometry(R * 0.9, R * 0.92, 0.09, 64), new THREE.MeshPhysicalMaterial({
    color: 0x0f8a57, roughness: 0.12, transparent: true, opacity: 0.6, clearcoat: 1, envMapIntensity: 1.6,
  }));
  base.position.y = Y0 + 0.05;

  // the label: a printed sheet wrapped round the front
  const labelTex = labelTexture();
  const label = new THREE.Mesh(new THREE.CylinderGeometry(R + 0.006, R + 0.006, 0.46, 96, 1, true, -1.1, 2.2),
    new THREE.MeshPhysicalMaterial({ map: labelTex, roughness: 0.55, clearcoat: 0.3, clearcoatRoughness: 0.4, envMapIntensity: 0.5 }));
  label.position.y = -0.5;
  if (document.fonts?.ready) document.fonts.ready.then(() => { labelTexture(labelTex.image); labelTex.needsUpdate = true; v.dirty = true; kick(); });

  // the cap: ridged gold, with a coin pressed into the top
  const cap = new THREE.Group();
  const capBody = new THREE.Mesh(new THREE.CylinderGeometry(0.505, 0.505, 0.34, 96, 1), [M.coinEdge, M.gold, M.gold]);
  const capTop = coin(1.86); capTop.position.y = 0.175;
  cap.add(capBody, capTop);
  const CAP_Y = Y1 - 0.06;
  cap.position.y = CAP_Y;

  // the coins inside: a settled pile, drawn in one go
  const pile = [];
  let seed = 7;
  const rnd = () => ((seed = (seed * 16807) % 2147483647) / 2147483647);
  const inR = R * 0.82;
  for (let i = 0; i < 70; i++) {
    const layer = Math.floor(i / 7), ang = rnd() * Math.PI * 2, dist = Math.sqrt(rnd()) * (inR - 0.2);
    const y = Y0 + 0.16 + layer * 0.085 + rnd() * 0.05 - dist * 0.12;
    pile.push({ x: Math.cos(ang) * dist, y, z: Math.sin(ang) * dist, rx: (rnd() - 0.5) * 1.3, ry: rnd() * 6, rz: (rnd() - 0.5) * 1.3, s: 0.82 + rnd() * 0.12, ph: rnd() * 6 });
  }
  const coins = new THREE.InstancedMesh(M.coinGeo, [M.coinEdge, M.coinFace, M.coinFace], pile.length);
  coins.instanceMatrix.setUsage(THREE.DynamicDrawUsage);
  // and two RXT capsules resting on top
  const capsGeo = new THREE.CapsuleGeometry(0.075, 0.2, 8, 24);
  const pills = [[M.emerald, 0.12, 0.16, 0.4, 0.3], [M.gold, -0.18, 0.2, -0.3, 1.9]].map(([mat, x, y, z, ry]) => {
    const g = new THREE.Group();
    const a = new THREE.Mesh(capsGeo, mat);
    g.add(a); g.position.set(x, y, z * 0.5); g.rotation.set(Math.PI / 2 - 0.25, ry, 0.3);
    return g;
  });

  // coins that hop out during a dose
  const hop = [0, 1, 2, 3, 4].map((i) => { const c = coin(0.9); c.visible = false; root.add(c); return { c, dir: (i / 5) * Math.PI * 2 + 0.4, h: 0.3 + (i % 3) * 0.12, d: 0.5 + (i % 2) * 0.25 }; });

  // a soft gold light behind the bottle and a faint ring on the "floor"
  const glow = M.glowSprite(); glow.scale.setScalar(3.4); glow.material.opacity = 0.5; glow.position.set(0, 0.05, -1.1);
  const ring = new THREE.Mesh(new THREE.RingGeometry(0.78, 0.8, 96), new THREE.MeshBasicMaterial({ color: GOLD, transparent: true, opacity: 0.35, depthWrite: false, side: THREE.DoubleSide }));
  ring.rotation.x = -Math.PI / 2; ring.position.y = Y0 - 0.02;
  const ring2 = ring.clone(); ring2.material = ring.material.clone(); ring2.material.opacity = 0.14; ring2.scale.setScalar(1.35);

  body.add(base, coins, ...pills, label, inner, glass, cap);
  root.add(glow, ring, ring2);
  root.rotation.z = -0.08;

  const dummy = new THREE.Object3D();
  let rattle = 0;
  function placePile(t, shake) {
    pile.forEach((p, i) => {
      const j = shake * Math.sin(t * 38 + p.ph) * 0.02;
      dummy.position.set(p.x + j, p.y + Math.abs(j) * 0.6, p.z - j);
      dummy.rotation.set(p.rx + j * 3, p.ry, p.rz - j * 2);
      dummy.scale.setScalar(p.s);
      dummy.updateMatrix();
      coins.setMatrixAt(i, dummy.matrix);
    });
    coins.instanceMatrix.needsUpdate = true;
  }
  placePile(0, 0);

  // spin from dragging keeps going for a moment, then the bottle eases back toward the front
  let spin = 0, vel = 0, doseAt = -1, clock = 0;
  v.spinBy = (dx) => { const d = dx * 0.012; spin += d; vel = d / (1 / 30); };
  v.dose = () => { if (still()) { rattle = 0; return; } if (doseAt < 0 || clock - doseAt > 1.9) doseAt = clock; };

  return {
    root, update(t, dt, isStill) {
      clock = t;
      const k = intro(t);
      root.scale.setScalar(0.7 + 0.3 * k);
      if (isStill) {
        turn.rotation.set(0.12, -0.35 + spin, 0);
        root.position.y = 0;
        cap.position.y = CAP_Y; cap.rotation.set(0, 0, 0);
        hop.forEach((h) => { h.c.visible = false; });
        placePile(0, 0);
        return;
      }
      // spin: drag momentum, then a slow pull back toward a three-quarter view
      if (v.dragging) { /* the hand turns it */ }
      else if (Math.abs(vel) > 0.001) { spin += vel * dt; vel *= Math.pow(0.04, dt); }
      else { vel = 0; const home = Math.round(spin / (Math.PI * 2)) * Math.PI * 2; spin += (home - spin) * Math.min(1, dt * 0.8); }
      turn.rotation.y = -0.35 + Math.sin(t * 0.35) * 0.32 + spin + v.look.x * 0.5;
      turn.rotation.x = 0.12 - v.look.y * 0.22 + Math.sin(t * 0.5) * 0.03;
      root.position.y = Math.sin(t * 1.1) * 0.05;
      // the dose
      const dp = doseAt >= 0 ? (t - doseAt) / 1.8 : 2;
      if (dp < 1) {
        const open = easeIO(Math.min(1, dp / 0.22)) * (1 - easeIO((dp - 0.78) / 0.22));
        cap.position.y = CAP_Y + open * 0.52;
        cap.rotation.y = open * Math.PI * 1.5;
        cap.rotation.z = open * 0.22;
        hop.forEach((h, i) => {
          const p = (dp - 0.18 - i * 0.05) / 0.62;
          h.c.visible = p > 0 && p < 1;
          if (!h.c.visible) return;
          const up = 4 * p * (1 - p);                 // up and back down into the neck
          const out = Math.sin(p * Math.PI) * h.d;
          // the hop happens in the bottle's own frame, so the coins leave through the neck
          const lp = new THREE.Vector3(Math.cos(h.dir) * out * 0.6, Y1 + up * h.h - (p > 0.85 ? (p - 0.85) * 2 : 0), Math.sin(h.dir) * out * 0.6);
          body.localToWorld(lp); root.worldToLocal(lp);
          h.c.position.copy(lp);
          h.c.rotation.set(p * 9 + i, p * 4, p * 6);
        });
        rattle = Math.max(rattle, dp < 0.3 ? 1 : 0);
      } else {
        cap.position.y = CAP_Y; cap.rotation.set(0, 0, 0);
        hop.forEach((h) => { h.c.visible = false; });
        if (doseAt >= 0 && dp >= 1) doseAt = -1;
      }
      // every few seconds the coins settle with a small rattle, as if the bottle was set down
      if ((t % 7) < dt * 1.5 && t > 2) rattle = 0.6;
      rattle = Math.max(0, rattle - dt * 2.2);
      placePile(t, rattle);
    },
  };
}

// the pharmacy label, in the site's own type: green on sage paper, a gold rule and a barcode
function labelTexture(reuse) {
  const w = 1024, h = 300;
  const c = reuse || document.createElement("canvas");
  c.width = w; c.height = h;
  const g = c.getContext("2d");
  g.fillStyle = "#dfe5da"; g.fillRect(0, 0, w, h);
  g.fillStyle = "#c8d0c4"; g.fillRect(0, 0, w, 8); g.fillRect(0, h - 8, w, 8);
  g.fillStyle = "#e2b93f"; g.fillRect(70, 52, 884, 5);
  g.fillStyle = "#0c1410";
  g.font = '600 26px "Inter", system-ui, sans-serif'; g.textBaseline = "alphabetic";
  g.fillText("RXT  ·  FINANCIAL HEALTH CLINIC", 70, 40);
  g.textAlign = "right"; g.fillText("No. 01", 954, 40); g.textAlign = "left";
  g.fillStyle = "#066a45";
  g.font = '850 132px "Archivo", "Inter", system-ui, sans-serif';
  g.fillText("RXT", 66, 182);
  g.fillStyle = "#0c1410";
  g.font = 'italic 400 44px "Instrument Serif", Georgia, serif';
  g.fillText("Take daily, as directed.", 70, 240);
  g.font = '600 22px "Inter", system-ui, sans-serif';
  g.fillStyle = "#3e4740";
  g.fillText("QTY  70 COINS   ·   REFILLS  ∞", 70, 278);
  // barcode
  let x = 690; let s = 3;
  for (let i = 0; i < 58; i++) { s = (s * 7 + 3) % 11; const bw = 2 + (s % 4); g.fillStyle = "#0c1410"; g.fillRect(x, 94, bw, 120); x += bw + 2 + (s % 3); if (x > 950) break; }
  g.font = '500 18px "Inter", system-ui, sans-serif'; g.fillText("0 70 RXT 2026 1", 690, 240);
  // the gold seal
  g.fillStyle = "#e2b93f"; g.beginPath(); g.arc(600, 150, 50, 0, 7); g.fill();
  g.fillStyle = "#0c1410"; g.font = '400 56px "Mrs Saint Delafield", "Saint Delafield", cursive'; g.textAlign = "center"; g.fillText("Rx", 600, 172); g.textAlign = "left";
  if (reuse) return reuse;
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8;
  return t;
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

function currentPage() { return (location.hash.replace(/^#\/?/, "").split(/[/?]/)[0]) || "overview"; }
function onPage() {
  if (!document.body.classList.contains("app")) return;
  if (!init()) return;
  const name = currentPage();
  // the Overview has no 3D piece any more (Dec 19, Harish's ask): no bottle and no small emblem there
  mountSignature(name);
  mountEmblem(name === "overview" ? "" : name);
  if (views.has("chart") && !views.get("chart").box.isConnected) { views.get("chart").dispose(); views.delete("chart"); }
}
document.addEventListener("rxt:page", onPage);
let pend = 0;
const pageEl = document.getElementById("page");
if (pageEl) new MutationObserver(() => {
  if (pend) return;
  pend = requestAnimationFrame(() => { pend = 0; const h = document.querySelector("#page .page-head"); if (h && !h.querySelector(".ph3d, .sig3d")) onPage(); });
}).observe(pageEl, { childList: true });
document.addEventListener("rxt:chart", mountChart);
let resizeT = 0;
window.addEventListener("resize", () => {
  clearTimeout(resizeT);
  resizeT = setTimeout(() => { if (currentPage() === "overview" && (views.has("signature") !== sigAllowed())) onPage(); }, 250);
});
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
  const emerald = new THREE.MeshPhysicalMaterial({ color: GREEN, roughness: 0.16, clearcoat: 1, clearcoatRoughness: 0.04, sheen: 0.4, sheenColor: new THREE.Color(0x52ffb0), envMapIntensity: 1.25 });
  const gold = new THREE.MeshPhysicalMaterial({ color: GOLD, metalness: 1, roughness: 0.18, clearcoat: 0.35, clearcoatRoughness: 0.12, envMapIntensity: 1.6 });
  const goldDim = new THREE.MeshPhysicalMaterial({ color: 0x8a6a2a, metalness: 1, roughness: 0.4, envMapIntensity: 1.0 });
  const frost = new THREE.MeshPhysicalMaterial({ color: 0xeef3f0, roughness: 0.35, clearcoat: 0.6, clearcoatRoughness: 0.2, envMapIntensity: 0.9 });
  const plinth = new THREE.MeshPhysicalMaterial({ color: 0x0b1410, roughness: 0.25, metalness: 0.2, clearcoat: 1, clearcoatRoughness: 0.08, envMapIntensity: 0.8 });
  const coinGeo = new THREE.CylinderGeometry(0.25, 0.25, 0.05, 48, 1);
  coinGeo.userData.shared = true;
  const coinFace = new THREE.MeshPhysicalMaterial({ color: 0xf0c25a, metalness: 1, roughness: 0.24, bumpMap: coinFaceTexture(), bumpScale: 2.2, envMapIntensity: 1.4 });
  const coinEdge = new THREE.MeshPhysicalMaterial({ color: 0xd9a838, metalness: 1, roughness: 0.32, bumpMap: reedTexture(), bumpScale: 1.2, envMapIntensity: 1.2 });
  const pillGeo = new THREE.CapsuleGeometry(0.06, 0.12, 6, 16); pillGeo.rotateZ(Math.PI / 2); pillGeo.userData.shared = true;
  const glowTex = radialTexture([[0, "rgba(255,236,170,1)"], [0.2, "rgba(255,208,110,0.6)"], [0.5, "rgba(60,220,150,0.18)"], [1, "rgba(0,0,0,0)"]]);
  const slideFaces = [];
  return {
    emerald, gold, goldDim, frost, plinth, coinGeo, coinFace, coinEdge, pillGeo,
    glowSprite: () => new THREE.Sprite(new THREE.SpriteMaterial({ map: glowTex, blending: THREE.AdditiveBlending, depthWrite: false, transparent: true, opacity: 0.8 })),
    slideFace: (i) => (slideFaces[i] ||= new THREE.MeshPhysicalMaterial({ map: slideTexture(i), roughness: 0.3, clearcoat: 0.8, clearcoatRoughness: 0.1, transparent: true, envMapIntensity: 0.6 })),
    reportFace: new THREE.MeshStandardMaterial({ map: reportTexture(), roughness: 0.5, transparent: true }),
  };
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
function plus(size, bar) {
  const a = size / 2, b = bar / 2, s = new THREE.Shape();
  s.moveTo(-b, a); s.lineTo(b, a); s.lineTo(b, b); s.lineTo(a, b); s.lineTo(a, -b); s.lineTo(b, -b);
  s.lineTo(b, -a); s.lineTo(-b, -a); s.lineTo(-b, -b); s.lineTo(-a, -b); s.lineTo(-a, b); s.lineTo(-b, b); s.closePath();
  return s;
}
function gear(rOut, rIn, teeth, hole) {
  const s = new THREE.Shape();
  const step = (Math.PI * 2) / teeth;
  for (let i = 0; i < teeth; i++) {
    const a = i * step;
    const pts = [[rIn, a], [rOut, a + step * 0.18], [rOut, a + step * 0.48], [rIn, a + step * 0.66]];
    pts.forEach(([r, ang], j) => { const x = Math.cos(ang) * r, y = Math.sin(ang) * r; if (i === 0 && j === 0) s.moveTo(x, y); else s.lineTo(x, y); });
  }
  s.closePath();
  const h = new THREE.Path(); h.absarc(0, 0, hole, 0, Math.PI * 2, true); s.holes.push(h);
  return s;
}
function shield(k) {
  const s = new THREE.Shape();
  s.moveTo(0, 0.78 * k);
  s.bezierCurveTo(0.28 * k, 0.62 * k, 0.5 * k, 0.6 * k, 0.66 * k, 0.6 * k);
  s.bezierCurveTo(0.68 * k, 0.05 * k, 0.5 * k, -0.48 * k, 0, -0.8 * k);
  s.bezierCurveTo(-0.5 * k, -0.48 * k, -0.68 * k, 0.05 * k, -0.66 * k, 0.6 * k);
  s.bezierCurveTo(-0.5 * k, 0.6 * k, -0.28 * k, 0.62 * k, 0, 0.78 * k);
  return s;
}
function check() {
  const s = new THREE.Shape();
  s.moveTo(-0.34, 0.02); s.lineTo(-0.22, 0.14); s.lineTo(-0.07, -0.01); s.lineTo(0.27, 0.33); s.lineTo(0.39, 0.21); s.lineTo(-0.07, -0.25); s.closePath();
  return s;
}
function capsuleHalf(R, BODY) {
  const pts = [new THREE.Vector2(0.0001, 0), new THREE.Vector2(R - 0.04, 0)];
  for (let i = 1; i <= 6; i++) { const a = (i / 6) * (Math.PI / 2); pts.push(new THREE.Vector2(R - 0.04 + Math.sin(a) * 0.04, 0.04 - Math.cos(a) * 0.04)); }
  pts.push(new THREE.Vector2(R, BODY));
  for (let i = 1; i <= 28; i++) { const a = (i / 28) * (Math.PI / 2); pts.push(new THREE.Vector2(Math.cos(a) * R, BODY + Math.sin(a) * R)); }
  pts[pts.length - 1].x = 0.0001;
  return new THREE.LatheGeometry(pts, 96);
}

function canvas(w, h) { const c = document.createElement("canvas"); c.width = w; c.height = h; return [c, c.getContext("2d")]; }
function colorTex(c) { const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 4; return t; }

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
function radialTexture(stops) {
  const s = 256, [c, g] = canvas(s, s), gr = g.createRadialGradient(s / 2, s / 2, 0, s / 2, s / 2, s / 2);
  for (const [o, col] of stops) gr.addColorStop(o, col);
  g.fillStyle = gr; g.fillRect(0, 0, s, s);
  return colorTex(c);
}
// little carousel slides in the brand style: dark green with a gold rule, a headline block and the RXT mark
function slideTexture(i) {
  const w = 376, h = 476, [c, g] = canvas(w, h);
  g.beginPath(); g.roundRect(0, 0, w, h, 26); g.clip();
  const bgs = [["#0f5a3b", "#05140d"], ["#f2f0e8", "#d9d4c4"], ["#123d2c", "#04100a"], ["#1b7a52", "#0a2a1c"]];
  const [a, b] = bgs[i % 4];
  const gr = g.createLinearGradient(0, 0, w, h); gr.addColorStop(0, a); gr.addColorStop(1, b);
  g.fillStyle = gr; g.fillRect(0, 0, w, h);
  const ink = i % 4 === 1 ? "#0b3d27" : "#ffffff";
  g.fillStyle = "#f2c94c"; g.fillRect(34, 50, 64, 8);
  g.fillStyle = ink; g.globalAlpha = 0.95;
  [[34, 92, 290, 30], [34, 136, 230, 30], [34, 180, 160, 30]].forEach(([x, y, ww, hh]) => { g.beginPath(); g.roundRect(x, y, ww, hh, 8); g.fill(); });
  g.globalAlpha = 0.4;
  [[34, 260, 300, 10], [34, 284, 270, 10], [34, 308, 250, 10]].forEach(([x, y, ww, hh]) => { g.beginPath(); g.roundRect(x, y, ww, hh, 5); g.fill(); });
  g.globalAlpha = 1;
  g.fillStyle = "#f2c94c"; g.beginPath(); g.arc(w - 70, h - 70, 30, 0, 7); g.fill();
  g.fillStyle = i % 4 === 1 ? "#0b3d27" : "#05140d"; g.font = '800 22px "Inter", system-ui, sans-serif'; g.textAlign = "center"; g.textBaseline = "middle"; g.fillText("RXT", w - 70, h - 69);
  return colorTex(c);
}
function reportTexture() {
  const w = 400, h = 524, [c, g] = canvas(w, h);
  g.beginPath(); g.roundRect(0, 0, w, h, 24); g.clip();
  g.fillStyle = "#f4f6f3"; g.fillRect(0, 0, w, h);
  g.fillStyle = "#0b6e45"; g.fillRect(40, 48, 150, 18);
  g.fillStyle = "#c9cfca";
  for (let i = 0; i < 6; i++) { g.beginPath(); g.roundRect(40, 96 + i * 28, i % 3 === 2 ? 220 : 320, 10, 5); g.fill(); }
  const bars = [60, 95, 75, 130, 110, 160];
  bars.forEach((bh, i) => { g.fillStyle = i === bars.length - 1 ? "#d9a838" : "#1fb273"; g.beginPath(); g.roundRect(46 + i * 44, 470 - bh, 28, bh, 6); g.fill(); });
  return colorTex(c);
}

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
