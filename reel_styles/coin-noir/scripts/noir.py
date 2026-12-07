"""Coin Noir pieces: a rain-soaked night alley in black and white, with gold as the only colour.

The set renders in colour; `grade()` (hooked into render.GRADE by `look()`) turns everything
black and white except saturated gold (the buddy, coins), then adds contrast, grain and a vignette.
"""
import bpy, bmesh, math, random
import numpy as np
from mathutils import Vector
import kit, render


def look(fog=0.10, gold_keep=1.0):
    """Night sky + the black-and-white grade with gold kept. Call once, after render.setup()."""
    kit.night_sky(top="05060A", mid="10131A", horizon="2A2E36", strength=0.7, light=0.3)
    S = bpy.context.scene
    S.view_settings.look = "AgX - High Contrast"
    state = {"fog": fog, "gold": gold_keep}

    def grade(a):
        rgb = a[..., :3]
        lum = rgb @ np.array([0.2126, 0.7152, 0.0722], np.float32)
        mx, mn = rgb.max(axis=2), rgb.min(axis=2)
        sat = (mx - mn) / np.maximum(mx, 1e-4)
        r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
        # gold/amber: red >= green > blue, clearly saturated
        gold = np.clip((sat - 0.35) * 3, 0, 1) * (r >= g * 0.95) * (g > b * 1.15) * (g > r * 0.45)
        gold = (gold * state["gold"])[..., None]
        curve = np.clip((lum - 0.5) * 1.25 + 0.5, 0, 1)            # punchier mid contrast
        bw = np.repeat(curve[..., None], 3, axis=2) * np.array([1.0, 0.99, 0.96], np.float32)  # faint silver tone
        out = a.copy()
        out[..., :3] = bw * (1 - gold) + rgb * gold
        h, w = lum.shape
        yy, xx = np.mgrid[0:h, 0:w]
        d = ((xx / w - 0.5) ** 2 * 1.4 + (yy / h - 0.5) ** 2) ** 0.5
        out[..., :3] *= np.clip(1.15 - d * 1.1, 0.35, 1)[..., None]  # vignette
        out[..., :3] += state["fog"] * (yy / h)[..., None] * 0.25      # faint haze rising from the street
        return out

    def finish(a, f):
        rng = np.random.default_rng(1000 + f)                          # film grain, fixed per frame
        n = rng.normal(0, 0.022, a.shape[:2]).astype(np.float32)
        a[..., :3] = np.clip(a[..., :3] + n[..., None], 0, 1)
        return a

    render.GRADE, render.FINISH = grade, finish


def brick(col="5E524A"):
    return kit.mat(col, 0.65, bump=0.6, scale=9)


