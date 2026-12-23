"""Survive the month, aboard a tiny submarine: Dadi charges Mr. Fino rent that turns into his emergency money.
Places: the open sea (opening skid), a riveted bunk cabin, a brass control room, a flooding engine room,
the sea again at a peach sunrise. Everything is computed from the frame number with fixed seeds.
"""
import os, sys, math, random
SKILL = os.environ.get("STYLE_SKILL", os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, SKILL)
import bpy, bmesh
import numpy as np
from mathutils import Vector, Matrix, Euler
import kit, photo, render, film, inked
import setlib as L
from typography import Overlay

FRAMES = 750                                   # 25.0 s
F = film.Director.frame
kit.reset(seed=23)
S = render.setup(frames=FRAMES)
inked.look(warmth=0.16, contrast=1.2)
D = film.Director(S, FRAMES)
OPEN = inked.opening()                          # "vehicle": the submarine surfaces and skids in

CRIMSON, CREAM, KRAFT = "A33327", "EFE3C8", "B8895A"
HAIR_DADI = dict(hair="bun", hair_col="#D8D3CC", outfit="saree", outfit_col="#D0912F", accent_col="#7A2630",
                 glasses=True, bindi=True)


# ------------------------------------------------------------------ materials
def brass():   return inked._noise_mat("brass", "B58B47", 0.3, metal=1.0, var=0.14, scale=6)
def dkmetal(): return inked._noise_mat("dkmetal", "2E2B28", 0.45, metal=0.7, var=0.1, scale=8)
def pl(col, rough=0.55, metal=0.0): return photo.plain(col, rough, metal)


# ------------------------------------------------------------------ mesh helpers
def mesh_obj(name, verts, faces, mats, midx=None, smooth=False):
    me = bpy.data.meshes.new(name); me.from_pydata(verts, [], faces)
    for m in (mats if isinstance(mats, (list, tuple)) else [mats]):
        me.materials.append(m)
    if midx is not None:
        me.polygons.foreach_set("material_index", np.array(midx, np.int32))
    if smooth:
        me.shade_smooth()
    me.update(calc_edges=True)
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
    return o


def torus(loc, R, r, m, rot=(0, 0, 0), maj=48, mn=12):
    """A smooth ring built as plain mesh data: the operator version slows down as the scene grows."""
    V = [((R + r * math.cos(b)) * math.cos(a), (R + r * math.cos(b)) * math.sin(a), r * math.sin(b))
         for a in (math.tau * i / maj for i in range(maj)) for b in (math.tau * j / mn for j in range(mn))]
    Fa = [(i * mn + j, ((i + 1) % maj) * mn + j, ((i + 1) % maj) * mn + (j + 1) % mn, i * mn + (j + 1) % mn)
          for i in range(maj) for j in range(mn)]
    o = mesh_obj("ring", V, Fa, m, smooth=True); o.location = loc; o.rotation_euler = rot
    return o


def empty(loc=(0, 0, 0), name="e"):
    return kit.empty(loc, name)


def parent(objs, p):
    for o in objs:
        if o.parent is None:
            o.parent = p
    return p


def group(fn, loc=(0, 0, 0), rz=0.0):
    """Everything fn() builds (at the origin) parented to one empty at loc."""
    before = set(bpy.data.objects); fn(); new = [o for o in bpy.data.objects if o not in before]
    e = empty(loc, "grp"); parent(new, e); e.rotation_euler = (0, 0, rz)
    return e


def key_loc(o, f, v):
    o.location = v; o.keyframe_insert("location", frame=f)


def key_rot(o, f, v):
    o.rotation_euler = v; o.keyframe_insert("rotation_euler", frame=f)


def hide_until(o, f):
    for c in [o, *o.children_recursive]:
        for fr, h in ((1, f > 1), (max(1, f), False)):
            c.hide_render = h; c.hide_viewport = h
            c.keyframe_insert("hide_render", frame=fr); c.keyframe_insert("hide_viewport", frame=fr)


def show(o, f0, f1=None):
    for c in [o, *o.children_recursive]:
        marks = [(1, f0 > 1), (f0, False)] + ([(f1, True)] if f1 else [])
        for fr, h in marks:
            c.hide_render = h; c.hide_viewport = h
            c.keyframe_insert("hide_render", frame=fr); c.keyframe_insert("hide_viewport", frame=fr)


# ------------------------------------------------------------------ the submarine
HULL = [(-2.25, 0.03), (-2.12, 0.16), (-1.75, 0.40), (-1.2, 0.60), (-0.5, 0.71), (0.5, 0.74), (1.3, 0.70),
        (1.8, 0.58), (2.1, 0.40), (2.26, 0.20), (2.32, 0.02)]
ZC, DECK = 0.22, 0.99


def radius(x):
    for (x0, r0), (x1, r1) in zip(HULL, HULL[1:]):
        if x0 <= x <= x1:
            return r0 + (r1 - r0) * (x - x0) / (x1 - x0)
    return 0.0


def submarine():
    """A detailed tiny submarine facing +x: riveted lacquered hull, brass portholes, open conning tower,
    periscope, planked deck with a rail, nose lamp, fins and a turning propeller."""
    rig = empty(name="sub_rig"); body = empty(name="sub_body"); body.parent = rig
    before = set(bpy.data.objects)
    paint, band, keel = inked.car_paint(CRIMSON), inked.car_paint(CREAM), inked.car_paint("5E241C")
    seg = 64; xs = []
    for (x0, r0), (x1, r1) in zip(HULL, HULL[1:]):
        for k in range(5):
            xs.append(x0 + (x1 - x0) * k / 5)
    xs.append(HULL[-1][0])
    V, Fa, M = [], [], []
    for x in xs:
        r = radius(x)
        V += [(x, r * math.cos(math.tau * k / seg), ZC + r * math.sin(math.tau * k / seg)) for k in range(seg)]
    for i in range(len(xs) - 1):
        for k in range(seg):
            a, b = i * seg + k, i * seg + (k + 1) % seg
            Fa.append((a, b, b + seg, a + seg))
            z = math.sin(math.tau * (k + 0.5) / seg)
            M.append(1 if -0.04 < z < 0.19 else 2 if z <= -0.04 else 0)
    mesh_obj("hull", V, Fa, [paint, band, keel], M, smooth=True)
    br, dk = brass(), dkmetal()
    # plate seams and their rivets
    riv = inked.ball((0, 0, -80), 0.017, br, sub=2)
    for x in (-1.55, -0.85, -0.05, 0.8, 1.55):
        r = radius(x)
        torus((x, 0, ZC), r + 0.002, 0.009, dk, rot=(0, math.pi / 2, 0), maj=64, mn=6)
        for k in range(30):
            a = math.tau * (k + 0.5) / 30
            for dx in (-0.045, 0.045):
                kit.instance(riv, (x + dx, (radius(x + dx) + 0.006) * math.cos(a), ZC + (radius(x + dx) + 0.006) * math.sin(a)))
    # portholes, warm inside
    glow = inked.glass_glow("FFD08A", 1.6)
    for x in (-1.2, -0.45, 0.4, 1.18):
        for s in (-1, 1):
            a = math.radians(19); r = radius(x)
            c = Vector((x, s * r * math.cos(a), ZC + r * math.sin(a))); n = Vector((0, s * math.cos(a), math.sin(a)))
            rot = n.to_track_quat("Z", "Y").to_euler()
            inked.cyl(c + n * 0.004, 0.11, 0.05, glow, rot=rot, verts=32)
            torus(c + n * 0.035, 0.125, 0.032, br, rot=rot, maj=40, mn=10)
            inked.box(c + n * 0.033, (0.23, 0.016, 0.016), br, rot=rot, bevel=0.3)
            inked.box(c + n * 0.033, (0.016, 0.23, 0.016), br, rot=rot, bevel=0.3)
            for k in range(8):
                q = rot.to_matrix() @ Vector((math.cos(k * math.pi / 4) * 0.165, math.sin(k * math.pi / 4) * 0.165, 0.008))
                kit.instance(riv, c + q)
    # planked deck
    wood = [inked.dark_wood("7A5236"), inked.dark_wood("8A6242"), inked.dark_wood("6B452C")]
    for k in range(7):
        y = -0.42 + k * 0.14
        inked.box((0.55, y, DECK - 0.035), (2.55 - 0.3 * abs(k - 3) / 3, 0.132, 0.07), wood[(k * 2) % 3], bevel=0.12, seg=2)
    for s in (-1, 1):
        inked.box((0.55, s * 0.5, DECK - 0.06), (2.3, 0.05, 0.09), br, bevel=0.25)
    # low rail on the far side and the bow
    for x in (0.25, 0.75, 1.25, 1.75):
        inked.cyl((x, 0.47, DECK + 0.2), 0.016, 0.4, br, verts=10)
        inked.ball((x, 0.47, DECK + 0.41), 0.028, br, sub=2)
    photo.cable([(0.25, 0.47, DECK + 0.39), (0.75, 0.47, DECK + 0.39), (1.25, 0.47, DECK + 0.39), (1.75, 0.47, DECK + 0.39)], 0.009, m=br, sag=0.02)
    # conning tower: an open oval the captain stands in
    n = 56; V, Fa, M = [], [], []
    cx, a_, b_ = -0.72, 0.6, 0.43
    rows = [(DECK - 0.4, 1.06), (DECK - 0.02, 1.03), (DECK + 0.02, 1.0), (DECK + 0.5, 0.97), (DECK + 0.6, 0.97), (DECK + 0.71, 0.97), (DECK + 0.71, 0.86), (DECK - 0.1, 0.86)]
    for z, g in rows:
        V += [(cx + a_ * g * math.cos(math.tau * k / n), b_ * g * math.sin(math.tau * k / n), z) for k in range(n)]
    for i in range(len(rows) - 1):
        for k in range(n):
            a, b = i * n + k, i * n + (k + 1) % n
            Fa.append((a, b, b + n, a + n)); M.append(1 if i == 3 else 2 if i >= 6 else 0)
    mesh_obj("tower", V, Fa, [paint, band, keel], M, smooth=False)
    for z, r_ in ((DECK + 0.715, 0.025), (DECK + 0.49, 0.012), (DECK + 0.03, 0.02)):
        t = torus((cx, 0, z), a_ * 0.975, r_, br, maj=72, mn=8); t.scale = (1, b_ / a_, 1)
    for k in range(20):
        a = math.tau * k / 20
        kit.instance(riv, (cx + a_ * 1.0 * math.cos(a), b_ * 1.0 * math.sin(a), DECK + 0.12))
    # life ring on the camera side of the tower
    lr = Vector((cx + 0.02, -b_ - 0.04, DECK + 0.27))
    torus(lr, 0.17, 0.045, pl(CREAM, 0.5), rot=(math.pi / 2, 0, 0), maj=40, mn=12)
    for k in range(4):
        a = k * math.pi / 2 + math.pi / 4
        torus(lr, 0.17, 0.0465, pl("B23A2C", 0.5), rot=(math.pi / 2, 0, 0), maj=40, mn=12) if False else None
        inked.box(lr + Vector((math.cos(a) * 0.17, -0.004, math.sin(a) * 0.17)), (0.07, 0.1, 0.1), pl("B23A2C", 0.45), rot=(0, -a, 0), bevel=0.4)
    # periscope
    px = cx - 0.42
    inked.cyl((px, 0.12, DECK + 0.95), 0.04, 1.75, br, verts=20)
    inked.cyl((px, 0.12, DECK + 1.2), 0.055, 0.12, dk, verts=20)
    inked.box((px + 0.08, 0.12, DECK + 1.83), (0.24, 0.11, 0.11), br, bevel=0.35)
    inked.cyl((px + 0.21, 0.12, DECK + 1.83), 0.045, 0.03, inked.glass_glow("BFF3FF", 1.0), rot=(0, math.pi / 2, 0), verts=20)
    # nose lamp
    inked.ball((2.3, 0, ZC + 0.08), 0.13, br, scale=(0.7, 1, 1))
    inked.cyl((2.39, 0, ZC + 0.08), 0.1, 0.03, inked.glass_glow("FFF1C8", 2.5), rot=(0, math.pi / 2, 0), verts=32)
    torus((2.4, 0, ZC + 0.08), 0.11, 0.018, br, rot=(0, math.pi / 2, 0))
    # tail fins and dive planes
    for rot in ((0, 0, 0), (math.pi / 2, 0, 0)):
        inked.box((-1.95, 0, ZC), (0.46, 0.04, 1.22), paint, rot=rot, bevel=0.35)
    for s in (-1, 1):
        inked.box((1.45, s * 0.74, ZC + 0.1), (0.34, 0.3, 0.035), paint, bevel=0.35)
    parent([o for o in bpy.data.objects if o not in before], body)
    before = set(bpy.data.objects)
    inked.ball((0, 0, 0), 0.09, br, scale=(1.4, 1, 1))
    for k in range(4):
        a = k * math.pi / 2
        inked.box((0, math.cos(a) * 0.23, math.sin(a) * 0.23), (0.035, 0.34, 0.15), br, rot=(a, 0, 0.35), bevel=0.45)
    prop = empty((-2.36, 0, ZC), "prop"); parent([o for o in bpy.data.objects if o not in before and o is not prop], prop); prop.parent = body
    for f in range(1, FRAMES + 1, 2):
        key_rot(prop, f, (f * 0.9, 0, 0))
    return dict(rig=rig, body=body, prop=prop)


