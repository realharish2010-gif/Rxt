"""Set dressing for every Blender style: the production designer's kit.

A place is a set, not a background. These helpers fill it fast with believable, specific things in
three depth layers, through one batched mesh per material (thousands of parts build in seconds and
render as cheaply as a few objects):

  dress.shelves(loc, kind)              a filled shelf unit (jars, tins, books, files, boxes, tools)
  dress.wall(x0, x1, y, kind)           a lived-in wall: frames, notices, switchboards, conduit, a clock,
                                        a calendar, hooks with bags, a wall shelf, pipes
  dress.floor(area, kind, keep)         things on the floor that tell you who lives or works here
  dress.overhead(x0, x1, y, z, kind)    a string across the space: bulbs (glowing), bunting, cables, washing
  dress.backdrop(y, width, kind)        what is seen beyond: layered city blocks with lit windows, or hills
  dress.near(loc, kind)                 a foreground piece for depth (plant, chair back, railing, crate stack)
  dress.flush()                         build it (call once per place, inside `with D.place(...)`)

kind is one of: home, kitchen, shop, office, garage, studio, street. Every helper takes seed and density
so two Reels never get the same arrangement. Colours are muted real-world ones (gold stays special).
Positions are metres; a wall at y faces the camera (towards -y) unless facing=1.
"""
import inspect, math, random, zlib
import bpy, bmesh
from mathutils import Vector, Matrix, Euler
import kit

try:                                     # the style's own batch (with its chamfered edges)
    import real as _style
    Batch = _style.Batch
except ImportError:
    try:
        import noir as _style
        Batch = _style.Batch
    except ImportError:
        _style = None

        class Batch:                     # plain batch (low-poly keeps crisp facets)
            def __init__(self):
                self.parts = {}

            def _bm(self, m):
                return self.parts.setdefault(m.name, (m, bmesh.new()))[1]

            def box(self, loc, size, m, bev=0.0, rz=0.0, rot=None):
                M = Matrix.LocRotScale(Vector(loc), Euler(rot or (0, 0, rz)).to_quaternion(), Vector(size))
                bmesh.ops.create_cube(self._bm(m), size=1, matrix=M)

            def cyl(self, loc, r, d, m, v=12, rot=(0, 0, 0), smooth=False, r2=None):
                M = Matrix.LocRotScale(Vector(loc), Euler(rot).to_quaternion(), Vector((1, 1, 1)))
                bmesh.ops.create_cone(self._bm(m), cap_ends=True, segments=v, radius1=r,
                                      radius2=r if r2 is None else r2, depth=d, matrix=M)

            def ball(self, loc, r, m, sub=1, squash=(1, 1, 1)):
                M = Matrix.LocRotScale(Vector(loc), Euler((0, 0, 0)).to_quaternion(), Vector(squash))
                bmesh.ops.create_icosphere(self._bm(m), subdivisions=sub, radius=r, matrix=M)

            def flush(self, name="detail"):
                out = []
                for m, bm in self.parts.values():
                    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
                    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
                    me.materials.append(m); out.append(o)
                self.parts = {}
                return out

B = Batch()
_R2 = "r2" in inspect.signature(Batch.cyl).parameters      # noir's batch has straight cylinders only


def _ball(loc, r, m, sub=1, squash=(1, 1, 1), b=None):
    b = b or B
    if hasattr(b, "ball"):
        return b.ball(loc, r, m, sub, squash)
    M = Matrix.LocRotScale(Vector(loc), Euler((0, 0, 0)).to_quaternion(), Vector(squash))
    bmesh.ops.create_icosphere(b._bm(m), subdivisions=sub, radius=r, matrix=M)   # noir's batch has no balls


def _cyl(loc, r, d, m, v=12, rot=(0, 0, 0), r2=None, b=None):
    b = b or B
    if r2 is not None and _R2:
        return b.cyl(loc, r, d, m, v, rot=rot, r2=r2)
    return b.cyl(loc, r if r2 is None else (r + r2) / 2, d, m, v, rot=rot)

