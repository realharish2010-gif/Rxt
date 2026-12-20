"""RXT Reel: HOT TAKE "Got a raise? Hide half." Style: Retro 90s TV.

One 90s late-night TV news bulletin, three segments, filmed with film.Director:
  desk     the late-night news desk: a curved teal-and-chrome anchor desk, a wall of CRT monitors,
           a spinning wireframe globe, a big studio clock, light slats, truss and a studio camera.
           Buddy (the anchor) shows his raise as six coins; three hop into the savings box.
  street   "live from the street": a night market lane, shopfronts with lit shelves and striped
           awnings, a dinner stall with a tawa and stools, bulb strings, parked scooters, an OB lamp.
           Silver, carrying shopping bags, objects: "but he earned it!"
  weather  the weather segment: a big glowing forecast map (abstract land, sun and cloud icons),
           a chaser-bulb frame, rolling monitors; twelve coins stack into one tower (12 months).
No readable writing anywhere in the sets: every word is overlay text from meta.json.

The money (computed here, checked against the words on screen):
  raise 6,000 a month; half (3,000) goes to savings on salary day, the other half (3,000) is for
  dinners out; 3,000 x 12 = 36,000 saved in a year (plain saving, no growth).
"""
import os, sys, math, random
SKILL = os.environ.get("STYLE_SKILL", os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, SKILL)
import bpy
from mathutils import Vector
import kit, retro, render, real, film, dress
from buddy import Buddy
from typography import Overlay, inr

FRAMES = 720                # round(24.0 * 30)
F = film.Director.frame     # seconds -> 1-based frame
B = real.B
SH = retro.SHOW

# ---- the money, computed ----
RAISE = 6000
SAVE = RAISE // 2
FUN = RAISE - SAVE
YEAR = SAVE * 12
assert (inr(RAISE), inr(SAVE), inr(FUN), inr(YEAR)) == ("₹6,000", "₹3,000", "₹3,000", "₹36,000")

# ---- the cut list (seconds), on the beat of 'knockout' (94 bpm) and the voice lines ----
T = [0.0, 2.55, 4.8, 7.85, 10.15, 12.9, 15.45, 18.45, 21.25, 24.0]

kit.reset(seed=1220)
random.seed(1220)
S = render.setup(frames=FRAMES, samples=14)
retro.look()
S.cycles.max_bounces = 5
D = film.Director(S, FRAMES)


def hero(**kw):             # Buddy: the same in every place
    return Buddy(hat="beanie", seed=3, **kw)


def passerby(**kw):         # Silver, the voice of the street
    return Buddy(metal="silver", scale=0.95, seed=5, **kw)


def attach(parts, root):
    for p in parts:
        p.parent = root


def torus(loc, major, minor, mat, rot=(math.pi / 2, 0, 0), segs=48):
    bpy.ops.mesh.primitive_torus_add(major_radius=major, minor_radius=minor, major_segments=segs, minor_segments=6,
                                     location=loc, rotation=rot)
    return kit._finish(bpy.context.object, mat, smooth=True)


def linear(o):
    if o.animation_data and o.animation_data.action:
        for fc in film._fcurves(o.animation_data.action):
            for k in fc.keyframe_points:
                k.interpolation = "LINEAR"


def savings_box(loc, s=1.0):
    """The teal savings box with a gold lid and a coin slot (shapes only)."""
    root = kit.empty((0, 0, 0), "savings_box")
    gold = kit.mat("FFC43D", 0.25, 1.0)
    attach([kit.cube((0, 0, 0.24), (0.62, 0.46, 0.48), kit.mat("1FA8A0", 0.3, coat=0.5), bev=0.03),
            kit.cube((0, 0, 0.5), (0.68, 0.52, 0.06), gold, bev=0.015),
            kit.cube((0, 0, 0.535), (0.32, 0.05, 0.012), kit.mat("0A0A0A", 0.4)),
            kit.cube((0, -0.235, 0.24), (0.44, 0.02, 0.2), kit.glow("2BD97F", 2.4)),
            kit.cube((0, -0.235, 0.43), (0.66, 0.02, 0.03), gold)], root)
    root.location, root.scale = loc, (s,) * 3
    return root


# =====================================================================================================
# PLACE 1: the late-night news desk
# =====================================================================================================
DR, DC = 5.0, 7.2                           # the desk front is an arc of radius DR round (0, DC)
DESK_Z = 1.15
def desk_front(x):
    return DC - math.sqrt(DR * DR - x * x)

