"""RXT Reel: RED FLAG, GREEN FLAG, "Lalala Pipipi! Papa found the joint account."  Style: Retro 90s TV (Realistic).

The "Lalala Pipipi" trend: one character flips through three sharp moods (angry, pleading, delighted),
opening on Papa seen from steeply above, bursting into an angry pose. Four 90s TV sets:
  bank     a bank passbook counter: brass teller grill, passbook printer, queue ropes
  kitchen  a family kitchen: steel plate rack, tiled wall, chai on the stove
  bedroom  a bedroom with the big steel almirah whose doors open on the emergency fund
  meter    a verdict studio with a giant red-to-green flag meter and two waving flags
No readable writing in the sets: every word is overlay text from meta.json.
"""
import os, sys, math, random, tempfile
SKILL = os.environ.get("STYLE_SKILL", os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, SKILL)
import bpy, bmesh
from mathutils import Vector, Matrix
from PIL import Image, ImageDraw
import kit, photo, render, film
import tv
import setlib as L
import buddy
from buddy import Buddy
from typography import Overlay, inr

FRAMES = 744                # round(24.8 * 30)
F = film.Director.frame     # seconds -> 1-based frame

# ---- the money, computed ----
MONTHLY, MONTHS = 3000, 12
SAVED = MONTHLY * MONTHS
assert (inr(MONTHLY), inr(SAVED)) == ("₹3,000", "₹36,000")

# the beats (seconds): the three moods of the trend, then the verdict
T_BANK, T_MUMMY, T_BOOK, T_KITCHEN, T_OPEN, T_CASH, T_GRIN, T_DANCE, T_METER, T_GREEN, T_BROCHURE, T_RED = \
    0.0, 2.95, 4.8, 6.45, 8.75, 10.85, 12.45, 14.2, 16.45, 19.5, 21.45, 23.05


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


def rod(a, b, r, m, seg=12):
    p = tv.Part("rod"); p.cyl(a, b, r, m, seg=seg)
    return p.done()


def image_mat(name, img, emit=0.1, rough=0.4):
    """A printed picture (PIL image) on a sheet."""
    path = os.path.join(tempfile.gettempdir(), f"rxt_{name}.png"); img.save(path)
    m = bpy.data.materials.new(name); m.use_nodes = True; m["rxt_up"] = 1
    nt = m.node_tree; b = nt.nodes["Principled BSDF"]
    t = nt.nodes.new("ShaderNodeTexImage"); t.image = bpy.data.images.load(path); t.extension = "EXTEND"
    nt.links.new(t.outputs["Color"], b.inputs["Base Color"]); nt.links.new(t.outputs["Color"], b.inputs["Emission Color"])
    b.inputs["Emission Strength"].default_value = emit; b.inputs["Roughness"].default_value = rough
    kit.no_light_sampling(m)
    return m


def sheet(w, h, m, loc=(0, 0, 0), rot=(0, 0, 0)):
    """An upright picture facing -y, centred on loc."""
    me = bpy.data.meshes.new("sheet"); me.from_pydata([(-w / 2, 0, -h / 2), (w / 2, 0, -h / 2), (w / 2, 0, h / 2), (-w / 2, 0, h / 2)], [], [(0, 1, 2, 3)])
    uv = me.uv_layers.new(name="UVMap")
    for i, c in enumerate(((0, 0), (1, 0), (1, 1), (0, 1))):
        uv.data[i].uv = c
    me.materials.append(m); o = bpy.data.objects.new("sheet", me); bpy.context.scene.collection.objects.link(o)
    o.location = loc; o.rotation_euler = rot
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


def arms(b, f0, f1, left, right, wobble=0.0):
    """Holds both arms at the given turns (x, y, z) from f0 to f1, over whatever pose() keyed."""
    for f in list(range(f0, f1, 2)) + [f1]:
        w = wobble * math.sin(f * 0.55)
        for a, r in zip(b.arms, (left, right)):
            kit.key(a, "rotation_euler", f, (r[0] + w, r[1], r[2]))


# ---- the family (accessories only: the coin's shape and face are never touched) ----
def papa(loc, **kw):            # Papa: the RXT buddy in his winter cap, the same in every place
    return Buddy(loc=loc, hat="beanie", seed=3, **{"scale": 0.62, **kw})


def mummy(loc, **kw):           # Mummy: a silver coin with a jasmine gajra and gold jhumkas
    b = Buddy(loc=loc, metal="silver", seed=5, **{"scale": 0.58, **kw})
    r = random.Random(4)
    white = kit.mat("FFF8EC", 0.55, emit=0.12, sample=False); green = photo.plain("2E6A32", 0.6); orange = kit.mat("FF8A12", 0.6, emit=0.1, sample=False)
    parts = []
    for k in range(34):
        a = math.radians(42 + 96 * k / 33)
        for j in range(2):
            rr = 1.06 + 0.07 * j + r.uniform(-0.02, 0.02)
            m = orange if k % 11 == 5 else white
            parts.append(kit.ball((rr * math.cos(a) + r.uniform(-0.02, 0.02), -0.16 - 0.05 * (1 - j) + r.uniform(-0.02, 0.02), rr * math.sin(a)), 0.062, m, 10))
        if k % 6 == 2:
            parts.append(kit.ball((0.99 * math.cos(a), -0.22, 0.99 * math.sin(a)), (0.09, 0.03, 0.05), green, 8))
    gold = photo.plain("E8B23A", 0.22, 1.0)
    for s in (-1, 1):
        parts.append(kit.ball((s * 1.05, -0.12, 0.2), 0.07, gold, 12))
        p = tv.Part("jhumka"); p.cyl((0, 0, 0.0), (0, 0, -0.17), 0.14, gold, 0.02, seg=16); parts.append(p.done((s * 1.08, -0.12, 0.13)))
        for k in range(5):
            a = k * math.tau / 5
            parts.append(kit.ball((s * 1.08 + 0.1 * math.cos(a), -0.12 + 0.1 * math.sin(a), -0.07), 0.028, white, 8))
    for o in parts:
        o.parent = b.root
    return b


def steady(b):
    """The blink face smiles, which would break Papa's angry and pleading moods: hold the mood instead."""
    for f in range(99 - (b.seed * 23) % 99, FRAMES, 99):
        b.mood([m for fr, m in sorted(b._moods, key=lambda m: m[0]) if fr <= f][-1], f)


def envelope(b, x=0.62, z=-0.62):
    """A brown envelope of cash in the hand, tied with red string."""
    root = kit.empty((x, -0.5, z), "envelope"); root.parent = b.root
    kraft = photo.plain("B98548", 0.75); dark = photo.plain("8E6030", 0.75); string = photo.plain("B0161C", 0.5)
    ps = [box((0, 0, 0), (0.8, 0.12, 0.5), kraft, bev=0.04),
          poly("flap", [(-0.39, -0.066, 0.24), (0.39, -0.066, 0.24), (0.0, -0.066, -0.04)], dark),
          box((0.0, -0.072, 0.0), (0.04, 0.008, 0.51), string),
          box((0.12, 0.0, 0.3), (0.5, 0.03, 0.2), photo.plain("C9B4E8", 0.6), rot=(0, 0.12, 0)),
          box((-0.1, 0.03, 0.28), (0.5, 0.03, 0.2), photo.plain("B8E0C4", 0.6), rot=(0, -0.08, 0))]
    for p in ps:
        p.parent = root
    return root


def anger_mark(at, s, f0, f1, seed=0):
    """The comic-strip anger sign: four bowed red strokes, throbbing."""
    root = kit.empty(at, "anger")
    m = kit.glow("C00000", 0.32)
    for k in range(4):
        a = math.pi / 4 + k * math.pi / 2
        R = Matrix.Rotation(a, 3, "Y")
        pts = [R @ Vector(p) * s for p in ((0.34, 0, 1.0), (0.3, 0, 0.3), (1.0, 0, 0.34))]
        t = kit.tube(pts, s * 0.13, m, "anger_stroke"); t.parent = root; t.visible_shadow = False
    for f in range(f0, f1, 2):
        k = 1.0 + 0.28 * abs(math.sin((f + seed * 7) * 0.33))
        kit.key(root, "scale", f, (k, k, k))
    kit.show_between(root, f0, f1)
    return root


# =====================================================================================================
kit.reset(seed=2418)
random.seed(2418)
S = render.setup(frames=FRAMES)
tv.look()
D = film.Director(S, FRAMES)


# =====================================================================================================
# PLACE 1: the bank passbook counter
# =====================================================================================================
def passbook(at):
    """A passbook lying open on top of the printer, tipped to the camera: twelve red rows, one a month,
    appear one after another."""
    root = kit.empty(at, "passbook"); root.rotation_euler = (math.radians(40), 0, 0)
    cover = photo.plain("183C8C", 0.35); paper = photo.plain("F3EEDC", 0.7); ink = photo.plain("8890A8", 0.7)
    parts = [box((0, 0, -0.012), (0.66, 0.46, 0.016), cover)]
    for s in (-1, 1):
        parts.append(box((s * 0.158, 0, 0.0), (0.3, 0.43, 0.01), paper, bev=0.002))
        parts.append(box((s * 0.158, 0.185, 0.006), (0.27, 0.028, 0.001), photo.plain("2E6AC0", 0.5), bev=0))
        for k in range(9):
            parts.append(box((s * 0.158, 0.14 - k * 0.042, 0.006), (0.27, 0.0022, 0.001), ink, bev=0))
    parts.append(box((0, 0, 0.006), (0.008, 0.44, 0.004), cover, bev=0))
    red = kit.glow("C80A0A", 0.55); white = photo.plain("FFF7F0", 0.6)
    for i in range(12):
        s = -1 if i < 6 else 1; y = 0.12 - (i % 6) * 0.052
        row = [box((s * 0.158, y, 0.0075), (0.27, 0.036, 0.0015), red, bev=0),
               box((s * 0.158 - 0.075, y, 0.0092), (0.085, 0.009, 0.001), white, bev=0),
               box((s * 0.158 + 0.07, y, 0.0092), (0.07, 0.012, 0.001), white, bev=0)]
        for o in row:
            o.parent = root
            kit.show_between(o, F(T_BOOK) + 2 + i * 3)
    for o in parts:
        o.parent = root
    return root


