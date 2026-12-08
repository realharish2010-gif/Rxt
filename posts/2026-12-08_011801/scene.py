"""Reel: Split equally? Two coin friends at a late-night budget eatery. Cinematic Real.

Run:  python reels_blender.py run <folder> -- --check 1,150,330,600 --out test
"""
import os, sys, math, random
SKILL = os.environ.get("STYLE_SKILL", os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, SKILL)
import bpy
from mathutils import Vector
import kit, real, render
from buddy import Buddy
from typography import Overlay, inr

FRAMES = 711                      # round(23.7 * 30)
assert round(23.7 * 30) == FRAMES

# ---- the money maths, computed (the text below must match; asserted) ----
BILL, DAL = 1200, 200
HALF = BILL // 2                  # 600 each if split equally
EXTRA = HALF - DAL                # 400 more than his own dal
YEAR = EXTRA * 12                 # 12 dinners
assert (inr(BILL), inr(HALF), inr(DAL), inr(EXTRA), inr(YEAR)) == ("₹1,200", "₹600", "₹200", "₹400", "₹4,800")

# ---- frame plan ----
DIP = 411                         # darkest frame of the dip to black ("next dinner")
F_BILL = 140                      # bill tray slides in (145 = text)

kit.reset(seed=23)
random.seed(23)
S = render.setup(frames=FRAMES)
real.look(exposure=-0.6)
B = real.B

# ================================================================ SET
kit.night_sky(top="0E1426", mid="1E2740", horizon="4A3436", strength=0.5, light=0.05)

W, D, H = 7.4, 7.0, 3.6
BACK = 3.3                        # front face of the back wall
steel = kit.mat("C9CDD2", 0.18, 1.0)
steel_dark = kit.mat("8E949B", 0.3, 1.0, bump=0.1, scale=40)

# floor, ceiling, walls
kit.plane((0, -0.2, 0), (W, D + 1.5), real.tiles("5A5042", "4D4538", "2E2A24", size=0.45, rough=0.1))
kit.plane((0, -0.2, H), (W, D + 1.5), real.plaster("6E6A60", stain=0.5), rot=(math.pi, 0, 0))
upper = real.plaster("46544E", rough=0.9, stain=1.0)
WIN_X, WIN_W, WIN_B, WIN_T = 1.55, 1.1, 1.55, 2.75
# back wall in pieces around the window opening
LW = WIN_X - WIN_W / 2 + W / 2
RW = W / 2 - WIN_X - WIN_W / 2
kit.cube((-W / 2 + LW / 2, BACK + 0.1, H / 2), (LW, 0.2, H), upper)
kit.cube((W / 2 - RW / 2, BACK + 0.1, H / 2), (RW, 0.2, H), upper)
kit.cube((WIN_X, BACK + 0.1, WIN_B / 2), (WIN_W, 0.2, WIN_B), upper)
kit.cube((WIN_X, BACK + 0.1, (H + WIN_T) / 2), (WIN_W, 0.2, H - WIN_T), upper)
for sx in (-1, 1):
    kit.cube((sx * (W / 2 + 0.1), 0.2, H / 2), (0.2, D + 1.5, H), real.plaster("6F7C74", stain=0.6))

# green glazed tile wainscot on the back wall (grout plane + individual tiles)
grout = kit.mat("1F2421", 0.6)
kit.cube((0, BACK - 0.004, 0.6), (W, 0.01, 1.2), grout)
greens = [kit.mat(c, 0.1, coat=0.4) for c in ("3C6B58", "42755F", "376250", "4A7A64")]
ts = 0.15
for i in range(int(W / ts)):
    for j in range(8):
        B.box((-W / 2 + ts / 2 + i * ts, BACK - 0.012, ts / 2 + j * ts), (ts - 0.012, 0.012, ts - 0.012), random.choice(greens))
