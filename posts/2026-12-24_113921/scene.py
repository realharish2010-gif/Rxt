"""Yaaru jeyippa? The pool race: Kaasu pays monthly, Velli pays the year. Cinematic Real.

Four places: a sunny public pool, the diving boards, the changing room with a wall calendar, the same
kind of pool in monsoon (seen first from under the water, then above it).
"""
import os, sys, math, random
SKILL = os.environ.get("STYLE_SKILL", os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, SKILL)
import bpy
from mathutils import Vector
import kit, photo, real, render, film, dress
import setlib as L
from buddy import Buddy
from typography import Overlay, inr

# ---------------------------------------------------------------- the sums (worked out, then checked)
MONTHLY, YEARLY, MONTHS_SWUM = 1500, 12000, 5          # example pool prices; both stop after May
paid = [MONTHLY * m for m in range(1, MONTHS_SWUM + 1)]
assert [inr(v) for v in paid] == ["₹1,500", "₹3,000", "₹4,500", "₹6,000", "₹7,500"]
assert inr(YEARLY) == "₹12,000"
assert inr(YEARLY - paid[-1]) == "₹4,500"                # what Kaasu keeps
assert inr(YEARLY / MONTHS_SWUM) == "₹2,400"             # Velli's cost per month actually swum
assert YEARLY / MONTHLY == 8                             # yearly only wins past 8 months

FPS = 30
DUR = 17.3
FRAMES = int(round(DUR * FPS))
F = film.Director.frame
kit.reset(seed=41)
S = render.setup(frames=FRAMES)
FAST = "--fast" in sys.argv                               # my own previews only: half size, fewer samples
if FAST:
    sys.argv.remove("--fast")
photo.look(warmth=0.12, sat=1.14, **(dict(res=(405, 720), samples=6) if FAST else {}))
D = film.Director(S, FRAMES, hook=0.35)                  # camera test: a softer opening bang than usual
D.hook(0.0, 0.6, 1.5, drop=False)                        # both coins are in frame 1
D.p["hook"] = (0.05, 0.2, 0.08, 0)                       # punch-in, shake, a faint white bang; no coin rain over the faces
_install = D._install_fx


def _soft_bang():                                        # no radial blast blur and a weaker first flash: Velli must read in frame 1
    D.fx = [x for x in D.fx if x[0] != "blast"]
    D.fx = [(k, a, b, s * 0.3) if k == "hit" and a <= 2 else (k, a, b, s) for k, a, b, s in D.fx]
    _install()


D._install_fx = _soft_bang


def linear_keys(idb):
    ad = idb.animation_data
    if ad and ad.action:
        for fc in film._fcurves(ad.action):
            for kp in fc.keyframe_points:
                kp.interpolation = "LINEAR"


# ---------------------------------------------------------------- materials
def water_mat(name, tint=(0.50, 0.93, 0.95), rough=0.02, ripple=0.35, speed=1.0):
    """See-through pool water: tinted light passes, the sky reflects at grazing angles, ripples move."""
    m = bpy.data.materials.new(name); m.use_nodes = True; m["rxt_up"] = 1; m["ph_ripe"] = 1
    nt = m.node_tree; N, C = nt.nodes, nt.links.new; N.clear()
    geo = N.new("ShaderNodeNewGeometry")
    mp = N.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (1.0, 1.5, 1.0)
    C(geo.outputs["Position"], mp.inputs["Vector"])
    mp.inputs["Location"].default_value = (0, 0, 0); mp.inputs["Location"].keyframe_insert("default_value", frame=1)
    mp.inputs["Location"].default_value = (0.5 * speed, 1.3 * speed, 2.2 * speed)
    mp.inputs["Location"].keyframe_insert("default_value", frame=FRAMES)
    linear_keys(nt)
    n = N.new("ShaderNodeTexNoise"); n.inputs["Scale"].default_value = 2.4; n.inputs["Detail"].default_value = 2.0
    C(mp.outputs["Vector"], n.inputs["Vector"])
    bp = N.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = ripple; bp.inputs["Distance"].default_value = 0.09
    C(n.outputs["Fac"], bp.inputs["Height"])
    tr = N.new("ShaderNodeBsdfTransparent"); tr.inputs["Color"].default_value = (*tint, 1)
    gl = N.new("ShaderNodeBsdfGlossy"); gl.inputs["Roughness"].default_value = rough; gl.inputs["Color"].default_value = (1, 1, 1, 1)
    C(bp.outputs["Normal"], gl.inputs["Normal"])
    fr = N.new("ShaderNodeFresnel"); fr.inputs["IOR"].default_value = 1.33; C(bp.outputs["Normal"], fr.inputs["Normal"])
    geo2 = N.new("ShaderNodeNewGeometry")                # from below the surface only a faint sheen
    k = N.new("ShaderNodeMath"); k.operation = "MULTIPLY_ADD"; k.inputs[1].default_value = -0.85; k.inputs[2].default_value = 1.0
    C(geo2.outputs["Backfacing"], k.inputs[0])
    fk = N.new("ShaderNodeMath"); fk.operation = "MULTIPLY"; C(fr.outputs[0], fk.inputs[0]); C(k.outputs[0], fk.inputs[1])
    mx = N.new("ShaderNodeMixShader"); C(fk.outputs[0], mx.inputs["Fac"]); C(tr.outputs[0], mx.inputs[1]); C(gl.outputs[0], mx.inputs[2])
    out = N.new("ShaderNodeOutputMaterial"); C(mx.outputs[0], out.inputs["Surface"])
    return m


def mosaic(name, tint, size=0.2, grout=0.045):
    """Small glazed pool tiles laid true on every face: grout lines from the world position, each tile its own tone."""
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m = bpy.data.materials.new(name); m.use_nodes = True; m["rxt_up"] = 1
    nt = m.node_tree; N, C = nt.nodes, nt.links.new; b = N["Principled BSDF"]

    def op(kind, a, v=None):
        k = N.new("ShaderNodeVectorMath"); k.operation = kind
        for i, x in enumerate((a, v)):
            if x is None:
                continue
            if hasattr(x, "is_linked"):
                C(x, k.inputs[i])
            else:
                k.inputs[i].default_value = x
        return k.outputs["Value"] if kind == "DOT_PRODUCT" else k.outputs[0]

    geo = N.new("ShaderNodeNewGeometry")
    cell = op("MULTIPLY_ADD", geo.outputs["Position"], (1 / size,) * 3)
    cell.node.inputs[2].default_value = (0.031, 0.047, 0.023)
    fr = op("FRACTION", cell)
    line = N.new("ShaderNodeVectorMath"); line.operation = "SUBTRACT"; line.inputs[0].default_value = (grout,) * 3
    C(fr, line.inputs[1])
    on = op("SIGN", line.outputs[0]); on = op("MAXIMUM", on, (0, 0, 0))            # 1 on a grout line, per axis
    nn = op("ABSOLUTE", geo.outputs["Normal"])
    face = op("SUBTRACT", (1, 1, 1), op("SIGN", op("MAXIMUM", op("SUBTRACT", nn, (0.5, 0.5, 0.5)), (0, 0, 0))))
    g = op("DOT_PRODUCT", op("MULTIPLY", on, face), (1, 1, 1))
    cl = N.new("ShaderNodeMath"); cl.operation = "MINIMUM"; cl.inputs[1].default_value = 1.0; C(g, cl.inputs[0])
    wn = N.new("ShaderNodeTexWhiteNoise"); wn.noise_dimensions = "3D"; C(op("FLOOR", cell), wn.inputs["Vector"])
    mr = N.new("ShaderNodeMapRange"); mr.inputs["To Min"].default_value = 0.84; mr.inputs["To Max"].default_value = 1.12
    C(wn.outputs["Value"], mr.inputs["Value"])
    sc = N.new("ShaderNodeVectorMath"); sc.operation = "SCALE"; sc.inputs[0].default_value = kit.rgb(tint)[:3]
    C(mr.outputs[0], sc.inputs["Scale"])
    mx = N.new("ShaderNodeMix"); mx.data_type = "RGBA"; C(cl.outputs[0], mx.inputs["Factor"]); C(sc.outputs[0], mx.inputs["A"])
    mx.inputs["B"].default_value = kit.rgb("C9D6D2")
    C(mx.outputs["Result"], b.inputs["Base Color"]); b.inputs["Roughness"].default_value = 0.18
    return m


