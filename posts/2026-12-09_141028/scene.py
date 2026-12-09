"""Reel: Meet the villain of my salary. Plot twist in a PG room at night. Cinematic Real.

Run:  python reels_blender.py run <folder> -- --check 1,300,470,700 --out test
"""
import os, sys, math, random
SKILL = os.environ.get("STYLE_SKILL", os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, SKILL)
import bpy
from mathutils import Vector
import kit, real, render
from buddy import Buddy
from typography import Overlay, inr

FRAMES = 720                      # round(24.0 * 30)
assert round(24.0 * 30) == FRAMES

# ---- the money maths, computed (the text below must match; asserted) ----
PER_SALARY, SALARY_DAYS = 2000, 6
SAVED = PER_SALARY * SALARY_DAYS   # what the dabba holds in month 7
REPAIR = 12000                     # the laptop repair
assert SAVED == REPAIR
assert (inr(PER_SALARY), inr(SAVED), inr(REPAIR)) == ("₹2,000", "₹12,000", "₹12,000")

# ---- frame plan (from the voice timing) ----
F_B, F_C, F_D, F_E, F_F, F_G, F_H, F_I = 62, 185, 255, 328, 408, 462, 537, 606
F_DROP = 160                      # coin goes into the dabba
F_DIES = 282                      # laptop dies
F_LID = 448                       # lid comes off

kit.reset(seed=41)
random.seed(41)
S = render.setup(frames=FRAMES)
EXPOSURE = -0.6
real.look(exposure=EXPOSURE)
B = real.B

# ================================================================ SET: a PG room at night
kit.night_sky(top="0B1224", mid="17213A", horizon="3A3040", strength=0.5, light=0.02)

H = 2.9
BACK = 2.4                         # front face of the back wall
LEFT = -1.9                        # left wall face
wall = real.plaster("6E8584", rough=0.9, stain=1.0)
wall_side = real.plaster("667C7B", rough=0.9, stain=1.0)
kit.plane((0.4, 0.3, 0), (6.5, 6.0), real.tiles("5E584E", "544E45", "2E2A24", size=0.22, rough=0.25))
kit.plane((0.4, 0.3, H), (6.5, 6.0), real.plaster("A9A598"), rot=(math.pi, 0, 0))

# back wall in pieces around a window (behind the fridge, right)
WX, WW, WB, WT = 0.95, 0.85, 1.3, 2.25
xl, xr = LEFT, 3.0
kit.cube(((xl + WX - WW / 2) / 2, BACK + 0.1, H / 2), (WX - WW / 2 - xl, 0.2, H), wall)
kit.cube(((WX + WW / 2 + xr) / 2, BACK + 0.1, H / 2), (xr - WX - WW / 2, 0.2, H), wall)
kit.cube((WX, BACK + 0.1, WB / 2), (WW, 0.2, WB), wall)
kit.cube((WX, BACK + 0.1, (H + WT) / 2), (WW, 0.2, H - WT), wall)
kit.cube((LEFT - 0.1, 0.4, H / 2), (0.2, 5.0, H), wall_side)
B.box((0.5, BACK - 0.03, 0.05), (5.0, 0.05, 0.1), kit.mat("4A4740", 0.5))              # skirting
B.box((LEFT + 0.03, 0.4, 0.05), (0.05, 5.0, 0.1), kit.mat("4A4740", 0.5))

# outside the window: night sky, a far building with a few lit windows, a sodium streetlight
kit.plane((WX, BACK + 1.6, 1.8), (3.0, 2.4), kit.glow("16213A", 0.7), rot=(math.pi / 2, 0, 0))
kit.cube((WX - 0.15, BACK + 1.3, 1.2), (1.1, 0.1, 1.95), kit.mat("0E1016", 0.9))
for k in range(8):
    B.box((WX - 0.55 + random.uniform(0, 0.8), BACK + 1.24, random.uniform(1.35, 2.1)), (0.05, 0.01, 0.07), kit.glow(random.choice(["FFC77A", "FFD9A0", "BFD4FF"]), 2.5))
