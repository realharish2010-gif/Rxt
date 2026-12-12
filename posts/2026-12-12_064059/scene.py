"""Bua ji wants a wedding gift: Cinematic Real, a Sunday-morning joint-family drawing room.
Run through the pipeline: python reels_blender.py run <folder> -- --start 1 --end 40 --out frames
"""
import os, sys, math
SKILL = os.environ.get("STYLE_SKILL", os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, SKILL)
import bpy
from mathutils import Vector
import kit, real, render
from buddy import Buddy
from typography import Overlay, inr

FPS = 30
FRAMES = 714            # round(23.8 * 30)


def F(t):
    """Frame number (1-based) for a time in seconds."""
    return int(round(t * FPS)) + 1


# the money in this Reel is computed here, never typed by hand
GIFT, SAVED_EACH, SALARY_DAYS = 11000, 1000, 12
assert inr(SAVED_EACH * SALARY_DAYS) == "₹12,000" and inr(SAVED_EACH * SALARY_DAYS - GIFT) == "₹1,000"
assert SAVED_EACH * SALARY_DAYS - GIFT == SAVED_EACH             # 12 coins in, 11 out, 1 left

kit.reset(seed=23)
S = render.setup(frames=FRAMES)
real.look(exposure=-0.55)
S.render.use_motion_blur = False          # keeps every frame under the time budget; same for the whole Reel
S.cycles.max_bounces = 4; S.cycles.diffuse_bounces = 2; S.cycles.glossy_bounces = 2
S.cycles.adaptive_threshold = 0.05
S.cycles.samples = 9                       # about 2 s per sample on 4 cores: keeps a frame near 30 s
B = real.B

W, D, H = 6.6, 6.0, 3.1
WX, WZ0, WZ1, WW = -1.15, 1.2, 2.6, 1.5          # the window in the back wall

# ------------------------------------------------------------------ SET: a Sunday-morning drawing room
kit.night_sky(top="9FB2CC", mid="C8CED6", horizon="E9DDC0", strength=0.4, light=0.05)

butter = real.plaster("E3CF98", stain=0.3)
dado = real.plaster("6F8F6A", stain=0.45)
kit.plane((0, D / 2 - 2, 0), (W, D + 4), real.tiles("B49C78", "A58C69", "5F5543", 0.6, 0.14))
kit.plane((0, D / 2 - 2, H), (W, D + 4), real.plaster("F0E7D3"), rot=(math.pi, 0, 0))
for s in (-1, 1):
    kit.cube((s * W / 2, D / 2 - 2, H / 2), (0.2, D + 4, H), butter)


def back_wall(cx, cz, sx, sz):
    kit.cube((cx, D, cz), (sx, 0.2, sz), butter)


back_wall((-W / 2 + (WX - WW / 2)) / 2, H / 2, WX - WW / 2 + W / 2, H)                          # left of the window
back_wall(((WX + WW / 2) + W / 2) / 2, H / 2, W / 2 - (WX + WW / 2), H)                         # right of it
back_wall(WX, WZ0 / 2, WW, WZ0)                                                                  # under it
back_wall(WX, (WZ1 + H) / 2, WW, H - WZ1)                                                        # over it

trim = kit.mat("3F5A3E", 0.5)
B.box((0, D - 0.115, 0.5), (W, 0.03, 1.0), dado)                    # painted green dado, all round
B.box((0, D - 0.12, 1.02), (W, 0.05, 0.045), trim)
for s in (-1, 1):
    B.box((s * (W / 2 - 0.115), D / 2 - 2, 0.5), (0.03, D + 4, 1.0), dado)
    B.box((s * (W / 2 - 0.12), D / 2 - 2, 1.02), (0.05, D + 4, 0.045), trim)
skirt = kit.mat("5C5445", 0.5)
B.box((0, D - 0.11, 0.04), (W, 0.05, 0.08), skirt)

