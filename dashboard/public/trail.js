// A fun trail behind the mouse on the signed-in pages: tiny gold ₹ coins and green sparkles spill
// from the mouse as it moves (more when you move faster), flip as they fall and fade out. A click
// throws a handful of coins. Computers with a mouse only; phones and tablets don't get it. Cards are
// solid, so it only shows in the space around them. Decoration only, and off for people who ask for
// less motion.
//
// Kept light: nothing runs while the mouse is still, only the area the coins cover is cleared and
// redrawn, and coins and sparkles are stamped from small pictures drawn once.
(() => {
  const reduce = window.matchMedia("(prefers-reduced-motion: reduce)");
  const fine = window.matchMedia("(hover: hover) and (pointer: fine)");
  if (!fine.matches) return;                 // touch screens: no trail
  const canvas = document.createElement("canvas");
  canvas.className = "trail-bg";
  canvas.setAttribute("aria-hidden", "true");
  const anchor = document.querySelector(".money-bg");
  if (anchor) anchor.after(canvas); else document.body.prepend(canvas);
  const ctx = canvas.getContext("2d");
  if (!ctx) return;

  let W = 0, H = 0, dpr = 1;
  const on = () => document.body.classList.contains("app") && !reduce.matches;
  function build() {
    dpr = Math.min(window.devicePixelRatio || 1, 2);
    W = window.innerWidth; H = window.innerHeight;
    canvas.width = Math.round(W * dpr); canvas.height = Math.round(H * dpr);
    sprites();
    dirty = null;
  }

  // ------------------------------------------------------------ shared: mouse, dirty area, loop
  let mx = 0, my = 0, has = false, speed = 0, lastMove = 0, raf = 0, last = 0;
  let dirty = null;                          // area drawn last frame, in css px
  function clearDirty() {
    ctx.setTransform(1, 0, 0, 1, 0, 0);
    if (dirty) ctx.clearRect(Math.floor(dirty.x0 * dpr) - 2, Math.floor(dirty.y0 * dpr) - 2, Math.ceil((dirty.x1 - dirty.x0) * dpr) + 4, Math.ceil((dirty.y1 - dirty.y0) * dpr) + 4);
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  }
  const grow = (b, x, y, r) => { if (!b) return { x0: x - r, y0: y - r, x1: x + r, y1: y + r }; if (x - r < b.x0) b.x0 = x - r; if (y - r < b.y0) b.y0 = y - r; if (x + r > b.x1) b.x1 = x + r; if (y + r > b.y1) b.y1 = y + r; return b; };

  function frame(now) {
    raf = 0;
    clearDirty();
    if (!on()) { dirty = null; return; }
    const dt = Math.min(0.05, (now - (last || now)) / 1000); last = now;
    const busy = coins(now, dt);
    if (busy) raf = requestAnimationFrame(frame); else { last = 0; dirty = null; }
  }
  const kick = () => { if (!raf) raf = requestAnimationFrame(frame); };

  // ------------------------------------------------------------ coins
  const parts = [];                          // {x, y, vx, vy, life, max, kind, spin, ph, size}
  let coinSprite = null, sparkSprite = null, carry = 0;
  function sprites() {
    const R = 16;
    coinSprite = document.createElement("canvas");
    coinSprite.width = coinSprite.height = R * 2 * dpr;
    let c = coinSprite.getContext("2d"); c.scale(dpr, dpr);
    let g = c.createRadialGradient(R * 0.7, R * 0.6, 1, R, R, R);
    g.addColorStop(0, "#fff3c4"); g.addColorStop(0.45, "#f2c94c"); g.addColorStop(1, "#a87912");
    c.fillStyle = g; c.beginPath(); c.arc(R, R, R - 1, 0, Math.PI * 2); c.fill();
    c.strokeStyle = "rgba(255,240,190,0.9)"; c.lineWidth = 1.6; c.beginPath(); c.arc(R, R, R - 4.5, 0, Math.PI * 2); c.stroke();
    c.fillStyle = "rgba(140,96,10,0.85)"; c.font = `bold ${R}px Inter, system-ui, sans-serif`; c.textAlign = "center"; c.textBaseline = "middle"; c.fillText("₹", R, R + 1);
    sparkSprite = document.createElement("canvas");
    sparkSprite.width = sparkSprite.height = R * 2 * dpr;
    c = sparkSprite.getContext("2d"); c.scale(dpr, dpr);
    g = c.createRadialGradient(R, R, 0, R, R, R);
    g.addColorStop(0, "rgba(235,255,245,1)"); g.addColorStop(0.25, "rgba(110,235,175,0.8)"); g.addColorStop(1, "rgba(31,178,115,0)");
    c.fillStyle = g; c.fillRect(0, 0, R * 2, R * 2);
    c.fillStyle = "rgba(235,255,245,0.95)";                 // four-point twinkle
    c.beginPath(); c.moveTo(R, 1); c.quadraticCurveTo(R, R, R * 2 - 1, R); c.quadraticCurveTo(R, R, R, R * 2 - 1); c.quadraticCurveTo(R, R, 1, R); c.quadraticCurveTo(R, R, R, 1); c.fill();
  }
  const rnd = (a, b) => a + Math.random() * (b - a);
  function spill(x, y, vx, vy, n, burst) {
    for (let i = 0; i < n && parts.length < 180; i++) {
      const coin = burst ? Math.random() < 0.75 : Math.random() < 0.4;
      const a = burst ? rnd(0, Math.PI * 2) : rnd(-Math.PI, 0), sp = burst ? rnd(120, 340) : rnd(10, 60);
      parts.push({ x: x + rnd(-4, 4), y: y + rnd(-4, 4), vx: Math.cos(a) * sp - vx * 0.08, vy: Math.sin(a) * sp - (burst ? 120 : 0) - vy * 0.05,
        life: 0, max: rnd(0.9, 1.5) + (burst ? 0.3 : 0), kind: coin ? 0 : 1, spin: rnd(5, 11), ph: rnd(0, 6.3), size: coin ? rnd(8, 12) : rnd(7, 12) });
    }
  }
  let pvx = 0, pvy = 0;
  function coins(now, dt) {
    if (has && now - lastMove < 100) {
      carry += (25 + Math.min(1, speed / 1.5) * 95) * dt;          // more bits when you move faster
      const n = carry | 0; carry -= n;
      if (n) spill(mx, my, pvx, pvy, n, false);
    }
    let b = null;
    for (let i = parts.length - 1; i >= 0; i--) {
      const p = parts[i];
      p.life += dt;
      if (p.life >= p.max || p.y > H + 20) { parts.splice(i, 1); continue; }
      p.vy += 520 * dt; p.vx *= Math.pow(0.4, dt); p.vy *= Math.pow(0.7, dt);
      p.x += p.vx * dt; p.y += p.vy * dt;
      const t = p.life / p.max, a = t < 0.1 ? t / 0.1 : 1 - (t - 0.1) / 0.9;
      ctx.globalAlpha = Math.max(0, a);
      if (p.kind === 0) {
        const sx = Math.cos(p.ph + p.life * p.spin);         // coin flipping
        const w = p.size * 2 * Math.max(0.12, Math.abs(sx)), h = p.size * 2;
        ctx.drawImage(coinSprite, p.x - w / 2, p.y - h / 2, w, h);
      } else {
        const s = p.size * 2 * (0.7 + 0.3 * Math.sin(p.ph + p.life * 14));
        ctx.drawImage(sparkSprite, p.x - s / 2, p.y - s / 2, s, s);
      }
      b = grow(b, p.x, p.y, p.size + 3);
    }
    ctx.globalAlpha = 1;
    dirty = b;
    return parts.length > 0 || (has && now - lastMove < 100);
  }

  // ------------------------------------------------------------ input
  document.addEventListener("pointermove", (e) => {
    if (e.pointerType !== "mouse" || !fine.matches || !on()) return;
    const now = performance.now(), x = e.clientX, y = e.clientY;
    if (!has || now - lastMove > 400) {
      speed = 0;
    } else {
      const ms = Math.max(8, now - lastMove);
      pvx = (x - mx) / ms * 1000; pvy = (y - my) / ms * 1000;
      speed = speed * 0.7 + Math.hypot(x - mx, y - my) / ms * 0.3;
    }
    mx = x; my = y; has = true; lastMove = now;
    kick();
  }, { passive: true });
  document.addEventListener("pointerdown", (e) => {
    if (e.pointerType !== "mouse" || !on() || e.button !== 0) return;
    spill(e.clientX, e.clientY, 0, 0, 22, true);
    kick();
  }, { passive: true });
  document.documentElement.addEventListener("pointerleave", () => { lastMove = 0; speed = 0; kick(); });

  let resizeTimer = 0;
  window.addEventListener("resize", () => { clearTimeout(resizeTimer); resizeTimer = setTimeout(() => { build(); kick(); }, 120); });
  reduce.addEventListener?.("change", kick);
  new MutationObserver(kick).observe(document.body, { attributes: true, attributeFilter: ["class"] });
  build();
})();
