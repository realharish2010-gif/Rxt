// The line sculptures' shapes, as lists of lines for look/sculptor.js. Everything is worked out from a few numbers, so nothing has to be downloaded.
//   gullak     the clay money pot of "The gullak race", with a coin on its way into the slot
//   umbrella   for "The pool pass", where the monsoon comes
//   stamp      at the step Approve
//   buddy      at the step Learn: RXT's coin character beside the coins that have come back
// Inks: 0 gold · 1 cream · 2 leaf · 3 copper · 4 deep green (shade on the ground)
const TAU = Math.PI * 2, GOLD = 0, CREAM = 1, LEAF = 2, COPPER = 3, SHADE = 4;
const mix = (a, b, t) => a + (b - a) * t, clamp = (v, a, b) => Math.min(b, Math.max(a, v)), smooth = (a, b, x) => { const t = clamp((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t); };
const unit = (v) => { const l = Math.hypot(v[0], v[1], v[2]) || 1; return [v[0] / l, v[1] / l, v[2] / l]; };

// a form being built. add(): one line; at(t) answers { p, n, w, ink } for a point on it, t from 0 to 1. skin: whether it is closed to the next line ·
// plain: a short or small line, for which a third of the points is enough. Nothing is worked out yet: done() does that a few lines at a time, so a phone
// never stops for it
function build(points) {
  const lines = [];
  return {
    points, lines, add(at, o) { lines.push(Object.assign({ at, skin: false, piece: 0 }, o)); },
    *done(count) {
      const n = count || lines.length, place = new Float32Array(points * n * 4), skin = new Float32Array(points * n * 4), sets = [lines.filter((l) => !l.plain), lines.filter((l) => l.plain)], all = sets[0].concat(sets[1]), high = [];
      for (let i = 0; i < all.length; i++) {
        const l = all[i]; let y = 0;
        for (let k = 0; k < points; k++) { const q = l.at(k / (points - 1)), c = (i * points + k) * 4; y += q.p[1]; place[c] = q.p[0]; place[c + 1] = q.p[1]; place[c + 2] = q.p[2]; place[c + 3] = q.w === undefined ? 1 : q.w; skin[c] = q.n[0]; skin[c + 1] = q.n[1]; skin[c + 2] = q.n[2]; skin[c + 3] = (q.ink || 0) + 8 * l.piece + (l.skin ? 128 : 0); }
        high.push(y / points + (l.lift || 0)); yield;
      }
      // where each line lies when it is flat: from the foot of the form to its top, as they stand
      high.map((y, i) => i).sort((a, b) => high[a] - high[b] || a - b).forEach((i, k) => { for (let c = 0; c < points; c++) skin[(i * points + c) * 4 + 3] += Math.min(0.999, (k + 0.5) / all.length); });
      return { points, lines: n, fine: sets[0].length, plain: sets[1].length, place, skin };
    },
  };
}
// rings round an upright axis. line: the outline from foot to top, [radius, height] · rows: how many rings · o.w(a, v): how thick · o.ink(a, v)
function turn(f, line, rows, o) {
  o = o || {}; const at = outline(line), [cx, cy, cz] = o.at || [0, 0, 0];
  for (let j = 0; j < rows; j++) {
    const v = rows > 1 ? j / (rows - 1) : 0, q = at(v), d = o.dent || (() => 0);
    f.add((t) => { const a = (t - 0.5) * TAU, s = Math.sin(a), c = Math.cos(a), r = q.r * (1 + d(a, v)), up = o.wave ? o.wave(a, v) : 0; return { p: [cx + r * s, cy + q.y + up, cz + r * c], n: unit([q.nr * s, q.ny, q.nr * c]), w: (o.w ? o.w(a, v, q.y) : 1), ink: o.ink === undefined ? GOLD : typeof o.ink === "function" ? o.ink(a, v, q.y) : o.ink }; }, { skin: j < rows - 1, piece: o.piece || 0, lift: o.lift });
  }
}
// an outline walked at an even pace: its corners are rounded off
function outline(line) {
  const pts = []; for (let i = 0; i < line.length - 1; i++) { const p0 = line[Math.max(0, i - 1)], p1 = line[i], p2 = line[i + 1], p3 = line[Math.min(line.length - 1, i + 2)]; for (let k = 0; k < 16; k++) { const t = k / 16; if (p1[2] || p2[2] && 0) pts.push([mix(p1[0], p2[0], t), mix(p1[1], p2[1], t)]); else pts.push([0, 1].map((n) => 0.5 * (2 * p1[n] + (p2[n] - p0[n]) * t + (2 * p0[n] - 5 * p1[n] + 4 * p2[n] - p3[n]) * t * t + (3 * p1[n] - p0[n] - 3 * p2[n] + p3[n]) * t * t * t))); } }
  pts.push(line[line.length - 1].slice(0, 2)); const sum = [0]; for (let i = 1; i < pts.length; i++) sum.push(sum[i - 1] + Math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1])); const all = sum[sum.length - 1];
  return (v) => { const d = v * all; let i = 1; while (i < sum.length - 1 && sum[i] < d) i++; const k = clamp((d - sum[i - 1]) / (sum[i] - sum[i - 1] || 1), 0, 1), a = pts[i - 1], b = pts[i], x = b[0] - a[0], y = b[1] - a[1], l = Math.hypot(x, y) || 1; return { r: Math.max(0.0005, mix(a[0], b[0], k)), y: mix(a[1], b[1], k), nr: y / l, ny: -x / l }; };
}
// the milled edge of a coin: one line that goes up and down all the way round. at(angle, 0 below or 1 above)
function ticks(f, at) { const n = Math.floor((f.points - 1) / 4); return (t) => { const i = Math.min(n * 4, Math.round(t * (f.points - 1))), k = i % 4; return at(((i >> 2) + (k > 1 ? 0.5 : 0)) / n * TAU - Math.PI, k === 1 || k === 2 ? 1 : 0); }; }
// a coin that stands upright, facing the reader: milled edge, a raised rim, and rows of lines across its face that swell where the picture is
function coin(f, R, deep, o) {
  const piece = o.piece || 0, rows = o.rows, z = deep / 2, ink = o.ink || GOLD;
  const ring = (r, zz, n, w, skin, more) => f.add((t) => { const a = (t - 0.5) * TAU; return { p: [r * Math.sin(a), -r * Math.cos(a), zz], n: unit([n[0] * Math.sin(a), -n[0] * Math.cos(a), n[1]]), w, ink }; }, Object.assign({ skin, piece }, more));
  ring(R * 0.02, -z, [0, -1], 0.6, true); ring(R * 0.9, -z, [0, -1], 0.6, true); ring(R, -z * 0.8, [1, -0.4], 1.1, true);
  f.add(ticks(f, (a, e) => ({ p: [R * Math.sin(a), -R * Math.cos(a), (e * 2 - 1) * z * 0.66], n: [Math.sin(a), -Math.cos(a), 0.05], w: 0.7, ink })), { skin: false, piece });
  const L = f.lines; L[L.length - 2].skin = false;         // the milling lies on the edge; the skin goes from rim to rim beneath it
  ring(R, -z * 0.8, [1, 0], 0, true); ring(R, z * 0.8, [1, 0.4], 1.25, true); ring(R * 0.955, z * 1.06, [0.3, 1], 1.2, true); ring(R * 0.89, z * 1.04, [-0.5, 1], 1, true); ring(R * 0.86, z * 0.8, [-1, 0.6], 0.8, false);
  const r = R * 0.86;
  for (let j = 0; j < rows; j++) {
    const y = mix(-1, 1, (j + 0.5) / rows) * r * 0.985, x = Math.sqrt(Math.max(0, r * r - y * y));
    f.add((t) => { const X = mix(-x, x, t), k = o.face(X / R, y / R * (1 - (o.bend || 0) * (X * X) / (R * R))), dome = 0.05 * R * (1 - (X * X + y * y) / (r * r)); return { p: [X, y * (1 - (o.bend || 0) * (X * X) / (R * R)), z * 0.8 + dome + 0.03 * R * (k.up || 0)], n: unit([X / R * 0.35, y / R * 0.35, 1]), w: k.w, ink: k.ink === undefined ? ink : k.ink }; }, { skin: j < rows - 1, piece });
  }
}
// a round bar along a way: lines that run along it, closed all the way round. way(t): its middle · thick(t): its radius
function bar(f, way, thick, sides, o) {
  o = o || {}; const up = o.up || [0, 0, 1];
  for (let j = 0; j <= sides; j++) {
    const a = j / sides * TAU;
    f.add((t) => {
      const c = way(t), e = 0.004, q = way(Math.min(1, t + e)), b = way(Math.max(0, t - e)), d = unit([q[0] - b[0], q[1] - b[1], q[2] - b[2]]), s = unit(cross(d, up)), v = cross(s, d), r = thick(t), n = [0, 1, 2].map((i) => s[i] * Math.cos(a) + v[i] * Math.sin(a));
      return { p: [0, 1, 2].map((i) => c[i] + r * n[i]), n, w: typeof o.w === "function" ? o.w(t, a) : o.w || 1, ink: typeof o.ink === "function" ? o.ink(t) : o.ink || 0 };
    }, { skin: j < sides, piece: o.piece || 0, lift: o.lift, plain: true });
  }
}
const cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
// a ball, in rings round an axis that leans towards the reader or not
function ball(f, at, r, rows, o) { o = o || {}; const q = o.squash || [1, 1, 1]; for (let j = 0; j < rows; j++) { const b = mix(-0.497, 0.497, j / (rows - 1)) * Math.PI, y = Math.sin(b), c = Math.cos(b); f.add((t) => { const a = (t - 0.5) * TAU, n = [c * Math.sin(a), y, c * Math.cos(a)]; return { p: [at[0] + r * q[0] * n[0], at[1] + r * q[1] * n[1], at[2] + r * q[2] * n[2]], n: unit([n[0] / q[0], n[1] / q[1], n[2] / q[2]]), w: o.w || 1, ink: o.ink || 0 }; }, { skin: j < rows - 1, piece: o.piece || 0, plain: true }); } }
// how far a place is from a drawn stroke
function stroke(x, y, pts) { let d = 9; for (let i = 1; i < pts.length; i++) { const [a, b] = pts[i - 1], [c, e] = pts[i], u = c - a, v = e - b, k = clamp(((x - a) * u + (y - b) * v) / (u * u + v * v), 0, 1); d = Math.min(d, Math.hypot(x - a - k * u, y - b - k * v)); } return d; }
// RXT's own coin: two halves of a capsule side by side
export const pills = (x, y) => { const c = Math.cos(-0.12), s = Math.sin(-0.12), X = c * x - s * y, Y = s * x + c * y, d = Math.min(...[-0.21, 0.21].map((m) => Math.hypot(X - m, Math.max(0, Math.abs(Y) - 0.24)) - 0.155)); return { w: d < 0 ? 1.8 : d < 0.05 ? 0.05 : 1.15, up: d < 0 ? 1 : 0, ink: d < 0 ? CREAM : GOLD }; };
// the ground under a thing: a pool of shade, drawn in rings
function shade(f, r, y, x, z, rows) { for (let j = 0; j < (rows || 7); j++) { const k = (j + 1) / (rows || 7); f.add((t) => { const a = (t - 0.5) * TAU; return { p: [(x || 0) + r * k * Math.sin(a), y, (z || 0) + r * k * Math.cos(a)], n: [0, 1, 0], w: 1.5 * (1 - k * k) + 0.15, ink: SHADE }; }, { skin: false, piece: 11, lift: -9 + k, plain: true }); } }

