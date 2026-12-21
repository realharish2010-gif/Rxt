"""Captions on their own overlay layer: always sharp, never graded, blurred or vignetted.
Inked Cutout Diorama captions (spec section 11): Montserrat ExtraBold, white, 3 px black outline,
black drop shadow 3 px down / 7 px blur / 70% (inked.look patches render.composite), centred on
y = 1335 of 1920, ONE line, at most ~700 px wide, 1-3 words per card, swapped on a single frame
(no pop, fade, scale, bounce, colour highlight or box)."""
import os
import bpy
import kit

FONT = os.path.join(os.path.dirname(__file__), "..", "assets", "Montserrat-ExtraBold.ttf")

# Roles: (cap size as fraction of frame height, default y from top, colour)
ROLES = {"caption": (0.0375, 1335 / 1920, "white"),   # 72 px
         "small": (0.022, 0.745, "white")}              # disclaimers only, under the caption band
SAFE_TOP, SAFE_BOTTOM, MAXW = 0.62, 0.76, 0.648        # 700 px of 1080
OUTLINE = 3 / 1920 * 16                                  # 3 px outline, in overlay units

def split_cards(body):
    """1-3 words per card, breaking after punctuation first, then into pairs."""
    words = body.split()
    out, cur = [], []
    for w in words:
        cur.append(w)
        if w[-1] in ",.!?;:" or len(cur) == 3 or (len(cur) == 2 and len(" ".join(cur)) > 14):
            out.append(" ".join(cur)); cur = []
    if cur:
        if len(cur) == 1 and out and len(out[-1].split()) == 1 and out[-1][-1] not in ",.!?;:":
            out[-1] += " " + cur[0]
        else:
            out.append(" ".join(cur))
    return out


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
    def __init__(self, main):
        self.scene = S = bpy.data.scenes.new("overlay")
        cam = bpy.data.cameras.new("ovcam"); cam.type = "ORTHO"; cam.ortho_scale = 16.0
        co = bpy.data.objects.new("ovcam", cam); S.collection.objects.link(co)
        co.location = (0, 0, 20); S.camera = co
        S.render.engine = "CYCLES"; S.cycles.device = "CPU"; S.cycles.samples = 12
        S.cycles.use_denoising = False; S.render.film_transparent = True
        S.view_settings.view_transform = "Standard"
        S.render.resolution_x, S.render.resolution_y = main.render.resolution_x, main.render.resolution_y
        S.frame_start, S.frame_end = main.frame_start, main.frame_end
        self.font = bpy.data.fonts.load(FONT)
        self.items = []   # (object, start, end, role, body) used by check.py

    def _mat(self, col):
        name = "ov_" + col
        if name in bpy.data.materials:
            return bpy.data.materials[name]
        m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree
        em = nt.nodes.new("ShaderNodeEmission")
        em.inputs["Color"].default_value = kit.rgb({"outline": "06120C", "shadow": "000000", "plate": "05070A"}.get(col, col))
        out = em.outputs[0]
        if col in ("shadow", "plate"):   # see-through black
            tr = nt.nodes.new("ShaderNodeBsdfTransparent"); mx = nt.nodes.new("ShaderNodeMixShader")
            mx.inputs["Fac"].default_value = 0.6 if col == "shadow" else 0.55
            nt.links.new(tr.outputs[0], mx.inputs[1]); nt.links.new(em.outputs[0], mx.inputs[2]); out = mx.outputs[0]
        nt.links.new(out, nt.nodes["Material Output"].inputs["Surface"])
        return m

    def _word(self, root, body, size, col, start, end):
        """The face of one run of text. Returns [face]."""
        out = []
        # the soft drop shadow is added when frames are composited (render.composite),
        # blurred from this layer's shape
        for z, off, bold, c in [(0.2, 0.0, OUTLINE, "000000"), (0.3, 0.0, 0.0, col)]:
            cu = bpy.data.curves.new("t", "FONT"); cu.body = body; cu.font = self.font
            cu.align_x = "LEFT"; cu.align_y = "CENTER"; cu.size = size * 16
            cu.offset = bold
            o = bpy.data.objects.new("t", cu); self.scene.collection.objects.link(o)
            cu.materials.append(self._mat(c)); o.parent = root
            o.location = (off * size * 5, -off * size * 8, z)
            kit.show_between(o, start, end)
            out.append(o)
        return out

    def text(self, body, role="caption", start=1, end=None, y=None, color=None, hi=None, pop=False, x=0.0, maxw=MAXW, plate=False,
             cards=True, times=None):
        """A caption. With cards=True (default) the line is cut into cards of 1-3 words at natural
        phrase breaks (keeping punctuation), shown one after another between start and end, each
        swapped on a single frame. times=[frame, ...] sets each card's start (one per card) to
        sync with the voice. Write the full line exactly as it is in meta.json."""
        if role == "caption" and cards and end:
            chunks = split_cards(body)
            if len(chunks) > 1:
                n = len(chunks)
                starts = list(times) if times and len(times) == n else [int(round(start + (end - start) * i / n)) for i in range(n)]
                for i, ch in enumerate(chunks):
                    self.text(ch, role, starts[i], starts[i + 1] if i + 1 < n else end, y=y, color=color, cards=False)
                return None
        hi, pop, plate = None, False, False             # this style never highlights, pops or boxes text
        size, dy, col = ROLES[role]
        col = color or col
        y = dy if y is None else y
        root = kit.empty((9 * x, 8 - 16 * y, 0), "txt", self.scene)
        runs = [(body, col)]
        if hi and hi in body:
            a, b = body.split(hi, 1)
            runs = [(r, c) for r, c in ((a, col), (hi, "gold"), (b, col)) if r.strip()]
        objs = [(self._word(root, r.strip(), size, c, start, end), r) for r, c in runs]
        self.scene.view_layers[0].update()
        space = size * 16 * 0.13
        gaps = [space if (i and (runs[i - 1][0].endswith(" ") or r.startswith(" "))) else 0.0
                for i, (o, r) in enumerate(objs)]
        widths = [o[0].dimensions.x for o, r in objs]
        total = sum(widths) + sum(gaps); cx = -total / 2
        for (o, r), w, g in zip(objs, widths, gaps):
            cx += g
            for part in o:
                part.location.x += cx
            cx += w
        if plate:   # a soft see-through dark plate behind the line, so it reads on any background
            h = size * 16
            bpy.ops.mesh.primitive_cube_add(size=1, location=(0, -h * 0.04, -0.5))
            pl = bpy.context.object
            pl.scale = (total + h * 0.9, h * 1.45, 0.1)
            bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)   # while still active
            bpy.context.scene.collection.objects.unlink(pl); self.scene.collection.objects.link(pl)
            bv = pl.modifiers.new("round", "BEVEL"); bv.width = h * 0.4; bv.segments = 6; bv.affect = "EDGES"
            pl.data.materials.append(self._mat("plate")); pl.parent = root
            kit.show_between(pl, start, end)
        fit = min(1.0, maxw * 9 / total) if total else 1.0
        root.scale = (fit,) * 3
        root["w"] = total
        if pop == "slam" and start > 1:   # hook lines: land big and snap into place
            for f, k in [(start, 1.45), (start + 3, 0.94), (start + 6, 1.03), (start + 8, 1.0)]:
                kit.key(root, "scale", f, (fit * k,) * 3)
        elif pop and start > 1:
            for f, k in [(start, 0.6), (start + 5, 1.08), (start + 9, 1.0)]:
                kit.key(root, "scale", f, (fit * k,) * 3)
        self.items.append((objs[0][0][0], start, end, role, body))
        return root

    def counter(self, v0, v1, f0, f1, end=None, role="caption", fmt=inr, y=None):
        """Climbing number: one text object per value step (every 2 frames), then holds v1."""
        steps = list(range(f0, f1, 2))
        for i, f in enumerate(steps):
            u = i / len(steps); u = u * u * (3 - 2 * u)
            self.text(fmt(v0 + (v1 - v0) * u), role, f, min(f + 2, f1), y=y, cards=False)
        self.text(fmt(v1), role, f1, end, y=y, cards=False)
