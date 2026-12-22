"""RXT Reel (Plot twist, Cinematic Real): "No thief will ever find this."
Buddy hides his ₹20,000 emergency savings in a broken suitcase. No thief finds it: Mom sells it as scrap for ₹80.

Four places: a junk store under the stairs at night, an old-town lane in morning sun (the scrap cart passes him:
the clue), the back courtyard at blue dusk, a scrapyard in low golden sun.
    python reels_blender.py run <folder> -- --check 1,60,100 --out stills
Preview only:  --only store,yard  builds just those places (the others are empty stand-ins);  --fast  half size.
"""
import os, sys, math, random
SKILL = os.environ.get("STYLE_SKILL", os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, SKILL)
import bpy
from mathutils import Vector
import kit, photo, real, render, film
import setlib as L
from buddy import Buddy, BODY_Z
from typography import Overlay, inr

ONLY = None
if "--only" in sys.argv:
    k = sys.argv.index("--only"); ONLY = sys.argv[k + 1].split(","); del sys.argv[k:k + 2]
FAST = "--fast" in sys.argv
if FAST:
    sys.argv.remove("--fast")

DUR = 24.0
FRAMES = round(DUR * 30)
F = film.Director.frame

# ---- the money (computed, never typed by hand)
SAVINGS, COIN_VALUE, SCRAP_PRICE = 20000, 1000, 80
N_COINS = SAVINGS // COIN_VALUE                       # 20 gold coins in the suitcase
assert inr(SAVINGS) == "₹20,000" and inr(SCRAP_PRICE) == "₹80" and N_COINS * COIN_VALUE == SAVINGS

kit.reset(seed=2212)
S = render.setup(frames=FRAMES)
photo.look(warmth=0.12)
if FAST:
    S.render.resolution_percentage = 50
D = film.Director(S, FRAMES)
T = dict(insert=2.35, shut=4.4, lane=6.5, lane2=8.0, gone=9.5, shock=10.85, court=12.15, mom=13.4, react=15.0, yard=16.8, yard2=18.55, loop=21.4)
SC = 0.62                                             # every buddy's size


# =============================================================== characters (one function each, the same everywhere)
def hero(loc, rz=0.0, seed=14):
    """seed sets when he blinks: 14 keeps his eyes open through the hook, 4 through the talk with Mom."""
    return Buddy(scale=SC, seed=seed, loc=loc, rz=rz)


def _on_body(b, o):
    o.parent = b.root
    return o


def mom(loc, rz=0.0):
    """Mom: a silver coin with a bindi, round spectacles, a bun with a jasmine string, and bangles."""
    b = Buddy(scale=SC, seed=8, loc=loc, rz=rz, metal="silver")
    # what the scrap man paid her: a coin with a brass ring and a steel middle (no numbers, no artwork)
    disc = kit.cyl((0.10, -0.16, -0.74), 0.25, 0.05, kit.mat("D9A441", 0.35, 0.5, coat=.3), 40, (math.pi / 2, 0, 0), bev=.012, smooth=True); disc.parent = b.arms[1]
    mid = kit.cyl((0.10, -0.19, -0.74), 0.15, 0.02, kit.mat("C4C6C4", 0.35, 0.5, coat=.3), 32, (math.pi / 2, 0, 0), bev=.006, smooth=True); mid.parent = b.arms[1]
    _on_body(b, kit.cyl((0, -0.186, 0.47), 0.05, 0.016, kit.mat("A3122A", 0.5), 20, (math.pi / 2, 0, 0), smooth=True))
    wire = kit.mat("3A2C22", 0.35, 0.8)
    for x in (-0.25, 0.25):
        bpy.ops.mesh.primitive_torus_add(major_radius=0.215, minor_radius=0.014, major_segments=40, minor_segments=8,
                                         location=(x, -0.235, 0.12), rotation=(math.pi / 2, 0, 0))
        o = bpy.context.object; o.data.materials.append(wire); o.data.shade_smooth(); _on_body(b, o)
    _on_body(b, kit.cube((0, -0.24, 0.15), (0.09, 0.02, 0.02), wire))
    hair = kit.mat("2A2624", 0.55, coat=0.2)
    _on_body(b, kit.ball((0, 0.05, 1.17), (0.27, 0.24, 0.23), hair))
    for k in range(15):
        a = math.tau * k / 15
        _on_body(b, kit.ball((0.25 * math.cos(a), 0.05 + 0.22 * math.sin(a), 1.07 + 0.02 * (k % 2)), 0.05, kit.mat("F4F0E2", 0.85), 10))
    for arm in b.arms:
        for k, c in enumerate(("9C1F2E", "2F6B4A", "9C1F2E")):
            bpy.ops.mesh.primitive_torus_add(major_radius=0.085, minor_radius=0.014, major_segments=24, minor_segments=6, location=(0, 0, -0.42 - 0.034 * k))
            o = bpy.context.object; o.data.materials.append(kit.mat(c, 0.2, coat=0.6)); o.data.shade_smooth(); o.parent = arm
    return b


def scrap_man(loc, rz=0.0):
    return Buddy(scale=SC, seed=5, loc=loc, rz=rz, metal="silver", hat="beanie")


# =============================================================== hand-made props the library lacks
def prints(n=5):
    return [photo.plain(c, 0.92) for c in ("CFC8B4", "BDB59E", "D6D0BF", "C4BBA2", "B3AA94")[:n]]


