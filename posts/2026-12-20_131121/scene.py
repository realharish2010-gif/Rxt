"""RXT Reel (Plot twist, Cinematic Real): "Never missed a card bill. Not once."
Buddy pays only the ₹1,000 minimum due on ₹20,000 of Diwali shopping for a year, walks into the
bank to clear the 'last ₹8,000' and still owes ₹14,323.

Three places: the bank (present, morning), the Diwali bazaar (the rewind, night) and the office
(the monthly payments, golden hour). Run through the pipeline:
    python reels_blender.py run <folder> -- --check 1,200,380,720 --out test
    python reels_blender.py run <folder> -- --start 1 --end 40 --out frames
Everything is keyframed from a fixed seed, so any frame renders the same on any machine.
"""
import os, sys, math, random
SKILL = os.environ.get("STYLE_SKILL", os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, SKILL)
import bpy
from mathutils import Vector
import kit, real, render, film, dress
from buddy import Buddy
from typography import Overlay, inr

DUR = 24.0
FRAMES = round(DUR * 30)            # 720
F = film.Director.frame             # seconds -> 1-based frame

# ---------------------------------------------------------------- the money maths (computed, never typed)
SPENT, MIN_DUE, MONTHS, RATE = 20000, 1000, 12, 0.03     # ₹20,000 of Diwali shopping, ₹1,000 a month, assumed 3% a month
bal = SPENT
for _ in range(MONTHS):                                   # each month: 3% interest on the balance, then the ₹1,000 payment
    bal = bal * (1 + RATE) - MIN_DUE
PAID = MIN_DUE * MONTHS
OWES = round(bal)
INTEREST = OWES - SPENT + PAID
assert inr(SPENT) == "₹20,000" and inr(MIN_DUE) == "₹1,000"
assert inr(PAID) == "₹12,000" and inr(SPENT - PAID) == "₹8,000"
assert inr(OWES) == "₹14,323", inr(OWES)
assert inr(INTEREST) == "₹6,323", inr(INTEREST)
N_COINS = MONTHS                                          # one coin per ₹1,000 payment
N_GONE = round(N_COINS * INTEREST / PAID)                 # the share of them that was interest
assert N_GONE == 6

kit.reset(seed=1220)
S = render.setup(frames=FRAMES)
S.render.use_motion_blur = False      # keeps frames inside the time budget (same for the whole Reel)
real.look(exposure=-0.2)
S.cycles.samples = 7                     # time budget (whole Reel, ~30 s a frame on 4 cores): the grain hides the difference
S.cycles.denoising_prefilter = "FAST"
S.cycles.denoising_quality = "BALANCED"
B = real.B
D = film.Director(S, FRAMES)

SC = 0.72                             # the buddy stands ~1.8 m tall: his face clears a bank counter


def hero(loc, rz=0.0):
    """The same coin buddy in every place: same scale, same seed."""
    return Buddy(loc=loc, scale=SC, rz=rz, seed=3)


def sun(name, direction, energy, col, angle=0.6):
    o = kit._light("SUN", name, energy, kit.rgb(col)[:3])
    o.data.angle = math.radians(angle)
    o.rotation_euler = Vector(direction).to_track_quat("-Z", "Y").to_euler()
    return o


def point(name, loc, energy, col, soft=0.1):
    o = kit._light("POINT", name, energy, kit.rgb(col)[:3])
    o.data.shadow_soft_size = soft
    o.location = loc
    return o


def step_rz(obj, pairs):
    """Turn an object on cuts (constant keys, so it never visibly spins)."""
    for f, v in pairs:
        obj.rotation_euler.z = v
        obj.keyframe_insert("rotation_euler", index=2, frame=f)
    for fc in film._fcurves(obj.animation_data.action):
        if fc.data_path == "rotation_euler":
            for kp in fc.keyframe_points:
                kp.interpolation = "CONSTANT"


def glass_mat(name="counter_glass"):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; nt.nodes.clear(); L = nt.links.new
    tr = nt.nodes.new("ShaderNodeBsdfTransparent"); tr.inputs[0].default_value = (0.93, 0.97, 0.96, 1)
    gl = nt.nodes.new("ShaderNodeBsdfGlossy"); gl.inputs["Roughness"].default_value = 0.04
    fr = nt.nodes.new("ShaderNodeLayerWeight"); fr.inputs["Blend"].default_value = 0.12
    mx = nt.nodes.new("ShaderNodeMixShader")
    L(fr.outputs["Fresnel"], mx.inputs["Fac"]); L(tr.outputs[0], mx.inputs[1]); L(gl.outputs[0], mx.inputs[2])
    out = nt.nodes.new("ShaderNodeOutputMaterial"); L(mx.outputs[0], out.inputs["Surface"])
    return m


# ---------------------------------------------------------------- shared materials
steel = kit.mat("B9BEC4", 0.25, 1.0, bump=0.05, scale=80)
steel_dull = kit.mat("8E949A", 0.4, 1.0, bump=0.1, scale=60)
ink = kit.mat("16171A", 0.5)
paper = kit.mat("EEEAE0", 0.85)
paper_grey = kit.mat("9A9890", 0.8)
alu = kit.mat("A9AEB3", 0.35, 0.9)
black_plastic = kit.mat("1C1D20", 0.4)


