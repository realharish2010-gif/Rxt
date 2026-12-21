"""Time traveller: Mr. Fino runs in from 2006, thinks Arjun (who never opens a wallet) is rich,
watches his taps, and learns the catch on the 18th. Inked Cutout Diorama, run opening.

python reels_blender.py run <folder> -- --check 1,40,150,330 --out test
"""
import os, sys, math, random
SKILL = os.environ.get("STYLE_SKILL", os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, SKILL)
import bpy
from mathutils import Vector
import kit, render, film, inked, dress
from typography import Overlay

FRAMES = 720                    # 24.0 s
F = film.Director.frame
kit.reset(seed=2006)
S = render.setup(frames=FRAMES)
inked.look()
D = film.Director(S, FRAMES)
OPEN = inked.opening()          # this Reel: "run"

# ------------------------------------------------------------------ materials and shared pieces
BRASS = inked._noise_mat("brass", "A8743A", 0.32, metal=0.85, var=0.04)
INK = inked._noise_mat("inkdark", "1E1A20", 0.5, var=0.0)
CREAM = inked.ceramic("F4EAD2")


def mr_fino(loc, time, seed=1):
    """Mr. Fino, the same in every place."""
    return inked.Cutout("fino", loc, look=inked.MR_FINO, time=time, seed=seed)


ARJUN_LOOK = dict(hair="quiff", hair_col="#1E1A1C", outfit="tshirt", outfit_col="#D9A23A",
                  accent_col="#7A3E22", shoe_col="#2C3C70", glasses=True)


def arjun(loc, time, seed=4):
    """Arjun, the same in every place: mustard tee, glasses, quiff."""
    return inked.Cutout("arjun", loc, look=ARJUN_LOOK, time=time, seed=seed)


def phone_in_hand(c, name, glow=2.2):
    """A small 3D phone in the cutout's screen-left 'hold' hand (parented to its card, so it turns
    with the drawing). Returns the screen material so its glow can pulse (the buzz)."""
    mpp = c.mpp
    x = (550 - 700) * 0.8 * mpp
    z = (1990 - 990) * 0.8 * mpp
    body = inked.box((0, 0, 0), (0.085, 0.014, 0.16), INK, bevel=0.2)
    scr = inked._noise_mat(f"phone_scr_{name}", "BFE3FF", 0.2, var=0.0, emit="BFE3FF", estr=glow)
    s = inked.box((0, -0.009, 0.004), (0.07, 0.004, 0.135), scr, bevel=0.2)
    for o in (body, s):
        loc = Vector(o.location)
        o.parent = c.card
        o.location = loc + Vector((x, -0.05, z))
    return scr


def pulse(mat, frames, base=2.2, peak=9.0):
    """The phone lights up hard for a few frames on each buzz (the clue he never checks)."""
    n = mat.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"]
    n.default_value = base; n.keyframe_insert("default_value", frame=1)
    for f in frames:
        for k, v in ((f - 1, base), (f, peak), (f + 3, base), (f + 5, peak * 0.8), (f + 8, base)):
            n.default_value = v; n.keyframe_insert("default_value", frame=k)


def qr_stand(loc, rz=0.0, seed=1):
    """A generic pay-by-scan stand: a little easel with a black-and-white square pattern (no brand)."""
    rng = random.Random(seed)
    parts = [inked.box((0, 0.03, 0.14), (0.2, 0.02, 0.28), inked.paint("F4F0E6", 0.5), bevel=0.15),
             inked.box((0, 0.1, 0.1), (0.16, 0.02, 0.2), inked.paint("2E6B4F"), bevel=0.15, rot=(0.5, 0, 0))]
    blk = inked.paint("1E1A20", 0.5)
    for i in range(6):
        for j in range(6):
            if (i in (0, 5) and j in (0, 5)) or rng.random() < 0.45:
                parts.append(inked.box((-0.075 + i * 0.03, 0.018, 0.075 + j * 0.03), (0.026, 0.006, 0.026), blk, bevel=0.1, seg=1))
    return inked.pivot(parts, loc, rz)


