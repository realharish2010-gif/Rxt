"""Photo-real mode: what makes a render look like a photograph, for ANY place.

    photo.look()                                       once, after render.setup(): camera, picture, samples
    with D.place("kitchen", ...):
        photo.light("window_shafts", side=-1)          ONE believable light for this place (LIGHTS)
        photo.air((0, 2, 1.5), (4, 5, 3), 0.05)        dusty air: the sun draws its beams in it
        photo.cloth("towel", (1, 3, 1.4), "hessian_230", "C9B79A")
        photo.cable([...]); photo.wires(...); photo.stains(...); photo.litter(...)
        photo.cover((-3, 3, 0, 12), "meadow"); photo.ivy(...); photo.road_paint(...); photo.water(...)
        photo.horizon()                                outdoors, always: nobody may see where the set ends

Five things separate a photo from a render, learned from reference pictures: one strong source with
real contrast (sun about 6 times the sky, no fill lamps), air you can see, a lens that is wide and mostly
sharp, surfaces with stains and age, and far more small, crooked, ordinary things than feels necessary.
Everything is seeded and static, so every frame and machine draws the same picture.
"""
import math, random
import bpy, bmesh
import numpy as np
from mathutils import Vector, Matrix, Euler, noise
from mathutils.bvhtree import BVHTree
import kit, render, film
import setlib as L

SAMPLES = 14


def look(exposure=0.0, warmth=0.0, contrast="AgX - Medium High Contrast", sat=0.92, grain=0.010, fringe=1.0, vignette=0.5,
         glow=0.07, samples=None, res=(810, 1440), face=0.3):
    """A camera, not a filter: more light bounces and samples, then only what a
    real lens and sensor add: slight colour fringing towards the corners, a gentle falloff, a little
    glare, fine noise that sits in the shadows. warmth -1..1 is white balance, not a colour wash."""
    S = bpy.context.scene; r, c = S.render, S.cycles
    r.resolution_x, r.resolution_y = res
    S.view_settings.look = contrast; S.view_settings.exposure = exposure
    c.samples = samples or SAMPLES; c.adaptive_threshold = 0.02
    c.diffuse_bounces = 5; c.glossy_bounces = 4; c.max_bounces = 10; c.volume_bounces = 0
    c.sample_clamp_indirect = 6.0; c.volume_step_rate = 4.0
    render.BLOOM.update(strength=glow, threshold=1.6, tint=(1.0, 0.95, 0.88))
    render.SURFACE.update(tone=0.10, rough=0.12)

    def grade(a):
        rgb = a[..., :3]; h, w = rgb.shape[:2]
        lum = (rgb @ np.array([0.2126, 0.7152, 0.0722], np.float32))[..., None]
        rgb = lum + (rgb - lum) * sat
        rgb = rgb * np.array([1 + 0.07 * warmth, 1.0, 1 - 0.09 * warmth], np.float32)
        if fringe:                                              # red and blue focus at slightly different sizes
            k = fringe * 0.0011
            for ch, z in ((0, 1 + k), (2, 1 - k)):
                yy = np.clip(((np.arange(h) - h / 2) / z + h / 2), 0, h - 1.001); xx = np.clip(((np.arange(w) - w / 2) / z + w / 2), 0, w - 1.001)
                y0, x0 = yy.astype(int), xx.astype(int); fy, fx = (yy - y0)[:, None].astype(np.float32), (xx - x0)[None].astype(np.float32)
                p = rgb[..., ch]; t = p[y0] * (1 - fy) + p[y0 + 1] * fy
                rgb[..., ch] = t[:, x0] * (1 - fx) + t[:, x0 + 1] * fx
        yy, xx = np.ogrid[0:h, 0:w]
        d = ((xx / w - 0.5) ** 2 + (yy / h - 0.5) ** 2) * 2
        out = a.copy(); out[..., :3] = np.clip(rgb * (1 - 0.34 * vignette * d[..., None]), 0, 1)
        return out

    def finish(a, f):
        rng = np.random.default_rng(1000 + f); h, w = a.shape[:2]
        n = rng.standard_normal((h, w, 3), np.float32) * np.array([1.0, 0.8, 1.2], np.float32) * 0.6 + rng.standard_normal((h, w, 1), np.float32)
        lum = a[..., :3].mean(-1, keepdims=True)
        a[..., :3] = np.clip(a[..., :3] + n * grain * (1.25 - lum), 0, 1)
        return a

    render.GRADE, render.FINISH, render.AIR = grade, finish, _beams
    render.MAX_SECONDS = 80
    for k, (d, y, _) in list(film.SIZES.items()):               # a phone or a 24 mm lens in daylight: mostly sharp
        film.SIZES[k] = (d, y, {"establishing": 11.0, "wide": 8.0, "full": 7.0, "medium": 5.6, "close": 4.0}.get(k, 2.8))
    film.EYELIGHT_W = 9.0 * face              # the character takes the room's own light


