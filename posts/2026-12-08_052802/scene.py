"""RXT Reel: a Diwali phone, told as a movie trailer. Style: 3D Coin City.
Run through: python reels_blender.py run <folder> -- --check 1,150,330,600 --out test
"""
import os, sys, math, random
SKILL = os.environ.get("STYLE_SKILL", os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, SKILL)
import bpy
from mathutils import Vector
import kit, city, real, render
from buddy import Buddy
from typography import Overlay, inr

FRAMES = 720            # round(24 s * 30)
B = real.B

# the money maths, computed here and never typed by hand
EMI, MONTHS = 2000, 12
assert inr(EMI) == "₹2,000" and inr(EMI * MONTHS) == "₹24,000"

kit.reset(seed=11)
S = render.setup(frames=FRAMES)
real.look(split=0.7, warmth=0.8, halation=0.6, grain=0.014, exposure=0.6, vignette=0.6)


# ------------------------------------------------------------------ SET: a Diwali-eve lane
def diwali_lane():
    city.street(frames=FRAMES, cars=6, people=6, near=70, wires=False, steam=False)
    kit.night_sky()

    # strings of fairy lights and paper lanterns across the lane
    cols = ["FF9F3A", "FFC98A", "FF2D7A", "FF7A1A", "FFE2B8", "22E1FF"]
    gl = [kit.glow(c, 9) for c in cols]
    cord = kit.mat("1A1A1A", 0.6)
    lantern = [kit.glow(c, 3.2) for c in ("FF7A1A", "FF2D7A", "FFB347", "FF9F3A")]
    for si, y in enumerate((1.5, 7.5, 14, 21, 29, 38, 48, 60)):
        z0 = 10.5 + si * 0.4; sag = 2.2; half = 10.5; n = 28
        prev = None
        for i in range(n + 1):
            u = i / n; x = -half + 2 * half * u
            z = z0 - sag * (1 - (2 * u - 1) ** 2)
            B.ball((x, y, z), 0.11, gl[(i + si) % len(gl)], 1)
            if prev:
                dx, dz = x - prev[0], z - prev[1]
                B.box(((x + prev[0]) / 2, y, (z + prev[1]) / 2), (math.hypot(dx, dz), 0.025, 0.025), cord, rot=(0, -math.atan2(dz, dx), 0))
            prev = (x, z)
        for k in (5, 10, 14, 18, 23):   # hanging lanterns
            u = k / n; x = -half + 2 * half * u; z = z0 - sag * (1 - (2 * u - 1) ** 2)
            B.box((x, y, z - 0.35), (0.02, 0.02, 0.7), cord)
            B.ball((x, y, z - 0.95), 0.36, lantern[(k + si) % 4], 2, squash=(1, 1, 1.35))

    # diyas along both kerbs and a ring around the crossing
    clay = kit.mat("8A4A2A", 0.8)
    flame = kit.glow("FFB030", 24)
    for sx in (-1, 1):
        for k in range(34):
            y = -9 + k * 1.9
            B.cyl((sx * 6.55, y, 0.05), 0.13, 0.1, clay, 10, r2=0.09)
            B.ball((sx * 6.55, y, 0.16), 0.055, flame, 1, (1, 1, 1.5))
    for k in range(14):
        a = k * math.tau / 14
        B.cyl((-0.05 + 3.05 * math.cos(a), 1.2 + 3.05 * math.sin(a), 0.05), 0.14, 0.1, clay, 10, r2=0.1)
        B.ball((-0.05 + 3.05 * math.cos(a), 1.2 + 3.05 * math.sin(a), 0.17), 0.06, flame, 1, (1, 1, 1.5))

    # rangoli on the crossing
    cx, cy = -0.05, 1.2
    rings = [(2.65, "8B5CF6"), (2.3, "FF9F3A"), (1.95, "FF2D7A"), (1.6, "FFF4DC"), (1.25, "FF7A1A"), (0.9, "22E1FF"), (0.55, "FF2D7A"), (0.25, "FF9F3A")]
    for i, (r, c) in enumerate(rings):
        B.cyl((cx, cy, 0.02 + i * 0.006), r, 0.004, kit.mat(c, 0.7, emit=0.7, sample=False), 32)
    for k in range(16):
        a = k * math.tau / 16
        B.ball((cx + 2.47 * math.cos(a), cy + 2.47 * math.sin(a), 0.07), 0.14, kit.mat("FFF4DC", 0.6, emit=0.8, sample=False), 1, (1, 1, 0.3))
        B.ball((cx + 1.77 * math.cos(a + 0.2), cy + 1.77 * math.sin(a + 0.2), 0.07), 0.12, kit.mat("22E1FF", 0.6, emit=0.8, sample=False), 1, (1, 1, 0.3))
    B.flush("diwali")


