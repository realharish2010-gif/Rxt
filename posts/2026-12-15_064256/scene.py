"""RXT Reel: THE THREE JARS (a movie-trailer parody about a first salary). Style: 3D Coin City.

Two places filmed with film.Director: a cold-lit cash-machine lobby and a closing-time mall atrium.
One coin = Rs 1,000, so the Rs 30,000 salary is 30 coins; the 50/30/20 split is 15 + 9 + 6 coins.

Run through the pipeline:  python reels_blender.py stills <folder> 40 160 286
"""
import os, sys, math, random
import numpy as np
SKILL = os.environ.get("STYLE_SKILL", os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, SKILL)
import bpy
from mathutils import Vector
import kit, city, real, render, film
from buddy import Buddy
from typography import Overlay

FRAMES = 720            # round(24 s * 30)
F = film.Director.frame  # seconds -> 1-based frame
kit.reset(seed=15)
S = render.setup(frames=FRAMES)
S.render.use_motion_blur = False       # the speed budget: no motion blur for the whole Reel
real.look(split=0.7, warmth=0.8, halation=0.6, grain=0.014, exposure=0.6, vignette=0.6)
# the speed budget, for the whole Reel (never per machine): fewer samples, a lighter denoise
S.cycles.samples = 8
S.cycles.adaptive_threshold = 0.08
S.cycles.denoising_quality = "BALANCED"
S.cycles.denoising_prefilter = "FAST"
_film_grade = render.GRADE


def _grade_with_text_zone(a):
    """The film grade, plus a soft darkening behind the text zone (y 0.12 to 0.5 from the top) so the
    type stays readable over glowing neon. The same on every frame."""
    a = _film_grade(a)
    h = a.shape[0]
    y_top = 1.0 - np.arange(h, dtype=np.float32) / h               # pixel rows run bottom-up
    k = np.clip(1.0 - np.abs(y_top - 0.30) / 0.26, 0.0, 1.0)
    a[..., :3] *= (1.0 - 0.30 * k * k * (3 - 2 * k))[:, None, None]
    return a


render.GRADE = _grade_with_text_zone
D = film.Director(S, FRAMES)
D.hook(0.0, 0.95, 1.95)                # the bang, Buddy's landing, the salary hit: slams and sounds go here
B = real.B

# ---- the money, computed (one coin = Rs 1,000) ----
SALARY, COIN_VALUE = 30000, 1000
NEEDS, WANTS, SAVED = SALARY * 50 // 100, SALARY * 30 // 100, SALARY * 20 // 100
assert (NEEDS, WANTS, SAVED) == (15000, 9000, 6000) and NEEDS + WANTS + SAVED == SALARY
N_ALL, N_NEED, N_WANT, N_SAVE = SALARY // COIN_VALUE, NEEDS // COIN_VALUE, WANTS // COIN_VALUE, SAVED // COIN_VALUE
assert (N_ALL, N_NEED, N_WANT, N_SAVE) == (30, 15, 9, 6)

COINR = 0.22
TH = COINR * 0.22


# ---------------------------------------------------------------- helpers
def vis(o, changes):
    """Visibility keys (frame, visible) for an object and its children."""
    for c in o.children:
        vis(c, changes)
    for f, v in changes:
        for p in ("hide_render", "hide_viewport"):
            setattr(o, p, not v)
            o.keyframe_insert(p, frame=f)


def mix3(a, b, u):
    return tuple(a[i] + (b[i] - a[i]) * u for i in range(3))


def new_coin():
    rz = random.random() * 6
    return {"o": kit.coin((0, 0, -40), COINR, (0, 0, rz)), "rz": rz, "turns": 0}


def hop(cn, f0, a, b, n=12, apex=0.8, flips=1):
    """One baked coin flight from a to b over n frames: an arc, spinning, landing flat."""
    for k in range(n + 1):
        u = k / n
        p = mix3(a, b, u)
        kit.key(cn["o"], "location", f0 + k, (p[0], p[1], p[2] + apex * 4 * u * (1 - u)))
        kit.key(cn["o"], "rotation_euler", f0 + k, (math.tau * (cn["turns"] + flips * u), 0, cn["rz"]))
    cn["turns"] += flips