# =====================================================================================
# PLACE 1: THE BANK (present day, a weekday morning: the brag, the twist, the loop)
# =====================================================================================
BX, BY = -0.3, 1.45                  # where Buddy stands at the counter
CY = 2.3                             # the counter's glass line
with D.place("bank", exposure=-0.72, bounds=((-3.6, -3.4, 0.05), (3.6, 5.2, 3.15))):
    kit.night_sky(top="7FA7D6", mid="BFD3E6", horizon="E8E4DA", strength=0.6, light=0.22)
    W, H, BKY = 7.4, 3.3, 5.3
    wall_m = real.plaster("DCD8CB", stain=0.45)
    dado = real.plaster("7E9C93", rough=0.6, stain=0.5)
    kit.plane((0, 1.0, 0), (W, 9.0), real.tiles("D6D0C2", "CBC4B4", "958D7E", size=0.6, rough=0.16))
    ceil = kit.plane((0, 1.0, H), (W, 9.0), real.plaster("EEEBE2"), rot=(math.pi, 0, 0)); ceil.visible_shadow = False
    kit.cube((0, BKY, H / 2), (W, 0.2, H), wall_m)                               # back wall
    kit.cube((-W / 2 - 0.1, 1.0, H / 2), (0.2, 9.0, H), wall_m)                   # left wall
    # right wall with a barred window (y 0.2..1.8, z 1.0..2.4): built round the opening
    RX = W / 2 + 0.1
    kit.cube((RX, -2.15, H / 2), (0.2, 4.7, H), wall_m)
    kit.cube((RX, 3.65, H / 2), (0.2, 3.7, H), wall_m)
    kit.cube((RX, 1.0, 0.5), (0.2, 1.6, 1.0), wall_m)
    kit.cube((RX, 1.0, 2.85), (0.2, 1.6, 0.9), wall_m)
    for z in (0.98, 2.42):
        B.box((W / 2 - 0.02, 1.0, z), (0.12, 1.7, 0.05), kit.mat("E9E6DE", 0.5))
    for k in range(7):
        B.box((W / 2 - 0.04, 0.25 + k * 0.25, 1.7), (0.02, 0.02, 1.42), kit.mat("3C4046", 0.4, 0.7))
    kit.plane((W / 2 + 3.0, 1.0, 1.8), (6, 6), kit.glow("EAF2F8", 2.2), rot=(0, math.pi / 2, 0))   # bright day outside
    # dado band and skirting round the hall
    B.box((0, BKY - 0.11, 0.55), (W, 0.02, 1.1), dado)
    B.box((-W / 2 + 0.01, 1.0, 0.55), (0.02, 9.0, 1.1), dado)
    B.box((0, BKY - 0.12, 1.11), (W, 0.03, 0.03), kit.mat("5E7A72", 0.5))
    B.box((-W / 2 + 0.02, 1.0, 1.11), (0.03, 9.0, 0.03), kit.mat("5E7A72", 0.5))

    # ---- the counter: a wood-veneer base, a granite top, a glass partition with a speak-hole and a slot
    veneer = real.wood("7A5234", 0.5)
    granite = kit.mat("4A4744", 0.22, bump=0.12, scale=70)
    X0, X1 = -W / 2, 2.4
    cw, cx = X1 - X0, (X0 + X1) / 2
    kit.cube((cx, CY, 0.45), (cw, 0.62, 0.9), veneer)
    kit.cube((cx, CY, 0.92), (cw + 0.04, 0.78, 0.04), granite)
    for k in range(8):                                                           # veneer panel joints and a kick plate
        B.box((X0 + k * cw / 8, CY - 0.315, 0.45), (0.012, 0.01, 0.86), kit.mat("3A2616", 0.6))
    B.box((cx, CY - 0.32, 0.05), (cw, 0.03, 0.1), kit.mat("2B2B2E", 0.5))
    glass = glass_mat()
    GZ0, GZ1 = 1.0, 2.15
    for k in range(5):                                                           # glass panes between aluminium posts
        px = X0 + 0.25 + k * 1.2
        gp = kit.plane((px + 0.6, CY, (GZ0 + GZ1) / 2), (1.16, GZ1 - GZ0), glass, rot=(math.pi / 2, 0, 0))
        gp.hide_viewport = True     # see-through: it renders, but the film check's rays look through it
        B.box((px, CY, (GZ0 + GZ1) / 2 + 0.02), (0.04, 0.05, GZ1 - GZ0 + 0.04), alu)
    for hx in (-2.0, -0.02):                                                     # speak-hole grilles, by each teller's window
        B.cyl((hx, CY - 0.004, 1.5), 0.06, 0.006, kit.mat("5A5E63", 0.4, 0.8), 18, rot=(math.pi / 2, 0, 0))
        for j in range(5):
            B.box((hx, CY - 0.008, 1.46 + j * 0.02), (0.1, 0.004, 0.006), kit.mat("2B2D30", 0.4, 0.8))
    B.box((X0 + 0.25 + 5 * 1.2, CY, (GZ0 + GZ1) / 2 + 0.02), (0.04, 0.05, GZ1 - GZ0 + 0.04), alu)
    B.box((cx, CY, GZ1 + 0.03), (cw, 0.06, 0.05), alu)                            # top rail
    B.box((cx, CY, GZ0 - 0.005), (cw, 0.06, 0.012), alu)                          # bottom rail (the slot is under it)
    # counter top clutter on the customer side: a chained pen, slip tray, a bell
    B.box((-1.7, CY - 0.28, 0.955), (0.3, 0.2, 0.03), kit.mat("2F4F6F", 0.5))      # slip tray
    for k in range(6):
        B.box((-1.7, CY - 0.28, 0.975 + k * 0.004), (0.26, 0.18, 0.003), paper, rz=0.05 * k)
    B.cyl((-1.25, CY - 0.27, 0.955), 0.012, 0.15, kit.mat("1E4E8C", 0.4), 8, rot=(math.pi / 2, 0, 0.6))
    kit.tube([(-1.25, CY - 0.3, 0.95), (-1.2, CY - 0.18, 0.945), (-1.1, CY - 0.1, 0.95)], 0.003, steel, "pen_chain")
    B.cyl((1.5, CY - 0.25, 0.97), 0.05, 0.03, steel, 18)                          # counter bell
    B.ball((1.5, CY - 0.25, 0.99), 0.045, steel, 2, squash=(1, 1, 0.6))

    # ---- the teller's side: desk, monitor, cash machine, stamp pad, files, a chair
    TX, TY = 0.55, 3.05
    PZ = 0.55                                                                     # the staff side is a raised wooden platform
    kit.cube((0, 3.95, PZ / 2), (W, 2.5, PZ), real.wood("6B4A30", 0.55))
    B.box((cx, 2.85, 0.72 + PZ), (cw, 0.7, 0.04), kit.mat("C9C2B2", 0.5))         # teller desk top behind the glass
    B.box((1.15, 2.95, 0.98 + PZ), (0.48, 0.05, 0.32), black_plastic, rot=(0.12, 0, 0))   # monitor (its back to us)
    B.box((1.15, 2.97, 0.76 + PZ), (0.15, 0.12, 0.06), black_plastic)
    B.box((-1.4, 2.8, 0.8 + PZ), (0.32, 0.26, 0.14), kit.mat("D9D6CE", 0.4))      # note-counting machine (blank)
    B.box((-1.4, 2.7, 0.88 + PZ), (0.2, 0.06, 0.02), kit.mat("3F3F44", 0.4))
    for k in range(4):                                                            # stacked ledgers and files
        B.box((1.8, 2.9, 0.75 + PZ + k * 0.05), (0.34, 0.26, 0.045), kit.mat(["8E2F2F", "2F4F6F", "5A6B4A", "C9B27A"][k], 0.7), rz=0.04 * k)
    B.box((-1.6, 2.9, 0.76 + PZ), (0.12, 0.09, 0.03), kit.mat("3B5B8C", 0.6))      # stamp pad
    B.cyl((-1.45, 2.9, 0.8 + PZ), 0.025, 0.1, kit.mat("6B4226", 0.5), 10)          # a rubber stamp
    B.cyl((-2.4, 2.85, 0.83 + PZ), 0.04, 0.2, kit.mat("D9D6CE", 0.3), 12)          # a water bottle
    # ---- the back wall: file racks, a steel almirah, notices, a clock, a fan, tube lights
    dress.shelves((-2.3, BKY - 0.32, 0), "office", w=1.4, h=2.2, seed=31)
    dress.shelves((2.3, BKY - 0.32, 0), "office", w=1.4, h=2.2, seed=32)
    B.box((0.1, BKY - 0.42, 1.0), (1.0, 0.6, 2.0), kit.mat("6F7F86", 0.4, 0.6, bump=0.1, scale=30))   # steel almirah
    B.box((0.1, BKY - 0.73, 1.0), (0.01, 0.01, 1.9), kit.mat("2B2D30", 0.4))
    B.box((0.02, BKY - 0.74, 1.05), (0.03, 0.02, 0.18), steel)
    dress.wall(-3.6, 3.6, BKY - 0.11, "office", z0=1.3, z1=3.0, density=0.8, seed=33)
    B.cyl((1.2, BKY - 0.12, 2.55), 0.18, 0.04, kit.mat("F5F1E6", 0.4), 24, rot=(math.pi / 2, 0, 0))   # clock (no numbers)
    B.box((1.2, BKY - 0.15, 2.59), (0.015, 0.01, 0.12), ink)
    B.box((1.25, BKY - 0.15, 2.55), (0.1, 0.01, 0.015), ink)
    for (tx, ty) in ((-1.5, 0.2), (1.5, 0.2), (-1.5, 3.4), (1.5, 3.4)):             # tube lights (practicals)
        B.box((tx, ty, H - 0.04), (1.25, 0.07, 0.05), kit.glow("EEF7F2", 5))
        B.box((tx, ty, H - 0.015), (1.32, 0.12, 0.03), kit.mat("D8D8D0", 0.5))
    real.ceiling_fan((0.0, 0.9, H), FRAMES, rpm=0.8)
    # ---- the customer side: queue chairs along the left wall, a token stand, a dispenser, notices
    chair_m = kit.mat("2C5D8F", 0.35, bump=0.05, scale=40)
    for k in range(5):
        cy_ = -2.4 + k * 0.55
        B.box((-W / 2 + 0.45, cy_, 0.45), (0.46, 0.48, 0.05), chair_m)
        B.box((-W / 2 + 0.24, cy_, 0.75), (0.05, 0.46, 0.5), chair_m, rot=(0, -0.12, 0))
    B.box((-W / 2 + 0.45, -1.3, 0.25), (0.5, 2.7, 0.04), kit.mat("3C4046", 0.4, 0.7))   # the bench rail
    for yy in (-2.5, -0.1):
        B.box((-W / 2 + 0.45, yy, 0.13), (0.05, 0.05, 0.26), kit.mat("3C4046", 0.4, 0.7))
    B.box((-W / 2 + 0.45, -1.9, 0.51), (0.3, 0.22, 0.08), real.fabric("8E2F2F"))       # a bag left on a chair
    B.box((-W / 2 + 0.45, -0.25, 0.49), (0.3, 0.22, 0.04), paper)                     # a folded newspaper
    # token stand (blank screen glowing) near the door
    B.box((-2.3, 0.6, 0.6), (0.36, 0.3, 1.2), kit.mat("D9D6CE", 0.4))
    B.box((-2.3, 0.44, 1.05), (0.26, 0.02, 0.2), kit.glow("BFE3FF", 1.6))
    B.box((-2.3, 0.44, 0.8), (0.1, 0.02, 0.03), ink)
    # water dispenser and a dustbin by the right wall
    B.box((W / 2 - 0.35, -0.9, 0.5), (0.34, 0.34, 1.0), kit.mat("E6E1D3", 0.4))
    B.cyl((W / 2 - 0.35, -0.9, 1.22), 0.15, 0.42, kit.mat("8EC3E6", 0.15, coat=0.6), 18)
    B.cyl((W / 2 - 0.35, -0.3, 0.2), 0.14, 0.4, kit.mat("3C4046", 0.5, 0.5), 14)
    dress.wall(-2.8, 0.8, W / 2 - 0.02, "office", z0=0.9, z1=2.4, facing=-1, side=True, density=0.7, seed=34)
    dress.wall(-2.8, 1.8, -W / 2 + 0.02, "office", z0=1.1, z1=2.5, facing=1, side=True, density=0.8, seed=35)
    # the front wall (seen from behind the counter): a glass entrance door onto the bright street,
    # a brochure rack, a notice board, a CCTV dome, a wall clock
    FY = -3.55
    kit.cube((-0.6, FY, H / 2), (W - 2.0, 0.2, H), wall_m)
    kit.cube((W / 2 - 0.15, FY, H / 2), (0.3, 0.2, H), wall_m)
    kit.cube((2.6, FY, 2.75), (1.6, 0.2, 1.1), wall_m)
    B.box((0, FY + 0.11, 0.55), (W, 0.02, 1.1), dado)
    for x in (1.82, 2.6, 3.38):
        B.box((x, FY + 0.05, 1.1), (0.06, 0.1, 2.2), alu)
    B.box((2.6, FY + 0.05, 2.18), (1.62, 0.1, 0.06), alu)
    for x in (2.5, 2.7):
        B.box((x, FY + 0.12, 1.05), (0.03, 0.05, 0.5), steel)                     # door handles
    kit.plane((2.6, FY - 2.5, 1.6), (5, 4), kit.glow("F2EEE4", 3.0), rot=(math.pi / 2, 0, 0))   # the sunny street outside
    B.box((2.6, FY - 1.5, 0.6), (3.0, 0.3, 1.2), kit.mat("8A8478", 0.8))            # a low wall across the street
    B.box((-1.2, FY + 0.25, 0.75), (0.7, 0.3, 1.5), kit.mat("3C4046", 0.4, 0.6))   # brochure rack (blank leaflets)
    for k in range(3):
        for j in range(3):
            B.box((-1.42 + j * 0.22, FY + 0.42, 0.55 + k * 0.4), (0.18, 0.03, 0.26), kit.mat(["E8E2D0", "8EC3E6", "F2E28A", "D9CFC0"][(k + j) % 4], 0.7), rot=(-0.2, 0, 0))
    dress.wall(-3.4, 1.4, FY + 0.11, "office", z0=1.4, z1=2.8, facing=1, density=0.9, seed=39)
    B.ball((0.4, FY + 0.3, H - 0.12), 0.09, kit.mat("1C1D20", 0.1, coat=1.0), 2, squash=(1, 1, 0.7))   # CCTV dome
    B.cyl((-2.6, FY + 0.13, 2.4), 0.16, 0.04, kit.mat("F5F1E6", 0.4), 24, rot=(math.pi / 2, 0, 0))     # wall clock
    B.box((-2.6, FY + 0.16, 2.44), (0.012, 0.01, 0.1), ink)
    # a rope stanchion pair and a mat by the counter
    for sx in (1.1, 2.0):
        B.cyl((sx, 1.3, 0.02), 0.14, 0.04, steel, 18)
        B.cyl((sx, 1.3, 0.48), 0.025, 0.92, steel, 10)
        B.ball((sx, 1.3, 0.95), 0.04, steel, 1)
    kit.tube([(1.1, 1.3, 0.9), (1.55, 1.3, 0.72), (2.0, 1.3, 0.9)], 0.018, real.fabric("7A1F2B"), "rope")
    B.box((BX, BY + 0.2, 0.008), (1.4, 0.7, 0.016), kit.mat("4A3B30", 0.95, bump=0.6, scale=120))   # a coir mat at the counter
    dress.floor((-3.2, 3.2, -3.2, 0.6), "office", n=5, keep=[(BX, BY, 0.9), (-2.3, 0.6, 0.4), (0.0, -1.6, 1.2)], seed=36)
    # foreground: a queue-chair back near the lens (the reveal glides past it)
    dress.near((1.25, -1.0, 0), "chair", rz=0.25, seed=37)
    dress.near((-1.9, -1.3, 0), "plant", s=1.0, seed=38)
    dress.flush("bank_dressing")
    B.flush("bank")

    # ---- the coins on the counter (shot 9): his 12 monthly payments; 6 of them slide away under the glass
    coin_parts = []
    COX, COY = 0.75, CY - 0.13
    for k in range(N_COINS):                                                      # 3 rows of 4, the row by the glass first
        row, col = divmod(k, 4)
        cxk = COX - 0.16 + col * 0.105
        cyk = COY - row * 0.105
        c = kit.coin((cxk, cyk, 0.952), 0.045)
        kit.show_between(c, F(11.25), F(18.4))
        if k < N_GONE:                                                            # interest: slides under the glass to the bank
            f0 = F(15.55) + k * 3
            kit.key(c, "location", f0, (cxk, cyk, 0.952))
            kit.key(c, "location", f0 + 12, (cxk, min(cyk + 0.45, CY + 0.33), 0.952))
        coin_parts.append(c)

    # ---- light: a hard morning sun shaft through the side window, cool tubes, a key and rim on Buddy
    sun("bank_sun", (-1.0, -0.25, -0.55), 5.5, "FFE6C4", 1.0)
    for (tx, ty) in ((-1.5, 0.2), (1.5, 3.4)):
        kit.area("tube", (tx, ty, H - 0.12), (tx, ty, 0), 160, "E8F4EE", 1.2)
    kit.area("window_fill", (W / 2 - 0.3, 1.0, 1.7), (-1.0, 1.4, 1.0), 220, "DDEBFF", 1.6)
    real.lights(hero=(BX, BY, 1.2), power=0.3)
    # ---- the characters: Buddy (the hero) and a silver teller behind the glass
    bank_b = hero((BX, BY, 0), rz=0.22)
    to_teller = Vector((TX - BX, TY + 0.25 - BY)).normalized()
    T_FACE, T_BACK = 0.22, math.pi - math.asin(to_teller.x)                     # T_BACK: he faces the teller's window
    step_rz(bank_b.g, [(1, T_FACE), (F(11.25), T_BACK), (F(18.4), T_FACE)])
    bank_b.pose(1, F(2.5), bob=0.6, lean=-0.15)
    bank_b.pose(F(2.5), F(11.25), bob=0.5)
    bank_b.pose(F(11.25), F(12.35), bob=0.9, hold=0.8, lean=0.1)
    bank_b.pose(F(12.35), F(15.2), bob=0.25, lean=-0.35, squash=0.04)
    bank_b.pose(F(15.2), F(18.4), bob=0.3, lean=0.2)
    bank_b.pose(F(18.4), F(20.45), bob=0.7, point=0.7, lean=0.15)
    bank_b.pose(F(20.45), FRAMES, bob=0.8, lean=-0.15, wave=0.0)
    for t, m in ((0, "smug"), (11.25, "happy"), (12.35, "shocked"), (14.2, "worried"), (15.6, "sad"),
                 (18.4, "determined"), (20.45, "wink"), (21.4, "smug")):
        bank_b.mood(m, F(t))
    bank_b.finish(FRAMES)
    teller = Buddy(loc=(TX, TY + 0.25, PZ), metal="silver", scale=SC, rz=-0.1, seed=11)
    teller.pose(1, FRAMES, bob=0.4, lean=0.05)
    for t, m in ((0, "bored"), (11.25, "happy"), (12.35, "worried"), (18.4, "determined"), (20.45, "bored")):
        teller.mood(m, F(t))
    teller.finish(FRAMES)


