"""Reel: ₹9,000 for 30 days. Survive the month on a city rooftop at golden hour. Cinematic Real.

Run:  python reels_blender.py run <folder> -- --check 1,300,500,700 --out test
"""
import os, sys, math, random
SKILL = os.environ.get("STYLE_SKILL", os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, SKILL)
import bpy
from mathutils import Vector
import kit, real, render
from buddy import Buddy
from typography import Overlay, inr

FRAMES = 720                       # round(24.0 * 30)
assert round(24.0 * 30) == FRAMES

# ---- the money maths, computed (the text below must match; asserted) ----
BUDGET, DAYS = 9000, 30
PER_DAY = BUDGET // DAYS                     # one coin = one day of food and travel
assert PER_DAY * DAYS == BUDGET
REPAIR, SNEAKERS = 1500, 1500                # the screen repair, the sale sneakers
REPAIR_DAYS, SNEAKER_DAYS = REPAIR // PER_DAY, SNEAKERS // PER_DAY
assert REPAIR % PER_DAY == 0 and SNEAKERS % PER_DAY == 0
LEFT_DAY19 = DAYS - 18                       # coins on the morning of day 19 (days 1-18 spent)
AFTER_BUY = LEFT_DAY19 - SNEAKER_DAYS        # coins left after the sneakers
ZERO_DAY = 18 + AFTER_BUY + 1                # first day with nothing left
TO_GO = DAYS - ZERO_DAY + 1
assert (REPAIR_DAYS, SNEAKER_DAYS, ZERO_DAY, TO_GO) == (5, 5, 26, 5)
assert (inr(BUDGET), inr(PER_DAY), inr(REPAIR), inr(SNEAKERS), inr(0)) == ("₹9,000", "₹300", "₹1,500", "₹1,500", "₹0")

# ---- frame plan (from the voice timing) ----
F_RULE, F_D6, F_CRACK, F_REPAIR = 103, 163, 172, 208
F_WORKS, F_WAIT, F_D19, F_SNEAK = 257, 283, 317, 350
F_BUY, F_D26, F_ZERO, F_NOT, F_SALE = 406, 466, 496, 533, 544
F_Q, F_CTA = 604, 658
F_REFILL = 625

kit.reset(seed=93)
random.seed(93)
S = render.setup(frames=FRAMES)
real.look(exposure=-0.15, halation=0.3)
B = real.B


# ================================================================ WORLD: golden-hour sky
def sky(top="5A78A8", mid="F2B07E", horizon="FFD39A", strength=1.25, amb="A9BBD8", amb_str=0.3):
    w = bpy.data.worlds.new("sky"); S.world = w; w.use_nodes = True
    nt = w.node_tree; nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    tc = nt.nodes.new("ShaderNodeTexCoord"); sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Generated"], sep.inputs[0])
    ramp = nt.nodes.new("ShaderNodeValToRGB"); e = ramp.color_ramp.elements
    e[0].position, e[0].color = 0.02, kit.rgb(horizon); e[1].position, e[1].color = 0.62, kit.rgb(top)
    m = e.new(0.22); m.color = kit.rgb(mid)
    nt.links.new(sep.outputs["Z"], ramp.inputs["Fac"])
    cam_bg = nt.nodes.new("ShaderNodeBackground"); cam_bg.inputs["Strength"].default_value = strength
    nt.links.new(ramp.outputs["Color"], cam_bg.inputs["Color"])
    lit = nt.nodes.new("ShaderNodeBackground"); lit.inputs["Color"].default_value = kit.rgb(amb); lit.inputs["Strength"].default_value = amb_str
    lp = nt.nodes.new("ShaderNodeLightPath"); mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lp.outputs["Is Camera Ray"], mix.inputs["Fac"])
    nt.links.new(lit.outputs[0], mix.inputs[1]); nt.links.new(cam_bg.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs["Surface"])

sky()

# ================================================================ SET: our rooftop terrace
PY = 2.3                                    # front face of the back parapet
floor_m = real.tiles("A9876B", "9B7A60", "5E4C3E", size=0.3, rough=0.55)
kit.plane((0, -0.5, 0), (9, 7.6), floor_m)
wall = real.plaster("D7C4A6", rough=0.9, stain=1.0)
wall2 = real.plaster("CDB89A", rough=0.9, stain=1.0)
kit.cube((0, PY + 0.11, 0.5), (9, 0.22, 1.0), wall)                            # back parapet
coping = kit.mat("8E857A", 0.85, bump=0.5, scale=18)
B.box((0, PY + 0.11, 1.03), (9, 0.32, 0.07), coping)
kit.cube((3.6, 0.0, 0.25), (0.22, 4.6, 0.5), wall2)                            # low step to the next roof (lets the sun in)
for k in range(14):                                                            # damp streaks below the coping
    x = random.uniform(-3.5, 2.6)
    B.box((x, PY - 0.003, 0.75), (random.uniform(0.04, 0.12), 0.004, random.uniform(0.2, 0.45)), kit.mat("A8957A", 0.95))
