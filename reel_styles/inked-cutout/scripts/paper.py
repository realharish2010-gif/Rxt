"""The characters as real printed cutouts. Every part of a drawing (legs, shorts, arms, neck, shirt, head, cap) is its
own sheet of board, cut along its ink line and glued a little in front of the one behind it, so true shadows fall
between the sheets and the sun shows their cut edges. The shapes and colours are the ones of mascot.py and cutout.py.

    for part in paper.parts(look, state): ...           what a pose is made of, back sheet first
    paper.mesh(part, ...), paper.ink(part, ...)          its board and its print, worked out once and kept

inked.Cutout uses this; a scene never needs it.
"""
import math, os
import bpy
import numpy as np
from mathutils import Vector, geometry
from PIL import Image, ImageDraw, ImageFilter
import cutout as C
import mascot as M
import kit

BOARD, STEP = 0.010, 0.019            # metres: how thick a sheet is, and from one sheet to the next
CORE = "CBBE9F"                       # the board where it is cut


class Part:
    """One sheet. shape: what decides its outline; ink: what decides its picture (same words = same sheet)."""
    def __init__(self, name, fill, details=None, shape=(), ink=()):
        self.name, self.fill, self.details = name, fill, details
        self.shape = (name, *shape); self.ink = (*self.shape, *ink)

    def draw(self):
        lay = C.new(); self.fill(lay, ImageDraw.Draw(lay)); img = C.new(); C.outlined(img, lay)
        if self.details:
            self.details(ImageDraw.Draw(img))
        return img.resize((C.CW, C.CH), Image.LANCZOS)


def parts(look, st):
    return _fino(look, st) if look.get("species") == "camel" else _person(look, st)


def _r(v):
    return tuple(_r(i) if isinstance(i, (tuple, list)) else round(i, 1) if isinstance(i, float) else i for i in v)


def _over(arm, cx):
    """Where an arm belongs: behind the shirt (its sleeve covers the shoulder), in front of it, or in front of the face."""
    (hx, hy) = arm[1]
    return "back" if abs(hx - cx) > 330 or hy > 1260 else "face" if hy < 760 else "front"


def _swing(st, cx, y0, reach, side):
    """(shoulder, elbow, hand, glove angle, glove kind) of the far and the near arm in side view."""
    ph = st.get("phase", 0.0) * 2 * math.pi; gait = st.get("gait"); run = gait == "run"; out = []
    for k in (math.pi, 0.0):
        a = math.sin(ph + k + math.pi) if gait in ("walk", "run") else 0.0; sw = math.radians(a * (48 if run else 25))
        e = (cx + side * math.sin(sw) * 220, y0 + math.cos(sw) * 230)
        h = (e[0] + side * 150 * (0.4 + 0.6 * max(0, a)), e[1] - 120 * (0.5 + 0.5 * max(0, a))) if run else (cx + side * math.sin(sw) * reach, y0 + math.cos(sw) * (reach + 10))
        out.append(((cx, y0), e, h, side * 60 if run else 180 - side * math.degrees(sw), "fist" if run else "rest"))
    return out