# window: painted wooden frame, steel grill, sill, curtains, bright daylight outside
frame = kit.mat("EFE8D8", 0.5)
steel_dark = kit.mat("2B2D2E", 0.4, 0.7)
zc = (WZ0 + WZ1) / 2
B.box((WX - WW / 2, D - 0.05, zc), (0.08, 0.14, WZ1 - WZ0), frame)
B.box((WX + WW / 2, D - 0.05, zc), (0.08, 0.14, WZ1 - WZ0), frame)
B.box((WX, D - 0.05, WZ1), (WW + 0.08, 0.14, 0.08), frame)
B.box((WX, D - 0.05, WZ0), (WW + 0.08, 0.14, 0.08), frame)
B.box((WX, D - 0.17, WZ0 - 0.04), (WW + 0.4, 0.3, 0.06), kit.mat("8A8680", 0.8, bump=0.5, scale=30))   # stone sill
for k in range(7):
    B.box((WX - WW / 2 + 0.12 + k * (WW - 0.24) / 6, D - 0.1, zc), (0.03, 0.03, WZ1 - WZ0), steel_dark)
for k in range(2):
    B.box((WX, D - 0.1, WZ0 + 0.35 + k * (WZ1 - WZ0 - 0.7)), (WW, 0.03, 0.03), steel_dark)
B.cyl((WX, D - 0.3, WZ1 + 0.2), 0.015, WW + 1.6, steel_dark, 8, rot=(0, math.pi / 2, 0))      # curtain rod
curtain = real.fabric("4D7C78")
for s in (-1, 1):
    for k in range(7):
        B.cyl((WX + s * (WW / 2 + 0.12 + k * 0.075), D - 0.3 + 0.03 * (k % 2), 1.55), 0.055, 2.15, curtain, 8)
sky = kit.glow("DCEBFF", 3.5)
for o in (kit.plane((WX, D + 3, 1.9), (6, 4), sky, rot=(math.pi / 2, 0, 0)),
          kit.cube((WX - 0.9, D + 2.9, 1.2), (1.5, 0.1, 2.2), kit.mat("6F8296", 0.9)),
          kit.cube((WX + 0.8, D + 2.9, 1.0), (1.1, 0.1, 1.7), kit.mat("7E8EA0", 0.9)),
          kit.cube((WX - 0.1, D + 2.9, 1.5), (0.7, 0.1, 3.2), kit.mat("5C6E82", 0.9))):
    o.visible_shadow = False                                 # outside things must not block the sun

# diwan along the back wall on the right: printed cover, bolsters, cushions
wood_d = real.wood("5A3A22", 0.4)
B.box((1.55, D - 0.65, 0.2), (2.5, 1.0, 0.4), wood_d)
B.box((1.55, D - 0.65, 0.45), (2.45, 0.96, 0.1), real.fabric("A5453B"))
for k in range(8):
    B.box((0.45 + k * 0.3, D - 0.65, 0.505), (0.07, 0.94, 0.004), real.fabric("D8CBA8"))
for s in (-1, 1):
    B.cyl((1.55 + s * 1.05, D - 0.65, 0.65), 0.12, 0.8, real.fabric("2F5D5A"), 12, rot=(math.pi / 2, 0, 0))
B.box((1.6, D - 0.35, 0.72), (0.5, 0.2, 0.4), real.fabric("C7B79A"), rot=(-0.25, 0, 0.1))
B.box((2.1, D - 0.35, 0.7), (0.5, 0.2, 0.36), real.fabric("3F6F6A"), rot=(-0.25, 0, -0.08))
# wall above it: blank frames, a clock without numbers
for k, (fx, fz, fw, fh) in enumerate(((0.8, 1.9, 0.5, 0.65), (1.55, 2.05, 0.42, 0.55), (2.2, 1.85, 0.6, 0.45))):
    B.box((fx, D - 0.115, fz), (fw + 0.08, 0.03, fh + 0.08), kit.mat("2E1E14", 0.4))
    B.box((fx, D - 0.13, fz), (fw, 0.02, fh), kit.mat(["8E7C66", "6B7F78", "9C8B6C"][k], 0.7))
