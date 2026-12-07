"""RXT Reel: Salary Aunty at the wedding. Tiny Money World style.
python reels_blender.py run <folder> -- --start 1 --end 47 --out frames
"""
import os, sys, math
SKILL = os.environ.get("STYLE_SKILL", os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, SKILL)
import bpy
from mathutils import Vector
import kit, buddy, sets, render
from typography import Overlay, inr

FPS = 30
DURATION = 21.0
FRAMES = round(DURATION * FPS)


def F(t):
    """Seconds -> 1-based frame."""
    return round(t * FPS) + 1


kit.reset(seed=7)
S = render.setup(frames=FRAMES)

# the maths of this Reel, computed (the text below is written literally from these)
assert 5000 * 12 == 60000 and inr(5000 * 12) == "₹60,000" and inr(5000) == "₹5,000"


# ---------------------------------------------------------------- helpers
def objs_of(root):
    return [root] + list(root.children_recursive)


def set_vis(root, intervals):
    """Visible only inside the (start_frame, end_frame|None) intervals. Keys every part of the group."""
    bounds = sorted({1} | {a for a, b in intervals} | {b for a, b in intervals if b})
    for o in objs_of(root):
        for f in bounds:
            vis = any(a <= f and (b is None or f < b) for a, b in intervals)
            for p in ("hide_render", "hide_viewport"):
                setattr(o, p, not vis)
                o.keyframe_insert(p, frame=f)


def keys(o, path, pairs):
    """pairs = [(seconds, value)]: eased keyframes."""
    for t, v in pairs:
        kit.key(o, path, F(t), v)


def wag(o, path, t0, t1, a, b, step=0.25):
    t, i = t0, 0
    while t <= t1 + 1e-6:
        kit.key(o, path, F(t), a if i % 2 == 0 else b)
        t += step; i += 1


# ---------------------------------------------------------------- set: wedding hall
def peg(x, y, body, skin, h, r, hr, rz=0.0, arms=True, kind="guest"):
    """Toy peg-doll relative. Faces -Y (to the camera). Returns dict of the parts we animate."""
    bm = kit.mat(body, 0.7, bump=0.25, scale=30)
    sk = kit.mat(skin, 0.6)
    ink = kit.mat("ink", 0.4)
    cream = kit.mat("cream", 0.6)
    zh = h + hr * 0.62                       # head centre
    parts = [kit.ball((0, 0, h * 0.5), (r, r * 0.82, h * 0.55), bm),
             kit.ball((0, 0, zh), hr, sk)]
    stern = 0.1 * hr if kind == "aunty" else 0.0          # angry-serial brows: inner ends dip
    for sx in (-1, 1):
        parts.append(kit.ball((sx * 0.38 * hr, -0.9 * hr, zh + 0.1 * hr), (0.11 * hr, 0.06 * hr, 0.14 * hr), ink))
        parts.append(kit.tube([(sx * 0.62 * hr, -0.78 * hr, zh + 0.42 * hr + stern),
                               (sx * 0.38 * hr, -0.88 * hr, zh + 0.5 * hr),
                               (sx * 0.14 * hr, -0.9 * hr, zh + 0.42 * hr - stern)], 0.026 * hr, ink))
    parts.append(kit.ball((0, 0.2 * hr, zh + 0.12 * hr), (1.04 * hr, 0.98 * hr, 0.85 * hr),
                          kit.mat("cream" if kind == "uncle" else "ink", 0.5)))
    # three mouths, swapped by visibility
    m_flat = kit.ball((0, -0.93 * hr, zh - 0.42 * hr), (0.2 * hr, 0.05 * hr, 0.035 * hr), ink)
    m_o = kit.ball((0, -0.93 * hr, zh - 0.42 * hr), (0.13 * hr, 0.06 * hr, 0.17 * hr), ink)
    m_smile = kit.tube([(-0.24 * hr, -0.88 * hr, zh - 0.33 * hr), (0, -0.95 * hr, zh - 0.5 * hr),
                        (0.24 * hr, -0.88 * hr, zh - 0.33 * hr)], 0.03 * hr, ink)
    parts += [m_flat, m_o, m_smile]
    arm_objs = []
    if kind == "aunty":
        parts.append(kit.ball((0, 0.28 * hr, zh + 1.0 * hr), (0.5 * hr, 0.5 * hr, 0.45 * hr), ink))        # bun
        parts.append(kit.ball((0, -0.98 * hr, zh + 0.5 * hr), (0.07 * hr, 0.03 * hr, 0.07 * hr), kit.mat("brick")))  # bindi
        parts.append(kit.ball((0, -0.02, h * 0.92), (r * 0.9, r * 0.74, 0.2), kit.mat("brick", 0.7, bump=0.25, scale=30)))  # pallu
    if kind == "uncle":
        parts.append(kit.tube([(-0.32 * hr, -0.92 * hr, zh - 0.2 * hr), (0, -0.98 * hr, zh - 0.28 * hr),
                               (0.32 * hr, -0.92 * hr, zh - 0.2 * hr)], 0.05 * hr, ink))                 # moustache
    if arms:
        for sx in (-1, 1):
            sh = (sx * r * 0.82, 0, h * 0.82)
            if sx == -1 and kind in ("aunty", "uncle"):
                el, hd = (sx * 0.30, -0.18, 0.12), (sx * 0.5, -0.3, 0.34)  # the arm that points
            else:
                el, hd = (sx * 0.2, -0.1, -0.28), (sx * 0.22, -0.28, -0.52)
            limb = [kit.tube([(0, 0, 0), el, hd], 0.06, sk), kit.ball(hd, 0.11, sk)]
            arm = kit.group(limb, sh)
            parts.append(arm); arm_objs.append(arm)
    root = kit.group(parts, (x, y, 0), rz)
    set_vis(m_flat, [(1, None)]); set_vis(m_o, []); set_vis(m_smile, [])
    return dict(root=root, arms=arm_objs, m_flat=m_flat, m_o=m_o, m_smile=m_smile, h=h, r=r, hr=hr)


