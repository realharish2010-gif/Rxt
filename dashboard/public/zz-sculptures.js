// The line sculptures on the page: reads where their places are (.statue in index.html), works out how far each one has come with the scroll, and hands
// that to look/statues.js. Started by look/living.js after everything else. Decoration only: it never takes a tap, a scroll or the keyboard.
//   reel      under the Reels: the gullak, or the umbrella while "The pool pass" is the Reel in the middle
//   approve   beside step 3: the stamp
//   learn     beside step 4: Buddy and the coins
// One canvas does all three, because only one of them is ever on the screen. It lies in its place on the sheet, so the browser scrolls it with the words,
// and it gives back its memory when the reader is far away. Without it the same things stand there as still pictures (look/statues/*.webp).
import { sculptor } from "/zz-sculptor.js";
import * as real from "/look/statues.js";
const act = Object.assign({}, real); ["reel", "approve", "learn"].forEach((n) => { act[n] = (E, s) => { window.zz.now = n; window.zz.rec[n] = { s: JSON.parse(JSON.stringify(s)), size: E.set.uSize.value.toArray(), dpr: E.set.uDpr.value }; real[n](E, s); }; });

const { smooth } = act, body = document.body, root = document.documentElement, clamp = (v, a, b) => Math.min(b, Math.max(a, v));
const landing = () => body.classList.contains("landing"), SHARP = [1, 0.8, 0.66], RAIN = /pool|umbrella|rain|monsoon/i;
let P = null, raf = 0, level = 0, gaveUp = false, risen = 0;
export const up = () => risen;                             // how much of a sculpture stands now: the pattern behind the post steps back for it (look/sheets.js)

const at = (el) => { const b = el.getBoundingClientRect(); return { x: b.left, y: b.top + scrollY, w: b.width, h: b.height }; };
// each place: from and to are the scroll positions between which it plays · size: how large the thing is · rest, side: how far below and beside the middle of its stage it stands, clear of the gold thread
const places = {
  reel: { play(b, H) { return [b.y + b.h / 2 - H, b.y + b.h / 2 - H * 0.1]; }, size: (w, h) => Math.min(w * 0.36, h * 0.295, 250), rest: 0.03 },
  approve: { play(b, H, i, phone) { return phone ? [b.y - H * 0.94, b.y + b.h - i.h - 62 - H * 0.36] : [b.y - H * 0.42, b.y + H * 0.47]; }, size: (w, h, phone) => Math.min(w * (phone ? 0.36 : 0.338), h * 0.35, 230), rest: 0.05, side: (phone) => (phone ? -0.045 : -0.13) },
  learn: { play(b, H, i, phone) { return phone ? [b.y - H * 0.94, b.y + b.h - i.h - 62 - H * 0.36] : [b.y - H * 0.34, b.y + H * 0.42]; }, size: (w, h, phone) => Math.min(w / (phone ? 4.25 : 4.6), h * 0.36, 190), rest: 0.02, side: (phone) => (phone ? -0.02 : 0.034) },
};
function measure() {
  if (!P) return; P.W = root.clientWidth; P.H = innerHeight;
  Object.keys(places).forEach((k) => {
    const s = places[k], el = s.el = s.el || document.querySelector(".statue--" + k), i = el && el.firstElementChild; if (!el || !i || i.offsetHeight < 150 || i.offsetWidth < 200) { s.on = false; return; }
    const b = at(el), w = i.offsetWidth, h = i.offsetHeight; s.on = true; s.box = b; s.stage = i; s.w = w; s.h = h; [s.from, s.to] = s.play(b, P.H, { h }, P.phone); s.top = b.y; s.end = b.y + b.h; s.big = s.size(w, h, P.phone); s.off = s.side ? s.side(P.phone) : 0;
  });
  P.stale = true;
}
export function start(sharp) {
  if (P || gaveUp || !landing()) return; level = sharp || 0;
  P = { phone: matchMedia("(max-width: 900px)").matches, time: 0, last: 0, y: -1, idle: 0, gaps: [], mouse: 0, want: 0, engine: null, on: null, w: 0, h: 0, other: 0 }; measure(); wake();
}
function end() { cancelAnimationFrame(raf); raf = 0; const was = P; P = null; risen = 0; root.classList.remove("statues-on"); if (was && was.engine) { try { was.engine.end(); } catch (e) {} was.canvas.remove(); } }
function quit() { gaveUp = true; end(); if (window.rxtStatues) window.rxtStatues(); }         // too slow, or the graphics chip gave out: still pictures from now on (look/sections.js)
function press() {
  const canvas = P.canvas = document.createElement("canvas"); canvas.className = "lines statue-lines"; canvas.setAttribute("aria-hidden", "true"); let engine = null;
  try { engine = sculptor(canvas, act.LOOK); } catch (e) { engine = null; } if (!engine) return false;
  canvas.addEventListener("webglcontextlost", (e) => { e.preventDefault(); if (P) quit(); }); P.engine = engine; P.kits = {}; root.classList.add("statues-on"); return true;
}
// a sculpture is worked out when the reader comes near, a few thousandths of a second at a time
function carve(name) {
  if (P.kits[name]) return; const me = P, kit = P.kits[name] = { ready: false }, work = act.carve(name, P.phone);
  const go = () => { if (P !== me) return; const t = performance.now(); let q; do { q = work.next(); } while (!q.done && performance.now() - t < 5); if (!q.done) return setTimeout(go, 8); const done = () => { if (P === me) { kit.ready = true; wake(); } }; me.engine.ready(name, q.value).then(done, done); };
  go();
}
function seat(name) {
  const s = places[name]; if (P.on === name && !P.stale) return; P.stale = false; if (P.on !== name) { s.stage.appendChild(P.canvas); P.on = name; }
  const most = P.phone ? 1.5e6 : 2.4e6, dpr = Math.max(1, Math.min(P.phone ? 2.5 : 2, devicePixelRatio || 1, Math.sqrt(most / (s.w * s.h))) * SHARP[level]); P.canvas.style.width = s.w + "px"; P.canvas.style.height = s.h + "px";
  if (P.w !== s.w || P.h !== s.h || P.dpr !== dpr) { P.w = s.w; P.h = s.h; P.dpr = dpr; P.engine.size(s.w, s.h, dpr); }
}

