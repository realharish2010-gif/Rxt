"""Define aura: Nani refusing Mamaji's 'secret' tip. A night train, a thunderous uncle, two calm questions.
Places: a wet city platform (the train brakes in), a rust-red sleeper bay, a mint steel vestibule, a moonlit halt,
then the bay again. The camera sways with the train and crash-zooms on Mamaji; it is dead still when Nani speaks.
Everything is computed from the frame number with fixed seeds.
Previews: --fast (half size, few samples) and --only bay,halt (build just those places).
"""
import os, sys, math, random
SKILL = os.environ.get("STYLE_SKILL", os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, SKILL)
FAST = "--fast" in sys.argv
ONLY = ""
if FAST:
    sys.argv.remove("--fast")
if "--only" in sys.argv:
    k_ = sys.argv.index("--only"); ONLY = sys.argv[k_ + 1]; del sys.argv[k_:k_ + 2]
if ONLY:
    os.environ["RXT_SETCHECK"] = "0"
import bpy, bmesh
import numpy as np
from mathutils import Vector, Matrix, Euler
import kit, photo, render, film, inked
import cutout as CUT
import setlib as L
import village as V
from typography import Overlay

FRAMES = 720                                    # 24.0 s
F = film.Director.frame
kit.reset(seed=41)
S = render.setup(frames=FRAMES)
inked.look(warmth=0.15, contrast=1.2)
if FAST:
    S.render.resolution_x, S.render.resolution_y = 405, 720; S.cycles.samples = 8
D = film.Director(S, FRAMES)
OPEN = inked.opening()                          # "vehicle": the night train itself brakes in
want = lambda n: not ONLY or n in ONLY.split(",")

RUST, BLUE, MINT = "8A2F24", "2766C4", "CDE8DA"
NANI = dict(hair="bun", hair_col="#B4B8CC", outfit="saree", outfit_col="#7B55A6", accent_col="#E2A233", glasses=True, bindi=True)
MAMA = dict(hair="quiff", hair_col="#2B2230", outfit="kurta", outfit_col="#3D8BE8", accent_col="#D8483A", mustache=True)
BARB = dict(hair="short", hair_col="#7A4526", outfit="apron", outfit_col="#D86F86", accent_col="#3F7FB8", mustache=True)
CHEK = dict(hair="short", hair_col="#4A3A34", hat="cap", hat_col="#F1ECDD", outfit="jacket", outfit_col="#4C5F7C", accent_col="#C23B30", tie=True)
AUNT = dict(hair="bob", hair_col="#33262A", outfit="saree", outfit_col="#E07B34", accent_col="#C8385E", bindi=True)
STUD = dict(hair="short", hair_col="#3A2A24", outfit="tshirt", outfit_col="#E9C23F", accent_col="#3B74B5", glasses=True)

for k_ in (NANI, MAMA, BARB, CHEK, AUNT, STUD):
    k_["cut"] = 3                               # drawings are cached per look: a new number redraws them after a change below

# extra arm poses for this story, in the drawing's own units
CUT.POSES.update({
    "roll":  ((-350, 1010), (-185, 1200), 150, "fist"),        # both hands on the rolling pin
    "offer": ((-410, 1040), (-400, 860), -20, "rest"),         # holding something out
    "ear":   ((-430, 820), (-285, 520), 40, "fist"),           # phone at the ear
    "whisper": ((-440, 900), (-250, 640), 20, "palm"),         # a hand cupped beside the mouth
})


# the big open mouth: keep its red inside the lips
class _Pen:
    def __init__(self, d): self._d = d
    def __getattr__(self, k): return getattr(self._d, k)
    def rectangle(self, box, fill=None, **kw):
        if fill == (214, 92, 100, 255):
            x0, y0, x1, _ = box; k = (x1 - x0) / 124.0; mx = (x0 + x1) / 2
            a = [math.radians(28 + 124 * i / 24) for i in range(25)]
            return self._d.polygon([(mx + 62 * k * math.cos(q), y0 + (45 * math.sin(q) - 21) * k) for q in a], fill=fill)
        return self._d.rectangle(box, fill=fill, **kw)
_face, _hair, _ell = CUT.face, CUT.hair_front, CUT.ell


def face(d, look, st, cx, cy, side=0):
    if look.get("mustache") and st.get("mouth", "closed") in ("closed", "smirk"):
        st = dict(st, mouth="flat")                             # a curved closed mouth would merge with the moustache
    return _face(_Pen(d), look, st, cx, cy, side)


def hair_front(d, look, cx, cy, side=0):
    """Nani's bun sits a little lower and rounder, so its top is not cut off, with one neat parting line."""
    h, top = look.get("hair"), cy - CUT.HR
    inner = [("arc", (cx - 30, top + 130), 150, 80, 200, 300), ("arc", (cx + 40, top + 135), 130, 70, 235, 335)]
    if h in ("bob", "short"):                                   # strands stay inside the hair
        return [q for q in _hair(d, look, cx, cy, side) if q[0] != "arc"] + inner
    if h != "bun":
        return _hair(d, look, cx, cy, side)
    CUT.ell = lambda d, c, rx, ry, **k: _ell(d, (c[0], c[1] + 40), rx, 66, **k) if ry == 85 else _ell(d, c, rx, ry, **k)
    try:
        lines = _hair(d, look, cx, cy, side)
    finally:
        CUT.ell = _ell
    return [q for q in lines if q[0] != "arc"] + [("arc", (cx, top - 28), 58, 36, 200, 340)] + inner


CUT.face, CUT.hair_front = face, hair_front


# ------------------------------------------------------------------ small tools
def pl(col, rough=0.55, metal=0.0): return photo.plain(col, rough, metal)
def steel(): return photo.steel("B9B7B1", 0.26)
def brass(): return inked._noise_mat("brass", "B58B47", 0.3, metal=1.0, var=0.14, scale=6)
def iron():  return pl("2B2A2B", 0.5, 0.6)


def mesh_obj(name, verts, faces, mats, midx=None, smooth=False):
    me = bpy.data.meshes.new(name); me.from_pydata(verts, [], faces)
    for m in (mats if isinstance(mats, (list, tuple)) else [mats]):
        me.materials.append(m)
    if midx is not None:
        me.polygons.foreach_set("material_index", np.array(midx, np.int32))
    if smooth:
        me.shade_smooth()
    me.update(calc_edges=True)
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
    return o


def ring(loc, R, r, m, rot=(0, 0, 0), maj=40, mn=8):
    P = [((R + r * math.cos(b)) * math.cos(a), (R + r * math.cos(b)) * math.sin(a), r * math.sin(b))
         for a in (math.tau * i / maj for i in range(maj)) for b in (math.tau * j / mn for j in range(mn))]
    Q = [(i * mn + j, ((i + 1) % maj) * mn + j, ((i + 1) % maj) * mn + (j + 1) % mn, i * mn + (j + 1) % mn) for i in range(maj) for j in range(mn)]
    o = mesh_obj("ring", P, Q, m, smooth=True); o.location = loc; o.rotation_euler = rot
    return o


def group(fn, loc=(0, 0, 0), rz=0.0):
    before = set(bpy.data.objects); fn(); new = [o for o in bpy.data.objects if o not in before]
    e = kit.empty(loc, "grp")
    for o in new:
        if o.parent is None:
            o.parent = e
    e.rotation_euler = (0, 0, rz)
    return e


def key_loc(o, f, v): o.location = v; o.keyframe_insert("location", frame=f)
def key_rot(o, f, v): o.rotation_euler = v; o.keyframe_insert("rotation_euler", frame=f)
def key_w(l, f, e): l.data.energy = e; l.data.keyframe_insert("energy", frame=f)


VIS = {}
def vis(obj, *spans):
    """Shown only between these times (seconds), and only while whatever it is attached to is shown."""
    VIS[getattr(obj, "g", obj)] = [(max(1, F(a)), F(b)) for a, b in spans]


def apply_vis():
    done = set()
    for root in list(VIS):
        for c in [root, *root.children_recursive]:
            if c in done:
                continue
            done.add(c); sets = []; p = c
            while p is not None:
                if p in VIS:
                    sets.append(VIS[p])
                p = p.parent
            on = lambda f: all(any(a <= f < b for a, b in s) for s in sets)
            for f in sorted({1} | {q for s in sets for ab in s for q in ab if q <= FRAMES}):
                c.hide_render = c.hide_viewport = not on(f)
                c.keyframe_insert("hide_render", frame=f); c.keyframe_insert("hide_viewport", frame=f)


def hidden_lamp(loc, target, watts, col="FFD8A8", angle=100, r=0.16):
    """A lamp of the place that stands just outside the picture (the aisle's tube light, the next platform lamp)."""
    return photo.lamp(loc, target, watts, col, angle=angle, r=r, hood=None, beam=0.0)


class Actor(inked.Cutout):
    """A cutout who can roll dough: both hands push the pin to and fro between two times."""
    rolls = ()

    def face(self, f, **kw):                                    # what is set for the start is set well before it, so frame 1 is already acted
        super().face(-99 if f <= 1 else f, **kw)

    def gesture(self, f, *a, **kw):
        super().gesture(-99 if f <= 1 else f, *a, **kw)

    def state(self, f):
        st = super().state(f)
        for a, b in self.rolls:
            if a <= f <= b and "arms" in st:
                q = round(3 * math.sin((f - a) * 0.42)) / 3
                for s in ("left", "right"):
                    e, h, ang, kind = CUT.arm_pose("roll", s)
                    st["arms"][s] = (e, (h[0], h[1] + 34 * q), ang, kind)
        return st


def seated(name, look, x, y, hip, height, seed):
    """Someone sitting with their hips at height `hip`."""
    c = Actor(name, (x, y, hip - (1990 - 1330) / 1840 * height + 0.06), height=height, look=look, seed=seed)
    c.sit(0)
    return c


def moon(cam, head, far=4.2, r=0.115, strength=0.2, dz=0.0):
    """The full moon exactly behind someone's head, seen from this camera: Nani's aura."""
    m = bpy.data.materials.get(f"moon_{strength}")
    if not m:
        m = bpy.data.materials.new(f"moon_{strength}"); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); N, C = nt.nodes, nt.links.new
        tc = N.new("ShaderNodeTexCoord"); z = N.new("ShaderNodeTexNoise"); z.inputs["Scale"].default_value = 1.5; z.inputs["Detail"].default_value = 7; C(tc.outputs["Generated"], z.inputs["Vector"])
        rp = N.new("ShaderNodeValToRGB"); rp.color_ramp.elements[0].position = 0.38; rp.color_ramp.elements[1].position = 0.62
        rp.color_ramp.elements[0].color = kit.rgb("B9B49C"); rp.color_ramp.elements[1].color = kit.rgb("FFF6DC"); C(z.outputs["Fac"], rp.inputs["Fac"])
        e = N.new("ShaderNodeEmission"); e.inputs["Strength"].default_value = strength; C(rp.outputs["Color"], e.inputs["Color"])
        o = N.new("ShaderNodeOutputMaterial"); C(e.outputs[0], o.inputs["Surface"]); kit.no_light_sampling(m)
    c, h = Vector(cam), Vector(head) + Vector((0, 0, dz)); d = (h - c).normalized()
    o = kit.ball(c + d * far, r * far, m, 48); o.visible_shadow = o.visible_diffuse = False; o["photo_far"] = 1
    return o


