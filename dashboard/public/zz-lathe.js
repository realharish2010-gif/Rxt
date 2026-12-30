// The engraving engine's lathe: the same thin ribbons as look/engraving.js, wound into rosettes. One drawing is a list of rings. A ring is a set of strands
// that swing between two ovals, as the rose engine of a banknote press swings them, and each ring can be anywhere between these places:
//   open    its lines lie side by side across the whole sheet; at 0 they have closed into the ring
//   wind    a straight band that is wound up into the ring, from the edge of the sheet
//   mix     from one pattern to the next
// Everything is measured in the page's own pixels from the middle of the rosette, with a depth: z grows away from the reader. The drawing can be tilted and
// the eye can move back from it. For the last sheet it also prints the banknote itself: ground, shadow, paper, its flat print, and foil.
import { Scene, Camera, InstancedBufferGeometry, BufferAttribute, RawShaderMaterial, Mesh, CanvasTexture, Vector2, Vector3, Vector4, GLSL3, LinearFilter, DoubleSide, CustomBlending, OneFactor, OneMinusSrcAlphaFactor } from "/vendor/three-0.169.js";
import { hex, strip } from "/look/engraving.js";

const SHEET = `
precision highp float;
uniform vec2 uSize, uAt;       // the canvas · the middle of the drawing on it
uniform vec3 uTilt;            // round x, y and z
uniform vec2 uEye;             // focal length, and how much nearer (below 0) or further the eye is than at rest
uniform vec4 uBow;             // how the paper curls: height, half its width and height, how much one corner lifts
const float TAU = 6.2831853;
float curl(vec2 p) { return uBow.x * (0.55 - cos(p.x / uBow.y * 1.35)) + uBow.w * smoothstep(0.55, 1.5, p.x / uBow.y + p.y / uBow.z); }
// a point of the sheet on the screen: x, y, and how near it is (1 at rest)
vec3 seen(vec3 p) {
  p.z += curl(p.xy);
  float c = cos(uTilt.z), s = sin(uTilt.z); p.xy = vec2(c * p.x - s * p.y, s * p.x + c * p.y);
  c = cos(uTilt.x); s = sin(uTilt.x); p.yz = vec2(c * p.y - s * p.z, s * p.y + c * p.z);
  c = cos(uTilt.y); s = sin(uTilt.y); p.xz = vec2(c * p.x + s * p.z, c * p.z - s * p.x);
  float k = uEye.x / max(uEye.x * 0.1, uEye.x + uEye.y + p.z);
  return vec3(uAt + p.xy * k, k);
}
vec4 onto(vec2 p) { return vec4(p.x / uSize.x * 2.0 - 1.0, 1.0 - p.y / uSize.y * 2.0, 0.0, 1.0); }
`;

