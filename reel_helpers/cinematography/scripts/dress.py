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
import setlib as L                    # scanned objects and photographed surfaces

try:                                     # the style's own batch (with its chamfered edges)
    import real as _style
    Batch = _style.Batch
except ImportError:
    try:
        import noir as _style
        Batch = _style.Batch
    except ImportError:
        _style = None

        class Batch:                     # plain batch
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
    """A real cardboard carton, scuffed and taped."""
    o = L.prop("cardboard_box_01", (loc[0], loc[1], loc[2] - size[2] / 2), rz + rng.choice((0, math.pi)))
    w, d, h = L.size("cardboard_box_01")
    o.scale = (size[0] / w, size[1] / d, size[2] / h)


def _crate(P, z, s, rz, rng):
    """A real wooden or plastic crate, about 0.6 m wide at s=1; returns its height."""
    mid = rng.choice(["wooden_crate_01", "wooden_crate_02", "plastic_crate_02"]); k = 0.6 * s / L.size(mid)[0]
    L.prop(mid, P(0, 0, z), rz, k)
    return L.size(mid)[2] * k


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
    """One real thing standing on a surface at local (x, depth, z): returns its width."""
    if kind in ("office", "home", "studio") and rng.random() < 0.35:      # a row of books / files
        w = 0
        for k in range(rng.randint(4, 9)):
            t = rng.uniform(0.02, 0.05); h = min(rng.uniform(0.18, 0.28), room)
            cloth = L.surface("rough_linen", 0.35, tint=_pick(kind, rng), relief=0.6, coords="object")
            B.box(P(x + w + t / 2, depth, z + h / 2), (t, rng.uniform(0.15, 0.2), h), cloth, rot=(0, rng.uniform(-0.1, 0.1) if k == 0 else 0, rz))
            w += t + 0.003
        return w + 0.03
    mid = rng.choice(L.SHELF_FILL.get(kind, L.SHELF_FILL["shop"]))
    w0, d0, h0 = L.size(mid); k = min(1.15, room * rng.uniform(0.7, 0.95) / h0, 0.32 / d0, 0.5 / w0)
    L.prop(mid, P(x + w0 * k / 2, depth, z), rz + rng.uniform(-0.2, 0.2), k)
    return w0 * k + rng.uniform(0.01, 0.05)


