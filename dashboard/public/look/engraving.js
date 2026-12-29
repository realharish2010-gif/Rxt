// The engraving engine: one set of engraved lines that can take any shape and always moves from one shape to the next, never cuts.
// Every line is a thin ribbon whose place is worked out on the graphics chip. A page gives it settings, and the lines follow:
//   shape   carve (lines laid flat over a headline, lifted where its letters are) → land (a landscape with a travelling heartbeat)
//           → tangle (loose strands out of register). Each step is a number from 0 to 1, so any place in between is a real place
//   energy  how high the beats stand and how much the ground rolls
//   colour  two inks for paper and two for the green plate; "seam" says where on the screen one ends and the other begins
//   lines   how many, changed at any time (that is also how a slow device gets less work)
// Everything is measured in the page's own pixels, with a distance: x and y on the screen, and how far away the point lies.
// The canvas is see-through: hills hide what is behind them through the depth buffer, and the page's paper shows between the lines.
import { WebGLRenderer, Scene, Camera, InstancedBufferGeometry, BufferAttribute, RawShaderMaterial, Mesh, DataTexture, Vector2, Vector3, Vector4, GLSL3, LinearFilter, DoubleSide, CustomBlending, OneFactor, OneMinusSrcAlphaFactor } from "/vendor/three-0.169.js";

export const BEATS = 32, QUIET = 8;            // beats before the pattern repeats · places the lines keep clear of

