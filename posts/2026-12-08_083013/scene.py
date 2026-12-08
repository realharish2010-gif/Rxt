"""RXT Reel: 'Roast my spending' in Retro 90s TV. A late-night TV roast show:
Buddy on the hot-seat riser, a silver host at a lectern, an evidence pedestal for each roasted thing.

python reels_blender.py stills posts/<run>
python reels_blender.py run posts/<run> -- --check 1,100,340,720 --out test
"""
import os, sys, math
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
COFFEE = 4 * 400
GYM = 1500
APPS = 3 * 200
TOTAL = COFFEE + GYM + APPS
CUT = GYM + 2 * 200
YEAR = CUT * 12
assert (inr(COFFEE), inr(GYM), inr(APPS), inr(TOTAL), inr(CUT), inr(YEAR)) == \
    ("₹1,600", "₹1,500", "₹600", "₹3,700", "₹1,900", "₹22,800")

kit.reset(seed=41)
S = render.setup(frames=FRAMES)
retro.look()

# a short tracking glitch on the total (the twist), on top of the style's own VHS pass
_finish = render.FINISH


def _finish_glitch(a, f):
    out = _finish(a, f)
    if F(11.15) <= f <= F(11.15) + 5:
        h = out.shape[0]
        rng = np.random.default_rng(f)
        for _ in range(6):
            y0 = int(rng.integers(0, h - 80)); hh = int(rng.integers(8, 60))
            out[y0:y0 + hh, :, :3] = np.roll(out[y0:y0 + hh, :, :3], int(rng.integers(-50, 50)), axis=1)
    return out


render.FINISH = _finish_glitch

BX, BY = -0.6, -0.3           # Buddy's spot on the hot-seat riser
HX, HY = 1.95, 0.5            # the host's spot (on a small riser)
PX, PY = -1.95, -1.3          # the evidence pedestal

# ------------------------------------------------------------------ SET
kit.night_sky(top="140A2E", mid="2A0F4A", horizon="3A1450", strength=0.5, light=1.0)
SH = retro.SHOW
floor = kit.mat("0C0A16", 0.12)
kit.plane((0, 8, 0), (60, 40), floor)
for i in range(-10, 11):                                        # a neon grid on the stage floor
    B.box((i * 2.0, 8, 0.004), (0.04, 40, 0.004), kit.glow(SH["violet"], 2.5))
for j in range(-4, 14):
    B.box((0, j * 2.0, 0.004), (60, 0.04, 0.004), kit.glow(SH["violet"], 2.5))

# magenta curtain wall with a bulb arch and a gold valance
wall = kit.mat("1E0A33", 0.7)
kit.plane((0, 16, 10), (60, 30), wall, rot=(math.pi / 2, 0, 0))
c1, c2 = kit.mat("9A1648", 0.6), kit.mat("6A0E34", 0.6)
for k in range(44):
    x = -10.5 + k * 0.5
    B.box((x, 13.2 + (0.25 if k % 2 else 0), 7.5), (0.52, 0.35, 15.5), c1 if k % 2 else c2)
B.box((0, 12.7, 14.6), (22, 0.8, 1.0), kit.mat("E39A12", 0.3, 1.0))
bulb = kit.glow("FFF2C2", 14)
for k in range(37):                                             # half-ring of bulbs behind the hero
    a = math.pi * k / 36
    B.ball((BX + math.cos(a) * 5.6, 12.4, 3.2 + math.sin(a) * 5.2), 0.17, bulb, 1)
for k in range(20):                                             # a second, inner ring of chasing colours
    a = math.pi * k / 19
    B.ball((BX + math.cos(a) * 4.0, 12.5, 3.2 + math.sin(a) * 3.6), 0.11,
           kit.glow(["FF2E88", "21E6FF", "B6FF2E", "FFC43D"][k % 4], 10), 1)
B.flush("curtain")

# round stage and the hot-seat riser (red velvet, gold trim, bulbs)
kit.cyl((0, 2.5, 0.12), 7.5, 0.24, kit.mat("1A1626", 0.25, coat=0.5), 64)
bpy.ops.mesh.primitive_torus_add(major_radius=7.5, minor_radius=0.07, major_segments=96, minor_segments=6, location=(0, 2.5, 0.26))
kit._finish(bpy.context.object, kit.glow(SH["cyan"], 5))
kit.cyl((BX, BY, 0.2), 2.0, 0.4, kit.mat("B3122E", 0.5, coat=0.3), 48)
bpy.ops.mesh.primitive_torus_add(major_radius=2.0, minor_radius=0.07, major_segments=64, minor_segments=6, location=(BX, BY, 0.4))
kit._finish(bpy.context.object, kit.mat("FFC43D", 0.25, 1.0))
for k in range(26):
    a = math.tau * k / 26
    B.ball((BX + math.cos(a) * 2.0, BY + math.sin(a) * 2.0, 0.22), 0.07, bulb, 1)

