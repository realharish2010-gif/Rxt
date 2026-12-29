// The landing page's land, drawn once and left alone: for people who ask for less motion, for browsers without WebGL, and for devices that can't draw it
// smoothly. The same ground as look/engraving.js, worked out here with a pen instead of a graphics chip. The living line on it is look/opening.js's own.
import { compose } from "/look/scenes.js";

const root = document.documentElement, hero = document.querySelector(".chapter--hero"), TAU = 6.2831853;
const luck = (n) => { const s = Math.sin((((n % 32) + 32) % 32) * 127.1 + 311.7) * 43758.5453; return s - Math.floor(s); };
const bump = (d, w) => { d /= w; return Math.exp(-d * d); }, smooth = (a, b, x) => { const t = Math.min(1, Math.max(0, (x - a) / (b - a))); return t * t * (3 - 2 * t); };
const beat = (d, s) => 0.12 * bump(d + 0.17, Math.max(0.035, s)) - 0.2 * bump(d + 0.045 + s * 0.4, s) + bump(d, s) - 0.42 * bump(d - 0.045 - s * 0.5, s) + 0.22 * bump(d - 0.2, Math.max(0.05, s));
const pulse = (a, s) => { const c = Math.floor(a / 0.92); let y = 0; for (let n = c - 1; n <= c + 1; n++) y += beat(a - n * 0.92 - luck(n) * 0.5, s) * (0.62 + 0.75 * luck(n + 40)); return y; };
const box = () => ({ value: { set(x, y, z, w) { Object.assign(this, { x, y, z, w }); } } }), list = (n) => ({ value: Array.from({ length: n }, () => box().value) });