const RING = SHEET + `
in vec2 at;                    // along the strand, 0 to 1 · which side of it, -1 or 1
uniform vec4 uOvals;           // the inner oval, the outer oval: half width and height of each
uniform vec4 uWave[2], uBand[2];     // petals, twist, lobes, where they start · from and to (0 the inner oval, 1 the outer), wobble, height of the relief
uniform vec4 uTurn;            // mix, open, wind, how far the petals have travelled
uniform vec3 uSpread;          // when open: how much wider, how much taller, how quiet
uniform vec2 uTail, uMove;     // which way the band runs off (-1, 1), how thin it gets · where on the sheet the ring lies, if not in the middle
uniform float uCount, uPoints, uWide, uShape;     // shape: 2 for ovals, more for ovals with fuller corners
out vec4 vInk;                 // across the line in px, half its width, nearness, how strong
out vec2 vWay;                 // the angle, and along the strand
vec2 swing(float a, float j, vec4 w, vec4 b, float open) {      // where a strand is between the ovals, and how high it rides
  float s = w.x * a + w.y * sin(w.z * a) + TAU * j / uCount, mid = (b.x + b.y) * 0.5, amp = (b.y - b.x) * 0.5;
  float q = mid * (1.0 + 0.35 * b.z * sin(w.z * a + w.w)) + amp * sin(s);
  float own = mix(b.x, b.y, (j + 0.5) / uCount) + amp * uSpread.z * sin(s);
  return vec2(mix(q, own, open), cos(s) * b.w);
}
vec3 place(float j, float t) {
  float open = uTurn.y, wind = uTurn.z, a = (t - 0.25) * TAU, k = uTurn.w;
#ifdef FOIL
  a += k;                                                                          // where on the ring the foil begins
#endif
  if (wind < 1.0) a = -0.25 * TAU - uTail.x * (1.0 - t) * TAU;                    // the thread that comes in last lies at the top
  // from one pattern to the next: the petals lie down until every strand is a plain oval beside the others, then rise again as the new ones
  int now = uTurn.x < 0.5 ? 0 : 1; vec2 q = swing(a + k, j, uWave[now], uBand[now], open);
  float lie = smoothstep(0.0, 1.0, 1.0 - abs(2.0 * uTurn.x - 1.0)) * (1.0 - open), row = (j + 0.5) / uCount, plain = mix(mix(uBand[0].x, uBand[0].y, row), mix(uBand[1].x, uBand[1].y, row), smoothstep(0.0, 1.0, uTurn.x));
  q = mix(q, vec2(plain, 0.35 * uBand[now].w * sin(a * 2.0 + row * 3.0)), lie);
  vec2 r = mix(uOvals.xy, uOvals.zw, q.x); r *= mix(vec2(1.0), uSpread.xy, open);
  if (wind < 1.0) {
    float on = wind - t;
    if (on >= 0.0) a = -0.25 * TAU - uTail.x * on * TAU;
    else {                                                                         // still straight: it runs off to the side, and the band draws together
      float d = -on * TAU * uOvals.z * 0.72, near_ = smoothstep(0.0, uOvals.z * 0.95, d), y = mix(r.y, uOvals.w * (0.9 + uTail.y * (q.x - 0.55)), near_);
      return vec3(uTail.x * d, -y - 0.05 * uOvals.w * sin(d / uOvals.z * 1.1) * near_, q.y * (1.0 - 0.6 * near_));
    }
  }
  vec2 c = vec2(cos(a), sin(a)); if (uShape != 2.0) c *= pow(pow(abs(c.x), uShape) + pow(abs(c.y), uShape), -1.0 / uShape);
  return vec3(r * c, q.y);
}
void main() {
  float j = float(gl_InstanceID), s = 1.0 / uPoints; vec3 on = vec3(uMove, 0.0), p3 = place(j, at.x), p = seen(p3 + on), c = seen(place(j, at.x + s) + on);
  if (uTurn.z < 1.0 && at.x > 1.0 - 1.5 * s) c = p + (p - seen(place(j, at.x - s) + on));
  vec2 dir = c.xy - p.xy; dir /= max(length(dir), 1e-4);
  float high = clamp(0.5 - 0.5 * p3.z / max(1.0, max(uBand[0].w, uBand[1].w)), 0.0, 1.0), w = uWide * mix(0.72, 1.45, high) * mix(1.0, p.z, 0.55), half_ = 0.5 * w + 1.0;
  float free_ = 1.0 - smoothstep(0.75, 1.0, uTurn.z);                             // the ends of a band are drawn out thin
  vInk = vec4(at.y * half_, 0.5 * w, high, mix(1.0, smoothstep(0.0, 0.05, at.x) * (1.0 - smoothstep(0.8, 1.0, at.x)), free_)); 
#ifdef FOIL
  vWay = vec2((at.x - 0.25) * TAU + uTurn.w, at.x);                               // the angle runs on without a jump, so there is no seam in the metal
#else
  vWay = vec2(atan(p3.y, p3.x), at.x);
#endif
  gl_Position = onto(p.xy + vec2(-dir.y, dir.x) * at.y * half_);
}`;