# ---------------------------------------------------------------- light
# az: where the sun stands, degrees clockwise from behind the camera (90 = right, 180 = facing the camera);
# el: its height. sun / sky: strengths. size: softness of its edge (degrees). view: brightness of the visible sky.
LIGHTS = {
    "noon":          dict(sky="kloofendal_48d_partly_cloudy_puresky", az=60, el=58, sun=9.0, light=0.55, view=0.9, col="FFF1DC", size=0.6),
    "hard_street":   dict(sky="kloofendal_48d_partly_cloudy_puresky", az=115, el=42, sun=11.0, light=0.42, view=0.75, col="FFEBCB", size=0.6),
    "golden":        dict(sky="kloofendal_48d_partly_cloudy_puresky", az=125, el=16, sun=13.0, light=0.6, view=0.95, col="FFCB98", size=0.8),
    "backlit":       dict(sky="kloofendal_48d_partly_cloudy_puresky", az=158, el=20, sun=12.0, light=0.6, view=1.0, col="FFD2A4", size=0.8),
    "overcast":      dict(sky="kloofendal_overcast_puresky", az=0, el=60, sun=0.0, light=1.1, view=1.0, col="FFFFFF", size=20),
    "window_shafts": dict(sky="kloofendal_48d_partly_cloudy_puresky", az=70, el=34, sun=34.0, light=1.3, view=2.2, col="FFEFD8", size=0.5),
    "late_window":   dict(sky="belfast_sunset_puresky", az=70, el=17, sun=30.0, light=1.2, view=2.0, col="FFBE82", size=0.7),
    "night_lamps":   dict(sky="dikhololo_night", az=0, el=40, sun=0.0, light=0.35, view=0.5, col="FFFFFF", size=1),
}


def light(kind="noon", side=1, az=None, el=None, sun=1.0, sky=1.0, sid=None, rot=0.0):
    """One sun and its own sky, in photographic proportion. side = -1 puts the sun on the left. sun / sky
    multiply the preset. Add only lamps that exist in the picture (photo.bulb); never a fill or a rim lamp:
    the film helper already keeps the character's face readable. Indoors the sun must have a real opening
    to come through. Returns the sun (or None)."""
    p = LIGHTS[kind]
    L.sky(sid or p["sky"], strength=p["view"], light=p["light"] * sky, rot=rot, haze=0.6)
    if not p["sun"]:
        return None
    a, e = math.radians((az if az is not None else p["az"]) * side), math.radians(el if el is not None else p["el"])
    frm = Vector((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)))      # towards the sun
    d = bpy.data.lights.new("photo_sun", "SUN"); d.energy = p["sun"] * sun; d.color = kit.rgb(p["col"])[:3]; d.angle = math.radians(p["size"])
    o = bpy.data.objects.new("photo_sun", d); bpy.context.scene.collection.objects.link(o)
    o.rotation_euler = frm.to_track_quat("Z", "Y").to_euler()
    return o


def bulb(loc, watts=9, col="FFB467", r=0.03, cord=0.0):
    """A bare warm bulb that really lights the room (cord: length of the wire it hangs from)."""
    o = kit.ball(loc, r, kit.glow(col, 60.0), 16); o.visible_shadow = False
    d = bpy.data.lights.new("photo_bulb", "POINT"); d.energy = watts; d.color = kit.rgb(col)[:3]; d.shadow_soft_size = r
    p = bpy.data.objects.new("photo_bulb", d); p.location = loc; bpy.context.scene.collection.objects.link(p)
    if cord:
        z = loc[2] + r
        kit.cyl((loc[0], loc[1], z + 0.03), 0.017, 0.07, plain("1B1917", 0.45)); cable([(loc[0], loc[1], z + 0.06), (loc[0] + 0.01, loc[1], z + cord)], 0.004, sag=0)
    return p


