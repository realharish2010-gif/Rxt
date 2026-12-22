"""Retro 90s TV pieces: a glittery game-show set seen through an old CRT and a VHS tape.

The set renders clean; `look()` hooks two passes into render: GRADE warms and softens the set like
analogue video, FINISH adds scanlines, colour fringing, a tracking-noise band, tape grain, a
rounded-screen vignette and a small "PLAY" on-screen display.
"""
import bpy, bmesh, math, random
import numpy as np
from mathutils import Vector, Matrix
import kit, render, real
import setlib as L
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


def stage_floor(col="17122A", size=(60, 50), y=10):
    """A real polished studio floor: painted boards buffed glossy, with scuffs, dust and wheel marks."""
    return kit.plane((0, y, 0), size, L.surface("brushed_concrete", 4.0, tint=col, keep=0.1, rough=-0.42, relief=0.25, coat=0.6))


def velvet(x0, x1, y, top=11.0, bottom=0.0, col="7A1030"):
    """A heavy velvet stage curtain in deep pleats, with a gathered swag and a gold fringe on top."""
    c = real.curtain(x0, x1, y, top, bottom, col, pleats=max(4, int(abs(x1 - x0) / 0.55)), depth=0.2, air=0)
    c.data.materials[0] = L.surface("velour_velvet", 1.1, tint=col, keep=0.1, sheen=1.0)
    n = max(1, round(abs(x1 - x0) / 2.6)); w = (x1 - x0) / n
    gold = L.surface("velour_velvet", 0.6, tint="C9922B", sheen=0.6)
    for k in range(n):                                                   # swags
        for q in range(7):
            pts = [(x0 + w * (k + t / 8), y - 0.32 - 0.05 * q, top - 0.12 * q - (0.35 + 0.16 * q) * 4 * (t / 8) * (1 - t / 8)) for t in range(9)]
            kit.tube(pts, 0.11, c.data.materials[0], "swag")
        pts = [(x0 + w * (k + t / 10), y - 0.62, top - 0.86 - 1.34 * 4 * (t / 10) * (1 - t / 10)) for t in range(11)]
        kit.tube(pts, 0.05, gold, "fringe")
        for t in range(40):
            u = t / 39; z = top - 0.86 - 1.34 * 4 * u * (1 - u)
            B.cyl((x0 + w * (k + u), y - 0.62, z - 0.13), 0.014, 0.24, gold, 5)
    return c