def pocket_watch(loc, R=1.3, glow=0.0, name="watch"):
    """The giant brass pocket watch (Fino's time machine): dial facing -y, ticks, hands that spin
    backwards, crown and bow on top. Returns (root, hands)."""
    dial = (inked._noise_mat(f"dial_{name}", "F4EAD2", 0.3, var=0.02, emit="FFE9B8", estr=glow)
            if glow else CREAM)
    parts = [inked.cyl((0, 0, 0), R, 0.34, BRASS, verts=64, rot=(math.pi / 2, 0, 0), bevel=0.3),
             inked.cyl((0, -0.16, 0), R * 0.86, 0.05, dial, verts=64, rot=(math.pi / 2, 0, 0), bevel=0.2),
             inked.torus((0, -0.18, 0), R * 0.9, 0.06, BRASS, rot=(math.pi / 2, 0, 0), maj=64),
             inked.cyl((0, 0, R + 0.12), 0.16, 0.26, BRASS, verts=24),
             inked.torus((0, 0, R + 0.42), 0.26, 0.05, BRASS, rot=(math.pi / 2, 0, 0)),
             inked.ball((0, -0.22, 0), 0.07, BRASS)]
    for k in range(12):
        a = k * math.pi / 6
        big = k % 3 == 0
        parts.append(inked.box((math.sin(a) * R * 0.74, -0.2, math.cos(a) * R * 0.74),
                               (0.06 if big else 0.035, 0.02, 0.2 if big else 0.12), INK, bevel=0.2, seg=1, rot=(0, a, 0)))
    for k in range(4):                                     # a little inner ring of dots
        a = k * math.pi / 2 + math.pi / 4
        parts.append(inked.ball((math.sin(a) * R * 0.45, -0.2, math.cos(a) * R * 0.45), 0.035, inked.paint("B5283A")))
    root = kit.empty(loc, name)
    for p in parts:
        if p.parent is None:
            p.parent = root
    hands = []
    for L, w in ((R * 0.5, 0.07), (R * 0.72, 0.045)):
        h = kit.empty((0, -0.23, 0), f"{name}_hand"); h.parent = root
        b = inked.box((0, 0, L / 2 - 0.05), (w, 0.02, L), INK, bevel=0.3, seg=1); b.parent = h
        b.location = (0, 0, L / 2 - 0.05)
        hands.append(h)
    return root, hands


def spin_hands(hands, f0, f1, rate=(-0.25, -0.9)):
    for h, r in zip(hands, rate):
        for f in (f0, f1):
            h.rotation_euler = (0, r * (f - f0), 0); h.keyframe_insert("rotation_euler", frame=f)
        for fc in inked._fcurves(h.animation_data.action):
            for kp in fc.keyframe_points:
                kp.interpolation = "LINEAR"


def auto_rickshaw(loc, rz=0.0):
    """A detailed three-wheeler (bottle green and butter yellow, black canvas hood, chrome trim,
    glowing headlamp, tread tyres, a passenger bench and the driver's handlebar). Faces +x."""
    G = inked.car_paint("2E6B4F"); Y = inked.car_paint("F0C845"); CH = inked.chrome(); R = inked.rubber()
    HOOD = inked.fabric("221E22"); SEAT = inked.fabric("7A2A2A"); DK = inked._noise_mat("autodark", "2A2228", 0.6, var=0.0)
    LAMP = inked.glass_glow("FFF1C8", 7.0); TAIL = inked._noise_mat("autotail", "C81E28", 0.2, var=0.0, emit="FF3020", estr=3.0)
    P = []
    a = P.append
    a(inked.box((0.0, 0, 0.42), (2.5, 1.3, 0.14), DK, bevel=0.2))                 # floor pan
    a(inked.box((1.05, 0, 0.95), (0.42, 1.0, 1.05), G, bevel=0.35, seg=5))         # front cowl
    a(inked.box((1.28, 0, 0.62), (0.3, 0.55, 0.5), G, bevel=0.4, seg=4))           # nose
    a(inked.box((1.0, 0, 1.48), (0.06, 1.08, 0.55), inked.glass(), bevel=0.1, rot=(0, -0.12, 0)))   # windscreen
    a(inked.box((-0.55, 0, 0.78), (1.3, 1.36, 0.6), G, bevel=0.25, seg=4))         # rear tub
    a(inked.box((-0.55, 0, 0.56), (1.32, 1.38, 0.16), Y, bevel=0.3))               # yellow belt line
    a(inked.box((1.05, 0, 0.56), (0.46, 1.04, 0.14), Y, bevel=0.3))
    a(inked.box((-0.45, 0, 1.12), (0.7, 1.1, 0.16), SEAT, bevel=0.4, seg=4))       # passenger bench
    a(inked.box((-0.85, 0, 1.45), (0.14, 1.1, 0.6), SEAT, bevel=0.4, seg=4))
    a(inked.box((0.45, 0, 1.06), (0.36, 0.45, 0.12), SEAT, bevel=0.4))             # driver seat
    hood = inked.box((0.05, 0, 2.12), (2.15, 1.42, 0.16), HOOD, bevel=0.45, seg=5); a(hood)   # canvas hood
    a(inked.box((-0.92, 0, 1.7), (0.18, 1.42, 0.85), HOOD, bevel=0.35, seg=4))      # hood back
    for x in (0.95, -0.15):                                                         # hood pillars
        for s in (-1, 1):
            a(inked.cyl((x, s * 0.66, 1.55), 0.025, 1.15, CH, verts=12))
    a(inked.box((0.1, 0.7, 2.0), (2.1, 0.04, 0.06), Y, bevel=0.4))                 # yellow hood trim
    a(inked.box((0.1, -0.7, 2.0), (2.1, 0.04, 0.06), Y, bevel=0.4))
    a(inked.cyl((0.78, 0, 1.38), 0.02, 0.7, CH, rot=(math.pi / 2, 0, 0), verts=12))  # handlebar
    for s in (-1, 1):
        a(inked.cyl((0.78, s * 0.36, 1.38), 0.035, 0.14, inked.rubber(), rot=(math.pi / 2, 0, 0), verts=12))
        a(inked.cyl((1.0, s * 0.58, 1.72), 0.012, 0.3, CH, verts=8))               # mirrors
        a(inked.cyl((1.0, s * 0.62, 1.88), 0.06, 0.02, CH, rot=(0, math.pi / 2, 0), verts=20))
        a(inked.cyl((-1.22, s * 0.55, 0.78), 0.05, 0.03, TAIL, rot=(0, math.pi / 2, 0), verts=20))
    a(inked.box((0.6, 0, 1.25), (0.16, 0.22, 0.14), DK, bevel=0.3))                 # fare meter box
    a(inked.ball((1.44, 0, 0.98), 0.12, CH, scale=(0.8, 1, 1)))                     # headlamp
    a(inked.cyl((1.53, 0, 0.98), 0.095, 0.03, LAMP, rot=(0, math.pi / 2, 0), verts=32))
    a(inked.torus((1.54, 0, 0.98), 0.1, 0.014, CH, rot=(0, math.pi / 2, 0)))
    a(inked.box((-1.24, 0, 0.5), (0.03, 0.4, 0.13), inked.paint("F4F0E6", 0.5), bevel=0.3))   # blank plate
    a(inked.cyl((-1.1, -0.45, 0.28), 0.04, 0.4, CH, rot=(0, math.pi / 2, 0), verts=14))       # exhaust
    a(inked.box((1.3, 0, 0.42), (0.5, 0.3, 0.06), G, bevel=0.3))                    # front mudguard
    wheels = []
    for (x, y, r) in ((1.35, 0.0, 0.25), (-0.65, 0.72, 0.27), (-0.65, -0.72, 0.27)):
        wheels += [inked.torus((x, y, r), r - 0.07, 0.07, R, rot=(math.pi / 2, 0, 0), maj=48, mn=12),
                   inked.cyl((x, y, r), r - 0.09, 0.1, CH, rot=(math.pi / 2, 0, 0), verts=28),
                   inked.ball((x, y + (0.06 if y >= 0 else -0.06), r), 0.05, inked.paint("B5283A"))]
        for k in range(10):                                                         # tread blocks
            t = k * math.pi / 5
            wheels.append(inked.box((x + math.cos(t) * (r - 0.005), y, r + math.sin(t) * (r - 0.005)),
                                    (0.04, 0.12, 0.025), R, bevel=0.3, seg=1, rot=(0, -t + math.pi / 2, 0)))
    for s in (-1, 1):
        a(inked.box((-0.65, s * 0.72, 0.58), (0.62, 0.16, 0.08), G, bevel=0.3))     # rear mudguards
    return inked.pivot(P + wheels, loc, rz)


