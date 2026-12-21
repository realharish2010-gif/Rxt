"""RXT Reel (Survive the month, Cinematic Real): "The smartest budget line? 'Oops.'"
Buddy has ₹12,000 for the month and keeps ₹1,500 of it as 'oops money'. A ₹500 birthday gift and a
₹1,000 screen repair use it up; on day 24 a ₹2,000 trip would have to come from his food money, so he
says 'next month' and makes it to day 30.

Three places: a one-room chawl home at dusk (day 1, day 8, day 30), a phone-repair kiosk at night
(day 15) and a roadside chai stall on a bright morning (day 24). Run through the pipeline:
    python reels_blender.py run <folder> -- --check 1,200,380,720 --out test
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

DUR = 25.7
FRAMES = round(DUR * 30)            # 771
F = film.Director.frame             # seconds -> 1-based frame

# ---------------------------------------------------------------- the money maths (computed, never typed)
MONTH, OOPS, GIFT, REPAIR, TRIP = 12000, 1500, 500, 1000, 2000
AFTER_GIFT = OOPS - GIFT
AFTER_REPAIR = AFTER_GIFT - REPAIR
assert inr(MONTH) == "₹12,000" and inr(OOPS) == "₹1,500"
assert inr(GIFT) == "₹500" and inr(AFTER_GIFT) == "₹1,000"
assert inr(REPAIR) == "₹1,000" and inr(AFTER_REPAIR) == "₹0"
assert inr(TRIP) == "₹2,000"
assert TRIP > AFTER_REPAIR                 # the trip can only come out of the food money
COIN_VALUE = 500                           # each gold coin in the stand is ₹500 of oops money
N_COINS = OOPS // COIN_VALUE               # 3
N_GIFT = GIFT // COIN_VALUE                # 1 coin goes on the gift
N_REPAIR = REPAIR // COIN_VALUE            # 2 coins go on the repair
assert (N_COINS, N_GIFT, N_REPAIR) == (3, 1, 2) and N_GIFT + N_REPAIR == N_COINS

kit.reset(seed=1221)
S = render.setup(frames=FRAMES)
S.render.use_motion_blur = False           # keeps frames inside the time budget (whole Reel)
real.look(exposure=-0.2)
S.cycles.samples = 7                       # time budget; the film grain hides the difference
S.cycles.denoising_prefilter = "FAST"
S.cycles.denoising_quality = "BALANCED"
B = real.B
D = film.Director(S, FRAMES)

SC = 0.62                                  # the buddy stands ~1.55 m tall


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


def attach(arm, loc, size, m):
    """A prop held in a buddy's glove (parented to the arm, local units of the scaled buddy)."""
    o = kit.cube(loc, size, m)
    o.parent = arm
    return o


# ---------------------------------------------------------------- shared materials
steel = kit.mat("C3C8CD", 0.2, 1.0, bump=0.05, scale=80)
alu = kit.mat("A9AEB3", 0.35, 0.9)
ink = kit.mat("16171A", 0.5)
black_plastic = kit.mat("1C1D20", 0.4)
paper = kit.mat("EEEAE0", 0.85)
iron = kit.mat("2B2D30", 0.45, 0.7)


