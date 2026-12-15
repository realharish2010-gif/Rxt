"""RXT Reel: SPENDING COURT (a roast of Buddy's spending, then a glow-up). Style: Retro 90s TV.

Two places filmed with film.Director:
  court   a 90s daytime-TV "Spending Court" studio at night: wood-panelled back wall with a gold scales
          emblem and glowing glass panels, a high judge's bench (Silver), Buddy in the witness stand,
          an exhibit pedestal under a spot, a studio audience at both sides, a truss of lamps.
  lounge  the morning-show lounge for the glow-up: peach walls, two big sunny windows over a city,
          a giant sun sign, a teal sofa, a low table with the savings box and the coffee, pendant lamps.
No readable writing anywhere in the sets: every word is overlay text from meta.json.

The money (computed here, checked against the words on screen):
  coffee 400 a Saturday (the treat that stays); 3 streaming apps at 200 a month (he watches one);
  gym pass 1,500 a month (two visits). Cancel 2 apps + the gym = 400 + 1,500 = 1,900 a month,
  paid to savings first, x 12 = 22,800 in a year (plain saving, no growth).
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
COFFEE, APP, APPS, WATCHED, GYM = 400, 200, 3, 1, 1500
CANCELLED_APPS = (APPS - WATCHED) * APP
FREED = CANCELLED_APPS + GYM
YEAR = FREED * 12
assert (inr(COFFEE), inr(APP), inr(GYM), inr(FREED), inr(YEAR)) == ("₹400", "₹200", "₹1,500", "₹1,900", "₹22,800")
assert CANCELLED_APPS == 400 and FREED == 1900 and YEAR == 22800

kit.reset(seed=1215)
S = render.setup(frames=FRAMES, samples=14)
retro.look()
S.cycles.max_bounces = 5
D = film.Director(S, FRAMES)


def hero(**kw):             # Buddy: the same in every place
    return Buddy(hat="beanie", seed=3, **kw)


def judge(**kw):            # Silver: the same in every place
    return Buddy(metal="silver", scale=0.95, seed=5, **kw)


def pop_in(root, f0, f1=None, k=1.0):
    """An exhibit: hidden until f0, pops in with a bounce, hidden again from f1."""
    kit.show_between(root, f0, f1)
    for df, s in ((0, 0.2), (3, 1.2), (6, 0.94), (9, 1.0)):
        kit.key(root, "scale", f0 + df, (s * k,) * 3)


def attach(parts, root):
    for p in parts:
        p.parent = root


def torus(loc, major, minor, mat, rot=(math.pi / 2, 0, 0), segs=48):
    bpy.ops.mesh.primitive_torus_add(major_radius=major, minor_radius=minor, major_segments=segs, minor_segments=6,
                                     location=loc, rotation=rot)
    return kit._finish(bpy.context.object, mat, smooth=True)


def coffee_cup(loc, s=1.0, root=None):
    """A big white cup on a saucer with a gold band: the same cup in the court and in the lounge."""
    root = root or kit.empty((0, 0, 0), "coffee")
    white, gold = kit.mat("F4EFE6", 0.25, coat=0.4), kit.mat("FFC43D", 0.25, 1.0)
    parts = [kit.cyl((0, 0, 0.5), 0.5, 0.95, white, 28, smooth=True),
             kit.cyl((0, 0, 0.04), 0.8, 0.08, white, 32, smooth=True),
             kit.cyl((0, 0, 0.945), 0.45, 0.03, kit.mat("3B1F10", 0.2, coat=0.6), 28),
             kit.cyl((0, 0, 0.55), 0.512, 0.14, gold, 28, smooth=True),
             torus((0.6, 0, 0.55), 0.22, 0.065, white, segs=24)]
    attach(parts, root)
    root.location, root.scale = loc, (s,) * 3
    return root


def apps_exhibit(loc):
    """Three streaming 'tablets' in a row: one lit (he watches it), two dark and dusty."""
    root = kit.empty((0, 0, 0), "apps")
    body = kit.mat("15151C", 0.4, 0.3)
    dead = kit.mat("0A0B10", 0.1, coat=1.0)
    dust = kit.mat("8A8A92", 0.95)
    parts = []
    for k, x in enumerate((-0.85, 0.0, 0.85)):
        parts.append(kit.cube((x, 0.1, 0.05), (0.5, 0.34, 0.08), body))
        parts.append(kit.cube((x, 0, 0.55), (0.7, 0.07, 0.95), body, bev=0.02))
        if k == 0:
            parts.append(kit.cube((x, -0.045, 0.55), (0.6, 0.02, 0.83), kit.glow("21E6FF", 2.4)))
            bpy.ops.mesh.primitive_circle_add(vertices=3, radius=0.16, fill_type="NGON", location=(x, -0.065, 0.55),
                                              rotation=(math.pi / 2, 0, 0))
            parts.append(kit._finish(bpy.context.object, kit.glow("FFFFFF", 7)))
        else:
            parts.append(kit.cube((x, -0.045, 0.55), (0.6, 0.02, 0.83), dead))
            parts.append(kit.cube((x, -0.06, 0.16), (0.56, 0.012, 0.1), dust, rz=0.04))
            parts.append(kit.cube((x + 0.12, -0.06, 0.3), (0.3, 0.012, 0.05), dust, rz=-0.06))
    attach(parts, root)
    root.location = loc
    return root


def gym_exhibit(loc):
    """A chrome dumbbell with a dusty pass card leaning on it."""
    root = kit.empty((0, 0, 0), "gym")
    chrome, plate = kit.mat("C9CDD2", 0.22, 1.0), kit.mat("2A2D33", 0.4, 0.5)
    parts = [kit.cyl((0, 0, 0.42), 0.09, 1.55, chrome, 16, rot=(0, math.pi / 2, 0), smooth=True)]
    for sx in (-1, 1):
        parts.append(kit.cyl((sx * 0.62, 0, 0.42), 0.42, 0.14, plate, 28, rot=(0, math.pi / 2, 0), smooth=True))
        parts.append(kit.cyl((sx * 0.74, 0, 0.42), 0.3, 0.1, chrome, 24, rot=(0, math.pi / 2, 0), smooth=True))
    card = kit.empty((0, -0.62, 0), "card"); card.rotation_euler = (-0.28, 0, 0.08)
    cparts = [kit.cube((0, 0, 0.4), (0.62, 0.04, 0.82), kit.mat("F2F2EA", 0.5), bev=0.03),
              kit.cube((0, -0.025, 0.66), (0.62, 0.012, 0.18), kit.mat("2BD97F", 0.4)),
              kit.cube((0, -0.025, 0.36), (0.3, 0.012, 0.3), kit.mat("B8BDC4", 0.6)),
              kit.cube((0, -0.025, 0.1), (0.5, 0.012, 0.08), kit.mat("8A8A92", 0.9))]
    attach(cparts, card)
    parts.append(card)
    attach(parts, root)
    root.location = loc
    return root


# =====================================================================================================
# PLACE 1: the Spending Court (a 90s daytime-TV court show, at night)
# =====================================================================================================
DAIS_Z = 1.2
PED = (-0.55, 0.9)                       # the exhibit pedestal
PED_TOP = 1.0
with D.place("court", exposure=-0.1):
    kit.night_sky(top="08051C", mid="1A0E3A", horizon="3A1A5A", strength=0.6, light=1.0)
    wood_a = kit.mat("5A2B1B", 0.2, coat=0.45, bump=0.08, scale=40)
    wood_b = kit.mat("6E3822", 0.2, coat=0.45, bump=0.08, scale=40)
    gold = kit.mat("FFC43D", 0.25, 1.0)
    cherry = kit.mat("4A2016", 0.35, coat=0.3, bump=0.1, scale=30)
    cherry2 = kit.mat("5C2A1C", 0.35, coat=0.3, bump=0.1, scale=30)
    # polished wood-strip floor, a navy carpet runner with gold edges
    kit.plane((0, 6, -0.02), (80, 70), kit.mat("1A0C10", 0.3))
    for i in range(-18, 18):
        B.box((i * 0.9 + 0.45, 4.0, 0.0), (0.88, 34, 0.02), wood_a if i % 2 else wood_b)
    B.box((0, 3.5, 0.025), (7.0, 17, 0.03), real.fabric("1D2F7A"))
    for sx in (-1, 1):
        B.box((sx * 3.55, 3.5, 0.04), (0.14, 17, 0.02), gold)
    # the back wall: dark cherry, fluted panels, a gold chair rail and cornice
    B.box((0, 11.8, 5.0), (32, 0.4, 10), cherry)
    for i in range(-15, 16):
        B.box((i * 1.0, 11.55, 4.6), (0.6, 0.1, 6.6), cherry2 if i % 2 else cherry, bev=0.02)
    B.box((0, 11.45, 1.7), (32, 0.14, 0.12), gold)
    B.box((0, 11.45, 8.0), (32, 0.14, 0.12), gold)
    B.box((0, 11.45, 9.85), (32, 0.3, 0.3), gold)
    for sx in (-1, 1):                                   # tall glowing glass panels, left and right
        for k, col in enumerate(("hot", "cyan", "violet", "gold")):
            x = sx * (9.4 + k * 1.45)
            B.box((x, 11.4, 5.3), (1.2, 0.06, 5.0), kit.glow(SH[col], 2.2))
            B.box((x, 11.36, 5.3), (1.32, 0.05, 5.12), gold)
    # the emblem: a gold ring and a pair of scales (shapes only, no writing)
    kit.cube((0, 11.2, 6.7), (0.16, 0.16, 3.6), gold)
    kit.cube((0, 11.2, 7.9), (4.0, 0.14, 0.14), gold)
    for sx in (-1, 1):
        kit.cyl((sx * 1.9, 11.2, 6.55), 0.78, 0.07, gold, 32)
        for dx in (-0.55, 0.55):
            kit.cube((sx * 1.9 + dx * 0.5, 11.2, 7.25), (0.03, 0.03, 1.4), gold, rz=0)
    torus((0, 11.4, 6.9), 3.3, 0.13, kit.glow("FFC43D", 4.0), segs=64)
    # law-book shelves flank the bench, a notice wall at both ends
    dress.shelves((-6.6, 11.1, 0), "office", w=3.8, h=5.0, seed=51)
    dress.shelves((6.6, 11.1, 0), "office", w=3.8, h=5.0, seed=52)
    dress.wall(-13.5, -11.0, 11.3, "office", z0=0.6, z1=4.5, density=0.8, seed=53)
    dress.wall(11.0, 13.5, 11.3, "office", z0=0.6, z1=4.5, density=0.8, seed=54)
    # the judge's dais and bench (Silver stands behind it)
    B.box((0, 8.7, DAIS_Z / 2), (13, 4.0, DAIS_Z), cherry2)
    B.box((0, 6.35, 0.2), (5.0, 0.9, 0.4), cherry2)                    # a step
    B.box((0, 6.75, 0.775), (10.6, 0.6, 1.55), cherry, bev=0.03)
    for k in range(-5, 6):
        B.box((k * 0.95, 6.43, 0.8), (0.5, 0.05, 1.1), cherry2)
    B.box((0, 6.42, 1.5), (10.4, 0.08, 0.1), gold)
    B.box((0, 6.42, 0.08), (10.4, 0.06, 0.06), kit.glow(SH["violet"], 3.0))
    B.box((0, 7.1, 1.63), (11.2, 1.8, 0.12), cherry, bev=0.03)
    B.box((-1.6, 6.55, 1.0), (1.4, 0.04, 0.36), gold)                  # a blank brass name plate
    # the witness stand (Buddy)
    B.box((-2.4, 1.0, 0.2), (3.4, 2.8, 0.4), cherry2)
    B.box((-2.4, -0.2, 0.62), (3.4, 0.16, 0.46), cherry, bev=0.02)
    B.box((-2.4, -0.2, 0.86), (3.5, 0.2, 0.05), gold)
    for sx in (-1, 1):
        B.box((-2.4 + sx * 1.7, 1.0, 0.62), (0.16, 2.6, 0.46), cherry, bev=0.02)
    # the exhibit pedestal under its own spot
    B.cyl((PED[0], PED[1], PED_TOP / 2), 1.05, PED_TOP, kit.mat("3A1B6B", 0.25, coat=0.6), 32)
    B.cyl((PED[0], PED[1] - 0.0, PED_TOP + 0.01), 1.1, 0.04, kit.mat("2A0F4A", 0.45, coat=0.3), 32)
    for k in range(24):                                          # a ring of bulbs round the pedestal's top edge
        a = k * math.tau / 24
        B.ball((PED[0] + math.cos(a) * 1.08, PED[1] + math.sin(a) * 1.08, PED_TOP + 0.04), 0.06, kit.glow("FFE3A0", 6.0), 1)
    B.box((PED[0], PED[1] - 1.06, 0.5), (1.1, 0.04, 0.5), kit.glow(SH["hot"], 2.4))
    # gallery rail and a plant near the lens (soft foreground), bulbs over the court
    dress.near((-6.4, -2.0, 0), "railing", s=1.3)
    dress.near((6.4, -2.2, 0), "plant", s=2.0)
    dress.near((-4.3, -5.4, 0), "plant", s=1.2)                 # soft green at the edge of the hook frame
    dress.overhead(-10, 10, 3.5, 7.4, "bulbs", sag=0.8)
    dress.overhead(-10, 10, 9.0, 8.4, "bulbs", sag=0.5)
    dress.flush("court_dressing")
    # the gavel on its block, right of Silver; it slams at the verdict
    kit.cyl((1.9, 7.0, 1.73), 0.3, 0.14, kit.mat("3A1B10", 0.3, coat=0.4), 20)
    gav = kit.empty((2.35, 7.0, 2.35), "gavel")
    attach([kit.cyl((-0.35, 0, -0.05), 0.05, 0.8, kit.mat("6E3822", 0.4), 10, rot=(0, math.pi / 2, 0)),
            kit.cyl((-0.78, 0, -0.05), 0.2, 0.55, kit.mat("8A4B2A", 0.3, coat=0.5), 20, rot=(math.pi / 2, 0, 0)),
            kit.cyl((-0.78, 0, -0.05), 0.21, 0.05, gold, 20, rot=(math.pi / 2, 0, 0))], gav)
    gav.location = (2.2, 7.0, 1.95)
    for t, ry in ((0, 0.5), (10.55, 0.5), (10.85, 0.9), (10.93, 0.0), (11.05, 0.12), (11.15, 0.0), (11.5, 0.0), (12.5, 0.5)):
        kit.key(gav, "rotation_euler", F(t) if t else 1, (0, ry, 0))
    # the exhibits
    cup1 = coffee_cup((PED[0], PED[1], PED_TOP + 0.04), 0.95)
    pop_in(cup1, F(2.04), F(4.6), 0.95)
    ap = apps_exhibit((PED[0], PED[1], PED_TOP + 0.03))
    pop_in(ap, F(4.6), F(7.66))
    gm = gym_exhibit((PED[0], PED[1], PED_TOP + 0.04))
    pop_in(gm, F(7.66), F(10.85))
    # the studio around the set: truss, lamps, audience, tape marks, a camera
    retro.studio(audience=True, camera=True)
    # light: warm key on Buddy and the pedestal, a spot on the exhibits, a stern key on the judge
    retro.lights(hero=(-1.4, 1.2, 2.2), power=1.15)
    sp = bpy.data.lights.new("exhibit_spot", "SPOT"); sp.energy = 3200; sp.spot_size = math.radians(30); sp.spot_blend = 0.4
    sp.color = kit.rgb("FFF1D6")[:3]; sp.shadow_soft_size = 0.2
    spo = bpy.data.objects.new("exhibit_spot", sp); bpy.context.scene.collection.objects.link(spo)
    spo.location = (PED[0] + 0.5, PED[1] - 3.0, 9.0); kit.aim(spo, Vector((PED[0], PED[1], PED_TOP + 0.5)))
    kit.area("judge_key", (-4, 2.5, 7.5), (0.4, 7.9, 2.8), 2600, "FFE6BF", 4)
    kit.area("judge_rim", (6, 12.5, 6), (0.4, 7.9, 2.8), 1700, SH["hot"], 3)
    kit.area("bench_fill", (0, -2, 5), (0, 6.5, 1.8), 700, "E8E0FF", 8)
    # the characters
    b1 = hero(loc=(-2.4, 1.0, 0.4), rz=0.42)
    s1 = judge(loc=(0.4, 7.9, DAIS_Z), rz=-0.12)

# =====================================================================================================
# PLACE 2: the morning-show lounge (the glow-up)
# =====================================================================================================
TABLE = (1.5, 3.9)
BOXP = (1.5, 3.9)
with D.place("lounge", exposure=0.25, bounds=((-9.5, -7.5, 0.1), (9.5, 9.0, 9.2))):
    kit.night_sky(top="5AA4F2", mid="A9D3FA", horizon="FFE7C4", strength=1.1, light=1.4)
    peach, peach2 = kit.mat("F2A98A", 0.55, bump=0.05, scale=30), kit.mat("F7C3A2", 0.55, bump=0.05, scale=30)
    cream, teal = kit.mat("FFF1DA", 0.4, coat=0.2), real.fabric("1FA8A0")
    sunny = kit.mat("FFC43D", 0.25, 1.0)
    plank_a, plank_b = kit.mat("D9B98A", 0.25, coat=0.35, bump=0.06, scale=40), kit.mat("CFAA78", 0.25, coat=0.35, bump=0.06, scale=40)
    kit.plane((0, 2, -0.02), (60, 50), kit.mat("B58E5E", 0.3))
    for i in range(-11, 11):
        B.box((i * 0.9 + 0.45, 1.5, 0.0), (0.88, 24, 0.02), plank_a if i % 2 else plank_b)
    # the back wall with two big arched-look windows, the city beyond
    WZ0, WZ1 = 2.3, 7.7
    for (x0, x1) in ((-13, -7.2), (-2.8, 2.8), (7.2, 13)):
        B.box(((x0 + x1) / 2, 9.7, 5.0), (x1 - x0, 0.4, 10), peach)
    for (x0, x1) in ((-7.2, -2.8), (2.8, 7.2)):
        xc, w = (x0 + x1) / 2, x1 - x0
        B.box((xc, 9.7, WZ0 / 2), (w, 0.4, WZ0), peach2)
        B.box((xc, 9.7, (WZ1 + 10) / 2), (w, 0.4, 10 - WZ1), peach2)
        for z in (WZ0, WZ1):
            B.box((xc, 9.45, z), (w + 0.3, 0.3, 0.22), cream)
        for x in (x0, x1, xc):
            B.box((x, 9.45, (WZ0 + WZ1) / 2), (0.2, 0.3, WZ1 - WZ0), cream)
        B.box((xc, 9.45, (WZ0 + WZ1) / 2 + 0.6), (w, 0.1, 0.1), cream)
    dress.backdrop(10.6, width=70, kind="city", rows=3, night=False, scale=0.55, seed=61)
    # a giant retro sun sign on the middle pier (glowing shapes only)
    SUNC = (0.0, 9.42, 5.6)
    B.box((SUNC[0], SUNC[1] + 0.02, SUNC[2]), (4.6, 0.04, 4.6), kit.mat("F7D8B8", 0.5))
    for k in range(16):
        a = k * math.tau / 16
        B.box((SUNC[0] + math.cos(a) * 2.0, SUNC[1] - 0.04, SUNC[2] + math.sin(a) * 2.0), (0.7, 0.06, 0.16),
              kit.glow("FFC43D" if k % 2 else "FF6B6B", 3.0), rot=(0, -a, 0))
    B.cyl((SUNC[0], SUNC[1] - 0.04, SUNC[2]), 1.15, 0.08, kit.glow("FFC43D", 3.5), 40, rot=(math.pi / 2, 0, 0))
    B.cyl((SUNC[0], SUNC[1] - 0.08, SUNC[2]), 0.8, 0.06, kit.glow("FF8A4A", 3.0), 40, rot=(math.pi / 2, 0, 0))
    # side walls with hung pictures, ceiling
    for sx in (-1, 1):
        B.box((sx * 11.8, 1.5, 4.8), (0.4, 24, 9.6), peach)
        B.box((sx * 11.55, 1.5, 0.9), (0.14, 24, 0.12), cream)
        for k, (yy, cc) in enumerate(((6.8, "21E6FF"), (3.2, "FF2E88"), (-0.4, "B6FF2E"), (-4.0, "7A2BFF"))):
            B.box((sx * 11.55, yy, 4.6), (0.1, 2.0, 2.6), cream)
            B.box((sx * 11.5, yy, 4.6), (0.06, 1.7, 2.3), kit.mat(cc, 0.5))
            B.box((sx * 11.46, yy, 4.4), (0.04, 0.9, 1.1), kit.mat("FFF1DA", 0.6))
    kit.plane((0, 1.5, 9.8), (26, 30), kit.mat("FBE9D0", 0.7))
    for yy in (0.0, 4.0, 8.0):
        for xx in (-6.0, -2.0, 2.0, 6.0):
            B.cyl((xx, yy, 8.5), 0.012, 2.6, kit.mat("1A1A1A", 0.5), 6)
            kit.ball((xx, yy, 7.15), 0.34, kit.glow("FFE3B5", 8.0), 14)
    # the teal sofa behind the group, cushions, plants, a rug
    B.box((1.0, 7.6, 0.45), (9.4, 2.0, 0.9), teal)
    B.box((1.0, 8.5, 1.5), (9.4, 0.5, 1.9), teal)
    for sx in (-1, 1):
        B.box((1.0 + sx * 4.8, 7.6, 0.95), (0.6, 2.0, 1.1), teal)
    for k, cc in enumerate(("FFC43D", "FF6B6B", "F7F0E0", "FFC43D", "7A2BFF")):
        B.box((-2.6 + k * 2.4, 7.4, 1.2), (0.9, 0.3, 0.8), real.fabric(cc), rot=(0.2, 0, 0.1 * (k - 2)))
    B.cyl((TABLE[0], TABLE[1], 0.012), 5.2, 0.024, real.fabric("F2D7A0"), 64)
    B.cyl((TABLE[0], TABLE[1], 0.026), 4.0, 0.01, real.fabric("FF8A4A"), 64)
    real.plant((-7.2, 6.2, 0), 2.6)
    real.plant((8.0, 6.6, 0), 2.4)
    dress.shelves((-10.2, 9.0, 0), "home", w=3.2, h=5.2, seed=62)
    dress.shelves((10.2, 9.0, 0), "home", w=3.2, h=5.2, seed=63)
    dress.overhead(-9, 9, 5.0, 8.3, "bunting", sag=0.9)
    dress.near((-5.8, -2.6, 0), "plant", s=2.0)
    dress.near((8.6, -1.6, 0), "plant", s=1.7)
    # the low table with the savings box (the coffee stays on it)
    TZ = 0.66
    wood2 = kit.mat("8A5A3A", 0.3, coat=0.4)
    B.box((TABLE[0], TABLE[1], TZ), (3.3, 1.9, 0.12), wood2, bev=0.02)
    for sx in (-1, 1):
        for sy in (-1, 1):
            B.box((TABLE[0] + sx * 1.5, TABLE[1] + sy * 0.8, TZ / 2 - 0.03), (0.14, 0.14, TZ - 0.06), kit.mat("3A2416", 0.5))
    B.flush("lounge_detail")
    dress.flush("lounge_dressing")
    box = kit.empty((0, 0, 0), "savings_box")
    attach([kit.cube((0, 0, 0.45), (1.4, 1.0, 0.9), kit.mat("1FA8A0", 0.3, coat=0.5), bev=0.04),
            kit.cube((0, 0, 0.93), (1.5, 1.1, 0.1), gold if False else kit.mat("FFC43D", 0.25, 1.0), bev=0.02),
            kit.cube((0, 0, 0.99), (0.7, 0.07, 0.02), kit.mat("0A0A0A", 0.4)),
            kit.cube((0, -0.52, 0.45), (1.0, 0.03, 0.4), kit.glow("2BD97F", 2.2)),
            kit.cube((0, -0.52, 0.8), (1.46, 0.03, 0.06), kit.mat("FFC43D", 0.25, 1.0))], box)
    box.location = (BOXP[0], BOXP[1], TZ + 0.06)
    cup2 = coffee_cup((0.35, 3.55, TZ + 0.06), 0.4)
    cup3 = coffee_cup((2.7, 4.2, TZ + 0.06), 0.4)
    # coins drop into the slot, one by one, while the 1,900 is read out (8 coins, all falling flat)
    SLOT = Vector((BOXP[0], BOXP[1], TZ + 1.1))
    for n in range(8):
        c = kit.coin((0, 0, -50), 0.42)
        f0 = F(14.95) + n * 6
        kit.show_between(c, f0, f0 + 20)
        for s in range(0, 19, 2):
            u = s / 18
            kit.key(c, "location", f0 + s, (SLOT.x + (n % 3 - 1) * 0.02, SLOT.y, SLOT.z + 5.5 * (1 - u * u)))
            kit.key(c, "rotation_euler", f0 + s, (2.4 * u * (1 + n % 2), 0.5 * u, 0.0))
    kit.confetti((1.5, 4.0, 6.0), F(17.3), n=70, spread=3.0)
    # light: sunny morning, warm and bright; pink and cyan TV rims stay faint
    kit.area("sun_a", (-3, 15, 9), (1.5, 4.0, 2.0), 5200, "FFF4DC", 6)
    kit.area("lk", (-5, -7, 7), (1.2, 3.8, 1.8), 4300, "FFF4E0", 7)
    kit.area("fl", (7, -6, 4), (1.2, 3.8, 1.6), 1900, "FFE8D8", 7)
    retro.lights(hero=(1.2, 3.8, 1.8), power=0.55)
    b2 = hero(loc=(-1.0, 3.5, 0), rz=0.38)
    s2 = judge(loc=(4.1, 3.7, 0), rz=-0.42)

# =====================================================================================================
# the characters' acting (moods and body language), on the story's beats
# =====================================================================================================
def act(b, moods, poses):
    for t, m in moods:
        b.mood(m, F(t) if t else 1)
    for i, (t0, kw) in enumerate(poses):
        t1 = poses[i + 1][0] if i + 1 < len(poses) else None
        b.pose(F(t0) if t0 else 1, (F(t1) - 1) if t1 else FRAMES, **kw)
    b.finish(FRAMES)


# Buddy in the stand: worried -> proud of the coffee -> uneasy -> caught -> relieved -> glow-up grin
act(b1, ((0, "worried"), (2.04, "grin"), (4.6, "worried"), (7.66, "shocked"), (10.85, "sad"), (12.7, "happy"), (14.68, "smug")),
    ((0, dict(bob=1.0)), (2.04, dict(bob=1.2, point=0.5)), (4.6, dict(bob=0.6, lean=-0.4)), (7.66, dict(bob=0.5, lean=-0.6)),
     (10.85, dict(bob=0.3, lean=-0.3)), (12.7, dict(cheer=0.4)), (14.68, dict(bob=1.0))))
# Silver on the bench: stern, then deadpan, then the gavel
act(s1, ((0, "determined"), (2.04, "smug"), (4.6, "bored"), (7.66, "smug"), (10.85, "determined"), (12.6, "wink"), (14.68, "grin")),
    ((0, dict(bob=0.8)), (2.04, dict(bob=0.8, point=0.5)), (4.6, dict(bob=0.6, point=0.8)), (7.66, dict(bob=0.6, point=0.6)),
     (10.4, dict(bob=0.3, hold=1.0)), (11.2, dict(bob=0.8, hold=0.3)), (12.6, dict(bob=1.0, wave=0.4)), (14.68, dict(bob=0.8))))
# the lounge: Buddy delighted and smug, Silver proud with a coffee
act(b2, ((0, "smug"), (14.68, "smug"), (15.5, "grin"), (17.24, "happy"), (19.78, "wink"), (21.9, "grin")),
    ((0, dict(bob=1.0)), (14.68, dict(bob=1.0, point=0.6)), (16.0, dict(bob=1.2)), (17.24, dict(cheer=0.5)),
     (19.78, dict(bob=1.0, hold=0.6)), (21.9, dict(bob=1.0, wave=0.7))))
act(s2, ((0, "grin"), (14.68, "grin"), (17.24, "happy"), (19.78, "smug"), (21.9, "wink")),
    ((0, dict(bob=1.0)), (14.68, dict(bob=1.0, hold=0.5)), (17.24, dict(bob=1.0, cheer=0.3)), (19.78, dict(bob=1.0, point=0.6)),
     (21.9, dict(bob=1.0, wave=0.5))))

# =====================================================================================================
# THE FILM (cut on the beat: 94 bpm = 0.638 s a beat; cuts at 2.04, 4.60, 7.66, 10.85, 14.68, 17.24, 19.78, 21.9)
# =====================================================================================================
EX = (PED[0], PED[1], PED_TOP)
D.shot(0.0, 2.04, "court", b1, size="full", angle="eye", move="dolly_in", pos=(-1.8, -7.2, 1.7), look=(-1.8, 6.0, 3.0),
       note="hook: the bang over the court, Buddy drops into the witness stand, the bench and Silver behind")
D.shot(2.04, 4.6, "court", EX, size="close", angle="low", move="dolly_in", height=2.3, frame="center", screen_y=0.6,
       note="second look: Exhibit A, the big coffee cup pops onto the pedestal")
D.shot(4.6, 7.66, "court", (-1.5, 1.0, 0.4), size="medium", angle="eye", move="truck_right", height=2.5, frame="center",
       note="Exhibit B: three streaming apps, one lit, beside worried Buddy")
D.shot(7.66, 10.85, "court", EX, size="close", angle="top", move="dolly_in", height=2.1, frame="center",
       note="Exhibit C: the dusty gym pass and dumbbell from straight above")
D.shot(10.85, 14.68, "court", s1, size="medium", angle="low", move="dolly_in", frame="center", into="smash",
       note="the verdict: Silver bangs the gavel from a low angle (a vision-mixer hard cut)")
D.shot(14.68, 17.24, "lounge", (1.2, 3.8, 0.0), size="wide", angle="high", move="crane_down", height=2.5, into="dip",
       note="new place: the morning-show lounge, coins drop into the savings box (1,900)")
D.shot(17.24, 19.78, "lounge", b2, size="close", angle="eye", move="dolly_in", frame="left", screen_y=0.72, into="smash",
       note="the peak: Buddy's smug face, nearly still, while 22,800 a year is read out")
D.shot(19.78, 21.9, "lounge", s2, size="medium", angle="low", move="arc_right", frame="right",
       note="the question to the viewer: Silver raises the coffee")
D.shot(21.9, 24.0, "lounge", (1.2, 3.8, 0.0), size="wide", angle="low", move="crane_up", height=2.5,
       note="release: the whole bright lounge, the call to action")
D.punch(10.9, 1.0)
D.flash(12.7, 0.5)
D.finish()

# =====================================================================================================
# TEXT (every string is in meta.json)
# =====================================================================================================
ov = Overlay(S)
# the hook, on the bang and the landing
ov.text("WHERE DID HIS", "line", 1, F(2.04), y=0.14)
ov.text("SALARY GO?", "line", F(0.2), F(2.04), y=0.225, hi="SALARY", pop="slam")
ov.text("SPENDING COURT", "label", F(0.5), F(2.04), y=0.31, color="mint", pop="slam")
# Exhibit A
ov.text("EXHIBIT A", "label", F(2.04), F(4.6), y=0.125, color="mint", pop="slam")
ov.text("CAFÉ COFFEE", "line", F(2.12), F(4.6), y=0.19, hi="COFFEE", pop="slam")
ov.text("₹400 every Saturday", "label", F(2.3), F(4.6), y=0.265, color="gold")
ov.text("He loves it.", "label", F(2.5), F(4.6), y=0.325)
# Exhibit B
ov.text("EXHIBIT B", "label", F(4.6), F(7.66), y=0.125, color="mint", pop="slam")
ov.text("3 STREAMING APPS", "line", F(4.68), F(7.66), y=0.19, hi="3", pop="slam")
ov.text("₹200 each, every month", "label", F(4.9), F(7.66), y=0.265, color="gold")
ov.text("He watches one.", "label", F(5.5), F(7.66), y=0.325)
# Exhibit C
ov.text("EXHIBIT C", "label", F(7.66), F(10.85), y=0.125, color="mint", pop="slam")
ov.text("GYM PASS", "line", F(7.74), F(10.85), y=0.19, hi="GYM", pop="slam")
ov.text("₹1,500 every month", "label", F(7.95), F(10.85), y=0.265, color="gold")
ov.text("He went twice.", "label", F(8.6), F(10.85), y=0.325)
# the verdict
ov.text("VERDICT", "label", F(10.85), F(14.68), y=0.125, color="mint", pop="slam")
ov.text("UNUSED THINGS", "line", F(10.95), F(14.68), y=0.19, hi="UNUSED", pop="slam")
ov.text("ATE IT.", "line", F(11.4), F(14.68), y=0.27, hi="IT.", pop="slam")
ov.text("The coffee stays.", "label", F(12.5), F(14.68), y=0.345, color="mint")
# the glow-up
ov.text("NEXT SALARY DAY", "label", F(14.68), F(17.24), y=0.125, color="mint", pop="slam", plate=True)
ov.text("₹1,900", "hero", F(14.85), F(17.24), y=0.2, color="gold", pop="slam", plate=True)
ov.text("to savings first", "label", F(14.95), F(17.24), y=0.31, plate=True)
ov.text("2 apps + gym pass", "label", F(15.1), F(17.24), y=0.375, plate=True)
ov.text("IN A YEAR", "label", F(17.24), F(19.78), y=0.125, color="mint", pop="slam", plate=True)
ov.text("₹22,800", "hero", F(17.3), F(19.78), y=0.21, color="gold", pop="slam", plate=True)
# the question and the call to action
ov.text("WHAT WOULD YOU", "line", F(19.78), F(21.9), y=0.15, pop="slam", plate=True)
ov.text("GET ROASTED FOR?", "line", F(19.9), F(21.9), y=0.235, hi="ROASTED", pop="slam", plate=True)
ov.text("Follow RXT for better", "label", F(21.9), None, y=0.15, hi="RXT", pop="slam", plate=True)
ov.text("financial health", "label", F(22.0), None, y=0.215, pop="slam", plate=True)

render.run(S, ov, render.cli())
