"""The set library: real scanned objects, photographed surfaces and photographed skies for every style.

    import setlib as L
    L.sky("wide_street_01", strength=1.0)                       a real sky/street around the place: light + view
    sofa = L.prop("sofa_02", (0, 4, 0), rz=0.1)                 a scanned object at its real size
    L.prop("tea_set_01", (0.2, 3, L.top(table)))                standing on another one
    wall = L.surface("worn_plaster_wall", 2.4, tint="D9C7A6")   a photographed material for any mesh, no UVs needed
    L.building(-12, 0, 9, bays=4, floors=5, tint="B08C78")      a real facade: reveals, frames, glass, lit rooms, shops
    L.tree((3, 6, 0), 5.0); L.grass((-3, 3, 1, 6))              vegetation, leaf by leaf
    L.scatter(["wooden_crate_01", "plastic_crate_02"], area, 8, keep=[...])
    L.view("urban_street_04", (0, 6.2, 1.8), (3, 2))            what is seen through a window

Every style gets the same objects in its own language (TREAT, picked from the style's folder name):
full colour, black and white, neon-saturated, broadcast-saturated or hand-painted. Everything is in
the repo (CC0, from Poly Haven), seeded and the same on every render machine. Sizes are metres and
true to life; the coin buddy at scale 0.62 is about 1.5 m tall, so real sizes suit it as they are.
"""
import contextlib, io, json, math, os, pathlib, random
import bpy, bmesh
import numpy as np
from mathutils import Vector, Matrix, Euler
import kit

HERE = pathlib.Path(__file__).resolve().parent.parent
CAT = json.loads((HERE / "catalog.json").read_text())
FOLDER = os.path.basename(os.path.normpath(os.environ.get("STYLE_DIR", "")))
STYLE = FOLDER.removesuffix("-cartoon")      # a style's Cartoonised look shares its treatment, unless it has its own below
# sat / val: colour treatment of every scan; relief: how much fine surface relief is kept;
# painted: textures are repainted as soft brush-like patches (the handmade miniature look)
_TREATS = {
    "cinematic-real": dict(sat=0.95, val=1.0, relief=1.0),
    "coin-noir": dict(sat=0.0, val=0.9, relief=1.15),          # only gold keeps its colour in this style
    "coin-city": dict(sat=1.1, val=1.0, relief=1.0),
    "retro-tv": dict(sat=1.25, val=1.1, relief=0.9),
    "inked-cutout": dict(sat=1.0, val=1.0, relief=1.0),
    "inked-cutout-cartoon": dict(sat=1.2, val=1.12, relief=0.45, painted=True),
}
TREAT = _TREATS.get(FOLDER) or _TREATS.get(STYLE, dict(sat=1.0, val=1.0, relief=1.0))
PAINTED = TREAT.get("painted", False)


