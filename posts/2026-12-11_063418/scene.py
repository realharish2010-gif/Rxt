"""RXT Reel: Kiran's food-app dinners vs a coin stack. Style: 3D Coin City (rooftop terrace).

Run through the pipeline:  python reels_blender.py run <folder> -- --check 1,300,519,700 --out test
The money maths (₹1,20,000 saved a year, an assumed 12% a year, compounded yearly) comes from calc.py;
its results are written into this file as literals because on-screen text must be literal.
"""
import os, sys, math, random
import numpy as np
SKILL = os.environ.get("STYLE_SKILL", os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, SKILL)
import bpy
from mathutils import Vector
import kit, city, real, render
from buddy import Buddy
from typography import Overlay

FRAMES = 720            # round(24 s * 30)
kit.reset(seed=41)
S = render.setup(frames=FRAMES)
S.render.use_motion_blur = False      # the speed budget: no motion blur for the whole Reel
S.cycles.adaptive_threshold = 0.05
real.look(split=0.7, warmth=0.8, halation=0.6, grain=0.014, exposure=0.6, vignette=0.6)
_film_grade = render.GRADE

def _grade_with_text_zone(a):
    """The film grade, plus a soft darkening behind the text zone (y 0.12 to 0.5 from the top) so
    the type stays readable over the glowing windows. The same on every frame."""
    a = _film_grade(a)
    h = a.shape[0]
    y_top = 1.0 - np.arange(h, dtype=np.float32) / h               # pixel rows run bottom-up
    k = np.clip(1.0 - np.abs(y_top - 0.30) / 0.26, 0.0, 1.0)
    a[..., :3] *= (1.0 - 0.34 * k * k * (3 - 2 * k))[:, None, None]
    return a

render.GRADE = _grade_with_text_zone
B = real.B

# ---- timeline (frames, 1-based). Year steps of the climb: year y lands on YF[y-1]
YF = [433, 437, 440, 444, 447, 451, 454, 458, 461, 465, 468, 472, 475, 479, 482, 486, 489, 493, 496, 500, 503, 507, 510, 514, 517]
COINS = [1, 1, 1, 1, 2, 2, 3, 3, 4, 5, 6, 7, 8, 9, 10, 12, 13, 15, 17, 19, 22, 25, 28, 32, 36]   # of 36, true to value
PUT_IN_COINS = 7        # ₹30,00,000 of ₹1,60,00,064 is 7 of 36 coins
SWAP = 215              # the pile of dinner boxes turns into the coin stack
FREEZE = 372            # frozen on "Comment your guess"
REVEAL = 517
CLIMB_END = 521

# --- SET: a rooftop terrace over the city ---
kit.night_sky(horizon="6A4A58", mid="241F4A", top="070B1E", strength=1.0)

PX, KX = -1.15, 0.45    # Kiran's x, and the x of the box pile / put-in stack
TX = 1.85               # the growing tower
Y0 = 0.7

