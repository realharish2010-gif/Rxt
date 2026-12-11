"""Time traveller Reel in Low-poly World: a buddy from 2006 lands on a tea-garden hillside with a chai stall.

python reels_blender.py stills posts/2026-12-11_141315
python reels_blender.py run posts/2026-12-11_141315 -- --check 1,150,330,700 --out test
"""
import os, sys, math
SKILL = os.environ.get("STYLE_SKILL", os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, SKILL)
import bpy, bmesh
from mathutils import Vector
import kit, filmi, render
from buddy import Buddy
from typography import Overlay

FRAMES = 720            # round(24 s * 30)


def T(t):
    """Seconds -> 1-based frame."""
    return int(round(t * 30)) + 1


kit.reset(seed=23)
S = render.setup(frames=FRAMES)
filmi.look()

# ------------------------------------------------------------------ SET: tea-garden hillside
filmi.day_sky(top="1F52A0", mid="4A8AD0", horizon="A6CEEC")
filmi.sun(strength=3.8, elev=20, azim=-52, col="FFD09A")

STALL = (2.9, 5.8)       # chai stall centre
POD = (-2.9, 5.0)        # crashed time pod
B_POS = (-0.7, 1.5)      # the buddy from 2006
S_POS = (2.8, 5.5)       # the chai seller (behind her counter)
TOWER = (1.2, 1.7)       # the stack of chai cups


def terr(y):
    """Terraced hillside: flat steps with a soft riser, capped so the hill stops climbing."""
    if y < 6:
        return 0.0
    y = min(y, 38)
    t = (y - 6) / 3.0
    k = math.floor(t)
    return 0.95 * (k + kit.ease((t - k - 0.65) / 0.35))


def height(x, y):
    return terr(y) + max(0.0, abs(x) - 9) * 0.35 + 0.1 * math.sin(x * 1.7 + y * 0.9) * (1 if y > -1 else 0.4)


def colour(x, y, z, slope):
    if slope > 0.3 and y > 5:
        return "dirt"
    return ("9DBE45", "8DB23F", "A9C84F", "86AD3C", "B4C752")[int(abs(x * 3.1 + y * 1.7)) % 5]


F = filmi.Facets(var=0.1)
F.surface(54, 48, 1.5, (-40, -14), height, colour)

# tea bushes in terrace rows
for k in range(9):
    for row in (0.5, 1.7):
        y = 6 + 3 * k + row
        for i in range(34):
            x = -17 + i * 1.0 + (kit.random.uniform(-0.25, 0.25))
            if y < 10 and 0.2 < x < 6.0:
                continue          # the stall
            if y < 8 and -5.8 < x < -1.2:
                continue          # the pod
            F.ico((x, y + kit.random.uniform(-0.2, 0.2), height(x, y) + 0.22), 0.52,
                  ["pine2", "grass2", "pine", "pine3"], 0, 0.22, squash=(1.15, 1.0, 0.65))


def stall(cx, cy):
    for sx in (-2.2, 2.2):
        for sy in (-1.6, 1.6):
            F.box((cx + sx, cy + sy, 1.65), (0.2, 0.2, 3.3), "wood")
    for i in range(8):                                     # striped awning
        col = "roof2" if i % 2 == 0 else "snow"
        F.box((cx - 2.45 + i * 0.7, cy, 3.4), (0.7, 3.8, 0.14), col, rot=(0.2, 0, 0), var=0.05)
        F.box((cx - 2.45 + i * 0.7, cy - 1.95, 3.05), (0.7, 0.06, 0.5), col, var=0.05)   # valance
    F.box((cx, cy - 1.05, 0.5), (4.6, 1.0, 1.0), "wood2")                              # counter
    F.box((cx, cy - 1.05, 1.05), (4.8, 1.2, 0.12), "wood")
    F.box((cx, cy + 1.7, 1.4), (4.8, 0.18, 2.8), "wood", var=0.15)                    # back wall
    F.box((cx, cy + 1.45, 1.9), (4.4, 0.5, 0.1), "wood2")                              # shelf
    for i, c in enumerate(("C2413A", "E8A93A", "3F7F45", "F2F0EA", "C2413A", "E8A93A")):
        F.box((cx - 1.9 + i * 0.75, cy + 1.45, 2.15), (0.4, 0.4, 0.5), c)              # jars
    F.box((cx + 1.6, cy - 0.7, 1.28), (0.9, 0.7, 0.35), "rock2")                       # stove
    F.cone((cx + 1.6, cy - 0.7, 1.75), 0.42, 0.3, 0.6, "rock3", 8)                     # steel kettle
    F.cone((cx + 1.2, cy - 0.7, 1.85), 0.1, 0.05, 0.5, "rock3", 5, tilt=(0, 0.9))      # spout
    F.ico((cx + 1.6, cy - 0.7, 2.15), 0.2, "rock", 0, 0.1)
    for k, (dx, dz) in enumerate(((0.0, 2.5), (0.25, 2.9), (-0.1, 3.25))):               # steam puffs
        F.ico((cx + 1.6 + dx, cy - 0.7, dz), 0.2 - k * 0.02, ["cloud", "cloud2"], 0, 0.15)
    for dx in (-2.8, -3.3):                                                              # crates and a sack
        F.box((cx + dx, cy - 0.6, 0.35), (0.7, 0.7, 0.7), "wood2", rot=(0, 0, 0.3 * dx))
    F.ico((cx + 3.0, cy - 0.5, 0.4), 0.55, ["E4D3A2", "D5C28E"], 1, 0.12, squash=(1, 1, 0.9))


