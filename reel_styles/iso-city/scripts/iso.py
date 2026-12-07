"""Isometric Mini City pieces: a floating square slice of a tiny pastel city seen from a true
isometric (orthographic) camera, like a city-builder game board, with the coin buddy as a giant in it.

Everything is built from simple boxes so a fresh layout comes from a new seed and new choices:
`block()` fills one city block with houses, towers, shops or a park, `board()` lays out a whole
floating slab with roads between blocks, `car()` drives along a road. `look()` sets the colour
management and a soft grade; `sky()` is a deep gradient so white text reads above the board.
"""
import bpy, math, random
import numpy as np
from mathutils import Vector
import kit, render

PASTEL = dict(mint="8FE3C3", peach="FFB99A", butter="FFE08A", sky="9CCBFF", lilac="C9B2FF", rose="FF9FB6",
              cream="FFF4E2", coral="FF7D6B", teal="2BB3A3", road="3B3F4E", lane="F4F1E8", grass="7CCB6A",
              grass2="5FB25A", soil="8A5A3C", soil2="6A4430", water="58C4E8", glass="BFE6FF", roof="E8655A")
BUILD = ("mint", "peach", "butter", "sky", "lilac", "rose", "cream", "coral")


def look():
    """Clean, bright toy look. Call once, after render.setup()."""
    S = bpy.context.scene
    S.view_settings.look = "AgX - Medium High Contrast"

    def grade(a):
        a = a.copy()
        rgb = a[..., :3]
        lum = rgb.mean(axis=2, keepdims=True)
        a[..., :3] = np.clip(lum + (rgb - lum) * 1.12, 0, 1)          # a little extra colour
        return a
    render.GRADE = grade


def sky(top="141A3A", bottom="3A5BA8", strength=1.0, light=0.55, light_col="DDE8FF"):
    """Camera sees a vertical gradient (dark at the top for the text, bluer low down);
    the board is lit by a soft cool sky."""
    S = bpy.context.scene
    w = bpy.data.worlds.new("sky"); S.world = w; w.use_nodes = True
    nt = w.node_tree; nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    tc = nt.nodes.new("ShaderNodeTexCoord"); sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Window"], sep.inputs[0])                    # screen-space gradient
    ramp = nt.nodes.new("ShaderNodeValToRGB"); e = ramp.color_ramp.elements
    e[0].position, e[0].color = 0.0, kit.rgb(bottom); e[1].position, e[1].color = 1.0, kit.rgb(top)
    nt.links.new(sep.outputs["Y"], ramp.inputs["Fac"])
    cam_bg = nt.nodes.new("ShaderNodeBackground"); cam_bg.inputs["Strength"].default_value = strength
    nt.links.new(ramp.outputs["Color"], cam_bg.inputs["Color"])
    lit = nt.nodes.new("ShaderNodeBackground"); lit.inputs["Color"].default_value = kit.rgb(light_col)
    lit.inputs["Strength"].default_value = light
    lp = nt.nodes.new("ShaderNodeLightPath"); mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lp.outputs["Is Camera Ray"], mix.inputs["Fac"])
    nt.links.new(lit.outputs[0], mix.inputs[1]); nt.links.new(cam_bg.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs["Surface"])


def lights(sun=4.0, angle=(50, 0, 35), warm="FFE9C7", hero=None, hero_power=400):
    """Low sun for long toy shadows; optional soft area light on the hero."""
    l = bpy.data.lights.new("sun", "SUN"); l.energy = sun; l.color = kit.rgb(warm)[:3]; l.angle = math.radians(3)
    o = bpy.data.objects.new("sun", l); bpy.context.scene.collection.objects.link(o)
    o.rotation_euler = [math.radians(v) for v in angle]
    if hero:
        h = Vector(hero)
        kit.area("hero_key", h + Vector((-3, -5, 5)), h, hero_power, "FFF2DD", 3)
        kit.area("hero_rim", h + Vector((4, 4, 3)), h, hero_power * 0.8, "9CCBFF", 2)
    return o


def camera(target=(0, 0, 0.6), scale=15.0, dist=40.0, yaw=45.0, pitch=35.264):
    """True isometric camera (orthographic, 35.26 deg down, 45 deg around). `scale` is how many
    metres fit top to bottom of the 9:16 frame. Returns a rig like kit.camera, so kit.move works
    (push_in on an ortho camera does nothing: animate rig[0].data.ortho_scale with zoom())."""
    S = bpy.context.scene
    t = Vector(target)
    yw, pt = math.radians(yaw), math.radians(pitch)
    pos = t + Vector((math.sin(yw) * math.cos(pt), -math.cos(yw) * math.cos(pt), math.sin(pt))) * dist
    c = bpy.data.cameras.new("cam"); c.type = "ORTHO"; c.ortho_scale = scale; c.sensor_fit = "VERTICAL"
    c.clip_end = 2000
    o = bpy.data.objects.new("cam", c); S.collection.objects.link(o); S.camera = o; o.location = pos
    tgt = kit.empty(t, "look"); foc = kit.empty(t, "focus")
    tr = o.constraints.new("TRACK_TO"); tr.target = tgt; tr.track_axis = "TRACK_NEGATIVE_Z"; tr.up_axis = "UP_Y"
    return o, tgt, foc