B.cyl((1.55, D - 0.12, 2.65), 0.2, 0.05, kit.mat("EFE8D8", 0.4), 24, rot=(math.pi / 2, 0, 0))
B.box((1.55, D - 0.15, 2.7), (0.015, 0.01, 0.13), kit.mat("111111", 0.5))
B.box((1.6, D - 0.15, 2.65), (0.1, 0.01, 0.015), kit.mat("111111", 0.5))
B.box((0.0, D - 0.12, 1.25), (0.16, 0.025, 0.2), kit.mat("EFEBE0", 0.4))                  # switchboard
for k in range(3):
    B.box((-0.04 + k * 0.04, D - 0.14, 1.27), (0.015, 0.012, 0.03), kit.mat("B5B0A2", 0.4))
B.box((0.22, D - 0.12, 1.55), (0.3, 0.02, 0.4), kit.mat("F2EDDC", 0.8))                    # blank wall calendar
B.box((0.22, D - 0.13, 1.7), (0.3, 0.02, 0.1), kit.mat("A0432F", 0.6))
B.box((-2.1, D - 0.13, 2.2), (0.9, 0.02, 0.06), kit.mat("F2F0EA", 0.4))                    # tube light, off by day
for k in range(6):                                                                         # damp streaks under the ceiling
    B.box((1.0 + k * 0.4, D - 0.11, 2.95), (0.03, 0.005, 0.3 + 0.1 * (k % 3)), kit.mat("B8A878", 0.9))
real.almirah((-2.55, D - 0.5, 0))                        # steel almirah in the dark corner
real.plant((-1.45, 1.55, 0), 1.1)                        # money plant, soft in the foreground
# slippers by the doorway, a newspaper stack
for k, (sx, sy) in enumerate(((1.7, 1.6), (1.95, 1.7))):
    B.box((sx, sy, 0.03), (0.1, 0.26, 0.04), kit.mat("1F4B73" if k else "7A3B2E", 0.7), rz=0.3)
B.box((2.3, 3.0, 0.1), (0.4, 0.3, 0.2), kit.mat("D8D0BC", 0.9))
# a worn dhurrie rug under the whole confrontation (maroon field, navy border, cream stripes)
RY = 2.95
B.box((-0.15, RY, 0.007), (3.1, 2.5, 0.014), real.fabric("4E2424"))
B.box((-0.15, RY, 0.0145), (2.9, 2.3, 0.003), real.fabric("2A3F5C"))
B.box((-0.15, RY, 0.0165), (2.72, 2.12, 0.003), real.fabric("5E2A2A"))
B.box((-0.15, RY, 0.0185), (2.5, 1.9, 0.002), real.fabric("B9A98A"))
B.box((-0.15, RY, 0.0205), (2.46, 1.86, 0.002), real.fabric("5E2A2A"))
B.box((-0.15, RY, 0.0225), (1.3, 1.3, 0.002), real.fabric("2A3F5C"), rz=math.pi / 4)
B.box((-0.15, RY, 0.0245), (0.95, 0.95, 0.002), real.fabric("B9A98A"), rz=math.pi / 4)
B.box((-0.15, RY, 0.0265), (0.8, 0.8, 0.002), real.fabric("5E2A2A"), rz=math.pi / 4)

# low wooden centre table with a dabba, tumblers, the wedding card and a mithai box
TX, TY, TZ = -1.05, 2.9, 0.455
wd = real.wood("6A4528", 0.35)
B.box((TX, TY, 0.43), (0.96, 0.66, 0.05), wd)
for sx in (-1, 1):
    for sy in (-1, 1):
        B.box((TX + sx * 0.43, TY + sy * 0.27, 0.2), (0.06, 0.06, 0.4), wd)
