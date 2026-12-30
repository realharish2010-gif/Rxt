// The living lines on the sheets below the opening: reads the page, works out how far each scene has come, and hands the numbers to look/patterns.js.
// Started by look/living.js once the opening has settled, on devices that draw it well. Decoration only: it never takes a tap, a scroll or the keyboard.
//   weights   the five rosettes of the formula wind up from bands of line, then the page's own drawings take over (sections.css, .is-lathed)
//   routine   a pattern for each step locks in behind the post
//   hands     lines gather into the rosette behind the hands
//   note      the last rosette, and the whole banknote round it
// Two canvases do all four: weights and hands share one, routine and note the other, because those two are never near each other. Each lies on the sheet
// it draws on, so the browser scrolls lines and words as one piece, and it gives back its memory when the reader is far away.
import { lathe } from "/zz-lathe.js";
import * as real from "/look/patterns.js";
const plain = (o) => JSON.parse(JSON.stringify(o, (k, v) => (v instanceof Element ? undefined : typeof v === "number" ? Math.round(v * 1e4) / 1e4 : v)));
const draw = Object.assign({}, real); ["weights", "routine", "hands", "note"].forEach((n) => { draw[n] = (E, s) => { window.zz.now = n; window.zz.rec[n] = { s: plain(s), size: E.set.uSize.value.toArray(), dpr: E.set.uDpr.value }; real[n](E, s); }; });
import { flat } from "/look/banknote.js";
import { up } from "/zz-sculptures.js";

const { smooth } = draw, body = document.body, root = document.documentElement, $ = (s, el) => (el || document).querySelector(s), all = (s, el) => [].slice.call((el || document).querySelectorAll(s));
const clamp = (v, a, b) => Math.min(b, Math.max(a, v)), landing = () => body.classList.contains("landing"), SHARP = [1, 0.8, 0.66];
const formula = $(".chapter--formula"), printing = $(".printing"), handover = $(".chapter--handover"), cta = $(".chapter--cta");
let P = null, raf = 0, level = 0, gaveUp = false;