def zoom(rig, f0, f1, to_scale):
    """Eased ortho zoom (smaller scale = closer)."""
    cam = rig[0].data
    bpy.context.scene.frame_set(f0)
    s0 = cam.ortho_scale
    steps = max(2, (f1 - f0) // 3)
    kit.key(cam, "ortho_scale", f0, s0)
    for i in range(1, steps + 1):
        kit.key(cam, "ortho_scale", round(f0 + (f1 - f0) * i / steps), s0 + (to_scale - s0) * kit.ease(i / steps))


# ---------------------------------------------------------------- pieces

def _m(name, rough=0.55, **kw):
    return kit.mat(PASTEL.get(name, name), rough, **kw)


def house(loc, w=0.9, d=0.9, h=0.8, col="peach", rz=0.0):
    x, y, z = loc
    kit.cube((x, y, z + h / 2), (w, d, h), _m(col), bev=0.04, rz=rz)
    # pitched roof as a squashed rotated box
    r = kit.cube((x, y, z + h + 0.18), (w * 0.74, d * 1.05, w * 0.74), _m("roof", 0.5), bev=0.03)
    r.rotation_euler = (0, math.radians(45), rz); r.scale.z = 0.5
    for k in (-1, 1):  # two windows on the front
        kit.cube((x + k * w * 0.22, y - d / 2 - 0.01, z + h * 0.55), (0.18, 0.02, 0.2), kit.glow("FFE7A8", 1.2))


def tower(loc, w=1.1, d=1.1, h=3.0, col="sky", rz=0.0):
    x, y, z = loc
    kit.cube((x, y, z + h / 2), (w, d, h), _m(col, 0.4), bev=0.05, rz=rz)
    rows = max(2, int(h / 0.42))
    g = _m("glass", 0.15)
    for i in range(rows):  # window bands on the two camera-facing sides
        zz = z + 0.35 + i * (h - 0.5) / rows
        kit.cube((x, y - d / 2 - 0.01, zz), (w * 0.8, 0.02, 0.16), g)
        kit.cube((x - w / 2 - 0.01, y, zz), (0.02, d * 0.8, 0.16), g)
    kit.cube((x, y, z + h + 0.06), (w * 0.7, d * 0.7, 0.12), _m("cream"), bev=0.02)


def shop(loc, w=1.4, d=0.9, h=0.7, col="butter", awning="coral"):
    x, y, z = loc
    kit.cube((x, y, z + h / 2), (w, d, h), _m(col), bev=0.04)
    kit.cube((x, y - d / 2 - 0.12, z + h * 0.72), (w * 0.95, 0.28, 0.06), _m(awning, 0.6), bev=0.02)
    kit.cube((x, y - d / 2 - 0.01, z + h * 0.32), (w * 0.7, 0.02, 0.3), kit.glow("FFF1C8", 1.4))


def tree(loc, s=1.0, round_=None):
    x, y, z = loc
    kit.cyl((x, y, z + 0.18 * s), 0.05 * s, 0.36 * s, _m(PASTEL["soil"]), v=8)
    if round_ if round_ is not None else random.random() < 0.5:
        kit.ball((x, y, z + 0.5 * s), (0.28 * s,) * 3, _m(random.choice(("grass", "grass2", "teal")), 0.7), 12)
    else:
        bpy.ops.mesh.primitive_cone_add(vertices=8, radius1=0.3 * s, depth=0.75 * s, location=(x, y, z + 0.62 * s))
        o = bpy.context.object; o.data.materials.append(_m(random.choice(("grass", "grass2")), 0.7))


def park(x, y, size, z):
    kit.cube((x, y, z + 0.03), (size * 0.92, size * 0.92, 0.06), _m("grass2", 0.8), bev=0.02)
    for _ in range(random.randint(4, 7)):
        tree((x + random.uniform(-0.38, 0.38) * size, y + random.uniform(-0.38, 0.38) * size, z + 0.06),
             random.uniform(0.7, 1.1))
    if random.random() < 0.5:  # a little pond
        kit.cyl((x + 0.15 * size, y - 0.1 * size, z + 0.07), size * 0.16, 0.02, _m("water", 0.1))


def block(x, y, size, z=0.0, kind=None):
    """Fill one square city block. kind: houses, towers, shops, park, plaza (empty paved square,
    for the hero to stand in), or None for a random pick."""
    kind = kind or random.choice(("houses", "houses", "towers", "shops", "park"))
    kit.cube((x, y, z + 0.02), (size * 0.96, size * 0.96, 0.04), _m("cream", 0.7), bev=0.02)   # pavement
    q = size / 4
    if kind == "houses":
        for dx in (-q, q):
            for dy in (-q, q):
                house((x + dx, y + dy, z + 0.04), h=random.uniform(0.6, 1.0), col=random.choice(BUILD))
    elif kind == "towers":
        for dx, dy in random.sample([(-q, -q), (q, -q), (-q, q), (q, q)], random.randint(2, 4)):
            tower((x + dx, y + dy, z + 0.04), w=size * 0.38, d=size * 0.38, h=random.uniform(1.6, 3.6),
                  col=random.choice(BUILD))
    elif kind == "shops":
        shop((x, y - q, z + 0.04), w=size * 0.8, col=random.choice(BUILD))
        house((x - q, y + q, z + 0.04), col=random.choice(BUILD)); tree((x + q, y + q, z + 0.04))
    elif kind == "park":
        park(x, y, size, z + 0.04)
    elif kind == "plaza":
        kit.cube((x, y, z + 0.05), (size * 0.8, size * 0.8, 0.02), _m("butter", 0.6), bev=0.01)
        for dx, dy in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
            tree((x + dx * size * 0.4, y + dy * size * 0.4, z + 0.04), 0.7, round_=True)
    return kind


def board(n=3, size=2.4, road=0.7, z=0.0, plaza=(1, 1), kinds=None, thick=1.4, water_edge=False):
    """A floating square slab: n x n blocks with roads between, grass rim and a soil cut-away side.
    plaza=(i, j) leaves that block as an open square (for the hero); kinds={(i, j): kind} forces
    others. Returns (centres, road_lines) so cars and characters can be placed."""
    span = n * size + (n + 1) * road
    half = span / 2
    kit.cube((0, 0, z - thick / 2), (span + 0.6, span + 0.6, thick), _m("soil", 0.9), bev=0.08)
    kit.cube((0, 0, z - thick - 0.2), (span * 0.8, span * 0.8, 0.4), _m("soil2", 0.9), bev=0.1)
    kit.cube((0, 0, z - 0.06), (span + 0.6, span + 0.6, 0.12), _m("grass", 0.8), bev=0.04)
    kit.cube((0, 0, z + 0.005), (span, span, 0.02), _m("road", 0.7))
    centres, lines = {}, []
    for i in range(n):
        for j in range(n):
            cx = -half + road + size / 2 + i * (size + road)
            cy = -half + road + size / 2 + j * (size + road)
            centres[(i, j)] = (cx, cy)
            k = "plaza" if (i, j) == tuple(plaza or (-1, -1)) else (kinds or {}).get((i, j))
            block(cx, cy, size, z, k)
    for k in range(n + 1):  # dashed centre lines on every road
        c = -half + road / 2 + k * (size + road)
        lines.append(("x", c)); lines.append(("y", c))
        for t in np.arange(-half + 0.3, half - 0.2, 0.55):
            kit.cube((t, c, z + 0.02), (0.24, 0.05, 0.01), _m("lane", 0.6))
            kit.cube((c, t, z + 0.02), (0.05, 0.24, 0.01), _m("lane", 0.6))
    if water_edge:
        kit.cube((0, half + 0.9, z - 0.25), (span + 0.6, 1.2, 0.3), _m("water", 0.1))
    return centres, lines, half


def car(line, half, frames, speed=0.06, col=None, z=0.0, offset=0.0, lane=0.15):
    """A small car driving along a road line (from board()) and looping around the slab."""
    axis, c = line
    col = col or random.choice(("coral", "butter", "sky", "mint", "cream", "lilac"))
    body = kit.cube((0, 0, 0.16), (0.5, 0.26, 0.16), _m(col, 0.35), bev=0.05)
    cab = kit.cube((-0.04, 0, 0.3), (0.26, 0.22, 0.13), _m("glass", 0.15), bev=0.04)
    wheels = [kit.cyl((dx, dy, 0.07), 0.07, 0.05, _m("222230", 0.6), v=12, rot=(math.pi / 2, 0, 0))
              for dx in (-0.16, 0.16) for dy in (-0.13, 0.13)]
    g = kit.group([body, cab] + wheels, name="car")
    span = 2 * half
    g.rotation_euler.z = 0 if axis == "x" else math.pi / 2
    for f in range(1, frames + 2, 2):
        t = ((offset + f * speed) % span) - half
        loc = (t, c - lane, z) if axis == "x" else (c + lane, t, z)
        kit.key(g, "location", f, Vector(loc))
    _linear(g)
    return g


def clouds(n=4, z=3.5, spread=9):
    """Soft low-poly clouds floating around the slab (not over it)."""
    m = kit.mat("FFFFFF", 0.9)
    for k in range(n):
        a = k / n * 2 * math.pi + random.uniform(-0.3, 0.3)
        x, y = math.cos(a) * spread, math.sin(a) * spread
        for _ in range(3):
            kit.ball((x + random.uniform(-0.6, 0.6), y + random.uniform(-0.3, 0.3), z + random.uniform(-0.2, 0.3)),
                     (random.uniform(0.5, 0.8),) * 3, m, 10)


def _linear(o):
    """Linear keys (steady driving), on Blender 4 and 5 actions alike."""
    act = o.animation_data.action
    try:
        curves = list(act.fcurves)
    except AttributeError:
        curves = [fc for layer in act.layers for strip in layer.strips for bag in strip.channelbags for fc in bag.fcurves]
    for fc in curves:
        for kp in fc.keyframe_points:
            kp.interpolation = "LINEAR"
