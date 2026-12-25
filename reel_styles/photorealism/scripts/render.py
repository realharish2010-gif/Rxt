"""Render settings + two-layer frame renderer (set, then text, composited with numpy).

The set renders in scene-linear light (half-float EXR), so the light passes can work with real
energy: a bloom that only real light sources and hot reflections cross, before the view
transform (AgX + the style's look + the place's exposure) turns it into a picture. The style's
GRADE and the film helper's FX then run at render size; the set is upscaled to the final 1080x1920
with Lanczos and the text, rendered natively at 1080x1920, goes on top. FINISH (grain, the CRT)
runs on the finished full-size frame.

At render time `upgrade()` also lifts every material in the scene (whoever wrote it): fine
roughness and tone variation so no surface looks like flat plastic, rounded edge highlights from
the Bevel shader on hard surfaces, and an aerial-perspective haze by camera distance that takes
the colour of the current place's sky. Each style tunes these in its look() (SURFACE, ATMOS, BLOOM).
"""
import os, sys, time, argparse
import bpy
import numpy as np

OUT = (1080, 1920)          # the final frame; the set renders at RES and is upscaled to this
# "premium" (reels.py setting blender_quality): native 1080x1920 set, twice the samples, path
# guiding and bevelled edge highlights. Measured about 5x the render time of "standard" (measured).
PREMIUM = os.environ.get("RXT_QUALITY", "standard") == "premium"

def setup(frames=600, samples=16, res=(810, 1440)):
    S = bpy.context.scene
    S.frame_start, S.frame_end = 1, frames
    r = S.render
    r.engine = "CYCLES"; r.resolution_x, r.resolution_y = res; r.fps = 30
    if PREMIUM:                                 # the set renders at the full 1080x1920 too (no upscale)
        r.resolution_x, r.resolution_y = OUT
    r.image_settings.file_format = "PNG"; r.image_settings.color_mode = "RGBA"
    r.use_motion_blur = True; r.motion_blur_shutter = 0.35
    r.use_persistent_data = True
    c = S.cycles
    c.device = "CPU"; c.samples = samples; c.use_adaptive_sampling = True; c.adaptive_threshold = 0.03
    c.use_denoising = True; c.denoiser = "OPENIMAGEDENOISE"
    c.denoising_input_passes = "RGB_ALBEDO_NORMAL"; c.denoising_prefilter = "ACCURATE"; c.denoising_quality = "HIGH"
    c.max_bounces = 6; c.diffuse_bounces = 3; c.glossy_bounces = 3
    c.caustics_reflective = c.caustics_refractive = False
    c.sample_clamp_indirect = 8.0; c.seed = 0
    c.use_light_tree = True
    S.view_settings.view_transform = "AgX"
    S.view_settings.look = "AgX - Medium High Contrast"
    return S

# ---------------------------------------------------------------- quality (applied at render time)

# Each style's look() may change these. Values are what the style is allowed, not a redesign:
# SURFACE  bevel: edge radius in metres (0 = keep edges razor sharp)
#          rough: +- roughness variation; tone: +- brightness variation of plain colours
# ATMOS    amount: how far distant things fade into the place's sky colour (0 = off)
#          start/scale: metres before haze begins / distance over which it builds
# BLOOM    strength of the energy bloom; threshold in scene-linear light (1.0 = a white wall in
#          full light does not bloom; lamps, neon, the sun and their reflections do)
SURFACE = dict(bevel=0.0, rough=0.08, tone=0.08, wear=1.0)
ATMOS = dict(amount=0.0, start=9.0, scale=70.0)
BLOOM = dict(strength=0.10, threshold=1.2, tint=(1.0, 0.92, 0.82))
# Tuned per style (the style folder's name), so each keeps its own look. Aerial haze only where
# the places are big outdoor views (it costs ~10% render time, and rooms and studios gain nothing).
PROFILES = {
    "cinematic-real": dict(),
    "coin-noir": dict(BLOOM=dict(strength=0.12, threshold=1.1, tint=(1.0, 0.97, 0.92))),
    "coin-city": dict(SURFACE=dict(rough=0.08, tone=0.06), ATMOS=dict(amount=0.3, start=25.0, scale=120.0),
                      BLOOM=dict(strength=0.16, threshold=1.0, tint=(1.0, 0.9, 0.95))),
    "retro-tv": dict(SURFACE=dict(rough=0.06, tone=0.04), BLOOM=dict(strength=0.14, threshold=1.0, tint=(1.0, 0.9, 0.85))),
    # clean painterly miniatures: soft colour variation only (no wear, grime or scratches), a
    # medium-strong wide bloom on practicals and bright sky, aerial haze on the deep exteriors
    "inked-cutout": dict(SURFACE=dict(rough=0.05, tone=0.05, wear=0.0), ATMOS=dict(amount=0.35, start=12.0, scale=90.0),
                         BLOOM=dict(strength=0.2, threshold=0.95, tint=(1.0, 0.94, 0.82))),
}


