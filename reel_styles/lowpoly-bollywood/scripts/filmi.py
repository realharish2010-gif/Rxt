"""Low-poly World pieces: a true low-poly daylight world (Facets mesh, pines, rocks, cabins, lake, clouds)
plus the older flat-shaded filmi stage with bold colours, spotlight beams, marquee bulbs and camera whips.

Low-poly means few faces and flat shading: build with low vertex counts and never smooth.
"""
import bpy, bmesh, math, random
from mathutils import Vector, Matrix, Euler
import kit, render
import numpy as np

kit.CHAMFER = False   # low-poly facets keep their crisp edges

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


def wind(o, strength=0.32, speed=0.6):
    """A steady breeze through a faceted mesh's "sway" vertices: a slow cloud texture rolling past
    displaces them (tree tops most, trunks not at all). Keyframed linearly, the same on every machine."""
    tex = bpy.data.textures.new("wind", "CLOUDS"); tex.noise_scale = 6.0; tex.noise_depth = 1
    drift = kit.empty((0, 0, 0), "wind_drift")
    frames = bpy.context.scene.frame_end
    for axis, mid in (("X", 0), ("Y", 1)):
        md = o.modifiers.new("wind" + axis, "DISPLACE"); md.texture = tex; md.direction = axis
        md.vertex_group = "sway"; md.strength = strength * (1 if axis == "X" else 0.6); md.mid_level = 0.5
        md.texture_coords = "OBJECT"; md.texture_coords_object = drift
    try:
        o.cycles.use_deform_motion = False   # a slow breeze needs no deformation blur (keeps the render cost down)
    except AttributeError:
        pass
    drift.location = (0, 0, 0); drift.keyframe_insert("location", frame=1)
    drift.location = (frames / 30 * speed * 2.0, frames / 30 * speed, 0); drift.keyframe_insert("location", frame=frames)
    for fc in _curves(drift):
        for kp in fc.keyframe_points:
            kp.interpolation = "LINEAR"
    return drift


def _curves(o):
    act = o.animation_data.action
    try:
        return list(act.fcurves)
    except AttributeError:
        return [fc for layer in act.layers for strip in layer.strips for bag in strip.channelbags for fc in bag.fcurves]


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


# ================================================================ low-poly world (daylight)
# The real low-poly look: a whole place built from chunky faceted shapes, every face its own
# flat shade, soft warm daylight. Everything goes into one Facets mesh (fast to build and render).