def stall(loc, rz=0.0, cloth="B5532F", seed=3):
    """A fruit-and-snacks handcart stall with a striped awning, crates and jars."""
    rng = random.Random(seed)
    W = inked.dark_wood("8A5A34"); parts = []
    a = parts.append
    a(inked.box((0, 0, 0.55), (1.9, 0.8, 0.9), W, bevel=0.05))
    a(inked.box((0, 0, 1.03), (2.0, 0.9, 0.07), inked.dark_wood("6B4630"), bevel=0.1))
    for s in (-1, 1):
        a(inked.cyl((s * 0.92, -0.38, 1.6), 0.03, 1.2, W, verts=10))
        a(inked.cyl((s * 0.92, 0.38, 1.6), 0.03, 1.2, W, verts=10))
    for k in range(6):
        a(inked.box((-0.85 + k * 0.34, -0.1, 2.22), (0.34, 1.2, 0.06), inked.fabric(cloth if k % 2 == 0 else "F3E7D0"),
                    bevel=0.3, rot=(-0.25, 0, 0)))
    for s in (-1, 1):
        a(inked.torus((s * 0.7, -0.42, 0.3), 0.26, 0.05, inked.rubber(), rot=(math.pi / 2, 0, 0)))
    fruit = [("E8892E", 0.07), ("7DB24C", 0.07), ("C8323A", 0.06), ("F0C845", 0.065)]
    for i in range(4):
        x = -0.72 + i * 0.48
        a(inked.box((x, 0.0, 1.13), (0.42, 0.34, 0.14), inked.dark_wood("A0703C"), bevel=0.1))
        col, r = fruit[i]
        for j in range(7):
            a(inked.ball((x + rng.uniform(-0.15, 0.15), rng.uniform(-0.1, 0.1), 1.24 + rng.uniform(0, 0.06)), r, inked.paint(col, 0.5)))
    for k in range(3):
        a(inked.cyl((-0.6 + k * 0.25, 0.32, 1.28), 0.08, 0.36, inked.glass(), verts=16))
        a(inked.cyl((-0.6 + k * 0.25, 0.32, 1.48), 0.085, 0.04, inked.paint("B5283A"), verts=16))
    return inked.pivot(parts, loc, rz)