B.box((0, PY - 0.02, 0.05), (9, 0.04, 0.1), kit.mat("6E6255", 0.8))           # waterproofing strip
for k in range(6):                                                             # drain spouts
    B.cyl((-3.2 + k * 1.3, PY + 0.25, 0.08), 0.04, 0.3, kit.mat("4A4A48", 0.5, 0.3), 10, rot=(math.pi / 2, 0, 0))

# the water tanks on a steel stand (back left) and their pipes
steel_dk = kit.mat("3A3C3F", 0.45, 0.7, bump=0.2, scale=30)
TKX, TKY = -2.05, 1.65
for sx in (-1, 1):
    for sy in (-1, 1):
        B.box((TKX + sx * 0.55, TKY + sy * 0.45, 0.6), (0.05, 0.05, 1.2), steel_dk)
for z in (0.35, 1.2):
    B.box((TKX, TKY - 0.45, z), (1.15, 0.05, 0.05), steel_dk); B.box((TKX, TKY + 0.45, z), (1.15, 0.05, 0.05), steel_dk)
    B.box((TKX - 0.55, TKY, z), (0.05, 0.95, 0.05), steel_dk); B.box((TKX + 0.55, TKY, z), (0.05, 0.95, 0.05), steel_dk)
tank = kit.mat("16171A", 0.55, bump=0.15, scale=6)
for dx in (-0.27, 0.3):
    B.cyl((TKX + dx, TKY, 1.72), 0.36, 1.0, tank, 32, smooth=True)
    for z in (1.4, 1.65, 1.9):
        B.cyl((TKX + dx, TKY, z), 0.365, 0.03, kit.mat("0E0F11", 0.5), 32)
    B.cyl((TKX + dx, TKY, 2.25), 0.14, 0.06, tank, 20)
pipe = kit.mat("D8D2C4", 0.5)
B.cyl((TKX + 0.6, TKY - 0.2, 0.62), 0.025, 1.25, pipe, 10)
B.cyl((TKX + 0.9, TKY - 0.2, 0.03), 0.025, 0.6, pipe, 10, rot=(0, math.pi / 2, 0))
B.cyl((TKX + 1.2, TKY - 0.2, 0.55), 0.025, 1.05, pipe, 10)

# clothes line across the terrace with clothes drying in the low sun (they sway)
pole = kit.mat("4E4F52", 0.5, 0.6)
L0, L1 = Vector((0.1, 2.08, 1.8)), Vector((2.75, 0.7, 1.75))
for p in (L0, L1):
    B.cyl((p.x, p.y, p.z / 2), 0.025, p.z, pole, 10)
kit.tube([L0, (L0 + L1) / 2 - Vector((0, 0, 0.08)), L1], 0.005, kit.mat("C9C2B0", 0.7), "line")
cloth_specs = [(0.12, 0.5, 0.75, "9A4A3A", "towel"), (0.32, 0.42, 0.62, "3E5470", "shirt"),
               (0.55, 0.8, 0.7, "6E7A4A", "dupatta"), (0.8, 0.4, 0.6, "8A3A3A", "shirt")]
clothes = []
for k, (u, w_, h_, col, kind) in enumerate(cloth_specs):
    p = L0.lerp(L1, u) - Vector((0, 0, 0.08 * 4 * u * (1 - u)))
    piv = kit.empty(p, "cloth")
    piv.rotation_euler.z = math.atan2(L1.y - L0.y, L1.x - L0.x)
    m_ = real.fabric(col)
    parts = [kit.cube((0, 0, -h_ / 2), (w_, 0.012, h_), m_)]
    nf = max(3, int(w_ / 0.09))
    for j in range(nf):                                                        # soft vertical folds
        parts.append(kit.cyl((-w_ / 2 + (j + 0.5) * w_ / nf, 0.006 * (1 if j % 2 else -1), -h_ / 2 - 0.01),
                             0.014, h_ * random.uniform(0.85, 0.98), m_, 8, smooth=True))
    if kind == "shirt":
        for s in (-1, 1):
            parts.append(kit.cube((s * (w_ / 2 + 0.05), 0, -h_ + 0.12), (0.12, 0.012, 0.2), m_))
    for s in (-0.35, 0.35):
        parts.append(kit.cube((s * w_, 0, 0.01), (0.012, 0.025, 0.05), kit.mat(random.choice(["2F8F6A", "C24F3A", "3A6A9A"]), 0.4)))
    for o in parts:
        o.parent = piv
    ph = k * 1.3
    for f in range(1, FRAMES + 1, 8):
        kit.key(piv, "rotation_euler", f, (0.12 * math.sin(f / 30 * 1.6 + ph) + 0.05, 0, piv.rotation_euler.z))
    clothes.append(piv)
