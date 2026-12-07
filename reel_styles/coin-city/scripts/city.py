"""Dense night city sets for Coin City. Each set builds the world around a clear stage near the
origin (x -3..3, y -2..3) where the hero and props stand, and returns a dict of useful points.

  street(...)   street level: a wet neon avenue running away from the camera, towers on both sides
  rooftop(...)  on a roof ledge high above a sea of lit towers and light-trail streets
Both share the facade shader, neon, billboards, street lights and traffic.
"""
import bpy, math, random
from mathutils import Vector
import kit

# ---------- materials ----------
def facade(name, wall, lit=0.45, win_w=1.8, floor_h=3.4, warm=0.6):
    """Night office/apartment facade: a window grid, each window randomly dark, warm or cool, with
    a glossy glass layer that reflects the street (path traced). Windows don't light the scene."""
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; n = nt.nodes; L = nt.links; bsdf = n["Principled BSDF"]
    tc = n.new("ShaderNodeTexCoord"); sp = n.new("ShaderNodeSeparateXYZ"); L.new(tc.outputs["Object"], sp.inputs[0])
    add = n.new("ShaderNodeMath"); add.operation = "ADD"; L.new(sp.outputs["X"], add.inputs[0]); L.new(sp.outputs["Y"], add.inputs[1])
    cb = n.new("ShaderNodeCombineXYZ"); L.new(add.outputs[0], cb.inputs["X"]); L.new(sp.outputs["Z"], cb.inputs["Y"])
    br = n.new("ShaderNodeTexBrick"); br.offset = 0; br.squash = 1
    br.inputs["Scale"].default_value = 1; br.inputs["Brick Width"].default_value = win_w; br.inputs["Row Height"].default_value = floor_h
    br.inputs["Mortar Size"].default_value = 0.75; br.inputs["Mortar Smooth"].default_value = 0.04
    br.inputs["Color1"].default_value = (1, 1, 1, 1); br.inputs["Color2"].default_value = (0, 0, 0, 1)
    L.new(cb.outputs[0], br.inputs["Vector"])
    ramp = n.new("ShaderNodeValToRGB"); ramp.color_ramp.interpolation = "CONSTANT"
    es = ramp.color_ramp.elements; es[0].position = 0; es[0].color = (0, 0, 0, 1)
    es[1].position = 1 - lit * 0.5; es[1].color = kit.rgb("FFCF8A")
    e2 = es.new(1 - lit * (0.5 - 0.5 * warm * 0.5)); e2.color = kit.rgb("DFE8FF")
    e3 = es.new(1 - lit * 0.12); e3.color = kit.rgb("FFB060")
    L.new(br.outputs["Color"], ramp.inputs[0])
    em = n.new("ShaderNodeEmission"); em.inputs["Strength"].default_value = 1.6; L.new(ramp.outputs["Color"], em.inputs["Color"])
    glass = n.new("ShaderNodeBsdfGlossy"); glass.inputs["Roughness"].default_value = 0.05; glass.inputs["Color"].default_value = kit.rgb("2A3A50")
    win = n.new("ShaderNodeAddShader"); L.new(em.outputs[0], win.inputs[0]); L.new(glass.outputs[0], win.inputs[1])
    bsdf.inputs["Base Color"].default_value = kit.rgb(wall); bsdf.inputs["Roughness"].default_value = 0.72
    grit = n.new("ShaderNodeTexNoise"); grit.inputs["Scale"].default_value = 35; grit.inputs["Detail"].default_value = 8
    gb = n.new("ShaderNodeBump"); gb.inputs["Strength"].default_value = 0.2
    L.new(grit.outputs["Fac"], gb.inputs["Height"]); L.new(gb.outputs["Normal"], bsdf.inputs["Normal"])
    mix = n.new("ShaderNodeMixShader"); L.new(br.outputs["Fac"], mix.inputs["Fac"])
    L.new(win.outputs[0], mix.inputs[1]); L.new(bsdf.outputs[0], mix.inputs[2])
    L.new(mix.outputs[0], n["Material Output"].inputs["Surface"])
    kit.no_light_sampling(m)
    return m

FACADES = [("3A3633", 0.45, 1.8, 3.4), ("5B4A3E", 0.4, 1.4, 3.2), ("2B3038", 0.55, 2.6, 3.6),
           ("6A6560", 0.38, 1.6, 3.3), ("1F242B", 0.6, 3.2, 3.8), ("4A3C36", 0.42, 1.5, 3.0),
           ("2E3B46", 0.65, 1.2, 3.1), ("55504A", 0.35, 2.2, 3.5)]

