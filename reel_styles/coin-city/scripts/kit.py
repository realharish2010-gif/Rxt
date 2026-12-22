"""Coin City building blocks (Blender 5.x, Cycles). Units: metres; the coin buddy is about 2 m tall.

Everything is built from a fixed seed and keyframed, so any frame renders the same on any machine.
"""
import bpy, bmesh, math, os, random
from mathutils import Vector, Matrix

FONT = os.path.join(os.path.dirname(__file__), "..", "assets", "Poppins-Black.ttf")
PAL = dict(gold="FFC43D", gold_deep="E39A12", gold_rim="C98A1A", silver="C9D1DA", silver_deep="8D97A3",
           white="FFFFFF", cream="FFF4DC", ink="17181C", shade="0B0C10", glove="F7F7F2",
           green="18B36B", rxt_green="2BD97F", green_deep="0B5E3A", mint="7CF5B8", coral="FF6B6B", sky="0A1030",
           asphalt="121317", concrete="4E4F55", warm="FFC98A", cool="CFE0FF", amber="FF9F3A",
           neon_pink="FF2D7A", neon_cyan="22E1FF", neon_violet="8B5CF6", neon_lime="9BFF3B", red="FF2A2A")

def reset(seed=7):
    """Same seed on every render machine = the identical scene on every frame."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    random.seed(seed)
    return bpy.context.scene

def rgb(h):
    h = PAL.get(h, h)
    lin = lambda v: v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4
    return [lin(int(h[i:i + 2], 16) / 255) for i in (0, 2, 4)] + [1.0]

def no_light_sampling(m):
    """Glowing surfaces that should glow but not be sampled as lights (a big speed-up with many windows)."""
    for target in (m, getattr(m, "cycles", None)):
        try:
            target.emission_sampling = "NONE"
        except Exception:
            pass

def mat(col, rough=0.5, metal=0.0, emit=0.0, coat=0.0, bump=0.0, scale=20, sample=True):
    name = f"m_{col}_{rough}_{metal}_{emit}_{coat}_{bump}_{scale}_{sample}"
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes["Principled BSDF"]; c = rgb(col)
    b.inputs["Base Color"].default_value = c
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    if coat:
        b.inputs["Coat Weight"].default_value = coat; b.inputs["Coat Roughness"].default_value = 0.06
    if emit:
        b.inputs["Emission Color"].default_value = c
        b.inputs["Emission Strength"].default_value = emit
        if not sample:
            no_light_sampling(m)
    if bump:
        tc = nt.nodes.new("ShaderNodeTexCoord"); n = nt.nodes.new("ShaderNodeTexNoise")
        n.inputs["Scale"].default_value = scale; n.inputs["Detail"].default_value = 6
        nt.links.new(tc.outputs["Object"], n.inputs["Vector"])
        bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = bump
        nt.links.new(n.outputs["Fac"], bp.inputs["Height"]); nt.links.new(bp.outputs["Normal"], b.inputs["Normal"])
    return m

def glow(col, strength=8.0):
    """Pure light-emitting surface (neon, windows, lamps) that is not sampled as a light."""
    name = f"glow_{col}_{strength}"
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    e = nt.nodes.new("ShaderNodeEmission"); e.inputs["Color"].default_value = rgb(col); e.inputs["Strength"].default_value = strength
    o = nt.nodes.new("ShaderNodeOutputMaterial"); nt.links.new(e.outputs[0], o.inputs["Surface"])
    no_light_sampling(m)
    return m

# ---------- primitives ----------
# Real objects have softened edges that catch a thin line of light. kit.cube and the batches give
# every box a small chamfer automatically (geometry only, no render cost); set CHAMFER = False to turn it off.
CHAMFER = True

def _finish(o, m, bev=0.0, smooth=False, seg=3):
    if m:
        o.data.materials.append(m)
    if bev:
        md = o.modifiers.new("bevel", "BEVEL"); md.width = bev; md.segments = seg; md.limit_method = "ANGLE"
    if smooth:
        for p in o.data.polygons:
            p.use_smooth = True
    return o

def _new(name, build, loc, rot=(0, 0, 0)):
    """A mesh object made directly, without Blender's operators: those get slower with every object in
    the file, so a dense place took minutes to build; this takes a moment."""
    me = bpy.data.meshes.new(name); bm = bmesh.new(); bm.loops.layers.uv.new("UVMap")
    build(bm); bm.normal_update(); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
    o.location = loc; o.rotation_euler = rot
    return o

def cube(loc, size, m, bev=0.0, rz=0.0):
    o = _new("Cube", lambda bm: bmesh.ops.create_cube(bm, size=1, matrix=Matrix.Diagonal((*size, 1)), calc_uvs=True), loc, (0, 0, rz))
    t = min(abs(v) for v in size)
    if not bev and CHAMFER and t >= 0.03 and m is not None:
        bev = min(0.012, t * 0.2)
        _finish(o, m, bev, seg=1)
        return o
    return _finish(o, m, bev)

def cyl(loc, r, d, m, v=32, rot=(0, 0, 0), bev=0.0, smooth=False):
    o = _new("Cylinder", lambda bm: bmesh.ops.create_cone(bm, cap_ends=True, segments=v, radius1=r, radius2=r, depth=d, calc_uvs=True), loc, rot)
    return _finish(o, m, bev, smooth)

def ball(loc, scale, m, seg=24):
    o = _new("Sphere", lambda bm: bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=seg // 2, radius=1, calc_uvs=True), loc)
    o.scale = (scale,) * 3 if isinstance(scale, (int, float)) else scale
    return _finish(o, m, smooth=True)

def plane(loc, size, m, rot=(0, 0, 0)):
    o = _new("Plane", lambda bm: bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=0.5, calc_uvs=True), loc, rot)
    o.scale = (size[0], size[1], 1)
    return _finish(o, m)

def tube(pts, r, m, name="tube"):
    c = bpy.data.curves.new(name, "CURVE"); c.dimensions = "3D"; c.bevel_depth = r; c.use_fill_caps = True
    c.bevel_resolution = 3
    s = c.splines.new("BEZIER"); s.bezier_points.add(len(pts) - 1)
    for p, co in zip(s.bezier_points, pts):
        p.co = co; p.handle_left_type = p.handle_right_type = "AUTO"
    o = bpy.data.objects.new(name, c); bpy.context.scene.collection.objects.link(o); c.materials.append(m)
    return o

def instance(src, loc, rz=0.0, scale=1.0):
    """A linked copy (shares the mesh): cheap in memory and build time."""
    o = src.copy(); bpy.context.scene.collection.objects.link(o)
    o.location = loc; o.rotation_euler.z = rz
    if scale != 1.0:
        o.scale = (scale,) * 3 if isinstance(scale, (int, float)) else scale
    return o

def empty(loc=(0, 0, 0), name="empty", scene=None):
    o = bpy.data.objects.new(name, None); (scene or bpy.context.scene).collection.objects.link(o)
    o.location = loc
    return o

def group(parts, loc=(0, 0, 0), rz=0.0, name="group"):
    root = empty(name=name)
    for p in parts:
        p.parent = root
    root.location = loc; root.rotation_euler.z = rz
    return root

def key(o, path, frame, value, interp=None):
    setattr(o, path, value); o.keyframe_insert(path, frame=frame)

def show_between(o, start, end=None):
    """Visible from frame start up to (not including) end. Applies to children too (an empty's
    own visibility does not hide what is parented to it)."""
    for c in o.children:
        show_between(c, start, end)
    marks = [(1, start > 1), (start, False)] + ([(end, True)] if end else [])
    for f, hidden in marks:
        for p in ("hide_render", "hide_viewport"):
            setattr(o, p, hidden); o.keyframe_insert(p, frame=f)

def ease(t):
    t = min(max(t, 0.0), 1.0); return t * t * (3 - 2 * t)

def back(t, s=1.9):
    t = min(max(t, 0.0), 1.0) - 1; return t * t * ((s + 1) * t + s) + 1

# ---------- world, lights, camera ----------
def night_sky(top="070B1E", mid="1C2350", horizon="4A3A5A", strength=0.9, light=0.35):
    """Deep navy night with warm light-pollution glow at the horizon. The camera sees the gradient;
    the scene gets a dim cool fill from the same sky."""
    S = bpy.context.scene
    w = bpy.data.worlds.new("sky"); S.world = w; w.use_nodes = True
    nt = w.node_tree; nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    tc = nt.nodes.new("ShaderNodeTexCoord"); sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Generated"], sep.inputs[0])
    ramp = nt.nodes.new("ShaderNodeValToRGB"); e = ramp.color_ramp.elements
    e[0].position, e[0].color = 0.5, rgb(horizon); e[1].position, e[1].color = 0.72, rgb(top)
    m = e.new(0.57); m.color = rgb(mid)
    nt.links.new(sep.outputs["Z"], ramp.inputs["Fac"])
    cam_bg = nt.nodes.new("ShaderNodeBackground"); cam_bg.inputs["Strength"].default_value = strength
    # a real night sky: broken cloud lit from below by the city, thinning upwards, and faint stars between
    flat = nt.nodes.new("ShaderNodeMapping"); flat.inputs["Scale"].default_value = (1.0, 1.0, 3.2)
    nt.links.new(tc.outputs["Generated"], flat.inputs["Vector"])
    cl = nt.nodes.new("ShaderNodeTexNoise"); cl.inputs["Scale"].default_value = 2.6; cl.inputs["Detail"].default_value = 8; cl.inputs["Distortion"].default_value = 0.4
    nt.links.new(flat.outputs["Vector"], cl.inputs["Vector"])
    cr = nt.nodes.new("ShaderNodeMapRange"); cr.inputs["From Min"].default_value = 0.46; cr.inputs["From Max"].default_value = 0.72
    nt.links.new(cl.outputs["Fac"], cr.inputs["Value"])
    fall = nt.nodes.new("ShaderNodeMapRange"); fall.inputs["From Min"].default_value = 0.05; fall.inputs["From Max"].default_value = 0.8
    fall.inputs["To Min"].default_value = 0.6; fall.inputs["To Max"].default_value = 0.08; nt.links.new(sep.outputs["Z"], fall.inputs["Value"])
    cm = nt.nodes.new("ShaderNodeMath"); cm.operation = "MULTIPLY"; nt.links.new(cr.outputs["Result"], cm.inputs[0]); nt.links.new(fall.outputs["Result"], cm.inputs[1])
    mc = nt.nodes.new("ShaderNodeMix"); mc.data_type = "RGBA"; mc.inputs["B"].default_value = [min(1, v * 1.7 + 0.01) for v in rgb(horizon)[:3]] + [1]
    nt.links.new(cm.outputs[0], mc.inputs["Factor"]); nt.links.new(ramp.outputs["Color"], mc.inputs["A"])
    vs = nt.nodes.new("ShaderNodeTexVoronoi"); vs.inputs["Scale"].default_value = 90; nt.links.new(tc.outputs["Generated"], vs.inputs["Vector"])
    sr = nt.nodes.new("ShaderNodeMapRange"); sr.inputs["From Min"].default_value = 0.07; sr.inputs["From Max"].default_value = 0.02; sr.inputs["To Max"].default_value = 0.5
    nt.links.new(vs.outputs["Distance"], sr.inputs["Value"])
    clear = nt.nodes.new("ShaderNodeMath"); clear.operation = "SUBTRACT"; clear.inputs[0].default_value = 1.0; clear.use_clamp = True; nt.links.new(cr.outputs["Result"], clear.inputs[1])
    sm = nt.nodes.new("ShaderNodeMath"); sm.operation = "MULTIPLY"; nt.links.new(sr.outputs["Result"], sm.inputs[0]); nt.links.new(clear.outputs[0], sm.inputs[1])
    ad = nt.nodes.new("ShaderNodeVectorMath"); ad.operation = "ADD"; nt.links.new(mc.outputs["Result"], ad.inputs[0]); nt.links.new(sm.outputs[0], ad.inputs[1])
    nt.links.new(ad.outputs["Vector"], cam_bg.inputs["Color"])
    lit = nt.nodes.new("ShaderNodeBackground"); lit.inputs["Color"].default_value = rgb("2A3560"); lit.inputs["Strength"].default_value = light
    lp = nt.nodes.new("ShaderNodeLightPath"); mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lp.outputs["Is Camera Ray"], mix.inputs["Fac"])
    nt.links.new(lit.outputs[0], mix.inputs[1]); nt.links.new(cam_bg.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs["Surface"])
    # aerial perspective (render.upgrade): distant things fade towards the glow near the horizon
    hz, md = rgb(horizon), rgb(mid)
    w["rxt_fog"] = [(hz[i] * 0.65 + md[i] * 0.35) * strength for i in range(3)]
    w["rxt_fog_weight"] = 1.0

def _light(kind, name, energy, color):
    l = bpy.data.lights.new(name, kind); l.energy = energy; l.color = color[:3] if len(color) > 3 else color
    o = bpy.data.objects.new(name, l); bpy.context.scene.collection.objects.link(o)
    return o

def aim(o, target):
    o.rotation_euler = (Vector(target) - o.location).to_track_quat("-Z", "Y").to_euler()

def area(name, loc, target, energy, col, size):
    o = _light("AREA", name, energy, rgb(col)[:3]); o.data.size = size; o.data.shape = "DISK"
    o.location = loc; aim(o, target)
    return o

def hero_lights(hero=(0, 0, 1.4), key_col="FFE2B8", rim_a="7CC4FF", rim_b="FF5DA8", power=0.6):
    """Studio-quality light on the hero in a night street: warm key, two coloured rims (cool and
    pink, like the neon around it), soft front fill and a top light for the coin's edge."""
    h = Vector(hero)
    area("key", h + Vector((-4.5, -6, 5.5)), h, 2600 * power, key_col, 4)
    area("rim", h + Vector((5, 5, 3.5)), h, 2000 * power, rim_a, 3)
    area("rim2", h + Vector((-6, 4.5, 2)), h, 1300 * power, rim_b, 2)
    area("fill", h + Vector((2, -8, 0.6)), h, 260 * power, "D8E2FF", 6)
    area("top", h + Vector((0, -1, 8.5)), h, 650 * power, "FFF1DD", 5)