def air(loc, size, density=0.05, col="FFF3E2", seed=1, motes=260):
    """Dusty, humid air in a box (centre, size): the sun draws visible beams through it, cut by window bars,
    leaves and the character. 0.03 light haze, 0.06 clear shafts in a room, 0.002 outdoors over 40 m. The
    beams are worked out from the sun's own shadows after the render (about 3 s a frame; a render volume
    would cost 15 s and more). motes: specks of dust that catch the light."""
    o = bpy.data.objects.new("photo_air", None); o.empty_display_size = 0.01; bpy.context.scene.collection.objects.link(o)
    o["box"] = [*loc, *size]; o["density"] = density; o["col"] = kit.rgb(col)[:3]
    if motes:
        rng = np.random.default_rng(seed); p = (rng.random((motes, 3)) - 0.5) * np.array(size) * 0.92 + np.array(loc)
        _chips(p, 0.0013 * np.exp(rng.normal(0, 0.45, motes)), plain("FFF6E6", 0.9), rng, "motes").visible_shadow = False
    return o


def _shown(o):
    return not o.hide_render and any(not c.hide_render for c in o.users_collection)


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
            vs.append(co.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]); fs.append(t.reshape(-1, 3) + n); n += k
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
    obs = [o for o in S.objects if o.type in ("MESH", "CURVE") and o.visible_shadow and _shown(o) and "photo_far" not in o
           and not (o.material_slots and o.material_slots[0].material and o.material_slots[0].material.name.startswith("sl_pane"))]
    live = [o for o in obs if moves(o)]; still = [o for o in obs if not moves(o)]; key = (len(still), still[0].name if still else "")
    if key not in _STILL:
        while len(_STILL) > 3:                                  # a blend shows two places: keep both
            _STILL.pop(next(iter(_STILL)))
        _STILL[key] = _tree(still, dg)
    return [t for t in (_STILL[key], _tree(live, dg)) if t]


def _cast(trees, O, D, far):
    out = np.full(len(O), far, np.float32)
    for t in trees:
        rc = t.ray_cast
        for i, (o, d) in enumerate(zip(O.tolist(), D.tolist())):
            h = rc(o, d, float(out[i]))[3]
            if h is not None:
                out[i] = h
    return out


def _beams(lin, S, f, steps=40, grid=420, cols=216):
    """In-scattered sunlight along every line of sight: a shadow map seen from the sun, then a march through the air box."""
    a = next((o for o in bpy.data.objects if o.name.startswith("photo_air") and _shown(o)), None)
    sun = next((o for o in bpy.data.objects if o.name.startswith("photo_sun") and _shown(o)), None)
    if not a:
        return lin
    hid = [(c, c.hide_viewport) for c in bpy.data.collections]
    for c, _ in hid:
        c.hide_viewport = c.hide_viewport or c.hide_render
    try:
        dg = bpy.context.evaluated_depsgraph_get(); T = _blockers(S, dg); cam = S.camera; mw = cam.matrix_world; box = np.array(a["box"]); lo, hi = box[:3] - box[3:] / 2, box[:3] + box[3:] / 2
        H, W = lin.shape[:2]; w, h = cols, round(cols * H / W); eye = np.array(mw.translation)
        tr, br, bl, tl = (np.array(mw @ v) for v in cam.data.view_frame(scene=S))
        u, v = np.meshgrid((np.arange(w) + .5) / w, (np.arange(h) + .5) / h); u, v = u.ravel()[:, None], v.ravel()[:, None]
        d = bl + (br - bl) * u + (tl - bl) * v - eye; d /= np.linalg.norm(d, axis=1, keepdims=True)
        far = _cast(T, np.broadcast_to(eye, d.shape), d, 200.0)
        with np.errstate(divide="ignore", invalid="ignore"):
            t0, t1 = (lo - eye) / d, (hi - eye) / d
        near_, far_ = np.maximum(np.nanmax(np.minimum(t0, t1), 1), 0), np.minimum(np.nanmin(np.maximum(t0, t1), 1), far); L_ = np.maximum(far_ - near_, 0)
        dens = a["density"]; rng = np.random.default_rng(7); acc = np.zeros(len(d), np.float32); phase = 0
        if sun:
            s = np.array(sun.matrix_world.to_3x3() @ Vector((0, 0, 1))); e1 = np.cross(s, (0, 0, 1.0)); e1 /= np.linalg.norm(e1); e2 = np.cross(s, e1)
            C = np.array([(x, y, z) for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])]); p1, p2 = C @ e1, C @ e2; top = (C @ s).max() + 40
            g1, g2 = np.meshgrid(np.linspace(p1.min(), p1.max(), grid), np.linspace(p2.min(), p2.max(), grid))
            O = g1.ravel()[:, None] * e1 + g2.ravel()[:, None] * e2 + s * top
            Z = (top - _cast(T, O, np.broadcast_to(-s, O.shape), 1e4)).reshape(grid, grid)      # height along the sun line of the first blocker
            for k in range(steps):
                p = eye + d * (near_ + L_ * (k + rng.random(len(d))) / steps)[:, None]
                i = np.clip(((p @ e1 - p1.min()) / np.ptp(p1) * (grid - 1) + rng.normal(0, .6, len(d))).round().astype(int), 0, grid - 1)
                j = np.clip(((p @ e2 - p2.min()) / np.ptp(p2) * (grid - 1) + rng.normal(0, .6, len(d))).round().astype(int), 0, grid - 1)
                acc += (p @ s > Z[j, i] - 0.02) * np.exp(-dens * (near_ + L_ * (k + .5) / steps))
            acc *= L_ / steps; g = 0.5; c = d @ s; phase = (1 - g * g) / (4 * math.pi * (1 + g * g - 2 * g * c) ** 1.5)
        col = np.array(a["col"], np.float32); beam = np.outer(acc * phase * dens * (sun.data.energy if sun else 0), np.array(sun.data.color) * col if sun else col).reshape(h, w, 3).astype(np.float32)
        beam = render._box(beam, 1, 2); veil = (1 - np.exp(-dens * L_)).reshape(h, w, 1).astype(np.float32)
        up = lambda q: np.stack([_grow(q[..., k], W, H) for k in range(q.shape[2])], -1)
        mean = np.median(lin[::8, ::8, :3].reshape(-1, 3), 0) * 0.8; vl = up(render._box(veil, 1, 1)); out = lin.copy()
        out[..., :3] = lin[..., :3] * (1 - vl) + vl * mean * col + up(beam)
        return out
    finally:
        for c, q in hid:
            c.hide_viewport = q


