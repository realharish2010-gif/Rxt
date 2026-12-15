"""Coin Noir pieces: a rain-soaked night alley in black and white, with gold as the only colour.

The set renders in colour; `grade()` (hooked into render.GRADE by `look()`) turns everything
black and white except saturated gold (the buddy, coins), then adds contrast, grain and a vignette.
"""
import bpy, bmesh, math, random
import numpy as np
from mathutils import Vector, Matrix, Euler
import kit, render


def look(fog=0.10, gold_keep=1.0):
    """Night sky + the black-and-white grade with gold kept. Call once, after render.setup()."""
    kit.night_sky(top="05060A", mid="10131A", horizon="2A2E36", strength=0.7, light=0.3)
    S = bpy.context.scene
    S.view_settings.look = "AgX - High Contrast"
    c = S.cycles                                   # film grain hides the last bit of noise; noir needs little bounce light
    c.samples = 12; c.diffuse_bounces = 2; c.glossy_bounces = 2; c.max_bounces = 5
    state = {"fog": fog, "gold": gold_keep}

    def grade(a):
        rgb = a[..., :3]
        lum = rgb @ np.array([0.2126, 0.7152, 0.0722], np.float32)
        mx, mn = rgb.max(axis=2), rgb.min(axis=2)
        sat = (mx - mn) / np.maximum(mx, 1e-4)
        r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
        # gold/amber: red >= green > blue, clearly saturated
        gold = np.clip((sat - 0.35) * 3, 0, 1) * (r >= g * 0.95) * (g > b * 1.15) * (g > r * 0.45)
        gold = (gold * state["gold"])[..., None]
        curve = np.clip((lum - 0.5) * 1.25 + 0.5, 0, 1)            # punchier mid contrast
        bw = np.repeat(curve[..., None], 3, axis=2) * np.array([1.0, 0.99, 0.96], np.float32)  # faint silver tone
        out = a.copy()
        out[..., :3] = bw * (1 - gold) + rgb * gold
        h, w = lum.shape
        yy, xx = np.mgrid[0:h, 0:w]
        d = ((xx / w - 0.5) ** 2 * 1.4 + (yy / h - 0.5) ** 2) ** 0.5
        out[..., :3] *= np.clip(1.15 - d * 1.1, 0.35, 1)[..., None]  # vignette
        out[..., :3] += state["fog"] * (yy / h)[..., None] * 0.25      # faint haze rising from the street
        return out

    def finish(a, f):
        rng = np.random.default_rng(1000 + f)                          # film grain, fixed per frame
        n = rng.normal(0, 0.022, a.shape[:2]).astype(np.float32)
        a[..., :3] = np.clip(a[..., :3] + n[..., None], 0, 1)
        return a

    render.GRADE, render.FINISH = grade, finish




def chamfer(bm, verts, size, bev=0.0, soft=False):
    """Softens a new box's edges with a small 45-degree chamfer (about 0.6 cm, at most a fifth of
    its thinnest side), so every edge catches a thin highlight instead of reading as a razor CG edge.
    Pure geometry: no render cost. Boxes thinner than 1.5 cm stay as they are."""
    if not kit.CHAMFER:
        return
    t = min(abs(v) for v in size)
    w = bev or min(0.006 + 0.004 * min(t, 1.0), t * 0.2)
    if t < 0.015 or w <= 0:
        return
    seg = 1
    if soft:                       # cushions, upholstery, bags: rounded, stuffed edges
        w, seg = min(0.06, t * 0.35), 3
    vs = set(verts)
    edges = list({e for v in verts for e in v.link_edges})
    res = bmesh.ops.bevel(bm, geom=list(vs) + edges, offset=w, offset_type="OFFSET", segments=seg, profile=0.5,
                          affect="EDGES", clamp_overlap=True)
    if soft:
        for f in res["faces"]:
            f.smooth = True


