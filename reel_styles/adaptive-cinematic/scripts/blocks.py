"""A block-game world: the look of build-it-yourself 3D games, from original parts (no logo, interface, avatar or map of any real game).

    import blocks as W
    W.ground((-30, 30, -10, 70)); W.road((0, -10), (0, 70)); W.house((-9, 14), rz=1.57, wall="F2C879", roof="C2503F")
    W.tree((5, 9)); W.car((2, 20), col="3A86C8"); W.lamp((3.4, 6)); W.clouds(); W.hills(); W.flush()

Everything is on a half-metre grid with crisp soft-edged boxes and clear colours. Call flush() once per place, at the end of
its `with D.place(...)` block: all parts of one colour become one object, so thousands of blocks build and render fast.
Light it with photo.light("noon" or "afternoon" or "golden") and people it with actor.Actor(body="block").
"""
import math, random
import bpy
from mathutils import Matrix, Vector
import kit
from real import Batch

B = Batch()
GRASS, DIRT, STONE, SAND, WOOD, LEAF = "6CC04A", "9A6B43", "A7AEB8", "F0DDA0", "A9713F", "3FA34D"


def paint(col, rough=0.45):
    """Smooth coloured plastic."""
    return kit.mat(col, rough)


def shade(col, k):
    return "".join(f"{max(0, min(255, round(int(col[i:i + 2], 16) * k))):02X}" for i in (0, 2, 4))


def box(loc, size, col, bev=0.02, rz=0.0, glow=0.0):
    """One block; loc is the middle of its bottom. glow: a lit lamp or screen."""
    m = kit.glow(col, glow) if glow else paint(col) if isinstance(col, str) else col
    B.box((loc[0], loc[1], loc[2] + size[2] / 2), size, m, bev=min(bev, min(size) * .25), rz=rz)


def flush(name="blocks"):
    B.flush(name)


class at:
    """`with at((x, y, z), rz):` everything inside is built round that point and turned."""
    def __init__(self, loc, rz=0.0):
        self.M = Matrix.Translation(Vector((loc[0], loc[1], loc[2] if len(loc) > 2 else 0))) @ Matrix.Rotation(rz, 4, "Z"); self.rz = rz

    def __enter__(self):
        self.old = B.box, B.cyl, B.ball; bx, cy, ba = self.old; M, rz = self.M, self.rz
        B.box = lambda loc, size, m, bev=0.0, rz=0.0, rot=None, _r=rz: bx(M @ Vector(loc), size, m, bev=bev, rz=rz + _r) if rot is None else bx(M @ Vector(loc), size, m, bev=bev, rot=(rot[0], rot[1], rot[2] + _r))
        B.cyl = lambda loc, *a, **k: cy(M @ Vector(loc), *a, **k); B.ball = lambda loc, *a, **k: ba(M @ Vector(loc), *a, **k)

    def __exit__(self, *_):
        B.box, B.cyl, B.ball = self.old


def ground(area, col=GRASS, tile=2.0, z=0.0, deep=.5, seed=1, keep=()):
    """A floor of big tiles in close shades (checkered like a baseplate), each with its own soft edge. keep: (x0, x1, y0, y1) holes for
    roads or water."""
    rng = random.Random(seed); x0, x1, y0, y1 = area
    for i in range(math.ceil((x1 - x0) / tile)):
        for j in range(math.ceil((y1 - y0) / tile)):
            x, y = x0 + (i + .5) * tile, y0 + (j + .5) * tile
            if not any(a < x < b and c < y < d for a, b, c, d in keep):
                box((x, y, z - deep), (tile - .012, tile - .012, deep), shade(col, (1.0 if (i + j) % 2 else .95) * rng.choice((1, 1, 1.025))), .03)
    q = kit.cube(((x0 + x1) / 2, (y0 + y1) / 2, z - deep - .3), (x1 - x0 + 900, y1 - y0 + 900, .5), paint(shade(col, .88)))
    q.name = "far_ground"


def path(a, b, width=2.0, col=SAND, z=.03, slab=1.0, seed=2):
    """Slabs from a to b."""
    _strip(a, b, width, col, z, slab, seed)


