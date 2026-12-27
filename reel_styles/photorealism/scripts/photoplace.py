"""photoplace.py: a ready-made place made from one 360-degree photo of a real spot.

Somebody stood there with a tripod and photographed everything around, in the full range of its light. The machine
(photo_places.py in the repo root) measured how far every point of that photo is and where the ground lies. Here the photo
becomes a place to film in:
  - every point of a frame is looked up in the photo where it really is, so posts, trees and furniture slide over what is
    behind them when the camera moves;
  - the characters stand on the real ground, lit by the photo's own light, and mirror the real surroundings;
  - Blender only draws the characters, on a plain ground. The shadow they cast there is laid over the photo.
The camera stays within a step or two of where the tripod stood (the spot's "cam" box): from there the photo is right.

Files of a place: photo.exr (the picture, in scene light), far.png (one over the distance of ground, walls and sky, 16 bit),
front.png (the same for what stands in front of them, see photoview.py), light.exr (the light from all around, without the sun).
place.json "photo": eye (height of the lens above the ground), near (the distance far.png calls 1), ground (colour of the ground), lit (what it looks like without a shadow on it), sink (how deep shoes go into soft
ground), sun. A spot's "gold" is how much more
or less light polished things mirror there (red, green, blue), so that the coin is the same satin gold everywhere.
"""
import math
import pathlib
import time

import bpy
import cv2
import numpy as np
from mathutils import Vector

import develop as dev
import places
from backdrop import _slide
from photoview import View

HERE = pathlib.Path(__file__).resolve().parent
BARE = 14.0                                  # metres of plain ground around the tripod that catch shadows
SOFT = 1.3                                   # under a grey sky or lamps a true shadow is so faint that feet seem to hover: deepened
DEEP, PALE = 1.1, .6                         # in the sun: a high one's shadow, and a low one's. Low light catches the grains of a road, not its flat,
#                                              so there a true shadow is paler and less blue than on a smooth plane (measured on goegap_road's own shadows)
SOLE = -0.012                                # soles press into real ground: standing exactly on it they seem to float


