"""Low-poly Bollywood pieces: a flat-shaded, faceted filmi stage with bold saturated colours,
coloured spotlight beams, marquee bulbs and dramatic camera whips.

Low-poly means few faces and flat shading: build with low vertex counts and never smooth.
"""
import bpy, bmesh, math, random
from mathutils import Vector
import kit

BOLD = dict(magenta="E6197A", saffron="FF9A1F", teal="0FB5AE", royal="3B2BBF", ruby="C21837",
            leaf="2FA84F", sun="FFD23F", plum="5A1A6E", sky_top="2A0F5C", sky_mid="9C2A7A", sky_low="FF8A3D")


def flat(col, rough=0.7, emit=0.0):
    return kit.mat(BOLD.get(col, col), rough, emit=emit, sample=False)


def sky():
    """Sunset gradient: deep violet top, magenta middle, saffron horizon."""
    kit.night_sky(top=BOLD["sky_top"], mid=BOLD["sky_mid"], horizon=BOLD["sky_low"], strength=1.0, light=0.5)


def lowpoly(o, ratio=0.25):
    """Facet any mesh: decimate (collapse) and flat shading."""
    d = o.modifiers.new("lp", "DECIMATE"); d.ratio = ratio
    for p in o.data.polygons:
        p.use_smooth = False
    return o


def _hex(c, k=1.0):
    return [v * k for v in kit.rgb(BOLD.get(c, c))[:3]] + [1.0]


def vcol_mat(rough=0.6, emit=0.0):
    """Flat material that takes its colour per face from the mesh ("shade" attribute), so one mesh
    can hold a whole faceted gradient. emit>0 makes it glow in its own colours (sky shards)."""
    name = f"vcol_{rough}_{emit}"
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes["Principled BSDF"]
    at = nt.nodes.new("ShaderNodeAttribute"); at.attribute_name = "shade"
    nt.links.new(at.outputs["Color"], b.inputs["Base Color"]); b.inputs["Roughness"].default_value = rough
    if emit:
        nt.links.new(at.outputs["Color"], b.inputs["Emission Color"]); b.inputs["Emission Strength"].default_value = emit
        kit.no_light_sampling(m)
    return m


def tri_mesh(bm, colour, name="facets", rough=0.6, emit=0.0, var=0.12):
    """Turn a bmesh into a faceted object: triangulated, flat shaded, each face its own colour
    (colour(face_centre) -> hex or BOLD name) with a random brightness step of +-var."""
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    at = me.color_attributes.new("shade", "FLOAT_COLOR", "CORNER")
    for p in me.polygons:
        c = _hex(colour(p.center), 1 + random.uniform(-var, var))
        for li in p.loop_indices:
            at.data[li].color = c
        p.use_smooth = False
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
    me.materials.append(vcol_mat(rough, emit))
    return o


def grid(nx, ny, size, origin=(0, 0, 0), jitter=0.0, zjit=0.0):
    bm = bmesh.new()
    vs = [[bm.verts.new((origin[0] + (i - nx / 2) * size + (random.uniform(-jitter, jitter) if 0 < i < nx else 0),
                         origin[1] + j * size + (random.uniform(-jitter, jitter) if 0 < j < ny else 0),
                         origin[2] + random.uniform(-zjit, zjit))) for j in range(ny + 1)] for i in range(nx + 1)]
    for i in range(nx):
        for j in range(ny):
            bm.faces.new((vs[i][j], vs[i + 1][j], vs[i + 1][j + 1], vs[i][j + 1]))
    return bm


def crystal(loc, r, col, sub=1, jitter=0.25, squash=(1, 1, 1), emit=0.0, var=0.18):
    """A chunky faceted rock/hill/cloud: an icosphere with its vertices pushed around."""
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=r)
    for v in bm.verts:
        v.co = Vector((v.co.x * squash[0], v.co.y * squash[1], v.co.z * squash[2])) * (1 + random.uniform(-jitter, jitter)) + Vector(loc)
    cols = col if isinstance(col, (list, tuple)) else [col]
    return tri_mesh(bm, lambda c: random.choice(cols), "crystal", 0.8, emit, var)


