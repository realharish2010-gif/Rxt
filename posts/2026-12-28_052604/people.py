"""The two people in the photo: film-quality animated characters, built from numbers for one frozen pose each.
They face -y (the camera). x+ is the viewer's right. Everything is seeded, so every machine builds the same."""
import math
import os
import tempfile

import bpy
import bmesh
import numpy as np
from mathutils import Vector, Matrix, noise
from mathutils.bvhtree import BVHTree

V = Vector
HERE = os.path.dirname(os.path.abspath(__file__))


# ------------------------------------------------------------------ materials
def lin(h):
    def f(c):
        c = int(h[c:c + 2], 16) / 255
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    return (f(0), f(2), f(4), 1.0)


def pbr(name, col, rough=0.5, metal=0.0, sheen=0.0, coat=0.0, sss=0.0, sss_scale=0.012, alpha=1.0, emit=0.0,
        spec=0.5, attr=None, bump=0.0, bump_scale=300.0, sheen_col=None):
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    I = b.inputs
    I["Base Color"].default_value = lin(col); I["Roughness"].default_value = rough; I["Metallic"].default_value = metal
    I["Specular IOR Level"].default_value = spec
    if sheen:
        I["Sheen Weight"].default_value = sheen; I["Sheen Roughness"].default_value = 0.35
        I["Sheen Tint"].default_value = lin(sheen_col or col)
    if coat:
        I["Coat Weight"].default_value = coat; I["Coat Roughness"].default_value = 0.2
    if sss:
        I["Subsurface Weight"].default_value = sss; I["Subsurface Scale"].default_value = sss_scale
        I["Subsurface Radius"].default_value = (1.0, 0.45, 0.22)
    if alpha < 1:
        I["Alpha"].default_value = alpha
    if emit:
        I["Emission Color"].default_value = lin(col); I["Emission Strength"].default_value = emit
    if attr:
        a = nt.nodes.new("ShaderNodeAttribute"); a.attribute_name = attr
        nt.links.new(a.outputs["Color"], I["Base Color"])
    if bump:
        tc = nt.nodes.new("ShaderNodeTexCoord"); n = nt.nodes.new("ShaderNodeTexNoise")
        n.inputs["Scale"].default_value = bump_scale; n.inputs["Detail"].default_value = 2.0
        nt.links.new(tc.outputs["Object"], n.inputs["Vector"])
        bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = bump; bp.inputs["Distance"].default_value = 0.002
        nt.links.new(n.outputs["Fac"], bp.inputs["Height"]); nt.links.new(bp.outputs["Normal"], I["Normal"])
    return m


def gold(name="m_gold_zari", col="F2B846", rough=0.28, bump=0.0):
    return pbr(name, col, rough=rough, metal=1.0, bump=bump, bump_scale=260)


# ------------------------------------------------------------------ geometry
def link(o, parent=None):
    bpy.context.scene.collection.objects.link(o)
    if parent is not None:
        o.parent = parent
    return o


def mesh(name, verts, faces, m, smooth=True, parent=None, subsurf=0, uvs=None):
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(v) for v in verts], [], faces); me.update()
    for p in me.polygons:
        p.use_smooth = smooth
    me.materials.append(m)
    if uvs:
        lay = me.uv_layers.new(name="UVMap")
        for p in me.polygons:
            for li in p.loop_indices:
                lay.data[li].uv = uvs[me.loops[li].vertex_index]
    o = link(bpy.data.objects.new(name, me), parent)
    if subsurf:
        md = o.modifiers.new("s", "SUBSURF"); md.levels = subsurf; md.render_levels = subsurf
    return o


def spline(pts, n):
    """n+1 points along a Catmull-Rom curve through pts."""
    P = [V(p) for p in pts]
    P = [P[0] * 2 - P[1]] + P + [P[-1] * 2 - P[-2]]
    segs = len(P) - 3
    out = []
    for i in range(n + 1):
        t = i / n * segs
        k = min(int(t), segs - 1); u = t - k
        a, b, c, d = P[k], P[k + 1], P[k + 2], P[k + 3]
        out.append(0.5 * ((2 * b) + (-a + c) * u + (2 * a - 5 * b + 4 * c - d) * u * u + (-a + 3 * b - 3 * c + d) * u ** 3))
    return out


def interp(vals, u):
    if not isinstance(vals, (list, tuple)):
        return vals
    t = u * (len(vals) - 1); k = min(int(t), len(vals) - 2); f = t - k
    return vals[k] + (vals[k + 1] - vals[k]) * f


def tube(pts, radii, m, sides=12, samples=24, flat=1.0, name="tube", parent=None, up=None, caps=True):
    """A swept round (or flattened) form along a curve. radii: one number or a list spread along it.
    up: the direction the flat side faces."""
    path = spline(pts, samples)
    T = [(path[min(i + 1, samples)] - path[max(i - 1, 0)]).normalized() for i in range(samples + 1)]
    ref = V(up) if up else V((0, -1, 0))
    N = []
    for i, t in enumerate(T):
        n = ref - t * ref.dot(t)
        if n.length < 1e-4:
            n = V((1, 0, 0)) - t * t.x
        N.append(n.normalized())
        ref = N[-1]
    verts, faces = [], []
    for i in range(samples + 1):
        r = interp(radii, i / samples); b = T[i].cross(N[i]).normalized()
        for j in range(sides):
            a = math.tau * j / sides
            verts.append(path[i] + b * (math.cos(a) * r) + N[i] * (math.sin(a) * r * flat))
    for i in range(samples):
        for j in range(sides):
            a, b_ = i * sides + j, i * sides + (j + 1) % sides
            faces.append((a, b_, b_ + sides, a + sides))
    if caps:
        for end, i, sgn in ((0, 0, -1), (1, samples, 1)):
            r = interp(radii, float(end))
            tip = len(verts); verts.append(path[i] + T[i] * sgn * r * 0.7)
            base = i * sides
            for j in range(sides):
                f = (base + j, base + (j + 1) % sides, tip)
                faces.append(f if sgn > 0 else f[::-1])
    return mesh(name, verts, faces, m, parent=parent)


def ball(c, r, m, parent=None, scale=(1, 1, 1), sub=3, name="ball"):
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=r)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    for p in me.polygons:
        p.use_smooth = True
    me.materials.append(m)
    o = link(bpy.data.objects.new(name, me), parent); o.location = c; o.scale = scale
    return o


def loft(rings, m, closed=True, name="loft", parent=None, cap_top=False, cap_bot=False, subsurf=0):
    n = len(rings[0]); verts = [v for r in rings for v in r]; faces = []
    for i in range(len(rings) - 1):
        for j in range(n if closed else n - 1):
            a, b = i * n + j, i * n + (j + 1) % n
            faces.append((a, b, b + n, a + n))
    if cap_bot:
        faces.append(tuple(range(n))[::-1])
    if cap_top:
        faces.append(tuple(range((len(rings) - 1) * n, len(rings) * n)))
    return mesh(name, verts, faces, m, parent=parent, subsurf=subsurf)


def torus(c, R, r, m, axis=(0, 0, 1), parent=None, seg=36, sides=8, name="torus"):
    ax = V(axis).normalized(); a = ax.orthogonal().normalized(); b = ax.cross(a)
    verts, faces = [], []
    for i in range(seg):
        t = math.tau * i / seg; d = a * math.cos(t) + b * math.sin(t)
        for j in range(sides):
            s = math.tau * j / sides
            verts.append(V(c) + d * (R + r * math.cos(s)) + ax * (r * math.sin(s)))
    for i in range(seg):
        for j in range(sides):
            p, q = i * sides + j, i * sides + (j + 1) % sides
            k = (i + 1) % seg * sides
            faces.append((p, k + j, k + (j + 1) % sides, q))
    return mesh(name, verts, faces, m, parent=parent)