# ================================================================== PLACE 1: the lane (morning)
with D.place("lane", exposure=0.0):
    inked.sky("day"); inked.sun("day", az=-48); inked.ground("dirt")
    inked.pebbles(area=(-8, 5, -2.5, 3.5), n=200, seed=11); inked.clouds("day")
    inked.street(-30, 14, y=6.0, accent="B5532F", trim="7A3E22", seed=21)
    inked.street(-28, 16, y=13.0, accent="C98A3A", trim="7A3E22", seed=22)
    for x in (-18.5, -14.0):
        inked.tree((x, 5.0, 0), kind="column")
    dress.near((-12.5, 3.6, 0), "crates", seed=37)
    dress.floor((-20, -7, 2.8, 5.0), "street", seed=38)
    for x in (-10.5, -6.2, 6.8, 10.4):
        inked.tree((x, 5.0, 0), kind="round" if x > 0 else "column")
    inked.lantern((4.6, 3.6, 0)); inked.lantern((-4.2, 4.2, 0))
    stall((2.9, 1.8, 0), rz=0.0, seed=5)
    qr_stand((2.15, 1.42, 1.07), rz=0.25, seed=7)
    for x, y in ((-2.2, 4.4), (5.6, 4.2)):
        dress.near((x, y, 0), "crates", seed=31)
    dress.near((5.4, 0.6, 0), "plant", s=1.4, seed=32)
    dress.near((-10.5, -1.6, 0), "crates", seed=33)
    inked.pebbles(area=(-14, -6, -4.5, 1.0), n=160, seed=12)
    dress.floor((-7, 7, 2.6, 5.2), "street", keep=[(2.9, 1.8, 1.3)], seed=34)
    dress.overhead(-9, 9, 4.5, 4.3, "bunting", seed=35)
    dress.overhead(-9, 9, 2.8, 4.6, "cables", seed=36)
    dress.flush("lane_dress")
    # the time portal he burst out of (a glowing ring, off to the left)
    ring = inked.torus((-9.0, 1.2, 1.6), 1.5, 0.12, inked.glass_glow("9FD8FF", 6.0), rot=(math.pi / 2, 0, 0))
    ring2 = inked.torus((-9.0, 1.25, 1.6), 1.25, 0.05, inked.glass_glow("FFE3A0", 5.0), rot=(math.pi / 2, 0, 0))

    fino1 = mr_fino((-6.6, -0.2, 0), "day", seed=1)
    fino1.run(F(0.0), F(1.9), to=(-0.4, -0.2))
    inked.run_gravel(fino1, F(0.0), F(1.9))
    fino1.face(1, eyes="squeeze", mouth="wide", brows=8)
    fino1.face(F(2.0), eyes="surprised", mouth="small", brows=10, brow_up=20)
    fino1.gesture(F(2.0), "palm", "both")
    fino1.face(F(3.4), eyes="dot", mouth="small", brows=6, brow_up=10)
    fino1.gesture(F(3.4), "chin", "right")

    # the giant pocket watch rolls after him and rocks to a stop
    R = 1.3
    watch, hands = pocket_watch((-13, 1.6, R), R=R, name="watch_lane")
    xs = lambda k: -13 + 9.6 * inked.EASES["out"](min(1.0, max(0.0, (k - 1) / (F(2.3) - 1))))
    for k in range(1, F(3.2) + 1):
        x = xs(k)
        rock = 0.0 if k <= F(2.3) else 0.06 * math.exp(-(k - F(2.3)) / 6) * math.sin((k - F(2.3)) * 0.8)
        watch.location = (x, 1.6, R); watch.rotation_euler = (0, (x + 13) / R + rock, 0)
        watch.keyframe_insert("location", frame=k); watch.keyframe_insert("rotation_euler", frame=k)
    spin_hands(hands, 1, F(24))
    inked.dust(lambda f: Vector((xs(f) - 0.3, 1.2, 0.05)), F(0.0), F(2.3), every=2, size=2.2, seed=41)
    inked.gravel(lambda f: Vector((xs(f), 1.1, 0.05)), F(2.2), n=24, toward=(0.3, -1, 0), speed=2.6, seed=42)

    arjun1 = arjun((2.15, 0.85, 0), "day")
    phone1 = phone_in_hand(arjun1, "lane")
    arjun1.gesture(1, "hold", "left")
    arjun1.face(1, eyes="smug", mouth="smirk")
    pulse(phone1, [F(3.75)])