# ---------------------------------------------------------------- Mr. Fino (the same shapes and colours as mascot.draw)
def _fino(look, st):
    cx, hy, S, poly, ell, chord, taper = C.CX, M.HY, C.S, C.poly, C.ell, C.chord, C.taper
    side = st.get("facing", 1) if st.get("view") == "side" else 0; m = side or look.get("muzzle", 1); gait = st.get("gait", "stand"); arms = st.get("arms", {})
    moving = side and gait in ("walk", "run"); ph = round(st.get("phase", 0.0), 3); out = []
    if moving:
        feet = [(ft[0], ft[1] + 30, side) for _, _, ft in C._gait_legs(st)]
    elif gait == "sit":
        feet = [(cx + s * 185, 1790, 0) for s in (-1, 1)]
    else:
        feet = [(cx + s * 160, C.FOOT, 0) for s in (-1, 1)]

    def legs(_, d):
        if moving:
            for hip, knee, ft in C._gait_legs(st):
                taper(d, (hip[0], 1400), knee, 92, 80, M.TAN); taper(d, knee, ft, 80, 70, M.TAN)
        else:
            for s in (-1, 1):
                if gait == "sit":
                    taper(d, (cx + s * 150, 1400), (cx + s * 180, 1520), 95, 85, M.TAN); taper(d, (cx + s * 180, 1520), (cx + s * 180, 1740), 85, 75, M.TAN)
                else:
                    taper(d, (cx + s * 150, 1560), (cx + s * 150, 1900), 82, 74, M.TAN)
        for ft in feet:
            M.foot(d, *ft)

    def limb(sh, e, h, ang, kind, w=(92, 88, 80), col=M.TAN):
        def f(_, d):
            taper(d, sh, e, w[0], w[1], col); taper(d, e, h, w[1], w[2], col); C.glove(d, h, ang, kind, M.YELLOW)
        return f

    def neck(_, d):
        back = cx - m * 175; pts = [(back + m * 60, hy - 60)]
        for i in range(7):
            y = hy + 40 + i * 48; pts += [(back - m * (70 + (i % 2) * 40), y), (back - m * 10, y + 26)]
        poly(d, pts + [(back + m * 80, 690), (back + m * 140, hy + 60)], fill=M.MANE)
        poly(d, [(cx - m * 150, hy + 120), (cx + m * 95, hy + 200), (cx + m * 115, 760), (cx - m * 140, 760)], fill=M.TAN)
        poly(d, [(cx - m * 150, hy + 120), (cx - m * 70, hy + 160), (cx - m * 70, 760), (cx - m * 140, 760)], fill=M.TAN_SH)

    def head(_, d):
        ex, ey = cx - m * 210, hy - 5
        poly(d, [(ex + m * 50, ey - 55), (ex - m * 120, ey - 110), (ex - m * 215, ey - 60), (ex - m * 200, ey + 10), (ex - m * 110, ey + 55), (ex + m * 40, ey + 55)], fill=M.TAN)
        poly(d, [(ex - m * 5, ey - 35), (ex - m * 120, ey - 80), (ex - m * 185, ey - 45), (ex - m * 170, ey + 5), (ex - m * 100, ey + 30), (ex, ey + 30)], fill=M.EAR_IN)
        ell(d, (cx - m * 20, hy), M.CR, M.CR - 10, fill=M.TAN_SH); ell(d, (cx + m * 5, hy + 5), M.CR - 22, M.CR - 28, fill=M.TAN)
        ell(d, (cx + m * 60, hy + 130), 200, 135, fill=M.TAN); ell(d, (cx + m * 225, hy + 85), 190, 140, fill=M.TAN)
        ell(d, (cx + m * 225, hy + 215), 165, 70, fill=M.TAN_SH); ell(d, (cx + m * 225, hy + 200), 150, 55, fill=M.TAN); ell(d, (cx + m * 300, hy + 95), 120, 125, fill=M.MUZZLE)

    def cap(_, d):
        chord(d, (cx - m * 15, hy - 85), M.CR + 15, 205, 180, 360, fill=M.GREEN)
        d.rectangle([S(cx - M.CR - 25 - m * 15), S(hy - 102), S(cx + M.CR - m * 15), S(hy - 70)], fill=M.GREEN_SH); bx = cx + m * 175
        poly(d, [(cx + m * 40, hy - 105), (bx + m * 210, hy - 120), (bx + m * 240, hy - 92), (bx + m * 170, hy - 58), (cx + m * 20, hy - 66)], fill=M.GREEN_SH)
        ell(d, (cx - m * 15, hy - 288), 28, 17, fill=M.GREEN)

    def cap_ink(d):
        C.arc(d, (cx - m * 15, hy - 85), 125, 205, 250, 290, C.INNER, M.GREEN_SH)
        taper(d, (cx - M.CR - 25 - m * 15, hy - 102), (cx + M.CR - m * 15, hy - 102), C.INNER, C.INNER, C.INK); M.label(d, (cx + m * 20, hy - 175), "FINO", 104)
    out.append(Part("legs", legs, lambda d: [M.foot_marks(d, *ft) for ft in feet], (gait, side, ph) if moving else (gait == "sit",)))
    front, face = [], []
    if side:
        far, near = _swing(st, cx, 780, 460, side)
        out.append(Part("far", limb(*far, w=(80, 72, 66), col=M.TAN_SH), None, (gait, side, ph))); front.append(Part("near", limb(*near, w=(80, 72, 66)), None, (gait, side, ph)))
    else:
        pose = {n: arms.get(n) or C.arm_pose("rest", n) for n in ("left", "right")}
        if all(a[3] == "fist" and abs(a[1][0] - cx) < 140 for a in pose.values()) and all(780 < a[1][1] < 1260 for a in pose.values()):      # arms folded, his signature
            def folded(_, d):
                taper(d, (cx + 325, 900), (cx + 330, 1080), 96, 88, M.TAN); taper(d, (cx - 325, 900), (cx - 330, 1130), 96, 90, M.TAN)
                taper(d, (cx - 330, 1130), (cx + 280, 1110), 90, 86, M.TAN); C.glove(d, (cx + 330, 1100), 95, "fist", M.YELLOW)
            front.append(Part("folded", folded))
        else:
            for n, a in pose.items():
                s = -1 if n == "left" else 1; where = _over(a, cx); p = Part(f"arm_{n}", limb((cx + s * 318, 868) if where == "back" else (cx + s * 325, 900), *a, w=(92, 88, 80)), None, (where == "back", _r(a)))
                {"back": out, "front": front, "face": face}[where].append(p)
    out.append(Part("shorts", lambda _, d: M.shorts(d, cx, side), lambda d: M.shorts_details(d, cx, side), (bool(side),)))
    out.append(Part("neck", neck, None, (m,)))
    out.append(Part("polo", lambda _, d: M.polo(d, cx, side), lambda d: M.polo_details(d, look, cx, side), (side,)))
    mood = (st.get("blink"), st.get("eyes"), st.get("mouth"), st.get("brows"), st.get("brow_up"))
    return out + front + [Part("head", head, lambda d: M.head_details(d, look, st, cx, m, side, hy), (m,), (side, mood)), Part("cap", cap, cap_ink, (m,))] + face


