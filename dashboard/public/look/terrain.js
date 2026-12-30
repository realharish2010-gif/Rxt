// The ground of "Your reach landscape": how numbers become ridges, drawn in two ways with the same measurements.
//   press()  on the graphics chip: engraved ribbons that swell and catch the light
//   pen()    with the plain drawing board, for a device that can't do that, or that asks for less motion
// Every day is one ridge and every post one peak on it. The view is PARALLEL: there is no vanishing point, so the same number is the same height on every
// day and one ruler measures all of them. A peak's tip lies exactly at its number; nothing in the ground adds to it.
// Everything is in the page's own pixels. "front" is the day that lies nearest (0 is the first day, and it may lie between two days while you travel).
import { WebGLRenderer, Scene, Camera, RawShaderMaterial, Mesh, DataTexture, Vector2, Vector4, GLSL3, RGBAFormat, DoubleSide, CustomBlending, OneFactor, OneMinusSrcAlphaFactor } from "/vendor/three-0.169.js";
import { strip, hex } from "/look/engraving.js";

const FLOAT = 1015, NEAREST = 1003, SKIRT = 0.29, CLOSE = 0.075;      // how far a peak's foot reaches towards the next day, in days · the lines stand closer where a day's ridge runs
const LEAF = "#5fae86", GOLD = "#e3bd6c", LIGHT = "#f3ebd8";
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
const shown = (S, z) => smooth(S.g.seen + 0.1, S.g.seen - 0.75, z) * smooth(-0.95, -0.42, z);
const place = (i, per) => { const s = i / per; return s - CLOSE * Math.sin(s * 2 * Math.PI); };
const lines = (S) => { const g = S.g, first = Math.floor((S.front - g.seen) * g.per), last = Math.ceil((S.front + 0.95) * g.per); return { first, count: last - first + 1 }; };

// ------------------------------------------------------------ on the graphics chip
const PLACE = `
precision highp float; precision highp int; precision highp sampler2D;
in vec2 at;                    // along the line, 0 to 1 · which side of it
uniform sampler2D uRows; uniform vec2 uGrid;           // points in a row, days
uniform vec4 uBox, uView;      // left, base, width, height of the highest · step right and up for each day back, days in view, the far end
uniform vec2 uSize, uLift;     // the canvas · which day is lifted and how far
uniform float uFront, uFirst, uPer, uRise, uTurn, uCome;
float place(float i) { float s = i / uPer; return s - ${CLOSE} * sin(s * 6.2831853); }      // which day a line belongs to
float fall(float e) { e /= ${SKIRT}; return exp(-e * e); }
float rising(float d) { float back = clamp(1.0 - (uFront - d) / (uView.z - 1.0), 0.0, 1.0), k = clamp(uRise * 1.8 - 0.8 * back, 0.0, 1.0); return 1.0 - pow(1.0 - k, 3.0); }
vec4 row(float d, int c) { return d < 0.0 || d > uGrid.y - 0.5 ? vec4(0.0) : texelFetch(uRows, ivec2(c, int(d + 0.5)), 0); }
float crest(float d, int c) { vec4 r = row(d, c); return mix(r.r, r.g, uTurn) * rising(d); }
float high(float u, int c) { float d = floor(u + 0.001), e = u - d; return max(crest(d, c) * fall(e), crest(d + 1.0, c) * fall(e - 1.0)); }
float lifted(float u) { float e = (u - uLift.x) / 0.42; return uLift.y * exp(-e * e); }
float come(float z) { float k = clamp(uCome * 1.7 - 0.7 * clamp(z / uView.z, 0.0, 1.0), 0.0, 1.0); return 1.0 - pow(1.0 - k, 3.0); }      // the lines run down from the sheet above, the nearest first
vec2 onto(float t, float z, float h, float up) {
  vec2 p = vec2(uBox.x + t * uBox.z + z * uView.x, uBox.y - z * uView.y - h * uBox.w - up);
  return vec2(p.x, mix(-14.0, p.y, come(z)));
}
vec4 clip(vec2 p, float z, float near) { return vec4(p.x / uSize.x * 2.0 - 1.0, 1.0 - p.y / uSize.y * 2.0, (z + 3.0) / (uView.z + 6.0) * 2.0 - 1.0 - near, 1.0); }
`;
const RIDGE = PLACE + `
out vec4 vInk; out vec4 vHow; flat out float vDay;     // across, half width, along in px, height · slope, by hand, unfinished, how far back
void main() {
  float u = place(uFirst + float(gl_InstanceID)), z = uFront - u, last = uGrid.x - 1.0; int c = int(at.x * last + 0.5), n = min(c + 1, int(last)), b = max(c - 1, 0);
  float h = high(u, c), up = lifted(u), day = floor(u + 0.5), main_ = 1.0 - step(0.01, abs(u - day));
  vec2 p = onto(at.x, z, h, up), q = onto(float(n) / last, z, high(u, n), up), o = onto(float(b) / last, z, high(u, b), up), dir = normalize(q - o + vec2(1e-4, 0.0));
  float near = clamp(1.0 - z / uView.z, 0.0, 1.0), steep = abs(dir.y), w = mix(0.42, 0.9, near) + main_ * mix(0.6, 1.1, near) + 0.55 * steep * smoothstep(0.02, 0.3, h), half_ = 0.5 * w + 1.0;
  vec4 r = row(day, c); vInk = vec4(at.y * half_, 0.5 * w, p.x, h); vHow = vec4(dir.y, r.a, r.b * main_, z); vDay = main_ + (day < -0.5 ? 2.0 : 0.0);
  gl_Position = clip(p + vec2(-dir.y, dir.x) * at.y * half_, z, 0.0095);
}`;
// the ground between two lines: it hides what lies behind it, and its flanks carry a breath of light
const HILL = PLACE + `
out vec3 vBody;                // height, which way it falls, how far back
void main() { float u = place(uFirst + float(gl_InstanceID) + 0.5 + 0.5 * at.y), z = uFront - u; int c = int(at.x * (uGrid.x - 1.0) + 0.5), last = int(uGrid.x) - 1;
  float h = high(u, c); vBody = vec3(h, high(u, min(c + 1, last)) - high(u, max(c - 1, 0)), z); gl_Position = clip(onto(at.x, z, h, lifted(u)), z, 0.0); }`;