def moonlight(az, el, power=0.05, col=(0.62, 0.77, 1.0)):
    d = bpy.data.lights.new("moonlight", "SUN"); d.energy = power; d.color = col; d.angle = math.radians(0.6)
    o = bpy.data.objects.new("moonlight", d); bpy.context.scene.collection.objects.link(o)
    a, e = math.radians(az), math.radians(el)
    o.rotation_euler = Vector((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e))).to_track_quat("Z", "Y").to_euler()
    return o


# ------------------------------------------------------------------ props the story follows
def roti_mat():
    m = bpy.data.materials.get("roti")
    if m:
        return m
    m = bpy.data.materials.new("roti"); m.use_nodes = True; m["rxt_up"] = m["ph_ripe"] = 1; nt = m.node_tree; N, C = nt.nodes, nt.links.new; b = N["Principled BSDF"]
    tc = N.new("ShaderNodeTexCoord"); z = N.new("ShaderNodeTexNoise"); z.inputs["Scale"].default_value = 26; z.inputs["Detail"].default_value = 3; C(tc.outputs["Object"], z.inputs["Vector"])
    rp = N.new("ShaderNodeValToRGB"); e = rp.color_ramp.elements; e[0].position = 0.40; e[0].color = kit.rgb("E9CB93"); e[1].position = 0.70; e[1].color = kit.rgb("6E3D1C"); q = e.new(0.57); q.color = kit.rgb("D9AE6C")
    C(z.outputs["Fac"], rp.inputs["Fac"]); C(rp.outputs["Color"], b.inputs["Base Color"]); b.inputs["Roughness"].default_value = 0.8
    bp = N.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.5; bp.inputs["Distance"].default_value = 0.006; C(z.outputs["Fac"], bp.inputs["Height"]); C(bp.outputs[0], b.inputs["Normal"])
    return m


def roti(loc, r=0.12, rot=(0, 0, 0), seed=0):
    """A soft, slightly puffed round of bread with an uneven edge."""
    rng = random.Random(seed); n, k = 40, 6; P, Q = [(0, 0, 0.010)], []
    ed = [1 + 0.03 * math.sin(3 * t * math.tau / n + seed) + rng.uniform(-.012, .012) for t in range(n)]
    for i in range(1, k + 1):
        for t in range(n):
            a = t * math.tau / n; q = i / k * r * ed[t]
            P.append((q * math.cos(a), q * math.sin(a), 0.010 * (1 - (i / k) ** 3) + 0.0035 * math.sin(a * 2 + i + seed)))
    Q += [(0, 1 + t, 1 + (t + 1) % n) for t in range(n)]
    for i in range(k - 1):
        Q += [(1 + i * n + t, 1 + (i + 1) * n + t, 1 + (i + 1) * n + (t + 1) % n, 1 + i * n + (t + 1) % n) for t in range(n)]
    o = mesh_obj("roti", P, Q, roti_mat(), smooth=True); md = o.modifiers.new("t", "SOLIDIFY"); md.thickness = 0.006
    o.location = loc; o.rotation_euler = rot
    return o


def rolling_pin():
    """Origin at its left handle."""
    def b():
        w = inked.dark_wood("B98552")
        inked.cyl((0.15, 0, 0), 0.021, 0.21, w, rot=(0, math.pi / 2, 0), verts=24, bevel=0.3)
        for x in (0.02, 0.28):
            inked.cyl((x, 0, 0), 0.011, 0.07, w, rot=(0, math.pi / 2, 0), verts=16, bevel=0.4)
    return group(b)


def phone(strength=0.12):
    def b():
        inked.box((0, 0, 0), (0.085, 0.014, 0.17), pl("17181C", 0.25), bevel=0.4, seg=4)
        g = kit.cube((0, -0.0085, 0), (0.074, 0.002, 0.15), kit.glow("BFE4FF", strength)); g.visible_shadow = False
        kit.cube((0, -0.0100, 0.02), (0.034, 0.001, 0.034), kit.glow("37C26B", strength * 1.6))
    return group(b)


def scissors():
    def b():
        st = pl("C9CCD0", 0.18, 1.0); red = pl("C23B30", 0.35)
        for s in (-1, 1):
            inked.box((s * 0.012, s * 0.002, 0.075), (0.014, 0.003, 0.15), st, rot=(0, s * 0.16, 0), bevel=0.3)
            ring((s * 0.03, 0, -0.035), 0.024, 0.006, red, rot=(math.pi / 2, 0, 0), maj=24)
        inked.cyl((0, -0.004, 0.01), 0.006, 0.01, brass(), rot=(math.pi / 2, 0, 0), verts=12)
    return group(b)


def comb():
    def b():
        m = pl("E8B23E", 0.35)
        inked.box((0, 0, 0), (0.19, 0.008, 0.022), m, bevel=0.3)
        for k in range(22):
            kit.cube((-0.088 + k * 0.0083, 0, -0.026), (0.004, 0.005, 0.036), m)
    return group(b)


def trunk(loc, size, col, rz=0.0):
    """A pressed steel trunk: ribs, corner plates, hasps."""
    def b():
        w, d, h = size; m = L.surface("rusty_painted_metal", 1.0, tint=col, keep=0.25, coords="object"); s = steel()
        inked.box((0, 0, h * 0.4), (w, d, h * 0.8), m, bevel=0.05); inked.box((0, 0, h * 0.9), (w + 0.012, d + 0.012, h * 0.2), m, bevel=0.1)
        for k in range(-2, 3):
            inked.box((k * w * 0.19, -d / 2 - 0.003, h * 0.38), (0.018, 0.012, h * 0.62), m, bevel=0.4)
        for x in (-1, 1):
            for z in (0.03, h * 0.77):
                inked.box((x * (w / 2 - 0.025), -d / 2 - 0.004, z), (0.06, 0.014, 0.05), s, bevel=0.25)
            inked.box((x * w * 0.27, -d / 2 - 0.012, h * 0.78), (0.045, 0.014, 0.075), s, bevel=0.25)
        ring((0, -d / 2 - 0.02, h * 0.5), 0.05, 0.007, s, rot=(math.pi / 2 - 0.4, 0, 0), maj=24)
    return group(b, loc, rz)


def suitcase(loc, size=(0.78, 0.42, 0.17), col="7A4A2C", rz=0.0):
    """An old leather suitcase lying flat."""
    def b():
        w, d, h = size; m = L.surface("brown_leather", 0.7, tint=col, keep=0.3, coords="object"); br = brass(); dk = L.surface("brown_leather", 0.5, tint="4A2A1A", keep=0.3, coords="object")
        inked.box((0, 0, h * 0.5), (w, d, h), m, bevel=0.16, seg=4)
        inked.box((0, 0, h * 0.62), (w + 0.006, d + 0.006, 0.012), dk, bevel=0.2)
        for x in (-1, 1):
            inked.box((x * w * 0.3, 0, h * 0.5), (0.045, d + 0.012, h + 0.012), dk, bevel=0.2)
            inked.box((x * w * 0.3, -d / 2 - 0.012, h * 0.55), (0.055, 0.012, 0.05), br, bevel=0.25)
        photo.cable([(-0.08, -d / 2 - 0.01, h * 0.45), (-0.06, -d / 2 - 0.05, h * 0.45), (0.06, -d / 2 - 0.05, h * 0.45), (0.08, -d / 2 - 0.01, h * 0.45)], 0.012, m=dk, sag=0)
    return group(b, loc, rz)


# ------------------------------------------------------------------ the blue sleeper train
def glow_inside():
    """What shows through the coach windows: a warm lit bay, brighter near its lamp, broken up by berths."""
    m = bpy.data.materials.get("coach_in")
    if m:
        return m
    m = bpy.data.materials.new("coach_in"); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); N, C = nt.nodes, nt.links.new
    tc = N.new("ShaderNodeTexCoord"); z = N.new("ShaderNodeTexNoise"); z.inputs["Scale"].default_value = 0.9; z.inputs["Detail"].default_value = 2; C(tc.outputs["Object"], z.inputs["Vector"])
    rp = N.new("ShaderNodeValToRGB"); rp.color_ramp.elements[0].position = 0.35; rp.color_ramp.elements[1].position = 0.7
    rp.color_ramp.elements[0].color = kit.rgb("8A5A34"); rp.color_ramp.elements[1].color = kit.rgb("FFD59A"); C(z.outputs["Fac"], rp.inputs["Fac"])
    e = N.new("ShaderNodeEmission"); e.inputs["Strength"].default_value = 0.10; C(rp.outputs["Color"], e.inputs["Color"])
    o = N.new("ShaderNodeOutputMaterial"); C(e.outputs[0], o.inputs["Surface"]); kit.no_light_sampling(m)
    return m


