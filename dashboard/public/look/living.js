// The landing page's living lines: puts the engraving engine (look/engraving.js) behind the page and tells it where everything is.
// Decoration only. It starts after the page is up, never takes a tap, a scroll or the keyboard, rests when it can't be seen, and gives up its memory
// when you sign in. There are two canvases, each lying on the sheet it is printed on, so the browser scrolls the lines and the words as one piece:
//   paper   behind the portrait, held in place with it (.press in look/opening.css)
//   plate   on the green sheet that comes up after it: the Reels on a computer, the prescription on a phone
// If the device can't draw them, or not smoothly, look/still.js draws the same land once and the opening's own flat heartbeat (look/opening.js) carries on.
import { engraving, BEATS } from "/look/engraving.js";
import { compose, loose, smooth } from "/look/scenes.js";

const body = document.body, root = document.documentElement;
const hero = document.querySelector(".chapter--hero"), press = hero.querySelector(".press"), reels = document.querySelector(".reels"), more = hero.querySelector(".hero-more"), lens = document.querySelector(".hero-lens");
const reduce = matchMedia("(prefers-reduced-motion: reduce)"), clamp = (v, a, b) => Math.min(b, Math.max(a, v));
const landing = () => body.classList.contains("landing"), print = window.rxtPrint;
const luck = (n) => { const s = Math.sin((((n % 32) + 32) % 32) * 127.1 + 311.7) * 43758.5453; return s - Math.floor(s); };   // the same uneven heart as look/opening.js

let S = null, raf = 0, level = 0, gaveUp = false;
const SHARP = [1, 0.8, 0.66];                   // a slow device walks down these, then draws every other frame, then keeps still. The lines themselves never change number

function layer(host, plate, lines, points) {
  const canvas = document.createElement("canvas"); canvas.className = "lines"; canvas.setAttribute("aria-hidden", "true"); host.prepend(canvas);
  let engine = null;
  try {
    engine = engraving(canvas, {
      plate, lines, points, live: S.phone ? 420 : 900, beats: Array.from({ length: BEATS }, (_, n) => [luck(n) * 0.5, 0.62 + 0.75 * luck(n + 40)]),
      inks: ["#1c7a55", "#0b4a33", "#e3bd6c", "#2f8f68"], red: "#9c3f27", note: "#e2d7bc",
    });
  } catch (e) { engine = null; }
  if (!engine) { canvas.remove(); return null; }
  const L = { canvas, engine, host, plate, ready: false, w: 0, h: 0 };
  canvas.addEventListener("webglcontextlost", (e) => { e.preventDefault(); if (S) quit(); });
  const go = () => { L.ready = true; wake(); }; engine.ready.then(go, go);
  return L;
}
function start() {
  if (S || gaveUp || reduce.matches || !landing() || !print) return;
  const phone = matchMedia("(max-width: 900px)").matches;
  S = { phone, w: root.clientWidth, time: print.time, born: 0, last: 0, y: -1, hand: [0, 0, 0], want: 0, quiet: [], checked: 0, gaps: [], idle: 0, odd: false, touched: false };
  S.paper = layer(press, false, phone ? 50 : 90, phone ? 200 : 600);
  if (!S.paper) return quit();
  measure(); relief(); if (document.fonts && document.fonts.status !== "loaded") document.fonts.ready.then(() => { if (S) relief(); });
  print.draw = frame; wake();
}
// the green sheet's canvas comes later: when the opening has settled and nobody is scrolling, or at the latest when that sheet is about to show
function second() {
  if (S.plate !== undefined || !S.born) return;
  S.plate = null; const host = S.phone ? more : reels; if (host) { S.plate = layer(host, true, S.phone ? 12 : 90, S.phone ? 160 : 420); measure(); }
  import("/look/sheets.js").then((m) => { if (S) m.start(level); }).catch(() => {});       // and with it the lines of every sheet further down
}
function end() {                                // signed in, or giving up: nothing stays behind
  cancelAnimationFrame(raf); raf = 0; const was = S; S = null;
  if (was) [was.paper, was.plate].forEach((L) => { if (L) { try { L.engine.end(); } catch (e) {} L.canvas.remove(); } });
  if (print) { print.taken = false; print.draw = null; print.wake(); }
}
function quit() {                               // the still land comes in under the moving one, which then fades
  gaveUp = true; if (print && S) print.seek = S.time;
  import("/look/still.js").catch(() => {});
  if (!S || !S.born) return end();
  cancelAnimationFrame(raf); print.draw = null; S.quitting = true; print.taken = false; print.wake(); [S.paper, S.plate].forEach((L) => { if (L) L.canvas.classList.add("leaving"); }); setTimeout(end, 700);
}

