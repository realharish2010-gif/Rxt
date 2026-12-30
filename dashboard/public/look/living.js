// Starts the living lines of the landing page. The opening itself stays as it was printed (look/opening.js): nothing is drawn in 3D there. When it has
// settled and nobody is scrolling, or at the latest when the green sheet is about to show, this file puts the engraving engine (look/engraving.js)
// behind the words of that sheet and hands the sheets further down to look/sheets.js.
// Decoration only: it never takes a tap, a scroll or the keyboard, rests when it can't be seen, and gives up its memory far away and when you sign in.
// A device that can't draw the lines, or not smoothly, keeps the page's own drawings.
import { engraving, BEATS } from "/look/engraving.js";
import { strands, loose, smooth } from "/look/scenes.js";

const body = document.body, root = document.documentElement, reels = document.querySelector(".reels"), more = document.querySelector(".hero-more");
const reduce = matchMedia("(prefers-reduced-motion: reduce)"), clamp = (v, a, b) => Math.min(b, Math.max(a, v)), landing = () => body.classList.contains("landing");
const SHARP = [1, 0.8, 0.66];                   // a slow device walks down these, then draws every other frame, then keeps the page's own drawings
let S = null, raf = 0, level = 0, gaveUp = false, waiting = 0;

// ------------------------------------------------------------ when: the page comes first
function soon() {
  if (S || gaveUp || waiting || reduce.matches || !landing() || !reels || !more) return;
  let still = 0, was = -1; const born = performance.now();
  waiting = setInterval(() => {
    if (!landing()) { clearInterval(waiting); waiting = 0; return; }
    const y = scrollY, up = !root.classList.contains("loader-on") || root.classList.contains("loader-done"); still = y === was ? still + 1 : 0; was = y; if (!up) return;
    const sheet = (small() ? more : reels).getBoundingClientRect().top;
    if (performance.now() - born > 2800 && still > 2 || sheet < innerHeight * 1.15) { clearInterval(waiting); waiting = 0; start(); }
  }, 140);
}
const small = () => matchMedia("(max-width: 900px)").matches;
function start() {
  if (S || gaveUp || !landing()) return;
  const phone = small(), host = phone ? more : reels, canvas = document.createElement("canvas"); canvas.className = "lines"; canvas.setAttribute("aria-hidden", "true"); host.prepend(canvas);
  let engine = null;
  try {
    engine = engraving(canvas, { plate: true, lines: phone ? 12 : 90, points: phone ? 160 : 420, live: 2, beats: Array.from({ length: BEATS }, () => [0, 0]), inks: ["#1c7a55", "#0b4a33", "#e3bd6c", "#2f8f68"], red: "#9c3f27", note: "#e2d7bc" });
  } catch (e) { engine = null; }
  if (!engine) { canvas.remove(); gaveUp = true; if (window.rxtStatues) window.rxtStatues(); return; }
  S = { phone, host, canvas, engine, ready: false, w: 0, h: 0, time: 3, last: 0, y: -1, hand: [0, 0, 0], want: 0, checked: 0, met: 0, gaps: [], idle: 0, odd: false };
  canvas.addEventListener("webglcontextlost", (e) => { e.preventDefault(); if (S) quit(); });
  const go = () => { if (S) { S.ready = true; wake(); } }; engine.ready.then(go, go); measure();
  import("/look/sheets.js").then((m) => { if (S) m.start(level); return import("/look/sculptures.js"); }).then((m) => { if (S) m.start(level); }).catch(() => {});       // and with it the lines of every sheet further down, and the sculptures
}
function end() { cancelAnimationFrame(raf); raf = 0; const was = S; S = null; if (was) { try { was.engine.end(); } catch (e) {} was.canvas.remove(); } }       // signed in, or giving up: nothing stays behind
function quit() { gaveUp = true; S.quitting = true; cancelAnimationFrame(raf); S.canvas.classList.add("leaving"); setTimeout(end, 700); }

// ------------------------------------------------------------ where: measured from the top of the sheet
function measure() {
  if (!S) return; const y = scrollY, b = S.host.getBoundingClientRect(); S.W = root.clientWidth; S.H = innerHeight; S.sheet = { y: b.top + y, h: b.height }; S.over = S.phone ? 0 : Math.round(S.H * 0.3);
  const h = S.phone ? Math.round(b.height) : S.H + 2 * S.over, dpr = Math.max(1, Math.min(2, devicePixelRatio || 1) * SHARP[level]);
  if (S.w !== S.W || S.h !== h || S.dpr !== dpr) { S.w = S.W; S.h = h; S.dpr = dpr; S.canvas.style.height = h + "px"; S.engine.size(S.W, h, dpr, S.H); }
  S.quiet = []; if (S.phone) clear(".hero-more > :is(.badge, .lede, .rx-meta, .scroll-cue)", 5, 4, 20); else { clear(".reels-head h2 .line, .reels-head h2 .cut, .reels-head p", 5, 4, 26); clear(".statue--reel", 0, 0, 90); shelf(); }
}
function clear(sel, dx, dy, soft, shelf) {
  [].forEach.call(document.querySelectorAll(sel), (el) => {
    const b = el.getBoundingClientRect(); if (b.width < 4 || b.height < 4) return; let l = b.left - dx, r = b.right + dx;
    if (!shelf) { if (l < 52) l = -80; if (r > S.W - 52) r = S.W + 80; }                    // no loose ends between a word and the edge of the screen
    S.quiet.push({ x: l, y: b.top + scrollY - S.sheet.y - dy, w: r - l, h: b.height + 2 * dy, soft, shelf });
  });
}
function shelf() { S.quiet = S.quiet.filter((q) => !q.shelf); clear(".reel-card.is-now, .reel-card.is-now .reel-info, .reels-nav", 8, 6, 30, true); }       // the Reel in the middle and its words change as the strip is turned

