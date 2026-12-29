"""Mummy, the cat knows your UPI PIN. Cinematic Real.

Mummy fires Purple at the cat (it does not care), finds out she shouted the PIN at the shop herself, sets a new
one on the terrace, and son and cat end up facing the wall. Places: a sitting room at dusk, a kirana shop in the
morning, a barber shop at noon, a terrace at night.

My own previews: --fast (half size), --only home,shop (build just these places).
"""
import os, sys, math, random, tempfile
SKILL = os.environ.get("STYLE_SKILL", os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, SKILL)
import bpy, bmesh
import numpy as np
from mathutils import Vector, Matrix, Euler
import kit, photo, real, render, film, dress
import setlib as L
from buddy import Buddy
from typography import Overlay

FPS, DUR = 30, 24.0
FRAMES = int(round(DUR * FPS))
F = film.Director.frame


def _flag(name, value=False):
    if name not in sys.argv:
        return None
    i = sys.argv.index(name); v = sys.argv[i + 1] if value else True
    del sys.argv[i:i + (2 if value else 1)]
    return v


FAST = _flag("--fast")
ONLY = _flag("--only", True)
ONLY = set(ONLY.split(",")) if ONLY else None
wanted = lambda n: ONLY is None or n in ONLY

kit.reset(seed=83)
S = render.setup(frames=FRAMES)
photo.look(warmth=0.1, sat=1.12, **(dict(res=(405, 720), samples=8) if FAST else {}))
D = film.Director(S, FRAMES, flash=0.45)
D.p["hook"] = (0.03, 0.22, 0.0, 0)                        # the two lights are the bang: no white, no blast blur, frame 1 is sharp
D.hook(0.0, 0.6, 1.5, drop=False)


# =================================================================== the cat
FUR_DARK, FUR_MID, FUR_LIGHT, FUR_WHITE = (np.array(kit.rgb(c)[:3]) for c in ("2A2421", "84776A", "B3A594", "F1ECE2"))


def _sm(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)


def _mix(a, b, w):
    return a * (1 - w[:, None]) + b * w[:, None]


def coat_body(p):
    """Grey tabby with a white bib and socks: colour at points p of the body."""
    x, y, z = p.T
    wob = 0.012 * np.sin(x * 55 + z * 31) + 0.008 * np.sin(y * 70 + 1.3)
    s = np.sin((z * 0.86 - y * 0.55 + np.abs(x) * 0.25 + wob) * 2 * np.pi / 0.043)
    c = _mix(np.tile(FUR_MID, (len(p), 1)), np.tile(FUR_LIGHT, (len(p), 1)), _sm(-0.2, 0.9, np.sin(z * 40 + y * 23)) * 0.45)
    c = _mix(c, FUR_DARK, _sm(0.25, 0.75, s) * 0.85)
    c = _mix(c, FUR_DARK, _sm(0.022, 0.006, np.abs(x)) * _sm(0.0, 0.05, y) * 0.8)                     # the dark line down the back
    bib = _sm(-0.005, -0.045, y) * _sm(0.050, 0.030, np.abs(x) + 0.012 * np.sin(z * 60)) * _sm(0.05, 0.10, z)
    socks = _sm(0.062, 0.040, z + 0.008 * np.sin(x * 160)) * _sm(0.03, -0.02, y)
    return _mix(c, FUR_WHITE, np.maximum(bib, socks))


def coat_head(p):
    x, y, z = p.T; ax = np.abs(x)
    c = _mix(np.tile(FUR_MID, (len(p), 1)), np.tile(FUR_LIGHT, (len(p), 1)), _sm(0.02, -0.05, y) * 0.35)
    m = np.sin(ax * 2 * np.pi / 0.0175 + 1.2 + z * 14) * _sm(0.074, 0.088, z)                       # the M on the forehead
    c = _mix(c, FUR_DARK, _sm(0.1, 0.6, m) * 0.9)
    cheek = np.sin((z * 1.0 + ax * 0.45 + y * 0.35) * 2 * np.pi / 0.026) * _sm(0.030, 0.042, ax) * _sm(0.078, 0.066, z)
    c = _mix(c, FUR_DARK, _sm(0.2, 0.7, cheek) * 0.85)
    back = np.sin((z + y * 0.6) * 2 * np.pi / 0.034) * _sm(0.0, 0.03, y)
    c = _mix(c, FUR_DARK, _sm(0.2, 0.7, back) * 0.8)
    ring = np.sqrt(((ax - 0.0255) / 1.15) ** 2 + (z - 0.058) ** 2)
    c = _mix(c, FUR_LIGHT, _sm(0.026, 0.019, ring) * _sm(-0.02, -0.04, y) * 0.8)
    blaze = _sm(0.013, 0.006, ax - np.clip(0.062 - z, 0, 1) * 0.9) * _sm(0.086, 0.066, z) * _sm(-0.03, -0.05, y)
    muzzle = _sm(0.040, 0.031, np.sqrt((x / 1.15) ** 2 + ((z - 0.022) / 0.95) ** 2)) * _sm(-0.02, -0.045, y)
    return _mix(c, FUR_WHITE, np.maximum(blaze, muzzle))


def coat_tail(p):
    x, y, z = p.T
    t = np.arctan2(y, x) if len(p) else x
    s = np.sin(t * 13)
    return _mix(np.tile(FUR_MID, (len(p), 1)), FUR_DARK, _sm(0.0, 0.5, s) * 0.88)


def sculpt(name, blobs, voxel=0.0045, smooth=7):
    """Blobs [(centre, radii, rotation)] melted into one smooth skin."""
    bm = bmesh.new()
    for c, r, rot in blobs:
        r = (r, r, r) if isinstance(r, (int, float)) else r
        bmesh.ops.create_icosphere(bm, subdivisions=3, radius=1, matrix=Matrix.LocRotScale(Vector(c), Euler(rot or (0, 0, 0)).to_quaternion(), Vector(r)))
    me = bpy.data.meshes.new(name + "_raw"); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
    md = o.modifiers.new("r", "REMESH"); md.mode = "VOXEL"; md.voxel_size = voxel
    sm = o.modifiers.new("s", "SMOOTH"); sm.factor = 0.5; sm.iterations = smooth
    out = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    out.name = name; bpy.data.objects.remove(o); out.shade_smooth()
    return out


def chain(pts, n=10):
    """Round limbs: spheres along [(x, y, z, r), ...]."""
    out = []
    for a, b in zip(pts, pts[1:]):
        for k in range(n):
            u = k / n; out.append((tuple(a[i] + (b[i] - a[i]) * u for i in range(3)), a[3] + (b[3] - a[3]) * u, None))
    out.append((pts[-1][:3], pts[-1][3], None))
    return out


def paint_mesh(me, coat):
    p = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", p)
    c = np.ones((len(me.vertices), 4), np.float32); c[:, :3] = coat(p.reshape(-1, 3)) * 0.75
    a = me.color_attributes.new("coat", "FLOAT_COLOR", "POINT"); a.data.foreach_set("color", c.ravel())


def fur_mat(name, rough):
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m = bpy.data.materials.new(name); m.use_nodes = True; m["rxt_up"] = 1; nt = m.node_tree; b = nt.nodes["Principled BSDF"]
    a = nt.nodes.new("ShaderNodeAttribute"); a.attribute_name = "coat"; nt.links.new(a.outputs["Color"], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = rough; b.inputs["Specular IOR Level"].default_value = 0.35
    return m


def grow(me, name, n, length, comb, coat, bare=None, seed=1, width=0.00055):
    """Hair by hair over a skin: length(p) and comb(p, normal) shape it, coat(p) colours it, bare(p) leaves gaps."""
    rng = np.random.default_rng(seed); me.calc_loop_triangles(); T = len(me.loop_triangles)
    tri = np.empty(T * 3, np.int32); me.loop_triangles.foreach_get("vertices", tri); tri = tri.reshape(-1, 3)
    co = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3)
    no = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("normal", no); no = no.reshape(-1, 3)
    a, b, c = co[tri[:, 0]], co[tri[:, 1]], co[tri[:, 2]]
    area = np.linalg.norm(np.cross(b - a, c - a), axis=1); pick = rng.choice(T, n, p=area / area.sum())
    u, v = rng.random(n), rng.random(n); f = u + v > 1; u[f], v[f] = 1 - u[f], 1 - v[f]; w = np.stack([1 - u - v, u, v], 1)
    P = np.einsum("nk,nki->ni", w, co[tri[pick]]); N = np.einsum("nk,nki->ni", w, no[tri[pick]]); N /= np.linalg.norm(N, axis=1, keepdims=True)
    if bare is not None:
        k = ~bare(P); P, N = P[k], N[k]
    n = len(P); ln = length(P) * rng.uniform(0.65, 1.25, n)
    t = comb(P, N); t -= (t * N).sum(1, keepdims=True) * N; t /= np.maximum(np.linalg.norm(t, axis=1, keepdims=True), 1e-5)
    q = (P * 95).astype(int); h = (q[:, 0] * 73856093 ^ q[:, 1] * 19349663 ^ q[:, 2] * 83492791) & 1023                # locks: neighbours lean together
    lean = np.random.default_rng(seed + 9).normal(0, 0.30, (1024, 3))[h] + rng.normal(0, 0.16, (n, 3)); t = t + lean
    s = np.array([0, 0.22, 0.48, 0.75, 1.0])[None, :, None]; ln = ln[:, None, None]
    pts = P[:, None] - N[:, None] * 0.001 + ln * (N[:, None] * (0.72 * s - 0.42 * s * s) + t[:, None] * (0.30 * s + 0.55 * s * s))
    hc = bpy.data.hair_curves.new(name); hc.add_curves([5] * n)
    hc.attributes["position"].data.foreach_set("vector", pts.astype(np.float32).ravel())
    r = hc.attributes.get("radius") or hc.attributes.new("radius", "FLOAT", "POINT")
    r.data.foreach_set("value", np.tile(np.array([1.0, 1.0, 0.85, 0.55, 0.12]) * width, n).astype(np.float32))
    col = np.ones((n, 4), np.float32); col[:, :3] = coat(P) * rng.uniform(0.78, 1.22, (n, 1))
    hc.attributes.new("coat", "FLOAT_COLOR", "CURVE").data.foreach_set("color", col.ravel())
    hc.materials.append(fur_mat("fur_hair", 0.5))
    return hc