// ------------------------------------------------------------ the gullak
const POT = [[0.02, -0.98], [0.44, -0.98], [0.5, -0.94], [0.56, -0.86], [0.82, -0.58], [0.98, -0.18], [0.96, 0.18], [0.74, 0.5], [0.52, 0.66], [0.47, 0.74], [0.5, 0.82], [0.44, 0.94], [0.26, 1.06], [0.13, 1.11], [0.11, 1.15], [0.17, 1.22], [0.12, 1.31], [0.02, 1.34]];
export function gullak(phone) {
  const f = build(phone ? 168 : 256), rows = phone ? 92 : 128, petals = 10;
  shade(f, 1.15, -0.985, 0.22, 0);
  turn(f, POT, rows, {
    w(a, v, y) {
      // the slot: a dark cut in the shoulder with a bright lip
      const da = Math.atan2(Math.sin(a), Math.cos(a)), sx = Math.abs(da) * 0.62, sy = Math.abs(y - 0.585);
      if (sx < 0.37 && sy < 0.03) return 0; if (sx < 0.41 && sy < 0.065) return 1.7;
      if (y > -0.36 && y < 0.28) {                         // painted round the belly: a row of petals between two bands
        const h = (y + 0.36) / 0.64, p = Math.abs(((a / TAU * petals) % 1 + 1) % 1 - 0.5) * 2;     // p: 0 the middle of a petal, 1 between two
        if (h < 0.05 || h > 0.95) return 1.8; if (h < 0.12 || h > 0.88) return 0.4; const q = clamp((h - 0.13) / 0.74, 0, 1), edge = Math.pow(1 - q, 0.55) * Math.pow(Math.min(1, q * 6 + 0.35), 0.5);
        return p < edge * 0.94 ? (p < edge * 0.5 ? (p < edge * 0.2 ? 1.5 : 0.5) : 1.75) : 0.42;
      }
      if (y > 0.35 && y < 0.42) return Math.cos(a * 40) > 0 ? 1.75 : 0.25; if (y < -0.5 && y > -0.6) return Math.cos(a * 32) > 0 ? 1.6 : 0.25;
      return 0.95;
    },
    ink: (a, v, y) => (y > -0.36 && y < 0.28 ? CREAM : y > 0.35 && y < 0.42 || y < -0.5 && y > -0.6 ? COPPER : GOLD),
  });
  coin(f, 0.36, 0.09, { piece: 1, rows: phone ? 13 : 20, face: pills});
  return f;
}