def crt(loc, w=1.1, rz=0.0, col=None, tilt=0.0):
    """A 90s CRT monitor: deep plastic case, bevelled bezel, bulging glass glowing with a soft picture
    (coloured shapes, never text), vents, knobs and a red standby lamp. loc: centre of its base."""
    h = w * 0.82; R = Matrix.Rotation(rz, 3, "Z"); O = Vector(loc); P = lambda a, b, c: tuple(O + R @ Vector((a, b, c)))
    case = L.surface("brushed_concrete", 1.0, tint="1E1E22", keep=0.0, rough=0.05, relief=0.15, coords="object")
    kit.cube(P(0, w * 0.10, h / 2), (w, w * 0.34, h), case, bev=w * 0.035, rz=rz); kit.cube(P(0, w * 0.42, h / 2), (w * 0.7, w * 0.42, h * 0.7), case, bev=w * 0.05, rz=rz)
    col = col or random.choice(["21E6FF", "FF2E88", "FFC43D", "7A2BFF", "B6FF2E"]); name = f"glow_crt_{col}"
    m = bpy.data.materials.get(name)
    if not m:
        m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; N, K = nt.nodes, nt.links.new; b = N["Principled BSDF"]
        tc = N.new("ShaderNodeTexCoord"); g = N.new("ShaderNodeTexGradient"); g.gradient_type = "SPHERICAL"; mp = N.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (1.3, 1.3, 1.3)
        K(tc.outputs["Object"], mp.inputs["Vector"]); K(mp.outputs["Vector"], g.inputs["Vector"]); v = N.new("ShaderNodeTexVoronoi"); v.inputs["Scale"].default_value = 1.6; K(tc.outputs["Object"], v.inputs["Vector"])
        hs = N.new("ShaderNodeMix"); hs.data_type = "RGBA"; hs.inputs["A"].default_value = kit.rgb(col); hs.inputs["B"].default_value = kit.rgb("F4F0FF"); K(v.outputs["Distance"], hs.inputs["Factor"])
        w_ = N.new("ShaderNodeTexWave"); w_.bands_direction = "Z"; w_.inputs["Scale"].default_value = 14; K(tc.outputs["Object"], w_.inputs["Vector"])
        k1 = N.new("ShaderNodeMath"); k1.operation = "MULTIPLY_ADD"; k1.inputs[1].default_value = 0.6; k1.inputs[2].default_value = 0.7; K(w_.outputs["Fac"], k1.inputs[0])
        k2 = N.new("ShaderNodeMath"); k2.operation = "MULTIPLY_ADD"; k2.inputs[1].default_value = 1.8; k2.inputs[2].default_value = 0.5; K(g.outputs["Fac"], k2.inputs[0])
        k3 = N.new("ShaderNodeMath"); k3.operation = "MULTIPLY"; K(k1.outputs[0], k3.inputs[0]); K(k2.outputs[0], k3.inputs[1])
        b.inputs["Base Color"].default_value = (0.01, 0.01, 0.012, 1); b.inputs["Roughness"].default_value = 0.06; K(hs.outputs["Result"], b.inputs["Emission Color"]); K(k3.outputs[0], b.inputs["Emission Strength"])
        kit.no_light_sampling(m)
    kit.cube(P(0, -w * 0.07, h * 0.54), (w * 0.88, 0.03, h * 0.78), kit.mat("0A0A0B", 0.35), bev=0.01, rz=rz)
    g = kit._new("screen", lambda bm: bmesh.ops.create_grid(bm, x_segments=12, y_segments=10, size=1), P(0, -w * 0.088, h * 0.54), (math.pi / 2, 0, rz))
    for v in g.data.vertices:                                            # rounded corners, glass bulging towards the viewer
        x, y = v.co.x, v.co.y; k = 1 - 0.09 * (x * x * y * y); v.co = (x * k * w * 0.40, y * k * h * 0.345, (1 - 0.5 * (x * x + y * y)) * w * 0.045)
    kit._finish(g, m, smooth=True)
    for q in range(3):
        kit.cyl(P(w * (0.24 + q * 0.07), -w * 0.09, h * 0.075), 0.018 * w / 0.9, 0.03, kit.mat("8E9299", 0.3, 0.9), 14, rot=(math.pi / 2, 0, rz))
    kit.ball(P(-w * 0.4, -w * 0.085, h * 0.075), 0.012, kit.glow("FF2020", 8), 8)


def gift(loc, s=0.6, rz=0.0, col=None):
    """A wrapped present: foil paper, a satin ribbon and a bow."""
    x, y, z = loc; col = col or random.choice(["C2183B", "1E3BFF", "0E8A5A", "7A2BFF", "D98A12"])
    foil = kit.mat(col, 0.24, 0.55, coat=0.6, bump=0.25, scale=9); rib = L.surface("velour_velvet", 0.5, tint=random.choice(["F2D27A", "F2EEE4", "FF6AA8"]), sheen=0.8)
    h = s * random.uniform(0.6, 1.0); kit.cube((x, y, z + h / 2), (s, s, h), foil, bev=0.012, rz=rz)
    B.box((x, y, z + h / 2), (s * 1.012, s * 0.14, h * 1.012), rib, rz=rz); B.box((x, y, z + h / 2), (s * 0.14, s * 1.012, h * 1.012), rib, rz=rz)
    for a in (0.5, 2.1, 3.6, 5.2):
        kit.tube([(x, y, z + h), (x + math.cos(a) * s * .24, y + math.sin(a) * s * .24, z + h + s * .2), (x + math.cos(a + .5) * s * .28, y + math.sin(a + .5) * s * .28, z + h + s * .06), (x, y, z + h + .01)], s * 0.035, rib, "bow")