def pod(x, y):
    F.ico((x, y, 0.05), 2.5, ["dirt", "rock2"], 1, 0.2, squash=(1, 1, 0.1))            # scorch mark
    F.ico((x, y, 1.45), 1.75, ["B9C6D3", "9DB0C2", "8396AB"], 1, 0.1, squash=(1, 1, 1.2), var=0.12)
    F.cone((x, y, 0.3), 1.65, 1.95, 0.6, "6C7C8E", 8)
    for a in (0.3, 2.4, 4.5):
        F.box((x + math.cos(a) * 1.7, y + math.sin(a) * 1.7, 0.7), (0.22, 1.1, 1.3), "C2413A", rot=(0, 0, a + math.pi / 2))
    F.cone((x, y, 3.5), 0.06, 0.03, 1.2, "rock2", 5)
    F.ico((x, y, 4.15), 0.17, ["E8A93A"], 0, 0.1)
    kit.cyl((x, y - 1.6, 1.7), 0.5, 0.12, kit.glow("7FF0E8", 2.2), 8, rot=(math.pi / 2, 0, 0))   # porthole
    bpy.ops.mesh.primitive_torus_add(major_radius=2.25, minor_radius=0.1, major_segments=10, minor_segments=4,
                                     location=(x, y, 2.5), rotation=(0.2, 0.0, 0.0))
    kit._finish(bpy.context.object, kit.glow("5FE3E0", 3.0))
    l = bpy.data.lights.new("pod_light", "POINT"); l.energy = 0; l.color = kit.rgb("7FF0E8")[:3]; l.shadow_soft_size = 0.4
    lo = bpy.data.objects.new("pod_light", l); bpy.context.scene.collection.objects.link(lo)
    lo.location = (x, y - 2.2, 1.6)
    for f, e in ((1, 3500), (10, 1200), (28, 250), (T(21.5), 250), (T(21.5) + 3, 4000), (T(21.5) + 16, 0)):
        l.energy = e; l.keyframe_insert("energy", frame=f)


stall(*STALL)
pod(*POD)
F.box((TOWER[0], TOWER[1], 0.06), (1.0, 1.0, 0.12), "wood2")                            # the cup tower's plank

# jetty-free valley dressing: pines on the flanks, autumn trees, rocks, a fence, a path, ground cover
for k in range(46):
    x = kit.random.choice((-1, 1)) * kit.random.uniform(7.5, 36); y = kit.random.uniform(3, 50)
    filmi.pine(F, (x, y, height(x, y) - 0.1), kit.random.uniform(3.5, 7.5))
for k in range(12):
    x = kit.random.choice((-1, 1)) * kit.random.uniform(7, 15); y = kit.random.uniform(-1, 14)
    filmi.leaf_tree(F, (x, y, height(x, y) - 0.1), kit.random.uniform(2.4, 3.8))
for k in range(18):
    x = kit.random.choice((-1, 1)) * kit.random.uniform(5, 22); y = kit.random.uniform(-4, 18)
    filmi.rock(F, (x, y, height(x, y) - 0.1), kit.random.uniform(0.4, 1.3))
filmi.fence(F, (-9.5, 0.5, height(-9.5, 0.5)), (-5.5, 3.0, height(-5.5, 3.0)), posts=5)
filmi.path(F, (1.2, -4.0, height(1.2, -4.0)), (1.6, 3.2, height(1.6, 3.2)), n=9)
filmi.scatter(F, height, area=(-12, 12, -6, 14), tufts=170, flowers=70, bushes=8, shrooms=8,
              keep=((B_POS[0], B_POS[1], 1.7), (TOWER[0], TOWER[1], 1.0), (S_POS[0], 4.0, 3.0), (POD[0], POD[1], 2.6),
                    (1.2, -0.5, 1.3)))