def facades():
    return [facade(f"fac{i}", *f) for i, f in enumerate(FACADES)]

def wet_road(size=(30, 600), loc=(0, 250, 0)):
    """Asphalt with puddles: mirror-like patches that reflect every neon and headlight (path traced)."""
    m = bpy.data.materials.new("asphalt"); m.use_nodes = True; nt = m.node_tree; n = nt.nodes; L = nt.links
    b = n["Principled BSDF"]; tc = n.new("ShaderNodeTexCoord")
    grain = n.new("ShaderNodeTexNoise"); grain.inputs["Scale"].default_value = 140; grain.inputs["Detail"].default_value = 8
    L.new(tc.outputs["Object"], grain.inputs["Vector"])
    pud = n.new("ShaderNodeTexNoise"); pud.inputs["Scale"].default_value = 0.35; pud.inputs["Detail"].default_value = 4
    L.new(tc.outputs["Object"], pud.inputs["Vector"])
    pm = n.new("ShaderNodeMapRange"); pm.inputs["From Min"].default_value = 0.47; pm.inputs["From Max"].default_value = 0.56
    L.new(pud.outputs["Fac"], pm.inputs["Value"])
    rough = n.new("ShaderNodeMapRange"); rough.inputs["To Min"].default_value = 0.015; rough.inputs["To Max"].default_value = 0.42
    L.new(pm.outputs["Result"], rough.inputs["Value"]); L.new(rough.outputs["Result"], b.inputs["Roughness"])
    col = n.new("ShaderNodeValToRGB"); col.color_ramp.elements[0].color = kit.rgb("07080A"); col.color_ramp.elements[1].color = kit.rgb("1C1D21")
    L.new(grain.outputs["Fac"], col.inputs[0]); L.new(col.outputs["Color"], b.inputs["Base Color"])
    bs = n.new("ShaderNodeMath"); bs.operation = "MULTIPLY"; bs.inputs[1].default_value = 0.3; L.new(pm.outputs["Result"], bs.inputs[0])
    bump = n.new("ShaderNodeBump"); L.new(bs.outputs[0], bump.inputs["Strength"])
    L.new(grain.outputs["Fac"], bump.inputs["Height"]); L.new(bump.outputs["Normal"], b.inputs["Normal"])
    return kit.plane(loc, size, m)

# ---------- pieces ----------
NEON = ["neon_pink", "neon_cyan", "neon_violet", "amber", "neon_lime", "coral"]

def building(x, y, w, d, h, facs, side=1, detail=True):
    """A tower: main block, optional setback upper block, cornice, rooftop kit. side=+1/-1 is the
    street side it faces (x direction)."""
    roof = kit.mat("16171A", 0.8)
    b = kit.cube((x, y, h / 2), (w, d, h), random.choice(facs))
    kit.cube((x, y, h + 0.35), (w + 0.5, d + 0.5, 0.7), roof)
    top = h
    if detail and h > 30 and random.random() < 0.55:
        h2 = random.uniform(8, 30); w2, d2 = w * random.uniform(0.55, 0.8), d * random.uniform(0.55, 0.8)
        kit.cube((x, y, h + h2 / 2), (w2, d2, h2), random.choice(facs))
        kit.cube((x, y, h + h2 + 0.3), (w2 + 0.4, d2 + 0.4, 0.6), roof)
        top = h + h2
    if detail and random.random() < 0.5:   # antenna with a red warning light
        kit.cyl((x, y, top + 4), 0.12, 8, roof, 8)
        kit.ball((x, y, top + 8.2), 0.35, kit.glow("red", 14))
    if detail and random.random() < 0.4:   # lit crown strip
        kit.cube((x - side * (w / 2 + 0.06), y, top - 1.2), (0.1, d * 0.9, 0.35), kit.glow(random.choice(["warm", "cool", "neon_cyan"]), 5))
    return b

