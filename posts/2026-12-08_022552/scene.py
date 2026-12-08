"""Coin Noir: "The case of the missing ₹4,500". A detective's office at night.

python reels_blender.py run <folder> -- --start 1 --end 40 --out frames
Everything is keyframed from a fixed seed, so any frame renders the same on any machine.
"""
import os, sys, math, random
SKILL = os.environ.get("STYLE_SKILL", os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, SKILL)
import bpy, bmesh
from mathutils import Vector
import kit, noir, render
from buddy import Buddy
from typography import Overlay

FRAMES = 690            # round(23.0 * 30)

# the money maths, computed here (the text on screen is typed to match)
assert 20 * 30 == 600 and 600 + 199 == 799 and 150 * 30 == 4500 and 4500 * 12 == 54000

kit.reset(seed=41)
S = render.setup(frames=FRAMES)
S.render.use_motion_blur = False        # keeps a frame under the 35 s budget (same for the whole Reel)
noir.look()
B = noir.B

# ---------------------------------------------------------------- helpers
def spot(name, loc, target, energy, size_deg=50, blend=0.25, col=(1, 0.93, 0.8), soft=0.05):
    l = bpy.data.lights.new(name, "SPOT"); l.energy = energy; l.color = col
    l.spot_size = math.radians(size_deg); l.spot_blend = blend; l.shadow_soft_size = soft
    o = bpy.data.objects.new(name, l); bpy.context.scene.collection.objects.link(o)
    o.location = loc; kit.aim(o, target)
    return o

def key_energy(o, pairs):
    for f, e in pairs:
        o.data.energy = e; o.data.keyframe_insert("energy", frame=f)