# finer window grids than the street set (the towers here are far away), warm and cool lit windows
def far_facade(name, wall, lit, win_w, floor_h, warm, haze=0.0):
    """city.facade without the grit bump and the glass reflection: far towers only need lit windows,
    and this keeps every frame fast. The wall glows faintly (city light on it), more the further away
    it is (haze), so the skyline reads in layers instead of a black wall."""
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; n = nt.nodes; L = nt.links; n.clear()
    tc = n.new("ShaderNodeTexCoord"); sp = n.new("ShaderNodeSeparateXYZ"); L.new(tc.outputs["Object"], sp.inputs[0])
    add = n.new("ShaderNodeMath"); add.operation = "ADD"; L.new(sp.outputs["X"], add.inputs[0]); L.new(sp.outputs["Y"], add.inputs[1])
    cb = n.new("ShaderNodeCombineXYZ"); L.new(add.outputs[0], cb.inputs["X"]); L.new(sp.outputs["Z"], cb.inputs["Y"])
    br = n.new("ShaderNodeTexBrick"); br.offset = 0; br.squash = 1
    br.inputs["Scale"].default_value = 1; br.inputs["Brick Width"].default_value = win_w; br.inputs["Row Height"].default_value = floor_h
    br.inputs["Mortar Size"].default_value = 0.75; br.inputs["Mortar Smooth"].default_value = 0.04
    br.inputs["Color1"].default_value = (1, 1, 1, 1); br.inputs["Color2"].default_value = (0, 0, 0, 1)
    L.new(cb.outputs[0], br.inputs["Vector"])
    ramp = n.new("ShaderNodeValToRGB"); ramp.color_ramp.interpolation = "CONSTANT"
    es = ramp.color_ramp.elements; es[0].position = 0; es[0].color = (0, 0, 0, 1)
    es[1].position = 1 - lit * 0.5; es[1].color = kit.rgb("FFCF8A")
    e2 = es.new(1 - lit * (0.5 - 0.5 * warm * 0.5)); e2.color = kit.rgb("DFE8FF")
    e3 = es.new(1 - lit * 0.12); e3.color = kit.rgb("FFB060")
    L.new(br.outputs["Color"], ramp.inputs[0])
    em = n.new("ShaderNodeEmission"); em.inputs["Strength"].default_value = 1.25; L.new(ramp.outputs["Color"], em.inputs["Color"])
    wc = [a * (1 - haze) + b * haze for a, b in zip(kit.rgb(wall), kit.rgb("8A6A86"))]
    wl = n.new("ShaderNodeEmission"); wl.inputs["Color"].default_value = wc; wl.inputs["Strength"].default_value = 0.55 + 0.5 * haze
    mix = n.new("ShaderNodeMixShader"); L.new(br.outputs["Fac"], mix.inputs["Fac"])
    L.new(em.outputs[0], mix.inputs[1]); L.new(wl.outputs[0], mix.inputs[2])
    out = n.new("ShaderNodeOutputMaterial"); L.new(mix.outputs[0], out.inputs["Surface"])
    kit.no_light_sampling(m)
    return m

FAC_SPECS = [("3A4560", 0.46, 2.0, 3.2, 0.7), ("4A3F52", 0.42, 1.8, 3.0, 0.5), ("2F3A58", 0.5, 2.4, 3.4, 0.8),
             ("52425A", 0.42, 1.8, 3.1, 0.6), ("30485E", 0.46, 1.6, 2.9, 0.4), ("453F52", 0.38, 2.2, 3.3, 0.6)]
# three distance bands: near, mid, far (hazier and lighter the further away)
BANDS = [[far_facade(f"fz{b}_{i}", *a, haze=h) for i, a in enumerate(FAC_SPECS)] for b, h in enumerate((0.05, 0.3, 0.6))]
facs = BANDS[0]
band = lambda y: BANDS[0] if y < 120 else BANDS[1] if y < 190 else BANDS[2]
# the roof slab: dark wet concrete with mirror puddles that catch the bulbs and the towers
wet = real.wet_ground("2C2D33", puddles=0.6, cobble=False)
kit.cube((0, -1.5, -0.02), (19, 15, 0.04), wet)
kit.cube((0, -1.5, -30.0), (18.6, 14.6, 59.9), facs[0])
joint = kit.mat("101114", 0.6)
for i in range(-3, 4):
    B.box((i * 2.6, -1.5, 0.002), (0.04, 15, 0.004), joint)
for j in range(-2, 3):
    B.box((0, -1.5 + j * 2.8, 0.002), (19, 0.04, 0.004), joint)
# the city around the terrace: towers at the same height as the roof, windows lit, so the view across
# the parapet is a wall of glowing facades, with a taller skyline behind them
tops = []
for _ in range(75):
    x = random.uniform(-190, 190); y = random.uniform(75, 260)
    w, d = random.uniform(16, 36), random.uniform(16, 36)
    top = random.uniform(-2, 40) if y < 130 else random.uniform(15, 120)
    kit.cube((x, y, (top - 70) / 2), (w, d, top + 70), random.choice(band(y)))
    kit.cube((x, y, top + 0.3), (w + 0.5, d + 0.5, 0.6), kit.mat("16171A", 0.8))
    tops.append((x, y, w, d, top))
