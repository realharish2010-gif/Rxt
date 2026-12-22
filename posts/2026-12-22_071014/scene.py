"""RXT Reel: "Who's richer at 60?" (The big number, told as a skit). Style: 3D Coin City.

Isha takes the metro from 25 to 35 and saves Rs 3,000 a month of cab money, Kabir does it from 35 to 60.
Four places: a wet office street under an elevated metro line, the metro platform, a jammed flyover,
a bay-side promenade before dawn with a giant wheel. The maths is in calc.py.

  python reels_blender.py run <folder> -- --check 1,40,300 --out stills
  extra preview arguments: --only street,metro (build only these sets)   --fast (small and rough)
"""
import os, sys, math, random
HERE = os.path.dirname(os.path.abspath(__file__))
SKILL = os.environ.get("STYLE_SKILL", HERE)
sys.path[:0] = [SKILL, HERE]


def _flag(name, value=False):
    if name not in sys.argv:
        return None
    i = sys.argv.index(name)
    v = sys.argv[i + 1] if value else True
    del sys.argv[i:i + (2 if value else 1)]
    return v


if _flag("--textcheck"):                  # the pipeline's own check: every on-screen string is in meta.json
    sys.path.insert(0, os.path.dirname(os.path.dirname(HERE)))
    import reels_blender
    print("TEXT_CHECK", reels_blender.text_check(HERE) or "PASS")
    sys.exit(0)
