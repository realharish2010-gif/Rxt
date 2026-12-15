"""Retro 90s TV pieces: a glittery game-show set seen through an old CRT and a VHS tape.

The set renders clean; `look()` hooks two passes into render: GRADE warms and softens the set like
analogue video, FINISH adds scanlines, colour fringing, a tracking-noise band, tape grain, a
rounded-screen vignette and a small "PLAY" on-screen display.
"""
import bpy, math, random
import numpy as np
from mathutils import Vector
import kit, render, real
B = real.B

SHOW = dict(blue="1E3BFF", hot="FF2E88", lime="B6FF2E", gold="FFC43D", cyan="21E6FF", violet="7A2BFF",
            floor="0C0A16", purple="2A0F4A")


def look(scan=0.18, fringe=2, noise=0.05, osd=True):
    """Hook the analogue-video passes into render. Call once, after render.setup()."""
    S = bpy.context.scene
    S.view_settings.look = "AgX - Punchy"
    S.render.use_motion_blur = True
    state = dict(scan=scan, fringe=fringe, noise=noise, osd=osd, glyph=None)

    def grade(a):
        rgb = a[..., :3]
        rgb = rgb * np.array([1.04, 1.0, 0.94], np.float32) + 0.02     # warm, lifted blacks
        a = a.copy(); a[..., :3] = np.clip(rgb, 0, 1)
        return a

    def finish(a, f):
        h, w = a.shape[:2]
        u = h / 1440                                                    # sizes were tuned at 1440 rows; frames are now 1920
        out = a.copy()
        k = int(round(state["fringe"] * u))                             # colour fringing
        if k:
            out[:, k:, 0] = a[:, :-k, 0]; out[:, :-k, 2] = a[:, k:, 2]
        rows = (np.arange(h) % max(3, int(round(3 * u))) == 0)          # scanlines (480 lines, whole pixels: no moire)
        out[rows, :, :3] *= 1 - state["scan"]
        rng = np.random.default_rng(500 + f)                            # tape grain
        out[..., :3] += rng.normal(0, state["noise"], (h, w, 1)).astype(np.float32)
        band = int((f * 7 * u) % (h + 80 * u)) - int(40 * u)            # rolling tracking band
        lo, hi = max(0, band), min(h, band + int(18 * u))
        if hi > lo:
            out[lo:hi, :, :3] = np.roll(out[lo:hi, :, :3], int(round(6 * u)), axis=1) * 1.08
        yy, xx = np.mgrid[0:h, 0:w]                                     # rounded CRT corners
        dx, dy = np.abs(xx / w - 0.5) * 2, np.abs(yy / h - 0.5) * 2
        edge = (dx ** 6 + dy ** 6) ** (1 / 6)
        out[..., :3] *= np.clip((1.06 - edge) * 4, 0, 1)[..., None] * np.clip(1.1 - edge * 0.35, 0, 1)[..., None]
        if state["osd"]:
            out = _osd(out, f)
        out[..., :3] = np.clip(out[..., :3], 0, 1)
        return out

    render.GRADE, render.FINISH = grade, finish


