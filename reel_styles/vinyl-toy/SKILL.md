---
name: vinyl-toy
title: Vinyl Toy Desk
description: Use for an RXT Reel where the coin buddy is a glossy collectible vinyl figure photographed on a real desk or shelf, like a toy product shot with soft studio light and macro depth of field. Built fresh in Blender per Reel.
engine: blender
---

# Vinyl Toy Desk

This is a visual style only. The text, numbers, order and timing come from the script you were given. Never invent or change them.

The coin buddy as a **collectible vinyl toy**, shot like a product photo: soft-box light, a seamless or blurred backdrop and macro depth of field, with everyday objects towering over it. The buddy is glossy vinyl, not metal, and the world is giant compared to it.

## Build a new place for every Reel
The skill gives you a look and a kit of parts. It is not a fixed scene. For each Reel:
1. Read the story and decide where it happens. Choose the tabletop that best tells this story, for example a study desk with pencils and a mug, a kitchen counter, a shelf of other toys, a bedside table at night, a shop counter with a cash tray, a tiffin on a lunch table or a window sill in the rain. Everyday objects are huge next to the figure. The ready desk (`toy.studio`, `toy.desk`, `toy.base` and the props) is an example and a starting point, never the default answer.
2. Your prompt lists the places of the latest Reels in this style. Never repeat any of the first 3, and vary the layout and camera moves as well. Put a one-line description of your place in `meta.json` as `"set"`.
3. Build the place in `scene.py` from the kit (`kit`, `toy` pieces and your own geometry with the same materials). Set `kit.reset(seed=...)` per Reel so the layout changes. You can add new set functions to `scene.py`. Keep them in that file and don't edit the skill's scripts.
4. Copy `scripts/scene_template.py` to `scene.py` as the skeleton. It shows the order: look, set, lights, characters, camera, text, render.

## The look
**Scale.** Units are "toy metres": the buddy is about 2.5 tall, so a pencil is about 10 long, a mug about 4.6 tall. Keep real objects at that true scale; the giant world is the joke.

**World.** Dense, real tabletop detail, like a real photo of a toy on someone's desk. Behind it a real room melted by depth of field (`toy.studio(seamless=False)` + `toy.room(wall, shelf, window, fairy)`: a shelf of books, a window, warm fairy lights that turn into round bokeh), or a plain seamless backdrop (`toy.studio(backdrop=...)`) for a clean product shot. Real wood grain (`toy.wood(col)`), a real surface (`toy.desk(wood, mat_col)`), and the figure on its display base (`toy.base`). Props: the figure's window box (`toy.package`), `toy.pencil`, `toy.ruler`, `toy.eraser`, `toy.tape_roll`, `toy.paperclips`, `toy.plant`, `toy.books`, `toy.mug`, `toy.blocks`, `toy.sticky`, `toy.toy_car`; fill the foreground, mid-ground and background so the frame never looks empty, plus your own everyday objects in plain materials (`toy.vinyl(col)` for plastic, `kit.mat` for others). Sticky notes and paper stay blank: no readable writing. Colours are soft pastels (`toy.PASTEL`) on a calm backdrop, with gold kept for the buddy and any coins.

**Material.** Call `toy.figure(b)` on every buddy: it turns the body into glossy painted vinyl with a clear coat. Silver rivals get the same treatment.

**Light.** Studio product lighting (`toy.lights(hero=...)`): a big soft key, a top light, a coloured rim and a weak fill. Soft shadows on the surface, gentle highlights on the vinyl. No hard sun, no neon.

**Camera.** Macro product shot: 60 mm, a little above the figure and far enough back to show the props around it, f/1.4 so only the figure is sharp and the props melt. Slow orbits, push-ins and slides like a turntable shot (`kit.move`). A gentle `kit.punch` on a reveal. One camera, no hard cuts. For a loop ending, key the camera back to its frame-1 pose.

**Energy.** Playful and tactile. Open with the figure dropping onto its base (`b.drop_in`) or a fast rack-focus from a prop to the figure in the first ~0.5 s, buddy visible on frame 1. Props can topple, roll or slide in like stop-motion. Confetti only as small paper bits, at most once.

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
- AgX with the "Base Contrast" look. Motion blur on.
- If yours goes over 35 s per frame, cut in this order: fewer props, lower `toy.blocks(n)`, motion blur off. Change these for the whole video, never per machine.
- Keep a set under about 2,500 objects, use `kit.instance` for repeats, and put detail where the camera looks.
- Everything is keyframed from a fixed seed, so any frame renders the same on any machine. Never use simulations or unseeded randomness.

## Visual self-check (before the full render)
Run `--check a,b,c,d` on frame 1, a mid frame, the biggest-number frame and the last frame. Fix every FAIL. Then look at the images:
- [ ] Frame 1 reads as a thumbnail: the buddy, the place and the hook are all visible.
- [ ] The buddy looks like a glossy vinyl toy and the props look like real objects at true scale.
- [ ] The background is soft and calm enough that the white text reads clearly.
- [ ] Every string matches the script exactly, including ₹ and the digits.
- [ ] Nothing important is cropped at the frame edges, and the text doesn't sit on top of the buddy's face.
- [ ] No brand, logo, readable sign or real landmark is visible.
