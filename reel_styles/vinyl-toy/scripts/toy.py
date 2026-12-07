"""Vinyl Toy Desk pieces: the coin buddy as a collectible vinyl figure on a real desk, shot like a
product photo (softboxes, seamless backdrop, macro depth of field). Units are "toy metres": the
buddy is about 2.5 tall, so a pencil is about 10 long here.
"""
import bpy, math, random
from mathutils import Vector
import kit

PASTEL = ["FF8FB1", "7FD6FF", "FFD36E", "9BE59B", "C3A6FF", "FFB27A"]


def vinyl(col, gloss=0.18):
    """Glossy soft-vinyl plastic: coloured, low roughness, a clear coat."""
    return kit.mat(col, gloss, coat=0.6)


def studio(backdrop="6C86D9", world=0.3, seamless=True):
    """Soft studio world (bright, neutral) and a seamless curved backdrop behind the desk
    (seamless=False: world only, for room())."""
    S = bpy.context.scene
    w = bpy.data.worlds.new("studio"); S.world = w; w.use_nodes = True
    bg = w.node_tree.nodes["Background"]; bg.inputs["Color"].default_value = kit.rgb("F4F1EC"); bg.inputs["Strength"].default_value = world
    if not seamless:
        return
    m = kit.mat(backdrop, 0.85)
    kit.plane((0, 26, 14), (90, 30), m, rot=(math.pi / 2, 0, 0))            # back wall
    bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=6, depth=90, location=(0, 20, 6), rotation=(0, math.pi / 2, 0))
    o = bpy.context.object; o.data.materials.append(m)                      # the curve (only its front shows)
    for p in o.data.polygons:
        p.use_smooth = True


def desk(wood="B07A4A", mat_col="2F6E5A"):
    """A wooden desk top with a cutting mat where the figure stands."""
    kit.cube((0, 8, -0.5), (60, 40, 1.0), globals()["wood"](wood), bev=0.1)
    kit.cube((0, 1.5, 0.03), (11, 8, 0.06), kit.mat(mat_col, 0.55), bev=0.02)
    grid = kit.mat("CFE8DC", 0.6)
    for i in range(-5, 6):
        kit.plane((i * 1.0, 1.5, 0.065), (0.03, 7.6), grid)
    for j in range(-3, 4):
        kit.plane((0, 1.5 + j * 1.0, 0.065), (10.6, 0.03), grid)


def base(loc=(0, 1.2, 0), r=1.5, col="1C1C22"):
    """The round display base a collectible stands on."""
    loc = Vector(loc)
    kit.cyl(loc + Vector((0, 0, 0.2)), r, 0.4, kit.mat(col, 0.12, coat=1.0), 48, bev=0.08, smooth=True)
    return loc + Vector((0, 0, 0.4))


def pencil(loc, rz=0.0, col="FFC93C"):
    loc = Vector(loc)
    root = kit.empty(loc, "pencil")
    parts = [kit.cyl((0, 0, 0), 0.38, 9, kit.mat(col, 0.35), 6, rot=(0, math.pi / 2, 0)),
             kit.cyl((4.9, 0, 0), 0.38, 0.8, kit.mat("C8CDD2", 0.25, 0.9), 16, rot=(0, math.pi / 2, 0)),
             kit.cyl((5.6, 0, 0), 0.38, 0.7, kit.mat("FF8FA3", 0.6), 16, rot=(0, math.pi / 2, 0))]
    bpy.ops.mesh.primitive_cone_add(vertices=12, radius1=0.38, depth=1.3, location=(-5.15, 0, 0), rotation=(0, -math.pi / 2, 0))
    parts.append(kit._finish(bpy.context.object, kit.mat("E8C49A", 0.6)))
    for p in parts:
        p.parent = root
    root.location = loc + Vector((0, 0, 0.38)); root.rotation_euler.z = rz
    return root


def mug(loc, col="FFFFFF", r=2.2, h=4.6):
    loc = Vector(loc)
    kit.cyl(loc + Vector((0, 0, h / 2)), r, h, kit.mat(col, 0.12, coat=0.8), 48, bev=0.1, smooth=True)
    kit.cyl(loc + Vector((0, 0, h - 0.05)), r * 0.88, 0.12, kit.mat("3B2416", 0.1), 48)
    bpy.ops.mesh.primitive_torus_add(major_radius=1.1, minor_radius=0.25, location=loc + Vector((r + 0.5, 0, h / 2)),
                                     rotation=(math.pi / 2, 0, 0))
    kit._finish(bpy.context.object, kit.mat(col, 0.12, coat=0.8), smooth=True)


