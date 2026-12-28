/* reels.js: "Fresh from the feed", the Featured Reels slider on the landing page. Style: reels.css. Reels: reels/reels.json.

   A shelf of Reels that parts for the one in the middle: its neighbours make room, the character steps out of the
   frame, the room takes the Reel's own light, and after a moment the picture starts to move (silently). Watch plays
   the whole Reel, with sound, in the same frame.

   How it moves: one number, `x`, says where the shelf is (2 = the third Reel is in the middle, 2.5 = halfway to the
   fourth). Fingers, mouse, trackpad, arrows, dots and keys all only move x; draw() places everything from it, with
   transforms and opacity alone. Let go, and a spring carries x to the nearest Reel at the speed it already had.

   Only the middle Reel is ever loaded as video. Nothing here runs while the shelf is still, off the screen, or for
   people who are signed in. For people who ask for less motion it changes without gliding and nothing plays by itself. */
(function () {
  "use strict";
  const root = document.getElementById("reels");
  if (!root || !window.PointerEvent) { if (root) root.hidden = true; return; }

  const $ = (s, el) => (el || root).querySelector(s);
  const calm = window.matchMedia("(prefers-reduced-motion: reduce)");
  const mouse = window.matchMedia("(hover: hover) and (pointer: fine)");
  const thrifty = () => !!(navigator.connection && (navigator.connection.saveData || /2g/.test(navigator.connection.effectiveType || "")));
  const clamp = (v, a, b) => Math.min(b, Math.max(a, v));
  const smooth = (t) => t * t * (3 - 2 * t);
  const mod = (i, n) => ((i % n) + n) % n;
  const clock = (s) => Math.floor(s / 60) + ":" + String(Math.floor(s % 60)).padStart(2, "0");
  function make(tag, cls, html) { const e = document.createElement(tag); if (cls) e.className = cls; if (html) e.innerHTML = html; return e; }
  function write(el, text) { if (el.textContent !== text) el.textContent = text; }
  const later = (ms) => new Promise((r) => setTimeout(r, ms));
  function put(r, what, prop, value) {                                   // sets a style only when it changed
    const was = r.was, key = what + prop;
    if (was[key] !== value) r[what].style[prop] = was[key] = value;
  }

  const ICON = {
    play: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M8.2 5.3c0-.9 1-1.5 1.8-1l10 6.3c.8.5.8 1.6 0 2.1l-10 6.4c-.8.5-1.8 0-1.8-1z" fill="currentColor"/></svg>',
    pause: '<svg viewBox="0 0 24 24" aria-hidden="true"><rect x="6.4" y="5" width="4" height="14" rx="1.5" fill="currentColor"/><rect x="13.6" y="5" width="4" height="14" rx="1.5" fill="currentColor"/></svg>',
    stop: '<svg viewBox="0 0 24 24" aria-hidden="true"><rect x="6.2" y="6.2" width="11.6" height="11.6" rx="2.6" fill="currentColor"/></svg>',
    prev: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="m14.5 5.5-6.5 6.5 6.5 6.5"/></svg>',
    next: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="m9.5 5.5 6.5 6.5-6.5 6.5"/></svg>',
    again: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M5.6 12a6.6 6.6 0 1 0 2.2-4.9" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round"/><path d="M8.7 3.4v4.2H4.5" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/></svg>',
    loud: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 9.6v4.8c0 .5.4.9.9.9h2.7l4 3.3c.6.5 1.4.1 1.4-.7V6.1c0-.8-.8-1.2-1.4-.7l-4 3.3H4.9c-.5 0-.9.4-.9.9z" fill="currentColor"/><path d="M16.3 9.2a4 4 0 0 1 0 5.6M18.9 6.8a7.4 7.4 0 0 1 0 10.4" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round"/></svg>',
    hush: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 9.6v4.8c0 .5.4.9.9.9h2.7l4 3.3c.6.5 1.4.1 1.4-.7V6.1c0-.8-.8-1.2-1.4-.7l-4 3.3H4.9c-.5 0-.9.4-.9.9z" fill="currentColor"/><path d="m16.4 9.6 4.8 4.8m0-4.8-4.8 4.8" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round"/></svg>',
  };

  const rail = $(".reels-rail"), lights = $(".reels-light"), dotBox = $(".reels-dots"), said = $(".reels-said");
  let reels = [], N = 0;

  fetch("/reels/reels.json").then((r) => (r.ok ? r.json() : Promise.reject(new Error(r.status))))
    .then((d) => { reels = d.reels || []; N = reels.length; if (N < 3) throw new Error("needs three Reels or more"); build(); })
    .catch((e) => { root.hidden = true; console.warn("Featured Reels off:", e); });

  // ---------------------------------------------------------------- the shelf, built from reels.json
  function build() {
    reels.forEach((r, i) => {
      const at = "/reels/" + r.id, video = "/reels/video/" + r.id;
      const li = make("li", "reel");
      li.setAttribute("role", "group"); li.setAttribute("aria-roledescription", "slide");
      li.setAttribute("aria-label", `${i + 1} of ${N}: ${r.title}`);
      li.style.setProperty("--tint", r.tint || "#cfd8cc");

      const card = make("div", "reel-card"), frame = make("div", "reel-frame"), glare = make("i", "reel-glare"), shade = make("i", "reel-shade");
      const pic = make("picture", "reel-poster");
      pic.innerHTML = `<source type="image/avif"><img width="1080" height="1920" alt="" draggable="false" decoding="async">`;
      frame.append(pic, glare, shade);
      frame.style.backgroundImage = `url("${r.light}")`;                 // its own colours until the cover is in
      card.append(frame);
      let pop = null;
      if (r.pop) {
        pop = make("img", "reel-pop"); pop.alt = ""; pop.draggable = false; pop.decoding = "async";
        const p = r.pop;
        Object.assign(pop.style, { left: p.x + "%", top: p.y + "%", width: p.w + "%", height: p.h + "%", transformOrigin: `${p.ox}% ${p.oy}%` });
        if (p.inside) { frame.insertBefore(pop, glare); } else card.append(pop);
      }
      const watch = make("button", "reel-watch btn", `<span class="reel-watch-ic">${ICON.play}</span><span class="reel-watch-tx">Watch</span><span class="reel-watch-t">${clock(r.seconds)}</span>`);
      watch.type = "button";

      const info = make("div", "reel-info"), n = r.numbers || {}, num = (v) => Number(v).toLocaleString("en-IN");
      const kind = make("p", "reel-kind"), title = make("h3", "reel-title"), line = make("p", "reel-line"), does = make("div", "reel-does");
      kind.textContent = r.kind; title.textContent = r.title; if (window.RXTKit && RXTKit.cw) RXTKit.cw(title); line.textContent = r.line;
      does.append(watch);
      if (/^https:\/\/www\.instagram\.com\//.test(r.link || "")) {
        const go = make("a", "reel-link", "<span>Instagram</span>"); go.href = r.link; go.target = "_blank"; go.rel = "noopener noreferrer";
        go.setAttribute("aria-label", `Open "${r.title}" on Instagram`); does.append(go);
      }
      info.append(kind, title, line, does);
      const facts = [n.views && `<b>${num(n.views)}</b> views`, n.likes && `<b>${num(n.likes)}</b> likes`].filter(Boolean);
      if (facts.length) { const f = make("p", "reel-facts", facts.join(" and ") + " "); f.append(n.when || ""); info.append(f); }
      li.append(card, info);
      rail.append(li);

      const glow = make("i"); glow.style.backgroundImage = `url("${r.light}")`; lights.append(glow);
      const dot = make("button", "reels-dot", "<i><b></b></i>"); dot.type = "button"; dot.setAttribute("aria-label", `Reel ${i + 1}: ${r.title}`); dotBox.append(dot);
      Object.assign(r, { at, video, li, card, glare, shade, was: {}, frame, pic, pop, watch, info, glow, dot, bar: dot.querySelector("i"), fill: dot.querySelector("b"), a: -1, ready: false });
      card.addEventListener("dragstart", (e) => e.preventDefault());
    });
    lens.el = make("li", "reels-lens"); lens.el.setAttribute("role", "presentation"); lens.el.setAttribute("aria-hidden", "true"); rail.append(lens.el);
    root.classList.add("is-built");
    wire();
    size();
  }

  // Pictures come in only as the shelf gets near: first the one in the middle, then the covers beside it, and once the
  // shelf is still, what the next swipe needs.
  let near = 0;                                                          // 1: a screen away · 2: about to be seen
  function stock(still) {
    if (near) dress(now, true);
    if (near > 1) (still && !thrifty() ? [1, -1, 2, -2] : [1, -1]).forEach((d) => dress(now + d, still && d * d === 1));
  }
  function dress(i, character) {
    const r = reels[mod(i, N)];
    if (!r.ready) {
      r.ready = true;
      const im = r.pic.querySelector("img");
      im.addEventListener("load", () => r.card.classList.add("has-pic"), { once: true });
      r.pic.querySelector("source").srcset = r.at + ".avif"; im.src = r.at + ".webp";
    }
    if (character && r.pop && !r.pop.src) {
      r.pop.addEventListener("load", () => { if (r === reels[now] && step > 0) { step = stepV = 0; kick(); } }, { once: true });   // came in late: it still steps out
      r.pop.src = r.at + "-pop.webp";
    }
  }

  // ---------------------------------------------------------------- sizes
  let W = 0, w = 0, gap = 0, room = 0, side = false, aside = 0;
  function size() {
    const css = getComputedStyle(root), gaps = getComputedStyle(rail);
    side = css.getPropertyValue("--side").trim() === "1";
    W = reels[0].card.offsetWidth;
    w = W * (parseFloat(css.getPropertyValue("--small")) || 0.84);
    reels.forEach((r) => { r.sink = ((r.drop || 0) / 100) * r.card.offsetHeight; });   // how far down the character comes, once out
    gap = parseFloat(gaps.columnGap) || 0; aside = parseFloat(gaps.rowGap) || 0;
    room = side ? aside + reels[0].info.offsetWidth : 0;                  // what the shelf opens for the words
    rail.style.marginBottom = side ? "" : reels[0].info.offsetTop - reels[0].card.offsetHeight + Math.max(...reels.map((r) => r.info.offsetHeight)) + "px";
    draw();
  }

  // ---------------------------------------------------------------- state
  let x = 0, v = 0, goal = 0;                                            // where the shelf is, its speed (Reels a second), where it is going
  let hand = null, running = false, last = 0, inView = false, now = 0;
  const lean = { rx: 0, ry: 0, vx: 0, vy: 0, tx: 0, ty: 0 };             // how the middle card tips towards the mouse
  let step = 0, stepV = 0, stepTo = 0;                                   // how far its character stands out of the frame, 0 to 1
  let press = 0, pressV = 0, pressTo = 0;                                // how far a finger pushes it in

  // the glass disc that follows the mouse over the shelf and says what a click does
  const lens = { el: null, x: 0, y: 0, vx: 0, vy: 0, tx: 0, ty: 0, on: false, says: "" };
  function point(says) {
    if (says && says !== lens.says) lens.el.innerHTML = ICON[lens.says = says];
    if (!!says === lens.on) return;
    lens.on = !!says;
    if (says) { lens.x = lens.tx; lens.y = lens.ty; lens.vx = lens.vy = 0; }
    root.classList.toggle("has-lens", lens.on);
  }

  function spring(p, s, to, dt, freq, damp) {                            // one step of a damped spring
    const k = freq * freq, c = 2 * damp * freq;
    for (let n = Math.max(1, Math.ceil(dt / 0.004)), h = dt / n; n--;) { s += (-k * (p - to) - c * s) * h; p += s * h; }
    return [p, s];
  }

  function kick() { if (!running) { running = true; last = 0; requestAnimationFrame(tick); } }
  function tick(t) {
    const dt = last ? Math.min(0.05, (t - last) / 1000) : 1 / 60;
    last = t;
    let busy = false;
    if (!hand || !hand.live) {
      if (wheelOn) busy = true;
      else if (x !== goal || v) {
        if (calm.matches) { x = goal; v = 0; }
        else [x, v] = spring(x, v, goal, dt, 11.5, 0.9);
        if (Math.abs(x - goal) < 0.0006 && Math.abs(v) < 0.004) { x = goal; v = 0; arrive(); } else busy = true;
      }
    } else busy = true;
    if (mouse.matches && !calm.matches) {
      [lean.rx, lean.vx] = spring(lean.rx, lean.vx, lean.tx, dt, 13, 0.85);
      [lean.ry, lean.vy] = spring(lean.ry, lean.vy, lean.ty, dt, 13, 0.85);
      if (Math.abs(lean.rx - lean.tx) + Math.abs(lean.ry - lean.ty) + Math.abs(lean.vx) + Math.abs(lean.vy) > 0.02) busy = true;
      [lens.x, lens.vx] = spring(lens.x, lens.vx, lens.tx, dt, 24, 0.82);
      [lens.y, lens.vy] = spring(lens.y, lens.vy, lens.ty, dt, 24, 0.82);
      if (Math.abs(lens.x - lens.tx) + Math.abs(lens.y - lens.ty) + Math.abs(lens.vx) + Math.abs(lens.vy) > 0.4) busy = true;
      lens.el.style.transform = `translate3d(${lens.x.toFixed(1)}px,${lens.y.toFixed(1)}px,0)`;
    }
    if (calm.matches) { step = stepTo; press = 0; }
    else {
      [step, stepV] = spring(step, stepV, stepTo, dt, 12, 0.62);
      [press, pressV] = spring(press, pressV, pressTo, dt, 26, 0.8);
      if (Math.abs(step - stepTo) + Math.abs(stepV) > 0.004 || Math.abs(press - pressTo) + Math.abs(pressV) > 0.004) busy = true;
    }
    draw();
    if (busy && !document.hidden) requestAnimationFrame(tick); else running = false;
  }

  // ---------------------------------------------------------------- everything on the shelf, from x
  function draw() {
    const n = Math.floor(x), t = x - n;
    const a0 = smooth(1 - t), a1 = 1 - a0;                               // how much each of the two nearest is "the one"
    const w0 = w + (W - w) * a0, w1 = w + (W - w) * a1, pitch = w + gap;
    const left0 = -(W + room) / 2 - t * pitch;                           // the open card and its words sit centred together
    const left1 = left0 + w0 + a0 * room + gap;
    const sway = calm.matches ? 0 : clamp(v * 2.4, -7, 7);
    const far = N / 2;
    let nowBest = 0;
    for (let i = 0; i < N; i++) {
      const r = reels[i];
      const m = i + N * Math.round((x - i) / N), k = m - n, d = m - x, off = Math.abs(d);
      const a = k === 0 ? a0 : k === 1 ? a1 : 0;
      const wide = w + (W - w) * a;
      const left = k === 1 ? left1 : k > 1 ? left1 + w1 + a1 * room + gap + (k - 2) * pitch : left0 + k * pitch;
      const seen = clamp((far - off) / 0.5, 0, 1);
      if (a > nowBest) { nowBest = a; now = i; }

      const turn = (k <= 0 ? 1 : -1) * 15 * (1 - a) - sway * (1 - a * 0.5) + lean.ry * a;
      const s = (wide / W) * (1 - 0.022 * press * a);
      put(r, "card", "transform", `translate3d(${(left + wide / 2).toFixed(2)}px,0,0) perspective(1500px) rotateY(${turn.toFixed(2)}deg) rotateX(${(lean.rx * a).toFixed(2)}deg) scale(${s.toFixed(4)})`);
      put(r, "card", "zIndex", String(40 - Math.round(off * 4)));
      put(r, "card", "opacity", seen.toFixed(2));
      put(r, "card", "visibility", seen ? "" : "hidden");
      put(r, "shade", "opacity", (0.56 * (1 - a)).toFixed(3));

      // the character stands out of the picture a little, and lags behind it like something nearer to you
      if (r.pop) {
        const p = step * a, out = p > 0.001;
        const px = out ? clamp(-v * 9, -16, 16) * p + lean.ry * 1.5 * p : 0, py = out ? (r.sink - lean.rx * 1.5) * p : 0;
        put(r, "pop", "transform", out ? `translate3d(${px.toFixed(2)}px,${py.toFixed(2)}px,0) scale(${(1 + r.grow * p).toFixed(4)})` : "none");
        put(r, "pop", "opacity", clamp(p * 6, 0, 1).toFixed(2));
      }

      const words = clamp((a - 0.66) / 0.32, 0, 1);
      put(r, "info", "visibility", words ? "visible" : "hidden");
      if (words) {
        put(r, "info", "transform", side ? `translate3d(${(left + wide + aside + (1 - words) * 34).toFixed(2)}px,0,0)` : `translate3d(${(d * W * 0.42).toFixed(2)}px,0,0)`);
        put(r, "info", "opacity", words.toFixed(3));
      }
      put(r, "glow", "opacity", a.toFixed(3));
      put(r, "glow", "visibility", a ? "visible" : "hidden");
      put(r, "bar", "width", (7 + 27 * a).toFixed(1) + "px");
      put(r, "bar", "opacity", (0.36 + 0.64 * a).toFixed(2));
    }
    if (film.on) film.el.volume = clamp(reels[film.i].a, 0, 1);
    mark();
  }

  // Which Reel is "the one" for keys, screen readers and buttons
  let marked = -1;
  function mark() {
    if (now === marked) return;
    marked = now;
    reels.forEach((r, i) => {
      const on = i === now;
      r.li.classList.toggle("is-now", on);
      r.li.setAttribute("aria-hidden", String(!on));
      r.info.inert = !on;
      if (on) r.dot.setAttribute("aria-current", "true"); else r.dot.removeAttribute("aria-current");
      r.dot.tabIndex = on ? 0 : -1;
    });
    stock();
    if (hand && hand.live && navigator.vibrate && navigator.userActivation && navigator.userActivation.hasBeenActive) navigator.vibrate(4);
  }

  // ---------------------------------------------------------------- going somewhere
  function go(to, by) {
    goal = Math.round(to);
    if (near > 1) [goal, goal + 1, goal - 1].forEach((i) => dress(i));   // so the covers are there when it arrives
    if (by) speak = true;
    leave();
    kick();
  }
  let speak = false;
  function toward(i) {                                                   // the short way round to Reel i
    const m = i + N * Math.round((goal - i) / N);
    go(m, true);
  }
  function leave() { still(); stepTo = goal === x ? 1 : stepTo; }
  function arrive() {
    x = goal = mod(goal, N); v = 0;
    draw();
    if (film.on && film.i !== now) stop();
    stepTo = film.on ? 0 : 1;
    stock(true);
    if (speak) { speak = false; write(said, `Reel ${now + 1} of ${N}: ${reels[now].title}. ${reels[now].line}`); }
    stir();
    kick();
  }

  // ---------------------------------------------------------------- hands: mouse, finger, pen
  let ghost = 0;                                                         // when a drag last ended: the click that follows isn't one
  function wire() {
    rail.addEventListener("pointerdown", (e) => {
      if (e.button || !e.isPrimary || e.target.closest(".reel-seek, .reel-info a, .reel-info button")) return;
      hand = { id: e.pointerId, x0: e.clientX, y0: e.clientY, from: x, base: Math.round(goal), live: false, track: [[e.timeStamp, e.clientX]], touch: e.pointerType !== "mouse" };
      if (e.target.closest(".reel-card") === reels[now].card && !film.on) { pressTo = 1; kick(); }
      if (x !== goal) { grab(e); }                                       // catch the shelf while it glides
    });
    window.addEventListener("pointermove", (e) => {
      if (!hand || e.pointerId !== hand.id) return;
      const dx = e.clientX - hand.x0, dy = e.clientY - hand.y0;
      if (!hand.live) {
        const slack = hand.touch ? 8 : 5;
        if (Math.abs(dx) < slack || Math.abs(dx) < Math.abs(dy)) return;
        grab(e, hand.x0 + Math.sign(dx) * slack);
      }
      hand.track.push([e.timeStamp, e.clientX]);
      while (hand.track.length > 2 && e.timeStamp - hand.track[0][0] > 90) hand.track.shift();
      const was = x;
      x = hand.from - (e.clientX - hand.x1) / travel();
      v = v * 0.6 + ((x - was) * 60) * 0.4;
      kick();
    }, { passive: true });
    window.addEventListener("pointerup", drop);
    window.addEventListener("pointercancel", drop);
    rail.addEventListener("click", (e) => {
      if (performance.now() - ghost < 60) { e.preventDefault(); e.stopPropagation(); }
    }, true);
    rail.addEventListener("click", (e) => {
      if (e.target.closest("a, .reel-bar")) return;
      const card = e.target.closest(".reel-card");
      if (!card) return;
      const i = reels.findIndex((r) => r.card === card);
      if (i !== now || Math.abs(x - goal) > 0.3) return toward(i);
      if (film.on && film.i === i) film.tap(e); else play(i);
    });
    reels.forEach((r, i) => r.watch.addEventListener("click", () => (film.on && film.i === i ? stop() : play(i))));

    // trackpads and tilting wheels: sideways moves the shelf, up and down still scrolls the page
    rail.addEventListener("wheel", (e) => {
      if (Math.abs(e.deltaX) <= Math.abs(e.deltaY) || e.ctrlKey) return;
      e.preventDefault();
      const by = (e.deltaMode ? e.deltaX * 30 : e.deltaX) / travel();
      if (!wheelOn) { still(); }
      x += by; v = v * 0.7 + by * 60 * 0.3;
      clearTimeout(wheelOn);
      wheelOn = setTimeout(() => { wheelOn = 0; go(x + clamp(v * 0.05, -0.4, 0.4), true); }, 80);
      kick();
    }, { passive: false });

    $(".reels-prev").addEventListener("click", () => go(goal - 1, true));
    $(".reels-next").addEventListener("click", () => go(goal + 1, true));
    reels.forEach((r, i) => r.dot.addEventListener("click", () => toward(i)));
    root.addEventListener("keydown", (e) => {
      if (e.altKey || e.ctrlKey || e.metaKey || e.target.closest("input")) return;
      const by = { ArrowLeft: -1, ArrowRight: 1 }[e.key];
      const to = by ? mod(goal + by, N) : e.key === "Home" ? 0 : e.key === "End" ? N - 1 : -1;
      if (to < 0) return;
      e.preventDefault();
      if (by) go(goal + by, true); else toward(to);
      if (e.target.closest(".reels-dots")) reels[to].dot.focus({ preventScroll: true });
      else if (e.target.closest(".reel")) { reels[to].info.inert = false; reels[to].watch.focus({ preventScroll: true }); }
    });

    // the middle card tips towards the mouse, the light on its glass follows, and the disc says what a click does
    rail.addEventListener("pointermove", (e) => {
      if (e.pointerType !== "mouse" || calm.matches || !mouse.matches || (hand && hand.live)) return level();
      const box = rail.getBoundingClientRect(), on = e.target.closest(".reel-card"), r = reels[now];
      lens.tx = e.clientX - box.left; lens.ty = e.clientY - box.top;
      point(!on || film.on ? "" : on === r.card ? "play" : on.getBoundingClientRect().left < r.card.getBoundingClientRect().left ? "prev" : "next");
      if (on !== r.card || film.on) return level(true);
      const b = r.frame.getBoundingClientRect(), px = clamp((e.clientX - b.left) / b.width - 0.5, -0.5, 0.5), py = clamp((e.clientY - b.top) / b.height - 0.5, -0.5, 0.5);
      lean.ty = px * 11; lean.tx = -py * 7;
      r.card.style.setProperty("--gx", (px * 100 + 50).toFixed(1) + "%"); r.card.style.setProperty("--gy", (py * 100 + 50).toFixed(1) + "%");
      r.card.classList.add("is-lit");
      kick();
    }, { passive: true });
    rail.addEventListener("pointerleave", () => level());

    [["120%", 1], ["40%", 2]].forEach(([far, n]) => new IntersectionObserver((es) => { if (es.some((e) => e.isIntersecting) && near < n) { near = n; stock(); } }, { rootMargin: far + " 0px" }).observe(root));
    new IntersectionObserver((es) => {
      inView = es[es.length - 1].isIntersecting;
      root.classList.toggle("in-view", inView);
      if (inView) stir(); else { still(); if (film.on) film.el.pause(); }
    }, { threshold: 0.45 }).observe(rail);
    const first = new IntersectionObserver((es) => { if (es.some((e) => e.isIntersecting)) { first.disconnect(); meet(); } }, { threshold: 0.2 });
    first.observe(rail);
    document.addEventListener("visibilitychange", () => { if (document.hidden) { still(); if (film.on) film.el.pause(); } else if (inView) { stir(); kick(); } });
    let rt = 0;
    new ResizeObserver(() => { cancelAnimationFrame(rt); rt = requestAnimationFrame(size); }).observe(root);
    if (document.fonts && document.fonts.ready) document.fonts.ready.then(size);
    calm.addEventListener("change", () => { still(); kick(); });
  }
  let wheelOn = 0;
  const travel = () => (W + w) / 2 + gap + room * 0.4;                   // how far a hand moves to bring the next one in
  function level(keepLens) {                                             // back to flat
    if (!keepLens) point("");
    if (keepLens) kick();
    if (lean.tx || lean.ty) { lean.tx = lean.ty = 0; kick(); }
    root.querySelectorAll(".is-lit").forEach((c) => c.classList.remove("is-lit"));
  }
  function grab(e, at) {
    hand.live = true; hand.from = x; hand.x1 = at === undefined ? e.clientX : at; v = 0;
    hand.track = [[e.timeStamp, e.clientX]];
    pressTo = 0; level(); still();
    root.classList.add("is-held");
    try { rail.setPointerCapture(e.pointerId); } catch (err) {}
    kick();
  }
  function drop(e) {
    if (!hand || e.pointerId !== hand.id) return;
    const h = hand;
    hand = null; pressTo = 0;
    root.classList.remove("is-held");
    if (!h.live) { kick(); return; }
    ghost = performance.now();
    const [t0, x0] = h.track[0], [t1, x1] = h.track[h.track.length - 1];
    const idle = e.timeStamp - t1 > 70;                                  // held still before letting go: no throw
    v = idle || t1 === t0 ? 0 : clamp((-(x1 - x0) / travel()) / ((t1 - t0) / 1000), -9, 9);
    const went = x - h.from, way = Math.sign(v);
    let to = Math.round(x + v * 0.12);
    if (Math.abs(v) > 0.7) {                                             // a flick turns one page, or as many as the hand went; back again, it returns
      to = way === Math.sign(went) ? h.base + way * Math.max(1, Math.round(Math.abs(went))) : way > 0 ? Math.floor(x) + 1 : Math.ceil(x) - 1;
    }
    go(to, true);
  }

  // The first time the shelf is seen it slides in and opens
  function meet() {
    root.classList.add("is-met");
    if (calm.matches) return arrive();
    x = -0.45; v = 0; goal = 0; kick();
  }

  // ---------------------------------------------------------------- the picture starts to move, silently
  // The preview starts on the cover's own frame. So the character steps back in, and the still comes alive.
  const loop = { el: null, on: false, turn: 0, wait: 0, times: 0 };
  function stir() {
    clearTimeout(loop.wait);
    if (loop.on || !inView || film.on || calm.matches || thrifty() || document.hidden || !reels[now].loop) return;
    loop.wait = setTimeout(() => { if (!hand && !film.on && x === goal && inView) wake(reels[now]); }, 1900);
  }
  async function wake(r) {
    const me = ++loop.turn, mine = () => me === loop.turn;
    let el = loop.el;
    if (!el) {
      el = loop.el = make("video", "reel-loop");
      el.muted = el.defaultMuted = true; el.playsInline = true; el.setAttribute("playsinline", ""); el.setAttribute("aria-hidden", "true"); el.tabIndex = -1; el.disablePictureInPicture = true;
      el.addEventListener("ended", () => { if (!loop.on) return; if (++loop.times < 3) { el.currentTime = 0; el.play().catch(() => {}); } else rest(); });
    }
    loop.on = true; loop.times = 0;
    r.frame.insertBefore(el, r.glare);
    try {
      el.src = r.video + "-loop.mp4";
      await el.play();                                                   // loaded, and allowed to play
      if (!mine()) return;
      el.pause(); el.currentTime = 0;
      if (r.pop) { stepTo = 0; kick(); await later(430); if (!mine()) return; }
      el.classList.add("on");
      await later(140);
      if (mine()) await el.play();
    } catch (e) { if (mine()) rest(); }                                  // not allowed (low power mode): the still stays
  }
  function rest() {
    if (!loop.on) return;
    loop.on = false; const me = ++loop.turn;
    loop.el.classList.remove("on");
    setTimeout(() => { if (me === loop.turn) loop.el.pause(); }, 320);
    if (!film.on) { stepTo = 1; kick(); }
  }
  function still() { clearTimeout(loop.wait); rest(); }

  // ---------------------------------------------------------------- watching one, with sound
  function label(r, icon, text) { $(".reel-watch-ic", r.watch).innerHTML = ICON[icon]; write($(".reel-watch-tx", r.watch), text); }
  const film = { el: null, i: -1, on: false, quiet: false };
  function play(i) {
    const r = reels[i];
    if (film.on) stop();
    film.i = i; film.on = true;
    still(); level(); stepTo = 0; kick();
    if (!film.el) {
      const el = film.el = make("video", "reel-film");
      el.playsInline = true; el.setAttribute("playsinline", ""); el.preload = "auto"; el.disablePictureInPicture = true; el.tabIndex = -1;
      film.bar = make("div", "reel-bar", `<button type="button" class="reel-pp" aria-label="Pause">${ICON.pause}</button><input class="reel-seek" type="range" min="0" max="1000" value="0" aria-label="Where in the Reel"><span class="reel-time">0:00</span><button type="button" class="reel-mute" aria-label="Sound off">${ICON.loud}</button>`);
      const seek = $(".reel-seek", film.bar), pp = $(".reel-pp", film.bar), mute = $(".reel-mute", film.bar), time = $(".reel-time", film.bar);
      let held = false;
      const paint = () => {
        const d = el.duration || reels[film.i].seconds, p = d ? el.currentTime / d : 0;
        if (!held) seek.value = String(Math.round(p * 1000));
        film.bar.style.setProperty("--p", (held ? seek.value / 1000 : p).toFixed(4));
        reels[film.i].fill.style.transform = `scaleX(${p.toFixed(4)})`;
        write(time, clock(Math.max(0, d - el.currentTime)));
        seek.setAttribute("aria-valuetext", `${clock(el.currentTime)} of ${clock(d)}`);
      };
      const roll = () => { if (!film.on) return; paint(); if (!el.paused) requestAnimationFrame(roll); };
      el.addEventListener("playing", () => { root.classList.add("is-playing"); root.classList.remove("is-waiting"); el.classList.add("on"); roll(); face(false); });
      el.addEventListener("waiting", () => { if (film.on) root.classList.add("is-waiting"); });
      el.addEventListener("pause", () => { if (film.on && !el.ended) face(true); });
      el.addEventListener("ended", () => { stop(true); });
      el.addEventListener("error", () => { if (film.on && el.getAttribute("src")) { const k = film.i; stop(); label(reels[k], "again", "Try again"); write(said, "This Reel didn't load. Press Try again, or open it on Instagram."); } });
      const face = (paused) => { pp.innerHTML = paused ? ICON.play : ICON.pause; pp.setAttribute("aria-label", paused ? "Play" : "Pause"); root.classList.toggle("is-paused", paused); film.wake(); };
      const sound = () => { mute.innerHTML = film.quiet ? ICON.hush : ICON.loud; mute.setAttribute("aria-label", film.quiet ? "Sound on" : "Sound off"); el.muted = film.quiet; };
      film.toggle = () => { if (el.paused) el.play().catch(() => {}); else el.pause(); };
      film.tap = (e) => { if (e.pointerType === "mouse" || root.classList.contains("is-awake") || el.paused) film.toggle(); else film.wake(); };
      film.wake = () => { root.classList.add("is-awake"); clearTimeout(film.nap); film.nap = setTimeout(() => { if (!el.paused && !film.bar.matches(":focus-within, :hover")) root.classList.remove("is-awake"); }, 2200); };
      pp.addEventListener("click", film.toggle);
      mute.addEventListener("click", () => { film.quiet = !film.quiet; sound(); film.wake(); });
      seek.addEventListener("pointerdown", () => { held = true; film.was = !el.paused; el.pause(); });
      seek.addEventListener("input", () => { const d = el.duration || 0; if (d) el.currentTime = (seek.value / 1000) * d; paint(); film.wake(); });
      const freed = () => { if (!held) return; held = false; if (film.was) el.play().catch(() => {}); };
      window.addEventListener("pointerup", freed); window.addEventListener("pointercancel", freed);
      root.addEventListener("keydown", (e) => {
        if (!film.on || e.ctrlKey || e.metaKey || e.altKey) return;
        if (e.key === "Escape") stop();
        else if (e.key === "m" || e.key === "M") mute.click();
        else if (e.key === " " && !e.target.closest("button")) { e.preventDefault(); film.toggle(); }
      });
      rail.addEventListener("pointermove", (e) => { if (film.on && e.pointerType === "mouse") film.wake(); }, { passive: true });
      film.sound = sound;
    }
    const el = film.el;
    r.frame.insertBefore(el, r.glare);
    r.card.append(film.bar);
    root.classList.add("is-on", "is-waiting");
    el.classList.remove("on");
    el.volume = 1; film.sound();
    if (el.getAttribute("src") !== r.video + ".mp4") el.src = r.video + ".mp4"; else el.currentTime = 0;
    film.wake();
    el.play().catch((e) => { if (e.name === "NotAllowedError") { film.quiet = true; film.sound(); el.play().catch(() => stop()); } });
    label(r, "stop", "Stop");
  }
  function stop(done) {
    if (!film.on) return;
    const r = reels[film.i], el = film.el;
    film.on = false;
    root.classList.remove("is-on", "is-playing", "is-waiting", "is-paused", "is-awake");
    el.classList.remove("on");
    r.fill.style.transform = "";
    film.bar.remove();
    setTimeout(() => { if (!film.on) el.pause(); }, done ? 0 : 260);
    if (done) label(r, "again", "Watch again"); else label(r, "play", "Watch");
    if (x === goal && film.i === now) { stepTo = 1; if (!done) stir(); }
    kick();
  }
})();
