"""'In this town, everyone knows the secret except me' - Kavya follows one red thread through a double-money plan.
Photorealism: four ready-made places (a hill trail in morning sun, hill cabins, a clock-tower square, a park at low sun)."""
import math
import os
import sys

sys.path.insert(0, os.environ["STYLE_SKILL"])
import bpy
import buddy
import engine
import kit
import places
import setlib as L
from mathutils import Vector
from typography import Overlay

FRAMES = 750                        # 25 s
F = places.Director.frame
kit.reset(seed=27)
S = engine.setup(FRAMES)
D = places.Director(S, FRAMES)


# ------------------------------------------------------------ hand-made things (coin materials)
def steel():
    m = bpy.data.materials.get("tiffin_steel")
    if m is None:
        m, nt, b = buddy._new_mat("tiffin_steel")
        nt.links.new(buddy._handled_metal(nt, b, (0.62, 0.64, 0.66), .22, .36), b.inputs["Base Color"])
    return m


def cloth(name, col):
    m = bpy.data.materials.get(name)
    if m is None:
        m, nt, b = buddy._new_mat(name)
        b.inputs["Base Color"].default_value = kit.rgb(col)
        b.inputs["Roughness"].default_value, b.inputs["Sheen Weight"].default_value = .85, .3
        nt.links.new(buddy._bump(nt, buddy._noise(nt, 40, 3, buddy._stretch(nt, (1, 1, 1))), .006, .5), b.inputs["Normal"])
    return m


def child(o, parent):
    o.parent = parent
    return o


def tiffin(name, r=0.15, tiers=3, food=False):
    """A stacked steel tiffin, base at the empty's origin. Returns (root, lid)."""
    s, dark = steel(), buddy._rubber()
    root = kit.empty((0, 0, 0), name)
    h = r * 0.72
    for k in range(tiers):
        z = k * (h + r * 0.07) + h / 2
        child(kit.cyl((0, 0, z), r, h, s, 40, bev=r * 0.09, smooth=True), root)
        child(kit.cyl((0, 0, z + h / 2 + r * 0.03), r * 0.94, r * 0.08, dark, 40), root)
    top = tiers * (h + r * 0.07)
    lid = child(kit.empty((0, 0, top), name + "_lid"), root)
    child(kit.cyl((0, 0, r * 0.07), r * 1.04, r * 0.16, s, 40, bev=r * 0.05, smooth=True), lid)
    child(kit.ball((0, 0, r * 0.13), (r * 0.8, r * 0.8, r * 0.2), s, 32), lid)
    child(kit.ball((0, 0, r * 0.36), r * 0.12, s, 20), lid)
    for sd in (-1, 1):
        child(kit.cube((sd * r * 1.04, 0, top / 2 + r * 0.05), (r * 0.06, r * 0.22, top + r * 0.1), s, bev=r * 0.02), root)
    pts = [(-r * 1.04, 0, top), (-r * 0.9, 0, top + r * 0.75), (0, 0, top + r * 1.05),
           (r * 0.9, 0, top + r * 0.75), (r * 1.04, 0, top)]
    child(kit.tube(pts, r * 0.065, s), root)
    if food:
        roti = cloth("roti", "C08A45")
        for k, (dx, dy) in enumerate(((0, 0), (r * 0.12, -r * 0.1), (-r * 0.1, r * 0.06))):
            child(kit.cyl((dx, dy, top + r * 0.02 + k * r * 0.07), r * 0.82, r * 0.07, roti, 24, bev=r * 0.02, smooth=True), root)
    return root, lid


def coin_disc(loc, r, parent, rx=0.0, ry=0.0):
    o = child(kit.cyl(loc, r, r * 0.22, buddy._rim_mat(False), 24, (rx, ry, 0), bev=r * 0.05, smooth=False), parent)
    return o