def blocks(n=6, area=((-6, 6), (3, 9)), size=(0.9, 1.6)):
    """Glossy toy blocks scattered behind the hero, some stacked."""
    out = []
    for i in range(n):
        s = random.uniform(*size)
        x, y = random.uniform(*area[0]), random.uniform(*area[1])
        z = s / 2
        b = kit.cube((x, y, z), (s, s, s), vinyl(random.choice(PASTEL)), bev=s * 0.18, rz=random.uniform(0, 1.5))
        out.append(b)
        if random.random() < 0.4:
            kit.cube((x, y, s + s * 0.4), (s * 0.8,) * 3, vinyl(random.choice(PASTEL)), bev=s * 0.15, rz=random.uniform(0, 1.5))
    return out


def sticky(loc, rz=0.0, col="FFE66D"):
    kit.cube(Vector(loc) + Vector((0, 0, 0.04)), (2.6, 2.6, 0.06), kit.mat(col, 0.8), rz=rz)


def toy_car(loc, rz=0.0, col="FF6B6B"):
    loc = Vector(loc)
    root = kit.empty(loc, "toycar")
    parts = [kit.cube((0, 0, 0.9), (2.2, 4.0, 1.0), vinyl(col), bev=0.4), kit.cube((0, -0.2, 1.7), (1.8, 2.0, 0.8), vinyl(col), bev=0.35)]
    for wx in (-1.05, 1.05):
        for wy in (-1.3, 1.3):
            parts.append(kit.cyl((wx, wy, 0.5), 0.5, 0.4, kit.mat("1E1E22", 0.5), 20, rot=(0, math.pi / 2, 0), bev=0.1, smooth=True))
    for p in parts:
        p.parent = root
    root.rotation_euler.z = rz
    return root


def lights(hero=(0, 1.2, 2.0), power=1.0):
    """Product-shot lighting: big soft key, a softbox from above, a rim, gentle fill."""
    h = Vector(hero)
    kit.area("key", h + Vector((-6, -7, 6)), h, 2000 * power, "FFF4E8", 6)
    kit.area("top", h + Vector((0, 1, 10)), h, 700 * power, "FFFFFF", 8)
    kit.area("rim", h + Vector((5, 6, 4)), h, 2200 * power, "FFE0F0", 3)
    kit.area("fill", h + Vector((5, -8, 1)), h, 220 * power, "FFE9F0", 6)


def figure(b, gloss=0.22):
    """Make a Buddy read as a soft-vinyl collectible: a light clear coat on its body parts (the
    painted face and the gold stay as they are)."""
    for o in b.g.children_recursive:
        if o.type != "MESH" or o in b.faces.values():
            continue
        for m in o.data.materials:
            if m and m.use_nodes and "Principled BSDF" in m.node_tree.nodes:
                bsdf = m.node_tree.nodes["Principled BSDF"]
                bsdf.inputs["Coat Weight"].default_value = 0.5
                bsdf.inputs["Coat Roughness"].default_value = gloss


# ---------------------------------------------------------------- extra detail

def wood(col="B07A4A", ring=6.0):
    """Real wood: long grain (stretched wave rings), colour streaks, a satin finish with fine bump."""
    name = f"wood_{col}_{ring}"
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes["Principled BSDF"]; L = nt.links.new
    tc = nt.nodes.new("ShaderNodeTexCoord"); mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (0.08, 1.0, 1.0)            # grain runs along x
    L(tc.outputs["Object"], mp.inputs["Vector"])
    wv = nt.nodes.new("ShaderNodeTexWave"); wv.wave_type = "RINGS"; wv.inputs["Scale"].default_value = ring
    wv.inputs["Distortion"].default_value = 6; wv.inputs["Detail"].default_value = 3
    L(mp.outputs["Vector"], wv.inputs["Vector"])
    c = kit.rgb(col)
    ramp = nt.nodes.new("ShaderNodeValToRGB"); e = ramp.color_ramp.elements
    e[0].color = [v * 0.55 for v in c[:3]] + [1]; e[1].color = c
    L(wv.outputs["Fac"], ramp.inputs["Fac"]); L(ramp.outputs["Color"], b.inputs["Base Color"])
    rr = nt.nodes.new("ShaderNodeMapRange"); rr.inputs["To Min"].default_value = 0.28; rr.inputs["To Max"].default_value = 0.45
    L(wv.outputs["Fac"], rr.inputs["Value"]); L(rr.outputs["Result"], b.inputs["Roughness"])
    bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.12
    L(wv.outputs["Fac"], bp.inputs["Height"]); L(bp.outputs["Normal"], b.inputs["Normal"])
    return m