# a saree hanging close to the lens on the right: soft, out-of-focus foreground (it sways too)
fg = kit.empty((0.78, -1.25, 2.1), "fg_saree"); fg.rotation_euler.z = 0.35
for j in range(7):
    o = kit.cyl((j * 0.05 - 0.15, 0.012 * (j % 2), -0.45), 0.03, 0.9, real.fabric(("7E4A3E", "8E5A44")[j % 2]), 10, smooth=True)
    o.parent = fg
for f in range(1, FRAMES + 1, 8):
    kit.key(fg, "rotation_euler", f, (0.06 * math.sin(f / 30 * 1.3 + 0.7), 0.03 * math.sin(f / 30 * 0.9), 0.35))

# potted plants on the coping and the floor, a broom, a bucket, a folded charpai, a dish antenna
clay = kit.mat("A0522D", 0.85, bump=0.4, scale=20)
leaf = kit.mat("3F6F34", 0.55); leaf2 = kit.mat("587A2E", 0.6)
def pot(x, y, z, s=1.0, lm=leaf):
    B.cyl((x, y, z + 0.11 * s), 0.12 * s, 0.22 * s, clay, 16, r2=0.09 * s)
    B.cyl((x, y, z + 0.215 * s), 0.13 * s, 0.025 * s, clay, 16)
    for k in range(14):
        a = random.uniform(0, math.tau); r = random.uniform(0.0, 0.13) * s; h = random.uniform(0.25, 0.55) * s
        B.ball((x + math.cos(a) * r, y + math.sin(a) * r, z + h), 0.045 * s, lm, 1, squash=(1.0, 0.5, 0.7))
        B.cyl((x + math.cos(a) * r * 0.5, y + math.sin(a) * r * 0.5, z + h * 0.6), 0.005, h * 0.7, leaf2, 5)
for x in (-1.0, -0.55, 0.9, 1.7, 2.3):
    pot(x, PY + 0.11, 1.065, random.uniform(0.7, 0.95), random.choice((leaf, leaf2)))
pot(2.45, 1.6, 0.0, 1.4)
pot(0.95, -1.35, 0.0, 1.9, leaf2)                                              # near the lens: soft foreground
for k in range(5):                                                             # red chillies on one plant
    B.ball((2.45 + random.uniform(-0.12, 0.12), 1.6 + random.uniform(-0.12, 0.12), random.uniform(0.45, 0.65)), 0.018, kit.mat("C2261E", 0.4), 1, squash=(0.6, 0.6, 1.6))
B.cyl((2.15, 0.6, 0.16), 0.15, 0.32, kit.mat("2F6AA0", 0.45), 24, r2=0.17)      # plastic bucket
B.cyl((2.15, 0.6, 0.325), 0.17, 0.015, kit.mat("24557F", 0.45), 24)
B.box((2.72, 0.9, 0.6), (0.04, 0.04, 1.2), kit.mat("6A4A2A", 0.7), rot=(0.25, 0, 0))   # broom against the wall
B.cyl((2.72, 0.75, 0.12), 0.07, 0.25, kit.mat("B59A5A", 0.95), 10, rot=(0.25, 0, 0))
cot = real.wood("6B4A2E", 0.6)                                                  # charpai leaning on the parapet
for sx in (-0.45, 0.45):
    B.box((1.2 + sx, PY - 0.25, 0.85), (0.06, 0.06, 1.8), cot, rot=(-0.28, 0, 0))
for k in range(16):
    B.box((1.2, PY - 0.25 - (0.12 - k * 0.012), 0.12 + k * 0.105), (0.9, 0.012, 0.025), kit.mat("C9B48A", 0.9), rot=(-0.28, 0, 0))
wire_m = kit.mat("101012", 0.5)
kit.tube([(-1.25, PY + 0.2, 1.8), (-1.6, PY + 0.1, 1.2), (-1.9, PY, 1.05)], 0.006, wire_m, "wire")