def _profile():
    name = os.path.basename(os.path.normpath(os.environ.get("STYLE_DIR", ""))).removesuffix("-cartoon")
    for k, v in PROFILES.get(name, {}).items():
        globals()[k].update(v)

GUIDING = False         # path guiding (CPU): measured +20% time for no visible gain at our sample count


def quality(S):
    """Raise the light transport to the floor every style gets (looks may have lowered it for speed)."""
    c = S.cycles
    c.diffuse_bounces = max(c.diffuse_bounces, 4); c.glossy_bounces = max(c.glossy_bounces, 3)
    c.transmission_bounces = max(c.transmission_bounces, 8); c.transparent_max_bounces = max(c.transparent_max_bounces, 8)
    c.volume_bounces = max(c.volume_bounces, 1)
    c.max_bounces = max(c.max_bounces, 8)
    c.sample_clamp_indirect = max(c.sample_clamp_indirect, 10.0)
    c.blur_glossy = 0.5                       # sharper reflections, still no glossy fireflies
    if GUIDING:
        c.use_guiding = True; c.use_surface_guiding = True; c.use_volume_guiding = True
        c.use_deterministic_guiding = True    # same picture on every render machine


def _skip(m):
    n = m.name
    return (not m.use_nodes or n.startswith(("ov_", "face_", "glow_", "haze", "steam", "rxt_up"))
            or m.get("rxt_up"))


def _socket_link(nt, sock):
    return next((l for l in nt.links if l.to_socket == sock), None)


def _surface(m, nt, b):
    """Roughness and tone variation (+ optional bevelled edge highlights) on one Principled BSDF.
    One cheap noise drives both, so it costs about a second a frame."""
    L = nt.links.new
    sv = SURFACE
    want_r = sv["rough"] and not b.inputs["Roughness"].is_linked
    want_t = sv["tone"] and not b.inputs["Base Color"].is_linked
    if want_r or want_t:
        tc = nt.nodes.new("ShaderNodeTexCoord")
        n = nt.nodes.new("ShaderNodeTexNoise"); n.inputs["Scale"].default_value = 1.6
        n.inputs["Detail"].default_value = 2.0; n.inputs["Roughness"].default_value = 0.6
        L(tc.outputs["Object"], n.inputs["Vector"])
    if want_r:
        r0 = b.inputs["Roughness"].default_value
        mr = nt.nodes.new("ShaderNodeMapRange"); mr.clamp = True
        k = sv["rough"] * (0.6 if r0 < 0.15 else 1.0)     # keep mirrors (puddles, glass) mirrors
        mr.inputs["From Min"].default_value = 0.3; mr.inputs["From Max"].default_value = 0.7
        mr.inputs["To Min"].default_value = max(0.0, r0 - k); mr.inputs["To Max"].default_value = min(1.0, r0 + k)
        L(n.outputs["Fac"], mr.inputs["Value"]); L(mr.outputs["Result"], b.inputs["Roughness"])
    if want_t:
        mr = nt.nodes.new("ShaderNodeMapRange"); mr.clamp = True
        mr.inputs["From Min"].default_value = 0.3; mr.inputs["From Max"].default_value = 0.7
        mr.inputs["To Min"].default_value = 1 - sv["tone"]; mr.inputs["To Max"].default_value = 1 + sv["tone"] * 0.6
        L(n.outputs["Fac"], mr.inputs["Value"])
        col = list(b.inputs["Base Color"].default_value)
        mul = nt.nodes.new("ShaderNodeVectorMath"); mul.operation = "SCALE"
        mul.inputs[0].default_value = col[:3]
        L(mr.outputs["Result"], mul.inputs["Scale"]); L(mul.outputs["Vector"], b.inputs["Base Color"])
    if sv["bevel"]:
        bv = nt.nodes.new("ShaderNodeBevel"); bv.samples = 2; bv.inputs["Radius"].default_value = sv["bevel"]
        # bump chains keep working: the bevelled normal goes in at the start of the chain
        tail = _chain_start(nt, b)
        if not tail.is_linked:
            L(bv.outputs["Normal"], tail)


