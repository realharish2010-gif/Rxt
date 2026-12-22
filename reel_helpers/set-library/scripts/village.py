"""An old village or small-town street that stands up to a close look, for the photo-real styles.

    import village as V
    V.cobbles((-2.7, 2.9, -1.6, 8), hollows=((.3, .4, 1.0, .06),), water=-.014)     paving in true relief, rain in the hollows
    h = V.house((-2.7, 0, 0), math.pi / 2, 6.6, 4.4, wood="8C2226")                 a plastered front: shutters, doors, tiled eave
    V.awning(h, 2.3, 6.2)                                                           striped cloth the sun shines through
    V.stall((2.75, 6.3, 0), -math.pi / 2, 3.0)                                      the same cloth on four poles, over a cart or a table
    V.bunting((-2.6, 1.6, 3.6), (4.2, 3.4, 3.5), 30)                                paper flags on a string

Give one place one colour plus cream: the wood of the shutters, the cloth and the flags in the same red, blue or green.
Close the view with a house across the end, a bend (photo.bend) or trees (photo.horizon), as everywhere.
"""
import math, random
import bpy, bmesh
import numpy as np
from mathutils import Vector, Matrix, Euler, noise
from PIL import Image
import kit, photo
import setlib as L


def cobbles(area, sid="cobblestone_floor_08", size=2.4, relief=0.03, step=0.0125, hollows=(), water=None, tint=(1, 1, 1), seed=1, flat=-0.03):
    """Paving as real geometry over area=(x0, x1, y0, y1): every stone has its height, so a low sun rakes across it.
    hollows: (x, y, radius, depth) worn dips; water: height of the rain left standing in them (None = dry).
    Use it where the lens comes near; further out lay a plain L.surface of the same stone and size at z = flat, and the relief runs out into it."""
    x0, x1, y0, y1 = area; d = L.HERE / "surfaces" / sid; h = np.asarray(Image.open(d / "hgt.jpg").convert("L"), np.float32) / 255; n = h.shape[0]
    nx, ny = int((x1 - x0) / step) + 1, int((y1 - y0) / step) + 1; X, Y = np.meshgrid(np.linspace(x0, x1, nx), np.linspace(y0, y1, ny))
    u, v = (X / size) % 1 * n - .5, (1 - (Y / size) % 1) * n - .5; i, j = np.floor(u).astype(int), np.floor(v).astype(int); fu, fv = u - i, v - j; g = lambda a, b: h[a % n, b % n]
    Z = (g(j, i) * (1 - fu) + g(j, i + 1) * fu) * (1 - fv) + (g(j + 1, i) * (1 - fu) + g(j + 1, i + 1) * fu) * fv
    Z = (np.clip(Z, 0.05, 0.9) - 0.68) * relief; slow = np.array([noise.noise((x * .7 + seed, y * .7, 3.0)) for y in np.linspace(y0, y1, 40) for x in np.linspace(x0, x1, 40)], np.float32).reshape(40, 40)
    Z = Z + np.asarray(Image.fromarray(slow, "F").resize((nx, ny), Image.BICUBIC)) * 0.012
    for hx, hy, hr, hd in hollows:
        q = np.hypot((X - hx) * (1 + .25 * np.sin(Y * 5 + hx)), (Y - hy) * 1.25) / hr; Z = Z - hd * np.clip(1 - q, 0, 1) ** .7 * (q < 1)
    e = np.clip(np.minimum.reduce([X - x0, x1 - X, Y - y0, y1 - Y]) / .8, 0, 1); e = e * e * (3 - 2 * e); Z = Z * e + (flat + .0004) * (1 - e)
    me = bpy.data.meshes.new("cobbles"); me.vertices.add(nx * ny); me.vertices.foreach_set("co", np.stack([X, Y, Z], -1).astype(np.float32).ravel())
    k = np.arange(nx * ny).reshape(ny, nx); F = np.stack([k[:-1, :-1], k[:-1, 1:], k[1:, 1:], k[1:, :-1]], -1).reshape(-1, 4)
    me.loops.add(F.size); me.loops.foreach_set("vertex_index", F.ravel().astype(np.int32)); me.polygons.add(len(F)); me.polygons.foreach_set("loop_start", np.arange(0, F.size, 4, dtype=np.int32)); me.polygons.foreach_set("loop_total", np.full(len(F), 4, np.int32)); me.update(calc_edges=True); me.shade_smooth()
    m = bpy.data.materials.new("sl_cobbles"); m.use_nodes = True; m["rxt_up"] = 1; nt = m.node_tree; N, C = nt.nodes, nt.links.new; b = N["Principled BSDF"]
    geo = N.new("ShaderNodeNewGeometry"); mp = N.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (1 / size,) * 3; C(geo.outputs["Position"], mp.inputs["Vector"])
    def tex(kind, data):
        t = N.new("ShaderNodeTexImage"); t.image = bpy.data.images.load(str(d / f"{kind}.jpg"), check_existing=True); t.interpolation = "Cubic"
        if data: t.image.colorspace_settings.name = "Non-Color"
        C(mp.outputs[0], t.inputs["Vector"]); return t.outputs["Color"]
    big = N.new("ShaderNodeTexNoise"); big.inputs["Scale"].default_value = .9; big.inputs["Detail"].default_value = 5; C(geo.outputs["Position"], big.inputs["Vector"])
    sp = N.new("ShaderNodeSeparateXYZ"); C(geo.outputs["Position"], sp.inputs[0])
    lv = water if water is not None else -9.0
    damp = N.new("ShaderNodeMapRange"); damp.inputs["From Min"].default_value = lv + .002; damp.inputs["From Max"].default_value = lv + .016; damp.inputs["To Min"].default_value = 1; damp.inputs["To Max"].default_value = 0; C(sp.outputs["Z"], damp.inputs["Value"])
    var = N.new("ShaderNodeMapRange"); var.inputs["From Min"].default_value = .3; var.inputs["From Max"].default_value = .7; var.inputs["To Min"].default_value = .62; var.inputs["To Max"].default_value = 1.12; C(big.outputs["Fac"], var.inputs["Value"])
    dk = N.new("ShaderNodeMath"); dk.operation = "MULTIPLY_ADD"; dk.inputs[1].default_value = -.34; dk.inputs[2].default_value = 1; C(damp.outputs[0], dk.inputs[0]); mu = N.new("ShaderNodeMath"); mu.operation = "MULTIPLY"; C(var.outputs[0], mu.inputs[0]); C(dk.outputs[0], mu.inputs[1])
    tn = N.new("ShaderNodeVectorMath"); tn.operation = "MULTIPLY"; tn.inputs[1].default_value = tint; C(tex("col", False), tn.inputs[0]); sc = N.new("ShaderNodeVectorMath"); sc.operation = "SCALE"; C(tn.outputs[0], sc.inputs[0]); C(mu.outputs[0], sc.inputs["Scale"]); C(sc.outputs[0], b.inputs["Base Color"])
    rm = N.new("ShaderNodeMix"); rm.data_type = "FLOAT"; rm.inputs["B"].default_value = .16; C(damp.outputs[0], rm.inputs["Factor"]); C(tex("rough", True), rm.inputs["A"]); C(rm.outputs["Result"], b.inputs["Roughness"])
    bp = N.new("ShaderNodeBump"); bp.inputs["Distance"].default_value = .006; bp.inputs["Strength"].default_value = .5; C(tex("hgt", True), bp.inputs["Height"]); C(bp.outputs[0], b.inputs["Normal"])
    o = photo._obj("cobbles", me, m)
    if water is not None:
        w = bpy.data.materials.new("sl_pane_water"); w.use_nodes = True; w["rxt_up"] = w["ph_ripe"] = 1; nt = w.node_tree; N, C = nt.nodes, nt.links.new; N.remove(N["Principled BSDF"])
        t, gl, fr, mx = N.new("ShaderNodeBsdfTransparent"), N.new("ShaderNodeBsdfGlossy"), N.new("ShaderNodeFresnel"), N.new("ShaderNodeMixShader"); t.inputs["Color"].default_value = (.42, .38, .31, 1); gl.inputs["Roughness"].default_value = .012; fr.inputs["IOR"].default_value = 1.75
        z = N.new("ShaderNodeTexNoise"); z.inputs["Scale"].default_value = 5; bp = N.new("ShaderNodeBump"); bp.inputs["Distance"].default_value = .0012; bp.inputs["Strength"].default_value = .25; g2 = N.new("ShaderNodeNewGeometry"); C(g2.outputs["Position"], z.inputs["Vector"]); C(z.outputs["Fac"], bp.inputs["Height"]); C(bp.outputs[0], gl.inputs["Normal"]); C(bp.outputs[0], fr.inputs["Normal"])
        C(fr.outputs[0], mx.inputs[0]); C(t.outputs[0], mx.inputs[1]); C(gl.outputs[0], mx.inputs[2]); C(mx.outputs[0], N["Material Output"].inputs["Surface"])
        for hx, hy, hr, hd in hollows:
            q = kit.plane((hx, hy, water), (hr * 2.1, hr * 2.1), w); q.visible_shadow = False
    return o


