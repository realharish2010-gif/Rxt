"""RXT Reel: hot take 'Only lend what you'd gift' in Retro 90s TV.
A 90s TV debate-duel studio: Buddy and a silver friend on glowing risers either side of a caged
coin jar (one coin = one month of ₹500 saved), a wall of lit colour panels, a green AGREE lamp and
a red DISAGREE lamp (shapes only, no writing).

python reels_blender.py stills posts/<run>
python reels_blender.py run posts/<run> -- --check 1,100,330,560 --out test
"""
import os, sys, math, random
SKILL = os.environ.get("STYLE_SKILL", os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, SKILL)
import numpy as np
import bpy
from mathutils import Vector
import kit, retro, render, real
from buddy import Buddy
from typography import Overlay, inr

B = real.B
FPS = 30
FRAMES = 720            # round(24.0 * 30)


def F(t):
    """Frame (1-based) at time t seconds."""
    return int(round(t * FPS)) + 1


# ---- the money maths, computed here and checked against the words on screen ----
SAVE_PER_MONTH = 500
MONTHS_IN_JAR = 10
JAR = SAVE_PER_MONTH * MONTHS_IN_JAR            # the friend asks for the whole jar
LEND = SAVE_PER_MONTH                            # the gift-sized loan
MONTHS_LOST_BIG = JAR // SAVE_PER_MONTH
MONTHS_LOST_SMALL = LEND // SAVE_PER_MONTH
assert (inr(SAVE_PER_MONTH), inr(JAR), inr(LEND)) == ("₹500", "₹5,000", "₹500")
assert (MONTHS_IN_JAR, MONTHS_LOST_BIG, MONTHS_LOST_SMALL) == (10, 10, 1)

kit.reset(seed=63)
S = render.setup(frames=FRAMES, samples=12)     # 12 samples keeps a frame near 31 s on 4 cores
retro.look()
S.cycles.max_bounces = 4; S.cycles.diffuse_bounces = 2; S.cycles.glossy_bounces = 2   # speed: the set is mostly emissive

# a short tracking glitch when the story rewinds, on top of the style's own VHS pass
_finish = render.FINISH
GLITCH = F(13.4)


def _finish_glitch(a, f):
    out = _finish(a, f)
    if GLITCH <= f <= GLITCH + 7:
        h = out.shape[0]
        rng = np.random.default_rng(f)
        for _ in range(7):
            y0 = int(rng.integers(0, h - 80)); hh = int(rng.integers(8, 70))
            out[y0:y0 + hh, :, :3] = np.roll(out[y0:y0 + hh, :, :3], int(rng.integers(-60, 60)), axis=1)
    return out


render.FINISH = _finish_glitch

SH = retro.SHOW
BX, FX = -2.3, 2.3          # Buddy's and the friend's spots
PY = 0.0                      # the stage line
JX, JY, JZ = 0.0, 0.5, 1.0    # the jar pedestal top


def blink(o, spans):
    """Visible only inside the (start, end) frame spans."""
    for c in o.children:
        blink(c, spans)
    marks = [(1, True)]
    for a, b in spans:
        marks += [(a, False), (b, True)]
    marks.sort(key=lambda m: m[0])
    for f, hidden in marks:
        for p in ("hide_render", "hide_viewport"):
            setattr(o, p, hidden); o.keyframe_insert(p, frame=f)


# ------------------------------------------------------------------ SET
kit.night_sky(top="0A0A2A", mid="140E3A", horizon="22145A", strength=0.5, light=1.0)
random.seed(63)

# glossy stage floor with a neon grid
kit.plane((0, 8, 0), (70, 40), kit.mat(SH["floor"], 0.32))
for i in range(-12, 13):
    B.box((i * 2.0, 8, 0.004), (0.04, 40, 0.004), kit.glow(SH["violet"], 2.5))
for j in range(-4, 14):
    B.box((0, j * 2.0, 0.004), (70, 0.04, 0.004), kit.glow(SH["violet"], 2.5))