class World(places.World):
    """One photographed place. Everything it needs is in its place.json and its three pictures."""

    def box_turn(self, spot):
        """Each spot looks its own way from the tripod: its camera box is [right, away, up], seen the way it looks."""
        return math.radians(spot["az"])

    def height(self, x, y):
        return SOLE - self.info["photo"].get("sink", 0)        # shoes sink into grass or sand a little

    def load(self, S):
        if self.coll:
            return
        t = time.time()
        if not (self.data / "photo.exr").exists():
            raise SystemExit(f"the place {self.id!r} is not on this machine: python ready_places.py fetch photorealism/{self.id}")
        self.photo = self.info["photo"]
        self.view = View(self.data, self.photo)
        self.curve = (np.load(HERE / "film_curve.npz")["curve"] / 65535).astype(np.float32)
        self.coll = bpy.data.collections.new("ready_" + self.id)
        S.collection.children.link(self.coll)
        self.skies = [self._sky()]
        self._ground(S)
        self._sun()
        self.coll.hide_viewport = self.coll.hide_render = True
        for change in self.changes:
            change()
        print(f"PLACE {self.id} loaded in {time.time() - t:.0f}s", flush=True)

    def _sky(self):
        """The light from all around, as a Blender world. The photo's middle column is bearing 0 (+Y)."""
        w = bpy.data.worlds.new("photo_" + self.id)
        w.use_nodes = True
        nt = w.node_tree
        nt.nodes.clear()
        at, turn = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeMapping")
        turn.inputs["Rotation"].default_value = (0, 0, -math.pi / 2)
        im, bg, out = nt.nodes.new("ShaderNodeTexEnvironment"), nt.nodes.new("ShaderNodeBackground"), nt.nodes.new("ShaderNodeOutputWorld")
        im.image = bpy.data.images.load(str(self.data / "light.exr"))
        im.image.colorspace_settings.name = "Linear Rec.709"
        for a, b in ((at.outputs["Generated"], turn.inputs["Vector"]), (turn.outputs[0], im.inputs[0]), (im.outputs[0], bg.inputs[0]),
                     (bg.outputs[0], out.inputs[0])):
            nt.links.new(a, b)
        w.cycles.sampling_method, w.cycles.sample_map_resolution = "MANUAL", 1024
        return w

    def _ground(self, S):
        """Plain ground in the real one's colour. Its own share of every pixel is kept (AOV "ground")."""
        n = 96
        ring = [(BARE * math.sin(2 * math.pi * k / n), BARE * math.cos(2 * math.pi * k / n), 0.0) for k in range(n)]
        me = bpy.data.meshes.new("photo_ground")
        me.from_pydata(ring, [], [tuple(range(n))[::-1]])
        m = bpy.data.materials.new("photo_ground")
        m.use_nodes = True
        nt = m.node_tree
        nt.nodes.clear()
        bsdf, out, own = nt.nodes.new("ShaderNodeBsdfDiffuse"), nt.nodes.new("ShaderNodeOutputMaterial"), nt.nodes.new("ShaderNodeOutputAOV")
        bsdf.inputs["Color"].default_value = (*self.photo["ground"], 1)
        own.aov_name = "ground"
        own.inputs["Value"].default_value = 1.0
        nt.links.new(bsdf.outputs[0], out.inputs[0])
        me.materials.append(m)
        o = bpy.data.objects.new("photo_ground", me)
        o.pass_index = 3
        self.coll.objects.link(o)
        aovs = S.view_layers[0].aovs
        if "ground" not in aovs:
            a = aovs.add()
            a.name, a.type = "ground", "VALUE"

    def _sun(self):
        s = self.photo.get("sun")
        if not s:
            return
        ld = bpy.data.lights.new("photo_sun", "SUN")
        ld.energy, ld.color, ld.angle = s["strength"], s["colour"], math.radians(s.get("angle", .53))
        ld.specular_factor = .45                 # or its glare would hide the coin's face
        o = bpy.data.objects.new("photo_sun", ld)
        az, el = math.radians(s["az"]), math.radians(s["el"])
        o.rotation_euler = Vector((math.sin(az) * math.cos(el), math.cos(az) * math.cos(el), math.sin(el))).to_track_quat("Z", "Y").to_euler()
        self.coll.objects.link(o)

    def _depth(self):
        """How dark shadows are against those on the plain ground (a power)."""
        s = self.photo.get("sun")
        if not s:
            return SOFT
        whole = self.photo["lit"][0] * math.pi / max(self.photo["ground"][0], 1e-4)              # all light on the ground, in red: the sky has little of it
        share = s["strength"] * s["colour"][0] * math.sin(math.radians(s["el"])) / max(whole, 1e-6)
        low, strong = min(max((25 - s["el"]) / 19, 0), 1), min(max((share - .3) / .4, 0), 1)
        return DEEP - (DEEP - PALE) * low * strong

    def _touch(self, cam, z, front, wide=.022, dark=.42):
        """The thin dark line where a sole meets the ground: finer than the light samples of a frame can tell."""
        H, W = z.shape
        y, x = np.mgrid[0:H, 0:W].astype(np.float32)
        M = cam.M
        up = M[2, 3] + z * (M[2, 0] * (x + .5 - W / 2) + M[2, 1] * (H / 2 - y - .5 + cam.sh)) / cam.f - z * M[2, 2]
        low = front & (up < .035)
        if not low.any():
            return np.ones((H, W, 1), np.float32)
        away = cv2.distanceTransform((~low).astype(np.uint8), cv2.DIST_L2, 5) * np.minimum(z, 100) / cam.f
        return (1 - dark * np.exp(-(away / wide) ** 2))[..., None].astype(np.float32)

    def _lies(self, cam, H, W):
        """1 where a pixel shows the plain ground around the characters, fading out before that ends: its rim is no shadow."""
        M = cam.M
        y, x = np.mgrid[0:H, 0:W].astype(np.float32)
        a, b = (x + .5 - W / 2) / cam.f, (H / 2 - y - .5 + cam.sh) / cam.f
        d = [M[k, 0] * a + M[k, 1] * b - M[k, 2] for k in range(3)]
        t = M[2, 3] / np.maximum(-d[2], 1e-4)
        away = np.hypot(M[0, 3] + t * d[0], M[1, 3] + t * d[1])
        return (np.clip((BARE - .5 - away) / 2, 0, 1) * (d[2] < 0))[..., None].astype(np.float32)

    def finish(self, D, i, f, F, cams, scale):
        spot = D.places[D.shots[i].place]
        L = self.look
        cam, q, s = cams[f], F[f], scale * L.get("scale", .555)
        H, W = q["z"].shape
        d, g, e, a, n, c = dev.share(F, cams, f, scale=scale)
        cover, ground = c[..., :1], c[..., 1:2]
        g = g * np.array(spot.spot.get("gold", (1, 1, 1)), np.float32)
        plain = np.array(self.photo["lit"], np.float32)              # what the bare ground looks like without anybody on it
        near = d + g + e
        # the light first, on the plain ground: only the characters and their shadow are noisy, the photo is not
        near = dev.clean((near + plain * (1 - cover)).astype(np.float32), (a + np.array(self.photo["ground"], np.float32) * (1 - cover)).astype(np.float32),
                         n, keep=L.get("keep", .2) if scale == 1 else .04)
        gone = ground + 1 - cover                                     # ground and what lies beyond it: the photo's share
        only = gone > .97
        bare = cv2.erode(only.astype(np.uint8), np.ones((5, 5) if scale == 1 else (3, 3), np.uint8))[..., None] > 0      # right beside a character its colour bleeds
        blur = lambda x: cv2.GaussianBlur(x.astype(np.float32), (0, 0), 2.2 * scale + .4)
        count = blur(bare)[..., None]
        drawn = np.where(bare, near / plain, np.where(count > .01, blur(np.where(bare, near / plain, 0)) / np.maximum(count, .01), np.where(only, near / plain, 1)))
        shade = np.where(drawn < 1, np.maximum(drawn, 0) ** self._depth(), drawn)
        shade = 1 + (shade - 1) * self._lies(cam, H, W)
        shade = shade * self._touch(cam, q["z"], gone[..., 0] < .5)
        zb, B = self.view.shot(cam, H, W, 2 if scale == 1 else 1)
        im = np.where(only, 0, np.maximum(near - gone * drawn * plain, 0)) + gone * shade * B      # the plain ground goes, its shadow stays on the photo
        front = gone[..., 0] < .5
        z = np.minimum(np.where(front, q["z"], zb), 1e6).astype(np.float32)
        if scale == 1:
            before, after = cams.get(f - 1, cam), cams.get(f + 1, cam)
            vb = _slide(cam.M, cam.f, cam.sh, before.M, before.f, before.sh, after.M, after.f, after.sh, zb)
            if (f - 1 in cams) != (f + 1 in cams):                   # the first or last frame of the shot: only one neighbour
                vb = vb * 2
            im = dev.shutter(im.astype(np.float32), np.where(front[..., None], dev.velocity(q), vb), z)
        im = dev.defocus(im.astype(np.float32), z, cam.focus, cam.blur)
        return dev.print_(im.astype(np.float32), self.curve, s=s, bloom=L.get("bloom", .03), vignette=L.get("vignette", .16),
                          ev=L.get("ev", 0) + spot.ev, wb=L.get("wb", (1, 1, 1)))