// ------------------------------------------------------------ the umbrella. Eight panels, printed by turns; the cloth hangs a little between the ribs
export function umbrella(phone) {
  const f = build(phone ? 168 : 256), rows = phone ? 46 : 64, N = 8, rib = (a) => Math.abs(((a / TAU * N) % 1 + 1) % 1 - 0.5) * 2;      // 1 on a rib, 0 in the middle of a panel
  const cloth = (a, v, out) => { const q = rib(a), hang = (1 - q * q), r = 1.16 * Math.sin(v * 1.36) / Math.sin(1.36) * (1 - 0.075 * hang * v * v), y = 0.62 * Math.cos(v * 1.36) - 0.13 - 0.05 * hang * v + 0.035 * v * v; return [(r + (out || 0)) * Math.sin(a), y + (out || 0), (r + (out || 0)) * Math.cos(a)]; };
  const facing = (a, v) => { const e = 0.02, p = cloth(a, v), q = cloth(a + e, v), u = cloth(a, v + e); return unit(cross([0, 1, 2].map((i) => u[i] - p[i]), [0, 1, 2].map((i) => q[i] - p[i])).map((n) => n)); };
  for (let j = 0; j < rows; j++) { const v = mix(0.02, 1, Math.pow(j / (rows - 1), 0.86)); f.add((t) => { const a = (t - 0.5) * TAU, panel = Math.floor(((a / TAU + 1) % 1) * N + 0.5) % 2, n = facing(a, v); if (n[1] < 0) n.forEach((x, i) => { n[i] = -x; }); return { p: cloth(a, v), n, w: j === rows - 1 ? 1.9 : v > 0.86 && v < 0.93 ? 0.35 : panel ? 1.2 : 0.7, ink: j === rows - 1 ? GOLD : v > 0.93 ? GOLD : panel ? CREAM : LEAF }; }, { skin: j < rows - 1 }); }
  for (let i = 0; i < N; i++) { const a = (i + 0.5) / N * TAU; f.add((t) => ({ p: cloth(a, 0.02 + 1.02 * t, 0.012), n: facing(a, clamp(t, 0.05, 0.97)).map((x) => x), w: 1.5, ink: GOLD }), { lift: 0.2 }); }
  bar(f, (t) => [0, mix(-0.98, 0.56, t), 0], () => 0.021, 6, { ink: CREAM, w: 0.9 });
  bar(f, (t) => { const k = clamp((t - 0.42) / 0.58, 0, 1), a = k * Math.PI * 1.08; return t < 0.42 ? [0, mix(-0.86, -1.2, t / 0.42), 0] : [0.15 - 0.15 * Math.cos(a), -1.2 - 0.15 * Math.sin(a), 0]; }, (t) => 0.044 * Math.min(1, 0.6 + 6 * Math.min(t, 1 - t)), 8, { ink: GOLD, w: 1 });
  bar(f, (t) => [0, mix(0.46, 0.68, t), 0], (t) => mix(0.034, 0.008, t), 6, { ink: GOLD, w: 1 });
  return f;
}