def bank():
    tv.hall(floor="12201F", tape=False)
    tv.marks((0.75, 0.35), (-0.55, 0.55))
    terr = L.surface("terrazzo_tiles", 1.6, tint="C8BBA0", keep=0.35, rough=-0.35, coat=0.4)
    box((0, 2.0, 0.004), (6.0, 5.6, 0.008), terr, bev=0)
    wood = L.surface("oak_veneer_01", 1.2, tint="9A5C2C", keep=0.6, rough=-0.2, coat=0.35)
    dark = L.surface("dark_wood", 1.2)
    brass = photo.plain("C99A40", 0.22, 1.0)
    teal = photo.plain("0F5C5A", 0.18)
    # the counter: panelled front, brass foot rail, stone top
    box((0, 3.45, 0.52), (4.9, 0.42, 1.04), wood)
    for k in range(-4, 5):
        box((k * 0.54, 3.23, 0.52), (0.42, 0.02, 0.72), dark)
        box((k * 0.54, 3.215, 0.52), (0.32, 0.02, 0.6), wood)
    box((0, 3.4, 1.08), (5.0, 0.6, 0.07), L.surface("marble_01", 1.4, tint="E8E0D0", keep=0.6, rough=-0.3))
    rod((-2.45, 3.16, 0.14), (2.45, 3.16, 0.14), 0.028, brass)
    # the grill above it: brass bars, open arches where the tellers serve
    windows = (-1.25, 0.95)
    p = tv.Part("grill")
    for k in range(-26, 27):
        x = k * 0.092
        low = 1.55 if any(abs(x - w) < 0.3 for w in windows) else 1.11
        p.cyl((x, 3.33, low), (x, 3.33, 2.34), 0.011, brass, seg=10)
    for z in (1.62, 2.34):
        p.box((0, 3.33, z), (4.9, 0.03, 0.03), brass)
    for w in windows:
        for k in range(12):
            a0, a1 = math.pi * k / 12, math.pi * (k + 1) / 12
            p.cyl((w - 0.32 * math.cos(a0), 3.32, 1.36 + 0.24 * math.sin(a0)), (w - 0.32 * math.cos(a1), 3.32, 1.36 + 0.24 * math.sin(a1)), 0.022, brass, seg=10)
        for s in (-1, 1):
            p.cyl((w + s * 0.32, 3.32, 1.1), (w + s * 0.32, 3.32, 1.36), 0.022, brass, seg=10)
    for x in (-2.45, -0.15, 2.45):
        p.box((x, 3.36, 1.74), (0.16, 0.12, 1.3), wood)
    p.box((0, 3.38, 2.52), (5.1, 0.2, 0.34), wood, bev=0.02); p.box((0, 3.27, 2.38), (5.1, 0.02, 0.035), brass); p.box((0, 3.27, 2.68), (5.1, 0.02, 0.035), brass)
    p.done()
    tv.bulbs([(x * 0.17, 3.25, 2.52) for x in range(-14, 15)], r=0.026, chase=20)
    # behind the grill: a lit back office with ledgers
    tv.lightbox(-2.3, -0.4, 0.8, 2.3, 4.55, "A8E8D0", 7, power=0.2)
    tv.lightbox(0.2, 2.3, 0.8, 2.3, 4.55, "A8E8D0", 7, power=0.2)
    for x, mid in ((-1.9, "steel_frame_shelves_02"), (1.9, "steel_frame_shelves_02")):
        L.shelf((x, 4.25, 0), "office", model=mid, seed=int(x * 3) + 9)
    for x in (-1.35, -0.55, 0.45, 1.45):
        L.prop("book_encyclopedia_set_01", (x, 3.55, 1.115), rz=random.uniform(-0.2, 0.2), s=0.8)
    L.prop("binder_notebook", (0.4, 3.25, 1.115), rz=0.3)
    # the wall above: teal lacquer, a great clock, a tear-off calendar, framed prints
    tv.flats(-2.6, 2.6, 4.7, 4.6, 6, "0F5C5A", 0.18)
    L.prop("wall_clock", (0.0, 4.6, 2.95), s=1.9)
    L.prop("hanging_picture_frame_02", (-1.45, 4.6, 2.95), s=0.95)
    L.prop("hanging_picture_frame_01", (1.45, 4.6, 2.85), s=0.8)
    tv.neon([(-2.3, 4.62, 3.85), (2.3, 4.62, 3.85)], tv.AMBER, 16)
    L.prop("ceiling_fan", (-0.35, 2.6, 3.55), s=0.95); rod((-0.35, 2.6, 3.9), (-0.35, 2.6, tv.GRID), 0.02, photo.plain("3A3D3C", 0.4, 0.7))
    # the passbook printer on its stand
    beige = photo.plain("CFC5A8", 0.35); black = tv.black()
    px, py = -0.86, 1.75
    rod((px, py, 0.0), (px, py, 0.05), 0.24, black, seg=40); rod((px, py, 0.0), (px, py, 0.76), 0.06, photo.plain("7C8088", 0.3, 0.9))
    box((px, py, 0.9), (0.74, 0.5, 0.28), beige, bev=0.04)
    box((px, py - 0.255, 0.9), (0.46, 0.012, 0.035), photo.plain("111114", 0.5), bev=0)
    box((px - 0.22, py - 0.256, 0.98), (0.17, 0.01, 0.055), kit.glow("5CFF8A", 1.2), bev=0)
    tv.bulbs([(px + 0.1 + 0.07 * i, py - 0.258, 0.98) for i in range(4)], r=0.014, col="FF9A3A", chase=20, power=6)
    box((px + 0.05, py - 0.32, 0.895), (0.3, 0.14, 0.014), photo.plain("183C8C", 0.35), rz=0.04)
    passbook((px, py - 0.03, 1.19))
    # queue posts and ropes, the bench where people wait, plants, the file cabinet
    velvet = L.surface("velour_velvet", 0.5, tint="B0101E", keep=0.1, sheen=1.0)
    for a, b in (((1.2, 0.75), (2.0, 1.55)), ((-2.15, 0.9), (-1.6, 1.9))):
        for x, y in (a, b):
            rod((x, y, 0.0), (x, y, 0.035), 0.15, brass, seg=32); rod((x, y, 0.0), (x, y, 0.92), 0.028, brass); kit.ball((x, y, 0.96), 0.055, brass)
        photo.cable([(a[0], a[1], 0.9), (b[0], b[1], 0.9)], 0.03, sag=0.18, m=velvet)
    L.prop("painted_wooden_bench", (2.15, 2.55, 0), rz=-1.15)
    L.prop("drawer_cabinet", (-2.45, 2.9, 0), rz=0.45, s=0.85)
    L.prop("potted_plant_01", (2.55, 3.05, 0), s=1.1)
    L.prop("potted_plant_02", (-2.3, 3.85, 1.6 - 1.6), s=1.0)
    L.prop("wooden_crate_01", (-2.6, 0.9, 0), rz=1.2)
    L.prop("metal_trash_can", (-1.55, 2.55, 0), rz=0.3, s=0.7)
    photo.litter((-1.8, 1.8, -0.2, 2.8), n=60, seed=4)
    tv.rig(at=(0.0, 1.5), back=("FFB03A", "FFE2BC", tv.CYAN, "7CE0C0"), watts=120, key=215, fill=80,
           dress=(tv.HOT, tv.CYAN, tv.HOT, tv.AMBER, tv.HOT, tv.CYAN, tv.HOT, tv.AMBER, tv.HOT))
    tv.wash((-2.7, 2.2, 4.45), (-1.6, 4.4, 2.6), 55, "7CE8D0", 75)
    tv.wash((2.7, 2.2, 4.45), (1.6, 4.4, 2.6), 55, "FFC48A", 75)
    tv.studio_camera((-1.95, -0.05, 0), -0.6)
    tv.air(0.009)