kit.ball((WX + 0.36, BACK + 0.9, 2.05), 0.06, kit.glow("FFA34A", 25))                      # the streetlight
grill = kit.mat("1C1F24", 0.4, 0.7)
for k in range(6):
    B.box((WX - WW / 2 + 0.08 + k * (WW - 0.16) / 5, BACK + 0.0, (WB + WT) / 2), (0.016, 0.016, WT - WB), grill)
for z in (WB + 0.25, (WB + WT) / 2, WT - 0.25):
    B.box((WX, BACK + 0.0, z), (WW, 0.014, 0.014), grill)
B.box((WX, BACK - 0.03, WB - 0.03), (WW + 0.2, 0.2, 0.05), kit.mat("8A857C", 0.8, bump=0.4, scale=30))   # sill
for sx in (-1, 1):
    B.box((WX + sx * (WW / 2 + 0.02), BACK + 0.05, (WB + WT) / 2), (0.05, 0.12, WT - WB + 0.05), kit.mat("2E2A26", 0.6))
for k in range(5):                                                                          # curtain pushed aside
    B.cyl((WX + WW / 2 + 0.06 + k * 0.05, BACK - 0.1, (WB + WT) / 2 + 0.1), 0.035, WT - WB + 0.3, real.fabric("55663B"), 8)
B.box((WX, BACK - 0.08, WT + 0.12), (WW + 0.6, 0.02, 0.02), kit.mat("8A8A8A", 0.3, 0.8))   # curtain rod
B.cyl((WX - 0.25, BACK - 0.05, WB + 0.05), 0.035, 0.1, kit.mat("C9CDD2", 0.18, 1.0), 14)   # tumbler on the sill
B.cyl((WX - 0.12, BACK - 0.05, WB + 0.05), 0.04, 0.1, kit.mat("3A6A9A", 0.4), 14)          # toothbrush mug

# posters with no text (colour blocks), a blank wall calendar, a switchboard and wires
for (px, pz, pw, ph, cols) in ((-1.25, 1.8, 0.5, 0.68, ("2F4858", "C0663A", "D8CDB6")), (-0.45, 2.0, 0.4, 0.52, ("5A262C", "B98E3A", "1F3A5A"))):
    B.box((px, BACK - 0.012, pz), (pw, 0.01, ph), kit.mat(cols[0], 0.7))
    B.box((px, BACK - 0.018, pz + ph * 0.12), (pw * 0.6, 0.01, ph * 0.4), kit.mat(cols[1], 0.7))
    B.box((px + pw * 0.1, BACK - 0.02, pz - ph * 0.3), (pw * 0.5, 0.01, ph * 0.12), kit.mat(cols[2], 0.7))
B.box((0.2, BACK - 0.012, 1.9), (0.3, 0.01, 0.42), kit.mat("D8D3C6", 0.8))                  # calendar (blank)
B.box((0.2, BACK - 0.016, 2.06), (0.3, 0.01, 0.09), kit.mat("8E3B2E", 0.7))
B.box((0.05, BACK - 0.03, 1.25), (0.22, 0.03, 0.15), kit.mat("D9D5CC", 0.4))                # switchboard
for k in range(4):
    B.box((-0.02 + k * 0.045, BACK - 0.05, 1.26), (0.02, 0.012, 0.045), kit.mat("5A5A5C", 0.4))