def wedding_hall():
    sets.table("sand")
    # carpet aisle with a border
    kit.cube((0.35, 1.2, 0.02), (4.6, 7.4, 0.04), kit.mat("slate", 0.9, grain=0.3, bump=0.6, scale=45), 0.06)
    for x in (-1.95, 2.65):
        kit.cube((x, 1.2, 0.045), (0.12, 7.4, 0.03), kit.mat("brick", 0.8), 0.02)
    # mandap at the back
    for x in (-1.4, 2.2):
        for y in (3.7, 5.6):
            kit.cube((x, y, 0.15), (0.5, 0.5, 0.3), kit.mat("cream", 0.7), 0.05)
            kit.cyl((x, y, 1.9), 0.13, 3.3, kit.mat("terracotta", 0.6, grain=0.2, bump=0.3, scale=20), 24)
    kit.cube((0.4, 4.65, 3.65), (4.4, 2.5, 0.22), kit.mat("terracotta", 0.65), 0.06)
    kit.cone((0.4, 4.65, 4.15), 2.0, 0.95, kit.mat("brick", 0.6), v=4, rz=math.pi / 4, bev=0.05)
    kit.cyl((0.4, 4.65, 4.8), 0.1, 0.5, kit.mat("cream", 0.5), 12)
    # marigold garlands (orange, not gold) and fairy lights
    marigold = kit.mat("E8873A", 0.8, bump=0.4, scale=60)
    for i in range(17):
        u = i / 16
        x = -1.65 + u * 4.1
        kit.ball((x, 3.4, 3.42 - 0.38 * math.sin(math.pi * u)), 0.11, marigold)
    for x in (-1.4, 2.2):
        for k in range(8):
            kit.ball((x + 0.02 * (k % 2), 3.7 - 0.18, 3.2 - k * 0.32), 0.1, marigold)
    lamp = kit.mat("glow", 0.2, emit=2.0)
    for i in range(15):
        u = i / 14
        kit.ball((-1.4 + u * 3.6, 3.3, 3.0 - 0.28 * math.sin(math.pi * u)), 0.05, lamp)
    # kalash pots and a few plants at the sides
    for x in (-2.6, 3.3):
        kit.cyl((x, 3.0, 0.4), 0.3, 0.8, kit.mat("terracotta", 0.5), 24, bev=0.06)
        kit.ball((x, 3.0, 0.95), 0.22, kit.mat("leaf", 0.85, bump=1.0, scale=18))
    for x, y, s in [(-3.4, 1.2, 1.0), (4.0, 1.8, 1.1), (-3.6, 4.6, 1.2), (4.3, 5.0, 1.0)]:
        sets.tree(x, y, s)
    # rangoli on the floor
    for r, c, z in [(0.62, "coral", 0.03), (0.46, "cream", 0.045), (0.3, "teal", 0.06), (0.14, "brick", 0.075)]:
        kit.cyl((3.1, 0.6, z), r, 0.02, kit.mat(c, 0.8), 32, bev=0.005)