with D.place("bank", exposure=1.95, bounds=tv.BOUNDS):
    bank()
    b1 = papa((0.02, 1.45, 0.0))
    # angry: seen from above, he throws his head back at the camera and bursts
    for f, rx in ((1, -0.46), (F(T_MUMMY) - 1, -0.46), (F(T_MUMMY), 0.0), (FRAMES, 0.0)):
        kit.key(b1.g, "rotation_euler", f, (rx, 0, 0))
    b1.mood("determined", 1)
    b1.pose(1, F(T_MUMMY) - 1, bob=1.0, cheer=1.0)
    b1.pose(F(T_MUMMY), F(T_BOOK) - 1, bob=1.0, point=1.0, lean=0.2)
    b1.pose(F(T_BOOK), FRAMES, bob=0.8, cheer=0.6)
    b1.hop(F(0.6), 0.45); b1.hop(F(1.2), 0.3); b1.hop(F(2.0), 0.3)
    move_to(b1, F(T_MUMMY), (-0.34, 1.4, 0.0), rz=0.2)    # he stands aside and points: there she goes
    move_to(b1, F(T_BOOK), (0.55, 1.55, 0.0), rz=0.0)     # and steps off the printer for the passbook insert
    m1 = mummy((1.0, 2.85, 0.0), rz=-0.2)
    env = envelope(m1)
    m1.mood("happy", 1); m1.mood("smug", F(4.0))
    m1.pose(1, F(T_MUMMY) - 1, bob=0.3, hold=0.7)
    m1.walk_to(F(T_MUMMY), F(T_BOOK), (0.72, 2.1))
    m1.pose(F(T_MUMMY), F(T_BOOK), bob=0.3, walk=0.7, hold=0.7)
    m1.pose(F(T_BOOK) + 1, FRAMES, bob=0.5, hold=0.7)
    anger_mark((0.6, 1.05, 1.72), 0.13, F(0.2), F(T_MUMMY))
    anger_mark((-0.58, 1.0, 1.52), 0.09, F(0.7), F(T_MUMMY), seed=2)
    anger_mark((-0.63, 1.05, 1.82), 0.11, F(T_MUMMY), F(T_BOOK), seed=1)
    steady(b1); b1.finish(FRAMES); m1.finish(FRAMES)


# =====================================================================================================
# PLACE 2: the family kitchen
# =====================================================================================================
def tumbler(loc, m, r=0.045, h=0.12):
    p = tv.Part("tumbler"); p.cyl((0, 0, 0), (0, 0, h), r * 0.82, m, r, seg=24)
    return p.done(loc)


def kitchen():
    tv.hall(floor="1A1612", tape=False)
    box((0, 1.6, 0.004), (5.8, 5.0, 0.008), L.surface("terracotta_floor_tiles", 1.5, tint="B86A40", keep=0.4, rough=-0.25, coat=0.3), bev=0)
    tiles = L.surface("square_tiled_wall", 1.1, tint="9FD8C4", keep=0.3, rough=-0.3)
    paint = L.surface("painted_plaster_wall", 2.0, tint="F2B63C", keep=0.25)
    WY = 3.65
    for x0, x1 in ((-2.7, -1.45), (-0.35, 2.7)):
        box(((x0 + x1) / 2, WY, 1.12), (x1 - x0, 0.1, 2.24), tiles, bev=0)
    box((-0.9, WY, 0.64), (1.1, 0.1, 1.28), tiles, bev=0)
    box((0, WY, 2.95), (5.4, 0.1, 1.42), paint, bev=0)
    trim = L.surface("dark_wood", 1.2); cream = photo.plain("F1E8D2", 0.3)
    box((0, WY - 0.07, 2.25), (5.4, 0.05, 0.07), trim)
    # the window with the morning outside, barred the way kitchen windows are
    L.view("kloofendal_48d_partly_cloudy_puresky", (-0.9, WY + 0.45, 1.76), (1.14, 1.0), strength=0.55)
    for x in (-1.45, -0.9, -0.35):
        box((x, WY - 0.05, 1.76), (0.07, 0.08, 1.02), cream)
    for z in (1.26, 2.24):
        box((-0.9, WY - 0.06, z), (1.2, 0.1, 0.07), cream)
    for k in range(9):
        rod((-1.42 + 0.13 * k, WY - 0.02, 1.28), (-1.42 + 0.13 * k, WY - 0.02, 2.22), 0.007, photo.plain("2A2A2E", 0.4, 0.8), seg=8)
    tv.curtain((-1.62, WY - 0.16), (-1.3, WY - 0.16), 2.3, L.surface("fabric_pattern_07", 0.8, tint="D8405A", keep=0.3, sheen=0.5), seed=5)
    # the counter: cupboards under a stone top
    wood = L.surface("painted_plaster_wall", 1.6, tint="2E7F86", keep=0.2, rough=-0.35)
    box((0.15, WY - 0.33, 0.43), (3.9, 0.56, 0.86), wood)
    for k in range(-3, 4):
        x = 0.15 + k * 0.54
        box((x, WY - 0.62, 0.42), (0.48, 0.02, 0.7), wood)
        rod((x + 0.17, WY - 0.645, 0.52), (x + 0.17, WY - 0.645, 0.66), 0.012, photo.plain("D8B45A", 0.25, 1.0), seg=10)
    box((0.15, WY - 0.33, 0.9), (4.0, 0.64, 0.07), L.surface("marble_01", 1.2, tint="D8D2C4", keep=0.7, rough=-0.35))
    steel = photo.plain("C9CCD0", 0.22, 1.0); black = tv.black()
    T = 0.935
    # gas stove with its two burners, the chai pan on one, a pressure cooker on the other
    box((0.35, WY - 0.36, T + 0.04), (0.82, 0.4, 0.08), steel, bev=0.02)
    for x in (0.14, 0.56):
        rod((x, WY - 0.36, T + 0.08), (x, WY - 0.36, T + 0.1), 0.12, black, seg=28)
        tv.point((x, WY - 0.36, T + 0.13), 0.5, "3A8CFF", 0.05, seen=False)
        kit.tube([(x + 0.08 * math.cos(k * math.tau / 20), WY - 0.36 + 0.08 * math.sin(k * math.tau / 20), T + 0.105) for k in range(21)], 0.006, kit.glow("3A8CFF", 5.0))
    L.prop("pot_enamel_01", (0.14, WY - 0.36, T + 0.12), s=0.95)
    photo.steam((0.14, WY - 0.36, T + 0.38), h=1.0, r=0.18, density=0.8, seed=3)
    pc = tv.Part("cooker")
    pc.cyl((0, 0, 0), (0, 0, 0.2), 0.14, steel, seg=40); pc.cyl((0, 0, 0.2), (0, 0, 0.235), 0.148, steel, 0.09, seg=40)
    pc.cyl((0, 0, 0.235), (0, 0, 0.29), 0.025, black); pc.box((0.2, 0, 0.19), (0.16, 0.045, 0.028), black); pc.box((-0.17, 0, 0.19), (0.07, 0.045, 0.028), black)
    pc.done((0.56, WY - 0.36, T + 0.11))
    L.prop("brass_pot_01", (-0.55, WY - 0.3, T), s=0.95)
    L.prop("vintage_electric_kettle", (-1.05, WY - 0.3, T), rz=-0.4)
    L.prop("wooden_cutting_board", (1.1, WY - 0.45, T), rz=0.2)
    for x, y, mid, s in ((1.02, WY - 0.43, "yellow_onion", 1.0), (1.14, WY - 0.47, "yellow_onion", 0.9), (1.24, WY - 0.42, "lemon", 1.0), (-0.22, WY - 0.45, "food_ginger_01", 0.5)):
        L.prop(mid, (x, y, T + 0.03), s=s)
    L.prop("bananas", (-1.45, WY - 0.35, T), rz=0.4, s=0.7)
    L.prop("carved_wooden_plate", (1.65, WY - 0.3, T), s=1.2)
    # the steel plate rack and the row of tins: every Indian kitchen's wall
    for z in (1.5, 1.98):
        for y in (WY - 0.1, WY - 0.26):
            rod((0.62, y, z), (2.3, y, z), 0.011, steel, seg=10)
    for x in (0.62, 2.3):
        rod((x, WY - 0.1, 1.45), (x, WY - 0.1, 2.3), 0.014, steel, seg=10)
    for k in range(8):
        x = 0.78 + 0.2 * k
        rod((x, WY - 0.13, 1.66), (x + 0.02, WY - 0.16, 1.66), 0.145, steel, seg=40)
        rod((x - 0.008, WY - 0.14, 1.66), (x + 0.008, WY - 0.155, 1.66), 0.09, photo.plain("AEB2B8", 0.35, 1.0), seg=32)
    for k in range(9):
        tumbler((0.74 + 0.18 * k, WY - 0.18, 2.0), steel, r=0.06, h=0.15)
    for k, x in enumerate((0.7, 0.98, 1.26, 1.54, 1.82, 2.1)):
        rod((x, WY - 0.17, 2.42), (x, WY - 0.17, 2.62 + 0.06 * (k % 2)), 0.1, steel, seg=28)
        rod((x, WY - 0.17, 2.62 + 0.06 * (k % 2)), (x, WY - 0.17, 2.65 + 0.06 * (k % 2)), 0.106, photo.plain("B98A3A", 0.3, 1.0), seg=28)
    box((1.4, WY - 0.17, 2.41), (1.8, 0.24, 0.03), trim)
    # ladles hanging on a rail
    rod((-0.2, WY - 0.1, 2.08), (0.5, WY - 0.1, 2.08), 0.012, steel, seg=10)
    for k, x in enumerate((-0.12, 0.05, 0.22, 0.39)):
        rod((x, WY - 0.11, 2.08), (x, WY - 0.11, 1.68 + 0.04 * (k % 2)), 0.008, steel, seg=8)
        kit.ball((x, WY - 0.11, 1.64 + 0.04 * (k % 2)), (0.055, 0.02, 0.055), steel, 16)
    L.prop("wall_clock", (-0.02, WY - 0.06, 2.75), s=1.35)
    L.prop("hanging_picture_frame_03", (-1.9, WY - 0.06, 2.55), s=1.0)
    # the fridge with its magnets
    fr = photo.plain("E9E4D6", 0.18)
    box((-2.15, WY - 0.55, 0.92), (0.82, 0.68, 1.84), fr, bev=0.08)
    box((-2.15, WY - 0.9, 1.28), (0.8, 0.012, 0.014), photo.plain("9A9A94", 0.4), bev=0)
    for z, h in ((1.55, 0.34), (0.95, 0.42)):
        rod((-1.85, WY - 0.93, z - h / 2), (-1.85, WY - 0.93, z + h / 2), 0.018, steel)
    for x, z, c in ((-2.35, 1.62, "E0322F"), (-2.2, 1.5, "F2B63C"), (-2.05, 1.66, "2E7FD0"), (-2.3, 1.1, "3CB06A")):
        box((x, WY - 0.9, z), (0.09, 0.02, 0.09), photo.plain(c, 0.3))
    # the small table with chai glasses, a stool, a basket
    table = L.surface("wood_table_worn", 1.0, tint="A0663A", keep=0.6)
    box((1.62, 1.45, 0.72), (0.85, 0.7, 0.05), table, rz=-0.25, bev=0.01)
    for sx, sy in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
        rod((1.62 + sx * 0.33, 1.45 + sy * 0.25, 0), (1.62 + sx * 0.33, 1.45 + sy * 0.25, 0.72), 0.025, trim)
    chai = photo.plain("B9783C", 0.25); glass = photo.plain("D8E4E0", 0.05, 0.6)
    for x, y in ((1.45, 1.35), (1.64, 1.5)):
        tumbler((x, y, 0.745), glass, r=0.045, h=0.11); rod((x, y, 0.82), (x, y, 0.853), 0.042, chai, seg=24)
    L.prop("wicker_basket_01", (1.85, 1.38, 0.745), s=0.8)
    L.prop("wooden_stool_01", (2.05, 0.85, 0), s=1.0)
    L.prop("small_lpg_tank", (-1.6, 2.55, 0), s=0.85)
    L.prop("plastic_broom", (2.55, 2.9, 0), rz=-1.0)
    L.prop("potted_plant_04", (-0.35, WY - 0.2, T), s=1.2)
    for z, x0 in ((3.35, -1.9),):
        tv.bulbs([(x0 + 0.2 * k, WY - 0.12, z - 0.1 * math.sin(math.pi * (k % 5) / 5)) for k in range(20)], r=0.022, chase=30, power=7)
    tv.rig(at=(0.0, 1.7), back=("FFC46A", "FFE2BC", "FF8A5A", "FFD890"), watts=105, key=210, fill=85,
           dress=(tv.HOT, tv.AMBER, tv.HOT, tv.HOT, tv.HOT, tv.AMBER, tv.HOT, tv.HOT, tv.HOT))
    tv.wash((-2.5, 1.8, 4.45), (-1.4, 3.6, 2.2), 40, "FFD9A8", 75)
    tv.wash((2.5, 1.8, 4.45), (1.4, 3.6, 2.2), 40, "FFB87A", 75)
    tv.air(0.008)