COIN_X = [-1.75 + k * 0.38 for k in range(6)]
BOX_X = 1.2
with D.place("desk", exposure=0.0):
    kit.night_sky(top="02040E", mid="06112A", horizon="0B2148", strength=0.6, light=0.8)
    navy = kit.mat("0A1030", 0.15, coat=0.4)
    teal = kit.mat("0F6E78", 0.3, coat=0.6)
    chrome = kit.mat("C9CDD2", 0.2, 1.0)
    gold = kit.mat("FFC43D", 0.25, 1.0)
    kit.plane((0, 6, 0), (60, 50), navy)
    for r, col in ((3.4, "cyan"), (4.1, "blue"), (6.2, "violet")):           # inlaid floor rings
        torus((0, 4.2, 0.01), r, 0.045, kit.glow(SH[col], 3.0), rot=(0, 0, 0), segs=72)
    # the back wall: dark blue panels with glowing vertical slats
    B.box((0, 10.0, 6.0), (34, 0.3, 12), kit.mat("0B1638", 0.4))
    for i in range(-16, 17):
        x = i * 1.0
        if abs(x) < 4.6:
            continue
        B.box((x, 9.8, 4.6), (0.12, 0.08, 7.0), kit.glow(SH["cyan"] if i % 3 else SH["blue"], 2.0))
    # the monitor wall behind the anchor (blank screens, a few showing a gold coin)
    for r in range(4):
        for c in range(7):
            x, z = -3.6 + c * 1.2, 2.0 + r * 1.0
            B.box((x, 9.4, z), (1.12, 0.6, 0.92), kit.mat("15151A", 0.4))
            col = [SH["cyan"], SH["blue"], SH["hot"], "2BD97F", SH["violet"]][(r * 7 + c * 3) % 5]
            B.box((x, 9.08, z), (0.96, 0.02, 0.74), kit.glow(col, 1.6))
            if (r, c) in ((1, 3), (2, 1), (2, 5), (3, 3)):
                B.cyl((x, 9.06, z), 0.26, 0.02, kit.glow("FFC43D", 4.0), 20, rot=(math.pi / 2, 0, 0))
    B.box((0, 9.5, 6.05), (8.8, 0.7, 0.18), chrome)
    B.box((0, 9.5, 1.45), (8.8, 0.7, 0.18), chrome)
    # the spinning wireframe globe (left) and a big studio clock (right)
    globe = kit.empty((-7.2, 8.6, 6.4), "globe")
    gm = kit.glow(SH["cyan"], 3.2)
    for k in range(5):
        a = (k - 2) * 0.5
        attach([torus((0, 0, math.sin(a) * 2.0), math.cos(a) * 2.0, 0.035, gm, rot=(0, 0, 0))], globe)
    for k in range(6):
        attach([torus((0, 0, 0), 2.0, 0.035, gm, rot=(math.pi / 2, 0, k * math.pi / 6))], globe)
    attach([kit.ball((0, 0, 0), 1.6, kit.mat("0B2A55", 0.4, emit=0.15, sample=False), 24)], globe)
    kit.cyl((-7.2, 8.6, 3.6), 0.12, 1.6, chrome, 12)
    kit.cyl((-7.2, 8.6, 2.8), 0.9, 0.12, chrome, 24)
    kit.key(globe, "rotation_euler", 1, (0.25, 0, 0))
    kit.key(globe, "rotation_euler", FRAMES, (0.25, 0, math.tau * 1.2))
    linear(globe)
    kit.cyl((7.2, 9.6, 5.8), 1.7, 0.2, kit.mat("F2F2EA", 0.4), 48, rot=(math.pi / 2, 0, 0))
    torus((7.2, 9.45, 5.8), 1.75, 0.12, chrome, segs=48)
    for k in range(12):
        a = k * math.tau / 12
        kit.cube((7.2 + math.sin(a) * 1.45, 9.45, 5.8 + math.cos(a) * 1.45), (0.08, 0.04, 0.28 if k % 3 == 0 else 0.14),
                 kit.mat("15151A", 0.5), rz=0)
    hand = kit.empty((7.2, 9.4, 5.8), "clock_hand")
    attach([kit.cube((0, 0, 0.55), (0.07, 0.03, 1.1), kit.mat("E0322F", 0.4))], hand)
    kit.key(hand, "rotation_euler", 1, (0, 0, 0)); kit.key(hand, "rotation_euler", FRAMES, (0, math.tau * 0.4, 0))
    linear(hand)
    kit.cube((7.2, 9.4, 5.8), (0.3, 0.06, 0.3), kit.mat("15151A", 0.5))
    # the anchor's riser and the curved desk: teal panels, chrome trim, a pink light line
    B.box((0, 4.6, 0.25), (6.0, 2.4, 0.5), kit.mat("1A1440", 0.4))
    N = 13
    for k in range(N):
        x = -3.0 + k * 6.0 / (N - 1)
        a = math.asin(x / DR)
        yf = desk_front(x)
        B.box((x, yf + 0.15, 0.55), (0.5, 0.3, 1.05), teal if k % 2 else kit.mat("12808A", 0.3, coat=0.6), rz=a)
        B.box((x, yf + 0.55, DESK_Z - 0.04), (0.52, 1.25, 0.1), kit.mat("0E1A3A", 0.25, coat=0.7), rz=a)
        B.box((x, yf - 0.02, DESK_Z - 0.12), (0.52, 0.04, 0.05), chrome, rz=a)
        B.box((x, yf - 0.02, 0.06), (0.52, 0.04, 0.05), kit.glow(SH["hot"], 3.5), rz=a)
        B.box((x, yf - 0.02, 0.62), (0.4, 0.03, 0.08), kit.glow(SH["cyan"], 2.0), rz=a)
    # things on the desk: papers, a chai mug, a desk mic, the pay slip envelope, the savings box
    paper = kit.mat("F2EFE6", 0.7)
    for k, (x, rz) in enumerate(((-2.4, 0.2), (-2.35, 0.05), (-2.45, -0.12))):
        B.box((x, desk_front(x) + 0.55, DESK_Z + 0.02 + k * 0.012), (0.45, 0.62, 0.01), paper, rz=rz)
    B.box((-2.05, desk_front(-2.05) + 0.3, DESK_Z + 0.02), (0.36, 0.22, 0.012), kit.mat("F5E6C8", 0.6), rz=-0.3)
    B.box((-2.05, desk_front(-2.05) + 0.3, DESK_Z + 0.03), (0.36, 0.05, 0.004), kit.mat("2BD97F", 0.5), rz=-0.3)
    B.cyl((2.45, desk_front(2.45) + 0.5, DESK_Z + 0.13), 0.11, 0.22, kit.mat("F4EFE6", 0.3, coat=0.4), 20)
    B.cyl((2.45, desk_front(2.45) + 0.5, DESK_Z + 0.235), 0.1, 0.01, kit.mat("8A5A2A", 0.2), 20)
    B.cyl((-0.55, 3.1, DESK_Z + 0.01), 0.12, 0.02, chrome, 16)
    B.box((-0.55, 3.1, DESK_Z + 0.2), (0.02, 0.02, 0.36), chrome, rot=(0.3, 0, 0))
    B.ball((-0.55, 3.0, DESK_Z + 0.4), 0.06, kit.mat("15151A", 0.5), 1, (1, 1, 1.6))
    B.flush("desk_detail")
    box1 = savings_box((BOX_X, desk_front(BOX_X) + 0.5, DESK_Z), 1.0)
    SLOT1 = Vector((BOX_X, desk_front(BOX_X) + 0.5, DESK_Z + 0.56))
    # the raise: six coins land on the desk, one by one (S2); three hop into the box (S3)
    coins = []
    for k, x in enumerate(COIN_X):
        yy = desk_front(x) + 0.42
        c = kit.coin((x, yy, DESK_Z + 0.05), 0.16)
        f0 = F(2.62) + k * 3
        kit.show_between(c, f0, F(5.25) + (k - 3) * 9 + 8 if k >= 3 else None)
        for df, dz in ((0, 1.3), (2, 0.55), (4, 0.0), (5, 0.04), (6, 0.0)):
            kit.key(c, "location", f0 + df, (x, yy, DESK_Z + 0.05 + dz))
        if k >= 3:                                       # the hop into the slot, an arc over 8 frames
            h0 = F(5.25) + (k - 3) * 9
            p0, p1 = Vector((x, yy, DESK_Z + 0.05)), SLOT1
            for s in range(0, 9):
                u = s / 8
                p = p0.lerp(p1, u) + Vector((0, 0, math.sin(u * math.pi) * 0.9))
                kit.key(c, "location", h0 + s, p)
                kit.key(c, "rotation_euler", h0 + s, (0, u * math.pi * 1.5, 0))
        coins.append(c)
    # the studio round the set; the newsroom at the edges; a lamp and flight cases near the lens
    retro.studio(audience=False, camera=True)
    dress.shelves((-10.6, 9.0, 0), "studio", w=3.4, h=4.6, seed=71)
    dress.shelves((10.6, 9.0, 0), "office", w=3.4, h=4.6, seed=72)
    dress.wall(-13.5, -9.2, 9.7, "office", z0=0.5, z1=4.2, density=0.9, seed=73)
    dress.wall(9.2, 13.5, 9.7, "office", z0=0.5, z1=4.2, density=0.9, seed=74)
    dress.overhead(-9, 9, 8.2, 8.0, "bulbs", sag=0.5)
    dress.near((-3.9, -1.6, 0), "lamp", s=1.4)
    dress.near((4.6, -1.2, 0), "crates", rz=0.3)
    dress.flush("desk_dressing")
    # light: the anchor key and pink/cyan rims, a cool top on the desk, a warm pool on the coins
    retro.lights(hero=(0, 4.4, 2.2), power=1.05)
    kit.area("desk_top", (-4.2, 1.6, 4.2), (-0.8, 2.7, DESK_Z), 600, "FFF1D6", 2)
    kit.area("wall_wash", (0, 4, 9), (0, 9.4, 4), 1400, "3A6BFF", 8)
    b1 = hero(loc=(0, 4.35, 0.5), rz=0.0)