filmi.scatter(F, height, area=(-6, 6, -4.5, 0.4), tufts=70, flowers=45, bushes=3, shrooms=5,
              keep=((B_POS[0], B_POS[1], 1.5), (TOWER[0], TOWER[1], 0.9), (1.2, -2.0, 0.8)))
for k in range(9):
    F.ico((kit.random.uniform(-70, 70), kit.random.uniform(75, 95), -6), kit.random.uniform(18, 30),
          ["7FA0B8", "8FAFC4", "6F8FA8"], 1, 0.25, squash=(1.3, 0.8, 1.0), var=0.08)
for x, z in ((-34, 21), (26, 25), (-6, 30), (40, 19)):
    filmi.cloud(F, (x, kit.random.uniform(55, 70), z), kit.random.uniform(1.0, 1.5))
F.flush("tea_hill")

kit.area("hero_key", (-4, -5, 5), (-2.0, 1.5, 1.4), 650, "FFF0DC", 3)
kit.area("seller_key", (5, -4, 4.5), (3.7, 5.0, 1.5), 450, "FFE6C8", 3)
kit.area("rim", (4, 8, 5), (-1, 1.5, 1.5), 500, "FFD9A8", 3)

# ------------------------------------------------------------------ the chai cups: a tower (1 cup = 1 chai)
def cup_mesh(name, clay):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=7, radius1=0.15, radius2=0.24, depth=0.30)
    bm.normal_update()
    for f in bm.faces:
        f.material_index = 1 if f.normal.z > 0.9 else 0
        f.smooth = False
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    me.materials.append(kit.mat(clay, 0.85)); me.materials.append(kit.mat("E3A046", 0.4, emit=0.25, sample=False))
    return me


cup_meshes = [cup_mesh("cupA", "B5502F"), cup_mesh("cupB", "C9683A")]
cups = []
for i in range(20):
    o = bpy.data.objects.new(f"cup{i}", cup_meshes[i % 2]); bpy.context.scene.collection.objects.link(o)
    o.rotation_euler.z = i * 0.7
    cups.append(o)
CUP_Z = lambda i: 0.12 + 0.15 + i * 0.14
a0, a1 = T(3.5), T(5.9)
r0, r1 = T(9.0), T(10.7)
for i, c in enumerate(cups):
    a = a0 + round(i * (a1 - a0) / 19)
    zz = CUP_Z(i)
    for f, dz, sc in ((a, 2.2, 0.5), (a + 4, 0.0, 1.12), (a + 7, 0.0, 1.0)):
        kit.key(c, "location", f, (TOWER[0], TOWER[1], zz + dz))
        kit.key(c, "scale", f, (sc, sc, sc))
    if i >= 5:                                            # chai #6..#20 vanish top-first: only 5 are left
        r = r0 + round((19 - i) * (r1 - r0) / 14)
        kit.key(c, "scale", r, (1, 1, 1)); kit.key(c, "scale", r + 4, (0.01, 0.01, 0.01))
        kit.show_between(c, a, r + 5)
    else:
        kit.show_between(c, a)

# ------------------------------------------------------------------ CHARACTERS
b = Buddy(loc=(B_POS[0], B_POS[1], 0), hat="beanie", coin=True, seed=2, rz=0.12)
filmi.facet_buddy(b)
s = Buddy(loc=(S_POS[0], S_POS[1], 0), metal="silver", seed=5, rz=-0.3)
filmi.facet_buddy(s)

# buddy from 2006
b.pose(1, T(3.1), bob=1, wave=0.7)
b.pose(T(3.1), T(5.0), bob=1, point=1)
b.pose(T(5.0), T(6.3), bob=1, cheer=0.8)
b.pose(T(6.3), T(10.8), bob=0.5, lean=-0.5)
b.pose(T(10.8), T(12.0), bob=0.4, cheer=0.5)
b.pose(T(12.0), T(15.25), bob=0.4, lean=0.4)
b.pose(T(15.25), T(18.9), bob=1)
b.pose(T(18.9), T(19.6), bob=1, wave=1)
b.pose(T(19.6), T(21.5), walk=1)
b.pose(T(21.5), FRAMES, bob=1)
b.hop(T(10.85), 0.4)                                   # before walk_to: both read the start position
b.walk_to(T(19.6), T(21.5), (-1.9, 3.2))
for f, m in ((1, "happy"), (T(3.1), "determined"), (T(5.0), "grin"), (T(6.3), "worried"), (T(9.2), "sad"),
             (T(10.85), "shocked"), (T(12.0), "sad"), (T(13.7), "worried"), (T(15.25), "determined"),
             (T(17.8), "grin"), (T(19.0), "wink"), (T(20.0), "happy")):
    b.mood(m, f)