with D.place("kitchen", exposure=1.8, bounds=tv.BOUNDS):
    kitchen()
    b2 = papa((-0.3, 1.45, 0.0), rz=0.22)
    b2.mood("worried", 1); b2.mood("sad", F(7.8))
    b2.pose(1, FRAMES, bob=0.5, lean=0.25)
    arms(b2, F(T_KITCHEN) - 9, F(T_OPEN) + 9, (-1.15, 0.0, 0.85), (-1.15, 0.0, -0.85), wobble=0.16)
    # a tear that wells up and runs
    tear = photo.plain("9FE0FF", 0.04, 0.35)
    for x, t0 in ((-0.46, 6.9), (0.46, 7.7)):
        o = kit.ball((x, -0.24, -0.02), (0.075, 0.05, 0.11), tear, 16); o.parent = b2.root
        for f in range(F(t0), F(T_OPEN) + 10, 2):
            u = min(1.0, (f - F(t0)) / 34)
            kit.key(o, "location", f, (x + 0.08 * (1 if x > 0 else -1) * u, -0.24, -0.02 - 0.5 * u * u))
        kit.show_between(o, F(t0))
    m2 = mummy((0.74, 2.45, 0.0), rz=-0.35)
    m2.mood("happy", 1); m2.mood("wink", F(8.1))
    m2.pose(1, FRAMES, bob=0.55, hold=0.8)
    pot = tv.Part("chai_pan"); steel = photo.plain("C9CCD0", 0.22, 1.0)
    pot.cyl((0, 0, -0.16), (0, 0, 0.16), 0.24, steel, 0.3, seg=32); pot.cyl((0, 0, 0.13), (0, 0, 0.17), 0.31, steel, seg=32); pot.box((-0.46, 0, 0.1), (0.4, 0.06, 0.04), tv.black())
    o = pot.done((0.95, -0.55, -0.55)); o.parent = m2.root
    steady(b2); b2.finish(FRAMES); m2.finish(FRAMES)


# =====================================================================================================
# PLACE 3: the bedroom and the steel almirah
# =====================================================================================================
AX, AY = 0.28, 3.05          # the almirah's middle and its front


def almirah():
    """A tall painted-steel almirah, a mirror on one door. Its doors swing open on a lit inside: folded saris,
    a steel dabba, and twelve bundles of notes, one a month."""
    steel = photo.plain("5E8A86", 0.3, 0.65); dark = photo.plain("33504E", 0.45, 0.5); inner = photo.plain("D8CFB8", 0.55)
    brass = photo.plain("D8B45A", 0.2, 1.0)
    w, d, h = 1.3, 0.6, 2.05
    p = tv.Part("almirah")
    for s in (-1, 1):
        p.box((AX + s * (w / 2 - 0.02), AY + d / 2, h / 2 + 0.08), (0.045, d, h), steel)
        p.box((AX + s * (w / 2 - 0.1), AY + 0.08, 0.04), (0.09, 0.09, 0.08), dark)
        p.box((AX + s * (w / 2 - 0.1), AY + d - 0.1, 0.04), (0.09, 0.09, 0.08), dark)
    p.box((AX, AY + d - 0.015, h / 2 + 0.08), (w, 0.03, h), inner, bev=0)
    p.box((AX, AY + d / 2, h + 0.08), (w + 0.05, d + 0.03, 0.06), steel, bev=0.015)
    p.box((AX, AY + d / 2, 0.11), (w, d, 0.06), steel)
    for z in (0.62, 1.06, 1.56):
        p.box((AX, AY + d / 2, z), (w - 0.08, d - 0.04, 0.03), inner)
    p.done()
    # saris and shawls folded on the shelves, a steel dabba, a jewellery box
    r = random.Random(31)
    cols = ("B01848", "E0902A", "2E6AB0", "7A2A8A", "1F8A5B", "C8324A", "D8B030")
    for z, n in ((0.64, 4), (1.575, 3), (0.15, 3)):
        for k in range(n):
            x = AX - 0.45 + 0.9 * (k + 0.5) / n
            zz = z
            for _ in range(r.randint(3, 5)):
                box((x + r.uniform(-0.01, 0.01), AY + 0.28, zz + 0.026), (0.82 / n, 0.4, 0.048), L.surface("rough_linen", 0.5, tint=r.choice(cols), keep=0.15), bev=0.018)
                zz += 0.05
    rod((AX + 0.4, AY + 0.2, 1.91 - 0.33), (AX + 0.4, AY + 0.2, 1.91 - 0.33 + 0.14), 0.09, photo.plain("C9CCD0", 0.2, 1.0), seg=28)
    # twelve bundles: four across, three high
    paper = (photo.plain("C9B4E8", 0.55), photo.plain("B8E0C4", 0.55), photo.plain("F2C8A0", 0.55))
    band = photo.plain("FFF8E8", 0.5); edge = photo.plain("8C7AA8", 0.6)
    for j in range(3):
        for i in range(4):
            x = AX - 0.375 + 0.25 * i + r.uniform(-0.006, 0.006); z = 1.076 + j * 0.105 + 0.048; y = AY + 0.16
            box((x, y, z), (0.215, 0.2, 0.092), paper[j], bev=0.006)
            for q in range(1, 4):
                box((x, y - 0.101, z - 0.046 + q * 0.023), (0.205, 0.001, 0.0025), edge, bev=0)
            box((x, y - 0.004, z), (0.05, 0.205, 0.097), band, bev=0.003)
    # the doors, hinged at the outer edges
    opening = []
    for s in (-1, 1):
        door = tv.Part("door")
        cx = -s * w / 4
        door.box((cx, 0, h / 2), (w / 2 - 0.008, 0.036, h - 0.06), steel, bev=0.01)
        door.box((cx, -0.021, h / 2), (w / 2 - 0.09, 0.008, h - 0.2), steel, bev=0.004)
        if s < 0:
            door.box((cx, -0.028, h / 2 + 0.12), (w / 2 - 0.2, 0.006, 1.3), photo.plain("E4ECEE", 0.04, 1.0), bev=0)
            for z in (h / 2 + 0.12 - 0.66, h / 2 + 0.12 + 0.66):
                door.box((cx, -0.031, z), (w / 2 - 0.17, 0.012, 0.022), brass)
        door.cyl((cx - s * 0.22, -0.02, 0.98), (cx - s * 0.22, -0.075, 0.98), 0.016, brass, seg=14)
        door.box((cx - s * 0.22, -0.08, 0.98), (0.035, 0.022, 0.19), brass, bev=0.008)
        o = door.done((AX + s * w / 2, AY - 0.02, 0.09))
        f0 = F(9.3)
        for f in range(1, FRAMES + 1, 2):
            u = kit.ease(min(max((f - f0) / 36, 0.0), 1.0))
            kit.key(o, "rotation_euler", f, (0, 0, s * 1.95 * u))
        opening.append(o)
    # the light that comes out when it opens
    for x, z, e in ((AX, 1.52, 5.0), (AX - 0.35, 1.02, 1.6), (AX + 0.35, 1.02, 1.6)):
        l = tv.point((x, AY + 0.05, z), e, "FFC860", 0.05, seen=False)
        for f, k in ((1, 0.0), (F(9.35), 0.0), (F(10.4), 1.0)):
            l.data.energy = e * k; l.data.keyframe_insert("energy", frame=f)
    L.prop("vintage_suitcase", (AX - 0.2, AY + 0.3, h + 0.11), rz=0.1, s=0.95)
    L.prop("cardboard_box_01", (AX + 0.38, AY + 0.3, h + 0.11), rz=-0.2, s=0.8)