# ---------------------------------------------------------------- pictures
def _paint_over(im):
    """A photo repainted by hand: detail melts into flat brush patches, tones snap to a few steps."""
    from PIL import Image, ImageFilter
    w, h = im.size
    k = max(256, min(w, 512))
    a = im.convert("RGB").resize((k, max(8, k * h // w)), Image.LANCZOS)
    for _ in range(2):
        a = a.filter(ImageFilter.MedianFilter(5))
    a = a.filter(ImageFilter.ModeFilter(7)).filter(ImageFilter.SMOOTH)
    return a


def _image(path, data=False, painted=False):
    key = f"{pathlib.Path(path).parent.name}_{pathlib.Path(path).stem}{'_p' if painted else ''}"
    if key in bpy.data.images:
        return bpy.data.images[key]
    if painted:
        from PIL import Image
        im = _paint_over(Image.open(path))
        img = bpy.data.images.new(key, *im.size)
        px = np.ones((im.size[1], im.size[0], 4), np.float32)
        px[..., :3] = np.asarray(im, np.float32)[::-1] / 255
        img.pixels.foreach_set(px.ravel()); img.pack()
    else:
        img = bpy.data.images.load(str(path)); img.name = key
    if data:
        img.colorspace_settings.name = "Non-Color"
    return img


def _treat(nt, sock):
    """Colour output -> the style's colour treatment -> returns the new output socket."""
    if TREAT["sat"] == 1 and TREAT["val"] == 1:
        return sock
    h = nt.nodes.new("ShaderNodeHueSaturation")
    h.inputs["Saturation"].default_value = TREAT["sat"]; h.inputs["Value"].default_value = TREAT["val"]
    nt.links.new(sock, h.inputs["Color"])
    return h.outputs["Color"]


# ---------------------------------------------------------------- surfaces
def surface(sid, size=2.0, tint=None, keep=0.0, wet=0.0, dirt=0.0, relief=1.0, rough=0.0, name=None, coat=0.0,
            coords="world", rot=0.0, metal=0.0, sheen=0.0):
    """A photographed material, projected from three sides in world space: put it on any wall, floor,
    box or batch; it needs no UVs and always has its true scale.
      size: metres one copy of the photo covers. tint: hex colour the photo is recoloured to (its
      detail stays); keep: how much of the photo's own colour survives a tint (0 to 1).
      wet: 0 to 1, rain: puddles that mirror the lights (floors) and darker, glossier ground.
      dirt: 0 to 1, grime gathering in the lowest half metre and in soft patches (walls).
      rough: added to the photo's roughness (-0.3 = polished). coords="object" for things that move.
      rot: degrees to turn the pattern."""
    name = name or f"sl_{sid}_{size}_{tint}_{keep}_{wet}_{dirt}_{relief}_{rough}_{coat}_{coords}_{rot}_{metal}"
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    d = HERE / "surfaces" / sid
    if not d.is_dir():
        raise KeyError(f"no surface {sid!r}; see reel_helpers/set-library/SKILL.md")
    m = bpy.data.materials.new(name); m.use_nodes = True; m["rxt_up"] = 1      # already has real variation
    nt = m.node_tree; N, L = nt.nodes, nt.links.new; b = N["Principled BSDF"]
    geo = N.new("ShaderNodeNewGeometry"); tc = N.new("ShaderNodeTexCoord")
    P = geo.outputs["Position"] if coords == "world" else tc.outputs["Object"]
    mp = N.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (1 / size,) * 3
    mp.inputs["Rotation"].default_value = (0, 0, math.radians(rot))
    L(P, mp.inputs["Vector"])

    def tex(kind, data):
        t = N.new("ShaderNodeTexImage"); t.image = _image(d / f"{kind}.jpg", data, PAINTED and kind == "col")
        t.projection = "BOX"; t.projection_blend = 0.15
        L(mp.outputs["Vector"], t.inputs["Vector"])
        return t.outputs["Color"]

    big = N.new("ShaderNodeTexNoise"); big.inputs["Scale"].default_value = 0.45; big.inputs["Detail"].default_value = 3
    L(P, big.inputs["Vector"])                                # one slow noise breaks the tiling, places puddles and grime
    col = tex("col", False)
    if tint:
        mean = CAT["surfaces"][sid]["mean"]
        lin = [((v + 0.055) / 1.055) ** 2.4 if v > 0.04045 else v / 12.92 for v in mean]
        t = kit.rgb(tint)[:3]
        lum = 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]
        bw = N.new("ShaderNodeRGBToBW"); L(col, bw.inputs["Color"])
        rec = N.new("ShaderNodeVectorMath"); rec.operation = "SCALE"; rec.inputs[0].default_value = [v / max(lum, 0.02) for v in t]
        L(bw.outputs["Val"], rec.inputs["Scale"])
        out = rec.outputs["Vector"]
        if keep:
            own = N.new("ShaderNodeVectorMath"); own.operation = "MULTIPLY"
            own.inputs[1].default_value = [t[k] / max(lin[k], 0.02) for k in range(3)]
            L(col, own.inputs[0])
            mx = N.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.inputs["Factor"].default_value = keep
            L(out, mx.inputs["A"]); L(own.outputs["Vector"], mx.inputs["B"]); out = mx.outputs["Result"]
        col = out
    col = _treat(nt, col)
    var = N.new("ShaderNodeMapRange"); var.inputs["From Min"].default_value = 0.3; var.inputs["From Max"].default_value = 0.7
    var.inputs["To Min"].default_value = 0.78 - 0.2 * dirt; var.inputs["To Max"].default_value = 1.08
    L(big.outputs["Fac"], var.inputs["Value"]); k = var.outputs["Result"]
    if dirt:                                                   # splashed, scuffed low edge with an uneven top
        sp = N.new("ShaderNodeSeparateXYZ"); L(geo.outputs["Position"], sp.inputs[0])
        jit = N.new("ShaderNodeMath"); jit.operation = "MULTIPLY_ADD"; jit.inputs[1].default_value = 1.4; jit.inputs[2].default_value = -0.7
        L(big.outputs["Fac"], jit.inputs[0])
        z = N.new("ShaderNodeMath"); z.operation = "ADD"; L(sp.outputs["Z"], z.inputs[0]); L(jit.outputs[0], z.inputs[1])
        lo = N.new("ShaderNodeMapRange"); lo.inputs["From Min"].default_value = 0.0; lo.inputs["From Max"].default_value = 0.9
        lo.inputs["To Min"].default_value = 1 - 0.55 * dirt; lo.inputs["To Max"].default_value = 1.0
        L(z.outputs[0], lo.inputs["Value"])
        mu = N.new("ShaderNodeMath"); mu.operation = "MULTIPLY"; L(k, mu.inputs[0]); L(lo.outputs["Result"], mu.inputs[1]); k = mu.outputs[0]
    ro = N.new("ShaderNodeMath"); ro.operation = "ADD"; ro.use_clamp = True; ro.inputs[1].default_value = rough
    L(tex("rough", True), ro.inputs[0]); r = ro.outputs[0]
    bstr = 0.55 * relief * TREAT["relief"]
    bump = N.new("ShaderNodeBump"); bump.inputs["Distance"].default_value = 0.012 * size; bump.inputs["Strength"].default_value = min(1, bstr)
    L(tex("hgt", True), bump.inputs["Height"])
    if wet:
        pm = N.new("ShaderNodeMapRange"); pm.inputs["From Min"].default_value = 0.60 - wet * 0.18; pm.inputs["From Max"].default_value = 0.66 - wet * 0.18
        L(big.outputs["Fac"], pm.inputs["Value"]); pud = pm.outputs["Result"]          # 1 = standing water
        rm = N.new("ShaderNodeMix"); rm.data_type = "FLOAT"; rm.inputs["B"].default_value = 0.02
        damp = N.new("ShaderNodeMath"); damp.operation = "MULTIPLY"; damp.inputs[1].default_value = 1 - 0.45 * wet; L(r, damp.inputs[0])
        L(pud, rm.inputs["Factor"]); L(damp.outputs[0], rm.inputs["A"]); r = rm.outputs["Result"]
        dk = N.new("ShaderNodeMapRange"); dk.inputs["To Min"].default_value = 1 - 0.3 * wet; dk.inputs["To Max"].default_value = 0.35
        L(pud, dk.inputs["Value"])
        mu = N.new("ShaderNodeMath"); mu.operation = "MULTIPLY"; L(k, mu.inputs[0]); L(dk.outputs["Result"], mu.inputs[1]); k = mu.outputs[0]
        fl = N.new("ShaderNodeMapRange"); fl.inputs["To Min"].default_value = min(1, bstr); fl.inputs["To Max"].default_value = 0.0
        L(pud, fl.inputs["Value"]); L(fl.outputs["Result"], bump.inputs["Strength"])   # still water is flat
    mul = N.new("ShaderNodeVectorMath"); mul.operation = "SCALE"
    L(col, mul.inputs[0]); L(k, mul.inputs["Scale"])
    L(mul.outputs["Vector"], b.inputs["Base Color"]); L(r, b.inputs["Roughness"]); L(bump.outputs["Normal"], b.inputs["Normal"])
    b.inputs["Metallic"].default_value = metal
    if coat:
        b.inputs["Coat Weight"].default_value = coat; b.inputs["Coat Roughness"].default_value = 0.08
    if sheen:
        b.inputs["Sheen Weight"].default_value = sheen; b.inputs["Sheen Roughness"].default_value = 0.4
    return m


# ---------------------------------------------------------------- objects
_MESH = {}


def _mesh(mid):
    """The scan's mesh (loaded once, then linked): one object, standing on z = 0, centred, facing -y."""
    if mid in _MESH:
        try:
            _MESH[mid].name
            return _MESH[mid]
        except ReferenceError:                                # kit.reset() cleared the file
            _MESH.clear()
    p = HERE / "models" / f"{mid}.glb"
    if not p.exists():
        raise KeyError(f"no model {mid!r}; see reel_helpers/set-library/SKILL.md")
    before, mats, imgs = set(bpy.data.objects), set(bpy.data.materials), set(bpy.data.images)
    act = bpy.context.view_layer.objects.active
    with contextlib.redirect_stdout(io.StringIO()):
        bpy.ops.import_scene.gltf(filepath=str(p))
    new = [o for o in bpy.data.objects if o not in before]
    ob = next(o for o in new if o.type == "MESH")
    me = ob.data
    me.transform(ob.matrix_world)
    if "fix" in CAT["models"][mid]:                             # a scan saved in the wrong units
        me.transform(Matrix.Scale(CAT["models"][mid]["fix"], 4))
    for o in new:
        bpy.data.objects.remove(o)
    bpy.context.view_layer.objects.active = act
    if PAINTED:
        from PIL import Image
        for img in [i for i in bpy.data.images if i not in imgs]:
            if img.colorspace_settings.name == "Non-Color" or not img.size[0]:
                continue
            w, h = img.size
            a = np.empty(w * h * 4, np.float32); img.pixels.foreach_get(a); a = a.reshape(h, w, 4)
            im = _paint_over(Image.fromarray((np.clip(a[..., :3], 0, 1) * 255).astype(np.uint8))).resize((w, h), Image.BILINEAR)
            a[..., :3] = np.asarray(im, np.float32) / 255
            img.pixels.foreach_set(a.ravel()); img.pack()
    for m in [m for m in bpy.data.materials if m not in mats]:
        m["rxt_up"] = 1
        nt = m.node_tree
        for b in [n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"]:
            l = next((l for l in nt.links if l.to_socket == b.inputs["Base Color"]), None)
            if l:
                src = l.from_socket; nt.links.remove(l)
                nt.links.new(_treat(nt, src), b.inputs["Base Color"])
            if PAINTED:                                         # soft paint: no photographic micro-gloss
                for n in nt.nodes:
                    if n.type == "NORMAL_MAP":
                        n.inputs["Strength"].default_value = TREAT["relief"]
    _MESH[mid] = me
    return me


def size(mid):
    """(width x, depth y, height z) of a model in metres."""
    return tuple(CAT["models"][mid]["size"])


def prop(mid, loc, rz=0.0, s=1.0, h=None, w=None, rot=None, tint=None, name=None):
    """Put a scanned object in the place, standing on loc (its base centre), turned by rz radians
    (it faces -y, towards the camera, at rz = 0). s scales it; h or w instead sets its height or
    width in metres. tint: hex colour washed over it (a different-coloured copy). Copies share one mesh."""
    me = _mesh(mid)
    if h:
        s = h / size(mid)[2]
    if w:
        s = w / size(mid)[0]
    if tint:
        key = f"{mid}_{tint}"
        if key not in bpy.data.meshes:
            c = me.copy(); c.name = key
            for i, m in enumerate(c.materials):
                c.materials[i] = _washed(m, tint)
        me = bpy.data.meshes[key]
    o = bpy.data.objects.new(name or mid, me); bpy.context.scene.collection.objects.link(o)
    o.location = loc; o.rotation_euler = rot or (0, 0, rz); o.scale = (s, s, s)
    return o


def _washed(m, tint):
    n = f"{m.name}_{tint}"
    if n in bpy.data.materials:
        return bpy.data.materials[n]
    c = m.copy(); c.name = n; nt = c.node_tree
    for b in [x for x in nt.nodes if x.type == "BSDF_PRINCIPLED"]:
        l = next((l for l in nt.links if l.to_socket == b.inputs["Base Color"]), None)
        if not l:
            b.inputs["Base Color"].default_value = kit.rgb(tint); continue
        src = l.from_socket; nt.links.remove(l)
        bw = nt.nodes.new("ShaderNodeRGBToBW"); nt.links.new(src, bw.inputs["Color"])
        v = nt.nodes.new("ShaderNodeVectorMath"); v.operation = "SCALE"
        t = kit.rgb(tint)[:3]; v.inputs[0].default_value = [x * 2.6 for x in t]
        nt.links.new(bw.outputs["Val"], v.inputs["Scale"]); nt.links.new(v.outputs["Vector"], b.inputs["Base Color"])
    return c


def top(o):
    """Height of an object's top: where the next thing stands."""
    bpy.context.view_layer.update()
    return max((o.matrix_world @ Vector(c)).z for c in o.bound_box)


def on(o, dx=0.0, dy=0.0):
    """A point on top of a piece of furniture, dx / dy metres from its centre in ITS directions.
    Finds the real surface under that point (a seat, a shelf top), not just the tallest part."""
    bpy.context.view_layer.update()
    p = o.matrix_world @ Vector((dx / o.scale.x, dy / o.scale.y, 0))
    inv = o.matrix_world.inverted()
    a = inv @ Vector((p.x, p.y, top(o) + 0.05)); d = (inv.to_3x3() @ Vector((0, 0, -1))).normalized()
    hit, q, _, _ = o.ray_cast(a, d)
    z = (o.matrix_world @ q).z if hit else top(o)
    return (p.x, p.y, z)


def scatter(mids, area, n=8, keep=(), seed=1, s=(0.9, 1.1), z=0.0, turn=math.pi):
    """n props from the list on the floor of area=(x0, x1, y0, y1), never overlapping each other or
    the keep spots [(x, y, r)]."""
    rng = random.Random(seed); done = []; out = []
    for _ in range(n):
        mid = rng.choice(mids); k = rng.uniform(*s); r = max(size(mid)[:2]) * k * 0.55
        for _ in range(30):
            x, y = rng.uniform(area[0], area[1]), rng.uniform(area[2], area[3])
            if all(math.hypot(x - a, y - b) > r + c for a, b, c in [*keep, *done]):
                done.append((x, y, r)); out.append(prop(mid, (x, y, z), rng.uniform(-turn, turn), k))
                break
    return out


def row(mids, a, b, gap=0.04, seed=1, rz=0.0, s=1.0, jitter=0.05, fill=1.0):
    """Props side by side along the line a -> b (a shelf, a counter, a wall), in random order."""
    rng = random.Random(seed); a, b = Vector(a), Vector(b); d = b - a; W = d.length; u = d.normalized(); x = 0; out = []
    while True:
        mid = rng.choice(mids); w = size(mid)[0] * s
        if x + w > W:
            break
        if rng.random() < fill:
            p = a + u * (x + w / 2)
            out.append(prop(mid, (p.x, p.y + rng.uniform(-jitter, jitter) * 0.5, p.z), rz + rng.uniform(-jitter, jitter) * 3, s))
        x += w + gap * rng.uniform(0.3, 1.8)
    return out


SHELF_FILL = {
    "home": ["book_encyclopedia_set_01", "brass_vase_01", "ceramic_vase_01", "carved_wooden_elephant", "alarm_clock_01",
             "standing_picture_frame_01", "potted_plant_04", "brass_pot_01", "mantel_clock_01", "ceramic_vase_03"],
    "kitchen": ["pot_enamel_01", "brass_pot_01", "metal_jug", "jug_01", "plastic_thermos", "wooden_bowl_01", "vintage_electric_kettle"],
    "office": ["book_encyclopedia_set_01", "binder_notebook", "cardboard_box_01", "potted_plant_04", "alarm_clock_01"],
    "shop": ["oil_tin", "can_rusted", "cardboard_box_01", "plastic_thermos", "wicker_basket_02", "metal_jug", "jug_01", "pot_enamel_01"],
    "garage": ["metal_toolbox", "oil_tin", "can_rusted", "metal_jerrycan", "bench_vice_01", "plastic_container"],
    "studio": ["boombox", "Camera_01", "vintage_video_camera", "portable_cassette_player", "cassette_player", "Megaphone_01", "Television_01"],
}


def shelf(loc, kind="home", rz=0.0, model="steel_frame_shelves_01", s=1.0, seed=1, fill=0.9):
    """A real shelf unit with real things standing on every level."""
    o = prop(model, loc, rz, s); bpy.context.view_layer.update(); rng = random.Random(seed)
    W, D, H = [v * s for v in size(model)]
    inv = o.matrix_world.inverted(); levels = []
    a = Vector((0.03 / s, 0, H / s + 0.01)); d = Vector((0, 0, -1))
    for _ in range(12):                                       # find the boards by looking straight down through the unit
        hit, q, nrm, _ = o.ray_cast(a, d)
        if not hit:
            break
        if nrm.z > 0.7:
            levels.append(q.z * s)
        a = q + d * 0.012
    levels = sorted(z for z in levels if z > 0.04); R = Matrix.Rotation(rz, 3, "Z"); out = [o]
    for i, z in enumerate(levels):
        room = (levels[i + 1] - z - 0.05) if i + 1 < len(levels) else 0.45
        x = -W / 2 + 0.06
        while x < W / 2 - 0.1:
            c = [m for m in SHELF_FILL.get(kind, SHELF_FILL["home"]) if size(m)[0] < W / 2 - x + 0.02 or size(m)[0] > W * 0.6]
            mid = rng.choice(c or ["alarm_clock_01"])
            w0, d0, h0 = size(mid); k = min(1.0, room * rng.uniform(0.75, 0.98) / h0, (D - 0.02) / d0, (W / 2 - x) / w0)
            if k * h0 < 0.05:
                break
            if rng.random() < fill:
                p = Vector(loc) + R @ Vector((x + w0 * k / 2, rng.uniform(-0.02, 0.02), z))
                out.append(prop(mid, tuple(p), rz + rng.uniform(-0.12, 0.12), k))
            x += w0 * k + rng.uniform(0.01, 0.07)
    return out


# ---------------------------------------------------------------- skies and views
def sky(sid, strength=1.0, light=None, rot=0.0, tint=None, haze=1.0, blur=False):
    """A photographed 360-degree sky or place as this place's world: it lights the set (with real
    colour and direction), shows in every reflection and is what the camera sees beyond the set.
    strength: brightness seen by the camera; light: brightness of the light it casts (default the
    same). rot: degrees. Pure skies (names ending in puresky) have no ground or buildings."""
    S = bpy.context.scene
    w = bpy.data.worlds.new(f"sky_{sid}"); S.world = w; w.use_nodes = True
    nt = w.node_tree; N, L = nt.nodes, nt.links.new; N.clear()
    tc = N.new("ShaderNodeTexCoord"); mp = N.new("ShaderNodeMapping"); mp.inputs["Rotation"].default_value = (0, 0, math.radians(rot))
    L(tc.outputs["Generated"], mp.inputs["Vector"])
    e = N.new("ShaderNodeTexEnvironment"); img = bpy.data.images.load(str(HERE / "skies" / f"{sid}.exr"), check_existing=True)
    e.image = img; L(mp.outputs["Vector"], e.inputs["Vector"]); col = _treat(nt, e.outputs["Color"])
    if tint:
        mu = N.new("ShaderNodeMix"); mu.data_type = "RGBA"; mu.blend_type = "MULTIPLY"; mu.inputs["Factor"].default_value = 1
        mu.inputs["B"].default_value = kit.rgb(tint); L(col, mu.inputs["A"]); col = mu.outputs["Result"]
    lp = N.new("ShaderNodeLightPath"); st = N.new("ShaderNodeMix"); st.data_type = "FLOAT"
    st.inputs["A"].default_value = strength if light is None else light; st.inputs["B"].default_value = strength
    L(lp.outputs["Is Camera Ray"], st.inputs["Factor"])
    bg = N.new("ShaderNodeBackground"); L(col, bg.inputs["Color"]); L(st.outputs["Result"], bg.inputs["Strength"])
    out = N.new("ShaderNodeOutputWorld"); L(bg.outputs[0], out.inputs["Surface"])
    try:
        w.cycles.sampling_method = "MANUAL"; w.cycles.sample_map_resolution = 512
    except (AttributeError, TypeError):
        pass
    W, H = img.size                                            # the horizon's own colour, for aerial haze
    a = np.empty(W * H * 4, np.float32); img.pixels.foreach_get(a)
    band = a.reshape(H, W, 4)[int(H * 0.5):int(H * 0.56), :, :3]
    c = np.minimum(np.median(band.reshape(-1, 3), axis=0), 1.0)
    if TREAT["sat"] == 0:
        c = np.full(3, c.mean())
    w["rxt_fog"] = [float(v) * strength for v in c]; w["rxt_fog_weight"] = float(haze)
    return w


def view(sid, loc, size, rz=0.0, strength=1.0, yaw=0.0, eye=None, zoom=1.0):
    """The real view beyond a window or doorway: a card at loc (centre), size (w, h), showing the
    photographed place as seen from inside. yaw turns which way it looks (degrees)."""
    m = bpy.data.materials.new("glow_view"); m.use_nodes = True; nt = m.node_tree; N, L = nt.nodes, nt.links.new; N.clear()
    geo = N.new("ShaderNodeNewGeometry"); sub = N.new("ShaderNodeVectorMath"); sub.operation = "SUBTRACT"
    loc = Vector(loc); back = Matrix.Rotation(rz, 3, "Z") @ Vector((0, -1, 0))
    sub.inputs[1].default_value = eye or tuple(loc + back * max(size) * 1.1 * zoom - Vector((0, 0, size[1] * 0.18)))
    L(geo.outputs["Position"], sub.inputs[0])
    mp = N.new("ShaderNodeMapping"); mp.inputs["Rotation"].default_value = (0, 0, math.radians(yaw)); L(sub.outputs[0], mp.inputs["Vector"])
    e = N.new("ShaderNodeTexEnvironment"); e.image = bpy.data.images.load(str(HERE / "skies" / f"{sid}.exr"), check_existing=True)
    L(mp.outputs["Vector"], e.inputs["Vector"])
    em = N.new("ShaderNodeEmission"); em.inputs["Strength"].default_value = strength; L(_treat(nt, e.outputs["Color"]), em.inputs["Color"])
    out = N.new("ShaderNodeOutputMaterial"); L(em.outputs[0], out.inputs["Surface"]); kit.no_light_sampling(m)
    o = kit.plane(tuple(loc), size, m, rot=(math.pi / 2, 0, rz)); o.visible_shadow = False      # sunlight passes through it into the room
    return o


# ---------------------------------------------------------------- buildings
def _glass(kind):
    """Window glass with a room behind it: dark reflective glass, or a lit room (a ceiling-lamp
    falloff, furniture-dark lower half, a drawn curtain) seen through a glossy pane."""
    name = f"sl_glass_{kind}"
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m = bpy.data.materials.new(name); m.use_nodes = True; m["rxt_up"] = 1
    nt = m.node_tree; N, L = nt.nodes, nt.links.new; b = N["Principled BSDF"]
    b.inputs["Base Color"].default_value = (0.01, 0.012, 0.015, 1); b.inputs["Roughness"].default_value = 0.04
    b.inputs["Specular IOR Level"].default_value = 0.8
    if kind != "dark":
        col, st, curt = {"warm": ("FFC27A", 2.6, 0.0), "dim": ("E8A05A", 1.0, 0.0), "cool": ("D6E6FF", 2.2, 0.0),
                         "curtain": ("F2B27A", 1.7, 1.0), "tv": ("7FA8FF", 1.1, 0.0)}[kind]
        if TREAT["sat"] == 0:
            col = "E6E6E6"
        tc = N.new("ShaderNodeTexCoord"); sp = N.new("ShaderNodeSeparateXYZ"); L(tc.outputs["Object"], sp.inputs[0])
        g = N.new("ShaderNodeMapRange"); g.inputs["From Min"].default_value = 0.6; g.inputs["From Max"].default_value = 2.6
        g.inputs["To Min"].default_value = 0.12; g.inputs["To Max"].default_value = 1.0; L(sp.outputs["Z"], g.inputs["Value"])
        info = N.new("ShaderNodeObjectInfo"); off = N.new("ShaderNodeVectorMath"); off.operation = "ADD"
        L(tc.outputs["Object"], off.inputs[0]); L(info.outputs["Location"], off.inputs[1])
        if curt:                                              # pleats
            t = N.new("ShaderNodeTexWave"); t.inputs["Scale"].default_value = 5.0; t.bands_direction = "X"; t.inputs["Distortion"].default_value = 1.5
        else:                                                 # dark shapes of furniture and people's things
            t = N.new("ShaderNodeTexVoronoi"); t.inputs["Scale"].default_value = 1.7
        L(off.outputs[0], t.inputs["Vector"])
        rr = N.new("ShaderNodeMapRange"); rr.inputs["From Min"].default_value = 0.1; rr.inputs["From Max"].default_value = 0.7
        rr.inputs["To Min"].default_value = 0.35; L(t.outputs["Fac" if curt else "Distance"], rr.inputs["Value"])
        mu = N.new("ShaderNodeMath"); mu.operation = "MULTIPLY"; L(g.outputs["Result"], mu.inputs[0]); L(rr.outputs["Result"], mu.inputs[1])
        k = N.new("ShaderNodeMath"); k.operation = "MULTIPLY"; k.inputs[1].default_value = st; L(mu.outputs[0], k.inputs[0])
        b.inputs["Emission Color"].default_value = kit.rgb(col); L(k.outputs[0], b.inputs["Emission Strength"])
    kit.no_light_sampling(m)
    return m


def _bay(mid, tint, glass, wall):
    """A facade bay in this colour with this glass (cached mesh)."""
    key = f"{mid}|{tint}|{glass}|{wall}"
    if key in bpy.data.meshes:
        return bpy.data.meshes[key]
    me = _mesh(mid).copy(); me.name = key
    for i, m in enumerate(me.materials):
        if "glass" in m.name:
            me.materials[i] = _glass(glass)
        elif "plaster" in m.name and wall:
            me.materials[i] = surface(*wall[0], **wall[1])
        elif tint and "plaster" in m.name:
            me.materials[i] = _washed(m, tint)
    return me


def building(x, y, z=0.0, bays=3, floors=4, rz=0.0, tint="C9B59A", wall="worn_plaster_wall", trim=None, lit=0.3, depth=6.0,
             ground="shops", seed=1, clutter=1.0, night=None):
    """A real building front, 3 m per bay and per floor, its left end at (x, y), facing -y at rz=0:
    deep window reveals, frames, sills, glass with rooms behind it, a cornice, and at street level
    shutters, doors and lamps. Air conditioners, pipes and washing hang off it (clutter).
      wall: a surface id for the walls (brick, plaster, stone), recoloured to tint (None = own colour).
      lit: share of windows lit. ground: "shops", "doors" or "windows". Returns its width."""
    rng = random.Random(seed * 7919 + int(x * 31) + int(y * 17))
    R = Matrix.Rotation(rz, 3, "Z"); O = Vector((x, y, z)); W = bays * 3.0
    P = lambda a, b, c: tuple(O + R @ Vector((a, b, c)))
    wargs = ((wall, 2.6), dict(tint=tint, keep=0.35, dirt=0.6))

    def put(me, a, b, c, turn=0.0, s=1.0):
        o = bpy.data.objects.new("bay", me); bpy.context.scene.collection.objects.link(o)
        o.location = P(a, b, c); o.rotation_euler = (0, 0, rz + turn); o.scale = (s, s, s) if isinstance(s, (int, float)) else s
        return o
    style = rng.choice(["bay_window_large", "bay_window_double", "bay_window_small"])
    alt = rng.choice(["bay_window_small", "bay_window_double"])
    H = floors * 3.0
    B = getattr(kit, "_sl_batch", None) or _Boxes()
    wm = surface(*wargs[0], **wargs[1])
    B.box(P(W / 2, depth / 2 + 0.55, H / 2), (W, depth, H + 0.4), wm, rz)             # the mass behind the front
    for f in range(floors):
        for k in range(bays):
            if f == 0 and ground == "shops":
                if rng.random() < 0.3:
                    put(_bay("bay_door", None, "warm" if rng.random() < lit * 1.5 else "dark", wargs), 1.5 + k * 3, 0, 0)
                else:                                          # a shop: shutter half up on a lit room, or down
                    _shop(put, P, B, k, rng, rz, wm, lit)
                continue
            if f == 0 and ground == "doors" and k == bays // 2:
                put(_bay("bay_door", None, "warm", wargs), 1.5 + k * 3, 0, 0); continue
            g = rng.choices(["warm", "dim", "cool", "curtain", "tv"], [4, 3, 1, 4, 1])[0] if rng.random() < lit else "dark"
            put(_bay(style if (k + f) % 3 or bays < 3 else alt, None, g, wargs), 1.5 + k * 3, 0, f * 3.0)
            if clutter and f and rng.random() < 0.22 * clutter:
                prop("exterior_aircon_unit", P(1.5 + k * 3 + rng.choice((-1.05, 1.05)), -0.22, f * 3 + rng.uniform(0.0, 0.4)), rz, 0.85)
    cm = _mesh("bay_crown")
    for k in range(bays):
        put(cm, 1.5 + k * 3, 0, H)
        if floors > 2:
            put(_mesh("bay_band"), 1.5 + k * 3, 0, 3.0)
    met = kit.mat("4A4D50", 0.45, 0.6)
    for k in range(int(bays * 0.7 * clutter) + 1):                # rain pipes with brackets
        px = rng.choice(range(bays + 1)) * 3.0 + rng.uniform(-0.08, 0.08); px = min(max(px, 0.15), W - 0.15)
        B.cyl(P(px, -0.09, H / 2), 0.05, H, met)
        for q in range(1, int(H / 1.6)):
            B.box(P(px, -0.06, q * 1.6), (0.16, 0.12, 0.04), met, rz)
    if clutter and floors > 2:                                     # sagging cable runs along the front
        blk = kit.mat("0E0E10", 0.5)
        for q in range(2):
            zz = 3.0 + rng.uniform(0.1, 0.5)
            pts = [P(W * i / 8, -0.12 - 0.03 * q, zz - 0.18 * math.sin(math.pi * ((i * 0.5) % 1))) for i in range(9)]
            kit.tube(pts, 0.012, blk, "cable")
    B.flush("building")
    return W


def _shop(put, P, B, k, rng, rz, wm, lit):
    """One 3 m shop unit: pillars, a lintel box, and either a rolled-down shutter or a lit, stocked room."""
    a = 1.5 + k * 3
    for s in (-1, 1):
        B.box(P(a + s * 1.4, 0.05, 1.5), (0.22, 0.5, 3.0), wm, rz)
    B.box(P(a, 0.05, 2.8), (3.0, 0.5, 0.4), wm, rz)
    if rng.random() < 0.45:
        sh = prop("rollershutter_door", P(a, 0.12, 0), rz); sh.scale = (2.6 / size("rollershutter_door")[0], 1, 2.62 / 2.4)
        return
    room = surface("beige_wall_001", 2.0, tint=rng.choice(["E9D9B8", "BFD0C2", "D9B79A"]))
    for q in (P(a, 2.6, 1.3),):
        B.box(q, (2.7, 0.1, 2.6), room, rz)
    for s in (-1, 1):
        B.box(P(a + s * 1.32, 1.3, 1.3), (0.06, 2.6, 2.6), room, rz)
    B.box(P(a, 1.3, 2.62), (2.7, 2.6, 0.06), room, rz)
    B.box(P(a, 1.2, 2.52), (1.2, 0.1, 0.05), kit.glow("FFF0D2" if TREAT["sat"] else "EEEEEE", 14), rz)
    l = bpy.data.lights.new("shop", "AREA"); l.energy = 60; l.color = (1, 0.82, 0.58) if TREAT["sat"] else (1, 1, 1); l.size = 1.6
    o = bpy.data.objects.new("shop", l); bpy.context.scene.collection.objects.link(o); o.location = P(a, 1.0, 2.45)
    for zz in (0.5, 1.05, 1.6, 2.1):                               # stock on the back wall
        B.box(P(a, 2.35, zz - 0.02), (2.6, 0.4, 0.03), kit.mat("6B4A30", 0.6), rz)
        x = a - 1.2
        while x < a + 1.1:
            mid = rng.choice(SHELF_FILL["shop"]); w0, d0, h0 = size(mid); s = min(1, 0.36 / h0, 0.5 / w0)
            prop(mid, P(x + w0 * s / 2, 2.32, zz), rz + rng.uniform(-0.2, 0.2), s); x += w0 * s + rng.uniform(0.01, 0.05)
    B.box(P(a - 0.4, 0.55, 0.45), (1.7, 0.5, 0.9), surface("wood_table_worn", 1.4), rz)   # the counter
    prop("CashRegister_01", P(a - 0.8, 0.55, 0.9), rz + 0.2, 0.8)
    for q in range(2):
        prop(rng.choice(["plastic_crate_02", "wicker_basket_02", "wooden_crate_01"]), P(a + rng.uniform(-1, 1), -0.35, 0), rz + rng.uniform(-0.3, 0.3), 0.9)


class _Boxes:
    """A tiny batch (one mesh per material) for the plain parts of buildings."""
    def __init__(self):
        self.p = {}

    def _bm(self, m):
        return self.p.setdefault(m.name, (m, bmesh.new()))[1]

    def box(self, loc, size, m, rz=0.0):
        bmesh.ops.create_cube(self._bm(m), size=1, matrix=Matrix.LocRotScale(Vector(loc), Euler((0, 0, rz)).to_quaternion(), Vector(size)))

    def cyl(self, loc, r, d, m):
        bmesh.ops.create_cone(self._bm(m), cap_ends=True, segments=10, radius1=r, radius2=r, depth=d, matrix=Matrix.Translation(Vector(loc)))

    def flush(self, name):
        for m, bm in self.p.values():
            me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); me.materials.append(m)
            o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
        self.p = {}


# ---------------------------------------------------------------- a whole street
KERB = {
    "lane": ["wooden_crate_01", "wooden_crate_02", "plastic_crate_02", "Barrel_01", "barrel_03", "trashbag", "cardboard_box_01",
             "metal_trash_can", "plastic_monobloc_chair_01", "wooden_bucket_01", "planter_pot_clay", "old_tyre", "small_lpg_tank",
             "plastic_bottle_gallon", "wooden_ladder", "metal_stool_01"],
    "market": ["wooden_crate_01", "wicker_basket_01", "wicker_basket_02", "plastic_crate_02", "wooden_stool_01", "hand_truck",
               "wooden_barrels_01", "oil_tin", "planter_box_01", "metal_stool_01", "cardboard_box_01"],
    "homes": ["planter_box_01", "planter_box_02", "planter_pot_clay", "potted_plant_01", "potted_plant_02", "painted_wooden_bench",
              "wooden_stool_01", "watering_can_metal_01", "plastic_monobloc_chair_01", "wooden_bucket_01"],
}


def lane(width=7.0, y0=-8.0, y1=40.0, walls=("worn_plaster_wall", "painted_brick", "yellow_plaster", "peeling_painted_wall"),
         tints=("D9B98C", "B9836A", "A9B8A8", "C9A9A0", "8FA6B5"), floors=(3, 5), lit=0.35, ground="shops", paving="cobblestone_floor_08",
         tint=None, wet=0.0, walk=0.9, kind="lane", clutter=1.0, keep=(), end="view", seed=1, lamps=True, leaves=0.0):
    """A whole street running away from the camera (along +y), x = 0 its middle: real building fronts
    on both sides, a paved floor with raised, dirty edges, and everything people leave along the walls,
    densest near the camera. The middle stays clear for the subject.
      walls / tints: surface ids and colours the houses draw from. floors: (fewest, most).
      ground: "shops", "doors" or "windows". paving: a paving, asphalt or ground surface. wet: 0 to 1.
      kind: what stands along the walls (KERB: lane, market, homes). end: "view" closes the street with
      a house across its far end, None leaves the sky. leaves: 0 to 1, dry leaves blown about."""
    rng = random.Random(seed * 101 + 7); W = width
    plane = kit.plane((0, (y0 + y1) / 2, 0), (W + 1.0, y1 - y0 + 6), surface(paving, 2.6, tint=tint, keep=0.6, wet=wet, relief=1.3))
    edge = surface("concrete_pavement", 2.4, tint="8C877E", keep=0.5, dirt=0.0, wet=wet * 0.6)
    B = _Boxes(); used = [*keep]
    for sx in (-1, 1):
        if walk:                                                 # a raised footway in uneven slabs, with a gutter
            y = y0
            while y < y1:
                ln = rng.uniform(1.4, 2.4)
                B.box((sx * (W / 2 - walk / 2), y + ln / 2, 0.055 + rng.uniform(-0.008, 0.008)), (walk, ln - 0.02, 0.13), edge)
                y += ln
        y = y0
        while y < y1:
            bays = rng.choice((2, 3, 3, 4)); fl = rng.randint(*floors); out = rng.uniform(-0.12, 0.12)
            x = sx * (W / 2 + 0.1 + out)
            building(x, y if sx < 0 else y + bays * 3.0, 0, bays, fl, math.pi / 2 if sx < 0 else -math.pi / 2, rng.choice(tints),
                     rng.choice(walls), lit=lit, ground=ground, seed=seed + int(y) + (7 if sx > 0 else 0), clutter=clutter if y < 24 else clutter * 0.4)
            y += bays * 3.0
        y = 0.6 + rng.uniform(0, 1)
        while y < min(y1, 26) and clutter:                       # what stands along the wall
            mid = rng.choice(KERB.get(kind, KERB["lane"])); w0, d0, h0 = size(mid)
            k = 1.0 if h0 < 1.4 else 1.3 / h0; x = sx * (W / 2 - 0.12 - d0 * k / 2 - rng.uniform(0, 0.15))
            if mid == "wooden_ladder":
                prop(mid, (x, y, 0.1), rot=(-0.22, 0, math.pi / 2 if sx < 0 else -math.pi / 2)); y += 1.0; continue
            if all(math.hypot(x - a, y - b) > r + 0.3 for a, b, r in used):
                o = prop(mid, (x, y, 0.12 if walk else 0), (math.pi / 2 if sx < 0 else -math.pi / 2) + rng.uniform(-0.5, 0.5), k)
                if "crate" in mid or "box" in mid:              # stacked, one on the other
                    for q in range(rng.randint(0, 2)):
                        prop(mid, (x + rng.uniform(-.04, .04), y + rng.uniform(-.04, .04), 0.12 + (q + 1) * h0 * k), rng.uniform(-0.3, 0.3) + math.pi / 2, k)
                y += max(w0, d0) * k
            y += rng.uniform(0.3, 1.5) / clutter
    prop("water_manhole_cover", (W * 0.16, 4.2, 0.012 - size("water_manhole_cover")[2]), 0.4, 1.0)      # set flush into the road
    if lamps:
        for i, y in enumerate((3.5, 13.0, 23.0)):
            sx = -1 if i % 2 else 1
            prop("street_lamp_02" if W > 8 else "industrial_wall_lamp", (sx * (W / 2 - (walk / 2 if W > 8 else 0.02)), y, 0.1 if W > 8 else 3.1), math.pi / 2 * -sx, 1.0 if W > 8 else 1.6)
    if leaves:
        dry_leaves((-W / 2, W / 2, y0, 18), int(900 * leaves), seed)
    blk = kit.mat("0E0E10", 0.5)
    for i in range(int(7 * clutter)):                             # wires sagging from house to house
        y = rng.uniform(1, 26); z = rng.uniform(4.2, 8.5); dy = rng.uniform(-2, 2); sag = rng.uniform(0.3, 0.9)
        kit.tube([(-W / 2 + W * t / 8, y + dy * t / 8, z - sag * 4 * (t / 8) * (1 - t / 8)) for t in range(9)], rng.choice((0.008, 0.012, 0.018)), blk, "wire")
    if end == "view":
        building(-6.0, y1 + 1.0, 0, 4, max(floors), 0, rng.choice(tints), rng.choice(walls), lit=lit + 0.15, ground=ground, seed=seed + 99)
    B.flush("lane")
    return plane


def dry_leaves(area, n=600, seed=1, z=0.012, col="9A6A34"):
    """Fallen leaves and litter blown over the ground of area=(x0, x1, y0, y1), thicker along the edges."""
    rng = random.Random(seed); pts = []
    for _ in range(n):
        u = rng.random(); u = u ** 2.2 / 2 if rng.random() < 0.5 else 1 - u ** 2.2 / 2
        pts.append((area[0] + (area[1] - area[0]) * u, rng.uniform(area[2], area[3]), z + rng.uniform(0, 0.02), rng.uniform(-1, 1), rng.uniform(-1, 1), 0.15))
    return _leaves(pts, col, 0.055, rng, "dry_leaves")


# ---------------------------------------------------------------- a room to furnish
def shell(width=6.6, depth=6.0, height=3.1, wall=("worn_plaster_wall", "D9C7A6"), floor=("wood_floor_worn", None), ceiling="EFE7D8",
          wainscot=None, window=(-0.6, 1.75, 2.0, 1.5), view_=None, view_strength=1.2, yaw=20.0, blinds=0.0, back=4.0, beams=0):
    """Any room, empty and finished, to furnish with prop / shelf / dress: walls with real thickness, a deep
    window with frame, sill and the actual world outside, skirting, cornice, floor and ceiling. The
    back wall is at y = depth, the open side is `back` metres behind the camera's side of y = 0.
      wall / floor: (surface id, tint or None). wainscot: a surface id for a panelled lower wall (1.1 m).
      window: (x, z centre, w, h) in the back wall, or None. view_: a sky id for what it shows.
      blinds: 0 none, 1 closed venetian blind (0.6 throws stripes). beams: ceiling beams across."""
    W, D, H = width, depth, height; B = _Boxes(); y0 = -back
    wm = surface(wall[0], 2.4, tint=wall[1], keep=0.3, dirt=0.45); wd = surface("dark_wood", 1.4)
    if window:
        wx, wz, ww, wh = window
        for x0, x1, z0, z1 in ((-W / 2, wx - ww / 2, 0, H), (wx + ww / 2, W / 2, 0, H), (wx - ww / 2, wx + ww / 2, 0, wz - wh / 2), (wx - ww / 2, wx + ww / 2, wz + wh / 2, H)):
            B.box(((x0 + x1) / 2, D + 0.05, (z0 + z1) / 2), (x1 - x0, 0.3, z1 - z0), wm)
        fr = surface("wood_peeling_paint_weathered", 1.2)
        for dx in (-ww / 2, -ww / 6, ww / 6, ww / 2):
            B.box((wx + dx, D + 0.03, wz), (0.06, 0.09, wh), fr)
        for dz in (-wh / 2, 0.0, wh / 2):
            B.box((wx, D + 0.03, wz + dz), (ww, 0.09, 0.06), fr)
        B.box((wx, D - 0.15, wz - wh / 2 - 0.03), (ww + 0.24, 0.26, 0.05), wd)
        B.box((wx, D + 0.05, wz), (ww, 0.004, wh), _glass_clear())
        view(view_ or "urban_street_04", (wx, D + 1.6, wz + 0.15), (ww * 2.6, wh * 2.6), strength=view_strength, yaw=yaw)
        if blinds:
            sl = kit.mat("CFC6B4", 0.5); n = int(wh / 0.075)
            for k in range(n):
                g = bmesh.ops.create_cube(B._bm(sl), size=1, matrix=Matrix.LocRotScale(Vector((wx, D - 0.13, wz - wh / 2 + 0.04 + k * wh / n)), Euler((0.25 + 1.0 * blinds, 0, 0)).to_quaternion(), Vector((ww, 0.062, 0.003))))
            for dx in (-ww * 0.38, ww * 0.38):
                B.box((wx + dx, D - 0.165, wz), (0.02, 0.004, wh), kit.mat("8A8274", 0.8))
            B.box((wx, D - 0.13, wz + wh / 2 + 0.03), (ww + 0.06, 0.08, 0.07), sl)
    else:
        B.box((0, D + 0.05, H / 2), (W, 0.3, H), wm)
    ym, yl = (D + y0) / 2, D - y0
    for s in (-1, 1):
        B.box((s * (W / 2 + 0.1), ym, H / 2), (0.2, yl, H), wm)
    pl = surface("white_plaster_02", 2.4, tint=ceiling)
    kit.plane((0, ym, 0), (W, yl), surface(floor[0], 2.2, tint=floor[1], keep=0.6, rough=-0.12)); kit.plane((0, ym, H), (W, yl), pl, rot=(math.pi, 0, 0))
    for k in range(beams):
        B.box((0, D - 0.8 - k * (yl - 1.6) / max(1, beams - 1) if beams > 1 else D / 2, H - 0.11), (W, 0.18, 0.22), wd)
    hs = 1.1 if wainscot else 0.12; sm = surface(wainscot, 1.6) if wainscot else wd
    for loc, sz in (((0, D - 0.115, hs / 2), (W, 0.035, hs)), ((-W / 2 + 0.018, ym, hs / 2), (0.035, yl, hs)), ((W / 2 - 0.018, ym, hs / 2), (0.035, yl, hs))):
        B.box(loc, sz, sm); big = [v if v > 1.2 else 0.07 for v in sz]
        B.box((loc[0], loc[1], hs), (big[0], big[1], 0.045), wd)
        B.box((loc[0], loc[1], H - 0.05), (big[0], big[1], 0.1), pl)
        if wainscot:
            B.box((loc[0], loc[1], 0.08), (big[0] if big[0] > 1 else 0.06, big[1] if big[1] > 1 else 0.06, 0.16), wd)
            n = int((sz[0] if sz[0] > 1 else sz[1]) / 0.62)
            for q in range(n):                                  # raised stiles
                t = -0.5 + (q + 0.5) / n
                B.box((loc[0] + (sz[0] * t if sz[0] > 1 else 0), loc[1] + (sz[1] * t if sz[0] <= 1 else 0), hs / 2), (0.07 if sz[0] > 1 else 0.06, 0.06 if sz[0] > 1 else 0.07, hs), wd)
    B.flush("shell")
    return dict(width=W, depth=D, height=H)


def _glass_clear():
    """A dusty window pane that lets the light through and catches reflections (cheap: mostly transparent)."""
    if "sl_pane" in bpy.data.materials:
        return bpy.data.materials["sl_pane"]
    m = bpy.data.materials.new("sl_pane"); m.use_nodes = True; m["rxt_up"] = 1; nt = m.node_tree; N, L = nt.nodes, nt.links.new; N.clear()
    t, g, f = N.new("ShaderNodeBsdfTransparent"), N.new("ShaderNodeBsdfGlossy"), N.new("ShaderNodeFresnel"); g.inputs["Roughness"].default_value = 0.03
    mx = N.new("ShaderNodeMixShader"); L(f.outputs[0], mx.inputs[0]); L(t.outputs[0], mx.inputs[1]); L(g.outputs[0], mx.inputs[2])
    o = N.new("ShaderNodeOutputMaterial"); L(mx.outputs[0], o.inputs["Surface"])
    return m


# ---------------------------------------------------------------- vehicles
def car(loc, rz=0.0, col="8A1F24", kind="hatch", lights=None, seed=1):
    """A believable small car (no badge, no plate text): a body with rounded corners, sloping glass, wheel
    arches, real tyres and rims, lamps, mirrors, bumpers and door seams. It points along -y at rz=0, its
    wheels on loc. kind: hatch, sedan, van, taxi. lights: None (parked), "on" (head and tail lamps lit).
    Returns an empty: move or keyframe that and the whole car follows. Same kind and colour share meshes."""
    L_, W_, H_, prof, glass = {
        # side profile (y, z) round the body, then the glasshouse, front at -y
        "hatch": (3.7, 1.62, 1.52, [(-1.85, .38), (-1.84, .68), (-1.70, .82), (-.88, .95), (1.72, 1.0), (1.84, .78), (1.85, .38)], [(-.92, .94), (-.28, 1.46), (1.28, 1.50), (1.74, .98)]),
        "sedan": (4.3, 1.70, 1.46, [(-2.15, .36), (-2.13, .66), (-1.98, .80), (-1.0, .92), (1.45, .97), (2.08, .93), (2.15, .72), (2.15, .36)], [(-1.05, .91), (-.35, 1.42), (.85, 1.44), (1.52, .96)]),
        "van": (3.9, 1.62, 1.9, [(-1.95, .38), (-1.94, .80), (-1.72, 1.02), (-1.45, 1.08), (1.90, 1.10), (1.95, .8), (1.95, .38)], [(-1.50, 1.07), (-1.02, 1.84), (1.82, 1.88), (1.92, 1.09)]),
    }.get("hatch" if kind == "taxi" else kind)
    key = f"car_{kind}_{col}_{lights}"
    root = bpy.data.objects.new("car", None); bpy.context.scene.collection.objects.link(root); root.location = loc; root.rotation_euler = (0, 0, rz)
    if key not in bpy.data.meshes:
        paint = bpy.data.materials.get(f"carpaint_{col}")
        if not paint:
            paint = bpy.data.materials.new(f"carpaint_{col}"); paint.use_nodes = True; paint["rxt_up"] = 1; nt = paint.node_tree; b = nt.nodes["Principled BSDF"]
            c = kit.rgb(col) if TREAT["sat"] else [sum(kit.rgb(col)[:3]) / 3] * 3 + [1]
            b.inputs["Base Color"].default_value = c; b.inputs["Metallic"].default_value = 0.15; b.inputs["Roughness"].default_value = 0.42
            b.inputs["Coat Weight"].default_value = 1.0; b.inputs["Coat Roughness"].default_value = 0.05
            tc = nt.nodes.new("ShaderNodeTexCoord"); n = nt.nodes.new("ShaderNodeTexNoise"); n.inputs["Scale"].default_value = 2.2; n.inputs["Detail"].default_value = 6
            nt.links.new(tc.outputs["Object"], n.inputs["Vector"]); sp = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(tc.outputs["Object"], sp.inputs[0])
            d = nt.nodes.new("ShaderNodeMapRange"); d.inputs["From Min"].default_value = 0.25; d.inputs["From Max"].default_value = 0.85; d.inputs["To Min"].default_value = 0.75; d.inputs["To Max"].default_value = 0.0
            nt.links.new(sp.outputs["Z"], d.inputs["Value"]); mu = nt.nodes.new("ShaderNodeMath"); mu.operation = "MULTIPLY"; nt.links.new(d.outputs["Result"], mu.inputs[0]); nt.links.new(n.outputs["Fac"], mu.inputs[1])
            mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.inputs["A"].default_value = c; mx.inputs["B"].default_value = kit.rgb("5E564A")   # road dust thrown up from the wheels
            nt.links.new(mu.outputs[0], mx.inputs["Factor"]); nt.links.new(mx.outputs["Result"], b.inputs["Base Color"])
        black, chrome = kit.mat("0C0C0E", 0.55), kit.mat("C9CDD2", 0.2, 1.0)
        tyre, dark = kit.mat("121213", 0.85), kit.mat("060607", 0.05, coat=1.0)
        head = kit.glow("F2F0E4", 26) if lights else kit.mat("DDE3E8", 0.08, coat=1.0)
        tail = kit.glow("FF2A1C", 12) if lights else kit.mat("7A0F0C", 0.12, coat=1.0)
        mats = [paint, dark, black, chrome, tyre, head, tail]; bm = bmesh.new()

        def shell(pts, half, mi, tumble=0.0, seg=4, bev=0.07):
            t = bmesh.new(); z0, z1 = min(p[1] for p in pts), max(p[1] for p in pts); sides = []
            for s in (-1, 1):
                sides.append([t.verts.new((s * (half - tumble * (z - z0) / (z1 - z0)), y, z)) for y, z in pts])
            n = len(pts); t.faces.new(sides[0]); t.faces.new(sides[1][::-1])
            for i in range(n):
                j = (i + 1) % n; t.faces.new((sides[0][j], sides[0][i], sides[1][i], sides[1][j]))
            bmesh.ops.recalc_face_normals(t, faces=t.faces)
            bmesh.ops.bevel(t, geom=list(t.edges), offset=bev, offset_type="OFFSET", segments=seg, profile=0.5, affect="EDGES", clamp_overlap=True)
            for f in t.faces:
                f.material_index = mi; f.smooth = True
            me = bpy.data.meshes.new("t"); t.to_mesh(me); t.free(); bm.from_mesh(me); bpy.data.meshes.remove(me)

        def add(kind_, mi, loc_, dims, rot=(0, 0, 0), seg=24, smooth=False):
            M = Matrix.LocRotScale(Vector(loc_), Euler(rot).to_quaternion(), Vector(dims if kind_ == "box" else (1, 1, 1)))
            g = bmesh.ops.create_cube(bm, size=1, matrix=M) if kind_ == "box" else bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=dims[0], radius2=dims[1], depth=dims[2], matrix=M)
            for f in {f for v in g["verts"] for f in v.link_faces}:
                f.material_index = mi; f.smooth = smooth and len(f.verts) == 4
        shell(prof, W_ / 2, 0, tumble=0.03)
        shell(glass, W_ / 2 - 0.05, 1, tumble=0.17, bev=0.05)
        top_ = [glass[1], (glass[1][0] + 0.02, glass[1][1] + 0.05), (glass[2][0] - 0.02, glass[2][1] + 0.05), glass[2]]
        shell([(top_[0][0] - .03, top_[0][1] - .02), top_[1], top_[2], (top_[3][0] + .04, top_[3][1] - .02)], W_ / 2 - 0.2, 0, tumble=0.03, bev=0.03)  # roof
        f_, r_ = prof[0][0], prof[-1][0]
        for s in (-1, 1):
            for (ya, za), (yb, zb) in ((glass[0], glass[1]), (glass[2], glass[3]), ((glass[1][0] + (glass[2][0] - glass[1][0]) * .5, .95), (glass[1][0] + (glass[2][0] - glass[1][0]) * .5, glass[1][1]))):
                m_ = Vector((0, (ya + yb) / 2, (za + zb) / 2)); ln = math.hypot(yb - ya, zb - za)                    # pillars
                add("box", 0, (s * (W_ / 2 - 0.125), m_.y, m_.z), (0.05, 0.07, ln), rot=(-math.atan2(yb - ya, zb - za), s * -0.28, 0))
            for y in (f_ + 0.72, r_ - 0.72):                                                                    # arches, tyres, rims
                add("cyl", 2, (s * (W_ / 2 - 0.09), y, 0.33), (0.37, 0.37, 0.215), (0, math.pi / 2, 0), 28)
                add("cyl", 4, (s * (W_ / 2 - 0.075), y, 0.29), (0.29, 0.29, 0.21), (0, math.pi / 2, 0), 32, True)
                add("cyl", 3, (s * (W_ / 2 + 0.028), y, 0.29), (0.19, 0.19, 0.02), (0, math.pi / 2, 0), 24)
                add("cyl", 2, (s * (W_ / 2 + 0.036), y, 0.29), (0.05, 0.05, 0.02), (0, math.pi / 2, 0), 12)
                for q in range(6):
                    a = q * math.pi / 3
                    add("box", 2, (s * (W_ / 2 + 0.036), y + math.cos(a) * .12, 0.29 + math.sin(a) * .12), (0.008, 0.045, 0.07), (a, 0, 0))
            add("box", 2, (s * (W_ / 2 - 0.0), glass[0][0] + 0.32, glass[0][1] + 0.09), (0.18, 0.11, 0.13))                       # mirrors
            add("box", 5, (s * (W_ / 2 - 0.27), f_ - 0.002, 0.68), (0.34, 0.07, 0.15), (0.12, 0, s * -0.22)); add("box", 6, (s * (W_ / 2 - 0.2), r_ + 0.004, 0.76), (0.24, 0.05, 0.2))
            for y in (glass[1][0] - 0.28, (glass[1][0] + glass[2][0]) / 2, glass[2][0] + 0.05):                       # door seams
                add("box", 2, (s * (W_ / 2 - 0.004), y, 0.64), (0.012, 0.012, 0.56))
            for y in ((glass[1][0] + glass[2][0]) / 2 - 0.16, glass[2][0] - 0.12):
                add("box", 3, (s * (W_ / 2 + 0.008), y, 0.84), (0.025, 0.16, 0.025))
            add("box", 2, (s * (W_ / 2 - 0.02), 0, 0.36), (0.07, r_ - f_ - 2.2, 0.12))
        add("box", 2, (0, f_ - 0.02, 0.44), (W_ - 0.12, 0.12, 0.2)); add("box", 2, (0, r_ + 0.02, 0.46), (W_ - 0.12, 0.12, 0.22))      # bumpers
        for q in range(4):
            add("box", 3 if q == 0 else 2, (0, f_ - 0.012, 0.74 - q * 0.045), (0.72, 0.04, 0.018))
        if kind == "taxi":
            add("box", 5, (0, 0.1, H_ + 0.12), (0.5, 0.2, 0.14))
        bm.normal_update(); me = bpy.data.meshes.new(key); bm.to_mesh(me); bm.free()
        for m in mats:
            me.materials.append(m)
    o = bpy.data.objects.new("car_body", bpy.data.meshes[key]); bpy.context.scene.collection.objects.link(o); o.parent = root
    if lights:
        for s in (-1, 1):
            l = bpy.data.lights.new("headlamp", "SPOT"); l.energy = 260; l.color = (1, 0.93, 0.8); l.spot_size = 0.9; l.spot_blend = 0.6; l.shadow_soft_size = 0.08
            q = bpy.data.objects.new("headlamp", l); bpy.context.scene.collection.objects.link(q); q.parent = root
            q.location = (s * (W_ / 2 - 0.27), prof[0][0] - 0.12, 0.66); q.rotation_euler = (math.radians(-83), 0, 0)
    return root


CAR_COLOURS = ["8A1F24", "C9C3B5", "2B3A55", "6E7378", "1C1D21", "B8862B", "3F5E4A", "E8E4DA"]


# ---------------------------------------------------------------- vegetation
def _leaf(col):
    name = f"sl_leaf_{col}"
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m = bpy.data.materials.new(name); m.use_nodes = True; m["rxt_up"] = 1
    nt = m.node_tree; N, L = nt.nodes, nt.links.new; b = N["Principled BSDF"]
    geo = N.new("ShaderNodeNewGeometry")                         # every leaf its own shade
    h = N.new("ShaderNodeHueSaturation"); h.inputs["Color"].default_value = kit.rgb(col)
    a = N.new("ShaderNodeMapRange"); a.inputs["To Min"].default_value = 0.46; a.inputs["To Max"].default_value = 0.53
    v = N.new("ShaderNodeMapRange"); v.inputs["To Min"].default_value = 0.55; v.inputs["To Max"].default_value = 1.35
    L(geo.outputs["Random Per Island"], a.inputs["Value"]); L(geo.outputs["Random Per Island"], v.inputs["Value"])
    L(a.outputs["Result"], h.inputs["Hue"]); L(v.outputs["Result"], h.inputs["Value"])
    c = _treat(nt, h.outputs["Color"]); L(c, b.inputs["Base Color"]); b.inputs["Roughness"].default_value = 0.45
    t = N.new("ShaderNodeBsdfTranslucent"); L(c, t.inputs["Color"])      # sun glows through leaves
    mx = N.new("ShaderNodeMixShader"); mx.inputs["Fac"].default_value = 0.35
    L(b.outputs[0], mx.inputs[1]); L(t.outputs[0], mx.inputs[2]); L(mx.outputs[0], N["Material Output"].inputs["Surface"])
    return m


def _leaves(centres, col, size, rng, name):
    """Thousands of small folded leaves in one mesh, built with numpy (instant). centres: (x, y, z, outward dir)."""
    n = len(centres); c = np.array([p[:3] for p in centres], np.float32); out = np.array([p[3:6] for p in centres], np.float32)
    r = np.random.default_rng(rng.randrange(1 << 30))
    d = out + r.normal(0, 0.75, (n, 3)); d /= np.linalg.norm(d, axis=1, keepdims=True) + 1e-6
    side = np.cross(d, r.normal(0, 1, (n, 3))); side /= np.linalg.norm(side, axis=1, keepdims=True) + 1e-6
    up = np.cross(side, d); s = (size * r.uniform(0.6, 1.3, n))[:, None]
    v = np.stack([c, c + d * s * 0.5 + side * s * 0.28 + up * s * 0.08, c + d * s - up * s * 0.08, c + d * s * 0.5 - side * s * 0.28 + up * s * 0.08], 1).reshape(-1, 3)
    i = np.arange(n)[:, None] * 4
    f = np.concatenate([i, i + 1, i + 2, i + 3], 1)
    me = bpy.data.meshes.new(name); me.from_pydata(v.tolist(), [], f.tolist()); me.materials.append(_leaf(col))
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
    return o


def tree(loc, h=5.0, col="4F7A34", seed=1, spread=0.42, leaves=7000, trunk="pine"):
    """A real broadleaf tree: a branching trunk with bark, and thousands of separate leaves that catch
    and pass the light. h metres tall; spread = crown radius as a share of h. leaves: fewer far away."""
    rng = random.Random(seed); O = Vector(loc); tips = []
    bark = surface("weathered_brown_planks", 1.2, tint="6B5644", dirt=0.2)

    def limb(p, d, ln, r, depth):
        pts = [p]; q = p.copy(); dd = d.copy()
        for _ in range(3):
            dd = (dd + Vector((rng.uniform(-.22, .22), rng.uniform(-.22, .22), rng.uniform(-.05, .15)))).normalized()
            q = q + dd * ln / 3; pts.append(q.copy())
        t = kit.tube([tuple(x) for x in pts], r, bark, "branch")
        sp = t.data.splines[0].bezier_points
        for i, b in enumerate(sp):
            b.radius = 1 - 0.45 * i / 3
        if depth == 0:
            tips.extend(pts[1:]); return
        for k in range(3 if depth > 1 else 4):
            a = rng.uniform(0, math.tau); tilt = rng.uniform(0.45, 0.95)
            nd = (dd + Vector((math.cos(a), math.sin(a), 0.25)) * tilt).normalized()
            limb(pts[rng.choice((2, 3, 3))], nd, ln * rng.uniform(0.62, 0.8), r * 0.5, depth - 1)
    limb(O.copy(), Vector((0, 0, 1)), h * 0.42, h * 0.028, 2)
    pts = []; ctr = O + Vector((0, 0, h * 0.68)); R = h * spread
    for _ in range(leaves):
        t = rng.choice(tips); g = Vector((rng.gauss(0, 1), rng.gauss(0, 1), rng.gauss(0, 0.75)))
        g *= R * 0.27 * min(1.0, 1.7 / max(g.length, 0.01))            # a full crown with an edge, no stray leaves in the air
        p = t + g; o = (p - ctr).normalized(); pts.append((*p, *o))
    if PAINTED:                                                          # solid dark masses inside, as a painter blocks them in
        for t in tips[::3]:
            kit.ball(tuple(t), R * 0.24, _leaf("".join(f"{int(int(col[i:i + 2], 16) * 0.6):02X}" for i in (0, 2, 4))), 12)
    return _leaves(pts, col, h * 0.026 * (7000 / leaves) ** 0.5, rng, "tree_leaves")


def bush(loc, r=0.5, col="4A6E32", seed=1, leaves=1600):
    """A leafy bush or hedge clump of radius r."""
    rng = random.Random(seed); pts = []
    for _ in range(leaves):
        d = Vector((rng.gauss(0, 1), rng.gauss(0, 1), abs(rng.gauss(0, 1)))).normalized(); k = r * rng.uniform(0.55, 1.0) ** 0.6
        pts.append((loc[0] + d.x * k, loc[1] + d.y * k, loc[2] + d.z * k * 0.9, *d))
    return _leaves(pts, col, r * 0.16, rng, "bush_leaves")


def grass(area, density=700, h=0.12, col="6B8A3C", keep=(), seed=1, z=0.0):
    """Blades of grass over area=(x0, x1, y0, y1): density blades per square metre (lower it far away)."""
    rng = np.random.default_rng(seed); x0, x1, y0, y1 = area
    n = min(int((x1 - x0) * (y1 - y0) * density), 260000)
    p = np.column_stack([rng.uniform(x0, x1, n), rng.uniform(y0, y1, n), np.full(n, z)])
    for a, b, r in keep:
        p = p[np.hypot(p[:, 0] - a, p[:, 1] - b) > r * rng.uniform(0.7, 1.1, len(p))]
    n = len(p); t = rng.uniform(0, math.tau, n); hh = h * rng.uniform(0.45, 1.35, n); lean = rng.normal(0, 0.35, (n, 2)) * hh[:, None]
    s = np.column_stack([np.cos(t), np.sin(t), np.zeros(n)]) * (0.006 + h * 0.02)
    tip = p + np.column_stack([lean, hh])
    v = np.stack([p - s, p + s, tip], 1).reshape(-1, 3); i = np.arange(n)[:, None] * 3
    me = bpy.data.meshes.new("grass"); me.from_pydata(v.tolist(), [], np.concatenate([i, i + 1, i + 2], 1).tolist())
    me.materials.append(_leaf(col)); o = bpy.data.objects.new("grass", me); bpy.context.scene.collection.objects.link(o)
    return o
