"""RXT Reel: 'Flatmate wanted: red flag or green?' in Retro 90s TV.
A 90s TV 'Flatmate Wanted' studio: checkerboard floor, a curtain of neon tubes, two host desks
(Buddy's blue, Silver's lime) and a pair of gold poles that carry a big rippling verdict flag.
No writing anywhere in the set; all words are the overlay text from meta.json.

python reels_blender.py stills posts/<run>
python reels_blender.py run posts/<run> -- --check 1,200,330,520 --out test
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
RENT = 18000
HALF = RENT // 2
LOAN = 200
CHAI = 20
CHAI_EACH = CHAI // 2
assert (inr(RENT), inr(HALF), inr(LOAN), inr(CHAI), inr(CHAI_EACH)) == ("₹18,000", "₹9,000", "₹200", "₹20", "₹10")
assert HALF * 2 == RENT and CHAI_EACH * 2 == CHAI

kit.reset(seed=91)
S = render.setup(frames=FRAMES, samples=12)     # 12 samples keeps a frame near 30 s on 4 cores
retro.look()
S.cycles.max_bounces = 4; S.cycles.diffuse_bounces = 2; S.cycles.glossy_bounces = 2   # speed: the set is mostly emissive

# a short tracking glitch when Silver's habit turns red, on top of the style's own VHS pass
_finish = render.FINISH
GLITCH = F(10.75)


def _finish_glitch(a, f):
    out = _finish(a, f)
    if GLITCH <= f <= GLITCH + 6:
        h = out.shape[0]
        rng = np.random.default_rng(f)
        for _ in range(6):
            y0 = int(rng.integers(0, h - 80)); hh = int(rng.integers(8, 60))
            out[y0:y0 + hh, :, :3] = np.roll(out[y0:y0 + hh, :, :3], int(rng.integers(-50, 50)), axis=1)
    return out


render.FINISH = _finish_glitch

SH = retro.SHOW
BX, FX = -1.85, 1.85        # Buddy's and Silver's spots
PY = 0.0
DESK_Y = -0.95              # desk centre line
GREEN, RED = "0FA146", "D01A28"


def blink(o, spans):
    """Visible only outside the (start, end) frame spans."""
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
random.seed(91)

# glossy teal-and-plum checkerboard floor
kit.plane((0, 8, -0.02), (70, 50), kit.mat("07050F", 0.5))
tile_a, tile_b = kit.mat("0F6670", 0.22, coat=0.3), kit.mat("4A1665", 0.22, coat=0.3)
for ix in range(-8, 8):
    for iy in range(-4, 8):
        B.box((ix * 2.0 + 1.0, iy * 2.0 + 1.0, -0.005), (1.97, 1.97, 0.02), tile_a if (ix + iy) % 2 == 0 else tile_b)
B.flush("floor")

# a curtain of vertical neon tubes behind the stage (shapes only, no writing)
kit.plane((0, 15.8, 10), (70, 40), kit.mat("07050F", 0.8), rot=(math.pi / 2, 0, 0))
tube_cols = ["hot", "violet", "blue", "cyan", "lime", "gold"]
for k in range(-17, 18):
    top = random.uniform(9.5, 15.5)
    col = SH[tube_cols[(k + 17) // 3 % len(tube_cols)]]
    B.box((k * 0.95, 15.2, (top + 0.4) / 2), (0.16, 0.16, top - 0.4), kit.glow(col, 2.2))
for k in range(-17, 18):
    B.box((k * 0.95, 15.2, 0.35), (0.5, 0.3, 0.3), kit.mat("1A1626", 0.4))
B.flush("curtain")

# back arch of chasing bulbs over the stage
bulb = kit.glow("FFF2C2", 14)
chase = [[], []]
for k in range(34):
    a = math.pi * k / 33
    o = kit.ball((math.cos(a) * 8.6, 14.6, 1.0 + math.sin(a) * 11.0), 0.17, bulb, 8)
    chase[k % 2].append(o)
for g, grp in enumerate(chase):             # the bulbs chase for the first half second, then burn steady
    for o in grp:
        blink(o, [(1 + 4 * g + 8 * n, 5 + 4 * g + 8 * n) for n in range(0, 2)] + [(20, 721)])
bpy.ops.mesh.primitive_torus_add(major_radius=8.6, minor_radius=0.1, major_segments=96, minor_segments=6, location=(0, 14.7, 1.0),
                                 rotation=(math.pi / 2, 0, 0))
kit._finish(bpy.context.object, kit.glow(SH["cyan"], 4))

# the two host desks (Buddy's blue, Silver's lime) with bulb strips
desk_bulbs = [[], []]
for n, (x, col, glowc, panelc) in enumerate(((BX, "blue", "9CF4FF", "1E3BFF"), (FX, "lime", "FFF2C2", "FF2E88"))):
    kit.cube((x, DESK_Y, 0.5), (2.4, 0.9, 1.0), kit.mat(SH[col], 0.25, coat=0.6), bev=0.08)
    kit.cube((x, DESK_Y, 1.03), (2.55, 1.0, 0.08), kit.mat("FFF4DC", 0.3, coat=0.5), bev=0.03)
    kit.cube((x, DESK_Y - 0.46, 0.4), (1.9, 0.03, 0.4), kit.glow(panelc, 1.6))     # blank lit front panel
    g = kit.glow(glowc, 9)
    for k in range(9):
        o = kit.ball((x - 1.0 + k * 0.25, DESK_Y - 0.5, 0.82), 0.07, g, 8)
        desk_bulbs[k % 2].append(o)
for g, grp in enumerate(desk_bulbs):
    for o in grp:
        blink(o, [(1 + 4 * g + 8 * n, 5 + 4 * g + 8 * n) for n in range(0, 2)] + [(20, 721)])

# two gold poles with a crossbar carrying the verdict flag; the base shows when no flag hangs
gold = kit.mat("FFC43D", 0.25, 1.0)
for sx in (-3.4, 3.4):
    kit.cyl((sx, 3.6, 4.55), 0.11, 9.1, gold, 16)
    kit.ball((sx, 3.6, 9.15), 0.24, gold, 16)
    kit.cyl((sx, 3.6, 0.2), 0.4, 0.4, gold, 16)
kit.cube((0, 3.6, 8.55), (6.9, 0.12, 0.16), gold)
for k in range(11):                                         # lit bulbs under the crossbar
    kit.ball((-3.0 + k * 0.6, 3.5, 8.4), 0.06, bulb, 8)


def verdict_flag(t0, t1, col, sway=0.0):
    """A pennant of 8 strips with a swallowtail notch, ripples while it hangs, slams down from the bar."""
    f0, f1 = F(t0), F(t1)
    root = kit.empty((0, 3.5, 8.45), "flag")
    n, W = 8, 6.2
    sw = W / n
    m = kit.glow(col, 1.15)
    strips = []
    for i in range(n):
        u = (i + 0.5) / n * 2 - 1
        h = 5.1 - 1.5 * (1 - abs(u))
        s = kit.cube((0, 0, 0), (sw * 1.01, 0.08, h), m)
        s.parent = root
        strips.append((s, -W / 2 + sw * (i + 0.5), h))
    kit.show_between(root, f0, f1)
    for f in range(f0, f1 + 1, 3):
        for i, (s, x, h) in enumerate(strips):
            ph = (f - f0) * 0.42 - i * 0.8 + sway
            kit.key(s, "location", f, (x, 0.22 * math.sin(ph) * (0.25 + 0.75 * i / (n - 1)), -h / 2))
    for df, k in ((0, 0.12), (3, 1.12), (6, 0.96), (9, 1.0)):      # slam down
        kit.key(root, "scale", f0 + df, (1, 1, k))
    kit.key(root, "scale", f1 - 1, (1, 1, 1))
    return root


verdict_flag(7.45, 8.75, GREEN)
verdict_flag(10.75, 11.85, RED, 1.0)
verdict_flag(14.15, 15.27, GREEN, 2.0)

retro.studio(audience=False, camera=False)          # truss, lamps, tape marks, cables, two real spot pools
retro.lights(hero=(0.0, 0.6, 1.9), power=1.3)
kit.area("bkey", (BX - 3.0, -6.0, 5.5), (BX, PY, 1.8), 1300, "FFF0DC", 3)
kit.area("skey", (FX + 3.0, -6.0, 5.5), (FX, PY, 1.8), 1300, "FFE8F4", 3)

# colour wash on every verdict: green or red floods the stage for a moment
for t0, t1, col in ((7.45, 8.75, "22E05A"), (10.75, 11.85, "FF2A2A"), (14.15, 15.27, "22E05A")):
    lt = kit.area("wash_" + col + str(t0), (0, -4.5, 8.0), (0, 1.0, 2.5), 0, col, 5)
    for f, e in ((1, 0), (F(t0) - 1, 0), (F(t0), 2600), (F(t0) + 8, 1400), (F(t1) - 1, 1200), (F(t1), 0), (FRAMES, 0)):
        lt.data.energy = e; lt.data.keyframe_insert("energy", frame=f)

# ------------------------------------------------------------------ PROPS: the ₹200 coin and the room key
COIN_R = 0.42
coin = kit.coin((0, 0, 0), COIN_R)
A_COIN = Vector((BX + 1.2, DESK_Y, 1.07 + COIN_R))       # on Buddy's desk, at the edge nearest the middle
C_COIN = Vector((FX - 1.2, DESK_Y, 1.07 + COIN_R))       # on Silver's desk (after the loan)
LEND0, LEND1 = 9.45, 10.15
BACK0, BACK1 = 16.75, 17.4
TURNS = 4 * math.pi                                       # two full turns in flight, so the facing matches at rest


def lerp_arc(p0, p1, u, lift):
    ue = kit.ease(u)
    return p0.lerp(p1, ue) + Vector((0, 0, lift * 4 * ue * (1 - ue)))


def sway(t):
    return 0.55 * math.sin(2.2 * t)


for f in range(1, FRAMES + 1, 2):
    t = (f - 1) / FPS
    if t < LEND0:
        pos, spin = A_COIN, sway(t)
    elif t < LEND1:
        u = (t - LEND0) / (LEND1 - LEND0); pos, spin = lerp_arc(A_COIN, C_COIN, u, 1.4), sway(t) + TURNS * kit.ease(u)
    elif t < BACK0:
        pos, spin = C_COIN, sway(t) + TURNS
    elif t < BACK1:
        u = (t - BACK0) / (BACK1 - BACK0); pos, spin = lerp_arc(C_COIN, A_COIN, u, 1.4), sway(t) + TURNS * (1 + kit.ease(u))
    else:
        pos, spin = A_COIN, sway(t) + 2 * TURNS
    kit.key(coin, "location", f, pos)
    kit.key(coin, "rotation_euler", f, (math.pi / 2, 0, spin))

# the room key (a gold bow, a shaft and two teeth) on a little gold stand between the two desks
kit.cyl((0, -0.45, 0.45), 0.28, 0.9, kit.mat("FFC43D", 0.25, 1.0), 20)
key_m = kit.mat("FFC43D", 0.2, 1.0, coat=0.5)
room_key = kit.empty((0, 0, 0), "room_key")
bpy.ops.mesh.primitive_torus_add(major_radius=0.26, minor_radius=0.085, major_segments=24, minor_segments=8,
                                 location=(0, 0, 0), rotation=(math.pi / 2, 0, 0))
kit._finish(bpy.context.object, key_m, smooth=True).parent = room_key
for loc, size in (((0, 0, -0.62), (0.11, 0.09, 0.95)), ((0.13, 0, -0.95), (0.26, 0.09, 0.11)), ((0.13, 0, -0.72), (0.2, 0.09, 0.11))):
    k = kit.cube((0, 0, 0), size, key_m); k.parent = room_key; k.location = loc
K_REST = Vector((0.0, -0.45, 0.9 + 1.0))
K_END = Vector((FX + 0.2, DESK_Y, 1.07 + 1.05))
KEY0, KEY1 = 17.4, 18.1
for f in range(1, FRAMES + 1, 2):
    t = (f - 1) / FPS
    if t < KEY0:
        pos, spin = K_REST, sway(t * 0.8)
    elif t < KEY1:
        u = (t - KEY0) / (KEY1 - KEY0); pos, spin = lerp_arc(K_REST, K_END, u, 1.6), sway(t * 0.8) + TURNS * kit.ease(u)
    else:
        pos, spin = K_END, sway(t * 0.8) + TURNS
    kit.key(room_key, "location", f, pos)
    kit.key(room_key, "rotation_euler", f, (0, 0, spin))

# ------------------------------------------------------------------ CHARACTERS
b = Buddy(loc=(BX, PY, 0.0), hat="beanie", rz=0.25, seed=2)
sv = Buddy(loc=(FX, PY, 0.0), metal="silver", scale=0.95, rz=-0.25, seed=5)

# Buddy: the confident host, hopeful, thrilled, lends the coin, shocked, then happy and smug at the payoff
for t, m in ((0, "smug"), (2.7, "happy"), (4.9, "determined"), (6.05, "determined"), (7.45, "grin"), (8.75, "happy"),
             (9.45, "grin"), (10.75, "shocked"), (11.9, "worried"), (13.4, "shocked"), (14.15, "happy"), (15.3, "smug"),
             (16.75, "determined"), (17.4, "grin"), (18.1, "wink"), (18.9, "happy"), (21.0, "wink")):
    b.mood(m, F(t) if t else 1)
for t0, t1, kw in ((0, 2.7, dict(bob=1.0)), (2.7, 4.9, dict(bob=1.0, point=0.5)), (4.9, 6.05, dict(bob=0.8, lean=0.2)),
                   (6.05, 7.45, dict(bob=0.8)), (7.45, 8.75, dict(cheer=0.6)), (8.75, 9.45, dict(bob=1.0)),
                   (9.45, 10.75, dict(bob=1.0, point=0.9)), (10.75, 11.9, dict(bob=0.4, lean=-0.4)),
                   (11.9, 13.4, dict(bob=0.5, lean=-0.2)), (13.4, 14.15, dict(bob=0.3, lean=-0.4)),
                   (14.15, 15.3, dict(cheer=0.5)), (15.3, 16.75, dict(bob=1.0, hold=0.4)), (16.75, 17.4, dict(bob=1.0, point=0.5)),
                   (17.4, 18.9, dict(cheer=0.8)), (18.9, 21.0, dict(bob=1.0, point=0.6)), (21.0, 24.0, dict(bob=1.0, wave=0.6))):
    b.pose(F(t0), F(t1) - 1 if t1 < 24 else FRAMES, **kw)

# Silver: smug applicant, hopeful, proud, sheepish after the loan, defensive, relieved
for t, m in ((0, "smug"), (2.7, "happy"), (4.9, "wink"), (6.05, "grin"), (7.45, "grin"), (9.45, "happy"),
             (10.75, "worried"), (11.9, "smug"), (13.4, "determined"), (14.15, "grin"), (15.3, "worried"),
             (16.75, "determined"), (17.5, "happy"), (18.1, "grin"), (21.0, "happy")):
    sv.mood(m, F(t) if t else 1)
for t0, t1, kw in ((0, 2.7, dict(bob=1.0)), (2.7, 4.9, dict(bob=1.2)), (4.9, 6.05, dict(bob=1.0, point=0.6)),
                   (6.05, 7.45, dict(bob=1.0)), (7.45, 8.75, dict(cheer=0.7)), (8.75, 9.45, dict(bob=1.0)),
                   (9.45, 10.75, dict(bob=1.2, hold=0.5)), (10.75, 11.9, dict(bob=0.4, lean=0.4)),
                   (11.9, 13.4, dict(bob=0.8)), (13.4, 14.15, dict(bob=1.0, point=0.8)), (14.15, 15.3, dict(cheer=0.6)),
                   (15.3, 16.75, dict(bob=0.4, lean=0.3)), (16.75, 17.4, dict(bob=0.8, point=0.6)),
                   (17.4, 18.9, dict(cheer=0.9)), (18.9, 21.0, dict(bob=1.0)), (21.0, 24.0, dict(bob=1.0, wave=0.5))):
    sv.pose(F(t0), F(t1) - 1 if t1 < 24 else FRAMES, **kw)
b.finish(FRAMES)
sv.finish(FRAMES)

# ------------------------------------------------------------------ CAMERA
rig = kit.camera(pos=(0.0, -7.8, 2.0), look=(0.0, 2.0, 2.9), focus=(0.0, 0.0, 1.8), lens=24, fstop=2.2)
cam, tgt, _ = rig
kit.intro(rig, (0.0, PY, 1.8), 1, 12)                   # crash-zoom onto the duo; ends on frame 23
S.frame_set(1)
cam0, tgt0 = cam.location.copy(), tgt.location.copy()   # the frame-1 pose, for the loop ending
kit.move(rig, "drift", 30, F(2.65), 0.3)
kit.move(rig, "push_in", F(2.8), F(5.8), 0.05)
kit.move(rig, "drift", F(6.1), F(7.3), -0.3)
kit.punch(rig, F(7.45), 1.2)                            # GREEN FLAG slams in
kit.move(rig, "pull_back", F(7.8), F(8.7), 0.08)
kit.move(rig, "drift", F(8.8), F(10.5), 0.3)
kit.punch(rig, F(10.75), 1.3)                           # RED FLAG
kit.move(rig, "push_in", F(11.0), F(13.2), 0.06)
kit.punch(rig, F(14.15), 1.2)                           # the arguable GREEN FLAG
kit.move(rig, "pull_back", F(14.5), F(15.2), 0.05)
kit.move(rig, "rise", F(15.4), F(17.2), 0.12)
kit.punch(rig, F(17.4), 1.0)                            # the coin is back, the key flies
for o, p in ((cam, cam0), (tgt, tgt0)):                 # loop: back to the frame-1 pose for the last 5 s
    S.frame_set(F(18.9))
    kit.key(o, "location", F(18.9), o.location.copy())
    kit.key(o, "location", FRAMES, p)

for t, x, y in ((7.45, 0.0, 1.8), (10.75, 0.0, 1.8), (14.15, 0.0, 1.8), (17.4, FX, PY)):
    kit.shockwave((x, y, 0.06), F(t), r=2.8)
kit.confetti((0.0, 1.5, 5.5), F(17.9), n=90, spread=2.8)

# ------------------------------------------------------------------ TEXT (word for word from meta.json)
ov = Overlay(S)
# hook, from frame 1
ov.text("Flatmate wanted:", "label", 1, F(2.7), y=0.135, pop=False)
ov.text("Red flag", "line", 5, F(2.7), y=0.215, color="FF5A5A", pop="slam", plate=True)
ov.text("or green?", "line", 9, F(2.7), y=0.3, color="3DFF7A", pop="slam", plate=True)

# the setup: Buddy's rent, then Silver wants the room
ov.text("Buddy's rent", "label", F(2.75), F(4.95), y=0.15, pop="slam")
ov.text("₹18,000", "hero", F(2.95), F(4.95), y=0.26, color="gold", pop="slam")
ov.text("a month", "label", F(3.4), F(4.95), y=0.36)
ov.text("Silver wants", "line", F(4.95), F(6.05), y=0.17, pop="slam", plate=True)
ov.text("the room.", "line", F(5.05), F(6.05), y=0.255, hi="room.", pop="slam", plate=True)

# round 1: pays his half of the rent (GREEN)
ov.text("Pays half the rent", "label", F(6.05), F(8.75), y=0.14, pop="slam")
ov.text("₹9,000", "hero", F(6.25), F(8.75), y=0.235, color="gold", pop="slam")
ov.text("GREEN FLAG", "line", F(7.45), F(8.75), y=0.36, pop="slam")
ov.text("Rent never late.", "label", F(7.6), F(8.75), y=0.45)

# round 2: borrows ₹200 for dinner (RED)
ov.text("Borrows for dinner", "label", F(8.75), F(11.85), y=0.14, pop="slam")
ov.text("₹200", "hero", F(8.95), F(11.85), y=0.235, color="gold", pop="slam")
ov.text("RED FLAG", "line", F(10.75), F(11.85), y=0.36, pop="slam")
ov.text("Buddy's still waiting.", "label", F(10.9), F(11.85), y=0.45)

# round 3: splits a ₹20 chai to the rupee (petty? GREEN)
ov.text("Splits a ₹20 chai", "label", F(11.88), F(15.27), y=0.14, pop="slam")
ov.text("₹10 each", "hero", F(12.08), F(15.27), y=0.235, color="gold", pop="slam")
ov.text("Petty?", "line", F(13.4), F(14.15), y=0.36, hi="Petty?", pop="slam")
ov.text("GREEN FLAG", "line", F(14.15), F(15.27), y=0.36, pop="slam")
ov.text("No month-end fights.", "label", F(14.3), F(15.27), y=0.45)

# the payoff
ov.text("2 green. 1 red.", "line", F(15.3), F(18.85), y=0.145, pop="slam")
ov.text("Room's his", "line", F(16.75), F(18.85), y=0.235, hi="his", pop="slam", plate=True)
ov.text("once ₹200 is back.", "label", F(16.95), F(18.85), y=0.31, plate=True)

# the question, then the call to action
ov.text("Comment a money", "line", F(18.87), F(21.0), y=0.145, pop="slam", plate=True)
ov.text("red flag you've seen.", "label", F(19.0), F(21.0), y=0.235, color="FF6B6B", pop="slam", plate=True)
ov.text("Follow RXT for better", "label", F(21.05), None, y=0.15, hi="RXT", pop="slam", plate=True)
ov.text("financial health", "label", F(21.15), None, y=0.215, pop="slam", plate=True)

render.run(S, ov, render.cli())