def aboard(c, sub, x, y=0.0, z=DECK):
    """Stand a cutout on the submarine."""
    c.g.parent = sub["body"]; c.base = Vector((x, y, z)); c.g.location = c.base; c.parent = sub


def foam_mat():
    m = bpy.data.materials.get("foam")
    if m:
        return m
    m = bpy.data.materials.new("foam"); m.use_nodes = True; m["rxt_up"] = 1; nt = m.node_tree; N, C = nt.nodes, nt.links.new
    b = N["Principled BSDF"]; b.inputs["Base Color"].default_value = kit.rgb("DDEDEA"); b.inputs["Roughness"].default_value = 0.5
    g = N.new("ShaderNodeNewGeometry"); z = N.new("ShaderNodeTexNoise"); z.inputs["Scale"].default_value = 9; z.inputs["Detail"].default_value = 6; z.inputs["Roughness"].default_value = 0.75
    C(g.outputs["Position"], z.inputs["Vector"])
    tc = N.new("ShaderNodeTexCoord"); ln = N.new("ShaderNodeVectorMath"); ln.operation = "DISTANCE"; C(tc.outputs["Generated"], ln.inputs[0]); ln.inputs[1].default_value = (0.5, 0.5, 0.0)
    soft = N.new("ShaderNodeMapRange"); soft.inputs["From Min"].default_value = 0.2; soft.inputs["From Max"].default_value = 0.5; soft.inputs["To Min"].default_value = 1; soft.inputs["To Max"].default_value = 0; C(ln.outputs["Value"], soft.inputs["Value"])
    r = N.new("ShaderNodeMapRange"); r.inputs["From Min"].default_value = 0.48; r.inputs["From Max"].default_value = 0.64; C(z.outputs["Fac"], r.inputs["Value"])
    mu = N.new("ShaderNodeMath"); mu.operation = "MULTIPLY"; C(r.outputs[0], mu.inputs[0]); C(soft.outputs[0], mu.inputs[1]); C(mu.outputs[0], b.inputs["Alpha"])
    return m


def foam(x, y, sx, sy, rz=0.0, z=0.012):
    o = kit.plane((x, y, z), (sx, sy), foam_mat()); o.rotation_euler = (0, 0, rz); o.visible_shadow = False
    return o


def droplets(origin, f, n, speed, spread, up, rng, mat, life=18, size=0.017, floor=0.0):
    """Water flung up at frame f: ballistic drops, then gone."""
    proto = bpy.data.objects.get("drop_proto_" + mat.name)
    out = []
    for i in range(n):
        o = inked.ball((0, 0, -60), 1.0, mat, sub=1) if proto is None or i == 0 else kit.instance(out[0], (0, 0, -60))
        out.append(o)
        r = rng.uniform(size * 0.45, size * 1.3); o.scale = (r, r, r * 2.4)
        a = rng.uniform(0, math.tau); sp = speed * rng.uniform(0.3, 1.0)
        v = Vector((math.cos(a) * sp * spread, math.sin(a) * sp * spread, up * rng.uniform(0.4, 1.2)))
        p0 = Vector(origin) + Vector((rng.uniform(-0.2, 0.2), rng.uniform(-0.15, 0.15), 0))
        key_loc(o, max(0, f - 1), (0, 0, -60))
        for k in range(life + 1):
            t = k / 30; p = p0 + v * t + Vector((0, 0, -4.9 * t * t))
            key_loc(o, f + k, p if p.z > floor else Vector((0, 0, -60)))
        key_loc(o, f + life + 1, (0, 0, -60))
    return out


def water_mat_drop():
    return inked._noise_mat("waterdrop", "E4F6F8", 0.12, var=0.02, trans=0.55)


# ------------------------------------------------------------------ small props
def coin_gold():
    return inked._noise_mat("coingold", "E2A93C", 0.24, metal=1.0, var=0.08, scale=9)


def coin(loc, r=0.045, rot=(0, 0, 0)):
    o = inked.cyl(loc, r, r * 0.24, coin_gold(), rot=rot, verts=28, bevel=0.3)
    for s_ in (-1, 1):                                         # a raised rim on both faces
        t = torus((0, 0, s_ * r * 0.13), r * 0.72, r * 0.07, coin_gold(), maj=28, mn=6)
        t.parent = o
    return o


def envelope():
    """The month's money: a fat kraft envelope with coins peeking out. Origin where it is gripped."""
    def build():
        k = pl("C79D66", 0.75)
        inked.box((0, 0, 0.02), (0.3, 0.025, 0.19), k, bevel=0.2)
        inked.box((0, -0.016, 0.075), (0.28, 0.006, 0.006), pl("8A6438", 0.7), rot=(0, 0.0, 0), bevel=0.2)
        for s in (-1, 1):
            inked.box((s * 0.068, -0.016, 0.047), (0.15, 0.005, 0.005), pl("8A6438", 0.7), rot=(0, s * -0.38, 0), bevel=0.2)
        for i, x in enumerate((-0.09, -0.02, 0.06, 0.1)):
            coin((x, 0.005, 0.125 + 0.012 * (i % 2)), 0.045, (math.pi / 2, 0, 0))
    return group(build)


def rent_tin():
    def build():
        br = brass()
        inked.cyl((0, 0, 0.0), 0.095, 0.17, br, verts=32)
        inked.cyl((0, 0, 0.095), 0.104, 0.025, br, verts=32)
        inked.box((0, 0, 0.112), (0.09, 0.016, 0.008), dkmetal(), bevel=0.2)
        torus((0, 0, -0.03), 0.096, 0.008, dkmetal())
        torus((0, 0, 0.05), 0.096, 0.006, dkmetal())
    return group(build)


def wallet():
    def build():
        le = pl("5A3022", 0.55); dark = pl("22110C", 0.8)
        for s in (-1, 1):
            inked.box((s * 0.085, 0, 0), (0.165, 0.025, 0.2), le, rot=(0, 0, s * 0.25), bevel=0.3)
            inked.box((s * 0.08, -0.017 + 0.0, 0.0), (0.13, 0.006, 0.15), dark, rot=(0, 0, s * 0.25), bevel=0.2)
    return group(build)


def pizza_box(loc, rz=0.0, open_=False, s=1.0):
    def build():
        k = L.surface("plywood", 0.7, tint=KRAFT, keep=0.2, relief=0.3, coords="object", name="kraftbox")
        inked.box((0, 0, 0.03), (0.44, 0.44, 0.06), k, bevel=0.08, seg=2)
        if open_:
            inked.box((0, 0.27, 0.23), (0.44, 0.03, 0.42), k, rot=(-0.25, 0, 0), bevel=0.2, seg=2)
            inked.cyl((0, 0, 0.065), 0.195, 0.016, pl("C98A3E", 0.7), verts=36)
            inked.cyl((0, 0, 0.076), 0.17, 0.012, pl("E8B23E", 0.55), verts=36)
            for k_ in range(9):
                a = k_ * 2.4; rr = 0.05 + 0.1 * ((k_ * 7) % 9) / 9
                inked.cyl((math.cos(a) * rr, math.sin(a) * rr, 0.086), 0.028, 0.008, pl("9E2F22", 0.5), verts=16)
        else:
            inked.box((0, 0, 0.0605), (0.43, 0.43, 0.004), pl("E9E0CB", 0.7), bevel=0.1, seg=1)
            inked.cyl((0, 0, 0.064), 0.13, 0.003, pl("B23A2C", 0.6), verts=36, bevel=0.0)
            inked.cyl((0, 0, 0.0655), 0.095, 0.003, pl("E9E0CB", 0.7), verts=36, bevel=0.0)
            inked.cyl((0, 0, 0.067), 0.04, 0.003, pl("B23A2C", 0.6), verts=24, bevel=0.0)
    e = group(build, loc, rz); e.scale = (s, s, s)
    return e


def pizza_slice():
    def build():
        v = [(-0.11, 0, 0.1), (0.11, 0, 0.1), (0.0, 0, -0.16)]
        V = v + [(x, 0.028, z) for x, _, z in v]
        mesh_obj("slice", V, [(0, 1, 2), (5, 4, 3), (0, 3, 4, 1), (1, 4, 5, 2), (2, 5, 3, 0)], pl("EBB33F", 0.5))
        inked.cyl((0, 0.012, 0.11), 0.028, 0.23, pl("B9792F", 0.65), rot=(0, math.pi / 2, 0), verts=16)
        for x, z in ((-0.04, 0.05), (0.045, 0.02), (0.0, -0.05)):
            inked.cyl((x, -0.004, z), 0.027, 0.006, pl("9E2F22", 0.5), rot=(math.pi / 2, 0, 0), verts=16)
    return group(build)


