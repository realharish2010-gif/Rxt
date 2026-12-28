"""Not right now honey: one frozen wedding photo of a daughter and her Mummy, seen as a crop, then in full.

The photo is rendered once, large. The crop is cut out of that same picture (so it really is the same photo, a
little softer), and on the beat it snaps out to the whole frame.

python reels_blender.py run <folder> -- --start 1 --end 1 --out test
"""
import math, os, sys
sys.path.insert(0, os.environ.get("STYLE_SKILL", os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, bmesh
import numpy as np
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view
import kit, render, film, adapt
import setlib as L
from typography import Overlay
import people as P

FRAMES = 180
F = film.Director.frame
CUT = F(2.79)                       # the beat
ZOOM = 6                            # frames the snap zoom out takes
kit.reset(seed=11)
S = render.setup(frames=FRAMES)
CAM = adapt.look("animated", grain=0.0, handheld=0.0, vignette=0.32, dream=0.07, depth=1.0, eyelight=0.0, sat=1.14,
                 contrast=0.98, warmth=0.05, glare=0.045, halo=0.07, detail=0.35)
PREVIEW = "--preview" in sys.argv                       # quick small pictures while building; the pipeline never passes it
if PREVIEW:
    sys.argv.remove("--preview")
S.render.resolution_x, S.render.resolution_y = (810, 1440) if PREVIEW else (1350, 2400)
S.render.use_motion_blur = False
S.cycles.samples = 12 if PREVIEW else 24
S.cycles.adaptive_threshold = 0.03
S.cycles.max_bounces = 6; S.cycles.diffuse_bounces = 3; S.cycles.glossy_bounces = 3
D = film.Director(S, FRAMES, trend=True, **CAM)

CAMPOS = (0.025, -4.15, 1.21)
AIM = (0.025, 0.0, 1.048)
LENS = 72.0


def proto(name, m, sub, rad, ruffle, freq, flat=1.0):
    """One flower head, copied many times."""
    from mathutils import noise
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=rad)
    for v in bm.verts:
        d = v.co.normalized()
        n = noise.noise(d * freq)
        v.co = d * rad * (1 + ruffle * (abs(n) * 2.2 - 0.5))
        v.co.z *= flat
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); me.materials.append(m)
    return me


def put(me, loc, s=1.0, rot=(0, 0, 0)):
    o = bpy.data.objects.new(me.name, me); bpy.context.scene.collection.objects.link(o)
    o.location = loc; o.scale = (s, s, s); o.rotation_euler = rot
    return o