# muted, believable colours per kind of place (things people actually own and use)
PALETTE = {
    "home":    ["8E2F2F", "2F4F6F", "C9B27A", "5A6B4A", "D9CFC0", "6B4226", "3A3A44", "B5523B", "7A8C99"],
    "kitchen": ["B8BCC0", "9AA0A6", "C9B27A", "8E2F2F", "E5DCC8", "5A6B4A", "2F4F6F", "D17F2E"],
    "shop":    ["C0392B", "2E6DA4", "6FA8A0", "3C8D5A", "E8E2D0", "7A3B8C", "D35400", "5D6D7E"],
    "office":  ["D9D6CE", "4A5560", "2F4F6F", "8A8F96", "E6E1D3", "3B5B45", "1F2328", "A3473A"],
    "garage":  ["4A4F55", "8A3B2E", "2E4A5A", "6B6F63", "B07A2A", "2B2B2E", "7A7F84", "3F4A3A"],
    "studio":  ["C2185B", "1976D2", "AEEA00", "00897B", "6A1B9A", "E64A19", "ECEFF1", "37474F"],
    "street":  ["5E524A", "3E4A52", "7A6A55", "8A3B2E", "2E4A5A", "9AA0A6", "C9B27A", "3F4A3A"],
}


def _m(col, rough=0.6, metal=0.0, bump=0.0):
    return kit.mat(col, rough, metal, bump=bump, scale=30) if bump else kit.mat(col, rough, metal)


def _fab(col):
    """Cloth (bags, washing, bundles): woven bump and sheen. Its name starts with "fabric", so the
    style's batch gives it soft rounded edges instead of a box's crisp ones."""
    if _style is not None and hasattr(_style, "fabric"):
        return _style.fabric(col)
    name = f"fabric_dress_{col}"
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m = kit.mat(col, 0.92, bump=0.25, scale=140).copy(); m.name = name
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Sheen Weight"].default_value = 0.5; b.inputs["Sheen Roughness"].default_value = 0.4
    return m


def _card(col="A9875A"):
    """Cardboard: matt, faint fibre bump."""
    return _m(col, 0.88, bump=0.06)


def _picture(rng, kind):
    """What is inside a frame: a soft painted / photographed look (two colours blended by a noise or
    voronoi pattern), never blank and never text."""
    a, b = _pick(kind, rng), rng.choice(["E8D9B5", "7FA6B8", "3F5A3A", "B5523B", "D9CFC0", "2F4F6F"])
    v = rng.randint(0, 3)
    name = f"pic_{a}_{b}_{v}"
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m = kit.mat(a, 0.5).copy(); m.name = name
    nt = m.node_tree; L = nt.links.new; bs = nt.nodes["Principled BSDF"]
    tc = nt.nodes.new("ShaderNodeTexCoord")
    t = nt.nodes.new("ShaderNodeTexVoronoi" if v == 0 else "ShaderNodeTexNoise")
    t.inputs["Scale"].default_value = (3, 2.5, 5, 9)[v]
    if v:
        t.inputs["Detail"].default_value = 4
    L(tc.outputs["Object"], t.inputs["Vector"])
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color = kit.rgb(a); ramp.color_ramp.elements[1].color = kit.rgb(b)
    ramp.color_ramp.elements[0].position = 0.35; ramp.color_ramp.elements[1].position = 0.65
    L(t.outputs["Distance" if v == 0 else "Fac"], ramp.inputs["Fac"])
    L(ramp.outputs["Color"], bs.inputs["Base Color"])
    return m


def _carton(loc, size, rz, rng, col=None):
    """A cardboard carton with a strip of packing tape over the top."""
    x, y, z = loc; w, d, h = size
    B.box(loc, size, _card(col or rng.choice(["A9875A", "B89668", "9C7A4E"])), rz=rz)
    B.box((x, y, z + h / 2 + 0.002), (w * 1.002, 0.06, 0.004), _m("C8B48A", 0.35), rz=rz)