def money_box(at, away=-0.35, name="box"):
    """A steel cash box on a wooden stool, tied with a red thread. Returns (box, [thread parts])."""
    stool = L.prop("wooden_stool_01", at.at(0.0, away), rz=at.facing(12))
    sw, sd, sh = L.size("wooden_stool_01")
    box = L.prop("metal_toolbox", at.at(0.0, away, sh), rz=at.facing(0), w=0.50, name=name)
    bw, bd, bh = L.size("metal_toolbox")
    k = 0.50 / bw
    w, d, h = bw * k / 2, bd * k / 2, bh * k
    heap = kit.empty(at.at(0.0, away, sh), name + "_money")     # the money in it: the same heap in both boxes
    heap.rotation_euler.z = at.facing(0)
    for i in range(22):
        u, v = (i * 0.618) % 1.0, (i * 0.377) % 1.0
        coin_disc(((u - 0.5) * w * 1.5, (v - 0.5) * d * 1.2, h * 0.64 + 0.028 * ((i * 7) % 3)), 0.052, heap,
                  0.25 * math.sin(i * 2.1), 0.3 * math.cos(i * 1.3))
    red = cloth("thread_red", "E5231E")
    root = kit.empty(at.at(0.0, away, sh), name + "_thread")
    root.rotation_euler.z = at.facing(0)
    g, parts = 0.008, []

    def loop(pts):
        o = child(kit.tube(pts + [pts[0]], 0.011, red), root)
        for p in o.data.splines[0].bezier_points:
            p.handle_left_type = p.handle_right_type = "VECTOR"
        parts.append(o)

    for x in (-w * 0.42, -w * 0.30):                      # round the box, front to back (two turns: it reads)
        loop([(x, -d - g, g), (x, -d - g, h * 0.93), (x, -d * 0.55, h + g), (x, d * 0.55, h + g),
              (x, d + g, h * 0.93), (x, d + g, g)])
    loop([(-w - g, -d - g, h * 0.40), (w + g, -d - g, h * 0.40), (w + g, d + g, h * 0.40), (-w - g, d + g, h * 0.40)])
    kx, ky, kz = -w * 0.36, -d - g - 0.012, h * 0.40
    for sd_ in (-1, 1):                                   # the bow and its two tails
        parts.append(child(kit.tube([(kx, ky, kz), (kx + sd_ * 0.07, ky - .01, kz + 0.055), (kx + sd_ * 0.085, ky - .01, kz + 0.005),
                                     (kx, ky, kz)], 0.010, red), root))
        parts.append(child(kit.tube([(kx, ky, kz), (kx + sd_ * 0.035, ky - .02, kz - 0.07), (kx + sd_ * 0.075, ky - .02, kz - 0.13)],
                                    0.009, red), root))
    parts.append(child(kit.ball((kx, ky, kz), 0.022, red, 16), root))
    return box, parts


def moustache(b):
    m = buddy._rubber()
    for sd in (-1, 1):
        o = child(kit.tube([(0, -0.215, -0.135), (sd * 0.14, -0.23, -0.165), (sd * 0.27, -0.215, -0.15), (sd * 0.35, -0.2, -0.09)],
                           0.045, m), b.root)
        for p, k in zip(o.data.splines[0].bezier_points, (1.2, 1.1, 0.7, 0.2)):
            p.radius = k


def bindi(b):
    child(kit.ball((0, -0.185, 0.37), (0.05, 0.02, 0.05), cloth("bindi_red", "C01818"), 20), b.root)
    for sd in (-1, 1):                                     # small gold studs at the sides
        child(kit.ball((sd * 0.97, -0.17, -0.12), (0.075, 0.075, 0.075), buddy._rim_mat(False), 20), b.root)


def police_cap(b):
    khaki, black = cloth("khaki", "8C7A48"), buddy._leather()
    band = child(kit.cyl((0, 0, 1.08), 0.56, 0.2, khaki, 40, bev=0.02, smooth=True), b.root)
    band.scale = (1, 0.55, 1)
    top = child(kit.cyl((0, 0, 1.25), 0.72, 0.15, khaki, 40, bev=0.06, smooth=True), b.root)
    top.scale = (1, 0.6, 1)
    strap = child(kit.cyl((0, 0, 1.015), 0.575, 0.07, black, 40, bev=0.01, smooth=True), b.root)
    strap.scale = (1, 0.56, 1)
    peak = child(kit.cyl((0, -0.27, 0.985), 0.44, 0.045, black, 32, (math.radians(10), 0, 0), bev=0.012, smooth=True), b.root)
    peak.scale = (1, 0.58, 1)
    coin_disc((0, -0.34, 1.11), 0.085, b.root, rx=math.pi / 2)