def gameshow(podiums=3, wheel=True, bulbs=True, prizes=True):
    """A 90s game-show stage, built like the real thing: a buffed glossy floor with a neon grid, velvet
    curtains with swags, a backdrop of concentric neon rings on a panelled wall, contestants' podiums
    ringed with bulbs, a big prize wheel with pegs and lamps, and the prizes: a new car on a lit turntable,
    wrapped gifts, a boombox, televisions. The hero stands at (0, 1.5)."""
    stage_floor()
    for i in range(-12, 13):                                             # neon floor grid, in brass-edged channels
        kit.plane((i * 2.5, 10, 0.004), (0.05, 50), kit.glow(SHOW["violet"], 3))
        kit.plane((i * 2.5, 10, 0.002), (0.13, 50), kit.mat("5A4A2A", 0.3, 0.9))
    for j in range(-4, 16):
        kit.plane((0, j * 2.5, 0.004), (60, 0.05), kit.glow(SHOW["violet"], 3))
        kit.plane((0, j * 2.5, 0.0025), (60, 0.13), kit.mat("5A4A2A", 0.3, 0.9))
    # backdrop: quilted panels, a wall of concentric neon rings on dark housings, glitter stars
    kit.plane((0, 18, 10), (60, 24), L.surface("velour_velvet", 2.0, tint=SHOW["purple"], sheen=0.8), rot=(math.pi / 2, 0, 0))
    for i in range(-9, 10):
        for j in range(8):
            if (i + j) % 2 == 0:
                kit.cube((i * 1.55, 17.9, 1.0 + j * 1.55), (1.46, 0.16, 1.46), kit.mat("3A1766" if j % 2 else "2A0F4A", 0.35, 0.3, coat=0.4, bump=0.08, scale=14), bev=0.12)
    for k, col in enumerate(["hot", "cyan", "lime", "gold", "hot"]):
        for r, mm in ((0.24, kit.mat("15101F", 0.35, 0.6)), (0.085, kit.glow(SHOW[col], 9))):
            bpy.ops.mesh.primitive_torus_add(major_radius=3 + k * 1.6, minor_radius=r, major_segments=72, minor_segments=10,
                                             location=(0, 17.7 if r > 0.1 else 17.45, 7.5), rotation=(math.pi / 2, 0, 0))
            kit._finish(bpy.context.object, mm, smooth=True)
    for i in range(14):
        star((random.uniform(-16, 16), 17.6, random.uniform(2, 18)), random.uniform(0.4, 0.9), random.choice(["gold", "cyan", "hot"]))
    velvet(-15.5, -7.2, 15.8, 12.0); velvet(7.2, 15.5, 15.8, 12.0)
    # podiums
    xs = [(-5.5, "hot"), (5.5, "cyan"), (-9.5, "lime")][:max(0, podiums)]
    for x, col in xs:
        podium((x, 4.5, 0), col, bulbs)
    if wheel:
        prize_wheel((9.5, 12, 5.5))
    if prizes:
        x, y = -4.2, 10.2                                                 # the star prize on its turntable
        kit.cyl((x, y, 0.16), 2.9, 0.32, kit.mat("C9A24A", 0.22, 0.95), 64, bev=0.03); kit.cyl((x, y, 0.33), 2.75, 0.05, kit.mat("F2EEF8", 0.12, coat=1.0), 64)
        for k in range(40):
            a = k * math.tau / 40; kit.ball((x + 2.92 * math.cos(a), y + 2.92 * math.sin(a), 0.16), 0.055, kit.glow("FFE9B0", 12), 8)
        L.car((x, y, 0.35), 0.75, "B3122A", "hatch")
        kit.area("car_light", (x - 1.5, y - 3.5, 6), (x, y, 0.8), 700, "FFF0DC", 2)
        for k, (gx, gy, s) in enumerate(((3.1, 7.3, 0.9), (4.1, 7.9, 1.1), (3.6, 6.7, 0.6), (4.6, 7.0, 0.7), (-7.6, 7.2, 0.9), (-6.9, 6.6, 0.55))):
            gift((gx, gy, 0), s, random.uniform(-0.5, 0.5))
        gift((3.6, 7.6, 0.85), 0.55, 0.4)
        tb = L.prop("round_wooden_table_01", (2.4, 9.0, 0), 0.0, 1.2); L.prop("boombox", L.on(tb, 0, 0), 0.2, 1.5)
        L.prop("Television_01", (5.9, 8.2, 0), 0.3, 1.8)
    # header with chaser bulbs, no lettering
    kit.cube((0, 17.4, 16.5), (18, 0.4, 2.4), kit.mat(SHOW["blue"], 0.3, coat=0.7), bev=0.3)
    if bulbs:
        b = kit.glow("FFF2C2", 12)
        for k in range(24):
            kit.ball((-8.6 + k * 0.75, 17.1, 17.85), 0.14, b, 8)
            kit.ball((-8.6 + k * 0.75, 17.1, 15.15), 0.14, b, 8)
    B.flush("show")