def _chain_start(nt, b):
    """The Normal input at the start of a material's bump chain (where a new detail goes in)."""
    tail = b.inputs["Normal"]
    while True:
        l = _socket_link(nt, tail)
        if not l or l.from_node.type != "BUMP":
            return tail
        tail = l.from_node.inputs["Normal"]


def _wear(m, nt, b):
    """Real metal is never factory-perfect: fine directional scratches (brushed, handled) in the
    normal and a matching streak of duller roughness, so highlights stretch and break up instead
    of sliding over chrome. Metals only (Metallic >= 0.5); one stretched noise, ~no render cost."""
    w = SURFACE.get("wear", 0)
    if not w or b.inputs["Metallic"].is_linked or b.inputs["Metallic"].default_value < 0.5:
        return
    tail = _chain_start(nt, b)
    if tail.is_linked:
        return
    L = nt.links.new
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (3.0, 3.0, 160.0)
    L(tc.outputs["Object"], mp.inputs["Vector"])
    n = nt.nodes.new("ShaderNodeTexNoise"); n.inputs["Scale"].default_value = 4.0
    n.inputs["Detail"].default_value = 1.0; L(mp.outputs["Vector"], n.inputs["Vector"])
    bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.06 * w
    bp.inputs["Distance"].default_value = 0.002
    L(n.outputs["Fac"], bp.inputs["Height"]); L(bp.outputs["Normal"], tail)
    r = b.inputs["Roughness"]
    if not r.is_linked:
        r0 = r.default_value
        mr = nt.nodes.new("ShaderNodeMapRange"); mr.clamp = True
        mr.inputs["From Min"].default_value = 0.45; mr.inputs["From Max"].default_value = 0.65
        mr.inputs["To Min"].default_value = r0; mr.inputs["To Max"].default_value = min(1.0, r0 + 0.12 * w)
        L(n.outputs["Fac"], mr.inputs["Value"]); L(mr.outputs["Result"], r)


