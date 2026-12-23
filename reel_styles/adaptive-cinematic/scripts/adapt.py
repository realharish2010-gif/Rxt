"""Adaptive Cinematic's look engine: one production standard, any visual language.

    import adapt
    CAM = adapt.look("photo", warmth=0.1)                                a starting point, then change whatever the trend needs
    D = film.Director(S, FRAMES, trend=True, **CAM)
    ...places, characters, shots...
    D.finish(); adapt.ready(D)                                           always, after D.finish()

A look is a set of independent dials (DIALS), so any mix is possible: cel-shaded people under a photographed sky, a
photo-real room at 12 frames a second, a clean toy world in two colours. STARTS holds a few tested mixes to begin
from; they are not a menu. Anything the dials can't do, do in scene.py: materials, `picture` (your own pass over the
finished picture), or another style's tools (`borrow`).
"""
import io, json, os, sys
import bpy
import numpy as np
import kit, render, photo, film
import setlib as L

DIALS = dict(
    # how surfaces answer light
    shade="real",        # real: as built, worn and imperfect. clean: spotless, soft (toys, animated film, games).
                         # cel: two flat tones, light and shade (drawn animation). flat: the plain colour, no light at all (2D)
    library=None,        # how scanned things look, dict(sat=, val=, relief=, painted=True|False); None = by shade
    # drawn lines, from true depth, so everything gets them (scans too)
    line=0.0,            # thickness in pixels of the final 1080 wide frame (3 fine, 6 comic); 0 = none
    line_col="1B1620", line_detail=0.6,        # 0 = outlines only, 1 = every edge and fold
    # the camera's picture (photo.look; shade "flat" uses plain colours instead)
    contrast=1.0, sat=1.0, warmth=0.0, grain=0.006, vignette=0.5, glare=0.035, halo=0.05, detail=0.5, fringe=1.0,
    shadows=None, lights=None,                 # hex: a colour cast in the dark parts / in the bright parts (0.0 to 1.0 by tint)
    tint=0.35, duo=None,                       # duo=("dark hex", "light hex"): the whole picture in two colours
    dream=0.0,           # 0 to 1: a soft glow over everything (memories, beauty shots)
    # texture of the medium
    fps=30,              # 12 or 15: drawn or stop-motion rhythm. Camera and characters hold together; cuts stay exact
    pixels=0,            # width of the picture in fat pixels (e.g. 216); 0 = off
    rough=0.0,           # 0 to 1: a clip saved and re-shared too often (soft, blocky, over-sharpened). Only if the trend is
    rough_text=False,    # ...and the words with it
    picture=None,        # your own last pass on the picture, before the text: f(rgb array 0..1, rows bottom-up, frame) -> rgb
    # how it is filmed (goes to film.Director)
    handheld=0.0, depth=0.6, energy=1.0, lens=None, eyelight=0.0,
    dressed=0.45,        # how much of a wide shot must be furnished (film check); lower it only for a look that is empty on purpose
    samples=None, luma=(0.10, 0.70), white=0.05, black=0.25)

