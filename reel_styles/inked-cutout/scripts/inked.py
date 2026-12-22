"""Inked Cutout Diorama kit, the Realistic look: a real place filmed with a real camera, and people who are printed,
layered paper cutouts standing in it.

    import inked, photo, village as V
    import setlib as L
    inked.look(warmth=0.17)                         # the camera (photo.look) and the captions
    kind = inked.opening()                          # "vehicle" or "run": this Reel's opening (50/50)
    ...build each place with photo / setlib / village / nyc (real things, one sun, real air)...
    c = inked.Cutout("ravi", loc, look=dict(hair="quiff", outfit="jacket", outfit_col="#2C3C70"))
    c.face(1, eyes="smug", mouth="smirk"); c.gesture(10, "finger", "left"); c.talk(10, 40)
    c.run(1, 45, to=(4, 0)); inked.run_gravel(c, 1, 45); c.hold(phone, "left")
    car = inked.Roadster(paint_col="9E1B2B"); car.skid_in(1, 40, start=(-9, -1), stop=(0, 0), yaw0=0, yaw1=28)
    c.ride(car); ...
    inked.ready(FRAMES); D.finish(); inked.finish(D, FRAMES)   # cutouts keyed, filmed, face every camera

Everything is computed from the frame number with fixed seeds (any frame renders the same on any machine).
"""
import os, math, random, zlib, json, tempfile
import bpy, bmesh
import numpy as np
from mathutils import Vector, Matrix, Euler
import kit, render, photo
import cutout as CUT
import paper
import setlib as SL                    # scanned objects and photographed surfaces

HERE = os.path.dirname(os.path.abspath(__file__))
ASSETS = os.path.join(HERE, "..", "assets")
SERIF = os.path.join(ASSETS, "PlayfairDisplay-ExtraBold.ttf")
FPS = 30


def lin(h):
    return tuple(kit.rgb(h.lstrip("#")))


# the brand mascot, Mr. Fino (a camel in a green FINO cap, green polo with yellow trim, khaki cargo
# shorts; drawn by mascot.py). He is the main character of every Reel in this style.
MR_FINO = dict(species="camel")


# ------------------------------------------------------------------ the opening rule
def opening():
    """This Reel's opening, 50/50 over Reels: "vehicle" (a character arrives in a vehicle: a skid,
    tyre smoke, gravel) or "run" (a character runs in, gravel kicking up, with one dominant 3D thing
    pulling the eye). Fixed per Reel (from its folder name), so every render machine agrees.
    RXT_INKED_OPENING=vehicle|run overrides it for a test."""
    kind = os.environ.get("RXT_INKED_OPENING")
    if kind not in ("vehicle", "run"):
        name = os.path.basename(os.path.normpath(os.getcwd()))
        kind = "vehicle" if zlib.crc32(name.encode()) % 2 == 0 else "run"
    try:
        with open("opening.json", "w") as fh:
            json.dump({"opening": kind}, fh)
    except OSError:
        pass
    print(f"INKED_OPENING {kind}", flush=True)
    return kind


# ------------------------------------------------------------------ look
def look(warmth=0.15, contrast=1.15, samples=None, **kw):
    """The camera of photo.look (true light, eight bounces, lens glare, a photographic tone curve), focus that stays deep,
    and this style's captions: a 3 px black outline and a soft drop shadow, never graded."""
    photo.look(warmth=warmth, contrast=contrast, samples=samples, face=0.0, **kw)
    photo.CAM["meter"] = 0.8                                     # printed board and lime walls in the sun: a lighter picture than the other photo-real styles
    render.SURFACE.update(wear=1.0)                              # real things are worn (render.py's profile for this name is the Cartoonised look's clean model)

    def composite(base, top):
        """Captions: 3 px black outline (in the text layer) + black drop shadow 3 px down,
        7 px blur, 70%. Rows run bottom-up."""
        hgt = base.shape[0]
        al = top[..., 3]
        sh = np.clip(np.roll(render._blur(al, 7 * hgt / 1920 / 2), -int(3 * hgt / 1920), axis=0) * 0.7, 0, 0.7)
        out = base.copy()
        out[..., :3] *= (1 - sh[..., None])
        a = al[..., None]
        out[..., :3] = top[..., :3] * a + out[..., :3] * (1 - a)
        out[..., 3] = 1
        return out

    render.composite = composite


# ------------------------------------------------------------------ materials for hand-made pieces
def _noise_mat(name, col, rough, metal=0.0, var=0.06, scale=3.0, coat=0.0, emit=None, estr=0.0,
               sss=0.0, trans=0.0):
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; N = nt.nodes
    b = N["Principled BSDF"]
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    base = lin(col)
    if var:
        tc = N.new("ShaderNodeTexCoord")
        nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = scale; nz.inputs["Detail"].default_value = 1.5
        nt.links.new(tc.outputs["Object"], nz.inputs["Vector"])
        rp = N.new("ShaderNodeValToRGB")
        rp.color_ramp.elements[0].color = tuple(max(0, x * (1 - var * 2)) for x in base[:3]) + (1,)
        rp.color_ramp.elements[1].color = tuple(min(1, x * (1 + var)) for x in base[:3]) + (1,)
        rp.color_ramp.elements[0].position = 0.35; rp.color_ramp.elements[1].position = 0.65
        nt.links.new(nz.outputs["Fac"], rp.inputs["Fac"]); nt.links.new(rp.outputs["Color"], b.inputs["Base Color"])
    else:
        b.inputs["Base Color"].default_value = base
    if coat:
        b.inputs["Coat Weight"].default_value = coat; b.inputs["Coat Roughness"].default_value = 0.04
    if emit:
        b.inputs["Emission Color"].default_value = lin(emit); b.inputs["Emission Strength"].default_value = estr
    if sss:
        b.inputs["Subsurface Weight"].default_value = sss
    if trans:
        b.inputs["Transmission Weight"].default_value = trans; b.inputs["IOR"].default_value = 1.45
    return m


def paint(col, rough=0.62):        return _noise_mat(f"paint_{col}", col, rough, var=0.065)
def plaster(col="EEDDBB"):
    """Hand-painted plaster: soft brush patches and trowel marks in this colour."""
    return SL.surface("beige_wall_001", 2.2, tint=col.lstrip("#"), relief=1.6, coords="object", name=f"plaster_{col}")
def dark_wood(col="5A2A22"):
    """Painted timber with a brushed grain."""
    return SL.surface("wood_table_worn", 1.3, tint=col.lstrip("#"), keep=0.35, relief=1.6, coords="object", name=f"dwood_{col}")
