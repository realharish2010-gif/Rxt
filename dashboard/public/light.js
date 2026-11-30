// Specks of light drifting up through the green light behind the signed-in pages.
// Decoration only: stops when the tab is hidden or on the landing page, and is off for people who
// ask for less motion.
(() => {
  const canvas = document.querySelector(".b-motes");
  if (!canvas) return;
  const ctx = canvas.getContext("2d");
  if (!ctx) return;
  const reduce = window.matchMedia("(prefers-reduced-motion: reduce)");
  let W = 0, H = 0, dpr = 1, srcY = 0.50, motes = [], raf = 0, last = 0;

  const rnd = (a, b) => a + Math.random() * (b - a);
  // more specks near the middle of the light, fewer at its edges
  const spreadX = () => W / 2 + (Math.random() + Math.random() + Math.random() - 1.5) * W * 0.2;
  function spawn(m, fresh) {
    m.x = spreadX();
    m.y = fresh ? rnd(H * 0.05, H * srcY) : H * srcY + rnd(-8, 12);
    m.r = rnd(0.5, 1.7);
    m.vy = rnd(8, 26);              // px a second, upward
    m.sway = rnd(4, 14); m.phase = rnd(0, Math.PI * 2); m.freq = rnd(0.3, 0.9);
    m.tw = rnd(1.2, 3.2);           // twinkle speed
    m.hue = Math.random() < 0.2 ? 1 : 0; // a few pale, almost white specks
    m.x0 = m.x;
    return m;
  }
  function size() {
    const r = canvas.getBoundingClientRect();
    W = r.width; H = r.height;
    dpr = 1;   // the specks are soft dots, so plain resolution looks the same and is far less to clear each frame
    canvas.width = Math.round(W * dpr); canvas.height = Math.round(H * dpr);
    srcY = window.innerWidth <= 900 ? 0.40 : 0.50;
    const n = window.innerWidth <= 900 ? 30 : 70;
    motes = Array.from({ length: n }, () => spawn({}, true));
  }
  // one soft dot per colour, drawn once and stamped for every speck (a new gradient per speck per
  // frame was slow)
  const dots = ["90,230,165", "220,255,238"].map((c) => {
    const d = document.createElement("canvas"), R = 16;
    d.width = d.height = R * 2;
    const g = d.getContext("2d"), r = g.createRadialGradient(R, R, 0, R, R, R);
    r.addColorStop(0, `rgba(${c},1)`); r.addColorStop(0.35, `rgba(${c},0.45)`); r.addColorStop(1, `rgba(${c},0)`);
    g.fillStyle = r; g.fillRect(0, 0, R * 2, R * 2);
    return d;
  });
  const live = () => document.body.classList.contains("app") && !reduce.matches && !document.hidden && W > 0;

  function frame(now) {
    raf = 0;
    if (!live()) { ctx.clearRect(0, 0, canvas.width, canvas.height); return; }
    const dt = Math.min(0.05, (now - (last || now)) / 1000);
    last = now;
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    ctx.clearRect(0, 0, W, H);
    const top = H * 0.02, src = H * srcY;
    for (const m of motes) {
      m.y -= m.vy * dt;
      m.x = m.x0 + Math.sin(now / 1000 * m.freq + m.phase) * m.sway;
      if (m.y < top) spawn(m, false);
      // brightest just above the source, fading out as it rises
      const life = Math.max(0, Math.min(1, (m.y - top) / (src - top)));
      const tw = 0.55 + 0.45 * Math.sin(now / 1000 * m.tw + m.phase);
      const a = Math.min(1, life * 1.4) * tw * 0.85;
      if (a < 0.02) continue;
      const rr = m.r * 4;
      ctx.globalAlpha = a;
      ctx.drawImage(dots[m.hue], m.x - rr, m.y - rr, rr * 2, rr * 2);
    }
    ctx.globalAlpha = 1;
    raf = requestAnimationFrame(frame);
  }
  const start = () => { if (!W && document.body.classList.contains("app")) size(); if (!raf && live()) { last = 0; raf = requestAnimationFrame(frame); } };

  // ------------------------------------------------------------ the light's still layers, drawn once
  // The fans of light and the rays used CSS masks and blend modes, and the rays slid sideways all the
  // time. The browser had to repaint those big masked layers every frame, which made the whole page
  // lag on computers too. Now each layer is drawn once into a picture with its fade already applied,
  // and only moved (sway, pulse) as a whole, which the graphics card does for free.
  const beam = canvas.closest(".rxt-beam");
  const urls = [];
  function paintLayer(el, w, h, scale, draw) {
    const c = document.createElement("canvas");
    c.width = Math.max(1, Math.round(w * scale)); c.height = Math.max(1, Math.round(h * scale));
    const g = c.getContext("2d");
    if (!g) return Promise.resolve(false);
    g.scale(scale, scale);
    draw(g);
    return new Promise((done) => c.toBlob((blob) => {
      if (!blob) return done(false);
      const url = URL.createObjectURL(blob);
      urls.push(url);
      el.style.backgroundImage = `url("${url}")`;
      done(true);
    }));
  }
  // CSS radial-gradient(ellipse rx ry at cx cy, ...) used as a fade: keep only what's inside it
  function fade(g, cx, cy, rx, ry, stops) {
    g.save();
    g.globalCompositeOperation = "destination-in";
    g.translate(cx, cy); g.scale(rx, ry);
    const r = g.createRadialGradient(0, 0, 0, 0, 0, 1);
    for (const [at, a] of stops) r.addColorStop(at, `rgba(0,0,0,${a})`);
    g.fillStyle = r;
    g.fillRect(-cx / rx - 1, -cy / ry - 1, 1e4, 1e4);
    g.restore();
  }
  // CSS conic-gradient(from <from>deg at cx cy, <colour> <deg>, ...)
  function fan(g, w, h, cy, from, stops) {
    const k = g.createConicGradient((from - 90) * Math.PI / 180, w / 2, cy);
    for (const [col, deg] of stops) k.addColorStop(Math.min(1, deg / 360), col);
    g.fillStyle = k; g.fillRect(0, 0, w, h);
    fade(g, w / 2, cy, w * 0.5, h * 0.76, [[0, 1], [0.38, 0.55], [0.74, 0]]);
  }
  // The CSS layers were blended in "screen" mode, which brightens what's under them. Blending costs
  // the graphics card a lot on big layers, so the pictures are drawn plainly but a bit stronger.
  const FB = 1.4, RB = 1.5;
  const G = (a) => `rgba(31,178,115,${a * FB})`, M = (a) => `rgba(80,220,160,${a * FB})`, P = (a) => `rgba(150,245,200,${a * FB})`, T = "rgba(31,178,115,0)";
  const FAN1 = [[T, 0], [G(0.16), 4], [T, 9], [G(0.10), 14], [T, 17], [M(0.20), 24], [T, 31], [G(0.12), 38], [T, 41], [`rgba(110,235,175,${0.24 * FB})`, 45], [T, 52], [G(0.10), 58], [T, 63], [M(0.17), 70], [T, 76], [G(0.12), 82], [T, 88], [T, 360]];
  const FAN2 = [[T, 0], [P(0.10), 3], [T, 6], [G(0.14), 12], [T, 20], [P(0.12), 27], [T, 30], [G(0.16), 36], [T, 44], [P(0.10), 51], [T, 54], [G(0.14), 61], [T, 69], [T, 360]];
  let bakedFor = "";
  function bake() {
    if (!beam || !document.body.classList.contains("app")) return;
    const r = beam.getBoundingClientRect();
    const w = Math.round(r.width), h = Math.round(r.height);
    const key = `${w}x${h}`;
    if (!w || !h || key === bakedFor) return;
    if (!("createConicGradient" in CanvasRenderingContext2D.prototype)) return;   // old browsers keep the CSS version
    bakedFor = key;
    const cy = h * (window.innerWidth <= 900 ? 0.40 : 0.50);
    const sharp = Math.min(window.devicePixelRatio || 1, 2);
    const old = urls.splice(0);
    Promise.all([
      paintLayer(beam.querySelector(".b-fan-1"), w, h, 1, (g) => fan(g, w, h, cy, -44, FAN1)),
      paintLayer(beam.querySelector(".b-fan-2"), w, h, 1, (g) => fan(g, w, h, cy, -36, FAN2)),
      paintLayer(beam.querySelector(".b-rays"), w, h, sharp, (g) => {
        // three ray patterns of different widths (back to front, like the CSS layers)
        for (const [period, x0, x1, col] of [[83, 37, 41, `rgba(180,255,220,${0.10 * RB})`], [29, 11, 13, `rgba(110,235,175,${0.12 * RB})`], [7, 0, 1, `rgba(150,250,200,${0.10 * RB})`]]) {
          g.fillStyle = col;
          for (let x = 0; x < w; x += period) g.fillRect(x + x0, 0, x1 - x0, h);
        }
        fade(g, w / 2, cy - h * 0.04, w * 0.36, h * 0.66, [[0, 1], [0.45, 0.45], [0.78, 0]]);
      }),
    ]).then((ok) => {
      beam.classList.toggle("baked", ok.every(Boolean));
      setTimeout(() => old.forEach((u) => URL.revokeObjectURL(u)), 1000);
    });
  }

  let t = 0;
  window.addEventListener("resize", () => { clearTimeout(t); t = setTimeout(() => { size(); bake(); start(); }, 150); });
  document.addEventListener("visibilitychange", start);
  reduce.addEventListener?.("change", () => { size(); start(); });
  new MutationObserver(start).observe(document.body, { attributes: true, attributeFilter: ["class"] });
  new MutationObserver(bake).observe(document.body, { attributes: true, attributeFilter: ["class"] });
  size();
  bake();
  start();
})();