# ================================================================ THE CITY beyond: rooftops, tanks, wires
pal = ["D8C3A5", "C9A98C", "E3D5C0", "B9B3A6", "D6B4A0", "A9B8B0", "CFC0A0", "B8A28E", "E0C9B8", "9FAFB5"]
glass = kit.mat("1A1E24", 0.1)
lit_w = kit.glow("FFD49A", 2.5)
for row, (y0, zt) in enumerate(((7.0, (-3.5, 3.0)), (15.0, (-2.0, 6.0)), (26.0, (0.0, 10.0)), (40.0, (2.0, 16.0)), (58.0, (4.0, 22.0)))):
    x = -26.0 + random.uniform(0, 3)
    while x < 26:
        w = random.uniform(4.5, 9.0); d = random.uniform(5, 9); top = random.uniform(*zt)
        if abs(x + w / 2) < 3.0 and row == 0:
            top = min(top, -1.5)
        cx, cy = x + w / 2, y0 + d / 2 + random.uniform(-1, 1.5)
        col = random.choice(pal)
        B.box((cx, cy, (top - 30) / 2), (w, d, top + 30), real.plaster(col, rough=0.9, stain=0.8))
        B.box((cx, cy - d / 2 + 0.15, top + 0.5), (w, 0.2, 1.0), real.plaster(col, rough=0.9, stain=0.8))   # their parapet
        fy = cy - d / 2 - 0.03
        nx = max(2, int(w / 1.9))
        for r in range(0, 6):
            wz = top - 1.6 - r * 3.0
            if wz < -6:
                break
            for c in range(nx):
                wx = cx - w / 2 + (c + 0.5) * w / nx
                B.box((wx, fy, wz), (0.95, 0.06, 1.25), lit_w if random.random() < 0.06 else glass)
                B.box((wx, fy - 0.03, wz - 0.7), (1.1, 0.12, 0.06), kit.mat("8C857A", 0.85))      # sill
                if random.random() < 0.35:                                                       # sunshade
                    B.box((wx, fy - 0.25, wz + 0.75), (1.2, 0.5, 0.06), kit.mat("9A9288", 0.85))
        for t in range(random.randint(0, 3)):                                                    # tanks on top
            B.cyl((cx + random.uniform(-w / 3, w / 3), cy + random.uniform(-d / 4, d / 4), top + 0.55), 0.55, 1.1, tank, 16)
        if random.random() < 0.4:                                                                # stair room
            B.box((cx + random.uniform(-w / 4, w / 4), cy + d / 4, top + 1.3), (2.2, 2.4, 2.6), real.plaster(random.choice(pal), 0.9, 0.8))
        x += w + random.uniform(0.3, 2.0)
for k in range(7):                                                                               # sagging wires
    y = random.uniform(4, 20); z = random.uniform(2.0, 6.0); dy = random.uniform(-3, 3)
    kit.tube([(-24, y, z), (0, y + dy / 2, z - random.uniform(0.6, 1.4)), (24, y + dy, z + random.uniform(-0.5, 0.5))], 0.015, wire_m, "wire")

# ================================================================ THE TABLE, THE 30 COINS, THE PHONE
TX, TY, TZ = 0.25, 0.1, 0.6                         # wooden table (top surface at TZ)
tw = real.wood("6A4A30", 0.55)
B.box((TX, TY, TZ - 0.02), (1.05, 0.88, 0.04), tw, bev=0.01)
for sx in (-1, 1):
    for sy in (-1, 1):
        B.box((TX + sx * 0.47, TY + sy * 0.39, (TZ - 0.04) / 2), (0.05, 0.05, TZ - 0.04), tw)
B.box((TX, TY - 0.39, TZ - 0.09), (0.95, 0.02, 0.08), real.wood("5A3C24", 0.6))
B.box((TX, TY, 0.12), (0.95, 0.8, 0.02), real.wood("5A3C24", 0.6))            # lower shelf
for k in range(3):                                                             # old newspapers on the shelf
    B.box((TX - 0.2 + k * 0.03, TY + 0.05, 0.14 + k * 0.012), (0.4, 0.3, 0.012), kit.mat(random.choice(["A9A190", "9E9584"]), 0.9), rz=0.1 * k)
# the slate with a chalk grid (5 columns x 6 rows, one cell per day), tilted up toward the viewer
CELL, TILT = 0.112, 0.42
GC = Vector((TX + 0.15, TY + 0.06, TZ + 0.13))       # slate centre
slate_piv = kit.empty(GC, "slate"); slate_piv.rotation_euler.x = TILT
SM = slate_piv.matrix_world.copy()
bpy.context.view_layer.update(); SM = slate_piv.matrix_world.copy()
slate = kit.mat("1E2622", 0.8, bump=0.15, scale=40)
chalk = kit.mat("CFCBBE", 0.95)
sl_parts = [kit.cube((0, 0, 0), (5 * CELL + 0.08, 6 * CELL + 0.08, 0.014), slate),
            kit.cube((0, 0, -0.004), (5 * CELL + 0.13, 6 * CELL + 0.13, 0.012), real.wood("8A6A44", 0.6), bev=0.004)]