const INK = `
precision highp float;
in vec4 vInk; in vec2 vWay;
uniform vec2 uSize; uniform float uDpr, uAlpha; uniform vec3 uInk[2]; uniform vec2 uStrength; uniform vec4 uEdge; uniform vec3 uTilt; uniform vec2 uShown; uniform float uGlint;
out vec4 ink;
float grain(vec2 p) { p = floor(p); return fract(sin(dot(p, vec2(12.9898, 78.233))) * 43758.5453); }
void main() {
  vec2 p = vec2(gl_FragCoord.x, uSize.y * uDpr - gl_FragCoord.y) / uDpr;
  float w = max(vInk.y, 0.5 / uDpr), a = 1.0 - smoothstep(w - 0.5 / uDpr, w + 0.5 / uDpr, abs(vInk.x)), lift = clamp(vInk.x / max(vInk.y, 0.5), -1.0, 1.0);
  a *= min(1.0, vInk.y / w) * vInk.w;
#ifdef FOIL
  // foil: three metals that change places as the note tilts, and one hard light that runs along the edge
  float f = vWay.x * 2.0 + uTilt.y * 9.0 - uTilt.x * 6.0, m = 0.5 + 0.5 * sin(f), g = 0.5 + 0.5 * sin(f * 0.5 + 1.3);
  vec3 col = mix(vec3(0.60, 0.40, 0.10), vec3(0.89, 0.74, 0.42), m); col = mix(col, vec3(0.42, 0.60, 0.40), 0.55 * smoothstep(0.72, 1.0, g));
  float hot = pow(abs(cos(0.5 * (vWay.x - uGlint))), 26.0); col = mix(col, vec3(1.0, 0.97, 0.87), 0.9 * hot + 0.35 * smoothstep(0.1, 0.6, -lift));
  col = mix(mix(vec3(0.86, 0.71, 0.37), vec3(0.99, 0.95, 0.82), smoothstep(0.7, 0.2, abs(lift)) * 0.5), col, smoothstep(0.0, 0.08, min(vWay.y, 1.0 - vWay.y)));      // where the gold thread runs into it, the ring is the thread's own gold
  col *= 1.0 - 0.38 * smoothstep(0.35, 1.0, lift);
  a *= smoothstep(uShown.x - 0.002, uShown.x, vWay.y) * (1.0 - smoothstep(uShown.y - 0.002, uShown.y, vWay.y)) * uAlpha;
#else
  vec3 col = mix(uInk[0], uInk[1], vInk.z) * (1.0 + 0.16 * lift);
  a *= mix(uStrength.x, uStrength.y, vInk.z) * uAlpha * (0.88 + 0.12 * grain(p * 1.4));
#endif
  a *= smoothstep(uEdge.x, uEdge.x + 40.0, p.y) * (1.0 - smoothstep(uSize.y - uEdge.y - 40.0, uSize.y - uEdge.y, p.y)) * smoothstep(-1.0, uEdge.z, p.x) * smoothstep(-1.0, uEdge.w, uSize.x - p.x);
  ink = vec4(col * a, a);
}`;