# the wall of lit colour panels (shapes only, no writing)
kit.plane((0, 15.6, 10), (70, 40), kit.mat("07050F", 0.8), rot=(math.pi / 2, 0, 0))
def panel_mat(col, k):
    """A dark panel body that only glows in its own colour (so lights don't wash it out to pastel)."""
    name = f"panel_{col}_{k}"
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m = bpy.data.materials.new(name); m.use_nodes = True
    bs = m.node_tree.nodes["Principled BSDF"]
    bs.inputs["Base Color"].default_value = kit.rgb("06050C"); bs.inputs["Roughness"].default_value = 0.7
    bs.inputs["Emission Color"].default_value = kit.rgb(SH[col]); bs.inputs["Emission Strength"].default_value = k
    kit.no_light_sampling(m)
    return m


pan = {c: panel_mat(c, 0.75) for c in ("blue", "hot", "cyan", "violet")}
pan_dim = {c: panel_mat(c, 0.1) for c in ("blue", "hot", "cyan", "violet")}
cols = ["blue", "hot", "cyan", "violet"]
for ix in range(-9, 10):
    for iz in range(0, 11):
        c = cols[(ix * 3 + iz * 5 + (ix * iz) % 3) % 4]
        lit = random.random() < 0.4
        B.box((ix * 1.55, 15.2, 0.9 + iz * 1.55), (1.4, 0.2, 1.4), (pan if lit else pan_dim)[c])
B.flush("wall")

# back arch of bulbs and neon rings behind the duel
for k, col in enumerate(["hot", "cyan", "lime"]):
    bpy.ops.mesh.primitive_torus_add(major_radius=6.0 + k * 1.1, minor_radius=0.13, major_segments=64, minor_segments=6,
                                     location=(0, 12.6, 6.4), rotation=(math.pi / 2, 0, 0))
    kit._finish(bpy.context.object, kit.glow(SH[col], 5))
bulb = kit.glow("FFF2C2", 14)
chase = [[], []]
for k in range(30):
    a = math.pi * k / 29
    o = kit.ball((math.cos(a) * 7.8, 12.4, 6.4 + math.sin(a) * 7.0), 0.17, bulb, 8)
    chase[k % 2].append(o)
for g, grp in enumerate(chase):             # the bulbs chase for the first half second, then burn steady
    for o in grp:
        blink(o, [(1 + 4 * g + 8 * n, 5 + 4 * g + 8 * n) for n in range(0, 2)] + [(20, 721)])

# round stage + two glowing duel risers
kit.cyl((0, 2.0, 0.12), 8.0, 0.24, kit.mat("1A1626", 0.4, coat=0.15), 64)
bpy.ops.mesh.primitive_torus_add(major_radius=8.0, minor_radius=0.08, major_segments=96, minor_segments=6, location=(0, 2.0, 0.26))
kit._finish(bpy.context.object, kit.glow(SH["cyan"], 5))
for x, col in ((BX, "blue"), (FX, "hot")):
    kit.cyl((x, PY, 0.26), 1.55, 0.3, kit.mat(SH[col], 0.25, coat=0.6), 48)
    bpy.ops.mesh.primitive_torus_add(major_radius=1.55, minor_radius=0.06, major_segments=64, minor_segments=6, location=(x, PY, 0.42))
    kit._finish(bpy.context.object, kit.mat(SH["gold"], 0.25, 1.0))
    for k in range(20):
        a = math.tau * k / 20
        B.ball((x + math.cos(a) * 1.55, PY + math.sin(a) * 1.55, 0.28), 0.07, bulb, 1)

# the jar pedestal in the middle, with a lime neon ring and a neon cage round the coins
kit.cyl((JX, JY, 0.55), 0.95, 0.9, kit.mat(SH["purple"], 0.3, coat=0.6), 40)
bpy.ops.mesh.primitive_torus_add(major_radius=0.95, minor_radius=0.05, major_segments=48, minor_segments=6, location=(JX, JY, 1.0))
kit._finish(bpy.context.object, kit.glow(SH["lime"], 6))
cage = kit.glow("9CF4FF", 4)
for k in range(10):
    a = math.tau * k / 10
    B.cyl((JX + math.cos(a) * 0.78, JY + math.sin(a) * 0.78, 1.9), 0.025, 1.8, cage, 6)
for z in (1.04, 2.8):
    bpy.ops.mesh.primitive_torus_add(major_radius=0.78, minor_radius=0.04, major_segments=40, minor_segments=6, location=(JX, JY, z))
    kit._finish(bpy.context.object, cage)

