"""RXT Reel: "Free delivery cost me ₹150". Cinematic Real: a rented-flat kitchen at night.
Run through the pipeline: python reels_blender.py run <folder> -- --start 1 --end 3 --out frames
"""
import os, sys, math, random
SKILL = os.environ.get("STYLE_SKILL", "")
sys.path.insert(0, SKILL)
import bpy
from mathutils import Vector
import kit, real, render
from buddy import Buddy
from typography import Overlay

FPS = 30
DUR = 19.95
FRAMES = round(DUR * FPS)           # 598 (the pipeline uses round(duration * 30) too)


def F(t):
    """Seconds -> 1-based frame."""
    return int(round(t * FPS)) + 1


# ---- the money maths, computed (never typed by hand) ----
CART, FEE, FREE_AT = 349, 49, 499
SNACKS = {"chips": 70, "noodles": 45, "choco": 35}
ADD = FREE_AT - CART                 # what the cart needs to reach free delivery
assert ADD == 150 and sum(SNACKS.values()) == ADD
assert CART + sum(SNACKS.values()) == FREE_AT
assert FEE == 49 and ADD - FEE == 101   # spent ₹150 to save ₹49: ₹101 more than just paying the fee

kit.reset(seed=2612)
S = render.setup(frames=FRAMES)
real.look(exposure=-0.35, grain=0.016)

B = real.B
W, D, H = 4.0, 4.0, 3.2              # room width, depth to the back wall, ceiling height
CY = 2.5                             # the characters stand at this y


# ---------------------------------------------------------------- materials
def wall_tiles(col="4F8A72", col2="467D67", grout="C9C4B4", size=0.2):
    """Glossy kitchen wall tiles (a vertical wall: map x and z into the tile grid)."""
    name = f"walltiles_{col}"
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m, nt, b = real._nodes(name); L = nt.links.new
    g = nt.nodes.new("ShaderNodeNewGeometry")
    sp = nt.nodes.new("ShaderNodeSeparateXYZ"); L(g.outputs["Position"], sp.inputs[0])
    cb = nt.nodes.new("ShaderNodeCombineXYZ"); L(sp.outputs["X"], cb.inputs["X"]); L(sp.outputs["Z"], cb.inputs["Y"])
    br = nt.nodes.new("ShaderNodeTexBrick")
    br.inputs["Scale"].default_value = 1.0 / size; br.inputs["Mortar Size"].default_value = 0.012
    br.inputs["Brick Width"].default_value = 1.0; br.inputs["Row Height"].default_value = 1.0
    br.offset = 0.0
    br.inputs["Color1"].default_value = kit.rgb(col); br.inputs["Color2"].default_value = kit.rgb(col2)
    br.inputs["Mortar"].default_value = kit.rgb(grout)
    L(cb.outputs[0], br.inputs["Vector"])
    # cooking soot and grease: darkens the tiles toward the stove end, patchy
    nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 7; nz.inputs["Detail"].default_value = 6
    L(g.outputs["Position"], nz.inputs["Vector"])
    nm = nt.nodes.new("ShaderNodeMapRange"); nm.inputs["From Min"].default_value = 0.38; nm.inputs["From Max"].default_value = 0.68
    L(nz.outputs["Fac"], nm.inputs["Value"])
    xm = nt.nodes.new("ShaderNodeMapRange"); xm.inputs["From Min"].default_value = -0.4; xm.inputs["From Max"].default_value = -1.9
    xm.inputs["To Min"].default_value = 0.0; xm.inputs["To Max"].default_value = 0.85
    L(sp.outputs["X"], xm.inputs["Value"])
    mul = nt.nodes.new("ShaderNodeMath"); mul.operation = "MULTIPLY"
    L(nm.outputs["Result"], mul.inputs[0]); L(xm.outputs["Result"], mul.inputs[1])
    mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = "RGBA"
    mx.inputs["B"].default_value = kit.rgb("1D1912")
    L(mul.outputs[0], mx.inputs["Factor"]); L(br.outputs["Color"], mx.inputs["A"]); L(mx.outputs["Result"], b.inputs["Base Color"])
    # oily grime band behind the stove, a little uneven
    rr = nt.nodes.new("ShaderNodeMapRange"); rr.inputs["To Min"].default_value = 0.12; rr.inputs["To Max"].default_value = 0.6
    L(br.outputs["Fac"], rr.inputs["Value"]); L(rr.outputs["Result"], b.inputs["Roughness"])
    bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.3
    L(br.outputs["Fac"], bp.inputs["Height"]); L(bp.outputs["Normal"], b.inputs["Normal"])
    return m