B.box((0, BACK - 0.02, 1.24), (W, 0.03, 0.06), kit.mat("1E2B25", 0.3, coat=0.3))          # dado trim
for i in range(int(W / ts)):                                                              # a few cracked/dark tiles
    if random.random() < 0.03:
        B.box((-W / 2 + ts / 2 + i * ts, BACK - 0.014, ts / 2 + random.randint(0, 7) * ts), (ts - 0.02, 0.012, ts - 0.02), kit.mat("26332D", 0.4))
B.box((0, BACK - 0.05, 0.06), (W, 0.06, 0.12), kit.mat("2B2926", 0.5))                    # skirting

# window onto a night street, with bars
sky = kit.glow("1A2438", 0.7)
kit.plane((WIN_X, BACK + 0.9, 2.15), (WIN_W + 1.6, 1.8), sky, rot=(math.pi / 2, 0, 0))
kit.ball((WIN_X + 0.35, BACK + 0.7, 2.0), 0.12, kit.glow("FFB868", 14))                   # a streetlight glowing outside
kit.cube((WIN_X - 0.25, BACK + 0.65, 1.8), (0.5, 0.05, 1.6), kit.mat("14161C", 0.9))      # building silhouette
for k in range(7):
    B.box((WIN_X - 0.4 + random.uniform(0, 0.9), BACK + 0.6, random.uniform(1.7, 2.6)), (0.05, 0.01, 0.07), kit.glow("FFD08A", 3))
frame_m = kit.mat("2A2522", 0.5)
B.box((WIN_X, BACK - 0.02, WIN_B - 0.04), (WIN_W + 0.3, 0.3, 0.08), kit.mat("8A8680", 0.8, bump=0.4, scale=30))   # sill
for k in range(6):
    B.box((WIN_X - WIN_W / 2 + 0.06 + k * (WIN_W - 0.12) / 5, BACK - 0.06, (WIN_B + WIN_T) / 2), (0.022, 0.022, WIN_T - WIN_B), kit.mat("1D1F22", 0.4, 0.7))
for z in (WIN_B + 0.03, (WIN_B + WIN_T) / 2, WIN_T - 0.03):
    B.box((WIN_X, BACK - 0.06, z), (WIN_W, 0.03, 0.03), kit.mat("1D1F22", 0.4, 0.7))
for sxx in (-1, 1):                                                                          # window frame sides
    B.box((WIN_X + sxx * (WIN_W / 2 - 0.02), BACK + 0.02, (WIN_B + WIN_T) / 2), (0.05, 0.12, WIN_T - WIN_B), frame_m)
B.box((WIN_X, BACK + 0.03, (WIN_B + WIN_T) / 2), (WIN_W - 0.08, 0.02, WIN_T - WIN_B - 0.06), kit.glow("22304A", 0.6))   # night glow in the pane

# wall bits: blank chalk board, clock, switchboard, wires
B.box((-1.45, BACK - 0.05, 2.2), (1.25, 0.06, 0.9), kit.mat("5A3A22", 0.4, bump=0.2, scale=30))
B.box((-1.45, BACK - 0.085, 2.2), (1.13, 0.02, 0.78), kit.mat("1A211E", 0.85, bump=0.3, scale=60))
chalk = kit.mat("D6D2C6", 0.9)
for k in range(8):                                                       # unreadable chalk scribble lines
    ww = random.uniform(0.3, 0.7)
    B.box((-1.8 + ww / 2 - 0.0, BACK - 0.1, 2.5 - k * 0.09), (ww, 0.006, 0.012), chalk)
    B.box((-1.0, BACK - 0.1, 2.5 - k * 0.09), (0.1, 0.006, 0.012), chalk)
