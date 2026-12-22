"""The RXT coin buddy (the mascot from the hand-made Reels), rebuilt for Blender.

A cartoon coin in real materials: 16-sided gold disc, satin and handled, painted face, thin ink limbs, white gloves, ink shoes.
Gold or silver (the rival). Optional red beanie, hex sunglasses, a held coin. Faces toward -Y.
Do not restyle it: only pose, move, place and pick moods.

    b = buddy.Buddy(loc=(-1, 0, 0), metal="gold", hat="beanie", shades=True)
    b.mood("happy", 1); b.mood("shocked", 120); b.mood("grin", 134)
    b.pose(1, 120, bob=1); b.pose(120, 200, cheer=1)
    b.drop_in(1); b.hop(300); b.shades_on(150); b.walk_to(200, 260, (1.5, 0))
    b.finish(S.frame_end)          # always last: bakes moods + blinks
"""
import bpy, math, os, tempfile
import numpy as np
from PIL import Image, ImageDraw
from mathutils import Vector
import kit

MOODS = ["happy", "grin", "smug", "determined", "bored", "shocked", "worried", "sleepy", "sad", "wink"]
BODY_Z = 1.5   # disc centre above the feet (scale 1); total height ~2.5 m

# ---------- painted faces (a port of the web Reels' buddyFace) ----------
def _paint(mood, metal, blink):
    S = 2; W = 512 * S
    yy, xx = np.mgrid[0:W, 0:W] / S
    r = np.clip(np.hypot(xx - 200, yy - 170) / 300, 0, 1)
    if metal == "silver":
        c0, c1, c2 = np.array([255, 255, 255]), np.array([230, 235, 241]), np.array([201, 209, 218])
        rim, lidc = (174, 184, 196, 255), (226, 232, 238, 255)
    else:
        c0, c1, c2 = np.array([255, 224, 122]), np.array([246, 194, 62]), np.array([229, 165, 38])
        rim, lidc = (201, 138, 26, 255), (246, 194, 62, 255)
    t1 = np.clip(r / .6, 0, 1)[..., None]; t2 = np.clip((r - .6) / .4, 0, 1)[..., None]
    col = np.where((r < .6)[..., None], c0 * (1 - t1) + c1 * t1, c1 * (1 - t2) + c2 * t2)
    img = Image.fromarray(np.dstack([col, np.full((W, W), 255)]).astype("uint8"), "RGBA")
    d = ImageDraw.Draw(img); s = lambda v: v * S
    ink, mouth, pink, white = (29, 20, 16, 255), (74, 19, 12, 255), (255, 123, 134, 255), (255, 255, 255, 255)

    def ell(cx, cy, rx, ry, fill=None, outline=None, width=0):
        d.ellipse([s(cx - rx), s(cy - ry), s(cx + rx), s(cy + ry)], fill=fill, outline=outline, width=s(width))

    def dot(x, y, w):
        ell(x, y, w / 2 - .5, w / 2 - .5, fill=ink)

    def arc(cx, cy, rad, a0, a1, width):
        d.arc([s(cx - rad), s(cy - rad), s(cx + rad), s(cy + rad)], math.degrees(a0), math.degrees(a1), fill=ink, width=s(width))
        for a in (a0, a1):
            dot(cx + rad * math.cos(a), cy + rad * math.sin(a), width)

    def line(pts, width):
        d.line([(s(x), s(y)) for x, y in pts], fill=ink, width=s(width), joint="curve")
        for x, y in (pts[0], pts[-1]):
            dot(x, y, width)

    def quad(p0, p1, p2, n=16):
        return [((1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0] + t * t * p2[0],
                 (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1] + t * t * p2[1]) for t in (i / n for i in range(n + 1))]

    ell(256, 256, 236, 236, outline=rim, width=30)
    if mood not in ("bored", "sad"):
        ov = Image.new("RGBA", img.size, (0, 0, 0, 0)); od = ImageDraw.Draw(ov)
        for x in (146, 366):
            od.ellipse([s(x - 34), s(280), s(x + 34), s(320)], fill=(255, 105, 120, 128))
        img.alpha_composite(ov); d = ImageDraw.Draw(img)
    E, ey = (192, 320), 222

    def eye(x, rx, ry, pr=15, lid=0.0):
        ell(x, ey, rx, ry, fill=white, outline=ink, width=5)
        ell(x, ey + 4, pr, pr, fill=ink)
        ell(x - pr * .35, ey - pr * .2, pr * .38, pr * .38, fill=white)
        if lid:
            hgt = (ry * 2 + 8) * lid
            d.rectangle([s(x - rx - 4), s(ey - ry - 4), s(x + rx + 4), s(ey - ry - 4 + hgt)], fill=lidc)
            line([(x - rx, ey - ry + hgt - 4), (x + rx, ey - ry + hgt - 4)], 7)

    def brow(x, tilt, y=ey - 62, ln=34):
        sg = 1 if x < 256 else -1
        line([(x - ln * sg, y - tilt * 12), (x + ln * sg, y + tilt * 12)], 12)

    def closed(x, up):
        if up:
            arc(x, ey + 16, 26, math.pi * 1.15, math.pi * 1.85, 11)
        else:
            arc(x, ey - 10, 26, math.pi * .15, math.pi * .85, 11)

    if blink and mood not in ("sleepy", "wink"):
        for x in E: closed(x, False)
    elif mood == "shocked":
        for x in E: eye(x, 40, 48, 11); brow(x, -1, ey - 78)
    elif mood == "sleepy":
        for x in E: closed(x, False)
    elif mood == "wink":
        eye(E[0], 30, 38); closed(E[1], True); brow(E[0], -.3)
    elif mood == "bored":
        for x in E: eye(x, 30, 32, 14, .5)
    elif mood == "smug":
        for x in E: eye(x, 30, 34, 15, .38); brow(x, .2, ey - 56)
    elif mood == "determined":
        for x in E: eye(x, 28, 32, 16, .25); brow(x, 1.3, ey - 48, 38)
    elif mood == "worried":
        for x in E: eye(x, 32, 40, 14); brow(x, -1.2)
    elif mood == "sad":
        for x in E: eye(x, 28, 34, 15, .3); brow(x, -1.1, ey - 50)
    else:
        for x in E: eye(x, 30, 38); brow(x, -.4 if mood == "grin" else 0, ey - 66, 28)
    my = 330
    if mood in ("grin", "wink"):
        pts = quad((196, my), (256, my + 8), (316, my)) + quad((316, my), (306, my + 78), (256, my + 80)) + \
              quad((256, my + 80), (206, my + 78), (196, my))
        d.polygon([(s(x), s(y)) for x, y in pts], fill=mouth)
        ell(256, my + 56, 30, 16, fill=pink)
    elif mood == "shocked":
        ell(256, my + 30, 26, 34, fill=mouth)
    elif mood == "sleepy":
        ell(256, my + 22, 14, 16, fill=mouth)
    elif mood in ("bored", "determined"):
        line([(222, my + 22), (290, my + 22)], 12)
    elif mood == "smug":
        line(quad((210, my + 22), (270, my + 42), (312, my + 6)), 12)
    elif mood == "worried":
        line(quad((212, my + 30), (234, my + 14), (256, my + 30)) + quad((256, my + 30), (278, my + 46), (300, my + 30))[1:], 12)
    elif mood == "sad":
        arc(256, my + 62, 40, math.pi * 1.2, math.pi * 1.8, 12)
    else:
        arc(256, my - 12, 52, math.pi * .22, math.pi * .78, 12)
    return img.convert("RGB")