wedding_hall()
kit.sky(hdri=os.environ.get("HDRI"))
kit.lights(hero=(-0.1, -0.35, 1.4))
S.render.use_motion_blur = False          # keeps a frame under the time budget
S.cycles.samples = 24
kit.dust(frames=S.frame_end)

# ---------------------------------------------------------------- cast
BX, BY = -0.1, -0.35           # buddy's spot
moods = {
    "wow": buddy.build((BX, BY, 0), left="up", right="idle", mood="wow"),
    "think": buddy.build((BX, BY, 0), left="idle", right="up", mood="think"),
    "happy": buddy.build((BX, BY, 0), left="idle", right="out", mood="happy"),
}
for k, b in moods.items():
    buddy.animate(b, 1, FRAMES, hop_at=(F(12.95),) if k == "happy" else ())
BUDDY_VIS = {
    "wow": [(1, F(2.7)), (F(5.3), F(7.0)), (F(20.6), None)],
    "think": [(F(2.7), F(5.3)), (F(7.0), F(12.9))],
    "happy": [(F(12.9), F(20.6))],
}
for k, b in moods.items():
    set_vis(b["root"], BUDDY_VIS[k])

# Salary Aunty (right), coral sari: the villain-ish but loving one
AX, AY, AR = 1.5, 0.45, -0.35
aunty = peg(AX, AY, "coral", "C98B5E", 1.35, 0.62, 0.40, rz=AR, kind="aunty")
# Uncle (left, a little behind), mint kurta, points proudly at the toy flat
UX, UY, UR = -1.5, 0.95, 0.3
uncle = peg(UX, UY, "mint", "A86B45", 1.3, 0.58, 0.38, rz=UR, kind="uncle")
# guests in the back rows
guests = []
for i, (x, y, c, sk) in enumerate([(-1.2, 3.4, "teal", "C98B5E"), (0.7, 3.5, "pink", "A86B45"),
                                   (-2.7, 2.4, "slate", "A86B45"), (2.9, 2.5, "sage", "C98B5E")]):
    guests.append(peg(x, y, c, sk, 1.25, 0.5, 0.34, rz=0.0, arms=False))

# the toy flat Sharma ji's son bought: stands by the uncle, pops in with him, tips over at the payoff
FLX, FLY = -1.7, -0.25
flat = sets.house(FLX, FLY, 0.55, 1.3, "sand", "brick", rz=0.25)

# sweat drop beads on buddy
def sweat(t0, t1):
    d = kit.ball((BX + 0.72, BY - 0.25, 2.0), (0.07, 0.05, 0.11), kit.mat("teal", 0.2))
    kit.show_between(d, F(t0), F(t1))
    kit.key(d, "location", F(t0), (BX + 0.72, BY - 0.25, 2.05))
    kit.key(d, "location", F(t1), (BX + 0.74, BY - 0.25, 1.3))
    return d

