---
name: lowpoly-bollywood
title: Low-poly World
description: Use for an RXT Reel in a true low-poly game-art look: a whole storybook place built from chunky faceted shapes (rocks, cone pines, cabins, lakes, chunky clouds) in soft daylight, with the coin buddy as the hero. Built fresh in Blender per Reel.
engine: blender
---

# Low-poly World

This is a visual style only. The text, numbers, order and timing come from the script you were given. Never invent or change them.

A real **low-poly** world like a cosy indie game level: every rock, tree, roof, hill and cloud is a chunky faceted shape, each flat face a slightly different shade, lit by soft warm daylight. Nothing is smooth. The buddy is the hero standing in it.

## Build new places for every Reel
The skill gives you a look and a kit of parts. It is not a fixed scene. For each Reel:
1. Read the story and decide where it happens. Choose the low-poly place that best tells this story, for example a lakeside village, a mountain pass, a desert canyon with a dhaba, a beach with palms and fishing boats, a hill station with tea gardens, a farm with a tractor, a snowy cabin, a market square, a river crossing or a temple on a hill. The ready lakeside valley (`filmi.valley`) is an example and a starting point, never the default answer. Every Reel happens in **at least 2 genuinely different low-poly places, each its own landscape or spot (the village square, then the lake jetty, then the hilltop)**: the cinematography helper explains how to pick them from the story and how to film them.
2. Your prompt lists the places of the latest Reels in this style. Never repeat any of the first 3, and vary the layout and camera moves as well. Put one line naming all your places in `meta.json` as `"set"`.
3. Build each place in `scene.py` inside its own `with D.place(...)` block, from the kit (`kit`, `filmi` pieces and your own geometry). Set `kit.reset(seed=...)` per Reel so the layout changes. You can add new set functions to `scene.py`. Keep them in that file and don't edit the skill's scripts.
4. Copy `scripts/scene_template.py` to `scene.py` as the skeleton. It shows the order: look, places (set, lights, characters), shots, text, render.

## The look
**Shapes.** Everything goes into one `filmi.Facets()` mesh, then `F.flush()` (fast to build and render): `F.surface(nx, ny, size, origin, height, colour)` for faceted ground (your own height and colour functions: grass, dirt, rock on slopes, sand, snow), `F.ico` for rocks, hills, bushes, clouds and tree crowns (subdivisions 0 or 1, jittered), `F.cone` for pines, trunks, posts and roofs (5 to 8 sides), `F.box` for planks, houses, boats, fences. Ready pieces: `filmi.pine`, `filmi.leaf_tree`, `filmi.rock`, `filmi.cabin`, `filmi.cloud`, `filmi.water` (a calm mirror lake). Round things get at most 8 sides. Never smooth shading, never a subdivision modifier. Call `filmi.facet_buddy(b)` so the buddy is flat shaded too (its shape and face stay the same).

**Colour.** Soft, natural storybook colours (`filmi.LOW`): yellow-green grass, warm brown wood, grey-brown rocks, deep green pines, autumn gold and orange trees, dark or red roofs, white clouds, blue-grey mountains, a teal lake. Each face is shaded slightly differently (the Facets `var`), which is what makes it read as low poly. Gold stays for the buddy and coins. No neon.

**Detail (Noir-level density, still low-poly).** Shapes stay chunky and faceted, but the world is as full as a polished indie game. `filmi.valley(detail=1.0)` scatters grass tufts, flowers, bushes and mushrooms over the near ground (`filmi.scatter`, keeping the stage clear), lays a stepping-stone path (`filmi.path`), a rustic fence (`filmi.fence`), a plank jetty with a rowboat (`filmi.jetty`) and, for dusk, a campfire with a real warm light (`filmi.campfire`, `fire_at=(x, y)`). The cinematography helper's `dress` adds people's traces in the same chunky language: festival bunting and washing lines (`dress.overhead`), crates and baskets by doors (`dress.floor(kind="shop")`, `dress.near(..., "crates")`), distant ridges (`dress.backdrop(y, kind="hills")`); keep nature from `filmi`. Every new place (desert canyon, snowy village, beach, farm, floating islands) gets the same density from these pieces and your own `F.ico/cone/box` shapes, all in one Facets mesh.

**Finish.** Call `filmi.look()` once after `render.setup()`: AgX medium-high contrast, warm sunlit highlights and slightly cool shadows, soft bloom on the brightest faces, a gentle vignette and a faint grain. Prefer a low sun (`filmi.sun(strength=3.6, elev=22, azim=-48, col="FFD6A0")`) for long shadows that show off the facets.

**Light.** Daylight: a clear blue sky gradient (`filmi.day_sky()`), a warm low sun with soft shadows (`filmi.sun(elev, azim)`), a soft key on the buddy. `filmi.look()` sets exposure -0.35 so the bright sky doesn't wash out. Golden hour or dusk with lit cabin windows are fine for a mood change; keep the sky deep enough at the top that the white text reads.