for c in range(6):
    sl_parts.append(kit.cube((-2.5 * CELL + c * CELL, 0, 0.0075), (0.006, 6 * CELL, 0.002), chalk))
for r in range(7):
    sl_parts.append(kit.cube((0, -3 * CELL + r * CELL, 0.0075), (5 * CELL, 0.006, 0.002), chalk))
for o in sl_parts:
    o.parent = slate_piv
legh = (6 * CELL + 0.13) / 2 * math.sin(TILT) + 0.13
B.box((GC.x, GC.y + (6 * CELL + 0.1) / 2 * math.cos(TILT), TZ + legh / 2), (5 * CELL, 0.04, legh), real.wood("3A2818", 0.6))   # the block it leans on
CZ = 0.0075 + 0.006
def cell(i):
    """Local position on the slate. Row 0 at the top (days 1-5), row 5 (days 26-30) at the bottom."""
    r, c = divmod(i, 5)
    return Vector((-2 * CELL + c * CELL, 2.5 * CELL - r * CELL, CZ))
# props on the table: a steel tumbler of chai, a folded newspaper (blank)
steel = kit.mat("C9CDD2", 0.18, 1.0)
B.cyl((TX - 0.36, TY + 0.3, TZ + 0.055), 0.035, 0.11, steel, 16)
B.cyl((TX - 0.36, TY + 0.3, TZ + 0.106), 0.032, 0.005, kit.mat("B07A44", 0.2), 16)

# the phone, propped up facing the camera, with a screen we can crack and light up
PX, PY_, PZ = TX - 0.36, TY + 0.02, TZ
screen_m = bpy.data.materials.new("screen"); screen_m.use_nodes = True
snt = screen_m.node_tree; snt.nodes.clear()
s_em = snt.nodes.new("ShaderNodeEmission"); s_em.inputs["Strength"].default_value = 2.0
s_col = snt.nodes.new("ShaderNodeMix"); s_col.data_type = "RGBA"
s_col.inputs["A"].default_value = kit.rgb("A9C8FF"); s_col.inputs["B"].default_value = kit.rgb("FF7A3A")
snt.links.new(s_col.outputs["Result"], s_em.inputs["Color"])
s_dark = snt.nodes.new("ShaderNodeBsdfPrincipled"); s_dark.inputs["Base Color"].default_value = kit.rgb("050608"); s_dark.inputs["Roughness"].default_value = 0.06
s_mx = snt.nodes.new("ShaderNodeMixShader"); s_out = snt.nodes.new("ShaderNodeOutputMaterial")
snt.links.new(s_dark.outputs[0], s_mx.inputs[1]); snt.links.new(s_em.outputs[0], s_mx.inputs[2]); snt.links.new(s_mx.outputs[0], s_out.inputs["Surface"])
kit.no_light_sampling(screen_m)
PW, PH = 0.095, 0.19
ph_parts = [kit.cube((0, 0, 0), (PW, 0.011, PH), kit.mat("1B1C20", 0.35, 0.5), bev=0.006),
            kit.cube((0, -0.0062, 0), (PW - 0.01, 0.001, PH - 0.016), screen_m)]
crack_m = kit.mat("E8EEF6", 0.3, emit=1.2, sample=False)
cracks = []
cx0, cz0 = 0.022, 0.045                               # impact point on the screen
for k in range(9):
    a = k * math.tau / 9 + random.uniform(-0.25, 0.25); ln = random.uniform(0.035, 0.09)
    o = kit.cube((cx0 + math.cos(a) * ln / 2, -0.0075, cz0 + math.sin(a) * ln / 2), (ln, 0.0008, 0.0018), crack_m)
    o.rotation_euler.y = -a
    cracks.append(o)
for k in range(5):                                    # a ring of short cross cracks
    a = k * math.tau / 5 + 0.3
    o = kit.cube((cx0 + math.cos(a) * 0.03, -0.0075, cz0 + math.sin(a) * 0.03), (0.028, 0.0008, 0.0015), crack_m)
    o.rotation_euler.y = -a - math.pi / 2
    cracks.append(o)
for o in cracks:
    kit.show_between(o, F_CRACK)
phone = kit.group(ph_parts + cracks, loc=(PX, PY_, PZ + 0.09), name="phone")
phone.rotation_euler = (-0.35, 0, -0.22)
B.box((PX + 0.01, PY_ + 0.09, PZ + 0.04), (0.06, 0.08, 0.08), real.wood("3A2818", 0.6), rz=-0.2)   # a small wooden block it leans on
phone_light = bpy.data.lights.new("phone_light", "POINT"); phone_light.shadow_soft_size = 0.04
pl_o = bpy.data.objects.new("phone_light", phone_light); S.collection.objects.link(pl_o)
pl_o.location = (PX + 0.02, PY_ - 0.12, PZ + 0.12)