# ================================================================== PLACE 2: the café (warm interior)
with D.place("cafe", exposure=-0.15, bounds=((-3.9, -7.5, 0.1), (3.9, 2.9, 3.4))):
    inked.sky("interior_warm"); inked.sun("interior_warm", az=-40, power=2.6); inked.ground("floor")
    WALL = inked.plaster("EEDDBB"); RED = inked.paint("B5283A"); WOOD = inked.dark_wood("6B3A26")
    inked.box((0, 3.1, 2.75), (9, 0.2, 5.5), WALL)                                  # back wall
    inked.box((0, 3.0, 0.45), (9, 0.1, 0.9), RED)                                   # wainscot
    inked.box((0, 2.95, 3.55), (9, 0.12, 0.18), RED, bevel=0.2)                     # picture rail
    inked.box((-4.05, -1, 2.75), (0.2, 8.5, 5.5), WALL)                             # side walls
    inked.box((4.05, -1, 2.75), (0.2, 8.5, 5.5), WALL)
    for x in (-3.0, -1.0, 1.0, 3.0):                                                 # ceiling beams
        inked.box((x, -0.5, 4.3), (0.25, 7.2, 0.3), WOOD, bevel=0.1)
    for k in range(4):                                                               # framed prints up high
        inked.box((-2.9 + k * 1.9, 2.98, 4.1), (0.8, 0.05, 0.6), inked.paint(["1F3A6B", "C98A3A", "2E6B4F", "B5283A"][k]), bevel=0.1)
        inked.box((-2.9 + k * 1.9, 3.0, 4.1), (0.92, 0.04, 0.72), WOOD, bevel=0.1)
    # a window in the left wall onto the street outside
    inked.box((-3.93, 0.3, 1.75), (0.06, 1.6, 1.3), inked.glass_glow("FFE6B8", 1.6), bevel=0.05)
    for z in (1.08, 2.42):
        inked.box((-3.9, 0.3, z), (0.12, 1.75, 0.1), RED, bevel=0.2)
    # the counter, coffee machine, cake case, cups
    inked.box((0.6, 1.55, 0.55), (4.6, 0.8, 1.1), RED, bevel=0.04)
    inked.box((0.6, 1.5, 1.13), (4.8, 0.95, 0.07), WOOD, bevel=0.1)
    for k in range(6):
        inked.box((-1.4 + k * 0.8, 1.13, 0.55), (0.06, 0.04, 0.9), inked.paint("F3E7D0"), bevel=0.3)
    cm = [inked.box((1.9, 1.75, 1.5), (0.9, 0.55, 0.7), inked.chrome(), bevel=0.08),
          inked.box((1.9, 1.47, 1.72), (0.7, 0.04, 0.12), inked.paint("1E1A20"), bevel=0.2),
          inked.ball((1.62, 1.46, 1.72), 0.03, inked.glass_glow("7DFF9A", 5.0)),
          inked.box((1.9, 1.75, 1.92), (0.95, 0.6, 0.12), inked.paint("B5283A"), bevel=0.2)]
    for s in (-1, 1):
        inked.cyl((1.9 + s * 0.22, 1.45, 1.36), 0.06, 0.12, inked.chrome(), verts=16)
        inked.cyl((1.9 + s * 0.22, 1.42, 1.22), 0.05, 0.1, CREAM, verts=16)
    inked.box((-0.9, 1.55, 1.42), (1.1, 0.6, 0.5), inked.glass(), bevel=0.05)
    rng = random.Random(9)
    for k in range(8):
        inked.ball((-1.3 + (k % 4) * 0.27, 1.5 + (k // 4) * 0.2, 1.27), 0.1,
                   inked.paint(rng.choice(["F2A0A8", "E8C07A", "7A3E22", "F4EAD2"]), 0.5), scale=(1, 1, 0.7))
    for k in range(5):
        inked.cyl((0.6 + k * 0.05, 1.7, 1.2 + k * 0.09), 0.07, 0.09, CREAM, verts=16)
    cup = inked.cyl((0.35, 1.2, 1.22), 0.06, 0.11, CREAM, verts=20)
    inked.ball((0.35, 1.2, 1.28), 0.05, inked.paint("6B3A26", 0.3), scale=(1, 1, 0.2))
    qr_stand((-0.05, 1.18, 1.17), rz=0.2, seed=8)
    # menu board (no words), shelves, pendant lamps, tables
    inked.box((0.6, 2.98, 2.55), (2.2, 0.06, 0.9), inked.paint("2A2228", 0.7), bevel=0.05)
    inked.box((0.6, 2.99, 2.55), (2.35, 0.04, 1.05), WOOD, bevel=0.05)
    for k in range(5):
        inked.box((0.1 + (k % 2) * 1.0, 2.94, 2.85 - k * 0.13), (0.7 - (k % 3) * 0.15, 0.01, 0.035), inked.paint("F4EAD2"), bevel=0.2, seg=1)
    dress.shelves((-2.4, 2.8, 0), "kitchen", w=1.6, h=2.4, seed=51)
    dress.shelves((3.3, 2.8, 0), "kitchen", w=1.1, h=2.2, seed=52)
    dress.wall(-3.9, 3.9, 3.0, "shop", z0=1.6, z1=3.3, seed=53, density=0.6)
    dress.overhead(-3.5, 3.5, 0.9, 3.0, "bulbs", seed=54, sag=0.25)
    for x in (-1.0, 0.8, 2.6):
        inked.cyl((x, 1.4, 3.3), 0.01, 0.7, INK, verts=6)
        inked.cyl((x, 1.4, 2.92), 0.22, 0.2, RED, verts=24)
        inked.ball((x, 1.4, 2.82), 0.08, inked.glass_glow("FFD08A", 8.0))
        bpy.ops.object.light_add(type="POINT", location=(x, 1.4, 2.7)); L = bpy.context.object.data
        L.energy = 60; L.color = inked.lin("FFC880")[:3]; L.shadow_soft_size = 0.2
    for (x, y) in ((-2.6, -1.2), (2.8, -1.6)):
        inked.cyl((x, y, 0.72), 0.45, 0.05, WOOD, verts=28)
        inked.cyl((x, y, 0.36), 0.05, 0.72, INK, verts=10)
        inked.cyl((x + 0.1, y, 0.8), 0.05, 0.09, CREAM, verts=16)
        dress.near((x + 0.55, y + 0.2, 0), "chair", rz=0.4, seed=55)
    dress.near((-2.4, 0.35, 0), "plant", s=1.5, seed=56)
    dress.floor((-3.6, 3.6, 0.0, 1.0), "shop", n=4, keep=[(0.3, 0.4, 0.8), (-1.4, -0.3, 0.6)], seed=57)
    dress.flush("cafe_dress")
    inked.rim((1.5, 2.6, 2.4), (0.3, 0.4, 1.2), power=160)

    arjun2 = arjun((0.25, 0.55, 0), "interior_warm")
    phone2 = phone_in_hand(arjun2, "cafe")
    arjun2.gesture(1, "hold", "left")
    arjun2.face(1, eyes="smug", mouth="smirk")
    pulse(phone2, [F(7.2)])
    fino2 = mr_fino((-1.45, -0.35, 0), "interior_warm", seed=1)
    fino2.face(1, eyes="dot", mouth="small", brows=4)
    fino2.face(F(6.45), eyes="surprised", mouth="wide", brows=14, brow_up=30)
    fino2.gesture(F(6.45), "mouth", "right")

# ================================================================== PLACE 3: the auto stand (sunset)
with D.place("autostand", exposure=-0.1):
    inked.sky("sunset"); inked.sun("sunset", az=-140); inked.ground("pavement")
    inked.clouds("sunset")
    inked.street(-14, 14, y=5.5, accent="1F3A6B", trim="1F3A6B", wall=("EEDDBB", "F2E6C8"), seed=61)
    inked.street(-12, 14, y=12.5, accent="2E5A9B", trim="1F3A6B", seed=62)
    inked.tree((-6.5, 4.6, 0), kind="round"); inked.tree((7.2, 4.4, 0))
    inked.lantern((-3.2, 3.2, 0), power=60); inked.lantern((5.2, 2.6, 0), power=60)
    # kerb and a bus-shelter-like stand roof
    inked.box((0, 3.4, 0.08), (30, 0.6, 0.16), inked.paint("C9C0B0"), bevel=0.2)
    for x in (-4.6, -2.0):
        inked.cyl((x, 3.0, 1.3), 0.05, 2.6, inked.paint("1F3A6B"), verts=12)
    inked.box((-3.3, 3.2, 2.65), (3.2, 1.2, 0.1), inked.paint("1F3A6B"), bevel=0.2, rot=(0.12, 0, 0))
    inked.box((-3.3, 3.5, 0.45), (2.6, 0.4, 0.08), inked.dark_wood("6B4630"), bevel=0.2)
    auto = auto_rickshaw((1.9, 1.6, 0), rz=math.radians(-12))
    # a second parked auto further down
    auto_rickshaw((-7.6, 2.4, 0), rz=math.radians(8))
    dress.near((-5.4, -0.4, 0), "crates", seed=63)
    dress.near((4.8, -1.0, 0), "plant", s=1.3, seed=64)
    dress.floor((-8, 8, 2.4, 4.6), "street", keep=[(1.9, 1.6, 1.8)], seed=65)
    dress.overhead(-10, 10, 4.6, 4.8, "cables", seed=66)
    inked.pebbles(area=(-6, 6, -4.5, 1.2), n=220, seed=67)
    dress.flush("auto_dress")
    inked.rim((-1.5, 3.5, 2.6), (0.0, 0.0, 1.2), power=180, col="FFB070")

    driver = inked.Cutout("driver", (0, 0, 0), look=dict(hair="short", hair_col="#2A2224", hat="cap",
                          outfit="kurta", outfit_col="#B8A27A", accent_col="#6B4630", mustache=True),
                          time="sunset", seed=9)
    driver.ride(auto, seat=(0.42, 0.0, 1.12))
    driver.face(1, eyes="dot", mouth="smirk")
    driver.gesture(F(8.3), "palm", "right")

    arjun3 = arjun((0.15, 0.15, 0), "sunset")
    phone3 = phone_in_hand(arjun3, "auto")
    arjun3.gesture(1, "hold", "left")
    arjun3.face(1, eyes="smug", mouth="smirk")
    arjun3.face(F(9.6), eyes="closed", mouth="smirk")          # the phone buzzes; he doesn't even glance
    arjun3.gesture(F(9.6), "wave", "right")
    pulse(phone3, [F(9.0), F(9.9), F(10.4)])
    fino3 = mr_fino((-2.3, 0.8, 0), "sunset", seed=1)
    fino3.face(1, eyes="dot", mouth="flat", brows=-6)
    fino3.gesture(F(7.7), "chin", "right")
    fino3.face(F(9.9), eyes="surprised", mouth="small", brows=10, brow_up=15)

# ================================================================== PLACE 4: the rooftop (night)
with D.place("roof", exposure=-0.35):
    inked.sky("night"); inked.sun("night", az=-30, power=0.9); inked.ground("pavement", cols=("6E6A72", "807A84"))
    PAR = inked.plaster("D8CDB8")
    inked.box((0, 3.0, 0.5), (16, 0.3, 1.0), PAR, bevel=0.05)                       # parapet
    inked.box((0, 3.0, 1.03), (16.2, 0.4, 0.08), inked.paint("1B2B81"), bevel=0.2)
    inked.box((-6.0, -1, 0.5), (0.3, 8, 1.0), PAR, bevel=0.05)
    dress.backdrop(6.0, width=80, kind="city", rows=3, night=True, z0=-14, seed=71)   # the city below: we're up high
    inked.ball((7.0, 60, 26), 2.4, inked.glass_glow("FFF1D0", 4.0))                 # the moon
    # stair head-room with a lit door, water tank on a stand, washing line, chairs, pots
    inked.box((-4.4, 1.6, 1.3), (2.4, 2.0, 2.6), PAR, bevel=0.03)
    inked.box((-4.4, 1.6, 2.65), (2.6, 2.2, 0.12), inked.paint("1B2B81"), bevel=0.2)
    inked.box((-3.6, 0.58, 1.05), (0.85, 0.06, 2.0), inked.glass_glow("FFC870", 2.2), bevel=0.05)
    bpy.ops.object.light_add(type="POINT", location=(-3.6, 0.2, 1.4)); L = bpy.context.object.data
    L.energy = 90; L.color = inked.lin("FFC070")[:3]; L.shadow_soft_size = 0.4
    for x in (2.6, 3.6):
        for y in (1.8, 2.6):
            inked.cyl((x, y, 0.5), 0.05, 1.0, INK, verts=8)
    inked.box((3.1, 2.2, 1.05), (1.4, 1.2, 0.1), INK, bevel=0.2)
    inked.cyl((3.1, 2.2, 1.85), 0.62, 1.5, inked.paint("2A2A30", 0.5), verts=32, bevel=0.15)
    inked.cyl((3.1, 2.2, 2.65), 0.3, 0.12, inked.paint("2A2A30", 0.5), verts=24)
    dress.overhead(-3.0, 2.4, 2.2, 2.2, "washing", seed=72)
    dress.overhead(-5.5, 5.5, 0.8, 2.9, "bulbs", seed=73, sag=0.4)
    for (x, y, c) in ((1.6, 2.4, "C8323A"), (-1.6, 2.5, "2E6B4F"), (5.0, 2.2, "C98A3A")):
        inked.cyl((x, y, 0.2), 0.22, 0.4, inked.paint(c), verts=20)
        dress.near((x, y, 0.38), "plant", s=0.8, seed=int(x * 10) + 80)
    chair = [inked.box((0.6, 0.65, 0.44), (0.55, 0.5, 0.06), inked.paint("1F7A8C"), bevel=0.3),
             inked.box((0.6, 0.92, 0.75), (0.55, 0.05, 0.6), inked.paint("1F7A8C"), bevel=0.3)]
    for sx in (-0.24, 0.24):
        for sy in (-0.2, 0.2):
            inked.cyl((0.6 + sx, 0.65 + sy, 0.22), 0.025, 0.44, inked.paint("1F7A8C"), verts=8)
    for (x, y, c) in ((-4.6, -1.4, "1F7A8C"), (3.6, -1.0, "C8323A")):              # buckets by the edges
        inked.cyl((x, y, 0.2), 0.22, 0.4, inked.paint(c, 0.5), verts=20)
    dress.near((4.2, -2.2, 0), "plant", s=1.2, seed=74)
    dress.floor((-5.5, 5.5, 1.6, 2.7), "home", n=6, keep=[(0.6, 0.7, 0.8), (-1.2, 0.4, 0.6)], seed=75)
    dress.flush("roof_dress")
    inked.rim((1.8, 2.6, 2.4), (0.4, 0.6, 1.2), power=140, col="FFC070")
    inked.rim((-2.6, 2.4, 2.6), (-1.1, 0.3, 1.2), power=90, col="9FB4FF")

    portal, phands = pocket_watch((-2.6, 1.7, 1.3), R=1.0, glow=2.5, name="watch_roof")
    portal.rotation_euler = (0, 0, 0.2)
    spin_hands(phands, 1, F(24), rate=(-0.6, -2.0))
    kit.key(portal, "scale", 1, (0.001,) * 3); kit.key(portal, "scale", F(19.0), (0.001,) * 3)
    kit.key(portal, "scale", F(19.4), (1.08,) * 3); kit.key(portal, "scale", F(19.6), (1.0,) * 3)
    kit.key(portal, "scale", F(21.1), (1.0,) * 3); kit.key(portal, "scale", F(21.45), (0.001,) * 3)

    arjun4 = arjun((0.6, 0.36, -0.16), "night")
    arjun4.sit(1)
    phone4 = phone_in_hand(arjun4, "roof", glow=3.0)
    arjun4.gesture(1, "hold", "left")
    arjun4.face(1, eyes="dot", mouth="flat")
    arjun4.face(F(12.75), eyes="surprised", mouth="wide", brows=16, brow_up=34)
    arjun4.gesture(F(12.75), "mouth", "right")
    arjun4.face(F(15.2), eyes="sad", mouth="frown", brows=14)
    arjun4.face(F(21.8), eyes="smug", mouth="smirk", brows=-4)
    arjun4.gesture(F(21.8), "finger", "right")
    pulse(phone4, [F(12.75)], base=3.0, peak=10.0)

    fino4 = mr_fino((-1.15, 0.35, 0), "night", seed=1)
    fino4.face(1, eyes="dot", mouth="small", brows=6)
    fino4.talk(F(14.8), F(17.1))
    fino4.gesture(F(14.8), "finger", "left")
    fino4.face(F(17.3), eyes="smug", mouth="smirk", brows=-8)
    fino4.gesture(F(17.3), "cross", "both")
    fino4.talk(F(17.3), F(18.9))
    fino4.face(F(19.05), eyes="smug", mouth="wide", brows=-4)
    fino4.gesture(F(19.05), "wave", "right")
    kit.key(fino4.g, "scale", F(20.2), (1, 1, 1))
    kit.key(fino4.g, "scale", F(20.45), (1.12, 1.12, 1.12))
    kit.key(fino4.g, "scale", F(20.8), (0.001, 0.001, 0.001))

# ================================================================== SHOTS (hard cuts every 1-2.5 s)
D.hook(0.0, 1.05, 2.25)
D.shot(0.0, 2.3, "lane", fino1, size="full", angle="eye", move="track+arc_left", amount=1.0, frame="right",
       note="run opening: Fino sprints in, the giant watch rolling after him")
D.shot(2.3, 3.5, "lane", fino1, size="medium", angle="eye", move="dolly_in", yaw=-25,
       note="second look: Fino stops, gawps at the tapping street")
D.shot(3.5, 4.9, "lane", arjun1, size="full", angle="low", move="arc_right", yaw=30,
       note="Arjun taps his phone at the stall, no wallet")
D.shot(4.9, 6.4, "cafe", arjun2, size="wide", angle="eye", move="crane_down", yaw=20,
       note="new place: the café counter, Arjun and the coffee")
D.shot(6.4, 7.7, "cafe", fino2, size="close", angle="eye", move="dolly_in", yaw=-20,
       note="Fino behind the plant, shocked at ₹180")
D.shot(7.7, 9.3, "autostand", arjun3, size="full", angle="eye", move="truck_right", amount=0.8, yaw=-25, frame="center",
       note="new place: the auto stand at sunset, pay by tap")
D.shot(9.3, 10.85, "autostand", arjun3, size="medium", angle="eye", move="dolly_out", yaw=20,
       note="the phone buzzes, he walks on, never checks")
D.shot(10.85, 12.75, "roof", arjun4, size="wide", angle="high", move="crane_down", yaw=-15,
       note="re-hook: night rooftop, the 18th")
D.shot(12.75, 14.8, "roof", arjun4, size="close", angle="eye", move="dolly_in", amount=0.6, into="smash", yaw=15,
       note="peak: ₹312 left, his face")
D.shot(14.8, 17.3, "roof", fino4, size="medium", angle="eye", move="arc_left", yaw=-25,
       note="Fino explains: a wallet gets thin")
D.shot(17.3, 19.05, "roof", fino4, size="close", angle="eye", move="dolly_in", yaw=20,
       note="the action step, arms folded")
D.shot(19.05, 21.8, "roof", fino4, size="full", angle="low", move="crane_up", yaw=-30, frame="right",
       note="the watch opens, Fino waves and vanishes")
D.shot(21.8, 24.0, "roof", arjun4, size="wide", angle="high", move="dolly_out", yaw=25,
       note="release: Arjun alone, finally checking, city lights")

inked.ready(FRAMES)
D.finish()
inked.finish(D, FRAMES)


def sparkle(target, t, life=1.0, **kw):
    """inked.sparkle, but it twinkles for `life` seconds and is then gone."""
    inked.sparkle(D, target, t, **kw)
    fx, f_end = render.FX[-1], D.frame(t + life)
    render.FX[-1] = lambda base, f, fx=fx: fx(base, f) if f <= f_end else base


sparkle(fino4, 17.35, life=1.2, offset=(0.42, 0.0, 0.55))                 # the idea lands
sparkle((-1.15, 0.35, 1.2), 20.5, life=0.9, size=90)                    # he's gone

# ================================================================== CAPTIONS (from meta.json)
ov = Overlay(S)
ov.text("Fino ran in from 2006.", "caption", 1, F(2.4), times=[1, F(1.05)])
ov.text("Nobody opens a wallet. Is Arjun rich?", "caption", F(2.4), F(4.95))
ov.text("Coffee, ₹180, tap.", "caption", F(4.95), F(7.75))
ov.text("Auto, ₹90, tap. He never checks.", "caption", F(7.7), F(10.85))
ov.text("But by the 18th, his account...", "caption", F(10.85), F(12.75))
ov.text("₹312 left!", "caption", F(12.75), F(14.8))
ov.text("A wallet gets thin. A phone never does.", "caption", F(14.8), F(17.3))
ov.text("So check your taps every Sunday.", "caption", F(17.3), F(19.05))
ov.text("Cash or UPI: where do you spend more?", "caption", F(19.05), F(21.8))
ov.text("Follow RXT for healthier money.", "caption", F(21.8), FRAMES + 1)

render.run(S, ov, render.cli())