**Camera.** Filmed with the cinematography helper (`film.Director`; read its SKILL.md): several places and a real shot list, never one camera on one set. This style's camera is a game-cinematic camera: wide lenses (18 to 60 mm), mostly sharp (deep focus), no handheld. Favour wide establishing shots of each landscape, `crane_down` arrivals, slow `arc_left`/`arc_right` moves round the buddy, low shots near the ground so the world opens up behind it, and `whip` transitions between places (`filmi.whip` still works for an in-shot whip on a rig, but between places use `into="whip_left"`). `D.punch` on the big line. For a loop ending, make the last shot match the first.

**Energy.** Charming, like a game opening, with the toolkit's three opening hits (punch-in, one white bang on frame 1, chunky low-poly coins raining down, a golden lens streak). Open with a quick rise or push onto the buddy in the first ~0.5 s, the buddy dropping in as the white bang fades (it lands at ~0.6 s). Leaves, petals or chunky confetti on the big reveal, at most twice.

**Opening and rhythm (a polished game cinematic).** The first shot arrives with this style's `drop` opener (the default): the camera swings down from the sky onto the buddy like a game's opening crane and lands in about 1.2 s on a wide or full low shot, so the landscape opens up behind it. Never open on a tiny figure in an establishing shot: the buddy must read from its landing on. The second look (by ~3 s) is a close-up of the buddy's face or of the story's object. Build with slow arcs and low tracking shots across the landscape; re-hook mid-Reel with a `whip` to a new landscape (valley to village to hilltop), a change of time of day (noon to golden hour), or a top-down view of the world like a game map. On the reveal, `smash` or `D.punch` with chunky confetti. Keep focus deep and the frame clean: big shapes, clear silhouettes, light that rakes across the facets.

**Characters** (`buddy.Buddy`): the RXT coin buddy. It has a 16-sided gold disc, a painted face, ink stick limbs, white gloves and ink shoes, and it is about 2.5 m tall at scale 1. Options are `metal="silver"` for a rival, `hat="beanie"`, `shades=True` with `shades_on(frame)`, and `coin=True` for a held coin. Moods: happy grin smug determined bored shocked worried sleepy sad wink (`b.mood(name, frame)`). Body language: `b.pose(f0, f1, bob, wave, cheer, walk, point, lean)`, `b.hop`, `b.drop_in`, `b.walk_to`. Body language has weight: a new `pose` eases in from the last one over ~0.3 s, `hop` and `drop_in` crouch, stretch, squash and settle, and walking steps follow the ground covered, so call `b.walk_to(...)` before the matching `b.pose(..., walk=1)`. Always end with `b.finish(FRAMES)`, which bakes the faces and natural blinks. Never change its shape, face or limbs. At most 3 characters on screen.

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
- Cycles CPU, 810x1440, 30 fps, 16 samples with adaptive sampling and the OpenImageDenoise denoiser. The pipeline upscales to 1080x1920. The set renders in linear light (half-float EXR): an energy bloom spreads only real light sources and hot reflections, then the view transform and this style's grade apply; the set is upscaled to 1080x1920 with float Lanczos and the text renders natively at 1080x1920, so it stays razor sharp. At render time every material automatically gets fine roughness and tone variation (no flat plastic), with more light bounces (4 diffuse, 3 glossy, 8 transmission); you don't need to add this yourself, but still build real materials and detail where the camera looks. With the `blender_quality` setting on "premium" the set renders natively at 1080x1920 with twice the samples, path guiding and bevelled edge highlights (about 5x the time).
- AgX with the "Medium High Contrast" look, exposure about -0.35. Motion blur on.
- If yours goes over 35 s per frame, cut in this order: fewer pines and clouds (`valley(pines=40, clouds=3)`), a smaller ground sheet, motion blur off. The sample frame with full detail rendered in about 15 s on 4 cores; `detail=0.5` halves the ground cover. Change these for the whole video, never per machine.
- Keep a set under about 2,500 objects, use `kit.instance` for repeats, and put detail where the camera looks.
- Everything is keyframed from a fixed seed, so any frame renders the same on any machine. Never use simulations or unseeded randomness.

## Visual self-check (before the full render)
Run `--check a,b,c,d` on frame 1, a mid frame, the biggest-number frame and the last frame. Fix every FAIL. Then look at the images:
- [ ] Frame 1 reads as a thumbnail: the buddy, the place and the hook are all visible.
- [ ] `FILM_CHECK PASS`, and stills from every place: each is a genuinely different, fully detailed location in this style's look, the buddy identical in all of them, and the text readable in every shot.
- [ ] Everything is faceted low-poly with flat shading, and you can see the individual faces.
- [ ] The sky behind the text is deep enough that the white text reads clearly.
- [ ] Every string matches the script exactly, including ₹ and the digits.
- [ ] Nothing important is cropped at the frame edges, and the text doesn't sit on top of the buddy's face.
- [ ] No brand, logo, readable sign or real landmark is visible.

The older filmi-stage pieces (`filmi.stage`, `filmi.beam`, `filmi.lights`, `filmi.sky`) are still there for a night-show scene, but the default look is the daylight world above.
