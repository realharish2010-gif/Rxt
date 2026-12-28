"""The advance slip v. Shanti: a courtroom comedy in real places (Photorealism)."""
import math
import os
import random
import sys
import tempfile

sys.path.insert(0, os.environ["STYLE_SKILL"])
import bpy
import bmesh                                 # only there once bpy is loaded
from mathutils import Matrix, Vector
from PIL import Image, ImageDraw, ImageFont

import buddy as B
import engine
import film
import kit
import places
import setlib as L
from typography import Overlay

DUR = 25.0
FRAMES = int(round(DUR * 30))
F = places.Director.frame
SC = .52                                    # one size for Shanti, Ritu and the judge

kit.reset(seed=41)
S = engine.setup(FRAMES)
D = places.Director(S, FRAMES)
R = random.Random(5)


# ---------- the money, computed ----------
def fv(months, pay=30 * 30, yearly=.06):
    r = yearly / 12
    return pay * ((1 + r) ** months - 1) / r


assert (round(fv(48)), round(fv(96)), round(fv(144))) == (48688, 110546, 189135), (fv(48), fv(96), fv(144))

T_C1 = (12.85, 13.80)                       # counter: years 0 to 4
T_C2 = (13.85, 15.20)                       # years 4 to 8
T_C3 = (18.50, 19.35)                       # years 8 to 12, after the guess