b.finish(FRAMES)
vf = T(21.5)                                            # he steps into the pod and vanishes
for f, k in ((vf, 1.0), (vf + 3, 1.15), (vf + 9, 0.001)):
    kit.key(b.g, "scale", f, (k, k, k))
kit.shockwave((-1.9, 3.2, 0.05), vf + 2, r=2.2)
kit.shockwave((POD[0], POD[1], 0.1), vf + 4, r=3.6)

# the chai seller (silver buddy)
s.pose(1, T(6.3), bob=1)
s.pose(T(6.3), T(10.8), bob=0.7, point=0.6)
s.pose(T(10.8), T(12.0), bob=1)
s.pose(T(12.0), T(15.25), bob=0.7, point=0.5)
s.pose(T(15.25), T(21.0), bob=1, wave=0.2)
s.pose(T(21.0), FRAMES, bob=1, wave=1)
for f, m in ((1, "happy"), (T(6.3), "smug"), (T(10.85), "grin"), (T(12.0), "happy"), (T(15.25), "smug"),
             (T(17.8), "wink"), (T(21.0), "grin")):
    s.mood(m, f)
s.finish(FRAMES)

# landing flash on the pod at the very start
kit.shockwave((POD[0], POD[1], 0.1), 1, r=3.4)

# ------------------------------------------------------------------ CAMERA (one camera, no cuts)
rig = kit.camera(pos=(0.4, -6.5, 1.5), look=(0.2, 13.5, 5.8), focus=(-0.3, 1.5, 1.4), lens=24, fstop=5.6)
kit.move(rig, "push_in", 1, 16, 0.04)
kit.move(rig, "drift", 16, 160, 0.3)
kit.move(rig, "push_in", 160, 290, 0.07)
kit.punch(rig, T(10.85), 1.2)
kit.move(rig, "drift", 345, 500, -0.45)
kit.move(rig, "pull_back", 500, FRAMES, 0.05)

# ------------------------------------------------------------------ TEXT (every string is in meta.json)
ov = Overlay(S)
ov.text("He brought", "line", 1, T(3.0), y=0.13)
ov.text("₹100", "line", 5, T(3.0), y=0.21, hi="₹100", pop="slam")
ov.text("from 2006", "line", 9, T(3.0), y=0.29, hi="2006", pop="slam")

ov.text("Back then:", "label", T(3.1), T(5.0), y=0.15)
ov.text("₹5 a chai", "line", T(3.3), T(5.0), y=0.21, hi="₹5", pop="slam")
ov.text("Example prices, not exact.", "small", T(3.1), T(12.0), y=0.33)

ov.text("₹100 =", "line", T(5.0), T(13.7), y=0.15)
ov.text("20 chais", "hero", T(5.1), T(8.95), y=0.25, hi="20", pop="slam")
ov.text("Today:", "label", T(6.3), T(12.0), y=0.375)
ov.text("₹20 a chai", "line", T(6.5), T(12.0), y=0.435, hi="₹20", pop="slam")
ov.text("5 chais", "hero", T(10.85), T(13.7), y=0.25, hi="5", pop="slam")

ov.text("His money", "line", T(12.0), T(15.25), y=0.37)
ov.text("didn't shrink.", "line", T(12.25), T(15.25), y=0.45, hi="shrink", pop="slam")
ov.text("Prices climbed", "line", T(13.7), T(15.25), y=0.15, hi="climbed", pop="slam")

ov.text("Money that", "line", T(15.25), T(17.8), y=0.13)
ov.text("sits still", "line", T(15.6), T(17.8), y=0.21, hi="still", pop="slam")
ov.text("buys less", "line", T(16.2), T(17.8), y=0.29)
ov.text("each year.", "line", T(16.7), T(17.8), y=0.37, hi="year", pop="slam")

ov.text("Give savings", "line", T(17.8), T(20.0), y=0.15)
ov.text("a goal.", "line", T(18.0), T(20.0), y=0.23, hi="goal", pop="slam")

ov.text("What did ₹5", "line", T(19.0), T(21.0), y=0.35, hi="₹5")
ov.text("buy you", "line", T(19.3), T(21.0), y=0.43)
ov.text("as a kid?", "line", T(20.0), T(21.0), y=0.51, hi="kid", pop="slam")

ov.text("Follow RXT", "line", T(21.0), None, y=0.15, hi="RXT", pop="slam")
ov.text("for better", "line", T(21.3), None, y=0.23)
ov.text("financial health", "line", T(21.55), None, y=0.31)

render.run(S, ov, render.cli())