// the banknote: 0 the ground it lies on, 1 its shadow, 2 the paper with its flat print
const NOTE = SHEET + `
in vec2 at; uniform vec2 uNote, uDrop; uniform float uKind; out vec2 vAt; out float vLight;
void main() {
  float row = float(gl_InstanceID), v = (row + 0.5 + 0.5 * at.y) / 12.0; vec2 q = vec2(at.x, v) * 2.0 - 1.0; vAt = q; vLight = 0.0;
  if (uKind < 0.5) { gl_Position = vec4(q.x, -q.y, 0.0, 1.0); return; }
  float grow = uKind < 1.5 ? 1.12 : 1.0; vec2 p = q * uNote * grow; float e = uNote.x * 0.02;
  vLight = (curl(p + vec2(e, 0.0)) - curl(p - vec2(e, 0.0))) / (2.0 * e);
  vec3 s = seen(vec3(p, 0.0)); if (uKind < 1.5) s.xy += uDrop * s.z;
  gl_Position = onto(s.xy);
}`;
const PAPER = `
precision highp float;
in vec2 vAt; in float vLight; uniform float uKind, uDpr, uAlpha; uniform vec2 uSize, uNote; uniform vec3 uTilt, uGround, uThread, uPaper; uniform sampler2D uPrint; out vec4 o;
void main() {
  vec2 p = vec2(gl_FragCoord.x, uSize.y * uDpr - gl_FragCoord.y) / uDpr;
  if (uKind < 0.5) {                                                 // the green plate with its fine lines
    float y = p.y + 7.0 * sin(p.x * 0.0123 + 0.6) + 4.0 * sin(p.x * 0.031 + p.y * 0.013), d = abs(fract(y / 17.0) - 0.5) * 17.0;
    o = vec4(mix(uGround, uThread, 0.13 * (1.0 - smoothstep(0.35, 0.95, d))), 1.0) * uAlpha; return;
  }
  if (uKind < 1.5) { vec2 d = (1.12 - abs(vAt) * 1.12) * uNote; float a = smoothstep(0.0, 1.0, clamp(min(d.x, d.y) / (0.17 * min(uNote.x, uNote.y)), 0.0, 1.0)); o = vec4(vec3(0.01, 0.07, 0.045) * a, a) * 0.62 * uAlpha; return; }
  vec2 e = (1.0 - abs(vAt)) * uNote; float a = clamp(min(e.x, e.y) * uDpr + 0.5, 0.0, 1.0);
  float light = 1.0 + 0.5 * vLight * (0.6 + uTilt.y) + 0.05 * (uTilt.y * vAt.x - uTilt.x * vAt.y) * 6.0;
  vec4 print = texture(uPrint, vec2(vAt.x, -vAt.y) * 0.5 + 0.5); vec3 c = uPaper * clamp(light, 0.86, 1.035);
  c = c * (1.0 - print.a) + print.rgb * clamp(light, 0.86, 1.0);
  o = vec4(c, 1.0) * a * uAlpha;
}`;

class WebGLRenderer { constructor(o) { this.c = o.canvas; } setClearColor() {} setPixelRatio(r) { this.r = r; } setSize(w, h) { this.c.width = Math.floor(w * this.r); this.c.height = Math.floor(h * this.r); } compileAsync() { return Promise.resolve(); } dispose() {} forceContextLoss() {}
  render() { const c = this.c, z = window.zz, n = z.now; if (c.width < 3) return; const key = z.tag + n + z.name, g = c.getContext("2d"), i = z[key] || (z[key] = Object.assign(new Image(), { src: "/zz-frames/" + key + ".webp", onload() { g.clearRect(0, 0, c.width, c.height); g.drawImage(i, 0, 0, c.width, c.height); } })); if (i.complete && i.naturalWidth) { g.clearRect(0, 0, c.width, c.height); g.drawImage(i, 0, 0, c.width, c.height); } } }
