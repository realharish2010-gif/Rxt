"""RXT Reel: RED FLAG, GREEN FLAG "Would you date him?" Style: Retro 90s TV.

A 90s TV dating show replays Buddy's first date on hidden camera; each money move gets a verdict
when the studio's giant heart arch floods red or green. Two places, filmed with film.Director:
  show        the dating-show studio at night: a giant heart arch of bulbs and neon (it changes colour
              with the verdict), two neon flag signs, a turntable stage with a bulb ring, a pink neon
              heart in the glossy floor, a turning mirror ball, a bulb-lit staircase, a loveseat with
              roses, a CRT monitor replaying the date, truss and audience.
  restaurant  the hidden-camera first date: a cosy family restaurant at night, a table for two with
              a checked cloth, a candle, steel tumblers and plates, red booths, other tables, pendant
              lamps, a ceiling fan, a framed-picture wall, a cash counter with a bell and sweets,
              a big window onto a lit street, a plant by the hidden camera.
No readable writing anywhere in the sets: every word is overlay text from meta.json.

The money (computed here, checked against the words on screen):
  the dinner bill for two is 1,600; split in two, 1,600 / 2 = 800 each (Buddy and Silver).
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
BILL = 1600
EACH = BILL // 2
assert (inr(BILL), inr(EACH)) == ("₹1,600", "₹800")

# ---- the cut list (seconds), on the voice lines ----
T = [0.0, 2.5, 4.5, 6.0, 8.5, 10.5, 12.0, 14.3, 17.0, 19.7, 21.4, 24.0]

kit.reset(seed=1221)
random.seed(1221)
S = render.setup(frames=FRAMES, samples=12)
retro.look()
S.cycles.max_bounces = 5
D = film.Director(S, FRAMES)


def hero(**kw):             # Buddy: the same in every place
    return Buddy(hat="beanie", seed=3, **kw)


def date(**kw):             # Silver, his date (only in the restaurant)
    return Buddy(metal="silver", scale=0.95, seed=5, **kw)


def attach(parts, root):
    for p in parts:
        p.parent = root


def constant(idblock):
    ad = idblock.animation_data
    if ad and ad.action:
        for fc in film._fcurves(ad.action):
            for k in fc.keyframe_points:
                k.interpolation = "CONSTANT"


def linear(o):
    if o.animation_data and o.animation_data.action:
        for fc in film._fcurves(o.animation_data.action):
            for k in fc.keyframe_points:
                k.interpolation = "LINEAR"


# ---- the verdict colours: idle pink, then green, red, a flicker, green, idle again ----
PINK, GREEN, RED = "FF2E88", "2BFF7A", "FF1E1E"
FL = F(17.0)
VERDICT = [(1, PINK), (F(6.0) + 2, GREEN), (F(12.0) + 4, RED),
           (FL, GREEN), (FL + 3, RED), (FL + 6, GREEN), (FL + 9, RED), (F(17.35), GREEN), (F(21.4), PINK)]
FLAG_L = [(f, RED if c == PINK else c) for f, c in VERDICT]     # idle: left flag red, right flag green
FLAG_R = [(f, GREEN if c == PINK else c) for f, c in VERDICT]


def verdict_glow(name, states, strength):
    """An emission material whose colour follows the verdict (keyed, constant steps)."""
    m = bpy.data.materials.new("glow_verdict_" + name); m.use_nodes = True
    nt = m.node_tree; nt.nodes.clear()
    e = nt.nodes.new("ShaderNodeEmission"); e.inputs["Strength"].default_value = strength
    o = nt.nodes.new("ShaderNodeOutputMaterial"); nt.links.new(e.outputs[0], o.inputs["Surface"])
    kit.no_light_sampling(m)
    for f, c in states:
        e.inputs["Color"].default_value = kit.rgb(c)
        e.inputs["Color"].keyframe_insert("default_value", frame=f)
    constant(nt)
    return m


def verdict_light(name, loc, target, energy, size, states):
    o = kit.area(name, loc, target, energy, PINK, size)
    for f, c in states:
        o.data.color = kit.rgb(c)[:3]
        o.data.keyframe_insert("color", frame=f)
    constant(o.data)
    return o


def heart_pts(cx, y, cz, s, n=64, plane="xz"):
    pts = []
    for k in range(n):
        t = k * math.tau / n
        hx = 16 * math.sin(t) ** 3
        hz = 13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)
        pts.append((cx + hx * s, y, cz + hz * s) if plane == "xz" else (cx + hx * s, y + hz * s, cz))
    return pts


def closed_tube(pts, r, m, name):
    o = kit.tube(pts + [pts[0]], r, m, name)
    o.data.splines[0].use_cyclic_u = True
    return o


# =====================================================================================================
# PLACE 1: the dating-show studio
# =====================================================================================================
BX, BY = 0.0, 1.5             # Buddy's mark on the turntable
TT_Z = 0.3
with D.place("show", exposure=0.0):
    kit.night_sky(top="0C0414", mid="22072E", horizon="3E0C48", strength=0.6, light=0.8)
    kit.plane((0, 6, 0), (60, 50), kit.mat("12060F", 0.1, coat=0.7))
    # a pink neon heart inlaid in the floor round the turntable, and thin floor rays
    closed_tube(heart_pts(BX, BY + 0.55, 0.02, 0.17, 72, plane="xy"), 0.04, kit.glow(SH["hot"], 4.0), "floor_heart")
    for k in range(10):
        a = -0.9 + k * 0.2
        B.box((BX + math.sin(a) * 6.0, BY - 1.0 + math.cos(a) * 1.5, 0.004), (0.05, 7.0, 0.004),
              kit.mat("3A1030", 0.3), rz=-a)
    # the turntable stage with a bulb ring
    B.cyl((BX, BY, TT_Z / 2), 1.75, TT_Z, kit.mat("2A0A34", 0.25, coat=0.6), 48)
    B.cyl((BX, BY, TT_Z + 0.005), 1.55, 0.01, kit.mat("FF5DA8", 0.3, coat=0.8), 48)
    for k in range(28):
        a = k * math.tau / 28
        B.ball((BX + math.cos(a) * 1.68, BY + math.sin(a) * 1.68, TT_Z - 0.06), 0.06, kit.glow("FFE9C2", 9.0), 1)
    # the back wall: deep magenta glitter, stars, chaser-bulb columns
    B.box((0, 9.0, 6.0), (40, 0.3, 12), kit.mat("2A0A2E", 0.45, bump=0.3, scale=80))
    for _ in range(26):
        x = random.uniform(-14, 14)
        if abs(x) < 5.2:
            x += 10.5 * (1 if x >= 0 else -1)
        retro.star((x, 8.8, random.uniform(1.6, 11)), random.uniform(0.18, 0.45), random.choice(["gold", "hot", "cyan"]))
    for x in (-9.0, 9.0):
        B.box((x, 8.6, 4.5), (0.5, 0.3, 9.0), kit.mat("C9CDD2", 0.25, 1.0))
        for k in range(18):
            B.ball((x, 8.42, 0.6 + k * 0.48), 0.1, kit.glow("FFF2C2" if k % 2 else "FF8AC4", 9.0), 1)
    # THE HEART ARCH: a fat neon outline, a ring of bulbs, an inner neon heart (all take the verdict colour)
    HY, HZ, HS = 7.2, 4.95, 0.27
    closed_tube(heart_pts(0, HY, HZ, HS, 90), 0.11, verdict_glow("heart", VERDICT, 7.0), "heart_neon")
    closed_tube(heart_pts(0, HY + 0.05, HZ + 0.25, HS * 0.8, 80), 0.05, verdict_glow("heart_in", VERDICT, 4.0), "heart_inner")
    bulbm = verdict_glow("heart_bulbs", VERDICT, 12.0)
    hb = real.Batch()
    for p in heart_pts(0, HY - 0.18, HZ, HS * 1.07, 58):
        hb.ball(p, 0.13, bulbm, 1)
    hb.flush("heart_bulbs")
    # a chrome frame behind the heart (a big panel the colour reflects on) hung with a 90s bead curtain
    B.box((0, HY + 0.35, HZ - 0.4), (9.6, 0.12, 8.4), kit.mat("1A0820", 0.2, 0.6, coat=0.5))
    beads = [kit.mat("E6E9EE", 0.1, 1.0), kit.mat("FF8AC4", 0.15, 0.8), kit.mat("C9A8FF", 0.15, 0.8)]
    for i in range(40):
        x = -4.7 + i * 0.24
        sag = 0.25 * math.sin(i * 0.7)
        for j in range(30):
            B.ball((x, HY + 0.22, 1.0 + j * 0.25 + sag * (j / 30)), 0.05, beads[(i + j) % 3], 1)
        B.box((x, HY + 0.22, 4.75), (0.012, 0.012, 7.5), kit.mat("8E9299", 0.3, 1.0))
    # two neon flag signs on chrome poles (idle: a red one and a green one)
    for side, states in ((-1, FLAG_L), (1, FLAG_R)):
        px = side * 6.3
        kit.cyl((px, 7.4, 3.6), 0.09, 7.2, kit.mat("C9CDD2", 0.2, 1.0), 16)
        kit.ball((px, 7.4, 7.3), 0.18, kit.mat("FFC43D", 0.25, 1.0), 16)
        fm = verdict_glow(f"flag{side}", states, 5.0)
        fl = kit.cube((px - side * 1.15, 7.4, 6.2), (2.1, 0.08, 1.35), fm)
        fl.rotation_euler.y = side * 0.05
        real.breeze(fl, strength=0.03, speed=0.4)
    # a turning mirror ball
    mb = kit.ball((0, 4.0, 9.6), 0.75, kit.mat("E6E9EE", 0.08, 1.0), 16)
    for f_, rz in ((1, 0.0), (FRAMES, math.tau * 0.7)):
        kit.key(mb, "rotation_euler", f_, (0, 0, rz))
    linear(mb)
    kit.cyl((0, 4.0, 10.6), 0.02, 1.4, kit.mat("2A2A2E", 0.4, 0.6), 8)
    # stage right: a curved staircase with bulb-lit steps and a chrome rail
    for k in range(7):
        a = 0.35 + k * 0.14
        x, y = 3.0 + math.cos(a) * 3.2, 4.2 + math.sin(a) * 2.2
        z = 0.2 + k * 0.38
        B.box((x, y, z / 2 + 0.1), (1.8, 0.75, z + 0.2), kit.mat("F2E8F0", 0.25, coat=0.6), rz=a)
        B.box((x - math.sin(a) * 0.0, y - 0.39, z + 0.15), (1.7, 0.04, 0.06), kit.glow("FF8AC4", 5.0), rz=a)
    rail = [(3.0 + math.cos(0.35 + k * 0.14) * 3.95, 4.2 + math.sin(0.35 + k * 0.14) * 2.7, 1.3 + k * 0.38) for k in range(7)]
    kit.tube(rail, 0.04, kit.mat("C9CDD2", 0.2, 1.0), "rail")
    # stage left: a loveseat with a side table of roses, the replay monitor on a rolling stand
    real.sofa((-5.2, 4.6, 0), w=2.8, col="C2185B", rz=0.25)
    B.cyl((-3.4, 4.2, 0.45), 0.35, 0.9, kit.mat("F2E8F0", 0.3, coat=0.5), 24)
    B.cyl((-3.4, 4.2, 1.1), 0.12, 0.4, kit.mat("BFE6F0", 0.1, coat=1.0), 16)
    for k in range(7):
        a = k * math.tau / 7
        B.ball((-3.4 + math.cos(a) * 0.14, 4.2 + math.sin(a) * 0.14, 1.42 + (k % 2) * 0.08), 0.09, kit.mat("C8102E", 0.5), 1)
    TVX, TVY = -3.3, 1.2
    B.box((TVX, TVY, 0.08), (1.4, 0.9, 0.1), kit.mat("2A2A2E", 0.4, 0.5))
    for dx in (-0.6, 0.6):
        for dy in (-0.35, 0.35):
            B.cyl((TVX + dx, TVY + dy, 0.05), 0.06, 0.06, kit.mat("111111", 0.6), 10, rot=(0, math.pi / 2, 0))
    B.box((TVX, TVY, 0.75), (0.1, 0.1, 1.3), kit.mat("C9CDD2", 0.2, 1.0))
    B.box((TVX, TVY, 1.95), (1.9, 1.3, 1.45), kit.mat("5A1A4A", 0.35, coat=0.5))
    B.box((TVX, TVY - 0.64, 1.95), (1.75, 0.04, 1.3), kit.mat("15151A", 0.4))
    kit.cube((TVX - 0.15, TVY - 0.67, 1.97), (1.35, 0.03, 1.0), kit.glow("3A6BFF", 1.8))
    for dx, col in ((-0.45, "FFC43D"), (0.15, "C9D1DA")):          # the date on the replay: two coins at a table
        kit.cyl((TVX + dx, TVY - 0.7, 2.05), 0.2, 0.02, kit.glow(col, 2.4), 20, rot=(math.pi / 2, 0, 0))
    kit.cube((TVX - 0.15, TVY - 0.7, 1.72), (0.9, 0.02, 0.1), kit.glow("E0322F", 2.0))
    for k in range(2):                                              # knobs
        B.cyl((TVX + 0.72, TVY - 0.68, 2.2 - k * 0.35), 0.08, 0.06, kit.mat("C9CDD2", 0.2, 1.0), 16, rot=(math.pi / 2, 0, 0))
    B.flush("show_detail")
    retro.studio(audience=True, camera=True)
    dress.overhead(-8, 8, 6.0, 9.4, "bulbs", sag=0.6)
    dress.overhead(-8, 8, 3.0, 8.8, "bunting", sag=0.5)
    dress.near((3.6, -2.4, 0), "crates", rz=0.3)
    dress.near((-4.6, -2.2, 0), "plant", s=1.6)
    dress.flush("show_dressing")
    # light: the host light, pink/cyan rims, and the verdict wash on the backdrop and the buddy's back
    retro.lights(hero=(BX, BY, 2.0), power=1.05)
    verdict_light("verdict_wash", (0, 3.0, 9.5), (0, HY, 4.5), 2600, 9, VERDICT)
    verdict_light("verdict_rim", (0, 5.5, 4.5), (BX, BY, 1.9), 1300, 3, VERDICT)
    verdict_light("verdict_floor", (0, 2.0, 6.0), (0, -1.0, 0.0), 900, 6, VERDICT)
    kit.confetti((0, 1.0, 8.5), F(17.45), n=80, spread=3.2)     # confetti on the surprise green
    b1 = hero(loc=(BX, BY, TT_Z), rz=0.0)

# =====================================================================================================
# PLACE 2: the restaurant (hidden camera)
# =====================================================================================================
TX, TY, TZ = 0.0, 2.0, 1.0      # the table for two (top height)
with D.place("restaurant", exposure=-0.55, bounds=((-6.2, -4.6, 0.2), (6.2, 6.6, 5.0))):
    kit.night_sky(top="04060F", mid="0A1430", horizon="2A2340", strength=0.7, light=0.35)
    kit.plane((0, 1, 0), (14, 14), real.tiles("8A4E32", "7A4329", "3A2418", size=0.7, rough=0.3))
    wallm = real.plaster("D8B48C", stain=0.3)
    kit.plane((0, 1, 5.1), (14, 14), kit.mat("3A2418", 0.7), rot=(math.pi, 0, 0))          # ceiling
    for k in range(-3, 4):                                                                 # ceiling beams
        B.box((k * 1.8, 1.0, 4.95), (0.22, 14, 0.25), real.wood("4A2E1A"))
    # the back wall with a big window onto the street
    WX0, WX1, WZ0, WZ1 = -2.6, 3.4, 1.25, 4.1
    WY = 6.8
    B.box((-4.75, WY, 2.55), (4.3, 0.25, 5.1), wallm)
    B.box((5.0, WY, 2.55), (3.2, 0.25, 5.1), wallm)
    B.box(((WX0 + WX1) / 2, WY, WZ0 / 2), (WX1 - WX0, 0.25, WZ0), wallm)
    B.box(((WX0 + WX1) / 2, WY, (WZ1 + 5.1) / 2), (WX1 - WX0, 0.25, 5.1 - WZ1), wallm)
    B.box((0, WY - 0.14, 0.45), (14, 0.04, 0.9), real.wood("5A3A22"))                     # wainscot
    frame_m = real.wood("3A2416")
    for x in (WX0, WX0 + 2.0, WX0 + 4.0, WX1):
        B.box((x, WY - 0.05, (WZ0 + WZ1) / 2), (0.12, 0.2, WZ1 - WZ0), frame_m)
    for z in (WZ0, (WZ0 + WZ1) / 2 + 0.4, WZ1):
        B.box(((WX0 + WX1) / 2, WY - 0.05, z), (WX1 - WX0, 0.2, 0.1), frame_m)
    B.box(((WX0 + WX1) / 2, WY - 0.2, WZ0 - 0.05), (WX1 - WX0 + 0.3, 0.4, 0.08), frame_m)  # sill
    for k in range(5):                                                                     # little pots on the sill
        B.cyl((WX0 + 0.6 + k * 1.2, WY - 0.25, WZ0 + 0.12), 0.1, 0.2, kit.mat("B5523B", 0.7), 12)
        B.ball((WX0 + 0.6 + k * 1.2, WY - 0.25, WZ0 + 0.3), 0.13, kit.mat("3F7F3A", 0.6), 1, (1, 1, 0.8))
    # outside: a lit street (shopfronts, lamps, a parked scooter) and the city beyond
    kit.plane((0, 12, -0.02), (40, 12), real.concrete("2A2A30", wet=0.5))
    for k in range(6):
        x = -8 + k * 3.4
        B.box((x, 15.5, 2.6), (3.2, 1.0, 5.2), real.plaster(random.choice(["6A4A3A", "5A4A6A", "4A5A6A", "7A5A4A"])))
        B.box((x, 14.98, 1.3), (2.6, 0.04, 2.0), kit.glow(random.choice(["FFD8A0", "FFE9C2", "FFC98A", "D8F0FF"]), 1.6))
        B.box((x, 14.9, 2.6), (3.0, 0.6, 0.12), kit.mat(random.choice(["E0322F", "1FA8A0", "FFC43D", SH["hot"]]), 0.6))
        B.box((x, 14.95, 3.3), (2.2, 0.05, 0.55), kit.glow(random.choice(["FF5DA8", "7CF5B8", "FFE3A0"]), 2.0))   # blank sign
        for z in (3.9, 4.7):
            B.box((x + random.choice((-0.8, 0.8)), 14.97, z), (0.7, 0.04, 0.55), kit.glow("FFD08A", 1.4) if random.random() < 0.6 else kit.mat("15171C", 0.3))
    for x in (-3.5, 4.0):
        B.cyl((x, 10.5, 2.2), 0.06, 4.4, kit.mat("2A2A2E", 0.4, 0.6), 8)
        B.box((x + 0.35, 10.5, 4.35), (0.8, 0.12, 0.1), kit.mat("2A2A2E", 0.4, 0.6))
        B.ball((x + 0.7, 10.5, 4.22), 0.16, kit.glow("FFC98A", 12.0), 1)
    B.box((1.0, 11.5, 0.55), (1.3, 0.45, 0.45), kit.mat("1FA8A0", 0.3, coat=0.6))        # a parked scooter
    B.box((0.5, 11.5, 0.95), (0.5, 0.4, 0.25), kit.mat("15151A", 0.5))
    for dx in (-0.6, 0.6):
        B.cyl((1.0 + dx, 11.5, 0.24), 0.24, 0.12, kit.mat("111111", 0.6), 16, rot=(math.pi / 2, 0, 0))
    dress.backdrop(20, width=40, kind="city", rows=2, night=True, scale=0.7, seed=1221)
    dress.overhead(WX0, WX1, WY - 0.3, 4.0, "bulbs", sag=0.25)                             # fairy lights on the window
    # the left wall with framed pictures, a mirror strip and a clock; a right wall behind the counter
    B.box((-6.3, 1.0, 2.55), (0.25, 14, 5.1), wallm)
    B.box((6.3, 1.0, 2.55), (0.25, 14, 5.1), wallm)
    B.box((-6.16, 1.0, 0.45), (0.04, 14, 0.9), real.wood("5A3A22"))
    dress.wall(-3.0, 6.0, -6.15, "home", z0=1.4, z1=4.2, facing=1, density=1.0, seed=1222, side=True)
    dress.wall(-4.6, -2.8, WY - 0.14, "shop", z0=1.2, z1=4.0, density=1.0, seed=1223)
    dress.wall(4.0, 5.9, WY - 0.14, "kitchen", z0=1.2, z1=4.0, density=0.9, seed=1224)
    # the table for two: wood legs, a red-and-white checked cloth, candle, tumblers, plates, a flower
    wd = real.wood("4A2E1A", 0.4)
    B.box((TX, TY, TZ - 0.03), (1.9, 1.25, 0.06), wd)
    for dx in (-0.8, 0.8):
        for dy in (-0.5, 0.5):
            B.box((TX + dx, TY + dy, (TZ - 0.06) / 2), (0.08, 0.08, TZ - 0.06), wd)
    for i in range(10):                                                                    # the checked cloth
        for j in range(7):
            red = (i + j) % 2 == 0
            B.box((TX - 0.95 + 0.1 + i * 0.2, TY - 0.6 + 0.1 + j * 0.19 - 0.04, TZ + 0.006), (0.2, 0.19, 0.012),
                  real.fabric("B8202A" if red else "F2EDE2"))
    B.box((TX, TY - 0.66, TZ - 0.12), (2.0, 0.02, 0.26), real.fabric("B8202A"))           # cloth drop at the front
    steel = kit.mat("C9CDD2", 0.15, 1.0)
    for sx in (-1, 1):
        B.cyl((TX + sx * 0.55, TY - 0.15, TZ + 0.03), 0.3, 0.03, steel, 32, r2=0.33)         # plates
        B.ball((TX + sx * 0.55, TY - 0.15, TZ + 0.08), 0.14, kit.mat("F4EBD0", 0.8), 1, (1.2, 1, 0.5))   # rice
        B.cyl((TX + sx * 0.38, TY - 0.05, TZ + 0.07), 0.09, 0.07, steel, 16)               # katori
        B.cyl((TX + sx * 0.38, TY - 0.05, TZ + 0.105), 0.08, 0.01, kit.mat("C2571A", 0.4), 16)
        B.cyl((TX + sx * 0.72, TY + 0.3, TZ + 0.12), 0.07, 0.24, steel, 16, r2=0.08)       # tumblers
    B.cyl((TX, TY + 0.38, TZ + 0.09), 0.07, 0.18, kit.mat("FFF4DC", 0.15, coat=1.0), 16)   # candle glass
    B.ball((TX, TY + 0.38, TZ + 0.21), 0.035, kit.glow("FFB347", 18.0), 1, (1, 1, 1.6))
    B.cyl((TX + 0.25, TY + 0.45, TZ + 0.13), 0.04, 0.26, kit.mat("BFE6F0", 0.1, coat=1.0), 12)   # bud vase
    B.ball((TX + 0.25, TY + 0.45, TZ + 0.3), 0.07, kit.mat("C8102E", 0.5), 1)
    B.box((TX - 0.3, TY + 0.48, TZ + 0.08), (0.14, 0.1, 0.16), steel)                     # napkin holder
    # the two red booths behind the pair
    vinyl = kit.mat("8E1B26", 0.35, coat=0.5)
    for sx in (-1, 1):
        B.box((TX + sx * 2.35, TY, 0.45), (0.9, 1.9, 0.9), vinyl)
        B.box((TX + sx * 2.75, TY, 1.6), (0.3, 1.9, 2.4), vinyl)
        B.box((TX + sx * 2.75, TY, 2.85), (0.36, 1.95, 0.1), wd)
    # other tables in the room (left back, right front) with chairs and plates
    def table2(x, y, rz=0.0, people=False):
        B.box((x, y, 0.97), (1.4, 1.0, 0.06), wd, rz=rz)
        B.box((x, y, 0.985), (1.3, 0.9, 0.02), real.fabric("F2EDE2"), rz=rz)
        B.box((x, y, 0.47), (0.12, 0.12, 0.94), wd)
        B.box((x, y, 0.03), (0.7, 0.7, 0.06), wd, rz=rz)
        for sx in (-1, 1):
            cx, cy = x + sx * 0.95 * math.cos(rz), y + sx * 0.95 * math.sin(rz)
            B.box((cx, cy, 0.62), (0.6, 0.6, 0.07), wd, rz=rz)
            B.box((cx + sx * 0.28 * math.cos(rz), cy + sx * 0.28 * math.sin(rz), 1.15), (0.07, 0.6, 1.0), wd, rz=rz)
            for a in (-0.25, 0.25):
                for b_ in (-0.25, 0.25):
                    B.box((cx + a, cy + b_, 0.3), (0.06, 0.06, 0.6), wd)
            B.cyl((x + sx * 0.35, y, 1.02), 0.22, 0.02, steel, 24)
        B.cyl((x, y + 0.2, 1.1), 0.05, 0.18, steel, 12)
    table2(-3.9, 4.6, 0.1)
    table2(4.3, -0.4, -0.15)
    # the cash counter (right back) with a bell, a cash box and a glowing sweets case
    CX, CY = 4.4, 4.6
    B.box((CX, CY, 0.65), (2.6, 1.0, 1.3), real.wood("6B4226"))
    B.box((CX, CY, 1.33), (2.8, 1.1, 0.06), real.wood("3A2416"))
    B.box((CX - 0.6, CY - 0.1, 1.6), (1.2, 0.7, 0.5), kit.mat("FFF4DC", 0.2, emit=0.6, sample=False))   # sweets case
    for k in range(6):
        B.ball((CX - 1.0 + k * 0.16, CY - 0.2, 1.42), 0.06, kit.mat(["FFC43D", "F4EBD0", "E39A12"][k % 3], 0.5), 1)
    B.cyl((CX + 0.5, CY - 0.2, 1.4), 0.09, 0.08, kit.mat("C9B27A", 0.25, 1.0), 16, r2=0.02)          # the bell
    B.box((CX + 0.95, CY, 1.45), (0.4, 0.35, 0.2), kit.mat("2A3A5A", 0.4))                          # cash box
    dress.shelves((CX, CY + 1.65, 0), "shop", w=2.6, h=3.4, seed=1225)
    # a ceiling fan, pendant lamps over the tables
    real.ceiling_fan((TX - 0.3, TY + 1.2, 5.0), FRAMES, rpm=0.6)
    for (x, y) in ((TX, TY + 0.1), (-3.9, 4.6), (4.3, -0.4)):
        kit.cyl((x, y, 4.4), 0.01, 1.3, kit.mat("1A1A1A", 0.4), 6)
        kit.cyl((x, y, 3.65), 0.38, 0.3, kit.mat("B5523B", 0.5), 24)
        kit.ball((x, y, 3.5), 0.12, kit.glow("FFD08A", 14.0), 12)
    B.flush("restaurant_detail")
    real.plant((-5.4, 6.0, 0), 2.4, air=0.02)
    dress.near((-2.4, -1.9, 0), "plant", s=1.9)              # the hidden camera peeks past this plant
    dress.near((2.9, -2.3, 0), "chair", rz=0.3, s=1.3)
    dress.floor((-5.8, 5.8, 3.4, 6.3), "shop", seed=1226, keep=[(TX, TY, 2.6), (CX, CY, 1.6)])
    dress.flush("restaurant_dressing")
    # light: a warm pendant key over the table, cool window rim, warm room fill, the counter glow
    kit.area("pendant_key", (TX - 0.6, TY - 1.6, 3.4), (TX, TY, 1.4), 900, "FFD9A8", 1.6)
    kit.area("pendant_top", (TX, TY + 0.1, 3.3), (TX, TY, 1.0), 350, "FFC98A", 0.8)
    kit.area("window_rim_l", (-2.2, 6.2, 3.4), (TX - 1.2, TY, 1.8), 700, "8AB4FF", 2.0)
    kit.area("window_rim_r", (2.6, 6.2, 3.4), (TX + 1.2, TY, 1.8), 700, "8AB4FF", 2.0)
    kit.area("room_fill", (0, -3.5, 4.2), (0, 3.0, 1.2), 900, "FFE2C0", 5.0)
    kit.area("back_wash", (-3.5, 2.5, 4.6), (-3.9, 5.5, 1.5), 450, "FFC98A", 3.0)
    kit.area("counter_glow", (CX, CY - 2.0, 3.6), (CX, CY, 1.3), 400, "FFD8A0", 2.0)
    BUD, SIL = (TX - 1.3, TY + 0.05), (TX + 1.3, TY + 0.05)
    b2 = hero(loc=(BUD[0], BUD[1], 0), rz=0.95)
    s2 = date(loc=(SIL[0], SIL[1], 0), rz=-0.95)
    # the menu card Buddy holds while he checks the prices (cream card, red cover edge, price lines)
    # (a tall menu card standing up in front of him, its cover to the camera: he peeks over it)
    fx, fy = math.sin(0.95), -math.cos(0.95)
    menu = kit.empty((BUD[0] + fx * 0.85, BUD[1] + fy * 0.85, TZ), "menu")
    attach([kit.cube((0, 0, 0.31), (0.95, 0.05, 0.6), kit.mat("8E1B26", 0.45, coat=0.3)),
            kit.cube((0, -0.03, 0.31), (0.82, 0.01, 0.5), kit.mat("F6EEDC", 0.8)),
            kit.cube((0, -0.04, 0.31), (0.7, 0.01, 0.4), kit.mat("8E1B26", 0.45)),
            kit.cyl((0, -0.05, 0.33), 0.11, 0.01, kit.mat("FFC43D", 0.3, 1.0), 20, rot=(math.pi / 2, 0, 0))]
           + [kit.cube((0.1, 0.03, 0.5 - k * 0.09), (0.5, 0.01, 0.03), kit.mat("8A7A60", 0.8)) for k in range(5)]
           + [kit.cube((-0.32, 0.03, 0.5 - k * 0.09), (0.12, 0.01, 0.03), kit.mat("C8102E", 0.8)) for k in range(5)], menu)
    menu.rotation_euler = (-0.12, 0, 0.95)
    kit.show_between(menu, 1, F(6.5))
    # the bill folder: lands on the table at 8.55 s, slides to Buddy on "My treat!", back to the middle
    # when Silver says "let's split", then two coins (one from each) land on it
    bill = kit.empty((0, 0, 0), "bill")
    attach([kit.cube((0, 0, 0.015), (0.6, 0.85, 0.03), kit.mat("15151A", 0.35, coat=0.4)),
            kit.cube((0.04, 0.12, 0.036), (0.42, 0.75, 0.01), kit.mat("F6F2E8", 0.8)),
            kit.cube((0, -0.39, 0.033), (0.5, 0.04, 0.008), kit.mat("FFC43D", 0.3, 1.0))]
           + [kit.cube((0.04, 0.4 - k * 0.09, 0.043), (0.3 if k < 5 else 0.18, 0.025, 0.004), kit.mat("8A7A60", 0.8)) for k in range(6)],
           bill)
    BP = Vector((TX + 0.05, TY - 0.2, TZ + 0.012))
    kit.show_between(bill, F(8.5))
    for f_, p in ((F(8.5), BP + Vector((0.4, -0.3, 1.2))), (F(8.5) + 4, BP + Vector((0.1, -0.05, 0.25))),
                  (F(8.5) + 7, BP), (F(8.5) + 9, BP + Vector((0, 0, 0.04))), (F(8.5) + 11, BP),
                  (F(9.35), BP), (F(9.35) + 6, BP + Vector((-0.45, 0.05, 0))),
                  (F(14.55), BP + Vector((-0.45, 0.05, 0))), (F(14.55) + 8, BP)):
        kit.key(bill, "location", f_, p)
    for f_, rz in ((F(8.5), 0.6), (F(8.5) + 7, 0.1), (F(9.35), 0.1), (F(9.35) + 6, -0.15), (F(14.55), -0.15), (F(14.55) + 8, 0.05)):
        kit.key(bill, "rotation_euler", f_, (0, 0, rz))
    for k, (side, t0) in enumerate(((-1, 15.6), (1, 15.85))):           # ₹800 each: a coin from each side
        c = kit.coin((0, 0, 0), 0.14)
        kit.show_between(c, F(t0))
        p0 = BP + Vector((side * 0.75, -0.1, 0.35))
        p1 = BP + Vector((side * 0.09, -0.05, 0.035 + k * 0.035))
        for df, u, dz in ((0, 0.0, 0.0), (3, 0.5, 0.15), (6, 1.0, 0.0), (7, 1.0, 0.02), (8, 1.0, 0.0)):
            kit.key(c, "location", F(t0) + df, p0.lerp(p1, u) + Vector((0, 0, dz)))
        kit.key(c, "rotation_euler", F(t0), (0.9, 0, 0)); kit.key(c, "rotation_euler", F(t0) + 6, (0, 0, 0))

# =====================================================================================================
# the acting (moods and body language), on the story's beats
# =====================================================================================================
def act(b, moods, poses, hops=()):
    for t, m in moods:
        b.mood(m, F(t) if t else 1)
    for i, (t0, kw) in enumerate(poses):
        t1 = poses[i + 1][0] if i + 1 < len(poses) else None
        b.pose(F(t0) if t0 else 1, (F(t1) - 1) if t1 else FRAMES, **kw)
    for t in hops:
        b.hop(F(t))
    b.finish(FRAMES)


# the contestant in the studio: grins at the hook, cheers the green, gasps at the red, sweats the flicker
act(b1, ((0, "grin"), (6.0, "happy"), (6.4, "grin"), (12.1, "shocked"), (13.0, "sad"), (17.0, "worried"),
         (17.4, "shocked"), (17.8, "grin"), (21.4, "happy")),
    ((0, dict(bob=1.0, wave=0.6)), (6.0, dict(bob=1.0, cheer=0.9)), (8.5, dict(bob=0.8)),
     (12.1, dict(bob=0.3, lean=-0.5)), (13.0, dict(bob=0.5)), (17.0, dict(bob=0.3)),
     (17.45, dict(bob=1.0, cheer=1.0)), (19.7, dict(bob=0.8)), (21.4, dict(bob=1.0, wave=0.7))),
    hops=(6.1, 17.5))
# the date: Buddy checks the menu, grabs the bill, realises, says yes to the split, cheers the yes
act(b2, ((0, "happy"), (4.4, "determined"), (8.5, "smug"), (9.3, "grin"), (10.9, "worried"), (14.4, "worried"),
         (15.9, "happy"), (19.7, "happy"), (20.5, "grin")),
    ((0, dict(bob=0.6, hold=0.9)), (6.3, dict(bob=0.6)), (9.3, dict(bob=0.4, point=1.0)),
     (10.5, dict(bob=0.3, lean=-0.2)), (14.4, dict(bob=0.4)), (15.9, dict(bob=0.8, point=0.4)),
     (19.7, dict(bob=1.0)), (20.5, dict(bob=1.0, cheer=0.9))),
    hops=(20.5,))
act(s2, ((0, "happy"), (9.4, "shocked"), (10.6, "worried"), (14.4, "smug"), (16.0, "happy"),
         (19.7, "wink"), (20.5, "grin")),
    ((0, dict(bob=0.6)), (9.4, dict(bob=0.4, lean=0.3)), (14.4, dict(bob=0.6, point=0.9)),
     (16.0, dict(bob=0.8)), (19.7, dict(bob=0.8, wave=0.6)), (20.5, dict(bob=1.0, cheer=0.6))))

# =====================================================================================================
# THE FILM (cuts on the voice lines; a studio crew: locked off, cut like a vision mixer)
# =====================================================================================================
TABLE = (TX, TY, 0.0)
D.shot(T[0], T[1], "show", b1, size="full", angle="eye", move="dolly_in", frame="center",
       note="hook: the bang over the dating-show heart arch, Buddy drops onto the turntable")
D.shot(T[1], T[2], "restaurant", TABLE, size="wide", angle="eye", move="truck_right", amount=0.6,
       pos=(-0.9, -3.4, 2.1), look=(0.0, 2.6, 1.55), lens=24, into="dip",
       note="hidden camera: the first date, past the plant")
D.shot(T[2], T[3], "restaurant", b2, size="close", angle="eye", move="dolly_in", yaw=-12, frame="left", screen_y=0.72,
       note="he checks the prices first, peeking over the menu")
D.shot(T[3], T[4], "show", b1, size="medium", angle="low", move="pedestal_up", frame="center", into="cut",
       note="verdict 1: the heart floods green, Buddy cheers")
D.shot(T[4], T[5], "restaurant", TABLE, size="medium", angle="high", move="dolly_in", amount=0.5,
       pos=(TX - 0.1, TY - 3.0, 4.1), look=(TX - 0.1, TY + 0.1, TZ + 0.45), lens=28, into="cut",
       note="the bill lands; Buddy's glove slaps it: my treat")
D.shot(T[5], T[6], "restaurant", b2, size="close", angle="eye", move="dolly_in", yaw=-10, frame="left", screen_y=0.74,
       note="with next week's grocery money: his face drops")
D.shot(T[6], T[7], "show", b1, size="wide", angle="high", move="crane_down", frame="center", into="smash",
       note="re-hook, verdict 2: the whole studio floods red")
D.shot(T[7], T[8], "restaurant", s2, size="medium", angle="ots", move="dolly_in", amount=0.5,
       pos=(-3.0, 0.1, 2.5), look=(0.75, 2.0, 2.35), lens=32, into="cut",
       note="Silver: let's split it; two coins land on the bill")
D.shot(T[8], T[9], "show", b1, size="medium", angle="low", move="dolly_in", amount=0.6, frame="center", into="smash",
       note="the peak: the arch flickers red, green... GREEN, confetti")
D.shot(T[9], T[10], "restaurant", TABLE, size="full", angle="eye", move="arc_left", height=2.5, yaw=4,
       frame="center", into="cut", note="second date? yes: both cheer")
D.shot(T[10], T[11], "show", b1, size="full", angle="eye", move="dolly_out", frame="center", into="cut",
       note="release and loop: the frame-one view, the comment ask")
for o in bpy.data.objects:           # lights light the set; the camera never sees their panels
    if o.type == "LIGHT":
        o.visible_camera = False
D.flash(17.4, 0.8)
D.flash(20.55, 0.5)
D.finish()

# =====================================================================================================
# TEXT (every string is in meta.json)
# =====================================================================================================
ov = Overlay(S)
# the hook, on the three hits
ov.text("WOULD YOU", "line", 1, F(T[1]), y=0.14)
ov.text("DATE HIM?", "line", F(0.6), F(T[1]), y=0.225, hi="HIM?", pop="slam")
ov.text("RED FLAG OR GREEN?", "label", F(1.5), F(T[1]), y=0.31, pop="slam")
# the date, on hidden camera
ov.text("HIDDEN CAMERA", "small", F(T[1]), F(T[3]), y=0.142, color="coral", plate=True)
ov.text("BUDDY'S FIRST DATE", "label", F(2.55), F(4.4), y=0.2, pop="slam")
ov.text("with Silver. He wants a second.", "label", F(2.85), F(4.4), y=0.27, hi="second.", maxw=0.8)
ov.text("He checks the prices first", "label", F(4.4), F(T[4]), y=0.2, maxw=0.8)
# verdict 1
ov.text("GREEN FLAG", "hero", F(6.05), F(T[4]), y=0.29, color="mint", pop="slam", plate=True, maxw=0.7)
ov.text("A plan, not cheap.", "label", F(6.85), F(T[4]), y=0.385, plate=True)
# the bill
ov.text("HIDDEN CAMERA", "small", F(T[4]), F(T[6]), y=0.142, color="coral", plate=True)
ov.text("THE BILL", "label", F(8.55), F(10.4), y=0.2, pop="slam")
ov.text("₹1,600 dinner for two", "label", F(8.7), F(T[6]), y=0.27, hi="₹1,600")
ov.text("\"My treat!\"", "line", F(9.35), F(T[6]), y=0.355, pop="slam")
ov.text("with next week's grocery money", "label", F(10.4), F(T[6]), y=0.44, maxw=0.82)
ov.text("with next week's grocery money", "label", F(T[6]), F(T[7]), y=0.2, maxw=0.82)
# verdict 2
ov.text("RED FLAG", "hero", F(12.15), F(T[7]), y=0.29, color="coral", pop="slam", plate=True)
ov.text("That was next week's food!", "label", F(12.95), F(T[7]), y=0.385, plate=True, maxw=0.82)
# the split
ov.text("HIDDEN CAMERA", "small", F(T[7]), F(T[8]), y=0.142, color="coral", plate=True)
ov.text("BUT SILVER SAYS", "label", F(14.35), F(T[8]), y=0.2, pop="slam")
ov.text("\"Let's split it.\"", "line", F(14.6), F(T[8]), y=0.28, pop="slam")
ov.text("₹800 each. He says yes.", "label", F(15.6), F(T[8]), y=0.365, hi="₹800")
# verdict 3, the arguable one
ov.text("₹800 each. He says yes.", "label", F(T[8]), F(T[9]), y=0.2, hi="₹800")
ov.text("GREEN FLAG", "hero", F(17.4), F(T[9]), y=0.29, color="mint", pop="slam", plate=True, maxw=0.7)
ov.text("Fair isn't stingy.", "label", F(18.25), F(T[9]), y=0.385, plate=True)
# the answer to the hook
ov.text("SECOND DATE?", "line", F(19.8), F(22.4), y=0.14, pop="slam")
ov.text("YES!", "hero", F(20.55), F(22.4), y=0.235, color="gold", pop="slam")
# the comment ask and the follow
ov.text("Comment a money red flag", "label", F(21.5), None, y=0.345, hi="red flag")
ov.text("you've seen", "label", F(21.6), None, y=0.41)
ov.text("Follow RXT for better", "label", F(22.4), None, y=0.15, hi="RXT", pop="slam")
ov.text("financial health", "label", F(22.5), None, y=0.215, pop="slam")

render.run(S, ov, render.cli())