class Wall:
    """A house front as a batch of boxes in its own frame: a along the wall, d out of the wall, z up."""
    def __init__(self, origin, rz):
        self.O, self.R = Vector(origin), Matrix.Rotation(rz, 3, "Z"); self.rz = rz; self.B = L._Boxes()

    def at(self, a, d, z):
        return self.O + self.R @ Vector((a, -d, z))

    def box(self, a, d, z, sa, sd, sz, m, tilt=0.0, roll=0.0):
        q = Matrix.LocRotScale(self.at(a, d, z), (self.R @ Euler((tilt, roll, 0)).to_matrix()).to_quaternion(), Vector((sa, sd, sz))); bmesh.ops.create_cube(self.B._bm(m), size=1, matrix=q)

    def done(self, name="house", bev=0.006):
        before = set(bpy.data.objects); self.B.flush(name)
        for o in set(bpy.data.objects) - before:
            md = o.modifiers.new("edge", "BEVEL"); md.width = bev; md.segments = 2; md.limit_method = "ANGLE"; md.harden_normals = False


def house(origin, rz, length, height=4.6, wall=("damaged_plaster", 3.0, "E9DCC0", .55), wood="8C2226", door=(2.2,), windows=((.9, 1.55), (3.9, 1.55)), upper=(.9, 2.4, 3.9), plinth=True, seed=1, depth=5.0, eave=True):
    """An old plastered house front, `length` metres along its foot from origin, facing -y at rz=0. windows / upper: (a, sill centre z)
    or a for the upper floor. wood: colour of its shutters and doors. depth: how far back the house goes, with its side walls, gables and roof."""
    rng = random.Random(seed); W = Wall(origin, rz); T = .34; wm = L.surface(wall[0], wall[1], tint=wall[2], keep=wall[3], dirt=.45)
    pw = L.surface("wood_peeling_paint_weathered", .9, tint=wood, keep=.25); fr = L.surface("wood_peeling_paint_weathered", .8, tint="D8CDB2", keep=.3); st = L.surface("large_sandstone_blocks", 1.9, tint="A79B84", keep=.5); lead = photo.plain("3B3D3C", .5, .5); iron = photo.plain("231F1C", .5, .7)
    holes = [(a, 1.02, 0, 2.12, "door") for a in door] + [(a, .92, z - .62, z + .62, "win") for a, z in windows] + [(a, .86, height - 1.62, height - .52, "win") for a in upper]
    cuts = sorted({0, length} | {q for a, w, *_ in holes for q in (a - w / 2, a + w / 2)})
    for a0, a1 in zip(cuts, cuts[1:]):                          # the wall, column by column, with its openings left out
        z = 0.0
        for a, w, z0, z1, _ in sorted((h for h in holes if h[0] - h[1] / 2 < (a0 + a1) / 2 < h[0] + h[1] / 2), key=lambda h: h[2]):
            if z0 > z: W.box((a0 + a1) / 2, -T / 2, (z + z0) / 2, a1 - a0, T, z0 - z, wm)
            z = z1
        W.box((a0 + a1) / 2, -T / 2, (z + height) / 2, a1 - a0, T, height - z, wm)
    if depth:                                                   # the rest of the house: ends, gables, two slopes of old tiles
        for a in (T / 2, length - T / 2):
            W.box(a, -T - depth / 2, height / 2, T, depth, height, wm)
        me = bpy.data.meshes.new("gables"); rise = depth * .2; P = [W.at(a, d, z) for a in (0, length) for d, z in ((0, height), (-depth, height), (-depth / 2, height + rise))]; me.from_pydata([tuple(p) for p in P], [], [(0, 2, 1), (3, 4, 5)]); photo._obj("gables", me, wm)
        rt = L.surface("clay_roof_tiles_02", 1.3, tint="A8553A", keep=.4); me = bpy.data.meshes.new("roof"); P = [W.at(a, d, z + .12) for a in (-.2, length + .2) for d, z in ((.05, height - .02), (-depth / 2, height + rise), (-depth, height - .02))]; me.from_pydata([tuple(p) for p in P], [], [(0, 3, 4, 1), (1, 4, 5, 2)]); photo._obj("roof", me, rt)
    for z0, z1, n, k in ((height * .45, height - .05, int(length * 1.6), .5), (.05, 1.0, int(length * 1.1), .4)):      # rain and dirt run down it
        o = photo.stains(0.1, length - .1, -.004, z0, z1, n=n, seed=seed * 7 + n, strength=k); o.matrix_world = Matrix.Translation(W.O) @ Matrix.Rotation(rz, 4, "Z")
    if plinth:
        edges = sorted(q for a in door for q in (a - .62, a + .62)); lo = 0
        for q in edges + [length]:
            if edges.index(q) % 2 == 0 if q in edges else True:
                W.box((lo + q) / 2, .025, .27, q - lo, .05, .54, st)
            lo = q
    for a, w, z0, z1, kind in holes:
        zc, h = (z0 + z1) / 2, z1 - z0
        if kind == "door":
            W.box(a, -.16, zc, w, .05, h, pw)
            for k in range(6): W.box(a - w / 2 + (k + .5) * w / 6, -.13, zc, w / 6 - .008, .03, h - .02, pw)
            for z in (.35, 1.05, 1.8): W.box(a, -.105, z, w - .06, .026, .11, pw)
            for q in (-1, 1): W.box(a + q * (w / 2 + .07), .03, zc + .04, .16, .1, h + .08, st)
            W.box(a, .04, h + .12, w + .42, .13, .24, st); W.box(a, .14, .05, w + .3, .36, .11, st); W.box(a + .34, -.06, 1.05, .035, .06, .16, iron)
            continue
        W.box(a, -.24, zc, w, .01, h, L._glass("dark"))
        for q in (-1, 1): W.box(a + q * (w / 2 - .03), -.2, zc, .06, .07, h, fr); W.box(a, -.2, zc + q * (h / 2 - .03), w, .07, .06, fr)
        W.box(a, -.2, zc, .045, .06, h, fr); W.box(a, -.2, zc + h * .16, w, .05, .03, fr); W.box(a, .05, z0 - .04, w + .2, .2, .075, st)
        for q in (-1, 1):                                       # louvred shutters, folded back against the wall
            sw = w / 2; ac = a + q * (w / 2 + sw / 2 + .02 + rng.uniform(0, .02)); dd = .05 + rng.uniform(0, .02)
            for e in (-1, 1): W.box(ac + e * (sw / 2 - .03), dd, zc, .06, .04, h, pw); W.box(ac, dd, zc + e * (h / 2 - .035), sw - .1, .038, .07, pw)
            W.box(ac, dd, zc, sw - .1, .038, .06, pw); n = int(h / .052)
            for k in range(n):
                z = z0 + .08 + (k + .5) * (h - .16) / n
                if abs(z - zc) > .05: W.box(ac, dd, z, sw - .11, .034, .009, pw, tilt=.75 + rng.gauss(0, .05))
    if eave:
        W.box(length / 2, -T / 2, height + .12, length, T, .24, wm)  # rafters, boards and a row of curved clay tiles
        rf = L.surface("weathered_brown_planks", 1.2, tint="6A4A33", keep=.5); W.box(length / 2, .24, height + .1, length + .3, .62, .03, rf, tilt=.32)
        for k in range(int(length / .55) + 1): W.box(.1 + k * .55, .26, height + .02, .08, .58, .1, rf, tilt=.32)
        clay = [L.surface("clay_roof_tiles_02", 1.3, tint=t, keep=.4) for t in ("A8553A", "B9674A", "94503A")]; n = int((length + .3) / .19); V = {0: bmesh.new(), 1: bmesh.new(), 2: bmesh.new()}
        for k in range(n):
            for r in range(3):
                bm = V[rng.randrange(3)]; vs = []
                for j in range(9):
                    t = math.pi * j / 8
                    for e, rr in ((.0, .098), (.42, .082)):
                        for th in (0, .014):
                            vs.append(bm.verts.new(W.at(-.1 + k * .19 + math.cos(t) * (rr - th) + rng.gauss(0, .001), .6 - r * .34 - e * .95 + rng.gauss(0, .004), height - .02 + r * .115 + e * .33 + math.sin(t) * (rr - th) * .8)))
                for j in range(8):
                    p, q = vs[j * 4:j * 4 + 4], vs[j * 4 + 4:j * 4 + 8]
                    for f in ((p[0], q[0], q[2], p[2]), (p[1], p[3], q[3], q[1]), (p[0], p[1], q[1], q[0])):
                        bm.faces.new(f)
        for i, bm in V.items():
            bmesh.ops.recalc_face_normals(bm, faces=bm.faces); me = bpy.data.meshes.new("tiles"); bm.to_mesh(me); bm.free(); photo._obj("tiles", me, clay[i])
    W.done()
    return W