def _count(f, v0, v1, f0, f1):
    """The same curve Overlay.counter shows, so the coins match the number."""
    if f >= f1:
        return v1
    n = len(range(f0, f1, 2))
    u = ((f - f0) // 2) / n
    return v0 + (v1 - v0) * u * u * (3 - 2 * u)


def value_at(f):
    if f < F(T_C1[0]):
        return 900
    if f < F(T_C2[0]):
        return _count(f, 900, 48688, F(T_C1[0]), F(T_C1[1]))
    if f < F(T_C3[0]):
        return _count(f, 48688, 110546, F(T_C2[0]), F(T_C2[1]))
    return _count(f, 110546, 189135, F(T_C3[0]), F(T_C3[1]))


def nobs(f):
    return max(2, int(round(value_at(f) / 2500)))          # one coin for every Rs 2,500


# ================================================================ the advance slip, a character
FONT = kit.FONT
TMP = os.path.join(tempfile.gettempdir(), "slip_faces")


def slip_texture(mood):
    os.makedirs(TMP, exist_ok=True)
    W, H = 640, 880
    rnd = random.Random(3)
    base = Image.new("RGB", (W, H), (236, 148, 166))
    px = base.load()
    for y in range(0, H, 2):
        for x in range(0, W, 2):
            k = rnd.randint(-9, 9)
            c = (236 + k, 148 + k, 166 + k)
            px[x, y] = px[x + 1, y] = px[x, y + 1] = px[x + 1, y + 1] = c
    d = ImageDraw.Draw(base)
    for y in range(268, H - 40, 52):
        d.line([(34, y), (W - 34, y)], fill=(178, 112, 150), width=3)
    d.line([(76, 24), (76, H - 24)], fill=(196, 70, 90), width=4)
    ink = (58, 18, 40)
    f1, f2 = ImageFont.truetype(FONT, 88), ImageFont.truetype(FONT, 128)
    # printed on the slip itself; listed in meta.json on_screen as "ADVANCE ₹10,000" so the money check reads it
    d.multiline_text((W / 2 + 14, 84), "ADVANCE", font=f1, fill=ink, anchor="mm")
    d.multiline_text((W / 2 + 14, 204), "₹10,000", font=f2, fill=ink, anchor="mm")
    d.line([(100, 280), (W - 60, 280)], fill=ink, width=8)
    # a round rubber stamp (no letters) and a signature scrawl
    for rr, wd in ((78, 10), (56, 5)):
        d.ellipse([500 - rr, 755 - rr, 500 + rr, 755 + rr], outline=(178, 30, 52), width=wd)
    d.line([(465, 755), (492, 780), (540, 728)], fill=(178, 30, 52), width=12, joint="curve")
    pts = [(110 + i * 7, 790 + 22 * math.sin(i * .9) * math.sin(i * .17 + .4)) for i in range(34)]
    d.line(pts, fill=(30, 40, 120), width=5, joint="curve")

    ex, ey, my = (222, 438), 430, 590
    white = (255, 255, 255)

    def ell(cx, cy, rx, ry, fill=None, outline=None, width=0):
        d.ellipse([cx - rx, cy - ry, cx + rx, cy + ry], fill=fill, outline=outline, width=width)

    def brow(x, tilt, y):
        sg = 1 if x < W / 2 else -1
        d.line([(x - 52 * sg, y - tilt * 20), (x + 48 * sg, y + tilt * 20)], fill=ink, width=19)

    if mood == "sad":
        for x in ex:
            ell(x, ey, 62, 72, white, ink, 9)
            ell(x, ey + 14, 36, 40, ink)
            ell(x - 14, ey - 2, 14, 16, white)
            ell(x + 14, ey + 30, 7, 7, white)
            brow(x, -1.3, ey - 100)
        d.arc([265, my - 8, 395, my + 90], 210, 330, fill=ink, width=16)
    elif mood == "cry":
        for x in ex:
            sg = 1 if x < W / 2 else -1
            d.line([(x - 48 * sg, ey - 34), (x + 36 * sg, ey), (x - 48 * sg, ey + 34)], fill=ink, width=20, joint="curve")
            brow(x, -1.6, ey - 92)
            d.line([(x, ey + 50), (x - 8 * sg, ey + 150)], fill=(150, 214, 255), width=26)
        ell(330, my + 34, 70, 74, (80, 10, 30), ink, 9)
        ell(330, my + 72, 44, 28, (255, 112, 128))
    elif mood == "angry":
        for x in ex:
            ell(x, ey, 56, 60, white, ink, 9)
            ell(x, ey + 8, 24, 26, ink)
            ell(x - 9, ey - 1, 8, 9, white)
            brow(x, 2.0, ey - 70)
        d.polygon([(285, my - 8), (375, my - 8), (408, my + 100), (252, my + 100)], fill=(80, 10, 30), outline=ink, width=10)
        d.rectangle([290, my - 3, 370, my + 14], fill=white)
        ell(330, my + 80, 44, 16, (255, 112, 128))
    else:                                                       # fainted
        for x in ex:
            d.line([(x - 40, ey - 40), (x + 40, ey + 40)], fill=ink, width=22)
            d.line([(x - 40, ey + 40), (x + 40, ey - 40)], fill=ink, width=22)
        d.line([(250 + i * 16, my + 30 + 18 * math.sin(i * 1.5)) for i in range(11)], fill=ink, width=15, joint="curve")
        ell(372, my + 66, 28, 34, (255, 112, 128), ink, 6)
    p = os.path.join(TMP, f"slip_{mood}.png")
    base.save(p)
    return p


def slip_mat(mood):
    m = bpy.data.materials.new("slip_" + mood)
    m.use_nodes = True
    m["rxt_up"] = 1
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(slip_texture(mood))
    nt.links.new(tex.outputs["Color"], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = .72
    b.inputs["Sheen Weight"].default_value = .25
    tc = nt.nodes.new("ShaderNodeTexCoord")
    no = nt.nodes.new("ShaderNodeTexNoise")
    no.inputs["Scale"].default_value, no.inputs["Detail"].default_value = 90, 5
    nt.links.new(tc.outputs["Object"], no.inputs["Vector"])
    bp = nt.nodes.new("ShaderNodeBump")
    bp.inputs["Strength"].default_value, bp.inputs["Distance"].default_value = .6, .004
    nt.links.new(no.outputs["Fac"], bp.inputs["Height"])
    nt.links.new(bp.outputs["Normal"], b.inputs["Normal"])
    return m


PW, PH, PZ = .50, .68, .17                  # the paper: width, height, its bottom edge above the ground


def paper_mesh(name):
    nx, nz = 24, 34
    verts, uvs, faces = [], [], []
    for k in range(nz + 1):
        v = k / nz
        for i in range(nx + 1):
            u = i / nx
            x, z = (u - .5) * PW, v * PH
            y = .045 * (2 * u - 1) ** 2                                  # edges bend back
            y += .012 * max(0, 1 - abs(v - .36) / .05) - .009 * max(0, 1 - abs(v - .69) / .05)   # fold creases
            c = max(0, (u - .72) / .28) * max(0, (v - .82) / .18)        # one corner curls forward
            y -= .09 * c
            z -= .035 * c
            y += .006 * math.sin(u * 7 + v * 11)
            verts.append((x, y, PZ + z))
            uvs.append((u, v))
    for k in range(nz):
        for i in range(nx):
            a = k * (nx + 1) + i
            faces.append((a, a + 1, a + nx + 2, a + nx + 1))
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    uv = me.uv_layers.new()
    for poly in me.polygons:
        poly.use_smooth = True
        for li in poly.loop_indices:
            uv.data[li].uv = uvs[me.loops[li].vertex_index]
    return me


class Slip:
    def __init__(self, loc, rz, name="slip"):
        self.g = kit.empty(loc, name)
        self.g.rotation_euler.z = rz
        self.root = kit.empty((0, 0, 0), name + "_body")
        self.root.parent = self.g
        self.faces = {}
        for mood in ("sad", "cry", "angry", "faint"):
            me = paper_mesh(f"{name}_{mood}")
            me.materials.append(bpy.data.materials.get("slip_" + mood) or slip_mat(mood))
            o = bpy.data.objects.new(f"{name}_{mood}", me)
            bpy.context.scene.collection.objects.link(o)
            o.parent = self.root
            md = o.modifiers.new("thick", "SOLIDIFY")
            md.thickness, md.offset = .006, 0
            self.faces[mood] = o
        ink, glove, shoe = B._rubber(), B._cotton(), B._leather()
        self.arms, self.legs = [], []
        for sd in (-1, 1):
            p = kit.empty((sd * (PW / 2 - .02), .045, PZ + .30), "slip_arm")
            p.parent = self.root
            for o in (kit.cyl((0, 0, -.11), .022, .22, ink, 12, smooth=True),
                      kit.ball((0, -.01, -.245), (.062, .055, .07), glove, 32),
                      kit.ball((-.045 * sd, -.035, -.215), (.024, .024, .04), glove, 16),
                      kit.cyl((0, 0, -.19), .038, .025, glove, 24, bev=.01, smooth=True)):
                o.parent = p
            self.arms.append(p)
            q = kit.empty((sd * .13, .02, PZ + .03), "slip_leg")
            q.parent = self.root
            for o in (kit.cyl((0, 0, -.08), .024, .17, ink, 12, smooth=True),
                      kit.ball((0, -.035, -.145), (.072, .11, .05), shoe, 32),
                      kit.cyl((0, -.035, -.183), .078, .022, B._sole(), 32, bev=.006, smooth=True)):
                o.parent = q
            self.legs.append(q)
        water = kit.mat("BFE3FF", .03, .0, coat=1.0)
        self.tears = []
        for k in range(8):
            t = kit.ball((0, 0, 0), (.017, .014, .024), water, 16)
            t.parent = self.root
            self.tears.append(t)
        self.base = Vector(loc)

    def animate(self, mood_at, act_at):
        """mood_at(f) -> face; act_at(f) -> dict(shake, hop, a0, a1, fall)."""
        prev = {}
        for f in range(1, FRAMES + 1):
            m, a, t = mood_at(f), act_at(f), f / 30
            for name, o in self.faces.items():
                vis = name == m
                if prev.get(name) != vis:
                    o.hide_render = o.hide_viewport = not vis
                    o.keyframe_insert("hide_render", frame=f)
                    o.keyframe_insert("hide_viewport", frame=f)
                    prev[name] = vis
            fall = a.get("fall", 0.0)
            hop = abs(math.sin(t * 9)) * a.get("hop", 0.0) + abs(math.sin(t * 2.6)) * .012 * (1 - min(fall, 1))
            sh = math.sin(t * 24) * a.get("shake", 0.0)
            self.root.location = (.24 * min(fall, 1), 0, hop + .22 * min(fall, 1) ** 2)
            self.root.rotation_euler = (0, -1.42 * fall + sh, sh * .6)
            self.root.keyframe_insert("location", frame=f)
            self.root.keyframe_insert("rotation_euler", frame=f)
            for p, sd, ang in ((self.arms[0], -1, a.get("a0", .45)), (self.arms[1], 1, a.get("a1", .45))):
                p.rotation_euler = (0, -sd * (ang + math.sin(t * 5 + sd) * .06), 0)
                p.keyframe_insert("rotation_euler", frame=f)
            crying = m == "cry"
            for k, tear in enumerate(self.tears):
                u = ((f + k * 5) % 20) / 20
                sd = -1 if k % 2 else 1
                tear.location = (sd * (.09 + .17 * u), -.045 - .02 * u, PZ + .36 + .09 * math.sin(u * math.pi) - .35 * u * u)
                tear.hide_render = tear.hide_viewport = not (crying and (k < 6 or u > .2))
                for path in ("location", "hide_render", "hide_viewport"):
                    tear.keyframe_insert(path, frame=f)


def ss(a, b, f):
    u = min(max((f - a) / max(1, b - a), 0), 1)
    return u * u * (3 - 2 * u)


# ================================================================ set pieces
def ledger_protos():
    cols = [("brown_leather", "7A3E22"), ("brown_leather", "3B2417"), ("rough_linen", "B8606E"), ("rough_linen", "2F4A3C"),
            ("rough_linen", "A78B5C"), ("brown_leather", "5E1F1F"), ("rough_linen", "33415C"), ("rough_linen", "C98A8F")]
    paper = L.surface("white_plaster_02", .25, tint="E9DFC4", keep=.2)
    band = kit.mat("D9C9A0", .7)
    brass = kit.mat("C89B4A", .35, 1.0)
    out = []
    for sid, tint in cols:
        cover = L.surface(sid, .35, tint=tint, keep=.15)
        out.append((cover, paper, band, brass))
    return out


def ledger(loc, w, d, h, mats, rz=0.0, lean=0.0):
    cover, paper, band, brass = mats
    root = kit.empty(loc, "ledger")
    root.rotation_euler = (0, lean, rz)
    parts = [kit.cube((-w / 2 + .006, 0, h / 2), (.012, d, h), cover, bev=.003),
             kit.cube((w / 2 - .006, 0, h / 2), (.012, d, h), cover, bev=.003),
             kit.cube((0, -d / 2 + .008, h / 2), (w, .02, h), cover, bev=.008),
             kit.cube((0, .006, h / 2), (w - .022, d - .03, h - .018), paper, bev=.002),
             kit.cube((0, -d / 2 - .004, h * .68), (w * .74, .004, h * .16), band, bev=.001),
             kit.cube((0, -d / 2 - .003, h * .22), (w + .002, .004, .012), brass)]
    for o in parts:
        o.parent = root
    return root


def shelf_unit(at, right, away, mats, seed):
    """One scanned bookshelf filled with ledgers on every board."""
    rz = at.facing(0)
    loc = at.at(right, away)
    o = L.prop("wooden_bookshelf_worn", loc, rz=rz)
    bpy.context.view_layer.update()
    W, Dp, H = L.size("wooden_bookshelf_worn")
    levels, start, down = [], Vector((-W / 2 + .12, 0, H + .02)), Vector((0, 0, -1))
    for _ in range(14):
        hit, q, nrm, _ = o.ray_cast(start, down)
        if not hit:
            break
        if nrm.z > .7:
            levels.append(q.z)
        start = q + down * .014
    levels = sorted(z for z in levels if .02 < z < H - .2)
    rnd = random.Random(seed)
    M = Matrix.Rotation(rz, 3, "Z")
    for i, z in enumerate(levels):
        room = (levels[i + 1] - z - .05) if i + 1 < len(levels) else .34
        x = -W / 2 + .12
        while x < W / 2 - .16:
            w = rnd.uniform(.05, .11)
            h = max(.1, room * rnd.uniform(.66, .93))
            if rnd.random() < .09:
                x += .09
                continue
            lean = rnd.uniform(-.02, .02) if rnd.random() < .85 else rnd.uniform(.08, .16)
            p = loc + M @ Vector((x + w / 2, -.04 + rnd.uniform(-.02, .02), z + .002))
            ledger(p, w, min(.3, Dp - .16), h, rnd.choice(mats), rz, lean)
            x += w + rnd.uniform(.004, .014) + (h * lean if lean > .05 else 0)
    return o


def bench(at, right, away):
    """A judge's bench in dark wood: overhanging top, raised panels, a brass strip and a sound block."""
    wood = L.surface("dark_wood", .9, tint="6A3A1E", keep=.45, coat=.35)
    deep = L.surface("dark_wood", .9, tint="3E2010", keep=.45, coat=.2)
    brass = kit.mat("C89B4A", .3, 1.0)
    root = kit.empty(at.at(right, away), "bench")
    root.rotation_euler.z = at.facing(0)
    W = 1.9
    parts = [kit.cube((0, 0, .44), (W - .1, .42, .76), wood, bev=.008),
             kit.cube((0, -.02, .045), (W, .52, .09), deep, bev=.012),
             kit.cube((0, -.02, .87), (W + .08, .56, .06), deep, bev=.016),
             kit.cube((0, -.02, .825), (W - .02, .49, .035), wood, bev=.006),
             kit.cube((0, -.232, .775), (W - .16, .012, .02), brass, bev=.004)]
    for x in (-.6, 0, .6):
        parts.append(kit.cube((x, -.216, .43), (.5, .016, .56), deep, bev=.006))
        parts.append(kit.cube((x, -.232, .43), (.40, .022, .46), wood, bev=.016))
    for x in (-W / 2 + .06, -.30, .30, W / 2 - .06):
        parts.append(kit.cube((x, -.222, .44), (.07, .035, .74), wood, bev=.012))
    parts.append(kit.cyl((.72, -.06, .925), .085, .05, deep, 40, bev=.012, smooth=True))
    for o in parts:
        o.parent = root
    return root


def wig(judge):
    """A judge's wig in white cotton curls, sitting on the coin (never over the face)."""
    cot = B._cotton()
    bpy.ops.mesh.primitive_torus_add(major_radius=.085, minor_radius=.058, major_segments=24, minor_segments=10)
    src = bpy.context.object
    src.data.materials.append(cot)
    for p in src.data.polygons:
        p.use_smooth = True

    def curl(x, y, z, k=1.0):
        o = src.copy()
        bpy.context.scene.collection.objects.link(o)
        o.parent = judge.root
        o.location = (x, y, z)
        o.rotation_euler = (math.pi / 2 + R.uniform(-.2, .2), R.uniform(-.2, .2), R.uniform(-.3, .3))
        o.scale = (k,) * 3
        fill = kit.ball((x, y + .06, z), .10 * k, cot, 16)
        fill.parent = judge.root

    for i in range(15):                                     # the crown, two rows deep
        a = math.radians(14 + i * 152 / 14)
        curl(1.08 * math.cos(a), -.10, 1.08 * math.sin(a), 1.15)
        curl(1.06 * math.cos(a), .10, 1.06 * math.sin(a), 1.1)
    for i in range(9):                                      # the front row, above the brows
        a = math.radians(48 + i * 84 / 8)
        curl(.91 * math.cos(a), -.24, .91 * math.sin(a), 1.05)
    for sd in (-1, 1):                                      # the long side flaps
        for j, z in enumerate((.20, .02, -.16, -.34, -.52)):
            curl(sd * 1.08, -.14, z, 1.2)
            curl(sd * 1.27, -.08, z - .08, 1.0)
    bpy.data.objects.remove(src)


def gavel(judge):
    """Held in the judge's right glove: the handle runs on past the hand, the head lies across it."""
    wood = L.surface("dark_wood", .4, tint="8A5226", keep=.5, coat=.5)
    brass = kit.mat("D5A54E", .25, 1.0)
    arm = judge.arms[1]
    parts = [kit.cyl((0, -.06, -.95), .05, .62, wood, 20, bev=.012, smooth=True),
             kit.cyl((0, -.06, -1.31), .17, .52, wood, 40, rot=(0, math.pi / 2, 0), bev=.04, smooth=True),
             kit.cyl((-.16, -.06, -1.31), .178, .05, brass, 40, rot=(0, math.pi / 2, 0), bev=.008, smooth=True),
             kit.cyl((.16, -.06, -1.31), .178, .05, brass, 40, rot=(0, math.pi / 2, 0), bev=.008, smooth=True)]
    for o in parts:
        o.parent = arm


def coin_mesh():
    """One heavy struck coin of the buddy's own gold: milled edge, raised rim and boss."""
    gold = B._rim_mat(False)
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=72, radius1=.19, radius2=.19, depth=.026)
    me = bpy.data.meshes.new("stack_coin")
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new("stack_coin_src", me)
    bpy.context.scene.collection.objects.link(o)
    md = o.modifiers.new("b", "BEVEL")
    md.width, md.segments, md.limit_method = .006, 2, "ANGLE"
    dg = bpy.context.evaluated_depsgraph_get()
    out = bpy.data.meshes.new_from_object(o.evaluated_get(dg))
    out.materials.clear()
    out.materials.append(gold)
    bpy.data.objects.remove(o)
    return out


# ================================================================ PLACES
# ---- home: the offer, and the no ----
with D.place("home", "comfy_cafe/corner", ev=.12) as at:
    shanti_h = at.buddy(right=.50, away=.05, turn=-12, scale=SC, seed=3)
    ritu_h = at.buddy(right=-.56, away=.02, turn=24, scale=SC, seed=9, metal="silver")
    shanti_h.pose(1, F(1.0), bob=.4)
    shanti_h.pose(F(1.0) + 1, F(2.6), bob=.2, cheer=.28)
    shanti_h.pose(F(2.6) + 1, FRAMES, bob=.5)
    face = at.facing(-12)
    for f, d in ((F(.95), 0), (F(1.15), -.45), (F(1.4), .42), (F(1.65), -.42), (F(1.9), .34), (F(2.2), 0), (F(3.9), 0),
                 (F(4.2), -.4), (F(4.45), .36), (F(4.7), -.3), (F(4.95), 0)):
        kit.key(shanti_h.g, "rotation_euler", f, (0, 0, face + d))
    shanti_h.mood("bored", 1)
    shanti_h.mood("smug", F(1.7))
    shanti_h.mood("determined", F(4.1))
    ritu_h.pose(1, F(2.2), bob=.6, point=.75)
    ritu_h.pose(F(2.2) + 1, FRAMES, bob=.45, point=.3)
    ritu_h.mood("happy", 1)
    ritu_h.mood("shocked", F(1.35))
    ritu_h.mood("worried", F(4.6))
    shanti_h.finish(FRAMES)
    ritu_h.finish(FRAMES)
    slip_h = Slip(at.at(-.04, -.34), at.facing(4), "slip_home")
    slip_h.animate(lambda f: "sad" if f < F(1.3) else ("sad" if f < F(4.2) else "cry"),
                   lambda f: dict(a0=.5 + 1.5 * ss(F(.55), F(.8), f) * (1 - ss(F(1.4), F(1.9), f)),
                                  a1=.5 + 1.5 * ss(F(.55), F(.8), f) * (1 - ss(F(1.4), F(1.9), f)),
                                  shake=.035 if f > F(4.2) else 0.0))
    L.prop("wooden_bucket_01", at.at(1.02, -.32), rz=at.facing(20), h=.34)
    L.prop("wooden_broom", at.at(1.10, -.12), rz=at.facing(10), h=1.18, rot=(0, -.10, at.facing(10)))

# ---- the court ----
with D.place("court", "mirrored_hall/hall", ev=-.2) as at:
    bench(at, 0.0, .55)
    judge = at.buddy(right=-.04, away=1.02, scale=SC, seed=11)
    judge.g.location.z += .42
    wig(judge)
    gavel(judge)
    UP_, HIT = 2.45, 1.10
    keys = [(1, 1.9), (F(5.40), UP_), (F(5.66), UP_), (F(5.80), HIT), (F(5.95), HIT + .14), (F(6.30), UP_), (F(6.48), HIT),
            (F(6.65), HIT + .14), (F(7.2), 1.5), (F(9.4), 1.5), (F(15.6), 1.25), (F(16.0), 1.35), (F(16.42), UP_ + .12),
            (F(16.62), 1.82), (FRAMES, 1.82)]
    for f, a1 in keys:
        kit.key(judge.arms[1], "rotation_euler", f, (0, -a1, 0))
    for f in (1, F(5.4), F(5.8), F(16.62), FRAMES):
        kit.key(judge.arms[0], "rotation_euler", f, (0, {1: .2}.get(f, .45), 0))
    for f, z, rz in ((1, 1.5, 0), (F(5.66), 1.56, -.03), (F(5.82), 1.44, .04), (F(6.3), 1.55, -.03), (F(6.5), 1.45, .03),
                     (F(6.9), 1.5, 0), (F(16.0), 1.5, 0), (F(16.62), 1.57, -.07), (FRAMES, 1.57, -.07)):
        kit.key(judge.root, "location", f, (0, 0, z))
        kit.key(judge.root, "rotation_euler", f, (0, rz, 0))
    judge.mood("determined", 1)
    judge.mood("shocked", F(16.3))
    judge.finish(FRAMES)
    shanti_c = at.buddy(right=.66, away=-.12, turn=-22, scale=SC, seed=3)
    shanti_c.pose(1, FRAMES, bob=.45)
    shanti_c.mood("bored", 1)
    shanti_c.mood("smug", F(8.0))
    shanti_c.finish(FRAMES)
    slip_c = Slip(at.at(-.52, -.45), at.facing(14), "slip_court")
    slip_c.animate(lambda f: "cry" if f < F(7.55) else "angry",
                   lambda f: (dict(shake=.04, a0=.35, a1=1.75 + .2 * math.sin(f * .7)) if f < F(7.55)
                              else dict(shake=.02, hop=.07, a0=2.3 + .3 * math.sin(f * .9), a1=2.3 - .3 * math.sin(f * .9))))
    for o in (shanti_c.g, slip_c.g):                 # the judge is alone on screen while time stands still
        home = o.location.copy()
        for f, gone in ((1, 0), (F(15.75) - 1, 0), (F(15.75), 1), (FRAMES, 1)):
            kit.key(o, "location", f, home - Vector((0, 0, 12 * gone)))
    mats = ledger_protos()
    for k, (w, h) in enumerate(((.06, .30), (.05, .28), (.075, .31))):     # case files lying on the bench
        o = ledger(at.at(-.70, .50, .902 + k * .06), .056, .24, .30, mats[(k * 2 + 1) % 8], at.facing(8 - 7 * k))
        o.rotation_euler = (0, math.pi / 2, at.facing(8 - 7 * k))
        o.location.x -= 0.0

# ---- the record room: twelve shelves of years, and the coins ----
with D.place("records", "mirrored_hall/doors", ev=-.3) as at:
    mats = ledger_protos()
    for k, (x, aw) in enumerate(((-1.42, 1.22), (.0, 1.32), (1.42, 1.22))):
        shelf_unit(at, x, aw, mats, seed=31 + k)
    for x, aw, turn, h in ((-1.05, .68, 18, .30), (1.12, .72, -14, .36)):
        L.prop("cardboard_box_01", at.at(x, aw), rz=at.facing(turn), h=h)
    for k in range(5):                                             # a pile of old ledgers on the floor
        o = ledger(at.at(.80 + R.uniform(-.02, .02), .34, .001 + .072 * k), .068, .26, .34, mats[(k * 3) % 8], at.facing(R.uniform(-18, 18)))
        o.rotation_euler.y = math.pi / 2
    L.prop("vintage_suitcase", at.at(-1.02, .36), rz=at.facing(24), h=.40)
    PITCH = .029
    me = coin_mesh()
    most = 76
    for k in range(most):
        o = bpy.data.objects.new(f"coin{k:02d}", me)
        bpy.context.scene.collection.objects.link(o)
        pos = at.at(.02 + R.uniform(-.007, .007), R.uniform(-.007, .007), .014 + k * PITCH)
        o.rotation_euler.z = R.uniform(0, 6.28)
        o.location = pos
        start = next((f for f in range(1, FRAMES + 1) if nobs(f) > k), None)
        if start is None or start > 1:
            o.hide_render = o.hide_viewport = True
            o.keyframe_insert("hide_render", frame=1)
            o.keyframe_insert("hide_viewport", frame=1)
        if start and start > 1:
            o.hide_render = o.hide_viewport = False
            o.keyframe_insert("hide_render", frame=start)
            o.keyframe_insert("hide_viewport", frame=start)
            for df, dz in ((0, .22), (2, .08), (4, 0.0)):
                o.location = pos + Vector((0, 0, dz))
                o.keyframe_insert("location", frame=start + df)
    TS = .23
    tiny = at.buddy(right=.02, away=0, scale=TS, seed=21)
    z0 = tiny.g.location.z
    tiny.pose(1, F(10.2), bob=.5, wave=.55)
    tiny.pose(F(10.2) + 1, F(12.8), bob=.5, point=.8)
    tiny.pose(F(12.8) + 1, F(19.35), bob=.35, cheer=.45)
    tiny.pose(F(19.35) + 1, FRAMES, bob=1.0, cheer=1.0)
    tiny.mood("determined", 1)
    tiny.mood("happy", F(10.2))
    tiny.mood("grin", F(12.9))
    tiny.finish(FRAMES)
    for f in range(1, FRAMES + 1):                                 # it rides on top of its pile
        kit.key(tiny.g, "location", f, (tiny.g.location.x, tiny.g.location.y, z0 + nobs(f) * PITCH - .004))
    slip_r = Slip(at.at(-.49, -.26), at.facing(16), "slip_records")
    seat = slip_r.g.location.copy()                  # the plaintiff comes in after the witness shot
    for f, gone in ((1, 1), (F(12.8) - 1, 1), (F(12.8), 0)):
        kit.key(slip_r.g, "location", f, seat - Vector((0, 0, 12 * gone)))
    FALL = F(19.9)
    slip_r.animate(lambda f: "angry" if f < F(10.6) else ("sad" if f < F(19.3) else ("cry" if f < FALL + 6 else "faint")),
                   lambda f: dict(a0=1.9 if f < F(10.6) else .4 + 1.8 * ss(FALL, FALL + 12, f),
                                  a1=1.9 if f < F(10.6) else .4 + 1.8 * ss(FALL, FALL + 12, f),
                                  shake=.05 if F(19.3) <= f < FALL else 0.0,
                                  fall=ss(FALL + 2, FALL + 16, f) - (.08 * math.sin(min(max((f - FALL - 16) / 8, 0), 1) * math.pi))))

# ---- outside, in the sun ----
with D.place("steps", "borghese_gardens/villa") as at:
    ritu_v = at.buddy(right=-.47, away=0, turn=20, scale=SC, seed=9, metal="silver")
    shanti_v = at.buddy(right=.47, away=-.05, turn=-20, scale=SC, seed=3)
    ritu_v.pose(1, F(22.6), bob=.5)
    ritu_v.pose(F(22.6) + 1, FRAMES, bob=.5, point=.55, lean=.25)
    ritu_v.mood("worried", 1)
    ritu_v.mood("grin", F(22.55))
    shanti_v.pose(1, F(23.6), bob=.4)
    shanti_v.pose(F(23.6) + 1, FRAMES, bob=.6, wave=.35)
    shanti_v.mood("smug", 1)
    shanti_v.mood("wink", F(23.6))
    ritu_v.finish(FRAMES)
    shanti_v.finish(FRAMES)

# ================================================================ SHOTS
P = D.places
h, c, v = P["home"], P["court"], P["steps"]
D.shot(0.0, 2.5, "home", shanti_h, size="full", angle="eye", move="dolly_in", amount=.35, open="rush",
       pos=h.at(.0, -3.45, 1.30), look=h.at(.0, -.1, .98), lens=27, note="the offer and the head shake")
D.shot(2.5, 5.6, "home", ritu_h, size="medium", angle="eye", move="truck_right", amount=.3,
       pos=h.at(-.06, -2.75, 1.22), look=h.at(-.17, -.1, 1.10), lens=31, note="who offered, and how much")
D.shot(5.6, 7.55, "court", judge, size="wide", angle="eye", move="dolly_in", amount=.4, into="push",
       pos=c.at(.05, -4.2, 1.30), look=c.at(.02, .2, 1.03), lens=39, note="the case")
D.shot(7.55, 9.2, "court", c.at(-.52, -.45, .55), size="close", angle="eye", move="dolly_in", amount=.5, height=.5,
       pos=c.at(-.27, -2.05, .90), look=c.at(-.48, -.45, .80), lens=40, note="the slip's outburst")
D.shot(9.2, 12.8, "records", tiny, size="medium", angle="eye", move="static", into="dip", note="the witness")
D.shot(12.8, 16.0, "records", tiny, size="full", angle="eye", move="crane_up", note="the years pile up")
D.shot(16.0, 18.5, "court", judge, size="medium", angle="eye", move="static",
       pos=c.at(.30, -2.55, 1.42), look=c.at(.30, .9, 1.34), lens=35, note="frozen mid-gavel: guess")
D.shot(18.5, 22.0, "records", tiny, size="wide", angle="eye", move="dolly_in", note="the number; the slip faints")
D.shot(22.0, DUR, "steps", ritu_v, size="full", angle="eye", move="dolly_in", amount=.5,
       pos=v.at(.02, -3.35, 1.25), look=v.at(.0, 0, 1.00), lens=31, note="the punchline")
D.flash(19.35, 1.0)
D.finish()


# ---------- the record room's camera, by hand: a slow climb that follows the pile ----------
def fly(i, keys):
    """keys: (seconds, camera (right, away, up), aim (right, away, up), lens)."""
    sh, cam = D.shots[i], D.cams[i]
    p = D.places[sh.place]
    cam.animation_data_clear()
    cam.data.animation_data_clear()
    prev = None
    for f in range(sh.f0 - 9, sh.f1 + 10):
        t = (f - 1) / 30
        k = max([n for n in range(len(keys) - 1) if keys[n][0] <= t] or [0])
        a, b = keys[k], keys[k + 1]
        u = min(max((t - a[0]) / (b[0] - a[0]), 0), 1)
        u = u * u * (3 - 2 * u)
        pos = p.at(*[x + (y - x) * u for x, y in zip(a[1], b[1])])
        aim = p.at(*[x + (y - x) * u for x, y in zip(a[2], b[2])])
        pos += film._breath(f / 30, i + 1, .006)
        q = (aim - pos).to_track_quat("-Z", "Y")
        e = q.to_euler("XYZ", prev) if prev else q.to_euler("XYZ")
        prev = e
        cam.location, cam.rotation_euler = pos, e
        cam.data.lens = a[3] + (b[3] - a[3]) * u
        axis = p.at(.02, -.12, .25 + nobs(min(max(f, 1), FRAMES)) * .029)
        cam.data.dof.focus_distance = max(.3, (axis - pos).dot((aim - pos).normalized()))
        cam.keyframe_insert("location", frame=f)
        cam.keyframe_insert("rotation_euler", frame=f)
        cam.data.keyframe_insert("lens", frame=f)
        cam.data.dof.keyframe_insert("focus_distance", frame=f)
    cam.data.dof.aperture_fstop = 2.4


fly(4, [(9.2, (.10, -1.75, .66), (.0, 0, .42), 40), (12.8, (.02, -1.55, .64), (-.02, 0, .44), 41)])
fly(5, [(12.8, (.02, -2.85, .74), (-.04, 0, .90), 33), (13.9, (.05, -3.2, .95), (.0, 0, 1.22), 31),
        (16.0, (.16, -4.05, 1.28), (.0, 0, 1.62), 31)])
fly(7, [(18.5, (.30, -4.60, 1.25), (-.02, 0, 2.12), 28), (20.0, (.18, -4.45, 1.20), (-.04, 0, 2.16), 29),
        (22.0, (.02, -4.15, 1.10), (-.12, 0, 2.02), 30)])

# ================================================================ TEXT
ov = Overlay(S)
ov.text("My maid", "line", 1, F(2.5), y=0.15)
ov.text("refused my", "line", F(0.6), F(2.5), y=0.235, pop="slam")
ov.text("advance.", "hero", F(0.6), F(2.55), y=0.34, hi="advance.", pop="slam")     # the whole line by the landing
ov.text("A ₹10,000", "hero", F(2.62), F(5.5), y=0.16, hi="₹10,000", pop="slam")
ov.text("salary advance.", "line", F(2.95), F(5.5), y=0.255)
ov.text("Shanti said NO.", "line", F(4.2), F(5.5), y=0.34, hi="NO.", pop="slam")
ov.text("Me, Ritu", "tag_a", F(2.8), F(5.45), y=0.412, x=-0.2)

ov.text("So the slip", "line", F(5.65), F(7.55), y=0.16)
ov.text("sued her.", "line", F(5.95), F(7.55), y=0.25, hi="sued", pop="slam")

ov.text("NOBODY", "hero", F(7.6), F(9.2), y=0.17, pop="slam")
ov.text("REFUSES ME!", "line", F(7.85), F(9.2), y=0.265, hi="ME!", pop="slam")

ov.text("Witness: ₹30", "line", F(9.3), F(12.75), y=0.16, hi="₹30", pop="slam")
ov.text("saved daily from", "label", F(10.3), F(12.75), y=0.245)
ov.text("her salary", "line", F(10.3), F(12.75), y=0.31, hi="salary")

ov.text("For 12 years", "label", F(12.9), F(14.5), y=0.235)
ov.text("Year 8", "label", F(14.55), F(16.0), y=0.235)
ov.counter(900, 48688, F(12.85), F(13.80), end=F(13.85), role="hero", y=0.305)
ov.counter(48688, 110546, F(13.85), F(15.20), end=F(16.0), role="hero", y=0.305)
ov.text("at an assumed 6% a year", "label", F(12.9), F(14.83), y=0.385, hi="6%")
ov.text("₹1 LAKH!", "line", F(14.85), F(16.0), y=0.39, hi="₹1 LAKH!", pop="slam")

ov.text("After 12 years?", "line", F(16.1), F(18.45), y=0.15, pop="slam")
ov.text("Comment your", "line", F(16.55), F(18.45), y=0.235, pop="slam")
ov.text("guess!", "hero", F(16.85), F(18.45), y=0.335, hi="guess!", pop="slam")

ov.counter(110546, 189135, F(18.50), F(19.35), end=F(22.0), role="hero", y=0.255)
ov.text("No advance needed.", "line", F(20.2), F(22.0), y=0.34, hi="needed.", pop="slam")

# the disclaimer is up whenever a growth number is (at the top, clear of the coins and faces)
ov.text("Illustration at an assumed 6% yearly return.", "small", F(12.85), F(16.0), y=0.128)
ov.text("Real returns vary and aren't guaranteed.", "small", F(12.85), F(16.0), y=0.158)
ov.text("₹900 a month, compounded monthly.", "small", F(12.85), F(16.0), y=0.188, maxw=0.62)
ov.text("Illustration at an assumed 6% yearly return.", "small", F(18.50), F(22.0), y=0.128)
ov.text("Real returns vary and aren't guaranteed.", "small", F(18.50), F(22.0), y=0.158)
ov.text("₹900 a month, compounded monthly.", "small", F(18.50), F(22.0), y=0.188, maxw=0.62)

ov.text("Case closed.", "label", F(22.05), None, y=0.135)
ov.text("Shanti, can I", "line", F(22.7), None, y=0.215, pop="slam")
ov.text("borrow your", "line", F(22.9), None, y=0.30, pop="slam")
ov.text("habit?", "hero", F(23.15), None, y=0.40, hi="habit?", pop="slam")

engine.run(D, ov)
