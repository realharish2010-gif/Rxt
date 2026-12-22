"""RXT Reel: "Bhaiya, why is your phone in fridge?" (Inked Cutout Diorama, Realistic)."""
import os, sys, math, random, tempfile
SKILL = os.environ.get("STYLE_SKILL", os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, SKILL)
import bpy, bmesh
from mathutils import Vector
from PIL import Image, ImageDraw
import kit, photo, render, film, inked
import setlib as L
import village as V
import dress
from typography import Overlay

FRAMES = 480                    # 16.0 s
F = film.Director.frame
kit.reset(seed=47)
S = render.setup(frames=FRAMES)
inked.look(warmth=0.16, contrast=1.2)
D = film.Director(S, FRAMES)
OPEN = inked.opening()          # this Reel: "vehicle"

# ------------------------------------------------------------------ people (one definition, used everywhere)
FLAT = dict(hair="quiff", hair_col="#2A1D1C", outfit="tshirt", outfit_col="#E0782C", accent_col="#2F7D74", glasses=True)


def fino(name, loc):
    return inked.Cutout(name, loc, look=inked.MR_FINO, seed=1, turn=0.22)


def flatmate(name, loc):
    return inked.Cutout(name, loc, height=1.62, look=FLAT, seed=4, turn=0.22)


# ------------------------------------------------------------------ hand-built props
def screen_image():
    """The cart on the phone: drawn shapes only (a headphone, price bars, a big buy button)."""
    path = os.path.join(tempfile.gettempdir(), "rxt_cart_164931.png")
    im = Image.new("RGB", (360, 720), (246, 241, 232))
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, 360, 92], fill=(30, 120, 110))
    d.line([(130, 30), (148, 30), (166, 62), (232, 62), (246, 40), (156, 40)], fill=(255, 255, 255), width=8)
    for x in (172, 224):
        d.ellipse([x - 8, 66, x + 8, 82], fill=(255, 255, 255))
    d.ellipse([236, 14, 286, 64], fill=(214, 52, 52))
    d.line([(261, 24), (261, 46)], fill=(255, 255, 255), width=8); d.ellipse([256, 49, 266, 59], fill=(255, 255, 255))
    d.rounded_rectangle([30, 122, 330, 440], radius=28, fill=(255, 255, 255))
    d.arc([88, 165, 272, 385], 180, 360, fill=(32, 28, 36), width=28)
    for x in (70, 236):
        d.rounded_rectangle([x, 265, x + 56, 385], radius=24, fill=(208, 40, 60))
        d.rounded_rectangle([x + 14, 285, x + 42, 365], radius=12, fill=(120, 20, 36))
    d.rounded_rectangle([40, 470, 290, 500], radius=12, fill=(80, 74, 84))
    d.rounded_rectangle([40, 522, 200, 548], radius=12, fill=(160, 152, 160))
    d.rounded_rectangle([34, 590, 326, 680], radius=44, fill=(246, 186, 36))
    d.polygon([(160, 612), (160, 658), (204, 635)], fill=(40, 30, 20))
    im.save(path)
    return path


def shoe_screen():
    """The flatmate's own cart: a pair of sneakers."""
    path = os.path.join(tempfile.gettempdir(), "rxt_cart2_164931.png")
    im = Image.open(screen_image()).convert("RGB")
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([30, 122, 330, 440], radius=28, fill=(255, 255, 255))
    for dx, dy, col in ((34, -46, (44, 92, 170)), (0, 36, (58, 120, 214))):
        d.polygon([(66 + dx, 250 + dy), (122 + dx, 238 + dy), (168 + dx, 282 + dy), (262 + dx, 304 + dy), (270 + dx, 344 + dy), (62 + dx, 344 + dy)], fill=col)
        d.rounded_rectangle([58 + dx, 336 + dy, 278 + dx, 366 + dy], radius=15, fill=(32, 28, 36))
        for k in range(3):
            d.line([(128 + dx + k * 22, 262 + dy + k * 12), (114 + dx + k * 22, 286 + dy + k * 12)], fill=(255, 255, 255), width=8)
    im.save(path)
    return path


def screen_mat(strength, shoes=False):
    name = f"cartscreen_{strength}_{shoes}"
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    t = nt.nodes.new("ShaderNodeTexImage"); t.image = bpy.data.images.load(shoe_screen() if shoes else screen_image(), check_existing=True)
    e = nt.nodes.new("ShaderNodeEmission"); e.inputs["Strength"].default_value = strength
    o = nt.nodes.new("ShaderNodeOutputMaterial")
    nt.links.new(t.outputs["Color"], e.inputs["Color"]); nt.links.new(e.outputs[0], o.inputs["Surface"])
    return m


def phone(loc, s=1.0, strength=1.0, rz=0.0, tilt=0.0, shoes=False):
    """A phone standing upright facing -y, its centre at loc."""
    w, h = 0.15 * s, 0.30 * s
    with inked._Collect() as c:
        inked.box((0, 0, 0), (w, 0.022 * s, h), inked.car_paint("22232A"), bevel=0.45, seg=4)
        me = bpy.data.meshes.new("screen")
        x, z = w * 0.45, h * 0.46
        y = -0.0125 * s
        me.from_pydata([(-x, y, -z), (x, y, -z), (x, y, z), (-x, y, z)], [], [(0, 1, 2, 3)])
        me.uv_layers.new(name="uv").data.foreach_set("uv", [0, 0, 1, 0, 1, 1, 0, 1])
        me.materials.append(screen_mat(strength, shoes))
        o = bpy.data.objects.new("screen", me); bpy.context.scene.collection.objects.link(o)
    p = inked.pivot(c.objs, loc, rz)
    p.rotation_euler = (tilt, 0, rz)
    return p


def headphones(loc, col, s=1.0, tilt=0.0):
    """Over-ear headphones hung on the wall, facing -y: a padded band, two cups with soft cushions."""
    x0, y0, z0 = loc
    P = inked.car_paint(col); leather = inked._noise_mat("hp_leather", "2A2226", 0.55, var=0.05, coat=0.2)
    band = [(x0 + math.cos(a) * 0.17 * s, y0, z0 + math.sin(a) * 0.2 * s) for a in [math.pi * i / 20 for i in range(21)]]
    photo.cable(band, 0.022 * s, m=P, sag=0)
    photo.cable([(x, y - 0.012 * s, z - 0.025 * s) for x, y, z in band[4:-4]], 0.02 * s, m=leather, sag=0)
    for side in (-1, 1):
        cx = x0 + side * 0.17 * s
        photo.cable([(cx, y0, z0 + 0.02 * s), (cx, y0, z0 - 0.07 * s)], 0.011 * s, m=inked.chrome(), sag=0)
        inked.ball((cx, y0 - 0.015 * s, z0 - 0.1 * s), 1.0, P, scale=(0.072 * s, 0.05 * s, 0.098 * s))
        inked.torus((cx - side * 0.012 * s, y0 - 0.052 * s, z0 - 0.1 * s), 0.048 * s, 0.02 * s, leather, rot=(math.pi / 2, 0, 0))
        inked.ball((cx, y0 - 0.06 * s, z0 - 0.1 * s), 0.02 * s, inked.chrome(), scale=(1, 0.5, 1))
    inked.cyl((x0, y0 + 0.02, z0 + 0.205 * s), 0.012, 0.09, inked.gold(), rot=(math.pi / 2, 0, 0), verts=12)


def clock(loc, r=0.2):
    """A wall clock that says 2 o'clock (no numerals, just the marks and hands)."""
    x, y, z = loc
    inked.cyl((x, y, z), r, 0.06, inked.dark_wood("5A2A22"), rot=(math.pi / 2, 0, 0), verts=48)
    inked.cyl((x, y - 0.035, z), r * 0.86, 0.012, inked.paint("F2EAD6", 0.5), rot=(math.pi / 2, 0, 0), verts=48, bevel=0)
    ink = inked.paint("1E1A20", 0.5)
    for k in range(12):
        a = k * math.tau / 12
        inked.box((x + math.sin(a) * r * 0.7, y - 0.045, z + math.cos(a) * r * 0.7), (0.012, 0.006, 0.035 if k % 3 == 0 else 0.02), ink, rot=(0, a, 0))
    for ang, ln, wd in ((60, r * 0.45, 0.022), (0, r * 0.66, 0.014)):
        a = math.radians(ang)
        inked.box((x + math.sin(a) * ln / 2, y - 0.055, z + math.cos(a) * ln / 2), (wd, 0.008, ln), ink, rot=(0, a, 0))
    inked.ball((x, y - 0.062, z), 0.018, inked.gold())