def cake(loc):
    def build():
        inked.cyl((0, 0, 0.01), 0.2, 0.015, brass(), verts=40)
        inked.cyl((0, 0, 0.085), 0.16, 0.135, pl("EBCFA4", 0.6), verts=48)
        inked.cyl((0, 0, 0.165), 0.166, 0.03, pl("D4677A", 0.35), verts=48)
        torus((0, 0, 0.085), 0.161, 0.012, pl("F6EEDC", 0.4))
        for k in range(18):
            a = math.tau * k / 18
            inked.ball((math.cos(a) * 0.163, math.sin(a) * 0.163, 0.147 - 0.014 * ((k * 5) % 4)), 0.019, pl("D4677A", 0.35), scale=(1, 1, 1.6), sub=2)
            inked.ball((math.cos(a) * 0.13, math.sin(a) * 0.13, 0.19), 0.017, pl("F6EEDC", 0.4), sub=2)
        for k, x in enumerate((-0.07, 0.0, 0.07)):
            y = 0.02 * (k % 2)
            inked.cyl((x, y, 0.23), 0.009, 0.1, pl("4FA3A8", 0.4), verts=10)
            fl = inked.ball((x, y, 0.3), 0.014, kit.glow("FFB23C", 14.0), scale=(1, 1, 1.9), sub=2)
            fl.visible_shadow = False
    e = group(build, loc)
    d = bpy.data.lights.new("candles", "POINT"); d.energy = 0.5; d.color = (1.0, 0.55, 0.2); d.shadow_soft_size = 0.05
    o = bpy.data.objects.new("candles", d); bpy.context.scene.collection.objects.link(o); o.location = Vector(loc) + Vector((0, -0.05, 0.36))
    return e


def screen_image(kind):
    """A phone screen drawn by the script: no words, no brands."""
    name = "screen_" + kind
    if name in bpy.data.images:
        return bpy.data.images[name]
    from PIL import Image, ImageDraw
    w, h = 300, 560
    im = Image.new("RGB", (w, h), (18, 24, 34)); d = ImageDraw.Draw(im)
    if kind == "sale":
        d.rectangle([0, 0, w, h], fill=(244, 232, 210))
        d.ellipse([30, 40, 270, 280], fill=(226, 86, 60))
        d.polygon([(55, 220), (75, 130), (125, 140), (165, 185), (245, 205), (258, 238), (240, 252), (60, 250)], fill=(250, 250, 248), outline=(30, 26, 32), width=6)
        for k in range(3):
            d.line([(110 + 22 * k, 158 + 14 * k), (132 + 22 * k, 148 + 16 * k)], fill=(30, 26, 32), width=6)
        d.line([(62, 236), (252, 236)], fill=(226, 86, 60), width=10)
        d.rounded_rectangle([40, 380, 260, 470], radius=45, fill=(34, 160, 92))
        d.line([(105, 405), (122, 405), (140, 442), (190, 442), (202, 414), (130, 414)], fill=(255, 255, 255), width=9, joint="curve")
        for x in (144, 184):
            d.ellipse([x - 7, 449, x + 7, 463], fill=(255, 255, 255))
    else:
        d.rectangle([0, 0, w, h], fill=(40, 118, 128))
        for j in range(3):
            for i in range(3):
                d.rounded_rectangle([40 + i * 80, 60 + j * 85, 100 + i * 80, 120 + j * 85], radius=14, fill=((232, 176, 62), (226, 100, 72), (244, 232, 210))[(i + j) % 3])
        if kind == "crack":
            rng = random.Random(4); c = (190, 210)
            for k in range(11):
                a = math.tau * k / 11 + rng.uniform(-.2, .2); p = c; pts = [p]
                for s in range(5):
                    p = (p[0] + math.cos(a + rng.uniform(-.5, .5)) * 55, p[1] + math.sin(a + rng.uniform(-.5, .5)) * 55); pts.append(p)
                d.line(pts, fill=(245, 250, 255), width=5)
                d.line([pts[1], pts[2]], fill=(10, 14, 20), width=3)
            d.ellipse([c[0] - 18, c[1] - 18, c[0] + 18, c[1] + 18], outline=(245, 250, 255), width=5)
        else:
            d.ellipse([70, 340, 230, 500], fill=(34, 160, 92))
            d.line([(105, 420), (138, 454), (200, 388)], fill=(255, 255, 255), width=20, joint="curve")
    img = bpy.data.images.new(name, w, h)
    px = np.ones((h, w, 4), np.float32); px[..., :3] = np.asarray(im, np.float32)[::-1] / 255
    img.pixels.foreach_set(px.ravel()); img.pack()
    return img


def screen_mat(kind, strength):
    name = f"scr_{kind}"
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    t = nt.nodes.new("ShaderNodeTexImage"); t.image = screen_image(kind)
    e = nt.nodes.new("ShaderNodeEmission"); e.inputs["Strength"].default_value = strength; nt.links.new(t.outputs["Color"], e.inputs["Color"])
    o = nt.nodes.new("ShaderNodeOutputMaterial"); nt.links.new(e.outputs[0], o.inputs["Surface"])
    kit.no_light_sampling(m)
    return m


def screen_quad(kind, w, h, y, strength):
    o = mesh_obj("screen", [(-w / 2, y, -h / 2), (w / 2, y, -h / 2), (w / 2, y, h / 2), (-w / 2, y, h / 2)], [(0, 1, 2, 3)], screen_mat(kind, strength))
    uv = o.data.uv_layers.new(name="UVMap"); uv.data.foreach_set("uv", [0, 0, 1, 0, 1, 1, 0, 1])
    return o


def phone(kind, s=1.0, strength=0.13):
    def build():
        inked.box((0, 0, 0), (0.19, 0.022, 0.36), pl("15161A", 0.25), bevel=0.45, seg=4)
        screen_quad(kind, 0.165, 0.31, -0.0125, strength)
    e = group(build); e.scale = (s, s, s)
    return e


def torpedo():
    def build():
        body = pl("8E9CA3", 0.3, 0.8)
        inked.cyl((0, 0, 0), 0.13, 0.7, body, rot=(0, math.pi / 2, 0), verts=28)
        inked.ball((0.35, 0, 0), 0.13, pl("C23A2A", 0.35), scale=(1.5, 1, 1))
        inked.ball((-0.35, 0, 0), 0.13, body, scale=(1.3, 0.85, 0.85))
        for a in range(4):
            inked.box((-0.46, math.cos(a * math.pi / 2) * 0.12, math.sin(a * math.pi / 2) * 0.12), (0.16, 0.015, 0.14), pl("C23A2A", 0.35), rot=(a * math.pi / 2 + math.pi / 2, 0, 0), bevel=0.3)
        for x in (-0.15, 0.15):
            torus((x, 0, 0), 0.132, 0.01, brass(), rot=(0, math.pi / 2, 0))
        photo.cable([(0.02, 0, 0.13), (0.06, -0.02, 0.24)], 0.004, m=dkmetal(), sag=0)
        inked.box((0.11, -0.02, 0.28), (0.2, 0.012, 0.12), pl("E8B23E", 0.45), rot=(0, -0.2, 0), bevel=0.3)
        inked.cyl((0.045, -0.028, 0.265), 0.016, 0.006, pl("5A2A22", 0.5), rot=(math.pi / 2, 0, 0))
    return group(build)


def fish(loc, s=1.0, col="0C2A30"):
    def build():
        m = pl(col, 0.6)
        inked.ball((0, 0, 0), 0.06, m, scale=(1.7, 0.25, 1), sub=2)
        mesh_obj("tail", [(-0.085, 0, 0), (-0.16, 0, 0.055), (-0.16, 0, -0.055)], [(0, 1, 2)], m)
    e = group(build, loc); e.scale = (s, s, s)
    return e


def sea_window_mat(name, strength):
    """Deep water seen through thick glass: lighter above, dark below, with slow light bands."""
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); N, C = nt.nodes, nt.links.new
    tc = N.new("ShaderNodeTexCoord"); sp = N.new("ShaderNodeSeparateXYZ"); C(tc.outputs["Generated"], sp.inputs[0])
    nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 3.0; nz.inputs["Detail"].default_value = 5; nz.inputs["Distortion"].default_value = 1.2
    mp = N.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (2.4, 0.6, 1.0); C(tc.outputs["Generated"], mp.inputs["Vector"]); C(mp.outputs[0], nz.inputs["Vector"])
    ad = N.new("ShaderNodeMath"); ad.operation = "MULTIPLY_ADD"; ad.inputs[1].default_value = 0.9; C(nz.outputs["Fac"], ad.inputs[0])
    y = N.new("ShaderNodeMath"); y.operation = "MULTIPLY_ADD"; y.inputs[1].default_value = 0.65; y.inputs[2].default_value = -0.3; C(sp.outputs["Y"], y.inputs[0]); C(y.outputs[0], ad.inputs[2])
    rp = N.new("ShaderNodeValToRGB"); e = rp.color_ramp.elements
    e[0].position, e[0].color = 0.2, kit.rgb("052027"); e[1].position, e[1].color = 0.95, kit.rgb("7FD6CE")
    mid = e.new(0.55); mid.color = kit.rgb("12606A")
    C(ad.outputs[0], rp.inputs["Fac"])
    em = N.new("ShaderNodeEmission"); em.inputs["Strength"].default_value = strength; C(rp.outputs["Color"], em.inputs["Color"])
    o = N.new("ShaderNodeOutputMaterial"); C(em.outputs[0], o.inputs["Surface"])
    kit.no_light_sampling(m)
    return m


def porthole(x, y, z, r=0.34, strength=0.2, seed=1, fishes=2):
    br = brass()
    d = kit.cyl((x, y - 0.012, z), r, 0.02, sea_window_mat(f"seawin_{strength}", strength), v=48, rot=(math.pi / 2, 0, 0))
    torus((x, y - 0.04, z), r + 0.02, 0.055, br, rot=(math.pi / 2, 0, 0), maj=56, mn=14)
    torus((x, y - 0.03, z), r + 0.1, 0.022, br, rot=(math.pi / 2, 0, 0), maj=56, mn=8)
    for k in range(10):
        a = math.tau * k / 10
        inked.ball((x + math.cos(a) * (r + 0.1), y - 0.06, z + math.sin(a) * (r + 0.1)), 0.022, br, sub=2)
    rng = random.Random(seed)
    for i in range(fishes):
        fz = z + rng.uniform(-0.45, 0.45) * r; dirn = -1 if i % 2 else 1; s = rng.uniform(0.5, 0.9) * r / 0.34
        q = fish((0, y - 0.03, fz), s)
        if dirn < 0:
            q.rotation_euler = (0, 0, math.pi)
        x0 = -dirn * r * rng.uniform(0.3, 0.6)
        for f in range(1, FRAMES + 1, 6):
            u = ((f / 30 * 0.12 + rng.random() * 0 + i * 0.37) % 1.0) - 0.5
            key_loc(q, f, (x + x0 * 0.3 + dirn * u * r * 1.1, y - 0.03, fz + 0.02 * math.sin(f * 0.07 + i)))