SHEET = _flag("--sheet", True)
if SHEET:                                 # preview only: a contact sheet of frames already in stills/
    from PIL import Image
    ims = [Image.open(os.path.join(HERE, "stills", f"f_{int(f):04d}.png")).convert("RGB").resize((400, 711)) for f in SHEET.split(",")]
    cols = min(4, len(ims))
    page = Image.new("RGB", (cols * 404, -(-len(ims) // cols) * 715))
    for i, im in enumerate(ims):
        page.paste(im, (i % cols * 404, i // cols * 715))
    page.save(os.path.join(HERE, "stills", "contact.jpg"), quality=90)
    sys.exit(0)
ONLY, FAST =_flag("--only", True), _flag("--fast")
if ONLY:
    os.environ["RXT_SETCHECK"] = os.environ.get("RXT_SETCHECK", "0")      # partial sets: nothing to score
want = lambda name: not ONLY or name in ONLY.split(",")

import bpy, bmesh
import numpy as np
from mathutils import Vector, Matrix, Euler
import kit, city, real, render, film, dress, calc
import setlib as L
from buddy import Buddy
from typography import Overlay

FRAMES = 720                              # 24.0 s
F = film.Director.frame
kit.reset(seed=60)
S = render.setup(frames=FRAMES)
S.render.use_motion_blur = False          # the speed budget, for the whole Reel
real.look(split=0.7, warmth=0.8, halation=0.5, grain=0.012, exposure=0.6, vignette=0.55)
S.cycles.samples = 12
S.cycles.adaptive_threshold = 0.05
S.cycles.denoising_quality = "BALANCED"
if FAST:
    S.render.resolution_x, S.render.resolution_y = 450, 800
    S.cycles.samples = 6
_film_grade = render.GRADE


def _grade_with_text_zone(a):
    """The film grade, plus a soft darkening behind the type (the same on every frame)."""
    a = _film_grade(a)
    h = a.shape[0]
    y = 1.0 - np.arange(h, dtype=np.float32) / h
    k = np.clip((0.56 - y) / 0.16, 0.0, 1.0) * np.clip(y / 0.12, 0.0, 1.0)      # full from y 0.12 to 0.40, gone by 0.56
    a[..., :3] *= (1.0 - 0.42 * k * k * (3 - 2 * k))[:, None, None]
    return a


render.GRADE = _grade_with_text_zone
D = film.Director(S, FRAMES, hook=0.75)   # a slightly softer bang, so the street already shows on frame 1
D.hook(0.0, 0.6, 1.9)
B = real.B

# ---- the money, computed ----
ISHA, KABIR = calc.isha[60], calc.kabir[60]
assert (ISHA, KABIR, calc.isha_in, calc.kabir_in) == (13656339, 5636540, 360000, 900000)
COIN_VALUE = 400000                       # on the promenade one coin is about Rs 4 lakh
N_ISHA, N_KABIR = round(ISHA / COIN_VALUE), round(KABIR / COIN_VALUE)
assert (N_ISHA, N_KABIR) == (34, 14)

# ---- the beats (seconds), from the voiceover ----
T_CAB, T_ISHA, T_METRO, T_FLY, T_SWAP, T_PLAT, T_BAY = 1.9, 3.1, 4.35, 6.9, 8.55, 10.1, 11.8
T_GUESS, T_KAB, T_CLIMB, T_REV, T_PULL, T_END = 13.4, 14.85, 16.6, 18.6, 20.1, 21.6


# ================================================================ helpers
def isha(**kw):                           # the same two friends in every place
    return Buddy(scale=0.6, hat="beanie", seed=3, **kw)


def kabir(**kw):
    return Buddy(scale=0.64, metal="silver", seed=8, **kw)


def constant(o):
    for fc in film._fcurves(o.animation_data.action):
        for kp in fc.keyframe_points:
            kp.interpolation = "CONSTANT"


def present(b, t0, t1):
    """The character is in this place only between t0 and t1 (otherwise far below the ground)."""
    home = b.g.location.copy()
    away = home - Vector((0, 0, 300))
    for f, p in ((1, home if t0 <= 0 else away), (F(t0), home), (F(t1), away)):
        kit.key(b.g, "location", f, p)
    constant(b.g)


def spot(loc, target, energy, col, deg=70, soft=0.3, blend=0.6):
    l = bpy.data.lights.new("spot", "SPOT"); l.energy = energy; l.color = kit.rgb(col)[:3]
    l.spot_size = math.radians(deg); l.spot_blend = blend; l.shadow_soft_size = soft
    o = bpy.data.objects.new("spot", l); bpy.context.scene.collection.objects.link(o)
    o.location = loc; kit.aim(o, target)
    return o


def smooth(o):
    for p in o.data.polygons:
        p.use_smooth = True
    return o


# ---- struck gold coins: a raised rim, a recessed face with a ring, a reeded edge; one shared mesh ----
def coin_mesh(r):
    name = f"rcoin_{r}"
    if name in bpy.data.meshes:
        return bpy.data.meshes[name]
    h, n = r * 0.22, 88
    prof = [(0.0, 0.36), (0.50, 0.36), (0.53, 0.42), (0.58, 0.42), (0.61, 0.36), (0.80, 0.36), (0.84, 0.5),
            (0.955, 0.5), (1.0, 0.40), (1.0, -0.40), (0.955, -0.5), (0.0, -0.5)]
    bm = bmesh.new(); rings = []
    for pr, pz in prof:
        if pr == 0:
            rings.append([bm.verts.new((0, 0, pz * h))]); continue
        ring = []
        for k in range(n):
            a = k * math.tau / n
            q = r * pr * (0.982 if pr == 1.0 and k % 2 else 1.0)
            ring.append(bm.verts.new((q * math.cos(a), q * math.sin(a), pz * h)))
        rings.append(ring)
    for a, b in zip(rings, rings[1:]):
        for k in range(n):
            j = (k + 1) % n
            if len(a) == 1:
                bm.faces.new((a[0], b[k], b[j]))
            elif len(b) == 1:
                bm.faces.new((a[k], b[0], a[j]))
            else:
                bm.faces.new((a[k], b[k], b[j], a[j]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    m = kit.mat("gold", 0.24, 1.0, coat=0.4)
    m["rxt_up"] = 1                       # polished: no blotchy roughness patches when a coin is in the air
    me.materials.append(m)
    return me


def stack(x, y, r, lands, z=0.0, rnd=None):
    """A coin stack: coin i lands on frame lands[i] (falls ~9 frames, a small bounce)."""
    rnd = rnd or random.Random(int(x * 100) + len(lands))
    h, me = r * 0.225, coin_mesh(r)
    for i, fl in enumerate(lands):
        o = bpy.data.objects.new("coin", me); bpy.context.scene.collection.objects.link(o)
        px, py = x + rnd.uniform(-0.035, 0.035) * r * 2, y + rnd.uniform(-0.035, 0.035) * r * 2
        zz = z + h * (i + 0.5); rz = rnd.uniform(0, 6)
        o.location = (px, py, zz); o.rotation_euler = (0, 0, rz)
        if fl > 1:
            kit.show_between(o, max(2, fl - 9))
            for df, dz, rx in ((-9, 3.4, 1.0), (-6, 2.2, 0.6), (-3, 0.95, 0.25), (0, 0, 0), (2, 0.05, 0), (4, 0, 0)):
                kit.key(o, "location", max(1, fl + df), (px, py, zz + dz))
                kit.key(o, "rotation_euler", max(1, fl + df), (rx, 0, rz))
    return z + h * len(lands)


def cab(loc, rz=0.0, lights="on", keep_lamps=True):
    """The same black cab with a yellow roof everywhere (blank lit roof sign, no text)."""
    c = L.car(loc, rz, "17181D", "hatch", lights=lights)
    yel = kit.mat("F2A81D", 0.35, coat=0.8)
    parts = [kit.cube((0, 0.50, 1.545), (1.22, 1.5, 0.05), yel, bev=0.02),
             kit.cube((0, -0.33, 1.585), (0.46, 0.14, 0.1), kit.glow("FFD98A", 3), bev=0.02),
             kit.cube((0, -0.33, 1.53), (0.52, 0.2, 0.03), kit.mat("0C0C0E", 0.5))]
    for s in (-1, 1):
        parts.append(kit.cube((s * 0.812, 0.1, 0.8), (0.012, 2.7, 0.07), yel))
    for p in parts:
        p.parent = c
    if not keep_lamps:
        drop_lamps(c)
    return c


def drop_lamps(c):
    for o in [o for o in c.children if o.type == "LIGHT"]:
        bpy.data.objects.remove(o, do_unlink=True)


def tower(x, y, w, d, h, z0=0.0, crown=None):
    """A glass tower with lit rooms, a setback, a roof edge, a lit crown or a red mast light."""
    facs, roof = city.facades(), kit.mat("16171A", 0.8)
    kit.cube((x, y, z0 + h / 2), (w, d, h), random.choice(facs))
    kit.cube((x, y, z0 + h + 0.3), (w + 0.5, d + 0.5, 0.6), roof)
    top = z0 + h
    if random.random() < 0.5:
        h2 = h * random.uniform(0.15, 0.35)
        kit.cube((x, y, top + h2 / 2), (w * 0.66, d * 0.66, h2), random.choice(facs))
        kit.cube((x, y, top + h2 + 0.2), (w * 0.7, d * 0.7, 0.4), roof); top += h2
    col = crown or random.choice(["neon_cyan", "neon_pink", "neon_violet", "warm", "cool", None, None])
    if col:
        kit.cube((x, y - d / 2 - 0.1, z0 + h - 1.0), (w * 0.94, 0.12, 0.45), kit.glow(col, 6))
        if random.random() < 0.5:
            kit.cube((x + random.choice((-1, 1)) * w * 0.47, y - d / 2 - 0.1, z0 + h * 0.55), (0.35, 0.12, h * 0.8), kit.glow(col, 4))
    if random.random() < 0.55:
        kit.cyl((x, y, top + 3), 0.12, 6, roof, 8); kit.ball((x, y, top + 6.2), 0.4, kit.glow("red", 14), 10)


def lamp_post(x, y, side, h=7.0, col="FFD3A0", z=0.0, power=0):
    pole = kit.mat("2A2D33", 0.35, 0.8)
    B.cyl((x, y, z + h / 2), 0.075, h, pole, 12)
    B.cyl((x, y, z + 0.3), 0.13, 0.6, pole, 12)
    B.box((x + side * 0.8, y, z + h), (1.7, 0.09, 0.09), pole)
    B.box((x + side * 1.45, y, z + h - 0.07), (0.8, 0.3, 0.1), kit.glow(col, 26))
    if power:
        spot((x + side * 1.45, y, z + h - 0.2), (x + side * 1.45, y, z), power, col, 105, 0.4)


# ================================================================ PLACE 1: the office street
IX, KX, GY = -6.15, -4.45, 1.2            # where the two friends stand, near the kerb


def street_set():
    city.street(frames=FRAMES, near=44, cars=8, wires=False, density=0.9)
    # the elevated metro line running up the avenue, a lit train on it
    conc = real.concrete("6E6D70", wet=0.0, scale=1.6)
    dk, steel = kit.mat("15171B", 0.5, 0.4), kit.mat("A9B1BC", 0.28, 0.9)
    VX = 1.6
    for y in range(12, 150, 14):
        B.box((VX, y, 3.4), (1.2, 1.4, 6.8), conc, bev=0.05)
        B.box((VX, y, 7.0), (4.4, 1.6, 0.6), conc, bev=0.05)
        for s in (-1, 1):
            B.box((VX + s * 0.62, y - 0.72, 3.0), (0.05, 0.05, 5.4), kit.glow("neon_cyan" if s < 0 else "neon_pink", 5))
    B.box((VX, 85, 7.6), (4.8, 160, 0.6), conc)
    for s in (-1, 1):
        B.box((VX + s * 2.4, 85, 8.2), (0.16, 160, 0.9), conc)
        B.box((VX + s * 2.42, 85, 7.45), (0.06, 160, 0.06), kit.glow("neon_cyan", 5))
    B.flush("viaduct")
    parts = []
    for k in range(5):
        y = k * 9.2
        parts.append(kit.cube((0, y, 1.55), (2.6, 9.0, 2.5), kit.mat("B9C0CA", 0.3, 0.7), bev=0.25))
        for s in (-1, 1):
            parts.append(kit.cube((s * 1.31, y, 1.85), (0.03, 8.2, 0.85), kit.glow("FFE6BE", 5)))
            parts.append(kit.cube((s * 1.32, y, 1.05), (0.03, 8.9, 0.14), kit.glow("neon_pink", 3)))
            for q in range(5):
                parts.append(kit.cube((s * 1.33, y - 4.1 + q * 2.05, 1.7), (0.04, 0.3, 1.9), kit.mat("8C95A1", 0.3, 0.8)))
    parts.append(kit.cube((0, -4.5, 1.95), (2.0, 0.06, 0.9), kit.mat("07080B", 0.05, coat=1.0)))
    for s in (-1, 1):
        parts.append(kit.cube((s * 0.85, -4.54, 1.0), (0.4, 0.06, 0.16), kit.glow("F4F6FF", 26)))
    parts.append(kit.cube((0, -4.54, 2.55), (1.2, 0.06, 0.2), kit.glow("neon_cyan", 7)))
    train = kit.group(parts, name="train")
    for f0, f1, y0, y1 in ((1, 200, 52, 14), (F(T_END) - 12, FRAMES, 52, 30)):
        kit.key(train, "location", f0, (VX, y0, 7.9)); kit.key(train, "location", f1, (VX, y1, 7.9))
    city._linear(train)
    # the metro stairs on the left pavement: a glass-sided, neon-edged flight going up to the line
    tile, glow_w = L.surface("long_white_tiles", 1.6), kit.glow("EAF4FF", 5)
    sx0, sy0, n = -9.3, 5.6, 22
    for k in range(n):
        B.box((sx0, sy0 + k * 0.32, 0.3 + (k + 0.5) * 0.19), (2.0, 0.34, 0.2), L.surface("terrazzo_tiles", 1.5, wet=0.3))
        B.box((sx0, sy0 + k * 0.32 - 0.175, 0.3 + (k + 1) * 0.19), (1.96, 0.02, 0.03), kit.glow("FFD27A", 2.5))
    a = math.atan2(0.19, 0.32); ln = n * 0.32 / math.cos(a); my, mz = sy0 + n * 0.16, 0.3 + n * 0.095
    for s in (-1, 1):
        B.box((sx0 + s * 1.06, my, mz + 0.45), (0.1, ln, 1.0), tile, rot=(a, 0, 0))
        B.box((sx0 + s * 1.06, my, mz + 1.0), (0.12, ln, 0.07), steel, rot=(a, 0, 0))
        B.box((sx0 + s * 1.12, my, mz + 2.75), (0.09, ln, 0.09), kit.glow("neon_cyan", 9), rot=(a, 0, 0))
        for y in (sy0 - 0.1, sy0 + 3.4, sy0 + 6.8):
            B.box((sx0 + s * 1.12, y, 1.7 + (y - sy0) * 0.59), (0.1, 0.1, 3.0), steel)
        B.box((sx0 + s * 0.6, my, mz + 2.68), (0.08, ln, 0.03), glow_w, rot=(a, 0, 0))
    B.box((sx0, my, mz + 2.82), (2.5, ln + 0.4, 0.08), dk, rot=(a, 0, 0))
    B.box((sx0, sy0 - 0.25, 3.3), (2.6, 0.14, 0.62), dk)                    # the portal's blank sign: a train line and stops
    B.box((sx0, sy0 - 0.33, 3.3), (2.2, 0.02, 0.07), kit.glow("neon_cyan", 10))
    for q in range(5):
        B.cyl((sx0 - 0.95 + q * 0.475, sy0 - 0.34, 3.3), 0.1, 0.03, kit.glow("FFFFFF" if q != 2 else "neon_pink", 8), 20, rot=(math.pi / 2, 0, 0))
    kit.area("stairs", (sx0, sy0 + 1.6, 3.5), (sx0, sy0 + 2.2, 0.8), 260, "DDEEFF", 1.5)
    # a footbridge from the stairs over the road to the line, windows lit
    B.box((-4.0, 15.5, 5.3), (11.4, 2.4, 0.3), conc); B.box((-4.0, 15.5, 8.0), (11.8, 2.8, 0.18), dk)
    B.box((-4.0, 14.4, 5.85), (11.4, 0.08, 0.9), steel)
    B.box((-4.0, 14.3, 5.2), (11.4, 0.05, 0.09), kit.glow("neon_pink", 9))
    for q in range(9):
        B.box((-9.6 + q * 1.4, 14.35, 6.8), (0.07, 0.08, 2.4), steel)
    B.box((-4.0, 15.5, 7.85), (11.0, 0.2, 0.05), glow_w)
    B.box((-4.0, 16.6, 6.6), (11.2, 0.05, 2.0), kit.mat("7D8AA0", 0.5, emit=0.5, sample=False))
    B.flush("metro_entrance")
    # the cab waiting at the kerb and what the night left on the pavement
    cab((-2.55, 3.5, 0), 0.12)
    L.prop("concrete_road_barrier", (-7.35, -1.7, 0.0), 0.5, 0.9)
    L.prop("plastic_crate_02", (-7.9, 2.9, 0.3), 0.3); L.prop("planter_box_01", (-8.2, 4.1, 0.3), 0.0)
    kit.night_sky(top="070B1E", mid="1C2350", horizon="5A3A66")
    kit.hero_lights(hero=((IX + KX) / 2, GY, 1.0), power=0.42)
    kit.area("sign_pool", (-9.0, 2.0, 4.2), (IX, GY, 0.6), 420, "6FD8FF", 1.6)


with D.place("street", exposure=0.35):
    if want("street"):
        street_set()
    s_i = isha(loc=(IX, GY, 0), rz=0.22)
    s_k = kabir(loc=(KX, GY + 0.1, 0), rz=-0.22)
    s_i.mood("happy", 1); s_i.mood("smug", F(1.9)); s_i.mood("grin", F(3.1)); s_i.mood("wink", F(T_END + 1.1)); s_i.mood("grin", F(T_END + 1.7))
    s_k.mood("smug", 1); s_k.mood("grin", F(1.9)); s_k.mood("bored", F(3.4)); s_k.mood("worried", F(T_END - 0.5)); s_k.mood("happy", F(T_END + 1.4))
    s_i.pose(1, F(3.05), bob=1); s_i.pose(F(3.05), F(5), bob=1.3, cheer=0.9); s_i.pose(F(5), F(T_END - 0.6), bob=1)
    s_i.pose(F(T_END - 0.6), FRAMES, bob=1.3, cheer=1)
    s_k.pose(1, F(1.9), bob=1); s_k.pose(F(1.9), F(3.2), bob=1, point=1.0, lean=0.3); s_k.pose(F(3.2), FRAMES, bob=0.9)
    s_i.finish(FRAMES); s_k.finish(FRAMES)


# ================================================================ PLACE 2: the metro platform
def metro_set():
    """An elevated station: a stainless train with open doors on the left, tactile line, trussed roof
    with tube lights running away, benches and glowing panels on the right, the city beyond."""
    floor = L.surface("large_floor_tiles_02", 2.4, tint="8A9099", keep=0.4, wet=0.35, rough=-0.25, relief=0.4)
    steel, dk = kit.mat("AEB6C1", 0.26, 0.92), kit.mat("14161B", 0.45, 0.5)
    skin = kit.mat("C3CAD3", 0.28, 0.85)
    y0, y1 = -7.0, 48.0; ym, yl = (y0 + y1) / 2, y1 - y0
    kit.cube((0.6, ym, -0.3), (6.4, yl, 0.6), floor)
    B.box((-2.62, ym, 0.004), (0.06, yl, 0.012), kit.mat("E8E8E8", 0.5))
    for k in range(int(yl / 0.42)):                                          # tactile tiles, dot by dot near the lens
        y = y0 + k * 0.42
        B.box((-2.2, y, 0.008), (0.42, 0.4, 0.016), kit.mat("E2A21C", 0.6))
        if y < 9:
            for a in range(4):
                for b in range(4):
                    B.cyl((-2.35 + a * 0.1, y - 0.15 + b * 0.1, 0.02), 0.025, 0.014, kit.mat("F0B02A", 0.5), 8)
    # ---- the train
    X = -2.86
    mod = 3.3
    for k in range(int(yl / mod)):
        y = y0 + k * mod + 1.0                                                # the middle of a door
        for e in (-1, 1):                                                    # door leaves, slid open
            B.box((X + 0.02, y + e * 0.92, 1.12), (0.05, 0.5, 2.2), skin, bev=0.01)
            B.box((X + 0.05, y + e * 0.92, 1.5), (0.02, 0.32, 0.9), kit.mat("0A0D12", 0.06, coat=1.0))
            B.box((X + 0.055, y + e * 0.69, 1.12), (0.02, 0.05, 2.1), kit.glow("neon_cyan", 5))
        B.box((X, y, 2.36), (0.12, 1.5, 0.28), skin)
        B.box((X + 0.07, y, 2.36), (0.02, 1.0, 0.09), kit.glow("9BFF3B", 6))
        w = y + mod / 2
        B.box((X, w, 0.5), (0.12, 1.85, 1.0), skin); B.box((X, w, 2.36), (0.12, 1.85, 0.6), skin)
        for e in (-1, 1):
            B.box((X, w + e * 0.8, 1.5), (0.12, 0.26, 1.2), skin)
        B.box((X + 0.07, w, 0.78), (0.02, 1.85, 0.12), kit.glow("neon_pink", 3)); B.box((X + 0.07, w, 0.62), (0.02, 1.85, 0.06), kit.glow("neon_violet", 4))
        B.box((-4.95, w, 0.42), (0.55, 2.2, 0.12), kit.mat("2E6BC4", 0.45)); B.box((-5.18, w, 0.8), (0.1, 2.2, 0.7), kit.mat("2E6BC4", 0.45))   # seats
        B.box((-5.3, w, 1.65), (0.05, 1.7, 0.9), kit.mat("0A1020", 0.05, coat=1.0))
        for e in (-0.5, 0.5):                                                # poles, straps
            B.cyl((-3.6, w + e * 1.6, 1.3), 0.018, 2.6, kit.mat("F0C040", 0.3, 0.8), 10)
        for q in range(5):
            yy = w - 1.2 + q * 0.6
            B.box((-3.9, yy, 2.05), (0.02, 0.03, 0.35), dk); B.box((-3.9, yy, 1.86), (0.03, 0.14, 0.12), kit.mat("E8E4DA", 0.5))
    B.box((X, ym, 2.88), (0.12, yl, 0.5), skin); B.box((-4.2, ym, 3.14), (2.8, yl, 0.1), skin)
    B.box((-4.2, ym, -0.02), (2.7, yl, 0.06), L.surface("terrazzo_tiles", 1.6, tint="6E7480"))
    B.box((-5.36, ym, 1.4), (0.06, yl, 2.8), kit.mat("D9DEE6", 0.4)); B.box((-4.2, ym, 2.72), (2.4, yl, 0.05), kit.mat("E8ECF2", 0.5))
    for dx in (-4.7, -3.7):
        B.box((dx, ym, 2.68), (0.16, yl, 0.03), kit.glow("F2F7FF", 6))
    for y in (-1.0, 5.6, 14.0):
        kit.area("car", (-4.1, y, 2.6), (-3.2, y, 0), 130, "EAF2FF", 1.4)
    # ---- roof: trusses, ribbed sheet, tubes
    B.box((0.9, ym, 4.45), (7.6, yl, 0.08), L.surface("worn_corrugated_iron", 2.0, tint="3A4656", keep=0.2))
    for k in range(10):
        y = y0 + 1.5 + k * 5.5
        B.box((0.9, y, 4.25), (7.4, 0.14, 0.2), dk); B.box((0.9, y, 3.75), (7.4, 0.08, 0.08), dk)
        for q in range(9):
            B.box((-2.4 + q * 0.82, y, 4.0), (0.05, 0.06, 0.62), dk, rot=(0, 0.75 if q % 2 else -0.75, 0))
        B.cyl((3.05, y, 2.2), 0.15, 4.4, steel, 24)
        B.cyl((3.05, y, 0.5), 0.17, 0.12, kit.glow("neon_cyan", 5), 24)
        for tx in (-0.9, 1.7):
            B.box((tx, y + 2.7, 3.72), (0.14, 3.6, 0.06), kit.glow("E6F2FF", 9)); B.box((tx, y + 2.7, 3.78), (0.24, 3.7, 0.06), dk)
    for y, e in ((1.2, 230), (7.0, 260), (15.0, 260)):
        kit.area("tubes", (0.4, y, 3.65), (0.4, y, 0), e, "DDEBFF", 2.4)
    # ---- right side: a parapet with glass, benches, panels, a route map, bins, plants
    B.box((3.75, ym, 0.55), (0.14, yl, 1.1), real.concrete("7A7D84")); B.box((3.72, ym, 1.16), (0.12, yl, 0.08), steel)
    for y, cols in ((3.4, ("neon_violet", "neon_pink")), (9.0, ("neon_cyan", "neon_violet")), (14.5, ("coral", "neon_pink")), (20.0, ("neon_cyan", "mint"))):
        city.billboard(3.5, y, 2.2, 2.0, 1.25, 1, list(cols))
    for y in (1.2, 6.2, 11.8):
        L.prop("painted_wooden_bench", (3.1, y, 0), -math.pi / 2, 1.0)
    L.prop("metal_trash_can", (3.0, 4.6, 0), -1.5, 0.9); L.prop("potted_plant_02", (3.2, 2.5, 0), 0.4, 1.1)
    L.prop("potted_plant_01", (3.2, 7.9, 0), 1.4, 0.9); L.prop("vintage_suitcase", (2.6, 1.7, 0), 0.9, 0.9)
    B.box((0.6, 6.4, 3.25), (2.7, 0.12, 0.5), dk)                           # a hanging board: a line and its stops, no text
    B.box((0.6, 6.33, 3.25), (2.3, 0.02, 0.05), kit.glow("neon_cyan", 8))
    for q in range(6):
        B.cyl((-0.5 + q * 0.44, 6.32, 3.25), 0.075, 0.02, kit.glow("neon_pink" if q == 2 else "FFFFFF", 7), 18, rot=(math.pi / 2, 0, 0))
    for e in (-1, 1):
        B.cyl((0.6 + e * 1.1, 6.4, 3.65), 0.02, 0.5, dk, 8)
    L.prop("wall_clock", (2.6, 6.33, 3.0), 0, 1.5)
    B.flush("platform")
    for _ in range(26):                                                      # the city beyond the parapet and the end of the line
        x, y = random.uniform(16, 80), random.uniform(6, 150)
        tower(x, y, random.uniform(9, 15), random.uniform(9, 15), random.uniform(20, 62), -16)
    for k in range(9):
        tower(-36 + k * 11, random.uniform(120, 170), 11, 11, random.uniform(40, 90), -16)
    city.crowd([(1.9, 12.5), (0.2, 16.0), (2.1, 18.5), (-1.2, 21.0)], FRAMES, party=False)
    kit.night_sky(top="070B1E", mid="1C2350", horizon="4A3A6A")
    kit.area("key", (2.6, -3.4, 3.2), (0.1, 1.0, 0.9), 430, "FFE2B8", 1.8)
    kit.area("rim_pink", (2.8, 4.0, 2.8), (0.1, 1.0, 1.0), 330, "FF5DA8", 1.2)
    kit.area("rim_cyan", (-2.3, 3.6, 2.4), (0.1, 1.0, 1.0), 260, "7CC4FF", 1.2)


MX, MY = 0.1, 1.0
with D.place("metro", exposure=0.0, bounds=((-2.6, -6.5, 0.05), (3.4, 40, 3.6))):
    if want("metro"):
        metro_set()
    m_i = isha(loc=(MX, MY, 0), rz=0.1)
    m_k = kabir(loc=(MX, MY, 0), rz=-0.05)
    m_i.mood("happy", 1); m_i.mood("grin", F(5.1))
    m_i.pose(1, F(4.9), bob=1); m_i.pose(F(4.9), FRAMES, bob=1.3, cheer=0.8)
    m_k.mood("determined", 1); m_k.mood("smug", F(10.9))
    m_k.pose(1, F(10.6), bob=1); m_k.pose(F(10.6), FRAMES, bob=1.2, wave=0.6)
    present(m_i, 0, 8.5); present(m_k, 8.6, 24)
    m_i.finish(FRAMES); m_k.finish(FRAMES)
    # one coin = one year of saving: Isha's 10 years, then Kabir's 25
    stack(1.22, 1.15, 0.36, [F(4.95) + round(k * 5.2) for k in range(10)])
    stack(-1.02, 1.15, 0.36, [F(10.15) + round(k * 1.55) for k in range(25)])


# ================================================================ PLACE 3: the jammed flyover
CX = 0.0


def flyover_set():
    road = L.surface("asphalt_02", 3.6, tint="3A3B40", keep=0.4, wet=0.85, relief=1.2)
    conc = real.concrete("7A7A7E", wet=0.0, scale=1.6)
    kit.cube((1.5, 60, -0.4), (15.0, 160, 0.8), road)
    paint = L.surface("worn_asphalt", 2.2, tint="D8D5CB", keep=0.2, wet=0.4, relief=0.8)
    for k in range(34):
        for x in (-1.6, 1.6, 4.8):
            kit.plane((x, -10 + k * 4.4, 0.005), (0.13, 2.2), paint)
    for sx, x in ((-1, -5.6), (1, 8.6)):                                     # crash barriers with a rail and reflectors
        B.box((x, 60, 0.45), (0.34, 160, 0.9), conc); B.box((x, 60, 0.95), (0.12, 160, 0.1), kit.mat("A9B1BC", 0.3, 0.9))
        B.box((x - sx * 0.19, 60, 0.62), (0.03, 160, 0.05), kit.glow("neon_cyan" if sx < 0 else "neon_pink", 5))
        for k in range(60):
            B.box((x - sx * 0.19, -9 + k * 2.2, 0.36), (0.03, 0.14, 0.08), kit.glow("FF9F3A", 6))
    for k in range(9):
        lamp_post(-5.6, 4 + k * 15, 1, 8.5, power=1500 if k < 2 else 0); lamp_post(8.6, 9 + k * 15, -1, 8.5, col="BFE0FF", power=1300 if k < 1 else 0)
    B.box((1.5, 34, 7.2), (15.0, 0.4, 0.5), kit.mat("3A3E46", 0.4, 0.7))        # a gantry with blank lit panels and arrows
    for x in (-5.4, 8.4):
        B.box((x, 34, 3.6), (0.4, 0.4, 7.2), kit.mat("3A3E46", 0.4, 0.7))
    for x, c in ((-2.4, "18B36B"), (3.6, "2E6BC4")):
        B.box((x, 33.7, 7.6), (4.6, 0.12, 2.2), kit.mat(c, 0.5, emit=0.9, sample=False))
        for q in (-1, 1):
            B.box((x + q * 1.1, 33.6, 7.4), (0.2, 0.04, 1.1), kit.glow("FFFFFF", 3))
            for e in (-1, 1):
                B.box((x + q * 1.1 + e * 0.2, 33.6, 7.95), (0.2, 0.04, 0.55), kit.glow("FFFFFF", 3), rot=(0, e * -0.7, 0))
    B.flush("flyover")
    # the jam: headlights coming at us on the left lanes, tail lights going away on the right ones
    n = 0
    for x, toward, y in ((-3.2, True, 1.6), (0.0, True, 5.6), (3.2, False, -1.2), (6.4, False, 2.6)):
        while y < 88:
            c = L.car((0, 0, 0), 0.0 if toward else math.pi, random.choice(["8A1F24", "C9C3B5", "2B3A55", "6E7378", "3F5E4A", "E8E4DA"]),
                      random.choice(["hatch", "sedan", "sedan", "van"]), lights="on")
            n += 1
            if not (toward and y < 7):
                drop_lamps(c)
            px, creep = x + random.uniform(-0.15, 0.15), random.uniform(1.0, 2.2) * (-1 if toward else 1) * (0.25 if y < 9 else 1)
            kit.key(c, "location", F(6.4), (px, y, 0)); kit.key(c, "location", F(10.6), (px, y + creep, 0)); city._linear(c)
            y += random.uniform(5.0, 6.4)
    print("flyover cars", n)
    c = cab((CX, 0, 0))
    B.box((CX, 0.62, 1.58), (1.3, 0.62, 0.05), kit.mat("0B0C0F", 0.35, 0.5)); B.flush("sunroof")
    for _ in range(34):                                                      # towers on both sides, their feet far below
        s = random.choice((-1, 1)); y = random.uniform(10, 170); x = s * random.uniform(20, 62) + 1.5
        tower(x, y, random.uniform(9, 15), random.uniform(9, 15), random.uniform(28, 78), -18)
    for k in range(10):
        tower(-46 + k * 10.5, random.uniform(135, 185), 10, 11, random.uniform(50, 110), -18)
    kit.night_sky(top="060A1C", mid="20204E", horizon="6A3A5E")
    kit.area("key", (-3.6, -4.6, 5.0), (CX, 0.6, 2.0), 900, "FFE2B8", 2.4)
    kit.area("rim_pink", (3.8, 4.6, 4.6), (CX, 0.6, 2.0), 950, "FF5DA8", 1.6)
    kit.area("rim_cyan", (-4.0, 4.6, 4.2), (CX, 0.6, 2.0), 850, "7CC4FF", 1.6)
    kit.area("fill", (1.5, -7.0, 2.2), (CX, 0.0, 1.0), 170, "D8E2FF", 4.0)


with D.place("flyover", exposure=0.35):
    if want("flyover"):
        flyover_set()
    f_k = kabir(loc=(CX, 0.62, 1.29), rz=0.12)                              # standing up through the cab's roof
    f_i = isha(loc=(CX, 0.62, 1.31), rz=-0.12)
    f_k.mood("smug", 1); f_k.mood("grin", F(7.5)); f_k.pose(1, F(7.0), bob=1); f_k.pose(F(7.0), FRAMES, bob=1, wave=1.0)
    f_i.mood("grin", 1); f_i.mood("smug", F(9.3)); f_i.pose(1, F(8.7), bob=1); f_i.pose(F(8.7), FRAMES, bob=1.2, cheer=0.9)
    present(f_k, 0, T_SWAP); present(f_i, T_SWAP, 24)
    f_k.finish(FRAMES); f_i.finish(FRAMES)


# ================================================================ PLACE 4: the promenade by the bay, before dawn
IPX, KPX = -0.72, 0.86                    # Isha and Kabir at 60, their stacks outside them
ISX, KSX, SY = -1.95, 2.05, 0.35
CR = 0.46                                  # coin radius; 34 coins are 3.5 m, 14 are 1.45 m


def water(size, loc):
    m = bpy.data.materials.new("bay_water"); m.use_nodes = True; m["rxt_up"] = 1
    nt = m.node_tree; N, K = nt.nodes, nt.links.new; b = N["Principled BSDF"]
    b.inputs["Base Color"].default_value = kit.rgb("0A1526"); b.inputs["Roughness"].default_value = 0.07
    b.inputs["Specular IOR Level"].default_value = 0.9
    geo = N.new("ShaderNodeNewGeometry"); prev = None
    for sc, st, di in (((0.35, 0.9, 1), 0.5, 0.35), ((1.6, 3.4, 1), 0.35, 0.07)):
        mp = N.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = sc; K(geo.outputs["Position"], mp.inputs["Vector"])
        kit.key(mp.inputs["Location"], "default_value", 1, (0, 0, 0)); kit.key(mp.inputs["Location"], "default_value", FRAMES, (3.0 * sc[0], 5.0 * sc[1], 2.0))
        t = N.new("ShaderNodeTexNoise"); t.inputs["Scale"].default_value = 1.0; t.inputs["Detail"].default_value = 3; K(mp.outputs["Vector"], t.inputs["Vector"])
        bp = N.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = st; bp.inputs["Distance"].default_value = di; K(t.outputs["Fac"], bp.inputs["Height"])
        if prev:
            K(prev.outputs["Normal"], bp.inputs["Normal"])
        prev = bp
    K(prev.outputs["Normal"], b.inputs["Normal"])
    return kit.plane(loc, size, m)


def ring_mesh(r, t, seg=96):
    bpy.ops.mesh.primitive_torus_add(major_radius=r, minor_radius=t, major_segments=seg, minor_segments=6, rotation=(math.pi / 2, 0, 0))
    o = bpy.context.object; bpy.ops.object.transform_apply(location=False, rotation=True, scale=False)
    return o


def giant_wheel(x, y, z, r=17.0):
    """A big turning wheel of light on the far pier: two neon rims, spokes, glowing cabins, A-frame legs."""
    st = kit.mat("8E97A6", 0.35, 0.8); parts = []
    for rr, t, col, e in ((r, 0.16, "neon_pink", 9), (r * 0.93, 0.1, "neon_cyan", 8), (r * 0.42, 0.1, "neon_violet", 8)):
        for dy in (-0.7, 0.7):
            o = ring_mesh(rr, t); o.location = (0, dy, 0); o.data.materials.append(kit.glow(col, e)); parts.append(o)
    WB = real.Batch()
    for k in range(24):
        a = k * math.tau / 24
        for dy in (-0.7, 0.7):
            WB.box((math.sin(a) * r / 2, dy, math.cos(a) * r / 2), (0.07, 0.07, r), st, rot=(0, a, 0))
        for q in range(2, 9):
            WB.ball((math.sin(a) * r * q / 9, -0.8, math.cos(a) * r * q / 9), 0.13, kit.glow(("neon_cyan", "neon_pink", "FFE3B5")[k % 3], 9), 1)
        c = kit.glow(("FFD9A0", "neon_pink", "neon_cyan", "FFF1D6")[k % 4], 5)
        WB.box((math.sin(a) * (r + 0.9), 0, math.cos(a) * (r + 0.9)), (1.2, 1.3, 1.25), c)
        WB.box((math.sin(a) * (r + 0.9), 0, math.cos(a) * (r + 0.9)), (1.3, 1.4, 0.3), st)
    WB.cyl((0, 0, 0), 1.0, 2.4, kit.glow("FFE3B5", 6), 24, rot=(math.pi / 2, 0, 0))
    parts += WB.flush("wheel")
    w = kit.group(parts, (x, y, z), name="wheel")
    kit.key(w, "rotation_euler", 1, (0, 0, 0)); kit.key(w, "rotation_euler", FRAMES, (0, 0.9, 0)); city._linear(w)
    for dy in (-1.6, 1.6):
        for s in (-1, 1):
            a = math.atan2(s * 8.5, z + 1)
            B.box((x + s * 4.25, y + dy, (z - 1) / 2), (0.55, 0.45, math.hypot(8.5, z + 1)), st, rot=(0, -a, 0))
    B.box((x, y, -0.7), (32, 9, 1.2), real.concrete("5A5B60"))
    for k in range(16):
        B.ball((x - 15 + k * 2, y - 4.6, 0.5), 0.22, kit.glow("FFD08A", 10), 1)


def fireworks(loc, t, r, col, seed):
    """One burst over the bay: sparks with tails in one mesh that opens, droops and fades (keyframed)."""
    rnd = random.Random(seed); bm = bmesh.new()
    for i in range(110):
        v = Vector((rnd.gauss(0, 1), rnd.gauss(0, 1), rnd.gauss(0, 1))).normalized()
        q = v.to_track_quat("Z", "Y"); k = rnd.uniform(0.82, 1.0)
        for a, ln, w in ((k, 0.05, 0.014), (k * 0.84, 0.22, 0.006)):
            M = Matrix.LocRotScale(v * a, q, Vector((w, w, ln)))
            bmesh.ops.create_icosphere(bm, subdivisions=1, radius=1.0, matrix=M)
    me = bpy.data.meshes.new("burst"); bm.to_mesh(me); bm.free()
    m = kit.glow(col, 14).copy(); m.name = f"glow_burst{seed}"; me.materials.append(m); kit.no_light_sampling(m)
    o = bpy.data.objects.new("burst", me); bpy.context.scene.collection.objects.link(o)
    f0 = F(t); kit.show_between(o, f0, f0 + 48)
    e = next(n for n in m.node_tree.nodes if n.type == "EMISSION").inputs["Strength"]
    for k in range(0, 49, 4):
        u = k / 48; s = r * (1 - (1 - u) ** 3.2) + 0.2
        kit.key(o, "scale", f0 + k, (s, s, s)); kit.key(o, "location", f0 + k, Vector(loc) - Vector((0, 0, 3.0 * u * u)))
        kit.key(e, "default_value", f0 + k, 16 * (1 - u) ** 1.6)


def promenade_set():
    pave = L.surface("herringbone_pavement", 2.4, tint="6C6A72", keep=0.45, wet=0.75, relief=1.1)
    stone, iron = L.surface("large_sandstone_blocks", 2.2, tint="8A8078", keep=0.4), kit.mat("23262C", 0.35, 0.8)
    kit.cube((0, -2.4, -0.5), (44, 14.2, 1.0), pave)
    B.box((0, 4.5, 0.32), (44, 0.5, 0.66), stone); B.box((0, 4.5, 0.70), (44, 0.62, 0.1), stone, bev=0.02)
    for k in range(75):                                                      # railing
        B.cyl((-11 + k * 0.3, 4.5, 1.0), 0.014, 0.55, iron, 8)
    for z in (0.95, 1.28):
        B.box((0, 4.5, z), (23, 0.05, 0.045), iron)
    B.box((0, 4.2, 0.03), (40, 0.05, 0.05), kit.glow("neon_cyan", 5))           # a light line at the foot of the wall
    lamps = (-6.6, -3.3, 3.5, 6.8)
    for x in lamps:                                                          # old iron lamps, three globes each
        B.cyl((x, 3.75, 0.25), 0.16, 0.5, iron, 16, r2=0.09); B.cyl((x, 3.75, 1.9), 0.05, 3.4, iron, 12)
        B.box((x, 3.75, 3.35), (0.95, 0.04, 0.05), iron)
        for dx, dz in ((-0.47, 3.52), (0.47, 3.52), (0, 3.85)):
            B.ball((x + dx, 3.75, dz), 0.15, kit.glow("FFD9A0", 14), 2); B.cyl((x + dx, 3.75, dz - 0.16), 0.07, 0.06, iron, 12)
    for x in (-3.3, 3.5):
        kit.area("lamp", (x, 3.5, 3.5), (x * 0.8, 1.6, 0), 260, "FFC98A", 0.6)
    B.flush("promenade")
    dress.overhead(-6.6, -3.3, 3.75, 3.5, "bulbs", sag=0.35, seed=4); dress.overhead(-3.3, 3.5, 3.75, 3.5, "bulbs", n=22, sag=0.55, seed=5)
    dress.overhead(3.5, 6.8, 3.75, 3.5, "bulbs", sag=0.35, seed=6); dress.flush("bulbs")
    for mid, x, y, rz, s in (("painted_wooden_bench", -3.9, 2.9, 0.0, 1.05), ("painted_wooden_bench", 4.3, 2.8, 0.0, 1.05), ("planter_box_02", -5.2, 3.6, 0, 1.0),
                             ("planter_box_02", 5.6, 3.6, 0, 1.0), ("planter_box_01", 0.2, 3.95, 0, 1.0), ("CoffeeCart_01", -5.3, 1.0, 0.7, 1.0),
                             ("metal_stool_01", -4.1, 0.4, 0.3, 0.8), ("wooden_stool_01", -4.0, -0.5, 0.2, 1.0), ("potted_plant_01", 5.0, 1.0, 0.4, 1.1),
                             ("potted_plant_02", 4.4, 0.3, 0.9, 1.2), ("Lantern_01", 3.2, 1.5, 0.3, 1.2), ("Lantern_01", -3.1, 1.5, 0.3, 1.2)):
        L.prop(mid, (x, y, 0), rz, s)
    for x in (-3.1, 3.2):
        B.ball((x, 1.5, 0.17), 0.05, kit.glow("FFB454", 25), 2)
    L.dry_leaves((-8, 8, -5, 4.2), 200, seed=9, z=0.012)
    # ---- the bay, the wheel, the far shore
    water((700, 420), (0, 214.5, -1.6))
    giant_wheel(17.0, 92, 21.5, 17.5)
    for k in range(34):
        x = -150 + k * 9 + random.uniform(-2, 2); cen = max(0.0, 1 - abs(x + 20) / 110)
        tower(x, random.uniform(165, 200), random.uniform(8, 12), 10, random.uniform(12, 26) + 34 * cen * random.uniform(0.3, 1.0), -1)
    for k in range(22):
        tower(-160 + k * 15 + random.uniform(-3, 3), 235, 13, 10, random.uniform(28, 66), -1)
    for k in range(70):                                                      # shore lamps and small boats
        B.ball((-150 + k * 4.4, 158, 0.6), 0.35, kit.glow(random.choice(["FFD08A", "FFB454", "FFE3B5", "neon_cyan"]), 10), 1)
    for x, y in ((-9, 34), (-16, 58), (5, 46), (-2, 78)):
        B.box((x, y, -1.3), (3.4, 1.1, 0.6), L.surface("weathered_brown_planks", 1.5, tint="4A4038"), bev=0.1); B.box((x + 0.3, y, -0.6), (1.2, 0.8, 0.9), kit.mat("D8D2C4", 0.6))
        B.ball((x, y, 1.0), 0.13, kit.glow("FFD08A", 22), 2); B.cyl((x, y, 0.1), 0.03, 1.8, iron, 6)
    B.flush("bay")
    kit.night_sky(top="0A1138", mid="3A2E6C", horizon="B2566E", strength=0.85, light=0.42)
    bpy.context.scene.world["rxt_fog_weight"] = 2.1                          # sea haze: the far shore melts into the dawn behind the type
    for x, y, rz in ((-3.5, -1.3, 0.35), (3.05, -1.5, -0.4)):                  # near the lens: planters and lanterns at the edges
        L.prop("planter_box_01", (x, y, 0), rz, 1.0); L.prop("Lantern_01", (x * 0.86, y - 0.45, 0), 0.4, 1.3)
        B.ball((x * 0.86, y - 0.45, 0.18), 0.05, kit.glow("FFB454", 25), 2)
    B.flush("near")
    # right by the lens for the two framings of the wait only: leaves on the left edge, a lit lantern on a stool on the right
    near = [L.prop("potted_plant_01", (-1.02, -2.9, 0), 0.8, h=1.3), L.prop("wooden_stool_01", (0.9, -3.1, 0), 0.3, 1.0),
            L.prop("Lantern_01", (0.9, -3.1, L.size("wooden_stool_01")[2]), 0.3, 1.2),
            kit.ball((0.9, -3.1, L.size("wooden_stool_01")[2] + 0.17), 0.05, kit.glow("FFB454", 25), 12)]
    for o in near:
        kit.show_between(o, F(T_BAY) - 12, F(T_GUESS))
    # the low camera of the freeze: a short planter and a lit lantern in the bottom corners, under the two friends
    low = [L.prop("potted_plant_01", (-0.92, -2.35, 0), 2.1, h=0.5), L.prop("Lantern_01", (0.86, -2.45, 0), 0.5, 1.7),
           kit.ball((0.86, -2.45, 0.24), 0.06, kit.glow("FFB454", 25), 12)]
    for o in low:
        kit.show_between(o, F(T_GUESS), F(T_KAB))
    kit.area("key", (-4.2, -6.0, 5.0), (0, 0, 0.9), 1000, "FFE2B8", 2.6)
    kit.area("rim_pink", (5.2, 3.6, 3.6), (0.4, 0.2, 1.0), 900, "FF6FA0", 1.8)
    kit.area("rim_cyan", (-5.2, 3.6, 3.4), (-0.6, 0.2, 1.2), 850, "7CC4FF", 1.8)
    kit.area("fill", (1.5, -8.0, 1.8), (0, 0, 1.0), 170, "D8E2FF", 5.0)
    kit.area("stack_edge", (-0.6, -2.6, 5.6), (ISX, SY, 1.8), 330, "FFF1DD", 1.2)
    fireworks((-16, 95, 30), T_REV + 0.02, 15, "FFC46B", 1); fireworks((-3, 110, 42), T_REV + 0.5, 17, "FF5DA8", 2)
    fireworks((-26, 110, 38), T_REV + 1.05, 16, "4FD8FF", 3); fireworks((-10, 100, 34), T_REV + 1.75, 15, "FFE3B5", 4)


# when each of Isha's birthdays (26 to 60) passes on the counter: quick at first, slower at the top
AGES = list(range(26, 61))


def age_frame(a):
    u = (a - 26) / 34
    return F(T_CLIMB + 0.1) + round((F(T_REV) - F(T_CLIMB + 0.1)) * (0.62 * u + 0.38 * u ** 7))


with D.place("promenade", exposure=0.15):
    if want("promenade"):
        promenade_set()
    p_i = isha(loc=(IPX, 0, 0), rz=0.12)
    p_k = kabir(loc=(KPX, 0.05, 0), rz=-0.12)
    p_i.mood("happy", 1); p_i.mood("smug", F(13.4)); p_i.mood("determined", F(16.6)); p_i.mood("shocked", F(18.2)); p_i.mood("grin", F(19.1))
    p_k.mood("smug", 1); p_k.mood("grin", F(14.9)); p_k.mood("worried", F(17.4)); p_k.mood("shocked", F(18.6))
    p_i.pose(1, F(T_REV), bob=1); p_i.pose(F(T_REV), FRAMES, bob=1.4, cheer=1)
    p_k.pose(1, F(14.9), bob=1); p_k.pose(F(14.9), F(16.5), bob=1.3, cheer=0.9); p_k.pose(F(16.5), FRAMES, bob=0.6)
    p_i.hop(F(T_REV) + 1, 0.5)
    p_i.finish(FRAMES); p_k.finish(FRAMES)
    # one coin = about Rs 4 lakh: coin i lands when the counter passes i coins' worth
    stack(KSX, SY, CR, [F(T_KAB) + 3 + round(k * 1.5) for k in range(N_KABIR)])
    lands = []
    for i in range(N_ISHA):
        need = (i + 0.5) * COIN_VALUE
        a = next((a for a in AGES if calc.isha[a] >= need), 60)
        lo, hi = calc.isha.get(a - 1, 0), calc.isha[a]
        f1 = age_frame(a); f0 = age_frame(a - 1) if a > 26 else F(T_CLIMB)
        lands.append(max(F(T_CLIMB) + 2, round(f0 + (f1 - f0) * (need - lo) / max(1, hi - lo))))
    stack(ISX, SY, CR, lands)
    kit.confetti((-1.2, 0.2, 2.6), F(T_REV) + 2, n=90, spread=2.6, life=66)
    kit.shockwave((ISX, SY, 0.04), F(T_REV), r=1.9)


# ================================================================ THE FILM
TWO = dict(height=2.25)                    # a framing wide enough for both friends
D.shot(0.0, T_CAB, "street", s_i, size="full", angle="low", move="dolly_in", open="snap", frame="left", yaw=-12, note="hook: two friends, the cab, the metro line overhead", **TWO)
D.shot(T_CAB, T_ISHA, "street", s_k, size="medium", angle="eye", move="arc_left", frame="left", yaw=2, note="Kabir points at the cab")
D.shot(T_ISHA, T_METRO, "street", s_i, size="medium", angle="low", move="dolly_in", frame="right", yaw=8, note="Isha picks the metro stairs")
D.shot(T_METRO, T_FLY, "metro", m_i, size="full", angle="low", move="dolly_in+arc_right", frame="center", yaw=15, height=1.75, into="push", note="her cab money lands as coins, year by year")
D.shot(T_FLY, T_SWAP, "flyover", f_k, size="full", angle="low", move="dolly_in", frame="center", yaw=-20, into="blend", height=1.75, screen_y=0.6, note="Kabir up through the cab roof, stuck in the jam: later")
D.shot(T_SWAP, T_PLAT, "flyover", f_i, size="medium", angle="eye", move="arc_right", frame="center", yaw=14, note="ten years on: Isha is the one in the cab")
D.shot(T_PLAT, T_BAY, "metro", m_k, size="full", angle="high", move="crane_down", frame="center", yaw=6, height=1.75, into="whip_right", note="re-hook: Kabir on her platform, his pile passes hers")
D.shot(T_BAY, T_GUESS, "promenade", (0.05, 0, 0), size="wide", angle="eye", move="crane_down", frame="center", height=1.3, yaw=0, note="60: the bay before dawn, both wait for their stacks")
D.shot(T_GUESS, T_KAB, "promenade", (0.05, 0, 0), size="full", angle="eye", move="dolly_in", frame="center", yaw=-6, height=1.95, note="the freeze: comment your guess")
D.shot(T_KAB, T_CLIMB, "promenade", p_k, size="full", angle="low", move="arc_left", frame="left", yaw=4, height=1.65, note="Kabir's stack drops in, he is sure he won")
D.shot(T_CLIMB, T_REV, "promenade", (ISX + 0.55, SY, 0), size="wide", angle="low", move="pedestal_up", frame="center", height=1.12, yaw=-6, screen_y=0.7, note="Isha's stack climbs with the counter")
D.shot(T_REV, T_PULL, "promenade", p_i, size="medium", angle="worm", move="static", frame="right", yaw=-10, height=1.75, into="smash", note="the reveal: the tower over her")
D.shot(T_PULL, T_END, "promenade", (0.05, 0.1, 0), size="wide", angle="eye", move="dolly_out", frame="center", height=1.26, yaw=4, screen_y=0.7, note="both stacks side by side, fireworks over the bay")
D.shot(T_END, 24.0, "street", s_i, size="full", angle="low", move="dolly_in", frame="left", yaw=-12, note="loop: back to the night they chose", **TWO)
D.finish()
bpy.data.materials["film_coin_gold"]["rxt_up"] = 1                          # the burst's coins stay polished too

# ================================================================ TEXT
ov = Overlay(S)
MINT, CORAL = "mint", "coral"


def land(root, start):
    """A slam for the full-width rupee numbers: it lands big but never leaves the frame."""
    fit = root.scale[0]
    for f, k in [(start, 1.12), (start + 3, 0.95), (start + 6, 1.03), (start + 8, 1.0)]:
        kit.key(root, "scale", f, (fit * k,) * 3)


ov.text("Who’s richer", "line", 1, F(1.95), y=0.15)
ov.text("at 60?", "line", F(0.6), F(1.95), y=0.232, hi="60?", pop="slam")
ov.text("Isha and Kabir, both 25", "label", F(1.1), F(4.3), y=0.318, maxw=0.8)
ov.text("Kabir: “Cab?”", "line", F(1.95), F(4.3), y=0.15, hi="“Cab?”", pop="slam")
ov.text("Isha: “Metro!”", "line", F(3.3), F(4.95), y=0.232, hi="“Metro!”", pop="slam")
ov.text("₹3,000", "hero", F(5.0), F(6.85), y=0.19, hi="₹3,000", pop="slam")
ov.text("a month saved on cabs", "label", F(5.3), F(6.85), y=0.285)
ov.text("Kabir: “I’ll","line", F(6.95), F(8.55), y=0.15)
ov.text("start later.”", "line", F(7.25), F(8.55), y=0.232, hi="later.”", pop="slam")
ov.text("At 35, they swap.", "line", F(8.65), F(11.85), y=0.15, hi="35,")
ov.text("Isha stops: ₹3,60,000 put in", "label", F(9.4), F(11.85), y=0.232, color=MINT)
ov.text("Kabir, till 60: ₹9,00,000 put in", "label", F(10.4), F(11.85), y=0.292, color=CORAL)
ov.text("Both at an assumed", "line", F(11.95), F(13.4), y=0.15)
ov.text("12% a year", "line", F(12.2), F(13.4), y=0.232, hi="12%", pop="slam")
ov.text("Comment", "line", F(13.45), F(14.85), y=0.15)
ov.text("your guess", "line", F(13.6), F(14.85), y=0.232, hi="guess", pop="slam")
ov.text("A: Isha", "label", F(13.85), F(14.85), y=0.318, x=-0.23, maxw=0.4, color=MINT)
ov.text("B: Kabir", "label", F(14.0), F(14.85), y=0.318, x=0.23, maxw=0.4, color=CORAL)
ov.text("Illustration at an assumed 12% yearly return.", "small", F(11.95), F(T_END), y=0.385)
ov.text("Real returns vary and aren't guaranteed.", "small", F(11.95), F(T_END), y=0.417)
ov.text("₹3,000 a month, compounded monthly.", "small", F(11.95), F(T_KAB), y=0.449)
ov.text("Kabir at 60", "label", F(14.9), F(16.6), y=0.148, color=CORAL)
land(ov.text("₹56,36,540", "hero", F(15.0), F(16.6), y=0.228, hi="₹56,36,540", pop=False), F(15.0))
ov.text("And Isha?", "label", F(16.65), age_frame(39), y=0.148, color=MINT)
# the live counter: the value of Isha's stack at each birthday (calc.py)
CY, A = dict(y=0.228, pop=False), age_frame
ov.text("₹38,048", "hero", A(26), A(27), **CY)
ov.text("₹80,920", "hero", A(27), A(28), **CY)
ov.text("₹1,29,231", "hero", A(28), A(29), **CY)
ov.text("₹1,83,668", "hero", A(29), A(30), **CY)
ov.text("₹2,45,009", "hero", A(30), A(31), **CY)
ov.text("₹3,14,130", "hero", A(31), A(32), **CY)
ov.text("₹3,92,017", "hero", A(32), A(33), **CY)
ov.text("₹4,79,782", "hero", A(33), A(34), **CY)
ov.text("₹5,78,678", "hero", A(34), A(35), **CY)
ov.text("₹6,90,116", "hero", A(35), A(36), **CY)
ov.text("₹7,77,640", "hero", A(36), A(37), **CY)
ov.text("₹8,76,264", "hero", A(37), A(38), **CY)
ov.text("₹9,87,397", "hero", A(38), A(39), **CY)
ov.text("₹11,12,623", "hero", A(39), A(40), **CY)
ov.text("₹12,53,732", "hero", A(40), A(41), **CY)
ov.text("₹14,12,736", "hero", A(41), A(42), **CY)
ov.text("₹15,91,906", "hero", A(42), A(43), **CY)
ov.text("₹17,93,800", "hero", A(43), A(44), **CY)
ov.text("₹20,21,299", "hero", A(44), A(45), **CY)
ov.text("₹22,77,650", "hero", A(45), A(46), **CY)
ov.text("₹25,66,513", "hero", A(46), A(47), **CY)
ov.text("₹28,92,011", "hero", A(47), A(48), **CY)
ov.text("₹32,58,791", "hero", A(48), A(49), **CY)
ov.text("₹36,72,087", "hero", A(49), A(50), **CY)
ov.text("₹41,37,799", "hero", A(50), A(51), **CY)
ov.text("₹46,62,576", "hero", A(51), A(52), **CY)
ov.text("₹52,53,907", "hero", A(52), A(53), **CY)
ov.text("₹59,20,234", "hero", A(53), A(54), **CY)
ov.text("₹66,71,068", "hero", A(54), A(55), **CY)
ov.text("₹75,17,126", "hero", A(55), A(56), **CY)
ov.text("₹84,70,486", "hero", A(56), A(57), **CY)
ov.text("₹95,44,756", "hero", A(57), A(58), **CY)
ov.text("₹1,07,55,270", "hero", A(58), A(59), **CY)
ov.text("₹1,21,19,307", "hero", A(59), A(60), **CY)
shown = [b for _o, _s, _e, r, b in ov.items if r == "hero"][-34:]
assert shown == [calc.inr(calc.isha[a]) for a in range(26, 60)]        # the literals match the maths
assert all(A(a) < A(a + 1) for a in range(26, 60)), [A(a) for a in range(26, 61)]
ov.text("Age 39: ₹10 lakh!", "label", A(39), A(58), y=0.148, hi="₹10 lakh!", pop="slam")
ov.text("Age 58: ₹1 crore!", "label", A(58), A(60), y=0.148, hi="₹1 crore!", pop="slam")
ov.text("Isha at 60", "label", F(T_REV), F(T_END), y=0.148, color=MINT)
land(ov.text("₹1,36,56,339", "hero", F(T_REV), F(T_END), y=0.228, pop=False), F(T_REV))      # white: it stands over a gold tower
ov.text("She started 10 years early.", "label", F(20.35), F(T_END), y=0.318, hi="10 years early.")
ov.text("Did you guess", "line", F(T_END) + 2, None, y=0.15)
ov.text("A or B?", "line", F(T_END) + 6, None, y=0.232, hi="A or B?", pop="slam")
ov.text("Follow RXT", "line", F(22.0), None, y=0.335, hi="RXT", pop="slam")
ov.text("for better financial health", "label", F(22.3), None, y=0.405)

render.run(S, ov, render.cli())
