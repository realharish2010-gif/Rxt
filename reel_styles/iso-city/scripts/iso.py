"""Isometric Mini City pieces: a floating square slice of a tiny pastel city seen from a true
isometric (orthographic) camera, like a city-builder game board, with the coin buddy as a giant in it.

Everything is built from simple boxes so a fresh layout comes from a new seed and new choices:
`block()` fills one city block with houses, towers, shops or a park, `board()` lays out a whole
floating slab with roads between blocks, `car()` drives along a road. `look()` sets the colour
management and a soft grade; `sky()` is a deep gradient so white text reads above the board.
"""
import bpy, bmesh, math, random
import numpy as np
from mathutils import Vector, Matrix, Euler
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


def sky(top="121A44", bottom="6FA0DA", strength=1.0, light=0.35, light_col="C9D8FF"):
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


def lights(sun=5.0, elev=36, azim=-32, warm="FFE2B8", hero=None, hero_power=300, sky_fill=True):
    """Golden-hour key: a warm low sun from the front-left (the -y faces glow, the +x faces fall
    into soft blue shade), long crisp toy shadows, a cool sky fill from the opposite side and a
    soft light on the hero. elev/azim in degrees; azim 0 = sun behind the camera's left shoulder."""
    l = bpy.data.lights.new("sun", "SUN"); l.energy = sun; l.color = kit.rgb(warm)[:3]; l.angle = math.radians(2)
    o = bpy.data.objects.new("sun", l); bpy.context.scene.collection.objects.link(o)
    o.rotation_euler = (math.radians(90 - elev), 0, math.radians(azim))
    if sky_fill:   # cool bounce from the shaded side so shadows are blue, not black
        f = bpy.data.lights.new("fill", "SUN"); f.energy = 0.8; f.color = kit.rgb("9DB8FF")[:3]; f.angle = math.radians(30)
        fo = bpy.data.objects.new("fill", f); bpy.context.scene.collection.objects.link(fo)
        fo.rotation_euler = (math.radians(50), 0, math.radians(azim + 160))
    if hero:
        h = Vector(hero)
        kit.area("hero_key", h + Vector((-3, -5, 5)), h, hero_power, "FFF2DD", 3)
        kit.area("hero_rim", h + Vector((-4, 4, 3)), h, hero_power * 0.8, "FFC27A", 2)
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


class Batch:
    """Collects many small boxes, cylinders and balls into one mesh per material: a dense city of
    tiny parts builds in seconds instead of minutes."""

    def __init__(self):
        self.parts = {}

    def _bm(self, m):
        return self.parts.setdefault(m.name, (m, bmesh.new()))[1]

    def box(self, loc, size, m, bev=0.0, rz=0.0, rot=None):
        M = Matrix.LocRotScale(Vector(loc), Euler(rot or (0, 0, rz)).to_quaternion(), Vector(size))
        bmesh.ops.create_cube(self._bm(m), size=1, matrix=M)

    def cyl(self, loc, r, d, m, v=10, rot=(0, 0, 0), r2=None):
        M = Matrix.LocRotScale(Vector(loc), Euler(rot).to_quaternion(), Vector((1, 1, 1)))
        bmesh.ops.create_cone(self._bm(m), cap_ends=True, segments=v, radius1=r, radius2=r if r2 is None else r2, depth=d, matrix=M)

    def ball(self, loc, r, m, sub=1, squash=(1, 1, 1)):
        M = Matrix.LocRotScale(Vector(loc), Euler((0, 0, 0)).to_quaternion(), Vector(squash))
        bmesh.ops.create_icosphere(self._bm(m), subdivisions=sub, radius=r, matrix=M)

    def flush(self, name="city"):
        for m, bm in self.parts.values():
            me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
            o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); me.materials.append(m)
        self.parts = {}


B = Batch()


# ---------------------------------------------------------------- pieces

def _m(name, rough=0.55, **kw):
    return kit.mat(PASTEL.get(name, name), rough, **kw)


