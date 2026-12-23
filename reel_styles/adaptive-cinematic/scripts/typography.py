"""Text on its own layer, always sharp. Unlike the other styles it has no look of its own: set the trend's.

    ov = Overlay(S)
    ov.style(font="meme", col="FFFFFF", outline=0.10, shadow=0.0)        the default for every later line
    ov.text("when the wifi dies", "line", 1, 60, y=0.16)
    ov.text("WAIT", size=0.14, y=0.4, col="FFE600", rot=-6, pop="slam", start=30)
    ov.panel(0.0, 0.10, 1.0, 0.24, "FFFFFF")                             a bar, box or bubble behind text (x0, y0, x1, y1)

Sizes and positions are shares of the frame (y from the top). Fonts: see FONTS.
"""
import math, os
import bpy
import numpy as np
import kit, render

ASSETS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets")
FONTS = {"bold": "Poppins-Black.ttf",               # heavy geometric (our usual captions)
         "clean": "fonts/inter.ttf",                # what phone apps put on videos
         "meme": "fonts/anton.ttf",                 # tall condensed capitals
         "comic": "fonts/luckiest-guy.ttf",         # chunky cartoon and game titles (capitals only)
         "pixel": "fonts/press-start-2p.ttf",       # 8-bit
         "marker": "fonts/permanent-marker.ttf",    # handwritten with a pen
         "typewriter": "fonts/special-elite.ttf"}   # documents, evidence, old film
NO_RUPEE = {"comic", "marker", "pixel", "typewriter"}     # these have no ₹: such a line uses "bold"
ROLES = {"label": (0.032, 0.17), "hero": (0.12, 0.25), "line": (0.062, 0.17), "small": (0.026, 0.30)}
SAFE_TOP, SAFE_BOTTOM, MAXW = 0.10, 0.78, 0.88      # Instagram's own buttons and caption cover the rest


def inr(n):
    """Indian digit grouping: 2968000 -> ₹29,68,000"""
    s = str(int(round(n))); head, tail = s[:-3], s[-3:]
    parts = []
    while len(head) > 2:
        parts.insert(0, head[-2:]); head = head[:-2]
    if head:
        parts.insert(0, head)
    return "₹" + ",".join(parts + [tail])