// ------------------------------------------------------------ where things are: measured on the sheet, from the top of the opening (or, for a phone's green sheet, from its own top)
function measure() {
  if (!S) return;
  const z = S.z = print.sizes(), y = scrollY, at = (el) => { const b = el.getBoundingClientRect(); return { x: b.left, y: b.top + y, w: b.width, h: b.height }; };
  S.w = root.clientWidth; S.hero = at(hero); S.pin = Math.max(0, S.hero.h - z.H);                      // how far the page scrolls before the opening leaves
  S.over = z.phone ? 0 : Math.round(z.H * 0.3); S.sheet = at(z.phone && more ? more : reels);
  size(S.paper, S.w, z.H); if (S.plate) size(S.plate, S.w, z.phone ? Math.round(S.sheet.h) : z.H + 2 * S.over);
  S.quiet = []; const soft = z.phone ? 18 : 26;
  const add = (sel, kind, words, edge) => [].forEach.call(document.querySelectorAll(sel), (el) => {
    const b = at(el); if (b.w < 4 || b.h < 4) return;
    let l = b.x - 5, r = b.x + b.w + 5; if (!words || z.phone) { if (l < 52) l = -80; if (r > S.w - 52) r = S.w + 80; }      // no loose ends between a word and the edge of the screen
    S.quiet.push({ x: l, y: b.y - 4, w: r - l, h: b.h + 8, soft: edge || soft, kind, words });
  });
  add(".chapter--hero h1", "words", 2); add(".chapter--hero .hero-actions", "words", 1);
  if (z.phone) add(".hero-more > :is(.badge, .lede, .rx-meta, .scroll-cue)", "sheet", 0, 20);
  else {
    add(".hero-more > :is(.badge, .lede, .rx-meta, .three)", "words", 1); add(".reels-head h2 .line, .reels-head h2 .cut, .reels-head p", "sheet"); shelf();
    const f = document.querySelector(".foil").getBoundingClientRect(), t = press.getBoundingClientRect().top; S.foil = { x: f.left - 1, w: f.width + 2, y: f.top - t - 300, h: f.height + 300 };
  }
  const head = S.quiet.find((q) => q.words === 2); S.head = head ? [head.y - (z.phone ? 14 : 84), head.y + head.h + (z.phone ? 24 : 60)] : [0, 1];
}
function size(L, w, h) {
  const dpr = Math.max(1, Math.min(L.plate || !S.phone ? 2 : 3, devicePixelRatio || 1) * SHARP[level]);
  if (L.w === w && L.h === h && L.dpr === dpr) return;
  L.w = w; L.h = h; L.dpr = dpr; L.canvas.style.height = h + "px"; L.engine.size(w, h, dpr, S.z.H);
}
function shelf() {                              // the Reel in the middle and its words: they change as the strip is turned
  S.quiet = S.quiet.filter((q) => !q.shelf); const y = scrollY;
  [].forEach.call(document.querySelectorAll(".reel-card.is-now, .reel-card.is-now .reel-info, .reels-nav"), (el) => {
    const b = el.getBoundingClientRect(); if (b.width < 4) return;
    S.quiet.push({ x: b.left - 8, y: b.top + y - 6, w: b.width + 16, h: b.height + 12, soft: 30, kind: "sheet", shelf: true });
  });
}

