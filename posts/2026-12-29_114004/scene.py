"""Yaaru jeyippa? Episode 3: phone loan first (Kaasu) against card bill first (Velli).
Retro 90s TV, four sets: the race floor, a phone showroom (month 9), the counting room (interest),
the weighing show (the answer), then back to the race floor for the score and the next race.

python reels_blender.py run <folder> -- --check 1,150,330 --out test
"""
import os, sys, math, random
SKILL = os.environ.get("STYLE_SKILL", os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, SKILL)
import bpy
from mathutils import Vector
import kit, photo, render, film
import tv
import setlib as L
import dress
from buddy import Buddy
from typography import Overlay, inr


# ------------------------------------------------------------------ the sums (month by month)
def race(target, phone=40000, card=100000, budget=10000, emi=2000):
    """Each month: interest is added (phone 15% a year, card 36% a year), then ₹10,000 is paid.
    "phone": the card gets its minimum due (5% of the balance), everything else goes to the phone loan.
    "card": the phone loan gets its EMI, everything else goes to the card bill."""
    s, b, intr, rows = phone, card, 0, [(phone, card, 0)]
    while s > 0 or b > 0:
        i_s, i_b = (s * 15 + 600) // 1200, (b * 36 + 600) // 1200
        s, b, intr = s + i_s, b + i_b, intr + i_s + i_b
        if target == "phone":
            pb = min(b, (b * 5 + 50) // 100) if s > 0 else 0
            ps = min(s, budget - pb)
            pb = min(b, budget - ps)
        else:
            ps = min(s, emi)
            pb = min(b, budget - ps)
            ps = min(s, budget - pb)
        s, b = s - ps, b - pb
        rows.append((s, b, intr))
    return rows


KR, VR = race("phone"), race("card")
MONTHS = len(KR) - 1
K_INT, V_INT = KR[-1][2], VR[-1][2]
assert inr(40000 + 100000) == "₹1,40,000"
assert MONTHS == len(VR) - 1 == 18
assert KR[9][0] == 0 and KR[8][0] > 0 and VR[9][0] > 0 and VR[9][1] > 0           # month 9: Kaasu closes one loan first
assert inr(KR[9][0] + KR[9][1]) == "₹77,161" and inr(VR[9][0] + VR[9][1]) == "₹75,010"
assert inr(K_INT) == "₹39,087" and inr(V_INT) == "₹33,026" and inr(K_INT - V_INT) == "₹6,061"
print("SUMS ok:", MONTHS, "months,", K_INT, V_INT, K_INT - V_INT, flush=True)

FRAMES = 570
F = film.Director.frame
kit.reset(seed=41)
S = render.setup(frames=FRAMES)
tv.look(star=0.8)
D = film.Director(S, FRAMES, hook=0.6)
D.p["hook"] = (0.07, 0.3, 0.24, 14)

GOLD, SILVER = "D8A124", "AEB9C6"
PHONE_C, CARD_C = "18C8F0", "F02668"

_neon = tv.neon


def _lean_neon(*args, **kw):
    """The same neon tube with half as many hidden lamps, each twice as strong: quicker to render."""
    before = set(bpy.data.objects)
    o = _neon(*args, **kw)
    lamps = sorted((q for q in set(bpy.data.objects) - before if q.type == "LIGHT"), key=lambda q: q.name)
    keep = lamps[::2]
    for q in keep:
        q.data.energy *= len(lamps) / len(keep)
    for q in lamps:
        if q not in keep:
            bpy.data.objects.remove(q)
    return o


tv.neon = _lean_neon


def kaasu(x, y, z=0.0, rz=0.22):
    return Buddy(loc=(x, y, z), metal="gold", scale=0.52, rz=rz, seed=3)


def velli(x, y, z=0.0, rz=-0.22):
    return Buddy(loc=(x, y, z), metal="silver", scale=0.52, rz=rz, seed=8)


# ------------------------------------------------------------------ small materials and props
def lit(name, col, emit, base=0.35, rough=0.18, coat=0.6):
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    c = kit.rgb(col)
    b.inputs["Base Color"].default_value = [v * base for v in c[:3]] + [1]
    b.inputs["Roughness"].default_value = rough
    b.inputs["Coat Weight"].default_value = coat
    b.inputs["Emission Color"].default_value = c
    b.inputs["Emission Strength"].default_value = emit
    kit.no_light_sampling(m)
    return m


def icon(kind):
    """A little phone or bank card that sits on top of its column, so the columns read without words."""
    p = tv.Part("icon_" + kind)
    if kind == "phone":
        p.box((0, 0, 0.15), (0.17, 0.035, 0.29), photo.plain("121316", 0.2, 0.4), bev=0.02)
        p.box((0, -0.02, 0.155), (0.14, 0.006, 0.22), lit("scr", PHONE_C, 0.55, coat=0.2), bev=0.004)
        p.cyl((0, -0.019, 0.028), (0, -0.024, 0.028), 0.012, photo.plain("C9CCD0", 0.3, 1.0))
    else:
        p.box((0, 0, 0.11), (0.29, 0.022, 0.19), lit("debt_card_face", CARD_C, 0.22, 0.7, coat=0.2), bev=0.014)
        p.box((0, -0.014, 0.165), (0.29, 0.004, 0.038), photo.plain("15151A", 0.25), bev=0)
        p.box((-0.08, -0.015, 0.095), (0.055, 0.006, 0.042), photo.plain("E0B040", 0.22, 1.0), bev=0.004)
        for k in range(4):
            p.box((-0.085 + k * 0.057, -0.015, 0.047), (0.042, 0.004, 0.012), photo.plain("F4F1EA", 0.4), bev=0)
    return p.done()


UNIT = 0.112        # height of one block: ₹10,000 owed


class Column:
    """A debt as a stack of lit blocks, one block for each ₹10,000; its phone or card rides on top."""
    def __init__(self, x, y, z, kind, blocks):
        col = PHONE_C if kind == "phone" else CARD_C
        self.z, self.n, self.blocks = z, blocks, []
        m = lit("blk_" + kind, col, 0.16 if kind == "phone" else 0.14, 0.45)
        me = None
        for i in range(blocks):
            p = tv.Part("block")
            p.box((0, 0, 0.05), (0.27, 0.22, 0.1), m, bev=0.018)
            o = p.done((x, y, z + i * UNIT))
            self.blocks.append(o)
        p = tv.Part("foot")
        p.box((0, 0, -0.018), (0.32, 0.27, 0.036), photo.plain("B98A3A", 0.25, 1.0), bev=0.008)
        p.done((x, y, z))
        self.top = icon(kind); self.top.location = (x, y, z + blocks * UNIT + 0.02)

    def set(self, frame, owed):
        """owed in rupees at this frame."""
        h = owed / 10000.0
        for i, o in enumerate(self.blocks):
            part = min(max(h - i, 0.0), 1.0)
            o.scale = (1, 1, max(part, 0.001)); o.keyframe_insert("scale", frame=frame)
            hide = part <= 0.001
            o.hide_render = hide; o.hide_viewport = hide
            o.keyframe_insert("hide_render", frame=frame); o.keyframe_insert("hide_viewport", frame=frame)
        self.top.location.z = self.z + min(h, self.n) * UNIT + 0.02
        self.top.keyframe_insert("location", frame=frame)


def podium(x, y, floor, top, col, trim, width=0.92):
    """The contestant's stand behind a coin: lacquer, brass, a lit panel and running bulbs."""
    p = tv.Part("podium"); h = top - floor
    lac = photo.plain(col, 0.16, 0.35); brass = photo.plain("B98A3A", 0.25, 1.0)
    p.box((x, y, floor + h / 2), (width, 0.46, h), photo.plain("15101F", 0.18), bev=0.02)
    p.box((x, y - 0.235, floor + h / 2), (width - 0.12, 0.02, h - 0.14), lac, bev=0.008)
    p.box((x, y, top + 0.02), (width + 0.08, 0.54, 0.05), lac, bev=0.012)
    p.box((x, y - 0.272, top - 0.01), (width + 0.08, 0.012, 0.022), brass, bev=0)
    p.done()
    pts = [(x - width / 2 + 0.04 + k * (width - 0.08) / 9, y - 0.255, top - 0.06) for k in range(10)]
    pts += [(x - width / 2 + 0.035, y - 0.255, top - 0.14 - k * 0.13) for k in range(int((h - 0.2) / 0.13))]
    pts += [(x + width / 2 - 0.035, y - 0.255, top - 0.14 - k * 0.13) for k in range(int((h - 0.2) / 0.13))]
    tv.bulbs(pts, r=0.016, col=trim)


def coin_stack(name, x, y, z, n, col, r=0.125, t=0.022, seed=1):
    """A tower of small coins, each its own object so it can be counted up."""
    rr = random.Random(seed)
    m = coin_mat("coin_" + name, col, 0.09)
    edge = coin_mat("edge_" + name, "8A6410" if col == GOLD else "66707C", 0.04)
    p = tv.Part("c_" + name)
    p.cyl((0, 0, 0), (0, 0, t * 0.82), r, m, seg=32)
    p.cyl((0, 0, t * 0.1), (0, 0, t * 0.7), r * 1.012, edge, seg=32, caps=False)
    p.cyl((0, 0, t * 0.8), (0, 0, t * 0.9), r * 0.72, m, seg=32)
    first = p.done((x, y, z))
    out = [first]
    for i in range(1, n):
        o = bpy.data.objects.new("c_" + name, first.data)
        bpy.context.scene.collection.objects.link(o)
        o.location = (x + rr.uniform(-0.007, 0.007), y + rr.uniform(-0.007, 0.007), z + i * t)
        out.append(o)
    return out


def phone_giant(x, y, z, h=1.5, rz=0.0, tick=True):
    """A phone the size of a person: the thing the phone loan bought."""
    w = h * 0.52
    p = tv.Part("giant_phone")
    p.box((0, 0, h / 2), (w, 0.11, h), photo.plain("17181C", 0.16, 0.6), bev=0.07)
    p.box((0, -0.062, h / 2), (w - 0.07, 0.012, h - 0.17), lit("wall_scr", "2A49D8", 0.11, 0.3, 0.7, 0.0), bev=0.02)
    p.box((0, -0.07, h - 0.05), (w * 0.24, 0.008, 0.02), photo.plain("08080A", 0.4), bev=0.004)
    for i in range(3):
        for j in range(4):
            p.box((-w * 0.24 + i * w * 0.24, -0.072, h * 0.16 + j * h * 0.1), (w * 0.16, 0.008, h * 0.06),
                  lit("app%d" % ((i + j) % 4), ["FFB03A", "FF2E7E", "28D8FF", "7CE06A"][(i + j) % 4], 0.14, 0.4), bev=0.012)
    o = p.done((x, y, z), (0, 0, rz))
    if tick:
        tv.neon([(x - w * 0.27, y - 0.13, z + h * 0.71), (x - w * 0.08, y - 0.13, z + h * 0.62),
                 (x + w * 0.31, y - 0.13, z + h * 0.84)], "3CFF7A", 7, r=0.022)
    return o


def giftbox(x, y, z, s, col, ribbon="F2E8D0", rz=0.0):
    p = tv.Part("box")
    p.box((0, 0, s / 2), (s, s, s), photo.plain(col, 0.22), bev=0.012)
    p.box((0, 0, s / 2), (s * 1.02, s * 0.14, s * 1.02), photo.plain(ribbon, 0.3, 0.6), bev=0)
    p.box((0, 0, s / 2), (s * 0.14, s * 1.02, s * 1.02), photo.plain(ribbon, 0.3, 0.6), bev=0)
    p.done((x, y, z), (0, 0, rz))


def arrows(y, z, xs, col, watts, s=0.34, out=1):
    """Chevrons of neon on the back wall: a race runs this way."""
    for x in xs:
        before = set(bpy.data.objects)
        tv.neon([(x - s * 0.45 * out, y, z + s), (x + s * 0.45 * out, y, z), (x - s * 0.45 * out, y, z - s)], col, watts, r=0.018)
        for o in set(bpy.data.objects) - before:      # the tubes are only seen: their lamps would slow every frame
            if o.type == "LIGHT":
                bpy.data.objects.remove(o)


def coin_mat(name, col, emit):
    """Bright struck metal that still reads in a black hall."""
    m = lit(name, col, emit, 0.85, 0.3)
    m.node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value = 0.45
    return m


# ================================================================== PLACE 1: the race floor
with D.place("floor", exposure=2.05, bounds=tv.BOUNDS):
    tv.hall(floor="1A1426")
    violet = tv.velvet("45105E")
    tv.curtain((-7.5, 5.7), (-2.0, 5.7), 4.6, violet, 3)
    tv.curtain((2.0, 5.7), (7.5, 5.7), 4.6, violet, 4)
    level = tv.stage((0.0, 2.35), radii=(2.2, 1.82), step=0.12, side="3A0E5C", top="BFB4C8")
    tv.flats(-2.2, 2.2, 5.9, h=4.6, n=5, col="0B3B48")
    for k, col in enumerate((tv.AMBER, tv.PINK, tv.CYAN)):
        arrows(5.8, 3.55 - k * 0.0, [-1.7 + k * 0.42], col, 12, 0.3)
        arrows(5.8, 3.55, [1.7 - k * 0.42], col, 12, 0.3, -1)
    tv.neon([(-2.1, 5.8, 4.15), (2.1, 5.8, 4.15)], tv.AMBER, 22)
    tv.neon_rings((0.0, 2.55), 5.82, radii=(0.42, 0.68), cols=(tv.PINK, tv.CYAN), watts=(18, 26))
    tv.tv_wall((-2.05, 3.9), 1, 3, rz=0.45, watts=0)
    tv.tv_wall((2.05, 3.9), 1, 3, ("grid", tv.LIVE, "bars"), rz=-0.45, seed=9, watts=0)
    tv.rig(at=(0.0, 1.8), back=(tv.PINK, "FFE2BC", tv.CYAN, tv.VIOLET))
    tv.wash((-3.6, 3.4, 4.45), (-3.6, 5.7, 1.6), 100, "B060FF")
    tv.wash((3.6, 3.4, 4.45), (3.6, 5.7, 1.6), 100, "FF5AA0")
    tv.point((0.0, -1.6, 2.2), 8, "FFD9B0", 0.3)
    tv.studio_camera((-1.66, 1.05, 0), -0.55)
    for mid, x, y, rz in (("flood_lights", 2.5, 1.0, 2.3), ("metal_toolbox", 1.9, -0.1, 0.4),
                          ("wooden_ladder", -3.4, 2.2, 1.2), ("plastic_monobloc_chair_01", 2.4, 2.4, 2.6),
                          ("cardboard_box_01", -2.6, 1.3, 0.3)):
        L.prop(mid, (x, y, 0), rz=rz)
    L.prop("clipboard", (2.4, 2.35, 0.47), rz=1.0)
    PZ = 1.46
    podium(-0.66, 2.5, level(-0.66, 2.5), PZ, "8A5A08", tv.BULB)
    podium(0.66, 2.5, level(0.66, 2.5), PZ, "5A6B82", "CFE4FF")
    cz = PZ + 0.082
    k_ph = Column(-0.83, 2.45, cz, "phone", 4); k_cd = Column(-0.49, 2.45, cz, "card", 10)
    v_cd = Column(0.49, 2.45, cz, "card", 10); v_ph = Column(0.83, 2.45, cz, "phone", 4)
    # the race: months 1 to 8 tick by between 4.9 s and 6.4 s; after the answer every debt is cleared
    for f in range(1, FRAMES + 1):
        t = (f - 1) / 30
        if t >= 12.0:
            kr, vr = (0, 0, 0), (0, 0, 0)
        else:
            m = 8 * film.smoother((t - 4.9) / 1.5)
            i = int(m); u = m - i
            kr = [a + (b - a) * u for a, b in zip(KR[i], KR[min(i + 1, MONTHS)])]
            vr = [a + (b - a) * u for a, b in zip(VR[i], VR[min(i + 1, MONTHS)])]
        if f == 1 or 4.8 <= t <= 6.6 or f == F(12.0):
            k_ph.set(f, kr[0]); k_cd.set(f, kr[1]); v_ph.set(f, vr[0]); v_cd.set(f, vr[1])
    z = level(-0.66, 1.65)
    k1 = kaasu(-0.66, 1.65, z); v1 = velli(0.66, 1.65, z)
    # start of the reel
    k1.pose(1, F(1.6), bob=1.0, wave=0.5); k1.mood("grin", 1)
    k1.pose(F(1.6) + 1, F(3.3), bob=0.8, point=0.9); k1.mood("wink", F(2.55)); k1.mood("grin", F(3.0))
    k1.pose(F(3.3) + 1, F(4.8), bob=0.6)
    k1.pose(F(4.8) + 1, F(6.6), bob=1.6); k1.mood("determined", F(4.8))
    v1.pose(1, F(3.3), bob=0.6); v1.mood("smug", 1)
    v1.pose(F(3.3) + 1, F(4.8), bob=0.8, point=0.6); v1.mood("happy", F(3.45)); v1.mood("smug", F(4.1))
    v1.pose(F(4.8) + 1, F(6.6), bob=1.2); v1.mood("determined", F(4.8))
    # the end: score and the next race
    k1.pose(F(15.7), FRAMES, bob=0.4); k1.mood("sad", F(15.7)); k1.mood("determined", F(17.4))
    v1.pose(F(15.7), F(17.3), bob=1.0, cheer=1.0); v1.mood("grin", F(15.7)); v1.hop(F(16.0), 0.5)
    v1.pose(F(17.3) + 1, FRAMES, bob=0.7, wave=0.6); v1.mood("smug", F(17.3))
    k1.finish(FRAMES); v1.finish(FRAMES)
    # the next race wheels in: a new phone, to be bought on no-cost EMI or in full
    nxt = kit.empty((0, 0, 0), "next_phone")
    p_ = phone_giant(0, 0, 0, h=1.15, tick=False); p_.parent = nxt
    for f, zz in ((1, -3.0), (F(16.9), -3.0), (F(17.55), 1.58), (F(17.75), 1.5)):
        nxt.location = (0.0, 2.3, zz); nxt.keyframe_insert("location", frame=f)
    tv.confetti(at=(0.3, 1.7), level=level, start=F(15.8), end=FRAMES, n=200, lying=300, keep=(0.66, 1.65))
    tv.air(0.012)

# ================================================================== PLACE 2: the phone showroom, month 9
with D.place("shop", exposure=1.95, bounds=tv.BOUNDS):
    tv.hall(floor="D8C8D0")
    for i, (a, b) in enumerate(((-3.3, -2.0), (-1.93, -0.66), (0.66, 1.93), (2.0, 3.3))):
        tv.lightbox(a, b, 0.25, 3.5, 4.75, "FF86B8" if i in (0, 3) else "FFD7E8", watts=9, power=0.2)
    tv.flats(-0.62, 0.62, 4.95, h=4.2, n=2, col="3A1150")
    tv.neon([(-3.3, 4.62, 3.65), (3.3, 4.62, 3.65)], tv.CYAN, 24)
    tv.neon_rings((0.0, 2.05), 4.84, radii=(0.7, 0.98), cols=(tv.AMBER, tv.PINK), watts=(20, 30))
    pl = tv.Part("plinth")
    white, brass = photo.plain("EDE4E8", 0.14), photo.plain("B98A3A", 0.25, 1.0)
    pl.cyl((0, 3.7, 0), (0, 3.7, 0.55), 0.78, white, seg=96)
    pl.cyl((0, 3.7, 0.55), (0, 3.7, 0.6), 0.82, brass, seg=96)
    pl.done()
    tv.bulbs([(0.83 * math.cos(a), 3.7 + 0.83 * math.sin(a), 0.5) for a in [math.pi * (1 + k / 24) for k in range(25)]], r=0.018)
    phone_giant(0.0, 3.6, 0.6, h=1.75, rz=0.08)
    for side in (-1, 1):
        with_ = L.shelf((side * 2.55, 4.35, 0), "shop", rz=-side * 0.25, seed=5 + side)
        for i, (dx, dz, s, col) in enumerate(((0.0, 0.0, 0.46, "1E9BC4"), (0.05, 0.46, 0.34, "C2185B"),
                                                (0.42, 0.0, 0.34, "D9A425"), (0.0, 0.8, 0.22, "7A3FD0"))):
            giftbox(side * (1.55 + dx), 3.3, dz, s, col, rz=side * (0.3 + 0.15 * i))
        L.prop("potted_plant_01", (side * 2.55, 2.6, 0), rz=side)
    giftbox(-1.55, 1.75, 0, 0.32, "FF2E7E", rz=0.5); giftbox(1.62, 1.9, 0, 0.26, "28A8D8", rz=-0.3)
    tv.studio_camera((1.75, 0.2, 0), 0.55)
    L.prop("cardboard_box_01", (-2.1, 1.0, 0), rz=0.6); L.prop("metal_stool_01", (-2.0, 2.2, 0))
    tv.rig(at=(0.0, 1.7), back=(tv.PINK, "FFE2BC", "FFC0DA", tv.PINK), key=210, fill=80, watts=120)
    tv.point((0.0, -1.6, 2.2), 7, "FFD9B0", 0.3)
    SZ = 1.12
    podium(-0.72, 2.45, 0.0, SZ, "8A5A08", tv.BULB, 0.9)
    podium(0.72, 2.45, 0.0, SZ, "5A6B82", "CFE4FF", 0.9)
    cz = SZ + 0.082
    k9ph = Column(-0.91, 2.4, cz, "phone", 4); k9cd = Column(-0.55, 2.4, cz, "card", 10)
    v9cd = Column(0.55, 2.4, cz, "card", 10); v9ph = Column(0.91, 2.4, cz, "phone", 4)
    # Kaasu's last phone block goes out as the shot lands
    k9ph.set(1, KR[8][0] + 9000); k9ph.set(F(6.75), KR[8][0] + 9000); k9ph.set(F(7.1), 0)
    k9cd.set(1, KR[9][1]); v9ph.set(1, VR[9][0]); v9cd.set(1, VR[9][1])
    k9ph.top.hide_render = False; k9ph.top.keyframe_insert("hide_render", frame=1)
    k9ph.top.hide_render = True; k9ph.top.keyframe_insert("hide_render", frame=F(7.1))
    k2 = kaasu(-0.72, 1.55); v2 = velli(0.72, 1.55)
    k2.pose(1, F(6.9), bob=1.0); k2.mood("grin", 1)
    k2.pose(F(6.9) + 1, F(8.6), bob=1.4, cheer=1.0); k2.hop(F(7.1), 0.6); k2.hop(F(7.85), 0.45)
    k2.pose(F(8.6) + 1, F(9.4), bob=0.3); k2.mood("shocked", F(8.75))
    k2.pose(F(9.4) + 1, F(10.9), bob=0.3, lean=-0.3); k2.mood("worried", F(9.4))
    v2.pose(1, F(8.6), bob=0.4); v2.mood("bored", 1); v2.mood("happy", F(7.6))
    v2.pose(F(8.6) + 1, F(10.9), bob=0.6, point=0.7); v2.mood("smug", F(8.6))
    k2.finish(FRAMES); v2.finish(FRAMES)
    tv.confetti(at=(-0.6, 1.6), start=F(6.9), end=F(10.9), n=150, lying=90, keep=(-0.72, 1.55))
    tv.air(0.009)

# ================================================================== PLACE 3: the counting room, the interest
with D.place("count", exposure=2.05, bounds=tv.BOUNDS):
    tv.hall(floor="101820")
    tv.tv_wall((0, 4.3), 5, 3, ("grid", tv.LIVE, "bars", tv.LIVE, "snow", tv.LIVE, "bars", tv.LIVE, "grid", tv.LIVE),
               z=0.75, s=1.1, watts=0, seed=3)
    for side in (-1, 1):
        tv.point((side * 0.9, 3.75, 1.7), 5, "9FC4FF", 0.3)
    tv.flats(-2.5, 2.5, 5.25, h=4.4, n=5, col="0A2A30")
    tv.neon([(-2.4, 5.18, 3.2), (2.4, 5.18, 3.2)], tv.CYAN, 20)
    for side in (-1, 1):
        tv.slats(*sorted((side * 2.55, side * 4.4)), 5.0, 3.6, light=tv.AMBER, watts=30)
        L.prop("steel_frame_shelves_02", (side * 2.3, 3.4, 0), rz=-side * 0.6)
        for i, (mid, dz) in enumerate((("boombox", 0.55), ("vintage_video_camera", 1.05), ("cassette_player", 1.55))):
            L.prop(mid, (side * 2.3, 3.4, dz), rz=-side * 0.6 + 0.1 * i)
    # a sloping desk of lit buttons under the screens
    dk = tv.Part("console")
    body, top_m = photo.plain("23303A", 0.3, 0.4), photo.plain("9AA2A8", 0.3, 0.8)
    dk.box((0, 3.45, 0.4), (3.5, 0.7, 0.8), body, bev=0.03)
    dk.box((0, 3.35, 0.83), (3.6, 0.82, 0.05), top_m, rot=(0.12, 0, 0), bev=0.01)
    dk.done()
    rr = random.Random(5)
    for col in (tv.AMBER, tv.CYAN, tv.PINK, "7CFF8A"):
        tv.bulbs([(-1.65 + rr.randrange(34) * 0.1, 3.0 + 0.11 * rr.randrange(5), 0.82 + 0.0128 * 0) for _ in range(22)], r=0.012, col=col, chase=36, power=5.0)
    # the table with the two towers of interest
    tb = tv.Part("table")
    tb.cyl((0, 1.85, 0), (0, 1.85, 0.06), 0.42, photo.plain("2A2C30", 0.3, 0.7), seg=64)
    tb.cyl((0, 1.85, 0.06), (0, 1.85, 0.5), 0.09, photo.plain("B98A3A", 0.25, 1.0))
    tb.cyl((0, 1.85, 0.5), (0, 1.85, 0.56), 0.56, photo.plain("3A0E5C", 0.14), seg=96)
    tb.cyl((0, 1.85, 0.535), (0, 1.85, 0.55), 0.575, photo.plain("B98A3A", 0.25, 1.0), seg=96, caps=False)
    tb.done()
    tv.bulbs([(0.58 * math.cos(a), 1.85 + 0.58 * math.sin(a), 0.515) for a in [math.pi * (1 + k / 20) for k in range(21)]], r=0.014)
    K_COINS, V_COINS = round(K_INT / 1000), round(V_INT / 1000)      # one coin for each ₹1,000 of interest
    ks = coin_stack("k", -0.23, 1.82, 0.56, K_COINS, GOLD, r=0.155, t=0.024, seed=2)
    vs = coin_stack("v", 0.23, 1.82, 0.56, V_COINS, SILVER, r=0.155, t=0.024, seed=4)
    for stack in (ks, vs):                       # counted up together, coin by coin: Velli's stops first
        for i, o in enumerate(stack):
            on = F(10.85) + round(i * 0.95)
            o.hide_render = True; o.keyframe_insert("hide_render", frame=1)
            o.hide_render = False; o.keyframe_insert("hide_render", frame=on)
    tv.point((0.0, 0.9, 1.7), 5, "FFE6C0", 0.2)
    k3 = kaasu(-0.9, 2.15, 0.0, 0.3); v3 = velli(0.9, 2.15, 0.0, -0.3)
    k3.pose(1, FRAMES, bob=0.4, lean=-0.2); k3.mood("worried", 1); k3.mood("shocked", F(12.2))
    v3.pose(1, FRAMES, bob=0.7, point=0.3); v3.mood("smug", 1); v3.mood("grin", F(12.2))
    k3.finish(FRAMES); v3.finish(FRAMES)
    tv.rig(at=(0.0, 1.9), back=(tv.CYAN, "BFD8FF", tv.VIOLET, tv.CYAN), watts=110, key=190, fill=60, side=1)
    tv.studio_camera((-2.0, 0.6, 0), -0.6)
    L.prop("metal_toolbox", (1.8, 0.9, 0), rz=-0.5)
    tv.air(0.011)

# ================================================================== PLACE 4: the weighing show, the answer
with D.place("scale", exposure=2.05, bounds=tv.BOUNDS):
    tv.hall(floor="1C0C10")
    red = tv.velvet("8A0E22")
    tv.curtain((-7.5, 5.2), (-1.5, 5.2), 4.7, red, 6)
    tv.curtain((1.5, 5.2), (7.5, 5.2), 4.7, red, 7)
    tv.flats(-1.7, 1.7, 5.5, h=4.6, n=4, col="4A2606")
    tv.neon_rings((0.0, 2.9), 5.4, radii=(0.75, 1.1, 1.45), cols=(tv.AMBER, "FFDD55", tv.PINK), watts=(20, 30, 34))
    sl = tv.stage((0.0, 2.5), radii=(2.0, 1.65), step=0.1, side="5A1038", top="C9B9A8")
    brass = photo.plain("C9962E", 0.22, 1.0); dark = photo.plain("3A2410", 0.3, 0.6)
    post = tv.Part("post")
    post.cyl((0, 2.6, 0.2), (0, 2.6, 0.34), 0.46, dark, 0.38, seg=48)
    post.cyl((0, 2.6, 0.34), (0, 2.6, 2.78), 0.07, brass, 0.05)
    for zz in (0.5, 1.5, 2.55):
        post.ball((0, 2.6, zz), 0.1, brass, 20)
    post.ball((0, 2.6, 2.98), 0.085, brass, 20)
    post.done()
    ARM = 0.98; TOPZ = 2.82
    beam = kit.empty((0, 2.6, TOPZ), "beam")
    bm = tv.Part("beam_bar")
    bm.box((0, 0, 0), (ARM * 2, 0.06, 0.07), brass, bev=0.02)
    for s in (-1, 1):
        bm.ball((s * ARM, 0, 0), 0.065, brass, 16)
    bm.cyl((0, -0.06, 0), (0, 0.06, 0), 0.11, brass)
    b_ = bm.done(); b_.parent = beam
    pans = []
    DROP = 0.86
    for s, col, n in ((-1, GOLD, round(K_INT / 1000)), (1, SILVER, round(V_INT / 1000))):
        e = kit.empty((s * ARM, 2.6, TOPZ - DROP), "pan")
        p = tv.Part("pan_dish")
        p.cyl((0, 0, -0.035), (0, 0, 0.0), 0.3, brass, 0.36, seg=64)
        for a in (0.55, 2.59, 4.71):
            p.cyl((0.33 * math.cos(a), 0.33 * math.sin(a), 0.0), (0, 0, DROP), 0.007, brass, seg=8)
        o = p.done(); o.parent = e
        for c in coin_stack("s" + str(s), 0, 0, 0.002, n, col, r=0.15, t=0.019, seed=6 + s):
            c.parent = e
        pans.append((e, s))
    for f in range(1, FRAMES + 1):
        t = (f - 1) / 30
        u = min(max((t - 13.1) / 0.45, 0.0), 1.0)
        settle = math.sin(max(t - 13.1, 0) * 11) * math.exp(-max(t - 13.1, 0) * 3.5)
        a = 0.29 * kit.ease(u) + 0.07 * settle                       # Kaasu's side (more interest) goes down
        beam.rotation_euler.y = -a; beam.keyframe_insert("rotation_euler", index=1, frame=f)
        for e, s in pans:
            e.location = (s * ARM * math.cos(a), 2.6, TOPZ + s * ARM * math.sin(a) - DROP)
            e.keyframe_insert("location", frame=f)
    k4 = kaasu(-0.6, 1.35, sl(-0.6, 1.35), 0.2); v4 = velli(0.6, 1.35, sl(0.6, 1.35), -0.2)
    k4.pose(1, F(13.1), bob=0.5); k4.mood("worried", 1); k4.mood("shocked", F(13.15)); k4.mood("sad", F(14.2))
    k4.pose(F(13.1) + 1, FRAMES, bob=0.2, lean=-0.35, squash=0.05)
    v4.pose(1, F(13.1), bob=0.8); v4.mood("determined", 1); v4.mood("grin", F(13.15))
    v4.pose(F(13.1) + 1, FRAMES, bob=1.2, cheer=1.0); v4.hop(F(13.3), 0.55); v4.hop(F(14.5), 0.55); v4.mood("wink", F(15.0))
    k4.finish(FRAMES); v4.finish(FRAMES)
    for side in (-1, 1):
        tv.tv_wall((side * 2.25, 3.9), 1, 3, ("bars", tv.LIVE, "grid"), rz=-side * 0.5, seed=4 + side)
        L.prop("brass_vase_01", (side * 1.45, 3.4, sl(side * 1.45, 3.4)), s=1.4)
        L.prop("pachira_aquatica_01", (side * 1.9, 4.5, 0), rz=side, s=0.9)
    L.prop("treasure_chest", (1.75, 1.6, 0), rz=-0.6, s=0.8)
    L.prop("wooden_crate_01", (-1.85, 1.3, 0), rz=0.5)
    L.prop("brass_goblets", (-1.85, 1.3, 0.3), rz=0.4)
    tv.rig(at=(0.0, 1.8), back=(tv.AMBER, "FFE2BC", tv.PINK, tv.AMBER), watts=130, key=230, fill=80)
    tv.wash((-3.6, 3.2, 4.45), (-3.6, 5.2, 1.6), 90, "FF6040")
    tv.wash((3.6, 3.2, 4.45), (3.6, 5.2, 1.6), 90, "FF6040")
    tv.point((0.0, -1.5, 2.2), 8, "FFD9B0", 0.3)
    tv.studio_camera((1.9, 0.3, 0), 0.6)
    tv.confetti(at=(0.4, 1.6), level=sl, start=F(13.1), end=F(16.2), n=230, lying=200, keep=(0.6, 1.35))
    tv.air(0.012)

# ================================================================== SHOTS (a new one about every 1.6 s)
# 1: frame 1: both coins, both choices, both columns
D.shot(0.0, 1.6, "floor", k1, size="full", pos=(0.0, -3.35, 1.95), look=(0.0, 1.9, 2.2), lens=35, fstop=4.0,
       move="dolly_in", amount=0.25, note="hook: both coins, both debts")
D.shot(1.6, 3.3, "floor", k1, size="medium", pos=(-1.35, -1.5, 1.35), look=(-0.55, 1.9, 1.72), lens=36, fstop=3.2,
       move="truck_right", amount=0.6, note="Kaasu picks the phone loan")
D.shot(3.3, 4.8, "floor", v1, size="medium", pos=(1.35, -1.5, 1.35), look=(0.55, 1.9, 1.72), lens=36, fstop=3.2,
       move="arc_left", amount=0.6, note="Velli picks the card bill")
D.shot(4.8, 6.5, "floor", k1, size="wide", angle="high", pos=(0.0, -3.0, 3.5), look=(0.0, 2.2, 1.75), lens=36, fstop=4.0,
       move="crane_down", amount=0.45, note="the race: months tick off the columns")
D.shot(6.5, 7.95, "shop", k2, size="full", pos=(-0.2, -3.4, 1.6), look=(0.0, 1.9, 1.92), lens=35, fstop=4.0,
       into="blend", move="pedestal_up", amount=0.7, note="month 9: Kaasu closes a loan and celebrates")
D.shot(7.95, 9.4, "shop", k2, size="close", yaw=16, frame="center", lens=40, fstop=2.8, move="dolly_in",
       amount=0.5, note="Kaasu's face as the number lands")
D.shot(9.4, 10.85, "shop", v2, size="medium", angle="low", pos=(0.3, -2.95, 0.7), look=(0.0, 2.0, 1.78), lens=36,
       fstop=3.5, move="arc_left", amount=0.35, note="the turn: who owes more, from below")
D.shot(10.85, 12.85, "count", k3, size="full", angle="eye", pos=(0.0, -3.0, 1.95), look=(0.0, 1.9, 1.55), lens=36,
       fstop=4.0, into="defocus", move="crane_up", amount=0.35, note="the interest, coin by coin")
D.shot(12.85, 14.4, "scale", v4, size="wide", pos=(0.0, -3.5, 1.85), look=(0.0, 2.0, 2.2), lens=35, fstop=4.0,
       into="blend", move="dolly_in", amount=0.3, note="the balance tips: the answer")
D.shot(14.4, 15.85, "scale", v4, size="close", angle="low", pos=(1.35, -1.0, 0.72), look=(0.35, 1.7, 1.62), lens=38,
       fstop=3.2, move="arc_right", amount=0.6, note="Velli wins, seen from below")
D.shot(15.85, 17.35, "floor", v1, size="full", pos=(0.3, -3.1, 1.45), look=(0.05, 1.9, 1.88), lens=36, fstop=4.0,
       into="dip", move="truck_left", amount=0.4, note="the score")
D.shot(17.35, 19.0, "floor", k1, size="wide", pos=(0.0, -3.35, 1.95), look=(0.0, 1.9, 2.15), lens=35, fstop=4.0,
       move="dolly_out", amount=0.2, note="the next race, back to the first frame")
D.hook(0.0, 0.9, 1.6, drop=False)
D.flash(13.1, 0.9)
D.finish()

# ================================================================== TEXT
ov = Overlay(S)


def centred(root):
    """Centre the lines of a two-line title on each other."""
    for o in root.children:
        if o.type == "FONT":
            o.data.align_x = "CENTER"; o.location.x = 0.0


END = FRAMES + 1
WHITE_V = "D6E6FF"
ov.text("Episode 3", "small", 1, END, y=0.133, x=0.27, color="gold", plate=True)
ov.text("Same ₹1,40,000 debt", "line", 1, F(2.15), y=0.185, hi="₹1,40,000")
centred(ov.text("Kaasu:\nphone first", "label", 1, F(2.15), y=0.268, x=-0.22, color="gold", maxw=0.4))
centred(ov.text("Velli:\ncard first", "label", 1, F(2.15), y=0.268, x=0.22, color=WHITE_V, maxw=0.4))
centred(ov.text("₹40,000 phone loan\n+ ₹1,00,000 card bill", "label", F(2.15), F(4.65), y=0.207, pop="slam"))
centred(ov.text("Kaasu:\nphone first", "label", F(2.15), F(3.35), y=0.315, color="gold", pop="slam"))
centred(ov.text("Velli:\ncard first", "label", F(3.35), F(4.65), y=0.315, color=WHITE_V, pop="slam"))
centred(ov.text("₹10,000 a month each.\nWho wins?", "label", F(4.65), F(6.65), y=0.207, pop="slam"))
centred(ov.text("Month 9:\nKaasu closes a loan!", "label", F(6.65), F(8.65), y=0.207, pop="slam"))
ov.text("Kaasu owes ₹77,161", "label", F(8.65), F(10.85), y=0.18, color="gold", pop="slam")
ov.text("Velli owes ₹75,010", "label", F(8.9), F(10.85), y=0.255, color=WHITE_V, pop="slam")
ov.text("Kaasu's interest: ₹39,087", "label", F(10.9), F(12.95), y=0.18, color="gold")
ov.text("Velli's interest: ₹33,026", "label", F(11.0), F(12.95), y=0.255, color=WHITE_V)
ov.text("Velli wins by ₹6,061!", "line", F(13.1), F(15.85), y=0.2, hi="₹6,061!", pop="slam")
ov.text("Kaasu 2 - 1 Velli", "line", F(15.9), END, y=0.19, pop="slam")
centred(ov.text("Next: no-cost EMI\nor pay full?", "label", F(16.3), END, y=0.29, color="gold", pop="slam"))
# the rates stay on screen with every number; per shot they sit where they cover nothing that counts
ov.text("18 months. Example rates: phone 15%, card 36% a year", "small", 1, F(1.6), y=0.337, plate=True, maxw=0.82)
ov.text("18 months. Example rates: phone 15%, card 36% a year", "small", F(1.6), F(6.5), y=0.601, plate=True, pop=False, maxw=0.82)
ov.text("18 months. Example rates: phone 15%, card 36% a year", "small", F(6.5), F(15.85), y=0.345, plate=True, pop=False, maxw=0.82)

a = render.cli()
if a.check:
    import check
    os.makedirs(a.out, exist_ok=True)
    check.run(S, ov, [int(v) for v in a.check.split(",")], a.out)
else:
    render.run(S, ov, a)