def billboard(x, y, z, w, h, side, cols=None):
    """A glowing ad panel: a soft colour gradient (no text, logos or brands)."""
    cols = cols or random.sample(NEON + ["warm", "cool"], 2)
    m = bpy.data.materials.new("bill"); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    tc = nt.nodes.new("ShaderNodeTexCoord"); grad = nt.nodes.new("ShaderNodeTexGradient")
    nt.links.new(tc.outputs["Generated"], grad.inputs["Vector"])
    ramp = nt.nodes.new("ShaderNodeValToRGB"); ramp.color_ramp.elements[0].color = kit.rgb(cols[0]); ramp.color_ramp.elements[1].color = kit.rgb(cols[1])
    nt.links.new(grad.outputs["Fac"], ramp.inputs[0])
    em = nt.nodes.new("ShaderNodeEmission"); em.inputs["Strength"].default_value = 3.5
    nt.links.new(ramp.outputs["Color"], em.inputs["Color"])
    out = nt.nodes.new("ShaderNodeOutputMaterial"); nt.links.new(em.outputs[0], out.inputs["Surface"])
    kit.no_light_sampling(m)
    p = kit.plane((x, y, z), (h, w), m, rot=(0, math.radians(90) * side, 0))
    kit.cube((x + side * 0.15, y, z), (0.25, w + 0.4, h + 0.4), kit.mat("0E0F12", 0.5, 0.6))
    return p

def neon_sign(x, y, z, side):
    c = random.choice(NEON)
    if random.random() < 0.45:   # vertical blade sign
        kit.cube((x - side * 0.6, y, z), (1.0, 0.18, random.uniform(3, 6)), kit.glow(c, 10))
    else:                        # horizontal strip, sometimes two lines
        w = random.uniform(3, 7)
        kit.cube((x - side * 0.1, y, z), (0.15, w, 0.45), kit.glow(c, 12))
        if random.random() < 0.5:
            kit.cube((x - side * 0.1, y, z - 0.9), (0.15, w * 0.7, 0.3), kit.glow(random.choice(NEON), 10))

def street_lights(xs, ys, real=4):
    """Lamp posts along both kerbs. The `real` nearest pairs are actual spot lights; the rest only glow."""
    pole = kit.mat("2A2D33", 0.35, 0.8)
    for i, ly in enumerate(ys):
        for sx in (-1, 1):
            px = sx * xs
            kit.cyl((px, ly, 4.5), 0.12, 9, pole, 10)
            kit.cube((px - sx * 1.2, ly, 9), (2.6, 0.15, 0.15), pole)
            kit.cube((px - sx * 2.3, ly, 8.85), (1.0, 0.45, 0.18), kit.glow("FFD9A0", 30))
            if i < real:
                l = bpy.data.lights.new("lamp", "SPOT"); l.energy = 2200; l.color = (1, 0.76, 0.45)
                l.spot_size = math.radians(110); l.spot_blend = 0.6; l.shadow_soft_size = 0.4
                o = bpy.data.objects.new("lamp", l); bpy.context.scene.collection.objects.link(o)
                o.location = (px - sx * 2.3, ly, 8.6)

def traffic(lanes, y_range, n, frames, speed=(7, 11)):
    """Cars with headlights / tail lights moving along the street (keyframed, linear)."""
    body = kit.mat("1A1C22", 0.15, 0.7, coat=1.0)
    head, tail = kit.glow("EAF2FF", 50), kit.glow("red", 25)
    for i in range(n):
        x, toward = random.choice(lanes)
        car = kit.empty((0, 0, 0), "car")
        parts = [kit.cube((0, 0, 0.75), (1.9, 4.4, 0.9), body, bev=0.2), kit.cube((0, 0.3, 1.45), (1.7, 2.2, 0.6), body, bev=0.2)]
        for lx in (-0.7, 0.7):
            parts.append(kit.ball((lx, -2.2 if toward else 2.2, 0.8), 0.17, head if toward else tail))
            parts.append(kit.ball((lx, 2.2 if toward else -2.2, 0.8), 0.13, tail if toward else head))
        for p in parts:
            p.parent = car
        y0 = random.uniform(*y_range); v = (-1 if toward else 1) * random.uniform(*speed)
        for f in (1, frames):
            kit.key(car, "location", f, (x, y0 + v * (f - 1) / 30, 0))
        if car.animation_data and car.animation_data.action:
            _linear(car)

def _linear(o):
    ad = o.animation_data
    try:
        fcs = ad.action.fcurves
    except AttributeError:
        fcs = [fc for layer in ad.action.layers for strip in layer.strips for cb in strip.channelbags for fc in cb.fcurves]
    for fc in fcs:
        for kp in fc.keyframe_points:
            kp.interpolation = "LINEAR"