def cone(loc, r1, r2, d, m, v=24, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cone_add(vertices=v, radius1=r1, radius2=r2, depth=d, location=loc, rotation=rot)
    o = bpy.context.object; o.data.materials.append(m)
    for p in o.data.polygons:
        p.use_smooth = True
    return o

# materials (colours all turn grey; only gold survives the grade)
wood = kit.mat("4A4642", 0.32, bump=0.25, scale=70)       # woods are kept neutral: a warm brown would survive the grade like gold
wood2 = kit.mat("3A3733", 0.3, bump=0.25, scale=70)
wood3 = kit.mat("57534E", 0.34, bump=0.25, scale=70)
desk_m = kit.mat("46423E", 0.28, coat=0.3, bump=0.12, scale=45)
metal = kit.mat("23252A", 0.4, 0.7, bump=0.2, scale=40)
steel = kit.mat("8E949C", 0.3, 0.9)
paper = kit.mat("C9C4B8", 0.9)
paper2 = kit.mat("B3AC9C", 0.9)
folder_m = kit.mat("A89B80", 0.85)
ink_m = kit.mat("0C0C0E", 0.6)
plaster = kit.mat("77736C", 0.85, bump=0.35, scale=8)

# ---------------------------------------------------------------- THE SET: a detective's office at night
# floor: dark planks, rug under the desk
for i in range(34):
    B.box((-4.2 + i * 0.25, 2.0, -0.01), (0.24, 14, 0.02), (wood, wood2, wood3)[random.randrange(3)])
B.box((-0.3, 0.4, 0.012), (3.9, 3.4, 0.02), kit.mat("26272B", 1.0, bump=0.4, scale=90))

# back wall: brick with a window opening (x -2.7..-0.5, z 1.6..4.6) and a case board on the right
brk = noir.brick("827B76", mortar="2A2827", side="y")
for loc, size in (((-5.85, 5.0, 4.5), (6.3, 1.0, 9)), ((4.25, 5.0, 4.5), (9.5, 1.0, 9)),
                  ((-1.6, 5.0, 0.8), (2.2, 1.0, 1.6)), ((-1.6, 5.0, 6.8), (2.2, 1.0, 4.4))):
    kit.cube(loc, size, brk)
B.box((-0.2, 4.4, 0.45), (12, 0.14, 0.9), kit.mat("2F2D2B", 0.45, bump=0.3, scale=30))      # wainscot
B.box((-0.2, 4.36, 0.92), (12, 0.2, 0.07), kit.mat("3B3835", 0.4))
# window frame, sill, mullions
for loc, size in (((-1.6, 4.4, 1.55), (2.7, 0.3, 0.14)), ((-1.6, 4.42, 4.65), (2.6, 0.2, 0.16)),
                  ((-2.72, 4.42, 3.1), (0.12, 0.2, 3.1)), ((-0.48, 4.42, 3.1), (0.12, 0.2, 3.1)),
                  ((-1.6, 4.44, 3.1), (0.07, 0.1, 3.0)), ((-1.6, 4.44, 2.6), (2.2, 0.1, 0.07))):
    B.box(loc, size, kit.mat("1B1816", 0.5), bev=0.01)
for k in range(15):                                         # half-drawn blind, slats tilted a little
    B.box((-1.6, 4.3, 4.5 - k * 0.095), (2.12, 0.14, 0.03), kit.mat("A9A59C", 0.5), rot=(0.55, 0, 0))
B.box((-1.6, 4.28, 3.1), (0.015, 0.015, 2.8), kit.mat("1A1A1A", 0.5))                       # cord
B.box((-1.6, 4.3, 3.05), (2.14, 0.12, 0.05), kit.mat("1A1A1A", 0.5))                         # bottom bar
# the night city outside: dim glow, a scatter of distant windows (they blur into bokeh)
kit.plane((-1.6, 24, 6.0), (60, 18), kit.glow("8FA0B8", 0.22), rot=(math.pi / 2, 0, 0))
dot_a, dot_b = kit.glow("E8F0FF", 7), kit.glow("FFF3E0", 5)
for _ in range(70):
    B.box((random.uniform(-12, 10), 23.5, random.uniform(0.2, 9)), (random.uniform(0.2, 0.5), 0.1, random.uniform(0.2, 0.6)),
          random.choice((dot_a, dot_b)))

# rain outside the window only (keyframed loop, no simulation)
def window_rain(sheets=2, n=360, height=14.0, speed=24.0):
    m = kit.glow("D5DFEC", 1.4)
    for s in range(sheets):
        me = bpy.data.meshes.new("rain"); bm = bmesh.new()
        drops = [(random.uniform(-4, 1.5), random.uniform(5.0, 9.0), random.uniform(0, height), random.uniform(0.4, 0.8))
                 for _ in range(n // sheets)]
        for rep in (0, 1):
            for x, y, z0, L in drops:
                z = z0 + rep * height
                v = [bm.verts.new((x + dx, y, z + dz)) for dx, dz in ((0, 0), (0.014, 0), (0.014, L), (0, L))]
                bm.faces.new(v)
        bm.to_mesh(me); bm.free()
        o = bpy.data.objects.new("rain", me); bpy.context.scene.collection.objects.link(o); me.materials.append(m)
        o.visible_shadow = False
        period = height / speed * 30; off = s * height / sheets
        kit.key(o, "location", 1, (0, 0, -off)); kit.key(o, "location", 1 + round(period), (0, 0, -off - height))
        noir._linear_cycle(o)
window_rain()

# filing cabinet, coat rack with trench coat and hat, a ceiling fan: the room has stuff in it
cab = kit.mat("2B2E31", 0.4, 0.6, bump=0.3, scale=30)
B.box((-3.9, 3.7, 0.9), (1.0, 1.0, 1.8), cab, bev=0.02)
for k in range(4):
    B.box((-3.9, 3.19, 0.28 + k * 0.42), (0.8, 0.03, 0.34), kit.mat("1D1F22", 0.4, 0.6))
    B.box((-3.9, 3.16, 0.28 + k * 0.42), (0.28, 0.04, 0.04), steel)
B.cyl((3.9, 3.6, 1.0), 0.04, 2.0, metal, 10)
B.box((3.9, 3.6, 0.04), (0.6, 0.6, 0.08), metal)
for k in range(4):
    a = k * math.pi / 2
    B.box((3.9 + 0.2 * math.cos(a), 3.6 + 0.2 * math.sin(a), 1.95), (0.4, 0.04, 0.04), metal, rz=a)
coat_m = kit.mat("1A1B1E", 0.8, bump=0.3, scale=20)
kit.ball((3.9, 3.35, 1.2), (0.42, 0.22, 0.85), coat_m, 16)
kit.cyl((3.9, 3.35, 1.95), 0.5, 0.04, ink_m, 20)
kit.cyl((3.9, 3.35, 2.1), 0.28, 0.25, ink_m, 20)
# ceiling fan, slowly turning, high above the desk (a moving silhouette)
fan_root = kit.empty((0.6, 2.2, 6.2), "fan")
kit.cyl((0, 0, 0.5), 0.03, 1.0, metal, 8).parent = fan_root
for k in range(4):
    bl = kit.cube((0.8 * math.cos(k * math.pi / 2), 0.8 * math.sin(k * math.pi / 2), 0), (1.4, 0.22, 0.03), kit.mat("1B1C1F", 0.5),
                  rz=k * math.pi / 2)
    bl.parent = fan_root
kit.key(fan_root, "rotation_euler", 1, (0, 0, 0)); kit.key(fan_root, "rotation_euler", FRAMES, (0, 0, math.tau * 3))
kit.cyl((0.6, 2.2, 6.2), 0.15, 0.2, metal, 12)
noir._linear_cycle(fan_root)      # steady speed

# ---------------------------------------------------------------- the desk and what is on it
B.box((0, 0.3, 0.95), (2.9, 1.3, 0.09), desk_m, bev=0.02)
B.box((-1.2, 0.3, 0.45), (0.5, 1.1, 0.9), wood2); B.box((1.2, 0.3, 0.45), (0.5, 1.1, 0.9), wood2)
B.box((0, 0.88, 0.5), (2.0, 0.05, 0.8), wood2)
B.box((0, -0.34, 0.5), (1.9, 0.04, 0.78), wood)                                   # modesty panel
for sx in (-1.2, 1.2):
    for k in range(3):
        B.box((sx, -0.27, 0.2 + k * 0.28), (0.44, 0.03, 0.22), wood3, bev=0.005)
        B.box((sx, -0.3, 0.2 + k * 0.28), (0.16, 0.03, 0.03), steel)
B.box((-0.1, 0.25, 1.0), (1.3, 0.8, 0.02), kit.mat("15171A", 0.8))                 # blotter
for k, (x, y, rz) in enumerate(((0.0, 0.1, 0.1), (0.1, 0.12, -0.15), (-0.1, 0.18, 0.3))):          # case files
    B.box((x - 0.3, y + 0.15, 1.03 + k * 0.035), (0.62, 0.8, 0.03), folder_m, rz=rz)
B.box((-0.45, 0.6, 1.1), (0.5, 0.35, 0.18), paper2, rz=0.2)                         # papers
B.cyl((0.45, 0.65, 1.1), 0.12, 0.2, steel, 16)                                      # mug
B.cyl((0.1, -0.05, 1.01), 0.2, 0.04, kit.mat("20262B", 0.3, 0.6), 18)               # ashtray
# rotary phone
B.box((-0.75, 0.2, 1.08), (0.36, 0.46, 0.14), ink_m, bev=0.03)
B.box((-0.75, 0.2, 1.2), (0.2, 0.46, 0.06), ink_m, bev=0.02, rot=(0, 0.1, 0))
B.cyl((-0.75, 0.0, 1.16), 0.1, 0.03, steel, 14, rot=(math.pi / 2, 0, 0))
# banker's lamp (left): base, stem, hooded shade and a hot bulb
B.cyl((-1.45, 0.5, 1.02), 0.22, 0.06, metal, 18)
B.cyl((-1.45, 0.5, 1.3), 0.035, 0.55, metal, 10)
shade = cone((-1.45, 0.42, 1.78), 0.34, 0.17, 0.28, kit.mat("1F2A24", 0.35, 0.4), rot=(0.35, 0, 0))
bulb = kit.ball((-1.45, 0.4, 1.7), 0.09, kit.glow("FFF1D8", 60))
lamp_l = spot("desk_lamp", Vector((-1.45, 0.38, 1.66)), Vector((-0.6, 0.3, 1.0)), 0, 62, 0.35, (1, 0.9, 0.72), 0.04)
for f, e, sc in ((1, 1500, 0.6), (3, 3200, 1), (4, 200, 0.2), (6, 2800, 1), (7, 300, 0.3), (9, 3200, 1), (FRAMES - 6, 3200, 1),
                 (FRAMES - 3, 400, 0.3), (FRAMES, 0, 0.01)):
    key_energy(lamp_l, [(f, e)]); kit.key(bulb, "scale", f, (sc * 0.09,) * 3)
B.flush("office")

# the receipt spike: 30 slips = 30 days, adding up slowly through the story (the fair clue)
spike_x, spike_y = 1.0, 0.0
kit.cyl((spike_x, spike_y, 1.03), 0.16, 0.06, metal, 16)
kit.cyl((spike_x, spike_y, 1.45), 0.014, 0.8, steel, 8)
rng = random.Random(5)
slip_frames = [1] * 8 + [round(112 + (i * 17.2)) for i in range(22)]
for i in range(30):
    s = kit.cube((spike_x + rng.uniform(-0.03, 0.03), spike_y + rng.uniform(-0.03, 0.03), 1.07 + i * 0.019),
                 (0.34, 0.42, 0.012), paper if i % 2 else paper2, rz=rng.uniform(-0.35, 0.35))
    if slip_frames[i] > 1:
        kit.show_between(s, slip_frames[i])
        for df, k in ((0, 1.5), (3, 0.95), (6, 1.0)):
            kit.key(s, "scale", slip_frames[i] + df, (k, k, 1))

# the case board on the wall (right): cork, three suspect cards, one empty silhouette, strings
BX, BY, BZ = 1.3, 4.34, 2.75
kit.cube((BX, BY + 0.05, BZ), (3.0, 0.08, 3.3), kit.mat("5A5650", 0.9, bump=0.7, scale=60))
for loc, size in (((BX, BY - 0.02, BZ + 1.68), (3.12, 0.1, 0.1)), ((BX, BY - 0.02, BZ - 1.68), (3.12, 0.1, 0.1)),
                  ((BX - 1.52, BY - 0.02, BZ), (0.1, 0.1, 3.3)), ((BX + 1.52, BY - 0.02, BZ), (0.1, 0.1, 3.3))):
    kit.cube(loc, size, kit.mat("2B2927", 0.4))
card_m = kit.mat("77736A", 0.9)
card_dark = kit.mat("4A4B50", 0.9)
pin_m = kit.mat("3A3A3C", 0.3, 0.6)
CARD_Z = BZ + 0.98
cards = []
for i, x in enumerate((BX - 0.95, BX, BX + 0.95)):
    c = kit.cube((x, BY - 0.01, CARD_Z), (0.8, 0.02, 0.95), card_m, rz=(-0.04, 0.03, -0.02)[i])
    kit.ball((x, BY - 0.04, CARD_Z + 0.34), 0.035, pin_m, 8)
    cards.append((x, c))
# icons on the cards: a chai glass, a phone, a coin (a loan is money, so it is gold)
x0 = cards[0][0]
kit.cyl((x0, BY - 0.05, CARD_Z - 0.02), 0.13, 0.3, steel, 16, rot=(math.pi / 2, 0, 0))
kit.cyl((x0, BY - 0.075, CARD_Z - 0.02), 0.115, 0.02, kit.mat("20150F", 0.5), 16, rot=(math.pi / 2, 0, 0))
x1 = cards[1][0]
kit.cube((x1, BY - 0.05, CARD_Z - 0.02), (0.2, 0.025, 0.36), ink_m, bev=0.01)
kit.cube((x1, BY - 0.065, CARD_Z - 0.02), (0.16, 0.005, 0.29), kit.glow("DDE6F2", 2.5))
x2 = cards[2][0]
kit.coin((x2, BY - 0.07, CARD_Z - 0.02), 0.19, (math.pi / 2, 0, 0))
# the empty silhouette card: the culprit nobody has pictured yet (replaced by the coin grid on the reveal)
sil_card = kit.cube((BX, BY - 0.01, BZ - 0.62), (2.5, 0.02, 1.75), card_dark)
sil = [kit.ball((BX, BY - 0.05, BZ - 0.42), (0.26, 0.06, 0.26), kit.mat("0E0E10", 0.8), 14),
       kit.ball((BX, BY - 0.05, BZ - 0.95), (0.5, 0.06, 0.36), kit.mat("0E0E10", 0.8), 14)]
for o in sil:
    kit.show_between(o, 1, 474)
# strings from the three cards down to the empty card
strmat = kit.mat("8A8A8E", 0.8)
for x, c in cards:
    kit.tube([(x, BY - 0.045, CARD_Z - 0.4), (x * 0.5 + BX * 0.5, BY - 0.045, BZ - 0.1), (BX, BY - 0.045, BZ - 0.3)], 0.006, strmat, "string")
# crosses: the numbers clear each suspect (timed with the text)
def cross(x, frame):
    for ang in (0.9, -0.9):
        p = kit.cube((x, BY - 0.09, CARD_Z), (0.9, 0.015, 0.075), kit.mat("050506", 0.5))
        p.rotation_euler.y = ang
        kit.show_between(p, frame)
        for df, k in ((0, 1.7), (3, 0.92), (6, 1.0)):
            kit.key(p, "scale", frame + df, (k, k, k))
for (x, c), fr in zip(cards, (232, 288, 344)):
    cross(x, fr)
# the culprit grid: 30 gold coins, one per day, popping in on the reveal
for i in range(30):
    cx = BX + (i % 6 - 2.5) * 0.36
    cz = BZ - 0.62 + (2 - i // 6) * 0.3
    c = kit.coin((cx, BY - 0.07, cz), 0.15, (math.pi / 2, 0, 0))
    f0 = 476 + i
    kit.show_between(c, f0)
    for df, k in ((0, 0.2), (3, 1.35), (6, 0.95), (9, 1.0)):
        kit.key(c, "scale", f0 + df, (k, k, k))
# case-board lights, one per card, on in turn; the silhouette gets a hard light on the reveal
# one searchlight that moves from card to card (keeps the light count, and the frame time, down)
btgt = kit.empty((cards[0][0], BY, CARD_Z), "board_target")
bspot = spot("board", Vector((BX + 0.6, 0.2, 5.4)), Vector((cards[0][0], BY, CARD_Z)), 0, 22, 0.4, (1, 0.96, 0.88), 0.05)
tc = bspot.constraints.new("TRACK_TO"); tc.target = btgt; tc.track_axis = "TRACK_NEGATIVE_Z"; tc.up_axis = "UP_Y"
for f, p in ((1, (cards[0][0], BY, CARD_Z)), (232, (cards[0][0], BY, CARD_Z)), (248, (cards[1][0], BY, CARD_Z)),
             (288, (cards[1][0], BY, CARD_Z)), (304, (cards[2][0], BY, CARD_Z)), (358, (cards[2][0], BY, CARD_Z)),
             (366, (BX, BY, BZ - 0.55)), (FRAMES, (BX, BY, BZ - 0.55))):
    kit.key(btgt, "location", f, p)
key_energy(bspot, [(1, 0), (185, 0), (189, 1500), (356, 1500), (361, 0), (468, 0), (473, 1700), (556, 1700), (562, 0)])

# ---------------------------------------------------------------- lights
# the blind light: a hard spot through slats, from front left (the slats are invisible to the camera)
src, tgt = Vector((-4.6, -3.6, 5.4)), Vector((-0.3, 1.5, 1.4))
d = (tgt - src).normalized(); panel = src + d * 1.2; yaw = math.atan2(d.y, d.x)
slat = kit.mat("0A0A0A", 0.9)
for k in range(15):
    s = kit.cube(panel + Vector((0, 0, (k - 7) * 0.105)), (0.02, 2.2, 0.052), slat, rz=yaw)
    s.visible_camera = False
blind = spot("blinds", src, tgt, 4600, 36, 0.05, (1, 0.96, 0.88), 0.02)
key_energy(blind, [(1, 3200), (2, 6500), (3, 1500), (5, 4600)])   # the flash: frame 1 is already lit enough for a thumbnail
# cold rims from behind (tight spots that shine away from the case board), so the buddy's edge parts from the dark
rim = spot("rim_b", Vector((1.2, 3.3, 3.4)), Vector((-0.6, 1.7, 1.5)), 1800, 28, 0.4, (0.82, 0.89, 1.0), 0.3)
rim2 = spot("rim_c", Vector((-2.8, 3.3, 3.4)), Vector((-0.6, 1.7, 1.5)), 1100, 28, 0.4, (0.9, 0.93, 1.0), 0.3)
key_energy(rim, [(1, 3600), (4, 1800), (FRAMES, 1800)])
kit.area("fill_f", Vector((0.6, -4.2, 1.6)), (-0.6, 1.7, 1.5), 45, "FFE6BF", 5)   # low: a stronger one mirrors white in the coins
kit.area("fill_side", Vector((-4.2, -3.0, 1.2)), (0.0, 0.2, 0.7), 260, "DDE4F2", 4)  # from the side, so it never mirrors in the coins
kit.area("wall_rake", Vector((-3.0, 3.0, 7.0)), (0.6, 4.5, 3.6), 650, "C5D3E8", 7)    # cold light grazing the brick

# ---------------------------------------------------------------- the detective
b = Buddy(loc=(-0.45, 1.7, 0), scale=0.92)
# the fedora (an accessory on top of the buddy; the buddy itself is untouched)
hat_m = kit.mat("1B1B1E", 0.55, bump=0.1, scale=40)
band_m = kit.mat("5A5A60", 0.5)
hat = kit.empty((0, -0.05, 0.9), "fedora"); hat.parent = b.root; hat.rotation_euler.x = 0.2
for o in (kit.cyl((0, 0, 0), 1.08, 0.05, hat_m, 28, smooth=True), kit.cyl((0, 0.02, 0.23), 0.56, 0.46, hat_m, 24, smooth=True),
          kit.cyl((0, 0.02, 0.1), 0.585, 0.12, band_m, 24, smooth=True)):
    o.parent = hat
b.mood("worried", 1)
for f, m in ((110, "determined"), (136, "worried"), (190, "determined"), (236, "worried"), (246, "determined"),
             (292, "worried"), (302, "determined"), (348, "sad"), (372, "bored"), (414, "determined"),
             (432, "shocked"), (474, "shocked"), (506, "grin"), (548, "smug"), (576, "determined"), (608, "wink")):
    b.mood(m, f)
b.pose(1, 109, bob=0.7)
b.pose(110, 189, bob=0.6, lean=-0.3)
b.pose(190, 357, bob=0.5, point=1.5, lean=0.4)
b.pose(358, 413, bob=0.5, lean=-0.3)
b.pose(414, 473, bob=0.6, point=0.0, lean=0.2)
b.pose(474, 520, bob=0.9, cheer=0.6)
b.pose(521, 607, bob=0.8, lean=0.0)
b.pose(608, FRAMES, bob=0.8, wave=0.6)
b.finish(FRAMES)

# ---------------------------------------------------------------- camera: one camera, slow, back to where it began
P0 = ((0.35, -5.4, 1.55), (0.15, 1.8, 2.1))
rig = kit.camera(pos=P0[0], look=P0[1], focus=(-0.45, 1.7, 1.4), lens=35, fstop=2.0)
cam, tgt_o, foc = rig
def cam_key(f, pos, look, focus=None):
    kit.key(cam, "location", f, pos); kit.key(tgt_o, "location", f, look)
    if focus is not None:
        kit.key(foc, "location", f, focus)
BUD = (-0.45, 1.7, 1.4)
cam_key(1, P0[0], P0[1], BUD)
cam_key(109, (0.3, -5.1, 1.55), (0.1, 1.8, 2.1), BUD)
cam_key(190, (0.5, -5.0, 1.6), (0.3, 2.0, 2.2), BUD)
cam_key(357, (0.6, -4.9, 1.65), (0.4, 2.2, 2.35), (0.6, 2.8, 1.8))
cam_key(414, (0.6, -4.9, 1.65), (0.4, 2.2, 2.3), (0.6, 2.8, 1.8))
cam_key(466, (0.6, -3.9, 1.5), (0.5, 0.1, 2.0), (spike_x, spike_y, 1.4))      # push in on the spike
cam_key(473, (0.6, -3.9, 1.5), (0.5, 0.1, 2.0), (spike_x, spike_y, 1.4))
cam_key(474, (0.7, -5.7, 1.7), (0.55, 2.3, 2.5), (BX, BY - 0.5, 2.6))         # reveal: snap back to the board
cam_key(547, (0.65, -5.7, 1.7), (0.5, 2.3, 2.5), (BX, BY - 0.5, 2.6))
cam_key(560, (0.4, -5.3, 1.6), (0.2, 1.8, 2.1), BUD)
cam_key(608, (0.35, -5.45, 1.55), (0.15, 1.8, 2.1), BUD)
cam_key(FRAMES, P0[0], P0[1], BUD)                                            # loop: same pose as frame 1
kit.punch(rig, 474, 1.3)

# ---------------------------------------------------------------- TEXT (every string is in meta.json)
ov = Overlay(S)
# A: the hook
ov.text("₹4,500 vanishes", "line", 1, 108, y=0.14, hi="₹4,500")
ov.text("every month.", "line", 24, 108, y=0.22, pop="slam")
ov.text("Who took it?", "line", 46, 108, y=0.30, pop="slam")
# B: the victim's problem
ov.text("Rent, bills, food:", "line", 110, 188, y=0.14, pop="slam")
ov.text("all counted.", "line", 114, 188, y=0.22, pop="slam")
ov.text("₹4,500 still short.", "line", 136, 188, y=0.30, hi="₹4,500", pop="slam")
ov.text("A made-up case.", "small", 110, 188, y=0.38)
# C: the suspects
ov.text("Suspect: daily chai", "label", 190, 246, y=0.15)
ov.text("₹20 × 30 = ₹600", "line", 194, 246, y=0.23, hi="₹600", pop="slam")
ov.text("Suspect: app plan", "label", 246, 302, y=0.15)
ov.text("₹199 a month", "line", 250, 302, y=0.23, hi="₹199", pop="slam")
ov.text("Suspect: friend loan", "label", 302, 358, y=0.15)
ov.text("₹1,000, paid back", "line", 306, 358, y=0.23, hi="paid back", pop="slam")
# D: the suspects are too small
ov.text("₹600 + ₹199 = ₹799", "line", 358, 412, y=0.15, hi="₹799", pop="slam")
ov.text("Not ₹4,500.", "line", 372, 412, y=0.23, hi="₹4,500", pop="slam")
# E: the clue
ov.text("Look closer:", "label", 414, 472, y=0.15)
ov.text("₹150, every day.", "line", 420, 472, y=0.23, hi="₹150", pop="slam")
# F: the reveal
ov.text("₹150 × 30 days", "line", 474, 546, y=0.14, pop="slam")
ov.text("₹4,500", "hero", 506, 546, y=0.24, hi="₹4,500", pop="slam")
# G: the lesson
ov.text("Small taps add up:", "line", 548, 606, y=0.14, pop="slam")
ov.text("₹54,000 a year.", "line", 554, 606, y=0.22, hi="₹54,000", pop="slam")
ov.text("Try tallying them weekly.", "small", 576, 606, y=0.31)
# H: the question
ov.text("What's quietly stealing", "line", 608, 691, y=0.13, hi="stealing", pop="slam")
ov.text("from your wallet?", "line", 614, 691, y=0.205, pop="slam")
ov.text("Follow RXT for healthier money", "small", 636, 691, y=0.275)

render.run(S, ov, render.cli())