def pool_tiles(name, tint, caustic=1.0, size=1.1):
    """Glazed pool tiles with the sun's moving net of light on them."""
    m = mosaic(name, tint, size=size * 0.19)
    if not caustic or m.get("caustic"):
        return m
    m["caustic"] = 1
    nt = m.node_tree; N, C = nt.nodes, nt.links.new; b = N["Principled BSDF"]
    l = next(l for l in nt.links if l.to_socket == b.inputs["Base Color"]); src = l.from_socket
    geo = N.new("ShaderNodeNewGeometry")
    nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 1.4; C(geo.outputs["Position"], nz.inputs["Vector"])
    ad = N.new("ShaderNodeVectorMath"); ad.operation = "MULTIPLY_ADD"; ad.inputs[1].default_value = (0.55,) * 3
    C(nz.outputs["Color"], ad.inputs[0]); C(geo.outputs["Position"], ad.inputs[2])
    mp = N.new("ShaderNodeMapping"); C(ad.outputs[0], mp.inputs["Vector"])
    mp.inputs["Location"].default_value = (0, 0, 0); mp.inputs["Location"].keyframe_insert("default_value", frame=1)
    mp.inputs["Location"].default_value = (1.6, 2.4, 0); mp.inputs["Location"].keyframe_insert("default_value", frame=FRAMES)
    linear_keys(nt)
    v = N.new("ShaderNodeTexVoronoi"); v.feature = "DISTANCE_TO_EDGE"; v.inputs["Scale"].default_value = 2.3
    C(mp.outputs["Vector"], v.inputs["Vector"])
    mr = N.new("ShaderNodeMapRange"); mr.inputs["From Min"].default_value = 0.0; mr.inputs["From Max"].default_value = 0.11
    mr.inputs["To Min"].default_value = 1.0 + 1.1 * caustic; mr.inputs["To Max"].default_value = 0.92
    C(v.outputs["Distance"], mr.inputs["Value"])
    mul = N.new("ShaderNodeVectorMath"); mul.operation = "SCALE"; C(src, mul.inputs[0]); C(mr.outputs[0], mul.inputs["Scale"])
    C(mul.outputs[0], b.inputs["Base Color"])
    return m


def stripes(name, c0, c1, n=8, rough=0.3):
    """Two colours in wedges round the object's own up axis (swim rings, umbrellas, buoys)."""
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m = bpy.data.materials.new(name); m.use_nodes = True; m["rxt_up"] = 1
    nt = m.node_tree; N, C = nt.nodes, nt.links.new; b = N["Principled BSDF"]; b.inputs["Roughness"].default_value = rough
    tc = N.new("ShaderNodeTexCoord"); sp = N.new("ShaderNodeSeparateXYZ"); C(tc.outputs["Object"], sp.inputs[0])
    a = N.new("ShaderNodeMath"); a.operation = "ARCTAN2"; C(sp.outputs["Y"], a.inputs[0]); C(sp.outputs["X"], a.inputs[1])
    k = N.new("ShaderNodeMath"); k.operation = "MULTIPLY"; k.inputs[1].default_value = n / 2; C(a.outputs[0], k.inputs[0])
    s = N.new("ShaderNodeMath"); s.operation = "SINE"; C(k.outputs[0], s.inputs[0])
    g = N.new("ShaderNodeMath"); g.operation = "GREATER_THAN"; g.inputs[1].default_value = 0.0; C(s.outputs[0], g.inputs[0])
    mx = N.new("ShaderNodeMix"); mx.data_type = "RGBA"; C(g.outputs[0], mx.inputs["Factor"])
    mx.inputs["A"].default_value = kit.rgb(c0); mx.inputs["B"].default_value = kit.rgb(c1)
    C(mx.outputs["Result"], b.inputs["Base Color"])
    return m


def torus(loc, R, r, m, sy=1.0, parent=None, seg=40):
    bpy.ops.mesh.primitive_torus_add(major_radius=R, minor_radius=r, major_segments=seg, minor_segments=12, location=loc)
    o = bpy.context.object; o.data.materials.append(m)
    for p in o.data.polygons:
        p.use_smooth = True
    o.scale.y = sy
    if parent:
        o.parent = parent
    return o


def box(loc, size, m, bev=0.02, rz=0.0):
    return kit.cube(loc, size, m, bev=bev, rz=rz)


def tube(pts, r, m):
    return photo.cable(pts, r, m=m, sag=0)


CHROME = lambda: photo.steel("C8CACD", 0.16)
WHITE = lambda: L.surface("long_white_tiles", 1.2, tint="E9EDEA", keep=0.3, dirt=0.15, name="white_tiles_wall")


# ---------------------------------------------------------------- pool pieces
def pool_shell(x0, x1, y0, y1, depth, tint, caustic, lanes=True, deck_y=9.0, deck_z=0.18, deck_tint="D8D2C4", wet=0.0):
    floor = pool_tiles(f"pf_{tint}_{caustic}", tint, caustic)
    wall = pool_tiles(f"pw_{tint}_{caustic}", tint, caustic * 0.6, size=0.9)
    dark = mosaic("pool_lane", "17506E", 0.125)
    box(((x0 + x1) / 2, (y0 + y1) / 2, -depth - 0.1), (x1 - x0, y1 - y0, 0.2), floor, 0)
    box(((x0 + x1) / 2, y1 + 0.15, -depth / 2), (x1 - x0, 0.3, depth), wall, 0)
    box((x0 - 0.15, (y0 + y1) / 2, -depth / 2), (0.3, y1 - y0, depth), wall, 0)
    box((x1 + 0.15, (y0 + y1) / 2, -depth / 2), (0.3, y1 - y0, depth), wall, 0)
    if lanes:
        for x in (-2.2, 0.0, 2.2):
            box((x, (y0 + y1) / 2 - 0.4, -depth + 0.006), (0.25, y1 - y0 - 1.6, 0.01), dark, 0)
            box((x, y1 - 1.2, -depth + 0.008), (0.9, 0.25, 0.01), dark, 0)
    # coping stones and the deck beyond and beside
    stone = L.surface("marble_tiles", 0.9, tint="EDE7DA", keep=0.2, wet=wet, name=f"coping_{wet}")
    deck = L.surface("large_floor_tiles_02", 1.6, tint=deck_tint, keep=0.35, wet=wet, dirt=0.0, name=f"deck_{deck_tint}_{wet}")
    for k in range(int((x1 - x0) / 0.62) + 1):
        box((x0 + 0.31 + k * 0.62, y1 + 0.16, deck_z - 0.06), (0.6, 0.42, 0.14), stone, 0.025)
    box(((x0 + x1) / 2, (y1 + 0.37 + deck_y) / 2, deck_z - 0.11), (x1 - x0 + 8, deck_y - y1 - 0.37, 0.2), deck, 0)
    for sx in (x0 - 2.2, x1 + 2.2):
        box((sx, (y0 + y1) / 2 + 0.2, deck_z - 0.11), (3.8, y1 - y0 + 0.4, 0.2), deck, 0)
    # blue tile band just under the coping
    band = mosaic("pool_band", "1B6FA8", 0.09)
    box(((x0 + x1) / 2, y1 - 0.004, -0.09), (x1 - x0, 0.02, 0.18), band, 0)