def _osd(a, f):
    """'PLAY ▶' in the top-left corner, like a VCR (blinks for the first second)."""
    if f <= 30 and (f // 8) % 2:
        return a
    from PIL import Image, ImageDraw, ImageFont
    h, w = a.shape[:2]
    im = Image.new("L", (w, h), 0); d = ImageDraw.Draw(im)
    fnt = ImageFont.truetype(kit.FONT, int(h * 0.026))
    x, y, s = int(w * 0.07), int(h * 0.055), int(h * 0.026)
    d.text((x, y), "PLAY", font=fnt, fill=255)
    tx = x + int(d.textlength("PLAY ", font=fnt)); ty = y + int(s * 0.3)
    d.polygon([(tx, ty), (tx, ty + int(s * 0.8)), (tx + int(s * 0.7), ty + int(s * 0.4))], fill=255)  # the font has no ▶
    m = np.asarray(im, np.float32)[::-1] / 255                           # rows bottom-up
    a[..., :3] = a[..., :3] * (1 - m[..., None]) + m[..., None] * np.array([0.92, 0.95, 0.9], np.float32)
    return a


def gameshow(podiums=3, wheel=True, bulbs=True):
    """A 90s game-show stage: glossy black floor with a neon grid, podiums ringed with bulbs,
    a backdrop of concentric neon rings and stars, a big prize wheel. The hero stands at (0, 1.5)."""
    kit.plane((0, 10, 0), (60, 50), kit.mat(SHOW["floor"], 0.12))
    for i in range(-12, 13):                                             # neon floor grid
        kit.plane((i * 2.5, 10, 0.004), (0.05, 50), kit.glow(SHOW["violet"], 3))
    for j in range(-4, 16):
        kit.plane((0, j * 2.5, 0.004), (60, 0.05), kit.glow(SHOW["violet"], 3))
    # backdrop: a wall of concentric rings + stars
    kit.plane((0, 18, 10), (60, 24), kit.mat(SHOW["purple"], 0.6), rot=(math.pi / 2, 0, 0))
    for k, col in enumerate(["hot", "cyan", "lime", "gold", "hot"]):
        bpy.ops.mesh.primitive_torus_add(major_radius=3 + k * 1.6, minor_radius=0.14, major_segments=48, minor_segments=6,
                                         location=(0, 17.8, 7.5), rotation=(math.pi / 2, 0, 0))
        kit._finish(bpy.context.object, kit.glow(SHOW[col], 5))
    for i in range(14):
        star((random.uniform(-16, 16), 17.7, random.uniform(2, 18)), random.uniform(0.4, 0.9), random.choice(["gold", "cyan", "hot"]))
    # podiums
    xs = [(-5.5, "hot"), (5.5, "cyan"), (-9.5, "lime")][:max(0, podiums)]
    for x, col in xs:
        podium((x, 4.5, 0), col, bulbs)
    if wheel:
        prize_wheel((9.5, 12, 5.5))
    # header sign blank (no readable text), a strip of chaser bulbs
    kit.cube((0, 17.4, 16.5), (18, 0.4, 2.4), kit.mat(SHOW["blue"], 0.3), bev=0.3)
    if bulbs:
        b = kit.glow("FFF2C2", 12)
        for k in range(24):
            kit.ball((-8.6 + k * 0.75, 17.1, 17.85), 0.14, b, 8)
            kit.ball((-8.6 + k * 0.75, 17.1, 15.15), 0.14, b, 8)


def studio(width=26, depth=18, audience=True, truss=True, camera=True, cables=True):
    """The real TV studio around any 90s set, built to Noir-level detail through the batch:
    an overhead lighting truss hung with par cans and barn-doored fresnels (two are real spot
    lights), worn stage floor with gaffer-tape marks and scuffs, a stage lip with step lights,
    tiered audience seating with silhouetted heads, a studio camera on a pedestal, and cables
    snaking across the floor. Call it after the set; it frames whatever show you build."""
    W, D = width, depth
    metal = kit.mat("8E9299", 0.3, 1.0, bump=0.2, scale=60)
    black = kit.mat("101012", 0.45, 0.6)
    if truss:
        for y in (2.0, 9.0):
            z = 10.5
            for dz in (0, 0.6):
                for dy in (0, 0.6):
                    B.cyl((0, y + dy, z + dz), 0.035, W, metal, 8, rot=(0, math.pi / 2, 0))
            for k in range(int(W / 0.6)):
                x = -W / 2 + k * 0.6
                B.box((x, y + 0.3, z + 0.3), (0.025, 0.85, 0.025), metal, rot=(0.78 * (1 if k % 2 else -1), 0, 0))
                B.box((x, y, z + 0.3), (0.025, 0.025, 0.85), metal, rot=(0, 0.78 * (1 if k % 2 else -1), 0))
            for k in range(14):                                         # hanging lamps
                x = -W / 2 + 1.5 + k * (W - 3) / 13
                B.box((x, y + 0.3, z - 0.12), (0.06, 0.06, 0.25), black)
                B.cyl((x, y + 0.3, z - 0.55), 0.2, 0.55, black, 16, rot=(math.radians(-35 if y > 0 else 35), 0, 0))
                B.cyl((x, y + 0.3 + (-0.16 if y > 0 else 0.16), z - 0.78), 0.16, 0.02,
                      kit.glow(random.choice(["FFE9C2", "FF8AC4", "8AE8FF", "FFE9C2"]), 6), 16,
                      rot=(math.radians(-35 if y > 0 else 35), 0, 0))
                for e in (-1, 1):                                       # barn doors
                    B.box((x + e * 0.22, y + 0.3 + (-0.25 if y > 0 else 0.25), z - 0.8), (0.02, 0.28, 0.32), black)
        for x in (-W / 2 + 0.4, W / 2 - 0.4):                           # towers holding the truss
            for y in (2.0, 9.0):
                B.cyl((x, y + 0.3, 5.4), 0.06, 10.8, metal, 10)
    # worn stage floor details
    tape = kit.mat("E8E2D0", 0.8)
    for x, y in ((-2.2, 0.4), (2.4, 0.9), (0.0, 3.2), (-5.5, 2.6), (5.5, 2.6)):
        B.box((x, y, 0.006), (0.35, 0.05, 0.004), tape, rz=random.uniform(-0.3, 0.3))
        B.box((x, y, 0.006), (0.05, 0.35, 0.004), tape, rz=random.uniform(-0.3, 0.3))
    for _ in range(40):                                                 # scuffs
        B.box((random.uniform(-9, 9), random.uniform(-3, 10), 0.005), (random.uniform(0.2, 1.2), random.uniform(0.02, 0.06), 0.002),
              kit.mat("2A2636", 0.5), rz=random.uniform(0, math.pi))
    lip = kit.mat("1A1626", 0.3, coat=0.5)
    B.box((0, -3.4, -0.2), (W, 0.6, 0.4), lip)
    for k in range(12):
        B.box((-W / 2 + 1 + k * (W - 2) / 11, -3.71, -0.2), (0.3, 0.02, 0.06), kit.glow("FFD9A0", 4))
    if cables:
        cab = kit.mat("0A0A0B", 0.6)
        for i in range(3):
            pts = []; x = random.choice((-1, 1)) * random.uniform(3.5, 8); y = -3.0
            for k in range(10):
                pts.append((x, y, 0.025)); x += random.uniform(-0.8, 0.8); y += 1.3
            kit.tube(pts, 0.022, cab, "cable")
    if audience:                                                        # tiered seats both sides, heads in silhouette
        seat = kit.mat(random.choice(["5A1A2E", "2A1A5A"]), 0.6)
        for side in (-1, 1):
            for row in range(4):
                x = side * (11.5 + row * 1.1); z = row * 0.45
                B.box((x, 4, z - 0.2), (1.1, 14, 0.4), kit.mat("15121E", 0.6))
                for k in range(21):
                    y = -2.5 + k * 0.65
                    B.box((x, y, z + 0.25), (0.5, 0.55, 0.5), seat, bev=0.05)
                    if random.random() < 0.75:
                        B.ball((x + side * 0.05, y, z + 1.05), 0.17, kit.mat("0C0A10", 0.7), 2, (1, 1, 1.2))
                        B.box((x + side * 0.05, y, z + 0.7), (0.25, 0.4, 0.45), kit.mat(random.choice(["1A1620", "221A2A", "141A24"]), 0.8))
    if camera:                                                          # studio camera on a pedestal, frame left
        x, y = -8.5, -1.5
        B.cyl((x, y, 0.15), 0.6, 0.3, black, 24)
        B.cyl((x, y, 0.9), 0.1, 1.3, metal, 12)
        B.box((x, y, 1.75), (0.55, 0.9, 0.55), kit.mat("3A3E46", 0.4, 0.3), bev=0.05)
        B.cyl((x, y + 0.6, 1.78), 0.16, 0.4, black, 20, rot=(math.pi / 2, 0, 0))
        B.box((x, y - 0.55, 1.95), (0.4, 0.2, 0.3), black)
        B.box((x + 0.3, y - 0.6, 1.5), (0.04, 0.5, 0.04), metal, rot=(0.3, 0, 0))
        B.box((x, y + 0.82, 1.98), (0.06, 0.02, 0.04), kit.glow("FF2020", 6))          # tally light
    B.flush("studio")
    if truss:   # two real spots from the truss so the floor gets hard pools
        for x, col in ((-3.0, "FFE2B8"), (3.0, "FFD0E8")):
            l = bpy.data.lights.new("par", "SPOT"); l.energy = 1800; l.color = kit.rgb(col)[:3]
            l.spot_size = math.radians(32); l.spot_blend = 0.35; l.shadow_soft_size = 0.1
            o = bpy.data.objects.new("par", l); bpy.context.scene.collection.objects.link(o)
            o.location = (x, 1.5, 10.2); kit.aim(o, Vector((x * 0.4, 2.0, 0)))
        kit.area("wash", (0, 8, 10), (0, 17.5, 8), 2600, "8A5BFF", 8)   # colour wash on the backdrop


def star(loc, r, col):
    bpy.ops.mesh.primitive_circle_add(vertices=10, radius=r, fill_type="NGON", location=loc, rotation=(math.pi / 2, 0, 0))
    o = bpy.context.object
    for i, v in enumerate(o.data.vertices):
        if i % 2:
            v.co *= 0.45
    kit._finish(o, kit.glow(SHOW[col], 6))


def podium(loc, col, bulbs=True):
    loc = Vector(loc)
    kit.cube(loc + Vector((0, 0, 1.4)), (2.6, 1.8, 2.8), kit.mat(SHOW[col], 0.25, coat=0.6), bev=0.15)
    kit.cube(loc + Vector((0, -0.92, 1.6)), (1.8, 0.05, 1.0), kit.glow("0A0A0A", 1))   # blank score panel
    if bulbs:
        b = kit.glow("FFF5D0", 14)
        for k in range(9):
            kit.ball(loc + Vector((-1.2 + k * 0.3, -0.95, 2.75)), 0.09, b, 8)


def prize_wheel(loc, r=4.0, n=12):
    loc = Vector(loc)
    cols = ["hot", "gold", "cyan", "lime", "violet", "blue"]
    for i in range(n):
        a0 = 2 * math.pi * i / n
        bpy.ops.mesh.primitive_circle_add(vertices=3, radius=1, fill_type="NGON", location=(0, 0, 0))
        o = bpy.context.object; v = o.data.vertices
        v[0].co = (0, 0, 0); v[1].co = (math.cos(a0) * r, 0, math.sin(a0) * r)
        a1 = a0 + 2 * math.pi / n; v[2].co = (math.cos(a1) * r, 0, math.sin(a1) * r)
        o.location = loc; kit._finish(o, kit.mat(SHOW[cols[i % len(cols)]], 0.3, emit=0.6, sample=False))
    kit.cyl(loc + Vector((0, -0.05, 0)), r + 0.25, 0.3, kit.mat(SHOW["gold"], 0.25, 0.9), 48, rot=(math.pi / 2, 0, 0))


def lights(hero=(0, 1.5, 1.6), power=1.0):
    """TV studio: bright warm key, pink and cyan rims, a follow spot from above."""
    h = Vector(hero)
    kit.area("key", h + Vector((-4, -7, 5)), h, 2600 * power, "FFF0DC", 4)
    kit.area("rim_a", h + Vector((5, 4, 3)), h, 2200 * power, SHOW["hot"], 2)
    kit.area("rim_b", h + Vector((-5, 4, 3)), h, 2000 * power, SHOW["cyan"], 2)
    kit.area("top", h + Vector((0, 0, 9)), h, 900 * power, "FFFFFF", 3)
    kit.area("fill", h + Vector((2, -8, 1)), h, 250 * power, "E8E0FF", 6)