class Batch:
    """Collects many small boxes and cylinders into one mesh per material. Building thousands of
    separate objects with bpy.ops is very slow; a batch builds the same detail in seconds."""

    def __init__(self):
        self.parts = {}

    def _bm(self, m):
        return self.parts.setdefault(m.name, (m, bmesh.new()))[1]

    def box(self, loc, size, m, bev=0.0, rz=0.0, rot=None):
        rot = rot or (0, 0, rz)
        M = Matrix.LocRotScale(Vector(loc), Euler(rot).to_quaternion(), Vector(size))
        bm = self._bm(m)
        g = bmesh.ops.create_cube(bm, size=1, matrix=M)
        chamfer(bm, g["verts"], size, bev, soft=m.name.startswith("fabric"))

    def cyl(self, loc, r, d, m, v=12, rot=(0, 0, 0), smooth=False):
        M = Matrix.LocRotScale(Vector(loc), Euler(rot).to_quaternion(), Vector((1, 1, 1)))
        bmesh.ops.create_cone(self._bm(m), cap_ends=True, segments=v, radius1=r, radius2=r, depth=d, matrix=M)

    def flush(self, name="detail"):
        out = []
        for m, bm in self.parts.values():
            me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
            o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
            me.materials.append(m); out.append(o)
        self.parts = {}
        return out


B = Batch()


def _nodes(name):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree
    return m, nt, nt.nodes["Principled BSDF"]


def _coords(nt, scale):
    tc = nt.nodes.new("ShaderNodeTexCoord"); mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (scale, scale, scale)
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    return mp.outputs["Vector"]


def brick(col="5E524A", mortar="2A2724", scale=1.0, wet=0.35, side="x"):
    """Real brick: staggered bricks with colour variation, recessed mortar, soot and grime that
    gather low on the wall, and wet streaks (lower roughness) running down."""
    name = f"brick_{col}_{mortar}_{scale}_{wet}_{side}"
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m, nt, b = _nodes(name); L = nt.links.new
    tc = nt.nodes.new("ShaderNodeTexCoord"); mp = nt.nodes.new("ShaderNodeMapping")
    # bricks run along the wall (y) and up (z): map (y, z) to the texture's (x, y)
    mp.inputs["Rotation"].default_value = (math.pi / 2, 0, math.pi / 2) if side == "x" else (math.pi / 2, 0, 0)
    L(tc.outputs["Object"], mp.inputs["Vector"])
    br = nt.nodes.new("ShaderNodeTexBrick")
    br.inputs["Scale"].default_value = 4.2 * scale; br.inputs["Mortar Size"].default_value = 0.018
    br.inputs["Mortar Smooth"].default_value = 0.2; br.inputs["Bias"].default_value = 0.0
    br.inputs["Brick Width"].default_value = 0.5; br.inputs["Row Height"].default_value = 0.18
    c = kit.rgb(col)
    br.inputs["Color1"].default_value = c
    br.inputs["Color2"].default_value = [v * 0.62 for v in c[:3]] + [1]
    br.inputs["Mortar"].default_value = kit.rgb(mortar)
    L(mp.outputs["Vector"], br.inputs["Vector"])
    # grime: large noise, darker near the ground
    n = nt.nodes.new("ShaderNodeTexNoise"); n.inputs["Scale"].default_value = 0.8; n.inputs["Detail"].default_value = 8
    L(tc.outputs["Object"], n.inputs["Vector"])
    sep = nt.nodes.new("ShaderNodeSeparateXYZ"); L(tc.outputs["Object"], sep.inputs[0])
    low = nt.nodes.new("ShaderNodeMapRange"); low.inputs["From Min"].default_value = 0; low.inputs["From Max"].default_value = 3.5
    low.inputs["To Min"].default_value = 0.45; low.inputs["To Max"].default_value = 1.0
    L(sep.outputs["Z"], low.inputs["Value"])
    mul = nt.nodes.new("ShaderNodeMix"); mul.data_type = "RGBA"; mul.blend_type = "MULTIPLY"; mul.inputs["Factor"].default_value = 1
    L(br.outputs["Color"], mul.inputs["A"]); L(n.outputs["Color"], mul.inputs["B"])
    mul2 = nt.nodes.new("ShaderNodeMath"); mul2.operation = "MULTIPLY"
    hsv = nt.nodes.new("ShaderNodeHueSaturation"); L(mul.outputs["Result"], hsv.inputs["Color"])
    L(low.outputs["Result"], hsv.inputs["Value"]); L(hsv.outputs["Color"], b.inputs["Base Color"])
    # wet streaks: stretched noise -> roughness 0.15..0.75
    st = nt.nodes.new("ShaderNodeTexNoise"); st.inputs["Scale"].default_value = 3; st.inputs["Detail"].default_value = 4
    smp = nt.nodes.new("ShaderNodeMapping"); smp.inputs["Scale"].default_value = (6, 6, 0.25)
    L(tc.outputs["Object"], smp.inputs["Vector"]); L(smp.outputs["Vector"], st.inputs["Vector"])
    rr = nt.nodes.new("ShaderNodeMapRange"); rr.inputs["From Min"].default_value = 0.35; rr.inputs["From Max"].default_value = 0.65
    rr.inputs["To Min"].default_value = 0.85; rr.inputs["To Max"].default_value = 0.85 - 0.7 * wet
    L(st.outputs["Fac"], rr.inputs["Value"]); L(rr.outputs["Result"], b.inputs["Roughness"])
    # mortar recess + rough brick faces
    bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.6; bp.inputs["Distance"].default_value = 0.02
    L(br.outputs["Fac"], bp.inputs["Height"])
    bp2 = nt.nodes.new("ShaderNodeBump"); bp2.inputs["Strength"].default_value = 0.25
    fine = nt.nodes.new("ShaderNodeTexNoise"); fine.inputs["Scale"].default_value = 60; fine.inputs["Detail"].default_value = 4
    L(tc.outputs["Object"], fine.inputs["Vector"]); L(fine.outputs["Fac"], bp2.inputs["Height"]); L(bp2.outputs["Normal"], bp.inputs["Normal"])
    L(bp.outputs["Normal"], b.inputs["Normal"])
    return m