def _strip(a, b, width, col, z, slab, seed, gap=.03):
    rng = random.Random(seed); a, b = Vector((*a[:2], 0)), Vector((*b[:2], 0)); d = b - a; rz = math.atan2(-d.x, d.y); n = max(1, round(d.length / slab)); k = max(1, round(width / slab))
    side = Vector((math.cos(rz), math.sin(rz), 0))
    for i in range(n):
        for j in range(k):
            p = a + d * ((i + .5) / n) + side * ((j + .5) / k - .5) * width
            box((p.x, p.y, z - .1), (width / k - gap, d.length / n - gap, .1 + rng.choice((0, 0, .006))), shade(col, rng.choice((1, .97, 1.03))), .015, rz)


def road(a, b, width=6.0, col="5B606B", walk="D5D8DE"):
    """Tarmac with a dashed line and raised pavements on both sides."""
    va, vb = Vector((*a[:2], 0)), Vector((*b[:2], 0)); d = vb - va; rz = math.atan2(-d.x, d.y); side = Vector((math.cos(rz), math.sin(rz), 0)); mid = (va + vb) / 2
    box((mid.x, mid.y, -.08), (width, d.length, .11), col, .01, rz)
    for i in range(int(d.length / 3)):
        p = va + d.normalized() * (3 * i + 1.2); box((p.x, p.y, 0), (.18, 1.4, .04), "F7F3E3", .004, rz)
    for s in (-1, 1):
        p = side * s * (width / 2 + .75); _strip(va + p, vb + p, 1.5, walk, .16, 1.5, 5 + s)
        e = side * s * (width / 2 + .06) + mid; box((e.x, e.y, -.05), (.14, d.length, .22), shade(walk, .86), .015, rz)


def crossing(y, width=6.0, x=0.0, n=8):
    """White stripes across a road that runs along y."""
    for i in range(n):
        box((x + ((i + .5) / n - .5) * width * .94, y, 0), (width / n * .55, 2.2, .042), "F7F3E3", .004)


def tree(loc, h=4.5, col=LEAF, kind="round", seed=None):
    """kind: round (stacked cubes of leaves), pine (stepped cone), palm."""
    rng = random.Random(repr((loc, seed))); x, y = loc[:2]; z = loc[2] if len(loc) > 2 else 0; t = .09 * h + .06
    if kind == "pine":
        box((x, y, z), (t, t, h * .3), WOOD)
        for i in range(6):
            s = h * .5 * (1 - i / 6.6); box((x, y, z + h * (.2 + .13 * i)), (s, s, h * .125), shade(col, .8 + .06 * i), .04, rng.uniform(-.1, .1))
        return
    if kind == "palm":
        px = 0.0
        for i in range(7):
            box((x + px, y, z + h * i / 8), (t * .8, t * .8, h / 8 + .02), shade("C49A63", 1 - .06 * (i % 2)), .02); px += .05 * i * .5
        for k in range(8):
            a = k * math.tau / 8
            for i in range(4):
                r = .35 + .42 * i; box((x + px + math.cos(a) * r, y + math.sin(a) * r, z + h * .9 - .13 * i * i), (.46, .34 - .05 * i, .09), shade(col, 1.1 - .05 * (k % 2)), .02, a)
        return
    for i in range(3):
        box((x, y, z + h * .15 * i), (t * (1.1 - .08 * i),) * 2 + (h * .15 + .02,), shade(WOOD, 1 - .07 * (i % 2)))
    c = h * .115; R = h * .33; z0 = z + h * .66                  # a crown of small leaf blocks, loose at the edge
    n = math.ceil(R / c)
    for i in range(-n, n + 1):
        for j in range(-n, n + 1):
            for k in range(-n, n + 1):
                q = math.sqrt(i * i + j * j + (k * 1.12) ** 2) * c / R
                if .55 < q < rng.uniform(.82, 1.12):
                    s = c * rng.uniform(1.0, 1.22); box((x + i * c, y + j * c, z0 + k * c - s / 2), (s, s, s), shade(col, rng.choice((.84, .93, 1.0, 1.08)) + .05 * k / n), .03)


def bush(loc, r=.5, col=LEAF, flower=None):
    rng = random.Random(repr(loc)); x, y = loc[:2]; z = loc[2] if len(loc) > 2 else 0
    for _ in range(6):
        s = r * rng.uniform(.6, 1.1); p = (x + rng.uniform(-.6, .6) * r, y + rng.uniform(-.6, .6) * r, z); box(p, (s, s, s * rng.uniform(.8, 1.2)), shade(col, rng.uniform(.85, 1.12)), .04)
        if flower:
            box((p[0], p[1] - s * .5, z + s * .5), (.09, .06, .09), flower, .01)