// the lifted ridge: a strip of foil that runs out from the tip along its edge
const FOIL = PLACE + `
uniform vec4 uFoil;            // the time of its tip, how far it has run, its day, how strong
out vec4 vInk; out vec2 vRun;
vec2 edge(float t, out float h) {
  float x = clamp(t, 0.0, 1.0) * (uGrid.x - 1.0), k = fract(x); int c = int(floor(x)), n = min(c + 1, int(uGrid.x) - 1); h = mix(crest(uFoil.z, c), crest(uFoil.z, n), k);
  return onto(clamp(t, 0.0, 1.0), uFront - uFoil.z, h, uLift.y);
}
void main() {
  float s = at.x * 2.0 - 1.0, t = uFoil.x + sign(s) * pow(abs(s), 1.6) * uFoil.y, e = uFoil.y * 0.004, h, h2; vec2 p = edge(t, h), dir = normalize(edge(t + e, h2) - edge(t - e, h2) + vec2(1e-4, 0.0));
  float w = 3.5 * (1.0 - 0.75 * s * s * s * s), half_ = 0.5 * w + 1.0; vInk = vec4(at.y * half_, 0.5 * w, p.x, h); vRun = vec2(s, p.y);
  gl_Position = clip(p + vec2(-dir.y, dir.x) * at.y * half_, uFront - uFoil.z, 0.012);
}`;
const MARK = PLACE + `
uniform sampler2D uPosts; uniform vec3 uPick;          // the one that is chosen, the one under the mouse, the size of a mark
out vec4 vInk; flat out vec2 vKind;
void main() {
  vec4 p = texelFetch(uPosts, ivec2(gl_InstanceID, 0), 0); float z = uFront - p.y, id = float(gl_InstanceID), big = id == uPick.x ? 1.5 : id == uPick.y ? 1.4 : 1.0, R = uPick.z * big + 1.5;
  vec2 q = vec2(at.x * 2.0 - 1.0, at.y) * R; vInk = vec4(q, uPick.z * big, 0.0);
  vKind = vec2(p.w, smoothstep(uView.z + 0.1, uView.z - 0.75, z) * smoothstep(-0.95, -0.42, z) * smoothstep(0.55, 1.0, uRise));
  gl_Position = clip(onto(p.x, z, p.z * rising(p.y), lifted(p.y)) + q, z, 0.016);
}`;
const HEAD = "precision highp float; uniform float uDpr, uGlint; uniform vec3 uInk[4]; in vec4 vInk; out vec4 ink;\n";
const BODY_INK = `precision highp float; uniform vec3 uDark, uInk[4]; uniform vec4 uView; in vec3 vBody; out vec4 ink;
void main() {
  float near = clamp(1.0 - vBody.z / uView.z, 0.0, 1.0), lit = clamp(vBody.y * 9.0, -1.0, 1.0), k = 0.035 + 0.05 * near + 0.1 * smoothstep(0.0, 0.5, vBody.x) + 0.1 * max(lit, 0.0) - 0.05 * max(-lit, 0.0);
  float a = smoothstep(uView.z + 0.1, uView.z - 0.75, vBody.z) * smoothstep(-0.95, -0.42, vBody.z); ink = vec4(mix(uDark, uInk[0], max(k, 0.0)) * a, a);
}`;
const RIDGE_INK = HEAD + `
in vec4 vHow; flat in float vDay; uniform vec4 uView;
void main() {
  float w = max(vInk.y, 0.5 / uDpr), a = (1.0 - smoothstep(w - 0.5 / uDpr, w + 0.5 / uDpr, abs(vInk.x))) * min(1.0, vInk.y / w), z = vHow.w, near = clamp(1.0 - z / uView.z, 0.0, 1.0), day = mod(vDay, 2.0);
  vec3 col = mix(uInk[0], mix(uInk[1], uInk[2], vHow.y * 0.75), smoothstep(0.02, 0.62, vInk.w)); col = mix(col, uInk[2] * 0.55 + col * 0.45, day);
  col *= 1.0 - 0.34 * vHow.x * smoothstep(0.01, 0.12, vInk.w);                 // the light stands on the left: one flank of a peak is bright, the other lies in shade
  float shine = exp(-pow((vInk.z - uGlint) / 90.0, 2.0)); col += vec3(0.3, 0.26, 0.17) * shine; a *= mix(0.27 + 0.4 * near, 0.62 + 0.38 * near, day) + 0.25 * shine;
  if (vHow.z > 0.5) a *= step(0.46, fract(vInk.z / 7.0));                       // still without its number: the line is not finished here
  if (vDay > 1.5) a *= 0.34;
  a *= smoothstep(uView.z + 0.1, uView.z - 0.75, z) * smoothstep(-0.95, -0.42, z); ink = vec4(min(col, 1.0) * a, a);
}`;
const FOIL_INK = HEAD + `
in vec2 vRun; uniform vec4 uFoil; uniform float uGhost;
void main() {
  float w = vInk.y, a = 1.0 - smoothstep(w - 0.5 / uDpr, w + 0.5 / uDpr, abs(vInk.x)), f = 0.5 + 0.5 * sin(vInk.z * 0.09 + vRun.y * 0.05), hot = exp(-pow((vRun.x - uGlint) / 0.13, 2.0));
  vec3 col = mix(uInk[3], vec3(1.0, 0.94, 0.77), f * f) + 0.35 * hot; a *= uFoil.w * uGhost; ink = vec4(min(col, 1.0) * a, a);
}`;
const MARK_INK = HEAD + `
flat in vec2 vKind; uniform vec3 uDark;
void main() {
  float R = vInk.z, d = length(vInk.xy), s = 0.6 / uDpr, disc = 1.0 - smoothstep(R - s, R + s, d), hole = 1.0 - smoothstep(R - 1.5 - s, R - 1.5 + s, d), a = disc * vKind.y * step(vKind.x, 1.5);
  ink = vec4(vKind.x < 0.5 ? uInk[1] : mix(uInk[2], uDark, hole), 1.0) * a;                 // a dot for the bot's posts, a ring for the ones put up by hand
}`;

