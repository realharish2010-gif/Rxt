---
name: iso-city
title: Isometric Mini City
description: Use for an RXT Reel set on a floating isometric mini city, like a city-builder game board: a pastel toy town on a square slab seen from a true isometric camera, with the coin buddy as a giant in it. Built fresh in Blender per Reel.
engine: blender
---

# Isometric Mini City

This is a visual style only. The text, numbers, order and timing come from the script you were given. Never invent or change them.

A tiny pastel city on a floating square slab, seen from a **true isometric** (orthographic) camera like a city-builder game. Houses, towers, shops, parks, roads with little moving cars, and the coin buddy standing in the middle as a friendly giant. Clean, bright and readable from far away.

## Build a new place for every Reel
The skill gives you a look and a kit of parts. It is not a fixed scene. For each Reel:
1. Read the story and decide where it happens. Choose the mini world that best tells this story, for example a suburb, a downtown of towers, a market street, a seaside town, a college campus, a village with fields, an office park, a railway junction or a town split in two halves. The ready board (`iso.board`) is an example and a starting point, never the default answer.
2. Your prompt lists the places of the latest Reels in this style. Never repeat any of the first 3, and vary the layout and camera moves as well. Put a one-line description of your place in `meta.json` as `"set"`.
3. Build the place in `scene.py` from the kit (`kit`, `iso` pieces and your own geometry with the same materials). Set `kit.reset(seed=...)` per Reel so the layout changes. You can add new set functions to `scene.py`. Keep them in that file and don't edit the skill's scripts.
4. Copy `scripts/scene_template.py` to `scene.py` as the skeleton. It shows the order: look, set, lights, characters, camera, text, render.

## The look
**World.** Dense: every block is packed with small parts, like a finished city-builder save. One floating slab (`iso.board(n=4, size, road, plaza, kinds, water_edge, night)`) with a grass rim and a soil cut-away side. Each block is houses, towers, shops, a park or an open plaza (`iso.block`, or force them with `kinds={(i, j): kind}`); leave a plaza where the buddy stands. Add cars driving on the roads (`iso.car(line, half, frames)` for lines from `board()`), trees (`iso.tree`), clouds floating beside the slab (`iso.clouds`) and your own pieces built from boxes (`iso.house`, `iso.tower`, `iso.shop`, `iso.person`, `iso.lamp`). Every block already gets sidewalks, lamps and people; houses have roofs, chimneys, doors and windows; towers have ledges and busy roofs; parks have paths, flower beds, benches and ponds; junctions have zebra crossings. Add extra small parts through the batch (`iso.B.box/cyl/ball(...)`, then `iso.B.flush()`), never thousands of separate objects. Only the -y and +x sides of buildings face the camera, so put windows and doors there. Colours are soft pastels (`iso.PASTEL`) with coral roofs; gold stays for the buddy and coins. Signs stay blank.

**Background.** A vertical gradient (`iso.sky(top, bottom)`), deep at the top so the white text reads above the island, lighter low down. Change its colours per Reel (dawn, day, dusk, night with lit windows), but avoid muddy browns.

**Light.** Golden-hour toy lighting (`iso.lights(sun, elev, azim, hero=...)`): a warm low sun from the front-left so the -y faces glow and the +x faces fall into soft blue shade, long crisp shadows across the streets, a cool sky fill so shade is blue and never black, and a soft key on the buddy. The two visible sides of every building must read as clearly different brightnesses; never light from behind the camera (flat). Night versions dim the sun and let the windows glow.

**Camera.** True isometric: orthographic, 35.26 degrees down, 45 degrees around (`iso.camera(target, scale)`, where `scale` is how many metres fit top to bottom). Never use a perspective camera in this style. The **whole island always fits** in the frame with a little margin (corners, soil sides and tallest towers included): for the 4x4 board that is `scale` about 27 with the target raised to z about 4, so the island sits under the text. Zoom in for a beat only if the story needs it, then zoom back out. Move with eased zooms (`iso.zoom`) and slides (`kit.move` "drift"); `push_in` does nothing on an ortho camera. One camera, no hard cuts. For a loop ending, return to the frame-1 scale and target.