def newsdesk(col="7A2BFF", accent="FF2E88"):
    """A 90s newsroom set: a curved lacquer-and-veneer anchor desk with a lit reveal, a wall of live CRT
    monitors, a glowing globe with meridians, wood slats, papers, telephone, lamp and mug on the desk.
    The anchor stands on the riser at (0, 3.9, 0.35)."""
    stage_floor("101A30", (40, 30), 8)
    kit.plane((0, 9, 8), (40, 20), L.surface("velour_velvet", 2.0, tint="12246E", sheen=0.6), rot=(math.pi / 2, 0, 0))
    slat = L.surface("oak_veneer_01", 2.0, rough=-0.15)
    for k in range(-26, 27):                                             # vertical timber slats with light behind them
        if abs(k) > 9:
            B.box((k * 0.36, 8.7, 3.2), (0.2, 0.16, 6.4), slat)
    for e in (-1, 1):
        kit.plane((e * 6.4, 8.9, 3.2), (6.0, 6.4), kit.glow(accent if e < 0 else "21E6FF", 0.7), rot=(math.pi / 2, 0, 0))
    for r in range(4):                                                   # the monitor wall, on a steel rack
        for c in range(5):
            crt((-2.5 + c * 1.25, 8.1, 1.7 + r * 1.06), 1.18)
    for z in range(5):
        B.box((0, 8.35, 1.68 + z * 1.06), (6.5, 0.7, 0.04), kit.mat("2A2D33", 0.4, 0.8))
    gx, gz = 5.3, 5.2                                                    # the globe
    kit.ball((gx, 7.6, gz), 1.5, kit.mat("0E58C8", 0.2, emit=0.5, coat=1.0, sample=False), 48)
    for k in range(6):
        for ax in (0, 1):
            pts = [(gx + 1.53 * (math.cos(t) * math.cos(k * math.pi / 6) if ax == 0 else math.cos(t) * math.cos((k - 2.5) * 0.5)), 7.6 + 1.53 * (math.cos(t) * math.sin(k * math.pi / 6) if ax == 0 else math.sin(t) * math.cos((k - 2.5) * 0.5)),
                    gz + 1.53 * (math.sin(t) if ax == 0 else math.sin((k - 2.5) * 0.5))) for t in [q * math.tau / 24 for q in range(25)]]
            kit.tube(pts, 0.018, kit.glow("8AE8FF", 5), "meridian")
    n = 15; body = kit.mat(col, 0.22, coat=0.9, bump=0.04, scale=30); chrome = kit.mat("D7DBE2", 0.14, 1.0); vene = L.surface("oak_veneer_01", 1.6, rough=-0.3, coat=0.5)
    for k in range(n):                                                   # the curved desk, in staves
        a = (k - (n - 1) / 2) * 0.105; x, y = 4.6 * math.sin(a), 7.2 - 4.6 * math.cos(a)
        kit.cube((x, y, 0.55), (0.49, 0.5, 1.0), body if k % 2 else vene, bev=0.012, rz=a); kit.cube((x, y + 0.18, 1.09), (0.60, 1.0, 0.08 + 0.003 * (k % 2)), vene, bev=0.004, rz=a)
        kit.cube((x, y - 0.27, 0.93), (0.49, 0.03, 0.05), chrome, rz=a); kit.cube((x, y - 0.26, 0.1), (0.49, 0.03, 0.09), kit.glow(accent, 7), rz=a)
    paper = kit.mat("F2EFE6", 0.85)
    for k in range(9):
        B.box((-0.5 + k * 0.012, 2.72, 1.135 + k * 0.004), (0.3, 0.21, 0.003), paper, rz=0.1 * k)
    for mid, x, y, rz, s in (("desk_lamp_arm_01", -1.75, 3.05, 0.6, 0.9), ("classic_laptop", 0.95, 2.82, math.pi + 0.2, 1.0), ("stationery_supplies", 1.6, 3.0, 0.2, 1.0)):
        L.prop(mid, (x, y, 1.13), rz, s)
    kit.cube((0, 3.95, 0.175), (3.0, 1.8, 0.35), L.surface("dirty_carpet", 1.6, tint="2A1450"), bev=0.03)
    B.flush("newsdesk")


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
                        B.ball((x + side * 0.05, y, z + 1.05), 0.17, kit.mat("0C0A10", 0.7), 3, (1, 1, 1.2))
                        B.box((x + side * 0.05, y, z + 0.7), (0.25, 0.4, 0.45), kit.mat(random.choice(["1A1620", "221A2A", "141A24"]), 0.8))
    if camera:                                                          # the crew's side: a camera on its pedestal, lamps, cases
        x, y = -6.4, -0.6
        kit.cyl((x, y, 0.12), 0.55, 0.16, black, 32, bev=0.03)
        for k in range(3):
            a_ = k * 2.09; B.cyl((x + 0.42 * math.cos(a_), y + 0.42 * math.sin(a_), 0.07), 0.07, 0.06, kit.mat("111113", 0.8), 14, rot=(0, math.pi / 2, a_))
        B.cyl((x, y, 0.8), 0.12, 1.2, black, 20); B.cyl((x, y, 1.35), 0.075, 0.5, metal, 16)
        for r_ in (0.38,):                                               # steering ring
            kit.tube([(x + r_ * math.cos(q * math.tau / 16), y + r_ * math.sin(q * math.tau / 16), 1.12) for q in range(17)], 0.018, metal, "ring")
        grey = L.surface("brushed_concrete", 0.9, tint="4A4E57", keep=0.0, relief=0.2, coords="object")
        kit.cube((x, y, 1.78), (0.36, 0.95, 0.42), grey, bev=0.035); kit.cube((x - 0.2, y + 0.05, 1.78), (0.03, 0.6, 0.3), black, bev=0.01)
        kit.cyl((x, y + 0.72, 1.78), 0.15, 0.5, black, 32, rot=(math.pi / 2, 0, 0), bev=0.01); kit.cyl((x, y + 0.99, 1.78), 0.19, 0.12, black, 32, rot=(math.pi / 2, 0, 0))
        kit.cyl((x, y + 1.045, 1.78), 0.13, 0.02, kit.mat("1A1030", 0.03, 0.2, coat=1.0), 32, rot=(math.pi / 2, 0, 0))
        crt((x, y - 0.30, 2.0), 0.34, 0.0, "21E6FF")                      # viewfinder
        for e in (-1, 1):                                                # pan handles
            kit.tube([(x + e * 0.12, y - 0.4, 1.6), (x + e * 0.24, y - 0.8, 1.45), (x + e * 0.26, y - 1.15, 1.42)], 0.016, metal, "handle")
        kit.ball((x, y + 0.25, 2.03), 0.035, kit.glow("FF2020", 14), 12)
        for lx, ly, rz_ in ((-7.6, 2.2, 1.0), (7.4, 1.0, -1.0), (7.9, 3.4, -1.2)):
            L.prop("flood_lights", (lx, ly, 0), rz_, 1.35)
        L.prop("metal_tool_chest", (7.0, -0.8, 0), -0.5, 1.0); L.prop("Megaphone_01", (6.9, -0.8, L.size("metal_tool_chest")[2]), 0.4, 1.0)
        L.prop("vintage_suitcase", (-7.4, 0.8, 0), 0.6, 1.2); L.prop("bar_chair_round_01", (6.2, 0.3, 0), 0.3, 1.0); L.prop("Camera_01", (6.2, 0.3, L.size("bar_chair_round_01")[2]), 0.5, 1.6)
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
    """A contestant's podium: lacquered body on a kick plate, chrome trims, a blank score window, a big
    buzzer, a gooseneck microphone and a frame of lamps."""
    O = Vector(loc); body = kit.mat(SHOW[col], 0.25, coat=0.8, bump=0.04, scale=40); chrome = kit.mat("D7DBE2", 0.14, 1.0)
    kit.cube(O + Vector((0, 0, 1.45)), (2.5, 1.5, 2.5), body, bev=0.16); kit.cube(O + Vector((0, 0, 0.1)), (2.7, 1.7, 0.2), kit.mat("101014", 0.4, 0.5), bev=0.03)
    kit.cube(O + Vector((0, 0, 2.76)), (2.8, 1.8, 0.12), L.surface("oak_veneer_01", 1.4, rough=-0.3, coat=0.5), bev=0.04)
    for z in (0.32, 2.62):
        kit.cube(O + Vector((0, 0, z)), (2.56, 1.56, 0.05), chrome, bev=0.015)
    kit.cube(O + Vector((0, -0.76, 1.7)), (1.7, 0.08, 0.9), chrome, bev=0.03); kit.cube(O + Vector((0, -0.79, 1.7)), (1.56, 0.06, 0.76), kit.mat("08080A", 0.06, coat=1.0), bev=0.02)
    for k in range(5):                                                   # a level meter in the score window
        for j in range(6):
            B.box(O + Vector((-0.6 + k * 0.3, -0.825, 1.42 + j * 0.1)), (0.22, 0.01, 0.065), kit.glow(SHOW["lime" if j < 3 else "gold" if j < 5 else "hot"], 5) if j <= (k * 7 + len(col)) % 6 else kit.mat("1A1A20", 0.3))
    kit.cyl(O + Vector((0.6, -0.2, 2.87)), 0.24, 0.1, chrome, 32, bev=0.02); kit.ball(O + Vector((0.6, -0.2, 2.92)), (0.19, 0.19, 0.12), kit.mat("E0142A", 0.15, emit=0.8, coat=1.0, sample=False))
    kit.tube([tuple(O + Vector(q)) for q in ((-0.5, 0.1, 2.8), (-0.52, 0.05, 3.15), (-0.45, -0.15, 3.4), (-0.35, -0.3, 3.42))], 0.016, kit.mat("1A1A1D", 0.4, 0.6), "mic")
    kit.ball(O + Vector((-0.33, -0.34, 3.42)), 0.05, kit.mat("151517", 0.9, bump=0.8, scale=200))
    if bulbs:
        b = kit.glow("FFF5D0", 14)
        for k in range(11):
            for z in (0.5, 2.45):
                kit.ball(O + Vector((-1.05 + k * 0.21, -0.77, z)), 0.055, b, 8)
        for k in range(1, 9):
            for e in (-1, 1):
                kit.ball(O + Vector((e * 1.05, -0.77, 0.5 + k * 0.217)), 0.055, b, 8)


