"""engine.py: draws the frames of a Photorealism Reel (scene.py ends with engine.run(D, ov)).

A finished frame is not one render. Blender draws a raw frame with only 4 to 6 light samples a point, and the
darkroom (develop.py) lets every point borrow what its neighbours in time saw of the same spot. So:
  - frames are drawn shot by shot, in order; a shot only ever borrows inside itself;
  - at the ends of the stretch this machine draws, 3 extra raw frames are drawn (and thrown away);
  - on the few frames where two places blend, both shots are finished and mixed;
  - then come the film helper's light effects, the grain and, last, the captions (never blurred, never grained).

  --start N --end M --out DIR   the frames of the Reel, at full quality (this is what the pipeline calls)
  --frames 1,45,300 --out DIR   single frames; quick half-size drafts, unless RXT_FINAL is set
  --check 1,45,300 --out DIR    the same, with PASS/FAIL numbers for light and captions
  --plan                        only the film check: nothing is loaded or drawn
"""
import argparse
import os
import sys
import time

import bpy
import cv2
import numpy as np

import develop as dev
import render

W, H = render.OUT
FINAL = bool(os.environ.get("RXT_FINAL"))
EDGE = 3                                     # raw frames drawn beyond the stretch this machine renders


def setup(frames):
    """The render settings every ready-made place shares. Never lowered for speed: the frames are cheap already."""
    S = render.setup(frames=frames, res=(W, H))
    r, c = S.render, S.cycles
    r.use_motion_blur = False                # the shutter comes later, in the darkroom
    r.resolution_percentage = 100
    c.use_adaptive_sampling = False
    c.use_denoising = False
    c.pixel_filter_type, c.filter_width = "BLACKMAN_HARRIS", 1.4
    vl = S.view_layers[0]
    vl.cycles.denoising_store_passes = True
    for k in ("z", "vector", "emit", "environment", "glossy_direct", "glossy_indirect", "glossy_color", "object_index"):
        setattr(vl, "use_pass_" + k, True)
    bpy.context.preferences.edit.keyframe_new_interpolation_type = "BEZIER"
    render.MAX_SECONDS = 150                 # one frame alone needs its neighbours too; in a row a frame takes about 60 s
    return S


def cli():
    p = argparse.ArgumentParser()
    p.add_argument("--start", type=int, default=1)
    p.add_argument("--end", type=int, default=0)
    p.add_argument("--out", default="frames")
    p.add_argument("--frames", default="")
    p.add_argument("--check", default="")
    p.add_argument("--plan", action="store_true")
    return p.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])


class Raw:
    """Draws raw frames of one shot and keeps the ones that are still needed."""

    def __init__(self, D, i, scale, tmp):
        self.D, self.i, self.scale, self.tmp = D, i, scale, tmp
        self.world = D.places[D.shots[i].place].world3d
        self.layers, self.cams, self.seconds = {}, {}, 0.0
        os.makedirs(tmp, exist_ok=True)

    def camera(self, f):
        cam = self.D.cams[self.i]
        px, mm = H * self.scale, cam.data.sensor_height
        lens, focus = cam.data.lens, max(cam.data.dof.focus_distance, .2)
        blur = lens * lens / (cam.data.dof.aperture_fstop * max(1000 * focus - lens, 1)) / mm * px
        return dev.Cam(np.array(cam.matrix_world, np.float64), lens / mm * px, cam.data.shift_y * px, focus, blur)

    def draw(self, f):
        """One raw frame, in level bands with their own number of samples (a wet road needs more than sky and walls)."""
        D, S = self.D, self.D.S
        t = time.time()
        r, c = S.render, S.cycles
        D._force = self.i
        S.frame_set(f)
        self.cams[f] = cam = self.camera(f)
        r.resolution_x, r.resolution_y = int(W * self.scale), int(H * self.scale)
        h = r.resolution_y
        st = r.image_settings
        if hasattr(st, "media_type"):
            st.media_type = "MULTI_LAYER_IMAGE"
        st.file_format, st.color_depth, st.exr_codec = "OPEN_EXR_MULTILAYER", "16", "NONE"
        files = []
        for n, (y0, y1, spp) in enumerate(self.world.bands(cam, h, draft=self.scale < 1)):
            c.samples, c.seed = spp, f * 11 + 3 + n
            r.use_border, r.use_crop_to_border = (y0, y1) != (0, h), False
            r.border_min_x, r.border_max_x = 0.0, 1.0        # two rows more than needed: rounding must not leave a gap between bands
            r.border_min_y, r.border_max_y = max(0.0, 1 - (y1 + 2) / h), min(1.0, 1 - (y0 - 2) / h)
            p = os.path.join(self.tmp, f"r{self.i}_{f}_{n}.exr")
            r.filepath = p
            bpy.ops.render.render(write_still=True, scene=S.name)
            files.append((p if os.path.exists(p) else p[:-4], y0, y1))
        r.use_border = False
        self.layers[f] = dev.load(files)
        if "own_glare" in self.world.info:
            dev.calm(self.layers[f], self.world.info["own_glare"])
        for p, _, _ in files:
            os.remove(p)
        self.seconds += time.time() - t

    def forget(self, before):
        for f in [f for f in self.layers if f < before]:
            del self.layers[f], self.cams[f]


def _span(D):
    """Per shot, the first and last frame it shows anywhere in the Reel (blends included): it never borrows beyond."""
    lo, hi = {}, {}
    for f in range(1, D.frames + 1):
        for i in {D.owner[f], D.mix.get(f, (D.owner[f],))[0]}:
            lo[i], hi[i] = min(lo.get(i, f), f), max(hi.get(i, f), f)
    return lo, hi