def alley(frames=600, depth=60, width=7.0, lamps=1, blinds=True, clutter=1.0):
    """A narrow wet alley straight ahead: brick walls both sides, fire escapes, doorways, a lamp
    with a hard cone of light, trash cans and crates, puddles that mirror the light.
    The stage is around y 0..3 between the walls."""
    wet = kit.mat("0E0F12", 0.08, bump=0.15, scale=3)
    kit.plane((0, depth / 2 - 6, 0), (width * 2 + 4, depth + 12), wet)
    for i in range(int(14 * clutter)):            # mirror puddles
        kit.plane((random.uniform(-width / 2, width / 2), random.uniform(-3, depth * 0.6), 0.003),
                  (random.uniform(0.8, 2.6), random.uniform(0.6, 1.8)), kit.mat("050506", 0.01))
    for sx in (-1, 1):
        x = sx * (width / 2 + 0.5)
        y = -8.0
        while y < depth:
            seg = random.uniform(6, 11); hgt = random.uniform(14, 26)
            kit.cube((x + sx * 0.5, y + seg / 2, hgt / 2), (1.0, seg, hgt), brick(random.choice(["5E524A", "4E4640", "6A5C52"])))
            for k in range(int(seg // 2.2)):        # windows, a few lit
                for fl in range(1, int(hgt // 3.2)):
                    wy, wz = y + 1.2 + k * 2.2, fl * 3.2
                    lit = random.random() < 0.08
                    kit.plane((x - sx * 0.01, wy, wz), (1.0, 1.4), kit.glow("FFD49A", 4) if lit else kit.mat("0A0B0D", 0.2),
                              rot=(math.pi / 2, 0, math.pi / 2))
            if random.random() < 0.5:                # fire escape
                metal = kit.mat("16171A", 0.5, 0.6)
                for fl in range(2, int(hgt // 3.2), 2):
                    kit.cube((x - sx * 0.9, y + seg / 2, fl * 3.2), (1.6, 3.2, 0.08), metal)
                    kit.cube((x - sx * 1.65, y + seg / 2, fl * 3.2 + 0.5), (0.05, 3.2, 1.0), metal)
            if random.random() < 0.4:                # doorway with a lit transom
                kit.cube((x - sx * 0.02, y + seg / 2, 1.3), (0.1, 1.3, 2.6), kit.mat("120F0D", 0.6))
                kit.plane((x - sx * 0.06, y + seg / 2, 2.85), (1.2, 0.35), kit.glow("FFE2B0", 6), rot=(math.pi / 2, 0, math.pi / 2))
            y += seg
    can = kit.mat("2B2D31", 0.35, 0.7)
    for i in range(int(6 * clutter)):                # trash cans, crates, boxes
        sx = random.choice((-1, 1)); px = sx * (width / 2 - 0.8); py = random.uniform(2, depth * 0.5)
        if random.random() < 0.5:
            kit.cyl((px, py, 0.55), 0.45, 1.1, can, 16, smooth=True)
        else:
            kit.cube((px, py, 0.45), (1.0, 1.0, 0.9), kit.mat("4A3B2A", 0.8, bump=0.4, scale=14), rz=random.uniform(-0.3, 0.3))
    for i in range(lamps):                           # wall lamps throwing hard cones
        sx = -1 if i % 2 == 0 else 1
        lamp_at(Vector((sx * (width / 2 - 0.2), 4 + i * 14, 5.2)))
    if blinds:
        blind_light(Vector((width / 2 + 3, 1.5, 4.5)), Vector((-width / 2 - 0.2, 2.5, 2.6)))
    # the far end of the alley glows (a lit street beyond): silhouettes and depth
    kit.plane((0, depth + 2, 8), (width * 3, 18), kit.glow("C9D6E6", 1.3), rot=(math.pi / 2, 0, 0))
    rain(frames)


def lamp_at(p, energy=4200):
    """A caged wall lamp with a hard spot pointing down (sharp noir shadows)."""
    kit.cube(p + Vector((0, 0, 0.25)), (0.5, 0.5, 0.12), kit.mat("1A1B1E", 0.4, 0.6))
    kit.ball(p, 0.22, kit.glow("FFE7C2", 40))
    l = bpy.data.lights.new("lamp", "SPOT"); l.energy = energy; l.color = (1, 0.86, 0.66)
    l.spot_size = math.radians(85); l.spot_blend = 0.15; l.shadow_soft_size = 0.05
    o = bpy.data.objects.new("lamp", l); bpy.context.scene.collection.objects.link(o)
    o.location = p - Vector((0, 0, 0.2)); kit.aim(o, (p.x * 0.3, p.y + 0.5, 0))
    return o


def blind_light(src, target, slats=11, energy=5200):
    """Venetian-blind stripes: a hard spot shining through a slatted panel onto a wall or the hero."""
    src, target = Vector(src), Vector(target)
    d = (target - src).normalized()
    panel = src + d * 1.2
    m = kit.mat("101010", 0.9)
    for k in range(slats):
        s = kit.cube(panel + Vector((0, 0, (k - slats / 2) * 0.16)), (0.02, 1.6, 0.08), m)
        s.visible_camera = False
    l = bpy.data.lights.new("blinds", "SPOT"); l.energy = energy; l.color = (1, 0.95, 0.86)
    l.spot_size = math.radians(40); l.spot_blend = 0.05; l.shadow_soft_size = 0.02
    o = bpy.data.objects.new("blinds", l); bpy.context.scene.collection.objects.link(o)
    o.location = src; kit.aim(o, target)


def rain(frames, sheets=3, n=540, area=(16, 40), height=18.0, speed=26.0):
    """Falling rain streaks, keyframed (no simulation): each sheet repeats every `height` metres."""
    m = kit.glow("C8D2E0", 0.45)
    for s in range(sheets):
        me = bpy.data.meshes.new("rain"); bm = bmesh.new()
        for rep in (0, 1):
            for i in range(n // sheets):
                x = random.uniform(-area[0] / 2, area[0] / 2); y = random.uniform(-4, area[1])
                z = random.uniform(0, height) + rep * height; L = random.uniform(0.35, 0.7)
                v = [bm.verts.new((x + dx, y, z + dz)) for dx, dz in ((0, 0), (0.012, 0), (0.012, L), (0, L))]
                bm.faces.new(v)
        bm.to_mesh(me); bm.free()
        o = bpy.data.objects.new("rain", me); bpy.context.scene.collection.objects.link(o); me.materials.append(m)
        o.visible_shadow = False
        period = height / speed * 30
        off = s * height / sheets
        kit.key(o, "location", 1, (0, 0, -off))
        kit.key(o, "location", 1 + round(period), (0, 0, -off - height))
        _linear_cycle(o)


def _linear_cycle(o):
    """Make an object's location keys linear and repeat forever (rain sheets)."""
    act = o.animation_data.action
    curves = []
    try:
        curves = list(act.fcurves)
    except AttributeError:   # Blender 5 layered actions
        for layer in act.layers:
            for strip in layer.strips:
                for bag in strip.channelbags:
                    curves += list(bag.fcurves)
    for fc in curves:
        for kp in fc.keyframe_points:
            kp.interpolation = "LINEAR"
        fc.modifiers.new("CYCLES")


def lights(hero=(0, 1.2, 1.5), power=1.0):
    """Noir hero light: one hard key from high side, a cold rim from behind, almost no fill."""
    h = Vector(hero)
    k = kit.area("key", h + Vector((-3.5, -4.5, 5.5)), h, 2600 * power, "FFE9CF", 0.6)
    kit.area("rim", h + Vector((3.5, 5, 3)), h, 2400 * power, "CFE0FF", 1.2)
    kit.area("fill", h + Vector((1.5, -8, 0.5)), h, 140 * power, "D8E2FF", 6)
    return k