// ------------------------------------------------------------ the loop: it runs only while that sheet shows
function wake() { if (S && S.ready && !raf && !S.quitting && !document.hidden && landing()) { S.last = 0; raf = requestAnimationFrame(frame); } }
function frame(now) {
  raf = 0; if (!S || S.quitting || document.hidden) return; if (!landing()) return end();
  const y = scrollY, { W, H, sheet } = S, far = y > sheet.y + sheet.h + H * 1.6;
  if (far !== !!S.far) { S.far = far; if (far) { S.w = S.h = S.dpr = 1; S.engine.size(1, 1, 1, H); } else measure(); }                                // a long way down the page it gives back its memory
  if (y + H < sheet.y || y > sheet.y + sheet.h) { S.last = 0; return; }
  const gap = S.last ? now - S.last : 16.7, dt = clamp(gap / 1000, 0, 0.05), scrolled = y !== S.y; S.last = now; S.y = y; S.idle = scrolled ? 0 : S.idle + dt; S.time += dt; S.odd = !S.odd; if (!S.met) S.met = now;
  const busy = scrolled || now - S.met < 700 || S.idle < 0.3 || S.hand[2] > 0.01 || S.want > 0;
  if (!busy && (reels.classList.contains("is-playing") || S.idle > 6)) { S.gaps.length = 0; return; }          // while a Reel plays, or nothing has moved for a while, the lines lie still
  raf = requestAnimationFrame(frame); pace(gap); if (!S || S.quitting) return; if (S.odd && (!busy || S.half)) return;             // half the frames are plenty for lines that drift
  if (!S.phone && now - S.checked > 600) { S.checked = now; shelf(); }
  S.hand[2] += (S.want - S.hand[2]) * (1 - Math.exp(-dt / (S.want ? 0.16 : 0.36))); if (S.to) { const k = 1 - Math.exp(-dt / 0.07); S.hand[0] += (S.to[0] - S.hand[0]) * k; S.hand[1] += (S.to[1] - S.hand[1]) * k; }
  const all = { W, H, tall: sheet.h, time: S.time, alpha: smooth(0, 0.6, (now - S.met) / 1000), glint: 0.5 + 0.5 * Math.sin(y / H * 1.7 + S.time * 0.12), hand: [S.hand[0], S.hand[1] + y - sheet.y, S.hand[2]] };
  if (S.phone) loose(S.engine.set, Object.assign(all, { quiet: S.quiet, read: clamp((y + H - sheet.y) / (sheet.h + H * 0.5), 0, 1) }));
  else {                                        // on a computer the canvas is a window that slides down the sheet with the reader
    const top = clamp(y - sheet.y - S.over, 0, Math.max(0, sheet.h - S.h)), from = y - sheet.y - S.over;
    strands(S.engine.set, Object.assign(all, { quiet: S.quiet.filter((q) => q.y + q.h > from && q.y < from + H + 2 * S.over), come: clamp((y + H - sheet.y) / H, 0, 3) }));
    S.engine.set.uFrom.value.set(top, S.h); S.canvas.style.transform = `translateY(${top}px)`;
  }
  S.engine.draw(false);
}
// slower than it should be: a little less sharp, then half the frames, then none. If less work changes nothing, the phone is holding every page to that pace
// (a battery saver does), and the drawing stays as it is
function pace(gap) {
  if (gap > 200 || performance.now() - S.met < 1200) { S.gaps.length = 0; return; } S.gaps.push(gap); if (S.gaps.length < 30) return;
  const mean = S.gaps.reduce((a, b) => a + b, 0) / S.gaps.length, before = S.mean; S.gaps.length = 0; S.mean = mean; if (S.capped || mean < 22) return;
  if (before && S.lowered && mean > before * 0.9 && mean < 40) { S.capped = true; return; } S.lowered = true;
  if (level < SHARP.length - 1) { level++; measure(); } else if (!S.half) S.half = true; else if (mean > 45) quit();
}

// ------------------------------------------------------------ on a computer the lines step round the mouse
addEventListener("pointermove", (e) => { if (S && !S.phone && e.pointerType === "mouse") { S.to = [e.clientX, e.clientY]; if (!S.want && S.hand[2] < 0.05) { S.hand[0] = e.clientX; S.hand[1] = e.clientY; } S.want = 0.8; clearTimeout(S.rest); S.rest = setTimeout(() => { if (S) S.want = 0; }, 1400); wake(); } }, { passive: true });
document.addEventListener("mouseleave", () => { if (S) S.want = 0; });
addEventListener("scroll", wake, { passive: true }); document.addEventListener("visibilitychange", wake);
let rt = 0; const again = () => { clearTimeout(rt); rt = setTimeout(() => { if (!S) return; if (small() !== S.phone) { end(); return start(); } measure(); wake(); }, 160); };      // turned on its side: a drawing of its own
addEventListener("resize", again); if (window.ResizeObserver) { const o = new ResizeObserver(again); o.observe(reels); o.observe(more); }
new MutationObserver(() => { if (S && !landing()) end(); else if (!S && landing()) soon(); }).observe(body, { attributes: true, attributeFilter: ["class"] });
if (reduce.addEventListener) reduce.addEventListener("change", () => { if (reduce.matches && S) quit(); });
soon();