def coach(x0, x1, doors, wins, z0=0.75, bogies=(), dw=1.5, seed=3):
    """A sleeper coach seen from the platform. Its side is the plane y = 0 facing -y, it runs along x, its floor is at z0.
    doors: centres of open doorways; wins: centres of barred windows. Returns (rig, wheels)."""
    rng = random.Random(seed); before = set(bpy.data.objects); wheels = []
    B = L._Boxes(); P = inked.car_paint(BLUE); P2 = inked.car_paint("A9C4D6"); al = pl("A9ABAA", 0.35, 0.9); dk = pl("23242A", 0.7); fe = L.surface("rusty_metal_02", 0.8, coords="object")
    T, H0, H1 = 0.09, z0 - 0.22, z0 + 2.3; ww, wb, wt = 0.98, z0 + 0.98, z0 + 1.62
    holes = [(d, dw, z0, z0 + 2.06) for d in doors] + [(w, ww, wb, wt) for w in wins]
    xs = sorted({x0, x1} | {q for c, w, *_ in holes for q in (c - w / 2, c + w / 2)})
    def band(a, b, zlo, zhi):                                   # blue body, a pale stripe under and over the windows
        for lo, hi, m in ((H0, z0 + 0.72, P), (z0 + 0.72, z0 + 0.86, P2), (z0 + 0.86, z0 + 1.78, P), (z0 + 1.78, z0 + 1.88, P2), (z0 + 1.88, H1, P)):
            p, q = max(lo, zlo), min(hi, zhi)
            if q - p > 1e-3:
                B.box(((a + b) / 2, T / 2, (p + q) / 2), (b - a, T, q - p), m)
    for a, b in zip(xs, xs[1:]):
        h = [q for q in holes if q[0] - q[1] / 2 < (a + b) / 2 < q[0] + q[1] / 2]
        if h:
            band(a, b, H0, h[0][2]); band(a, b, h[0][3], H1)
        else:
            band(a, b, H0, H1)
    free = lambda x: all(abs(x - d) > dw / 2 + 0.12 for d in doors)
    x = x0 + 0.5
    while x < x1:                                               # panel seams with their rivets
        if free(x) and all(abs(x - w) > ww / 2 + 0.08 for w in wins):
            B.box((x, -0.002, (H0 + H1) / 2), (0.012, 0.006, H1 - H0), dk)
            for k in range(13):
                for s in (-0.035, 0.035):
                    B.box((x + s, -0.004, H0 + 0.1 + k * 0.19), (0.014, 0.010, 0.014), P)
        x += 0.72
    for z in (z0 + 0.12, z0 + 0.28, z0 + 0.44):                 # pressed ribs
        a = x0
        for d in sorted(doors) + [x1 + dw]:
            b = min(d - dw / 2 - 0.12, x1)
            if b > a:
                B.box(((a + b) / 2, -0.008, z), (b - a, 0.022, 0.035), P)
            a = d + dw / 2 + 0.12
    B.box(((x0 + x1) / 2, -0.03, H1 + 0.02), (x1 - x0, 0.09, 0.05), al)      # rain gutter
    for w in wins:
        for s in (-1, 1):
            B.box((w + s * (ww / 2 + 0.02), -0.012, (wb + wt) / 2), (0.05, 0.05, wt - wb + 0.1), al)
            B.box((w, -0.012, (wb + wt) / 2 + s * ((wt - wb) / 2 + 0.025)), (ww + 0.09, 0.055, 0.05), al)
        for k in range(5):
            B.box((w, 0.035, wb + (k + 0.7) * (wt - wb) / 5.4), (ww, 0.014, 0.014), al)
        if rng.random() < 0.35:
            B.box((w, 0.07, wt - 0.14), (ww, 0.02, 0.3), pl("7C8C95", 0.5, 0.2))
        for k in range(rng.choice((1, 2, 2))):                    # berth ends and bags inside
            q = w + rng.uniform(-.4, .4); B.box((q, 0.42, wb + 0.12), (rng.uniform(.1, .3), 0.12, rng.uniform(.3, .7)), pl(rng.choice(("5A2A22", "3A3440", "4A5A62")), 0.8))
    seg = sorted([x0] + [q for d in doors for q in (d - dw / 2 - 0.25, d + dw / 2 + 0.25)] + [x1])
    for a, b in zip(seg[::2], seg[1::2]):
        if b > a:
            g = kit.cube(((a + b) / 2, 0.9, z0 + 1.3), (b - a, 0.02, 1.3), glow_inside()); g.visible_shadow = False
    for d in doors:                                             # a real entrance behind each doorway
        cream = L.surface("green_metal_rust", 1.6, tint="DDD3C6", keep=0.10, coords="object"); fl = L.surface("metal_plate", 0.7, tint="55565A", keep=0.3, coords="object")
        B.box((d, 0.85, z0 - 0.03), (dw + 0.5, 1.7, 0.06), fl); B.box((d, 0.85, z0 + 2.2), (dw + 0.5, 1.7, 0.05), cream); B.box((d, 1.62, z0 + 1.1), (dw + 0.5, 0.05, 2.2), cream)
        for s in (-1, 1):
            B.box((d + s * (dw / 2 + 0.22), 0.88, z0 + 1.1), (0.05, 1.55, 2.2), cream)
            B.box((d + s * (dw / 2 + 0.03), -0.01, z0 + 1.03), (0.07, 0.06, 2.1), al)
            kit.cyl((d + s * (dw / 2 + 0.13), -0.09, z0 + 1.0), 0.019, 1.5, steel(), v=14, smooth=True)
            for z in (z0 + 0.27, z0 + 1.73):
                kit.cyl((d + s * (dw / 2 + 0.13), -0.045, z), 0.014, 0.1, steel(), v=10, rot=(math.pi / 2, 0, 0))
        B.box((d, -0.01, z0 + 2.09), (dw + 0.14, 0.06, 0.07), al)
        for z, y in ((z0 - 0.02, -0.1), (z0 - 0.33, -0.17)):
            B.box((d - 0.4, y, z), (dw + 1.35, 0.26, 0.035), fe)
        B.box((d, -0.235, z0 - 0.02), (dw + 0.1, 0.02, 0.045), pl("D9A52C", 0.6))
        for s in (-1.3, 0.72):
            B.box((d + s, -0.06, z0 - 0.2), (0.04, 0.05, 0.42), fe)
    n = 22; V_ = []                                             # the domed roof
    for x in (x0, x1):
        V_ += [(x, -0.03 + 3.0 * k / n, H1 + 0.03 + 0.62 * math.sin(math.pi * k / n) ** 0.6) for k in range(n + 1)]
    mesh_obj("roof", V_, [(k, k + 1, n + 2 + k, n + 1 + k) for k in range(n)], L.surface("worn_corrugated_iron", 2.0, tint="8D9296", keep=0.3, coords="object"), smooth=True)
    for k in range(int((x1 - x0) / 1.7)):
        B.box((x0 + 0.9 + k * 1.7, 0.75, H1 + 0.62), (0.32, 0.32, 0.12), fe)
    B.box(((x0 + x1) / 2, 1.4, z0 - 0.32), (x1 - x0, 2.2, 0.22), dk)
    for c in bogies:                                            # wheels, axle boxes, springs, brake gear
        B.box((c, 0.22, 0.34), (3.0, 0.12, 0.2), fe); B.box((c, 0.12, 0.5), (0.5, 0.2, 0.22), fe)
        for ax in (-1.1, 1.1):
            e = kit.empty((c + ax, 0.33, 0.22), "wheel"); wheels.append(e)
            for o in (kit.cyl((0, 0, 0), 0.42, 0.10, pl("6E6862", 0.35, 0.9), v=56, rot=(math.pi / 2, 0, 0), bev=0.012, smooth=True), kit.cyl((0, 0.06, 0), 0.46, 0.035, fe, v=56, rot=(math.pi / 2, 0, 0)),
                      kit.cyl((0, -0.06, 0), 0.13, 0.08, fe, v=24, rot=(math.pi / 2, 0, 0)), *[kit.cube((0.2 * math.cos(a), -0.052, 0.2 * math.sin(a)), (0.09, 0.02, 0.09), dk) for a in (0, math.pi / 2, math.pi, math.pi * 1.5)]):
                l = o.location.copy(); o.parent = e; o.location = l
            B.box((c + ax, 0.15, 0.24), (0.3, 0.2, 0.26), fe); B.box((c + ax - 0.5, 0.2, 0.2), (0.07, 0.14, 0.34), pl("6A3A26", 0.8))
            for s in (-0.27, 0.27):
                photo.cable([(c + ax + s + 0.055 * math.cos(t), 0.13 + 0.055 * math.sin(t), 0.12 + t * 0.0088) for t in np.linspace(0, 5 * math.tau, 60)], 0.011, m=iron(), sag=0)
        photo.cable([(c - 1.7, 0.1, 0.42), (c - 0.4, 0.06, 0.34), (c + 0.4, 0.06, 0.34), (c + 1.7, 0.1, 0.42)], 0.017, m=dk, sag=0.05)
    B.flush("coach")
    rig = kit.empty((0, 0, 0), "train")
    for o in bpy.data.objects:
        if o not in before and o is not rig and o.parent is None:
            o.parent = rig
    return rig, wheels


def entrance_lamp(rig, x, z0=0.75, watts=5.0, halo=None):
    """The round lamp inside a doorway; halo = where it sits on the back wall."""
    before = set(bpy.data.objects); photo.bulb((x, 0.8, z0 + 2.02), watts, "FFCB8A", r=0.05)
    for o in bpy.data.objects:                                  # only this lamp: the other places keep theirs
        if o not in before and o.parent is None:
            o.parent = rig
    if halo:
        ring(halo, 0.52, 0.03, brass(), rot=(math.pi / 2, 0, 0), maj=64).parent = rig
        g = kit.cyl(halo, 0.51, 0.03, kit.glow("FFE6B8", 0.17), v=56, rot=(math.pi / 2, 0, 0)); g.parent = rig; g.visible_shadow = False


def sparks(at, f0, f1, dirn, seed=5, per=9):
    """Brake sparks flung off a wheel: short glowing streaks on true arcs. at(f) = the contact point."""
    rng = random.Random(seed); proto = None; m = kit.glow("FFA63A", 5.0)
    for f in range(f0, f1 + 1, 2):
        for _ in range(per):
            if proto is None:
                proto = kit.ball((0, 0, -60), 1.0, m, 6); o = proto; o.visible_shadow = False
            else:
                o = kit.instance(proto, (0, 0, -60)); o.animation_data_clear()      # (a copy would share the first spark's flight)
            r = rng.uniform(0.005, 0.011); o.scale = (r, r, r * rng.uniform(5, 11))
            v = Vector((dirn * rng.uniform(1.2, 4.2), -rng.uniform(0.4, 2.4), rng.uniform(0.5, 2.6))); p0 = Vector(at(f)); life = rng.randint(6, 13)
            key_loc(o, max(0, f - 1), (0, 0, -60))
            for k in range(life + 1):
                t = (k + 0.5) / 30; p = p0 + v * t + Vector((0, 0, -4.9 * t * t)); u = v + Vector((0, 0, -9.8 * t))
                key_loc(o, f + k, p if p.z > -0.25 else (0, 0, -60)); key_rot(o, f + k, u.to_track_quat("Z", "Y").to_euler())
            key_loc(o, f + life + 1, (0, 0, -60))


# ================================================================== PLACE 1: the city platform, the train brakes in
STOP, RUN = F(1.35), 3.4                                          # it slides the last 3.4 m into the picture
def train_x(f):
    u = min(1.0, max(0.0, (f - 1) / (STOP - 1)))
    k = f - STOP
    return RUN * (1 - u) ** 2.4 + (0.035 * math.exp(-k / 6) * math.sin(k * 0.55) if k > 0 else 0.0)


