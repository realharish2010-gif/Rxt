"""Yaaru jeyippa? The gullak race: Velli saves ₹5,000 a month, Kaasu ₹1, then ₹2, then ₹3... Cinematic Real.

Four places, one potter's year: the potter's wheels at sunrise (January), the drying racks at noon (June),
the brick kiln at night (December) and the festival courtyard where both gullaks are cracked open.
"""
import os, sys, math, random
SKILL = os.environ.get("STYLE_SKILL", os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, SKILL)
import bpy, bmesh
from mathutils import Vector, Matrix, Euler
import kit, photo, real, render, film, dress
import setlib as L
from buddy import Buddy
from typography import Overlay, inr

# ---------------------------------------------------------------- the sums (worked out, then checked)
MONTHLY = 5000
daily = lambda days: sum(range(1, days + 1))           # ₹1 on day 1, ₹2 on day 2, ...
assert inr(MONTHLY * 6) == "₹30,000" and inr(daily(181)) == "₹16,471"          # 30 June is day 181
assert inr(daily(365) - daily(334)) == "₹10,850"                               # December alone
assert inr(MONTHLY * 12) == "₹60,000" and inr(daily(365)) == "₹66,795"
assert inr(daily(365) - MONTHLY * 12) == "₹6,795"
PER_COIN = 2000                                        # every stacked coin stands for the same money
assert round(MONTHLY * 6 / PER_COIN) == 15 and round(daily(181) / PER_COIN) == 8
assert round(MONTHLY * 12 / PER_COIN) == 30 and round(daily(365) / PER_COIN) == 33

FPS = 30
DUR = 17.8
FRAMES = int(round(DUR * FPS))
F = film.Director.frame
kit.reset(seed=57)
S = render.setup(frames=FRAMES)
FAST = "--fast" in sys.argv                            # my own previews only: half size, fewer samples
if FAST:
    sys.argv.remove("--fast")
photo.look(warmth=0.14, sat=1.12, **(dict(res=(405, 720), samples=6) if FAST else {}))
D = film.Director(S, FRAMES, flash=0.55)
# a soft bang: both coins and both choices stay readable, and no stray coins (every coin here is somebody's saving)
D.p["hook"] = (0.025, 0.2, 0.06, 0)
D.hook(0.0, 0.6, 1.5, drop=False)                      # both coins and both choices are there in frame 1
_rise = D._opener


def _gentle_rise(sh, c, t, ln, d, k):
    """The rise from near the clay, kept gentle enough that both faces are in frame from the first picture."""
    c2, t2, ln2, near = _rise(sh, c, t, ln, d, k)
    return c.lerp(c2, 0.3), t.lerp(t2, 0.12), ln2 + (ln - ln2) * 0.5, near


D._opener = _gentle_rise
RNG = random.Random(91)


def kaasu(x, y, z=0.0, rz=0.26):
    return Buddy(loc=(x, y, z), metal="gold", scale=0.5, rz=rz, seed=3)


def velli(x, y, z=0.0, rz=-0.26):
    return Buddy(loc=(x, y, z), metal="silver", scale=0.5, rz=rz, seed=8)


# ---------------------------------------------------------------- materials
def clay_wet():
    name = "clay_wet"
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m = L.surface("red_plaster_weathered", 0.5, tint="8A4128", rough=-0.45, coat=0.5, relief=0.5, coords="object", name=name)
    return m


def clay_raw():
    return L.surface("worn_cracked_plaster", 0.6, tint="A9856A", rough=0.05, relief=0.6, coords="object", name="clay_raw")


def clay_fired():
    return L.surface("red_plaster_weathered", 0.55, tint="B4522C", keep=0.15, relief=0.7, coords="object", name="clay_fired")


def clay_old():
    return L.surface("red_plaster_weathered", 0.55, tint="9A4A2E", keep=0.2, relief=0.8, coords="object", name="clay_old")


def coin_gold():
    name = "money_gold"
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m = photo.plain("E8A91E", 0.27, 1.0, name)
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Coat Weight"].default_value = 0.2
    return m


# ---------------------------------------------------------------- turned shapes
def lathe(name, prof, m, n=40, rings=0.0, loc=(0, 0, 0), s=1.0):
    """A turned shape from a profile [(radius, z)]; rings: the potter's finger ridges."""
    vs = []
    for i, (r, z) in enumerate(prof):
        rr = r * (1 + rings * math.sin(z * 95))
        vs += [(rr * math.cos(2 * math.pi * k / n), rr * math.sin(2 * math.pi * k / n), z) for k in range(n)]
    fs = [(i * n + k, i * n + (k + 1) % n, (i + 1) * n + (k + 1) % n, (i + 1) * n + k)
          for i in range(len(prof) - 1) for k in range(n)]
    me = bpy.data.meshes.new(name); me.from_pydata(vs, [], fs)
    me.shade_smooth(); me.set_sharp_from_angle(angle=0.9); me.materials.append(m)
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
    o.location = loc; o.scale = (s, s, s)
    return o


def smooth_profile(pts, step=4):
    """Catmull-Rom through the profile points so bellies are round."""
    out = []
    P = [pts[0]] + list(pts) + [pts[-1]]
    for i in range(1, len(P) - 2):
        for k in range(step):
            t = k / step
            a, b, c, d = P[i - 1], P[i], P[i + 1], P[i + 2]
            out.append(tuple(0.5 * (2 * b[j] + (-a[j] + c[j]) * t + (2 * a[j] - 5 * b[j] + 4 * c[j] - d[j]) * t * t
                                    + (-a[j] + 3 * b[j] - 3 * c[j] + d[j]) * t ** 3) for j in range(2)))
    out.append(pts[-1])
    return out


GULLAK = [(0.0, 0.0), (0.22, 0.0), (0.33, 0.07), (0.43, 0.24), (0.45, 0.42), (0.40, 0.60), (0.28, 0.74),
          (0.15, 0.82), (0.09, 0.87), (0.12, 0.93), (0.09, 0.99), (0.0, 1.01)]
MATKA = [(0.0, 0.0), (0.20, 0.0), (0.34, 0.10), (0.40, 0.28), (0.35, 0.47), (0.20, 0.57), (0.22, 0.66),
         (0.26, 0.68), (0.22, 0.70), (0.17, 0.66), (0.16, 0.56), (0.0, 0.55)]


def gullak(loc, s, m, slot=True):
    """A clay money pot of height s standing on loc, with its coin slot."""
    o = lathe("gullak", smooth_profile(GULLAK), m, rings=0.004, loc=loc, s=s)
    if slot:
        sl = kit.cube((0, 0, 0), (0.17, 0.035, 0.03), photo.plain("170C07", 0.9))
        sl.parent = o; sl.location = (0, -0.258, 0.772); sl.rotation_euler.x = math.radians(52)
    return o


def painted(o):
    """Festival paint on a fired gullak: white rings and dots, a green band."""
    white = photo.plain("EDE6D6", 0.7); green = photo.plain("1F7A4A", 0.6); pink = photo.plain("B8335A", 0.6)
    for z, r, m, t in ((0.27, 0.437, white, 0.013), (0.33, 0.451, green, 0.03), (0.53, 0.428, white, 0.013),
                       (0.70, 0.318, pink, 0.02)):
        bpy.ops.mesh.primitive_torus_add(major_radius=r, minor_radius=t, major_segments=40, minor_segments=8)
        q = bpy.context.object; q.data.materials.append(m); q.parent = o; q.location = (0, 0, z); q.scale.z = 0.8
    for k in range(18):
        a = 2 * math.pi * k / 18
        d = kit.ball((0, 0, 0), 0.022, white, 10); d.parent = o; d.location = (0.453 * math.cos(a), 0.453 * math.sin(a), 0.43)