def eye_mat():
    """A cat's eye: green to amber iris with fine rays, a dark rim, a tall pupil opened by the dim light."""
    if "cat_eye" in bpy.data.materials:
        return bpy.data.materials["cat_eye"]
    n = 512; yy, xx = np.mgrid[0:n, 0:n] / (n / 2) - 1; r = np.hypot(xx, yy); a = np.arctan2(yy, xx)
    ray = 0.5 + 0.5 * np.sin(a * 61 + 3 * np.sin(a * 17)) * np.sin(a * 23 + 1)
    amber, green, deep = np.array([0.78, 0.55, 0.12]), np.array([0.42, 0.60, 0.16]), np.array([0.10, 0.16, 0.05])
    t = np.clip((r - 0.25) / 0.5, 0, 1)[..., None]
    c = (amber * (1 - t) + green * t) * (0.72 + 0.45 * ray[..., None])
    k = np.clip((r - 0.74) / 0.16, 0, 1)[..., None]; c = c * (1 - k) + deep * 0.25 * k
    pup = np.clip((1 - np.hypot(xx / 0.27, yy / 0.70)) * 7, 0, 1)[..., None]; c = c * (1 - pup) + 0.004 * pup
    from PIL import Image
    path = os.path.join(tempfile.gettempdir(), "rxt_cat_eye.png"); Image.fromarray((np.clip(c, 0, 1) * 255).astype("uint8")).save(path)
    m = bpy.data.materials.new("cat_eye"); m.use_nodes = True; m["rxt_up"] = 1; nt = m.node_tree; b = nt.nodes["Principled BSDF"]
    im = nt.nodes.new("ShaderNodeTexImage"); im.image = bpy.data.images.load(path); nt.links.new(im.outputs[0], b.inputs["Base Color"])
    nt.links.new(im.outputs[0], b.inputs["Emission Color"]); b.inputs["Emission Strength"].default_value = 0.035      # light gathered in the eye
    b.inputs["Roughness"].default_value = 0.25; b.inputs["Coat Weight"].default_value = 1.0; b.inputs["Coat Roughness"].default_value = 0.02
    return m


EYE = [(sx * 0.0255, -0.0458, 0.058) for sx in (-1, 1)]
EYE_R = 0.0158


def _ear_mesh(sx, inner=False):
    """One ear: a curved, pointed shell open to the front."""
    vs, fs, n, m = [], [], 9, 7
    for j in range(m):
        v = j / (m - 1); w = 0.0265 * (1 - v) ** 0.72 * (0.86 if inner else 1) + 0.0008
        for i in range(n):
            u = i / (n - 1) * 2 - 1
            vs.append((u * w + sx * 0.007 * v, 0.014 * (1 - u * u) * (1 - v * 0.75) - (0.0022 if inner else 0) + 0.004 * v, v * (0.049 if inner else 0.053)))
    for j in range(m - 1):
        for i in range(n - 1):
            a = j * n + i; fs.append((a, a + 1, a + n + 1, a + n))
    me = bpy.data.meshes.new("ear"); me.from_pydata(vs, [], fs); me.shade_smooth()
    return me


_CAT = {}


def _cat_parts():
    if _CAT:
        return _CAT
    body = chain([(0, .105, .090, .088), (0, .080, .140, .092), (0, .045, .195, .083), (0, .015, .245, .066), (0, -.004, .290, .052)], 8)
    for sx in (-1, 1):
        body += [((sx * .070, .055, .072), (.046, .088, .070), None), ((sx * .076, -.040, .017), (.022, .046, .016), None),
                 ((sx * .030, -.012, .200), (.034, .040, .060), None)]
        body += chain([(sx * .036, -.026, .190, .029), (sx * .034, -.044, .110, .0225), (sx * .033, -.050, .030, .0195)], 9)
        body += [((sx * .034, -.066, .017), (.0225, .032, .0165), None)]
        body += [((sx * .034 + dx, -.090, .012), (.0075, .011, .010), None) for dx in (-.013, -.0045, .0045, .013)]
    b = sculpt("cat_body", body)
    head = [((0, -.004, .062), (.054, .052, .047), None), ((0, .012, .030), (.048, .044, .042), None), ((0, -.050, .044), (.019, .024, .020), None),
            ((0, -.030, .080), (.036, .026, .020), None), ((0, -.056, .015), (.017, .016, .013), None)]
    for sx in (-1, 1):
        head += [((sx * .034, -.022, .034), (.028, .030, .027), None), ((sx * .0125, -.064, .0265), (.0165, .0165, .0145), None),
                 ((sx * .026, -.036, .058), (.020, .018, .018), None)]
    h = sculpt("cat_head", head, 0.0034, 6)
    pts = []
    for k in range(15):                                   # the tail lies round the right side to the front paws
        t = k / 14; a = math.radians(92 - 150 * t); R = 0.165 - 0.02 * t
        pts.append((R * math.cos(a) * 0.86, 0.035 + R * math.sin(a), 0.022 + 0.05 * (1 - t) ** 4, 0.0155 - 0.004 * t))
    tail = sculpt("cat_tail", chain(pts, 5), 0.004, 4)
    for me, coat in ((b, coat_body), (h, coat_head), (tail, coat_tail)):
        paint_mesh(me, coat); me.materials.append(fur_mat("fur_skin", 0.85))
    down = lambda p, n: np.tile(np.array([0.0, 0.25, -1.0]), (len(p), 1))
    nose = np.array([0, -0.082, 0.040])

    def body_len(p):
        x, y, z = p.T; bib = _sm(-0.01, -0.05, y) * _sm(0.12, 0.17, z) * _sm(0.06, 0.03, np.abs(x))
        return 0.0125 + 0.013 * bib + 0.005 * _sm(0.02, 0.09, y) - 0.0085 * _sm(0.10, 0.03, z) * _sm(0.02, -0.03, y)

    def head_len(p):
        d = np.linalg.norm(p - nose, axis=1); side = _sm(0.030, 0.055, np.abs(p[:, 0])) * _sm(0.06, 0.02, p[:, 2])
        return 0.0028 + 0.0085 * _sm(0.02, 0.085, d) + 0.011 * side

    def bare(p):
        q = np.zeros(len(p), bool)
        for e in EYE:
            q |= (np.linalg.norm((p - np.array(e)) * np.array([0.92, 0.6, 1.08]), axis=1) < EYE_R * 0.95) & (p[:, 1] < -0.03)
        return q | (np.linalg.norm((p - nose) * np.array([1, 0.7, 1.2]), axis=1) < 0.0085)
    k = 0.6 if FAST else 1.0
    _CAT.update(body=b, head=h, tail=tail,
                f_body=grow(b, "fur_body", int(95000 * k), body_len, down, coat_body, seed=2, width=0.00062 / k ** 0.5),
                f_head=grow(h, "fur_head", int(62000 * k), head_len, lambda p, n: p - nose + np.array([0, 0.02, -0.004]), coat_head, bare, 3, 0.00042 / k ** 0.5),
                f_tail=grow(tail, "fur_tail", int(17000 * k), lambda p: np.full(len(p), 0.016),
                            lambda p, n: np.stack([p[:, 1] - 0.035, -p[:, 0], p[:, 0] * 0], 1), coat_tail, seed=4, width=0.00062 / k ** 0.5))
    pink = photo.plain("B98078", 0.75, name="cat_ear_in"); back = photo.plain("5D5147", 0.9, name="cat_ear_out")
    for sx in (-1, 1):
        o = _ear_mesh(sx); o.materials.append(back); i = _ear_mesh(sx, True); i.materials.append(pink)
        dark = lambda p: np.tile(FUR_MID * 0.72, (len(p), 1)); lite = lambda p: np.tile(FUR_LIGHT, (len(p), 1))
        up = lambda p, n: np.tile(np.array([0.0, 0.1, 1.0]), (len(p), 1))
        o.flip_normals() if o.polygons[0].normal.y < 0 else None
        _CAT[f"ear{sx}"], _CAT[f"ear_in{sx}"] = o, i
        _CAT[f"f_ear{sx}"] = grow(o, "fur_ear", int(5500 * k), lambda p: np.full(len(p), 0.0052), up, dark, seed=6 + sx, width=0.00042 / k ** 0.5)
        _CAT[f"f_tuft{sx}"] = grow(i, "fur_tuft", 420, lambda p: np.full(len(p), 0.017), up, lite, lambda p: p[:, 2] > 0.022, seed=16 + sx, width=0.0003)
    ball = bpy.data.meshes.new("cat_ball"); bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=40, v_segments=24, radius=1); bm.to_mesh(ball); bm.free()
    uv = ball.uv_layers.new()
    for lp in ball.loops:
        v = ball.vertices[lp.vertex_index].co; uv.data[lp.index].uv = (v.x / 2 + 0.5, v.z / 2 + 0.5)
    ball.shade_smooth(); ball.materials.append(eye_mat()); _CAT["eye"] = ball
    lid = bpy.data.meshes.new("cat_lid"); bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=40, v_segments=24, radius=1.045)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.y < -0.02], context="VERTS"); bm.to_mesh(lid); bm.free()
    lid_coat = lambda p: _mix(np.tile(FUR_LIGHT * 0.95, (len(p), 1)), FUR_DARK, _sm(0.16, 0.06, p[:, 1]))              # a dark rim
    lid.shade_smooth(); paint_mesh(lid, lid_coat); lid.materials.append(fur_mat("fur_skin", 0.85)); _CAT["lid"] = lid
    _CAT["f_lid"] = grow(lid, "fur_lid", int(2600 * k), lambda p: np.full(len(p), 0.20), lambda p, n: np.tile(np.array([0.0, -0.3, 1.0]), (len(p), 1)),
                         lid_coat, lambda p: p[:, 1] < 0.05, seed=31, width=0.026 / k ** 0.5)
    return _CAT


