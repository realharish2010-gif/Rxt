// "Your reach landscape" on the Overview: puts the drawn land (look/terrain.js) behind its own ruler, days and hours, and lets you travel over it.
//   drag sideways   moves through the days, with a little weight, and comes to rest on a whole day. Up and down always scrolls the page
//   tap             lifts the ridge you touched, runs foil along its edge, brings the ruler to it and shows its number on the card
// Every number and word is app.js's (showLand); this file only draws them. It is fetched when the land is about to be seen, draws only while something
// moves, rests while you type, and gives everything back when you leave the page. Without it the flat chart is shown.
import { shape, at, rows, pen, tip, lifted } from "/look/terrain.js";

const root = document.documentElement, reduce = matchMedia("(prefers-reduced-motion: reduce)"), clamp = (v, a, b) => Math.min(b, Math.max(a, v)), SHARP = [1, 0.8, 0.66], WEEK = ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"], MON = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
const make = (tag, cls, to) => { const e = document.createElement(tag); e.className = cls; if (to) to.appendChild(e); return e; }, line = (to, cls) => { const p = document.createElementNS("http://www.w3.org/2000/svg", "path"); p.setAttribute("class", cls); to.appendChild(p); return p; };
let press = null, S = null, raf = 0, level = 0, weak = false, kept = null, knows = false;       // kept: what the land looked like when the page was last redrawn, so that it goes on from there

// ------------------------------------------------------------ start and end
export function start(el) {
  if (S && S.el === el) return; leave(); if (S) end();
  const box = el.querySelector(".land-draw"), D = el._land; if (!box || !D) return;
  S = { el, box, D, posts: D.posts, max: D.max, front: 0, to: null, speed: 0, rise: 0, turn: 1, come: 0, lift: [0, 0], foil: [0, 0, 0, 0, -9], foilTo: 0, glint: -1e4, pick: null, hot: null, runs: {}, seen: false, W: 0, gaps: [] };
  S.canvas = make("canvas", "land-lines", box);
  S.over = document.createElementNS("http://www.w3.org/2000/svg", "svg"); S.over.setAttribute("class", "land-over"); box.appendChild(S.over);
  S.level = line(S.over, "lo-level"); S.stem = line(S.over, "lo-stem"); S.rule = document.createElementNS("http://www.w3.org/2000/svg", "g"); S.over.appendChild(S.rule); S.ruler = line(S.rule, "lo-ruler");
  S.scale = make("div", "ld-scale", box); S.hours = make("div", "ld-hours", box); S.names = make("div", "ld-days", box); S.hint = make("p", "ld-hint", box); S.hint.innerHTML = "<i></i>Drag sideways for other days"; S.hint.hidden = true;
  gone.observe(document.getElementById("page"), { childList: true }); const me = S;
  // the engine for the graphics chip is a large file: only a device that will use it fetches it
  (able() && !press ? import("/look/ridges.js").then((m) => { press = m.press; }, () => { weak = true; }) : Promise.resolve()).then(() => {
    if (S !== me || !el.isConnected) return; const D = S.D = el._land; S.posts = D.posts; S.max = D.max; S.first = new Date(D.days[0] + "T06:30:00Z").getTime(); tools();
    const last = Math.max(0, D.days.length - 1), g = shape(1000, small(), 0), on = kept && kept.days[0] === D.days[0]; S.front = clamp(on ? kept.front : D.fair ? D.posts.filter((p) => p.state === "in").pop().d + 1 : last, low(g), last);      // it starts at the newest numbers: the days still waiting for theirs are one drag away
    measure(); fill(on ? kept.rows : null); hands(); el._draw = { picked, view, data };
    const go = () => { if (S !== me) return; S.ready = true; if (S.D.at !== null || S.D.day >= 0) choose("quiet"); if (still() || kept) settle(); paint(); watch(); }; S.pen ? go() : S.tool.ready.then(go, go);
  });
}
const small = () => matchMedia("(max-width: 900px)").matches, still = () => reduce.matches, low = (g) => Math.min(Math.max(0, S.D.days.length - 1), g.seen - 1 - 0.35);
const able = () => !weak && !still() && root.classList.contains("lively");
function tools() {
  S.tool = null; const fit = able() && press;
  if (fit) try { S.tool = press(S.canvas); } catch (e) { S.tool = null; }
  if (!S.tool) { if (fit) { const c = make("canvas", "land-lines"); S.canvas.replaceWith(c); S.canvas = c; } S.tool = pen(S.canvas); }
  S.pen = S.tool.kind === "pen"; const me = S, c = S.canvas;
  c.addEventListener("webglcontextlost", (e) => { e.preventDefault(); if (S === me && S.canvas === c) plain(); });
}
function plain() { weak = true; S.tool.end(); const c = make("canvas", "land-lines"); S.canvas.replaceWith(c); S.canvas = c; tools(); S.W = 0; measure(); fill(); paint(); }       // too slow, or the chip let go: the same land in plain lines
function end() { cancelAnimationFrame(raf); raf = 0; if (!S) return; const was = S; S = null; if (was.io) was.io.disconnect(); if (was.ro) was.ro.disconnect(); try { was.tool.end(); } catch (e) {} if (was.el._draw) was.el._draw = null; }
const gone = new MutationObserver(() => leave());
function leave() {                                 // the page was redrawn or left
  if (!S || S.el.isConnected) return; if (S.rows && S.g) kept = { front: Math.round(S.front), days: S.D.days, rows: { data: S.rows.data, P: S.rows.P, D: S.rows.D } }; end(); gone.disconnect();
  if (document.body.dataset.route !== "overview") kept = null;
}