with D.place("wedding", exposure=0.5):
    adapt.backdrop("3C2228", "161024", strength=0.8, light=0.6)
    rng = np.random.default_rng(31)
    G = P.gold()

    P.daughter(-0.102, 0.0)
    P.mummy(0.285, 0.10)

    # ---- the floor: a deep red carpet with petals
    carpet = L.surface("dirty_carpet", 1.1, tint="86121F")
    kit.plane((0, 0.0, 0.0), (9, 9), carpet)
    petals = [proto(f"petal{i}", P.pbr(f"petal_{c}", c, rough=0.55, sheen=0.3), 2, 0.024, 0.35, 1.7, flat=0.16)
              for i, c in enumerate(("C4103A", "F28C0F", "F6C21C", "E85A7A"))]
    for _ in range(520):
        x, y = rng.uniform(-1.5, 1.5), rng.uniform(-1.4, 1.7)
        put(petals[int(rng.integers(4))], (x, y, 0.008 + rng.uniform(0, 0.008)), rng.uniform(0.7, 1.2),
            (rng.uniform(-.3, .3), rng.uniform(-.3, .3), rng.uniform(0, 6.3)))

    # ---- the stage drapes: soft folds in rose and wine silk
    drape_m = P.pbr("drape_rose", "6E3038", rough=0.45, sheen=0.5, sheen_col="F0A090")
    drape_d = P.pbr("drape_wine", "3E1028", rough=0.45, sheen=0.5, sheen_col="C04A78")
    for x0, x1, yy, m in ((-1.15, 1.15, 2.75, drape_m), (-3.0, -1.02, 2.62, drape_d), (1.02, 3.0, 2.62, drape_d)):
        n = int((x1 - x0) * 90)
        rings = []
        for k in range(24):
            z = 3.4 * k / 23
            rings.append([Vector((x, yy + (0.075 * math.sin(x * 27 + math.sin(x * 7) * 2) + 0.03 * math.sin(x * 61 + z)) * (0.55 + 0.45 * (1 - z / 3.4)), z))
                          for x in (x0 + (x1 - x0) * i / n for i in range(n + 1))])
        P.loft(rings, m, closed=False, name="drapes")
    for x in (-1.05, 1.05):
        P.tube([(x, 2.45, 0.0), (x, 2.45, 1.7), (x, 2.45, 3.4)], 0.055, G, sides=16, samples=6, name="pillar")
        for z in (0.06, 0.16, 2.0, 2.1):
            P.torus((x, 2.45, z), 0.062, 0.018, G)

    # ---- marigold and jasmine strings
    mari = [proto("marigold_o", P.pbr("marigold_o", "F2720A", rough=0.62, sheen=0.4, sheen_col="FFB040", sss=0.25), 3, 0.043, 0.30, 4.2, flat=0.8),
            proto("marigold_y", P.pbr("marigold_y", "F7B500", rough=0.62, sheen=0.4, sheen_col="FFE060", sss=0.25), 3, 0.043, 0.30, 4.6, flat=0.8)]
    jasmine = proto("jas", P.pbr("jasmine", "FFF6E2", rough=0.5, sss=0.4), 1, 0.018, 0.25, 3.0)
    leaf = proto("mleaf", P.pbr("mango_leaf", "2F6A22", rough=0.4, coat=0.2), 2, 0.055, 0.15, 2.0, flat=0.16)

    def string(x, y, z0, z1, kind, s=1.0):
        z = z0; i = 0
        while z > z1:
            col = kind if kind >= 0 else (i // 3) % 2
            put(mari[col], (x + rng.uniform(-.006, .006), y + rng.uniform(-.01, .01), z), s * rng.uniform(0.9, 1.1),
                (rng.uniform(-.4, .4), rng.uniform(-.4, .4), rng.uniform(0, 6.3)))
            z -= 0.064 * s; i += 1
        put(leaf, (x, y, z + 0.005), s, (math.pi / 2, 0.7, 0))
        put(leaf, (x, y, z + 0.005), s, (math.pi / 2, -0.7, 0))
        put(jasmine, (x, y, z - 0.035), s * 1.5)

    # thick bunches at both sides, short swags above, clear air behind the faces and the words
    for x, z1, k in ((-0.80, 0.55, 0), (-0.89, 1.0, 1), (-0.71, 1.55, -1), (-0.99, 0.3, -1), (-0.62, 1.98, 1), (-1.10, 0.7, 0),
                     (0.83, 0.75, 1), (0.92, 0.4, 0), (0.74, 1.62, -1), (1.02, 1.05, -1), (0.65, 2.02, 0), (1.14, 0.6, 1)):
        string(x, 1.75 + rng.uniform(-.08, .08), 2.75, z1, k)
    for x0, x1, zz, drop in ((-0.66, 0.0, 2.36, 0.20), (0.0, 0.66, 2.36, 0.20), (-1.2, -0.66, 2.32, 0.24), (0.66, 1.2, 2.32, 0.24)):
        for i in range(19):
            u = i / 18
            put(mari[(i // 2) % 2], (x0 + (x1 - x0) * u, 1.72, zz - drop * 4 * u * (1 - u)), 1.05, (rng.uniform(-.4, .4), 0, rng.uniform(0, 6)))
        for i in range(1, 8):
            u = i / 8
            put(leaf, (x0 + (x1 - x0) * u, 1.74, zz - drop * 4 * u * (1 - u) - 0.085), 1.0, (math.pi / 2, math.pi / 2, 0))

    # ---- fairy lights in front of the drapes (soft round bokeh)
    bulbs = [kit.mat(c, 0.4, emit=e) for c, e in (("FFC56A", 22.0), ("FFE2A8", 14.0), ("FF9A45", 18.0))]
    bulb_me = [proto(f"bulb{i}", m, 2, 0.0095, 0.0, 1.0) for i, m in enumerate(bulbs)]
    for k in range(22):
        x = -1.4 + 2.8 * (k + rng.uniform(-.25, .25)) / 21
        z = 2.75
        low = rng.uniform(0.35, 1.25) if abs(x) > 0.45 else rng.uniform(0.7, 1.6)
        while z > low:
            put(bulb_me[int(rng.integers(3))], (x + 0.03 * math.sin(z * 5 + k), 2.35 + rng.uniform(-.12, .12), z))
            z -= rng.uniform(0.13, 0.22)

    # ---- brass, lamps and flowers on the stage
    for x, y, r, h in ((-0.73, 0.95, 0.13, 0.46), (0.75, 1.0, 0.13, 0.52), (-0.93, 0.55, 0.11, 0.24), (0.98, 0.65, 0.11, 0.26)):
        kit.cyl((x, y, h / 2), r, h, P.pbr("stand_ivory", "E8D4B8", rough=0.35, coat=0.3), bev=0.012, smooth=True)
        for z in (0.03, h - 0.02):
            P.torus((x, y, z), r, 0.012, G)
    L.prop("brass_vase_01", (-0.73, 0.95, 0.46), h=0.45)
    L.prop("brass_pot_01", (0.75, 1.0, 0.52), h=0.24)
    L.prop("brass_diya_lantern", (-0.93, 0.55, 0.24), h=0.34)
    L.prop("brass_diya_lantern", (0.98, 0.65, 0.26), h=0.36)
    for cx_, cy_, cz_ in ((0.75, 1.0, 0.80), (-0.73, 0.95, 0.94)):
        for _ in range(46):
            a, b = rng.uniform(0, 6.3), rng.uniform(0, 1.3)
            put(mari[int(rng.integers(2))] if rng.uniform() < 0.75 else jasmine,
                (cx_ + 0.14 * math.sin(b) * math.cos(a), cy_ + 0.14 * math.sin(b) * math.sin(a), cz_ + 0.12 * math.cos(b) - 0.04),
                rng.uniform(0.9, 1.15), (rng.uniform(-.5, .5), rng.uniform(-.5, .5), 0))
    flame = kit.mat("FFB040", 0.5, emit=18.0)
    for x, y in ((-0.58, 0.55), (-0.45, 0.78), (0.66, 0.50), (0.55, 0.74), (-0.78, 0.25), (0.82, 0.22)):
        kit.cyl((x, y, 0.022), 0.05, 0.04, G, bev=0.008, smooth=True)
        kit.ball((x, y, 0.072), (0.011, 0.011, 0.028), flame, seg=12)

    # ---- light: one warm key, a soft cool fill, two warm rims from the fairy lights' side
    kit.area("key", (-1.4, -2.5, 2.30), (0.0, 0.0, 1.32), 62, "FFEAD6", 1.0)
    kit.area("fill", (1.7, -2.4, 1.35), (0.0, 0.0, 1.25), 20, "DCE6FF", 1.6)
    kit.area("rim_r", (1.05, 0.95, 2.15), (0.05, 0.0, 1.35), 46, "FFAE5C", 0.35)
    kit.area("rim_l", (-1.20, 0.75, 1.95), (-0.15, 0.0, 1.35), 40, "FF9E54", 0.35)
    kit.area("drape_up_l", (-0.75, 1.45, 0.15), (-0.45, 2.75, 1.5), 9, "FFB36A", 0.3)
    kit.area("drape_up_r", (0.75, 1.45, 0.15), (0.45, 2.75, 1.5), 9, "FFB36A", 0.3)
    kit.area("flowers", (0.0, 0.6, 2.9), (0.0, 1.9, 1.8), 14, "FFD9A0", 0.8)

MUM_FACE = (0.292, 0.04, 1.372)
DIA_FACE = (-0.09, -0.11, 1.475)
D.shot(0.0, 2.79, "wedding", MUM_FACE, size="close", move="static", pos=CAMPOS, look=MUM_FACE, lens=LENS * 3.42,
       fstop=3.2, focus=DIA_FACE, note="the complaint: a crop of the same photo")
D.shot(2.79, 6.0, "wedding", (0.0, 0.0, 0.0), size="full", height=1.65, move="static", pos=CAMPOS, look=AIM, lens=LENS,
       fstop=1.3, focus=DIA_FACE, note="the full photo")
D.finish(); adapt.ready(D)

# ---------------------------------------------------------------- one photo, two views
_render_set = render._set
PHOTO = {}


def _take(main, outdir):
    a = _render_set(main, F(4.0), outdir)
    cam = main.camera
    u, v, _ = world_to_camera_view(main, cam, Vector(MUM_FACE))
    h, w = a.shape[:2]
    cw = w / 3.42
    ch = cw * 16 / 9
    # her face a little off the middle, as a cropped-in photo would have it (rows run bottom-up), ending at her chin so
    # the envelope is still a secret
    x0 = u * w - cw * 0.57
    y0 = v * h - ch * 0.41
    PHOTO.update(a=a, crop=(x0, y0, x0 + cw, y0 + ch), full=(0.0, 0.0, float(w), float(h)))


def _view(box):
    from PIL import Image
    a = PHOTO["a"]
    out = np.ones((render.OUT[1], render.OUT[0], a.shape[2]), np.float32)
    for c in range(3):
        im = Image.fromarray(np.ascontiguousarray(a[..., c]), "F")
        out[..., c] = np.asarray(im.resize(render.OUT, Image.LANCZOS, box=box))
    return np.clip(out, 0, 1)


def _box_at(e):
    """e: 0 the crop, 1 the whole photo; the zoom runs evenly in scale."""
    c, f = PHOTO["crop"], PHOTO["full"]
    cw, fw = c[2] - c[0], f[2] - f[0]
    w = cw * (fw / cw) ** e
    k = (w - cw) / (fw - cw)
    x0 = c[0] + (f[0] - c[0]) * k
    y0 = c[1] + (f[1] - c[1]) * k
    return (x0, y0, x0 + w, y0 + w * 16 / 9)


def photo_set(main, f, outdir):
    if "a" not in PHOTO:
        _take(main, outdir)          # one render per machine: every frame is a view of this one photo
    main.frame_set(f)          # the words are drawn for this frame, not for the one the photo was taken on
    if f < CUT:
        if "c" not in PHOTO:
            PHOTO["c"] = _view(PHOTO["crop"])
        return PHOTO["c"].copy()
    t = (f - CUT + 1) / ZOOM
    if t >= 1:
        if "f" not in PHOTO:
            PHOTO["f"] = _view(PHOTO["full"])
        return PHOTO["f"].copy()
    ease = lambda u: 1 - (1 - max(0.0, min(1.0, u))) ** 3
    # the snap smears a little: many steps close together, so it is a smear and not a row of copies
    a, b = ease(t - 0.22 / ZOOM), ease(t + 0.02 / ZOOM)
    steps = 6 + int(abs(b - a) * 420)
    total = _view(_box_at(a))
    for i in range(1, steps):
        total += _view(_box_at(a + (b - a) * i / (steps - 1)))
    return total / steps


render._set = photo_set

# ---------------------------------------------------------------- the words, as a phone app writes them
ov = Overlay(S, font="clean", col="FFFFFF", outline=0.13, outline_col="120C0E", shadow=0.6)
ov.text("I don't like how I look in this photo", "line", 1, CUT, y=0.135, size=0.036, pop=False)
ov.text("Mummy, please not right now", "line", CUT, None, y=0.135, size=0.040, pop=False)

render.run(S, ov, render.cli())
