// Soft contact shadows for the web 3D Reels: darkens corners, the gap under furniture and the ground
// at a character's feet. It reads only the depth of the scene (drawn once at half size), so it costs
// little and is the same for the same frame. kit.post({ao: 0..1.5}) adds it.
import * as THREE from 'three';
import {Pass, FullScreenQuad} from 'three/addons/postprocessing/Pass.js';

const vert = 'varying vec2 u; void main() { u = uv; gl_Position = vec4(position.xy, 0., 1.); }';
const common = `varying vec2 u; uniform sampler2D depth; uniform mat4 inv; uniform vec2 px;
  float d0(vec2 p) { return texture2D(depth, p).x; }
  vec3 pos(vec2 p) { vec4 v = inv * vec4(vec3(p, d0(p)) * 2. - 1., 1.); return v.xyz / v.w; }`;

export class ContactShadows extends Pass {
  constructor(scene, cam, w, h, {strength = .9, radius = 1.1} = {}) {
    super(); this.scene = scene; this.cam = cam; this.strength = strength;
    this.g = new THREE.WebGLRenderTarget(w, h, {depthTexture: new THREE.DepthTexture(w, h, THREE.UnsignedIntType)});
    this.a = new THREE.WebGLRenderTarget(w, h); this.flat = new THREE.MeshBasicMaterial({side: THREE.DoubleSide, colorWrite: false});
    const uni = o => ({depth: {value: this.g.depthTexture}, inv: {value: new THREE.Matrix4()}, px: {value: new THREE.Vector2(1 / w, 1 / h)}, ...o});
    this.shade = new FullScreenQuad(new THREE.ShaderMaterial({uniforms: uni({proj: {value: 1}, radius: {value: radius}, asp: {value: h / w}}), vertexShader: vert, fragmentShader: `${common}
      uniform float proj, radius, asp;
      void main() {
        if (d0(u) > .99999) { gl_FragColor = vec4(1.); return; }
        vec3 p = pos(u), l = p - pos(u - vec2(px.x, 0.)), r = pos(u + vec2(px.x, 0.)) - p, b = p - pos(u - vec2(0., px.y)), t = pos(u + vec2(0., px.y)) - p;
        vec3 n = normalize(cross(abs(l.z) < abs(r.z) ? l : r, abs(b.z) < abs(t.z) ? b : t));
        float R = min(.16, radius * proj * .5 / -p.z), sum = 0., turn = 6.2832 * fract(52.9829 * fract(dot(floor(gl_FragCoord.xy), vec2(.06711056, .00583715))));
        for (int i = 0; i < 14; i++) {
          float f = (float(i) + .5) / 14., a = turn + float(i) * 2.39996; vec2 q = u + vec2(cos(a) * asp, sin(a)) * R * f;
          if (q.x < 0. || q.x > 1. || q.y < 0. || q.y > 1.) continue;
          vec3 v = pos(q) - p; float d = length(v); sum += max(0., dot(n, v) / (d + 1e-4) - .12) * smoothstep(radius * 1.6, radius * .3, d);
        }
        gl_FragColor = vec4(vec3(clamp(1. - sum / 14. * 3.6, 0., 1.)), 1.);
      }`}));
    this.mix = new FullScreenQuad(new THREE.ShaderMaterial({uniforms: uni({img: {value: null}, ao: {value: this.a.texture}, strength: {value: strength}}), vertexShader: vert, fragmentShader: `${common}
      uniform sampler2D img, ao; uniform float strength;
      void main() {
        float z = pos(u).z, s = 0., w = 0.;
        for (int x = -2; x <= 2; x++) for (int y = -2; y <= 2; y++) { vec2 q = u + vec2(x, y) * px * 1.3; float k = exp(-abs(pos(q).z - z) * 5.); s += texture2D(ao, q).x * k; w += k; }
        vec4 c = texture2D(img, u); float a = mix(1., s / max(w, 1e-4), strength);
        gl_FragColor = vec4(c.rgb * mix(vec3(a), vec3(1.), .25 * (1. - a)), c.a);
      }`}));
  }
  render(renderer, write, read) {
    const {scene, cam} = this, hidden = [], bg = scene.background, over = scene.overrideMaterial, target = renderer.getRenderTarget();
    scene.traverseVisible(o => { const m = [].concat(o.material || [])[0]; if (o.isSprite || o.isPoints || o.isLine || (m && (m.transparent || m.isShaderMaterial))) hidden.push(o); });   // see-through things cast no shade
    hidden.forEach(o => { o.visible = false; });
    scene.background = null; scene.overrideMaterial = this.flat; const auto = renderer.shadowMap.autoUpdate; renderer.shadowMap.autoUpdate = false;
    renderer.setRenderTarget(this.g); renderer.clear(); renderer.render(scene, cam);
    scene.background = bg; scene.overrideMaterial = over; renderer.shadowMap.autoUpdate = auto; hidden.forEach(o => { o.visible = true; });
    for (const q of [this.shade, this.mix]) q.material.uniforms.inv.value.copy(cam.projectionMatrixInverse);
    this.shade.material.uniforms.proj.value = cam.projectionMatrix.elements[5];
    renderer.setRenderTarget(this.a); this.shade.render(renderer);
    this.mix.material.uniforms.img.value = read.texture; this.mix.material.uniforms.strength.value = this.strength;
    renderer.setRenderTarget(this.renderToScreen ? null : write); this.mix.render(renderer); renderer.setRenderTarget(target);
  }
  setSize() {}   // always half the frame
}
