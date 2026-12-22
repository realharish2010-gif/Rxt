// TEMPORARY: three.js with the graphics-card renderer swapped for flat 2D shapes, so a browser without WebGL shows where things are.
export * from "/vendor/three.module.min.js";
import * as T from "/vendor/three.module.min.js";
const v = new T.Vector3(), pts = new Map();
function sample(geo) { if (!pts.has(geo)) { const p = geo.attributes.position, out = [], n = Math.max(1, Math.floor(p.count / 900)); for (let i = 0; i < p.count; i += n) out.push(new T.Vector3().fromBufferAttribute(p, i)); pts.set(geo, out); } return pts.get(geo); }
function hull(a) { a.sort((p, q) => p[0] - q[0] || p[1] - q[1]); const c = (o, p, q) => (p[0] - o[0]) * (q[1] - o[1]) - (p[1] - o[1]) * (q[0] - o[0]), half = (l) => { const h = []; for (const p of l) { while (h.length > 1 && c(h[h.length - 2], h[h.length - 1], p) <= 0) h.pop(); h.push(p); } h.pop(); return h; }; return half(a).concat(half(a.slice().reverse())); }
export class WebGLRenderer {
  constructor(o) { this.canvas = this.domElement = o.canvas; this.g = o.canvas.getContext("2d"); this.r = 1; }
  getContext() { return this.g; } setClearColor() {} setPixelRatio(r) { this.r = r; } getPixelRatio() { return this.r; } setScissor() {} setScissorTest() {} setViewport() {}
  setSize(w, h) { this.canvas.width = Math.floor(w * this.r); this.canvas.height = Math.floor(h * this.r); }
  setAnimationLoop(fn) { this.fn = fn; if (fn && !this.on) { this.on = true; const go = (t) => { if (!this.fn) { this.on = false; return; } this.fn(t); requestAnimationFrame(go); }; requestAnimationFrame(go); } }
  render(scene, cam) {
    const g = this.g, W = this.canvas.width, H = this.canvas.height; g.clearRect(0, 0, W, H); scene.updateMatrixWorld(true); cam.updateMatrixWorld(true); const list = [];
    scene.traverseVisible((m) => { if (m.isMesh && m.getWorldScale(v).x > 0.001) list.push([m.getWorldPosition(new T.Vector3()).z, m]); });
    list.sort((a, b) => a[0] - b[0]);
    for (const [, m] of list) { const mat = Array.isArray(m.material) ? m.material[1] : m.material, h = hull(sample(m.geometry).map((p) => { v.copy(p).applyMatrix4(m.matrixWorld).project(cam); return [(v.x * 0.5 + 0.5) * W, (0.5 - v.y * 0.5) * H]; }));
      g.fillStyle = "#" + mat.color.getHexString(); g.strokeStyle = "rgba(0,0,0,.35)"; g.beginPath(); h.forEach((p, i) => (i ? g.lineTo(p[0], p[1]) : g.moveTo(p[0], p[1]))); g.closePath(); g.fill(); g.stroke(); }
  }
}
export class PMREMGenerator { fromScene() { return { texture: null }; } dispose() {} }