def gauge(x, y, z, r=0.11, a0=0.6, spin=None):
    br = brass()
    inked.cyl((x, y - 0.025, z), r, 0.05, br, rot=(math.pi / 2, 0, 0), verts=36)
    inked.cyl((x, y - 0.052, z), r * 0.82, 0.006, pl("E6DECB", 0.5), rot=(math.pi / 2, 0, 0), verts=36, bevel=0.0)
    for k in range(9):
        a = -2.2 + k * 0.55
        inked.box((x + math.sin(a) * r * 0.64, y - 0.057, z + math.cos(a) * r * 0.64), (0.008, 0.003, r * 0.16), pl("2A2420", 0.6), rot=(0, a, 0), bevel=0.0)
    piv = empty((x, y - 0.062, z), "needle")
    n = inked.box((0, 0, r * 0.3), (0.012, 0.004, r * 0.7), pl("B0301F", 0.4), bevel=0.0); n.parent = piv
    piv.rotation_euler = (0, a0, 0)
    if spin:
        for f in range(spin[0], spin[1], 2):
            u = min(1.0, (f - spin[0]) / 30)
            key_rot(piv, f, (0, a0 + u * 2.0 + 0.16 * math.sin(f * 1.7) * u, 0))


def wheel(loc, r=0.17, col="A8362A", face="y"):
    def build():
        m = pl(col, 0.45, 0.3)
        torus((0, 0, 0), r, r * 0.13, m, rot=(math.pi / 2, 0, 0), maj=40, mn=10)
        for k in range(3):
            inked.box((0, 0, 0), (r * 2, 0.022, 0.022), m, rot=(0, k * math.pi / 3, 0), bevel=0.3)
        inked.cyl((0, 0.02, 0), r * 0.18, 0.09, brass(), rot=(math.pi / 2, 0, 0), verts=20)
    e = group(build, loc)
    if face == "x":
        e.rotation_euler = (0, 0, math.pi / 2)
    return e


def pipe(pts, r, m, flanges=True):
    photo.cable(pts, r, m=m, sag=0)
    for a, b in zip(pts, pts[1:]):
        a, b = Vector(a), Vector(b); d = (b - a).normalized()
        rot = d.to_track_quat("Z", "Y").to_euler()
        if flanges:
            for u in (0.06, 0.94):
                p = a.lerp(b, u)
                inked.cyl(p, r * 1.45, r * 0.55, brass(), rot=rot, verts=20)
        inked.ball(a, r * 1.08, m, sub=2); inked.ball(b, r * 1.08, m, sub=2)


# ------------------------------------------------------------------ the pressure hull from inside
def arch(w, hw, top, n=28):
    pts = [(-w, 0.0), (-w, hw * 0.5)]
    for k in range(n + 1):
        a = math.pi - math.pi * k / n
        pts.append((w * math.cos(a), hw + (top - hw) * math.sin(a)))
    pts += [(w, hw * 0.5), (w, 0.0)]
    return pts


def shell(wall, rib, floor, D_=3.4, w=1.95, hw=1.5, top=2.95, ribs=(0.45, 1.55, 2.6, 3.34)):
    P = arch(w, hw, top); n = len(P); y0 = -3.6
    V = [(x, y0, z) for x, z in P] + [(x, D_, z) for x, z in P]
    Fa = [(i, i + n, i + n + 1, i + 1) for i in range(n - 1)]
    mesh_obj("shell", V, Fa, wall)
    mesh_obj("endwall", [(x, D_, z) for x, z in P], [tuple(range(n))], wall)
    mesh_obj("backwall", [(x, y0, z) for x, z in P], [tuple(range(n))[::-1]], wall)
    kit.plane((0, (D_ + y0) / 2, 0.0), (w * 2, D_ - y0), floor)
    Q = arch(w - 0.11, hw, top - 0.11)
    riv = inked.ball((0, 0, -80), 0.019, brass(), sub=2)
    for y in ribs:
        ya, yb = y - 0.06, y + 0.06
        V = [(x, ya, z) for x, z in P] + [(x, ya, z) for x, z in Q] + [(x, yb, z) for x, z in Q]
        Fa = []
        for i in range(n - 1):
            Fa.append((i, i + 1, n + i + 1, n + i))
            Fa.append((n + i, n + i + 1, 2 * n + i + 1, 2 * n + i))
        mesh_obj("rib", V, Fa, rib)
        for i in range(n - 1):
            a = Vector(((P[i][0] + Q[i][0]) / 2, ya - 0.006, (P[i][1] + Q[i][1]) / 2))
            b = Vector(((P[i + 1][0] + Q[i + 1][0]) / 2, ya - 0.006, (P[i + 1][1] + Q[i + 1][1]) / 2))
            k = max(1, int((b - a).length / 0.16))
            for j in range(k):
                kit.instance(riv, a.lerp(b, j / k))


def caged_bulb(loc, watts, col="FFB86A", cord=0.35):
    photo.bulb(loc, watts, col, r=0.045, cord=cord)
    br = brass(); c = Vector(loc)
    for k in range(3):
        t = torus(c, 0.09, 0.006, br, rot=(math.pi / 2, 0, k * math.pi / 3), maj=24, mn=6)
        t.visible_shadow = False
    inked.cyl(c + Vector((0, 0, 0.105)), 0.06, 0.05, br, verts=20)


def hidden_lamp(loc, target, watts, col="FFD2A0", angle=100):
    return photo.lamp(loc, target, watts, col, angle=angle, r=0.18, hood=None, beam=0.0)


def people_room(fino_at, dadi_at=None):
    fino = inked.Cutout("fino", fino_at, look=inked.MR_FINO, seed=1)
    dadi = inked.Cutout("dadi", dadi_at, height=1.55, look=HAIR_DADI, seed=2) if dadi_at else None
    return fino, dadi


# ================================================================== PLACE 1: the open sea, the arrival
with D.place("sea", exposure=-0.25):
    photo.light("afternoon", side=1, az=58, el=27, haze=0.0022)
    sub = submarine()
    fino, dadi = people_room((0, 0, 0), (0, 0, 0))
    aboard(fino, sub, -0.72, 0.0, DECK - 0.04)
    aboard(dadi, sub, 1.02, -0.06)

    # the surfacing skid: comes in fast from the back left, swings its nose round, rocks and settles
    A, B = Vector((-0.6, 1.6, 0)), Vector((0.05, 0.5, 0))
    stop = F(1.15)
    def sub_at(f):
        u = min(1.0, max(0.0, (f - 1) / (stop - 1)))
        e = 1 - (1 - u) ** 2.6
        p = A.lerp(B, e); yaw = math.radians(4 - 40 * (1 - (1 - u) ** 2))
        rise = -0.4 * (1 - min(1.0, max(0.0, (f + 5) / 20))) ** 2
        return p, yaw, rise
    for f in range(1, F(3.4) + 1):
        p, yaw, rise = sub_at(f)
        k = f - stop
        bob = 0.035 * math.sin(f * 0.11) + (0.05 * math.exp(-k / 14) * math.sin(k * 0.45) if k > 0 else 0)
        roll = math.radians(-7) * math.sin(math.pi * min(1, f / stop)) + (math.radians(3.5) * math.exp(-k / 12) * math.sin(k * 0.5) if k > 0 else 0) + 0.008 * math.sin(f * 0.07)
        pitch = math.radians(-9) * max(0, 1 - f / 24)
        key_loc(sub["rig"], f, p); key_rot(sub["rig"], f, (0, 0, yaw))
        key_loc(sub["body"], f, (0, 0, rise + bob)); key_rot(sub["body"], f, (roll, pitch, 0))

    def on_sub(f, local):
        p, yaw, _ = sub_at(f)
        return p + Matrix.Rotation(yaw, 3, "Z") @ Vector(local)

    # spray, wake and foam
    rng = random.Random(5); wm = water_mat_drop()
    for f in (-9, -5, -2, 1, 4, 7, 11, 16, 24, stop - 6):          # already mid-splash on frame 1
        for loc in ((2.0, -0.45, 0.02), (0.5, -0.8, 0.02), (-1.3, -0.7, 0.02), (1.2, 0.7, 0.02)):
            droplets(on_sub(f, loc), f, 14, 2.1, 1.0, 2.9 if f < 14 else 1.9, rng, wm, life=17)
    photo.smoke(lambda f: on_sub(f, (1.9, -0.5, 0.05)), -16, stop, every=2, life=24, r0=0.1, r1=0.55, rise=0.5, spread=0.2, col="F1F8F7", density=0.6, seed=3)
    photo.smoke(lambda f: on_sub(f, (-1.9, -0.3, 0.05)), -16, stop + 8, every=2, life=30, r0=0.14, r1=0.7, rise=0.4, spread=0.22, col="E9F4F4", density=0.7, seed=4)
    # the wake curve left behind on the water
    for i in range(15):
        f = 1 + int(i * (stop - 1) / 14)
        for sgn in (-1, 1):
            q = on_sub(f, (-1.9, sgn * (0.35 + 0.05 * (14 - i)), 0))
            o = foam(q.x - 0.4 + 0.03 * i, q.y + 0.25, 1.0 - 0.02 * i, 0.6, rz=-0.9 + 0.05 * i)
            hide_until(o, f)
    for i in range(26):                                             # froth hugging the hull where it rests
        a = math.tau * i / 26
        q = on_sub(stop, (math.cos(a) * 2.25 + rng.uniform(-.1, .1), math.sin(a) * 0.8 + rng.uniform(-.08, .08), 0))
        o = foam(q.x, q.y, rng.uniform(0.45, 0.8), rng.uniform(0.25, 0.45), rz=-0.6 + a, z=0.014 + 0.0006 * i)
        hide_until(o, 6)

    # the sea and what stands in it
    photo.water((-500, 500, -40, 900), z=0.0, col="0D4A50", ripple=0.85)
    for x, y, s, rz in ((-15, 44, 3.2, 0.4), (19, 62, 4.4, 2.0), (-34, 90, 5.5, 1.1), (7, 120, 5.0, 3.0), (-6.5, 17, 0.55, 0.7), (8.5, 24, 0.8, 2.4)):
        L.prop("namaqualand_boulder_02", (x, y, -0.35 * s), rz=rz, s=s)
    # a striped lighthouse on the far rock
    for k in range(6):
        inked.cyl((19, 62, 2.4 + k * 1.5), 1.35 - k * 0.12, 1.5, pl("B23A2C" if k % 2 == 0 else "EDE4D2", 0.7), verts=24, bevel=0.05)
    inked.cyl((19, 62, 11.2), 0.9, 0.2, dkmetal()); inked.cyl((19, 62, 11.8), 0.55, 1.0, kit.glow("FFE2A0", 3.0)); inked.cyl((19, 62, 12.6), 0.75, 0.5, pl("8E2F24", 0.5))
    # a red channel buoy close by, and a rope of floats
    def buoy():
        inked.cyl((0, 0, 0.12), 0.34, 0.34, inked.car_paint("B23A2C"), verts=32)
        torus((0, 0, 0.29), 0.3, 0.035, brass())
        for k in range(3):
            a = math.tau * k / 3
            photo.cable([(math.cos(a) * 0.24, math.sin(a) * 0.24, 0.28), (math.cos(a) * 0.05, math.sin(a) * 0.05, 1.05)], 0.018, m=dkmetal(), sag=0)
        inked.cyl((0, 0, 0.7), 0.13, 0.22, pl(CREAM, 0.5), verts=20)
        inked.ball((0, 0, 1.12), 0.09, inked.glass_glow("FF5530", 2.0))
    bu = group(buoy, (1.95, 2.3, 0))
    for f in range(1, F(3.4), 3):
        key_rot(bu, f, (0.09 * math.sin(f * 0.08), 0.11 * math.sin(f * 0.063 + 1), 0))
    for k in range(9):
        inked.ball((-2.3 + 0.12 * k, -1.3 + 0.62 * k, 0.03), 0.09, pl("E8B23E" if k % 2 else CREAM, 0.5), sub=2)
    photo.air((0, 3, 2.4), (18, 16, 5), 0.006, col="E9F4F4", motes=0, wisps=0.5)

    fino.face(1, eyes="surprised", mouth="wide", brows=8, brow_up=20)
    fino.gesture(-8, "cheer", "left")                       # both poses already struck on frame 1
    fino.face(F(1.15), eyes="surprised", mouth="small", brows=10, brow_up=24)
    fino.gesture(F(1.4), "rest", "left")
    dadi.face(1, eyes="smug", mouth="flat", brows=-8)
    dadi.gesture(-8, "shrug", "left")
    dadi.talk(F(1.5), F(2.2))
    env = envelope(); fino.hold(env, "right", F(2.6), F(4.6), offset=(0.0, -0.03, 0.02))
    fino.gesture(F(2.45), "hold", "right"); show(env, F(2.6))
    fino.face(F(2.6), eyes="dot", mouth="closed", brows=4, brow_up=8)
    fino.talk(F(3.0), F(3.5))


