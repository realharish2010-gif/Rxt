"""RXT Reel: "He answered to the wrong name. Once." (Rich for a night). Style: 3D Coin City.

Four places in one night: a rain-wet bus stop with a waiting black car, the car's back seat, a hotel
suite dinner, a charity gala hall.

  python reels_blender.py run <folder> -- --start 1 --end 1 --out test [--fast] [--only bus,car,suite,gala]
"""
import os, sys, math, random
HERE = os.path.dirname(os.path.abspath(__file__))
SKILL = os.environ.get("STYLE_SKILL", HERE)
sys.path.insert(0, SKILL)


def _flag(name, value=False):
    if name not in sys.argv:
        return None
    i = sys.argv.index(name)
    v = sys.argv[i + 1] if value else True
    del sys.argv[i:i + (2 if value else 1)]
    return v


if _flag("--textcheck"):          # the pipeline's own check: every on-screen string is in meta.json
    sys.path.insert(0, os.path.dirname(os.path.dirname(HERE)))
    import reels_blender
    print("TEXT_CHECK", reels_blender.text_check(HERE) or "PASS")
    sys.exit(0)
SHEET = _flag("--sheet", True)
if SHEET:                         # preview only: a contact sheet of frames already in stills/
    from PIL import Image
    fr = [int(f) for f in SHEET.split(",")]
    cols = min(4, len(fr))
    page = Image.new("RGB", (cols * 409, -(-len(fr) // cols) * 724), "white")
    for i, f in enumerate(fr):
        im = Image.open(os.path.join(HERE, "stills", f"f_{f:04d}.png")).convert("RGB").resize((405, 720))
        page.paste(im, (i % cols * 409, i // cols * 724))
    page.save(os.path.join(HERE, "stills", "contact.jpg"), quality=90)
    sys.exit(0)
FAST, ONLY = _flag("--fast"), _flag("--only", True)
if ONLY:
    os.environ["RXT_SETCHECK"] = "0"
want = lambda n: not ONLY or n in ONLY.split(",")

import bpy, bmesh
from mathutils import Vector, Quaternion, Matrix, Euler
import kit, photo, render, film
import nyc
import setlib as L
from buddy import Buddy
from typography import Overlay

FRAMES = 480                      # 16.0 s
F = film.Director.frame
kit.reset(seed=1223)
S = render.setup(frames=FRAMES)
photo.look(sat=1.2, contrast=1.12, glare=0.045, halo=0.06, samples=12)
if FAST:
    S.render.resolution_x, S.render.resolution_y = 405, 720
    S.cycles.samples = 8
D = film.Director(S, FRAMES, hook=0.65)
D.p["hook"] = D.p["hook"][:2] + (0.25,) + D.p["hook"][3:]      # a much softer white bang: the street and the car read on frame 1
D.hook(0.0, 0.6, 1.5)

PINK, CYAN, VIOLET, AMBER, WARM = "FF2E7E", "28D8FF", "8A4DFF", "FFB03A", "FFCF9A"
UP = Vector((0, 0, 1))


def hero(**kw):                   # the same buddy in every place
    return Buddy(hat="beanie", scale=0.6, seed=3, **kw)


def mehta(**kw):                  # the quiet man with the jug: the real Mr. Mehta
    return Buddy(metal="silver", scale=0.6, seed=8, **kw)


def smooth(o):
    for p in o.data.polygons:
        p.use_smooth = True
    return o


def mesh_obj(name, verts, faces, m, sm=True):
    me = bpy.data.meshes.new(name); me.from_pydata(verts, [], faces); me.update(); me.materials.append(m)
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
    if sm:
        smooth(o)
    return o


def glass_mat(tint="FFFFFF", rough=0.03):
    name = f"reel_glass_{tint}_{rough}"
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m = bpy.data.materials.new(name); m.use_nodes = True; m["rxt_up"] = 1
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = kit.rgb(tint); b.inputs["Roughness"].default_value = rough
    b.inputs["Transmission Weight"].default_value = 1.0; b.inputs["IOR"].default_value = 1.35
    return m


def point(loc, watts, col, r=0.06):
    l = bpy.data.lights.new("p", "POINT"); l.energy = watts; l.color = kit.rgb(col)[:3]; l.shadow_soft_size = r
    o = bpy.data.objects.new("p", l); o.location = loc; bpy.context.scene.collection.objects.link(o)
    return o


def candle(loc, h=0.14, watts=1.5):
    x, y, z = loc
    kit.cyl((x, y, z + h / 2), 0.018, h, kit.mat("F1E7D2", 0.5), 12)
    o = kit.ball((x, y, z + h + 0.028), (0.011, 0.011, 0.028), kit.glow("FFB347", 26.0), 10)
    o.visible_shadow = o.visible_diffuse = False
    point((x, y - 0.02, z + h + 0.05), watts, "FFB060", 0.02)


def curtain(x0, x1, y, z0, z1, m, depth=0.09, pitch=0.34, seed=1):
    """A velvet drape in real folds, facing -y."""
    rng = random.Random(seed); nx = max(8, int((x1 - x0) / pitch * 10)); nz = 14
    ph = [rng.uniform(0, 6.28) for _ in range(3)]
    vs, fs = [], []
    for j in range(nz + 1):
        v = j / nz; z = z0 + (z1 - z0) * v
        for i in range(nx + 1):
            x = x0 + (x1 - x0) * i / nx
            a = x / pitch * math.tau
            d = math.sin(a + 0.5 * math.sin(x * 2.1 + ph[0]) + ph[1]) * depth * (1.15 - 0.35 * v) + math.sin(a * 0.43 + ph[2]) * depth * 0.45
            vs.append((x, y + d, z))
    for j in range(nz):
        for i in range(nx):
            k = j * (nx + 1) + i
            fs.append((k, k + 1, k + nx + 2, k + nx + 1))
    return mesh_obj("curtain", vs, fs, m)


def cloth_table(loc, r, h, m, folds=13, seed=1):
    """A round table under a cloth that falls almost to the floor in soft folds."""
    x, y, z = loc; n = 96; rng = random.Random(seed); ph = rng.uniform(0, 6.28)
    prof = [(0.0, h, 0), (r * 0.96, h, 0), (r, h - 0.012, 0), (r * 1.015, h - 0.06, 0.15), (r * 1.04, h * 0.6, 0.6),
            (r * 1.08, h * 0.25, 1.0), (r * 1.11, 0.03, 1.2)]
    vs, fs = [], []
    for pr, pz, k in prof:
        for i in range(n):
            a = i / n * math.tau
            q = pr * (1 + 0.075 * k * math.sin(a * folds + ph) + 0.02 * k * math.sin(a * 5 + ph * 2))
            vs.append((x + q * math.cos(a), y + q * math.sin(a), z + pz))
    for j in range(len(prof) - 1):
        for i in range(n):
            a, b = j * n + i, j * n + (i + 1) % n
            fs.append((a, a + n, b + n, b))
    return mesh_obj("cloth_table", vs, fs, m)


def copper_jug(h):
    """The water jug: hammered copper, so it reads against the silver coin and the white cloth."""
    o = L.prop("metal_jug", (0, 0, 0), h=h)
    o.material_slots[0].link = "OBJECT"; o.material_slots[0].material = photo.steel("C8683A", 0.24)
    return o


def bokeh(pts, col, r, strength):
    g = kit.glow(col, strength)
    out = []
    for p in pts:
        o = kit.ball(p, r, g, 8); o.visible_shadow = o.visible_diffuse = False
        out.append(o)
    return out


def slide(o, f0, f1, delta):
    """Moves o by delta, evenly, over frames f0..f1."""
    a = o.location.copy()
    for f in range(f0, f1 + 1, 2):
        kit.key(o, "location", f, a + Vector(delta) * ((f - f0) / (f1 - f0)))


def extrude(name, poly, y0, y1, m, bev=0.06, at=(0, 0, 0)):
    """A side profile [(x, z), ...] given thickness along y, with soft edges."""
    n = len(poly)
    vs = [(x + at[0], y0 + at[1], z + at[2]) for x, z in poly] + [(x + at[0], y1 + at[1], z + at[2]) for x, z in poly]
    fs = [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))] + [(i, i + n, (i + 1) % n + n, (i + 1) % n) for i in range(n)]
    o = mesh_obj(name, vs, fs, m, sm=False)
    bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(o.data); bm.free()
    if bev:
        md = o.modifiers.new("bevel", "BEVEL"); md.width = bev; md.segments = 3; md.limit_method = "ANGLE"
        smooth(o)
    return o


def limo(cx, cy, z=0.0):
    """A long black car side-on, nose to +x, its rear door standing open onto a warm cream cabin."""
    paint = kit.mat("07080D", 0.16, 0.55, coat=1.0)
    dark = kit.mat("03040A", 0.03, 0.7, coat=1.0)
    chrome = kit.mat("D5D9DE", 0.16, 1.0)
    tyre = kit.mat("0C0C0D", 0.8)
    leather = L.surface("brown_leather", 0.9, tint="D9B98A", keep=0.25)
    A = (cx, cy, z)
    W = 0.82
    # the body, leaving a real opening for the rear door (x -0.62 .. 0.42)
    extrude("car_sill", [(-2.45, .24), (2.4, .24), (2.45, .44), (-2.48, .44)], -W, W, paint, 0.05, A)
    extrude("car_front", [(0.42, .42), (2.42, .42), (2.48, .66), (2.34, .80), (1.35, .94), (0.42, .98)], -W, W, paint, 0.11, A)
    extrude("car_rear", [(-2.48, .42), (-0.62, .42), (-0.62, .99), (-1.9, 1.02), (-2.42, .92), (-2.52, .68)], -W, W, paint, 0.11, A)
    extrude("car_back", [(-0.62, .42), (0.42, .42), (0.42, .98), (-0.62, .98)], W - 0.12, W, paint, 0.02, A)
    extrude("car_roof", [(-1.42, 1.50), (-1.2, 1.62), (0.72, 1.62), (1.0, 1.50)], -W + 0.08, W - 0.08, paint, 0.07, A)
    extrude("car_win_r", [(-1.86, 1.0), (-0.68, 0.99), (-0.68, 1.52), (-1.38, 1.52)], -W + 0.07, W - 0.07, dark, 0.02, A)
    extrude("car_win_f", [(0.48, .98), (1.52, .93), (0.98, 1.52), (0.48, 1.52)], -W + 0.07, W - 0.07, dark, 0.02, A)
    for x in (-0.65, 0.45):
        extrude("car_pillar", [(x - .055, .95), (x + .055, .95), (x + .055, 1.54), (x - .055, 1.54)], -W + 0.04, -W + 0.12, paint, 0.02, A)
    # the cabin behind the open door
    kit.cube((cx - 0.1, cy + 0.42, z + 0.98), (1.02, 0.18, 0.9), leather, bev=0.08)
    for k in range(5):
        kit.cube((cx - 0.5 + k * 0.2, cy + 0.30, z + 0.98), (0.17, 0.1, 0.72), leather, bev=0.045)
    kit.cube((cx - 0.1, cy - 0.12, z + 0.55), (1.02, 0.9, 0.24), leather, bev=0.09)
    kit.cube((cx - 0.1, cy + 0.0, z + 0.43), (1.04, 1.5, 0.03), kit.mat("3A0D12", 0.95))
    kit.cube((cx - 0.1, cy - W + 0.02, z + 0.44), (1.04, 0.05, 0.035), chrome)
    point((cx - 0.1, cy - 0.28, z + 1.42), 16, "FFC27A", 0.08)
    kit.cube((cx - 0.1, cy + 0.05, z + 1.52), (0.5, 0.4, 0.02), kit.glow("FFD9A0", 5.0))
    # the open door, hinged at its front edge, swung out towards the pavement
    door = kit.empty((cx + 0.45, cy - W, z), "door"); door.rotation_euler.z = math.radians(68)
    parts = [extrude("door_low", [(-1.04, .30), (0.0, .30), (0.0, .98), (-1.04, .98)], -0.05, 0.03, paint, 0.035),
             extrude("door_trim", [(-0.98, .40), (-0.06, .40), (-0.06, .92), (-0.98, .92)], 0.03, 0.055, leather, 0.02),
             extrude("door_glass", [(-1.0, 1.0), (-0.04, 1.0), (-0.3, 1.48), (-0.94, 1.48)], -0.035, -0.02, dark, 0.0),
             kit.cube((-0.6, -0.02, 1.52), (0.82, 0.06, 0.06), paint),
             kit.cube((-0.99, -0.02, 1.24), (0.06, 0.06, 0.52), paint),
             kit.cube((-0.52, -0.065, 0.86), (0.9, 0.02, 0.022), chrome),
             kit.cube((-0.86, -0.075, 0.76), (0.2, 0.03, 0.035), chrome)]
    for p in parts:
        p.parent = door
    # wheels, chrome, lamps
    for x in (-1.72, 1.68):
        for sy in (-1, 1):
            kit.cyl((cx + x, cy + sy * (W - 0.05), z + 0.36), 0.40, 0.24, tyre, 40, (math.pi / 2, 0, 0), bev=0.06, smooth=True)
            kit.cyl((cx + x, cy + sy * (W + 0.08), z + 0.36), 0.23, 0.04, chrome, 32, (math.pi / 2, 0, 0), bev=0.012, smooth=True)
            kit.cyl((cx + x, cy + sy * (W + 0.11), z + 0.36), 0.07, 0.04, dark, 20, (math.pi / 2, 0, 0))
    for x0, x1 in ((-2.4, -0.62), (0.42, 2.4)):
        kit.cube((cx + (x0 + x1) / 2, cy - W - 0.006, z + 0.83), (x1 - x0, 0.016, 0.022), chrome)
        kit.cube((cx + (x0 + x1) / 2, cy - W - 0.006, z + 0.47), (x1 - x0, 0.016, 0.03), chrome)
    kit.cube((cx + 2.47, cy - 0.52, z + 0.63), (0.04, 0.3, 0.1), kit.glow("FFF3D8", 16.0))
    kit.cube((cx - 2.51, cy - 0.56, z + 0.72), (0.04, 0.24, 0.1), kit.glow("FF2A20", 8.0))


# ====================================================================== PLACE 1: the bus stop
if want("bus"):
    with D.place("bus", exposure=1.95):
        photo.light("night_lamps", sky=1.1, haze=0.0032, glow=("B07A98", 0.016))
        road = L.surface("asphalt_02", 3.4, tint="46484E", keep=.4, wet=0.95, relief=1.1)
        walk = L.surface("concrete_pavement", 2.6, tint="86827C", keep=.45, wet=0.65)
        kerb = L.surface("large_sandstone_blocks", 1.6, tint="77756F", keep=.3, wet=0.4)
        kit.plane((0, 15, -0.12), (90, 30), road)
        B = L._Boxes()
        B.box((0, -5.2, -0.07), (40, 13.2, 0.14), walk)
        B.box((0, 1.5, -0.075), (40, 0.22, 0.16), kerb)
        B.box((0, 10.6, -0.05), (50, 2.6, 0.14), walk)
        B.flush("bus_ground")
        for x in range(-9, 10, 3):
            photo.road_paint([(x, 6.0), (x + 1.6, 6.0)], w=.13, z=-0.114, wear=.65, seed=x + 20)
        # the far side of the street: shop fronts, fire escapes, towers behind
        for i, (x, w, h) in enumerate(((-15.5, 9, 17), (-6.4, 9, 14.5), (2.4, 8.4, 19), (11.2, 9, 15.5), (20.5, 9, 21))):
            nyc.block(x, 19.6, w, 16, h, "brick", seed=40 + i, lit=.5, shop=True, eye=(0, -3, 1.2), lod=0)
        nyc.towers(spots=[(-34, 150, 32, 30, 150, "stone"), (6, 190, 34, 30, 215, "stone"), (44, 165, 30, 28, 130, "glass")],
                   area=(-260, 260, 60, 520), n=45, seed=12, clear=((-30, 30, -20, 44),))
        nyc.tank((-6.4, 14.5, 14.5), 1.0)
        for x, col, col2, kind in ((-5.2, CYAN, PINK, "cup"), (4.9, PINK, VIOLET, "star"), (-1.4, AMBER, PINK, "wave")):
            photo.sign(kind, (x, 11.35, 3.6), (1.15, 1.05), (0, -1, 0), col, col2, 70)
        photo.neon([(-3.8, 11.4, 2.75), (0.9, 11.4, 2.75)], PINK, 40, out=(0, -0.15, 0))
        photo.neon([(1.6, 11.4, 2.95), (6.0, 11.4, 2.95)], CYAN, 40, out=(0, -0.15, 0))
        # the car that stops for Mr. Mehta
        limo(0.82, 2.3, -0.12)
        point((0.4, 1.0, 2.35), 26, "BFD8FF", 0.3)                        # a cool sheen along the black roof and bonnet
        point((2.3, 1.2, 1.25), 14, PINK, 0.2)
        # the bus shelter at the left
        iron = photo.plain("20242A", 0.4, 0.7)
        B = L._Boxes()
        for x in (-2.55, -1.12):
            for y in (-0.35, 0.95):
                B.box((x, y, 1.22), (0.07, 0.07, 2.44), iron)
        B.box((-1.84, 0.3, 2.47), (1.75, 1.6, 0.09), iron)
        B.box((-2.55, 0.3, 0.55), (0.05, 1.3, 0.06), iron)
        B.flush("shelter")
        kit.cube((-2.55, 0.3, 1.45), (0.025, 1.25, 1.6), glass_mat("BFD8E0", 0.08))
        kit.cube((-1.84, -0.5, 2.41), (1.6, 0.04, 0.03), kit.glow("BFE9FF", 6.0))
        point((-1.75, 0.15, 2.3), 14, "BFE4FF", 0.1)
        L.prop("painted_wooden_bench", (-1.86, 0.55, 0.0), rz=0.02)
        photo.sign("bars", (-1.9, 1.02, 1.6), (0.75, 1.0), (0, -1, 0), CYAN, VIOLET, 9, board="0E1424")
        # a bus-stop flag on its pole: a ring, no words
        kit.cyl((1.55, 0.95, 0.95), 0.035, 1.9, iron, 12)
        photo.sign("circle", (1.55, 0.92, 1.95), (0.34, 0.34), (0, -1, 0), AMBER, AMBER, 3, board="111118")      # below the type
        # the street lamp that keys the face, and the neon that rims it
        photo.post(2.55, 1.15, 4.2, reach=1.2, side=-1, watts=200, col="FFDDB8", angle=120)
        photo.lamp((-0.95, -2.4, 2.9), (-0.4, 0.2, 0.9), watts=85, col="FFD2A8", angle=55, r=0.08, hood=None, beam=0.2)
        point((-2.0, 0.2, 1.25), 16, PINK, 0.1)
        point((2.0, 0.7, 1.4), 20, CYAN, 0.1)
        # what nobody tidied
        L.prop("trashbag", (-3.05, 0.75, 0), rz=0.6); L.prop("metal_trash_can", (2.35, 0.55, 0), rz=0.4)
        L.prop("cardboard_box_01", (-2.2, -0.75, 0), rz=0.5); L.prop("fire_hydrant", (1.72, 1.15, 0), rz=0.3)
        L.prop("planter_box_01", (1.45, -1.25, 0), rz=-0.35); L.prop("shrub_04", (1.45, -1.25, 0.34), rz=0.3, s=0.7)
        L.prop("cardboard_box_01", (-0.98, 0.55, 0.0), rz=-0.3)
        photo.road_paint([(-2.4, -1.62), (2.4, -1.62)], w=.02, z=0.004, col="3A3836", wear=.2, seed=2)   # a drain slot in the pavement
        photo.litter((-3, 3, -3, 1.3), 140, z=0.006, kind="garden", seed=4)
        photo.wires([(-7, 9.5, 5.6), (7, 9.8, 5.9)], n=6, sag=0.4, seed=5)
        for x, col in ((2.2, "FF5DA8"), (-3.0, "4FD8FF")):               # the cold open: the rims flare and settle
            o = point((x, 2.0, 2.6), 0, col, 0.4)
            for f, e in ((1, 80), (4, 50), (7, 170), (19, 40), (34, 0)):
                o.data.energy = e; o.data.keyframe_insert("energy", frame=f)
        photo.air((0, 7, 2.6), (20, 18, 5.4), 0.012, motes=0, wisps=0.8)
        photo.steam((-3.3, 4.2, -0.1), h=2.8, r=0.35, seed=3)
        photo.rain(0.9)
        b1 = hero(loc=(-0.52, 0.1, 0), rz=0.08)
        b1.mood("worried", 1); b1.mood("shocked", F(2.3)); b1.mood("grin", F(2.85))
        b1.pose(1, F(2.3), bob=0.45, lean=-0.12)
        b1.pose(F(2.3), F(2.85), bob=0.2, lean=0.25)
        b1.pose(F(2.85), F(3.15), bob=0.6, wave=1.0)
        b1.walk_to(F(3.15), F(3.95), (0.3, 1.2))
        b1.pose(F(3.15), F(3.95), walk=1.0, bob=0.0)
        b1.finish(FRAMES)

# ====================================================================== PLACE 2: the back seat
if want("car"):
    with D.place("car", exposure=2.05, bounds=((-1.2, -2.5, 0), (1.2, 0.95, 2.1))):
        photo.light("night_lamps", sky=0.8, haze=0.001, glow=("7A6AA8", 0.03))
        leather = L.surface("brown_leather", 0.7, tint="A8744C", keep=0.25, coat=0.15)
        trim = L.surface("dark_wood", 0.8, tint="5A2E18", keep=0.4, coat=0.6)
        liner = L.surface("velour_velvet", 0.8, tint="2A2430", keep=0.2)
        chrome = kit.mat("D5D9DE", 0.18, 1.0)
        B = L._Boxes()
        B.box((0, -0.65, -0.05), (2.5, 3.4, 0.1), L.surface("dirty_carpet", 1.0, tint="3A1418"))
        B.box((0, -0.65, 2.14), (2.5, 3.4, 0.1), liner)
        # the back wall with its window
        B.box((0, 1.02, 0.55), (2.5, 0.14, 1.1), liner)
        B.box((0, 1.02, 2.12), (2.5, 0.14, 0.1), liner)
        for x in (-1.16, 1.16):
            B.box((x, 1.02, 1.59), (0.18, 0.14, 0.98), liner)
        # side walls, each with a window
        for s in (-1, 1):
            B.box((s * 1.3, -0.65, 0.46), (0.14, 3.4, 0.92), leather)
            B.box((s * 1.3, -0.65, 1.95), (0.14, 3.4, 0.4), liner)
            B.box((s * 1.3, 0.86, 1.33), (0.14, 0.38, 0.86), liner)
            B.box((s * 1.3, -1.65, 1.33), (0.14, 1.4, 0.86), liner)
            B.box((s * 1.19, -0.65, 0.95), (0.1, 3.4, 0.07), trim)
            B.box((s * 1.21, -0.65, 0.62), (0.03, 3.0, 0.03), chrome)
        B.flush("cabin")
        for x in (-1.07, 0.0, 1.07):
            kit.cube((x, 1.02, 1.59), (0.03, 0.16, 0.98), chrome)
        for z in (1.11, 2.06):
            kit.cube((0, 0.94, z), (2.17, 0.035, 0.035), chrome)
        for s in (-1, 1):
            for z in (0.92, 1.75):
                kit.cube((s * 1.22, -0.14, z), (0.035, 1.64, 0.035), chrome)
        # channel-stitched seat: backrest, cushion, headrests, armrests
        seam = kit.mat("4A2A18", 0.7)
        for x in (-0.66, 0.0, 0.66):
            kit.cube((x, 0.76, 0.83), (0.645, 0.24, 0.72), leather, bev=0.09)
            kit.cube((x, 0.30, 0.40), (0.645, 0.92, 0.28), leather, bev=0.07)
            for dx in (-0.2, 0.2):
                kit.cube((x + dx, 0.637, 0.83), (0.008, 0.006, 0.56), seam)
                kit.cube((x + dx, 0.30, 0.541), (0.008, 0.74, 0.004), seam)
        for x in (-0.68, 0.68):
            kit.cube((x, 0.76, 1.3), (0.44, 0.18, 0.2), leather, bev=0.085)
        kit.cube((0, -0.165, 0.50), (1.96, 0.012, 0.012), seam)
        # the footwell's own warm strip
        photo.neon([(-0.95, -0.2, 0.2), (0.95, -0.2, 0.2)], AMBER, 2.5, r=0.006, out=(0, -0.12, 0))
        kit.cube((0, 0.28, 0.13), (2.1, 0.92, 0.24), trim, bev=0.03)
        for x in (-1.06, 1.06):
            kit.cube((x, 0.18, 0.68), (0.2, 0.9, 0.2), leather, bev=0.08)
        # a little bar by the window
        kit.cube((0.94, -0.3, 0.72), (0.4, 0.42, 0.06), trim, bev=0.02)
        photo.vessel("bottle", (1.02, -0.22, 0.75), photo.plain("1E4A32", 0.06), s=1.0)
        photo.vessel("tumbler", (0.86, -0.36, 0.75), glass_mat(), s=1.0)
        photo.vessel("tumbler", (0.9, -0.2, 0.75), glass_mat(), s=1.0)
        L.prop("brass_vase_02", (-1.0, -0.15, 0.78), s=0.6)
        # the front seat's headrest, close to the lens
        kit.cube((-0.86, -1.28, 0.62), (0.52, 0.2, 0.52), leather, bev=0.09)
        for x in (-0.98, -0.74):
            kit.cyl((x, -1.28, 0.92), 0.018, 0.14, chrome, 10)
        kit.cube((-0.86, -1.28, 1.02), (0.36, 0.17, 0.2), leather, bev=0.08)
        # warm strips along the roof, a reading lamp
        for s in (-1, 1):
            photo.neon([(s * 1.17, -1.5, 2.04), (s * 1.17, 0.9, 2.04)], AMBER, 5, r=0.008, out=(-s * 0.08, 0, -0.04))
        photo.neon([(-1.0, 0.92, 1.99), (1.0, 0.92, 1.99)], PINK, 2.5, r=0.007, out=(0, -0.08, -0.02))
        photo.lamp((0.55, -1.0, 2.0), (0.0, 0.3, 0.9), watts=15, col="FFD2A0", angle=80, r=0.07, hood=None)
        # the city going by: lights behind the back window and past both side windows
        rng = random.Random(9)
        for col, st in ((AMBER, 9.0), (PINK, 9.0), (CYAN, 8.0), ("FFF1DC", 7.0), ("FF3A22", 6.0)):
            for o in bokeh([(rng.uniform(-2.4, 4.6), rng.uniform(2.4, 5.5), rng.uniform(1.2, 2.8)) for _ in range(20)], col, 0.038, st):
                slide(o, F(3.3), F(5.9), (-2.0, 0, 0))
            for s in (-1, 1):
                for o in bokeh([(s * rng.uniform(2.0, 3.6), rng.uniform(-0.5, 6.0), rng.uniform(0.8, 2.3)) for _ in range(6)], col, 0.04, st):
                    slide(o, F(3.3), F(5.9), (0, -4.0, 0))
        for i in range(7):
            x = -2.6 + i * 0.85
            kit.cube((x, 6.6, 1.3 + rng.uniform(-0.2, 0.5)), (0.72, 0.4, 2.0), L.surface("concrete_wall_008", 2.0, tint="1A1826"))
        # neon passing the windows paints the coin's edges
        for s, col, start, watts in ((-1, PINK, -0.7, 30), (1, CYAN, 0.9, 16)):
            o = point((s * 1.45, start, 1.5), watts, col, 0.12)
            for t, y in ((3.3, start), (4.5, -start), (5.9, start * 0.6)):
                kit.key(o, "location", F(t), (s * 1.45, y, 1.5))
        b2 = hero(loc=(-0.3, 0.34, 0.24), rz=0.14)
        b2.mood("grin", 1); b2.mood("sleepy", F(4.25)); b2.mood("happy", F(5.15))
        b2.pose(1, F(4.25), bob=0.35, lean=0.0)
        b2.pose(F(4.25), F(6.0), bob=0.2, lean=0.28, cheer=0.06)
        b2.finish(FRAMES)

# ====================================================================== PLACE 3: the hotel suite
if want("suite"):
    with D.place("suite", exposure=1.85, bounds=((-2.6, -3.3, 0), (2.6, 2.5, 3.2))):
        photo.light("night_lamps", sky=1.0, haze=0.0022, glow=("8A78B8", 0.03))
        photo.room(width=5.4, depth=2.6, height=3.3, back=3.5, wall=("painted_plaster_wall", "6E4A58"),
                   floor=("herringbone_parquet", "8A5A36"), ceiling="D8CCBC", windows=((0, 0.1, 1.65, 3.3, 2.55),), bars=None, floor_size=1.4, polish=0.25)
        nyc.towers(spots=[(-22, 95, 22, 22, 74, "stone"), (16, 130, 26, 24, 98, "glass"), (-3, 170, 30, 28, 118, "stone")],
                   area=(-220, 220, 40, 420), n=110, h=(30, 120), seed=21, z=-44, streets=2500, eye=(0, 0, 1.5))
        brass = photo.steel("B8873A", 0.22)
        for x in (-1.55, -0.55, 0.65, 1.75):                     # the window's brass mullions
            kit.cube((x, 2.68, 1.65), (0.045, 0.06, 2.55), brass)
        kit.cube((0.1, 2.68, 2.35), (3.3, 0.06, 0.04), brass)
        velvet = L.surface("velour_velvet", 1.0, tint="1D5A52", keep=0.15, sheen=0.5)
        curtain(-2.35, -1.35, 2.42, 0.0, 3.3, velvet, seed=2)
        curtain(1.55, 2.55, 2.42, 0.0, 3.3, velvet, seed=3)
        B = L._Boxes(); gold = photo.steel("C79A45", 0.3)
        B.box((0, 2.34, 3.02), (5.4, 0.14, 0.16), velvet); B.box((0, 2.27, 2.93), (5.4, 0.03, 0.025), gold)
        B.flush("pelmet")
        linen = L.surface("rough_linen", 0.5, tint="F1EADD", keep=0.1, sheen=0.3)
        cloth_table((0.05, -0.02, 0), 0.6, 0.66, linen, seed=4)
        top = 0.66
        photo.vessel("thali", (0.16, -0.22, top), gold, s=0.95)
        L.prop("croissant", (0.13, -0.25, top + 0.012), rz=0.5, s=1.2)
        L.prop("food_apple_01", (0.25, -0.16, top + 0.012), s=0.9)
        photo.vessel("bowl", (-0.22, -0.3, top), gold, s=1.4)
        L.prop("lemon", (-0.22, -0.3, top + 0.04))
        L.prop("food_pomegranate_01", (-0.4, -0.08, top), s=0.9)
        dome = kit.ball((0.46, -0.1, top + 0.005), (0.15, 0.15, 0.13), photo.steel("D8D6D0", 0.14), 32)      # a silver cloche
        kit.ball((0.46, -0.1, top + 0.145), 0.022, brass, 12)
        photo.vessel("thali", (0.46, -0.1, top), photo.steel(), s=1.25)
        photo.vessel("tumbler", (0.1, 0.34, top), glass_mat("D8F0FF"), s=1.7)    # the glass being filled
        candle((-0.3, 0.2, top), 0.17, 1.6); candle((0.56, 0.2, top), 0.12, 1.3)
        L.prop("Chandelier_01", (0.05, 0.7, 2.28), h=0.85)
        for dx, dy in ((-0.22, 0), (0.22, 0), (0, -0.22), (0, 0.22)):
            photo.bulb((0.05 + dx, 0.7 + dy, 2.52), watts=4.5, col="FFC583", r=0.025)
        L.prop("ArmChair_01", (1.25, 1.55, 0), rz=-0.55, tint="8A2A36")
        L.prop("ClassicConsole_01", (-1.95, 1.9, 0), rz=0.35)
        L.prop("brass_vase_01", (-2.2, 1.82, 0.9), s=0.9); L.prop("mantel_clock_01", (-1.8, 1.98, 0.9), rz=0.3)
        L.prop("potted_plant_01", (2.05, 1.6, 0), rz=0.6)
        L.prop("pachira_aquatica_01", (-1.75, 0.85, 0), rz=1.2, s=0.7)
        L.prop("fancy_picture_frame_02", (-2.62, 0.7, 1.45), rz=math.pi / 2, s=1.1)
        L.prop("vintage_oil_lamp", (-1.55, 1.85, 0.9), s=0.8)
        point((-1.55, 1.75, 1.6), 9, "FFB060", 0.08)
        L.prop("wooden_stool_01", (1.6, 0.3, 0.0), rz=-0.5)
        photo.lamp((-1.2, -1.7, 2.6), (0.05, 0.5, 0.8), watts=30, col="FFD2A0", angle=70, r=0.08, hood=None, beam=0)
        photo.lamp((1.9, -0.2, 2.5), (0.5, 0.6, 0.9), watts=14, col="FFAA66", angle=70, r=0.08, hood=None, beam=0)
        photo.sign("wave", (-2.3, 2.52, 2.25), (0.55, 0.45), (0, -1, 0), PINK, VIOLET, 5)
        point((2.2, 1.9, 2.0), 22, CYAN, 0.2)
        point((-2.2, 0.9, 1.7), 16, PINK, 0.2)
        photo.air((0, 0.9, 1.6), (5.2, 4, 3.2), 0.014, motes=0, wisps=0.5)

        b3 = hero(loc=(0.74, 0.66, 0.04), rz=-0.12)
        b3.mood("grin", 1); b3.mood("happy", F(6.55)); b3.mood("grin", F(7.15))
        b3.pose(1, F(6.55), bob=0.9, cheer=0.12)
        b3.pose(F(6.55), F(8.2), bob=0.45, lean=-0.18)
        b3.finish(FRAMES)
        m3 = mehta(loc=(-0.95, 0.66, 0.0), rz=-0.3)
        m3.mood("happy", 1); m3.mood("wink", F(7.25))
        m3.pose(1, FRAMES, bob=0.15, point=1.0, lean=0.1)
        m3.finish(FRAMES)
        # the jug in his hand, tipped over the glass, and the water
        S.frame_set(F(6.6))
        bpy.context.view_layer.update()
        arm = m3.arms[1]
        # the arm lifts well above the cloth, so the hand, the jug and the pour are all in view
        aim = arm.parent.matrix_world.to_3x3().inverted() @ Vector((0.68, -0.45, 0.62))
        bend = Vector((0, 0, -1)).rotation_difference(aim.normalized()).to_euler()
        for fc in film._fcurves(arm.animation_data.action):
            if fc.data_path == "rotation_euler":
                for kp in fc.keyframe_points:
                    kp.co.y = bend[fc.array_index]; kp.handle_left.y = kp.handle_right.y = bend[fc.array_index]
                fc.update()
        S.frame_set(F(6.6))
        bpy.context.view_layer.update()
        hand = arm.matrix_world @ Vector((0, -0.02, -0.66))
        reach = Vector((0.1, 0.34, 0)) - Vector((hand.x, hand.y, 0)); reach.normalize()
        jq = Quaternion(UP.cross(reach).normalized(), math.radians(62))
        jug = copper_jug(0.38)
        jm = Matrix.LocRotScale(hand + reach * 0.04 + jq @ Vector((0, 0, -0.17)), jq, jug.scale.copy())
        jug.parent = m3.root; jug.matrix_parent_inverse = m3.root.matrix_world.inverted(); jug.matrix_basis = jm
        lip = hand + reach * 0.04 + jq @ Vector((0, 0, 0.18)) + reach * 0.04
        water = photo.plain("CFEFFF", 0.05)
        water.node_tree.nodes["Principled BSDF"].inputs["Emission Color"].default_value = kit.rgb("BFE6FF")
        water.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = 0.8
        end = Vector((0.1, 0.34, top + 0.05))
        mid = lip.lerp(end, 0.4) + reach * 0.04
        stream = kit.tube([lip, mid, end], 0.022, water, "water")
        print("JUG", tuple(round(v, 2) for v in hand), "LIP", tuple(round(v, 2) for v in lip), flush=True)

# ====================================================================== PLACE 4: the gala
if want("gala"):
    with D.place("gala", exposure=1.9, bounds=((-4.0, -6.2, 0), (4.0, 3.4, 5.0))):
        photo.light("night_lamps", sky=0.7, haze=0.002, glow=("705080", 0.012))
        marble = L.surface("marble_01", 2.2, tint="4A3A3E", keep=0.5, wet=0.45)
        gold = photo.steel("C79A45", 0.28)
        kit.plane((0, -1.5, 0), (9, 11), marble)
        kit.plane((0, -1.0, 0.004), (1.5, 6.4), L.surface("dirty_carpet", 0.8, tint="7A1220"))
        velvet = L.surface("velour_velvet", 1.2, tint="8A1426", keep=0.12, sheen=0.55)
        curtain(-4.1, -0.95, 3.0, 0, 4.6, velvet, depth=0.12, pitch=0.42, seed=5)
        curtain(0.95, 1.45, 3.05, 0, 4.6, velvet, depth=0.11, pitch=0.36, seed=6)
        curtain(2.75, 4.1, 3.0, 0, 4.6, velvet, depth=0.12, pitch=0.42, seed=8)
        curtain(-1.05, 1.05, 3.28, 0, 4.6, L.surface("velour_velvet", 1.2, tint="4A0A1C", keep=0.1, sheen=0.5), depth=0.07, pitch=0.3, seed=7)
        curtain(1.35, 2.85, 3.06, 2.45, 4.6, velvet, depth=0.09, pitch=0.3, seed=9)
        B = L._Boxes()
        B.box((0, 2.82, 3.45), (8.4, 0.16, 0.4), velvet)
        for z in (3.24, 3.64):
            B.box((0, 2.73, z), (8.4, 0.04, 0.035), gold)
        for x in (-2.55, -0.98, 0.98):                                    # gilt pilasters
            B.box((x, 2.82, 1.62), (0.16, 0.12, 3.24), gold); B.box((x, 2.8, 0.14), (0.28, 0.18, 0.28), gold); B.box((x, 2.8, 3.18), (0.28, 0.18, 0.12), gold)
        for x in (1.52, 2.68):                                            # the way out
            B.box((x, 2.98, 1.2), (0.12, 0.2, 2.4), gold)
        B.box((2.1, 2.98, 2.42), (1.28, 0.2, 0.12), gold)
        B.flush("gala_gilt")
        # through the open door: the wet night he could run into
        kit.plane((2.1, 4.6, 1.3), (2.6, 2.8), L.surface("brick_wall_10", 1.6, tint="2A3050"), rot=(math.pi / 2, 0, 0))
        photo.neon([(1.75, 4.45, 1.55), (2.55, 4.45, 1.55)], CYAN, 22, out=(0, -0.2, 0))
        photo.neon([(1.85, 4.44, 1.0), (1.85, 4.44, 1.35)], PINK, 8, out=(0, -0.2, 0))
        kit.plane((2.1, 3.75, 0.01), (1.2, 1.7), L.surface("asphalt_02", 2.0, tint="3A3E4A", wet=0.95))
        kit.cube((2.1, 2.9, 2.58), (0.42, 0.05, 0.14), kit.glow("2BE08A", 5.0))
        point((2.1, 2.7, 2.35), 7, "3BE69A", 0.08)
        kit.cube((2.66, 2.55, 1.18), (0.06, 0.85, 2.34), L.surface("dark_wood", 1.0, tint="3A1C10", coat=0.5))
        # the charity's neon heart and the lights round the stage
        photo.sign("heart", (0.0, 2.95, 2.45), (0.9, 0.8), (0, -1, 0), PINK, AMBER, 30, board="2A0610")
        photo.sign("star", (-1.75, 2.72, 2.4), (0.45, 0.45), (0, -1, 0), AMBER, AMBER, 7, board="2A0610")
        for x, y, z, h in ((-1.7, 1.6, 2.65, 0.8), (1.75, 1.2, 2.75, 0.8), (-0.1, 2.0, 3.05, 0.95)):
            L.prop("Chandelier_01", (x, y, z), h=h)
            kit.cyl((x, y, z + h + 0.5), 0.008, 1.0, gold, 8)
            for dx, dy in ((-0.2, 0), (0.2, 0), (0, -0.2), (0, 0.2)):
                photo.bulb((x + dx, y + dy, z + h * 0.34), watts=3.2, col="FFC583", r=0.022)
        for k in range(7):
            photo.bulb((-2.4 + k * 0.8, 2.66, 3.12 - 0.12 * math.sin(k / 6 * math.pi)), watts=1.1, col="FFC070", r=0.028)
        # guests' tables, candle-lit, and their chairs
        linen = L.surface("rough_linen", 0.5, tint="E9E2D6", keep=0.1, sheen=0.3)
        for i, (x, y) in enumerate(((-2.0, 0.6), (2.05, -0.2), (-2.35, -2.0), (2.45, -2.4), (-2.1, 2.0))):
            cloth_table((x, y, 0), 0.55, 0.62, linen, seed=20 + i)
            candle((x - 0.1, y, 0.62), 0.16, 2.0); candle((x + 0.14, y - 0.08, 0.62), 0.11, 1.0)
            photo.vessel("tumbler", (x + 0.22, y - 0.2, 0.62), gold, s=1.3); photo.vessel("tumbler", (x - 0.25, y - 0.12, 0.62), gold, s=1.3)
            photo.vessel("thali", (x + 0.02, y - 0.3, 0.62), photo.steel("E2DED4", 0.2), s=0.9)
            L.prop("brass_vase_02", (x + 0.02, y + 0.15, 0.62), s=0.55)
            if i != 0:                                                    # that side stays open: it is Mehta's
                L.prop("dining_chair_02", (x + (0.5 if x < 0 else -0.5), y - 0.55, 0), rz=(0.7 if x < 0 else -0.7) + math.pi)
            L.prop("dining_chair_02", (x + (-0.6 if x < 0 else 0.6), y + 0.3, 0), rz=1.5 if x < 0 else -1.5)
        L.prop("potted_plant_01", (-2.9, 2.55, 0), rz=0.4); L.prop("potted_plant_02", (3.1, 2.4, 0), rz=0.9)
        L.prop("painted_wooden_cabinet", (-1.75, 2.55, 0), tint="4A2418")
        L.prop("brass_vase_01", (-1.95, 2.45, 1.2), s=0.8); L.prop("brass_goblets", (-1.55, 2.45, 1.2), s=0.8)
        # the microphone meant for Mr. Mehta
        chrome = kit.mat("B9BEC6", 0.22, 1.0)
        kit.cyl((0.56, -0.28, 0.012), 0.16, 0.024, chrome, 28)
        kit.cyl((0.56, -0.28, 0.29), 0.012, 0.58, chrome, 10)
        photo.cable([(0.56, -0.28, 0.57), (0.42, -0.3, 0.63)], 0.011, sag=0, m=chrome)
        kit.ball((0.4, -0.3, 0.64), 0.05, kit.mat("15151A", 0.35, 0.6), 16)
        # light: one spot on him, warm on the face, pink and blue on the edges, haze for the beam
        photo.lamp((0.05, -0.7, 3.9), (0.02, 0.22, 0.7), watts=150, col="FFE3BC", angle=30, r=0.05, hood=None, beam=1.6)
        photo.lamp((-1.3, -2.3, 2.4), (0.0, 0.3, 0.9), watts=30, col="FFD0A0", angle=55, r=0.09, hood=None, beam=0)
        photo.lamp((-0.2, -0.8, 2.9), (-1.25, 1.05, 0.9), watts=30, col="D8E4FF", angle=36, r=0.07, hood=None, beam=0)
        point((1.55, 1.3, 1.6), 24, CYAN, 0.15)
        point((-1.9, 1.5, 1.9), 26, PINK, 0.15)
        photo.air((0, 0.4, 2.0), (7.6, 5.6, 4.0), 0.018, motes=0, wisps=0.6)

        b4 = hero(loc=(0.0, 0.22, 0), rz=0.04)
        b4.mood("happy", 1); b4.mood("shocked", F(8.35)); b4.mood("worried", F(9.6))
        b4.mood("worried", F(11.25)); b4.mood("happy", F(12.3)); b4.mood("shocked", F(13.95))
        b4.pose(1, F(8.35), bob=0.6)
        b4.pose(F(8.35), F(9.6), bob=0.15, lean=-0.1)
        b4.pose(F(9.6), F(10.25), bob=0.1, lean=0.55)        # looks at the door
        b4.pose(F(10.25), F(11.25), bob=0.1, lean=-0.2)
        b4.pose(F(11.25), F(12.6), bob=0.25, hold=0.35)
        b4.pose(F(12.6), FRAMES, bob=0.45)
        b4.finish(FRAMES)
        m4 = mehta(loc=(-1.22, 1.05, 0.0), rz=0.22)
        m4.mood("happy", 1); m4.mood("smug", F(10.0)); m4.mood("grin", F(13.9))
        m4.pose(1, F(13.55), bob=0.2, hold=0.95)
        m4.pose(F(13.55), FRAMES, bob=0.4, hold=0.95, lean=0.12)
        m4.finish(FRAMES)
        # he cradles the jug in front of him: the right arm reaches forward and in, all night
        arm = m4.arms[1]
        bend = Vector((0, 0, -1)).rotation_difference(Vector((-0.26, -0.7, -0.6)).normalized()).to_euler()
        for fc in film._fcurves(arm.animation_data.action):
            if fc.data_path == "rotation_euler":
                for kp in fc.keyframe_points:
                    kp.co.y = bend[fc.array_index]; kp.handle_left.y = kp.handle_right.y = bend[fc.array_index]
                fc.update()
        S.frame_set(F(13.6))
        bpy.context.view_layer.update()
        hand = arm.matrix_world @ Vector((0, -0.02, -0.66))
        jug = copper_jug(0.4)
        jm = Matrix.LocRotScale(hand + Vector((0.09, -0.02, -0.33)), Quaternion(UP, 0.3), jug.scale.copy())
        jug.parent = m4.root; jug.matrix_parent_inverse = m4.root.matrix_world.inverted(); jug.matrix_basis = jm

# ====================================================================== SHOTS
if not ONLY:
    D.shot(0.0, 2.25, "bus", b1, size="wide", angle="low", pos=(0.1, -3.95, 0.62), look=(-0.06, 0.3, 1.7), lens=32,
           move="dolly_in", amount=0.5, open="snap", note="hook: a broke man in the rain and a waiting car")
    D.shot(2.25, 3.6, "bus", b1, size="medium", angle="eye", pos=(-1.05, -4.05, 1.05), look=(0.15, 0.8, 1.6), lens=36,
           move="arc_left", amount=0.6, note="he says haan and heads for the door")
    D.shot(3.6, 5.6, "car", b2, size="medium", angle="eye", pos=(0.45, -2.42, 1.45), look=(0.02, 0.3, 1.38), lens=26,
           move="dolly_in", amount=0.7, into="push", note="the warm seat he wanted")
    D.shot(5.6, 7.75, "suite", b3, size="full", angle="eye", pos=(-0.14, -3.05, 1.45), look=(-0.06, 0.5, 1.64), lens=26.5,
           move="dolly_in", amount=0.45, into="whip_right", note="dinner, and the man pouring water (the clue)")
    D.shot(7.75, 9.55, "gala", b4, size="wide", angle="low", pos=(0.35, -4.2, 0.9), look=(0.05, 0.4, 1.72), lens=30,
           move="crane_down", amount=0.55, into="whip_left", note="the whole hall turns to him")
    D.shot(9.55, 11.25, "gala", b4, size="close", angle="eye", pos=(-1.05, -3.0, 1.15), look=(0.42, 0.6, 1.42), lens=38,
           move="dolly_in", amount=0.55, note="run (the open door) or confess")
    D.shot(11.25, 13.55, "gala", b4, size="medium", angle="low", pos=(0.75, -2.9, 0.72), look=(-0.04, 0.3, 1.45), lens=36,
           move="arc_right", amount=0.5, note="he tells the truth")
    D.shot(13.55, 16.0, "gala", m4, size="close", angle="eye", pos=(-1.3, -2.38, 1.05), look=(-1.07, 1.0, 1.31), lens=40,
           move="dolly_in", amount=0.4, into="smash", note="the real Mehta, the jug still in his hand")
    D.finish()     # its hook is the one coin burst and ring; the style's pink/cyan rim flare is keyed in the bus place
else:
    # partial builds: one plain camera per built place for quick looks
    name = ONLY.split(",")[0]
    subj = {"bus": "b1", "car": "b2", "suite": "b3", "gala": "b4"}[name]
    cams = {"bus": ((0.12, -4.15, 0.62), (-0.05, 0.3, 1.72), 31), "car": ((0.24, -1.9, 1.18), (0.0, 0.25, 1.42), 30),
            "suite": ((-0.16, -2.95, 1.42), (-0.12, 0.5, 1.62), 29), "gala": ((0.35, -4.2, 0.9), (0.05, 0.4, 1.72), 30)}
    p, t, ln = cams[name]
    D.hook()
    D.shot(0.0, 16.0, name, globals()[subj], size="medium", pos=p, look=t, lens=ln, open="none")
    D.finish()

# ====================================================================== TEXT
ov = Overlay(S)
ov.text("He answered to", "line", 1, F(2.25), y=0.15)
ov.text("the wrong name. Once.", "line", F(0.6), F(2.25), y=0.235, hi="wrong name.", maxw=0.81)
ov.text("Has:", "label", F(0.95), F(3.5), y=0.335, x=-0.25, maxw=0.42, color="mint")
ov.text("₹40 bus fare", "label", F(0.95), F(3.5), y=0.39, x=-0.25, maxw=0.42, color="mint")
ov.text("They see:", "label", F(1.5), F(3.5), y=0.335, x=0.25, maxw=0.42, color="coral")
ov.text("a rich man", "label", F(1.5), F(3.5), y=0.39, x=0.25, maxw=0.42, color="coral")
ov.text("\"Mr. Mehta?\"", "line", F(2.3), F(3.65), y=0.17)
ov.text("\"Haan!\"", "hero", F(2.75), F(3.65), y=0.253, color="gold", pop="slam")
ov.text("A warm seat.", "line", F(3.7), F(5.5), y=0.18, hi="warm")
ov.text("A hot dinner.", "line", F(5.55), F(7.8), y=0.17, hi="hot")
ov.text("A kind water man.", "line", F(6.05), F(7.8), y=0.255, hi="water man.")
ov.text("\"Your school pledge,", "label", F(7.8), F(9.55), y=0.15)
ov.text("₹3,00,000", "hero", F(8.15), F(9.55), y=0.235, color="gold", pop="slam")
ov.text("Mr. Mehta?\"", "label", F(8.75), F(9.55), y=0.32)
ov.text("Run?", "line", F(9.55), F(11.2), y=0.155, x=0.23, maxw=0.4)
ov.text("keep the night", "label", F(9.55), F(11.2), y=0.23, x=0.23, maxw=0.4, color="mint")
ov.text("Confess?", "line", F(9.85), F(11.2), y=0.155, x=-0.23, maxw=0.44, color="gold")
ov.text("lose it all", "label", F(9.85), F(11.2), y=0.23, x=-0.23, maxw=0.42)
ov.text("\"I'm not Mehta.", "line", F(11.25), F(13.5), y=0.17)
ov.text("I can teach Saturdays.\"", "line", F(11.9), F(13.5), y=0.255, hi="Saturdays.")
ov.text("\"That pledge I believe,\"", "line", F(13.55), None, y=0.17, maxw=0.81)
ov.text("says the real Mehta.", "line", F(14.2), None, y=0.255, hi="real Mehta.", maxw=0.81)

render.run(S, ov, render.cli())
