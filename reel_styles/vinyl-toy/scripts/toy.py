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


def studio(backdrop="6C86D9", world=0.3):
    """Soft studio world (bright, neutral) and a seamless curved backdrop behind the desk."""
    S = bpy.context.scene
    w = bpy.data.worlds.new("studio"); S.world = w; w.use_nodes = True
    bg = w.node_tree.nodes["Background"]; bg.inputs["Color"].default_value = kit.rgb("F4F1EC"); bg.inputs["Strength"].default_value = world
    m = kit.mat(backdrop, 0.85)
    kit.plane((0, 26, 14), (90, 30), m, rot=(math.pi / 2, 0, 0))            # back wall
    bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=6, depth=90, location=(0, 20, 6), rotation=(0, math.pi / 2, 0))
    o = bpy.context.object; o.data.materials.append(m)                      # the curve (only its front shows)
    for p in o.data.polygons:
        p.use_smooth = True


def desk(wood="B07A4A", mat_col="2F6E5A"):
    """A wooden desk top with a cutting mat where the figure stands."""
    kit.cube((0, 8, -0.5), (60, 40, 1.0), kit.mat(wood, 0.35, bump=0.15, scale=3), bev=0.1)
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