def hang(t, b, arm, dz=0.0):
    """Hangs a tiffin (base-origin, world size) from a buddy's glove."""
    k = 1.0 / b.scale
    t.parent = b.arms[arm]
    top = 0.0
    for c in t.children_recursive:
        if c.type == "CURVE":
            top = max(top, max(p.co.z for p in c.data.splines[0].bezier_points))
    t.location = ((-0.06 if arm == 0 else 0.06), -0.08, -0.66 - top * k + dz)
    t.scale = (k, k, k)


def offstage(b, f0, f1):
    """Switches a buddy (and what it holds) off from frame f0 up to f1, and back to how it was."""
    parts = list(b.g.children_recursive)
    states = []
    for f in (f0 - 1, f1):
        S.frame_set(f)
        states.append([o.hide_render for o in parts])
    for o, before, after in zip(parts, *states):
        for f, hidden in ((f0 - 1, before), (f0, True), (f1, after)):
            for path in ("hide_render", "hide_viewport"):
                setattr(o, path, hidden)
                o.keyframe_insert(path, frame=f)
    S.frame_set(1)


# ------------------------------------------------------------ 1. the hill trail, morning
with D.place("hill", "mountains/trail_morning", ev=0.12) as at:
    k1 = at.buddy(hat="beanie")
    u1 = at.buddy(-1.12, 1.55, turn=48, metal="silver", seed=5)
    a1 = at.buddy(1.12, 1.6, turn=-48, metal="silver", seed=8)
    moustache(u1)
    bindi(a1)

    t_left, _ = tiffin("carry_l", 0.165, 4)
    hang(t_left, k1, 0)
    t_right, _ = tiffin("carry_r", 0.165, 4)
    hang(t_right, k1, 1)

    k1.pose(1, F(2.7), bob=0.7)
    k1.pose(F(2.7), F(3.9), bob=0.25, lean=0.12)
    at.walk(k1, F(3.95), F(5.85), right=0.72, away=0.1)
    k1.pose(F(3.95), F(5.85), walk=1.0, lean=0.25)
    k1.pose(F(5.95), F(8.8), bob=0.4, lean=0.35)
    k1.mood("bored", 1)
    k1.mood("determined", F(3.9))
    k1.mood("shocked", F(6.25))
    k1.mood("determined", F(7.9))
    k1.finish(FRAMES)

    u1.pose(1, FRAMES, bob=0.5, lean=0.6, point=0.15)
    a1.pose(1, FRAMES, bob=0.6, lean=-0.6, hold=0.4)
    u1.mood("smug", 1)
    a1.mood("grin", 1)
    u1.finish(FRAMES)
    a1.finish(FRAMES)

    # The two who know get a shot to themselves, huddled, with Kavya out of it. Nothing jumps (a jump would smear in the
    # motion blur): Kavya and the two are switched off, and a huddled pair of the same two is switched on.
    u1h = at.buddy(-0.66, 1.6, turn=48, metal="silver", seed=5)
    a1h = at.buddy(0.66, 1.6, turn=-48, metal="silver", seed=8)
    moustache(u1h)
    bindi(a1h)
    for b, mood in ((u1h, "wink"), (a1h, "grin")):
        b.enter = F(1.73)
        b.pose(1, F(2.75), bob=0.6, lean=0.6 if mood == "wink" else -0.6)
        b.mood(mood, 1)
        b.finish(FRAMES)
        offstage(b, F(2.75), FRAMES + 1)
    for b in (k1, u1, a1):
        offstage(b, F(1.73), F(2.75))
    WHISPER = at.at(0.0, 1.6)
    # (a shot aimed at a point has no face to turn to: each place gives the yaw that looks the way its spot is filmed)
    Y_HILL = math.degrees(at.facing(0))

    # the one tiffin that clinks: set down on a crate in front of her
    crate = L.prop("wooden_crate_01", at.at(0.86, -0.62), rz=at.facing(8), w=0.72)
    ch = L.size("wooden_crate_01")[2] * 0.72 / L.size("wooden_crate_01")[0]
    clink, lid = tiffin("clink", 0.17, 3)
    clink.location = at.at(0.78, -0.62, ch)
    top = lid.location.z
    inside = kit.empty((0, 0, top), "clink_coins")
    inside.parent = clink
    for i, (x, y, z, rx, ry) in enumerate(((-0.07, -0.05, 0.035, 1.25, 0.3), (0.05, -0.08, 0.05, 1.45, -0.35),
                                           (0.0, 0.03, 0.06, 1.05, 0.05), (0.09, 0.02, 0.03, 0.5, 0.6),
                                           (-0.09, 0.04, 0.02, 0.3, -0.5), (0.02, -0.11, 0.012, 0.15, 0.1))):
        coin_disc((x, y, z), 0.066, inside, rx, ry)
    for f, z, tilt in ((F(6.0), 0.0, 0.0), (F(6.2), 0.14, -0.35), (F(6.35), 0.06, 0.1), (F(6.55), 0.17, -0.45),
                       (F(6.8), 0.16, -0.42), (F(8.8), 0.17, -0.45)):
        kit.key(lid, "location", f, (0, 0.04 if z > 0.1 else 0, top + z))
        kit.key(lid, "rotation_euler", f, (tilt, 0, 0))
    for i, (dx, dur) in enumerate(((-0.2, 0), (0.17, 3), (0.05, 6))):      # three coins hop out with the clink
        c = coin_disc((0, -0.05, top), 0.06, clink, 1.4, 0.3 * i)
        f0 = F(6.2) + dur
        for df, px, pz in ((0, 0.0, 0.02), (6, dx * 0.7, 0.34), (11, dx, 0.2)):
            kit.key(c, "location", f0 + df, (px, -0.05 - 0.02 * df / 3, top + pz))
            kit.key(c, "rotation_euler", f0 + df, (1.4 + df * 0.25, 0.3 * i, df * 0.3))
        for df, px, pz, rx in ((16, dx * 1.25, -top + 0.012, 0.0),):
            kit.key(c, "location", f0 + df, (px, -0.19, pz))
            kit.key(c, "rotation_euler", f0 + df, (rx + 6.28, 0, 0.6 * i))
        kit.show_between(c, f0)
    for o in [crate, clink]:
        kit.show_between(o, F(5.95))
    # the tiffin she set down leaves her right hand
    kit.show_between(t_right, 1, F(5.95))
    CLINK = (at.at(0.66, -3.45, 1.58), at.at(0.74, -0.45, 1.10))