# the shoe box (plain, no logo) that arrives when he taps Buy
box_m = kit.mat("A47A52", 0.75, bump=0.2, scale=25)
BXX, BXY = TX - 0.42, TY + 0.3                      # it lands on the back-left corner of the table, behind the phone
sb = kit.group([kit.cube((0, 0, 0.055), (0.3, 0.18, 0.11), box_m, bev=0.004),
                kit.cube((0, 0.115, 0.17), (0.31, 0.19, 0.025), kit.mat("8E6844", 0.75), bev=0.004)],
               loc=(BXX, BXY, TZ), rz=-0.25, name="shoebox")
B.flush("roof")
sb.children[1].rotation_euler.x = 1.0
kit.show_between(sb, F_BUY + 4)
for f, dz in ((F_BUY + 4, 0.7), (F_BUY + 8, 0.25), (F_BUY + 11, 0.0), (F_BUY + 14, 0.04), (F_BUY + 17, 0.0)):
    kit.key(sb, "location", f, (BXX, BXY, TZ + dz))

# ---- the 30 coins: one per day, sitting in the chalk cells of the slate ----
CR = 0.042
coins = []
for i in range(DAYS):
    c = kit.coin(cell(i) + Vector((0, 0, CR * 0.11)), CR, (0, 0, random.uniform(0, 6)))
    c.parent = slate_piv
    coins.append(c)

def vis(o, marks):
    """marks: [(frame, hidden)] keyed on the object and its children."""
    for ch in o.children:
        vis(ch, marks)
    for f, h in marks:
        for p in ("hide_render", "hide_viewport"):
            setattr(o, p, h); o.keyframe_insert(p, frame=f)

def spend(c, f):
    """A day is spent: the coin lifts a little and shrinks away."""
    base = c.location.copy()
    kit.key(c, "location", f - 1, base); kit.key(c, "scale", f - 1, (1, 1, 1))
    kit.key(c, "location", f + 3, base + Vector((0, 0, 0.07))); kit.key(c, "scale", f + 3, (1.15, 1.15, 1.15))
    kit.key(c, "location", f + 7, base + Vector((0, 0, 0.1))); kit.key(c, "scale", f + 7, (0.05, 0.05, 0.05))
    return f + 8

def to_box(c, f):
    """Paid for the sneakers: the coin arcs into the shoe box."""
    a = c.location.copy(); b = SM.inverted() @ Vector((BXX, BXY, TZ + 0.1))
    kit.key(c, "location", f - 1, a); kit.key(c, "rotation_euler", f - 1, c.rotation_euler.copy())
    for k in range(1, 11):
        u = k / 10
        kit.key(c, "location", f + k, a.lerp(b, u) + Vector((0, 0, 0.35 * math.sin(u * math.pi))))
    kit.key(c, "rotation_euler", f + 10, (4.0, 1.0, 0))
    return f + 11

def refill(c, f, base):
    """Next month: the coin drops back into its cell (the loop to frame 1)."""
    kit.key(c, "scale", f, (1, 1, 1)); kit.key(c, "rotation_euler", f, (0, 0, c.rotation_euler.z))
    kit.key(c, "location", f, base + Vector((0, 0, 0.5)))
    kit.key(c, "location", f + 5, base + Vector((0, 0, 0.0)))
    kit.key(c, "location", f + 7, base + Vector((0, 0, 0.02)))
    kit.key(c, "location", f + 9, base)

bases = [c.location.copy() for c in coins]
gone = {}
for i in range(0, 5):                                # days 1-5, spent before day 6
    gone[i] = spend(coins[i], F_D6 + 2 + i * 3)
for k, i in enumerate(range(5, 18)):                 # days 6-18, spent before day 19
    gone[i] = spend(coins[i], F_D19 + 2 + k * 2)
for k, i in enumerate(range(25, 30)):                # days 26-30 go into the shoe box
    gone[i] = to_box(coins[i], F_BUY + 16 + k * 4)
for k, i in enumerate(range(18, 25)):                # days 19-25, spent before day 26
    gone[i] = spend(coins[i], F_D26 + 2 + k * 3)
order = list(range(DAYS))
for k, i in enumerate(order):                        # next month: all 30 drop back in
    f = F_REFILL + 20 + k * 1.5
    refill(coins[i], round(f), bases[i])
    vis(coins[i], [(1, False), (gone[i], True), (round(f), False)])

