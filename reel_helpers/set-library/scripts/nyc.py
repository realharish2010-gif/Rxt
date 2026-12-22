"""New York after dark, built at its true size: brick blocks with fire escapes and water tanks, stepped stone
skyscrapers with floodlit crowns, glass offices, post-war slabs. Every window is a real opening with a room behind it.

    nyc.avenue(width=18, y1=460, seed=3)          a whole street: road, kerbs, fronts, shops, fire escapes, lamps, parked cars, traffic
    nyc.towers(spots=[...], n=30, area=...)       the skyline behind a street or below a roof
    nyc.block(x, y, w, d, h, "stone")             one building, standing on z=0, its street side facing -y
    nyc.cab(loc), nyc.manhole(loc), nyc.tank(loc)      a yellow cab, steam from the road, a water tank
Generic New York only: no landmark, no brand, no readable sign. Everything is seeded and static.
"""
import math, random
import bpy
import numpy as np
from mathutils import Vector
import kit
import setlib as L
import photo

Z = np.array((0.0, 0.0, 1.0))
KINDS = ("brick", "stone", "glass", "slab")
BRICK = ("5C3A30", "6B4A3E", "4E3832", "7A6454", "8C8070", "443733", "A39A8A")
STONE = ("A79C88", "B3A78F", "8F8878", "9C8D76")
SLAB = ("B9B3A4", "9E8E7C", "A8A6A0", "7E6A5C")


