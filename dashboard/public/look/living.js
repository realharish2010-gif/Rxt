// The landing page's living lines: puts the engraving engine (look/engraving.js) behind the page and tells it where everything is.
// Decoration only. It starts after the page is up, draws on one canvas between the paper and the words, never takes a tap, a scroll or the keyboard,
// rests when it can't be seen, and gives up its memory when you sign in. If the device can't do it, or can't do it smoothly, look/still.js draws the
// same land once and the opening's own flat heartbeat (look/opening.js) carries on.
import { engraving, BEATS } from "/look/engraving.js";
import { compose, smooth } from "/look/scenes.js";

const body = document.body, root = document.documentElement, main = document.querySelector("main.hero");
const hero = document.querySelector(".chapter--hero"), reels = document.querySelector(".reels"), more = document.querySelector(".hero-more"), lens = document.querySelector(".hero-lens");
const reduce = matchMedia("(prefers-reduced-motion: reduce)"), clamp = (v, a, b) => Math.min(b, Math.max(a, v));
const landing = () => body.classList.contains("landing"), print = window.rxtPrint;
const luck = (n) => { const s = Math.sin((((n % 32) + 32) % 32) * 127.1 + 311.7) * 43758.5453; return s - Math.floor(s); };   // the same uneven heart as look/opening.js

let engine = null, canvas = null, S = null, raf = 0, level = 0, gaveUp = false;
const STEPS = [[1, 1], [0.8, 1], [0.66, 0.75], [0.55, 0.6]];      // how sharp, how many lines: a slow device walks down these

function start() {
  if (engine || gaveUp || reduce.matches || !landing() || !print) return;
  canvas = document.createElement("canvas"); canvas.className = "lines"; canvas.setAttribute("aria-hidden", "true"); main.prepend(canvas);
  const phone = matchMedia("(max-width: 900px)").matches;
  try {
    engine = engraving(canvas, {
      lines: phone ? 52 : 90, points: phone ? 190 : 460, live: phone ? 420 : 900, beats: Array.from({ length: BEATS }, (_, n) => [luck(n) * 0.5, 0.62 + 0.75 * luck(n + 40)]),
      inks: ["#1c7a55", "#0b4a33", "#e3bd6c", "#2f8f68"], red: "#9c3f27", note: "#e2d7bc",
    });
  } catch (e) { engine = null; }
  if (!engine) return quit();
  canvas.addEventListener("webglcontextlost", (e) => { e.preventDefault(); quit(); });
  S = { phone, full: phone ? 52 : 90, time: print.time, born: 0, last: 0, y: -1, moved: 0, hand: [0, 0, 0], want: 0, touch: false, quiet: [], checked: 0, gaps: [], idle: 0, alpha: 0, odd: false };
  measure(); pictures();
  // two green grounds that let the lines lie between a sheet and what is printed on it
  [reels, more].forEach((el) => { if (el && !el.querySelector(":scope > .sheet-ground")) { const g = document.createElement("i"); g.className = "sheet-ground"; g.setAttribute("aria-hidden", "true"); el.prepend(g); } });
  root.classList.add("lines-live"); const mine = S; engine.ready.then(() => { mine.ready = true; }, () => { mine.ready = true; });
  print.clock = () => S ? S.time : print.time;
  wake();
}
function end() {                                // signed in, or giving up: nothing stays behind
  cancelAnimationFrame(raf); raf = 0; root.classList.remove("lines-live");
  if (engine) { try { engine.end(); } catch (e) {} } engine = null; S = null;
  if (canvas) canvas.remove(); canvas = null;
  if (print) { print.taken = false; print.clock = null; print.wake(); }
}
function quit() { gaveUp = true; end(); import("/look/still.js").catch(() => {}); }

