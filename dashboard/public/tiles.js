// Glowing 3D squares behind the signed-in pages.
// Small raised squares hide in the background and only show when lit. Computers: the squares near the mouse light up
// green and lift a little, then fade behind it like a trail. Phones: touching sends a ring of light out
// from your finger, and squares light up along your finger as you drag. Cards are solid, so the squares
// only show in the space around them. Decoration only, and off for people who ask for less motion.
(() => {
  const reduce = window.matchMedia("(prefers-reduced-motion: reduce)");
  const fine = window.matchMedia("(hover: hover) and (pointer: fine)");
  const canvas = document.createElement("canvas");
  canvas.className = "tiles-bg";
  canvas.setAttribute("aria-hidden", "true");
  const anchor = document.querySelector(".money-bg");
  if (anchor) anchor.after(canvas); else document.body.prepend(canvas);
  const ctx = canvas.getContext("2d");
  if (!ctx) return;

  let S = 12, G = 3, R = 2.5;               // square size, gap, corner radius (css px)
  let W = 0, H = 0, dpr = 1, cols = 0, rows = 0, ox = 0, oy = 0;
  let glow = new Float32Array(0);
  const on = () => document.body.classList.contains("app") && !reduce.matches;

  function rr(c, x, y, w, h, r) {
    c.beginPath();
    c.moveTo(x + r, y);
    c.arcTo(x + w, y, x + w, y + h, r);
    c.arcTo(x + w, y + h, x, y + h, r);
    c.arcTo(x, y + h, x, y, r);
    c.arcTo(x, y, x + w, y, r);
    c.closePath();
  }

  function build() {
    const small = window.innerWidth < 600;
    S = small ? 10 : 12; G = small ? 2.5 : 3; R = small ? 2 : 2.5;
    dpr = Math.min(window.devicePixelRatio || 1, small ? 1.5 : 2);   // phones: fewer pixels to redraw
    W = window.innerWidth; H = window.innerHeight;
    canvas.width = Math.round(W * dpr); canvas.height = Math.round(H * dpr);
    const step = S + G;
    cols = Math.ceil(W / step) + 1; rows = Math.ceil(H / step) + 1;
    ox = Math.round((W - (cols * step - G)) / 2); oy = Math.round((H - (rows * step - G)) / 2);
    glow = new Float32Array(cols * rows);
    makeSprite();
    draw();
  }

  // One lit square is drawn once into a small picture (the sprite), then stamped wherever a square is
  // lit, faded by how bright it is. Drawing glows and gradients for every square each frame was too
  // slow on phones.
  const PAD = 10;
  let sprite = null;
  function makeSprite() {
    const size = S + PAD * 2;
    sprite = document.createElement("canvas");
    sprite.width = Math.ceil(size * dpr); sprite.height = Math.ceil(size * dpr);
    const c = sprite.getContext("2d");
    c.scale(dpr, dpr);
    const x = PAD, y = PAD, lift = 1, fx = x - lift, fy = y - lift;
    // shadow under the lifted square
    rr(c, x + lift * 0.6, y + lift * 0.6, S, S, R);
    c.fillStyle = "rgba(0,0,0,0.55)"; c.fill();
    // the face, with a green glow around it
    c.save();
    c.shadowColor = "rgba(31,178,115,0.7)"; c.shadowBlur = 8;
    rr(c, fx, fy, S, S, R);
    const grad = c.createLinearGradient(fx, fy, fx + S, fy + S);
    grad.addColorStop(0, "rgba(70,225,155,0.42)");
    grad.addColorStop(1, "rgba(14,110,70,0.22)");
    c.fillStyle = grad; c.fill();
    c.restore();
    // bevels: bright top and left, dark bottom and right
    c.lineWidth = 0.8;
    c.beginPath(); c.moveTo(fx + 1, fy + S - R); c.lineTo(fx + 1, fy + R); c.arcTo(fx + 1, fy + 1, fx + R, fy + 1, R - 1); c.lineTo(fx + S - R, fy + 1);
    c.strokeStyle = "rgba(190,255,225,0.75)"; c.stroke();
    c.beginPath(); c.moveTo(fx + S - 1, fy + R); c.lineTo(fx + S - 1, fy + S - R); c.arcTo(fx + S - 1, fy + S - 1, fx + S - R, fy + S - 1, R - 1); c.lineTo(fx + R, fy + S - 1);
    c.strokeStyle = "rgba(4,40,26,0.9)"; c.stroke();
  }

  function cell(x, y, g) {
    const lift = g - 1;                       // the sprite is drawn fully lifted; dimmer squares sit lower
    ctx.globalAlpha = g;
    ctx.drawImage(sprite, x - PAD - lift, y - PAD - lift, S + PAD * 2, S + PAD * 2);
  }

  // Only the part of the screen that has lit squares (now or last frame) is cleared and redrawn.
  let shown = null;                                   // {i0, i1, j0, j1} drawn last frame
  function draw(box) {
    const step = S + G;
    ctx.setTransform(1, 0, 0, 1, 0, 0);
    if (box === undefined || !on()) { ctx.clearRect(0, 0, canvas.width, canvas.height); shown = null; if (!on()) return; }
    const area = box && shown ? { i0: Math.min(box.i0, shown.i0), i1: Math.max(box.i1, shown.i1), j0: Math.min(box.j0, shown.j0), j1: Math.max(box.j1, shown.j1) } : (box || shown);
    if (box !== undefined && area) {
      const x = (ox + area.i0 * step - PAD) * dpr, y = (oy + area.j0 * step - PAD) * dpr;
      const w = ((area.i1 - area.i0 + 1) * step + PAD * 2) * dpr, h = ((area.j1 - area.j0 + 1) * step + PAD * 2) * dpr;
      ctx.clearRect(Math.floor(x), Math.floor(y), Math.ceil(w) + 1, Math.ceil(h) + 1);
    }
    shown = box || null;
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    const b = box === undefined ? { i0: 0, i1: cols - 1, j0: 0, j1: rows - 1 } : box;
    if (b) for (let j = b.j0; j <= b.j1; j++) for (let i = b.i0; i <= b.i1; i++) {
      const g = glow[j * cols + i];
      if (g > 0.02) cell(ox + i * step, oy + j * step, Math.min(1, g));
    }
    ctx.globalAlpha = 1;
  }

  // ------------------------------------------------------------ what lights the squares
  let px = -1e4, py = -1e4, pr = 120, pointerAt = 0;  // mouse or finger
  const waves = [];                                    // rings from a tap: {x, y, t}
  const LIFE = 700;                                    // ms a ring lasts (it reaches about 350px)
  let raf = 0;

  function frame(now) {
    raf = 0;
    if (!on()) { draw(); return; }  // full clear
    const step = S + G, half = S / 2;
    let busy = false, i0 = cols, i1 = -1, j0 = rows, j1 = -1;
    const pointerLive = now - pointerAt < 1200;
    for (let k = waves.length - 1; k >= 0; k--) if (now - waves[k].t > LIFE) waves.splice(k, 1);
    for (let j = 0; j < rows; j++) for (let i = 0; i < cols; i++) {
      const n = j * cols + i;
      const cx = ox + i * step + half, cy = oy + j * step + half;
      let g = glow[n] * 0.88;                          // fade behind the pointer
      if (pointerLive) {
        const d = Math.hypot(cx - px, cy - py);
        if (d < pr) { const t = 1 - d / pr; g = Math.max(g, t * t * 1.3); }
      }
      for (const w of waves) {
        const age = now - w.t, r = age * 0.5, d = Math.abs(cx - w.x) + Math.abs(cy - w.y) > r + 30 ? 1e9 : Math.hypot(cx - w.x, cy - w.y);
        const ring = 1 - Math.abs(d - r) / 12;
        if (ring > 0) g = Math.max(g, ring * (1 - age / LIFE));
      }
      glow[n] = g < 0.01 ? 0 : g;
      if (glow[n]) {
        busy = true;
        if (i < i0) i0 = i; if (i > i1) i1 = i; if (j < j0) j0 = j; if (j > j1) j1 = j;
      }
    }
    draw(busy ? { i0, i1, j0, j1 } : null);
    if (busy || waves.length || pointerLive) raf = requestAnimationFrame(frame);
  }
  const kick = () => { if (!raf) raf = requestAnimationFrame(frame); };

  document.addEventListener("pointermove", (e) => {
    if (e.pointerType !== "mouse" || !fine.matches) return;
    px = e.clientX; py = e.clientY; pr = 52; pointerAt = performance.now();
    kick();
  }, { passive: true });
  document.documentElement.addEventListener("pointerleave", () => { px = py = -1e4; kick(); });

  // phones: a ring of light from each tap, and a trail while the finger moves
  document.addEventListener("touchstart", (e) => {
    const t = e.touches[0];
    if (!t || !on()) return;
    waves.push({ x: t.clientX, y: t.clientY, t: performance.now() });
    if (waves.length > 2) waves.shift();
    px = t.clientX; py = t.clientY; pr = 40; pointerAt = performance.now();
    kick();
  }, { passive: true });
  document.addEventListener("touchmove", (e) => {
    const t = e.touches[0];
    if (!t || !on()) return;
    px = t.clientX; py = t.clientY; pr = 40; pointerAt = performance.now();
    kick();
  }, { passive: true });
  document.addEventListener("touchend", () => { pointerAt = 0; kick(); }, { passive: true });

  let resizeTimer = 0;
  window.addEventListener("resize", () => { clearTimeout(resizeTimer); resizeTimer = setTimeout(build, 120); });
  reduce.addEventListener?.("change", () => { glow.fill(0); draw(); });
  // the page switches between the landing page and the app by a class on <body>
  new MutationObserver(() => draw()).observe(document.body, { attributes: true, attributeFilter: ["class"] });
  build();
})();