// ------------------------------------------------------------ the stamp. Piece 0 the stamp, 1 what it leaves on the sheet
const TICK = [[-0.3, 0.02], [-0.09, -0.2], [0.33, 0.26]];
const seal = (x, y) => { const r = Math.hypot(x, y), d = stroke(x, y, TICK) - 0.075; if (r > 0.9) return 0; if (r > 0.64) { const a = Math.atan2(y, x), q = Math.abs(((a / TAU * 24) % 1 + 1) % 1 - 0.5) * 2; return r > 0.84 || r < 0.68 ? 1.3 : q < 0.5 ? 1.5 : 0.25; } return d < 0 ? 1.75 : d < 0.05 ? 0 : 0.5; };
export function stamp(phone) {
  const f = build(phone ? 168 : 256), rows = phone ? 78 : 112, R = 0.62, face = phone ? 42 : 58;
  turn(f, [[R, 0, 1], [R, 0.12, 1], [R + 0.05, 0.12, 1], [R + 0.05, 0.3, 1], [R - 0.02, 0.36], [0.4, 0.44], [0.2, 0.56], [0.14, 0.74], [0.13, 0.9], [0.17, 1.02], [0.3, 1.13], [0.36, 1.3], [0.33, 1.48], [0.2, 1.62], [0.02, 1.67]], rows, {
    w: (a, v, y) => (y < 0.12 ? 1.05 : y < 0.3 ? (y > 0.27 || y < 0.15 ? 1.7 : Math.cos(a * 60) > 0 ? 1.25 : 0.4) : y > 0.98 && y < 1.02 || y > 1.29 && y < 1.33 ? 1.8 : 0.95), ink: (a, v, y) => (y < 0.12 ? COPPER : y < 0.3 ? CREAM : GOLD),
  });
  const plate = (piece, down, ink, z) => { for (let j = 0; j < face; j++) { const y = mix(-1, 1, (j + 0.5) / face) * 0.985, x = Math.sqrt(1 - y * y); f.add((t) => { const X = mix(-x, x, t); return { p: [X * R, z, -y * R], n: [0, down ? -1 : 1, 0], w: seal(X, y), ink }; }, { skin: down && j < face - 1, piece, lift: down ? 0 : -3 }); } };
  plate(0, true, COPPER, 0); plate(1, false, COPPER, 0.004);
  [[0, 1], [0, 0.86], [1, 1], [1, 0.93], [1, 0.86], [1, 0.66]].forEach(([piece, r]) => f.add((t) => { const a = (t - 0.5) * TAU; return { p: [r * R * Math.sin(a), piece ? 0.006 : -0.004, r * R * Math.cos(a)], n: [0, piece ? 1 : -1, 0], w: 1.3, ink: COPPER }; }, { piece, lift: piece ? -3 : 0 }));
  shade(f, 0.95, -0.004, 0.1, 0, 6);
  return f;
}

