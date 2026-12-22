// The landing page's signature 3D piece: the RXT capsule (an emerald half and a gold half) that travels with
// the scroll story. It rests beside the headline, splits open to let gold coins out while the formula is
// read, steps aside for the routine, turns to show its "RXT" imprint beside the prescription label, and comes
// back to the centre for the last call. Points on it can be hovered for a short note (desktop).
//
// Decoration only. Without WebGL, on data-saver, on low-memory phones, or before it is ready, the still
// picture in .hero-3d stays up instead. It draws only while the landing page shows and the tab is visible,
// and lowers its resolution if the computer can't keep up. People who ask for less motion get still frames
// that change only when the chapter does.
import * as THREE from "./vendor/three.module.min.js";

const box = document.querySelector(".hero-3d");
const canvas = box && box.querySelector("canvas");
const params = new URLSearchParams(location.search);
const STILL_AT = params.has("still") ? Number(params.get("still")) || 0 : null;   // ?still=0..6 draws that chapter (poster, checks)
const conn = navigator.connection;
const lowPower = (conn && conn.saveData) || (navigator.deviceMemory && navigator.deviceMemory <= 2);

if (canvas && (!lowPower || STILL_AT !== null)) {
  try { start(); } catch (e) { console.warn("3D capsule off:", e); }
}