sweat(1.5, 2.6); sweat(8.2, 9.2); sweat(10.4, 11.4)

# ---------------------------------------------------------------- animation of the cast
# aunty: leans in, wags a finger, leans in more, then reacts
A, U = aunty, uncle
keys(A["root"], "rotation_euler", [(0, (0, -0.10, AR)), (0.8, (0, -0.10, AR)), (1.5, (0, -0.20, AR)),
                                    (5.3, (0, -0.22, AR)), (7.2, (0, -0.16, AR)), (8.4, (0, -0.28, AR)),
                                    (10.3, (0, -0.30, AR)), (12.9, (0, -0.04, AR)), (15.5, (0, 0.0, AR)),
                                    (16.0, (0, 0.10, AR)), (17.2, (0, 0.0, AR)),
                                    (20.0, (0, 0.0, AR)), (20.5, (0, -0.10, AR)), (21.0, (0, -0.10, AR))])
wag(A["arms"][0], "rotation_euler", 0.0, 2.6, (0, 0.18, 0), (0, -0.18, 0), 0.3)
wag(A["arms"][0], "rotation_euler", 8.0, 10.2, (0, 0.2, 0), (0, -0.2, 0), 0.35)
keys(A["arms"][0], "rotation_euler", [(12.9, (0, 0, 0)), (20.4, (0, 0, 0)), (21.0, (0, 0.18, 0))])
set_vis(A["m_o"], [(F(15.5), F(17.4))])
# at the very end the aunty is back to her opening face
set_vis(A["m_smile"], [(F(17.4), F(20.5))])
set_vis(A["m_flat"], [(1, F(15.5)), (F(20.5), None)])

# uncle pops in at 5.3 with the flat, shocked at 15.5
for t, v in [(0.0, 0.001), (5.2, 0.001), (5.3, 0.6), (5.5, 1.12), (5.8, 1.0), (20.5, 1.0), (20.95, 0.001)]:
    kit.key(U["root"], "scale", F(t), (v, v, v))      # (and he slips away again for the loop)
keys(U["root"], "rotation_euler", [(5.3, (0, 0.0, UR)), (8.4, (0, 0.05, UR)), (10.3, (0, 0.10, UR)),
                                    (12.9, (0, 0.0, UR)), (15.5, (0, 0.0, UR)), (16.1, (0, -0.1, UR)),
                                    (17.4, (0, 0.0, UR))])
wag(U["arms"][0], "rotation_euler", 5.6, 7.8, (0, 0.14, 0), (0, -0.14, 0), 0.3)
set_vis(U["m_flat"], [(1, F(15.5))]); set_vis(U["m_o"], [(F(15.5), F(17.4))]); set_vis(U["m_smile"], [(F(17.4), None)])
# the flat pops in with the uncle, then tips over when buddy answers
for t, v in [(0.0, 0.001), (5.2, 0.001), (5.35, 0.6), (5.55, 1.1), (5.85, 1.0), (20.5, 1.0), (20.95, 0.001)]:
    kit.key(flat, "scale", F(t), (v, v, v))
for t, ry in [(0.0, 0.0), (15.5, 0.0), (15.75, -0.35), (15.95, -0.95), (16.1, -0.8), (16.25, -0.9)]:
    kit.key(flat, "rotation_euler", F(t), (0, ry, 0.25))

# guests turn to look at buddy and hop when the question lands
for g in guests:
    r0 = g["root"].location.x
    turn = 0.55 if r0 < BX else -0.55
    keys(g["root"], "rotation_euler", [(0, (0, 0, 0)), (0.8, (0, 0, 0)), (1.0, (0, 0, turn)),
                                        (20.0, (0, 0, turn)), (20.5, (0, 0, 0))])
    z0 = g["root"].location.z
    for t, dz in [(0.8, 0), (0.9, 0.18), (1.0, 0), (5.3, 0), (5.4, 0.2), (5.55, 0), (15.5, 0), (15.6, 0.22), (15.8, 0)]:
        kit.key(g["root"], "location", F(t), (g["root"].location.x, g["root"].location.y, z0 + dz))
    set_vis(g["m_flat"], [(1, F(15.5))]); set_vis(g["m_o"], [(F(15.5), F(17.4))]); set_vis(g["m_smile"], [(F(17.4), None)])