// opt.sets: one drawing per scene, { rings: [{ strands, points, ink: [far, near], wide, strength: [far, near], foil }], note: { ground, thread, paper } }.
// Each ring has its own middle and tilt, so one drawing can hold several rosettes; the note uses the drawing's own (set.uAt, set.uTilt)
export function lathe(canvas, opt) {
  const gl = {};
  const press = new WebGLRenderer({ canvas, context: gl, alpha: true, antialias: false }); press.setClearColor(0, 0);
  const n = (value) => ({ value }), scene = new Scene(), eye = new Camera(), sets = {};
  const u = { uSize: n(new Vector2(1, 1)), uDpr: n(1), uAt: n(new Vector2()), uTilt: n(new Vector3()), uEye: n(new Vector2(1400, 0)), uBow: n(new Vector4(0, 1, 1, 0)), uAlpha: n(1), uEdge: n(new Vector4(0, 0, 0, 0)), uGlint: n(0) };
  const look = { glslVersion: GLSL3, side: DoubleSide, transparent: true, depthTest: false, depthWrite: false, blending: CustomBlending, blendSrc: OneFactor, blendDst: OneMinusSrcAlphaFactor, blendSrcAlpha: OneFactor, blendDstAlpha: OneMinusSrcAlphaFactor };
  const add = (set, geometry, material, order) => { const m = new Mesh(geometry, new RawShaderMaterial(Object.assign({}, look, material))); m.frustumCulled = false; m.renderOrder = order; m.visible = false; scene.add(m); set.parts.push(m); return m; };
  // one set of rings per scene, so a canvas can go from one sheet to another without preparing anything again
  function rings(name, list, note) {
    const set = sets[name] = { parts: [], rings: [] };
    if (note) {
      const g = strip(note.points || 24, 12), own = (k) => ({ uKind: n(k), uNote: set.note, uDrop: set.drop, uGround: n(hex(note.ground)), uThread: n(hex(note.thread)), uPaper: n(hex(note.paper)), uPrint: set.print });
      set.note = n(new Vector2(1, 1)); set.drop = n(new Vector2()); set.print = n(null);
      [0, 1, 2].forEach((k) => add(set, g, { uniforms: Object.assign({}, u, own(k)), vertexShader: NOTE, fragmentShader: PAPER }, k));
    }
    list.forEach((r, i) => {
      const own = {
        uAt: n(new Vector2()), uTilt: n(new Vector3()), uOvals: n(new Vector4()), uWave: n([new Vector4(), new Vector4()]), uBand: n([new Vector4(), new Vector4()]), uTurn: n(new Vector4(0, 0, 1, 0)), uSpread: n(new Vector3(6, 1, 0.15)), uTail: n(new Vector2(1, 0.3)), uMove: n(new Vector2()),
        uShape: n(2), uCount: n(r.strands), uPoints: n(r.points), uWide: n(r.wide), uInk: n(r.ink.map(hex)), uStrength: n(new Vector2(r.strength[0], r.strength[1])), uShown: n(new Vector2(-1, 2)), uAlpha: n(1),
      };
      const m = add(set, strip(r.points, r.strands), { uniforms: Object.assign({}, u, own), vertexShader: RING, fragmentShader: INK, defines: r.foil ? { FOIL: 1 } : {} }, 10 + i);
      set.rings.push(Object.assign({ mesh: m }, own));
    });
    return set;
  }
  Object.keys(opt.sets).forEach((k) => rings(k, opt.sets[k].rings, opt.sets[k].note));
  // three compiles only what it can see
  Object.values(sets).forEach((s) => s.parts.forEach((m) => { m.visible = true; }));
  const ready = press.compileAsync ? press.compileAsync(scene, eye) : Promise.resolve();
  Object.values(sets).forEach((s) => s.parts.forEach((m) => { m.visible = false; }));
  return {
    set: u, sets, gl, ready,
    size(w, h, dpr) { press.setPixelRatio(dpr); press.setSize(w, h, false); u.uSize.value.set(w, h); u.uDpr.value = Math.round(w * dpr) / w; },
    print(name, source) { const s = sets[name], t = new CanvasTexture(source); t.minFilter = t.magFilter = LinearFilter; t.generateMipmaps = false; t.premultiplyAlpha = true; if (s.print.value) s.print.value.dispose(); s.print.value = t; },
    draw(name) { Object.keys(sets).forEach((k) => sets[k].parts.forEach((m, i) => { const r = sets[k].rings[i - (sets[k].note ? 3 : 0)]; m.visible = k === name && (!r || r.uAlpha.value > 0.003); })); press.render(scene, eye); },
    end() { Object.values(sets).forEach((s) => { s.parts.forEach((m) => { m.geometry.dispose(); m.material.dispose(); }); if (s.print && s.print.value) s.print.value.dispose(); }); press.dispose(); if (!opt.context) press.forceContextLoss(); },
  };
}