# the giant velvet wing chair behind the hot seat
vel = kit.mat("4E0A1E", 0.55, coat=0.25)
vel2 = kit.mat("3A0818", 0.6)
gold = kit.mat("FFC43D", 0.3, 1.0)
kit.cube((BX, 3.4, 3.4), (4.0, 1.0, 6.8), vel, bev=0.35)                 # back
kit.cube((BX - 2.35, 2.9, 3.0), (0.9, 1.6, 6.0), vel2, bev=0.3, rz=0.25)  # wings
kit.cube((BX + 2.35, 2.9, 3.0), (0.9, 1.6, 6.0), vel2, bev=0.3, rz=-0.25)
kit.cube((BX, 1.9, 0.7), (3.6, 2.6, 1.4), vel, bev=0.3)                  # seat
for sd in (-1, 1):
    kit.cube((BX + sd * 2.0, 1.7, 1.5), (0.8, 2.8, 1.0), vel2, bev=0.25)  # arms
for ix in range(-2, 3):                                                   # tufting buttons
    for iz in range(5):
        B.ball((BX + ix * 0.62 + (0.31 if iz % 2 else 0), 2.86, 2.0 + iz * 0.85), 0.085, gold, 1)
B.flush("chair")

# the host's lectern with a mic, and the evidence pedestal
kit.cyl((HX, HY, 0.25), 1.25, 0.5, kit.mat("B3122E", 0.5, coat=0.3), 40)
kit.cube((HX, HY - 0.95, 0.75), (1.5, 0.7, 0.5), kit.mat("2A0F4A", 0.3, coat=0.6), bev=0.08)
kit.cube((HX, HY - 1.31, 0.75), (1.2, 0.04, 0.25), kit.glow(SH["hot"], 4))
B.cyl((HX - 0.4, HY - 0.95, 1.25), 0.025, 0.5, kit.mat("8E9299", 0.3, 1.0), 8)
B.ball((HX - 0.4, HY - 0.95, 1.55), 0.1, kit.mat("1A1A1E", 0.4), 2)
kit.cyl((PX, PY, 0.45), 0.85, 0.9, kit.mat("2A0F4A", 0.3, coat=0.6), 40)
bpy.ops.mesh.primitive_torus_add(major_radius=0.85, minor_radius=0.05, major_segments=40, minor_segments=6, location=(PX, PY, 0.9))
kit._finish(bpy.context.object, kit.glow(SH["lime"], 6))
B.flush("props")

retro.studio(audience=False, camera=False)          # truss, lamps, tape marks, cables, two real spot pools
retro.lights(hero=(0.0, 0.3, 1.8), power=1.3)
kit.area("pedspot", (PX - 1.0, -5.0, 5.0), (PX, PY, 1.6), 900, "FFE9C2", 2)
kit.area("hostspot", (HX + 1.5, -5.0, 5.0), (HX, HY, 1.8), 1100, "FFFFFF", 2)

# ------------------------------------------------------------------ PROPS (one thing roasted per beat)
def finish_prop(parts, loc, rz=0.0):
    root = kit.group(parts, loc, rz, "prop")
    return root


def pop_in(root, start, end, tilt=0.0):
    """Hidden outside start..end, pops in with a bounce, sways a little."""
    kit.show_between(root, start, end)
    base = Vector(root.location)
    for f, k in ((start - 1, 0.01), (start + 4, 1.25), (start + 8, 0.92), (start + 12, 1.0)):
        kit.key(root, "scale", f, (k, k, k))
    z0 = root.rotation_euler.z
    for i, f in enumerate(range(start + 12, end, 12)):
        kit.key(root, "rotation_euler", f, (0, 0, z0 + math.sin(i * 1.3) * 0.15))
    return root


def coffee_cup(loc):
    white, sleeve, lid = kit.mat("F4EEE2", 0.5), kit.mat("8A5A3C", 0.7), kit.mat("1A1A1E", 0.4)
    B.cyl((0, 0, 0.62), 0.4, 1.24, white, 24, r2=0.52)
    B.cyl((0, 0, 0.55), 0.45, 0.46, sleeve, 24, r2=0.485)
    B.cyl((0, 0, 1.3), 0.58, 0.1, lid, 24)
    B.cyl((0, 0, 1.4), 0.5, 0.12, lid, 24, r2=0.34)
    B.cyl((0, 0, 1.5), 0.1, 0.08, lid, 12)
    return finish_prop(B.flush("cup"), loc)