def shelves(loc, kind="home", w=1.2, h=1.9, d=0.36, rz=0.0, levels=None, fill=0.85, seed=None, wood=None):
    """A free-standing shelf unit filled with this place's things (rz turns it; it faces -y)."""
    rng = random.Random(_seed(seed, (loc, kind)))
    P = _frame(loc, rz)
    levels = levels or max(3, round(h / 0.42))
    frame_col = wood or {"garage": "4A4F55", "office": "8A8F96", "shop": "7A5A3A", "kitchen": "B8BCC0"}.get(kind, "6B4226")
    metal = kind in ("garage", "office", "kitchen")
    fm = L.surface("green_metal_rust", 1.1, tint=frame_col, keep=0.3) if metal else L.surface("wood_table_worn", 1.2, tint=frame_col, keep=0.5)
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
    side_ = isinstance(B, _Side)                                              # where a real object hangs on this wall, and how it is turned
    rz = (math.pi / 2 * facing) if side_ else (0.0 if facing < 0 else math.pi)

    def at(x, out, z):
        return (y + facing * out, x, z) if side_ else (x, y + facing * out, z)
    taken = []

    def spot(fw, fh, lo=z0 + 0.7, hi=z1 - 0.35):
        for _ in range(12):
            if x1 - x0 < fw + 0.1:
                return None
            cx, cz = rng.uniform(x0 + fw / 2, x1 - fw / 2), rng.uniform(lo, max(lo, hi))
            if all(abs(cx - a) > (fw + b) / 2 + 0.05 or abs(cz - c) > (fh + d) / 2 + 0.05 for a, c, b, d in taken):
                taken.append((cx, cz, fw, fh)); return cx, cz
        return None

    def hang(mid, s=1.0, **kw):
        w0, d0, h0 = L.size(mid)
        q = spot(w0 * s, h0 * s, **kw)
        if q:
            L.prop(mid, at(q[0], d0 * s / 2 + 0.004, q[1] - h0 * s / 2), rz, s)
        return q
    if kind in ("home", "office", "kitchen", "shop") and rng.random() < 0.85:
        hang("wall_clock" if rng.random() < 0.75 else "vintage_telephone_wall_clock", lo=z1 - 0.5, hi=z1 - 0.3)
    if kind == "garage" or kind == "street":
        hang(rng.choice(["power_box_01", "utility_box_02", "security_camera_01"]), lo=1.5, hi=2.0)
        hang("industrial_wall_lamp", 1.2, lo=z1 - 0.4, hi=z1)
        if rng.random() < 0.5:
            hang("garden_hose_wall_mounted_01", lo=1.0, hi=1.3)
    for k in range(max(1, int(W * 1.3 * density))):
        t = rng.random()
        if kind in ("office", "shop", "garage", "street") and t < 0.4:     # a pinboard thick with notes and photos (no text)
            fw, fh = rng.uniform(0.5, 0.95), rng.uniform(0.4, 0.65); q = spot(fw, fh)
            if not q:
                continue
            cx, cz = q
            B.box((cx, y + off, cz), (fw + 0.05, 0.03, fh + 0.05), L.surface("dark_wood", 0.8))
            B.box((cx, y + off * 1.8, cz), (fw, 0.01, fh), L.surface("rough_linen", 0.5, tint="B98A5A", relief=1.4))
            for j in range(rng.randint(6, 13)):
                pw, ph = rng.uniform(0.07, 0.16), rng.uniform(0.09, 0.19)
                B.box((cx + rng.uniform(-fw / 2 + pw / 2, fw / 2 - pw / 2), y + off * (2.2 + j * 0.05), cz + rng.uniform(-fh / 2 + ph / 2, fh / 2 - ph / 2)),
                      (pw, 0.003, ph), _picture(rng, kind) if rng.random() < 0.3 else _m(rng.choice(["F5F1E6", "E8E2D0", "E8D9A0", "9ACBE6"]), 0.85), rot=(0, rng.uniform(-0.12, 0.12), 0))
        elif t < 0.75:                                                       # real framed pictures, a mirror
            mid = rng.choice(["hanging_picture_frame_01", "hanging_picture_frame_02", "hanging_picture_frame_03", "fancy_picture_frame_01", "fancy_picture_frame_02"]
                             + (["ornate_mirror_01"] if kind == "home" else []))
            hang(mid, min(1.3, rng.uniform(0.35, 0.75) / L.size(mid)[2]))
        elif t < 0.9:                                                       # a wall shelf with things on it
            fw = rng.uniform(0.5, 1.0); q = spot(fw, 0.4)
            if q:
                wood_ = L.surface("wood_table_worn", 1.2)
                B.box((q[0], y + facing * 0.12, q[1] - 0.2), (fw, 0.22, 0.03), wood_)
                PP = lambda a, b, c: at(q[0] + (a if rz == 0 or (side_ and facing > 0) else -a), 0.12 - b, q[1] - 0.185 + c)
                x = -fw / 2 + 0.03
                while x < fw / 2 - 0.12:
                    mid = rng.choice(L.SHELF_FILL.get(kind, L.SHELF_FILL["shop"])); w0, d0, h0 = L.size(mid)
                    k_ = min(1.0, 0.3 / h0, 0.2 / d0, 0.4 / w0)
                    if x + w0 * k_ < fw / 2:
                        L.prop(mid, PP(x + w0 * k_ / 2, 0, 0), rz + rng.uniform(-0.2, 0.2), k_)
                    x += w0 * k_ + rng.uniform(0.02, 0.06)
        else:                                                                # hooks with bags and jackets
            q = spot(0.6, 0.5, lo=1.4, hi=1.7)
            if q:
                B.box((q[0], y + off, q[1] + 0.12), (0.6, 0.03, 0.07), L.surface("dark_wood", 0.8))
                for j in range(3):
                    _cyl((q[0] - 0.2 + j * 0.2, y + off * 3, q[1] + 0.1), 0.01, 0.08, dark, 6, rot=(math.pi / 2, 0, 0))
                    if rng.random() < 0.75:
                        B.box((q[0] - 0.2 + j * 0.2, y + off * 5, q[1] - 0.12), (0.17, 0.07, 0.38), _fab(_pick(kind, rng)), bev=0.03, rot=(0, rng.uniform(-0.1, 0.1), 0))
    if kind in ("garage", "street", "kitchen"):                                # exposed pipe down the wall
        px = rng.uniform(x0 + 0.2, x1 - 0.2)
        _cyl((px, y + off * 4, (z1 + 0.05) / 2), 0.04, z1, L.surface("green_metal_rust", 0.8, tint="6F7579", keep=0.4), 10)