with D.place("station", exposure=2.7):
    if want("station"):
        photo.light("night_lamps")
        fino = Actor("fino", (-0.98, -0.24, 0.75), height=1.72, look=inked.MR_FINO, seed=1)
        nani = Actor("nani", (-0.12, 0.05, 0.75), height=1.5, look=NANI, seed=2)
        mama = Actor("mama", (0.60, 0.22, 0.75), height=1.66, look=MAMA, seed=3)
        rig, wheels = coach(-11.0, 14.0, (0.0,), (-1.75, -2.95, -4.15, -5.35, -6.6, 1.75, 2.95, 4.15, 5.35, 6.55, 7.75, 8.95, 10.2, 11.4), bogies=(1.7, -4.6))
        entrance_lamp(rig, 0.0, watts=3.2, halo=(0.155, 1.57, 2.13))
        for c in (fino, nani, mama):
            c.g.parent = rig
        rig.location = (0, 2.0, 0)
        for f in range(1, STOP + 40):
            key_loc(rig, f, (train_x(f), 2.0, 0))
            for w in wheels:
                key_rot(w, f, (0, (train_x(f) - RUN) / 0.42 * 0.55, 0))
        # brake sparks and steam off the locked wheels
        sparks(lambda f: (0.6 + train_x(f), 1.76, 0.02), -8, STOP - 4, -1, seed=5, per=12)
        sparks(lambda f: (2.8 + train_x(f), 1.80, -0.05), -6, STOP - 6, -1, seed=8, per=6)
        photo.smoke(lambda f: (1.3 + train_x(f), 1.85, 0.0), -14, STOP + 6, every=2, life=34, r0=0.12, r1=0.62, rise=0.5, push=(-0.7, -0.5, 0), spread=0.16, col="E9E4DC", density=0.65, seed=3)
        photo.smoke(lambda f: (-2.4 + train_x(f), 1.85, 0.0), -10, STOP + 12, every=3, life=36, r0=0.1, r1=0.55, rise=0.45, push=(-0.4, -0.4, 0), spread=0.16, col="E9E4DC", density=0.5, seed=4)
        # the wet platform, its edge, the track
        plat = L.surface("concrete_tiles_02", 1.6, tint="8B8378", keep=0.5, wet=0.85, dirt=0.0)
        kit.plane((2, -3.7, 0.0), (50, 10.6), plat); kit.cube((2, 1.58, -0.14), (50, 0.10, 0.28), L.surface("rough_concrete", 1.2, tint="9A8F7E", keep=0.4)); kit.cube((2, 1.3, 0.003), (50, 0.22, 0.012), L.surface("rough_concrete", 1.0, tint="D9A52C", keep=0.2, wet=0.4))
        kit.plane((2, 5.0, -0.34), (60, 7), L.surface("gravel_floor", 1.4, tint="6A6058", keep=0.5)); kit.cube((2, 2.34, -0.24), (50, 0.07, 0.12), pl("8A8580", 0.3, 0.9))
        # canopy: iron columns with brackets, trusses, corrugated roof, enamel lamps
        gi = L.surface("rusty_painted_metal", 1.1, tint="2F6A5C", keep=0.35, dirt=0.3)
        for x in (0.4, 2.2, 4.0, 5.8, 7.6):                    # small lamps along the far side of the roof
            photo.bulb((x, 3.3, 4.16), 1.6, "FFC27A", r=0.05)
        for x in (-8.05, -2.45, 3.2, 8.9):
            for y in (0.55, -5.0):
                kit.cyl((x, y, 2.1), 0.075, 4.2, gi, v=24, smooth=True); kit.cyl((x, y, 0.18), 0.14, 0.36, gi, v=24, bev=0.03); kit.cyl((x, y, 3.55), 0.12, 0.08, gi, v=24, bev=0.02)
                for s in (-1, 1):
                    photo.cable([(x, y, 3.3), (x + s * 0.35, y, 3.85), (x + s * 0.95, y, 4.12)], 0.028, m=gi, sag=0)
            kit.cube((x, 0.0, 4.2), (0.12, 14.0, 0.16), gi)
        for y in (6.4, 5.0, 3.6, 2.2, 0.9, -0.9, -2.7, -4.5):
            kit.cube((2, y, 4.3), (40, 0.09, 0.11), gi)
        kit.cube((2, 0.6, 4.42), (40, 15.0, 0.05), L.surface("corrugated_iron_02", 1.6))
        for x, y, w in ((-2.35, 0.15, 34), (0.75, -0.1, 34), (3.9, 0.2, 30), (7.2, 0.2, 30), (10.8, 0.2, 26)):
            photo.lamp((x, y, 3.32), (x + 0.1, y + 0.75, 0.6), w, "FFBE74", angle=128, r=0.06, beam=0.0); photo.cable([(x, y, 3.5), (x, y, 4.3)], 0.009, sag=0)
        hidden_lamp((-3.4, -2.4, 3.0), (-0.1, 2.0, 1.7), 40, "FFC98C", angle=80)
        hidden_lamp((5.2, -2.6, 2.6), (0.4, 2.0, 1.4), 75, "7FA8FF", angle=80, r=0.4)     # cool moonlight coming in under the open end of the roof
        # luggage, trolleys, a tea stand's crates: near the lens and along the edge
        trunk((-1.35, 0.55, 0), (0.62, 0.4, 0.34), "7A3B2C", rz=0.5); suitcase((-1.33, 0.53, 0.34), (0.56, 0.36, 0.15), rz=0.8)
        trunk((0.25, 0.75, 0), (0.66, 0.42, 0.36), "2F6A5C", rz=0.3);L.prop("cardboard_box_01", (0.95, 0.85, 0), rz=0.3); L.prop("wicker_basket_01", (0.95, 0.85, 0.3), rz=1.1)
        for x, y, m, rz in ((3.75, 0.95, "painted_wooden_bench", 0.0),(4.6, 0.7, "wooden_crate_01", 0.3), (5.3, 0.9, "wooden_crate_01", 1.2), (-3.3, 0.9, "metal_trash_can", 0.2), (6.4, 0.7, "hand_truck", 0.9), (-4.4, 0.6, "wooden_crate_01", 0.1)):
            L.prop(m, (x, y, 0), rz=rz)
        photo.litter((-5, 6, -1.5, 1.4), 260, kind="street", seed=6)
        photo.air((1, 0.5, 2.2), (16, 9, 4.6), 0.016, col="FFE2BC", motes=0, wisps=0.6)

        fino.face(1, eyes="surprised", mouth="wide", brows=8, brow_up=18); fino.gesture(-8, "cheer", "left"); fino.gesture(-8, "rest", "right")
        fino.face(F(1.3), eyes="dot", mouth="wide", brows=4)
        nani.face(1, eyes="smug", mouth="flat", brows=3); nani.gesture(-8, "cross", "both")
        nani.face(F(2.35), eyes="closed", mouth="flat", brows=2)
        mama.face(1, eyes="surprised", mouth="wide", brows=10, brow_up=6); mama.gesture(-8, "whisper", "left"); mama.gesture(-8, "rest", "right"); mama.talk(1, F(3.1))
        mama.move(F(1.5), F(1.9), (0.50, 0.16, 0.75))