def cloth_cover(loc, s, m, seed=4):
    """A cloth thrown over a pot of height s: folds that deepen towards a hem on the ground."""
    n, rows = 56, 16
    rng = random.Random(seed)
    ph = [rng.uniform(0, 6.28) for _ in range(3)]
    vs, fs = [], []
    for j in range(rows + 1):
        u = j / rows
        for k in range(n):
            a = 2 * math.pi * k / n
            fold = (math.sin(a * 7 + ph[0]) * 0.6 + math.sin(a * 11 + ph[1]) * 0.4) * 0.09 * max(0, u - 0.25)
            if u < 0.4:
                r = 0.50 * math.sin(u / 0.4 * math.pi / 2) * 0.82
                z = 1.08 - (u / 0.4) ** 2 * 0.34
            else:
                v = (u - 0.4) / 0.6
                r = 0.41 + 0.10 * math.sin(v * math.pi * 0.6) + 0.10 * v * v
                z = 0.74 * (1 - v) + 0.012 + 0.03 * v * (1 + math.sin(a * 5 + ph[2]))
            vs.append(((r + fold) * math.cos(a) * s, (r + fold) * math.sin(a) * s, z * s))
    for j in range(rows):
        for k in range(n):
            fs.append((j * n + k, (j + 1) * n + k, (j + 1) * n + (k + 1) % n, j * n + (k + 1) % n))
    me = bpy.data.meshes.new("cover"); me.from_pydata(vs, [], fs); me.shade_smooth(); me.materials.append(m)
    o = bpy.data.objects.new("cover", me); bpy.context.scene.collection.objects.link(o); o.location = loc
    md = o.modifiers.new("thick", "SOLIDIFY"); md.thickness = 0.008
    return o


def indigo_cloth():
    return L.surface("rough_linen", 0.45, tint="2E3F86", keep=0.1, sheen=0.3, coords="object", name="indigo_cloth")


# ---------------------------------------------------------------- money
def coin_mesh(r=0.105, t=0.03):
    key = f"coin_{r}_{t}"
    if key not in bpy.data.meshes:
        h = t / 2
        o = lathe("tmp", [(0, -h * 0.55), (r * 0.78, -h * 0.55), (r * 0.82, -h), (r * 0.97, -h), (r, -h * 0.6),
                          (r, h * 0.6), (r * 0.97, h), (r * 0.82, h), (r * 0.78, h * 0.55), (0, h * 0.55)],
                  coin_gold(), n=36)
        me = o.data; me.name = key; me.set_sharp_from_angle(angle=0.6)
        bpy.data.objects.remove(o)
    return bpy.data.meshes[key]


def coin(loc, rot=(0, 0, 0), r=0.105, t=0.03):
    o = bpy.data.objects.new("coin", coin_mesh(r, t)); bpy.context.scene.collection.objects.link(o)
    o.location = loc; o.rotation_euler = rot
    return o


def shown(o, f0, f1=None):
    kit.show_between(o, f0, f1)


def stack(x, y, frames, z0=0.0, seed=1, r=0.115, t=0.03):
    """One coin per entry of frames (the frame it lands; 1 = already there), dropping onto the pile."""
    rng = random.Random(seed)
    for i, f in enumerate(frames):
        p = Vector((x + rng.uniform(-0.008, 0.008), y + rng.uniform(-0.008, 0.008), z0 + t * (i + 0.5)))
        o = coin(p, (0, 0, rng.uniform(0, 6.28)), r, t)
        if f > 1:
            shown(o, max(1, f - 4))
            for k, dz in ((4, 0.22), (2, 0.08), (0, 0.0)):
                kit.key(o, "location", max(1, f - k), p + Vector((0, 0, dz)))


def fly(o, f0, a, b, n=12, arc=0.5, spin=(6.0, 3.0, 0.0), hide_after=True):
    """A coin thrown from a to b in an arc over n frames."""
    a, b = Vector(a), Vector(b)
    for k in range(n + 1):
        u = k / n
        p = a.lerp(b, u) + Vector((0, 0, arc * 4 * u * (1 - u)))
        kit.key(o, "location", f0 + k, p)
        kit.key(o, "rotation_euler", f0 + k, (spin[0] * u, spin[1] * u, spin[2] * u))
    shown(o, f0, (f0 + n + 1) if hide_after else None)


# ---------------------------------------------------------------- the potter's things
def ground(tint="9C6B4A", sid="red_laterite_soil_stones", r=30, seed=3, litter=350):
    kit.plane((0, 8, -0.004), (60, 60), L.surface(sid, 1.7, tint=tint, keep=0.45, relief=0.8))
    photo.litter((-2.8, 2.8, -2.6, 2.6), litter, seed=seed, kind="garden", keep=((0, -0.2, 0.55),))


def pot_row(x0, x1, y, z, m, n, s=0.34, seed=2, kinds=("g", "m")):
    """A row of finished pots, each its own size and turn (one mesh per shape)."""
    rng = random.Random(seed)
    made = {}
    for i in range(n):
        x = x0 + (x1 - x0) * (i + rng.uniform(0.3, 0.7)) / n
        k = kinds[rng.randrange(len(kinds))]; key = (k, m.name)
        h = s * rng.uniform(0.75, 1.15)
        if key not in made:
            made[key] = lathe("stock", smooth_profile(GULLAK if k == "g" else MATKA), m, rings=0.005)
            o = made[key]
        else:
            o = bpy.data.objects.new("stock", made[key].data); bpy.context.scene.collection.objects.link(o)
        o.location = (x, y + rng.uniform(-0.05, 0.05), z); o.scale = (h, h, h); o.rotation_euler.z = rng.uniform(0, 6.28)


def wheel(x, y, spin_to, z=0.14):
    """A spoked potter's wheel turning on its stone pivot."""
    wood = L.surface("weathered_brown_planks", 0.7, tint="7A5232", keep=0.4, coords="object", name="wheel_wood")
    stone = L.surface("rough_concrete", 0.8, tint="8C8276", coords="object", name="wheel_stone")
    kit.cyl((x, y, z / 2), 0.07, z, stone, 16)
    hub = kit.empty((x, y, z), "wheel")
    parts = [kit.cyl((0, 0, 0.02), 0.19, 0.07, stone, 28, bev=0.012)]
    bpy.ops.mesh.primitive_torus_add(major_radius=0.31, minor_radius=0.035, major_segments=40, minor_segments=10)
    rim = bpy.context.object; rim.data.materials.append(wood); parts.append(rim)
    for k in range(4):
        a = k * math.pi / 2 + 0.4
        sp = kit.cube((0.22 * math.cos(a), 0.22 * math.sin(a), 0), (0.2, 0.055, 0.04), wood, rz=a)
        parts.append(sp)
    for p in parts:
        p.parent = hub
    for f in range(1, spin_to + 1, 3):
        kit.key(hub, "rotation_euler", f, (0, 0, f * 0.21))
    return z + 0.055


