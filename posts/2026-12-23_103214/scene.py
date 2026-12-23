"""RXT Reel: RED FLAG, GREEN FLAG, "My landlord returned WHAT?" Style: Retro 90s TV (Realistic).

A myth-vs-fact round about a landlord at move-out, taped like a 90s TV show. Four places:
  flat    a sitcom set of Buddy's rented flat on moving day: the cracked wall, the broken window, boxes
  stage   the red flag / green flag verdict floor: one giant waving flag, colour walls, two exhibit plinths
  suite   the edit suite: the move-in photo blown up on an easel and on a wall of monitors
  nature  a nature-documentary set: the landlord sits in a giant nest behind a velvet rope

No readable writing anywhere in the sets: every word is overlay text from meta.json.
The move-in photo (movein.png) is rendered by this script from the flat set itself, before the boxes came
and before the window broke, with the wall crack already there.
"""
import os, sys, math, random
SKILL = os.environ.get("STYLE_SKILL", os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, SKILL)
import bpy, bmesh
from mathutils import Vector, Matrix
import kit, photo, render, film
import tv
import setlib as L
from buddy import Buddy
from typography import Overlay, inr

HERE = os.path.dirname(os.path.abspath(__file__))
PHOTO = os.path.join(HERE, "movein.png")
FRAMES = 744                # round(24.8 * 30)
F = film.Director.frame     # seconds -> 1-based frame

# ---- the money, computed ----
DEPOSIT, WINDOW, POWER = 30000, 900, 1100
BACK = DEPOSIT - WINDOW - POWER
assert (inr(DEPOSIT), inr(WINDOW), inr(POWER), inr(WINDOW + POWER), inr(BACK)) == ("₹30,000", "₹900", "₹1,100", "₹2,000", "₹28,000")

RED, GREEN, AMBER_F = "D8101C", "0FA848", "D99A12"


# =====================================================================================================
# small builders
# =====================================================================================================
def box(c, s, m, rz=0.0, rot=None, bev=0.006):
    p = tv.Part("box"); p.box((0, 0, 0), s, m, bev=bev)
    return p.done(c, rot or (0, 0, rz))


def poly(name, pts, m):
    me = bpy.data.meshes.new(name); me.from_pydata(pts, [], [tuple(range(len(pts)))]); me.materials.append(m)
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
    return o


def rod(a, b, r, m, seg=10):
    p = tv.Part("rod"); p.cyl(a, b, r, m, seg=seg)
    return p.done()


def keyed_colour(m, socket_path, states):
    """Keys a colour socket: states = [(frame, hex)], each held until the next."""
    fr = [f for f, _ in states]
    for i in range(3):
        tv.keys(m.node_tree, socket_path, fr, [kit.rgb(c)[i] for _, c in states], i, "CONSTANT")