def newspapers(loc, h=0.45, rz=0.0, seed=1, parent=None):
    """A bundle of old newspapers tied with string: folded sheets, none of them straight, grey columns (no readable text)."""
    rng = random.Random(seed); B = L._Boxes(); ms = prints(); z = 0.0
    while z < h:
        t = rng.uniform(0.008, 0.02)
        B.box((rng.gauss(0, 0.006), rng.gauss(0, 0.006), z + t / 2), (0.29 + rng.uniform(-.012, .012), 0.38 + rng.uniform(-.014, .014), t - 0.0015), rng.choice(ms), rng.gauss(0, 0.035))
        z += t
    ink = photo.plain("6B675F", 0.95)
    for c in range(3):
        for r in range(17):
            if rng.random() < 0.88:
                B.box((-0.09 + c * 0.09, -0.155 + r * 0.0175, z + 0.0006), (0.078 * rng.uniform(.75, 1), 0.007, 0.0008), ink)
    B.box((0.045, 0.1, z + 0.001), (0.165, 0.09, 0.001), photo.plain("8C877C", 0.95))
    st = photo.plain("8A6B42", 0.9)
    for q in (-1, 1):
        B.box((q * 0.153, 0.02, h / 2), (0.006, 0.008, h + 0.01), st); B.box((0.03, q * 0.2, h / 2), (0.008, 0.006, h + 0.01), st)
    B.box((0, 0.02, z + 0.004), (0.31, 0.008, 0.005), st); B.box((0.03, 0, z + 0.004), (0.008, 0.405, 0.005), st)
    before = set(bpy.data.objects); B.flush("newspapers")
    root = kit.empty(loc, "newspapers"); root.rotation_euler.z = rz
    for o in set(bpy.data.objects) - before - {root}:
        o.parent = root
    if parent:
        root.parent = parent
    return root


def leather(col="A56A3E"):
    return L.surface("brown_leather", 0.55, tint=col, keep=0.45, dirt=0.25, coords="object", name="case_" + col)


def shut_case(loc, rz=0.0, rot=None):
    return L.prop("vintage_suitcase", loc, rz, 1.0, rot=rot, tint="FFC48C")


def open_case(loc, rz=0.0):
    """The same suitcase lying open: a leather tray with a cloth lining, a lid on a hinge, worn corners, a broken latch."""
    root = kit.empty(loc, "open_case"); root.rotation_euler.z = rz
    lt, trim, line = leather(), leather("3E2415"), L.surface("floral_jacquard", 0.35, tint="8C7A58", keep=0.35, coords="object", name="case_lining")
    brass = photo.steel("9A7A45", 0.35); W, Dp, H, t = 0.70, 0.50, 0.12, 0.014

    def tray(par, flip=1):
        def box(p, s, m, bev=0.004):
            o = kit.cube((p[0], p[1], p[2] * flip), s, m, bev); o.parent = par; return o
        box((0, 0, t / 2), (W, Dp, t), lt); box((0, 0, t + 0.003), (W - 0.03, Dp - 0.03, 0.006), line)
        for s in (-1, 1):
            box((s * (W / 2 - t / 2), 0, H / 2), (t, Dp, H), lt); box((s * (W / 2 - t - .003), 0, H / 2), (0.006, Dp - 0.03, H - .012), line)
            box((0, s * (Dp / 2 - t / 2), H / 2), (W, t, H), lt); box((0, s * (Dp / 2 - t - .003), H / 2), (W - .03, 0.006, H - .012), line)
            box((s * (W / 2 - .004), 0, H - .008), (0.02, Dp + .008, .018), trim); box((0, s * (Dp / 2 - .004), H - .008), (W + .008, .02, .018), trim)
            for q in (-1, 1):
                box((s * (W / 2 - .025), q * (Dp / 2 - .025), H / 2), (.062, .062, H - .02), trim, 0.012)
    tray(root)
    lid = kit.empty((0, Dp / 2, H + 0.004), "lid"); lid.parent = root
    inner = kit.empty((0, -Dp / 2, H), "lid_in"); inner.parent = lid; tray(inner, -1)
    for s in (-0.2, 0.2):                              # latches: one of them hangs loose
        o = kit.cube((s, -Dp / 2 - .006, H - .03), (.05, .01, .045), brass, .003); o.parent = root
        if s > 0:
            o.rotation_euler = (0, 0.5, 0)
    hd = kit.tube([(-.09, -Dp / 2 - .008, .06), (-.07, -Dp / 2 - .045, .06), (.07, -Dp / 2 - .045, .06), (.09, -Dp / 2 - .008, .06)], .011, trim, "handle"); hd.parent = root
    rng = random.Random(4); coins = []
    cloth = photo.cloth("heap", (0, 0, .016), "rough_linen", "7C2F2A", s=0.42); cloth.scale = (0.42, 0.36, 0.13); cloth.parent = root
    piles = [(-.19, -.07, 5), (-.04, .06, 6), (.12, -.05, 4), (-.03, -.15, 3), (.24, .08, 2)]
    assert sum(p[2] for p in piles) == N_COINS
    for x, y, n in piles:
        for k in range(n):
            o = kit.coin((x + rng.gauss(0, .006), y + rng.gauss(0, .006), .052 + k * .0165), 0.072, rot=(rng.gauss(0, .06), rng.gauss(0, .06), rng.uniform(0, 6)))
            for q in (o, *o.children):                  # warm struck gold, the same as Buddy
                for sl in q.material_slots:
                    sl.material = kit.mat("FFBE35", 0.34, 0.4, coat=.3)
            coins.append(o); o.parent = root
    return root, lid


def hide(o, a, b):
    """o (and what hangs on it) shows only from second a up to second b."""
    kit.show_between(o, F(a), F(b))


