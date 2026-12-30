// The ground of "Your reach landscape": how numbers become ridges, and a way to draw them with the plain drawing board, for a device that can't do more or
// that asks for less motion. look/ridges.js draws the same measurements on the graphics chip.
// Every day is one ridge and every post one peak on it. The view is PARALLEL: there is no vanishing point, so the same number is the same height on every
// day and one ruler measures all of them. A peak's tip lies exactly at its number; nothing in the ground adds to it.
// Everything is in the page's own pixels. "front" is the day that lies nearest (0 is the first day, and it may lie between two days while you travel).

export const SKIRT = 0.29, CLOSE = 0.075;      // how far a peak's foot reaches towards the next day, in days · the lines stand closer where a day's ridge runs
export const LEAF = "#5fae86", GOLD = "#e3bd6c", LIGHT = "#f3ebd8";
const clamp = (v, a, b) => Math.min(b, Math.max(a, v)), smooth = (a, b, v) => { const t = clamp((v - a) / (b - a), 0, 1); return t * t * (3 - 2 * t); }, mix = (a, b, k) => a + (b - a) * k;

// ------------------------------------------------------------ where everything lies
export function shape(W, small, edge) {
  const g = small ? { seen: 7, dx: 4.5, dy: 33, peak: 172, left: 62, right: 53, foot: 27, top: 14, per: 10, points: 190 }
    : { seen: 9, dx: Math.round(clamp(W * 0.0135, 13, 24)), dy: 27, peak: 232, left: edge + 82, right: edge + 74, foot: 34, top: 14, per: 12, points: 420 };
  g.W = W; g.small = small; g.lip = 0.45; g.w = W - g.left - g.right - g.dx * (g.seen - 1); g.H = Math.round(g.top + g.peak + g.dy * (g.seen - 1 + g.lip) + g.foot); g.x0 = g.left; g.y0 = g.H - g.foot - g.dy * g.lip;
  g.wide = Math.max(0.42, (small ? 6.4 : 9) / (g.w / 24)) / 24;       // half the width of a peak, as a part of the day
  return g;
}
export const at = (g, t, z, h) => [g.x0 + t * g.w + z * g.dx, g.y0 - z * g.dy - h * g.peak];      // t: the time of day, 0 to 1 · z: days back from the front · h: 0 to 1 of the highest number

// ------------------------------------------------------------ the numbers as ridges: one row for every day
export function rows(days, posts, max, g, before) {
  const P = g.points, D = Math.max(1, days.length), data = new Float32Array(P * D * 4);
  posts.forEach((p) => {
    const t = p.min / 1440, r = p.state === "in" ? p.r / max : 0, row = p.d * P * 4, mid = Math.round(t * (P - 1));
    if (r) for (let c = 0; c < P; c++) { const e = (c / (P - 1) - t) / g.wide, h = c === mid ? r : r / Math.pow(1 + e * e, 1.5), k = row + c * 4; if (h > data[k + 1]) { data[k + 1] = h; data[k + 3] = p.hand ? 1 : 0; } }
    else for (let c = 0; c < P; c++) if (Math.abs(c / (P - 1) - t) < 1.5 / 24) data[row + c * 4 + 2] = 1;
  });
  for (let k = 0; k < data.length; k += 4) data[k] = data[k + 1];
  if (before) before(data, P);                                       // what stood there until now, so that the land can change shape instead of jumping
  return { data, P, D };
}

const rising = (S, d) => { const back = clamp(1 - (S.front - d) / (S.g.seen - 1), 0, 1), k = clamp(S.rise * 1.8 - 0.8 * back, 0, 1); return 1 - Math.pow(1 - k, 3); };       // the far days first
const crest = (S, d, c) => { const R = S.rows; if (d < 0 || d >= R.D) return 0; const k = (d * R.P + c) * 4; return mix(R.data[k], R.data[k + 1], S.turn) * rising(S, d); };
const fall = (e) => { e /= SKIRT; return Math.exp(-e * e); };
export const lifted = (S, u) => { const e = (u - S.lift[0]) / 0.42; return S.lift[1] * Math.exp(-e * e); };
export const tip = (S, p) => { const z = S.front - p.d, [x, y] = at(S.g, p.min / 1440, z, p.state === "in" ? p.r / S.max * rising(S, p.d) : 0); return [x, y - lifted(S, p.d), z]; };
export const shown = (S, z) => smooth(S.g.seen + 0.1, S.g.seen - 0.75, z) * smooth(-0.95, -0.42, z);
const place = (i, per) => { const s = i / per; return s - CLOSE * Math.sin(s * 2 * Math.PI); };
export const lines = (S) => { const g = S.g, first = Math.floor((S.front - g.seen) * g.per), last = Math.ceil((S.front + 0.95) * g.per); return { first, count: last - first + 1 }; };

