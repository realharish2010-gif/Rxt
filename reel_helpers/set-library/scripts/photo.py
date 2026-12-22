"""Photo-real mode: what makes a render look like a photograph, for ANY place.

    photo.look()                                       once, after render.setup(): camera, picture, samples
    with D.place("kitchen", ...):
        photo.light("window_shafts", side=-1)          ONE believable light for this place (LIGHTS)
        photo.air((0, 2, 1.5), (4, 5, 3), 0.05)        dusty air: the sun draws its beams in it
        photo.cloth("towel", (1, 3, 1.4), "hessian_230", "C9B79A")
        photo.cable([...]); photo.wires(...); photo.stains(...); photo.litter(...)
        photo.cover((-3, 3, 0, 12), "meadow"); photo.ivy(...); photo.road_paint(...); photo.water(...)
        photo.horizon()                                outdoors, always: nobody may see where the set ends

What separates a photo from a render, learned from reference pictures and measured: one true source whose
light really bounces (no fill lamps, nothing glows that is not a lamp), air between things that thickens with
real distance, a lens that is wide, mostly sharp and scatters a little light, surfaces with stains and age, and
far more small, crooked, ordinary things than feels necessary.
Everything is seeded and static, so every frame and machine draws the same picture.
"""
import math, random, sys
import bpy, bmesh
import numpy as np
from mathutils import Vector, Matrix, Euler, noise
from mathutils.bvhtree import BVHTree
import kit, render, film
import setlib as L

SAMPLES = 14
FAR = 600.0            # metres: how far the distance pass reaches (the sky is beyond it)
CAM = dict(warmth=0.0, sat=1.0, contrast=1.0, glare=0.035, halo=0.05, vignette=0.5, detail=0.5, mono=False, meter=0.0)      # meter: how much brighter than usual a style likes its pictures (stops), for LIGHT_CHECK


def look(exposure=0.0, warmth=0.0, contrast=1.0, sat=1.08, grain=0.006, fringe=1.0, vignette=0.5, glare=0.035, halo=0.05, detail=0.5,
         samples=None, res=(810, 1440), face=0.25, mono=False):
    """A camera, not a filter. Light bounces eight times, nothing glows that is not a lamp, and the picture then goes
    through what a real camera does to it, in order: light scattering inside the lens (glare: bright windows veil the
    dark around them), a warm halo round clipped highlights, fall-off to the corners, white balance (warmth -1..1),
    a photographic tone curve (contrast; rich colour, soft highlights), a little sharpening and local contrast
    (detail), colour fringing and fine noise. mono: black and white film where only gold keeps its colour, done in the
    materials and lamps themselves, so gold also shows where it truly would: in puddles, in steel, as a glow on a wall."""
    S = bpy.context.scene; r, c = S.render, S.cycles
    r.resolution_x, r.resolution_y = res
    S.view_settings.look = "None"; S.view_settings.exposure = exposure
    c.samples = samples or SAMPLES; c.adaptive_threshold = 0.02
    c.diffuse_bounces = 8; c.glossy_bounces = 5; c.max_bounces = 12; c.volume_bounces = 0
    c.sample_clamp_indirect = 12.0
    render.BLOOM.update(strength=0.0)                           # the lens does it (_lens)
    render.SURFACE.update(tone=0.10, rough=0.12); render.ATMOS.update(amount=0.0)      # the air is worked out from true distance (_air)
    CAM.update(warmth=warmth, sat=sat, contrast=contrast, glare=glare, halo=halo, vignette=vignette, detail=detail, mono=mono)

    def grade(a):
        rgb = a[..., :3]; h, w = rgb.shape[:2]
        if detail:                                              # what every phone and raw converter does: crisp edges, local contrast
            y = rgb @ np.array([0.2126, 0.7152, 0.0722], np.float32)
            fine = y - render._box(y[..., None], 1, 2)[..., 0]; mid = y - _soft(y, w * 0.022)
            k = detail * (0.9 * np.clip(fine, -.06, .06) + 0.22 * np.clip(mid, -.25, .25) * (4 * y * (1 - y)))
            rgb = np.clip(rgb * (1 + k / np.maximum(y, 0.04))[..., None], 0, 1)
        if fringe:                                              # red and blue focus at slightly different sizes
            z = fringe * 0.0009
            for ch, q in ((0, 1 + z), (2, 1 - z)):
                yy = np.clip(((np.arange(h) - h / 2) / q + h / 2), 0, h - 1.001); xx = np.clip(((np.arange(w) - w / 2) / q + w / 2), 0, w - 1.001)
                y0, x0 = yy.astype(int), xx.astype(int); fy, fx = (yy - y0)[:, None].astype(np.float32), (xx - x0)[None].astype(np.float32)
                p = rgb[..., ch]; t = p[y0] * (1 - fy) + p[y0 + 1] * fy
                rgb[..., ch] = t[:, x0] * (1 - fx) + t[:, x0 + 1] * fx
        out = a.copy(); out[..., :3] = np.clip(rgb, 0, 1)
        return out

    def finish(a, f):
        rng = np.random.default_rng(1000 + f); h, w = a.shape[:2]
        n = rng.standard_normal((h, w, 3), np.float32) * np.array([1.0, 0.8, 1.2], np.float32) * (0.0 if mono else 0.45) + rng.standard_normal((h, w, 1), np.float32)
        n = (n + np.roll(n, 1, 0) + np.roll(n, 1, 1)) * 0.62      # sensor noise is a little soft, never single pixels
        lum = a[..., :3].mean(-1, keepdims=True)
        a[..., :3] = np.clip(a[..., :3] + n * grain * (0.35 + 1.3 * np.sqrt(lum)) * (1.3 - lum), 0, 1)
        return a

    render.GRADE, render.FINISH, render.AIR, render.TONE, render.DIST, render.RIPEN = grade, finish, _air, _tone, FAR, _ripen
    render.MAX_SECONDS = 90
    for k, (d, y, _) in list(film.SIZES.items()):               # a phone or a 24 mm lens in daylight: mostly sharp
        film.SIZES[k] = (d, y, {"establishing": 11.0, "wide": 8.0, "full": 7.0, "medium": 5.6, "close": 4.0}.get(k, 2.8))
    film.EYELIGHT_W = 9.0 * face              # the character takes the room's own light