STARTS = {
    "photo":       dict(handheld=0.45, depth=1.0, eyelight=0.5, luma=(0.08, 0.6)),
    "documentary": dict(handheld=0.9, depth=1.0, sat=0.86, contrast=0.9, grain=0.012, lens=(24, 28, 35, 50, 65, 85), luma=(0.08, 0.6)),
    "phone":       dict(handheld=1.1, depth=0.15, contrast=0.85, detail=0.9, grain=0.010, vignette=0.15, halo=0.0, rough=0.12, lens=(24, 24, 26, 28, 30, 40)),
    "animated":    dict(shade="clean", sat=1.22, contrast=0.85, warmth=0.08, grain=0.0, fringe=0.0, vignette=0.3, detail=0.3, dream=0.12, depth=0.9, eyelight=0.8),
    "blockgame":   dict(shade="clean", dressed=0.2, sat=1.12, contrast=0.9, grain=0.0, fringe=0.0, vignette=0.12, detail=0.45, depth=0.12, eyelight=0.4,
                        lens=(24, 26, 28, 32, 38, 45)),
    "realgame":    dict(sat=1.12, contrast=1.15, grain=0.0, vignette=0.4, glare=0.05, detail=0.8, shadows="16324A", lights="FFD9A0", tint=0.25, depth=0.3,
                        lens=(22, 24, 26, 30, 38, 50)),
    "anime":       dict(shade="cel", line=3.0, line_detail=0.5, sat=1.15, contrast=0.55, grain=0.0, fringe=0.0, vignette=0.15, detail=0.0, dream=0.18, fps=15,
                        depth=0.3),
    "comic":       dict(shade="cel", line=6.0, line_detail=0.8, sat=1.3, contrast=0.8, grain=0.0, fringe=0.0, vignette=0.0, detail=0.0, fps=15, depth=0.1),
    "flat2d":      dict(shade="flat", line=5.0, line_detail=0.4, grain=0.0, fringe=0.0, vignette=0.0, detail=0.0, glare=0.0, halo=0.0, fps=15, depth=0.05,
                        luma=(0.08, 0.99), white=1.0, dressed=0.0),
    "stopmotion":  dict(sat=1.05, contrast=0.95, fps=12, depth=1.5, grain=0.008, lens=(35, 40, 50, 60, 70, 85)),
    "surreal":     dict(shade="clean", dressed=0.2, sat=1.1, contrast=0.8, dream=0.35, shadows="4B3A8C", lights="FFC9DE", tint=0.35, grain=0.0, vignette=0.2, depth=0.5, eyelight=0.4),
    "pixel":       dict(shade="cel", pixels=216, sat=1.05, contrast=0.8, grain=0.0, fringe=0.0, vignette=0.0, detail=0.0, fps=15, depth=0.05),
}
NOW = {}                                                    # the look in use
EXPECT = dict(luma=(0.10, 0.70), white=0.05, black=0.25)    # what check.py accepts
_mem = {}


def look(start="photo", **change):
    """Sets the whole look (once, after render.setup()) and returns the camera settings for film.Director.
    start: a name in STARTS, or a dict of your own; change: any of DIALS."""
    base = STARTS[start] if isinstance(start, str) else dict(start)
    new = {**base, **change}
    wrong = set(new) - set(DIALS)
    assert not wrong, f"unknown dials {sorted(wrong)}; there are {sorted(DIALS)}"
    d = {**DIALS, **new}
    assert d["shade"] in ("real", "clean", "cel", "flat"), "shade is real, clean, cel or flat"
    NOW.clear(); NOW.update(d); _mem.clear()
    drawn = d["shade"] in ("cel", "flat")
    photo.look(warmth=d["warmth"], contrast=d["contrast"], sat=d["sat"], grain=d["grain"], fringe=d["fringe"], vignette=d["vignette"],
               glare=d["glare"], halo=d["halo"], detail=d["detail"], samples=d["samples"] or (12 if drawn else None))
    photo.CAM["meter"] = {"real": 0.0, "clean": 0.7, "cel": 0.9, "flat": 0.0}[d["shade"]]       # LIGHT_CHECK: bright worlds are exposed brighter
    if d["shade"] != "real":
        render.SURFACE.update(tone=0.0, rough=0.03 if d["shade"] == "clean" else 0.0, wear=0.0, bevel=0.0)
        kit.CHAMFER = d["shade"] == "clean"
    if d["shade"] == "flat":                                # colours exactly as given: nothing to trace but the edges
        bpy.context.scene.cycles.samples = 11; bpy.context.scene.cycles.max_bounces = 2
    lib = d["library"] or {"real": dict(sat=1.0, val=1.0, relief=1.0), "clean": dict(sat=1.2, val=1.1, relief=0.35, painted=True),
                           "cel": dict(sat=1.25, val=1.15, relief=0.0, painted=True), "flat": dict(sat=1.2, val=1.7, relief=0.0, painted=True)}[d["shade"]]
    L.TREAT.update(dict(sat=1.0, val=1.0, relief=1.0), **lib); L.PAINTED = bool(lib.get("painted"))
    EXPECT.update(luma=d["luma"], white=d["white"], black=d["black"])
    film.SET_NEED[os.path.basename(os.path.normpath(os.environ.get("STYLE_DIR", ""))) or "default"] = d["dressed"]
    _mem["name"] = {"start": start if isinstance(start, str) else "own", **{k: v for k, v in change.items() if not callable(v)}}
    air, grade, tone, finish, ripen = render.AIR, render.GRADE, render.TONE, render.FINISH, render.RIPEN

    def through_air(lin, S, f):
        return lin if d["shade"] == "flat" else air(lin, S, f)

    def to_picture(lin, S):
        return _plain(lin, S) if d["shade"] == "flat" else tone(lin, S)

    def on_picture(a):
        a = grade(a); rgb = a[..., :3]
        rgb = _colour(rgb, d)
        if d["line"]:
            rgb = _lines(rgb, _mem["guide"], d)
        if d["dream"]:
            b = photo._soft(rgb, rgb.shape[1] * 0.02)
            rgb = 1 - (1 - rgb) * (1 - np.clip(b - 0.25, 0, 1) * d["dream"] * 0.9)
        if d["picture"]:
            rgb = np.asarray(d["picture"](np.clip(rgb, 0, 1).astype(np.float32), _mem.get("frame", 1)), np.float32)
        if d["pixels"]:
            rgb = _fat(rgb, d["pixels"])
        if d["rough"] and not d["rough_text"]:
            rgb = _worn(rgb, d["rough"])
        out = a.copy(); out[..., :3] = np.clip(rgb, 0, 1)
        return out

    def at_the_end(a, f):
        a = finish(a, f) if d["grain"] else a
        if d["rough"] and d["rough_text"]:
            a = a.copy(); a[..., :3] = _worn(a[..., :3], d["rough"])
        return a

    def material(m):
        if d["shade"] in ("real", "clean"):
            ripen(m)
        if d["shade"] == "clean":
            _polish(m)
        elif drawn:
            _drawn(m, d["shade"])

    render.AIR, render.TONE, render.GRADE, render.FINISH, render.RIPEN = through_air, to_picture, on_picture, at_the_end, material
    if not hasattr(render, "_set_once"):
        render._set_once = render._set
    render._set = _held
    cam = dict(handheld=d["handheld"], depth=d["depth"], energy=d["energy"], eyelight=0.0 if d["shade"] == "flat" else d["eyelight"])
    if d["lens"]:
        cam["lens"] = tuple(d["lens"])
    print("LOOK " + (start if isinstance(start, str) else "own") + "".join(f" {k}={v}" for k, v in change.items() if not callable(v)), flush=True)
    return cam