# ================================================================== PLACE 2: the bunk cabin
with D.place("cabin", exposure=2.9, bounds=((-1.85, -3.4, 0), (1.85, 3.25, 2.8))):
    photo.light("night_lamps")
    wall = L.surface("metal_plate", 1.5, tint="3F7F80", keep=0.25, dirt=0.4, relief=0.9)
    shell(wall, L.surface("rusty_painted_metal", 1.2, tint="2C5557", keep=0.4), L.surface("weathered_brown_planks", 1.6, dirt=0.2))
    br = brass()
    fino, dadi = people_room((-0.05, 1.05, 0), (1.55, 0.95, 0))
    porthole(-0.78, 3.4, 1.82, 0.36, 0.22, seed=3)
    porthole(0.62, 3.4, 2.12, 0.2, 0.22, seed=5, fishes=1)
    # the watertight door
    torus((0.95, 3.36, 0.98), 0.56, 0.06, br, rot=(math.pi / 2, 0, 0), maj=56)
    kit.cyl((0.95, 3.39, 0.98), 0.55, 0.04, L.surface("rusty_painted_metal", 0.9, tint="6E3A2E", keep=0.3), v=56, rot=(math.pi / 2, 0, 0))
    wheel((0.95, 3.31, 1.05), 0.2, "B58B47")
    # bunk, pillows, blanket
    L.prop("vintage_day_bed", (-1.08, 2.75, 0), rz=0.0, s=0.82)
    L.prop("throw_pillows_01", (-1.3, 2.8, 0.46), rz=0.15, s=0.6)
    L.prop("wooden_stool_01", (1.05, 2.0, 0), rz=0.3)
    L.prop("alarm_clock_01", (1.05, 2.0, 0.44), rz=-0.3, s=1.3)
    L.prop("wall_clock", (0.12, 3.37, 2.42))
    L.prop("hanging_picture_frame_03", (-0.08, 3.37, 1.35))
    L.prop("vintage_suitcase", (-1.62, 1.55, 0), rz=1.4)
    L.prop("wicker_basket_01", (1.45, 1.5, 0), rz=0.5)
    L.prop("boombox", (1.55, 2.75, 0), rz=-0.5)
    # pipes and valves overhead
    for x, z, r in ((-1.72, 2.1, 0.06), (-1.55, 2.34, 0.035), (1.72, 2.05, 0.05)):
        pipe([(x, -1.0, z), (x, 1.5, z), (x, 3.36, z)], r, br if r < 0.055 else L.surface("rusty_metal_02", 0.7))
    pipe([(-1.5, 3.3, 2.42), (-0.35, 3.3, 2.55), (1.45, 3.3, 2.5)], 0.045, br)
    wheel((1.38, 3.24, 1.95), 0.13)
    gauge(-1.42, 3.4, 1.3, 0.12, 0.7); gauge(-0.18, 3.4, 0.88, 0.09, -0.8)
    photo.cable([(-1.6, 2.6, 2.3), (-0.4, 2.0, 2.45), (0.7, 2.7, 2.35), (1.6, 2.2, 2.2)], 0.008, sag=0.12)
    photo.cloth("towel", (-1.7, 2.1, 1.35), "fabric_pattern_07", "B23A2C", rz=math.pi / 2, s=0.75)
    # rivet-row shelf with tins
    inked.box((-0.75, 3.27, 1.17), (0.9, 0.22, 0.04), L.surface("dark_wood", 0.8), bevel=0.2)
    for k, x in enumerate((-1.08, -0.88, -0.66, -0.46)):
        photo.vessel(("jar", "tumbler", "jar", "bottle")[k], (x, 3.27, 1.19), s=(0.9, 1.0, 0.75, 0.75)[k])
    # the lamps: one hanging cage in view, one warm source by the lens
    caged_bulb((0.55, 1.9, 2.42), 9.0)
    hidden_lamp((1.3, -0.7, 2.45), (0, 1.3, 0.8), 30)
    hidden_lamp((-1.6, 0.2, 2.2), (0.2, 1.2, 1.0), 6, "9FD8E0")
    photo.litter((-1.8, 1.8, 0.1, 3.2), 420, z=0.004, seed=8, kind="floor")
    # week one: the take-out piles up, box by box
    rng = random.Random(9)
    stacks = [(0.68, 1.35, 7), (1.05, 0.95, 4), (-0.82, 1.45, 5), (-1.15, 0.75, 3), (0.35, 2.35, 8)]
    n = 0
    for sx, sy, h in stacks:
        for i in range(h):
            b = pizza_box((sx + rng.uniform(-.03, .03), sy + rng.uniform(-.03, .03), 0.064 * i), rz=rng.uniform(-.4, .4))
            f = F(4.2) + n * 1.6; n += 1
            end = Vector(b.location)
            key_loc(b, 1, end + Vector((0, 0, 2.6))); key_loc(b, int(f), end + Vector((0, 0, 2.6))); key_loc(b, int(f) + 8, end)
            show(b, int(f))
    for x, y, rz in ((-0.42, 0.62, 0.3), (0.52, 0.45, -0.5)):
        pizza_box((x, y, 0.0), rz=rz, open_=True, s=0.9)
    for x, y in ((0.95, 0.45), (-0.95, 0.35), (0.12, 2.2), (-0.62, 2.05), (0.8, 2.3)):
        photo.vessel("tumbler", (x, y, 0.0), pl("D9D2C2", 0.4), s=1.5)
    photo.air((0, 0.6, 1.4), (3.7, 5.4, 2.7), 0.022, col="FFE2C0", motes=60)

    fino.face(F(4.0), eyes="closed", mouth="wide", brows=4)
    fino.gesture(F(4.0), "hold", "right"); fino.gesture(F(4.0), "rest", "left")
    sl = pizza_slice(); fino.hold(sl, "right", 1, F(6.9), offset=(0.0, -0.04, 0.08)); show(sl, 1, F(6.9))
    fino.talk(F(4.4), F(5.6))
    fino.face(F(5.6), eyes="smug", mouth="smirk", brows=-4)
    # Dadi marches in and the envelope changes hands
    dadi.move(F(6.55), F(7.1), (0.6, 0.92), ease="out")
    fino.move(F(6.55), F(7.0), (-0.4, 1.05))
    dadi.face(1, eyes="smug", mouth="flat", brows=-10)
    dadi.gesture(F(6.55), "shrug", "left")
    dadi.gesture(F(7.3), "hold", "right"); dadi.gesture(F(7.3), "hold", "left")
    tin = rent_tin(); dadi.hold(tin, "left", F(7.3), F(11), offset=(0.06, -0.05, 0.02)); show(tin, F(7.3))
    fino.face(F(6.9), eyes="surprised", mouth="small", brows=10, brow_up=22)
    fino.gesture(F(7.0), "palm", "right")
    dadi.talk(F(7.6), F(8.8))
    for i in range(6):                                  # rent: coin after coin hops into her tin
        c = coin((0, 0, -60), 0.068, (math.pi / 2, 0, 0))
        f0 = F(7.55) + i * 6
        p0, p1 = Vector((-0.2, 0.8, 1.05)), Vector((0.43, 0.72, 1.08))
        key_loc(c, 1, (0, 0, -60)); key_loc(c, f0 - 1, (0, 0, -60))
        for k in range(10):
            u = k / 9
            key_loc(c, f0 + k, p0.lerp(p1, u) + Vector((0, 0, 0.45 * math.sin(math.pi * u))))
            key_rot(c, f0 + k, (math.pi / 2, u * 6, 0))
        key_loc(c, f0 + 10, (0, 0, -60))
    # "On MY money?!"
    fino.face(F(9.1), eyes="surprised", mouth="small", brows=-11, brow_up=18)
    fino.gesture(F(9.1), "shrug", "both")
    for k, m_ in enumerate(("frown", "small", "frown", "small")):
        fino.face(F(9.3) + 6 * k, mouth=m_)
    fino.face(F(10.15), eyes="sad", mouth="frown", brows=8)
    fino_cabin = fino


