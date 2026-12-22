// The landing page's scroll story (signed out only; boot.js fetches this when that page is shown). Decoration only:
// without it, or for people who ask for less motion, everything simply shows. One scroll reader feeds all of it, and
// every loop stops when nothing is moving.
//  - reveals each [data-reveal] block, wipes solid bars off the headings, lights the formula word by word
//  - switches between paper and ink to match the chapter you are reading
//  - shares how far you are (window.__rxtStory) so the 3D capsule in hero3d.js can follow
//  - slides the row of looks and the two giant bands, brings the engraved hands together, moves the lens and the glow
(function () {
  "use strict";
  const body = document.body, root = document.documentElement;
  const $$ = (s, el = document) => [...el.querySelectorAll(s)];
  const less = window.matchMedia("(prefers-reduced-motion: reduce)"), mouse = window.matchMedia("(hover: hover) and (pointer: fine)"), small = window.matchMedia("(max-width: 900px)");
  const here = () => body.classList.contains("landing");
  const clamp = (v, a, b) => Math.min(b, Math.max(a, v)), ease = (t) => 1 - (1 - t) ** 3;
  // a loop that calls fn every frame until it says it is still
  const loop = (fn) => { let on = false, last = 0; const go = (now) => { const dt = Math.min(0.05, (now - last) / 1000 || 0.016); last = now; if (here() && fn(dt, now)) requestAnimationFrame(go); else on = false; }; return () => { if (!on) { on = true; last = performance.now(); requestAnimationFrame(go); } }; };
  const seen = (els, fn, opts) => { const io = new IntersectionObserver((l) => l.forEach((e) => { if (e.isIntersecting) { fn(e.target); io.unobserve(e.target); } }), opts); els.forEach((e) => e && io.observe(e)); };

  // ---- the loader leaves once it has played (CSS alone lifts it, so it can never block the page)
  const loader = document.querySelector(".loader");
  if (loader) {
    const drop = () => { loader.remove(); root.classList.remove("loader-on"); };
    if (!root.classList.contains("loader-on")) drop(); else { loader.addEventListener("animationend", (e) => { if (e.target === loader) drop(); }); setTimeout(drop, 4200); }
  }
  // entrances settle into their final state; where animations don't run at all, everything shows
  $$(".appear").forEach((el) => el.addEventListener("animationend", (e) => { if (e.target === el) el.classList.add("is-in"); }, { once: true }));
  setTimeout(() => $$(".appear").forEach((el) => el.classList.add("is-in")), 5200);

  // ---- reveals and headings
  if (!less.matches) {
    body.classList.add("story-on");
    seen($$("[data-reveal]"), (el) => el.classList.add("in"), { rootMargin: "0px 0px -12% 0px", threshold: 0.08 });
    const heads = $$("main.hero h2:not([data-words])");
    heads.forEach((h) => {
      let n = 0;
      const walk = document.createTreeWalker(h, NodeFilter.SHOW_TEXT), nodes = [];
      while (walk.nextNode()) nodes.push(walk.currentNode);
      nodes.forEach((node) => {
        if (!node.textContent.trim()) return;
        const frag = document.createDocumentFragment();
        node.textContent.split(/(\s+)/).forEach((part) => {
          if (!part.trim()) { frag.append(part); return; }
          const s = document.createElement("span");
          s.className = "bw"; s.style.setProperty("--i", n++); s.textContent = part;
          frag.append(s);
        });
        node.replaceWith(frag);
      });
      h.classList.add("wbars");
    });
    seen(heads, (h) => h.classList.add("wbars-in"), { rootMargin: "0px 0px -14% 0px", threshold: 0.2 });
  }
  const line = document.querySelector("[data-words]"), words = [];
  if (line) {
    const text = line.textContent.replace(/\s+/g, " ").trim();
    line.setAttribute("aria-label", text);
    line.textContent = "";
    text.split(" ").forEach((w) => {
      const s = document.createElement("span");
      s.className = "w" + (/\.$/.test(w) ? " hl" : ""); s.setAttribute("aria-hidden", "true"); s.textContent = w;
      line.append(s, " ");
      words.push(s);
    });
  }

  // ---- where everything sits, read once and again when the window changes size
  const chapters = $$(".chapter[data-chapter]"), story = window.__rxtStory = { pos: 0, chapter: 0, ready: false };
  const looks = document.querySelector(".looks-row"), hands = document.querySelector(".chapter--handover");
  let tops = [], vh = 0, maxY = 1, slide = 0;
  function measure() {
    vh = window.innerHeight;
    const y = window.scrollY, box = (el) => { const r = el.getBoundingClientRect(); return { top: r.top + y, h: Math.max(1, r.height) }; };
    tops = chapters.map(box);
    if (line) line.at = box(line);
    if (looks) { looks.at = box(looks.parentElement); slide = small.matches || less.matches ? 0 : Math.max(0, looks.scrollWidth - window.innerWidth); looks.style.transform = ""; }
    maxY = Math.max(1, root.scrollHeight - vh);
    read();
  }

  // ---- one reading per frame while you scroll
  let queued = false, met = false, lit = "";
  function read() {
    queued = false;
    if (!here() || !tops.length) return;
    const y = window.scrollY, mid = y + vh / 2;
    let pos = 0, now = 0;
    tops.forEach((t, i) => { if (t.top <= mid) { now = i; pos = i + clamp((mid - t.top) / t.h, 0, 1); } });
    story.pos = pos; story.chapter = now; story.ready = true;
    body.classList.toggle("scrolled", y > 8);
    body.classList.toggle("tone-ink", chapters[now].dataset.tone === "ink");
    if (body.dataset.chapter !== String(now)) body.dataset.chapter = now;
    if (less.matches) return;
    if (line) {
      const p = clamp((vh * 0.85 - (line.at.top - y)) / (vh * 0.45 + line.at.h * 0.5), 0, 1), on = words.map((_, i) => (0.16 + 0.84 * clamp(p * (words.length + 2) - i, 0, 1)).toFixed(2));
      if (on.join() !== lit) { lit = on.join(); words.forEach((w, i) => w.style.setProperty("--wo", on[i])); }
    }
    if (looks && slide) {
      const p = clamp((y + vh - looks.at.top) / (looks.at.h + vh * 0.55), 0, 1);
      looks.style.transform = `translate3d(${(-slide * clamp((p - 0.22) / 0.7, 0, 1)).toFixed(1)}px,0,0)`;
    }
    if (hands) {
      const t = tops[chapters.indexOf(hands)], p = clamp((y - t.top) / Math.max(1, t.h - vh), 0, 1), k = ease(clamp(p / 0.72, 0, 1)), s = clamp((p - 0.66) / 0.12, 0, 1);
      if (y + vh * 1.2 > t.top && y < t.top + t.h) { hands.style.setProperty("--t", k.toFixed(4)); hands.style.setProperty("--s", s.toFixed(3)); hands.style.setProperty("--p", p.toFixed(4)); }
      if ((s >= 0.999) !== met) { met = s >= 0.999; hands.classList.toggle("is-met", met); }
    }
    bandGo();
  }
  const ask = () => { if (!queued) { queued = true; requestAnimationFrame(read); } };
  window.addEventListener("scroll", ask, { passive: true });
  let rt = 0;
  window.addEventListener("resize", () => { clearTimeout(rt); rt = setTimeout(measure, 120); });
  window.addEventListener("load", measure);
  document.fonts?.ready?.then(measure);
  if (window.ResizeObserver) new ResizeObserver(() => { clearTimeout(rt); rt = setTimeout(measure, 120); }).observe(document.querySelector("main.hero"));

  // ---- the hands' pictures load when their chapter is near
  if (hands) {
    seen([hands], () => hands.classList.add("is-near"), { rootMargin: "130% 0px" });
    let hx = 0, hy = 0, htx = 0, hty = 0;
    const lean = loop(() => {
      hx += (htx - hx) * 0.08; hy += (hty - hy) * 0.08;
      hands.style.setProperty("--mx", hx.toFixed(3)); hands.style.setProperty("--my", hy.toFixed(3));
      return Math.abs(htx - hx) + Math.abs(hty - hy) > 0.004;
    });
    if (!less.matches) hands.addEventListener("pointermove", (e) => { if (e.pointerType === "mouse") { htx = (e.clientX / window.innerWidth) * 2 - 1; hty = (e.clientY / vh) * 2 - 1; lean(); } }, { passive: true });
  }

  // ---- the two giant bands: they drift while in view and run with your scroll
  const band = document.querySelector(".band"), rows = band ? $$(".band-track", band) : [];
  let bandOn = false, off = 0, lastY = window.scrollY, half = [];
  const bandGo = loop((dt) => {
    if (!bandOn || less.matches) { lastY = window.scrollY; return false; }
    const y = window.scrollY, dy = Math.abs(y - lastY);
    lastY = y;
    off += dt * 34 + Math.min(40, dy) * 0.6;
    rows.forEach((t, i) => { const w = half[i] || (half[i] = t.scrollWidth / 2 || 1), x = off % w; t.style.transform = `translate3d(${(i % 2 ? x - w : -x).toFixed(1)}px,0,0)`; });
    return true;
  });
  if (band) new IntersectionObserver((l) => l.forEach((e) => { bandOn = e.isIntersecting; if (bandOn) { band.classList.add("in"); half = []; bandGo(); } }), { threshold: 0.1 }).observe(band);

  // ---- the mouse: the glow leans toward it, and the lens uncovers the engraving under the paper
  const aura = document.querySelector(".aura"), hero = document.querySelector(".chapter--hero"), lens = document.querySelector(".hero-lens");
  let ax = 0, ay = 0, atx = 0, aty = 0, lx = 0, ly = 0, tx = 0, ty = 0, lr = 0, tr = 0, inside = false, down = false;
  const auraGo = loop(() => {
    ax += (atx - ax) * 0.06; ay += (aty - ay) * 0.06;
    aura.style.transform = `translate3d(${ax.toFixed(1)}px,${ay.toFixed(1)}px,0)`;
    return Math.abs(ax - atx) + Math.abs(ay - aty) > 0.4;
  });
  const lensGo = loop(() => {
    lx += (tx - lx) * 0.18; ly += (ty - ly) * 0.18; lr += (tr - lr) * 0.14;
    lens.style.setProperty("--lx", `${lx.toFixed(1)}px`); lens.style.setProperty("--ly", `${ly.toFixed(1)}px`); lens.style.setProperty("--lr", `${lr.toFixed(1)}px`);
    if (Math.abs(lx - tx) + Math.abs(ly - ty) + Math.abs(lr - tr) > 0.6) return true;
    if (!tr) lens.classList.remove("on");
    return false;
  });
  if (!less.matches && mouse.matches) {
    if (aura) document.addEventListener("pointermove", (e) => { if (e.pointerType !== "mouse" || !here()) return; atx = (e.clientX / window.innerWidth - 0.5) * 80; aty = (e.clientY / window.innerHeight - 0.5) * 60; auraGo(); }, { passive: true });
    if (hero && lens) {
      hero.addEventListener("pointermove", (e) => {
        if (e.pointerType !== "mouse" || !here()) return;
        const b = lens.getBoundingClientRect();
        tx = e.clientX - b.left; ty = e.clientY - b.top;
        if (!inside) { inside = true; if (lr < 2) { lx = tx; ly = ty; } }
        tr = down ? 260 : 170;
        lens.classList.add("on");
        lensGo();
      }, { passive: true });
      hero.addEventListener("pointerleave", () => { inside = false; tr = 0; lensGo(); });
      hero.addEventListener("pointerdown", (e) => { if (e.pointerType === "mouse" && inside) { down = true; tr = 260; lensGo(); } });
      window.addEventListener("pointerup", () => { if (down) { down = false; if (inside) { tr = 170; lensGo(); } } });
    }
  }

  // signing out brings this page back
  new MutationObserver(() => { if (here()) requestAnimationFrame(measure); }).observe(body, { attributes: true, attributeFilter: ["class"] });
  measure();
})();