// ------------------------------------------------------------ the headline as a relief, for the lines to climb
function relief() {
  const h1 = hero.querySelector("h1"), word = h1.querySelector("img"); if (!word.complete || !word.naturalWidth) { word.addEventListener("load", () => { if (S) relief(); }, { once: true }); return; }
  const b = h1.getBoundingClientRect(), pad = S.z.phone ? 14 : 34, W = b.width + pad * 2, H = b.height + pad * 2, w = S.z.phone ? 300 : 512, k = w / W, h = Math.round(H * k);
  const c = document.createElement("canvas"), g = c.getContext("2d", { willReadFrequently: true }); c.width = w; c.height = h; g.scale(k, k); g.translate(pad - b.left, pad - b.top);
  g.globalAlpha = 0.4;                          // the thin letters lift the lines a little, the heavy ones fully: small type stays easy to read
  [].forEach.call(h1.querySelectorAll(".h-serif .appear, .h-script"), (el) => {
    const t = getComputedStyle(el), q = document.createRange(); q.selectNodeContents(el); const r = q.getBoundingClientRect();
    g.font = `${t.fontStyle} ${t.fontWeight} ${t.fontSize} ${t.fontFamily}`; if ("letterSpacing" in g) g.letterSpacing = t.letterSpacing;
    const m = g.measureText(el.textContent), up = m.fontBoundingBoxAscent || r.height * 0.78; g.fillText(el.textContent, r.left, r.top + up);
  });
  g.globalAlpha = 1; const i = word.getBoundingClientRect(); g.drawImage(word, i.left, i.top, i.width, i.height);
  let d; try { d = g.getImageData(0, 0, w, h).data; } catch (e) { return; }
  const a = new Float32Array(w * h), blur = (from, r, times) => {        // a plain running average, across and then down
    let src = from, out = new Float32Array(w * h), n = 2 * r + 1;
    for (let t = 0; t < times; t++) {
      for (let y = 0; y < h; y++) { let s = 0; for (let x = -r; x < w + r; x++) { s += x < w ? src[y * w + Math.max(0, x)] * (x >= 0) : 0; if (x - n >= 0) s -= src[y * w + x - n]; if (x - r >= 0 && x - r < w) out[y * w + x - r] = s / n; } }
      src = out; out = new Float32Array(w * h);
      for (let x = 0; x < w; x++) { let s = 0; for (let y = -r; y < h + r; y++) { s += y >= 0 && y < h ? src[y * w + x] : 0; if (y - n >= 0) s -= src[(y - n) * w + x]; if (y - r >= 0 && y - r < h) out[(y - r) * w + x] = s / n; } }
      src = out; out = new Float32Array(w * h);
    }
    return src;
  };
  for (let n = 0; n < a.length; n++) a[n] = d[n * 4 + 3];
  const near = blur(a, 1, 2), wide = blur(a, Math.max(3, Math.round(10 * k)), 2), out = new Uint8Array(w * h * 4);
  for (let y = 1; y < h - 1; y++) for (let x = 1; x < w - 1; x++) { const n = y * w + x; out[n * 4] = near[n]; out[n * 4 + 1] = Math.min(255, wide[n] * 1.4); }
  S.paper.engine.picture("uRelief", out, w, h); S.box = [b.left - pad, b.top + scrollY - pad, W, H];
}