def _crate(P, z, s, rz, rng):
    """A slatted wooden crate (posts and slats with gaps, not a solid box)."""
    wd = _m(rng.choice(["9C7A4E", "8A6A42", "A88A5E"]), 0.8, bump=0.12)
    w, d, h = 0.6 * s, 0.45 * s, 0.4 * s
    for a in (-1, 1):
        for b in (-1, 1):
            B.box(P(a * (w / 2 - 0.02 * s), b * (d / 2 - 0.02 * s), z + h / 2), (0.04 * s, 0.04 * s, h), wd, rz=rz)
    for k in range(3):
        zz = z + (0.07 + k * 0.13) * s
        for b in (-1, 1):
            B.box(P(0, b * d / 2, zz), (w, 0.015 * s, 0.09 * s), wd, rz=rz)
        for a in (-1, 1):
            B.box(P(a * w / 2, 0, zz), (0.015 * s, d, 0.09 * s), wd, rz=rz)
    B.box(P(0, 0, z + 0.01 * s), (w * 0.95, d * 0.95, 0.02 * s), wd, rz=rz)
    if rng.random() < 0.7:                                  # something in it: produce, bottles, rags
        c = rng.choice(["C0392B", "D17F2E", "3C8D5A", "E3C16F"])
        for k in range(rng.randint(4, 8)):
            _ball(P(rng.uniform(-w / 3, w / 3), rng.uniform(-d / 3, d / 3), z + h * 0.8), 0.06 * s, _m(c, 0.5), 1)
    return h


def _bag(x, y, z, rz, col, rng, s=1.0):
    """A cloth bag / sack slumped on the floor or hanging: soft body, a strap."""
    w, d, h = rng.uniform(0.28, 0.42) * s, rng.uniform(0.16, 0.24) * s, rng.uniform(0.26, 0.36) * s
    f = _fab(rng.choice(["3A3A44", "5A6B4A", "6B4226", "2F4F6F", "8E2F2F", "4A4F55", col]))
    B.box((x, y, z + h / 2), (w, d, h), f, bev=0.06 * s, rz=rz)
    R = Matrix.Rotation(rz, 3, "Z")
    for k in (-1, 1):                                        # two handles lying over the top
        hx = R @ Vector((0, k * d * 0.25, 0))
        B.box((x + hx.x, y + hx.y, z + h + 0.006 * s), (w * 0.55, 0.025 * s, 0.012 * s), f, rz=rz + k * 0.15)


def _seed(seed, *key):
    """The caller's seed, or one derived from the call's arguments that is the same in every process
    (str hashes change per process, and each render chunk is its own process)."""
    return seed if seed is not None else zlib.crc32(repr(key).encode()) & 0xffff


FOOT = 0.4         # farthest reach of any floor prop from its centre (a turned 0.55 m carton plus its 4 cm jitter)


def _pick(kind, rng):
    return rng.choice(PALETTE.get(kind, PALETTE["home"]))


def _frame(loc, rz):
    R = Matrix.Rotation(rz, 3, "Z")
    O = Vector(loc)
    return lambda a, b, c: tuple(O + R @ Vector((a, b, c)))


# ------------------------------------------------------------------ small things (the vocabulary)
def _item(P, x, z, depth, kind, rng, rz, room=0.3):
    """One thing standing on a surface at local (x, depth, z): returns its width."""
    pick = rng.random()
    col = _pick(kind, rng)
    if kind in ("kitchen", "shop") and pick < 0.45:                       # jars, tins, bottles
        r = rng.uniform(0.035, 0.07); h = rng.uniform(0.08, 0.24)
        metal = kind == "kitchen" and rng.random() < 0.5
        _cyl(P(x + r, depth, z + h / 2), r, h, _m("B8BCC0" if metal else col, 0.3 if metal else 0.5, 0.9 if metal else 0.0), 10)
        _cyl(P(x + r, depth, z + h + 0.01), r * 0.9, 0.02, _m(_pick(kind, rng), 0.5), 10)
        return 2 * r + 0.02
    if kind in ("office", "home", "studio") and pick < 0.5:              # a row of books / files
        w = 0
        for k in range(rng.randint(3, 8)):
            t = rng.uniform(0.025, 0.06); h = rng.uniform(0.18, 0.3)
            lean = rng.uniform(-0.12, 0.12) if k == 0 else 0
            B.box(P(x + w + t / 2, depth, z + h / 2), (t, rng.uniform(0.15, 0.22), h), _m(_pick(kind, rng), 0.7), rz=rz, rot=(0, lean, rz))
            w += t + 0.004
        return w + 0.02
    if kind == "garage" and pick < 0.5:                                    # paint tins, oil cans
        r = rng.uniform(0.06, 0.1); h = rng.uniform(0.1, 0.22)
        _cyl(P(x + r, depth, z + h / 2), r, h, _m(col, 0.45, 0.6), 12)
        return 2 * r + 0.02
    # a box / packet / small appliance
    w = rng.uniform(0.1, 0.3); h = rng.uniform(0.08, min(0.3, room)); d = rng.uniform(0.12, 0.25)
    B.box(P(x + w / 2, depth, z + h / 2), (w, d, h), _card() if rng.random() < 0.35 else _m(col, 0.75), rz=rz)
    if rng.random() < 0.5:
        B.box(P(x + w / 2, depth - d / 2 - 0.001, z + h * 0.6), (w * 0.7, 0.004, h * 0.3), _m("E8E2D0", 0.8), rz=rz)   # label
    return w + rng.uniform(0.01, 0.05)


