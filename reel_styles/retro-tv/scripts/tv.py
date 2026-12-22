"""tv.py: a real television studio of the 1990s, and the tape it was recorded on.

    tv.look()                                       once, after render.setup(): camera, star filter, tape, PLAY
    with D.place("show", exposure=2.1, bounds=tv.BOUNDS):
        tv.show()                                   a ready set (tv.show, tv.news), or your own:
    with D.place("talk", exposure=2.1, bounds=tv.BOUNDS):
        tv.hall(); tv.rig(at=(0, 2)); tv.curtain(...); tv.stage(...); L.prop(...); tv.studio_camera(...); tv.air()

A studio is a black hall with a small, bright, over-dressed island in it. All the light comes from lamps hung on a
pipe grid that you can see in the picture, and every one of them draws its beam in the haze. The film look of these
years is optics and tape, not a filter: a star filter on the lens, then a picture whose colour is softer than its
brightness. Everything is seeded and keyed, so every machine draws the same frame.
"""
import math, os, random
import bpy, bmesh
import numpy as np
from mathutils import Euler, Matrix, Vector
import kit, photo, render
import setlib as L

PINK, CYAN, VIOLET, AMBER, HOT, BULB = "FF2E7E", "28D8FF", "8A4DFF", "FFB03A", "FFDDB0", "FFC476"
BOUNDS = ((-3.0, -4.6, 0), (3.1, 4.2, 4.3))     # where the camera may go in a hall: D.place(bounds=tv.BOUNDS)
GRID = 4.95                                     # metres: the pipe grid every lamp hangs from
LIVE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets", "live.jpg")      # the programme, as the monitors show it


# ---------------------------------------------------------------- the camera and the tape
def look(play=True, star=1.0, tape=1.0, **camera):
    """The picture of this style. photo.look() is the camera; on it sits a star filter (each lamp draws a fine cross,
    star=0 takes it off), then the tape (tape 0.6 to 1.2: softer colour than brightness, colour noise, faint lines,
    a tube's round corners) and the recorder's PLAY. camera: anything photo.look() takes."""
    photo.look(**{**dict(warmth=0.04, sat=1.18, contrast=1.16, glare=0.06, halo=0.07, detail=0.35, grain=0.004), **camera})
    tone, finish, ripen = render.TONE, render.FINISH, render.RIPEN

    def gold(m):
        """A coin in a black hall mirrors only black: give flying and stacked coins a brushed face that takes the lamps."""
        ripen(m); b = m.node_tree.nodes.get("Principled BSDF") if m.node_tree and m.name.startswith(("film_coin", "m_gold")) and not m.get("tv_gold") else None
        if b:
            m["tv_gold"] = 1; b.inputs["Metallic"].default_value = 0.7; b.inputs["Roughness"].default_value = 0.34
            if m.name.startswith("film_coin"):                  # the burst flies past the lens, where no lamp of the set reaches
                b.inputs["Emission Color"].default_value = kit.rgb("E08A12"); b.inputs["Emission Strength"].default_value = 0.03
    render.RIPEN = gold
    if star:
        render.TONE = lambda lin, S: tone(_star(lin, S, star), S)

    def taped(a, f):
        a = finish(a, f)
        return _tape(_deck(a, f) if play else a, f, tape)
    render.FINISH = taped


def glitch(frame, n=9):
    """The tape slips: a torn, noisy band runs up the picture for n frames. For one twist, or a change of programme."""
    GLITCHES.append((int(frame), int(n)))


GLITCHES = []


def _moved(a, dy, dx):
    o = np.zeros_like(a); h, w = a.shape[:2]; ya, yb, xa, xb = max(dy, 0), min(h, h + dy), max(dx, 0), min(w, w + dx)
    if yb > ya and xb > xa:
        o[ya:yb, xa:xb] = a[ya - dy:yb - dy, xa - dx:xb - dx]
    return o