class Overlay:
    def __init__(self, main, **style):
        self.scene = S = bpy.data.scenes.new("overlay")
        cam = bpy.data.cameras.new("ovcam"); cam.type = "ORTHO"; cam.ortho_scale = 16.0
        co = bpy.data.objects.new("ovcam", cam); S.collection.objects.link(co)
        co.location = (0, 0, 20); S.camera = co
        S.render.engine = "CYCLES"; S.cycles.device = "CPU"; S.cycles.samples = 16
        S.cycles.use_denoising = False; S.render.film_transparent = True
        S.cycles.transparent_max_bounces = 16
        S.view_settings.view_transform = "Standard"
        S.render.resolution_x, S.render.resolution_y = main.render.resolution_x, main.render.resolution_y
        S.frame_start, S.frame_end = main.frame_start, main.frame_end
        self.items, self.panels, self._fonts = [], [], {}
        self.look = dict(font="bold", col="FFFFFF", hi_col="FFC43D", outline=0.0, outline_col="000000", caps=False, space=1.0)
        _shadow(0.8)
        self.style(**style)

    def style(self, shadow=None, **kw):
        """The look of every later line: font, col, hi_col (the key word), outline (share of the letter size, 0 = none),
        outline_col, caps, space (letter spacing). shadow (0 to 1) is the soft drop shadow of the whole layer."""
        assert set(kw) <= set(self.look), f"unknown text settings {set(kw) - set(self.look)}"
        assert kw.get("font", "bold") in FONTS, f"font must be one of {list(FONTS)}"
        self.look.update(kw)
        if shadow is not None:
            _shadow(shadow)

    def _font(self, name):
        if name not in self._fonts:
            self._fonts[name] = bpy.data.fonts.load(os.path.join(ASSETS, FONTS[name]))
        return self._fonts[name]

    def _mat(self, col, alpha=1.0):
        name = f"ov_{col}_{alpha}"
        if name in bpy.data.materials:
            return bpy.data.materials[name]
        m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree
        em = nt.nodes.new("ShaderNodeEmission"); em.inputs["Color"].default_value = kit.rgb(col); out = em.outputs[0]
        if alpha < 1:
            tr = nt.nodes.new("ShaderNodeBsdfTransparent"); mx = nt.nodes.new("ShaderNodeMixShader")
            mx.inputs["Fac"].default_value = alpha
            nt.links.new(tr.outputs[0], mx.inputs[1]); nt.links.new(em.outputs[0], mx.inputs[2]); out = mx.outputs[0]
        nt.links.new(out, nt.nodes["Material Output"].inputs["Surface"])
        return m

    def _run(self, root, body, size, col, L):
        """One run of letters. Its outline is the same letters again behind it, pushed out in 20 directions: a smooth pen
        line, where Blender's own thickened letters grow spikes. Returns the face object."""
        cu = bpy.data.curves.new("t", "FONT"); cu.body = body; cu.font = self._font(L["font"])
        cu.align_x = "LEFT"; cu.align_y = "CENTER"; cu.size = size * 16; cu.space_character = L["space"]; cu.materials.append(self._mat(col))
        face = bpy.data.objects.new("t", cu); self.scene.collection.objects.link(face); face.parent = root; face.location = (0, 0, 0.3)
        r = L["outline"] * size * 16 * 0.5
        if r:
            back = cu.copy(); back.materials.clear(); back.materials.append(self._mat(L["outline_col"]))
            for k in range(20):
                o = bpy.data.objects.new("t", back); self.scene.collection.objects.link(o); o.parent = root; o["behind"] = 1
                a = k * math.tau / 20; o.location = (r * math.cos(a), r * math.sin(a), 0.1 + 0.001 * k)
        return face

    def text(self, body, role="line", start=1, end=None, y=None, col=None, hi=None, pop=True, x=0.0, maxw=MAXW, size=None,
             rot=0.0, align="center", **look):
        """One line. hi="word" paints that word in hi_col. pop: True (a small bounce), "slam" (lands big), "type" (letters one
        by one) or False (just there). x: -1 (left edge) to 1. align: center, or left (x is then the left end).
        Any setting of style() can be given for this line alone."""
        L = {**self.look, **look}
        if "₹" in body and L["font"] in NO_RUPEE:
            L["font"] = "bold"
        rs, ry = ROLES[role]; size = size or rs; y = ry if y is None else y; col = col or L["col"]
        up = (lambda s: s.upper()) if L["caps"] else (lambda s: s)
        root = kit.empty((4.5 * x, 8 - 16 * y, 0), "txt", self.scene); root.rotation_euler.z = math.radians(rot)
        runs = [(body, col)]
        if hi and hi in body:
            a, b = body.split(hi, 1)
            runs = [(r, c) for r, c in ((a, col), (hi, L["hi_col"]), (b, col)) if r.strip()]
        objs = [self._run(root, up(r.strip()), size, c, L) for r, c in runs]
        self.scene.view_layers[0].update()
        gap = size * 16 * 0.24
        gaps = [gap if i and (runs[i - 1][0].endswith(" ") or r.startswith(" ")) else 0.0 for i, (r, _) in enumerate(runs)]
        wide = [o.dimensions.x for o in objs]; total = sum(wide) + sum(gaps); cx = -total / 2 if align == "center" else 0.0
        groups, cur = [], None
        for o in root.children:                                      # a face and the outline made after it move together
            if o.get("behind"):
                cur.append(o)
            else:
                cur = [o]; groups.append(cur)
        for g, w, gp in zip(groups, wide, gaps):
            cx += gp
            for o in g:
                o.location.x += cx
            cx += w
        fit = min(1.0, maxw * 9 / total) if total else 1.0
        root.scale = (fit,) * 3; root["w"] = total
        kit.show_between(root, start, end)
        if pop == "type":
            for i, g in enumerate(groups):
                for o in g:
                    _typed(o, start, end, sum(len(r) for r, _ in runs[:i]))
        elif pop and start > 1:
            keys = [(0, 1.45), (3, 0.94), (6, 1.03), (8, 1.0)] if pop == "slam" else [(0, 0.6), (5, 1.08), (9, 1.0)]
            for f, k in keys:
                kit.key(root, "scale", start + f, (fit * k,) * 3)
        self.items.append((objs[0], start, end, size * 16 * 0.4 * fit, body))
        return root

    def counter(self, v0, v1, f0, f1, end=None, role="hero", fmt=inr, y=None, **look):
        """A climbing number, then holds v1."""
        steps = list(range(f0, f1, 2))
        for i, f in enumerate(steps):
            u = i / len(steps); u = u * u * (3 - 2 * u)
            self.text(fmt(v0 + (v1 - v0) * u), role, f, min(f + 2, f1), y=y, pop=False, **look)
        self.text(fmt(v1), role, f1, end, y=y, **look)

    def panel(self, x0, y0, x1, y1, col="FFFFFF", alpha=1.0, radius=0.0, start=1, end=None, tail=None):
        """A flat bar, card or bubble under the text, in shares of the frame. radius: rounded corners, as a share of the
        frame's width. tail=(x, y): a speech bubble's point."""
        w, h, r = (x1 - x0) * 9, (y1 - y0) * 16, max(1e-3, radius * 9)
        r = min(r, w / 2, h / 2); cx, cy = (x0 + x1) / 2 * 9 - 4.5, 8 - (y0 + y1) / 2 * 16
        pts = [(cx + sx * (w / 2 - r) + r * math.cos(a), cy + sy * (h / 2 - r) + r * math.sin(a))
               for sx, sy, a0 in ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270))
               for a in [math.radians(a0 + 11.25 * k) for k in range(9)]]
        faces = [list(range(len(pts)))]
        if tail:
            tx, ty = tail[0] * 9 - 4.5, 8 - tail[1] * 16
            bx = min(max(tx, cx - w / 2 + r + 0.35), cx + w / 2 - r - 0.35); by = cy - math.copysign(h / 2 - 0.05, cy - ty)
            faces.append([len(pts), len(pts) + 1, len(pts) + 2]); pts += [(bx - 0.35, by), (bx + 0.35, by), (tx, ty)]
        me = bpy.data.meshes.new("panel"); me.from_pydata([(a, b, -0.5 + 0.001 * len(self.panels)) for a, b in pts], [], faces)
        o = bpy.data.objects.new("panel", me); self.scene.collection.objects.link(o); me.materials.append(self._mat(col, alpha))
        kit.show_between(o, start, end); self.panels.append(o)
        return o


def _typed(o, start, end, before):
    """Letters appear one by one, about 15 a second. A text can't be keyframed, so each length is its own object."""
    body = o.data.body
    for i in range(1, len(body)):
        f = start + 2 * (before + i - 1)
        if end is None or f < end:
            c = o.copy(); c.data = o.data.copy(); c.data.body = body[:i]; c.animation_data_clear(); o.users_collection[0].objects.link(c)
            kit.show_between(c, f, f + 2)
    o.animation_data_clear(); kit.show_between(o, start + 2 * (before + len(body) - 1), end)


def _shadow(amount):
    """The soft dark shadow just under every letter (0 = none), drawn when the frame is put together."""
    def composite(base, top):
        h = base.shape[0]; al = top[..., 3]; out = base.copy()
        if amount:
            sh = np.clip(np.roll(render._blur(al, h * 0.007), -int(h * 0.004), axis=0) * 1.15, 0, amount)
            out[..., :3] *= (1 - sh * (1 - al))[..., None]
        a = al[..., None]
        out[..., :3] = top[..., :3] * a + out[..., :3] * (1 - a); out[..., 3] = 1
        return out
    render.composite = composite
