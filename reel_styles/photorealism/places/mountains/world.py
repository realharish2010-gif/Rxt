"""A trail along the edge of a deep, forested valley in the Alps (Val Calanca, Switzerland), from laser survey data.

The ridge with its rocks, plants and near firs is drawn for every frame. The valley behind it, with its 790,000 trees,
was drawn once from several points on the ridge and moves by its true depth (backdrop.py). Two lights: "day" (a clear
midday, clouds drifting) and "morning" (low warm sun on the rock faces).
"""
import json

import cv2
import numpy as np

import backdrop
import develop as dev
import places

FPS = 30.0
HERBS = ("p_grass", "p_meadow", "p_fern", "p_bilberry", "p_heath")


class World(places.World):
    def __init__(self, wid):
        super().__init__(wid)
        self.ground = json.loads((places.HERE / wid / "ground.json").read_text())
        self.ground["z"] = np.array(self.ground["z"], np.float32) / 1000
        self.view = (None, None)                     # the light whose valley is loaded, and the valley

    def height(self, x, y):
        """Height of the trail's ground (metres), from a grid that runs along the view."""
        g = self.ground
        a = (x * g["ahead"][0] + y * g["ahead"][1] - g["from"][0]) / g["step"]
        b = (x * g["side"][0] + y * g["side"][1] - g["from"][1]) / g["step"]
        z = g["z"]
        a, b = min(max(a, 0), z.shape[0] - 1.001), min(max(b, 0), z.shape[1] - 1.001)
        i, j = int(a), int(b)
        u, v = a - i, b - j
        return float((z[i, j] * (1 - v) + z[i, j + 1] * v) * (1 - u) + (z[i + 1, j] * (1 - v) + z[i + 1, j + 1] * v) * u)

    def prepare(self, S):
        self.suns = {o.name[4:].split(".")[0]: o for o in self.parts["front"].objects if o.type == "LIGHT"}      # sun_day, sun_morning
        for o in self.suns.values():
            o.data.specular_factor = .45                 # or its glare would hide the coin's face
        for w in self.skies:                         # polished gold would mirror the wide glow around the sun and turn pale:
            nt = w.node_tree                         # what mirrors sees less of the sky than what is lit by it
            bg = next(n for n in nt.nodes if n.type == "BACKGROUND")
            path, less = nt.nodes.new("ShaderNodeLightPath"), nt.nodes.new("ShaderNodeMath")
            less.operation = "MULTIPLY_ADD"
            less.inputs[1].default_value, less.inputs[2].default_value = self.info["mirror_sky"] - 1, 1.0
            nt.links.new(path.outputs["Is Glossy Ray"], less.inputs[0])
            nt.links.new(less.outputs[0], bg.inputs["Strength"])
        self.tread()

    def tread(self):
        """Low grass around every mark and from there towards the lens, as if people had stopped there often: legs and feet show."""
        marks = {(*self.out(s["mark"])[:2], s["az"]) for s in self.info["spots"].values()}        # the same by day and in the morning
        for o in self.parts["front"].objects:
            if not o.name.startswith(HERBS):
                continue
            me = o.data
            at, size = np.empty(3 * len(me.vertices), np.float32), np.empty(3 * len(me.vertices), np.float32)
            me.vertices.foreach_get("co", at)
            me.attributes["scl"].data.foreach_get("vector", size)
            at, size = at.reshape(-1, 3), size.reshape(-1, 3)
            for x, y, az in marks:
                az, p = np.radians(az), at[:, :2] - np.array((x, y), np.float32)
                on, side = p @ [np.sin(az), np.cos(az)], p @ [np.cos(az), -np.sin(az)]
                d = np.hypot(side / .85, np.where(on < 0, on / 1.6, on / .5))
                t = np.clip((d - .25) / .75, 0, 1)
                size *= (.2 + .8 * t * t * (3 - 2 * t))[:, None]
            me.attributes["scl"].data.foreach_set("vector", size.ravel())
            me.update()

    def sky_of(self, spot):
        return next(w for w in self.skies if w.name.startswith("mt_sky_" + spot.spot["light"]))

    def stage(self, D, i, lo, hi):
        super().stage(D, i, lo, hi)
        light = D.places[D.shots[i].place].spot["light"]
        for k, o in self.suns.items():
            o.hide_render = k != light
        if self.view[0] != light:
            self.view = (light, backdrop.Backdrop(self.data / light))

    def finish(self, D, i, f, F, cams, scale):
        spot = D.places[D.shots[i].place]
        L = {**self.look, **self.info["lights"][spot.spot["light"]]}
        cam, q, s = cams[f], F[f], scale * L["scale"]
        H, W = q["z"].shape
        d, g, e, a, n, cover = dev.share(F, cams, f, scale=scale)
        near = d + g + e
        before, after = cams.get(f - 1, cam), cams.get(f + 1, cam)
        B, zb, vb = self.view[1].picture(cam, before, after, H, W, f / FPS)
        if (f - 1 in cams) != (f + 1 in cams):       # the first or last frame of the shot: only one neighbour to measure with
            vb = vb * 2
        im = near + B * (1 - cover)
        # the valley is clean already: the denoiser only gets what is near (and a little around it)
        m = cv2.dilate((cover[..., 0] > .002).astype(np.uint8), np.ones((7, 7), np.uint8))
        m = cv2.GaussianBlur(m.astype(np.float32), (0, 0), 1.5)[..., None]
        a = a + (1 - cover) * np.clip(B / (B.max(-1, keepdims=True) + .02) * .5, 0, 1)
        im = im.astype(np.float32)
        im = im * (1 - m) + dev.clean(im, a.astype(np.float32), n, keep=L["keep"] if scale == 1 else .04) * m
        front = cover[..., 0] > .3
        z = np.minimum(np.where(front, q["z"], zb), 1e6).astype(np.float32)
        if scale == 1:
            im = dev.shutter(im, np.where(front[..., None], dev.velocity(q), vb), z)
        im = dev.defocus(im.astype(np.float32), z, cam.focus, cam.blur)
        return dev.print_(im, self.curve, s=s, bloom=L["bloom"], vignette=L["vignette"], ev=L["ev"] + spot.ev, wb=L["wb"])