# ---------------------------------------------------------------- a fast mesh made of flat pieces
class _Quads:
    def __init__(self):
        self.q = {}

    def add(self, m, p, uv=None, lit=None, flood=-1e4):
        """p: (n, 4, 3) corners. uv: (n, 4, 2) place in the picture of rooms. lit: (n, 3) light behind the glass."""
        p = np.asarray(p, np.float32).reshape(-1, 4, 3); n = len(p)
        if n:
            self.q.setdefault(m, []).append((p, np.zeros((n, 4, 2), np.float32) if uv is None else uv.astype(np.float32),
                                             np.zeros((n, 3), np.float32) if lit is None else lit.astype(np.float32), np.full(n, flood, np.float32)))

    def box(self, m, lo, hi, flood=-1e4, bottom=False):
        """Axis-aligned boxes, corners lo and hi: (n, 3) each."""
        a, b = np.broadcast_arrays(np.atleast_2d(np.asarray(lo, np.float32)), np.atleast_2d(np.asarray(hi, np.float32))); a, b = np.minimum(a, b), np.maximum(a, b)
        c = lambda i, j, k: np.stack([(a, b)[i][:, 0], (a, b)[j][:, 1], (a, b)[k][:, 2]], 1)
        for f in ((c(0, 0, 0), c(1, 0, 0), c(1, 0, 1), c(0, 0, 1)), (c(1, 0, 0), c(1, 1, 0), c(1, 1, 1), c(1, 0, 1)), (c(1, 1, 0), c(0, 1, 0), c(0, 1, 1), c(1, 1, 1)),
                  (c(0, 1, 0), c(0, 0, 0), c(0, 0, 1), c(0, 1, 1)), (c(0, 0, 1), c(1, 0, 1), c(1, 1, 1), c(0, 1, 1))) + (((c(0, 1, 0), c(1, 1, 0), c(1, 0, 0), c(0, 0, 0)),) if bottom else ()):
            self.add(m, np.stack(f, 1), flood=flood)

    def bar(self, m, p, q, r=0.02):
        """A thin square bar from p to q."""
        p, q = Vector(p), Vector(q); d = (q - p).normalized(); u = d.cross(Vector((0, 0, 1)) if abs(d.z) < 0.9 else Vector((1, 0, 0))).normalized() * r; v = d.cross(u).normalized() * r
        c = [(p + s * u + t * v, q + s * u + t * v) for s, t in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        self.add(m, [[c[k][0], c[(k + 1) % 4][0], c[(k + 1) % 4][1], c[k][1]] for k in range(4)])

    def flush(self, name, far=True):
        out = []
        ps, uvs, ls, fs, mi, mats = [], [], [], [], [], []
        for m, parts in self.q.items():
            for p, uv, l, f in parts:
                ps.append(p); uvs.append(uv); ls.append(l); fs.append(f); mi.append(np.full(len(p), len(mats), np.int32))
            mats.append(m)
        self.q = {}
        if not ps:
            return None
        p, uv, l, f, mi = (np.concatenate(x) for x in (ps, uvs, ls, fs, mi)); n = len(p)
        me = bpy.data.meshes.new(name); me.vertices.add(n * 4); me.vertices.foreach_set("co", p.ravel()); me.loops.add(n * 4); me.loops.foreach_set("vertex_index", np.arange(n * 4, dtype=np.int32))
        me.polygons.add(n); me.polygons.foreach_set("loop_start", np.arange(n, dtype=np.int32) * 4); me.polygons.foreach_set("material_index", mi)
        me.uv_layers.new(name="UVMap").data.foreach_set("uv", uv.ravel())
        me.attributes.new("lit", "FLOAT_VECTOR", "FACE").data.foreach_set("vector", l.ravel()); me.attributes.new("flood", "FLOAT", "FACE").data.foreach_set("value", f)
        for m in mats:
            me.materials.append(m)
        me.update(calc_edges=True); o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
        if far:
            o["photo_far"] = 1
        return o


# ---------------------------------------------------------------- materials
def _room(sheet):
    """Glass with rooms behind it: the picture of a room (UV), as bright as the face says (lit), and the night mirrored on top."""
    key = f"nyc_room_{sheet}"
    if key in bpy.data.materials:
        return bpy.data.materials[key]
    m = bpy.data.materials.new(key); m.use_nodes = True; m["rxt_up"] = 1; nt = m.node_tree; N, C = nt.nodes, nt.links.new; b = N["Principled BSDF"]
    t = N.new("ShaderNodeTexImage"); t.image = bpy.data.images.load(str(L.HERE / "rooms" / f"{sheet}.webp"), check_existing=True); t.extension = "EXTEND"
    a = N.new("ShaderNodeAttribute"); a.attribute_name = "lit"; x = N.new("ShaderNodeVectorMath"); x.operation = "MULTIPLY"; C(t.outputs["Color"], x.inputs[0]); C(a.outputs["Vector"], x.inputs[1])
    C(x.outputs[0], b.inputs["Emission Color"]); b.inputs["Emission Strength"].default_value = 1.0; b.inputs["Base Color"].default_value = (.012, .014, .016, 1); b.inputs["Roughness"].default_value = .06; b.inputs["Specular IOR Level"].default_value = .7
    g = N.new("ShaderNodeNewGeometry"); z = N.new("ShaderNodeTexNoise"); z.inputs["Scale"].default_value = .7; C(g.outputs["Position"], z.inputs["Vector"]); p = N.new("ShaderNodeBump"); p.inputs["Strength"].default_value = .08; p.inputs["Distance"].default_value = .1; C(z.outputs["Fac"], p.inputs["Height"]); C(p.outputs["Normal"], b.inputs["Normal"])      # old panes are never flat
    kit.no_light_sampling(m)
    return m


def _wall(sid, tint, size=2.4, street=0.3, z=0.0, **kw):
    """A photographed wall that also takes the light of the streets below (thousands of lamps, too many to model: warm,
    fading upwards from z) and of the floodlights on a setback (from the face's own height `flood`)."""
    key = f"nyc_{sid}_{tint}_{street}_{z}"
    if key in bpy.data.materials:
        return bpy.data.materials[key]
    m = L.surface(sid, size, tint=tint, **{"keep": .3, "relief": .8, **kw}).copy(); m.name = key; m["rxt_up"] = 1; nt = m.node_tree; N, C = nt.nodes, nt.links.new; b = N["Principled BSDF"]
    src = next((l.from_socket for l in nt.links if l.to_socket == b.inputs["Base Color"]), None)
    def f(op, *a):
        k = N.new("ShaderNodeMath"); k.operation = op
        for i, x in enumerate(a):
            (C(x, k.inputs[i]) if hasattr(x, "is_linked") else setattr(k.inputs[i], "default_value", x))
        return k.outputs[0]
    g = N.new("ShaderNodeNewGeometry"); sp = N.new("ShaderNodeSeparateXYZ"); C(g.outputs["Position"], sp.inputs[0]); nn = N.new("ShaderNodeSeparateXYZ"); C(g.outputs["Normal"], nn.inputs[0])
    fl = N.new("ShaderNodeAttribute"); fl.attribute_name = "flood"; h = sp.outputs["Z"]; side = f("MAXIMUM", f("SUBTRACT", 1.0, f("MULTIPLY", f("ABSOLUTE", nn.outputs["Z"]), 1.1)), f("MULTIPLY", nn.outputs["Z"], -.8))
    big = N.new("ShaderNodeTexNoise"); big.inputs["Scale"].default_value = .03; C(g.outputs["Position"], big.inputs["Vector"])
    low = f("MULTIPLY", f("EXPONENT", f("DIVIDE", f("SUBTRACT", z, h), 26.0)), f("MULTIPLY", street, f("MULTIPLY", big.outputs["Fac"], 1.7)))
    up = f("SUBTRACT", h, fl.outputs["Fac"]); crown = f("MULTIPLY", f("LESS_THAN", up, 60.0), f("MULTIPLY", .85, f("EXPONENT", f("DIVIDE", up, -7.0))))
    def tinted(c, s):
        v = N.new("ShaderNodeVectorMath"); v.operation = "MULTIPLY"; v.inputs[1].default_value = c
        if src:
            C(src, v.inputs[0])
        else:
            v.inputs[0].default_value = b.inputs["Base Color"].default_value[:3]
        w = N.new("ShaderNodeVectorMath"); w.operation = "SCALE"; C(v.outputs[0], w.inputs[0]); C(f("MULTIPLY", s, side), w.inputs["Scale"]); return w.outputs[0]
    e = N.new("ShaderNodeVectorMath"); C(tinted((1.0, .66, .40), f("ADD", low, .02)), e.inputs[0]); C(tinted((1.0, .83, .62), crown), e.inputs[1]); C(e.outputs[0], b.inputs["Emission Color"])
    s = N.new("ShaderNodeMath"); s.operation = "ADD"; s.inputs[0].default_value = 1.0; s.inputs[1].default_value = 0.0; C(s.outputs[0], b.inputs["Emission Strength"]); kit.no_light_sampling(m)
    return m


WARM, SOFT, COOL = np.array((1.0, .66, .36)), np.array((1.0, .84, .62)), np.array((.86, .95, 1.0))


def _light(rng, on, office=False):
    """How bright and warm each room is: most are dim, a few are bright, nearly none are equal."""
    n = len(on); r = rng.random(n); c = np.where((r < (.25 if office else .6))[:, None], WARM, np.where((r < (.7 if office else .92))[:, None], SOFT, COOL))
    k = np.clip(np.exp(rng.normal(-1.0 if not office else -.75, .75 if not office else .4, n)), .05, 1.9)
    return c * np.where(on, k, np.where(rng.random(n) < .3, .035, .008))[:, None]


# ---------------------------------------------------------------- one face of a building
def _face(q, rng, kind, M, O, U, W, z0, z1, lod, lit, shop=False, flood=-1e4):
    """Windows, piers, sills and glass over a wall W wide from z0 to z1; O its lower left corner, U along it."""
    N_ = np.cross(U, Z); H = z1 - z0
    fh, cw, ww, wh, sill, deep = dict(brick=(3.15, 2.45, 1.12, 1.75, .8, .2), stone=(3.7, 2.05, 1.2, 2.05, .85, .16), glass=(3.95, 1.52, 1.44, 3.0, .12, .05), slab=(2.95, 3.3, 2.05, 1.5, .85, .14))[kind]
    base = 0.0 if not shop else 4.6; ny = int((H - base - (.9 if kind != "glass" else .3)) / fh); nx = max(1, int((W - .5) / cw))
    if ny < 1:
        q.add(M["wall"], np.stack([O + Z * 0, O + U * W, O + U * W + Z * H, O + Z * H])[None], flood=flood); return
    cw = (W - .5) / nx
    P = lambda a, b, o: O + U * np.asarray(a, float)[..., None] + Z * np.asarray(b, float)[..., None] + N_ * np.asarray(o, float)[..., None]
    def rect(m, a0, a1, b0, b1, o, uv=None, l=None):
        a0, a1, b0, b1, o = (x.ravel() for x in np.broadcast_arrays(*(np.asarray(v, float) for v in (a0, a1, b0, b1, o))))
        q.add(m, np.stack([P(a0, b0, o), P(a1, b0, o), P(a1, b1, o), P(a0, b1, o)], 1), uv, l, flood)
    def box(m, a0, a1, b0, b1, o0, o1):
        a0, a1, b0, b1, o0, o1 = (x.ravel() for x in np.broadcast_arrays(*(np.asarray(v, float) for v in (a0, a1, b0, b1, o0, o1))))
        rect(m, a0, a1, b0, b1, o1)
        for s in ([P(a0, b1, o1), P(a1, b1, o1), P(a1, b1, o0), P(a0, b1, o0)], [P(a0, b0, o0), P(a1, b0, o0), P(a1, b0, o1), P(a0, b0, o1)], [P(a0, b0, o0), P(a0, b0, o1), P(a0, b1, o1), P(a0, b1, o0)], [P(a1, b0, o1), P(a1, b0, o0), P(a1, b1, o0), P(a1, b1, o1)]):
            q.add(m, np.stack(s, 1), flood=flood)
    J, I = np.meshgrid(np.arange(ny), np.arange(nx), indexing="ij"); I, J = I.ravel(), J.ravel(); ca, cb = .25 + (I + .5) * cw, base + J * fh + .35 * (kind != "glass")
    if kind == "slab":                                          # some columns are balconies, some narrow bathrooms
        ww_ = np.where((I * 7 + nx) % 5 == 0, .8, ww)
    elif kind == "brick":
        ww_ = np.where((I * 5 + nx) % 7 == 3, .7, ww)
    else:
        ww_ = np.full(len(I), min(ww, cw - .1))
    a0, a1, b0, b1 = ca - ww_ / 2, ca + ww_ / 2, cb + sill, cb + sill + wh; back = -deep if lod < 2 else .01
    # ---- light: flats go on and off one by one, offices by stretches of a floor
    if kind in ("glass", "stone"):
        z = rng.random((ny, nx // 6 + 2)); on = (z[J, I // 6] < lit) & (rng.random(len(I)) < .9) | (rng.random(len(I)) < .04)
    else:
        z = rng.random((ny, nx // 2 + 2)); on = (z[J, I // 2] < lit) & (rng.random(len(I)) < .85)
    l = _light(rng, on, kind == "glass")
    sheet, cols, rows = {"glass": ("wide", 16, 8), "stone": ("tall", 16, 9)}.get(kind, ("rooms", 16, 16))
    if kind == "glass":
        c = (I + rng.integers(0, 8, ny)[J] * 2) % 16; r = rng.integers(0, 8, (ny, nx // 8 + 1))[J, I // 8]
    else:
        k = rng.integers(0, cols * rows, len(I)); c, r = k % cols, k // cols
    e = .05 if kind != "glass" else .03; u0, u1, v0, v1 = (c + e) / cols, (c + 1 - e) / cols, 1 - (r + 1 - e) / rows, 1 - (r + e) / rows
    if kind != "glass":
        fl = rng.random(len(I)) < .5; u0, u1 = np.where(fl, u1, u0), np.where(fl, u0, u1)
    uv = np.stack([np.stack([u0, v0], 1), np.stack([u1, v0], 1), np.stack([u1, v1], 1), np.stack([u0, v1], 1)], 1)
    if kind in ("brick", "slab", "stone"):                      # blinds and curtains: the lower part of the room shows, or none of it
        bl = (rng.random(len(I)) < .45) & (lod < 2); d = rng.choice((.3, .5, .72, .98), len(I)) * wh; col = l * np.array((1.0, .93, .8)) * .55
        rect(M["blind"], a0[bl], a1[bl], (b1 - d)[bl], b1[bl], back + .03, None, col[bl])
    rect(M[sheet], a0, a1, b0, b1, back, uv, l)
    # ---- the wall round them
    if lod == 2:
        rect(M["wall"], 0, W, 0, H, 0)
    else:
        rows_b = base + np.arange(ny) * fh + .35 * (kind != "glass") + sill; m = M["wall"] if kind != "glass" else M["span"]
        rect(m, 0, W, np.concatenate([[0 if not shop else base - .02], rows_b + wh]), np.concatenate([rows_b, [H]]), 0)      # bands between the rows
        ea = np.concatenate([np.zeros((ny, 1)), a1.reshape(ny, nx)], 1); eb = np.concatenate([a0.reshape(ny, nx), np.full((ny, 1), W)], 1); y0 = np.repeat(rows_b[:, None], nx + 1, 1)
        rect(m, ea, eb, y0, y0 + wh, 0)
        for s in ([P(a0, b0, 0 * a0), P(a0, b0, back + 0 * a0), P(a0, b1, back + 0 * a0), P(a0, b1, 0 * a0)], [P(a1, b0, back + 0 * a0), P(a1, b0, 0 * a0), P(a1, b1, 0 * a0), P(a1, b1, back + 0 * a0)],
                  [P(a0, b1, back + 0 * a0), P(a1, b1, back + 0 * a0), P(a1, b1, 0 * a0), P(a0, b1, 0 * a0)], [P(a0, b0, 0 * a0), P(a1, b0, 0 * a0), P(a1, b0, back + 0 * a0), P(a0, b0, back + 0 * a0)]):
            q.add(m, np.stack(s, 1), flood=flood)
    # ---- what makes each kind itself
    if kind == "brick" and lod < 2:
        box(M["trim"], a0 - .1, a1 + .1, b0 - .13, b0, 0, .09); box(M["trim"], a0 - .12, a1 + .12, b1, b1 + .22, 0, .05)
        if lod == 0:                                            # sash windows: a frame and a rail in the middle
            t = .05; zf = back + .05
            for x0, x1, y0, y1 in ((a0, a0 + t, b0, b1), (a1 - t, a1, b0, b1), (a0, a1, b0, b0 + t), (a0, a1, b1 - t, b1), (a0, a1, (b0 + b1) / 2 - .03, (b0 + b1) / 2 + .03)):
                rect(M["frame"], x0, x1, y0, y1, zf)
        for zz in (base + .1, H - fh - .1):
            box(M["trim"], 0, W, zz, zz + .28, 0, .12)
    if kind in ("brick", "slab") and lod < 2:                   # air conditioners sitting in the windows
        ac = rng.random(len(I)) < (.2 if kind == "brick" else .3); mid = ca[ac]
        if kind == "brick":
            box(M["ac"], mid - .33, mid + .33, b0[ac], b0[ac] + .42, back, .32)
        else:
            box(M["ac"], mid - .34, mid + .34, b0[ac] - .62, b0[ac] - .2, 0, .06)
    if kind == "stone":
        pw = cw - ww_[0]; xs = .25 + np.arange(nx + 1) * cw; big = np.arange(nx + 1) % 4 == 0
        box(M["wall"], np.maximum(xs - pw / 2 * np.where(big, 1.25, .8), 0), np.minimum(xs + pw / 2 * np.where(big, 1.25, .8), W), base, H + np.where(big, .9, .3), 0, np.where(big, .55, .32))
        if lod < 2:
            box(M["span"], a0, a1, b1 + .05, b1 + fh - wh - .05, 0, .05)
    if kind == "glass" and lod < 2:
        xs = .25 + np.arange(nx + 1) * cw; box(M["fin"], xs - .035, xs + .035, base, H, 0, .16)
    if kind == "slab" and lod < 2:
        bal = np.unique(I[(I * 7 + nx) % 5 == 2])
        for i in bal:
            x = .25 + (i + .5) * cw; y = base + np.arange(1, ny) * fh + .3
            box(M["trim"], x - cw * .46, x + cw * .46, y, y + .16, 0, 1.35); box(M["glassy"], x - cw * .46, x + cw * .46, y + .16, y + 1.15, 1.28, 1.32)
    if shop:
        _shops(q, rng, M, P, rect, box, W, base, lod)


def _shops(q, rng, M, P, rect, box, W, base, lod):
    """The street floor: stone piers, lit shop windows, shutters, awnings and plain light boxes (never a word on them)."""
    n = max(1, round(W / 5.2)); w = W / n; box(M["trim"], 0, W, base - .55, base, 0, .3)
    for k in range(n):
        x0, x1 = k * w + .3, (k + 1) * w - .3; box(M["trim"], k * w - .02, k * w + .3, 0, base - .5, -.3, .14); box(M["trim"], (k + 1) * w - .3, (k + 1) * w + .02, 0, base - .5, -.3, .14)
        r = rng.random(); g = rng.integers(0, 128); u, v = (g % 16) / 16, 1 - (g // 16 + 1) / 8; box(M["iron"], x0, x1, 0, .5, -.3, -.12)
        if r < .72:                                             # open: a bright room
            c = np.array(((1.0, .82, .55), (1.0, .93, .8), (.85, .95, 1.0), (1.0, .6, .35)))[rng.choice(4, p=(.4, .3, .18, .12))] * rng.uniform(.9, 2.2)
            m = max(1, int((x1 - x0) / 1.6))
            for i in range(m):
                a, b = x0 + (x1 - x0) * i / m, x0 + (x1 - x0) * (i + 1) / m; uu = ((g + i) % 16) / 16
                rect(M["wide"], a + .03, b - .03, .5, base - 1.25, -.2, np.array([[[uu + .004, v + .02], [uu + .058, v + .02], [uu + .058, v + .115], [uu + .004, v + .115]]]), c[None]); box(M["iron"], a - .03, a + .03, .5, base - 1.25, -.2, -.1)
        else:
            rect(M["shut"], x0, x1, 0, base - 1.2, -.15)
        box(M["iron"], x0, x1, base - 1.3, base - .55, -.2, -.05)
        if rng.random() < .55:                                  # a light box or a dark sign board
            c = np.array(((1.0, .25, .45), (.3, .85, 1.0), (1.0, .72, .3), (.95, .95, .9), (.45, 1.0, .6)))[rng.integers(0, 5)] * rng.uniform(.5, 1.2)
            box(M["iron"], x0 + .2, x1 - .2, base - 1.2, base - .62, -.05, .16); rect(M["blind"], x0 + .26, x1 - .26, base - 1.14, base - .68, .165, None, c[None] * (rng.random() < .75))
        if lod == 0 and rng.random() < .5:                      # an awning
            m = M[("awn1", "awn2", "awn3")[rng.integers(0, 3)]]; o = 1.5
            at = lambda a, b, d: P(np.array([a]), np.array([b]), np.array([d]))
            q.add(m, np.stack([at(x0, base - 2.0, o), at(x1, base - 2.0, o), at(x1, base - 1.25, .1), at(x0, base - 1.25, .1)], 1)); rect(m, x0, x1, base - 2.25, base - 2.0, o)


def _lit(name="nyc_blind"):
    """Something thin with light behind or in it: a drawn blind, a plain light box. The face says how bright."""
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m = bpy.data.materials.new(name); m.use_nodes = True; m["rxt_up"] = 1; nt = m.node_tree; N, C = nt.nodes, nt.links.new; b = N["Principled BSDF"]
    a = N.new("ShaderNodeAttribute"); a.attribute_name = "lit"; g = N.new("ShaderNodeNewGeometry"); mp = N.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (9, 9, .4); C(g.outputs["Position"], mp.inputs["Vector"])
    z = N.new("ShaderNodeTexNoise"); z.inputs["Scale"].default_value = 1.0; C(mp.outputs["Vector"], z.inputs["Vector"]); v = N.new("ShaderNodeVectorMath"); v.operation = "SCALE"; C(a.outputs["Vector"], v.inputs[0]); q = N.new("ShaderNodeMath"); q.operation = "MULTIPLY_ADD"; q.inputs[1].default_value = 1.3; q.inputs[2].default_value = .35; C(z.outputs["Fac"], q.inputs[0]); C(q.outputs[0], v.inputs["Scale"])
    C(v.outputs[0], b.inputs["Emission Color"]); b.inputs["Emission Strength"].default_value = 1.0; b.inputs["Base Color"].default_value = (.45, .42, .36, 1); b.inputs["Roughness"].default_value = .8; kit.no_light_sampling(m)
    return m


def _set(kind, rng, z, street):
    """The materials of one building."""
    pick = lambda c: c[int(rng.integers(0, len(c)))]
    wall = {"brick": lambda: _wall(pick(("red_brick_03", "brick_wall_10", "worn_brick_wall", "painted_brick")), pick(BRICK), 1.15, street, z), "stone": lambda: _wall("large_sandstone_blocks", pick(STONE), 5.0, street, z),
            "glass": lambda: _wall("metal_plate", "2A3034", 3.0, street * .5, z, rough=-.2), "slab": lambda: _wall("painted_brick", pick(SLAB), 1.15, street, z)}[kind]()
    p = photo.plain
    return dict(wall=wall, trim=_wall("large_sandstone_blocks", pick(("8F8674", "7A7264", "4A4C48")), 3.0, street, z), span=p("15191B", .25, .5) if kind == "glass" else _wall("metal_plate", "2B2D2C", 2.0, street, z), fin=p("6E7478", .3, .9), frame=p(pick(("1B1C1B", "D0C9B8", "2C3A33")), .5),
                ac=p("A9A79E", .6, .2), iron=p("17191A", .55, .5), glassy=p("20272A", .1, .2), shut=L.surface("painted_metal_shutter", 1.6, tint=pick(("6F7476", "4E5A55", "7A6A58"))), wood=L.surface("weathered_brown_planks", 1.4, tint="6A5442", keep=.5), roof=p("26262A", .9),
                awn1=p("6E1F22", .8), awn2=p("1E3B2C", .8), awn3=p("22283A", .8), blind=_lit(), rooms=_room("rooms"), tall=_room("tall"), wide=_room("wide"))


# ---------------------------------------------------------------- buildings
def _tank(q, M, x, y, z, s=1.0):
    """A wooden water tank on iron legs: a third of the city's old roofs carry one."""
    n = 18; r, h = 1.75 * s, 3.4 * s; b = z + 3.0 * s; a = np.arange(n + 1) / n * 2 * math.pi; ring = lambda rr, zz: np.stack([x + rr * np.cos(a), y + rr * np.sin(a), np.full(n + 1, zz)], 1)
    for (r0, z0), (r1, z1), m in (((r * 1.02, b), (r, b + h), "wood"), ((r * 1.12, b + h - .05), (.12, b + h + 1.35 * s), "roof"), ((r * 1.05, b - .02), (.01, b - .03), "wood")):
        p0, p1 = ring(r0, z0), ring(r1, z1); q.add(M[m], np.stack([p0[:-1], p0[1:], p1[1:], p1[:-1]], 1))
    for k in range(5):                                          # hoops, closer together at the bottom where the water presses
        zz = b + h * (k / 5) ** 1.3 + .1; p0, p1 = ring(r * 1.035, zz), ring(r * 1.035, zz + .06); q.add(M["iron"], np.stack([p0[:-1], p0[1:], p1[1:], p1[:-1]], 1))
    c = [(x + r * .72 * i, y + r * .72 * j) for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    for k in range(4):
        (ax, ay), (bx, by) = c[k], c[(k + 1) % 4]; q.bar(M["iron"], (ax, ay, z), (ax, ay, b), .08 * s); q.bar(M["iron"], (ax, ay, b - .1), (bx, by, b - .1), .09 * s); q.bar(M["iron"], (ax, ay, z + .2), (bx, by, b - .3), .03 * s); q.bar(M["iron"], (bx, by, z + .2), (ax, ay, b - .3), .03 * s)


def _escape(q, M, O, U, z0, floors, fh=3.15, w=4.6):
    """An iron fire escape down a front: slatted landings, railings, a steep stair from each to the next, the drop ladder."""
    N_ = np.cross(U, Z); d = 1.05; m = M["iron"]; at = lambda a, b, o: tuple(O + U * a + Z * b + N_ * o)
    for k in range(floors):
        zz = z0 + k * fh
        for o in np.linspace(.08, d, 9):
            q.bar(m, at(0, zz, o), at(w, zz, o), .018)
        for a in (0, w / 2, w):
            q.bar(m, at(a, zz - .03, 0), at(a, zz - .03, d), .035); q.bar(m, at(a, zz - .75, 0), at(a, zz - .03, d * .85), .022); q.bar(m, at(a, zz, d), at(a, zz + .95, d), .02)
        for h in (.5, .95):
            q.bar(m, at(0, zz + h, d), at(w, zz + h, d), .018)
            for a in (0, w):
                q.bar(m, at(a, zz + h, 0), at(a, zz + h, d), .018)
        for a in np.arange(.14, w, .16):
            q.bar(m, at(a, zz, d), at(a, zz + .95, d), .008)
        if k < floors - 1:
            a0, a1 = (.5, w - 1.0) if k % 2 else (w - .5, 1.0)
            for o in (.3, .82):
                q.bar(m, at(a0, zz, o), at(a1, zz + fh, o), .028)
            for i in range(1, 11):
                t = i / 11; q.bar(m, at(a0 + (a1 - a0) * t, zz + fh * t, .3), at(a0 + (a1 - a0) * t, zz + fh * t, .82), .02)
    for a in (w - 1.1, w - .7):
        q.bar(m, at(a, z0 - 2.4, d - .1), at(a, z0 + .2, d - .1), .018)
    for i in range(8):
        q.bar(m, at(w - 1.1, z0 - 2.3 + i * .3, d - .1), at(w - .7, z0 - 2.3 + i * .3, d - .1), .012)


def _build(q, x, y, w, d, h, kind, rng, z=0.0, lit=.35, eye=(0, 0, 2), shop=False, street=.3, lod=None, escape=True):
    M = _set(kind, rng, z, street); far = math.hypot(x - eye[0], y - eye[1]); lod = (0 if far < 95 else 1 if far < 280 else 2) if lod is None else lod; top = z + h
    if kind == "stone" and h > 60:                              # the zoning law of 1916: the higher, the further back it steps
        cuts = sorted(rng.uniform(.3, .92, int(rng.integers(2, 5)))); tiers, ww, dd, a = [], w, d, 0.0
        for c in (*cuts, 1.0):
            tiers.append((ww, dd, a * h, c * h)); a = c; k = rng.uniform(.72, .88); ww, dd = max(ww * k, 9), max(dd * k, 9)
    elif kind == "glass" and h > 90 and rng.random() < .5:
        c = rng.uniform(.25, .7); tiers = [(w, d, 0, c * h), (w * .78, d * .78, c * h, h)]
    else:
        tiers = [(w, d, 0, h)]
    crown = kind == "stone" and h > 60 and rng.random() < .6
    for i, (ww, dd, a, b) in enumerate(tiers):
        fl = z + a if crown and i >= len(tiers) - 2 and i else -1e4; X0, X1, Y0, Y1 = x - ww / 2, x + ww / 2, y - dd / 2, y + dd / 2
        for O, U, L_ in (((X0, Y0), (1, 0), ww), ((X1, Y1), (-1, 0), ww), ((X0, Y1), (0, -1), dd), ((X1, Y0), (0, 1), dd)):
            O, U = np.array((*O, z + a), float), np.array((*U, 0.0)); n = np.cross(U, Z)
            if (np.array(eye, float) - (O + U * L_ / 2))[:2] @ n[:2] > 0:      # walls that look away are never seen
                _face(q, rng, kind, M, O, U, L_, z + a, z + b, lod, lit, shop=shop and i == 0, flood=fl)
        q.box(M["roof"], (X0, Y0, z + b - .02), (X1, Y1, z + b)); e = .35
        q.box(M["trim"] if kind != "glass" else M["fin"], [(X0, Y0, z + b), (X0, Y1 - e, z + b), (X0, Y0, z + b), (X1 - e, Y0, z + b)], [(X1, Y0 + e, z + b + 1.0), (X1, Y1, z + b + 1.0), (X0 + e, Y1, z + b + 1.0), (X1, Y1, z + b + 1.0)], flood=fl)      # parapet
        if kind == "brick" or (kind == "stone" and i == len(tiers) - 1):      # a heavy cornice on brackets
            o = .75 if kind == "brick" else .4; q.box(M["trim"], (X0 - o, Y0 - o, z + b - .3), (X1 + o, Y1 + o, z + b + .05), bottom=True); q.box(M["trim"], (X0 - o * .5, Y0 - o * .5, z + b - .75), (X1 + o * .5, Y1 + o * .5, z + b - .3), bottom=True)
            if lod == 0:
                for xs in (np.arange(X0 + .3, X1, .8),):
                    q.box(M["trim"], np.stack([xs - .09, 0 * xs + Y0 - o * .9, 0 * xs + z + b - .75], 1), np.stack([xs + .09, 0 * xs + Y0, 0 * xs + z + b - .28], 1), bottom=True)
                for ys in (np.arange(Y0 + .3, Y1, .8),):
                    for sx, xx in ((-1, X0), (1, X1)):
                        q.box(M["trim"], np.stack([0 * ys + xx, ys - .09, 0 * ys + z + b - .75], 1), np.stack([0 * ys + xx + sx * o * .9, ys + .09, 0 * ys + z + b - .28], 1), bottom=True)
    ww, dd = tiers[-1][:2]                                      # the roof: lift houses, fans, pipes, a tank, a mast
    for _ in range(int(rng.integers(2, 5))):
        a, b, c = rng.uniform(1.6, ww * .35), rng.uniform(1.6, dd * .35), rng.uniform(1.4, 4.2); px, py = x + rng.uniform(-.3, .3) * ww, y + rng.uniform(-.3, .3) * dd; q.box(M["wall"] if rng.random() < .5 else M["roof"], (px - a / 2, py - b / 2, top), (px + a / 2, py + b / 2, top + c))
    if lod < 2:
        for _ in range(6):
            px, py, c = x + rng.uniform(-.45, .45) * ww, y + rng.uniform(-.45, .45) * dd, rng.uniform(.6, 2.2); q.bar(M["iron"], (px, py, top), (px, py, top + c), .08)
    if kind in ("brick", "stone") and h < 130 and rng.random() < .7:
        _tank(q, M, x + rng.uniform(-.25, .25) * ww, y + rng.uniform(-.25, .25) * dd, top, rng.uniform(.9, 1.25))
    lamps = []
    if h > 95 and rng.random() < .6:
        c = rng.uniform(8, 26); q.bar(M["iron"], (x, y, top), (x, y, top + c * .5), .35); q.bar(M["iron"], (x, y, top + c * .5), (x, y, top + c), .14); lamps.append((x, y, top + c))
    if escape and kind == "brick" and lod == 0 and h < 32:      # on the walls that face the street
        n = int((h - 5.5) / 3.15)
        for O, U, L_ in (((x - w / 2, y + d / 2), (0, -1), d), ((x + w / 2, y - d / 2), (0, 1), d), ((x - w / 2, y - d / 2), (1, 0), w)):
            O, U = np.array((*O, 0.0), float), np.array((*U, 0.0)); k = np.cross(U, Z)
            if n > 0 and (np.array(eye, float) - O)[:2] @ k[:2] > 0 and L_ > 6 and abs((np.array(eye, float) - O)[:2] @ k[:2]) < 40:
                _escape(q, M, O + U * (L_ / 2 - 2.3), U, z + (4.6 if shop else 0) + .35 + .7, n)
    return lamps


def _beacons(pts):
    if pts:
        g = kit.glow("FF2A1C", 3.0); kit.no_light_sampling(g)
        for p in pts:
            o = kit.ball(p, .0016 * max(40, math.dist(p, (0, 0, 2))), g, 8); o["photo_far"] = 1


def block(x, y, w=14, d=16, h=22, kind="brick", seed=1, z=0.0, lit=.35, shop=True, eye=(0, 0, 2), street=.3, lod=None):
    """One building standing on z, centred on (x, y). kind: brick (flats, 4 to 16 floors), stone (stepped skyscraper), glass (offices),
    slab (post-war flats). eye: where the cameras are; only the walls they can see are built. lit: share of rooms with a light on."""
    q = _Quads(); _beacons(_build(q, x, y, w, d, h, kind, np.random.default_rng(seed), z, lit, eye, shop, street, lod)); return q.flush("nyc_block")


def towers(spots=(), area=(-320, 320, 90, 760), n=70, h=(35, 210), clear=(), seed=1, z=0.0, lit=.33, streets=0, kinds=(3, 4, 4, 2), eye=(0, 0, 2), street=.3, grid=(28, 26)):
    """The skyline. spots: [(x, y, width, depth, height, kind), ...] placed by hand, the ones that make the picture: 18 to 40 m wide
    and 90 to 280 m tall, 120 to 500 m away (nearer or smaller ones look like toys). Then n more on a street grid over area=(x0, x1, y0, y1),
    mostly low blocks with a few tall ones. clear: boxes (x0, x1, y0, y1) kept open (the street, the stage). From a roof: z=-40 sinks
    the streets below you, and streets=6000 fills them with lamps and traffic. kinds: how common brick, stone, glass and slab are."""
    rng = np.random.default_rng(seed); q = _Quads(); red = []; used = [(x - w / 2, x + w / 2, y - d / 2, y + d / 2) for x, y, w, d, *_ in spots] + list(clear)
    for i, (x, y, w, d, hh, *k) in enumerate(spots):
        red += _build(q, x, y, w, d, hh, k[0] if k else "stone", rng, z, lit, eye, False, street)
    cells = [(cx, cy) for cx in np.arange(area[0], area[1], grid[0] + 4) for cy in np.arange(area[2], area[3], grid[1] + 3)]; rng.shuffle(cells); p = np.array(kinds, float) / sum(kinds)
    for cx, cy in cells:
        if n <= 0:
            break
        w, d = rng.uniform(.62, 1.0) * grid[0], rng.uniform(.62, 1.0) * grid[1]; bb = (cx - w / 2, cx + w / 2, cy - d / 2, cy + d / 2)
        if any(bb[0] < u[1] + 1 and bb[1] > u[0] - 1 and bb[2] < u[3] + 1 and bb[3] > u[2] - 1 for u in used):
            continue
        used.append(bb); hh = h[0] + (h[1] - h[0]) * rng.random() ** 1.9; kind = KINDS[rng.choice(4, p=p)]; hh = min(hh, rng.uniform(24, 60)) if kind == "brick" else min(hh, rng.uniform(45, 110)) if kind == "slab" else max(hh, 45)
        red += _build(q, cx, cy, w, d, hh, kind, rng, z, lit, eye, False, street); n -= 1
    o = q.flush("nyc_towers"); _beacons(red)
    if streets:
        photo.street_lights(area, streets, z, seed)
    return o


# ---------------------------------------------------------------- a street
def tank(loc, s=1.0, seed=1):
    """A wooden water tank standing on a roof at loc."""
    q = _Quads(); _tank(q, _set("brick", np.random.default_rng(seed), 0.0, .2), *loc, s); return q.flush("nyc_tank", far=False)


def avenue(width=18.0, y0=-60.0, y1=460.0, walk=4.2, seed=1, lit=.4, floors=(4, 7), tall=(40, 190), wet=.9, cross=(27.0,), lamps=4, cars=9, traffic=60, eye=(0, 0, 1.2), street=.2, stage=None, signs=3):
    """A New York street running away from the camera along +y, x = 0 its middle: wet asphalt with worn paint, stone kerbs,
    pavements, brick fronts with shops, awnings, cornices and fire escapes on both sides, street lights, parked cars, a crossing with
    traffic lights, traffic far down, and towers rising behind and further on until the haze takes them.
      width: wall to wall (18 a side street, 27 an avenue); walk: each pavement. floors: of the near fronts. tall: heights further down.
      cross: where side streets cut through (y of each). lamps: street lights that really shine; the rest only glow. cars: parked ones.
      stage: (x0, x1, y0, y1) kept clear of cars. signs: neon signs hung out over the pavement on the near fronts.
    Stand the buddy near a kerb, with the camera on the other side of it from the near wall, so one front is close and the street opens."""
    rng = np.random.default_rng(seed); W = width; R_ = W / 2 - walk; q = _Quads(); red = []; used = []
    kit.plane((0, (y0 + y1) / 2, 0), (W + 120, y1 - y0), L.surface("asphalt_02", 3.4, tint="4A4B4D", keep=.4, wet=wet, relief=1.2))
    B = L._Boxes(); flag = L.surface("concrete_pavement", 2.6, tint="8A867E", keep=.45, dirt=0.0, wet=wet * .55); kerb = L.surface("large_sandstone_blocks", 1.6, tint="77756F", keep=.3, wet=wet * .4)
    gaps = [(c - 5.5, c + 5.5) for c in cross]; runs, a = [], y0
    for g0, g1 in gaps:
        runs.append((a, g0)); a = g1
    runs.append((a, y1))
    for a, b in runs:
        for sx in (-1, 1):
            B.box((sx * (W / 2 - walk / 2 + .1), (a + b) / 2, .07), (walk - .2, b - a, .15), flag); B.box((sx * (R_ + .1), (a + b) / 2, .075), (.2, b - a, .16), kerb)
            y = a
            while y < b - 5:                                    # the fronts, wall to wall
                far = y > 75; w = float(rng.uniform(7.5, 12.5) if not far else rng.uniform(16, 30)); w = min(w, b - y) if b - y - w > 5 else b - y; d = 16.0 if not far else 26.0
                n = int(rng.integers(floors[0], floors[1] + 1)); h = 4.6 + n * 3.15 + 1.1; kind = "brick"
                if y > 45 and rng.random() < min(.75, y / 170):
                    kind = KINDS[int(rng.choice((1, 1, 2, 3)))]; h = float(rng.uniform(tall[0], tall[0] + (tall[1] - tall[0]) * min(1, y / 220)))
                red += _build(q, sx * (W / 2 + d / 2), y + w / 2, d, w, h, kind, rng, 0.0, lit, eye, y < 160, street, lod=0 if y < 60 else 1 if y < 200 else 2); y += w
    red += _build(q, 0, y0 - 14, W + 44, 26, 74, "stone", rng, 0.0, lit, eye, True, street, lod=1)      # behind the camera a building closes the street
    B.flush("nyc_street"); q.flush("nyc_fronts", far=False)
    for c in cross:                                             # the crossing: bars, and lights on their poles
        for off in (-6.6, 6.6):
            for k in range(int(2 * R_ / .95)):
                x = -R_ + .55 + k * .95; photo.road_paint([(x, c + off - 1.3), (x, c + off + 1.3)], w=.42, wear=.6, seed=seed + k)
        for sx, off, col in ((1, -5.0, "FF2A1C"), (-1, 5.0, "35E08A")):
            _signal((sx * (R_ + .5), c + off, 0), -sx, col)
    for y in np.arange(y0 + 6, min(150, y1), 6.0):               # lane line, dashed and rubbed away
        if all(not g0 - 3 < y < g1 + 3 for g0, g1 in gaps):
            photo.road_paint([(0, y), (0, y + 2.6)], w=.11, wear=.7, seed=int(y))
    n = 0
    for k, y in enumerate((*np.arange(7.0, min(y1, 260), 15.0), *np.arange(-23.0, y0, -15.0))):   # street lights, left and right by turns
        sx = -1 if k % 2 else 1; x = sx * (R_ + .45)
        if n < lamps:
            photo.post(x, float(y), 6.6, reach=1.9, side=-sx, watts=170 + 60 * n, angle=125, col="FFDDB8"); n += 1
        else:
            q.bar(photo.plain("3A3D3C", .5, .6), (x, y, 0), (x, y, 6.4), .07); g = kit.glow("FFDDB8", 9.0); kit.no_light_sampling(g); o = kit.ball((x - sx * 1.9, y, 6.5), .13 + y * .0006, g, 8); o["photo_far"] = 1; o.visible_diffuse = False
    cols = ("23262B", "5B1D1E", "B9BCBE", "1E3040", "6D7072", "0F1012", "39463C"); ys = {-1: 6.0, 1: 9.5}
    for k in range(cars):                                       # parked along the kerbs
        sx = -1 if k % 2 else 1; y = ys[sx]
        while any(g0 - 8 < y < g1 + 8 for g0, g1 in gaps):
            y += 4
        if stage and stage[0] < sx * (R_ - 1.05) + 1 and stage[1] > sx * (R_ - 1.05) - 1 and y < stage[3] + 2.6:
            y = stage[3] + 2.6
        kind = ("sedan", "hatch", "sedan", "van")[int(rng.integers(0, 4))]
        if y < 17:                                              # near the lens only a scanned car will do: one under its cover
            L.prop("covered_car", (sx * (R_ - 1.05), y, 0), rz=math.pi if sx < 0 else 0); ys[sx] = y + 6.2; continue
        L.car((sx * (R_ - 1.05), y, 0), rz=0 if sx < 0 else math.pi, col=cols[int(rng.integers(0, 7))], kind=kind, seed=k); ys[sx] = y + rng.uniform(5.4, 7.5)
    hung = 0
    for k, y in enumerate(np.arange(9.0, min(y1, 60), 5.5)):    # neon hung out over the pavement
        if hung < signs and all(not g0 - 1 < y < g1 + 1 for g0, g1 in gaps):
            sx = 1 if k % 2 else -1; a, b_ = (("FF2E7E", "28D8FF"), ("28D8FF", "FF2E7E"), ("FFB03A", "FF2E7E"))[hung % 3]
            photo.sign(("cup", "arrow", "star", "bowl")[hung % 4], (sx * (W / 2 - .62), float(y), 4.1 + .5 * (hung % 2)), size=(.95, 1.25), col=a, col2=b_, watts=16); q.bar(photo.plain("2A2C2C", .5, .6), (sx * W / 2, y, 4.9 + .5 * (hung % 2)), (sx * (W / 2 - 1.1), y, 4.9 + .5 * (hung % 2)), .03); hung += 1
    if traffic:                                                 # head and tail lamps further down, mirrored in the wet road
        for sx, col, pw in ((-1, "FFF0DA", 16.0), (1, "FF2A1A", 7.0)):
            g = kit.glow(col, pw); kit.no_light_sampling(g); p = []
            for y in np.sort(48 + (min(y1, 400) - 48) * rng.random(traffic // 2) ** 1.5):
                x = sx * R_ * rng.uniform(.22, .5); s = .085 + y * .0005
                p += [[(x + e - s, y, .72 - s), (x + e + s, y, .72 - s), (x + e + s, y, .72 + s), (x + e - s, y, .72 + s)] for e in (-.68, .68)]
            q.add(g, p)
    o = q.flush("nyc_lamps"); o.visible_diffuse = False
    _beacons(red); w = bpy.context.scene.world
    if w and w.get("photo_meter") is not None:                  # the self-check's light meter: lit shop windows near the lens make a street read brighter than a bare lane
        w["photo_meter"] = float(w["photo_meter"]) + .75
    return dict(kerb=R_, wall=W / 2)


def _signal(loc, side, col):
    """A traffic light on its pole, arm over the road towards side; one lamp is on."""
    q = _Quads(); x, y, z = loc; m, h = photo.plain("3B403C", .5, .5), photo.plain("2B2F22", .5, .1); q.bar(m, (x, y, z), (x, y, z + 5.4), .08); q.bar(m, (x, y, z + 5.2), (x + side * 2.6, y, z + 5.5), .045)
    for cx, cz in ((x + side * 2.5, z + 4.85), (x + side * .28, z + 3.1)):
        q.box(h, (cx - .17, y - .14, cz - .5), (cx + .17, y + .14, cz + .5), bottom=True)
        for i, c in enumerate(("FF2A1C", "FFB020", "35E08A")):
            on = c == col; g = kit.glow(c, 14.0) if on else photo.plain("1A1A18", .2)
            if on:
                kit.no_light_sampling(g)
            a = np.arange(13) / 12 * 2 * math.pi; ring = np.stack([cx + .105 * np.cos(a), np.full(13, y - .15), cz + .3 - i * .3 + .105 * np.sin(a)], 1); mid = np.array((cx, y - .15, cz + .3 - i * .3)); q.add(g, np.stack([np.broadcast_to(mid, (12, 3)), ring[:-1], ring[1:], ring[1:]], 1))
    o = q.flush("nyc_signal", far=False); l = bpy.data.lights.new("photo_neon", "POINT"); l.energy = 5; l.color = kit.rgb(col)[:3]; l.shadow_soft_size = .1; p = bpy.data.objects.new("photo_neon", l); p.location = (x + side * 2.5, y - .4, z + 4.9); bpy.context.scene.collection.objects.link(p)
    return o


def cab(loc, rz=0.0, lights="on", seed=1):
    """A yellow cab, its roof light on: no badge, no lettering. Points along -y at rz=0 like setlib.car."""
    root = L.car(loc, rz=rz, col="E39A0C", kind="sedan", lights=lights, seed=seed); q = _Quads(); q.box(photo.plain("1A1A1A", .4), (-.36, -.12, 1.43), (.36, .16, 1.47)); g = kit.glow("FFE9B8", 7.0); kit.no_light_sampling(g); q.box(g, (-.32, -.08, 1.47), (.32, .12, 1.62))
    o = q.flush("nyc_cab", far=False); o.parent = root; return root


def manhole(loc, h=3.4, r=.45, seed=1):
    """An iron cover in the road with the city's steam rising out of it."""
    x, y, z = loc; q = _Quads(); a = np.arange(25) / 24 * 2 * math.pi; m = photo.plain("202022", .45, .8); ring = lambda rr, zz: np.stack([x + rr * np.cos(a), y + rr * np.sin(a), np.full(25, zz)], 1); mid = np.broadcast_to(np.array((x, y, z + .012)), (24, 3)); p = ring(.38, z + .012)
    q.add(m, np.stack([mid, p[:-1], p[1:], p[1:]], 1)); q.flush("nyc_manhole", far=False); photo.steam(loc, h, r, seed=seed)