_FACE_DIR = os.path.join(tempfile.gettempdir(), "coin_city_faces")

def _face_mat(mood, metal, blink=False):
    key = f"face_{metal}_{mood}{'_blink' if blink else ''}"
    if key in bpy.data.materials:
        return bpy.data.materials[key]
    os.makedirs(_FACE_DIR, exist_ok=True)
    path = os.path.join(_FACE_DIR, key + ".png")
    if not os.path.exists(path):
        _paint(mood, metal, blink).save(path)
    m = bpy.data.materials.new(key); m.use_nodes = True; nt = m.node_tree
    tex = nt.nodes.new("ShaderNodeTexImage"); tex.image = bpy.data.images.load(path)
    b = nt.nodes["Principled BSDF"]; b.inputs["Roughness"].default_value = 0.5; b.inputs["Metallic"].default_value = 0.05
    hs = nt.nodes.new("ShaderNodeHueSaturation"); hs.inputs["Saturation"].default_value = 1.8; hs.inputs["Value"].default_value = 0.85
    nt.links.new(tex.outputs["Color"], hs.inputs["Color"]); nt.links.new(hs.outputs["Color"], b.inputs["Base Color"])
    nt.links.new(hs.outputs["Color"], b.inputs["Emission Color"]); b.inputs["Emission Strength"].default_value = 0.08
    # the painted face is enamel on struck metal: a satin clear coat, hairline scratches that break up
    # the highlight, and the ring and features standing very slightly proud of the disc
    b.inputs["Coat Weight"].default_value = 0.35; b.inputs["Coat Roughness"].default_value = 0.22
    bw = nt.nodes.new("ShaderNodeRGBToBW"); nt.links.new(tex.outputs["Color"], bw.inputs["Color"])
    b1 = nt.nodes.new("ShaderNodeBump"); b1.inputs["Strength"].default_value = 0.35; b1.inputs["Distance"].default_value = 0.012
    b1.invert = True; nt.links.new(bw.outputs["Val"], b1.inputs["Height"])
    _handled(nt, b, 0.42, 0.62, b1)
    kit.no_light_sampling(m)
    return m