# ------------------------------------------------------------ 2. Uncle pays in (hill cabins)
with D.place("uncle", "resting_place/cabins", ev=0.15) as at:
    k2 = at.buddy(-0.66, 0.14, turn=28, hat="beanie")
    u2 = at.buddy(0.66, 0.24, turn=-22, metal="silver", seed=5)
    moustache(u2)
    box2, thread2 = money_box(at)
    for p in thread2:
        kit.show_between(p, F(9.45))
    k2.pose(1, F(9.0), bob=0.6)
    k2.pose(F(9.0), F(9.9), bob=0.3, point=0.55, lean=0.45)
    k2.pose(F(9.9), FRAMES, bob=0.6)
    k2.mood("determined", 1)
    k2.mood("wink", F(10.0))
    u2.pose(1, F(9.4), bob=0.8, cheer=0.15)
    u2.pose(F(9.4), FRAMES, bob=0.7, hold=0.3)
    u2.mood("grin", 1)
    k2.finish(FRAMES)
    u2.finish(FRAMES)
    Y_UNCLE = math.degrees(at.facing(0))
    PAIR2 = at.at(0.0, 0.1)
    BOX2 = (at.at(0.0, -2.05, 1.22), at.at(0.0, -0.35, 0.70))

# ------------------------------------------------------------ 3. Aunty's "profit" (the clock tower square)
with D.place("aunty", "piazza_san_marco/clocktower", ev=0.05) as at:
    a3 = at.buddy(0.62, 0.15, turn=-18, metal="silver", seed=8)
    k3 = at.buddy(-1.22, 0.35, turn=36, hat="beanie")
    bindi(a3)
    box3, thread3 = money_box(at)
    at.walk(k3, F(15.15), F(15.75), right=-0.82, away=0.05)
    k3.pose(F(1.0), F(15.15), bob=0.3)
    k3.pose(F(15.15), F(15.75), walk=1.0)
    k3.pose(F(15.75), FRAMES, bob=0.4, point=0.8)
    k3.mood("determined", 1)
    k3.mood("smug", F(16.0))
    k3.enter = F(15.15)
    a3.pose(1, F(13.7), bob=1.0, cheer=0.55)
    a3.pose(F(13.7), FRAMES, bob=0.2, lean=-0.4)
    a3.mood("grin", 1)
    a3.mood("shocked", F(15.3))
    k3.finish(FRAMES)
    a3.finish(FRAMES)
    BOX3 = (at.at(0.0, -2.05, 1.22), at.at(0.0, -0.35, 0.70))
    PROUD = at.at(0.36, 0.0)
    PAIR3 = at.at(-0.1, 0.1)
    Y_AUNTY = math.degrees(at.facing(0))