def wet_ground(col="17181B", puddles=0.5, cobble=True):
    """Wet asphalt or cobbles with real puddles: a noise mask makes mirror-smooth pools between
    rough, darker ground, with raindrop ripples (fine bump) everywhere."""
    name = f"wetground_{col}_{puddles}_{cobble}"
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m, nt, b = _nodes(name); L = nt.links.new
    tc = nt.nodes.new("ShaderNodeTexCoord")
    n = nt.nodes.new("ShaderNodeTexNoise"); n.inputs["Scale"].default_value = 0.35; n.inputs["Detail"].default_value = 6
    n.inputs["Roughness"].default_value = 0.6
    L(tc.outputs["Object"], n.inputs["Vector"])
    mask = nt.nodes.new("ShaderNodeMapRange")
    mask.inputs["From Min"].default_value = 0.62 - puddles * 0.2; mask.inputs["From Max"].default_value = 0.66 - puddles * 0.2
    L(n.outputs["Fac"], mask.inputs["Value"])                  # 1 = puddle
    rough = nt.nodes.new("ShaderNodeMapRange"); rough.inputs["To Min"].default_value = 0.42; rough.inputs["To Max"].default_value = 0.015
    L(mask.outputs["Result"], rough.inputs["Value"]); L(rough.outputs["Result"], b.inputs["Roughness"])
    c = kit.rgb(col)
    base = nt.nodes.new("ShaderNodeMix"); base.data_type = "RGBA"
    base.inputs["A"].default_value = c; base.inputs["B"].default_value = [v * 0.35 for v in c[:3]] + [1]
    L(mask.outputs["Result"], base.inputs["Factor"])
    height = None
    if cobble:
        v = nt.nodes.new("ShaderNodeTexVoronoi"); v.feature = "DISTANCE_TO_EDGE"; v.inputs["Scale"].default_value = 3.2
        L(tc.outputs["Object"], v.inputs["Vector"])
        cr = nt.nodes.new("ShaderNodeMapRange"); cr.inputs["From Max"].default_value = 0.08
        L(v.outputs["Distance"], cr.inputs["Value"]); height = cr.outputs["Result"]
        tint = nt.nodes.new("ShaderNodeTexVoronoi"); tint.inputs["Scale"].default_value = 3.2
        L(tc.outputs["Object"], tint.inputs["Vector"])
        tm = nt.nodes.new("ShaderNodeMix"); tm.data_type = "RGBA"; tm.blend_type = "MULTIPLY"; tm.inputs["Factor"].default_value = 0.35
        L(base.outputs["Result"], tm.inputs["A"]); L(tint.outputs["Color"], tm.inputs["B"])
        L(tm.outputs["Result"], b.inputs["Base Color"])
    else:
        L(base.outputs["Result"], b.inputs["Base Color"])
    rip = nt.nodes.new("ShaderNodeTexVoronoi"); rip.inputs["Scale"].default_value = 40
    L(tc.outputs["Object"], rip.inputs["Vector"])
    bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.08; L(rip.outputs["Distance"], bp.inputs["Height"])
    if height is not None:                      # cobble edges, flattened inside puddles
        flat = nt.nodes.new("ShaderNodeMath"); flat.operation = "MULTIPLY"
        inv = nt.nodes.new("ShaderNodeMath"); inv.operation = "SUBTRACT"; inv.inputs[0].default_value = 1
        L(mask.outputs["Result"], inv.inputs[1]); L(height, flat.inputs[0]); L(inv.outputs[0], flat.inputs[1])
        bp2 = nt.nodes.new("ShaderNodeBump"); bp2.inputs["Strength"].default_value = 0.5; bp2.inputs["Distance"].default_value = 0.03
        L(flat.outputs[0], bp2.inputs["Height"]); L(bp2.outputs["Normal"], bp.inputs["Normal"])
    L(bp.outputs["Normal"], b.inputs["Normal"])
    return m