def thrown_pot(x, y, z, f0, f1, s=0.62):
    """A lump of wet clay that rises into a pot on the wheel."""
    lump = [(0.0, 0.0), (0.30, 0.0), (0.36, 0.05), (0.37, 0.11), (0.34, 0.18), (0.28, 0.24), (0.20, 0.28),
            (0.15, 0.30), (0.12, 0.30), (0.09, 0.28), (0.05, 0.27), (0.0, 0.27)]
    pot = [(0.0, 0.0), (0.22, 0.0), (0.32, 0.08), (0.37, 0.23), (0.34, 0.40), (0.24, 0.52), (0.21, 0.62),
           (0.25, 0.68), (0.20, 0.69), (0.16, 0.62), (0.15, 0.52), (0.0, 0.50)]
    a = lathe("thrown", smooth_profile(lump), clay_wet(), rings=0.018, loc=(x, y, z), s=s)
    b = lathe("tmp", smooth_profile(pot), clay_wet(), rings=0.018)
    a.shape_key_add(name="lump")
    k = a.shape_key_add(name="pot")
    for i, v in enumerate(b.data.vertices):
        k.data[i].co = v.co
    bpy.data.objects.remove(b)
    for f, v in ((1, 0.45), (f0, 0.6), (f1, 1.0)):
        k.value = v; k.keyframe_insert("value", frame=f)
    for f in range(1, f1 + 40, 3):
        kit.key(a, "rotation_euler", f, (0, 0, f * 0.21))
    return a


def mud_wall(x0, x1, y, h=2.5, sid="worn_mossy_plasterwall", tint="C98F62", seed=5):
    """The potter's wall: old plaster, a coping of tiles, a plinth, stains."""
    w = x1 - x0; cx = (x0 + x1) / 2
    kit.cube((cx, y + 0.14, h / 2), (w, 0.26, h), L.surface(sid, 2.2, tint=tint, keep=0.35, dirt=0.6))
    kit.cube((cx, y + 0.02, 0.17), (w, 0.14, 0.34), L.surface("red_brick_03", 1.1, dirt=0.4))
    tile = L.surface("clay_roof_tiles_02", 1.0, tint="A2533A", keep=0.4)
    for k in range(int(w / 0.19)):
        o = kit.cyl((x0 + 0.1 + k * 0.19, y + 0.08, h + 0.02 + 0.008 * (k % 2)), 0.085, 0.42, tile, 14, (math.pi / 2, 0, 0), smooth=False)
    photo.stains(x0, x1, y - 0.001, 0.5, h, n=10, seed=seed, strength=0.32)


def shelf_of_pots(cx, y, z, w, m, n, s, seed):
    plank = L.surface("weathered_brown_planks", 0.9, tint="6E4A2E", keep=0.4)
    kit.cube((cx, y, z - 0.025), (w, 0.3, 0.05), plank)
    for dx in (-w / 2 + 0.08, w / 2 - 0.08):
        kit.cube((cx + dx, y + 0.02, (z - 0.05) / 2), (0.07, 0.07, z - 0.05), plank)
    pot_row(cx - w / 2 + 0.05, cx + w / 2 - 0.05, y, z, m, n, s, seed)


# =================================================================== PLACE 1: the wheels, sunrise, 1 January
with D.place("wheels", exposure=-0.4):
    photo.light("golden", side=-1, az=62, el=20, sky=1.25, ground="9C6B4A")
    ground()
    mud_wall(-4.2, 4.2, 2.45, 2.15)
    # the potter's doorway and lean-to
    kit.cube((-1.35, 2.42, 0.85), (0.9, 0.1, 1.7), photo.plain("1C130D", 0.95))
    for dx in (-0.5, 0.5):
        kit.cube((-1.35 + dx, 2.36, 0.9), (0.11, 0.14, 1.82), L.surface("wood_peeling_paint_weathered", 1.0, tint="2E6A62", keep=0.4))
    kit.cube((-1.35, 2.36, 1.84), (1.12, 0.14, 0.12), L.surface("wood_peeling_paint_weathered", 1.0, tint="2E6A62", keep=0.4))
    shelf_of_pots(1.1, 2.2, 0.62, 1.7, clay_fired(), 6, 0.34, 4)
    shelf_of_pots(1.15, 2.24, 1.3, 1.5, clay_raw(), 6, 0.27, 9)
    pot_row(-3.0, -2.0, 1.9, 0.0, clay_fired(), 4, 0.46, 12)
    pot_row(1.95, 3.0, 1.55, 0.0, clay_old(), 4, 0.42, 13)
    L.prop("wooden_bucket_01", (1.45, 0.95, 0), rz=0.7, h=0.42)
    L.prop("wooden_stool_01", (-1.5, 1.35, 0), rz=0.3)
    L.prop("cement_bag", (-1.75, 0.85, 0), rz=0.5)
    L.prop("wooden_bowl_01", (0.02, 0.28, 0), h=0.1)
    L.prop("brass_pot_01", (0.05, 0.75, 0), h=0.3)
    photo.cable([(-3.0, 2.3, 2.05), (-0.6, 2.25, 1.9), (1.8, 2.3, 2.1)], 0.006, sag=0.12)
    photo.cloth("towel", (-0.45, 2.22, 1.78), "fabric_pattern_05", "8E3B2E", s=0.7)
    photo.tree((-3.4, 4.6, 0), 4.6, 0, rz=1.2, full=1)
    photo.tree((2.9, 5.0, 0), 5.2, 1, rz=3.1, full=1)
    # foreground: pots by the lens, soft
    pot_row(-1.45, -0.85, -1.05, 0.0, clay_old(), 2, 0.36, 21)
    pot_row(0.95, 1.45, -1.0, 0.0, clay_raw(), 2, 0.3, 22)
    rng = random.Random(6)                                # clay scraps, a water bowl and tools round the wheels
    for i in range(16):
        x = rng.choice((-1, 1)) * rng.uniform(0.66, 1.05); y = rng.uniform(-1.1, -0.2); r = rng.uniform(0.025, 0.06)
        kit.ball((x, y, r * 0.5), (r * 1.3, r, r * 0.65), clay_wet(), 12)
    lathe("waterbowl", [(0.0, 0.0), (0.10, 0.005), (0.16, 0.08), (0.14, 0.09), (0.09, 0.035), (0.0, 0.03)], clay_old(), loc=(-0.02, -0.86, 0))
    kit.cyl((-0.02, -0.86, 0.06), 0.125, 0.004, photo.plain("3A2A20", 0.05), 32)
    stick = L.surface("wood_table_001", 0.4, tint="9A6A3A", keep=0.4, coords="object", name="tool_wood")
    kit.cyl((0.42, -0.9, 0.02), 0.016, 0.34, stick, 10, (0, math.pi / 2, 0.5))
    kit.cube((-0.45, -0.95, 0.012), (0.24, 0.07, 0.022), stick, rz=-0.4)
    # the two wheels: Kaasu's lies under an indigo cloth, Velli's clay is rising in the open
    kz = wheel(-0.33, -0.32, F(5.3)); vz = wheel(0.33, -0.32, F(5.3))
    thrown_pot(0.33, -0.32, vz, F(0.3), F(4.8), s=0.6)
    kit.cyl((-0.33, -0.32, kz + 0.01), 0.20, 0.02, clay_wet(), 28)
    cover1 = cloth_cover((-0.33, -0.32, kz), 0.40, indigo_cloth())
    # Velli's salary day: a fat stack of five goes into the open pot
    for start in (F(0.45), F(3.35)):
        for i in range(5):
            c = coin((0.62, -0.3, 0.9), r=0.095, t=0.028)
            # from the front-right, low: the drop must never cross Velli's face, from the front or from above
            fly(c, start + i, (0.74, -0.70, 0.66 + 0.035 * i), (0.33, -0.33, vz + 0.30), n=11, arc=0.12, spin=(0.6 * i, 6.28, 0))
    # Kaasu: one little coin at a time slides under the cloth
    for j, t in enumerate((1.25, 2.0, 3.0, 3.65, 4.2, 4.65)):
        c = coin((-0.6, -0.2, 0.6), r=0.055, t=0.018)
        fly(c, F(t), (-0.74, -0.62, 0.52), (-0.40, -0.47, kz + 0.04), n=10, arc=0.12, spin=(9.0, 2.0, 1.0))
    k1 = kaasu(-0.68, 0.30)
    v1 = velli(0.66, 0.30)
    k1.pose(1, F(2.9), bob=0.6, lean=0.35); k1.pose(F(2.9), F(5.3), bob=0.9, point=0.35)
    v1.pose(1, F(2.9), bob=0.5, lean=-0.25); v1.pose(F(2.9), F(5.3), bob=0.6, wave=0.2)
    k1.mood("grin", 1); k1.mood("wink", F(1.35)); k1.mood("happy", F(2.4))
    v1.mood("smug", 1); v1.mood("grin", F(3.4))
    k1.finish(FRAMES); v1.finish(FRAMES)
    photo.air((0, 0.8, 1.2), (6, 4.5, 2.6), 0.008, motes=260)