def fridge(x, yf):
    """A rounded old fridge, front at y = yf, standing open. Returns the door pivot (hinge on the left)."""
    W, Dp, H = 0.78, 0.62, 1.62
    en = inked.car_paint("BFD9C4"); white = inked.ceramic("C9D2D2"); ch = inked.chrome()
    zb = 0.1
    for dx in (-0.3, 0.3):
        inked.cyl((x + dx, yf + 0.08, 0.05), 0.035, 0.1, ch)
        inked.cyl((x + dx, yf + Dp - 0.1, 0.05), 0.035, 0.1, ch)
    inked.box((x, yf + Dp - 0.05, zb + H / 2), (W, 0.1, H), en, bevel=0.3)
    for s in (-1, 1):
        inked.box((x + s * (W / 2 - 0.045), yf + Dp / 2, zb + H / 2), (0.09, Dp, H), en, bevel=0.45, seg=5)
    inked.box((x, yf + Dp / 2, zb + H - 0.06), (W - 0.02, Dp, 0.13), en, bevel=0.45, seg=5)
    inked.box((x, yf + Dp / 2, zb + 0.1), (W - 0.02, Dp, 0.2), en, bevel=0.2)
    # the white inside
    inked.box((x, yf + Dp - 0.11, zb + H / 2), (W - 0.18, 0.02, H - 0.3), white, bevel=0.1)
    for s in (-1, 1):
        inked.box((x + s * (W / 2 - 0.095), yf + Dp / 2 - 0.02, zb + H / 2), (0.012, Dp - 0.12, H - 0.3), white, bevel=0.1)
    shelf_m = inked.chrome()
    for z in (0.58, 0.96, 1.33):
        inked.box((x, yf + 0.04, z), (W - 0.19, 0.025, 0.025), shelf_m, bevel=0.3)
        inked.box((x, yf + 0.27, z - 0.008), (W - 0.19, 0.46, 0.008), white, bevel=0.1)
    # what lives in it
    photo.vessel("bottle", (x - 0.19, yf + 0.22, 1.33), inked.ceramic("F8F6EE"), s=0.9)
    photo.vessel("jar", (x + 0.1, yf + 0.25, 1.33), s=0.95)
    photo.vessel("bowl", (x + 0.23, yf + 0.14, 1.33), inked.ceramic("2F6F9A"))
    photo.vessel("jar", (x + 0.2, yf + 0.3, 0.96), s=1.1)
    photo.vessel("pot", (x - 0.14, yf + 0.3, 0.58), photo.steel("B87B3E"), s=1.0)
    for k, (dx, dy) in enumerate(((0.1, 0.16), (0.2, 0.22), (0.16, 0.34))):
        L.prop("lemon", (x + dx, yf + dy, 0.58), rz=k, s=0.9)
    for k, (dx, col) in enumerate(((-0.2, "C83A2E"), (-0.07, "3E8A3A"), (0.06, "D9A02E"))):
        inked.cyl((x + dx, yf + 0.25, 0.31 + 0.02 * (k % 2)), 0.05, 0.16, inked.ceramic(col))
    for k in range(4):
        inked.ball((x + 0.19 + 0.0 * k, yf + 0.14 + k * 0.08, 0.34), 0.036, inked.ceramic("E9C9A6"), scale=(1, 1, 1.25))
    # the little lamp inside
    inked.box((x, yf + 0.14, zb + H - 0.15), (0.2, 0.1, 0.03), kit.glow("DFF4FF", 6.0), bevel=0.3)
    lamp = bpy.data.lights.new("fridge_light", "AREA"); lamp.energy = 0.6; lamp.color = (0.55, 0.78, 1.0); lamp.size = 0.3
    lo = bpy.data.objects.new("fridge_light", lamp); lo.location = (x, yf + 0.1, zb + H - 0.19); bpy.context.scene.collection.objects.link(lo)
    # the door: built from its hinge
    with inked._Collect() as c:
        inked.box((W / 2, -0.04, H / 2), (W, 0.09, H), en, bevel=0.45, seg=5)
        inked.box((W / 2, 0.012, H / 2), (W - 0.12, 0.012, H - 0.16), white, bevel=0.2)
        for z in (0.3, 0.72, 1.14):
            inked.box((W / 2, 0.07, z), (W - 0.18, 0.1, 0.02), white, bevel=0.3)
            inked.box((W / 2, 0.115, z + 0.07), (W - 0.18, 0.012, 0.025), ch, bevel=0.4)
        for k, (dx, z, col) in enumerate(((0.22, 0.31, "C83A2E"), (0.38, 0.31, "E8E4DA"), (0.54, 0.73, "3E8A3A"), (0.3, 1.15, "D9A02E"))):
            inked.cyl((dx, 0.065, z + 0.1), 0.038, 0.18, inked.ceramic(col))
            inked.cyl((dx, 0.065, z + 0.215), 0.016, 0.05, ch)
        photo.cable([(W - 0.09, -0.09, 0.72), (W - 0.09, -0.135, 0.76), (W - 0.09, -0.135, 1.12), (W - 0.09, -0.09, 1.16)], 0.018, m=ch, sag=0)
        inked.cyl((W / 2 - 0.1, -0.09, 1.32), 0.06, 0.012, inked.paint("D8342C", 0.4), rot=(math.pi / 2, 0, 0))
        inked.cyl((W / 2 + 0.06, -0.09, 1.24), 0.05, 0.012, inked.paint("F2B824", 0.4), rot=(math.pi / 2, 0, 0))
        inked.box((W / 2 - 0.02, -0.09, 1.0), (0.2, 0.006, 0.26), inked.paint("F4EEDC", 0.7), rot=(0, 0.08, 0))
        for k in range(5):
            inked.box((W / 2 - 0.02, -0.095, 1.09 - k * 0.04), (0.14, 0.003, 0.008), inked.paint("5B6A8A", 0.7), rot=(0, 0.08, 0))
    door = inked.pivot(c.objs, (x - W / 2, yf, zb), 0.0)
    return door