def shelves(loc, kind="home", w=1.2, h=1.9, d=0.36, rz=0.0, levels=None, fill=0.85, seed=None, wood=None):
    """A free-standing shelf unit filled with this place's things (rz turns it; it faces -y)."""
    rng = random.Random(_seed(seed, (loc, kind)))
    P = _frame(loc, rz)
    levels = levels or max(3, round(h / 0.42))
    frame_col = wood or {"garage": "4A4F55", "office": "8A8F96", "shop": "7A5A3A", "kitchen": "B8BCC0"}.get(kind, "6B4226")
    metal = kind in ("garage", "office", "kitchen")
    fm = _m(frame_col, 0.4 if metal else 0.55, 0.8 if metal else 0.0)
    for s in (-1, 1):
        B.box(P(s * w / 2, 0, h / 2), (0.03, d, h), fm, rz=rz)
    B.box(P(0, d / 2 - 0.01, h / 2), (w, 0.015, h), _m("3A3530", 0.8), rz=rz)                    # back panel
    gap = h / levels
    for k in range(levels + 1):
        z = min(k * gap, h - 0.02)
        B.box(P(0, 0, z + 0.01), (w, d, 0.025), fm, rz=rz)
        if k == levels:
            break
        x = -w / 2 + 0.03
        while x < w / 2 - 0.08:
            if rng.random() > fill:
                x += rng.uniform(0.08, 0.2)
                continue
            x += _item(P, x, z + 0.025, rng.uniform(-0.05, 0.05), kind, rng, rz, room=gap - 0.06)
    return P(0, 0, 0)


class _Side:
    """The same batch seen from a side wall: what wall() builds along x at depth y lands along y at x."""
    def __init__(self, b):
        self.b = b

    def box(self, loc, size, m, bev=0.0, rz=0.0, rot=None):
        r = rot or (0, 0, rz)
        self.b.box((loc[1], loc[0], loc[2]), (size[1], size[0], size[2]), m, bev, rot=(r[1], r[0], -r[2]))

    def cyl(self, loc, r, d, m, v=12, rot=(0, 0, 0), smooth=False, r2=None):
        _cyl((loc[1], loc[0], loc[2]), r, d, m, v, rot=(rot[1], rot[0], -rot[2]), r2=r2, b=self.b)

    def ball(self, loc, r, m, sub=1, squash=(1, 1, 1)):
        _ball((loc[1], loc[0], loc[2]), r, m, sub, (squash[1], squash[0], squash[2]), b=self.b)


