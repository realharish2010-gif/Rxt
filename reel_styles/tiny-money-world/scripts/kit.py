"""Tiny Money World building blocks (Blender 4.x). Units: buddy is about 2 units tall."""
import bpy, math, os, random
from mathutils import Vector

FONT = os.path.join(os.path.dirname(__file__), "..", "assets", "Poppins-Bold.ttf")
PAL = dict(gold="F2BC45", gold_dark="CF9A2C", white="F6F3EC", ink="121212", cream="FFF6DE",
           shade="241407", wood="9A6236", grass="6F8F3E", road="8E857A", terracotta="D98C6A",
           sand="E8D5B5", teal="8FB3B0", pink="E6B8A2", sage="B8C49A", brick="A8432E",
           slate="3F6A73", brown="7A4B3A", leaf="4F7A32", glow="FFC873", mint="9EE6A8", coral="FF8A70")

def reset(seed=7):
    """Same seed on every render machine = identical scene on every frame."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    random.seed(seed)
    return bpy.context.scene

def rgb(h):
    h = PAL.get(h, h)
    lin = lambda v: v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4
    return [lin(int(h[i:i+2], 16) / 255) for i in (0, 2, 4)] + [1.0]

def mat(col, rough=0.65, metal=0.0, emit=0.0, grain=0.0, bump=0.0, scale=8):
    name = f"m_{col}_{rough}_{metal}_{emit}_{grain}_{bump}_{scale}"
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes["Principled BSDF"]; c = rgb(col)
    b.inputs["Base Color"].default_value = c
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    if emit:
        b.inputs["Emission Color"].default_value = c
        b.inputs["Emission Strength"].default_value = emit
    if grain or bump:
        tc = nt.nodes.new("ShaderNodeTexCoord")
        n = nt.nodes.new("ShaderNodeTexNoise")
        n.inputs["Scale"].default_value = scale; n.inputs["Detail"].default_value = 6
        nt.links.new(tc.outputs["Object"], n.inputs["Vector"])
        if grain:
            r = nt.nodes.new("ShaderNodeValToRGB"); e = r.color_ramp.elements
            e[0].position, e[1].position = 0.35, 0.65
            e[0].color = [x * (1 - grain) for x in c[:3]] + [1]; e[1].color = c
            nt.links.new(n.outputs["Fac"], r.inputs["Fac"])
            nt.links.new(r.outputs["Color"], b.inputs["Base Color"])
        if bump:
            bp = nt.nodes.new("ShaderNodeBump")
            bp.inputs["Strength"].default_value = bump; bp.inputs["Distance"].default_value = 0.05
            nt.links.new(n.outputs["Fac"], bp.inputs["Height"])
            nt.links.new(bp.outputs["Normal"], b.inputs["Normal"])
    return m

# ---------- primitives ----------
def _finish(o, m, bev=0.0, smooth=False):
    o.data.materials.append(m)
    if bev:
        md = o.modifiers.new("bevel", "BEVEL"); md.width = bev; md.segments = 3
    if smooth:
        for p in o.data.polygons:
            p.use_smooth = True
    return o

def cube(loc, size, m, bev=0.03):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    o = bpy.context.object; o.scale = size
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    return _finish(o, m, bev)

def cyl(loc, r, d, m, v=48, rot=(0, 0, 0), bev=0.02):
    bpy.ops.mesh.primitive_cylinder_add(vertices=v, radius=r, depth=d, location=loc, rotation=rot)
    return _finish(bpy.context.object, m, bev)

def cone(loc, r, d, m, v=4, rz=math.pi / 4, bev=0.04):
    bpy.ops.mesh.primitive_cone_add(vertices=v, radius1=r, depth=d, location=loc, rotation=(0, 0, rz))
    return _finish(bpy.context.object, m, bev)

def ball(loc, scale, m):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=16, location=loc)
    o = bpy.context.object
    o.scale = (scale,) * 3 if isinstance(scale, (int, float)) else scale
    return _finish(o, m, smooth=True)

def tube(pts, r, m):
    c = bpy.data.curves.new("tube", "CURVE"); c.dimensions = "3D"; c.bevel_depth = r; c.use_fill_caps = True
    s = c.splines.new("BEZIER"); s.bezier_points.add(len(pts) - 1)
    for p, co in zip(s.bezier_points, pts):
        p.co = co; p.handle_left_type = p.handle_right_type = "AUTO"
    o = bpy.data.objects.new("tube", c); bpy.context.scene.collection.objects.link(o); c.materials.append(m)
    return o

def empty(loc=(0, 0, 0), name="empty", scene=None):
    o = bpy.data.objects.new(name, None); (scene or bpy.context.scene).collection.objects.link(o)
    o.location = loc
    return o

def group(parts, loc=(0, 0, 0), rz=0.0):
    root = empty(name="group")
    for p in parts:
        p.parent = root
    root.location = loc; root.rotation_euler.z = rz
    return root

def key(o, path, frame, value):
    setattr(o, path, value); o.keyframe_insert(path, frame=frame)

def show_between(o, start, end=None):
    """Visible from frame start up to (not including) end."""
    marks = [(1, start > 1), (start, False)] + ([(end, True)] if end else [])
    for f, hidden in marks:
        for p in ("hide_render", "hide_viewport"):
            setattr(o, p, hidden); o.keyframe_insert(p, frame=f)

# ---------- world, lights, camera ----------
def sky(hdri=None, horizon=(0.9, 0.45, 0.2), top=(0.03, 0.09, 0.2), strength=0.75):
    """Warm-to-blue gradient. Optional CC0 Poly Haven .hdr lights the scene; camera still sees the gradient."""
    S = bpy.context.scene
    w = bpy.data.worlds.new("sky"); S.world = w; w.use_nodes = True
    nt = w.node_tree; bg = nt.nodes["Background"]; out = nt.nodes["World Output"]
    tc = nt.nodes.new("ShaderNodeTexCoord"); sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    ramp = nt.nodes.new("ShaderNodeValToRGB"); e = ramp.color_ramp.elements
    e[0].position, e[0].color = 0.0, (*horizon, 1); e[1].position, e[1].color = 0.22, (*top, 1)
    nt.links.new(tc.outputs["Generated"], sep.inputs[0])
    nt.links.new(sep.outputs["Z"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bg.inputs["Color"])
    bg.inputs["Strength"].default_value = strength
    if hdri and os.path.exists(hdri):
        env = nt.nodes.new("ShaderNodeTexEnvironment"); env.image = bpy.data.images.load(hdri)
        lit = nt.nodes.new("ShaderNodeBackground"); lit.inputs["Strength"].default_value = 0.6
        nt.links.new(env.outputs["Color"], lit.inputs["Color"])
        lp = nt.nodes.new("ShaderNodeLightPath"); mix = nt.nodes.new("ShaderNodeMixShader")
        nt.links.new(lp.outputs["Is Camera Ray"], mix.inputs["Fac"])
        nt.links.new(lit.outputs[0], mix.inputs[1]); nt.links.new(bg.outputs[0], mix.inputs[2])
        nt.links.new(mix.outputs[0], out.inputs["Surface"])

def _light(kind, name, energy, color):
    l = bpy.data.lights.new(name, kind); l.energy = energy; l.color = color
    o = bpy.data.objects.new(name, l); bpy.context.scene.collection.objects.link(o)
    return o

def aim(o, target):
    o.rotation_euler = (Vector(target) - o.location).to_track_quat("-Z", "Y").to_euler()

def lights(hero=(-0.65, -0.35, 1.4)):
    """Golden-hour sun + soft front fill + warm rim. Positions follow the buddy."""
    sun = _light("SUN", "sun", 4.0, (1.0, 0.72, 0.45)); sun.data.angle = math.radians(4)
    sun.rotation_euler = (math.radians(58), 0, math.radians(-52))
    h = Vector(hero)
    for name, off, power, col, size in [("fill", (1.2, -4.6, 1.7), 150, (1.0, 0.93, 0.84), 3.0),
                                        ("rim", (-1.9, 2.8, 2.2), 170, (1.0, 0.75, 0.45), 1.5)]:
        o = _light("AREA", name, power, col); o.data.size = size
        o.location = h + Vector(off); aim(o, h)

def camera(pos=(0.5, -12.3, 4.7), look=(0.15, 0.6, 2.2), focus=(-0.65, -0.55, 1.4), lens=62, fstop=0.22):
    """Macro-style camera. Returns (camera, look_target, focus_target); keyframe their .location."""
    S = bpy.context.scene
    c = bpy.data.cameras.new("cam"); c.lens = lens
    o = bpy.data.objects.new("cam", c); S.collection.objects.link(o); S.camera = o; o.location = pos
    tgt = empty(look, "look"); foc = empty(focus, "focus")
    t = o.constraints.new("TRACK_TO"); t.target = tgt; t.track_axis = "TRACK_NEGATIVE_Z"; t.up_axis = "UP_Y"
    c.dof.use_dof = True; c.dof.focus_object = foc; c.dof.aperture_fstop = fstop
    return o, tgt, foc

def move(rig, kind, f0, f1):
    """Slow, eased moves only: push_in, pull_up, drift, hold. Moves relative to the pose at f0."""
    cam, tgt, _ = rig
    bpy.context.scene.frame_set(f0)
    p, t = cam.location.copy(), tgt.location.copy()
    dp, dt = {"push_in": ((p - t) * -0.06, (-0.1, 0, 0)), "pull_up": ((0, -2.5, 1.8), (0.2, 0, 0.5)),
              "drift": ((1.0, 0, 0.1), (0.1, 0, 0)), "hold": ((0, 0, 0), (0, 0, 0))}[kind]
    key(cam, "location", f0, p); key(tgt, "location", f0, t)
    key(cam, "location", f1, p + Vector(dp)); key(tgt, "location", f1, t + Vector(dt))

# ---------- money props and particles ----------
def coin(loc, r=0.42, rz=0.0, alt=False):
    return cyl(loc, r, 0.095, mat("gold_dark" if alt else "gold", 0.38, 0.9), 16, (0, 0, rz), 0.018)

def stack(x, y, n, r=0.42, grow=None, z=0.0):
    """Coin tower. grow=(f0, f1) adds coins one at a time between those frames."""
    out = []
    for i in range(n):
        j = lambda: random.uniform(-0.025, 0.025)
        c = coin((x + j(), y + j(), z + 0.05 + i * 0.105), r, random.random(), i % 3 == 0)
        if grow:
            show_between(c, round(grow[0] + (grow[1] - grow[0]) * i / max(1, n - 1)))
        out.append(c)
    return out

def coin_burst(origin, f0, n=24, life=36):
    """Deterministic keyframed coin pop (no physics sim, safe across split machines)."""
    for _ in range(n):
        c = coin(origin, 0.11, 0, random.random() < 0.3)
        a = random.uniform(0, math.tau); sp = random.uniform(0.5, 1.8); up = random.uniform(1.2, 2.8)
        spin = Vector((random.uniform(-6, 6), random.uniform(-6, 6), random.uniform(-6, 6)))
        show_between(c, f0, f0 + life)
        for s in range(0, life + 1, 3):
            u = s / life
            pos = Vector(origin) + Vector((math.cos(a) * sp * u, math.sin(a) * sp * u * 0.6, up * u * 2 - up * 1.7 * u * u))
            key(c, "location", f0 + s, pos); key(c, "rotation_euler", f0 + s, spin * u)

def dust(n=45, area=(-9, 9, 13, 20, 0.0, 2.2), frames=750):
    """Warm bokeh points far behind the set, drifting upward."""
    x0, x1, y0, y1, z0, z1 = area
    for _ in range(n):
        p = Vector((random.uniform(x0, x1), random.uniform(y0, y1), random.uniform(z0, z1)))
        b = ball(p, 0.07, mat("glow", 0.2, emit=1.2))
        key(b, "location", 1, p); key(b, "location", frames, p + Vector((0, 0, random.uniform(0.2, 0.8))))