class Scooter(inked.Roadster):
    """A detailed old step-through scooter (faces +x): curved leg shield, headlamp, mirrors, bulbous side
    panels, stitched seat, spoked wheels with whitewalls. Skids in with inked.Roadster's skid_in."""
    WR = 0.21

    def __init__(self, col="B3202E", cream="F1E4C8"):
        P = inked.car_paint(col); C = inked.car_paint(cream); CH = inked.chrome(); R = inked.rubber()
        DK = inked._noise_mat("cardark", "2A2228", 0.6, var=0.0)
        SE = inked._noise_mat("sc_seat", "4A2A1E", 0.5, var=0.05, coat=0.25)
        LAMP = inked.glass_glow("FFF1C8", 5.0); TAIL = inked._noise_mat("sc_tail", "C81E28", 0.2, var=0.0, emit="FF3020", estr=2.0)
        WW = inked._noise_mat("whitewall", "F4F0E6", 0.6, var=0.0)
        self.wheels = []
        box, cyl, ball, torus = inked.box, inked.cyl, inked.ball, inked.torus
        with inked._Collect() as c:
            # leg shield: a curved pressed sheet, leaning back
            bm = bmesh.new(); G = []
            nz, ny = 14, 12
            for i in range(nz + 1):
                u = i / nz; z = 0.22 + 0.66 * u; half = 0.25 - 0.13 * u ** 2.4
                row = []
                for j in range(ny + 1):
                    v = j / ny * 2 - 1
                    row.append(bm.verts.new((0.47 - 0.14 * u - 0.09 * abs(v) ** 2.2, v * half, z)))
                G.append(row)
            for i in range(nz):
                for j in range(ny):
                    f = bm.faces.new((G[i][j], G[i][j + 1], G[i + 1][j + 1], G[i + 1][j])); f.smooth = True
            me = bpy.data.meshes.new("shield"); bm.to_mesh(me); bm.free(); me.materials.append(P)
            sh = bpy.data.objects.new("shield", me); bpy.context.scene.collection.objects.link(sh)
            md = sh.modifiers.new("t", "SOLIDIFY"); md.thickness = 0.022; md.offset = 0
            md = sh.modifiers.new("s", "SUBSURF"); md.levels = md.render_levels = 1
            for v in (-1, 1):
                photo.cable([(0.47 - 0.14 * u - 0.09, v * (0.25 - 0.13 * u ** 2.4), 0.22 + 0.66 * u) for u in [k / 12 for k in range(13)]], 0.011, m=CH, sag=0)
            for k in range(3):
                box((0.478 - 0.03 * k, 0, 0.45 + 0.09 * k), (0.014, 0.12 - 0.03 * k, 0.018), CH, bevel=0.4, seg=2)
            # front fork, mudguard, head
            inked._wing(0.66, 0.0, self.WR, P, front=True, width=0.17)
            for v in (-0.075, 0.075):
                photo.cable([(0.66, v, self.WR), (0.52, v * 0.5, 0.62)], 0.017, m=CH, sag=0)
            photo.cable([(0.54, 0, 0.55), (0.34, 0, 0.99)], 0.04, m=P, sag=0)
            ball((0.33, 0, 1.01), 0.125, P, scale=(1.15, 1.0, 0.86))
            cyl((0.465, 0, 1.01), 0.082, 0.03, LAMP, rot=(0, math.pi / 2, 0), verts=40)
            torus((0.475, 0, 1.01), 0.087, 0.015, CH, rot=(0, math.pi / 2, 0))
            cyl((0.3, 0, 1.06), 0.018, 0.66, CH, rot=(math.pi / 2, 0, 0))
            for s in (-1, 1):
                cyl((0.3, s * 0.34, 1.06), 0.028, 0.13, R, rot=(math.pi / 2, 0, 0))
                photo.cable([(0.31, s * 0.2, 1.07), (0.3, s * 0.25, 1.18), (0.3, s * 0.3, 1.27)], 0.008, m=CH, sag=0)
                cyl((0.3, s * 0.32, 1.29), 0.055, 0.022, CH, rot=(0, math.pi / 2, 0), verts=28)
                cyl((0.314, s * 0.32, 1.29), 0.046, 0.008, inked.glass(), rot=(0, math.pi / 2, 0), verts=28)
            # floor board
            box((0.12, 0, 0.21), (0.62, 0.4, 0.055), P, bevel=0.4, seg=3)
            for k in range(5):
                box((0.12, -0.14 + k * 0.07, 0.245), (0.5, 0.022, 0.014), R, bevel=0.4, seg=1)
            # rear body: spine and two round side cowls
            box((-0.45, 0, 0.47), (0.66, 0.26, 0.34), P, bevel=0.45, seg=5)
            for s in (-1, 1):
                ball((-0.53, s * 0.13, 0.43), 1.0, P, scale=(0.37, 0.14, 0.23), sub=4)
                photo.cable([(-0.87, s * 0.235, 0.43), (-0.6, s * 0.272, 0.45), (-0.3, s * 0.255, 0.44), (-0.2, s * 0.2, 0.43)], 0.009, m=CH, sag=0)
                for k in range(5):
                    box((-0.66 + k * 0.05, s * 0.262, 0.5), (0.016, 0.018, 0.085), DK, bevel=0.4, seg=1)
                ball((-0.4, s * 0.263, 0.36), 0.028, CH, scale=(1.6, 0.5, 1.0))
            box((-0.42, 0, 0.69), (0.66, 0.25, 0.1), SE, bevel=0.45, seg=5)
            photo.cable([(-0.73, -0.11, 0.72), (-0.45, -0.128, 0.725), (-0.12, -0.11, 0.72)], 0.006, m=C, sag=0)
            photo.cable([(-0.73, 0.11, 0.72), (-0.45, 0.128, 0.725), (-0.12, 0.11, 0.72)], 0.006, m=C, sag=0)
            photo.cable([(-0.76, -0.12, 0.66), (-0.93, -0.1, 0.7), (-0.93, 0.1, 0.7), (-0.76, 0.12, 0.66)], 0.012, m=CH, sag=0)
            cyl((-0.9, 0, 0.53), 0.05, 0.035, TAIL, rot=(0, math.pi / 2, 0), verts=24)
            box((-0.93, 0, 0.38), (0.018, 0.2, 0.1), C, bevel=0.3, seg=2)
            inked._wing(-0.6, 0.0, self.WR, P, front=False, width=0.2)
            cyl((-0.82, 0.14, 0.18), 0.045, 0.34, CH, rot=(0, math.pi / 2, 0))
            photo.cable([(0.05, 0.19, 0.2), (0.02, 0.27, 0.03)], 0.014, m=CH, sag=0)
        self.parts = c.objs
        for x in (0.66, -0.6):
            w = kit.empty((x, 0, self.WR), "wheel"); self.wheels.append(w)
            with inked._Collect() as cw:
                torus((0, 0, 0), self.WR - 0.062, 0.062, R, rot=(math.pi / 2, 0, 0), maj=56, mn=16)
                for s in (-1, 1):
                    torus((0, s * 0.045, 0), self.WR - 0.085, 0.018, WW, rot=(math.pi / 2, 0, 0))
                    torus((0, s * 0.035, 0), self.WR - 0.112, 0.012, CH, rot=(math.pi / 2, 0, 0))
                    ball((0, s * 0.045, 0), 0.036, CH, scale=(1, 0.6, 1))
                for k in range(8):
                    a = k * math.pi / 4
                    cyl((0.05 * math.cos(a), 0, 0.05 * math.sin(a)), 0.009, 0.1, CH, rot=(0, -a + math.pi / 2, 0), verts=8, bevel=0.0)
            for p in cw.objs:
                loc = Vector(p.location); p.parent = w; p.location = loc
        self.rig = kit.empty((0, 0, 0), "car_rig")
        self.body = kit.empty((0, 0, 0), "car_body"); self.body.parent = self.rig
        for o in self.parts:
            if o.parent is None:
                o.parent = self.body
        for w in self.wheels:
            w.parent = self.rig
        self.seats = {"driver": (-0.34, -0.14, 0.73)}
        self.g = self.rig

    def wheel_point(self, which="rear_near", f=None):
        return {"rear_near": (-0.6, -0.03, 0.02), "rear_far": (-0.6, 0.03, 0.02), "front_near": (0.66, -0.02, 0.02),
                "front_far": (0.66, 0.02, 0.02), "exhaust": (-1.0, 0.14, 0.18)}[which]