// ------------------------------------------------------------ measuring, and the numbers as ridges
function measure() {
  const W = Math.round(S.box.clientWidth); if (!W || W === S.W) return false; S.W = W; const g = S.g = shape(W, small(), parseFloat(getComputedStyle(S.el.querySelector(".land-say")).paddingLeft) || 20); S.H = g.H;
  S.dark = getComputedStyle(S.el).backgroundColor; const m = /(\d+)[, ]+(\d+)[, ]+(\d+)/.exec(S.dark); if (m) S.tool.dark("#" + m.slice(1, 4).map((x) => Number(x).toString(16).padStart(2, "0")).join(""));
  const dpr = Math.max(1, Math.min(2, devicePixelRatio || 1) * (S.pen ? 1 : SHARP[level])); S.tool.size(g, dpr); S.canvas.style.height = S.box.style.height = g.H + "px"; S.over.setAttribute("viewBox", `0 0 ${W} ${g.H}`);
  const { max, ticks, names } = S.D; let r = `M0 0V${-ticks[ticks.length - 1] / max * g.peak}`; ticks.forEach((v, i) => { const y = -v / max * g.peak; r += `M0 ${y}h${g.small ? 7 : 12}`; if (i && !g.small) r += `M0 ${y + ticks[1] / max * g.peak / 2}h6`; }); S.ruler.setAttribute("d", r);
  S.scale.innerHTML = ticks.map((v, i) => `<span style="top:${-v / max * g.peak}px">${g.small && v >= 1e4 ? v / 1000 + "k" : names[i]}</span>`).join("") + `<em style="top:${-ticks[ticks.length - 1] / max * g.peak - 21}px">people</em>`;
  S.hours.innerHTML = [0, 6, 12, 18, 24].map((h) => { const [x, y] = at(g, h / 24, -g.lip, 0); return `<span style="left:${x}px;top:${y + 7}px">${String(h).padStart(2, "0")}:00</span>`; }).join("");
  S.names.innerHTML = ""; S.pool = Array.from({ length: g.seen + 2 }, () => make("span", "", S.names)); return true;
}
function fill(from) {
  const old = from || S.rows, g = S.g; S.rows = rows(S.D.days, S.posts, S.max, g, old && old.P === g.points ? (data, P) => { for (let k = 0; k < data.length; k += 4) data[k] = old.data[k + 1] || 0; } : null);
  S.changed = !!old && old.P === g.points && S.rows.data.some((v, k) => k % 4 === 0 && Math.abs(v - S.rows.data[k + 1]) > 0.002); S.tool.numbers(S.rows, S.posts, S.max);
  if (S.changed && !still()) { S.turn = 0; run("turn", 900, (k) => { S.turn = 1 - Math.pow(1 - k, 3); }); } else S.turn = 1;
}
// new numbers came in while you were looking: the land changes shape, it does not jump
function data() { if (!S || !S.g) return; const at_ = Math.round(S.front) === S.D.days.length - 1, was = S.D; S.D = S.el._land; S.posts = S.D.posts; S.max = S.D.max; S.first = new Date(S.D.days[0] + "T06:30:00Z").getTime(); if (at_ || S.D.days[0] !== was.days[0]) S.front = S.D.days.length - 1; S.W = 0; measure(); fill(); if (S.ready) { choose("quiet"); settle(); wake(); } }

