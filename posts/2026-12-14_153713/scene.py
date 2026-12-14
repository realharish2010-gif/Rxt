"""Coin Noir: "MYTH: a PIN gets you paid." Scam exposed.

Buddy sells his old cycle for ₹4,000. A smooth 'buyer' says: approve my request and enter your PIN
to receive the money, and hurry. Buddy spots two red flags (the request says PAY, and the rush),
says 'come collect it', and the buyer, lurking in the lane outside, is caught in the floodlight.

Two places: the lock-up garage (Buddy, the cycle, the phone) and the rain-soaked lane outside it
(the buyer under a lamp, the shuttered chai stall, the garage's shutter front with a floodlight).
Run through the pipeline:
    python reels_blender.py run <folder> -- --start 1 --end 40 --out frames
Everything is keyframed from a fixed seed, so any frame renders the same on any machine.
"""
import os, sys, math, random
SKILL = os.environ.get("STYLE_SKILL", os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, SKILL)
import bpy
from mathutils import Vector
import kit, noir, render, film
from buddy import Buddy
from typography import Overlay, inr

FRAMES = 720                      # round(24.0 * 30)
F = film.Director.frame           # seconds -> frame (1-based)

# the only amount in the Reel, written the Indian way and checked in code
assert inr(4000) == "₹4,000"

kit.reset(seed=57)
S = render.setup(frames=FRAMES, res=(720, 1280))   # the smallest allowed size, for the whole Reel: keeps a frame near the time budget
S.render.use_motion_blur = False          # keeps a frame inside the time budget (same for the whole Reel)
noir.look()
B = noir.B
D = film.Director(S, FRAMES)


# ---------------------------------------------------------------- helpers
def spot(name, loc, target, energy, size_deg=50, blend=0.25, col=(1, 0.95, 0.85), soft=0.05):
    l = bpy.data.lights.new(name, "SPOT"); l.energy = energy; l.color = col
    l.spot_size = math.radians(size_deg); l.spot_blend = blend; l.shadow_soft_size = soft
    o = bpy.data.objects.new(name, l); bpy.context.scene.collection.objects.link(o)
    o.location = loc; kit.aim(o, target)
    return o


def point(name, loc, energy, col=(1, 0.95, 0.88), soft=0.08):
    l = bpy.data.lights.new(name, "POINT"); l.energy = energy; l.color = col; l.shadow_soft_size = soft
    o = bpy.data.objects.new(name, l); bpy.context.scene.collection.objects.link(o)
    o.location = loc
    return o


def key_energy(o, pairs):
    for f, e in pairs:
        o.data.energy = e; o.data.keyframe_insert("energy", frame=f)


def rod(p0, p1, r, m, v=6):
    """A thin round rod between two points (batched)."""
    a, b = Vector(p0), Vector(p1)
    d = b - a
    q = Vector((0, 0, 1)).rotation_difference(d.normalized())
    B.cyl((a + b) / 2, r, d.length, m, v, rot=q.to_euler())


def tyre(loc, major, minor, m, rot=(math.pi / 2, 0, 0), seg=28):
    bpy.ops.mesh.primitive_torus_add(major_radius=major, minor_radius=minor, major_segments=seg, minor_segments=8,
                                     location=loc, rotation=rot)
    o = bpy.context.object
    o.data.materials.append(m)
    for p in o.data.polygons:
        p.use_smooth = True
    return o


# ---------------------------------------------------------------- shared materials (all grey: only gold keeps colour)
plaster = kit.mat("6C6A66", 0.9, bump=0.25, scale=14)
panel_m = kit.mat("2F2E2D", 0.55, bump=0.2, scale=30)
wood_m = kit.mat("4A4949", 0.45, bump=0.2, scale=30)
metal_d = kit.mat("1F2124", 0.4, 0.7, bump=0.3, scale=40)
metal_m = kit.mat("4A4D52", 0.35, 0.8, bump=0.2, scale=40)
steel = kit.mat("8E949C", 0.3, 0.9)
paper = kit.mat("D2D1CC", 0.85)
black = kit.mat("0B0B0D", 0.6)
rubber = kit.mat("0F0F11", 0.8, bump=0.3, scale=60)
stone = kit.mat("77746F", 0.8, bump=0.5, scale=30)
white_glow = kit.glow("EEF3FA", 30)
cool_glow = kit.glow("DCE6F5", 2.4)


# ---------------------------------------------------------------- the two characters: one function each, identical everywhere
SC = 0.55