def _cloth(name, a, b, stripe):
    """Striped cotton that lets the sun through."""
    m = bpy.data.materials.new(name); m.use_nodes = True; m["rxt_up"] = m["ph_ripe"] = 1; nt = m.node_tree; N, C = nt.nodes, nt.links.new; p = N["Principled BSDF"]
    uv = N.new("ShaderNodeUVMap"); sp = N.new("ShaderNodeSeparateXYZ"); C(uv.outputs[0], sp.inputs[0]); mo = N.new("ShaderNodeMath"); mo.operation = "FRACT"; di = N.new("ShaderNodeMath"); di.operation = "DIVIDE"; di.inputs[1].default_value = stripe * 2; C(sp.outputs["X"], di.inputs[0]); C(di.outputs[0], mo.inputs[0]); gt = N.new("ShaderNodeMath"); gt.operation = "GREATER_THAN"; gt.inputs[1].default_value = .5; C(mo.outputs[0], gt.inputs[0])
    mx = N.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.inputs["A"].default_value = kit.rgb(a); mx.inputs["B"].default_value = kit.rgb(b); C(gt.outputs[0], mx.inputs["Factor"])
    z = N.new("ShaderNodeTexNoise"); z.inputs["Scale"].default_value = 3; z.inputs["Detail"].default_value = 6; g = N.new("ShaderNodeNewGeometry"); C(g.outputs["Position"], z.inputs["Vector"]); r = N.new("ShaderNodeMapRange"); r.inputs["From Min"].default_value = .3; r.inputs["From Max"].default_value = .7; r.inputs["To Min"].default_value = .68; r.inputs["To Max"].default_value = 1.05; C(z.outputs["Fac"], r.inputs["Value"])
    s = N.new("ShaderNodeVectorMath"); s.operation = "SCALE"; C(mx.outputs["Result"], s.inputs[0]); C(r.outputs[0], s.inputs["Scale"]); C(s.outputs[0], p.inputs["Base Color"]); p.inputs["Roughness"].default_value = .85; p.inputs["Specular IOR Level"].default_value = .2
    w = N.new("ShaderNodeTexNoise"); w.inputs["Scale"].default_value = 260; C(g.outputs["Position"], w.inputs["Vector"]); bp = N.new("ShaderNodeBump"); bp.inputs["Distance"].default_value = .001; bp.inputs["Strength"].default_value = .5; C(w.outputs["Fac"], bp.inputs["Height"]); C(bp.outputs[0], p.inputs["Normal"])
    t = N.new("ShaderNodeBsdfTranslucent"); C(s.outputs[0], t.inputs["Color"]); ms = N.new("ShaderNodeMixShader"); ms.inputs[0].default_value = .45; C(p.outputs[0], ms.inputs[1]); C(t.outputs[0], ms.inputs[2]); C(ms.outputs[0], N["Material Output"].inputs["Surface"])
    return m