# ---------------------------------------------------------------- money
TX, TY = 1.0, -1.0
tower = kit.stack(TX, TY, 12, grow=(F(13.4), F(14.8)))  # 12 coins = 12 months of the example
for i, c in enumerate(tower):                            # the tower pops away at the loop point
    set_vis(c, [(round(F(13.4) + (F(14.8) - F(13.4)) * i / 11), F(20.6))])
kit.coin_burst((TX, TY, 1.5), F(15.5))

# ---------------------------------------------------------------- camera (one camera, eased moves)
P_START = ((0.5, -11.6, 4.4), (0.5, 0.3, 2.0))
rig = kit.camera(pos=P_START[0], look=P_START[1], focus=(BX, BY - 0.2, 1.4), fstop=0.3)
cam, tgt, foc = rig


def cam_to(t, pos, look):
    kit.key(cam, "location", F(t), pos); kit.key(tgt, "location", F(t), look)


cam_to(0.0, *P_START)
cam_to(2.7, (0.25, -10.4, 4.0), (0.25, 0.2, 1.95))        # dramatic push-in on the hook
cam_to(5.2, (-0.4, -9.2, 3.5), (-0.5, -0.2, 1.85))        # closer on buddy while the hall goes silent
cam_to(5.3, (-0.4, -9.2, 3.5), (-0.5, -0.2, 1.85))
cam_to(7.9, (-0.9, -11.4, 4.1), (-0.8, 0.3, 1.95))        # drift out to take in the uncle and his flat
cam_to(10.3, (-0.2, -8.4, 3.0), (-0.2, -0.25, 1.8))       # push in on a sweating buddy
cam_to(12.9, (-0.15, -8.2, 3.0), (-0.15, -0.25, 1.8))     # hold, the breath
cam_to(15.5, (0.0, -12.6, 4.5), (0.0, 0.25, 1.95))        # open out for the payoff
cam_to(17.9, (0.0, -12.8, 4.6), (0.0, 0.3, 2.0))
cam_to(21.0, *P_START)                                    # back where we began: loops

# ---------------------------------------------------------------- text (every string is in meta.json)
ov = Overlay(S)
ov.text("Aunty, mid-wedding:", "label", 1, F(2.7), y=0.165)
ov.text("“Beta, salary kitna?”", "hero", 1, F(2.7), y=0.245)
ov.text("Whole hall goes silent.", "line", F(2.7), F(5.3))
ov.text("Sharma ji's son", "line", F(5.3), F(7.9), y=0.19)
ov.text("bought a flat!", "line", F(5.3), F(7.9), y=0.24)
ov.text("Everyone leans in.", "line", F(7.9), F(10.3))
ov.text("Buddy takes a breath.", "line", F(10.3), F(12.9))
ov.text("“I pay myself first.”", "line", F(12.9), F(15.5))
ov.text("Example: ₹5,000 a month", "label", F(13.3), F(15.5), y=0.255)
ov.text("₹5,000 × 12 months =", "label", F(15.5), F(17.9), y=0.165)
ov.text("₹60,000", "hero", F(15.5), F(17.9), y=0.245)
ov.text("Just saving, no returns.", "label", F(15.9), F(17.9), y=0.325)
ov.text("Which relative is yours?", "line", F(17.9), None)
ov.text("Salary Aunty", "tag_a", F(17.9), None, x=-0.25, maxw=0.4, y=0.27)
ov.text("Sharma ji's Uncle", "tag_b", F(17.9), None, x=0.25, maxw=0.4, y=0.27)
ov.text("Follow RXT for better financial health", "label", F(19.0), None, y=0.35)

render.run(S, ov, render.cli())