# ================================================================== PLACE 2: the sleeper bay (and the last act)
CAM_N1 = Vector((0.06, -0.62, 1.34)); CAM_N2 = Vector((-0.02, -1.15, 1.36))
HEAD_N = Vector((0.0, 1.5, 1.28))
ROLL_END = F(13.5)                                              # the train stands at the halt from here on
with D.place("bay", exposure=2.35, bounds=((-1.2, -3.2, 0.05), (1.2, 2.0, 2.8))):
    if want("bay"):
        photo.light("night_lamps")
        nani = seated("nani", NANI, 0.0, 1.5, 0.50, 1.5, 2)
        mama = seated("mama", MAMA, -0.64, 0.72, 0.52, 1.66, 3)
        fino = seated("fino", inked.MR_FINO, 0.60, 0.82, 0.50, 1.70, 1)
        barb = seated("barber", BARB, 0.56, 0.34, 1.90, 1.42, 5)
        chek = Actor("checker", (-0.64, 0.02, 0.0), height=1.72, look=CHEK, seed=6)
        W2, Y1, HT = 1.25, 2.1, 2.9
        wall = L.surface("green_metal_rust", 1.9, tint="B4C4BC", keep=0.25); trim = pl("8E9391", 0.35, 0.9)
        rex = L.surface("brown_leather", 0.9, tint=RUST, keep=0.15, relief=0.8, rough=-0.15); edge = L.surface("brown_leather", 0.6, tint="5E1F19", keep=0.15); fr = L.surface("rusty_painted_metal", 1.0, tint="7E8F92", keep=0.25)
        B = L._Boxes()
        kit.plane((0, -0.8, 0), (4.4, 6.2), L.surface("terrazzo_tiles", 1.3, tint="7C6A5A", keep=0.4, rough=-0.12))
        wx, wz0, wz1 = 0.62, 0.92, 1.78                          # the window behind Nani
        B.box((0, Y1 + 0.05, wz0 / 2), (2 * W2, 0.1, wz0), wall); B.box((0, Y1 + 0.05, (wz1 + HT) / 2), (2 * W2, 0.1, HT - wz1), wall)
        for s in (-1, 1):
            B.box((s * (W2 + wx) / 2, Y1 + 0.05, (wz0 + wz1) / 2), (W2 - wx, 0.1, wz1 - wz0), wall)
            B.box((s * (W2 + 0.03), 1.05, HT / 2), (0.06, 2.1, HT), wall)
            B.box((s * (W2 + 0.0), -0.02, HT / 2), (0.09, 0.07, HT), trim)
            B.box((s * (wx + 0.025), Y1 - 0.02, (wz0 + wz1) / 2), (0.06, 0.06, wz1 - wz0 + 0.12), trim)
            B.box((s * (W2 + 0.65), -0.05, HT / 2), (1.3, 0.05, HT), wall)
            B.box((s * 1.9, -1.8, HT / 2), (0.05, 3.6, HT), wall)
        B.box((0, Y1 - 0.02, wz0 - 0.025), (2 * wx + 0.12, 0.09, 0.055), trim); B.box((0, Y1 - 0.02, wz1 + 0.025), (2 * wx + 0.12, 0.06, 0.055), trim)
        for k in range(6):
            B.box((0, Y1 + 0.03, wz0 + 0.09 + k * 0.137), (2 * wx, 0.014, 0.014), trim)
        B.box((0, Y1 + 0.0, wz1 - 0.05), (2 * wx, 0.03, 0.12), pl("7C8C95", 0.5, 0.3))
        kit.cube((0, -0.6, HT + 0.03), (4.2, 5.6, 0.06), L.surface("green_metal_rust", 1.8, tint="D3CFBC", keep=0.2))
        for y in (0.2, 1.15):
            B.box((0, y, HT - 0.02), (2 * W2, 0.06, 0.03), trim)
        for x in (-0.6, 0.6):                                    # screws in rows along the wall panels
            for z in np.arange(0.2, HT, 0.3):
                B.box((x, Y1 - 0.003, z), (0.014, 0.008, 0.014), trim)
        for x in (-0.42, 0.42):                                  # panel joints over the window
            B.box((x, Y1 - 0.004, (wz1 + HT) / 2 + 0.03), (0.035, 0.012, HT - wz1 - 0.08), trim)
        B.box((0, Y1 - 0.02, 2.30), (2 * W2, 0.03, 0.03), trim)
        B.flush("bay")
        # over the window: the red emergency chain, brass hooks with a bag and a shawl
        inked.box((0.0, Y1 - 0.025, 2.08), (0.34, 0.03, 0.13), pl("E9E2CC", 0.5), bevel=0.2)
        photo.cable([(-0.12, Y1 - 0.05, 2.09), (0.12, Y1 - 0.05, 2.09)], 0.012, m=pl("C8322A", 0.35), sag=0.02)
        for x in (-0.14, 0.14):
            inked.cyl((x, Y1 - 0.04, 2.09), 0.018, 0.05, steel(), rot=(math.pi / 2, 0, 0), verts=16)
        for x in (-0.62, 0.62):
            inked.cyl((x, Y1 - 0.04, 2.24), 0.012, 0.08, brass(), rot=(math.pi / 2, 0, 0), verts=12)
        photo.cloth("towel", (0.62, Y1 - 0.06, 2.22), "fabric_pattern_05", "D9A52C", s=0.42)
        for s in (-1, 1):
            photo.cable([(-0.62, Y1 - 0.07, 2.24), (-0.62 + s * 0.08, Y1 - 0.07, 2.08), (-0.62 + s * 0.09, Y1 - 0.07, 2.02)], 0.007, m=pl("5E3A22", 0.7), sag=0)
        inked.box((-0.62, Y1 - 0.08, 1.95), (0.24, 0.09, 0.17), L.surface("brown_leather", 0.5, tint="B5532E", keep=0.3), bevel=0.3, seg=4)
        def berth(s, z, thick, w=0.62, y0=0.06, y1=2.04):
            xc = s * (W2 - w / 2)
            inked.box((xc, (y0 + y1) / 2, z - thick / 2), (w, y1 - y0, thick), rex, bevel=0.25, seg=4)
            inked.box((xc, (y0 + y1) / 2, z - thick - 0.02), (w - 0.02, y1 - y0 + 0.01, 0.045), fr, bevel=0.2)
            for y in np.linspace(y0 + 0.3, y1 - 0.3, 4):
                inked.box((xc, y, z + 0.0005), (w - 0.04, 0.008, 0.006), edge, bevel=0.2, seg=1)
            inked.cyl((s * (W2 - w), (y0 + y1) / 2, z - thick - 0.02), 0.019, y1 - y0, trim, rot=(math.pi / 2, 0, 0), verts=14)
        for s in (-1, 1):
            berth(s, 0.48, 0.10); berth(s, 1.90, 0.09)
            inked.box((s * (W2 - 0.06), 1.05, 0.98), (0.09, 1.9, 0.56), rex, bevel=0.25, seg=4, rot=(0, s * 0.10, 0))    # the middle berth folded down as the backrest
            for y in (0.12, 1.96):                               # chains and hooks
                photo.cable([(s * (W2 - 0.60), y, 1.86), (s * (W2 - 0.05), y, 2.62)], 0.004, m=steel(), sag=0)
                for k in range(16):
                    p = Vector((s * (W2 - 0.60), y, 1.86)).lerp(Vector((s * (W2 - 0.05), y, 2.62)), (k + .5) / 16)
                    ring(p, 0.017, 0.005, steel(), rot=(math.pi / 2, 0.8 * s, 0) if k % 2 else (0, 0.8, 0), maj=14, mn=6)
            for z in (1.22, 1.52):                               # the ladder rungs at the aisle end
                inked.cyl((s * (W2 - 0.30), -0.03, z), 0.013, 0.36, trim, rot=(0, math.pi / 2, 0), verts=12)
            for x in (0.12, 0.48):
                inked.cyl((s * (W2 - x), -0.03, 1.37), 0.013, 0.9, trim, verts=12)
        # fans in their cages: they never stop
        for x in (-0.42, 0.46):
            c = Vector((x, 1.25, 2.62)); piv = kit.empty(c, "fan")
            for k in range(3):
                b_ = inked.box((0.085, 0, 0), (0.13, 0.075, 0.006), pl("5B6B70", 0.4, 0.4), rot=(0.35, 0, 0), bevel=0.2); h_ = kit.empty((0, 0, 0)); h_.rotation_euler = (0, 0, k * math.tau / 3); b_.parent = h_; h_.parent = piv
            for f in range(1, FRAMES + 1, 3):
                key_rot(piv, f, (0, 0, f * 0.9))
            for r in (0.06, 0.11, 0.165):
                ring(c - Vector((0, 0, 0.05)), r, 0.004, trim, maj=36, mn=6)
            for k in range(6):
                a = k * math.pi / 6; photo.cable([c + Vector((math.cos(a) * 0.165, math.sin(a) * 0.165, -0.05)), c - Vector((math.cos(a) * 0.165, math.sin(a) * 0.165, 0.05))], 0.003, m=trim, sag=0)
            inked.cyl(c + Vector((0, 0, 0.13)), 0.05, 0.2, trim, verts=20)
        # lamps you can see: the bay's round light, two blue night lamps
        photo.bulb((0.02, 0.62, 2.80), 4.6, "FFD9A0", r=0.06); ring((0.02, 0.62, 2.83), 0.11, 0.018, trim)
        for s in (-1, 1):
            photo.bulb((s * 1.17, 1.72, 2.30), 3.2, "5F8DFF", r=0.035); ring((s * 1.205, 1.72, 2.30), 0.055, 0.012, trim, rot=(0, math.pi / 2, 0), maj=24)
        tube = hidden_lamp((0.45, -1.5, 2.65), (-0.05, 1.0, 0.95), 31, "FFDDB4", angle=88)
        # Nani's kitchen: a steel trunk, a suitcase, the rolling board, flour, a growing stack
        trunk((0, 1.18, 0), (0.86, 0.44, 0.40), "3F6E8C"); suitcase((0, 1.18, 0.40))
        tz = 0.572
        kit.plane((0, 1.17, tz + 0.002), (0.6, 0.33), L.surface("fabric_pattern_05", 0.5, tint="E9DFC8", keep=0.35, relief=0.4))
        inked.cyl((-0.02, 1.13, tz + 0.018), 0.135, 0.03, L.surface("oak_veneer_01", 0.5, tint="C79A66", keep=0.4), verts=48)
        roti((-0.02, 1.13, tz + 0.034), 0.10, seed=9).data.materials[0] = pl("EFE0BE", 0.85)
        photo.vessel("thali", (0.28, 1.12, tz + 0.003), s=0.85)
        for k in range(9):
            roti((0.28 + 0.006 * math.sin(k * 2.1), 1.12 + 0.006 * math.cos(k * 3.3), tz + 0.012 + k * 0.0115), 0.10, rot=(0.03 * math.sin(k), 0.03 * math.cos(k * 1.7), k * 1.3), seed=k)
        photo.vessel("jar", (-0.30, 1.22, tz), s=0.85); photo.vessel("bowl", (-0.27, 1.05, tz), s=1.1); inked.ball((-0.27, 1.05, tz + 0.028), 0.042, pl("F3E6C6", 0.9), scale=(1, 1, 0.8))
        photo.litter((-0.2, 0.2, 1.0, 1.3), 160, z=tz + 0.005, seed=3, kind="floor")
        # what people travel with
        L.prop("vintage_suitcase", (-0.92, 0.42, 0), rz=1.4, s=0.62); L.prop("cardboard_box_01", (0.95, 0.4, 0), rz=0.2, s=0.8); L.prop("wicker_basket_01", (0.93, 1.05, 0), rz=0.3)
        L.prop("wooden_bucket_01", (-0.95, 1.2, 0), s=0.55); tw0 = photo.cloth("towel", (-0.63, 1.45, 1.86), "fabric_pattern_07", "C9722E", rz=math.pi / 2, s=0.6)
        L.prop("plastic_thermos", (0.52, 1.95, 0.955), s=0.7); photo.vessel("tumbler", (0.38, 2.03, 0.955)); photo.vessel("bottle", (-0.5, 2.03, 0.955), pl("3E6A52", 0.1), s=0.8)
        L.prop("throw_pillows_01", (-1.0, 0.75, 1.90), rz=1.5, s=0.55); suitcase((-0.95, 1.5, 1.90), (0.5, 0.36, 0.2), "3D5B4A", rz=0.2)
        for x, y, r in ((-0.30, 0.45, 0.3), (-0.14, 0.42, 0.1)):    # slippers
            inked.box((x, y, 0.012), (0.085, 0.23, 0.018), pl("3F6EA5", 0.6), rz=r, bevel=0.4); ring((x, y - 0.04, 0.028), 0.036, 0.007, pl("E8E2D2", 0.6), rot=(math.pi / 2, 0, r), maj=20)
        photo.litter((-0.6, 0.6, -0.6, 1.8), 200, seed=8)
        # the bundle asleep in the right-hand upper berth, and the barber's bag that gives him away
        def bundle():
            rng = np.random.default_rng(4); n, k = 60, 26; P, Q = [], []
            for j in range(k + 1):
                v = j / k * math.pi
                for i in range(n):
                    a = i / n * math.tau; r_ = math.sin(v) ** 0.62
                    p = Vector((math.cos(a) * r_ * 0.27, -math.cos(v) * 0.66, max(-0.02, math.sin(a) * r_ * 0.29)))
                    p.z *= 1 + 0.22 * math.sin(p.y * 5.0 + 1.0); q = 0.020 * math.sin(p.y * 26 + 3 * math.sin(p.x * 9)) + 0.012 * math.sin(p.x * 34 + p.y * 11)
                    P.append((p.x + q * 0.6, p.y, p.z + q));
            Q = [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i) for j in range(k) for i in range(n)]
            mesh_obj("bundle", P, Q, L.surface("fabric_pattern_07", 0.45, tint="C98A3A", keep=0.45, relief=1.6, sheen=0.3, coords="object"), smooth=True)
        bd = group(bundle, (0.90, 0.80, 1.93))
        bl = bpy.data.lights.new("ringglow", "POINT"); bl.color = (0.55, 0.85, 1.0); bl.shadow_soft_size = 0.05; bo = bpy.data.objects.new("ringglow", bl); S.collection.objects.link(bo); bo.location = (0.66, 0.16, 2.12)
        ph2 = phone(0.35); ph2.location = (0.70, 0.10, 1.99); ph2.rotation_euler = (-0.5, 0.3, 0.2)
        for f in range(F(16.2), F(18.0) - 1):                       # it buzzes: two bursts, a gap
            on = math.sin((f - F(16.35)) * 0.55) > -0.3
            j = 0.012 * math.sin(f * 2.7) if on else 0.0
            key_loc(ph2, f, (0.70 + j, 0.10, 1.99 + abs(j))); key_loc(bd, f, (0.90 + j * 0.8, 0.80, 1.93 + abs(j) * 0.7)); key_w(bo, f, 2.6 if on else 0.5)
        key_w(bo, 1, 0.0); key_w(bo, F(16.2) - 1, 0.0); key_w(bo, F(18.0) - 1, 0.0)
        vis(ph2, (16.2, 18.0)); vis(bd, (0, 18.0)); vis(tw0, (0, 21.75))      # (the towel would hang in front of Mamaji's hair at the end)
        fill = hidden_lamp((-0.1, -2.7, 1.55), (0.0, 1.2, 1.15), 0.0, "FFDDB4", angle=80, r=0.5)      # the lit berths across the aisle: they reach faces under the upper berth
        for lamp_, lv in ((tube, ((0.0, 31.0), (4.5, 52.0), (6.0, 42.0), (7.5, 31.0), (19.5, 25.0), (20.6, 54.0), (21.75, 38.0))),
                          (fill, ((0.0, 10.0), (4.5, 8.0), (7.5, 11.0), (16.0, 4.0), (19.5, 10.0), (20.6, 8.0), (21.75, 26.0)))):
            for (t, e), nx in zip(lv, [*lv[1:], None]):         # set for each shot; it only changes on a cut
                key_w(lamp_, F(t), e)
                if nx:
                    key_w(lamp_, F(nx[0]) - 1, e)
        def bag():
            le = L.surface("brown_leather", 0.4, tint="6B3A22", keep=0.3, coords="object")
            photo.cable([(0, 0, 0), (-0.06, 0, -0.14)], 0.006, m=le, sag=0); photo.cable([(0, 0, 0), (0.06, 0, -0.14)], 0.006, m=le, sag=0)
            inked.box((0, 0, -0.24), (0.22, 0.09, 0.2), le, bevel=0.2, seg=4)
            s_ = scissors(); s_.location = (-0.045, -0.058, -0.20); s_.rotation_euler = (0, math.pi, 0); c_ = comb(); c_.location = (0.06, -0.056, -0.21); c_.rotation_euler = (0, math.pi / 2, 0)
        bg = group(bag, (0.97, -0.05, 1.82))
        tw = photo.cloth("towel", (1.17, -0.02, 1.86), "rough_linen", "D9E2E2", s=0.45)
        for f in range(1, FRAMES + 1, 3):
            a = 1.0 if f < ROLL_END else math.exp(-(f - ROLL_END) / 40)
            key_rot(bg, f, (0.05 * a * math.sin(f * 0.13), 0.13 * a * math.sin(f * 0.17), 0))
        # the world outside: moon, dark trees, station lights streaming by until the halt
        for k in range(7):
            o = kit.ball((0, 0, 0), 0.07 + 0.03 * (k % 3), kit.glow(("FFC46A", "FFE2A6", "FF9A4A")[k % 3], 1.2), 12); o.visible_shadow = o.visible_diffuse = False
            for f in range(F(2.6), F(9.4)):
                u = ((f * 0.030 * (0.8 + 0.12 * k) + k * 0.391) % 1.0); key_loc(o, f, (5 - 10 * u, 6.5 + 1.1 * k, 0.75 + 0.18 * k))
            vis(o, (2.6, 9.3))
        for k in range(9):
            b_ = L.bush((-9 + 2.3 * k, 14 + 1.5 * (k % 3), -1.6), 1.7, col="24372A", seed=k, leaves=500); b_["photo_far"] = 1
        kit.plane((0, 30, -1.6), (120, 54), L.surface("sparse_grass", 3.0, tint="3A4632", keep=0.4))
        m1 = moon(CAM_N1, HEAD_N, r=0.165, strength=0.15, dz=0.06); vis(m1, (5.9, 7.6)); m2 = moon(CAM_N2, HEAD_N, r=0.142, strength=0.15, dz=0.06); vis(m2, (21.6, 24.5))
        m3 = moon((0.2, -2.2, 1.45), (0.36, 2.1, 1.60), far=60, r=0.030, strength=0.15); vis(m3, (0, 5.9), (16.0, 21.7))
        moonlight(178, 24, 0.10)
        # passing lamps strobe gold across the faces, one on every beat, from the aisle-side window
        st = hidden_lamp((0, -2.6, 1.75), (0, 1.0, 1.2), 0.0, "FFB24E", angle=70, r=0.09)
        for f in range(F(2.6), F(9.4)):
            ph = ((f - 1) / 22.5) % 1.0; q = math.exp(-((ph - 0.5) / 0.13) ** 2)
            key_loc(st, f, (1.9 - 3.8 * ph, -2.6, 1.75)); key_rot(st, f, (Vector((0, 1.0, 1.2)) - st.location).to_track_quat("-Z", "Y").to_euler()); key_w(st, f, 22.0 * q)
        key_w(st, 1, 0.0); key_w(st, F(9.4), 0.0)
        # Mamaji's thunder: real lightning on his two big words
        li = hidden_lamp((-1.0, -2.3, 2.3), (-0.5, 1.0, 1.2), 0.0, "BFD4FF", angle=95, r=0.05)
        lo = bpy.data.lights.new("lightning", "POINT"); lo.color = (0.72, 0.82, 1.0); lo.shadow_soft_size = 0.4; loo = bpy.data.objects.new("lightning", lo); S.collection.objects.link(loo); loo.location = (0.5, 4.2, 2.6)
        for l, top in ((li, 26.0), (loo, 130.0)):
            key_w(l, 1, 0.0)
            for t in (3.3, 4.5):
                for df, q in ((-1, 0.0), (0, 1.0), (2, 0.25), (4, 0.8), (7, 0.2), (12, 0.0)):
                    key_w(l, F(t) + df, top * q)
        photo.air((0, 0.3, 1.45), (2.45, 5.0, 2.8), 0.020, col="FFE8CC", motes=0)

        # --- acting: the pitch
        pin = rolling_pin(); nani.rolls = ((F(2.5), F(6.0)), (F(16.0), F(18.4)))
        nani.hold(pin, "left", 1, FRAMES, offset=(-0.045, -0.05, 0.012)); vis(pin, (0, 21.7))
        nani.face(1, eyes="closed", mouth="flat", brows=-4); nani.gesture(-8, "roll", "both")
        nani.face(F(6.0), eyes="smug", mouth="flat", brows=3); nani.talk(F(6.12), F(6.95)); nani.face(F(7.0), eyes="smug", mouth="flat", brows=3)
        mama.face(1, eyes="surprised", mouth="wide", brows=12, brow_up=10); mama.gesture(1, "cheer", "right"); mama.gesture(1, "palm", "left"); mama.talk(F(3.3), F(5.95))
        mama.gesture(F(4.5), "palm", "both"); mama.face(F(4.5), eyes="surprised", brows=16, brow_up=8)
        mama.face(F(7.4), eyes="surprised", mouth="small", brows=-14, brow_up=8); mama.gesture(F(7.4), "rest", "right"); mama.gesture(F(7.4), "whisper", "left"); mama.talk(F(7.65), F(8.3)); mama.face(F(8.4), eyes="sad", mouth="frown", brows=-14)
        fino.face(1, eyes="surprised", mouth="small", brows=8, brow_up=20); fino.gesture(1, "mouth", "left")
        fino.face(F(7.4), eyes="smug", mouth="flat", brows=-6); fino.gesture(F(7.4), "chin", "left")
        for k, (x, z) in enumerate(((-0.175, 1.46), (0.205, 1.45), (0.165, 1.49))):      # sweat
            s_ = inked.ball((0, 0, 0), 0.019, inked._noise_mat("sweat", "9BD3F2", 0.08, var=0.02, coat=0.6), scale=(1, 0.6, 1.5), sub=3); s_.parent = mama.board; s_.visible_shadow = False
            for f in range(F(7.4), F(9.4)):
                key_loc(s_, f, (x, -0.07, z - 0.0035 * ((f + k * 9) % 27)))
            vis(s_, (7.4, 9.4))
        # --- the reveal
        nani.face(F(16.0), eyes="closed", mouth="flat", brows=-4)
        cu = F(18.0)
        barb.face(1, eyes="surprised", mouth="small", brows=-12, brow_up=24); barb.gesture(1, "palm", "right"); barb.gesture(1, "hold", "left"); barb.face(F(18.55), eyes="surprised", mouth="wide", brows=-12, brow_up=20)
        sc = scissors(); barb.hold(sc, "left", F(17.9), FRAMES, offset=(-0.03, -0.05, 0.06)); sc.scale = (1.3,) * 3; sc.rotation_euler = (0, -1.0, 0)
        ph3 = phone(0.30); barb.hold(ph3, "right", F(17.9), FRAMES, offset=(-0.095, -0.06, 0.0)); ph3.scale = (1.15,) * 3
        barb.base += Vector((0, 0, 0)); barb.move(cu, cu + 5, (0.56, 0.34, barb.base.z)); barb.moves[-1] = (cu, cu + 5, Vector((0.56, 0.34, barb.base.z - 0.22)), Vector((0.56, 0.34, barb.base.z)), "out")
        vis(barb, (18.0, 21.75)); vis(sc, (18.0, 21.75)); vis(ph3, (18.0, 21.75))
        blk = photo.cloth("heap", (0.98, 1.0, 1.91), "fabric_pattern_07", "C98A3A", rz=0.4, s=0.55); vis(blk, (18.0, 25))
        barb.face(F(19.5), eyes="squeeze", mouth="wide", brows=-10); barb.gesture(F(19.5), "shrug", "right")
        # the ticket checker leans in with his torch and pad
        chek.face(1, eyes="dot", mouth="flat", brows=12); chek.gesture(1, "hold", "right"); chek.gesture(1, "point", "left"); chek.move(F(19.5), F(19.5), (-0.98, -0.35, 0)); chek.moves[-1] = (F(19.45), F(19.85), Vector((-1.0, -0.40, 0)), Vector((-0.43, -0.05, 0)), "out")
        vis(chek, (19.5, 20.6))
        def pad():
            inked.box((0, 0, 0), (0.12, 0.012, 0.17), pl("2F3B4C", 0.5), bevel=0.2); inked.box((0, -0.009, -0.005), (0.10, 0.006, 0.14), pl("F2ECDA", 0.8), bevel=0.1)
            for k in range(6):
                kit.cube((-0.008, -0.0126, 0.045 - k * 0.018), (0.07, 0.001, 0.004), pl("5A6270", 0.8))
        pd = group(pad); chek.hold(pd, "right", 1, FRAMES, offset=(0.0, -0.05, 0.05)); vis(pd, (19.5, 20.6))
        td = bpy.data.lights.new("torch", "SPOT"); td.color = (1.0, 0.93, 0.80); td.spot_size = math.radians(34); td.spot_blend = 0.4; td.shadow_soft_size = 0.03    # the ticket checker's torch, held just out of frame
        to = bpy.data.objects.new("torch", td); S.collection.objects.link(to); to.location = (-1.14, 0.12, 1.50); to.rotation_euler = (Vector((0.56, 0.34, 2.55)) - to.location).to_track_quat("-Z", "Y").to_euler()
        to.visible_volume_scatter = False                           # (its spill hung as a bright haze at the picture's edge)
        for f, e in ((1, 0.0), (F(19.6), 0.0), (F(19.68), 15.0), (F(20.6), 15.0), (F(20.62), 0.0)):
            key_w(to, f, e)
        # Mamaji's last stand, then Nani
        mama.face(F(16.0), eyes="surprised", mouth="small", brows=-12, brow_up=20); mama.gesture(F(16.0), "rest", "both")
        mama.move(F(19.5), F(19.5), (0.20, 0.75, mama.base.z)); mama.face(F(19.5), eyes="squeeze", mouth="frown", brows=-12)
        mama.move(F(20.6), F(20.6), (-0.40, 0.62, mama.base.z)); mama.face(F(20.6), eyes="sad", mouth="wide", brows=-16, brow_up=14); mama.gesture(F(20.45), "palm", "both"); mama.talk(F(20.65), F(21.65))
        mama.move(F(21.75), F(21.75), (-0.71, 1.76, mama.base.z)); mama.face(F(21.75), eyes="surprised", mouth="small", brows=-14, brow_up=10); mama.gesture(F(21.6), "rest", "both"); mama.face(F(23.0), eyes="sad", mouth="frown", brows=-14)
        fino.move(F(21.75), F(21.75), (0.67, 1.76, fino.base.z)); fino.face(F(21.7), eyes="smug", mouth="smirk", brows=-6); fino.gesture(F(21.6), "cross", "both")
        vis(mama, (0, 6.0), (7.5, 9.5), (19.5, 25)); vis(fino, (0, 4.5), (7.5, 9.5), (21.75, 25)); vis(nani, (0, 7.5), (21.75, 25))
        nani.gesture(F(21.6), "rest", "right"); nani.gesture(F(21.6), "offer", "left"); nani.face(F(21.7), eyes="smug", mouth="flat", brows=3)
        nani.talk(F(21.92), F(22.65)); nani.face(F(22.66), eyes="smug", mouth="flat"); nani.talk(F(22.85), F(23.6)); nani.face(F(23.6), eyes="closed", mouth="smirk", brows=-4)
        rt = roti((0, 0, 0), 0.135, seed=4); nani.hold(rt, "left", 1, FRAMES, offset=(-0.02, -0.05, 0.13)); rt.rotation_euler = (math.pi / 2 - 0.15, 0.1, 0); vis(rt, (21.7, 25))