# =====================================================================================
# PLACE 1: THE CHAWL HOME (dusk: day 1 the plan, day 8 the gift, day 30 made it)
# =====================================================================================
HX0, HX1, HY0, HY1, HH = -2.8, 2.8, -3.0, 3.6, 3.0
HB = (-0.42, 2.65)                         # Buddy's mark beside the study table
STX, STY, STZ = 0.6, 3.14, 0.775           # the oops coin stand on the table
with D.place("home", exposure=-0.35, bounds=((HX0, HY0, 0.05), (HX1, HY1, HH))):
    kit.night_sky(top="1B2A4A", mid="3A4E78", horizon="E09A6A", strength=0.8, light=0.05)
    wall_m = real.plaster("A8CEC4", stain=0.65)
    dado_m = kit.mat("5F8F86", 0.35, coat=0.25)
    kit.plane((0, 0.3, 0), (5.8, 6.8), real.tiles("8A3A2C", "7E3226", "4E241C", size=0.3, rough=0.1))  # red-oxide floor
    ceil = kit.plane((0, 0.3, HH), (5.8, 6.8), real.plaster("E6E2D6"), rot=(math.pi, 0, 0)); ceil.visible_shadow = False
    # back wall with a grilled window (x 0.3..1.5, z 1.05..2.2)
    WX0, WX1, WZ0, WZ1 = 0.3, 1.5, 1.05, 2.2
    kit.cube(((HX0 - 0.1 + WX0) / 2, HY1 + 0.1, HH / 2), (WX0 - HX0 + 0.1, 0.2, HH), wall_m)
    kit.cube(((WX1 + HX1 + 0.1) / 2, HY1 + 0.1, HH / 2), (HX1 + 0.1 - WX1, 0.2, HH), wall_m)
    kit.cube(((WX0 + WX1) / 2, HY1 + 0.1, WZ0 / 2), (WX1 - WX0, 0.2, WZ0), wall_m)
    kit.cube(((WX0 + WX1) / 2, HY1 + 0.1, (WZ1 + HH) / 2), (WX1 - WX0, 0.2, HH - WZ1), wall_m)
    kit.cube((HX0 - 0.1, 0.3, HH / 2), (0.2, 6.8, HH), wall_m)
    kit.cube((HX1 + 0.1, 0.3, HH / 2), (0.2, 6.8, HH), wall_m)
    green = kit.mat("3E6B4E", 0.45, coat=0.3)
    for x in (WX0, WX1):
        B.box((x, HY1 + 0.02, (WZ0 + WZ1) / 2), (0.07, 0.12, WZ1 - WZ0 + 0.07), green)
    for z in (WZ0, WZ1):
        B.box(((WX0 + WX1) / 2, HY1 + 0.02, z), (WX1 - WX0 + 0.07, 0.12, 0.07), green)
    B.box(((WX0 + WX1) / 2, HY1 - 0.06, WZ0 - 0.02), (WX1 - WX0 + 0.2, 0.14, 0.035), kit.mat("8A8478", 0.6))   # sill
    for k in range(7):                                                            # the window grill
        B.box((WX0 + 0.15 + k * 0.15, HY1 + 0.08, (WZ0 + WZ1) / 2), (0.018, 0.018, WZ1 - WZ0), iron)
    for z in (WZ0 + 0.38, WZ0 + 0.77):
        B.box(((WX0 + WX1) / 2, HY1 + 0.08, z), (WX1 - WX0, 0.02, 0.02), iron)
    # two open wooden shutters swung against the wall
    for s, x in ((-1, WX0 - 0.33), (1, WX1 + 0.33)):
        B.box((x, HY1 - 0.03, (WZ0 + WZ1) / 2), (0.6, 0.03, WZ1 - WZ0 - 0.04), green)
        for z in (WZ0 + 0.25, WZ1 - 0.25):
            B.box((x, HY1 - 0.05, z), (0.5, 0.01, 0.3), kit.mat("355E44", 0.5))
    # outside the window: the opposite chawl block at dusk, a corridor with lit doors and washing
    OY = HY1 + 4.5
    kit.cube((0.9, OY + 0.2, 4.0), (14, 0.4, 8.0), real.plaster("B8A88A", stain=0.9))
    for fl, zz in enumerate((1.2, 4.2, 7.2)):
        B.box((0.9, OY - 0.45, zz - 0.9), (14, 0.9, 0.12), kit.mat("8A8478", 0.8))         # corridor slab
        B.box((0.9, OY - 0.88, zz - 0.35), (14, 0.04, 0.05), iron)                          # railing
        for k in range(28):
            B.box((-6.0 + k * 0.5, OY - 0.88, zz - 0.6), (0.02, 0.02, 0.5), iron)
        for k in range(6):
            dx = -5.0 + k * 2.2
            lit = (k + fl) % 3 != 1
            B.box((dx, OY - 0.01, zz - 0.2), (0.8, 0.02, 1.5), kit.glow("FFC982", 2.4) if lit else kit.mat("2E3238", 0.6))
            B.box((dx + 1.0, OY - 0.01, zz + 0.1), (0.6, 0.02, 0.6), kit.glow("CFE6FF", 1.6) if (k + fl) % 2 else kit.mat("3A3F46", 0.5))
    dress.overhead(-6.0, 7.0, OY - 0.7, 1.9, "washing", sag=0.15, seed=11)
    dress.overhead(-6.0, 7.0, OY - 0.7, 4.9, "washing", sag=0.15, seed=12)
    kit.plane((0.9, OY + 2.0, 9.0), (30, 8), kit.glow("7186B8", 1.4), rot=(math.pi / 2, 0, 0))   # dusk sky above it
    # dado band (oil paint) round the room
    B.box((0, HY1 - 0.005, 0.5), (HX1 - HX0, 0.012, 1.0), dado_m)
    B.box((HX0 + 0.005, 0.3, 0.5), (0.012, 6.8, 1.0), dado_m)
    B.box((HX1 - 0.005, 0.3, 0.5), (0.012, 6.8, 1.0), dado_m)
    B.box((0, HY1 - 0.012, 1.0), (HX1 - HX0, 0.02, 0.025), kit.mat("3F6B62", 0.5))
    # the wooden loft (maala) over the left half of the back wall, packed with trunks and bedding
    LZ = 2.15
    B.box((-1.65, 3.2, LZ), (2.3, 0.85, 0.06), real.wood("6B4A30", 0.55))
    B.box((-1.65, 2.79, LZ - 0.07), (2.3, 0.06, 0.18), real.wood("5A3A22", 0.5))
    B.box((-2.3, 3.2, LZ + 0.23), (0.7, 0.5, 0.4), kit.mat("2F4F6F", 0.4, 0.3))         # blue tin trunk
    B.box((-2.3, 2.94, LZ + 0.23), (0.12, 0.02, 0.06), steel)
    B.box((-1.6, 3.25, LZ + 0.18), (0.62, 0.45, 0.3), kit.mat("8A8F96", 0.35, 0.8, bump=0.1, scale=30))   # steel trunk
    B.cyl((-0.95, 3.2, LZ + 0.2), 0.17, 0.85, real.fabric("C9B27A"), 14, rot=(math.pi / 2, 0, 0))      # rolled mattress
    B.box((-0.72, 3.3, LZ + 0.16), (0.32, 0.4, 0.26), real.fabric("8E2F2F"))                           # a cloth bundle
    B.box((-1.25, 3.1, LZ + 0.42), (0.4, 0.3, 0.14), real.fabric("3C6E5A"))
    B.box((-2.25, 3.25, LZ + 0.5), (0.45, 0.35, 0.15), kit.mat("A9875A", 0.9))          # a carton
    # a steel almirah under the loft, a tin trunk with folded clothes, a bucket
    real.almirah((-2.15, 3.25, 0))
    B.box((-1.15, 3.3, 0.22), (0.75, 0.45, 0.44), kit.mat("4A6B5A", 0.4, 0.5))
    for k, c in enumerate(("E8E2D0", "B5523B", "2F4F6F", "D9CFC0")):
        B.box((-1.15, 3.3, 0.47 + k * 0.05), (0.42 - k * 0.03, 0.32, 0.045), real.fabric(c), rz=0.05 * k)
    B.cyl((-0.55, 3.1, 0.16), 0.17, 0.32, kit.mat("2E6DA4", 0.45), 16, r2=0.14)        # plastic bucket
    # the back wall between the almirah and the window: a calendar, a mirror, a shelf, a photo
    dress.wall(-1.7, 0.2, HY1 - 0.02, "home", z0=0.95, z1=2.05, density=0.6, seed=21)
    CAL = (-0.35, HY1 - 0.03, 1.62)                                                     # the month's calendar (no numbers)
    B.box(CAL, (0.36, 0.01, 0.5), kit.mat("F4F1EA", 0.8))
    B.box((CAL[0], CAL[1] - 0.004, CAL[2] + 0.19), (0.36, 0.01, 0.1), kit.mat("A8392E", 0.7))
    for r_ in range(4):
        for c_ in range(5):
            B.box((CAL[0] - 0.13 + c_ * 0.065, CAL[1] - 0.006, CAL[2] + 0.08 - r_ * 0.07), (0.04, 0.004, 0.04),
                  kit.mat("D9D2C2", 0.8))
    # tube light above the window and a switchboard
    B.box((0.9, HY1 - 0.06, 2.5), (1.2, 0.05, 0.04), kit.glow("E8F4EE", 4.0))
    B.box((0.9, HY1 - 0.03, 2.5), (1.28, 0.03, 0.07), kit.mat("D8D8D0", 0.5))
    # ---- the study table under the window (the hero prop: the oops coin stand)
    TX, TY = 0.9, 3.27
    tw = real.wood("7A5234", 0.4)
    B.box((TX, TY, 0.735), (1.1, 0.55, 0.035), tw)
    for sx in (-0.5, 0.5):
        for sy in (-0.22, 0.22):
            B.box((TX + sx, TY + sy, 0.36), (0.04, 0.04, 0.72), tw)
    B.box((TX, TY - 0.27, 0.66), (0.5, 0.02, 0.1), real.wood("6B4426", 0.45))           # drawer front
    B.box((TX, TY - 0.285, 0.66), (0.08, 0.015, 0.015), steel)
    LX, LY = 1.3, 3.4                                                                   # table lamp (warm practical)
    B.cyl((LX, LY, 0.77), 0.07, 0.03, kit.mat("2A2A2A", 0.4, 0.6), 16)
    B.cyl((LX, LY, 0.93), 0.01, 0.3, kit.mat("2A2A2A", 0.4, 0.6), 8)
    B.cyl((LX, LY, 1.1), 0.12, 0.15, kit.mat("F2DDB0", 0.9, emit=2.2), 18, r2=0.07)
    point("table_lamp", (LX, LY, 1.04), 32, "FFB866", 0.08)
    B.box((1.02, 3.08, 0.758), (0.075, 0.15, 0.009), black_plastic, rz=0.2)            # his phone
    B.box((1.02, 3.08, 0.763), (0.068, 0.14, 0.001), kit.mat("0A0C10", 0.1, coat=1.0), rz=0.2)
    B.cyl((1.15, 3.42, 0.8), 0.035, 0.1, steel, 16, r2=0.04)                            # steel tumbler
    B.box((0.85, 3.4, 0.758), (0.24, 0.17, 0.012), kit.mat("2F4F6F", 0.7), rz=-0.1)    # a notebook
    B.box((0.85, 3.4, 0.765), (0.22, 0.155, 0.004), paper, rz=-0.1)
    B.cyl((0.9, 3.3, 0.762), 0.005, 0.14, kit.mat("1E4E8C", 0.4), 6, rot=(0, math.pi / 2, 0.3))
    B.box((STX, STY, STZ), (0.36, 0.11, 0.045), real.wood("4A2E1A", 0.35))              # the coin stand
    B.box((STX, STY + 0.03, STZ + 0.03), (0.36, 0.03, 0.02), real.wood("3A2414", 0.4))
    # ---- the fold-out bed along the right wall, the gift paper offcuts, pillows
    BDX = 2.36
    B.box((BDX, 0.6, 0.2), (0.85, 2.0, 0.4), real.wood("5A3A22", 0.5))
    B.box((BDX, 0.6, 0.47), (0.82, 1.96, 0.14), real.fabric("B5523B"))
    for k in range(7):
        B.box((BDX, -0.25 + k * 0.28, 0.542), (0.8, 0.05, 0.004), kit.mat("E8D9B5", 0.9))
    B.box((BDX, 1.38, 0.6), (0.6, 0.34, 0.12), real.fabric("E8E2D0"))
    B.box((BDX - 0.05, 0.0, 0.58), (0.55, 0.45, 0.1), real.fabric("2F4F6F"), rz=0.1)  # folded blanket
    dress.wall(-0.7, 2.6, HX1 - 0.02, "home", z0=0.8, z1=2.6, facing=-1, side=True, density=0.8, seed=22)
    dress.wall(1.6, 2.75, HY1 - 0.02, "home", z0=0.9, z1=2.6, density=0.9, seed=23)
    # ---- the left wall: a shelf of steel and boxes, clothes on hooks
    dress.shelves((-2.6, 1.0, 0), "home", w=1.1, h=1.8, rz=math.pi / 2, seed=24)
    dress.wall(-2.6, 0.3, HX0 + 0.02, "home", z0=0.9, z1=2.6, facing=1, side=True, density=0.9, seed=25)
    real.rug((0.15, 1.3, 0), w=2.0, d=1.4)
    real.ceiling_fan((0.0, 1.0, HH), FRAMES, rpm=0.7)
    dress.floor((-2.5, 1.7, -2.6, 2.3), "home", n=6,
                keep=[(HB[0], HB[1], 1.0), (0.1, 0.3, 1.1), (0.3, -1.6, 1.0), (1.2, -2.0, 0.8)], seed=27)
    # a printed partition curtain hanging by the bed (the opener glides past its edge)
    real.curtain(1.45, 1.95, -0.6, 2.75, 0.02, col="7A2E3A", air=0.02, name="partition")
    B.cyl((1.7, -0.6, 2.78), 0.012, 1.0, iron, 8, rot=(0, math.pi / 2, 0))
    dress.flush("home_dressing")
    B.flush("home")

    # ---- the three oops coins (₹500 each) standing in the stand
    coins = []
    for k in range(N_COINS):
        cx = STX - 0.115 + k * 0.115
        c = kit.coin((cx, STY, STZ + 0.022 + 0.066), 0.066, rot=(math.pi / 2, 0, 0.12))
        coins.append(c)
    gift_coin = coins[-1]                                                               # day 8: it lifts away for the gift
    g0 = F(6.95)
    base = gift_coin.location.copy()
    kit.key(gift_coin, "location", g0, base)
    kit.key(gift_coin, "location", g0 + 5, base + Vector((0, -0.02, 0.14)))
    kit.key(gift_coin, "location", g0 + 14, base + Vector((-0.8, -0.4, 0.36)))
    kit.show_between(gift_coin, 1, g0 + 15)
    for c in coins[:-1]:                                                                # day 15 they go on the repair
        kit.show_between(c, 1, F(8.55))

    # ---- light: dusk through the window, the warm lamp, the cool tube, a key and rim on Buddy
    kit.area("window_in", ((WX0 + WX1) / 2, HY1 + 1.2, 1.8), (0.0, 1.5, 0.7), 90, "8FA9E0", 1.4)
    kit.area("tube", (0.9, HY1 - 0.3, 2.45), (0.0, 1.6, 0.6), 70, "E4F2EC", 1.2)
    kit.area("key", (-1.4, 0.9, 2.6), (HB[0], HB[1], 1.0), 110, "FFD9B0", 0.9)
    kit.area("rim", (1.1, 3.35, 2.1), (HB[0], HB[1], 1.1), 90, "BFD6FF", 0.5)
    kit.area("room_fill", (0.5, -2.6, 1.6), (0.0, 1.5, 0.9), 40, "C9D6F0", 2.5)
    # ---- Buddy at home
    hb = hero((HB[0], HB[1], 0), rz=0.25)
    gift_m, ribbon_m = real.fabric("2E6DA4"), kit.mat("C0392B", 0.4, coat=0.3)
    gift = [attach(hb.arms[1], (0.0, -0.18, -0.95), (0.46, 0.4, 0.4), gift_m),
            attach(hb.arms[1], (0.0, -0.18, -0.95), (0.08, 0.42, 0.42), ribbon_m),
            attach(hb.arms[1], (0.0, -0.18, -0.95), (0.48, 0.42, 0.08), ribbon_m),
            attach(hb.arms[1], (0.0, -0.18, -0.72), (0.2, 0.1, 0.1), ribbon_m)]
    for o in gift:
        kit.show_between(o, F(5.3), F(8.55))
    hb.pose(1, F(2.35), bob=0.6, lean=-0.15)
    hb.pose(F(2.35), F(3.9), bob=0.6)
    hb.pose(F(3.9), F(5.3), bob=0.5, point=0.7, lean=0.15)
    hb.pose(F(5.3), F(8.55), bob=0.6, hold=0.85)
    hb.pose(F(8.55), F(18.95), bob=0.5)
    hb.pose(F(18.95), F(21.35), bob=1.2, cheer=0.9)
    hb.pose(F(21.35), FRAMES, bob=0.8, lean=-0.15)
    hb.hop(F(19.6), 0.22)
    for t, m in ((0, "smug"), (2.35, "happy"), (3.9, "smug"), (5.3, "happy"), (6.95, "determined"),
                 (8.0, "happy"), (18.95, "grin"), (21.35, "wink"), (22.3, "smug")):
        hb.mood(m, F(t))
    hb.finish(FRAMES)