# ================================================================ LIGHTS (motivated: the low sun, sky bounce)
S.cycles.samples = 10
S.cycles.max_bounces = 4; S.cycles.diffuse_bounces = 2; S.cycles.glossy_bounces = 2
sun_d = bpy.data.lights.new("sun", "SUN"); sun_d.color = kit.rgb("FFB574")[:3]; sun_d.angle = math.radians(1.5)
sun = bpy.data.objects.new("sun", sun_d); S.collection.objects.link(sun)
sun.location = (16, 6, 5.6); kit.aim(sun, (0, 0, 0))
# the sun comes out from behind a cloud in the first half second
for f, e in ((1, 3.0), (4, 3.4), (10, 5.5), (16, 6.0)):
    sun_d.energy = e; sun_d.keyframe_insert("energy", frame=f)
BX, BY, BS = -0.3, 0.9, 0.5                      # the buddy stands behind the table, left, on a stool
HERO = Vector((BX, BY, 0.42 + 1.5 * BS))
key_l = kit.area("key", HERO + Vector((-1.4, -1.9, 1.3)), HERO, 75, "FFD9B0", 1.4)      # sun bouncing off the sunlit wall behind camera
fill_l = kit.area("fill", HERO + Vector((1.6, -3.0, 0.4)), HERO, 30, "BFD2F0", 3.0)     # sky fill
table_l = kit.area("tablekey", (TX + 0.3, TY - 1.2, 1.6), GC, 35, "FFE2C0", 1.0)

# a glint sweeps across the coins as the sun comes out (the second hit of the hook)
gl_d = bpy.data.lights.new("glint", "POINT"); gl_d.color = kit.rgb("FFE2A0")[:3]; gl_d.shadow_soft_size = 0.02
gl = bpy.data.objects.new("glint", gl_d); S.collection.objects.link(gl)
for f, x, e in ((14, -0.3, 0), (18, -0.2, 25), (26, 0.0, 40), (34, 0.2, 25), (38, 0.3, 0)):
    gl.location = (GC.x + x, GC.y - 0.2, GC.z + 0.18); gl.keyframe_insert("location", frame=f)
    gl_d.energy = e; gl_d.keyframe_insert("energy", frame=f)

# phone light: cool when idle, flashes on the crack, pulses orange for the sale
pts = [(1, 0.4), (F_CRACK - 1, 0.4), (F_CRACK, 3.0), (F_CRACK + 3, 0.3), (F_CRACK + 5, 1.2), (F_CRACK + 8, 0.4)]
mix_pts = [(1, 0.0), (F_D19, 0.0)]
for k in range(5):
    f = F_D19 + 8 + k * 16
    pts += [(f, 0.4), (f + 3, 2.2), (f + 10, 0.7)]
    mix_pts += [(f, 1.0)]
pts += [(F_BUY, 0.7), (F_BUY + 2, 3.0), (F_BUY + 8, 0.4)]
mix_pts += [(F_BUY + 8, 1.0), (F_BUY + 14, 0.0)]
for f, v in pts:
    s_em.inputs["Strength"].default_value = v * 2.4; s_em.inputs["Strength"].keyframe_insert("default_value", frame=f)
    phone_light.energy = v * 1.5; phone_light.keyframe_insert("energy", frame=f)
for f, v in mix_pts:
    s_col.inputs["Factor"].default_value = v; s_col.inputs["Factor"].keyframe_insert("default_value", frame=f)
s_mx.inputs["Fac"].default_value = 1.0

# ================================================================ CHARACTER
# he stands on a plastic stool behind the table, so his face is clear above the slate
STOOL = 0.42
stm = kit.mat("2F6E8E", 0.4, coat=0.2)
B.cyl((BX, BY, STOOL - 0.02), 0.2, 0.04, stm, 24)
for a in range(4):
    B.box((BX + 0.15 * math.cos(a * math.pi / 2 + 0.6), BY + 0.15 * math.sin(a * math.pi / 2 + 0.6), STOOL / 2), (0.04, 0.04, STOOL), stm,
          rot=(0.08 * math.sin(a * math.pi / 2 + 0.6), -0.08 * math.cos(a * math.pi / 2 + 0.6), 0))