def awning(W, a0, a1, z=2.75, out=1.25, drop=.5, cols=("A3202B", "EFE3C8"), stripe=.16, seed=1):
    """A striped cloth awning on a Wall, sagging between its arms, with a scalloped edge."""
    rng = random.Random(seed); nx, ny = int((a1 - a0) / .04), 26; bm = bmesh.new(); uv = bm.loops.layers.uv.new("UVMap"); G = {}
    for i in range(nx + 1):
        a = a0 + (a1 - a0) * i / nx; u = i / nx; sag = .035 * math.sin(u * math.pi * 3) ** 2
        for j in range(ny + 1):
            if j <= 20:
                t = j / 20; p = (a, .02 + out * t, z - drop * t - (sag + .03) * math.sin(math.pi * t) + .006 * noise.noise((a * 4, t * 3, seed)))
            else:
                t = (j - 20) / 6; ln = .17 * (.72 + .28 * abs(math.sin(math.pi * (a - a0) / (stripe)))); p = (a, .02 + out + .012 * math.sin(a * 9 + seed) * t, z - drop - ln * t)
            G[i, j] = bm.verts.new(W.at(*p))
    for i in range(nx):
        for j in range(ny):
            f = bm.faces.new((G[i, j], G[i + 1, j], G[i + 1, j + 1], G[i, j + 1])); f.smooth = True
            for l, (q, r) in zip(f.loops, ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))): l[uv].uv = ((a1 - a0) * q / nx, r / ny)
    me = bpy.data.meshes.new("awning"); bm.to_mesh(me); bm.free(); o = photo._obj("awning", me, _cloth("cloth_awning_" + cols[0], cols[0], cols[1], stripe)); iron = photo.plain("2B2A28", .5, .7)
    for a in (a0 + .03, (a0 + a1) / 2, a1 - .03):
        photo.cable([W.at(a, .02, z - .02), W.at(a, .02 + out, z - drop - .02)], .012, m=iron, sag=0); photo.cable([W.at(a, .02, z - drop - .35), W.at(a, .02 + out * .8, z - drop * .8 - .04)], .009, m=iron, sag=0)
    photo.cable([W.at(a0, .02 + out, z - drop - .02), W.at(a1, .02 + out, z - drop - .02)], .013, m=iron, sag=0)
    return o


