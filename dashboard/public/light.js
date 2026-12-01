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

  let drawnAt = 0;
  function frame(now) {
    raf = 0;
    if (!live()) { ctx.clearRect(0, 0, canvas.width, canvas.height); return; }
    // Everything in the light moves slowly (specks drift a few pixels a second, the fans sway over
    // 17-23 s), so it is all updated together 20 times a second instead of 60. The page then only
    // has to be put together again 20 times a second while you're not doing anything, which is a
    // third of the work for the graphics card, and nobody can see the difference.
    if (now - drawnAt < 48) { raf = requestAnimationFrame(frame); return; }
    drawnAt = now;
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
    ambient(now);
    raf = requestAnimationFrame(frame);
  }
  const start = () => { if (!W && document.body.classList.contains("app")) size(); if (!raf && live()) { last = 0; raf = requestAnimationFrame(frame); } };

  // ------------------------------------------------------------ the light's still layers, drawn once
  // The fans of light and the rays used CSS masks and blend modes, and the rays slid sideways all the
  // time. The browser had to repaint those big masked layers every frame, which made the whole page
  // lag on computers too. Now each layer is drawn once into a picture with its fade already applied,
  // and only moved (sway, pulse) as a whole, which the graphics card does for free.
  const beam = canvas.closest(".rxt-beam");
  // Each layer is drawn on its own canvas, placed inside the layer's element (no image encoding,
  // so it shows straight away).
  function offscreen(w, h, scale, draw) {
    const c = document.createElement("canvas");
    c.width = Math.max(1, Math.round(w * scale)); c.height = Math.max(1, Math.round(h * scale));
    const g = c.getContext("2d");
    if (!g) return null;
    g.scale(scale, scale);
    draw(g);
    return c;
  }
  function paintLayer(el, w, h, scale, draw) {
    if (!el) return false;
    const c = document.createElement("canvas");
    c.width = Math.max(1, Math.round(w * scale)); c.height = Math.max(1, Math.round(h * scale));
    const g = c.getContext("2d");
    if (!g) return false;
    g.scale(scale, scale);
    draw(g);
    c.className = "b-baked";
    el.querySelector(".b-baked")?.remove();
    el.appendChild(c);
    return true;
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
    // the two fans of light are drawn once each, then swayed together on one small canvas below
    const FS = 0.5;                                   // soft light: half resolution looks the same
    fanImgs = [offscreen(w, h, FS, (g) => fan(g, w, h, cy, -44, FAN1)), offscreen(w, h, FS, (g) => fan(g, w, h, cy, -36, FAN2))];
    if (!fans) { fans = document.createElement("canvas"); fans.className = "b-fans"; beam.querySelector(".b-rays")?.before(fans); }
    fans.width = Math.round(w * FS); fans.height = Math.round(h * FS);
    fansCtx = fans.getContext("2d"); fanCy = cy * FS;
    const ok = [
      !!(fanImgs[0] && fanImgs[1] && fansCtx),
      paintLayer(beam.querySelector(".b-rays"), w, h, sharp, (g) => {
        // three ray patterns of different widths (back to front, like the CSS layers)
        for (const [period, x0, x1, col] of [[83, 37, 41, `rgba(180,255,220,${0.10 * RB})`], [29, 11, 13, `rgba(110,235,175,${0.12 * RB})`], [7, 0, 1, `rgba(150,250,200,${0.10 * RB})`]]) {
          g.fillStyle = col;
          for (let x = 0; x < w; x += period) g.fillRect(x + x0, 0, x1 - x0, h);
        }
        fade(g, w / 2, cy - h * 0.04, w * 0.36, h * 0.66, [[0, 1], [0.45, 0.45], [0.78, 0]]);
      }),
    ];
    beam.classList.toggle("baked", ok.every(Boolean));
    drawFans(performance.now());
    ambient(performance.now());
  }

  // The fans sway slowly against each other (like the old CSS fan-sway animations, 17 s and 23 s,
  // there and back), drawn on one small canvas, and the light breathes, the core pulses, the horizon
  // flare and rays shimmer (the old CSS animations, same timings). All of it is moved from the
  // specks' 20-a-second loop above. Phones and less-motion: everything holds still.
  let fans = null, fansCtx = null, fanImgs = null, fanCy = 0;
  const swing = (t, dur) => { let p = (t / dur) % 2; if (p > 1) p = 2 - p; return 0.5 - 0.5 * Math.cos(Math.PI * p); };
  const still = () => reduce.matches || window.innerWidth <= 900;
  function drawFans(now) {
    if (!fansCtx || !fanImgs) return;
    const c = fansCtx, w = fans.width, h = fans.height, t = still() ? null : now / 1000;
    c.setTransform(1, 0, 0, 1, 0, 0);
    c.clearRect(0, 0, w, h);
    const a = t === null ? 0.5 : swing(t, 17), b = t === null ? 0.5 : swing(t, 23);
    const layers = [
      [1.7, (t === null ? 0 : -3 + 6 * a), 1],                       // fan 1: scaleX 1.7, rotate -3..3 deg
      [1.6, (t === null ? 0 : 3.5 - 7 * b), t === null ? 1 : 1.05 - 0.09 * b],   // fan 2: rotate 3.5..-3.5, scaleY 1.05..0.96
    ];
    layers.forEach(([sx, deg, sy], i) => {
      c.setTransform(1, 0, 0, 1, 0, 0);
      c.translate(w / 2, fanCy); c.scale(sx, 1); c.rotate(deg * Math.PI / 180); c.scale(1, sy); c.translate(-w / 2, -fanCy);
      c.drawImage(fanImgs[i], 0, 0, w, h);
    });
  }
  const wave = (t, dur) => 0.5 - 0.5 * Math.cos(2 * Math.PI * t / dur);       // 0 -> 1 -> 0 over dur
  const parts = beam ? { core: beam.querySelector(".b-core"), flare: beam.querySelector(".b-flare"), rays: beam.querySelector(".b-rays") } : {};
  function ambient(now) {
    if (!beam || !beam.classList.contains("baked")) return;
    if (still()) {
      if (beam.style.opacity) { beam.style.opacity = ""; for (const el of Object.values(parts)) if (el) { el.style.opacity = ""; el.style.transform = ""; } }
      return;
    }
    const t = now / 1000;
    drawFans(now);
    beam.style.opacity = (0.85 + 0.15 * wave(t, 9)).toFixed(3);
    const c = wave(t, 6), f = wave(t, 7);
    if (parts.core) { parts.core.style.opacity = (0.8 + 0.2 * c).toFixed(3); parts.core.style.transform = `scale(${(1 + 0.06 * c).toFixed(4)})`; }
    if (parts.flare) { parts.flare.style.opacity = (0.55 + 0.4 * f).toFixed(3); parts.flare.style.transform = `scaleX(${(0.92 + 0.12 * f).toFixed(4)})`; }
    if (parts.rays) parts.rays.style.opacity = (0.8 + 0.2 * swing(t, 7)).toFixed(3);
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