def ready(D):
    """After D.finish(): tells the look where the cuts are (a held drawing never hangs over a cut), and notes the look in
    film.json, so results can later be compared by look."""
    _mem["cuts"] = sorted({s.f0 for s in D.shots})
    try:
        with open("film.json") as fh:
            plan = json.load(fh)
        with open("film.json", "w") as fh:
            json.dump({**plan, "look": _mem["name"]}, fh, indent=1, default=str)
    except (OSError, ValueError):
        pass


def borrow(style):
    """Another style's own tools, e.g. borrow("inked-cutout") then `import cutout`, or borrow("retro-tv") then
    `import tv`. This style's kit, render and typography stay in charge."""
    p = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", style, "scripts"))
    assert os.path.isdir(p), f"no style {style!r}"
    if p not in sys.path:
        sys.path.append(p)


def card(image, loc, width, name="card", stand=True, lit=False, rz=0.0):
    """A picture standing in the scene (2D drawn things in a 3D place, painted backdrops, layers of a 2D world).
    image: a PIL picture with transparency, or a path in the repo. loc: the middle of its bottom edge. stand=False lays it on the
    ground. lit: takes the place's light; otherwise it shows exactly as drawn. Returns the object."""
    if not isinstance(image, (str, os.PathLike)):
        import hashlib, tempfile
        b = io.BytesIO(); image.convert("RGBA").save(b, "PNG")
        path = os.path.join(tempfile.gettempdir(), f"adapt_{hashlib.sha1(b.getvalue()).hexdigest()[:16]}.png")
        if not os.path.exists(path):
            open(path, "wb").write(b.getvalue())
        image = path
    img = bpy.data.images.load(str(image), check_existing=True); w, h = img.size; H = width * h / w
    me = bpy.data.meshes.new(name); up = (lambda v: (0, v)) if stand else (lambda v: (v, 0))
    me.from_pydata([(sx * width / 2, *up(v)) for sx, v in ((-1, 0), (1, 0), (1, H), (-1, H))], [], [(0, 1, 2, 3)])
    uv = me.uv_layers.new(name="UVMap")
    for lp, c in zip(uv.data, ((0, 0), (1, 0), (1, 1), (0, 1))):
        lp.uv = c
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); o.location = loc; o.rotation_euler.z = rz
    m = bpy.data.materials.new(f"card_{name}"); m.use_nodes = True; m["adapt_done"] = 0 if lit else 1; nt = m.node_tree; C = nt.links.new
    m["rxt_up"] = 1; t = nt.nodes.new("ShaderNodeTexImage"); t.image = img; t.extension = "CLIP"; b = nt.nodes["Principled BSDF"]
    out = nt.nodes["Material Output"]
    if lit:
        C(t.outputs["Color"], b.inputs["Base Color"]); C(t.outputs["Alpha"], b.inputs["Alpha"]); b.inputs["Roughness"].default_value = 0.9
    else:
        em, tr, mx = nt.nodes.new("ShaderNodeEmission"), nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
        C(t.outputs["Color"], em.inputs["Color"]); C(t.outputs["Alpha"], mx.inputs[0]); C(tr.outputs[0], mx.inputs[1]); C(em.outputs[0], mx.inputs[2]); C(mx.outputs[0], out.inputs["Surface"])
        kit.no_light_sampling(m)
    me.materials.append(m)
    return o