B.box((TX, TY, 0.13), (0.84, 0.54, 0.03), wd)
steel = kit.mat("C9CDD2", 0.3, 1.0, bump=0.08, scale=120)
for dx in (-0.12, -0.04):
    B.cyl((TX + dx, TY + 0.22, TZ + 0.05), 0.033, 0.1, steel, 16, r2=0.038)
    B.cyl((TX + dx, TY + 0.22, TZ + 0.095), 0.03, 0.004, kit.mat("B07A44", 0.2), 16)
B.cyl((TX - 0.08, TY + 0.22, TZ + 0.006), 0.1, 0.012, steel, 24)                           # little steel tray
B.box((TX + 0.3, TY + 0.2, TZ + 0.004), (0.2, 0.28, 0.008), kit.mat("7A2B2B", 0.5), rz=0.35)   # wedding card
B.box((TX + 0.3, TY + 0.2, TZ + 0.0095), (0.14, 0.2, 0.004), kit.mat("E8DDC3", 0.6), rz=0.35)
B.box((TX - 0.33, TY + 0.2, TZ + 0.035), (0.2, 0.15, 0.07), kit.mat("D9CBA8", 0.7))        # mithai box
B.box((TX - 0.33, TY + 0.2, TZ + 0.075), (0.21, 0.16, 0.012), kit.mat("A0432F", 0.6))
real.ceiling_fan((0.0, 2.2, H), FRAMES, rpm=0.7)
B.flush("set")

# the dabba: a steel container with an RXT-green ribbon; its lid lifts off on the reveal
DX, DY = TX - 0.27, TY - 0.05
brushed = kit.mat("B9BEC4", 0.34, 1.0, bump=0.12, scale=140)
dab_body = kit.cyl((DX, DY, TZ + 0.15), 0.15, 0.3, brushed, 32, smooth=True)
kit.cyl((DX, DY, TZ + 0.13), 0.153, 0.05, kit.mat("18B36B", 0.45), 32, smooth=True)
kit.cyl((DX, DY, TZ + 0.005), 0.16, 0.012, kit.mat("8A9096", 0.4, 1.0), 32, smooth=True)
kit.cyl((DX, DY, TZ + 0.29), 0.158, 0.02, kit.mat("8A9096", 0.4, 1.0), 32, smooth=True)
lid_parts = [kit.cyl((0, 0, 0), 0.158, 0.035, brushed, 32, smooth=True),
             kit.ball((0, 0, 0.04), 0.035, brushed, 12)]
lid = kit.group(lid_parts, loc=(DX, DY, TZ + 0.3175), name="lid")
lf = F(11.2)
for f, loc, rot in ((1, (DX, DY, TZ + 0.3175), (0, 0, 0)), (lf, (DX, DY, TZ + 0.3175), (0, 0, 0)),
                    (lf + 5, (DX - 0.05, DY - 0.05, TZ + 0.55), (0.3, 0.1, 0.2)),
                    (lf + 11, (DX - 0.28, DY - 0.2, TZ + 0.07), (1.3, 0.2, 0.6)),
                    (lf + 14, (DX - 0.3, DY - 0.2, TZ + 0.05), (1.5, 0.2, 0.7)),
                    (lf + 17, (DX - 0.3, DY - 0.2, TZ + 0.06), (1.45, 0.2, 0.7)),
                    (lf + 20, (DX - 0.3, DY - 0.2, TZ + 0.05), (1.5, 0.2, 0.7))):
    kit.key(lid, "location", f, loc); kit.key(lid, "rotation_euler", f, rot)