B.flush("stool")
b = Buddy(loc=(BX, BY, STOOL), scale=BS, rz=0.12, seed=5)
b.pose(1, 60, bob=0.4, lean=0.15)                                   # eyeing the coins
b.pose(60, F_RULE, bob=0.6, lean=-0.1)                              # can I make it?
b.pose(F_RULE, F_D6, bob=0.5, point=1.0, hold=0.4, lean=0.25)       # one coin, one day
b.pose(F_D6, F_CRACK, bob=0.4, lean=0.1)
b.pose(F_CRACK, F_WORKS, bob=0.9, lean=-0.3)                        # crack!
b.pose(F_WORKS, F_D19, bob=0.5, wave=0.4, lean=0.1)                 # it still works, relax
b.pose(F_D19, F_BUY - 12, bob=0.7, lean=0.3)                        # the sale pulls him in
b.pose(F_BUY - 12, F_D26, bob=0.5, point=1.0, hold=0.8, lean=0.35)  # tap Buy
b.pose(F_D26, F_Q, bob=0.3, lean=-0.2)                              # coins run out
b.pose(F_Q, F_REFILL + 20, bob=0.6, wave=0.6)                       # how many days would you last?
b.pose(F_REFILL + 20, 680, bob=0.8, cheer=0.7)                      # next month: the coins are back
b.pose(680, FRAMES, bob=0.4, lean=0.15)                             # back to the frame-1 pose (loop)
b.hop(F_CRACK + 1, 0.12)
b.hop(F_BUY + 1, 0.08)
for f, m in ((1, "determined"), (55, "worried"), (F_RULE, "happy"), (F_D6, "bored"), (F_CRACK, "shocked"),
             (F_REPAIR, "worried"), (F_WORKS, "smug"), (F_WAIT, "wink"), (F_D19, "bored"), (F_D19 + 20, "shocked"),
             (F_SNEAK, "grin"), (F_BUY + 20, "happy"), (F_D26, "worried"), (F_ZERO, "sad"), (F_NOT, "sad"),
             (F_Q, "wink"), (F_REFILL + 25, "grin"), (690, "determined")):
    b.mood(m, f)
b.finish(FRAMES)

# ================================================================ CAMERA (one shot; ends on its frame-1 pose)
POS, LOOK, FOC = (0.35, -2.3, 1.25), (0.06, 1.0, 1.1), (BX + 0.1, BY - 0.35, 1.1)
rig = kit.camera(pos=POS, look=LOOK, focus=FOC, lens=32, fstop=1.6)
S.render.use_motion_blur = False
cam = rig[0]
kit.move(rig, "push_in", 1, F_D6, 0.08)
kit.move(rig, "drift", F_D6, F_D19, 0.06)
kit.move(rig, "push_in", F_D19, F_BUY, 0.06)
kit.move(rig, "hold", F_BUY, F_ZERO - 1)
kit.punch(rig, F_ZERO, 0.35)
kit.move(rig, "pull_back", F_ZERO + 10, F_Q, 0.12)
bpy.context.scene.frame_set(F_Q)
for o, v in ((rig[0], POS), (rig[1], LOOK)):
    a = o.location.copy()
    for i in range(0, 31):
        u = kit.ease(i / 30)
        kit.key(o, "location", round(F_Q + 10 + (FRAMES - 8 - F_Q - 10) * i / 30), a.lerp(Vector(v), u))
bpy.context.scene.frame_set(1)

# ================================================================ TEXT (strings are literal and listed in meta.json)
ov = Overlay(S)
ov.text("₹9,000 for 30 days.", "line", 1, F_D6, y=0.14, hi="₹9,000")
ov.text("Can I make it?", "line", 61, F_D6, y=0.225, pop="slam")
ov.text("1 coin = ₹300 =", "label", F_RULE, F_D6, y=0.315, hi="₹300")
ov.text("1 day of food and travel", "label", F_RULE + 4, F_D6, y=0.37)
ov.text("Day 6: my screen cracks.", "line", F_D6, F_WORKS, y=0.14, hi="cracks.")
ov.text("Repair: ₹1,500 = 5 days", "line", F_REPAIR, F_WAIT, y=0.225, hi="5 days", pop="slam")
ov.text("It still works.", "line", F_WORKS, F_D19, y=0.14)
ov.text("It can wait till payday.", "line", F_WAIT, F_SNEAK, y=0.225, hi="payday.", pop="slam")
ov.text("Day 19: a sale on that phone.", "label", F_D19, F_BUY, y=0.135, hi="sale")
ov.text("Sneakers: ₹1,500 = 5 days", "line", F_SNEAK, F_D26, y=0.215, hi="5 days", pop="slam")
ov.text("I tap Buy.", "line", F_BUY, F_D26, y=0.30, pop="slam")
ov.text("Day 26, 5 days to go:", "label", F_D26, F_Q, y=0.135)
ov.text("₹0 left", "hero", F_ZERO, F_Q, y=0.225, hi="₹0", pop="slam")
ov.text("Not the crack.", "line", F_NOT, F_Q, y=0.335)
ov.text("The sale.", "line", F_SALE, F_Q, y=0.415, hi="sale.", pop="slam")
ov.text("How many days", "line", F_Q, None, y=0.14)
ov.text("would you last?", "line", F_Q + 5, None, y=0.225, hi="last?", pop="slam")
ov.text("Follow RXT for", "label", F_CTA, None, y=0.34)
ov.text("healthier money", "label", F_CTA, None, y=0.395)

render.run(S, ov, render.cli())