# =====================================================================================================
# PLACE 2: live from the street (a night market lane)
# =====================================================================================================
with D.place("street", exposure=0.1):
    kit.night_sky(top="070A1E", mid="1A1A40", horizon="5A3050", strength=0.7, light=0.6)
    kit.plane((0, 15, 0), (30, 60), real.concrete("3A3A42", wet=0.45))
    kit.plane((0, 15, 0.005), (3.0, 60), real.concrete("2C2C33", wet=0.6))       # the worn middle of the lane
    awn = [("E0322F", "F2EFE6"), ("1FA8A0", "F2EFE6"), ("FFC43D", "7A2BFF"), (SH["hot"], "F2EFE6")]
    warm = ["FFD8A0", "FFE9C2", "FFC98A", "D8F0FF"]
    for side in (-1, 1):
        for k in range(7):
            y = 1.0 + k * 4.2
            x = side * 5.2
            wallc = random.choice(["6A4A3A", "4A5A6A", "7A5A4A", "5A4A6A", "6A6A5A"])
            B.box((x + side * 0.6, y, 4.5), (1.2, 4.1, 9.0), real.plaster(wallc))       # the building
            B.box((x, y, 3.3), (0.3, 4.1, 0.25), kit.mat("2A2A2E", 0.5))                # lintel
            B.box((x + side * 0.15, y, 1.55), (0.06, 3.4, 2.9), kit.glow(random.choice(warm), 1.1))   # lit shop inside
            B.box((x - side * 0.05, y, 3.0), (0.2, 3.6, 0.35), kit.mat("8A8E96", 0.4, 0.7))  # rolled-up shutter
            ca, cb = awn[(k + (side > 0)) % len(awn)]
            for s in range(8):                                                           # striped awning
                B.box((x - side * 0.55, y - 1.75 + s * 0.5, 3.45), (1.3, 0.5, 0.05), kit.mat(ca if s % 2 else cb, 0.6),
                      rot=(0, side * 0.35, 0))
            for z in (5.2, 7.2):                                                         # upper windows
                for dy in (-1.0, 1.0):
                    lit = random.random() < 0.6
                    B.box((x - side * 0.02, y + dy, z), (0.05, 0.9, 1.1),
                          kit.glow(random.choice(warm), 1.4) if lit else kit.mat("15171C", 0.2, coat=0.6))
            if k < 5:
                dress.shelves((x + side * 0.05, y, 0), "shop", w=3.0, h=2.6, rz=-side * math.pi / 2, seed=80 + k + (side > 0) * 10)
    # the dinner stall (right, behind the pair): counter, tawa, steel pots, a tube light, stools and a table
    SX, SY = 3.3, 6.2
    B.box((SX, SY, 0.5), (2.6, 1.0, 1.0), kit.mat("1FA8A0", 0.4, coat=0.3))
    B.box((SX, SY, 1.03), (2.7, 1.1, 0.06), kit.mat("B8BDC4", 0.25, 0.9))
    B.cyl((SX - 0.6, SY, 1.1), 0.42, 0.04, kit.mat("1A1A1A", 0.3, 0.6), 24)
    B.cyl((SX - 0.6, SY, 1.075), 0.3, 0.02, kit.glow("FF7A2A", 2.0), 20)
    for k in range(4):
        B.cyl((SX + 0.1 + k * 0.34, SY + 0.2, 1.22), 0.14, 0.32, kit.mat("C9CDD2", 0.2, 1.0), 16)
    for sx in (-1, 1):
        B.box((SX + sx * 1.3, SY, 1.8), (0.06, 0.06, 1.6), kit.mat("2A2A2E", 0.5))
    B.box((SX, SY, 2.62), (2.9, 1.3, 0.06), kit.mat("E0322F", 0.6), rot=(0.12, 0, 0))
    B.box((SX, SY - 0.4, 2.45), (1.6, 0.08, 0.08), kit.glow("EAF4FF", 6.0))
    B.box((SX + 2.0, SY - 1.2, 0.45), (0.9, 0.9, 0.04), kit.mat("E0322F", 0.5))        # a plastic table
    for dx, dy in ((-0.35, -0.35), (0.35, -0.35), (-0.35, 0.35), (0.35, 0.35)):
        B.box((SX + 2.0 + dx, SY - 1.2 + dy, 0.22), (0.04, 0.04, 0.45), kit.mat("E0322F", 0.5))
    for dx in (-0.75, 0.75):
        B.cyl((SX + 2.0 + dx, SY - 1.2, 0.2), 0.2, 0.4, kit.mat("1E3BFF", 0.5), 12)
    for dx in (-0.2, 0.2):
        B.cyl((SX + 2.0 + dx, SY - 1.2, 0.48), 0.16, 0.02, kit.mat("C9CDD2", 0.2, 1.0), 16)
    # parked scooters (left, mid-lane) and crates
    for k, (x, y, col) in enumerate(((-3.4, 4.2, "1FA8A0"), (-3.5, 9.0, "E0322F"), (3.6, 12.0, "F2EFE6"))):
        B.box((x, y, 0.55), (0.45, 1.3, 0.45), kit.mat(col, 0.3, coat=0.6))
        B.box((x, y + 0.45, 0.95), (0.4, 0.5, 0.25), kit.mat("15151A", 0.5))
        B.box((x, y - 0.6, 1.0), (0.12, 0.12, 0.9), kit.mat("2A2A2E", 0.4, 0.6))
        B.box((x, y - 0.6, 1.45), (0.7, 0.06, 0.06), kit.mat("2A2A2E", 0.4, 0.6))
        for dy in (-0.6, 0.6):
            B.cyl((x, y + dy, 0.24), 0.24, 0.12, kit.mat("111111", 0.6), 16, rot=(0, math.pi / 2, 0))
    # the OB reporter lamp on a tripod (left foreground) and a cable to it
    LX, LY = -4.0, 1.4
    for a in range(3):
        ang = a * math.tau / 3
        B.box((LX + math.cos(ang) * 0.35, LY + math.sin(ang) * 0.35, 0.9), (0.03, 0.03, 1.9), kit.mat("1A1A1A", 0.4, 0.6),
              rot=(math.sin(ang) * 0.2, -math.cos(ang) * 0.2, 0))
    B.box((LX, LY, 2.1), (0.7, 0.5, 0.55), kit.mat("1A1A1A", 0.4, 0.5))
    B.box((LX + 0.2, LY + 0.26, 2.1), (0.55, 0.02, 0.42), kit.glow("FFF1DA", 6.0))
    B.flush("street_detail")
    dress.overhead(-5, 5, 3.0, 5.0, "bulbs", sag=0.7)
    dress.overhead(-5, 5, 9.0, 5.4, "bunting", sag=0.6)
    dress.overhead(-5, 5, 15.0, 5.2, "bulbs", sag=0.6)
    dress.overhead(-5, 5, 6.0, 6.2, "cables", sag=0.9)
    dress.floor((-4.4, 4.4, 8, 28), "street", seed=88, keep=[(0, 3.2, 2.5)])
    dress.backdrop(34, width=40, kind="city", rows=3, night=True, scale=0.8, seed=89)
    dress.near((-4.2, -2.6, 0), "crates", rz=0.2)
    dress.flush("street_dressing")
    # light: the OB lamp as the key on the pair, warm shop spill, a cool sky fill, the stall tube
    ob = kit.area("ob_key", (-2.2, -0.6, 2.6), (0.2, 3.2, 1.7), 2200, "FFF1DA", 1.2)
    kit.area("rim_shop", (4.0, 9.0, 4.0), (0, 3.2, 1.6), 1500, "FFB060", 3)
    kit.area("rim_cool", (-4.0, 8.0, 5.0), (0, 3.2, 1.6), 900, "7CA8FF", 3)
    kit.area("street_top", (0, 3.0, 8.0), (0, 3.2, 0), 700, "FFE2C0", 6)
    kit.area("lane_far", (0, 18.0, 6.0), (0, 24.0, 0), 1500, "FFC98A", 8)
    b2 = hero(loc=(-0.95, 3.0, 0), rz=-0.45)
    s2 = passerby(loc=(1.15, 3.5, 0), rz=0.5)
    # Buddy's reporter mic (in his right hand) and Silver's shopping bags (left hand)
    micm, flag = kit.mat("15151A", 0.4, 0.3), kit.mat("E0322F", 0.4)
    attach([kit.cyl((0, -0.28, -0.66), 0.045, 0.42, micm, 10, rot=(math.pi / 2, 0, 0)),
            kit.ball((0, -0.52, -0.66), 0.11, kit.mat("3A3E46", 0.6, 0.6), 12),
            kit.cube((0, -0.36, -0.66), (0.16, 0.12, 0.16), flag)], b2.arms[1])
    for dx, col in ((-0.1, "FF2E88"), (0.12, "FFC43D")):
        attach([kit.cube((dx, 0.05, -1.02), (0.36, 0.16, 0.44), kit.mat(col, 0.7)),
                kit.cube((dx, 0.05, -0.75), (0.2, 0.02, 0.12), kit.mat("F2EFE6", 0.6))], s2.arms[0])