# ---------------------------------------------------------------- everyone else (the same shapes and colours as cutout.draw)
def _person(look, st):
    cx, cy, taper = C.CX, C.HCY, C.taper; side = st.get("facing", 1) if st.get("view") == "side" else 0; gait = st.get("gait", "stand"); sit = gait == "sit"
    moving = side and gait in ("walk", "run"); ph = round(st.get("phase", 0.0), 3); cuff = C.hexc(look.get("accent_col", "#C42E34")); kind = look.get("outfit", "jacket"); box, out = {}, []; long_ = look.get("hair") == "long"

    def shoes(_, d):
        if moving:
            for _, _, ft in C._gait_legs(st):
                C.ell(d, (ft[0] + side * 40, ft[1] + 5), 88, 32, fill=C.hexc(look.get("shoe_col", "#5C3224")))
        else:
            for s in (-1, 1):
                C._shoe(d, cx + s * (170 if sit else 110 if kind == "saree" else 140), 1770 if sit else 1990, look)

    def legs(_, d):                                             # drawn over the shoes, in ink: they need no outline of their own
        if moving:
            for hip, knee, ft in C._gait_legs(st):
                taper(d, (hip[0], hip[1] - 60), knee, 34, 31, C.INK); taper(d, knee, ft, 31, 28, C.INK)
        elif sit:
            for s in (-1, 1):
                taper(d, (cx + s * 105, 1330), (cx + s * 160, 1500), 34, 31, C.INK); taper(d, (cx + s * 160, 1500), (cx + s * 160, 1720), 31, 28, C.INK)
        elif kind != "saree":
            for s in (-1, 1):
                taper(d, (cx + s * 105, 1330), (cx + s * 125, 1905), 34, 28, C.INK)

    def limb(sh, e, h, ang, hand):
        def f(lay, d):
            C.glove(d, h, ang, hand, cuff)
        def ink(d):
            C.glove_lines(d, h, ang)
        p = Part("", f, ink); draw = p.draw

        def both():                                             # the stick of the arm runs under the glove
            img = Image.new("RGBA", (C.CW, C.CH), (0, 0, 0, 0)); a = C.new(); d = ImageDraw.Draw(a); taper(d, sh, e, 34, 31, C.INK); taper(d, e, h, 31, 28, C.INK)
            img.alpha_composite(a.resize((C.CW, C.CH), Image.LANCZOS)); img.alpha_composite(draw()); return img
        p.draw = both; return p

    def named(p, name, *shape):
        p.name = name; p.shape = p.ink = (name, *shape); return p

    def torso(_, d):
        if side:
            oc = C.hexc(look.get("outfit_col", "#2C3C70")); bot = 1385 if kind not in ("dress", "saree", "kurta") else 1470 if kind == "kurta" else 1600; box["b"] = (None, bot, oc, None)
            C.poly(d, [(cx - 150, 690), (cx + 150, 690), (cx + 190, bot), (cx - 190, bot)], fill=oc); C.poly(d, [(cx - side * 150, 690), (cx - side * 40, 690), (cx - side * 70, bot), (cx - side * 190, bot)], fill=C.darker(oc))
        else:
            box["b"] = C.outfit_front(d, look, cx, sit)

    def torso_ink(d):
        k, bot, oc, ac = box["b"]
        taper(d, (cx + side * 20, 700), (cx + side * 20, bot - 5), C.INNER, C.INNER, C.INK) if side else C.outfit_details(d, look, cx, k, bot, oc, ac)

    def head(lay, d):
        if not long_:
            C.hair_back(d, look, cx, cy)
        C.head_fill(lay, cx, cy, C.HR, C.SHADE.get(look.get("shade", "day"), C.SHADE["day"])); d = ImageDraw.Draw(lay)
        box["h"] = C.hair_front(d, look, cx, cy, side); C.hat(d, look, cx, cy, side)

    def head_ink(d):
        C.hair_lines(d, box["h"], C.darker(C.hexc(look.get("hair_col", "#46302A")), 0.45)); C.face(d, look, st, cx, cy, side)
    feet = Part("legs", shoes, lambda d: legs(None, d), (gait, side, ph) if moving else (sit,))
    out.append(feet); front, face = [], []
    if side:
        far, near = _swing(st, cx, 760, 470, side); out.append(named(limb(*far), "far", gait, side, ph)); front.append(named(limb(*near), "near", gait, side, ph))
    else:
        for n in ("left", "right"):
            s = -1 if n == "left" else 1; a = (st.get("arms") or {}).get(n) or C.arm_pose("rest", n)
            (face if _over(a, cx) == "face" else front).append(named(limb((cx + s * 230, 730), *a), f"arm_{n}", _r(a)))
    mood = (st.get("blink"), st.get("eyes"), st.get("mouth"), st.get("brows"), st.get("brow_up"))
    if long_:                                                   # it falls behind the shoulders
        out.append(Part("hair", lambda _, d: C.hair_back(d, look, cx, cy)))
    return out + [Part("body", torso, torso_ink, (side, sit))] + front + [Part("head", head, head_ink, (side,), (mood,))] + face