class Facets:
    """One mesh for a whole low-poly world. Every add_* call takes a colour (hex or BOLD/LOW
    name, or a list to pick from per face) and gives each face a slightly different shade."""

    def __init__(self, var=0.1):
        self.bm = bmesh.new(); self.var = var
        self.col = self.bm.loops.layers.float_color.new("shade")
        self.dl = self.bm.verts.layers.deform.verify(); self.swaying = False

    def _paint(self, verts, col, var=None):
        faces = {f for v in verts for f in v.link_faces}
        var = self.var if var is None else var
        cols = col if isinstance(col, (list, tuple)) else [col]
        for f in faces:
            c = _hex(LOW.get(c0 := random.choice(cols), c0), 1 + random.uniform(-var, var))
            for l in f.loops:
                l[self.col] = c
        return faces

    def ico(self, loc, r, col, sub=1, jitter=0.25, squash=(1, 1, 1), rz=0.0, var=None):
        g = bmesh.ops.create_icosphere(self.bm, subdivisions=sub, radius=r)
        R = Matrix.Rotation(rz, 3, "Z")
        for v in g["verts"]:
            p = Vector((v.co.x * squash[0], v.co.y * squash[1], v.co.z * squash[2])) * (1 + random.uniform(-jitter, jitter))
            v.co = R @ p + Vector(loc)
        return self._paint(g["verts"], col, var)

    def cone(self, loc, r1, r2, depth, col, seg=6, rz=0.0, tilt=(0, 0), var=None):
        M = Matrix.LocRotScale(Vector(loc), Euler((tilt[0], tilt[1], rz)).to_quaternion(), Vector((1, 1, 1)))
        g = bmesh.ops.create_cone(self.bm, cap_ends=True, segments=seg, radius1=r1, radius2=r2, depth=depth, matrix=M)
        return self._paint(g["verts"], col, var)

    def box(self, loc, size, col, rot=(0, 0, 0), var=None):
        M = Matrix.LocRotScale(Vector(loc), Euler(rot).to_quaternion(), Vector(size))
        g = bmesh.ops.create_cube(self.bm, size=1, matrix=M)
        return self._paint(g["verts"], col, var)

    def surface(self, nx, ny, size, origin, height, colour, var=None):
        """A faceted ground sheet: height(x, y) -> z, colour(x, y, z, slope) -> colour per face."""
        vs = [[self.bm.verts.new((origin[0] + i * size + (random.uniform(-0.3, 0.3) * size if 0 < i < nx else 0),
                                  origin[1] + j * size + (random.uniform(-0.3, 0.3) * size if 0 < j < ny else 0), 0))
               for j in range(ny + 1)] for i in range(nx + 1)]
        for row in vs:
            for v in row:
                v.co.z = height(v.co.x, v.co.y)
        var = self.var if var is None else var
        for i in range(nx):
            for j in range(ny):
                a, b, c, d = vs[i][j], vs[i + 1][j], vs[i + 1][j + 1], vs[i][j + 1]
                for tri in ((a, b, c), (a, c, d)) if (i + j) % 2 else ((a, b, d), (b, c, d)):
                    f = self.bm.faces.new(tri); f.normal_update()
                    cen = sum((v.co for v in tri), Vector()) / 3
                    col = colour(cen.x, cen.y, cen.z, 1 - f.normal.z)
                    cc = _hex(LOW.get(col, col), 1 + random.uniform(-var, var))
                    for l in f.loops:
                        l[self.col] = cc

    def sway(self, faces, base, h, amount=1.0):
        """Mark these faces to move in the wind: nothing at the base, most at the top (trees, grass)."""
        self.swaying = True
        for v in {v for f in faces for v in f.verts}:
            w = min(max((v.co.z - base) / max(h, 1e-3), 0.0), 1.0) ** 1.5 * amount
            v[self.dl][0] = max(v[self.dl].get(0, 0.0), w)

    def flush(self, name="world", rough=0.75):
        sway = self.swaying
        me = bpy.data.meshes.new(name); self.bm.to_mesh(me); self.bm.free()
        for p in me.polygons:
            p.use_smooth = False
        o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
        me.materials.append(vcol_mat(rough))
        if sway:
            o.vertex_groups.new(name="sway")
            wind(o)
        return o


LOW = dict(grass="B7B94A", grass2="9DB244", meadow="C9C25A", dirt="9A7B4F", rock="8E8C86", rock2="6F716E",
           rock3="A7A49B", pine="2E6B3C", pine2="3F7F45", pine3="24573A", trunk="6B4428", wood="8C4A2E",
           wood2="A65A36", roof="3D3946", roof2="B2453A", gold_leaf="E8A93A", orange_leaf="E07A2E",
           snow="F2F0EA", cloud="FFFFFF", cloud2="EDEFF2")


def day_sky(top="1F5FA8", mid="3F8ACB", horizon="9ACBE6", light=0.6):
    """A clear daytime sky gradient (camera sees it; it also lights the world softly blue)."""
    kit.night_sky(top=top, mid=mid, horizon=horizon, strength=1.0, light=light)
    w = bpy.context.scene.world
    for n in w.node_tree.nodes:   # make the fill light the sky's own blue, not the night navy
        if n.type == "BACKGROUND" and abs(n.inputs["Strength"].default_value - light) < 1e-6:
            n.inputs["Color"].default_value = kit.rgb("A9CFEA")


def sun(strength=3.2, elev=38, azim=-35, col="FFE2B8", soft=2.5):
    """Warm afternoon sun with soft-edged shadows."""
    l = bpy.data.lights.new("sun", "SUN"); l.energy = strength; l.color = kit.rgb(col)[:3]; l.angle = math.radians(soft)
    o = bpy.data.objects.new("sun", l); bpy.context.scene.collection.objects.link(o)
    o.rotation_euler = (math.radians(90 - elev), 0, math.radians(azim))
    return o


def pine(F, loc, h=4.0, tiers=3, col=None):
    """A low-poly pine: a 5-sided trunk and stacked 6-sided cones."""
    x, y, z = loc
    col = col or random.choice(("pine", "pine2", "pine3"))
    F.cone((x, y, z + h * 0.12), h * 0.05, h * 0.04, h * 0.24, "trunk", 5)
    for k in range(tiers):
        r = h * (0.3 - k * 0.07); zz = z + h * (0.32 + k * 0.22)
        F.sway(F.cone((x, y, zz), r, 0.0, h * 0.42, col, 6, rz=random.uniform(0, 1)), z, h, 0.6)


