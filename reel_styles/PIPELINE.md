# How a Blender Reel is made (the pipeline contract)

Every Blender style follows this, whatever its look. The style's own `SKILL.md` decides how it
looks; the helper skills decide what the Reel says. This file is only about the files you write
and how the pipeline previews, renders and finishes them.

## What you write (in the Reel's folder; the path is in your prompt)

1. `meta.json`: the story, exactly as it appears on screen, plus the timeline the pipeline needs.

   ```json
   {"topic": "short topic", "format": "the kind of Reel", "idea": "one line: the concept",
    "spine": "the story as beats joined by 'so' and 'but' (see the storytelling helper)",
    "hook": "the exact hook text on screen in the first second",
    "on_screen": ["every other line of text that appears on screen, in order"],
    "cta": "the closing line", "caption": "Instagram caption",
    "timeline": {
      "duration": 20.0,
      "bpm": 120, "music": {"style": "bounce"},
      "cover": 0.6,
      "events": [{"t": 0, "kind": "impact"}, {"t": 1.9, "kind": "riser", "len": 1.1}, {"t": 3, "kind": "reveal"}]
    }}
   ```

   - Optional `"set"`: one line describing the place you built. The prompt of later Reels in the
     same style lists these, so they don't repeat a place.
   - `duration` in seconds (the frame count is `round(duration * 30)`).
   - `music.style`: `bounce` (upbeat four-on-the-floor) or `trap` (half-time 808s).
   - `cover`: the time of the cover frame. Make it a strong frame.
   - Sound `events` (the pipeline makes the sound effects and music and puts them on these
     times): `impact`, `boom`, `reveal` (the music dips just before it), `whoosh` (put one about
     0.1 s before a cut or big move), `pop`, `boing`, `clink`, `cash`, `ding`, `buzz`, `tick`,
     `thunk`, `riser` (builds for `len` seconds), `sad`, `scratch`. Optional `gain` 0 to 1.
     Put one on every visual hit.

2. `scene.py`: a Blender Python script that builds the whole Reel and renders frames.

## The rules `scene.py` must keep

- **It is started for you**, never with `blender` directly:
  `python reels_blender.py run <folder> -- <arguments>`. That runs `scene.py` with Blender's
  Python (`import bpy` works), the Reel's folder as the working directory, and the environment
  variables `STYLE_DIR` (the style's folder) and `STYLE_SKILL` (its `scripts/` folder, or the
  folder itself if it has none). Import the style's helpers from there.
- **Arguments** (after `--`): `--start N --end M --out DIR` renders frames N to M (1-based, both
  included, 30 fps) as `DIR/f_0001.png`, `DIR/f_0002.png`, ... A style may add more arguments
  (for example its own `--check`).
- **Portrait 9:16**, at least 720x1280. The pipeline scales every frame to 1080x1920.
- **Every frame stands alone.** Frame 400 must look the same whether the run started at frame 1
  or at frame 390: the Reel is split across up to 16 machines, each rendering one stretch. So:
  no physics or particle simulations that need earlier frames, no unseeded randomness (seed
  every random generator), everything keyframed or computed from the frame number.
- **Same result on every machine.** Fixed render seed, no time-based or machine-based values,
  and only files from the repo (or ones the script makes itself).
- **Fast enough.** Aim for 35 s a frame or less on a 4-core CPU with no GPU (Cycles CPU or
  Eevee). A 20 s Reel is 600 frames: 16 machines at 35 s a frame take about 25 minutes.
- **All text that appears on screen is in `meta.json`**, word for word, because only `meta.json`
  goes through the money-claims check. The pipeline checks this before rendering: every
  `.text(...)` string and `.counter(...)` number in `scene.py` must be written literally (no
  variables or f-strings) and appear in `meta.json`, or the Reel fails.
- **No credentials.** `scene.py` runs without the job's tokens and keys; it needs none.

## Preview and fix

- `python reels_blender.py stills <folder>` renders 6 frames across the Reel and writes
  `<folder>/stills/sheet.jpg` with each frame's time. Look at it.
- `python reels_blender.py stills <folder> 1 45 300` renders those frames (1-based) only.
  Single frames are in `<folder>/stills/`.
- The command prints how long each frame took and any Python errors.
- Do not render the full video yourself. The pipeline does that on many machines, adds the music
  and the sound effects on your `events`, and makes the 1080x1920 MP4.