def _fog_group():
    """Aerial perspective: mixes the surface towards the place's sky colour by camera distance.
    Colour and amount come from the current world's custom properties (rxt_fog, rxt_fog_amount),
    so each place gets its own; a world without them gets no haze. Camera rays only."""
    if "rxt_up_fog" in bpy.data.node_groups:
        return bpy.data.node_groups["rxt_up_fog"]
    g = bpy.data.node_groups.new("rxt_up_fog", "ShaderNodeTree")
    g.interface.new_socket("Shader", in_out="INPUT", socket_type="NodeSocketShader")
    g.interface.new_socket("Shader", in_out="OUTPUT", socket_type="NodeSocketShader")
    N, L = g.nodes, g.links.new
    gi, go = N.new("NodeGroupInput"), N.new("NodeGroupOutput")
    cam = N.new("ShaderNodeCameraData")
    a = ATMOS
    d = N.new("ShaderNodeMath"); d.operation = "SUBTRACT"; d.inputs[1].default_value = a["start"]
    L(cam.outputs["View Distance"], d.inputs[0])
    d2 = N.new("ShaderNodeMath"); d2.operation = "MAXIMUM"; d2.inputs[1].default_value = 0.0; L(d.outputs[0], d2.inputs[0])
    e = N.new("ShaderNodeMath"); e.operation = "MULTIPLY"; e.inputs[1].default_value = -1.0 / a["scale"]; L(d2.outputs[0], e.inputs[0])
    ex = N.new("ShaderNodeMath"); ex.operation = "EXPONENT"; L(e.outputs[0], ex.inputs[0])
    fog = N.new("ShaderNodeMath"); fog.operation = "SUBTRACT"; fog.inputs[0].default_value = 1.0; L(ex.outputs[0], fog.inputs[1])
    amt = N.new("ShaderNodeAttribute"); amt.attribute_type = "VIEW_LAYER"; amt.attribute_name = "rxt_fog_amount"
    col = N.new("ShaderNodeAttribute"); col.attribute_type = "VIEW_LAYER"; col.attribute_name = "rxt_fog"
    lp = N.new("ShaderNodeLightPath")
    f1 = N.new("ShaderNodeMath"); f1.operation = "MULTIPLY"; L(fog.outputs[0], f1.inputs[0]); L(amt.outputs["Fac"], f1.inputs[1])
    f2 = N.new("ShaderNodeMath"); f2.operation = "MULTIPLY"; L(f1.outputs[0], f2.inputs[0]); L(lp.outputs["Is Camera Ray"], f2.inputs[1])
    em = N.new("ShaderNodeEmission"); L(col.outputs["Color"], em.inputs["Color"])
    mix = N.new("ShaderNodeMixShader")
    L(f2.outputs[0], mix.inputs["Fac"]); L(gi.outputs[0], mix.inputs[1]); L(em.outputs[0], mix.inputs[2])
    L(mix.outputs[0], go.inputs[0])
    return g


def _fog(nt):
    out = next((n for n in nt.nodes if n.type == "OUTPUT_MATERIAL" and n.is_active_output), None) \
        or next((n for n in nt.nodes if n.type == "OUTPUT_MATERIAL"), None)
    if out is None:
        return
    l = _socket_link(nt, out.inputs["Surface"])
    if not l:
        return
    gn = nt.nodes.new("ShaderNodeGroup"); gn.node_tree = _fog_group()
    src = l.from_socket
    nt.links.remove(l)
    nt.links.new(src, gn.inputs[0]); nt.links.new(gn.outputs[0], out.inputs["Surface"])


def fog_world(world, col, weight=1.0):
    """Give a place's world its aerial-perspective colour (linear RGB) and a weight (1 = the
    style's ATMOS amount, 0 = no haze in this place, e.g. a small room)."""
    world["rxt_fog"] = [float(v) for v in col[:3]]
    world["rxt_fog_weight"] = float(weight)


def _distance(S):
    """Puts the depth in front of the lens (metres) in the set's fourth channel."""
    v = S.view_layers[0]; v.use_pass_z = True; v.pass_alpha_threshold = 0.5
    g = bpy.data.node_groups.new("rxt_distance", "CompositorNodeTree"); S.compositing_node_group = g
    S.render.use_compositing = True; S.render.compositor_device = "CPU"
    g.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor")
    r = g.nodes.new("CompositorNodeRLayers"); r.scene = S; a = g.nodes.new("CompositorNodeSetAlpha"); o = g.nodes.new("NodeGroupOutput")
    a.inputs["Type"].default_value = "Replace Alpha"
    g.links.new(r.outputs["Image"], a.inputs["Image"]); g.links.new(r.outputs["Depth"], a.inputs["Alpha"]); g.links.new(a.outputs[0], o.inputs[0])