// ------------------------------------------------------------ the four scenes. place() measures (page pixels, from the top of the page) and answers the size of the canvas;
// step() answers true while something is still moving by itself; it draws only when there is something to see
const scenes = {
  weights: {
    press: "a", el: formula, host: formula, tall: 1.0,
    place(m) {
      const box = $(".weights", formula), b = m.at(box), top = b.y - (m.phone ? 30 : b.h * 0.1), h = b.y + b.h + 10 - top;
      this.list = all(".den", box).map((d, i) => { const r = m.at($("dd", d)), R = r.w * 0.54, x = r.x + r.w * 0.5, y = r.y + r.h * 0.5; return { d, x, y: y - top, abs: y, R, side: !m.phone || !i || x > m.W / 2 ? 1 : -1, was: -1 }; });
      return { x: 0, y: top - m.at(formula).y, w: m.W, h, abs: top };
    },
    step(y, H, E) {
      let live = false;
      this.list.forEach((d, i) => {
        d.k = clamp((H * (P.phone ? 1.06 : 1.1) - (d.abs - y) - (P.phone ? 0 : i * H * 0.045)) / (H * (P.phone ? 0.6 : 0.52)), 0, 1); if (d.k > 0 && d.k < 1) live = true;
        const rest = smooth(0.945, 0.98, d.k).toFixed(3); if (rest !== d.rest) { d.rest = rest; d.d.style.setProperty("--rest", rest); }
      });
      if (live || this.drawn) { draw.weights(E, { list: this.list }); E.draw("weights"); } this.drawn = live;
      return false;
    },
    leave() { this.list && this.list.forEach((d) => { d.d.style.removeProperty("--rest"); d.rest = null; }); },
  },
  routine: {
    press: "b", el: printing, tall: 0.9,
    get host() { let h = $(".lathe-bed", printing); if (!h) { h = document.createElement("div"); h.className = "lathe-bed"; h.setAttribute("aria-hidden", "true"); printing.prepend(h); } return h; },
    place(m) {
      const bed = $(".bed", printing), b = m.at(bed), proof = $(".proof", bed), tall = proof.offsetHeight; this.tops = all(".steps-list li", printing).map((li) => m.at(li).y);
      all(".steps-list li", printing).forEach((li) => { const a = li.firstElementChild.getBoundingClientRect(), z = $(".step-link", li).getBoundingClientRect(); li.style.setProperty("--say-top", li.firstElementChild.offsetTop + "px"); li.style.setProperty("--say", z.bottom - a.top + "px"); });   // the clear patch behind each step's words is as tall as they are
      this.bed = tall; const top = m.phone ? bed.offsetHeight - 30 : -(m.H - bed.offsetHeight) / 2, h = m.phone ? m.H - 62 - top : m.H;
      this.at = [m.W / 2, m.phone ? 14 + tall / 2 - top : bed.offsetHeight / 2 - top];
      return { x: 0, y: top, w: m.W, h, abs: b.y + top, sticky: true };
    },
    step(y, H, E, time) {
      const k = this.tops.map((t) => (P.phone ? smooth(H, H * 0.62, t - y) : smooth(H * 0.62, H * 0.06, t - y)));
      draw.routine(E, { k, at: this.at, bed: this.bed, time, phone: P.phone, alpha: 1 - 0.66 * up() }); E.draw("routine"); return true;        // it steps back while a line sculpture stands beside the post
    },
  },
  hands: {
    press: "a", el: handover, host: $(".handover-art"), tall: 1,
    place(m) {
      const pic = $(".handover-rosette"), b = m.at(handover), w = pic.offsetWidth, h = w * 1.12, mid = pic.offsetTop; this.R = m.phone ? Math.min(w / 2, m.W * 0.44) * 0.98 : w / 2 * 0.98; this.abs = b.y; this.span = Math.max(1, b.h - m.H);
      this.at = [m.W / 2, h / 2]; return { x: 0, y: mid - h / 2, w: m.W, h, abs: b.y, sticky: true };
    },
    step(y, H, E) {
      const p = clamp((y - this.abs) / this.span, 0, 1), q = clamp(p / 0.72, 0, 1), t = q < 0.5 ? 4 * q * q * q : 1 - Math.pow(-2 * q + 2, 3) / 2;                 // the same clock as handover.js
      draw.hands(E, { at: this.at, R: this.R * (0.7 + 0.3 * p), p, t, s: clamp((p - 0.66) / 0.12, 0, 1) }); E.draw("hands"); return false;
    },
  },
  note: {
    press: "b", el: cta, host: cta, tall: 1,
    place(m) {
      const b = m.at(cta), t = m.at($(".cta-title", cta)), a = m.at($(".cta-actions", cta)), top = t.y, bottom = a.y + a.h, wide = Math.max(t.w, all("a", cta).reduce((w, x) => Math.max(w, x.offsetWidth), 0));
      this.abs = b.y; this.mid = (top + bottom) / 2; const d = this.dim = draw.measureNote(m.W, 2 * Math.max(this.mid - b.y, b.y + b.h - this.mid), m.H, [wide, bottom - top], m.phone); this.at = [m.W / 2, this.mid - b.y]; this.fresh = true;
      return { x: 0, y: 0, w: m.W, h: b.h, abs: b.y };
    },
    print(E) {
      const d = this.dim, q = 1.14, css = getComputedStyle(root), face = (n) => css.getPropertyValue(n).trim(), W = d.note[0] * 2, H = d.note[1] * 2; this.fresh = false;
      E.print("note", flat(W, H, Math.min(P.phone ? 2.6 : 2.2, 2048 / Math.max(W, H)), P.phone, d.border, d.corner, d.set, { shape: d.shape, oval: [0, 1].map((n) => d.words[n] + (d.note[n] - d.rim[n] - d.words[n]) * q), cut: "400 $px " + face("--face-cut"), data: "500 $px " + face("--face-data"), italic: "italic 400 $px " + face("--face-text") }));
    },
    step(y, H, E, time) {
      if (this.fresh) this.print(E);
      const top = (this.abs - y) / H, rest = (this.mid - this.abs) / H - 0.5 - (P.phone ? 0.035 : 0.036), gather = clamp((0.92 - top) / 0.62, 0, 1), back = clamp((0.44 - top) / (0.44 + rest), 0, 1), over = clamp((-top - rest) / 0.2, 0, 1), b = back * back * (3 - 2 * back);
      const [mx, my] = P.mouse, sway = Math.sin(time * 0.45), d = this.dim, k = P.phone ? 0.8 : 1;
      const lean = [k * (-0.12 + 0.03 * sway * b + 0.05 * over) - my * 0.05, k * (0.05 + 0.05 * b + 0.035 * Math.cos(time * 0.37) * b - 0.05 * over) + mx * 0.08, -0.026 + 0.012 * over];
      draw.note(E, Object.assign({}, d, { at: this.at, phone: P.phone, gather: gather * gather * (3 - 2 * gather), back: b, lean, time, turn: (0.9 - top) * 0.5, glint: -1.9 + 2.2 * b + lean[1] * 7 + 0.15 * sway, ring: smooth(0.12, 0.96, back), alpha: 1 }));
      if (window.rxtThread) window.rxtThread.join(draw.ringStart(E, Object.assign({ at: this.at, phone: P.phone }, d)), clamp((0.86 - top) / 0.44, 0, 1));
      E.draw("note"); return true;
    },
    leave() { if (window.rxtThread) window.rxtThread.join(null); },
  },
};