def house(loc, w=0.9, d=0.9, h=0.8, col="peach", rz=0.0):
    """A little house: walls, a pitched roof with overhang, chimney, door with step, windows with
    frames on both camera-facing sides (-y and +x), a tiny hedge."""
    x, y, z = loc
    B.box((x, y, z + h / 2), (w, d, h), _m(col))
    r = h * 0.45
    for k in (-1, 1):   # two roof slopes
        B.box((x, y + k * d * 0.27, z + h + r * 0.45), (w * 1.08, d * 0.6, 0.05), _m("roof", 0.5), rot=(k * -0.75, 0, 0))
    B.box((x, y, z + h + 0.02), (w * 1.0, d * 0.2, r * 0.9), _m(col))                               # gable fill
    B.box((x + w * 0.28, y + d * 0.2, z + h + r * 0.7), (0.12, 0.12, r * 0.9), _m("coral", 0.6))     # chimney
    B.box((x - w * 0.18, y - d / 2 - 0.01, z + 0.18), (0.16, 0.02, 0.34), _m("8A5A3C", 0.5))         # door
    B.box((x - w * 0.18, y - d / 2 - 0.07, z + 0.02), (0.24, 0.12, 0.04), _m("cream", 0.7))          # step
    win = kit.glow("FFE7A8", 1.2); fr = _m("FFFFFF", 0.5)
    for zz in ([z + h * 0.6] if h < 0.9 else [z + h * 0.35, z + h * 0.72]):
        B.box((x + w * 0.2, y - d / 2 - 0.012, zz), (0.16, 0.02, 0.16), win)
        B.box((x + w * 0.2, y - d / 2 - 0.016, zz - 0.1), (0.2, 0.03, 0.03), fr)
        for k in (-1, 1):
            B.box((x + w / 2 + 0.012, y + k * d * 0.22, zz), (0.02, 0.16, 0.16), win)
            B.box((x + w / 2 + 0.016, y + k * d * 0.22, zz - 0.1), (0.03, 0.2, 0.03), fr)
    if random.random() < 0.6:
        B.box((x + w / 2 + 0.08, y, z + 0.06), (0.08, d * 0.9, 0.12), _m("grass2", 0.8))             # hedge


def tower(loc, w=1.1, d=1.1, h=3.0, col="sky", rz=0.0):
    """An office or apartment tower: window bands on both camera-facing sides, floor ledges,
    a lobby, and a busy roof (water tank, AC boxes, antenna, railing)."""
    x, y, z = loc
    B.box((x, y, z + h / 2), (w, d, h), _m(col, 0.4))
    rows = max(2, int(h / 0.3))
    g = _m("glass", 0.12); ledge = _m("cream", 0.6)
    for i in range(rows):
        zz = z + 0.42 + i * (h - 0.55) / rows
        B.box((x, y - d / 2 - 0.01, zz), (w * 0.84, 0.02, 0.13), g)
        B.box((x + w / 2 + 0.01, y, zz), (0.02, d * 0.84, 0.13), g)
        B.box((x, y, zz - 0.09), (w + 0.04, d + 0.04, 0.025), ledge)
    B.box((x, y - d / 2 - 0.01, z + 0.15), (w * 0.5, 0.03, 0.26), kit.glow("FFF1C8", 1.5))           # lobby
    B.box((x, y, z + h + 0.04), (w * 0.94, d * 0.94, 0.08), _m("cream"))
    B.box((x, y, z + h + 0.1), (w, d, 0.04), _m("9AA3B5", 0.5))                                      # railing band
    if random.random() < 0.7:
        tx, ty = x - w * 0.2, y + d * 0.2
        B.cyl((tx, ty, z + h + 0.32), 0.12, 0.26, _m("8A5A3C", 0.7), 10)                              # water tank
        B.cyl((tx, ty, z + h + 0.5), 0.13, 0.1, _m("6A4430", 0.7), 10, r2=0.0)
        for k in (-1, 1):
            B.box((tx + k * 0.08, ty, z + h + 0.12), (0.02, 0.02, 0.2), _m("444444", 0.6))
    for _ in range(random.randint(1, 3)):
        B.box((x + random.uniform(-w, w) * 0.3, y + random.uniform(-d, d) * 0.3, z + h + 0.12),
              (0.14, 0.1, 0.09), _m("D0D4DA", 0.5))                                                   # AC boxes
    if random.random() < 0.5:
        B.cyl((x + w * 0.25, y - d * 0.25, z + h + 0.45), 0.012, 0.7, _m("444444", 0.5), 6)          # antenna
        B.ball((x + w * 0.25, y - d * 0.25, z + h + 0.8), 0.03, kit.glow("FF4A4A", 6), 0)


def shop(loc, w=1.4, d=0.9, h=0.7, col="butter", awning="coral"):
    """A corner shop: striped awning, big lit window, a blank sign board, tables outside."""
    x, y, z = loc
    B.box((x, y, z + h / 2), (w, d, h), _m(col))
    n = 7
    for k in range(n):   # striped awning
        B.box((x - w * 0.47 + (k + 0.5) * w * 0.94 / n, y - d / 2 - 0.13, z + h * 0.72), (w * 0.94 / n, 0.3, 0.05),
              _m(awning if k % 2 == 0 else "cream", 0.6), rot=(0.25, 0, 0))
    B.box((x, y - d / 2 - 0.01, z + h * 0.32), (w * 0.7, 0.02, 0.3), kit.glow("FFF1C8", 1.4))
    B.box((x, y - d / 2 - 0.02, z + h * 0.92), (w * 0.6, 0.03, 0.12), _m("teal", 0.5))               # sign board (blank)
    B.box((x + w / 2 + 0.01, y, z + h * 0.4), (0.02, d * 0.6, 0.26), kit.glow("FFF1C8", 1.2))
    for k in (-1, 1):    # cafe tables with umbrellas
        tx = x + k * w * 0.3; ty = y - d / 2 - 0.45
        B.cyl((tx, ty, z + 0.08), 0.08, 0.02, _m("FFFFFF", 0.4), 10)
        B.cyl((tx, ty, z + 0.04), 0.012, 0.08, _m("444444", 0.5), 6)
        B.cyl((tx, ty, z + 0.22), 0.16, 0.06, _m(random.choice(("coral", "teal", "butter")), 0.6), 8, r2=0.0)
        B.cyl((tx, ty, z + 0.15), 0.008, 0.14, _m("444444", 0.5), 6)