def room(wall="6C86D9", shelf=True, window=True, fairy=True):
    """A real room behind the desk, melted by depth of field: a wall, a shelf of books and toys,
    a window with soft daylight, and a string of warm fairy lights for round bokeh.
    Replaces the plain seamless backdrop (call instead of the backdrop part of studio())."""
    wm = kit.mat(wall, 0.85, bump=0.08, scale=6)
    kit.plane((0, 30, 16), (120, 40), wm, rot=(math.pi / 2, 0, 0))
    if window:
        kit.plane((-16, 29.9, 10), (14, 12), kit.glow("EAF2FF", 2.2), rot=(math.pi / 2, 0, 0))
        fr = kit.mat("F4F1EC", 0.5)
        for dx in (-7, 0, 7):
            kit.cube((-16 + dx, 29.7, 10), (0.5, 0.4, 12.5), fr)
        for dz in (-6, 0, 6):
            kit.cube((-16, 29.7, 10 + dz), (14.5, 0.4, 0.5), fr)
        kit.area("window", (-16, 27, 10), (0, 0, 2), 900, "EAF2FF", 10)
    if shelf:
        sm = wood("8A5A34")
        for z in (5, 12.5):
            kit.cube((12, 27.5, z), (20, 4, 0.6), sm, bev=0.05)
            books((3.5, 27.5, z + 0.3), n=random.randint(7, 11))
            kit.cube((18, 27.5, z + 1.6), (2.6, 2.6, 2.6), vinyl(random.choice(PASTEL)), bev=0.5)  # toy box on the shelf
    if fairy:
        fairy_lights((-26, 29.3, 8.6), (26, 29.3, 8.0), n=34)


def books(loc, n=9, depth=3.2):
    """A row of book spines (blank, no titles) leaning a little at the end."""
    x, y, z = loc
    cols = ["C84B4B", "2F5D8A", "E9C46A", "2A9D8F", "F4A261", "6D597A", "EDE6D6", "264653"]
    for i in range(n):
        w = random.uniform(0.6, 1.2); h = random.uniform(4.0, 6.2)
        lean = 0.0 if i < n - 1 else 0.25
        b = kit.cube((x + w / 2, y, z + h / 2), (w, depth, h), kit.mat(random.choice(cols), 0.6), bev=0.05)
        b.rotation_euler.y = lean
        x += w + 0.05


def fairy_lights(a, b, n=24, col="FFC978"):
    """A sagging wire with warm bulbs: in the blurred background they become round bokeh."""
    a, b = Vector(a), Vector(b)
    pts = []
    bulb = kit.glow(col, 25)
    for k in range(n + 1):
        t = k / n
        p = a.lerp(b, t) - Vector((0, 0, 3.0 * 4 * t * (1 - t)))
        pts.append(tuple(p))
        if 0 < k < n:
            kit.ball(p - Vector((0, 0, 0.25)), 0.18, bulb, 8)
    kit.tube(pts, 0.03, kit.mat("1A1A1A", 0.5), "fairy")