def haze(size=(14, 70, 16), loc=(0, 28, 8), density=0.012, col="D9E1EA"):
    """Thin volumetric haze so lamp cones and blind stripes show in the air (the noir light shafts).
    Costs a few seconds per frame; keep density 0.006-0.02."""
    o = kit.cube(loc, size, None)
    m = bpy.data.materials.new("haze"); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    v = nt.nodes.new("ShaderNodeVolumePrincipled"); v.inputs["Density"].default_value = density
    v.inputs["Color"].default_value = kit.rgb(col); v.inputs["Anisotropy"].default_value = 0.35
    out = nt.nodes.new("ShaderNodeOutputMaterial"); nt.links.new(v.outputs[0], out.inputs["Volume"])
    o.data.materials.append(m); o.visible_shadow = False
    return o


def window(x, y, z, sx, lit=False, w=1.1, h=1.5):
    """A recessed sash window facing into the alley: stone sill and lintel, frame, mullions,
    dark glass that reflects the lamps, or warm light with a drawn blind."""
    frame = kit.mat("1E1C1A", 0.55)
    stone = kit.mat("8A8580", 0.8, bump=0.5, scale=30)
    B.box((x - sx * 0.04, y, z - h / 2 - 0.07), (0.28, w + 0.3, 0.12), stone, bev=0.01)   # sill
    B.box((x - sx * 0.02, y, z + h / 2 + 0.1), (0.16, w + 0.25, 0.2), stone)             # lintel
    gl = kit.glow(random.choice(("FFD49A", "FFE3B5", "F2D2A0")), random.uniform(2.5, 5)) if lit else kit.mat("08090B", 0.04)
    B.box((x + sx * 0.12, y, z), (0.04, w, h), gl)                                        # glass, set back
    for k in (-1, 1):
        B.box((x - sx * 0.0, y + k * w / 2, z), (0.22, 0.06, h), frame)
    B.box((x - sx * 0.0, y, z), (0.2, 0.05, h), frame)                                    # mullion
    B.box((x - sx * 0.0, y, z + 0.05), (0.2, w, 0.05), frame)                             # meeting rail
    if lit and random.random() < 0.6:                                                        # half-drawn blind
        B.box((x + sx * 0.09, y, z + h * 0.25), (0.02, w * 0.95, h * 0.5), kit.mat("CFC6B0", 0.9))