def pictures(D, wanted, scale=1.0, tmp="/tmp"):
    """Yields (shot, frame, finished picture 0..1 rows from the top, seconds) for every picture the wanted frames need."""
    need = {}
    for f in wanted:
        need.setdefault(D.owner[f], set()).add(f)
        if f in D.mix:
            need.setdefault(D.mix[f][0], set()).add(f)
    lo, hi = _span(D)
    alone = scale < 1                        # a draft borrows nothing
    for i in sorted(need, key=lambda i: min(need[i])):
        frames = sorted(need[i])
        raws = frames if alone else sorted({k for f in frames for k in range(max(lo[i], f - EDGE), min(hi[i], f + EDGE) + 1)})
        R = Raw(D, i, scale, tmp)
        reach = 0 if alone else max(dev.R, dev.RG if R.world.look.get("road") is not None else 0)
        t = time.time()
        D._force = i
        R.world.stage(D, i, raws[0], raws[-1])
        print(f"SHOT {i + 1} set in {time.time() - t:.1f}s", flush=True)
        todo = list(raws)
        t = time.time()
        for f in frames:
            while todo and todo[0] <= f + reach:
                R.draw(todo.pop(0))
            R.forget(f - reach)
            t1 = time.time()
            pic = R.world.finish(D, i, f, R.layers, R.cams, scale)
            if os.environ.get("RXT_PROFILE"):
                print(f"PROFILE frame {f}: raw frames {R.seconds:.1f}s, finishing {time.time() - t1:.1f}s", flush=True)
                R.seconds = 0.0
            yield i, f, pic, time.time() - t
            t = time.time()
        D._force = None


class Captions:
    """The text layer, drawn natively at full size; a layer that has not changed since the last frame is reused."""

    def __init__(self, overlay, tmp):
        self.scene, self.tmp, self.last = overlay.scene, tmp, (None, None)
        r = self.scene.render
        r.resolution_x, r.resolution_y, r.resolution_percentage = W, H, 100

    def layer(self, f):
        S = self.scene
        S.frame_set(f)
        S.view_layers[0].update()
        state = tuple((o.name, *(round(v, 4) for row in o.matrix_world for v in row)) for o in S.objects if o.type != "CAMERA" and not o.hide_render)
        if state != self.last[0]:
            p = os.path.join(self.tmp, "text.png")
            render._render(S, f, p)
            self.last = (state, render._pixels(p))
            os.remove(p)
        return self.last[1]


def frames(D, overlay, wanted, out, draft):
    """Writes f_####.png for every wanted frame. Yields (frame, seconds, set before effects, text), rows bottom-up."""
    tmp = os.path.join(out, "_raw")
    os.makedirs(tmp, exist_ok=True)
    text = Captions(overlay, tmp)
    waiting = {}
    left = set(wanted)
    for i, f, pic, sec in pictures(D, wanted, 0.5 if draft else 1.0, tmp):
        if f not in left:
            continue
        if f in D.mix:                       # both places of a blend must be there first
            waiting.setdefault(f, {})[i] = pic.astype(np.float16)
            if len(waiting[f]) < 2:
                continue
            two = waiting.pop(f)
            j, w = D.mix[f]
            pic = two[D.owner[f]].astype(np.float32) * (1 - w) + two[j].astype(np.float32) * w
        t = time.time()
        world = D.places[D.shots[D.owner[f]].place].world3d
        if pic.shape[:2] != (H, W):
            pic = np.clip(cv2.resize(pic, (W, H), interpolation=cv2.INTER_CUBIC), 0, 1)
        base = np.dstack([pic, np.ones((H, W), np.float32)])[::-1]      # the helpers count rows from the bottom
        lit = base
        for fx in render.FX:
            base = fx(base, f)
        a = dev.grain(np.asarray(base[::-1][..., :3], np.float32), f, world.look.get("grain", .008))
        top = text.layer(f)
        done = render.composite(np.dstack([a, np.ones((H, W), np.float32)])[::-1].astype(np.float32), top)[::-1]
        rgb = (np.clip(done[..., :3], 0, 1) * 255 + np.random.default_rng(f).random((H, W, 1), np.float32)).astype(np.uint8)
        p = os.path.join(out, f"f_{f:04d}.png")
        part = os.path.join(tmp, "part.png")
        cv2.imwrite(part, rgb[..., ::-1], [cv2.IMWRITE_PNG_COMPRESSION, 1])
        os.replace(part, p)                  # whoever waits for the frame never sees half a file
        left.discard(f)
        yield f, sec + time.time() - t, lit, top
    if not os.listdir(tmp):
        os.rmdir(tmp)


def run(D, overlay, args=None):
    args = args or cli()
    if args.plan:
        return
    out = os.path.abspath(args.out)
    os.makedirs(out, exist_ok=True)
    if args.check:
        import check
        got = {}

        def frame(main, ov, f, folder):
            if not got:
                got.update({k: (s, a, b) for k, s, a, b in frames(D, ov, sorted({int(x) for x in args.check.split(",")}), folder, not FINAL)})
            return got[f]
        render.frame = frame
        check.run(D.S, overlay, [int(x) for x in args.check.split(",")], out)
        return
    wanted = sorted({int(x) for x in args.frames.split(",")}) if args.frames else list(range(args.start, (args.end or D.frames) + 1))
    draft = bool(args.frames) and not FINAL
    for f, sec, _, _ in frames(D, overlay, wanted, out, draft):
        print(f"FRAME {f} {sec:.1f}s", flush=True)