# ------------------------------------------------------------------ the head
class Head:
    def __init__(self, name, W, D, H, skin, lipcol, jaw=0.27, cheek=0.030, nose=1.0, blush=0.45, shadow="B5645A"):
        self.W, self.D, self.H, self.name = W, D, H, name
        self.jaw, self.cheek, self.nose = jaw, cheek, nose
        self.lipcol = lipcol
        self.g = link(bpy.data.objects.new(f"{name}_headpivot", None))
        bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=6, radius=1.0)
        cols = []
        base, rose, shade = np.array(lin(skin)[:3]), np.array(lin("D9605A")[:3]), np.array(lin(shadow)[:3])
        for v in bm.verts:
            d = v.co.normalized()
            p = self.shape(d)
            u, w, fr = d.x, d.z, max(0.0, -d.y)
            g = lambda cu, cw, su, sw: math.exp(-(((abs(u) - cu) / su) ** 2 + ((w - cw) / sw) ** 2)) * fr
            c = base * 1.0
            k = blush * g(0.52, -0.27, 0.2, 0.16) + 0.22 * blush * g(0.0, -0.27, 0.11, 0.08)
            c = c * (1 - k) + rose * k
            k = 0.35 * g(0.37, 0.07, 0.19, 0.09)                                    # soft shade on the lids
            c = c * (1 - k) + shade * k
            cols.append((*c, 1.0))
            v.co = p
        bm.verts.ensure_lookup_table()
        me = bpy.data.meshes.new(f"{name}_head"); bm.to_mesh(me); bm.free()
        for p in me.polygons:
            p.use_smooth = True
        att = me.color_attributes.new("tone", "FLOAT_COLOR", "POINT")
        for i, c in enumerate(cols):
            att.data[i].color = c
        me.materials.append(pbr(f"face_skin_{name}", skin, rough=0.46, sss=0.35, sss_scale=0.014, attr="tone", spec=0.35))
        self.o = link(bpy.data.objects.new(f"{name}_head", me), self.g)
        self.tree = BVHTree.FromPolygons([v.co for v in me.vertices], [p.vertices[:] for p in me.polygons])
        self.skin = pbr(f"face_skinflat_{name}", skin, rough=0.46, sss=0.35, sss_scale=0.014, spec=0.35)
        self.lidskin = pbr(f"face_lid_{name}", _mix_hex(skin, shadow, 0.22), rough=0.42, sss=0.3, spec=0.35)

    def shape(self, d):
        W, D, H = self.W, self.D, self.H
        x, y, z = d.x * W / 2, d.y * D / 2, d.z * H / 2
        u, w = d.x, d.z
        fr = max(0.0, -d.y)
        fr = fr * fr * (3 - 2 * fr)
        if w < 0:
            t = -w
            x *= 1 - self.jaw * t ** 2.0
            if d.y > 0:
                y *= 1 - 0.45 * t ** 1.3
        g = lambda cu, cw, su, sw: math.exp(-(((abs(u) - cu) / su) ** 2 + ((w - cw) / sw) ** 2)) * fr
        k = g(0.55, -0.34, 0.27, 0.24) * self.cheek * H
        x += math.copysign(k * 0.55, u); y -= k * 0.7
        y -= g(0.0, -0.80, 0.22, 0.14) * 0.030 * H
        y += g(0.37, -0.02, 0.19, 0.14) * 0.060 * H                                  # eye sockets
        y -= g(0.34, 0.20, 0.32, 0.085) * 0.012 * H
        y -= math.exp(-((u / 0.075) ** 2)) * fr * max(0.0, 1 - ((w + 0.12) / 0.2) ** 2) * 0.034 * H * self.nose
        y -= g(0.0, -0.265, 0.10, 0.075) * 0.070 * H * self.nose                      # nose tip
        y -= g(0.11, -0.285, 0.055, 0.052) * 0.022 * H * self.nose
        y -= g(0.0, -0.50, 0.30, 0.13) * 0.014 * H
        return V((x, y, z))

    def sy(self, x, z, off=0.0):
        """The face's surface (y) at x, z."""
        hit = self.tree.ray_cast(V((x, -1.0, z)), V((0, 1, 0)))
        return (hit[0].y if hit[0] is not None else 0.0) - off

    def on(self, x, z, off=0.0015):
        return V((x, self.sy(x, z, off), z))

    # -------------------------------------------------- eyes
    def eye(self, s, x=0.052, z=-0.006, r=0.033, lid=26, low=-40, gaze=(0, -1, 0), iris="4A2510", lash=1.0, tilt=4):
        """s: -1 the viewer's left, +1 the right. lid: how high the upper lid stands (degrees above the middle)."""
        c = V((s * x, self.sy(s * x, z) + r * 0.62, z))
        white = pbr("face_eyewhite", "F1ECE6", rough=0.2, sss=0.2, spec=0.4)
        ball(c, r, white, self.g, sub=4, name="eye")
        g = V(gaze).normalized()
        a = g.orthogonal().normalized(); b = g.cross(a)

        def cap(ang, rad, m, rings=8, seg=40):
            rr = [[c + (g * math.cos(ang * i / rings) + (a * math.cos(t) + b * math.sin(t)) * math.sin(ang * i / rings)) * rad
                   for t in (math.tau * j / seg for j in range(seg))] for i in range(1, rings + 1)]
            o = loft(rr, m, parent=self.g, name="iris")
            me = o.data
            return o, rr

        def disc(ang, rad, m):
            cap(ang, rad, m)
            seg = 40
            inner = [c + (g * math.cos(ang / 8) + (a * math.cos(t) + b * math.sin(t)) * math.sin(ang / 8)) * rad for t in (math.tau * j / seg for j in range(seg))]
            mesh("iriscentre", [c + g * rad] + inner, [(0, 1 + j, 1 + (j + 1) % seg) for j in range(seg)], m, parent=self.g)

        disc(math.radians(33), r * 1.012, pbr("face_irisring", "1E0E07", rough=0.12))
        disc(math.radians(28), r * 1.020, pbr(f"face_iris_{iris}", iris, rough=0.1))
        disc(math.radians(15), r * 1.028, pbr("face_pupil", "080403", rough=0.08))
        side = V((-1, 0, 0)); up = V((0, 0, 1))
        for dx, dz, rr in ((0.20, 0.24, 0.13), (-0.16, -0.18, 0.055)):
            d = (g + side * dx + up * dz).normalized()
            ball(c + d * r * 1.04, r * rr, pbr("face_catch", "FFFFFF", rough=0.2, emit=1.6), self.g, sub=2)
        # lids: shells of skin over the ball, their edges drawn as lashes
        R = r * 1.13
        pt = lambda az, el, rad=R: c + V((math.sin(az) * math.cos(el), -math.cos(az) * math.cos(el), math.sin(el))) * rad
        A = math.radians(104)
        tl = math.radians(tilt)
        up_el = lambda az: math.radians(lid) - (math.radians(lid) - math.radians(-8)) * min(1, abs(az) / A) ** 2.2 + tl * (az / A) * s
        lo_el = lambda az: math.radians(low) - (math.radians(low) - math.radians(-12)) * min(1, abs(az) / A) ** 2.2 + tl * (az / A) * s
        for edge, far, nm in ((up_el, math.radians(89), "lidU"), (lo_el, math.radians(-89), "lidL")):
            azs = [-A + 2 * A * j / 40 for j in range(41)]
            rings = [[pt(az, edge(az) + (far - edge(az)) * i / 12) for az in azs] for i in range(13)]
            loft(rings, self.lidskin if nm == "lidU" else self.skin, closed=False, parent=self.g, name=nm)
        lashm = pbr("face_lash", "140A07", rough=0.45)
        azs = [math.radians(q) for q in range(-84, 85, 12)]
        outer = [interp([0.25, 1.0], (q * s + A) / (2 * A)) for q in azs]
        tube([pt(az, up_el(az), R * 1.01) for az in azs], [r * 0.085 * lash * (0.35 + 0.9 * w * math.cos(az * 0.75)) for az, w in zip(azs, outer)],
             lashm, sides=8, samples=30, parent=self.g, name="lash")
        if lash > 0.8:
            for k, (q, L) in enumerate(((76, 0.55), (62, 0.45), (46, 0.34))):
                az = math.radians(q) * s; el = up_el(az)
                p0 = pt(az, el, R * 1.01); p1 = pt(az + s * 0.16, el + 0.16, R * (1.10 + L * 0.18)); p2 = pt(az + s * 0.30, el + 0.36, R * (1.14 + L * 0.3))
                tube([p0, p1, p2], [r * 0.055, r * 0.032, r * 0.004], lashm, sides=6, samples=10, parent=self.g, name="flick")
        tube([pt(az, lo_el(az), R * 1.005) for az in azs], r * 0.022, self.lidskin, sides=6, samples=24, parent=self.g, name="lowline")
        # the crease above the lid
        tube([pt(az, up_el(az) + math.radians(17), R * 1.012) for az in azs[1:-1]], [r * 0.004, r * 0.024, r * 0.004], self.lidskin, sides=6, samples=20, parent=self.g)
        return c

    def brow(self, s, inner, mid, outer, col="1C100B", r=0.0062):
        """Three points (x, z) on the viewer's left half; mirrored for s = +1."""
        pts = [self.on(s * abs(px), pz, 0.003) for px, pz in (inner, mid, outer)]
        tube(pts, [r * 0.8, r, r * 0.2], pbr(f"face_brow_{col}", col, rough=0.7), sides=8, samples=20, flat=0.55, up=(0, -1, 0), parent=self.g, name="brow")

    def nostrils(self):
        dark = pbr("face_nostril", "7A3B30", rough=0.6)
        for s in (-1, 1):
            x, z = s * 0.011 * self.W / 0.24, -0.335 * self.H / 2
            tube([self.on(x - 0.004, z - 0.0005, 0.0004), self.on(x, z + 0.001, 0.0004), self.on(x + 0.004, z - 0.0005, 0.0004)],
                 [0.0008, 0.0019, 0.0008], dark, sides=8, samples=8, parent=self.g)

    # -------------------------------------------------- mouth
    def mouth(self, z, width, smile=0.008, open_=0.0, skew=0.0, pucker=0.0, tilt=0.0, full=1.0):
        """A mouth at height z (in the head), half-width `width`. smile: how far the corners rise. open_: gap between the
        lips (teeth show). skew: pushed to one side. pucker: pushed out."""
        lip = pbr(f"face_lip_{self.lipcol}", self.lipcol, rough=0.3, sss=0.3, spec=0.55, coat=0.2)
        n = 25
        xs = [-1 + 2 * i / (n - 1) for i in range(n)]
        X = lambda t: skew + t * width
        curve = lambda t: z + smile * (abs(t) ** 2.0) + tilt * t
        zu = lambda t: curve(t) + open_ * 0.28 * (1 - t * t)
        zl = lambda t: curve(t) - open_ * 0.72 * (1 - t * t)
        out = lambda t: 0.0016 + pucker * (1 - t * t)
        if open_ > 0.003:
            inner = pbr("face_mouthin", "4A1015", rough=0.6)
            rows = 7
            grid = [[self.on(X(t), zl(t) + (zu(t) - zl(t)) * i / (rows - 1), 0.0009) for t in xs] for i in range(rows)]
            loft(grid, inner, closed=False, parent=self.g, name="mouthin")
            teeth = pbr("face_teeth", "F6F0E8", rough=0.22, spec=0.5)
            grid = [[self.on(X(t * 0.9), zu(t * 0.9) - min(open_ * 0.52, 0.010) * (1 - (t * 0.9) ** 4) * i / 3, 0.0019) for t in xs] for i in range(4)]
            loft(grid, teeth, closed=False, parent=self.g, name="teeth")
            tongue = pbr("face_tongue", "C4545C", rough=0.45)
            grid = [[self.on(X(t * 0.55), zl(t * 0.55) + open_ * 0.22 * (1 - t * t) * i / 3, 0.0015) for t in xs] for i in range(4)]
            loft(grid, tongue, closed=False, parent=self.g, name="tongue")
        cupid = lambda t: 1.0 - 0.28 * math.exp(-((t / 0.16) ** 2))
        up_r = [max(0.0006, 0.0054 * full * (1 - abs(t) ** 2.2) ** 0.8 * cupid(t)) for t in xs]
        lo_r = [max(0.0006, 0.0074 * full * (1 - abs(t) ** 2.0) ** 0.8) for t in xs]
        tube([self.on(X(t), zu(t) + r * 0.62, out(t)) for t, r in zip(xs, up_r)], up_r, lip, sides=14, samples=48, flat=0.75, up=(0, -1, 0), parent=self.g, name="lipU")
        tube([self.on(X(t), zl(t) - r * 0.62, out(t)) for t, r in zip(xs, lo_r)], lo_r, lip, sides=14, samples=48, flat=0.8, up=(0, -1, 0), parent=self.g, name="lipL")
        dimple = pbr(f"face_lid_{self.name}", "B5645A")
        for s in (-1, 1):
            tube([self.on(X(s * 1.04), curve(s) + 0.004, 0.0003), self.on(X(s * 1.09), curve(s), 0.0004), self.on(X(s * 1.06), curve(s) - 0.004, 0.0003)],
                 [0.0003, 0.0012, 0.0003], dimple, sides=6, samples=8, parent=self.g)

    def ears(self):
        out = []
        for s in (-1, 1):
            c = V((s * self.W * 0.485, 0.012, -0.012))
            ball(c, 0.03, self.skin, self.g, scale=(0.38, 0.62, 1.0))
            torus(c + V((s * 0.006, -0.004, 0.002)), 0.019, 0.0045, self.skin, axis=(s, -0.45, 0), parent=self.g)
            out.append(c + V((s * 0.006, -0.008, -0.028)))
        return out

    def place(self, loc, turn=0.0, tilt=0.0, nod=0.0):
        """turn: + looks to the viewer's right. tilt: + the top leans to the viewer's right. nod: + chin down."""
        self.g.location = loc
        self.g.rotation_mode = "ZXY"
        self.g.rotation_euler = (math.radians(nod), math.radians(tilt), math.radians(turn))
        self.M = Matrix.Translation(V(loc)) @ self.g.rotation_euler.to_matrix().to_4x4()
        return self