# ------------------------------------------------------------ 4. the summit at low sun
with D.place("sunset", "borghese_gardens/sun", ev=0.18) as at:
    k4 = at.buddy(-0.72, 0.0, turn=16, hat="beanie")
    o4 = at.buddy(0.92, 0.22, turn=-18, metal="silver", shades=True, seed=11)
    c4 = at.buddy(-0.34, -0.14, turn=20, metal="silver", seed=13)
    police_cap(c4)

    # Kavya's phone (in her right glove until the police are on the way)
    phone = kit.empty((0, 0, 0), "phone")
    child(kit.cube((0, 0, 0), (0.15, 0.035, 0.28), buddy._rubber(), bev=0.02), phone)
    child(kit.cube((0, -0.02, 0.005), (0.125, 0.006, 0.235), kit.glow("9FF0C0", 0.9), bev=0.004), phone)
    child(kit.ball((0, -0.026, -0.06), (0.032, 0.006, 0.032), kit.glow("18B36B", 1.4), 16), phone)
    phone.parent = k4.root
    phone.location = (1.30, -0.30, -0.16)
    phone.scale = (2.1, 2.1, 2.1)
    phone.rotation_euler = (0, 0.28, 0)

    k4.pose(1, F(17.95), bob=0.45, hold=1.0)
    k4.pose(F(18.1), F(20.0), bob=0.5)
    at.walk(k4, F(20.0), F(20.85), right=-1.3, away=0.3)        # steps back to make room for the constable
    k4.pose(F(20.0), F(20.85), walk=1.0)
    k4.pose(F(20.9), FRAMES, bob=0.7)
    k4.mood("determined", 1)
    k4.mood("shocked", F(18.95))
    k4.mood("smug", F(19.75))
    k4.mood("grin", F(22.8))
    k4.finish(FRAMES)
    kit.show_between(phone, 1, F(18.1))

    o4.enter = F(18.1)
    o4.pose(F(18.1), F(18.95), bob=0.8, wave=0.6)
    o4.pose(F(18.95), F(20.9), bob=0.6, point=0.5)
    o4.pose(F(20.95), FRAMES, bob=0.15, lean=0.5)
    o4.mood("smug", 1)
    o4.mood("shocked", F(21.25))
    o4.mood("worried", F(23.1))
    o4.finish(FRAMES)

    c4.enter = F(20.95)
    c4.pose(1, FRAMES, bob=0.45)
    c4.mood("determined", 1)
    c4.mood("smug", F(22.7))
    c4.finish(FRAMES)

    case = L.prop("vintage_suitcase", at.at(0.8, -0.42), rz=at.facing(-14), w=0.7, name="case")
    sw, sd, sh = L.size("vintage_suitcase")
    ck = 0.7 / sw
    stuffed = kit.empty((0, 0, 0), "stuffed")
    for i, (x, z, ry) in enumerate(((-0.2, 1.0, 0.5), (-0.1, 1.04, -0.2), (0.14, 1.02, 0.35), (0.22, 0.99, -0.5))):
        coin_disc((x, -0.02, sh * ck * 0.94 * z), 0.075, stuffed, math.pi / 2, ry)
    for x, col in ((0.29, "D9A0A0"), (-0.3, "7FA8C9")):        # a sleeve and a sock caught in the lid
        child(kit.cube((x, -sd * ck * 0.5, sh * ck * 0.56), (0.1, 0.025, 0.2), cloth("sleeve_" + col, col), bev=0.012, rz=0.0), stuffed)
    stuffed.parent = case
    stuffed.scale = (1 / case.scale.x,) * 3
    a, b_ = at.at(1.05, 0.55), at.at(0.72, -0.56)
    for i in range(0, 13, 2):
        u = kit.ease(i / 12)
        kit.key(case, "location", F(18.6) + i, a.lerp(b_, u))
    kit.show_between(case, F(18.6))

    # the constable's lunch box, on a stool in front of him, next to the packed suitcase
    stool4 = L.prop("wooden_stool_01", at.at(0.1, -0.76), rz=at.facing(14), s=0.55)
    ct, clid = tiffin("police_tiffin", 0.15, 3, food=True)
    ct.location = at.at(0.1, -0.76, L.size("wooden_stool_01")[2] * 0.55)
    kit.show_between(stool4, F(20.95))
    z0 = clid.location.z
    # the lid comes off and is set down on the packed suitcase, so the two "packed" things sit side by side
    rest = at.at(0.62, -0.56, sh * ck + 0.06) - ct.location
    for f, p, tilt in ((F(20.95), Vector((0, 0, z0)), 0.0), (F(21.7), Vector((0, 0, z0)), 0.0),
                       (F(21.9), Vector((0, 0, z0 + 0.3)), -0.55), (F(22.1), rest * 0.6 + Vector((0, 0, 0.42)), -0.35),
                       (F(22.35), rest, -0.08), (FRAMES, rest, -0.08)):
        kit.key(clid, "location", f, p)
        kit.key(clid, "rotation_euler", f, (tilt, 0, 0))
    kit.show_between(ct, F(20.95))
    MID = at.at(0.12, 0.05)
    END = at.at(-0.18, 0.05)
    Y_SUN = math.degrees(at.facing(0))