def crowd(spots, frames, party=True):
    """Simple stylised people (no faces, no brands) standing or dancing at the given (x, y) spots."""
    tops = ["neon_pink", "neon_cyan", "amber", "neon_violet", "mint", "coral", "white"]
    skin = [kit.mat(c, 0.6) for c in ("8D5524", "C68642", "E0AC69", "6B4226")]
    out = []
    for i, (x, y) in enumerate(spots):
        sk = random.choice(skin); top = kit.mat(random.choice(tops), 0.55)
        legs = kit.mat("1B1D24", 0.6)
        h = random.uniform(0.92, 1.08)
        parts = [kit.cyl((0, 0, 0.45 * h), 0.2, 0.9 * h, legs, 12, bev=0.05),
                 kit.cyl((0, 0, 1.2 * h), 0.27, 0.75 * h, top, 14, bev=0.12),
                 kit.ball((0, 0, 1.78 * h), 0.21, sk)]
        for sx in (-1, 1):
            parts.append(kit.cyl((sx * 0.33, 0, 1.25 * h), 0.08, 0.6 * h, top, 8, bev=0.03))
        root = kit.group(parts, (x, y, 0), random.uniform(-0.6, 0.6), "person")
        if party:
            ph = random.uniform(0, 6); amp = random.uniform(0.08, 0.2)
            for f in range(1, frames + 1, 4):
                kit.key(root, "location", f, (x, y, amp * abs(math.sin(f * 0.21 + ph))))
                kit.key(root, "rotation_euler", f, (0, 0.08 * math.sin(f * 0.17 + ph), root.rotation_euler.z))
        out.append(root)
    return out

def skyline(y0, y1, x_span, n, facs, hmin=60, hmax=180):
    for _ in range(n):
        w = random.uniform(12, 30); d = random.uniform(12, 25); h = random.uniform(hmin, hmax)
        x = random.uniform(-x_span, x_span); y = random.uniform(y0, y1)
        building(x, y, w, d, h, facs, side=1 if x < 0 else -1)