def add_phone(b, glow=2.6, power=9):
    phone_m = kit.mat("0E0F12", 0.3, 0.4)
    ph = kit.cube((0.06, -0.14, -0.66), (0.22, 0.04, 0.38), phone_m, bev=0.01); ph.parent = b.arms[1]
    sc = kit.cube((0.06, -0.165, -0.66), (0.19, 0.004, 0.33), kit.glow("DDE8F5", glow)); sc.parent = b.arms[1]
    pl = point("phone", (0, 0, 0), power, (0.85, 0.92, 1.0), 0.05); pl.parent = b.arms[1]; pl.location = (0.06, -0.45, -0.66)
    b.phone, b.screen, b.phone_light = ph, sc, pl


def hero(loc, rz=0.0, seed=3):
    """Buddy: the gold coin in a fedora, phone in his right glove. Same arguments in every place."""
    b = Buddy(loc=loc, scale=SC, rz=rz, seed=seed)
    felt = kit.mat("202022", 0.8, bump=0.2, scale=50)
    band = kit.mat("0B0B0C", 0.5)
    hat = kit.empty((0, 0, 0.78), "fedora"); hat.parent = b.root
    hat.rotation_euler.x = 0.2
    kit.cyl((0, 0, 0), 1.0, 0.05, felt, 28, smooth=True).parent = hat
    kit.ball((0, 0, 0.04), (0.56, 0.6, 0.34), felt, 20).parent = hat
    kit.cyl((0, 0, 0.07), 0.585, 0.12, band, 24, smooth=True).parent = hat
    kit.ball((0, -0.1, 0.3), (0.3, 0.46, 0.08), felt, 12).parent = hat
    add_phone(b)
    return b


def buyer(loc, rz=0.0, seed=8):
    """The smooth 'buyer': a silver coin in dark shades and a flat cap, a phone in his glove."""
    b = Buddy(loc=loc, metal="silver", shades=True, scale=SC, rz=rz, seed=seed)
    cap_m = kit.mat("1C1C1F", 0.85, bump=0.3, scale=60)
    cap = kit.empty((0, 0, 0.72), "cap"); cap.parent = b.root
    cap.rotation_euler.x = 0.18
    kit.ball((0, 0, 0.0), (0.74, 0.62, 0.36), cap_m, 18).parent = cap                 # soft flat crown
    kit.cube((0, -0.5, -0.12), (0.62, 0.34, 0.05), cap_m).parent = cap               # the short peak
    kit.cyl((0, 0, -0.08), 0.76, 0.1, black, 20, smooth=True).parent = cap           # band
    add_phone(b, glow=2.8, power=14)
    return b


def phone_arm(b, f0, f1, rx=-1.25, ry=0.3, jab=0.0, rate=0.9):
    """Holds the phone out in front of the character, screen tilted up (it lights the face from below).
    jab > 0 makes it a quick impatient poke. Re-keys the right arm on every frame of f0..f1."""
    for f in range(f0, f1 + 1):
        wob = math.sin(f * rate) * jab
        kit.key(b.arms[1], "rotation_euler", f, (rx + wob, ry + wob * 0.3, 0))


# =====================================================================================
# PLACE 1: THE GARAGE (a mechanic's lock-up at night: Buddy, the old cycle, the phone)
# =====================================================================================
GX0, GX1, GY0, GY1, GH = -3.1, 3.1, -3.4, 3.6, 2.8