// ------------------------------------------------------------ where the lines go
const PLACE = `
precision highp float;
#define BEATS ${BEATS}
#define QUIET ${QUIET}
in vec2 at;                    // along the line, 0 to 1 · which side of it, -1 or 1
uniform vec2 uSize, uShift;
uniform float uTime, uCount, uEnds, uLand, uTangle, uDrift, uRoll, uReach, uFan, uPoints, uWide;
uniform vec4 uCam;             // focal length, middle, horizon, height of the eye
uniform vec4 uRows;            // first and last row under the horizon, how they spread, and how far they crowd at both ends
uniform vec4 uPulse;           // beats per step, start, height, how far away the ridge runs
uniform vec2 uBeat[BEATS];     // when each beat comes, how strong it is
uniform vec3 uCarve;           // top and bottom of the headline, how far its letters lift
uniform sampler2D uRelief; uniform vec4 uReliefBox;
uniform vec4 uHand;            // a finger or the mouse: x, y, reach, strength
uniform vec4 uQuiet[QUIET]; uniform vec2 uQuietK[QUIET];   // middle and half size · soft edge, strength
out vec4 vInk;                 // across the line in px, half its width, nearness, how inked
flat out float vOdd;
const float TAU = 6.2831853, STRAND = 6.0;   // loose lines still hang together, six to a strand
float hash(float n) { return fract(sin(n * 12.9898 + 4.1414) * 43758.5453); }
float bump(float d, float w) { d /= w; return exp(-d * d); }

// one heartbeat: a small rise, a dip, the peak, a deeper dip, a long low wave. soft: how wide the finest part is
float beat(float d, float soft) {
  return 0.12 * bump(d + 0.17, max(0.035, soft)) - 0.2 * bump(d + 0.045 + soft * 0.4, max(0.016, soft)) + bump(d, max(0.017, soft)) - 0.42 * bump(d - 0.045 - soft * 0.5, max(0.02, soft)) + 0.22 * bump(d - 0.2, max(0.05, soft));
}
float pulse(float a, float soft) {
  float c = floor(a / 0.92), y = 0.0;
  for (int n = -1; n <= 1; n++) { float m = c + float(n); vec2 b = uBeat[int(mod(m, float(BEATS)))]; y += beat(a - m * 0.92 - b.x, soft) * b.y; }
  return y;
}
// the height of the ground: beats that run away from you as ridges, a second, quieter range behind them, and ground that rolls
float ground(float x, float D) {
  float far = D / uPulse.w, a = x * uPulse.x * pow(far, uFan - 1.0) + uPulse.y - uTime * 0.5, y = 0.0;
  float lean = 0.62 * (far - 1.0) + 0.05 * sin(far * 9.0);
  float b1 = a - lean, w1 = 0.8 + 0.25 * sin(floor(b1 / 0.92) * 1.7);
  float in_ = far - w1 - 0.1;
  y += pulse(b1, 0.046) * bump(in_, in_ < 0.0 ? uReach : 0.24) * min(1.0, sqrt(far));
  y += 0.55 * pulse(a * 0.8 + 0.9 * (far - 1.0) + 11.3, 0.07) * bump(far - 1.72, 0.26);
  float roll = 0.13 * sin(x * 0.8 + D * 0.9 + uTime * 0.12) + 0.07 * sin(x * 1.9 - D * 0.7 - uTime * 0.17) + 0.05 * sin(x * 0.37 + D * 0.31);
  return y * uPulse.z + roll * uRoll * smoothstep(0.03, 0.4, far);
}

// ---- the shapes. Each answers x and y on the screen and a distance
vec3 land(float l, float t) {
  float sx = mix(-uEnds, uSize.x + uEnds, t), under = mix(uRows.x, uRows.y, mix(pow(l, uRows.z), l * l * (3.0 - 2.0 * l), uRows.w)), D = uCam.x * uCam.w / under;
  return vec3(sx, uCam.z + under - ground((sx - uCam.y) * D / uCam.x, D) * uCam.x / D, D);
}
vec3 carve(float l, float t, out float ink) {
  float sx = mix(-uEnds, uSize.x + uEnds, t), y = mix(uCarve.x, uCarve.y, l);
  vec2 h = texture(uRelief, (vec2(sx, y) - uReliefBox.xy) / uReliefBox.zw).rg;
  ink = h.r;
  return vec3(sx, y - uCarve.z * (h.r + 0.55 * h.g * (1.0 + 0.4 * sin(sx * 0.03 + y * 0.05))) + 3.0 * sin(sx * 0.012 + y * 0.03), uPulse.w * (1.15 - 0.3 * l));
}
// how close a point is to something that must stay calm, 0 to 1
float near(vec2 p, vec4 r, float soft) { vec2 d = max(abs(p - r.xy) - r.zw, 0.0); return 1.0 - smoothstep(0.0, soft, length(d)); }
vec3 tangle(float i, float t) {
  float strand = floor(i / STRAND), j = i - strand * STRAND - (STRAND - 1.0) * 0.5, a = hash(strand), b = hash(strand + 31.0), c = hash(strand + 67.0), way = c > 0.5 ? 1.0 : -1.0;
  float D = uPulse.w * mix(1.9, 0.42, b), size = uPulse.w / D;
  float sx = mix(-0.28 * uSize.x, 1.28 * uSize.x, t);
  float y = (fract((strand + 0.5) * STRAND / uCount + 0.05 * a - uDrift * (0.25 + 0.35 * size)) * 1.26 - 0.13) * uSize.y;
  y += uSize.y * 0.07 * sin(t * 5.0 + a * TAU + uTime * 0.05) * size;
  float calm = 0.0; vec2 p = vec2(sx, y);
  for (int q = 0; q < QUIET; q++) if (uQuietK[q].y > 0.0) {
    calm = max(calm, near(p, uQuiet[q], uQuietK[q].x * 3.0) * uQuietK[q].y);
  }
  float turn = TAU * ((1.6 + 2.6 * a) * t * way + b) + uTime * (0.1 + 0.1 * a) * way + j * (0.16 + 0.1 * b), R = uSize.y * (0.05 + 0.1 * c) * mix(0.6, 1.25, size * 0.5);
  R *= (0.25 + 0.75 * bump(fract(t * 1.3 + c + 0.03 * j) - 0.5, 0.33)) * (1.0 - 0.94 * calm);
  y += j * mix(6.5, 7.5, calm) * mix(0.7, 1.3, size * 0.5) * (1.0 + 0.5 * sin(turn * 0.5));
  return vec3(sx + cos(turn) * R * 1.25, y + sin(turn) * R, D * (1.0 + 0.22 * sin(turn)));
}
float inked;
vec3 place(float i, float t) {
  float l = (i + 0.5) / uCount; vec3 p; inked = 0.0;
  if (uLand <= 0.0) p = carve(l, t, inked);
  else {
    p = land(l, t);
    if (uLand < 1.0) { float ink, k = clamp(uLand * 1.7 - (1.0 - l) * 0.7, 0.0, 1.0); k = k * k * (3.0 - 2.0 * k); p = mix(carve(l, t, ink), p, k); inked = ink * (1.0 - k); }
    if (uTangle > 0.0) { float k = clamp(uTangle * 1.5 - 0.5 * hash(floor(i / STRAND) + 9.0), 0.0, 1.0); k = k * k * (3.0 - 2.0 * k); p = mix(p, tangle(i, t), k); }
  }
  // the lines step round a finger or the mouse, as cloth does
  vec2 d = p.xy - uHand.xy; float far = dot(d, d) / (uHand.z * uHand.z);
  p.xy += d * uHand.w * exp(-far);
  return p;
}
vec4 onto(vec3 p) { return vec4(p.x / uSize.x * 2.0 - 1.0, 1.0 - p.y / uSize.y * 2.0, 1.0 - 0.4 / p.z, 1.0); }
`;