// ------------------------------------------------------------ choosing a ridge
function choose(how) {
  const D = S.D, p = D.at === null ? null : S.posts[D.at], day = p ? p.d : D.day; S.pick = p ? p.i : null; if (day < 0) return;
  const calm = still() || how === "quiet", lo = low(S.g), hi = D.days.length - 1; if (day > S.front || day < S.front - S.g.seen + 1.6) { S.to = clamp(day > S.front ? day + 1 : day + S.g.seen - 3, lo, hi); if (calm) { S.front = S.to; S.to = null; } }
  const from = S.lift.slice(), H = S.g.small ? 9 : 12; S.foil = [p ? p.min / 1440 : 0.5, 0, day, 1, -9]; S.foilTo = p ? Math.min((S.g.small ? 4.4 : 2.9) / 24, ...S.posts.filter((q) => q.d === day && q !== p && q.state === "in").map((q) => Math.abs(q.min - p.min) / 2880)) : 0.5;
  if (calm) { S.lift = [day, H]; S.foil[1] = S.foilTo; return; }
  // up with a little spring, while the foil runs out from the tip both ways and the light follows it
  run("lift", 420, (k) => { S.lift = [day, H * (1 - Math.pow(1 - k, 3) * Math.cos(k * 5.2))]; if (from[0] !== day && k === 1) S.lift[1] = H; }); run("foil", 460, (k) => { S.foil[1] = S.foilTo * (1 - Math.pow(1 - k, 2.4)); S.foil[4] = -1.3 + 2.6 * k; });
}
function picked(how) { if (S && S.ready) { choose(how); wake(); } }
function view(v) { if (S) { S.box.toggleAttribute("inert", v === "flat"); if (v === "land") { S.W = 0; measure(); if (!still()) { S.rise = 0; run("rise", 760, (k) => { S.rise = k; }); } choose("quiet"); S.stirred = performance.now(); paint(); wake(); } } }

// ------------------------------------------------------------ moving: only while something does
function run(name, ms, f) { S.runs[name] = { t: 0, ms, f }; wake(); }
function wake() { if (S && S.ready && !raf && !document.hidden) { S.last = 0; raf = requestAnimationFrame(frame); } }
function frame(now) {
  raf = 0; if (!S || !S.ready) return; if (!S.el.isConnected) return; const gap = S.last ? now - S.last : 16.7, dt = Math.min(48, gap); S.last = now; let busy = false;
  Object.keys(S.runs).forEach((k) => { const r = S.runs[k]; r.t += dt; const v = clamp(r.t / r.ms, 0, 1); r.f(v); if (v >= 1) delete S.runs[k]; else busy = true; });
  const hi = S.D.days.length - 1, lo = Math.min(low(S.g), hi);
  if (S.drag) busy = true;
  else if (S.to !== null) { const d = S.to - S.front, k = 1 - Math.exp(-dt / 110); S.front += d * k; if (Math.abs(d) < 0.004) { S.front = S.to; S.to = null; } else busy = true; }
  else if (Math.abs(S.speed) > 0.0004) { S.front += S.speed * dt; S.speed *= Math.exp(-dt / 260); if (S.front < lo || S.front > hi || Math.abs(S.speed) < 0.0012) { S.to = clamp(Math.round(S.front + S.speed * 160), Math.ceil(lo), hi); if (S.to - 0.65 <= lo) S.to = lo; S.speed = 0; } busy = true; }
  S.busy = busy; paint(); if (busy) { raf = requestAnimationFrame(frame); pace(gap); } else S.gaps.length = 0;
}
function pace(gap) {                               // slower than it should be: less sharp first, then plain lines
  if (S.pen || gap > 200) return; S.gaps.push(gap); if (S.gaps.length < 40) return; const mean = S.gaps.reduce((a, b) => a + b, 0) / S.gaps.length; S.gaps.length = 0; if (mean < 24) return;
  if (level < SHARP.length - 1) { level++; S.W = 0; measure(); } else if (mean > 42) plain();
}
function settle() { S.runs = {}; S.rise = S.come = S.turn = 1; S.glint = -1e4; if (S.foil[3]) S.foil[1] = S.foilTo; }
function paint() {
  if (!S || !S.g) return; const g = S.g; S.tool.draw(S);
  // the ruler stands at the foot of the ridge you chose, and a level line shows where its tip meets it
  const p = S.pick === null ? null : S.posts[S.pick], day = S.foil[3] ? S.foil[2] : Math.round(S.front), z = clamp(S.front - day, -g.lip, g.seen - 1), up = S.foil[3] ? S.lift[1] : 0, y = g.y0 - z * g.dy - up, x = g.left - (g.small ? 15 : 30) + (g.small ? 0 : Math.max(0, z) * g.dx * 0.55), here = S.front - day > -0.9 && S.front - day < g.seen - 0.3;
  S.rule.setAttribute("transform", `translate(${x} ${y})`); S.scale.style.transform = `translate(${x}px, ${y}px)`; S.box.style.setProperty("--up", S.rise > 0.5 ? 1 : 0);
  if (p && p.state === "in" && here && S.rise > 0.9 && S.come > 0.99) { const [tx, ty] = tip(S, p); S.level.setAttribute("d", `M${x + 4} ${ty}H${tx - 7}`); S.level.style.opacity = 1; const c = card(); if (c) { S.stem.setAttribute("d", `M${tx + 5} ${ty - 4}L${c[0]} ${c[1]}`); S.stem.style.opacity = 1; } else S.stem.style.opacity = 0; } else S.level.style.opacity = S.stem.style.opacity = 0;
  // the days up the side travel with their ridges
  const top = Math.floor(S.front + 0.9), base = S.first; S.pool.forEach((e, i) => {
    const d = top - i, zd = S.front - d; if (d < 0 || d >= S.D.days.length || zd > g.seen - 0.4) { if (e._d !== -1) { e._d = -1; e.style.opacity = 0; } return; }
    const [ex, ey] = at(g, 1, zd, 0), key = d + (d === S.foil[2] && S.foil[3] ? "on" : ""); if (e._d !== key) { e._d = key; const t = new Date(base + d * 864e5), n = t.getUTCDate(); e.textContent = n === 1 || (i === 0 && !g.small) ? `${n === 1 ? "" : WEEK[t.getUTCDay()] + " "}${n} ${MON[t.getUTCMonth()]}` : `${WEEK[t.getUTCDay()]} ${n}`; e.className = d === S.foil[2] && S.foil[3] ? "on" : ""; }
    e.style.transform = `translate(${ex + (g.small ? 7 : 12)}px, ${ey - lifted(S, d)}px)`; e.style.opacity = clamp((zd + 0.85) * 2.4, 0, 1) * clamp((g.seen - 0.4 - zd) * 2.4, 0, 1) * (S.come > 0.99 ? 1 : 0);
  });
}
function card() { if (S.g.small) return null; const c = S.el.querySelector(".land-card"); if (!c) return null; const a = c.getBoundingClientRect(), b = S.box.getBoundingClientRect(); return [a.left - b.left + 26, a.bottom - b.top]; }