def _handled(nt, b, r0, r1, under=None, scale=9.0):
    """A coin that has been through many hands: fine criss-cross scratches and soft smudges in the
    gloss. Adds to a Principled material; under = an earlier Bump node to build on."""
    tc = nt.nodes.new("ShaderNodeTexCoord"); L = nt.links.new
    n = nt.nodes.new("ShaderNodeTexNoise"); n.inputs["Scale"].default_value = 3.5; n.inputs["Detail"].default_value = 5
    L(tc.outputs["Object"], n.inputs["Vector"])
    mr = nt.nodes.new("ShaderNodeMapRange"); mr.inputs["From Min"].default_value = 0.35; mr.inputs["From Max"].default_value = 0.65
    mr.inputs["To Min"].default_value = r0; mr.inputs["To Max"].default_value = r1
    L(n.outputs["Fac"], mr.inputs["Value"]); L(mr.outputs["Result"], b.inputs["Roughness"])
    mp = nt.nodes.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (scale * 9, scale, scale * 1.5); mp.inputs["Rotation"].default_value = (0.3, 0.7, 0.4)
    L(tc.outputs["Object"], mp.inputs["Vector"])
    sc = nt.nodes.new("ShaderNodeTexNoise"); sc.inputs["Scale"].default_value = 3.0; sc.inputs["Detail"].default_value = 2
    L(mp.outputs["Vector"], sc.inputs["Vector"])
    bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.10; bp.inputs["Distance"].default_value = 0.01
    L(sc.outputs["Fac"], bp.inputs["Height"])
    if under:
        L(under.outputs["Normal"], bp.inputs["Normal"])
    L(bp.outputs["Normal"], b.inputs["Normal"])

def _rim_mat(silver):
    """Struck, handled gold (or silver): satin metal with scratches and duller, darker recesses."""
    name = f"buddy_rim_{'silver' if silver else 'gold'}"
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m = bpy.data.materials.new(name); m.use_nodes = True; m["rxt_up"] = 1; nt = m.node_tree; b = nt.nodes["Principled BSDF"]
    c = kit.rgb("B4BECA" if silver else "F0A416")
    b.inputs["Base Color"].default_value = c; b.inputs["Metallic"].default_value = 0.55
    b.inputs["Emission Color"].default_value = c; b.inputs["Emission Strength"].default_value = 0.07
    b.inputs["Coat Weight"].default_value = 0.25; b.inputs["Coat Roughness"].default_value = 0.15
    _handled(nt, b, 0.24, 0.46); kit.no_light_sampling(m)
    return m

