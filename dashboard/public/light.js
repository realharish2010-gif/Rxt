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
    dpr = W > window.innerWidth ? 1 : Math.min(window.devicePixelRatio || 1, 2);   // phones: the canvas is wider than the screen, so keep it light
    canvas.width = Math.round(W * dpr); canvas.height = Math.round(H * dpr);
    srcY = window.innerWidth <= 900 ? 0.40 : 0.50;
    const n = window.innerWidth <= 900 ? 30 : 70;
    motes = Array.from({ length: n }, () => spawn({}, true));
  }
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
      const g = ctx.createRadialGradient(m.x, m.y, 0, m.x, m.y, m.r * 4);
      const c = m.hue ? "220,255,238" : "90,230,165";
      g.addColorStop(0, `rgba(${c},${a})`);
      g.addColorStop(0.35, `rgba(${c},${a * 0.45})`);
      g.addColorStop(1, `rgba(${c},0)`);
      ctx.fillStyle = g;
      ctx.beginPath(); ctx.arc(m.x, m.y, m.r * 4, 0, Math.PI * 2); ctx.fill();
    }
    raf = requestAnimationFrame(frame);
  }
  const start = () => { if (!W && document.body.classList.contains("app")) size(); if (!raf && live()) { last = 0; raf = requestAnimationFrame(frame); } };

  let t = 0;
  window.addEventListener("resize", () => { clearTimeout(t); t = setTimeout(() => { size(); start(); }, 150); });
  document.addEventListener("visibilitychange", start);
  reduce.addEventListener?.("change", () => { size(); start(); });
  new MutationObserver(start).observe(document.body, { attributes: true, attributeFilter: ["class"] });
  size();
  start();
})();