function start() {
  const reduce = window.matchMedia("(prefers-reduced-motion: reduce)");
  const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: true, powerPreference: "high-performance" });
  if (!renderer.getContext()) throw new Error("no WebGL");
  renderer.outputColorSpace = THREE.SRGBColorSpace;
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.toneMappingExposure = 1.0;
  renderer.setClearColor(0x000000, 0);

  const scene = new THREE.Scene();
  scene.environment = studioEnvironment(renderer);
  const camera = new THREE.PerspectiveCamera(30, 1, 0.1, 100);
  camera.position.set(0, 0, 10);
  const VIEW_H = 2 * 10 * Math.tan(THREE.MathUtils.degToRad(15));   // world units visible top to bottom

  // ---------------------------------------------------------------- the capsule
  const R = 0.62, BODY = 0.95;
  const emerald = new THREE.MeshPhysicalMaterial({
    color: 0x0a7049, roughness: 0.16, metalness: 0.0,
    clearcoat: 1, clearcoatRoughness: 0.04, sheen: 0.35, sheenColor: new THREE.Color(0x52ffb0), sheenRoughness: 0.5,
    envMapIntensity: 1.3,
  });
  const gold = new THREE.MeshPhysicalMaterial({ color: 0xf0c050, metalness: 1, roughness: 0.2, clearcoat: 0.35, clearcoatRoughness: 0.12, envMapIntensity: 1.6 });
  const lipGlow = new THREE.MeshStandardMaterial({ color: 0x151510, emissive: 0xffc861, emissiveIntensity: 0, roughness: 0.5 });

  const halfGeo = capsuleHalf(R, BODY);
  const capsule = new THREE.Group();
  const greenHalf = new THREE.Group();
  const goldHalf = new THREE.Group();
  const greenMesh = new THREE.Mesh(halfGeo, emerald);
  greenMesh.rotation.y = Math.PI;                       // the imprint faces the camera at spin 0
  greenHalf.add(greenMesh);
  goldHalf.add(new THREE.Mesh(halfGeo, gold));
  goldHalf.rotation.z = Math.PI;
  const faceGeo = new THREE.CircleGeometry(R * 0.9, 64);
  for (const half of [greenHalf, goldHalf]) {
    const f = new THREE.Mesh(faceGeo, lipGlow);
    f.rotation.x = Math.PI / 2; f.position.y = -0.003;
    half.add(f);
  }
  capsule.add(greenHalf, goldHalf);
  addImprint(emerald);

  // light in the gap when it opens
  const glowTex = radialTexture([[0, "rgba(255,236,170,1)"], [0.2, "rgba(255,208,110,0.7)"], [0.5, "rgba(60,220,150,0.18)"], [1, "rgba(0,0,0,0)"]]);
  const glow = new THREE.Sprite(new THREE.SpriteMaterial({ map: glowTex, blending: THREE.AdditiveBlending, depthWrite: false, transparent: true, opacity: 0 }));
  glow.scale.setScalar(2.4);
  capsule.add(glow);
  const inner = new THREE.PointLight(0xffcf73, 0, 3.2, 1.6);
  capsule.add(inner);

  // ---------------------------------------------------------------- coins
  const COINS = 9;
  const coinGeo = new THREE.CylinderGeometry(0.25, 0.25, 0.05, 72, 1);
  const coinFace = new THREE.MeshPhysicalMaterial({ color: 0xf0c25a, metalness: 1, roughness: 0.24, bumpMap: coinFaceTexture(), bumpScale: 2.2, envMapIntensity: 1.4 });
  const coinEdge = new THREE.MeshPhysicalMaterial({ color: 0xd9a838, metalness: 1, roughness: 0.32, bumpMap: reedTexture(), bumpScale: 1.2, envMapIntensity: 1.2 });
  const coins = [];
  const rnd = mulberry(7);
  for (let i = 0; i < COINS; i++) {
    const m = new THREE.Mesh(coinGeo, [coinEdge, coinFace, coinFace]);
    coins.push({
      mesh: m,
      a0: (i / COINS) * Math.PI * 2 + rnd() * 0.4,
      r: 1.05 + rnd() * 0.4,
      along: (rnd() - 0.5) * 1.2,
      speed: 0.22 + rnd() * 0.12,
      spin: new THREE.Vector3(rnd() * 1.4 + 0.4, rnd() * 0.8, rnd() * 1.2),
      bob: rnd() * Math.PI * 2,
      lag: i * 0.06,
      s: 0.8 + rnd() * 0.35,
    });
    m.scale.setScalar(0);
    capsule.add(m);
  }

  // ---------------------------------------------------------------- lights
  const key = new THREE.DirectionalLight(0xffffff, 2.2); key.position.set(3, 5, 6);
  const rim = new THREE.DirectionalLight(0x5dffb6, 1.8); rim.position.set(-5, 2, -4);
  const warmRim = new THREE.DirectionalLight(0xffc46b, 1.6); warmRim.position.set(5, -2, -3);
  const fill = new THREE.DirectionalLight(0xfff0d0, 1.4); fill.position.set(-4, -3, 5);
  scene.add(key, rim, warmRim, fill);

  // ---------------------------------------------------------------- rig
  const rig = new THREE.Group();       // where on screen, and how big
  const tilt = new THREE.Group();      // which way it lies
  tilt.add(capsule);
  rig.add(tilt);
  scene.add(rig);

  // a soft shadow on the paper under it (it fades on the ink chapters)
  const shadow = new THREE.Sprite(new THREE.SpriteMaterial({
    map: radialTexture([[0, "rgba(13,22,17,0.55)"], [0.45, "rgba(13,22,17,0.18)"], [1, "rgba(13,22,17,0)"]]),
    depthWrite: false, transparent: true, opacity: 0,
  }));
  scene.add(shadow);

  // ---------------------------------------------------------------- the story, one pose per chapter
  // x, y: centre, as a share of half the screen (-1 left/bottom .. 1 right/top)
  // size: capsule length as a share of the screen's shorter side; tilt: degrees it leans; turn: spin about its own axis
  // open: how far the halves part; coins: how far the coins fly out; glow: light in the gap
  const DESK = [
    { x: 0.44, y: 0.2, size: 0.78, tilt: -58, turn: -0.3, open: 0.08, coins: 0.0, glow: 0.0, fade: 1 },     // hero: closed, resting
    { x: 0.5, y: 0.02, size: 0.66, tilt: -24, turn: 0.4, open: 1.0, coins: 1.0, glow: 1.0, fade: 1 },       // formula: opens, coins out
    { x: 0.62, y: 0.5, size: 0.42, tilt: -60, turn: 1.0, open: 0.1, coins: 0.0, glow: 0.0, fade: 0 },      // looks: out of the way while the Reels have the stage
    { x: -0.56, y: -0.12, size: 0.6, tilt: 32, turn: 1.6, open: 0.62, coins: 0.75, glow: 0.5, fade: 1 },    // routine: steps aside
    { x: -0.18, y: -0.5, size: 0.42, tilt: -90, turn: 0.0, open: 0.0, coins: 0.0, glow: 0.0, fade: 1 },     // label: closed, imprint up
    { x: 0.0, y: -0.36, size: 0.56, tilt: -90, turn: 0.15, open: 0.12, coins: 0.2, glow: 0.2, fade: 0, hold: 0.8 }, // handover: out of sight while the hands meet, then rises into the last call
    { x: 0.0, y: 0.04, size: 0.9, tilt: -90, turn: 0.15, open: 0.42, coins: 0.9, glow: 0.85, fade: 0.9 },   // last call: centred, open
  ];
  const PHONE = [
    { x: 0.0, y: 0.5, size: 0.62, tilt: -62, turn: -0.3, open: 0.08, coins: 0.0, glow: 0.0, fade: 1 },
    { x: 0.55, y: 0.62, size: 0.44, tilt: -30, turn: 0.4, open: 1.0, coins: 0.7, glow: 0.9, fade: 0.55 },
    { x: 0.62, y: 0.66, size: 0.34, tilt: -20, turn: 1.0, open: 0.1, coins: 0.0, glow: 0.0, fade: 0 },
    { x: 0.62, y: 0.66, size: 0.34, tilt: 30, turn: 1.6, open: 0.5, coins: 0.4, glow: 0.4, fade: 0.4 },
    { x: 0.6, y: 0.68, size: 0.3, tilt: -90, turn: 0.0, open: 0.0, coins: 0.0, glow: 0.0, fade: 0.4 },
    { x: 0.0, y: 0.24, size: 0.36, tilt: -90, turn: 0.15, open: 0.12, coins: 0.2, glow: 0.2, fade: 0, hold: 0.8 },
    { x: 0.0, y: 0.5, size: 0.56, tilt: -90, turn: 0.15, open: 0.42, coins: 0.8, glow: 0.8, fade: 0.8 },
  ];
  const KEYS = Object.keys(DESK[0]);
  const cur = { ...DESK[0] };
  const target = { ...DESK[0] };
  const lerp = THREE.MathUtils.lerp;
  const smooth = (a, b, x) => { const t = Math.min(1, Math.max(0, (x - a) / (b - a))); return t * t * (3 - 2 * t); };

  function storyTarget(pos, phone) {
    const set = phone ? PHONE : DESK;
    const i = Math.min(set.length - 1, Math.floor(pos));
    const j = Math.min(set.length - 1, i + 1);
    const f = smooth(set[i].hold ?? 0.45, 1, pos - i);   // hold each pose through most of its chapter, then move on
    for (const k of KEYS) target[k] = lerp(set[i][k], set[j][k], f);
  }

  // ---------------------------------------------------------------- framing
  let W = 0, H = 0, quality = 1, phone = false;
  function frame() {
    W = window.innerWidth; H = window.innerHeight;
    phone = W <= 900;
    const dpr = Math.min(window.devicePixelRatio || 1, phone ? 1.25 : 1.5) * quality;
    renderer.setPixelRatio(dpr);
    renderer.setSize(W, H, false);
    camera.aspect = W / H;
    camera.updateProjectionMatrix();
  }

  // ---------------------------------------------------------------- pointer and scroll feel
  const pointer = new THREE.Vector2(), look = new THREE.Vector2();
  window.addEventListener("pointermove", (e) => {
    if (e.pointerType !== "mouse") return;
    pointer.set((e.clientX / W) * 2 - 1, -(e.clientY / H) * 2 + 1);
  }, { passive: true });
  let lastY = window.scrollY, spinV = 0;
  window.addEventListener("scroll", () => { const y = window.scrollY; spinV += (y - lastY) * 0.0016; lastY = y; }, { passive: true });

  // ---------------------------------------------------------------- hotspots (hero only, desktop)
  const spotBox = document.querySelector(".hotspots");
  const spots = spotBox ? [...spotBox.querySelectorAll(".hotspot")] : [];
  const anchors = { green: new THREE.Vector3(0, 1.05, 0), gold: new THREE.Vector3(0, -1.05, 0), seam: new THREE.Vector3(0, 0, 0) };
  const v = new THREE.Vector3();
  spots.forEach((s) => {
    s.addEventListener("click", () => { const open = !s.classList.contains("open"); spots.forEach((o) => o.classList.remove("open")); s.classList.toggle("open", open); });
  });
  document.addEventListener("click", (e) => { if (!e.target.closest(".hotspot")) spots.forEach((o) => o.classList.remove("open")); });
  let spotsOn = false;
  function placeSpots(show) {
    if (!spotBox) return;
    if (show !== spotsOn) {
      spotsOn = show;
      spotBox.classList.toggle("on", show);
      if (show) spotBox.hidden = false;
      else spots.forEach((o) => { o.classList.remove("open"); if (o === document.activeElement) o.blur(); });
      spots.forEach((o) => { o.tabIndex = show ? 0 : -1; });
    }
    if (!show) return;
    rig.updateMatrixWorld(true);
    for (const s of spots) {
      const a = anchors[s.dataset.spot];
      if (!a) continue;
      v.copy(a);
      if (s.dataset.spot === "green") greenHalf.localToWorld(v.set(0, 1.05, 0));
      else if (s.dataset.spot === "gold") goldHalf.localToWorld(v.set(0, 1.05, 0));
      else capsule.localToWorld(v.set(0, 0, R * 0.95));
      v.project(camera);
      const x = (v.x * 0.5 + 0.5) * W, y = (-v.y * 0.5 + 0.5) * H;
      s.style.transform = `translate(${x.toFixed(1)}px, ${y.toFixed(1)}px)`;
      s.classList.toggle("flip", x > W - 270);
    }
  }

  // ---------------------------------------------------------------- pose
  let ink = 0;
  function pose(t, dt, still) {
    const story = window.__rxtStory;
    storyTarget(STILL_AT !== null ? STILL_AT : still ? (story ? story.chapter : 0) : (story ? story.pos : 0), phone);
    const k = still ? 1 : 1 - Math.pow(0.0015, dt);     // ease towards the story's pose
    for (const key of KEYS) cur[key] = lerp(cur[key], target[key], k);

    const unit = Math.min(VIEW_H, VIEW_H * camera.aspect);
    const L = 2 * (BODY + R) + 0.4;                      // capsule length, closed, in world units
    const scale = (cur.size * unit) / L;
    const float = still ? 0 : Math.sin(t * 0.9) * 0.05 * scale;
    rig.position.set(cur.x * VIEW_H * camera.aspect * 0.5, cur.y * VIEW_H * 0.5 + float, 0);
    rig.scale.setScalar(scale);
    tilt.rotation.z = THREE.MathUtils.degToRad(cur.tilt);

    spinV *= Math.pow(0.04, dt);
    const idle = still ? 0 : Math.sin(t * 0.35) * 0.22;
    capsule.rotation.y = cur.turn + idle + (still ? 0 : spinV);

    const gap = 0.24 * cur.open;
    greenHalf.position.y = gap;
    goldHalf.position.y = -gap;
    greenHalf.rotation.z = 0.05 * cur.open;
    goldHalf.rotation.z = Math.PI - 0.05 * cur.open;

    const want = document.body.classList.contains("tone-ink") ? 1 : 0;
    ink = still ? want : lerp(ink, want, 1 - Math.pow(0.02, dt));
    const breathe = still ? 1 : 0.9 + 0.1 * Math.sin(t * 2.1);
    const g = cur.glow * breathe;
    glow.material.opacity = g * (0.35 + 0.55 * ink);     // a glow reads on ink, a hint on paper
    glow.scale.setScalar(2.0 + 0.6 * cur.open);
    inner.intensity = 9 * g;
    lipGlow.emissiveIntensity = 2.4 * cur.open;
    rim.intensity = 0.8 + 1.4 * ink;
    renderer.toneMappingExposure = 1.0 + 0.08 * ink;

    for (const c of coins) {
      const p = Math.min(1, Math.max(0, cur.coins * 1.15 - c.lag));
      const a = c.a0 + (still ? 0 : t * c.speed);
      const r = c.r * p;
      c.mesh.position.set(Math.cos(a) * r, c.along * p + (still ? 0 : Math.sin(t * 1.1 + c.bob) * 0.05), Math.sin(a) * r);
      c.mesh.scale.setScalar(c.s * Math.min(1, p * 1.6));
      c.mesh.visible = p > 0.01;
      const st = still ? c.bob : t;
      c.mesh.rotation.set(st * c.spin.x * 0.6 + c.bob, st * c.spin.y * 0.6, st * c.spin.z * 0.6 + 0.8);
    }

    if (!still && !phone) {
      look.lerp(pointer, Math.min(1, dt * 3));
      rig.rotation.y = look.x * 0.3;
      rig.rotation.x = -look.y * 0.16;
    } else { rig.rotation.set(0, 0, 0); }

    shadow.position.set(rig.position.x, rig.position.y - scale * (0.9 + 0.5 * Math.abs(Math.cos(tilt.rotation.z))) - float, -1);
    shadow.scale.set(scale * 4.2, scale * 0.9, 1);
    shadow.material.opacity = 0.55 * (1 - ink) * (1 - cur.coins * 0.4);

    canvas.style.opacity = cur.fade.toFixed(3);
    placeSpots(!phone && !still && STILL_AT === null && (story ? story.pos : 0) < 0.55 && cur.open < 0.3);
  }

  // ---------------------------------------------------------------- loop
  const clock = new THREE.Clock(false);
  let t = 0, running = false, shown = false, lastStill = -1;
  const onLanding = () => document.body.classList.contains("landing");
  function render() {
    renderer.render(scene, camera);
    if (!shown) { shown = true; box.classList.add("is-live"); }
  }
  let seen = 0, slow = 0, frames = 0, stirred = 0, blank = false;
  // Full speed while you scroll or move the mouse; every other frame when it only floats; nothing while it is hidden.
  const stir = () => { stirred = performance.now(); };
  window.addEventListener("scroll", stir, { passive: true });
  window.addEventListener("pointermove", stir, { passive: true });
  function tick() {
    if (++frames % 2 && performance.now() - stirred > 600) return;
    const busy = performance.now() - stirred < 600, raw = clock.getDelta();
    if (busy) seen++; if (busy && raw > 1 / 40) slow++;
    if (seen >= 120) { if (slow > 40 && quality > 0.6) { quality = quality > 0.8 ? 0.75 : 0.55; frame(); } seen = slow = 0; }
    const dt = Math.min(0.05, raw);
    t += dt;
    pose(t, dt, false);
    if (cur.fade < 0.01 && target.fade < 0.01) { if (blank) return; blank = true; } else blank = false;   // out of sight: one last frame, then rest
    render();
  }
  function still(force) {
    const story = window.__rxtStory;
    const ch = STILL_AT !== null ? STILL_AT : story ? story.chapter : 0;
    if (!force && ch === lastStill) return;
    lastStill = ch;
    pose(0, 0, true); render();
  }
  function update() {
    const motion = !reduce.matches && STILL_AT === null;
    const live = onLanding() && !document.hidden && motion;
    if (live && !running) { running = true; clock.start(); renderer.setAnimationLoop(tick); }
    if (!live && running) { running = false; clock.stop(); renderer.setAnimationLoop(null); }
    if (!live) placeSpots(false);
    if (!motion && onLanding()) still(true);
  }
  // less motion: redraw only when the chapter changes
  window.addEventListener("scroll", () => { if (!running && onLanding()) still(false); }, { passive: true });

  let rt = 0;
  window.addEventListener("resize", () => { clearTimeout(rt); rt = setTimeout(() => { frame(); if (!running) still(true); }, 100); });
  document.addEventListener("visibilitychange", update);
  reduce.addEventListener?.("change", update);
  new MutationObserver(update).observe(document.body, { attributes: true, attributeFilter: ["class"] });
  canvas.addEventListener("webglcontextlost", (e) => { e.preventDefault(); box.classList.remove("is-live"); placeSpots(false); });

  frame();
  update();
}