def fire_escape(x, y, sx, floors, seg=3.4):
    """Iron fire escape: landings with slatted floors, railings with bars, diagonal ladders."""
    metal = kit.mat("141517", 0.45, 0.7, bump=0.3, scale=40)
    for fl in floors:
        z = fl * 3.2 - 0.3
        cx = x - sx * 0.85
        for k in range(9):                                    # slatted floor
            B.box((cx, y - seg / 2 + 0.2 + k * (seg - 0.4) / 8, z), (1.5, 0.06, 0.04), metal)
        B.box((cx - sx * 0.72, y, z + 0.95), (0.05, seg, 0.05), metal)          # top rail
        B.box((cx - sx * 0.72, y, z + 0.5), (0.03, seg, 0.03), metal)           # mid rail
        for k in range(13):                                   # balusters
            B.box((cx - sx * 0.72, y - seg / 2 + k * seg / 12, z + 0.48), (0.025, 0.025, 0.95), metal)
        for e in (-1, 1):
            B.box((cx, y + e * seg / 2, z + 0.48), (1.5, 0.04, 0.04), metal)
        # ladder to the next floor
        a = math.atan2(3.2, seg * 0.8)
        for side in (-0.25, 0.25):
            B.box((cx + side, y, z + 1.6), (0.05, seg * 0.8 / math.cos(a) * 0.98, 0.05), metal, rot=(a, 0, 0))
        for k in range(10):
            t = k / 9
            B.box((cx, y - seg * 0.4 + t * seg * 0.8, z + t * 3.2), (0.5, 0.03, 0.03), metal)


def pipe(x, y, sx, top, r=0.07):
    """Drainpipe down the wall with brackets and an elbow at the bottom."""
    m = kit.mat("1A1B1D", 0.35, 0.6)
    B.cyl((x - sx * 0.12, y, top / 2), r, top, m, 12, smooth=True)
    for z in range(1, int(top), 3):
        B.box((x - sx * 0.06, y, z), (0.14, 0.2, 0.05), m)
    B.cyl((x - sx * 0.25, y, 0.12), r, 0.3, m, 12, rot=(0, math.pi / 2, 0), smooth=True)


def ac_unit(x, y, z, sx):
    m = kit.mat("6E6A66", 0.5, 0.3, bump=0.3, scale=25)
    B.box((x - sx * 0.35, y, z), (0.7, 1.0, 0.6), m, bev=0.03)
    for k in range(7):
        B.box((x - sx * 0.71, y, z - 0.22 + k * 0.07), (0.02, 0.9, 0.02), kit.mat("2A2826", 0.6))
    B.box((x - sx * 0.5, y, z - 0.33), (0.6, 0.06, 0.06), kit.mat("1A1B1D", 0.4, 0.6))   # bracket


def dumpster(loc, rz=0.0):
    x, y, z = loc
    m = kit.mat("2E3330", 0.45, 0.5, bump=0.5, scale=12)
    B.box((x, y, 0.65), (1.4, 2.4, 1.2), m, bev=0.04, rz=rz)
    B.box((x + 0.1, y, 1.3), (1.5, 2.45, 0.08), kit.mat("1E211F", 0.5, 0.4), rot=(0, 0.12, rz))
    for e in (-1, 1):
        B.cyl((x, y + e * 1.0, 0.1), 0.1, 0.08, kit.mat("111111", 0.6), 12, rot=(0, math.pi / 2, 0))


def wires(width, depth, n=6, sag=0.9):
    """Sagging cables strung across the alley between the walls."""
    m = kit.mat("0B0B0C", 0.5)
    for i in range(n):
        y = random.uniform(-2, depth * 0.7); z = random.uniform(5.5, 11)
        dy = random.uniform(-1.5, 1.5)
        pts = []
        for k in range(9):
            t = k / 8
            pts.append((-width / 2 - 0.1 + t * (width + 0.2), y + dy * t, z - sag * 4 * t * (1 - t) * random.uniform(0.8, 1.2)))
        kit.tube(pts, 0.012, m, "wire")