// ------------------------------------------------------------ hands
function hands() {
  const box = S.box, me = S; let from = null;
  const spot = (e) => { const b = box.getBoundingClientRect(); return [e.clientX - b.left, e.clientY - b.top]; };
  const near = (x, y, reach) => { let best = null, d0 = reach; S.posts.forEach((p, i) => { const [tx, ty, z] = tip(S, p); if (z < -0.6 || z > S.g.seen - 0.6) return; const base = ty + (p.state === "in" ? p.r / S.max * S.g.peak : 0), dy = y < ty ? ty - y : y > base ? y - base : 0, d = Math.hypot(x - tx, dy) + (y > ty ? 6 : 0); if (d < d0) { d0 = d; best = i; } }); return best; };
  box.addEventListener("pointerdown", (e) => { if (S !== me || e.button || !S.D.fair) return; from = { x: e.clientX, y: e.clientY, front: S.front, at: performance.now(), id: e.pointerId, last: [[performance.now(), e.clientX]] }; S.speed = 0; });
  box.addEventListener("pointermove", (e) => {
    if (S !== me) return;
    if (!from) { if (e.pointerType === "mouse") { const [x, y] = spot(e), h = near(x, y, 26); if (h !== S.hot) { S.hot = h; box.classList.toggle("over", h !== null); wake(); } } return; }
    const dx = e.clientX - from.x; if (!S.drag) { if (Math.abs(dx) < 7 || Math.abs(e.clientY - from.y) > Math.abs(dx)) return; S.drag = true; S.to = null; box.setPointerCapture(from.id); box.classList.add("held"); S.hint.hidden = knows = true; from.x = e.clientX; from.front = S.front; wake(); return; }
    // the land goes with your hand: to the left, and older days come forward
    const hi = S.D.days.length - 1, lo = low(S.g), want = from.front + dx / (S.g.small ? 42 : 58), over = want > hi ? want - hi : want < lo ? want - lo : 0; S.front = clamp(want, lo, hi) + Math.sign(over) * 0.55 * (1 - Math.exp(-Math.abs(over) * 0.9)); from.last.push([performance.now(), e.clientX]); if (from.last.length > 6) from.last.shift();
  });
  const let_go = (e) => {
    if (S !== me || !from) return; const f = from; from = null; box.classList.remove("held");
    if (S.drag) { S.drag = false; const a = f.last[0], b = f.last[f.last.length - 1], ms = b[0] - a[0]; S.speed = e.type === "pointerup" && ms > 0 && performance.now() - b[0] < 60 ? clamp((b[1] - a[1]) / ms / (S.g.small ? 42 : 58), -0.03, 0.03) : 0; if (still() || Math.abs(S.speed) < 0.0012) { const hi = S.D.days.length - 1, lo = low(S.g); S.to = clamp(Math.round(S.front), lo, hi); S.speed = 0; if (still()) { S.front = S.to; S.to = null; } } wake(); return; }
    if (e.type !== "pointerup" || performance.now() - f.at > 900) return;
    const [x, y] = spot(e); let i = near(x, y, 30);
    if (i === null) {                               // not at a peak: the ridge under your finger, and its nearest post
      const g = S.g, d = Math.round(S.front - (g.y0 - y) / g.dy), z = S.front - d; if (d < 0 || d >= S.D.days.length || z < -0.6 || z > g.seen - 0.6) return; const t = (x - g.x0 - z * g.dx) / g.w; let far = 9; S.posts.forEach((p, k) => { if (p.d === d && Math.abs(p.min / 1440 - t) < far) { far = Math.abs(p.min / 1440 - t); i = k; } });
      if (i === null) { S.D.pick(null, { day: S.D.days[d], from: "land" }); choose("tap"); return wake(); }
    }
    S.D.pick(i, { from: "land" }); choose("tap"); wake();
  };
  box.addEventListener("pointerup", let_go); box.addEventListener("pointercancel", let_go); box.addEventListener("pointerleave", () => { if (S === me && S.hot !== null) { S.hot = null; wake(); } });
  box.addEventListener("wheel", (e) => { if (S !== me || Math.abs(e.deltaX) <= Math.abs(e.deltaY) || !S.D.fair) return; e.preventDefault(); const hi = S.D.days.length - 1; S.front = clamp(S.front - e.deltaX / 90, low(S.g), hi); S.speed = 0; clearTimeout(S.wheel); S.wheel = setTimeout(() => { if (S === me) { S.to = clamp(Math.round(S.front), low(S.g), hi); wake(); } }, 140); wake(); }, { passive: false });
}
// the first time you reach it, the lines run down from the sheet above and the days rise one after another. Then it lies still: only now and then a light
// passes along the foil, and never while you type
function watch() {
  const me = S; S.ro = new ResizeObserver(() => { if (S === me && measure()) { fill(); paint(); } }); S.ro.observe(S.box);
  S.io = new IntersectionObserver((l) => {
    if (S !== me) return; S.here = l[l.length - 1].isIntersecting; if (!S.here || S.seen) return; S.seen = true; if (still() || S.rise === 1) { hint(); return; }
    run("come", 720, (k) => { S.come = k; if (k > 0.55 && !S.runs.rise && S.rise < 1) run("rise", 900, (r) => { S.rise = r; S.glint = mixed(r); if (r === 1) { S.glint = -1e4; hint(); } }); });
  }, { threshold: 0.22 }); S.io.observe(S.box);
}
const mixed = (r) => -120 + (S.g.W + 240) * r;
function hint() { if (!knows && S.D.days.length > S.g.seen && S.D.fair) { S.hint.hidden = false; const h = S.hint; setTimeout(() => { h.classList.add("off"); }, 5200); } }
setInterval(() => { if (!S || !S.ready || !S.here || still() || S.pen || document.hidden || raf || S.el.dataset.view !== "land" || !S.foil[3] || /^(INPUT|TEXTAREA|SELECT)$/.test((document.activeElement || {}).tagName || "")) return; run("light", 900, (k) => { S.foil[4] = -1.3 + 2.6 * k; }); }, 7000);
document.addEventListener("visibilitychange", () => { if (S) wake(); });
if (reduce.addEventListener) reduce.addEventListener("change", () => { if (S && still()) { settle(); plainIf(); } });
function plainIf() { if (!S.pen) { const w = weak; plain(); weak = w; } else paint(); }
export const again = () => { if (S && S.tool) { S.W = 0; measure(); paint(); } };                  // light or dark