def wall(x0, x1, y, kind="home", z0=0.3, z1=2.6, facing=-1, density=1.0, seed=None, side=False):
    """Dress a wall plane at depth y between x0 and x1: what people pin, hang and wire onto real walls.
    side=True dresses a side wall instead: the plane x=y, from y=x0 to y=x1 (facing=+1 faces +x)."""
    global B
    if side:
        keep, B = B, _Side(B)
        try:
            return wall(x0, x1, y, kind, z0, z1, facing, density, seed)
        finally:
            B = keep
    rng = random.Random(_seed(seed, (x0, x1, y, kind)))
    off = 0.02 * facing
    W = x1 - x0
    dark = _m("2B2B2E", 0.4, 0.7)
    # conduit / pipe runs along the wall with a switchboard
    zc = rng.uniform(z1 - 0.35, z1 - 0.1)
    B.box(((x0 + x1) / 2, y + off, zc), (W * rng.uniform(0.6, 0.95), 0.03, 0.03), _m("E6E1D3", 0.5))
    for k in range(max(1, int(W / 3))):
        sx = rng.uniform(x0 + 0.3, x1 - 0.3)
        B.box((sx, y + off, 1.25), (0.28, 0.04, 0.18), _m("F2F0EA", 0.4))
        for j in range(3):
            B.box((sx - 0.08 + j * 0.08, y + off * 2.2, 1.25), (0.035, 0.01, 0.06), dark)
        B.box((sx, y + off, (1.34 + zc) / 2), (0.02, 0.025, zc - 1.34), _m("E6E1D3", 0.5))
    n = int(W * 1.6 * density)
    taken = []
    for k in range(n):
        for _ in range(8):
            fw, fh = rng.uniform(0.2, 0.7), rng.uniform(0.18, 0.6)
            cx, cz = rng.uniform(x0 + fw, x1 - fw), rng.uniform(z0 + 0.7, z1 - 0.4)
            if all(abs(cx - a) > (fw + b) / 2 + 0.05 or abs(cz - c) > (fh + d) / 2 + 0.05 for a, c, b, d in taken):
                break
        else:
            continue
        taken.append((cx, cz, fw, fh))
        t = rng.random()
        if kind in ("office", "shop", "garage", "street") and t < 0.5:     # notices, a pinboard, posters (no text)
            B.box((cx, y + off, cz), (fw, 0.02, fh), _m(rng.choice(["C9A27A", "D9CFC0", "E8E2D0"]), 0.9))
            for j in range(rng.randint(2, 6)):
                pw, ph = rng.uniform(0.06, 0.18), rng.uniform(0.08, 0.2)
                B.box((cx + rng.uniform(-fw / 2 + pw / 2, fw / 2 - pw / 2), y + off * 2, cz + rng.uniform(-fh / 2 + ph / 2, fh / 2 - ph / 2)),
                      (pw, 0.004, ph), _m(rng.choice(["F5F1E6", "E8E2D0", "E89A9A", "9ACBE6"]), 0.8))
        elif t < 0.75:                                                       # a framed picture / mirror (blank)
            B.box((cx, y + off, cz), (fw + 0.05, 0.03, fh + 0.05), _m(rng.choice(["2A211B", "8A7F6A", "F4F1EA"]), 0.5))
            if rng.random() < 0.8:                                           # a picture: a painting / family photo
                B.box((cx, y + off * 1.6, cz), (fw * 0.97, 0.01, fh * 0.97), _m("EDE6D6", 0.8))   # the mount
                B.box((cx, y + off * 2.0, cz), (fw * 0.82, 0.01, fh * 0.82), _picture(rng, kind))
            else:                                                            # a mirror
                B.box((cx, y + off * 1.8, cz), (fw, 0.01, fh), _m("B8BCC0", 0.04, 1.0))
        elif t < 0.88:                                                       # a small wall shelf with things
            B.box((cx, y + off * 6, cz), (fw + 0.2, 0.2, 0.025), _m("6B4226", 0.55))
            P = _frame((cx, y + off * 6, cz + 0.013), 0.0)
            x = -fw / 2
            while x < fw / 2:
                x += _item(P, x, 0, 0, kind, rng, 0.0, room=0.25)
        else:                                                                # hooks with a bag / jacket / keys
            for j in range(rng.randint(2, 4)):
                hx = cx - fw / 2 + j * 0.18
                _cyl((hx, y + off * 3, cz + 0.1), 0.012, 0.08, dark, 6, rot=(math.pi / 2, 0, 0))
                if rng.random() < 0.7:
                    B.box((hx, y + off * 5, cz - 0.12), (0.16, 0.06, 0.3), _fab(_pick(kind, rng)), bev=0.03, rot=(0, rng.uniform(-0.1, 0.1), 0))
    if kind in ("home", "office", "kitchen") and rng.random() < 0.8:          # a clock and a calendar (no numbers)
        cx = rng.uniform(x0 + 0.4, x1 - 0.4)
        _cyl((cx, y + off, z1 - 0.15), 0.15, 0.04, _m("F5F1E6", 0.4), 20, rot=(math.pi / 2, 0, 0))
        B.box((cx, y + off * 2.5, z1 - 0.12), (0.012, 0.005, 0.09), dark)
    if kind in ("garage", "street", "kitchen"):                                # exposed pipe down the wall
        px = rng.uniform(x0 + 0.2, x1 - 0.2)
        _cyl((px, y + off * 4, (z1 + 0.05) / 2), 0.04, z1, _m("6F7579", 0.4, 0.8), 10)