// ------------------------------------------------------------ the two canvases
function press(name, first) {
  const canvas = document.createElement("canvas"), mine = Object.keys(scenes).filter((k) => scenes[k].press === name); canvas.className = "lines lathe"; canvas.setAttribute("aria-hidden", "true");
  scenes[first].host.prepend(canvas); let engine = null;
  try { engine = lathe(canvas, { sets: Object.fromEntries(mine.map((k) => [k, draw.SETS[k](P.phone)])) }); } catch (e) { engine = null; }
  if (!engine) { canvas.remove(); return null; }
  const L = { canvas, engine, ready: false, on: null, w: 0, h: 0 };
  canvas.addEventListener("webglcontextlost", (e) => { e.preventDefault(); if (P) quit(); });
  const go = () => { L.ready = true; wake(); }; engine.ready.then(go, go); return L;
}
function seat(L, name) {                                   // the canvas moves to this scene's sheet
  const s = scenes[name]; if (L.on === name && !L.stale) return; L.stale = false;
  if (L.on !== name) { if (L.on) lift(L); s.host.prepend(L.canvas); L.on = name; L.since = 0; }
  const b = s.box, c = L.canvas.style; c.left = b.x + "px"; c.top = b.y + "px"; c.width = b.w + "px"; c.height = b.h + "px";
  const most = P.phone ? 1.7e6 : 3.4e6, dpr = Math.max(1, Math.min(2, devicePixelRatio || 1, Math.sqrt(most / (b.w * b.h))) * SHARP[level]);
  if (L.w !== b.w || L.h !== b.h || L.dpr !== dpr) { L.w = b.w; L.h = b.h; L.dpr = dpr; L.engine.size(b.w, b.h, dpr); }
}
function lift(L) { const s = scenes[L.on]; s.el.classList.remove("is-lathed"); if (s.leave) s.leave(); L.on = null; }
function away(L) { lift(L); L.w = 1; L.h = 1; L.dpr = 1; L.engine.size(1, 1, 1); }                // far from both its sheets: it gives back its memory

function measure() {
  if (!P) return; const y = scrollY; P.W = root.clientWidth; P.H = innerHeight; const m = { W: P.W, H: P.H, phone: P.phone, at: (el) => { const b = el.getBoundingClientRect(); return { x: b.left, y: b.top + y, w: b.width, h: b.height }; } };
  Object.keys(scenes).forEach((k) => { const s = scenes[k], b = m.at(s.el); s.from = b.y; s.to = b.y + b.h; s.box = s.place(m); }); ["a", "b"].forEach((n) => { if (P[n]) P[n].stale = true; });
}
export function start(sharp) {
  if (P || gaveUp || !landing() || !formula || !printing || !handover || !cta) return;
  level = sharp || 0; P = { phone: matchMedia("(max-width: 900px)").matches, time: 0, last: 0, y: -1, idle: 0, gaps: [], mouse: [0, 0], want: [0, 0], a: undefined, b: undefined }; root.classList.add("lathe-on");       // sections.js leaves the last rosette to this file
  measure(); wake();
}
function end() {
  cancelAnimationFrame(raf); raf = 0; const was = P; P = null; root.classList.remove("lathe-on"); if (!was) return;
  [was.a, was.b].forEach((L) => { if (!L) return; if (L.on) lift(L); try { L.engine.end(); } catch (e) {} L.canvas.remove(); });
}
function quit() { gaveUp = true; end(); if (window.rxtFinale) window.rxtFinale(); }                // too slow, or the graphics chip gave out: the page's own drawings are all still there