# =====================================================================================
# PLACE 2: THE DIWALI BAZAAR (last Diwali, night: where the ₹20,000 went on the card)
# =====================================================================================
with D.place("bazaar", exposure=-0.35):
    kit.night_sky(top="0A0F22", mid="1C2340", horizon="5A3A3A", strength=0.6, light=0.08)
    kit.plane((0, 12, 0), (9, 44), real.concrete("5C564F", wet=0.15, scale=1.0))
    LW = 3.0                                                                     # the lane's half-width
    brick = real.brick("8A6A55", mortar="3A302A", scale=0.9, wet=0.0, side="x")
    rng = random.Random(77)
    fac_cols = ["C9A27A", "9AA88E", "B98A7A", "D6C7A8", "8FA3A8", "C7B08A"]
    for side in (-1, 1):
        y = -2.0
        while y < 30:
            w = rng.uniform(3.0, 4.6)
            h = rng.uniform(7.0, 11.0)
            fx = side * (LW + 2.2)
            kit.cube((fx, y + w / 2, h / 2), (4.4, w - 0.05, h), real.plaster(rng.choice(fac_cols), stain=0.8))
            sx = side * (LW + 0.02)
            # the shop on the ground floor: shutter box, a lit interior and a stall jutting into the lane
            B.box((sx, y + w / 2, 2.75), (0.1, w - 0.1, 0.35), kit.mat("6E6A64", 0.5, 0.5))         # rolled shutter box
            kit.plane((side * (LW + 0.9), y + w / 2, 1.3), (w - 0.4, 2.4), kit.glow("FFC98A", 0.9), rot=(math.pi / 2, 0, math.pi / 2))
            B.box((side * (LW - 0.35), y + w / 2, 0.42), (0.7, w - 0.6, 0.84), kit.mat("6B4A30", 0.6))   # stall table
            # goods on the stall: cloth bolts, steel utensils, gift boxes
            gx = y + 0.5
            while gx < y + w - 0.5:
                t = rng.random()
                if t < 0.35:
                    for k in range(rng.randint(2, 4)):
                        B.box((side * (LW - 0.35) + rng.uniform(-0.15, 0.15), gx, 0.88 + k * 0.07), (0.45, 0.28, 0.065),
                              real.fabric(rng.choice(["8E2F2F", "C0392B", "2E6DA4", "6A1B9A", "D35400", "3C8D5A", "E8E2D0"])))
                    gx += 0.34
                elif t < 0.65:
                    r = rng.uniform(0.08, 0.15)
                    for k in range(rng.randint(2, 5)):
                        B.cyl((side * (LW - 0.35), gx, 0.86 + k * 0.055), r - k * 0.008, 0.05, steel, 20, r2=r - k * 0.008 + 0.02)
                    gx += 2 * r + 0.08
                else:
                    for k in range(rng.randint(1, 3)):
                        B.box((side * (LW - 0.3), gx, 0.9 + k * 0.12), (0.3 - k * 0.05, 0.24 - k * 0.04, 0.11),
                              kit.mat(rng.choice(["C0392B", "2E6DA4", "3C8D5A", "7A3B8C"]), 0.4, coat=0.4))
                        B.box((side * (LW - 0.3), gx, 0.9 + k * 0.12), (0.31 - k * 0.05, 0.03, 0.115), kit.mat("E3B04B", 0.3, 0.6))   # ribbon
                    gx += 0.36
            # marigold garland along the shop front
            for k in range(int(w / 0.07)):
                yy = y + 0.1 + k * 0.07
                sag = 0.18 * math.sin(math.pi * ((yy - y) % 1.2) / 1.2)
                B.ball((side * (LW - 0.02), yy, 2.5 - sag), 0.045, kit.mat("F08A1C" if k % 5 else "E8C440", 0.7), 1)
            # upper floors: windows (some lit), a balcony railing, bulb strings down the facade
            for fl in (4.0, 6.8):
                if fl > h - 1:
                    continue
                for k in range(int(w / 1.6)):
                    wy = y + 0.8 + k * 1.6
                    lit = rng.random() < 0.6
                    B.box((sx, wy, fl), (0.06, 0.9, 1.2), kit.glow("FFD9A0", 2.2) if lit else kit.mat("1A1E28", 0.2))
                    B.box((sx - side * 0.02, wy, fl), (0.04, 1.0, 1.3), kit.mat("E9E6DE", 0.6))
                B.box((side * (LW - 0.35), y + w / 2, fl - 0.75), (0.7, w - 0.4, 0.08), kit.mat("8A8478", 0.8))
                B.box((side * (LW - 0.68), y + w / 2, fl - 0.3), (0.04, w - 0.4, 0.04), kit.mat("2B2B2E", 0.4, 0.7))
                for k in range(int(w / 0.15)):
                    B.box((side * (LW - 0.68), y + 0.3 + k * 0.15, fl - 0.5), (0.02, 0.02, 0.45), kit.mat("2B2B2E", 0.4, 0.7))
            for k in range(int(w / 0.12)):                                       # fairy lights hanging down the facade
                B.ball((sx - side * 0.05, y + 0.1 + k * 0.12, 3.2 + 2.2 * abs(math.sin(k * 0.7))), 0.02,
                       kit.glow(rng.choice(["FFD08A", "FFB347", "FFE3B5"]), 9), 1)
            y += w
    # strings of bulbs and paper lanterns across the lane
    for k, ly in enumerate((1.0, 4.5, 8.0, 12.0, 16.5, 21.0, 26.0)):
        dress.overhead(-LW, LW, ly, 4.0 + (k % 2) * 0.6, "bulbs", sag=0.5, seed=50 + k)
        if k < 5:
            for j in (-1, 1):
                lx = j * rng.uniform(0.6, 1.6)
                B.cyl((lx, ly, 3.35), 0.18, 0.4, kit.glow(rng.choice(["FF7A3A", "FFB347", "E8423C"]), 3.0), 14)
                B.cyl((lx, ly, 3.57), 0.12, 0.04, kit.mat("2B2B2E", 0.5), 12)
    dress.overhead(-LW, LW, 6.0, 5.6, "cables", sag=0.7, seed=61)
    dress.overhead(-LW, LW, 14.0, 5.9, "cables", sag=0.6, seed=62)
    # rangoli and diyas at a shop step (left side, near Buddy)
    RX0, RY0 = -1.6, 3.8
    for k, (r, c) in enumerate(((0.55, "C0392B"), (0.45, "F08A1C"), (0.34, "E8C440"), (0.24, "2E6DA4"), (0.12, "E8E2D0"))):
        B.cyl((RX0, RY0, 0.004 + k * 0.001), r, 0.004, kit.mat(c, 0.9), 32)
    for k in range(8):
        a = k * math.pi / 4
        B.ball((RX0 + 0.62 * math.cos(a), RY0 + 0.62 * math.sin(a), 0.03), 0.05, kit.mat("8A4A2A", 0.8), 1, squash=(1, 1, 0.5))
        B.ball((RX0 + 0.62 * math.cos(a), RY0 + 0.62 * math.sin(a), 0.075), 0.014, kit.glow("FFB347", 30), 1, squash=(0.7, 0.7, 1.6))
    # shoppers' things in the lane: a parked scooter shape, crates, carry bags on the ground
    dress.floor((-2.6, 2.6, 6.0, 20.0), "street", n=9, keep=[(0.0, 8.0, 0.8)], seed=63)
    dress.near((2.3, -1.2, 0), "crates", rz=0.3, seed=64)
    dress.backdrop(30.0, width=40, rows=2, night=True, seed=65)
    dress.flush("bazaar_dressing")
    B.flush("bazaar")
    # light: warm pools from the shops and lanterns, a cool sky, a key and rim on Buddy
    for k, ly in enumerate((0.5, 4.5, 8.5, 13.0, 18.0)):
        point(f"lane_{k}", (0.0, ly, 3.6), 420, "FFB866", 0.5)
    for side in (-1, 1):
        for ly in (1.5, 6.0, 11.0):
            kit.area("shop", (side * (LW + 0.2), ly, 1.6), (0, ly, 0.8), 240, "FFC98A", 2.0)
    real.lights(hero=(0.1, 2.0, 1.2), power=0.3)
    point("diyas", (RX0, RY0, 0.25), 25, "FFA040", 0.2)
    baz_b = hero((0.15, 3.4, 0), rz=-0.12)
    bag_red, bag_blue = real.fabric("A8322B"), real.fabric("2E5A88")
    for arm, m, s in ((baz_b.arms[0], bag_red, 1.0), (baz_b.arms[1], bag_blue, 0.9)):
        bag = kit.cube((0, -0.05, -1.05), (0.55 * s, 0.22, 0.62 * s), m)
        bag.parent = arm
        hnd = kit.cube((0, -0.05, -0.72), (0.3 * s, 0.03, 0.08), kit.mat("1A1A1A", 0.6))
        hnd.parent = arm
    baz_b.walk_to(F(2.5), F(5.6), (0.05, 1.6))
    baz_b.pose(1, F(2.5), bob=0.8)
    baz_b.pose(F(2.5), F(5.6), walk=1.0)
    baz_b.pose(F(5.6), FRAMES, bob=0.8)
    for t, m in ((0, "happy"), (2.5, "grin"), (4.0, "happy"), (4.8, "grin")):
        baz_b.mood(m, F(t))
    baz_b.finish(FRAMES)