// ================================================================== helpers

// One half of a capsule, as a lathe: a flat open end with a rounded lip at y = 0, the straight body,
// then the domed tip. UVs run around (u) and along (v) so a texture can wrap it like a label.
function capsuleHalf(R, BODY) {
  const pts = [];
  const lip = 0.06;
  pts.push(new THREE.Vector2(0.0001, 0));
  pts.push(new THREE.Vector2(R - lip, 0));
  for (let i = 1; i <= 8; i++) {                        // rounded lip
    const a = (i / 8) * (Math.PI / 2);
    pts.push(new THREE.Vector2(R - lip + Math.sin(a) * lip, lip - Math.cos(a) * lip));
  }
  pts.push(new THREE.Vector2(R, BODY));
  for (let i = 1; i <= 40; i++) {                       // dome
    const a = (i / 40) * (Math.PI / 2);
    pts.push(new THREE.Vector2(Math.cos(a) * R, BODY + Math.sin(a) * R));
  }
  pts[pts.length - 1].x = 0.0001;
  const g = new THREE.LatheGeometry(pts, 160);
  const p = g.attributes.position, uv = g.attributes.uv;
  const L = BODY + R;
  for (let i = 0; i < p.count; i++) uv.setY(i, p.getY(i) / L);   // u stays the lathe's own (around)
  return g;
}