wire = kit.mat("0B0B0C", 0.5)
kit.tube([(0.05, BACK - 0.04, 1.33), (0.1, BACK - 0.04, 1.9), (0.0, BACK - 0.04, 2.85)], 0.007, wire, "wire")
kit.tube([(0.0, BACK - 0.04, 1.18), (-0.4, BACK - 0.04, 0.95), (-0.55, BACK - 0.04, 0.8)], 0.007, wire, "wire")
# a nylon rope across the back-left corner with clothes drying on it
kit.tube([(LEFT + 0.02, 1.0, 2.3), (-1.0, 1.7, 2.16), (-0.1, BACK - 0.05, 2.3)], 0.006, kit.mat("B9B2A0", 0.7), "rope")
for (cx, cy, cz, w_, h_, c, rz, shirt) in ((-1.5, 1.25, 1.88, 0.42, 0.55, "2E4A6B", 0.6, True), (-1.05, 1.68, 1.86, 0.38, 0.6, "7A2A2A", 0.6, True),
                                           (-0.6, 1.98, 1.98, 0.35, 0.36, "C8C2B2", 0.5, False)):
    m_ = real.fabric(c)
    top = cz + h_ / 2
    if shirt:   # a T-shirt pegged by its hem: body, two sleeves hanging, a slight sway of folds
        B.box((cx, cy, cz), (w_, 0.03, h_), m_, rot=(0.06, 0, rz))
        for s in (-1, 1):
            B.box((cx + s * (w_ / 2 + 0.06) * math.cos(rz), cy + s * (w_ / 2 + 0.06) * math.sin(rz), cz - h_ / 2 + 0.1),
                  (0.14, 0.028, 0.2), m_, rot=(0.06, s * 0.35, rz))
        for k in range(3):
            B.box((cx + (k - 1) * w_ * 0.3 * math.cos(rz), cy + (k - 1) * w_ * 0.3 * math.sin(rz) - 0.02, cz), (0.035, 0.02, h_ * 0.9), m_, rot=(0.06, 0, rz))
        B.box((cx, cy - 0.005, cz - h_ / 2 + 0.02), (w_ * 0.42, 0.035, 0.06), real.fabric("1A1A1A"), rot=(0.06, 0, rz))   # neck opening, upside down
    else:       # a towel folded over the rope
        for d in (-0.02, 0.02):
            B.box((cx - d * math.sin(rz), cy + d * math.cos(rz), top - h_ * (0.5 if d < 0 else 0.3)), (w_, 0.015, h_ * (1.0 if d < 0 else 0.6)), m_, rz=rz)
        B.box((cx, cy, top - 0.01), (w_, 0.05, 0.03), m_, rz=rz)
    for s in (-0.3, 0.3):   # clothes pegs
        B.box((cx + s * w_ * math.cos(rz), cy + s * w_ * math.sin(rz), top + 0.02), (0.015, 0.03, 0.07), kit.mat(random.choice(["2F8F6A", "C24F3A", "3A6A9A"]), 0.4), rz=rz)

# the mattress on the floor (left foreground, soft), a printed bedsheet, a pillow
sheet = bpy.data.materials.new("bedsheet"); sheet.use_nodes = True
nt = sheet.node_tree; bs = nt.nodes["Principled BSDF"]
tc = nt.nodes.new("ShaderNodeTexCoord"); chk = nt.nodes.new("ShaderNodeTexChecker")
chk.inputs["Scale"].default_value = 14
chk.inputs["Color1"].default_value = kit.rgb("2A4E68"); chk.inputs["Color2"].default_value = kit.rgb("B5A67E")
nt.links.new(tc.outputs["Object"], chk.inputs["Vector"]); nt.links.new(chk.outputs["Color"], bs.inputs["Base Color"])
bs.inputs["Roughness"].default_value = 0.95
kit.cube((-1.25, 0.3, 0.09), (1.0, 2.0, 0.18), sheet, bev=0.05)
B.box((-1.25, 1.05, 0.24), (0.6, 0.32, 0.12), real.fabric("D8D0BE"), bev=0.04)
B.cyl((-1.0, -0.45, 0.27), 0.11, 0.8, real.fabric("6A3E30"), 14, rot=(0, math.pi / 2, 0.3))
B.box((-1.75, 2.15, 0.35), (0.3, 0.2, 0.45), real.fabric("2A2D33"), rz=0.2, bev=0.04)       # backpack
for k in range(2):                                                                          # slippers
    B.box((-0.45 + k * 0.13, 0.25, 0.02), (0.1, 0.25, 0.03), kit.mat("1E2E44", 0.7), rz=0.3 + k * 0.2)