def _grow(a, W, H):
    from PIL import Image
    return np.asarray(Image.fromarray(a, "F").resize((W, H), Image.BICUBIC))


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
                n = int(h / 0.055)
                for k in range(n):
                    g = Matrix.LocRotScale(Vector((c, D + 0.05, zc - h / 2 + (k + .5) * h / n)) if side == 0 else Vector((side * (W / 2 + 0.05), c, zc - h / 2 + (k + .5) * h / n)),
                                           Euler((-0.5, 0, 0) if side == 0 else (0, side * 0.5, 0)).to_quaternion(), Vector((w, 0.05, 0.002) if side == 0 else (0.05, w, 0.002)))
                    bmesh.ops.create_cube(B._bm(plain("CFC7B6", 0.5)), size=1, matrix=g)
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
    cols = {"floor": ("8D8171", "5B5044", "CFC5B2"), "street": ("6E6457", "B9AF9D", "4A3B2B"), "garden": ("8A5A2C", "A9793F", "5C4526")}[kind]
    for c in cols:
        k = n // len(cols); u = rng.beta(0.55, 0.55, k) if kind != "garden" else rng.random(k)
        p = np.column_stack([x0 + (x1 - x0) * u, y0 + (y1 - y0) * rng.random(k), np.full(k, z)])
        for a, b, r in keep:
            p = p[np.hypot(p[:, 0] - a, p[:, 1] - b) > r]
        big = {"floor": 0.004, "street": 0.009, "garden": 0.013}[kind]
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


def tree(loc, h=6.0, kind=0, rz=0.0):
    """A scanned broadleaf tree with its real leaves (kind 0 or 1). Copies share one mesh."""
    return L.prop(("tree_small_02", "island_tree_02")[kind % 2], (loc[0], loc[1], loc[2] - 0.055 * h), rz=rz, h=h)      # the scan's cut root plate goes underground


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


def road(pts, width=4.6, surface="worn_asphalt", size=1.7, z=0.0):
    """A road or path along the points (see bend)."""
    vs = []
    for i, p in enumerate(pts):
        a, b = Vector((*pts[max(0, i - 1)], 0)), Vector((*pts[min(len(pts) - 1, i + 1)], 0)); d = (b - a).normalized(); n = Vector((-d.y, d.x, 0)) * width / 2
        vs += [tuple(Vector((*p, z)) + n), tuple(Vector((*p, z)) - n)]
    me = bpy.data.meshes.new("road"); me.from_pydata(vs, [], [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(len(pts) - 1)])
    return _obj("road", me, L.surface(surface, size))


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