diwali_lane()

# ------------------------------------------------------------------ PROPS
# the phone on its lit pedestal (the thing Buddy wants)
PH = (2.1, 1.2)
kit.cyl((PH[0], PH[1], 0.45), 0.6, 0.9, kit.mat("22252C", 0.3, 0.7), 32, bev=0.03, smooth=True)
bpy.ops.mesh.primitive_torus_add(major_radius=0.6, minor_radius=0.04, major_segments=48, minor_segments=6, location=(PH[0], PH[1], 0.9))
bpy.context.object.data.materials.append(kit.glow("22E1FF", 9))
dark = kit.mat("101216", 0.2, 0.8, coat=1.0)
screen = kit.mat("22E1FF", 0.3, emit=0.9, sample=False)
parts = [kit.cube((0, 0, 1.12), (1.0, 0.13, 1.8), dark, bev=0.08),
         kit.plane((0, -0.071, 1.12), (0.88, 1.66), screen, rot=(math.pi / 2, 0, 0))]
icon_cols = ["FF2D7A", "FF9F3A", "9BFF3B", "8B5CF6", "FFFFFF", "FF6B6B", "7CF5B8", "FF9F3A", "22E1FF", "FF2D7A", "9BFF3B", "8B5CF6"]
for i, c in enumerate(icon_cols):
    ix, iy = i % 3, i // 3
    parts.append(kit.plane((-0.27 + ix * 0.27, -0.076, 1.62 - iy * 0.3), (0.19, 0.19), kit.mat(c, 0.4, emit=1.0, sample=False), rot=(math.pi / 2, 0, 0)))
phone = kit.group(parts, (PH[0], PH[1], 0.9), 0.0, "phone")
kit.key(phone, "rotation_euler", 1, (0, 0, -0.25)); kit.key(phone, "rotation_euler", 120, (0, 0, 0.2))
kit.key(phone, "rotation_euler", 240, (0, 0, -0.2)); kit.key(phone, "rotation_euler", 340, (0, 0, 0.0))

# the giant clock sign over the lane: dark at first, turns red and lunges when the flash sale starts
CK0, CK1 = (4.3, 9.0, 7.2), (3.5, 5.2, 6.4)
clock_parts = []
face_dark = kit.mat("15171C", 0.4, 0.5)
clock_parts.append(kit.cyl((0, 0, 0), 2.4, 0.3, face_dark, 48, rot=(math.pi / 2, 0, 0)))
bpy.ops.mesh.primitive_torus_add(major_radius=2.4, minor_radius=0.18, major_segments=48, minor_segments=8, rotation=(math.pi / 2, 0, 0))
ring = bpy.context.object; ring.data.materials.append(kit.mat("2A2D33", 0.3, 0.9)); clock_parts.append(ring)
tick_m = kit.glow("FFB060", 3)
for k in range(12):
    a = k * math.tau / 12
    clock_parts.append(kit.cube((2.0 * math.sin(a), -0.18, 2.0 * math.cos(a)), (0.16, 0.06, 0.42 if k % 3 == 0 else 0.26), tick_m, rz=0.0))
    clock_parts[-1].rotation_euler.y = -a
red_face = kit.cyl((0, -0.12, 0), 2.25, 0.05, kit.glow("FF2A2A", 2.4), 48, rot=(math.pi / 2, 0, 0))
clock_parts.append(red_face)
hands = []
for L, w in ((1.7, 0.2), (1.15, 0.28)):
    piv = kit.empty((0, -0.3, 0), "pivot")
    h = kit.cube((0, 0, L / 2 - 0.1), (w, 0.08, L), kit.glow("FFF4DC", 4)); h.parent = piv
    clock_parts.append(piv); hands.append(piv)