def cycle(cx, cy):
    """An old roadster cycle standing along x, side to the camera. Dull greys only."""
    R = 0.36
    frame_m = kit.mat("3A3C40", 0.3, 0.7, bump=0.2, scale=60)
    rim_m = kit.mat("A8ADB4", 0.25, 0.9)
    seat_m = kit.mat("1B1B1D", 0.6, bump=0.3, scale=70)
    for sx in (-1, 1):
        wx = cx + sx * 0.46
        tyre((wx, cy, R), R - 0.03, 0.034, rubber)
        tyre((wx, cy, R), R - 0.075, 0.009, rim_m)
        B.cyl((wx, cy, R), 0.035, 0.1, steel, 10, rot=(math.pi / 2, 0, 0))
        for k in range(12):
            th = k * math.pi / 12
            B.box((wx, cy, R), (2 * (R - 0.075), 0.004, 0.004), steel, rot=(0, th, 0))
    P = lambda u, z, y=0.0: (cx + u, cy + y, z)
    for a, b_ in (((0.0, 0.3), (-0.13, 0.9)), ((0.0, 0.3), (0.38, 0.7)), ((-0.1, 0.84), (0.37, 0.83))):
        rod(P(*a), P(*b_), 0.014, frame_m)                                   # seat tube, down tube, top tube
    for y in (-0.05, 0.05):
        rod(P(0.0, 0.3, y), P(-0.46, R, y), 0.011, frame_m)                  # chain stays
        rod(P(-0.12, 0.8, y), P(-0.46, R, y), 0.011, frame_m)                # seat stays
        rod(P(0.38, 0.7, y), P(0.46, R, y), 0.012, frame_m)                  # the fork
    rod(P(0.38, 0.7), P(0.35, 1.0), 0.012, frame_m)                          # steering column
    B.box(P(0.34, 1.0), (0.03, 0.58, 0.03), frame_m)                         # handlebar
    for sy in (-0.3, 0.3):
        B.box(P(0.30, 0.99, sy), (0.1, 0.035, 0.035), rubber)                # grips
    B.box(P(-0.15, 0.93), (0.3, 0.14, 0.06), seat_m)                         # saddle
    B.cyl(P(-0.14, 0.88), 0.012, 0.1, frame_m, 6)
    B.box(P(-0.5, 0.64), (0.34, 0.18, 0.02), frame_m)                        # carrier
    B.box(P(0.0, 0.3), (0.2, 0.012, 0.012), steel, rot=(0, 0.6, 0))          # crank
    B.box(P(0.1, 0.22, -0.1), (0.1, 0.07, 0.015), rubber)                    # pedal
    B.cyl(P(0.0, 0.3), 0.075, 0.012, steel, 16, rot=(math.pi / 2, 0, 0))     # chainring
    B.cyl(P(0.4, 1.04, 0.08), 0.03, 0.03, steel, 10)                         # bell
    B.box(P(0.36, 0.9, 0.12), (0.07, 0.008, 0.11), paper, rz=0.25)           # a blank paper tag tied to the bar
    B.box(P(-0.46, 0.2, -0.13), (0.03, 0.03, 0.4), frame_m, rot=(0.0, 0, 0))  # rear stand legs
    B.box(P(-0.46, 0.2, 0.13), (0.03, 0.03, 0.4), frame_m)


