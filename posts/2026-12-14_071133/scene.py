"""Coin Noir: "POV: your money keeps vanishing." A stakeout for a thief that takes the same
₹499 on the 5th of every month: a forgotten gym auto-pay.

Three places: the flat (clue: the dusty gym bag), the rooftop (the stakeout) and the closed gym
(the thief). Run through the pipeline:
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

# the only sum in the Reel, computed, never typed by hand
assert inr(499 * 12) == "₹5,988"

kit.reset(seed=41)
S = render.setup(frames=FRAMES)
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


def pop_in(obj, f_in, f_out=None, s=1.0):
    """Appears with a little overshoot (a prop landing on the desk), ending at scale s."""
    kit.show_between(obj, f_in, f_out)
    for df, k in ((0, 0.05), (4, 1.2), (8, 0.94), (11, 1.0)):
        kit.key(obj, "scale", f_in + df, (k * s, k * s, k * s))


def slats(cx, cy, z0, z1, width, step=0.085, tilt=0.75, axis="x", m=None):
    """Venetian-blind slats across an opening (physical, so the spot beyond throws stripes)."""
    z = z0
    while z < z1:
        if axis == "x":
            B.box((cx, cy, z), (width, 0.1, 0.028), m, rot=(tilt, 0, 0))
        else:
            B.box((cx, cy, z), (0.1, width, 0.028), m, rot=(0, -tilt, 0))
        z += step


# ---------------------------------------------------------------- shared materials (all grey: only gold keeps colour)
plaster = kit.mat("6C6A66", 0.9, bump=0.25, scale=14)
panel_m = kit.mat("2F2E2D", 0.55, bump=0.2, scale=30)
floor_m = kit.mat("303030", 0.3, bump=0.25, scale=8)
wood_m = kit.mat("4A4949", 0.45, bump=0.2, scale=30)
metal_d = kit.mat("1F2124", 0.4, 0.7, bump=0.3, scale=40)
steel = kit.mat("8E949C", 0.3, 0.9)
paper = kit.mat("D2D1CC", 0.85)
black = kit.mat("0B0B0D", 0.6)
glass_d = kit.mat("08090B", 0.05)
stone = kit.mat("77746F", 0.8, bump=0.5, scale=30)
canvas = kit.mat("3D3E40", 0.95, bump=0.7, scale=90)
dust = kit.mat("8C8C89", 0.98, bump=0.6, scale=120)
white_glow = kit.glow("EEF3FA", 30)


# ---------------------------------------------------------------- the hero: one function, the same detective in every place
SC = 0.55


def hero(loc, rz=0.0, seed=3):
    b = Buddy(loc=loc, scale=SC, rz=rz, seed=seed)
    felt = kit.mat("202022", 0.8, bump=0.2, scale=50)
    band = kit.mat("0B0B0C", 0.5)
    hat = kit.empty((0, 0, 0.78), "fedora"); hat.parent = b.root
    hat.rotation_euler.x = 0.2
    kit.cyl((0, 0, 0), 1.0, 0.05, felt, 28, smooth=True).parent = hat                  # wide brim
    kit.ball((0, 0, 0.04), (0.56, 0.6, 0.34), felt, 20).parent = hat                    # soft dome crown
    kit.cyl((0, 0, 0.07), 0.585, 0.12, band, 24, smooth=True).parent = hat             # hat band
    kit.ball((0, -0.1, 0.3), (0.3, 0.46, 0.08), felt, 12).parent = hat                  # the fedora pinch
    # the phone: held in the right glove, screen glowing
    phone_m = kit.mat("0E0F12", 0.3, 0.4)
    ph = kit.cube((0.06, -0.14, -0.66), (0.22, 0.04, 0.38), phone_m, bev=0.01); ph.parent = b.arms[1]
    sc = kit.cube((0.06, -0.165, -0.66), (0.19, 0.004, 0.33), kit.glow("DDE8F5", 2.6)); sc.parent = b.arms[1]
    pl = point("phone", (0, 0, 0), 9, (0.85, 0.92, 1.0), 0.05); pl.parent = b.arms[1]; pl.location = (0.06, -0.45, -0.66)
    b.phone, b.screen, b.phone_light = ph, sc, pl
    return b


# =====================================================================================
# PLACE 1: THE FLAT (a one-room flat at night: the victim's scene, and the planted clue)
# =====================================================================================
with D.place("flat", exposure=-0.55, bounds=((-2.85, -3.3, 0.05), (2.85, 3.35, 2.7))):
    kit.night_sky(top="05060A", mid="0A0C10", horizon="14161B", strength=0.4, light=0.05)
    brk = kit.mat("77746F", 0.9, bump=0.5, scale=22)          # plaster, no brick: this is a bedsit, not an office
    tile_m = kit.mat("5B5C5E", 0.2, 0.1, bump=0.1, scale=40)
    # floor, ceiling (no shadow), side walls with a dark wainscot
    kit.plane((0, 0.2, 0), (6.2, 7.4), floor_m)
    ceil = kit.plane((0, 0.2, 2.8), (6.2, 7.4), plaster, rot=(math.pi, 0, 0)); ceil.visible_shadow = False
    for sx in (-1, 1):
        kit.cube((sx * 3.15, 0.2, 1.4), (0.3, 7.4, 2.8), plaster)
        B.box((sx * 2.97, 0.2, 0.55), (0.06, 7.4, 1.1), panel_m)                       # wainscot
        B.box((sx * 2.95, 0.2, 1.12), (0.1, 7.4, 0.05), wood_m)                          # rail
    # back wall: exposed brick round a window opening (x -1.6..-0.1, z 1.0..2.3)
    kit.cube((-2.3, 3.6, 1.4), (1.4, 0.3, 2.8), brk)
    kit.cube((1.45, 3.6, 1.4), (3.1, 0.3, 2.8), brk)
    kit.cube((-0.85, 3.6, 0.5), (1.5, 0.3, 1.0), brk)
    kit.cube((-0.85, 3.6, 2.55), (1.5, 0.3, 0.5), brk)
    B.box((-0.85, 3.4, 0.98), (1.7, 0.2, 0.06), stone)                                    # sill
    B.box((-0.85, 3.4, 2.33), (1.7, 0.18, 0.08), stone)                                   # lintel
    for x in (-1.62, -0.08):
        B.box((x, 3.42, 1.65), (0.06, 0.08, 1.36), black)
    # an iron window grille (vertical bars and two cross bars): its shadow is a grid on the floor
    for k in range(14):
        B.box((-1.55 + k * 0.11, 3.52, 1.66), (0.03, 0.04, 1.3), metal_d)
    for z in (1.3, 1.95):
        B.box((-0.85, 3.52, z), (1.5, 0.04, 0.03), metal_d)
    kit.plane((-0.85, 3.47, 1.65), (1.5, 1.3), glass_d, rot=(math.pi / 2, 0, 0))             # dark window glass
    kit.plane((-0.85, 9.0, 3.0), (12, 7), kit.glow("C9D6E6", 0.3), rot=(math.pi / 2, 0, 0))  # the street light beyond the window
    # a tiled band along the back wall, left of the window, and a calendar page with one circled square
    for k in range(7):
        B.box((-2.65 + k * 0.1, 3.44, 0.55), (0.09, 0.02, 0.9), tile_m)
    cal_x, cal_z = -2.35, 2.25
    B.box((cal_x, 3.43, cal_z), (0.42, 0.01, 0.52), paper)
    for k in range(1, 6):
        B.box((cal_x, 3.425, cal_z - 0.26 + k * 0.087), (0.4, 0.004, 0.004), black)
    for k in range(1, 5):
        B.box((cal_x - 0.21 + k * 0.084, 3.425, cal_z - 0.02), (0.004, 0.004, 0.46), black)
    B.cyl((cal_x + 0.04, 3.42, cal_z - 0.065), 0.033, 0.006, black, 14, rot=(math.pi / 2, 0, 0))   # the circled day
    B.cyl((cal_x + 0.04, 3.418, cal_z - 0.065), 0.026, 0.006, paper, 14, rot=(math.pi / 2, 0, 0))
    # a study table under the grille wall: a laptop, a steel tiffin, a glass of chai (a bedsit table, not an office desk)
    B.box((1.75, 3.0, 0.75), (1.9, 0.8, 0.05), wood_m, bev=0.01)
    for x in (0.9, 2.6):
        B.box((x, 3.0, 0.36), (0.06, 0.74, 0.72), metal_d)
    B.box((2.25, 3.0, 0.5), (0.5, 0.7, 0.4), panel_m)                                     # drawers
    for k in range(2):
        B.box((2.25, 2.64, 0.4 + k * 0.2), (0.4, 0.02, 0.14), wood_m)
    B.box((1.5, 2.15, 0.46), (0.46, 0.46, 0.05), wood_m, rz=0.5)                           # chair seat
    B.box((1.67, 1.99, 0.82), (0.46, 0.05, 0.62), wood_m, rz=0.5)
    for dx, dy in ((-0.18, -0.18), (0.18, -0.18), (-0.18, 0.18), (0.18, 0.18)):
        B.box((1.5 + dx * 1.0, 2.15 + dy * 1.0, 0.22), (0.04, 0.04, 0.44), metal_d, rz=0.5)
    # a laptop (its screen is the only light on the table), a steel tiffin stack, a glass of chai, papers
    B.box((2.56, 3.12, 0.775), (0.34, 0.24, 0.02), metal_d)
    B.box((2.56, 3.26, 0.9), (0.34, 0.015, 0.22), black, rot=(0.25, 0, 0))
    B.box((2.56, 3.243, 0.9), (0.31, 0.004, 0.19), kit.glow("DDE8F5", 2.2), rot=(0.25, 0, 0))
    for k in range(3):
        B.cyl((0.95, 3.15, 0.8 + k * 0.075), 0.075, 0.07, steel, 14)
    B.cyl((0.95, 3.15, 1.03), 0.012, 0.04, black, 8)
    for k in range(5):
        B.box((1.0 + k * 0.01, 3.1, 0.78 + k * 0.006), (0.3, 0.22, 0.006), paper, rz=0.15 * k)
    B.cyl((0.95, 2.78, 0.84), 0.04, 0.1, kit.mat("C8C8C4", 0.4), 12)                        # the chai glass
    B.box((1.6, 3.28, 0.78), (0.18, 0.05, 0.03), black)
    # a string cot along the right wall with a thin mattress, a pillow and a crumpled blanket
    for sx in (-0.45, 0.45):
        for sy in (-0.95, 0.95):
            B.box((2.4 + sx, 0.9 + sy, 0.15), (0.05, 0.05, 0.3), metal_d)
    B.box((2.4, 0.9, 0.31), (1.0, 2.05, 0.04), wood_m)
    B.box((2.4, 0.9, 0.37), (0.92, 1.95, 0.09), kit.mat("3A3B3D", 0.95, bump=0.6, scale=60))
    kit.ball((2.4, 1.65, 0.47), (0.24, 0.17, 0.07), paper, 12)
    kit.ball((2.42, 0.5, 0.47), (0.44, 0.5, 0.06), canvas, 14)
    # a ceiling fan (still: the night is cool)
    B.cyl((1.1, 0.2, 2.72), 0.012, 0.16, metal_d, 6)
    B.cyl((1.1, 0.2, 2.62), 0.09, 0.08, metal_d, 14)
    for a in (0, 2.094, 4.188):
        B.box((1.1 + 0.4 * math.cos(a + 0.4), 0.2 + 0.4 * math.sin(a + 0.4), 2.62), (0.7, 0.14, 0.012), kit.mat("2C2D2F", 0.5), rz=a + 0.4)
    # a door in the left wall, a coat hook
    B.box((-2.93, 0.4, 1.05), (0.1, 1.0, 2.1), panel_m)
    for yy in (-0.12, 0.92):
        B.box((-2.92, yy, 1.05), (0.12, 0.08, 2.14), wood_m)
    B.box((-2.92, 0.4, 2.14), (0.12, 1.1, 0.08), wood_m)
    kit.ball((-2.84, 0.1, 1.0), 0.04, steel, 10)
    B.box((-2.62, 2.75, 0.45), (0.6, 1.0, 0.9), panel_m)                                   # a kitchenette counter
    B.box((-2.62, 2.75, 0.915), (0.66, 1.06, 0.03), steel)
    for yy in (2.5, 2.85):
        B.cyl((-2.62, yy, 0.945), 0.075, 0.02, black, 12)
    kit.ball((-2.6, 3.05, 1.02), (0.1, 0.1, 0.09), steel, 12)                              # a kettle
    B.cyl((-2.68, 1.95, 0.35), 0.15, 0.7, metal_d, 16)                                      # a gas cylinder
    # shelf left of the window with books and jars
    B.box((-2.3, 3.28, 1.45), (1.2, 0.3, 0.04), wood_m)
    for k in range(9):
        B.box((-2.8 + k * 0.11, 3.28, 1.45 + 0.02 + (0.12 + (k * 37 % 5) * 0.025)), (0.07, 0.2, 0.24 + (k * 37 % 5) * 0.05), kit.mat(("585858", "3C3C3C", "6A6A6A")[k % 3], 0.8), rz=0)
    B.cyl((-1.85, 3.28, 1.6), 0.07, 0.24, kit.mat("A8A8A4", 0.1, 0.1), 12)
    B.cyl((-2.0, 3.28, 1.58), 0.06, 0.2, kit.mat("8C8C88", 0.1, 0.2), 12)
    # the dusty gym corner: the planted clue (a bag, a rolled mat, a dumbbell, a towel, cobwebs)
    gx, gy = -1.55, 0.95
    bag_m = kit.mat("5A5B5E", 0.95, bump=0.7, scale=90)
    cap_m = kit.mat("2A2B2E", 0.8)
    kit.cyl((gx, gy, 0.27), 0.26, 0.85, bag_m, 20, rot=(0, math.pi / 2, 0), smooth=True)   # the duffel lies along x, so the camera sees its long side
    kit.cyl((gx + 0.43, gy, 0.27), 0.26, 0.05, cap_m, 20, rot=(0, math.pi / 2, 0))
    kit.cyl((gx - 0.43, gy, 0.27), 0.26, 0.05, cap_m, 20, rot=(0, math.pi / 2, 0))
    kit.cube((gx, gy - 0.255, 0.27), (0.8, 0.02, 0.05), cap_m)                              # a zip line along the side
    kit.tube([(gx - 0.3, gy, 0.5), (gx, gy, 0.76), (gx + 0.3, gy, 0.5)], 0.02, cap_m, "handle")
    kit.cube((gx, gy, 0.535), (0.9, 0.4, 0.02), dust, rz=0.0)                               # dust on top
    kit.cube((gx + 0.2, gy - 0.05, 0.5), (0.34, 0.2, 0.05), paper, rz=0.3)                 # the towel hanging out
    kit.cube((gx - 0.2, gy - 0.27, 0.3), (0.1, 0.02, 0.15), paper)                          # a blank tag on the zip
    kit.cyl((-2.05, 1.5, 0.45), 0.1, 0.9, kit.mat("3B3C3E", 0.9, bump=0.5, scale=60), 14, rot=(0.1, 0.14, 0), smooth=True)   # rolled mat
    B.cyl((-1.3, 0.25, 0.07), 0.025, 0.24, steel, 10, rot=(0, math.pi / 2, 0.3))          # dumbbell
    for e in (-1, 1):
        B.cyl((-1.3 + e * 0.12 * math.cos(0.3), 0.25 + e * 0.12 * math.sin(0.3), 0.09), 0.09, 0.05, metal_d, 14, rot=(0, math.pi / 2, 0.3))
    for k in range(5):                                                                    # cobweb threads from the bag to the wall
        kit.tube([(gx - 0.1, gy + 0.1, 0.56), (gx - 0.25 - k * 0.05, gy + 0.25, 0.7 + k * 0.05), (-2.05 + k * 0.03, 1.5 + k * 0.04, 0.88 + k * 0.01)],
                 0.0025, kit.mat("C9C9C6", 0.9), "web")
    # floor clutter: newspapers, a bin, a boxed pizza-shaped box (blank)
    for k in range(4):
        B.box((-0.6 + k * 0.25, -1.2 + k * 0.1, 0.012 + k * 0.004), (0.4, 0.3, 0.004), paper, rz=0.4 * k)
    B.cyl((2.3, -1.4, 0.22), 0.17, 0.44, kit.mat("2B2D31", 0.35, 0.7, bump=0.4, scale=18), 16)
    B.box((0.2, 2.6, 0.04), (0.9, 0.9, 0.04), kit.mat("232323", 0.9, bump=0.6, scale=30))   # a worn rug edge
    # bare bulb on a cord
    B.cyl((0.1, 1.4, 2.5), 0.008, 0.6, black, 6)
    kit.ball((0.1, 1.4, 2.2), 0.07, white_glow, 12)
    B.flush("flat")
    # the three suspects: appear on the desk one at a time (top-down shot at 5.4 s)
    s1 = kit.group([kit.cube((0, 0, 0.14), (0.22, 0.14, 0.27), kit.mat("A6A6A0", 0.85), bev=0.01),
                    kit.cube((0, 0, 0.29), (0.22, 0.15, 0.03), kit.mat("8C8C86", 0.85)),
                    kit.cube((0.17, 0.0, 0.1), (0.1, 0.12, 0.08), kit.mat("D8D8D2", 0.35, 0.5))], (1.22, 2.85, 0.775), 0.3, "suspect_dinner")
    shoe_m = kit.mat("CFCFCB", 0.7)
    s2 = kit.group([kit.cube((0, 0, 0.06), (0.34, 0.2, 0.12), kit.mat("232324", 0.8)),
                    kit.cube((0.02, 0, 0.14), (0.3, 0.04, 0.04), kit.mat("232324", 0.8)),
                    kit.ball((0.0, 0.0, 0.2), (0.12, 0.06, 0.05), shoe_m, 12),
                    kit.cube((0.0, 0.0, 0.14), (0.26, 0.09, 0.04), kit.mat("404040", 0.9))], (1.72, 2.85, 0.775), -0.2, "suspect_shoes")
    s3 = kit.group([kit.cube((0, 0, 0.005), (0.3, 0.2, 0.01), paper),
                    kit.cube((0, 0, 0.012), (0.3, 0.003, 0.003), kit.mat("8A8A86", 0.8))] +
                   [kit.coin((-0.05 + 0.03 * k, 0.03 * (k % 2), 0.025 + 0.012 * k), 0.07, (0, 0, k)) for k in range(4)],
                   (2.17, 2.85, 0.775), 0.15, "suspect_loan")
    for s_, f_ in ((s1, F(5.4)), (s2, F(5.9)), (s3, F(6.4))):
        pop_in(s_, f_, F(8.65), s=1.4)
    # lights: the blind stripes (hard), the desk lamp, the bulb, a rim and a low fill on the detective
    spot("bag_light", (-0.6, -0.5, 1.9), (gx, gy, 0.3), 380, 45, 0.4, (0.95, 0.97, 1.0), 0.05)   # a cold edge on the clue
    blind = spot("street_grille", (-1.3, 8.2, 3.6), (0.2, 0.4, 0.6), 12000, 24, 0.04, (1, 0.97, 0.9), 0.02)
    key_energy(blind, [(1, 6500), (3, 14000), (4, 2500), (6, 12000), (8, 4000), (10, 12000)])      # a lamp clicking on over the first frames
    spot("laptop_glow", (2.5, 2.6, 1.15), (1.75, 2.9, 0.78), 150, 80, 0.4, (0.88, 0.93, 1.0), 0.05)
    point("bulb", (0.1, 1.4, 2.2), 80, (0.9, 0.95, 1.0), 0.06)
    noir.lights(hero=(-0.3, 1.3, 1.0), power=0.3)
    for sx in (-1, 1):                                  # cold light raking down the side walls so the plaster and brick read
        kit.area("rake", (sx * 0.3, 2.6, 2.7), (sx * 3.0, 1.6, 1.0), 450, "C9D6E6", 2.0)
    kit.area("room_fill", (0.0, -3.1, 2.6), (0.0, 1.5, 0.5), 220, "D8E2F2", 5.0)
    b1 = hero((-0.3, 1.3, 0), rz=0.25)
    b1.pose(1, FRAMES, bob=0.5, hold=1.0)
    for f, m in ((1, "worried"), (F(5.4), "determined"), (F(7.45), "worried"), (F(17.6), "determined"), (F(19.0), "smug"), (F(22.8), "worried")):
        b1.mood(m, f)
    b1.finish(FRAMES)
    ph_flat = b1.phone


# =====================================================================================
# PLACE 2: THE ROOFTOP (midnight stakeout, rain, the city glowing behind the parapet)
# =====================================================================================
with D.place("roof", exposure=0.8):
    kit.night_sky(top="04050A", mid="0D1016", horizon="2B2F38", strength=0.9, light=0.12)
    kit.plane((0, 2, 0), (16, 14), noir.wet_ground("1B1C1F", puddles=0.55, cobble=False))
    rbrk = noir.brick("7E736A", mortar="2A2724", scale=0.9, wet=0.35, side="y")
    kit.cube((0, 3.9, 0.5), (14, 0.4, 1.0), rbrk)                                          # back parapet
    B.box((0, 3.9, 1.04), (14.2, 0.6, 0.08), stone)                                         # coping
    kit.cube((7.0, 1.0, 0.5), (0.4, 6.0, 1.0), rbrk)                                       # right parapet
    kit.cube((-7.0, 1.0, 0.5), (0.4, 6.0, 1.0), rbrk)
    # the water tank on a steel stand, with a ladder
    tank_m = kit.mat("3B3D41", 0.4, 0.6, bump=0.4, scale=18)
    kit.cyl((-2.9, 2.5, 2.2), 0.95, 1.7, tank_m, 28, smooth=True)
    kit.ball((-2.9, 2.5, 3.05), (0.95, 0.95, 0.3), tank_m, 20)
    for dx, dy in ((-0.7, -0.7), (0.7, -0.7), (-0.7, 0.7), (0.7, 0.7)):
        B.box((-2.9 + dx, 2.5 + dy, 0.7), (0.08, 0.08, 1.4), metal_d)
    for z in (0.35, 0.95):
        for dx in (-0.7, 0.7):
            B.box((-2.9 + dx, 2.5, z), (0.04, 1.5, 0.04), metal_d)
            B.box((-2.9, 2.5 + dx, z), (1.5, 0.04, 0.04), metal_d)
    for k in range(3):                                                                     # tank bands
        B.cyl((-2.9, 2.5, 1.7 + k * 0.5), 0.97, 0.05, metal_d, 28)
    for k in range(9):                                                                     # ladder
        B.box((-2.0, 1.55, 0.3 + k * 0.28), (0.04, 0.4, 0.03), steel)
    for sy in (-0.2, 0.2):
        B.box((-2.0, 1.55 + sy, 1.5), (0.04, 0.04, 3.1), steel)
    # the stair hut with a caged lamp over its door
    kit.cube((3.8, 1.8, 1.3), (2.6, 2.4, 2.6), rbrk)
    B.box((3.8, 2.8, 2.65), (2.8, 0.5, 0.12), stone)
    B.box((2.5, 0.95, 1.0), (0.04, 1.0, 2.0), panel_m)
    B.box((2.48, 0.95, 1.0), (0.06, 1.1, 2.1), metal_d)
    B.box((2.47, 0.95, 2.1), (0.08, 0.5, 0.25), white_glow)                                   # a lit transom
    B.box((2.0, 0.95, 0.05), (1.0, 1.2, 0.1), stone)                                          # step
    # vents, pipes, a skylight, pooled rubbish on the roof (dense detail low in the frame)
    for (vx, vy, vr, vh) in ((-0.5, 3.3, 0.18, 0.7), (1.2, 3.35, 0.14, 0.5), (5.2, 3.2, 0.22, 0.9)):
        B.cyl((vx, vy, vh / 2), vr, vh, kit.mat("303236", 0.4, 0.6), 14, smooth=True)
        B.cyl((vx, vy, vh + 0.05), vr * 1.5, 0.05, metal_d, 14)
    kit.tube([(-6.5, 3.4, 0.08), (-4.5, 3.4, 0.08), (-4.5, 3.4, 0.9), (-3.3, 3.4, 0.9)], 0.07, metal_d, "pipe")
    B.box((0.9, 0.2, 0.03), (1.4, 1.0, 0.06), glass_d)                                       # skylight
    B.box((0.9, 0.2, 0.08), (1.5, 0.08, 0.06), metal_d); B.box((0.9, -0.3, 0.08), (1.5, 0.08, 0.06), metal_d)
    B.box((0.9, 0.7, 0.08), (1.5, 0.08, 0.06), metal_d)
    for k in range(6):
        B.box((-5.0 + k * 0.4, -0.6 + (k % 3) * 0.2, 0.03), (0.3, 0.2, 0.05), kit.mat("4A4A48", 0.9), rz=0.5 * k)
    # the city beyond the parapet: dark towers with windows (cool white only: gold is for money)
    rng = random.Random(7)
    tower_m = kit.mat("0C0D10", 0.8)
    cool_g, dim_g = kit.glow("DCE6F5", 2.4), kit.glow("A9B4C4", 1.3)
    for i in range(-8, 9):
        bx = i * 3.6 + rng.uniform(-0.8, 0.8); by = rng.uniform(12, 30); bh = rng.uniform(9, 26); bw = rng.uniform(2.6, 3.8)
        bd = rng.uniform(3, 5)
        B.box((bx, by, bh / 2), (bw, bd, bh), tower_m)
        for wz in range(2, int(bh), 2):
            for wx in (-1, 0, 1):
                if rng.random() < 0.16:
                    B.box((bx + wx * bw * 0.28, by - bd / 2 - 0.03, wz + 0.2), (0.5, 0.05, 0.8), cool_g if rng.random() < 0.7 else dim_g)
    kit.plane((0, 45, 14), (120, 30), kit.glow("A9B7C9", 0.55), rot=(math.pi / 2, 0, 0))     # glow of the far city
    B.flush("roof")
    noir.rain(FRAMES, sheets=2, n=420, area=(14, 18), height=12.0, speed=24.0)
    # lights: the caged lamp over the hut door (hard cone on the detective), a cold rim from the city, a low fill
    lamp = noir.lamp_at(Vector((2.2, 0.95, 2.45)), 2400)
    kit.aim(lamp, (0.3, 2.0, 0.4))
    noir.lights(hero=(0.3, 2.4, 1.0), power=0.35)
    b2 = hero((0.3, 2.4, 0), rz=-0.2)
    b2.pose(1, FRAMES, bob=0.45, hold=1.0, lean=0.1)
    for f, m in ((1, "determined"), (F(9.7), "worried"), (F(10.0), "shocked"), (F(10.9), "sad")):
        b2.mood(m, f)
    b2.finish(FRAMES)
    # the phone buzzes at 10.0 s: the screen flares and a gold coin lifts off it by itself
    f_hit = F(10.0)
    key_energy(b2.phone_light, [(1, 9), (f_hit - 1, 9), (f_hit, 90), (f_hit + 3, 14), (f_hit + 6, 70), (f_hit + 9, 12), (FRAMES, 9)])
    for df, a in ((0, 0), (2, 0.1), (4, -0.1), (6, 0.08), (8, -0.06), (10, 0)):
        kit.key(b2.phone, "rotation_euler", f_hit + df, (0, a, 0)); kit.key(b2.screen, "rotation_euler", f_hit + df, (0, a, 0))
    S.frame_set(f_hit)
    p0 = b2.screen.matrix_world.translation.copy()
    coin = kit.coin((0, 0, 0), 0.2, (math.pi / 2, 0, 0))
    kit.show_between(coin, f_hit, F(11.45))
    for k, (df, off, sc_) in enumerate(((0, (0, -0.02, 0.0), 0.2), (5, (0, -0.12, 0.18), 1.0), (14, (0.02, -0.2, 0.5), 1.0),
                                       (26, (0.08, -0.3, 1.0), 1.0), (40, (0.14, -0.3, 1.7), 0.8))):
        kit.key(coin, "location", f_hit + df, p0 + Vector(off))
        kit.key(coin, "scale", f_hit + df, (sc_,) * 3)
        kit.key(coin, "rotation_euler", f_hit + df, (math.pi / 2, 0, df * 0.35))


# =====================================================================================
# PLACE 3: THE GYM (closed for the night: the thief is its monthly fee)
# =====================================================================================
with D.place("gym", exposure=-0.6, bounds=((-3.4, -4.0, 0.05), (3.4, 5.8, 3.0))):
    kit.night_sky(top="05060A", mid="0A0C10", horizon="14161B", strength=0.4, light=0.05)
    rubber = kit.mat("232324", 0.32, bump=0.15, scale=14)
    kit.plane((0, 1, 0), (7.2, 10.4), rubber)
    gc = kit.plane((0, 1, 3.2), (7.2, 10.4), plaster, rot=(math.pi, 0, 0)); gc.visible_shadow = False
    gbrk = noir.brick("77706A", mortar="2A2724", scale=0.8, wet=0.0, side="x")
    kit.cube((-3.75, 1, 1.6), (0.3, 10.4, 3.2), plaster)
    # right wall with a high window (blind slats)
    for (cy, ln) in ((-1.9, 4.6), (4.05, 4.3)):
        kit.cube((3.75, cy, 1.6), (0.3, ln, 3.2), plaster)
    kit.cube((3.75, 1.15, 0.95), (0.3, 1.5, 1.9), plaster)
    kit.cube((3.75, 1.15, 2.85), (0.3, 1.5, 0.7), plaster)
    slats(3.62, 1.15, 1.95, 2.5, 1.46, step=0.08, tilt=0.7, axis="y", m=kit.mat("3A3A3C", 0.6))
    kit.plane((8.0, 1.15, 3.2), (6, 12), kit.glow("C9D6E6", 0.8), rot=(0, math.pi / 2, 0))
    # the back wall is a mirror (it doubles the room), framed, with a bench in front
    kit.cube((0, 6.15, 1.6), (7.4, 0.3, 3.2), plaster)
    mir = kit.plane((0, 5.98, 1.45), (6.6, 2.6), kit.mat("C8CCD2", 0.03, 1.0), rot=(math.pi / 2, 0, 0))
    B.box((0, 5.98, 2.78), (6.8, 0.06, 0.08), metal_d); B.box((0, 5.98, 0.12), (6.8, 0.06, 0.08), metal_d)
    for sx in (-1, 1):
        B.box((sx * 3.3, 5.98, 1.45), (0.08, 0.06, 2.7), metal_d)
    B.box((0, 5.5, 0.22), (2.6, 0.4, 0.06), wood_m); B.box((0, 5.5, 0.1), (2.4, 0.3, 0.2), metal_d)
    # lockers along the left wall
    lock_m = kit.mat("3A3C40", 0.35, 0.7, bump=0.2, scale=35)
    for k in range(7):
        B.box((-3.45, -1.8 + k * 0.62, 0.95), (0.5, 0.58, 1.9), lock_m)
        for v in range(4):
            B.box((-3.19, -1.8 + k * 0.62, 1.6 + v * 0.06), (0.02, 0.3, 0.02), black)
        B.box((-3.19, -1.65 + k * 0.62, 1.0), (0.03, 0.04, 0.16), steel)
    B.box((-3.45, 2.48, 0.95), (0.5, 0.58, 1.9), lock_m, rot=(0, 0, 0.0))
    # dusty treadmills with a sheet over one, a dumbbell rack, a bench press, a punching bag
    belt = kit.mat("1A1A1C", 0.5, bump=0.3, scale=60)
    for (tx, ty) in ((-2.3, 4.2), (-2.3, 2.9)):
        B.box((tx, ty, 0.3), (0.85, 1.6, 0.2), metal_d)
        B.box((tx, ty, 0.42), (0.6, 1.45, 0.04), belt)
        for sx in (-1, 1):
            B.box((tx + sx * 0.38, ty + 0.35, 0.95), (0.05, 0.05, 1.3), steel)
            B.box((tx + sx * 0.38, ty - 0.3, 0.8), (0.04, 1.1, 0.04), steel)
        B.box((tx, ty + 0.62, 1.38), (0.85, 0.25, 0.22), metal_d)
        B.box((tx, ty + 0.5, 1.28), (0.5, 0.01, 0.1), kit.glow("DCE6F5", 2.0))
    kit.cube((-2.3, 2.9, 0.78), (0.9, 1.5, 0.5), kit.mat("8C8C88", 0.95, bump=0.5, scale=25), rz=0.0)      # the dust sheet
    rack_m = kit.mat("26282B", 0.4, 0.6)
    B.box((2.7, 4.6, 0.55), (0.8, 2.4, 0.06), rack_m); B.box((2.7, 4.6, 0.95), (0.8, 2.4, 0.06), rack_m)
    for s in (-1, 1):
        B.box((2.7, 4.6 + s * 1.15, 0.5), (0.7, 0.06, 1.0), rack_m)
    for k in range(7):
        for lv in (0.0, 0.4):
            r = 0.07 + k * 0.006
            B.cyl((2.7, 3.7 + k * 0.28, 0.58 + lv + r), r, 0.5, metal_d, 12, rot=(0, math.pi / 2, 0))
            for e in (-1, 1):
                B.cyl((2.7 + e * 0.22, 3.7 + k * 0.28, 0.58 + lv + r), r * 1.4, 0.06, steel, 12, rot=(0, math.pi / 2, 0))
    B.box((1.6, 3.4, 0.42), (0.5, 1.2, 0.08), metal_d)                                      # bench
    for s in (-1, 1):
        B.box((1.6 + s * 0.45, 3.0, 0.8), (0.06, 0.06, 0.8), metal_d)
    B.cyl((1.6, 3.0, 1.1), 0.02, 1.9, steel, 10, rot=(0, math.pi / 2, 0))                   # barbell
    for s in (-1, 1):
        B.cyl((1.6 + s * 0.8, 3.0, 1.1), 0.22, 0.05, metal_d, 16, rot=(0, math.pi / 2, 0))
    kit.tube([(2.2, 1.0, 3.2), (2.2, 1.0, 2.5)], 0.01, steel, "chain")
    kit.cyl((2.2, 1.0, 1.9), 0.17, 1.1, kit.mat("1E1F21", 0.7, bump=0.4, scale=40), 16, smooth=True)   # punching bag
    kit.cyl((-0.4, 5.6, 2.55), 0.28, 0.04, kit.mat("D2D1CC", 0.5), 24, rot=(math.pi / 2, 0, 0))    # wall clock (no numerals)
    kit.cyl((-0.4, 5.55, 2.55), 0.26, 0.02, kit.glow("DCE6F5", 0.6), 24, rot=(math.pi / 2, 0, 0))
    B.box((-0.4, 5.52, 2.68), (0.012, 0.012, 0.14), black); B.box((-0.3, 5.52, 2.55), (0.18, 0.012, 0.012), black)
    B.box((3.0, -0.8, 2.4), (0.05, 0.5, 0.2), kit.glow("EEF3FA", 3.5))                       # an exit light (blank)
    for k in range(5):                                                                      # rubber mats, a towel, a water bottle on the floor
        B.box((0.4 + k * 0.01, -2.2, 0.01 + k * 0.012), (1.0, 0.5, 0.01), kit.mat("1E1F21", 0.7), rz=0.1 * k)
    B.cyl((-1.0, 1.2, 0.12), 0.04, 0.24, kit.mat("B8B8B4", 0.15, 0.2), 10)
    B.box((0.4, 4.4, 0.05), (0.8, 0.3, 0.1), paper, rz=0.4)
    # the turnstile with the coin slot: the culprit's machine (a post, three arms, a slot, a status light)
    tx, ty = -0.5, 1.7
    B.box((tx, ty, 0.5), (0.3, 0.3, 1.0), kit.mat("2A2C30", 0.35, 0.8, bump=0.2, scale=40))
    B.box((tx, ty, 1.03), (0.34, 0.34, 0.06), metal_d)
    B.box((tx, ty - 0.153, 0.82), (0.16, 0.01, 0.02), black)                                  # the coin slot
    B.box((tx, ty - 0.153, 0.9), (0.06, 0.01, 0.01), kit.glow("EEF3FA", 6))                    # a status light
    B.box((tx, ty - 0.153, 0.65), (0.2, 0.01, 0.12), kit.mat("151618", 0.3, 0.5))              # a blank reader plate
    for a in (0, 2.094, 4.188):
        B.box((tx + 0.35 * math.cos(a), ty + 0.35 * math.sin(a), 0.92), (0.7, 0.03, 0.03), steel, rz=a)
    for dy in (-0.3, 0.3):
        B.box((tx - 1.0, ty + dy, 0.5), (0.05, 0.05, 1.0), steel)
    B.box((tx - 1.0, ty, 1.0), (0.04, 0.8, 0.04), steel)
    B.flush("gym")
    # twelve coins drop into the slot, one a month, between 13.0 and 14.7 s
    slot = (tx, ty - 0.2, 0.82)
    for k in range(12):
        f0 = F(13.0 + k * 0.15)
        c = kit.coin((0, 0, 0), 0.11, (math.pi / 2, 0, 0))
        kit.show_between(c, f0, f0 + 7)
        for df, dz in ((0, 0.55), (3, 0.22), (6, 0.0)):
            kit.key(c, "location", f0 + df, (slot[0], slot[1], slot[2] + dz))
            kit.key(c, "rotation_euler", f0 + df, (math.pi / 2, 0, 0.5 * df))
    # lights: a caged lamp over the turnstile, window slats striping the floor, the mirror throws it back
    lamp_g = noir.lamp_at(Vector((-0.3, 1.2, 2.9)), 3200)
    kit.aim(lamp_g, (0.0, 1.6, 0.0))
    spot("gym_blinds", (8.5, 1.4, 4.0), (0.3, 1.5, 0.0), 14000, 28, 0.04, (0.95, 0.97, 1.0), 0.03)
    spot("slot_light", (tx - 0.6, ty - 1.3, 1.9), (tx, ty - 0.15, 0.8), 260, 40, 0.3, (0.9, 0.95, 1.0), 0.05)
    lamp_g2 = noir.lamp_at(Vector((1.9, 3.4, 2.9)), 3000)
    kit.aim(lamp_g2, (1.9, 3.4, 0.0))
    kit.area("gym_fill", (0.0, -3.5, 2.8), (0.0, 2.0, 0.6), 260, "D8E2F2", 5.0)
    for sx in (-1, 1):
        kit.area("gym_rake", (sx * 0.5, 4.0, 3.0), (sx * 3.4, 2.0, 1.2), 600, "C9D6E6", 2.0)
    noir.lights(hero=(0.7, 1.5, 1.0), power=0.35)
    b3 = hero((0.7, 1.5, 0), rz=0.35)
    b3.pose(1, FRAMES, bob=0.5, lean=0.1)
    for f, m in ((1, "determined"), (F(11.65), "shocked"), (F(14.75), "smug"), (F(16.4), "determined")):
        b3.mood(m, f)
    b3.finish(FRAMES)


# ---------------------------------------------------------------- the shot list (cuts on the beats of the voice)
FLAT_BAG = (-1.55, 0.95, 0.3)
D.shot(0.0, 2.05, "flat", b1, size="wide", angle="high", move="dolly_in", frame="right", note="the victim alone with his phone; the dusty bag is in the corner")
D.shot(2.05, 5.4, "flat", b1, size="medium", angle="eye", move="arc_left", rack=[(3.3, ph_flat), (4.4, b1)], note="the ₹499 problem")
D.shot(5.4, 7.4, "flat", None, size="close", angle="top", move="dolly_in", pos=(1.72, 2.0, 2.5), look=(1.72, 2.9, 0.78), lens=28,
       note="the three suspects pop in on the desk")
D.shot(7.4, 8.65, "flat", b1, size="medium", angle="low", move="dolly_in", pos=(-1.0, -1.5, 0.4), look=(-0.95, 1.2, 0.75), lens=22,
       rack=[(7.55, FLAT_BAG)], focus=b1, into="cut", note="wrong days: rack from Buddy to the dusty gym bag (the clue)")
D.shot(8.65, 10.0, "roof", b2, size="full", angle="low", move="crane_down", into="dip", note="midnight on the roof")
D.shot(10.0, 11.65, "roof", b2, size="medium", angle="low", move="dolly_in", yaw=-20, screen_y=0.5, frame="left", note="the phone buzzes, a coin lifts off the screen")
D.shot(11.65, 13.3, "gym", b3, size="full", angle="low", move="dolly_in", frame="left", into="cut", note="the thief's place")
D.shot(13.3, 14.75, "gym", None, size="ecu", angle="eye", move="static", pos=(tx - 0.15, ty - 2.1, 0.8), look=(tx, ty - 0.15, 1.3), lens=45,
       note="twelve coins into the slot")
D.shot(14.75, 17.6, "gym", b3, size="medium", angle="low", move="arc_right", note="the number lands")
D.shot(17.6, 19.0, "flat", b1, size="close", angle="eye", move="dolly_in", into="dip", note="back home: the lesson")
D.shot(19.0, 21.4, "flat", b1, size="medium", angle="low", move="arc_left", frame="left", note="the closing question")
D.shot(21.4, 24.0, "flat", b1, size="wide", angle="high", move="dolly_in", frame="right", note="the same framing as shot 1: a loop")
D.finish()


# ---------------------------------------------------------------- TEXT (every string is in meta.json)
ov = Overlay(S)
# the hook, from frame 1
ov.text("POV: your money", "line", 1, F(2.05), y=0.14, hi="money")
ov.text("keeps vanishing.", "line", 7, F(2.05), y=0.22, pop="slam")
# the case
ov.text("₹499 leaves", "line", F(2.05), F(5.4), y=0.14, hi="₹499", pop="slam")
ov.text("your account", "line", F(2.35), F(5.4), y=0.22, pop="slam")
ov.text("every 5th.", "line", F(2.65), F(5.4), y=0.30, hi="5th.", pop="slam")
ov.text("Who took it?", "label", F(3.4), F(5.4), y=0.37)
# the suspects, then the clue
ov.text("Food-app dinner?", "line", F(5.4), F(7.45), y=0.14, pop="slam")
ov.text("Sale shoes?", "line", F(5.9), F(7.45), y=0.22, pop="slam")
ov.text("Friend's loan?", "line", F(6.4), F(7.45), y=0.30, pop="slam")
ov.text("Wrong days.", "line", F(7.45), F(8.65), y=0.18, hi="Wrong", pop="slam")
# the stakeout
ov.text("Stakeout.", "line", F(8.65), F(10.0), y=0.14, pop="slam")
ov.text("Midnight. The 5th.", "label", F(8.95), F(10.0), y=0.22)
ov.text("Gone.", "line", F(10.0), F(11.65), y=0.14, hi="Gone.", pop="slam")
ov.text("Nobody tapped.", "line", F(10.4), F(11.65), y=0.22, pop="slam")
# the thief
ov.text("The thief:", "label", F(11.65), F(14.75), y=0.14)
ov.text("A gym fee", "line", F(12.4), F(14.75), y=0.22, hi="gym", pop="slam")
ov.text("that charges", "line", F(13.2), F(14.75), y=0.30, pop="slam")
ov.text("itself.", "line", F(13.6), F(14.75), y=0.38, hi="itself.", pop="slam")
# the worked number
ov.text("₹499 × 12 months", "line", F(14.75), F(17.6), y=0.14, hi="₹499", pop="slam")
ov.text("₹5,988", "hero", F(15.05), F(17.6), y=0.27, hi="₹5,988", pop="slam")
ov.text("a year.", "line", F(15.4), F(17.6), y=0.37)
# the lesson
ov.text("Check auto-pays", "line", F(17.6), F(19.0), y=0.14, hi="auto-pays", pop="slam")
ov.text("monthly.", "line", F(17.9), F(19.0), y=0.22, pop="slam")
# the question and the follow line (held to the end)
ov.text("What's quietly", "line", F(19.0), None, y=0.14, pop="slam")
ov.text("stealing from", "line", F(19.35), None, y=0.22, pop="slam")
ov.text("your wallet?", "line", F(19.7), None, y=0.30, hi="wallet?", pop="slam")
ov.text("Follow RXT for better financial health", "small", F(21.4), None, y=0.40)

render.run(S, ov, render.cli())
