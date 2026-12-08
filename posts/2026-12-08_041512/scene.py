"""Coin Noir: "A job offer that makes ME pay?" A rainy night bus stop, a smooth silver stranger,
a fake "registration fee", two red flags, and a busted scammer.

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
from typography import Overlay, inr

FRAMES = 720            # round(24.0 * 30)

# the only money number: a made-up "registration fee" (no sums in this Reel)
assert inr(2000) == "₹2,000"

kit.reset(seed=53)
S = render.setup(frames=FRAMES)
S.render.use_motion_blur = False        # keeps a frame inside the 35 s budget (same for the whole Reel)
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

# materials (everything is grey after the grade; only gold survives)
concrete = kit.mat("4A4B4F", 0.8, bump=0.5, scale=25)
metal = kit.mat("23252A", 0.4, 0.7, bump=0.2, scale=40)
steel = kit.mat("8E949C", 0.3, 0.9)
frame_m = kit.mat("1B1C1F", 0.45, 0.5)
glass_m = kit.mat("08090B", 0.04)
wood = kit.mat("3E3D3B", 0.4, bump=0.25, scale=60)
tyre = kit.mat("0B0B0C", 0.7)
carm = kit.mat("2A2C30", 0.25, 0.5, coat=0.6)

# ---------------------------------------------------------------- THE SET: a rainy night bus stop
# pavement (wet paving), road a little lower, kerb between
kit.cube((0, -4.0, -0.25), (40, 16.2, 0.5), noir.wet_ground("1E1F23", puddles=0.55, cobble=True))
kit.cube((0, 12.0, -0.4), (60, 16.0, 0.5), noir.wet_ground("141518", puddles=0.5, cobble=False))
kit.cube((0, 4.2, -0.05), (40, 0.3, 0.3), concrete, bev=0.02)
for i in range(-10, 10):                                    # dashed lane line
    B.box((i * 3.0, 11.0, -0.14), (1.4, 0.14, 0.01), kit.mat("8E8E8E", 0.45))

# the bus shelter (backlit light box and dark glass face the camera)
roof_m = kit.mat("1D1F22", 0.45, 0.6, bump=0.2, scale=30)
B.box((-0.8, 3.35, 3.5), (4.9, 1.95, 0.12), roof_m, bev=0.01)
B.box((-0.8, 2.4, 3.36), (4.9, 0.1, 0.36), roof_m)
for px in (-3.1, 1.5):
    for py in (2.5, 4.1):
        B.box((px, py, 1.7), (0.1, 0.1, 3.4), metal)
B.box((-0.8, 2.55, 0.12), (4.7, 0.1, 0.24), frame_m)               # bottom rail
B.box((-0.8, 2.55, 3.28), (4.7, 0.1, 0.18), frame_m)               # top rail
B.box((-1.95, 2.52, 1.78), (1.9, 0.14, 2.55), frame_m, bev=0.01)   # light box frame
B.box((-1.95, 2.44, 1.78), (1.68, 0.02, 2.3), kit.glow("EEF3FA", 1.7))   # blank backlit poster
B.box((0.55, 2.55, 1.78), (1.9, 0.05, 2.55), glass_m)              # dark glass
for x in (-0.4, 1.5):
    B.box((x, 2.52, 1.7), (0.1, 0.1, 3.1), frame_m)
for k in range(7):                                                  # slatted bench behind the glass line
    B.box((-2.45 + 0.0, 2.1, 0.5 + 0.0), (0.0001, 0.0001, 0.0001), wood)
    break
for k in range(6):                                                  # bench seat slats (silhouette on the light box)
    B.box((-1.6, 1.75 + k * 0.1, 0.55), (2.3, 0.07, 0.04), wood)
for k in range(4):
    B.box((-1.6, 2.28 + 0.0, 0.8 + k * 0.17), (2.3, 0.04, 0.09), wood)
for x in (-2.7, -0.5):
    B.box((x, 2.0, 0.28), (0.07, 0.7, 0.56), metal)

# bus-route pole with blank plates (no readable signs), a litter bin, a drain grate
B.cyl((2.15, 1.6, 1.6), 0.045, 3.2, steel, 10, smooth=True)
B.cyl((2.15, 1.55, 3.0), 0.3, 0.04, kit.mat("1A1B1E", 0.4, 0.6), 18, rot=(math.pi / 2, 0, 0))
B.cyl((2.15, 1.57, 3.0), 0.2, 0.02, kit.mat("C9C9C4", 0.5), 18, rot=(math.pi / 2, 0, 0))
B.box((2.15, 1.55, 2.35), (0.4, 0.03, 0.5), kit.mat("1A1B1E", 0.5, 0.4))
B.box((2.15, 1.57, 2.35), (0.34, 0.01, 0.44), kit.mat("A9A9A4", 0.6))
bin_m = kit.mat("2B2D31", 0.35, 0.7, bump=0.4, scale=18)
B.cyl((-3.4, 1.9, 0.5), 0.36, 1.0, bin_m, 18, smooth=True)
B.cyl((-3.4, 1.9, 1.04), 0.4, 0.08, bin_m, 18, smooth=True)
for k in range(8):
    B.box((-0.2 + k * 0.1, 5.2 - 4.6, -0.005), (0.06, 0.8, 0.012), kit.mat("0E0E0F", 0.4, 0.8))
B.box((0.2, 0.6, 0.0), (0.0001, 0.0001, 0.0001), kit.mat("0E0E0F", 0.4, 0.8))
# rubbish on the pavement: a flattened paper cup and a newspaper (neutral greys, no print)
B.cyl((-0.1, -0.7, 0.04), 0.07, 0.08, kit.mat("C4C4BF", 0.8), 10, rot=(1.3, 0.4, 0.0))
B.box((-2.0, 0.3, 0.012), (0.5, 0.36, 0.02), kit.mat("A8A8A2", 0.9), rz=0.5)

# the street lamp on the kerb: pole, arm, caged head, hard cone
B.cyl((2.75, 3.6, 2.9), 0.08, 5.8, metal, 12, smooth=True)
B.box((2.75, 3.6, 0.15), (0.35, 0.35, 0.3), metal)
B.box((2.2, 3.35, 5.75), (1.2, 0.08, 0.08), metal, rz=0.4)
_before = set(bpy.data.objects)
lamp = noir.lamp_at(Vector((1.7, 3.1, 5.55)), 0)
kit.aim(lamp, (-0.1, 0.8, 0.3))
lamp_bulb = [o for o in set(bpy.data.objects) - _before if o.type == "MESH" and abs(o.location.z - 5.55) < 0.01][0]
for f, e, sc in ((1, 1500, 0.6), (3, 6500, 1), (4, 300, 0.2), (6, 5800, 1), (7, 500, 0.3), (9, 6500, 1),
                 (FRAMES - 6, 6500, 1), (FRAMES - 3, 700, 0.3), (FRAMES, 0, 0.01)):
    key_energy(lamp, [(f, e)]); kit.key(lamp_bulb, "scale", f, (sc * 0.22,) * 3)

# the street across the road: tall brick fronts with windows, shuttered shops, a side street with a far glow
brk = noir.brick("858079", mortar="2A2827", side="y")
kit.cube((-9.4, 18.5, 13.0), (25.2, 1.0, 26), brk)
kit.cube((13.7, 18.5, 13.0), (16.6, 1.0, 26), brk)
B.box((-9.4, 18.0, 26.2), (25.4, 0.5, 0.5), kit.mat("4A4642", 0.8, bump=0.4))
B.box((13.7, 18.0, 26.2), (16.8, 0.5, 0.5), kit.mat("4A4642", 0.8, bump=0.4))
dark_g, warm_g, cool_g = kit.mat("07080A", 0.05), kit.glow("FFD49A", 3.5), kit.glow("DCE6F5", 3.0)
stone = kit.mat("77746E", 0.8, bump=0.5, scale=30)
for xs in (range(-9, 2), range(3, 10)):
    for ix in xs:
        for iz in range(0, 7):
            x, z = ix * 2.2 + 0.5, 5.2 + iz * 3.3
            g = random.random()
            B.box((x, 17.9, z), (1.1, 0.06, 1.8), warm_g if g < 0.08 else cool_g if g < 0.12 else dark_g)
            B.box((x, 17.82, z - 1.0), (1.4, 0.22, 0.12), stone)
            B.box((x, 17.85, z + 1.0), (1.3, 0.15, 0.14), stone)
for x0, w in ((-17.0, 6.0), (-10.0, 6.0), (-3.0, 6.0), (6.6, 5.0), (12.0, 6.0)):   # roller shutters (stripes of light)
    for k in range(22):
        B.box((x0, 17.88, 0.1 + k * 0.145), (w, 0.1, 0.1), metal if k % 2 else frame_m)
    B.box((x0, 17.9, 3.7), (w, 0.1, 0.12), stone)
    B.box((x0 - w * 0.3, 17.86, 3.95), (1.2, 0.05, 0.3), kit.glow("FFE2B0", 5))    # a lit transom
for x in (-7.0, 9.5):                                                               # far lamps = soft bokeh
    kit.ball((x, 17.5, 6.0), 0.35, kit.glow("FFE7C2", 30))
kit.cube((4.4, 40, 8), (40, 0.2, 20), kit.glow("C9D6E6", 0.45))                   # far glow down the side street

# a parked car across the lane: dark shape, two warm headlights
cx, cy, cb = 3.6, 8.0, -0.15
B.box((cx, cy, cb + 0.65), (4.6, 1.9, 0.75), carm)
B.box((cx + 0.3, cy, cb + 1.25), (2.4, 1.7, 0.55), carm)
B.box((cx + 0.3, cy - 0.86, cb + 1.27), (2.1, 0.02, 0.4), glass_m)
for dx in (-1.5, 1.5):
    for dy in (-0.9, 0.9):
        B.cyl((cx + dx, cy + dy, cb + 0.35), 0.35, 0.25, tyre, 16, rot=(math.pi / 2, 0, 0))
for dy in (-0.6, 0.6):
    kit.ball((cx - 2.3, cy + dy, cb + 0.72), 0.14, kit.glow("FFE9C8", 40))
B.flush("busstop")
noir.wires(8, 16, n=4)
noir.rain(FRAMES, sheets=3, n=560, area=(14, 26), height=14.0, speed=24.0)

# ---------------------------------------------------------------- props: phone, QR card, shades, flags, dropped things
def make_shades(parent=None, loc=(0, 0, 0), scale=1.0):
    lens = kit.mat("0E0F14", 0.06, 0.2, coat=1.0)
    sh = kit.empty(loc, "shades")
    for x in (-0.36, 0.36):
        kit.cyl((x, 0, 0), 0.3, 0.06, lens, 6, (math.pi / 2, math.pi / 6, 0), bev=0.01).parent = sh
    kit.cube((0, 0, 0.02), (0.22, 0.05, 0.05), lens).parent = sh
    if parent:
        sh.parent = parent
    sh.scale = (scale,) * 3
    return sh

def qr_card(center, seed=3):
    """A small white card with a QR-like block pattern (no meaning, no readable text). Local coords, faces -Y."""
    rng = random.Random(seed)
    cwm, cbm = kit.mat("E6E6E1", 0.7), kit.mat("0B0B0D", 0.7)
    x, y, z = center
    B.box((x, y, z), (0.44, 0.03, 0.44), cwm)
    n, cell = 6, 0.055
    for i in range(n):
        for j in range(n):
            corner = (i < 2 and j < 2) or (i > 3 and j < 2) or (i < 2 and j > 3)
            if corner or rng.random() < 0.5:
                B.box((x + (i - 2.5) * cell, y - 0.02, z + (j - 2.5) * cell), (cell * 0.9, 0.012, cell * 0.9), cbm)
    return B.flush("qr")

phone_m = kit.mat("0E0F12", 0.3, 0.4)

# ---------------------------------------------------------------- the characters
SC = 0.72
BX0 = (1.0, 0.6)      # Buddy's spot (right)
SX0 = (-0.95, 0.6)    # the stranger's spot (left)
buddy = Buddy(loc=(BX0[0], BX0[1], 0), scale=SC, rz=-0.12, seed=1)
st = Buddy(loc=(-5.6, SX0[1], 0), metal="silver", scale=SC, rz=math.pi / 2, seed=2)

# Buddy's phone (held in the screen-right glove), lit screen, a little light on his face while he looks at it
ph = kit.cube((0.06, -0.14, -0.66), (0.22, 0.04, 0.38), phone_m, bev=0.01); ph.parent = buddy.arms[1]
ph_screen = kit.cube((0.06, -0.165, -0.66), (0.19, 0.004, 0.33), kit.glow("DDE8F5", 2.6)); ph_screen.parent = buddy.arms[1]
ph_l = bpy.data.lights.new("phone", "POINT"); ph_l.energy = 9; ph_l.color = (0.85, 0.92, 1.0); ph_l.shadow_soft_size = 0.05
ph_lo = bpy.data.objects.new("phone", ph_l); bpy.context.scene.collection.objects.link(ph_lo)
ph_lo.parent = buddy.arms[1]; ph_lo.location = (0.06, -0.45, -0.66)
key_energy(ph_lo, [(1, 9), (186, 9), (200, 0), (FRAMES - 30, 0), (FRAMES - 20, 9)])
for f, a in ((1, 0), (3, 0.12), (5, -0.1), (7, 0.08), (9, 0), (FRAMES - 14, 0), (FRAMES - 12, 0.12), (FRAMES - 10, -0.1), (FRAMES - 8, 0.08), (FRAMES - 6, 0)):
    kit.key(ph, "rotation_euler", f, (0, a, 0)); kit.key(ph_screen, "rotation_euler", f, (0, a, 0))
# the phone goes dark while Buddy is busy with the stranger, glows again at the very end (loops to frame 1)
kit.show_between(ph_screen, 1, 200)
ph_screen2 = kit.cube((0.06, -0.165, -0.66), (0.19, 0.004, 0.33), kit.glow("DDE8F5", 2.6)); ph_screen2.parent = buddy.arms[1]
kit.show_between(ph_screen2, FRAMES - 30, None)

# the stranger's QR card in his hand (appears with the fee, then he drops it), and shades that fall off
card_hand = qr_card((0, 0, 0))
for o in card_hand:        # built round the origin, then counter-rotated so the raised arm still shows it face-on
    o.parent = st.arms[1]; o.location = (0.12, -0.4, -0.5); o.rotation_euler = (0, 1.1, 0); o.scale = (1.35,) * 3
    kit.show_between(o, 252, 548)
sh_head = make_shades(st.root, (0, -0.24, 0.26))
kit.show_between(sh_head, 1, 548)
# dropped shades and card: they hit the ground where he stood and stay there
d_sh = make_shades(None, (-0.9, 0.3, 1.4), SC)
kit.show_between(d_sh, 548, 690)       # gone again before the loop, so the last frame matches frame 1
for f, loc, rot in ((548, (-0.9, 0.3, 1.45), (0, 0, 0)), (553, (-0.85, 0.2, 0.6), (-0.7, 0, 0.3)),
                    (557, (-0.82, 0.15, 0.06), (-1.57, 0, 0.5)), (560, (-0.82, 0.15, 0.2), (-1.57, 0, 0.5)),
                    (563, (-0.82, 0.15, 0.05), (-1.57, 0, 0.5))):
    kit.key(d_sh, "location", f, loc); kit.key(d_sh, "rotation_euler", f, rot)
d_card = kit.empty((-0.5, 0.5, 1.2), "dcard")
for o in qr_card((0, 0, 0), 3):
    o.parent = d_card
d_card.scale = (SC,) * 3
kit.show_between(d_card, 548, 690)
for f, loc, rot in ((548, (-0.5, 0.5, 1.2), (0, 0, 0)), (553, (-0.45, 0.8, 0.7), (-0.9, 0.4, 0.2)),
                    (558, (-0.7, 1.1, 0.2), (-1.3, -0.3, 0.7)), (563, (-0.62, 1.2, 0.03), (-1.57, 0, 0.9))):
    kit.key(d_card, "location", f, loc); kit.key(d_card, "rotation_euler", f, rot)

def flag(x, y, f_in, f_out, h=2.35):
    """A white pennant on a pole that pops up in front of the pair (a "red flag", grey after the grade)."""
    pole = kit.cyl((0, 0, h / 2), 0.03, h, steel, 10)
    me = bpy.data.meshes.new("pennant"); me.from_pydata([(0, 0, h), (0.8, 0, h - 0.24), (0, 0, h - 0.48)], [], [(0, 1, 2)]); me.update()
    pn = bpy.data.objects.new("pennant", me); bpy.context.scene.collection.objects.link(pn)
    me.materials.append(kit.mat("D6D6D2", 0.6))
    root = kit.group([pole, pn], (x, y, 0), name="flag")
    kit.show_between(root, f_in, f_out)
    for df, k in ((0, 0.05), (4, 1.18), (8, 0.94), (11, 1.0)):
        kit.key(root, "scale", f_in + df, (k, k, k))
    for df, a in ((0, 0.0), (12, 0.12), (24, -0.1), (36, 0.1), (48, -0.08), (60, 0.0), (72, 0.1)):
        if f_in + df < f_out:
            kit.key(root, "rotation_euler", f_in + df, (0, 0, a))
    return root
flag(-0.02, -0.3, 384, 528)
flag(0.36, -0.12, 456, 528)

# ---------------------------------------------------------------- lights
# hard key through the slats of a blind (stripes across the pair, the light box and the paving)
src, tgt = Vector((-4.6, -3.8, 4.6)), Vector((0.0, 0.8, 1.2))
d = (tgt - src).normalized(); panel = src + d * 1.2; yaw = math.atan2(d.y, d.x)
slat = kit.mat("0A0A0A", 0.9)
for k in range(15):
    s = kit.cube(panel + Vector((0, 0, (k - 7) * 0.105)), (0.02, 2.2, 0.052), slat, rz=yaw)
    s.visible_camera = False
blind = spot("blinds", src, tgt, 4800, 38, 0.05, (1, 0.96, 0.88), 0.02)
key_energy(blind, [(1, 3200), (2, 6800), (3, 1500), (5, 4800)])    # frame 1 is already lit for a thumbnail
rimb = spot("rim_buddy", Vector((2.9, 2.6, 3.0)), Vector((1.0, 0.8, 1.3)), 1500, 30, 0.4, (0.82, 0.89, 1.0), 0.3)
rims = spot("rim_stranger", Vector((-2.4, 2.9, 3.0)), Vector((-0.95, 0.8, 1.3)), 1300, 30, 0.4, (0.9, 0.93, 1.0), 0.3)
kit.area("fill_f", Vector((0.4, -5.0, 1.3)), (0.0, 0.8, 1.2), 55, "FFE6BF", 5)     # low: stronger mirrors white in the coins
kit.area("fill_side", Vector((-4.2, -2.6, 1.0)), (0.0, 0.8, 0.8), 240, "DDE4F2", 4)
kit.area("wall_rake", Vector((0.0, 7.0, 20.0)), (0.0, 18.0, 9.0), 4200, "C5D3E8", 14)  # cold light grazing the far brick

# ---------------------------------------------------------------- Buddy (gold, hopeful) and the smooth stranger (silver, shades)
bm = [(1, "worried"), (108, "sad"), (150, "shocked"), (186, "happy"), (200, "grin"), (252, "worried"), (318, "shocked"),
      (384, "determined"), (456, "determined"), (528, "smug"), (548, "grin"), (600, "smug"), (618, "wink"),
      (680, "worried")]
for f, m in bm:
    buddy.mood(m, f)
buddy.pose(1, 185, bob=0.5, hold=1.0)
buddy.pose(186, 251, bob=0.8, cheer=0.5)
buddy.pose(252, 383, bob=0.4, lean=-0.4)
buddy.pose(384, 527, bob=0.5, lean=-0.2, point=0.0)
buddy.pose(528, 617, bob=0.9, cheer=0.7)
buddy.pose(618, 699, bob=0.8, wave=0.5)
buddy.pose(700, FRAMES, bob=0.5, hold=1.0)
buddy.hop(200, 0.5)
buddy.hop(548, 0.7)
for f, r in ((1, -0.12), (140, -0.12), (186, -0.35), (528, -0.35), (548, -0.45), (620, -0.2), (700, -0.12), (FRAMES, -0.12)):
    kit.key(buddy.g, "rotation_euler", f, (0, 0, r))
buddy.finish(FRAMES)

sm = [(1, "smug"), (186, "grin"), (252, "smug"), (318, "determined"), (384, "smug"), (456, "grin"),
      (528, "worried"), (546, "shocked"), (574, "sad")]
for f, m in sm:
    st.mood(m, f)
st.pose(1, 129, bob=0.4)
st.pose(130, 186, bob=0.3, walk=1.0)
st.pose(187, 251, bob=0.7, wave=0.5)
st.pose(252, 383, bob=0.5, hold=1.0)
st.pose(384, 527, bob=0.5, hold=1.0, lean=0.2)
st.pose(528, 547, bob=0.2, lean=-0.8, squash=0.12)
st.pose(548, 573, bob=0.2, cheer=0.8)
st.pose(574, 645, bob=0.2, walk=1.0)
st.pose(646, FRAMES, bob=0.2)
st.walk_to(130, 186, (SX0[0], SX0[1]))
st.walk_to(574, 645, (-6.2, SX0[1]))
for f, r in ((1, math.pi / 2), (130, math.pi / 2), (186, 0.4), (528, 0.4), (546, 0.1), (570, 0.1), (580, -math.pi / 2), (FRAMES, -math.pi / 2)):
    kit.key(st.g, "rotation_euler", f, (0, 0, r))
st.finish(FRAMES)

# ---------------------------------------------------------------- camera: one camera, slow, back to where it began
P0, L0 = (0.85, -5.7, 1.0), (0.55, 1.0, 1.55)
rig = kit.camera(pos=P0, look=L0, focus=(BX0[0], BX0[1], 1.1), lens=32, fstop=2.0)
cam, tgt_o, foc = rig
def cam_key(f, pos, look, focus):
    kit.key(cam, "location", f, pos); kit.key(tgt_o, "location", f, look); kit.key(foc, "location", f, focus)
BUD, STR = (BX0[0], BX0[1], 1.1), (SX0[0], SX0[1], 1.1)
MID = (0.0, 0.6, 1.1)
cam_key(1, P0, L0, BUD)
cam_key(108, (0.8, -5.2, 0.95), (0.5, 1.0, 1.55), BUD)
cam_key(186, (0.15, -6.2, 1.0), (0.05, 1.0, 1.6), MID)
cam_key(384, (0.05, -6.2, 1.0), (-0.05, 1.0, 1.6), MID)
cam_key(456, (0.05, -5.8, 0.95), (-0.03, 1.0, 1.55), MID)
cam_key(528, (-0.05, -5.5, 0.95), (-0.1, 1.0, 1.55), MID)
cam_key(546, (0.05, -6.5, 1.0), (-0.1, 1.0, 1.6), MID)
cam_key(618, (0.0, -6.6, 1.05), (-0.1, 1.0, 1.6), MID)
cam_key(660, (0.5, -5.9, 1.0), (0.4, 1.0, 1.55), BUD)
cam_key(FRAMES, P0, L0, BUD)                                          # loop: the same pose as frame 1
kit.punch(rig, 546, 1.2)

# ---------------------------------------------------------------- TEXT (every string is in meta.json)
ov = Overlay(S)
# hook
ov.text("A job offer", "line", 1, 108, y=0.14)
ov.text("that makes", "line", 25, 108, y=0.22, pop="slam")
ov.text("ME pay?", "line", 46, 108, y=0.30, hi="pay?", pop="slam")
# the want
ov.text("Buddy wants", "line", 108, 186, y=0.14, pop="slam")
ov.text("his first job.", "line", 114, 186, y=0.22, hi="first job", pop="slam")
ov.text("A made-up story.", "small", 132, 186, y=0.30)
# the stranger's pitch
ov.text("A smooth stranger:", "label", 186, 252, y=0.15)
ov.text("You're hired!", "line", 192, 252, y=0.23, hi="hired!", pop="slam")
ov.text("Pay ₹2,000 once", "line", 252, 318, y=0.14, hi="₹2,000", pop="slam")
ov.text("to get the job.", "line", 258, 318, y=0.22, pop="slam")
ov.text("Pay in 10 minutes!", "line", 318, 384, y=0.14, hi="10 minutes!", pop="slam")
ov.text("Or the job is gone.", "small", 330, 384, y=0.23)
# the two red flags
ov.text("Red flag 1:", "label", 384, 456, y=0.15)
ov.text("A job that", "line", 390, 456, y=0.23, pop="slam")
ov.text("charges YOU.", "line", 396, 456, y=0.31, hi="YOU", pop="slam")
ov.text("Red flag 2:", "label", 456, 528, y=0.15)
ov.text("A fake rush.", "line", 462, 528, y=0.23, hi="rush", pop="slam")
ov.text("Real offers can wait.", "small", 480, 528, y=0.31)
# the bust
ov.text("Busted!", "hero", 528, 618, y=0.17, hi="Busted!", pop="slam")
ov.text("Real jobs pay YOU.", "line", 552, 618, y=0.30, hi="pay", pop="slam")
# the question
ov.text("Your weirdest", "line", 618, None, y=0.14, pop="slam")
ov.text("scam message?", "line", 624, None, y=0.22, hi="scam", pop="slam")
ov.text("Comment it below.", "small", 646, None, y=0.30)
ov.text("Follow RXT for better financial health", "small", 672, None, y=0.35)

render.run(S, ov, render.cli())