# ---------------------------------------------------------------- cutting a sheet
def _outline(a):
    """Closed outlines of alpha > 0.5, with sub-pixel corners: [(n, 2) x, y in pixels]."""
    a = np.pad(a, 1); b = a > 0.5; seg = {}
    q = b[:-1, :-1] * 1 + b[:-1, 1:] * 2 + b[1:, 1:] * 4 + b[1:, :-1] * 8
    E = {1: ((3, 0),), 2: ((0, 1),), 3: ((3, 1),), 4: ((1, 2),), 5: ((3, 0), (1, 2)), 6: ((0, 2),), 7: ((3, 2),), 8: ((2, 3),), 9: ((2, 0),), 10: ((0, 1), (2, 3)), 11: ((2, 1),), 12: ((1, 3),), 13: ((1, 0),), 14: ((0, 3),)}
    ends = (((0, 0), (1, 0)), ((1, 0), (1, 1)), ((0, 1), (1, 1)), ((0, 0), (0, 1)))
    key = lambda x, y, e: (x, y, 0) if e == 0 else (x + 1, y, 1) if e == 1 else (x, y + 1, 0) if e == 2 else (x, y, 1)
    pos = {}
    for y, x in zip(*(v.tolist() for v in np.nonzero((q > 0) & (q < 15)))):
        for e0, e1 in E[int(q[y, x])]:
            for e in (e0, e1):
                k = key(x, y, e)
                if k not in pos:
                    (ax, ay), (bx, by) = ends[e]; u, v = float(a[y + ay, x + ax]), float(a[y + by, x + bx]); t = (0.5 - u) / (v - u); pos[k] = (x + ax + (bx - ax) * t - 0.5, y + ay + (by - ay) * t - 0.5)
            seg[key(x, y, e0)] = key(x, y, e1)
    out = []
    while seg:
        k0, k = next(iter(seg.items())); ring = [k0]; seg.pop(k0)
        while k != k0 and k in seg:
            ring.append(k); k = seg.pop(k)
        if len(ring) > 12:
            out.append(np.array([pos[i] for i in ring]))
    return out


