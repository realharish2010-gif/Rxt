"""3D text on a separate overlay scene: always sharp, never hidden behind the set."""
import bpy, math
import kit

# Roles: (cap size as fraction of frame height, default y from top, colour)
ROLES = {"label": (0.034, 0.18, "cream"), "hero": (0.085, 0.25, "cream"),
         "line": (0.042, 0.19, "cream"), "small": (0.026, 0.33, "cream"),
         "tag_a": (0.032, 0.40, "mint"), "tag_b": (0.032, 0.40, "coral")}
SAFE_TOP, SAFE_BOTTOM, MAXW = 0.12, 0.62, 0.84   # below 0.62 is left free for captions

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
        em = nt.nodes.new("ShaderNodeEmission"); em.inputs["Color"].default_value = kit.rgb(col)
        nt.links.new(em.outputs[0], nt.nodes["Material Output"].inputs["Surface"])
        return m

    def text(self, body, role="line", start=1, end=None, y=None, color=None, pop=True, x=0.0, maxw=MAXW):
        size, dy, col = ROLES[role]
        y = dy if y is None else y
        root = kit.empty((9 * x, 8 - 16 * y, 0), "txt", self.scene)
        main = None
        for z, off, bold, c in [(0.2, 0.0, 0.0, color or col), (0.0, 0.07, 0.05, "shade")]:
            cu = bpy.data.curves.new("t", "FONT"); cu.body = body; cu.font = self.font
            cu.align_x = "CENTER"; cu.align_y = "CENTER"; cu.size = size * 16
            cu.offset = bold * size * 16 * 0.5
            o = bpy.data.objects.new("t", cu); self.scene.collection.objects.link(o)
            cu.materials.append(self._mat(c)); o.parent = root
            o.location = (off * size * 5, -off * size * 8, z)
            kit.show_between(o, start, end)
            main = main or o
        self.scene.view_layers[0].update()
        w = main.dimensions.x
        fit = min(1.0, maxw * 9 / w) if w else 1.0
        root.scale = (fit,) * 3
        if pop and start > 1:
            for f, k in [(start, 0.6), (start + 5, 1.08), (start + 9, 1.0)]:
                kit.key(root, "scale", f, (fit * k,) * 3)
        self.items.append((main, start, end, role, body))
        return root

    def counter(self, v0, v1, f0, f1, end=None, role="hero", fmt=inr, y=None):
        """Climbing number: one text object per value step (every 2 frames), then holds v1."""
        steps = list(range(f0, f1, 2))
        for i, f in enumerate(steps):
            u = i / len(steps); u = u * u * (3 - 2 * u)
            self.text(fmt(v0 + (v1 - v0) * u), role, f, min(f + 2, f1), y=y, pop=False)
        self.text(fmt(v1), role, f1, end, y=y)