def stall(origin, rz, length, z=2.42, out=1.75, drop=0.22, cols=("A3202B", "EFE3C8"), pole="CFC3A6", seed=1):
    """A market awning on four poles: `length` metres along its back edge from origin, reaching out `out` metres (to -y at rz=0)."""
    W = Wall(origin, rz); awning(W, 0, length, z=z, out=out, drop=drop, cols=cols, seed=seed); m = photo.plain(pole, .55)
    for a in (.05, length - .05):
        for d, h in ((.03, z - .02), (out - .03, z - drop)):
            photo.cable([W.at(a, d, 0), W.at(a, d, h)], .017, m=m, sag=0)
    return W


def bunting(p, q, n=22, sag=.45, cols=("A3202B", "EFE3C8", "1F3A6B", "D79A2B"), size=.16, seed=1):
    """Paper flags on a string: the sun shines through them."""
    rng = random.Random(seed); P, Q = Vector(p), Vector(q); at = lambda t: P.lerp(Q, t) - Vector((0, 0, sag * 4 * t * (1 - t))); u = (Q - P).normalized(); photo.cable([at(k / 14) for k in range(15)], .003, "D8CDB4", sag=0)
    for i, c in enumerate(cols):
        bm = bmesh.new(); uv = bm.loops.layers.uv.new("UVMap")
        for k in range(i, n, len(cols)):
            c0 = at((k + .5) / n); tw = Vector((-u.y, u.x, 0)) * rng.gauss(0, .06); dn = Vector((0, 0, -size * 1.25)); vs = [bm.verts.new(v) for v in (c0 - u * size / 2, c0 + dn * .5 - u * size / 4 + tw * .4, c0 + dn + tw, c0 + dn * .5 + u * size / 4 + tw * .6, c0 + u * size / 2)]; bm.faces.new(vs)
        me = bpy.data.meshes.new("bunting"); bm.to_mesh(me); bm.free(); photo._obj("bunting", me, _cloth("cloth_flag_" + c, c, c, 9))