FLOOR = {                                                                      # what stands about on this kind of floor
    "home": ["wicker_basket_01", "wooden_stool_01", "potted_plant_01", "vintage_suitcase", "Ottoman_01", "brass_pot_01", "wooden_bucket_01",
             "book_encyclopedia_set_01", "potted_plant_02", "side_table_01", "ceramic_vase_01", "football"],
    "kitchen": ["small_lpg_tank", "wooden_bucket_01", "plastic_bottle_gallon", "wicker_basket_02", "brass_pot_01", "plastic_container",
                "metal_stool_01", "pot_enamel_01", "plastic_crate_02", "jug_01"],
    "office": ["metal_trash_can", "cardboard_box_01", "binder_notebook", "cardboard_box_01", "potted_plant_02", "SchoolChair_01", "book_encyclopedia_set_01"],
    "shop": ["cardboard_box_01", "wooden_crate_01", "plastic_crate_02", "wicker_basket_02", "oil_tin", "hand_truck", "wicker_basket_01", "metal_stool_01"],
    "garage": ["old_tyre", "metal_jerrycan", "metal_toolbox", "oil_tin", "Barrel_01", "wooden_crate_01", "metal_tool_chest", "wooden_bucket_01"],
    "studio": ["flood_lights", "boombox", "cardboard_box_01", "bar_chair_round_01", "vintage_suitcase", "Television_01", "metal_toolbox"],
    "street": ["wooden_crate_01", "wooden_crate_02", "plastic_crate_02", "trashbag", "Barrel_01", "cardboard_box_01", "metal_trash_can",
               "plastic_monobloc_chair_01", "old_tyre", "planter_pot_clay", "wooden_bucket_01"],
}


def floor(area, kind="home", n=None, keep=(), seed=None):
    """Things on the floor: area=(x0, x1, y0, y1); keep=[(x, y, r)] spots to leave clear (the subject's
    marks and walking path). Bags, boxes, crates, slippers, buckets, a stool, a stack of newspapers..."""
    x0, x1, y0, y1 = area
    rng = random.Random(_seed(seed, (area, kind)))
    n = n if n is not None else int((x1 - x0) * (y1 - y0) * 0.5)
    done = list(keep)
    for k in range(n):
        mid = rng.choice(FLOOR.get(kind, FLOOR["home"])); w, d, h = L.size(mid)
        s = min(1.0, 0.95 / max(w, d), 1.3 / h); r = max(w, d) * s * 0.55
        for _ in range(16):
            x, y = rng.uniform(x0, x1), rng.uniform(y0, y1)
            if all(math.hypot(x - a, y - b) > r + c for a, b, c in done):
                break
        else:
            continue
        done.append((x, y, r)); rz = rng.uniform(-0.7, 0.7)
        L.prop(mid, (x, y, 0), rz, s)
        if mid in ("cardboard_box_01", "wooden_crate_01", "wooden_crate_02", "plastic_crate_02"):    # stacked
            for j in range(rng.randint(0, 2)):
                s2 = s * rng.uniform(0.85, 1.0)
                L.prop(mid, (x + rng.uniform(-0.03, 0.03), y + rng.uniform(-0.03, 0.03), h * s * (j + 1)), rz + rng.uniform(-0.25, 0.25), s2)
        elif kind in ("home", "office") and rng.random() < 0.3:                 # a bag left beside it
            _bag(x + r * 0.9, y - r * 0.4, 0, rz, _pick(kind, rng), rng)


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
        L.prop(rng.choice(["pachira_aquatica_01", "potted_plant_02", "potted_plant_01"]), P(0, 0, 0), rz + rng.uniform(0, 6), h=1.25 * s)
    elif kind == "chair":
        L.prop(rng.choice(["painted_wooden_chair_01", "dining_chair_02"]), P(0, 0, 0), rz, h=1.0 * s)
    elif kind == "railing":
        mm = L.surface("green_metal_rust", 0.9, tint="3A3A3E", keep=0.5)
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