def scrap_cart(loc, rz=0.0, seed=1):
    """A wooden hand cart on four spoked wheels, loaded with a day's scrap. Returns (pivot, wheels)."""
    root = kit.empty((0, 0, 0), "cart"); before = set(bpy.data.objects); B = L._Boxes(); rng = random.Random(seed)
    wd, iron = L.surface("weathered_brown_planks", 1.2, tint="7A5C40", keep=0.6, coords="object", name="cart_wood"), photo.plain("3B302A", 0.6, 0.7)
    for k in range(7):
        B.box((-0.42 + k * 0.14, 0, 0.72 + rng.uniform(-.004, .004)), (0.13, 1.7 + rng.uniform(-.05, .05), 0.028), wd)
    for x in (-0.36, 0.36):
        B.box((x, 0, 0.66), (0.07, 1.6, 0.09), wd)
    for y in (-0.55, 0.55):
        B.box((0, y, 0.6), (0.86, 0.07, 0.07), wd); B.box((0, y, 0.335), (0.98, 0.035, 0.035), iron)
        for x in (-0.36, 0.36):
            B.box((x, y, 0.46), (0.04, 0.05, 0.26), iron)
    for x in (-0.3, 0.3):                              # the push bar at the back end
        B.box((x, -1.0, 0.86), (0.04, 0.4, 0.04), wd)
    B.box((0, -1.18, 0.87), (0.76, 0.045, 0.045), wd)
    B.flush("cart"); wheels = []
    for x in (-0.51, 0.51):
        for y in (-0.55, 0.55):
            w = kit.empty((x, y, 0.335), "wheel"); w.parent = root; wheels.append(w)
            bpy.ops.mesh.primitive_torus_add(major_radius=0.31, minor_radius=0.022, major_segments=44, minor_segments=8, rotation=(0, math.pi / 2, 0))
            o = bpy.context.object; o.data.materials.append(photo.plain("1D1B1A", 0.8)); o.data.shade_smooth(); o.parent = w
            h = kit.cyl((0, 0, 0), 0.035, 0.09, iron, 14, (0, math.pi / 2, 0)); h.parent = w
            for k in range(12):
                a = math.tau * k / 12; s = kit.cyl((0, 0.15 * math.cos(a), 0.15 * math.sin(a)), 0.004, 0.3, iron, 6, (math.pi / 2 - a, 0, 0)); s.rotation_euler = (a - math.pi / 2, 0, 0); s.parent = w
    z = 0.736                                           # the load
    for x, y, hh, r in ((-0.24, -0.45, .34, .1), (0.12, -0.5, .26, -.15), (-0.2, 0.02, .22, .3)):
        newspapers((x, y, z), hh, r, seed + int(hh * 100), parent=root)
    L.prop("old_tyre", (0.22, 0.12, z), 0.4, 0.9); L.prop("Television_01", (-0.12, 0.52, z), 2.7, 0.8); L.prop("metal_jerrycan", (0.3, 0.55, z), 0.5, 0.8)
    L.prop("oil_tin", (0.33, -0.2, z), 1.0); L.prop("plastic_broom", (0.05, -0.1, z + .28), rot=(1.35, 0.2, 0.3), s=0.9); L.prop("metal_stool_02", (0.18, 0.1, z + .55), rot=(2.7, .2, .4), s=.8)
    for o in list(set(bpy.data.objects) - before - {root}):
        if o.parent is None:
            o.parent = root
    root.location = loc; root.rotation_euler.z = rz
    return root, wheels