# =====================================================================================
# PLACE 3: THE OFFICE DESK (every month on the 5th, golden hour: the payments, the ticks)
# =====================================================================================
OB = (0.8, 2.7)                       # where Buddy stands by his desk
with D.place("office", exposure=-0.5, bounds=((-3.0, -3.0, 0.05), (3.0, 4.0, 2.85))):
    kit.night_sky(top="5E7FB0", mid="E0A070", horizon="FFC98A", strength=1.0, light=0.15)
    OW, OH, OY = 6.2, 2.9, 4.1
    owall = real.plaster("CFC6B4", stain=0.4)
    kit.plane((0, 0.5, 0), (OW, 7.2), kit.mat("6F6A62", 0.5, bump=0.4, scale=60))   # office carpet tiles
    oc = kit.plane((0, 0.5, OH), (OW, 7.2), kit.mat("E8E6E0", 0.9), rot=(math.pi, 0, 0)); oc.visible_shadow = False
    for k in range(6):                                                           # false-ceiling grid
        B.box((-OW / 2 + k * 1.2, 0.5, OH - 0.01), (0.03, 7.2, 0.02), kit.mat("BDBAB2", 0.5))
    for s in (-1, 1):
        kit.cube((s * (OW / 2 + 0.1), 0.5, OH / 2), (0.2, 7.2, OH), owall)
    # back wall with a wide window (x -2.4..0.3, z 0.9..2.45) and slatted blinds
    WX0, WX1, WZ0, WZ1 = -2.4, 0.3, 0.9, 2.45
    kit.cube(((-OW / 2 + WX0) / 2, OY, OH / 2), (WX0 + OW / 2, 0.2, OH), owall)
    kit.cube(((WX1 + OW / 2) / 2, OY, OH / 2), (OW / 2 - WX1, 0.2, OH), owall)
    kit.cube(((WX0 + WX1) / 2, OY, WZ0 / 2), (WX1 - WX0, 0.2, WZ0), owall)
    kit.cube(((WX0 + WX1) / 2, OY, (WZ1 + OH) / 2), (WX1 - WX0, 0.2, OH - WZ1), owall)
    frame_m = kit.mat("D9D6CE", 0.4, 0.3)
    for x in (WX0, (WX0 + WX1) / 2, WX1):
        B.box((x, OY - 0.06, (WZ0 + WZ1) / 2), (0.05, 0.1, WZ1 - WZ0), frame_m)
    for z in (WZ0, WZ1):
        B.box(((WX0 + WX1) / 2, OY - 0.06, z), (WX1 - WX0 + 0.05, 0.1, 0.05), frame_m)
    slat_m = kit.mat("E6E1D3", 0.5)
    z = WZ0 + 0.05
    while z < WZ1 - 0.02:
        if z < WZ0 + 0.95:                                                       # the blinds are half up
            B.box(((WX0 + WX1) / 2, OY - 0.16, z), (WX1 - WX0 - 0.06, 0.06, 0.006), slat_m, rot=(0.6, 0, 0))
        z += 0.05
    B.box(((WX0 + WX1) / 2, OY - 0.16, WZ0 + 1.0), (WX1 - WX0 - 0.06, 0.07, 0.04), slat_m)   # the raised bundle
    for x in (WX0 + 0.5, WX1 - 0.5):
        B.box((x, OY - 0.16, WZ0 + 0.5), (0.004, 0.004, 1.0), kit.mat("CFC6B4", 0.6))
    kit.plane(((WX0 + WX1) / 2, OY + 60, 0), (160, 80), kit.glow("F7B47A", 2.2), rot=(math.pi / 2, 0, 0))   # the evening sky
    B.ball((-0.2, OY + 58, 4.5), 2.2, kit.glow("FFE2B0", 9), 2)                                              # the low sun
    # the city below an upper-floor office: tower tops in the haze, a few windows catching the sun
    trng = random.Random(71)
    haze = [kit.mat(c, 0.9) for c in ("8A6E6A", "9A7C72", "AE8C7C")]
    for row, ty in enumerate((OY + 14, OY + 26, OY + 40)):
        tx = -24.0
        while tx < 24:
            tw = trng.uniform(3, 7); th = trng.uniform(4, 14) - row * 1.5
            B.box((tx + tw / 2, ty, -22 + th / 2), (tw, 4, 20 + th), haze[row])     # tops at -8..+2 m: we are a few floors up
            for k in range(int(tw / 1.5)):
                if trng.random() < 0.3:
                    B.box((tx + 0.8 + k * 1.5, ty - 2.02, trng.uniform(-18, th - 13)), (0.7, 0.02, 0.9), kit.glow("FFD7A0", 2.5))
            tx += tw + trng.uniform(0.5, 2.5)
    for k in range(5):                                                           # false-ceiling light panels (off: the sun does the work)
        B.box((-2.0 + k * 1.2, 0.3 + (k % 2) * 1.8, OH - 0.015), (0.58, 0.58, 0.02), kit.mat("F2F0EA", 0.3, emit=0.4))
    # ---- the desk under the window: monitor, keyboard, files, a chai glass, a lamp, a plant
    DY = OY - 0.55
    desk_m = real.wood("A88B6A", 0.45)
    B.box((-1.0, DY, 0.74), (2.8, 0.75, 0.04), desk_m)
    for x in (-2.35, 0.35):
        B.box((x, DY, 0.37), (0.04, 0.7, 0.72), kit.mat("3C4046", 0.4, 0.6))
    B.box((-2.0, DY, 0.4), (0.45, 0.65, 0.6), kit.mat("8A8F96", 0.4, 0.5))          # drawer pedestal
    for k in range(3):
        B.box((-2.0, DY - 0.33, 0.2 + k * 0.2), (0.4, 0.02, 0.17), kit.mat("9AA0A6", 0.4, 0.5))
    B.box((-1.15, DY + 0.18, 1.02), (0.62, 0.03, 0.38), black_plastic)                # monitor
    B.box((-1.15, DY + 0.16, 1.02), (0.58, 0.005, 0.34), kit.glow("CFE0F0", 1.2))
    B.box((-1.15, DY + 0.22, 0.8), (0.06, 0.05, 0.12), black_plastic)
    B.box((-1.15, DY - 0.12, 0.77), (0.48, 0.16, 0.02), kit.mat("2B2B2E", 0.5))      # keyboard
    B.box((-0.75, DY - 0.12, 0.77), (0.07, 0.11, 0.03), kit.mat("2B2B2E", 0.4))       # mouse
    for k in range(5):                                                            # files
        B.box((-1.85, DY + 0.05, 0.775 + k * 0.035), (0.32, 0.24, 0.03), kit.mat(["2F4F6F", "8E2F2F", "D9CFC0", "5A6B4A", "4A5560"][k], 0.7), rz=0.06 * k)
    B.cyl((-0.45, DY + 0.15, 0.81), 0.035, 0.1, kit.mat("D9D6CE", 0.15, coat=0.6), 14)   # cutting-chai glass
    B.cyl((-0.45, DY + 0.15, 0.85), 0.032, 0.005, kit.mat("A56A38", 0.2), 14)
    B.cyl((-2.2, DY + 0.2, 0.83), 0.04, 0.14, kit.mat("2F4F6F", 0.5), 10)              # pen stand
    for k in range(3):
        B.cyl((-2.2 + 0.01 * k, DY + 0.2, 0.93), 0.006, 0.14, kit.mat(["1E4E8C", "8E2F2F", "1A1A1A"][k], 0.4), 6, rot=(0.1 * k, 0, 0))
    real.plant((0.15, DY + 0.18, 0.76), s=0.55, air=0.015)
    # ---- the phone and the card bill on the desk (the insert): the bill's 'minimum due' line is marked gold
    PX, PY = -0.25, DY - 0.18
    B.box((PX + 0.22, PY + 0.02, 0.765), (0.21, 0.29, 0.003), paper, rz=0.12)        # the bill
    for k in range(9):
        B.box((PX + 0.22 - 0.03 * math.sin(0.12), PY + 0.13 - k * 0.028, 0.768), (0.15 if k % 3 else 0.09, 0.006, 0.001), paper_grey, rz=0.12)
    B.box((PX + 0.215, PY - 0.03, 0.768), (0.17, 0.02, 0.0012), kit.mat("F2B632", 0.4, emit=0.4), rz=0.12)   # highlighted line
    B.box((PX + 0.36, PY + 0.2, 0.77), (0.085, 0.054, 0.003), kit.mat("1F3A5A", 0.3, coat=0.5), rz=-0.3)   # the card (blank)
    B.box((PX + 0.345, PY + 0.205, 0.772), (0.014, 0.011, 0.001), kit.mat("C9A23A", 0.3, 0.9), rz=-0.3)
    B.box((PX, PY, 0.77), (0.08, 0.16, 0.01), black_plastic, rz=-0.08)                # the phone
    phone_scr = kit.cube((PX, PY, 0.7755), (0.072, 0.148, 0.001), kit.glow("E3EEF8", 1.6), rz=-0.08)
    ui = [kit.cube((PX + 0.0005 * k, PY + 0.045 - k * 0.022, 0.7765), (0.05, 0.008, 0.0008), kit.mat("9AA6B4", 0.6), rz=-0.08) for k in range(3)]
    pay_btn = kit.cube((PX - 0.004, PY - 0.05, 0.7765), (0.05, 0.016, 0.0008), kit.glow("2BB673", 2.0), rz=-0.08)
    ok_disc = kit.cyl((PX, PY + 0.0, 0.777), 0.025, 0.001, kit.glow("2BB673", 2.4), 24)
    ok_tick = kit.group([kit.cube((-0.006, -0.002, 0), (0.012, 0.004, 0.0008), kit.mat("FFFFFF", 0.4)),
                         kit.cube((0.006, 0.004, 0), (0.022, 0.004, 0.0008), kit.mat("FFFFFF", 0.4))], (PX, PY, 0.778), 0, "tick")
    ok_tick.children[0].rotation_euler.z = -0.8
    ok_tick.children[1].rotation_euler.z = 0.8
    kit.show_between(ok_disc, F(7.55)); kit.show_between(ok_tick, F(7.55))
    for o in ui + [pay_btn]:
        kit.show_between(o, 1, F(7.55))
    # ---- the year planner on the wall right of the window: 12 months, 12 green ticks fill in
    PLX, PLZ = 1.8, 1.75
    B.box((PLX, OY - 0.11, PLZ), (1.25, 0.02, 0.95), kit.mat("F4F1EA", 0.8))
    B.box((PLX, OY - 0.12, PLZ + 0.42), (1.25, 0.02, 0.1), kit.mat("A8392E", 0.7))
    for k in range(1, 4):
        B.box((PLX - 0.625 + k * 0.3125, OY - 0.125, PLZ - 0.05), (0.006, 0.005, 0.82), paper_grey)
    for k in range(1, 3):
        B.box((PLX, OY - 0.125, PLZ + 0.37 - k * 0.28), (1.2, 0.005, 0.006), paper_grey)
    tick_m = kit.mat("1E9E5A", 0.5, emit=0.3)
    for k in range(MONTHS):
        r_, c_ = divmod(k, 4)
        tx_ = PLX - 0.47 + c_ * 0.3125
        tz_ = PLZ + 0.23 - r_ * 0.28
        a_ = kit.cube((tx_ - 0.03, OY - 0.13, tz_ - 0.02), (0.08, 0.012, 0.025), tick_m)
        a_.rotation_euler.y = 0.8
        b_ = kit.cube((tx_ + 0.04, OY - 0.13, tz_ + 0.01), (0.15, 0.012, 0.025), tick_m)
        b_.rotation_euler.y = -0.9
        for o in (a_, b_):
            kit.show_between(o, F(8.7) + k * 2)
    # ---- the rest of the office: a pinboard, cubicle partitions, a shelf, a water cooler, cables
    B.box((-2.9, 1.6, 1.6), (0.02, 1.1, 0.8), kit.mat("A8865A", 0.9, bump=0.5, scale=90))   # pinboard on the left wall
    for k in range(7):
        B.box((-2.88, 1.25 + (k % 4) * 0.22, 1.4 + (k // 4) * 0.35), (0.004, 0.16, 0.2), kit.mat(["F4F1EA", "F2E28A", "BFE3FF", "F4C2C2"][k % 4], 0.8), rot=(0.05 * (k - 3), 0, 0))
    dress.wall(-2.6, 0.8, -OW / 2 + 0.02, "office", z0=0.9, z1=2.5, facing=1, side=True, density=0.6, seed=72)
    dress.wall(-1.5, 3.4, OW / 2 - 0.02, "office", z0=0.9, z1=2.5, facing=-1, side=True, density=0.8, seed=73)
    dress.shelves((2.75, -1.9, 0), "office", w=1.3, h=1.8, rz=-math.pi / 2, seed=74)
    part_m = kit.mat("4A5A6A", 0.9, bump=0.4, scale=90)
    B.box((-1.4, 1.3, 0.6), (2.6, 0.05, 1.2), part_m)                                  # the next cubicle's partition
    B.box((-1.4, 1.3, 1.21), (2.62, 0.07, 0.03), kit.mat("8A8F96", 0.4, 0.6))
    B.box((-2.7, 1.3, 0.6), (0.05, 1.6, 1.2), part_m)
    B.box((-1.6, 0.95, 0.74), (1.8, 0.65, 0.04), desk_m)                               # the neighbour's desk (empty for the day)
    B.box((-1.9, 1.08, 1.0), (0.5, 0.03, 0.32), black_plastic)
    B.box((-1.1, 0.9, 0.8), (0.3, 0.22, 0.08), kit.mat("D9CFC0", 0.7), rz=0.2)
    B.cyl((2.7, 2.3, 0.5), 0.17, 1.0, kit.mat("E6E1D3", 0.4), 16)                      # a water cooler
    B.cyl((2.7, 2.3, 1.22), 0.15, 0.42, kit.mat("8EC3E6", 0.15, coat=0.6), 18)
    B.box((1.8, 3.75, 0.28), (0.5, 0.4, 0.56), kit.mat("4A5560", 0.5))                 # a printer cabinet under the planner
    B.box((1.8, 3.75, 0.63), (0.56, 0.42, 0.14), kit.mat("D9D6CE", 0.4))
    B.box((1.8, 3.75, 0.72), (0.3, 0.22, 0.04), paper)
    dress.floor((-2.6, 2.6, -1.6, 0.8), "office", n=4, keep=[(OB[0], OB[1], 1.0), (0.4, -0.8, 1.0)], seed=75)
    dress.near((-1.6, -1.0, 0), "chair", rz=-0.3, seed=76)
    dress.flush("office_dressing")
    B.flush("office")
    # light: low golden sun through the blinds (stripes), the monitor, a warm practical, a cool fill
    sun("office_sun", (0.45, -1.0, -0.42), 3.3, "FFB46A", 0.8)
    kit.area("window_glow", ((WX0 + WX1) / 2, OY - 0.5, 1.7), (0.2, 1.5, 0.8), 260, "FFC48A", 2.2)
    kit.area("room_fill", (0.5, -2.6, 2.4), (0.5, 2.0, 1.0), 160, "C9D8F0", 3.0)
    real.lights(hero=(OB[0], OB[1], 1.2), power=0.25)
    point("monitor", (-1.15, DY - 0.2, 1.0), 12, "CFE0F0", 0.2)
    off_b = hero((OB[0], OB[1], 0), rz=0.42)
    off_b.pose(1, F(7.0), bob=0.5, point=0.6, lean=0.25)
    off_b.pose(F(7.0), F(8.65), bob=0.6, point=0.3, lean=0.15)
    off_b.pose(F(8.65), F(10.0), bob=1.2, cheer=0.85)
    off_b.pose(F(10.0), FRAMES, bob=0.8, lean=-0.2)
    off_b.hop(F(9.6), 0.25)
    for t, m in ((0, "determined"), (7.55, "happy"), (8.65, "grin"), (10.0, "smug")):
        off_b.mood(m, F(t))
    off_b.finish(FRAMES)


# ---------------------------------------------------------------- shots (cut on the story's beats)
D.hook(0.0, 0.6, 1.2)
D.shot(0.0, 2.5, "bank", bank_b, size="medium", angle="eye", move="dolly_in", open="reveal", frame="left",
       note="hook: the proud claim at the bank counter")
D.shot(2.5, 4.0, "bazaar", baz_b, size="wide", angle="high", move="crane_down+track", into="defocus", yaw=6,
       note="rewind: last Diwali, the bazaar")
D.shot(4.0, 5.55, "bazaar", baz_b, size="close", angle="low", move="track+dolly_in", yaw=-18,
       note="he loved the spend")
D.shot(5.55, 7.0, "office", off_b, size="wide", angle="high", move="dolly_in", into="defocus",
       pos=(-0.3, -1.1, 2.15), look=(0.25, 3.0, 1.05), lens=22, note="time passes: the monthly payment")
D.shot(7.0, 8.65, "office", off_b, size="close", angle="top", move="static", pos=(PX + 0.08, PY - 0.06, 1.33),
       look=(PX + 0.1, PY + 0.02, 0.76), focus=(PX + 0.08, PY, 0.77), lens=38, note="the clue: only the minimum")
D.shot(8.65, 11.25, "office", off_b, size="full", angle="low", move="arc_left", amount=0.6,
       pos=(2.55, 0.0, 0.75), look=(1.05, 3.2, 1.4), lens=22, note="12 ticks: he looks like he is winning")
side = Vector((to_teller.y, -to_teller.x))                    # over his right shoulder, wide enough to clear the coin
ots_cam = Vector((BX, BY)) - to_teller * 1.0 + side * 1.6
D.shot(11.25, 12.35, "bank", teller, size="medium", angle="ots", move="dolly_in", amount=0.3,
       pos=(ots_cam.x, ots_cam.y, 1.6), look=(TX, TY + 0.25, 1.93), lens=45,
       note="back to now: he came to pay the last 8,000")
D.shot(12.35, 15.2, "bank", bank_b, size="ecu", angle="eye", move="static", into="smash",
       pos=(BX - 0.4, 2.95, 1.62), look=(BX, BY, 1.5), lens=30, note="the twist, through the glass")
D.shot(15.2, 18.4, "bank", (COX, COY, 0.95), size="close", angle="top", move="dolly_in", amount=0.4,
       pos=(COX, COY - 0.45, 1.85), look=(COX, COY + 0.08, 0.95), focus=(COX, COY - 0.1, 0.96), lens=32,
       note="where the money went")
D.shot(18.4, 20.45, "bank", bank_b, size="medium", angle="low", move="dolly_in", frame="right",
       note="the lesson")
D.shot(20.45, 24.0, "bank", bank_b, size="medium", angle="eye", move="static", frame="left",
       note="loop: the opening framing again")
D.flash(12.35, 0.6)
D.finish()


# ---------------------------------------------------------------- text (every string is in meta.json)
ov = Overlay(S)
# the hook: slammed on the three hits
ov.text("NEVER MISSED", "line", 1, F(2.5), y=0.14)
ov.text("A CARD BILL.", "line", F(0.6), F(2.5), y=0.225, hi="CARD", pop="slam")
ov.text("Not once.", "line", F(1.2), F(2.5), y=0.31, hi="once.", pop="slam")
# the rewind: last Diwali
ov.text("Last Diwali", "label", F(2.5), F(5.55), y=0.15)
ov.text("₹20,000", "hero", F(3.3), F(5.55), y=0.245, hi="₹20,000", pop="slam")
ov.text("of shopping on his card", "label", F(3.9), F(5.55), y=0.335)
# every month: the minimum due (the planted clue)
ov.text("Each month he paid", "label", F(5.55), F(8.65), y=0.15)
ov.text("the 'minimum due'", "line", F(6.1), F(8.65), y=0.235, hi="minimum")
ov.text("₹1,000", "hero", F(7.0), F(8.65), y=0.335, hi="₹1,000", pop="slam")
# a year of it: looks like winning
ov.text("12 months. Never late.", "label", F(8.65), F(11.25), y=0.15)
ov.text("₹12,000 paid", "line", F(9.3), F(11.25), y=0.235, hi="₹12,000")
ov.text("So ₹8,000 left?", "line", F(10.0), F(11.25), y=0.32, hi="₹8,000")
# the twist
ov.text("Still owes", "label", F(11.65), F(15.2), y=0.15)
ov.text("₹14,323", "hero", F(12.35), F(15.2), y=0.25, hi="₹14,323", pop="slam")
ov.text("Illustration at an assumed 36% yearly", "small", F(12.35), F(18.4), y=0.35)
ov.text("interest, charged monthly. No new spends.", "small", F(12.35), F(18.4), y=0.385)
ov.text("Real rates vary and aren't guaranteed.", "small", F(12.35), F(18.4), y=0.42)
ov.text("Of the ₹12,000 he paid,", "label", F(15.2), F(18.4), y=0.15)
ov.text("₹6,323 was interest", "line", F(15.5), F(18.4), y=0.24, hi="₹6,323", pop="slam")
# the lesson
ov.text("Pay the full bill,", "line", F(18.4), F(20.45), y=0.15, hi="full", pop="slam")
ov.text("not the minimum.", "line", F(19.1), F(20.45), y=0.235)
# the loop and the follow
ov.text("Saw it coming?", "line", F(20.45), None, y=0.15, hi="coming?", pop="slam")
ov.text("Follow RXT", "line", F(21.5), None, y=0.235, hi="RXT")
ov.text("for better financial health", "label", F(21.9), None, y=0.315)

render.run(S, ov, render.cli())