def bedroom():
    tv.hall(floor="191218", tape=False)
    box((0, 1.6, 0.004), (5.8, 5.0, 0.008), L.surface("herringbone_parquet", 1.6, tint="A8683A", keep=0.5, rough=-0.25, coat=0.3), bev=0)
    box((0.15, 1.6, 0.012), (2.6, 2.0, 0.012), L.surface("floral_jacquard", 0.9, tint="8A1E55", keep=0.3, sheen=0.5), bev=0)
    for s in (-1, 1):
        box((0.15, 1.6 + s * 0.94, 0.02), (2.5, 0.07, 0.004), photo.plain("E0A83A", 0.6), bev=0)
    WY = 3.82
    peach = L.surface("painted_plaster_wall", 2.0, tint="F08A78", keep=0.25)
    box((0, WY, 1.75), (5.6, 0.1, 3.5), peach, bev=0)
    trim = L.surface("dark_wood", 1.2); cream = photo.plain("F1E8D2", 0.3)
    box((0, WY - 0.07, 2.62), (5.6, 0.05, 0.08), trim); box((0, WY - 0.07, 0.08), (5.6, 0.05, 0.16), trim)
    # a night window with its curtains
    L.view("shanghai_bund", (-1.55, WY - 0.056, 1.82), (0.95, 0.98), strength=0.45)
    for x in (-2.05, -1.55, -1.05):
        box((x, WY - 0.09, 1.82), (0.06, 0.06, 1.02), cream)
    for z in (1.32, 2.33):
        box((-1.55, WY - 0.1, z), (1.08, 0.08, 0.07), cream)
    cl = L.surface("velour_velvet", 0.8, tint="3A2A8A", keep=0.15, sheen=1.0)
    tv.curtain((-2.55, WY - 0.24), (-1.95, WY - 0.24), 2.55, cl, seed=8)
    tv.curtain((-1.15, WY - 0.24), (-0.72, WY - 0.24), 2.55, cl, seed=9)
    rod((-2.6, WY - 0.24, 2.58), (-0.66, WY - 0.24, 2.58), 0.02, photo.plain("C99A40", 0.25, 1.0))
    # the family's wall: photographs, a calendar, a clock
    for x, z, mid, s in ((1.55, 2.0, "fancy_picture_frame_01", 1.0), (2.1, 1.65, "hanging_picture_frame_03", 0.9), (1.45, 1.45, "hanging_picture_frame_02", 0.6),
                         (-0.1, 2.95, "fancy_picture_frame_02", 0.7), (-1.55, 2.82, "wall_clock", 1.2), (1.2, 2.82, "vintage_telephone_wall_clock", 0.9)):
        L.prop(mid, (x, WY - 0.06, z), s=s)
    box((2.1, WY - 0.07, 2.3), (0.4, 0.02, 0.5), photo.plain("F6F1E2", 0.7))
    box((2.1, WY - 0.085, 2.49), (0.4, 0.008, 0.12), photo.plain("D0282F", 0.4), bev=0)
    for i in range(7):
        for j in range(4):
            box((1.95 + i * 0.05, WY - 0.083, 2.36 - j * 0.066), (0.028, 0.004, 0.028), photo.plain("555866", 0.6), bev=0)
    almirah()
    # the bed with its bright sheet and pillows
    frame = L.surface("dark_wood", 1.0)
    box((-1.95, 2.45, 0.24), (1.2, 2.0, 0.2), frame)
    box((-1.95, 2.45, 0.43), (1.14, 1.94, 0.2), L.surface("fabric_pattern_05", 0.9, tint="E89A2A", keep=0.35, sheen=0.4), bev=0.07)
    box((-1.95, 3.45, 0.66), (1.24, 0.07, 0.92), frame, bev=0.03)
    for k in range(7):
        rod((-2.45 + k * 0.17, 3.4, 0.55), (-2.45 + k * 0.17, 3.4, 1.05), 0.022, photo.plain("C99A40", 0.25, 1.0))
    for x in (-2.18, -1.68):
        box((x, 3.15, 0.62), (0.46, 0.3, 0.16), L.surface("waffle_pique_cotton", 0.5, tint="F4EAD8", keep=0.2), rz=random.uniform(-0.12, 0.12), bev=0.07)
    box((-1.95, 1.85, 0.545), (1.18, 0.5, 0.05), L.surface("floral_jacquard", 0.6, tint="2E6AB0", keep=0.3), bev=0.02)
    L.prop("side_table_01", (1.95, 3.3, 0), rz=-0.2)
    L.prop("vintage_oil_lamp", (1.92, 3.28, 0.6), s=0.8)
    tv.point((1.92, 3.1, 1.15), 7, "FFB45A", 0.1)
    L.prop("standing_picture_frame_01", (2.14, 3.3, 0.6), rz=-0.4)
    L.prop("treasure_chest", (2.1, 2.35, 0), rz=-1.1, s=0.85)
    L.prop("Ottoman_01", (1.9, 1.2, 0), rz=0.5, s=0.65)
    L.prop("potted_plant_02", (-2.45, 1.15, 0), s=0.9)
    L.prop("ceiling_fan", (0.2, 2.4, 3.45), s=0.95); rod((0.2, 2.4, 3.8), (0.2, 2.4, tv.GRID), 0.02, photo.plain("3A3D3C", 0.4, 0.7))
    pts = [(-2.6 + 0.2 * k, WY - 0.12, 3.35 - 0.16 * math.sin(math.pi * (k % 7) / 7)) for k in range(27)]
    tv.bulbs(pts[0::2], r=0.026, chase=18, col="FFC476")
    tv.bulbs(pts[1::2], r=0.026, chase=24, col="FF5A9A")
    tv.rig(at=(0.0, 1.8), back=(tv.PINK, "FFE2BC", tv.VIOLET, tv.CYAN), watts=110, key=195, fill=80,
           dress=(tv.HOT, tv.PINK, tv.HOT, tv.VIOLET, tv.HOT, tv.PINK, tv.HOT, tv.AMBER, tv.HOT))
    tv.wash((-2.6, 1.9, 4.45), (-1.6, 3.8, 2.0), 30, "8A7CFF", 75)
    tv.wash((2.6, 1.9, 4.45), (1.6, 3.8, 2.0), 35, "FF9A8A", 75)
    tv.air(0.009)


with D.place("bedroom", exposure=1.75, bounds=tv.BOUNDS):
    bedroom()
    before = set(bpy.data.objects)
    tv.mirror_ball((0.95, 2.55, 3.05), r=0.22, turn=5.0, watts=300)
    for o in set(bpy.data.objects) - before:
        if o.type != "LIGHT":
            kit.show_between(o, F(T_DANCE) - 2)
    specks = [o for o in set(bpy.data.objects) - before if o.type == "LIGHT"]
    for o in specks:                                   # the party lights come on when he starts to dance
        e = o.data.energy
        for f, k in ((1, 0.0), (F(T_DANCE) - 3, 0.0), (F(T_DANCE), 1.0)):
            o.data.energy = e * k; o.data.keyframe_insert("energy", frame=f)
    tv.confetti(at=(0.0, 1.7), start=F(T_DANCE), end=F(T_METER) + 12, n=420, lying=420, keep=(0.0, 1.6))
    b3 = papa((0.88, 1.7, 0.0), rz=-0.45)
    b3.mood("bored", 1); b3.mood("shocked", F(9.7)); b3.mood("grin", F(T_GRIN) + 9)
    b3.pose(1, F(T_CASH), bob=0.3, lean=-0.2)
    b3.pose(F(T_CASH) + 1, F(T_GRIN) + 8, bob=0.2)
    b3.pose(F(T_GRIN) + 9, F(T_DANCE) - 1, bob=1.0, cheer=0.6)
    move_to(b3, F(T_GRIN), (0.15, 1.45, 0.0), rz=0.0)
    move_to(b3, F(T_DANCE), (0.0, 1.55, 0.0), rz=0.0)
    # the dance: a beat every half second: both arms, a wave, a hop, a full spin
    t = T_DANCE
    for k, kw in enumerate((dict(cheer=1.0), dict(wave=1.0, lean=0.7), dict(cheer=1.0), dict(point=1.0, lean=-0.7), dict(cheer=1.0), dict(wave=1.0, lean=0.5))):
        b3.pose(F(t + k * 0.5) + (0 if k else 0), F(t + (k + 1) * 0.5) - 1, bob=1.0, **kw)
    b3.pose(F(T_DANCE + 3.0), FRAMES, bob=0.8, cheer=1.0)
    b3.hop(F(14.25), 0.55); b3.hop(F(15.2), 0.4); b3.hop(F(15.75), 0.35)
    for f, a in ((F(14.75), 0.0), (F(14.9), math.pi * 0.66), (F(15.05), math.pi * 1.34), (F(15.2), math.tau), (F(15.22), 0.0)):
        kit.key(b3.g, "rotation_euler", f, (0, 0, a))
    m3 = mummy((-0.8, 2.1, 0.0), rz=0.25)
    m3.mood("happy", 1); m3.mood("smug", F(10.0)); m3.mood("grin", F(T_DANCE))
    m3.pose(1, F(9.3), bob=0.4)
    m3.pose(F(9.3) + 1, F(T_DANCE) - 1, bob=0.45, point=0.75)
    m3.pose(F(T_DANCE), FRAMES, bob=0.9, wave=0.8)
    move_to(m3, F(T_DANCE), (-0.92, 2.35, 0.0))
    steady(b3); b3.finish(FRAMES); m3.finish(FRAMES)