def prize_wheel(loc, r=4.0, n=12):
    """A carnival prize wheel: lacquered wedges with brass dividers and pegs, a lamp-lit rim, a domed hub,
    a leather flapper on top and an A-frame stand."""
    O = Vector(loc)
    cols = ["hot", "gold", "cyan", "lime", "violet", "blue"]; brass = kit.mat("D9A93F", 0.22, 1.0)
    kit.cyl(O + Vector((0, 0.12, 0)), r + 0.42, 0.34, kit.mat("7A1030", 0.3, coat=0.8), 72, rot=(math.pi / 2, 0, 0), bev=0.05)
    for i in range(n):
        a0, a1 = math.tau * i / n, math.tau * (i + 1) / n
        me = bpy.data.meshes.new("wedge"); arc = [(math.cos(a0 + (a1 - a0) * q / 6) * r, 0, math.sin(a0 + (a1 - a0) * q / 6) * r) for q in range(7)]
        me.from_pydata([(0, 0, 0), *arc], [], [tuple(range(8))]); o = bpy.data.objects.new("wedge", me); bpy.context.scene.collection.objects.link(o)
        o.location = O + Vector((0, -0.06, 0)); kit._finish(o, kit.mat(SHOW[cols[i % len(cols)]], 0.28, coat=0.7, emit=0.25, sample=False))
        c, s_ = math.cos(a0), math.sin(a0)
        kit.tube([tuple(O + Vector((c * 0.5, -0.09, s_ * 0.5))), tuple(O + Vector((c * r, -0.09, s_ * r)))], 0.035, brass, "divider")
        kit.cyl(O + Vector((c * r * 0.95, -0.22, s_ * r * 0.95)), 0.05, 0.3, brass, 12, rot=(math.pi / 2, 0, 0))
    kit.ball(O + Vector((0, -0.1, 0)), (0.62, 0.3, 0.62), brass, 32); bpy.ops.mesh.primitive_torus_add(major_radius=r + 0.04, minor_radius=0.09, major_segments=72, minor_segments=10, location=O + Vector((0, -0.08, 0)), rotation=(math.pi / 2, 0, 0))
    kit._finish(bpy.context.object, brass, smooth=True)
    for k in range(36):
        a = k * math.tau / 36; kit.ball(O + Vector((math.cos(a) * (r + 0.24), -0.1, math.sin(a) * (r + 0.24))), 0.085, kit.glow("FFF0C0", 12), 8)
    kit.cube(O + Vector((0, -0.25, r + 0.25)), (0.22, 0.08, 0.7), L.surface("brown_leather", 0.6), bev=0.03)
    for e in (-1, 1):
        kit.tube([tuple(O + Vector((0, 0.4, 0))), (O.x + e * 2.6, O.y + 0.8, 0.05)], 0.13, kit.mat("2A2A30", 0.35, 0.8), "stand")


def lights(hero=(0, 1.5, 1.6), power=1.0):
    """TV studio: bright warm key, pink and cyan rims, a follow spot from above."""
    h = Vector(hero)
    kit.area("key", h + Vector((-4, -7, 5)), h, 2600 * power, "FFF0DC", 4)
    kit.area("rim_a", h + Vector((5, 4, 3)), h, 2200 * power, SHOW["hot"], 2)
    kit.area("rim_b", h + Vector((-5, 4, 3)), h, 2000 * power, SHOW["cyan"], 2)
    kit.area("top", h + Vector((0, 0, 9)), h, 900 * power, "FFFFFF", 3)
    kit.area("fill", h + Vector((2, -8, 1)), h, 250 * power, "E8E0FF", 6)