# the two vote lamps either side of the stage: a dim disc always, a bright disc that flashes
LAMP = {}
for name, x, col in (("agree", -5.3, "lime"), ("disagree", 5.3, "hot")):
    colr = "22E05A" if name == "agree" else "FF2A2A"
    kit.cyl((x, 7.0, 6.3), 1.35, 0.3, kit.mat("FFC43D", 0.3, 1.0), 40, rot=(math.pi / 2, 0, 0))
    dead = "0F3A1C" if name == "agree" else "4A1010"      # the lamp when it is off: a deep, dark lens
    kit.cyl((x, 6.82, 6.3), 1.15, 0.1, kit.mat(dead, 0.4, emit=0.1, sample=False), 40, rot=(math.pi / 2, 0, 0))
    LAMP[name] = kit.cyl((x, 6.72, 6.3), 1.1, 0.1, kit.glow(colr, 3.2), 40, rot=(math.pi / 2, 0, 0))
    for k in range(14):
        a = math.tau * k / 14
        B.ball((x + math.cos(a) * 1.5, 6.8, 6.3 + math.sin(a) * 1.5), 0.08, bulb, 1)
B.flush("setdress")

# tiered audience at the edges (dark silhouettes), built in one batch
seat = kit.mat("3A1450", 0.6)
tier = kit.mat("15121E", 0.6)
head = kit.mat("0C0A10", 0.7)
cloth = [kit.mat(c, 0.8) for c in ("1A1620", "221A2A", "141A24")]
for side in (-1, 1):
    for row in range(3):
        x = side * (7.6 + row * 1.2); z = row * 0.55
        B.box((x, 4.5, z - 0.15), (1.2, 12, 0.4), tier)
        for k in range(14):
            y = -1.0 + k * 0.85
            B.box((x, y, z + 0.22), (0.55, 0.6, 0.5), seat, bev=0.05)
            if random.random() < 0.8:
                B.ball((x + side * 0.05, y, z + 1.05), 0.17, head, 2, (1, 1, 1.2))
                B.box((x + side * 0.05, y, z + 0.7), (0.28, 0.42, 0.45), random.choice(cloth))
B.flush("audience")

retro.studio(audience=False, camera=False)          # truss, lamps, tape marks, cables, two real spot pools
retro.lights(hero=(0.0, 0.6, 1.9), power=1.3)
kit.area("bkey", (BX - 3.0, -6.0, 5.5), (BX, PY, 1.8), 1300, "FFF0DC", 3)
kit.area("fkey", (FX + 3.0, -6.0, 5.5), (FX, PY, 1.8), 1300, "FFE8F4", 3)
kit.area("jarspot", (0.0, -4.0, 6.5), (JX, JY, 1.8), 1000, "FFFFFF", 2)

# ------------------------------------------------------------------ COINS (one coin = one month of ₹500)
R = 0.55
H = R * 0.22


def rest(i):
    return (JX, JY, JZ + H / 2 + i * H * 1.02)


POCKET = Vector((FX - 0.35, PY - 0.7, 1.7))