def state_glow(name, states, strength):
    m = bpy.data.materials.new("glow_state_" + name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    e = nt.nodes.new("ShaderNodeEmission"); e.inputs["Strength"].default_value = strength
    o = nt.nodes.new("ShaderNodeOutputMaterial"); nt.links.new(e.outputs[0], o.inputs["Surface"])
    kit.no_light_sampling(m)
    keyed_colour(m, f'nodes["{e.name}"].inputs["Color"].default_value', states)
    return m


def state_cloth(name, states, glow=0.012):
    """Satin flag cloth that changes colour with the verdict."""
    m = bpy.data.materials.new("state_cloth_" + name); m.use_nodes = True; m["rxt_up"] = 1
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Roughness"].default_value = 0.55; b.inputs["Sheen Weight"].default_value = 0.35
    b.inputs["Specular IOR Level"].default_value = 0.25
    b.inputs["Emission Strength"].default_value = glow
    kit.no_light_sampling(m)
    for sock in ("Base Color", "Emission Color"):
        keyed_colour(m, f'nodes["{b.name}"].inputs["{sock}"].default_value', states)
    return m


def state_light(loc, target, watts, states, size=0.6):
    o = kit.area("state_light", loc, target, watts, "FFFFFF", size)
    fr = [f for f, _ in states]
    for i in range(3):
        tv.keys(o.data, "color", fr, [kit.rgb(c)[i] for _, c in states], i, "CONSTANT")
    o.visible_camera = False
    return o


def move_to(b, f, xyz, rz=None):
    """The character is somewhere else from frame f on (used across a cut)."""
    old = b.g.location.copy()
    if f > 1:
        kit.key(b.g, "location", f - 1, old)
    kit.key(b.g, "location", f, Vector(xyz))
    if rz is not None:
        kit.key(b.g, "rotation_euler", f - 1 if f > 1 else 1, b.g.rotation_euler.copy())
        kit.key(b.g, "rotation_euler", f, (0, 0, rz))


# ---- the landlord's things (accessories only: the coin's shape and face are never touched) ----
def tie(b):
    red = photo.plain("7A0F2A", 0.35); white = photo.plain("F1EEE6", 0.6); y = -0.245
    parts = [poly("knot", [(-0.1, y, -0.66), (0.1, y, -0.66), (0.06, y, -0.8), (-0.06, y, -0.8)], red),
             poly("blade", [(-0.06, y, -0.8), (0.06, y, -0.8), (0.14, y, -1.06), (0.0, y, -1.2), (-0.14, y, -1.06)], red)]
    for s in (-1, 1):
        parts.append(poly("collar", [(s * 0.08, y - 0.004, -0.64), (s * 0.34, y - 0.004, -0.6), (s * 0.18, y - 0.004, -0.83)], white))
    for p in parts:
        p.parent = b.root


def envelope(b):
    """A fat brown envelope clutched to the tummy, tied with red string."""
    root = kit.empty((0.56, -0.46, -0.72), "envelope"); root.parent = b.root; root.scale = (1.2, 1.2, 1.2)
    kraft = photo.plain("9A6A34", 0.75); dark = photo.plain("7A5028", 0.75); string = photo.plain("B0161C", 0.5)
    ps = [box((0, 0, 0), (0.72, 0.14, 0.48), kraft, bev=0.04),
          poly("flap", [(-0.35, -0.075, 0.23), (0.35, -0.075, 0.23), (0.0, -0.075, -0.03)], dark),
          box((0.0, -0.082, 0.0), (0.035, 0.008, 0.49), string),
          box((0.0, -0.084, -0.02), (0.74, 0.008, 0.03), string)]
    for p in ps:
        p.parent = root
    return root


def bill_sheet(b):
    """The list of cuts: a sheet on a board with two ruled entries and a total line (no letters)."""
    root = kit.empty((0.5, -0.5, -0.58), "sheet"); root.parent = b.root; root.rotation_euler = (0, 0.12, 0)
    board = photo.plain("5A3A1E", 0.5); paper = photo.plain("F4F1E6", 0.7); ink = photo.plain("3A3A44", 0.8)
    ps = [box((0, 0, 0), (0.62, 0.05, 0.82), board), box((0, -0.032, -0.02), (0.54, 0.008, 0.72), paper),
          box((0, -0.04, 0.38), (0.22, 0.02, 0.07), photo.plain("B8BCC2", 0.3, 0.9))]
    for z, w in ((0.2, 0.36), (0.06, 0.3), (-0.18, 0.4)):
        ps.append(box((-0.22 + w / 2, -0.04, z), (w, 0.004, 0.04), ink, bev=0))
    ps.append(box((0.0, -0.04, -0.08), (0.46, 0.004, 0.014), ink, bev=0))
    for p in ps:
        p.parent = root
    return root


def notes(b):
    """Plain paper notes (no artwork) fanned out of the envelope."""
    root = kit.empty((0.56, -0.4, -0.34), "notes"); root.parent = b.root
    for k, col in enumerate(("D9A9C9", "C3B7E8", "D9A9C9", "C3B7E8", "D9A9C9")):
        a = (k - 2) * 0.2
        n = box((0.16 * (k - 2), -0.01 * k, 0.06 - 0.02 * abs(k - 2)), (0.24, 0.012, 0.5), photo.plain(col, 0.65), rot=(0, a, 0))
        n.parent = root
    return root


def foil_burst(f0, f1, n=170, seed=21):
    """A party popper of foil for the green verdict: big strips that pop up and flutter down (all keyed)."""
    r = random.Random(seed)
    mats = [photo.plain(c, 0.16, 1.0) for c in ("D9A425", "E8ECF0", "C2185B", "1E9BC4", "3CFF8A")]
    meshes = []
    for m in mats:
        me = bpy.data.meshes.new("foil"); me.from_pydata([(-0.042, -0.019, 0), (0.042, -0.019, 0), (0.042, 0.019, 0), (-0.042, 0.019, 0)], [], [(0, 1, 2, 3)])
        me.materials.append(m); meshes.append(me)
    for i in range(n):
        o = bpy.data.objects.new("foil", meshes[i % len(meshes)]); bpy.context.scene.collection.objects.link(o)
        side = -1 if i % 2 else 1
        start = Vector((side * r.uniform(1.0, 1.4), r.uniform(0.4, 1.6), r.uniform(0.3, 0.6)))
        peak = Vector((r.uniform(-1.3, 1.3), r.uniform(0.2, 3.0), r.uniform(1.9, 3.7)))
        fall = r.uniform(0.010, 0.022); phase = r.uniform(0, 6.3); spin = (r.uniform(-0.4, 0.4), r.uniform(-0.4, 0.4), r.uniform(-0.3, 0.3))
        rise = r.randint(10, 17)
        for f in range(f0, f1 + 1, 2):
            t = f - f0
            if t <= rise:
                u = 1 - (1 - t / rise) ** 2
                p = start.lerp(peak, u)
            else:
                p = peak + Vector((0.09 * math.sin((t - rise) * 0.19 + phase), 0, -fall * (t - rise)))
                p.z = max(p.z, 0.31)
            o.location = p; o.keyframe_insert("location", frame=f)
            o.rotation_euler = (spin[0] * t + phase, spin[1] * t, spin[2] * t); o.keyframe_insert("rotation_euler", frame=f)
        kit.show_between(o, f0)


def hero(loc, **kw):            # Buddy, the tenant: the same in every place
    return Buddy(loc=loc, hat="beanie", seed=3, **{"scale": 0.62, **kw})


def lord(loc, **kw):            # the landlord: a silver coin in a tie
    b = Buddy(loc=loc, metal="silver", seed=5, **{"scale": 0.62, **kw})
    tie(b)
    return b


# =====================================================================================================
# the flat set (also the subject of the move-in photo)
# =====================================================================================================
WY = 4.4                                        # the back wall of the flat


def crack():
    m = photo.plain("24160E", 0.9)
    main = [(0.16, 3.12), (0.30, 2.93), (0.25, 2.76), (0.46, 2.55), (0.39, 2.36), (0.58, 2.18), (0.55, 2.02), (0.72, 1.82), (0.70, 1.66)]
    for i, (a, b) in enumerate(zip(main, main[1:])):
        rod((a[0], WY - 0.012, a[1]), (b[0], WY - 0.012, b[1]), 0.022 - i * 0.0018, m)
    for br in ([(0.30, 2.93), (0.45, 2.88), (0.52, 2.95)], [(0.46, 2.55), (0.30, 2.42), (0.19, 2.45)], [(0.58, 2.18), (0.77, 2.15), (0.86, 2.02)]):
        for a, b in zip(br, br[1:]):
            rod((a[0], WY - 0.01, a[1]), (b[0], WY - 0.01, b[1]), 0.009, m)


def window(broken):
    wx, wz, ww, wh = -1.22, 1.9, 1.24, 1.16
    frame = L.surface("wood_peeling_paint_weathered", 1.0, tint="EDE6D6", keep=0.3)
    L.view("wide_street_01", (wx, WY + 0.55, wz), (ww * 1.04, wh * 1.04), strength=0.5 if broken else 0.9)
    for dx in (-ww / 2, 0.0, ww / 2):
        box((wx + dx, WY - 0.05, wz), (0.075, 0.1, wh + 0.07), frame)
    for dz in (-wh / 2, wh / 2):
        box((wx, WY - 0.065, wz + dz), (ww + 0.09, 0.11, 0.08), frame)
    box((wx, WY - 0.11, wz - wh / 2 - 0.05), (ww + 0.26, 0.24, 0.05), L.surface("dark_wood", 1.2))
    glass = L._glass_clear()
    poly("pane_r", [(wx + 0.03, WY - 0.04, wz - wh / 2), (wx + ww / 2, WY - 0.04, wz - wh / 2), (wx + ww / 2, WY - 0.04, wz + wh / 2), (wx + 0.03, WY - 0.04, wz + wh / 2)], glass)
    if not broken:
        poly("pane_l", [(wx - ww / 2, WY - 0.04, wz - wh / 2), (wx - 0.03, WY - 0.04, wz - wh / 2), (wx - 0.03, WY - 0.04, wz + wh / 2), (wx - ww / 2, WY - 0.04, wz + wh / 2)], glass)
        return
    # the left pane is smashed: a dark hole, shards still in the frame, cracks running out from it
    cx, cz = wx - 0.31, wz + 0.04
    shard = photo.plain("BFE3EA", 0.04, 0.6)
    hole = photo.plain("07090C", 0.9)
    r = random.Random(11); ring = []
    for k in range(13):
        a = k * math.tau / 13; rr = (0.27 if k % 2 == 0 else 0.13) * r.uniform(0.8, 1.15)
        ring.append((cx + rr * math.cos(a), cz + rr * 1.15 * math.sin(a)))
    poly("hole", [(x, WY - 0.052, z) for x, z in ring], hole)
    white = photo.plain("F4FBFF", 0.25)
    x0, x1, z0, z1 = wx - ww / 2 + 0.04, wx - 0.04, wz - wh / 2 + 0.04, wz + wh / 2 - 0.04
    for k, (x, z) in enumerate(ring[::2]):
        a = math.atan2(z - cz, x - cx)
        ex, ez = min(max(cx + math.cos(a) * 0.7, x0), x1), min(max(cz + math.sin(a) * 0.7, z0), z1)
        rod((x, WY - 0.058, z), (ex, WY - 0.058, ez), 0.0065, white)
    for (ax, az), (bx, bz), (tx, tz) in (((x0, z0), (x0 + 0.2, z0), (x0 + 0.05, z0 + 0.27)), ((x1 - 0.22, z0), (x1, z0), (x1, z0 + 0.2)),
                                        ((x0, z1), (x0, z1 - 0.3), (x0 + 0.2, z1))):
        poly("shard", [(ax, WY - 0.062, az), (bx, WY - 0.062, bz), (tx, WY - 0.062, tz)], shard)


def flat_walls(tall=3.45, broken=True, moved=True):
    wall = L.surface("yellow_plaster", 2.2, tint="D89A4E", keep=0.3, dirt=0.3)
    side = L.surface("painted_plaster_wall", 2.2, tint="2E7F86", keep=0.25, dirt=0.3)
    trim = L.surface("dark_wood", 1.3)
    wx, wz, ww, wh = -1.22, 1.9, 1.24, 1.16
    for x0, x1, z0, z1 in ((-2.6, wx - ww / 2, 0, tall), (wx + ww / 2, 1.28, 0, tall), (wx - ww / 2, wx + ww / 2, 0, wz - wh / 2),
                           (wx - ww / 2, wx + ww / 2, wz + wh / 2, tall), (1.28, 2.22, 2.28, tall), (2.22, 2.7, 0, tall)):
        box(((x0 + x1) / 2, WY + 0.06, (z0 + z1) / 2), (x1 - x0, 0.12, z1 - z0), wall, bev=0)
    for s in (-1, 1):
        box((s * 2.66, WY - 0.75, tall / 2), (0.1, 1.6, tall), side)
    for x0, x1 in ((-2.6, 1.28), (2.22, 2.7)):
        box(((x0 + x1) / 2, WY - 0.02, 0.09), (x1 - x0, 0.05, 0.18), trim)
        box(((x0 + x1) / 2, WY - 0.02, tall), (x1 - x0, 0.09, 0.09), trim)
    # the door: frame, the landing beyond, the leaf swung open
    for x in (1.28, 2.22):
        box((x, WY - 0.03, 1.14), (0.1, 0.16, 2.28), trim)
    box((1.75, WY - 0.03, 2.31), (1.04, 0.16, 0.1), trim)
    box((1.75, WY + 0.6, 1.2), (1.3, 0.05, 2.5), L.surface("worn_plaster_wall", 2.0, tint="8A7A66"))
    leaf = L.surface("weathered_brown_planks", 1.2, tint="1F6670", keep=0.3)
    box((2.3, WY - 0.45, 1.12), (0.06, 0.9, 2.2), leaf)
    kit.ball((2.25, WY - 0.82, 1.05), 0.045, photo.plain("C9A24A", 0.25, 1.0))
    # pale squares where pictures used to hang, each with its nail
    pale = photo.plain("EBC58A", 0.75)
    for x, z, w, h in (((-0.33, 2.2, 0.44, 0.56), (1.02, 2.62, 0.34, 0.28), (-2.2, 2.3, 0.42, 0.5)) if moved else ()):
        box((x, WY - 0.002, z), (w, 0.004, h), pale, bev=0)
        kit.ball((x, WY - 0.012, z + h / 2 + 0.05), 0.014, photo.plain("202022", 0.4, 0.8))
    crack()
    window(broken)


def flat_floor():
    wood = L.surface("wood_floor_worn", 2.0, tint="A8713F", keep=0.55, rough=-0.15, coat=0.25)
    box((0.05, 2.1, 0.05), (5.35, 4.8, 0.1), wood, bev=0.01)
    box((0.05, -0.31, 0.05), (5.4, 0.04, 0.11), photo.plain("B98A3A", 0.25, 1.0))


def flat_set():
    tv.hall(tape=False)
    tv.marks((-0.9, -0.75), (0.8, -0.9))
    flat_floor(); flat_walls()
    Z = 0.1
    box((0.1, 1.9, Z + 0.006), (2.5, 2.0, 0.012), L.surface("floral_jacquard", 1.1, tint="8E1F33", keep=0.3, sheen=0.5), rz=0.06, bev=0)
    # packed boxes, taped shut
    tape_m = photo.plain("C9A86A", 0.3)
    def carton(x, y, z, s, rz):
        o = L.prop("cardboard_box_01", (x, y, z), rz=rz, s=s)
        w, d, h = L.size("cardboard_box_01")
        box((x, y, z + h * s + 0.004), (0.07, d * s * 0.98, 0.006), tape_m, rz=rz, bev=0)
        return h * s
    for x, y, n, s in ((-1.85, 3.0, 3, 1.75), (-1.55, 2.1, 1, 1.6), (1.85, 2.6, 2, 1.7), (-2.15, 1.5, 2, 1.5), (1.95, 1.4, 1, 1.5), (-0.55, 3.85, 2, 1.25)):
        z = Z; r = random.Random(int((x + 5) * 100 + y * 7))
        for k in range(n):
            z += carton(x + r.uniform(-0.05, 0.05), y + r.uniform(-0.05, 0.05), z, s * (1 - 0.1 * k), r.uniform(-0.35, 0.35))
    L.prop("vintage_suitcase", (1.32, 3.85, Z), rz=-0.3, s=1.15)
    L.prop("potted_plant_01", (-2.25, 3.95, Z), s=1.15)
    L.prop("potted_plant_02", (2.3, 3.0, Z), s=0.9)
    L.prop("football", (-1.0, 3.55, Z), rz=0.7, s=0.8)
    L.prop("wooden_broom", (2.42, 4.2, Z), rz=0.0)
    L.prop("wooden_bucket_01", (2.2, 3.85, Z))
    L.prop("wall_clock", (-2.05, WY - 0.02, 2.9), s=1.2)
    L.prop("painted_wooden_chair_01", (-1.05, 3.6, Z), rz=0.5)
    L.prop("desk_lamp_arm_01", (-1.9, 3.0, 1.55), rz=0.8, s=0.55)
    # a rolled rug against the wall, shards of glass on the floor under the window
    rod((0.82, 4.15, Z + 0.12), (1.2, 4.3, Z + 1.55), 0.12, L.surface("dirty_carpet", 1.0, tint="2D5C8A", keep=0.2), seg=20)
    r = random.Random(5); g = photo.plain("CDEFF4", 0.03, 0.7)
    for k in range(14):
        x, y = r.uniform(-1.7, -0.75), r.uniform(3.45, 4.15)
        poly("glass", [(x, y, Z + 0.008), (x + r.uniform(0.04, 0.1), y + r.uniform(-0.03, 0.04), Z + 0.012), (x + r.uniform(0, 0.05), y + r.uniform(0.04, 0.09), Z + 0.008)], g)
    # a ceiling fan on its rod, the string of the set's bulbs along the top of the walls
    L.prop("ceiling_fan", (0.25, 3.1, 3.35), s=0.9)
    rod((0.25, 3.1, 3.7), (0.25, 3.1, tv.GRID), 0.02, photo.plain("3A3D3C", 0.4, 0.7))
    tv.bulbs([(1.2, WY - 0.13, 0.25 + k * 0.19) for k in range(12)] + [(2.3, WY - 0.13, 0.25 + k * 0.19) for k in range(12)]
             + [(1.2 + k * 0.1833, WY - 0.13, 2.45) for k in range(7)], r=0.026, chase=24)
    tv.rig(at=(0.0, 1.8), back=("FFB03A", "FFE2BC", "FF7A55", "FFB03A"), watts=130, key=215, fill=80,
           dress=(tv.HOT, tv.AMBER, tv.HOT, tv.PINK, tv.HOT, tv.AMBER, tv.HOT, tv.CYAN, tv.HOT))
    tv.wash((-2.4, 2.4, 4.45), (-1.6, 4.4, 1.8), 45, "FFD9A8", 75)
    tv.wash((2.4, 2.4, 4.45), (1.4, 4.4, 1.8), 45, "FFC48A", 75)
    tv.studio_camera((-1.85, -0.35, 0), -0.55)
    L.prop("flood_lights", (2.75, 0.7, 0), rz=2.4, s=0.9)
    tv.air(0.010)


def make_photo():
    """The move-in day snapshot: the same wall, bare, the window whole, the crack already there."""
    kit.reset(seed=4)
    S = render.setup(frames=1, samples=48, res=(800, 600))
    S.render.resolution_x, S.render.resolution_y = 800, 600
    S.render.use_motion_blur = False
    w = bpy.data.worlds.new("w"); S.world = w; w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = (0.5, 0.48, 0.45, 1)
    w.node_tree.nodes["Background"].inputs[1].default_value = 0.5
    flat_walls(tall=5.0, broken=False, moved=False); flat_floor()
    kit.area("flash", (0.3, -0.9, 2.5), (0.1, 4.4, 1.9), 150, "FFF2DE", 1.2)
    kit.area("sun", (-2.3, 2.2, 3.6), (0.2, 4.2, 1.6), 45, "FFD9A0", 0.8)
    cam = bpy.data.cameras.new("c"); cam.lens = 38; cam.sensor_width = 36; cam.sensor_fit = "HORIZONTAL"
    c = bpy.data.objects.new("c", cam); S.collection.objects.link(c); S.camera = c
    c.location = (0.1, -1.2, 2.1); c.rotation_euler = (math.pi / 2, 0, 0)
    S.view_settings.exposure = 0.0
    S.render.filepath = PHOTO
    bpy.ops.render.render(write_still=True)
    print("MOVEIN PHOTO written", flush=True)


if not os.path.exists(PHOTO):
    make_photo()

# =====================================================================================================
kit.reset(seed=2312)
random.seed(2312)
S = render.setup(frames=FRAMES)
tv.look()
D = film.Director(S, FRAMES)

# ---------------------------------------------------------------- PLACE 1: the flat, moving day
with D.place("flat", exposure=1.85, bounds=((-2.9, -4.6, 0), (3.0, 4.25, 4.6))):
    flat_set()
    b1 = hero((-0.26, 1.6, 0.1))
    b1.mood("shocked", 1); b1.mood("worried", F(2.35)); b1.mood("sad", F(3.9))
    b1.pose(1, F(2.3), bob=0.9, cheer=0.18)
    b1.pose(F(2.3) + 1, FRAMES, bob=0.45, lean=-0.15)
    l1 = lord((0.78, 3.1, 0.1), rz=-0.12)
    env1 = envelope(l1)
    l1.mood("happy", 1)
    l1.pose(1, F(2.2), bob=0.5)
    l1.walk_to(F(2.4), F(4.2), (0.66, 2.55))
    l1.pose(F(2.4), F(4.2), walk=1.0, bob=0.2)
    l1.pose(F(4.2) + 1, FRAMES, bob=0.6)
    b1.finish(FRAMES); l1.finish(FRAMES)

# ---------------------------------------------------------------- PLACE 2: the verdict stage
STATES = [(1, RED), (F(12.0), RED), (F(14.95), AMBER_F), (F(18.65), GREEN)]
with D.place("stage", exposure=1.45, bounds=tv.BOUNDS):
    tv.hall()
    level = tv.stage((0.0, 2.45), radii=(2.25, 1.9), side="1B0F38", top="B9B2C6")
    Z = level(0.0, 2.0)
    # a wall of colour panels that take the verdict, with chrome mullions and round lamps between
    panel = state_glow("panel", [(f, {RED: "7A0610", AMBER_F: "7A4A06", GREEN: "046A2A"}[c]) for f, c in STATES], 0.22)
    bright = state_glow("strip", [(f, {RED: "FF2A2A", AMBER_F: "FFB020", GREEN: "1CFF74"}[c]) for f, c in STATES], 3.2)
    chrome = photo.plain("B9BEC6", 0.22, 1.0)
    for i in range(-3, 4):
        x = i * 0.86
        box((x, 5.6, 2.35), (0.74, 0.08, 4.1), panel)
        box((x + 0.43, 5.52, 2.35), (0.07, 0.07, 4.2), chrome)
        box((x, 5.54, 0.42), (0.6, 0.03, 0.06), bright, bev=0)
        box((x, 5.54, 4.2), (0.6, 0.03, 0.06), bright, bev=0)
    tv.bulbs([(x * 0.19, 5.45, 4.46) for x in range(-16, 17)], r=0.04, chase=18)
    # THE FLAG: one huge one, on a chrome pole, rippling
    pole = (-1.22, 3.85)
    rod((pole[0], pole[1], 0.0), (pole[0], pole[1], 3.5), 0.04, chrome, seg=16)
    kit.ball((pole[0], pole[1], 3.57), 0.085, photo.plain("D9A425", 0.2, 1.0))
    box((pole[0], pole[1], Z + 0.06), (0.34, 0.34, 0.12), photo.plain("1A1A1E", 0.4, 0.6))
    nx, nz, W, H, z0 = 44, 18, 2.25, 1.45, 1.93
    verts = [(pole[0] + 0.04 + W * i / (nx - 1), pole[1], z0 + H * j / (nz - 1) - 0.1 * (i / (nx - 1)) ** 2) for j in range(nz) for i in range(nx)]
    faces = [(j * nx + i, j * nx + i + 1, (j + 1) * nx + i + 1, (j + 1) * nx + i) for j in range(nz - 1) for i in range(nx - 1)]
    me = bpy.data.meshes.new("flag"); me.from_pydata(verts, [], faces)
    me.polygons.foreach_set("use_smooth", [True] * len(faces)); me.materials.append(state_cloth("flag", STATES))
    flag = bpy.data.objects.new("flag", me); bpy.context.scene.collection.objects.link(flag)
    flag.shape_key_add(name="Basis")
    waves = []
    for name, fn in (("s", math.sin), ("c", math.cos)):
        k = flag.shape_key_add(name=name); k.slider_min = -1.0
        for i_, v in enumerate(verts):
            u = (i_ % nx) / (nx - 1); vv = (i_ // nx) / (nz - 1)
            k.data[i_].co = Vector(v) + Vector((0, 0.27 * u ** 0.7 * fn(math.tau * 2.3 * u + vv * 1.6), 0.06 * u * fn(math.tau * 2.3 * u + 0.6)))
        waves.append(k)
    for f in range(1, FRAMES + 1, 2):
        w = math.tau * f / 30 * 0.95
        waves[0].value = math.cos(w); waves[0].keyframe_insert("value", frame=f)
        waves[1].value = -math.sin(w); waves[1].keyframe_insert("value", frame=f)
    # side rows of televisions, neon stars, pedestals with the two exhibits
    tv.tv_wall((-2.25, 4.55), 1, 3, ("bars", tv.LIVE, "grid"), rz=0.35)
    tv.tv_wall((2.2, 4.55), 1, 3, (tv.LIVE, "snow", "bars"), rz=-0.35)
    def star(cx, cz, r, col):
        pts = [(cx + (r if k % 2 == 0 else r * 0.45) * math.sin(k * math.pi / 5), 5.45, cz + (r if k % 2 == 0 else r * 0.45) * math.cos(k * math.pi / 5)) for k in range(11)]
        tv.neon(pts, col, 14)
    star(1.45, 3.3, 0.36, tv.AMBER); star(2.3, 2.45, 0.2, tv.CYAN); star(-2.2, 3.2, 0.24, tv.PINK)
    plinth_top = []
    before_exhibits = set(bpy.data.objects)
    for px in (-0.78, 0.78):
        zz = level(px, 1.35)
        rod((px, 1.35, zz), (px, 1.35, zz + 0.5), 0.25, photo.plain("E9E4F0", 0.18), seg=48)
        rod((px, 1.35, zz + 0.5), (px, 1.35, zz + 0.54), 0.3, photo.plain("C9A24A", 0.22, 1.0), seg=48)
        kit.tube([(px + 0.265 * math.cos(k * math.tau / 24), 1.35 + 0.265 * math.sin(k * math.tau / 24), zz + 0.43) for k in range(25)],
                 0.01, kit.glow("FFE2B0", 4.0))
        plinth_top.append(zz + 0.54)
    # exhibit 1: the broken window pane in its wooden frame, the football that did it
    zt = plinth_top[0]; wood = L.surface("wood_peeling_paint_weathered", 0.8, tint="EDE6D6", keep=0.3, coords="object")
    for dx in (-0.25, 0.25):
        box((-0.78 + dx, 1.35, zt + 0.3), (0.06, 0.06, 0.6), wood)
    for dz in (0.03, 0.57):
        box((-0.78, 1.34, zt + dz), (0.57, 0.066, 0.066), wood)
    pane = photo.plain("5E93A8", 0.06, 0.55)
    poly("expane", [(-1.0, 1.36, zt + 0.06), (-0.56, 1.36, zt + 0.06), (-0.56, 1.36, zt + 0.54), (-1.0, 1.36, zt + 0.54)], pane)
    cx, cz = -0.8, zt + 0.33; r = random.Random(8)
    star_pts = []
    for k in range(17):
        rr = (0.15 if k % 2 == 0 else 0.065) * r.uniform(0.65, 1.2); a = k * math.tau / 17
        star_pts.append((cx + rr * math.cos(a), cz + rr * 1.1 * math.sin(a)))
    poly("exhole", [(x, 1.35, z) for x, z in star_pts], photo.plain("07090C", 0.9))
    clamp = lambda x, z: (min(max(x, -0.99), -0.57), 1.34, min(max(z, zt + 0.07), zt + 0.53))
    white = photo.plain("F4FBFF", 0.2)
    for x, z in star_pts[::2]:                                  # crooked cracks running out to the frame
        a = math.atan2(z - cz, x - cx); mid = clamp(x + 0.08 * math.cos(a + r.uniform(-0.6, 0.6)), z + 0.08 * math.sin(a + r.uniform(-0.6, 0.6)))
        rod((x, 1.34, z), mid, 0.0042, white)
        rod(mid, clamp(cx + 0.34 * math.cos(a + r.uniform(-0.25, 0.25)), cz + 0.34 * math.sin(a + r.uniform(-0.25, 0.25))), 0.003, white)
    L.prop("football", (-0.6, 1.18, zt), rz=0.4, s=0.42)
    # exhibit 2: the electricity meter and the bill, a bare bulb burning on top
    zt = plinth_top[1]
    L.prop("power_box_01", (0.74, 1.4, zt), rz=0.0, s=1.05)
    paper = photo.plain("F4F1E6", 0.7); ink = photo.plain("3A3A44", 0.8)
    box((0.93, 1.13, zt + 0.17), (0.2, 0.012, 0.32), paper, rot=(-0.12, 0.08, -0.1))
    for k in range(5):
        box((0.92, 1.12, zt + 0.24 - k * 0.035), (0.14 - 0.03 * (k % 2), 0.004, 0.007), ink, rot=(-0.12, 0.08, -0.1), bev=0)
    box((0.928, 1.115, zt + 0.29), (0.16, 0.004, 0.035), photo.plain("1F8A5B", 0.5), rot=(-0.12, 0.08, -0.1), bev=0)
    kit.ball((0.6, 1.2, zt + 0.1), 0.055, kit.glow("FFD27A", 7.0))
    rod((0.6, 1.2, zt), (0.6, 1.2, zt + 0.055), 0.028, photo.plain("8C8E90", 0.3, 1.0))
    tv.point((0.6, 1.1, zt + 0.14), 2.5, "FFD27A", 0.06)
    for o in set(bpy.data.objects) - before_exhibits:   # the exhibits are wheeled on only when the cuts are listed
        kit.show_between(o, F(14.95), F(18.65))        # and off again for the verdict, so both faces are clear
    tv.rig(at=(0.0, 2.0), back=(tv.PINK, "FFE2BC", tv.CYAN, tv.VIOLET), watts=135, key=185, fill=70)
    state_light((-2.4, 1.4, 3.0), (0.0, 2.4, 1.0), 30, [(f, {RED: "FF3030", AMBER_F: "FFC060", GREEN: "30FF80"}[c]) for f, c in STATES])
    state_light((2.4, 3.2, 2.8), (0.0, 2.4, 0.8), 45, [(f, {RED: "FF3030", AMBER_F: "FFC060", GREEN: "30FF80"}[c]) for f, c in STATES])
    tv.studio_camera((1.9, -0.45, 0), 0.6)
    tv.mirror_ball((1.3, 3.6, 3.85), r=0.22)
    tv.confetti(at=(0.0, 1.9), level=level, start=F(17.3), end=F(21.3), n=420, lying=500, keep=(0.0, 1.9))
    foil_burst(F(18.65), F(21.3))
    tv.air(0.011)

    b2 = hero((-0.34, 1.9, Z))
    l2 = lord((0.72, 2.7, level(0.72, 2.7)), rz=-0.2)
    env2 = envelope(l2); sheet = bill_sheet(l2); cash = notes(l2)
    # the myth: Buddy droops while the landlord hugs the envelope behind him
    b2.mood("sad", 1); l2.mood("smug", 1)
    b2.pose(1, F(11.9), bob=0.3, lean=-0.4)
    l2.pose(1, F(11.9), bob=0.6, hold=0.8)
    # the cut: the landlord steps up with the list
    move_to(b2, F(11.9), (-0.55, 1.85, level(-0.55, 1.85)))
    move_to(l2, F(11.9), (0.52, 1.95, level(0.52, 1.95)))
    b2.mood("shocked", F(12.0)); l2.mood("happy", F(11.9))
    b2.pose(F(11.9) + 1, F(13.3), bob=0.7, cheer=0.15)
    l2.pose(F(11.9) + 1, F(14.9), bob=0.35, hold=0.9)
    b2.mood("worried", F(13.3))
    b2.pose(F(13.3) + 1, F(14.9), bob=0.5, lean=0.35)
    # the exhibits: Buddy stands behind them, sheepish
    move_to(b2, F(14.95), (-0.12, 2.45, level(-0.12, 2.45)))
    move_to(l2, F(14.95), (1.75, 3.1, level(1.75, 3.1)))
    b2.mood("worried", F(14.95)); b2.mood("sad", F(15.9)); b2.mood("bored", F(17.6))
    move_to(b2, F(16.65), (0.1, 2.5, level(0.1, 2.5)))
    b2.pose(F(14.95), F(18.6), bob=0.35, lean=-0.2)
    l2.pose(F(14.95), F(18.6), bob=0.4)
    # green: the envelope comes over, Buddy jumps
    move_to(b2, F(18.65), (-0.48, 1.8, level(-0.48, 1.8)))
    move_to(l2, F(18.65), (0.55, 2.05, level(0.55, 2.05)))
    b2.mood("grin", F(18.65)); l2.mood("happy", F(18.65)); l2.mood("wink", F(19.9))
    b2.pose(F(18.65) + 1, FRAMES, bob=0.8, cheer=1.0)
    l2.pose(F(18.65) + 1, FRAMES, bob=0.6, hold=0.9)
    b2.hop(F(18.75), 0.55); b2.hop(F(19.7), 0.35)
    kit.show_between(env2, 1, F(11.9)); kit.show_between(sheet, F(11.9), F(14.95)); kit.show_between(cash, F(18.65))
    env3 = envelope(l2); kit.show_between(env3, F(18.65))
    b2.finish(FRAMES); l2.finish(FRAMES)

# ---------------------------------------------------------------- PLACE 3: the edit suite
with D.place("suite", exposure=1.9, bounds=tv.BOUNDS):
    tv.hall(floor="14161E")
    navy = photo.plain("121A3A", 0.2)
    tv.flats(-2.4, 2.4, 5.0, 3.6, 5, "121A3A", 0.2)
    tv.tv_wall((0.0, 4.15), 4, 3, (PHOTO, "bars", PHOTO, "grid", "snow", PHOTO, "bars", PHOTO, PHOTO, "grid", PHOTO, "snow"), z=0.3, watts=0.8)
    for s in (-1, 1):
        a, b_ = sorted((s * 1.65, s * 2.3)); tv.lightbox(a, b_, 0.4, 3.0, 4.9, "6FA8FF", 9, power=0.22)
        tv.wash((s * 3.4, 3.2, 4.45), (s * 2.6, 5.0, 1.6), 40, "5A78FF", 75)
    tv.neon([(-1.55, 4.92, 3.45), (1.55, 4.92, 3.45)], tv.CYAN, 18)
    # THE PHOTO: a huge glossy print of move-in day on an easel, lit from above
    pw, ph, pz, py = 1.5, 1.125, 1.66, 3.0
    pm = bpy.data.materials.new("movein_print"); pm.use_nodes = True; pm["rxt_up"] = 1
    nt = pm.node_tree; bs = nt.nodes["Principled BSDF"]
    tx = nt.nodes.new("ShaderNodeTexImage"); tx.image = bpy.data.images.load(PHOTO); tx.extension = "EXTEND"
    nt.links.new(tx.outputs["Color"], bs.inputs["Base Color"]); nt.links.new(tx.outputs["Color"], bs.inputs["Emission Color"])
    bs.inputs["Emission Strength"].default_value = 0.07; bs.inputs["Roughness"].default_value = 0.35
    me = bpy.data.meshes.new("print"); me.from_pydata([(-pw / 2, py, pz), (pw / 2, py, pz), (pw / 2, py, pz + ph), (-pw / 2, py, pz + ph)], [], [(0, 1, 2, 3)])
    uv = me.uv_layers.new(name="UVMap")
    for i, c in enumerate(((0, 0), (1, 0), (1, 1), (0, 1))):
        uv.data[i].uv = c
    me.materials.append(pm); bpy.context.scene.collection.objects.link(bpy.data.objects.new("print", me))
    box((0, py + 0.022, pz + ph / 2 - 0.05), (pw + 0.12, 0.03, ph + 0.22), photo.plain("F2EFE6", 0.45))
    steel = photo.plain("7C8088", 0.3, 0.9)
    for s in (-1, 1):
        rod((s * 0.55, py + 0.06, pz - 0.08), (s * 0.85, py - 0.1, 0.0), 0.022, steel)
    rod((0, py + 0.06, pz + ph), (0, py + 0.55, 0.0), 0.022, steel)
    box((0, py - 0.03, pz - 0.14), (pw + 0.2, 0.09, 0.04), steel)
    photo.lamp((0.35, 1.5, 4.2), (0.0, py, pz + ph / 2), watts=38, col="FFF0DA", angle=30, r=0.08, hood=None, beam=0.3)
    # the ring that finds the crack, keyed on as it is named
    ux, uz = 0.566, 0.563
    ring = [((ux - 0.5) * pw + 0.17 * math.cos(k * math.tau / 40), py - 0.035, pz + uz * ph + 0.23 * math.sin(k * math.tau / 40)) for k in range(41)]
    before = set(bpy.data.objects)
    tv.neon(ring, "FF2A3C", 4)
    for o in set(bpy.data.objects) - before:
        kit.show_between(o, F(9.45))
    # the desk: rows of little lit buttons, a mug, spools of tape, a chair pushed back
    desk_m = photo.plain("2A2D36", 0.3)
    for x, rz in ((-1.75, 0.55), (1.8, -0.55)):
        box((x, 1.15, 0.36), (0.95, 0.55, 0.72), desk_m, rz=rz)
        box((x, 1.1, 0.76), (1.05, 0.62, 0.07), L.surface("oak_veneer_01", 1.0, tint="8A5A32", keep=0.6), rz=rz)
        M = Matrix.Translation((x, 1.1, 0.8)) @ Matrix.Rotation(rz, 4, "Z")
        tv.bulbs([M @ Vector((-0.36 + 0.09 * i, -0.18, 0.02)) for i in range(9)], r=0.018, col="FF4A3A", chase=30, power=7)
        tv.bulbs([M @ Vector((-0.36 + 0.09 * i, -0.06, 0.02)) for i in range(9)], r=0.018, col="4AE0FF", chase=18, power=6)
        tv.tv(M @ Vector((0.1, 0.14, 0.0)), PHOTO, rz, 0.7, "television_02", watts=1.0)
    for x, y in ((-2.3, 2.6), (2.25, 2.4)):
        for k in range(4):
            rod((x, y, 0.02 + k * 0.07), (x, y, 0.07 + k * 0.07), 0.19 - 0.012 * k, photo.plain("8C8E90" if k % 2 else "33363C", 0.3, 0.9), seg=36)
    L.prop("SchoolChair_01", (-2.05, 2.0, 0), rz=1.0)
    L.prop("flood_lights", (2.55, 3.4, 0), rz=2.7, s=0.85)
    L.prop("filmstrip_projector_8mm", (1.8, 1.25, 0.8), rz=-1.0, s=0.8)
    tv.rig(at=(0.0, 1.8), back=("5A8CFF", "9FC8FF", tv.CYAN, tv.VIOLET), watts=110, key=185, fill=75,
           dress=(tv.CYAN, "9FC8FF", tv.HOT, "9FC8FF", tv.VIOLET, "9FC8FF", tv.HOT, tv.CYAN, "9FC8FF"))
    tv.air(0.009)

    b3 = hero((0.6, 1.7, 0.0), rz=-0.12)
    b3.mood("worried", 1); b3.mood("shocked", F(9.3)); b3.mood("grin", F(10.95))
    b3.pose(1, F(10.9), bob=0.4)
    b3.pose(F(10.9) + 1, FRAMES, bob=0.8, cheer=0.9)
    b3.hop(F(11.0), 0.45)
    l3 = lord((-0.66, 1.95, 0.0), rz=0.12)
    l3.mood("happy", 1); l3.mood("determined", F(9.3)); l3.mood("wink", F(11.15))
    l3.pose(1, FRAMES, bob=0.5, point=1.0)
    b3.finish(FRAMES); l3.finish(FRAMES)

# ---------------------------------------------------------------- PLACE 4: the nature documentary
with D.place("nature", exposure=2.05, bounds=tv.BOUNDS):
    tv.hall(floor="1E1A12", tape=False)
    # a painted sunset on a cloth flat, its sun and two ranges of cut-out hills
    sky = bpy.data.materials.new("painted_sky"); sky.use_nodes = True; sky["rxt_up"] = 1
    nt = sky.node_tree; nt.nodes.clear()
    geo = nt.nodes.new("ShaderNodeNewGeometry"); sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    mr = nt.nodes.new("ShaderNodeMapRange"); ramp = nt.nodes.new("ShaderNodeValToRGB")
    em = nt.nodes.new("ShaderNodeEmission"); out = nt.nodes.new("ShaderNodeOutputMaterial")
    nt.links.new(geo.outputs["Position"], sep.inputs[0]); nt.links.new(sep.outputs["Z"], mr.inputs["Value"])
    mr.inputs["From Min"].default_value = 0.6; mr.inputs["From Max"].default_value = 4.6
    nt.links.new(mr.outputs[0], ramp.inputs[0])
    els = ramp.color_ramp.elements
    els[0].position = 0.0; els[0].color = kit.rgb("FFB23A"); els[1].position = 1.0; els[1].color = kit.rgb("1C1250")
    for pos, col in ((0.28, "F2602E"), (0.52, "B02A64"), (0.76, "4E1E6E")):
        e_ = els.new(pos); e_.color = kit.rgb(col)
    nt.links.new(ramp.outputs[0], em.inputs["Color"]); em.inputs["Strength"].default_value = 0.2
    nt.links.new(em.outputs[0], out.inputs["Surface"]); kit.no_light_sampling(sky)
    box((0, 5.6, 2.4), (6.6, 0.08, 4.8), sky, bev=0)
    sun = [(0.95 + 0.42 * math.cos(k * math.tau / 48), 5.52, 2.55 + 0.42 * math.sin(k * math.tau / 48)) for k in range(48)]
    poly("sun", sun, kit.glow("FFD25A", 1.1))
    for base, amp, col, y, seed in ((1.75, 0.45, "3A1640", 5.45, 2), (1.25, 0.35, "14301E", 5.35, 6)):
        r = random.Random(seed); top = [(x, y, base + amp * (0.5 * math.sin(x * 1.7 + seed) + 0.5 * math.sin(x * 3.9)) + r.uniform(-0.04, 0.04)) for x in [-3.3 + 0.22 * i for i in range(31)]]
        poly("hill", [(-3.3, y, 0)] + top + [(3.3, y, 0)], photo.plain(col, 0.9))
    # the jungle
    ground = L.surface("forest_leaves_02", 1.6, tint="5A6A2E", keep=0.55)
    rod((0.1, 2.9, 0.0), (0.1, 2.9, 0.012), 2.5, ground, seg=64)
    for mid, x, y, s, rz in (("pachira_aquatica_01", -1.9, 4.2, 1.55, 0.3), ("pachira_aquatica_01", 2.05, 4.3, 1.4, 2.2),
                             ("potted_plant_01", -1.55, 3.2, 1.35, 1.1), ("potted_plant_01", 1.65, 3.3, 1.25, 4.0),
                             ("potted_plant_02", -0.95, 4.0, 1.5, 0.5), ("potted_plant_02", 1.05, 4.2, 1.6, 2.5),
                             ("calathea_orbifolia_01", 0.0, 4.7, 1.3, 0.0), ("fern_02", -1.3, 2.35, 1.7, 0.4), ("fern_02", 1.45, 2.2, 1.8, 2.0),
                             ("fern_02", -1.55, 0.95, 1.5, 4.2), ("fern_02", 1.2, 1.05, 1.55, 1.0), ("fern_02", 0.35, 0.6, 1.0, 3.0),
                             ("shrub_03", -2.3, 2.9, 2.2, 0.0), ("shrub_03", 2.25, 2.6, 2.4, 1.5)):
        L.prop(mid, (x, y, 0), rz=rz, s=s)
    L.prop("rock_moss_set_01", (-2.3, 4.7, 0), rz=0.4, s=0.28)
    L.prop("tree_stump_01", (0.28, 2.55, 0), rz=0.6, h=0.62)
    # the nest: hundreds of twigs wound round and across, two speckled eggs
    r = random.Random(17); twig_m = [photo.plain(c, 0.8) for c in ("6B4520", "8A5E2E", "4E3218", "A67C40")]
    for k in range(190):
        a = r.uniform(0, math.tau); span = r.uniform(0.5, 1.3); rr = r.uniform(0.42, 0.66); z = r.uniform(0.56, 0.82)
        pts = [(0.28 + (rr + r.uniform(-0.07, 0.07)) * math.cos(a + span * t / 3), 2.55 + 0.8 * (rr + r.uniform(-0.07, 0.07)) * math.sin(a + span * t / 3),
                z + r.uniform(-0.05, 0.05)) for t in range(4)]
        kit.tube(pts, r.uniform(0.007, 0.017), twig_m[k % 4], "twig")
    rod((0.28, 2.55, 0.55), (0.28, 2.55, 0.68), 0.45, twig_m[2], seg=40)
    for ex, col in ((-0.14, "CFE8E6"), (0.68, "F1E6CE")):
        kit.ball((ex, 2.2, 0.82), (0.085, 0.085, 0.115), photo.plain(col, 0.3), 20)
    # a fan of peacock feathers behind the throne
    quill = photo.plain("D8CFA0", 0.4); vane = photo.plain("0E8A6E", 0.35, 0.35); eye1 = photo.plain("D9A425", 0.25, 0.8); eye2 = photo.plain("163AA8", 0.3, 0.3)
    base_p = Vector((0.28, 3.05, 0.85))
    for k in range(11):
        a = math.radians(-75 + 15 * k); d = Vector((math.sin(a), 0, math.cos(a))); side = Vector((math.cos(a), 0, -math.sin(a)))
        ln = 1.42 - 0.012 * abs(k - 5) * abs(k - 5); tip = base_p + d * ln + Vector((0, 0.004 * k, 0))
        rod(tuple(base_p), tuple(tip - d * 0.2), 0.008, quill)
        for rad_w, rad_l, m, off, dy in ((0.14, 0.34, vane, 0.22, 0.0), (0.085, 0.11, eye1, 0.14, -0.012), (0.045, 0.062, eye2, 0.13, -0.022)):
            c = tip - d * off
            poly("feather", [tuple(c + side * (rad_w * math.sin(t * math.tau / 20)) + d * (rad_l * math.cos(t * math.tau / 20)) + Vector((0, dy, 0))) for t in range(20)], m)
    # the velvet rope on brass posts: do not feed the landlord
    brass = photo.plain("C9A24A", 0.2, 1.0)
    for x in (-0.3, 1.1):
        rod((x, 1.4, 0.0), (x, 1.4, 0.03), 0.16, brass, seg=32)
        rod((x, 1.4, 0.0), (x, 1.4, 0.66), 0.028, brass, seg=20)
        kit.ball((x, 1.4, 0.7), 0.055, brass)
    photo.cable([(-0.3, 1.4, 0.66), (1.1, 1.4, 0.66)], 0.032, sag=0.2, m=L.surface("velour_velvet", 0.5, tint="B0101E", keep=0.1, sheen=1.0))
    tv.rig(at=(0.1, 2.2), back=("FF8A2A", "FFC45A", "FF5A7A", "7CE0A0"), watts=130, key=230, fill=85,
           dress=(tv.AMBER, tv.HOT, tv.AMBER, tv.HOT, "7CE0A0", tv.HOT, tv.AMBER, tv.HOT, tv.AMBER))
    tv.wash((-2.6, 2.8, 4.3), (-1.6, 4.4, 0.8), 45, "7CE0A0", 80)
    tv.wash((2.6, 2.8, 4.3), (1.6, 4.4, 0.8), 45, "FFA050", 80)
    tv.studio_camera((-2.1, 0.0, 0), -0.7)
    tv.air(0.010)

    l4 = lord((0.3, 2.45, 0.74), rz=-0.05)
    l4.mood("smug", 1); l4.mood("happy", F(22.4)); l4.mood("wink", F(23.5))
    l4.pose(1, FRAMES, bob=0.45)
    l4.hop(F(22.9), 0.16)
    L.prop("wooden_crate_01", (-0.66, 1.75, 0.0), rz=0.15, h=0.36)     # the wildlife fan's lookout
    b4 = hero((-0.66, 1.75, 0.36), scale=0.46, rz=0.22)
    b4.mood("happy", 1); b4.mood("grin", F(22.9))
    b4.pose(1, FRAMES, bob=0.6, point=0.75)
    l4.finish(FRAMES); b4.finish(FRAMES)

# =====================================================================================================
# the shots (seconds, on the voice lines)
D.hook(0.0, 0.55, 1.0)
D.shot(0.0, 2.35, "flat", b1, size="medium", angle="eye", move="dolly_in", amount=0.6, pos=(0.14, -3.4, 1.8), look=(0.14, 1.6, 1.9), lens=40, note="hook: who, where, the envelope")
D.shot(2.35, 5.1, "flat", b1, size="wide", angle="high", move="crane_down", amount=0.35, pos=(0.45, -3.9, 2.75), look=(-0.05, 3.2, 1.72), lens=36, note="the whole set: crack, broken window, boxes, deposit")
D.shot(5.1, 7.05, "stage", b2, size="medium", angle="low", move="dolly_in", amount=0.8, pos=(0.1, -2.35, 1.2), look=(0.08, 2.2, 2.02), lens=40, note="myth 1: gone forever")
D.shot(7.05, 9.4, "suite", b3, size="full", angle="eye", move="truck_right", amount=0.5, pos=(0.0, -3.3, 2.05), look=(0.0, 2.5, 2.05), lens=36, note="fact: the move-in photo")
D.shot(9.4, 10.95, "suite", (0.1, 3.0, 2.3), size="close", angle="eye", move="dolly_in", amount=0.5, height=1.0, pos=(0.04, 0.55, 2.2), look=(0.04, 3.0, 2.45), lens=33, note="the crack was there on day one")
D.shot(10.95, 12.0, "suite", b3, size="medium", angle="eye", move="pedestal_up", amount=0.6, yaw=-10, frame="center", note="green flag: Buddy jumps")
D.shot(12.0, 13.35, "stage", b2, size="full", angle="eye", move="truck_right", pos=(0.0, -2.9, 1.95), look=(0.05, 2.0, 1.75), lens=40, into="whip", note="re-hook: he cuts money")
D.shot(13.35, 14.95, "stage", b2, size="close", angle="low", move="dolly_in", amount=0.7, yaw=-8, frame="center", into="smash", note="cheating?")
D.shot(14.95, 16.65, "stage", (-0.78, 1.35, 0.84), size="medium", angle="eye", move="arc_left", amount=0.6, height=0.65, pos=(-0.55, -0.9, 1.75), look=(-0.66, 1.35, 1.6), lens=40, note="exhibit: the window")
D.shot(16.65, 18.65, "stage", (0.78, 1.35, 0.84), size="ecu", angle="eye", move="arc_right", amount=0.6, height=0.65, pos=(0.4, -1.05, 1.75), look=(0.5, 1.35, 1.6), lens=39, note="exhibit: the power bill")
D.shot(18.65, 21.05, "stage", b2, size="full", angle="low", move="crane_up", amount=0.6, pos=(0.0, -2.9, 1.35), look=(0.05, 2.0, 1.85), lens=38, into="smash", note="green: the money comes back")
D.shot(21.05, 24.8, "nature", l4, size="full", angle="eye", move="dolly_out", amount=0.55, pos=(-0.08, -2.55, 1.9), look=(-0.05, 2.45, 2.12), lens=39, into="dip", note="punchline: the rare bird")
D.flash(F(18.65) / 30, 0.9)
D.finish()

# =====================================================================================================
# the words (all from meta.json)
ov = Overlay(S)
a, b = 1, F(2.35)
ov.text("MY LANDLORD", "line", a, b, y=0.155)
ov.text("RETURNED", "line", F(0.55), b, y=0.24, pop="slam")
ov.text("WHAT?", "hero", F(1.0), b, y=0.355, color="gold", pop="slam")
a, b = F(2.4), F(5.1)
ov.text("MOVING OUT", "label", a, b, y=0.165, plate=True)
ov.text("My ₹30,000", "line", a + 3, b, y=0.255, hi="₹30,000")
ov.text("flat deposit", "line", a + 3, b, y=0.335)
a, b = F(5.12), F(7.08)
ov.text("MYTH", "hero", a, b, y=0.18, color="FF4040", pop="slam")
ov.text("It's gone", "line", a + 4, b, y=0.295)
ov.text("forever.", "line", a + 4, b, y=0.375)
a, b = F(7.12), F(9.4)
ov.text("FACT", "hero", a, b, y=0.16, color="3CFF8A", pop="slam")
ov.text("He saved", "line", a + 4, b, y=0.265)
ov.text("move-in photos.", "line", a + 4, b, y=0.34, hi="photos.")
a, b = F(9.45), F(12.0)
ov.text("That crack was", "line", a, b, y=0.17)
ov.text("already there.", "line", a, b, y=0.245, hi="already")
ov.text("GREEN FLAG", "line", F(10.95), b, y=0.355, color="3CFF8A", pop="slam", plate=True)
a, b = F(12.05), F(14.95)
ov.text("He cuts ₹2,000.", "line", a, b, y=0.175, hi="₹2,000.")
ov.text("Cheating?", "line", F(13.35), b, y=0.265, color="FF4040", pop="slam")
ov.text("MYTH", "hero", F(13.95), b, y=0.375, color="FF4040", pop="slam", plate=True)
a, b = F(14.97), F(18.65)
ov.text("₹900: window", "line", a, b, y=0.16, hi="₹900:")
ov.text("I broke", "line", a, b, y=0.235)
ov.text("₹1,100: my", "line", F(16.65), b, y=0.33, hi="₹1,100:", pop="slam")
ov.text("power bill", "line", F(16.65), b, y=0.405)
a, b = F(18.68), F(21.05)
ov.text("Fair cuts.", "line", a, b, y=0.155)
ov.text("₹28,000 back!", "line", a + 8, b, y=0.232, color="gold", pop="slam")
ov.text("GREEN FLAG", "line", a + 16, b, y=0.323, color="3CFF8A", pop="slam", plate=True)
a = F(21.1)
ov.text("GREEN FLAG", "label", a, None, y=0.16, color="3CFF8A", plate=True)
ov.text("Please protect", "line", F(21.75), None, y=0.238)
ov.text("this landlord", "line", F(22.3), None, y=0.313)
ov.text("like a rare bird.", "line", F(23.05), None, y=0.388, color="gold", pop="slam")

render.run(S, ov, render.cli())