# ================================================================== PLACE 3: the vestibule by the washbasin
CAM_V = Vector((0.30, -0.62, 1.42)); HEAD_V = Vector((-0.16, 1.15, 1.275))
with D.place("vestibule", exposure=2.3, bounds=((-1.1, -3.0, 0.05), (1.1, 1.8, 2.5))):
    if want("vestibule"):
        photo.light("night_lamps")
        nani = Actor("nani", (-0.16, 1.15, 0.0), height=1.5, look=NANI, seed=2)
        mama = Actor("mama", (-0.02, 0.62, 0.0), height=1.66, look=MAMA, seed=3)
        aunt = Actor("aunty", (-0.74, 1.02, 0.0), height=1.55, look=AUNT, seed=7)
        stud = Actor("student", (0.70, 0.98, 0.0), height=1.68, look=STUD, seed=8)
        W2, Y1, HT = 1.15, 1.9, 2.62
        wall = L.surface("green_metal_rust", 1.7, tint=MINT, keep=0.12); trim = pl("9DA19E", 0.32, 0.9); fl = L.surface("metal_plate", 0.55, tint="6A6D6C", keep=0.3, relief=1.6, wet=0.35); yel = pl("DDA92E", 0.5)
        B = L._Boxes(); dx0, dx1, dh = -0.92, 0.18, 2.08              # the open door onto the night
        kit.plane((0, -0.6, 0), (3.4, 5.0), fl)
        B.box(((dx1 + W2) / 2, Y1 + 0.05, HT / 2), (W2 - dx1, 0.1, HT), wall); B.box(((dx0 - W2) / 2, Y1 + 0.05, HT / 2), (W2 + dx0, 0.1, HT), wall); B.box(((dx0 + dx1) / 2, Y1 + 0.05, (dh + HT) / 2), (dx1 - dx0, 0.1, HT - dh), wall)
        for s in (-1, 1):
            B.box((s * (W2 + 0.03), -0.2, HT / 2), (0.06, 4.4, HT), wall)
            B.box((s * (W2 - 0.012), 0.55, 1.05), (0.02, 1.9, 0.05), trim)
        for x in (dx0, dx1):
            B.box((x, Y1 - 0.01, dh / 2), (0.06, 0.07, dh), trim); inked.cyl((x + (0.10 if x > 0 else -0.10), Y1 - 0.07, 1.15), 0.018, 1.25, yel, verts=14)
        B.box(((dx0 + dx1) / 2, Y1 - 0.01, dh), (dx1 - dx0 + 0.06, 0.07, 0.06), trim); B.box(((dx0 + dx1) / 2, Y1 + 0.02, 0.012), (dx1 - dx0, 0.16, 0.03), yel)
        kit.cube((0, -0.4, HT + 0.03), (2.4, 4.8, 0.06), L.surface("green_metal_rust", 1.7, tint="CBD8C8", keep=0.2))
        for z in np.arange(0.25, HT, 0.3):
            for x in (0.30, 1.05):
                B.box((x, Y1 - 0.003, z), (0.014, 0.008, 0.014), trim)
        B.flush("vestibule")
        # washbasin, tap, mirror, pipe, soap; an emergency chain; a fire bucket
        bx, by = 0.74, 1.62
        inked.box((bx, by + 0.02, 0.80), (0.46, 0.44, 0.10), steel(), bevel=0.3, seg=4); photo.vessel("kadhai", (bx, by - 0.03, 0.80), s=1.15)
        photo.cable([(bx, 1.84, 1.02), (bx, 1.70, 1.06), (bx, 1.60, 1.03), (bx, 1.58, 0.97)], 0.013, m=steel(), sag=0); inked.cyl((bx, 1.76, 1.09), 0.022, 0.05, steel(), verts=16)
        photo.cable([(bx, by, 0.74), (bx, by, 0.45), (bx + 0.05, 1.8, 0.36), (bx + 0.05, 1.86, 0.36)], 0.022, m=trim, sag=0)
        inked.box((bx, 1.875, 1.52), (0.46, 0.03, 0.60), trim, bevel=0.2); inked.box((bx, 1.856, 1.52), (0.41, 0.006, 0.55), pl("DCE4E4", 0.04, 1.0), bevel=0.05)
        inked.box((bx, 1.83, 1.17), (0.44, 0.11, 0.018), steel(), bevel=0.3); inked.box((bx - 0.12, 1.82, 1.195), (0.075, 0.05, 0.028), pl("D96C7A", 0.4), bevel=0.4); L.prop("lightbulb_01", (bx + 0.13, 1.82, 1.18), s=0.6)
        photo.cloth("towel", (1.09, 1.25, 1.5), "fabric_pattern_05", "D9A52C", rz=math.pi / 2, s=0.55)
        inked.cyl((-1.02, 1.55, 0.17), 0.14, 0.34, pl("B5382C", 0.4, 0.2), verts=28); ring((-1.02, 1.55, 0.34), 0.14, 0.012, trim)
        L.prop("cardboard_box_01", (0.92, 0.6, 0), rz=0.3, s=0.9); L.prop("wicker_basket_01", (0.93, 0.6, 0.27), rz=1.0); trunk((-0.92, 0.40, 0), (0.40, 0.55, 0.3), "7A3B2C"); suitcase((-0.92, 0.38, 0.3), (0.36, 0.45, 0.14), rz=0.1)
        L.prop("plastic_broom", (0.33, 1.80, 0), rz=0.3, s=0.8)
        for x in (-0.55, 0.55):
            photo.cable([(x, -1.4, 2.42), (x, 1.85, 2.42)], 0.016, m=trim, sag=0)
            for y in (0.25, 0.75, 1.25):                       # swinging straps
                p_ = kit.empty((x, y, 2.42), "strap"); a_ = inked.box((0, 0, -0.12), (0.03, 0.006, 0.24), pl("2B2724", 0.7), bevel=0.2); a_.parent = p_; q_ = ring((0, 0, -0.29), 0.055, 0.009, pl("E6DFC9", 0.4), rot=(math.pi / 2, 0, 0), maj=24); q_.parent = p_
                for f in range(F(8.6), F(13.9), 2):
                    key_rot(p_, f, (0.10 * math.sin(f * 0.19 + y), 0.16 * math.sin(f * 0.23 + x * 3 + y), 0))
        photo.stains(0.2, 1.15, Y1 - 0.004, 1.2, 2.6, n=6, strength=0.35)
        photo.bulb((0.45, 0.95, 2.50), 7.0, "FFE3B0", r=0.055); ring((0.45, 0.95, 2.53), 0.10, 0.018, trim)
        hidden_lamp((-0.10, -2.3, 2.40), (-0.02, 0.9, 1.15), 52, "FFE0B8", angle=90, r=0.45)
        # the night running past the door: poles, trees, a far village
        kit.plane((0, 40, -1.35), (400, 76), L.surface("withered_grass", 3.0, tint="5C6650", keep=0.4))
        run = kit.empty((0, 0, 0), "night"); src = [L.bush((0, 0, 0), 1.0, col="2F4634", seed=k, leaves=700) for k in range(4)]; rng = random.Random(6)
        for k in range(44):
            o = src[k] if k < 4 else bpy.data.objects.new("nb", src[k % 4].data)
            if k >= 4:
                bpy.context.scene.collection.objects.link(o)
            g = rng.uniform(0.7, 2.0); o.location = (-30 + k * 2.5, rng.choice((7, 9.5, 14, 20)) + rng.uniform(-1, 1), -1.4); o.scale = (g, g, g * 1.1); o.parent = run; o["photo_far"] = 1
        for k in range(9):
            o = kit.cyl((-28 + 12 * k, 5.6, 1.6), 0.07, 6.4, pl("4A4038", 0.8), v=10); o.parent = run; o = kit.cube((-28 + 12 * k, 5.6, 4.4), (1.3, 0.08, 0.1), pl("4A4038", 0.8)); o.parent = run
        for k in range(12):
            o = kit.ball((-26 + 9 * k, 26 + 3 * (k % 3), 0.2), 0.14, kit.glow("FFC06A", 1.4), 10); o.parent = run; o.visible_shadow = o.visible_diffuse = False
        for f in (F(8.4), F(14.0)):
            key_loc(run, f, (22 - 9.0 * (f - F(8.4)) / 30, 0, 0))
        for fc in film._fcurves(run.animation_data.action):
            for kp in fc.keyframe_points:
                kp.interpolation = "LINEAR"
        m4 = moon(CAM_V, HEAD_V, r=0.180, strength=0.16, dz=0.06); vis(m4, (12.0, 14.0)); m5 = moon((0.2, -2.0, 1.4), (-0.34, 1.9, 1.88), far=60, r=0.030, strength=0.16); vis(m5, (8.0, 12.0))
        moonlight(168, 26, 0.22)
        photo.air((0, 0.2, 1.3), (2.25, 3.3, 2.6), 0.018, col="E9F2E6", motes=0)

        mama.face(1, eyes="surprised", mouth="wide", brows=12, brow_up=10); mama.gesture(F(8.8), "cheer", "left"); mama.gesture(F(8.8), "hips", "right"); mama.talk(F(9.0), F(12.0))
        aunt.face(1, eyes="closed", mouth="wide", brows=4); aunt.gesture(F(9.3), "cheer", "left"); aunt.gesture(F(9.3), "rest", "right"); aunt.talk(F(9.6), F(12.0))
        stud.face(1, eyes="surprised", mouth="wide", brows=6, brow_up=10); stud.gesture(F(9.6), "cheer", "right"); stud.gesture(F(9.6), "rest", "left"); stud.talk(F(9.8), F(12.0))
        for c, off in ((aunt, 0), (stud, 5), (mama, 9)):               # the chant: everybody bounces on the beat
            for f in range(F(8.7), F(12.05)):
                z = 0.075 * abs(math.sin(math.pi * (f - 1 + off * 0.4) / 22.5 * 2)); c.g.delta_location = (0, 0, z); c.g.keyframe_insert("delta_location", frame=f)
        vis(mama, (8.0, 12.0)); vis(aunt, (8.0, 12.0)); vis(stud, (8.0, 12.0)); vis(nani, (12.0, 14.0))
        nani.face(1, eyes="smug", mouth="flat", brows=3); nani.gesture(1, "cross", "both"); nani.talk(F(12.12), F(13.0)); nani.face(F(13.02), eyes="smug", mouth="flat", brows=3)


