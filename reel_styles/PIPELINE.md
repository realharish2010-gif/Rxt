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
    "cta": "the last line: the punchline, not an ask", "caption": "Instagram caption",
    "timeline": {
      "duration": 20.0,
      "bpm": 96, "music": {"track": "tense-detective"},
      "cover": 0.6,
      "events": [{"t": 0, "kind": "impact"}, {"t": 1.9, "kind": "riser", "len": 1.1}, {"t": 3, "kind": "reveal"}],
      "voice": [{"t": 0.2, "say": "Four thousand five hundred rupees vanish every month."},
                {"t": 3.1, "say": "Who took it?"}]
    }}
   ```

   - `"set"`: one line naming the places you built (every Reel has about 4). The prompt of
     later Reels in the same style lists these, so they don't repeat a place.
   - `"film"`: the storyboard, the places and the shot list (see
     `reel_helpers/cinematography/SKILL.md`). Visual planning only: it never changes the words.
   - `duration` in seconds (the frame count is `round(duration * 30)`).
   - `music.track`: the id of one of Harish's tracks from the MUSIC list in the brief: the one
     that fits the Reel's genre and mood best, never one marked "used recently". Set `bpm` to that
     track's bpm so cuts land on its beat. (If the brief lists no music, write
     `{"style": "bounce"}` or `{"style": "trap"}` instead: a generated beat.)
   - `cover`: the time of the cover frame. Make it a strong frame.
   - Sound `events` (the pipeline makes the sound effects and music and puts them on these
     times): `impact`, `boom`, `reveal` (the music dips just before it), `whoosh` (put one about
     0.1 s before a cut or big move), `pop`, `boing`, `clink`, `cash`, `ding`, `buzz`, `tick`,
     `thunk`, `riser` (builds for `len` seconds), `sad`, `scratch`. Optional `gain` 0 to 1.
     Put one on every visual hit.

   - **Voiceover** `voice` (every Reel has one; Harish 2026-12-08): a narrator (Microsoft
     "Andrew", a warm male voice) reads the story. Each item is one spoken line and the time `t`
     it starts. The pipeline speaks it, lays it on the timeline and dips the music gently under it.
     - **Sync with the video.** A line starts when its on-screen text appears (or up to 0.2 s
       before, so the words land as the text pops). The text stays up at least as long as it is
       spoken. Put the sound `events` on the same beats.
     - **It must flow.** Lines follow each other with short natural pauses (0.15 to 0.5 s), never
       overlapping, never long silences. Leave a beat of silence just before a big reveal, then
       say the reveal. Usually one spoken line per on-screen line or pair of lines; the narrator
       may add a few linking words ("so", "but here's the thing") so it sounds like a person
       telling a story, never a robot reading captions. Say nothing new that is not on screen
       about money: amounts, rates and claims must match `on_screen` exactly.
     - **Proper punctuation**, written for the ear: full stops, commas where a person breathes,
       question marks on questions, an ellipsis (...) for a suspense pause, an exclamation mark
       only on the one big reveal. Write amounts the way they are said: "four thousand five
       hundred rupees", "twenty rupees a day", "fifty-four thousand a year" (not "₹4,500",
       "₹20/day" or "54k"); "×" is "times", "=" is "is" or "that's". No emoji, hashtags or symbols.
     - **Check the timing** with `python reels_blender.py voice <folder>`: it speaks every line,
       prints how long each takes and where it ends, and flags any line that runs into the next.
       Then set the on-screen text and the scene's moves to those times, and run it again after
       any change to the words. A Reel's speech is usually 60 to 80% of its duration.
     - **Returning characters** speak their own lines when the genre brief says so: add
       `"who": "kaasu"` or `"who": "velli"` to the line (`voice.CAST` holds their fixed voices).
       Leave `who` out for the narrator.
     - The last line is the punchline ("cta" in meta.json), spoken the way it is written on screen,
       and nothing is said after it (or the ending the genre brief asks for).

2. `scene.py`: a Blender Python script that builds the whole Reel and renders frames. It films the
   Reel with `film.Director` from the cinematography helper (`import film` works in every style):
   each place in its own `with D.place(...)` block, then the shot list, then `D.finish()`.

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
  variables, f-strings, loops or helper functions that pass the words on) and appear in
  `meta.json`, or the Reel fails. `python reels_blender.py text <folder>` runs this check.
- **No credentials.** `scene.py` runs without the job's tokens and keys; it needs none.

## Preview and fix

- `python reels_blender.py stills <folder>` renders 6 frames across the Reel and writes
  `<folder>/stills/sheet.jpg` with each frame's time. Look at it.
- `python reels_blender.py stills <folder> 1 45 300` renders those frames (1-based) only.
  Single frames are in `<folder>/stills/`.
- `python reels_blender.py shots <folder>` prints the shot list and the film check from the last
  run of the scene (`film.json`). Fix every FAIL. Preview a frame from every place and the frames
  around each transition (a change of place is always smooth: both places are mixed for a few frames,
  which take twice as long to render).
- `python reels_blender.py text <folder>` checks the on-screen text. Run it after your last change;
  it must print `TEXT_CHECK PASS`.
- The `stills` command prints how long each frame took and any Python errors.
- Do not render the full video yourself. The pipeline does that on many machines, adds the music,
  the sound effects on your `events` and the voiceover on your `voice` lines, and makes the
  1080x1920 MP4.
