// A fun trail behind the mouse on the signed-in pages (computers with a mouse only; phones and
// tablets don't get it). Cards are solid, so it only shows in the space around them. Decoration only,
// and off for people who ask for less motion.
//
// Two styles while Harish picks one:
//   ribbon: a glowing ribbon of light that swings after the mouse like silk, green at the head and
//           gold at the tail, thicker when you move fast. A click sends out a ring of light.
//   coins:  tiny gold coins and green sparkles spill from the mouse as it moves, spin, and drift
//           down. A click throws a handful of coins.
// Preview the other style with ?trail=coins in the address bar.
//
// Kept light: nothing runs while the mouse is still, only the area the trail covers is cleared and
// redrawn, and shapes are stamped from small pictures drawn once.
(() => {
  const reduce = window.matchMedia("(prefers-reduced-motion: reduce)");
  const fine = window.matchMedia("(hover: hover) and (pointer: fine)");
  if (!fine.matches) return;                 // touch screens: no trail
  const MODE = /[?&]trail=coins\b/.test(location.search) ? "coins" : "ribbon";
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
    const busy = MODE === "coins" ? coins(now, dt) : ribbon(now, dt);
    if (busy) raf = requestAnimationFrame(frame); else { last = 0; dirty = null; }
  }
  const kick = () => { if (!raf) raf = requestAnimationFrame(frame); };

  // ------------------------------------------------------------ ribbon
  const N = 34;                              // points along the ribbon
  const pts = Array.from({ length: N }, () => ({ x: 0, y: 0 }));
  let hx = 0, hy = 0, hvx = 0, hvy = 0, energy = 0, width = 0;
  const rings = [];
  const mix = (a, b, t) => a + (b - a) * t;
  // head mint -> RXT green -> gold tail
  function colour(t, a) {
    const c = t < 0.45 ? [mix(170, 31, t / 0.45), mix(255, 178, t / 0.45), mix(215, 115, t / 0.45)]
                       : [mix(31, 242, (t - 0.45) / 0.55), mix(178, 201, (t - 0.45) / 0.55), mix(115, 76, (t - 0.45) / 0.55)];
    return `rgba(${c[0] | 0},${c[1] | 0},${c[2] | 0},${a})`;
  }
  function ribbon(now, dt) {
    if (!has) return false;
    const moving = now - lastMove < 120;
    // the head chases the mouse on a spring, so it swings a little past it
    const k = 220, damp = 18;
    hvx += ((mx - hx) * k - hvx * damp) * dt; hvy += ((my - hy) * k - hvy * damp) * dt;
    hx += hvx * dt; hy += hvy * dt;
    pts[0].x = hx; pts[0].y = hy;
    // each point follows the one in front, like a rope
    const follow = 1 - Math.pow(0.0008, dt);
    for (let i = 1; i < N; i++) { pts[i].x += (pts[i - 1].x - pts[i].x) * follow; pts[i].y += (pts[i - 1].y - pts[i].y) * follow; }
    const target = moving ? Math.min(1, 0.6 + speed / 1.5) : 0;
    energy += (target - energy) * (1 - Math.pow(moving ? 0.002 : 0.06, dt));
    width = 6 + 12 * Math.min(1, speed / 2);
    let len = 0;
    for (let i = 1; i < N; i++) len += Math.hypot(pts[i].x - pts[i - 1].x, pts[i].y - pts[i - 1].y);
    const show = energy * Math.min(1, len / 40);
    let b = null;
    if (show > 0.01) {
      ctx.globalCompositeOperation = "lighter";
      ctx.lineCap = "round";
      // a wide soft glow, then the bright core, drawn as one smooth curve in pieces so it can taper
      for (const [wm, am] of [[3.6, 0.16], [2, 0.3], [1, 0.95]]) {
        for (let i = 0; i < N - 2; i++) {
          const t = i / (N - 2), p0 = pts[i], p1 = pts[i + 1], p2 = pts[i + 2];
          const ax = (p0.x + p1.x) / 2, ay = (p0.y + p1.y) / 2, bx = (p1.x + p2.x) / 2, by = (p1.y + p2.y) / 2;
          ctx.beginPath(); ctx.moveTo(ax, ay); ctx.quadraticCurveTo(p1.x, p1.y, bx, by);
          ctx.lineWidth = Math.max(0.5, width * wm * (1 - t) * (0.6 + 0.4 * Math.sin(t * Math.PI + now / 140) ** 2));
          ctx.strokeStyle = colour(t, am * show * (1 - t * 0.7));
          ctx.stroke();
        }
      }
      for (const p of pts) b = grow(b, p.x, p.y, width * 4.2 + 2);
      // a bright dot at the head
      const g = ctx.createRadialGradient(hx, hy, 0, hx, hy, width * 2.4);
      g.addColorStop(0, `rgba(235,255,245,${0.85 * show})`); g.addColorStop(1, "rgba(31,178,115,0)");
      ctx.fillStyle = g; ctx.beginPath(); ctx.arc(hx, hy, width * 2.4, 0, Math.PI * 2); ctx.fill();
      ctx.globalCompositeOperation = "source-over";
    }
    // click rings
    for (let i = rings.length - 1; i >= 0; i--) {
      const r = rings[i], age = (now - r.t) / 600;
      if (age >= 1) { rings.splice(i, 1); continue; }
      const e = 1 - Math.pow(1 - age, 3), rad = 6 + e * 120;
      ctx.globalCompositeOperation = "lighter";
      ctx.lineWidth = 2 + (1 - age) * 6;
      ctx.strokeStyle = colour(age * 0.9, 0.8 * (1 - age));
      ctx.beginPath(); ctx.arc(r.x, r.y, rad, 0, Math.PI * 2); ctx.stroke();
      ctx.globalCompositeOperation = "source-over";
      b = grow(b, r.x, r.y, rad + 8);
    }
    dirty = b;
    // keep going until the ribbon has settled and faded
    return show > 0.01 || rings.length > 0 || Math.hypot(mx - hx, my - hy) > 0.5 || len > 1;
  }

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
  let px = 0, py = 0, pvx = 0, pvy = 0;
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
      if (!has || MODE === "ribbon" && Math.hypot(x - hx, y - hy) > 300) { hx = x; hy = y; hvx = hvy = 0; for (const p of pts) { p.x = x; p.y = y; } }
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
    if (MODE === "coins") spill(e.clientX, e.clientY, 0, 0, 22, true);
    else { rings.push({ x: e.clientX, y: e.clientY, t: performance.now() }); if (rings.length > 4) rings.shift(); }
    kick();
  }, { passive: true });
  document.documentElement.addEventListener("pointerleave", () => { lastMove = 0; speed = 0; kick(); });

  let resizeTimer = 0;
  window.addEventListener("resize", () => { clearTimeout(resizeTimer); resizeTimer = setTimeout(() => { build(); kick(); }, 120); });
  reduce.addEventListener?.("change", kick);
  new MutationObserver(kick).observe(document.body, { attributes: true, attributeFilter: ["class"] });
  build();
})();