def backdrop(col="FFFFFF", top=None, strength=1.0, light=None):
    """The sky of a drawn or empty world: one colour, or a gradient from col (horizon) to top. After photo.light it only changes
    what the lens sees, and sun and sky go on lighting the place as before; on its own it is also the light (light= how strongly)."""
    S = bpy.context.scene; w = S.world; lit = None
    if w is not None and "photo_sun" in w:
        lit = next(n for n in w.node_tree.nodes if n.type == "BACKGROUND"); w["photo_haze"] = float(w["photo_haze"]) * 0.5
    else:
        w = bpy.data.worlds.new("backdrop"); S.world = w; w.use_nodes = True; w.node_tree.nodes.clear(); w["photo_haze"] = 0.0
    nt = w.node_tree; N, C = nt.nodes, nt.links.new
    tc, sp, rp = N.new("ShaderNodeTexCoord"), N.new("ShaderNodeSeparateXYZ"), N.new("ShaderNodeValToRGB"); C(tc.outputs["Generated"], sp.inputs[0]); C(sp.outputs["Z"], rp.inputs[0])
    e = rp.color_ramp.elements; e[0].position, e[0].color = 0.0, kit.rgb(col); e[1].position, e[1].color = 0.55, kit.rgb(top or col)
    seen, lp, mx = N.new("ShaderNodeBackground"), N.new("ShaderNodeLightPath"), N.new("ShaderNodeMixShader")
    k = strength * (2.0 ** 0.6 if lit else 1.0); C(rp.outputs[0], seen.inputs[0]); seen.inputs[1].default_value = k
    if lit is None:
        lit = N.new("ShaderNodeBackground"); C(rp.outputs[0], lit.inputs[0]); lit.inputs[1].default_value = strength if light is None else light
    o = next((n for n in N if n.type == "OUTPUT_WORLD"), None) or N.new("ShaderNodeOutputWorld")
    C(lp.outputs["Is Camera Ray"], mx.inputs[0]); C(lit.outputs[0], mx.inputs[1]); C(seen.outputs[0], mx.inputs[2]); C(mx.outputs[0], o.inputs[0])
    w["photo_hor"] = [v * k for v in kit.rgb(col)[:3]]
    return w


# ---------------------------------------------------------------- the picture
def _held(main, f, outdir):
    """Drawn rhythm: the set holds each drawing for a few frames, always starting afresh on a cut. A repeated drawing is not rendered again."""
    n = max(1, round(30 / NOW.get("fps", 30)))
    cut = max([c for c in _mem.get("cuts", (1,)) if c <= f] or [1]); g = cut + (f - cut) // n * n
    blend = bool(render.MIX and render.MIX(f))
    if n > 1 and not blend and _mem.get("last", (None,))[0] == g:
        return _mem["last"][1].copy()
    _mem["frame"] = f if blend else g
    if NOW.get("line"):
        _mem["guide"] = _guide(main, f if blend else g, outdir)
    a = render._set_once(main, f if blend else g, outdir)
    if n > 1 and not blend:
        _mem["last"] = (g, a.copy())
    return a


def _srgb(x):
    return np.where(x <= 0.0031308, x * 12.92, 1.055 * np.maximum(x, 1e-6) ** (1 / 2.4) - 0.055)