def _soft(a, r):
    """A wide blur of a 2D or 3-channel image, worked out at quarter size."""
    H, W = a.shape[:2]; q = a[:H // 4 * 4, :W // 4 * 4].reshape(H // 4, 4, W // 4, 4, -1).mean((1, 3), dtype=np.float32)
    q = render._box(q, max(1, r / 4 / 1.7)); return _up(q, W, H).reshape(a.shape)


def _up(q, W, H):
    return np.stack([_grow(np.ascontiguousarray(q[..., k]), W, H) for k in range(q.shape[2])], -1)


def _lens(x):
    """Light scattered between the glass elements and in the sensor. x: exposed linear light."""
    h, w = x.shape[:2]; g, hl = CAM["glare"], CAM["halo"]; b = np.minimum(x, 30.0)
    if g:
        x = x * (1 - g) + g * (_soft(b, w * 0.006) * 0.45 + _soft(b, w * 0.03) * 0.3 + _soft(b, w * 0.16) * 0.25)
    if hl:
        x = x + _soft(np.clip(b - 1.2, 0, 8).mean(-1, keepdims=True), w * 0.005) * np.array([1.0, 0.38, 0.14], np.float32) * hl
    if CAM["vignette"]:
        yy, xx = np.ogrid[0:h, 0:w]; d = ((xx / w - 0.5) ** 2 * (w / h) ** 2 + (yy / h - 0.5) ** 2) * 2.4
        x = x * (1 / (1 + CAM["vignette"] * d) ** 2)[..., None].astype(np.float32)
    return x


def _curve(x, c, a=1.0, m=0.20, l=0.36):
    """Photographic tone curve: a toe that keeps blacks black, a straight middle, a long soft shoulder."""
    x = np.maximum(x * 1.012 - 0.0028 * c, 0); S0 = m + (1 - m) * l / a; S1 = m + (1 - m) * l; C2 = a / (1 - S1); t = np.clip(x / m, 0, 1); w0 = 1 - t * t * (3 - 2 * t); w2 = x > S0
    return m * t ** c * w0 + (m + a * (x - m)) * (1 - w0) * ~w2 + (1 - (1 - S1) * np.exp(-C2 * (x - S0))) * w2


def _tone(lin, S):
    """Scene light to a photograph: lens, exposure, white balance, curve. Colours keep their hue as they brighten
    (gold in the sun stays gold) and only bleach when they really clip."""
    k = CAM["warmth"]; x = _lens(np.maximum(lin[..., :3], 0) * (2.0 ** S.view_settings.exposure) * np.array([1 + 0.13 * k, 1.0, 1 - 0.17 * k], np.float32))
    c, a = 1.0 + 0.72 * CAM["contrast"], 1.0 + 0.19 * CAM["contrast"]
    y = (x @ np.array([0.2126, 0.7152, 0.0722], np.float32))[..., None]; x = np.maximum(y + (x - y) * CAM["sat"], 0)
    n = np.maximum(x.max(-1, keepdims=True), 1e-6); own = _curve(n, c, a) * (x / n)                 # hue kept
    q = np.clip((n - 0.9) / 7.0, 0, 1) ** 0.7; own = own * (1 - q) + _curve(n, c, a) * q              # really clipped: goes white
    out = own * 0.55 + _curve(x, c, a) * 0.45
    out = np.where(out <= 0.0031308, out * 12.92, 1.055 * np.maximum(out, 1e-6) ** (1 / 2.4) - 0.055)
    if "--check" in sys.argv:                                   # a light meter for whoever builds the place: reads what stands within 14 m, never sky or haze
        near = CAM.get("near"); v = y[near] if near is not None and near.shape == y.shape[:2] and near.mean() > 0.05 else y
        miss = float(S.world.get("photo_meter", -3.4)) + CAM["meter"] - float(np.log2(np.maximum(v, 2e-4)).mean())
        print(f"LIGHT_CHECK exposure {S.view_settings.exposure:+.2f}: " + ("ok" if abs(miss) < 0.6 else f"too {'dark' if miss > 0 else 'bright'}, try about {S.view_settings.exposure + miss * 0.8:+.1f}"), flush=True)
    return np.dstack([np.clip(out, 0, 1), np.ones(out.shape[:2], np.float32)]).astype(np.float32)


# ---------------------------------------------------------------- light
# az: where the sun stands, degrees clockwise from behind the camera (90 = right, 180 = facing the camera); el: its
# height, which also sets its strength and colour, as in life. sky: how much light the sky gives next to that sun.
# haze: how thick the air is over distance (0.001 a clear day after rain, 0.004 a warm evening, 0.012 a misty morning).
LIGHTS = {
    "noon":          dict(sky="kloofendal_48d_partly_cloudy_puresky", az=60, el=58, fill=1.0, haze=0.0015),
    "hard_street":   dict(sky="kloofendal_48d_partly_cloudy_puresky", az=115, el=42, fill=1.0, haze=0.002),
    "afternoon":     dict(sky="kloofendal_48d_partly_cloudy_puresky", az=85, el=28, fill=1.0, haze=0.003),
    "golden":        dict(sky="kloofendal_48d_partly_cloudy_puresky", az=125, el=14, fill=1.1, haze=0.005),
    "backlit":       dict(sky="kloofendal_48d_partly_cloudy_puresky", az=155, el=18, fill=1.1, haze=0.006),
    "misty_morning": dict(sky="kiara_1_dawn", az=140, el=12, fill=1.4, haze=0.014),
    "overcast":      dict(sky="kloofendal_overcast_puresky", az=0, el=60, sun=0.0, fill=1.3, haze=0.004),
    "window_shafts": dict(sky="kloofendal_48d_partly_cloudy_puresky", az=70, el=34, fill=1.0, haze=0.002),
    "late_window":   dict(sky="belfast_sunset_puresky", az=70, el=15, fill=1.1, haze=0.0008),
    "dusk":          dict(sky="belfast_sunset_puresky", az=0, el=2, sun=0.0, fill=0.16, haze=0.004, meter=-4.2),
    "night_lamps":   dict(sky="dikhololo_night", az=0, el=40, sun=0.0, fill=0.011, haze=0.008, hue=(0.6, 0.85, 1.4), meter=-4.5),
}


def _sunlight(el):
    """Strength and colour of the sun at a height (degrees): the lower it stands, the more air dims and reddens it."""
    air_ = 1 / (math.sin(math.radians(max(el, 0.5))) + 0.15 * (max(el, 0.5) + 3.9) ** -1.25)
    return 15.0 * 0.72 ** (air_ ** 0.72), tuple(math.exp(-k * air_ ** 0.86) for k in (0.0, 0.045, 0.135))


def light(kind="noon", side=1, az=None, el=None, sun=1.0, sky=1.0, sid=None, rot=None, haze=None, ground="A08E74", glow=None):
    """The whole daylight of a place, in true proportion: one sun, and a photographed sky whose own sun has been taken
    out and which is turned so that its bright side is where the sun stands. What the camera sees of the sky is exactly
    what lights the place, so shade is blue, the sunny side is warm and everything between is bounced light.
    side = -1 puts the sun on the left. sun / sky multiply the preset; haze: see LIGHTS. Add only lamps that exist in
    the picture (photo.bulb); never a fill or a rim lamp. Indoors the sun must have a real opening to come through.
    ground: what lies in the sun outside; its light comes up through windows and warms ceilings, as in every real room.
    glow: (colour, strength) of a city's own light in the haze low over the horizon at night (0.01 a town, 0.04 a big city).
    Returns the sun (or None)."""
    p = LIGHTS[kind]; e = math.radians(el if el is not None else p["el"]); a = math.radians((az if az is not None else p["az"]) * side)
    power, tint = _sunlight(math.degrees(e)); power *= p.get("sun", 1.0) * sun
    frm = Vector((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)))      # towards the sun
    S = bpy.context.scene; w = bpy.data.worlds.new(f"photo_sky_{kind}"); S.world = w; w.use_nodes = True
    nt = w.node_tree; N, C = nt.nodes, nt.links.new; N.clear()
    img = bpy.data.images.load(str(L.HERE / "skies" / f"{sid or p['sky']}.exr"), check_existing=True); W, H = img.size
    px = np.empty(W * H * 4, np.float32); img.pixels.foreach_get(px); px = px.reshape(H, W, 4)[..., :3]; up_ = px[H // 2:]
    j = int(up_.reshape(-1, 3).sum(1).argmax()) % W; theirs = -((j + 0.5) / W - 0.5) * 2 * math.pi
    top = float(np.percentile(up_.max(-1), 99.0)) * 1.5; top = float(np.percentile(up_.max(-1), 45.0)) if glow else top; cap = np.minimum(up_, top)
    lat = (np.arange(H // 2) + 0.5) / (H // 2) * math.pi / 2; ring = (np.cos(lat) * np.sin(lat))[:, None, None] * (math.pi / H) * (2 * math.pi / W)
    E = float((cap * ring).sum((0, 1)) @ np.array([0.2126, 0.7152, 0.0722])); day = 2.2 * (min(1.0, 0.35 + math.sin(e)) if p.get("sun", 1.0) else 1.0)
    k = day * p["fill"] * sky / max(E, 1e-6); hue = p.get("hue", (1.0, 1.0, 1.0))
    tc = N.new("ShaderNodeTexCoord"); mp = N.new("ShaderNodeMapping"); C(tc.outputs["Generated"], mp.inputs["Vector"])
    if glow:                                                    # a city drowns the stars (top, above) and hides the trees that stand round the photographed sky: start above them
        lift = N.new("ShaderNodeVectorMath"); lift.operation = "MULTIPLY_ADD"; C(tc.outputs["Generated"], lift.inputs[0]); lift.inputs[1].default_value = (1, 1, .75); lift.inputs[2].default_value = (0, 0, .32); C(lift.outputs[0], mp.inputs["Vector"])
    mp.inputs["Rotation"].default_value = (0, 0, math.radians(rot) if rot is not None else theirs - math.atan2(frm.y, frm.x) if p.get("sun", 1.0) else 0.0)
    t = N.new("ShaderNodeTexEnvironment"); t.image = img; C(mp.outputs["Vector"], t.inputs["Vector"])
    mn = N.new("ShaderNodeVectorMath"); mn.operation = "MINIMUM"; mn.inputs[1].default_value = (top,) * 3; C(t.outputs["Color"], mn.inputs[0])
    hs = N.new("ShaderNodeHueSaturation"); hs.inputs["Saturation"].default_value = 1.18; C(mn.outputs[0], hs.inputs["Color"])
    lit_ = [(power * math.sin(e) * q + day * p["fill"] * sky) * 0.8 / math.pi * v for q, v in zip(tint, kit.rgb(ground)[:3])]      # sun and sky on the ground
    sc = N.new("ShaderNodeVectorMath"); sc.operation = "MULTIPLY"; sc.inputs[1].default_value = [k * q for q in hue]; C(hs.outputs[0], sc.inputs[0])
    sp = N.new("ShaderNodeSeparateXYZ"); C(tc.outputs["Generated"], sp.inputs[0]); mr = N.new("ShaderNodeMapRange"); mr.inputs["From Min"].default_value = -0.03; mr.inputs["From Max"].default_value = 0.0; C(sp.outputs["Z"], mr.inputs["Value"])
    mx = N.new("ShaderNodeMix"); mx.data_type = "VECTOR"; C(mr.outputs[0], mx.inputs["Factor"]); C(sc.outputs[0], next(q for q in mx.inputs if q.name == "B" and q.type == "VECTOR")); next(q for q in mx.inputs if q.name == "A" and q.type == "VECTOR").default_value = lit_
    bg = N.new("ShaderNodeBackground"); top_ = next(q for q in mx.outputs if q.type == "VECTOR"); far = [float(v) * k * q for v, q in zip(cap[H // 60:H // 14].reshape(-1, 3).mean(0), hue)]
    if glow:
        gc = [v * glow[1] for v in kit.rgb(glow[0])[:3]]; ex = N.new("ShaderNodeMath"); ex.operation = "MULTIPLY"; ex.inputs[1].default_value = -5.0; C(sp.outputs["Z"], ex.inputs[0]); e2 = N.new("ShaderNodeMath"); e2.operation = "EXPONENT"; C(ex.outputs[0], e2.inputs[0])
        cl = N.new("ShaderNodeMath"); cl.operation = "MINIMUM"; cl.inputs[1].default_value = 1.0; C(e2.outputs[0], cl.inputs[0]); gv = N.new("ShaderNodeVectorMath"); gv.operation = "SCALE"; gv.inputs[0].default_value = gc; C(cl.outputs[0], gv.inputs["Scale"])
        ad = N.new("ShaderNodeVectorMath"); C(top_, ad.inputs[0]); C(gv.outputs[0], ad.inputs[1]); top_ = ad.outputs[0]; far = [a_ + b_ * 0.8 for a_, b_ in zip(far, gc)]
    C(top_, bg.inputs["Color"])
    out = N.new("ShaderNodeOutputWorld"); C(bg.outputs[0], out.inputs["Surface"]); w.cycles.sampling_method = "MANUAL"; w.cycles.sample_map_resolution = 512
    w["photo_hor"] = far; w["photo_mean"] = [float(v) * k * q for v, q in zip((cap * ring).sum((0, 1)) / math.pi, hue)]
    w["photo_meter"] = p.get("meter", -3.4); w["photo_haze"] = float(p["haze"] if haze is None else haze); w["photo_sun"] = [*frm]; w["photo_sunlight"] = [power * v for v in tint]
    if not power:
        return None
    d = bpy.data.lights.new("photo_sun", "SUN"); d.energy = power; d.color = tint; d.angle = math.radians(0.55)
    o = bpy.data.objects.new("photo_sun", d); S.collection.objects.link(o); o.rotation_euler = frm.to_track_quat("Z", "Y").to_euler()
    return o


def bulb(loc, watts=1.0, col="FFB467", r=0.03, cord=0.0):
    """A bare warm bulb that really lights the room (cord: length of the wire it hangs from). In daylight 0.1 to 0.3
    watts is a bulb somebody left on; at night 3 to 6 watts lights a room and 10 to 30 a stretch of street."""
    m = kit.glow(col, max(watts, 0.02) / (4 * math.pi ** 2 * r * r)); kit.no_light_sampling(m)
    o = kit.ball(loc, r, m, 16); o.visible_shadow = o.visible_diffuse = False
    d = bpy.data.lights.new("photo_bulb", "POINT"); d.energy = watts; d.color = kit.rgb(col)[:3]; d.shadow_soft_size = r
    p = bpy.data.objects.new("photo_bulb", d); p.location = loc; bpy.context.scene.collection.objects.link(p)
    if cord:
        z = loc[2] + r
        kit.cyl((loc[0], loc[1], z + 0.03), 0.017, 0.07, plain("1B1917", 0.45)); cable([(loc[0], loc[1], z + 0.06), (loc[0] + 0.01, loc[1], z + cord)], 0.004, sag=0)
    return p


def lamp(loc, target, watts=25, col="FFC98A", angle=75, r=0.05, hood="cone", beam=1.0):
    """A lamp that points somewhere: a street light, a hood over a door, a desk lamp, a torch, a shop spot. You see the
    lamp, its pool on the ground and, in damp or dusty air (photo.air), its beam, cut by whatever stands in it. At night
    10 to 40 watts for a street light 3 to 5 m up, 2 to 6 on a desk. angle: width of the beam in degrees.
    hood: "cone" (an enamel shade), "box" (a street-light head), None (hidden: a source just outside the picture)."""
    P, d = Vector(loc), (Vector(target) - Vector(loc)).normalized(); q = d.to_track_quat("-Z", "Y"); S = bpy.context.scene
    l = bpy.data.lights.new("photo_lamp", "SPOT"); l.energy = watts; l.color = kit.rgb(col)[:3]; l.shadow_soft_size = r; l.spot_size = math.radians(angle); l.spot_blend = 0.35
    o = bpy.data.objects.new("photo_lamp", l); o.location = P + d * 0.02; o.rotation_euler = q.to_euler(); o["beam"] = beam; S.collection.objects.link(o)
    if hood:
        w = max(r * 2.6, 0.09) if hood == "cone" else 0.11
        g = kit.glow(col, min(watts, 60) / (4 * math.pi ** 2 * r * r) * 0.35); kit.no_light_sampling(g)
        b = kit.ball(P, r * (0.9 if hood == "cone" else 0.8), g, 14); b.visible_shadow = b.visible_diffuse = False; b["photo_far"] = 1
        bm = bmesh.new(); n = 28 if hood == "cone" else 4
        ring = lambda rad, z: [bm.verts.new((rad * math.cos(6.28319 * (k + .5) / n), rad * math.sin(6.28319 * (k + .5) / n), z)) for k in range(n)]
        rs = [ring(w, -0.02), ring(w * 0.62, 0.075), ring(0.028, 0.14), ring(0.02, 0.2)] if hood == "cone" else [ring(w, -0.03), ring(w * 1.02, 0.05), ring(w * 0.6, 0.09)]
        for a_, b_ in zip(rs, rs[1:]):
            for k in range(n):
                bm.faces.new((a_[k], a_[(k + 1) % n], b_[(k + 1) % n], b_[k]))
        bm.faces.new(rs[-1]); me = bpy.data.meshes.new("photo_hood"); bm.to_mesh(me); bm.free()
        h = _obj("photo_hood", me, plain("2A2C2B", 0.45, 0.3)); h.location = P; h.rotation_euler = q.to_euler(); h["photo_far"] = 1
    return o


def post(x, y, h=4.6, reach=0.9, side=1, watts=60, col="FFC98A", angle=110):
    """A street light on its own post: the arm reaches over the road towards side (1 = +x)."""
    m = plain("3A3D3C", 0.5, 0.6)
    cable([(x, y, 0), (x, y, h - 0.25)], 0.055, m=m, sag=0); cable([(x, y, h - 0.3), (x + side * reach * 0.35, y, h - 0.02), (x + side * reach, y, h + 0.06)], 0.032, m=m, sag=0); kit.cyl((x, y, 0.25), 0.095, 0.5, m)
    return lamp((x + side * reach, y, h), (x + side * reach * 1.05, y, 0), watts, col, angle, r=0.09, hood="box")


def neon(pts, col="FF3D8A", watts=8, r=0.011, out=(0, 0, 0)):
    """A neon tube bent along pts (an outline, an arrow, a zigzag, an underline: never letters). The gas burns nearly
    white in the glass, and the colour lives in the light it throws: on the wall, the wet ground, the damp air.
    watts: for the whole tube; 8 to 30 at night. out: which way it faces, about 0.1 m long (away from its wall)."""
    c = kit.rgb(col); m = kit.glow(col, 1.0); name = f"glow_neon_{col}_{watts}_{len(pts)}"
    m = bpy.data.materials.get(name) or m.copy(); m.name = name
    e = next(n for n in m.node_tree.nodes if n.type == "EMISSION"); e.inputs["Color"].default_value = [v * 0.72 + 0.28 for v in c[:3]] + [1]; e.inputs["Strength"].default_value = 9.0; kit.no_light_sampling(m)
    P = [Vector(p) for p in pts]; o = cable(pts, r, m=m, sag=0); o.visible_diffuse = o.visible_shadow = False; o["photo_far"] = 1
    L_ = sum((b - a).length for a, b in zip(P, P[1:])); n = max(1, min(4, round(L_ / 1.1))); k, run = 0, 0.0
    for a, b in zip(P, P[1:]):
        d = (b - a).length
        while k < n and (k + 0.5) / n * L_ <= run + d + 1e-6:
            l = bpy.data.lights.new("photo_neon", "POINT"); l.energy = watts / n; l.color = c[:3]; l.shadow_soft_size = 0.09
            q = bpy.data.objects.new("photo_neon", l); q.location = a.lerp(b, ((k + 0.5) / n * L_ - run) / max(d, 1e-6)) + Vector(out); bpy.context.scene.collection.objects.link(q); k += 1
        run += d
    return o


_ARC = lambda cx, cy, r, a0, a1, n=20: [(cx + r * math.cos(math.radians(a0 + (a1 - a0) * k / n)), cy + r * math.sin(math.radians(a0 + (a1 - a0) * k / n))) for k in range(n + 1)]
SIGNS = {                                                       # drawn in a square from -1 to 1; the first line takes col, the next col2, and so on
    "frame": [_ARC(.8, .8, .2, 0, 90, 6) + _ARC(-.8, .8, .2, 90, 180, 6) + _ARC(-.8, -.8, .2, 180, 270, 6) + _ARC(.8, -.8, .2, 270, 360, 6) + [(1, .8)]],
    "circle": [_ARC(0, 0, 1, 90, 450, 40), _ARC(0, 0, .8, 90, 450, 36)],
    "arrow": [[(-1, .3), (.1, .3), (.1, .75), (1, 0), (.1, -.75), (.1, -.3), (-1, -.3), (-1, .3)], [(-.8, 0), (.62, 0)]],
    "bolt": [[(.25, 1), (-.6, -.1), (0, -.1), (-.25, -1), (.6, .15), (.02, .15), (.25, 1)]],
    "cup": [[(-.7, .2), (-.55, -.8), (.35, -.8), (.5, .2), (-.7, .2)], _ARC(.5, -.25, .32, 75, -95, 14), [(-.35, .4), (-.45, .58), (-.25, .76), (-.35, .95)], [(.12, .4), (.02, .58), (.22, .76), (.12, .95)]],
    "bowl": [_ARC(0, .1, .9, 180, 360, 24) + [(-.9, .1)], [(-.5, .1), (-.3, .45), (0, .2), (.3, .45), (.5, .1)], [(.15, .1), (.85, .95)], [(.3, .1), (1, .85)]],
    "heart": [[(0, -.9), (-.85, .05)] + _ARC(-.45, .4, .5, 220, 10, 16) + _ARC(.45, .4, .5, 170, -40, 16) + [(0, -.9)]],
    "star": [[(math.sin(math.radians(36 * k)) * (1 if k % 2 == 0 else .42), math.cos(math.radians(36 * k)) * (1 if k % 2 == 0 else .42)) for k in range(11)]],
    "wave": [[(-1 + k / 16, .55 + .22 * math.sin(k * .8)) for k in range(33)], [(-1 + k / 16, .22 * math.sin(k * .8 + 1)) for k in range(33)], [(-1 + k / 16, -.55 + .22 * math.sin(k * .8 + 2)) for k in range(33)]],
    "bars": [[(-.75, -1), (-.75, 1)], [(-.25, -1), (-.25, 1)], [(.25, -1), (.25, 1)], [(.75, -1), (.75, 1)]],
    "zigzag": [[(-1, -.5), (-.6, .5), (-.2, -.5), (.2, .5), (.6, -.5), (1, .5)]],
    "palm": [[(-.05, -1), (.02, -.4), (0, .2)], _ARC(-.5, .2, .5, 0, 130, 10), _ARC(.5, .2, .5, 180, 50, 10), [(0, .2), (-.35, .6), (-.75, .75)], [(0, .2), (.35, .6), (.75, .75)]],
}


def sign(kind, loc, size=(0.8, 0.8), normal=(0, -1, 0), col="FF3D8A", col2="35D6FF", watts=8, board="15151A"):
    """A neon sign hung on a wall or sticking out of it: a dark board with drawn tubes, never letters or a known logo.
    kind: frame, circle, arrow, bolt, cup, bowl, heart, star, wave, bars, zigzag, palm. loc: its centre. normal: where it
    faces ((1, 0, 0) on a left wall). A blade sign over the pavement: normal=(0, -1, 0) beside the wall."""
    n = Vector(normal).normalized(); u = Vector((0, 0, 1)).cross(n).normalized(); P = Vector(loc); w, h = size
    if board:
        bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1, matrix=Matrix.Diagonal((w * 1.18, 0.07, h * 1.14, 1))); me = bpy.data.meshes.new("photo_board"); bm.to_mesh(me); bm.free()
        q = _obj("photo_board", me, plain(board, 0.35, 0.2)); q.location = P - n * 0.05; q.rotation_euler = n.to_track_quat("-Y", "Z").to_euler()
    lines = SIGNS[kind]; long = [sum(math.dist((a[0] * w, a[1] * h), (b[0] * w, b[1] * h)) for a, b in zip(l, l[1:])) for l in lines]
    for i, l in enumerate(lines):
        neon([P + n * 0.035 + u * (x * w / 2) + Vector((0, 0, y * h / 2)) for x, y in l], col if i % 2 == 0 else col2, max(0.3, watts * long[i] / sum(long)), r=0.009 + 0.004 * min(w, 1.5), out=n * 0.13)


def street_lights(area, n=5000, z=0.0, seed=1):
    """Lamps, headlights and shop fronts of the streets far below or far away: n points of light over area=(x0, x1, y0, y1)."""
    rng = random.Random(seed)
    for col, k, pw in (("FFB25E", .5, 3.0), ("FFF1DC", .3, 4.0), ("FF3A22", .12, 2.0), ("4FD8FF", .05, 2.0), ("FF4FA0", .05, 2.0)):
        vs, fs = [], []
        for _ in range(int(n * k)):
            y = area[2] + (area[3] - area[2]) * rng.random() ** 1.6; x = rng.uniform(*area[:2])
            if rng.random() < .75:                              # in rows, along the streets
                x = round(x / 32) * 32 + rng.choice((-3, 3)) + rng.uniform(-.4, .4)
            q = math.hypot(x, y) * rng.uniform(.0008, .002); c = Vector((x, y, z + rng.choice((.8, .8, 3.5, 5.5)))); a = Vector((y, -x, 0)).normalized() * q; i = len(vs)
            vs += [c - a, c - Vector((0, 0, q)), c + a, c + Vector((0, 0, q))]; fs.append((i, i + 1, i + 2, i + 3))
        me = bpy.data.meshes.new("photo_street"); me.from_pydata(vs, [], fs); g = kit.glow(col, pw * 1.001); kit.no_light_sampling(g); o = _obj("photo_street", me, g); o["photo_far"] = 1; o.visible_diffuse = False


def rain(amount=1.0, wind=0.5):
    """Falling rain, seen as in life: only where a lamp lights it or it crosses something dark. amount 0.3 a drizzle, 1 rain,
    2 a downpour; wind: sideways slant in metres per second. Wet the ground too (wet=0.85). Drawn after the render."""
    o = bpy.data.objects.new("photo_rain", None); o.empty_display_size = 0.01; bpy.context.scene.collection.objects.link(o); o["amount"] = amount; o["wind"] = wind
    return o


def air(loc, size, density=0.05, col="FFF3E2", seed=1, motes=700, drift=0.05, wisps=0.35):
    """Dusty, humid air in a box (centre, size). The sun draws beams through it, cut by window bars, leaves and the
    character; lamps get a soft glow around them; the light spreads on through the dust and lifts the shade a little; the
    dust hangs in slow drifting wisps (0 = even), and single specks float through the sun (motes). 0.02 a damp night
    lane, 0.045 clear shafts in a room, 0.12 smoke or steam, 0.004 outdoors over 40 m. Haze over real distance comes from
    photo.light(haze=). All of it is worked out after the render from the true distance of every pixel (2 to 3 s)."""
    o = bpy.data.objects.new("photo_air", None); o.empty_display_size = 0.01; bpy.context.scene.collection.objects.link(o)
    o["box"] = [*loc, *size]; o["density"] = density; o["col"] = kit.rgb(col)[:3]; o["seed"] = seed; o["motes"] = motes; o["drift"] = drift; o["wisps"] = wisps
    return o


def steam(loc, h=3.4, r=0.45, density=1.0, seed=1):
    """A plume of steam rising from loc (a manhole, a vent, a kettle at h=.4, r=.05), lit by whatever lamps are near. Needs photo.air."""
    o = bpy.data.objects.new("photo_steam", None); o.location = loc; o["h"], o["r"], o["density"], o["seed"] = h, r, density, seed; bpy.context.scene.collection.objects.link(o); return o


def _steam(out, dist, S, o, eye, d, hw, lamps, f, deep=26):
    """One plume: a widening, leaning column of noise that climbs, added up along each ray in front of what stands behind it."""
    H, W = dist.shape; h, w = hw; P = np.array(o.matrix_world.translation); hh, r = o["h"], o["r"]; R = r + hh * .34; mid = P + (hh * .12, 0, hh * .5); to = mid - eye; b = d @ to; reach = math.hypot(R, hh * .5)
    near = np.nonzero((to @ to - b * b < reach ** 2) & (b > 0))[0]
    if not len(near):
        return
    t0 = np.maximum(b[near] - reach, .1); st = 2 * reach / deep; tau = np.zeros((len(near), 3), np.float32); jit = np.random.default_rng(5).random(len(near)); E = [(np.array(l.matrix_world.translation), min(l.data.energy / (4 * math.pi ** 2), 6.0) * np.array(l.data.color), np.array(l.matrix_world)[:3, :3] @ (0, 0, -1), math.cos(l.data.spot_size / 2) if l.data.type == 'SPOT' else -2) for l in lamps]; tot = np.zeros(len(near), np.float32)
    amb = _soft(np.minimum(out[..., :3], np.percentile(out[::6, ::6, :3], 95)), W * .16)
    for k in range(deep):
        p = eye + d[near] * (t0 + (k + jit) * st)[:, None]; u = (p[:, 2] - P[2]) / hh; ok = np.nonzero((u > 0) & (u < 1.1))[0]
        if not len(ok):
            continue
        p, u = p[ok], u[ok]; q = p - P; lean = hh * .3 * u ** 1.6; rr = np.hypot(q[:, 0] - lean, q[:, 1]) / (r + hh * .3 * u ** .8)
        n = q * np.array((2.6, 2.6, 1.7)) / max(r, .05) * .32 - np.array((.4, 0, 1.0)) * f / 30 * 2.1; v = _noise3(n, o["seed"]) * .6 + _noise3(n * 2.3 + 7, o["seed"]) * .28 + _noise3(n * 5.1 + 3, o["seed"]) * .12
        e = np.clip((1 - rr) * 1.5, 0, 1) * np.clip(1.1 - u, 0, 1) ** 1.3 * np.clip((v - .36) * 4.5, 0, 1.6) * o["density"] * 1.5 * st * np.clip(1 - (rr - .4), 0, 1) / max(r / .45, .1)
        see = np.exp(-tot[ok]) * e; tot[ok] += e; L_ = np.zeros((len(ok), 3), np.float32)
        for q0, c, ax, edge in E:
            v = p - q0; r2 = (v * v).sum(1); on = np.clip((v @ ax / np.sqrt(r2) - edge) * 8, .04, 1); L_ += (c[None] * (on / np.maximum(r2, 1.5))[:, None]).astype(np.float32)
        tau[ok] += see[:, None] * L_
    a = np.zeros((h * w, 4), np.float32); a[near, 0] = 1 - np.exp(-tot); a[near, 1:] = tau * .30; a = _up(render._box(a.reshape(h, w, 4), 1, 1), W, H); front = (dist > math.sqrt(to @ to) - .25)[..., None]; k = a[..., :1] * front
    out[..., :3] = out[..., :3] * (1 - k * .85) + k * amb * 1.1 + a[..., 1:] * front


def smoke(src, f0, f1, every=2, life=30, r0=0.1, r1=0.6, rise=0.5, push=(0, 0, 0), spread=0.15, col="E9E4DC", density=1.0, seed=1):
    """Smoke or dust that is thrown up between frames f0 and f1: a small cloud is born at src (a point, or a function
    frame -> point) every `every` frames, swells from r0 to r1 metres, slows down, climbs (rise, metres per second),
    thins out and is gone after `life` frames. push: the speed it starts with. Tyre smoke: density 1.2; road dust:
    col "B79A78", density 0.5, rise 0.25; exhaust: r1=0.3, density 0.35. Drawn after the render, lit by the sun and the sky."""
    r = random.Random(seed); o = bpy.data.objects.new("photo_smoke", None); o.empty_display_size = 0.01; bpy.context.scene.collection.objects.link(o); rows = []
    for b in range(int(f0), int(f1) + 1, every):
        p = Vector(src(b) if callable(src) else src); q = r.uniform(.75, 1.25)
        rows += [b, *(p + Vector((r.uniform(-1, 1), r.uniform(-1, 1), r.uniform(0, .7))) * spread), *(Vector(push) + Vector((r.gauss(0, .35), r.gauss(0, .35), rise * r.uniform(.6, 1.4)))), r0 * q, r1 * q, life * r.uniform(.8, 1.15)]
    o["puffs"] = rows; o["col"] = kit.rgb(col)[:3]; o["density"] = density; o["seed"] = seed
    return o


def _smoke(out, dist, S, lit, sun, power, eye, mw, cam, f, lamps=()):
    """Every living puff, the far ones first: a ball of torn noise, bright towards the sun, blue-grey away from it, soft where it touches things."""
    P = []
    for o in _shown(S):
        if o.name.startswith("photo_smoke"):
            for q in np.array(o["puffs"], np.float64).reshape(-1, 10):
                a = f - q[0]
                if 0 <= a < q[9]:
                    u = a / q[9]; t = (1 - math.exp(-2.6 * u)) / 2.6 * q[9] / 30; c = q[1:4] + q[4:7] * t; R = q[7] + (q[8] - q[7]) * (1 - (1 - u) ** 2.2); c[2] = max(c[2], R * .35)
                    P.append((float(np.linalg.norm(c - eye)), c, R, o["density"] * (1 - u) ** 1.4 * min(1.0, (a + 1) / 3) * (q[7] / R * .5 + .5), np.array(o["col"], np.float32), int(o["seed"]) % 7, q[0]))
    if not P:
        return
    H, W = dist.shape; M = np.array(mw.to_3x3()); k = cam.data.lens / cam.data.sensor_width * (H if H >= W else W); wd = S.world; sky = np.array(wd.get("photo_mean", (.2, .2, .2)), np.float32) * math.pi
    for D_, c, R, dens, col, seed, born in sorted(P, key=lambda p: -p[0]):
        v = (c - eye) @ M; z = -v[2]
        if z < .35:
            continue
        cx, cy, rp = W / 2 + v[0] / z * k, H / 2 + v[1] / z * k, R / z * k; x0, x1, y0, y1 = int(max(0, cx - rp)), int(min(W, cx + rp + 1)), int(max(0, cy - rp)), int(min(H, cy + rp + 1))
        if x1 - x0 < 2 or y1 - y0 < 2:
            continue
        n = int(max(1, min(rp / 26, (x1 - x0) / 3, (y1 - y0) / 3))); gx, gy = np.meshgrid(np.linspace(x0 + .5, x1 - .5, max(2, (x1 - x0) // n)), np.linspace(y0 + .5, y1 - .5, max(2, (y1 - y0) // n))); h, w = gx.shape; sx, sy = ((gx - cx) / rp).ravel(), ((gy - cy) / rp).ravel(); r2 = sx * sx + sy * sy
        half = np.sqrt(np.maximum(1 - r2, 0)); tau = np.zeros(h * w, np.float32); shade = np.zeros(h * w, np.float32); s_ = np.array([M[:, 0] @ sun, M[:, 1] @ sun, M[:, 2] @ sun]); drift = np.array((.2, .1, .55)) * (f - born) / 30
        for q in (-.7, -.25, .25, .7):                          # four slices through the ball
            d = half * -q; pos = np.stack([sx, sy, d], 1); w3 = (pos @ M.T) * R; m = (c + w3) * (1.5 / max(R, .12) ** .6) - drift
            e = _noise3(m, seed) * .52 + _noise3(m * 2.4 + 9, seed) * .3 + _noise3(m * 5.6 + 4, seed) * .18; e = np.clip((e - .34 - .3 * (r2 + d * d)) * 4.2, 0, 1) * half * dens
            see = np.exp(-tau * 2.2) * e; tau += e; shade += see * np.clip(.5 + .5 * (pos @ s_), 0, 1) ** 1.3
        a = 1 - np.exp(-tau * 1.7); body = shade / np.maximum(tau, 1e-4); on = float(lit.lit(np.array([c, c + sun * R * .6])).mean()) if lit is not None else 1.0
        L_ = col * (power * (.12 + .88 * body)[:, None] * on + sky * .8) / math.pi
        for l in list(lamps)[:5]:
            p = np.array(l.matrix_world.translation) - c; L_ = L_ + col * np.array(l.data.color, np.float32) * min(l.data.energy / (4 * math.pi ** 2) / max(p @ p, .3), 6.0) / math.pi
        full = _up(np.dstack([(L_ * a[:, None]).reshape(h, w, 3), a.reshape(h, w)]).astype(np.float32), x1 - x0, y1 - y0); near = render._box(np.clip((dist[y0:y1, x0:x1] - (D_ - R * .5)) / (R * .9), 0, 1)[..., None].astype(np.float32), 1, 2); full = np.clip(full, 0, None) * near
        out[y0:y1, x0:x1, :3] = out[y0:y1, x0:x1, :3] * (1 - np.minimum(full[..., 3:], 1)) + full[..., :3]


def _shown(S):
    """Every object in the place on screen."""
    on = {o.as_pointer(): o for c in (S.collection, *bpy.data.collections) if not c.hide_render for o in c.objects if not o.hide_render}
    return list(on.values())


_STILL = {}


def _tree(obs, dg):
    """One ray tree over the meshes of many objects, in world space."""
    vs, fs, n = [], [], 0
    for o in obs:
        e = o.evaluated_get(dg)
        try:
            me = e.to_mesh()
        except RuntimeError:
            continue
        if me and len(me.vertices) and len(me.loop_triangles) + len(me.polygons):
            me.calc_loop_triangles(); k = len(me.vertices); co = np.empty(k * 3, np.float32); me.vertices.foreach_get("co", co)
            t = np.empty(len(me.loop_triangles) * 3, np.int32); me.loop_triangles.foreach_get("vertices", t); M = np.array(o.matrix_world, np.float32)
            t = t.reshape(-1, 3); t = t[::max(3, len(t) // 60000)] if len(t) > 100000 else t      # some of a tree's leaves shade the air just as well as all
            u, t = np.unique(t, return_inverse=True); t = t.reshape(-1, 3); vs.append(co.reshape(-1, 3)[u] @ M[:3, :3].T + M[:3, 3]); fs.append(t + n); n += len(u)
        e.to_mesh_clear()
    return BVHTree.FromPolygons(np.concatenate(vs).tolist(), np.concatenate(fs).tolist(), all_triangles=True) if vs else None


def _blockers(S, dg):
    """What stops light in the place on screen: the still set (kept from frame to frame) and what moves."""
    def moves(o):
        while o:
            if o.animation_data or o.constraints or (o.type == "MESH" and o.data.shape_keys):
                return True
            o = o.parent
        return False
    obs = [o for o in _shown(S) if o.type in ("MESH", "CURVE") and o.visible_shadow and "photo_far" not in o
           and not (o.material_slots and o.material_slots[0].material and o.material_slots[0].material.name.startswith("sl_pane"))]
    live = [o for o in obs if moves(o)]; still = [o for o in obs if not moves(o) and max(o.dimensions) > 0.3]; key = (len(still), still[0].name if still else "")
    if key not in _STILL:
        while len(_STILL) > 3:                                  # a blend shows two places: keep both
            _STILL.pop(next(iter(_STILL)))
        _STILL[key] = _tree(still, dg)
    return _STILL[key], _tree(live, dg)


def _cast(trees, O, D, far):
    out = np.full(len(O), far, np.float32)
    for t in trees:
        rc = t.ray_cast
        for i, (o, d) in enumerate(zip(O.tolist(), D.tolist())):
            h = rc(o, d, float(out[i]))[3]
            if h is not None:
                out[i] = h
    return out


_LAT, _SHADE = {}, {}


def _noise3(p, seed=0):
    """Smooth value noise (0..1) at points p (n, 3); repeats every 32."""
    g = _LAT.setdefault(seed, np.random.default_rng(seed).random((32, 32, 32), np.float32)).ravel()
    i = np.floor(p).astype(np.int32); f = (p - i).astype(np.float32); f = f * f * (3 - 2 * f); i &= 31; j = (i + 1) & 31
    X, Y, Z = (i[:, 0] << 10, j[:, 0] << 10), (i[:, 1] << 5, j[:, 1] << 5), (i[:, 2], j[:, 2]); fx, fy, fz = f.T
    e = lambda y, z: g[X[0] + y + z] * (1 - fx) + g[X[1] + y + z] * fx
    return (e(Y[0], Z[0]) * (1 - fy) + e(Y[1], Z[0]) * fy) * (1 - fz) + (e(Y[0], Z[1]) * (1 - fy) + e(Y[1], Z[1]) * fy) * fz


def _hg(c, g):
    return (1 - g * g) / (4 * math.pi * (1 + g * g - 2 * g * c) ** 1.5)


class _Shade:
    """A map of the air box seen from the sun: how far down the sun line the light gets before something stops it."""
    def __init__(self, S, a, s, lo, hi, n=440):
        self.s = s; e1 = np.cross(s, (0, 0, 1.0)); self.e1 = e1 / np.linalg.norm(e1); self.e2 = np.cross(s, self.e1); self.n = n
        C = np.array([(x, y, z) for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])]); p, q = C @ self.e1, C @ self.e2
        self.p0, self.q0, self.dp, self.dq = p.min(), q.min(), np.ptp(p), np.ptp(q); top = (C @ s).max() + 40
        g1, g2 = np.meshgrid(self.p0 + self.dp * np.linspace(0, 1, n), self.q0 + self.dq * np.linspace(0, 1, n))
        O = g1.ravel()[:, None] * self.e1 + g2.ravel()[:, None] * self.e2 + s * top; D = np.broadcast_to(-s, O.shape)
        still, live = _blockers(S, bpy.context.evaluated_depsgraph_get()); key = (a.name, id(still))
        if key not in _SHADE:                                   # what never moves is looked at once
            _SHADE[key] = _cast([still] if still else [], O, D, 1e4)
        z = _SHADE[key]
        if live:
            z = np.minimum(z, _cast([live], O, D, 1e4))
        self.z = (top - z).astype(np.float32)

    def lit(self, p):
        """1 in the sun, 0 in shade, soft between (four neighbours of the map)."""
        u = np.clip((p @ self.e1 - self.p0) / self.dp * (self.n - 1), 0, self.n - 1.001); v = np.clip((p @ self.e2 - self.q0) / self.dq * (self.n - 1), 0, self.n - 1.001)
        i, j = u.astype(np.int32), v.astype(np.int32); fu, fv = (u - i).astype(np.float32), (v - j).astype(np.float32); h = p @ self.s + 0.02; k = j * self.n + i; z = self.z
        return (z[k] < h) * (1 - fu) * (1 - fv) + (z[k + 1] < h) * fu * (1 - fv) + (z[k + self.n] < h) * (1 - fu) * fv + (z[k + self.n + 1] < h) * fu * fv


def _edges(z, r=3):
    """The depth of a pixel on an edge that the lens blurs comes from one random ray, so the edge comes out speckled: take what most of its neighbours see."""
    H, W = z.shape; near, far = z.copy(), z.copy()
    for k in (1, 2):
        for ax in (0, 1):
            a, b = np.roll(near, k, ax), np.roll(near, -k, ax); c, d = np.roll(far, k, ax), np.roll(far, -k, ax); near = np.minimum(near, np.minimum(a, b)); far = np.maximum(far, np.maximum(c, d))
    y, x = np.nonzero(far > near * 1.08 + 0.02); out = z.copy(); o = np.arange(-r, r + 1); dy, dx = (q.ravel() for q in np.meshgrid(o, o))
    for i in range(0, len(y), 200000):
        a, b = y[i:i + 200000], x[i:i + 200000]; v = z[np.clip(a[:, None] + dy, 0, H - 1), np.clip(b[:, None] + dx, 0, W - 1)]; m = v.shape[1] // 2; out[a, b] = np.partition(v, m, 1)[:, m]
    return out


def _air(lin, S, f, cols=180, deep=34):
    """Everything between the lens and the place. lin[..., 3] is the depth of each pixel in metres."""
    lin = lin.copy(); lin[..., 3] = _edges(lin[..., 3]); H, W = lin.shape[:2]; cam = S.camera; mw = cam.matrix_world; eye = np.array(mw.translation, np.float64); wd = S.world; out = lin.copy()
    a = next((o for o in _shown(S) if o.name.startswith("photo_air")), None)
    sun = np.array(wd.get("photo_sun", (0, 0, 1.0))); power = np.array(wd.get("photo_sunlight", (0, 0, 0)), np.float32)
    tr, br, bl, tl = (np.array(mw @ v) for v in cam.data.view_frame(scene=S)); fwd = np.array(mw.to_3x3() @ Vector((0, 0, -1)))
    def rays(w, h):
        u, v = np.meshgrid((np.arange(w) + .5) / w, (np.arange(h) + .5) / h)
        d = (bl - eye) + (br - bl) * u[..., None] + (tl - bl) * v[..., None]; return d / np.linalg.norm(d, axis=-1, keepdims=True)
    D = rays(W, H).astype(np.float32); dist = np.where(lin[..., 3] > FAR * 0.97, FAR, lin[..., 3] / np.maximum(D @ fwd.astype(np.float32), 0.05))
    CAM["near"] = dist < 14.0
    haze = float(wd.get("photo_haze", 0.0))
    if haze:                                                    # distance: thicker near the ground, bright towards the sun
        z0, hs = max(float(eye[2]), 0.0), 28.0; dz = D[..., 2]; far = np.where(dist > FAR * 0.97, 9000.0, dist); rise = dz * far / hs
        path = np.where(np.abs(rise) < 1e-3, far, (1 - np.exp(-np.clip(rise, -4, 60))) * hs / np.where(np.abs(dz) < 1e-6, 1e-6, dz)) * math.exp(-z0 / hs)
        T = np.exp(-(haze * path)[..., None] * np.array([0.90, 1.0, 1.12], np.float32)); c = D @ sun.astype(np.float32)
        glow = np.array(wd["photo_hor"], np.float32) * 0.9 + power * 0.55 * (_hg(c, 0.72) * 0.6 + _hg(c, 0.2) * 0.4)[..., None]
        keep_, add = T, glow * (1 - T)
    else:
        keep_, add = np.ones((H, W, 1), np.float32), np.zeros((H, W, 3), np.float32)
    def through():                                              # depth has hard pixel steps and the picture does not: soften the air by a pixel
        out[..., :3] = lin[..., :3] * render._box(keep_, 1, 1) + render._box(add, 1, 1)
        return out
    through()
    if not a:
        _smoke(out, dist, S, None, sun, power, eye, mw, cam, f)
        return out
    hid = [(c, c.hide_viewport) for c in bpy.data.collections]
    for c, _ in hid:
        c.hide_viewport = c.hide_viewport or c.hide_render
    try:
        box = np.array(a["box"]); lo, hi = box[:3] - box[3:] / 2, box[:3] + box[3:] / 2; dens = a["density"]; tint = np.array(a["col"], np.float32); wisps = a["wisps"]
        w, h = cols, round(cols * H / W); d = rays(w, h).reshape(-1, 3)
        with np.errstate(divide="ignore", invalid="ignore"):
            t0, t1 = (lo - eye) / d, (hi - eye) / d
        n_ = np.maximum(np.nanmax(np.minimum(t0, t1), 1), 0); L_ = np.maximum(np.minimum(np.nanmin(np.maximum(t0, t1), 1), float(np.percentile(dist, 99.5)) + .5) - n_, 0)
        lit = _Shade(S, a, sun, lo, hi) if power.max() > 0 and sun[2] > 0.01 else None; jit = np.random.default_rng(7).random(len(d)); size = 5.5 / max(box[3:].min(), 1.0)
        go = np.array((0.7, 0.35, 0.12)) * a["drift"] * f / 30
        amt, sh = np.zeros((deep + 1, h * w), np.float32), np.zeros((deep + 1, h * w), np.float32); tau = np.zeros(h * w, np.float32)
        for k in range(deep):                                   # walk away from the lens, adding up what each slice of air sends back
            p = eye + d * (n_ + L_ * (k + jit) / deep)[:, None]; r = 1.0
            if wisps:
                q = (p - go) * size; v = _noise3(q, a["seed"]) * 0.65 + _noise3(q * 2.7 + 5, a["seed"]) * 0.35; r = np.maximum(1 + wisps * (v - 0.5) * 4.2, 0.12)
            st = dens * r * L_ / deep; keep = np.exp(-tau) * st; tau = tau + st; amt[k + 1] = amt[k] + keep
            sh[k + 1] = sh[k] + (keep * lit.lit(p) if lit else 0)
        amt, sh = (render._box(q.reshape(deep + 1, h, w).transpose(1, 2, 0), 1, 1) for q in (amt, sh))
        kz = np.clip((dist - _up(n_.reshape(h, w, 1).astype(np.float32), W, H)[..., 0]) / np.maximum(_up(L_.reshape(h, w, 1).astype(np.float32), W, H)[..., 0], 1e-3), 0, 1) * deep
        x, y = np.clip((np.arange(W) + .5) * w / W - .5, 0, w - 1.001), np.clip((np.arange(H) + .5) * h / H - .5, 0, h - 1.001); xi, yi = x.astype(int), y.astype(int); fx, fy = (x - xi)[None].astype(np.float32), (y - yi)[:, None].astype(np.float32)
        def at(q, kz=kz, deep=deep):                                       # the sum up to each pixel's own distance, so edges stay clean
            ki = np.minimum(kz.astype(int), deep - 1); fk = (kz - ki).astype(np.float32)
            g = lambda yy, xx: q[yy[:, None], xx[None], ki] * (1 - fk) + q[yy[:, None], xx[None], ki + 1] * fk
            return (g(yi, xi) * (1 - fx) + g(yi, xi + 1) * fx) * (1 - fy) + (g(yi + 1, xi) * (1 - fx) + g(yi + 1, xi + 1) * fx) * fy
        veil, beam = np.clip(at(amt) * 0.4, 0, 1)[..., None], at(sh); c = D @ sun.astype(np.float32); direct = (beam * (_hg(c, 0.62) * 0.7 + _hg(c, 0.0) * 0.3))[..., None] * power * tint
        near = _soft(np.minimum(out[..., :3], np.percentile(out[::6, ::6, :3], 96)), W * 0.22)      # the light already in the room, scattered again
        keep_ = keep_ * (1 - veil); add = add * (1 - veil) + veil * near * 0.75 * tint + direct + _soft(direct, W * 0.09) * 0.25
        halo = sorted((o for o in _shown(S) if o.type == "LIGHT" and o.data.type in ("POINT", "SPOT") and o.data.energy > 0 and not o.get("beam")), key=lambda o: (o.name.startswith("photo_neon"), (o.matrix_world.translation - mw.translation).length))
        tubes = halo[min(3, sum(not o.name.startswith("photo_neon") for o in halo)):]
        if tubes:                                               # many soft lamps: one small table over depth for all of them, read at each pixel's own distance
            K = 36; far = 60 * (np.arange(K + 1, dtype=np.float32) / K) ** 2; q = np.zeros((3, h * w, K + 1), np.float32); d3 = d.astype(np.float32)
            for o in tubes:
                to = np.array(o.matrix_world.translation) - eye; b = d3 @ to.astype(np.float32); g = np.sqrt(np.maximum(to @ to - b * b, 0.05 ** 2)).astype(np.float32); v = (np.arctan((far[None] - b[:, None]) / g[:, None]) + np.arctan(b / g)[:, None]) * (o.data.energy / (4 * math.pi) / 9.0 / g)[:, None]
                for i in range(3):
                    q[i] += v * o.data.color[i]
            kf = np.sqrt(np.clip(dist / 60, 0, 1)) * K
            add = add + np.stack([at(c_.reshape(h, w, K + 1), kf, K) for c_ in q], -1) * dens * tint
        for o in halo[:len(halo) - len(tubes)]:                 # a glow in the air round every lamp: the nearest bulbs one by one
            to = np.array(o.matrix_world.translation) - eye; b = D @ to.astype(np.float32); g = np.sqrt(np.maximum(to @ to - b * b, 0.03 ** 2))
            add = add + (dens * o.data.energy / (4 * math.pi) / 9.0 / g * (np.arctan((np.minimum(dist, 60) - b) / g) + np.arctan(b / g)))[..., None] * np.array(o.data.color, np.float32) * tint
        for o in _shown(S):                                     # beams
            if o.type == "LIGHT" and o.data.type == "SPOT" and o.get("beam") and o.data.energy > 0:
                add = add + _beam(S, a, o, eye, D, dist, d, (h, w), at) * (dens * o["beam"] * np.array(o.data.color, np.float32) * tint)
        through()
        for o in _shown(S):
            if o.name.startswith("photo_steam"):
                _steam(out, dist, S, o, eye, d, (h, w), sorted((l for l in halo), key=lambda l: (l.matrix_world.translation - o.matrix_world.translation).length)[:8], f)
        _smoke(out, dist, S, lit, sun, power, eye, mw, cam, f, halo)
        wet = next((o for o in _shown(S) if o.name.startswith("photo_rain")), None)
        if wet:
            _rain(out, dist, wet, S, eye, mw, cam, f)
        if a["motes"] and lit:
            _motes(out, dist, a, lo, hi, eye, mw, cam, lit, power * tint, f)
        return out
    finally:
        for c, q in hid:
            c.hide_viewport = q


def _spot(o):
    """A spot lamp as numbers: place, axes, cosines of its edge, and how strongly it shines in its middle."""
    M = np.array(o.matrix_world, np.float64)[:3, :3]; M = M / np.linalg.norm(M, axis=0); h = o.data.spot_size / 2
    return np.array(o.matrix_world.translation), M, math.cos(h), math.cos(h * (1 - 0.8 * o.data.spot_blend)), math.tan(min(h, 1.45)), o.data.energy / (4 * math.pi ** 2)


def _beam(S, a, o, eye, D, dist, d, hw, at, deep=40, n=300):
    """The light one lamp's beam sends to the lens from the damp or dusty air it crosses, with the shadows cut into it."""
    P, M, c0, c1, tn, I = _spot(o); still, live = _blockers(S, bpy.context.evaluated_depsgraph_get()); key = (o.name, id(still))
    g1, g2 = np.meshgrid(np.linspace(-tn, tn, n), np.linspace(-tn, tn, n)); V = np.stack([g1.ravel(), g2.ravel(), -np.ones(n * n)], 1); V = (V / np.linalg.norm(V, axis=1, keepdims=True)) @ M.T
    if key not in _SHADE:
        _SHADE[key] = _cast([still] if still else [], P + V * 0.1, V, 1e3)
    z = np.minimum(_SHADE[key], _cast([live], P + V * 0.1, V, 1e3)) if live else _SHADE[key]; z = z + 0.12
    to = P - eye; b = d @ to; g = np.sqrt(np.maximum(to @ to - b * b, 0.02 ** 2)); far = np.minimum(np.percentile(dist, 99.5) + 0.5, 60.0); t0, t1 = np.arctan(-b / g), np.arctan((far - b) / g)
    yy, xx = np.divmod(np.arange(len(d)), hw[1]); jit = (np.array((0, 5, 7, 6, 2, 4, 3, 8, 1))[yy % 3 * 3 + xx % 3] + 0.5) / 9      # nine neighbours share the steps, then are averaged: thin stripes stay clean
    sh = np.zeros((deep + 1, len(d)), np.float32); size = 5.5 / max(min(a["box"][3:]), 1.0)
    for k in range(deep):                                       # equal steps of angle seen from the lamp: fine near it, coarse far away
        t = b + g * np.tan(t0 + (t1 - t0) * (k + jit) / deep); p = eye + d * t[:, None]; v = p - P; r = np.linalg.norm(v, axis=1); q = v @ M; cz = -q[:, 2] / r
        e = np.clip((cz - c0) / max(c1 - c0, 1e-4), 0, 1); e = e * e * (3 - 2 * e); on = np.nonzero((e > 0) & (t > 0))[0]
        if len(on):
            w = -q[on, 2]; i = np.clip((q[on, 0] / w / tn + 1) / 2 * (n - 1), 0, n - 1.001); j = np.clip((q[on, 1] / w / tn + 1) / 2 * (n - 1), 0, n - 1.001); ii, jj = i.astype(int), j.astype(int); fi, fj = i - ii, j - jj; m = jj * n + ii; rr = r[on]
            lit = (z[m] > rr) * (1 - fi) * (1 - fj) + (z[m + 1] > rr) * fi * (1 - fj) + (z[m + n] > rr) * (1 - fi) * fj + (z[m + n + 1] > rr) * fi * fj
            c = -np.einsum("ij,ij->i", d[on], v[on]) / rr; ph = _hg(c, 0.55) * 0.75 + _hg(c, 0.0) * 0.25
            e[on] *= lit * ph * np.maximum(1 + a["wisps"] * (_noise3(p[on] * size, a["seed"]) - 0.5) * 2.6, 0.2)
            sh[k + 1, on] = e[on]
    sh = np.cumsum(sh, 0) * ((t1 - t0) / deep).astype(np.float32); h, w = hw; sh = render._box(sh.reshape(deep + 1, h, w).transpose(1, 2, 0), 1, 1)
    B = D @ to.astype(np.float32); G = np.sqrt(np.maximum(to @ to - B * B, 0.02 ** 2)).astype(np.float32); T0, T1 = np.arctan(-B / G), np.arctan((far - B) / G)
    return (at(sh, np.clip((np.arctan((dist - B) / G) - T0) / np.maximum(T1 - T0, 1e-4), 0, 1) * deep) / np.maximum(G, 0.05) * I * 3.0)[..., None]


def _rain(out, dist, wet, S, eye, mw, cam, f):
    """Rain streaks and splashes, lit by the lamps around them."""
    H, W = dist.shape; r = np.random.default_rng(77); n = int(2600 * wet["amount"]); size = np.array((9.0, 14.0, 9.0)); base = r.random((n, 3)) * size; t = f / 30; fast = r.uniform(6.0, 8.5, n)
    vel = np.stack([wet["wind"] * r.uniform(.8, 1.2, n), 0.15 * r.standard_normal(n), -fast], 1); fwd = np.array(mw.to_3x3() @ Vector((0, 0, -1))); mid = eye + fwd * 6.5
    p = (base + vel * t - (mid - size / 2)) % size + mid - size / 2; steps = 40; q = p[:, None] + vel[:, None] * np.linspace(0, 1 / 55, steps)[None, :, None]; amp = np.repeat(r.uniform(.4, 1.3, n) / steps, steps); q = q.reshape(-1, 3)
    m = int(500 * wet["amount"]); g = np.random.default_rng(9000 + f).random((m, 3)); sp = np.stack([mid[0] + (g[:, 0] - .5) * 9, mid[1] + (g[:, 1] - .5) * 13, 0.01 + g[:, 2] ** 2 * 0.05], 1)      # splashes
    q = np.concatenate([q, sp]); amp = np.concatenate([amp * 2.2, np.full(m, 0.35)])
    v = (q - eye) @ np.array(mw.to_3x3()); z = -v[:, 2]; k = cam.data.lens / cam.data.sensor_width * (H if H >= W else W); u, y = W / 2 + v[:, 0] / np.maximum(z, .01) * k, H / 2 + v[:, 1] / np.maximum(z, .01) * k
    ok = np.nonzero((z > 1.0) & (u > 3) & (u < W - 4) & (y > 3) & (y < H - 4))[0]; q, u, y, z, amp = q[ok], u[ok], y[ok], z[ok], amp[ok]; ok = dist[y.astype(int), u.astype(int)] > z; q, u, y, z, amp = q[ok], u[ok], y[ok], z[ok], amp[ok]
    L_ = np.zeros((len(q), 3), np.float32) + np.array(S.world.get("photo_hor", (0, 0, 0)), np.float32) * 0.5; view = (q - eye) / np.linalg.norm(q - eye, axis=1, keepdims=True)
    for o in _shown(S):
        if o.type == "LIGHT" and o.data.type in ("POINT", "SPOT") and o.data.energy > 0:
            P = np.array(o.matrix_world.translation); d = q - P; r2 = np.maximum((d * d).sum(1), .04); c = -(d * view).sum(1) / np.sqrt(r2); I = o.data.energy / (4 * math.pi ** 2) / r2 * (0.25 + 5.0 * np.clip(c, 0, 1) ** 6)
            if o.data.type == "SPOT":
                P, M, c0, c1, _, _ = _spot(o); e = np.clip((-(d @ M)[:, 2] / np.sqrt(r2) - c0) / max(c1 - c0, 1e-4), 0, 1); I = I * e
            L_ += I[:, None].astype(np.float32) * np.array(o.data.color, np.float32)
    s = np.clip(0.0011 * k / z, 0.45, 2.2); peak = np.minimum(0.0011 * k / z / s, 1.0) * amp * 5.0; x0, y0 = u.astype(int), y.astype(int)
    for dy in range(-2, 3):
        for dx in range(-2, 3):
            g = np.exp(-((x0 + dx + .5 - u) ** 2 + (y0 + dy + .5 - y) ** 2) / (2 * s * s)) * peak
            np.add.at(out, (y0 + dy, x0 + dx, slice(0, 3)), g[:, None].astype(np.float32) * L_)


def _motes(out, dist, a, lo, hi, eye, mw, cam, lit, power, f):
    """Specks of dust that catch the sun, floating slowly; the ones close to the lens are soft and big."""
    H, W = dist.shape; n = int(a["motes"]); r = np.random.default_rng(int(a["seed"]) + 40); base = r.random((n, 3)); ph = r.random((n, 3)) * 6.283; t = f / 30; sz = np.exp(r.normal(0, .5, n))
    p = lo + (hi - lo) * ((base + np.array((.7, .35, -.1)) * a["drift"] * t / (hi - lo)) % 1) + np.sin(ph + t * (.3 + .5 * base)) * 0.05
    q = (p - eye) @ np.array(mw.to_3x3()); z = -q[:, 2]; ok = z > 0.25; k = cam.data.lens / cam.data.sensor_width * (H if H >= W else W)
    u, v = W / 2 + q[:, 0] / np.maximum(z, .01) * k, H / 2 + q[:, 1] / np.maximum(z, .01) * k; on = lit.lit(p)
    for i in np.nonzero(ok & (on > .3) & (u > 4) & (u < W - 5) & (v > 4) & (v < H - 5))[0]:
        x, y = int(u[i]), int(v[i])
        if dist[y, x] < z[i]:
            continue
        s = 0.5 + 0.5 / z[i]; R = int(min(4, 2 * s + 1)); yy, xx = np.ogrid[-R:R + 1, -R:R + 1]; g = np.exp(-((xx + x - u[i] + .5) ** 2 + (yy + y - v[i] + .5) ** 2) / (2 * s * s))
        out[y - R:y + R + 1, x - R:x + R + 1, :3] += (g / (s * s) * sz[i] * on[i] * 0.02 / max(z[i], .6))[..., None] * power


def _grow(a, W, H):
    from PIL import Image
    return np.asarray(Image.fromarray(a, "F").resize((W, H), Image.BICUBIC))


# ---------------------------------------------------------------- the last touch on every material
def _ripen(m):
    """Scanned leaves let the sun through (a tree against the light glows), and nothing but a lamp gives off light."""
    if m.get("ph_ripe"):
        return
    if CAM["mono"]:
        _grey(m)
    m["ph_ripe"] = 1; nt = m.node_tree; N, C = nt.nodes, nt.links.new
    b = next((n for n in N if n.type == "BSDF_PRINCIPLED"), None)
    if not b:
        return
    if m.name.startswith(("face_", "buddy_")) or (b.inputs["Emission Strength"].default_value < 0.5 and not b.inputs["Emission Strength"].is_linked):
        b.inputs["Emission Strength"].default_value = 0.0       # no surface may shine by itself: only real light shapes it
    if m.name.startswith("sl_") and b.inputs["Base Color"].is_linked and b.inputs["Normal"].is_linked and not m.name.startswith(("sl_leaf", "sl_pane")):
        # grit: grain finer than the photograph itself, so a surface right in front of the lens stays sharp and rough
        g = N.new("ShaderNodeNewGeometry"); z = N.new("ShaderNodeTexNoise"); z.inputs["Scale"].default_value = 210; z.inputs["Detail"].default_value = 2.5; z.inputs["Roughness"].default_value = 0.7; C(g.outputs["Position"], z.inputs["Vector"])
        l = next(l for l in nt.links if l.to_socket == b.inputs["Base Color"]); r_ = N.new("ShaderNodeMapRange"); r_.inputs["From Min"].default_value = 0.3; r_.inputs["From Max"].default_value = 0.7; r_.inputs["To Min"].default_value = 0.80; r_.inputs["To Max"].default_value = 1.17
        C(z.outputs["Fac"], r_.inputs["Value"]); v = N.new("ShaderNodeVectorMath"); v.operation = "SCALE"; C(l.from_socket, v.inputs[0]); C(r_.outputs[0], v.inputs["Scale"]); C(v.outputs[0], b.inputs["Base Color"])
        l = next(l for l in nt.links if l.to_socket == b.inputs["Normal"]); p = N.new("ShaderNodeBump"); p.inputs["Strength"].default_value = 0.35; p.inputs["Distance"].default_value = 0.0015
        C(z.outputs["Fac"], p.inputs["Height"]); C(l.from_socket, p.inputs["Normal"]); C(p.outputs["Normal"], b.inputs["Normal"])
    if b.inputs["Alpha"].is_linked and any(k in m.name for k in LEAFY):
        l = next(l for l in nt.links if l.to_socket == b.inputs["Base Color"]) if b.inputs["Base Color"].is_linked else None
        t = N.new("ShaderNodeBsdfTranslucent"); hs = N.new("ShaderNodeHueSaturation"); hs.inputs["Hue"].default_value = 0.485; hs.inputs["Saturation"].default_value = 1.25; hs.inputs["Value"].default_value = 1.5
        if l:
            C(l.from_socket, hs.inputs["Color"])
        C(hs.outputs[0], t.inputs["Color"]); al = next(l for l in nt.links if l.to_socket == b.inputs["Alpha"]).from_socket
        for q in [l for l in nt.links if l.to_socket == b.inputs["Alpha"]]:
            nt.links.remove(q)
        b.inputs["Alpha"].default_value = 1.0
        mx, cut, tr = N.new("ShaderNodeMixShader"), N.new("ShaderNodeMixShader"), N.new("ShaderNodeBsdfTransparent"); mx.inputs["Fac"].default_value = 0.42
        o = next(n for n in N if n.type == "OUTPUT_MATERIAL")
        C(b.outputs[0], mx.inputs[1]); C(t.outputs[0], mx.inputs[2]); C(al, cut.inputs["Fac"]); C(tr.outputs[0], cut.inputs[1]); C(mx.outputs[0], cut.inputs[2]); C(cut.outputs[0], o.inputs["Surface"])


def _grey(m):
    """Takes the colour out of a material, unless it is gold (the coin buddy, coins, their glow)."""
    if not CAM.get("lamps_grey"):                               # and once, out of every lamp and sky
        CAM["lamps_grey"] = True
        for d in bpy.data.lights:
            g = sum(c * k for c, k in zip(d.color, (0.2126, 0.7152, 0.0722))); d.color = (g, g, g)
        for w in bpy.data.worlds:
            o = next((n for n in w.node_tree.nodes if n.type == "BACKGROUND"), None) if w.use_nodes else None
            l = next((l for l in w.node_tree.links if o and l.to_socket == o.inputs["Color"]), None)
            if l:
                n = w.node_tree.nodes.new("ShaderNodeRGBToBW"); w.node_tree.links.new(l.from_socket, n.inputs[0]); w.node_tree.links.new(n.outputs[0], o.inputs["Color"])
            for k in ("photo_hor", "photo_mean", "photo_sunlight"):
                if k in w:
                    v = list(w[k]); g = v[0] * 0.2126 + v[1] * 0.7152 + v[2] * 0.0722; w[k] = [g, g, g]
    if m.name.startswith(GOLD) or m.get("rxt_gold"):
        return
    nt = m.node_tree
    for n in list(nt.nodes):
        for i in n.inputs if n.type in ("BSDF_PRINCIPLED", "EMISSION", "BSDF_TRANSLUCENT", "BSDF_GLASS", "BSDF_TRANSPARENT", "BSDF_DIFFUSE", "BSDF_GLOSSY") else ():
            if i.type != "RGBA":
                continue
            l = next((l for l in nt.links if l.to_socket == i), None)
            if l:
                b = nt.nodes.new("ShaderNodeRGBToBW"); nt.links.new(l.from_socket, b.inputs[0]); nt.links.new(b.outputs[0], i)
            else:
                c = i.default_value; g = c[0] * 0.2126 + c[1] * 0.7152 + c[2] * 0.0722; i.default_value = (g, g, g, c[3])


GOLD = ("face_", "buddy_rim", "m_gold", "m_FFC43D", "film_coin", "film_ring", "rays")
LEAFY = ("leaves", "leaf", "grass", "shrub", "plant", "fern", "nettle", "dandelion", "celandine", "periwinkle", "weed", "moss", "ivy", "flower")


# ---------------------------------------------------------------- helpers
def plain(col, rough=0.6, metal=0.0, name=None):
    n = name or f"ph_{col}_{rough}_{metal}"
    if n in bpy.data.materials:
        return bpy.data.materials[n]
    m = bpy.data.materials.new(n); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = kit.rgb(col); b.inputs["Roughness"].default_value = rough; b.inputs["Metallic"].default_value = metal
    return m


def _obj(name, me, m=None):
    if m:
        me.materials.append(m)
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
    return o


def _chips(p, size, m, rng, name="chips", flat=1.0, aspect=1.0):
    """Many tiny bent quads, one mesh: crumbs, paper bits, dust, dead leaves."""
    n = len(p); size = np.broadcast_to(size, n)
    q = [Euler((rng.normal(0, 0.35 * flat), rng.normal(0, 0.35 * flat), rng.uniform(0, 6.283))).to_matrix() for _ in range(n)]
    R = np.array(q, np.float32); sq = np.array([(-1, -aspect, 0), (0.1, -aspect * 1.1, 0.35), (1, -aspect, 0), (1, aspect, 0.1), (0, aspect * 1.15, 0.45), (-1, aspect, 0.15)], np.float32)
    v = np.einsum("nij,kj->nki", R, sq) * (size[:, None, None] * rng.uniform(0.7, 1.3, (n, 6, 1))) + np.asarray(p)[:, None]
    i = np.arange(n)[:, None] * 6
    me = bpy.data.meshes.new(name); me.from_pydata(v.reshape(-1, 3).tolist(), [], np.concatenate([i + [0, 1, 4, 5], i + [1, 2, 3, 4]]).tolist())
    return _obj(name, me, m)


# ---------------------------------------------------------------- a room the sun can enter
def room(width=3.6, depth=3.4, height=2.9, back=2.6, wall=("worn_plaster_wall", "D8D0BC"), dado=None, dado_h=1.25,
         floor=("old_mosaic_floor", None), ceiling="E4DDCB", windows=((-1, 1.6, 1.6, 1.1, 1.2),), bars="grille", frame="wood_peeling_paint_weathered",
         reveal=0.28, floor_size=1.6, polish=0.0):
    """A closed room with thick walls and real openings, for photo.light("window_shafts"): the sun and the sky
    come in only through the windows, so walls away from them fall into true shade. The far wall is at
    y = depth, the wall behind the camera at y = -back.
      windows: (side, position along the wall, centre height, width, height), side -1 left wall, 1 right, 0 far wall.
      bars: "grille" (iron rods), "cross" (wooden cross bars), "slats" (a blind that throws stripes), None.
      polish: 0 a dull floor, 0.2 mopped and shiny, below 0 dusty.
      dado: (surface, tint) for the oil-painted lower wall of an old house, dado_h metres high."""
    B = L._Boxes(); W, D, H, y0 = width, depth, height, -back; T = reveal
    wm = L.surface(wall[0], 2.2, tint=wall[1], keep=0.45, dirt=0.6); fr = L.surface(frame, 1.1); iron = plain("2A2623", 0.55, 0.6)
    dm = L.surface(dado[0], 1.8, tint=dado[1], keep=0.5, dirt=0.5, rough=-0.25) if dado else None

    def slab(side, a0, a1, z0, z1, m, t=T, out=0.0):
        a, z, sa, sz = (a0 + a1) / 2, (z0 + z1) / 2, a1 - a0, z1 - z0
        if sa <= 1e-3 or sz <= 1e-3:
            return
        if side == 0:
            B.box((a, D + t / 2 - out, z), (sa, t, sz), m)
        else:
            B.box((side * (W / 2 + t / 2 - out), a, z), (t, sa, sz), m)

    for side, lo, hi in ((-1, y0, D), (1, y0, D), (0, -W / 2, W / 2)):
        ws = sorted(w for w in windows if w[0] == side)
        for m, z0, z1, out in ([(wm, 0, H, 0.0)] + ([(dm, 0, dado_h, 0.004)] if dm else [])):
            x = lo
            for _, c, zc, w, h in ws:
                slab(side, x, c - w / 2, z0, z1, m, out=out); x = c + w / 2
                slab(side, c - w / 2, c + w / 2, z0, min(z1, zc - h / 2), m, out=out)
                slab(side, c - w / 2, c + w / 2, max(z0, zc + h / 2), z1, m, out=out)
            slab(side, x, hi, z0, z1, m, out=out)
        for _, c, zc, w, h in ws:
            def bar(a, z, sa, sz, d, t, m):                     # d: how far out in the wall
                B.box((a, D + d, z) if side == 0 else (side * (W / 2 + d), a, z), (sa, t, sz) if side == 0 else (t, sa, sz), m)
            for q in (-1, 1):
                bar(c + q * (w / 2 - 0.03), zc, 0.06, h, T * 0.6, 0.08, fr); bar(c, zc + q * (h / 2 - 0.03), w, 0.06, T * 0.6, 0.08, fr)
            bar(c, zc - h / 2 - 0.015, w + 0.12, 0.035, T / 2 - 0.05, T + 0.08, L.surface("concrete_floor_worn_001", 1.0))
            if bars == "grille":
                n = max(3, round(w / 0.13))
                for k in range(1, n):
                    bar(c - w / 2 + k * w / n, zc, 0.012, h, T * 0.6, 0.012, iron)
                for q in (-0.3, 0.02, 0.32):
                    bar(c, zc + q * h, w, 0.022, T * 0.6, 0.006, iron)
            elif bars == "cross":
                bar(c, zc, 0.045, h, T * 0.6, 0.05, fr); bar(c, zc + h * 0.12, w, 0.045, T * 0.6, 0.05, fr)
            elif bars == "slats":
                n = int(h / 0.058); br = random.Random(n); sm = plain("CFC7B6", 0.5)
                for k in range(n):                              # nearly flat slats: half the light gets through, in stripes; one or two hang askew
                    z, tilt, sag = zc - h / 2 + (k + .5) * h / n, br.gauss(0.1, 0.03), br.choice((0, 0, 0, 0, 0, 0, 0, .012, -.02)) if 2 < k < n - 3 else 0
                    g = Matrix.LocRotScale(Vector((c, D + 0.05, z)) if side == 0 else Vector((side * (W / 2 + 0.05), c, z)),
                                           Euler((-tilt, sag, 0) if side == 0 else (sag, side * tilt, 0)).to_quaternion(), Vector((w - .02, 0.05, 0.002) if side == 0 else (0.05, w - .02, 0.002)))
                    bmesh.ops.create_cube(B._bm(sm), size=1, matrix=g)
                bar(c, zc + h / 2 - 0.02, w - .01, 0.045, 0.05, 0.055, sm); bar(c, zc - h / 2 + 0.012, w - .02, 0.016, 0.05, 0.05, sm)
                for q in (-0.36, 0.36):
                    bar(c + q * w, zc, 0.004, h, 0.022, 0.004, sm); bar(c + q * w, zc, 0.004, h, 0.078, 0.004, sm)
            d = bpy.data.lights.new("portal", "AREA"); d.shape = "RECTANGLE"; d.size, d.size_y = w, h; d.cycles.is_portal = True      # tells the renderer where daylight enters
            o = bpy.data.objects.new("portal", d); bpy.context.scene.collection.objects.link(o)
            o.location = (c, D + T, zc) if side == 0 else (side * (W / 2 + T), c, zc)
            o.rotation_euler = Vector((0, 1, 0) if side == 0 else (side, 0, 0)).to_track_quat("Z", "Y").to_euler()
            if side:
                d.size, d.size_y = w, h
    B.box((0, y0 - T / 2, H / 2), (W, T, H), wm)
    ym, yl = (D + y0) / 2, D - y0
    B.box((0, ym, -0.05), (W + T, yl + T, 0.1), L.surface(floor[0], floor_size, tint=floor[1], keep=0.6, rough=-polish, relief=0.6))
    B.box((0, ym, H + 0.1), (W + 2 * T, yl + 2 * T, 0.2), L.surface("painted_plaster_wall", 2.6, tint=ceiling, keep=0.2, relief=0.5))
    B.flush("photo_room")
    return dict(width=W, depth=D, height=H)


# ---------------------------------------------------------------- lived-in detail
def cable(pts, r=0.006, col="191817", sag=0.08, wob=0.0, seed=1, m=None):
    """A real cable, wire, rope or hose through the given points, hanging by `sag` metres between them.
    wob: how carelessly it lies (metres)."""
    rng = random.Random(seed); cu = bpy.data.curves.new("cable", "CURVE"); cu.dimensions = "3D"; cu.bevel_depth = r; cu.bevel_resolution = 2
    out = []
    for a, b in zip(pts, pts[1:]):
        a, b = Vector(a), Vector(b); n = max(4, int((b - a).length / 0.12) if wob else 12)
        for k in range(n):
            u = k / n; p = a.lerp(b, u); p.z -= 4 * sag * u * (1 - u)
            if wob and 0 < k:
                p += Vector((rng.gauss(0, wob), rng.gauss(0, wob), 0))
            out.append(p)
    out.append(Vector(pts[-1]))
    s = cu.splines.new("NURBS" if wob else "POLY"); s.points.add(len(out) - 1); s.use_endpoint_u = True
    for q, p in zip(s.points, out):
        q.co = (*p, 1)
    cu.materials.append(m or plain(col, 0.5)); o = bpy.data.objects.new("cable", cu); bpy.context.scene.collection.objects.link(o)
    return o


def wires(posts, n=9, sag=0.5, seed=1, drops=0.35):
    """The overhead tangle of a real street: n cables from post to post [(x, y, z), ...], each at its own
    height, slack and thickness, with loops and drops to the houses."""
    rng = random.Random(seed)
    for a, b in zip(posts, posts[1:]):
        for k in range(n):
            j = lambda: Vector((rng.uniform(-0.25, 0.25), rng.uniform(-0.1, 0.1), rng.uniform(-1.1, 0.15)))
            cable([Vector(a) + j(), Vector(b) + j()], rng.choice((0.006, 0.009, 0.013, 0.02)), sag=sag * rng.uniform(0.3, 1.7), seed=rng.randrange(9999))
            if rng.random() < drops:
                p = Vector(a).lerp(Vector(b), rng.random()); sd = 1 if p.x < 0 else -1
                cable([p + Vector((0, 0, -sag * 0.5)), (p.x - sd * rng.uniform(1.5, 3.5), p.y + rng.uniform(-2, 2), p.z - rng.uniform(0.3, 1.6))], 0.006, sag=0.25)
        for _ in range(2):                                                      # coiled spare cable by the post
            c = Vector(a) + Vector((rng.uniform(-0.2, 0.2), -0.1, rng.uniform(-1.6, -0.6)))
            cable([c + Vector((math.cos(t) * 0.17, rng.uniform(-0.02, 0.02), math.sin(t) * 0.2)) for t in np.linspace(0, 12, 26)], 0.007, sag=0)


def stains(x0, x1, y, z0, z1, n=7, facing=-1, side=False, seed=1, col="2A2018", strength=0.55):
    """Rain and rust streaks running down a wall (a wall at depth y; side=True: a side wall at x = y,
    spanning x0..x1 in depth). facing: which way the wall looks along that axis."""
    rng = random.Random(seed); key = f"photo_stain_{col}_{strength}"
    m = bpy.data.materials.get(key)
    if not m:
        m = bpy.data.materials.new(key); m.use_nodes = True; m["rxt_up"] = 1; nt = m.node_tree; N, C = nt.nodes, nt.links.new; b = N["Principled BSDF"]
        b.inputs["Base Color"].default_value = kit.rgb(col); b.inputs["Roughness"].default_value = 0.9
        uv = N.new("ShaderNodeTexCoord"); sp = N.new("ShaderNodeSeparateXYZ"); C(uv.outputs["UV"], sp.inputs[0])
        geo = N.new("ShaderNodeNewGeometry"); mp = N.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (26, 26, 1.5); C(geo.outputs["Position"], mp.inputs["Vector"])
        nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 1.0; nz.inputs["Detail"].default_value = 5; C(mp.outputs["Vector"], nz.inputs["Vector"])
        def math_(op, a, v):
            k = N.new("ShaderNodeMath"); k.operation = op; k.use_clamp = True
            for i, x in enumerate((a, v)):
                (C(x, k.inputs[i]) if hasattr(x, "is_linked") else setattr(k.inputs[i], "default_value", x))
            return k.outputs[0]
        ed = N.new("ShaderNodeMath"); ed.operation = "PINGPONG"; ed.inputs[1].default_value = 0.5; C(sp.outputs["X"], ed.inputs[0])
        st = N.new("ShaderNodeMapRange"); st.inputs["From Min"].default_value = 0.40; st.inputs["From Max"].default_value = 0.95; C(nz.outputs["Fac"], st.inputs["Value"])
        al = math_("MULTIPLY", math_("MULTIPLY", st.outputs["Result"], math_("MULTIPLY", ed.outputs[0], 3.5)), math_("MULTIPLY", math_("POWER", sp.outputs["Y"], 1.4), strength * 1.6))
        C(al, b.inputs["Alpha"])
    vs, fs, uvs = [], [], []
    for _ in range(n):
        w, h = rng.uniform(0.12, 0.5), rng.uniform(0.25, 1.0) * (z1 - z0); c = rng.uniform(x0, x1); t = z1 - rng.uniform(0, 0.15) * (z1 - z0); k = len(vs); off = y + facing * rng.uniform(0.003, 0.006)
        for a, zz, u in ((c - w / 2, t - h, (0, 0)), (c + w / 2, t - h, (1, 0)), (c + w / 2, t, (1, 1)), (c - w / 2, t, (0, 1))):
            vs.append((off, a, zz) if side else (a, off, zz)); uvs.append(u)
        fs.append((k, k + 1, k + 2, k + 3))
    me = bpy.data.meshes.new("stains"); me.from_pydata(vs, [], fs); ul = me.uv_layers.new()
    ul.data.foreach_set("uv", [c for u in uvs for c in u])
    o = _obj("stains", me, m); o.visible_shadow = False
    return o


def litter(area, n=220, z=0.004, seed=1, kind="floor", keep=()):
    """What nobody swept: crumbs, grit, paper bits and dry leaves, thicker along the edges of
    area=(x0, x1, y0, y1). kind: floor, street, garden."""
    rng = np.random.default_rng(seed); x0, x1, y0, y1 = area
    cols = {"floor": ("7D7264", "5B5044", "9C917F"), "street": ("6E6457", "B9AF9D", "4A3B2B"), "garden": ("8A5A2C", "A9793F", "5C4526")}[kind]
    for c in cols:
        k = n // len(cols); u = rng.beta(0.55, 0.55, k) if kind != "garden" else rng.random(k)
        p = np.column_stack([x0 + (x1 - x0) * u, y0 + (y1 - y0) * rng.random(k), np.full(k, z)])
        for a, b, r in keep:
            p = p[np.hypot(p[:, 0] - a, p[:, 1] - b) > r]
        big = {"floor": 0.0026, "street": 0.009, "garden": 0.013}[kind]
        _chips(p, big * np.exp(np.clip(rng.normal(0, 0.45, len(p)), -1, .8)), plain(c, 0.85), rng, "litter")


VESSEL = {   # (radius, height) round the middle, in metres
    "tumbler": [(0, 0), (.026, 0), (.028, .004), (.036, .098), (.038, .1), (.035, .1), (.026, .006), (0, .006)],
    "jar": [(0, 0), (.058, 0), (.062, .005), (.062, .15), (.058, .155), (.064, .157), (.064, .185), (.06, .19), (.014, .193), (.012, .205), (0, .207)],
    "pot": [(0, 0), (.07, 0), (.11, .02), (.128, .07), (.12, .12), (.1, .14), (.126, .155), (.122, .158), (.095, .142), (.115, .12), (.12, .07), (.1, .025), (0, .012)],
    "thali": [(0, 0), (.135, 0), (.14, .004), (.15, .022), (.153, .022), (.143, .002), (0, -.001)][::-1],
    "bowl": [(0, 0), (.035, 0), (.052, .012), (.06, .042), (.062, .042), (.054, .01), (.03, .003), (0, .003)],
    "kadhai": [(0, 0), (.06, .003), (.12, .03), (.15, .075), (.158, .077), (.155, .072), (.125, .026), (.06, -.002), (0, -.004)][::-1],
    "bottle": [(0, 0), (.036, 0), (.04, .006), (.04, .16), (.03, .2), (.014, .225), (.014, .265), (.016, .268), (.016, .28), (0, .28)],
}


def vessel(kind, loc, m=None, s=1.0, rot=(0, 0, 0)):
    """Everyday turned things the scan library lacks: tumbler, jar (steel dabba), pot, thali, bowl, kadhai,
    bottle. m: a material (default used steel); try photo.steel("B87B3E") brass, plain("3E5A33", .08) glass."""
    key = "vessel_" + kind; me = bpy.data.meshes.get(key)
    if not me:
        pr = VESSEL[kind]; n = 40; vs = [(r * math.cos(6.28319 * k / n), r * math.sin(6.28319 * k / n), z) for r, z in pr for k in range(n)]
        fs = [(i * n + k, i * n + (k + 1) % n, (i + 1) * n + (k + 1) % n, (i + 1) * n + k) for i in range(len(pr) - 1) for k in range(n)]
        me = bpy.data.meshes.new(key); me.from_pydata(vs, [], fs); bm = bmesh.new(); bm.from_mesh(me)
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
        me.shade_smooth(); me.set_sharp_from_angle(angle=0.7); me.materials.append(steel())
    o = _obj(key, me); o.location = loc; o.scale = (s, s, s); o.rotation_euler = rot
    if m:
        o.material_slots[0].link = "OBJECT"; o.material_slots[0].material = m
    return o


def steel(col="B9B7B1", rough=0.24):
    """Kitchen metal that has been scrubbed for years: smudges and fine turning marks, never a mirror."""
    n = f"ph_steel_{col}_{rough}"
    if n in bpy.data.materials:
        return bpy.data.materials[n]
    m = plain(col, rough, 1.0, n); m["rxt_up"] = 1; nt = m.node_tree; N, C = nt.nodes, nt.links.new; b = N["Principled BSDF"]; tc = N.new("ShaderNodeTexCoord")
    a = N.new("ShaderNodeTexNoise"); a.inputs["Scale"].default_value = 22; a.inputs["Detail"].default_value = 5; C(tc.outputs["Object"], a.inputs["Vector"])
    mp = N.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (6, 6, 900); C(tc.outputs["Object"], mp.inputs["Vector"])
    l = N.new("ShaderNodeTexNoise"); C(mp.outputs["Vector"], l.inputs["Vector"])
    r = N.new("ShaderNodeMapRange"); r.inputs["From Min"].default_value = .35; r.inputs["From Max"].default_value = .7; r.inputs["To Min"].default_value = rough * .7; r.inputs["To Max"].default_value = rough + .22
    C(a.outputs["Fac"], r.inputs["Value"]); C(r.outputs["Result"], b.inputs["Roughness"])
    bp = N.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = .05; bp.inputs["Distance"].default_value = .002; C(l.outputs["Fac"], bp.inputs["Height"]); C(bp.outputs["Normal"], b.inputs["Normal"])
    return m


def cloth(kind, loc, surface="hessian_230", tint=None, rz=0.0, s=1.0, size=0.5, sheen=0.25):
    """Real folded cloth (simulated once, stored in the set library): bed (a slept-in sheet over a 1.6 x
    2.0 m bed whose top centre is loc), table (over a 0.9 x 0.6 m top), towel (over a rail running along x),
    heap (dropped on the floor), line (washing pinned up, 0.95 x 1.15 m, its top centre at loc)."""
    key = f"cloth_{kind}_{surface}_{tint}_{size}"
    me = bpy.data.meshes.get(key)
    if not me:
        d = np.load(L.HERE / "cloth" / f"{kind}.npz"); me = bpy.data.meshes.new(key)
        me.from_pydata(d["co"].astype(float).tolist(), [], d["faces"].tolist()); me.shade_smooth()
        m = L.surface(surface, size, tint=tint, keep=0.3, sheen=sheen, coords="object", name=key + "_m"); me.materials.append(m)
    o = _obj(key, me); md = o.modifiers.new("thick", "SOLIDIFY"); md.thickness = 0.004
    if kind == "bed" or kind == "table":
        md = o.modifiers.new("smooth", "SUBSURF"); md.levels = md.render_levels = 1
    o.location = loc; o.rotation_euler = (0, 0, rz); o.scale = (s, s, s)
    return o


def road_paint(pts, w=0.12, z=0.006, col="D9D5C8", wear=0.5, seed=1):
    """Painted lines on a road or floor, cracked and rubbed away by wheels: a strip through pts [(x, y), ...]."""
    key = f"photo_paint_{col}_{wear}"; m = bpy.data.materials.get(key)
    if not m:
        m = bpy.data.materials.new(key); m.use_nodes = True; m["rxt_up"] = 1; nt = m.node_tree; N, C = nt.nodes, nt.links.new; b = N["Principled BSDF"]
        b.inputs["Base Color"].default_value = kit.rgb(col); b.inputs["Roughness"].default_value = 0.75
        g = N.new("ShaderNodeNewGeometry"); a = N.new("ShaderNodeTexNoise"); a.inputs["Scale"].default_value = 38; a.inputs["Detail"].default_value = 6; a.inputs["Roughness"].default_value = 0.75
        e = N.new("ShaderNodeTexNoise"); e.inputs["Scale"].default_value = 1.7; C(g.outputs["Position"], a.inputs["Vector"]); C(g.outputs["Position"], e.inputs["Vector"])
        s = N.new("ShaderNodeMath"); s.operation = "MULTIPLY_ADD"; s.inputs[1].default_value = 0.9; C(e.outputs["Fac"], s.inputs[0]); C(a.outputs["Fac"], s.inputs[2])
        r = N.new("ShaderNodeMapRange"); r.inputs["From Min"].default_value = 0.72 + 0.3 * wear; r.inputs["From Max"].default_value = 0.78 + 0.3 * wear; r.inputs["To Max"].default_value = 0.95
        C(s.outputs[0], r.inputs["Value"]); C(r.outputs["Result"], b.inputs["Alpha"])
    vs, fs = [], []
    for p, q in zip(pts, pts[1:]):
        p, q = Vector((*p, z)), Vector((*q, z)); d = (q - p).normalized(); s = Vector((-d.y, d.x, 0)) * w / 2; k = len(vs)
        vs += [p - s, p + s, q + s, q - s]; fs.append((k, k + 1, k + 2, k + 3))
    me = bpy.data.meshes.new("road_paint"); me.from_pydata([tuple(v) for v in vs], [], fs)
    return _obj("road_paint", me, m)


# ---------------------------------------------------------------- nature
_SPLIT = {}


def _plants(mid):
    """A scanned plant sheet cut into its separate plants: [mesh, ...], each standing at its own root."""
    if mid in _SPLIT and _SPLIT[mid] and _SPLIT[mid][0].name in bpy.data.meshes:
        return _SPLIT[mid]
    me = L._mesh(mid); n = len(me.vertices); co = np.empty(n * 3, np.float32); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3)
    order = np.argsort(co[:, 0]); x = co[order, 0]; cut = np.nonzero(np.diff(x) > 0.012)[0]
    lab = np.zeros(n, int); lab[order] = np.searchsorted(cut, np.arange(n), side="left")
    out = []
    for k in range(lab.max() + 1):
        idx = np.nonzero(lab == k)[0]
        if len(idx) < 12:
            continue
        c = me.copy(); c.name = f"{mid}_p{k}"; bm = bmesh.new(); bm.from_mesh(c); bm.verts.ensure_lookup_table()
        bmesh.ops.delete(bm, geom=[bm.verts[int(i)] for i in np.nonzero(lab != k)[0]], context="VERTS")
        lo = co[idx].min(0); mid_ = (co[idx].min(0) + co[idx].max(0)) / 2
        bmesh.ops.translate(bm, verts=bm.verts, vec=(-mid_[0], -mid_[1], -lo[2])); bm.to_mesh(c); bm.free(); out.append(c)
    _SPLIT[mid] = out
    return out


MIX = {      # what grows together: (plant, share, scale, how clumped 0..1)
    "meadow": (("grass_medium_01", 6, 1.2, .5), ("grass_medium_02", 4, 1.15, .5), ("grass_bermuda_01", 5, 1.2, .2), ("dandelion_01", 1, 1.1, .7), ("celandine_01", 1.2, 1.1, .8), ("nettle_plant", .6, 1.4, .9), ("weed_plant_02", 1.5, 1.2, .5)),
    "overgrown": (("grass_medium_02", 5, 1.7, .6), ("grass_medium_01", 5, 1.7, .5), ("nettle_plant", 2, 2.0, .8), ("periwinkle_plant", 2.4, 1.3, .9), ("shrub_01", 1.0, 1.4, .8), ("weed_plant_02", 2, 1.5, .4), ("celandine_01", 1.5, 1.3, .8)),
    "lawn": (("grass_bermuda_01", 8, 1.0, .1), ("weed_plant_02", 1, .9, .5), ("dandelion_01", .5, .9, .8)),
    "cracks": (("grass_bermuda_01", 3, 1.0, .8), ("weed_plant_02", 3, 1.0, .8), ("grass_medium_01", 1, .8, .9), ("shrub_sorrel_01", 1, 1.3, .8)),
}


def cover(area, mix="meadow", density=14, seed=1, keep=(), z=0.0, scale=1.0, dry=0.0):
    """Living ground: real scanned plants over area=(x0, x1, y0, y1), growing in clumps and gaps, no two
    turned alike. density: plants per square metre near the lens (use 3 to 5 beyond 12 m). dry: share of
    straw-coloured plants (0 spring, 0.6 late summer). mix: MIX. Put earth, not flat green, underneath."""
    rng = np.random.default_rng(seed); x0, x1, y0, y1 = area; tot = sum(m[1] for m in MIX[mix]); n = int((x1 - x0) * (y1 - y0) * density); made = 0
    par = bpy.context.scene.collection
    for mid, share, sc, clump in MIX[mix]:
        ps = _plants(mid)
        if dry:
            hay = [L._washed(m, "A58A52") for m in ps[0].materials]
        off = float(rng.uniform(0, 99))
        for _ in range(int(n * share / tot)):
            for _try in range(5):
                x, y = float(rng.uniform(x0, x1)), float(rng.uniform(y0, y1))
                if noise.noise((x * 0.9 + off, y * 0.9, off)) * 1.3 + 0.5 > clump * float(rng.random()) + 0.25 * clump:
                    break
            if any(math.hypot(x - a, y - b) < r * float(rng.uniform(0.85, 1.1)) for a, b, r in keep):
                continue
            o = bpy.data.objects.new("cover", ps[int(rng.integers(len(ps)))]); par.objects.link(o)
            o.location = (x, y, z - 0.01); o.rotation_euler = (float(rng.normal(0, .09)), float(rng.normal(0, .09)), float(rng.uniform(0, 6.283)))
            o.scale = (sc * scale * float(np.exp(rng.normal(0, .28))),) * 3; made += 1
            if dry and rng.random() < dry:
                for i, h in enumerate(hay):
                    o.material_slots[i].link = "OBJECT"; o.material_slots[i].material = h
    return made


def tree(loc, h=6.0, kind=0, rz=0.0, full=2):
    """A scanned broadleaf tree with its real leaves (kind 0 or 1). Copies share one mesh. full: how many more
    layers of its own leaves thicken the crown (0 = a thin dry-season tree)."""
    mid = ("tree_small_02", "island_tree_02")[kind % 2]
    o = L.prop(mid, (loc[0], loc[1], loc[2] - 0.055 * h), rz=rz, h=h)      # the scan's cut root plate goes underground
    if full:
        me = bpy.data.meshes.get(mid + "_crown")
        if not me:
            me = o.data.copy(); me.name = mid + "_crown"; leaf = [i for i, m in enumerate(me.materials) if "leaves" in m.name]
            bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.delete(bm, geom=[q for q in bm.faces if q.material_index not in leaf], context="FACES"); bm.to_mesh(me); bm.free()
        for k in range(full):
            c = bpy.data.objects.new("crown", me); bpy.context.scene.collection.objects.link(c); c.location = o.location; g = o.scale[0]
            c.rotation_euler = (0.05 - 0.09 * k, 0.04, rz + 1.9 + 1.7 * k); c.scale = (g * (1.0 - 0.1 * k), g * (1.0 - 0.1 * k), g * (1.03 - 0.05 * k)); c["photo_far"] = 1
    return o


def horizon(r=48.0, col="5E6B3A", haze="8FA3B8", seed=1, trees=46, ground=("brown_mud_leaves_01", None), centre=(0.0, 0.0), clear=()):
    """The end of the world, hidden. Call it in EVERY open-air place: ground that runs on for 600 m, a ring of
    real trees and undergrowth r metres away on all sides, and two wooded ridges fading into haze behind it,
    so no shot, whichever way it looks, sees where the set stops. Let roads bend away before the ring
    (photo.bend); keep houses and props inside it. clear: points of a road to keep free of trees."""
    rng = random.Random(seed); cx, cy = centre
    if ground:
        kit.plane((cx, cy, -0.05), (1200, 1200), L.surface(ground[0], 3.2, tint=ground[1], keep=0.8))
    at = lambda t, d: (cx + d * math.sin(t), cy + d * math.cos(t))
    free = lambda p, w: all(math.hypot(p[0] - q[0], p[1] - q[1]) > w for q in clear)
    for k in range(trees):
        p = at(6.28319 * (k + rng.random() * 0.9) / trees, r + rng.uniform(0, 12))
        if free(p, 4.2):
            tree((*p, 0), rng.uniform(7, 12), k, rz=rng.uniform(0, 6.28))["photo_far"] = 1
    made = [L.bush((0, 0, 0), 1.0, seed=seed + k, leaves=1100, col=col) for k in range(4)]
    n = int(r * 6.28 / 1.9)
    for k in range(n):
        src = made[k % 4]; o = src if k < 4 else bpy.data.objects.new("far_bush", src.data)
        if k >= 4:
            bpy.context.scene.collection.objects.link(o)
        o.location = (*at(6.28319 * (k + rng.random()) / n, r - 1.5 + rng.uniform(0, 9)), 0 if free(at(6.28319 * k / n, r), 4.6) else -9); o.rotation_euler = (0, 0, rng.uniform(0, 6.28)); g = rng.uniform(1.3, 2.7); o.scale = (g, g, g * rng.uniform(.8, 1.1)); o["photo_far"] = 1
    a, b = np.array(kit.rgb(col)[:3]) * 0.3, np.array(kit.rgb(haze)[:3])
    for i, (near, deep, high, mist) in enumerate(((r + 13, 70, 9, 0.05), (r + 130, 130, 30, 0.16))):      # wooded slopes: a canopy of lumpy crowns
        n, rows = 1000, 34; vs, fs = [], []
        for j in range(rows):
            u = j / (rows - 1); d = near + deep * u
            for k in range(n):
                t = 6.28319 * (k + 0.5 * (j % 2)) / n; q = Vector((math.sin(t), math.cos(t), 0)) * d; o = Vector((seed, i * 7.7, 0)); f = 1 if i == 0 else 0.5
                h = high * (0.75 + 0.6 * noise.noise(q * 0.012 + o)) * math.sin(u * math.pi * 0.55) + (noise.noise(q * 0.16 * f + o) * 1.8 + noise.noise(q * 0.6 * f + o) * 1.1) / f * min(1, u * 6)
                vs.append((cx + q.x, cy + q.y, h - 0.4))
                if i == 0 and rng.random() < 0.010 and free((cx + q.x, cy + q.y), 5):      # real trees make the wood; the slope only shows between them
                    tree(vs[-1], rng.uniform(6, 11), k, rz=rng.uniform(0, 6.28))["photo_far"] = 1
        for j in range(rows - 1):
            for k in range(n):
                w = (k + 1) % n; fs.append((j * n + k, (j + 1) * n + k, (j + 1) * n + w, j * n + w))
        m = plain("5E6B3A", 0.95, name=f"photo_ridge_{i}_{col}_{haze}"); m["rxt_up"] = 1; c = a * (1 - mist) + b * mist; nt = m.node_tree
        bs = nt.nodes["Principled BSDF"]; bs.inputs["Specular IOR Level"].default_value = 0.0
        g = nt.nodes.new("ShaderNodeNewGeometry"); nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 0.9; nz.inputs["Detail"].default_value = 6; nz.inputs["Roughness"].default_value = 0.8
        rp = nt.nodes.new("ShaderNodeValToRGB"); rp.color_ramp.elements[0].position = 0.36; rp.color_ramp.elements[1].position = 0.66
        rp.color_ramp.elements[0].color = (*(c * (0.3 + mist)), 1); rp.color_ramp.elements[1].color = (*(c * 1.6), 1)
        nt.links.new(g.outputs["Position"], nz.inputs["Vector"]); nt.links.new(nz.outputs["Fac"], rp.inputs["Fac"]); nt.links.new(rp.outputs["Color"], bs.inputs["Base Color"])
        me = bpy.data.meshes.new("ridge"); me.from_pydata(vs, [], fs); me.shade_smooth(); _obj("ridge", me, m)["photo_far"] = 1


def bend(y0=-8.0, y1=70.0, start=16.0, turn=14.0, x=0.0, step=2.0):
    """Points of a road that runs straight ahead and then bends out of sight: [(x, y), ...]. turn: how many
    metres it has moved sideways by y1 (negative = to the left). Use it for road, road_paint and planting."""
    return [(x + turn * max(0.0, (y - start) / (y1 - start)) ** 2, y) for y in np.arange(y0, y1 + step, step).tolist()]


def road(pts, width=4.6, surface="asphalt_02", size=3.0, z=0.0, relief=0.35, tint=None):
    """A road or path along the points (see bend): cracked grey asphalt; "worn_asphalt" (size 1.7) is rougher and browner."""
    vs = []
    for i, p in enumerate(pts):
        a, b = Vector((*pts[max(0, i - 1)], 0)), Vector((*pts[min(len(pts) - 1, i + 1)], 0)); d = (b - a).normalized(); n = Vector((-d.y, d.x, 0)) * width / 2
        vs += [tuple(Vector((*p, z)) + n), tuple(Vector((*p, z)) - n)]
    me = bpy.data.meshes.new("road"); me.from_pydata(vs, [], [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(len(pts) - 1)])
    return _obj("road", me, L.surface(surface, size, relief=relief, tint=tint, keep=0.5))


def ivy(p0, p1, up=2.6, normal=(0, -1, 0), density=420, col="3F5A2A", seed=1, reach=0.85):
    """Climbing leaves over a wall whose foot runs from p0 to p1 (x, y), up to `up` metres, thinning out in
    fingers towards the top. normal: which way the wall faces."""
    rng = np.random.default_rng(seed); a, b, nv = Vector((*p0, 0)), Vector((*p1, 0)), Vector(normal); w = (b - a).length; n = int(w * up * density); P, S_ = [], []
    for _ in range(n):
        u, v = float(rng.random()), float(rng.random()) ** 1.25
        top = reach * (0.55 + 0.75 * noise.noise((u * w * 1.1, seed * 3.1, 0)) + 0.35 * noise.noise((u * w * 4, seed, 5)))
        if v < top:
            P.append(a.lerp(b, u) + nv * float(rng.uniform(0.02, 0.10)) + Vector((0, 0, v * up))); S_.append(float(rng.uniform(0.022, 0.05)))
    q = nv.to_track_quat("Z", "Y"); vs, fs, tone = [], [], []
    shape = [(0, -1.1), (.75, -.75), (1.0, .1), (.45, .35), (0, 1.25), (-.45, .35), (-1.0, .1), (-.75, -.75)]
    for p, s in zip(P, S_):
        r = q @ Euler((float(rng.normal(-.5, .4)), float(rng.normal(0, .4)), math.pi + float(rng.normal(0, .7)))).to_quaternion(); k = len(vs)
        vs += [tuple(p + r @ Vector((x * s, y * s, abs(x) * s * .3))) for x, y in shape]; fs += [(k, k + 1, k + 2, k + 3, k + 4), (k, k + 4, k + 5, k + 6, k + 7)]
    me = bpy.data.meshes.new("ivy"); me.from_pydata(vs, [], fs)
    return _obj("ivy", me, L._leaf(col))


def water(area, z=0.0, col="16261C", ripple=0.5):
    """Still or breezy water over area=(x0, x1, y0, y1): mirrors the banks and sky, dark and green below."""
    m = plain(col, 0.03, name=f"photo_water_{col}_{ripple}"); m["rxt_up"] = 1; nt = m.node_tree; b = nt.nodes["Principled BSDF"]; b.inputs["IOR"].default_value = 1.33
    if not b.inputs["Normal"].is_linked:
        g = nt.nodes.new("ShaderNodeNewGeometry"); mp = nt.nodes.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (1.2, 3.4, 1); nt.links.new(g.outputs["Position"], mp.inputs["Vector"])
        n = nt.nodes.new("ShaderNodeTexNoise"); n.inputs["Scale"].default_value = 1.6; n.inputs["Detail"].default_value = 4; nt.links.new(mp.outputs["Vector"], n.inputs["Vector"])
        bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = ripple * 0.3; bp.inputs["Distance"].default_value = 0.05
        nt.links.new(n.outputs["Fac"], bp.inputs["Height"]); nt.links.new(bp.outputs["Normal"], b.inputs["Normal"])
    x0, x1, y0, y1 = area; me = bpy.data.meshes.new("water"); me.from_pydata([(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)], [], [(0, 1, 2, 3)])
    return _obj("water", me, m)