export function press(canvas, opt) {
  const gl = (opt && opt.context) || canvas.getContext("webgl2", { alpha: true, antialias: false, depth: true, stencil: false, premultipliedAlpha: true, powerPreference: "default", failIfMajorPerformanceCaveat: true }); if (!gl) return null;
  const paper = new WebGLRenderer({ canvas, context: gl, alpha: true, antialias: false }); paper.setClearColor(0, 0);
  const n = (x) => ({ value: x }), v = (...x) => n(x.length > 2 ? new Vector4(...x) : new Vector2(...x)), sheet = (data, w, h) => { const t = new DataTexture(data, w, h, RGBAFormat, FLOAT); t.magFilter = t.minFilter = NEAREST; t.needsUpdate = true; return t; };
  const u = { uRows: n(sheet(new Float32Array(4), 1, 1)), uPosts: n(sheet(new Float32Array(4), 1, 1)), uGrid: v(1, 1), uBox: v(0, 0, 1, 1), uView: v(0, 0, 1, 0), uSize: v(1, 1), uLift: v(0, 0), uFoil: v(0, 0, 0, 0), uFront: n(0), uFirst: n(0), uPer: n(8), uRise: n(1), uTurn: n(1), uCome: n(1), uDpr: n(1), uGlint: n(-1e4), uPick: n(hex("#000000")), uInk: n([LEAF, GOLD, LIGHT, "#c98a35"].map(hex)), uDark: n(hex("#0c1f17")) };
  const kind = (vertexShader, fragmentShader, more, own) => new RawShaderMaterial(Object.assign({ glslVersion: GLSL3, uniforms: Object.assign({}, u, own), vertexShader, fragmentShader, side: DoubleSide, transparent: true, depthWrite: false, blending: CustomBlending, blendSrc: OneFactor, blendDst: OneMinusSrcAlphaFactor, blendSrcAlpha: OneFactor, blendDstAlpha: OneMinusSrcAlphaFactor }, more));
  const scene = new Scene(), eye = new Camera(), foilGlint = n(-9);
  let parts = [], cut = 0;
  const build = (points) => {
    parts.forEach((m) => { scene.remove(m); m.geometry.dispose(); }); const old = parts.map((m) => m.material); cut = points;
    const mats = old.length ? old : [kind(HILL, BODY_INK, { transparent: false, blending: 0, depthWrite: true, polygonOffset: true, polygonOffsetFactor: 1, polygonOffsetUnits: 1 }), kind(RIDGE, RIDGE_INK), kind(FOIL, FOIL_INK, { depthTest: false }, { uGhost: n(0.3), uGlint: foilGlint }), kind(FOIL, FOIL_INK, {}, { uGhost: n(1), uGlint: foilGlint }), kind(MARK, MARK_INK)];
    parts = [strip(points, 1), strip(points, 1), strip(150, 1), strip(150, 1), strip(2, 1)].map((geo, i) => { const m = new Mesh(geo, mats[i]); m.frustumCulled = false; m.renderOrder = i; scene.add(m); return m; });
  };
  build(2);
  return {
    gl, kind: "press", ready: paper.compileAsync ? paper.compileAsync(scene, eye) : Promise.resolve(),
    size(g, dpr) { paper.setPixelRatio(dpr); paper.setSize(g.W, g.H, false); u.uSize.value.set(g.W, g.H); u.uDpr.value = dpr; u.uBox.value.set(g.x0, g.y0, g.w, g.peak); u.uView.value.set(g.dx, g.dy, g.seen, 0); u.uPer.value = g.per; if (cut !== g.points) build(g.points); },
    numbers(R, posts, max) {
      [u.uRows, u.uPosts].forEach((t) => t.value.dispose()); u.uRows.value = sheet(R.data, R.P, R.D); u.uGrid.value.set(R.P, R.D);
      const d = new Float32Array(Math.max(1, posts.length) * 4); posts.forEach((p, i) => d.set([p.min / 1440, p.d, p.state === "in" ? p.r / max : 0, p.state !== "in" ? 2 : p.hand ? 1 : 0], i * 4)); u.uPosts.value = sheet(d, Math.max(1, posts.length), 1); parts[4].geometry.instanceCount = posts.length;
    },
    dark(c) { u.uDark.value = hex(c); },
    draw(S) {
      const L = lines(S); parts[0].geometry.instanceCount = L.count - 1; parts[1].geometry.instanceCount = L.count;
      u.uFirst.value = L.first; u.uFront.value = S.front; u.uRise.value = S.rise; u.uTurn.value = S.turn; u.uCome.value = S.come; u.uLift.value.set(S.lift[0], S.lift[1]); u.uGlint.value = S.glint; foilGlint.value = S.foil[4];
      u.uFoil.value.set(S.foil[0], S.foil[1], S.foil[2], S.foil[3] * shown(S, S.front - S.foil[2])); parts[2].visible = parts[3].visible = S.foil[3] > 0.01 && S.foil[1] > 0.0005; u.uPick.value.set(S.pick === null ? -1 : S.pick, S.hot === null ? -1 : S.hot, S.g.small ? 3.1 : 3.5); parts[4].visible = S.come > 0.99 && S.rise > 0.55 && S.posts.length > 0;
      paper.render(scene, eye);
    },
    end() { parts.forEach((m) => { m.geometry.dispose(); m.material.dispose(); }); u.uRows.value.dispose(); u.uPosts.value.dispose(); paper.dispose(); if (!(opt && opt.context)) paper.forceContextLoss(); },
  };
}