# twelve coins, one per salary day (₹1,000 each), dropping next to the dabba
CX, CY, CR = TX + 0.04, TY - 0.08, 0.1
th = CR * 0.22 * 1.02
COIN0, COIN1 = F(11.5), F(12.6)
env_p = (TX + 0.31, TY - 0.14, TZ + 0.012)
coins = []
for i in range(SALARY_DAYS):
    z = TZ + CR * 0.11 + i * th
    c = kit.coin((CX, CY, z), CR, (0, 0, 0.4 * i))
    appear = round(COIN0 + (COIN1 - COIN0) * i / (SALARY_DAYS - 1))
    # coin 0 stays; coins 1..11 fly into the gift envelope (top coin first)
    leave = None if i == 0 else F(14.55) + 4 * (SALARY_DAYS - 1 - i)
    kit.show_between(c, max(2, appear - 8), (leave + 13) if leave else None)
    for df, dz in ((0, 0.45), (3, 0.25), (6, 0.1), (8, 0.02), (10, 0.0), (12, 0.01), (14, 0.0)):
        kit.key(c, "location", max(2, appear - 8) + df, (CX, CY, z + dz))
    if leave:
        for k in range(0, 14, 2):
            u = k / 12
            p = (CX + (env_p[0] - CX) * u, CY + (env_p[1] - CY) * u, z + (env_p[2] + 0.02 - z) * u + 0.32 * math.sin(math.pi * u))
            kit.key(c, "location", leave + k, p)
            kit.key(c, "rotation_euler", leave + k, (0.4 * k * (i % 3 + 1) / 3, 0, 0.4 * i))
    coins.append(c)

# the wedding-gift envelope: coins drop into it, then Bua ji's side gets it
env = kit.group([kit.cube((0, 0, 0), (0.24, 0.16, 0.014), kit.mat("7A2B2B", 0.5)),
                 kit.cube((0, 0, 0.009), (0.14, 0.09, 0.004), kit.mat("E8DDC3", 0.6))], loc=env_p, rz=0.15, name="envelope")
ef = F(14.55) + 4 * (SALARY_DAYS - 2) + 13
for f, loc, sc in ((1, env_p, 1.0), (ef - 6, env_p, 1.0), (ef - 2, env_p, 1.15), (ef + 4, env_p, 1.0),
                   (ef + 12, env_p, 1.0), (ef + 22, (TX + 0.5, TY - 0.2, TZ + 0.45), 1.0),
                   (ef + 40, (0.3, 3.0, 0.55), 1.0)):
    kit.key(env, "location", f, loc); kit.key(env, "scale", f, (sc, sc, sc))

# ------------------------------------------------------------------ LIGHT
sun = bpy.data.lights.new("sun", "SUN"); sun.energy = 12.0; sun.angle = math.radians(1.2); sun.color = (1.0, 0.84, 0.62)
so = bpy.data.objects.new("sun", sun); bpy.context.scene.collection.objects.link(so)
so.location = (WX - 0.5, D + 8, 6.5); kit.aim(so, (WX + 2.4, D - 3.0, 0.0))
for f, e in ((1, 1.0), (4, 3.0), (8, 8.0), (14, 12.0)):                # the sun falls into the room in the first 0.5 s
    sun.energy = e; sun.keyframe_insert("energy", frame=f)
HERO = (-0.2, 3.3, 0.8)
kit.area("window_fill", (WX, D - 0.4, 1.9), (0.1, 2.0, 0.6), 120, "DCEBFF", 1.8)
kit.area("key", (-1.6, -0.4, 2.2), HERO, 380, "FFE0B8", 1.3)
kit.area("rim", (-0.5, 5.2, 2.7), HERO, 260, "CFE0FF", 1.0)
kit.area("fill", (1.9, -0.8, 1.4), HERO, 50, "E8EEFF", 3.0)