# =================================================================== PLACE 2: the drying racks, noon, 30 June
with D.place("racks", exposure=-0.98):
    photo.light("afternoon", side=1, az=68, el=38, sky=1.15, ground="B08A62")
    ground("B68A62", "dirt", seed=8, litter=260)
    bamboo = L.surface("weathered_brown_planks", 0.5, tint="B89458", keep=0.3)
    # bamboo racks of raw pots, three shelves high, either side and behind
    for (cx, y, w, seed) in ((-1.55, 1.9, 1.7, 31), (1.55, 2.0, 1.7, 41), (0.0, 3.0, 1.9, 51)):
        for x in (cx - w / 2, cx, cx + w / 2):
            for dy in (-0.16, 0.16):
                kit.cyl((x, y + dy, 0.78), 0.028, 1.56, bamboo, 10)
        for i, z in enumerate((0.3, 0.86, 1.42)):
            for dy in (-0.13, 0.0, 0.13):
                kit.cyl((cx, y + dy, z), 0.024, w + 0.12, bamboo, 8, (0, math.pi / 2, 0))
            pot_row(cx - w / 2 + 0.06, cx + w / 2 - 0.06, y, z + 0.02, clay_raw(), 5, 0.32, seed + i)
    mud_wall(-5, 5, 4.6, 1.7, "yellow_plaster", "D0A46A", seed=9)
    photo.tree((-3.2, 6.0, 0), 5.0, 0, rz=0.4, full=1)
    photo.tree((0.6, 6.8, 0), 5.8, 1, rz=2.2, full=1)
    photo.tree((3.8, 5.8, 0), 4.6, 0, rz=4.0, full=1)
    # washing on a line, high behind
    photo.cable([(-3.4, 3.7, 2.45), (0, 3.75, 2.25), (3.4, 3.7, 2.45)], 0.008, sag=0.02)
    photo.cloth("line", (-1.45, 3.72, 2.3), "fabric_pattern_07", "9A3E35", s=0.62)
    photo.cloth("line", (1.6, 3.72, 2.32), "rough_linen", "2F5E74", s=0.55)
    pot_row(-1.9, -1.25, -0.2, 0.0, clay_raw(), 2, 0.4, 61)
    pot_row(1.25, 1.9, -0.15, 0.0, clay_raw(), 2, 0.36, 62)
    L.prop("plastic_crate_01", (1.35, 0.75, 0), rz=0.4)
    L.prop("wicker_basket_01", (-1.3, 0.7, 0), rz=0.2, s=1.4)
    pot_row(-0.75, -0.45, -1.15, 0.0, clay_old(), 1, 0.24, 63)
    # the half-year's money in two piles: every coin stands for the same amount
    plank = L.surface("wood_table_worn", 0.9, tint="8A6038", keep=0.4)
    kit.cube((0, -0.30, 0.05), (0.86, 0.38, 0.10), plank, bev=0.012)
    stack(-0.19, -0.30, [F(5.35) + 2 * i for i in range(8)], z0=0.10, seed=2)
    stack(0.19, -0.30, [F(5.35) + 2 * i for i in range(15)], z0=0.10, seed=3)
    # their two gullaks dry in the sun: Kaasu's still hidden
    for x in (-0.22, 0.22):
        kit.cyl((x, 0.78, 0.33), 0.08, 0.66, bamboo, 12)
        kit.cyl((x, 0.78, 0.665), 0.19, 0.035, plank, 24)
    gullak((0.22, 0.78, 0.68), 0.42, clay_raw())
    cloth_cover((-0.22, 0.78, 0.68), 0.38, indigo_cloth(), seed=6)
    k2 = kaasu(-0.76, 0.34)
    v2 = velli(0.76, 0.34)
    k2.pose(F(5.0), F(7.7), bob=0.3, lean=0.1); v2.pose(F(5.0), F(7.7), bob=1.0, cheer=0.45)
    k2.mood("worried", 1); v2.mood("smug", 1); v2.mood("grin", F(6.4)); k2.mood("determined", F(6.8))
    k2.finish(FRAMES); v2.finish(FRAMES)
    photo.air((0, 1.2, 1.3), (6, 5, 2.8), 0.004, motes=120)