# ------------------------------------------------------------ shots (the camera keeps pulling back: she sees more than they do)
D.hook(0.0, 0.6, 1.73)
D.shot(0.0, 1.73, "hill", k1, size="medium", angle="eye", move="dolly_out", amount=0.7, yaw=0, frame="center",
       open="rush", note="hook: alone with her tiffins while two coins whisper behind")
D.shot(1.73, 2.75, "hill", WHISPER, height=1.55, size="full", angle="eye",
       move="static", yaw=Y_HILL, frame="center", note="the two who know")
D.shot(2.75, 3.95, "hill", k1, size="close", angle="low", move="dolly_out", amount=0.6, yaw=10, frame="center",
       screen_y=0.79, note="except me: deadpan")
D.shot(3.95, 5.95, "hill", k1, size="full", angle="low", move="track+dolly_out", amount=0.8, yaw=-8, frame="center",
       note="huss: hauling up the trail")
D.shot(5.95, 8.8, "hill", clink, size="medium", angle="high", move="dolly_out", amount=1.7, pos=CLINK[0], look=CLINK[1], lens=40,
       fstop=2.8, note="the clink: coins, not lunch")
D.shot(8.8, 10.4, "uncle", PAIR2, height=1.55, size="full", angle="eye", move="dolly_out",
       amount=0.8, yaw=Y_UNCLE, into="dip", frame="center", note="Uncle pays in; she ties the thread")