def stage(curtain="ruby", floor=("magenta", "plum"), arch="sun", palms=4, bulbs=True, shards=True, clouds=5):
    """A filmi stage, all big flat facets: a triangulated two-tone floor, a chunky 8-sided arch
    with diamond bulbs, prism curtains, a faceted sunset sky of glowing shards, jagged hills,
    faceted clouds, a 6-sided sun and 4-sided palms. The hero stands at about (0, 1.5)."""
    # floor: big checker squares split into triangles, each a slightly different shade
    bm = grid(13, 19, 2.0, origin=(1.0, -6, 0), jitter=0.0, zjit=0.03)
    tri_mesh(bm, lambda c: floor[(int(math.floor(c.x / 2.0)) + int(math.floor((c.y + 6) / 2.0))) % 2], "floor", 0.35, var=0.3)
    # big arch behind the stage: 8 chunky segments
    bpy.ops.mesh.primitive_torus_add(major_radius=7.5, minor_radius=0.8, major_segments=8, minor_segments=3,
                                     location=(0, 14, 0), rotation=(math.pi / 2, 0, 0))
    kit._finish(bpy.context.object, flat(arch, 0.4))
    for sx in (-1, 1):
        kit.cube((sx * 7.5, 14, -1), (1.6, 1.6, 2.0), flat(arch, 0.4))
    if bulbs:
        b = kit.glow("FFF2C2", 14)
        for k in range(15):
            a = math.pi * k / 14
            bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=0.22, location=(math.cos(a) * 8.6, 13.3, math.sin(a) * 8.6))
            kit._finish(bpy.context.object, b)
    # curtains: triangular prisms (3-sided folds)
    for sx in (-1, 1):
        for k in range(5):
            kit.cyl((sx * (9 + k * 1.1), 15 - k * 0.5, 7), 0.75, 14, flat(curtain, 0.6), 3, rot=(0, 0, k * 0.6))
    kit.cube((0, 16.5, 13.6), (22, 1.0, 1.6), flat(curtain, 0.6))   # pelmet
    # sun: a 6-sided disc
    kit.cyl((0, 62, 6), 9, 0.4, kit.glow("FF8A2A", 2.2), 6, rot=(math.pi / 2, 0, 0))
    if shards:   # the sky itself as big glowing triangles, saffron low to violet high
        bm = grid(10, 6, 14, origin=(0, 0, 0), jitter=4.0)
        for v in bm.verts:                                   # stand it up as a wall at y=75
            v.co = Vector((v.co.x, 75 + random.uniform(-2, 2), v.co.y - 14))
        ramp = [BOLD["sky_low"], "F25C54", BOLD["sky_mid"], "6A1F7A", BOLD["sky_top"], "1C0A40"]
        tri_mesh(bm, lambda c: ramp[max(0, min(len(ramp) - 1, int((c.z + 8) / 12)))], "sky", 1.0, emit=1.0, var=0.1)
    for i in range(palms):
        palm((random.choice((-1, 1)) * random.uniform(11, 18), random.uniform(18, 34), 0))
    # jagged faceted hills in two layers
    for i in range(9):
        crystal((random.uniform(-45, 45), random.uniform(44, 52), -3), random.uniform(8, 13), ["plum", "royal", "5A1A6E"],
                sub=1, jitter=0.3, squash=(1.4, 0.8, 0.9))
    for i in range(6):
        crystal((random.uniform(-40, 40), random.uniform(32, 38), -3), random.uniform(5, 8), ["magenta", "plum", "ruby"],
                sub=1, jitter=0.3, squash=(1.5, 0.8, 0.8))
    for i in range(clouds):   # faceted clouds hanging in the sunset
        x, z = random.uniform(-30, 30), random.uniform(16, 26)
        for k in range(3):
            crystal((x + k * 2.6 - 2.6, 56, z + random.uniform(-0.6, 0.6)), random.uniform(1.8, 2.8), ["FFB3C7", "FFD1A8", "F59AC0"],
                    sub=1, jitter=0.15, squash=(1.3, 0.7, 0.8), emit=0.4)