def _mix_hex(a, b, u):
    return "".join(f"{int(int(a[i:i + 2], 16) * (1 - u) + int(b[i:i + 2], 16) * u):02X}" for i in (0, 2, 4))


# ------------------------------------------------------------------ hair
def hair_mats(name, col="2A170E"):
    return (pbr(f"hair_{name}", col, rough=0.36, spec=0.45, coat=0.08, bump=0.5, bump_scale=140),
            pbr(f"hair_{name}_hi", _mix_hex(col, "8A5530", 0.45), rough=0.3, spec=0.5))


def hair_cap(head, m, front=0.56, side=0.0, back=-0.62, grow=1.055, part=0.0, temple=0.66):
    """The scalp's cover: the head's own shape a little larger, cut along a hairline. front: the forehead line (in head
    half-heights) at the middle."""
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=6, radius=1.0)
    kill = []
    for v in bm.verts:
        d = v.co.normalized()
        ang = math.atan2(abs(d.x), -d.y)                        # 0 = straight ahead
        if ang < 0.9:
            line = front - 0.20 * (ang / 0.9) ** 2
        elif ang < 1.75:
            line = front - 0.20 + (side - front + 0.20) * min(1, (ang - 0.9) / temple)
        else:
            line = side + (back - side) * min(1, (ang - 1.75) / 0.7)
        if d.z < line:
            kill.append(v)
        g = grow + 0.02 * max(0.0, d.z) - 0.012 * math.exp(-(((d.x - part) / 0.035) ** 2)) * max(0.0, d.z)
        g += 0.006 * math.sin(math.atan2(d.x, d.y + 0.2) * 34 + d.z * 5)
        p = head.shape(d) * g
        v.co = p
    bmesh.ops.delete(bm, geom=kill, context="VERTS")
    me = bpy.data.meshes.new("haircap"); bm.to_mesh(me); bm.free()
    for p in me.polygons:
        p.use_smooth = True
    me.materials.append(m)
    o = link(bpy.data.objects.new("haircap", me), head.g)
    md = o.modifiers.new("t", "SOLIDIFY"); md.thickness = 0.004; md.offset = -1
    return o


def crown(head, deg, grow=1.075):
    """A point on the hair's middle line: deg = 0 straight ahead, 90 the very top."""
    a = math.radians(deg)
    return head.shape(V((0.0, -math.cos(a), math.sin(a)))) * grow


def lock(pts, r, mats, rng, parent=None, flat=0.5, strands=5, up=None, jit=0.008, samples=36):
    """A ribbon of hair with finer strands lying on it."""
    body, hi = mats
    tube(pts, [r * 0.35, r, r * 0.95, r * 0.8, r * 0.12], body, sides=10, samples=samples, flat=flat, parent=parent, up=up, name="lock")
    P = [V(p) for p in pts]
    for k in range(strands):
        off = V((rng.uniform(-1, 1) * r * 0.9, rng.uniform(-1.0, 0.1) * r * flat * 1.1, rng.uniform(-.4, .4) * r))
        q = [p + off * (0.35 if i == 0 else 1.0) + V((rng.normal(0, jit * .35), rng.normal(0, jit * .25), rng.normal(0, jit * .35))) for i, p in enumerate(P)]
        rr = rng.uniform(0.0010, 0.0022)
        tube(q, [rr * .4, rr, rr, rr * .8, rr * .2], hi if k % 3 == 0 else body, sides=5, samples=samples, parent=parent, name="strand", caps=False)


# ------------------------------------------------------------------ hands
def hand(wrist, along, palm, m, s=1.0, curl=(0.25, 0.3, 0.36, 0.45), spread=0.12, thumb=0.6, side=1, nail=None):
    """wrist point; along: towards the fingers; palm: the way the palm faces; side: which side the thumb is on."""
    W = V(wrist); f = V(along).normalized(); p = V(palm); p = (p - f * p.dot(f)).normalized()
    t = f.cross(p).normalized() * side
    knuckle = W + f * 0.058 * s
    tube([W - f * 0.006, W + f * 0.028 * s, knuckle], [0.0185 * s, 0.028 * s, 0.027 * s], m, sides=14, samples=14, flat=0.48, up=p, name="palm")
    for i, (off, L, c) in enumerate(zip((0.0205, 0.0068, -0.007, -0.0198), (0.050, 0.058, 0.054, 0.042), curl)):
        base = knuckle + t * off * s - f * abs(off) * 0.18
        d = (f + t * off * spread * 30 * 0.1).normalized()
        j1 = base + d * L * 0.45 * s + p * L * c * 0.18 * s
        j2 = base + d * L * 0.80 * s + p * L * c * 0.55 * s
        tip = base + d * L * (1.02 - c * 0.35) * s + p * L * c * 1.05 * s
        tube([base - d * 0.008, j1, j2, tip], [0.0085 * s, 0.0077 * s, 0.0070 * s, 0.0060 * s], m, sides=10, samples=16, name="finger")
        if nail is not None:
            ball(tip - p * 0.0048 * s - d * 0.004, 0.0052 * s, nail, scale=(0.8, 0.8, 1.0), sub=2)
    b = W + f * 0.012 * s + t * 0.020 * s
    tip = b + (f * 0.75 + t * 0.55 + p * thumb * 0.5).normalized() * 0.055 * s
    mid = (b + tip) / 2 + t * 0.006 + p * 0.004
    tube([b - f * 0.008, mid, tip], [0.0125 * s, 0.0092 * s, 0.0068 * s], m, sides=10, samples=14, name="thumb")