def leaf_tree(F, loc, h=3.0, col=None):
    """A round-topped tree in autumn gold/orange: trunk + a jittered icosphere blob or two."""
    x, y, z = loc
    col = col or random.choice((["gold_leaf"], ["orange_leaf"], ["gold_leaf", "orange_leaf"]))
    F.cone((x, y, z + h * 0.25), h * 0.05, h * 0.035, h * 0.5, "trunk", 5)
    F.sway(F.ico((x, y, z + h * 0.65), h * 0.28, col, 1, 0.2), z, h, 0.8)
    if random.random() < 0.6:
        F.sway(F.ico((x + h * 0.15, y, z + h * 0.82), h * 0.18, col, 1, 0.2), z, h, 0.8)


def rock(F, loc, r=1.0, col=None, flat=0.7):
    F.ico(loc, r, col or ["rock", "rock2", "rock3"], 1, 0.35, squash=(1.2, 1.0, flat), rz=random.uniform(0, 3), var=0.14)


def cabin(F, loc, w=4.0, d=3.4, h=2.6, rz=0.0, wall=None, roof=None, glow=True):
    """A plank cabin: log walls, a steep two-slope roof with overhang, chimney, door, porch, and
    warm lit windows (separate glow objects)."""
    x, y, z = loc
    wall = wall or random.choice(("wood", "wood2"))
    roof = roof or random.choice(("roof", "roof2"))
    R = Matrix.Rotation(rz, 3, "Z"); O = Vector(loc)
    P = lambda px, py, pz: tuple(O + R @ Vector((px, py, pz)))
    F.box(P(0, 0, h / 2), (w, d, h), wall, rot=(0, 0, rz), var=0.05)
    for k in range(int(h / 0.32)):            # log lines
        F.box(P(0, -d / 2 - 0.03, 0.2 + k * 0.32), (w + 0.1, 0.08, 0.07), wall, rot=(0, 0, rz), var=0.2)
        F.box(P(w / 2 + 0.03, 0, 0.2 + k * 0.32), (0.08, d + 0.1, 0.07), wall, rot=(0, 0, rz), var=0.2)
    pitch = 0.75; half = d / 2 + 0.4
    for s in (-1, 1):                         # roof slopes
        F.box(P(0, s * half / 2, h + math.tan(pitch) * half / 2 - 0.1), (w + 0.7, half / math.cos(pitch) + 0.1, 0.22),
              roof, rot=(s * -pitch, 0, rz), var=0.08)
    for s in (-1, 1):                         # gable ends
        F.box(P(s * (w / 2 - 0.05), 0, h + 0.55), (0.12, d * 0.6, 1.1), wall, rot=(0, 0, rz))
    F.box(P(w * 0.28, d * 0.15, h + 1.3), (0.5, 0.5, 1.6), ["rock2", "rock"], rot=(0, 0, rz), var=0.15)   # chimney
    F.box(P(-w * 0.2, -d / 2 - 0.05, 0.9), (0.8, 0.1, 1.8), "roof", rot=(0, 0, rz))                       # door
    F.box(P(0, -d / 2 - 0.7, 0.12), (w * 0.9, 1.2, 0.24), "wood2", rot=(0, 0, rz), var=0.15)                # porch
    for px in (-w * 0.42, w * 0.42):
        F.box(P(px, -d / 2 - 1.2, 0.8), (0.14, 0.14, 1.5), "wood", rot=(0, 0, rz))
    win = kit.glow("FFC66B", 3.0 if glow else 0.6)
    for px in (w * 0.18,):
        o = kit.cube(P(px, -d / 2 - 0.06, 1.4), (0.8, 0.06, 0.7), win, rz=rz)
    o = kit.cube(P(w / 2 + 0.06, 0, 1.4), (0.06, 0.8, 0.7), win, rz=rz)


def cloud(F, loc, s=1.0):
    """A chunky faceted cloud: a few squashed icospheres side by side."""
    x, y, z = loc
    for k in range(random.randint(3, 5)):
        F.ico((x + (k - 2) * 2.2 * s + random.uniform(-0.5, 0.5), y + random.uniform(-0.6, 0.6), z + random.uniform(-0.3, 0.6) * s),
              random.uniform(1.6, 2.6) * s, ["cloud", "cloud2"], 1, 0.12, squash=(1.3, 0.8, 0.75), var=0.06)