def _knit(col):
    """Ribbed knitted wool with a fuzzy edge."""
    name = f"buddy_knit_{col}"
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m = bpy.data.materials.new(name); m.use_nodes = True; m["rxt_up"] = 1; nt = m.node_tree; L = nt.links.new; b = nt.nodes["Principled BSDF"]
    b.inputs["Roughness"].default_value = 0.95; b.inputs["Sheen Weight"].default_value = 0.7; b.inputs["Sheen Roughness"].default_value = 0.35
    b.inputs["Sheen Tint"].default_value = [min(1, v * 1.5 + 0.2) for v in kit.rgb(col)[:3]] + [1]
    tc = nt.nodes.new("ShaderNodeTexCoord"); sp = nt.nodes.new("ShaderNodeSeparateXYZ"); L(tc.outputs["Object"], sp.inputs[0])
    an = nt.nodes.new("ShaderNodeMath"); an.operation = "ARCTAN2"; L(sp.outputs["Y"], an.inputs[0]); L(sp.outputs["X"], an.inputs[1])
    rb = nt.nodes.new("ShaderNodeMath"); rb.operation = "MULTIPLY"; rb.inputs[1].default_value = 46.0; L(an.outputs[0], rb.inputs[0])
    zz = nt.nodes.new("ShaderNodeMath"); zz.operation = "MULTIPLY"; zz.inputs[1].default_value = 130.0; L(sp.outputs["Z"], zz.inputs[0])
    s1 = nt.nodes.new("ShaderNodeMath"); s1.operation = "SINE"; L(rb.outputs[0], s1.inputs[0])
    s2 = nt.nodes.new("ShaderNodeMath"); s2.operation = "SINE"; L(zz.outputs[0], s2.inputs[0])
    ad = nt.nodes.new("ShaderNodeMath"); ad.operation = "MULTIPLY_ADD"; ad.inputs[1].default_value = 0.25; L(s2.outputs[0], ad.inputs[0]); L(s1.outputs[0], ad.inputs[2])
    bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.7; bp.inputs["Distance"].default_value = 0.02
    L(ad.outputs[0], bp.inputs["Height"]); L(bp.outputs["Normal"], b.inputs["Normal"])
    mr = nt.nodes.new("ShaderNodeMapRange"); mr.inputs["From Min"].default_value = -1.4; mr.inputs["From Max"].default_value = 1.0
    mr.inputs["To Min"].default_value = 0.68; mr.inputs["To Max"].default_value = 1.05; L(ad.outputs[0], mr.inputs["Value"])
    v = nt.nodes.new("ShaderNodeVectorMath"); v.operation = "SCALE"; v.inputs[0].default_value = kit.rgb(col)[:3]
    L(mr.outputs["Result"], v.inputs["Scale"]); L(v.outputs["Vector"], b.inputs["Base Color"])
    return m

def _mesh(o, m, smooth=True):
    o.data.materials.append(m)
    for p in o.data.polygons:
        p.use_smooth = smooth
    return o