const LINES = PLACE + `
void main() {
  float i = float(gl_InstanceID), s = 1.0 / uPoints;
  vec3 a = place(i, at.x - s), c = place(i, at.x + s), p = place(i, at.x);
  vec2 dir = c.xy - a.xy; dir /= max(length(dir), 1e-4);
  float close = clamp((uPulse.w * 1.9 - p.z) / (uPulse.w * 1.5), 0.0, 1.0), w = uWide * (mix(0.75, 1.75, close * close) + 1.5 * inked);
  vOdd = mod(i, 2.0); p.xy += uShift * vOdd * uTangle;
  float half_ = 0.5 * w + 1.0; vInk = vec4(at.y * half_, 0.5 * w, close, inked);
  p.xy += vec2(-dir.y, dir.x) * at.y * half_;
  gl_Position = onto(vec3(p.xy, p.z * 0.965));
}`;

// the ground between two lines: never seen, it only hides what lies behind it. It sinks away as the lines come loose
const HILLS = PLACE + `
void main() {
  vec3 p = place(float(gl_InstanceID) + 0.5 + 0.5 * at.y, at.x);
  p.z *= 1.0 + 3.0 * uTangle; p.y += uSize.y * 1.5 * smoothstep(0.02, 0.5, uTangle);
  vInk = vec4(0.0); vOdd = 0.0; gl_Position = onto(p);
}`;

// the living line: the heartbeat itself. It comes in from the left edge and joins the portrait's rim (the same line look/opening.js draws flat)
const LIVING = PLACE + `
uniform vec4 uJoin;            // where it meets the rim: x, y · the height it runs at · the portrait's unit
uniform vec4 uLive;            // where it starts to bend, above or below (-1, 1), height of a beat, unit of time in px
flat out float vWho;           // 0 the pale edge, 1 to 5 its echoes, 6 the line
void main() {
  vWho = float(gl_InstanceID); float d = vWho < 1.0 || vWho > 5.0 ? 0.0 : 6.0 - vWho, side = uLive.y, u = uJoin.w, off = d * 4.4 * u * side, s = 1.0 / uPoints;
  vec2 P[3];
  for (int n = 0; n < 3; n++) {
    float t = clamp(at.x + float(n - 1) * s, 0.0, 1.0), run = 0.86, x = mix(-6.0, uLive.x, min(t / run, 1.0));
    P[n] = vec2(x, uJoin.z + off - pulse(x / uLive.w - uTime * 0.5, 0.017) * uLive.z * (1.0 - 0.17 * d) * pow(clamp(1.0 - x / uLive.x, 0.0, 1.0), 0.9));
    if (t > run && vWho > 0.5) {
      float k = (t - run) / (1.0 - run), q = 1.0 - k, o = off * 0.7; vec2 e = uJoin.xy + o * vec2(-0.4431, 0.8965 * side), b = vec2(uLive.x, uJoin.z + off);
      P[n] = q * q * q * b + 3.0 * q * q * k * (b + vec2(45.0 * u, 0.0)) + 3.0 * q * k * k * (e - vec2(34.0, 17.0 * side) * u) + k * k * k * e;
    }
    vec2 h = P[n] - uHand.xy; P[n] += h * uHand.w * exp(-dot(h, h) / (uHand.z * uHand.z));
  }
  vec2 dir = P[2] - P[0]; dir /= max(length(dir), 1e-4);
  float w = vWho < 1.0 ? 6.5 : vWho > 5.0 ? uWide * 2.5 : uWide * 0.95, half_ = 0.5 * w + 1.0;
  vInk = vec4(at.y * half_, 0.5 * w, 1.0, 0.0); vOdd = 0.0;
  gl_Position = onto(vec3(P[1] + vec2(-dir.y, dir.x) * at.y * half_, 1.0));
}`;

