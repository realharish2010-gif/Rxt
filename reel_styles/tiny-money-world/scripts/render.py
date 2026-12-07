"""Render settings + two-layer frame renderer (set, then text, composited with numpy)."""
import os, sys, time, argparse
import bpy
import numpy as np

def setup(frames=750, samples=32, res=(810, 1440)):
    S = bpy.context.scene
    S.frame_start, S.frame_end = 1, frames
    r = S.render
    r.engine = "CYCLES"; r.resolution_x, r.resolution_y = res; r.fps = 30
    r.image_settings.file_format = "PNG"; r.image_settings.color_mode = "RGBA"
    r.use_motion_blur = True; r.motion_blur_shutter = 0.35
    r.use_persistent_data = True
    c = S.cycles
    c.device = "CPU"; c.samples = samples; c.use_adaptive_sampling = True; c.adaptive_threshold = 0.03
    c.use_denoising = True; c.denoiser = "OPENIMAGEDENOISE"
    c.max_bounces = 6; c.diffuse_bounces = 3; c.glossy_bounces = 3
    c.caustics_reflective = c.caustics_refractive = False
    c.sample_clamp_indirect = 8.0; c.seed = 0
    S.view_settings.view_transform = "AgX"
    S.view_settings.look = "AgX - Medium High Contrast"
    return S

def _pixels(path):
    img = bpy.data.images.load(path)
    w, h = img.size
    a = np.empty(w * h * 4, np.float32); img.pixels.foreach_get(a)
    bpy.data.images.remove(img)
    return a.reshape(h, w, 4)

def _save(a, path):
    h, w, _ = a.shape
    img = bpy.data.images.new("out", w, h, alpha=True)
    img.pixels.foreach_set(a.ravel()); img.filepath_raw = path; img.file_format = "PNG"; img.save()
    bpy.data.images.remove(img)

def _render(scene, frame, path):
    scene.frame_set(frame); scene.render.filepath = path
    bpy.ops.render.render(write_still=True, scene=scene.name)

def frame(main, overlay, f, outdir):
    """Writes outdir/f_####.png. Returns (seconds, set_pixels, text_pixels)."""
    t = time.time()
    a, b = os.path.join(outdir, f"_set{f}.png"), os.path.join(outdir, f"_txt{f}.png")
    _render(main, f, a); _render(overlay.scene, f, b)
    base, top = _pixels(a), _pixels(b)
    al = top[..., 3:4]
    out = base.copy(); out[..., :3] = top[..., :3] * al + base[..., :3] * (1 - al); out[..., 3] = 1
    _save(out, os.path.join(outdir, f"f_{f:04d}.png"))
    os.remove(a); os.remove(b)
    return time.time() - t, base, top

def cli():
    p = argparse.ArgumentParser()
    p.add_argument("--start", type=int, default=1); p.add_argument("--end", type=int, default=0)
    p.add_argument("--out", default="frames"); p.add_argument("--check", default="")
    p.add_argument("--samples", type=int, default=0)
    return p.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])

def run(main, overlay, args):
    out = os.path.abspath(args.out); os.makedirs(out, exist_ok=True)
    if args.samples:
        main.cycles.samples = args.samples
    if args.check:
        import check
        check.run(main, overlay, [int(x) for x in args.check.split(",")], out)
        return
    for f in range(args.start, (args.end or main.frame_end) + 1):
        sec = frame(main, overlay, f, out)[0]
        print(f"FRAME {f} {sec:.1f}s", flush=True)