// ------------------------------------------------------------ the loop
function wake() { if (P && !raf && !document.hidden && landing()) { P.last = 0; raf = requestAnimationFrame(frame); } }
function frame(now) {
  raf = 0; if (!P || document.hidden) return; if (!landing()) return end();
  const y = scrollY, H = P.H, gap = P.last ? now - P.last : 16.7, dt = clamp(gap / 1000, 0, 0.05), scrolled = y !== P.y; P.last = now; P.y = y; P.idle = scrolled ? 0 : P.idle + dt;
  let own = false, seen = false; const [mx, my] = P.mouse; P.mouse = [0, 1].map((i) => P.mouse[i] + (P.want[i] - P.mouse[i]) * (1 - Math.exp(-dt / 0.14))); const hand = Math.abs(mx - P.want[0]) + Math.abs(my - P.want[1]) > 0.004;
  P.odd = !P.odd; const skip = P.odd && !scrolled && !hand || P.half && P.odd; if (!skip) P.time = 3;
  ["a", "b"].forEach((n) => {
    const mine = Object.keys(scenes).filter((k) => scenes[k].press === n), dist = (k) => Math.max(scenes[k].from - (y + H), y - scenes[k].to, 0), k = mine.sort((p, q) => dist(p) - dist(q))[0], d = dist(k);
    if (d > H * 1.4) { if (P[n] && P[n].on && d > H * 2) away(P[n]); return; }
    if (P[n] === undefined) P[n] = press(n, k); const L = P[n]; if (!L || !L.ready) return;
    seat(L, k); if (d > 0) return;
    const s = scenes[k]; seen = true; if (skip && L.since > 1) { own = own || s.own; return; }
    s.own = s.step(y, H, L.engine, P.time); own = own || s.own; if (++L.since === 1) s.el.classList.add("is-lathed");       // the page's own drawing steps back in the same moment
  });
  if (P && P.a === null && P.b === null) return quit();
  if (seen) pace(gap); if (!P) return;
  if (seen && (hand || own && P.idle < 9)) raf = requestAnimationFrame(frame);                    // after a while without a touch the lines lie still
}
function pace(gap) {                                       // the same steps down as in look/living.js: less sharp, half the frames, then the page's own drawings
  if (gap > 200 || gap === 16.7) { P.gaps.length = 0; return; } P.gaps.push(gap); if (P.gaps.length < 30) return;
  const mean = P.gaps.reduce((a, b) => a + b, 0) / P.gaps.length, before = P.mean; P.gaps.length = 0; P.mean = mean; if (P.capped || mean < 22) return;
  if (before && P.lowered && mean > before * 0.9 && mean < 40) { P.capped = true; return; } P.lowered = true;
  if (level < SHARP.length - 1) { level++; ["a", "b"].forEach((n) => { if (P[n]) P[n].stale = true; }); } else if (!P.half) P.half = true; else if (mean > 45) quit();
}

addEventListener("scroll", wake, { passive: true }); document.addEventListener("visibilitychange", wake);
addEventListener("pointermove", (e) => { if (P && e.pointerType === "mouse") { P.want = [e.clientX / P.W * 2 - 1, e.clientY / P.H * 2 - 1]; P.idle = Math.min(P.idle, 6); if (P.y > cta.offsetTop - P.H) wake(); } }, { passive: true });
let rt = 0; const again = () => { clearTimeout(rt); rt = setTimeout(() => { if (!P) return; if (matchMedia("(max-width: 900px)").matches !== P.phone) { end(); return start(level); } measure(); wake(); }, 170); };
addEventListener("resize", again); if (window.ResizeObserver) new ResizeObserver(again).observe($("main.hero"));
new MutationObserver(() => { if (P && !landing()) end(); else if (!P && landing()) start(level); }).observe(body, { attributes: true, attributeFilter: ["class"] });