# =====================================================================================================
# PLACE 3: the weather segment
# =====================================================================================================
TWR = (1.5, 2.7)            # the coin tower beside Buddy
TWR_Z = 0.9
with D.place("weather", exposure=-0.3):
    kit.night_sky(top="10204A", mid="1E3A7A", horizon="3A5AA0", strength=0.6, light=1.0)
    kit.plane((0, 6, 0), (60, 50), kit.mat("1C2240", 0.18, coat=0.5))
    for i in range(-10, 11):                                         # a pale tile grid on the floor
        kit.plane((i * 1.5, 6, 0.004), (0.03, 50), kit.mat("3A4470", 0.4))
    B.box((-1.0, 3.0, 0.006), (1.2, 0.08, 0.004), kit.mat("FFC43D", 0.6))   # the presenter's tape mark
    B.box((-1.0, 3.0, 0.006), (0.08, 1.2, 0.004), kit.mat("FFC43D", 0.6))
    # the forecast map wall: ocean, abstract land, sun and cloud icons, a chrome frame with bulbs
    MY, MZ = 7.5, 4.6
    B.box((0, MY + 0.3, 5.5), (40, 0.3, 11), kit.mat("161C3A", 0.5))
    B.box((0, MY, MZ), (11.0, 0.12, 6.2), kit.mat("1E64D8", 0.4, emit=0.5, sample=False))
    land = kit.mat("3FBF5A", 0.5, emit=0.45, sample=False)
    land2 = kit.mat("D9D35A", 0.5, emit=0.45, sample=False)
    for (x, z, rx, rz_, m) in ((-1.8, 4.8, 2.3, 1.9, land), (0.6, 5.6, 1.9, 1.5, land), (1.4, 3.6, 1.4, 1.2, land2),
                               (-3.2, 3.2, 1.0, 0.8, land2), (3.4, 5.9, 0.9, 0.7, land), (-0.4, 2.8, 1.1, 0.6, land)):
        B.ball((x, MY - 0.08 - 0.01 * rx, z), 1.0, m, 2, (rx, 0.03, rz_))
    chrome = kit.mat("C9CDD2", 0.2, 1.0)
    for (x0, z0, w, h) in ((0, MZ + 3.2, 11.4, 0.2), (0, MZ - 3.2, 11.4, 0.2), (-5.6, MZ, 0.2, 6.6), (5.6, MZ, 0.2, 6.6)):
        B.box((x0, MY - 0.12, z0), (w, 0.2, h), chrome)
    for k in range(28):
        B.ball((-5.4 + k * 0.4, MY - 0.25, MZ + 3.45), 0.09, kit.glow("FFF2C2", 10.0), 1)
    B.flush("map")
    # weather icons on the map: two suns, three clouds, a rain of small coins
    def sun(x, z, r):
        kit.cyl((x, MY - 0.2, z), r, 0.06, kit.glow("FFC43D", 4.0), 24, rot=(math.pi / 2, 0, 0))
        for k in range(10):
            a = k * math.tau / 10
            kit.cube((x + math.cos(a) * r * 1.45, MY - 0.2, z + math.sin(a) * r * 1.45), (r * 0.5, 0.04, r * 0.12),
                     kit.glow("FF9A2A", 3.5)).rotation_euler = (0, -a, 0)
    def cloud(x, z, s):
        for dx, dz, r in ((-0.35, 0, 0.32), (0, 0.15, 0.42), (0.38, 0, 0.3), (0.1, -0.08, 0.3)):
            kit.ball((x + dx * s, MY - 0.25, z + dz * s), (r * s, 0.12, r * s * 0.8), kit.mat("F4F6FA", 0.6, emit=0.6, sample=False), 12)
    sun(-2.4, 5.9, 0.55)
    sun(2.9, 4.2, 0.45)
    cloud(0.4, 6.3, 1.3)
    cloud(-3.6, 3.6, 1.0)
    cloud(3.6, 6.6, 0.9)
    for k in range(5):
        kit.cyl((-0.6 + k * 0.3, MY - 0.22, 4.6 - (k % 2) * 0.25), 0.1, 0.03, kit.glow("FFC43D", 3.0), 16, rot=(math.pi / 2, 0, 0))
    # rolling monitors repeating the map, a weather chart board, a plant, a fan, a light stand
    for x in (-7.6, 7.6):
        B.box((x, 5.6, 0.5), (1.6, 0.9, 0.1), kit.mat("2A2A2E", 0.4, 0.5))
        B.box((x, 5.6, 1.4), (0.08, 0.08, 1.8), chrome)
        B.box((x, 5.6, 2.8), (2.0, 0.9, 1.5), kit.mat("15151A", 0.4))
        B.box((x, 5.14, 2.8), (1.75, 0.02, 1.25), kit.glow("1E64D8", 2.0))
        B.cyl((x - 0.3, 5.12, 2.95), 0.3, 0.02, kit.glow("3FBF5A", 2.0), 16, rot=(math.pi / 2, 0, 0))
        B.cyl((x + 0.4, 5.11, 2.6), 0.18, 0.02, kit.glow("FFC43D", 3.0), 16, rot=(math.pi / 2, 0, 0))
    B.box((-5.0, 5.0, 1.2), (1.6, 0.06, 2.0), kit.mat("F2EFE6", 0.7), rot=(0.12, 0, 0.3))     # a chart board on an easel
    for k in range(4):
        B.box((-5.0 - 0.6 + k * 0.4, 4.97, 1.2 + (k % 2) * 0.3), (0.3, 0.02, 0.5 + k * 0.15), kit.mat(["1E64D8", "FFC43D", "3FBF5A", SH["hot"]][k], 0.6), rot=(0.12, 0, 0.3))
    B.box((-5.3, 5.3, 0.6), (0.05, 0.05, 1.3), kit.mat("5A3A22", 0.5), rot=(0.25, 0, 0.3))
    # the coin tower's podium
    B.cyl((TWR[0], TWR[1], TWR_Z / 2), 0.85, TWR_Z, kit.mat("7A2BFF", 0.25, coat=0.6), 32)
    for k in range(20):
        a = k * math.tau / 20
        B.ball((TWR[0] + math.cos(a) * 0.86, TWR[1] + math.sin(a) * 0.86, TWR_Z), 0.05, kit.glow("FFE3A0", 6.0), 1)
    B.flush("weather_detail")
    real.plant((6.0, 4.2, 0), 2.2)
    dress.shelves((-10.4, 7.0, 0), "studio", w=3.4, h=4.4, seed=91)
    dress.shelves((10.4, 7.0, 0), "studio", w=3.4, h=4.4, seed=92)
    dress.overhead(-8, 8, 4.5, 8.4, "bulbs", sag=0.5)
    dress.near((5.2, -1.8, 0), "plant", s=1.8)
    dress.near((-6.4, -1.2, 0), "lamp", s=1.4)
    dress.near((-2.5, -2.6, 0), "crates", rz=0.3)          # flight cases near the lens, left edge
    dress.near((1.6, -2.4, 0), "railing", rz=-0.15)        # the studio-floor barrier, right edge
    dress.flush("weather_dressing")
    retro.studio(audience=False, camera=True)
    # twelve coins stack up, one a month (the payoff)
    kit.tower(TWR[0], TWR[1], 12, r=0.5, grow=(F(15.55), F(17.2)), z=TWR_Z)
    kit.confetti((0.4, 3.0, 7.5), F(16.3), n=70, spread=3.0)
    # light: bright presenter light, a warm spot on the tower, the map glowing behind
    retro.lights(hero=(-0.4, 3.0, 2.0), power=1.15)
    sp = bpy.data.lights.new("tower_spot", "SPOT"); sp.energy = 2600; sp.spot_size = math.radians(28); sp.spot_blend = 0.4
    sp.color = kit.rgb("FFF1D6")[:3]; sp.shadow_soft_size = 0.2
    spo = bpy.data.objects.new("tower_spot", sp); bpy.context.scene.collection.objects.link(spo)
    spo.location = (TWR[0] - 1.0, TWR[1] - 4.0, 8.0); kit.aim(spo, Vector((TWR[0], TWR[1], 1.6)))
    b3 = hero(loc=(-0.35, 3.0, 0), rz=0.3)
    pointer = kit.mat("15151A", 0.4)
    attach([kit.cyl((0, -0.06, -1.15), 0.025, 1.0, pointer, 8),
            kit.ball((0, -0.06, -1.66), 0.05, kit.mat("E0322F", 0.4), 8)], b3.arms[1])