# ================================================================== PLACE 4: the moonlit halt
with D.place("halt", exposure=2.9):
    if want("halt"):
        photo.light("night_lamps")
        mama = Actor("mama", (-0.42, 1.55, 0.0), height=1.66, look=MAMA, seed=3)
        chek = Actor("checker", (0.95, 3.3, 0.0), height=1.72, look=CHEK, seed=6)
        rig, _ = coach(-14.0, 7.0, (-4.6,), (-6.4, -7.6, -8.8, -10.0, -11.2, -2.8, -1.6, -0.4, 0.8, 2.0, 3.2, 4.4), bogies=(-1.6,), seed=9)
        entrance_lamp(rig, -4.6, watts=7.0)
        rig.location = (1.75, 0, 0); rig.rotation_euler = (0, 0, -math.pi / 2)
        earth = L.surface("red_laterite_soil_stones", 2.2, tint="9A7A5C", keep=0.5, wet=0.25)
        kit.plane((-5.2, 10, 0.0), (13.2, 44), earth); kit.cube((1.36, 8, -0.15), (0.16, 40, 0.32), L.surface("large_sandstone_blocks", 1.2, tint="A89A80", keep=0.4))
        kit.plane((6, 10, -0.34), (9.4, 60), L.surface("gravel_floor", 1.4, tint="6A6058", keep=0.5)); kit.cube((2.09, 8, -0.24), (0.07, 40, 0.12), pl("8A8580", 0.3, 0.9))
        V.house((-6.4, 10.5, 0), 0.10, 4.6, 3.5, wall=("damaged_plaster", 3.0, "D9A85E", .5), wood="2C6A5E", door=(2.3,), windows=((1.0, 1.5), (3.6, 1.5)), upper=(), seed=5)
        photo.tree((-3.9, 6.4, 0), 6.6, 1, rz=0.7); photo.tree((-7.4, 7.5, 0), 7.2, 0, rz=2.0)
        L.prop("painted_wooden_bench", (-2.35, 4.7, 0), rz=0.5); L.prop("wooden_crate_01", (-1.65, 3.6, 0), rz=0.4); L.prop("metal_jug", (-2.5, 4.6, 0.5), h=0.3); L.prop("planter_pot_clay", (-1.9, 5.9, 0), s=1.3)
        L.prop("wooden_barrels_01", (-2.9, 8.6, 0)); L.prop("hand_truck", (-1.5, 7.6, 0), rz=0.6); L.prop("cardboard_box_01", (-1.35, 2.75, 0), rz=1.0); L.prop("wicker_basket_01", (-1.35, 2.75, 0.3), rz=0.4)
        photo.post(-1.55, 5.4, h=3.3, reach=0.7, side=1, watts=46, col="FFBE74"); photo.post(-2.0, -0.5, h=3.3, reach=0.8, side=1, watts=95, col="FFC27C"); photo.post(-1.5, 13.5, h=3.4, reach=0.7, side=1, watts=40, col="FFBE74")
        photo.cover((-6, -1.1, 2.4, 12), "cracks", 5, seed=4, scale=1.0, dry=.4, keep=[(-0.4, 1.5, 1.0)]); photo.cover((0.6, 1.3, 0.5, 14), "cracks", 6, seed=9, scale=.9, dry=.3); photo.litter((-4, 1.2, 0, 9), 420, kind="garden", seed=4)
        photo.horizon(42, seed=5, trees=30, clear=[(2, y) for y in range(-60, 61, 6)])
        mh = moon((-0.6, -2.4, 1.2), (-0.50, 14.0, 6.3), far=170, r=0.062, strength=0.24)
        moonlight(205, 34, 0.30)
        photo.smoke((1.2, 2.6, 0.0), F(12.5), F(16.8), every=5, life=60, r0=0.2, r1=0.9, rise=0.25, push=(-0.25, 0, 0), spread=0.3, col="DDE4EE", density=0.35, seed=6)
        photo.air((-1.5, 7, 2.0), (13, 20, 4.4), 0.018, col="DCE6F6", motes=0, wisps=0.9)
        ph1 = phone(0.10); ph1.scale = (1.25,) * 3
        mama.gesture(1, "ear", "right"); mama.gesture(1, "palm", "left"); mama.hold(ph1, "right", 1, FRAMES, offset=(0.0, -0.05, 0.02)); ph1.rotation_euler = (0, 0.25, 0.9)
        mama.face(1, eyes="smug", mouth="smirk", brows=-8); mama.talk(F(13.7), F(14.6)); mama.face(F(15.0), eyes="closed", mouth="smirk", brows=-6)
        mama.gesture(F(15.0), "rest", "left"); mama.face(F(15.62), eyes="surprised", mouth="small", brows=-12, brow_up=24); mama.gesture(F(15.62), "palm", "left")
        chek.face(1, eyes="smug", mouth="flat", brows=-6); chek.gesture(1, "hold", "right")
        la = group(lambda: (ring((0, 0, 0.0), 0.05, 0.006, iron(), rot=(math.pi / 2, 0, 0), maj=20), L.prop("Lantern_01", (0, 0, -0.36), s=1.1)))
        chek.hold(la, "left", 1, FRAMES, offset=(0, -0.05, -0.05)); lb = group(lambda: photo.bulb((0.69, 3.05, 0.42), 2.2, "FFB45E", r=0.025))
        vis(chek, (13.0, 15.0)); vis(lb, (13.0, 15.0))