// ------------------------------------------------------------ where things are, in the page's own pixels
function measure() {
  if (!engine) return;
  const w = root.clientWidth, h = canvas.clientHeight || innerHeight, z = print.sizes(), dpr = Math.min(2, devicePixelRatio || 1) * STEPS[level][0];
  if (S.w !== w || S.h !== h || S.dpr !== dpr) { S.w = w; S.h = h; S.dpr = dpr; engine.size(w, h, Math.max(1, dpr)); }
  S.z = z; const y = scrollY, at = (el) => { const b = el.getBoundingClientRect(); return { x: b.left, y: b.top + y, w: b.width, h: b.height }; };
  S.hero = at(hero); S.reels = at(reels); S.seam = z.phone && more ? at(more).y : S.reels.y;
  const add = (sel, soft, words) => [].forEach.call(document.querySelectorAll(sel), (el) => {
    const b = at(el); if (b.w < 4 || b.h < 4) return;
    let l = b.x - 5, r = b.x + b.w + 5; if (l < 52) l = -80; if (r > w - 52) r = w + 80;      // no loose ends between a word and the edge of the screen
    if (words && !z.phone) { l = b.x - 5; r = b.x + b.w + 5; }
    S.quiet.push({ x: l, y: b.y - 4, w: r - l, h: b.h + 8, soft, words });
  });
  S.quiet = []; const soft = z.phone ? 16 : 24;
  add(".chapter--hero h1", soft, 2); add(".chapter--hero .hero-actions", soft, 1);
  if (z.phone) add(".hero-more > :is(.badge, .lede, .rx-meta, .scroll-cue)", soft);
  else { add(".hero-more > :is(.badge, .lede, .rx-meta, .three)", soft, 1); const f = document.querySelector(".foil").getBoundingClientRect(); S.foil = { x: f.left - 1, w: f.width + 2, y: f.top - 300, h: f.height + 300 }; }
  S.quiet = S.quiet.reduce((all, q) => {           // two full-width blocks close together are one calm place: no scraps of line in the crack between them
    const o = all[all.length - 1]; if (z.phone && o && !o.words && !q.words && o.w > w && q.w > w && q.y > o.y && q.y - o.y - o.h < 40) o.h = q.y + q.h - o.y; else all.push(q); return all;
  }, []);
  add(".reels-head h2 .line", soft); add(".reels-head h2 .cut", soft); add(".reels-head p", soft); shelf();
  const head = S.quiet.find((q) => q.words === 2); S.head = head ? [head.y - (z.phone ? 14 : 84), head.y + head.h + (z.phone ? 24 : 60)] : [0, 1];
}
function shelf() {                              // the Reel in the middle and its words: they change as the strip is turned
  S.quiet = S.quiet.filter((q) => !q.shelf); const y = scrollY, soft = S.z.phone ? 16 : 30;
  [].forEach.call(document.querySelectorAll(".reel-card.is-now, .reel-card.is-now .reel-info, .reels-nav"), (el) => {
    const b = el.getBoundingClientRect(); if (b.width < 4) return;
    let l = b.left - 8, r = b.right + 8; if (S.z.phone) { l = -80; r = S.w + 80; }
    S.quiet.push({ x: l, y: b.top + y - 6, w: r - l, h: b.height + 12, soft, shelf: true });
  });
}

// ------------------------------------------------------------ two pictures for the engine: the headline as a relief, and the capsule's outline
function pictures() {
  relief(); if (document.fonts && document.fonts.ready) document.fonts.ready.then(() => { if (engine) relief(); });
  const halves = [document.querySelector(".half--gold img"), document.querySelector(".half--green img")], paint = () => {
    if (!engine || !halves.every((i) => i && i.complete && i.naturalWidth)) return;
    const c = document.createElement("canvas"), g = c.getContext("2d", { willReadFrequently: true }); c.width = 488; c.height = 186;
    halves.forEach((i, n) => g.drawImage(i, n * 244, 0, 244, 186));
    try { const d = g.getImageData(0, 0, 488, 186).data; for (let i = 0; i < d.length; i += 4) d[i] = d[i + 3]; engine.picture("uCaps", new Uint8Array(d.buffer), 488, 186); } catch (e) {}
  };
  halves.forEach((i) => { if (i && !i.complete) i.addEventListener("load", paint, { once: true }); }); paint();
}
function relief() {
  const h1 = hero.querySelector("h1"), word = h1.querySelector("img"); if (!word.complete || !word.naturalWidth) { word.addEventListener("load", () => { if (engine) relief(); }, { once: true }); return; }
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
  engine.picture("uRelief", out, w, h); S.box = [b.left - pad, b.top + scrollY - pad, W, H];
}