def tree(loc, s=1.0, round_=None):
    x, y, z = loc
    B.cyl((x, y, z + 0.18 * s), 0.05 * s, 0.36 * s, _m(PASTEL["soil"]), 6)
    if round_ if round_ is not None else random.random() < 0.5:
        g = _m(random.choice(("grass", "grass2", "teal")), 0.7)
        B.ball((x, y, z + 0.5 * s), 0.26 * s, g, 1)
        B.ball((x + 0.1 * s, y - 0.08 * s, z + 0.62 * s), 0.16 * s, g, 1)
    else:
        g = _m(random.choice(("grass", "grass2")), 0.7)
        B.cyl((x, y, z + 0.5 * s), 0.3 * s, 0.5 * s, g, 8, r2=0.12 * s)
        B.cyl((x, y, z + 0.82 * s), 0.22 * s, 0.4 * s, g, 8, r2=0.0)


def person(loc, col=None):
    """A tiny faceless person (capsule body, ball head) for the sidewalks."""
    x, y, z = loc
    B.cyl((x, y, z + 0.07), 0.035, 0.14, _m(col or random.choice(BUILD + ("teal", "coral", "road")), 0.6), 6)
    B.ball((x, y, z + 0.17), 0.03, _m(random.choice(("F2C9A0", "C68E62", "8D5A3B")), 0.6), 1)


def lamp(loc, night=False):
    x, y, z = loc
    B.cyl((x, y, z + 0.25), 0.012, 0.5, _m("3B3F4E", 0.5), 6)
    B.box((x, y, z + 0.5), (0.08, 0.05, 0.03), kit.glow("FFE9B0", 6 if night else 2))


def park(x, y, size, z):
    """A park: lawn, a winding path, trees, flower beds, benches, maybe a pond with a jetty."""
    kit.cube((x, y, z + 0.03), (size * 0.92, size * 0.92, 0.06), _m("grass2", 0.8))
    for k in range(6):   # stepping-stone path across the lawn
        t = k / 5 - 0.5
        B.box((x + t * size * 0.8, y + math.sin(t * 3) * size * 0.15, z + 0.065), (size * 0.12, size * 0.1, 0.01), _m("cream", 0.7))
    for _ in range(random.randint(6, 10)):
        tree((x + random.uniform(-0.4, 0.4) * size, y + random.uniform(-0.4, 0.4) * size, z + 0.06), random.uniform(0.6, 1.0))
    for _ in range(random.randint(3, 5)):  # flower beds
        fx, fy = x + random.uniform(-0.35, 0.35) * size, y + random.uniform(-0.35, 0.35) * size
        for k in range(5):
            B.ball((fx + random.uniform(-0.12, 0.12), fy + random.uniform(-0.12, 0.12), z + 0.08), 0.03,
                   _m(random.choice(("rose", "butter", "lilac", "FFFFFF")), 0.6), 0)
    for k in (-1, 1):    # benches
        bx, by = x + k * size * 0.3, y - size * 0.38
        B.box((bx, by, z + 0.1), (0.22, 0.06, 0.02), _m("8A5A3C", 0.6))
        B.box((bx, by + 0.03, z + 0.14), (0.22, 0.015, 0.06), _m("8A5A3C", 0.6))
    if random.random() < 0.6:
        kit.cyl((x + 0.15 * size, y - 0.05 * size, z + 0.07), size * 0.18, 0.02, _m("water", 0.08), 16)
        B.box((x + 0.15 * size, y - 0.05 * size - size * 0.15, z + 0.08), (0.06, size * 0.14, 0.015), _m("8A5A3C", 0.6))
    for _ in range(random.randint(2, 4)):
        person((x + random.uniform(-0.35, 0.35) * size, y + random.uniform(-0.35, 0.35) * size, z + 0.06))


