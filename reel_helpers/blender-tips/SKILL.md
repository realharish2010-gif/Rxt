---
name: Blender tips
description: Practical know-how for building and rendering a Reel in headless Blender on CPU-only machines: speed, stability, consistent frames across machines.
scope: all
---

# Blender tips (headless, CPU only)

Read `reel_styles/PIPELINE.md` first: it is the contract. These are the tricks that keep a scene
fast and the same on every machine.

## Speed (target: 35 s a frame or less on 4 CPU cores)
- Test with single frames before anything else, and read the time per frame the stills command
  prints. If a frame is slow, fix the scene, not the sample count first: hidden objects still
  cost (delete them or keyframe `hide_render`), so do huge subdivision levels, many lights and
  glass or volumes.
- Cycles on CPU: adaptive sampling, OpenImageDenoise, 24 to 64 samples, few bounces (about 4 to
  6), caustics off, clamp indirect light. `render.use_persistent_data = True` keeps the scene
  between frames in one run.
- Use Cycles. The render machines have no GPU, and the pipeline is tested with Cycles on CPU;
  Eevee may not run there at all.
- Instance repeated things (coins, windows, trees) with linked duplicates or geometry nodes
  instead of copying meshes.
- Fog, rain, smoke and other volumes are the slowest things to render. Fake depth with depth of
  field, lighting and colour instead.
- If over budget, make the scene cheaper, never the picture worse: remove what no shot sees, then glass,
  volumes and extra lamps, then subdivision. The finished video always renders at the style's own quality
  (`render.lock`: full size, at least 11 samples, the best denoiser), so lowering those only slows it down
  later. A `--fast` switch for your own previews is fine.

## Stable and identical on every machine
- Everything is a function of the frame number: keyframes, drivers or `frame_change_pre`
  handlers that compute from the frame. No simulation caches, no physics, no `random` without a
  fixed seed (seed it once at the top and build in a fixed order).
- Set `scene.cycles.seed` to a constant, and keep `use_animated_seed` off.
- Do not depend on fonts, textures or HDRIs that are not in the repo. Bundle what you need in
  the style's folder, with its licence.
- `bpy.ops.wm.read_factory_settings(use_empty=True)` at the top gives a clean start.

## Looking good
- Never model what the set library already has (`import setlib as L`): it is faster and looks real. Hand-made parts get `L.surface(...)` materials, bevels and real thickness.
- Text that must stay sharp (numbers, captions) is best rendered as its own layer without depth
  of field or motion blur, then laid over the frame (the style may already do this for you).
- Use AgX (`scene.view_settings.view_transform = "AgX"`) for natural highlights; check the
  exact look names in this Blender version (`bpy.types.ColorManagedViewSettings`) instead of
  guessing.
- Film with `film.Director` (the cinematography helper): it eases every move, keeps several places
  in one file and renders only the place on screen. Build each place's detail where its shots look. Keep the main subject in the middle
  60% of the frame: Instagram covers the bottom ~20% and the right edge with buttons.
- Check the API when unsure: this is Blender 5.3 run as a Python module (`bpy`), and some names
  changed from Blender 3 and 4. `python reels_blender.py run <folder> -- --help` style probing
  is fine; reading `dir(bpy.types.X)` in a tiny script is faster than guessing.