def steam(loc, frames, h=3.0):
    """A soft column of steam from a street grate (an animated, thin volume)."""
    x, y, z = loc
    kit.cube((x, y, 0.01), (0.9, 0.6, 0.02), kit.mat("0E0E0F", 0.4, 0.8))
    for k in range(6):
        kit.cube((x, y - 0.25 + k * 0.1, 0.025), (0.85, 0.03, 0.02), kit.mat("2A2A2C", 0.4, 0.8))
    o = kit.ball((x, y, h * 0.5), (0.7, 0.7, h * 0.55), None, 16)
    m = bpy.data.materials.new("steam"); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    tc = nt.nodes.new("ShaderNodeTexCoord"); n = nt.nodes.new("ShaderNodeTexNoise"); n.inputs["Scale"].default_value = 2.5
    n.inputs["Detail"].default_value = 3
    mp = nt.nodes.new("ShaderNodeMapping"); nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], n.inputs["Vector"])
    kit.key(mp.inputs["Location"], "default_value", 1, (0, 0, 0))
    kit.key(mp.inputs["Location"], "default_value", frames, (0, 0, -frames / 30 * 0.8))
    r = nt.nodes.new("ShaderNodeMapRange"); r.inputs["From Min"].default_value = 0.45; r.inputs["To Max"].default_value = 0.6
    nt.links.new(n.outputs["Fac"], r.inputs["Value"])
    v = nt.nodes.new("ShaderNodeVolumePrincipled"); nt.links.new(r.outputs["Result"], v.inputs["Density"])
    out = nt.nodes.new("ShaderNodeOutputMaterial"); nt.links.new(v.outputs[0], out.inputs["Volume"])
    o.data.materials.append(m); o.visible_shadow = False
    return o