# =====================================================================================
# PLACE 2: THE PHONE-REPAIR KIOSK (night, day 15: the cracked screen)
# =====================================================================================
KF = 2.6                                   # the facade line
KB = (-0.5, 1.95)                          # Buddy at the counter
PX, PY, PZ = -0.08, 2.55, 1.07             # the cracked phone on the counter top
with D.place("kiosk", exposure=-0.45):
    kit.night_sky(top="0A0F22", mid="1C2340", horizon="4A3A4A", strength=0.6, light=0.06)
    kit.plane((0, -4.0, 0), (30, 30), real.wet_ground("2A2B2E", puddles=0.35, cobble=False))
    fac = real.plaster("B9A98E", stain=0.9)
    KX0, KX1, KZ = -1.3, 1.3, 2.5
    kit.cube((-3.65, KF + 0.15, 4.0), (4.7, 0.3, 8.0), fac)
    kit.cube((3.65, KF + 0.15, 4.0), (4.7, 0.3, 8.0), fac)
    kit.cube((0, KF + 0.15, (KZ + 8.0) / 2), (2.6, 0.3, 8.0 - KZ), fac)
    B.box((0, KF - 0.15, 0.08), (12, 0.35, 0.16), real.concrete("6A665E", scale=1.5))   # the kerb / step
    # the kiosk box: side walls, platform, back pegboard
    kin = real.plaster("7E8A7A", stain=0.6)
    for x in (KX0 - 0.05, KX1 + 0.05):
        kit.cube((x, KF + 0.8, KZ / 2), (0.1, 1.4, KZ), kin)
    kit.cube((0, KF + 1.55, KZ / 2), (2.7, 0.1, KZ), kin)
    kit.cube((0, KF + 0.85, 0.2), (2.6, 1.3, 0.4), real.wood("5A3A22", 0.6))            # raised floor inside
    kit.plane((0, KF + 0.85, KZ - 0.01), (2.6, 1.4), kit.mat("3A3A3A", 0.8), rot=(math.pi, 0, 0))
    peg = kit.mat("C9B48A", 0.85, bump=0.3, scale=120)
    B.box((0, KF + 1.49, 1.6), (2.4, 0.02, 1.5), peg)
    rng = random.Random(15)
    case_cols = ["C0392B", "2E6DA4", "1E9E5A", "8E44AD", "E67E22", "1C1D20", "D9D6CE", "F4C2C2"]
    for row in range(5):
        for k in range(14):
            x = -1.08 + k * 0.165
            z = 1.05 + row * 0.27
            if rng.random() < 0.82:
                if row == 4 or rng.random() < 0.25:                                    # spare screens (dark glass)
                    B.box((x, KF + 1.46, z), (0.08, 0.008, 0.16), kit.mat("0C0E12", 0.08, coat=1.0))
                else:                                                                   # phone cases on pegs
                    B.box((x, KF + 1.46, z), (0.075, 0.012, 0.15), kit.mat(rng.choice(case_cols), 0.5))
                B.cyl((x, KF + 1.47, z + 0.09), 0.004, 0.05, steel, 6, rot=(math.pi / 2, 0, 0))
    for k in range(9):                                                                  # parts boxes on a high shelf
        B.box((-1.1 + k * 0.27, KF + 1.38, 2.3), (0.22, 0.2, 0.14), kit.mat(rng.choice(["A9875A", "D9CFC0", "8EC3E6", "E8E2D0"]), 0.8))
    B.box((0, KF + 1.38, 2.22), (2.5, 0.25, 0.02), kit.mat("6B4A30", 0.6))
    for k in range(5):                                                                  # cable bundles hanging at the side
        B.cyl((1.15, KF + 1.0 + k * 0.08, 1.8), 0.012, 0.9, kit.mat(["1C1D20", "D9D6CE", "1C1D20", "C0392B", "1C1D20"][k], 0.5), 6)
    # rolled shutter box and a blank lit board above the kiosk (no text)
    B.box((0, KF - 0.08, KZ + 0.18), (2.7, 0.3, 0.32), kit.mat("6E6A64", 0.5, 0.5))
    for k in range(5):
        B.box((0, KF - 0.235, KZ + 0.06 + k * 0.06), (2.68, 0.01, 0.012), kit.mat("4E4A44", 0.5, 0.5))
    B.box((0, KF - 0.05, KZ + 0.75), (2.8, 0.1, 0.7), kit.mat("1F3A5A", 0.5))
    B.box((0, KF - 0.11, KZ + 0.42), (2.7, 0.03, 0.03), kit.glow("BFE3FF", 3.0))
    # the counter: a laminate front, a glossy black glass-look top, trays of parts, a magnifier lamp
    B.box((0, KF + 0.05, 0.52), (2.6, 0.4, 1.04), kit.mat("3A3F46", 0.45))
    for k in range(6):
        B.box((-1.08 + k * 0.43, KF - 0.155, 0.52), (0.012, 0.01, 0.95), kit.mat("23272C", 0.5))
    B.box((0, KF + 0.02, 1.052), (2.66, 0.48, 0.03), kit.mat("1A1E24", 0.32, coat=0.15))
    B.box((0.75, KF + 0.12, 1.08), (0.32, 0.22, 0.025), kit.mat("2F4F6F", 0.5))         # a parts tray
    for k in range(18):
        B.box((0.62 + (k % 6) * 0.05, KF + 0.05 + (k // 6) * 0.06, 1.1), (0.025, 0.035, 0.008),
              kit.mat(rng.choice(["C8CDD2", "1C1D20", "1E9E5A", "C9A23A"]), 0.4, 0.5))
    for k in range(6):                                                                  # screwdrivers in a row
        B.cyl((-0.7 + k * 0.035, KF + 0.12, 1.075), 0.008, 0.15, kit.mat(["C0392B", "2E6DA4", "E8C440", "1E9E5A", "C0392B", "1C1D20"][k], 0.4),
              8, rot=(math.pi / 2, 0, 0))
    B.cyl((1.05, KF + 0.15, 1.08), 0.08, 0.03, iron, 16)                                # magnifier lamp
    B.cyl((1.05, KF + 0.15, 1.3), 0.012, 0.45, iron, 8)
    B.cyl((0.9, KF + 0.02, 1.48), 0.012, 0.35, iron, 8, rot=(0, -1.0, 0))
    B.cyl((0.74, KF - 0.02, 1.42), 0.11, 0.03, iron, 20, rot=(0.3, 0, 0))
    B.cyl((0.74, KF - 0.035, 1.415), 0.085, 0.01, kit.glow("F4F8FF", 4.0), 20, rot=(0.3, 0, 0))
    point("magnifier", (0.74, KF - 0.05, 1.36), 6, "EEF4FF", 0.05)
    # ---- the cracked phone (the hero prop of this place)
    B.box((PX, PY, PZ), (0.085, 0.17, 0.012), black_plastic, rz=-0.12)
    B.box((PX, PY, PZ + 0.0065), (0.077, 0.16, 0.001), kit.glow("A9C4E0", 1.1), rz=-0.12)
    crack_rng = random.Random(1515)
    cx0, cy0 = PX + 0.012, PY + 0.035
    for k in range(14):
        a = k * 2 * math.pi / 14 + crack_rng.uniform(-0.2, 0.2)
        ln = crack_rng.uniform(0.03, 0.09)
        mx, my = cx0 + math.cos(a) * ln / 2, cy0 + math.sin(a) * ln / 2
        if abs(mx - PX) < 0.036 and abs(my - PY) < 0.075:
            B.box((mx, my, PZ + 0.0075), (ln, 0.0016, 0.0008), kit.mat("0E1218", 0.3) if k % 3 else kit.mat("F4F8FF", 0.3, emit=1.2), rz=a)
    for r_ in (0.012, 0.026):                                                           # the spider-web rings
        for k in range(10):
            a = k * 2 * math.pi / 10
            B.box((cx0 + math.cos(a) * r_, cy0 + math.sin(a) * r_, PZ + 0.0078), (r_ * 0.7, 0.0012, 0.0008), kit.mat("0E1218", 0.3),
                  rz=a + math.pi / 2)
    # ---- the street: a shuttered shop on the left, a lit sweet shop on the right, a pole, a scooter
    for k in range(34):                                                                 # left: a rolled-down shutter
        B.box((-3.2, KF - 0.02, 0.05 + k * 0.075), (2.8, 0.04, 0.05), kit.mat("6E7377" if k % 2 else "5E6367", 0.45, 0.6))
    B.box((-3.2, KF - 0.04, 0.03), (2.9, 0.06, 0.06), iron)
    kit.plane((3.25, KF + 0.6, 1.3), (2.6, 2.4), kit.glow("FFC98A", 1.0), rot=(math.pi / 2, 0, 0))   # right: the sweet shop's glow
    kit.cube((3.25, KF + 0.0, 0.5), (2.6, 0.5, 1.0), kit.mat("D9D6CE", 0.4))
    for k in range(5):                                                                  # trays of sweets behind its glass
        for j in range(8):
            B.ball((2.2 + j * 0.3, KF - 0.05 + (k % 2) * 0.08, 0.95 + k * 0.08), 0.045,
                   kit.mat(["E8C9A0", "F2A65A", "F4F1EA", "C97A4A", "E3B04B"][(k + j) % 5], 0.6), 1)
    kit.cube((3.25, KF - 0.02, 2.0), (2.6, 0.04, 0.03), kit.glow("FFE3B5", 6.0))
    for side, x0 in ((-1, -5.8), (1, 1.6)):                                             # upper-floor windows
        for fl in (3.6, 6.2):
            for k in range(3):
                lit = (k + int(fl)) % 2 == 0
                wx = x0 + 0.7 + k * 1.4
                B.box((wx, KF - 0.01, fl), (0.8, 0.02, 1.1), kit.glow("FFD9A0", 2.0) if lit else kit.mat("1A1E28", 0.2))
                B.box((wx, KF - 0.02, fl), (0.9, 0.03, 1.2), kit.mat("E9E6DE", 0.6))
                for b in range(4):
                    B.box((wx - 0.3 + b * 0.2, KF - 0.05, fl), (0.015, 0.015, 1.1), iron)
    B.box((-2.0, KF - 0.35, 4.8), (0.8, 0.45, 0.55), kit.mat("D9D6CE", 0.5))           # an AC box on the facade
    B.cyl((-2.3, -0.6, 3.5), 0.09, 7.0, kit.mat("6F7579", 0.5, 0.6), 12)                # electric pole
    B.box((-2.3, -0.6, 6.6), (1.2, 0.08, 0.08), iron)
    dress.overhead(-2.3, 6.0, -0.6, 6.4, "cables", sag=0.8, y1=KF, seed=31)
    dress.overhead(-6.0, 6.0, 0.5, 6.0, "cables", sag=0.9, seed=32)
    dress.overhead(-2.3, -6.0, -0.6, 6.5, "cables", sag=0.7, y1=KF, seed=33)
    sc_m, tyre = kit.mat("8E2F2F", 0.3, coat=0.6), kit.mat("151515", 0.85)               # a parked scooter
    SX, SY = 2.55, 0.9
    B.box((SX, SY, 0.5), (0.36, 1.2, 0.4), sc_m)
    B.box((SX, SY + 0.15, 0.8), (0.34, 0.6, 0.12), kit.mat("1C1D20", 0.6))
    B.box((SX, SY - 0.55, 0.85), (0.3, 0.15, 0.7), sc_m, rot=(0.25, 0, 0))
    B.box((SX, SY - 0.68, 1.22), (0.65, 0.04, 0.04), iron)
    for wy in (SY - 0.55, SY + 0.5):
        B.cyl((SX, wy, 0.22), 0.22, 0.12, tyre, 18, rot=(0, math.pi / 2, 0))
    dress.floor((-5.0, 5.0, -3.0, 2.2), "street", n=7, keep=[(KB[0], KB[1], 1.1), (-0.3, -2.0, 1.5), (SX, SY, 0.9), (0.6, 0.0, 1.0)], seed=34)
    dress.near((-1.9, -1.6, 0), "crates", rz=0.3, seed=35)
    dress.flush("kiosk_dressing")
    B.flush("kiosk")
    # the two coins (the last ₹1,000 of oops) on the counter: they slide to the repairman
    kcoins = []
    for k in range(N_REPAIR):
        p0 = Vector((0.16 + k * 0.13, KF - 0.06, 1.07 + 0.0073))
        c = kit.coin(tuple(p0), 0.058)
        f0 = F(11.05) + k * 4
        kit.key(c, "location", f0, p0)
        kit.key(c, "location", f0 + 12, p0 + Vector((0.16, 0.08, 0)))                # across to the repairman's side
        kcoins.append(c)
    # light: the kiosk's cold tube and a warm bulb, the sodium streetlight, the sweet shop's glow
    kit.area("kiosk_tube", (0, KF + 0.45, KZ - 0.1), (KB[0], KB[1], 1.0), 220, "E6F2FF", 1.2)
    B.box((0, KF + 0.4, KZ - 0.05), (1.2, 0.05, 0.04), kit.glow("EAF6FF", 5.0))
    B.flush("kiosk_tube")
    B.ball((-0.85, KF + 0.8, 2.2), 0.05, kit.glow("FFC46B", 18), 1)
    B.flush("kiosk_bulb")
    point("bulb", (-0.85, KF + 0.8, 2.15), 45, "FFB866", 0.05)
    point("street_lamp", (-2.1, -0.2, 5.6), 700, "FFAE5E", 0.3)
    B.cyl((-2.05, -0.3, 5.75), 0.14, 0.08, kit.glow("FFC982", 12), 12)
    B.box((-2.18, -0.45, 5.8), (0.03, 0.4, 0.03), iron)
    B.flush("lamp")
    kit.area("sweet_glow", (3.2, KF - 0.4, 1.5), (KB[0] + 1.0, KB[1] - 0.4, 1.0), 160, "FFC98A", 2.0)
    real.lights(hero=(KB[0], KB[1], 1.1), power=0.22)
    kb = hero((KB[0], KB[1], 0), rz=0.35)
    kb.pose(1, F(10.9), bob=0.4, lean=0.15)
    kb.pose(F(10.9), FRAMES, bob=0.25, lean=-0.25, squash=0.03)
    for t, m in ((0, "worried"), (8.55, "worried"), (9.6, "shocked"), (10.9, "sad"), (12.0, "worried")):
        kb.mood(m, F(t))
    kb.finish(FRAMES)
    rep = Buddy(loc=(0.5, KF + 0.85, 0.4), metal="silver", scale=SC, rz=-0.3, seed=11)
    rep.pose(1, FRAMES, bob=0.4, lean=0.1, point=0.3)
    for t, m in ((0, "bored"), (9.6, "determined"), (11.2, "happy")):
        rep.mood(m, F(t))
    rep.finish(FRAMES)


# =====================================================================================
# PLACE 3: THE CHAI STALL (bright morning, day 24: the trip invite)
# =====================================================================================
CB = (-1.0, 1.5)                           # Buddy
FB = (0.0, 1.72)                           # his friend (silver, beanie): holds the phone out on his open side
with D.place("chai", exposure=-0.15):
    kit.night_sky(top="4F84CF", mid="9CC0EA", horizon="EADBC4", strength=1.1, light=0.5)
    kit.plane((0, 0.0, 0), (34, 34), real.concrete("8C8273", wet=0.0, scale=1.2))
    B.box((0, 3.2, 0.05), (14, 1.2, 0.1), real.concrete("756C60", scale=1.0))           # the raised strip by the wall
    # compound wall behind with faded painted panels (no text) and a coping
    kit.cube((0, 4.3, 1.15), (16, 0.25, 2.3), real.plaster("D9C9A8", stain=0.9))
    B.box((0, 4.15, 2.33), (16, 0.38, 0.08), kit.mat("9A9284", 0.8))
    for x, c in ((-4.2, "B8574A"), (-2.6, "6F8FA8"), (3.4, "C9A15A"), (5.2, "7FA07A")):
        B.box((x, 4.16, 1.25), (1.4, 0.01, 0.9), kit.mat(c, 0.95, bump=0.3, scale=40))
    # the city beyond the wall: low buildings and water tanks in the morning haze
    dress.backdrop(12.0, width=60, rows=2, night=False, scale=0.3, seed=41)
    # the neem tree: trunk, branches and a canopy that throws dappled sun
    bark = kit.mat("5A4A3A", 0.9, bump=0.6, scale=30)
    B.cyl((-2.6, 3.7, 1.9), 0.2, 3.8, bark, 12, r2=0.15)
    for a, l in ((0.6, 1.8), (-0.4, 1.6), (1.4, 1.4)):
        B.cyl((-2.6 + math.sin(a) * l / 2, 3.7, 3.4 + math.cos(a) * l / 2), 0.07, l, bark, 8, rot=(0, a, 0))
    trng = random.Random(24)
    leaf = [kit.mat(c, 0.6) for c in ("3F6F2E", "4E7F36", "355F28")]
    for k in range(70):
        B.ball((trng.uniform(-4.6, 0.2), trng.uniform(2.4, 5.0), trng.uniform(3.4, 5.2)), trng.uniform(0.3, 0.6),
               trng.choice(leaf), 2, squash=(1, 1, 0.7))
    # the stall: a wooden counter with a steel top, a stove and a big kettle, glasses, jars, a tarp roof
    sw = real.wood("7A5A3A", 0.6)
    B.box((0.3, 2.75, 0.47), (2.4, 0.6, 0.94), sw)
    for k in range(8):
        B.box((-0.85 + k * 0.33, 2.44, 0.47), (0.012, 0.01, 0.9), kit.mat("4A321E", 0.7))
    B.box((0.3, 2.75, 0.955), (2.46, 0.64, 0.03), kit.mat("A9AEB3", 0.3, 0.9))
    B.box((1.05, 2.85, 1.03), (0.42, 0.36, 0.12), black_plastic)                         # the stove
    B.cyl((1.05, 2.85, 1.095), 0.1, 0.01, kit.glow("6FA8FF", 3.0), 16)                   # the blue flame ring
    B.cyl((1.05, 2.85, 1.23), 0.17, 0.26, alu, 22, r2=0.13)                              # the big kettle
    B.cyl((1.05, 2.85, 1.37), 0.1, 0.03, alu, 18)
    B.ball((1.05, 2.85, 1.4), 0.025, iron, 1)
    B.cyl((0.85, 2.85, 1.3), 0.022, 0.22, alu, 8, rot=(0, -0.9, 0))                      # spout
    B.box((1.05, 2.85, 1.45), (0.24, 0.015, 0.015), iron)                                 # handle
    B.cyl((0.6, 2.95, 1.05), 0.12, 0.16, steel, 20)                                       # the milk pot
    B.cyl((0.6, 2.95, 1.13), 0.11, 0.004, kit.mat("E9D8C0", 0.3), 20)
    B.box((0.05, 2.62, 0.98), (0.5, 0.3, 0.02), steel)                                    # tray of glasses
    gl = kit.mat("D8E4E8", 0.05, coat=1.0)
    chai_m = kit.mat("A56A38", 0.25)
    for k in range(10):
        gx, gy = -0.15 + (k % 5) * 0.1, 2.55 + (k // 5) * 0.13
        B.cyl((gx, gy, 1.035), 0.03, 0.09, gl, 12, r2=0.025)
        if k % 3:
            B.cyl((gx, gy, 1.03), 0.027, 0.06, chai_m, 12, r2=0.023)
    for k, c in enumerate(("C98A4A", "E8C9A0", "8A4A2A", "D9A441")):                     # biscuit jars
        jx = -0.75 + k * 0.17
        B.cyl((jx, 2.9, 1.1), 0.075, 0.26, gl, 16)
        B.cyl((jx, 2.9, 1.07), 0.068, 0.18, kit.mat(c, 0.7), 16)
        B.cyl((jx, 2.9, 1.25), 0.07, 0.04, kit.mat(["C0392B", "2E6DA4", "1E9E5A", "C0392B"][k], 0.4), 16)
    tarp = kit.mat("2E6DA4", 0.85, bump=0.3, scale=30)
    B.box((0.3, 2.65, 2.38), (3.3, 1.9, 0.015), tarp, rot=(-0.14, 0, 0))
    bamboo = kit.mat("B9975A", 0.6)
    for x in (-1.3, 1.9):
        for y in (1.8, 3.5):
            B.cyl((x, y, 1.2), 0.035, 2.4 if y < 3 else 2.65, bamboo, 8)
    for k in range(6):                                                                     # snack packet strips (blank)
        sx = -1.0 + k * 0.5
        for j in range(5):
            B.box((sx, 1.75, 2.15 - j * 0.14), (0.1, 0.01, 0.12), kit.mat(trng.choice(["E8423C", "F2B632", "2E6DA4", "1E9E5A", "E67E22", "8E44AD"]), 0.35, coat=0.6))
        B.cyl((sx, 1.75, 2.0), 0.003, 0.75, iron, 4)
    # the bench, a bicycle, crates, a dustbin
    B.box((-1.5, 2.1, 0.42), (1.3, 0.32, 0.05), real.wood("6B4A30", 0.6))
    for x in (-2.05, -0.95):
        B.box((x, 2.1, 0.2), (0.05, 0.28, 0.4), real.wood("5A3A22", 0.6))
    BX_, BY_ = 2.5, 2.4
    for wy in (BY_ - 0.5, BY_ + 0.5):
        B.cyl((BX_, wy, 0.33), 0.32, 0.03, tyre, 24, rot=(0, math.pi / 2, 0))
        B.cyl((BX_, wy, 0.33), 0.04, 0.06, steel, 10, rot=(0, math.pi / 2, 0))
    B.cyl((BX_, BY_, 0.55), 0.02, 1.0, kit.mat("1F3A5A", 0.4, 0.5), 8, rot=(math.pi / 2, 0, 0))
    B.cyl((BX_, BY_ - 0.2, 0.75), 0.02, 0.6, kit.mat("1F3A5A", 0.4, 0.5), 8, rot=(0.5, 0, 0))
    B.box((BX_, BY_ + 0.25, 0.95), (0.1, 0.22, 0.05), black_plastic)
    B.box((BX_, BY_ - 0.45, 1.0), (0.55, 0.03, 0.03), iron)
    B.cyl((3.4, 3.0, 0.4), 0.25, 0.8, kit.mat("2E6B4E", 0.5), 16)                         # a green dustbin
    B.cyl((3.6, 4.0, 4.0), 0.1, 8.0, kit.mat("8A8478", 0.6), 10)                          # electric pole
    B.box((3.6, 4.0, 7.6), (1.4, 0.1, 0.1), iron)
    dress.overhead(-8.0, 3.6, 4.0, 7.4, "cables", sag=0.9, seed=42)
    dress.overhead(3.6, 9.0, 4.0, 7.4, "cables", sag=0.6, y1=1.0, seed=43)
    dress.floor((-4.5, 4.5, 2.7, 3.7), "street", n=5, keep=[(0.3, 2.75, 1.4)], seed=44)
    dress.near((-3.3, -0.4, 0), "crates", rz=-0.3, seed=45)
    dress.flush("chai_dressing")
    B.flush("chai")
    # light: a warm low morning sun through the neem, the blue sky, a little bounce
    sun("chai_sun", (0.45, 0.55, -0.6), 5.5, "FFE2B0", 1.2)
    kit.area("bounce", (0.2, -2.5, 0.6), (0.0, 1.6, 1.0), 120, "FFE9CF", 3.0)
    real.lights(hero=(-0.5, 1.6, 1.1), power=0.16)
    cb = hero((CB[0], CB[1], 0), rz=0.5)
    cb.pose(1, F(14.9), bob=0.7)
    cb.pose(F(14.9), F(17.6), bob=0.3, lean=0.15)
    cb.pose(F(17.6), FRAMES, bob=0.6, wave=0.6, lean=-0.1)
    for t, m in ((0, "happy"), (12.65, "grin"), (14.9, "happy"), (16.1, "worried"), (17.6, "determined"), (18.4, "smug")):
        cb.mood(m, F(t))
    cb.finish(FRAMES)
    fr = Buddy(loc=(FB[0], FB[1], 0), metal="silver", hat="beanie", scale=SC, rz=-0.4, seed=21)
    ph = [attach(fr.arms[1], (0.0, -0.2, -0.85), (0.22, 0.03, 0.4), black_plastic),             # the trip photo:
          attach(fr.arms[1], (0.0, -0.217, -0.85), (0.2, 0.004, 0.37), kit.glow("8FC6F0", 1.6)),   # sky,
          attach(fr.arms[1], (0.0, -0.221, -0.94), (0.2, 0.004, 0.16), kit.glow("4E8A5A", 1.4)),   # green hills,
          attach(fr.arms[1], (0.04, -0.224, -0.76), (0.08, 0.004, 0.08), kit.glow("F4F8FF", 1.8))]  # a white peak
    fr.pose(1, F(17.6), bob=0.7, hold=0.95)
    fr.pose(F(17.6), FRAMES, bob=0.5, hold=0.4)
    for t, m in ((0, "grin"), (12.65, "grin"), (16.1, "happy"), (17.6, "sad"), (18.3, "happy")):
        fr.mood(m, F(t))
    fr.finish(FRAMES)


# ---------------------------------------------------------------- shots (cut on the story's beats)
D.hook(0.0, 0.6, 1.2)
D.shot(0.0, 2.35, "home", hb, size="medium", angle="eye", move="dolly_in", open="reveal", frame="left", yaw=-14,
       note="hook: the claim, Buddy by his study table")
D.shot(2.35, 3.9, "home", hb, size="wide", angle="high", move="crane_down", amount=0.5,
       pos=(1.55, -2.55, 2.35), look=(-0.3, 2.6, 0.95), lens=17, note="his room, his month's money")
D.shot(3.9, 5.3, "home", (STX, STY, STZ + 0.09), size="close", angle="high", move="dolly_in", amount=0.4,
       pos=(STX + 0.12, STY - 0.75, 1.25), look=(STX + 0.07, STY, STZ + 0.07), focus=(STX, STY - 0.02, STZ + 0.08), lens=45,
       note="the oops money: three coins")
D.shot(5.3, 6.95, "home", hb, size="full", angle="low", move="arc_left", amount=0.5, yaw=-22, frame="left",
       note="day 8: the birthday gift")
D.shot(6.95, 8.55, "home", (STX, STY, STZ + 0.09), size="close", angle="eye", move="static",
       pos=(STX + 0.55, STY - 0.55, 0.92), look=(STX - 0.05, STY, STZ + 0.12), focus=(STX + 0.05, STY - 0.02, STZ + 0.08), lens=40,
       note="one coin goes on the gift")
D.shot(8.55, 10.9, "kiosk", kb, size="full", angle="eye", move="crane_down", amount=0.6, into="whip_left", yaw=-12,
       note="day 15: the repair kiosk at night (re-hook)")
D.shot(10.9, 12.65, "kiosk", (PX, PY, PZ), size="close", angle="top", move="dolly_in", amount=0.3,
       pos=(PX + 0.2, PY - 0.25, PZ + 0.88), look=(PX + 0.2, PY + 0.07, PZ), focus=(PX + 0.08, PY, PZ), lens=32,
       note="the cracked screen; the last two coins go")
D.shot(12.65, 14.9, "chai", cb, size="full", angle="eye", move="truck_right", amount=0.5, into="defocus",
       pos=(-0.1, -2.6, 1.3), look=(-0.6, 2.0, 1.1), lens=28,
       note="day 24: the chai stall, the invite")
D.shot(14.9, 16.1, "chai", fr, size="medium", angle="ots", move="dolly_in", amount=0.3,
       pos=(-0.85, -0.45, 1.2), look=(FB[0] + 0.5, FB[1], 1.0), lens=30,
       note="Buddy's shoulder at the edge: the trip photo and its price")
D.shot(16.1, 17.6, "chai", cb, size="ecu", angle="eye", move="static", yaw=-10,
       note="peak: does he go?")
D.shot(17.6, 18.95, "chai", cb, size="medium", angle="low", move="static", into="smash", yaw=-25, frame="right",
       note="the choice: next month")
D.shot(18.95, 21.35, "home", hb, size="full", angle="low", move="arc_left", amount=0.5, into="defocus",
       pos=(0.9, 0.3, 0.75), look=(-0.1, 2.9, 1.05), lens=24,
       note="day 30: made it, the stand empty")
D.shot(21.35, DUR, "home", hb, size="medium", angle="eye", move="static", frame="left", yaw=-14,
       note="loop: the opening framing again")
D.flash(18.95, 0.5)
D.finish()


# ---------------------------------------------------------------- text (every string is in meta.json)
ov = Overlay(S)
# the hook: slammed on the three hits
ov.text("THE SMARTEST", "line", 1, F(2.35), y=0.14)
ov.text("BUDGET LINE?", "line", F(0.6), F(2.35), y=0.225, pop="slam")
ov.text("'OOPS.'", "hero", F(1.2), F(2.35), y=0.33, hi="'OOPS.'", pop="slam")
# day 1: the month and the oops line
ov.text("₹12,000 for the month", "line", F(2.35), F(5.3), y=0.15, hi="₹12,000")
ov.text("food, travel, bills", "label", F(2.8), F(5.3), y=0.235)
ov.text("Oops: ₹1,500", "line", F(3.9), F(6.95), y=0.33, hi="₹1,500", pop="slam")
# day 8: the gift
ov.text("Day 8: friend's birthday", "label", F(5.3), F(8.55), y=0.15)
ov.text("Gift: ₹500", "line", F(5.9), F(8.55), y=0.235, hi="₹500")
ov.text("Oops: ₹1,000", "line", F(6.95), F(10.9), y=0.33, hi="₹1,000", pop="slam")
# day 15: the screen
ov.text("Day 15: screen cracks", "label", F(8.55), F(12.65), y=0.15)
ov.text("Repair: ₹1,000", "line", F(9.3), F(12.65), y=0.235, hi="₹1,000")
ov.text("Oops: ₹0", "line", F(10.9), F(14.7), y=0.33, hi="₹0", pop="slam")
# day 24: the trip
ov.text("Day 24: weekend trip", "label", F(12.65), F(16.1), y=0.15)
ov.text("His share: ₹2,000", "line", F(14.0), F(17.6), y=0.235, hi="₹2,000")
ov.text("from food money?", "label", F(14.7), F(17.6), y=0.33)
ov.text("Does he go?", "line", F(16.1), F(17.6), y=0.15, hi="go?", pop="slam")
# the choice and day 30
ov.text("'Next month.'", "line", F(17.6), F(19.6), y=0.15, hi="Next", pop="slam")
ov.text("Day 30: made it", "line", F(18.95), F(21.35), y=0.235, hi="made")
ov.text("thanks to 'oops'", "label", F(19.8), F(22.9), y=0.32, hi="'oops'")
# the question and the follow
ov.text("How many days", "line", F(21.35), None, y=0.15)
ov.text("would YOU last?", "line", F(21.7), None, y=0.235, hi="YOU", pop="slam")
ov.text("Follow RXT", "label", F(23.0), None, y=0.33, hi="RXT")
ov.text("for better financial health", "label", F(23.3), None, y=0.40)

render.run(S, ov, render.cli())