def night_bulb(loc, watts):
    """A warm lamp just outside the picture (a yard light over the camera's shoulder)."""
    d = bpy.data.lights.new("yard_lamp", "AREA"); d.energy = watts; d.color = (1.0, 0.78, 0.55); d.size = 0.7
    o = bpy.data.objects.new("yard_lamp", d); o.location = loc; bpy.context.scene.collection.objects.link(o)
    o.rotation_euler = (Vector((0.0, 1.0, 1.0)) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    return o


def moon_light(energy, col=(0.45, 0.62, 1.0), rot=(math.radians(55), 0, math.radians(-40))):
    d = bpy.data.lights.new("moon", "SUN"); d.energy = energy; d.color = col; d.angle = math.radians(1.0)
    o = bpy.data.objects.new("moon", d); bpy.context.scene.collection.objects.link(o); o.rotation_euler = rot
    return o


# ================================================================== PLACE 1: the courtyard kitchen, 2 AM
YF = 1.5
FX = -0.12
with D.place("aangan", exposure=2.0):
    photo.light("night_lamps", haze=0.002, glow=("3A5CB0", 0.22))
    moon_light(0.55)
    f1 = fino("fino", (1.0, 0.8, 0))
    m1 = flatmate("chotu", (-0.74, 0.62, 0))
    kit.plane((0, 0, 0), (16, 12), L.surface("red_sandstone_tiles", 1.7, tint="B8795A", keep=0.45, dirt=0.5))
    photo.bulb((3.2, -0.7, 1.6), 14.0)                                      # out of frame: lights the tyre smoke
    wall = L.surface("painted_plaster_wall", 2.4, tint="2F7D74", keep=0.4, dirt=0.7)
    dado = L.surface("peeling_painted_wall", 2.0, tint="E3D3AE", keep=0.5, dirt=0.7)
    wy = YF + 0.66
    inked.box((0, wy + 0.15, 1.75), (7.4, 0.3, 3.5), wall, bevel=0.01)
    inked.box((0, wy - 0.012, 0.42), (7.4, 0.03, 0.84), dado, bevel=0.2)
    inked.box((0, wy - 0.04, 0.87), (7.4, 0.06, 0.07), inked.dark_wood("7A3A22"), bevel=0.2)
    # tiled eave over the kitchen
    tiles = [L.surface("clay_roof_tiles_02", 1.0, tint=t, keep=0.4, coords="object") for t in ("A8553A", "B9674A", "8E4634")]
    inked.box((0, wy - 0.22, 2.86), (7.4, 0.6, 0.06), L.surface("weathered_brown_planks", 1.2, tint="6A4A33"), bevel=0.1)
    for k in range(52):
        x = -3.6 + k * 0.14
        inked.cyl((x, wy - 0.28, 2.94), 0.062, 0.74, tiles[(k * 5) % 3], rot=(math.pi / 2 + 0.2, 0, 0), verts=14, bevel=0.05)
    for k in range(13):
        inked.box((-3.4 + k * 0.57, wy - 0.3, 2.79), (0.08, 0.55, 0.1), inked.dark_wood("4E2E20"), bevel=0.15)
    # window with a warm light and teal shutters (left), a curtained door (right)
    inked.box((-2.0, wy - 0.02, 1.75), (0.8, 0.03, 0.9), kit.glow("FFB65C", 0.55), bevel=0.0)
    for k in range(6):
        inked.cyl((-2.32 + k * 0.128, wy - 0.06, 1.75), 0.01, 0.9, inked.paint("2A2623", 0.5), verts=8)
    sh = L.surface("wood_peeling_paint_weathered", 0.9, tint="E8D9B0", keep=0.3, coords="object")
    for x in (-2.0, ):
        for s in (-1, 1):
            inked.box((x + s * 0.63, wy - 0.05, 1.75), (0.36, 0.05, 0.96), sh, bevel=0.1)
            for k in range(14):
                inked.box((x + s * 0.63, wy - 0.085, 1.34 + k * 0.063), (0.27, 0.02, 0.028), sh, bevel=0.2, rot=(0.5, 0, 0))
        inked.box((x, wy - 0.05, 2.25), (1.75, 0.09, 0.09), inked.dark_wood("5A3422"), bevel=0.2)
        inked.box((x, wy - 0.07, 1.26), (1.75, 0.16, 0.07), inked.stone("C9B592"), bevel=0.2)
    inked.box((2.25, wy - 0.02, 1.05), (0.95, 0.04, 2.1), inked.paint("161218", 0.9), bevel=0.0)
    for k in range(9):
        inked.cyl((1.86 + k * 0.098, wy - 0.08 - 0.02 * (k % 2), 1.04), 0.055, 2.06, inked.fabric("C9542E"), verts=12, bevel=0.0)
    photo.cable([(1.72, wy - 0.12, 2.1), (2.78, wy - 0.12, 2.1)], 0.016, m=inked.gold(), sag=0)
    for dx in (-0.55, 0.55):
        inked.box((2.25 + dx, wy - 0.05, 1.08), (0.12, 0.09, 2.2), inked.dark_wood("5A3422"), bevel=0.2)
    inked.box((2.25, wy - 0.05, 2.22), (1.3, 0.09, 0.12), inked.dark_wood("5A3422"), bevel=0.2)
    # the fridge, open, with the phone glowing on its shelf
    door1 = fridge(FX, YF)
    PHONE1 = (FX + 0.02, YF + 0.13, 1.12)
    phone(PHONE1, s=1.3, strength=0.55, tilt=-0.06)
    # on top of the fridge
    L.prop("wicker_basket_01", (FX - 0.12, YF + 0.3, 1.73), rz=0.3)
    L.prop("bananas", (FX - 0.12, YF + 0.3, 1.8), rz=0.2, s=0.55)
    L.prop("brass_vase_02", (FX + 0.24, YF + 0.32, 1.72), s=0.8)
    # kitchen shelves with steel and brass, a clock that says two
    for z, seed in ((1.55, 3), (2.0, 4)):
        inked.box((1.05, wy - 0.14, z), (0.9, 0.26, 0.04), inked.dark_wood("6A3A24"), bevel=0.2)
        for k, x in enumerate((0.7, 0.9, 1.1, 1.3, 1.43)):
            kind = ("jar", "tumbler", "jar", "pot", "tumbler")[(k + seed) % 5]
            photo.vessel(kind, (x, wy - 0.15, z + 0.02), photo.steel("B87B3E") if (k + seed) % 3 == 0 else None, s=0.8 if kind == "pot" else 1.0)
    clock((-0.85, wy - 0.05, 2.42), 0.21)
    for k, (x, col) in enumerate(((0.62, "brass_pan_01"), (1.2, "brass_pan_01"))):
        L.prop("brass_pan_01", (x, wy - 0.07, 1.18), rz=0, rot=(math.radians(92), 0, 0))
    photo.cloth("towel", (1.05, wy - 0.3, 1.05), "fabric_pattern_05", "C9A24A", s=0.6)
    # the courtyard floor's life
    L.prop("small_lpg_tank", (-1.55, 1.85, 0), rz=0.3); L.prop("brass_pot_01", (-1.5, 1.9, 0.6), s=1.0)
    L.prop("wooden_stool_01", (-1.55, 0.95, 0), rz=0.5); photo.vessel("pot", (-1.55, 0.95, 0.42), photo.steel("B87B3E"))
    L.prop("planter_pot_clay", (-2.1, 1.7, 0), s=1.6); L.prop("potted_plant_02", (-2.15, 1.0, 0), s=1.05)
    L.prop("potted_plant_01", (1.45, 1.9, 0), s=0.95); L.prop("wooden_bucket_01", (2.0, 1.35, 0), rz=1.2)
    L.prop("plastic_broom", (-2.6, 1.9, 0), rot=(math.radians(-9), 0, 0.3)); L.prop("wooden_crate_01", (2.65, 1.5, 0), rz=0.6)
    L.prop("watering_can_metal_01", (2.1, 0.5, 0), rz=2.2); L.prop("potted_plant_04", (2.65, 1.5, 0.3), s=1.4)
    L.prop("wicker_basket_02", (-1.95, 0.35, 0), rz=0.8)
    for x, y, rz in ((-1.25, 0.15, 0.4), (-1.08, 0.2, 0.15)):      # two slippers
        inked.box((x, y, 0.025), (0.11, 0.27, 0.035), inked.rubber(), rz=rz, bevel=0.45)
        photo.cable([(x - 0.045, y + 0.02, 0.05), (x, y + 0.08, 0.085), (x + 0.045, y + 0.02, 0.05)], 0.009, m=inked.paint("2E6BB0"), sag=0)
    # side walls of the yard
    side = L.surface("peeling_painted_wall", 2.4, tint="5E938A", keep=0.5, dirt=0.7)
    for s in (-1, 1):
        inked.box((s * 3.75, -0.6, 1.5), (0.3, 6.2, 3.0), side, bevel=0.01)
        photo.ivy((s * 3.59, 1.9), (s * 3.59, -0.6), up=3.0, normal=(-s, 0, 0), seed=3 + s)
    # washing on a line, hanging bulb, cables
    photo.cable([(-3.6, 1.25, 2.95), (3.6, 1.45, 3.05)], 0.006, col="B9AE98", sag=0.04)
    for k, (x, col) in enumerate(((-2.5, "C9542E"), (-1.75, "E8D9B0"), (2.05, "2E6BB0"), (2.75, "D9A02E"))):
        photo.cloth("line", (x, 1.3 + 0.03 * k, 2.93), "rough_linen", col, s=0.55)
    photo.bulb((-1.28, wy - 0.3, 2.42), 5.0, cord=0.35)
    photo.bulb((1.72, wy - 0.3, 2.45), 3.0, cord=0.3)
    night_bulb((1.4, -2.0, 2.7), 42)
    night_bulb((-2.4, -0.8, 2.1), 9)
    for x, y, w, tint, k in ((-6.6, 6.0, 2, "7A6A9A", 4), (-0.4, 7.2, 2, "5A78A8", 6), (5.0, 6.2, 2, "9A6A70", 7)):
        L.building(x, y, z=-0.5, bays=w, floors=2 if k != 6 else 3, tint=tint, lit=0.3, seed=k)
    photo.tree((-2.2, 5.2, 0), 6.0, 0, rz=1.0)
    photo.lamp((0.0, 3.4, 5.4), (0.0, 6.6, 3.0), 70, col="8AA8FF", angle=150, hood=None)
    dress.flush("aangan_dress")
    photo.litter((-3.4, 3.4, -2.4, 2.0), 260, kind="floor", seed=4)
    # a striped cotton durrie in the foreground (flat: it breaks up the floor and hides nobody)
    mat_rz = 0.14
    stripes = ("7A2A2E", "E6D7B0", "2F6A66", "E6D7B0", "C9902E", "E6D7B0", "7A2A2E", "E6D7B0", "2F6A66", "7A2A2E")
    for k, col in enumerate(stripes):
        off = -0.36 + k * 0.08
        inked.box((0.14 - math.sin(mat_rz) * off, -0.72 + math.cos(mat_rz) * off, 0.012), (1.5, 0.081, 0.014), inked.fabric(col), rz=mat_rz, bevel=0.15)
    for end in (-1, 1):
        for k in range(26):
            off, run = -0.38 + k * 0.0304, end * 0.79
            inked.box((0.14 + math.cos(mat_rz) * run - math.sin(mat_rz) * off, -0.72 + math.sin(mat_rz) * run + math.cos(mat_rz) * off, 0.01),
                      (0.09, 0.009, 0.006), inked.fabric("E6D7B0"), rz=mat_rz, bevel=0.2)
    # something close to the lens in the low corners
    L.prop("wooden_crate_01", (-0.93, -0.9, 0), rz=0.35, s=0.75); photo.vessel("pot", (-0.88, -0.9, 0.23), photo.steel("B87B3E"), s=1.15)
    L.prop("potted_plant_02", (1.62, -0.75, 0), rz=1.3, s=0.6)
    photo.cable([(-0.66, -0.9, 3.6), (-0.66, -0.9, 2.55)], 0.005, col="8A7A5A", sag=0)    # a hanging fern near the lens
    L.prop("planter_pot_clay", (-0.66, -0.9, 2.38), s=0.8)
    L.bush((-0.66, -0.9, 2.56), r=0.17, col="4F7A34", seed=31, leaves=700)
    for k in range(5):
        L.bush((-0.66 + 0.09 * (k - 2), -0.95, 2.34 - 0.05 * (k % 3)), r=0.065, col="5E8A3A", seed=40 + k, leaves=130)
    photo.stains(-3.6, 3.6, wy - 0.03, 1.0, 2.8, n=12, seed=6, strength=0.45)
    photo.air((0, -0.4, 1.6), (7.2, 5.2, 3.2), 0.018, col="9FB4D8", motes=0, wisps=0.6)

    # ---- acting: the scooter skids in to the open fridge
    sc = Scooter()
    sc.skid_in(F(0.0), F(1.45), start=(1.38, 0.08), stop=(0.68, 0.62), yaw0=178, yaw1=212, ground=0.004, seed=9)
    inked.dust(lambda k: sc.world((-0.6, 0.0, 0.05), k), F(0.0), F(1.0), every=2, size=1.3, seed=21, col="D9C2A6")
    f1.ride(sc)
    f1.face(1, eyes="squeeze", mouth="wide", brows=10, brow_up=20)
    f1.gesture(1, "palm", "left")
    f1.face(F(1.5), eyes="surprised", mouth="small", brows=12, brow_up=25)
    f1.face(F(2.95), eyes="squeeze", mouth="wide", brows=-8, brow_up=0)
    f1.gesture(F(2.95), "point", "left")
    f1.face(F(4.0), eyes="dot", mouth="frown", brows=-10)
    f1.talk(F(2.3), F(3.95))
    m1.face(1, eyes="surprised", mouth="wide", brows=10, brow_up=30)
    m1.gesture(1, "point", "right")
    m1.talk(F(0.05), F(1.95))
    m1.face(F(2.0), eyes="surprised", mouth="small", brows=8, brow_up=20)
    m1.gesture(F(3.2), "palm", "both")
    # the door: wide open, then slammed shut on "my cart"
    for t, a in ((0.0, -136), (2.95, -136), (3.05, -142), (3.4, 0), (3.5, -7), (3.62, 0), (4.6, 0)):
        door1.rotation_euler = (0, 0, math.radians(a)); door1.keyframe_insert("rotation_euler", frame=F(t))
    # cold air rolling out while it stands open
    photo.smoke(lambda f: Vector((FX + 0.05, YF + 0.02, 0.5)), F(0.0), F(3.0), every=4, life=34, r0=0.07, r1=0.3, rise=-0.22,
                push=(0.0, -0.35, 0.0), spread=0.2, col="DCEBFF", density=0.3, seed=12)
    for o in bpy.data.objects:          # at night the clouds have no sun on them: lift their colour so they read pale, not black
        if o.name.startswith("photo_smoke"):
            o["col"] = [c * 5.0 for c in o["col"]]
            o["density"] = o["density"] * 0.55


# ================================================================== PLACE 2: Fino's room, the evidence
with D.place("room", exposure=1.95,bounds=((-1.85, -2.4, 0), (1.85, 2.6, 2.8))):
    photo.room(3.8, 2.6, 2.85, back=2.6, wall=("painted_plaster_wall", "3457A8"), dado=("peeling_painted_wall", "E6D9B8"), dado_h=0.82,
               floor=("wood_floor_worn", "A87A52"), ceiling="D9D2C4", windows=((-1, 1.3, 1.65, 1.0, 1.2),), bars="grille")
    photo.light("night_lamps", haze=0.001)
    f2 = fino("fino_room", (0.62, 1.05, 0))
    m2 = flatmate("chotu_room", (-0.66, 1.15, 0))
    # four pairs already on the wall
    for x, z, col, s in ((-0.5, 2.13, "C22A38", 1.22), (0.18, 2.13, "E3A41F", 1.22), (-0.5, 1.56, "2A2A33", 1.22), (0.18, 1.56, "2E8C78", 1.22)):
        headphones((x, 2.53, z), col, s)
    inked.box((-0.16, 2.575, 1.85), (1.3, 0.03, 1.25), L.surface("plywood", 1.1, tint="D8B98A"), bevel=0.3)
    inked.box((-0.16, 2.56, 2.5), (1.4, 0.07, 0.06), inked.dark_wood("5A3422"), bevel=0.25)
    # bed along the right wall, desk on the left, parcels nobody opened
    L.prop("vintage_day_bed", (1.42, 1.5, 0), rz=math.pi / 2, s=0.92)
    photo.cloth("heap", (1.4, 1.2, 0.52), "fabric_pattern_07", "C9542E", s=0.55)
    L.prop("throw_pillows_01", (1.45, 2.0, 0.52), rz=-math.pi / 2, s=0.75)
    L.prop("small_wooden_table_01", (-1.3, 2.3, 0), s=1.0)
    L.prop("desk_lamp_arm_01", (-1.55, 2.38, 0.5), rz=0.7, s=0.7)
    L.prop("classic_laptop", (-1.22, 2.25, 0.5), rz=0.25, s=0.75)
    photo.lamp((-1.42, 2.25, 1.02), (-0.75, 1.9, 0.3), 14, angle=110, hood=None)
    for k, (x, y, z, s, rz) in enumerate(((-1.45, 1.25, 0, 0.85, 0.3), (-1.43, 1.27, 0.26, 0.65, -0.35), (-1.48, 0.55, 0, 0.7, 1.2), (1.35, 0.35, 0, 0.8, -0.5))):
        L.prop("cardboard_box_01", (x, y, z), rz=rz, s=s)
    L.prop("wooden_bookshelf_worn", (1.6, 2.38, 0), s=0.85)
    clock((0.95, 2.56, 2.3), 0.17)
    L.prop("hanging_picture_frame_02", (-1.3, 2.55, 2.1), s=0.75)
    L.prop("hanging_picture_frame_03", (1.25, 2.55, 1.75), s=0.9)
    L.prop("ceiling_fan", (0.0, 1.2, 2.45), s=0.8)
    L.prop("vintage_suitcase", (1.75, 0.95, 0), rz=-math.pi / 2)
    L.prop("Ukulele_01", (-1.75, 1.75, 0.0), rot=(math.radians(-10), 0, 0.9), s=1.2)
    inked.box((0.05, 0.95, 0.008), (1.9, 1.4, 0.012), L.surface("dirty_carpet", 1.2, tint="B8442E", keep=0.4), bevel=0.3)
    for k in range(3):
        photo.cloth("towel", (-1.7 + 0.02 * k, 0.9 + k * 0.33, 1.35), "denim_fabric", ("2E5A8A", "C9A24A", "8A2E3A")[k], rz=math.pi / 2, s=0.5)
    photo.cable([(-1.85, 2.0, 1.2), (-1.6, 2.45, 0.55), (-1.3, 2.3, 0.52)], 0.005, wob=0.012)
    photo.stains(-1.9, 1.9, 2.6, 1.6, 2.85, n=6, strength=0.3, seed=8); photo.litter((-1.8, 1.8, -0.3, 2.4), 260, seed=3)
    photo.bulb((0.55, 2.35, 2.55), 5.0)
    L.prop("potted_plant_01", (-0.62, -0.3, 0), rz=0.6, s=0.68)                   # leaves close to the lens
    night_bulb((0.9, -1.4, 2.35), 28)
    night_bulb((-1.2, -0.5, 1.5), 6)
    p2 = phone((0, 0, 0), s=0.85, strength=1.6)
    m2.gesture(1, "hold", "left"); m2.hold(p2, "left", offset=(0.02, -0.05, 0.07))
    m2.face(1, eyes="surprised", mouth="wide", brows=12, brow_up=40)
    m2.talk(F(4.55), F(7.4))
    m2.gesture(F(5.35), "point", "right")
    f2.face(1, eyes="closed", mouth="flat", brows=6)
    f2.face(F(5.6), eyes="surprised", mouth="small", brows=12, brow_up=22)
    f2.gesture(F(5.9), "shrug", "both")
    f2.face(F(6.3), eyes="smug", mouth="smirk", brows=-4)
    photo.air((0, 0.8, 1.4), (3.7, 3.4, 2.8), 0.016, col="B9C6E8", motes=60)


# ================================================================== PLACE 3: the roof under the moon
with D.place("roof", exposure=2.35):
    photo.light("night_lamps", haze=0.0025, glow=("6A5AC0", 0.3))
    moon_light(0.45)
    f3 = fino("fino_roof", (0.18, 0.7, 0))
    m3 = flatmate("chotu_roof", (-1.04, 0.85, 0))        # listening, own cart already open (sets up the last line)
    p3 = phone((0, 0, 0), s=1.0, strength=1.3, shoes=True)
    m3.gesture(1, "hold", "right"); m3.hold(p3, "right", offset=(-0.02, -0.06, 0.09))
    m3.face(1, eyes="surprised", mouth="small", brows=8, brow_up=20)
    m3.face(F(9.0), eyes="dot", mouth="small", brows=2, brow_up=8)
    kit.plane((0, 1.0, 0), (9.0, 10.0), L.surface("concrete_tiles_02", 1.6, tint="B98A72", keep=0.45, dirt=0.6, wet=0.2))
    par = L.surface("peeling_painted_wall", 2.2, tint="C8784E", keep=0.5, dirt=0.7); cope = inked.stone("D8C7A2")
    inked.box((0, 4.2, 0.47), (9.0, 0.28, 0.94), par, bevel=0.03)
    inked.box((0, 4.18, 0.98), (9.1, 0.4, 0.1), cope, bevel=0.2)
    for k in range(17):
        inked.box((-4.2 + k * 0.53, 4.03, 0.5), (0.13, 0.05, 0.34), inked.paint("8E4A34", 0.8), bevel=0.45)
    for s in (-1, 1):
        inked.box((s * 3.6, 1.0, 0.47), (0.28, 6.4, 0.94), par, bevel=0.03)
        inked.box((s * 3.6, 1.0, 0.98), (0.4, 6.4, 0.1), cope, bevel=0.2)
    # water tank on a stand, a stair-head with a lit door
    tank = inked.car_paint("2A2E36")
    for dx in (-0.45, 0.45):
        for dy in (-0.3, 0.3):
            inked.box((-2.35 + dx, 3.35 + dy, 0.65), (0.09, 0.09, 1.3), inked.stone("9A8A72"), bevel=0.15)
    inked.box((-2.35, 3.35, 1.35), (1.15, 0.85, 0.12), inked.stone("B0A088"), bevel=0.15)
    inked.cyl((-2.35, 3.35, 2.0), 0.52, 1.15, tank, verts=40, bevel=0.15)
    for z in (1.6, 1.95, 2.3):
        inked.torus((-2.35, 3.35, z), 0.525, 0.022, tank)
    inked.cyl((-2.35, 3.35, 2.62), 0.2, 0.1, tank)
    photo.cable([(-1.85, 3.2, 1.6), (-1.75, 3.3, 0.1), (-1.0, 3.9, 0.06)], 0.035, col="8A8A86", sag=0)
    inked.box((2.75, 3.25, 1.25), (1.6, 1.5, 2.5), par, bevel=0.02)
    inked.box((2.75, 3.25, 2.55), (1.8, 1.7, 0.12), cope, bevel=0.2)
    inked.box((2.45, 2.48, 0.98), (0.72, 0.05, 1.95), kit.glow("FFB45A", 0.7), bevel=0.0)
    inked.box((2.95, 2.3, 0.98), (0.06, 0.42, 1.95), inked.dark_wood("2F6F66"), rz=0.35, bevel=0.2)
    for dx in (-0.42, 0.42):
        inked.box((2.45 + dx, 2.45, 1.0), (0.1, 0.09, 2.05), inked.dark_wood("5A3422"), bevel=0.2)
    inked.box((2.45, 2.45, 2.06), (0.96, 0.09, 0.1), inked.dark_wood("5A3422"), bevel=0.2)
    photo.lamp((2.45, 2.4, 2.25), (1.9, 1.2, 0), 25, angle=100)
    # a charpoy: wooden frame, woven rope bed, a pillow and a folded sheet
    wd = inked.dark_wood("7A4628"); rope = inked.fabric("D8BE8A")
    cx0, cy0 = -1.25, 1.75
    for dx in (-0.45, 0.45):
        for dy in (-0.85, 0.85):
            inked.cyl((cx0 + dx, cy0 + dy, 0.26), 0.045, 0.52, wd)
            inked.ball((cx0 + dx, cy0 + dy, 0.54), 0.055, wd)
        inked.box((cx0 + dx, cy0, 0.42), (0.07, 1.75, 0.08), wd, bevel=0.3)
    for dy in (-0.85, 0.85):
        inked.box((cx0, cy0 + dy, 0.42), (0.92, 0.07, 0.08), wd, bevel=0.3)
    for k in range(22):
        photo.cable([(cx0 - 0.44, cy0 - 0.8 + k * 0.076, 0.445), (cx0 + 0.44, cy0 - 0.8 + k * 0.076, 0.445)], 0.012, m=rope, sag=0.015)
    for k in range(10):
        photo.cable([(cx0 - 0.4 + k * 0.089, cy0 - 0.82, 0.455), (cx0 - 0.4 + k * 0.089, cy0 + 0.82, 0.455)], 0.01, m=rope, sag=0.02)
    L.prop("throw_pillows_01", (cx0, cy0 + 0.55, 0.47), s=0.7)
    photo.cloth("heap", (cx0 + 0.05, cy0 - 0.25, 0.47), "fabric_pattern_05", "2E5A8A", s=0.5)
    # pots, plants, a kite that got away
    for x, y, m, s in ((-3.2, 3.8, "planter_pot_clay", 1.6), (-0.9, 3.85, "potted_plant_02", 0.9), (-0.25, 3.9, "planter_pot_clay", 1.3),
                       (1.3, 3.8, "potted_plant_01", 0.8), (1.75, 3.9, "planter_pot_clay", 1.2), (-3.1, 1.6, "potted_plant_02", 1.1), (3.1, 1.3, "potted_plant_01", 0.95)):
        L.prop(m, (x, y, 0), rz=x + y, s=s)
    L.prop("painted_wooden_stool", (1.25, 1.35, 0), rz=0.3); photo.vessel("tumbler", (1.2, 1.35, 0.6), photo.steel()); photo.vessel("jar", (1.35, 1.4, 0.6))
    L.prop("plastic_monobloc_chair_01", (2.15, 1.55, 0), rz=-0.7)
    photo.cable([(1.9, 4.15, 0.9), (1.9, 4.15, 3.4)], 0.02, col="3A3A3A", sag=0)
    for z in (3.0, 3.2, 3.4):
        photo.cable([(1.6, 4.15, z), (2.2, 4.15, z)], 0.01, col="3A3A3A", sag=0)
    kite = bpy.data.meshes.new("kite"); kite.from_pydata([(1.9, 4.1, 3.05), (2.17, 4.1, 2.75), (1.95, 4.1, 2.38), (1.68, 4.1, 2.72)], [], [(0, 1, 2, 3)])
    kite.materials.append(inked.paint("E0782C", 0.6)); ko = bpy.data.objects.new("kite", kite); bpy.context.scene.collection.objects.link(ko)
    # a string of bulbs across, warm
    dress.overhead(-3.6, 3.6, 2.4, 3.15, "bulbs", n=11, sag=0.45, seed=4)
    photo.cable([(-3.6, 3.7, 2.2), (-2.0, 3.8, 2.15)], 0.006, sag=0.05)
    for k, (x, col) in enumerate(((-3.2, "E8D9B0"), (-2.7, "2E8C78"))):
        photo.cloth("line", (x, 3.75, 2.18), "rough_linen", col, s=0.45)
    # the town and the moon
    for x, y, w, h, k in ((-7.5, 9.0, 3, 2, 1), (-1.6, 11.0, 3, 2, 2), (4.6, 9.5, 3, 2, 3)):
        L.building(x, y, z=-4.2, bays=w, floors=3, tint=("8A6A8A", "6A7AA0", "A8705A")[k - 1], lit=0.4, seed=k)
    dress.backdrop(20.0, width=60, kind="city", z0=-7.0, rows=2, night=True, scale=0.7, seed=8)
    dress.flush("roof_dress")
    inked.ball((0.94, 17.0, 11.0), 1.15, kit.glow("FFF2CC", 1.35), sub=4)       # in the clear gap between two towers
    for x, z, r in ((0.42, 11.4, 0.24), (1.17, 10.7, 0.18), (0.77, 10.35, 0.12)):
        inked.ball((x, 15.9, z * 0.985 + 0.02), r, kit.glow("E3D4AE", 1.1), scale=(1, 0.08, 1), sub=3)
    photo.bulb((-2.8, 1.2, 2.5), 5.0, cord=0.3)
    night_bulb((1.7, -2.2, 2.6), 55)
    night_bulb((-2.6, -0.6, 1.6), 10)
    photo.litter((-3.4, 3.4, -2.0, 3.9), 380, kind="garden", seed=9)
    photo.air((0, 1.2, 1.6), (7.0, 6.0, 3.2), 0.008, col="9FB4D8", motes=0, wisps=0.7)
    f3.face(1, eyes="closed", mouth="closed", brows=0)
    f3.gesture(1, "cross", "both")
    f3.talk(F(7.7), F(10.2))
    f3.face(F(8.9), eyes="smug", mouth="smirk", brows=-3)
    f3.talk(F(10.4), F(11.8))
    f3.gesture(F(10.35), "point", "left")
    f3.gesture(F(10.35), "hips", "right")
    f3.face(F(11.1), eyes="smug", mouth="smirk", brows=-6, brow_up=10)


# ================================================================== PLACE 4: next morning, the balcony
with D.place("balcony", exposure=-0.15):
    photo.light("golden", side=1, az=42, el=31, haze=0.003)
    f4 = fino("fino_morning", (0.34, 0.55, 0))
    m4 = flatmate("chotu_morning", (-0.72, 0.8, 0))
    kit.plane((0, 0.2, 0), (7.0, 4.4), L.surface("terracotta_floor_tiles", 1.4, tint="C57A55", keep=0.5, dirt=0.4))
    inked.box((0, 0.1, -0.2), (7.0, 4.6, 0.36), inked.stone("D8C7A2"), bevel=0.02)
    iron = inked.paint("1F4F48", 0.45)
    ry = 2.05
    for k in range(47):
        x = -3.0 + k * 0.13
        inked.cyl((x, ry, 0.5), 0.012, 0.9, iron, verts=10, bevel=0.0)
        if k % 4 == 2:
            inked.torus((x + 0.065, ry, 0.58), 0.062, 0.009, iron, rot=(math.pi / 2, 0, 0), maj=28, mn=8)
    inked.box((0, ry, 0.97), (6.2, 0.09, 0.07), inked.dark_wood("7A4628"), bevel=0.35)
    inked.box((0, ry, 0.1), (6.2, 0.06, 0.06), iron, bevel=0.3)
    # the house wall on the left with its door, mustard and cream
    mus = L.surface("painted_plaster_wall", 2.2, tint="E0A53A", keep=0.45, dirt=0.6)
    inked.box((-1.85, 1.5, 1.6), (1.1, 0.3, 3.2), mus, bevel=0.01)
    inked.box((-1.62, 1.33, 1.05), (0.62, 0.05, 2.1), inked.paint("241612", 0.9), bevel=0.0)
    teal = L.surface("wood_peeling_paint_weathered", 0.9, tint="2F7D74", keep=0.3, coords="object")
    inked.box((-1.5, 1.04, 1.05), (0.05, 0.55, 2.06), teal, rz=-0.3, bevel=0.2)
    for dx in (-0.36, 0.36):
        inked.box((-1.62 + dx, 1.32, 1.08), (0.1, 0.1, 2.2), inked.dark_wood("5A3422"), bevel=0.2)
    inked.box((-1.62, 1.32, 2.22), (0.86, 0.1, 0.12), inked.dark_wood("5A3422"), bevel=0.2)
    for k in range(26):                                                    # a marigold string over the door
        u = k / 25
        inked.ball((-2.03 + 0.82 * u, 1.25, 2.2 - 0.17 * math.sin(math.pi * u * 2) ** 2), 0.042, inked.paint("E8881C" if k % 3 else "F2C224", 0.7), sub=2)
    # pillar on the right, hanging pots, plants along the rail
    inked.box((2.05, 1.9, 1.6), (0.34, 0.34, 3.2), mus, bevel=0.06)
    inked.box((0, 1.9, 3.1), (4.6, 0.3, 0.25), mus, bevel=0.06)
    for x, z in ((-0.85, 2.2), (0.95, 2.33), (1.55, 2.05)):
        photo.cable([(x, 1.9, 3.0), (x, 1.9, z + 0.18)], 0.004, col="8A7A5A", sag=0)
        L.prop("planter_pot_clay", (x, 1.9, z), s=0.75)
        L.bush((x, 1.9, z + 0.19), r=0.15, col="4F7A34", seed=int(x * 10) + 30, leaves=500)
        for k in range(3):
            L.bush((x + 0.11 * (k - 1), 1.8, z + 0.02 - 0.07 * k), r=0.07, col="5E8A3A", seed=k + int(z * 10), leaves=140)
    for x, y, m, s in ((-1.05, 1.75, "potted_plant_02", 0.9), (1.55, 1.6, "potted_plant_01", 0.85), (1.05, 1.8, "planter_pot_clay", 1.3),
                       (-2.2, 0.5, "potted_plant_01", 0.9)):
        L.prop(m, (x, y, 0), rz=x + y, s=s)
    L.prop("planter_box_01", (0.1, 1.85, 0), s=0.9); L.bush((0.1, 1.85, 0.42), r=0.2, col="6A8A3A", seed=4, leaves=700)
    # a little table with the morning's chai and paper, a cane chair
    t = L.prop("round_wooden_table_01", (1.12, 0.85, 0), s=0.6)
    photo.vessel("kadhai", (1.02, 0.85, 0.6), photo.steel("B87B3E"), s=0.7)
    photo.vessel("tumbler", (1.25, 0.75, 0.6), inked.ceramic("F4F0E6"), s=1.1)
    photo.steam((1.25, 0.75, 0.74), h=0.45, r=0.025, density=0.8)
    inked.box((1.0, 0.68, 0.61), (0.3, 0.22, 0.012), inked.paint("E6E0D0", 0.8), rz=0.3, bevel=0.2)
    L.prop("painted_wooden_chair_01", (1.55, 1.2, 0), rz=-0.9)
    L.prop("wicker_basket_02", (-1.3, 0.45, 0), rz=0.4)
    # the town below and beyond
    V.house((-7.5, 8.5, -3.6), 0.05, 6.0, 5.2, wall=("damaged_plaster", 3.0, "E8D0A8", .5), wood="2F7D74", door=(2.0,), windows=((4.2, 1.5),), upper=(1.2, 3.0, 4.8), seed=3)
    V.house((-1.3, 10.0, -3.6), -0.04, 5.6, 4.9, wall=("peeling_painted_wall", 3.0, "C98A68", .5), wood="2E4A7A", door=(2.6,), windows=((1.0, 1.5), (4.4, 1.5)), upper=(1.2, 2.9, 4.4), seed=6)
    V.house((4.4, 8.0, -3.6), 0.08, 5.0, 5.5, wall=("damaged_plaster", 3.0, "A8C0B0", .5), wood="8C3A26", door=(2.0,), windows=((3.8, 1.5),), upper=(1.0, 2.5, 4.0), seed=9)
    kit.plane((0, 14, -3.6), (40, 26), L.surface("brick_pavement_02", 2.0, tint="A08A70"))
    for x, y, h, k in ((-4.5, 14, 6.5, 0), (2.5, 15, 7.5, 1), (8.0, 12, 6.0, 0), (-10.0, 12, 7.0, 1), (0.6, 19, 8.5, 0)):
        photo.tree((x, y, -3.6), h, k, rz=x)
    photo.horizon(46, seed=7, clear=((0, 0, 3),))
    V.bunting((-2.6, 2.2, 2.95), (2.0, 2.0, 2.85), 26, cols=("E0A53A", "EFE3C8", "2F7D74"), sag=0.28, size=0.12, seed=3)
    photo.litter((-2.6, 2.6, -1.2, 1.9), 220, kind="garden", seed=2)
    photo.air((0, 0.6, 1.5), (6.0, 4.4, 3.0), 0.014, col="FFE6C4", motes=90, wisps=0.6)
    glass = None
    with inked._Collect() as c:
        photo.vessel("tumbler", (0, 0, 0), inked.ceramic("F4F0E6"), s=1.6)
        inked.cyl((0, 0, 0.15), 0.052, 0.008, inked.paint("A8642E", 0.3), bevel=0)
    glass = inked.pivot(c.objs, (0, 0, 0), 0.0)
    f4.gesture(1, "hold", "left"); f4.hold(glass, "left", offset=(0.02, -0.04, 0.0))
    f4.face(1, eyes="closed", mouth="smirk", brows=0)
    f4.face(F(12.25), eyes="dot", mouth="small", brows=4, brow_up=10)
    f4.face(F(13.6), eyes="surprised", mouth="small", brows=12, brow_up=25)
    f4.face(F(14.75), eyes="smug", mouth="smirk", brows=-4, brow_up=0)
    p4 = phone((0, 0, 0), s=1.15, strength=1.0, shoes=True)
    m4.gesture(1, "hold", "right"); m4.hold(p4, "right", offset=(-0.02, -0.06, 0.1))
    m4.face(1, eyes="sad", mouth="small", brows=8, brow_up=10)
    m4.talk(F(12.2), F(14.35))
    m4.face(F(14.4), eyes="squeeze", mouth="wide", brows=10, brow_up=14)        # the sheepish grin


# ================================================================== SHOTS
# 1: the skid (frame 1: the open fridge, the flatmate pointing, Mr. Fino bursting in)
D.shot(0.0, 2.25, "aangan", pos=(0.24, -3.4, 1.3), look=(0.37, 1.0, 1.08),lens=30, fstop=2.8, move="dolly_in+arc_right",
       amount=1.45, ease="out", open="none", note="hook: who, where, what")
# 2: what is in the fridge
D.shot(2.25, 3.0, "aangan", pos=(PHONE1[0] + 0.3, PHONE1[1] - 1.12, 1.36), look=(PHONE1[0] + 0.0, PHONE1[1], 1.08), size="close",
       lens=55, fstop=2.0, move="dolly_in", amount=0.8, note="the phone, cart open")
# 3: Fino slams it
D.shot(3.0, 4.5, "aangan", pos=(0.3, -2.4, 1.12), look=(0.6, 0.9, 1.22), size="medium", angle="low", lens=37, fstop=2.4,
       move="arc_right", amount=0.6, note="he slams the door")
# 4: the four pairs on the wall
D.shot(4.5, 6.0, "room", pos=(0.08, -2.0, 1.4), look=(0.05, 1.6, 1.2), size="wide", lens=32, fstop=3.2, move="dolly_in",
       amount=0.55, into="whip_left", note="evidence: four pairs")
# 5: Fino, caught
D.shot(6.0, 7.5, "room", pos=(0.2, -1.55, 1.25), look=(0.52, 1.1, 1.22), size="close", lens=45, fstop=2.4, move="arc_left",
       amount=0.7, note="caught, shrugging")
# 6: the roof, the rule
D.shot(7.5, 9.75, "roof", pos=(-0.15, -3.4, 0.55), look=(0.05, 1.3, 1.62), size="full", angle="low", lens=28, fstop=4.0,
       move="crane_down", amount=0.55, into="defocus", note="wide and free: the cooling off")
# 7: close on the wise camel
D.shot(9.75, 12.0, "roof", pos=(0.55, -1.75, 1.22), look=(0.15, 0.7, 1.24), size="close", lens=46, fstop=2.2, move="dolly_in",
       amount=0.8, note="the condition")
# 8: next morning, the flatmate comes to Mr. Fino with their own phone
D.shot(12.0, 13.5, "balcony", pos=(-0.3, -1.75, 1.36), look=(-0.66, 0.8, 1.14), size="medium", lens=44, fstop=2.8,
       move="arc_left", amount=0.45, into="dip", note="time passes: the flatmate surrenders")
# 9: the two of them, Mr. Fino's face
D.shot(13.5, 16.0, "balcony", pos=(-0.09, -2.85, 1.36), look=(-0.17, 0.7, 1.15), size="full", lens=40, fstop=3.2,
       move="dolly_in", amount=0.55, note="punchline two-shot, held")

D.hook(0.0, 0.7, 1.45)
inked.ready(FRAMES)
D.finish()
inked.finish(D, FRAMES)

# ================================================================== CAPTIONS
ov = Overlay(S)
ov.text("Bhaiya, why is your phone in fridge?", "caption", 1, F(2.25), times=[1, F(0.5), F(1.05)])
ov.text("Shut it! My cart is in there.", "caption", F(2.25), F(4.45), times=[F(2.25), F(2.85), F(3.45)])
ov.text("₹3,000 on your fifth pair of headphones?", "caption", F(4.5), F(7.6), times=[F(4.5), F(5.75), F(6.7)])
ov.text("It's cooling off. Cart can wait till morning.", "caption", F(7.7), F(10.35), times=[F(7.7), F(8.8), F(9.5)])
ov.text("If I still want it, then we'll talk.", "caption", F(10.4), F(12.15), times=[F(10.4), F(10.75), F(11.25)])
ov.text("Bhaiya... keep mine in fridge also.", "caption", F(12.2), FRAMES + 1, times=[F(12.2), F(13.0), F(13.65)])

render.run(S, ov, render.cli())
