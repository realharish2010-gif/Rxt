"""Low-poly Bollywood pieces: a flat-shaded, faceted filmi stage with bold saturated colours,
coloured spotlight beams, marquee bulbs and dramatic camera whips.

Low-poly means few faces and flat shading: build with low vertex counts and never smooth.
"""
import bpy, math, random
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


def stage(curtain="ruby", floor=("magenta", "plum"), arch="sun", palms=4, bulbs=True):
    """A filmi stage: a two-tone tiled floor, a big arch with marquee bulbs, curtains, low-poly
    palms and a sun disc low on the horizon. The hero stands at about (0, 1.5)."""
    for i in range(-6, 7):                              # tiled floor
        for j in range(-3, 16):
            kit.cube((i * 2.0, j * 2.0, -0.1), (1.96, 1.96, 0.2), flat(floor[(i + j) % 2], 0.35))
    # big arch behind the stage
    bpy.ops.mesh.primitive_torus_add(major_radius=7.5, minor_radius=0.7, major_segments=14, minor_segments=4,
                                     location=(0, 14, 0), rotation=(math.pi / 2, 0, 0))
    kit._finish(bpy.context.object, flat(arch, 0.4))
    for sx in (-1, 1):
        kit.cube((sx * 7.5, 14, -1), (1.4, 1.4, 2.0), flat(arch, 0.4))
    if bulbs:
        b = kit.glow("FFF2C2", 14)
        for k in range(23):
            a = math.pi * k / 22
            kit.ball((math.cos(a) * 8.4, 13.4, math.sin(a) * 8.4), 0.16, b, 8)
    # curtains: faceted folds on both sides
    for sx in (-1, 1):
        for k in range(6):
            o = kit.cyl((sx * (9 + k * 0.9), 15 - k * 0.4, 7), 0.6, 14, flat(curtain, 0.6), 6)
    kit.cube((0, 16.5, 13.6), (22, 1.0, 1.6), flat(curtain, 0.6))   # pelmet
    # sun disc on the horizon, low-poly palms
    kit.cyl((0, 60, 5), 9, 0.4, kit.glow("FF8A2A", 2.2), 12, rot=(math.pi / 2, 0, 0))
    for i in range(palms):
        palm((random.choice((-1, 1)) * random.uniform(11, 18), random.uniform(18, 34), 0))
    # rolling low-poly hills
    for i in range(7):
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=random.uniform(8, 14),
                                              location=(random.uniform(-40, 40), random.uniform(40, 55), -4))
        kit._finish(bpy.context.object, flat(random.choice(["plum", "royal"]), 0.8))


def palm(loc):
    loc = Vector(loc)
    trunk = flat("8A4B2A", 0.8)
    kit.cyl(loc + Vector((0, 0, 4)), 0.35, 8, trunk, 5)
    for k in range(6):
        a = k * math.pi / 3
        bpy.ops.mesh.primitive_cone_add(vertices=3, radius1=0.9, depth=4.5,
                                        location=loc + Vector((math.cos(a) * 1.8, math.sin(a) * 1.8, 8)),
                                        rotation=(math.pi / 2 - 0.5, 0, a + math.pi / 2))
        kit._finish(bpy.context.object, flat("leaf", 0.7))


def beam(src, target, col="FFE9B0", strength=0.7, r=1.2):
    """A visible spotlight beam: a faint glowing cone (no volume, cheap) + a real spot light."""
    src, target = Vector(src), Vector(target)
    d = target - src
    bpy.ops.mesh.primitive_cone_add(vertices=10, radius1=r, radius2=0.12, depth=d.length,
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
    for i in range(0, length + 1, 2):
        u = kit.ease(i / length)
        a = angle * (u if not back else math.sin(u * math.pi))
        rot = Vector((d.x * math.cos(a) - d.y * math.sin(a), d.x * math.sin(a) + d.y * math.cos(a), d.z))
        kit.key(cam, "location", f0 + i, t + rot)
    return f0 + length