for x, y, w, d, top in tops:                       # neon strips and a few antenna lights
    r = random.random()
    if r < 0.35 and top > 5:
        kit.cube((x + random.uniform(-w / 3, w / 3), y - d / 2 - 0.1, top - random.uniform(1, 6)), (random.uniform(3, 7), 0.15, 0.5),
                 kit.glow(random.choice(city.NEON), 10))
    elif r < 0.5:
        kit.cube((x, y, top + 4), (0.2, 0.2, 7), kit.mat("16171A", 0.8))
        kit.ball((x, y, top + 7.6), 0.4, kit.glow("red", 16), 8)
for _ in range(14):                                # far skyline
    x = random.uniform(-260, 260); y = random.uniform(280, 420)
    h = random.uniform(90, 200)
    kit.cube((x, y, (h - 70) / 2), (random.uniform(24, 44), random.uniform(24, 44), h + 70), random.choice(BANDS[2]))
for k in range(4):                                 # gradient ad panels (no text, no logos)
    x = random.choice((-1, 1)) * random.uniform(25, 90); y = random.uniform(55, 120)
    cols = random.sample(city.NEON + ["warm", "cool"], 2)
    m = bpy.data.materials.new("bill"); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    tc = nt.nodes.new("ShaderNodeTexCoord"); gr = nt.nodes.new("ShaderNodeTexGradient")
    nt.links.new(tc.outputs["Generated"], gr.inputs["Vector"])
    rp = nt.nodes.new("ShaderNodeValToRGB"); rp.color_ramp.elements[0].color = kit.rgb(cols[0]); rp.color_ramp.elements[1].color = kit.rgb(cols[1])
    nt.links.new(gr.outputs["Fac"], rp.inputs[0])
    em = nt.nodes.new("ShaderNodeEmission"); em.inputs["Strength"].default_value = 3.0
    nt.links.new(rp.outputs["Color"], em.inputs["Color"])
    out = nt.nodes.new("ShaderNodeOutputMaterial"); nt.links.new(em.outputs[0], out.inputs["Surface"])
    kit.no_light_sampling(m)
    kit.plane((x, y - 14, random.uniform(14, 40)), (random.uniform(16, 26), random.uniform(8, 13)), m, rot=(math.pi / 2, 0, 0))

# parapet wall, stair hut, water tank, plants, table and stools on the terrace
conc = kit.mat("5A5B60", 0.7, bump=0.4, scale=8)
B.box((0, 5.15, 0.5), (18, 0.45, 1.0), conc, bev=0.02)
for sx in (-1, 1):
    B.box((sx * 9.0, -1.5, 0.6), (0.5, 13, 1.2), conc)
B.box((-6.8, 3.0, 1.4), (3.2, 3.0, 2.8), kit.mat("6A6560", 0.75, bump=0.4, scale=10))          # stair hut
B.box((-5.18, 3.0, 1.1), (0.05, 1.1, 2.1), kit.mat("0B0C0F", 0.5))                              # its door
B.cyl((4.4, 3.9, 2.3), 1.15, 2.2, kit.mat("6B4A35", 0.7, bump=0.4, scale=14), 20)                 # water tank
for lx in (-0.7, 0.7):
    for ly in (-0.7, 0.7):
        B.cyl((4.4 + lx, 3.9 + ly, 0.6), 0.06, 1.2, kit.mat("2A2D33", 0.4, 0.8), 8)
kit.cube((-5.14, 3.0, 1.1), (0.04, 0.9, 1.9), kit.glow("FFC98A", 5))                              # light spilling from the door
pot, leaf = kit.mat("8A5A3A", 0.8), kit.mat("2E5A2A", 0.8, bump=0.6, scale=40)
for x, y, s in ((3.9, 3.2, 1.0), (-4.6, 3.6, 1.2), (4.5, 1.2, 0.8), (-3.0, 4.2, 0.9)):
    B.cyl((x, y, 0.35 * s), 0.34 * s, 0.7 * s, pot, 14, r2=0.26 * s)
    B.ball((x, y, 0.95 * s), 0.55 * s, leaf, 2, (1, 1, 1.15))