# ================================================================== PLACE 3: the control room
with D.place("control", exposure=2.9, bounds=((-1.85, -3.4, 0), (1.85, 3.25, 2.8))):
    photo.light("night_lamps")
    wall = L.surface("rusty_painted_metal", 1.6, tint="6E5238", keep=0.45, dirt=0.3, relief=1.0)
    shell(wall, L.surface("metal_plate", 1.0, tint="8A6A3C", keep=0.3), L.surface("metal_plate", 1.1, tint="4A4038", keep=0.3, dirt=0.3))
    br = brass()
    fino, _ = people_room((-0.42, 1.45, 0))
    porthole(0.18, 3.4, 1.72, 0.72, 0.24, seed=11, fishes=4)
    # the periscope
    inked.cyl((-1.02, 1.95, 1.45), 0.085, 2.95, br, verts=28)
    for z in (0.35, 1.05, 1.9, 2.5):
        inked.cyl((-1.02, 1.95, z), 0.115, 0.09, dkmetal(), verts=28)
    inked.box((-1.02, 1.82, 1.45), (0.26, 0.24, 0.2), br, bevel=0.3)
    inked.cyl((-1.02, 1.67, 1.45), 0.065, 0.08, pl("14100E", 0.4), rot=(math.pi / 2, 0, 0))
    for s in (-1, 1):
        inked.cyl((-1.02 + s * 0.24, 1.82, 1.42), 0.026, 0.24, pl("2A1A12", 0.4), rot=(0, math.pi / 2, 0))
    # sonar: a round green screen with rings, a sweeping arm and blips
    sx, sz = -1.3, 2.2
    inked.cyl((sx, 3.37, sz), 0.34, 0.06, br, rot=(math.pi / 2, 0, 0), verts=48)
    kit.cyl((sx, 3.33, sz), 0.28, 0.02, kit.glow("0E3B22", 0.5), v=48, rot=(math.pi / 2, 0, 0))
    for r in (0.09, 0.17, 0.25):
        torus((sx, 3.315, sz), r, 0.004, kit.glow("3CE07A", 0.45), rot=(math.pi / 2, 0, 0), mn=6)
    piv = empty((sx, 3.305, sz), "sweep")
    arm = kit.cube((0.13, 0, 0), (0.26, 0.004, 0.012), kit.glow("9CFFC0", 0.9)); arm.parent = piv
    for f in range(1, FRAMES + 1, 2):
        key_rot(piv, f, (0, f * 0.11, 0))
    for i, (bx_, bz_) in enumerate(((0.1, 0.08), (-0.14, -0.05), (0.04, -0.18))):
        b = inked.ball((sx + bx_, 3.31, sz + bz_), 0.016, kit.glow("CFFFD8", 1.2), sub=2)
        show(b, F(10.8 + i * 0.7))
    # gauges, wheels and pipe runs round the big viewport
    for x, z, r, a in ((1.22, 2.05, 0.15, 0.4), (1.48, 1.62, 0.11, -0.9), (1.16, 1.25, 0.11, 1.4), (-0.78, 0.82, 0.12, 0.2), (-0.45, 2.55, 0.09, -0.4), (0.95, 2.5, 0.09, 0.9)):
        gauge(x, 3.4, z, r, a)
    wheel((-1.35, 3.3, 1.3), 0.22); wheel((1.5, 3.3, 0.8), 0.18, "2E6B66")
    pipe([(-1.7, 3.3, 0.45), (-0.2, 3.3, 0.45), (1.75, 3.3, 0.45)], 0.07, br)
    pipe([(-1.75, 3.2, 2.0), (-1.7, 3.2, 2.6), (0.2, 3.2, 2.75), (1.7, 3.2, 2.45)], 0.04, br)
    for x, z in ((-1.74, 1.7), (1.74, 1.9)):
        pipe([(x, -0.5, z), (x, 1.6, z), (x, 3.3, z)], 0.055, L.surface("rusty_metal_02", 0.7))
    # the chart table with its clutter
    L.prop("wooden_table_02", (0.72, 1.1, 0), rz=0.0)
    top = 0.805
    kit.plane((0.72, 1.1, top + 0.004), (0.95, 0.62), L.surface("fabric_pattern_05", 0.9, tint="D8C49A", keep=0.15, relief=0.3))
    for pts in ([(0.3, 1.3), (0.55, 1.18), (0.62, 1.33), (0.9, 1.3), (1.15, 1.18)], [(0.34, 0.86), (0.6, 0.95), (0.86, 0.84), (1.12, 0.92)]):
        photo.cable([(x, y, top + 0.009) for x, y in pts], 0.004, col="7A3A2A", sag=0)
    L.prop("vintage_pocket_watch", (1.05, 0.98, top + 0.006), s=1.6)
    L.prop("magnifying_glass_01", (1.08, 1.25, top + 0.01), rz=1.1)
    L.prop("vintage_oil_lamp", (1.18, 1.38, top), s=0.55)
    L.prop("brass_goblets", (1.62, 2.75, 0), s=1.0)
    L.prop("wooden_crate_01", (-1.35, 2.85, 0), rz=0.2)
    L.prop("treasure_chest", (1.15, 2.85, 0), rz=-0.15, s=0.8)
    L.prop("wooden_stool_01", (-1.3, 0.9, 0), rz=0.3)
    L.prop("metal_jerrycan", (-1.6, 1.4, 0), rz=1.2)
    for k in range(5):
        coin((0.98 + 0.012 * (k % 2), 0.86, top + 0.015 + 0.012 * k), 0.035)
    caged_bulb((0.95, 2.1, 2.45), 6.0)
    hidden_lamp((1.0, -0.8, 2.4), (0.1, 1.4, 0.8), 28)
    hidden_lamp((-1.6, 0.4, 2.0), (0.3, 1.5, 1.0), 7, "8FE0D8")
    hidden_lamp((0.9, 0.3, 2.5), (0.7, 1.05, 0.8), 2.2, "FFE6C4", angle=55)
    photo.litter((-1.8, 1.8, 0.1, 3.2), 260, seed=12)
    photo.air((0, 0.6, 1.4), (3.7, 5.4, 2.7), 0.024, col="D8F2EC", motes=60)

    # day 12: the sale torpedo goes by; he looks, then looks away
    tp = torpedo(); tp.scale = (0.78, 0.78, 0.78)
    for f in range(F(10.6), F(12.6)):
        u = (f - F(10.75)) / (F(12.3) - F(10.75))
        key_loc(tp, f, (-1.05 + 2.3 * u, 3.0, 2.05 - 0.22 * u + 0.02 * math.sin(f * 0.5)))
        key_rot(tp, f, (0, 0.05, 0))
    show(tp, F(10.6), F(12.6))
    for f in range(F(10.75), F(12.2), 4):
        u = (f - F(10.75)) / (F(12.3) - F(10.75))
        droplets((-1.35 + 2.3 * u, 2.98, 2.03 - 0.22 * u), f, 3, 0.25, 0.7, 0.6, random.Random(f), water_mat_drop(), life=10, size=0.018)
    ph = phone("sale", 1.0, 0.14)
    fino.hold(ph, "right", 1, F(11.95), offset=(0.05, -0.05, 0.09)); show(ph, 1, F(11.95))
    fino.gesture(1, "hold", "right")
    fino.face(1, eyes="surprised", mouth="small", brows=6, brow_up=16)
    fino.face(F(11.65), eyes="closed", mouth="smirk", brows=-4)
    fino.gesture(F(11.85), "palm", "left"); fino.gesture(F(11.95), "rest", "right")
    # day 18: the home-made cake
    show(cake((0.42, 0.95, top)), F(12.45), F(14.2))
    cl = bpy.data.objects["candles"].data
    for f, e in ((1, 0.0), (F(12.45) - 1, 0.0), (F(12.45), 0.5), (F(14.2) - 1, 0.5), (F(14.2), 0.0)):
        cl.energy = e; cl.keyframe_insert("energy", frame=f)
    fino.move(F(12.45), F(12.5), (0.02, 1.62))
    fino.face(F(12.45), eyes="closed", mouth="wide", brows=4, brow_up=10)
    fino.gesture(F(12.5), "rest", "left"); fino.gesture(F(12.5), "cheer", "right")
    fino.talk(F(13.2), F(13.9))
    # day 24: the cracked phone, then mended
    def flat_phone(kind, at):
        e = phone(kind, 0.95, 0.11); e.rotation_euler = (-math.pi / 2, 0, 0); e.location = at
        return e
    pc = flat_phone("crack", (0.72, 1.06, top + 0.028)); show(pc, F(14.2), F(15.1))
    pf = flat_phone("fixed", (0.72, 1.06, top + 0.028)); show(pf, F(15.1))
    def driver():
        inked.cyl((0, 0, 0), 0.022, 0.13, pl("B23A2C", 0.35), rot=(0, math.pi / 2, 0))
        inked.cyl((-0.11, 0, 0), 0.006, 0.1, pl("C9CCD0", 0.2, 1.0), rot=(0, math.pi / 2, 0), verts=8)
    dv = group(driver)
    for f in range(F(14.25), F(15.95), 2):
        u = min(1, max(0, (f - F(15.05)) / 10))
        wob = math.sin(f * 1.2) * (1 - u)
        key_loc(dv, f, Vector((0.87, 0.98, top + 0.06 - 0.035 * u)) + Vector((0.05 * u, -0.02 * u, 0.008 * wob)))
        key_rot(dv, f, (0.5 * wob, 0.0, 0.5))
    show(dv, F(14.2))
    for k in range(5):
        inked.cyl((0.52 + 0.022 * k, 0.9 + 0.012 * (k % 3), top + 0.012), 0.009, 0.006, pl("C9CCD0", 0.25, 1.0), verts=10)