def stone(col="B8A592"):           return SL.surface("stone_block_wall", 1.6, tint=col.lstrip("#"), keep=0.35, relief=2.0, coords="object", name=f"stone_{col}")
def brick(col="B5653F"):           return SL.surface("red_brick_03", 1.4, tint=col.lstrip("#"), keep=0.35, relief=2.0, coords="object", name=f"inkbrick_{col}")
def foliage(col="5E9A3E"):         return _noise_mat(f"leaf_{col}", col, 0.65, var=0.12, scale=2.5, sss=0.15)
def fabric(col="B5283A"):          return SL.surface("rough_linen", 0.7, tint=col.lstrip("#"), relief=2.0, sheen=0.5, coords="object", name=f"fab_{col}")
def gold():                        return _noise_mat("gold", "E7BB83", 0.3, metal=1.0, var=0.03)
def chrome():                      return _noise_mat("chrome", "D9DADF", 0.12, metal=1.0, var=0.05)
def ceramic(col="F6F2EA"):         return _noise_mat(f"ceramic_{col}", col, 0.2, var=0.02, coat=0.5)
def rubber():                      return _noise_mat("rubber", "1E1B1E", 0.75, var=0.0)
def car_paint(col):
    """Old enamel under clear lacquer: slightly wavy, dusty towards the ground."""
    name = f"carpaint_{col}"
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m = _noise_mat(name, col, 0.38, metal=0.1, var=0.03, scale=1.2, coat=1.0); nt = m.node_tree; N, C = nt.nodes, nt.links.new; b = N["Principled BSDF"]; b.inputs["Coat Roughness"].default_value = 0.06
    g = N.new("ShaderNodeNewGeometry"); sp = N.new("ShaderNodeSeparateXYZ"); C(g.outputs["Position"], sp.inputs[0]); z = N.new("ShaderNodeTexNoise"); z.inputs["Scale"].default_value = 6; z.inputs["Detail"].default_value = 6; C(g.outputs["Position"], z.inputs["Vector"])
    lo = N.new("ShaderNodeMapRange"); lo.inputs["From Min"].default_value = 0.25; lo.inputs["From Max"].default_value = 0.85; lo.inputs["To Min"].default_value = 0.75; lo.inputs["To Max"].default_value = 0.05; C(sp.outputs["Z"], lo.inputs["Value"]); mu = N.new("ShaderNodeMath"); mu.operation = "MULTIPLY"; C(lo.outputs[0], mu.inputs[0]); C(z.outputs["Fac"], mu.inputs[1])
    old = next(l for l in nt.links if l.to_socket == b.inputs["Base Color"]).from_socket; mx = N.new("ShaderNodeMix"); mx.data_type = "RGBA"; C(mu.outputs[0], mx.inputs["Factor"]); C(old, mx.inputs["A"]); mx.inputs["B"].default_value = lin("9A8A74"); C(mx.outputs["Result"], b.inputs["Base Color"])
    cw = N.new("ShaderNodeMath"); cw.operation = "SUBTRACT"; cw.inputs[0].default_value = 1.0; C(mu.outputs[0], cw.inputs[1]); C(cw.outputs[0], b.inputs["Coat Weight"])
    w = N.new("ShaderNodeTexNoise"); w.inputs["Scale"].default_value = 9; w.inputs["Detail"].default_value = 2; C(g.outputs["Position"], w.inputs["Vector"]); bp = N.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.12; bp.inputs["Distance"].default_value = 0.01; C(w.outputs["Fac"], bp.inputs["Height"]); C(bp.outputs[0], b.inputs["Coat Normal"])
    return m
def glass_glow(col="FFD58A", strength=2.5):
    return _noise_mat(f"glassglow_{col}_{strength}", col, 0.1, var=0.02, emit=col, estr=strength)
def glass():                       return _noise_mat("glass", "DDE6EE", 0.03, var=0.0, trans=1.0)
def skin(col="F2B8A8"):            return _noise_mat(f"skin_{col}", col, 0.5, var=0.06, sss=0.4)


# ------------------------------------------------------------------ geometry (chunky, bevelled)
def box(loc, size, m, rz=0.0, bevel=0.03, seg=3, rot=None):
    """A bevelled box: bevel width = bevel x its smallest side (spec: 2-4%), 2-3 segments."""
    o = kit._new("Cube", lambda bm: bmesh.ops.create_cube(bm, size=1, matrix=Matrix.Diagonal((*size, 1)), calc_uvs=True), loc, rot or (0, 0, rz))
    md = o.modifiers.new("bev", "BEVEL"); md.width = max(0.004, bevel * min(size)); md.segments = seg
    md.limit_method = "ANGLE"
    o.data.materials.append(m)
    for p in o.data.polygons:
        p.use_smooth = True
    return o


def ball(loc, r, m, scale=(1, 1, 1), sub=3):
    o = kit._new("Icosphere", lambda bm: bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=r, calc_uvs=True), loc)
    o.scale = scale
    return kit._finish(o, m, smooth=True)


def cyl(loc, r, d, m, verts=32, rot=(0, 0, 0), bevel=0.25):
    o = kit._new("Cylinder", lambda bm: bmesh.ops.create_cone(bm, cap_ends=True, segments=verts, radius1=r, radius2=r, depth=d, calc_uvs=True), loc, rot)
    if bevel:
        md = o.modifiers.new("bev", "BEVEL"); md.width = min(r, d) * bevel; md.segments = 3; md.limit_method = "ANGLE"
    return kit._finish(o, m, smooth=True)


def torus(loc, R, r, m, rot=(0, 0, 0), maj=48, mn=12):
    bpy.ops.mesh.primitive_torus_add(location=loc, rotation=rot, major_radius=R, minor_radius=r,
                                     major_segments=maj, minor_segments=mn)
    o = bpy.context.object; o.data.materials.append(m); bpy.ops.object.shade_smooth()
    return o


def pivot(objs, loc, rz):
    """Parent objs to an empty, then place/rotate the whole group (build at the origin facing -y)."""
    e = kit.empty(loc, "pivot")
    for o in objs:
        if o.parent is None:
            o.parent = e
    e.rotation_euler = (0, 0, rz)
    return e


class _Collect:
    """with _Collect() as c: ... -> c.objs = everything built inside."""
    def __enter__(self):
        self.before = set(bpy.data.objects); return self

    def __exit__(self, *a):
        self.objs = [o for o in bpy.data.objects if o not in self.before]
        return False

# ------------------------------------------------------------------ set pieces
def barrel(loc=(0, 0, 0), r=1.4, w=2.4, col="8A5230"):
    """A big wooden barrel lying on its side along y: separate bulging staves, iron hoops with rivets, a
    planked head and a bung. Returns its pivot (centre): keyframe location and rotation_euler.y to roll it."""
    with _Collect() as c:
        n = 22; tones = [dark_wood(col), dark_wood("9A6238"), dark_wood("7A4628")]
        for k in range(n):
            a = k * math.tau / n; wd = math.tau * r / n * 0.98
            for q in range(6):                                       # each stave in six segments along the bulge
                t0, t1 = -0.5 + q / 6, -0.5 + (q + 1) / 6; f = lambda t: r * (1 - 0.62 * t * t)
                rm = (f(t0) + f(t1)) / 2; sl = math.atan2(f(t1) - f(t0), w / 6)
                box((math.cos(a) * rm, (t0 + t1) / 2 * w, math.sin(a) * rm), (0.1, w / 6 * 1.03, wd * rm / r), tones[(k * 7) % 3], bevel=0.12, seg=2, rot=(0, -a, 0) if abs(sl) < 9 else None)
        iron = paint("3A3A44", 0.4)
        for t in (-0.44, -0.24, 0.24, 0.44):
            torus((0, t * w, 0), r * (1 - 0.62 * t * t) + 0.045, 0.05, iron, rot=(math.pi / 2, 0, 0), mn=8)
            for k in range(6):
                a = k * math.tau / 6; ball((math.cos(a) * (r * (1 - 0.62 * t * t) + 0.1), t * w, math.sin(a) * (r * (1 - 0.62 * t * t) + 0.1)), 0.03, gold(), sub=2)
        for s in (-1, 1):
            cyl((0, s * w * 0.43, 0), r * 0.85, 0.06, dark_wood("7A4628"), rot=(math.pi / 2, 0, 0))
            for k in range(-3, 4):
                hh = 2 * math.sqrt(max(0.02, (r * 0.8) ** 2 - (k * r * 0.23) ** 2)); box((k * r * 0.23, s * w * 0.45, 0), (r * 0.225, 0.06, hh), tones[k % 3], bevel=0.12, seg=2)
    return pivot(c.objs, loc, 0)


