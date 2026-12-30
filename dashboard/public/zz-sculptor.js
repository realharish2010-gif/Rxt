// The engraving engine's third tool, after look/engraving.js (loose lines) and look/lathe.js (turned patterns): solid things made of nothing but lines.
// A form (look/forms.js) is a list of lines on the skin of a body: rings round a pot, rows across a coin. The engine draws each one as a thin ribbon that
// swells where the light falls on it, as an engraver cuts it, and hides what lies behind the body. Between a flat row on the sheet and its place on the
// body every line can be anywhere:  rise 0 the lines lie flat across the sheet · 1 they have closed round the body, from the foot upwards.
// Everything is measured in the page's own pixels from the middle of the drawing; the form itself in its own units, y up, z towards the reader.
import { Scene, Camera, RawShaderMaterial, Mesh, DataTexture, Vector2, Vector3, Vector4, GLSL3, DoubleSide, CustomBlending, OneFactor, OneMinusSrcAlphaFactor } from "/vendor/three-0.169.js";
import { hex, strip } from "/look/engraving.js";

export const PARTS = 12;                                   // how many pieces of a form can move by themselves
const FLOAT = 1015, RGBA = 1023, NEAREST = 1003;           // Three.js's own numbers for these
const PLACE = `
precision highp float; precision highp sampler2D;
in vec2 at;                    // along the line, 0 to 1 · which side of it, -1 or 1
uniform sampler2D uForm, uSkin, uFormB, uSkinB;    // for each line and each point on it: place and weight · normal and code (ink, piece, whether the skin goes on to the next line, its row when flat)
uniform mat4 uPart[${PARTS}], uPartB[${PARTS}], uBody, uBodyB;
uniform vec2 uSize, uAt, uFlat;      // the canvas · the middle of the drawing · how far the flat rows reach, to the side and up
uniform float uPoints, uCount, uScale, uRise, uOther, uFar, uWide, uFirst, uStep;    // uOther: from the first form to the second · uFirst, uStep: which lines these are, and how far apart their points lie
out vec4 vInk;                 // across the line in px, half its width, light, how strong
flat out int vHue;
vec3 gN; float gW, gRow, gK; int gCode;
vec3 solid(sampler2D form, sampler2D skin, mat4 body, mat4 part[${PARTS}], ivec2 c, out vec3 n, out float w, out float code) {
  vec4 p = texelFetch(form, c, 0), s = texelFetch(skin, c, 0); code = s.w; w = p.w; int piece = (int(code) / 8) % 16;
  mat4 m = body * part[piece]; n = normalize(mat3(m) * s.xyz); if (dot(m[0].xyz, m[0].xyz) < 1e-4) w = 0.0; return (m * vec4(p.xyz, 1.0)).xyz;
}
float ease(float x) { x = clamp(x, 0.0, 1.0); return x * x * (3.0 - 2.0 * x); }
// a point of a line: x and y in px from the middle, y down, z towards the reader
vec3 place(int line, float t) {
  ivec2 c = ivec2(int(clamp(t, 0.0, 1.0) * (uPoints - 1.0) + 0.5), line); vec3 n, p = vec3(0.0); float w = 0.0, code = 0.0, full = uRise;
  if (uOther < 1.0) p = solid(uForm, uSkin, uBody, uPart, c, n, w, code);
  if (uOther > 0.0) {
    vec3 n2, q; float w2, code2; q = solid(uFormB, uSkinB, uBodyB, uPartB, c, n2, w2, code2);
    if (uOther >= 1.0) { p = q; n = n2; w = w2; code = code2; } else { float m = ease(uOther * 1.4 - 0.4 * float(line) / uCount); p = mix(p, q, m); n = normalize(mix(n, n2, m) + 1e-4); w = mix(w, w2, m); if (m > 0.5) code = code2; }
  }
  gRow = fract(code); gCode = int(code); gN = n; gW = w;
  gK = ease(full * 1.7 - 0.7 * gRow);
  float fx = (t - 0.5) * 2.0 * uFlat.x; vec3 flat_ = vec3(fx, (0.5 - gRow) * 2.0 * uFlat.y + 5.0 * sin(fx * 0.0123 + gRow * 5.0) + 3.0 * sin(fx * 0.027 - gRow * 7.0), 0.0), o = vec3(p.x, -p.y, p.z) * uScale;
  float side = ease(gK * 1.15), up = gK;                   // the ends come round first, then the line finds its height
  return vec3(mix(flat_.x, o.x, side), mix(flat_.y, o.y, up) - uScale * 0.16 * sin(3.14159 * gK) * 4.0 * t * (1.0 - t), mix(0.0, o.z, side));
}
vec3 seen(vec3 p) { float k = uFar / max(uFar * 0.2, uFar - p.z); return vec3(uAt + p.xy * k, k); }
vec4 onto(vec2 p, float z) { return vec4(p.x / uSize.x * 2.0 - 1.0, 1.0 - p.y / uSize.y * 2.0, clamp(-z / (uScale * 5.0), -0.98, 0.98), 1.0); }
const vec3 LAMP = vec3(-0.52, 0.6, 0.61);
float light(vec3 n) { float l = dot(n, LAMP), rim = pow(1.0 - clamp(abs(n.z), 0.0, 1.0), 3.0) * smoothstep(0.0, 0.8, n.x); return clamp(0.12 + 0.88 * smoothstep(-0.25, 0.95, l) + 0.42 * rim, 0.0, 1.0); }
`;
const LINES = PLACE + `
void main() {
  int i = gl_InstanceID + int(uFirst); float s = uStep; vec3 b3 = place(i, at.x + s), a3 = place(i, at.x - s), w3 = place(i, at.x), b = seen(b3), a = seen(a3), p = seen(w3);
  vec2 dir = b.xy - a.xy; dir /= max(length(dir), 1e-4);
  vec3 along = b3 - a3; along.y = -along.y; float slant = length(cross(gN, along / max(length(along), 1e-3)).xy);      // seen at a slant the lines crowd together, so they get finer and never run into one another
  float every = max(1.0, ceil(9.0 * uCount / (2.0 * uFlat.y))), keep = step(mod(floor(gRow * uCount), every), 0.5);              // flat on the sheet only some of them show; the others come up in between
  float lit = mix(0.5, light(gN), gK), w = uWide * mix(0.55, gW * mix(0.26, 1.62, lit) * clamp(slant * 1.15, 0.2, 1.0), gK) * mix(1.0, p.z, 0.8), half_ = 0.5 * w + 1.0;
  vHue = gCode % 8; vInk = vec4(at.y * half_, 0.5 * w, lit, mix(0.3 * keep, step(0.02, gW) * mix(0.5, 1.0, lit), gK));
  if (vHue == 4) vInk.w = mix(vInk.w, step(0.02, gW), gK); float ends = smoothstep(0.0, 0.16, at.x) * smoothstep(1.0, 0.84, at.x); vInk.w *= mix(ends * smoothstep(0.0, 0.12, uRise), 1.0, gK);
  gl_Position = onto(p.xy + vec2(-dir.y, dir.x) * at.y * half_, w3.z + uScale * 0.02);
}`;
// the skin between two lines: the ground's own colour, a little deeper in the shade. It sinks away while the lines are flat
const SKIN = PLACE + `
void main() {
  int i = gl_InstanceID; vec3 p; bool on; place(i, at.x); on = (gCode / 128) % 2 == 1; float k0 = gK;
  p = place(i + (at.y > 0.0 ? 1 : 0), at.x); float k = min(k0, gK); vInk = vec4(0.0, 1.0, light(gN), smoothstep(0.5, 0.95, k)); vHue = gCode % 8;
  vec3 q = seen(p); gl_Position = on && uCount > float(i + 1) ? onto(q.xy, p.z - uScale * 4.0 * (1.0 - smoothstep(0.35, 0.8, k))) : vec4(2.0, 2.0, 2.0, 1.0);
}`;
const INK = `
precision highp float;
in vec4 vInk; flat in int vHue;
uniform vec3 uInk[8]; uniform vec3 uGround; uniform float uDpr, uAlpha; uniform vec2 uSize; uniform vec4 uEdge;
out vec4 ink;
void main() {
#ifdef SKIN
  float a = vInk.w * uAlpha; vec3 col = uGround * mix(0.66, 1.04, vInk.z);
#else
  float w = max(vInk.y, 0.5 / uDpr), a = (1.0 - smoothstep(w - 0.5 / uDpr, w + 0.5 / uDpr, abs(vInk.x))) * min(1.0, vInk.y / w) * vInk.w * uAlpha;
  float lift = clamp(vInk.x / max(vInk.y, 0.5), -1.0, 1.0); vec3 col = uInk[vHue] * (0.94 + 0.1 * vInk.z) * (1.0 - 0.08 * lift);
#endif
  vec2 p = vec2(gl_FragCoord.x, uSize.y * uDpr - gl_FragCoord.y) / uDpr;
  a *= smoothstep(0.0, uEdge.x, p.y) * smoothstep(0.0, uEdge.y, uSize.y - p.y);
  if (a < 0.004) discard;
  ink = vec4(col * a, a);
}`;