def palm(loc):
    """A 4-sided segmented trunk and flat triangle fronds."""
    loc = Vector(loc)
    trunk = flat("8A4B2A", 0.8)
    for k in range(4):
        kit.cyl(loc + Vector((k * 0.15, 0, 1 + k * 2)), 0.42 - k * 0.05, 2.0, trunk, 4, rot=(0, 0.06, k * 0.4))
    for k in range(6):
        a = k * math.pi / 3
        bpy.ops.mesh.primitive_cone_add(vertices=3, radius1=0.9, depth=4.5,
                                        location=loc + Vector((0.6 + math.cos(a) * 1.8, math.sin(a) * 1.8, 8)),
                                        rotation=(math.pi / 2 - 0.5, 0, a + math.pi / 2))
        kit._finish(bpy.context.object, flat(random.choice(("leaf", "2A8F45", "3DBE5E")), 0.7))


def facet_buddy(b):
    """Flat-shade the buddy so it matches the faceted world (its shape and face stay the same)."""
    for o in b.g.children_recursive:
        if o.type == "MESH" and o not in getattr(b, "faces", {}).values():
            for p in o.data.polygons:
                p.use_smooth = False
            for md in o.modifiers:
                if md.type == "SUBSURF":
                    md.show_render = False


def beam(src, target, col="FFE9B0", strength=0.7, r=1.2):
    """A visible spotlight beam: a faint glowing cone (no volume, cheap) + a real spot light."""
    src, target = Vector(src), Vector(target)
    d = target - src
    bpy.ops.mesh.primitive_cone_add(vertices=5, radius1=r, radius2=0.12, depth=d.length,
                                    location=(src + target) / 2)
    o = bpy.context.object
    o.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    m = bpy.data.materials.new("beam"); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    e = nt.nodes.new("ShaderNodeEmission"); e.inputs["Color"].default_value = kit.rgb(col); e.inputs["Strength"].default_value = strength
    t = nt.nodes.new("ShaderNodeBsdfTransparent"); mx = nt.nodes.new("ShaderNodeMixShader"); mx.inputs["Fac"].default_value = 0.12
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    nt.links.new(t.outputs[0], mx.inputs[1]); nt.links.new(e.outputs[0], mx.inputs[2]); nt.links.new(mx.outputs[0], out.inputs["Surface"])
    kit.no_light_sampling(m)
    o.data.materials.append(m); o.visible_shadow = False
    l = bpy.data.lights.new("spot", "SPOT"); l.energy = 6000; l.color = kit.rgb(col)[:3]
    l.spot_size = math.radians(30); l.spot_blend = 0.3; l.shadow_soft_size = 0.1
    s = bpy.data.objects.new("spot", l); bpy.context.scene.collection.objects.link(s)
    s.location = src; kit.aim(s, target)
    return o, s


def lights(hero=(0, 1.5, 1.6), power=1.0):
    """Bold key in warm white, magenta and teal rims, a hero spot from above."""
    h = Vector(hero)
    kit.area("key", h + Vector((-4, -6, 5)), h, 2400 * power, "FFE6C8", 3)
    kit.area("rim_m", h + Vector((5, 4, 3)), h, 2600 * power, BOLD["magenta"], 2)
    kit.area("rim_t", h + Vector((-5, 4, 3)), h, 2200 * power, BOLD["teal"], 2)
    kit.area("fill", h + Vector((2, -8, 1)), h, 250 * power, "FFD9F0", 6)


def whip(rig, f0, length=8, angle=0.9, back=True):
    """A filmi camera whip: a very fast orbit (motion blur smears it). With back=True it settles
    back to where it started."""
    cam, tgt, _ = rig
    bpy.context.scene.frame_set(f0)
    p, t = cam.location.copy(), tgt.location.copy()
    d = p - t
    for i in sorted(set(range(0, length + 1, 2)) | {length}):   # always key the end frame
        u = kit.ease(i / length)
        a = angle * (u if not back else math.sin(u * math.pi))
        rot = Vector((d.x * math.cos(a) - d.y * math.sin(a), d.x * math.sin(a) + d.y * math.cos(a), d.z))
        kit.key(cam, "location", f0 + i, t + rot)
    return f0 + length