# =====================================================================================================
# the acting (moods and body language), on the story's beats
# =====================================================================================================
def act(b, moods, poses):
    for t, m in moods:
        b.mood(m, F(t) if t else 1)
    for i, (t0, kw) in enumerate(poses):
        t1 = poses[i + 1][0] if i + 1 < len(poses) else None
        b.pose(F(t0) if t0 else 1, (F(t1) - 1) if t1 else FRAMES, **kw)
    b.finish(FRAMES)


# the anchor: grin on the take, smug at the raise, determined as half goes to savings, wink; the ask
act(b1, ((0, "grin"), (2.55, "smug"), (4.8, "determined"), (6.3, "wink"), (18.45, "smug"), (21.25, "happy")),
    ((0, dict(bob=1.0)), (2.55, dict(bob=0.8)), (4.8, dict(bob=0.6, point=0.7)), (6.3, dict(bob=1.0)),
     (18.45, dict(bob=0.8, point=0.6)), (21.25, dict(bob=1.0, wave=0.7))))
# the street: Buddy with the mic; taken aback by the objection; then calm and sure
act(b2, ((0, "happy"), (8.6, "shocked"), (10.15, "smug"), (11.4, "grin")),
    ((0, dict(bob=0.8, hold=0.8)), (8.6, dict(bob=0.4, hold=0.6, lean=-0.4)), (10.15, dict(bob=0.8, hold=0.9)),
     (11.4, dict(bob=1.0, hold=0.7))))