def flowers(area, n=40, cols=("FF6B8B", "FFD23F", "FFFFFF", "9B6BFF"), seed=1, keep=()):
    rng = random.Random(seed); x0, x1, y0, y1 = area
    for _ in range(n):
        x, y = rng.uniform(x0, x1), rng.uniform(y0, y1)
        if any(a < x < b and c < y < d for a, b, c, d in keep):
            continue
        h = rng.uniform(.14, .3); c = rng.choice(cols); box((x, y, 0), (.03, .03, h), "3F8F3F", .004)
        for dx, dz in ((0, .06), (.06, 0), (-.06, 0), (0, -.06)):
            box((x + dx, y, h + dz - .03), (.06, .05, .06), c, .008)
        box((x, y - .012, h - .025), (.05, .05, .05), "FFF1B0", .006)


def house(loc, rz=0.0, w=7.0, d=6.0, floors=2, wall="F2C879", roof="C2503F", trim="FFFFFF", door="3C7A9E", lit=False, seed=1, shop=None, awning=("E8503A", "FFFFFF")):
    """A detailed house (or a shop: shop="FFD23F" is the colour of its blank sign board); its front faces -y before rz."""
    rng = random.Random(seed); H = 2.8; glass = "FFE2A0" if lit else "8FD0EE"
    with at(loc, rz):
        box((0, d / 2, 0), (w + .3, d + .3, .3), shade(STONE, .92))
        top = .3 + floors * H
        for k in range(int((top - .3) / .4)):                       # courses of planks: a wall is never one plain box
            box((0, d / 2, .3 + .4 * k), (w - .02 * (k % 2), d - .02 * (k % 2), .392), shade(wall, .97 if k % 2 else 1.02), .018)
        for sx in (-1, 1):
            for yy in (0, d):
                box((sx * w / 2, yy, .3), (.26, .26, top - .3), trim, .02)
        for fl in range(1, floors + 1):
            box((0, d / 2, .3 + fl * H - .1), (w + .24, d + .24, .16), trim, .02)
        bays = max(2, int(w / 2.2))
        for fl in range(floors):
            for i in range(bays):
                x = (i + .5) / bays * w - w / 2; z = .3 + fl * H
                if fl == 0 and (shop or i == bays // 2):
                    continue
                _window(x, -.02, z + .85, glass, trim, lit and rng.random() < .8, rng.random() < .7)
            for sx in (-1, 1):
                for yy in (d * .3, d * .7):
                    box((sx * (w / 2 + .02), yy, .3 + fl * H + .85), (.1, 1.1, 1.2), trim); box((sx * (w / 2 + .05), yy, .3 + fl * H + .95), (.1, .9, 1.0), glass, .01, glow=1.6 if lit else 0)
        dx = (bays // 2 + .5) / bays * w - w / 2
        if shop:
            box((-w * .14, -.03, .55), (w * .62, .12, 1.75), trim); box((-w * .14, -.07, .65), (w * .58, .1, 1.55), glass, .01, glow=1.8 if lit else 0)
            for i in range(9):
                box((-w * .14 + (i / 8 - .5) * w * .5, -.16, .62), (.26, .16, rng.uniform(.25, .7)), rng.choice(("FF6B6B", "FFD23F", "4ECDC4", "9B6BFF", "FF9F43", "7BD389")), .015)
            dx = w * .33; n = 14
            for i in range(n):
                for k in range(3):
                    box(((i + .5) / n * w - w / 2, -.28 - .34 * k, 2.62 - .16 * k), (w / n - .008, .36, .08), awning[i % 2], .012)
            box((0, -.12, 2.86), (w * .86, .2, .82), shop, .04); box((0, -.2, 2.96), (w * .78, .1, .62), shade(shop, .86), .02)
        box((dx, -.05, .3), (1.25, .16, 2.25), trim); box((dx, -.1, .3), (1.0, .14, 2.08), door, .02); box((dx, -.16, 1.35), (.62, .08, .7), glass, .01)
        box((dx + .36, -.2, 1.1), (.08, .1, .08), "FFD23F", .01)
        for i in range(2):
            box((dx, -.35 - .32 * (1 - i), 0), (1.7, .5 + .3 * (1 - i), .15 * (i + 1)), shade(STONE, 1.05))
        n = 6
        for i in range(n):                                          # a stepped roof
            k = 1 - i / n; box((0, d / 2, top + .3 * i), (w + .7, (d + .9) * k, .3), shade(roof, 1.0 if i % 2 else .93), .03)
        box((w * .28, d * .62, top + .6), (.7, .7, 1.9), "B5654A"); box((w * .28, d * .62, top + 2.5), (.86, .86, .16), shade(STONE, .9))
        for sx in (-1, 1):
            bush((sx * w * .36, -.55, 0), .42, flower="FF6B8B" if sx < 0 else "FFD23F")


def _window(x, y, z, glass, trim, lit, box_):
    box((x, y, z), (1.2, .14, 1.35), trim); box((x, y - .04, z + .1), (1.0, .1, 1.15), glass, .01, glow=1.6 if lit else 0)
    box((x, y - .08, z + .1), (.06, .1, 1.15), trim, .008); box((x, y - .08, z + .62), (1.0, .1, .06), trim, .008); box((x, y - .12, z - .08), (1.4, .3, .1), trim, .015)
    if box_:
        box((x, y - .2, z), (1.2, .24, .2), WOOD, .015)
        for i in range(6):
            box((x - .5 + .2 * i, y - .2, z + .2), (.13, .13, .14 + .05 * (i % 3)), ("FF6B8B", "FFD23F", "FFFFFF")[i % 3], .012)


def fence(a, b, col="FFFFFF", h=.9):
    va, vb = Vector((*a[:2], 0)), Vector((*b[:2], 0)); d = vb - va; rz = math.atan2(d.y, d.x); n = max(2, int(d.length / .32))
    for i in range(n + 1):
        p = va + d * (i / n); box((p.x, p.y, 0), (.14, .06, h * (1 if i % 2 else .93)), col, .015, rz)
    m = (va + vb) / 2
    for z in (.3, .62):
        box((m.x, m.y, z * h / .9), (d.length, .1, .09), shade(col, .93), .01, rz)


def lamp(loc, h=3.4, on=False):
    x, y = loc[:2]; box((x, y, 0), (.34, .34, .25), "4A5160"); box((x, y, .25), (.13, .13, h - .25), "5B6373", .015); box((x, y, h), (.5, .5, .1), "4A5160")
    box((x, y, h + .1), (.36, .36, .4), "FFF0B8", .03, glow=12.0 if on else 0); box((x, y, h + .5), (.54, .54, .12), "4A5160")
    if on:
        o = kit._light("POINT", "block_lamp", 140, kit.rgb("FFD48A")[:3]); o.data.shadow_soft_size = .22; o.location = (x, y, h - .12)


def bench(loc, rz=0.0, col="D98E4A"):
    with at(loc, rz):
        for i in range(3):
            box((0, -.17 + .17 * i, .42), (1.6, .15, .06), col, .012)
        for i in range(2):
            box((0, .27, .62 + .2 * i), (1.6, .06, .15), col, .012)
        for sx in (-.65, .65):
            box((sx, 0, 0), (.1, .5, .42), "4A5160"); box((sx, .24, .42), (.1, .08, .5), "4A5160")


def car(loc, rz=0.0, col="E8503A", kind="car"):
    """Returns its root, to keyframe .location (a car is its own objects, not part of flush). kind: car, van, truck."""
    before = set(bpy.data.objects); mine, B2 = B.box, Batch(); g = globals(); old = g["B"]; g["B"] = B2; dark, glass = "2B2F38", "BFE6F5"; L_ = {"car": 3.6, "van": 4.2, "truck": 5.2}[kind]
    box((0, 0, .32), (1.75, L_, .55), col, .06); box((0, 0, .28), (1.8, L_ * .97, .12), dark, .02)
    ch, cl, cy = {"car": (.62, L_ * .52, .12), "van": (1.0, L_ * .78, .32), "truck": (.95, L_ * .28, -L_ * .3)}[kind]
    box((0, cy, .87), (1.55, cl, ch), col if kind != "car" else shade(col, 1.04), .06); box((0, cy, .95), (1.6, cl * .82, ch * .62), glass, .02); box((0, cy, .95), (1.36, cl * 1.02, ch * .62), glass, .02)
    if kind == "truck":
        box((0, L_ * .17, .87), (1.85, L_ * .62, 1.5), "F4F1EA", .05)
    for sx in (-1, 1):
        box((sx * .6, -L_ / 2 - .01, .58), (.34, .08, .18), "FFF3C4", .02); box((sx * .6, L_ / 2 + .01, .58), (.34, .08, .16), "E0322F", .02)
        box((sx * .92, cy - cl * .5, .95), (.14, .1, .14), dark, .02)
        for yy in (-L_ * .31, L_ * .31):
            B2.cyl((sx * .82, yy, .34), .34, .26, paint(dark, .8), 18, rot=(0, math.pi / 2, 0)); B2.cyl((sx * .93, yy, .34), .17, .08, paint("DADFE6"), 14, rot=(0, math.pi / 2, 0))
    box((0, -L_ / 2 - .03, .40), (1.0, .06, .13), "F7F3E3", .01); box((0, -L_ / 2 - .02, .30), (1.7, .12, .14), dark, .03); box((0, L_ / 2 + .02, .30), (1.7, .12, .14), dark, .03)
    B2.flush("car"); g["B"] = old
    return kit.group([o for o in bpy.data.objects if o not in before], (*loc[:2], loc[2] if len(loc) > 2 else .03), rz, "car")


def stairs(loc, n=6, w=2.0, rise=.3, run=.4, rz=0.0, col=STONE):
    with at(loc, rz):
        for i in range(n):
            box((0, run * (i + .5), 0), (w, run - .01, rise * (i + 1)), shade(col, 1 if i % 2 else .95), .02)


def platforms(points, size=(2.4, 2.4, .5), cols=("FF6B6B", "FFD23F", "4ECDC4", "9B6BFF", "FF9F43"), glow_edge=False):
    """Floating blocks to jump on: an obstacle course through these (x, y, z) points."""
    for i, p in enumerate(points):
        c = cols[i % len(cols)]; box(p, size, c, .05); box((p[0], p[1], p[2] - .22), (size[0] * .8, size[1] * .8, .22), shade(c, .7), .04)
        box((p[0], p[1], p[2] + size[2]), (size[0] * .84, size[1] * .84, .05), shade(c, 1.15), .02)
        if glow_edge:
            box((p[0], p[1], p[2] + size[2] * .4), (size[0] + .05, size[1] + .05, .08), shade(c, 1.4), .01, glow=5)


def coin(loc, r=.3):
    """A spinning pickup; returns it to key .rotation_euler.z."""
    m = kit.mat("FFC43D", .25, .6); o = kit.cyl((0, 0, 0), r, .09, m, 28, (math.pi / 2, 0, 0), bev=.015); i = kit.cyl((0, 0, 0), r * .72, .12, kit.mat("FFE08A", .3, .4), 28, (math.pi / 2, 0, 0), bev=.01)
    return kit.group([o, i], loc, name="pickup")


def water(area, z=-.12, col="3AA7E0"):
    x0, x1, y0, y1 = area; m = kit.mat(col, .08, coat=.6, bump=.12, scale=1.1); box(((x0 + x1) / 2, (y0 + y1) / 2, z - .3), (x1 - x0, y1 - y0, .3), m, .01)


def hills(r=95, n=26, col=GRASS, seed=3, front=False, height=(6, 20)):
    """Stepped hills all round (or only ahead), so nobody sees where the world ends."""
    rng = random.Random(seed)
    for i in range(n):
        a = i / n * math.tau
        if front and math.sin(a) < -.1:
            continue
        R = r * rng.uniform(.95, 1.35); x, y = math.cos(a) * R, math.sin(a) * R; h, w = rng.uniform(*height), rng.uniform(26, 40); k = rng.randint(4, 6); c = shade(col, rng.uniform(.82, 1.0))
        for j in range(k):
            s = 1 - j / k * .85; box((x + rng.uniform(-1, 1) * j, y, h * j / k), (w * s, w * s * .8, h / k), shade(c, .94 + .03 * j) if h < 15 or j < k - 1 else "F4F8FB", .3, a)


def clouds(n=16, z=(24, 38), r=110, seed=4, col="FFFFFF"):
    rng = random.Random(seed); m = kit.mat(col, .9, emit=1.0, sample=False)      # a little light of their own, or the meadow would tint them green
    for i in range(n):
        a, R = rng.uniform(.1, math.pi - .1), rng.uniform(.45, 1) * r; x, y, h = math.cos(a) * R, math.sin(a) * R, rng.uniform(*z)
        for _ in range(5):
            box((x + rng.uniform(-6, 6), y + rng.uniform(-2, 2), h + rng.uniform(-.8, 1.2)), (rng.uniform(4, 9), rng.uniform(3, 5), rng.uniform(1.6, 3)), m, .25)