class Sign:
    """In-world text lives on 3D objects: a bold classic serif in cream/gold on a deep field, framed
    by a moulding. Every string must also be in meta.json (the pipeline checks .text calls)."""
    def __init__(self, loc, size=(1.5, 0.5), rz=0.0, field="161D4A", frame="E7BB83"):
        self.loc, self.size, self.rz = Vector(loc), size, rz
        self.parts = [box(loc, (size[0], 0.08, size[1]), paint(field, 0.5), rz=rz, bevel=0.15),
                      box(Vector(loc) + Vector((0, 0.02, 0)), (size[0] + 0.12, 0.06, size[1] + 0.12), gold(), rz=rz, bevel=0.15)]

    def text(self, body, color="F6E9D8", scale=0.55):
        f = bpy.data.fonts.load(SERIF)
        nrm = Vector((math.sin(self.rz), -math.cos(self.rz), 0))
        bpy.ops.object.text_add(location=self.loc + nrm * 0.045, rotation=(math.pi / 2, 0, self.rz))
        t = bpy.context.object; t.data.body = body; t.data.font = f
        t.data.size = self.size[1] * scale; t.data.align_x = "CENTER"; t.data.align_y = "CENTER"
        t.data.extrude = 0.004
        t.data.materials.append(_noise_mat(f"signtxt_{color}", color, 0.4, metal=0.6 if color == "E7BB83" else 0.0, var=0.0))
        bpy.context.view_layer.update()
        if t.dimensions.x > self.size[0] * 0.9:
            k = self.size[0] * 0.9 / t.dimensions.x; t.scale = (k, k, k)
        self.parts.append(t)
        return t


def sign(loc, size=(1.5, 0.5), rz=0.0, field="161D4A", frame="E7BB83"):
    return Sign(loc, size, rz, field, frame)


# ------------------------------------------------------------------ paths
def _catmull(pts, n=200):
    P = [Vector((p[0], p[1], p[2] if len(p) > 2 else 0.0)) for p in pts]
    if len(P) == 2:
        return [P[0].lerp(P[1], i / n) for i in range(n + 1)]
    P = [P[0] * 2 - P[1]] + P + [P[-1] * 2 - P[-2]]
    out = []
    seg = len(P) - 3
    for s in range(seg):
        p0, p1, p2, p3 = P[s:s + 4]
        for i in range(n // seg + (1 if s == seg - 1 else 0)):
            t = i / (n // seg)
            t2, t3 = t * t, t * t * t
            out.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2 + (-p0 + 3 * p1 - 3 * p2 + p3) * t3))
    return out


class Path:
    """A smooth path through points; at(u) -> (position, heading radians, distance) for u 0..1 of its length."""
    def __init__(self, pts):
        self.p = _catmull(pts)
        self.s = [0.0]
        for a, b in zip(self.p, self.p[1:]):
            self.s.append(self.s[-1] + (b - a).length)
        self.L = self.s[-1] or 1e-6

    def at(self, u):
        d = min(max(u, 0.0), 1.0) * self.L
        i = max(0, min(len(self.s) - 2, next((k for k, v in enumerate(self.s) if v >= d), len(self.s) - 1) - 1))
        a, b = self.p[i], self.p[i + 1]
        seg = (self.s[i + 1] - self.s[i]) or 1e-6
        p = a.lerp(b, (d - self.s[i]) / seg)
        t = (b - a)
        return p, math.atan2(t.y, t.x), d


EASES = {"inout": lambda u: u * u * (3 - 2 * u), "in": lambda u: u ** 2.2, "out": lambda u: 1 - (1 - u) ** 2.6,
         "linear": lambda u: u, "brake": lambda u: 1 - (1 - u) ** 3.2}


# ------------------------------------------------------------------ 2D cutout characters
_CUTOUTS = []