// ------------------------------------------------------------ the loop. While the opening is on the screen it leads (look/opening.js calls frame when the portrait has
// its place, so the lines always meet the rim); after that the lines keep their own time
function wake() { if (S && !raf && !S.quitting && !print.running && !document.hidden && landing()) { S.last = 0; raf = requestAnimationFrame(frame); } }
function frame(now) {
  raf = 0; if (!S || S.quitting || document.hidden) return;
  if (!landing()) return end();
  const far = scrollY > S.sheet.y + S.sheet.h + S.z.H * 1.6;           // a long way down the page the opening gives back its memory
  if (far !== !!S.far) { S.far = far; if (far) [S.paper, S.plate].forEach((L) => { if (L) { L.w = L.h = L.dpr = 1; L.engine.size(1, 1, 1, S.z.H); } }); else measure(); }
  if (far) { S.last = 0; return; }
  const y = scrollY, z = S.z, gap = S.last ? now - S.last : 16.7, dt = clamp(gap / 1000, 0, 0.05), scrolled = y !== S.y; S.last = now; S.y = y;
  if (scrolled) S.idle = 0; else S.idle += dt;
  if (!S.born && S.paper.ready && (!root.classList.contains("loader-on") || root.classList.contains("loader-done"))) {
    S.born = now; S.carve = y < 40 && !S.touched && now - print.born < 1900;                            // the headline is carved as the page opens, or not at all: never under someone's eyes
  }
  const t = S.born ? (now - S.born) / 1000 : 0, paper = y < S.hero.y + S.hero.h, plate = S.plate && S.plate.ready && y + z.H > S.sheet.y && y < S.sheet.y + S.sheet.h;
  if (S.born && ((t > 2.6 && S.idle > 0.4) || y + z.H * 1.15 > S.sheet.y)) second();
  if (!print.running && (paper || plate)) raf = requestAnimationFrame(frame);
  const busy = scrolled || t < 2 || S.idle < 0.3 || S.hand[2] > 0.01 || S.want > 0;
  if (!paper && plate && !busy && (reels.classList.contains("is-playing") || S.idle > 6)) { S.gaps.length = 0; return; }        // while a Reel plays, or nothing has moved for a while, the loose lines lie still
  if (S.born) pace(gap); if (!S || S.quitting) return;
  S.time = print.taken ? S.time + dt : print.time; S.odd = !S.odd;                                     // the heart keeps its beat when the lines take it over
  if (S.odd && t > 2 && (!busy || S.half)) return;                       // half the frames are plenty for a slow heart
  if (!S.born) return;
  if (plate && !z.phone && now - S.checked > 600) { S.checked = now; shelf(); }
  S.hand[2] += (S.want - S.hand[2]) * (1 - Math.exp(-dt / (S.want ? 0.16 : 0.36)));
  if (S.to) { const k = 1 - Math.exp(-dt / 0.07); S.hand[0] += (S.to[0] - S.hand[0]) * k; S.hand[1] += (S.to[1] - S.hand[1]) * k; }

  // the opening: the lines lie flat, rise into the letters, then part and stand up as the land. Under a second and a half from first to last
  const lift = S.carve ? 1.15 * smooth(0.02, 0.4, t) - 0.15 * smooth(0.4, 0.62, t) : 0, part = S.carve ? clamp((t - 0.58) / 0.78, 0, 1) : 1, gone = print.gone;
  const held = Math.min(y, S.pin) + 0, gleam = 0.5 + 0.5 * Math.sin(y / z.H * 1.7 + S.time * 0.12);    // held: what the page has scrolled under the opening while it stood still
  const from = S.sheet.y + 0 - z.H, q = z.phone ? clamp((y - from) / S.sheet.h, 0, 1) : clamp((y - S.pin) / z.H, 0, 3);
  const pick = (kind, top) => S.quiet.filter((o) => o.kind === kind).map((o) => ({ x: o.x, y: o.y - top, w: o.w, h: o.h, soft: o.soft, k: o.words ? (1 - gone) * (o.words === 2 ? smooth(0.35, 0.85, part) : 1) : 1 }));
  const glass = lens && lens.classList.contains("on") ? ["--lx", "--ly", "--lr"].map((n) => parseFloat(lens.style.getPropertyValue(n)) || 0) : [0, 0, 0];
  const all = {
    W: z.W, H: z.H, phone: z.phone, at: print.at, unit: z.U, base: z.base, calm: print.calm, shown: print.shown, p: print.p, gone, time: S.time, q: Math.min(q, 3),
    energy: S.carve ? smooth(0.75, 1.45, t) : smooth(0, 1.6, t), alpha: S.carve ? smooth(0, 0.22, t) : smooth(0, 1.2, t), land: part, lift: lift * (z.phone ? 12 : 21),
    head: [S.head[0] - held, S.head[1] - held], top: z.phone ? 62 : 74, glint: gleam, lens: [glass[0], glass[1] - held, glass[2]],
  };
  const lifted = Math.max(0, y - S.pin);                                                               // how far the opening itself has left the screen
  if (paper) {
    const E = S.paper.engine; compose(E.set, Object.assign(all, { quiet: gone < 1 ? (S.foil ? [{ x: S.foil.x, y: S.foil.y, w: S.foil.w, h: S.foil.h, soft: 2, k: 1 - gone }] : []).concat(pick("words", held)) : [], hand: [S.hand[0], S.hand[1] + lifted, S.hand[2]] }));
    if (S.box) E.set.uReliefBox.value.set(S.box[0], S.box[1] - held, S.box[2], S.box[3]);
    if (!print.taken) { print.taken = true; print.wake(); }
    E.draw(true);
  }
  if (plate) {
    const E = S.plate.engine; if (!S.met) S.met = now; const soft = smooth(0, 0.6, (now - S.met) / 1000);
    if (z.phone) loose(E.set, { W: z.W, H: z.H, tall: S.sheet.h, time: S.time, read: clamp((y - from) / (S.sheet.h + z.H * 0.5), 0, 1), alpha: soft, glint: gleam, quiet: pick("sheet", S.sheet.y) });
    else {                                      // on a computer the green sheet carries the same drawing on: its canvas is a window that slides down the sheet with the reader
      const top = clamp(y - S.sheet.y - S.over, 0, Math.max(0, S.sheet.h - S.plate.h)), off = S.pin;
      compose(E.set, Object.assign(all, { quiet: pick("sheet", off).filter((o) => o.y + o.h > lifted - S.over && o.y < lifted + z.H + S.over), alpha: soft, top: -1e4, gone: 1, hand: [S.hand[0], S.hand[1] + lifted, S.hand[2]] }));
      E.set.uFrom.value.set(S.sheet.y + top - off, S.plate.h); S.plate.canvas.style.transform = `translateY(${top}px)`;
    }
    E.draw(false);
  }
}
// slower than it should be: a little less sharp, then half the frames, and in the end the still version. If less work changes nothing, the phone is holding
// every page to that pace (a battery saver does), and the drawing stays as it is
function pace(gap) {
  if (gap > 200 || performance.now() - S.born < 1600) { S.gaps.length = 0; return; }
  S.gaps.push(gap); if (S.gaps.length < 30) return;
  const mean = S.gaps.reduce((a, b) => a + b, 0) / S.gaps.length, before = S.mean; S.gaps.length = 0; S.mean = mean;
  if (S.capped || mean < 22) return;
  if (before && S.lowered && mean > before * 0.9 && mean < 40) { S.capped = true; return; }
  S.lowered = true;
  if (level < SHARP.length - 1) { level++; measure(); } else if (!S.half) S.half = true; else if (mean > 45) quit();
}