# the study desk (back left, behind the buddy) with the laptop, books, a tumbler and a lamp
TX, TY, TZ = -0.8, 1.95, 0.74
B.box((TX, TY, TZ), (1.0, 0.6, 0.03), real.wood("4E321E", 0.45))
for sx in (-1, 1):
    for sy in (-1, 1):
        B.box((TX + sx * 0.46, TY + sy * 0.26, TZ / 2), (0.03, 0.03, TZ), kit.mat("2A2B2E", 0.4, 0.8))
B.box((TX, TY - 0.28, TZ - 0.07), (0.94, 0.02, 0.1), real.wood("3E2816", 0.5))
for k in range(4):
    B.box((TX - 0.38, TY + 0.08, TZ + 0.03 + k * 0.032), (0.2, 0.27, 0.03), kit.mat(random.choice(["6A2828", "2E4E6E", "C9C2AE", "45603A"]), 0.7), rz=0.12 * k - 0.1)
B.cyl((TX + 0.38, TY - 0.12, TZ + 0.065), 0.035, 0.1, kit.mat("C9CDD2", 0.18, 1.0), 14)
B.box((TX + 0.25, TY + 0.1, TZ + 0.02), (0.07, 0.14, 0.01), kit.mat("111214", 0.15), rz=0.3)   # phone
# the laptop, turned toward the buddy and camera
lap = [kit.cube((0, 0, 0.01), (0.36, 0.24, 0.015), kit.mat("2C2E33", 0.35, 0.6), bev=0.004)]
lid_l = kit.cube((0, 0.115, 0.125), (0.36, 0.012, 0.23), kit.mat("2C2E33", 0.35, 0.6), bev=0.004)
lid_l.rotation_euler.x = -0.22
lap.append(lid_l)
SCREEN_M = bpy.data.materials.new("screen"); SCREEN_M.use_nodes = True
snt = SCREEN_M.node_tree; snt.nodes.clear()
sem = snt.nodes.new("ShaderNodeEmission"); sem.inputs["Color"].default_value = kit.rgb("9FC2FF")
sem.inputs["Strength"].default_value = 2.2
sdark = snt.nodes.new("ShaderNodeBsdfPrincipled"); sdark.inputs["Base Color"].default_value = kit.rgb("050608"); sdark.inputs["Roughness"].default_value = 0.08
smx = snt.nodes.new("ShaderNodeMixShader"); so = snt.nodes.new("ShaderNodeOutputMaterial")
snt.links.new(sdark.outputs[0], smx.inputs[1]); snt.links.new(sem.outputs[0], smx.inputs[2]); snt.links.new(smx.outputs[0], so.inputs["Surface"])
kit.no_light_sampling(SCREEN_M)
scr = kit.cube((0, 0.108, 0.13), (0.33, 0.004, 0.2), SCREEN_M)
scr.rotation_euler.x = -0.22
lap.append(scr)
laptop = kit.group(lap, loc=(TX + 0.05, TY - 0.05, TZ + 0.016), rz=0.45, name="laptop")
# desk lamp (a steel reading lamp), clicks on in the first frames
LX, LY = TX + 0.36, TY + 0.15
B.cyl((LX, LY, TZ + 0.025), 0.07, 0.02, kit.mat("8E949B", 0.3, 1.0), 16)
B.cyl((LX, LY, TZ + 0.2), 0.008, 0.34, kit.mat("8E949B", 0.3, 1.0), 8)
B.cyl((LX - 0.04, LY - 0.03, TZ + 0.38), 0.085, 0.11, kit.mat("1E3B34", 0.4, 0.3), 16, r2=0.03, rot=(0.5, 0.35, 0))
LAMP_BULB = kit.glow("FFD9A0", 20.0)
kit.ball((LX - 0.06, LY - 0.06, TZ + 0.34), 0.025, LAMP_BULB)
B.box((TX + 0.1, TY + 0.55, 0.4), (0.4, 0.3, 0.8), kit.mat("232427", 0.5), rz=0.0)         # chair behind the desk (dark)