class Cutout:
    """A person as a printed, layered paper cutout that turns to face the camera, drawn frame by frame (front or
    three-quarter; profile only for walking and running; turns are drawing swaps). It is a real thing in the place:
    the sun lights it, the board has thickness, its layers throw shadows on each other and on the ground.

    look: see cutout.py (hair, hair_col, hat, outfit, outfit_col, accent_col, shoe_col, tie, glasses,
    mustache, bindi). turn: how far the card is turned away from the lens (radians), so its cut edges show.
    c.board is the card itself: parent things to it (y = -0.2 is in front of every layer), or use c.hold.
    """
    def __init__(self, name, loc=(0, 0, 0), height=1.7, look=None, time=None, seed=1, turn=0.3):
        self.name, self.height, self.seed, self.turn = name, height, seed, turn
        self.look = dict(look or {})
        self.mpp = height / ((CUT.FOOT - CUT.TOP) * CUT.U)      # metres per pixel of the drawing
        self.g = kit.empty(loc, f"cut_{name}")
        self.card = kit.empty((0, 0, 0), f"cut_{name}_card"); self.card.parent = self.g      # turns to the camera
        self.board = kit.empty((0, 0, 0), f"cut_{name}_board"); self.board.parent = self.card
        ph = np.random.default_rng(seed + 3).random(3) * 6.28
        self._bend = lambda x, z: 0.078 * x * x + 0.006 * np.sin(3.1 * z + ph[0]) * np.cos(2.3 * x + ph[1]) + 0.003 * np.sin(7 * x + 5 * z + ph[2])
        self.sheets, self._mesh, self._key = [], {}, []
        self.faces, self.gest, self.talks, self.gaits, self.moves, self.sits, self.held = [], [], [], [], [], [], []
        self.parent, self.seat = None, None
        self.base = Vector(loc)
        self.cache = os.path.join(tempfile.gettempdir(), "rxt_cutouts", f"{os.path.basename(os.getcwd())}_{name}_{zlib.crc32(json.dumps(self.look, sort_keys=True).encode())}_p")
        os.makedirs(self.cache, exist_ok=True)
        self._shown = None
        self._keyed = False
        for _ in range(10):
            self._sheet()
        self.show(1)
        _CUTOUTS.append(self)

    @property
    def scale(self):
        """Size relative to the coin buddy (2.5 m), so the film helper frames it the same way."""
        return self.height / 2.5

    def _sheet(self):
        k = len(self.sheets); img = bpy.data.images.new(f"cut_{self.name}_{k}", 4, 4); img.source = "FILE"
        none = bpy.data.meshes.get("cut_none") or bpy.data.meshes.new("cut_none"); o = bpy.data.objects.new(f"cut_{self.name}_sheet{k}", none); bpy.context.scene.collection.objects.link(o)
        o.parent = self.board; o.location = (0, -k * paper.STEP, 0); self.sheets.append((o, img, paper.stock(f"paper_{self.name}_{k}", img))); self._key.append(None)

    # ---- acting (frames are 1-based)
    def face(self, f, eyes=None, mouth=None, brows=None, brow_up=None):
        """Swap expression drawings at frame f (eyes: dot smug surprised squeeze closed sad;
        mouth: closed flat frown small smirk wide; brows: angle, + worried/raised, - smug/angry)."""
        self.faces.append((f, dict(eyes=eyes, mouth=mouth, brows=brows, brow_up=brow_up)))

    def gesture(self, f, pose="finger", hand="left"):
        """One clear gesture, eased in over 6 frames then held (rest finger palm wave point chin
        mouth shrug cheer salute hips hold). hand: left, right or both (screen sides)."""
        self.gest.append((f, pose, hand))

    def talk(self, f0, f1):
        """Mouth drawings swap on syllables (closed / small / wide), roughly every 3-4 frames."""
        self.talks.append((f0, f1))

    def walk(self, f0, f1, to, facing=None, ease="linear"):
        self._gait(f0, f1, to, "walk", facing, ease)

    def run(self, f0, f1, to, facing=None, ease="linear"):
        self._gait(f0, f1, to, "run", facing, ease)

    def _gait(self, f0, f1, to, kind, facing, ease):
        p0 = self.pos(f0)
        to = Vector((to[0], to[1], p0.z))
        if facing is None:
            facing = 1 if (to - p0).x >= 0 else -1
        self.gaits.append((f0, f1, kind, facing))
        self.moves.append((f0, f1, p0, to, ease))

    def move(self, f0, f1, to, ease="inout"):
        """Slide without stepping (being carried, standing on something moving)."""
        p0 = self.pos(f0)
        self.moves.append((f0, f1, p0, Vector((to[0], to[1], to[2] if len(to) > 2 else p0.z)), ease))

    def sit(self, f0, f1=None):
        self.sits.append((f0, f1 or 10 ** 6))

    def ride(self, vehicle, seat="driver", f0=1, f1=None):
        """Sit in a vehicle (Roadster or any object): parented to it, seated, legs hidden by the body."""
        obj = getattr(vehicle, "body", vehicle)
        loc = Vector(vehicle.seats[seat]) if hasattr(vehicle, "seats") else Vector(seat)
        self.g.parent = obj
        hip = (CUT.FOOT - 1330) * CUT.U * self.mpp     # standing hip height; seated legs fold under
        self.base = loc - Vector((0, 0, hip - 0.12))
        self.g.location = self.base
        self.parent = obj
        self.sit(f0, f1)

    # ---- state
    def pos(self, f):
        p = Vector(self.base)
        for f0, f1, a, b, e in self.moves:
            if f >= f0:
                u = 1.0 if f1 <= f0 else min(1.0, (f - f0) / (f1 - f0))
                p = a.lerp(b, EASES.get(e, EASES["linear"])(u))
        return p

    def _gait_at(self, f):
        for f0, f1, kind, facing in self.gaits:
            if f0 <= f <= f1:
                return kind, facing, f0
        return None

    def state(self, f):
        st = dict(eyes="dot", mouth="closed", brows=0, brow_up=0)
        for k, d in sorted(self.faces, key=lambda x: x[0]):
            if k <= f:
                st.update({a: b for a, b in d.items() if b is not None})
        for f0, f1 in self.talks:
            if f0 <= f <= f1:
                st["mouth"] = ("closed", "small", "wide", "small", "closed", "wide", "small", "closed")[((f - f0) // 4) % 8]
        rng = random.Random(self.seed * 7919)
        t, blinks = 1, []
        while t < f + 4:
            t += rng.randint(60, 120); blinks.append(t)
        st["blink"] = any(b <= f < b + 3 for b in blinks)
        g = self._gait_at(f)
        if g:
            kind, facing, f0 = g
            cyc = 12 if kind == "run" else 18
            st.update(view="side", facing=facing, gait=kind, phase=((f - f0) % cyc) / cyc)
            return st
        if any(a <= f <= b for a, b in self.sits):
            st["gait"] = "sit"
        arms = {"left": CUT.arm_pose("rest", "left"), "right": CUT.arm_pose("rest", "right")}
        for k, pose, hand in sorted(self.gest, key=lambda x: x[0]):
            if k > f:
                break
            u = min(1.0, (f - k) / 6.0)
            for side in (("left", "right") if hand == "both" else (hand,)):
                tgt = CUT.arm_pose(pose, side)
                if pose == "wave" and f - k > 6:
                    e, h, ang, kind = tgt
                    w = math.sin((f - k) * 0.55)
                    tgt = (e, (h[0] + 40 * w * (1 if side == "left" else -1), h[1]), ang + 18 * w, kind)
                arms[side] = CUT.blend_pose(arms[side], tgt, u)
            if pose == "rest":
                pass
        st["arms"] = arms
        return st

    def _files(self, part, k):
        """The print and the board of one sheet, worked out once per drawing (frames with the same pose share them)."""
        name = lambda what: f"{zlib.crc32(repr(what).encode()):08x}"; png = os.path.join(self.cache, f"{part.name}_{name(part.ink)}.png"); cut = os.path.join(self.cache, f"{part.name}_{name(part.shape)}.cut.png"); mk = (part.shape, k); img = None
        if not os.path.exists(png) or (mk not in self._mesh and not os.path.exists(cut)):
            img = part.draw()
            for path, im in ((png, paper.ink(img, zlib.crc32(part.name.encode()) % 997 + self.seed)), (cut, img.split()[3])):
                tmp = f"{path}.{os.getpid()}.png"; im.save(tmp, compress_level=1); os.replace(tmp, path)
        if mk not in self._mesh:
            from PIL import Image
            al = img.split()[3] if img else Image.open(cut).convert("L")
            self._mesh[mk] = paper.mesh(f"cut_{self.name}_{part.name}", al, self.mpp, self._bend, (self.sheets[k][2], paper.core()))
        return png, self._mesh[mk]

    def show(self, f):
        if self._shown == f:
            return
        parts = paper.parts(self.look, self.state(f)); none = bpy.data.meshes["cut_none"]
        for k, (o, img, _) in enumerate(self.sheets):
            if k >= len(parts):
                if o.data != none:
                    o.data = none; self._key[k] = None
                continue
            png, me = self._files(parts[k], k)
            if self._key[k] != png:
                img.filepath = png; img.reload(); self._key[k] = png
            if o.data != me:
                o.data = me
        self._shown = f

    def hold(self, obj, hand="left", f0=1, f1=None, offset=(0, 0, 0)):
        """Puts a small thing (its origin where it is gripped) into a hand; it follows that hand from frame f0 to f1."""
        obj.parent = self.board; self.held.append((obj, hand, f0, f1, Vector(offset)))
        return obj

    def hand(self, f, hand="left"):
        """Where a hand is on the board at frame f (metres, in the board's own axes)."""
        a = self.state(f).get("arms", {}).get(hand) or CUT.arm_pose("rest", hand); x, y = a[1]
        return Vector(((x - CUT.CX) * CUT.U * self.mpp, -0.19, (CUT.FOOT - y) * CUT.U * self.mpp))

    def finish(self, frames):
        """Keys the position, and how the card moves: it stands still, rocks a little as card does when an arm swings
        up, and hops from foot to foot when it walks or runs."""
        if self._keyed:
            return
        self._keyed = True
        for f in range(1, frames + 1):
            g = self._gait_at(f); side = g[1] if g else 1; roll = 0.005 * math.sin(2 * math.pi * f / 83.0 + self.seed); lean = -0.017; bounce = 0.0
            if g:
                kind, facing, f0 = g; cyc = 12 if kind == "run" else 18; a = 2 * math.pi * (f - f0) / cyc
                bounce = abs(math.sin(a)) * self.height * (0.035 if kind == "run" else 0.012); roll += (0.05 if kind == "run" else 0.03) * math.sin(a) + facing * (0.09 if kind == "run" else 0.0)
            for k in {k for k, *_ in self.gest} | {b for _, b, *_ in self.gaits}:
                if 0 < f - k < 40:
                    roll += 0.014 * math.exp(-(f - k) / 7) * math.sin((f - k) * 0.8)
            self.g.location = self.pos(f) + Vector((0, 0, bounce)); self.g.keyframe_insert("location", frame=f)
            self.board.rotation_euler = (lean, roll, self.turn * side * (0.7 if g else 1.0)); self.board.keyframe_insert("rotation_euler", frame=f)
        for obj, hand, f0, f1, off in self.held:
            for f in range(max(1, f0), min(frames, f1 or frames) + 1):
                obj.location = self.hand(f, hand) + off; obj.keyframe_insert("location", frame=f)

    def head(self, f):
        """World point of the head centre at frame f (for sparkles, focus)."""
        bpy.context.scene.frame_set(f)
        return self.card.matrix_world @ Vector((0, 0, (CUT.FOOT - CUT.HCY) * CUT.U * self.mpp))


def _cut_handler(scene, depsgraph=None):
    f = int(round(scene.frame_current + scene.frame_subframe))
    f = max(1, f)
    for c in _CUTOUTS:
        try:
            c.show(f)
        except ReferenceError:
            pass


def ready(frames):
    """Before D.finish(): keys where every cutout stands on every frame, so the cameras follow them."""
    for c in _CUTOUTS:
        c.finish(frames)


def finish(D, frames):
    """After D.finish(): every cutout faces whichever camera is filming (Locked Track per shot
    camera, switched on that shot's frames), and the drawings update every frame."""
    for c in _CUTOUTS:
        c.finish(frames)
        cams = getattr(D, "cams", None) or [bpy.context.scene.camera]
        owner = getattr(D, "owner", None)
        if owner is not None:
            # while two places blend, a cutout in the other place faces the camera filming that place
            owner, mix, shots = list(owner), getattr(D, "mix", {}), D.shots
            home = {n for n, p in D.places.items() if c.card.name in p.coll.all_objects}
            for f, (i, _) in mix.items():
                if f < len(owner) and shots[i].place in home and shots[owner[f]].place not in home:
                    owner[f] = i
        if owner is not None:
            _face_light(D, c, owner, frames)
        for i, cam in enumerate(cams):
            con = c.card.constraints.new("LOCKED_TRACK")
            con.target = cam; con.track_axis = "TRACK_NEGATIVE_Y"; con.lock_axis = "LOCK_Z"
            if owner is None:
                continue
            prev = None
            for f in range(0, frames + 2):
                v = 1.0 if owner[min(f, len(owner) - 1)] == i else 0.0
                if v != prev:
                    con.influence = v; con.keyframe_insert("influence", frame=f)
                    prev = v
        if c.card.animation_data and c.card.animation_data.action:
            for fc in _fcurves(c.card.animation_data.action):
                for kp in fc.keyframe_points:
                    kp.interpolation = "CONSTANT"
    hs = bpy.app.handlers.frame_change_pre
    for h in [h for h in hs if getattr(h, "__name__", "") == "_cut_handler"]:
        hs.remove(h)
    hs.append(_cut_handler)
    _cut_handler(bpy.context.scene)


def _face_light(D, c, owner, frames):
    """The card is always turned a little away from the lens: towards the sun of the place, so its front catches the light."""
    S, sides = bpy.context.scene, {}
    for f in range(1, frames + 1):
        i = owner[min(f, len(owner) - 1)]
        if i not in sides:
            sides[i] = 1.0; w = getattr(D.places[D.shots[i].place], "world", None); sun = w.get("photo_sun") if w else None
            if sun is not None and list(w.get("photo_sunlight", (0, 0, 0)))[0] > 0:
                S.frame_set(f); to = D.cams[i].matrix_world.translation - c.card.matrix_world.translation; sides[i] = 1.0 if to.x * sun[1] - to.y * sun[0] >= 0 else -1.0
        c.board.rotation_euler.z = c.turn * sides[i] * (0.7 if c._gait_at(f) else 1.0); c.board.keyframe_insert("rotation_euler", index=2, frame=f)
    for fc in _fcurves(c.board.animation_data.action):
        if fc.array_index == 2:
            for kp in fc.keyframe_points:
                kp.interpolation = "CONSTANT"


def _fcurves(action):
    if hasattr(action, "fcurves") and action.fcurves is not None:
        try:
            return list(action.fcurves)
        except TypeError:
            pass
    out = []
    for layer in getattr(action, "layers", []):
        for strip in layer.strips:
            for bag in getattr(strip, "channelbags", []):
                out.extend(bag.fcurves)
    return out


# ------------------------------------------------------------------ 3D effects (keyframed, seeded)
def _src(src, f):
    return Vector(src(f)) if callable(src) else Vector(src)


def tyre_smoke(src, f0, f1, heavy=1.0, seed=2):
    """Thick smoke from a sliding or spinning wheel (photo.smoke): it pours out, billows and hangs in the sun."""
    return photo.smoke(src, f0, f1, every=1, life=int(38 * heavy) + 10, r0=0.12, r1=0.75 * heavy + 0.15, rise=0.7, spread=0.2, col="ECE8E2", density=0.95, seed=seed)


def exhaust(src, f0, f1, seed=3):
    return photo.smoke(src, f0, f1, every=2, life=24, r0=0.05, r1=0.3, rise=0.4, spread=0.04, col="C9C6C2", density=0.4, seed=seed)


def dust(src, f0, f1, every=3, seed=4, size=1.0, col="B8A083"):
    """Road dust kicked up by feet or wheels. col: the ground's own colour."""
    return photo.smoke(src, f0, f1, every=every, life=int(26 * size ** .4), r0=0.06 * size, r1=0.38 * size, rise=0.3, spread=0.12 * size, col=col, density=0.55, seed=seed)


def gravel(src, f, n=24, toward=(0, -1, 0), speed=3.0, spread=0.6, life=16, seed=5):
    """Pebbles flung from src at frame f: ballistic arcs (gravity-correct), then gone."""
    rng = random.Random(seed * 131 + f)
    m = _noise_mat("pebble_fly", "8A7C6C", 0.85, var=0.15)
    proto = ball((0, 0, -50), 1.0, m, sub=1)
    d = Vector(toward).normalized()
    out = []
    for _ in range(n):
        o = kit.instance(proto, (0, 0, -50)); out.append(o)
        r = rng.uniform(0.012, 0.03); o.scale = (r, r, r * 0.8)
        v = (d + Vector((rng.uniform(-spread, spread), rng.uniform(-spread, spread), 0))).normalized() * speed * rng.uniform(0.5, 1.1)
        v.z = speed * rng.uniform(0.4, 1.1)
        p0 = _src(src, f)
        o.location = (0, 0, -50); o.keyframe_insert("location", frame=f - 1)
        for a in range(0, life + 1):
            t = a / FPS
            p = p0 + v * t + Vector((0, 0, -4.9 * t * t))
            p.z = max(p.z, 0.01)
            o.location = p; o.keyframe_insert("location", frame=f + a)
        o.location = (0, 0, -50); o.keyframe_insert("location", frame=f + life + 1)
    return out


def _skid_mat():
    """Rubber left on the road: dark, thin, streaky, the ground shows through."""
    m = bpy.data.materials.get("ph_skid")
    if m:
        return m
    m = bpy.data.materials.new("ph_skid"); m.use_nodes = True; m["rxt_up"] = m["ph_ripe"] = 1; nt = m.node_tree; N, C = nt.nodes, nt.links.new; b = N["Principled BSDF"]
    b.inputs["Base Color"].default_value = lin("171412"); b.inputs["Roughness"].default_value = 0.75; g = N.new("ShaderNodeNewGeometry"); u = N.new("ShaderNodeUVMap"); sp = N.new("ShaderNodeSeparateXYZ"); C(u.outputs[0], sp.inputs[0])
    z = N.new("ShaderNodeTexNoise"); z.inputs["Scale"].default_value = 38; z.inputs["Detail"].default_value = 5; C(g.outputs["Position"], z.inputs["Vector"])
    e = N.new("ShaderNodeMath"); e.operation = "PINGPONG"; e.inputs[1].default_value = 0.5; C(sp.outputs["Y"], e.inputs[0]); k = N.new("ShaderNodeMapRange"); k.inputs["From Max"].default_value = 0.2; C(e.outputs[0], k.inputs["Value"])      # soft sides
    r = N.new("ShaderNodeMapRange"); r.inputs["From Min"].default_value = 0.3; r.inputs["From Max"].default_value = 0.72; r.inputs["To Max"].default_value = 0.8; C(z.outputs["Fac"], r.inputs["Value"]); x = N.new("ShaderNodeMath"); x.operation = "MULTIPLY"; C(r.outputs[0], x.inputs[0]); C(k.outputs[0], x.inputs[1]); C(x.outputs[0], b.inputs["Alpha"])
    return m


def skid_marks(points, width=0.2, seed=6, appear=None, z=0.007):
    """Dark rubber tyre marks along a path on the ground. appear=(f0, f1): the marks are laid down along the path
    between those frames (as the tyre passes); None = there from the start. z: above the ground (cobbles need 0.02)."""
    P = Path(points); n = max(4, int(P.L / 0.2)); out = []; q = [P.at(i / n) for i in range(n + 1)]
    W = [width * (0.6 + 0.4 * i / n) / 2 for i in range(n + 1)]; nrm = [Vector((-math.sin(h), math.cos(h), 0)) for _, h, _ in q]
    for i in range(n):
        a, b = q[i][0], q[i + 1][0]; me = bpy.data.meshes.new("skid"); me.from_pydata([(*(a - nrm[i] * W[i])[:2], z), (*(b - nrm[i + 1] * W[i + 1])[:2], z), (*(b + nrm[i + 1] * W[i + 1])[:2], z), (*(a + nrm[i] * W[i])[:2], z)], [], [(0, 1, 2, 3)])
        me.uv_layers.new(name="uv").data.foreach_set("uv", [0, 0, 1, 0, 1, 1, 0, 1]); me.materials.append(_skid_mat()); o = bpy.data.objects.new("skid", me); bpy.context.scene.collection.objects.link(o); o.visible_shadow = False
        if appear:
            fa = int(round(appear[0] + i / n * (appear[1] - appear[0]))); o.hide_render = True; o.keyframe_insert("hide_render", frame=0); o.hide_render = False; o.keyframe_insert("hide_render", frame=max(1, fa))
        out.append(o)
    return out


def run_gravel(c, f0, f1, seed=8):
    """Gravel and dust kicked up at every footfall of a running/walking cutout."""
    out = []
    g = c._gait_at(f0) or ("run", 1, f0)
    cyc = 12 if g[0] == "run" else 18
    for f in range(f0, f1 + 1):
        if (f - f0) % (cyc // 2) == 0:
            kind, facing, _ = c._gait_at(f) or g
            p = c.pos(f) + Vector((-facing * 0.15, 0, 0.03))
            out += gravel(p, f, n=10 if kind == "run" else 5, toward=(-facing, -0.4, 0), speed=2.2, seed=seed + f)
            out.append(dust(p, f, f + 3, every=1, seed=seed + f, size=1.0 if kind == "run" else 0.6))
    return out


def sparkle(D, target, t, size=60, offset=(0.0, 0.0, 0.0)):
    """A 2D yellow four-point sparkle star (#F5D84A, white core) that pops in at time t (0 -> 110%
    -> 100% over 5 frames, then twinkles) over a 3D point or a cutout's head. Set only, never text."""
    from bpy_extras.object_utils import world_to_camera_view
    from PIL import Image, ImageDraw
    f0 = D.frame(t)
    S = bpy.context.scene

    def fx(base, f):
        k = f - f0
        if k < 0:
            return base
        s = 1.1 * k / 3 if k < 3 else (1.1 - 0.05 * (k - 3) if k < 5 else 1.0 + 0.1 * math.sin(k * 0.7))
        p = (target.head(f) if hasattr(target, "head") else Vector(target)) + Vector(offset)
        S.frame_set(f)
        q = world_to_camera_view(S, S.camera, p)
        if q.z <= 0:
            return base
        h, w = base.shape[:2]
        x, y = q.x * w, (1 - q.y) * h
        im = Image.fromarray((np.clip(base[::-1, :, :3], 0, 1) * 255).astype(np.uint8))
        d = ImageDraw.Draw(im)
        r = size * s * w / 1080
        pts = []
        for i in range(8):
            a = math.radians(k * 0.8 + i * 45)
            rr = r if i % 2 == 0 else r * 0.3
            pts.append((x + rr * math.sin(a), y - rr * math.cos(a)))
        d.polygon(pts, fill=(245, 216, 74), outline=(30, 26, 32), width=max(2, int(r * 0.07)))
        q2 = r * 0.15
        d.ellipse([x - q2, y - q2, x + q2, y + q2], fill=(255, 255, 255))
        out = base.copy()
        out[..., :3] = (np.asarray(im, np.float32) / 255)[::-1]
        return out
    render.FX.append(fx)


# ------------------------------------------------------------------ vehicles
def _wing(x, y, wr, m, front=True, width=0.3):
    """A pressed-steel mudguard: a crowned sheet that follows the wheel and sweeps down into the running board."""
    n, k = 40, 9; bm = bmesh.new(); G = []
    for i in range(n + 1):
        u = i / n; a = math.radians(-12 + 178 * u) if front else math.radians(192 - 178 * u); r = wr + 0.075 + 0.05 * math.sin(math.pi * u); run = max(0.0, (u - 0.72) / 0.28)
        px = x + math.cos(a) * r - (1 if front else -1) * run ** 1.5 * 0.2; pz = wr + math.sin(a) * r; w = width * (0.72 + 0.28 * math.sin(math.pi * min(1, u * 1.15)))
        nx, nz = math.cos(a), math.sin(a); row = []
        for j in range(k + 1):
            v = j / k * 2 - 1; d = 0.055 * (abs(v) ** 2.6) + (0.05 if abs(v) == 1 else 0)      # crowned, with a rolled lip
            row.append(bm.verts.new((px - nx * d, y * 1.05 + v * w / 2, pz - nz * d)))
        G.append(row)
    for i in range(n):
        for j in range(k):
            f = bm.faces.new((G[i][j], G[i + 1][j], G[i + 1][j + 1], G[i][j + 1])); f.smooth = True
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); me = bpy.data.meshes.new("wing"); bm.to_mesh(me); bm.free(); me.materials.append(m); o = bpy.data.objects.new("wing", me); bpy.context.scene.collection.objects.link(o)
    s = o.modifiers.new("sheet", "SOLIDIFY"); s.thickness = 0.012; s = o.modifiers.new("fine", "SUBSURF"); s.levels = s.render_levels = 1
    return o


class Roadster:
    """A detailed vintage open-top roadster (two-tone paint, chrome grille with bars, bowl headlamps,
    spoked whitewall wheels, wood dash, tufted bench, spare wheel, bumpers with overriders, a
    number plate). Faces +x. Use .drive / .skid_in / .drive_off; riders sit with Cutout.ride(car)."""
    WR = 0.37

    def __init__(self, paint_col="9E1B2B", cream="F1E4C8", plate="RXT", loc=(0, 0, 0), rz=0.0, lamps=0.7):
        self.parts, self.wheels = [], []
        P = car_paint(paint_col); C = car_paint(cream); CH = chrome(); R = rubber()
        L = _noise_mat("leather", "5A2A22", 0.5, var=0.04, coat=0.3); DK = _noise_mat("cardark", "2A2228", 0.6, var=0.0)
        LAMP = glass_glow("FFF1C8", lamps); TAIL = _noise_mat("tail", "C81E28", 0.2, var=0.0, emit="FF3020", estr=lamps * 0.5)
        WD = _noise_mat("dashwood", "7A3E22", 0.35, var=0.04, coat=0.6); WW = _noise_mat("whitewall", "F4F0E6", 0.6, var=0.0)
        add = self.parts.append
        WR = self.WR
        AX = [(1.42, 0.78), (1.42, -0.78), (-1.35, 0.78), (-1.35, -0.78)]
        tub = box((-0.25, 0, 0.66), (3.0, 1.46, 0.6), P, bevel=0.22 / 0.6 * 0.6 / 1.46, seg=5); add(tub)
        cut = box((-0.45, 0, 1.05), (1.55, 1.22, 0.7), P, bevel=0.2)
        bo = tub.modifiers.new("cockpit", "BOOLEAN"); bo.object = cut; bo.operation = "DIFFERENCE"
        cut.hide_render = True; cut.hide_viewport = True; add(cut)
        for o in (box((-0.45, 0.62, 0.95), (1.6, 0.09, 0.07), L, bevel=0.45), box((-0.45, -0.62, 0.95), (1.6, 0.09, 0.07), L, bevel=0.45),
                  box((-1.25, 0, 0.95), (0.09, 1.3, 0.07), L, bevel=0.45)):
            add(o)
        add(box((1.35, 0, 0.78), (1.55, 1.12, 0.46), P, bevel=0.3, seg=5))
        add(box((1.35, 0, 1.015), (1.5, 0.05, 0.03), CH, bevel=0.4, seg=2))
        for s in (-1, 1):
            for k in range(9):
                add(box((0.85 + k * 0.11, s * 0.565, 0.8), (0.05, 0.03, 0.22), DK, bevel=0.4, seg=2))
        add(box((0.42, 0, 0.88), (0.35, 1.3, 0.3), C, bevel=0.3, seg=4))
        add(box((-1.55, 0, 0.72), (0.75, 1.36, 0.5), P, bevel=0.35, seg=5))
        for (x, y) in AX:
            add(_wing(x, y, WR, C, front=x > 0))
        for s in (-1, 1):
            add(box((0.03, s * 0.86, 0.3), (1.9, 0.26, 0.05), DK, bevel=0.3))
            for k in range(5):
                add(box((-0.55 + k * 0.28, s * 0.86, 0.33), (0.18, 0.22, 0.012), R, bevel=0.4, seg=1))
            add(box((-0.05, s * 0.735, 0.68), (0.012, 0.012, 0.48), DK, bevel=0.3, seg=1))
            add(box((-0.2, s * 0.745, 0.85), (0.12, 0.025, 0.025), CH, bevel=0.45, seg=2))
            add(box((0.3, s * 0.745, 0.62), (2.6, 0.02, 0.03), CH, bevel=0.45, seg=2))
            add(cyl((0.62, s * 0.72, 1.07), 0.012, 0.16, CH, verts=10))
            add(cyl((0.62, s * 0.74, 1.17), 0.06, 0.03, CH, rot=(0, math.pi / 2, 0), verts=24))
        add(box((2.16, 0, 0.74), (0.06, 0.62, 0.52), DK, bevel=0.2))
        t = torus((2.2, 0, 0.74), 0.3, 0.035, CH, rot=(0, math.pi / 2, 0)); t.scale = (1, 1.05, 0.92); add(t)
        for k in range(13):
            add(cyl((2.2, -0.25 + k * 0.042, 0.74), 0.009, 0.48, CH, verts=8, bevel=0.3))
        add(ball((2.23, 0, 1.02), 0.05, gold(), scale=(1.6, 0.5, 1.0)))
        for s in (-1, 1):
            hl = Vector((2.05, s * 0.55, 0.98))
            add(ball(hl, 0.15, CH, scale=(0.9, 1, 1)))
            add(cyl(hl + Vector((0.13, 0, 0)), 0.125, 0.03, LAMP, rot=(0, math.pi / 2, 0), verts=40))
            add(torus(hl + Vector((0.14, 0, 0)), 0.13, 0.016, CH, rot=(0, math.pi / 2, 0)))
            add(cyl(hl + Vector((-0.05, -s * 0.08, -0.15)), 0.02, 0.3, CH, rot=(0.4 * s, 0, 0), verts=10))
            fl = Vector((2.27, s * 0.38, 0.45))
            add(ball(fl, 0.065, CH)); add(cyl(fl + Vector((0.055, 0, 0)), 0.05, 0.02, LAMP, rot=(0, math.pi / 2, 0), verts=24))
        for (x, z) in ((2.36, 0.42), (-2.08, 0.42)):
            add(cyl((x, 0, z), 0.045, 1.7, CH, rot=(math.pi / 2, 0, 0), verts=24, bevel=0.4))
            for s in (-1, 1):
                add(box((x, s * 0.35, z + 0.07), (0.07, 0.07, 0.24), CH, bevel=0.45))
        font = bpy.data.fonts.load(os.path.join(ASSETS, "Montserrat-ExtraBold.ttf"))
        for (x, r) in ((2.42, math.pi / 2), (-2.14, -math.pi / 2)):
            add(box((x, 0, 0.28), (0.02, 0.42, 0.13), _noise_mat("plate", "161D4A", 0.5, var=0.0), bevel=0.3, seg=2))
            if plate:
                bpy.ops.object.text_add(location=(x + math.copysign(0.012, x), 0, 0.28), rotation=(math.pi / 2, 0, r))
                tx = bpy.context.object; tx.data.body = plate; tx.data.font = font; tx.data.size = 0.085
                tx.data.align_x = "CENTER"; tx.data.align_y = "CENTER"; tx.data.extrude = 0.003
                tx.data.materials.append(gold()); add(tx)
        ws = Vector((0.32, 0, 1.2))
        add(box(ws, (0.02, 1.2, 0.42), glass(), bevel=0.1, seg=2, rot=(0, -0.28, 0)))
        for s in (-1, 1):
            add(cyl(ws + Vector((0, s * 0.61, 0)), 0.022, 0.48, CH, rot=(0, -0.28, 0), verts=12))
        add(cyl(ws + Vector((0.06, 0, 0.21)), 0.02, 1.24, CH, rot=(math.pi / 2, 0, 0), verts=12))
        add(box((0.18, 0, 0.98), (0.12, 1.22, 0.18), WD, bevel=0.3))
        for y in (-0.35, -0.18, 0.2):
            add(cyl((0.25, y, 1.0), 0.05, 0.02, CH, rot=(0, math.pi / 2, 0), verts=24))
            add(cyl((0.262, y, 1.0), 0.04, 0.01, C, rot=(0, math.pi / 2, 0), verts=24))
        add(torus((-0.05, 0.3, 1.1), 0.19, 0.016, WD, rot=(0, math.pi / 2 - 0.5, 0)))
        add(cyl((0.06, 0.3, 1.04), 0.018, 0.3, CH, rot=(0, math.pi / 2 - 0.5, 0), verts=10))
        add(box((-0.75, 0, 0.62), (0.6, 1.2, 0.18), L, bevel=0.4, seg=4))
        add(box((-1.05, 0, 0.95), (0.16, 1.2, 0.6), L, bevel=0.4, seg=4, rot=(0, -0.15, 0)))
        for s in (-1, 1):
            add(cyl((-1.95, s * 0.62, 0.72), 0.055, 0.06, TAIL, rot=(0, math.pi / 2, 0), verts=24))
        add(torus((-2.0, 0, 0.82), 0.27, 0.085, R, rot=(0, math.pi / 2, 0)))
        add(cyl((-2.0, 0, 0.82), 0.2, 0.08, C, rot=(0, math.pi / 2, 0), verts=40))
        add(cyl((-1.7, -0.45, 0.22), 0.04, 0.85, CH, rot=(0, math.pi / 2, 0), verts=16))
        add(box((0, 0, 0.32), (3.9, 1.2, 0.18), DK, bevel=0.2))
        for (x, y) in AX:
            w = kit.empty((x, y, WR), "wheel"); self.wheels.append(w)
            side = 1 if y > 0 else -1
            pieces = [torus((0, 0, 0), WR - 0.085, 0.085, R, rot=(math.pi / 2, 0, 0), maj=64, mn=16),
                      torus((0, side * 0.055, 0), WR - 0.12, 0.03, WW, rot=(math.pi / 2, 0, 0), maj=64),
                      torus((0, side * 0.03, 0), WR - 0.17, 0.02, CH, rot=(math.pi / 2, 0, 0)),
                      ball((0, side * 0.07, 0), 0.075, CH, scale=(1, 0.6, 1)),
                      cyl((0, side * 0.02, 0), 0.1, 0.06, CH, rot=(math.pi / 2, 0, 0), verts=32)]
            for k in range(16):
                a = k * math.pi / 8
                pieces.append(cyl((0.15 * math.cos(a), side * 0.02, 0.15 * math.sin(a)), 0.006, 0.11, CH,
                                  rot=(0, -a + math.pi / 2, 0), verts=6, bevel=0.0))
            for p in pieces:
                loc = Vector(p.location); p.parent = w; p.location = loc
        self.rig = kit.empty(loc, "car_rig"); self.rig.rotation_euler = (0, 0, rz)
        self.body = kit.empty((0, 0, 0), "car_body"); self.body.parent = self.rig
        for o in self.parts:
            if o.parent is None:
                o.parent = self.body
        for w in self.wheels:
            w.parent = self.rig
        self.seats = {"driver": (-0.62, 0.3, 0.62), "passenger": (-0.62, -0.3, 0.62), "middle": (-0.62, 0.0, 0.62)}
        self.g = self.rig

    def world(self, local, f=None):
        if f is not None:
            bpy.context.scene.frame_set(f)
        return self.rig.matrix_world @ Vector(local)

    def wheel_point(self, which="rear_near", f=None):
        local = {"rear_near": (-1.35, -0.78, 0.05), "rear_far": (-1.35, 0.78, 0.05),
                 "front_near": (1.42, -0.78, 0.05), "front_far": (1.42, 0.78, 0.05), "exhaust": (-2.15, -0.45, 0.22)}[which]
        return local

    def _key(self, f, pos, yaw, dist, roll=0.0, pitch=0.0, bob=0.0):
        self.rig.location = pos; self.rig.rotation_euler = (0, 0, yaw)
        self.rig.keyframe_insert("location", frame=f); self.rig.keyframe_insert("rotation_euler", frame=f)
        self.body.location = (0, 0, bob); self.body.rotation_euler = (roll, pitch, 0)
        self.body.keyframe_insert("location", frame=f); self.body.keyframe_insert("rotation_euler", frame=f)
        for w in self.wheels:
            w.rotation_euler = (0, dist / self.WR, 0); w.keyframe_insert("rotation_euler", frame=f)

    def _pose_fn(self, f0, f1, path, ease, yaw_fn=None):
        P = Path(path)
        e = EASES.get(ease, EASES["inout"])

        def at(f):
            u = e(min(max((f - f0) / max(1, f1 - f0), 0.0), 1.0))
            p, hd, d = P.at(u)
            return p, (yaw_fn(f, hd) if yaw_fn else hd), d
        return at

    def drive(self, f0, f1, path, ease="inout", start_dist=0.0):
        """Drive along path points [(x, y), ...] from f0 to f1, heading along the road, wheels turning."""
        at = self._pose_fn(f0, f1, path, ease)
        for f in range(f0, f1 + 1):
            p, hd, d = at(f)
            self._key(f, p, hd, start_dist + d, bob=0.01 * math.sin(f * 1.3))
        self.at = at
        return at

    def skid_in(self, f0, f1, start, stop, yaw0=0.0, yaw1=30.0, smoke=True, marks=True, spray=True, seed=11, ground=0.016):
        """The vehicle opening: races in from `start`, brakes hard and slides sideways to `stop`,
        its tail swinging out (heading yaw0 -> yaw1 degrees), body rolling into the slide and
        rocking back as it halts. Tyre smoke pours off the rear tyres, dark skid marks are laid
        down, and gravel and dust spray out at the stop."""
        P = Path([start, stop])
        e = EASES["brake"]
        y0, y1 = math.radians(yaw0), math.radians(yaw1)
        slide = lambda u: min(1.0, max(0.0, (u - 0.35) / 0.65))
        frames = range(f0, f1 + 1)

        def at(f):
            u = min(max((f - f0) / max(1, f1 - f0), 0.0), 1.0)
            p, hd, d = P.at(e(u))
            s = slide(u)
            yaw = y0 + (y1 - y0) * (1 - (1 - s) ** 2)
            return p, yaw, d
        for f in frames:
            u = (f - f0) / max(1, f1 - f0)
            p, yaw, d = at(f)
            s = slide(u)
            roll = -math.radians(6) * math.sin(math.pi * s) if u < 1 else 0.0
            pitch = math.radians(2.5) * math.exp(-max(0, f - f1 + 6) / 4.0) * (1 if s > 0.7 else 0)
            self._key(f, p, yaw, d * (1 - 0.6 * s), roll=roll, pitch=pitch)
        for k in range(1, 16):                       # rocks back on its springs after the stop
            p, yaw, d = at(f1)
            self._key(f1 + k, p, yaw, d * 0.4, roll=math.radians(2.0) * math.exp(-k / 4) * math.sin(k * 1.4))
        self.at = at
        fs = f0 + int((f1 - f0) * 0.35)
        if smoke:
            for wname, sd in (("rear_near", 1), ("rear_far", 2), ("front_near", 3)):
                loc = self.wheel_point(wname)
                src = (lambda L: (lambda f: self._world_at(at, f, L)))(loc)
                tyre_smoke(src, fs, f1 + 4, heavy=0.8 if "rear" in wname else 0.45, seed=seed + sd)
        if marks:
            for wname in ("rear_near", "rear_far", "front_near", "front_far"):
                loc = self.wheel_point(wname)
                pts = [tuple(self._world_at(at, f, loc))[:2] for f in range(fs, f1 + 1, max(1, (f1 - fs) // 6))]
                if len(pts) >= 2:
                    skid_marks(pts, width=0.18, appear=(fs, f1), z=ground)
        if spray:
            for wname in ("front_near", "rear_near"):
                gravel(lambda f, L=self.wheel_point(wname): self._world_at(at, f, L), f1 - 3, n=30,
                       toward=(math.cos(y1 - math.pi / 2), math.sin(y1 - math.pi / 2), 0), speed=3.2, seed=seed)
                dust(lambda f, L=self.wheel_point(wname): self._world_at(at, f, L), f1 - 6, f1 + 6, every=2, seed=seed, size=1.4)
        return at

    def drive_off(self, f0, f1, start, path_to, smoke=True, seed=21):
        """Pull away hard: wheelspin smoke for a moment, exhaust puffs, dust, accelerating away."""
        at = self.drive(f0, f1, [start] + list(path_to), ease="in")
        if smoke:
            loc = self.wheel_point("rear_near")
            tyre_smoke(lambda f: self._world_at(at, f, loc), f0, f0 + 10, heavy=0.7, seed=seed)
        exhaust(lambda f: self._world_at(at, f, self.wheel_point("exhaust")), f0, f1, seed=seed + 1)
        dust(lambda f: self._world_at(at, f, self.wheel_point("rear_near")), f0 + 6, f1, every=3, seed=seed + 2)
        return at

    @staticmethod
    def _world_at(at, f, local):
        p, yaw, _ = at(f)
        c, s = math.cos(yaw), math.sin(yaw)
        return Vector((p.x + local[0] * c - local[1] * s, p.y + local[0] * s + local[1] * c, local[2]))