D.shot(10.4, 11.85, "uncle", box2, size="close", angle="high", move="static", pos=BOX2[0], look=BOX2[1], lens=45, fstop=2.8,
       note="BEFORE: the thread on Uncle's box")
D.shot(11.85, 13.7, "aunty", PROUD, height=1.55, size="medium", angle="low", move="dolly_out", amount=0.8, yaw=Y_AUNTY + 6, frame="center", into="dip",
       note="next day: Aunty crowing")
D.shot(13.7, 15.15, "aunty", box3, size="close", angle="high", move="static", pos=BOX3[0], look=BOX3[1], lens=45, fstop=2.8,
       into="smash", note="AFTER: the same thread")
D.shot(15.15, 16.75, "aunty", PAIR3, height=1.55, size="full", angle="eye", move="dolly_out+truck_left",
       amount=0.8, yaw=Y_AUNTY, frame="center", note="her profit is his money")
D.shot(16.75, 18.1, "sunset", k4, size="medium", angle="eye", move="arc_right", amount=0.8, yaw=6, frame="center", into="blend",
       note="she calls first")
D.shot(18.1, 20.95, "sunset", MID, height=1.55, size="full", angle="eye", move="dolly_out", amount=0.9, yaw=Y_SUN - 4, frame="center",
       note="VIP secret: the packed suitcase")
D.shot(20.95, 25.0, "sunset", END, height=1.72, size="full", angle="low", move="dolly_out", amount=1.1, yaw=Y_SUN + 6, frame="center",
       into="smash", note="the constable and the lunch box")
D.flash(13.72, 0.7)
D.punch(22.7, 0.6)
D.finish()

# ------------------------------------------------------------ text (every string is in meta.json)
ov = Overlay(S)


# four tiffin icons at the top: one lights at each landing
def icon_mat(name, col, alpha):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    e, out = nt.nodes.new("ShaderNodeEmission"), nt.nodes.new("ShaderNodeOutputMaterial")
    e.inputs["Color"].default_value = kit.rgb(col)
    tr, mx = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    mx.inputs["Fac"].default_value = alpha
    nt.links.new(tr.outputs[0], mx.inputs[1])
    nt.links.new(e.outputs[0], mx.inputs[2])
    nt.links.new(mx.outputs[0], out.inputs[0])
    return m


def icon_parts(x, y, mat):
    parts = []
    for k in range(3):
        o = kit.cube((x, y - 0.20 + k * 0.205, 0), (0.56, 0.17, 0.05), mat, bev=0.06)
        parts.append(o)
    parts.append(kit.cube((x, y + 0.405, 0), (0.40, 0.085, 0.05), mat, bev=0.04))
    parts.append(kit.tube([(x - 0.30, y - 0.2, 0), (x - 0.34, y + 0.45, 0), (x, y + 0.64, 0), (x + 0.34, y + 0.45, 0),
                           (x + 0.30, y - 0.2, 0)], 0.028, mat))
    for o in parts:
        bpy.context.scene.collection.objects.unlink(o)
        ov.scene.collection.objects.link(o)
    return parts


dim, lit = icon_mat("icon_dim", "FFFFFF", 0.42), icon_mat("icon_lit", "gold", 1.0)
for i, t in enumerate((0.0, 8.8, 11.85, 16.75)):
    for mat_, z, start, end in ((dim, 0.0, 1, F(t) if t else 2), (lit, 0.1, F(t) if t else 2, None)):
        root = kit.empty(((i - 1.5) * 0.85, 8 - 16 * 0.150, z), "icon", ov.scene)
        root.scale = (0.62,) * 3
        for o in icon_parts(0.0, 0.0, mat_):
            o.parent = root
            kit.show_between(o, start, end)