# ------------------------------------------------------------------ CHARACTERS
BUD_X, BUD_Y = -0.3, 3.5
BUA_X, BUA_Y = 0.75, 3.3
b = Buddy(loc=(BUD_X, BUD_Y, 0), scale=0.45, rz=0.45, seed=3)
bua = Buddy(loc=(2.0, BUA_Y, 0), metal="silver", scale=0.54, rz=-0.2, seed=7)
for f, rz in ((1, 0.45), (F(4.4), 0.45), (F(5.3), -0.7), (F(14.1), -0.7), (F(15.0), 0.35), (F(18.0), 0.25), (FRAMES, 0.45)):
    kit.key(b.g, "rotation_euler", f, (0, 0, rz))                 # Buddy turns from Bua ji to the dabba and back

# Buddy: worried, freezes, spots the dabba, calm, hands over the gift, winks
for f0, f1, kw in ((1, F(3.9) - 1, dict(bob=1.0)), (F(3.9), F(5.0) - 1, dict(bob=0.0)),
                   (F(5.0), F(12.6) - 1, dict(bob=1.0, lean=0.1)), (F(12.6), F(14.4) - 1, dict(bob=1.4)),
                   (F(14.4), F(16.3), dict(bob=1.0, hold=1.0)), (F(16.3) + 1, FRAMES, dict(bob=1.0, wave=0.8))):
    b.pose(f0, f1, **kw)
for f, m in ((1, "worried"), (F(3.9), "shocked"), (F(5.0), "smug"), (F(7.0), "happy"), (F(12.6), "grin"),
             (F(14.4), "determined"), (F(15.6), "grin"), (F(18.0), "wink")):
    b.mood(m, f)
b.finish(FRAMES)

# Bua ji: storms in, points a wagging finger, goes wide-eyed at the reveal, then beams
bua.walk_to(1, 16, (BUA_X, BUA_Y))
bua.pose(1, 16, walk=1.0)
for f0, f1, kw in ((17, F(12.6) - 1, dict(bob=1.2)), (F(12.6), F(14.4) - 1, dict(bob=0.5, cheer=0.5)),
                   (F(14.4), F(16.3), dict(bob=0.6)), (F(16.3) + 1, FRAMES, dict(bob=1.0, cheer=0.15))):
    bua.pose(f0, f1, **kw)
for f in range(17, F(12.6)):                                          # the pointing arm jabs at Buddy
    ph = (f - 1) / 30
    ramp = min(1.0, (f - 17) / 6.0)
    kit.key(bua.arms[0], "rotation_euler", f, (0, 0.95 * ramp + 0.18 * math.sin(ph * 15) * ramp, 0))
for f, m in ((1, "determined"), (F(3.9), "smug"), (F(12.6), "shocked"), (F(15.8), "grin"), (F(18.0), "happy")):
    bua.mood(m, f)
bua.finish(FRAMES)

# ------------------------------------------------------------------ CAMERA (one camera, no cuts, ends where it began)
PW = ((0.05, -1.6, 1.0), (-0.05, 3.3, 1.3), (BUD_X, BUD_Y, 0.7))
rig = kit.camera(pos=PW[0], look=PW[1], focus=PW[2], lens=34, fstop=3.0)


def lerp(a, c, u):
    return tuple(x + (y - x) * u for x, y in zip(a, c))