# =================================================================== PLACE 3: the kiln at night, December
def kiln(cx, cy, R=0.95):
    brick = [L.surface("red_brick_03", 0.55, tint=t, keep=0.35, dirt=0.3, coords="world", name="kilnbrick" + t)
             for t in ("8A4330", "6E3426", "9A5438")]
    rng = random.Random(17)
    z, row = 0.06, 0
    while z < 1.62:
        rr = R if z < 0.8 else R * math.cos((z - 0.8) / 0.92 * math.pi / 2)
        if rr < 0.16:
            break
        n = max(6, int(2 * math.pi * rr / 0.24))
        for k in range(n):
            a = 2 * math.pi * (k + 0.5 * (row % 2)) / n
            x, y = cx + rr * math.cos(a), cy + rr * math.sin(a)
            # the mouth faces the camera: an arch
            if y < cy and abs(x - cx) < 0.40 and z < 0.46 + math.sqrt(max(0, 0.40 ** 2 - (x - cx) ** 2)) * 0.9:
                continue
            real.B.box((x, y, z), (2 * math.pi * rr / n * 0.93, 0.19, 0.105), brick[rng.randrange(3)], rz=a + math.pi / 2)
        z += 0.115; row += 1
    for k in range(13):                                   # the arch's own bricks
        a = math.pi * k / 12
        real.B.box((cx + 0.44 * math.cos(a), cy - R - 0.015, 0.46 + 0.40 * math.sin(a)), (0.19, 0.2, 0.105),
                   brick[(k * 2) % 3], rot=(0, -a, 0))
    for side in (-1, 1):
        for i in range(4):
            real.B.box((cx + side * 0.44, cy - R - 0.015, 0.06 + i * 0.115), (0.19, 0.2, 0.105), brick[i % 3])
    for i in range(5):
        real.B.box((cx + 0.22, cy + 0.25, 1.5 + i * 0.115), (0.34, 0.34, 0.11), brick[i % 3], rz=0.1 * (i % 2))
    real.B.flush("kiln")
    soot = photo.plain("0E0806", 0.95)
    kit.cube((cx, cy + 0.05, 0.6), (1.3, 0.1, 1.2), soot)
    # the fire: glowing coals and tongues of flame that flicker
    hot = kit.glow("FF7A1E", 9.0); core = kit.glow("FFC24A", 16.0); ember = kit.glow("E3420E", 4.0)
    for i in range(34):
        kit.ball((cx + rng.uniform(-0.36, 0.36), cy - R + rng.uniform(0.12, 0.5), rng.uniform(0.03, 0.09)),
                 rng.uniform(0.035, 0.07), ember if i % 2 else hot, 10)
    for i in range(11):
        x = cx - 0.3 + 0.06 * i + rng.uniform(-0.02, 0.02); h = rng.uniform(0.18, 0.42) * (1.2 - abs(i - 5) / 7)
        fl = lathe("flame", [(0.0, 0.0), (0.05, 0.05), (0.042, 0.13), (0.02, 0.27), (0.0, 0.38)], core if i % 3 == 0 else hot,
                   n=10, loc=(x, cy - R + 0.3 + 0.1 * (i % 2), 0.05))
        fl.visible_shadow = False
        ph = rng.uniform(0, 6.28)
        for f in range(F(7.2), F(13.2), 2):
            k = h / 0.38 * (1 + 0.28 * math.sin(f * 0.9 + ph) + 0.14 * math.sin(f * 2.1 + ph * 3))
            kit.key(fl, "scale", f, (1 + 0.15 * math.sin(f * 1.3 + ph), 1, k))
    lamp = kit._light("POINT", "kilnfire", 60, kit.rgb("FF8A2A")[:3])
    lamp.location = (cx, cy - R - 0.12, 0.42); lamp.data.shadow_soft_size = 0.22
    for f in range(F(7.2), F(13.2), 2):
        lamp.data.energy = 62 + 14 * math.sin(f * 0.71) + 9 * math.sin(f * 1.93 + 1)
        lamp.data.keyframe_insert("energy", frame=f)
    spark = kit.glow("FFB23A", 14.0)
    for i in range(26):                                   # sparks climbing out of the chimney
        o = kit.ball((0, 0, 0), 0.008, spark, 8); o.visible_shadow = False
        ph, dx, dy, sp = rng.random(), rng.uniform(-0.3, 0.3), rng.uniform(-0.2, 0.2), rng.uniform(0.55, 1.0)
        for f in range(F(7.2), F(13.2), 2):
            u = (f / 30 * sp + ph) % 1.0
            kit.key(o, "location", f, (cx + 0.22 + dx * u + 0.08 * math.sin(f * 0.2 + i), cy + 0.25 + dy * u, 2.1 + u * 1.5))
            kit.key(o, "scale", f, (0.008 * (1 - u * 0.8),) * 3)