def plant(loc, pot="E9E2D6", leaf="4F9D69", s=1.0):
    """A little succulent in a ceramic pot."""
    loc = Vector(loc)
    kit.cyl(loc + Vector((0, 0, 1.0 * s)), 1.2 * s, 2.0 * s, kit.mat(pot, 0.3, coat=0.5), 32, bev=0.08, smooth=True)
    kit.cyl(loc + Vector((0, 0, 1.95 * s)), 1.05 * s, 0.1, kit.mat("3B2A20", 0.9, bump=0.8, scale=40), 32)
    lm = kit.mat(leaf, 0.45, coat=0.3)
    for k in range(9):
        a = k / 9 * 2 * math.pi; r = 0.45 * s
        o = kit.ball(loc + Vector((math.cos(a) * r, math.sin(a) * r, 2.3 * s)), (0.28 * s, 0.6 * s, 0.18 * s), lm, 12)
        o.rotation_euler = (0.9, 0, a + math.pi / 2)
    kit.ball(loc + Vector((0, 0, 2.5 * s)), (0.3 * s, 0.3 * s, 0.4 * s), lm, 12)


def tape_roll(loc, col="F2A7C3", rz=0.0):
    loc = Vector(loc)
    bpy.ops.mesh.primitive_torus_add(major_radius=1.0, minor_radius=0.3, location=loc + Vector((0, 0, 0.3)))
    o = bpy.context.object; o.scale.z = 1.0; kit._finish(o, kit.mat(col, 0.45, coat=0.4), smooth=True)
    o.rotation_euler.z = rz


def eraser(loc, rz=0.0):
    loc = Vector(loc)
    kit.cube(loc + Vector((0, 0, 0.35)), (2.0, 1.0, 0.7), kit.mat("F7F3EE", 0.7), bev=0.12, rz=rz)
    kit.cube(loc + Vector((0.55, 0, 0.36)), (0.9, 1.04, 0.74), kit.mat("4A8FD8", 0.6), bev=0.1, rz=rz)


def paperclips(loc, n=4):
    """A few wire paper clips lying flat."""
    loc = Vector(loc); m = kit.mat("C8CDD2", 0.2, 1.0)
    for i in range(n):
        c = loc + Vector((random.uniform(-1.2, 1.2), random.uniform(-0.8, 0.8), 0.04))
        rz = random.uniform(0, math.pi)
        pts = [(-0.5, -0.12, 0), (0.45, -0.12, 0), (0.55, 0, 0), (0.45, 0.12, 0), (-0.35, 0.12, 0), (-0.42, 0.04, 0), (-0.35, -0.04, 0), (0.3, -0.04, 0)]
        R = Vector((math.cos(rz), math.sin(rz), 0)); P = Vector((-math.sin(rz), math.cos(rz), 0))
        kit.tube([tuple(c + R * px * 1.4 + P * py * 1.4) for px, py, _ in pts], 0.035, m, "clip")


def package(loc, col="FF8FB1", rz=0.0, w=4.6, h=6.4, d=2.0):
    """The collectible's window box: printed card with a clear front window (art is plain shapes,
    no text or logo)."""
    loc = Vector(loc)
    root = kit.empty(loc, "box")
    parts = [kit.cube((0, 0, h / 2), (w, d, h), kit.mat(col, 0.4, coat=0.3), bev=0.05),
             kit.cube((0, -d / 2 - 0.01, h * 0.48), (w * 0.72, 0.04, h * 0.62), kit.mat("FFFFFF", 0.02, coat=1.0)),
             kit.cube((0, -d / 2 - 0.02, h * 0.88), (w * 0.8, 0.02, h * 0.12), kit.mat("FFD36E", 0.4)),
             kit.cyl((0, -d / 2 - 0.02, h * 0.1), w * 0.2, 0.02, kit.mat("FFFFFF", 0.4), 24, rot=(math.pi / 2, 0, 0))]
    for p in parts:
        p.parent = root
    root.rotation_euler.z = rz
    return root


def ruler(loc, rz=0.0, length=14):
    """A clear acrylic ruler with tick marks (no numbers)."""
    loc = Vector(loc)
    root = kit.empty(loc, "ruler")
    parts = [kit.cube((0, 0, 0.06), (length, 1.6, 0.12), kit.mat("DDEFFF", 0.05, coat=1.0), bev=0.03)]
    tick = kit.mat("1E2A38", 0.5)
    for i in range(int(length * 2) + 1):
        l = 0.5 if i % 2 == 0 else 0.28
        parts.append(kit.cube((-length / 2 + 0.25 + i * (length - 0.5) / (length * 2), -0.8 + l / 2 + 0.05, 0.125), (0.04, l, 0.01), tick))
    for p in parts:
        p.parent = root
    root.rotation_euler.z = rz
    return root