with D.place("garage", exposure=-0.15, bounds=((GX0, GY0, 0.05), (GX1, GY1, GH))):
    kit.night_sky(top="05060A", mid="0A0C10", horizon="14161B", strength=0.4, light=0.05)
    floor_g = noir.wet_ground("22232A", puddles=0.35, cobble=False)
    kit.plane((0, 0.1, 0), (6.4, 7.4), floor_g)
    ceil = kit.plane((0, 0.1, GH), (6.4, 7.4), plaster, rot=(math.pi, 0, 0)); ceil.visible_shadow = False
    beam_m = kit.mat("151516", 0.85, bump=0.3, scale=40)
    for k in range(7):                                                        # roof beams (dark, so they frame the top without glaring)
        B.box((0, -3.0 + k * 1.0, GH - 0.1), (6.4, 0.16, 0.2), beam_m)
    gbrk = noir.brick("7A736C", mortar="2A2724", scale=0.8, wet=0.1, side="y")
    kit.cube((0, 3.75, 1.4), (6.6, 0.3, GH), gbrk)                            # back wall
    kit.cube((0, GY0 - 0.15, 1.4), (6.6, 0.3, GH), plaster)                   # front wall (behind the camera)
    # left wall: corrugated iron
    kit.cube((-3.25, 0.1, 1.4), (0.3, 7.4, GH), metal_d)
    for k in range(37):
        yk = GY0 + 0.1 + k * 0.19
        B.box((GX0 + 0.02 + (0.05 if k % 2 else 0), yk, 1.4), (0.06, 0.1, GH), metal_m)
    # right wall: block, with the shutter opening (y -1.0 .. 2.2, up to z 2.3), shutter raised half way
    for (cy_, ln) in ((-2.2, 2.4), (2.9, 1.4)):
        kit.cube((3.25, cy_, 1.4), (0.3, ln, GH), plaster)
    kit.cube((3.25, 0.6, 2.55), (0.3, 3.2, 0.5), plaster)                     # lintel block
    B.box((3.05, 0.6, 2.32), (0.2, 3.4, 0.08), stone)
    for sy in (-1.05, 2.25):
        B.box((3.0, sy, 1.15), (0.1, 0.12, 2.3), metal_d)                     # shutter guide rails
    for k in range(15):                                                       # shutter slats, rolled up high (physical: throws stripes)
        B.box((3.0, 0.6, 1.1 + k * 0.082), (0.06, 3.2, 0.05), metal_m, rot=(0.0, 0, 0))
    B.cyl((3.0, 0.6, 2.38), 0.12, 3.2, metal_d, 14, rot=(math.pi / 2, 0, 0))  # the roller drum
    B.box((3.0, 0.6, 1.05), (0.1, 3.2, 0.06), steel)                          # the bottom bar with a handle
    B.box((2.95, 0.6, 1.0), (0.04, 0.4, 0.04), black)
    kit.plane((7.5, 0.6, 1.0), (7.0, 3.0), kit.glow("C9D6E6", 0.9), rot=(0, -math.pi / 2, 0))   # the street beyond the gap
    # the back wall: a pegboard of tools, shelves, a hanging calendar-less poster of nothing
    B.box((-1.7, 3.55, 1.5), (2.4, 0.04, 1.3), panel_m)
    for kx in range(10):
        for kz in range(5):
            B.cyl((-2.8 + kx * 0.24, 3.52, 1.0 + kz * 0.25), 0.012, 0.01, black, 6, rot=(math.pi / 2, 0, 0))
    for i, (tx, tz, ln, ang) in enumerate(((-2.8, 1.8, 0.32, 0.3), (-2.45, 1.75, 0.3, -0.2), (-2.1, 1.85, 0.34, 0.1),
                                          (-1.7, 1.7, 0.4, 0.0), (-1.3, 1.8, 0.28, 0.35), (-0.95, 1.7, 0.36, -0.1))):
        rod((tx, 3.5, tz), (tx + math.sin(ang) * ln, 3.5, tz - math.cos(ang) * ln), 0.012, steel)    # spanners
        B.cyl((tx, 3.5, tz), 0.04, 0.02, steel, 10, rot=(math.pi / 2, 0, 0))
    B.box((-2.6, 3.5, 1.35), (0.08, 0.03, 0.3), wood_m); B.box((-2.6, 3.5, 1.5), (0.22, 0.03, 0.08), metal_d)   # hammer
    B.box((-1.6, 3.5, 1.3), (0.5, 0.01, 0.12), steel, rot=(0, 0.1, 0))                                         # a saw
    for sx_ in (-2.7, -1.4):
        for sz in (1.45, 1.7):
            B.box((sx_, 3.5, sz), (0.06, 0.04, 0.2), metal_m, rz=0.2)
    shelf_y, shelf_z = 3.4, 2.15
    B.box((0.5, shelf_y, shelf_z), (2.2, 0.4, 0.05), wood_m)                  # shelf with oil cans
    for k in range(7):
        B.cyl((-0.35 + k * 0.28, shelf_y, shelf_z + 0.15), 0.07, 0.25, steel if k % 2 else metal_d, 12)
        B.cyl((-0.35 + k * 0.28, shelf_y, shelf_z + 0.29), 0.03, 0.04, black, 8)
    B.box((1.9, 3.4, 1.5), (1.3, 0.4, 0.05), wood_m)                          # second shelf: boxes and a battery
    for k in range(4):
        B.box((1.5 + k * 0.28, 3.4, 1.65), (0.22, 0.26, 0.24), panel_m, rz=0.1 * k)
    for z in (0.12, 0.34, 0.56):                                              # hanging tyres on a hook rail
        tyre((2.35, 3.35, z + 0.05), 0.33, 0.07, rubber, rot=(0, 0, 0), seg=24)
    B.box((2.35, 3.52, 1.2), (0.06, 0.06, 2.4), metal_d)
    # workbench on the left with a vice, tools, a lamp, a radio-less tin, jerrycan under it
    B.box((-2.45, 0.9, 0.9), (0.8, 2.8, 0.07), wood_m, bev=0.01)
    for sy in (-0.35, 2.15):
        for sx_ in (-2.75, -2.15):
            B.box((sx_, sy, 0.43), (0.07, 0.07, 0.86), metal_d)
    B.box((-2.45, 0.9, 0.3), (0.7, 2.6, 0.05), wood_m)                        # lower shelf
    B.box((-2.6, 2.0, 1.02), (0.22, 0.2, 0.18), metal_d)                      # vice
    B.box((-2.6, 2.0, 1.15), (0.28, 0.1, 0.06), steel)
    B.cyl((-2.45, 2.0, 1.12), 0.012, 0.3, steel, 6, rot=(0, math.pi / 2, 0))
    for k in range(5):                                                        # spanners, a rag, a tin of grease
        B.box((-2.4, 0.2 + k * 0.17, 0.945), (0.28, 0.025, 0.012), steel, rz=0.4 * k - 0.6)
    B.box((-2.5, 1.1, 0.95), (0.3, 0.26, 0.04), kit.mat("5A5B5E", 0.95, bump=0.7, scale=90), rz=0.3)
    B.cyl((-2.35, 1.5, 0.99), 0.07, 0.1, steel, 14)
    B.cyl((-2.3, -0.15, 0.98), 0.07, 0.08, metal_d, 14)
    B.box((-2.45, 0.35, 0.45), (0.4, 0.24, 0.3), metal_m)                    # a toolbox under the bench
    B.cyl((-2.6, 2.4, 0.32), 0.2, 0.62, kit.mat("2B2D31", 0.35, 0.7, bump=0.4, scale=18), 16, smooth=True)   # oil drum
    # floor clutter: an oil stain, cardboard, rag, a puncture-test tub, a jerrycan, a spare wheel
    B.cyl((-0.3, 2.4, 0.01), 0.35, 0.01, black, 18)
    for k in range(3):
        B.box((0.6 + k * 0.06, 2.9, 0.012 + k * 0.012), (0.8, 0.6, 0.01), kit.mat("55524D", 0.9, bump=0.5, scale=25), rz=0.3 * k)
    B.box((-1.0, -2.3, 0.2), (0.28, 0.14, 0.4), metal_m); B.box((-1.0, -2.3, 0.43), (0.12, 0.05, 0.05), metal_d)   # jerrycan
    tyre((2.4, -1.6, 0.12), 0.3, 0.07, rubber, rot=(0.0, 0, 0), seg=24)
    B.cyl((2.4, 1.8, 0.2), 0.45, 0.4, kit.mat("1C1D20", 0.6, bump=0.3, scale=20), 18, smooth=True)    # a wash tub
    # bare bulb on a cord, a work lamp on the bench
    B.cyl((-0.2, 0.9, 2.55), 0.008, 0.5, black, 6)
    kit.ball((-0.2, 0.9, 2.28), 0.07, white_glow, 12)
    cycle(-0.7, 1.5)
    B.flush("garage")
    # lights: the bulb, cold light under the shutter (hard stripes), a rim and a low fill on Buddy, the phone glow
    blind = spot("shutter_gap", (6.5, 0.6, 1.6), (-0.8, 0.9, 0.3), 11000, 30, 0.05, (0.9, 0.95, 1.0), 0.02)
    key_energy(blind, [(1, 5000), (3, 12000), (4, 2500), (6, 11000), (8, 4500), (10, 11000)])         # a lamp clicking on in the first frames
    point("bulb", (-0.2, 0.9, 2.28), 120, (0.95, 0.96, 1.0), 0.06)
    spot("cycle_rim", (0.9, 3.0, 2.3), (-1.2, 1.9, 0.5), 520, 50, 0.4, (0.9, 0.95, 1.0), 0.05)
    noir.lights(hero=(0.7, 0.8, 1.0), power=0.4)
    kit.area("wall_wash", (0.5, 0.4, 2.7), (0.2, 3.6, 1.2), 420, "C9D6E6", 3.0)     # cold wash on the back wall so the bricks, shelf and pegboard read
    bG =hero((0.75, 0.9, 0), rz=0.3)
    bG.pose(1, FRAMES, bob=0.5)
    phone_arm(bG, 1, FRAMES, rx=-1.25, ry=0.3, jab=0.04, rate=0.5)
    for f, m in ((1, "bored"), (F(2.1), "happy"), (F(3.8), "smug"), (F(6.6), "determined"), (F(9.45), "worried"),
                 (F(10.4), "shocked"), (F(11.3), "determined"), (F(13.7), "smug"), (F(18.1), "wink"), (F(19.4), "smug")):
        bG.mood(m, f)
    bG.finish(FRAMES)
    # the phone buzzes with each message and flares when the PAY request shows
    key_energy(bG.phone_light, [(1, 9), (F(3.8) - 1, 9), (F(3.8), 70), (F(3.8) + 4, 14), (F(6.5) - 1, 14), (F(6.5), 60), (F(6.5) + 4, 14),
                                (F(9.4), 80), (F(9.4) + 6, 20), (F(9.45) + 30, 46), (F(11.5), 12), (FRAMES, 9)])