function wake() { if (P && !raf && !document.hidden && landing()) { P.last = 0; raf = requestAnimationFrame(frame); } }
function frame(now) {
  raf = 0; if (!P || document.hidden) return; if (!landing()) return end();
  const y = scrollY, H = P.H, gap = P.last ? now - P.last : 16.7, dt = clamp(gap / 1000, 0, 0.05), scrolled = y !== P.y; P.last = now; P.y = y; P.idle = scrolled ? 0 : P.idle + dt; P.odd = !P.odd;
  const m = P.mouse; P.mouse += (P.want - P.mouse) * (1 - Math.exp(-dt / 0.18)); const hand = Math.abs(m - P.mouse) > 0.0008; let name = null, best = 1e9;
  Object.keys(places).forEach((k) => { const s = places[k]; if (!s.on) return; const d = Math.max(s.from - y, y - s.to, 0); if (d < best) { best = d; name = k; } });
  if (!name || best > H * 1.6) { if (P.engine && P.w > 1 && best > H * 2.2) { P.w = P.h = 1; P.on = null; P.engine.size(1, 1, 1); } risen = 0; return; }        // far from all of them: it gives back its memory
  if (!P.engine && !press()) return quit(); carve(name); if (!P.kits[name].ready) return;
  const s = places[name], k = (y - s.from) / (s.to - s.from); seat(name);
  if (k <= 0 || k >= 1) { if (P.drawn) { P.drawn = false; P.engine.set.uAlpha.value = 0; P.engine.draw(); } risen = 0; return; }
  // the Reel in the middle decides which of the two it is
  let turning = false; if (name === "reel") { if (now - (P.asked || 0) > 220) { P.asked = now; const t = document.querySelector(".reel-card.is-now .reel-title"); P.rain = !!t && RAIN.test(t.textContent) ? 1 : 0; } if (!P.drawn) P.other = P.rain; const d = P.rain - P.other; if (d) { turning = true; P.other = Math.abs(d) < dt / 1.1 ? P.rain : P.other + Math.sign(d) * dt / 1.1; } }
  const lively = scrolled || hand || turning; if (P.idle < 9 || lively) raf = requestAnimationFrame(frame); pace(gap); if (!P) return;                       // after a while without a touch it stands still
  if (P.odd && P.drawn && (!lively || P.half)) return; P.time = 3;
  act[name](P.engine, { k, W: s.w, H: s.h, at: [s.w * (0.5 + s.off), s.h * (0.5 + s.rest)], size: s.big, phone: P.phone, time: P.time, mouse: P.mouse, other: smooth(0, 1, P.other) }); P.engine.draw(); P.drawn = true; risen = P.engine.set.uRise.value;
}
function pace(gap) {                                       // the same steps down as in look/living.js: less sharp, half the frames, then the still pictures
  if (gap > 200 || gap === 16.7) { P.gaps.length = 0; return; } P.gaps.push(gap); if (P.gaps.length < 30) return;
  const mean = P.gaps.reduce((a, b) => a + b, 0) / P.gaps.length, before = P.mean; P.gaps.length = 0; P.mean = mean; if (P.capped || mean < 22) return;
  if (before && P.lowered && mean > before * 0.9 && mean < 40) { P.capped = true; return; } P.lowered = true;
  if (level < SHARP.length - 1) { level++; P.stale = true; } else if (!P.half) P.half = true; else if (mean > 45) quit();
}

addEventListener("scroll", wake, { passive: true }); document.addEventListener("visibilitychange", wake);
addEventListener("pointermove", (e) => { if (P && e.pointerType === "mouse") { P.want = e.clientX / P.W * 2 - 1; if (P.drawn) { P.idle = Math.min(P.idle, 6); wake(); } } }, { passive: true });
document.querySelectorAll(".reels-nav, .reels-rail").forEach((el) => ["click", "pointerup", "touchend", "keyup"].forEach((n) => el.addEventListener(n, () => { if (P && P.on === "reel") { P.idle = 0; wake(); } }, { passive: true })));       // turning the strip can change the sculpture under it
let rt = 0; const again = () => { clearTimeout(rt); rt = setTimeout(() => { if (!P) return; if (matchMedia("(max-width: 900px)").matches !== P.phone) { end(); return start(level); } measure(); wake(); }, 180); };
addEventListener("resize", again); if (window.ResizeObserver) new ResizeObserver(again).observe(document.querySelector("main.hero"));
new MutationObserver(() => { if (P && !landing()) end(); else if (!P && landing()) start(level); }).observe(body, { attributes: true, attributeFilter: ["class"] });