// ------------------------------------------------------------ Buddy. Piece 0 his coin, 1 and 2 his arms, 3 and 4 his legs, 5 his brows; 6 to 10 the coins beside him
const EYE = [0.25, 0.12, 0.105, 0.135];                    // how far from the middle, how high, half its width and height
function face(x, y) {
  for (const s of [-1, 1]) { const e = Math.hypot((x - s * EYE[0]) / EYE[2], (y - EYE[1]) / EYE[3]); if (e < 1) return { w: 1.75, ink: CREAM }; }
  return { w: 1.42 };
}
const SMILE = Array.from({ length: 15 }, (_, i) => { const a = mix(1.17, 1.8, i / 14) * Math.PI; return [0.02 + 0.27 * Math.cos(a), -0.1 + 0.25 * Math.sin(a)]; });
export const COINS = 5;
export function buddy(phone) {
  const f = build(phone ? 184 : 256), sides = phone ? 7 : 9;
  coin(f, 1, 0.34, { rows: phone ? 50 : 70, face, bend: 0.1 });
  [[-1, 1], [1, 2]].forEach(([s, piece]) => {
    bar(f, (t) => [s * (0.02 + 0.13 * Math.sin(t * 2.6)), -0.02 - 0.56 * t, 0.06 * Math.sin(t * 3)], () => 0.05, sides, { piece, ink: CREAM, w: 0.9 }); ball(f, [s * 0.09, -0.64, 0.03], 0.145, phone ? 11 : 15, { piece, ink: CREAM, w: 1.1 }); });
  [[-1, 3], [1, 4]].forEach(([s, piece]) => { bar(f, (t) => [0, -0.4 * t, 0], () => 0.055, sides, { piece, ink: CREAM, w: 0.9 }); ball(f, [s * 0.05, -0.44, 0.09], 0.165, phone ? 10 : 14, { piece, ink: CREAM, w: 1.1, squash: [1, 0.62, 1.5] }); });
  const on = (x, y, up) => [x, y * (1 - 0.1 * x * x), 0.186 + 0.05 * (1 - (x * x + y * y) / 0.74) + up], front = [0, 0, 1];                   // what is cut into his face by hand: dark lines over the rows
  [-1, 1].forEach((s) => {
    f.add((t) => { const a = t * TAU; return { p: on(s * EYE[0] + EYE[2] * 1.07 * Math.sin(a), EYE[1] + EYE[3] * 1.07 * Math.cos(a), 0.012), n: front, w: 1.5, ink: SHADE }; }, { piece: 5 });
    f.add((t) => { const a = t * TAU * 6, r = 0.056 * (1 - t); return { p: on(s * EYE[0] - 0.02 + r * Math.sin(a), EYE[1] + 0.005 + r * Math.cos(a), 0.014), n: front, w: 1.7, ink: SHADE }; }, { piece: 5 });
    f.add((t) => { const a = t * TAU * 3, r = 0.017 * (1 - t); return { p: on(s * EYE[0] - 0.042 + r * Math.sin(a), EYE[1] + 0.03 + r * Math.cos(a), 0.018), n: front, w: 1.1, ink: CREAM }; }, { piece: 5 });
    f.add((t) => { const x = s * EYE[0] + (t - 0.5) * 0.24; return { p: on(x, EYE[1] + 0.225 + 0.035 * Math.sin(Math.PI * t) + (s > 0 ? 0.02 : 0), 0.014), n: front, w: 3.1 * Math.sin(Math.PI * mix(0.12, 0.88, t)), ink: SHADE }; }, { piece: 5 });
  });
  f.add((t) => { const i = Math.min(13.999, t * 14), k = Math.floor(i), q = [0, 1].map((n) => mix(SMILE[k][n], SMILE[k + 1][n], i - k)); return { p: on(q[0], q[1], 0.014), n: front, w: 2.4 * Math.sin(Math.PI * mix(0.1, 0.9, t)), ink: SHADE }; }, { piece: 5 });
  // the coins that have come back, lying on each other: milled edges, and the picture on the top one
  for (let c = 0; c < COINS; c++) {
    const R = 0.62, h = 0.15, piece = 6 + c, ring = (r, y, n, w, skin) => f.add((t) => { const a = (t - 0.5) * TAU; return { p: [r * Math.sin(a), y, r * Math.cos(a)], n: unit([n[0] * Math.sin(a), n[1], n[0] * Math.cos(a)]), w, ink: GOLD }; }, { skin, piece, lift: -2 + c * 0.2, plain: true });
    ring(R, 0.012, [1, -0.2], 1.1, true); ring(R, h - 0.012, [1, 0.4], 1.35, true); ring(R * 0.93, h, [0.2, 1], 1.1, true); ring(R * 0.84, h - 0.01, [-0.4, 1], 0.9, true); ring(0.004, h - 0.01, [0, 1], 0, false);
    f.add(ticks(f, (a, e) => ({ p: [R * 1.004 * Math.sin(a), mix(0.028, h - 0.028, e), R * 1.004 * Math.cos(a)], n: [Math.sin(a), 0, Math.cos(a)], w: 0.8, ink: GOLD })), { piece, lift: -2 + c * 0.2 });
    const rows = c === COINS - 1 ? (phone ? 13 : 20) : 0; for (let j = 0; j < rows; j++) { const r = R * 0.82, y = mix(-1, 1, (j + 0.5) / rows) * r, x = Math.sqrt(Math.max(0, r * r - y * y)); f.add((t) => { const X = mix(-x, x, t), k = pills(X / R, y / R); return { p: [X, h - 0.004, -y], n: [0, 1, 0.1], w: k.w * 0.95, ink: k.ink }; }, { piece, lift: -2 + c * 0.2 }); }
  }
  shade(f, 1.1, -1.375, 0.25, 0, 6);
  return f;
}
export const FORMS = { gullak, umbrella, stamp, buddy };