// ------------------------------------------------------------ a finger or the mouse: the lines step round it
addEventListener("pointermove", (e) => { if (S && e.pointerType === "mouse") { S.to = [e.clientX, e.clientY]; if (!S.want && S.hand[2] < 0.05) { S.hand[0] = e.clientX; S.hand[1] = e.clientY; } S.want = 0.8; clearTimeout(S.rest); S.rest = setTimeout(() => { if (S) S.want = 0; }, 1400); wake(); } }, { passive: true });
const finger = (e) => { if (!S || !e.touches.length) return; const f = e.touches[0]; S.touched = true; S.to = [f.clientX, f.clientY]; if (S.hand[2] < 0.05) { S.hand[0] = f.clientX; S.hand[1] = f.clientY; }
  if (!S.want && e.type === "touchstart") { clearTimeout(S.rest); S.rest = setTimeout(() => { if (S) { S.want = 0.8; wake(); } }, 120); }        // a finger that rests or draws sideways, not one that starts a scroll
}, lifted = () => { if (S) { clearTimeout(S.rest); S.want = 0; } };
addEventListener("touchstart", finger, { passive: true }); addEventListener("touchmove", finger, { passive: true }); addEventListener("touchend", lifted, { passive: true }); addEventListener("touchcancel", lifted, { passive: true });
document.addEventListener("mouseleave", lifted);

addEventListener("scroll", wake, { passive: true }); document.addEventListener("visibilitychange", wake);
let rt = 0; const again = () => { clearTimeout(rt); rt = setTimeout(() => {
  if (!S) return; const w = root.clientWidth; if (matchMedia("(max-width: 900px)").matches !== S.phone) { end(); return start(); }     // turned on its side: a drawing of its own
  const turned = w !== S.w; measure(); if (turned || !S.phone) relief(); wake();
}, 160); };
addEventListener("resize", again); if (window.ResizeObserver) { const o = new ResizeObserver(again); o.observe(reels); o.observe(hero); }
new MutationObserver(() => { if (S && !landing()) end(); else if (!S && !gaveUp && landing()) start(); }).observe(body, { attributes: true, attributeFilter: ["class"] });
if (reduce.addEventListener) reduce.addEventListener("change", () => { if (reduce.matches && S) quit(); });
start();