// ------------------------------------------------------------ the ink
const INK = `
precision highp float;
in vec4 vInk; flat in float vOdd;
#ifdef LIVING
flat in float vWho; uniform vec4 uLive; uniform float uShown;
uniform vec3 uRed, uGreen, uNote;
#endif
uniform vec2 uSize; uniform float uDpr, uSeam, uAlpha, uGlint, uSoftTop, uBand; uniform vec3 uLens, uCoin[4]; uniform vec2 uFade;
uniform vec3 uInk[4];          // paper: far, near · plate: the first ink, the second
uniform vec4 uStrength;        // how strong the ink lies: paper far, paper near, plate far, plate near
#define QUIET ${QUIET}
uniform vec4 uQuiet[QUIET]; uniform vec2 uQuietK[QUIET];
uniform vec4 uDisc;            // the portrait: middle, radius, soft edge
uniform sampler2D uCaps; uniform vec4 uCapsAt[2]; uniform vec2 uCapsTurn;   // the capsule's two halves: middle, half size · turn
out vec4 ink;
float grain(vec2 p) { p = floor(p); return fract(sin(dot(p, vec2(12.9898, 78.233))) * 43758.5453); }
void main() {
  vec2 p = vec2(gl_FragCoord.x, uSize.y * uDpr - gl_FragCoord.y) / uDpr;
  float w = max(vInk.y, 0.5 / uDpr), a = 1.0 - smoothstep(w - 0.5 / uDpr, w + 0.5 / uDpr, abs(vInk.x));
  a *= min(1.0, vInk.y / w);
  float plate = step(uSeam, p.y); vec3 col;
#ifdef LIVING
  col = vWho < 1.0 ? uNote : vWho > 5.0 ? uRed : uGreen;
  if (vWho > 0.5 && vWho < 5.5) a *= 0.27 + 0.08 * vWho;
  if (vWho < 1.0) a *= 1.0 - smoothstep(uLive.x - 150.0, uLive.x - 20.0, p.x);
  if (p.x > uShown || plate > 0.5) discard;
  for (int m = 0; m < 4; m++) a *= smoothstep(uCoin[m].z - 2.0, uCoin[m].z, length((p - uCoin[m].xy) * vec2(1.0, 1.12)));     // it runs behind a coin, not over it
#else
  float lift = clamp(vInk.x / max(vInk.y, 0.5), -1.0, 1.0);          // ink stands up from the paper: one flank catches the light
  vec3 paper = mix(uInk[0], uInk[1], vInk.z) * (1.0 + 0.16 * lift); paper = mix(paper, uInk[1] * 0.42, vInk.w);
  vec3 green = mix(uInk[2], uInk[3], vOdd);
  float shine = exp(-pow((p.x + p.y * 0.35 - uGlint) / 110.0, 2.0)) * (1.0 - vOdd); green += vec3(0.13, 0.12, 0.09) * shine;
  col = mix(paper, green, plate);
  a *= mix(mix(uStrength.x, uStrength.y, max(vInk.z, vInk.w)), mix(uStrength.z, uStrength.w, vInk.z) * (1.0 + 0.35 * shine), plate);
  for (int q = 0; q < QUIET; q++) if (uQuietK[q].y > 0.0) {
    vec2 d = max(abs(p - uQuiet[q].xy) - uQuiet[q].zw, 0.0); a *= 1.0 - uQuietK[q].y * (1.0 - smoothstep(0.0, uQuietK[q].x, length(d)));
  }
  if (plate < 0.5) {
    if (uLens.z > 1.0) a *= smoothstep(uLens.z - 1.0, uLens.z + 1.0, length(p - uLens.xy));     // the loupe shows its own small print
    a *= 1.0 - uBand * smoothstep(uDisc.z * 0.84, uDisc.z * 0.6, abs(p.y - uDisc.y));   // no loose ends beside a portrait that fills the screen
    for (int m = 0; m < 4; m++) a *= smoothstep(uCoin[m].z - 2.0, uCoin[m].z, length((p - uCoin[m].xy) * vec2(1.0, 1.12)));
    a *= mix(1.0, smoothstep(0.0, uDisc.w, length(p - uDisc.xy) - uDisc.z), step(1.0, uDisc.z));
    for (int h = 0; h < 2; h++) if (uCapsAt[h].z > 0.0) {
      vec2 d = p - uCapsAt[h].xy; d = vec2(d.x * uCapsTurn.x + d.y * uCapsTurn.y, d.y * uCapsTurn.x - d.x * uCapsTurn.y) / uCapsAt[h].zw * 0.5 + 0.5;
      if (all(greaterThan(d, vec2(0.0))) && all(lessThan(d, vec2(1.0)))) a *= 1.0 - texture(uCaps, vec2((d.x + float(h)) * 0.5, d.y)).r;
    }
  }
  a *= smoothstep(uSoftTop, uSoftTop + 26.0, p.y) * (1.0 - (1.0 - plate) * smoothstep(uFade.x, uFade.y, p.y)) * uAlpha;
#endif
  a *= 0.86 + 0.14 * grain(p * 1.4);                                 // the tooth of the paper
  ink = vec4(col * a, a);
}`;

