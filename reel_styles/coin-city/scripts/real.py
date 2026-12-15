"""Cinematic Real pieces: Coin Noir's crazy-real detail and movie lighting, in full colour.

The set renders in colour; `look()` hooks a film grade into render (GRADE: teal shadows, warm
highlights, a soft S-curve, halation around bright lights, a vignette) and film grain (FINISH).
Real materials (brick, plaster, tiles, wood, wet ground) and dense props are built through the
Batch (one mesh per material) so scenes build in seconds. Any place, day or night.
"""
import bpy, bmesh, math, random
import numpy as np
from mathutils import Vector, Matrix, Euler
import kit, render


def look(split=1.0, warmth=1.0, halation=0.35, grain=0.018, vignette=1.0, exposure=0.0):
    """The film look. split: how strongly shadows go teal and highlights amber (0 = neutral)."""
    S = bpy.context.scene
    S.view_settings.look = "AgX - Medium High Contrast"
    S.view_settings.exposure = exposure
    c = S.cycles
    c.samples = 12; c.diffuse_bounces = 3; c.glossy_bounces = 2; c.max_bounces = 6

    def grade(a):
        rgb = a[..., :3]
        lum = (rgb @ np.array([0.2126, 0.7152, 0.0722], np.float32))[..., None]
        sh = np.clip(1 - lum * 2.2, 0, 1); hi = np.clip(lum * 1.6 - 0.6, 0, 1)
        rgb = rgb + split * (sh * np.array([-0.025, 0.012, 0.035], np.float32)
                             + hi * warmth * np.array([0.045, 0.012, -0.04], np.float32))
        rgb = np.clip((rgb - 0.5) * 1.08 + 0.5, 0, 1)                 # soft S
        if halation:                                                   # warm glow bleeding round bright lights
            from PIL import Image, ImageFilter
            br = np.clip(lum - 0.75, 0, 1)[..., 0]
            im = Image.fromarray((br * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(a.shape[0] * 0.012))
            g = np.asarray(im, np.float32)[..., None] / 255
            rgb = np.clip(rgb + halation * g * np.array([1.0, 0.45, 0.2], np.float32), 0, 1)
        h, w = rgb.shape[:2]
        yy, xx = np.mgrid[0:h, 0:w]
        d = ((xx / w - 0.5) ** 2 * 1.4 + (yy / h - 0.5) ** 2) ** 0.5
        rgb = rgb * np.clip(1.12 - d * 0.75 * vignette, 0.45, 1)[..., None]
        out = a.copy(); out[..., :3] = rgb
        return out

    def finish(a, f):
        rng = np.random.default_rng(1000 + f)
        n = rng.normal(0, grain, a.shape[:2]).astype(np.float32)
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

    def cyl(self, loc, r, d, m, v=12, rot=(0, 0, 0), smooth=False, r2=None):
        M = Matrix.LocRotScale(Vector(loc), Euler(rot).to_quaternion(), Vector((1, 1, 1)))
        bmesh.ops.create_cone(self._bm(m), cap_ends=True, segments=v, radius1=r, radius2=r if r2 is None else r2, depth=d, matrix=M)

    def ball(self, loc, r, m, sub=1, squash=(1, 1, 1)):
        M = Matrix.LocRotScale(Vector(loc), Euler((0, 0, 0)).to_quaternion(), Vector(squash))
        bmesh.ops.create_icosphere(self._bm(m), subdivisions=sub, radius=r, matrix=M)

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
    """Movie hero light: a soft-ish key from high side, a cool rim from behind, a little fill."""
    h = Vector(hero)
    k = kit.area("key", h + Vector((-3.5, -4.5, 5.5)), h, 2600 * power, "FFE9CF", 0.6)
    kit.area("rim", h + Vector((3.5, 5, 3)), h, 2400 * power, "CFE0FF", 1.2)
    kit.area("fill", h + Vector((1.5, -8, 0.5)), h, 260 * power, "D8E2FF", 6)
    return k


# ---------------------------------------------------------------- interiors (any real place)

def plaster(col="E8D9C0", rough=0.85, stain=0.35):
    """Painted plaster wall: slight colour drift, damp stains low down, fine trowel bump."""
    name = f"plaster_{col}_{rough}_{stain}"
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m, nt, b = _nodes(name); L = nt.links.new
    tc = nt.nodes.new("ShaderNodeNewGeometry")
    n = nt.nodes.new("ShaderNodeTexNoise"); n.inputs["Scale"].default_value = 0.9; n.inputs["Detail"].default_value = 6
    L(tc.outputs["Position"], n.inputs["Vector"])
    c = kit.rgb(col)
    ramp = nt.nodes.new("ShaderNodeValToRGB"); e = ramp.color_ramp.elements
    e[0].position = 0.35; e[0].color = [v * (1 - 0.35 * stain) for v in c[:3]] + [1]; e[1].position = 0.65; e[1].color = c
    L(n.outputs["Fac"], ramp.inputs["Fac"]); L(ramp.outputs["Color"], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = rough
    f = nt.nodes.new("ShaderNodeTexNoise"); f.inputs["Scale"].default_value = 40; f.inputs["Detail"].default_value = 3
    L(tc.outputs["Position"], f.inputs["Vector"])
    bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.12
    L(f.outputs["Fac"], bp.inputs["Height"]); L(bp.outputs["Normal"], b.inputs["Normal"])
    return m


def tiles(col="CFC6B8", col2="BDB2A2", grout="8C8478", size=0.6, rough=0.18):
    """Glossy floor tiles with grout lines and a slight tone change tile to tile."""
    name = f"tiles_{col}_{col2}_{size}"
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m, nt, b = _nodes(name); L = nt.links.new
    tc = nt.nodes.new("ShaderNodeNewGeometry")
    br = nt.nodes.new("ShaderNodeTexBrick")
    br.inputs["Scale"].default_value = 1.0 / size; br.inputs["Mortar Size"].default_value = 0.01
    br.inputs["Brick Width"].default_value = 1.0; br.inputs["Row Height"].default_value = 1.0; br.offset = 0.0
    br.inputs["Color1"].default_value = kit.rgb(col); br.inputs["Color2"].default_value = kit.rgb(col2)
    br.inputs["Mortar"].default_value = kit.rgb(grout)
    L(tc.outputs["Position"], br.inputs["Vector"]); L(br.outputs["Color"], b.inputs["Base Color"])
    rr = nt.nodes.new("ShaderNodeMapRange"); rr.inputs["To Min"].default_value = rough; rr.inputs["To Max"].default_value = 0.7
    L(br.outputs["Fac"], rr.inputs["Value"]); L(rr.outputs["Result"], b.inputs["Roughness"])
    bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.3
    L(br.outputs["Fac"], bp.inputs["Height"]); L(bp.outputs["Normal"], b.inputs["Normal"])
    return m


def wood(col="6B4226", rough=0.45):
    """Real wood: long grain stretched along the board (wave + noise), darker late-wood lines,
    a slightly glossier varnish on the grain and a fine pore bump."""
    name = f"wood_{col}_{rough}"
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m, nt, b = _nodes(name); L = nt.links.new
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (1.0, 1.0, 9.0)
    L(tc.outputs["Object"], mp.inputs["Vector"])
    wv = nt.nodes.new("ShaderNodeTexWave"); wv.wave_type = "RINGS"; wv.rings_direction = "Z"
    wv.inputs["Scale"].default_value = 3.2; wv.inputs["Distortion"].default_value = 6.0
    wv.inputs["Detail"].default_value = 3.0; wv.inputs["Detail Scale"].default_value = 1.4
    L(mp.outputs["Vector"], wv.inputs["Vector"])
    c = kit.rgb(col)
    ramp = nt.nodes.new("ShaderNodeValToRGB"); e = ramp.color_ramp.elements
    e[0].position = 0.15; e[0].color = [v * 0.55 for v in c[:3]] + [1]
    e[1].position = 0.75; e[1].color = [min(1, v * 1.15) for v in c[:3]] + [1]
    L(wv.outputs["Fac"], ramp.inputs["Fac"]); L(ramp.outputs["Color"], b.inputs["Base Color"])
    rr = nt.nodes.new("ShaderNodeMapRange"); rr.inputs["To Min"].default_value = rough * 0.7; rr.inputs["To Max"].default_value = min(1, rough * 1.25)
    L(wv.outputs["Fac"], rr.inputs["Value"]); L(rr.outputs["Result"], b.inputs["Roughness"])
    pore = nt.nodes.new("ShaderNodeTexNoise"); pore.inputs["Scale"].default_value = 90; pore.inputs["Detail"].default_value = 2
    L(mp.outputs["Vector"], pore.inputs["Vector"])
    bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.08
    L(pore.outputs["Fac"], bp.inputs["Height"])
    bp2 = nt.nodes.new("ShaderNodeBump"); bp2.inputs["Strength"].default_value = 0.06
    L(wv.outputs["Fac"], bp2.inputs["Height"]); L(bp.outputs["Normal"], bp2.inputs["Normal"])
    L(bp2.outputs["Normal"], b.inputs["Normal"])
    return m


def fabric(col="7A3B3B"):
    """Woven cloth: a fine crossed weave bump, soft sheen at grazing angles, a little colour drift."""
    name = f"fabric_{col}"
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m, nt, b = _nodes(name); L = nt.links.new
    tc = nt.nodes.new("ShaderNodeTexCoord")
    b.inputs["Base Color"].default_value = kit.rgb(col); b.inputs["Roughness"].default_value = 0.92
    b.inputs["Sheen Weight"].default_value = 0.6; b.inputs["Sheen Roughness"].default_value = 0.4
    b.inputs["Sheen Tint"].default_value = [min(1, v * 1.6 + 0.15) for v in kit.rgb(col)[:3]] + [1]
    w1 = nt.nodes.new("ShaderNodeTexWave"); w1.inputs["Scale"].default_value = 260; w1.bands_direction = "X"
    w2 = nt.nodes.new("ShaderNodeTexWave"); w2.inputs["Scale"].default_value = 260; w2.bands_direction = "Y"
    for w in (w1, w2):
        L(tc.outputs["Object"], w.inputs["Vector"])
    mx = nt.nodes.new("ShaderNodeMath"); mx.operation = "MULTIPLY"
    L(w1.outputs["Fac"], mx.inputs[0]); L(w2.outputs["Fac"], mx.inputs[1])
    n = nt.nodes.new("ShaderNodeTexNoise"); n.inputs["Scale"].default_value = 30; n.inputs["Detail"].default_value = 2
    L(tc.outputs["Object"], n.inputs["Vector"])
    bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.35
    L(mx.outputs[0], bp.inputs["Height"])
    bp2 = nt.nodes.new("ShaderNodeBump"); bp2.inputs["Strength"].default_value = 0.2
    L(n.outputs["Fac"], bp2.inputs["Height"]); L(bp.outputs["Normal"], bp2.inputs["Normal"])
    L(bp2.outputs["Normal"], b.inputs["Normal"])
    return m


def concrete(col="5A5B60", wet=0.0, scale=1.0):
    """Weathered cast concrete: tonal blotches and water stains, darker grime gathering in a
    large-scale pattern, fine aggregate bump, shallow cracks, and (wet>0) glossy damp patches
    that mirror the lights around them."""
    name = f"concrete_{col}_{wet}_{scale}"
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m, nt, b = _nodes(name); L = nt.links.new
    tc = nt.nodes.new("ShaderNodeTexCoord")
    c = kit.rgb(col)
    big = nt.nodes.new("ShaderNodeTexNoise"); big.inputs["Scale"].default_value = 0.35 * scale; big.inputs["Detail"].default_value = 5
    L(tc.outputs["Object"], big.inputs["Vector"])
    ramp = nt.nodes.new("ShaderNodeValToRGB"); e = ramp.color_ramp.elements
    e[0].position = 0.3; e[0].color = [v * 0.55 for v in c[:3]] + [1]
    e[1].position = 0.7; e[1].color = [min(1, v * 1.12) for v in c[:3]] + [1]
    L(big.outputs["Fac"], ramp.inputs["Fac"])
    cr = nt.nodes.new("ShaderNodeTexVoronoi"); cr.feature = "DISTANCE_TO_EDGE"; cr.inputs["Scale"].default_value = 0.55 * scale
    L(tc.outputs["Object"], cr.inputs["Vector"])
    crack = nt.nodes.new("ShaderNodeMapRange"); crack.inputs["From Min"].default_value = 0.0; crack.inputs["From Max"].default_value = 0.012
    crack.inputs["To Min"].default_value = 0.8; crack.inputs["To Max"].default_value = 1.0   # hairline, not crazy paving
    L(cr.outputs["Distance"], crack.inputs["Value"])
    mul = nt.nodes.new("ShaderNodeVectorMath"); mul.operation = "SCALE"
    L(ramp.outputs["Color"], mul.inputs[0]); L(crack.outputs["Result"], mul.inputs["Scale"])
    L(mul.outputs["Vector"], b.inputs["Base Color"])
    if wet:
        pud = nt.nodes.new("ShaderNodeTexNoise"); pud.inputs["Scale"].default_value = 0.5 * scale; pud.inputs["Detail"].default_value = 3
        L(tc.outputs["Object"], pud.inputs["Vector"])
        pm = nt.nodes.new("ShaderNodeMapRange"); pm.inputs["From Min"].default_value = 0.62 - wet * 0.15; pm.inputs["From Max"].default_value = 0.68 - wet * 0.15
        pm.inputs["To Min"].default_value = 0.78; pm.inputs["To Max"].default_value = 0.04
        L(pud.outputs["Fac"], pm.inputs["Value"]); L(pm.outputs["Result"], b.inputs["Roughness"])
    else:
        b.inputs["Roughness"].default_value = 0.82
    ag = nt.nodes.new("ShaderNodeTexNoise"); ag.inputs["Scale"].default_value = 70; ag.inputs["Detail"].default_value = 3
    L(tc.outputs["Object"], ag.inputs["Vector"])
    bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.18
    L(ag.outputs["Fac"], bp.inputs["Height"])
    bp2 = nt.nodes.new("ShaderNodeBump"); bp2.inputs["Strength"].default_value = 0.15; bp2.inputs["Distance"].default_value = 0.01
    L(crack.outputs["Result"], bp2.inputs["Height"]); L(bp.outputs["Normal"], bp2.inputs["Normal"])
    L(bp2.outputs["Normal"], b.inputs["Normal"])
    return m


def ceiling_fan(loc, frames, rpm=0.9):
    """A ceiling fan, turning (keyframed, loops cleanly)."""
    x, y, z = loc
    met = kit.mat("D8D4CC", 0.35, 0.4)
    kit.cyl((x, y, z - 0.25), 0.02, 0.5, met, 8)
    hub = kit.cyl((x, y, z - 0.55), 0.14, 0.16, met, 16, smooth=True)
    blades = [hub]
    for k in range(3):
        a = k * 2 * math.pi / 3
        bl = kit.cube((x + math.cos(a) * 0.6, y + math.sin(a) * 0.6, z - 0.56), (1.0, 0.14, 0.015), met, rz=a)
        blades.append(bl)
    g = kit.group(blades, loc=(0, 0, 0), name="fan")
    for o in blades:   # spin around the fan's own axis
        o.parent = None
    piv = kit.empty((x, y, z - 0.55), "fan_pivot")
    for o in blades:
        o.location -= piv.location; o.parent = piv
    kit.key(piv, "rotation_euler", 1, (0, 0, 0))
    kit.key(piv, "rotation_euler", 31, (0, 0, rpm * 2 * math.pi))
    _linear_cycle_rot(piv)
    return piv


def _linear_cycle_rot(o):
    act = o.animation_data.action
    try:
        curves = list(act.fcurves)
    except AttributeError:
        curves = [fc for layer in act.layers for strip in layer.strips for bag in strip.channelbags for fc in bag.fcurves]
    for fc in curves:
        for kp in fc.keyframe_points:
            kp.interpolation = "LINEAR"
        fc.modifiers.new("CYCLES")


def sofa(loc, w=2.4, col="6E3B3B", rz=0.0):
    x, y, z = loc
    f = fabric(col)
    B.box((x, y, 0.25), (w, 0.9, 0.3), f, rz=rz)
    B.box((x, y + 0.38, 0.6), (w, 0.2, 0.75), f, rz=rz)
    for s in (-1, 1):
        B.box((x + s * (w / 2 - 0.1), y, 0.45), (0.2, 0.9, 0.5), f, rz=rz)
    for k in range(3):   # seat and back cushions
        cx = x - w / 3 + k * w / 3
        B.box((cx, y - 0.05, 0.45), (w / 3 - 0.06, 0.75, 0.14), f, rz=rz)
        B.box((cx, y + 0.24, 0.75), (w / 3 - 0.1, 0.16, 0.45), f, rz=rz)
    B.box((x - w / 3, y + 0.1, 0.62), (0.42, 0.14, 0.38), fabric("D9A441"), rot=(0.2, 0, rz + 0.2))  # throw cushion
    for s in (-1, 1):
        for t in (-1, 1):
            B.box((x + s * (w / 2 - 0.12), y + t * 0.35, 0.05), (0.06, 0.06, 0.1), wood("3A2416"))


def chai_table(loc):
    """Low wooden table with two steel tumblers of chai, a folded newspaper and a phone."""
    x, y, z = loc
    w = wood("5A3A22")
    B.box((x, y, 0.42), (1.1, 0.6, 0.05), w)
    for s in (-1, 1):
        for t in (-1, 1):
            B.box((x + s * 0.48, y + t * 0.24, 0.2), (0.05, 0.05, 0.4), w)
    steel = kit.mat("C9CDD2", 0.18, 1.0)
    for dx in (-0.25, -0.05):
        B.cyl((x + dx, y - 0.05, 0.5), 0.04, 0.11, steel, 16)
        B.cyl((x + dx, y - 0.05, 0.552), 0.036, 0.006, kit.mat("B07A44", 0.2), 16)   # chai
    B.box((x + 0.25, y + 0.05, 0.455), (0.4, 0.3, 0.012), kit.mat("E6E0D2", 0.9), rz=0.2)   # newspaper (blank)
    B.box((x + 0.05, y + 0.15, 0.452), (0.08, 0.16, 0.008), kit.mat("111214", 0.15), rz=-0.4)  # phone


def dining_edge(loc, w=1.6, d=0.9, rz=0.0):
    """Near-camera foreground: the corner of a dining table with a steel thali, a tumbler of water,
    a jug and a pickle jar. Put it close to the lens and out of focus to give real depth."""
    x, y, z = loc
    w_ = wood("4A2E1A", 0.35)
    B.box((x, y, 0.76), (w, d, 0.04), w_, rz=rz)
    B.box((x, y, 0.765), (w * 0.96, d * 0.96, 0.042), kit.mat("D8CFC0", 0.6), rz=rz)   # oilcloth cover
    steel = kit.mat("C9CDD2", 0.15, 1.0)
    B.cyl((x - 0.15, y - 0.1, 0.795), 0.17, 0.02, steel, 32, r2=0.19)                    # thali
    for k, (dx, dy) in enumerate(((-0.22, -0.13), (-0.1, -0.05), (-0.18, -0.02))):
        B.cyl((x - 0.15 + dx * 0.5, y - 0.1 + dy, 0.81), 0.045, 0.03, steel, 16)         # katoris
    B.cyl((x + 0.25, y - 0.2, 0.85), 0.038, 0.13, steel, 16, r2=0.044)                   # tumbler
    B.cyl((x + 0.45, y + 0.05, 0.9), 0.07, 0.24, steel, 20, r2=0.05)                     # jug
    B.cyl((x + 0.1, y + 0.2, 0.84), 0.05, 0.11, kit.mat("E8E2D4", 0.08, 0, coat=1), 16)   # pickle jar
    B.cyl((x + 0.1, y + 0.2, 0.9), 0.052, 0.02, kit.mat("B5523B", 0.4), 16)


def tv_unit(loc, w=2.0):
    x, y, z = loc
    wd = wood("4A2E1C")
    B.box((x, y, 0.3), (w, 0.45, 0.6), wd)
    for k in range(3):
        B.box((x - w / 3 + k * w / 3, y - 0.23, 0.3), (w / 3 - 0.04, 0.01, 0.5), wood("5C3A24"))
        B.box((x - w / 3 + k * w / 3, y - 0.245, 0.42), (0.12, 0.02, 0.02), kit.mat("C9B27A", 0.3, 1.0))
    B.box((x, y + 0.05, 1.05), (1.4, 0.06, 0.8), kit.mat("0A0B0D", 0.08))   # TV (off, reflects the room)
    B.box((x, y + 0.08, 1.05), (1.44, 0.04, 0.84), kit.mat("1A1B1E", 0.4))
    for k in range(4):   # bits on top: a photo frame, a small idol-like ornament shape, a remote
        B.box((x + 0.75 + k * 0.08, y, 0.64 + k * 0.02), (0.06, 0.12, 0.08 + k * 0.04), kit.mat(random.choice(["8A6A3A", "B9A37A", "3B5E7A"]), 0.5))


def almirah(loc):
    """A steel almirah (cupboard) with handle and a slight dent sheen."""
    x, y, z = loc
    m = kit.mat("6F7F86", 0.35, 0.7, bump=0.1, scale=6)
    B.box((x, y, 0.95), (0.9, 0.55, 1.9), m)
    B.box((x, y - 0.28, 0.95), (0.01, 0.01, 1.7), kit.mat("3A4246", 0.4, 0.8))
    B.box((x + 0.05, y - 0.29, 1.0), (0.03, 0.03, 0.18), kit.mat("C8CDD2", 0.2, 1.0))


def breeze(o, strength=0.05, speed=0.25, weight=None):
    """Moving air (a ceiling fan, an open window, wind in a lane) through a mesh: a slow cloud
    texture rolls past and pushes its vertices, scaled per vertex by weight(co) (0 = pinned,
    1 = free; default: everything). Keyframed linearly, so every machine renders the same frame."""
    if weight is not None:
        vg = o.vertex_groups.new(name="sway")
        for v in o.data.vertices:
            w = max(0.0, min(1.0, weight(o.matrix_world @ v.co)))
            if w > 0:
                vg.add([v.index], w, "REPLACE")
    tex = bpy.data.textures.new("breeze", "CLOUDS"); tex.noise_scale = 1.2; tex.noise_depth = 1
    drift = kit.empty(tuple(o.location), "breeze_drift")
    frames = bpy.context.scene.frame_end
    for axis, k in (("X", 0.6), ("Y", 1.0)):
        md = o.modifiers.new("breeze" + axis, "DISPLACE"); md.texture = tex; md.direction = axis
        md.strength = strength * k; md.mid_level = 0.5
        md.texture_coords = "OBJECT"; md.texture_coords_object = drift
        if weight is not None:
            md.vertex_group = vg.name
    try:
        o.cycles.use_deform_motion = False   # slow air needs no deformation blur (keeps the render cost down)
    except AttributeError:
        pass
    x, y, z = o.location
    drift.location = (x, y, z); drift.keyframe_insert("location", frame=1)
    drift.location = (x + frames / 30 * speed, y + frames / 30 * speed * 0.4, z - frames / 30 * speed * 0.7)
    drift.keyframe_insert("location", frame=frames)
    act = drift.animation_data.action
    try:
        curves = list(act.fcurves)
    except AttributeError:
        curves = [fc for layer in act.layers for strip in layer.strips for bag in strip.channelbags for fc in bag.fcurves]
    for fc in curves:
        for kp in fc.keyframe_points:
            kp.interpolation = "LINEAR"
    return drift


def curtain(x0, x1, y, top, bottom, col="B5523B", pleats=None, depth=0.07, air=0.05, name="curtain"):
    """A real hanging curtain: one cloth sheet with soft pleats, gathered tight at the rod and
    falling looser to a slightly uneven hem, swaying in the room's air (air=0 keeps it still).
    x0..x1 is its width along X at depth y; it hangs from top to bottom (z)."""
    W, Hh = abs(x1 - x0), top - bottom
    pleats = pleats or max(3, round(W / 0.14))
    nx, nz = pleats * 8, 22
    bm = bmesh.new(); rows = []
    for j in range(nz + 1):
        t = j / nz                                  # 0 at the rod, 1 at the hem
        z = top - t * Hh
        row = []
        for i in range(nx + 1):
            u = i / nx
            amp = depth * (0.75 + 0.45 * t)          # folds open up towards the hem
            yy = y + amp * math.sin(u * pleats * 2 * math.pi) + 0.012 * math.sin(u * 37.0 + t * 3.0)
            zz = z + (0.03 * math.sin(u * pleats * 2 * math.pi + 1.3) - 0.02 if j == nz else 0.0)
            row.append(bm.verts.new((x0 + (x1 - x0) * u, yy, zz)))
        rows.append(row)
    for j in range(nz):
        for i in range(nx):
            f = bm.faces.new((rows[j][i], rows[j][i + 1], rows[j + 1][i + 1], rows[j + 1][i])); f.smooth = True
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
    me.materials.append(fabric(col))
    sol = o.modifiers.new("thick", "SOLIDIFY"); sol.thickness = 0.008
    if air:
        breeze(o, strength=air, speed=0.3, weight=lambda co: max(0.0, (top - co.z) / Hh) ** 1.6)
    return o


def plant(loc, s=1.0, air=0.0):
    """A money plant in a clay pot. air>0: its leaves stir in moving air (a fan, a breeze)."""
    x, y, z = loc
    B.cyl((x, y, z + 0.15 * s), 0.16 * s, 0.3 * s, kit.mat("A0522D", 0.8, bump=0.4, scale=20), 16, r2=0.12 * s)
    lm = kit.mat("3F7F3A", 0.5)
    LB = Batch() if air else B
    for k in range(18):
        a = random.uniform(0, 2 * math.pi); r = random.uniform(0.05, 0.3) * s; h = random.uniform(0.3, 0.9) * s
        LB.ball((x + math.cos(a) * r, y + math.sin(a) * r, z + h), 0.07 * s, lm, 1, squash=(1.0, 0.4, 0.8))
    if air:
        for o in LB.flush("plant_leaves"):
            breeze(o, strength=air, speed=0.35, weight=lambda co: max(0.0, (co.z - z - 0.25 * s) / (0.7 * s)))


def rug(loc, w=2.2, d=1.6):
    """A patterned dhurrie rug: stripes in two tones with a border."""
    x, y, z = loc
    B.box((x, y, 0.006), (w, d, 0.012), fabric("8E2F2F"))
    for k in range(7):
        B.box((x - w / 2 + 0.2 + k * (w - 0.4) / 6, y, 0.013), (0.06, d - 0.3, 0.003), fabric("D9A441"))
    B.box((x, y - d / 2 + 0.08, 0.013), (w - 0.1, 0.06, 0.003), fabric("1F3A5A"))
    B.box((x, y + d / 2 - 0.08, 0.013), (w - 0.1, 0.06, 0.003), fabric("1F3A5A"))


def floor_lamp(loc, col="FFC98A", power=120):
    """A floor lamp with a fabric shade and a warm pool of light (a real light)."""
    x, y, z = loc
    B.cyl((x, y, 0.02), 0.16, 0.04, kit.mat("2A2A2A", 0.4, 0.6), 16)
    B.cyl((x, y, 0.8), 0.015, 1.55, kit.mat("2A2A2A", 0.4, 0.6), 8)
    B.cyl((x, y, 1.62), 0.22, 0.3, kit.mat("F2E2C4", 0.9, emit=1.2), 16, r2=0.15)
    l = bpy.data.lights.new("lamp", "POINT"); l.energy = power; l.color = kit.rgb(col)[:3]; l.shadow_soft_size = 0.15
    o = bpy.data.objects.new("lamp", l); bpy.context.scene.collection.objects.link(o); o.location = (x, y, 1.6)


def chair(loc, rz=0.0, col="5A3A22"):
    x, y, z = loc
    w = wood(col)
    R = Matrix.Rotation(rz, 3, "Z"); O = Vector(loc)
    P = lambda a, b, c: tuple(O + R @ Vector((a, b, c)))
    B.box(P(0, 0, 0.45), (0.45, 0.45, 0.04), w, rz=rz)
    B.box(P(0, 0.2, 0.75), (0.45, 0.04, 0.55), w, rz=rz)
    for a in (-0.2, 0.2):
        for b2 in (-0.2, 0.2):
            B.box(P(a, b2, 0.22), (0.04, 0.04, 0.45), w, rz=rz)


def room(frames=600, width=6.6, depth=6.0, height=3.1, wall="E5D3B5", floor=None, window=True, dusk=True, clutter=1.0, tube=True, lamp_power=160):
    """A real Indian apartment living room in the evening: plastered walls with stains and a
    skirting line, glossy tiled floor, a barred window with curtains onto a dusk city, a ceiling
    fan turning, a tube light, a sofa, a chai table, a TV unit, a steel almirah, a money plant,
    a blank wall calendar and clock, switchboards and wires. The hero stands at about (0, 1.4)."""
    W, D, H = width, depth, height
    wm = plaster(wall)
    kit.cube((0, D, H / 2), (W, 0.2, H), wm)                              # back wall
    for s in (-1, 1):
        kit.cube((s * W / 2, D / 2 - 2, H / 2), (0.2, D + 4, H), plaster(wall, stain=0.5))
    kit.plane((0, D / 2 - 2, 0), (W, D + 4), floor or tiles())
    kit.plane((0, D / 2 - 2, H), (W, D + 4), plaster("F2EADB"), rot=(math.pi, 0, 0))
    for x0, y0, sx, sy in ((0, D - 0.11, W, 0.03), (-W / 2 + 0.11, D / 2 - 2, 0.03, D + 4), (W / 2 - 0.11, D / 2 - 2, 0.03, D + 4)):
        B.box((x0, y0, 0.06), (sx, sy, 0.12), kit.mat("8C8478", 0.4))      # skirting
    if window:
        wx = -0.6
        sky = kit.glow("E8946A" if dusk else "CFE6FF", 1.1 if dusk else 3.0)
        kit.plane((wx, D + 3, 1.7), (3.4, 2.4), sky, rot=(math.pi / 2, 0, 0))
        for k in range(26):   # far lit windows of other buildings
            B.box((wx + random.uniform(-1.6, 1.6), D + 2.8, random.uniform(0.9, 2.2)), (0.08, 0.01, 0.1), kit.glow("FFD08A", 3))
        kit.cube((wx, D + 2.9, 1.0), (3.4, 0.1, 1.2), kit.mat("3A3440", 0.9))   # silhouetted buildings
        frame = kit.mat("F4F1EA", 0.5)
        B.box((wx, D, 1.65), (2.0, 0.3, 0.08), frame); B.box((wx, D, 2.55), (2.0, 0.3, 0.08), frame)
        B.box((wx - 1.0, D, 2.1), (0.08, 0.3, 1.0), frame); B.box((wx + 1.0, D, 2.1), (0.08, 0.3, 1.0), frame)
        bpy_hole = kit.cube((wx, D, 2.1), (1.92, 0.22, 0.86), kit.mat("000000", 1.0))
        bpy_hole.hide_render = True
        for k in range(9):   # grill bars
            B.box((wx - 0.88 + k * 0.22, D - 0.06, 2.1), (0.02, 0.02, 0.86), kit.mat("2B2B2E", 0.4, 0.7))
        B.box((wx, D - 0.06, 2.1), (1.9, 0.02, 0.02), kit.mat("2B2B2E", 0.4, 0.7))
        for s in (-1, 1):   # pleated cotton curtains, stirring in the fan's air
            curtain(wx + s * 1.05, wx + s * 1.6, D - 0.2, 3.0, 0.15, "B5523B", air=0.045 if frames > 1 else 0)
        kit.area("window_light", (wx, D - 0.4, 2.1), (0.5, 0, 0.5), 220 if dusk else 600, "F5B98A" if dusk else "DDEBFF", 1.8)
    # cut a real opening in the back wall for the window
    if window:
        wallo = [o for o in bpy.data.objects if o.type == "MESH" and abs(o.location.y - D) < 0.01 and o.dimensions.x > W - 0.1]
        if wallo:
            md = wallo[0].modifiers.new("win", "BOOLEAN"); md.object = bpy_hole; md.operation = "DIFFERENCE"; md.solver = "EXACT"
    sofa((-W / 2 + 0.6, 3.4, 0), col="6E3B3B", rz=-math.pi / 2)
    rug((-1.3, 3.2, 0))
    chai_table((-1.5, 3.2, 0))
    tv_unit((2.0, D - 0.35, 0), w=1.8)
    almirah((W / 2 - 0.55, 2.2, 0))
    plant((1.0, D - 0.4, 0), air=0.02)
    floor_lamp((-W / 2 + 0.5, D - 0.6, 0), power=lamp_power)
    chair((W / 2 - 0.9, 4.0, 0), rz=2.6)
    for k in range(int(4 * clutter)):   # slippers and a bag by the wall: lived-in
        B.box((W / 2 - 0.4, 0.4 + k * 0.28, 0.03), (0.26, 0.1, 0.05), kit.mat(random.choice(["2E5A88", "1A1A1A", "8A3B2E"]), 0.7), rz=random.uniform(-0.3, 0.3))
    B.box((-W / 2 + 0.5, 1.4, 0.22), (0.3, 0.42, 0.44), fabric("2F4F6F"), rz=0.3)
    # tube light, switchboard, wall calendar (blank), wall clock (no numbers), frames
    B.box((1.6, D - 0.12, 2.65), (1.2, 0.05, 0.05), kit.glow("F4FBFF", 6))
    B.box((1.6, D - 0.1, 2.65), (1.26, 0.04, 0.1), kit.mat("EDEDED", 0.5))
    if tube:
        kit.area("tube", (1.6, D - 0.3, 2.6), (1.0, 1.5, 0.8), 90, "DDEBFF", 1.2)
    B.box((1.4, D - 0.1, 1.2), (0.3, 0.03, 0.2), kit.mat("F2F0EA", 0.4))
    B.box((-0.1, D - 0.1, 1.8), (0.42, 0.02, 0.58), kit.mat("F5F1E6", 0.8))
    B.box((-0.1, D - 0.11, 2.02), (0.42, 0.02, 0.14), kit.mat("B5523B", 0.7))
    B.cyl((2.9, D - 0.1, 2.2), 0.18, 0.04, kit.mat("F5F1E6", 0.4), 24, rot=(math.pi / 2, 0, 0))
    B.box((2.9, D - 0.13, 2.25), (0.015, 0.01, 0.12), kit.mat("111111", 0.5))
    B.box((2.95, D - 0.13, 2.2), (0.1, 0.01, 0.015), kit.mat("111111", 0.5))
    for k in range(int(3 * clutter)):
        fx = random.uniform(-W / 2 + 0.6, -1.8)
        B.box((fx, D - 0.1, random.uniform(2.0, 2.5)), (0.4, 0.03, 0.3), kit.mat(random.choice(["3B2A1E", "C9B27A"]), 0.5))
    B.flush("room")
    ceiling_fan((0.2, 2.8, H), frames)