**Characters.** The buddy is a giant here (`Buddy(..., scale=1.0-1.3)`), turned 45 degrees to face the camera (`rz=math.radians(45)`), standing in a plaza where nothing in front hides its face.

**Energy.** Game-like and satisfying. Open with the slab dropping in or the camera zooming out from the buddy to the whole board in the first ~0.5 s, buddy visible on frame 1. Buildings can pop up from the ground with a bounce (scale keys with `kit.back`), cars keep moving, and a block can light up or change when the story turns.

**Characters** (`buddy.Buddy`): the RXT coin buddy. It has a 16-sided gold disc, a painted face, ink stick limbs, white gloves and ink shoes, and it is about 2.5 m tall at scale 1. Options are `metal="silver"` for a rival, `hat="beanie"`, `shades=True` with `shades_on(frame)`, and `coin=True` for a held coin. Moods: happy grin smug determined bored shocked worried sleepy sad wink (`b.mood(name, frame)`). Body language: `b.pose(f0, f1, bob, wave, cheer, walk, point, lean)`, `b.hop`, `b.drop_in`, `b.walk_to`. Always end with `b.finish(FRAMES)`, which bakes the faces and natural blinks. Never change its shape, face or limbs. At most 3 characters on screen.

**Type** (`typography.Overlay`). Big, heavy white Poppins Black with a soft dark drop shadow just below it (no outline, no glow, no plate), centred, on its own layer so it is always sharp. One key word per line can be gold (`hi="word"`). Big numbers use role `hero`, and ₹ always uses Indian grouping (`typography.inr`). Show one huge number at a time.

| Role | Size (share of height) | Default y from top |
|---|---|---|
| `label` | 5% | 0.17 |
| `line` | 8.2% | 0.19 |
| `hero` | 12% | 0.25 |
| `small` | 3.4% | 0.34 |
| `tag_a` / `tag_b` | 3.8% | 0.40, side by side (x = -0.25 / 0.25, maxw 0.4) |

Text stays between y = 0.12 and 0.62. Below that is kept free for captions. Split lines longer than about 12 characters (`line`) into stacked calls about 0.08 apart in y (e.g. 0.14, 0.22, 0.30), so a hook reads as 2 to 3 big, tight lines, and keep at most 4 elements on screen. Show the first hook line from frame 1 and slam the next ones in a few frames apart (`start=5, pop="slam"`, then `start=9`). Give every element an `end` before another takes its slot. Any disclaimer in the script uses `small` and stays on screen for as long as the number it qualifies.

## What this style never decides
This style does not choose what the Reel shows: counters, coin towers, number beats and comparisons come only from the story and genre, never from this skill. If the story does use a coin tower, its height must be in true proportion to the value (cap the tall one at about 36 coins, minimum 1). No real brands, logos, readable signs, real people or landmarks anywhere.

## Render settings (`render.setup`)
- Cycles CPU, 810x1440, 30 fps, 16 samples with adaptive sampling and the OpenImageDenoise denoiser. The pipeline upscales to 1080x1920.
- AgX with the "Medium High Contrast" look and a small saturation lift (`iso.look()`). Motion blur on.
- The sample frame rendered in about 8 s on 4 cores. If yours goes over 35 s per frame, cut in this order: fewer cars, fewer trees per park, a smaller board (`n=2`), motion blur off. Change these for the whole video, never per machine.
- Keep a set under about 2,500 objects, use `kit.instance` for repeats, and put detail where the camera looks.
- Everything is keyframed from a fixed seed, so any frame renders the same on any machine. Never use simulations or unseeded randomness.

## Visual self-check (before the full render)
Run `--check a,b,c,d` on frame 1, a mid frame, the biggest-number frame and the last frame. Fix every FAIL. Then look at the images:
- [ ] Frame 1 reads as a thumbnail: the buddy, the place and the hook are all visible.
- [ ] The camera is truly isometric (parallel lines stay parallel) and the whole island fits the frame.
- [ ] The lit and shaded sides of the buildings are clearly different.
- [ ] No building or tree hides the buddy's face.
- [ ] Every string matches the script exactly, including ₹ and the digits.
- [ ] Nothing important is cropped at the frame edges, and the text doesn't sit on top of the buddy's face.
- [ ] No brand, logo, readable sign or real landmark is visible.