def dumbbell(loc):
    metal, plate = kit.mat("9AA0AA", 0.3, 1.0), kit.mat("2B2D33", 0.45, 0.4)
    B.cyl((0, 0, 0.75), 0.09, 1.7, metal, 12, rot=(0, math.pi / 2, 0))
    for sd in (-1, 1):
        B.cyl((sd * 0.62, 0, 0.75), 0.52, 0.2, plate, 24, rot=(0, math.pi / 2, 0))
        B.cyl((sd * 0.45, 0, 0.75), 0.4, 0.14, plate, 24, rot=(0, math.pi / 2, 0))
    # a layer of dust on top of the plates: it never gets used
    for sd in (-1, 1):
        B.box((sd * 0.62, 0, 1.26), (0.2, 0.5, 0.03), kit.mat("CFC9BE", 0.9), rz=0.0)
    return finish_prop(B.flush("db"), loc, 0.3)


def streaming_apps(loc):
    for x, z, rz, col in ((0.1, 0.5, 0.12, "hot"), (-0.1, 1.2, -0.1, "cyan"), (0.1, 1.9, 0.12, "lime")):   # a stack of 3 app tiles
        B.box((x, 0, z), (0.8, 0.1, 0.8), kit.mat(SH[col], 0.35, emit=0.12, sample=False), rot=(0, rz, 0))
        B.cyl((x, -0.08, z), 0.22, 0.04, kit.glow("FFFFFF", 4), 3, rot=(math.pi / 2, rz, 0))
    return finish_prop(B.flush("apps"), loc)


# one prop per roast; the coffee comes back when Buddy decides to keep it
pop_in(coffee_cup((PX, PY, 0.98)), F(2.0), F(5.1))
pop_in(dumbbell((PX, PY, 0.98)), F(5.15), F(8.3))
pop_in(streaming_apps((PX, PY, 0.98)), F(8.35), F(11.1))
pop_in(coffee_cup((PX, PY, 0.98)), F(13.25), F(16.9))

# ------------------------------------------------------------------ CHARACTERS
b = Buddy(loc=(BX, BY, 0.4), hat="beanie", shades=True, seed=2)
host = Buddy(loc=(HX, HY, 0.5), metal="silver", scale=0.85, rz=-0.5, seed=5)

# Buddy: broke, proud of the coffee, caught by the gym, shocked by the apps and the total, then a glow-up
b.mood("worried", 1)
b.mood("grin", F(2.0))
b.mood("worried", F(6.9))
b.mood("shocked", F(9.4))
b.mood("sad", F(12.1))
b.mood("determined", F(13.25))
b.mood("happy", F(15.4))
b.mood("grin", F(17.6))
b.mood("wink", F(19.8))
b.shades_on(F(17.6))
for f0, f1, kw in ((1, F(2.0) - 1, dict(bob=1.0)), (F(2.0), F(6.9) - 1, dict(bob=1.2)), (F(6.9), F(11.15) - 1, dict(bob=0.5, lean=-0.3)),
                   (F(11.15), F(13.25) - 1, dict(bob=0.3)), (F(13.25), F(17.6) - 1, dict(bob=1.4, wave=0.2)),
                   (F(17.6), F(19.8) - 1, dict(cheer=1.0)), (F(19.8), FRAMES, dict(bob=1.0, wave=0.7))):
    b.pose(f0, f1, **kw)

host.mood("smug", 1)
for t, m in ((2.0, "grin"), (3.2, "smug"), (5.15, "grin"), (7.0, "smug"), (8.35, "grin"), (11.15, "shocked"), (13.25, "smug"),
             (16.95, "happy"), (19.8, "grin")):
    host.mood(m, F(t))
for f0, f1, kw in ((1, F(2.0) - 1, dict(bob=1.0)), (F(2.0), F(11.15) - 1, dict(bob=0.8, point=1.0)),
                   (F(11.15), F(13.25) - 1, dict(bob=0.5, point=0.4)), (F(13.25), F(17.6) - 1, dict(bob=1.2, wave=0.3)),
                   (F(17.6), F(19.8) - 1, dict(cheer=0.8)), (F(19.8), FRAMES, dict(bob=1.0, wave=0.6))):
    host.pose(f0, f1, **kw)
b.finish(FRAMES)
host.finish(FRAMES)