def pile_slot(origin, top, s, l):
    return (origin[0] + (s % 3) * 0.46, origin[1] + (s // 3) * 0.46, top + TH / 2 + l * TH * 1.03)


def jar_slot(c, top, m):
    return (c[0] + (0.012 * ((m * 7) % 5 - 2)), c[1] + (0.012 * ((m * 3) % 5 - 2)), top + 0.05 + TH / 2 + m * TH * 1.03)


def fake_glass(name, tint="CFEFFF", k=1.3):
    """Cheap glass: see-through in the middle, a mirror at the edges (a transparent / glossy mix)."""
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; nt.nodes.clear(); L = nt.links.new
    tr = nt.nodes.new("ShaderNodeBsdfTransparent"); tr.inputs["Color"].default_value = kit.rgb(tint)
    gl = nt.nodes.new("ShaderNodeBsdfGlossy"); gl.inputs["Roughness"].default_value = 0.03
    gl.inputs["Color"].default_value = kit.rgb(tint)
    lw = nt.nodes.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.35
    sc = nt.nodes.new("ShaderNodeMath"); sc.operation = "MULTIPLY"; sc.use_clamp = True; sc.inputs[1].default_value = k
    ad = nt.nodes.new("ShaderNodeMath"); ad.operation = "ADD"; ad.use_clamp = True; ad.inputs[1].default_value = 0.05
    L(lw.outputs["Facing"], sc.inputs[0]); L(sc.outputs[0], ad.inputs[0])
    mx = nt.nodes.new("ShaderNodeMixShader"); L(ad.outputs[0], mx.inputs["Fac"])
    L(tr.outputs[0], mx.inputs[1]); L(gl.outputs[0], mx.inputs[2])
    o = nt.nodes.new("ShaderNodeOutputMaterial"); L(mx.outputs[0], o.inputs["Surface"])
    return m


JAR_COL = {"mint": "2BD97F", "pink": "FF2D7A", "gold": "FFC43D"}


def jar(x, y, z, colname):
    """A glass jar (same everywhere): a coloured base, a coloured label band at the top and a rim."""
    col = JAR_COL[colname]
    glass = fake_glass("jar_glass")
    cm = kit.mat(col, 0.35, 0.0, coat=0.5)
    body = kit.cyl((x, y, z + 0.5), 0.27, 0.95, glass, 28)
    parts = [body,
             kit.cyl((x, y, z + 0.025), 0.285, 0.05, cm, 28),
             kit.cyl((x, y, z + 0.865), 0.282, 0.1, cm, 28),
             kit.cyl((x, y, z + 0.955), 0.29, 0.035, kit.mat("D8DEE8", 0.25, 0.9), 28)]
    return kit.group(parts, (0, 0, 0), 0.0, "jar_" + colname)


def lamp_post(x, y, h=6.0, col="FFD9A0", power=1800, real_light=True):
    pole = kit.mat("2A2D33", 0.35, 0.8)
    kit.cyl((x, y, h / 2), 0.1, h, pole, 10)
    kit.cube((x + 0.7, y, h), (1.4, 0.12, 0.12), pole)
    kit.cube((x + 1.3, y, h - 0.08), (0.9, 0.4, 0.14), kit.glow(col, 30))
    if real_light:
        l = bpy.data.lights.new("lamp", "SPOT"); l.energy = power; l.color = (1, 0.78, 0.5)
        l.spot_size = math.radians(100); l.spot_blend = 0.6; l.shadow_soft_size = 0.4
        o = bpy.data.objects.new("lamp", l); bpy.context.scene.collection.objects.link(o)
        o.location = (x + 1.3, y, h - 0.2); kit.aim(o, (x + 1.3, y, 0))


def hero(**kw):                     # the same buddy in every place: same arguments every time
    return Buddy(scale=0.6, hat="beanie", seed=3, **kw)


def villain(**kw):                  # the Flash Sale: a taller silver rival in shades
    return Buddy(scale=0.95, metal="silver", shades=True, seed=9, **kw)


def atm(x, yf, screen="22E1FF", on=True):
    """A cash machine against the back wall, its front face at y = yf (towards the camera)."""
    body = kit.mat("2C323C", 0.35, 0.7, bump=0.15, scale=60)
    trim = kit.mat("A4AEBA", 0.25, 0.9)
    blk = kit.mat("0A0C10", 0.3)
    yc = yf + 0.45
    B.box((x, yc, 1.05), (1.05, 0.9, 2.1), body)
    B.box((x, yf - 0.01, 2.14), (1.09, 0.06, 0.1), trim)
    B.box((x, yf - 0.03, 1.66), (0.88, 0.07, 0.64), blk)                                   # screen bezel
    B.box((x, yf - 0.075, 1.66), (0.76, 0.02, 0.52), kit.glow(screen if on else "FF2A2A", 3.2 if on else 0.8))
    B.box((x, yf - 0.03, 2.32), (1.05, 0.1, 0.2), kit.glow("22E1FF", 5) if on else blk)   # blank header light
    for r in range(4):                                                                       # keypad
        for c in range(3):
            B.box((x - 0.30 + c * 0.1, yf - 0.1 - r * 0.0, 1.30 - r * 0.085), (0.07, 0.04, 0.06), trim)
    B.box((x + 0.28, yf - 0.05, 1.36), (0.2, 0.05, 0.05), kit.glow("FFC43D", 4) if on else blk)  # card slot
    B.box((x, yf - 0.04, 1.14), (0.62, 0.08, 0.12), blk)                                    # cash slot
    if on:
        B.box((x, yf - 0.085, 1.14), (0.5, 0.02, 0.03), kit.glow("9BFF3B", 6))
    B.box((x, yf - 0.2, 1.06), (0.66, 0.34, 0.04), trim)                                     # the tray under the slot
    B.box((x, yf - 0.36, 1.1), (0.66, 0.03, 0.08), trim)


# =============================================================== PLACE 1: the cash-machine lobby
HX, HY = 1.0, 0.6                      # the hero in the lobby
DX0, DX1, DY0, DY1, DTOP = 1.7, 4.0, 0.9, 2.3, 1.0        # the steel standing desk
PILE0 = (2.3, 1.68)                    # where the 30-coin pile stands on the desk
JAR_XY = [(2.15, 1.12), (2.85, 1.12), (3.55, 1.12)]       # needs, fun, saved
SLOT = (0.0, 2.5, 1.15)               # the cash slot the coins pour from

with D.place("lobby", exposure=-0.15, bounds=((-4.0, -4.3, 0.0), (4.0, 3.3, 3.3))):
    kit.night_sky(top="070B1E", mid="1C2350", horizon="4A3A5A", strength=0.9, light=0.5)
    wall = real.plaster("626B7A", 0.65, 0.3)
    ceil = kit.mat("20242B", 0.6)
    tile = real.tiles("22262E", "1A1D24", "0E1014", 0.8, 0.07)
    steel = kit.mat("9AA4B0", 0.28, 0.9)
    dark = kit.mat("101216", 0.4, 0.5)
    kit.cube((0, -0.5, -0.05), (8.4, 8.2, 0.1), tile)                  # glossy floor
    kit.cube((0, 3.55, 1.7), (8.4, 0.1, 3.4), wall)                     # back wall
    kit.cube((4.25, -0.5, 1.7), (0.1, 8.2, 3.4), wall)                  # right wall
    kit.cube((0, -0.5, 3.45), (8.4, 8.2, 0.1), ceil)                    # ceiling
    kit.cube((0, 3.5, 0.08), (8.4, 0.05, 0.16), dark)                   # skirting
    # glass wall on the left onto the neon street, with steel mullions
    kit.plane((-4.2, -0.5, 1.7), (8.2, 3.4), fake_glass("lobby_glass", "BFD8F0"), rot=(0, math.radians(90), 0))
    for yy in np.linspace(-4.5, 3.5, 7):
        B.box((-4.2, yy, 1.7), (0.1, 0.1, 3.4), steel)
    for zz in (0.06, 1.05, 3.38):
        B.box((-4.2, -0.5, zz), (0.1, 8.2, 0.08), steel)
    # ceiling lights: two long tubes (glow) with real area lights under them
    for tx in (-1.7, 1.6):
        B.box((tx, 0.0, 3.38), (0.22, 5.4, 0.06), kit.glow("E8F4FF", 6))
        B.box((tx, 0.0, 3.4), (0.34, 5.5, 0.04), dark)
        kit.area("tube", (tx, 0.0, 3.3), (tx, 0.0, 0.0), 300, "DDEBFF", 2.6)
    B.box((0, 2.9, 3.0), (3.0, 0.04, 0.5), dark)                       # a dark soffit over the machines
    B.box((0, 2.86, 3.0), (2.8, 0.02, 0.06), kit.glow("22E1FF", 5))
    # the two cash machines, a bin, a queue rope, a fire extinguisher, a CCTV dome, an exit glow
    atm(0.0, 2.6, "22E1FF", True)
    atm(-1.3, 2.6, "22E1FF", False)
    B.cyl((-2.9, 3.0, 0.4), 0.22, 0.8, kit.mat("2F5A3A", 0.5, 0.3), 16)                    # bin
    B.cyl((-2.9, 3.0, 0.82), 0.24, 0.05, kit.mat("1E3A26", 0.5, 0.3), 16)
    for qx in (-0.2, 1.8):                                                                  # queue posts and a rope
        B.cyl((qx, -1.6, 0.45), 0.035, 0.9, steel, 10)
        B.cyl((qx, -1.6, 0.03), 0.16, 0.06, steel, 14)
        B.ball((qx, -1.6, 0.92), 0.06, steel, 2)
    kit.tube([(-0.2, -1.6, 0.85), (0.8, -1.6, 0.7), (1.8, -1.6, 0.85)], 0.02, kit.mat("C0183A", 0.7))
    B.cyl((3.9, 3.3, 0.5), 0.09, 0.4, kit.mat("C42A22", 0.35, 0.3), 12)                    # extinguisher
    B.ball((3.9, 3.3, 0.76), 0.06, kit.mat("1A1A1C", 0.4), 2)
    B.ball((-3.0, -2.5, 3.25), 0.18, kit.mat("0C0D10", 0.15, 0.2, coat=1.0), 2)            # CCTV dome
    B.box((3.2, 3.45, 2.7), (0.6, 0.04, 0.16), kit.glow("2BD97F", 5))                       # exit glow, no text
    B.box((4.15, 0.9, 1.7), (0.04, 0.9, 1.3), kit.mat("15171C", 0.4))                       # posters on the right wall
    B.box((4.12, 0.9, 1.7), (0.02, 0.8, 1.2), kit.glow("8B5CF6", 1.3))
    B.box((4.15, -0.9, 1.7), (0.04, 0.9, 1.3), kit.mat("15171C", 0.4))
    B.box((4.12, -0.9, 1.7), (0.02, 0.8, 1.2), kit.glow("22E1FF", 1.1))
    B.box((0.5, -3.2, 0.012), (1.9, 0.9, 0.02), kit.mat("14161B", 0.9))                    # an entrance mat
    # the steel standing desk, a lamp, a slip pad and a pen on a chain
    marble = kit.mat("1D2027", 0.1, 0.2, coat=0.6)
    B.box(((DX0 + DX1) / 2, (DY0 + DY1) / 2, DTOP - 0.03), (DX1 - DX0, DY1 - DY0, 0.06), marble)
    B.box(((DX0 + DX1) / 2, DY0 + 0.04, DTOP / 2 - 0.03), (DX1 - DX0 - 0.1, 0.05, DTOP - 0.08), steel)
    for lx in (DX0 + 0.05, DX1 - 0.05):
        B.box((lx, (DY0 + DY1) / 2, DTOP / 2 - 0.03), (0.06, DY1 - DY0 - 0.1, DTOP - 0.08), steel)
    B.box(((DX0 + DX1) / 2, DY1 - 0.04, DTOP / 2 - 0.03), (DX1 - DX0 - 0.1, 0.05, DTOP - 0.08), steel)
    B.box((DX1 - 0.12, DY0 + 0.04, DTOP / 2), (0.08, 0.02, 0.06), kit.glow("FFC98A", 2.5))
    B.cyl((3.8, 2.1, DTOP + 0.03), 0.13, 0.06, dark, 16)
    B.cyl((3.8, 2.1, DTOP + 0.38), 0.02, 0.7, steel, 8)
    B.cyl((3.74, 2.1, DTOP + 0.75), 0.13, 0.12, kit.glow("FFC98A", 14), 16, r2=0.05)
    B.box((1.95, 2.05, DTOP + 0.012), (0.3, 0.22, 0.02), kit.mat("F1EEE6", 0.8))
    kit.tube([(1.95, 1.98, DTOP + 0.02), (2.0, 1.8, DTOP + 0.06), (2.1, 1.7, DTOP + 0.02)], 0.01, steel)
    kit.area("desklamp", (3.7, 2.0, DTOP + 0.85), (2.9, 1.3, DTOP), 70, "FFC98A", 0.4)
    # the outside: a wet street, a row of towers across it with neon, lamp posts and slow traffic
    city.wet_road((70, 90), (-24, 14, -0.02))
    kit.cube((-6.0, 14, 0.0), (3.8, 90, 0.12), kit.mat("4E4F55", 0.4, bump=0.3, scale=6))     # the pavement outside
    facs = city.facades()
    ys = -26.0
    while ys < 46:
        w = random.uniform(8, 14); h = random.uniform(16, 44)
        bx = -22.0 - random.uniform(0, 4)
        city.building(bx, ys + w / 2, 10, w, h, facs, side=-1)
        city.neon_sign(bx + 5.1, ys + w / 2, random.uniform(5, 9), -1)
        kit.cube((bx + 5.05, ys + w / 2, 2.0), (0.1, w * 0.8, 3.6),
                 kit.mat(random.choice(["C98A4A", "B0A080", "D07A30", "7A90B0", "A05A8A"]), 0.5, emit=1.0, sample=False))
        ys += w + random.uniform(0.2, 1.0)
    for k in range(8):                                                     # a far second row of towers
        city.building(-44.0 - random.uniform(0, 8), -30 + k * 13 + random.uniform(-3, 3), 14, 14, random.uniform(50, 100), facs, side=-1, detail=False)
    lamp_post(-8.2, -3.5); lamp_post(-8.2, 6.0, real_light=False); lamp_post(-8.2, 16.0, real_light=False)
    city.traffic([(-12.5, True), (-15.5, False)], (-8, 50), 5, FRAMES, speed=(2.5, 4.0))
    kit.area("street", (-6.5, 0.5, 2.6), (-1.5, 0.5, 1.0), 900, "FFB47A", 3.0)    # spill from the street lamps
    # the hero's lights, built inside the room (the ceiling is solid)
    kit.area("key", (-0.9, -2.3, 2.9), (HX, HY, 1.0), 640, "FFE2B8", 2.5)
    kit.area("rim_cyan", (-1.3, 2.7, 2.4), (HX, HY, 1.0), 380, "7CC4FF", 1.5)
    kit.area("rim_pink", (3.6, 2.9, 2.6), (HX, HY, 1.0), 320, "FF5DA8", 1.5)
    kit.area("fill", (1.0, -3.4, 1.3), (HX, HY, 1.0), 90, "D8E2FF", 3.0)
    kit.area("pile_light", (2.8, 0.2, 2.8), (2.8, 1.8, DTOP), 140, "FFF1DD", 1.2)
    B.flush("lobby_detail")

    # --- the hero in the lobby ---
    b1 = hero(loc=(HX, HY, 0), rz=0.35)
    b1.mood("grin", 1); b1.mood("determined", F(3.4)); b1.mood("worried", F(4.4))
    b1.mood("determined", F(7.7)); b1.mood("smug", F(12.0))
    b1.mood("grin", F(15.7)); b1.mood("wink", F(17.7)); b1.mood("happy", F(20.0))
    b1.pose(1, F(1.9), bob=1)
    b1.pose(F(1.9), F(3.3), bob=1.2, cheer=1)
    b1.pose(F(3.3), F(8.9), bob=1)
    b1.pose(F(8.9), F(13.45), bob=1, point=1)
    b1.pose(F(13.45), F(15.7), bob=1)
    b1.pose(F(15.7), F(17.0), bob=1.2, cheer=1)
    b1.pose(F(17.0), FRAMES, bob=1)
    b1.finish(FRAMES)

    # --- the 30 coins: poured out of the slot onto the desk, then split into three jars ---
    jars_l = [jar(JAR_XY[0][0], JAR_XY[0][1], DTOP, "mint"), jar(JAR_XY[1][0], JAR_XY[1][1], DTOP, "pink"),
              jar(JAR_XY[2][0], JAR_XY[2][1], DTOP, "gold")]
    for j in jars_l:                                                  # the jars are on the desk from the rewind
        vis(j, [(1, False), (F(7.7), True)])
    order = [(s, l) for s in range(6) for l in (4, 3, 2, 1, 0)]       # removed from the top of each stack
    coins_l = [new_coin() for _ in range(N_ALL)]
    for i, cn in enumerate(coins_l):
        s, l = i // 5, i % 5
        fa = F(1.95) + i
        hop(cn, fa, SLOT, pile_slot(PILE0, DTOP, s, l), n=14, apex=0.9)
        vis(cn["o"], [(1, False), (fa, True)])
    jar_of = [0] * N_NEED + [1] * N_WANT + [2] * N_SAVE
    start_f = [F(8.9) + k * 3 for k in range(N_NEED)] + [F(10.45) + k * 4 for k in range(N_WANT)] + \
              [F(12.0) + k * 5 for k in range(N_SAVE)]
    lvl = {0: 0, 1: 0, 2: 0}
    for k, (s, l) in enumerate(order):
        cn = coins_l[s * 5 + l]
        j = jar_of[k]
        hop(cn, start_f[k], pile_slot(PILE0, DTOP, s, l), jar_slot((JAR_XY[j][0], JAR_XY[j][1]), DTOP, lvl[j]), n=10, apex=0.7)
        lvl[j] += 1
        if j < 2:      # day 30: the needs and the fun money are spent (this happens while the lobby is off screen)
            vis(cn["o"], [(1, False), (F(1.95) + s * 5 + l, True), (F(14.0), False)])
    glow_j = kit.area("saved_glow", (JAR_XY[2][0] + 0.2, JAR_XY[2][1] + 0.7, DTOP + 1.5), (JAR_XY[2][0], JAR_XY[2][1], DTOP + 0.2), 0, "FFC43D", 0.5)
    for f, e in ((1, 0), (F(15.5), 0), (F(16.0), 110), (FRAMES, 110)):
        glow_j.data.energy = e; glow_j.data.keyframe_insert("energy", frame=f)
    B.flush("lobby_props")


# =============================================================== PLACE 2: the closing-time mall atrium
BX, BY = -1.0, 0.9                    # the hero in the mall
VX, VY = 2.3, 2.9                      # the Flash Sale (the silver villain)
CX0, CX1, CY0, CY1, CTOP = -0.4, 1.2, 1.55, 2.55, 0.95     # the billing counter
MPILE0 = (0.0, 1.78)
BAGS = [(2.9 + 0.38 * (k % 5), 1.45 + 0.45 * (k // 5)) for k in range(10)]
MJAR = (0.4, 2.05)

with D.place("mall", exposure=-0.6, bounds=((-5.4, -6.0, 0.0), (5.4, 8.8, 6.4))):
    kit.night_sky(top="0A0820", mid="241845", horizon="5A3A6A", strength=0.5, light=0.3)
    marble = real.tiles("CBCFD8", "BFC4CE", "6F7480", 1.3, 0.035)
    wallm = real.plaster("5C5872", 0.7, 0.2)
    steel = kit.mat("A9B2BE", 0.25, 0.9)
    dark = kit.mat("0F1014", 0.4, 0.5)
    glass = fake_glass("mall_glass", "D8EEFF")
    kit.cube((0, 1.5, -0.05), (12.0, 18.0, 0.1), marble)               # polished floor
    kit.cube((0, 9.05, 3.2), (12.0, 0.1, 6.4), wallm)                  # back wall
    kit.cube((-6.05, 1.5, 3.2), (0.1, 18.0, 6.4), wallm)
    kit.cube((6.05, 1.5, 3.2), (0.1, 18.0, 6.4), wallm)
    kit.cube((0, 1.5, 6.55), (12.0, 18.0, 0.1), kit.mat("0E0D18", 0.6))   # ceiling
    kit.cube((0, -7.5, 3.2), (12.0, 0.1, 6.4), wallm)                  # behind the camera
    # shop fronts along the back wall: warm lit windows with mannequins, a ribbed shutter in the middle
    cols = ["FFC98A", "FFB07A", "FFD9A0", "E8C8FF"]
    for k, bx in enumerate((-4.2, -1.4, 1.4, 4.2)):
        if k == 1:                                                       # closed shutter
            B.box((bx, 8.95, 1.4), (2.4, 0.06, 2.8), kit.mat("6A6E73", 0.35, 0.8, bump=0.4, scale=30))
            for r in range(24):
                B.box((bx, 8.9, 0.1 + r * 0.12), (2.4, 0.02, 0.02), kit.mat("3E4247", 0.4, 0.8))
        else:
            B.box((bx, 8.97, 1.5), (2.5, 0.05, 3.0), kit.glow(cols[k], 2.4))
            B.box((bx, 8.9, 3.05), (2.7, 0.12, 0.16), steel)
            for mx in (-0.7, 0.6):
                cl = kit.mat(random.choice(["FF2D7A", "22E1FF", "E8E8F0", "8B5CF6", "9BFF3B"]), 0.55)
                B.cyl((bx + mx, 8.55, 0.95), 0.2, 0.9, cl, 12)
                B.ball((bx + mx, 8.55, 1.55), 0.13, kit.mat("D8D0C8", 0.4), 2)
                B.cyl((bx + mx, 8.55, 0.03), 0.22, 0.06, steel, 12)
        B.box((bx, 8.9, 3.55), (2.6, 0.1, 0.35), kit.glow(random.choice(["neon_pink", "neon_cyan", "neon_violet"]), 8))   # blank sign strip
    # an upper walkway with a glass railing and lit shops above
    B.box((0, 7.9, 3.7), (12.0, 2.4, 0.25), kit.mat("23252C", 0.4))
    B.box((0, 6.65, 4.3), (12.0, 0.05, 1.0), glass)
    B.box((0, 6.62, 4.85), (12.0, 0.08, 0.07), steel)
    for sx in (-4.4, -1.5, 1.5, 4.4):
        B.box((sx, 8.97, 5.2), (2.4, 0.05, 2.0), kit.glow(random.choice(["FFC98A", "FF9ACB", "9AE8FF"]), 1.6))
    # round columns with glowing rings, a pendant ring and ceiling light strips
    for cx, cy in ((-4.7, 5.2), (4.7, 5.2), (-5.0, -1.4), (5.0, -1.4)):
        B.cyl((cx, cy, 3.2), 0.36, 6.4, kit.mat("B8BCC6", 0.3, 0.1), 20)
        B.cyl((cx, cy, 1.1), 0.39, 0.07, kit.glow("neon_cyan" if cx < 0 else "neon_pink", 7), 20)
        B.cyl((cx, cy, 5.4), 0.39, 0.07, kit.glow("neon_pink" if cx < 0 else "neon_cyan", 7), 20)
    for k in range(5):
        B.box((-4.0 + k * 2.0, 2.0, 6.48), (0.22, 14.0, 0.05), kit.glow("neon_cyan" if k % 2 else "neon_pink", 7))
    # the escalator on the left: a glass-sided incline up to the walkway
    ang = math.atan2(3.7, 5.0)
    B.box((-5.0, 6.0, 1.85), (1.4, 6.3, 0.3), kit.mat("1B1D23", 0.35, 0.7), rot=(-ang, 0, 0))
    for k in range(18):
        t = k / 17
        B.box((-5.0, 3.4 + 5.2 * t, 0.2 + 3.45 * t), (1.2, 0.3, 0.05), kit.mat("8A939F", 0.3, 0.8), rot=(-ang, 0, 0))
    for sx in (-5.75, -4.25):
        B.box((sx, 6.0, 2.6), (0.05, 6.3, 0.9), glass, rot=(-ang, 0, 0))
        B.box((sx, 6.0, 3.1), (0.1, 6.3, 0.08), kit.glow("neon_cyan", 5), rot=(-ang, 0, 0))
    # the sale starburst hanging behind the villain (blank, no text) and a few hanging price tags
    SBX, SBY, SBZ = 2.2, 6.2, 4.3
    pink, hot = kit.glow("neon_pink", 4), kit.glow("FFE9C8", 2.5)
    for a in range(18):
        th = a * math.tau / 18
        r = 1.45 if a % 2 == 0 else 1.15
        B.box((SBX + math.sin(th) * r, SBY, SBZ + math.cos(th) * r), (0.34, 0.08, 0.95 if a % 2 == 0 else 0.6),
              pink if a % 2 == 0 else hot, rot=(0, th, 0))
    B.cyl((SBX, SBY + 0.02, SBZ), 1.0, 0.1, pink, 32, rot=(math.pi / 2, 0, 0))
    B.cyl((SBX, SBY - 0.04, SBZ), 0.72, 0.08, hot, 32, rot=(math.pi / 2, 0, 0))
    B.box((SBX, SBY, 5.8), (0.04, 0.04, 1.4), steel)
    # clothes rail with hangers, a bench and a plant in the foreground
    B.box((-3.7, -0.4, 1.35), (1.8, 0.04, 0.04), steel)
    for rx in (-4.55, -2.85):
        B.cyl((rx, -0.4, 0.68), 0.025, 1.36, steel, 8)
        B.cyl((rx, -0.4, 0.03), 0.18, 0.06, steel, 12)
    for k in range(9):
        cl = kit.mat(random.choice(["FF2D7A", "22E1FF", "E8E8F0", "8B5CF6", "FFC43D", "2BD97F"]), 0.8, bump=0.3, scale=60)
        B.box((-4.4 + k * 0.2, -0.4 + random.uniform(-0.03, 0.03), 1.0), (0.06, 0.4, 0.62), cl, rot=(0, 0, 0.12))
    B.box((4.2, -2.4, 0.4), (1.9, 0.55, 0.08), kit.mat("5A3A22", 0.5, bump=0.3, scale=30))
    for bx in (3.4, 5.0):
        B.box((bx, -2.4, 0.2), (0.1, 0.5, 0.4), steel)
    pot, leaf = kit.mat("8A5A3A", 0.8), kit.mat("2E5A2A", 0.8, bump=0.6, scale=40)
    B.cyl((-4.4, -3.0, 0.4), 0.42, 0.8, pot, 14, r2=0.32)
    B.ball((-4.4, -3.0, 1.35), 0.75, leaf, 2, (1, 1, 1.2))
    # the billing counter (pink under-glow), a till with a glowing screen, bag handles
    ctop = kit.mat("12131A", 0.12, 0.2, coat=0.7)
    B.box(((CX0 + CX1) / 2, (CY0 + CY1) / 2, CTOP - 0.03), (CX1 - CX0, CY1 - CY0, 0.06), ctop)
    B.box(((CX0 + CX1) / 2, CY0 + 0.03, CTOP / 2 - 0.03), (CX1 - CX0 - 0.06, 0.05, CTOP - 0.08), kit.mat("1A1C24", 0.3, 0.4))
    B.box(((CX0 + CX1) / 2, CY0 - 0.01, 0.12), (CX1 - CX0 - 0.1, 0.02, 0.05), kit.glow("neon_pink", 8))
    B.box((1.0, 2.35, CTOP + 0.12), (0.34, 0.26, 0.2), dark)
    B.box((1.0, 2.2, CTOP + 0.2), (0.28, 0.02, 0.14), kit.glow("neon_cyan", 4))
    # lights: warm key, a pink and a cyan rim, a soft fill, a top on the counter
    kit.area("key_m", (-2.6, -2.6, 3.6), (0.4, 2.0, 1.2), 520, "FFE2B8", 3.0)
    kit.area("rim_pink_m", (5.0, 5.5, 3.2), (0.4, 2.2, 1.3), 520, "FF5DA8", 2.5)
    kit.area("rim_cyan_m", (-4.6, 5.0, 3.2), (0.4, 2.2, 1.3), 450, "7CC4FF", 2.5)
    kit.area("fill_m", (0.5, -4.0, 1.6), (0.4, 2.0, 1.1), 90, "D8E2FF", 4.0)
    kit.area("counter_m", (0.4, 1.0, 3.8), (0.4, 2.1, CTOP), 300, "FFF1DD", 1.6)
    kit.area("banner_m", (SBX, 4.8, 3.2), (VX, VY, 1.3), 220, "FF3C8C", 2.0)
    B.flush("mall_detail")

    # --- the hero and the Flash Sale ---
    b2 = hero(loc=(BX, BY, 0), rz=0.55)
    b2.mood("worried", 1); b2.mood("shocked", F(5.55)); b2.mood("sad", F(6.7))
    b2.mood("determined", F(13.45)); b2.mood("smug", F(14.2)); b2.mood("wink", F(15.0))
    b2.pose(1, F(5.6), bob=1)
    b2.pose(F(5.6), F(7.7), bob=1.8, lean=-0.5)
    b2.pose(F(7.7), F(13.45), bob=1)
    b2.pose(F(13.45), F(14.2), bob=1.0, hold=1.0)
    b2.pose(F(14.2), FRAMES, bob=1)
    b2.finish(FRAMES)
    v = villain(loc=(VX, VY, 0), rz=-0.55)
    v.shades_on(F(5.0))
    v.mood("smug", 1); v.mood("grin", F(5.4)); v.mood("determined", F(13.45)); v.mood("grin", F(13.9)); v.mood("bored", F(14.75))
    v.pose(1, F(5.4), bob=0.7)
    v.pose(F(5.4), F(7.6), bob=1.2, point=1.0, lean=-0.4)
    v.pose(F(7.6), F(13.5), bob=0.7)
    v.pose(F(13.5), F(14.7), bob=1.4, point=1.0, lean=-0.6)
    v.pose(F(14.7), FRAMES, bob=0.6)
    v.hop(F(13.6), 0.5)
    v.finish(FRAMES)

    # --- BEFORE: all 30 coins on the counter, swept to the villain's shopping bags by the 12th ---
    coins_m = [new_coin() for _ in range(N_ALL)]
    BAG_AT = (3.0, 2.3, 0.75)
    for i, cn in enumerate(coins_m):
        s, l = i // 5, i % 5
        p = pile_slot(MPILE0, CTOP, s, l)
        fs = F(5.45) + int(i * 1.5)
        hop(cn, fs, p, BAG_AT, n=9, apex=0.5, flips=2)
        vis(cn["o"], [(1, True), (fs + 9, False)])
        kit.key(cn["o"], "location", 1, p)
        kit.key(cn["o"], "rotation_euler", 1, (0, 0, cn["rz"]))
    bagc = [kit.mat(c, 0.45, coat=0.3) for c in ("FF2D7A", "22E1FF", "FFC43D", "E8E8F0", "8B5CF6")]
    for k, (bx, by) in enumerate(BAGS):                                   # 10 bags, one for every 3 coins
        bg = kit.cube((bx, by, 0.21), (0.3, 0.18, 0.42), bagc[k % 5], bev=0.01, rz=0.2 * ((k % 3) - 1))
        kit.cube((0, 0, 0.24), (0.31, 0.19, 0.04), kit.mat("F4F1EA", 0.6)).parent = bg
        vis(bg, [(1, False), (F(5.45) + k * 4 + 9, True), (F(8.0), False)])
    # --- AFTER: only the fun jar (9 coins) is on the counter; the sale takes those and only those ---
    jar_m = jar(MJAR[0], MJAR[1], CTOP, "pink")
    vis(jar_m, [(1, False), (F(13.4), True)])
    wcoins = [new_coin() for _ in range(N_WANT)]
    for m, cn in enumerate(wcoins):
        p = jar_slot(MJAR, CTOP, m)
        kit.key(cn["o"], "location", 1, p)
        kit.key(cn["o"], "rotation_euler", 1, (0, 0, cn["rz"]))
        fs = F(13.95) + (N_WANT - 1 - m) * 2                                # top coin first
        hop(cn, fs, p, BAG_AT, n=9, apex=0.6, flips=2)
        vis(cn["o"], [(1, False), (F(13.4), True), (fs + 9, False)])
    for k in range(3):                                                    # 3 bags: one for every 3 coins
        bx, by = BAGS[k]
        bg = kit.cube((bx, by, 0.21), (0.3, 0.18, 0.42), bagc[(k + 2) % 5], bev=0.01, rz=0.2 * ((k % 3) - 1))
        kit.cube((0, 0, 0.24), (0.31, 0.19, 0.04), kit.mat("F4F1EA", 0.6)).parent = bg
        vis(bg, [(1, False), (F(14.2) + k * 6, True)])
    B.flush("mall_props")


# =============================================================== THE FILM
D.shot(0.0, 2.6, "lobby", b1, size="full", angle="low", move="dolly_in", open="snap", frame="center",
       note="hook: the bang, Buddy drops in beside the glowing machine; coins pour")
D.shot(2.6, 4.9, "lobby", b1, size="close", angle="eye", move="arc_left", focus=(2.8, 1.9, 1.2), rack=[(3.7, b1)],
       note="second look: the pile, then Buddy's determined face: the goal")
D.shot(4.9, 6.5, "mall", v, size="full", angle="low", move="dolly_in", into="whip_right", frame="right",
       note="new place: the Flash Sale looms over Buddy and the 30 coins")
D.shot(6.5, 7.7, "mall", b2, size="medium", angle="eye", move="dolly_in", frame="left",
       note="the coins are gone by the 12th: Buddy's shock")
D.shot(7.7, 8.9, "lobby", b1, size="wide", angle="high", move="crane_down", into="whip_left",
       note="REWIND: back to salary day, the three empty jars appear")
D.shot(8.9, 10.4, "lobby", (JAR_XY[0][0], JAR_XY[0][1], DTOP), size="medium", angle="eye", move="dolly_in", height=0.95, frame="center",
       note="jar 1: fifteen coins for rent and groceries")
D.shot(10.4, 11.95, "lobby", (JAR_XY[1][0], JAR_XY[1][1], DTOP), size="close", angle="low", move="arc_right", height=0.95, frame="center",
       note="jar 2: nine coins for outings and food apps")
D.shot(11.95, 13.45, "lobby", (JAR_XY[2][0], JAR_XY[2][1], DTOP), size="close", angle="high", move="dolly_in", height=0.95, frame="center",
       note="jar 3 from a high angle: six coins saved")
D.shot(13.45, 14.6, "mall", v, size="medium", angle="low", move="dolly_in", into="smash", frame="right",
       note="AFTER: the same sale lunges at the one jar on the counter")
D.shot(14.6, 15.7, "mall", b2, size="close", angle="eye", move="static", frame="center",
       note="Buddy's smug face: only the fun jar")
D.shot(15.7, 17.9, "lobby", (JAR_XY[2][0], JAR_XY[2][1], DTOP), size="close", angle="eye", move="dolly_in", height=0.95, frame="center", into="defocus",
       note="day 30: the saved jar still glowing")
D.shot(17.9, 20.0, "lobby", b1, size="wide", angle="low", move="crane_up", frame="left",
       note="the title drop: Buddy, the machine and the jars")
D.shot(20.0, 24.0, "lobby", b1, size="full", angle="low", move="dolly_in", frame="center", screen_y=0.76,
       note="loop: the opening framing, the question")
D.flash(18.1, 0.7)
D.punch(13.6, 1.0)
D.punch(18.1, 0.6)
D.finish()

# =============================================================== TEXT (every string is in meta.json)
ov = Overlay(S)
# the hook, on the three hits (0 s, 0.95 s, 1.95 s)
ov.text("THIS MONTH…", "line", 1, F(3.4), y=0.14)
ov.text("ONE SALARY.", "line", F(0.95), F(3.4), y=0.22, hi="SALARY.", pop="slam")
ov.text("₹30,000", "hero", F(1.95), F(3.4), y=0.335, pop="slam")
# the goal
ov.text("LAST TILL THE 30TH.", "line", F(3.5), F(5.1), y=0.17, hi="30TH.", pop="slam")
# the villain
ov.text("ONE VILLAIN…", "line", F(5.0), F(6.6), y=0.14, pop="slam")
ov.text("THE FLASH SALE.", "line", F(5.2), F(6.6), y=0.22, pop="slam")
# before
ov.text("BEFORE: NO PLAN", "label", F(6.1), F(7.75), y=0.125)
ov.text("GONE BY THE 12TH.", "line", F(6.65), F(7.75), y=0.2, hi="12TH.", pop="slam")
# rewind and the split
ov.text("REWIND: SALARY DAY", "label", F(7.7), F(9.3), y=0.125)
ov.text("SPLIT IT FIRST.", "line", F(7.75), F(13.45), y=0.2, hi="FIRST.", pop="slam")
ov.text("50/30/20 rule of thumb", "small", F(9.3), F(13.45), y=0.125)
ov.text("₹15,000", "hero", F(8.9), F(10.4), y=0.335, hi="₹15,000", pop="slam")
ov.text("rent and groceries", "label", F(8.95), F(10.4), y=0.43)
ov.text("₹9,000", "hero", F(10.4), F(11.95), y=0.335, hi="₹9,000", pop="slam")
ov.text("outings, food apps", "label", F(10.45), F(11.95), y=0.43)
ov.text("₹6,000", "hero", F(11.95), F(13.45), y=0.335, hi="₹6,000", pop="slam")
ov.text("saved for later", "label", F(12.0), F(13.45), y=0.43)
# after
ov.text("AFTER: SAME SALE", "label", F(13.45), F(15.7), y=0.125)
ov.text("ONLY THE FUN JAR.", "line", F(13.6), F(15.7), y=0.2, hi="FUN JAR.", pop="slam")
# day 30
ov.text("DAY 30: STILL SAVED", "label", F(15.7), F(17.9), y=0.14, hi="SAVED")
ov.text("₹6,000", "hero", F(15.75), F(17.9), y=0.25, hi="₹6,000", pop="slam")
# the title drop and the joke
ov.text("THE THREE", "line", F(17.9), F(20.0), y=0.15, pop="slam")
ov.text("JARS", "hero", F(18.05), F(20.0), y=0.25, color="gold", pop="slam")
ov.text("Coming soon to", "label", F(18.0), F(20.0), y=0.385)
ov.text("your bank account.", "label", F(18.4), F(20.0), y=0.445)
# the question, the two choices and the call to action
ov.text("WHICH MOVIE", "line", F(20.0), F(21.15), y=0.14, pop="slam")
ov.text("have you lived?", "label", F(20.2), F(21.15), y=0.22)
ov.text("A: gone by the 12th", "label", F(20.4), 721, y=0.31, color="mint")
ov.text("B: the three jars", "label", F(20.55), 721, y=0.375, color="coral")
ov.text("Follow RXT", "line", F(21.15), 721, y=0.14, hi="RXT", pop="slam")
ov.text("for better financial health", "label", F(21.3), 721, y=0.22)

render.run(S, ov, render.cli())
