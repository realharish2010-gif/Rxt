"""'People who never lose a biscuit in their chai are born surgeons according to a study I just made up.'
One held shot, 7.5 s: an animated film framed like a friend's phone clip. Everything is computed from the frame number.

    python reels_blender.py run posts/2026-12-23_131827 -- --check 1,110,200 --out test
"""
import math, os, sys, tempfile
sys.path.insert(0, os.environ.get("STYLE_SKILL", os.path.dirname(os.path.abspath(__file__))))
import numpy as np
import bpy, bmesh
from mathutils import Vector, Matrix, Euler, Quaternion
from mathutils.bvhtree import BVHTree
import kit, render, film, adapt
import setlib as L
from typography import Overlay

FRAMES = 225
F = film.Director.frame
V = Vector
kit.reset(seed=23)
S = render.setup(frames=FRAMES)
CAM = adapt.look("animated", handheld=0.55, depth=1.0, energy=1.0, dressed=0.2, sat=1.04, contrast=0.95, dream=0.06,
                 vignette=0.4, eyelight=0.0, samples=14)
D = film.Director(S, FRAMES, trend=True, **CAM)


def T(t):
    return int(round(t * 30)) + 1


def ease(u):
    u = min(1.0, max(0.0, u)); return u * u * (3 - 2 * u)


def track(f, keys):
    """Eased value through (time, value) keys; values are numbers or tuples."""
    t = (f - 1) / 30
    if t <= keys[0][0]:
        return keys[0][1]
    for (a, va), (b, vb) in zip(keys, keys[1:]):
        if a <= t <= b:
            u = ease((t - a) / max(1e-6, b - a))
            if isinstance(va, (tuple, Vector)):
                return V(va).lerp(V(vb), u)
            return va + (vb - va) * u
    return keys[-1][1]


# ---------------------------------------------------------------- materials
def mat(col, rough=0.5, metal=0.0, coat=0.0, name=None, sss=0.0, sheen=0.0, emit=0.0, bump=0.0, scale=40.0):
    name = name or f"c_{col}_{rough}_{metal}_{coat}_{sss}_{sheen}_{emit}_{bump}_{scale}"
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m = bpy.data.materials.new(name); m.use_nodes = True; m["rxt_up"] = 1
    nt = m.node_tree; b = nt.nodes["Principled BSDF"]; c = kit.rgb(col)
    b.inputs["Base Color"].default_value = c; b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    if coat:
        b.inputs["Coat Weight"].default_value = coat; b.inputs["Coat Roughness"].default_value = 0.1
    if sss:
        b.inputs["Subsurface Weight"].default_value = 1.0; b.inputs["Subsurface Scale"].default_value = sss
        b.inputs["Subsurface Radius"].default_value = (1.0, 0.45, 0.25)
    if sheen:
        b.inputs["Sheen Weight"].default_value = sheen; b.inputs["Sheen Roughness"].default_value = 0.45
    if emit:
        b.inputs["Emission Color"].default_value = c; b.inputs["Emission Strength"].default_value = emit
    if bump:
        tc = nt.nodes.new("ShaderNodeTexCoord"); n = nt.nodes.new("ShaderNodeTexNoise")
        n.inputs["Scale"].default_value = scale; n.inputs["Detail"].default_value = 4
        nt.links.new(tc.outputs["Object"], n.inputs["Vector"])
        bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = bump; bp.inputs["Distance"].default_value = 0.004
        nt.links.new(n.outputs["Fac"], bp.inputs["Height"]); nt.links.new(bp.outputs["Normal"], b.inputs["Normal"])
    return m


def vmat(name, rough=0.5, sss=0.0, coat=0.0, bump=0.0, scale=300.0):
    """Colour painted on the vertices (attribute 'col'), roughness from 'rgh' when there is one."""
    m = mat("808080", rough, name=name, sss=sss, coat=coat, bump=bump, scale=scale)
    nt = m.node_tree; b = nt.nodes["Principled BSDF"]
    a = nt.nodes.new("ShaderNodeAttribute"); a.attribute_name = "col"
    nt.links.new(a.outputs["Color"], b.inputs["Base Color"])
    return m


def paint(me, fn):
    """fn(co) -> hex-like linear rgb; stored as a point colour attribute."""
    at = me.color_attributes.get("col") or me.color_attributes.new("col", "FLOAT_COLOR", "POINT")
    for i, v in enumerate(me.vertices):
        c = fn(v.co); at.data[i].color = (c[0], c[1], c[2], 1.0)


def mixc(a, b, u):
    return [x + (y - x) * u for x, y in zip(a[:3], b[:3])]


# ---------------------------------------------------------------- shapes
def obj(name, bm, m, loc=(0, 0, 0), parent=None, smooth=True):
    bm.normal_update(); me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    for p in me.polygons:
        p.use_smooth = smooth
    if m:
        me.materials.append(m)
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
    o.location = loc; o.parent = parent
    return o


def empty(loc=(0, 0, 0), parent=None, name="e", scale=None):
    o = kit.empty(loc, name); o.parent = parent
    if scale:
        o.scale = scale
    return o


def ellipsoid(bm, c, r, seg=32, rot=None):
    M = Matrix.Translation(V(c)) @ (rot.to_matrix().to_4x4() if rot else Matrix()) @ Matrix.Diagonal((*r, 1))
    bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=seg // 2, radius=1, matrix=M)


def sweep(bm, pts, radii, n=16, caps=True):
    """A round tube through pts with a radius at each; capped with balls."""
    pts = [V(p) for p in pts]; rings = []; up = V((0.31, 0.57, 0.76)).normalized()
    for i, p in enumerate(pts):
        d = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
        a = d.cross(up).normalized(); b = d.cross(a)
        rings.append([bm.verts.new(p + (a * math.cos(t) + b * math.sin(t)) * radii[i]) for t in (math.tau * k / n for k in range(n))])
    for r0, r1 in zip(rings, rings[1:]):
        for k in range(n):
            bm.faces.new((r0[k], r0[(k + 1) % n], r1[(k + 1) % n], r1[k]))
    if caps:
        for i in (0, -1):
            ellipsoid(bm, pts[i], (radii[i],) * 3, 16)
    else:
        bm.faces.new(rings[0][::-1]); bm.faces.new(rings[-1])


def bezier(p0, p1, p2, n=10):
    p0, p1, p2 = V(p0), V(p1), V(p2)
    return [p0.lerp(p1, t).lerp(p1.lerp(p2, t), t) for t in (i / (n - 1) for i in range(n))]


def fuse(o, voxel=0.004, smooth=8, factor=0.6):
    """Joins the overlapping forms of one mesh into one clean sculpted skin."""
    md = o.modifiers.new("remesh", "REMESH"); md.mode = "VOXEL"; md.voxel_size = voxel; md.use_smooth_shade = True
    sm = o.modifiers.new("smooth", "SMOOTH"); sm.iterations = smooth; sm.factor = factor
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(o.evaluated_get(dg))
    mats = list(o.data.materials); o.modifiers.clear(); o.data = me
    me.materials.clear()
    for m in mats:
        me.materials.append(m)
    for p in me.polygons:
        p.use_smooth = True
    return o


def lathe(name, prof, m, seg=64, flute=0, depth=0.0, loc=(0, 0, 0), flute_to=1e9):
    bm = bmesh.new(); rings = []
    for r, z in prof:
        ring = []
        for k in range(seg):
            a = math.tau * k / seg; q = 1 + (depth * (abs(math.cos(a * flute / 2)) - 0.6) if flute and z < flute_to else 0)
            ring.append(bm.verts.new((r * q * math.cos(a), r * q * math.sin(a), z)))
        rings.append(ring)
    for r0, r1 in zip(rings, rings[1:]):
        for k in range(seg):
            bm.faces.new((r0[k], r0[(k + 1) % seg], r1[(k + 1) % seg], r1[k]))
    return obj(name, bm, m, loc)


def box(name, c, size, m, bev=0.008, parent=None, rz=0.0):
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1, matrix=Matrix.Diagonal((*size, 1)))
    if bev:
        bmesh.ops.bevel(bm, geom=bm.edges[:], offset=min(bev, min(size) * 0.45), segments=3, profile=0.5, affect="EDGES", clamp_overlap=True)
    o = obj(name, bm, m, c, parent); o.rotation_euler.z = rz
    return o


def key(o, f, loc=None, rot=None, scale=None):
    if loc is not None:
        o.location = loc; o.keyframe_insert("location", frame=f)
    if rot is not None:
        o.rotation_euler = rot; o.keyframe_insert("rotation_euler", frame=f)
    if scale is not None:
        o.scale = scale; o.keyframe_insert("scale", frame=f)