B.cyl((0.25, BACK - 0.06, 2.75), 0.2, 0.05, kit.mat("EFEADB", 0.35), 28, rot=(math.pi / 2, 0, 0))
B.cyl((0.25, BACK - 0.095, 2.75), 0.012, 0.03, kit.mat("111111", 0.5), 8, rot=(math.pi / 2, 0, 0))
B.box((0.25, BACK - 0.1, 2.83), (0.012, 0.01, 0.14), kit.mat("111111", 0.5))
B.box((0.31, BACK - 0.1, 2.76), (0.1, 0.01, 0.012), kit.mat("111111", 0.5))
B.box((-0.5, BACK - 0.06, 1.55), (0.2, 0.035, 0.28), kit.mat("E9E5DC", 0.4))       # switchboard
for k in range(3):
    B.box((-0.54 + k * 0.04, BACK - 0.08, 1.56), (0.02, 0.012, 0.05), kit.mat("5A5A5C", 0.4))
for (x0, z0, x1, z1) in ((-0.5, 1.7, -0.9, 2.9), (-0.45, 1.7, 0.4, 3.2), (1.9, 2.8, 2.6, 3.4)):
    kit.tube([(x0, BACK - 0.07, z0), ((x0 + x1) / 2 + 0.05, BACK - 0.07, (z0 + z1) / 2 - 0.1), (x1, BACK - 0.07, z1)], 0.009, kit.mat("0B0B0C", 0.5), "wire")

# tube light on the back wall (flickers on over the first frames)
TUBE_M = kit.glow("F4FBFF", 7.01)
B.box((-1.55, BACK - 0.1, 3.05), (1.05, 0.05, 0.05), TUBE_M)
B.box((-1.55, BACK - 0.08, 3.05), (1.12, 0.035, 0.1), kit.mat("E8E8E8", 0.5))