def _plain(lin, S):
    """A colour painted FF7A00 leaves the camera as FF7A00."""
    rgb = _srgb(np.clip(lin[..., :3] * 2.0 ** S.view_settings.exposure, 0, 1)); y = (rgb @ np.array([0.2126, 0.7152, 0.0722], np.float32))[..., None]
    return np.dstack([np.clip(y + (rgb - y) * NOW["sat"], 0, 1), np.ones(rgb.shape[:2], np.float32)]).astype(np.float32)


def _hex(h):
    return np.array([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)], np.float32)


def _colour(rgb, d):
    y = (rgb @ np.array([0.2126, 0.7152, 0.0722], np.float32))[..., None]
    if d["duo"]:
        a, b = (_hex(c) for c in d["duo"])
        return a + (b - a) * y
    for c, w in ((d["shadows"], (1 - y) ** 2), (d["lights"], y ** 2)):
        if c:
            t = _hex(c); t = t / max(1e-3, float(t @ np.array([0.2126, 0.7152, 0.0722], np.float32)))       # the cast keeps the brightness
            rgb = rgb * (1 - w * d["tint"]) + (0.75 * y * t + 0.25 * rgb * t) * w * d["tint"]
    return rgb


def _guide(S, f, outdir):
    """Exact depth and surface direction of every pixel (one ray through its middle, no light): what the lines are drawn from.
    The picture's own depth is taken at random points inside each pixel, which would draw grain on every floor."""
    c, r, st = S.cycles, S.render, S.render.image_settings; path = os.path.join(outdir, f"_guide{f}.exr")
    g = bpy.data.node_groups.get("adapt_guide")
    if g is None:
        v = S.view_layers[0]; v.use_pass_z = v.use_pass_normal = True; g = bpy.data.node_groups.new("adapt_guide", "CompositorNodeTree")
        g.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor"); n = g.nodes
        l, a, o = n.new("CompositorNodeRLayers"), n.new("CompositorNodeSetAlpha"), n.new("NodeGroupOutput"); l.scene = S; a.inputs["Type"].default_value = "Replace Alpha"
        g.links.new(l.outputs["Normal"], a.inputs["Image"]); g.links.new(l.outputs["Depth"], a.inputs["Alpha"]); g.links.new(a.outputs[0], o.inputs[0])
    want = [(c, "samples", 1), (c, "use_adaptive_sampling", False), (c, "use_denoising", False), (c, "max_bounces", 0), (c, "filter_width", 0.01), (r, "use_motion_blur", False),
            (S, "compositing_node_group", g), (r, "use_compositing", True), (st, "file_format", "OPEN_EXR"), (st, "color_mode", "RGBA"), (st, "color_depth", "32")]
    old = [(o, k, getattr(o, k)) for o, k, _ in want]; dof = S.camera.data.dof.use_dof
    try:
        for o, k, v in want:
            setattr(o, k, v)
        S.frame_set(f); S.camera.data.dof.use_dof = False
        render._render(S, f, path)
        a = render._pixels(path, packed=True)
    finally:
        for o, k, v in old:
            setattr(o, k, v)
        S.camera.data.dof.use_dof = dof
        if os.path.exists(path):
            os.remove(path)
    a[..., 3] = np.minimum(np.nan_to_num(a[..., 3], nan=photo.FAR, posinf=photo.FAR), photo.FAR)
    return a


def _lines(rgb, guide, d):
    """Drawn lines: outlines where depth jumps, folds and corners where the surface turns. On a flat surface 1/depth runs
    straight, whatever its angle, so its second difference is zero and only true edges are left."""
    px = d["line"] * rgb.shape[1] / 1080; z, n = guide[..., 3], guide[..., :3]; q = 1.0 / np.maximum(z, 0.05); r = max(1, round(px / 2)); h, w = q.shape
    p = np.pad(q, r, mode="edge")
    bend = np.maximum(np.abs(p[r:r + h, :w] + p[r:r + h, 2 * r:] - 2 * q), np.abs(p[:h, r:r + w] + p[2 * r:, r:r + w] - 2 * q)) / q
    k = np.clip((bend - 0.02) / 0.02, 0, 1)
    if d["line_detail"]:
        m = np.pad(n, ((1, 1), (1, 1), (0, 0)), mode="edge"); turn = np.maximum(np.abs(m[1:-1, 2:] - m[1:-1, :-2]).sum(-1), np.abs(m[2:, 1:-1] - m[:-2, 1:-1]).sum(-1))
        k = np.maximum(k, np.clip((turn - (1.25 - 0.95 * d["line_detail"])) / 0.25, 0, 1) * (0.4 + 0.5 * d["line_detail"]))
    k = render._box(k[..., None].astype(np.float32), 1, 1)
    k = np.clip(k * 1.35, 0, 1) * np.clip(1.15 - z / 120.0, 0.12, 1)[..., None]                    # far lines fade, as an artist would
    return rgb * (1 - k) + _hex(d["line_col"]) * k