steel = kit.mat("C9CDD2", 0.2, 1.0, bump=0.05, scale=80)
steel_dull = kit.mat("9EA3A8", 0.38, 1.0, bump=0.1, scale=60)
granite = kit.mat("232826", 0.2, bump=0.12, scale=60)
cab = kit.mat("5C7F7B", 0.5, bump=0.1, scale=30)
cab_dark = kit.mat("3F5A57", 0.55)
wood_m = real.wood("5E3B22", 0.5)
ink_m = kit.mat("16171A", 0.5)

# ---------------------------------------------------------------- the room
wall_m = real.plaster("8F9A82", stain=0.7)
kit.cube((0, D + 0.1, H / 2), (W, 0.2, H), wall_m)
for s in (-1, 1):
    kit.cube((s * (W / 2 + 0.1), D / 2 - 3, H / 2), (0.2, D + 6, H), real.plaster("8A9580", stain=0.7))
kit.plane((0, D / 2 - 3, 0), (W, D + 6), real.tiles("6F6A60", "625D54", "3E3B35", size=0.4, rough=0.3))
kit.plane((0, D / 2 - 3, H), (W, D + 6), real.plaster("A8A294", stain=0.8), rot=(math.pi, 0, 0))
for x0, y0, sx, sy in ((0, D - 0.01, W, 0.03), (-W / 2 + 0.01, D / 2 - 3, 0.03, D + 6), (W / 2 - 0.01, D / 2 - 3, 0.03, D + 6)):
    B.box((x0, y0, 0.05), (sx, sy, 0.1), kit.mat("7A756A", 0.5))                 # skirting

# splashback tiles, grimy near the stove
kit.cube((0, D - 0.015, 1.25), (W, 0.03, 0.7), wall_tiles())
B.box((0, D - 0.035, 1.6), (W, 0.05, 0.03), kit.mat("A9A494", 0.4))              # tile top trim

# counter (a cooking platform with cabinet doors) and a granite top
CX0, CX1 = -W / 2, 1.15
cw, ccx = CX1 - CX0, (CX0 + CX1) / 2
kit.cube((ccx, D - 0.38, 0.43), (cw, 0.72, 0.86), cab_dark)
kit.cube((ccx, D - 0.36, 0.89), (cw, 0.78, 0.04), granite)
n_doors = 6
for k in range(n_doors):
    dx = CX0 + (k + 0.5) * cw / n_doors
    B.box((dx, D - 0.745, 0.43), (cw / n_doors - 0.03, 0.02, 0.78), cab)
    B.box((dx + 0.15, D - 0.765, 0.62), (0.03, 0.02, 0.14), steel)               # handle
B.box((ccx, D - 0.74, 0.04), (cw, 0.04, 0.08), kit.mat("0C0D0E", 0.7))           # kick plate