# ---------- sets ----------
def street(frames=600, length=260, road_w=7.0, walk_w=4.0, density=1.0, cars=10, people=0):
    """A wet neon avenue straight ahead of the camera, packed with towers (two rows deep each side
    so the city fills every gap), shops, neon, billboards, lamp posts and traffic.
    The stage is the zebra crossing at y 0..3."""
    facs = facades()
    wet_road((2 * road_w + 2 * walk_w + 6, length * 2.4), (0, length * 0.9, 0))
    concrete = kit.mat("4E4F55", 0.4, bump=0.3, scale=6)
    for sx in (-1, 1):
        kit.cube((sx * (road_w + walk_w / 2), length * 0.9, 0.15), (walk_w, length * 2.4, 0.3), concrete, bev=0.04)
    paint = kit.mat("9A9A96", 0.45)
    for i in range(-4, 5):   # zebra crossing on the stage
        kit.plane((i * 1.45, 1.2, 0.004), (0.8, 4.2), paint)
    for k in range(3, 50):   # lane dashes
        kit.plane((0, 6 + k * 6.0, 0.004), (0.14, 3.0), kit.mat("E0A82E", 0.4))
    x0 = road_w + walk_w
    shop_cols = ["C98A4A", "B0A080", "D07A30", "7A90B0", "A05A8A"]
    for sx in (-1, 1):
        y = -14.0
        while y < length:
            w = random.uniform(8, 16) / density; dep = random.uniform(10, 16)
            h = random.uniform(18, 75) * (1 + y / length)
            bx = sx * (x0 + dep / 2)
            building(bx, y + w / 2, dep, w, h, facs, side=sx)
            fx = sx * (x0 - 0.05)
            kit.plane((fx, y + w / 2, 2.0), (3.6, w * 0.8), kit.mat(random.choice(shop_cols), 0.5, emit=random.uniform(0.6, 1.2), sample=False),
                      rot=(0, math.radians(90), 0))
            kit.cube((fx - sx * 0.6, y + w / 2, 4.1), (1.2, w * 0.82, 0.15), kit.mat("16171A", 0.6))
            if random.random() < 0.8:
                neon_sign(fx, y + w / 2, random.uniform(5.5, 10), sx)
            if 25 < y < length * 0.8 and random.random() < 0.25:
                billboard(fx - sx * 0.3, y + w / 2, random.uniform(14, 24), w * 0.7, random.uniform(5, 9), -sx)
            # second row: taller towers behind, filling the sky between the street walls
            if random.random() < 0.8 * density:
                building(sx * (x0 + dep + random.uniform(8, 16)), y + random.uniform(0, w), random.uniform(12, 20),
                         random.uniform(12, 20), h * random.uniform(1.3, 2.2), facs, side=sx, detail=False)
            y += w + random.uniform(0.2, 1.2)
    skyline(length * 0.9, length * 1.3, 90, 22, facs)
    street_lights(road_w + 0.8, [9, 32, 55, 78, 101, 130, 160, 190, 220])
    traffic([(-3.4, True), (3.4, False), (-1.2, True), (1.2, False)], (40, length * 1.2), cars, frames)
    if people:
        spots = [(sx * random.uniform(road_w + 0.8, road_w + walk_w - 0.5), random.uniform(5, 26)) for sx in (-1, 1) for _ in range(people // 2)]
        crowd(spots, frames)
    return dict(stage=(0, 1.2, 0), far=(0, length, 0), kerb_x=road_w)

def rooftop(frames=600, density=1.0, ledge_y=2.5, streams=8):
    """A rooftop stage (concrete, rooftop units, a railing at the far edge) high above a dense
    lit city that spreads to the horizon, with streets of moving light trails below."""
    facs = facades()
    H = 60.0   # roof height: the stage sits at z = 0, the city below at z = -H
    roof = kit.mat("5A5B60", 0.55, bump=0.35, scale=5)
    kit.cube((0, -2, -0.5), (18, 14, 1.0), roof)
    kit.cube((0, -2, -H / 2 - 1), (18, 14, H - 1), facs[0])
    rail = kit.mat("2A2D33", 0.3, 0.9)
    for x in range(-8, 9, 2):
        kit.cyl((x, ledge_y + 2.4, 0.6), 0.05, 1.2, rail, 8)
    kit.cube((0, ledge_y + 2.4, 1.2), (17, 0.08, 0.08), rail)
    kit.cube((0, ledge_y + 2.6, 0.15), (18, 0.4, 0.3), roof)
    unit = kit.mat("8C8F96", 0.4, 0.5)
    for x, y in ((-6, -3), (6.5, -1.5), (-6.8, 1.5)):
        kit.cube((x, y, 0.7), (2.2, 1.6, 1.4), unit, bev=0.05)
        kit.cyl((x, y - 0.81, 0.75), 0.5, 0.05, kit.mat("2A2D33", 0.4, 0.8), 24, (math.pi / 2, 0, 0))
    kit.cyl((7, 2.2, 2.2), 1.3, 3.2, kit.mat("6B4A35", 0.7, bump=0.4), 24)   # water tank
    for x in (-5, 5):
        kit.cube((x, ledge_y + 2.25, 1.6), (0.1, 0.1, 0.1), kit.glow("warm", 8))
    # the city below: a grid of blocks, streets with light trails, towers that get taller farther out
    z0 = -H
    kit.plane((0, 300, z0), (900, 900), kit.mat("0C0D10", 0.6))
    for gx in range(-14, 15):
        for gy in range(1, 26):
            if random.random() > 0.85 * density:
                continue
            x = gx * 22 + random.uniform(-3, 3); y = 16 + gy * 22 + random.uniform(-3, 3)
            dist = math.hypot(x, y)
            # near blocks stay below the roof so the view opens over the city; towers rise farther out
            h = random.uniform(12, H - 12) if dist < 120 else random.uniform(25, H - 5) + (dist - 120) * random.uniform(0.0, 0.3)
            if dist > 160 and random.random() < 0.12:
                h = random.uniform(H + 20, H + 110)
            b = kit.cube((x, y, z0 + h / 2), (random.uniform(11, 17), random.uniform(11, 17), h), random.choice(facs))
            if random.random() < 0.3:
                kit.ball((x, y, z0 + h + 2), 0.5, kit.glow("red", 12))
    for k in range(streams):   # light-trail avenues
        x = (k - streams // 2) * 44 + 11
        kit.cube((x - 0.8, 300, z0 + 0.3), (0.5, 600, 0.12), kit.glow("FFF1D6", 6))
        kit.cube((x + 0.8, 300, z0 + 0.3), (0.5, 600, 0.12), kit.glow("FF3B2F", 5))
    for k in range(6):
        y = 27 + k * 66
        kit.cube((0, y, z0 + 0.3), (600, 0.5, 0.12), kit.glow("FFD9A0", 4))
    for _ in range(8):
        billboard(random.uniform(-150, 150), random.uniform(80, 300), z0 + random.uniform(40, 90), 14, 8, random.choice((-1, 1)))
    return dict(stage=(0, 0, 0), ledge_y=ledge_y)