# hook
ov.text("IN THIS TOWN,", "line", 1, F(3.95), y=0.208, maxw=0.72)
ov.text("EVERYONE KNOWS", "line", F(0.6), F(3.95), y=0.28, pop="slam", maxw=0.68)
ov.text("THE SECRET", "line", F(1.73), F(3.95), y=0.352, hi="SECRET", pop="slam", maxw=0.68)
ov.text("EXCEPT ME", "hero", F(2.75), F(3.95), y=0.445, color="gold", pop="slam", maxw=0.62)
# huss
ov.text("HUSS", "line", F(3.97), F(5.95), y=0.20, x=-0.22, pop="slam")
ov.text("HUSS", "line", F(4.55), F(5.95), y=0.29, x=0.0, pop="slam")
ov.text("HUSS", "line", F(5.13), F(5.95), y=0.38, x=0.22, color="gold", pop="slam")
# the clink
ov.text("ONE TIFFIN", "line", F(5.95), F(7.25), y=0.20)
ov.text("CLINKS…", "line", F(6.2), F(7.25), y=0.285, hi="CLINKS…", pop="slam")
ov.text("“GUARANTEED", "line", F(7.25), F(8.8), y=0.20, pop="slam")
ov.text("DOUBLE!”", "hero", F(7.25), F(8.8), y=0.30, color="gold", pop="slam")
ov.text("RED FLAG 1", "label", F(7.45), F(8.8), y=0.405, color="coral", plate=True)
# Uncle
ov.text("UNCLE PAYS", "line", F(8.85), F(10.4), y=0.20)
ov.text("₹10,000", "hero", F(8.85), F(10.4), y=0.30, color="gold")
ov.text("INTO “THE PLAN”", "label", F(9.0), F(10.4), y=0.40, plate=True)
ov.text("BEFORE:", "label", F(10.4), F(11.8), y=0.202, color="mint", plate=True)
ov.text("I TIE A THREAD", "line", F(10.4), F(11.8), y=0.282, hi="THREAD")
# Aunty
ov.text("NEXT DAY", "label", F(11.9), F(13.7), y=0.202, plate=True)
ov.text("AUNTY'S", "line", F(12.0), F(13.7), y=0.282)
ov.text("“PROFIT”", "hero", F(12.3), F(13.7), y=0.382, color="gold", pop="slam")
ov.text("AFTER:", "label", F(13.72), F(15.15), y=0.202, color="coral", plate=True)
ov.text("SAME THREAD!", "line", F(13.72), F(15.15), y=0.282, hi="SAME", pop="slam")
ov.text("HER PROFIT =", "line", F(15.18), F(16.75), y=0.20)
ov.text("UNCLE'S MONEY", "line", F(15.18), F(16.75), y=0.29, hi="MONEY", pop="slam")
ov.text("RED FLAG 2", "label", F(15.4), F(16.75), y=0.38, color="coral", plate=True)
# the summit
ov.text("I CALL THE", "line", F(16.78), F(18.1), y=0.20)
ov.text("POLICE", "hero", F(16.78), F(18.1), y=0.30, color="gold")
ov.text("THE PLAN’S BOSS", "label", F(18.15), F(20.95), y=0.202, plate=True)
ov.text("VIP SECRET:", "line", F(18.15), F(20.95), y=0.278, hi="VIP")
ov.text("A PACKED", "line", F(19.0), F(20.95), y=0.356, pop="slam")
ov.text("SUITCASE", "hero", F(19.0), F(20.95), y=0.455, color="gold", pop="slam")
# payoff
ov.text("IN THIS TOWN,", "label", F(21.0), None, y=0.204, plate=True)
ov.text("EVERYONE PACKS", "line", F(21.4), None, y=0.282)
ov.text("LUNCH.", "line", F(21.4), None, y=0.356)
ov.text("YOU PACKED EARLY.", "line", F(22.7), None, y=0.446, color="gold", pop="slam", maxw=0.92)

engine.run(D, ov)