class Cat:
    """The accused: a grey tabby sitting upright, about 0.4 m tall at s=1, facing -y. Only the head, lids, ears and
    tail ever move."""

    def __init__(self, loc, rz=0.0, s=1.45):
        P = _cat_parts(); C = bpy.context.scene.collection.objects

        def put(key, parent, at=(0, 0, 0)):
            o = bpy.data.objects.new("cat_" + key, P[key]); C.link(o); o.parent = parent; o.location = at
            return o
        self.g = kit.empty(loc, "cat"); self.g.rotation_euler.z = rz; self.g.scale = (s, s, s)
        for k in ("body", "f_body"):
            put(k, self.g)
        self.tail = kit.empty((0, 0, 0), "cat_tailroot"); self.tail.parent = self.g
        for k in ("tail", "f_tail"):
            put(k, self.tail)
        self.head = kit.empty((0, -0.006, 0.300), "cat_headroot"); self.head.parent = self.g; self.head.scale = (1.16,) * 3
        for k in ("head", "f_head"):
            put(k, self.head)
        self.lids, self.ears = [], []
        for e in EYE:
            o = put("eye", self.head, e); o.scale = (EYE_R,) * 3; o.rotation_euler = (0.06, 0, 0.16 if e[0] > 0 else -0.16)
            for low in (0, 1):
                l = put("lid", self.head, e); l.scale = (EYE_R,) * 3; put("f_lid", l); self.lids.append((l, low))
        for sx in (-1, 1):
            p = kit.empty((sx * 0.0345, -0.004, 0.090), "cat_ear"); p.parent = self.head; p.rotation_euler = (-0.12, sx * 0.30, sx * 0.30)
            for k in (f"ear{sx}", f"ear_in{sx}", f"f_ear{sx}", f"f_tuft{sx}"):
                put(k, p)
            self.ears.append((p, sx))
        nose = kit.ball((0, 0, 0), (0.0068, 0.0050, 0.0048), photo.plain("A8635C", 0.35, name="cat_nose"), 20); nose.parent = self.head; nose.location = (0, -0.0815, 0.0400)
        dark = photo.plain("33231F", 0.8, name="cat_mouth"); wh = photo.plain("F4F1EA", 0.4, name="cat_whisker")
        lines = [([(0, -.0828, .0365), (0, -.0820, .0300)], .0008, dark)]
        rng = random.Random(5)
        for sx in (-1, 1):
            lines.append(([(0, -.0820, .0300), (sx * .006, -.0815, .0262), (sx * .014, -.0775, .0245), (sx * .020, -.0700, .0262)], .0008, dark))
            for k in range(8):
                a = (sx * rng.uniform(.013, .021), -.074, .024 + .0022 * (k % 4)); q = rng.uniform(.050, .078); up = rng.uniform(-.25, .30)
                lines.append(([a, (a[0] + sx * q * .55, a[1] - .010, a[2] + q * up * .8), (a[0] + sx * q, a[1] + .006, a[2] + q * (up - .16))], .00032, wh))
            for k in range(2):
                a = (sx * .026, -.055, .078); lines.append(([a, (a[0] + sx * .012, a[1] - .012, a[2] + .022 + .006 * k), (a[0] + sx * .028, a[1] - .008, a[2] + .034 + .006 * k)], .00026, wh))
        for pts, r, m in lines:
            t = kit.tube(pts, r, m, "cat_line"); t.parent = self.head
        self.f0 = None; self.lid(1, 0.50)

    def look(self, t, yaw=0.0, pitch=0.0, roll=0.0):
        """Head turned (degrees): yaw + = to the cat's own right hand side of the picture, pitch + = down."""
        kit.key(self.head, "rotation_euler", F(t), (math.radians(pitch), math.radians(roll), math.radians(yaw)))

    def lid(self, f, shut):
        """0 wide open, 0.4 bored, 1 closed."""
        for l, low in self.lids:
            a = (0.28 + 1.90 * shut) if not low else -(0.42 + 0.55 * shut ** 2)
            kit.key(l, "rotation_euler", f, (a, 0, 0))

    def blink(self, t, rest=0.50, slow=5):
        f = F(t); self.lid(f - slow, rest); self.lid(f, 1.0); self.lid(f + 3, 1.0); self.lid(f + 3 + slow, rest)

    def twitch(self, t, which=1):
        p, sx = self.ears[which]; r = p.rotation_euler.copy()
        for df, k in ((0, 0), (2, 0.35), (4, -0.1), (6, 0)):
            kit.key(p, "rotation_euler", F(t) + df, (r.x + k, r.y + sx * k * 0.6, r.z))

    def swish(self, t0, t1, amount=0.10, every=1.5):
        for f in range(F(t0), F(t1) + 1, 5):
            kit.key(self.tail, "rotation_euler", f, (0, 0, amount * math.sin((f / FPS) * 2 * math.pi / every)))

    def move(self, t, loc, rz):
        """Sits somewhere else from time t on (only ever during a cut)."""
        f = F(t)
        for path, new in (("location", loc), ("rotation_euler", (0, 0, rz))):
            old = tuple(getattr(self.g, path)); kit.key(self.g, path, f - 1, old); kit.key(self.g, path, f, new)


# =================================================================== the family
def cloth_mat(col, name):
    return L.surface("rough_linen", 0.5, tint=col, keep=0.1, sheen=0.35, coords="object", name=name)


def dupatta(b, col="1B8A60", hem="EFE6D2"):
    """Mummy's dupatta: over the head, falling behind both arms, with a pale border. It never touches her face."""
    n, m = 96, 22; vs, fs, mats = [], [], []; R, drop = 1.165, 1.0; arc = math.pi * 1.16 * R; tot = arc + 2 * drop
    for i in range(n + 1):
        s = i / n * tot; side = 0.0
        if s < drop:
            a = math.pi * 1.08; k = 1 - s / drop; side = 1 - k * 0.0; base = (R * math.cos(a) - 0.10 * k, R * math.sin(a) - (drop - s)); nrm = (-1, 0); fall = k
        elif s > drop + arc:
            a = -math.pi * 0.08; k = (s - drop - arc) / drop; base = (R * math.cos(a) + 0.10 * k, R * math.sin(a) - k * drop); nrm = (1, 0); fall = k
        else:
            a = math.pi * 1.08 - (s - drop) / R; base = (R * math.cos(a), R * math.sin(a)); nrm = (math.cos(a), math.sin(a)); fall = 0
        top = max(0.0, math.sin(a)) if 0 < fall + 1 else 0
        for j in range(m + 1):
            v = j / m; front = -0.36 + 0.36 * (1 - top) ** 1.3 + 0.10 * fall; depth = 0.70 - 0.18 * top
            fold = (0.035 * math.sin(v * 17 + s * 1.7) + 0.02 * math.sin(v * 31 + 1)) * (0.25 + 0.75 * (1 - top)) + 0.012 * math.sin(s * 9 + v * 4)
            r = fold - 0.05 * v * top * 2 * v
            vs.append((base[0] + nrm[0] * r, front + depth * v + 0.02 * math.sin(s * 5) * (1 - top), base[1] + nrm[1] * r))
    for i in range(n):
        for j in range(m):
            k = i * (m + 1) + j; fs.append((k, k + 1, k + m + 2, k + m + 1)); mats.append(1 if j < 2 or i < 3 or i >= n - 3 else 0)
    me = bpy.data.meshes.new("dupatta"); me.from_pydata(vs, [], fs); me.materials.append(cloth_mat(col, "dupatta_green")); me.materials.append(cloth_mat(hem, "dupatta_hem"))
    me.polygons.foreach_set("material_index", mats); me.shade_smooth()
    o = bpy.data.objects.new("dupatta", me); bpy.context.scene.collection.objects.link(o); o.parent = b.root
    md = o.modifiers.new("t", "SOLIDIFY"); md.thickness = 0.022; md.offset = 1
    return o


def mummy(loc, rz=0.0):
    b = Buddy(loc=loc, scale=0.56, seed=3, rz=rz)
    dupatta(b)
    dot = kit.cyl((0, 0, 0), 0.052, 0.02, photo.plain("A3121C", 0.5, name="bindi"), 28, (math.pi / 2, 0, 0)); dot.parent = b.root; dot.location = (0, -0.178, 0.40)
    for arm in b.arms:                                    # glass bangles
        for k, c in enumerate(("A3121C", "0F6B4C", "A3121C")):
            bpy.ops.mesh.primitive_torus_add(major_radius=0.088, minor_radius=0.016, major_segments=28, minor_segments=8)
            t = bpy.context.object; t.data.materials.append(photo.plain(c, 0.15, name="bangle" + c)); t.parent = arm; t.location = (0, 0, -0.43 - 0.036 * k); t.data.shade_smooth()
    return b


def son(loc, rz=0.0):
    return Buddy(loc=loc, scale=0.36, hat="beanie", seed=8, rz=rz)


def arms(b, keys):
    """Poses both arms by hand over a span: keys = [(t, (left xyz), (right xyz))], eased, every 2 frames (over pose())."""
    for (t0, l0, r0), (t1, l1, r1) in zip(keys, keys[1:]):
        for f in range(F(t0), F(t1) + 1):
            u = kit.ease((f - F(t0)) / max(1, F(t1) - F(t0))); sh = 0.02 * math.sin(f * 1.7)
            for arm, a, c in ((b.arms[0], l0, l1), (b.arms[1], r0, r1)):
                kit.key(arm, "rotation_euler", f, tuple(p + (q - p) * u + sh for p, q in zip(a, c)))


def phone(parent, loc, rot, s=1.0, screen="C9B8FF", glow=1.0):
    """A plain phone, its screen a keypad of blank keys (no words, no numbers)."""
    g = kit.empty((0, 0, 0), "phone"); g.parent = parent; g.location = loc; g.rotation_euler = rot; g.scale = (s, s, s)
    parts = [kit.cube((0, 0, 0), (0.078, 0.009, 0.158), photo.plain("16171B", 0.25, 0.3), bev=0.004),
             kit.cube((0, -0.0052, 0), (0.070, 0.0008, 0.148), kit.glow(screen, glow))]
    key = kit.glow("4A3A78", glow * 0.8); dot = kit.glow("FFFFFF", glow * 1.4)
    for r in range(4):
        for c in range(3):
            parts.append(kit.cube((-0.021 + 0.021 * c, -0.0060, -0.010 - 0.016 * r), (0.016, 0.0008, 0.011), key))
    for k in range(4):
        parts.append(kit.cyl((-0.0195 + 0.013 * k, -0.0060, 0.030), 0.0036, 0.0008, dot, 14, (math.pi / 2, 0, 0)))
    for p in parts:
        p.parent = g; p.visible_shadow = False
    return g