def _thin(p, tol=0.35):
    """Drops outline points that lie on a straight line."""
    keep = np.zeros(len(p), bool); far = int(((p - p[0]) ** 2).sum(1).argmax()); keep[[0, far]] = True; todo = [(0, far), (far, len(p))]; q = np.vstack([p, p[:1]])
    while todo:
        a, b = todo.pop()
        if b - a < 2:
            continue
        d = q[b] - q[a]; n = math.hypot(*d) or 1; h = np.abs(d[0] * (q[a + 1:b, 1] - q[a, 1]) - d[1] * (q[a + 1:b, 0] - q[a, 0])) / n; i = int(h.argmax())
        if h[i] > tol or b - a > 24:
            i += a + 1; keep[i % len(p)] = True; todo += [(a, i), (i, b)]
    return p[keep]


def mesh(name, img, mpp, bend, mats):
    """The board itself: printed front, bare back, cut edge. It is slightly bent, as card is."""
    al = img if img.mode == "L" else img.split()[3]; w, h = al.size; hw, hh = w // 2, h // 2; small = al.resize((hw, hh), Image.BOX); half = np.asarray(small, np.float32) / 255; foot = C.FOOT * C.U
    rings = [_thin(r) * 2 + 0.5 for r in _outline(half)]; pts, edges = [], []
    for r in rings:
        n0 = len(pts); pts += r.tolist(); edges += [(n0 + i, n0 + (i + 1) % len(r)) for i in range(len(r))]
    inner = np.asarray(small.filter(ImageFilter.GaussianBlur(4)), np.float32) / 255 > 0.97; g = 0.03 / mpp
    gx, gy = (v.ravel() for v in np.meshgrid(np.arange(g / 2, w - 2, g), np.arange(g / 2, h - 2, g))); ok = inner[(gy / 2).astype(int), (gx / 2).astype(int)]; pts += np.stack([gx[ok], gy[ok]], 1).tolist()
    V, _, F, *_ = geometry.delaunay_2d_cdt([Vector(p) for p in pts], edges, [], 0, 1e-5)
    V = np.array([tuple(v) for v in V], np.float64); F = np.array([f for f in F if len(f) == 3], np.int64); c = V[F].mean(1) / 2
    F = F[half[np.clip(c[:, 1], 0, hh - 1).astype(int), np.clip(c[:, 0], 0, hw - 1).astype(int)] > 0.5]; P = V[F]
    turn = (P[:, 1, 0] - P[:, 0, 0]) * (P[:, 2, 1] - P[:, 0, 1]) - (P[:, 1, 1] - P[:, 0, 1]) * (P[:, 2, 0] - P[:, 0, 0]) > 0; F[turn] = F[turn][:, ::-1]
    n = len(V); co, tri, mat = [V, V], [F, F[:, ::-1] + n], [np.zeros(len(F), np.int32), np.ones(len(F), np.int32)]; dy = [np.full(n, -BOARD / 2), np.full(n, BOARD / 2)]; k = 2 * n
    for r in rings:
        m = len(r); i = np.arange(m); j = (i + 1) % m; co += [r, r]; dy += [np.full(m, -BOARD / 2), np.full(m, BOARD / 2)]
        tri += [np.stack([i + k, i + k + m, j + k + m], 1), np.stack([i + k, j + k + m, j + k], 1)]; mat.append(np.ones(2 * m, np.int32)); k += 2 * m
    co, tri, mat, dy = np.concatenate(co), np.concatenate(tri).astype(np.int32), np.concatenate(mat), np.concatenate(dy); x, z = (co[:, 0] - w / 2) * mpp, (foot - co[:, 1]) * mpp
    me = bpy.data.meshes.new(name); me.vertices.add(len(co)); me.vertices.foreach_set("co", np.stack([x, dy + bend(x, z), z], 1).astype(np.float32).ravel())
    me.loops.add(tri.size); me.loops.foreach_set("vertex_index", tri.ravel()); me.polygons.add(len(tri)); me.polygons.foreach_set("loop_start", np.arange(0, tri.size, 3, dtype=np.int32)); me.polygons.foreach_set("loop_total", np.full(len(tri), 3, np.int32))
    for q in mats:
        me.materials.append(q)
    me.polygons.foreach_set("material_index", mat); uv = me.uv_layers.new(name="uv"); uv.data.foreach_set("uv", (co[tri.ravel()] / (w, h) * (1, -1) + (0, 1)).astype(np.float32).ravel()); me.update(calc_edges=True); me.shade_smooth()
    return me