rod = kit.cyl((0, 0.1, 5.5), 0.12, 11, kit.mat("1A1C20", 0.4, 0.8), 8)
clock_parts.append(rod)
clock = kit.group(clock_parts, CK0, 0.0, "clock")
kit.show_between(red_face, 138, 302)
for piv, turns in zip(hands, (7, 1)):
    kit.key(piv, "rotation_euler", 1, (0, -0.1, 0)); kit.key(piv, "rotation_euler", 138, (0, -0.1, 0))
    kit.key(piv, "rotation_euler", 302, (0, -0.1 - turns * math.tau, 0))
    city._linear(piv)
for f, p, s in ((1, CK0, 1.0), (137, CK0, 1.0), (141, (3.6, 4.2, 6.6), 1.2), (148, CK1, 1.08), (302, CK1, 1.08)):
    kit.key(clock, "location", f, p); kit.key(clock, "scale", f, (s, s, s))
# the villain's red light on the stage
vill = kit.area("villain", Vector((3.5, 3.0, 4.5)), Vector((0.4, 1.2, 1.8)), 0, "FF2A2A", 3)
for f, e in ((137, 0), (140, 3600)) + tuple((f, 3600 if (f // 6) % 2 else 2300) for f in range(150, 300, 6)) + ((300, 3200), (305, 0)):
    vill.data.energy = e; vill.data.keyframe_insert("energy", frame=f)
kit.shockwave((CK1[0], 3.0, 0.05), 140, col="red", r=4.0)   # the clock lands

# ------------------------------------------------------------------ BUDDY
kit.hero_lights(hero=(-1.0, 1.2, 1.5))
kit.area("phone_key", Vector((2.1, -2.0, 5.0)), Vector((2.1, 1.2, 1.8)), 700, "CFE0FF", 1.5)
b = Buddy(loc=(-1.0, 1.2, 0), shades=True)
b.mood("happy", 1)
b.pose(1, 80, bob=1)
b.hop(84)
b.mood("grin", 82)
b.pose(80, 138, bob=1.2, point=1.0)                 # looks at the phone
b.mood("shocked", 140); b.mood("worried", 160)
b.pose(138, 200, bob=2.0)
b.pose(200, 285, bob=1.6, lean=-0.6)                # tempted by the offer
b.mood("sad", 245)
b.mood("determined", 288)
b.pose(285, 345, bob=0.6)
b.mood("happy", 346)
b.pose(345, 455, bob=1.2)
b.mood("smug", 440)
b.pose(455, 505, bob=1.0)
b.mood("shocked", 506); b.mood("grin", 518)
b.hop(508)
b.pose(505, 590, bob=1, cheer=1.0)
b.mood("smug", 592)
b.shades_on(592)
b.pose(590, 645, bob=1)
b.mood("wink", 655)
b.pose(645, FRAMES, bob=1, wave=0.0)
b.finish(FRAMES)

# the phone fund: 12 coins, one for each salary day (₹2,000 each, in true proportion)
kit.tower(0.95, 0.9, MONTHS, r=0.55, grow=(355, 445))

# reveal: the phone is bought, paid in full
for f, dz in ((505, 0.0), (514, -0.1), (522, 1.4), (536, 1.9), (560, 1.6), (575, 1.8), (590, 1.6), (606, 0.0)):
    kit.key(phone, "location", f, (PH[0] - (0.9 if 520 < f < 600 else 0.0), PH[1], 0.9 + dz))
kit.key(phone, "rotation_euler", 505, (0, 0, 0.0)); kit.key(phone, "rotation_euler", 560, (0, 0, math.tau))
kit.key(phone, "rotation_euler", 606, (0, 0, math.tau + 0.0))
kit.key(phone, "rotation_euler", 700, (0, 0, math.tau + 0.1))
kit.confetti((0.4, 1.2, 2.2), 517)
kit.rays((0.4, 6, 3.0), 517, 590)
kit.shockwave((-1.0, 1.2, 0.05), 508)
kit.shockwave((-1.0, 1.2, 0.05), 592, r=3.2)

# ------------------------------------------------------------------ CAMERA
rig = kit.camera(pos=(0, -9.8, 2.2), look=(0.4, 1.2, 3.6), focus=(0.2, 1.2, 1.5), fstop=1.4)
cam, tgt, _ = rig
bpy.context.scene.frame_set(1)
cam0, tgt0 = cam.location.copy(), tgt.location.copy()
after = kit.intro(rig, hero=(-1.0, 1.2, 1.5))
kit.move(rig, "hold", after, 80)
kit.move(rig, "push_in", 80, 138, 0.5)
kit.punch(rig, 140, 1.2)
kit.move(rig, "drift", 152, 200, 0.8)
kit.move(rig, "push_in", 200, 285, 0.35)
kit.punch(rig, 288, 1.0)
kit.move(rig, "pull_back", 296, 345, 0.45)
kit.move(rig, "drift", 345, 450, 1.0)
kit.move(rig, "rise", 450, 505, 0.35)
kit.punch(rig, 508, 1.3)
kit.move(rig, "push_in", 516, 590, 0.45)
kit.punch(rig, 592, 1.0)
kit.move(rig, "pull_back", 598, 645, 0.5)
# loop ending: glide back to the pose of the very first frame
bpy.context.scene.frame_set(645)
for o, base in ((cam, cam0 - (tgt0 - cam0) * 0.2), (tgt, tgt0)):
    kit.key(o, "location", 645, o.location.copy())
    kit.key(o, "location", FRAMES, base)

# ------------------------------------------------------------------ TEXT (every string is in meta.json)
ov = Overlay(S)
# hook
ov.text("THIS DIWALI…", "line", 1, 84, y=0.14)
ov.text("₹24,000 PHONE.", "line", 5, 84, y=0.22, hi="₹24,000", pop="slam")
ov.text("ZERO EMIs?", "line", 9, 84, y=0.30, hi="EMIs", pop="slam")
# he wants it
ov.text("BUDDY WANTS", "line", 84, 140, y=0.15)
ov.text("THAT PHONE.", "line", 90, 140, y=0.23, hi="PHONE")
# the villain
ov.text("BUT THE FLASH", "line", 140, 202, y=0.13, pop="slam")
ov.text("SALE ENDS", "line", 146, 202, y=0.21, hi="SALE", pop="slam")
ov.text("TONIGHT.", "line", 152, 202, y=0.29, pop="slam")
# the offer
ov.text("PHONE ON 12 EMIs:", "label", 202, 287, y=0.15)
ov.text("₹2,000", "hero", 208, 287, y=0.25)
ov.text("a month from his salary", "small", 222, 287, y=0.345)
ov.text("EMI = monthly instalment", "small", 232, 287, y=0.39)
# the choice
ov.text("ONE CHOICE.", "line", 287, 342, y=0.19, hi="CHOICE", pop="slam")
# the winning move
ov.text("EVERY SALARY DAY:", "label", 342, 452, y=0.12)
ov.text("₹2,000 INTO", "line", 346, 452, y=0.19, hi="₹2,000")
ov.text("THE PHONE FUND", "line", 354, 452, y=0.27)
# time jump
ov.text("12 MONTHS", "line", 452, 507, y=0.15, pop="slam")
ov.text("LATER…", "line", 458, 507, y=0.23, pop="slam")
# payoff
ov.text("12 × ₹2,000 =", "label", 507, 592, y=0.15)
ov.text("₹24,000", "hero", 511, 592, y=0.25, hi="₹24,000")
ov.text("PAID IN FULL. ZERO EMIs.", "small", 530, 592, y=0.34)
# title drop
ov.text("THE PHONE FUND", "line", 592, 647, y=0.17, hi="FUND", pop="slam")
ov.text("COMING SOON TO", "label", 600, 647, y=0.27)
ov.text("YOUR BANK ACCOUNT", "label", 606, 647, y=0.33)
# the question
ov.text("WHICH MOVIE", "line", 647, FRAMES, y=0.13, pop="slam")
ov.text("HAVE YOU LIVED?", "line", 652, FRAMES, y=0.21, hi="LIVED?", pop="slam")
ov.text("FLASH SALE", "tag_a", 662, FRAMES, x=-0.25, maxw=0.4)
ov.text("PHONE FUND", "tag_b", 662, FRAMES, x=0.25, maxw=0.4)
ov.text("FOLLOW RXT FOR BETTER", "label", 676, FRAMES, y=0.47)
ov.text("FINANCIAL HEALTH", "label", 676, FRAMES, y=0.52)

render.run(S, ov, render.cli())