def show(o, a, b):
    """Rendered on frames a..b-1 only."""
    kit.show_between(o, a, b)


SKIN = "BC845F"
EYE_R, EYE_SQ = 0.037, 0.62
CAM_POS, CAM_LOOK = V((0.05, -1.47, 1.40)), V((0.0, -0.13, 1.108))
NECK = V((0.0, 0.0, 1.02)); HEADC = V((0.0, -0.022, 0.150))          # head centre, from the neck
GLASS = V((-0.015, -0.33, 0.775))                                       # the chai glass stands here (table top 0.772)
TEA_Z = GLASS.z + 0.128

with D.place("table", exposure=0.0, bounds=None):
    # ============================================================ the room
    wall = L.surface("painted_plaster_wall", 1.6, tint="2F6D68")
    trim = mat("E9DFC8", 0.55)
    WY = 0.56
    wx0, wx1, wz0, wz1 = 0.23, 0.80, 0.98, 1.56                         # the window
    for x0, x1, z0, z1 in ((-1.6, wx0, -0.1, 2.6), (wx1, 1.6, -0.1, 2.6), (wx0, wx1, -0.1, wz0), (wx0, wx1, wz1, 2.6)):
        box("wall", ((x0 + x1) / 2, WY + 0.06, (z0 + z1) / 2), (x1 - x0, 0.12, z1 - z0), wall, bev=0)
    wood = L.surface("wood_peeling_paint_weathered", 0.8, tint="D9C7A0")
    for x in (wx0, (wx0 + wx1) / 2, wx1):
        box("frame", (x, WY - 0.005, (wz0 + wz1) / 2), (0.035, 0.05, wz1 - wz0 + 0.035), wood)
    for z in (wz0, wz1):
        box("frame", ((wx0 + wx1) / 2, WY - 0.005, z), (wx1 - wx0 + 0.035, 0.05, 0.035), wood)
    box("sill", ((wx0 + wx1) / 2, WY - 0.03, wz0 - 0.035), (wx1 - wx0 + 0.1, 0.11, 0.035), wood)
    iron = mat("17191A", 0.4, 0.6)
    for i in range(1, 7):
        x = wx0 + (wx1 - wx0) * i / 7
        kit.tube([(x, WY + 0.04, wz0), (x, WY + 0.04, wz1)], 0.0055, iron)
    for z in (1.16, 1.40):
        kit.tube([(wx0, WY + 0.035, z), (wx1, WY + 0.035, z)], 0.0055, iron)
    L.view("belfast_sunset_puresky", ((wx0 + wx1) / 2, WY + 0.75, 1.36), (1.6, 1.3), strength=0.9, yaw=35)
    for x_, z_, r_, c_ in ((0.34, 0.99, 0.17, "3F6B33"), (0.56, 1.06, 0.20, "4C7A38"), (0.30, 1.46, 0.09, "547F3A")):
        L.bush((x_, WY + 0.34, z_), r_, col=c_, seed=int(x_ * 100), leaves=900)
    # a curtain in soft folds at the window's right
    bm = bmesh.new(); nx, nz = 40, 14; vs = []
    for j in range(nz + 1):
        z = 0.80 + (1.68 - 0.80) * j / nz
        for i in range(nx + 1):
            u = i / nx; pinch = 1 - 0.35 * math.exp(-((z - 1.12) / 0.14) ** 2)
            x = 0.57 - 0.14 * pinch + 0.30 * u * pinch + 0.01 * math.sin(z * 9 + u * 3)
            vs.append(bm.verts.new((x, WY - 0.075 + 0.028 * math.sin(u * math.tau * 4.2) * (0.6 + 0.4 * pinch), z)))
    for j in range(nz):
        for i in range(nx):
            a = j * (nx + 1) + i; bm.faces.new((vs[a], vs[a + 1], vs[a + nx + 2], vs[a + nx + 1]))
    obj("curtain", bm, L.surface("rough_linen", 0.35, tint="D96C4A"))
    kit.tube([(0.16, WY - 0.08, 1.66), (0.95, WY - 0.08, 1.66)], 0.011, mat("B58A45", 0.35, 0.8))

    # a shelf of steel on the left
    plank = L.surface("dark_wood", 0.7)
    for z in (1.205, 0.90):
        box("shelf", (-0.45, WY - 0.075, z), (0.50, 0.15, 0.03), plank)
        for x in (-0.64, -0.27):
            box("bracket", (x, WY - 0.03, z - 0.05), (0.02, 0.06, 0.08), iron)
    steel = mat("CDD0D4", 0.22, 1.0)
    brass = mat("C9974A", 0.28, 1.0)

    def dabba(x, z, r, h, m=steel):
        lathe("dabba", [(0.001, 0), (r * 0.93, 0), (r, 0.008), (r, h - 0.02), (r * 1.04, h - 0.018), (r * 1.04, h - 0.004), (r * 0.9, h), (r * 0.25, h + 0.008), (0.012, h + 0.012), (0.016, h + 0.026), (0.001, h + 0.028)], m, loc=(x, WY - 0.08, z))

    def tumbler(x, z, m=steel):
        lathe("tumbler", [(0.001, 0), (0.024, 0), (0.033, 0.095), (0.036, 0.098), (0.031, 0.097), (0.023, 0.006), (0.001, 0.006)], m, loc=(x, WY - 0.09, z))
    dabba(-0.62, 1.22, 0.052, 0.13); dabba(-0.505, 1.22, 0.045, 0.098, brass); dabba(-0.40, 1.22, 0.038, 0.072); tumbler(-0.315, 1.22); tumbler(-0.245, 1.22)
    dabba(-0.58, 0.915, 0.062, 0.10, brass); tumbler(-0.47, 0.915); tumbler(-0.40, 0.915)
    L.prop("potted_plant_04", (-0.29, WY - 0.08, 0.915), s=1.0)
    L.prop("potted_plant_02", (-0.66, 0.24, 0.30), h=0.85)

    # the chair behind him
    L.prop("painted_wooden_chair_01", (0.0, 0.17, 0.12), h=0.97, tint="4A281A")

    # ============================================================ the table
    top_m = L.surface("wood_table_001", 0.9)
    box("table", (0.0, -0.475, 0.747), (1.34, 0.69, 0.045), top_m, bev=0.012)
    box("side_table", (-0.45, 0.12, 0.747), (0.34, 0.30, 0.045), top_m, bev=0.012)          # where the kettle stands
    box("apron", (0.0, -0.475, 0.69), (1.24, 0.60, 0.07), plank, bev=0.005)
    # a checked cloth mat under the glass
    bm = bmesh.new(); cw, cd, n = 0.56, 0.36, 28; vs = []
    for j in range(n + 1):
        for i in range(n + 1):
            vs.append(bm.verts.new((-cw / 2 + cw * i / n, -cd / 2 + cd * j / n, 0)))
    for j in range(n):
        for i in range(n):
            a = j * (n + 1) + i; fc = bm.faces.new((vs[a], vs[a + 1], vs[a + n + 2], vs[a + n + 1]))
            fc.material_index = ((i % 7 < 2) + (j % 7 < 2))
    cloth = obj("cloth", bm, None, (0.0, -0.40, 0.7715), smooth=False)
    for c in ("EFE3C8", "D98B6A", "B8432F"):
        cloth.data.materials.append(mat(c, 0.9, sheen=0.3, bump=0.3, scale=600))

    # ------------------------------------------------ cutting-chai glass
    gm = bpy.data.materials.new("chai_glass"); gm.use_nodes = True; gm["rxt_up"] = 1; gm["adapt_done"] = 1
    nt = gm.node_tree; nt.nodes.clear(); N, C = nt.nodes, nt.links.new
    tr = N.new("ShaderNodeBsdfTransparent"); gl = N.new("ShaderNodeBsdfGlossy"); gl.inputs["Roughness"].default_value = 0.04
    lw = N.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.22
    mr = N.new("ShaderNodeMapRange"); mr.inputs["To Min"].default_value = 0.04; mr.inputs["To Max"].default_value = 0.75
    C(lw.outputs["Facing"], mr.inputs["Value"]); tr.inputs["Color"].default_value = (0.93, 0.97, 0.96, 1)
    mx = N.new("ShaderNodeMixShader"); C(mr.outputs[0], mx.inputs[0]); C(tr.outputs[0], mx.inputs[1]); C(gl.outputs[0], mx.inputs[2])
    out = N.new("ShaderNodeOutputMaterial"); C(mx.outputs[0], out.inputs["Surface"])
    g = lathe("glass", [(0.047, 0.0), (0.050, 0.006), (0.0515, 0.03), (0.057, 0.09), (0.0625, 0.135), (0.066, 0.160), (0.0668, 0.166), (0.064, 0.168), (0.062, 0.163)],
              gm, seg=96, flute=16, depth=0.085, loc=GLASS, flute_to=0.115)
    g.visible_shadow = False
    kit.tube([(GLASS.x + 0.0655 * math.cos(a), GLASS.y + 0.0655 * math.sin(a), GLASS.z + 0.1665) for a in (math.tau * k / 24 for k in range(25))], 0.0022, mat("DDEBEA", 0.05, 0.6, name="glow_rim"))
    lathe("glassfoot", [(0.001, 0.0), (0.047, 0.0), (0.049, 0.008), (0.001, 0.009)], mat("9FBDB8", 0.05, 0.3), loc=GLASS)
    tea = mat("B06A32", 0.22, coat=0.3, name="milk_tea", sss=0.006)
    lathe("tea", [(0.001, 0.009), (0.045, 0.010), (0.0475, 0.03), (0.0528, 0.09), (0.0578, 0.128)], tea, seg=96, flute=16, depth=0.085, loc=GLASS, flute_to=0.115)
    lathe("teatop", [(0.0578, 0.128), (0.040, 0.1282), (0.022, 0.1278), (0.001, 0.1282)], tea, seg=96, loc=GLASS)
    lathe("foam", [(0.0575, 0.1284), (0.050, 0.1292), (0.044, 0.1284)], mat("D9A968", 0.5), seg=96, loc=GLASS)
    ripple_m = mat("D9A968", 0.3, name="ripple")
    ripples = []
    for k in range(2):
        ripples.append(lathe(f"ripple{k}", [(0.92, 0), (0.97, 0.022), (1.02, 0)], ripple_m, seg=48, loc=GLASS + V((0, 0, 0.1284))))

    # ------------------------------------------------ plate of biscuits, kettle
    def biscuit_mesh(name, wet=True):
        """A tea biscuit hanging from its top: crimped edge, two rows of pricked holes, the lower part soaked."""
        W, H, TH, nx, nz = 0.082, 0.150, 0.014, 40, 72
        bm = bmesh.new()
        def half(t):                                               # t: 0 top, 1 bottom
            e = min(t, 1 - t) * H; rc = 0.022
            w = W / 2 - (rc - math.sqrt(max(0.0, rc * rc - (rc - e) ** 2)) if e < rc else 0.0)
            return w * (1 + 0.035 * math.sin(t * H * math.tau / 0.0135))
        holes = [(sx * 0.018, -0.030 - 0.030 * k) for sx in (-1, 1) for k in range(4)]
        sides = []
        for sy in (-1, 1):
            grid = []
            for j in range(nz + 1):
                t = j / nz; z = 0.018 - H * t
                row = []
                for i in range(nx + 1):
                    u = i / nx * 2 - 1
                    x = u * half(t) if 0 < j < nz else u * half(t) * 0.985
                    ed = min(1 - abs(u), min(t, 1 - t) * H / (W / 2))
                    bulge = TH / 2 * (0.55 + 0.45 * ease(ed / 0.22))
                    if ed > 0.1 and abs(ed - 0.2) < 0.045:
                        bulge += 0.0011                           # a raised border
                    for hx, hz in holes:
                        d2 = ((x - hx) ** 2 + (z - hz) ** 2) / 0.0042 ** 2
                        bulge -= 0.0028 * math.exp(-d2)
                    row.append(bm.verts.new((x, sy * bulge, z)))
                grid.append(row)
            sides.append(grid)
            for j in range(nz):
                for i in range(nx):
                    q = (grid[j][i], grid[j][i + 1], grid[j + 1][i + 1], grid[j + 1][i])
                    bm.faces.new(q if sy > 0 else q[::-1])
        a, b = sides
        edge = lambda g: [g[0][i] for i in range(nx + 1)] + [g[j][nx] for j in range(1, nz + 1)] + [g[nz][i] for i in range(nx - 1, -1, -1)] + [g[j][0] for j in range(nz - 1, 0, -1)]
        ea, eb = edge(a), edge(b)
        for k in range(len(ea)):
            k1 = (k + 1) % len(ea); bm.faces.new((ea[k], ea[k1], eb[k1], eb[k]))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
        o = obj(name, bm, vmat("biscuit_m", 0.62, bump=0.5, scale=420))
        base, brown, pale, soak = kit.rgb("E2A552"), kit.rgb("A96324"), kit.rgb("EDBD6E"), kit.rgb("8A4E20")

        def col(co):
            ed = min(W / 2 - abs(co.x), 0.018 - co.z, co.z - (0.018 - H))
            c = mixc(brown, base, ease(ed / 0.014))
            c = mixc(c, pale, 0.5 + 0.5 * math.sin(co.x * 190 + math.sin(co.z * 130) * 2) * math.sin(co.z * 150))  if ed > 0.014 else c
            for hx, hz in holes:
                if (co.x - hx) ** 2 + (co.z - hz) ** 2 < 0.0047 ** 2:
                    c = list(brown[:3])
            if wet:
                line = -0.050 + 0.004 * math.sin(co.x * 260) + 0.003 * math.sin(co.x * 610)
                c = mixc(c, soak, ease((line - co.z) / 0.006) * 0.82)
            return c
        paint(o.data, col)
        return o

    plate = V((0.232, -0.42, 0.772))
    lathe("plate", [(0.001, 0.004), (0.085, 0.004), (0.098, 0.014), (0.104, 0.014), (0.100, 0.009), (0.086, 0.0), (0.001, 0.0)], steel, loc=plate)
    for k, (dx, dy, dz, rz) in enumerate(((-0.022, 0.0, 0.012, 0.5), (0.028, 0.012, 0.016, -0.7), (0.004, -0.008, 0.029, 1.35))):
        b = biscuit_mesh(f"spare{k}", wet=False); b.location = plate + V((dx, dy, dz)); b.rotation_euler = (math.pi / 2, 0, rz); b.scale = (0.82,) * 3
        # lying flat: shift so its middle is where it is put
        b.location += Matrix.Rotation(rz, 3, "Z") @ V((0, -0.047, 0))
    # near the lens: the sugar pot and its spoon
    s0 = V((-0.228, -0.50, 0.772))
    lathe("sugarpot", [(0.001, 0), (0.038, 0), (0.049, 0.016), (0.050, 0.040), (0.044, 0.058), (0.047, 0.062), (0.040, 0.063), (0.001, 0.056)], steel, loc=s0)
    lathe("sugar", [(0.040, 0.055), (0.026, 0.064), (0.001, 0.069)], mat("F4EFE6", 0.85, bump=0.8, scale=900), seg=48, loc=s0)
    kit.tube([s0 + V((0.004, -0.004, 0.060)), s0 + V((0.040, -0.012, 0.092)), s0 + V((0.072, -0.020, 0.104))], 0.0042, steel)
    # a steel kettle at the back
    k0 = V((-0.36, 0.14, 0.772))
    lathe("kettle", [(0.001, 0), (0.058, 0), (0.072, 0.02), (0.078, 0.06), (0.066, 0.11), (0.040, 0.135), (0.042, 0.142), (0.030, 0.150), (0.008, 0.156), (0.013, 0.172), (0.001, 0.176)], steel, loc=k0)
    bm = bmesh.new(); sweep(bm, bezier(k0 + V((0.062, 0, 0.05)), k0 + V((0.125, 0, 0.06)), k0 + V((0.135, 0, 0.14))), [0.018, 0.016, 0.015, 0.013, 0.012, 0.011, 0.010, 0.0095, 0.009, 0.0085], 12, caps=False); obj("spout", bm, steel)
    bm = bmesh.new(); sweep(bm, bezier(k0 + V((-0.055, 0, 0.12)), k0 + V((0, 0, 0.27)), k0 + V((0.055, 0, 0.12)), 14), [0.008] * 14, 10); obj("handle", bm, mat("1D1A18", 0.35))

    # ============================================================ him
    skin = vmat("skin", 0.56, sss=0.012, bump=0.12, scale=900)
    skin_flat = mat(SKIN, 0.56, sss=0.012, name="skin_flat", bump=0.12, scale=900)
    skin["adapt_done"] = skin_flat["adapt_done"] = 1                       # skin is not polished like a toy
    hair_m = mat("1C120E", 0.58, sheen=0.15)
    shirt = mat("A9CBE6", 0.85, sheen=0.35, bump=0.25, scale=700)
    shirt_d = mat("7FA8CC", 0.85, sheen=0.35, bump=0.3, scale=900)

    # ------------------------------------------------ torso
    body = empty((0, 0, 0), name="body")
    bm = bmesh.new()
    prof = [(0.62, 0.150, 0.092), (0.72, 0.146, 0.090), (0.82, 0.155, 0.095), (0.90, 0.178, 0.100), (0.945, 0.188, 0.096), (0.975, 0.168, 0.086), (0.998, 0.125, 0.072), (1.015, 0.070, 0.058), (1.022, 0.046, 0.046)]
    rings = []
    for z, rx, ry in prof:
        ring = []
        for k in range(48):
            a = math.tau * k / 48; c, s = math.cos(a), math.sin(a)
            ring.append(bm.verts.new((math.copysign(abs(c) ** 0.8, c) * rx, math.copysign(abs(s) ** 0.85, s) * ry, z)))
        rings.append(ring)
    for r0, r1 in zip(rings, rings[1:]):
        for k in range(48):
            bm.faces.new((r0[k], r0[(k + 1) % 48], r1[(k + 1) % 48], r1[k]))
    bm.faces.new(rings[0][::-1]); bm.faces.new(rings[-1])
    for sx in (-1, 1):
        ellipsoid(bm, (sx * 0.136, 0.0, 0.938), (0.064, 0.062, 0.056), 32)
    torso = obj("torso", bm, shirt, parent=body)
    fuse(torso, 0.006, 6, 0.6)
    kit.tube([(0.050 * math.cos(a), 0.050 * math.sin(a), 1.019 - 0.006 * max(0, -math.sin(a))) for a in (math.tau * k / 20 for k in range(21))], 0.0085, shirt_d).parent = body
    bm = bmesh.new(); sweep(bm, [(0, -0.002, 0.985), (0, -0.004, 1.05), (0, -0.006, 1.09)], [0.043, 0.040, 0.041], 24, caps=False); obj("neck", bm, skin_flat, parent=body)

    # ------------------------------------------------ head
    neck = empty(NECK, name="neckj")
    head = empty(HEADC, neck, "head")

    def head_point(d):
        x, y, z = d
        rx, ry, rz = 0.138, 0.134, 0.152
        if z < 0:
            k = (-z) ** 2
            rx *= 1 - 0.20 * k
            ry *= 1 - 0.06 * k
        cheek = 0.0
        for sx in (-1, 1):
            c = V((sx * 0.55, -0.72, -0.40)).normalized()
            cheek += math.exp(-(V(d) - c).length_squared / 0.16)
        chin = math.exp(-(V(d) - V((0, -0.55, -0.83)).normalized()).length_squared / 0.10)
        q = 1 + 0.055 * cheek + 0.035 * chin
        return V((x * rx * q, y * ry * q, z * rz))

    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=5, radius=1.0)
    for v in bm.verts:
        v.co = head_point(v.co.normalized())
    ellipsoid(bm, (0, -0.135, -0.030), (0.021, 0.022, 0.019), 32)                          # nose
    ellipsoid(bm, (0, -0.128, -0.008), (0.012, 0.016, 0.030), 24)                          # its bridge
    for sx in (-1, 1):
        ellipsoid(bm, (sx * 0.012, -0.133, -0.037), (0.011, 0.011, 0.009), 16)
        ellipsoid(bm, (sx * 0.137, 0.008, -0.012), (0.020, 0.024, 0.037), 24, Euler((0, sx * 0.15, sx * -0.35)))     # ears
    hd = obj("headskin", bm, skin, parent=head)
    fuse(hd, 0.0032, 6, 0.55)
    base, blush, lipc, stub = kit.rgb(SKIN), kit.rgb("C9604C"), kit.rgb("A24E46"), kit.rgb("8E5F48")

    def skin_col(co):
        c = list(base[:3])
        for sx in (-1, 1):
            c = mixc(c, blush, 0.55 * math.exp(-((co - V((sx * 0.078, -0.106, -0.047))).length / 0.030) ** 2))
            c = mixc(c, blush, 0.45 * math.exp(-((co - V((sx * 0.146, -0.002, -0.012))).length / 0.022) ** 2))
        c = mixc(c, blush, 0.45 * math.exp(-((co - V((0, -0.157, -0.033))).length / 0.020) ** 2))
        jaw = ease((-co.z - 0.075) / 0.035) * ease((-co.y - 0.02) / 0.06)
        return mixc(c, stub, 0.18 * jaw)
    paint(hd.data, skin_col)
    tree = BVHTree.FromPolygons([v.co.copy() for v in hd.data.vertices], [p.vertices[:] for p in hd.data.polygons])

    def surf(x, z, out=0.0):
        """The face's surface at (x, z), pushed out towards the front."""
        hit = tree.ray_cast(V((x, -0.6, z)), V((0, 1, 0)))
        y = hit[0].y if hit[0] is not None else -0.12
        return V((x, y - out, z))

    # ---- hair: a cap and swept locks, fused into one sculpted shape
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=5, radius=1.0)
    drop = []
    for v in bm.verts:
        d = v.co.normalized()
        p = head_point(d)
        front = max(0.0, -d.y)
        line = 0.80 * front ** 1.4 - 0.20 - 0.32 * max(0.0, d.y)                    # the hairline: high on the forehead, low at the back
        if abs(d.x) > 0.80 and d.y < 0.35:
            line = max(line, 0.16)
        if d.z < line:
            drop.append(v)
        v.co = p * (1.052 + 0.030 * max(0.0, d.z))
    bmesh.ops.delete(bm, geom=drop, context="VERTS")
    bmesh.ops.solidify(bm, geom=bm.faces[:], thickness=0.012)
    rng = np.random.default_rng(7)
    for i in range(11):                                                             # the quiff, swept up and to one side
        u = i / 10
        x0 = -0.085 + 0.17 * u
        p0 = V((x0, -0.092 + 0.03 * abs(u - 0.5), 0.119 - 0.035 * abs(u - 0.45)))
        p1 = V((x0 + 0.022, -0.138 + float(rng.uniform(-0.006, 0.006)), 0.188 + float(rng.uniform(-0.006, 0.010)) - 0.06 * (u - 0.45) ** 2))
        p2 = V((x0 * 0.8 + 0.062, -0.040, 0.165 - 0.05 * (u - 0.5) ** 2))
        sweep(bm, bezier(p0, p1, p2, 10), [0.012, 0.019, 0.022, 0.023, 0.022, 0.020, 0.017, 0.013, 0.009, 0.005], 12)
    for i in range(16):                                                             # locks over the crown
        a = i / 16 * math.tau; r = 0.55
        d = V((math.cos(a) * r, math.sin(a) * r * 0.9 + 0.18, 0.80)).normalized()
        p0 = head_point(d) * 1.08
        d2 = V((math.cos(a) * 0.95, math.sin(a) * 0.85 + 0.35, 0.28)).normalized()
        p2 = head_point(d2) * 1.07
        if d2.y < -0.35:
            continue
        p1 = head_point((d + d2).normalized()) * 1.17
        sweep(bm, bezier(p0 + V((0.012, 0, 0.008)), p1, p2, 9), [0.014, 0.022, 0.025, 0.025, 0.023, 0.019, 0.015, 0.011, 0.006], 12)
    hair = obj("hair", bm, hair_m, parent=head)
    fuse(hair, 0.0038, 3, 0.45)

    # ---- eyes: ball, iris that looks, lids that close
    white = mat("F6F2EC", 0.16, coat=0.4, emit=0.06)
    iris_m = mat("4A2414", 0.1, coat=0.5, emit=0.04); iris_r = mat("7A4320", 0.1, coat=0.5, emit=0.08)
    black = mat("080606", 0.08, coat=0.6); spark = mat("FFFFFF", 0.2, emit=2.5, name="glow_spark")
    lid_m = mat("BA825D", 0.6, sss=0.012, name="lid_m"); lash = mat("23130E", 0.5); lid_m["adapt_done"] = 1
    low_m = mat("C9946E", 0.6, sss=0.012, name="low_m", emit=0.035); low_m["adapt_done"] = 1     # no dark rings under the eyes

    def cap(r, ang, m, parent, name):
        """A dome of a sphere facing -y, out to ang degrees from the front."""
        bm = bmesh.new(); n, k = 40, 8; prev = [bm.verts.new((0, -r, 0))]
        for j in range(1, k + 1):
            t = math.radians(ang) * j / k
            ring = [bm.verts.new((r * math.sin(t) * math.cos(a), -r * math.cos(t), r * math.sin(t) * math.sin(a))) for a in (math.tau * i / n for i in range(n))]
            for i in range(n):
                bm.faces.new((prev[0], ring[(i + 1) % n], ring[i]) if len(prev) == 1 else (prev[i], prev[(i + 1) % n], ring[(i + 1) % n], ring[i]))
            prev = ring
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
        return obj(name, bm, m, parent=parent)

    def lid(parent, upper):
        """Half a shell over the eyeball, with a lash line along the upper one's edge; turning it opens and closes."""
        r = EYE_R * 1.075; j_ = empty(parent=parent, name="lidj")
        bm = bmesh.new(); n, k = 40, 12; rings = []
        for j in range(k + 1):
            el = math.radians(90 * j / k) * (1 if upper else -1)
            rings.append([bm.verts.new((r * math.cos(el) * math.cos(a), r * math.cos(el) * math.sin(a), r * math.sin(el))) for a in (math.tau * i / n for i in range(n))])
        for a, b in zip(rings, rings[1:]):
            for i in range(n):
                bm.faces.new((a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
        obj("lid", bm, lid_m if upper else low_m, parent=j_)
        if upper:
            o = kit.tube([(r * 1.012 * math.cos(a), r * 1.012 * math.sin(a), 0.0) for a in (math.pi * (1.06 + 0.88 * i / 14) for i in range(15))], 0.0036, lash); o.parent = j_
        return j_

    eyes = []
    for sx in (-1, 1):
        c = V((sx * 0.054, -0.108, 0.012))
        root = empty(c, head, "eye", scale=(1.0, EYE_SQ, 1.0))
        bm = bmesh.new(); ellipsoid(bm, (0, 0, 0), (EYE_R,) * 3, 40); obj("eyeball", bm, white, parent=root)
        gaze = empty(parent=root, name="gaze")
        cap(EYE_R * 1.008, 34, iris_m, gaze, "iris"); cap(EYE_R * 1.016, 25, iris_r, gaze, "iris2"); cap(EYE_R * 1.024, 17, black, gaze, "pupil")
        bm = bmesh.new(); ellipsoid(bm, (-0.0090, -0.0345, 0.0082), (0.0052, 0.0022, 0.0052), 16); obj("spark", bm, spark, parent=gaze)
        bm = bmesh.new(); ellipsoid(bm, (0.0078, -0.0351, -0.0078), (0.0026, 0.0016, 0.0026), 12); obj("spark2", bm, spark, parent=gaze)
        eyes.append(dict(c=c, root=root, gaze=gaze, up=lid(root, True), low=lid(root, False), side=sx))

    # ---- brows
    brows = []
    for sx in (-1, 1):
        cx, cz = sx * 0.055, 0.063
        e = empty(surf(cx, cz, 0.0), head, "brow")
        pts = []
        for i in range(9):
            u = i / 8 * 2 - 1
            x = cx + u * 0.034; z = cz + 0.008 * (1 - u * u) - 0.002 * u * sx
            pts.append(surf(x, z, 0.007) - e.location)
        bm = bmesh.new()
        rad = [0.0052, 0.0072, 0.0086, 0.0092, 0.0092, 0.0088, 0.0078, 0.0062, 0.004]
        sweep(bm, pts, rad if sx > 0 else rad[::-1], 10)
        o = obj("browm", bm, hair_m, parent=e); fuse(o, 0.0022, 2, 0.5)
        brows.append(dict(e=e, base=e.location.copy(), side=sx))

    # ---- mouths: one shown at a time
    lip = mat("7A2F2A", 0.4); inside = mat("3A0F10", 0.5); tongue_m = mat("E0666C", 0.35, coat=0.3, sss=0.004)

    def stroke(pts, rads, m, name):
        bm = bmesh.new(); sweep(bm, pts, rads, 10); return obj(name, bm, m, parent=head)

    def line(x0, x1, zf, n=11, out=0.0022):
        return [surf(x0 + (x1 - x0) * i / (n - 1), zf(i / (n - 1)), out) for i in range(n)]

    taper = [0.0024, 0.0036, 0.0044, 0.0048, 0.0050, 0.0050, 0.0050, 0.0048, 0.0044, 0.0036, 0.0024]
    mouths = {}
    # concentrating: a pressed line with the tongue poking out of one corner
    a = stroke(line(-0.030, 0.026, lambda u: -0.079 + 0.004 * math.sin(u * math.pi) - 0.004 * u), taper, lip, "m_t")
    p = surf(0.020, -0.088, 0.006)
    bm = bmesh.new(); ellipsoid(bm, p, (0.015, 0.010, 0.0125), 24, Euler((0.3, 0.35, 0.0))); b = obj("tongue", bm, tongue_m, parent=head)
    mouths["tongue"] = [a, b]
    # held breath: a small tight O
    ring = [surf(0.013 * math.cos(t), -0.082 + 0.012 * math.sin(t), 0.0028) for t in (math.tau * i / 20 for i in range(21))]
    a = stroke(ring, [0.0038] * 21, lip, "m_o")
    bm = bmesh.new(); ellipsoid(bm, surf(0, -0.082, 0.0005), (0.012, 0.004, 0.011), 24); b = obj("m_oin", bm, inside, parent=head)
    mouths["o"] = [a, b]
    # quietly smug: one corner up, a dimple
    a = stroke(line(-0.032, 0.040, lambda u: -0.080 - 0.008 * math.sin(u * math.pi * 0.85) + 0.020 * max(0, u - 0.45) ** 1.5 / 0.41), taper, lip, "m_s")
    b = stroke([surf(0.040, -0.062, 0.002), surf(0.045, -0.068, 0.002), surf(0.047, -0.075, 0.002)], [0.0018, 0.0028, 0.0018], lip, "dimple")
    mouths["smirk"] = [a, b]

    # ---- sweat beads that the cloth takes off
    sweat_m = mat("CFE9FF", 0.02, 0.4, coat=1.0, name="sweat", emit=0.12)
    beads = []
    for x, z, a_, b_ in ((0.016, 0.082, 1.6, 3.15), (0.104, 0.030, 2.0, 3.72), (-0.103, 0.026, 2.45, 4.95)):
        p = surf(x, z, 0.0055)
        bm = bmesh.new(); ellipsoid(bm, (0, 0, 0), (0.0074, 0.0064, 0.0096), 20)
        for v in bm.verts:
            if v.co.z > 0:
                v.co.z *= 1.9; q = max(0.15, 1 - v.co.z / 0.017); v.co.x *= q; v.co.y *= q
        o = obj("bead", bm, sweat_m, p, head); show(o, T(a_), T(b_))
        for k_, s_ in enumerate((0.2, 0.55, 0.85, 1.12, 1.0)):              # it swells out of the skin
            key(o, T(a_) + k_ * 2, scale=(s_,) * 3)
        key(o, T(b_) - 1, loc=p + V((0, -0.001, -0.008))); key(o, T(a_) + 8, loc=p)      # and creeps down

    # ------------------------------------------------ arms (keyframed curves) and hands
    def limb(name, m, radii):
        c = bpy.data.curves.new(name, "CURVE"); c.dimensions = "3D"; c.bevel_depth = 1.0; c.bevel_resolution = 6; c.use_fill_caps = True; c.resolution_u = 16
        s = c.splines.new("BEZIER"); s.bezier_points.add(len(radii) - 1)
        for p, r in zip(s.bezier_points, radii):
            p.radius = r; p.handle_left_type = p.handle_right_type = "FREE"
        o = bpy.data.objects.new(name, c); bpy.context.scene.collection.objects.link(o); c.materials.append(m)
        return o

    def set_limb(o, f, pts):
        sp = o.data.splines[0].bezier_points
        for i, p in enumerate(sp):
            prev, nxt = pts[max(i - 1, 0)], pts[min(i + 1, len(pts) - 1)]
            d = (nxt - prev)
            d = d.normalized() if d.length > 1e-6 else V((0, 0, 1))
            l0 = (pts[i] - prev).length * 0.33; l1 = (nxt - pts[i]).length * 0.33
            p.co = pts[i]; p.handle_left = pts[i] - d * l0; p.handle_right = pts[i] + d * l1
            for a in ("co", "handle_left", "handle_right"):
                p.keyframe_insert(a, frame=f)

    def ik(s, w, a, b, pole):
        d = w - s; dist = d.length
        dist_c = min(dist, (a + b) * 0.999); u = d.normalized()
        x = (a * a - b * b + dist_c * dist_c) / (2 * dist_c); h = math.sqrt(max(0.0, a * a - x * x))
        p = V(pole) - u * u.dot(V(pole))
        return s + u * (x * dist / dist_c) + p.normalized() * h

    class Arm:
        def __init__(self, name, shoulder, up, fore, pole, sleeve, skin_=skin_flat, long=False):
            self.s, self.a, self.b, self.pole, self.long = V(shoulder), up, fore, V(pole), long
            self.sleeve = limb(name + "_sl", sleeve, (0.050, 0.045, 0.040) if not long else (0.050, 0.044, 0.036))
            self.arm = limb(name + "_sk", skin_, (0.036, 0.034, 0.030, 0.022))
            self.cuff = None
            if not long:
                self.cuff = empty(name="cuff")
                kit.tube([(0.0405 * math.cos(t), 0.0405 * math.sin(t), 0.0) for t in (math.tau * i / 20 for i in range(21))], 0.0055, shirt_d).parent = self.cuff

        def key(self, f, wrist, shoulder=None):
            s = V(shoulder) if shoulder is not None else self.s
            w = V(wrist); e = ik(s, w, self.a, self.b, self.pole)
            mid_u = s.lerp(e, 0.55)
            set_limb(self.sleeve, f, [s, mid_u, s.lerp(e, 0.86)] if not self.long else [s, e, e.lerp(w, 0.62)])
            set_limb(self.arm, f, [mid_u, e, e.lerp(w, 0.45), w])
            if self.cuff:
                q = (e - s).to_track_quat("Z", "Y")
                key(self.cuff, f, loc=s.lerp(e, 0.85), rot=q.to_euler())

    def hand(name, fingers, palm, m=skin_flat, voxel=0.0026):
        """A hand sculpted from finger chains (points, radii) and a palm (centre, radii, turn), fused."""
        bm = bmesh.new()
        for c, r, rot in palm:
            ellipsoid(bm, c, r, 24, Euler(rot))
        for pts, rads in fingers:
            fine, fr = [], []
            for i in range(len(pts) - 1):
                for k in range(5):
                    fine.append(V(pts[i]).lerp(V(pts[i + 1]), k / 5)); fr.append(rads[i] + (rads[i + 1] - rads[i]) * k / 5)
            fine.append(V(pts[-1])); fr.append(rads[-1])
            sweep(bm, fine, fr, 14)
        o = obj(name, bm, m)
        fuse(o, voxel, 4, 0.5)
        return o

    # the dipping hand: thumb and finger pinch the biscuit at the origin, the little finger lifted like a surgeon's
    pinch = hand("pinch", [
        (((-0.068, 0.000, -0.020), (-0.038, -0.020, -0.018), (-0.002, -0.0175, -0.004)), (0.0175, 0.0135, 0.0105)),
        (((-0.066, 0.012, 0.026), (-0.030, 0.022, 0.034), (-0.002, 0.0170, 0.006)), (0.0160, 0.0125, 0.0100)),
        (((-0.068, 0.030, 0.016), (-0.036, 0.048, 0.024), (-0.018, 0.048, 0.000)), (0.0145, 0.0115, 0.0095)),
        (((-0.076, 0.038, 0.000), (-0.048, 0.064, 0.008), (-0.034, 0.068, -0.014)), (0.0140, 0.0110, 0.0090)),
        (((-0.084, 0.036, -0.014), (-0.060, 0.064, -0.002), (-0.038, 0.082, 0.026)), (0.0130, 0.0100, 0.0082)),
    ], [((-0.078, 0.012, 0.000), (0.032, 0.032, 0.034), (0, 0, 0)), ((-0.102, 0.010, -0.002), (0.029, 0.027, 0.027), (0, 0, 0))])
    PINCH_WRIST = V((-0.100, 0.009, -0.002))

    # the free hand, palm down, fingers pointing forward (-y); origin at the wrist
    flat = hand("flat", [
        (((0.010 - 0.031, -0.022, -0.002), (-0.045, -0.052, -0.012), (-0.050, -0.074, -0.016)), (0.0165, 0.0125, 0.0105)),
        (((-0.018, -0.050, 0.004), (-0.022, -0.090, 0.004), (-0.024, -0.118, -0.006)), (0.0135, 0.0115, 0.0095)),
        (((0.001, -0.054, 0.006), (0.001, -0.097, 0.006), (0.001, -0.128, -0.005)), (0.0140, 0.0118, 0.0097)),
        (((0.020, -0.050, 0.004), (0.023, -0.090, 0.003), (0.025, -0.119, -0.007)), (0.0133, 0.0112, 0.0093)),
        (((0.036, -0.042, 0.000), (0.043, -0.072, -0.001), (0.047, -0.095, -0.010)), (0.0122, 0.0103, 0.0086)),
    ], [((0.002, -0.030, 0.000), (0.038, 0.040, 0.019), (0, 0, 0)), ((0.000, -0.002, 0.000), (0.029, 0.030, 0.025), (0, 0, 0))])

    arm_r = Arm("armr", (-0.150, 0.000, 0.940), 0.215, 0.205, (-1.0, 0.25, -0.55), shirt)
    arm_l = Arm("arml", (0.150, 0.000, 0.940), 0.215, 0.205, (1.0, 0.15, -0.6), shirt)

    # ------------------------------------------------ mum's hand with the folded cloth
    mum_skin = mat("B87450", 0.45, sss=0.012, name="mum_skin")
    kurta = mat("B23A6A", 0.8, sheen=0.4, bump=0.3, scale=800)
    gold = mat("E8B64A", 0.22, 1.0)
    mum = empty(name="mumhand")
    # local: the cloth's pressing face at the origin, the wrist off to +x
    mh = hand("mumh", [
        (((0.092, -0.010, -0.020), (0.060, -0.026, -0.030), (0.030, -0.024, -0.026)), (0.0155, 0.0120, 0.0100)),
        (((0.085, -0.020, 0.014), (0.048, -0.030, 0.016), (0.016, -0.028, 0.008)), (0.0135, 0.0110, 0.0090)),
        (((0.092, -0.002, 0.026), (0.058, -0.006, 0.034), (0.024, -0.008, 0.028)), (0.0135, 0.0110, 0.0090)),
        (((0.096, 0.016, 0.014), (0.066, 0.022, 0.020), (0.038, 0.020, 0.016)), (0.0130, 0.0105, 0.0088)),
    ], [((0.092, -0.002, 0.000), (0.033, 0.026, 0.032), (0, 0, 0)), ((0.122, 0.000, -0.002), (0.028, 0.022, 0.023), (0, 0, 0))], m=mum_skin)
    mh.parent = mum
    towel = mat("F4F1EA", 0.95, sheen=0.5, bump=0.5, scale=500)
    bm = bmesh.new()                                    # the folded pad between her fingers
    bmesh.ops.create_cube(bm, size=1, matrix=Matrix.Diagonal((0.040, 0.040, 0.078, 1)))
    bmesh.ops.bevel(bm, geom=bm.edges[:], offset=0.017, segments=5, profile=0.55, affect="EDGES")
    cl = obj("napkin", bm, towel, (0.024, -0.002, -0.004), mum)
    fuse(cl, 0.0035, 3, 0.5)
    for sy, drop_, lean in ((-0.012, 0.056, 0.014), (0.012, 0.042, -0.008)):     # its loose ends, hanging in folds
        bm = bmesh.new(); vs = []; nx_, nz_ = 14, 12
        for j in range(nz_ + 1):
            u = j / nz_
            for i in range(nx_ + 1):
                a = i / nx_ - 0.5
                wdt = 0.040 + 0.046 * u ** 0.7
                vs.append(bm.verts.new((0.030 + a * wdt + lean * u, sy + 0.009 * u * math.sin(i / nx_ * math.tau * 2.2), -0.020 - drop_ * u * (1 - 0.35 * abs(a + lean * 12)))))
        for j in range(nz_):
            for i in range(nx_):
                k_ = j * (nx_ + 1) + i; bm.faces.new((vs[k_], vs[k_ + 1], vs[k_ + nx_ + 2], vs[k_ + nx_ + 1]))
        bmesh.ops.solidify(bm, geom=bm.faces[:], thickness=0.003)
        o = obj("towel_end", bm, towel, parent=mum)
        o.data.materials.append(mat("C8413A", 0.9))
        for p_ in o.data.polygons:
            zs = sum(o.data.vertices[i].co.z for i in p_.vertices) / len(p_.vertices)
            frac = (-0.020 - zs) / drop_
            if 0.62 < frac < 0.72 or 0.80 < frac < 0.86:
                p_.material_index = 1
    bangles = []
    for i, (dx, m_) in enumerate(((0.130, gold), (0.141, mat("C22B3A", 0.15, coat=1.0)), (0.152, gold))):
        t = kit.tube([(dx, 0.0285 * math.cos(a), 0.0285 * math.sin(a) - 0.002) for a in (math.tau * k / 24 for k in range(25))], 0.0042, m_); t.parent = mum
    mum_arm = limb("mum_arm", mum_skin, (0.021, 0.027, 0.033))
    mum_sleeve = limb("mum_sl", kurta, (0.038, 0.048, 0.058))

    # ------------------------------------------------ the biscuit in his fingers
    bis = biscuit_mesh("biscuit")
    bis.shape_key_add(name="Basis")
    droop = bis.shape_key_add(name="droop", from_mix=False)
    zb, bend, soft = -0.040, math.radians(82), 0.042          # a limp fold just below the fingers
    path, px, pz = [(0.0, 0.0, 0.0)], 0.0, zb                   # (angle, x, z) of the middle line, 1 mm apart
    path = [(0.0, 0.0, zb)]
    for i in range(1, 121):
        th = bend * ease(i * 0.001 / soft)
        px -= math.sin(th) * 0.001; pz -= math.cos(th) * 0.001       # sags towards local -x
        path.append((th, px, pz))
    for i, v in enumerate(bis.data.vertices):
        co = v.co
        if co.z < zb:
            s_ = (zb - co.z) * 1000; j = min(119, int(s_)); u_ = s_ - j
            th, cx, cz = (path[j][k] + (path[j + 1][k] - path[j][k]) * u_ for k in range(3))
            droop.data[i].co = V((cx + co.x * math.cos(th), co.y, cz - co.x * math.sin(th)))
        else:
            droop.data[i].co = co

    drip_m = mat("A8632F", 0.08, coat=1.0, name="drip", sss=0.004)
    drips = []
    for k in range(2):
        bm = bmesh.new(); ellipsoid(bm, (0, 0, 0), (0.0085, 0.0085, 0.013), 20)
        for v in bm.verts:
            if v.co.z > 0:
                v.co.z *= 1.7; q = max(0.2, 1 - v.co.z / 0.022); v.co.x *= q; v.co.y *= q
        drips.append(obj(f"drip{k}", bm, drip_m))

    # ------------------------------------------------ steam: soft ribbons rising off the chai
    from PIL import Image, ImageDraw, ImageFilter
    sim = Image.new("L", (256, 512), 0); dr = ImageDraw.Draw(sim)
    for x0, ph, wdt, al in ((96, 0.0, 16, 190), (150, 2.4, 12, 150), (126, 4.1, 8, 120)):
        pts = [(x0 + 30 * math.sin(y / 62 + ph) * (1 - y / 700), y) for y in range(20, 500, 6)]
        dr.line(pts, fill=al, width=wdt, joint="curve")
    sim = sim.filter(ImageFilter.GaussianBlur(11))
    a_ = np.asarray(sim, np.float32) * np.clip(np.sin(np.linspace(0, math.pi, 512)), 0, 1)[:, None] ** 0.8
    rgba = np.zeros((512, 256, 4), np.uint8); rgba[..., :3] = 255; rgba[..., 3] = np.clip(a_, 0, 255).astype(np.uint8)
    spath = os.path.join(tempfile.gettempdir(), "rxt_chai_steam.png"); Image.fromarray(rgba).save(spath + ".tmp.png"); os.replace(spath + ".tmp.png", spath)
    simg = bpy.data.images.load(spath)
    steam = []
    for k in range(2):
        m = bpy.data.materials.new(f"card_steam{k}"); m.use_nodes = True; m["rxt_up"] = 1; m["adapt_done"] = 1
        nt = m.node_tree; nt.nodes.clear(); N, C = nt.nodes, nt.links.new
        tx = N.new("ShaderNodeTexImage"); tx.image = simg; tx.extension = "CLIP"
        uv = N.new("ShaderNodeTexCoord"); mp = N.new("ShaderNodeMapping"); C(uv.outputs["UV"], mp.inputs["Vector"]); C(mp.outputs[0], tx.inputs["Vector"])
        em = N.new("ShaderNodeEmission"); em.inputs["Color"].default_value = (1.0, 0.93, 0.86, 1); em.inputs["Strength"].default_value = 0.85
        tr = N.new("ShaderNodeBsdfTransparent"); mu = N.new("ShaderNodeMath"); mu.operation = "MULTIPLY"; C(tx.outputs["Alpha"], mu.inputs[0]); mu.inputs[1].default_value = 0.24
        mx = N.new("ShaderNodeMixShader"); C(mu.outputs[0], mx.inputs[0]); C(tr.outputs[0], mx.inputs[1]); C(em.outputs[0], mx.inputs[2])
        o_ = N.new("ShaderNodeOutputMaterial"); C(mx.outputs[0], o_.inputs["Surface"])
        bm = bmesh.new(); uvl = bm.loops.layers.uv.new("UVMap")
        q = [bm.verts.new((x, 0, z)) for x, z in ((-0.050, 0), (0.050, 0), (0.050, 0.155), (-0.050, 0.155))]
        fc = bm.faces.new(q)
        for lp, c in zip(fc.loops, ((0, 0), (1, 0), (1, 1), (0, 1))):
            lp[uvl].uv = c
        o = obj(f"steam{k}", bm, m, GLASS + V((0.022 * (1 if k else -1), 0.012, 0.150)))
        o.visible_shadow = False; o.visible_diffuse = False; o.visible_glossy = False
        steam.append((o, mp))

    # ============================================================ light
    w = bpy.data.worlds.new("room"); S.world = w; w.use_nodes = True
    bg = w.node_tree.nodes["Background"]; bg.inputs["Color"].default_value = kit.rgb("80747A"); bg.inputs["Strength"].default_value = 0.8

    def area(loc, at, watts, col, size):
        o = kit.area("l", loc, at, watts, col, size); return o
    area((-1.05, -0.95, 1.85), (0, -0.1, 1.1), 17.0, "FFEBD8", 0.55)        # the warm evening light from the side
    area((0.95, -1.15, 1.20), (0, -0.1, 1.05), 6.5, "D2E2FF", 1.3)          # the room's cool bounce
    area((0.55, 0.36, 1.55), (-0.05, -0.05, 1.15), 9.0, "FFB877", 0.28)     # the low sun through the window: a rim
    area((-0.62, 0.10, 1.75), (0.02, 0.0, 1.20), 5.0, "FFDDB8", 0.25)       # and on the other shoulder
    area((-0.05, -0.55, 2.00), (-0.55, 0.56, 1.05), 4.0, "FFE0C0", 0.5)     # spill on the shelf wall
    area((0.62, 0.0, 1.9), (0.40, 0.56, 1.0), 2.0, "FFD2A4", 0.4)           # spill on the curtain

    # ============================================================ the acting, frame by frame
    DIP = V((-0.022, -0.330, 0.976))
    PRESENT = V((-0.138, -0.315, 1.042))
    for f in range(1, FRAMES + 1):
        t = (f - 1) / 30
        breath = math.sin(t * math.tau * 0.3)
        hold = 1 - ease((t - 1.6) / 0.6)                                  # the gentle dip-dip at the start, then stock still
        shake = ease((t - 3.9) / 0.8) * (1 - ease((t - 4.85) / 0.1))       # nerves just before the lift
        dipz = 0.010 * math.sin(t * math.tau * 1.25) * hold + 0.0016 * math.sin(t * 61) * shake
        lift = ease((t - 4.85) / 0.30)
        out = ease((t - 5.08) / 0.42)
        P = DIP + V((0, 0, dipz))
        P = P.lerp(V((-0.034, -0.332, 1.068)), lift).lerp(PRESENT + V((0, 0, 0.004 * math.sin(t * 2.3))), out)
        beta = math.radians(-78) * ease((t - 5.05) / 0.45)
        if t > 5.5:
            beta += math.radians(3.0) * math.sin((t - 5.5) * 13) * math.exp(-(t - 5.5) * 3.2)
        sag = 0.0 if t < 5.0 else ease((t - 5.05) / 0.4) * (1 + 0.28 * math.sin((t - 5.45) * 14) * math.exp(-max(0, t - 5.45) * 3.5) * (t > 5.45))
        sag += 0.06 * ease((t - 6.2) / 1.2)
        brot = Euler((0, beta, 0))
        key(bis, f, loc=P, rot=brot)
        droop.value = min(1.2, sag); droop.keyframe_insert("value", frame=f)
        hrot = Euler((0, math.radians(-10) * out + math.radians(-6) * lift * (1 - out), 0))
        key(pinch, f, loc=P, rot=hrot)
        arm_r.key(f, P + hrot.to_matrix() @ PINCH_WRIST)

        # free hand: on the table, then "steady...", then back down
        rest, steady = V((0.185, -0.185, 0.798)), V((0.130, -0.275, 0.945))
        up = track(f, [(1.9, 0.0), (2.45, 1.0), (5.15, 1.0), (5.8, 0.0)])
        Wl = rest.lerp(steady, up) + V((0, 0, 0.004 * math.sin(t * 9) * up * (t > 4.0)))
        lrot = Euler((math.radians(-13) * up, math.radians(-8) * up, math.radians(-14) * (1 - up) + math.radians(-8) * up))
        key(flat, f, loc=Wl, rot=lrot)
        arm_l.key(f, Wl + lrot.to_matrix() @ V((0.0, -0.006, 0.0)))

        # head
        pitch = track(f, [(0.0, 11), (1.9, 12), (2.6, 14), (4.55, 14), (4.85, 16), (5.15, 8), (5.35, 7), (5.8, -2), (6.55, -2), (6.72, 4), (6.95, -3)])
        yaw = track(f, [(0.0, -7), (4.85, -8), (5.2, -12), (5.75, 4)])
        roll = track(f, [(0.0, 3), (2.4, -3), (3.05, -3), (3.2, -7), (3.45, -3), (3.62, -3), (3.76, -7), (4.0, -3), (5.3, -2), (5.9, 7)])
        hz = track(f, [(0.0, 0.0), (1.9, 0.0), (2.6, -0.014), (4.85, -0.018), (5.25, -0.006), (5.8, -0.004)])
        hrot_e = Euler((math.radians(pitch + 0.6 * breath), math.radians(roll), math.radians(yaw)), "XYZ")
        key(neck, f, loc=NECK + V((0, 0, hz * 0.6 + 0.0022 * breath)), rot=hrot_e)
        key(body, f, loc=(0, 0, 0.0022 * breath))
        NM = Matrix.Translation(NECK + V((0, 0, hz * 0.6))) @ hrot_e.to_matrix().to_4x4() @ Matrix.Translation(HEADC)

        # eyes: on the biscuit, then straight into the lens
        to_cam = ease((t - 5.42) / 0.16)
        blink = max(0.0, 1 - abs(t - 1.35) / 0.085, 1 - abs(t - 6.25) / 0.17)
        upper = track(f, [(0.0, 28), (1.9, 28), (2.6, 21), (4.45, 20), (4.75, 40), (5.05, 48), (5.4, 34), (5.75, 11), (7.5, 11)])
        lower = track(f, [(0.0, -38), (2.6, -31), (4.45, -30), (4.8, -46), (5.05, -50), (5.4, -42), (5.75, -32)])
        upper = upper + (-40 - upper) * blink
        lower = lower + (-30 - lower) * blink * 0.5
        NMi = NM.inverted()
        for ey in eyes:
            look_b = NMi @ (P + V((0.01, 0, -0.04)))
            look_c = NMi @ CAM_POS
            tgt = look_b.lerp(look_c, to_cam)
            d = (tgt - ey["c"]).normalized()
            d = V((d.x, d.y / EYE_SQ, d.z)).normalized()
            ex = max(-0.34, min(0.42, math.asin(max(-1, min(1, -d.z)))))          # + looks down
            ez = max(-0.36, min(0.36, math.atan2(d.x, -d.y)))
            if to_cam < 0.01 and 2.9 < t < 4.4:
                ez += 0.0                                                             # never looks away, mum or no mum
            key(ey["gaze"], f, rot=(ex, 0, ez))
            key(ey["up"], f, rot=(math.radians(-upper), 0, 0))
            key(ey["low"], f, rot=(math.radians(-lower), 0, 0))

        # brows: knotted in concentration, shot up at the lift, one raised at the end
        for b in brows:
            sx = b["side"]
            dz = track(f, [(0.0, -0.006), (2.6, -0.010), (4.6, -0.008), (5.0, 0.016), (5.35, 0.010), (5.8, 0.018 if sx > 0 else -0.006)])
            tl = track(f, [(0.0, 13), (2.6, 17), (4.6, -8), (5.0, -12), (5.35, 0), (5.8, -7 if sx > 0 else 9)])     # + = inner end down
            key(b["e"], f, loc=b["base"] + V((0, -0.002 if dz > 0.01 else 0, dz)), rot=(0, math.radians(-tl * sx), 0))

        # the cloth
        rest_m, on1 = V((0.55, -0.25, 1.205)), None
        contact = NM @ (surf(0.088, 0.078, 0.018))
        near = contact + V((0.045, -0.012, 0.0))
        u = track(f, [(2.55, 0.0), (3.02, 1.0), (4.05, 1.0), (4.55, 0.0)])
        press = max(0.0, 1 - abs(t - 3.14) / 0.14, 1 - abs(t - 3.70) / 0.14)
        second = ease((t - 3.3) / 0.3)
        M = rest_m.lerp(near.lerp(contact, press) + V((0.004, 0, -0.028 * second)), u)
        mrot = Euler((0, math.radians(-12) + math.radians(8) * press, math.radians(-4)))
        key(mum, f, loc=M, rot=mrot)
        wr = M + mrot.to_matrix() @ V((0.128, 0, -0.002))
        el = wr + V((0.20, -0.02, -0.085)); sh = el + V((0.24, 0.05, -0.03))
        set_limb(mum_arm, f, [wr, wr.lerp(el, 0.45), el])
        set_limb(mum_sleeve, f, [wr.lerp(el, 0.42), el, sh])
        # drips fall off the soaked end
        for k, (o, t0) in enumerate(zip(drips, (5.02, 6.35))):
            if k == 0:
                start = V((GLASS.x + 0.004, GLASS.y - 0.004, 0.975))
                g_ = max(0.0, t - t0); z = start.z - 2.4 * g_ * g_
                key(o, f, loc=(start.x, start.y, z), scale=(1, 1, 1) if t >= t0 and z > TEA_Z else (0, 0, 0))
            else:
                tip = P + brot.to_matrix() @ V((-0.040, 0, -0.103))
                g_ = max(0.0, t - 6.75); grow = ease((t - t0) / 0.4)
                pos = tip + V((0, 0, -0.012 * grow - 2.6 * g_ * g_))
                key(o, f, loc=pos, scale=(grow,) * 3 if t >= t0 and pos.z > 0.79 else (0, 0, 0))
        # ripples: while dipping, and where the drip lands
        for k, o in enumerate(ripples):
            if t < 1.9:
                ph = (t * 1.25 + k * 0.5) % 1.0; s_ = 0.024 + 0.030 * ph; a_ = (1 - ph) * hold
            else:
                ph = (t - 5.23 - k * 0.16) / 0.7; s_ = 0.010 + 0.044 * max(0, ph); a_ = (1 - ph) if 0 < ph < 1 else 0.0
            key(o, f, scale=(s_, s_, s_ * a_) if a_ > 0.02 else (0, 0, 0))
        for k, (o, mp) in enumerate(steam):
            mp.inputs["Location"].default_value = (0.06 * math.sin(t * 1.7 + k * 2.1), -((t * 0.23 + k * 0.5) % 1.0) * 0.35 + 0.12, 0)
            mp.inputs["Location"].keyframe_insert("default_value", frame=f)
            key(o, f, rot=(0, math.radians(3.0 * math.sin(t * 2.1 + k * 1.7)), 0), scale=(1 + 0.15 * math.sin(t * 1.3 + k), 1, 1 + 0.08 * math.sin(t * 1.9 + k * 3)))

    # ---- which mouth shows
    for name, objs_ in mouths.items():
        for o in objs_:
            prev = None
            for f in range(1, FRAMES + 1):
                t = (f - 1) / 30
                now = "tongue" if t < 4.62 else "o" if t < 5.55 else "smirk"
                on = now == name
                if on != prev:
                    prev = on
                    for pth in ("hide_render", "hide_viewport"):
                        setattr(o, pth, not on); o.keyframe_insert(pth, frame=f)

D.shot(0.0, 7.5, "table", (0.0, -0.13, 1.0), size="medium", move="dolly_in", amount=0.22, ease="inout",
       pos=tuple(CAM_POS), look=tuple(CAM_LOOK), lens=41, fstop=0.75, focus=(0.0, -0.20, 1.10), note="one held clip")
D.finish(); adapt.ready(D)

# ---------------------------------------------------------------- the words, on from the first frame
ov = Overlay(S, font="clean", col="FFFFFF", outline=0.13, outline_col="14100E", shadow=0.75)
ov.text("People who never lose a biscuit", start=1, y=0.122, size=0.0335, pop=False)
ov.text("in their chai are born surgeons", start=1, y=0.161, size=0.0335, pop=False)
ov.text("according to a study", start=1, y=0.200, size=0.0335, pop=False)
ov.text("I just made up", start=1, y=0.239, size=0.0335, pop=False)

render.run(S, ov, render.cli())