# fridge in a quilted cover
fx = 1.62
fr = kit.mat("A8BFC7", 0.8, bump=0.35, scale=50)
B.box((fx, D - 0.42, 0.88), (0.74, 0.72, 1.76), fr)
B.box((fx, D - 0.79, 1.06), (0.7, 0.02, 0.02), kit.mat("6E8A94", 0.8))           # door seam
B.box((fx - 0.28, D - 0.8, 1.35), (0.03, 0.03, 0.5), steel)                      # handle
B.box((fx - 0.28, D - 0.8, 0.65), (0.03, 0.03, 0.35), steel)
for k, c in enumerate(("C6483A", "E8E3D4", "3B7A9A", "D9A441")):                 # fridge magnets and a blank note
    B.box((fx + 0.1 + (k % 2) * 0.12, D - 0.8, 1.45 + (k // 2) * 0.1), (0.05, 0.015, 0.05), kit.mat(c, 0.5))
B.box((fx + 0.05, D - 0.8, 1.2), (0.14, 0.01, 0.18), kit.mat("F2EDD6", 0.9), rz=0.08)
B.box((fx, D - 0.5, 1.82), (0.6, 0.45, 0.12), kit.mat("6B6F73", 0.5))            # a tub on top
B.cyl((fx - 0.15, D - 0.45, 2.0), 0.14, 0.3, steel_dull, 20)                       # a steel patila
B.box((fx + 0.2, D - 0.5, 1.92), (0.3, 0.3, 0.08), kit.mat("A04E3A", 0.8))        # a folded cloth

# a barred window onto the lane (dark glass, a streetlamp glow and a far lit window)
wx, wz = 0.55, 2.15
frame_m = kit.mat("30343A", 0.5, 0.6)
sky = kit.glow("1B2744", 0.7)
kit.plane((wx, D - 0.045, wz), (0.95, 0.85), sky, rot=(math.pi / 2, 0, 0))
B.ball((wx - 0.3, D - 0.05, wz + 0.12), 0.05, kit.glow("FFC27A", 14), 1, squash=(1, 0.1, 1))   # the streetlamp
B.box((wx - 0.3, D - 0.05, wz - 0.12), (0.012, 0.01, 0.5), kit.mat("090B14", 0.9))              # its pole
B.box((wx - 0.3, D - 0.052, wz + 0.12), (0.34, 0.006, 0.3), kit.glow("5A4630", 0.9))             # the glow on the haze
B.box((wx + 0.22, D - 0.05, wz + 0.2), (0.05, 0.01, 0.07), kit.glow("FFD08A", 3))                # a far lit window
B.box((wx + 0.3, D - 0.052, wz - 0.1), (0.05, 0.01, 0.07), kit.glow("FFD08A", 2))
B.box((wx + 0.1, D - 0.05, wz - 0.28), (0.8, 0.01, 0.34), kit.mat("0A0D18", 0.9))                # rooftops across the lane
# an exhaust fan above the fridge, a dishcloth on the rail, bottles, a cable run along the ceiling
B.box((1.45, D - 0.03, 2.62), (0.38, 0.05, 0.38), kit.mat("D9D6CA", 0.5))
B.cyl((1.45, D - 0.06, 2.62), 0.16, 0.04, kit.mat("1A1B1D", 0.6), 24, rot=(math.pi / 2, 0, 0))
for k in range(4):
    B.box((1.45, D - 0.075, 2.62), (0.15, 0.01, 0.045), kit.mat("A8A8A0", 0.5), rot=(0, k * math.pi / 4 + 0.3, 0))
B.box((-0.3, D - 0.075, 1.37), (0.2, 0.012, 0.34), kit.mat("B5523B", 0.95, bump=0.5, scale=150))
B.box((-0.3, D - 0.082, 1.4), (0.2, 0.004, 0.03), kit.mat("E8E1CE", 0.95))
B.box((-0.3, D - 0.082, 1.3), (0.2, 0.004, 0.03), kit.mat("E8E1CE", 0.95))
B.cyl((0.78, D - 0.7, 1.03), 0.045, 0.22, kit.mat("3F7FB0", 0.15, coat=0.6), 16)
B.cyl((0.95, D - 0.72, 1.03), 0.04, 0.22, steel, 16)
kit.tube([(-W / 2, D - 0.06, H - 0.25), (-0.8, D - 0.06, H - 0.4), (0.8, D - 0.06, H - 0.34), (W / 2, D - 0.06, H - 0.2)], 0.012, ink_m, "cable")
kit.tube([(-W / 2, D - 0.07, H - 0.32), (-0.2, D - 0.07, H - 0.5), (1.0, D - 0.07, H - 0.42), (W / 2, D - 0.07, H - 0.26)], 0.01, kit.mat("6A5B4A", 0.6), "cable2")
for dx in (-0.5, 0.5):
    B.box((wx + dx, D - 0.04, wz), (0.06, 0.08, 0.95), frame_m)
for dz in (-0.45, 0.45):
    B.box((wx, D - 0.04, wz + dz), (1.06, 0.08, 0.06), frame_m)
B.box((wx, D - 0.05, wz), (0.03, 0.05, 0.85), frame_m)
for k in range(5):
    B.box((wx - 0.36 + k * 0.18, D - 0.1, wz), (0.016, 0.016, 0.85), kit.mat("1E2024", 0.4, 0.8))   # grill bars
for dz in (-0.2, 0.2):
    B.box((wx, D - 0.1, wz + dz), (0.95, 0.016, 0.016), kit.mat("1E2024", 0.4, 0.8))
B.box((wx, D - 0.1, wz - 0.5), (1.15, 0.2, 0.05), kit.mat("A7A395", 0.8))        # sill

# wall shelf with steel dabbas, a hanging ladle rail, a blank calendar and a switchboard
sx0 = -1.45
B.box((sx0, D - 0.14, 2.05), (1.6, 0.26, 0.04), wood_m)
for k in range(5):
    B.box((sx0 - 0.7 + k * 0.35, D - 0.14, 1.92), (0.03, 0.2, 0.2), kit.mat("1D1D1F", 0.5, 0.5), rz=0)   # brackets
random.seed(41)
for k in range(7):
    r = random.uniform(0.07, 0.1); h = random.uniform(0.14, 0.24)
    B.cyl((sx0 - 0.7 + k * 0.22, D - 0.14, 2.07 + h / 2), r, h, steel if k % 3 else steel_dull, 20)
    B.cyl((sx0 - 0.7 + k * 0.22, D - 0.14, 2.07 + h + 0.01), r * 1.04, 0.02, steel_dull, 20)
B.box((sx0, D - 0.14, 2.55), (1.6, 0.26, 0.04), wood_m)
for k in range(5):
    r = 0.08
    B.cyl((sx0 - 0.6 + k * 0.28, D - 0.14, 2.63), r, 0.16, kit.mat(random.choice(["B5523B", "2E6A8E", "C9C2AC", "7A8F5A"]), 0.45), 16)
rail_z = 1.5
B.box((-0.65, D - 0.07, rail_z), (1.4, 0.015, 0.015), steel)
for k in range(5):
    lx = -1.2 + k * 0.2
    B.cyl((lx, D - 0.07, rail_z - 0.15), 0.008, 0.3, steel, 8)
    B.ball((lx, D - 0.07, rail_z - 0.32), 0.04, steel, 1, squash=(1, 0.5, 1.2))
B.box((-0.05, D - 0.05, 2.0), (0.26, 0.015, 0.36), kit.mat("F5F1E6", 0.8))      # blank calendar
B.box((-0.05, D - 0.058, 2.15), (0.26, 0.015, 0.07), kit.mat("A8392E", 0.7))
B.box((-0.05, D - 0.058, 2.45), (0.012, 0.02, 0.1), kit.mat("111111", 0.5))
B.box((-0.05, D - 0.05, 1.45), (0.15, 0.03, 0.24), kit.mat("E8E4D8", 0.4))      # switchboard
B.box((-0.05, D - 0.07, 1.5), (0.04, 0.02, 0.06), kit.mat("2A2A2A", 0.4))
B.box((-0.05, D - 0.07, 1.4), (0.04, 0.02, 0.06), kit.mat("2A2A2A", 0.4))
kit.tube([(-0.05, D - 0.07, 1.57), (-0.12, D - 0.07, 1.72), (-0.04, D - 0.07, 1.9)], 0.01, ink_m, "wire")
# a tube light on the ceiling (the practical), a ceiling fan
B.box((-0.6, 2.0, H - 0.03), (1.25, 0.08, 0.05), kit.glow("EAF6EC", 4))
B.box((-0.6, 2.0, H - 0.015), (1.3, 0.12, 0.03), kit.mat("D8D8D0", 0.5))
real.ceiling_fan((0.9, 1.6, H), FRAMES, rpm=0.9)

# gas stove with a pressure cooker and a kadhai on the platform
sx = -1.55
B.box((sx, D - 0.38, 0.945), (0.74, 0.46, 0.07), kit.mat("1A1B1D", 0.25, 0.6))
for bx in (-0.17, 0.17):
    B.cyl((sx + bx, D - 0.38, 0.99), 0.09, 0.02, kit.mat("0A0A0B", 0.4, 0.5), 20)
    B.cyl((sx + bx, D - 0.38, 1.0), 0.05, 0.02, steel_dull, 16)
B.cyl((sx + 0.17, D - 0.38, 1.13), 0.14, 0.22, steel, 28)                         # pressure cooker
B.cyl((sx + 0.17, D - 0.38, 1.25), 0.15, 0.04, steel, 28)
B.cyl((sx + 0.17, D - 0.38, 1.29), 0.025, 0.04, ink_m, 10)                        # weight
B.box((sx + 0.17 + 0.2, D - 0.38, 1.16), (0.12, 0.03, 0.03), ink_m)               # handle
B.cyl((sx - 0.17, D - 0.38, 1.04), 0.16, 0.08, kit.mat("1E1F22", 0.35, 0.7), 28, r2=0.19)   # kadhai
B.box((sx + 0.02, D - 0.58, 0.935), (0.05, 0.05, 0.05), ink_m)

# counter clutter: masala dabba, tea glasses, onion basket, a plate stack, a mixer
B.cyl((-0.65, D - 0.42, 0.935), 0.11, 0.05, steel, 28)
for k in range(7):
    a = k * 2 * math.pi / 7
    B.cyl((-0.65 + math.cos(a) * 0.06, D - 0.42 + math.sin(a) * 0.06, 0.975), 0.025, 0.04,
          kit.mat(["B5523B", "9A7A3A", "7A8F5A", "A9492E", "C9C2AC", "8A3B2E", "5A4A2A"][k], 0.6), 8)
B.cyl((-0.65, D - 0.42, 0.975), 0.02, 0.04, steel_dull, 8)
for k in range(2):
    B.cyl((-0.35 + k * 0.1, D - 0.28, 0.955), 0.03, 0.09, steel, 14)               # steel tumblers
    B.cyl((-0.35 + k * 0.1, D - 0.28, 0.995), 0.027, 0.006, kit.mat("A56A38", 0.2), 14)
for k in range(6):
    B.cyl((-0.1 + (k % 2) * 0.02, D - 0.62, 0.925 + k * 0.012), 0.12, 0.012, steel, 28, r2=0.13)   # plates
for k in range(9):                                                              # onions and tomatoes
    a = k * 0.7
    B.ball((0.85 + math.cos(a) * 0.1, D - 0.45 + math.sin(a) * 0.09, 0.96 + (k // 5) * 0.06), 0.045,
           kit.mat("8E4A66" if k % 3 else "C0392B", 0.5), 1)
B.cyl((0.85, D - 0.45, 0.94), 0.17, 0.06, kit.mat("8A6A3A", 0.9, bump=0.4, scale=100), 20, r2=0.19)   # a cane basket

# ---- the laptop on the counter (the cart): it glows on the characters
lx, ly = 0.15, D - 0.5
B.box((lx, ly, 0.925), (0.36, 0.25, 0.02), kit.mat("2E3033", 0.35, 0.5))
tilt = -0.22
B.box((lx, ly + 0.11, 1.03), (0.36, 0.012, 0.23), kit.mat("26282B", 0.4, 0.5), rot=(tilt, 0, 0))
scr_cart = kit.glow("DCE8F2", 2.4)
scr_ok = kit.glow("62E0A0", 2.2)
bar = kit.mat("5C6B7A", 0.6)
bar2 = kit.mat("A84A3A", 0.6)
cart_parts, ok_parts = [], []
# screen contents are built as separate meshes so each can be shown or hidden by time
def panel(loc_off, size, m, parts):
    o = kit.cube((lx + loc_off[0], ly + 0.104 + loc_off[1], 1.03 + loc_off[2]), size, m)
    o.rotation_euler.x = tilt
    parts.append(o)
panel((0, 0, 0), (0.33, 0.004, 0.2), scr_cart, cart_parts)
for k in range(4):
    panel((-0.07, -0.003, 0.07 - k * 0.045), (0.16, 0.004, 0.012), bar, cart_parts)
    panel((0.11, -0.003, 0.07 - k * 0.045), (0.05, 0.004, 0.012), bar2 if k == 3 else bar, cart_parts)
panel((0, 0, 0), (0.33, 0.004, 0.2), scr_ok, ok_parts)
panel((0, -0.003, 0.0), (0.1, 0.004, 0.02), kit.mat("FFFFFF", 0.4), ok_parts)
panel((0.0, -0.003, 0.0), (0.02, 0.004, 0.1), kit.mat("FFFFFF", 0.4), ok_parts)
for o in cart_parts:
    kit.show_between(o, 1, F(10.4))
for o in ok_parts:
    kit.show_between(o, F(10.4))

# ---- delivery bag with snacks (arrives for the "next night" beat, then flatmate eats it all)
DX, DY = 0.05, CY + 0.25          # a low plastic stool between the two: the delivery lands on it
stool_m = kit.mat("2F5F86", 0.4, bump=0.1, scale=40)
STZ = 0.46
kit.cyl((DX, DY, STZ), 0.24, 0.04, stool_m, 24)
for a in (0.6, 2.2, 3.8, 5.4):
    kit.cyl((DX + math.cos(a) * 0.17, DY + math.sin(a) * 0.17, STZ / 2), 0.025, STZ, stool_m, 8)
bag_parts, snack_parts, wrapper_parts = [], [], []
paper = kit.mat("A07B52", 0.9, bump=0.4, scale=60)
bag_parts.append(kit.cube((DX, DY, STZ + 0.17), (0.24, 0.16, 0.3), paper, rz=0.15))
for k, (c, dx_) in enumerate((("D9644A", -0.07), ("3F7FB0", 0.0), ("7A4A2E", 0.07))):
    p = kit.cube((DX + dx_, DY - 0.01, STZ + 0.38), (0.09, 0.02, 0.2), kit.mat(c, 0.35, coat=0.3), rz=0.15)
    p.rotation_euler.y = (k - 1) * 0.18
    snack_parts.append(p)
paper_flat = kit.cube((DX, DY, STZ + 0.03), (0.2, 0.15, 0.01), paper, rz=0.15)
for k, (c, dx_, dy_) in enumerate((("D9644A", -0.1, -0.04), ("3F7FB0", 0.06, -0.08), ("7A4A2E", 0.1, 0.05))):
    w_ = kit.cube((DX + dx_, DY + dy_, STZ + 0.03), (0.09, 0.12, 0.006), kit.mat(c, 0.35, coat=0.3), rz=0.5 + k)
    wrapper_parts.append(w_)
rng = random.Random(5)
for k in range(12):
    wrapper_parts.append(kit.cube((DX + rng.uniform(-0.16, 0.16), DY + rng.uniform(-0.12, 0.1), STZ + 0.03), (0.018, 0.018, 0.012),
                                  kit.mat("D9B060", 0.7), rz=rng.random() * 3))
wrapper_parts.append(paper_flat)
for o in bag_parts + snack_parts:
    kit.show_between(o, F(11.9), F(12.5))
for o in wrapper_parts:
    kit.show_between(o, F(12.5))

# ---- foreground, for depth: a low trolley edge with steel tiffins, close to the lens (soft)
tx, ty = -0.52, 0.55
for k in range(4):                                  # a stack of steel tiffins on the floor, soft at the frame edge
    B.cyl((tx, ty, 0.06 + k * 0.1), 0.13 - k * 0.008, 0.09, steel, 24)
B.cyl((tx, ty, 0.06 + 4 * 0.1), 0.115, 0.02, steel_dull, 24)
B.cyl((tx, ty, 0.5), 0.015, 0.1, ink_m, 8)
B.box((0.1, 1.45, 0.012), (1.5, 0.9, 0.024), kit.mat("5A4636", 0.95, bump=0.8, scale=140), rz=0.08)   # a coir doormat
B.box((0.1, 1.45, 0.026), (1.34, 0.74, 0.004), kit.mat("3A2D22", 0.95), rz=0.08)

# a phone charger cable and a pair of slippers by the wall; a dish rack with steel plates beside the fridge
for k in range(2):
    B.box((1.0 + k * 0.3, 1.6, 0.03), (0.26, 0.1, 0.05), kit.mat("2E5A88" if k else "1A1A1A", 0.7), rz=0.4 - k)
B.box((-1.9, D - 0.5, 0.2), (0.3, 0.3, 0.4), kit.mat("2F4F6F", 0.9, bump=0.4, scale=90))   # a rice sack/bag on the floor edge
# ---- wear: grime on the floor, damp and rust streaks on the wall (see-through dirt layers)
def dirt_layer(name, loc, size, col, density, scale, stretch=(1, 1, 1), rot=(0, 0, 0), fade_down=False, soft=(0.45, 0.8)):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); L = nt.links.new
    tc = nt.nodes.new("ShaderNodeTexCoord"); mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = stretch
    L(tc.outputs["Object"], mp.inputs["Vector"])
    nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = scale; nz.inputs["Detail"].default_value = 7
    L(mp.outputs["Vector"], nz.inputs["Vector"])
    rr = nt.nodes.new("ShaderNodeMapRange"); rr.inputs["From Min"].default_value = soft[0]; rr.inputs["From Max"].default_value = soft[1]
    rr.inputs["To Max"].default_value = density
    L(nz.outputs["Fac"], rr.inputs["Value"])
    fac = rr.outputs["Result"]
    if fade_down:                                   # strongest at the top of the layer, fading down like a drip
        sp = nt.nodes.new("ShaderNodeSeparateXYZ"); L(tc.outputs["Object"], sp.inputs[0])
        fd = nt.nodes.new("ShaderNodeMapRange"); fd.inputs["From Min"].default_value = -0.5; fd.inputs["From Max"].default_value = 0.5
        fd.inputs["To Min"].default_value = 0.0; fd.inputs["To Max"].default_value = 1.0
        L(sp.outputs["Y"], fd.inputs["Value"])
        mu = nt.nodes.new("ShaderNodeMath"); mu.operation = "MULTIPLY"; L(fac, mu.inputs[0]); L(fd.outputs["Result"], mu.inputs[1]); fac = mu.outputs[0]
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    df = nt.nodes.new("ShaderNodeBsdfDiffuse"); df.inputs["Color"].default_value = kit.rgb(col); df.inputs["Roughness"].default_value = 0.9
    mx = nt.nodes.new("ShaderNodeMixShader"); L(fac, mx.inputs["Fac"]); L(tr.outputs[0], mx.inputs[1]); L(df.outputs[0], mx.inputs[2])
    out = nt.nodes.new("ShaderNodeOutputMaterial"); L(mx.outputs[0], out.inputs["Surface"])
    o = kit.plane(loc, size, m, rot=rot)
    o.visible_shadow = False
    return o


dirt_layer("floor_grime", (0, 1.8, 0.006), (4.0, 7.0), "14110D", 0.7, 2.2, soft=(0.5, 0.72))
dirt_layer("floor_grime2", (0, 3.2, 0.007), (4.0, 3.0), "0F0D0B", 0.9, 9.0, soft=(0.55, 0.8))
face = (math.pi / 2, 0, 0)
dirt_layer("damp_sill", (wx, D - 0.012, 1.9), (0.9, 0.65), "3A2A1C", 0.5, 7, stretch=(9, 1, 0.4), rot=face, fade_down=False, soft=(0.5, 0.72))
dirt_layer("damp_shelf", (-1.3, D - 0.012, 1.75), (1.6, 0.6), "34291C", 0.35, 6, stretch=(7, 1, 0.4), rot=face, soft=(0.5, 0.74))
dirt_layer("damp_top", (0.2, D - 0.012, 2.95), (4.0, 0.5), "2B2418", 0.4, 4, stretch=(4, 1, 0.8), rot=face, soft=(0.5, 0.72))
dirt_layer("damp_right", (1.55, D - 0.012, 2.25), (0.8, 0.9), "30281C", 0.4, 7, stretch=(8, 1, 0.4), rot=face, soft=(0.5, 0.74))
dirt_layer("cab_scuff", (ccx, D - 0.758, 0.22), (cw, 0.4), "0B0C0C", 0.45, 14, stretch=(2, 1, 4), rot=face, soft=(0.55, 0.78))
# the finished batch
real.B.flush("kitchen")

# ---------------------------------------------------------------- light
kit.night_sky(top="0E1426", mid="1C2340", horizon="3A3050", strength=0.05, light=0.03)
# the tube light: flickers on in the first half second, then steady (motivated by the tube above)
tube = kit.area("tube", (-0.6, 2.0, H - 0.2), (-0.4, 2.4, 0.8), 0, "E4F2EA", 1.2)
for f, e in ((1, 25), (5, 190), (8, 40), (11, 210), (14, 190), (F(11.8), 190), (F(12.0), 135)):
    tube.data.energy = e; tube.data.keyframe_insert("energy", frame=f)
# warm streetlamp spill from the window, a cool laptop glow, a warm key and a gentle fill
kit.area("lane", (0.45, D - 0.45, 2.0), (-0.2, CY, 0.9), 150, "FFB066", 0.6)
kit.area("laptop", (0.15, D - 0.9, 1.1), (0.1, CY, 0.8), 18, "CFE6FF", 0.5)
kit.area("key", (-1.2, -0.3, 2.3), (-0.1, CY, 0.8), 150, "FFE2BE", 0.9)
kit.area("rim", (1.2, D - 0.5, 2.7), (0.1, CY, 0.9), 110, "BFD6FF", 1.0)
kit.area("fill", (0.6, -0.6, 1.4), (0.1, CY, 0.8), 28, "D8E2FF", 4)

# ---------------------------------------------------------------- characters
BX, FX = -0.58, 0.72         # where they stand (x), a stool's width apart
buddy = Buddy(loc=(BX, CY, 0), scale=0.42, rz=0.3)
mate = Buddy(loc=(2.4, CY + 0.05, 0), scale=0.42, rz=-0.35, metal="silver", shades=True, seed=3)
mate.shades_on(F(7.1))

# Buddy: worried -> bored/annoyed at the price -> shocked at "free" -> determined -> grin -> smug -> shocked -> sad -> determined -> grin
buddy.pose(1, F(6.0), bob=0.7, lean=-0.1)
buddy.pose(F(6.0), F(8.0), bob=0.8, lean=0.15)
buddy.pose(F(8.0), F(9.5), bob=1.0, point=0.0, lean=0.2)
buddy.pose(F(9.5), F(11.9), bob=1.3, cheer=0.5)          # tapping and cheering: saved ₹49
buddy.pose(F(11.9), F(12.5), bob=0.8, hold=0.3, lean=0.1)
buddy.pose(F(12.5), F(14.1), bob=0.4, lean=-0.3)
buddy.pose(F(14.1), F(15.5), bob=0.3, lean=-0.2)
buddy.pose(F(15.5), F(17.4), bob=0.9, point=0.6, lean=0.1)
buddy.pose(F(17.4), FRAMES, bob=1.2, wave=1.0)
for t, m in ((0, "worried"), (3.3, "bored"), (4.0, "sad"), (6.0, "worried"), (6.9, "shocked"), (7.9, "determined"),
             (9.5, "grin"), (10.4, "smug"), (11.9, "happy"), (12.5, "shocked"), (13.4, "sad"), (15.5, "smug"),
             (17.4, "grin")):
    buddy.mood(m, F(t))
buddy.hop(F(10.4))
buddy.hop(F(17.4), 0.5)
buddy.finish(FRAMES)

# Flatmate: walks in at ~5.4 s, smug, shades drop on, then the happy snack scene
walk0, walk1 = F(5.4), F(6.5)
mate.pose(1, walk0, bob=0.0)
mate.pose(walk0, walk1, walk=1.0)
mate.walk_to(walk0, walk1, (FX, CY + 0.05))
mate.pose(walk1, F(9.5), bob=0.8, lean=-0.2)
mate.pose(F(9.5), F(11.9), bob=0.9, lean=-0.1)
mate.pose(F(11.9), F(12.2), bob=1.0, point=0.7)
mate.pose(F(12.2), F(14.1), bob=1.8, squash=-0.06)        # munching, round and happy
mate.hop(F(12.3), 0.3)
mate.pose(F(14.1), F(17.4), bob=0.7, lean=-0.1)
mate.pose(F(17.4), FRAMES, bob=0.9, lean=-0.1)
for t, m in ((0, "smug"), (6.5, "smug"), (7.1, "wink"), (9.5, "grin"), (11.9, "happy"), (12.2, "grin"), (14.1, "wink"),
             (15.5, "worried"), (17.4, "grin")):
    mate.mood(m, F(t))
mate.finish(FRAMES)

# ---------------------------------------------------------------- camera
rig = kit.camera(pos=(0.08, -1.5, 0.9), look=(0.05, CY, 0.9), focus=(0.1, CY, 0.7), lens=32, fstop=2.0)
rig[0].data.shift_y = 0.04
kit.move(rig, "push_in", 1, F(6.0), 0.12)
kit.move(rig, "drift", F(6.0), F(9.5), 0.3)
kit.move(rig, "push_in", F(9.5), F(13.9), 0.1)
kit.punch(rig, F(14.1), 0.7)
kit.move(rig, "drift", F(14.1) + 12, FRAMES, -0.3)

# ---------------------------------------------------------------- text (every string is in meta.json)
ov = Overlay(S)
# hook, from frame 1
ov.text("FREE DELIVERY", "line", 1, F(3.3), y=0.15)
ov.text("COST ME ₹150", "line", F(0.95), F(3.3), y=0.235, hi="₹150", pop="slam")
# the cart: ₹349 of dal and atta + the ₹49 fee
ov.text("₹349", "hero", F(3.4), F(6.15), y=0.19)
ov.text("of dal and atta", "label", F(3.55), F(6.15), y=0.3)
ov.text("+ ₹49 delivery fee", "label", F(4.0), F(6.15), y=0.375, hi="₹49")
# the flatmate's idea
ov.text("Flatmate says:", "label", F(6.2), F(9.45), y=0.15)
ov.text("Add ₹150 more!", "line", F(6.7), F(9.45), y=0.24, hi="₹150", pop="slam")
ov.text("Free above ₹499", "label", F(7.6), F(9.45), y=0.33, hi="₹499")
# the cart padded: what the ₹150 buys, then the saving
ov.text("Chips ₹70 + noodles ₹45 + choco ₹35", "small", F(9.5), F(11.9), y=0.17)
ov.text("Saved ₹49!", "hero", F(10.3), F(11.9), y=0.27, hi="₹49", pop="slam")
# time jump: the snacks are gone
ov.text("Next night...", "label", F(11.9), F(14.05), y=0.15)
ov.text("Flatmate ate every snack", "line", F(12.0), F(14.05), y=0.24, hi="every snack", pop="slam")
# the punchline and the move
ov.text("₹150 spent", "hero", F(14.1), F(17.3), y=0.17, hi="₹150", pop="slam")
ov.text("to save ₹49", "line", F(14.8), F(17.3), y=0.27, hi="₹49")
ov.text("Pay the ₹49.", "label", F(15.5), F(17.3), y=0.36, hi="₹49")
# the end
ov.text("Follow RXT", "line", F(17.3), None, y=0.15, hi="RXT", pop="slam")
ov.text("for better financial health", "label", F(17.6), None, y=0.235)
ov.text("Tag your 'add one more' friend", "label", F(17.85), None, y=0.31, hi="friend")

render.run(S, ov, render.cli())