act(s2, ((0, "determined"), (10.15, "bored"), (11.4, "smug")),
    ((0, dict(bob=1.0, point=0.9)), (10.15, dict(bob=0.6)), (11.4, dict(bob=0.8))))
# the weather: Buddy points at the map, then the tower grows and he cheers
act(b3, ((0, "happy"), (12.9, "smug"), (15.45, "shocked"), (16.3, "happy")),
    ((0, dict(bob=1.0, point=0.9)), (15.45, dict(bob=0.6, point=0.5)), (16.3, dict(bob=1.0, cheer=0.5))))

# =====================================================================================================
# THE FILM (94 bpm; cuts on the voice lines)
# =====================================================================================================
COINS_P = (-0.8, desk_front(-0.8) + 0.42, DESK_Z)
D.shot(T[0], T[1], "desk", b1, size="full", angle="eye", move="dolly_in", frame="center",
       note="hook: the bang over the news desk, Buddy the anchor drops in behind the desk")
D.shot(T[1], T[2], "desk", COINS_P, size="close", angle="top", move="dolly_in", pos=(-0.8, 3.3, 4.9),
       look=(-0.8, 2.62, 1.15), lens=28,
       note="second look: top-down on the desk, six coins (the raise) land one by one")
D.shot(T[2], T[3], "desk", (0.35, 3.3, 0.0), size="medium", angle="high", move="arc_left", height=3.0, frame="center",
       note="salary day: three coins hop into the savings box beside the anchor")