# =====================================================================================================
# PLACE 4: the verdict studio and its flag meter
# =====================================================================================================
def turns_red(m, strength_path=None, red="FF1010", colour_paths=(), strength=0.0):
    """From the last verdict on, this material is red (and throbs): the whole studio gives its answer."""
    nt = m.node_tree; f0 = F(T_RED + 0.08)
    for path, col in colour_paths:
        for i in range(3):
            tv.keys(nt, path, [1, f0], [kit.rgb(col)[i], kit.rgb(red)[i]], i, "CONSTANT")
    if strength_path:
        fr = [1] + list(range(f0, FRAMES + 1, 2))
        tv.keys(nt, strength_path, fr, [strength] + [strength * (0.75 + 0.3 * math.cos((f - f0) * 0.7)) for f in fr[1:]])   # low enough to stay a deep red


def flag(pole_x, pole_y, col, side, level_z):
    """A silk flag on a chrome pole, rippling."""
    chrome = photo.plain("C4CAD2", 0.18, 1.0)
    rod((pole_x, pole_y, 0.0), (pole_x, pole_y, 3.1), 0.03, chrome, seg=16)
    kit.ball((pole_x, pole_y, 3.16), 0.07, photo.plain("D9A425", 0.2, 1.0))
    rod((pole_x, pole_y, 0.0), (pole_x, pole_y, 0.09), 0.2, photo.plain("1A1A1E", 0.35, 0.6), seg=40)
    m = bpy.data.materials.new("flag_" + col); m.use_nodes = True; m["rxt_up"] = 1
    b = m.node_tree.nodes["Principled BSDF"]; c = kit.rgb(col)
    b.inputs["Base Color"].default_value = c; b.inputs["Roughness"].default_value = 0.45; b.inputs["Sheen Weight"].default_value = 0.4
    b.inputs["Emission Color"].default_value = c; b.inputs["Emission Strength"].default_value = 0.05
    if col != "E0101C":                                 # the green flag too ends up red
        turns_red(m, red="E0101C", colour_paths=[(f'nodes["{b.name}"].inputs["{k}"].default_value', col) for k in ("Base Color", "Emission Color")])
    nx, nz, W, H, z0 = 30, 14, 0.68, 0.62, 2.4
    verts = [(pole_x + side * (0.03 + W * i / (nx - 1)), pole_y, z0 + H * j / (nz - 1) - 0.1 * (i / (nx - 1)) ** 2) for j in range(nz) for i in range(nx)]
    faces = [(j * nx + i, j * nx + i + 1, (j + 1) * nx + i + 1, (j + 1) * nx + i) for j in range(nz - 1) for i in range(nx - 1)]
    me = bpy.data.meshes.new("flag"); me.from_pydata(verts, [], faces)
    me.polygons.foreach_set("use_smooth", [True] * len(faces)); me.materials.append(m)
    o = bpy.data.objects.new("flag", me); bpy.context.scene.collection.objects.link(o)
    o.shape_key_add(name="Basis")
    waves = []
    for name, fn in (("s", math.sin), ("c", math.cos)):
        k = o.shape_key_add(name=name); k.slider_min = -1.0
        for i_, v in enumerate(verts):
            u = (i_ % nx) / (nx - 1); vv = (i_ // nx) / (nz - 1)
            k.data[i_].co = Vector(v) + Vector((0, 0.13 * u ** 0.7 * fn(math.tau * 1.6 * u + vv * 1.6), 0.04 * u * fn(math.tau * 1.6 * u + 0.6)))
        waves.append(k)
    for f in range(1, FRAMES + 1, 2):
        w = math.tau * f / 30 * 1.1 + side
        waves[0].value = math.cos(w); waves[0].keyframe_insert("value", frame=f)
        waves[1].value = -math.sin(w); waves[1].keyframe_insert("value", frame=f)


GC = Vector((0.0, 4.55, 1.75))   # the meter's hub
GR = 1.62


def needle_angle(t):
    """Degrees from straight up (+ to the green side): wavering while the case is heard, then green for
    Mummy, back to the middle, and slammed past the end of the red for Papa."""
    def mix(a, b, u):
        return a + (b - a) * u
    if t < T_GREEN:
        return 22 * math.sin((t - T_METER) * 4.3) + 6 * math.sin(t * 11)
    if t < 21.5:
        u = min(1.0, (t - T_GREEN) / 0.55)
        start = 22 * math.sin((T_GREEN - T_METER) * 4.3)
        return mix(start, 62, kit.back(u, 1.5))
    if t < 22.85:
        u = min(1.0, (t - 21.5) / 0.5)
        return mix(62, 0, kit.ease(u)) + 8 * math.sin(t * 17) * min(1.0, u)
    u = min(1.0, (t - 22.85) / 0.3)
    over = -96 * kit.back(u, 2.2)
    return over + (5 * math.sin(t * 40) * math.exp(-(t - 23.15) * 3) if t > 23.15 else 0.0)


def meter():
    chrome = photo.plain("C4CAD2", 0.16, 1.0)
    back = photo.plain("0E0A1A", 0.25)
    p = tv.Part("meter_back")
    p.cyl((GC.x, GC.y + 0.1, GC.z), (GC.x, GC.y + 0.16, GC.z), GR + 0.2, back, seg=96)
    p.done()
    cols = ("FF1418", "FF3A12", "FF6A10", "FF9A10", "FFC414", "E8E020", "A8E824", "62E030", "24D848", "10C85A")

    def wedge(a0, a1, r0, r1, y, m):
        n = 8; pts = []
        for k in range(n + 1):
            a = math.radians(a0 + (a1 - a0) * k / n); pts.append((GC.x + r1 * math.sin(a), y, GC.z + r1 * math.cos(a)))
        for k in range(n, -1, -1):
            a = math.radians(a0 + (a1 - a0) * k / n); pts.append((GC.x + r0 * math.sin(a), y, GC.z + r0 * math.cos(a)))
        return poly("wedge", pts, m)

    for i, c in enumerate(cols):
        a0, a1 = -90 + 18 * i + 1.2, -90 + 18 * (i + 1) - 1.2
        m = kit.glow(c, 0.55).copy(); m.name = f"meter_wedge_{i}"
        e = next(n for n in m.node_tree.nodes if n.type == "EMISSION")
        turns_red(m, f'nodes["{e.name}"].inputs["Strength"].default_value', strength=0.55,
                  colour_paths=[(f'nodes["{e.name}"].inputs["Color"].default_value', c)])
        wedge(a0, a1, GR * 0.6, GR, GC.y + 0.04, m)
    tv.bulbs([(GC.x + (GR + 0.1) * math.sin(math.radians(a)), GC.y + 0.02, GC.z + (GR + 0.1) * math.cos(math.radians(a))) for a in range(-96, 97, 8)], r=0.038, chase=18)
    kit.tube([(GC.x + (GR * 0.55) * math.sin(math.radians(a)), GC.y + 0.02, GC.z + (GR * 0.55) * math.cos(math.radians(a))) for a in range(-90, 91, 10)], 0.022, chrome)
    # the needle
    pivot = kit.empty((GC.x, GC.y - 0.06, GC.z), "needle")
    white = kit.mat("F6F2E8", 0.25, emit=0.35, sample=False)
    n = [poly("needle", [(-0.085, 0, 0), (-0.012, 0, GR * 0.94), (0.012, 0, GR * 0.94), (0.085, 0, 0)], white),
         poly("tail", [(-0.085, 0, 0), (0.085, 0, 0), (0.04, 0, -0.24), (-0.04, 0, -0.24)], white),
         kit.ball((0, -0.02, 0), 0.17, photo.plain("D9A425", 0.2, 1.0))]
    for o in n:
        o.parent = pivot
    for f in range(1, FRAMES + 1):
        kit.key(pivot, "rotation_euler", f, (0, math.radians(needle_angle((f - 1) / 30)), 0))
    # sparks where it hits the stop
    r = random.Random(9); spark = kit.glow("FFD070", 9.0)
    hit = Vector((GC.x - GR * 0.95, GC.y - 0.15, GC.z - 0.05)); f0 = F(23.1)
    for i in range(46):
        o = kit.ball(tuple(hit), (0.022, 0.022, 0.022), spark, 8)
        vx, vz = r.uniform(-1.0, 1.6), r.uniform(-0.3, 2.4)
        for k in range(0, 24, 2):
            t = k / 30
            kit.key(o, "location", f0 + k, (hit.x + vx * t, hit.y - 0.5 * t, hit.z + vz * t - 3.2 * t * t))
            s = 0.022 * (1 - k / 26)
            kit.key(o, "scale", f0 + k, (s, s, s))
        kit.show_between(o, f0, f0 + 24)


def brochure_picture():
    """Papa's bike brochure: a shiny red motorcycle in a burst of light. No words, no maker."""
    W, H = 600, 760
    im = Image.new("RGB", (W, H), (255, 196, 40)); d = ImageDraw.Draw(im)
    cx, cy = 300, 390
    for k in range(28):
        a0 = k * math.tau / 28; a1 = a0 + math.tau / 56
        d.polygon([(cx, cy), (cx + 900 * math.cos(a0), cy + 900 * math.sin(a0)), (cx + 900 * math.cos(a1), cy + 900 * math.sin(a1))], fill=(255, 226, 96))
    ink, red, dred, chrome = (24, 20, 26), (222, 24, 36), (150, 8, 24), (214, 220, 228)
    d.ellipse([60, 560, 540, 610], fill=(196, 128, 20))
    for wx in (140, 460):
        d.ellipse([wx - 100, 370, wx + 100, 570], fill=ink)
        d.ellipse([wx - 68, 402, wx + 68, 538], fill=chrome)
        d.ellipse([wx - 56, 414, wx + 56, 526], fill=(52, 50, 60))
        for k in range(10):
            a = k * math.tau / 10
            d.line([(wx, 470), (wx + 60 * math.cos(a), 470 + 60 * math.sin(a))], fill=chrome, width=6)
        d.ellipse([wx - 17, 453, wx + 17, 487], fill=chrome)
    d.line([(460, 470), (392, 245)], fill=chrome, width=26)                  # the fork
    d.line([(140, 470), (270, 430)], fill=ink, width=28)
    d.line([(150, 530), (330, 505)], fill=chrome, width=30)                  # the exhaust
    d.polygon([(212, 360), (400, 335), (375, 470), (275, 492), (220, 440)], fill=ink)
    d.ellipse([250, 395, 360, 490], fill=chrome); d.ellipse([276, 420, 334, 466], fill=ink)
    d.polygon([(230, 318), (262, 262), (340, 244), (412, 268), (430, 322), (340, 352), (250, 356)], fill=red)
    d.polygon([(268, 280), (340, 258), (396, 274), (330, 286)], fill=(255, 130, 130))
    d.polygon([(90, 322), (150, 296), (268, 318), (262, 352), (170, 350)], fill=ink)      # the seat
    d.polygon([(62, 318), (150, 300), (176, 348), (92, 386)], fill=dred)
    d.arc([40, 340, 240, 540], 195, 330, fill=red, width=34)
    d.arc([356, 340, 564, 548], 205, 320, fill=red, width=34)
    d.line([(392, 245), (352, 196), (306, 190)], fill=chrome, width=18)
    d.ellipse([285, 176, 325, 204], fill=ink)
    d.ellipse([404, 236, 478, 310], fill=chrome); d.ellipse([420, 250, 466, 296], fill=(255, 250, 205))
    for x, y, r in ((92, 110, 34), (500, 150, 46), (470, 650, 26), (110, 650, 30)):
        pts = [(x + (r if k % 2 == 0 else r * 0.35) * math.sin(k * math.pi / 4), y - (r if k % 2 == 0 else r * 0.35) * math.cos(k * math.pi / 4)) for k in range(8)]
        d.polygon(pts, fill=(255, 255, 255))
    d.rectangle([0, 660, W, H], fill=(24, 30, 66))
    for k, (c, w) in enumerate((((255, 255, 255), 420), ((255, 196, 40), 300), ((222, 24, 36), 180))):
        d.rounded_rectangle([40, 682 + k * 24, 40 + w, 694 + k * 24], 6, fill=c)
    d.rectangle([8, 8, W - 9, H - 9], outline=(255, 255, 255), width=14)
    return im


def brochure(b):
    root = kit.empty((0.8, -0.62, -0.46), "brochure"); root.parent = b.root; root.rotation_euler = (0, 0.1, -0.06)
    s = sheet(0.92, 1.16, image_mat("brochure", brochure_picture(), emit=0.16, rough=0.25))
    bk = box((0, 0.02, 0), (0.93, 0.025, 1.17), photo.plain("F4F1E6", 0.6))
    for o in (s, bk):
        o.parent = root
    return root


def verdict():
    tv.hall()
    level = tv.stage((0.0, 2.3), radii=(2.25, 1.85), side="200C44", top="B4ACC4")
    tv.flats(-2.9, 2.9, 4.95, 4.3, 7, "1C0C40", 0.18)
    meter()
    flag(-2.12, 3.85, "E0101C", 1, 0)
    flag(2.12, 3.85, "0FB04A", -1, 0)
    for s, col in ((-1, "FF2A30"), (1, "22E868")):
        x = s * 0.66
        zz = level(x, 1.9)
        rod((x, 1.9, zz), (x, 1.9, zz + 0.16), 0.46, photo.plain("E9E4F0", 0.15), seg=56)
        rod((x, 1.9, zz + 0.16), (x, 1.9, zz + 0.19), 0.49, photo.plain("C9A24A", 0.22, 1.0), seg=56)
        kit.tube([(x + 0.47 * math.cos(k * math.tau / 32), 1.9 + 0.47 * math.sin(k * math.tau / 32), zz + 0.09) for k in range(33)], 0.016, kit.glow(col, 4.0))
        tv.point((x, 1.3, zz + 0.1), 1.6, col, 0.05)
    tv.tv_wall((-2.35, 3.0), 1, 3, ("bars", tv.LIVE, "grid"), rz=0.55)
    tv.tv_wall((2.4, 3.0), 1, 3, (tv.LIVE, "snow", "bars"), rz=-0.55)
    tv.rig(at=(0.0, 1.9), back=(tv.PINK, "FFE2BC", tv.CYAN, tv.VIOLET), watts=120, key=200, fill=75)
    tv.studio_camera((-2.0, -0.15, 0), -0.6)
    tv.air(0.010)
    return level


def state_light(loc, target, watts, states, size=0.8):
    o = kit.area("state_light", loc, target, watts, "FFFFFF", size)
    fr = [f for f, _, _ in states]
    for i in range(3):
        tv.keys(o.data, "color", fr, [kit.rgb(c)[i] for _, c, _ in states], i, "CONSTANT")
    tv.keys(o.data, "energy", fr, [watts * k for _, _, k in states], 0, "CONSTANT")
    o.visible_camera = False
    return o


with D.place("meter", exposure=1.6, bounds=tv.BOUNDS):
    level = verdict()
    verdicts = [(1, "FFC060", 0.25), (F(T_GREEN), "22FF70", 0.9), (F(21.5), "FFC060", 0.25), (F(23.05), "FF1820", 1.1)]
    state_light((-2.3, 0.9, 3.2), (0.0, 2.4, 0.9), 55, verdicts)
    state_light((2.3, 2.4, 3.2), (0.0, 2.6, 0.9), 55, verdicts)
    tv.confetti(at=(0.3, 1.9), level=level, start=F(T_GREEN), end=F(T_BROCHURE) + 6, n=240, lying=260, keep=(0.66, 1.9),
                cols=("22C860", "E8ECF0", "D9A425"), seed=31)
    zp = level(0.66, 1.9) + 0.19
    b4 = papa((-0.66, 1.9, zp), rz=0.15)
    m4 = mummy((0.66, 1.9, zp), rz=-0.15)
    b4.mood("shocked", 1); b4.mood("determined", F(17.6)); b4.mood("happy", F(T_GREEN)); b4.mood("grin", F(T_BROCHURE)); b4.mood("worried", F(23.15))
    b4.pose(1, F(T_GREEN) - 1, bob=0.4, lean=0.15)
    b4.pose(F(T_GREEN), F(T_BROCHURE) - 1, bob=0.8, cheer=0.3)
    b4.pose(F(T_BROCHURE), F(23.1), bob=0.8, hold=1.0)
    b4.pose(F(23.1) + 1, FRAMES, bob=0.2, hold=1.0, lean=-0.35)
    m4.mood("happy", 1); m4.mood("smug", F(17.2)); m4.mood("wink", F(T_GREEN) + 8); m4.mood("grin", F(20.6)); m4.mood("shocked", F(T_BROCHURE) + 8); m4.mood("bored", F(23.2))
    m4.pose(1, F(T_GREEN) - 1, bob=0.5, point=0.35)
    m4.pose(F(T_GREEN), F(T_BROCHURE) - 1, bob=0.9, cheer=0.85)
    m4.pose(F(T_BROCHURE), FRAMES, bob=0.35, lean=0.2)
    m4.hop(F(T_GREEN) + 6, 0.4)
    br = brochure(b4)
    kit.show_between(br, F(T_BROCHURE))
    anger_mark((0.94, 1.55, 1.96), 0.11, F(23.3), FRAMES + 1, seed=3)
    steady(b4); b4.finish(FRAMES); m4.finish(FRAMES)


# =====================================================================================================
# the shots: soft cuts inside a set, blends between sets (this Reel's camera test)
# =====================================================================================================
D.hook(0.0, 0.6, 1.2, drop=False)
# angry
D.shot(T_BANK, T_MUMMY, "bank", b1, size="medium", angle="high", move="crane_down", amount=0.3, open="drop",
       pos=(0.14, -1.05, 3.75), look=(0.0, 1.55, 1.56), lens=37, note="trend: Papa from steeply above, bursting angry")
D.shot(T_MUMMY, T_BOOK, "bank", b1, size="full", angle="eye", move="truck_left", amount=0.4,
       pos=(0.0, -2.9, 2.05), look=(0.14, 1.8, 1.55), lens=36, note="Mummy walks off from the teller with cash")
D.shot(T_BOOK, T_KITCHEN, "bank", (-0.86, 1.72, 1.19), size="ecu", angle="high", move="pedestal_down", amount=0.35, height=0.3,
       pos=(-0.86, 0.4, 2.5), look=(-0.86, 1.85, 1.43), lens=48, note="the passbook: a red row every month")
# pleading
D.shot(T_KITCHEN, T_OPEN, "kitchen", b2, size="full", angle="high", move="arc_right", amount=0.4,
       pos=(0.0, -2.65, 2.8), look=(0.08, 1.9, 1.3), lens=40, into="blend", note="Papa pleads, Mummy pours chai")
# the almirah
D.shot(T_OPEN, T_CASH, "bedroom", m3, size="full", angle="eye", move="truck_right", amount=0.35,
       pos=(0.0, -2.55, 1.8), look=(0.08, 2.6, 1.66), lens=31, into="defocus", note="the doors swing open on gold light")
D.shot(T_CASH, T_GRIN, "bedroom", (AX, 3.2, 1.22), size="close", angle="eye", move="tilt_down", amount=0.35, height=0.5,
       pos=(AX, 1.3, 1.62), look=(AX, 3.2, 1.52), lens=41, note="twelve bundles: the emergency fund")
# delighted
D.shot(T_GRIN, T_DANCE, "bedroom", b3, size="medium", angle="low", move="pedestal_up", amount=0.6, yaw=10, frame="center",
       screen_y=0.69, note="shock turns to joy")
D.shot(T_DANCE, T_METER, "bedroom", b3, size="full", angle="eye", move="arc_left", amount=0.8,
       pos=(-0.25, -2.6, 1.7), look=(0.0, 1.8, 1.72), lens=37, note="the dance, mirror ball and foil")
# the verdicts
D.shot(T_METER, T_GREEN, "meter", m4, size="wide", angle="eye", move="crane_down", amount=0.35,
       pos=(0.0, -3.7, 2.05), look=(0.0, 2.2, 2.05), lens=38, into="blend", note="why hide it: the flag meter wavers")
D.shot(T_GREEN, T_BROCHURE, "meter", m4, size="medium", angle="low", move="arc_left", amount=0.6,
       pos=(0.75, -1.55, 1.15), look=(0.45, 2.3, 1.95), lens=40, note="Mummy: the needle swings green")
D.shot(T_BROCHURE, T_RED, "meter", b4, size="medium", angle="eye", move="pedestal_down", amount=0.5,
       pos=(-0.42, -1.55, 1.68), look=(-0.45, 1.9, 1.85), lens=46, note="Papa pulls out the bike brochure")
D.shot(T_RED, FRAMES / 30, "meter", b4, size="full", angle="low", move="dolly_out", amount=0.35,
       pos=(-0.1, -2.95, 1.3), look=(-0.08, 2.2, 2.2), lens=37, note="very, very red: the needle slams the stop")
D.flash(T_CASH, 0.7)
D.flash(T_RED + 0.08, 0.9)
D.punch(T_RED + 0.1, 1.0)
D.finish()


# =====================================================================================================
# the words (all from meta.json) and the mood row
# =====================================================================================================
ov = Overlay(S)


def icon_mat(name, img, dim):
    path = os.path.join(tempfile.gettempdir(), f"rxt_icon_{name}_{int(dim)}.png")
    if dim:
        a = img.getchannel("A")
        img = Image.blend(img.convert("RGB"), Image.new("RGB", img.size, (30, 26, 40)), 0.62).convert("RGBA")
        img.putalpha(a.point(lambda v: int(v * 0.82)))
    img.save(path)
    m = bpy.data.materials.new(f"icon_{name}_{int(dim)}"); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    t = nt.nodes.new("ShaderNodeTexImage"); t.image = bpy.data.images.load(path)
    e = nt.nodes.new("ShaderNodeEmission"); tr = nt.nodes.new("ShaderNodeBsdfTransparent"); mx = nt.nodes.new("ShaderNodeMixShader")
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    nt.links.new(t.outputs["Color"], e.inputs["Color"]); nt.links.new(t.outputs["Alpha"], mx.inputs["Fac"])
    nt.links.new(tr.outputs[0], mx.inputs[1]); nt.links.new(e.outputs[0], mx.inputs[2]); nt.links.new(mx.outputs[0], out.inputs["Surface"])
    return m


def disc_image(kind, ring):
    """A round badge: one of the buddy's own faces (the mood), or the two flags; a ring round it."""
    N = 512
    if kind == "flags":
        im = Image.new("RGB", (N, N), (48, 30, 92)); d = ImageDraw.Draw(im)
        for x, col, s in ((236, (232, 30, 40), -1), (276, (30, 200, 90), 1)):
            d.line([(x, 110), (x, 410)], fill=(240, 240, 244), width=20)
            d.polygon([(x + s * 8, 112), (x + s * 168, 146), (x + s * 140, 196), (x + s * 172, 250), (x + s * 8, 232)], fill=col)
    else:
        im = buddy._paint(kind, "gold", False).resize((N, N), Image.LANCZOS)
    mask = Image.new("L", (N * 2, N * 2), 0); ImageDraw.Draw(mask).ellipse([4, 4, N * 2 - 4, N * 2 - 4], fill=255)
    out = im.convert("RGBA"); out.putalpha(mask.resize((N, N), Image.LANCZOS))
    ImageDraw.Draw(out).ellipse([10, 10, N - 10, N - 10], outline=ring, width=30)
    return out


def icon(x, y, r, m, start, end):
    me = bpy.data.meshes.new("icon")
    me.from_pydata([(-r, -r, 0), (r, -r, 0), (r, r, 0), (-r, r, 0)], [], [(0, 1, 2, 3)])
    uv = me.uv_layers.new(name="UVMap")
    for i, c in enumerate(((0, 0), (1, 0), (1, 1), (0, 1))):
        uv.data[i].uv = c
    me.materials.append(m); o = bpy.data.objects.new("icon", me); ov.scene.collection.objects.link(o)
    o.location = (x, y, 0.3)
    kit.show_between(o, start, end)
    return o


def mood_row():
    """Four badges along the top: angry, pleading, dancing, then the flags. The one Papa is in lights up."""
    stages = (("determined", 1, F(T_KITCHEN)), ("worried", F(T_KITCHEN), F(T_GRIN) + 9), ("grin", F(T_GRIN) + 9, F(T_METER)), ("flags", F(T_METER), FRAMES + 1))
    Y = 8 - 16 * 0.137
    for i, (kind, a, b) in enumerate(stages):
        x = (i - 1.5) * 1.05
        on = icon_mat(kind, disc_image(kind, (255, 206, 60, 255)), False)
        off = icon_mat(kind + "_off", disc_image(kind, (200, 200, 210, 255)), True)
        if a > 1:
            icon(x, Y, 0.27, off, 1, a)
        o = icon(x, Y, 0.27, on, a, b if b <= FRAMES else None)
        if b <= FRAMES:
            icon(x, Y, 0.27, off, b, None)
        for f, k in ((a, 0.8), (a + 4, 1.45), (a + 8, 1.25)):
            kit.key(o, "scale", f, (k, k, 1))


mood_row()


def words(a, b):
    return F(a), (F(b) if b is not None else None)


a, b = 1, F(T_MUMMY)
ov.text("LALALA PIPIPI!", "line", a, b, y=0.195, color="gold")
ov.text("Papa found the", "line", F(0.6), b, y=0.278, pop="slam")
ov.text("joint account.", "line", F(1.2), b, y=0.355, hi="joint", pop="slam")
a, b = words(T_MUMMY, T_KITCHEN)
ov.text("Mummy takes out", "line", a, b, y=0.19)
ov.text("₹3,000", "hero", F(3.65), b, y=0.29, color="gold", pop="slam")
ov.text("every month!", "line", F(4.85), b, y=0.39, pop="slam")
a, b = words(T_KITCHEN, T_OPEN)
ov.text("Please...", "line", a, b, y=0.2)
ov.text("tell Papa why?", "line", F(7.05), b, y=0.285, hi="why?")
a, b = words(T_OPEN, T_CASH)
ov.text("She opens the", "line", a, b, y=0.19)
ov.text("steel almirah.", "line", a + 5, b, y=0.268, hi="almirah.")
a, b = words(T_CASH, T_DANCE)
ov.text("₹36,000", "hero", a, b, y=0.205, color="gold", pop="slam")
ov.text("for emergencies!", "line", F(12.6), b, y=0.308, pop="slam")
ov.text("₹3,000 × 12 months", "label", F(12.85), b, y=0.39)
a, b = words(T_DANCE, T_METER)
ov.text("LALALA!", "hero", a, b, y=0.21, color="gold", pop="slam")
ov.text("Papa's dancing!", "line", a + 8, b, y=0.31)
a, b = words(T_METER, T_GREEN)
ov.text("Why hide it?", "line", a, b, y=0.19)
ov.text("If Papa knew,", "line", F(17.3), b, y=0.265)
ov.text("it'd be a bike.", "line", F(18.1), b, y=0.34, hi="bike.", pop="slam")
a, b = words(T_GREEN, T_BROCHURE)
ov.text("Mummy:", "line", a, b, y=0.19)
ov.text("GREEN FLAG", "hero", a + 5, b, y=0.29, color="3CFF8A", pop="slam")
a = F(T_BROCHURE)
ov.text("Papa's bike", "line", a, None, y=0.195)
ov.text("brochure:", "line", a, None, y=0.265)
ov.text("very, very", "line", F(22.55), None, y=0.335, pop="slam")
# no dark box over the meter: a white edge round the red letters instead
last = ov.text("RED.", "hero", F(T_RED), None, y=0.418, color="E80C0C", pop="slam")
for o in list(last.children):           # the edge is a fatter copy of the letters, just behind them
    e = o.copy(); e.data = o.data.copy(); ov.scene.collection.objects.link(e)
    e.data.offset = 0.065; e.location.z -= 0.1; e.data.materials[0] = ov._mat("FFFFFF")

render.run(S, ov, render.cli())