def stock(x0, x1, y, levels, seed):
    """Shelf boards packed the way a kirana shop packs them: tins, jars, bottles, cartons, two deep, no two alike."""
    rng = random.Random(seed); board = L.surface("wood_table_worn", 0.9, tint="7A5638", keep=0.45)
    paint = [photo.plain(c, 0.45, name="tin" + c) for c in ("7E2C2E", "2E5F78", "C7B083", "3F6B48", "B5652E", "D8D2C2", "574268", "A93F3A")]
    for z in levels:
        kit.cube(((x0 + x1) / 2, y, z - 0.02), (x1 - x0, 0.36, 0.035), board)
        for deep in (0.09, -0.07):
            x = x0 + 0.08
            while x < x1 - 0.08:
                kind = rng.choice(("tin", "tin", "box", "box", "jar", "bottle", "prop")); h = rng.uniform(0.15, 0.28); m, m2 = rng.sample(paint, 2)
                if kind == "tin":
                    r = rng.uniform(0.045, 0.07); w = 2 * r
                    real.B.cyl((x + r, y + deep, z + h / 2), r, h, m, 20); real.B.cyl((x + r, y + deep, z + h * 0.45), r + 0.0015, h * 0.42, m2, 20); real.B.cyl((x + r, y + deep, z + h), r * 0.94, 0.012, photo.steel(), 20)
                elif kind == "box":
                    w = rng.uniform(0.09, 0.17); t = rng.uniform(-0.12, 0.12)
                    real.B.box((x + w / 2, y + deep, z + h / 2), (w, 0.09, h), m, rz=t); real.B.box((x + w / 2, y + deep - 0.001, z + h * 0.62), (w + 0.002, 0.091, h * 0.26), m2, rz=t)
                elif kind == "prop":
                    mid = rng.choice(("oil_tin", "can_rusted", "pot_enamel_01", "plastic_thermos", "metal_jug")); w0, _, h0 = L.size(mid); k = min(1.0, 0.27 / h0, 0.22 / w0); w = w0 * k
                    L.prop(mid, (x + w / 2, y + deep, z), rng.uniform(-0.3, 0.3), k)
                else:
                    photo.vessel(kind, (x + 0.06, y + deep, z), None if kind == "jar" else m, rng.uniform(0.8, 1.15), (0, 0, x)); w = 0.12
                x += w + rng.uniform(0.006, 0.03)
    real.B.flush("stock")


def packet_strip(x, y, z, n, seed):
    """A hanging strip of small puffed foil packets, crimped at both ends, each with a coloured band."""
    rng = random.Random(seed); cols = [("A9343A", "E3D6B8"), ("28618C", "DDE3E6"), ("3B7D4C", "E7DDB4"), ("C0632C", "F0E4CC"), ("6B3A78", "DCCFE0"), ("BFB9AA", "8E2F2F")][seed % 6]
    key = f"packet{seed % 6}"; me = bpy.data.meshes.get(key)
    if not me:
        N, vs, fs, mi = 12, [], [], []
        for side in (1, -1):
            for j in range(N + 1):
                for i in range(N + 1):
                    u, v = i / N * 2 - 1, j / N * 2 - 1; puff = (max(0, 1 - u * u) ** 0.6) * (max(0, 1 - (v / 0.84) ** 2) ** 0.6)
                    vs.append((u * 0.055 * (1 - 0.06 * puff), -side * (0.020 * puff + 0.0012 + 0.0016 * math.sin(u * 14 + v * 9) * puff), v * 0.070))
            for j in range(N):
                for i in range(N):
                    k = (0 if side > 0 else (N + 1) ** 2) + j * (N + 1) + i; q = (k, k + 1, k + N + 2, k + N + 1); fs.append(q if side > 0 else q[::-1]); mi.append(1 if 4 <= j <= 7 else 0)
        me = bpy.data.meshes.new(key); me.from_pydata(vs, [], fs)
        for c in cols:
            me.materials.append(photo.plain(c, 0.28, 0.35, name="foil" + c))
        me.polygons.foreach_set("material_index", mi); me.shade_smooth()
    for k in range(n):
        o = bpy.data.objects.new("packet", me); bpy.context.scene.collection.objects.link(o)
        o.location = (x + rng.uniform(-.006, .006), y + rng.uniform(-.01, .01), z - 0.07 - 0.142 * k); o.rotation_euler = (rng.uniform(-.10, .10), rng.uniform(-.05, .05), rng.uniform(-.45, .45))


# =================================================================== Purple
def orb_mat(name, col, strength, edge, core=0.0):
    """Light held in the air: dense in the middle, torn and see-through at the edge."""
    m = bpy.data.materials.new("glow_" + name); m.use_nodes = True; nt = m.node_tree; N, C = nt.nodes, nt.links.new; N.clear()
    lw = N.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.5
    tc = N.new("ShaderNodeTexCoord"); nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 2.6; nz.inputs["Detail"].default_value = 5; nz.inputs["Distortion"].default_value = 1.6
    C(tc.outputs["Object"], nz.inputs["Vector"])
    f = N.new("ShaderNodeMath"); f.operation = "SUBTRACT"; f.inputs[0].default_value = 1.0; C(lw.outputs["Facing"], f.inputs[1])
    p = N.new("ShaderNodeMath"); p.operation = "POWER"; C(f.outputs[0], p.inputs[0]); p.inputs[1].default_value = edge
    mr = N.new("ShaderNodeMapRange"); mr.inputs["From Min"].default_value = 0.32; mr.inputs["From Max"].default_value = 0.68; mr.inputs["To Min"].default_value = 0.35; mr.inputs["To Max"].default_value = 1.25; C(nz.outputs["Fac"], mr.inputs["Value"])
    a = N.new("ShaderNodeMath"); a.operation = "MULTIPLY"; a.use_clamp = True; C(p.outputs[0], a.inputs[0]); C(mr.outputs[0], a.inputs[1])
    e = N.new("ShaderNodeEmission"); e.inputs["Color"].default_value = kit.rgb(col); e.inputs["Strength"].default_value = strength
    t = N.new("ShaderNodeBsdfTransparent"); mx = N.new("ShaderNodeMixShader"); C(a.outputs[0], mx.inputs["Fac"]); C(t.outputs[0], mx.inputs[1]); C(e.outputs[0], mx.inputs[2])
    o = N.new("ShaderNodeOutputMaterial"); fd = N.new("ShaderNodeMath"); fd.name = "fade"; fd.operation = "MULTIPLY"; fd.inputs[1].default_value = 1.0; C(a.outputs[0], fd.inputs[0]); C(fd.outputs[0], mx.inputs["Fac"]); C(mx.outputs[0], o.inputs["Surface"]); kit.no_light_sampling(m)
    return m


class Orb:
    """A ball of light: a hot core, a torn shell, arcs whirling round it, and the real light it throws."""

    def __init__(self, name, col, hot, k=1.0, arcs=5, seed=1):
        self.g = kit.empty((0, 0, -20), "orb_" + name); self.parts = []
        for r, m in ((0.46, orb_mat(name + "_core", hot, 1.5 * k, 0.8)), (0.80, orb_mat(name + "_mid", col, 0.62 * k, 1.5)), (1.0, orb_mat(name + "_shell", col, 0.36 * k, 2.4))):
            o = kit.ball((0, 0, 0), r, m, 40); o.parent = self.g; o.visible_shadow = False; self.parts.append(o)
        rng = random.Random(seed); self.arcs = []
        am = kit.glow(hot, 1.1 * k)
        for i in range(arcs):
            q = kit.empty((0, 0, 0), "arc"); q.parent = self.g; q.rotation_euler = (rng.uniform(0, 6.3), rng.uniform(0, 6.3), rng.uniform(0, 6.3)); r = rng.uniform(0.88, 1.22); a0 = rng.uniform(0, 6.3); sp = rng.uniform(1.2, 2.6)
            pts = [((r + rng.uniform(-.06, .06)) * math.cos(a0 + sp * j / 9), (r + rng.uniform(-.06, .06)) * math.sin(a0 + sp * j / 9), rng.uniform(-.07, .07)) for j in range(10)]
            t = kit.tube(pts, 0.013, am, "arc"); t.parent = q; t.visible_shadow = False; self.arcs.append((q, rng.uniform(0.25, 0.5) * rng.choice((-1, 1))))
        d = bpy.data.lights.new("orb_" + name, "POINT"); d.color = kit.rgb(col)[:3]; d.energy = 0; d.shadow_soft_size = 0.06
        self.lamp = bpy.data.objects.new("orb_" + name, d); bpy.context.scene.collection.objects.link(self.lamp)

    def at(self, f, loc, r, watts):
        """One frame of its life."""
        fl = 1 + 0.10 * math.sin(f * 1.9) + 0.06 * math.sin(f * 3.7 + 1)
        kit.key(self.g, "location", f, loc); kit.key(self.g, "scale", f, (max(r, 1e-4) * (1 + 0.03 * math.sin(f * 2.3)),) * 3)
        kit.key(self.lamp, "location", f, Vector(loc)); self.lamp.data.energy = watts * fl; self.lamp.data.keyframe_insert("energy", frame=f)
        self.g.rotation_euler = (f * 0.11, f * 0.07, f * 0.15); self.g.keyframe_insert("rotation_euler", frame=f)
        for q, w in self.arcs:
            e = q.rotation_euler; q.rotation_euler = (e.x, e.y, e.z + w); q.keyframe_insert("rotation_euler", frame=f)

    def dim(self, f, k, solid=1.0):
        """Turns the glow (not the lamp) down to k of its strength at frame f; solid 0 = thinned out to nothing."""
        for o in self.parts:
            q = o.data.materials[0].node_tree.nodes["fade"].inputs[1]; q.default_value = solid; q.keyframe_insert("default_value", frame=f)
            for n in o.data.materials[0].node_tree.nodes:
                if n.type == "EMISSION":
                    q = n.inputs["Strength"]; n["full"] = n.get("full", q.default_value)
                    q.default_value = n["full"] * k; q.keyframe_insert("default_value", frame=f)

    def life(self, f0, f1):
        kit.show_between(self.g, f0, f1); kit.show_between(self.lamp, f0, f1)


def bit(t, a, b):
    return kit.ease((t - a) / (b - a))