def camera(pos=(0, -9.5, 2.6), look=(0, 0, 2.4), focus=(0, 0, 1.4), lens=32, fstop=0.9):
    """Street-level hero camera. Returns (camera, look_target, focus_target); keyframe their .location."""
    S = bpy.context.scene
    c = bpy.data.cameras.new("cam"); c.lens = lens; c.sensor_fit = "VERTICAL"; c.sensor_height = 36; c.clip_end = 2000
    o = bpy.data.objects.new("cam", c); S.collection.objects.link(o); S.camera = o; o.location = pos
    tgt = empty(look, "look"); foc = empty(focus, "focus")
    t = o.constraints.new("TRACK_TO"); t.target = tgt; t.track_axis = "TRACK_NEGATIVE_Z"; t.up_axis = "UP_Y"
    c.dof.use_dof = True; c.dof.focus_object = foc; c.dof.aperture_fstop = fstop
    return o, tgt, foc

def move(rig, kind, f0, f1, amount=1.0):
    """Eased camera moves relative to the pose at f0: push_in, pull_back, rise, orbit_l, orbit_r,
    drift, crane_down, hold. They must not overlap in time."""
    cam, tgt, _ = rig
    bpy.context.scene.frame_set(f0)
    p, t = cam.location.copy(), tgt.location.copy()
    d = (t - p)
    side = Vector((d.y, -d.x, 0)).normalized() if d.length else Vector((1, 0, 0))
    a = amount
    dp, dt = {"push_in": (d * 0.28 * a, Vector()), "pull_back": (d * -0.3 * a, Vector()),
              "rise": (Vector((0, 0, 3.0 * a)), Vector((0, 0, 1.2 * a))),
              "crane_down": (Vector((0, 0, -2.0 * a)), Vector((0, 0, -0.6 * a))),
              "orbit_l": (side * -3.0 * a + d * 0.05, Vector()), "orbit_r": (side * 3.0 * a + d * 0.05, Vector()),
              "drift": (side * 0.8 * a, side * 0.2 * a), "hold": (Vector(), Vector())}[kind]
    for o, base, delta in ((cam, p, dp), (tgt, t, dt)):
        key(o, "location", f0, base)
        steps = max(2, (f1 - f0) // 3)
        for i in range(1, steps + 1):  # baked ease, so every machine gets the same curve
            u = ease(i / steps)
            key(o, "location", round(f0 + (f1 - f0) * i / steps), base + delta * u)

def punch(rig, frame, strength=1.0):
    """A short camera kick on an impact (a landing, a big number). Decays in ~8 frames."""
    cam = rig[0]
    bpy.context.scene.frame_set(frame)
    base = cam.location.copy()
    for k in range(0, 10):
        off = 0.08 * strength * math.exp(-k / 3) * math.sin(k * 2.2)
        key(cam, "location", frame + k, base + Vector((off * 0.6, off * -1.2, off)))

def intro(rig, hero, f0=1, length=12):
    """The flashy cold open, for the first ~0.5 s: the camera snaps in from a little further back and
    kicks on arrival, gold coins burst past the lens, the neon rims flare pink/cyan and settle, and a
    gold ring spreads under the hero as the camera lands. Frame 1 still shows the hero and the place,
    so it works as a thumbnail. Returns the frame it ends on: start other camera moves after it."""
    cam, tgt, _ = rig
    bpy.context.scene.frame_set(f0)
    base = cam.location.copy(); d = tgt.location - base
    land = f0 + length
    for i in range(0, length + 1, 2):   # snap in: fast ease-out
        u = 1 - (1 - i / length) ** 3
        key(cam, "location", f0 + i, base - d * 0.2 * (1 - u))
    punch(rig, land, 0.9)
    flyby(f0, base, n=22, life=16)
    h = Vector(hero)
    for name, off, col in (("flare_a", Vector((3.5, 3.5, 3.5)), "FF5DA8"), ("flare_b", Vector((-3.5, 3.5, 3.5)), "4FD8FF")):
        o = area(name, h + off, h, 0, col, 1.5)   # behind and above: lights the buddy's edges, not the road
        for f, e in ((f0, 2400), (f0 + 3, 600), (f0 + 6, 1900), (land, 400), (land + 12, 0)):
            o.data.energy = e; o.data.keyframe_insert("energy", frame=f)
    shockwave((h.x, h.y, 0.05), land, r=3.0)
    return land + 10

def intro_fx(hero, cam_pos, f0=1, length=12, ground=0.0, flare=1.0):
    """The cold open's effects without moving the camera, for Reels filmed with film.Director
    (give the first shot open="snap" for the camera's snap-in and kick): gold coins burst past the
    lens from cam_pos (D.cam_at(0)), the neon rims flare pink/cyan and settle, and a gold ring
    spreads under the hero as the camera lands (ground = the height it stands on; flare scales the
    pink and cyan flash). Returns the frame the burst ends on."""
    land = f0 + length
    flyby(f0, Vector(cam_pos), n=22, life=16)
    h = Vector(hero)
    for name, off, col in (("flare_a", Vector((3.5, 3.5, 3.5)), "FF5DA8"), ("flare_b", Vector((-3.5, 3.5, 3.5)), "4FD8FF")):
        o = area(name, h + off, h, 0, col, 1.5)
        for f, e in ((f0, 2400), (f0 + 3, 600), (f0 + 6, 1900), (land, 400), (land + 12, 0)):
            o.data.energy = e * flare; o.data.keyframe_insert("energy", frame=f)
    shockwave((h.x, h.y, ground + 0.05), land, r=3.0)
    return land + 10

# ---------- money props and effects ----------
def coin(loc, r=0.5, rot=(0, 0, 0), metal="gold"):
    m = mat("gold" if metal == "gold" else "silver", 0.2, 1.0, coat=0.5)
    rim = mat("gold_rim" if metal == "gold" else "silver_deep", 0.3, 1.0)
    c = cyl(loc, r, r * 0.22, m, 48, rot, bev=r * 0.05, smooth=True)
    bpy.ops.mesh.primitive_torus_add(major_radius=r * 0.84, minor_radius=r * 0.045, major_segments=40, minor_segments=6,
                                     location=(0, 0, r * 0.11))
    t = _finish(bpy.context.object, rim, smooth=True); t.parent = c
    return c

def tower(x, y, n, r=0.55, grow=None, metal="gold", z=0.0):
    """Coin tower, n coins. grow=(f0, f1): coins drop in one at a time between those frames
    (each falls ~10 frames with a small bounce). Returns the top height."""
    h = r * 0.22
    for i in range(n):
        jx, jy = random.uniform(-0.03, 0.03), random.uniform(-0.03, 0.03)
        zz = z + h / 2 + i * h * 1.02
        c = coin((x + jx, y + jy, zz), r, (0, 0, random.random() * 6), metal)
        if grow:
            fl = round(grow[0] + (grow[1] - grow[0]) * i / max(1, n - 1))
            show_between(c, max(1, fl - 10))
            for k, (dz, rx) in enumerate([(6, 1.2), (3.5, 0.8), (1.6, 0.4), (0.4, 0.1), (0, 0), (0.08, 0), (0, 0)]):
                key(c, "location", max(1, fl - 10) + [0, 3, 6, 8, 10, 12, 14][k], (x + jx, y + jy, zz + dz))
    return z + n * h * 1.02

def confetti(origin, frame, n=110, spread=3.0, life=70):
    """Keyframed confetti burst (no simulation, so split renders match)."""
    cols = ["gold", "neon_pink", "neon_cyan", "neon_violet", "mint", "white"]
    mats = [mat(c, 0.4, emit=0.5) for c in cols]
    src = plane((0, 0, -50), (0.12, 0.2), mats[0])
    for i in range(n):
        p = instance(src, (0, 0, -50)); p.data = src.data.copy(); p.data.materials[0] = random.choice(mats)
        a = random.uniform(0, math.tau); sp = random.uniform(0.6, 1.0) * spread
        vx, vy, vz = math.cos(a) * sp, random.uniform(-1.6, 0.6), random.uniform(3.5, 7.0)
        spin = Vector((random.uniform(-9, 9), random.uniform(-9, 9), random.uniform(-9, 9)))
        d0 = frame + random.randint(0, 6)
        show_between(p, d0, d0 + life)
        for s in range(0, life + 1, 3):
            t = s / 30
            pos = Vector(origin) + Vector((vx * t * 0.9, vy * t, vz * t - 4.2 * t * t))
            key(p, "location", d0 + s, pos); key(p, "rotation_euler", d0 + s, spin * t)

def flyby(frame, cam_pos, n=14, life=18):
    """Gold coins bursting past the lens (great on the first frames)."""
    cam_pos = Vector(cam_pos)
    for i in range(n):
        c = coin((0, 0, -50), 0.25)
        start = cam_pos + Vector((random.uniform(-3, 3), random.uniform(6, 10), random.uniform(-2, 3)))
        end = cam_pos + Vector((random.uniform(-4, 4), random.uniform(-1, 0.5), random.uniform(-3, 3)))
        f0 = frame + random.randint(0, 5)
        show_between(c, f0, f0 + life)
        spin = Vector((random.uniform(-14, 14), random.uniform(-14, 14), 0))
        for s in range(0, life + 1, 3):
            u = s / life
            key(c, "location", f0 + s, start.lerp(end, u)); key(c, "rotation_euler", f0 + s, spin * u)

def shockwave(loc, frame, col="gold", life=14, r=2.4):
    """A glowing ring that spreads on a landing."""
    bpy.ops.mesh.primitive_torus_add(major_radius=1, minor_radius=0.03, major_segments=64, minor_segments=6, location=loc)
    o = _finish(bpy.context.object, glow(col, 6))
    show_between(o, frame, frame + life)
    for s in (0, life // 2, life):
        k = 0.2 + (r - 0.2) * ease(s / life)
        key(o, "scale", frame + s, (k, k, 1))

def rays(loc, frame, end=None, n=12, length=14, col="gold", strength=0.9, spin=0.25):
    """A glowing sunburst behind the hero (on a reveal). Slowly turns."""
    m = bpy.data.materials.new("rays"); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    e = nt.nodes.new("ShaderNodeEmission"); e.inputs["Color"].default_value = rgb(col); e.inputs["Strength"].default_value = strength
    tr = nt.nodes.new("ShaderNodeBsdfTransparent"); mx = nt.nodes.new("ShaderNodeMixShader")
    tc = nt.nodes.new("ShaderNodeTexCoord"); sp = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Object"], sp.inputs[0])
    fade = nt.nodes.new("ShaderNodeMapRange"); fade.inputs["From Max"].default_value = length
    fade.inputs["To Min"].default_value = 0.25; fade.inputs["To Max"].default_value = 0.0   # opacity fades outward
    nt.links.new(sp.outputs["Y"], fade.inputs["Value"])
    nt.links.new(fade.outputs["Result"], mx.inputs["Fac"])
    nt.links.new(tr.outputs[0], mx.inputs[1]); nt.links.new(e.outputs[0], mx.inputs[2])
    o = nt.nodes.new("ShaderNodeOutputMaterial"); nt.links.new(mx.outputs[0], o.inputs["Surface"])
    no_light_sampling(m)
    spokes = []
    for i in range(n):
        bpy.ops.mesh.primitive_plane_add(size=1, location=(0, 0, 0))
        p = bpy.context.object
        me = p.data
        for v, co in zip(me.vertices, [(-0.05, 0, 0), (0.05, 0, 0), (-0.4, length, 0), (0.4, length, 0)]):
            v.co = co
        _finish(p, m); p.rotation_euler.z = i * math.tau / n
        spokes.append(p)
    root = group(spokes, loc, name="rays"); root.rotation_euler.x = math.pi / 2
    show_between(root, frame, end)
    f1 = end or bpy.context.scene.frame_end
    key(root, "rotation_euler", frame, (math.pi / 2, 0, 0)); key(root, "rotation_euler", f1, (math.pi / 2, spin * (f1 - frame) / 30, 0))
    for k, f in ((0.2, frame), (1.0, frame + 8)):
        key(root, "scale", f, (k, k, k))
    return root