def alley(frames=600, depth=60, width=7.0, lamps=1, blinds=True, clutter=1.0, fog=0.0, cobble=True, steam_vent=False, rake=1.5):
    """A narrow wet alley straight ahead: real brick walls with recessed windows, fire escapes,
    drainpipes, AC units, sagging wires, a dumpster, crates and bins, steam from a grate,
    cobbles with mirror puddles, caged lamps with hard cones in thin haze, and rain.
    The stage is around y 0..3 between the walls."""
    kit.plane((0, depth / 2 - 6, 0), (width * 2 + 4, depth + 12), wet_ground(cobble=cobble))
    for sx in (-1, 1):
        x = sx * (width / 2 + 0.5)
        y = -8.0
        while y < depth:
            seg = random.uniform(6, 11); hgt = random.uniform(14, 26)
            col = random.choice(["A07A66", "8E6A58", "B08C78", "7E604F"])   # grime darkens these
            kit.cube((x + sx * 0.5, y + seg / 2, hgt / 2), (1.0, seg, hgt), brick(col))
            B.box((x - sx * 0.02, y + seg / 2, hgt + 0.2), (0.4, seg, 0.4), kit.mat("4A4642", 0.8, bump=0.4))  # cornice
            B.box((x - sx * 0.01, y + seg / 2, 0.45), (0.12, seg, 0.9), kit.mat("3A3734", 0.9, bump=0.8, scale=14))  # base course
            near = y < depth * 0.45
            for k in range(int(seg // 2.4)):
                for fl in range(1, int(hgt // 3.2)):
                    wy, wz = y + 1.3 + k * 2.4, fl * 3.2 + 0.4
                    lit = random.random() < 0.1
                    if near:
                        window(x, wy, wz, sx, lit)
                    else:
                        B.box((x - sx * 0.01, wy, wz), (0.02, 1.0, 1.4), kit.glow("FFD49A", 4) if lit else kit.mat("0A0B0D", 0.05))
            if random.random() < 0.6:
                fire_escape(x, y + seg / 2, sx, range(2, int(hgt // 3.2), 1 if near else 2))
            if random.random() < 0.7:
                pipe(x, y + random.uniform(0.4, seg - 0.4), sx, hgt)
            for _ in range(random.randint(0, 2)):
                ac_unit(x, y + random.uniform(1, seg - 1), random.choice((3.2, 6.4, 9.6)) + 1.2, sx)
            if random.random() < 0.45:               # doorway with a lit transom and steps
                dy = y + seg / 2
                B.box((x - sx * 0.02, dy, 1.3), (0.12, 1.3, 2.6), kit.mat("120F0D", 0.6, bump=0.3, scale=20))
                B.box((x - sx * 0.05, dy, 2.75), (0.08, 1.5, 0.12), kit.mat("2A2826", 0.6))
                B.box((x - sx * 0.08, dy, 2.95), (0.02, 1.2, 0.3), kit.glow("FFE2B0", 6))
                B.box((x - sx * 0.35, dy, 0.08), (0.6, 1.6, 0.16), kit.mat("55514C", 0.85, bump=0.6, scale=20))
            y += seg
    can = kit.mat("2B2D31", 0.35, 0.7, bump=0.4, scale=18)
    for i in range(int(7 * clutter)):                # bins, crates, boxes, bags
        sx = random.choice((-1, 1)); px = sx * (width / 2 - 0.7); py = random.uniform(2, depth * 0.5)
        r = random.random()
        if r < 0.35:
            B.cyl((px, py, 0.55), 0.42, 1.1, can, 20, smooth=True)
            B.cyl((px, py, 1.12), 0.46, 0.06, can, 20, smooth=True)
        elif r < 0.7:
            for k in range(random.randint(1, 3)):
                B.box((px, py + random.uniform(-0.1, 0.1), 0.42 + k * 0.82), (0.9, 0.9, 0.8),
                         kit.mat("55524D", 0.85, bump=0.7, scale=10), bev=0.02, rz=random.uniform(-0.3, 0.3))
        else:
            for k in range(3):
                kit.ball((px + random.uniform(-0.4, 0.4), py + random.uniform(-0.4, 0.4), 0.3),
                         (0.45, 0.4, 0.32), kit.mat("0C0C0D", 0.25), 12)
    dumpster((-(width / 2 - 1.0), random.uniform(7, 12), 0))
    wires(width, depth, n=int(6 * clutter))
    if steam_vent:                                   # a few seconds per frame (volume)
        steam((width / 2 - 1.6, random.uniform(5, 9), 0), frames)
    if rake:                                         # cold sky spill grazing down both walls: shows every brick
        for sx in (-1, 1):
            for yy in (2, 14):
                kit.area("rake", (-sx * (width / 2 - 0.6), yy, 16), (sx * (width / 2 + 0.2), yy + 4, 2), 1800 * rake, "C9D6E6", 2.5)
    for i in range(lamps):                           # wall lamps throwing hard cones
        sx = -1 if i % 2 == 0 else 1
        lamp_at(Vector((sx * (width / 2 - 0.2), 4 + i * 14, 5.2)))
    if blinds:
        blind_light(Vector((width / 2 - 0.4, 0.5, 4.5)), Vector((-width / 2 - 0.2, 2.5, 2.6)))   # inside the alley, not behind the wall
    # the far end of the alley: a lit street beyond, seen through haze
    kit.plane((0, depth + 2, 8), (width * 3, 18), kit.glow("C9D6E6", 0.9), rot=(math.pi / 2, 0, 0))
    lamp_at(Vector((width / 2 - 0.3, depth - 4, 6)), 3000)
    if fog:
        haze(size=(width + 2, depth - 3, 18), loc=(0, depth / 2 + 4.5, 9), density=fog)   # starts behind the stage
    B.flush("alley")
    rain(frames)


def lamp_at(p, energy=4200):
    """A caged wall lamp with a hard spot pointing down (sharp noir shadows)."""
    kit.cube(p + Vector((0, 0, 0.25)), (0.5, 0.5, 0.12), kit.mat("1A1B1E", 0.4, 0.6))
    kit.ball(p, 0.22, kit.glow("FFE7C2", 40))
    l = bpy.data.lights.new("lamp", "SPOT"); l.energy = energy; l.color = (1, 0.86, 0.66)
    l.spot_size = math.radians(85); l.spot_blend = 0.15; l.shadow_soft_size = 0.05
    o = bpy.data.objects.new("lamp", l); bpy.context.scene.collection.objects.link(o)
    o.location = p - Vector((0, 0, 0.2)); kit.aim(o, (p.x * 0.3, p.y + 0.5, 0))
    return o


def blind_light(src, target, slats=11, energy=5200):
    """Venetian-blind stripes: a hard spot shining through a slatted panel onto a wall or the hero."""
    src, target = Vector(src), Vector(target)
    d = (target - src).normalized()
    panel = src + d * 1.2
    m = kit.mat("101010", 0.9)
    for k in range(slats):
        s = kit.cube(panel + Vector((0, 0, (k - slats / 2) * 0.16)), (0.02, 1.6, 0.08), m)
        s.visible_camera = False
    l = bpy.data.lights.new("blinds", "SPOT"); l.energy = energy; l.color = (1, 0.95, 0.86)
    l.spot_size = math.radians(40); l.spot_blend = 0.05; l.shadow_soft_size = 0.02
    o = bpy.data.objects.new("blinds", l); bpy.context.scene.collection.objects.link(o)
    o.location = src; kit.aim(o, target)


def rain(frames, sheets=3, n=540, area=(16, 40), height=18.0, speed=26.0):
    """Falling rain streaks, keyframed (no simulation): each sheet repeats every `height` metres."""
    m = kit.glow("C8D2E0", 0.45)
    for s in range(sheets):
        me = bpy.data.meshes.new("rain"); bm = bmesh.new()
        drops = [(random.uniform(-area[0] / 2, area[0] / 2), random.uniform(-4, area[1]), random.uniform(0, height),
                  random.uniform(0.35, 0.7)) for _ in range(n // sheets)]
        for rep in (0, 1):           # the same drops twice, one period apart, so the loop is seamless
            for x, y, z0, L in drops:
                z = z0 + rep * height
                v = [bm.verts.new((x + dx, y, z + dz)) for dx, dz in ((0, 0), (0.012, 0), (0.012, L), (0, L))]
                bm.faces.new(v)
        bm.to_mesh(me); bm.free()
        o = bpy.data.objects.new("rain", me); bpy.context.scene.collection.objects.link(o); me.materials.append(m)
        o.visible_shadow = False
        period = height / speed * 30
        off = s * height / sheets
        kit.key(o, "location", 1, (0, 0, -off))
        kit.key(o, "location", 1 + round(period), (0, 0, -off - height))
        _linear_cycle(o)


def _linear_cycle(o):
    """Make an object's location keys linear and repeat forever (rain sheets)."""
    act = o.animation_data.action
    curves = []
    try:
        curves = list(act.fcurves)
    except AttributeError:   # Blender 5 layered actions
        for layer in act.layers:
            for strip in layer.strips:
                for bag in strip.channelbags:
                    curves += list(bag.fcurves)
    for fc in curves:
        for kp in fc.keyframe_points:
            kp.interpolation = "LINEAR"
        fc.modifiers.new("CYCLES")


def lights(hero=(0, 1.2, 1.5), power=1.0):
    """Noir hero light: one hard key from high side, a cold rim from behind, almost no fill."""
    h = Vector(hero)
    k = kit.area("key", h + Vector((-3.5, -4.5, 5.5)), h, 2600 * power, "FFE9CF", 0.6)
    kit.area("rim", h + Vector((3.5, 5, 3)), h, 2400 * power, "CFE0FF", 1.2)
    kit.area("fill", h + Vector((1.5, -8, 0.5)), h, 140 * power, "D8E2FF", 6)
    return k