# =================================================================== PLACE 1: the sitting room, blue dusk
CAT_AT, MUM_AT, SON_AT = (-0.33, -0.50), (0.06, 1.20), (0.86, 0.50)
if wanted("home"):
    with D.place("home", exposure=2.3, bounds=((-2.15, -2.6, 0), (2.15, 3.1, 2.75))):
        photo.room(4.5, 3.3, 2.85, back=2.8, wall=("painted_plaster_wall", "E2BE9C"), dado=("blue_plaster_weathered", "4F8A80"), dado_h=1.12,
                   floor=("terrazzo_tiles", "A89C8C"), polish=0.1, windows=((-1, 1.55, 1.62, 1.25, 1.25), (0, 1.25, 1.75, 0.95, 1.0)), bars="grille")
        rod = photo.plain("1E1B19", 0.6, 0.2, name="window_rod")              # round rods over the thin ones, thick enough not to flicker
        for k in range(1, 7):
            kit.cyl((0.775 + k * 0.95 / 7, 3.445, 1.75), 0.013, 1.0, rod, 12)
        for k in range(1, 10):
            kit.cyl((-2.395, 0.925 + k * 0.125, 1.62), 0.013, 1.25, rod, 12)
        photo.LIGHTS["blue_hour"] = dict(photo.LIGHTS["dusk"], hue=(0.42, 0.68, 1.55))
        photo.light("blue_hour", side=-1, sky=0.9, ground="4A5470")
        photo.air((0, 0.3, 1.4), (4.3, 5.7, 2.75), 0.022, col="E8E2FF", motes=160)
        photo.bulb((-1.15, 2.35, 2.22), watts=5.5, r=0.04, cord=0.5)
        photo.bulb((0.75, -1.35, 2.35), watts=8.5, r=0.04, cord=0.45)
        # against the far wall
        cab = L.prop("painted_wooden_cabinet", (-1.32, 2.95, 0), s=0.95)
        for mid, dx, h in (("brass_vase_02", -0.40, 0.42), ("mantel_clock_01", -0.05, 0.22), ("carved_wooden_elephant", 0.22, 0.14), ("standing_picture_frame_01", 0.42, 0.2)):
            L.prop(mid, L.on(cab, dx, -0.02), rz=dx * 0.6, h=h)
        L.prop("fancy_picture_frame_01", (-1.55, 3.26, 1.80), h=0.42); L.prop("hanging_picture_frame_03", (-0.95, 3.27, 1.62), h=0.40)
        L.prop("wall_clock", (-0.38, 3.27, 2.02)); tilt = L.prop("hanging_picture_frame_02", (0.12, 3.26, 1.50), h=0.36)
        for f, a in ((F(6.9), 0.0), (F(7.15), 0.34), (F(7.35), 0.20), (F(7.6), 0.27)):
            kit.key(tilt, "rotation_euler", f, (0, a, 0))
        chair = L.prop("ArmChair_01", (1.72, 2.35, 0), rz=-0.5, s=0.95)
        L.prop("throw_pillows_01", L.on(chair, 0.0, 0.05), rz=-0.4, s=0.55)
        L.prop("side_table_01", (0.62, 2.95, 0), s=0.9)
        L.prop("vintage_telephone_wall_clock", (2.2, 0.8, 1.55), rz=-math.pi / 2, h=0.5)
        L.prop("potted_plant_02", (-1.85, 0.55, 0), h=0.95, rz=0.8); L.prop("potted_plant_01", (1.95, 1.15, 0), h=1.25, rz=2.0)
        L.prop("wooden_bookshelf_worn", (-2.0, -1.0, 0), rz=math.pi / 2, s=0.85)
        L.prop("wicker_basket_01", (-0.95, 0.35, 0), rz=0.4, s=1.1)
        photo.cloth("heap", (-0.95, 0.35, 0.09), "fabric_pattern_05", "8C3B4A", s=0.42)
        L.prop("vintage_suitcase", (-1.72, 1.75, 0), rz=1.3, s=0.8)
        kit.cube((0.1, 0.75, 0.006), (2.5, 1.9, 0.012), L.surface("floral_jacquard", 0.9, tint="7A2F3A", keep=0.45, sheen=0.2))
        for y in (-0.17, 1.67):
            kit.cube((0.1, y, 0.008), (2.5, 0.07, 0.012), L.surface("rough_linen", 0.5, tint="E4D8BE"))
        photo.cable([(-1.15, 2.35, 2.85), (-0.2, 3.25, 2.74), (1.9, 3.27, 2.70)], 0.006, sag=0.03)
        photo.cable([(-0.62, 3.27, 0.4), (-0.60, 3.27, 1.2), (-0.62, 3.27, 2.7)], 0.006, sag=0)
        kit.cube((-0.62, 3.28, 1.28), (0.12, 0.03, 0.15), photo.plain("D8D2C2", 0.5))
        photo.stains(-2.2, 2.2, 3.295, 1.6, 2.8, n=7, strength=0.22); photo.litter((-2.1, 2.1, -1.0, 3.0), 160)
        # the accused, on its stool
        stool = L.prop("wooden_stool_01", (CAT_AT[0], CAT_AT[1], 0), rz=0.3, h=0.33)
        cat = Cat((CAT_AT[0], CAT_AT[1], L.top(stool) - 0.004), rz=0.10)
        m1 = mummy((MUM_AT[0], MUM_AT[1], 0)); s1 = son((SON_AT[0], SON_AT[1], 0), rz=-0.30)
        photo.lamp((-1.05, -1.75, 1.35), (CAT_AT[0], CAT_AT[1], 0.70), watts=2.2, col="FFD9A8", angle=38, r=0.12, hood=None)       # the cat's own light
        wl = photo.lamp((0.55, 0.7, 2.45), (0.95, 2.45, 0.75), watts=24, col="FFCB8C", angle=62, r=0.10, hood=None, beam=0.001); kit.show_between(wl, F(15))
        # ---- acting
        m1.mood("determined", 1); m1.mood("grin", F(6.3)); m1.mood("shocked", F(7.9)); m1.mood("worried", F(9.4)); m1.mood("shocked", F(10.75)); m1.mood("smug", F(20.0))
        s1.mood("worried", 1); s1.mood("shocked", F(4.6)); s1.mood("worried", F(8.6)); s1.mood("smug", F(10.35))
        m1.pose(1, F(7.0), bob=0.5, cheer=0.6); m1.pose(F(7.0), F(9.4), bob=0.3); m1.pose(F(9.4), F(10.7), bob=0.6, wave=0.35, lean=0.2); m1.pose(F(10.7), F(12.2), bob=0.15, lean=-0.1)
        m1.pose(F(19.8), FRAMES, bob=0.35)
        s1.pose(1, F(2.7), bob=0.7, lean=-0.25); s1.pose(F(2.7), F(9.4), bob=0.3, lean=0.3); s1.pose(F(9.4), F(12.2), bob=0.6, point=0.55); s1.pose(F(19.8), FRAMES, bob=0.18)
        UP_L, UP_R, FWD_L, FWD_R = (0.0, 2.72, 0.0), (0.0, -2.72, 0.0), (-1.45, 0.15, 0.62), (-1.45, -0.15, -0.62)
        arms(m1, [(0.0, UP_L, UP_R), (5.2, UP_L, UP_R), (6.2, FWD_L, FWD_R), (6.75, (-1.2, 0.1, 0.62), (-1.2, -0.1, -0.62)), (6.95, (-1.72, 0.1, 0.5), (-1.72, -0.1, -0.5)), (7.6, (-1.6, 0.1, 0.5), (-1.6, -0.1, -0.5)), (8.6, (0, 0.2, 0), (0, -0.2, 0))])
        cat.look(0, 4, 4); cat.look(2.7, 4, 4); cat.look(3.6, -10, 2); cat.look(6.6, -10, 2); cat.look(7.2, 0, 3); cat.look(8.5, 0, 3); cat.look(9.1, 14, 6)
        for t in (1.75, 7.95, 8.75):
            cat.blink(t, slow=6)
        cat.twitch(0.9, 1); cat.twitch(7.35, 0); cat.twitch(7.45, 1); cat.swish(0, 12)
        # ---- the lights: blue in one hand, red in the other, then Purple
        blue, red, purple = Orb("blue", "1E6BFF", "BFE0FF", seed=2), Orb("red", "FF1E1E", "FFC9B8", seed=3), Orb("purple", "7A12FF", "D9B0FF", k=0.8, arcs=9, seed=4)
        hand = lambda sx: Vector((MUM_AT[0] + sx * 0.715, MUM_AT[1] - 0.14, 1.36))
        meet = Vector((MUM_AT[0], MUM_AT[1] - 0.80, 0.98))
        for f in range(1, F(6.6) + 1):
            t = (f - 1) / FPS
            for o, sx, t_on in ((blue, -1, 3.35), (red, 1, 4.15)):
                grown = bit(t, t_on, t_on + 0.35); u = bit(t, 5.35, 6.30); a = u * math.pi * 1.5
                p = hand(sx).lerp(meet, u) + Vector((math.sin(a) * 0.20 * sx * (1 - u), 0, math.sin(u * math.pi) * 0.20 * sx))
                o.at(f, p, 0.135 + 0.055 * grown - 0.05 * u, (3.2 + 3.2 * grown) * (1 - 0.25 * u))
        for o in (blue, red):
            o.life(1, F(6.42))
        lens = Vector((0.12, -3.2, 1.0))
        for f in range(F(6.1), F(8.3) + 1):
            t = (f - 1) / FPS; grow_ = bit(t, 6.15, 6.75); go = max(0.0, (t - 6.93) / 0.55)
            p = meet.lerp(lens, min(go, 1.0) ** 1.4); r = 0.05 + 0.25 * grow_ + 2.6 * min(go, 1.0) ** 1.5
            purple.at(f, p, r, 13 * grow_ + 9 * min(go * 2, 1.0) * max(0.0, 1 - max(0.0, t - 7.20) / 0.65) if t < 8.25 else 0.0)
            purple.dim(f, 1 - 0.90 * min(go * 1.6, 1.0), 1 - bit(t, 7.20, 7.50))   # fades as it swallows the lens, so it stays purple, not white
            if go > 0:                                 # its light stays in the room behind the lens front
                kit.key(purple.lamp, "location", f, meet.lerp(Vector((0.35, -1.7, 1.75)), min(go, 1.0)))
        kit.show_between(purple.g, F(6.12), F(7.52)); kit.show_between(purple.lamp, F(6.12), F(8.3))
        # loose pages that the blast throws about
        rng = random.Random(12); pages = [photo.plain(c, 0.85) for c in ("E9E3D3", "DAD3C0", "CFC8B8")]
        for i in range(16):
            o = kit.plane((0, 0, 0), (0.15, 0.21), pages[i % 3]); a = Vector((rng.uniform(-0.9, 0.9), rng.uniform(1.6, 2.6), rng.uniform(0.6, 1.4)))
            v = Vector((rng.uniform(-1.3, 1.3), rng.uniform(-1.9, -0.5), rng.uniform(0.5, 1.8))); sp = Vector([rng.uniform(-6, 6) for _ in range(3)]); f0 = F(6.98); rest = None
            for k in range(0, 62, 2):
                t = k / FPS; q = a + v * (1 - math.exp(-1.9 * t)) / 1.9 * 1.6 + Vector((0.05 * math.sin(5 * t + i), 0, -0.62 * t * t * (0.7 + 0.05 * i)))
                if q.z < 0.022:
                    rest = rest or (Vector((q.x, q.y, 0.022)), sp.z * t); q = rest[0]
                kit.key(o, "location", f0 + k, q); kit.key(o, "rotation_euler", f0 + k, (0, 0, rest[1]) if rest else tuple(sp * t))
            kit.show_between(o, f0, F(12.4))
        # ---- the ending: both of them face the wall
        kit.key(stool, "location", F(15) - 1, tuple(stool.location)); kit.key(stool, "location", F(15), (0.62, 2.45, 0))
        cat.move(15.0, (0.62, 2.45,L.size("wooden_stool_01")[2] * stool.scale.z - 0.004), math.pi - 0.12)
        cat.look(15.0, 0, 6); cat.look(21.9, 0, 6); cat.look(22.7, 118, 0); cat.look(24.0, 118, 0); cat.lid(F(21.9), 0.45); cat.swish(19.8, 24.0, 0.16, 1.2); cat.twitch(21.4, 0)
        for b, x, y, rz in ((s1, 1.22, 2.35, math.pi + 0.10), (m1, -0.36, 0.95, 0.42)):
            old = tuple(b.g.location); kit.key(b.g, "location", F(15) - 1, old); kit.key(b.g, "location", F(15), (x, y, 0))
            r0 = b.g.rotation_euler.z; kit.key(b.g, "rotation_euler", F(15) - 1, (0, 0, r0)); kit.key(b.g, "rotation_euler", F(15), (0, 0, rz))
        arms(m1, [(19.7, (-1.35, 0.1, 0.55), (0, -0.55, 0)), (20.2, (-1.35, 0.1, 0.55), (0, -1.75, 0)), (22.4, (-1.35, 0.1, 0.55), (0, -1.75, 0)), (23.0, (-1.35, 0.1, 0.55), (-1.25, -0.1, -0.70)), (24.0, (-1.35, 0.1, 0.55), (-1.25, -0.1, -0.70))])
        ph = phone(m1.arms[0], (0.02, -0.10, -0.86), (math.radians(82), 0, 0.2), 2.6, glow=0.5); kit.show_between(ph, F(15))
        m1.finish(FRAMES); s1.finish(FRAMES)