# the small fridge (right of the buddy) with the dabba on top: the villain
FX, FY, FH = 0.62, 1.2, 0.7
fr = kit.mat("CFCBC2", 0.3, coat=0.3)
kit.cube((FX, FY, FH / 2 + 0.03), (0.46, 0.46, FH), fr, bev=0.03)
B.box((FX + 0.19, FY - 0.235, FH * 0.55), (0.025, 0.02, 0.3), kit.mat("8E949B", 0.3, 0.9))   # handle
B.box((FX, FY - 0.232, FH * 0.88), (0.42, 0.006, 0.006), kit.mat("8A8680", 0.5))             # door seam
for (mx_, mz_, mc) in ((-0.1, 0.6, "C24F3A"), (0.05, 0.42, "3A7A5A"), (-0.14, 0.3, "C79A40")):
    B.cyl((FX + mx_, FY - 0.238, mz_), 0.025, 0.01, kit.mat(mc, 0.4), 12, rot=(math.pi / 2, 0, 0))   # magnets
B.box((FX - 0.03, FY - 0.237, 0.5), (0.09, 0.004, 0.12), kit.mat("E8E4D8", 0.8))              # a blank note
for sx in (-1, 1):
    B.box((FX + sx * 0.18, FY, 0.015), (0.04, 0.36, 0.03), kit.mat("1A1A1A", 0.5))
FT = FH + 0.03 + 0.003                                                                       # fridge top
B.box((FX, FY + 0.02, FT + 0.004), (0.4, 0.38, 0.008), kit.mat("B9A990", 0.9))              # doily
steel = kit.mat("C9CDD2", 0.16, 1.0, bump=0.02, scale=60)
DX, DY, DR, DH = FX - 0.06, FY - 0.02, 0.13, 0.24
dabba = kit.cyl((DX, DY, FT + DH / 2 + 0.008), DR, DH, steel, 48, bev=0.006, smooth=True)
for z in (0.05, 0.19):
    B.cyl((DX, DY, FT + 0.008 + z), DR + 0.004, 0.008, kit.mat("AEB3B8", 0.2, 1.0), 48)        # pressed rings
# the lid (separate: it hops on the coin drop and pops off on the reveal)
lid_parts = [kit.cyl((0, 0, 0), DR + 0.008, 0.028, steel, 48, bev=0.004, smooth=True),
             kit.cyl((0, 0, 0.022), 0.03, 0.022, steel, 20, bev=0.003, smooth=True)]
LID0 = Vector((DX, DY, FT + 0.008 + DH + 0.013))
lid = kit.group(lid_parts, loc=LID0, name="lid")
# coins inside, glowing warmly once the lid is off
inside = kit.cyl((DX, DY, FT + DH - 0.012), DR - 0.012, 0.012, kit.mat("FFC43D", 0.25, 1.0, emit=1.5), 32)
kit.show_between(inside, F_LID)
B.cyl((FX + 0.16, FY + 0.12, FT + 0.13), 0.035, 0.26, kit.mat("8E949B", 0.25, 1.0), 16)     # steel bottle
# beside the fridge: a steel bucket, an air cooler at the back
B.cyl((FX + 0.48, FY - 0.15, 0.16), 0.15, 0.32, kit.mat("9AA0A6", 0.3, 0.9), 24, r2=0.17)
B.cyl((FX + 0.48, FY - 0.15, 0.33), 0.17, 0.015, kit.mat("6E747A", 0.3, 0.9), 24)
B.box((FX + 0.62, FY + 0.75, 0.5), (0.5, 0.4, 1.0), kit.mat("D8D4CA", 0.5), bev=0.02)
for k in range(9):
    B.box((FX + 0.62, FY + 0.545, 0.25 + k * 0.07), (0.42, 0.01, 0.025), kit.mat("7A766C", 0.7))
# near-camera foreground: the corner of a plastic chair (right) and a steel jug on the floor (left)
fgc = kit.mat("4A1F1C", 0.45)
B.box((0.75, -0.75, 0.46), (0.45, 0.42, 0.04), fgc, rz=0.4)
B.box((0.85, -0.58, 0.74), (0.45, 0.04, 0.55), fgc, rz=0.4)
for a in (-0.18, 0.18):
    B.box((0.75 + a, -0.75, 0.22), (0.03, 0.03, 0.46), fgc)
B.flush("pg")