# ---------------------------------------------------------------- printing it
_GRAIN = {}


def _grain(seed, w, h):
    if seed not in _GRAIN:
        rng = np.random.default_rng(seed); big = lambda n: np.asarray(Image.fromarray(rng.random((max(2, h // n), max(2, w // n))).astype(np.float32), "F").resize((w, h), Image.BICUBIC))
        _GRAIN[seed] = ((0.975 + 0.05 * big(90)) * (0.985 + 0.03 * rng.random((h, w), np.float32))).astype(np.float32), np.clip((big(26) * 0.6 + big(7) * 0.4 - 0.66) * 9, 0, 1).astype(np.float32)
    return _GRAIN[seed]


def ink(img, seed):
    """The print: ink a little uneven, the paper's own tone in the whites, the cut edge scuffed where hands touched it.
    The marks belong to the sheet, so they stay put when the drawing on it changes."""
    w, h = img.size; tone, worn = _grain(seed, w, h); al = img.split()[3]; bb = al.getbbox() or (0, 0, 2, 2); bb = (max(0, bb[0] - 6), max(0, bb[1] - 6), min(w, bb[2] + 6), min(h, bb[3] + 6)); cut = (slice(bb[1], bb[3]), slice(bb[0], bb[2]))
    a = np.asarray(img.crop(bb), np.float32) / 255; al = al.crop(bb)
    rgb = np.where(a[..., 3:] > 0.5, a[..., :3], np.array(C.INK[:3], np.float32) / 255) * tone[cut][..., None] * np.array([0.985, 0.968, 0.925], np.float32)      # the ink bleeds to the cut: no pale rim
    rim = np.clip((0.80 - np.asarray(al.filter(ImageFilter.GaussianBlur(5)), np.float32) / 255) / 0.3, 0, 1); k = (worn[cut] * rim * 0.75)[..., None]
    out = Image.new("RGB", (w, h), C.INK[:3]); out.paste(Image.fromarray((np.clip(rgb * (1 - k) + np.array([0.86, 0.83, 0.76], np.float32) * k, 0, 1) * 255).astype(np.uint8), "RGB"), bb[:2])
    return out


def stock(name, image):
    """Matt art paper: the picture, fine fibres, a faint sheen at low angles. It only shows what light falls on it."""
    m = bpy.data.materials.new(name); m.use_nodes = True; m["rxt_up"] = 1; nt = m.node_tree; N, L = nt.nodes, nt.links.new; b = N["Principled BSDF"]
    t = N.new("ShaderNodeTexImage"); t.image = image; t.interpolation = "Cubic"; L(t.outputs["Color"], b.inputs["Base Color"])
    g = N.new("ShaderNodeTexCoord"); z = N.new("ShaderNodeTexNoise"); z.inputs["Scale"].default_value = 420; z.inputs["Detail"].default_value = 4; z.inputs["Roughness"].default_value = 0.7; L(g.outputs["Object"], z.inputs["Vector"])
    w = N.new("ShaderNodeTexNoise"); w.inputs["Scale"].default_value = 7; w.inputs["Detail"].default_value = 3; L(g.outputs["Object"], w.inputs["Vector"])
    p = N.new("ShaderNodeBump"); p.inputs["Strength"].default_value = 0.35; p.inputs["Distance"].default_value = 0.0006; L(z.outputs["Fac"], p.inputs["Height"])
    q = N.new("ShaderNodeBump"); q.inputs["Strength"].default_value = 0.3; q.inputs["Distance"].default_value = 0.004; L(w.outputs["Fac"], q.inputs["Height"]); L(q.outputs[0], p.inputs["Normal"]); L(p.outputs[0], b.inputs["Normal"])
    r = N.new("ShaderNodeMapRange"); r.inputs["To Min"].default_value = 0.42; r.inputs["To Max"].default_value = 0.66; L(w.outputs["Fac"], r.inputs["Value"]); L(r.outputs[0], b.inputs["Roughness"]); b.inputs["Specular IOR Level"].default_value = 0.42
    return m


def core():
    m = bpy.data.materials.get("paper_core")
    if not m:
        m = bpy.data.materials.new("paper_core"); m.use_nodes = True; m["rxt_up"] = 1; b = m.node_tree.nodes["Principled BSDF"]; b.inputs["Base Color"].default_value = kit.rgb(CORE); b.inputs["Roughness"].default_value = 0.9
    return m