# =============================================================== PLACE 1: the junk store under the stairs (night)
def build_store():
    W, DP, H, BK = 2.9, 2.55, 2.65, 3.1
    photo.room(W, DP, H, back=BK, wall=("worn_plaster_wall", "BFA98C"), dado=("red_plaster_weathered", "7A3B30"), dado_h=0.95,
               floor=("concrete_floor_worn_001", "8A7D6C"), ceiling="B8AA92", windows=((-1, 0.2, 1.9, 0.9, 0.75), (0, 1.0, 2.2, 0.6, 0.5)), bars="grille", polish=-0.2)
    photo.light("night_lamps", sky=1.2)               # moonlight: the cool half of the picture
    photo.air((0, -0.2, 1.3), (2.8, 5.5, 2.6), 0.03, motes=350)
    B = L._Boxes(); st = L.surface("concrete_wall_008", 1.6, tint="A08F78", keep=0.5, dirt=0.4); wood = L.surface("dark_wood", 1.1)
    for k in range(10):                                 # the staircase overhead, seen from below
        z = 2.50 - 0.145 * k; x = -1.30 + 0.29 * k
        B.box((x, 2.02, z + 0.09), (0.292, 1.06, 0.19), st); B.box((x - 0.01, 1.485, z + 0.17), (0.30, 0.03, 0.035), wood)
    sg = kit.cube((0.02, 1.468, 1.93), (3.3, 0.05, 0.25), wood); sg.rotation_euler.y = math.atan2(.145, .29)      # the stringer that carries the steps
    B.box((-0.92, 2.33, 1.16), (0.9, 0.36, 0.03), wood)              # a plank shelf on brackets
    for x in (-1.25, -0.6):
        B.box((x, 2.36, 1.06), (0.03, 0.3, 0.03), photo.plain("2E2925", .6, .6)); B.box((x, 2.5, 0.99), (0.03, 0.03, 0.2), photo.plain("2E2925", .6, .6))
    B.flush("store")
    for mid, x, h, r, z in (("brass_pot_01", -1.18, .26, .4, 1.175), ("oil_tin", -.95, None, .3, 1.175), ("vintage_electric_kettle", -.72, None, 2.6, 1.175)):
        L.prop(mid, (x, 2.32, z), r, h=h)
    c1 = L.prop("cardboard_box_01", (-1.08, 2.12, 0), .15, 1.25); c2 = L.prop("cardboard_box_01", (-1.05, 2.14, L.top(c1)), -.2, 1.1); L.prop("boombox", (-1.02, 2.1, L.top(c2)), .25, .8)
    newspapers((-0.55, 2.15, 0), .62, .12, 31); newspapers((-0.52, 1.72, 0), .30, -.25, 32)
    cr = L.prop("side_table_01", (1.08, 2.05, 0), .1, .8); L.prop("Television_01", (1.05, 2.02, L.top(cr)), -.35, .95)
    L.prop("painted_wooden_chair_01", (0.42, 2.18, 0), rot=(-.16, .1, .5)); L.prop("old_tyre", (1.27, 1.28, 0.02), rot=(0, -.16, 1.45), s=1.02)
    L.prop("wooden_ladder", (-1.28, 1.05, 0), rot=(0, .12, 1.45), s=1.05); L.prop("plastic_broom", (.02, 2.4, 0), rot=(-.1, .06, .2))
    L.prop("metal_jerrycan", (-1.2, .42, 0), .9); L.prop("can_rusted", (-.93, .55, 0), .3); L.prop("wooden_bucket_01", (1.2, .1, 0), .7, .8)
    L.prop("plastic_bottle_gallon", (-1.25, .05, 0), 1.0)
    n1 = newspapers((1.12, 1.0 - .32, 0), .001 + .24, .5, 33)
    b1 = L.prop("cardboard_box_01", (1.18, -1.35, 0), .35, 1.2); b2 = L.prop("cardboard_box_01", (1.2, -1.32, L.top(b1)), -.15, 1.05)     # near the lens: the opener glides past
    L.prop("metal_toolbox", (1.2, -1.32, L.top(b2)), .5, .9)
    L.prop("wicker_basket_01", (-1.12, -.75, 0), .4); photo.vessel("pot", (-1.1, -.72, .1), photo.steel("8E6A3A", .4), s=.9, rot=(.5, .2, 0))
    photo.cloth("heap", (-1.05, -.2, 0), "hessian_230", "8A7552", s=.6)
    photo.cable([(-1.44, 2.0, 2.2), (-.8, 1.4, 2.6), (0.59, .22, 2.64)], .006, wob=.01); photo.cable([(1.43, 1.2, 1.4), (1.42, .9, 1.9), (1.41, .5, 2.6)], .006, wob=.008)
    photo.cable([Vector((-1.4, 1.62 + .16 * math.cos(t * .9), 1.62 + .19 * math.sin(t * .9))) for t in range(28)], .009, "6E5636", sag=0)
    photo.stains(-1.4, 1.4, 2.545, .9, 2.4, n=9, strength=.45); photo.stains(-1.5, 2.5, -1.445, .9, 2.6, n=9, facing=1, side=True, seed=4, strength=.45); photo.stains(-1.5, 2.5, 1.445, .9, 2.6, n=9, side=True, seed=6, strength=.45)
    photo.litter((-1.45, 1.45, -2.2, 2.5), 900, seed=3)
    # where the suitcase stood: a clean, paler patch in the dust, seen once it is gone
    CX, CY = 0.55, 0.98
    gap = kit.cube((CX, CY, .002), (.74, .25, .004), L.surface("concrete_floor_worn_001", 1.2, tint="AA9C86", keep=.5)); gap.rotation_euler.z = -.12; hide(gap, T["gone"], T["court"] + .4)
    case = shut_case((CX, CY, 0), -.12)
    for f, hid in ((1, False), (F(T["insert"]), True), (F(T["shut"]), False), (F(T["gone"]), True), (F(T["court"]) + 12, False)):
        case.hide_render = case.hide_viewport = hid; case.keyframe_insert("hide_render", frame=f); case.keyframe_insert("hide_viewport", frame=f)
    oc, lid = open_case((CX - .02, CY - .1, 0), -.1)
    for t_, a in ((0, -1.85), (T["shut"] - .65, -1.85), (T["shut"] + .1, -.35)):
        kit.key(lid, "rotation_euler", F(t_), (a, 0, 0))
    hide(oc, T["insert"], T["shut"])
    # one bare bulb: it glows low, flickers and comes up full when he returns in the evening
    L.prop("rubber_duck_toy", (-.62, -.35, 0), .7, .8); L.prop("football", (.98, -.3, 0), .4); L.prop("Ukulele_01", (-1.02, 1.52, .05), rot=(-.2, .1, .3), s=1.3); newspapers((-.98, -1.55, 0), .16, .5, 34)      # a childhood nobody threw away
    WT = 7.5; bl = photo.bulb((0.58, 0.22, 2.02), watts=WT, col="FFDDB0", r=.032, cord=.6)
    on = F(T["gone"] + .4)
    for f, w in ((1, 1), (F(T["gone"]) - 9, 1), (F(T["gone"]) - 8, .5), (on - 1, .5), (on, 1), (on + 2, .65), (on + 4, 1)):
        bl.data.energy = WT * w; bl.data.keyframe_insert("energy", frame=f)
    b = hero((-0.22, 1.05, 0), .06)
    b.pose(1, F(T["insert"]), bob=.6, lean=-.12); b.pose(F(T["insert"]), F(T["shut"]), bob=.4)
    b.pose(F(T["shut"]), F(T["lane"]), bob=.7, point=.55, lean=.18); b.pose(F(T["lane"]), F(10.2), bob=.35)
    b.pose(F(10.2), F(T["court"] + .5), bob=.35, point=.5, lean=.2); b.pose(F(T["court"] + .5), FRAMES, bob=.7, lean=-.12)
    for t_, m in ((0, "smug"), (T["shut"], "wink"), (5.4, "smug"), (T["lane"] + .5, "happy"), (10.15, "shocked"), (11.55, "worried"), (T["court"] + .5, "smug"), (22.5, "wink"), (23.4, "smug")):
        b.mood(m, F(t_))
    b.finish(FRAMES)
    return dict(b=b, case=(CX, CY, 0))