D.shot(T[3], T[4], "street", (0.1, 3.2, 0.0), size="wide", angle="eye", move="crane_down", height=2.4, yaw=8,
       frame="center", into="dip",
       note="re-hook: live from the street, Silver with shopping bags objects")
D.shot(T[4], T[5], "street", b2, size="close", angle="eye", move="dolly_in", frame="left",
       note="Buddy answers: the other half is for dinners out (the stall behind)")
D.shot(T[5], T[6], "weather", (0.4, 3.0, 0.0), size="full", angle="eye", move="truck_right", height=2.4, yaw=-10,
       frame="center", into="cut",
       note="the weather segment: the clever argument over the forecast map")
D.shot(T[6], T[7], "weather", (0.55, 2.85, 0.0), size="close", angle="low", move="dolly_in", amount=0.6,
       pos=(0.6, -3.0, 1.2), look=(0.6, 2.85, 2.05), lens=32,
       frame="center", into="smash", note="the peak: twelve coins stack into the year's tower")
D.shot(T[7], T[8], "desk", b1, size="medium", angle="eye", move="dolly_in", frame="center", screen_y=0.7, into="dip",
       note="back to the desk: agree or disagree, save this")
D.shot(T[8], T[9], "desk", b1, size="full", angle="eye", move="dolly_out", frame="center",
       note="release and loop: the frame-one view of the desk, the call to action")