# ================================================================== PLACE 4: the engine room floods
with D.place("engine", exposure=2.8, bounds=((-1.85, -3.4, 0), (1.85, 3.25, 2.8))):
    photo.light("night_lamps")
    wall = L.surface("green_metal_rust", 1.7, tint="56655A", keep=0.45, dirt=0.5, relief=1.0)
    shell(wall, L.surface("rusty_painted_metal", 1.0, tint="6A3A30", keep=0.45), L.surface("metal_plate", 1.1, tint="3C3A36", keep=0.3))
    br = brass(); rust = L.surface("rusty_metal_02", 0.8); red = L.surface("rusty_painted_metal", 0.9, tint="8E3A2A", keep=0.4)
    fino, _ = people_room((-0.3, 1.15, 0))
    # the engine: block, cylinder heads, flywheel, manifold
    inked.box((0.95, 2.75, 0.5), (1.5, 0.75, 1.0), red, bevel=0.1)
    for k in range(4):
        x = 0.42 + 0.36 * k
        inked.cyl((x, 2.72, 1.16), 0.14, 0.34, rust, verts=24)
        for z in (1.08, 1.15, 1.22, 1.29):
            torus((x, 2.72, z), 0.145, 0.012, dkmetal())
        inked.cyl((x, 2.72, 1.39), 0.09, 0.1, br, verts=20)
    torus((0.28, 2.32, 0.62), 0.42, 0.07, dkmetal(), rot=(math.pi / 2, 0, 0), maj=56)
    for k in range(5):
        inked.box((0.28, 2.32, 0.62), (0.8, 0.05, 0.05), dkmetal(), rot=(0, k * math.pi / 5 + 0.2, 0))
    inked.cyl((0.28, 2.3, 0.62), 0.09, 0.14, br, rot=(math.pi / 2, 0, 0))
    pipe([(0.42, 2.55, 1.45), (0.42, 2.55, 1.75), (1.6, 2.55, 1.75), (1.75, 3.3, 1.75)], 0.07, rust)
    # pipe runs; the one that bursts
    pipe([(-1.75, 3.25, 2.25), (-0.3, 3.25, 2.25), (0.62, 3.25, 2.25)], 0.09, br)
    pipe([(0.62, 3.25, 2.25), (0.62, 2.2, 2.2), (0.62, 1.95, 1.95)], 0.08, br)
    pipe([(0.9, 1.95, 1.65), (1.1, 2.2, 1.6), (1.8, 2.4, 1.6)], 0.08, br)
    pipe([(-1.6, 3.28, 0.2), (-1.6, 3.28, 1.8), (-0.5, 3.28, 1.95), (-0.5, 3.28, 2.9)], 0.065, rust)
    for x in (-1.73, 1.73):
        pipe([(x, -0.6, 1.95), (x, 1.5, 1.95), (x, 3.3, 1.95)], 0.05, br)
    gauge(-1.1, 3.4, 1.45, 0.17, -0.9, spin=(F(15.9), F(19.1))); gauge(-0.72, 3.4, 1.05, 0.11, 0.3, spin=(F(16.3), F(19.1)))
    gauge(-0.3, 3.4, 1.5, 0.11, -0.4, spin=(F(16.6), F(19.1)))
    wheel((-1.2, 3.26, 0.7), 0.22); wheel((0.62, 2.12, 2.24), 0.14)
    L.prop("tool_cart", (-1.3, 2.5, 0), rz=0.15, s=0.75)
    L.prop("metal_toolbox", (-1.3, 2.45, 0.66), rz=0.4)
    L.prop("ladder_sectioned_01", (1.72, 1.7, 0), rz=-math.pi / 2)
    # the beacon: red glass on the back wall, its beam sweeping
    inked.cyl((0.0, 3.34, 2.55), 0.11, 0.08, dkmetal(), rot=(math.pi / 2, 0, 0))
    inked.ball((0.0, 3.27, 2.55), 0.085, kit.glow("FF2A18", 3.0), sub=3)
    spot = photo.lamp((0.0, 3.0, 2.55), (1.0, 1.0, 1.0), 40, "FF3020", angle=85, r=0.1, hood=None, beam=1.0)
    for f in range(F(15.7), F(19.3), 2):
        a = f * 0.32
        d = Vector((math.sin(a), -0.35 - 0.5 * abs(math.cos(a)), -0.45 + 0.15 * math.cos(a))).normalized()
        key_rot(spot, f, d.to_track_quat("-Z", "Y").to_euler())
    d_ = bpy.data.lights.new("redfill", "POINT"); d_.energy = 3.0; d_.color = (1.0, 0.1, 0.05); d_.shadow_soft_size = 0.2
    o_ = bpy.data.objects.new("redfill", d_); S.collection.objects.link(o_); o_.location = (0.2, 2.9, 2.4)
    for f in range(F(15.7), F(19.3), 3):
        d_.energy = 1.2 + 4.0 * (0.5 + 0.5 * math.sin(f * 0.45)); d_.keyframe_insert("energy", frame=f)
    hidden_lamp((-1.2, -0.8, 2.4), (-0.2, 1.3, 0.9), 26, "FFD8B0")
    hidden_lamp((1.5, 0.2, 2.3), (0.0, 1.4, 1.0), 9, "9FD0E8")
    # the burst: a hard jet out of the joint, mist, drops
    B0 = Vector((0.66, 1.92, 1.9))
    wm = water_mat_drop(); rng = random.Random(31)
    for f in range(F(15.9), F(19.15), 2):
        for j in range(7):
            o = inked.ball((0, 0, -60), 1.0, wm, sub=1) if (f == F(15.9) and j == 0) else kit.instance(proto, (0, 0, -60))
            if f == F(15.9) and j == 0:
                proto = o
            r = rng.uniform(0.012, 0.03); o.scale = (r, r, r * 3.0)
            v = Vector((-1.5 + rng.uniform(-.35, .35), -1.2 + rng.uniform(-.3, .3), 0.7 + rng.uniform(-.4, .7)))
            if j >= 5:
                v = Vector((1.3 + rng.uniform(-.3, .3), -0.7, 0.9 + rng.uniform(-.3, .5)))
            off = rng.uniform(0, 2 / 30)
            key_loc(o, f - 1, (0, 0, -60))
            for k in range(0, 15):
                t = k / 30 + off; p = B0 + v * t + Vector((0, 0, -4.9 * t * t))
                key_loc(o, f + k, p if p.z > 0.12 else Vector((0, 0, -60)))
                if p.z > 0.12:
                    u = v + Vector((0, 0, -9.8 * t))
                    key_rot(o, f + k, u.to_track_quat("Z", "Y").to_euler())
            key_loc(o, f + 15, (0, 0, -60))
    photo.smoke(B0, F(15.9), F(19.1), every=2, life=20, r0=0.07, r1=0.45, rise=0.1, push=(-1.0, -0.8, 0.2), spread=0.06, col="F2FBFC", density=0.75, seed=17)
    jm = inked._noise_mat("jetwater", "D6F2F6", 0.04, var=0.02, trans=0.8)
    for v, rr in (((-1.5, -1.2, 0.8), 0.04), ((-1.15, -0.95, 1.25), 0.022), ((-1.75, -0.9, 0.25), 0.026), ((1.0, -0.8, 1.1), 0.028)):
        for var_ in range(2):                                   # two shapes, swapped every other frame: it churns
            rj = random.Random(int(rr * 1000) + var_)
            pts = []
            for k in range(14):
                t = k * 0.052
                q = B0 + Vector(v) * t + Vector((0, 0, -4.9 * t * t))
                q += Vector((rj.uniform(-.012, .012), rj.uniform(-.012, .012), rj.uniform(-.012, .012))) * min(k, 3)
                if q.z < 0.1:
                    break
                pts.append(q)
            o = photo.cable(pts, rr * 0.75, m=jm, sag=0)
            sp = o.data.splines[0].points
            for i, pt in enumerate(sp):                        # thins and breaks up as it falls
                u_ = i / (len(sp) - 1)
                pt.radius = max(0.05, (1.0 + 0.8 * u_ + 0.55 * math.sin(i * 0.55 + var_ * 3)) * (1 - 0.75 * max(0.0, u_ - 0.45) / 0.55))
            white = inked._noise_mat("jetdrop", "F2FCFC", 0.25, var=0.02)
            t_ = (1 + 5 ** 0.5) / 2                             # white drops torn off along the stream, as one mesh
            ico = [Vector(v_).normalized() for v_ in ((-1, t_, 0), (1, t_, 0), (-1, -t_, 0), (1, -t_, 0), (0, -1, t_), (0, 1, t_),
                                                      (0, -1, -t_), (0, 1, -t_), (t_, 0, -1), (t_, 0, 1), (-t_, 0, -1), (-t_, 0, 1))]
            tri = ((0, 11, 5), (0, 5, 1), (0, 1, 7), (0, 7, 10), (0, 10, 11), (1, 5, 9), (5, 11, 4), (11, 10, 2), (10, 7, 6), (7, 1, 8),
                   (3, 9, 4), (3, 4, 2), (3, 2, 6), (3, 6, 8), (3, 8, 9), (4, 9, 5), (2, 4, 11), (6, 2, 10), (8, 6, 7), (9, 8, 1))
            V_, F_ = [], []
            for k in range(46):
                q = pts[rj.randrange(1, len(pts))] + Vector((rj.gauss(0, .045), rj.gauss(0, .045), rj.gauss(0, .045)))
                r_ = rj.uniform(0.006, 0.016); n_ = len(V_)
                V_ += [tuple(q + Vector((v_.x * r_, v_.y * r_, v_.z * r_ * 2.2))) for v_ in ico]
                F_ += [(n_ + i_, n_ + j_, n_ + k_) for i_, j_, k_ in tri]
            drops = mesh_obj("jetdrops", V_, F_, white, smooth=True)
            for f in [1] + list(range(F(15.9), F(19.15), 2)):
                off = f == 1 or ((f // 2) % 2) != var_
                for c_ in (o, drops):
                    c_.hide_render = off; c_.hide_viewport = off
                    c_.keyframe_insert("hide_render", frame=f); c_.keyframe_insert("hide_viewport", frame=f)
    water = photo.water((-1.95, 1.95, -3.6, 3.4), z=0.0, col="2A6468", ripple=1.6)
    for f in range(F(15.7), F(19.3), 3):
        u = min(1.0, max(0.0, (f - F(15.95)) / (F(19.0) - F(15.95))))
        key_loc(water, f, (0, 0, 0.14 + 0.4 * u ** 0.8))
    for i, (x, y, kind) in enumerate(((-0.95, 0.75, "box"), (0.5, 0.85, "box"), (0.95, 1.5, "can"), (-0.85, 1.8, "can"))):
        o = pizza_box((x, y, 0.1), rz=i * 0.9) if kind == "box" else L.prop("can_rusted", (x, y, 0.1), rz=i, s=1.6)
        for f in range(F(15.7), F(19.3), 3):
            u = min(1.0, max(0.0, (f - F(15.95)) / (F(19.0) - F(15.95))))
            key_loc(o, f, (x + 0.04 * math.sin(f * 0.05 + i), y - 0.1 * u, 0.12 + 0.4 * u ** 0.8 + 0.012 * math.sin(f * 0.21 + i)))
    frng = random.Random(77)
    for i in range(22):                                        # froth riding on the flood
        x, y = frng.uniform(-1.6, 1.6), frng.uniform(0.1, 2.3)
        o = foam(x, y, frng.uniform(0.25, 0.6), frng.uniform(0.18, 0.4), rz=frng.uniform(0, 3))
        for f in range(F(15.7), F(19.3), 3):
            u = min(1.0, max(0.0, (f - F(15.95)) / (F(19.0) - F(15.95))))
            key_loc(o, f, (x + 0.03 * math.sin(f * 0.11 + i), y, 0.158 + 0.4 * u ** 0.8 + 0.0004 * i))
    photo.air((0, 0.6, 1.4), (3.7, 5.4, 2.7), 0.026, col="E8EDE8", motes=30)

    fino.face(1, eyes="surprised", mouth="wide", brows=10, brow_up=24)
    fino.gesture(1, "cheer", "both")
    fino.talk(F(16.3), F(17.2))
    fino.face(F(17.5), eyes="sad", mouth="frown", brows=10, brow_up=10)
    fino.gesture(F(17.45), "hold", "right"); fino.gesture(F(17.45), "rest", "left")
    wl = wallet(); fino.hold(wl, "right", F(17.5), F(20), offset=(0.06, -0.05, 0.06)); show(wl, F(17.5))


# ================================================================== PLACE 5: sunrise, the rent hatch
with D.place("dawn", exposure=-0.15):
    photo.light("afternoon", side=1, az=62, el=13, sid="belfast_sunset_puresky", haze=0.0035)
    sub = submarine()
    p0, yaw = Vector((0.0, 0.6, 0.0)), math.radians(-13)
    sub["rig"].location = p0; sub["rig"].rotation_euler = (0, 0, yaw)
    for f in range(F(18.5), FRAMES + 1, 3):
        key_loc(sub["body"], f, (0, 0, 0.022 * math.sin(f * 0.1)))
        key_rot(sub["body"], f, (0.009 * math.sin(f * 0.075), 0.004 * math.sin(f * 0.06 + 1), 0))
    fino, dadi = people_room((0, 0, 0), (0, 0, 0))
    aboard(fino, sub, 0.22, 0.08)
    aboard(dadi, sub, 1.42, 0.02)
    photo.water((-500, 500, -40, 900), z=0.0, col="12454C", ripple=0.7)
    rng = random.Random(41)
    for i in range(26):
        a = math.tau * i / 26
        q = p0 + Matrix.Rotation(yaw, 3, "Z") @ Vector((math.cos(a) * 2.3, math.sin(a) * 0.82, 0))
        foam(q.x + rng.uniform(-.08, .08), q.y + rng.uniform(-.06, .06), rng.uniform(0.4, 0.75), rng.uniform(0.22, 0.4), rz=a + yaw, z=0.014 + 0.0005 * i)
    for x, y, s, rz in ((-13, 40, 3.0, 1.4), (15, 55, 4.0, 0.3), (-28, 85, 5.5, 2.1), (6, 130, 5.0, 0.8), (6.2, 17, 0.6, 2.7)):
        L.prop("namaqualand_boulder_02", (x, y, -0.35 * s), rz=rz, s=s)
    for k in range(6):
        inked.cyl((-13, 40, 2.4 + k * 1.3), 1.15 - k * 0.1, 1.3, pl("B23A2C" if k % 2 == 0 else "EDE4D2", 0.7), verts=24, bevel=0.05)
    inked.cyl((-13, 40, 10.4), 0.5, 0.9, kit.glow("FFE2A0", 4.0)); inked.cyl((-13, 40, 11.1), 0.65, 0.4, pl("8E2F24", 0.5))
    # gulls
    for i, (x, y, z) in enumerate(((-2.2, 17, 6.2), (1.0, 21, 7.4), (3.4, 26, 6.6))):
        def gull():
            for s in (-1, 1):
                inked.box((s * 0.22, 0, 0.05), (0.46, 0.14, 0.03), pl("EDEAE0", 0.6), rot=(0, -s * 0.3, s * 0.12), bevel=0.4)
            inked.ball((0, 0, 0), 0.08, pl("EDEAE0", 0.6), scale=(0.8, 1.8, 0.8), sub=2)
        g = group(gull, (x, y, z))
        for f in range(F(18.8), FRAMES + 1, 5):
            key_loc(g, f, (x + (f - F(19)) * 0.008 * (1 if i % 2 else -1), y, z + 0.18 * math.sin(f * 0.13 + i * 2)))

    # the rent hatch: a brass coaming with a lid, four weeks of rent stacked inside
    hx, hy = 0.82, -0.3
    before = set(bpy.data.objects)
    br = brass()
    inked.cyl((hx, hy, DECK + 0.03), 0.29, 0.06, br, verts=48)
    torus((hx, hy, DECK + 0.065), 0.27, 0.028, br, maj=48)
    kit.cyl((hx, hy, DECK + 0.064), 0.25, 0.006, pl("2A120E", 0.8), v=48)
    for k in range(12):
        a = math.tau * k / 12
        inked.ball((hx + math.cos(a) * 0.27, hy + math.sin(a) * 0.27, DECK + 0.095), 0.014, br, sub=2)
    parent([o for o in bpy.data.objects if o not in before], sub["body"])
    hinge = empty((hx - 0.29, hy, DECK + 0.09), "hinge"); hinge.parent = sub["body"]
    before = set(bpy.data.objects)
    inked.cyl((0.29, 0, 0.02), 0.29, 0.045, inked.car_paint(CRIMSON), verts=48)
    torus((0.29, 0, 0.045), 0.2, 0.018, br, maj=48)
    for k in range(3):
        inked.box((0.29, 0, 0.06), (0.34, 0.022, 0.022), br, rot=(0, 0, k * math.pi / 3), bevel=0.3)
    parent([o for o in bpy.data.objects if o not in before], hinge)
    key_rot(hinge, 1, (0, 0, 0)); key_rot(hinge, F(19.15), (0, 0, 0))
    key_rot(hinge, F(19.5), (0, math.radians(-178), 0)); key_rot(hinge, F(19.65), (0, math.radians(-167), 0)); key_rot(hinge, F(19.8), (0, math.radians(-172), 0))
    for i, (dx, dy) in enumerate(((-0.15, -0.035), (-0.05, -0.06), (0.05, -0.06), (0.15, -0.035))):
        st = empty((0, 0, 0), "stack"); st.parent = sub["body"]
        for k in range(10):
            c = coin((hx + dx + 0.004 * ((k * 3) % 3 - 1), hy + dy, DECK + 0.08 + 0.02 * k), 0.052); c.parent = st
        f = F(19.45) + i * 5
        key_loc(st, 1, (0, 0, -0.2)); key_loc(st, f, (0, 0, -0.2)); key_loc(st, f + 6, (0, 0, 0.05)); key_loc(st, f + 9, (0, 0, 0.03))
    hl = bpy.data.lights.new("hatchglow", "POINT"); hl.color = (1.0, 0.72, 0.3); hl.shadow_soft_size = 0.06
    ho = bpy.data.objects.new("hatchglow", hl); S.collection.objects.link(ho); ho.location = (hx, hy - 0.05, DECK + 0.42); ho.parent = sub["body"]
    for f, e in ((1, 0.0), (F(19.3), 0.0), (F(19.8), 1.4), (F(21.2), 0.6)):
        hl.energy = e; hl.keyframe_insert("energy", frame=f)
    photo.air((0, 3, 2.4), (18, 16, 5), 0.007, col="FFE3CB", motes=0, wisps=0.5)

    dadi.face(1, eyes="smug", mouth="smirk", brows=-4)
    dadi.gesture(1, "point", "left")
    dadi.talk(F(21.05), F(22.6))
    fino.face(1, eyes="sad", mouth="frown", brows=8)
    fino.face(F(19.6), eyes="surprised", mouth="wide", brows=10, brow_up=24)
    fino.gesture(F(19.7), "mouth", "right")
    # the hug
    fino.move(F(21.6), F(22.1), (0.98, -0.02), ease="inout")
    fino.face(F(21.5), eyes="closed", mouth="closed", brows=0, brow_up=8)
    fino.gesture(F(21.4), "hold", "both")
    dadi.face(F(22.1), eyes="closed", mouth="smirk")
    dadi.gesture(F(22.1), "hold", "left")
    # ...and the charge
    fino.move(F(23.15), F(23.45), (0.42, 0.06), ease="out")
    fino.face(F(23.2), eyes="surprised", mouth="small", brows=12, brow_up=26)
    fino.gesture(F(23.2), "rest", "both")
    dadi.face(F(23.15), eyes="smug", mouth="smirk", brows=-8)
    dadi.gesture(F(23.15), "shrug", "left")
    dadi.talk(F(23.25), F(24.4))
    dawn_fino, dawn_dadi = fino, dadi


# ================================================================== SHOTS
D.hook(0.0, 1.15)
D.shot(0.0, 1.4, "sea", size="full", angle="eye", pos=(0.85, -5.3, 2.45), look=(-0.05, 0.6, 1.66), lens=34, move="dolly_in+arc_left", amount=0.35, ease="out", open="none", note="hook")
D.shot(1.4, 2.65, "sea", size="medium", angle="low", pos=(1.25, -4.05, 1.75), look=(0.1, 0.3, 1.9), lens=40, move="dolly_in", amount=0.45, note="palm")
D.shot(2.65, 4.15, "sea", size="close", angle="eye", pos=(-0.05, -2.15, 2.35), look=(-0.62, 0.92, 2.05), lens=55, move="arc_right", amount=0.5, note="the money")
D.shot(4.15, 6.55, "cabin", size="wide", angle="eye", pos=(0.3, -2.0, 1.75), look=(-0.02, 1.15, 1.08), lens=29, move="dolly_in+arc_right", amount=0.5, into="blend", note="take-out")
D.shot(6.55, 9.1, "cabin", size="medium", angle="eye", pos=(-0.15, -1.85, 1.5), look=(0.08, 1.0, 1.14), lens=33, move="truck_right", amount=0.5, note="rent")
D.shot(9.1, 10.75, "cabin", size="close", angle="low", pos=(-0.75, -0.95, 1.2), look=(-0.4, 1.05, 1.37), lens=45, move="dolly_in", amount=0.9, note="my money")
D.shot(10.75, 12.5, "control", size="full", angle="eye", pos=(0.3, -1.3, 1.55), look=(-0.2, 1.45, 1.34), lens=32, move="dolly_in", amount=0.55, into="whip_left", note="sale")
D.shot(12.5, 14.25, "control", size="close", angle="high", pos=(0.72, -0.78, 1.72), look=(0.22, 1.25, 1.14), lens=41, move="arc_left", amount=0.6, note="cake")
D.shot(14.25, 15.95, "control", size="ecu", angle="top", pos=(0.74, 0.52, 2.0), look=(0.73, 1.05, 0.83), lens=44, move="dolly_in", amount=0.45, note="phone")
D.shot(15.95, 17.55, "engine", size="wide", angle="low", pos=(-0.15, -1.75, 0.82), look=(0.08, 1.45, 1.38), lens=28, move="dolly_in+arc_left", amount=0.6, roll=4.0, into="push", note="burst")
D.shot(17.55, 19.05, "engine", size="close", angle="eye", pos=(-0.72, -0.95, 1.55), look=(-0.3, 1.15, 1.24), lens=43, move="dolly_in", amount=0.6, note="broke")
D.shot(19.05, 20.95, "dawn", size="medium", angle="high", pos=(1.0, -2.7, 3.25), look=(0.72, 0.28, 1.68), lens=40, move="dolly_in", amount=0.55, into="blend", note="rent hatch")
D.shot(20.95, 23.15, "dawn", size="full", angle="eye", pos=(1.75, -3.45, 2.35), look=(0.8, 0.4, 2.0), lens=36, move="arc_right", amount=0.7, note="emergency money")
D.shot(23.15, 25.0, "dawn", size="medium", angle="low", pos=(0.45, -3.3, 1.8), look=(0.8, 0.4, 2.02), lens=39, move="dolly_in", amount=0.25, note="hug charge")
D.flash(16.0, 0.6)

inked.ready(FRAMES)
D.finish()
inked.finish(D, FRAMES)
inked.sparkle(D, dawn_dadi, 21.1, size=55, offset=(0.36, -0.1, 0.3))
_star = render.FX[-1]
render.FX[-1] = lambda base, f: _star(base, f) if f < F(23.15) else base      # the glow ends where the charge begins

# ================================================================== CAPTIONS
ov = Overlay(S)
ov.text("Why is Dadi", "caption", 1, F(2.15), y=1248 / 1920, cards=False)
ov.text("charging him rent?", "caption", 1, F(2.15), y=1335 / 1920, cards=False)
ov.text("₹8,000 for", "caption", F(2.15), F(3.0), cards=False)
ov.text("one month.", "caption", F(3.0), F(4.15), cards=False)
ov.text("Week one:", "caption", F(4.15), F(5.0), cards=False)
ov.text("₹3,000 on take-out.", "caption", F(5.0), F(6.45), cards=False)
ov.text("So Dadi charges", "caption", F(6.45), F(7.6), cards=False)
ov.text("₹500 bunk rent, weekly.", "caption", F(7.6), F(9.4), cards=False)
ov.text("On MY money?!", "caption", F(9.4), F(10.75), cards=False)
ov.text("Day 12: shoe sale.", "caption", F(10.75), F(11.75), cards=False)
ov.text("Skipped.", "caption", F(11.75), F(12.55), cards=False)
ov.text("Day 18: birthday.", "caption", F(12.55), F(13.4), cards=False)
ov.text("He baked.", "caption", F(13.4), F(14.25), cards=False)
ov.text("Day 24: cracked phone.", "caption", F(14.25), F(15.1), cards=False)
ov.text("Repaired.", "caption", F(15.1), F(15.95), cards=False)
ov.text("Day 29:", "caption", F(15.95), F(16.7), cards=False)
ov.text("₹2,000 burst pipe.", "caption", F(16.7), F(18.2), cards=False)
ov.text("Broke!", "caption", F(18.2), F(19.05), cards=False)
ov.text("Rent saved:", "caption", F(19.05), F(19.8), cards=False)
ov.text("₹500 × 4 weeks = ₹2,000.", "caption", F(19.8), F(21.0), cards=False)
ov.text("Your emergency money.", "caption", F(21.0), F(22.35), cards=False)
ov.text("You're welcome.", "caption", F(22.35), F(23.2), cards=False)
ov.text("Hug charge: ₹50.", "caption", F(23.2), FRAMES + 1, cards=False)
assert 500 * 4 == 2000 and 8000 - 3000 - 500 * 4 > 0

render.run(S, ov, render.cli())