// ------------------------------------------------------------ with the drawing board: the same land in plain lines, from the back to the front
export function pen(canvas) {
  const x = canvas.getContext("2d"); let g = null, dpr = 1, dark = "#0c1f17"; const rgb = (c) => [1, 3, 5].map((i) => parseInt(c.slice(i, i + 2), 16)), A = rgb(LEAF), B = rgb(GOLD), C = rgb(LIGHT);
  return {
    kind: "pen", ready: Promise.resolve(), numbers() {}, end() {}, dark(c) { dark = c; },
    size(to, d) { g = to; dpr = d; canvas.width = Math.round(g.W * d); canvas.height = Math.round(g.H * d); },
    draw(S) {
      const L = lines(S), P = S.rows.P, every = P > 200 ? 2 : 1; x.setTransform(dpr, 0, 0, dpr, 0, 0); x.clearRect(0, 0, g.W, g.H); x.lineJoin = "round";
      const marks = (z0, z1) => S.posts.forEach((p, i) => { if (p.state !== "in") return; const [px, py, z] = tip(S, p); if (z >= z0 || z < z1) return; const a = shown(S, z); if (a < 0.02) return; const R = (g.small ? 3.1 : 3.5) * (i === S.pick ? 1.5 : i === S.hot ? 1.4 : 1); x.globalAlpha = a; x.beginPath(); x.arc(px, py, R - (p.hand ? 0.75 : 0), 0, 7);
        x.fillStyle = p.hand ? dark : GOLD; x.fill(); if (p.hand) { x.strokeStyle = LIGHT; x.lineWidth = 1.5; x.stroke(); } x.globalAlpha = 1; });
      let was = 1e9;
      for (let i = 0; i < L.count; i++) {
        const u = place(L.first + i, g.per), z = S.front - u, d = Math.floor(u + 0.001), e = u - d, day = Math.round(u), main = Math.abs(u - day) < 0.01, up = lifted(S, u), a = shown(S, z), near = clamp(1 - z / g.seen, 0, 1), f0 = fall(e), f1 = fall(e - 1), pts = []; let top = 0, hand = 0;
        for (let c = 0; c < P; c += every) { let h = Math.max(crest(S, d, c) * f0, crest(S, d + 1, c) * f1); if (every > 1 && c + 1 < P) h = Math.max(h, Math.max(crest(S, d, c + 1) * f0, crest(S, d + 1, c + 1) * f1)); if (h > top) { top = h; hand = S.rows.data[(clamp(day, 0, S.rows.D - 1) * P + c) * 4 + 3]; } pts.push(at(g, c / (P - 1), z, h)); }
        const way = () => { x.beginPath(); pts.forEach((p, k) => (k ? x.lineTo(p[0], p[1] - up) : x.moveTo(p[0], p[1] - up))); };
        way(); x.lineTo(pts[pts.length - 1][0], g.H); x.lineTo(pts[0][0], g.H); x.closePath(); x.globalAlpha = smooth(-0.6, -0.4, z); x.fillStyle = dark; x.fill(); x.globalAlpha = 1;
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