class WebGLRenderer { constructor(o) { this.c = o.canvas; } setClearColor() {} setPixelRatio(r) { this.r = r; } setSize(w, h) { this.c.width = Math.floor(w * this.r); this.c.height = Math.floor(h * this.r); } compileAsync() { return Promise.resolve(); } dispose() {} forceContextLoss() {}
  render() { const c = this.c, z = window.zz, n = z.now; if (c.width < 3) return; const key = z.tag + n + z.name, g = c.getContext("2d"), i = z[key] || (z[key] = Object.assign(new Image(), { src: "/zz-frames/" + key + ".webp", onload() { g.clearRect(0, 0, c.width, c.height); g.drawImage(i, 0, 0, c.width, c.height); } })); if (i.complete && i.naturalWidth) { g.clearRect(0, 0, c.width, c.height); g.drawImage(i, 0, 0, c.width, c.height); } } }
// opt.kits: { name: [form, …] }: the forms of one sculpture, made ready with ready(name, forms) when the reader comes near · opt.inks: eight inks ·
// opt.ground: the sheet's colour. One canvas serves them all, one at a time
export function sculptor(canvas, opt) {
  const gl = {};
  const press = new WebGLRenderer({ canvas, context: gl, alpha: true, antialias: false }); press.setClearColor(0, 0);
  const n = (value) => ({ value }), kits = {}, whole = () => { const m = new Float32Array(16 * PARTS); for (let i = 0; i < PARTS; i++) m[i * 16] = m[i * 16 + 5] = m[i * 16 + 10] = m[i * 16 + 15] = 1; return m; };
  const card = (data, f) => { const t = new DataTexture(data, f.points, f.lines, RGBA, FLOAT); t.magFilter = t.minFilter = NEAREST; t.needsUpdate = true; return t; }, none = card(new Float32Array(4), { points: 1, lines: 1 }), idle = whole();
  const u = {
    uForm: n(none), uSkin: n(none), uFormB: n(none), uSkinB: n(none), uPart: n(idle), uPartB: n(idle), uBody: n(idle.subarray(0, 16)), uBodyB: n(idle.subarray(0, 16)), uSize: n(new Vector2(1, 1)), uAt: n(new Vector2()), uFlat: n(new Vector2(1, 1)), uPoints: n(2), uCount: n(1),
    uScale: n(100), uRise: n(0), uOther: n(0), uFar: n(1400), uWide: n(2), uInk: n(opt.inks.map(hex)), uGround: n(hex(opt.ground)), uDpr: n(1), uAlpha: n(1), uEdge: n(new Vector4(1, 1, 0, 0)),
  };
  const scene = new Scene(), eye = new Camera(), look = { glslVersion: GLSL3, side: DoubleSide, transparent: true, depthTest: true, blending: CustomBlending, blendSrc: OneFactor, blendDst: OneMinusSrcAlphaFactor, blendSrcAlpha: OneFactor, blendDstAlpha: OneMinusSrcAlphaFactor, fragmentShader: INK };
  const part = (kit, points, first, count, skin) => {
    if (!count) return; const m = new Mesh(strip(points, count), new RawShaderMaterial(Object.assign({}, look, { uniforms: Object.assign({}, u, { uFirst: n(first), uStep: n(1 / (points - 1)) }), vertexShader: skin ? SKIN : LINES, depthWrite: !!skin, defines: skin ? { SKIN: 1 } : {} })));
    m.frustumCulled = false; m.visible = false; m.renderOrder = kit.parts.length; scene.add(m); kit.parts.push(m);
  };
  return {
    set: u, kits, gl,
    // forms: { name: form }, all of a kit with the same number of lines. Answers when the drawing instructions are prepared (off to the side, so the page never stops for them)
    ready(name, forms) {
      const kit = kits[name] = { parts: [], forms: {} }, f = Object.values(forms), one = f[0], fine = Math.max(...f.map((q) => q.fine)), all = one.lines;
      Object.keys(forms).forEach((k) => { const q = forms[k]; kit.forms[k] = { form: card(q.place, q), skin: card(q.skin, q), pieces: whole(), body: whole().subarray(0, 16) }; });
      kit.points = one.points; kit.lines = all; const mixed = f.length > 1;                 // two forms that turn into each other keep every line at its full length
      part(kit, Math.min(72, one.points), 0, all, true); part(kit, one.points, 0, mixed ? all : fine); if (!mixed) part(kit, Math.ceil(one.points / 3), fine, one.plain);
      kit.parts.forEach((m) => { m.visible = true; }); const done = press.compileAsync ? press.compileAsync(scene, eye) : Promise.resolve(); kit.parts.forEach((m) => { m.visible = false; }); return done;
    },
    size(w, h, dpr) { press.setPixelRatio(dpr); press.setSize(w, h, false); u.uSize.value.set(w, h); u.uDpr.value = Math.round(w * dpr) / w; },
    // show one form of a kit, or one on its way to another
    show(name, from, to, k) {
      Object.keys(kits).forEach((q) => kits[q].parts.forEach((m) => { m.visible = q === name; })); const kit = kits[name], p = kit.forms[from], q = kit.forms[to || from]; u.uPoints.value = kit.points; u.uCount.value = kit.lines;
      u.uForm.value = p.form; u.uSkin.value = p.skin; u.uPart.value = p.pieces; u.uBody.value = p.body; u.uFormB.value = q.form; u.uSkinB.value = q.skin; u.uPartB.value = q.pieces; u.uBodyB.value = q.body; u.uOther.value = to && to !== from ? k : 0;
    },
    draw() { press.render(scene, eye); },
    end() { Object.values(kits).forEach((k) => { k.parts.forEach((m) => { m.geometry.dispose(); m.material.dispose(); }); Object.values(k.forms).forEach((f) => { f.form.dispose(); f.skin.dispose(); }); }); none.dispose(); press.dispose(); if (!opt.context) press.forceContextLoss(); },
  };
}