D.flash(16.25, 0.6)
D.finish()

# =====================================================================================================
# TEXT (every string is in meta.json)
# =====================================================================================================
ov = Overlay(S)
# the hook, on the three hits
ov.text("GOT A RAISE?", "line", 1, F(T[1]), y=0.14)
ov.text("HIDE HALF.", "line", F(0.6), F(T[1]), y=0.225, hi="HALF.", pop="slam")
ov.text("HOT TAKE", "label", F(1.5), F(T[1]), y=0.31, color="mint", pop="slam")
# the raise
ov.text("BUDDY'S RAISE", "label", F(T[1]), F(T[2]), y=0.13, color="mint", pop="slam")
ov.text("₹6,000", "hero", F(2.65), F(T[2]), y=0.21, color="gold", pop="slam")
ov.text("more a month", "label", F(2.85), F(T[2]), y=0.31)
# salary day
ov.text("SALARY DAY", "label", F(T[2]), F(T[3]), y=0.13, color="mint", pop="slam")
ov.text("₹3,000", "hero", F(4.95), F(T[3]), y=0.21, color="gold", pop="slam")
ov.text("to savings first", "label", F(5.25), F(T[3]), y=0.31)
# the objection, live from the street
ov.text("LIVE FROM THE STREET", "label", F(T[3]), F(T[4]), y=0.13, color="mint", pop="slam")
ov.text("BUT HE", "line", F(8.0), F(T[4]), y=0.21, pop="slam")
ov.text("EARNED IT!", "line", F(8.75), F(T[4]), y=0.29, hi="EARNED", pop="slam")
# the answer
ov.text("HE DID.", "line", F(T[4]), F(T[5]), y=0.14, pop="slam")
ov.text("The other ₹3,000 a month", "label", F(10.75), F(T[5]), y=0.23, hi="₹3,000")
ov.text("is for dinners out", "label", F(11.6), F(T[5]), y=0.295)
# the clever argument
ov.text("YOU CAN'T MISS", "line", F(T[5]), F(T[6]), y=0.185, pop="slam", plate=True, maxw=0.72)
ov.text("MONEY YOU NEVER", "line", F(13.2), F(T[6]), y=0.265, pop="slam", plate=True, maxw=0.72)
ov.text("GOT USED TO.", "line", F(13.45), F(T[6]), y=0.345, hi="USED", pop="slam", plate=True, maxw=0.72)
# the payoff
ov.text("IN ONE YEAR", "label", F(T[6]), F(T[7]), y=0.165, color="mint", pop="slam", plate=True)
ov.text("₹36,000", "hero", F(16.25), F(T[7]), y=0.26, color="gold", pop="slam", plate=True)
ov.text("₹3,000 × 12, saved", "small", F(16.6), F(T[7]), y=0.355, plate=True)
# the question, the save and the call to action
ov.text("AGREE OR", "line", F(T[7]), F(T[8]), y=0.14, pop="slam")
ov.text("DISAGREE?", "line", F(18.6), F(T[8]), y=0.225, hi="DISAGREE?", pop="slam")
ov.text("Save this for your next raise", "label", F(19.6), F(T[8]), y=0.315, hi="Save")
ov.text("Follow RXT for better", "label", F(T[8]), None, y=0.15, hi="RXT", pop="slam")
ov.text("financial health", "label", F(21.35), None, y=0.215, pop="slam")

render.run(S, ov, render.cli())