function addImprint(mat) {
  // A label wrapped on the half: u (0..1) goes around, v (0..1) goes from the open end to the tip.
  const w = 2048, h = 1024;
  const bump = document.createElement("canvas"); bump.width = w; bump.height = h;
  const rough = document.createElement("canvas"); rough.width = w; rough.height = h;
  const draw = () => {
    for (const [cv, bg, ink] of [[bump, "#fff", "#000"], [rough, "rgb(40,40,40)", "rgb(120,120,120)"]]) {
      const g = cv.getContext("2d");
      g.fillStyle = bg; g.fillRect(0, 0, w, h);
      g.save();
      // text runs along the capsule, on the side that faces the camera
      g.translate(w * 0.5, h * 0.7);                     // centred on the straight part of the half
      g.rotate(-Math.PI / 2);
      g.scale(1, 0.8);                                   // undo the label's stretch around the circumference
      g.fillStyle = ink;
      g.font = '800 150px "Inter", system-ui, sans-serif';
      g.textAlign = "center"; g.textBaseline = "middle";
      g.letterSpacing = "6px";
      g.fillText("RXT", 0, 0);
      g.restore();
    }
    mat.bumpMap?.dispose(); mat.roughnessMap?.dispose();
    const bt = new THREE.CanvasTexture(bump);
    const rt = new THREE.CanvasTexture(rough);
    bt.anisotropy = rt.anisotropy = 8;
    mat.bumpMap = bt; mat.bumpScale = 3.5;
    mat.roughnessMap = rt; mat.roughness = 1;
    mat.needsUpdate = true;
  };
  draw();
  document.fonts?.load?.('800 150px "Inter"').then(draw).catch(() => {});
}