# =====================================================================================
# PLACE 2: THE LANE (rain, brick, a lamp post, a shuttered chai stall, the garage front and its floodlight)
# =====================================================================================
LB = (-3.5, -9, 0.1), (3.5, 60, 14)
with D.place("lane", exposure=0.2, bounds=LB):
    kit.night_sky(top="05060A", mid="10131A", horizon="2A2E36", strength=0.7, light=0.2)
    _rain = noir.rain; noir.rain = lambda *a, **k: None      # the alley's own rain is dropped: a lighter sheet count below keeps frames fast
    noir.alley(frames=FRAMES, depth=26, width=7.0, lamps=1, blinds=False, clutter=0.5, rake=1.1)
    noir.rain = _rain
    noir.rain(FRAMES, sheets=2, n=400, area=(10, 26))
    kit.plane((0, 3.0, 0.006), (7.4, 12), noir.wet_ground("16171A", puddles=0.08, cobble=False))   # damp concrete over the stage: few mirror puddles, so no clone reflections
    LX, LY = 0.0, 4.0                                        # where the buyer lurks
    # the garage front on the right-hand wall (its shutter half raised: the lit gap is the way in)
    for sy in (0.25, 3.55):
        B.box((3.9, sy, 1.25), (0.2, 0.3, 2.5), stone)
    B.box((3.9, 1.9, 2.6), (0.2, 3.6, 0.28), stone)
    B.box((3.93, 1.9, 0.02), (0.3, 3.4, 0.05), stone)                       # step
    B.box((3.97, 1.9, 0.55), (0.06, 3.0, 1.1), kit.mat("050506", 0.5))     # the dark gap under the shutter
    B.box((3.96, 1.9, 0.5), (0.02, 2.7, 0.9), kit.glow("DCE6F5", 0.35))    # a faint light from inside
    for k in range(15):
        B.box((3.88, 1.9, 1.1 + k * 0.082), (0.06, 3.0, 0.05), metal_m)    # the raised shutter slats
    for sy in (0.45, 3.35):
        B.box((3.88, sy, 1.2), (0.1, 0.1, 2.3), metal_d)
    B.box((3.85, 1.9, 1.05), (0.08, 3.0, 0.06), steel)                       # bottom bar
    B.box((3.85, 1.9, 2.5), (0.12, 3.0, 0.05), metal_d)
    # floodlight bracket above the shutter (dark until the catch)
    B.box((3.7, 1.9, 2.95), (0.5, 0.06, 0.05), metal_d)
    B.box((3.55, 1.9, 2.9), (0.24, 0.34, 0.14), metal_d)
    # a shuttered chai stall on the left: counter, plank shutter, awning on posts, hanging glasses, three stools, kettle
    CX0, CY0 = -3.0, 2.2
    B.box((CX0, CY0 + 1.0, 0.5), (1.1, 2.0, 1.0), wood_m)                    # counter body
    B.box((CX0, CY0 + 1.0, 1.02), (1.2, 2.1, 0.06), kit.mat("3A3B3D", 0.4, bump=0.3, scale=30))
    for k in range(9):
        B.box((CX0 + 0.56, CY0 + 0.15 + k * 0.22, 0.5), (0.02, 0.2, 0.95), kit.mat("2A2928", 0.7, bump=0.5, scale=40))   # plank shutter
    for sy in (-0.1, 2.1):
        B.box((CX0 + 0.45, CY0 + sy + 0.1, 1.5), (0.06, 0.06, 3.0), metal_d)  # awning posts
    B.box((CX0 + 0.9, CY0 + 1.0, 3.05), (1.5, 2.5, 0.05), kit.mat("3E3F42", 0.6, bump=0.5, scale=40), rot=(0, 0.25, 0))   # the awning sheet
    for k in range(7):
        B.box((CX0 + 0.62, CY0 + 0.3 + k * 0.28, 1.12), (0.05, 0.05, 0.12), kit.mat("B8B8B4", 0.1, 0.1))                  # glasses on the rail
    kit.ball((CX0 - 0.1, CY0 + 0.6, 1.2), (0.2, 0.2, 0.17), steel, 14)                                                   # kettle
    B.cyl((CX0 - 0.1, CY0 + 0.6, 1.4), 0.02, 0.1, black, 8)
    B.cyl((CX0 + 0.1, CY0 + 1.5, 1.12), 0.1, 0.18, metal_d, 12)
    for k in range(3):
        B.cyl((CX0 + 1.4 + (k % 2) * 0.1, CY0 + 0.3 + k * 0.55, 0.2), 0.16, 0.4, kit.mat("3B3C3E", 0.7, bump=0.3, scale=30), 14)
    B.box((CX0 + 0.6, CY0 + 2.15, 1.7), (0.02, 0.2, 0.28), paper)               # a blank card on the post
    # the lamp post where the buyer lurks: a pole, an arm, a caged lamp throwing a hard cone onto him
    B.cyl((LX - 1.0, LY + 0.5, 1.7), 0.05, 3.4, metal_d, 10)
    B.box((LX - 0.65, LY + 0.5, 3.4), (0.7, 0.05, 0.05), metal_d)
    B.cyl((LX - 1.0, LY + 0.5, 0.12), 0.1, 0.24, metal_d, 12)
    lamp_ball = kit.ball((LX - 0.3, LY + 0.5, 3.3), 0.14, white_glow, 12)
    B.box((LX - 0.3, LY + 0.5, 3.47), (0.3, 0.3, 0.05), metal_d)
    # a parked scooter-shaped shadow, bins, crates and puddle shine come from the alley set
    B.box((1.6, 5.8, 0.4), (0.5, 0.9, 0.8), kit.mat("55524D", 0.85, bump=0.7, scale=10), rz=0.2)
    B.box((2.1, 5.2, 0.3), (0.7, 0.5, 0.6), kit.mat("3D3B38", 0.85, bump=0.7, scale=10), rz=-0.1)
    B.flush("lane")
    # lights: the lamp's cone on the buyer, a cold rim, and the floodlight that clicks on at the catch
    spot("lane_cone", (LX - 0.3, LY + 0.5, 3.3), (LX, LY, 0.7), 3600, 52, 0.3, (1, 0.93, 0.8), 0.05)
    flood = spot("flood", (3.45, 1.9, 2.9), (LX + 0.1, LY, 0.75), 9000, 48, 0.12, (1, 0.97, 0.92), 0.04)
    f_hit = F(15.3)
    key_energy(flood, [(1, 0), (f_hit - 1, 0), (f_hit, 30000), (f_hit + 3, 12000), (f_hit + 8, 9000), (FRAMES, 9000)])
    kit.show_between(kit.ball((3.4, 1.9, 2.9), 0.12, white_glow, 12), f_hit)         # the floodlight's glowing lens appears with the light
    noir.lights(hero=(LX + 0.8, LY - 0.6, 1.0), power=0.3)
    bB = buyer((LX, LY, 0), rz=0.0)
    bB.pose(1, F(6.4), bob=0.6)
    bB.pose(F(6.4), F(9.4), bob=0.9, lean=0.2)                           # the pitch: smooth, leaning in
    bB.pose(F(9.4), F(11.5), bob=0.6)
    bB.pose(F(11.5), F(15.2), bob=1.6, lean=-0.3)                        # the rush: jabbing the phone
    bB.pose(F(15.2), FRAMES, bob=0.1)                                    # frozen in the light
    phone_arm(bB, 1, F(11.5) - 1, rx=-1.3, ry=0.25, jab=0.05, rate=0.7)  # typing
    phone_arm(bB, F(11.5), F(15.2), rx=-1.1, ry=0.25, jab=0.28, rate=1.1)   # jabbing the phone: hurry
    phone_arm(bB, F(15.2) + 1, FRAMES, rx=-1.45, ry=0.2, jab=0.03, rate=0.4)   # frozen, phone still open
    for f, m in ((1, "smug"), (F(6.5), "wink"), (F(8.2), "smug"), (F(11.5), "determined"), (F(15.3), "shocked")):
        bB.mood(m, f)
    bB.finish(FRAMES)
    # at the catch he turns into the floodlight, the shades drop off, the phone flares
    kit.key(bB.g, "rotation_euler", F(15.2), (0, 0, 0.0))
    kit.key(bB.g, "rotation_euler", F(15.2) + 7, (0, 0, 0.5))
    for df, z in ((0, 0.26), (3, 0.0), (6, -1.2), (9, -2.6)):
        kit.key(bB.shades, "location", f_hit + df, (0, -0.24, z))
    kit.show_between(bB.shades, 1, f_hit + 10)
    key_energy(bB.phone_light, [(1, 14), (F(3.8) - 1, 8), (F(3.8), 70), (F(3.8) + 4, 16), (F(6.5), 40), (F(6.5) + 4, 16), (F(11.5), 50),
                                (F(11.5) + 4, 16), (F(12.2), 50), (F(12.2) + 4, 16), (F(12.9), 50), (F(12.9) + 4, 16), (f_hit, 40), (FRAMES, 40)])
    # Buddy steps out of the garage into the lane at the catch (the same hero, same arguments)
    bL = hero((1.9, 2.5, 0), rz=-0.9)
    bL.enter = F(15.2)
    bL.pose(1, FRAMES, bob=0.5)
    phone_arm(bL, 1, FRAMES, rx=-1.4, ry=0.1, jab=0.03, rate=0.5)      # holds his phone out: the PAY request is still open
    bL.mood("determined", 1); bL.mood("smug", f_hit + 12)
    bL.finish(FRAMES)