# ------------------------------------------------------------------ CAMERA
rig = kit.camera(pos=(0.1, -9.5, 2.0), look=(0.0, 2.0, 3.4), focus=(BX, BY, 1.8), lens=28, fstop=2.2)
cam, tgt, _ = rig
cam_end, tgt_end = None, None
land = kit.intro(rig, (BX, BY, 1.5), 1, 12)             # crash-zoom on the host show; ends on frame 23
# frame-1 pose (for the loop ending)
S.frame_set(1)
cam0, tgt0 = cam.location.copy(), tgt.location.copy()
kit.move(rig, "drift", 40, F(2.0) + 10, 0.5)
kit.move(rig, "push_in", F(2.0) + 20, F(8.35), 0.14)
kit.move(rig, "pull_back", F(8.35) + 6, F(11.15) - 8, 0.06)
kit.punch(rig, F(11.15), 1.4)                           # the total lands
kit.move(rig, "push_in", F(11.15) + 14, F(13.25), 0.16)
kit.move(rig, "pull_back", F(13.25) + 4, F(16.95), 0.18)
kit.move(rig, "rise", F(16.95) + 4, F(19.8) - 6, 0.25)
# loop: back to the frame-1 pose for the last second
for o, p in ((cam, cam0), (tgt, tgt0)):
    S.frame_set(F(19.8) + 10)
    kit.key(o, "location", F(19.8) + 10, o.location.copy())
    kit.key(o, "location", FRAMES, p)

# confetti on the glow-up (once)
kit.confetti((BX, BY + 1.0, 4.5), F(17.6), n=90, spread=2.6)
kit.shockwave((BX, BY, 0.45), F(11.15), r=3.2)
kit.shockwave((BX, BY, 0.45), F(17.6), r=3.4)

# ------------------------------------------------------------------ TEXT (word for word from meta.json)
ov = Overlay(S)
# hook, from frame 1
ov.text("Why is he", "line", 1, F(2.0), y=0.145, pop=False)
ov.text("broke by", "line", 6, F(2.0), y=0.23, pop="slam")
ov.text("the 20th?", "line", 11, F(2.0), y=0.315, hi="20th", pop="slam")

# roast 1: the café coffee
ov.text("His café coffee", "label", F(2.0), F(5.1), y=0.15)
ov.text("4 coffees × ₹400 a month", "small", F(2.3), F(5.1), y=0.37, plate=True)
ov.text("₹1,600", "hero", F(2.75), F(5.1), y=0.27, color="gold", pop="slam")

# roast 2: the gym he never visits
ov.text("His gym membership", "label", F(5.15), F(8.3), y=0.15)
ov.text("₹1,500", "hero", F(5.55), F(8.3), y=0.27, color="gold", pop="slam")
ov.text("a month. Visits: 0", "small", F(6.8), F(8.3), y=0.37, pop="slam", plate=True)

# roast 3: three streaming apps
ov.text("His 3 streaming apps", "label", F(8.35), F(11.1), y=0.15)
ov.text("3 × ₹200 a month", "small", F(8.8), F(11.1), y=0.37, plate=True)
ov.text("₹600", "hero", F(9.6), F(11.1), y=0.27, color="gold", pop="slam")

# the total
ov.text("All three together", "label", F(11.15), F(13.2), y=0.15, pop="slam")
ov.text("₹3,700", "hero", F(11.3), F(13.2), y=0.27, color="gold", pop="slam")
ov.text("a month. There it went.", "small", F(12.0), F(13.2), y=0.37, plate=True)

# the glow-up
ov.text("Coffee stays.", "label", F(13.25), F(16.9), y=0.145)
ov.text("Gym + 2 apps go.", "label", F(14.0), F(16.9), y=0.205, pop="slam")
ov.text("₹1,900", "hero", F(15.4), F(16.9), y=0.30, color="gold", pop="slam")
ov.text("saved every salary day", "small", F(15.9), F(16.9), y=0.40, plate=True)

# a year later
ov.text("A year later", "label", F(16.95), F(19.75), y=0.15)
ov.text("₹22,800", "hero", F(17.6), F(19.75), y=0.27, color="gold", pop="slam")
ov.text("₹1,900 × 12 months, saved", "small", F(18.5), F(19.75), y=0.37, plate=True)

# the question, then the call to action
ov.text("What would", "line", F(19.8), F(21.7), y=0.145, pop="slam")
ov.text("you get", "line", F(19.95), F(21.7), y=0.225, pop="slam")
ov.text("roasted for?", "line", F(20.2), F(21.7), y=0.305, hi="roasted", pop="slam")
ov.text("Follow RXT", "line", F(21.7), None, y=0.145, hi="RXT", pop="slam")
ov.text("for better", "line", F(21.85), None, y=0.225, pop="slam")
ov.text("financial", "line", F(22.0), None, y=0.305, pop="slam")
ov.text("health", "line", F(22.15), None, y=0.385, pop="slam")

render.run(S, ov, render.cli())