# right: cash counter with a steel tin; left: water cooler (set dressing, soft in the background)
wd = real.wood("4A2E1A", 0.35)
B.box((2.35, 2.85, 0.5), (1.3, 0.7, 1.0), wd)
B.box((2.35, 2.85, 1.02), (1.4, 0.8, 0.05), real.wood("3A2414", 0.3))
B.cyl((2.0, 2.8, 1.17), 0.1, 0.25, steel, 16)                                       # tin
B.cyl((2.0, 2.8, 1.31), 0.105, 0.03, steel_dark, 16)
B.box((2.55, 2.75, 1.15), (0.28, 0.2, 0.2), kit.mat("27394A", 0.35))                # cash box
for k in range(4):
    B.cyl((2.62 + (k % 2) * 0.1 - 0.05, 2.95 - 0.12 * (k // 2), 1.2), 0.07, 0.3, kit.mat("D8D2C4", 0.08, 0, coat=1), 14)   # glass jars
B.box((-2.45, 2.95, 0.55), (0.45, 0.45, 1.1), kit.mat("A7AEB4", 0.3, 0.8, bump=0.1, scale=8))   # water cooler body
B.cyl((-2.45, 2.95, 1.42), 0.17, 0.5, kit.mat("3A6A9A", 0.12, coat=0.6), 20)                    # blue bottle
B.cyl((-2.45, 2.65, 0.9), 0.02, 0.1, kit.mat("C9CDD2", 0.2, 1.0), 8, rot=(math.pi / 2, 0, 0))
# a plastic chair or two against the wall (background)
for cx in (-1.75, 2.0):
    chm = kit.mat(random.choice(["8F2E2A", "2C5A8A"]), 0.45)
    B.box((cx, 2.7, 0.44), (0.42, 0.42, 0.04), chm)
    B.box((cx, 2.9, 0.72), (0.42, 0.04, 0.5), chm)
    for a in (-0.17, 0.17):
        for b2 in (-0.17, 0.17):
            B.box((cx + a, 2.7 + b2, 0.22), (0.03, 0.03, 0.44), kit.mat("1C1C1E", 0.4, 0.8))

# the table (low, red check oilcloth) and a stool each side
TBL_Z = 0.5
cloth = bpy.data.materials.new("oilcloth"); cloth.use_nodes = True  # (table shrunk below)
nt = cloth.node_tree; bsdf = nt.nodes["Principled BSDF"]
tc = nt.nodes.new("ShaderNodeTexCoord"); chk = nt.nodes.new("ShaderNodeTexChecker")
chk.inputs["Scale"].default_value = 9.0
chk.inputs["Color1"].default_value = kit.rgb("8C3B35"); chk.inputs["Color2"].default_value = kit.rgb("B8AE9A")
nt.links.new(tc.outputs["Object"], chk.inputs["Vector"]); nt.links.new(chk.outputs["Color"], bsdf.inputs["Base Color"])
bsdf.inputs["Roughness"].default_value = 0.28
bump = nt.nodes.new("ShaderNodeTexNoise"); bump.inputs["Scale"].default_value = 90
bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.08
nt.links.new(tc.outputs["Object"], bump.inputs["Vector"]); nt.links.new(bump.outputs["Fac"], bp.inputs["Height"])
nt.links.new(bp.outputs["Normal"], bsdf.inputs["Normal"])
kit.cube((0, 0.72, TBL_Z), (2.5, 1.1, 0.05), cloth)
B.box((0, 0.72, TBL_Z - 0.04), (2.54, 1.14, 0.03), kit.mat("1F1E1C", 0.4, 0.6))      # steel-edge apron
for sx in (-1, 1):
    for sy in (-1, 1):
        B.box((sx * 1.15, 0.72 + sy * 0.48, TBL_Z / 2 - 0.02), (0.05, 0.05, TBL_Z), kit.mat("2A2B2E", 0.4, 0.8))
TOP = TBL_Z + 0.025

def dish(x, y, kind, col, tag):
    """A steel katori/plate with food, as separate objects (so the pile can vanish at the 'next dinner')."""
    parts = []
    q = 1.3                                   # props are a little oversized so they read in a 9:16 frame
    if kind == "bowl":
        parts.append(kit.cyl((x, y, TOP + 0.03 * q), 0.115 * q, 0.06 * q, steel, 24, bev=0.004, smooth=True))
        parts.append(kit.cyl((x, y, TOP + 0.062 * q), 0.098 * q, 0.012 * q, kit.mat(col, 0.3, coat=0.5, bump=0.15, scale=50), 24))
        parts.append(kit.ball((x + 0.02 * q, y, TOP + 0.075 * q), (0.045 * q, 0.04 * q, 0.012 * q), kit.mat("5C8A3A", 0.5), 10))   # coriander
    elif kind == "plate":
        parts.append(kit.cyl((x, y, TOP + 0.01 * q), 0.2 * q, 0.02 * q, steel, 32, bev=0.004, smooth=True))
        parts.append(kit.ball((x, y, TOP + 0.03 * q), (0.14 * q, 0.14 * q, 0.07 * q), kit.mat(col, 0.6, bump=0.3, scale=90), 14))
    elif kind == "rotis":
        for k in range(3):
            parts.append(kit.cyl((x + 0.01 * k, y, TOP + (0.01 + k * 0.013) * q), 0.12 * q, 0.012 * q, kit.mat(col, 0.7, bump=0.3, scale=70), 28))
    return parts

# ------- Silver's six dishes (visible until the dip, hidden for the next dinner) -------
six = (dish(0.2, 0.42, "bowl", "B4452B", "paneer") + dish(0.5, 0.42, "bowl", "385A2C", "palak") +
       dish(0.8, 0.42, "bowl", "40241A", "dal-makhani") + dish(0.25, 0.92, "plate", "EFEBE0", "rice") +
       dish(0.62, 0.92, "rotis", "BC9461", "roti") + dish(0.92, 0.9, "bowl", "5A2E1E", "dessert"))
for o in six:
    kit.show_between(o, 1, DIP + 1)
# ------- Gold's one small dal (always there) -------
dal_gold = dish(-0.5, 0.46, "bowl", "8C5522", "dal")
# ------- next dinner: Silver also just has one dal (shown after the dip) -------
dal_silver = dish(0.5, 0.46, "bowl", "8C5522", "dal2")
for o in dal_silver:
    kit.show_between(o, DIP)
# water: steel tumblers on the table
for (x, y) in ((-1.1, 0.95), (-0.15, 0.98), (1.15, 0.55)):
    B.cyl((x, y, TOP + 0.09), 0.055, 0.18, steel, 18, r2=0.064)
    B.cyl((x, y, TOP + 0.176), 0.05, 0.004, kit.mat("7C9BB0", 0.05), 18)
B.cyl((-0.32, 1.0, TOP + 0.05), 0.04, 0.1, kit.mat("D8D2C4", 0.15, 0, coat=1), 14)     # salt
B.box((-0.9, 0.9, TOP + 0.003), (0.24, 0.18, 0.005), kit.mat("EDE9DD", 0.95), rz=0.15)  # paper napkin

# bill tray: a little steel plate with a blank slip and saunf (slides in at F_BILL)
tray = [kit.cyl((0, 0, 0.0), 0.15, 0.02, steel, 24, bev=0.004, smooth=True),
        kit.cube((0.0, 0.0, 0.015), (0.13, 0.19, 0.006), kit.mat("F1ECDC", 0.9), rz=0.2)]
for k in range(5):
    tray.append(kit.ball((0.07 + 0.015 * k, -0.05 + 0.02 * (k % 2), 0.015), 0.009, kit.mat("7E9A55", 0.6), 6))
tg = kit.group(tray, name="tray")
tg.scale = (1.5, 1.5, 1.5)
for p in tray:
    p.parent = tg
tx, ty = 0.0, 0.66
for df, (xx, yy, zz) in [(0, (tx - 0.2, ty - 2.2, TOP + 1.3)), (4, (tx - 0.1, ty - 1.0, TOP + 0.5)), (7, (tx - 0.03, ty - 0.2, TOP + 0.12)),
                         (9, (tx, ty, TOP + 0.03)), (11, (tx, ty + 0.01, TOP + 0.02))]:
    kit.key(tg, "location", F_BILL + df, (xx, yy, zz + 0.012))
kit.show_between(tg, F_BILL, DIP + 1)

# near-camera foreground: the corner of another table, a steel jug and glass, very soft
fg_w = kit.mat("070504", 0.9)
B.box((-0.62, -1.6, 0.74), (1.0, 0.8, 0.04), fg_w)
B.cyl((-0.34, -1.6, 0.9), 0.07, 0.28, steel, 18, r2=0.055)
B.cyl((-0.72, -1.68, 0.82), 0.04, 0.13, kit.mat("D8D2C4", 0.08, 0, coat=1), 14)
B.cyl((-0.5, -1.4, 0.81), 0.05, 0.1, steel, 16, r2=0.06)

# ceiling: two pendant bulbs over the table (practicals), a turning fan
PEND = [(-1.05, 0.9), (1.1, 0.9)]
for px, py in PEND:
    kit.tube([(px, py, H), (px, py, H - 0.8), (px, py, 2.0)], 0.008, kit.mat("0B0B0C", 0.5), "cable")
    B.cyl((px, py, 1.96), 0.13, 0.13, kit.mat("1E3B34", 0.4, 0.3, bump=0.1, scale=30), 20, r2=0.04)   # enamel shade
    B.ball((px, py, 1.88), 0.05, kit.glow("FFD9A0", 30), 1)
real.ceiling_fan((3.0, 1.6, H), FRAMES)
B.flush("eatery")

# ---- the lights: motivated ----
def spot(name, loc, target, energy, col, size):
    o = kit.area(name, loc, target, energy, col, size)
    return o
PEND_W = 190
lights = []
for i, (px, py) in enumerate(PEND):
    l = bpy.data.lights.new(f"pend{i}", "POINT"); l.energy = PEND_W; l.color = kit.rgb("FFC98A")[:3]; l.shadow_soft_size = 0.08
    o = bpy.data.objects.new(f"pend{i}", l); S.collection.objects.link(o); o.location = (px, py, 1.8)
    lights.append(l)
tube_l = kit.area("tube", (-1.55, BACK - 0.6, 2.9), (-1.0, 0.6, 0.6), 110, "DDEBFF", 1.0)
win_l = kit.area("window", (WIN_X, BACK - 0.3, 2.1), (0.5, 0.9, 0.8), 260, "8FB0FF", 1.2)
real_key = kit.area("key", (-0.9, -1.6, 2.6), (0.0, 1.3, 0.8), 380, "FFE0BC", 0.9)
rim = kit.area("rim", (1.3, 2.9, 2.6), (0.0, 1.3, 0.9), 300, "CFE0FF", 1.2)
S.cycles.samples = 10                    # speed: grain hides the rest
S.cycles.max_bounces = 4; S.cycles.diffuse_bounces = 2; S.cycles.glossy_bounces = 2

# the lamp "clicking on" in the first frames: tube + pendants flicker up
for f, k in ((1, 0.55), (4, 0.25), (7, 0.95), (9, 0.5), (12, 1.0), (16, 0.9), (22, 1.0)):
    tube_l.data.energy = 110 * k; tube_l.data.keyframe_insert("energy", frame=f)
    TUBE_M.node_tree.nodes["Emission"].inputs["Strength"].default_value = 7.01 * k
    TUBE_M.node_tree.nodes["Emission"].inputs["Strength"].keyframe_insert("default_value", frame=f)
    for l in lights:
        l.energy = PEND_W * (0.6 + 0.4 * k); l.keyframe_insert("energy", frame=f)

# ================================================================ CHARACTERS
GX, SX, BY = -0.5, 0.56, 1.4
gold = Buddy(loc=(GX, BY, 0), scale=0.43, rz=0.22, coin=True, seed=1)
silver = Buddy(loc=(SX, BY, 0), metal="silver", scale=0.43, rz=-0.22, seed=2)
coin_obj = gold.arms[1].children[-1]
kit.show_between(coin_obj, 490, 625)

# --- Gold: bored, plans ₹200, shocked by the bill, sad, then smug and wins ---
gold.pose(1, 85, bob=0.4, lean=-0.1)
gold.pose(85, 145, bob=0.5, lean=0.0, hold=0.0)
gold.pose(145, 210, bob=0.3, lean=0.1)
gold.pose(210, 282, bob=0.9, lean=0.15)
gold.pose(282, 345, bob=0.6, lean=0.0, squash=0.0)
gold.pose(345, 420, bob=0.3, lean=-0.2)
gold.pose(420, 490, bob=0.6, point=0.9, lean=0.1)
gold.pose(490, 550, bob=0.7, hold=1.0)
gold.pose(550, 620, bob=0.7, cheer=0.4)
gold.pose(620, FRAMES, bob=0.6, lean=0.1)
for f, m in ((1, "bored"), (85, "determined"), (146, "shocked"), (214, "worried"), (282, "shocked"), (345, "sad"),
             (420, "smug"), (440, "determined"), (490, "grin"), (550, "wink"), (620, "smug")):
    gold.mood(m, f)
gold.finish(FRAMES)

# --- Silver ("him"): pleased with his pile, smug about splitting, then shocked ---
silver.pose(1, 210, bob=0.8, cheer=0.15)
silver.pose(210, 282, bob=0.8, wave=0.55, lean=-0.1)
silver.pose(282, 420, bob=0.6, lean=-0.2)
silver.pose(420, 490, bob=0.4)
silver.pose(490, 620, bob=0.3, lean=0.1)
silver.pose(620, FRAMES, bob=0.4)
for f, m in ((1, "grin"), (146, "happy"), (212, "wink"), (282, "smug"), (345, "smug"), (420, "happy"), (456, "shocked"),
             (490, "sad"), (550, "worried"), (620, "shocked")):
    silver.mood(m, f)
silver.finish(FRAMES)

# ================================================================ CAMERA (one shot, a dip to black for "next dinner")
POS, LOOK, FOC = (0.05, -3.4, 1.75), (0.0, 1.2, 0.8), (0.0, 1.35, 0.7)
rig = kit.camera(pos=POS, look=LOOK, focus=FOC, lens=36, fstop=2.2)
S.render.use_motion_blur = False          # speed: the grain and the soft light carry the motion
cam = rig[0]
cam.data.shift_y = 0.12
kit.move(rig, "push_in", 1, 205, 0.1)
kit.move(rig, "drift", 205, 404, 0.4)
# hidden by the dip: reset to the opening pose, so the end flows back into frame 1
bpy.context.scene.frame_set(404)
for o, v in ((rig[0], POS), (rig[1], LOOK)):
    kit.key(o, "location", 404, o.location.copy())
    kit.key(o, "location", 412, v)
kit.move(rig, "push_in", 424, 700, 0.2)
bpy.context.scene.frame_set(1)

# the dip to black (also closes the Reel so the loop restarts in the dark, then the lamp clicks on)
dipm = bpy.data.materials.new("dip"); dipm.use_nodes = True; nt = dipm.node_tree; nt.nodes.clear()
tr = nt.nodes.new("ShaderNodeBsdfTransparent"); bk = nt.nodes.new("ShaderNodeEmission"); bk.inputs["Color"].default_value = (0, 0, 0, 1)
mx = nt.nodes.new("ShaderNodeMixShader"); out = nt.nodes.new("ShaderNodeOutputMaterial")
nt.links.new(tr.outputs[0], mx.inputs[1]); nt.links.new(bk.outputs[0], mx.inputs[2]); nt.links.new(mx.outputs[0], out.inputs["Surface"])
dip = kit.plane((0, 0, -0.5), (1.6, 2.4), dipm)
dip.parent = cam
dip.visible_shadow = False; dip.visible_glossy = False; dip.visible_diffuse = False; dip.visible_transmission = False
for f, v in ((1, 0.0), (398, 0.0), (404, 0.55), (409, 1.0), (413, 1.0), (418, 0.55), (424, 0.0), (700, 0.0), (706, 0.6), (711, 1.0)):
    kit.key(mx.inputs[0], "default_value", f, v)

# ================================================================ TEXT (strings are literal and listed in meta.json)
ov = Overlay(S)
ov.text("6 dishes for him.", "line", 1, 85, y=0.15)
ov.text("Dal for me.", "line", 20, 85, y=0.24, hi="Dal", pop="slam")
ov.text("My dal: ₹200.", "line", 85, 145, y=0.19, hi="₹200", pop="slam")
ov.text("The bill: ₹1,200.", "line", 145, 210, y=0.19, hi="₹1,200", pop="slam")
ov.text("Him:", "label", 210, 282, y=0.13)
ov.text("Split", "line", 213, 282, y=0.2, pop="slam")
ov.text("equally?", "line", 218, 282, y=0.28, hi="equally", pop="slam")
ov.text("₹600 each.", "hero", 282, 345, y=0.22, hi="₹600", pop="slam")
ov.text("₹400 extra.", "line", 345, 408, y=0.19, hi="₹400", pop="slam")
ov.text("For dal.", "line", 352, 408, y=0.27)
ov.text("Next dinner:", "label", 420, 490, y=0.14)
ov.text("Separate bills", "line", 426, 490, y=0.2, hi="Separate", pop="slam")
ov.text("before ordering.", "line", 436, 490, y=0.28)
ov.text("I pay ₹200.", "line", 490, 550, y=0.19, hi="₹200", pop="slam")
ov.text("₹4,800", "hero", 550, 620, y=0.22, hi="₹4,800", pop="slam")
ov.text("saved: ₹400 × 12 dinners", "small", 560, 620, y=0.33)
ov.text("Tag that", "line", 620, None, y=0.17, pop="slam")
ov.text("friend.", "line", 624, None, y=0.25, hi="friend", pop="slam")
ov.text("Follow RXT for", "label", 650, None, y=0.36)
ov.text("better financial health", "label", 650, None, y=0.42)

render.run(S, ov, render.cli())