# ---------------------------------------------------------------- the shot list (cuts on the beats of the voice)
D.shot(0.0, 2.1, "garage", bG, size="full", angle="eye", move="dolly_in", frame="right", yaw=-35,
       note="hook: Buddy alone with the old cycle and his phone, the shutter stripes on the floor")
D.shot(2.1, 3.8, "garage", bG, size="medium", angle="eye", move="dolly_in", amount=0.6, pos=(0.15, -1.3, 0.75), look=(0.3, 1.4, 0.7), lens=21,
       note="Buddy sells his old cycle: the cycle and its paper tag beside him")
D.shot(3.8, 6.5, "lane", bB, size="wide", angle="low", move="dolly_in", yaw=18, frame="left", lens=22,
       note="a different place: the buyer under a lamp in the rain texting his offer, the garage front at the edge")
D.shot(6.5, 9.4, "lane", bB, size="close", angle="low", move="dolly_in", yaw=15,
       note="the pitch gets smoother: approve it, enter your PIN, hurry")
D.shot(9.4, 11.5, "garage", bG, size="medium", angle="eye", move="dolly_in", yaw=-20, frame="center",
       rack=[(9.75, bG.phone), (10.7, bG)],
       note="Buddy's thumb hovers over Approve, then the worried face: red flag 1, it says PAY (rack focus phone to face)")