def _star(lin, S, power):
    """A star filter (fine lines scratched into glass) draws a cross through each lamp, and the camera tube adds its
    own smear: a faint line up and down through the brightest of them. Works on scene light, before the tone curve."""
    H, W = lin.shape[:2]; k = max(1, W // 540); lift = 2.0 ** S.view_settings.exposure
    x = np.maximum(lin[::k, ::k, :3], 0) * lift; y = x.max(-1, keepdims=True)
    hot = np.minimum(x * np.clip((y - 30.0) / np.maximum(y, 1e-4), 0, 1), 30.0); add = np.zeros_like(x)
    for ang in (38, 142, 218, 322):
        a, dy, dx = hot, math.sin(math.radians(ang)), math.cos(math.radians(ang))
        for p in range(4):                                      # each pass reaches three times as far as the last
            st = 3 ** p; a = sum(0.93 ** (st * q) * _moved(a, round(dy * st * q), round(dx * st * q)) for q in range(3))
        add += a * 0.0042 * power
    column = (np.clip(y - 40.0, 0, 20) / 20 * np.minimum(x, 12)).mean(0, keepdims=True)
    add += np.broadcast_to(column, x.shape) * np.array([0.05, 0.035, 0.06], np.float32) * power
    lin[..., :3] = lin[..., :3] + photo._up(add.astype(np.float32), W, H) / lift
    return lin


GLYPH = {"P": "11110 10001 10001 11110 10000 10000 10000", "L": "10000 10000 10000 10000 10000 10000 11111",
         "A": "01110 10001 10001 11111 10001 10001 10001", "Y": "10001 10001 01010 00100 00100 00100 00100",
         ">": "10000 11000 11100 11110 11100 11000 10000"}


def _deck(a, f):
    """PLAY in the recorder's own square letters, laid into the picture before the tape softens it. It blinks at first."""
    if f <= 30 and (f // 8) % 2:
        return a
    H, W = a.shape[:2]; c = max(1, round(W / 1080 * 7)); x, y = round(W * 0.085), H - round(H * 0.062)      # rows run bottom-up
    for ch in "PLAY >":
        dots = [(i, j) for j, row in enumerate(GLYPH.get(ch, "").split()) for i, v in enumerate(row) if v == "1"]
        for i, j in dots:                                       # a dark edge below, then the dots
            top, left = y - j * c - c // 2, x + i * c + c // 2; a[top - c:top, left:left + c, :3] *= 0.35
        for i, j in dots:
            a[y - (j + 1) * c:y - j * c, x + i * c:x + (i + 1) * c, :3] = 0.93
        x += 3 * c if ch == " " else 6 * c
    return a


def _run(p, n):
    """A mean along each line."""
    c = np.cumsum(np.pad(p, ((0, 0), (n + 1, n)), mode="edge"), 1, dtype=np.float64)
    return ((c[:, 2 * n + 1:] - c[:, :-2 * n - 1]) / (2 * n + 1)).astype(np.float32)


def _tape(a, f, k):
    """The picture as a good studio tape gives it back: colour a little wider and later than the brightness, a thin
    bright edge after dark ones, soft lines, colour noise in streaks, the corners of a tube. Nothing covers a face."""
    H, W = a.shape[:2]; u = W / 1080; x = a[..., :3]; r = np.random.default_rng(700 + f)
    for f0, n in GLITCHES:
        if f0 <= f < f0 + n:
            x = _slip(x, (f - f0 + 0.5) / n, r)
    Y, I, Q = (x @ np.array(c, np.float32) for c in ((0.299, 0.587, 0.114), (0.596, -0.274, -0.322), (0.211, -0.523, 0.312)))
    late = max(1, round(2 * u * k)); I, Q = (np.roll(_run(_run(p, max(1, round(5 * u * k))), max(1, round(4 * u * k))), late, 1) for p in (I, Q))
    soft = _run(Y, max(1, round(1.2 * u * k))); Y = soft + 0.55 * (soft - _run(Y, max(1, round(4 * u))))
    n = np.repeat(r.normal(0, 1, (H, W // 14 + 2)).astype(np.float32), 14, 1)[:, :W]; n = _run(n, 10) * 0.012 * k
    I, Q = I * 1.06 + n, Q * 1.06 + np.roll(n, 5, 0); Y = Y + r.normal(0, 0.012 * k, (H, W)).astype(np.float32)
    line = 0.5 + 0.5 * np.cos(np.arange(H) / (4 * u) * 2 * np.pi)      # 480 lines
    Y = Y * (1 - 0.055 * k * line)[:, None].astype(np.float32) * 0.965 + 0.018
    o = np.stack([Y + 0.956 * I + 0.621 * Q, Y - 0.272 * I - 0.647 * Q, Y - 1.106 * I + 1.703 * Q], -1)
    ex, ey = (np.abs(np.arange(m) / m - 0.5) * 2 for m in (W, H)); e = (ex[None] ** 8 + ey[:, None] ** 12) ** (1 / 8)
    a[..., :3] = np.clip(o * np.clip((1.035 - e) * 9, 0, 1)[..., None], 0, 1)
    return a


def _slip(x, t, r):
    """The torn band of glitch() at t (0 to 1) of its way up the picture."""
    H, W = x.shape[:2]; at = np.arange(H) / H; near = np.exp(-((at - (1.15 * t - 0.05)) / 0.05) ** 2); wob = np.interp(np.arange(H), np.arange(0, H + 24, 24), r.normal(0, 1, len(np.arange(0, H + 24, 24))))
    push = (near * (0.05 + 0.02 * wob) * W + 0.004 * W * np.sin(at * 9 + t * 20)).astype(int); out = x[np.arange(H)[:, None], (np.arange(W)[None] - push[:, None]) % W]
    dash = np.zeros((H, W), np.float32); h = max(2, W // 400)
    for y in range(0, H - h, h):                                # where the head loses the tape: short bright scratches, each fading out
        for _ in range(r.poisson(2.2 * near[y])):
            x0, n = r.integers(0, W), int(r.exponential(0.07 * W)) + 6; n = min(n, W - x0); dash[y:y + h, x0:x0 + n] = r.uniform(0.3, 0.95) * np.linspace(1, 0, n) ** 0.6
    return (out * (1 - dash[..., None]) + dash[..., None] * 0.9).astype(np.float32)


# ---------------------------------------------------------------- small tools
def keys(block, path, frames, values, index=0, mode="LINEAR"):
    """Many keyframes at once on one value of an object, a lamp or a material's node tree."""
    if block.animation_data is None:
        block.animation_data_create()
    if block.animation_data.action is None:
        block.animation_data.action = bpy.data.actions.new(block.name)
    c = block.animation_data.action.fcurve_ensure_for_datablock(block, path, index=index); n = len(frames); c.keyframe_points.add(n)
    c.keyframe_points.foreach_set("co", np.stack([np.asarray(frames, np.float32), np.asarray(values, np.float32)], 1).ravel())
    c.keyframe_points.foreach_set("interpolation", [bpy.types.Keyframe.bl_rna.properties["interpolation"].enum_items[mode].value] * n)
    c.update(); return c


def _last():
    return bpy.context.scene.frame_end


def _link(o):
    bpy.context.scene.collection.objects.link(o); return o


class Part:
    """One object made of many boxes, cylinders and balls, each with its own material: a prop the library lacks.
    p = tv.Part("desk"); p.box(centre, size, material); p.cyl(a, b, radius, material); p.done(loc, (0, 0, rz))"""
    def __init__(self, name):
        self.bm, self.mats, self.name = bmesh.new(), [], name

    def _take(self, geo, m, round_):
        if m not in self.mats:
            self.mats.append(m)
        for f in {f for v in geo["verts"] for f in v.link_faces}:
            f.material_index = self.mats.index(m); f.smooth = round_ and len(f.verts) <= 4

    def box(self, c, s, m, rot=(0, 0, 0), bev=0.004):
        g = bmesh.ops.create_cube(self.bm, size=1, matrix=Matrix.Translation(c) @ Euler(rot).to_matrix().to_4x4() @ Matrix.Diagonal((*s, 1)))
        self._take(g, m, False)
        if bev:
            edges = list({e for v in g["verts"] for e in v.link_edges})
            bmesh.ops.bevel(self.bm, geom=edges, offset=min(bev, min(s) * 0.3), segments=2, affect="EDGES", profile=0.6)

    def cyl(self, a, b, r, m, r2=None, seg=28, caps=True):
        a, b = Vector(a), Vector(b); d = b - a
        at = Matrix.Translation((a + b) / 2) @ d.to_track_quat("Z", "Y").to_matrix().to_4x4()
        self._take(bmesh.ops.create_cone(self.bm, cap_ends=caps, segments=seg, radius1=r, radius2=r if r2 is None else r2, depth=d.length, matrix=at), m, True)

    def arc(self, at, r0, r1, half, z0, z1, m, seg=48):
        """A curved slab (a desk top, a step, a counter): round (x, y), from radius r0 to r1, half: its angle to each side
        of straight towards the lens, in radians."""
        for k in range(seg):                                    # no inner walls: only its skin
            t0, t1 = -half + 2 * half * k / seg, -half + 2 * half * (k + 1) / seg; v = {}
            for t in (t0, t1):
                for r in (r0, r1):
                    for z in (z0, z1):
                        v[t, r, z] = self.bm.verts.new((at[0] + r * math.sin(t), at[1] - r * math.cos(t), z))
            sides = [((t0, r0, z1), (t0, r1, z1), (t1, r1, z1), (t1, r0, z1)), ((t0, r1, z0), (t0, r0, z0), (t1, r0, z0), (t1, r1, z0)), ((t0, r1, z1), (t0, r1, z0), (t1, r1, z0), (t1, r1, z1)), ((t0, r0, z0), (t0, r0, z1), (t1, r0, z1), (t1, r0, z0))]
            sides += [((t0, r0, z0), (t0, r1, z0), (t0, r1, z1), (t0, r0, z1))] * (k == 0) + [((t1, r1, z0), (t1, r0, z0), (t1, r0, z1), (t1, r1, z1))] * (k == seg - 1)
            for q in sides:
                self.bm.faces.new([v[c] for c in q])
            self._take({"verts": list(v.values())}, m, False)

    def ball(self, c, r, m, seg=12):
        self._take(bmesh.ops.create_uvsphere(self.bm, u_segments=seg, v_segments=max(6, seg * 2 // 3), radius=r, matrix=Matrix.Translation(c)), m, True)

    def done(self, loc=(0, 0, 0), rot=(0, 0, 0)):
        me = bpy.data.meshes.new(self.name); self.bm.to_mesh(me); self.bm.free(); o = bpy.data.objects.new(self.name, me)
        for m in self.mats:
            me.materials.append(m)
        o.location = loc; o.rotation_euler = rot
        return _link(o)


def black():
    """The matt black paint of lamp housings, cameras and flight cases: never pure black, a little worn."""
    return L.surface("brushed_concrete", 0.8, tint="131315", keep=0.05, relief=0.15, rough=-0.1, coords="object")


def velvet(col="8A0E22"):
    return L.surface("velour_velvet", 0.9, tint=col, keep=0.12, sheen=1.0)


def point(loc, watts, col=BULB, r=0.12, seen=True):
    """A small lamp with no body: the light a row of bulbs or a screen gives to what stands near it. seen=False: it
    lights things but shows neither as a glow in the haze nor in gloss paint (for a strip of light, a tube)."""
    l = bpy.data.lights.new("photo_neon", "POINT"); l.energy = watts; l.color = kit.rgb(col)[:3]; l.shadow_soft_size = r
    o = bpy.data.objects.new("photo_neon", l); o.location = loc
    if not seen:
        o["beam"] = 1.0; o.visible_glossy = False
    return _link(o)


def _lit(col, strength):
    m = kit.glow(col, strength); kit.no_light_sampling(m); return m


# ---------------------------------------------------------------- the hall, its grid and its lamps
def hall(floor="1B1B22", back=8.6, drape="0D0D10", tape=True):
    """The dark studio round every set: a painted, buffed, scuffed floor, black drapes on all four sides, the pipe grid
    overhead, tape marks and cables. Nothing beyond it can ever show. back: how deep it is (the set stands before it)."""
    photo.light("night_lamps", sky=0.02, haze=0.0); w = bpy.context.scene.world
    if w and w.get("photo_meter") is not None:                  # the self-check's light meter: a lit island in a black hall
        w["photo_meter"] = float(w["photo_meter"]) + METER
    kit.plane((0, 1, 0), (18, 17), L.surface("brushed_concrete", 3.2, tint=floor, keep=0.12, rough=-0.45, relief=0.22, coat=0.5, dirt=0.25))
    cloth = L.surface("velour_velvet", 1.1, tint=drape, keep=0.1, sheen=0.4)
    curtain((-8.6, back), (8.6, back), 6.5, cloth, 2)
    for k, (a, b) in enumerate((((-8.4, -6.6), (-8.4, back)), ((8.4, back), (8.4, -6.6)), ((8.6, -6.4), (-8.6, -6.4)))):
        curtain(a, b, 6.5, cloth, 12 + k, fold=0.32, fine=0.05)
    kit.plane((0, 1, 6.5), (18, 17), photo.plain("060607", 0.9), rot=(math.pi, 0, 0))
    p = Part("grid"); pipe = photo.plain("6E7072", 0.4, 0.9)
    for y in np.arange(-5.4, back - 0.1, 1.2):
        p.cyl((-7.6, y, GRID), (7.6, y, GRID), 0.024, pipe, seg=14)
    for x in np.arange(-6.5, 7, 1.6):
        p.cyl((x, -6, GRID + 0.07), (x, back - 0.2, GRID + 0.07), 0.024, pipe, seg=14)
    p.done()
    if tape:
        marks((0.9, -0.55), (-0.2, -0.35), (0.1, 0.4))
        for q in (0, 1):
            photo.cable([(2.6 + q * 0.1, -4.5, 0.015), (1.7 + q * 0.25, -1.4 + q * 0.1, 0.015), (1.2 + q * 0.3, -0.6 - q * 0.1, 0.015), (2.4 + q * 0.1, 0.1 - q * 0.1, 0.015), (4.4, 0.8 - q * 0.2, 0.015)], 0.011, sag=0, seed=1 + 3 * q)


METER = 0.2             # stops: a studio's lamps and lit panels read brighter than a dark lane does


def air(density=0.0135, wisps=0.7, seed=3):
    """The haze a studio is filled with so that beams show. More than 0.02 and it turns to fog."""
    photo.air((0, 2.6, 2.6), (13, 12.5, 5.2), density, motes=0, wisps=wisps, seed=seed)


def head(P, target, col=HOT, watts=0, kind="par", glow=13.0, beam=1.0, angle=26):
    """A lamp hung from the grid, its lens burning: kind "par" (a can, coloured) or "fresnel" (a box with barn doors).
    watts 0: only its body and glowing lens, for the many lamps that are in the picture but not on the set."""
    P, T = Vector(P), Vector(target); d = (T - P).normalized(); k, st, g = black(), photo.plain("8C8E90", 0.35, 0.9), _lit(col, glow); p = Part("lamp_head")
    if kind == "par":
        p.cyl((0, 0, 0.30), (0, 0, -0.02), 0.105, k, caps=False); p.cyl((0, 0, 0.30), (0, 0, 0.42), 0.105, k, 0.05); p.cyl((0, 0, 0.02), (0, 0, 0.012), 0.098, g)
        p.cyl((0, 0, -0.02), (0, 0, -0.026), 0.118, k, 0.118, caps=False); p.box((0, 0, 0.41), (0.256, 0.03, 0.006), k)
        for s in (-1, 1):
            p.box((s * 0.125, 0, 0.24), (0.006, 0.03, 0.34), k)
    else:
        p.box((0, 0, 0.17), (0.30, 0.28, 0.30), k, bev=0.02); p.cyl((0, 0, 0.02), (0, 0, -0.03), 0.13, k, caps=False); p.cyl((0, 0, 0), (0, 0, -0.012), 0.122, g)
        for i in range(5):
            p.box((0, 0.143, 0.08 + i * 0.045), (0.2, 0.008, 0.012), st, bev=0)
        for s in (-1, 1):
            p.box((s * 0.185, 0, -0.09), (0.004, 0.26, 0.15), k, (0, s * -0.55, 0), 0); p.box((0, s * 0.185, -0.09), (0.28, 0.004, 0.15), k, (s * 0.55, 0, 0), 0); p.box((s * 0.17, 0, 0.22), (0.008, 0.035, 0.34), st)
        p.box((0, 0, 0.39), (0.35, 0.035, 0.008), st)
    o = p.done(P, d.to_track_quat("-Z", "Y").to_euler()); o["photo_far"] = 1; o.visible_shadow = False
    photo.cable([P + Vector((0, 0, 0.3)) - d * 0.1, (P.x, P.y, GRID)], 0.014, sag=0, m=st)
    photo.cable([P - d * 0.3, (P.x + 0.12, P.y + 0.05, GRID - 0.12), (P.x + 0.3, P.y, GRID + 0.02)], 0.006, sag=0.12)
    return photo.lamp(P + d * 0.04, T, watts=watts, col=col, angle=angle, r=0.09, hood=None, beam=beam) if watts else o


def rig(at=(0.0, 2.0), back=(PINK, "FFE2BC", CYAN, VIOLET), watts=165, key=230, fill=70, side=-1, dress=(CYAN, HOT, PINK, HOT, PINK, HOT, CYAN, HOT, VIOLET)):
    """The lamps of a set, all hung from the grid, for a host standing at `at`. Behind the set a row of coloured par cans
    shines towards the lens (back: their colours; they draw the beams and the coloured edges of everything). The key is
    one big warm lamp over the cameras, on `side`; a weak one fills from the other side. dress: the unlit neighbours."""
    x0, y0 = at; high = GRID - 0.53
    for dx, tx, ty, col, k in zip((-2.55, -1.0, 0.7, 2.35), (-0.55, -0.05, 0.15, 0.35), (-0.55, -0.35, -0.45, -0.75), back, (0.94, 1.06, 0.94, 1.19)):
        head((x0 + dx, y0 + 4.25, high), (x0 + tx, y0 + ty, 0.3), col, watts * k, glow=22.0, beam=2.6, angle=20)
    for (dx, dy), col in zip(((-3.55, 3.05), (-1.85, 3.05), (-0.15, 3.05), (1.55, 3.05), (3.15, 3.05), (-2.75, 1.85), (0.95, 1.85), (2.65, 1.85), (-1.05, 1.85)), dress):
        head((x0 + dx, y0 + dy, high + 0.03), ((x0 + dx) * 0.5, y0 + dy - 3.2, 0), col)
    for dx, dy in ((-2.15, 0.65), (0.15, 0.65), (1.75, 0.65), (-1.25, -0.55), (1.05, -0.55)):
        head((x0 + dx, y0 + dy, high), ((x0 + dx) * 0.4, y0 + dy + 3.0, 1.2), HOT, kind="fresnel", glow=3.0)
    photo.lamp((x0 + 2.15 * side, y0 - 3.65, 4.5), (x0, y0 + 0.05, 1.0), watts=key, col="FFE0B8", angle=34, r=0.12, hood=None, beam=0.25)
    photo.lamp((x0 - 2.35 * side, y0 - 3.35, 4.4), (x0, y0 + 0.15, 0.9), watts=fill, col="FFD6A8", angle=40, r=0.2, hood=None, beam=0.15)


def wash(loc, target, watts=120, col="FF9A7A", angle=70):
    """A flood on a curtain or a wall, hung from the grid beside the set (z about 4.5)."""
    return head(loc, target, col, watts, "fresnel", glow=5.0, beam=0.0, angle=angle)


# ---------------------------------------------------------------- cloth, flats, stage, bulbs
def curtain(a, b, h, m, seed=1, fold=0.21, fine=0.018):
    """Heavy cloth hung in real folds from (x, y) to (x, y): no two alike, opening a little towards the hem.
    m: tv.velvet("8A0E22"). fine: metres between its points; 0.05 is enough for cloth in the dark."""
    r = np.random.default_rng(seed); A, B = np.array(a, float), np.array(b, float); w = float(np.linalg.norm(B - A)); nx, nz = int(w / fine), 40 if fine < 0.03 else 12
    x = np.linspace(0, w, nx); loose = lambda n, lo, hi: np.interp(x, np.linspace(0, w, n), r.uniform(lo, hi, n))
    wob = np.interp(x, np.linspace(0, w, 40), r.normal(0, 1, 40)); ph = np.cumsum(np.full(nx, w / nx) * 2 * np.pi / fold * (1 + 0.35 * loose(30, -1, 1))); amp = 0.055 + 0.03 * loose(34, -1, 1); vs = []
    for j in range(nz):
        t = j / (nz - 1); s = np.sin(ph + 0.5 * np.sin(t * 3 + wob))
        vs.append(np.stack([x + 0.02 * np.sin(t * 5 + wob * 2), amp * (0.55 + 0.6 * (1 - t)) * np.sign(s) * np.abs(s) ** 0.75 + 0.03 * wob, np.full(nx, h * t + 0.015)], 1))
    fs = [(j * nx + i, j * nx + i + 1, (j + 1) * nx + i + 1, (j + 1) * nx + i) for j in range(nz - 1) for i in range(nx - 1)]
    me = bpy.data.meshes.new("curtain"); me.from_pydata(np.concatenate(vs).tolist(), [], fs); me.polygons.foreach_set("use_smooth", [True] * len(fs)); me.materials.append(m)
    o = bpy.data.objects.new("curtain", me); o.location = (A[0], A[1], 0); o.rotation_euler = (0, 0, math.atan2(*(B - A)[::-1]))
    return _link(o)


def flats(x0, x1, y, h=4.4, n=4, col="1E0D3A", rough=0.16):
    """A wall of a set: n lacquered panels side by side with thin gaps, mirroring the lamps."""
    p = Part("flats"); w = (x1 - x0) / n
    for i in range(n):
        p.box((x0 + (i + 0.5) * w, y, h / 2), (w - 0.02, 0.06, h), photo.plain(col, rough), bev=0.008)
    return p.done()


def slats(x0, x1, y, h=3.4, col="9A6A3C", light=AMBER, watts=14, step=0.11):
    """Upright oak slats before a dark wall, with a strip of light at their foot grazing up behind them."""
    p = Part("slats"); wood = L.surface("oak_veneer_01", 1.4, tint=col, keep=0.6, rough=-0.1); p.box(((x0 + x1) / 2, y + 0.16, h / 2), (x1 - x0, 0.04, h), photo.plain("2A1D16", 0.6), bev=0)
    for k in range(int((x1 - x0) / step)):
        p.box((x0 + (k + 0.5) * step, y, h / 2), (0.045, 0.09, h), wood, bev=0.004)
    n = max(1, round((x1 - x0) / 0.8))
    for k in range(n):
        point((x0 + (k + 0.5) * (x1 - x0) / n, y + 0.09, 0.06), watts / n, light, 0.03, seen=False)
    return p.done()


def lightbox(x0, x1, z0, z1, y, col="8FC8FF", watts=20, power=0.3):
    """A panel of frosted plastic with fluorescent tubes behind it: brighter where a tube is, darker at its edges, in an
    aluminium frame. The wall light of every news set. watts: what it gives to the room."""
    name = f"glow_box_{col}_{power}"; m = bpy.data.materials.get(name)
    if m is None:
        m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes["Principled BSDF"]; N = nt.nodes.new; C = nt.links.new
        H, W = 160, 96; yy, xx = np.mgrid[0:H, 0:W]; u, v = xx / (W - 1), yy / (H - 1)
        q = (0.62 + 0.38 * np.cos((u * 3 + 0.5) * 2 * np.pi) ** 2) * np.clip(np.minimum(u, 1 - u) * 9 + 0.35, 0, 1) * np.clip(np.minimum(v, 1 - v) * 12 + 0.3, 0, 1)
        im = bpy.data.images.new(name, W, H, float_buffer=True); im.colorspace_settings.name = "Non-Color"
        c = np.array(kit.rgb(col)[:3]); im.pixels.foreach_set(np.concatenate([q[..., None] * (c * 0.8 + 0.2) * power, np.ones((H, W, 1))], -1).astype(np.float32).ravel())
        t = N("ShaderNodeTexImage"); t.image = im; t.extension = "EXTEND"; C(t.outputs["Color"], b.inputs["Emission Color"])
        b.inputs["Emission Strength"].default_value = 1.0; b.inputs["Base Color"].default_value = (0.3, 0.3, 0.3, 1); b.inputs["Roughness"].default_value = 0.3; m["rxt_up"] = 1; kit.no_light_sampling(m)
    me = bpy.data.meshes.new("lightbox"); me.from_pydata([(x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1)], [], [(0, 1, 2, 3)]); u = me.uv_layers.new(name="UVMap")
    for i, c in enumerate(((0, 0), (1, 0), (1, 1), (0, 1))):
        u.data[i].uv = c
    me.materials.append(m); o = _link(bpy.data.objects.new("lightbox", me)); o["photo_far"] = 1
    p = Part("frame"); al = photo.plain("A9ABAD", 0.35, 0.9); w, h, cx, cz = x1 - x0, z1 - z0, (x0 + x1) / 2, (z0 + z1) / 2
    for z in (z0, z1):
        p.box((cx, y - 0.01, z), (w + 0.05, 0.05, 0.035), al)
    for x in (x0, x1):
        p.box((x, y - 0.01, cz), (0.035, 0.05, h + 0.05), al)
    p.done(); l = bpy.data.lights.new("lightbox", "AREA"); l.shape = "RECTANGLE"; l.size, l.size_y = w * 0.9, h * 0.9; l.energy = watts; l.color = kit.rgb(col)[:3]
    q = bpy.data.objects.new("lightbox", l); q.location = (cx, y - 0.05, cz); q.rotation_euler = (-math.pi / 2, 0, 0); q.visible_camera = False
    return _link(q)


def neon_rings(at, y, radii=(0.82, 1.16, 1.50), cols=(AMBER, PINK, CYAN), watts=(26, 46, 46)):
    """Rings of neon on a wall, round (x, z). The tubes keep some colour in them, as a television camera saw them."""
    for r, col, w in zip(radii, cols, watts):
        neon([(at[0] + r * math.sin(k * math.tau / 72), y, at[1] + r * math.cos(k * math.tau / 72)) for k in range(73)], col, w)


def neon(pts, col=PINK, watts=20, r=0.013, out=(0, -0.12, 0)):
    """photo.neon for this style: a line, a ring, a zigzag, a star (never letters)."""
    had = set(bpy.data.objects); o = photo.neon(pts, col, watts, r=r, out=out)
    for q in set(bpy.data.objects) - had:                       # gloss paint mirrors the tube, not the hidden lamps that do its work
        if q.type == "LIGHT":
            q.visible_glossy = False; q["beam"] = 1.0           # nor does the haze show them as blobs along the tube
    e = next(n for n in o.data.materials[0].node_tree.nodes if n.type == "EMISSION")
    e.inputs["Color"].default_value = [v * 0.93 + 0.07 for v in kit.rgb(col)[:3]] + [1]; e.inputs["Strength"].default_value = 5.5
    return o


def bulbs(pts, r=0.021, col=BULB, chase=24, power=9.5):
    """Marquee bulbs at pts, running: every third one dims in turn, chase frames for one round (0: they just burn).
    They are only seen; put a tv.point (about 1 W) near them for the light they give."""
    sets = [[], [], []] if chase else [[]]
    for k, p in enumerate(pts):
        sets[k % len(sets)].append(p)
    for i, group in enumerate(sets):
        name = f"glow_bulb_{col}_{chase}_{i}"; m = bpy.data.materials.get(name)
        if m is None:
            m = kit.glow(col, power).copy(); m.name = name; kit.no_light_sampling(m)
            if chase:                                           # a filament warms and cools, it does not switch
                e = next(n for n in m.node_tree.nodes if n.type == "EMISSION"); t = np.arange(1, _last() + 4, 3); ph = (t / chase + i / 3) % 1
                keys(m.node_tree, f'nodes["{e.name}"].inputs["Strength"].default_value', t, power * (0.38 + 0.62 * np.clip(1.5 * np.abs(((ph + 0.5) % 1) - 0.5) / 0.5 - 0.1, 0, 1)))
        p = Part("marquee")
        for c in group:
            p.ball(c, r, m)
        o = p.done(); o.visible_diffuse = o.visible_shadow = False; o["photo_far"] = 1


def stage(at=(0.0, 2.5), radii=(2.35, 1.95), step=0.15, top="C9C1B4", side="5A1038", chase=24):
    """A round stage in steps, edged with brass and running bulbs. Returns level(x, y): the height of the floor there,
    for whatever stands or lies on it (the host stands at level(x, y))."""
    C = Vector((*at, 0)); p = Part("stage"); face = L.surface("brushed_concrete", 2.4, tint=top, keep=0.12, rough=-0.5, relief=0.12, coat=0.8); s, brass = photo.plain(side, 0.22), photo.plain("B98A3A", 0.25, 1.0); pts = []
    for k, r in enumerate(radii):
        z0, z1 = Vector((0, 0, k * step)), Vector((0, 0, (k + 1) * step)); up = lambda d: C + z1 + Vector((0, 0, d))
        p.cyl(C + z0, up(-0.012), r, s, seg=120); p.cyl(up(-0.012), up(0), r + 0.012, face, seg=120); p.cyl(up(-0.022), up(-0.008), r + 0.016, brass, seg=120, caps=False)
        n = int(math.tau * r / 0.16) // 3 * 3; ring = [k_ * math.tau / n for k_ in range(n)]
        pts += [C + Vector(((r + 0.02) * math.cos(a), (r + 0.02) * math.sin(a), k * step + 0.072)) for a in ring if math.sin(a) < 0.35]
    p.done(); bulbs(pts, chase=chase)
    for a in (-150, -115, -90, -65, -30):
        point(C + Vector(((radii[0] + 0.27) * math.cos(math.radians(a)), (radii[0] + 0.27) * math.sin(math.radians(a)), 0.12)), 1.1, BULB, 0.05)
    return lambda x, y: sum(step for r in radii if math.hypot(x - C.x, y - C.y) < r)


def marks(*at):
    """Crosses of tape on the floor: where people were told to stand."""
    p = Part("tape"); m = photo.plain("D9D4C4", 0.7); r = random.Random(7)
    for x, y in at:
        a = r.uniform(-0.4, 0.4); p.box((x, y, 0.002), (0.24, 0.04, 0.0015), m, (0, 0, a), 0); p.box((x, y, 0.0022), (0.04, 0.24, 0.0015), m, (0, 0, a), 0)
    return p.done()


# ---------------------------------------------------------------- televisions
def picture(kind):
    """What a tube shows: "bars" (colour bars), "grid" (a grid with a circle), "snow" (no signal), or an image file
    (tv.LIVE: the programme itself). Lines and dim corners like a real tube."""
    name = f"tv_{os.path.basename(kind)}"
    if name in bpy.data.images:
        return bpy.data.images[name]
    H, W = 240, 320; yy, xx = np.mgrid[0:H, 0:W]; a = np.zeros((H, W, 3), np.float32)
    if kind == "bars":
        c = np.array([(0.75, 0.75, 0.75), (0.75, 0.75, 0), (0, 0.75, 0.75), (0, 0.75, 0), (0.75, 0, 0.75), (0.75, 0, 0), (0, 0, 0.75)]); a[:] = c[np.minimum(xx * 7 // W, 6)]
        low = yy > H * 0.68; a[low] = (c[::-1] * np.array([1, 0, 1, 0, 1, 0, 1])[:, None])[np.minimum(xx * 7 // W, 6)][low]
        low = yy > H * 0.77; a[low] = np.array([(0, 0.13, 0.3), (1, 1, 1), (0.2, 0, 0.42), (0.05, 0.05, 0.05), (0.03, 0.03, 0.03), (0.09, 0.09, 0.09)])[np.minimum(xx * 6 // W, 5)][low]
    elif kind == "grid":
        a[:] = 0.16; a[(yy % 24 < 1) | (xx % 24 < 1)] = 0.75; d = np.hypot(xx - W / 2, yy - H / 2); a[np.abs(d - 104) < 1.6] = 0.95
        m = (d < 102) & (np.abs(yy - H / 2) < 60); a[m] = (np.stack([(xx // 26 % 2), (xx // 26 // 2 % 2), (xx // 52 % 2)], -1) * 0.8 + 0.08)[m]
    elif kind == "snow":
        a[:] = np.random.default_rng(3).random((H, W, 1)) ** 1.6 * 0.9
    else:
        from PIL import Image
        a = np.asarray(Image.open(kind).convert("RGB").resize((W, H)), np.float32) / 255
    a = a ** 2.0; a = (a + np.roll(a, 1, 1) + np.roll(a, 2, 1)) / 3; a = a * (0.72 + 0.28 * (yy % 2))[..., None]
    if kind != "snow":
        a = a * np.clip(1.25 - ((xx / W - 0.5) ** 2 + (yy / H - 0.5) ** 2) * 1.7, 0.3, 1)[..., None]
    im = bpy.data.images.new(name, W, H, float_buffer=True); im.colorspace_settings.name = "Non-Color"
    im.pixels.foreach_set(np.concatenate([a[::-1], np.ones((H, W, 1), np.float32)], -1).astype(np.float32).ravel())
    return im


def tube(kind, power=1.6, roll=0.0):
    """The glowing face of a television. It flickers a little; snow crawls; roll: pictures per second a set that has
    lost its hold slides by (0.3 to 0.6, on one set at most)."""
    name = f"glow_tube_{os.path.basename(kind)}_{power}_{roll}"; m = bpy.data.materials.get(name)
    if m:
        return m
    m = bpy.data.materials.new(name); m.use_nodes = True; m["rxt_up"] = 1; nt = m.node_tree; b = nt.nodes["Principled BSDF"]
    t, uv, mp = (nt.nodes.new(k) for k in ("ShaderNodeTexImage", "ShaderNodeTexCoord", "ShaderNodeMapping")); t.image = picture(kind); t.extension = "REPEAT" if roll or kind == "snow" else "EXTEND"
    nt.links.new(uv.outputs["UV"], mp.inputs["Vector"]); nt.links.new(mp.outputs["Vector"], t.inputs["Vector"]); nt.links.new(t.outputs["Color"], b.inputs["Emission Color"])
    b.inputs["Base Color"].default_value = (0.01, 0.012, 0.012, 1); b.inputs["Roughness"].default_value = 0.05; b.inputs["Coat Weight"].default_value = 0.6; kit.no_light_sampling(m)
    f = np.arange(1, _last() + 1); r = np.random.default_rng(len(name)); slide = f'nodes["{mp.name}"].inputs["Location"].default_value'
    keys(nt, f'nodes["{b.name}"].inputs["Emission Strength"].default_value', f, power * (1 + 0.035 * np.sin(f * 2.1) + r.normal(0, 0.02, len(f))))
    if kind == "snow":
        for i in (0, 1):
            keys(nt, slide, f, r.random(len(f)), i, "CONSTANT")
    elif roll:
        keys(nt, slide, [1, _last() + 1], [0, roll * _last() / 30], 1)
    return m


SETS = {"Television_01": (-0.253, 0.137, 0.085, 0.365, -0.232), "television_02": (-0.137, 0.152, 0.115, 0.345, -0.165)}      # where each scanned set has its screen


def tv(loc, kind="bars", rz=0.0, s=1.0, mid="Television_01", watts=1.2, tint="9FC4FF", roll=0.0):
    """A scanned television, switched on: a bulging tube behind its glass, and the light it throws on what is near.
    mid: "Television_01" (0.6 m wide) or "television_02" (portable, 0.4 m). kind: see picture()."""
    o = L.prop(mid, loc, rz=rz, s=s); x0, x1, z0, z1, y = SETS[mid]; n = 14; v, uv = [], []
    for j in range(n + 1):
        for i in range(n + 1):
            a, c = i / n * 2 - 1, j / n * 2 - 1; k = 1 - 0.035 * a * a * c * c; uv.append((i / n, j / n))
            v.append(((x0 + x1) / 2 + a * k * (x1 - x0) / 2, y - 0.014 * (1 - (a * a + c * c) / 2), (z0 + z1) / 2 + c * k * (z1 - z0) / 2))
    fs = [(j * (n + 1) + i, j * (n + 1) + i + 1, (j + 1) * (n + 1) + i + 1, (j + 1) * (n + 1) + i) for j in range(n) for i in range(n)]
    me = bpy.data.meshes.new("tube"); me.from_pydata(v, [], fs); u = me.uv_layers.new(name="UVMap")
    for l in me.loops:
        u.data[l.index].uv = uv[l.vertex_index]
    me.polygons.foreach_set("use_smooth", [True] * len(fs)); me.materials.append(tube(kind, roll=roll)); t = _link(bpy.data.objects.new("tube", me)); t.parent = o; t["photo_far"] = 1
    if watts:
        q = point(((x0 + x1) / 2, y - 0.22, (z0 + z1) / 2), watts, tint, 0.15); q.parent = o
    return o


def tv_wall(at, cols=2, rows=3, kinds=("bars", LIVE, "grid", LIVE, "snow", "bars"), z=0.30, rz=0.0, s=1.1, watts=1.1, seed=5):
    """A steel rack of televisions, all on: at = (x, y) of its middle, rz turns it. One of them keeps losing its hold."""
    r = random.Random(seed); M = Matrix.Translation((*at, 0)) @ Matrix.Rotation(rz, 4, "Z"); p = Part("rack"); st = photo.plain("26282B", 0.45, 0.7); w, high = cols * 0.68 + 0.08, z + rows * 0.63
    for x in (-w / 2, w / 2):
        for y in (-0.28, 0.28):
            p.box((x, y, high / 2), (0.035, 0.035, high), st)
    for k in range(rows + 1):
        p.box((0, 0, z + k * 0.63 - 0.015), (w + 0.02, 0.6, 0.03), st)
    p.done(M.to_translation(), (0, 0, rz)); wild = r.randrange(cols * rows)
    for j in range(rows):
        for i in range(cols):
            k = j * cols + i; kind = kinds[k % len(kinds)]
            tv(M @ Vector(((i - (cols - 1) / 2) * 0.68, 0, z + j * 0.63)), kind, rz + 0.08 * r.uniform(-0.3, 1), s, watts=watts, roll=0.4 if k == wild and kind != "snow" else 0.0)


# ---------------------------------------------------------------- the crew's side, and the show's own things
def studio_camera(loc=(-1.30, -0.40, 0), rz=-0.40, shows=LIVE):
    """A broadcast camera of the time on its pneumatic pedestal: it faces +y at rz 0, and its viewfinder shows the
    programme to whoever stands behind it. In the foreground of a wide shot it says "studio" at once."""
    p = Part("studio_camera"); g = L.surface("brushed_concrete", 0.9, tint="5A5F62", keep=0.05, relief=0.12, coords="object"); k, st, rub = black(), photo.plain("9A9C9E", 0.3, 1.0), photo.plain("0D0D0E", 0.75)
    for a in (0, 2.094, 4.189):
        x, y = 0.36 * math.cos(a), 0.36 * math.sin(a); p.box((x * 0.55, y * 0.55, 0.13), (0.42, 0.12, 0.07), g, (0, 0, a), 0.015); p.cyl((x - 0.02, y, 0.06), (x + 0.02, y, 0.06), 0.06, rub)
    p.cyl((0, 0, 0.1), (0, 0, 0.72), 0.13, g); p.cyl((0, 0, 0.72), (0, 0, 0.76), 0.145, k); p.cyl((0, 0, 0.7), (0, 0, 1.12), 0.075, st)
    for q in range(28):                                         # the steering ring
        a, b = q * math.tau / 28, (q + 1) * math.tau / 28; p.cyl((0.3 * math.cos(a), 0.3 * math.sin(a), 0.92), (0.3 * math.cos(b), 0.3 * math.sin(b), 0.92), 0.014, rub, seg=10)
    for a in (0.5, 2.6, 4.7):
        p.cyl((0, 0, 0.9), (0.3 * math.cos(a), 0.3 * math.sin(a), 0.92), 0.009, st, seg=10)
    p.box((0, 0, 1.17), (0.24, 0.3, 0.1), k, bev=0.015); z = 1.42
    p.box((0, 0.02, z), (0.30, 0.62, 0.36), g, bev=0.03); p.box((0.153, 0.02, z + 0.02), (0.006, 0.5, 0.26), k); p.box((-0.153, 0.02, z + 0.02), (0.006, 0.5, 0.26), k)
    for i in range(7):
        p.box((0.158, -0.12 + i * 0.045, z + 0.05), (0.004, 0.012, 0.16), st, bev=0)
    p.box((0, -0.30, z - 0.02), (0.26, 0.03, 0.28), k, bev=0.01)
    for i in range(4):
        p.cyl((-0.08 + i * 0.052, -0.315, z - 0.11), (-0.08 + i * 0.052, -0.335, z - 0.11), 0.013, st, seg=16)
    p.cyl((0, 0.33, z), (0, 0.62, z), 0.10, k); p.cyl((0, 0.62, z), (0, 0.80, z), 0.115, k, 0.135); p.box((0, 0.86, z), (0.34, 0.16, 0.27), k, bev=0.02)
    p.box((0, -0.02, z + 0.30), (0.27, 0.30, 0.22), k, bev=0.02); p.box((0, -0.20, z + 0.30), (0.27, 0.10, 0.22), k, bev=0.012)      # the viewfinder and its hood
    for s in (-1, 1):                                           # the pan bars
        p.cyl((s * 0.1, -0.1, 1.17), (s * 0.2, -0.62, 1.08), 0.011, st); p.cyl((s * 0.2, -0.5, 1.10), (s * 0.213, -0.66, 1.073), 0.019, rub)
    p.box((0, 0.04, z + 0.435), (0.10, 0.03, 0.04), _lit("FF1E14", 9.0), bev=0.006)      # on air
    o = p.done(loc, (0, 0, rz)); M = Matrix.Translation(loc) @ Matrix.Rotation(rz, 4, "Z"); me = bpy.data.meshes.new("finder")
    me.from_pydata([(-0.10, -0.2515, z + 0.225), (0.10, -0.2515, z + 0.225), (0.10, -0.2515, z + 0.375), (-0.10, -0.2515, z + 0.375)], [], [(0, 1, 2, 3)]); u = me.uv_layers.new(name="UVMap")
    for i, c in enumerate(((0, 0), (1, 0), (1, 1), (0, 1))):
        u.data[i].uv = c
    me.materials.append(tube(shows, 1.1)); f = _link(bpy.data.objects.new("finder", me)); f.matrix_world = M; f["photo_far"] = 1
    photo.cable([M @ Vector(c) for c in ((0.05, -0.33, z - 0.1), (0.1, -0.5, z - 0.3), (0.06, -0.45, 0.7), (0.2, -0.3, 0.25), (0.45, -0.35, 0.02), (1.0, -0.7, 0.015), (1.7, -1.6, 0.015))], 0.012, sag=0.02)
    return o


def desk(at=(2.1, 2.9), rz=-0.32, front="B01850", body="D8D2C6", z=0.30, buzzer=True, chase=24):
    """A contestant's desk: laminate, a coloured front framed by running bulbs, a red buzzer, a microphone on a neck.
    z: the height it stands on. Its top is 1.09 m above that."""
    M = Matrix.Translation((*at, z)) @ Matrix.Rotation(rz, 4, "Z"); p = Part("desk"); lam, col = photo.plain(body, 0.2), photo.plain(front, 0.18)
    p.box((0, 0, 0.52), (0.98, 0.52, 1.04), lam, bev=0.02); p.box((0, 0, 1.06), (1.1, 0.64, 0.05), col, bev=0.015); p.box((0, -0.262, 0.54), (0.78, 0.02, 0.74), col, bev=0.01)
    p.done(M.to_translation(), (0, 0, rz)); edge = [(-0.36 + 0.09 * k, 0.19) for k in range(9)] + [(0.36, 0.19 + 0.0875 * k) for k in range(1, 8)] + [(0.36 - 0.09 * k, 0.89) for k in range(9)] + [(-0.36, 0.89 - 0.0875 * k) for k in range(1, 8)]
    bulbs([M @ Vector((x, -0.275, h)) for x, h in edge], r=0.017, chase=chase); point(M @ Vector((0, -0.75, 0.2)), 1.0, BULB, 0.1)
    if buzzer:
        b = Part("buzzer"); b.cyl((-0.2, -0.1, 1.085), (-0.2, -0.1, 1.11), 0.075, photo.plain("1A1A1C", 0.3)); b.cyl((-0.2, -0.1, 1.11), (-0.2, -0.1, 1.15), 0.055, _lit("FF2418", 5.0), 0.045); b.done(M.to_translation(), (0, 0, rz))
    microphone(M @ Vector((0.2, 0.1, 1.085)), rz)


def microphone(loc, rz=0.0):
    """A small microphone on a bent neck, standing on a desk and pointing at whoever stands behind it... or before it (rz)."""
    M = Matrix.Translation(loc) @ Matrix.Rotation(rz, 4, "Z")
    photo.cable([M @ Vector(c) for c in ((0, 0, 0), (0, 0, 0.235), (-0.03, -0.1, 0.335), (-0.08, -0.18, 0.355))], 0.006, sag=0, m=photo.plain("8C8E90", 0.3, 1.0)); photo.cable([M @ Vector((-0.08, -0.18, 0.355)), M @ Vector((-0.13, -0.25, 0.35))], 0.016, sag=0)


def mirror_ball(loc=(-1.02, 3.0, 3.72), r=0.27, turn=9.0, watts=420, frames=None):
    """A mirror ball that turns (seconds for one round), lit by two pin spots, its specks of light sliding over the whole
    hall. Every facet is set a little askew, as they are."""
    p = Part("mirror_ball"); glass = photo.plain("E8ECF0", 0.03, 1.0); P = Vector(loc); rj = random.Random(4)
    p._take(bmesh.ops.create_uvsphere(p.bm, u_segments=52, v_segments=28, radius=r), glass, False); bmesh.ops.split_edges(p.bm, edges=list(p.bm.edges))
    for f in p.bm.faces:
        c = f.calc_center_median(); q = Matrix.Rotation(rj.gauss(0, 0.035), 3, "X") @ Matrix.Rotation(rj.gauss(0, 0.035), 3, "Z")
        for v in f.verts:
            v.co = c + q @ ((v.co - c) * 0.93)
    ball = p.done(P); kit.ball(P, r * 0.985, photo.plain("0A0A0B", 0.6), 32); photo.cable([P + Vector((0, 0, r)), (P.x, P.y, GRID)], 0.008, sag=0)
    l = bpy.data.lights.new("specks", "POINT"); l.energy = watts; l.shadow_soft_size = 0.004; l.use_nodes = True; nt = l.node_tree; em = nt.nodes["Emission"]; em.inputs["Color"].default_value = (1, 0.95, 0.88, 1)
    tc, vo, mr = (nt.nodes.new(k) for k in ("ShaderNodeTexCoord", "ShaderNodeTexVoronoi", "ShaderNodeMapRange")); vo.inputs["Scale"].default_value = 9.0; vo.inputs["Randomness"].default_value = 0.55
    mr.inputs["From Min"].default_value = 0.17; mr.inputs["From Max"].default_value = 0.11; nt.links.new(tc.outputs["Normal"], vo.inputs["Vector"]); nt.links.new(vo.outputs["Distance"], mr.inputs["Value"]); nt.links.new(mr.outputs[0], em.inputs["Strength"])
    specks = _link(bpy.data.objects.new("specks", l)); specks.location = P + Vector((0, -0.05, -r - 0.09)); specks["beam"] = 1.0; ball["photo_far"] = 1
    for o in (ball, specks):
        keys(o, "rotation_euler", [1, _last() + 1], [0, math.tau * _last() / 30 / turn], 2)
    photo.lamp((P.x + 0.82, P.y - 1.8, 4.6), P, watts=90, col="FFF4E2", angle=9, r=0.05, hood=None, beam=1.2); photo.lamp((P.x - 1.58, P.y - 1.4, 4.5), P, watts=70, col="9FD8FF", angle=9, r=0.05, hood=None, beam=1.0)
    return ball


def confetti(at=(0.25, 1.9), level=None, start=1, end=None, n=360, lying=850, keep=(0.25, 1.75), cols=("D9A425", "C8CCD2", "C2185B", "1E9BC4", "7A3FD0"), seed=12):
    """Strips of foil falling through the lamps, turning over and flashing, and lying where they fell. at: the middle of
    it. level: what tv.stage returned. start, end: frames between which it falls (default: the whole Reel; for a reveal
    start=F(12), end=F(16)). keep: where the host stands, so none falls across the face."""
    r = np.random.default_rng(seed); level = level or (lambda x, y: 0.0); last = _last(); end = end or last; mats = [photo.plain(c, 0.14, 1.0) for c in cols]; a, h = 0.021, 0.010
    strip = [Vector(v) for v in ((-a, -h, 0), (0, -h, 0.004), (a, -h, 0), (a, h, 0), (0, h, 0.004), (-a, h, 0))]; quads = [(0, 1, 4, 5), (1, 2, 3, 4)]
    for m in mats:                                              # what already lies there: one mesh for each colour
        v, fs = [], []
        for _ in range(lying // len(mats)):
            x, y = r.normal(at[0], 1.7), r.normal(at[1] - 0.3, 1.5); q = Vector((x, y, level(x, y) + 0.004)); R = Matrix.Rotation(r.uniform(0, 6.3), 3, "Z") @ Matrix.Rotation(r.normal(0, 0.12), 3, "X"); k = len(v)
            v += [q + R @ c for c in strip]; fs += [tuple(k + i for i in f) for f in quads]
        me = bpy.data.meshes.new("confetti"); me.from_pydata(v, [], fs); me.materials.append(m); o = _link(bpy.data.objects.new("confetti", me)); o["photo_far"] = 1
        if start > 1:
            kit.show_between(o, start + 90)
    one = []
    for m in mats:
        me = bpy.data.meshes.new("strip"); me.from_pydata(strip, [], quads); me.materials.append(m); one.append(me)
    for i in range(n):
        o = _link(bpy.data.objects.new("strip", one[i % len(one)])); o["photo_far"] = 1; o.visible_shadow = False; speed = r.uniform(0.75, 1.25) / 30; T = int(4.6 / speed); f = start - (int(r.uniform(0, T)) if start == 1 else -int(r.uniform(0, 45)))
        spin, tilt = r.uniform(5, 12) * r.choice([-1, 1]) / 30, r.uniform(-1.5, 1.5) / 30; fr, X, Y, Z = [], [], [], []
        while f <= end:
            for _ in range(30):
                x, y = at[0] + r.uniform(-3.0, 2.8), at[1] + r.uniform(-3.2, 3.3); near = math.hypot(x - keep[0], y - keep[1])
                if near > 0.55 and not (abs(x - keep[0]) < 0.75 and y < keep[1]):
                    break
            g = level(x, y) + 0.006; t = int((4.75 - g) / speed); dx, dy = r.uniform(-0.25, 0.25, 2)
            for k in (0, 0.33, 0.66, 1):                        # it slides from side to side on its way down
                s = r.uniform(-0.09, 0.09) if 0 < k < 1 else 0; fr.append(f + round(t * k)); X.append(x + dx * k + s); Y.append(y + dy * k - s); Z.append(4.75 + (g - 4.75) * k)
            f += t + 1
        for j, V in enumerate((X, Y, Z)):
            c = keys(o, "location", fr, V, j)
            for k in range(3, len(fr), 4):
                c.keyframe_points[k].interpolation = "CONSTANT"      # on the floor, then the next one from the grid
        keys(o, "rotation_euler", [1, last + 1], [r.uniform(0, 6), r.uniform(0, 6) + spin * last], 0); keys(o, "rotation_euler", [1, last + 1], [r.uniform(0, 6), r.uniform(0, 6) + tilt * last], 2)
        if start > 1:
            kit.show_between(o, fr[0])


# ---------------------------------------------------------------- ready sets: a start, or a model for your own
def show(curtains="8A0E22", wall="1E0D3A", rings=(AMBER, PINK, CYAN), back=(PINK, "FFE2BC", CYAN, VIOLET), side="5A1038", front="B01850", falling=True, ball=True, start=1, end=None):
    """A game show on a round stage: neon rings on lacquered flats between velvet curtains, a wall of televisions, a
    contestant's desk, a mirror ball, foil confetti. The host stands at (0.25, 1.75, 0.30), scale 0.62."""
    hall(); red = velvet(curtains); curtain((-7.5, 5.75), (-1.62, 5.75), 4.5, red, 3); curtain((2.0, 5.75), (7.5, 5.75), 4.5, red, 4)
    level = stage((0.25, 2.5), side=side); flats(-1.89, 2.47, 6.35, col=wall); neon_rings((0.25, 2.45), 6.24, cols=rings); tv_wall((-1.72, 4.0), 2, 3); desk((2.1, 2.9), front=front)
    rig((0.25, 1.75), back); wash((-3.6, 3.4, 4.45), (-4.2, 5.7, 1.6)); wash((3.8, 3.4, 4.45), (4.0, 5.7, 1.6)); studio_camera(); point((-0.35, -1.9, 2.3), 7, "FFD9B0", 0.3)
    for mid, x, y, rz in (("flood_lights", 3.9, 2.0, 2.3), ("plastic_monobloc_chair_01", 3.25, 0.75, 2.5), ("metal_toolbox", 3.9, 0.5, 0.4), ("wooden_ladder", -4.3, 1.6, 1.2), ("cardboard_box_01", -3.6, 0.7, 0.3)):
        L.prop(mid, (x, y, 0), rz=rz)                           # what the crew left beside the set
    if ball:
        mirror_ball()
    if falling:
        confetti(level=level, start=start, end=end)
    air()
    return level


def news(wall="22304A", panel="8FC8FF", accent=CYAN, back=("9FC8FF", "FFE2BC", "BFD8FF", "9FC8FF")):
    """A newsroom set: a curved oak desk with a line of light under it, oak slats and lit panels, a wall of televisions,
    three clocks, papers. The anchor stands on a box behind the desk at (0, 3.35, 0.60), scale 0.62."""
    hall("20242B", tape=False); marks((0.5, 0.2), (-0.6, -0.5)); lam, brass = photo.plain("E4DFD3", 0.16), photo.plain("B98A3A", 0.25, 1.0); wood = L.surface("oak_veneer_01", 1.3, tint="A5733F", keep=0.65, rough=-0.2, coat=0.4)
    p = Part("riser"); p.box((0, 3.72, 0.40), (1.7, 1.25, 0.40), L.surface("dirty_carpet", 1.4, tint="2A3448", keep=0.3), bev=0.02); p.box((0, 3.75, 0.10), (6.4, 3.1, 0.2), L.surface("dirty_carpet", 1.4, tint="2A3448", keep=0.3), bev=0.02); p.box((0, 2.195, 0.185), (6.42, 0.03, 0.03), brass); p.done()
    # the wall: televisions in the middle, lit panels beside them, slats beyond
    flats(-1.6, 1.6, 5.6, 4.2, 3, wall, 0.25); tv_wall((0, 5.15), 4, 3, ("grid", LIVE, "bars", LIVE, LIVE, "snow", LIVE, "grid", "bars", LIVE, "grid", LIVE), z=0.62, s=1.1, watts=0.9)
    for s in (-1, 1):
        a, b = sorted((s * 1.72, s * 2.5)); lightbox(a, b, 0.35, 3.3, 5.45, panel, 12); a, b = sorted((s * 2.62, s * 6.2)); slats(a, b, 5.5, 3.6, watts=60); wash((s * 3.6, 3.2, 4.45), (s * 3.9, 5.5, 1.7), 75, "FFC48A", 74); L.prop("potted_plant_01", (s * 2.75, 4.7, 0.2), rz=s)
    for k in (-1, 0, 1):
        L.prop("wall_clock", (k * 0.62, 5.52, 3.02), rz=0.0, s=1.25)
    neon([(-1.55, 5.54, 3.52), (1.55, 5.54, 3.52)], accent, 22)
    # the desk: a curve of oak staves, a pale top, light under its edge
    n = 25; d = Part("anchor_desk"); O = (0, 4.62)
    for k in range(n):
        t = (k - (n - 1) / 2) * 0.058; d.box((2.3 * math.sin(t), O[1] - 2.3 * math.cos(t), 0.67), (0.131, 0.04, 0.86), wood, (0, 0, t), 0.003)
        if k % 2:
            point((2.42 * math.sin(t), O[1] - 2.42 * math.cos(t), 0.25), 0.28, accent, 0.03, seen=False)
    d.arc(O, 1.72, 2.41, 0.75, 1.10, 1.15, lam); d.arc(O, 2.29, 2.335, 0.735, 1.045, 1.075, brass); d.arc(O, 2.29, 2.33, 0.735, 0.215, 0.235, _lit(accent, 6.0))
    d.done(); top = 1.151; paper = photo.plain("EFECE3", 0.8); s = Part("papers"); r = random.Random(3)
    for k in range(14):
        s.box((-0.42 + r.gauss(0, 0.012), 2.52 + r.gauss(0, 0.01), top + 0.001 + k * 0.0012), (0.21, 0.29, 0.001), paper, (0, 0, 0.16 + r.gauss(0, 0.05)), 0)
    for x, y, a in ((0.36, 2.5, -0.3), (0.55, 2.6, 0.5)):
        s.box((x, y, top + 0.001), (0.21, 0.29, 0.001), paper, (0, 0, a), 0)
    s.done(); microphone((0.62, 2.72, top - 0.01), 0.5); L.prop("desk_lamp_arm_01", (-1.02, 2.72, top), rz=0.7, s=0.62); L.prop("stationery_supplies", (0.95, 2.84, top), rz=0.5); photo.vessel("tumbler", (0.5, 2.42, top))
    wash((-0.75, 4.25, 4.45), (0, 5.6, 2.2), 45, "CFE0FF", 80); rig((0, 3.0), back, watts=120, key=330, fill=130, dress=(HOT, "BFD8FF", HOT, "BFD8FF", HOT, "BFD8FF", HOT, "BFD8FF", HOT)); studio_camera((1.45, -0.05, 0), 0.34); point((0.4, -1.7, 2.3), 6, "FFD9B0", 0.3); air(0.010)