def bangles(at, along, r, mats, n=4, gap=0.0095):
    d = V(along).normalized()
    for i in range(n):
        torus(V(at) - d * gap * i, r + 0.0006 * i, 0.0034, mats[i % len(mats)], axis=d + V((0, 0.05 * (i % 2), 0.08 * (i % 3 - 1))))


def border(path, r, m, samples=60, bead=None, every=0.022):
    tube(path, r, m, sides=8, samples=samples, name="border")
    if bead:
        pts = spline(path, 400)
        acc = 0.0
        for a, b in zip(pts, pts[1:]):
            acc += (b - a).length
            if acc >= every:
                acc = 0.0
                ball(b, r * 1.9, bead, sub=1)


def torso_ring(z, rx, ry, cx, cy, n=72, lean=0.0, extra=None):
    out = []
    for j in range(n):
        a = math.tau * j / n
        ca, sa = math.cos(a), math.sin(a)
        x = cx + math.copysign(abs(ca) ** 0.9, ca) * rx
        y = cy + math.copysign(abs(sa) ** 0.9, sa) * ry
        q = V((x, y, z))
        if extra:
            q = extra(q, a, ca, sa)
        out.append(q)
    return out


# ------------------------------------------------------------------ the daughter
def daughter(cx=-0.102, cy=0.0):
    rng = np.random.default_rng(21)
    skin = "D79A74"
    O = lambda x, y, z: V((cx + x, cy + y, z))
    H = Head("dia", 0.245, 0.245, 0.292, skin, "B8283F", jaw=0.33, cheek=0.030, nose=1.08, blush=0.55)
    centre = O(0.012, -0.012, 1.475)
    H.place(centre, turn=-4, tilt=7, nod=4)
    # face: bright, looking straight down the lens
    g = (0.02, -1, -0.02)
    for s in (-1, 1):
        H.eye(s, x=0.0505, z=-0.004, r=0.034, lid=34, low=-38, gaze=g, iris="6A3815", lash=1.15, tilt=6)
    H.brow(-1, (0.023, 0.057), (0.058, 0.067), (0.090, 0.054), col="3A2014", r=0.0040)
    H.brow(1, (0.023, 0.059), (0.059, 0.071), (0.091, 0.058), col="3A2014", r=0.0040)
    H.nostrils()
    H.mouth(-0.078, 0.042, smile=0.018, open_=0.021, tilt=0.002, full=1.05)
    ears = H.ears()
    # bindi and maang tikka
    ball(H.on(0.0, 0.052, 0.002), 0.0058, pbr("face_bindi", "9E0F26", rough=0.25), H.g, scale=(1, 0.5, 1.25))
    G = gold(); ruby = pbr("face_ruby", "B00D2E", rough=0.12, coat=0.6); pearl = pbr("face_pearl", "F4EBDD", rough=0.22, coat=0.6)
    top = [V((0.0, H.sy(0.0, 0.108) - 0.015, 0.108))] + [crown(H, d, 1.072) for d in (48, 60, 74, 88)]
    for p in spline(top, 40):
        ball(p, 0.0033, G, H.g, sub=2)
    t = V((0.0, H.sy(0.0, 0.097) - 0.015, 0.097))
    torus(t, 0.0125, 0.004, G, axis=(0, -1, 0.3), parent=H.g)
    ball(t + V((0, -0.002, 0)), 0.0095, ruby, H.g, scale=(1, 0.7, 1))
    for a in range(8):
        ball(t + V((math.cos(a * math.tau / 8) * 0.019, 0, math.sin(a * math.tau / 8) * 0.019)), 0.0034, pearl, H.g, sub=2)
    ball(t + V((0, -0.002, -0.028)), 0.0062, pearl, H.g, sub=2)
    # jhumkas
    for s, e in zip((-1, 1), ears):
        p = e + V((s * 0.004, -0.004, 0))
        ball(p, 0.0062, ruby, H.g, sub=2)
        tube([p, p + V((0, 0, -0.022))], 0.0015, G, sides=6, samples=4, parent=H.g)
        c = p + V((0, 0, -0.022))
        rr = [[c + V((math.cos(a) * r, math.sin(a) * r, z)) for a in (math.tau * j / 24 for j in range(24))]
              for r, z in ((0.002, 0.0), (0.012, -0.004), (0.019, -0.015), (0.022, -0.028), (0.025, -0.031))]
        loft(rr, G, parent=H.g, name="jhumka")
        for j in range(10):
            a = math.tau * j / 10
            ball(c + V((math.cos(a) * 0.023, math.sin(a) * 0.023, -0.039)), 0.0046, pearl, H.g, sub=2)
    # hair: a middle part, soft waves; over the viewer's right shoulder to the front, the other side tucked back
    hm = hair_mats("dia", "25140C")
    hair_cap(H, hm[0], front=0.60, side=0.10, back=-0.55, grow=1.05)
    W = H.M
    local = lambda pts: [W @ V(p) for p in pts]
    for s in (-1, 1):
        for k in range(9):                                    # from the parting, sweeping down over the temples
            u = k / 8
            y0 = -0.098 + 0.16 * u
            z0 = 0.151 - 0.008 * u * u - 0.030 * (1 - u) ** 3
            a = (0.006 * s, y0, z0)
            b = (s * (0.076 + 0.014 * u), y0 * 0.93 + 0.004, 0.122 - 0.004 * u - 0.012 * (1 - u))
            c = (s * (0.128 + 0.006 * u), y0 * 0.55 + 0.02, 0.040 - 0.01 * u)
            d = (s * (0.137 + 0.01 * u), 0.020 + 0.05 * u, -0.070 - 0.02 * u)
            lock(local([a, b, c, d]), 0.028, hm, rng, flat=0.42, strands=7, up=(0, -1, 0.3), jit=0.006)
    # long waves that fall
    def fall(x0, y0, z0, pts, r, strands, phase, amp=0.022):
        path = [W @ V((x0, y0, z0))] + [O(*p) for p in pts]
        fine = spline(path, 10)
        wav = [p + V((math.sin(i * 1.55 + phase) * amp * min(1, i / 3), math.cos(i * 1.4 + phase) * amp * 0.4 * min(1, i / 3), 0)) for i, p in enumerate(fine)]
        lock(wav, r, hm, rng, flat=0.55, strands=strands, up=(0, -1, 0), jit=0.008, samples=48)

    # viewer's right: forward over the shoulder, down the chest
    for k in range(9):
        u = k / 8
        fall(0.118, -0.01 + 0.09 * u, 0.045,
             [(0.150 + 0.020 * math.sin(k), -0.02 + 0.06 * u, 1.375), (0.172 + 0.012 * math.cos(k * 2), -0.085 + 0.09 * u, 1.285),
              (0.138 + 0.05 * u, -0.138 + 0.10 * u, 1.19), (0.120 + 0.06 * u, -0.140 + 0.10 * u, 1.085 - 0.04 * (k % 3))], 0.027, 9, k * 1.9)
    # viewer's left: behind the shoulder, showing beside the neck and below the arm
    for k in range(10):
        u = k / 9
        fall(-0.122, 0.0 + 0.085 * u, 0.04,
             [(-0.155 + 0.04 * u, 0.045 + 0.04 * u, 1.36), (-0.168 + 0.07 * u, 0.085 + 0.02 * u, 1.24),
              (-0.150 + 0.08 * u, 0.10 + 0.02 * u, 1.13), (-0.125 + 0.08 * u, 0.11, 1.02 - 0.03 * (k % 3))], 0.028, 7, k * 2.3, amp=0.020)
    for k in range(9):                                        # the back
        x = -0.10 + 0.025 * k
        fall(x * 0.9, 0.115, 0.05, [(x * 1.2, 0.115, 1.34), (x * 1.3, 0.12, 1.2), (x * 1.2, 0.11, 1.08)], 0.034, 3, k * 1.3)
    # a soft wisp by the cheek
    tube(local([(-0.010, -0.122, 0.142), (-0.064, -0.135, 0.100), (-0.108, -0.102, 0.022), (-0.103, -0.104, -0.055), (-0.118, -0.082, -0.11)]),
         [0.002, 0.0038, 0.003, 0.0022, 0.0006], hm[0], sides=8, samples=30, name="wisp")

    skin_m = pbr("face_body_dia", skin, rough=0.48, sss=0.3, sss_scale=0.012, spec=0.35)
    # neck
    tube([H.M @ V((0, 0.012, -0.095)), O(0.006, 0.0, 1.34), O(0.0, 0.002, 1.28)], [0.040, 0.041, 0.055], skin_m, sides=24, samples=16, name="neck")
    # choli
    emerald = pbr("choli_emerald", "04705A", rough=0.42, sheen=0.35, sheen_col="3FD8B0", bump=0.35, bump_scale=420)
    prof = [(1.060, 0.098, 0.074), (1.11, 0.103, 0.082), (1.17, 0.120, 0.098), (1.21, 0.126, 0.102), (1.25, 0.128, 0.084),
            (1.285, 0.134, 0.068), (1.31, 0.115, 0.058), (1.33, 0.066, 0.046), (1.342, 0.040, 0.038)]
    zs = [p[0] for p in prof]
    def prof_at(z, i):
        return float(np.interp(z, zs, [p[i] for p in prof]))
    def neckline(x, front):
        return (1.232 + 8.0 * max(0, x) ** 2 + 0.02 * min(1, abs(x) / 0.08)) if front else 1.262 + 6 * x * x
    rings = [torso_ring(z, prof_at(z, 1), prof_at(z, 2), cx + 0.004 * (z - 1.06), cy + 0.004, n=96) for z in np.linspace(1.06, 1.342, 70)]
    verts = [v for r in rings for v in r]; n = 96
    cloth_f, skin_f = [], []
    for i in range(len(rings) - 1):
        for j in range(n):
            q = (i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j)
            mid = sum((verts[k] for k in q), V()) / 4
            x = mid.x - cx
            (skin_f if (mid.z > neckline(abs(x), mid.y < cy) and abs(x) < 0.088) else cloth_f).append(q)
    mesh("choli", verts, cloth_f, emerald)
    mesh("decollete", verts, skin_f, skin_m)
    for front, yy in ((True, -1), (False, 1)):
        pts = []
        for x in np.linspace(-0.088, 0.088, 13):
            z = min(neckline(abs(x), front), 1.335)
            rx, ry = prof_at(z, 1), prof_at(z, 2)
            y = yy * ry * max(0.05, 1 - (abs(x) / rx) ** (2 / 0.9)) ** 0.45
            pts.append(O(x, y + 0.002 * yy + 0.004, z))
        border(pts, 0.0055, G, bead=pearl if front else None, every=0.014)
    # midriff and waist
    tube([O(0, 0.004, 0.975), O(0.0, 0.004, 1.02), O(0, 0.004, 1.068)], [0.090, 0.082, 0.094], skin_m, sides=40, samples=10, flat=0.76, name="midriff", caps=False)
    border([O(0.101 * math.cos(a), 0.004 + 0.078 * math.sin(a), 1.064) for a in np.linspace(0, math.tau, 25)], 0.0065, G, samples=80)
    # ---- lehenga
    silk = pbr("lehenga_emerald", "03654F", rough=0.38, sheen=0.4, sheen_col="4FE3BA", coat=0.1, bump=0.3, bump_scale=380)
    zari = gold("m_zari_cloth", "D99E33", rough=0.36, bump=0.8)
    rani = pbr("lehenga_rani", "B50F5E", rough=0.4, sheen=0.4, sheen_col="FF7FC0", bump=0.3, bump_scale=380)

    def skirt_point(t, a, off=0.0):
        """t 0 waist .. 1 hem, a the angle round."""
        z = 0.99 - 0.965 * t
        r = 0.096 + 0.335 * (1 - (1 - t) ** 2.0) * 0.72 + 0.335 * t ** 1.6 * 0.28
        pleat = math.sin(a * 24 + 0.7 * math.sin(a * 3))
        big = math.sin(a * 9 + 1.3) + 0.6 * math.sin(a * 5 + 0.4)
        rr = r * (1 + (0.008 + 0.032 * t) * pleat + 0.105 * t ** 1.3 * big) + off
        swing = 0.045 * t ** 2
        return O(math.cos(a) * rr - swing, 0.012 + math.sin(a) * rr * 0.80, z + 0.012 * t ** 3 * math.sin(a * 2 + 0.6))

    A = [math.tau * j / 360 for j in range(360)]
    for t0, t1, m, off, nm in ((0.0, 0.80, silk, 0.0, "skirt"), (0.80, 0.815, zari, 0.002, "s1"), (0.815, 0.85, rani, 0.0, "s2"),
                                (0.85, 0.868, zari, 0.002, "s3"), (0.868, 0.885, silk, 0.0, "s4"), (0.885, 1.0, zari, 0.001, "hem")):
        steps = max(2, int((t1 - t0) * 70))
        loft([[skirt_point(t0 + (t1 - t0) * i / steps, a, off) for a in A] for i in range(steps + 1)], m, name=nm)
    for tt in (0.885, 0.942, 1.0):
        for j in range(96):
            a = math.tau * j / 96
            ball(skirt_point(tt, a, 0.006), 0.0065 if tt != 0.942 else 0.009, pearl if tt != 0.942 else rani, sub=1)
    # gold buttas all over the skirt
    proto = bpy.data.meshes.new("butta")
    bm = bmesh.new()
    for k in range(6):
        a = k * math.tau / 6
        mat = Matrix.Translation((math.cos(a) * 0.009, 0, math.sin(a) * 0.009)) @ Matrix.Rotation(-a, 4, "Y") @ Matrix.Diagonal((1.0, 0.28, 0.5, 1))
        bmesh.ops.create_icosphere(bm, subdivisions=1, radius=0.0075, matrix=mat)
    bmesh.ops.create_icosphere(bm, subdivisions=1, radius=0.0042)
    bm.to_mesh(proto); bm.free(); proto.materials.append(G)

    def stick(t, a, s=1.0):
        p = skirt_point(t, a, 0.003)
        e = 1e-3
        tu = skirt_point(t + e, a) - skirt_point(t, a); tv = skirt_point(t, a + e) - skirt_point(t, a)
        nrm = tv.cross(tu).normalized()
        if nrm.dot(V((math.cos(a), math.sin(a), 0))) < 0:
            nrm = -nrm
        o = link(bpy.data.objects.new("butta", proto))
        o.location = p; o.scale = (s, s, s)
        o.rotation_euler = nrm.to_track_quat("-Y", "Z").to_euler()

    for row, t in enumerate((0.17, 0.28, 0.39, 0.50, 0.61, 0.72)):
        n = int(10 + 30 * t)
        for j in range(n):
            stick(t, math.tau * (j + 0.5 * (row % 2)) / n, 0.75 + 0.35 * t)
    for j in range(60):
        stick(0.833, math.tau * j / 60, 0.8)
    # ---- arms
    sl = "choli_emerald"

    def arm(sh, el, wr, sleeve=0.5):
        sh, el, wr = V(sh), V(el), V(wr)
        tube([sh, sh.lerp(el, .5), el, el.lerp(wr, .5), wr], [0.036, 0.030, 0.0245, 0.0235, 0.0175], skin_m, sides=20, samples=36, name="arm")
        a = sh.lerp(el, sleeve)
        tube([sh + (sh - el).normalized() * 0.008, sh.lerp(a, .5), a], [0.043, 0.0375, 0.033], emerald, sides=24, samples=16, name="sleeve", caps=False)
        torus(a, 0.0325, 0.0055, G, axis=el - sh)
        torus(sh.lerp(el, sleeve - 0.08), 0.0342, 0.0025, G, axis=el - sh)
        ball(sh, 0.0425, emerald)
    # viewer's left: hand on hip, elbow out
    w1 = O(-0.135, -0.040, 1.010)
    arm(O(-0.128, 0.008, 1.268), O(-0.262, 0.030, 1.135), w1)
    hand(w1, (0.78, -0.30, -0.50), (0.45, 0.85, -0.2), skin_m, curl=(0.25, 0.35, 0.45, 0.55), side=-1, nail=pbr("face_nail", "A0102E", rough=0.15))
    bangles(w1 + V((-0.004, 0.001, 0.003)), (w1 - O(-0.262, 0.030, 1.135)), 0.0225, [G, rani, G, emerald, G, rani, G], n=7)
    # viewer's right: relaxed, lifting a little of the skirt
    w2 = O(0.245, -0.115, 0.900)
    arm(O(0.126, 0.008, 1.268), O(0.222, -0.004, 1.085), w2)
    hand(w2, (0.30, -0.22, -0.92), (-0.85, -0.30, -0.2), skin_m, curl=(0.35, 0.55, 0.65, 0.75), side=1, nail=pbr("face_nail", "A0102E"))
    bangles(w2 + V((-0.001, 0.005, 0.014)), (w2 - O(0.222, -0.004, 1.085)), 0.0225, [G, rani, G, emerald, G, rani, G], n=7)
    # ---- dupatta: pinned on the viewer's left shoulder, a soft fall in front of the arm
    sheer = pbr("dupatta_rani", "D81B70", rough=0.42, sheen=0.5, sheen_col="FFA6D0", alpha=0.90, bump=0.25, bump_scale=500)

    def drape(centre, widths, sides_dir, folds, name, samples=60, across=28, fold_amp=0.016, edge=True):
        path = spline(centre, samples)
        dirs = spline(sides_dir, samples)
        grid = [[None] * (across + 1) for _ in range(samples + 1)]
        for i, p in enumerate(path):
            u = i / samples
            d = dirs[i].normalized()
            t = (path[min(i + 1, samples)] - path[max(i - 1, 0)]).normalized()
            nrm = d.cross(t).normalized()
            w = interp(widths, u)
            for j in range(across + 1):
                s = j / across - 0.5
                fold = math.sin((s + 0.5) * math.pi * folds * 2 + u * 3.0) * fold_amp * min(1, 0.25 + u * 1.4)
                grid[i][j] = p + d * (s * w) + nrm * fold
        loft(grid, sheer, closed=False, name=name)
        if edge:
            for j in (0, across):
                border([grid[i][j] for i in range(0, samples + 1, 4)], 0.0050, G, samples=80, bead=None)
            border([grid[samples][j] for j in range(0, across + 1, 2)], 0.0085, G, samples=60, bead=pearl, every=0.018)
        return grid

    drape([O(-0.06, 0.078, 1.305), O(-0.118, 0.012, 1.322), O(-0.165, -0.055, 1.235), O(-0.245, -0.075, 1.09), O(-0.335, -0.085, 0.84), O(-0.40, -0.11, 0.60), O(-0.43, -0.12, 0.40)],
          [0.055, 0.060, 0.09, 0.115, 0.17, 0.20, 0.22],
          [(1, -0.2, 0.3), (0.85, -0.2, 0.5), (0.9, -0.2, 0.3), (1, 0.1, 0.35), (1, 0.2, 0.2), (1, 0.15, 0.1), (1, 0.1, 0.05)], 3, "dupatta_front")
    drape([O(-0.09, 0.07, 1.30), O(-0.05, 0.13, 1.18), O(0.08, 0.145, 1.02), O(0.17, 0.125, 0.93), O(0.215, 0.12, 0.86)],
          [0.07, 0.13, 0.15, 0.13, 0.08], [(1, 0, 0), (0.6, 0, 0.8), (0.4, 0, 0.9), (0.3, 0.1, 0.95), (0.3, 0.2, 1)], 3, "dupatta_back", edge=False)
    # ---- necklaces
    def necklace(half, drop, y_off, r, m, gems=None):
        pts = []
        for i in range(29):
            t = i / 28 * 2 - 1
            x = t * half
            z = 1.322 - drop * (1 - abs(t) ** 2.0)
            rx, ry = prof_at(z, 1), prof_at(z, 2)
            y = -ry * max(0.05, 1 - (abs(x) / rx) ** (2 / 0.9)) ** 0.45 - y_off
            pts.append(O(x, y + 0.004, z))
        for i, p in enumerate(spline(pts, 60)):
            ball(p, r, m, sub=2)
            if gems and i % 5 == 2:
                ball(p + V((0, -0.002, -0.012)), r * 1.5, gems[(i // 5) % 2], sub=2, scale=(1, 0.6, 1.35))
        return pts
    necklace(0.052, 0.036, 0.004, 0.0062, G, gems=(ruby, pearl))
    p = necklace(0.072, 0.112, 0.006, 0.0042, G)
    mid = p[14] + V((0, -0.006, -0.022))
    torus(mid, 0.019, 0.006, G, axis=(0, -1, 0.1)); ball(mid, 0.0135, emerald, scale=(1, 0.6, 1.2))
    ball(mid + V((0, 0, -0.033)), 0.009, pearl)
    return centre


# ------------------------------------------------------------------ the envelope
def envelope_images():
    from PIL import Image, ImageDraw, ImageFont
    fonts = os.path.normpath(os.path.join(os.environ.get("STYLE_DIR", ""), "assets"))
    marker = os.path.join(fonts, "fonts", "permanent-marker.ttf")
    bold = os.path.join(fonts, "Poppins-Black.ttf")
    W, Hh = 1200, 760
    im = Image.new("RGB", (W, Hh), (178, 22, 42))
    d = ImageDraw.Draw(im)
    for off, wd in ((22, 16), (52, 5)):
        d.rectangle([off, off, W - off, Hh - off], outline=(240, 188, 76), width=wd)
    for i in range(14):
        for x, y in ((95 + i * 77.5, 90), (95 + i * 77.5, Hh - 90)):
            d.ellipse([x - 13, y - 13, x + 13, y + 13], fill=(240, 188, 76))
            d.ellipse([x - 5, y - 5, x + 5, y + 5], fill=(178, 22, 42))
    d.rounded_rectangle([130, 340, W - 130, 640], radius=40, fill=(255, 241, 214))
    f1 = ImageFont.truetype(marker, 112)
    f2 = ImageFont.truetype(marker, 150)
    d.text((W / 2, 420), "From", font=f1, fill=(70, 20, 24), anchor="mm")
    d.text((W / 2, 550), "Sharma ji", font=f2, fill=(30, 26, 90), anchor="mm")
    p1 = os.path.join(tempfile.gettempdir(), f"rxt_envelope_{os.getpid()}.png")
    im.save(p1)
    W2, H2 = 760, 440
    n = Image.new("RGB", (W2, H2), (219, 236, 206))
    d = ImageDraw.Draw(n)
    d.rectangle([20, 20, W2 - 20, H2 - 20], outline=(62, 112, 80), width=14)
    d.text((W2 / 2, H2 / 2 - 8), "₹101", font=ImageFont.truetype(bold, 250), fill=(22, 62, 40), anchor="mm")
    p2 = os.path.join(tempfile.gettempdir(), f"rxt_slip_{os.getpid()}.png")
    n.save(p2)
    return p1, p2


def picture_card(path, w, h, M, name, bend=0.0, back="9C1226", thick=0.004):
    """A flat printed thing: its front shows the picture. M places it (x right, z up, front towards -y)."""
    m = bpy.data.materials.new(f"card_{name}"); m.use_nodes = True; nt = m.node_tree
    b = nt.nodes["Principled BSDF"]; t = nt.nodes.new("ShaderNodeTexImage"); t.image = bpy.data.images.load(path); t.extension = "EXTEND"
    nt.links.new(t.outputs["Color"], b.inputs["Base Color"]); b.inputs["Roughness"].default_value = 0.55
    n, k = 16, 8
    verts, uvs, faces = [], [], []
    for j in range(k + 1):
        for i in range(n + 1):
            u, v = i / n, j / k
            verts.append(M @ V(((u - 0.5) * w, -bend * math.sin(u * math.pi), (v - 0.5) * h)))
            uvs.append((u, v))
    for j in range(k):
        for i in range(n):
            a = j * (n + 1) + i
            faces.append((a, a + 1, a + n + 2, a + n + 1))
    mesh(name, verts, faces, m, uvs=uvs, smooth=False)
    bm = pbr(f"cardback_{back}", back, rough=0.6)
    vb = [v + (M.to_3x3() @ V((0, thick, 0))) for v in verts]
    mesh(name + "_back", vb, faces, bm, smooth=False)
    edge = [verts[i] for i in range(n + 1)] + [verts[j * (n + 1) + n] for j in range(1, k + 1)] + \
           [verts[k * (n + 1) + i] for i in range(n - 1, -1, -1)] + [verts[j * (n + 1)] for j in range(k - 1, -1, -1)]
    off = M.to_3x3() @ V((0, thick / 2, 0))
    for a, c in zip(edge, edge[1:]):
        tube([a + off, c + off], thick * 0.55, bm, sides=6, samples=1, caps=False)


# ------------------------------------------------------------------ Mummy
def mummy(cx=0.285, cy=0.10):
    rng = np.random.default_rng(8)
    skin = "C68862"
    O = lambda x, y, z: V((cx + x, cy + y, z))
    H = Head("mum", 0.262, 0.250, 0.286, skin, "A0303C", jaw=0.16, cheek=0.052, nose=1.02, blush=0.32, shadow="9C5547")
    centre = O(0.004, -0.045, 1.385)
    H.place(centre, turn=8, tilt=-7, nod=9)
    g = (0.30, -1, -0.36)                                  # down at the envelope
    H.eye(-1, x=0.053, z=-0.004, r=0.0315, lid=30, low=-36, gaze=g, iris="33190A", lash=0.7, tilt=3)
    H.eye(1, x=0.053, z=-0.004, r=0.0315, lid=4, low=-20, gaze=g, iris="33190A", lash=0.7, tilt=3)      # one eye squeezed
    H.brow(-1, (0.022, 0.058), (0.056, 0.084), (0.092, 0.064), col="241610", r=0.0064)                  # one brow sky high
    H.brow(1, (0.018, 0.028), (0.052, 0.043), (0.090, 0.040), col="241610", r=0.0064)
    H.nostrils()
    H.mouth(-0.081, 0.031, smile=-0.009, skew=0.019, pucker=0.008, tilt=0.008, full=1.12)               # lips pursed to one side
    ears = H.ears()
    # smile lines, the pursed cheek
    crease = pbr("face_lid_mum", "9C5547")
    for s, k in ((-1, 0.8), (1, 1.2)):
        tube([H.on(s * 0.024 + 0.004, -0.050, 0.0003), H.on(s * 0.047 + 0.012, -0.064, 0.0005), H.on(s * 0.050 + 0.016, -0.085, 0.0003)],
             [0.0002, 0.0011 * k, 0.0002], crease, sides=6, samples=14, parent=H.g)
    G = gold(); red = pbr("face_sindoor", "C0101C", rough=0.55); ruby = pbr("face_ruby", "B00D2E", rough=0.12, coat=0.6)
    ball(H.on(0.001, 0.058, 0.0015), 0.0085, red, H.g, scale=(1, 0.4, 1))
    for s, e in zip((-1, 1), ears):
        ball(e + V((s * 0.006, -0.005, 0.002)), 0.011, G, H.g, scale=(1, 0.7, 1))
        ball(e + V((s * 0.006, -0.013, 0.002)), 0.005, ruby, H.g)
        for j in range(3):
            ball(e + V((s * 0.006, -0.006, -0.016 - 0.011 * j)), 0.0048 - 0.0006 * j, G, H.g)
    # nose pin
    ball(H.on(-0.019, -0.039, 0.002), 0.0038, G, H.g)
    # reading glasses, slid to the end of the nose
    frame = pbr("glasses_frame", "5B1E14", rough=0.22, coat=0.5)
    zc = -0.040
    for s in (-1, 1):
        x0 = s * 0.054
        y0 = H.sy(0, -0.035) - 0.010
        pts = []
        for i in range(33):
            a = math.tau * i / 32
            ex = math.copysign(abs(math.cos(a)) ** 0.7, math.cos(a)) * 0.037
            ez = math.copysign(abs(math.sin(a)) ** 0.7, math.sin(a)) * 0.0175
            pts.append(V((x0 + ex, y0 + 0.010 * ((x0 + ex) / 0.09) ** 2, zc + ez - 0.002)))
        tube(pts, 0.0033, frame, sides=8, samples=64, parent=H.g, caps=False, name="specs")
        tube([V((s * 0.090, y0 + 0.012, zc + 0.008)), V((s * 0.130, -0.045, zc + 0.022)), V((s * 0.136, 0.016, -0.006))], 0.0026, frame, sides=6, samples=20, parent=H.g)
    y0 = H.sy(0, -0.035) - 0.010
    tube([V((-0.018, y0, zc + 0.008)), V((0, y0 - 0.004, zc + 0.014)), V((0.018, y0, zc + 0.008))], 0.0028, frame, sides=6, samples=10, parent=H.g)
    # hair: a neat middle part, swept back to a low bun with a string of jasmine
    hm = hair_mats("mum", "1F130E")
    silver = (pbr("hair_silver", "8E8279", rough=0.34), pbr("hair_silver2", "B5A99E", rough=0.3))
    hair_cap(H, hm[0], front=0.62, side=0.05, back=-0.60, grow=1.055, temple=0.8)
    W = H.M
    local = lambda pts: [W @ V(p) for p in pts]
    for s in (-1, 1):
        for k in range(8):
            u = k / 7
            y0 = -0.098 + 0.17 * u
            z0 = 0.150 - 0.008 * u * u - 0.028 * (1 - u) ** 3
            a = (0.015 * s, y0, z0 - 0.002)
            b = (s * (0.080 + 0.012 * u), y0 * 0.9 + 0.008, 0.120 - 0.006 * u - 0.008 * (1 - u))
            c = (s * (0.134 + 0.002 * u), y0 * 0.5 + 0.035, 0.040 - 0.02 * u)
            d = (s * (0.095 - 0.03 * u), 0.105 + 0.02 * u, -0.055 - 0.02 * u)
            lock(local([a, b, c, d]), 0.027, hm, rng, flat=0.40, strands=7, up=(0, -1, 0.3), jit=0.005)
        for k in range(3):                                    # a few grey hairs
            tube(local([(0.014 * s + s * 0.01 * k, -0.092 + 0.012 * k, 0.142), (s * (0.080 + 0.006 * k), -0.098 + 0.02 * k, 0.122 - 0.004 * k),
                        (s * (0.135 + 0.002 * k), -0.045 + 0.02 * k, 0.050), (s * 0.118, 0.055, -0.02)]),
                 [0.0003, 0.0011, 0.001, 0.0002], silver[k % 2], sides=5, samples=30, name="grey", caps=False)
    tube(local([crown(H, d, 1.078) for d in (40, 50, 60, 72)]), [0.004, 0.0036, 0.0026, 0.001], red, sides=8, samples=20, name="sindoor")
    bun = W @ V((0.085, 0.130, -0.055))
    ball(bun, 0.074, hm[0], scale=(1.1, 0.9, 0.95), sub=4)
    for k in range(3):
        torus(bun, 0.074 - 0.018 * k, 0.012, hm[0], axis=(0.55, 0.8 - 0.2 * k, 0.2 * k), name="coil")
    jas = pbr("jasmine", "FFF6E2", rough=0.5, sss=0.4); leaf = pbr("jasmine_leaf", "3F7A2A", rough=0.5)
    for ring, (rad, n) in enumerate(((0.082, 30), (0.096, 30))):
        for j in range(n):
            a = math.tau * (j + ring * .5) / n
            p = bun + V((math.cos(a) * rad, -0.020 + rng.uniform(-.008, .008) + ring * 0.014, math.sin(a) * rad * 0.9))
            ball(p, 0.0125, jas, scale=(1, 0.85, 1.15), sub=1)
            if j % 6 == 0:
                ball(p + V((0, 0.006, -0.012)), 0.014, leaf, scale=(0.6, 0.3, 1.2), sub=1)
    skin_m = pbr("face_body_mum", skin, rough=0.48, sss=0.3, sss_scale=0.012, spec=0.35)
    tube([H.M @ V((0, 0.01, -0.092)), O(0.002, -0.005, 1.255), O(0.0, 0.01, 1.19)], [0.050, 0.052, 0.070], skin_m, sides=24, samples=16, name="neck")
    # blouse
    silk = pbr("saree_purple", "571780", rough=0.36, sheen=0.45, sheen_col="C77BF0", coat=0.1, bump=0.3, bump_scale=380)
    blouse = pbr("blouse_purple", "3E0F5E", rough=0.45, sheen=0.3, sheen_col="A46AD0", bump=0.3, bump_scale=400)
    zari = gold("m_zari_cloth", "D99E33", rough=0.36, bump=0.8)
    prof = [(0.94, 0.135, 0.105), (1.02, 0.135, 0.106), (1.08, 0.155, 0.128), (1.13, 0.162, 0.130), (1.18, 0.166, 0.108),
            (1.215, 0.170, 0.085), (1.245, 0.140, 0.072), (1.27, 0.085, 0.062), (1.285, 0.052, 0.050)]
    zs = [p[0] for p in prof]
    at = lambda z, i: float(np.interp(z, zs, [p[i] for p in prof]))
    n = 96
    rings = [torso_ring(z, at(z, 1), at(z, 2), cx, cy, n=n) for z in np.linspace(0.94, 1.285, 70)]
    verts = [v for r in rings for v in r]; cloth_f, skin_f = [], []
    nl = lambda x, fr: (1.185 + 11 * x * x) if fr else 1.21 + 7 * x * x
    for i in range(len(rings) - 1):
        for j in range(n):
            q = (i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j)
            mid = sum((verts[k] for k in q), V()) / 4
            x = mid.x - cx
            (skin_f if (mid.z > nl(abs(x), mid.y < cy) and abs(x) < 0.092) else cloth_f).append(q)
    mesh("blouse", verts, cloth_f, blouse)
    mesh("decollete_m", verts, skin_f, skin_m)

    def surf(x, z, off):
        rx, ry = at(z, 1), at(z, 2)
        return O(x, -ry * max(0.06, 1 - min(1, abs(x) / rx) ** (2 / 0.9)) ** 0.45 - off, z)

    border([surf(x, min(nl(abs(x), True), 1.28), 0.004) for x in np.linspace(-0.092, 0.092, 13)], 0.006, G)
    # saree below the waist, with front pleats
    def sk(t, a, off=0.0):
        z = 1.00 - 0.975 * t
        r = 0.140 + 0.075 * min(1, t * 2.2) + 0.045 * t ** 2
        front = max(0.0, -math.sin(a)) ** 14                          # the pleats sit in the middle, the rest is wrapped
        wrap = 0.022 * math.sin(t * 17 + a * 2.0) * min(1, t * 3) * (1 - front)
        rr = r * (1 + front * 0.070 * math.sin(a * 34) * min(1, t * 2) + wrap + 0.030 * t * math.sin(a * 7 + 0.8)) + off
        return O(math.cos(a) * rr, math.sin(a) * rr * 0.76, z)
    A = [math.tau * j / 360 for j in range(360)]
    for t0, t1, m, off in ((0.0, 0.86, silk, 0.0), (0.86, 0.875, zari, 0.002), (0.875, 0.90, silk, 0.0), (0.90, 1.0, zari, 0.001)):
        steps = max(2, int((t1 - t0) * 60))
        loft([[sk(t0 + (t1 - t0) * i / steps, a, off) for a in A] for i in range(steps + 1)], m, name="saree")
    # the wrap's own gold edge, running down across the front
    loft([[sk(0.02 + 0.875 * i / 160, -2.6 + 1.30 * (i / 160) ** 1.6 + 0.011 * j, 0.0045) for i in range(161)] for j in range(11)],
         zari, closed=False, name="wrap_edge")
    # the pallu: from the waist on the viewer's left, across the chest, over the shoulder on the right
    samples, across = 60, 40
    lo = [V((-0.145, 0, 0.965)), V((-0.05, 0, 1.03)), V((0.045, 0, 1.085)), V((0.115, 0, 1.165)), V((0.150, 0, 1.230))]
    hi = [V((-0.135, 0, 1.065)), V((-0.085, 0, 1.135)), V((-0.02, 0, 1.19)), V((0.045, 0, 1.232)), V((0.085, 0, 1.262))]
    L0, L1 = spline(lo, samples), spline(hi, samples)
    grid = []
    for i in range(samples + 1):
        row = []
        for j in range(across + 1):
            s = j / across
            p = L0[i].lerp(L1[i], s)
            x, z = p.x, min(p.z, 1.272)
            fold = 0.008 * math.sin(s * math.pi * 9 + i * 0.05)
            row.append(surf(x, z, 0.014 + fold * (0.4 + 0.6 * abs(math.sin(i / samples * 2.5)))))
        grid.append(row)
    pal = pbr("saree_pallu", "7C1F94", rough=0.34, sheen=0.5, sheen_col="E29BFF", coat=0.1, bump=0.3, bump_scale=380)
    loft(grid, pal, closed=False, name="pallu")
    loft([[grid[i][j] + V((0, -0.0022, 0)) for i in range(samples + 1)] for j in range(1, 7)], zari, closed=False, name="pallu_band")
    for j in (0, 3, across):
        border([grid[i][j] for i in range(0, samples + 1, 4)], 0.0058 if j != 3 else 0.003, G, samples=80)
    # the pallu's tail falling behind her shoulder
    t = []
    for i in range(30):
        u = i / 29
        p = spline([O(0.118, -0.02, 1.262), O(0.175, 0.07, 1.22), O(0.205, 0.09, 1.02), O(0.215, 0.085, 0.76), O(0.228, 0.07, 0.52)], 29)[i]
        w = 0.035 + 0.07 * min(1, u * 1.6)
        t.append([p + V(((j / 16 - 0.5) * w * 2 * 0.8, math.sin(j / 16 * math.pi * 6) * 0.012 * u, 0.012 * math.sin(j / 16 * 3))) for j in range(17)])
    loft(t, pal, closed=False, name="pallu_tail")
    for j in (0, 16):
        border([t[i][j] for i in range(0, 30, 3)], 0.0055, G, samples=60)
    border([t[29][j] for j in range(0, 17, 2)], 0.008, G, bead=G, every=0.016)
    # buttis on the saree
    for row, tt in enumerate((0.20, 0.33, 0.46, 0.59, 0.72)):
        for j in range(24):
            a = math.tau * (j + 0.5 * (row % 2)) / 24
            p = sk(tt, a, 0.004)
            ball(p, 0.0075, G, scale=(1, 1, 1.5), sub=1)
    # mangalsutra
    bead = pbr("mangal_bead", "0B0807", rough=0.15)
    pts = [surf(x, 1.262 - 0.165 * (1 - abs(x / 0.062) ** 1.6), 0.026) for x in np.linspace(-0.062, 0.062, 21)]
    for i, p in enumerate(spline(pts, 80)):
        ball(p, 0.0046, bead if i % 6 else G, sub=1)
    pend = pts[10] + V((0, -0.004, -0.015))
    for dx in (-0.011, 0.011):
        ball(pend + V((dx, 0, 0)), 0.012, G, scale=(1, 0.5, 1))
    # ---- the envelope, held up to be judged
    E = V((cx + 0.045, cy - 0.235, 0.955))
    Me = Matrix.Translation(E) @ Matrix.Rotation(math.radians(-6), 4, "Y") @ Matrix.Rotation(math.radians(-14), 4, "X")
    env, slip = envelope_images()
    picture_card(env, 0.245, 0.155, Me, "envelope", bend=0.006)
    Ms = Me @ Matrix.Translation((0.022, 0.012, 0.116)) @ Matrix.Rotation(math.radians(7), 4, "Y")
    picture_card(slip, 0.165, 0.096, Ms, "slip", bend=0.004, back="C9DCC0", thick=0.002)
    # the lucky one-rupee coin stuck on the flap
    coin = Me @ V((0.0, -0.012, 0.030))
    ax = Me.to_3x3() @ V((0, -1, 0))
    silver_m = pbr("m_coin_one", "E8C15A", rough=0.26, metal=1.0)
    tube([coin - ax * 0.002, coin + ax * 0.002], 0.019, silver_m, sides=28, samples=1, caps=False)
    ball(coin + ax * 0.001, 0.0188, silver_m, scale=(1, 0.18, 1), sub=3)
    torus(coin + ax * 0.0035, 0.0165, 0.0017, silver_m, axis=ax)
    # ---- arms and hands
    def arm(sh, el, wr):
        sh, el, wr = V(sh), V(el), V(wr)
        tube([sh, sh.lerp(el, .5), el, el.lerp(wr, .5), wr], [0.050, 0.041, 0.031, 0.029, 0.021], skin_m, sides=20, samples=36, name="arm")
        a = sh.lerp(el, 0.72)
        tube([sh + (sh - el).normalized() * 0.008, sh.lerp(a, .5), a], [0.058, 0.049, 0.0405], blouse, sides=24, samples=16, name="sleeve", caps=False)
        torus(a, 0.040, 0.0065, G, axis=el - sh)
        ball(sh, 0.057, blouse)
    redb = pbr("bangle_red", "A80F20", rough=0.14, coat=0.7)
    # viewer's right hand holds the envelope from its lower corner
    wr = Me @ V((0.150, 0.040, -0.062))
    el = O(0.232, -0.055, 1.035)
    arm(O(0.158, 0.012, 1.205), el, wr)
    hand(wr, Me.to_3x3() @ V((-1.0, -0.16, 0.10)), Me.to_3x3() @ V((0, -1, 0.0)) * -1, skin_m, s=1.04, curl=(0.18, 0.22, 0.28, 0.34), side=1, thumb=0.2)
    front_thumb = [Me @ V((0.128, 0.008, -0.040)), Me @ V((0.108, -0.018, -0.030)), Me @ V((0.086, -0.016, -0.028))]
    tube(front_thumb, [0.0125, 0.0100, 0.0075], skin_m, sides=10, samples=14, name="thumbfront")
    bangles(wr + (el - wr).normalized() * 0.006, wr - el, 0.0265, [redb, redb, G, redb, redb, G], n=6, gap=0.0105)
    # viewer's left hand pinches the slip
    pin = Ms @ V((-0.088, 0.0, 0.020))
    wr2 = pin + V((-0.078, 0.028, -0.030))
    el2 = O(-0.215, -0.070, 1.030)
    arm(O(-0.158, 0.012, 1.205), el2, wr2)
    hand(wr2, (0.90, -0.30, 0.32), (0.1, 0.55, -0.85), skin_m, s=1.0, curl=(0.35, 0.60, 0.75, 0.90), side=-1, thumb=0.3)
    tube([wr2 + V((0.030, -0.012, 0.022)), pin + V((-0.020, -0.018, 0.0)), pin + V((0.004, -0.010, 0.004))], [0.012, 0.0095, 0.0072], skin_m, sides=10, samples=14, name="pinch")
    bangles(wr2 + (el2 - wr2).normalized() * 0.006, wr2 - el2, 0.0265, [redb, redb, G, redb, redb, G], n=6, gap=0.0105)
    return centre