def arc(c, f0, f1, p0, p1, lift, s0=1.0, s1=1.0):
    """Keyframe a coin along a parabola from p0 to p1 between frames f0..f1 (every 2 frames)."""
    p0, p1 = Vector(p0), Vector(p1)
    n = max(2, (f1 - f0) // 2)
    for k in range(n + 1):
        u = k / n; ue = kit.ease(u)
        pos = p0.lerp(p1, ue) + Vector((0, 0, lift * 4 * ue * (1 - ue)))
        f = round(f0 + (f1 - f0) * u)
        kit.key(c, "location", f, pos)
        kit.key(c, "rotation_euler", f, (0, 0, 0))
        k2 = s0 + (s1 - s0) * ue
        kit.key(c, "scale", f, (k2, k2, k2))


set1, set2 = [], []
for i in range(MONTHS_IN_JAR):
    # first set: drops into the jar one month at a time, then the friend takes the lot
    c = kit.coin(rest(i), R)
    land = F(4.7 + i * 0.19)
    fly = F(8.95 + i * 0.07)
    arrive = fly + 13
    kit.show_between(c, land - 10, arrive)
    for df, dz in ((10, 6.0), (7, 3.5), (4, 1.6), (2, 0.4), (0, 0.0)):
        p = rest(i); kit.key(c, "location", land - df, (p[0], p[1], p[2] + dz))
    kit.key(c, "location", fly, rest(i))
    arc(c, fly, arrive, rest(i), POCKET, 1.2, 1.0, 0.25)
    set1.append(c)
for i in range(MONTHS_IN_JAR):
    # second set (after the rewind): the coins fly back home; then only the top coin goes to the friend
    c = kit.coin(rest(i), R)
    back = F(13.45 + i * 0.05)
    home = back + 12
    last = i == MONTHS_IN_JAR - 1
    go = F(15.0)
    kit.show_between(c, back, (go + 13) if last else None)
    arc(c, back, home, POCKET, rest(i), 1.0, 0.25, 1.0)
    if last:
        kit.key(c, "location", go, rest(i))
        arc(c, go, go + 13, rest(i), POCKET, 1.4, 1.0, 0.25)
    set2.append(c)

# ------------------------------------------------------------------ CHARACTERS
b = Buddy(loc=(BX, PY, 0.41), hat="beanie", rz=0.3, seed=2)
fr = Buddy(loc=(FX, PY, 0.41), metal="silver", scale=0.92, rz=-0.3, seed=5)

# Buddy: confident, braced for the crowd, proud of the jar, worried, sad, then smug and happy
b.mood("smug", 1)
b.mood("determined", F(2.15))
b.mood("happy", F(4.2))
b.mood("worried", F(7.3))
b.mood("sad", F(10.0))
b.mood("determined", F(13.65))
b.mood("grin", F(16.0))
b.mood("smug", F(17.5))
b.mood("wink", F(20.0))
for f0, f1, kw in ((1, F(2.15) - 1, dict(bob=1.0)), (F(2.15), F(4.2) - 1, dict(bob=0.8, lean=0.2)),
                   (F(4.2), F(7.3) - 1, dict(bob=1.2, point=0.5)), (F(7.3), F(10.0) - 1, dict(bob=0.5, lean=-0.3)),
                   (F(10.0), F(13.65) - 1, dict(bob=0.2, lean=-0.4)), (F(13.65), F(17.5) - 1, dict(bob=1.0, hold=0.4)),
                   (F(17.5), F(20.0) - 1, dict(cheer=0.8)), (F(20.0), FRAMES, dict(bob=1.0, wave=0.6))):
    b.pose(f0, f1, **kw)

# the friend: a hand on the hip when objecting, hopeful when asking, sheepish, then relieved
fr.mood("smug", 1)
fr.mood("determined", F(2.1))
fr.mood("happy", F(4.2))
fr.mood("wink", F(7.3))
fr.mood("smug", F(9.9))
fr.mood("worried", F(11.0))
fr.mood("happy", F(13.65))
fr.mood("grin", F(15.8))
fr.mood("happy", F(17.5))
fr.mood("grin", F(20.0))
for f0, f1, kw in ((1, F(2.1) - 1, dict(bob=1.0)), (F(2.1), F(4.2) - 1, dict(bob=1.2, point=1.0)),
                   (F(4.2), F(7.3) - 1, dict(bob=0.8)), (F(7.3), F(9.9) - 1, dict(bob=1.0, point=0.8, lean=-0.2)),
                   (F(9.9), F(13.65) - 1, dict(bob=0.5, lean=0.2)), (F(13.65), F(17.5) - 1, dict(bob=1.0, wave=0.4)),
                   (F(17.5), F(20.0) - 1, dict(cheer=0.6)), (F(20.0), FRAMES, dict(bob=1.0, wave=0.5))):
    fr.pose(f0, f1, **kw)
b.finish(FRAMES)
fr.finish(FRAMES)

# vote lamps: red boos during the objection, green flashes on the payoff, both blink on the question
boo = [(F(2.15) + 12 * n, F(2.15) + 12 * n + 7) for n in range(5)]
yay = [(F(17.1) + 10 * n, F(17.1) + 10 * n + 6) for n in range(4)]
q_red = [(F(20.0) + 30 * n + 15, F(20.0) + 30 * n + 30) for n in range(8)]
q_grn = [(F(20.0) + 30 * n, F(20.0) + 30 * n + 15) for n in range(8)]
blink(LAMP["disagree"], boo + q_red)
blink(LAMP["agree"], yay + q_grn)

# ------------------------------------------------------------------ CAMERA
rig = kit.camera(pos=(0.0, -10.6, 2.3), look=(0.0, 2.0, 3.9), focus=(0.0, 0.0, 1.8), lens=24, fstop=2.2)
cam, tgt, _ = rig
land = kit.intro(rig, (BX, PY, 1.8), 1, 12)             # crash-zoom on the duel; ends on frame 23
S.frame_set(1)
cam0, tgt0 = cam.location.copy(), tgt.location.copy()   # the frame-1 pose, for the loop ending
kit.move(rig, "drift", 30, F(2.1), 0.3)
kit.move(rig, "push_in", F(2.1) + 6, F(4.15), 0.05)
kit.move(rig, "push_in", F(4.3), F(7.1), 0.06)
kit.move(rig, "drift", F(7.3), F(8.9), 0.3)
kit.punch(rig, F(9.6), 1.2)                             # the friend takes the whole jar
kit.move(rig, "pull_back", F(9.9), F(12.6), 0.1)
kit.punch(rig, F(13.65), 1.3)                           # the rewind lands
kit.move(rig, "push_in", F(14.0), F(16.8), 0.07)
kit.move(rig, "rise", F(17.1), F(19.7), 0.15)
for o, p in ((cam, cam0), (tgt, tgt0)):                 # loop: back to the frame-1 pose for the last 3.5 s
    S.frame_set(F(20.3))
    kit.key(o, "location", F(20.3), o.location.copy())
    kit.key(o, "location", FRAMES, p)

kit.shockwave((JX, JY, 0.45), F(4.2), r=2.6)
kit.shockwave((FX, PY, 0.45), F(9.7), r=2.4)
kit.shockwave((JX, JY, 0.45), F(13.65), r=2.6)
kit.confetti((JX, JY + 1.0, 5.0), F(17.4), n=90, spread=2.6)

# ------------------------------------------------------------------ TEXT (word for word from meta.json)
ov = Overlay(S)
# hook, from frame 1
ov.text("Only lend", "line", 1, F(2.1), y=0.145, pop=False)
ov.text("what you'd", "line", 5, F(2.1), y=0.23, pop="slam")
ov.text("gift.", "line", 9, F(2.1), y=0.315, hi="gift.", pop="slam")

# the objection
ov.text("But friends", "line", F(2.1), F(4.15), y=0.145, pop="slam")
ov.text("help friends!", "line", F(2.2), F(4.15), y=0.23, hi="friends!", pop="slam")

# the jar
ov.text("Buddy's jar:", "label", F(4.2), F(7.15), y=0.15)
ov.text("₹500", "hero", F(4.5), F(7.15), y=0.27, color="gold", pop="slam")
ov.text("a month. 10 months in.", "small", F(5.1), F(7.15), y=0.37, plate=True)

# the ask: the whole jar
ov.text("His friend asks", "label", F(7.2), F(10.9), y=0.15)
ov.text("₹5,000", "hero", F(7.55), F(10.9), y=0.27, color="gold", pop="slam")
ov.text("phone repair, back Friday", "small", F(8.2), F(10.9), y=0.37, plate=True)

# what it costs if Friday never comes
ov.text("Never paid back?", "label", F(10.95), F(13.6), y=0.15, pop="slam")
ov.text("10 months", "hero", F(11.3), F(13.6), y=0.27, color="gold", pop="slam")
ov.text("of saving, gone.", "small", F(11.9), F(13.6), y=0.37, plate=True)

# rewind: the gift-sized loan
ov.text("Rewind: lend", "label", F(13.65), F(16.85), y=0.15, pop="slam")
ov.text("₹500", "hero", F(13.95), F(16.85), y=0.27, color="gold", pop="slam")
ov.text("an amount you'd gift", "small", F(14.6), F(16.85), y=0.37, plate=True)

# the payoff
ov.text("Worst case", "label", F(16.9), F(20.0), y=0.15, pop="slam")
ov.text("1 month", "hero", F(17.25), F(20.0), y=0.27, color="gold", pop="slam")
ov.text("lost. Friend still helped.", "small", F(17.9), F(20.0), y=0.37, plate=True)

# the question, then the call to action
ov.text("Agree or", "line", F(20.0), None, y=0.145, pop="slam")
ov.text("disagree?", "line", F(20.1), None, y=0.23, hi="disagree?", pop="slam")
ov.text("Follow RXT for better", "label", F(21.3), None, y=0.345, hi="RXT", pop="slam")
ov.text("financial health", "label", F(21.4), None, y=0.41, pop="slam")

render.run(S, ov, render.cli())