def upgrade(S):
    """Lift every material of the set once, just before the first frame renders."""
    global GUIDING
    _profile()
    if PREMIUM:
        GUIDING = True; SURFACE["bevel"] = 0.012; S.cycles.samples = S.cycles.samples * 2
    for k in os.environ.get("RXT_OFF", "").split(","):     # for measuring: RXT_OFF=guiding,bevel,rough,tone,wear,atmos,bloom
        if k == "guiding": GUIDING = False
        if k in ("bevel", "rough", "tone", "wear"): SURFACE[k] = 0
        if k == "atmos": ATMOS["amount"] = 0
        if k == "bloom": BLOOM["strength"] = 0
    quality(S)
    if DIST:
        _distance(S)
    if RIPEN:
        for m in list(bpy.data.materials):
            if m.use_nodes and m.node_tree:
                RIPEN(m)
    for m in list(bpy.data.materials):
        if _skip(m):
            continue
        nt = m.node_tree
        for b in [n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"]:
            if b.inputs["Emission Strength"].default_value > 2 and not b.inputs["Emission Strength"].is_linked:
                continue                        # a lamp or a lit sign: leave it as it is
            _wear(m, nt, b)                     # before _surface: its streaks own the roughness
            _surface(m, nt, b)
        if ATMOS["amount"] > 0:
            _fog(nt)
        m["rxt_up"] = 1
    if ATMOS["amount"] > 0:
        for w in bpy.data.worlds:               # worlds made with kit.night_sky carry their horizon colour
            if "rxt_fog" in w:
                w["rxt_fog_amount"] = ATMOS["amount"] * float(w.get("rxt_fog_weight", 1.0))

# ---------------------------------------------------------------- image helpers

def _pixels(path, raw=False, packed=False):
    img = bpy.data.images.load(path)
    if packed:                      # the fourth channel is a measurement, not transparency
        img.alpha_mode = "CHANNEL_PACKED"
    if raw:                         # a 16-bit PNG loads as float and would be linearised: keep the stored values
        img.colorspace_settings.name = "Non-Color"
    w, h = img.size
    a = np.empty(w * h * 4, np.float32); img.pixels.foreach_get(a)
    bpy.data.images.remove(img)
    return a.reshape(h, w, 4)

def _save(a, path):
    h, w, _ = a.shape
    img = bpy.data.images.new("out", w, h, alpha=True)
    img.pixels.foreach_set(a.ravel()); img.filepath_raw = path; img.file_format = "PNG"; img.save()
    bpy.data.images.remove(img)

def _render(scene, frame, path):
    scene.frame_set(frame); scene.render.filepath = path
    bpy.ops.render.render(write_still=True, scene=scene.name)

def _blur(a, radius):
    from PIL import Image, ImageFilter
    im = Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8), "L").filter(ImageFilter.GaussianBlur(radius))
    return np.asarray(im, np.float32) / 255

def _box(a, r, passes=3):
    """Separable box blur (three passes ~ gaussian) on an (h, w, c) float array."""
    r = int(r)
    if r < 1:
        return a
    out = a
    for ax in (0, 1):
        for _ in range(passes):
            c = np.cumsum(np.pad(out, [(r + 1, r) if k == ax else (0, 0) for k in range(out.ndim)], mode="edge"), axis=ax)
            n = out.shape[ax]
            out = (np.take(c, np.arange(2 * r + 1, 2 * r + 1 + n), axis=ax) - np.take(c, np.arange(0, n), axis=ax)) / (2 * r + 1)
    return out

def bloom(lin, exposure=0.0):
    """Energy bloom in scene-linear light: only light above the threshold (after the place's
    exposure) spreads, in three widths, the way a real lens scatters a hot source."""
    s = BLOOM["strength"]
    if s <= 0:
        return lin
    h, w = lin.shape[:2]
    k = 2.0 ** exposure
    q = lin[::4, ::4, :3] * k
    hot = np.clip(q - BLOOM["threshold"], 0, 24.0)
    if hot.max() <= 0:
        return lin
    acc = _box(hot, w / 4 * 0.008) * 0.5 + _box(hot, w / 4 * 0.03) * 0.3 + _box(hot, w / 4 * 0.09) * 0.2
    up = np.repeat(np.repeat(acc, 4, axis=0), 4, axis=1)[:h, :w]
    up = _box(up, 2, 1)                       # smooth the quarter-size steps
    out = lin.copy()
    out[..., :3] += up * (s / k) * np.array(BLOOM["tint"], np.float32)
    return out