plastic, stool_m = kit.mat("E8E4DA", 0.45), kit.mat("D2452F", 0.5)
metal = kit.mat("8D97A3", 0.3, 0.8)
TBX, TBY = -3.6, 1.7
B.cyl((TBX, TBY, 0.78), 0.78, 0.06, plastic, 28)
B.cyl((TBX, TBY, 0.39), 0.06, 0.78, metal, 10)
B.cyl((TBX, TBY, 0.03), 0.4, 0.06, metal, 16)
for a in (0.6, 2.7, 4.8):
    sx, sy = TBX + 1.15 * math.cos(a), TBY + 1.15 * math.sin(a)
    B.cyl((sx, sy, 0.3), 0.27, 0.06, stool_m, 14)
    B.cyl((sx, sy, 0.15), 0.05, 0.3, metal, 8)
carton, lid = kit.mat("F1EADB", 0.7), kit.mat("E8683A", 0.55)
for i, (bx, by, rz) in enumerate(((TBX - 0.2, TBY + 0.1, 0.2), (TBX + 0.25, TBY - 0.15, -0.3), (TBX + 0.05, TBY + 0.35, 0.5))):
    B.box((bx, by, 0.9 + (i % 2) * 0.0), (0.5, 0.38, 0.14), carton, rz=rz, bev=0.01)
    B.box((bx, by, 0.99), (0.5, 0.2, 0.03), lid, rz=rz)
B.flush("terrace")

# string bulbs across the back: warm bokeh that sells the night terrace
pole = kit.mat("2A2D33", 0.35, 0.8)
for x in (-7.5, 7.5):
    kit.cyl((x, 4.3, 2.2), 0.07, 4.4, pole, 8)
pts = [(-7.5 + 15 * i / 8, 4.3, 4.3 - 0.9 * math.sin(math.pi * i / 8)) for i in range(9)]
kit.tube(pts, 0.015, kit.mat("111111", 0.6))
for i in range(15):
    u = i / 14
    kit.ball((-7.2 + 14.4 * u, 4.3, 4.3 - 0.9 * math.sin(math.pi * u) - 0.14), 0.13, kit.glow("FFC98A", 16), 12)
for i in range(11):   # a nearer, lower string on the left over the table: out-of-focus glow
    u = i / 10
    kit.ball((-7 + 5.5 * u, 2.2, 3.4 - 0.5 * math.sin(math.pi * u)), 0.12, kit.glow("FFB060", 18), 12)
lamp = bpy.data.lights.new("bulbs", "POINT"); lamp.energy = 350; lamp.color = (1, 0.72, 0.42)
lo = bpy.data.objects.new("bulbs", lamp); bpy.context.scene.collection.objects.link(lo); lo.location = (-3.0, 1.0, 3.0)

kit.hero_lights(hero=(PX, Y0, 1.5))

# --- CHARACTERS AND PROPS ---
b = Buddy(loc=(PX, Y0, 0), hat="beanie")
b.hop(20)
kit.shockwave((PX, Y0, 0.05), 24, r=2.6)
b.mood("smug", 1); b.mood("happy", 70); b.mood("bored", 140); b.mood("wink", 196)
b.mood("smug", 250); b.mood("worried", 325); b.mood("wink", 378); b.mood("happy", 433); b.mood("grin", 480)
b.mood("shocked", REVEAL); b.mood("grin", REVEAL + 16); b.mood("wink", 640)
b.pose(1, 66, bob=1)
b.pose(66, 112, bob=1, wave=1)
b.pose(112, 196, bob=1)
b.pose(196, 250, bob=1, point=1)
b.pose(250, 325, bob=1)
b.pose(325, FREEZE, bob=0.6)
b.pose(FREEZE, 433, bob=0.0, point=0.4)        # frozen on "comment your guess"
b.pose(433, REVEAL, bob=1.2, lean=0.3)
b.pose(REVEAL, 560, cheer=1)
b.pose(560, FRAMES, bob=1)
b.hop(REVEAL + 2, 1.1)
b.finish(FRAMES)