# the six coins (₹2,000 each) that hop out of the dabba onto the fridge top on the reveal
CR = 0.068
coin_src = kit.coin((0, 0, -20), CR)
stack = []
for i in range(SALARY_DAYS):
    c = kit.instance(coin_src, (0, 0, -20))
    for ch in coin_src.children:
        cc = ch.copy(); bpy.context.scene.collection.objects.link(cc); cc.parent = c
    stack.append(c)
SX_, SY_ = FX + 0.135, FY - 0.1
for i, c in enumerate(stack):
    f0 = F_G + 3 + i * 4
    top = Vector((DX, DY, FT + DH))
    end = Vector((SX_ + random.uniform(-0.005, 0.005), SY_ + random.uniform(-0.005, 0.005), FT + 0.008 + CR * 0.11 + i * CR * 0.225))
    kit.show_between(c, f0)
    for k in range(0, 9, 2):
        u = k / 8
        p = top.lerp(end, u) + Vector((0, 0, 0.2 * math.sin(u * math.pi)))
        kit.key(c, "location", f0 + k, p)
        kit.key(c, "rotation_euler", f0 + k, (6.0 * (1 - u), 0, random.uniform(0, 3) * (1 - u)))
    kit.key(c, "location", f0 + 10, end)

# ================================================================ LIGHTS (motivated)
S.cycles.samples = 8
S.cycles.max_bounces = 3; S.cycles.diffuse_bounces = 2; S.cycles.glossy_bounces = 1
lamp = bpy.data.lights.new("desklamp", "POINT"); lamp.energy = 30; lamp.color = kit.rgb("FFC98A")[:3]; lamp.shadow_soft_size = 0.05
lo = bpy.data.objects.new("desklamp", lamp); S.collection.objects.link(lo); lo.location = (LX - 0.07, LY - 0.08, TZ + 0.3)
screen_l = kit.area("screen", (TX + 0.15, TY - 0.25, TZ + 0.2), (0.0, 0.9, 0.7), 14, "9FC2FF", 0.3)
win_l = kit.area("window", (WX, BACK + 0.4, 1.8), (0.0, 0.8, 0.6), 45, "7FA0E8", 1.0)
sodium = bpy.data.lights.new("sodium", "SPOT"); sodium.energy = 300; sodium.color = kit.rgb("FF9A45")[:3]
sodium.spot_size = math.radians(28); sodium.spot_blend = 0.4; sodium.shadow_soft_size = 0.05
so_ = bpy.data.objects.new("sodium", sodium); S.collection.objects.link(so_); so_.location = (WX + 0.36, BACK + 0.9, 2.05)
kit.aim(so_, (-0.5, 0.9, 0.0))
key_l = kit.area("key", (-0.55, -0.7, 1.9), (0.25, 1.05, 0.75), 55, "FFE0BC", 0.6)   # also catches the dabba
rim_l = kit.area("rim", (1.0, 2.1, 1.7), (0.1, 1.0, 0.7), 70, "CFE0FF", 0.7)
gold_l = bpy.data.lights.new("dabba_glow", "POINT"); gold_l.color = kit.rgb("FFB84A")[:3]; gold_l.shadow_soft_size = 0.05
go = bpy.data.objects.new("dabba_glow", gold_l); S.collection.objects.link(go); go.location = (DX, DY, FT + DH + 0.05)

def keys(datablock, path, pts):
    for f, v in pts:
        setattr(datablock, path, v); datablock.keyframe_insert(path, frame=f)

def keys_node(sock, pts):
    for f, v in pts:
        sock.default_value = v; sock.keyframe_insert("default_value", frame=f)

# the desk lamp clicks on over the first frames (the light change that opens the Reel)
keys(lamp, "energy", [(1, 5), (3, 5), (4, 30), (6, 20), (8, 30)])
keys_node(LAMP_BULB.node_tree.nodes["Emission"].inputs["Strength"], [(1, 3), (3, 3), (4, 20), (6, 13), (8, 20)])
# the laptop: flickers on frame ~30 and ~215 (the clues), dies at F_DIES
scr_pts = [(1, 1.0), (28, 1.0), (29, 0.15), (31, 1.0), (33, 0.3), (35, 1.0),
           (212, 1.0), (213, 0.1), (215, 0.9), (217, 0.2), (220, 1.0),
           (F_DIES - 6, 1.0), (F_DIES - 5, 0.2), (F_DIES - 3, 1.0), (F_DIES - 1, 0.1), (F_DIES, 1.0), (F_DIES + 1, 0.0)]