def _tonemap(S, lin, path):
    """Scene-linear -> the picture, through the scene's own view transform, look and exposure."""
    h, w = lin.shape[:2]
    img = bpy.data.images.new("rxt_lin", w, h, alpha=True, float_buffer=True)
    img.colorspace_settings.name = "Linear Rec.709"
    img.pixels.foreach_set(lin.ravel())
    st = S.render.image_settings
    fmt = st.file_format
    st.file_format = "PNG"; st.color_mode = "RGBA"; st.color_depth = "16"
    try:
        img.save_render(path, scene=S)
    finally:
        st.file_format = fmt
    bpy.data.images.remove(img)
    return _pixels(path, raw=True)

def upscale(a, size):
    """Lanczos to the final size, per channel in float (no 8-bit step)."""
    from PIL import Image
    h, w = a.shape[:2]
    if (w, h) == tuple(size):
        return a
    out = np.empty((size[1], size[0], a.shape[2]), np.float32)
    for c in range(a.shape[2]):
        out[..., c] = np.asarray(Image.fromarray(np.ascontiguousarray(a[..., c]), "F").resize(size, Image.LANCZOS))
    return np.clip(out, 0, 1)

def composite(base, top):
    """Text over the set with a soft dark drop shadow just below it, blurred from the text's own
    shape (pixel rows run bottom-up, as Blender stores them)."""
    h = base.shape[0]
    al = top[..., 3]
    shadow = np.clip(np.roll(_blur(al, h * 0.009), -int(h * 0.006), axis=0) * 1.15, 0, 0.8)
    out = base.copy()
    out[..., :3] *= (1 - shadow[..., None])
    a = al[..., None]
    out[..., :3] = top[..., :3] * a + out[..., :3] * (1 - a)
    out[..., 3] = 1
    return out

# Optional per-style image passes (numpy, float RGBA, rows bottom-up), set by sets.py:
# GRADE(base) runs on the set before the text goes on; FINISH(out) runs on the finished frame.
# AIR(lin, scene, frame) adds light to the set in linear light, before the bloom (sun beams in dusty air).
GRADE = None
FINISH = None
AIR = None
# TONE(lin, scene) -> the picture (0..1, display values): a style's own camera curve instead of the scene's view transform.
# DIST: metres (e.g. 600): the set also carries its depth in front of the lens in lin[..., 3] while AIR runs (DIST = sky). RIPEN(material): a style's last touch on every material, scanned ones too, before the first frame.
TONE = None
DIST = 0.0
RIPEN = None
# Shared passes on the set only (never the text), each fx(base, frame) -> base. The film helper
# (reel_helpers/cinematography) puts its camera transitions (whip smear, push blur, dip) here.
FX = []
# MIX(f) -> None, or (weight, show): on the few frames where one place blends into the next, the film
# helper's show(True) switches to the other shot, which is rendered too and mixed in by its weight.
MIX = None
MAX_SECONDS = 35        # what the self-check accepts per frame (a style's look may raise it)

_ready = set()