// ------------------------------------------------------------ the engine
export function engraving(canvas, opt) {
  const gl = opt.context || canvas.getContext("webgl2", { alpha: true, antialias: false, depth: true, stencil: false, premultipliedAlpha: true, powerPreference: "default", failIfMajorPerformanceCaveat: true });
  if (!gl) return null;
  const press = new WebGLRenderer({ canvas, context: gl, alpha: true, antialias: false }); press.setClearColor(0, 0); press.autoClear = true;
  const flat = (data) => { const t = new DataTexture(data, 1, 1); t.needsUpdate = true; return t; }, four = (n) => Array.from({ length: n }, () => new Vector4()), two = (n) => Array.from({ length: n }, () => new Vector2());
  const v = (x, y, z, w) => ({ value: w === undefined ? z === undefined ? new Vector2(x, y) : new Vector3(x, y, z) : new Vector4(x, y, z, w) }), n = (x) => ({ value: x });
  const u = {
    uSize: v(1, 1), uDpr: n(1), uTime: n(0), uCount: n(opt.lines), uPoints: n(opt.points), uEnds: n(24), uWide: n(1),
    uLand: n(1), uTangle: n(0), uDrift: n(0), uRoll: n(1), uShift: v(0, 0),
    uCam: v(900, 700, 440, 1.75), uRows: v(80, 330, 1, 0), uReach: n(0.24), uFan: n(1), uPulse: v(1, 0, 0.6, 7), uBeat: n(two(BEATS)), uCarve: v(0, 1, 0), uRelief: n(flat(new Uint8Array(4))), uReliefBox: v(0, 0, 1, 1),
    uHand: v(0, 0, 100, 0), uQuiet: n(four(QUIET)), uQuietK: n(two(QUIET)), uDisc: v(0, 0, 0, 1), uBand: n(0), uLens: v(0, 0, 0), uCoin: n(Array.from({ length: 4 }, () => new Vector3())), uCaps: n(flat(new Uint8Array(4))), uCapsAt: n(four(2)), uCapsTurn: v(1, 0),
    uInk: n(opt.inks.map((c) => hex(c))), uStrength: v(0.42, 0.9, 0.42, 0.78), uSeam: n(1e6), uAlpha: n(1), uGlint: n(-1e4), uSoftTop: n(-100), uFade: v(1e6, 1e6 + 1),
    uJoin: v(0, 0, 0, 1), uLive: v(1, 1, 0, 100), uShown: n(1e6), uRed: n(hex(opt.red)), uGreen: n(hex(opt.inks[1])), uNote: n(hex(opt.note)),
  };
  opt.beats.forEach((b, i) => u.uBeat.value[i].set(b[0], b[1]));

  function strip(points, count) {              // one flat ribbon; the chip repeats it for every line
    const g = new InstancedBufferGeometry(), at = new Float32Array(points * 4), ix = new Uint16Array((points - 1) * 6);
    for (let i = 0; i < points; i++) { at.set([i / (points - 1), -1, i / (points - 1), 1], i * 4); if (i) ix.set([2 * i - 2, 2 * i - 1, 2 * i, 2 * i, 2 * i - 1, 2 * i + 1], (i - 1) * 6); }
    g.setAttribute("at", new BufferAttribute(at, 2)); g.setIndex(new BufferAttribute(ix, 1)); g.instanceCount = count; return g;
  }
  const kind = (vertexShader, more) => new RawShaderMaterial(Object.assign({ glslVersion: GLSL3, uniforms: u, vertexShader, fragmentShader: INK, side: DoubleSide, transparent: true, depthWrite: false, blending: CustomBlending, blendSrc: OneFactor, blendDst: OneMinusSrcAlphaFactor, blendSrcAlpha: OneFactor, blendDstAlpha: OneMinusSrcAlphaFactor }, more));
  const scene = new Scene(), eye = new Camera(), body = strip(opt.points, opt.lines), hills = new InstancedBufferGeometry();
  hills.setAttribute("at", body.attributes.at); hills.setIndex(body.index); hills.instanceCount = opt.lines - 1;
  const own = (points) => Object.assign({}, u, { uPoints: n(points) });
  const parts = [
    new Mesh(hills, kind(HILLS, { transparent: false, colorWrite: false, depthWrite: true, polygonOffset: true, polygonOffsetFactor: 1, polygonOffsetUnits: 1, fragmentShader: "precision mediump float; out vec4 o; void main() { o = vec4(0.0); }" })),
    new Mesh(body, kind(LINES)),
    new Mesh(strip(opt.live, 7), kind(LIVING, { depthTest: false, uniforms: own(opt.live), defines: { LIVING: 1 } })),
  ];
  parts.forEach((m, i) => { m.frustumCulled = false; m.renderOrder = i; scene.add(m); });
  return {
    set: u, gl, ready: press.compileAsync ? press.compileAsync(scene, eye) : Promise.resolve(),      // the drawing instructions are prepared off to the side, so the page never stops for them
    size(w, h, dpr) { press.setPixelRatio(dpr); press.setSize(w, h, false); u.uSize.value.set(w, h); u.uDpr.value = Math.round(w * dpr) / w; },
    lines(count) { u.uCount.value = count; body.instanceCount = count; hills.instanceCount = count - 1; },
    picture(name, data, w, h) { const t = new DataTexture(data, w, h); t.magFilter = t.minFilter = LinearFilter; t.needsUpdate = true; u[name].value.dispose(); u[name].value = t; },
    draw(living) { parts[0].visible = u.uTangle.value < 0.5; parts[2].visible = !!living; press.render(scene, eye); },
    clear() { press.clear(); },
    end() { parts.forEach((m) => { m.geometry.dispose(); m.material.dispose(); }); u.uRelief.value.dispose(); u.uCaps.value.dispose(); press.dispose(); if (!opt.context) press.forceContextLoss(); },
  };
}
function hex(c) { const x = parseInt(c.slice(1), 16); return new Vector3((x >> 16) / 255, ((x >> 8) & 255) / 255, (x & 255) / 255); }