keys_node(smx.inputs["Fac"], scr_pts)
keys(screen_l.data, "energy", [(f, 14 * v) for f, v in scr_pts])
# the dabba glows open on the reveal
keys(gold_l, "energy", [(1, 0), (F_LID, 0), (F_LID + 4, 30), (F_G, 90), (F_G + 3, 160), (F_G + 20, 70), (FRAMES, 60)])
keys_node(inside.data.materials[0].node_tree.nodes["Principled BSDF"].inputs["Emission Strength"],
          [(F_LID, 1.0), (F_G, 6.0), (F_G + 20, 3.0)])

# lid: hops on the coin drop, pops off on the reveal
for f, dz in ((F_DROP - 2, 0), (F_DROP + 1, 0.05), (F_DROP + 4, 0.0), (F_DROP + 6, 0.012), (F_DROP + 8, 0)):
    kit.key(lid, "location", f, LID0 + Vector((0, 0, dz)))
kit.key(lid, "rotation_euler", F_LID - 4, (0, 0, 0)); kit.key(lid, "location", F_LID - 4, LID0)
for f, off, rot in ((F_LID, (0, 0, 0.03), (0, 0, 0)), (F_LID + 4, (0.06, -0.04, 0.22), (0.5, -0.8, 0)),
                    (F_LID + 8, (0.18, -0.1, 0.42), (1.2, -2.0, 0)), (F_LID + 12, (0.34, -0.16, 0.55), (2.0, -3.4, 0))):
    kit.key(lid, "location", f, LID0 + Vector(off)); kit.key(lid, "rotation_euler", f, rot)
kit.show_between(lid, 1, F_LID + 13)

# ================================================================ CHARACTER
BX, BY = -0.06, 0.82
b = Buddy(loc=(BX, BY, 0), scale=0.36, rz=0.08, coin=True, seed=3)
hand_coin = [c for c in b.arms[1].children if c.data.materials and c.data.materials[0].name.startswith("m_FFC43D_0.45")][0]
kit.show_between(hand_coin, 100, F_DROP - 1)

b.pose(1, F_B, bob=0.5, point=1.0, hold=0.6, lean=0.1)        # glaring, pointing at the villain
b.pose(F_B, 100, bob=0.4, lean=-0.1)
b.pose(100, F_DROP, bob=0.3, point=1.0, hold=1.0, lean=0.3)   # grudgingly feeds it
b.pose(F_DROP, F_C, bob=0.3, lean=-0.15)
b.pose(F_C, F_D, bob=0.4, lean=-0.25)
b.pose(F_D, F_DIES, bob=0.6, lean=-0.1)
b.pose(F_DIES, F_E, bob=0.9, lean=-0.3)
b.pose(F_E, F_F, bob=0.4, lean=-0.2)
b.pose(F_F, F_G, bob=0.5, point=1.0, hold=0.8, lean=0.3)
b.pose(F_G, F_H, bob=0.8, cheer=0.8)
b.pose(F_H, F_I, bob=0.6, hold=0.9, lean=0.2)
b.pose(F_I, 690, bob=0.6, wave=0.5)
b.pose(690, FRAMES, bob=0.5, point=1.0, hold=0.6, lean=0.1)  # back to the opening pose (loop)
b.hop(F_DIES + 2, 0.15)
b.hop(F_G + 4, 0.2)
for f, m in ((1, "determined"), (F_B, "bored"), (F_DROP, "sad"), (F_C, "bored"), (200, "determined"),
             (F_D, "happy"), (F_DIES, "shocked"), (F_E, "worried"), (375, "sad"),
             (F_F, "determined"), (F_G, "shocked"), (F_G + 14, "grin"), (F_H, "happy"), (F_I, "wink"), (650, "smug"), (700, "determined")):
    b.mood(m, f)