# =============================================================== PLACE 2: the lane in morning sun (the clue)
def build_lane():
    photo.light("noon", side=-1, az=52, el=66, haze=.003)
    b = hero((1.28, 7.2, 0), 0.0); m = scrap_man((-1.15, 4.3, 0), math.pi)
    L.lane(6.4, -7.0, 34.0, walls=("worn_plaster_wall", "peeling_painted_wall", "blue_plaster_weathered", "worn_cracked_plaster"),
           tints=("CDB894", "8FA8A6", "BFA07E", "D8CDB4", "A3AE94"), floors=(3, 3), lit=.06, ground="doors", paving="patterned_cobblestone", tint="9C8F7E",
           kind="homes", clutter=1.0, end="view", seed=12, lamps=False, leaves=.35, keep=((-1.2, 2, 1.2), (-1.2, 5, 1.2)))
    for o in [o for o in bpy.data.objects if o.name.startswith("water_manhole_cover")]:
        bpy.data.objects.remove(o)                      # it carries a printed word
    photo.wires([(-3.0, 8.5, 5.6), (2.9, 15.5, 5.9), (-2.9, 24.0, 6.2)], n=6, sag=.45, seed=3, drops=.2)
    L.prop("painted_wooden_bench", (2.72, 5.6, .12), -1.5); L.prop("potted_plant_02", (2.7, 4.3, .12), .4); L.prop("potted_plant_01", (2.75, 7.6, .12), 1.2)
    L.prop("planter_pot_clay", (2.45, 2.6, .12), .3, 1.3); L.bush((2.45, 2.6, .42), .26, col="55752F", seed=5, leaves=700)
    L.prop("wooden_bucket_01", (-2.6, 3.4, .12), .5, .8); L.prop("plastic_monobloc_chair_01", (2.6, 9.0, .12), -1.2)
    photo.cloth("line", (-2.2, 12.0, 5.3), "rough_linen", "B8604A", rz=.2); photo.cloth("line", (-1.1, 12.15, 5.25), "rough_linen", "E3DCC8", rz=.1); photo.cloth("line", (.1, 12.3, 5.25), "rough_linen", "54788A", rz=.12)
    photo.cable([(-3.1, 11.9, 5.4), (3.1, 12.5, 5.45)], .006, sag=.1)
    photo.litter((-3, 3, -4, 14), 900, kind="street", seed=4); photo.air((0, 12, 4), (12, 40, 9), .004, motes=0)
    # he walks to us; the scrap cart goes the other way, towards his house
    a, z = F(T["lane"]) - 9, F(T["gone"]) + 9
    b.walk_to(a, z, (1.12, 3.3)); b.pose(a, z, walk=.45)
    for t_, md in ((0, "smug"), (7.5, "happy"), (T["lane2"], "smug"), (9.1, "wink")):
        b.mood(md, F(t_))
    p0, p1 = Vector((-1.15, 4.3, 0)), Vector((-1.1, 9.4, 0))
    m.walk_to(a, z, p1[:2]); m.pose(a, z, walk=.6)
    cart, wheels = scrap_cart((p0.x, p0.y - 1.55, 0), math.pi, 7)      # he pulls it, so its load faces us
    n = max(2, (z - a) // 3)                            # the same steps as walk_to, so the cart stays in his hands
    for i in range(n + 1):
        f = round(a + (z - a) * i / n); q = p0.lerp(p1, kit.ease(i / n)); kit.key(cart, "location", f, (q.x, q.y - 1.55, 0))
        for w in wheels:
            kit.key(w, "rotation_euler", f, ((q.y - p0.y) / .335, 0, 0))
    m.finish(FRAMES); b.finish(FRAMES)
    return dict(b=b, cart=cart, man=m)


# =============================================================== PLACE 3: the courtyard at blue dusk (the flip)
def build_court():
    photo.light("dusk", sky=1.7)
    b = hero((-0.82, 2.0, 0), .5, seed=4); m = mom((0.80, 2.15, 0), -.42)
    kit.plane((0, 1.0, 0), (16, 18), L.surface("terracotta_floor_tiles", 1.7, tint="8F5238", keep=.6, relief=.9, rough=-.1))
    L.building(-4.5, 4.6, 0, 3, 2, 0, "D6B79A", "worn_plaster_wall", lit=.55, ground="doors", seed=5, clutter=.5)
    L.building(-4.3, -4.6, 0, 3, 2, math.pi / 2, "9FB3A4", "peeling_painted_wall", lit=.4, ground="windows", seed=9, clutter=.7)
    L.building(4.3, 4.6, 0, 3, 3, -math.pi / 2, "C49A86", "worn_cracked_plaster", lit=.45, ground="windows", seed=13, clutter=.7)
    photo.bulb((1.05, 4.15, 2.62), watts=16, cord=.4); photo.bulb((.42, .7, 2.6), watts=10, col="FFD9A6", r=.034, cord=.5)       # over the kitchen door; on the wire above them
    photo.cable([(-4.2, .7, 3.35), (.42, .7, 3.1), (4.2, .7, 3.4)], .008, sag=.05)
    photo.cable([(-4.2, 3.45, 2.72), (-.35, 3.5, 2.62)], .005, sag=.06)
    for k, (x, c) in enumerate(((-3.3, "B5583F"), (-2.25, "DDD5C0"), (-1.25, "3F6878"))):
        photo.cloth("line", (x, 3.46, 2.64), ("rough_linen", "fabric_pattern_05", "rough_linen")[k], c, rz=.04 * k)
    L.prop("painted_wooden_bench", (-2.2, 4.0, 0), .05); L.prop("wicker_basket_02", (-2.5, 3.95, L.top(bpy.context.scene.objects["painted_wooden_bench"]) * .5), .3)
    L.prop("potted_plant_01", (2.6, 3.7, 0), .5); L.prop("potted_plant_02", (1.95, 3.95, 0), 1.3); L.prop("pachira_aquatica_01", (3.3, 2.6, 0), .3); L.prop("planter_box_01", (-.75, 4.25, 0), .02)
    L.bush((-.75, 4.25, .45), .34, col="4C6B2E", seed=3, leaves=1200)
    L.prop("brass_pot_01", (1.75, 2.9, 0), .4, 1.15); L.prop("brass_pot_02", (2.1, 2.55, 0), 1.2); L.prop("wooden_bucket_01", (2.35, 3.05, 0), .8); photo.vessel("pot", (1.5, 2.5, 0), s=1.3); photo.vessel("thali", (1.72, 2.2, .01), rot=(0, 0, .4)); photo.vessel("tumbler", (1.62, 2.24, .012))
    L.prop("wooden_stool_01", (-1.9, 2.7, 0), .5); photo.vessel("tumbler", (-1.86, 2.68, .43)); L.prop("plastic_broom", (-2.75, 3.1, 0), rot=(-.15, .1, .4)); L.prop("watering_can_metal_01", (-1.55, 3.4, 0), 2.0)
    L.prop("plastic_monobloc_chair_01", (-2.5, 1.3, 0), 1.1); L.prop("small_lpg_tank", (2.0, 4.2, 0), .3); newspapers((-1.62, 4.15, 0), .2, .4, 41)
    L.prop("planter_pot_clay", (1.55, -.1, 0), .2, 1.4); L.bush((1.55, -.1, .4), .3, col="55752F", seed=7, leaves=900); L.prop("wicker_basket_01", (-1.5, .35, 0), .6); photo.vessel("bowl", (-1.48, .35, .1), s=1.6)
    photo.wires([(-4.2, 3.0, 5.2), (4.2, 4.0, 5.8)], n=5, sag=.4, seed=2, drops=0); photo.litter((-4, 4, -2, 4.5), 700, kind="garden", seed=8)
    photo.air((0, 1.5, 2.2), (8.4, 8, 4.4), .012, motes=0)
    b.pose(1, F(14.4), bob=.8, wave=.3, lean=.1); b.pose(F(14.4), FRAMES, bob=.3, cheer=.36, lean=-.08)
    b.mood("worried", 1); b.mood("shocked", F(14.2)); b.finish(FRAMES)
    m.pose(1, F(T["mom"]), bob=.7); m.pose(F(T["mom"]), FRAMES, bob=.8, hold=1.45, lean=-.08)
    m.mood("happy", 1); m.mood("grin", F(T["mom"])); m.finish(FRAMES)
    return dict(b=b, mom=m)


# =============================================================== PLACE 4: the scrapyard in golden sun (the rescue)
def build_yard():
    photo.light("golden", side=1, az=70, el=15, haze=.0035)
    b = hero((-0.75, 2.3, 0), .12); rng = random.Random(77)
    kit.plane((0, 6, 0), (60, 60), L.surface("dirt", 2.6, tint="8A6C50", keep=.7, relief=.9))
    B = L._Boxes(); sheets = [L.surface(i, 1.6, tint=t, keep=.75, name=f"sheet{k}") for k, (i, t) in enumerate((("worn_corrugated_iron", None), ("corrugated_iron_02", "8A5A40"), ("worn_corrugated_iron", "6F8C94"), ("rusty_metal_02", None), ("corrugated_iron_02", "9A9A92")))]
    post = L.surface("weathered_brown_planks", 1.2)
    def fence(p, q):
        p, q = Vector((*p, 0)), Vector((*q, 0)); d = q - p; n = int(d.length / .82); r = math.atan2(d.y, d.x)
        for k in range(n):
            c = p.lerp(q, (k + .5) / n); h = 2.35 + rng.uniform(-.25, .3)
            B.box((c.x + rng.uniform(-.02, .02), c.y + rng.uniform(-.03, .03), h / 2), (.88, .02, h), rng.choice(sheets), r + rng.gauss(0, .015))
            if k % 3 == 0:
                B.box((c.x, c.y + .08, 1.3), (.09, .09, 2.6), post, r)
    fence((-9, 11.5), (16, 11.5)); fence((-7.5, -6), (-7.5, 11.5)); B.flush("fence")      # the sun comes in where the gate stands open, on the right
    L.building(-9, 14.5, 0, 3, 3, 0, "C9B08E", "worn_plaster_wall", lit=.1, ground="windows", seed=21)
    for k, (x, y, h) in enumerate(((-.6, 14.2, 7.5), (8.5, 14.4, 8.8), (-9.8, 6, 7), (2.9, 15.5, 9.5), (-10.2, 13.2, 8), (5.6, 13.6, 7.2), (12.5, 15, 9), (-4.6, 13.2, 5.5))):
        photo.tree((x, y, 0), h, k, rz=k * 1.9)
    # the mountain: a dark packed heap, then real things thrown on it, big ones low, every one at its own angle
    PX, PY, R, HH = 1.5, 6.9, 4.3, 3.7
    hgt = lambda x, y: max(0.0, HH * (1 - min(1.0, math.hypot((x - PX) / 1.15, y - PY) / R) ** 1.15))
    vs, fs, n = [], [], 44
    for j in range(n + 1):
        for i in range(n + 1):
            x, y = PX + (i / n - .5) * 2.4 * R, PY + (j / n - .5) * 2.1 * R; vs.append((x, y, hgt(x, y) * .93 + rng.uniform(-.09, .07) - .12))
    for j in range(n):
        for i in range(n):
            a = j * (n + 1) + i; fs.append((a, a + 1, a + n + 2, a + n + 1))
    me = bpy.data.meshes.new("heap"); me.from_pydata(vs, [], fs); photo._obj("heap", me, L.surface("rusty_metal_02", 1.3, tint="2E2723", keep=.6, relief=1.6))
    big = ["old_tyre", "old_tyre", "Barrel_01", "barrel_03", "electric_stove", "Television_01", "metal_trash_can", "plastic_monobloc_chair_01", "exterior_aircon_unit", "vintage_microwave", "tool_cart", "old_tyre", "SchoolChair_01", "metal_tool_chest", "wooden_crate_02", "utility_box_01"]
    small = ["television_02", "metal_jerrycan", "oil_tin", "metal_toolbox", "plastic_crate_02", "small_lpg_tank", "boombox", "painted_wooden_chair_01", "metal_stool_01", "plastic_container", "old_tyre", "wooden_bucket_01", "metal_stool_02", "plastic_crate_01", "cardboard_box_01", "can_rusted", "ceiling_fan"]
    for k in range(340):
        t = rng.random() ** .6 if k < 235 else rng.uniform(.68, 1.02); a = rng.uniform(math.pi * .92, math.pi * 2.08); r = R * t * .97      # the side that faces us
        x, y = PX + 1.15 * r * math.cos(a), PY + r * math.sin(a); mid = rng.choice(big if (t > .45 and k % 3) or k % 5 == 0 else small)
        s = rng.uniform(.85, 1.1); w = max(L.size(mid)); s = s * min(1, 1.15 / w); tip = rng.uniform(.2, 1.5)
        L.prop(mid, (x, y, hgt(x, y) - .06 * w), s=s, rot=(rng.gauss(.35, .5) * tip, rng.gauss(0, .5) * tip, rng.uniform(-3.1, 3.1)))
    for k in range(26):                                 # loose pipes and rods sticking out
        x, y = PX + rng.uniform(-3.4, 3.4), PY - rng.uniform(.3, 3.3); z = hgt(x, y); d = Vector((rng.gauss(0, 1), rng.gauss(-.4, .6), rng.uniform(.2, 1.1))).normalized() * rng.uniform(.5, 1.1)
        photo.cable([(x, y, z), tuple(Vector((x, y, z)) + d)], rng.uniform(.01, .025), sag=0, m=photo.plain(rng.choice(("6B4A38", "7C7F80", "4A3A30")), .55, .7))
    for x, y, n_ in ((-4.4, 7.4, 6), (-5.3, 7.9, 5), (-3.7, 8.4, 7), (-4.7, 8.9, 4)):          # tyres stacked flat
        for k in range(n_):
            L.prop("old_tyre", (x + rng.gauss(0, .03), y + rng.gauss(0, .03), .02 + k * .17 + .1), rot=(math.pi / 2, 0, rng.uniform(0, 6)))
    for k, (x, y) in enumerate(((-5.9, 5.2), (-5.4, 5.9), (-6.3, 6.1), (5.9, 3.2), (6.4, 4.0))):
        L.prop(("Barrel_01", "barrel_03")[k % 2], (x, y, 0), k)
    scrap_cart((-3.3, 4.7, 0), -.9, 7)                    # the very cart from the lane
    L.prop("hand_truck", (-2.2, 6.3, 0), .7); L.prop("old_tyre", (1.35, .95, .05), rot=(math.pi / 2 - .1, 0, .3)); L.prop("metal_jerrycan", (1.05, 1.75, 0), rot=(1.45, 0, .8)); L.prop("can_rusted", (.55, 1.2, 0), 1.0); L.prop("Barrel_01", (2.2, 2.2, 0), .4)
    L.prop("old_tyre", (-1.75, -1.7, .05), rot=(math.pi / 2, 0, .8)); L.prop("metal_toolbox", (.55, -2.0, 0), .5); L.prop("can_rusted", (.2, -2.3, .05), rot=(1.5, 0, .9)); L.prop("oil_tin", (-.95, -.9, .08), rot=(1.5, 0, -.5)); L.prop("plastic_crate_01", (1.35, -.6, 0), .7)      # near the lens
    L.prop("wooden_crate_01", (-2.2, 1.9, 0), .5); L.prop("oil_tin", (-1.85, 1.35, 0), rot=(0, 1.5, .4)); newspapers((-2.15, 2.75, 0), .34, .3, 51); newspapers((-2.5, 3.1, 0), .5, -.2, 52)
    photo.cover((-7, 9, 9.5, 11.3), "overgrown", 6, seed=2, dry=.5); photo.cover((-7.3, -5.4, 0, 9), "cracks", 9, seed=3, dry=.5)
    photo.litter((-6, 6, -3, 7), 2200, kind="street", seed=5); photo.air((0, 5, 2.5), (17, 18, 6), .006, motes=350, drift=.08)
    # found: he carries it on his head like a station porter
    head = kit.empty((0, -.02, 1.115), "on_head"); head.parent = b.root; head.scale = (1 / SC,) * 3
    c = shut_case((0, 0, 0), rot=(math.pi / 2, 0, 0)); c.parent = head; c.location = (0, L.size("vintage_suitcase")[2] / 2, L.size("vintage_suitcase")[1] / 2)
    b.pose(1, F(T["yard2"]), bob=.9, cheer=.95); b.pose(F(T["yard2"]), FRAMES, bob=.6, cheer=.88, lean=.05); b.hop(F(17.1), .28)
    b.mood("grin", 1); b.mood("happy", F(18.7)); b.mood("grin", F(20.2)); b.finish(FRAMES)
    return dict(b=b)


# =============================================================== build
PLACES = {"store": (build_store, 3.0, ((-1.45, -3.1, .05), (1.45, 2.5, 2.62))), "lane": (build_lane, -.15, None), "court": (build_court, 1.5, None), "yard": (build_yard, .1, None)}
A = {}
for name, (fn, ex, bd) in PLACES.items():
    with D.place(name, exposure=ex, bounds=bd):
        if ONLY is None or name in ONLY:
            A[name] = fn()
        else:                                            # preview stand-in
            kit.plane((0, 0, 0), (4, 4), photo.plain("808080")); A[name] = {k: (0, 1, 0) for k in ("b", "case", "cart", "man", "mom")}
sb, lb, cb, yb = (A[k]["b"] for k in ("store", "lane", "court", "yard")); mm = A["court"]["mom"]; kw = lambda s: {} if hasattr(s, "g") else {"height": 1.55}

# =============================================================== shots
D.shot(0.0, T["insert"], "store", sb, size="medium", angle="eye", move="dolly_in", yaw=5, frame="left", **kw(sb), note="hook: smug beside the suitcase")
D.shot(T["insert"], T["shut"], "store", (0.55, .92, .1), size="close", angle="high", move="dolly_in", pos=(0.50, -.12, 1.28), look=(0.53, 1.02, .36), lens=30, fstop=8, note="what is inside")
D.shot(T["shut"], T["lane"], "store", sb, size="full", angle="low", move="truck_right", yaw=-8, frame="left", **kw(sb), note="hidden in plain sight")
D.shot(T["lane"], T["lane2"], "lane", lb, size="wide", angle="low", move="dolly_in", yaw=6, frame="right", lens=26, into="blend", **kw(lb), note="release; the scrap cart goes the other way")
D.shot(T["lane2"], T["gone"], "lane", lb, size="medium", angle="eye", move="track", yaw=16, frame="right", **kw(lb), note="zero worries; the cart rolls on behind him")
D.shot(T["gone"], T["shock"], "store", sb, size="wide", angle="high", move="crane_down", amount=.35, pos=(0.62, -2.35, 2.05), look=(0.20, 1.05, 1.28), lens=21, fstop=9, into="defocus", **kw(sb), note="re-hook: the light flickers up, it is gone")
D.shot(T["shock"], T["court"], "store", sb, size="close", angle="eye", move="dolly_in", yaw=8, **kw(sb), note="a thief?")
D.shot(T["court"], T["mom"], "court", (0.0, 2.05, 0), size="full", angle="eye", move="arc_left", amount=.5, yaw=0, frame="center", height=1.9, into="blend", note="no thief")
D.shot(T["mom"], T["react"], "court", mm, size="close", angle="eye", move="dolly_in", yaw=-6, into="smash", **kw(mm), note="peak: Mom sold it")
D.shot(T["react"], T["yard"], "court", cb, size="medium", angle="high", move="static", yaw=-14, frame="center", **kw(cb), note="for eighty rupees: his face")
D.shot(T["yard"], T["yard2"], "yard", yb, size="wide", angle="low", move="dolly_out", yaw=-4, frame="left", into="blend", screen_y=.72, **kw(yb), note="the mountain, and he has it")
D.shot(T["yard2"], T["loop"], "yard", yb, size="medium", angle="low", move="arc_left", yaw=-12, frame="left", **kw(yb), note="the lesson")
D.shot(T["loop"], DUR, "store", sb, size="medium", angle="eye", move="dolly_in", yaw=5, frame="left", into="defocus", **kw(sb), note="loops to frame 1")
D.finish()

# =============================================================== text (word for word as in meta.json)
ov = Overlay(S)
E = F(T["insert"]) - 1
ov.text("NO THIEF", "line", 1, E, y=0.14, hi="THIEF")
ov.text("WILL EVER", "line", F(.6), E, y=0.22, pop="slam")
ov.text("FIND THIS.", "line", F(1.5), E, y=0.30, pop="slam")
ov.text("₹20,000", "hero", F(T["insert"]), F(T["shut"]), y=0.19, hi="₹20,000", pop="slam")
ov.text("his emergency savings", "label", F(3.15), F(T["shut"]), y=0.285)
ov.text("in a broken", "line", F(T["shut"] + .05), F(6.4), y=0.16, hi="broken")
ov.text("suitcase", "line", F(T["shut"] + .35), F(6.4), y=0.24)
ov.text("Next morning", "label", F(6.65), F(9.35), y=0.15)
ov.text("Off to work.", "line", F(7.25), F(9.35), y=0.22)
ov.text("Zero worries.", "line", F(8.05), F(9.35), y=0.30, hi="Zero")
ov.text("That evening...", "label", F(9.7), F(12.05), y=0.15)
ov.text("It's gone.", "line", F(10.3), F(12.05), y=0.22, hi="gone.")
ov.text("A thief?", "line", F(10.9), F(12.05), y=0.30)
ov.text("NO THIEF.", "line", F(12.45), F(T["react"]), y=0.145, pop="slam")
ov.text("Mom sold it", "line", F(T["mom"]), F(16.65), y=0.225, hi="Mom", pop="slam")
ov.text("to the scrap man", "label", F(14.3), F(16.65), y=0.295)
ov.text("for ₹80", "hero", F(T["react"] + .1), F(16.65), y=0.38, hi="₹80", pop="slam")
ov.text("Found it.", "line", F(16.95), F(T["yard2"]), y=0.16)
ov.text("Just in time.", "line", F(17.4), F(T["yard2"]), y=0.24)
ov.text("Savings belong in", "label", F(T["yard2"] + .05), F(21.3), y=0.15)
ov.text("a bank account,", "line", F(19.1), F(21.3), y=0.22, hi="bank account,")
ov.text("not a hiding spot.", "label", F(20.0), F(21.3), y=0.295)
ov.text("Did you see", "line", F(21.6), None, y=0.15)
ov.text("it coming?", "line", F(21.9), None, y=0.23, hi="coming?")
ov.text("Clue: watch the lane again", "small", F(22.6), None, y=0.295)
ov.text("Follow RXT for better financial health", "small", F(22.6), None, y=0.41)

render.run(S, ov, render.cli())