function coinFaceTexture() {
  const s = 512, c = document.createElement("canvas"); c.width = c.height = s;
  const g = c.getContext("2d");
  g.fillStyle = "#808080"; g.fillRect(0, 0, s, s);
  const cx = s / 2;
  // raised rim, a sunken field, a fine ring of beads, and the RXT mark raised in the middle
  g.fillStyle = "#e6e6e6"; g.beginPath(); g.arc(cx, cx, s * 0.5, 0, 7); g.fill();
  g.fillStyle = "#5a5a5a"; g.beginPath(); g.arc(cx, cx, s * 0.43, 0, 7); g.fill();
  g.fillStyle = "#b0b0b0";
  for (let i = 0; i < 72; i++) {
    const a = (i / 72) * Math.PI * 2;
    g.beginPath(); g.arc(cx + Math.cos(a) * s * 0.395, cx + Math.sin(a) * s * 0.395, s * 0.009, 0, 7); g.fill();
  }
  g.save();
  g.translate(cx, cx); g.rotate(-Math.PI / 6); g.scale(s / 24 * 0.62, s / 24 * 0.62); g.translate(-12, -12);
  g.fillStyle = "#f2f2f2";
  const rr = (x, y, w, h, r) => { g.beginPath(); g.roundRect(x, y, w, h, r); g.fill(); };
  g.beginPath(); g.arc(7.3, 3.2, 1.45, 0, 7); g.fill();
  rr(5.5, 4.7, 3.6, 14.6, 1.8);
  rr(14.9, 4.7, 3.6, 14.6, 1.8);
  g.beginPath(); g.arc(16.7, 20.8, 1.45, 0, 7); g.fill();
  g.restore();
  const t = new THREE.CanvasTexture(c);
  t.anisotropy = 4;
  return t;
}