class Buddy:
    def __init__(self, loc=(0, 0, 0), metal="gold", hat=None, shades=False, coin=False, scale=1.0, rz=0.0, seed=1):
        self.metal, self.seed, self.scale = metal, seed, scale
        silver = metal == "silver"
        self.rim = _rim_mat(silver)
        ink = kit.mat("1D1410", 0.38, coat=0.3); glove = kit.mat("FFFFFF", 0.8, emit=0.18, bump=0.12, scale=90, sample=False)
        self.g = kit.empty(loc, "buddy"); self.g.rotation_euler.z = rz; self.g.scale = (scale,) * 3
        self.root = kit.empty((0, 0, BODY_Z), "buddy_body"); self.root.parent = self.g
        def child(o, parent=None):
            o.parent = parent or self.root; return o
        bpy.ops.mesh.primitive_cylinder_add(vertices=16, radius=1.0, depth=0.34, rotation=(math.pi / 2, 0, 0))
        disc = child(_mesh(bpy.context.object, self.rim, smooth=False))
        bpy.ops.mesh.primitive_torus_add(major_radius=1.0, minor_radius=0.1, major_segments=16, minor_segments=6,
                                         location=(0, -0.12, 0), rotation=(math.pi / 2, 0, 0))
        ring = child(_mesh(bpy.context.object, self.rim, smooth=False))
        for o in (disc, ring):                 # same 16-sided coin; its edges now catch a line of light
            md = o.modifiers.new("edge", "BEVEL"); md.width = 0.014; md.segments = 2; md.limit_method = "ANGLE"
            md.angle_limit = math.radians(15)
        # one face disc per mood (+ a blink face); finish() keys which one shows
        self.faces = {}
        for name in MOODS + ["blink"]:
            bpy.ops.mesh.primitive_circle_add(vertices=16, radius=0.97, fill_type="NGON", location=(0, -0.172, 0),
                                              rotation=(math.pi / 2, 0, 0))
            f = child(bpy.context.object); uv = f.data.uv_layers.new()
            for lp in f.data.loops:
                v = f.data.vertices[lp.vertex_index].co
                uv.data[lp.index].uv = (v.x / 2 + 0.5, v.y / 2 + 0.5)
            f.data.materials.append(_face_mat("happy" if name == "blink" else name, metal, name == "blink"))
            self.faces[name] = f
        self.arms = []
        for sd in (-1, 1):
            p = child(kit.empty((sd * 0.97, 0, -0.1), "arm"))
            child(kit.cyl((0, 0, -0.33), 0.055, 0.56, ink, 10, smooth=True), p)
            child(kit.ball((0, -0.02, -0.64), 0.15, glove, 16), p)
            self.arms.append(p)
        self.legs = []
        for sd in (-1, 1):
            p = child(kit.empty((sd * 0.36, 0, BODY_Z - 0.95), "leg"), self.g)
            child(kit.cyl((0, 0, -0.2), 0.06, 0.46, ink, 10, smooth=True), p)
            child(kit.ball((0, -0.07, -0.44), (0.16, 0.24, 0.1), ink, 16), p)
            self.legs.append(p)
        self.hat = self.shades = None
        if hat == "beanie":
            red = _knit("E0322F")
            h = child(kit.empty((0, 0, 0.66), "beanie")); h.scale = (1, 0.55, 0.85); h.rotation_euler.y = 0.08
            bpy.ops.mesh.primitive_uv_sphere_add(segments=48, ring_count=24, radius=0.78)
            dome = child(_mesh(bpy.context.object, red), h)
            for v in dome.data.vertices:   # flatten the lower half into the cuff line
                v.co.z = max(v.co.z, 0.0)
            child(kit.cyl((0, 0, 0.02), 0.82, 0.26, red, 48, bev=0.05, smooth=True), h)
            child(kit.ball((0, 0, 0.84), 0.2, _knit("F6F2EA")), h)
            self.hat = h
        if shades:
            lens = kit.mat("0E0F14", 0.06, 0.2, coat=1.0)
            sh = child(kit.empty((0, -0.24, 0.26), "shades"))
            for x in (-0.36, 0.36):
                child(kit.cyl((x, 0, 0), 0.3, 0.06, lens, 6, (math.pi / 2, math.pi / 6, 0), bev=0.01), sh)
            child(kit.cube((0, 0, 0.02), (0.22, 0.05, 0.05), lens), sh)
            self.shades = sh
        if coin:
            c = kit.cyl((0.12, -0.12, -0.72), 0.26, 0.06, kit.mat("FFC43D" if not silver else "C9D1DA", 0.45, 0.15), 14,
                        (math.pi / 2, 0, 0))
            child(c, self.arms[1])
        self._moods = [(1, "happy")]
        self._locked = []   # frame spans where the face is chosen outright (no blinks)

    # ---------- faces ----------
    def mood(self, name, frame):
        """From this frame on, show this mood (happy grin smug determined bored shocked worried sleepy sad wink)."""
        assert name in MOODS, name
        self._moods.append((frame, name))

    def finish(self, frames):
        """Bake the face changes and natural blinks (~every 3.3 s). Call once, after all mood() calls."""
        seq = sorted(self._moods, key=lambda m: m[0])   # stable: a later call on the same frame wins
        def mood_at(f):
            cur = "happy"
            for fr, m in seq:
                if fr <= f:
                    cur = m
            return cur
        period, off = 99, (self.seed * 23) % 99
        shown = []
        for f in range(1, frames + 1):
            m = mood_at(f)
            changed = any(fr <= f < fr + 6 for fr, _ in seq if fr > 1)
            if m not in ("sleepy", "wink", "shocked") and not changed and (f + off) % period < 4:
                m = "blink"
            shown.append(m)
        for name, o in self.faces.items():
            prev = None
            for f, m in enumerate(shown, 1):
                vis = m == name and f >= getattr(self, "enter", 1)
                if vis != prev:
                    for p in ("hide_render", "hide_viewport"):
                        setattr(o, p, not vis); o.keyframe_insert(p, frame=f)
                    prev = vis
        # body, limbs, hat and shades: hidden before drop_in's frame; shades also until shades_on's
        enter = getattr(self, "enter", 1)
        faces = set(self.faces.values())

        def show_from(o, start):
            for c in o.children:
                if c in faces:
                    continue
                st = max(start, getattr(self, "shades_at", 1)) if c is self.shades else start
                if st > 1:
                    for p in ("hide_render", "hide_viewport"):
                        setattr(c, p, True); c.keyframe_insert(p, frame=1)
                        setattr(c, p, False); c.keyframe_insert(p, frame=st)
                show_from(c, st)
        show_from(self.g, enter)

    # ---------- motion (all baked to keyframes) ----------
    def _pose_at(self, f, P):
        """Every channel of one pose span at frame f: {(object, path): value}."""
        bob, wave, cheer, walk, point, lean, squash, hold = (P[k] for k in ("bob", "wave", "cheer", "walk", "point", "lean", "squash", "hold"))
        ph = (f - 1) / 30 + self.seed
        wp = self._walk_phase(f, ph) if walk else ph * 9      # walking: the step cycle follows the distance covered
        hop = abs(math.sin(wp)) * .18 * walk if walk else abs(math.sin(ph * 3.6)) * .07 * bob
        sq = squash or (0 if walk else math.sin(ph * 7.2) * .025 * bob)
        rz = math.sin(ph * 1.8) * .05 * bob + lean * .3 + (math.sin(wp) * .06 if walk else 0)
        sw = math.sin(ph * 10) * .45
        a0 = -.2 - cheer * 2.6 + math.sin(ph * 3) * .08 + (math.sin(wp) * .5 * walk if walk else 0) - cheer * math.sin(ph * 12) * .2
        a1 = (.2 + cheer * 2.6 + wave * (2.2 + sw) + point * 1.4 + hold * .9 - math.sin(ph * 3) * .08
              - (math.sin(wp) * .5 * walk if walk else 0) + cheer * math.sin(ph * 12) * .2)
        out = {(self.root, "location"): (0, 0, BODY_Z + hop),
               (self.root, "scale"): (1 + sq * .6, 1 + sq * .6, 1 - sq),
               (self.root, "rotation_euler"): (0, -rz, 0),
               (self.arms[0], "rotation_euler"): (0, -a0, 0),
               (self.arms[1], "rotation_euler"): (point * .5, -a1, 0)}
        for i, l in enumerate(self.legs):
            out[(l, "rotation_euler")] = (math.sin(wp + i * math.pi) * .6 * walk if walk else 0, -math.sin(ph * 7 + i * 3) * .05 * bob, 0)
        return out

    def _walk_phase(self, f, ph):
        """Step phase locked to the ground covered by walk_to (about one step per 0.45 m at scale 1),
        so the feet don't skate. Walking in place (no walk_to) keeps the old rhythm."""
        walks = getattr(self, "_walks", [])
        hit = (next((w for w in walks if w[0] <= f <= w[1]), None)            # an active walk wins
               or next((w for w in walks if w[0] - 9 <= f <= w[1] + 10), None))  # then run-in/run-out (covers the 9-frame pose blend)
        if hit:
            f0, f1, a, b, d0 = hit
            u = kit.ease(min(max((f - f0) / max(1, f1 - f0), 0.0), 1.0))
            dist = d0 + (b - a).length * u / max(self.scale, 1e-3)   # d0: ground already covered, so steps carry on
            return dist / 0.45 * math.pi + self.seed
        return ph * 9

    def pose(self, f0, f1, bob=1.0, wave=0.0, cheer=0.0, walk=0.0, point=0.0, lean=0.0, squash=0.0, hold=0.0, step=2):
        """Procedural body language for frames f0..f1 (same as the web buddy): bob, wave (right arm),
        cheer (both arms up), walk (legs + hop, use with walk_to), point (right arm out), lean (-1..1).
        A new pose eases in from the previous one over ~0.3 s (weight carries over, nothing snaps)."""
        P = dict(bob=bob, wave=wave, cheer=cheer, walk=walk, point=point, lean=lean, squash=squash, hold=hold)
        spans = getattr(self, "_spans", [])
        prev = next((i for i in range(len(spans) - 1, -1, -1) if spans[i][0] < f0 <= spans[i][1] + 1), None)
        self._spans = spans + [(f0, f1, P, prev)]
        me = len(self._spans) - 1
        for f in list(range(f0, f1, step)) + [f1]:
            for (o, path), v in self._eff(f, me).items():
                kit.key(o, path, f, v)

    def _eff(self, f, i, blend=9):
        """The pose span i really shows at frame f: its target, eased in from what the previous span
        really showed (not that span's target), so a short pose never makes the next one snap."""
        f0, f1, P, prev = self._spans[i]
        cur = self._pose_at(f, P)
        if prev is not None and f - f0 < blend:
            w = kit.ease((f - f0) / blend)
            old = self._eff(f, prev, blend)
            cur = {k: tuple(o + (c - o) * w for o, c in zip(old[k], v)) for k, v in cur.items()}
        return cur

    def _squash(self, frame, keys):
        """Squash-and-stretch on top of whatever pose() is doing (delta scale, so the two never fight)."""
        r = self.root
        for df, k in keys:
            r.delta_scale = (1 / k ** 0.5, 1 / k ** 0.5, k); r.keyframe_insert("delta_scale", frame=frame + df)

    def drop_in(self, frame, height=7.0, length=14):
        """Falls in from above and lands with a squash on frame + length (pair with a shockwave/impact)."""
        g = self.g; base = g.location.copy()
        self.enter = frame                     # finish() hides the whole buddy before this
        for i in range(0, length + 1, 2):
            u = i / length
            kit.key(g, "location", frame + i, base + Vector((0, 0, height * (1 - u * u))))
        land = frame + length
        self._squash(land, [(-3, 1.12), (0, 0.55), (3, 1.18), (6, 0.92), (9, 1.04), (12, 1.0)])
        return land

    def hop(self, frame, height=0.9):
        """A jump with weight: crouch before take-off, stretch on the way up, squash on landing and settle."""
        g = self.g; base = g.location.copy()
        for df, dz in [(0, 0), (3, 0), (8, height), (13, 0), (16, height * 0.12), (19, 0)]:
            kit.key(g, "location", frame + df, base + Vector((0, 0, dz)))
        self._squash(frame, [(-1, 1.0), (3, 0.8), (5, 1.15), (8, 1.0), (13, 0.78), (16, 1.06), (20, 1.0)])

    def walk_to(self, f0, f1, xy):
        """Moves the buddy to xy (use pose(..., walk=1) over the same frames for the gait: its steps
        follow the distance, so the feet plant instead of sliding)."""
        g = self.g; a = g.location.copy(); b = Vector((xy[0], xy[1], a.z))
        walks = getattr(self, "_walks", [])
        d0 = (walks[-1][4] + (walks[-1][3] - walks[-1][2]).length / max(self.scale, 1e-3)) if walks else 0.0
        self._walks = walks + [(f0, f1, a.copy(), b.copy(), d0)]
        kit.key(g, "location", f0, a)
        n = max(2, (f1 - f0) // 3)
        for i in range(1, n + 1):
            kit.key(g, "location", round(f0 + (f1 - f0) * i / n), a.lerp(b, kit.ease(i / n)))

    def shades_on(self, frame, length=12):
        """The sunglasses drop onto the face from above, with a little spin."""
        assert self.shades, "build with shades=True"
        s = self.shades
        self.shades_at = frame                 # finish() keys when they appear
        for i in range(0, length + 1, 2):
            p = kit.back(i / length)
            kit.key(s, "location", frame + i, (0, -0.24, 0.26 + (1 - p) * 2.4))
            kit.key(s, "rotation_euler", frame + i, (0, -(1 - p) * 0.6, 0))

    def top(self, dz=1.4):
        """World point just above the head (for tags and props)."""
        return self.g.location + Vector((0, 0, (BODY_Z + dz) * self.scale))
