// The landing page's 3D hero: an RXT capsule (an emerald half and a gold half) that opens and lets gold
// coins out, which then circle around it. It says "a prescription for your money".
// Decoration only. If WebGL is missing, the still picture in .hero-3d stays up. It renders only while the
// landing page is showing and the tab is visible. People who ask for less motion get one still frame.
import * as THREE from "/vendor/three.module.min.js";

const box = document.querySelector(".hero-3d");
const canvas = box && box.querySelector("canvas");
const params = new URLSearchParams(location.search);
const STILL_AT = params.has("still") ? (Number(params.get("still")) || 6) : null;   // ?still=2 draws that moment (poster, checks)

if (canvas) {
  try { start(); } catch (e) { console.warn("3D hero off:", e); }
}

function start() {
  const reduce = window.matchMedia("(prefers-reduced-motion: reduce)");
  const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: true, powerPreference: "high-performance" });
  if (!renderer.getContext()) throw new Error("no WebGL");
  renderer.outputColorSpace = THREE.SRGBColorSpace;
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.toneMappingExposure = 1.05;
  renderer.setClearColor(0x000000, 0);

  const scene = new THREE.Scene();
  scene.environment = studioEnvironment(renderer);
  const camera = new THREE.PerspectiveCamera(28, 1, 0.1, 100);

  // ---------------------------------------------------------------- the capsule
  const R = 0.62;            // capsule radius
  const BODY = 0.95;         // straight part of each half
  const HALF = BODY + R;     // length of one half

  const emerald = new THREE.MeshPhysicalMaterial({
    color: 0x0b6e45, roughness: 0.16, metalness: 0.0,
    clearcoat: 1, clearcoatRoughness: 0.04, sheen: 0.4, sheenColor: new THREE.Color(0x52ffb0), sheenRoughness: 0.5,
    envMapIntensity: 1.25,
  });
  const gold = new THREE.MeshPhysicalMaterial({
    color: 0xf0c050, metalness: 1, roughness: 0.18, clearcoat: 0.35, clearcoatRoughness: 0.12, envMapIntensity: 1.6,
  });
  const lipGlow = new THREE.MeshStandardMaterial({ color: 0x151510, emissive: 0xffc861, emissiveIntensity: 0.0, roughness: 0.5 });

  const halfGeo = capsuleHalf(R, BODY);
  const capsule = new THREE.Group();
  const greenHalf = new THREE.Group();
  const goldHalf = new THREE.Group();
  const greenMesh = new THREE.Mesh(halfGeo, emerald);
  greenMesh.rotation.y = Math.PI;                                  // the imprint (u = 0.5) faces the camera
  greenHalf.add(greenMesh);
  goldHalf.add(new THREE.Mesh(halfGeo, gold));
  goldHalf.rotation.z = Math.PI;                                   // points the other way
  // the open ends glow from inside
  const faceGeo = new THREE.CircleGeometry(R * 0.9, 64);
  for (const [half, sign] of [[greenHalf, 1], [goldHalf, 1]]) {
    const f = new THREE.Mesh(faceGeo, lipGlow);
    f.rotation.x = Math.PI / 2 * sign; f.position.y = -0.003;
    half.add(f);
  }
  capsule.add(greenHalf, goldHalf);

  // "RXT" pressed into the green half, the way real tablets carry an imprint
  addImprint(emerald);

  // ---------------------------------------------------------------- glow in the gap
  const glowTex = radialTexture([[0, "rgba(255,236,170,1)"], [0.18, "rgba(255,208,110,0.75)"], [0.45, "rgba(60,220,150,0.22)"], [1, "rgba(0,0,0,0)"]]);
  const glow = new THREE.Sprite(new THREE.SpriteMaterial({ map: glowTex, blending: THREE.AdditiveBlending, depthWrite: false, transparent: true, opacity: 0 }));
  glow.scale.setScalar(2.6);
  capsule.add(glow);
  const inner = new THREE.PointLight(0xffcf73, 0, 3.2, 1.6);
  capsule.add(inner);

  // ---------------------------------------------------------------- coins
  const COINS = 9;
  const coinGeo = new THREE.CylinderGeometry(0.25, 0.25, 0.05, 72, 1);
  const faceTex = coinFaceTexture();
  const coinFace = new THREE.MeshPhysicalMaterial({ color: 0xf0c25a, metalness: 1, roughness: 0.24, bumpMap: faceTex, bumpScale: 2.2, envMapIntensity: 1.4 });
  const edgeTex = reedTexture();
  const coinEdge = new THREE.MeshPhysicalMaterial({ color: 0xd9a838, metalness: 1, roughness: 0.32, bumpMap: edgeTex, bumpScale: 1.2, envMapIntensity: 1.2 });
  const coins = [];
  const rnd = mulberry(7);
  for (let i = 0; i < COINS; i++) {
    const m = new THREE.Mesh(coinGeo, [coinEdge, coinFace, coinFace]);
    const c = {
      mesh: m,
      a0: (i / COINS) * Math.PI * 2 + rnd() * 0.4,      // start angle on the orbit
      r: 1.0 + rnd() * 0.38,                            // orbit radius (around the capsule's axis)
      along: (rnd() - 0.5) * 1.1,                        // where along the capsule
      speed: 0.22 + rnd() * 0.12,
      spin: new THREE.Vector3(rnd() * 1.4 + 0.4, rnd() * 0.8, rnd() * 1.2),
      bob: rnd() * Math.PI * 2,
      delay: 0.95 + i * 0.07,
      s: 0.8 + rnd() * 0.35,
    };
    m.scale.setScalar(0);
    coins.push(c);
    capsule.add(m);
  }

  // ---------------------------------------------------------------- specks of light leaving the gap
  const SPECKS = 110;
  const speckGeo = new THREE.BufferGeometry();
  const sp = new Float32Array(SPECKS * 3), sc = new Float32Array(SPECKS * 3);
  const speck = [];
  for (let i = 0; i < SPECKS; i++) {
    speck.push({ a: rnd() * Math.PI * 2, y: (rnd() - 0.5) * 0.5, v: 0.12 + rnd() * 0.3, t: rnd(), life: 3 + rnd() * 3 });
    const warm = rnd() < 0.45;
    const col = new THREE.Color(warm ? 0xffd27a : 0x4dffae);
    sc.set([col.r, col.g, col.b], i * 3);
  }
  speckGeo.setAttribute("position", new THREE.BufferAttribute(sp, 3));
  speckGeo.setAttribute("color", new THREE.BufferAttribute(sc, 3));
  const speckMat = new THREE.PointsMaterial({
    size: 0.05, map: radialTexture([[0, "rgba(255,255,255,1)"], [0.3, "rgba(255,255,255,0.5)"], [1, "rgba(255,255,255,0)"]]),
    vertexColors: true, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, opacity: 0,
  });
  const specks = new THREE.Points(speckGeo, speckMat);
  capsule.add(specks);

  // ---------------------------------------------------------------- lights (on top of the studio reflections)
  const key = new THREE.DirectionalLight(0xffffff, 2.2); key.position.set(3, 5, 6);
  const rim = new THREE.DirectionalLight(0x5dffb6, 2.4); rim.position.set(-5, 2, -4);
  const warmRim = new THREE.DirectionalLight(0xffc46b, 1.6); warmRim.position.set(5, -2, -3);
  const fill = new THREE.DirectionalLight(0xfff0d0, 1.3); fill.position.set(-4, -3, 5);
  scene.add(key, rim, warmRim, fill);

  // ---------------------------------------------------------------- rig: float, tilt, mouse parallax
  const rig = new THREE.Group();
  const tilt = new THREE.Group();
  tilt.rotation.z = THREE.MathUtils.degToRad(-62);                  // lies across the screen, rising to the right
  tilt.add(capsule);
  rig.add(tilt);
  scene.add(rig);

  // ---------------------------------------------------------------- framing: fit the gap above the headline
  const SUBJECT_W = 5.0, SUBJECT_H = 3.35;   // world units the scene needs on screen (capsule + coin orbit)
  let W = 0, H = 0, quality = 1;
  function frame() {
    W = window.innerWidth; H = box.clientHeight || window.innerHeight;
    // 1.5x looks the same as 2x for this soft, glossy scene and is ~45% fewer pixels to draw;
    // a computer that still can't keep up drops lower (see tick)
    const dpr = Math.min(window.devicePixelRatio || 1, 1.5) * quality;
    renderer.setPixelRatio(dpr);
    renderer.setSize(W, H, false);

    const header = document.querySelector(".header");
    const badge = document.querySelector(".hero-copy .badge");
    const h1 = document.querySelector(".hero h1");
    const phone = W <= 700;
    // on phones the stage scrolls with the page, so measure from the top of the page, not the screen
    const sy = phone ? -box.getBoundingClientRect().top : 0;
    const top = (header ? header.getBoundingClientRect().bottom : 70) + sy;
    let bottom = (badge ? badge.getBoundingClientRect().top : H * 0.45) + sy;
    // desktop: the object may sit a little behind the badge and the first line of the headline.
    // phones: keep it fully clear of the text.
    if (h1 && !phone) bottom = Math.max(bottom, Math.min(h1.getBoundingClientRect().top - 6, H * 0.6));
    if (phone) bottom -= 10;
    const availH = Math.max(120, bottom - top + (phone ? -6 : 10));
    const availW = W * (phone ? 0.92 : W < 1100 ? 0.82 : 0.6);
    const k = Math.min(availW / SUBJECT_W, availH / SUBJECT_H);   // px per world unit
    const cy = top + (bottom - top) / 2;

    // shift the lens so the object's centre lands on cy without looking at it from below
    const s = Math.abs(H / 2 - cy);
    const fullH = H + 2 * s;
    const y0 = cy < H / 2 ? 2 * s : 0;
    camera.aspect = W / fullH;
    const D = fullH / (2 * k * Math.tan(THREE.MathUtils.degToRad(camera.fov / 2)));
    camera.position.set(0, 0, D);
    camera.lookAt(0, 0, 0);
    camera.setViewOffset(W, fullH, 0, y0, W, H);
    camera.updateProjectionMatrix();
  }

  // ---------------------------------------------------------------- motion
  const pointer = new THREE.Vector2();
  const look = new THREE.Vector2();
  window.addEventListener("pointermove", (e) => {
    if (e.pointerType !== "mouse") return;
    pointer.set((e.clientX / W) * 2 - 1, -(e.clientY / H) * 2 + 1);
  }, { passive: true });

  const ease = (t) => 1 - Math.pow(1 - Math.min(1, Math.max(0, t)), 3);
  const easeIO = (t) => { t = Math.min(1, Math.max(0, t)); return t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2; };
  const tmp = new THREE.Vector3();

  function pose(t, dt, still) {
    // entrance (0 to ~2 s): rises and turns in, then the halves part
    const rise = ease(t / 1.3);
    rig.position.y = (1 - rise) * -0.6 + (still ? 0 : Math.sin(t * 0.9) * 0.06);
    rig.scale.setScalar(0.82 + 0.18 * rise);
    capsule.rotation.y = (1 - rise) * -1.6 + (still ? 0 : Math.sin(t * 0.35) * 0.28) - 0.25;

    const open = easeIO((t - 0.7) / 1.1);
    const gap = 0.2 * open;
    greenHalf.position.y = gap;
    goldHalf.position.y = -gap;
    greenHalf.rotation.z = 0.05 * open;        // the halves lean apart a touch
    goldHalf.rotation.z = Math.PI - 0.05 * open;

    const breathe = still ? 1 : 0.9 + 0.1 * Math.sin(t * 2.1);
    glow.material.opacity = 0.85 * open * breathe;
    glow.scale.setScalar(2.2 + 0.5 * open);
    inner.intensity = 9 * open * breathe;
    lipGlow.emissiveIntensity = 2.4 * open;

    // coins burst out of the gap, then circle the capsule
    for (const c of coins) {
      const p = ease((t - c.delay) / 1.0);
      const a = c.a0 + (t - c.delay) * c.speed * (still ? 0 : 1) + (still ? 0 : 0);
      const r = c.r * p;
      c.mesh.position.set(Math.cos(a) * r, c.along * p + (still ? 0 : Math.sin(t * 1.1 + c.bob) * 0.05), Math.sin(a) * r);
      c.mesh.scale.setScalar(c.s * Math.min(1, p * 1.4));
      const spinT = still ? c.bob : t;
      c.mesh.rotation.set(spinT * c.spin.x * 0.6 + c.bob, spinT * c.spin.y * 0.6, spinT * c.spin.z * 0.6 + 0.8);
    }

    // specks drift out of the gap and fade
    speckMat.opacity = 0.9 * open;
    const pos = specks.geometry.attributes.position;
    for (let i = 0; i < SPECKS; i++) {
      const q = speck[i];
      if (!still) q.t += dt / q.life;
      if (q.t > 1) { q.t -= 1; q.a = Math.random() * Math.PI * 2; }
      const d = 0.35 + q.t * (1.6 + q.v * 3);
      tmp.set(Math.cos(q.a) * d, q.y * (1 + q.t * 2), Math.sin(q.a) * d);
      pos.setXYZ(i, tmp.x, tmp.y, tmp.z);
    }
    pos.needsUpdate = true;

    // mouse parallax (computers only)
    if (!still) {
      look.lerp(pointer, Math.min(1, dt * 3));
      rig.rotation.y = look.x * 0.32;
      rig.rotation.x = -look.y * 0.18;
    }
  }

  // ---------------------------------------------------------------- loop
  const clock = new THREE.Clock(false);
  let t = 0, running = false, shown = false;
  const onLanding = () => document.body.classList.contains("landing");
  function render() {
    renderer.render(scene, camera);
    if (!shown) { shown = true; box.classList.add("is-live"); }
  }
  let seen = 0, slow = 0;
  function tick() {
    const raw = clock.getDelta();
    // every ~2 s: if more than a third of frames ran late, draw at a lower resolution
    seen++; if (raw > 1 / 40) slow++;
    if (seen >= 120) { if (slow > 40 && quality > 0.6) { quality = quality > 0.8 ? 0.7 : 0.5; frame(); } seen = slow = 0; }
    const dt = Math.min(0.05, raw);
    t += dt;
    pose(t, dt, false);
    render();
  }
  function still() { pose(STILL_AT ?? 6, 0, true); render(); }
  function update() {
    const motion = !reduce.matches && STILL_AT === null;
    const live = onLanding() && !document.hidden && motion;
    if (live && !running) { running = true; clock.start(); renderer.setAnimationLoop(tick); }
    if (!live && running) { running = false; clock.stop(); renderer.setAnimationLoop(null); }
    if (!motion && onLanding()) still();
  }

  let rt = 0;
  window.addEventListener("resize", () => { clearTimeout(rt); rt = setTimeout(() => { frame(); if (!running) still(); }, 100); });
  document.addEventListener("visibilitychange", update);
  reduce.addEventListener?.("change", update);
  new MutationObserver(update).observe(document.body, { attributes: true, attributeFilter: ["class"] });
  canvas.addEventListener("webglcontextlost", (e) => { e.preventDefault(); box.classList.remove("is-live"); });

  frame();
  // the headline font changes the layout a little once it loads
  document.fonts?.ready?.then(() => { frame(); if (!running) still(); });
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

// A dark photo studio with a few soft boxes: this is what the gold and the glossy green reflect.
function studioEnvironment(renderer) {
  const env = new THREE.Scene();
  const room = new THREE.Mesh(new THREE.BoxGeometry(20, 20, 20), new THREE.MeshBasicMaterial({ color: 0x050706, side: THREE.BackSide }));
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