D.shot(11.5, 13.7, "lane", bB, size="medium", angle="eye", move="arc_right", yaw=-25, frame="right",
       note="red flag 2: the buyer keeps rushing him")
D.shot(13.7, 15.3, "garage", bG, size="medium", angle="low", move="dolly_in", frame="center", yaw=22,
       note="Buddy stands up: come collect it")
D.shot(15.3, 16.7, "lane", bB, size="medium", angle="eye", move="dolly_in", roll=7, pos=(0.9, -1.2, 0.55), look=(0.9, 3.5, 1.0), lens=28,
       note="the floodlight clicks on: the buyer is caught in the act, Buddy at the garage mouth (the one dutch tilt)")
D.shot(16.7, 18.1, "lane", bB, size="close", angle="eye", move="dolly_in", amount=0.8, pos=(0.45, 1.5, 0.85), look=(0.0, 4.0, 1.4), lens=50,
       note="close on the caught buyer: shades gone, phone still open")
D.shot(18.1, 21.0, "garage", bG, size="close", angle="eye", move="arc_right", frame="center", yaw=-12,
       note="the closing question: Buddy, smug, back home")
D.shot(21.0, 24.0, "garage", bG, size="full", angle="eye", move="dolly_in", frame="right", yaw=-35,
       note="the same framing as shot 1: a loop")