b.finish(FRAMES)

# ================================================================ CAMERA (one shot; ends on its frame-1 pose)
POS, LOOK, FOC = (0.12, -1.55, 1.0), (0.08, 1.3, 0.7), (BX + 0.1, BY - 0.05, 0.6)
rig = kit.camera(pos=POS, look=LOOK, focus=FOC, lens=30, fstop=2.2)
S.render.use_motion_blur = False
cam = rig[0]
cam.data.shift_y = 0.1
kit.move(rig, "push_in", 1, F_C, 0.12)
kit.move(rig, "drift", F_C, F_F, -0.2)
# he turns to the villain: the camera eases in toward the dabba (buddy and dabba share the frame)
bpy.context.scene.frame_set(F_F)
p0, t0 = rig[0].location.copy(), rig[1].location.copy()
p1 = p0 + (t0 - p0) * 0.07 + Vector((0.1, 0, 0.0))
t1 = t0.lerp(Vector((DX - 0.2, DY, FT + 0.05)), 0.5)
for i in range(0, 19):
    u = kit.ease(i / 18)
    f = round(F_F + (F_G - F_F) * i / 18)
    kit.key(rig[0], "location", f, p0.lerp(p1, u)); kit.key(rig[1], "location", f, t0.lerp(t1, u))
kit.punch(rig, F_G, 0.4)
kit.move(rig, "hold", F_G + 10, F_I)
# glide back to the opening pose so the end flows into frame 1
bpy.context.scene.frame_set(F_I)
for o, v in ((rig[0], POS), (rig[1], LOOK)):
    a = o.location.copy()
    for i in range(0, 31):
        u = kit.ease(i / 30)
        kit.key(o, "location", round(F_I + 30 + (FRAMES - 10 - F_I - 30) * i / 30), a.lerp(Vector(v), u))
bpy.context.scene.frame_set(1)

# ================================================================ TEXT (strings are literal and listed in meta.json)
ov = Overlay(S)
ov.text("Meet the villain", "line", 1, F_B, y=0.15, hi="villain")
ov.text("of my salary.", "line", 5, F_B, y=0.235, pop="slam")
ov.text("Mom's rule:", "label", F_B, F_C, y=0.135)
ov.text("₹2,000 of every salary", "line", 84, F_C, y=0.21, hi="₹2,000", pop="slam")
ov.text("goes in this dabba.", "line", 96, F_C, y=0.29, hi="dabba", pop="slam")
ov.text("6 salary days later:", "label", F_C, F_D, y=0.14)
ov.text("I still hate it.", "line", 196, F_D, y=0.22, hi="hate", pop="slam")
ov.text("But in month 7,", "line", F_D, F_E, y=0.15)
ov.text("my laptop dies.", "line", 268, F_E, y=0.235, hi="dies", pop="slam")
ov.text("Laptop repair:", "label", F_E, F_G, y=0.135)
ov.text("₹12,000", "hero", 334, F_G, y=0.225, pop="slam")
ov.text("Payday: weeks away.", "label", 356, F_F, y=0.32)
ov.text("So I open the villain…", "label", F_F, F_G, y=0.32, hi="villain")
ov.text("₹12,000", "hero", F_G, F_H, y=0.2, hi="₹12,000", pop="slam")
ov.text("₹2,000 × 6 salary days", "label", 470, F_H, y=0.3)
ov.text("Not a villain.", "line", F_H, F_I, y=0.15, pop="slam")
ov.text("My emergency fund:", "line", 541, F_I, y=0.235, hi="emergency", pop="slam")
ov.text("money kept for surprises like this", "label", 548, F_I, y=0.31)
ov.text("Saw it coming?", "line", F_I, None, y=0.15, pop="slam")
ov.text("Yes or no?", "line", 614, None, y=0.235, hi="Yes", pop="slam")
ov.text("Follow RXT for", "label", 632, None, y=0.33)
ov.text("better financial health", "label", 632, None, y=0.385)

render.run(S, ov, render.cli())
