---
name: lowpoly-bollywood
title: Low-poly Bollywood
description: Use for an RXT Reel in a bold low-poly filmi look: flat-shaded faceted sets, saturated colours, spotlight beams, marquee bulbs and dramatic camera whips, with the coin buddy as the hero. Built fresh in Blender per Reel.
engine: blender
---

# Low-poly Bollywood

This is a visual style only. The text, numbers, order and timing come from the script you were given. Never invent or change them.

A Bollywood blockbuster built from **low-poly**, flat-shaded shapes: big saturated colours, coloured spotlight beams, marquee bulbs, sunsets and dramatic camera whips. Everything is faceted and never smooth. The buddy is the filmi hero.

## Build a new place for every Reel
The skill gives you a look and a kit of parts. It is not a fixed scene. For each Reel:
1. Read the story and decide where it happens. Choose the filmi place that best tells this story, for example a dance stage with an arch of bulbs, a sunset hilltop, a wedding mandap, a rain song street, a train door at dusk, a palace staircase, a beach with palms, a village fair or a villain's den. The ready stage (`filmi.sky`, `filmi.stage`) is an example and a starting point, never the default answer.
2. Your prompt lists the places of the latest Reels in this style. Never repeat any of the first 3, and vary the layout and camera moves as well. Put a one-line description of your place in `meta.json` as `"set"`.
3. Build the place in `scene.py` from the kit (`kit`, `filmi` pieces and your own geometry with the same materials). Set `kit.reset(seed=...)` per Reel so the layout changes. You can add new set functions to `scene.py`. Keep them in that file and don't edit the skill's scripts.
4. Copy `scripts/scene_template.py` to `scene.py` as the skeleton. It shows the order: look, set, lights, characters, camera, text, render.

## The look
**World.** Very low poly: big flat facets everywhere, as few faces as a shape can have while still reading (3 to 8 sides on round things), never smooth shading. Every surface is triangles with a slightly different shade each (`filmi.tri_mesh(bm, colour)` with `filmi.grid(...)`, `filmi.vcol_mat`), jagged rocks, hills and clouds are pushed-around icospheres (`filmi.crystal(loc, r, cols)`), the sky can be a wall of big glowing triangles (`stage(shards=True)`). `filmi.flat(col)` for single-colour parts, `filmi.lowpoly(o)` to decimate your own shapes. Call `filmi.facet_buddy(b)` so the buddy is flat shaded too (its shape and face stay the same). A big gradient sunset sky (`filmi.sky()`), a 6-sided sun, ico hills, palms (`filmi.palm`), arches of marquee bulbs, curtains. Colours are bold and saturated (`filmi.BOLD`: magenta, saffron, teal, royal blue, ruby, leaf green, sun yellow, plum). Gold stays for the buddy and coins.

**Light.** Theatrical. Coloured spotlight beams that you can see in the air (`filmi.beam(src, target, col)`, 2 to 3 of them), a warm key on the hero and a magenta or teal rim (`filmi.lights(hero=...)`), glowing bulbs. The air glows with colour; nothing is grey.

**Camera.** Portrait, 28 mm, low hero angle looking up, f/2. Dramatic moves: `filmi.whip(rig, f0, length, angle)` (a fast whip-pan that lands on the hero, returns the frame it ends), push-ins, crane-downs and slow orbits (`kit.move`), a hard `kit.punch` on the big line. One camera, no hard cuts. For a loop ending, key the camera back to its frame-1 pose.

**Energy.** Flashy and filmi. Open with a `filmi.whip` landing on the buddy in the first ~0.3 s, with the beams sweeping and the bulbs chasing; the buddy is visible on frame 1. Slow-motion hero moments, hair-flip energy (`b.pose(cheer=...)`, `shades_on`). Petals or confetti on the big reveal, at most twice. Keep it to one burst at the start, then let the story breathe.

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
- AgX with the "Punchy" look. Motion blur on (it sells the whips).
- If yours goes over 35 s per frame, cut in this order: fewer beams, fewer palms and bulbs (`filmi.stage(palms=2, bulbs=False)`), motion blur off. Change these for the whole video, never per machine.
- Keep a set under about 2,500 objects, use `kit.instance` for repeats, and put detail where the camera looks.
- Everything is keyframed from a fixed seed, so any frame renders the same on any machine. Never use simulations or unseeded randomness.

## Visual self-check (before the full render)
Run `--check a,b,c,d` on frame 1, a mid frame, the biggest-number frame and the last frame. Fix every FAIL. Then look at the images:
- [ ] Frame 1 reads as a thumbnail: the buddy, the place and the hook are all visible.
- [ ] Everything is faceted low-poly with flat shading and bold saturated colour.
- [ ] The beams are visible but don't wash out the buddy or the text.
- [ ] Every string matches the script exactly, including ₹ and the digits.
- [ ] Nothing important is cropped at the frame edges, and the text doesn't sit on top of the buddy's face.
- [ ] No brand, logo, readable sign or real landmark is visible.