D.punch(15.3, 0.8)
D.finish()


# ---------------------------------------------------------------- TEXT (every string is in meta.json)
ov = Overlay(S)
# the hook, from frame 1 (held 2.1 s)
ov.text("MYTH: a PIN", "line", 1, F(2.1), y=0.13, hi="PIN")
ov.text("gets you paid.", "line", 7, F(2.1), y=0.21, pop="slam")
# the setup
ov.text("Buddy sells his", "line", F(2.1), F(3.8), y=0.14, pop="slam")
ov.text("old cycle.", "line", F(2.3), F(3.8), y=0.22, hi="cycle.", pop="slam")
# the pitch
ov.text("A buyer texts:", "label", F(3.8), F(6.5), y=0.14)
ov.text("“₹4,000 for", "line", F(4.1), F(6.5), y=0.2, hi="₹4,000", pop="slam")
ov.text("the cycle!”", "line", F(4.6), F(6.5), y=0.28, pop="slam")
ov.text("“Approve it,", "line", F(6.5), F(9.4), y=0.14, pop="slam")
ov.text("enter your PIN.", "line", F(7.1), F(9.4), y=0.22, hi="PIN.", pop="slam")
ov.text("Hurry!”", "line", F(8.1), F(9.4), y=0.3, pop="slam")
# the red flags
ov.text("Red flag 1:", "label", F(9.4), F(11.5), y=0.14)
ov.text("“PAY ₹4,000”", "line", F(9.55), F(11.5), y=0.2, hi="PAY", pop="slam")
ov.text("Money goes OUT.", "line", F(10.2), F(11.5), y=0.28, hi="OUT.", pop="slam")
ov.text("Red flag 2:", "label", F(11.5), F(13.7), y=0.14)
ov.text("Rushing you.", "line", F(11.7), F(13.7), y=0.21, hi="Rushing", pop="slam")
# the turn and the catch
ov.text("“Come collect it.”", "line", F(13.7), F(15.4), y=0.14, hi="collect", pop="slam")
ov.text("Caught!", "line", F(15.3), F(16.9), y=0.13, hi="Caught!", pop="slam")
ov.text("TRUTH:", "label", F(15.75), F(18.1), y=0.215)
ov.text("A PIN only", "line", F(16.0), F(18.1), y=0.275, pop="slam")
ov.text("sends money.", "line", F(16.5), F(18.1), y=0.355, hi="sends", pop="slam")
# the question and the follow line (held to the end)
ov.text("Comment your", "line", F(18.1), None, y=0.14, pop="slam")
ov.text("weirdest scam", "line", F(18.5), None, y=0.22, hi="weirdest", pop="slam")
ov.text("message.", "line", F(18.9), None, y=0.3, pop="slam")
ov.text("Follow RXT for better financial health", "small", F(20.4), None, y=0.4)

render.run(S, ov, render.cli())