# ================================================================== SHOTS (cut on the 80 bpm beat)
BLESS = 0.75
D.hook(0.0, 1.35)
D.shot(0.0, 1.5, "station", size="full", angle="low", pos=(-2.75, -1.75, 1.22), look=(-0.22, 2.0, 1.72), lens=37, move="dolly_in", amount=0.35, ease="out", open="none", note="hook: the train brakes in")
D.shot(1.5, 3.0, "station", size="medium", angle="eye", pos=(-0.62, -0.72, 1.86), look=(0.12, 2.0, 1.97), lens=44, move="static", note="aura")
D.shot(3.0, 4.5, "bay", size="wide", angle="eye", pos=(0.14, -2.70, 1.45), look=(0.0, 1.2, 1.30), lens=25, move="dolly_in+arc_left", amount=0.4, into="whip_left", note="the pitch")
D.shot(4.5, 6.0, "bay", size="close", angle="low", pos=(-0.10, -0.85, 1.05), look=(-0.62, 0.62, 1.36), lens=38, move="dolly_in", amount=0.5, note="your savings: crash zoom")
D.shot(6.0, 7.5, "bay", size="medium", angle="eye", pos=tuple(CAM_N1), look=(0.0, 1.5, 1.10), lens=42, move="static", note="question one: dead still")
D.shot(7.5, 9.0, "bay", size="full", angle="high", pos=(0.12, -2.05, 1.72), look=(0.0, 0.8, 1.18), lens=30, move="dolly_in", amount=0.6, note="no answer")
D.shot(9.0, 10.5, "vestibule", size="wide", angle="eye", pos=(0.20, -2.05, 1.42), look=(-0.02, 1.0, 1.18), lens=25, move="dolly_in", amount=0.5, into="push", note="the coach votes")
D.shot(10.5, 12.0, "vestibule", size="medium", angle="low", pos=(-0.32, -0.92, 0.80), look=(-0.02, 0.9, 1.34), lens=27, move="arc_right", amount=0.9, roll=5.0, note="the chant")
D.shot(12.0, 13.5, "vestibule", size="close", angle="eye", pos=tuple(CAM_V), look=(-0.12, 1.15, 1.13), lens=44, move="static", note="question two: dead still")
D.shot(13.5, 15.0, "halt", size="wide", angle="low", pos=(-0.62, -2.5, 1.05), look=(-0.25, 2.2, 1.62), lens=29, move="crane_up", amount=0.45, into="blend", note="his big source")
D.shot(15.0, 16.5, "halt", size="close", angle="eye", pos=(-0.92, -0.35, 1.42), look=(-0.36, 1.55, 1.33), lens=46, move="dolly_in", amount=0.5, note="he hears it ring")
D.shot(16.5, 18.0, "bay", size="medium", angle="low", pos=(-0.12, -1.35, 1.18), look=(0.80, 0.5, 1.98), lens=32, move="crane_up", amount=0.35, into="blend", note="upstairs")
D.shot(18.0, 19.5, "bay", size="close", angle="low", pos=(0.12, -1.10, 1.72), look=(0.59, 0.34, 2.24), lens=36, move="dolly_in", amount=0.3, into="smash", note="the barber")
D.shot(19.5, 20.6, "bay", size="full", angle="eye", pos=(-0.15, -2.35, 1.55), look=(0.02, 0.4, 1.62), lens=30, move="truck_left", amount=0.5, note="ticket checker")
D.shot(20.6, 21.75, "bay", size="close", angle="high", pos=(-0.18, -0.85, 1.72), look=(-0.38, 0.62, 1.25), lens=40, move="dolly_in", amount=0.7, note="last stand")
D.shot(21.75, 24.0, "bay", size="medium", angle="eye", pos=tuple(CAM_N2), look=(0.0, 1.5, 1.12), lens=27, move="static", note="punchline: dead still")

apply_vis()
inked.ready(FRAMES)
D.finish()


# the camera's temper: it travels with the train, sways and crash-zooms for Mamaji, and stops dead for Nani
def nudge(i, loc=None, rot=None, zoom=None):
    cam = D.cams[i]; acts = []
    for block in (cam, cam.data):                               # the camera and its lens may share one action: touch it once
        ac = block.animation_data and block.animation_data.action
        if ac and ac not in acts:
            acts.append(ac)
    for ac in acts:
        for fc in film._fcurves(ac):
            for kp in fc.keyframe_points:
                f = kp.co.x
                if fc.data_path == "location" and loc:
                    d = loc(f)[fc.array_index]
                elif fc.data_path == "rotation_euler" and rot:
                    d = rot(f)[fc.array_index]
                elif fc.data_path == "lens" and zoom:
                    d = kp.co.y * (zoom(f) - 1)
                else:
                    continue
                kp.co.y += d; kp.interpolation = "LINEAR"       # (left-behind curve handles would swing the camera between frames)


def sway(a):
    return dict(loc=lambda f: (0.016 * a * math.sin(f * 0.21) + 0.006 * a * math.sin(f * 0.83), 0.0, 0.010 * a * math.sin(f * 0.37 + 1) + 0.004 * a * math.sin(f * 1.1)),
                rot=lambda f: (0.004 * a * math.sin(f * 0.31), 0.013 * a * math.sin(f * 0.21 + 0.5), 0.006 * a * math.sin(f * 0.17)))


def crash(t, frm=0.60, n=7):
    """A crash zoom landing n frames after t, with a small overshoot."""
    def z(f):
        u = min(1.0, max(0.0, (f - F(t)) / n)); k = f - F(t) - n
        return frm + (1 - frm) * (1 - (1 - u) ** 3) + (0.05 * math.exp(-k / 4) * math.sin(k * 0.8) if k > 0 else 0)
    return z


nudge(0, loc=lambda f: (0.95 * train_x(f), 0, 0))                    # it rides along with the braking train
nudge(2, zoom=lambda f: 1.0 if f < F(3.3) else 1.0 + 0.16 * (1 - (1 - min(1, (f - F(3.3)) / 6)) ** 3), **sway(1.0))
nudge(3, zoom=crash(4.5), **sway(1.3))
nudge(5, **sway(1.0)); nudge(6, **sway(1.3)); nudge(7, **sway(1.7))
nudge(9, **sway(0.25)); nudge(10, zoom=lambda f: 1.0 if f < F(15.62) else 1.0 + 0.22 * (1 - (1 - min(1, (f - F(15.62)) / 6)) ** 3), **sway(0.25))
nudge(12, zoom=crash(18.0, 0.74)); nudge(14, zoom=crash(20.6, 0.8, 9))
inked.finish(D, FRAMES)
for c in inked._CUTOUTS:
    c._shown = None                                             # each cutout was drawn once before it had a pose: draw frame 1 again

# ================================================================== CAPTIONS (timed on the voice)
ov = Overlay(S)
ov.text("Define aura:", "caption", 1, F(3.2), y=1200 / 1920, cards=False)
ov.text("Nani refusing Mamaji's", "caption", 1, F(3.2), y=1284 / 1920, cards=False)
ov.text("'secret' tip.", "caption", 1, F(3.2), y=1368 / 1920, cards=False)
ov.text("“Sure-shot!", "caption", F(3.2), F(4.1), cards=False)
ov.text("Give me your", "caption", F(4.1), F(4.75), cards=False)
ov.text("₹50,000 savings!”", "caption", F(4.75), F(6.05), cards=False)
ov.text("“How does it", "caption", F(6.05), F(6.5), cards=False)
ov.text("make money?”", "caption", F(6.5), F(7.55), cards=False)
ov.text("“It's... secret.”", "caption", F(7.55), F(8.95), cards=False)
ov.text("So he makes", "caption", F(8.95), F(9.5), cards=False)
ov.text("the whole coach", "caption", F(9.5), F(10.15), cards=False)
ov.text("vote yes.", "caption", F(10.15), F(11.8), cards=False)
ov.text("“And if it fails?”", "caption", F(12.05), F(13.45), cards=False)
ov.text("So he calls", "caption", F(13.45), F(14.1), cards=False)
ov.text("his big source.", "caption", F(14.1), F(15.6), cards=False)
ov.text("But it rings...", "caption", F(16.3), F(17.15), cards=False)
ov.text("upstairs.", "caption", F(17.15), F(18.0), cards=False)
ov.text("It's his barber!", "caption", F(18.0), F(19.45), cards=False)
ov.text("With no ticket.", "caption", F(19.45), F(20.55), cards=False)
ov.text("“But he's a genius!”", "caption", F(20.55), F(21.75), cards=False)
ov.text("“Pehle ticket.", "caption", F(21.85), F(22.8), cards=False)
ov.text("Phir tip.”", "caption", F(22.8), FRAMES + 1, cards=False)

render.run(S, ov, render.cli())