// ------------------------------------------------------------ with the drawing board: the same land in plain lines, from the back to the front
export function pen(canvas) {
  const x = canvas.getContext("2d"); let g = null, dpr = 1, dark = "#0c1f17"; const rgb = (c) => [1, 3, 5].map((i) => parseInt(c.slice(i, i + 2), 16)), A = rgb(LEAF), B = rgb(GOLD), C = rgb(LIGHT);
  return {
    kind: "pen", ready: Promise.resolve(), numbers() {}, end() {}, dark(c) { dark = c; },
    size(to, d) { g = to; dpr = d; canvas.width = Math.round(g.W * d); canvas.height = Math.round(g.H * d); },
    draw(S) {
      const L = lines(S), P = S.rows.P, every = P > 200 ? (S.busy ? 3 : 2) : 1; x.setTransform(dpr, 0, 0, dpr, 0, 0); x.clearRect(0, 0, g.W, g.H); x.lineJoin = "round";
      const marks = (z0, z1) => S.posts.forEach((p, i) => { if (p.state !== "in") return; const [px, py, z] = tip(S, p); if (z >= z0 || z < z1) return; const a = shown(S, z); if (a < 0.02) return; const R = (g.small ? 3.1 : 3.5) * (i === S.pick ? 1.5 : i === S.hot ? 1.4 : 1); x.globalAlpha = a; x.beginPath(); x.arc(px, py, R - (p.hand ? 0.75 : 0), 0, 7);
        x.fillStyle = p.hand ? dark : GOLD; x.fill(); if (p.hand) { x.strokeStyle = LIGHT; x.lineWidth = 1.5; x.stroke(); } x.globalAlpha = 1; });
      let was = 1e9;
      for (let i = 0; i < L.count; i++) {
        const u = place(L.first + i, g.per), z = S.front - u, d = Math.floor(u + 0.001), e = u - d, day = Math.round(u), main = Math.abs(u - day) < 0.01, up = lifted(S, u), a = shown(S, z); if (S.busy && (L.first + i) & 1) continue;             // every second thin line while it moves: nobody can count them then, and a slow device keeps up
        const near = clamp(1 - z / g.seen, 0, 1), f0 = fall(e), f1 = fall(e - 1), pts = []; let top = 0, hand = 0;
        const R = S.rows, inside = (n) => n >= 0 && n < R.D, k0 = inside(d) ? f0 * rising(S, d) : 0, k1 = inside(d + 1) ? f1 * rising(S, d + 1) : 0, r0 = d * P * 4, r1 = r0 + P * 4, own = (clamp(day, 0, R.D - 1) * P) * 4;
        const high = (c) => Math.max(k0 > 0.004 ? k0 * mix(R.data[r0 + c * 4], R.data[r0 + c * 4 + 1], S.turn) : 0, k1 > 0.004 ? k1 * mix(R.data[r1 + c * 4], R.data[r1 + c * 4 + 1], S.turn) : 0);
        for (let c = 0; c < P; c += every) { let h = 0; for (let n = c; n < c + every && n < P; n++) h = Math.max(h, high(n)); if (h > top) { top = h; hand = R.data[own + c * 4 + 3]; } pts.push(at(g, c / (P - 1), z, h)); }
        const way = () => { x.beginPath(); pts.forEach((p, k) => (k ? x.lineTo(p[0], p[1] - up) : x.moveTo(p[0], p[1] - up))); };
        const foot = g.y0 - z * g.dy + 4; way(); x.lineTo(pts[pts.length - 1][0], foot); x.lineTo(pts[0][0], foot); x.closePath(); x.globalAlpha = smooth(-0.6, -0.4, z); x.fillStyle = dark; x.fill(); x.globalAlpha = 1;
        if (a > 0.02) {
          const flank = top > 0.02, y0 = g.y0 - z * g.dy - up, hi = C.map((c, k) => mix(B[k], c, hand * 0.75)), ink = (k) => A.map((c, j) => { const q = mix(c, hi[j], k); return Math.round(main ? C[j] * 0.55 + q * 0.45 : q); }).join();
          if (flank) { const s = x.createLinearGradient(0, y0, 0, y0 - 0.62 * g.peak); s.addColorStop(0, `rgb(${ink(0)})`); s.addColorStop(1, `rgb(${ink(1)})`); x.strokeStyle = s; } else x.strokeStyle = `rgb(${ink(0)})`;
          x.globalAlpha = a * (main ? 0.62 + 0.38 * near : 0.27 + 0.4 * near) * (day < 0 ? 0.34 : 1); x.lineWidth = mix(0.6, 1.15, near) + (main ? mix(0.5, 0.95, near) : 0);
          const open = main && day >= 0 && day < S.rows.D ? S.posts.filter((p) => p.d === day && p.state !== "in") : [];
          if (open.length) { const cut = open.map((p) => [at(g, (p.min - 90) / 1440, z, 0)[0], at(g, (p.min + 90) / 1440, z, 0)[0]]); [false, true].forEach((dash) => { x.save(); x.beginPath(); if (!dash) { x.rect(0, 0, g.W, g.H); } cut.forEach(([l, r]) => x.rect(l, 0, r - l, g.H)); x.clip(dash ? "nonzero" : "evenodd"); way(); x.setLineDash(dash ? [3.8, 3.2] : []); x.stroke(); x.restore(); }); } else { way(); x.stroke(); }
          if (main && S.foil[3] > 0.01 && day === S.foil[2]) {
            const l = Math.max(0, S.foil[0] - S.foil[1]), r = Math.min(1, S.foil[0] + S.foil[1]), from = pts.filter((p, k) => { const t = k * every / (P - 1); return t >= l && t <= r; }); const s = x.createLinearGradient(g.x0 + z * g.dx + l * g.w, 0, g.x0 + z * g.dx + r * g.w, 0); [[0, "#c98a35"], [0.3, "#e3bd6c"], [0.5, "#fff0c4"], [0.7, "#e3bd6c"], [1, "#c98a35"]].forEach(([k, c]) => s.addColorStop(k, c));
            x.beginPath(); from.forEach((p, k) => (k ? x.lineTo(p[0], p[1] - up) : x.moveTo(p[0], p[1] - up))); x.globalAlpha = S.foil[3] * a; x.strokeStyle = s; x.lineWidth = 3.2; x.lineCap = "round"; x.stroke(); x.lineCap = "butt";
          }
          x.globalAlpha = 1;
        }
        marks(was, z); was = z;
      }
      marks(was, -9);
    },
  };
}