// ------------------------------------------------------------ the loop
function wake() { if (engine && !raf && !document.hidden && landing()) { S.last = 0; S.idle = 0; raf = requestAnimationFrame(frame); } }
function frame(now) {
  raf = 0; if (!engine || document.hidden) return;
  if (!landing()) return end();
  const y = scrollY, z = S.z, gap = S.last ? now - S.last : 16.7, dt = clamp(gap / 1000, 0, 0.05); S.last = now;
  if (y > S.reels.y + S.reels.h) { canvas.style.visibility = "hidden"; S.y = y; return; }      // another sheet covers it all: rest until a scroll brings it back
  canvas.style.visibility = "";
  const scrolled = y !== S.y; if (scrolled) S.idle = 0; else S.idle += dt; S.y = y;
  if (!S.born && S.ready && (!root.classList.contains("loader-on") || root.classList.contains("loader-done"))) {   // the first thing to see, not behind the loader
    S.born = now; S.carve = y < 40 && now < 8000;
  }
  const t = S.born ? (now - S.born) / 1000 : 0, over = y > S.seam - z.H * 0.05, busy = scrolled || t < 2 || S.idle < 0.25 || S.hand[2] > 0.01 || S.want > 0;
  const playing = over && reels.classList.contains("is-playing");
  if (over && !busy && (playing || S.idle > 6)) { S.gaps.length = 0; return; }                 // while a Reel plays, or nothing has moved for a while, the loose lines lie still
  raf = requestAnimationFrame(frame);
  S.odd = !S.odd; S.time += dt; if (!busy && S.odd && (over || level > 1)) return;
  pace(gap, busy);
  if (over && now - S.checked > 600) { S.checked = now; shelf(); }

  S.hand[2] += (S.want - S.hand[2]) * (1 - Math.exp(-dt / (S.want ? 0.12 : 0.32)));
  S.hand[0] += (S.to ? S.to[0] - S.hand[0] : 0) * (1 - Math.exp(-dt / 0.06)); S.hand[1] += (S.to ? S.to[1] - S.hand[1] : 0) * (1 - Math.exp(-dt / 0.06));

  // the opening: the lines lie flat, rise into the letters, then part and stand up as the land. Under a second and a half from first to last
  const lift = S.carve ? 1.15 * smooth(0.02, 0.4, t) - 0.15 * smooth(0.4, 0.62, t) : 0, part = S.carve ? clamp((t - 0.58) / 0.78, 0, 1) : 1, gone = print.gone;
  const seam = S.seam - y, from = z.H - seam, all = print.at, quiet = [];
  for (const q of S.quiet) { const top = q.y - y; if (top > S.h + 60 || top + q.h < -60) continue; quiet.push({ x: q.x, y: top, w: q.w, h: q.h, soft: q.soft, k: q.words ? (1 - gone) * (q.words === 2 ? smooth(0.35, 0.85, part) : 1) : 1 }); }
  if (S.foil && gone < 1 && !z.phone) quiet.unshift({ x: S.foil.x, y: S.foil.y, w: S.foil.w, h: S.foil.h, soft: 2, k: 1 - gone });
  const glass = lens && lens.classList.contains("on") ? ["--lx", "--ly", "--lr"].map((n) => parseFloat(lens.style.getPropertyValue(n)) || 0) : [0, 0, 0];
  compose(engine.set, {
    W: z.W, H: z.H, phone: z.phone, at: all, unit: z.U, base: z.base, part: print.part, coins: print.coins, calm: print.calm, shown: print.shown, p: print.p, gone, time: S.time,
    q: clamp(from / z.H, 0, 1), seam, drift: clamp((y - S.seam + z.H) / z.H, 0, 6) * 0.3, energy: S.carve ? smooth(0.75, 1.45, t) : smooth(0, 0.9, t), alpha: S.born ? smooth(0, 0.22, t) : 0,
    land: part, lift: lift * (z.phone ? 12 : 21), head: [S.head[0] - y, S.head[1] - y], quiet, top: z.phone ? 62 : 74, glint: 0.5 + 0.5 * Math.sin(y / z.H * 1.7 + S.time * 0.12), hand: S.hand, lens: [glass[0], glass[1] + S.hero.y - y, glass[2]],
  });
  if (S.box) engine.set.uReliefBox.value.set(S.box[0], S.box[1] - y, S.box[2], S.box[3]);
  if (!print.taken && S.born) { print.taken = true; print.wake(); }
  if (S.born) engine.draw(seam > 0);
}
// slower than it should be: a little less sharp, then fewer lines, and in the end the still version
function pace(gap, busy) {
  if (!busy || gap > 200 || !S.born || performance.now() - S.born < 1700) { if (gap > 200) S.gaps.length = 0; return; }
  S.gaps.push(gap); if (S.gaps.length < 40) return;
  const mean = S.gaps.reduce((a, b) => a + b, 0) / S.gaps.length; S.gaps.length = 0;
  if (mean < 23) return;
  if (level < STEPS.length - 1) { level++; engine.lines(Math.round(S.full * STEPS[level][1])); measure(); }
  else if (mean > 48) quit();
}

// ------------------------------------------------------------ a finger or the mouse: the lines step round it
addEventListener("pointermove", (e) => { if (S && e.pointerType === "mouse") { S.to = [e.clientX, e.clientY]; if (!S.want && S.hand[2] < 0.05) S.hand[0] = e.clientX, S.hand[1] = e.clientY; S.want = 0.8; S.quietAt = clearTimeout(S.quietAt) || setTimeout(() => { if (S) S.want = 0; }, 1400); wake(); } }, { passive: true });
const finger = (e) => { if (!S || !e.touches.length) return; const f = e.touches[0]; S.to = [f.clientX, f.clientY]; if (S.hand[2] < 0.05) S.hand[0] = f.clientX, S.hand[1] = f.clientY; S.want = 1; wake(); }, lifted = () => { if (S) S.want = 0; };
addEventListener("touchstart", finger, { passive: true }); addEventListener("touchmove", finger, { passive: true }); addEventListener("touchend", lifted, { passive: true }); addEventListener("touchcancel", lifted, { passive: true });
document.addEventListener("mouseleave", lifted);

addEventListener("scroll", wake, { passive: true }); document.addEventListener("visibilitychange", wake);
let rt = 0; const again = () => { clearTimeout(rt); rt = setTimeout(() => { if (engine) { measure(); relief(); wake(); } }, 160); };
addEventListener("resize", again); if (window.ResizeObserver) { const o = new ResizeObserver(again); o.observe(reels); o.observe(hero); }
new MutationObserver(() => { if (engine && !landing()) end(); else if (!engine && !gaveUp && landing()) start(); }).observe(body, { attributes: true, attributeFilter: ["class"] });
if (reduce.addEventListener) reduce.addEventListener("change", () => { if (reduce.matches && engine) quit(); });
start();