def water(loc=(0, -6, -0.25), size=(80, 16), col="3E7F86"):
    """A calm lake: dark teal, nearly mirror, with soft ripples."""
    m = bpy.data.materials.new("lake"); m.use_nodes = True; nt = m.node_tree; b = nt.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = kit.rgb(col); b.inputs["Roughness"].default_value = 0.04
    tc = nt.nodes.new("ShaderNodeTexCoord"); n = nt.nodes.new("ShaderNodeTexNoise"); n.inputs["Scale"].default_value = 1.2
    mp = nt.nodes.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (1, 6, 1)
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"]); nt.links.new(mp.outputs["Vector"], n.inputs["Vector"])
    bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.08
    nt.links.new(n.outputs["Fac"], bp.inputs["Height"]); nt.links.new(bp.outputs["Normal"], b.inputs["Normal"])
    frames = bpy.context.scene.frame_end                 # the ripples drift slowly with the breeze
    kit.key(mp.inputs["Location"], "default_value", 1, (0, 0, 0))
    kit.key(mp.inputs["Location"], "default_value", frames, (frames / 30 * 0.12, frames / 30 * 0.05, frames / 30 * 0.2))
    return kit.plane(loc, size, m)


def look(bloom=0.35, warmth=1.0, vignette=0.7, grain=0.006, exposure=-0.35):
    """The polished-game finish: AgX medium-high contrast, warm sunlit highlights and slightly cool
    shadows, a soft bloom round the brightest faces (sun on water, lit windows, sky), a gentle
    vignette and a whisper of grain so flat faces never look like plastic. Call once after setup."""
    S = bpy.context.scene
    S.view_settings.look = "AgX - Medium High Contrast"; S.view_settings.exposure = exposure

    def grade(a):
        from PIL import Image, ImageFilter
        rgb = a[..., :3]
        lum = (rgb @ np.array([0.2126, 0.7152, 0.0722], np.float32))[..., None]
        sh = np.clip(1 - lum * 2.4, 0, 1); hi = np.clip(lum * 1.6 - 0.55, 0, 1)
        rgb = rgb + sh * np.array([-0.012, 0.0, 0.025], np.float32) + hi * warmth * np.array([0.035, 0.015, -0.03], np.float32)
        if bloom:
            br = np.clip(lum - 0.7, 0, 1)[..., 0]
            im = Image.fromarray((br * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(a.shape[0] * 0.02))
            g = np.asarray(im, np.float32)[..., None] / 255
            rgb = rgb + bloom * g * np.array([1.0, 0.85, 0.6], np.float32)
        h, w = rgb.shape[:2]
        yy, xx = np.mgrid[0:h, 0:w]
        d = ((xx / w - 0.5) ** 2 * 1.4 + (yy / h - 0.5) ** 2) ** 0.5
        rgb = np.clip(rgb * np.clip(1.1 - d * 0.6 * vignette, 0.5, 1)[..., None], 0, 1)
        out = a.copy(); out[..., :3] = rgb
        return out

    def finish(a, f):
        n = np.random.default_rng(2000 + f).normal(0, grain, a.shape[:2]).astype(np.float32)
        a[..., :3] = np.clip(a[..., :3] + n[..., None], 0, 1)
        return a

    render.GRADE, render.FINISH = grade, finish


# ---------------------------------------------------------------- small low-poly detail (game-level density)

def tuft(F, loc, h=0.35, col=None):
    """A grass tuft: 3-5 thin 3-sided blades leaning out."""
    x, y, z = loc
    for k in range(random.randint(3, 5)):
        a = random.uniform(0, 2 * math.pi)
        F.sway(F.cone((x + math.cos(a) * 0.06, y + math.sin(a) * 0.06, z + h / 2), 0.05, 0.0, h * random.uniform(0.7, 1.2),
                      col or random.choice(("grass2", "pine2", "meadow")), 3, rz=a, tilt=(math.cos(a) * 0.35, math.sin(a) * 0.35)), z, h, 0.5)


def flower(F, loc, col=None):
    x, y, z = loc
    F.cone((x, y, z + 0.12), 0.015, 0.015, 0.24, "pine2", 3)
    F.ico((x, y, z + 0.27), 0.07, col or random.choice(("F2F0EA", "E8A93A", "D9566B", "9A7BD9", "F2D04A")), 0, 0.1)


def bush(F, loc, r=0.6):
    x, y, z = loc
    for k in range(3):
        F.ico((x + random.uniform(-r, r) * 0.5, y + random.uniform(-r, r) * 0.5, z + r * 0.5), r * random.uniform(0.6, 0.9),
              ["pine2", "grass2", "pine"], 0, 0.25, squash=(1, 1, 0.8))


def mushroom(F, loc):
    x, y, z = loc
    F.cone((x, y, z + 0.08), 0.03, 0.025, 0.16, "F2F0EA", 5)
    F.cone((x, y, z + 0.18), 0.1, 0.0, 0.09, "C2413A", 6)


def fence(F, a, b, posts=6, col="wood2"):
    """A rustic post-and-rail fence from a to b (ground points)."""
    a, b = Vector(a), Vector(b)
    for k in range(posts):
        p = a.lerp(b, k / (posts - 1))
        F.box((p.x, p.y, p.z + 0.45), (0.12, 0.12, 0.9), col, rot=(0, 0, random.uniform(-0.1, 0.1)))
    d = b - a; ang = math.atan2(d.y, d.x); L = d.length; m = (a + b) / 2
    for z in (0.35, 0.7):
        F.box((m.x, m.y, m.z + z), (L, 0.07, 0.07), "wood", rot=(0, 0, ang))


def path(F, a, b, n=9):
    """Stepping stones from a to b."""
    a, b = Vector(a), Vector(b)
    for k in range(n):
        p = a.lerp(b, k / (n - 1)) + Vector((random.uniform(-0.25, 0.25), random.uniform(-0.15, 0.15), 0))
        F.ico((p.x, p.y, p.z + 0.02), random.uniform(0.22, 0.32), ["rock3", "rock"], 0, 0.2, squash=(1.2, 1, 0.25))


def jetty(F, loc, length=5.0, boat=True):
    """A plank jetty out over the lake, with a rowboat tied alongside."""
    x, y, z = loc
    for k in range(int(length / 0.35)):
        F.box((x, y - k * 0.35, z + 0.12), (1.3, 0.3, 0.08), ["wood", "wood2"], rot=(0, 0, random.uniform(-0.03, 0.03)))
    for k in range(0, int(length) + 1, 2):
        for e in (-0.6, 0.6):
            F.box((x + e, y - k, z - 0.4), (0.14, 0.14, 1.2), "trunk")
    if boat:
        bx, by = x + 1.5, y - length * 0.6
        F.cone((bx, by, z - 0.1), 0.6, 0.35, 0.35, "B2453A", 6, rz=0, tilt=(0, 0))
        F.box((bx, by, z + 0.05), (0.9, 0.12, 0.06), "wood")


def campfire(F, loc):
    """Logs in a ring with a glowing low-poly flame and a warm point light (dusk scenes)."""
    x, y, z = loc
    for k in range(6):
        a = k * math.pi / 3
        F.ico((x + math.cos(a) * 0.45, y + math.sin(a) * 0.45, z + 0.08), 0.13, "rock2", 0, 0.2)
    for k in range(3):
        F.box((x, y, z + 0.12), (0.9, 0.1, 0.1), "trunk", rot=(0, 0.2, k * math.pi / 3))
    fl = kit.glow("FF9A3A", 6)
    me = bpy.data.meshes.new("flame"); import bmesh as _b; bm = _b.new()
    _b.ops.create_cone(bm, cap_ends=True, segments=5, radius1=0.25, radius2=0.0, depth=0.7,
                       matrix=Matrix.Translation((x, y, z + 0.45)))
    bm.to_mesh(me); bm.free(); o = bpy.data.objects.new("flame", me); bpy.context.scene.collection.objects.link(o)
    me.materials.append(fl)
    l = bpy.data.lights.new("fire", "POINT"); l.energy = 120; l.color = kit.rgb("FFA04A")[:3]; l.shadow_soft_size = 0.2
    lo = bpy.data.objects.new("fire", l); bpy.context.scene.collection.objects.link(lo); lo.location = (x, y, z + 0.6)


def scatter(F, height, area=(-14, 14, -0.4, 14), tufts=220, flowers=90, bushes=14, shrooms=12, keep=((0, 1.5, 2.2),)):
    """Game-level ground cover: grass tufts, flowers, bushes and mushrooms over the near ground,
    kept clear of the stage spots in `keep` ((x, y, radius))."""
    def ok(x, y):
        return all((x - kx) ** 2 + (y - ky) ** 2 > r * r for kx, ky, r in keep)
    def spot():
        for _ in range(20):
            x = random.uniform(area[0], area[1]); y = random.uniform(area[2], area[3])
            if ok(x, y):
                return x, y, height(x, y)
        return None
    for fn, n in ((tuft, tufts), (flower, flowers), (bush, bushes), (mushroom, shrooms)):
        for _ in range(n):
            p = spot()
            if p:
                fn(F, p)


def valley(frames=600, lake=True, cabins=2, pines=70, leafy=14, rocks=34, clouds=5, mountains=True, detail=1.0,
           jetty_at=(-5.5, -0.6), fire_at=None, fence_on=True):
    """A low-poly valley like a storybook game level: a lake in front, a grassy bank where the hero
    stands (about (0, 1.5)), rocks along the shore, cabins left and right, a pine forest rising
    behind, autumn trees, faceted mountains and chunky clouds. Returns the Facets mesh object."""
    F = Facets(var=0.1)
    def height(x, y):
        if y < -1.0:
            return -1.2                                          # lake bed
        base = 0.0 if abs(x) < 3.5 and y < 6 else 0.0
        hill = max(0.0, (abs(x) - 3.5)) * 0.18 + max(0.0, y - 6) * 0.12
        return base + hill * (1 + 0.6 * math.sin(x * 0.35 + y * 0.2)) + random.uniform(-0.12, 0.12)
    def colour(x, y, z, slope):
        if y < -0.6:
            return "dirt"
        if slope > 0.35:
            return random.choice(("rock", "rock2"))
        return random.choice(("grass", "grass", "grass2", "meadow"))
    F.surface(36, 30, 2.0, (-36, -3), height, colour)
    if lake:
        water()
        for k in range(rocks // 2):                              # shore rocks, half-sunk
            rock(F, (random.uniform(-20, 20), random.uniform(-2.2, -0.4), -0.3), random.uniform(0.5, 1.3))
    for k in range(rocks - rocks // 2):
        x = random.choice((-1, 1)) * random.uniform(3, 22); y = random.uniform(-0.5, 18)
        rock(F, (x, y, height(x, y) - 0.1), random.uniform(0.4, 1.4))
    spots = [(-8, 7, -0.35), (8.5, 10, 0.4), (-14, 15, 0.2)]
    for i in range(cabins):
        x, y, rz = spots[i % len(spots)]
        cabin(F, (x, y, height(x, y) - 0.1), rz=rz)
    for k in range(pines):
        x = random.uniform(-34, 34); y = random.uniform(4, 52)
        if abs(x) < 4 and y < 12:
            continue
        pine(F, (x, y, height(x, y) - 0.1), random.uniform(3.5, 7.5))
    for k in range(leafy):
        x = random.choice((-1, 1)) * random.uniform(3.5, 20); y = random.uniform(1, 20)
        leaf_tree(F, (x, y, height(x, y) - 0.1), random.uniform(2.2, 3.6))
    if detail:
        scatter(F, height, tufts=int(220 * detail), flowers=int(90 * detail), bushes=int(14 * detail), shrooms=int(12 * detail))
        path(F, (0.6, 0.2, height(0.6, 0.2)), (-6.5, 6.5, height(-6.5, 6.5)))
        if fence_on:
            fence(F, (5.0, 3.0, height(5, 3)), (11.0, 5.5, height(11, 5.5)))
        if lake and jetty_at:
            jetty(F, (jetty_at[0], jetty_at[1], -0.15))
        if fire_at:
            campfire(F, (fire_at[0], fire_at[1], height(*fire_at)))
    if mountains:
        for k in range(9):
            F.ico((random.uniform(-70, 70), random.uniform(75, 95), -6), random.uniform(18, 30),
                  ["7FA0B8", "8FAFC4", "6F8FA8"], 1, 0.25, squash=(1.3, 0.8, 1.0), var=0.08)
    for k in range(clouds):
        cloud(F, (random.uniform(-40, 40), random.uniform(50, 70), random.uniform(16, 26)), random.uniform(1.0, 1.6))
    return F.flush("valley")