export function draw() {
  const print = window.rxtPrint; if (!print || !hero || !document.body.classList.contains("landing")) return;
  let c = hero.querySelector(".land-still"); if (!c) { c = document.createElement("canvas"); c.className = "land-still"; c.setAttribute("aria-hidden", "true"); hero.querySelector(".ground").after(c); }
  const z = print.sizes(), { W, H, phone } = z, dpr = Math.min(2, devicePixelRatio || 1); if (!W || !H) return;
  c.width = Math.round(W * dpr); c.height = Math.round(H * dpr); const g = c.getContext("2d"); g.scale(dpr, dpr);
  const u = {}; "uTime uRoll uTangle uLand uShown uSoftTop uAlpha uWide uGlint uReach uFar uBand uFan uLean uWild".split(" ").forEach((n) => { u[n] = { value: 0 }; });
  "uCam uRows uPulse uShift uCarve uJoin uLive uDisc uFade uHand uLens uStrand uSoft".split(" ").forEach((n) => { u[n] = box(); }); u.uQuiet = list(8); u.uQuietK = list(8);
  compose(u, { W, H, phone, at: [z.CX, z.CY, z.U], unit: z.U, base: z.base, calm: 1, shown: 1, p: 0, gone: 0, time: 0.4, q: 0, energy: 1, alpha: 1, land: 1, lift: 0, head: [0, 1], quiet: [], top: 0, glint: 0, hand: [0, 0, 0], lens: [0, 0, 0] });
  const cam = u.uCam.value, rows = u.uRows.value, P = u.uPulse.value, N = phone ? 50 : 90, step = phone ? 1.5 : 2;
  const ridge = (a, soft, far) => {
    const c = Math.floor(a / 0.92); let y = 0;
    for (let n = c - 1; n <= c + 1; n++) { const i = far - 0.9 - 0.25 * Math.sin(n * 1.7); y += beat(a - n * 0.92 - luck(n) * 0.5, soft) * (0.62 + 0.75 * luck(n + 40)) * bump(i, i < 0 ? u.uReach.value : 0.24); }
    return y;
  };
  const ground = (x, D) => {
    const far = D / P.w, turn = P.x * Math.pow(far, u.uFan.value - 1), a = x * turn + P.y - 0.2, soft = Math.max(u.uSoft.value.x, u.uSoft.value.y * (phone ? 2.19 / step : 2.48 / step) * step * D / cam.x * turn), lean = u.uLean.value;
    const y = ridge(a - lean * (far - 1 + 0.08 * Math.sin(far * 9)), soft, far) * Math.min(1, Math.sqrt(far)) * (1 + (u.uFar.value - 1) * smooth(0.45, 0.8, far)) + 0.55 * u.uFar.value * pulse(a * 0.8 + 1.45 * lean * (far - 1) + 11.3, soft * 1.5) * bump(far - 1.72, 0.26);
    return y * P.z + (0.13 * Math.sin(x * 0.8 + D * 0.9) + 0.07 * Math.sin(x * 1.9 - D * 0.7) + 0.05 * Math.sin(x * 0.37 + D * 0.31)) * u.uRoll.value * smooth(0.03, 0.4, far);
  };
  g.lineJoin = "round";
  for (let n = 0; n < N; n++) {
    const l = (n + 0.5) / N, under = rows.x + (rows.y - rows.x) * (Math.pow(l, rows.z) * (1 - rows.w) + l * l * (3 - 2 * l) * rows.w), D = cam.x * cam.w / under; if (cam.z + under > H * 1.05) break;
    const path = new Path2D(); for (let x = -6; x <= W + 6; x += step) { const y = cam.z + under - ground((x - cam.y) * D / cam.x, D) * cam.x / D; if (x < 0) path.moveTo(x, y); else path.lineTo(x, y); }
    const hide = new Path2D(path); hide.lineTo(W + 9, H); hide.lineTo(-6, H); hide.closePath();
    g.globalCompositeOperation = "destination-out"; g.globalAlpha = 1; g.fillStyle = "#000"; g.fill(hide);          // a hill hides what is behind it
    const near = Math.min(1, Math.max(0, (P.w * 1.9 - D) / (P.w * 1.5)));
    g.globalCompositeOperation = "source-over"; g.globalAlpha = 0.42 + 0.48 * near; g.strokeStyle = near > 0.5 ? "#0b4a33" : "#14623f"; g.lineWidth = 0.75 + near * near; g.stroke(path);
  }
  // clear paper round the portrait, the words and the foot of the sheet
  g.globalCompositeOperation = "destination-out"; g.globalAlpha = 1; g.fillStyle = "#000";
  g.beginPath(); g.arc(z.CX, z.CY, 404 * z.U, 0, TAU); g.fill();
  const fade = u.uFade.value, down = g.createLinearGradient(0, fade.x, 0, fade.y); down.addColorStop(0, "rgba(0,0,0,0)"); down.addColorStop(1, "#000"); g.fillStyle = down; g.fillRect(0, fade.x, W, H);
  if (phone) { const r = 400 * z.U, side = g.createLinearGradient(0, z.CY - r * 0.84, 0, z.CY + r * 0.84); [[0, 0], [0.14, 1], [0.86, 1], [1, 0]].forEach((s) => side.addColorStop(s[0], `rgba(0,0,0,${s[1]})`)); g.fillStyle = side; g.fillRect(0, z.CY - r * 0.84, W, r * 1.68); }
  const top = hero.getBoundingClientRect().top; g.fillStyle = "#000"; g.shadowColor = "#000"; g.shadowBlur = 22 * dpr;
  hero.querySelectorAll("h1, .hero-actions" + (phone ? "" : ", .hero-more > :is(.badge, .lede, .rx-meta, .three)")).forEach((el) => { const b = el.getBoundingClientRect(); g.fillRect(b.left - 4, b.top - top, b.width + 8, b.height); });
}
(window.requestIdleCallback || setTimeout)(draw);                  // when nothing else is waiting for its turn
let rt = 0; addEventListener("resize", () => { clearTimeout(rt); rt = setTimeout(draw, 220); });
if (document.fonts && document.fonts.status !== "loaded") document.fonts.ready.then(draw);
