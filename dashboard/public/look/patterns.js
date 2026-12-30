// What the engraved lines do below the opening: numbers in, settings out, no reading of the page (look/sheets.js does that), so scrolling back always
// gives exactly the same picture.
//   weights   five straight bands are wound up into the five rosettes of the formula. At the end they are the page's own drawings (look/lathe-*.svg), line for line
//   routine   loose lines close in behind the post and lock into a pattern of its own for each step
//   hands     the lines that run along the living line open into the rosette behind the hands
//   note      every line on the last sheet gathers into one great rosette; then the eye moves back, and the sheet turns out to be a banknote
const clamp = (v, a, b) => Math.min(b, Math.max(a, v)), mix = (a, b, t) => a + (b - a) * t;
export const smooth = (a, b, x) => { const t = clamp((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t); };
const GREEN = "#2a8560", OCHRE = "#b98a3c", RED = "#b0573d", THREAD = "#e3bd6c", LEAF = "#3f9a72", LIGHT = "#f3ebd8", COPPER = "#d2603d";

// ------------------------------------------------------------ the pieces: [ink, width in thousandths, strands, petals, from, to, wobble, lobes, twist]
const WEIGHTS = [
  [[GREEN, 1.5, 9, 30, 0.88, 0.995, 0, 3, 0], [OCHRE, 1.5, 16, 10, 0.44, 0.86, 0.22, 10, 0.8], [GREEN, 1.5, 14, 5, 0.12, 0.44, 0, 5, 0.5]],
  [[OCHRE, 1.8, 14, 9, 0.5, 0.99, 0.12, 9, 1.3], [RED, 1.8, 12, 6, 0.1, 0.5, 0, 6, 0.6]],
  [[GREEN, 2.2, 12, 16, 0.62, 0.99, 0.1, 8, 0.6], [GREEN, 2.2, 12, 4, 0.14, 0.62, 0, 4, 0.4]],
  [[RED, 2.8, 9, 12, 0.7, 0.99, 0, 3, 0], [OCHRE, 2.8, 10, 7, 0.18, 0.68, 0, 7, 0.5]],
  [[OCHRE, 2.8, 7, 20, 0.78, 0.99, 0, 3, 0], [GREEN, 2.8, 12, 5, 0.16, 0.76, 0.2, 5, 0.9]],
];
export const SETS = {
  weights: () => ({ rings: WEIGHTS.flat().map((r) => ({ strands: r[2], points: Math.max(300, Math.min(480, r[3] * 18)), ink: [r[0], r[0]], wide: 1, strength: [0.72, 1] })) }),
  routine: (phone) => ({ rings: [[THREAD, 20], [LEAF, 18], [THREAD, 12]].map((r) => ({ strands: phone ? Math.round(r[1] * 0.7) : r[1], points: phone ? 420 : 640, ink: [r[0], r[0]], wide: 1, strength: [0.26, 0.74] })) }),
  hands: (phone) => ({ rings: [[THREAD, 9, 30], [LEAF, 16, 10], [THREAD, 14, 5]].map((r) => ({ strands: phone ? Math.round(r[1] * 0.8) : r[1], points: phone ? 420 : 560, ink: [r[0], r[0]], wide: 1, strength: [0.3, 0.8] })) }),
  note: (phone) => ({
    note: { ground: "#0b4a33", thread: THREAD, paper: "#eee5cf" },
    rings: [
      { strands: phone ? 16 : 24, points: phone ? 520 : 960, ink: ["#c69a4e", "#8a5a14"], wide: 1, strength: [0.6, 0.95] },            // petals: ochre, then green
      { strands: phone ? 16 : 24, points: phone ? 460 : 860, ink: ["#4d9c77", "#0d5a3e"], wide: 1, strength: [0.62, 0.98] },
      { strands: phone ? 8 : 12, points: phone ? 620 : 1100, ink: ["#2c7d5b", "#0b4a33"], wide: 0.9, strength: [0.7, 0.95] },          // the rope between them and the foil
      { strands: 1, points: phone ? 300 : 520, ink: ["#9c3f27", "#9c3f27"], wide: 2.2, strength: [1, 1] },                             // the living line, calm at last
      { strands: 1, points: phone ? 300 : 520, ink: [THREAD, THREAD], wide: 8, strength: [1, 1], foil: true },                          // the gold thread, all the way round
      ...[0, 1, 2, 3].map(() => ({ strands: 12, points: 260, ink: ["#1c7a55", "#1c7a55"], wide: 0.9, strength: [0.9, 1] })),              // a small rosette in every corner
    ],
  }),
};
function put(r, o) {
  r.uAt.value.set(o.at[0], o.at[1]); r.uTilt.value.set(...(o.tilt || [0, 0, 0])); r.uOvals.value.set(...o.ovals);
  [0, 1].forEach((i) => { const w = o.waves[i] || o.waves[0]; r.uWave.value[i].set(w[0], w[1], w[2], w[3] || 0); r.uBand.value[i].set(w[4], w[5], w[6] || 0, w[7] || 0); });
  r.uTurn.value.set(o.mix || 0, o.open || 0, o.wind === undefined ? 1 : o.wind, o.spin || 0); r.uSpread.value.set(...(o.spread || [6, 1, 0.15])); r.uTail.value.set(...(o.tail || [1, 0.3]));
  r.uAlpha.value = o.alpha; r.uMove.value.set(...(o.move || [0, 0])); r.uShape.value = o.shape || 2; if (o.wide) r.uWide.value = o.wide; if (o.shown) r.uShown.value.set(o.shown[0], o.shown[1]);
}

// s.list: for each weight its middle, its radius, how far it has come (0 to 1) and which side its band comes from
export function weights(E, s) {
  let n = 0; const set = E.sets.weights; E.set.uEye.value.set(1200, 0); E.set.uBow.value.set(0, 1, 1, 0); E.set.uEdge.value.set(0, 0, 0, 0); E.set.uAlpha.value = 1;
  s.list.forEach((d, i) => {
    const wind = smooth(0, 0.95, d.k), away = 1 - smooth(0.35, 0.95, d.k), R = d.R;
    WEIGHTS[i].forEach((p, m) => put(set.rings[n++], {
      at: [d.x, d.y], tilt: [away * 0.95, -d.side * away * 0.42, 0], ovals: [0, 0, R, R], waves: [[p[3], p[8], p[7], 0, p[4], p[5], p[6], R * 0.13 * away * (m % 2 ? 1 : 0.6)]],
      wind, tail: [d.side, 0.26], alpha: smooth(0, 0.16, d.k) * (1 - smooth(0.975, 1, d.k)), wide: Math.max(0.9, p[1] * R / 500),
    }));
  });
}
export const WEIGHT_COUNT = WEIGHTS.length;

// ------------------------------------------------------------ the routine. [petals, twist, lobes, start, from, to, wobble] for each of the three rings
const STEPS = [
  { size: [0.70, 0.66], rings: [[12, 0.9, 3, 0.5, 0.42, 0.96, 0.62], [24, 0, 3, 0.5, 0.86, 1.0, 0.62], [6, 0.7, 3, 0.5, 0.1, 0.5, 0.5]] },       // Plan: three lobes, for three slots a day
  { size: [0.68, 0.68], rings: [[8, 1.3, 8, 0, 0.2, 0.97, 0.12], [16, 0.7, 8, 1.2, 0.06, 0.62, 0.1], [36, 0, 3, 0, 0.99, 1.06, 0]] },             // Make: a full flower
  { size: [0.64, 0.64], rings: [[36, 0, 3, 0, 0.84, 1.02, 0], [30, 0, 3, 0, 0.5, 0.7, 0], [12, 1.0, 12, 0, 0.12, 0.48, 0.2]] },                    // Approve: a seal, ring in ring
  { size: [0.70, 0.68], rings: [[5, 2.6, 5, 0, 0.12, 1.0, 0.08], [10, 1.8, 5, 0.8, 0.3, 0.92, 0.16], [30, 0, 5, 0, 1.0, 1.07, 0.08]] },            // Learn: a swirl that comes round to where it began
];
// s.k: how far each step has been printed · s.at: the middle of the post · s.bed: its height
export function routine(E, s) {
  const k = s.k, i = k[3] > 0 ? 3 : k[2] > 0 ? 2 : k[1] > 0 ? 1 : 0, from = STEPS[Math.max(0, i - 1)], to = STEPS[i], m = i ? smooth(0.05, 0.95, k[i]) : 0, loose = i ? 0 : 1 - smooth(0.04, 0.92, k[0]);
  const stir = i ? Math.sin(Math.PI * m) : loose, B = s.bed, tall = s.phone ? [0.92, 1.78] : [1, 1], size = [0, 1].map((n) => mix(from.size[n], to.size[n], m) * B * tall[n]), set = E.sets.routine;       // stir: how far the lines have left the paper on their way to the next pattern
  const turn = (i + k[i]) * 0.5 + s.time * 0.03;
  E.set.uEye.value.set(1300, 0); E.set.uBow.value.set(0, 1, 1, 0); E.set.uEdge.value.set(s.phone ? 0 : 20, 30, 0, 0); E.set.uAlpha.value = 1;
  set.rings.forEach((r, n) => put(r, {
    at: s.at, tilt: [0.10 + 0.34 * stir, 0.24 * Math.sin((i + k[i]) * 2.1) * (0.35 + stir), 0], ovals: [B * 0.3, B * 0.36, size[0], size[1]],
    waves: [from.rings[n], to.rings[n]].map((q) => [...q, B * (0.05 + 0.13 * stir) * (n === 1 ? -1 : 1)]), mix: m, open: loose, spin: turn * (n === 1 ? -0.4 : 0.35), spread: [5.5, 1.05, 0.5],
    alpha: s.alpha * [0.92, 1, 0.8][n], wide: s.phone ? 1 : 1.2,
  }));
}

// ------------------------------------------------------------ behind the hands. s.t: how close they are · s.s: the spark · s.p: how far the reader is
export function hands(E, s) {
  const loose = 1 - smooth(0.12, 0.96, s.t), R = s.R, w = WEIGHTS[0]; E.set.uEye.value.set(1200, 0); E.set.uBow.value.set(0, 1, 1, 0); E.set.uEdge.value.set(0, 0, 30, 30); E.set.uAlpha.value = 1;
  E.sets.hands.rings.forEach((r, n) => put(r, {
    at: s.at, tilt: [0.5 * loose, 0.12 * Math.sin(s.p * 3), 0], ovals: [0, 0, R, R], waves: [[w[n][3], w[n][8], w[n][7], 0, w[n][4], w[n][5], w[n][6], R * 0.12 * (0.25 + 0.75 * loose)]],
    open: loose, spin: s.p * 1.9 * (n === 1 ? -0.5 : 0.6), spread: [7, 0.34, 0.8], alpha: 0.2 + 0.42 * s.s, wide: 1.1,
  }));
}

const FOIL_AT = -0.4;                                      // on a phone the ring of foil begins a little left of the top, clear of the words
// ------------------------------------------------------------ the last sheet. s.gather: from loose lines to the rosette · s.back: the eye moves back · s.lean: how the note is held
export function note(E, s) {
  const { gather: g, back: b } = s, loose = 1 - g, F = 1500, near = mix(s.zoom, 1, b), [nw, nh] = s.note, [iw, ih] = s.words, ow = nw - s.rim[0], oh = nh - s.rim[1], u = E.set, set = E.sets.note, lean = [s.lean[0] * mix(0.3, 1, b), s.lean[1] * mix(0.3, 1, b), s.lean[2] * b];
  const all = { at: s.at, tilt: lean, ovals: [iw, ih * mix(1, 0.62, loose), ow, oh * mix(1, 1.04, loose)], shape: s.shape }, deep = Math.min(nw, nh), spin = s.time * 0.05 + s.turn;     // while the lines are loose they fill the sheet above and below the words
  u.uAt.value.set(s.at[0], s.at[1]); u.uTilt.value.set(...lean); u.uEye.value.set(F, F / near - F); u.uBow.value.set(deep * 0.05 * b, nw, nh, -deep * 0.05 * b); u.uEdge.value.set(-50, -50, 0, 0); u.uAlpha.value = s.alpha; u.uGlint.value = s.glint;
  set.note.value.set(nw, nh); set.drop.value.set(nw * 0.03 + 60 * lean[1], nh * 0.07 - 40 * lean[0]);
  const wave = (o) => put(o.r, Object.assign({}, all, { open: loose, spread: [5, 1, 0.3], alpha: s.alpha }, o)), R = set.rings;
  wave({ r: R[0], waves: [[18, 0.7, 9, 0.4, 0.42, 0.93, 0.3, deep * (0.08 + 0.08 * loose)]], spin });
  wave({ r: R[1], waves: [[12, 1.0, 12, 0, 0.02, 0.54, 0.6, -deep * (0.1 + 0.08 * loose)]], spin: -spin * 0.8 });
  wave({ r: R[2], waves: [[s.phone ? 40 : 56, 0, 6, 0, 0.93, 1.02, 0, deep * 0.02]], spin: spin * 0.4 });
  wave({ r: R[3], waves: [[1, 0, 1, 0, 0.975, 0.975, 0, 0]] });
  wave({ r: R[4], waves: [[1, 0, 1, 0, 1.075, 1.075, 0, 0]], shown: [-1, s.ring >= 1 ? 2 : s.ring], wide: s.phone ? 5.5 : 8, spin: s.phone ? FOIL_AT : 0 });
  const c = s.corner, out = smooth(0.35, 0.9, b);
  [[-1, -1], [1, -1], [1, 1], [-1, 1]].forEach((q, i) => put(R[5 + i], { at: s.at, tilt: lean, move: [q[0] * (nw - s.set), q[1] * (nh - s.set)], ovals: [0, 0, c, c], waves: [[14, 0.6, 7, i, 0.62, 1, 0.1, 4]], spin: spin * 2 * q[0] * q[1], alpha: s.alpha * out }));
}
// where the ring of foil begins on the screen, how wide the foil is there, and (on a phone) the way down to it between the corner's numeral and the name printed on the note.
// The gold thread that comes down the page is joined to it (the same sums as seen() in look/lathe.js)
export function ringStart(E, s) {
  const o = E.sets.note.rings[4], v = o.uOvals.value, u = E.set, n = o.uShape.value, a = -Math.PI / 2 + (s.phone ? FOIL_AT : 0), full = Math.pow(Math.pow(Math.abs(Math.cos(a)), n) + Math.pow(Math.abs(Math.sin(a)), n), -1 / n);
  const p = onScreen(E, s, (v.x + (v.z - v.x) * 1.075) * full * Math.cos(a), (v.y + (v.w - v.y) * 1.075) * full * Math.sin(a));
  return { x: p[0], y: p[1], wide: (s.phone ? 5.5 : 8) * (1 + 0.55 * (p[2] - 1)), way: s.phone ? onScreen(E, s, -(s.note[0] - s.set - s.corner) + 15, -(s.note[1] - s.set))[0] : null };
}
function onScreen(E, s, x, y) {
  const u = E.set, t = u.uTilt.value, bow = u.uBow.value, F = u.uEye.value; let c, d, q;
  let z = bow.x * (0.55 - Math.cos(x / bow.y * 1.35)) + bow.w * smooth(0.55, 1.5, x / bow.y + y / bow.z);
  c = Math.cos(t.z); d = Math.sin(t.z); q = c * x - d * y; y = d * x + c * y; x = q; c = Math.cos(t.x); d = Math.sin(t.x); q = c * y - d * z; z = d * y + c * z; y = q; c = Math.cos(t.y); d = Math.sin(t.y); q = c * x + d * z; z = c * z - d * x; x = q;
  const k = F.x / Math.max(F.x * 0.1, F.x + F.y + z); return [s.at[0] + x * k, s.at[1] + y * k, k];
}
// how large everything on the note is, from the size of the sheet and of the words in its middle
export function measureNote(W, H, screen, words, phone) {         // words: the size of the block of words and buttons
  const nw = phone ? Math.min(W * 0.475, 330) : Math.min(W * 0.438, screen * 0.8, 1100), nh = phone ? Math.min(screen * 0.415, nw * 2.1) : nw * 0.603;
  const rim = phone ? [nw * 0.075, 82] : [nw * 0.115, nh * 0.105], shape = phone ? 4 : 2.5;
  // the inner oval just holds the words: their corners lie on it
  const half = [words[0] / 2 + (phone ? 6 : 8), words[1] / 2 + (phone ? 6 : 4)], iw = Math.min(half[0] * (phone ? 1.13 : 1.31), nw - rim[0] - (phone ? 3 : 60));
  const ih = Math.min(nh - rim[1] - 36, half[1] / Math.pow(Math.max(0.12, 1 - Math.pow(Math.min(1, half[0] / iw), shape)), 1 / shape));
  return { note: [nw, nh], rim, words: [iw, ih], shape, corner: phone ? 25 : nw * 0.07, set: phone ? 44 : nw * 0.118, border: phone ? 9 : nw * 0.025, zoom: Math.max(H / 2 / nh, W / 2 / nw) * 1.06 };
}