def shots(keys):
    """Eased moves between poses, baked as keys so every machine gets the same curve."""
    cam, tgt, foc = rig

    def put(f, p, l, fo):
        kit.key(cam, "location", f, p); kit.key(tgt, "location", f, l); kit.key(foc, "location", f, fo)
    put(*keys[0])
    for a, c in zip(keys, keys[1:]):
        n = max(2, (c[0] - a[0]) // 2)
        for i in range(1, n + 1):
            u = kit.ease(i / n)
            put(round(a[0] + (c[0] - a[0]) * i / n), lerp(a[1], c[1], u), lerp(a[2], c[2], u), lerp(a[3], c[3], u))


CLOSE = ((0.0, 1.2, 0.85), (BUD_X, BUD_Y, 0.95), (BUD_X, BUD_Y, 0.68))
DAB = ((-0.45, -0.1, 0.9), (-0.8, 3.0, 0.95), (DX, DY, 0.6))
DAB2 = ((-0.5, 0.3, 0.9), (-0.85, 3.0, 0.95), (DX, DY, 0.6))
TOW = ((-0.55, 0.5, 0.95), (-1.05, 2.95, 0.85), (CX, CY, 0.6))
BUA_RX = ((0.45, 0.5, 1.0), (BUA_X - 0.1, BUA_Y, 1.15), (BUA_X, BUA_Y, 0.8))
PAY = ((-0.3, -0.6, 1.0), (-0.3, 3.2, 1.2), (-0.5, 3.0, 0.55))
shots([(1, *PW),
       (F(3.7), (0.05, -0.5, 1.0), (-0.1, 3.3, 1.2), (BUD_X, BUD_Y, 0.7)),
       (F(3.78), (0.05, -0.5, 1.0), (-0.1, 3.3, 1.2), (BUD_X, BUD_Y, 0.7)),
       (F(4.18), *CLOSE),                                    # the crash zoom on Buddy's frozen face
       (F(5.0), *CLOSE),
       (F(6.3), *DAB),
       (F(7.0), *DAB),
       (F(11.1), *DAB2),
       (F(12.6) - 8, *TOW),
       (F(12.6) + 14, *TOW),
       (F(13.2), *BUA_RX),
       (F(14.4), *BUA_RX),
       (F(15.2), *PAY),
       (F(18.0), *PAY),
       (FRAMES, *PW)])
kit.punch(rig, F(12.6), 1.2)

# ------------------------------------------------------------------ TEXT (every string is in meta.json)
ov = Overlay(S)
ov.text("BUA JI WANTS", "line", 1, F(2.8), y=0.14)
ov.text("A ₹11,000 GIFT.", "line", 14, F(2.8), y=0.22, hi="₹11,000", pop="slam")
ov.text("TODAY.", "line", 30, F(2.8), y=0.30, pop="slam")
ov.text("FROM BUDDY.", "label", F(2.8), F(5.0), y=0.29, hi="BUDDY")
ov.text("FOR COUSIN PINKY'S WEDDING.", "label", F(2.8) + 3, F(5.0), y=0.35)
ov.text("THE STEEL DABBA.", "line", F(5.0), F(7.0), y=0.18, hi="DABBA", pop="slam")
ov.text("EVERY SALARY DAY:", "label", F(7.0), F(11.2), y=0.15)
ov.text("₹1,000 FOR", "line", F(8.1), F(11.2), y=0.23, hi="₹1,000")
ov.text("FAMILY FUNCTIONS.", "line", F(9.3), F(11.2), y=0.31)
ov.text("₹1,000 × 12", "line", F(11.4), F(14.4), y=0.16, hi="₹1,000")
ov.text("SALARY DAYS", "label", F(11.4) + 3, F(14.4), y=0.24)
ov.text("= ₹12,000", "hero", F(12.6), F(14.4), y=0.34, hi="₹12,000", pop="slam")
ov.text("₹11,000 GIFT:", "line", F(14.4), F(18.0), y=0.17, hi="₹11,000")
ov.text("PAID.", "hero", F(14.4) + 8, F(18.0), y=0.27, pop="slam")
ov.text("₹1,000 STILL LEFT.", "label", F(16.3), F(18.0), y=0.38, hi="₹1,000")
ov.text("WHICH RELATIVE", "line", F(18.0), F(20.6), y=0.16, hi="RELATIVE", pop="slam")
ov.text("IS IN YOUR FAMILY?", "line", F(18.0) + 4, F(20.6), y=0.24)
ov.text("FOLLOW RXT", "line", F(20.6), None, y=0.16, hi="RXT", pop="slam")
ov.text("FOR BETTER", "line", F(20.6) + 4, None, y=0.24)
ov.text("FINANCIAL HEALTH", "line", F(20.6) + 8, None, y=0.32)

render.run(S, ov, render.cli())