def _fat(rgb, across):
    from PIL import Image
    h, w = rgb.shape[:2]; im = Image.fromarray((np.clip(rgb, 0, 1) * 255).astype(np.uint8)); s = (across, round(across * h / w))
    im = im.resize(s, Image.BOX).quantize(48, dither=Image.Dither.NONE).convert("RGB").resize((w, h), Image.NEAREST)
    return np.asarray(im, np.float32) / 255


def _worn(rgb, k):
    """Saved, sent and screenshotted again: soft, sharpened, blocky."""
    from PIL import Image, ImageFilter
    h, w = rgb.shape[:2]; im = Image.fromarray((np.clip(rgb[::-1], 0, 1) * 255).astype(np.uint8)); f = 1 - 0.62 * k
    im = im.resize((int(w * f), int(h * f)), Image.BILINEAR).filter(ImageFilter.UnsharpMask(2, int(60 + 160 * k), 2))
    for _ in range(1 + round(2 * k)):
        b = io.BytesIO(); im.save(b, "JPEG", quality=int(82 - 66 * k)); im = Image.open(io.BytesIO(b.getvalue())).convert("RGB")
    return np.asarray(im.resize((w, h), Image.BILINEAR), np.float32)[::-1] / 255


# ---------------------------------------------------------------- materials
def _polish(m):
    """Spotless plastic, clay and paint: soft light passes a little way into the surface, edges stay smooth."""
    nt = m.node_tree; b = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if b is None or m.get("adapt_done") or m.name.startswith(("face_", "buddy_", "card_")):
        return
    m["adapt_done"] = 1
    if b.inputs["Metallic"].default_value < 0.5 and not b.inputs["Alpha"].is_linked and b.inputs["Transmission Weight"].default_value < 0.1:
        b.inputs["Coat Weight"].default_value = max(b.inputs["Coat Weight"].default_value, 0.12)
        b.inputs["Coat Roughness"].default_value = 0.35


def _drawn(m, shade):
    """cel: one light tone and one shadow tone. flat: just the colour. Lamps, glass and see-through leaves stay what they are."""
    if m.get("adapt_done") or m.name.startswith(("ov_", "glow_", "film_", "card_")):
        return
    m["adapt_done"] = 1; m["rxt_up"] = 1; nt = m.node_tree; N, C = nt.nodes, nt.links.new
    b = next((n for n in N if n.type == "BSDF_PRINCIPLED"), None); out = next((n for n in N if n.type == "OUTPUT_MATERIAL"), None)
    if b is None or out is None or b.inputs["Transmission Weight"].default_value > 0.4:
        return
    es = b.inputs["Emission Strength"]
    if es.is_linked or es.default_value > 0.5:
        return
    if shade == "cel":
        s = N.new("ShaderNodeBsdfToon"); s.inputs["Size"].default_value = 0.78; s.inputs["Smooth"].default_value = 0.04
    else:
        s = N.new("ShaderNodeEmission")
    src = next((l.from_socket for l in nt.links if l.to_socket == b.inputs["Base Color"]), None)
    if src:
        C(src, s.inputs["Color"])
    else:
        s.inputs["Color"].default_value = b.inputs["Base Color"].default_value
    top, al = s.outputs[0], next((l.from_socket for l in nt.links if l.to_socket == b.inputs["Alpha"]), None)
    if al:
        mx, tr = N.new("ShaderNodeMixShader"), N.new("ShaderNodeBsdfTransparent"); C(al, mx.inputs[0]); C(tr.outputs[0], mx.inputs[1]); C(top, mx.inputs[2]); top = mx.outputs[0]
    C(top, out.inputs["Surface"])
    if shade == "flat":
        kit.no_light_sampling(m)
