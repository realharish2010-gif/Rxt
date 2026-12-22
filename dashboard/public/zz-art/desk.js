// The signed-in pages' look and feel. Decoration only: nothing here changes what a button, link or form does, and if
// this file fails the desk works the same without it. Everything it adds is hidden from screen readers.
//
// It is built to cost nothing at rest: no loops that run forever, no watchers over the page. app.js says when a page
// was drawn (rxt:page) or changed (rxt:route), the mouse is read once per frame, and every loop stops when things
// are still. People who ask for less motion get the still versions.
(function () {
  "use strict";
  const page = document.getElementById("page"), body = document.body, root = document.documentElement;
  const header = document.querySelector(".header"), nav = document.getElementById("site-nav");
  if (!page || !header || !nav) return;
  const less = window.matchMedia("(prefers-reduced-motion: reduce)");
  const mouse = window.matchMedia("(hover: hover) and (pointer: fine)");
  const wide = window.matchMedia("(min-width: 901px)");
  const inApp = () => body.classList.contains("app");
  const el = (tag, cls, html = "") => { const e = document.createElement(tag); e.className = cls; e.setAttribute("aria-hidden", "true"); e.innerHTML = html; return e; };
  const clean = (t) => (t || "").replace(/\s+/g, " ").trim();
  const esc = (t) => String(t).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));

  // ------------------------------------------------------------ header: clock, light and dark, the sliding stroke
  const clock = header.querySelector(".clock");
  const parts = new Intl.DateTimeFormat("en-GB", { timeZone: "Asia/Kolkata", hour: "2-digit", minute: "2-digit", weekday: "short", day: "numeric", month: "short", hour12: false });
  function tick() {
    const p = {};
    parts.formatToParts(new Date()).forEach((x) => { p[x.type] = x.value; });
    clock.innerHTML = `<b>${p.hour}:${p.minute}</b><span>IST, ${p.weekday} ${p.day} ${p.month}</span>`;
    setTimeout(tick, 60050 - (Date.now() % 60000));   // once a minute, on the minute
  }
  if (clock) tick();
  document.addEventListener("visibilitychange", () => { if (!document.hidden && clock) { const p = {}; parts.formatToParts(new Date()).forEach((x) => { p[x.type] = x.value; }); clock.firstChild.textContent = `${p.hour}:${p.minute}`; } });

  const mode = header.querySelector(".desk-mode"), tint = document.querySelector('meta[name="theme-color"]');
  const light = () => root.getAttribute("data-desk") === "light";
  function sayMode() {
    const t = light() ? "Switch to dark" : "Switch to light";
    mode.setAttribute("aria-label", t);
    mode.title = t;
    if (tint) tint.content = body.classList.contains("landing") ? "#d2d9cf" : light() ? "#eee9dd" : "#0b1310";
  }
  function flipMode() {
    const to = !light();
    root.classList.add("desk-switching");
    if (to) root.setAttribute("data-desk", "light"); else root.removeAttribute("data-desk");
    try { localStorage.setItem("rxt-desk-theme", to ? "light" : "dark"); } catch { /* private mode */ }
    sayMode();
    clearTimeout(flipMode.t);
    flipMode.t = setTimeout(() => root.classList.remove("desk-switching"), 450);
  }
  mode.addEventListener("click", flipMode);
  window.rxtFlipMode = flipMode;   // the search box offers it too
  sayMode();

  const ink = el("span", "nav-ink");
  nav.prepend(ink);
  function placeInk() {
    const a = nav.querySelector("a.active");
    if (!a || !a.offsetWidth || !inApp()) { ink.style.opacity = 0; return; }
    if (ink.style.opacity !== "1" || less.matches) { ink.style.transition = "none"; requestAnimationFrame(() => requestAnimationFrame(() => { ink.style.transition = ""; })); }
    ink.style.transform = `translateX(${a.offsetLeft + 12}px) scaleX(${(a.offsetWidth - 24) / 100})`;
    ink.style.opacity = 1;
    if (nav.scrollWidth > nav.clientWidth + 1) nav.scrollTo({ left: a.offsetLeft - (nav.clientWidth - a.offsetWidth) / 2, behavior: less.matches ? "auto" : "smooth" });
  }
  window.addEventListener("resize", () => { ink.style.opacity = 0; placeInk(); });
  document.fonts?.ready?.then(() => { ink.style.opacity = 0; placeInk(); });
  new ResizeObserver(placeInk).observe(nav.querySelector('[data-page="alerts"]'));   // the red count makes its tab wider
  document.querySelector(".tabbar")?.addEventListener("click", (e) => {
    const t = e.target.closest("a, button");
    if (!t) return;
    t.classList.remove("tap"); void t.offsetWidth; t.classList.add("tap");
  });

  // ------------------------------------------------------------ the page head: engraving and gold strip
  // Each page's rosette: two bands of phase-shifted waves around a circle, as engraved on banknotes. The page's name
  // sets the counts, so every page has its own and it never changes.
  const roses = {};
  function rose(name) {
    if (roses[name]) return roses[name];
    let h = 7;
    for (const c of name) h = (h * 31 + c.charCodeAt(0)) >>> 0;
    const pick = (a, b) => { h = (h * 1103515245 + 12345) >>> 0; return a + ((h >>> 8) % (b - a + 1)); };
    const ring = (n, m, mid, amp, count, turn) => Array.from({ length: count }, (_, k) => {
      const ph = (k / count) * Math.PI * 2, pts = [];
      for (let i = 0; i <= 300; i++) {
        const t = (i / 300) * Math.PI * 2, r = mid + amp * Math.sin(n * t + ph) * (0.72 + 0.28 * Math.cos(m * t));
        pts.push(`${(100 + r * Math.cos(t + turn)).toFixed(1)} ${(100 + r * Math.sin(t + turn)).toFixed(1)}`);
      }
      return `<path d="M${pts.join("L")}"/>`;
    }).join("");
    const a = pick(7, 13), b = pick(5, 9);
    return (roses[name] = `<svg class="ph-rose" viewBox="0 0 200 200">${ring(a, pick(3, 6), 76, pick(15, 21), 8, 0)}${ring(b, pick(2, 4), 40, pick(12, 17), 6, 0.3)}</svg>`);
  }

  const LINES = {
    new: ["Pick a slot", "Pick a format", "Claude makes it", "You give the final yes"],
    queue: ["Your own Reels", "Your own photos", "Your own carousels", "Posted on the day you pick"],
    slots: ["Morning", "Midday", "Evening", "At least 150 minutes apart"],
    genres: ["Every genre is a prompt", "A brand-new Reel every time", "Story, not look"],
    music: ["Your tracks", "Their strongest part", "Softly under the voice"],
    styles: ["Six looks", "One default", "Made from scratch every time"],
    posts: ["Every slide", "Every caption", "Every number"],
    runs: ["Content calendar", "Publish", "Weekly recap", "Health check"],
    alerts: ["Flagged by the bot", "Fixed by the team"],
    reports: ["The Monday recap", "What is working", "What to try next"],
    audit: ["Who did what", "And when", "Every action logged by name"],
  };
  function tapeItems(name) {
    const items = [...page.querySelectorAll(".tiles > .tile:not([hidden])")].slice(0, 7).map((t) => {
      const v = t.querySelector(".value"), l = clean(t.querySelector(".label")?.textContent), x = clean(v?.dataset.to || v?.textContent).replace(/(\d)of/, "$1 of");
      return l && x && x.length < 24 && !/^[–-]+$/.test(x) ? `${esc(l)} <b>${esc(x)}</b>` : "";
    }).filter(Boolean);
    return items.length > 1 ? items : (LINES[name] || ["Three posts a day", "Every post measured after 3 days"]).map((x) => esc(x));
  }

  let tape = null, tapeSeen = false, stirred = 0, tapeT = 0;
  const eye = new IntersectionObserver((l) => { l.forEach((e) => { if (e.target === tape) tapeSeen = e.isIntersecting; }); runTape(); });
  // the strip runs while you can see it and are around, then rests
  function runTape() {
    clearTimeout(tapeT);
    if (!tape) return;
    const on = tapeSeen && !document.hidden && performance.now() - stirred < 20000;
    tape.classList.toggle("on", on);
    if (on) tapeT = setTimeout(runTape, 5000);
  }
  function stir() { const was = performance.now() - stirred > 15000; stirred = performance.now(); if (was) runTape(); }
  ["pointermove", "pointerdown", "scroll", "keydown"].forEach((t) => window.addEventListener(t, stir, { passive: true }));
  document.addEventListener("visibilitychange", () => { if (!document.hidden) stir(); runTape(); });

  function dress(name) {
    const head = page.querySelector(":scope > .page-head");
    if (!head) return;
    if (!head.querySelector(".ph-art")) head.append(el("div", "ph-art", `${rose(name)}<div class="ph-hands"></div>`));
    const items = tapeItems(name), key = items.join("|");
    let t = head.querySelector(".ph-tape");
    if (!t || t.dataset.key !== key) {
      const at = t ? t.firstChild.getAnimations?.()[0]?.currentTime : (dress.at || 0);
      t?.remove();
      const line = items.map((x) => `<span>${x}</span><i></i>`).join(""), n = Math.max(1, Math.ceil(2600 / (key.length * 8 + items.length * 50)));
      t = el("div", "ph-tape", `<div>${line.repeat(n)}${line.repeat(n)}</div>`);
      t.dataset.key = key;
      head.append(t);
      const a = t.firstChild.getAnimations?.()[0];
      if (a && at) a.currentTime = at;   // a redraw carries on where the strip was
    }
    if (tape !== t) { if (tape) eye.unobserve(tape); tape = t; eye.observe(t); }
  }

  // ------------------------------------------------------------ numbers count up when a page opens
  function countUp(v) {
    const node = [...v.childNodes].find((n) => n.nodeType === 3 && n.textContent.trim()), was = node && node.textContent;
    const m = was && /^(\s*)([\d,]+)(\.\d+)?(\D*)$/.exec(was);
    const to = m && Number(m[2].replace(/,/g, "") + (m[3] || ""));
    if (!to || to < 3) return;
    v.dataset.to = clean(v.textContent);
    const d = m[3] ? m[3].length - 1 : 0, t0 = performance.now(), ms = 650;
    const step = (now) => {
      const t = Math.min(1, (now - t0) / ms);
      node.textContent = t === 1 ? was : m[1] + (to * (1 - (1 - t) ** 3)).toLocaleString("en-IN", { minimumFractionDigits: d, maximumFractionDigits: d }) + m[4];
      if (t < 1 && node.isConnected) requestAnimationFrame(step); else node.textContent = was;
    };
    requestAnimationFrame(step);
  }

  // ------------------------------------------------------------ magnetic letters in the page's name
  // Each letter sits on its own spring: near the mouse (or a finger on the title) it leans over, grows a little and
  // warms to gold, then settles with one soft overshoot. When a page opens the letters spring into place.
  const K = 230, C = 2 * 0.62 * Math.sqrt(K);
  let title = null, near = false, touch = 0, mx = -1e5, my = -1e5, running = false, last = 0;
  const smooth = (t) => (t <= 0 ? 0 : t >= 1 ? 1 : t * t * (3 - 2 * t));
  function split(h1) {
    const text = clean(h1.textContent), walker = document.createTreeWalker(h1, NodeFilter.SHOW_TEXT), nodes = [], chars = [];
    while (walker.nextNode()) nodes.push(walker.currentNode);
    nodes.forEach((node) => {
      const frag = document.createDocumentFragment();
      node.textContent.split(/(\s+)/).forEach((part) => {
        if (!part.trim()) { if (part) frag.append(" "); return; }
        const w = el("span", "mw");
        for (const ch of part) { const c = document.createElement("span"); c.className = "mc"; c.textContent = ch; w.append(c); chars.push({ el: c, x: 0, y: 0, vx: 0, vy: 0, s: 1, vs: 0, r: 0, vr: 0, m: 0, hold: 0, shown: "", warm: 0 }); }
        frag.append(w);
      });
      node.replaceWith(frag);
    });
    const plain = document.createElement("span");
    plain.className = "sr-only";
    plain.textContent = text;
    h1.append(plain);
    h1.classList.add("mag");
    return { h1, text, chars, size: 80 };
  }
  function measure() {
    if (!title) return;
    title.size = parseFloat(getComputedStyle(title.h1).fontSize) || 80;
    title.chars.forEach((c) => { c.w = c.el.offsetWidth; c.cx = c.el.offsetLeft + c.w / 2; c.cy = c.el.offsetTop + c.el.offsetHeight / 2; });
  }
  function adopt(opened) {
    const h1 = page.querySelector(":scope > .page-head h1");
    if (!h1 || less.matches || h1.classList.contains("mag")) return;
    const was = title;
    title = split(h1);
    if (was && was.text === title.text && was.chars.length === title.chars.length) title.chars.forEach((c, i) => { const p = was.chars[i]; ["x", "y", "vx", "vy", "s", "vs", "r", "vr", "m"].forEach((k) => { c[k] = p[k]; }); });
    else if (opened) {
      const z = parseFloat(getComputedStyle(h1).fontSize) || 80;
      title.chars.forEach((c, i) => { c.hold = i * 0.016; c.x = (Math.random() - 0.5) * z * 0.2; c.y = z * (0.26 + Math.random() * 0.16); c.r = (Math.random() - 0.5) * 16; c.s = 0.86; });
      paint();
    } else return;
    wake();
  }
  function step(dt) {
    const b = title.h1.getBoundingClientRect(), lx = mx - b.left, ly = my - b.top, z = title.size, reach = z * 1.9, max = z * 0.2;
    const live = (near || touch > 0) && b.bottom > 0;
    let moving = false;
    for (const c of title.chars) {
      if (c.hold > 0) { c.hold -= dt; moving = true; continue; }
      let tx = 0, ty = 0, ts = 1, tr = 0, f = 0;
      if (live) {
        const dx = lx - c.cx, dy = ly - c.cy;
        f = smooth(1 - Math.hypot(dx, dy) / reach);
        if (f > 0) {
          const side = c.w * 0.16;
          tx = Math.max(-side, Math.min(side, dx * 0.12 * f)); ty = Math.max(-max, Math.min(max, dy * 0.34 * f));
          ts = 1 + 0.05 * f; tr = Math.max(-1, Math.min(1, dx / reach)) * 7 * f;
        }
      }
      c.vx += (K * (tx - c.x) - C * c.vx) * dt; c.x += c.vx * dt;
      c.vy += (K * (ty - c.y) - C * c.vy) * dt; c.y += c.vy * dt;
      c.vs += (K * (ts - c.s) - C * c.vs) * dt; c.s += c.vs * dt;
      c.vr += (K * (tr - c.r) - C * c.vr) * dt; c.r += c.vr * dt;
      c.m += (f - c.m) * Math.min(1, dt * 14);
      if (Math.abs(c.x - tx) + Math.abs(c.y - ty) + (Math.abs(c.vx) + Math.abs(c.vy)) * 0.02 + Math.abs(c.s - ts) * z + Math.abs(c.r - tr) * 0.2 + Math.abs(c.m - f) * 4 > 0.05) moving = true;
      else { c.x = tx; c.y = ty; c.s = ts; c.r = tr; c.m = f; c.vx = c.vy = c.vs = c.vr = 0; }
    }
    return moving;
  }
  function paint() {
    for (const c of title.chars) {
      const rest = Math.abs(c.x) + Math.abs(c.y) < 0.08 && Math.abs(c.s - 1) < 0.0006 && Math.abs(c.r) < 0.02;
      const t = rest ? "" : `translate3d(${c.x.toFixed(2)}px,${c.y.toFixed(2)}px,0) rotate(${c.r.toFixed(2)}deg) scale(${c.s.toFixed(4)})`;
      if (t !== c.shown) { c.el.style.transform = t; c.shown = t; }
      const m = Math.round(c.m * 20) * 5;
      if (m !== c.warm) { c.warm = m; c.el.style.color = m ? `color-mix(in srgb, #f2c94c ${m}%, currentColor)` : ""; }
    }
  }
  function loop(now) {
    if (!title || !title.h1.isConnected) { running = false; return; }
    let left = Math.min(0.05, Math.max(0.001, (now - last) / 1000)), moving = false;
    last = now;
    if (touch > 0) touch -= left;
    while (left > 1e-6) { const h = Math.min(left, 1 / 240); if (step(h)) moving = true; left -= h; }
    paint();
    title.h1.classList.toggle("mag-live", moving);
    if (moving) requestAnimationFrame(loop); else running = false;
  }
  function wake() {
    if (running || !title || less.matches) return;
    running = true;
    measure();
    requestAnimationFrame((now) => { last = now; requestAnimationFrame(loop); });
  }
  page.addEventListener("pointerdown", (e) => { if (e.pointerType !== "mouse" && title && title.h1.contains(e.target)) { mx = e.clientX; my = e.clientY; touch = 0.6; wake(); } }, { passive: true });
  page.addEventListener("pointermove", (e) => { if (e.pointerType !== "mouse" && touch > 0) { mx = e.clientX; my = e.clientY; touch = 0.6; wake(); } }, { passive: true });

  // ------------------------------------------------------------ the mouse: ring, leaning buttons, tilting prints
  let ring = null, rx = 0, ry = 0, tx = 0, ty = 0, ringing = false, ev = null, lean = null, tilt = null;
  function chase() {
    rx += (tx - rx) * 0.28; ry += (ty - ry) * 0.28;
    ring.style.transform = `translate3d(${rx.toFixed(1)}px,${ry.toFixed(1)}px,0)`;
    if (Math.abs(tx - rx) + Math.abs(ty - ry) > 0.3) requestAnimationFrame(chase); else ringing = false;
  }
  function letGo() {
    if (lean) { lean.style.translate = ""; lean = null; }
    if (tilt) { tilt.style.removeProperty("--tx"); tilt.style.removeProperty("--ty"); tilt = null; }
  }
  function read() {
    const e = ev;
    ev = null;
    if (!inApp()) return;
    const t = e.target instanceof Element ? e.target : null, at = (s) => t && t.closest(s);
    mx = tx = e.clientX; my = ty = e.clientY;
    if (!ring) { ring = el("div", "ring", "<i></i>"); body.append(ring); }
    if (!ring.classList.contains("on")) { rx = tx; ry = ty; ring.classList.add("on"); }
    ring.classList.toggle("quiet", !!at("input:not([type=checkbox]):not([type=radio]), textarea, select, video, audio"));
    ring.classList.toggle("press", !!at("a, button, label, summary, [role=button]"));
    if (!ringing) { ringing = true; requestAnimationFrame(chase); }
    if (title && title.h1.isConnected) {
      const b = title.h1.getBoundingClientRect(), pad = title.size * 1.9, was = near;
      near = b.bottom > 0 && mx > b.left - pad && mx < b.right + pad && my > b.top - pad && my < b.bottom + pad && !at(".header");
      if (near || was) wake();
    }
    const b = at("#page .btn:not(:disabled)");
    if (b !== lean) { if (lean) lean.style.translate = ""; lean = b; }
    if (b) { const r = b.getBoundingClientRect(); b.style.translate = `${((mx - r.left - r.width / 2) * 0.12).toFixed(1)}px ${((my - r.top - r.height / 2) * 0.2).toFixed(1)}px`; }
    const p = at("#page .post-card .thumb");
    if (p !== tilt) { if (tilt) { tilt.style.removeProperty("--tx"); tilt.style.removeProperty("--ty"); } tilt = p; }
    if (p) { const r = p.getBoundingClientRect(); p.style.setProperty("--tx", `${(-((my - r.top) / r.height - 0.5) * 7).toFixed(2)}deg`); p.style.setProperty("--ty", `${(((mx - r.left) / r.width - 0.5) * 8).toFixed(2)}deg`); }
  }
  document.addEventListener("pointermove", (e) => {
    if (e.pointerType !== "mouse" || !mouse.matches || less.matches) return;
    if (!ev) requestAnimationFrame(read);
    ev = e;
  }, { passive: true });
  root.addEventListener("mouseleave", () => { letGo(); ring?.classList.remove("on"); if (near) { near = false; wake(); } });
  document.addEventListener("pointerdown", () => ring?.classList.add("down"), { passive: true });
  window.addEventListener("pointerup", () => ring?.classList.remove("down"), { passive: true });

  // ------------------------------------------------------------ coins, and the "rxt" surprise
  function coin(x, y, dx, dy, big, ms) {
    const c = el("span", `coin${big ? " big" : ""}`, "₹"), turn = Math.random() * 720 - 360;
    body.append(c);
    c.animate([
      { transform: `translate(${x}px,${y}px) scale(0.6)`, opacity: 1 },
      { transform: `translate(${x + dx * 0.55}px,${y + dy}px) rotate(${turn / 2}deg)`, opacity: 1, offset: 0.4 },
      { transform: `translate(${x + dx}px,${y + dy + 260}px) rotate(${turn}deg) scale(0.9)`, opacity: 0 },
    ], { duration: ms, easing: "cubic-bezier(0.3, 0.6, 0.5, 1)" }).onfinish = () => c.remove();
  }
  document.addEventListener("click", (e) => {
    if (!inApp() || less.matches || !(e.target instanceof Element)) return;
    const b = e.target.closest(".btn:not(.btn-ghost):not(.btn-danger):not(:disabled)");
    if (!b) return;
    const r = b.getBoundingClientRect(), x = e.clientX || r.left + r.width / 2, y = e.clientY || r.top + r.height / 2;
    for (let i = 0; i < 6; i++) coin(x, y, (Math.random() - 0.5) * 200, -50 - Math.random() * 110, false, 850 + Math.random() * 350);
  }, true);
  let typed = "";
  document.addEventListener("keydown", (e) => {
    if (!inApp() || less.matches || e.ctrlKey || e.metaKey || e.altKey || /^(INPUT|TEXTAREA|SELECT)$/.test(e.target.tagName || "")) return;
    typed = (typed + String(e.key).toLowerCase()).slice(-3);
    if (typed !== "rxt") return;
    typed = "";
    for (let i = 0; i < 34; i++) setTimeout(() => coin(Math.random() * innerWidth, -40, (Math.random() - 0.5) * 120, innerHeight * (0.55 + Math.random() * 0.4), true, 1700 + Math.random() * 1000), i * 45);
    const s = el("span", "stamp", "Rx");
    body.append(s);
    setTimeout(() => s.remove(), 2500);
  });

  // ------------------------------------------------------------ wiring
  document.addEventListener("rxt:route", () => { letGo(); near = false; placeInk(); sayMode(); });
  document.addEventListener("rxt:page", (e) => {
    const { name, opened } = e.detail;
    if (opened) stirred = performance.now();
    const go = () => { if (page.querySelector(":scope > .page-head")) dress(name); };
    go();
    adopt(opened);
    if (opened) setTimeout(() => {   // the page's numbers are in by now
      go();
      if (!less.matches) page.querySelectorAll(".tile .value").forEach(countUp);
    }, 0); else setTimeout(go, 0);
  });
  const foot = document.querySelector(".desk-foot");
  if (foot) new IntersectionObserver((l, io) => { if (l.some((x) => x.isIntersecting)) { foot.classList.add("seen"); io.disconnect(); } }, { threshold: 0.4 }).observe(foot);
  if (page.querySelector(".page-head")) { dress(document.body.dataset.route || "overview"); placeInk(); }
})();