# =================================================================== PLACE 2: the kirana shop, morning
if wanted("shop"):
    with D.place("shop", exposure=-0.35, bounds=((-2.6, -4.5, 0), (2.6, 2.9, 2.9))):
        photo.light("hard_street", side=-1, az=52, el=30, ground="B09A7C")
        kit.plane((0, -3.0, -0.004), (16, 8.4), L.surface("concrete_pavement", 2.4, tint="A89A86", keep=0.5, dirt=0.2))
        wall = L.surface("yellow_plaster", 2.2, tint="D8B77A", keep=0.35, dirt=0.6); inner = L.surface("painted_plaster_wall", 2.2, tint="9FB8AE", keep=0.35, dirt=0.5)
        for x in (-2.55, 2.55):
            kit.cube((x, 1.0, 1.6), (0.36, 0.34, 3.2), wall)
        kit.cube((0, 1.0, 3.0), (5.5, 0.34, 0.6), wall)
        for x in (-5.0, 5.0):
            kit.cube((x, 1.1, 1.9), (4.6, 0.2, 3.8), wall)
        kit.cube((0, 3.1, 1.4), (5.2, 0.12, 2.8), inner); kit.cube((-2.6, 2.1, 1.4), (0.1, 2.2, 2.8), inner); kit.cube((2.6, 2.1, 1.4), (0.1, 2.2, 2.8), inner)
        kit.cube((0, 2.1, 2.78), (5.2, 2.2, 0.08), inner); kit.plane((0, 2.1, 0.002), (5.2, 2.2), L.surface("old_mosaic_floor", 1.6))
        roll = L.surface("painted_metal_shutter", 1.0, tint="5E7F8C", keep=0.4); kit.cyl((0, 1.02, 2.62), 0.14, 4.7, roll, 24, (0, math.pi / 2, 0))
        stock(-2.5, 2.5, 2.86, (0.98, 1.36, 1.74, 2.12), 21)
        wood = L.surface("wood_table_worn", 1.1, tint="7C5232", keep=0.45); kit.cube((0.25, 1.05, 0.44), (3.6, 0.62, 0.88), wood); kit.cube((0.25, 1.02, 0.90), (3.74, 0.74, 0.05), L.surface("wood_table_001", 1.0, tint="8F6440", keep=0.5))
        for k in range(6):
            kit.cube((-1.25 + 0.6 * k, 0.73, 0.45), (0.05, 0.03, 0.8), wood)
        for k, (x, y, kind, s) in enumerate(((-1.38, 1.05, "jar", 1.25), (-1.18, 1.18, "jar", 1.1), (-1.20, 0.92, "jar", 0.9), (-0.98, 1.10, "jar", 1.2), (1.86, 1.12, "jar", 1.25), (2.02, 0.95, "jar", 1.0), (-0.66, 1.24, "jar", 1.1))):
            photo.vessel(kind, (x, y, 0.925), photo.steel() if k % 3 else None, s, (0, 0, k * 1.3))
        L.prop("CashRegister_01", (1.46, 1.12, 0.925), rz=-0.25, s=0.58)
        for k, (x, y, r, col) in enumerate(((-1.95, 0.28, 0.27, "B59A72"), (-1.42, 0.42, 0.24, "C9B48E"), (1.75, 0.30, 0.27, "A98E68"), (2.15, 0.02, 0.24, "C2AC86"))):       # open sacks of rice and dal
            o = kit.cyl((x, y, 0.26), r, 0.52, L.surface("hessian_230", 0.5, tint=col, coords="object", name="sack" + col), 26, bev=0.09, smooth=True); o.rotation_euler.z = k
            kit.ball((x, y, 0.50), (r * 0.86, r * 0.86, 0.075), L.surface("gravel_floor", 0.35, tint=("EDE4CE", "B5622E", "D9B24A", "6B7A3A")[k], keep=0.1, coords="object", name=f"grain{k}"), 28)
        for k, x in enumerate((-2.0, -1.68, -1.36, 1.46, 1.78, 2.10)):                              # strips of packets from the lintel
            packet_strip(x, 0.80, 2.60, 7, k)
        awning = L.surface("fabric_pattern_07", 0.8, tint="A8443A", keep=0.35); kit.plane((0, 0.42, 2.93), (5.4, 1.25), awning, rot=(0.36, 0, 0)); kit.cube((0, -0.17, 2.66), (5.4, 0.02, 0.16), awning)
        for x in (-2.6, 2.6):
            kit.cyl((x, -0.15, 1.35), 0.025, 2.7, photo.plain("6E7276", 0.5, 0.6), 12)
        L.prop("wooden_crate_01", (-0.95, -1.55, 0), rz=0.25, s=0.8); L.prop("wicker_basket_02", (0.62, -1.00, 0), rz=0.6, s=1.2)     # vegetables by the lens
        for k in range(12):
            L.prop(("yellow_onion", "food_lime_01", "sweet_potato")[k % 3], (-1.16 + 0.085 * (k % 6), -1.60 + 0.11 * (k // 6), 0.17 + 0.03 * (k % 2)), rz=k * 1.3)
        for k in range(8):
            L.prop("food_pomegranate_01" if k % 2 else "lemon", (0.55 + 0.07 * (k % 3), -1.06 + 0.07 * (k // 3), 0.17 + 0.05 * (k // 5)), rz=k)
        L.prop("plastic_crate_02", (-2.25, -0.55, 0), rz=0.4); L.prop("bananas", (-2.25, -0.55, 0.30), rz=1.0, s=0.8); L.prop("wooden_crate_01", (2.15, -0.75, 0), rz=-0.3); L.prop("small_lpg_tank", (2.5, 0.42, 0), h=0.6)
        for k in range(9):
            L.prop("yellow_onion", (2.0 + 0.12 * (k % 4), -0.85 + 0.10 * (k // 4), 0.30 + 0.04 * (k % 2)), rz=k * 1.1)
        photo.bulb((0.35, 1.9, 2.30), watts=2.0, cord=0.4); photo.cable([(-2.5, 1.2, 2.72), (0, 1.25, 2.66), (2.5, 1.2, 2.74)], 0.007, sag=0.05)
        photo.stains(-2.4, 2.4, 0.825, 2.75, 3.3, n=6, strength=0.3); photo.litter((-3, 3, -3, 0.7), 260, kind="street")
        photo.air((0, 0.3, 1.5), (5.2, 6.0, 2.9), 0.012, motes=200)
        c2 = Cat((0.92, 0.90, 0.925), rz=0.20, s=1.6); c2.lid(1, 0.05); c2.look(11.7, -8, 0); c2.look(12.2, -34, -4, 6); c2.look(14.0, -34, -4, 6); c2.twitch(12.1, 0); c2.twitch(12.75, 0); c2.twitch(13.35, 1); c2.swish(11.7, 14.3)
        k2 = Buddy(loc=(0.30, 1.72, 0.30), metal="silver", scale=0.54, seed=5, rz=-0.1); kit.cube((0.30, 1.72, 0.15), (0.9, 0.6, 0.30), wood)
        k2.mood("bored", 1); k2.mood("shocked", F(12.65)); k2.pose(F(11.6), F(14.4), bob=0.5)
        m2 = mummy((-0.62, -0.10, 0), rz=0.42); m2.mood("grin", 1); m2.pose(F(11.6), F(14.4), bob=1.3, lean=0.1)
        arms(m2, [(11.6, (-1.3, 0.1, 0.5), (0, -1.9, 0)), (12.05, (-1.3, 0.1, 0.5), (0, -2.5, 0)), (12.35, (-1.3, 0.1, 0.5), (0, -1.8, 0)), (12.7, (-1.3, 0.1, 0.5), (0, -2.6, 0)), (12.95, (-1.3, 0.1, 0.5), (0, -1.8, 0)), (13.3, (-1.3, 0.1, 0.5), (0, -2.75, 0)), (14.4, (-1.3, 0.1, 0.5), (0, -2.5, 0))])
        phone(m2.arms[0], (0.02, -0.10, -0.86), (math.radians(82), 0, 0.2), 2.6, glow=0.35)
        m2.finish(FRAMES); k2.finish(FRAMES)

# =================================================================== PLACE 3: the barber's, next door, noon
if wanted("barber"):
    with D.place("barber", exposure=2.7, bounds=((-1.95, -2.6, 0), (1.95, 2.7, 2.7))):
        photo.room(4.1, 2.9, 2.8, back=2.8, wall=("painted_plaster_wall", "C9D8D2"), dado=("red_plaster_weathered", "8C3A34"), dado_h=0.95, floor=("checkered_pavement_tiles", None), floor_size=1.5, polish=0.15,
                   windows=((1, 1.0, 1.55, 1.3, 1.35), (-1, -1.45, 1.15, 1.2, 2.2)), bars="cross")
        photo.light("window_shafts", side=1, az=74, el=36, sky=1.3)
        photo.air((0, 0.1, 1.4), (3.9, 5.4, 2.7), 0.034, motes=420)
        frame = L.surface("dark_wood", 0.8); mir = photo.plain("DDE4E4", 0.03, 1.0, name="mirror"); mir["rxt_up"] = 1
        kit.cube((-0.15, 2.86, 1.62), (1.9, 0.05, 1.10), frame, bev=0.02); kit.plane((-0.15, 2.832, 1.62), (1.76, 0.96), mir, rot=(math.pi / 2, 0, 0))
        top = L.surface("marble_01", 1.0); kit.cube((-0.15, 2.66, 0.94), (2.3, 0.42, 0.05), top); kit.cube((-0.15, 2.70, 0.70), (2.2, 0.32, 0.42), L.surface("wood_peeling_paint_weathered", 1.0, tint="3F6E72", keep=0.4))
        rng = random.Random(8); glass = [photo.plain(c, 0.12, name="lotion" + c) for c in ("2F6E8E", "8E3B2F", "3E7A4A", "D8D2C4", "5B4A7A", "B8763A")]
        for k in range(15):
            photo.vessel("bottle" if k % 3 else "jar", (-1.2 + 0.145 * k + rng.uniform(-.03, .03), 2.64 + rng.uniform(-.10, .10), 0.966), glass[k % 6], rng.uniform(0.6, 0.95), (0, 0, k))
        L.prop("alarm_clock_01", (0.88, 2.58, 0.966), rz=-0.3); L.prop("wall_clock", (1.45, 2.87, 2.10)); L.prop("fancy_picture_frame_02", (-1.55, 2.86, 1.52), h=0.62); L.prop("hanging_picture_frame_03", (1.45, 2.87, 1.35), h=0.5)
        chair = L.prop("BarberShopChair_01", (0.72, 1.45, 0), rz=0.10, s=0.98)
        L.prop("drawer_cabinet", (-1.72, 1.85, 0), rz=math.pi / 2, s=0.62); L.prop("metal_stool_01", (-1.45, 0.75, 0), s=0.62); L.prop("potted_plant_02", (1.65, 2.35, 0), h=0.8); L.prop("metal_trash_can", (1.6, 0.35, 0), s=0.5)
        kit.cyl((-1.93, 1.0, 1.62), 0.012, 0.9, photo.steel(), 10, (math.pi / 2, 0, 0))
        for k, c in enumerate(("E8E2D4", "7FA0B8", "C98A8A")):
            t = photo.cloth("towel", (-1.90, 0.72 + 0.29 * k, 1.62), "waffle_pique_cotton", c, rz=math.pi / 2, s=0.62)
        photo.cable([(-0.15, 2.88, 2.75), (0.9, 2.88, 2.45), (1.45, 2.88, 2.25)], 0.006, sag=0.04); photo.bulb((-0.15, 2.60, 2.36), watts=1.2, cord=0.3)
        photo.stains(-2, 2, 2.895, 1.8, 2.75, n=6, strength=0.25)
        photo.litter((-1.0, 1.4, 0.2, 2.0), 260, seed=6)
        hr = np.random.default_rng(3); snip = np.stack([hr.normal(0.5, 0.42, 420), hr.normal(0.75, 0.30, 420), np.full(420, 0.005)], 1)
        photo._chips(snip.astype(np.float32), 0.010, photo.plain("3A2A1E", 0.8), hr, "snips", aspect=0.25)              # cut hair on the floor
        L.prop("wooden_stool_01", (-0.72, -0.95, 0), rz=0.5, h=0.40); photo.vessel("bottle", (-0.66, -0.98, 0.40), glass[0], 0.8); photo.cloth("heap", (-0.80, -0.90, 0.40), "waffle_pique_cotton", "C98A8A", s=0.22)
        L.prop("potted_plant_01", (0.50, -1.00, 0), h=0.72, rz=1.1); L.prop("wooden_broom", (1.72, 1.55, 0), rz=1.4)
        cu = Buddy(loc=(0.70, 1.18, 0.34), scale=0.42, seed=12, rz=0.05)
        cape = L.surface("rough_linen", 0.5, tint="DDE6EA", keep=0.1, sheen=0.3, coords="object", name="cape")
        vs, fs, n = [], [], 60
        for j in range(12):                              # the barber's cape, tucked in under his chin
            v = j / 11; z = -0.62 - 0.55 * v
            for i in range(n):
                a = 2 * math.pi * i / n; r = 0.74 + 0.40 * v ** 0.8 + 0.05 * v * math.sin(a * 9 + 1) + 0.03 * v * math.sin(a * 5)
                vs.append((r * math.cos(a), r * math.sin(a) * (0.62 + 0.25 * v), z))
            if j:
                fs += [((j - 1) * n + i, (j - 1) * n + (i + 1) % n, j * n + (i + 1) % n, j * n + i) for i in range(n)]
        me = bpy.data.meshes.new("cape"); me.from_pydata(vs, [], fs); me.shade_smooth(); me.materials.append(cape); co = bpy.data.objects.new("cape", me); bpy.context.scene.collection.objects.link(co); co.parent = cu.root
        co.modifiers.new("t", "SOLIDIFY").thickness = 0.02
        cu.mood("sleepy", 1); cu.mood("shocked", F(15.2)); cu.pose(F(13.6), F(17.2), bob=0.25)
        ba = Buddy(loc=(-0.58, 0.92, 0), metal="silver", scale=0.54, shades=True, seed=21, rz=0.16); ba.shades_on(1)
        ba.mood("smug", 1); ba.pose(F(13.6), F(17.2), bob=0.7, lean=0.15)
        arms(ba, [(13.6, (0, 0.3, 0), (0, -1.4, 0)), (14.1, (0, 0.3, 0), (0, -1.4, 0)), (14.4, (0, 0.3, 0), (0, -2.45, 0)), (15.6, (0, 0.3, 0), (0, -2.3, 0)), (15.9, (0, 0.3, 0), (0, -2.5, 0)), (17.2, (0, 0.3, 0), (0, -2.4, 0))])
        st = photo.plain("DCE1E6", 0.22, 0.25, name="scissor_steel"); st["rxt_up"] = 1; sc = kit.empty((0, 0, 0), "scissors"); sc.parent = ba.arms[1]; sc.location = (0, -0.10, -0.80)
        for sx in (-1, 1):                                # scissors that snip while he talks
            q = kit.empty((0, 0, 0), "blade"); q.parent = sc
            for f in range(F(13.6), F(17.2), 4):
                kit.key(q, "rotation_euler", f, (0, sx * (0.10 + 0.20 * ((f // 4) % 2)), 0))
            for o in (kit.cube((0, 0, 0), (0.045, 0.012, 0.42), st), ):
                o.parent = q; o.location = (0, 0, -0.21)
            bpy.ops.mesh.primitive_torus_add(major_radius=0.07, minor_radius=0.016, major_segments=24, minor_segments=8, rotation=(math.pi / 2, 0, 0)); t = bpy.context.object; t.data.materials.append(photo.plain("1B1B1E", 0.4)); t.parent = q; t.location = (-sx * 0.05, 0, 0.09)
        t = photo.cloth("towel", (0, 0, 0), "waffle_pique_cotton", "E8E2D4", s=0.8); t.parent = ba.root; t.location = (-0.78, 0.0, 0.80); t.rotation_euler = (0, -0.7, 0)
        cu.finish(FRAMES); ba.finish(FRAMES)

# =================================================================== PLACE 4: the terrace, night
if wanted("terrace"):
    with D.place("terrace", exposure=2.7):
        photo.light("night_lamps", sky=2.2, haze=0.004)
        kit.plane((0, 3, -0.004), (14, 14), L.surface("concrete_tiles_02", 2.4, tint="8C7A6C", keep=0.5, dirt=0.3, wet=0.15))
        par = L.surface("worn_plaster_wall", 2.2, tint="B79C82", keep=0.35, dirt=0.7)
        kit.cube((0, 3.3, 0.48), (12, 0.2, 0.96), par); kit.cube((0, 3.3, 0.99), (12.1, 0.3, 0.07), L.surface("rough_concrete", 1.2, tint="9A9084")); kit.cube((-3.4, 1.0, 0.48), (0.2, 6, 0.96), par); kit.cube((3.6, 1.0, 0.48), (0.2, 6, 0.96), par)
        for k, (x, y, b, fl, rz, tint) in enumerate(((-11.5, 13, 3, 3, 0.12, "B58A6A"), (-2.5, 17, 3, 4, 0, "8F9AA0"), (6.2, 14, 3, 3, -0.15, "B9A27C"), (-7, 26, 4, 6, 0, "9C8478"), (5, 28, 4, 6, 0, "7F8790"))):
            L.building(x, y, -7.0, b, fl, rz, tint, lit=(0.55, 0.22, 0.55, 0.55, 0.55)[k], ground="windows", seed=k + 5, clutter=0.6)
        dress.backdrop(42, 90, "city", z0=-9, rows=3, night=True, seed=9)
        tank = L.surface("plywood", 1.0, tint="1C1D20", keep=0.1, coords="object", name="tank"); kit.cyl((2.35, 2.45, 1.10), 0.55, 1.15, tank, 40, bev=0.05, smooth=True); kit.cyl((2.35, 2.45, 1.72), 0.24, 0.10, tank, 30, bev=0.02)
        for z in (0.75, 1.05, 1.35):
            bpy.ops.mesh.primitive_torus_add(major_radius=0.555, minor_radius=0.022, major_segments=48, minor_segments=8, location=(2.35, 2.45, z)); bpy.context.object.data.materials.append(tank)
        brick = L.surface("red_brick_03", 0.9, dirt=0.3)
        for x in (1.95, 2.75):
            kit.cube((x, 2.45, 0.26), (0.24, 0.9, 0.52), brick)
        photo.cable([(2.35, 2.0, 0.6), (2.0, 2.9, 0.4), (0.5, 3.15, 0.15), (-3.2, 3.15, 0.12)], 0.022, col="6E7276", sag=0)
        photo.cable([(-3.3, 2.75, 2.12), (3.4, 2.7, 2.25)], 0.007, col="9A938A", sag=0.10)
        for x, kind, c, s in ((-2.35, "rough_linen", "7E3440", 0.72), (-1.45, "fabric_pattern_07", "3F6C86", 0.62), (1.25, "rough_linen", "D9CDB4", 0.60)):
            photo.cloth("line", (x, 2.74, 2.07 + 0.03 * abs(x)), kind, c, s=s)
        for k, x in enumerate((-2.7, -1.6, -0.5, 0.6, 1.7, 2.8)):                         # bulbs on a wire
            photo.bulb((x, 1.95 + 0.2 * (k % 2), 2.38 - 0.10 * math.cos(x)), watts=6.0, r=0.032, cord=0.10)
        photo.cable([(-3.4, 2.05, 2.62), (0, 2.05, 2.40), (3.5, 2.05, 2.62)], 0.006, sag=0.02)
        for mid, x, y, h, rz in (("potted_plant_01", -1.95, 2.55, 1.15, 0.5), ("potted_plant_02", -2.65, 1.7, 0.8, 1.2), ("planter_pot_clay", -1.45, 2.85, 0.24, 0), ("potted_plant_02", 1.45, 2.80, 0.7, 2.0), ("plastic_monobloc_chair_01", -2.35, 0.55, 0.85, 0.9), ("wooden_bucket_01", 1.45, 1.75, 0.42, 0.4), ("plastic_crate_01", 2.15, 0.95, 0.3, 0.3), ("planter_box_02", 0.35, 2.95, 0.42, 0)):
            L.prop(mid, (x, y, 0), rz=rz, h=h)
        photo.stains(-6, 6, 3.195, 0.4, 0.95, n=12, strength=0.4); photo.litter((-3, 3.2, -1.5, 3), 420, kind="garden")
        photo.air((0, 1.0, 1.4), (6.6, 6.0, 3.0), 0.016, col="FFE3C4", motes=60)
        drum = L.prop("Barrel_01", (-0.92, 1.12, 0), rz=0.7, h=0.84); L.prop("wooden_crate_02", (0.80, 1.35, 0), rz=0.1, h=0.52)
        c4 = Cat((-0.90, 1.04, L.top(drum) - 0.004), rz=0.22); c4.lid(1, 0.35); c4.lid(F(18.3), 0.35); c4.lid(F(18.55), 0.0); c4.look(16.4, 0, 4); c4.look(18.3, 0, 4); c4.look(18.75, 34, 22, 8); c4.look(20.4, 34, 22, 8); c4.swish(16.4, 20.4); c4.twitch(18.6, 1)
        kit.key(c4.g, "rotation_euler", F(18.25), (0, 0, 0.22)); kit.key(c4.g, "rotation_euler", F(18.7), (0.16, 0.10, 0.34))
        m4 = mummy((0.0, 0.62, 0), rz=0.0); m4.mood("smug", 1); m4.mood("shocked", F(19.3)); m4.pose(F(16.4), F(20.4), bob=0.3)
        HOLD, TAP, LIFT = (-1.30, 0.1, 0.62), (-1.10, -0.1, -1.28), (-0.98, -0.1, -0.86)
        arms(m4, [(16.4, HOLD, LIFT), (17.0, HOLD, TAP), (17.2, HOLD, LIFT), (17.4, HOLD, TAP), (17.6, HOLD, LIFT), (17.8, HOLD, TAP), (18.0, HOLD, LIFT), (20.4, HOLD, LIFT)])
        s4 = son((1.62, 1.05, 0), rz=-0.30); s4.mood("happy", 1); s4.mood("grin", F(18.5)); s4.pose(F(16.4), F(17.6), bob=0.5); s4.pose(F(17.6), F(18.5), walk=0.6); s4.pose(F(18.5), F(20.4), bob=0.35, lean=-0.55)
        for t, q in ((16.4, (1.62, 1.05, 0)), (17.6, (1.62, 1.05, 0)), (18.15, (1.20, 1.15, 0)), (18.3, (1.00, 1.20, 0.60)), (18.42, (0.82, 1.22, 0.62)), (18.5, (0.76, 1.22, 0.50)), (18.62, (0.74, 1.22, 0.525))):
            kit.key(s4.g, "location", F(t), q)                                   # up on the crate for a better look
        phone(m4.arms[0], (0.02, -0.10, -0.86), (math.radians(82), 0, 0.2), 2.9, glow=0.42)
        photo.lamp((-0.30, -0.75, 0.70), (-0.04, 0.62, 1.0), watts=0.8, col="C4B0FF", angle=80, r=0.16, hood=None)
        photo.lamp((0.9, -1.7, 2.4), (0.0, 0.62, 0.95), watts=14, col="FFD2A0", angle=46, r=0.20, hood=None)               # a doorway behind us, warm on her face
        photo.lamp((-1.9, -0.5, 2.0), (-0.90, 1.04, 1.10), watts=5, col="FFC98A", angle=40, r=0.12, hood=None)
        photo.lamp((1.9, -0.6, 2.1), (0.95, 1.2, 1.05), watts=5, col="FFC98A", angle=48, r=0.12, hood=None)
        m4.finish(FRAMES); s4.finish(FRAMES)

# =================================================================== the shots
SHOTS = [
    (0.0, 2.8, "home", "m1", dict(size="medium", angle="low", move="dolly_in", amount=0.35, open="snap", lens=25, pos=(0.05, -2.20, 0.74), look=(0.05, 0.6, 1.14), focus="cat", note="hook: the cat, unbothered; Mummy's two lights behind it")),
    (2.8, 5.1, "home", "m1", dict(size="close", angle="low", move="dolly_in", amount=0.5, lens=32, pos=(0.02, -1.30, 0.70), look=(0.06, 1.1, 1.22), note="blue, then red")),
    (5.1, 7.0, "home", "m1", dict(size="full", angle="eye", move="arc_left", amount=0.6, lens=24, pos=(1.62, -1.75, 1.05), look=(-0.02, 0.45, 1.06), note="the lights merge: Purple, aimed at the cat")),
    (7.0, 9.4, "home", "cat", dict(size="close", angle="eye", move="static", lens=34, pos=(-0.18, -1.92, 0.74), look=(-0.20, -0.45, 0.86), note="Purple passes; the cat blinks")),
    (9.4, 12.0, "home", "m1", dict(size="medium", angle="high", move="truck_right", amount=0.4, lens=27, pos=(0.55, -1.75, 1.85), look=(0.36, 0.85, 1.06), note="who told the cat?")),
    (12.0, 14.0, "shop", "m2", dict(size="wide", angle="eye", move="dolly_in", amount=0.45, lens=27, into="blend", pos=(-0.02, -3.10, 1.18), look=(-0.06, 0.7, 1.40), note="re-hook: she shouts it across the counter")),
    (14.0, 16.8, "barber", "ba", dict(size="medium", angle="eye", move="truck_left", amount=0.4, lens=27, into="blend", pos=(0.05, -2.40, 1.06), look=(0.06, 1.1, 1.24), note="next door, the barber finishes the PIN")),
    (16.8, 18.4, "terrace", "m4", dict(size="wide", angle="eye", move="crane_down", amount=0.35, lens=26, into="defocus", pos=(0.12, -2.75, 1.30), look=(0.10, 0.9, 1.34), note="a new PIN, in private")),
    (18.4, 20.1, "terrace", "m4", dict(size="close", angle="high", move="dolly_in", amount=0.4, lens=30, pos=(0.06, -1.95, 1.95), look=(0.05, 0.85, 1.20), note="two heads lean in")),
    (20.1, DUR, "home", "m1", dict(size="medium", angle="eye", move="pedestal_down", amount=0.35, lens=26, into="blend", pos=(0.12, -2.05, 1.12), look=(0.15, 1.5, 1.22), note="both of them face the wall; the cat looks back")),
]
for t0, t1, place, subj, kw in SHOTS:
    if place not in D.places:
        continue
    kw = dict(kw)
    if "focus" in kw:
        kw["focus"] = cat.g
    D.shot(t0, t1, place, cat.g if subj == "cat" else globals()[subj], **kw)
if ONLY is None:
    D.finish()
else:                                                      # a partial preview: only the frames of these places are meant
    D.shots[0].t0 = 0.0
    for a, b in zip(D.shots, D.shots[1:]):
        a.t1 = b.t0
    D.shots[-1].t1 = DUR
    os.environ["RXT_SETCHECK"] = "0"
    D.finish()

# =================================================================== text
ov = Overlay(S)
ov.text("Mummy, the cat", "line", 1, F(2.8), y=0.15, maxw=0.84)
ov.text("knows your", "line", F(0.6), F(2.8), y=0.232, maxw=0.84, pop="slam")
ov.text("UPI PIN.", "line", F(1.5), F(2.8), y=0.314, hi="UPI PIN.", maxw=0.84, pop="slam")
ov.text("Take the amplified", "line", F(2.85), F(5.05), y=0.15, hi="amplified", maxw=0.84)
ov.text("and the reversal...", "line", F(3.95), F(5.05), y=0.232, hi="reversal", maxw=0.84)
ov.text("Imaginary technique:", "line", F(5.15), F(7.0), y=0.15, maxw=0.84)
ov.text("Purple.", "hero", F(6.3), F(7.3), y=0.25, color="C08BFF", maxw=0.8, pop="slam")
ov.text("The cat", "line", F(8.05), F(9.4), y=0.15, maxw=0.84)
ov.text("did not care.", "line", F(8.05), F(9.4), y=0.232, hi="not", maxw=0.84)
ov.text("Who told the cat?", "line", F(9.45), F(11.85), y=0.15, maxw=0.84)
ov.text("You did.", "line", F(10.45), F(11.85), y=0.232, hi="You", maxw=0.84, pop="slam")
ov.text("At the shop.", "line", F(11.05), F(11.85), y=0.314, maxw=0.84)
ov.text("Four!", "line", F(12.1), F(14.0), y=0.14, x=-0.25, color="gold", pop="slam", maxw=0.5)
ov.text("Two!", "line", F(12.7), F(14.0), y=0.19, x=0.22, color="gold", pop="slam", maxw=0.5)
ov.text("Seven!", "hero", F(13.3), F(14.0), y=0.29, color="gold", pop="slam", maxw=0.8)
ov.text("And nine,", "line", F(14.15), F(16.7), y=0.15, hi="nine,", maxw=0.84, pop="slam")
ov.text("said the barber.", "line", F(14.75), F(16.7), y=0.232, maxw=0.84)
ov.text("Next door.", "line", F(15.75), F(16.7), y=0.314, maxw=0.84)
ov.text("So Mummy set", "line", F(17.0), F(18.4), y=0.15, maxw=0.84)
ov.text("a new PIN.", "line", F(17.0), F(18.4), y=0.232, hi="new PIN.", maxw=0.84)
ov.text("But two heads", "line", F(18.45), F(20.05), y=0.15, hi="two heads", maxw=0.84)
ov.text("leaned in.", "line", F(18.45), F(20.05), y=0.232, maxw=0.84)
ov.text("Face the wall.", "line", F(20.25), None, y=0.15, hi="wall.", maxw=0.84)
ov.text("Both of you.", "line", F(21.05), None, y=0.232, maxw=0.84, pop="slam")

render.run(S, ov, render.cli())