def floor(area, kind="home", n=None, keep=(), seed=None):
    """Things on the floor: area=(x0, x1, y0, y1); keep=[(x, y, r)] spots to leave clear (the subject's
    marks and walking path). Bags, boxes, crates, slippers, buckets, a stool, a stack of newspapers..."""
    x0, x1, y0, y1 = area
    rng = random.Random(_seed(seed, (area, kind)))
    n = n if n is not None else int((x1 - x0) * (y1 - y0) * 0.7)
    for k in range(n):
        for _ in range(10):
            x, y = rng.uniform(x0, x1), rng.uniform(y0, y1)
            if all(math.hypot(x - a, y - b) > r + FOOT for a, b, r in keep):
                break
        else:
            continue
        rz = rng.uniform(-0.6, 0.6)
        t = rng.random()
        col = _pick(kind, rng)
        if kind == "garage" and t < 0.3:                                   # a tyre lying flat, a tool box
            _cyl((x, y, 0.1), 0.32, 0.2, _m("1A1A1A", 0.85), 16)
        elif kind in ("shop", "garage", "street") and t < 0.55:            # crates / cartons, stacked
            h = 0
            for j in range(rng.randint(1, 3)):
                s = rng.uniform(0.35, 0.55)
                if rng.random() < 0.6:
                    _carton((x + rng.uniform(-0.04, 0.04), y, h + s * 0.35), (s, s * 0.8, s * 0.7), rz + rng.uniform(-0.15, 0.15), rng)
                    h += s * 0.7
                else:
                    h += _crate(_frame((x, y, 0), rz), h, s / 0.6, rz, rng)
        elif kind in ("home", "kitchen") and t < 0.35:                      # a bucket / a steel pot / slippers
            if rng.random() < 0.5:
                _cyl((x, y, 0.15), 0.17, 0.3, _m(col, 0.5), 14, r2=0.14)
            else:
                for j in (-1, 1):
                    B.box((x + j * 0.06, y, 0.02), (0.1, 0.26, 0.03), _m(col, 0.7), rz=rz)
        elif t < 0.7:                                                       # a bag / a bundle / a basket
            _bag(x, y, 0, rz, col, rng)
        elif t < 0.85 and kind in ("home", "office", "studio"):             # a stool / a small side table
            _cyl((x, y, 0.42), 0.18, 0.04, _m("6B4226", 0.5), 16)
            for j in range(3):
                a = j * 2.1
                _cyl((x + math.cos(a) * 0.12, y + math.sin(a) * 0.12, 0.2), 0.015, 0.4, _m("2B2B2E", 0.4, 0.7), 6)
        else:                                                               # a stack of paper / newspapers
            h = 0
            for j in range(rng.randint(3, 9)):
                B.box((x + rng.uniform(-0.02, 0.02), y, h + 0.006), (0.4, 0.3, 0.012), _m(rng.choice(["E8E2D0", "D9CFC0", "CFC6B0"]), 0.9),
                      rz=rz + rng.uniform(-0.1, 0.1))
                h += 0.012