def water_plane(x0, x1, y0, y1, z, m):
    me = bpy.data.meshes.new("water")
    me.from_pydata([(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)], [], [(0, 1, 2, 3)])
    me.materials.append(m)
    o = bpy.data.objects.new("water", me); bpy.context.scene.collection.objects.link(o)
    o.visible_shadow = False
    return o


def lane_rope(x, y0, y1, z=0.02, cols=("D7261E", "F2EFE8"), r=0.065):
    red, white = photo.plain(cols[0], 0.32), photo.plain(cols[1], 0.35)
    n = int((y1 - y0) / 0.13)
    for k in range(n):
        m = red if (k // 4) % 2 == 0 else white
        real.B.cyl((x, y0 + k * 0.13, z), r, 0.11, m, 12, rot=(math.pi / 2, 0, 0))
    real.B.flush("rope")


def lifebuoy(loc, m=None):
    o = torus((0, 0, 0), 0.26, 0.065, m or stripes("buoy", "D7261E", "F4F1EA", 8))
    o.location = loc; o.rotation_euler = (math.pi / 2, 0, 0)
    return o


def pool_block(y, tint_door="1C8C93", roof="B8392E", w=15.0, h=3.0, wet=0.0, lit=False):
    """The changing-room block across the far side of the pool."""
    wall = L.surface("long_white_tiles", 1.4, tint="E6E9E2", keep=0.3, dirt=0.35, wet=wet, name=f"block_wall_{wet}")
    door = L.surface("painted_metal_shutter", 1.2, tint=tint_door, keep=0.1, name=f"block_door_{tint_door}")
    red = L.surface("clay_roof_tiles_02", 1.2, tint=roof, keep=0.3, name=f"block_roof_{roof}")
    dark = photo.plain("22282A", 0.4)
    box((0, y + 0.8, h / 2 + 0.18), (w, 1.6, h), wall, 0.02)
    box((0, y + 0.55, h + 0.33), (w + 0.7, 2.5, 0.26), red, 0.04)
    box((0, y - 0.03, 0.45), (w, 0.08, 0.55), L.surface("square_tiled_wall", 0.5, tint="2A8FB0", keep=0.1, name="block_band"), 0.01)
    for k, x in enumerate((-5.4, -3.2, -1.0, 1.2, 3.4, 5.6)):
        box((x, y - 0.05, 1.25), (1.0, 0.08, 2.1), dark, 0.01)
        box((x + (0.06 if k % 3 == 0 else 0), y - 0.1, 1.23), (0.9, 0.07, 2.0), door, 0.012, rz=0.0)
        kit.ball((x + 0.3, y - 0.16, 1.2), 0.04, CHROME(), 10)
        box((x, y - 0.06, 2.55), (0.7, 0.05, 0.28), dark, 0.01)                     # vent above each door
        for j in range(4):
            box((x, y - 0.095, 2.46 + j * 0.06), (0.64, 0.02, 0.018), CHROME(), 0)
    for x in (-4.3, 0.1, 4.5):
        lifebuoy((x, y - 0.1, 1.95))
    L.prop("wall_clock", (2.3, y - 0.05, 2.45), s=1.7)
    for x in (-6.8, -2.1, 2.3, 6.8):
        tube([(x, y - 0.08, 0.2), (x, y - 0.08, h + 0.2)], 0.035, photo.plain("8E9296", 0.45, 0.6))
    L.prop("painted_wooden_bench", (-2.1, y - 0.5, 0.18), tint="E8E4DA")
    L.prop("painted_wooden_bench", (3.9, y - 0.55, 0.18), rz=-0.08)


def lounger(loc, rz=0.0, col="F4F2EC"):
    m = photo.plain(col, 0.4)
    g = kit.empty(loc, "lounger"); g.rotation_euler.z = rz
    parts = [box((0, k * 0.13 - 0.65, 0.32), (0.66, 0.1, 0.045), m, 0.012) for k in range(9)]
    for k in range(6):
        o = box((0, 0.56 + k * 0.085, 0.37 + k * 0.095), (0.66, 0.11, 0.045), m, 0.012); o.rotation_euler.x = 0.85
        parts.append(o)
    for sx in (-0.31, 0.31):
        parts.append(box((sx, -0.05, 0.27), (0.05, 1.45, 0.07), m, 0.015))
        for sy in (-0.65, 0.55):
            parts.append(box((sx, sy, 0.13), (0.06, 0.06, 0.27), m, 0.012))
    for o in parts:
        o.parent = g
    return g


def parasol(loc, c0="D7261E", c1="F4F1EA", r=1.15, h=2.15, folded=False):
    pole = CHROME()
    tube([(loc[0], loc[1], loc[2]), (loc[0], loc[1], loc[2] + h)], 0.025, pole)
    R, H = (0.14, 1.1) if folded else (r, 0.42)
    bpy.ops.mesh.primitive_cone_add(vertices=16, radius1=R, radius2=0.02, depth=H, end_fill_type="NOTHING",
                                    location=(loc[0], loc[1], loc[2] + h - H / 2 + 0.05))
    o = bpy.context.object; o.data.materials.append(stripes(f"parasol_{c0}_{c1}", c0, c1, 8, 0.6))
    md = o.modifiers.new("t", "SOLIDIFY"); md.thickness = 0.012
    kit.ball((loc[0], loc[1], loc[2] + h + 0.08), 0.045, pole, 10)
    return o


def diving_tower(x, y, z=0.18, h=3.4):
    conc = L.surface("brushed_concrete", 1.5, tint="DCD8CE", keep=0.3, dirt=0.3, name="tower_conc")
    blue = L.surface("blue_metal_plate", 1.0, tint="2577A8", keep=0.2, name="tower_blue")
    for dx in (-0.45, 0.45):
        box((x + dx, y + 0.5, z + h / 2), (0.22, 0.3, h), conc, 0.03)
    for lvl, w in ((h * 0.55, 1.5), (h, 1.35)):
        box((x, y - 0.1, z + lvl), (w, 1.7, 0.14), conc, 0.03)
        box((x - 0.15, y - 1.2, z + lvl + 0.05), (0.55, 1.0, 0.07), blue, 0.02)
        for dx in (-w / 2 + 0.04, w / 2 - 0.04):
            for dy in (-0.9, -0.2, 0.6):
                tube([(x + dx, y + dy, z + lvl), (x + dx, y + dy, z + lvl + 0.85)], 0.022, CHROME())
            tube([(x + dx, y - 0.9, z + lvl + 0.85), (x + dx, y + 0.7, z + lvl + 0.85)], 0.025, CHROME())
    for k in range(int(h / 0.3) + 2):
        tube([(x + 0.72, y + 0.55, z + k * 0.3), (x + 1.02, y + 0.55, z + k * 0.3)], 0.018, CHROME())
    for dx in (0.72, 1.02):
        tube([(x + dx, y + 0.55, z), (x + dx, y + 0.55, z + h + 0.9)], 0.025, CHROME())


def pool_ladder(x, y, z=0.18):
    for dx in (-0.22, 0.22):
        tube([(x + dx, y + 0.45, z), (x + dx, y + 0.42, z + 0.55), (x + dx, y + 0.2, z + 0.75), (x + dx, y - 0.05, z + 0.6),
              (x + dx, y - 0.12, z + 0.1), (x + dx, y - 0.12, -0.9)], 0.028, CHROME())
    for k in range(3):
        box((x, y - 0.12, -0.15 - k * 0.3), (0.44, 0.1, 0.035), CHROME(), 0.008)


def coin_disc(loc, silver=False, r=0.2, h=0.07):
    gold = photo.steel("D4DAE2", 0.3) if silver else photo.plain("F2A91D", 0.32, 0.75, name="m_gold_stack")
    o = kit.cyl(loc, r, h - 0.008, gold, 28, bev=0.012)
    rim = torus((loc[0], loc[1], loc[2] + (h - 0.008) / 2), r * 0.72, 0.008, gold, seg=28)
    return [o, rim]


def pass_card(loc, rot=(0, 0, 0), s=1.0):
    """Velli's year pass: a silver card with a gold stripe and Velli's own little face (no words)."""
    g = kit.empty(loc, "pass"); g.rotation_euler = rot; g.scale = (s,) * 3
    parts = [box((0, 0, 0), (0.62, 0.42, 0.022), photo.plain("E9EEF4", 0.25, 0.1), 0.02),
             box((0, 0.135, 0.013), (0.6, 0.085, 0.004), photo.plain("F2A91D", 0.3, 0.6, name="m_gold_stripe"), 0),
             kit.cyl((-0.17, -0.055, 0.015), 0.115, 0.008, photo.plain("AFB8C4", 0.3, 0.7), 16)]
    ink = photo.plain("17181C", 0.4)
    for dx in (-0.21, -0.13):
        parts.append(kit.ball((dx, -0.03, 0.022), (0.014, 0.018, 0.005), ink, 8))
    parts.append(box((-0.17, -0.092, 0.022), (0.075, 0.012, 0.005), ink, 0))
    for k, w in enumerate((0.24, 0.19, 0.22)):
        parts.append(box((0.1 + w / 2 - 0.1, -0.0 - k * 0.065, 0.013), (w, 0.022, 0.004), photo.plain("51606E", 0.5), 0))
    for o in parts:
        o.parent = g
    return g


def swim_ring(b, col, base_z):
    """A float round the coin's waist, fixed to its body so it bobs with it."""
    s = b.scale
    o = torus((0, 0, 0), 0.66 / s, 0.095 / s, stripes(f"float_{col}", col, "F6F3EC", 10, 0.25), sy=0.62, parent=b.g)
    o.location = (0, 0, (0.09 - base_z) / s)
    return o


def kaasu(**kw):
    return Buddy(scale=0.62, seed=3, metal="gold", **kw)


def velli(**kw):
    return Buddy(scale=0.62, seed=6, metal="silver", **kw)


def bob(b, f0, f1, base, amp=0.025, phase=0.0):
    for f in range(f0, f1 + 1, 4):
        kit.key(b.g, "location", f, (base[0], base[1], base[2] + amp * math.sin(f / 30 * 2.6 + phase)))


def ground_around(x0, x1, y0, y1, tint, z=-0.06):
    """Lawn out to the horizon with a real hole where the pool is (horizon's own ground would fill it)."""
    m = L.surface("leafy_grass", 3.2, tint=tint, keep=0.8, name=f"lawn_{tint}")
    R = 600.0
    for a, b, c, d in ((-R, x0, -R, R), (x1, R, -R, R), (x0, x1, -R, y0), (x0, x1, y1, R)):
        kit.plane(((a + b) / 2, (c + d) / 2, z), (b - a, d - c), m)


def greenery(spots):
    for k, (x, y, h) in enumerate(spots):
        photo.tree((x, y, 0), h, k, rz=k * 2.2)


# =============================================================== PLACE 1: the sunny public pool
with D.place("pool", exposure=-1.05):
    photo.light("noon", side=-1, az=48, el=50, sky=1.15)
    k1 = kaasu(loc=(-0.74, 1.2, -0.3), rz=0.12, coin=True)
    v1 = velli(loc=(0.74, 1.2, -0.3), rz=-0.12)
    pool_shell(-6.5, 6.5, -9.0, 6.2, 1.5, "4FC6E8", 0.85, deck_y=30.0, deck_tint="E2DCCB")
    water_plane(-6.5, 6.5, -9.0, 6.2, 0.0, water_mat("water_sun", (0.42, 0.86, 1.0), 0.015, 0.28))
    for x in (-1.85, 1.85):
        lane_rope(x, -6.5, 6.0)
    pool_block(10.6)
    diving_tower(3.7, 7.6)
    pool_ladder(-2.6, 6.2)
    parasol((-2.75, 7.7, 0.18)); lounger((-2.1, 7.5, 0.18), rz=-0.5); lounger((-3.75, 7.3, 0.18), rz=0.35, col="2C8FB5")
    parasol((0.9, 8.7, 0.18), "1B6FA8", "F4F1EA", r=1.0); lounger((1.6, 8.3, 0.18), rz=0.25)
    photo.cloth("towel", (-2.15, 7.6, 0.55), "fabric_pattern_07", "E4572E", rz=1.1, s=0.9)
    photo.cloth("heap", (-1.2, 6.9, 0.19), "waffle_pique_cotton", "F0C24B", s=0.6)
    for k, (x, y, mid) in enumerate(((-4.7, 8.6, "potted_plant_01"), (4.9, 8.8, "pachira_aquatica_01"), (-0.5, 10.0, "potted_plant_02"), (5.6, 7.2, "potted_plant_02"))):
        L.prop(mid, (x, y, 0.18), rz=k, s=1.25)
    L.prop("plastic_monobloc_chair_01", (2.7, 6.9, 0.18), rz=-0.6)
    L.prop("football", (0.15, 6.55, 0.3), rz=1.0, s=1.1)
    photo.vessel("bottle", (-0.75, 6.45, 0.25), photo.plain("2E86C1", 0.12), rot=(0, 0, 0))
    photo.vessel("bottle", (-0.55, 6.6, 0.25), photo.plain("E05A2B", 0.2), s=0.85)
    # floats near the lens: the reveal opener glides past them
    torus((1.05, -1.0, 0.05), 0.24, 0.08, stripes("fl_yellow", "F2B21B", "F4F1EA", 8, 0.25))
    kit.ball((-1.02, -0.55, 0.1), 0.16, stripes("beachball", "D7261E", "F4F1EA", 6, 0.3), 32)
    swim_ring(k1, "D7261E", -0.3); swim_ring(v1, "1B6FA8", -0.3)
    greenery([(-6.5, 13.5, 6.5), (-2.8, 14.5, 7.6), (3.1, 14.0, 6.8), (7.2, 12.5, 6.0), (0.4, 16.5, 8.2), (-10, 9, 7), (10, 7, 7)])
    dress.overhead(-5.5, 5.5, 7.0, 3.95, "bunting", y1=9.8, sag=0.35, seed=3)
    photo.horizon(40, seed=4, trees=34, ground=None)
    ground_around(-6.8, 6.8, -9.3, 6.5, "7E9A55")
    photo.air((0, 6, 3), (16, 22, 7), 0.003, motes=0)
    bob(k1, 1, F(5.4), (-0.74, 1.2, -0.3), 0.022, 0.0); bob(v1, 1, F(5.4), (0.74, 1.2, -0.3), 0.022, 2.2)
    k1.mood("happy", 1); k1.mood("smug", F(2.4)); k1.mood("bored", F(3.5))
    v1.mood("grin", 1); v1.mood("smug", F(3.4)); v1.mood("grin", F(4.6))
    k1.pose(1, F(2.2), bob=0.35, wave=0.0, hold=0.55)
    k1.pose(F(2.2), F(5.4), bob=0.3, hold=0.55)
    v1.pose(1, F(3.3), bob=0.35, hold=0.0)
    v1.pose(F(3.3), F(5.4), bob=0.5, wave=1.0, lean=-0.15)
    card = pass_card((0.36, 0.62, 0.2), rot=(math.pi / 2 - 0.12, 0.14, -0.1), s=0.78)
    for o in card.children:
        kit.show_between(o, F(3.45), None)
    for f, k in ((F(3.45), 0.2), (F(3.45) + 4, 1.0), (F(3.45) + 7, 0.78)):
        kit.key(card, "scale", f, (k,) * 3)
    k1.finish(FRAMES); v1.finish(FRAMES)

# =============================================================== PLACE 2: the diving boards (the race)
with D.place("boards", exposure=-1.1):
    photo.light("noon", side=1, az=62, el=44, sky=1.2)
    k2 = kaasu(loc=(-0.86, 1.15, 0.6), rz=0.1)
    v2 = velli(loc=(0.86, 1.15, 0.6), rz=-0.1)
    pool_shell(-5.0, 5.0, -10.0, 3.9, 2.4, "49B8CE", 0.8, lanes=True, deck_y=30.0, deck_tint="C9D3CF")
    water_plane(-5.0, 5.0, -10.0, 3.9, 0.0, water_mat("water_deep", (0.42, 0.88, 0.95), 0.015, 0.35, speed=1.3))
    plank = L.surface("blue_metal_plate", 0.8, tint="1F77B4", keep=0.2, name="board_blue")
    grip = L.surface("rough_concrete", 0.5, tint="E9ECEA", keep=0.2, name="board_grip")
    conc = L.surface("brushed_concrete", 1.2, tint="E3DFD4", keep=0.3, dirt=0.3, name="pedestal")
    for x in (-0.86, 0.86):
        box((x, 2.0, 0.53), (1.36, 3.2, 0.11), plank, 0.03)
        for k in range(14):
            box((x, 0.55 + k * 0.17, 0.592), (1.22, 0.075, 0.012), grip, 0.004)
        box((x, 3.55, 0.2), (1.2, 0.75, 0.55), conc, 0.05)
        box((x, 2.35, 0.3), (0.5, 0.18, 0.36), conc, 0.03)                        # the fulcrum roller
        for sx in (-0.72, 0.72):
            tube([(x + sx, 3.85, 0.18), (x + sx, 3.8, 1.25), (x + sx, 2.7, 1.25), (x + sx, 2.65, 0.6)], 0.028, CHROME())
    # the stands behind: three concrete steps, towels, a flag line
    step = L.surface("concrete_tiles_02", 1.4, tint="C6C9C4", keep=0.3, dirt=0.3, name="stand_step")
    seat = photo.plain("D9472F", 0.45); seat2 = photo.plain("F0B429", 0.45)
    for j in range(3):
        box((0, 7.4 + j * 0.75, 0.18 + 0.22 * (j + 1)), (13, 0.75, 0.44 * (j + 1)), step, 0.02)
        for k in range(15):
            if (k + j * 2) % 7 != 3:
                box((-5.6 + k * 0.8, 7.2 + j * 0.75, 0.2 + 0.44 * (j + 1)), (0.55, 0.3, 0.06), seat if (k // 3 + j) % 2 else seat2, 0.02)
    box((0, 9.9, 1.6), (13.4, 0.2, 3.0), L.surface("painted_brick", 1.8, tint="EDE6D6", keep=0.2, dirt=0.3, name="stand_wall"), 0.02)
    box((0, 9.75, 3.2), (13.8, 0.55, 0.16), L.surface("clay_roof_tiles_02", 1.2, tint="B8392E", keep=0.3, name="stand_roof"), 0.03)
    for x in (-4.6, -1.5, 1.5, 4.6):
        lifebuoy((x, 9.75, 2.55))
    diving_tower(-3.6, 6.0, h=3.8)
    for x in (3.3, 5.6):
        L.prop("street_lamp_01", (x, 6.6, 0.18), s=1.15)
    L.prop("wall_clock", (0.0, 9.72, 2.55), s=2.1)
    photo.cloth("towel", (1.9, 7.5, 0.95), "fabric_pattern_05", "2C8FB5", s=0.9)
    photo.cloth("towel", (-1.3, 8.2, 1.35), "fabric_pattern_07", "F0C24B", s=0.9)
    for k, (x, y, z) in enumerate(((2.6, 7.3, 0.68), (-2.4, 8.0, 1.12), (0.9, 8.8, 1.56))):
        photo.vessel("bottle", (x, y, z), photo.plain(("2E86C1", "E05A2B", "2FA65A")[k], 0.15), s=1.1)
    lane_rope(-2.35, -7, 3.7); lane_rope(2.35, -7, 3.7)
    L.prop("potted_plant_01", (-4.4, 4.6, 0.18), s=1.3); L.prop("potted_plant_02", (4.3, 4.7, 0.18), s=1.5)
    dress.overhead(-5.5, 5.5, 6.2, 4.1, "bunting", sag=0.3, seed=8)
    greenery([(-5.5, 12.8, 7.5), (-1.8, 13.5, 6.4), (2.6, 12.8, 7.2), (6.4, 12.2, 6.6), (-8, 7, 7), (8.5, 6, 7.5)])
    photo.horizon(38, seed=9, trees=30, ground=None)
    ground_around(-5.3, 5.3, -10.3, 4.2, "7E9A55")
    photo.air((0, 6, 3), (16, 22, 8), 0.003, motes=0)
    # the money, as stacks: one disc is ₹1,500. Kaasu gets one a month; Velli's eight land at once
    times = [5.6, 5.85, 6.1, 6.35, 6.6]
    for i, t in enumerate(times):
        for x, silver, tt, z in [(-0.86, False, t, i)]:
            parts = coin_disc((x, 0.66, 0.6 + 0.03 + z * 0.06), silver, r=0.23, h=0.06)
            f = F(tt)
            for o in parts:
                base = o.location.copy()
                kit.key(o, "location", f, base + Vector((0, 0, 0.7))); kit.key(o, "location", f + 5, base)
                kit.show_between(o, f, None)
    for i in range(int(YEARLY / MONTHLY)):
        parts = coin_disc((0.86, 0.66, 0.6 + 0.03 + i * 0.06), True, r=0.23, h=0.06)
        f = F(5.55) + i
        for o in parts:
            base = o.location.copy()
            kit.key(o, "location", f, base + Vector((0, 0, 0.9))); kit.key(o, "location", f + 6, base)
            kit.show_between(o, f, None)
    k2.mood("worried", 1); k2.mood("determined", F(6.4)); k2.mood("worried", F(7.3))
    v2.mood("smug", 1); v2.mood("grin", F(6.1)); v2.mood("wink", F(6.9))
    k2.pose(F(5.0), F(8.1), bob=0.6)
    v2.pose(F(5.0), F(6.3), bob=0.5)
    v2.pose(F(6.3), F(8.1), bob=0.7, point=0.0, wave=0.55, lean=-0.1)
    k2.finish(FRAMES); v2.finish(FRAMES)

# =============================================================== PLACE 3: the changing room
with D.place("changing", exposure=2.35, bounds=((-2.0, -2.9, 0), (2.0, 3.0, 3.0))):
    photo.light("overcast", sky=1.4)
    photo.room(4.0, 3.0, 3.1, back=3.0, wall=("long_white_tiles", "DDE4E0"), dado=("square_tiled_wall", "3E9DA6"), dado_h=1.15,
               floor=("floor_tiles_06", "A9B4B2"), polish=0.25, ceiling="E2E3DC",
               windows=((1, 1.55, 1.95, 1.4, 1.1),), bars="cross")
    k3 = kaasu(loc=(-0.72, 1.75, 0), rz=0.28)
    v3 = velli(loc=(0.9, 1.9, 0), rz=-0.3)
    lock = L.surface("blue_metal_plate", 0.9, tint="2F7F9E", keep=0.25, dirt=0.3, name="locker")
    dk = photo.plain("14262E", 0.5)
    for k in range(6):
        y = -0.2 + k * 0.52
        box((-1.78, y, 1.1), (0.42, 0.5, 2.05), lock, 0.02)
        box((-1.565, y, 1.1), (0.012, 0.44, 1.95), lock, 0.004)
        for j in range(4):
            box((-1.555, y, 1.85 + j * 0.055), (0.008, 0.26, 0.02), dk, 0)
            box((-1.555, y, 0.3 + j * 0.055), (0.008, 0.26, 0.02), dk, 0)
        kit.ball((-1.54, y + 0.15, 1.15), 0.025, CHROME(), 10)
        box((-1.555, y - 0.02, 1.55), (0.006, 0.12, 0.07), photo.plain("E9E6DC", 0.6), 0)
    L.prop("vintage_suitcase", (-1.75, 0.3, 2.13), rz=1.55, s=0.9)
    L.prop("wicker_basket_01", (-1.75, 1.5, 2.13), rz=1.5)
    L.prop("cardboard_box_01", (-1.75, 2.35, 2.13), rz=1.4, s=0.75)
    wood = L.surface("weathered_brown_planks", 0.9, tint="B98A55", keep=0.4, name="bench_wood")
    for k in range(3):
        box((0.15, 2.62 + k * 0.11, 0.45), (2.3, 0.095, 0.045), wood, 0.012)
    for x in (-0.9, 0.15, 1.2):
        box((x, 2.73, 0.22), (0.06, 0.32, 0.43), photo.plain("33393B", 0.4, 0.7), 0.008)
    photo.cloth("towel", (-0.5, 2.62, 0.49), "waffle_pique_cotton", "E4572E", s=0.8)
    photo.cloth("heap", (0.95, 2.6, 0.48), "waffle_pique_cotton", "F0C24B", s=0.45)
    photo.vessel("bottle", (0.45, 2.68, 0.475), photo.plain("2E86C1", 0.15))
    # hooks and hanging things on the back wall
    for x, col in ((-1.3, "D7261E"), (1.45, "2FA65A"), (1.75, "F2B21B")):
        box((x, 2.96, 1.75), (0.05, 0.08, 0.05), CHROME(), 0.008)
        o = torus((x, 2.9, 1.5), 0.2, 0.055, stripes(f"hang_{col}", col, "F4F1EA", 8, 0.3)); o.rotation_euler.x = math.pi / 2
    for k, (x, y) in enumerate(((0.25, 0.9), (0.45, 0.82), (-0.15, 2.2))):
        box((x, y, 0.02), (0.11, 0.27, 0.035), photo.plain(("1B6FA8", "1B6FA8", "D7261E")[k], 0.6), 0.015, rz=(0.2, -0.15, 1.3)[k])
    L.prop("wooden_bucket_01", (1.55, 2.3, 0), h=0.45); L.prop("plastic_broom", (1.82, 2.75, 0), rz=0.4, h=1.25)
    L.prop("wooden_stool_01", (1.6, 0.75, 0), rz=0.4)
    photo.cloth("towel", (1.6, 0.75, 0.44), "fabric_pattern_07", "2C8FB5", rz=0.4, s=0.6)
    L.prop("plastic_crate_01", (-1.25, -0.1, 0), rz=0.3)
    torus((0.5, -0.55, 0.07), 0.24, 0.075, stripes("near_ring", "D7261E", "F4F1EA", 8, 0.25))      # near the lens
    L.prop("wicker_basket_01", (-0.55, -0.5, 0), rz=0.5)
    photo.cloth("towel", (-0.55, -0.5, 0.13), "waffle_pique_cotton", "2C8FB5", rz=0.9, s=0.4)
    photo.litter((-1.4, 1.8, -0.2, 2.4), 90)
    photo.stains(-2, 2, 3.0, 2.0, 3.1, n=6, strength=0.3)
    # the tube light
    tubem = kit.glow("EAF4FF", 14.0)
    box((-0.1, 1.2, 3.04), (1.2, 0.14, 0.06), photo.plain("D9DAD4", 0.5), 0.01)
    box((-0.1, 1.2, 2.99), (1.1, 0.05, 0.035), tubem, 0.008)
    al = bpy.data.lights.new("tube", "AREA"); al.shape = "RECTANGLE"; al.size = 1.1; al.size_y = 0.1; al.energy = 6.0; al.color = (0.93, 0.96, 1.0)
    ao = bpy.data.objects.new("tube", al); bpy.context.scene.collection.objects.link(ao); ao.location = (-0.1, 1.2, 2.93)
    # the wall calendar: twelve months, five swum (ticked), then the monsoon fills the rest. No words.
    CX, CZ, CY = 0.12, 2.05, 2.965
    paper = photo.plain("F3EEE0", 0.7); ink = photo.plain("39424A", 0.6)
    box((CX, CY + 0.012, CZ), (1.55, 0.03, 1.22), photo.plain("8A6A45", 0.5), 0.01)
    box((CX, CY - 0.008, CZ), (1.46, 0.014, 1.13), paper, 0.004)
    box((CX, CY - 0.02, CZ + 0.46), (1.46, 0.012, 0.2), photo.plain("C8372D", 0.5), 0.004)
    for k in range(9):
        o = torus((CX - 0.64 + k * 0.16, CY - 0.03, CZ + 0.57), 0.035, 0.007, CHROME(), seg=16); o.rotation_euler.y = math.pi / 2
    gold = photo.plain("F2A91D", 0.35, 0.6, name="m_gold_tick")
    rain_col = photo.plain("2474B5", 0.3)
    for i in range(12):
        cx = CX - 0.54 + (i % 4) * 0.36; cz = CZ + 0.19 - (i // 4) * 0.29
        box((cx, CY - 0.018, cz), (0.32, 0.006, 0.255), photo.plain("FFFFFF" if i < 5 else "D5DCE2", 0.7), 0.003)
        box((cx - 0.09, CY - 0.024, cz + 0.085), (0.09, 0.004, 0.025), ink, 0)
        if i < MONTHS_SWUM:
            a = box((cx - 0.045, CY - 0.028, cz - 0.04), (0.09, 0.008, 0.035), gold, 0.006); a.rotation_euler.y = 0.75
            c = box((cx + 0.045, CY - 0.028, cz - 0.01), (0.18, 0.008, 0.035), gold, 0.006); c.rotation_euler.y = -0.85
        else:
            f = F(8.0) + (i - MONTHS_SWUM) * 5
            drop = kit.ball((cx, CY - 0.028, cz - 0.045), (0.05, 0.012, 0.05), rain_col, 16)
            bpy.ops.mesh.primitive_cone_add(vertices=16, radius1=0.042, depth=0.075, location=(cx, CY - 0.028, cz + 0.022))
            tip = bpy.context.object; tip.data.materials.append(rain_col); tip.scale.y = 0.25
            for o in (drop, tip):
                kit.show_between(o, f, None)
                base = o.scale.copy()
                kit.key(o, "scale", f, base * 1.8); kit.key(o, "scale", f + 5, base)
    # rain outside the window
    rng = random.Random(5); streak = photo.plain("C9D6E0", 0.2)
    for k in range(90):
        x = 2.45 + rng.random() * 0.9; y = 0.6 + rng.random() * 2.1; z0 = rng.random() * 1.8
        o = box((x, y, 1.0), (0.006, 0.006, 0.16), streak, 0)
        for f in range(F(7.3), F(11.7), 2):
            zz = 1.0 + ((z0 - (f / 30) * 3.4) % 1.8)
            kit.key(o, "location", f, (x, y, zz))
    k3.mood("bored", 1); k3.mood("happy", F(9.3))
    v3.mood("smug", 1); v3.mood("shocked", F(8.2)); v3.mood("sad", F(9.6))
    k3.pose(F(7.3), F(11.6), bob=0.35)
    v3.pose(F(7.3), F(8.2), bob=0.4, point=0.0)
    v3.pose(F(8.2), F(11.6), bob=0.15, cheer=0.0, lean=0.3)
    k3.finish(FRAMES); v3.finish(FRAMES)

# =============================================================== PLACE 4: the pool in the monsoon
with D.place("monsoon", exposure=0.35):
    photo.light("overcast", sky=1.0)
    k4 = kaasu(loc=(-0.74, 2.0, 0.19), rz=0.18)
    v4 = velli(loc=(0.76, 1.95, 0.19), rz=-0.2)
    pool_shell(-6.0, 6.0, -9.0, 1.15, 1.15, "6FA79A", 0.0, deck_y=30.0, deck_tint="9DA39C", wet=0.85)
    water_plane(-6.0, 6.0, -9.0, 1.15, 0.0, water_mat("water_rain", (0.60, 0.82, 0.74), 0.03, 0.55, speed=1.8))
    pool_block(9.4, tint_door="476E72", roof="7C3F38", wet=0.6)
    diving_tower(-4.0, 6.2, h=3.0)
    pool_ladder(2.45, 1.25)
    parasol((-3.0, 4.6, 0.18), folded=True); parasol((2.6, 5.4, 0.18), "1B6FA8", "F4F1EA", folded=True)
    lounger((2.2, 4.4, 0.18), rz=1.35, col="C9CDC8"); lounger((-2.3, 6.3, 0.18), rz=-0.2, col="C9CDC8")
    for k, (x, y, mid) in enumerate(((-4.6, 8.2, "potted_plant_01"), (4.4, 7.6, "pachira_aquatica_01"), (1.3, 8.8, "potted_plant_02"))):
        L.prop(mid, (x, y, 0.18), rz=k, s=1.25)
    L.prop("plastic_monobloc_chair_01", (3.1, 3.2, 0.18), rz=2.3, rot=(1.55, 0, 2.3))
    L.prop("metal_trash_can", (-3.6, 8.4, 0.18))
    L.prop("wooden_bucket_01", (1.8, 2.9, 0.18), h=0.4)
    photo.litter((-4, 4, 1.6, 6.5), 260, z=0.19, kind="garden")
    photo.litter((-2.4, 2.4, -4.0, 1.0), 45, z=0.006, kind="garden", seed=7)        # leaves floating
    greenery([(-6.0, 12.0, 7.0), (-1.9, 13.0, 7.8), (3.4, 12.2, 6.6), (7.5, 10.5, 6.4), (-9.5, 6, 7), (9.5, 4, 7)])
    photo.horizon(38, seed=12, trees=32, ground=None)
    ground_around(-6.3, 6.3, -9.3, 1.45, "5F7F48")
    # Kaasu under a big umbrella, with what was never spent: three discs = ₹4,500
    um_top = (-0.98, 2.3, 1.98)
    tube([(-1.32, 1.85, 0.75), (um_top[0], um_top[1], um_top[2] + 0.05)], 0.022, CHROME())
    bpy.ops.mesh.primitive_cone_add(vertices=16, radius1=0.95, radius2=0.03, depth=0.42, end_fill_type="NOTHING", location=um_top)
    um = bpy.context.object; um.data.materials.append(stripes("um_green", "12804F", "F2B21B", 8, 0.35))
    um.modifiers.new("t", "SOLIDIFY").thickness = 0.012; um.rotation_euler = (0.1, -0.08, 0)
    kit.ball((um_top[0], um_top[1], um_top[2] + 0.26), 0.04, CHROME(), 10)
    for i in range(int((YEARLY - paid[-1]) / MONTHLY)):
        coin_disc((-0.17, 1.55, 0.19 + 0.038 + i * 0.076), False, r=0.21, h=0.076)
    # Velli's year pass, sunk and unused
    sunk = pass_card((0.2, -0.1, -0.5), s=1.0)
    for f in range(F(10.3), F(DUR) + 2, 3):
        u = min(1.0, max(0.0, (f / 30 - 11.0) / 2.6)); e = 1 - (1 - u) ** 2
        kit.key(sunk, "location", f, (0.2 + 0.07 * math.sin(f / 17), -0.1, -0.42 - 0.55 * e))
        kit.key(sunk, "rotation_euler", f, (0.55 * (1 - e) + 0.12 * math.sin(f / 21) + 0.28, 0.2 * math.sin(f / 27), 0.3))
    # rings where drops land on the water
    rr = random.Random(23); ringm = photo.plain("DCE8E4", 0.1, 0.0, name="ripple_ring")
    for k in range(70):
        x, y = rr.uniform(-2.8, 2.8), rr.uniform(-3.2, 1.0); period = rr.randint(20, 34); off = rr.randrange(period)
        o = torus((x, y, 0.004), 1.0, 0.03, ringm, seg=20); o.visible_shadow = False
        for f in range(F(10.3), FRAMES + 1, 2):
            a = ((f + off) % period) / period
            s = 0.015 + 0.14 * a
            o.scale = (s, s, s * max(0.05, 1 - a) * 0.35); o.keyframe_insert("scale", frame=f)
    # drops bouncing off the deck
    splash = photo.plain("E6EEF2", 0.08, 0.0, name="splash")
    for k in range(120):
        x, y = rr.uniform(-3, 3), rr.uniform(1.2, 6.0); period = rr.randint(7, 13); off = rr.randrange(period)
        o = kit.ball((x, y, 0.2), 0.014, splash, 6)
        for f in range(F(10.3), FRAMES + 1, 2):
            a = ((f + off) % period) / period
            kit.key(o, "location", f, (x, y, 0.19 + 0.09 * math.sin(math.pi * a)))
    photo.rain(amount=1.1, wind=0.7)
    photo.air((0, 6, 3), (16, 22, 7), 0.006, col="C9D8D2", motes=0)
    k4.mood("happy", 1); k4.mood("smug", F(13.8)); k4.mood("grin", F(14.5))
    v4.mood("sad", 1); v4.mood("shocked", F(12.35)); v4.mood("sad", F(13.25))
    k4.pose(F(10.3), F(13.7), bob=0.3)
    k4.pose(F(13.7), F(14.4), bob=0.4)
    k4.pose(F(14.4), FRAMES, bob=0.8, wave=0.7)
    v4.pose(F(10.3), FRAMES, bob=0.1, lean=0.35)
    k4.finish(FRAMES); v4.finish(FRAMES)

# =============================================================== SHOTS
sh1 = D.shot(0.0, 3.4, "pool", k1, size="wide", angle="eye", move="crane_down", amount=0.55, open="snap",
             pos=(0.0, -3.9, 1.12), look=(0.0, 1.2, 1.55), lens=32, fstop=5.6, note="hook: both coins and both choices")
D.shot(3.4, 5.5, "pool", v1, size="close", angle="eye", move="arc_left", amount=0.6,
       pos=(0.05, -2.0, 0.82), look=(0.62, 1.2, 1.16), lens=38, fstop=2.8, note="Velli boasts, pass held up")
D.shot(5.5, 7.7, "boards", k2, size="full", angle="low", move="pedestal_up", amount=0.7, into="whip_right",
       pos=(0.0, -4.55, 1.3), look=(0.0, 1.0, 2.12), lens=32, fstop=5.6, note="the race: two stacks climb")
D.shot(7.7, 9.5, "changing", v3, size="wide", angle="eye", move="truck_left", amount=0.8, into="dip",
       pos=(0.05, -2.5, 1.35), look=(0.05, 1.8, 1.62), lens=26, fstop=4.0, note="May ends: rain at the window")
D.shot(9.5, 11.2, "changing", (0.12, 2.96, 1.45), height=1.2, size="close", angle="eye", move="crane_up", amount=0.35,
       pos=(0.1, -0.35, 1.86), look=(0.12, 2.96, 2.07), lens=38, fstop=3.2, note="the calendar: five ticks, then rain")
sh6 = D.shot(11.2, 13.9, "monsoon", v4, size="medium", angle="high", move="static", into="defocus",
             pos=(0.1, -2.6, 0.5), look=(0.3, 0.6, -0.2), lens=32, fstop=4.0, note="under water to the surface: the unused pass, then Velli")
D.shot(13.9, DUR, "monsoon", k4, size="full", angle="eye", move="dolly_out", amount=0.55,
       pos=(0.0, -3.6, 1.1), look=(0.0, 1.8, 1.55), lens=32, fstop=4.0, note="the answer: Kaasu dry with what was saved")
D.finish()


# ---------------------------------------------------------------- the dive: under the water, then up to Velli
def dive():
    i = D.shots.index(sh6); cam = D.cams[i]
    P = [(10.7, (0.2, -1.75, -0.3), (0.22, -0.1, -0.6)), (12.1, (0.18, -1.8, -0.28), (0.22, -0.1, -0.82)),
         (12.9, (1.0, -1.15, 0.82), (0.83, 1.95, 1.16)), (14.3, (1.02, -0.95, 0.86), (0.83, 1.95, 1.19))]
    prev = None
    for f in range(sh6.f0 - 9, sh6.f1 + 10):
        t = (f - 1) / FPS
        j = max(0, min(len(P) - 2, next((k for k in range(len(P) - 1) if t < P[k + 1][0]), len(P) - 2)))
        raw = (t - P[j][0]) / (P[j + 1][0] - P[j][0])
        u = film.smoother(raw)
        ua = film.smoother(min(1.0, raw * 1.5)) if j == 1 else u    # on the way up the aim leads, so Velli's face stays under the text
        c = Vector(P[j][1]).lerp(Vector(P[j + 1][1]), u); a = Vector(P[j][2]).lerp(Vector(P[j + 1][2]), ua)
        c += Vector((0.012 * math.sin(t * 1.7), 0, 0.01 * math.sin(t * 2.3)))
        rot = (a - c).to_track_quat("-Z", "Y").to_euler("XYZ", prev) if prev else (a - c).to_track_quat("-Z", "Y").to_euler("XYZ")
        prev = rot
        cam.location = c; cam.rotation_euler = rot
        cam.keyframe_insert("location", frame=f); cam.keyframe_insert("rotation_euler", frame=f)
        cam.data.dof.focus_distance = (a - c).length; cam.data.dof.keyframe_insert("focus_distance", frame=f)


dive()

# =============================================================== TEXT (every string is in meta.json)
ov = Overlay(S)
# frame 1: the shared sum, the claim and both choices
ov.text("₹12,000 each to swim", "label", 1, F(3.35), y=0.14, hi="₹12,000", maxw=0.84)
ov.text("One coin wastes ₹4,500", "line", 1, F(3.35), y=0.215, hi="₹4,500", maxw=0.87)
ov.text("Kaasu", "tag_a", 1, F(3.35), x=-0.245, y=0.30, color="gold", maxw=0.42)
ov.text("₹1,500 a month", "tag_a", 1, F(3.35), x=-0.245, y=0.355, color="white", maxw=0.43)
ov.text("Velli", "tag_b", 1, F(3.35), x=0.245, y=0.30, color="silver", maxw=0.42)
ov.text("₹12,000 a year", "tag_b", 1, F(3.35), x=0.245, y=0.355, color="white", maxw=0.43)
ov.text("Which coin? Pick one!", "label", F(1.5), F(3.35), y=0.43, color="gold", pop="slam")
# Velli's claim
ov.text("Velli:", "label", F(3.4), F(5.5), y=0.14, color="silver", pop="slam")
ov.text("Yearly is cheaper!", "line", F(3.4), F(5.5), y=0.215, hi="cheaper!", maxw=0.87, pop="slam")
# the race
ov.text("Kaasu paid", "label", F(5.55), F(7.65), x=-0.245, y=0.16, color="gold", maxw=0.42)
ov.text("Velli paid", "label", F(5.55), F(7.65), x=0.245, y=0.16, color="silver", maxw=0.42)
ov.text("₹1,500", "line", F(5.6), F(5.85), x=-0.245, y=0.235, maxw=0.43)
ov.text("₹3,000", "line", F(5.85), F(6.1), x=-0.245, y=0.235, maxw=0.43, pop=False)
ov.text("₹4,500", "line", F(6.1), F(6.35), x=-0.245, y=0.235, maxw=0.43, pop=False)
ov.text("₹6,000", "line", F(6.35), F(6.6), x=-0.245, y=0.235, maxw=0.43, pop=False)
ov.text("₹7,500", "line", F(6.6), F(7.65), x=-0.245, y=0.235, maxw=0.43, color="gold")
ov.text("₹12,000", "line", F(5.6), F(7.65), x=0.245, y=0.235, maxw=0.43)
# the turn
ov.text("After May: monsoon", "line", F(7.85), F(11.15), y=0.155, hi="monsoon", maxw=0.86, pop="slam")
ov.text("Both stop swimming", "line", F(9.2), F(11.15), y=0.235, hi="stop", maxw=0.86, pop="slam")
ov.text("Velli's real price:", "label", F(11.3), F(13.85), y=0.15, color="silver", maxw=0.86)
ov.text("₹2,400 a month", "line", F(11.3), F(13.85), y=0.23, hi="₹2,400", maxw=0.87, pop="slam")
# the answer: last thing on screen
ov.text("Kaasu wins:", "line", F(14.05), None, y=0.155, hi="Kaasu", maxw=0.85, pop="slam")
ov.text("₹4,500 less to swim", "line", F(14.05), None, y=0.245, hi="₹4,500", maxw=0.87, pop="slam")

render.run(S, ov, render.cli())