def block(x, y, size, z=0.0, kind=None, night=False):
    """Fill one square city block. kind: houses, towers, shops, park, plaza (open square for the
    hero), or None for a random pick. Every block gets a curb, sidewalk lamps, trees and people."""
    kind = kind or random.choice(("houses", "houses", "towers", "shops", "park"))
    kit.cube((x, y, z + 0.02), (size * 0.96, size * 0.96, 0.05), _m("cream", 0.7))                  # sidewalk + curb
    B.box((x, y, z + 0.047), (size * 0.97, size * 0.97, 0.004), _m("D8D2C4", 0.7))
    q = size / 4
    if kind == "houses":
        for dx in (-q, q):
            for dy in (-q, q):
                house((x + dx, y + dy, z + 0.05), w=size * 0.34, d=size * 0.34, h=random.uniform(0.45, 0.95),
                      col=random.choice(BUILD))
    elif kind == "towers":
        for dx, dy in random.sample([(-q, -q), (q, -q), (-q, q), (q, q)], random.randint(3, 4)):
            tower((x + dx, y + dy, z + 0.05), w=size * 0.36, d=size * 0.36, h=random.uniform(1.4, 3.8), col=random.choice(BUILD))
    elif kind == "shops":
        shop((x - q * 0.2, y - q, z + 0.05), w=size * 0.7, d=size * 0.36, col=random.choice(BUILD))
        house((x - q, y + q, z + 0.05), w=size * 0.34, d=size * 0.34, col=random.choice(BUILD))
        tower((x + q, y + q, z + 0.05), w=size * 0.34, d=size * 0.34, h=random.uniform(1.0, 1.8), col=random.choice(BUILD))
    elif kind == "park":
        park(x, y, size, z + 0.05)
    elif kind == "plaza":
        B.box((x, y, z + 0.055), (size * 0.84, size * 0.84, 0.01), _m("butter", 0.6))
        for i in range(-3, 4):   # paving pattern
            B.box((x + i * size * 0.12, y, z + 0.061), (0.01, size * 0.84, 0.002), _m("E8C97A", 0.6))
            B.box((x, y + i * size * 0.12, z + 0.061), (size * 0.84, 0.01, 0.002), _m("E8C97A", 0.6))
        for dx, dy in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
            tree((x + dx * size * 0.4, y + dy * size * 0.4, z + 0.05), 0.7, round_=True)
    if kind != "plaza":
        for _ in range(random.randint(1, 3)):
            side = random.choice((-1, 1))
            person((x + random.uniform(-0.45, 0.45) * size, y + side * size * 0.45, z + 0.05))
    for dx, dy in ((-0.46, -0.46), (0.46, 0.46), (0.46, -0.46)):
        lamp((x + dx * size, y + dy * size, z + 0.05), night)
    return kind


def board(n=4, size=2.0, road=0.6, z=0.0, plaza=(1, 1), kinds=None, thick=1.4, water_edge=False, night=False):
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
            block(cx, cy, size, z, k, night)
    for k in range(n + 1):  # dashed centre lines on every road
        c = -half + road / 2 + k * (size + road)
        lines.append(("x", c)); lines.append(("y", c))
        for t in np.arange(-half + 0.3, half - 0.2, 0.55):
            B.box((t, c, z + 0.02), (0.24, 0.05, 0.01), _m("lane", 0.6))
            B.box((c, t, z + 0.02), (0.05, 0.24, 0.01), _m("lane", 0.6))
    for i in range(n + 1):   # zebra crossings at every junction
        for j in range(n + 1):
            cx = -half + road / 2 + i * (size + road); cy = -half + road / 2 + j * (size + road)
            for k in range(5):
                B.box((cx + (k - 2) * 0.12, cy - road * 0.7, z + 0.021), (0.06, 0.22, 0.004), _m("FFFFFF", 0.6))
                B.box((cx + road * 0.7, cy + (k - 2) * 0.12, z + 0.021), (0.22, 0.06, 0.004), _m("FFFFFF", 0.6))
    B.flush("city")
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
    wraps, prev = [], None
    for f in range(1, frames + 2, 2):
        t = ((offset + f * speed) % span) - half
        if prev is not None and t < prev:
            wraps.append(f - 2)                   # jump back to the start: no sliding across the board
        prev = t
        loc = (t, c - lane, z) if axis == "x" else (c + lane, t, z)
        kit.key(g, "location", f, Vector(loc))
    _linear(g, constant_at=wraps)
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


def _linear(o, constant_at=()):
    """Linear keys (steady driving), on Blender 4 and 5 actions alike. Keys at constant_at frames
    hold until the next key, so a wrap jumps instead of sliding back."""
    hold = set(constant_at)
    act = o.animation_data.action
    try:
        curves = list(act.fcurves)
    except AttributeError:
        curves = [fc for layer in act.layers for strip in layer.strips for bag in strip.channelbags for fc in bag.fcurves]
    for fc in curves:
        for kp in fc.keyframe_points:
            kp.interpolation = "CONSTANT" if round(kp.co.x) in hold else "LINEAR"