def _set(main, f, outdir):
    """The set alone at frame f, through the active shot: render, air, bloom, view transform, grade."""
    a, tm = os.path.join(outdir, f"_set{f}.exr"), os.path.join(outdir, f"_tm{f}.png")
    st = main.render.image_settings
    st.file_format = "OPEN_EXR"; st.color_depth = "16"; st.exr_codec = "ZIP"; st.color_mode = "RGBA"
    try:
        _render(main, f, a)
    finally:
        st.file_format = "PNG"; st.color_depth = "8"
    lin = _pixels(a, packed=DIST > 0)
    if DIST:
        lin[..., 3] = np.minimum(np.nan_to_num(lin[..., 3], nan=DIST, posinf=DIST), DIST)
    if AIR:
        lin = AIR(lin, main, f)
    if DIST:
        lin[..., 3] = 1.0
    lin = bloom(lin, main.view_settings.exposure)
    base = TONE(lin, main) if TONE else _tonemap(main, lin, tm)
    for q in (a, tm):
        if os.path.exists(q):
            os.remove(q)
    return GRADE(base) if GRADE else base

def frame(main, overlay, f, outdir):
    """Writes outdir/f_####.png at OUT size. Returns (seconds, set_pixels before transitions, text_pixels)."""
    t = time.time()
    if main.name not in _ready:
        upgrade(main); _ready.add(main.name)
    b = os.path.join(outdir, f"_txt{f}.png")
    prof = [time.time()]
    base = _set(main, f, outdir)
    m = MIX(f) if MIX else None
    if m:
        weight, show = m
        show(True)
        try:
            other = _set(main, f, outdir)
        finally:
            show(False)
        base = base * (1 - weight) + other * weight
    prof.append(time.time())
    ov = overlay.scene.render
    ov.resolution_x, ov.resolution_y = OUT; ov.resolution_percentage = 100
    _render(overlay.scene, f, b)
    top = _pixels(b)
    prof.append(time.time())
    lit = base                      # the self-check measures light before transitions dim or smear it
    for fx in FX:
        base = fx(base, f)
    base = upscale(base, OUT)
    out = composite(base, top)
    if FINISH:
        out = FINISH(out, f)
    _save(out, os.path.join(outdir, f"f_{f:04d}.png"))
    prof.append(time.time())
    if os.environ.get("RXT_PROFILE"):
        print("PROFILE set %.1f text %.1f finish %.1f" % tuple(b - a for a, b in zip(prof, prof[1:])), flush=True)
    os.remove(b)
    return (time.time() - t) / (2 if m else 1), lit, top      # per picture: a blend frame draws two

def cli():
    p = argparse.ArgumentParser()
    p.add_argument("--start", type=int, default=1); p.add_argument("--end", type=int, default=0)
    p.add_argument("--out", default="frames"); p.add_argument("--check", default="")
    p.add_argument("--samples", type=int, default=0)
    return p.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])

def lock(S):
    """Harish (2026-12-23): the bot decides camera and effects per Reel, never the visual quality. Whatever a scene
    turned down to save time, the finished video keeps the quality the style guides ask for."""
    r, c = S.render, S.cycles
    w, h = OUT if PREMIUM else (810, 1440)
    raised = []
    for o, k, v in ((r, "resolution_x", max(r.resolution_x, w)), (r, "resolution_y", max(r.resolution_y, h)),
                    (r, "resolution_percentage", max(r.resolution_percentage, 100)), (c, "samples", max(c.samples, 11)),
                    (c, "adaptive_threshold", min(c.adaptive_threshold, 0.03)), (c, "use_denoising", True),
                    (c, "denoising_prefilter", "ACCURATE"), (c, "denoising_quality", "HIGH")):
        if getattr(o, k) != v:
            raised.append(f"{k} {getattr(o, k)} -> {v}")
            setattr(o, k, v)
    if raised:
        print("QUALITY LOCK: " + ", ".join(raised), flush=True)


def run(main, overlay, args):
    out = os.path.abspath(args.out); os.makedirs(out, exist_ok=True)
    if os.environ.get("RXT_FINAL"):      # the finished video, not a preview (reels_blender.frames)
        lock(main)
    if args.samples:
        main.cycles.samples = args.samples
    if args.check:
        import check
        check.run(main, overlay, [int(x) for x in args.check.split(",")], out)
        return
    for f in range(args.start, (args.end or main.frame_end) + 1):
        sec = frame(main, overlay, f, out)[0]
        print(f"FRAME {f} {sec:.1f}s", flush=True)