with D.place("kiln", exposure=1.0):
    photo.LIGHTS["indigo_night"] = dict(photo.LIGHTS["dusk"], hue=(0.42, 0.6, 1.65))
    photo.light("indigo_night", side=-1, az=100, el=6, sky=1.35, ground="3A2C2C")
    ground("7A5038", seed=14, litter=220)
    kiln(0.12, 2.25)
    mud_wall(-5, 5, 4.2, 1.9, "worn_mossy_plasterwall", "8A6A5C", seed=15)
    wood = L.surface("weathered_brown_planks", 0.45, tint="7A5030", keep=0.5)
    rng = random.Random(23)
    for side, x0 in ((-1, -1.75), (1, 1.75)):             # firewood stacked either side
        for j in range(5):
            for i in range(5 - j // 2):
                kit.cyl((x0 + side * 0.04 * j + (i - 2) * 0.15 + 0.07 * (j % 2), 1.75, 0.07 + j * 0.13), rng.uniform(0.055, 0.075),
                        rng.uniform(0.55, 0.75), wood, 10, (math.pi / 2, 0, rng.uniform(-0.08, 0.08)))
    pot_row(-2.6, -1.3, 2.9, 0.0, clay_old(), 4, 0.46, 71)
    pot_row(1.4, 2.7, 2.8, 0.0, clay_fired(), 4, 0.44, 72)
    pot_row(1.15, 1.7, 0.75, 0.0, clay_fired(), 2, 0.34, 73)
    pot_row(-0.95, -0.6, -1.2, 0.0, clay_old(), 1, 0.22, 74)
    photo.cable([(-3.5, 3.2, 2.7), (0, 3.3, 2.45), (3.5, 3.2, 2.7)], 0.006, sag=0.05)
    for x in (-1.75, 1.8):
        photo.bulb((x, 3.0, 2.32 + 0.1), watts=5, r=0.035, cord=0.2)
    L.prop("Lantern_01", (1.0, 0.15, 0), h=0.34)
    photo.lamp((1.0, 0.08, 0.22), (0.3, -0.3, 0.2), watts=2.0, col="FFB060", angle=150, hood=None)
    photo.lamp((-2.6, -1.6, 2.6), (-0.3, 0.2, 0.4), watts=55, col="8FA6FF", angle=80, hood=None)     # moon-blue from the side
    photo.lamp((1.9, -1.9, 2.0), (0.2, 0.1, 0.5), watts=34, col="FFB468", angle=70, hood=None)       # the fire's warmth on their faces
    photo.tree((-3.6, 6.4, 0), 5.6, 1, rz=1.0, full=1)
    photo.tree((3.5, 6.6, 0), 5.0, 0, rz=2.6, full=1)
    # December: the two piles stand almost level; Velli adds the salary, Kaasu keeps adding day after day
    plank = L.surface("wood_table_worn", 0.9, tint="6A4628", keep=0.4)
    kit.cube((0, -0.30, 0.05), (0.86, 0.38, 0.10), plank, bev=0.012)
    stack(0.23, -0.30, [1] * 27 + [F(9.70), F(9.80), F(9.90)], z0=0.10, seed=3)
    stack(-0.23, -0.30, [1] * 28 + [F(10.35), F(10.75), F(11.15), F(11.55), F(11.95)], z0=0.10, seed=2)
    for j in range(16):                                   # his daily coins, one after another
        t = 9.90 + 0.135 * j
        c = coin((-0.8, -0.2, 0.9), r=0.06, t=0.018)
        fly(c, F(t), (-0.76, -0.05, 0.82), (-0.23, -0.31, 1.0 + 0.009 * j), n=9, arc=0.28, spin=(8.0, 3.0, 1.0))
    # the cloth comes off Kaasu's gullak: brimming, set low so no face is hidden
    kit.cyl((-1.04, -0.30, 0.04), 0.2, 0.08, plank, 20)
    gullak((-1.04, -0.30, 0.08), 0.37, clay_fired())
    rng = random.Random(29)
    for i in range(26):
        a = rng.uniform(0, 6.28); r = rng.uniform(0.02, 0.19)
        coin((-1.04 + r * math.cos(a), -0.30 + r * math.sin(a) * 0.7, 0.09 + rng.uniform(0, 0.04) * (i % 3)),
             (rng.uniform(-0.3, 0.3), rng.uniform(-0.3, 0.3), a), r=0.05, t=0.016)
    cov = cloth_cover((-1.04, -0.30, 0.08), 0.38, indigo_cloth(), seed=4)
    a = F(8.10)
    for k,(dx, dy, dz, rx, ry, sz) in enumerate(((0, 0, 0, 0, 0, 1), (-0.05, 0, 0.25, 0.1, -0.2, 1.05), (-0.22, 0.02, 0.62, 0.3, -0.7, 0.9),
                                                  (-0.55, 0.05, 0.92, 0.6, -1.4, 0.7), (-1.0, 0.1, 0.95, 1.0, -2.1, 0.55),
                                                  (-1.6, 0.15, 0.7, 1.5, -2.8, 0.5))):
        kit.key(cov, "location", a + 2 * k, (-1.04 + dx, -0.30 + dy, 0.08 + dz))
        kit.key(cov, "rotation_euler", a + 2 * k, (rx, ry, 0))
        kit.key(cov, "scale", a + 2 * k, (1, 1, sz))
    shown(cov, 1, a + 12)
    k3 = kaasu(-0.70, 0.40)
    v3 = velli(0.80, 0.40)
    k3.pose(F(7.35), F(9.7), bob=0.6, wave=0.7); k3.pose(F(9.7), F(13.2), bob=1.0, point=0.75)
    v3.pose(F(7.35), F(9.7), bob=0.4, lean=-0.2); v3.pose(F(9.7), F(10.5), bob=0.9, cheer=0.5); v3.pose(F(10.5), F(13.2), bob=0.2, lean=0.25)
    k3.mood("determined", 1); k3.mood("grin", F(8.15)); k3.mood("determined", F(9.75)); k3.mood("grin", F(11.1))
    v3.mood("smug", 1); v3.mood("shocked", F(8.35)); v3.mood("grin", F(9.75)); v3.mood("worried", F(10.7)); v3.mood("shocked", F(11.8))
    k3.finish(FRAMES); v3.finish(FRAMES)
    photo.smoke((0.34, 2.5, 2.1), F(6.8), F(13.0), every=6, life=45, r0=0.12, r1=0.6, rise=0.55, col="8A8290", density=0.55, seed=3)
    photo.air((0, 1.2, 1.2), (5, 4.4, 2.6), 0.014, col="FFC08A", motes=200)


# =================================================================== PLACE 4: the festival courtyard, 31 December
HIT_V, HIT_K = F(13.25), F(13.68)


def shards(cx, cy, z, s, f_hit, seed):
    """The painted gullak breaks into pieces that fly, tumble and come to rest."""
    prof = smooth_profile(GULLAK, 3)
    rng = random.Random(seed)
    N, M = 7, 3
    per = (len(prof) - 1) // M
    mats = (clay_fired(), photo.plain("1F7A4A", 0.6), photo.plain("EDE6D6", 0.7))
    for band in range(M):
        seg = prof[band * per: (band + 1) * per + 1 if band < M - 1 else len(prof)]
        for q in range(N):
            a0 = 2 * math.pi * (q + 0.3 * band) / N; a1 = a0 + 2 * math.pi / N
            zs = [p[1] for p in seg]; zc = (zs[0] + zs[-1]) / 2
            rc = sum(p[0] for p in seg) / len(seg)
            am = (a0 + a1) / 2
            c = Vector((rc * math.cos(am), rc * math.sin(am), zc))
            vs, fs = [], []
            for i, (r, zz) in enumerate(seg):
                for k in range(5):
                    a = a0 + (a1 - a0) * k / 4 + (0.09 * math.sin(i * 2.3 + q) if k in (0, 4) else 0)
                    vs.append(tuple((Vector((r * math.cos(a), r * math.sin(a), zz)) - c) * s))
            for i in range(len(seg) - 1):
                for k in range(4):
                    fs.append((i * 5 + k, i * 5 + k + 1, (i + 1) * 5 + k + 1, (i + 1) * 5 + k))
            me = bpy.data.meshes.new("shard"); me.from_pydata(vs, [], fs)
            me.materials.append(mats[1] if (band == 0 and q % 3 == 0) else mats[0])
            o = bpy.data.objects.new("shard", me); bpy.context.scene.collection.objects.link(o)
            md = o.modifiers.new("t", "SOLIDIFY"); md.thickness = 0.016
            start = Vector((cx, cy, z)) + c * s
            out = Vector((math.cos(am), math.sin(am), 0))
            v = out * rng.uniform(0.6, 1.3) + Vector((0, 0, rng.uniform(0.5, 1.8)))
            if out.y < -0.3:
                v.y *= 0.4                                # nothing flies into the lens
            spin = Vector((rng.uniform(-9, 9), rng.uniform(-9, 9), rng.uniform(-5, 5)))
            shown(o, f_hit)
            rest = 0.045
            landed = None
            for k in range(0, 34):
                t = k / FPS
                p = start + v * t + Vector((0, 0, -4.9 * t * t))
                if p.z <= rest and landed is None:
                    landed = (Vector((p.x, p.y, rest)), k)
                if landed:
                    p = landed[0] + Vector((v.x, v.y, 0)) * min(k - landed[1], 8) / FPS * 0.12
                    rot = (rng.choice((0.0, 0.0)) + 0.25 * math.sin(q * 3 + band), 0.3 * math.cos(q * 2), spin.z * landed[1] / FPS)
                else:
                    rot = tuple(spin * t)
                kit.key(o, "location", f_hit + k, p)
                kit.key(o, "rotation_euler", f_hit + k, rot)


def burst(cx, cy, z, f_hit, side, seed, n=26):
    """The coins that were inside pour out."""
    rng = random.Random(seed)
    for i in range(n):
        start = Vector((cx + rng.uniform(-0.08, 0.08), cy + rng.uniform(-0.08, 0.08), z + rng.uniform(0.05, 0.3)))
        v = Vector((side * rng.uniform(-0.2, 1.1), rng.uniform(-0.55, 0.35), rng.uniform(0.6, 2.4)))
        spin = Vector((rng.uniform(-14, 14), rng.uniform(-14, 14), rng.uniform(-4, 4)))
        o = coin(start, r=0.055, t=0.017)
        shown(o, f_hit)
        landed = None
        for k in range(0, 34):
            t = k / FPS
            p = start + v * t + Vector((0, 0, -4.9 * t * t))
            if p.z <= 0.012 + 0.002 * (i % 6) and landed is None:
                landed = (Vector((p.x, p.y, 0.012 + 0.002 * (i % 6))), k)
            rot = tuple(spin * t)
            if landed:
                p = landed[0]; rot = (0.04 * (i % 5), 0, spin.z * landed[1] / FPS)
            kit.key(o, "location", f_hit + k, p)
            kit.key(o, "rotation_euler", f_hit + k, rot)


def hammer(px, py, ztop, f_hit, side):
    """A wooden mallet that winds up and comes down on a pot."""
    wood = L.surface("wood_table_001", 0.5, tint="8A5A30", keep=0.4, coords="object", name="mallet_wood")
    piv = kit.empty((px + side * 0.36, py - 0.05, ztop - 0.03), "mallet")     # short, low swings: no face is crossed
    a = kit.cyl((0, 0, 0), 0.022, 0.36, wood, 12, (0, math.pi / 2, 0)); a.parent = piv; a.location = (-side * 0.18, 0, 0)
    h = kit.cyl((0, 0, 0), 0.075, 0.2, wood, 20, bev=0.016); h.parent = piv; h.location = (-side * 0.36, 0, 0.055)
    for df, ang in ((-10, 0.2), (-4, 0.75), (0, 0.0), (3, 0.2), (6, 0.05)):
        kit.key(piv, "rotation_euler", f_hit + df, (0, side * ang, 0))
    shown(piv, f_hit - 9, f_hit + 6)


def garland(x0, x1, y, z, sag, seed, beads=None):
    rng = random.Random(seed)
    cols = [photo.plain("E0620C", 0.75), photo.plain("F09010", 0.75), photo.plain("C2440A", 0.75)]
    n = beads or int((x1 - x0) / 0.052)
    for i in range(n + 1):
        u = i / n
        p = (x0 + (x1 - x0) * u, y + rng.uniform(-0.008, 0.008), z - sag * 4 * u * (1 - u))
        real.B.ball(p, rng.uniform(0.028, 0.038), cols[(i // 4) % 3], sub=2)


with D.place("courtyard", exposure=-0.48):
    photo.light("golden", side=1, az=84, el=24, sky=1.4, ground="B08060")      # from the side: no pile shades a face
    ground("B06A48", "red_sandstone_tiles", seed=19, litter=90)
    wall = L.surface("painted_plaster_wall", 2.4, tint="DCCFB4", keep=0.3, dirt=0.45)
    kit.cube((0, 2.7, 1.5), (9, 0.24, 3.0), wall)
    teal = L.surface("wood_peeling_paint_weathered", 1.1, tint="1F6E66", keep=0.4)
    kit.cube((0.0, 2.56, 0.95), (0.96, 0.08, 1.9), teal)
    kit.cube((0.0, 2.52, 0.95), (0.03, 0.04, 1.86), photo.plain("12302C", 0.8))
    for x in (-0.24, 0.24):
        for z in (0.45, 1.35):
            kit.cube((x, 2.50, z), (0.3, 0.04, 0.55), teal, bev=0.02)
    for x in (-0.57, 0.57):
        kit.cube((x, 2.54, 0.98), (0.14, 0.14, 1.98), L.surface("red_brick_03", 0.8))
    kit.cube((0, 2.54, 2.02), (1.3, 0.16, 0.14), L.surface("red_brick_03", 0.8))
    for sx in (-1.6, 1.6):                                # windows with shutters
        kit.cube((sx, 2.55, 1.35), (0.66, 0.08, 0.8), photo.plain("17120E", 0.9))
        for d in (-0.46, 0.46):
            kit.cube((sx + d, 2.52, 1.35), (0.3, 0.05, 0.84), teal)
        for d in (-0.2, 0.0, 0.2):
            kit.cyl((sx + d, 2.50, 1.35), 0.012, 0.8, photo.plain("2A2624", 0.5, 0.6), 8)
        kit.cube((sx, 2.5, 0.91), (0.8, 0.14, 0.06), wall)
    photo.stains(-3.5, 3.5, 2.575, 1.0, 2.9, n=9, seed=20, strength=0.25)
    garland(-0.68, 0.68, 2.44, 2.14, 0.14, 1)
    for x in (-0.66, 0.66):
        for i in range(17):
            real.B.ball((x, 2.44, 2.1 - i * 0.055), 0.03, photo.plain("E0620C" if i % 4 else "F2E9D8", 0.75), sub=2)
    for x0, x1 in ((-2.9, -1.45), (-1.45, -0.02), (0.02, 1.45), (1.45, 2.9)):
        garland(x0, x1, 2.42, 2.55, 0.26, int(x0 * 10) + 40)
    leaf = photo.plain("2E6B22", 0.6)
    for i in range(19):
        real.B.box((-0.6 + i * 0.067, 2.43, 1.98 - 0.02 * (i % 2)), (0.045, 0.008, 0.12), leaf, rot=(0, 0.25 * (-1) ** i, 0))
    real.B.flush("flowers")
    # rangoli on the floor, in front of the chowki: rings of powder petals round a flower
    for n, dist, sx, sy, cols, z, turn in ((12, 0.46, 0.15, 0.068, ("C9305C", "E58A16"), 0.002, 0.0),
                                           (8, 0.27, 0.17, 0.072, ("1F8A55", "EDE6D6"), 0.004, 0.39),
                                           (6, 0.12, 0.10, 0.050, ("E58A16", "7A2E8A"), 0.006, 0.0)):
        for k in range(n):
            a = 2 * math.pi * k / n + turn
            o = kit.cyl((dist * math.cos(a), -0.66 + dist * math.sin(a), z), 1.0, 0.002, photo.plain(cols[k % 2], 0.95), 28)
            o.scale = (sx, sy, 1); o.rotation_euler.z = a
    kit.cyl((0, -0.66, 0.008), 0.07, 0.002, photo.plain("EDE6D6", 0.95), 28)
    for k in range(12):
        a = 2 * math.pi * k / 12
        kit.cyl((0.66 * math.cos(a), -0.66 + 0.66 * math.sin(a), 0.004), 0.05, 0.002, photo.plain("EDE6D6" if k % 2 else "C9305C", 0.95), 20)
    for k in range(10):                                   # diyas round the rangoli's edge
        a = 2 * math.pi * (k + 0.5) / 10
        if math.sin(a) > 0.8:
            continue
        x, y = 0.80 * math.cos(a), -0.62 + 0.72 * math.sin(a)
        lathe("diya", [(0.0, 0.0), (0.035, 0.004), (0.055, 0.03), (0.048, 0.034), (0.02, 0.02), (0.0, 0.02)], clay_old(), n=20, loc=(x, y, 0))
        fl = lathe("dflame", [(0.0, 0.0), (0.011, 0.012), (0.0, 0.05)], kit.glow("FFB23A", 12.0), n=8, loc=(x + 0.02, y, 0.03))
        fl.visible_shadow = False
    pot_row(-2.5, -1.25, 1.9, 0.0, clay_fired(), 4, 0.48, 81)
    pot_row(1.3, 2.5, 1.85, 0.0, clay_fired(), 4, 0.44, 82)
    L.prop("planter_pot_clay", (-1.3, 1.1, 0))
    L.prop("potted_plant_02", (-1.55, 1.35, 0), h=0.9)
    L.prop("potted_plant_02", (1.55, 1.3, 0), rz=2.0, h=0.82)
    L.prop("brass_vase_02", (1.15, 0.9, 0))
    L.prop("brass_pot_01", (-1.12, 0.62, 0))
    pot_row(-1.0, -0.7, -1.35, 0.0, clay_old(), 1, 0.24, 83)
    dress.overhead(-2.6, 2.6, 1.6, 2.92, "bunting", sag=0.3, seed=12)
    dress.flush("courtbunting")
    photo.tree((-3.4, 4.8, 0), 5.4, 1, rz=0.8, full=1)
    photo.tree((3.2, 5.1, 0), 5.8, 0, rz=2.9, full=1)
    # the chowki with both gullaks, painted for the day
    plank = L.surface("wood_table_worn", 0.8, tint="8E5A32", keep=0.4)
    kit.cube((0, -0.22, 0.245), (0.98, 0.42, 0.05), plank, bev=0.012)
    for x in (-0.43, 0.43):
        for y in (-0.38, -0.06):
            kit.cube((x, y, 0.11), (0.06, 0.06, 0.22), plank)
    for x, hit, sd, sp in ((0.24, HIT_V, 1, 33), (-0.24, HIT_K, -1, 34)):
        g = gullak((x, -0.22, 0.27), 0.40, clay_fired()); painted(g)
        shown(g, 1, hit)
        shards(x, -0.22, 0.27, 0.40, hit, sp)
        burst(x, -0.22, 0.30, hit, sd, sp + 10, 24 if sd > 0 else 28)
        hammer(x, -0.22, 0.70, hit, sd)
    # the year's money, stacked where each pot stood
    stack(0.20, -0.22, [HIT_V + 2 + i // 2 for i in range(30)], z0=0.27, seed=3, r=0.10, t=0.024)
    stack(-0.20, -0.22, [HIT_K + 2 + i // 2 for i in range(33)], z0=0.27, seed=2, r=0.10, t=0.024)
    k4 = kaasu(-0.76, 0.30)
    v4 = velli(0.76, 0.30)
    k4.pose(F(12.6), F(14.3), bob=0.7, lean=0.3); k4.pose(F(14.3), FRAMES, bob=1.0, cheer=1.0)
    v4.pose(F(12.6), F(14.3), bob=0.4, lean=-0.3); v4.pose(F(14.3), FRAMES, bob=0.3, lean=0.15)
    k4.mood("determined", 1); k4.mood("shocked", HIT_V); k4.mood("grin", F(14.15)); k4.mood("wink", F(16.6))
    v4.mood("smug", 1); v4.mood("happy", HIT_V + 2); v4.mood("shocked", F(14.15)); v4.mood("sad", F(15.6))
    k4.hop(F(14.4), 0.45); k4.hop(F(15.5), 0.3)
    k4.finish(FRAMES); v4.finish(FRAMES)
    photo.air((0, 0.8, 1.2), (6, 4, 2.6), 0.006, motes=220)


# ---------------------------------------------------------------- the shots
D.shot(0.0, 2.9, "wheels", k1, size="medium", open="rise", move="truck_right", amount=0.28, lens=31,
       pos=(0.0, -3.85, 1.52), look=(0.0, 0.0, 1.12), note="hook: two wheels, both choices")
D.shot(2.9, 5.1, "wheels", k1, size="full", angle="high", move="arc_left", amount=0.7, lens=35,
       pos=(0.0, -3.25, 3.3), look=(0.0, -0.05, 0.84), note="from above: coins drop into two wheels; pick a side")
D.shot(5.1, 7.5, "racks", v2, size="medium", move="crane_up", amount=0.45, lens=32, into="whip_right",
       pos=(0.0, -4.1, 1.45), look=(0.0, 0.1, 1.22), note="30 June: two piles, Velli far ahead")
D.shot(7.5, 9.65, "kiln", k3, size="close", angle="low", move="arc_right", amount=0.6, lens=31, into="push",
       pos=(-1.2, -3.45, 0.68), look=(-0.34, 0.05, 1.04), note="re-hook: the cloth comes off")
D.shot(9.65, 12.9, "kiln", v3, size="wide", move="crane_up", amount=0.55, lens=32,
       pos=(0.0, -4.05, 1.6), look=(0.0, 0.1, 1.34), note="December: the piles race")
D.shot(12.9, 14.15, "courtyard", k4, size="close", angle="high", move="dolly_in", amount=0.45, lens=35, into="defocus",
       pos=(0.0, -3.95, 1.68), look=(0.0, -0.1, 0.98), note="the hammer: both gullaks crack")
D.shot(14.15, DUR, "courtyard", k4, size="medium", move="dolly_out", amount=0.35, lens=32,
       pos=(0.0, -3.9, 1.38), look=(0.0, 0.05, 1.22), note="the answer: Kaasu's pile is taller")
D.flash(HIT_V / FPS, 0.5)
D.flash(14.2, 0.8)
_install = D._install_fx


def _sharp_opening():
    """Frame 1 must show both coins clearly: no radial blast blur on the opening bang."""
    D.fx = [x for x in D.fx if x[0] != "blast"]
    # the first hit is a glint, not a full bang: Velli's silver face must not burn out on frame 1
    D.fx = [(x[0], x[1], x[2], x[3] * 0.4) if x[0] == "hit" and x[1] <= 2 else x for x in D.fx]
    _install()


D._install_fx = _sharp_opening
D.finish()

# ---------------------------------------------------------------- text
ov = Overlay(S)
# the choices: Kaasu on the left, Velli on the right, as they stand
ov.text("Same ₹30,000 salary", "line", 1, F(2.9), y=0.15, hi="₹30,000", maxw=0.84)
ov.text("Kaasu saves", "label", 1, F(5.05), y=0.235, x=-0.235, maxw=0.39)
ov.text("₹1, ₹2, ₹3…", "line", 1, F(5.05), y=0.30, x=-0.235, maxw=0.39, color="gold")
ov.text("day by day", "label", 1, F(5.05), y=0.36, x=-0.235, maxw=0.39)
ov.text("Velli saves", "label", 1, F(5.05), y=0.235, x=0.235, maxw=0.39)
ov.text("₹5,000", "line", 1, F(5.05), y=0.30, x=0.235, maxw=0.39, color="gold")
ov.text("a month", "label", 1, F(5.05), y=0.36, x=0.235, maxw=0.39)
ov.text("Who wins by 31 Dec?", "line", F(2.95), F(5.05), y=0.15, hi="31 Dec?", maxw=0.84, pop="slam")

ov.text("30 June", "line", F(5.25), F(7.45), y=0.17)
ov.text("Kaasu", "label", F(5.45), F(7.45), y=0.26, x=-0.235, maxw=0.39)
ov.text("₹16,471", "line", F(5.45), F(7.45), y=0.33, x=-0.235, maxw=0.39, color="gold")
ov.text("Velli", "label", F(5.85), F(7.45), y=0.26, x=0.235, maxw=0.39)
ov.text("₹30,000", "line", F(5.85), F(7.45), y=0.33, x=0.235, maxw=0.39, color="gold")

ov.text("December alone,", "line", F(7.55), F(12.85), y=0.16, maxw=0.84)
ov.text("Kaasu saves", "line", F(8.2), F(12.85), y=0.245, maxw=0.82)
ov.text("₹10,850", "hero", F(10.0), F(12.85), y=0.345, color="gold", maxw=0.8, pop="slam")

ov.text("31 December", "line", F(12.95), F(14.15), y=0.16)
ov.text("Velli", "label", HIT_V + 2, F(17.9), y=0.335, x=0.235, maxw=0.39)
ov.text("₹60,000", "line", HIT_V + 2, F(17.9), y=0.40, x=0.235, maxw=0.39)
ov.text("Kaasu", "label", HIT_K + 2, F(17.9), y=0.335, x=-0.235, maxw=0.39)
ov.text("₹66,795", "line", HIT_K + 2, F(17.9), y=0.40, x=-0.235, maxw=0.39, color="gold")
ov.text("Kaasu wins by", "line", F(14.2), F(17.9), y=0.15, maxw=0.84, pop="slam")
ov.text("₹6,795!", "hero", F(14.4), F(17.9), y=0.243, color="gold", maxw=0.8, pop="slam")

render.run(S, ov, render.cli())
