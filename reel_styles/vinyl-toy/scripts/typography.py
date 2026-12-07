"""Text on its own overlay layer: always sharp, never hidden by the city or blurred by depth of field.
Heavy white Poppins Black with a soft dark drop shadow (render.composite); one word per line may be highlighted in gold (`hi=`)."""
import bpy
import kit

# Roles: (cap size as fraction of frame height, default y from top, colour)
ROLES = {"label": (0.05, 0.17, "white"), "hero": (0.12, 0.25, "white"),
         "line": (0.082, 0.19, "white"), "small": (0.034, 0.34, "white"),
         "tag_a": (0.038, 0.40, "mint"), "tag_b": (0.038, 0.40, "coral")}
SAFE_TOP, SAFE_BOTTOM, MAXW = 0.12, 0.62, 0.86   # below 0.62 stays free for captions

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
        self.font = bpy.data.fonts.load(kit.FONT)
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
        for z, off, bold, c in [(0.3, 0.0, 0.0, col)]:
            cu = bpy.data.curves.new("t", "FONT"); cu.body = body; cu.font = self.font
            cu.align_x = "LEFT"; cu.align_y = "CENTER"; cu.size = size * 16
            cu.offset = bold * size * 16 * 0.5
            o = bpy.data.objects.new("t", cu); self.scene.collection.objects.link(o)
            cu.materials.append(self._mat(c)); o.parent = root
            o.location = (off * size * 5, -off * size * 8, z)
            kit.show_between(o, start, end)
            out.append(o)
        return out

    def text(self, body, role="line", start=1, end=None, y=None, color=None, hi=None, pop=True, x=0.0, maxw=MAXW, plate=False):
        """One centred line. hi="word" paints that word gold (one per line, the key word)."""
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

    def counter(self, v0, v1, f0, f1, end=None, role="hero", fmt=inr, y=None):
        """Climbing number: one text object per value step (every 2 frames), then holds v1."""
        steps = list(range(f0, f1, 2))
        for i, f in enumerate(steps):
            u = i / len(steps); u = u * u * (3 - 2 * u)
            self.text(fmt(v0 + (v1 - v0) * u), role, f, min(f + 2, f1), y=y, pop=False)
        self.text(fmt(v1), role, f1, end, y=y)