def overhead(x0, x1, y, z, kind="bulbs", n=None, sag=0.35, y1=None, seed=None):
    """A string across the space at height z, from (x0, y) to (x1, y1 or y): festive bulbs (real glowing
    points: lovely bokeh), bunting, cables, or washing on a line. Adds a layer above the subject."""
    rng = random.Random(_seed(seed, (x0, x1, y, z, kind)))
    y1 = y if y1 is None else y1
    n = n or max(6, int(abs(x1 - x0) * (4 if kind == "bulbs" else 3)))
    a, b = Vector((x0, y, z)), Vector((x1, y1, z))
    pts = [a.lerp(b, k / n) - Vector((0, 0, sag * 4 * (k / n) * (1 - k / n))) for k in range(n + 1)]
    wire = _m("1A1A1A", 0.5)
    for p, q in zip(pts, pts[1:]):
        mid, v = (p + q) / 2, q - p
        _cyl(tuple(mid), 0.006, v.length, wire, 5, rot=Vector((0, 0, 1)).rotation_difference(v).to_euler())
    for p in pts[1:-1]:
        if kind == "bulbs":
            col = rng.choice(["FFD08A", "FFC46B", "FFE3B5"])
            _ball(tuple(p - Vector((0, 0, 0.05))), 0.03, kit.glow(col, rng.uniform(6, 10)), 1)
        elif kind == "bunting":
            c = rng.choice(PALETTE["shop"])
            B.box(tuple(p - Vector((0, 0, 0.1))), (0.16, 0.005, 0.18), _m(c, 0.8), rot=(0, math.pi / 4, 0))
        elif kind == "washing" and rng.random() < 0.75:                     # shirts, towels, a dupatta: small, cloth
            f = _fab(rng.choice(["F2EFE8", "7A8C99", "B5523B", "2F4F6F", "D9CFC0", "5A6B4A", "C9B27A", "8E2F2F"]))
            t = rng.random(); x, yy, z = p
            tilt = (0, rng.uniform(-0.08, 0.08), 0)
            if t < 0.45:                                                  # a shirt: body + sleeves
                B.box((x, yy, z - 0.2), (0.26, 0.012, 0.34), f, rot=tilt)
                for j in (-1, 1):
                    B.box((x + j * 0.16, yy, z - 0.1), (0.1, 0.012, 0.14), f, rot=(0, j * 0.6, 0))
            elif t < 0.8:                                                 # a towel folded over the line
                B.box((x, yy, z - 0.16), (rng.uniform(0.22, 0.32), 0.012, 0.3), f, rot=tilt)
            else:                                                         # a long dupatta / sari length
                B.box((x, yy, z - 0.35), (0.16, 0.01, 0.68), f, rot=tilt)


def backdrop(y, width=60, kind="city", x=0.0, z0=0.0, rows=3, night=True, scale=1.0, seed=None):
    """What lies beyond (seen through windows, past the end of a street or over a rooftop): rows of
    building blocks receding behind y, each with lit and dark windows, darker and bluer with distance;
    kind="hills" gives layered ridges instead. scale<1 makes a miniature skyline flat (a TV studio's
    painted city behind the stage: scale=0.3). Cheap: lit windows are tiny glowing quads."""
    rng = random.Random(_seed(seed, (y, width, kind)))
    for r in range(rows):
        depth = y + (8 + r * 18) * scale
        fade = 1 - r / (rows + 0.5)
        if kind == "hills":
            for k in range(int(width / (6 * scale))):
                cx = x - width / 2 + k * 6 * scale + rng.uniform(-2, 2) * scale
                h = rng.uniform(6, 14) * (1 + r * 0.6) * scale
                _cyl((cx, depth, z0 + h / 2 - scale), rng.uniform(6, 10) * scale, h, _m(["5E7F4A", "6F8C8C", "8FA3B5"][min(r, 2)], 0.9), 6, r2=0.5)
            continue
        cx = x - width / 2
        while cx < x + width / 2:
            w = rng.uniform(5, 12) * scale; h = rng.uniform(10, 34) * (1 + r * 0.5) * scale; d = rng.uniform(6, 10) * scale
            wall_col = ["3A3B42", "2E3038", "252833"][min(r, 2)] if night else ["B9B2A6", "A7AEB5", "9AA6B4"][min(r, 2)]
            B.box((cx + w / 2, depth + d / 2, z0 + h / 2), (w, d, h), _m(wall_col, 0.85, bump=0.2))   # weathered facade
            if night:
                fy = depth - 0.02
                fs = 3 * scale
                for fz in range(2, int(h / fs)):
                    for fx in range(int(w / (2 * scale))):
                        if rng.random() < 0.38 * fade:
                            B.box((cx + (1 + fx * 2) * scale, fy, z0 + fz * fs), (0.9 * scale, 0.02, 1.2 * scale),
                                  kit.glow(rng.choice(["FFD08A", "FFE3B5", "CFE6FF", "FFC46B"]), rng.uniform(1.5, 4) * fade))
            else:
                for fz in range(2, int(h / (3 * scale))):
                    B.box((cx + w / 2, depth - 0.02, z0 + fz * 3 * scale), (w * 0.85, 0.02, 0.9 * scale), _m("3F4A55", 0.2))
            if rng.random() < 0.4:                                             # rooftop tank / mast
                _cyl((cx + w * 0.7, depth + d / 2, z0 + h + 1.2 * scale), scale, 2.4 * scale, _m(wall_col, 0.8), 10)
            cx += w + rng.uniform(0.5, 3) * scale