# the pile of takeaway boxes: a month of dinners, which turns into a stack of the same height
random.seed(5)
boxes = []
for k in range(24):
    col, row, lvl = k % 2, (k // 2) % 2, k // 4
    o = kit.cube((KX - 0.3 + col * 0.6 + random.uniform(-0.04, 0.04), Y0 - 0.2 + row * 0.5 + random.uniform(-0.04, 0.04), 0.055 + lvl * 0.112),
                 (0.55, 0.42, 0.11), carton, bev=0.01, rz=random.uniform(-0.15, 0.15))
    kit.cube((0, 0, 0.06), (0.55, 0.22, 0.03), lid).parent = o
    kit.show_between(o, 1, SWAP)
    boxes.append(o)
kit.shockwave((KX, Y0, 0.05), SWAP, r=1.8)

def stack(x, y, r, lands, z=0.0):
    """Gold coin stack: coin i lands on frame lands[i] (falls ~10 frames with a small bounce)."""
    h = r * 0.22
    for i, fl in enumerate(lands):
        jx, jy = random.uniform(-0.03, 0.03), random.uniform(-0.03, 0.03)
        zz = z + h / 2 + i * h * 1.02
        c = kit.coin((x + jx, y + jy, zz), r, (0, 0, random.random() * 6))
        start = max(1, fl - 10)
        kit.show_between(c, start)
        for k, dz in zip([0, 3, 6, 8, 10, 12, 14], [6, 3.5, 1.6, 0.4, 0, 0.08, 0]):
            kit.key(c, "location", start + k, (x + jx, y + jy, zz + dz))

# put-in stack (₹30,00,000 = 7 coins), built one coin at a time as the yearly saving is added
stack(KX, Y0, 0.42, [SWAP + 12, 262, 272, 282, 292, 302, 312][:PUT_IN_COINS])
# the growing tower, one coin each time the year-end value passes its share of 36
lands, prev = [], 0
for yf, c in zip(YF, COINS):
    for k in range(c - prev):          # several coins in one year land a frame apart
        lands.append(yf + k)
    prev = c
stack(TX, Y0, 0.42, lands)
kit.confetti((0.2, Y0, 2.4), REVEAL)
kit.rays((0.2, 6, 3.6), REVEAL, end=REVEAL + 90, n=10, strength=0.45)
kit.shockwave((TX, Y0, 0.05), REVEAL, r=2.4)

# --- CAMERA ---
rig = kit.camera(pos=(0, -9.8, 2.3), look=(0.2, 1.0, 3.5), focus=(0, Y0, 1.5), fstop=0.9)
cam, tgt, _ = rig
pose1_cam = cam.location - (tgt.location - cam.location) * 0.2    # where the intro starts: the loop returns here
pose1_tgt = tgt.location.copy()
after = kit.intro(rig, hero=(PX, Y0, 1.5))
kit.move(rig, "push_in", after, 190, 0.45)
kit.move(rig, "drift", 190, 360, 0.3)
kit.move(rig, "rise", 433, 513, 0.3)
kit.punch(rig, REVEAL + 2, 1.2)
kit.move(rig, "pull_back", 540, 640, 0.5)
for o, p in ((cam, pose1_cam), (tgt, pose1_tgt)):                 # a loop ending: back to the opening pose
    kit.key(o, "location", FRAMES, p)

# --- TEXT (every string is in meta.json) ---
ov = Overlay(S)
# hook
ov.text("Guess the number", "line", 1, 70, y=0.15, hi="number")
ov.text("before it shows", "line", 6, 70, y=0.23, pop="slam")
# who and what
ov.text("Meet Kiran.", "line", 70, 196, y=0.15, pop="slam")
ov.text("₹10,000", "hero", 92, 196, y=0.25, hi="₹10,000")
ov.text("a month on", "label", 108, 196, y=0.35)
ov.text("food-app dinners", "label", 140, 196, y=0.4)
# the swap
ov.text("What if it", "line", 196, 250, y=0.15)
ov.text("went into", "line", 203, 250, y=0.23)
ov.text("a coin stack?", "line", 210, 250, y=0.31, hi="coin stack", pop="slam")
# the plain saving
ov.text("₹1,20,000 a year", "label", 250, 325, y=0.15)
ov.text("₹30,00,000", "hero", 284, 331, y=0.25)
ov.text("in 25 years", "label", 262, 331, y=0.35)
# the assumed growth, the guess (frozen) and the disclaimer
ov.text("Plus an assumed", "line", 325, 372, y=0.15)
ov.text("12% a year", "line", 331, 372, y=0.23, hi="12%", pop="slam")
ov.text("Comment", "line", 372, 433, y=0.15)
ov.text("your guess", "line", 378, 433, y=0.23, hi="guess", pop="slam")
ov.text("Illustration at an assumed 12% yearly return.", "small", 325, 628, y=0.395)
ov.text("Real returns vary and aren't guaranteed.", "small", 325, 628, y=0.43)
ov.text("Saved once a year, compounded yearly.", "small", 325, 628, y=0.465)
# the climb: the live ₹ counter, one value per year (₹1,20,000 saved a year, an assumed 12% a year)
ov.text("₹1,20,000", "hero", 433, 437, y=0.215, pop=False)
ov.text("₹2,54,400", "hero", 437, 440, y=0.215, pop=False)
ov.text("₹4,04,928", "hero", 440, 444, y=0.215, pop=False)
ov.text("₹5,73,519", "hero", 444, 447, y=0.215, pop=False)
ov.text("₹7,62,342", "hero", 447, 451, y=0.215, pop=False)
ov.text("₹9,73,823", "hero", 451, 454, y=0.215, pop=False)
ov.text("₹12,10,681", "hero", 454, 458, y=0.215, pop=False)
ov.text("₹14,75,963", "hero", 458, 461, y=0.215, pop=False)
ov.text("₹17,73,079", "hero", 461, 465, y=0.215, pop=False)
ov.text("₹21,05,848", "hero", 465, 468, y=0.215, pop=False)
ov.text("₹24,78,550", "hero", 468, 472, y=0.215, pop=False)
ov.text("₹28,95,976", "hero", 472, 475, y=0.215, pop=False)
ov.text("₹33,63,493", "hero", 475, 479, y=0.215, pop=False)
ov.text("₹38,87,112", "hero", 479, 482, y=0.215, pop=False)
ov.text("₹44,73,566", "hero", 482, 486, y=0.215, pop=False)
ov.text("₹51,30,394", "hero", 486, 489, y=0.215, pop=False)
ov.text("₹58,66,041", "hero", 489, 493, y=0.215, pop=False)
ov.text("₹66,89,966", "hero", 493, 496, y=0.215, pop=False)
ov.text("₹76,12,762", "hero", 496, 500, y=0.215, pop=False)
ov.text("₹86,46,293", "hero", 500, 503, y=0.215, pop=False)
ov.text("₹98,03,848", "hero", 503, 507, y=0.215, pop=False)
ov.text("₹1,11,00,310", "hero", 507, 510, y=0.215, pop=False)
ov.text("₹1,25,52,347", "hero", 510, 514, y=0.215, pop=False)
ov.text("₹1,41,78,629", "hero", 514, 517, y=0.215, pop=False)
ov.text("Year 7: ₹10 lakh!", "label", 454, 488, y=0.13, hi="₹10 lakh!", pop="slam")
ov.text("Year 22: ₹1 crore!", "label", 507, 548, y=0.13, hi="₹1 crore!", pop="slam")
# the reveal
ov.text("₹1,60,00,064", "hero", 517, 628, y=0.215, pop="slam")
ov.text("after 25 years", "label", 526, 628, y=0.315)
# the ending: a comment choice, then the call to action
ov.text("Low or high?", "line", 628, 720, y=0.15, pop="slam")
ov.text("Comment A or B", "label", 634, 720, y=0.23, hi="A or B")
ov.text("Follow RXT", "line", 640, 720, y=0.32, hi="RXT", pop="slam")
ov.text("for better financial health", "label", 662, 720, y=0.39)

render.run(S, ov, render.cli())
