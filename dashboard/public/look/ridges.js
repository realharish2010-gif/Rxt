// The ridges of "Your reach landscape" on the graphics chip: engraved ribbons that swell and catch the light, on hills that hide what lies behind them. The
// measurements are look/terrain.js's, in the page's own pixels, so its ruler and its days fit both drawings. Fetched only by a device that can draw it.
import { WebGLRenderer, Scene, Camera, RawShaderMaterial, Mesh, DataTexture, Vector2, Vector4, GLSL3, RGBAFormat, DoubleSide, CustomBlending, OneFactor, OneMinusSrcAlphaFactor } from "/vendor/three-0.169.js";
import { strip, hex } from "/look/engraving.js";
import { SKIRT, CLOSE, LEAF, GOLD, LIGHT, shown, lines } from "/look/terrain.js";

const FLOAT = 1015, NEAREST = 1003;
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