function reedTexture() {
  const c = document.createElement("canvas"); c.width = 512; c.height = 8;
  const g = c.getContext("2d");
  for (let x = 0; x < 512; x++) {
    const v = 128 + 110 * Math.sin((x / 512) * Math.PI * 2 * 90);
    g.fillStyle = `rgb(${v},${v},${v})`; g.fillRect(x, 0, 1, 8);
  }
  return new THREE.CanvasTexture(c);
}

function radialTexture(stops) {
  const s = 256, c = document.createElement("canvas"); c.width = c.height = s;
  const g = c.getContext("2d");
  const gr = g.createRadialGradient(s / 2, s / 2, 0, s / 2, s / 2, s / 2);
  for (const [o, col] of stops) gr.addColorStop(o, col);
  g.fillStyle = gr; g.fillRect(0, 0, s, s);
  const t = new THREE.CanvasTexture(c);
  t.colorSpace = THREE.SRGBColorSpace;
  return t;
}

// A dim photo studio with a few soft boxes: this is what the gold and the glossy green reflect.
function studioEnvironment(renderer) {
  const env = new THREE.Scene();
  const room = new THREE.Mesh(new THREE.BoxGeometry(20, 20, 20), new THREE.MeshBasicMaterial({ color: 0x14150f, side: THREE.BackSide }));
  env.add(room);
  const panel = (w, h, color, strength, pos, look) => {
    const m = new THREE.Mesh(new THREE.PlaneGeometry(w, h), new THREE.MeshBasicMaterial({ color: new THREE.Color(color).multiplyScalar(strength), side: THREE.DoubleSide }));
    m.position.set(...pos); m.lookAt(...look); env.add(m);
  };
  panel(8, 3, 0xffffff, 6, [0, 7, 3], [0, 0, 0]);        // big overhead soft box
  panel(3, 7, 0xffffff, 4, [-8, 1, 4], [0, 0, 0]);       // left strip
  panel(2.5, 6, 0xfff1d6, 3.5, [8, 0, 3], [0, 0, 0]);    // warm right strip
  panel(6, 2, 0x37d98f, 2.4, [0, -6, -4], [0, 0, 0]);    // green bounce from below and behind
  panel(4, 4, 0xffffff, 1.2, [0, 1, 9], [0, 0, 0]);      // soft front fill
  panel(5, 3, 0xfff4e0, 2.2, [-6, -5, 5], [0, 0, 0]);    // low warm card, keeps the gold's shadow side golden
  const pmrem = new THREE.PMREMGenerator(renderer);
  const tex = pmrem.fromScene(env, 0.02).texture;
  pmrem.dispose();
  return tex;
}

function mulberry(a) {
  return () => { a |= 0; a = (a + 0x6D2B79F5) | 0; let t = Math.imul(a ^ (a >>> 15), 1 | a); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
}