def near(loc, kind="plant", rz=0.0, s=1.0, seed=None):
    """A foreground piece to put between the lens and the subject for depth (it goes soft in focus):
    plant, chair (a chair back), railing, crates, curtain_edge, lamp."""
    rng = random.Random(_seed(seed, (loc, kind)))
    P = _frame(loc, rz)
    if kind == "plant":
        _cyl(P(0, 0, 0.22 * s), 0.2 * s, 0.44 * s, _m("A0522D", 0.8), 14, r2=0.15 * s)
        lm = _m("3F7F3A", 0.5)
        for k in range(26):
            a = rng.uniform(0, 6.28); r = rng.uniform(0.0, 0.35) * s; h = rng.uniform(0.45, 1.3) * s
            _ball(P(math.cos(a) * r, math.sin(a) * r, h), 0.1 * s, lm, 1, squash=(1.0, 0.35, 0.8))
    elif kind == "chair":
        wm = _m("5A3A22", 0.5)
        B.box(P(0, 0, 0.75 * s), (0.5 * s, 0.05 * s, 0.6 * s), wm, rz=rz)
        for a in (-0.22, 0.22):
            B.box(P(a * s, 0, 0.45 * s), (0.05 * s, 0.05 * s, 0.9 * s), wm, rz=rz)
    elif kind == "railing":
        mm = _m("2B2B2E", 0.4, 0.7)
        B.box(P(0, 0, 1.0 * s), (2.4 * s, 0.05, 0.05), mm, rz=rz)
        for k in range(9):
            B.box(P((-1.2 + k * 0.3) * s, 0, 0.5 * s), (0.025, 0.025, 1.0 * s), mm, rz=rz)
    elif kind == "crates":
        h = 0
        for j in range(2):
            h += _crate(_frame(P(rng.uniform(-0.05, 0.05), 0, 0), rz + rng.uniform(-0.1, 0.1)), h, s, rz + rng.uniform(-0.1, 0.1), rng)
    elif kind == "curtain_edge":
        for k in range(5):
            _cyl(P(k * 0.07, 0, 1.4 * s), 0.05, 2.8 * s, _m("8E2F2F", 0.9), 8)
    elif kind == "lamp":
        _cyl(P(0, 0, 0.02), 0.15, 0.04, _m("2A2A2A", 0.4, 0.6), 14)
        _cyl(P(0, 0, 0.75 * s), 0.012, 1.5 * s, _m("2A2A2A", 0.4, 0.6), 8)
        _cyl(P(0, 0, 1.55 * s), 0.2 * s, 0.28 * s, kit.mat("F2E2C4", 0.9, emit=1.5), 16, r2=0.13 * s)


def flush(name="set_dressing"):
    """Build everything dressed since the last flush (one mesh per material)."""
    return B.flush(name)
