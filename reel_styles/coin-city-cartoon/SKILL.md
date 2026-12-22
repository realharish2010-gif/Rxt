---
name: coin-city-cartoon
title: 3D Coin City
look: Cartoonised
look_of: coin-city
description: The Cartoonised look of 3D Coin City. Use for an RXT Reel in the 3D Coin look rebuilt in Blender: the cartoon coin buddy mascot stands in a bright, stylised neon night city that Claude builds fresh for each Reel's story.
engine: blender
---

# 3D Coin City

This is a visual style only. The text, numbers, order and timing come from the script you were given. Never invent or change them.

A matte **cartoon** coin character on a **realistic**, path-traced night background. The background is realistic and the character is clearly a cartoon. Keep that contrast, because it is the look.

## Build new places for every Reel
The skill gives you a look and a kit of parts. It is not a fixed scene. For each Reel:
1. Read the story and decide where it happens. Choose the place that best tells this story, for example a neon street, a rooftop above the skyline, a night market, a metro platform, an office lobby at 2 AM, a bank-vault-like room glowing with gold, a parking lot under one streetlight, or a highway bridge with light trails. The two ready sets (`city.street`, `city.rooftop`) are examples and starting points. Every Reel happens in **about 4 genuinely different neon night places in the same city, each a different location (a street, then a rooftop above it, then a metro platform)**: the cinematography helper explains how to pick them from the story and how to film them.
2. Your prompt lists the places of the latest Reels in this style. Never repeat any of the first 3, and vary the layout and camera moves as well. Put one line naming all your places in `meta.json` as `"set"`.
3. Build each place in `scene.py` inside its own `with D.place(...)` block, from the kit (`kit`, `city` pieces and your own geometry with the same materials). Set `kit.reset(seed=...)` per Reel so the layout changes. You can add new set functions to `scene.py`. Keep them in that file and don't edit the skill's scripts.
4. Copy `scripts/scene_template.py` to `scene.py` as the skeleton. It shows the order: places (set, lights, characters, props), shots, text, render.

Whatever the place, keep these from the look rules below: night, depth with lit windows or bokeh, a wet or glossy surface that reflects light, coloured rim light on the buddy, and gold kept for money.

## The look
**World.** A dense city at night, or an interior seen at night. Deep navy sky with a warm horizon glow (`kit.night_sky()`). Thousands of lit windows (`city.facade` material), neon strips and blade signs, plain gradient billboards, lamp posts, moving cars with head and tail lights, small faceless stylised people. There must be no real brands, logos, readable signs or landmarks.

**Build from real things.** `city.street` lines both kerbs with real house fronts, open shops, neon and parked cars, with glass towers full of lit rooms behind. For any other place start from the set library (`import setlib as L`, its SKILL.md lists every id): `L.building` and `L.lane` for other streets, `L.shell` for a lobby or office at night, `L.prop`, `L.shelf`, `L.car`, `L.surface(..., wet=)`.

**Detail (Noir-level).** Wherever the camera looks closely, the city must look real, not like boxes. `city.street(near=70)` already dresses the first 70 m of both kerbs through the batch: rolled shutters with ribs, shops with awnings and crates, AC units and drainpipes up the walls, kerb stones, bollards, bins, potted plants, parked scooters, a hydrant, a manhole, sagging overhead wires (`wires=True`), optional steam (`steam=True`) and rain (`rain=True`). Build every new place (rooftop, metro platform, night market, parking garage, office at night) to the same density with `real.B.box/cyl/ball(...)` then `real.B.flush()`, plus the ready pieces in `real` (`window`, `fire_escape`, `pipe`, `ac_unit`, `dumpster`, `wires`, `steam`, `rain`, `wet_ground`, `brick`). Thousands of separate objects take minutes to build; the batch does it in seconds. Off the street, dress every place with the cinematography helper's `dress` (strings of bulbs and washing over a rooftop, crates and stools, shelves and lived-in walls indoors, a layered skyline beyond; see its SKILL.md "Production design"); the film check scores how dressed each shot looks. Put the buddy near the kerb or a shopfront, not in the middle of an empty road, so the detail is in frame.

**Film finish.** Call `real.look(split=0.7, warmth=0.8, halation=0.6, grain=0.014, exposure=0.6, vignette=0.6)` after `render.setup()`: teal shadows, amber highlights, halation bloom round every neon and window, a light vignette and fine film grain. Keep it for the whole Reel.

**Light.** This is ray-traced lighting (Cycles path tracing, the "RTX" look). Use a warm key on the hero, two coloured rims (cool blue and neon pink), a soft fill and a top light (`kit.hero_lights(hero=<buddy body centre>)`). Real lamp spots light the stage. Neon and windows glow but are not sampled as lights (`kit.glow`, `no_light_sampling`), which matters for speed. Never add a sun.

**Materials.** Wet asphalt with mirror puddles (`city.wet_road`). Glass windows reflect the street. Coins and any gold props are polished gold metal with a clear coat (`kit.coin`, `kit.tower`). The buddy is matte and painted. It must never be made shiny metal.

**Palette** (`kit.PAL`). Navy and asphalt base, warm window amber, neon pink, cyan, violet and lime accents. Text is white. Gold is for coins, the buddy and the highlighted word only. Mint and coral are only for telling two sides apart.

**Characters** (`buddy.Buddy`): the RXT coin buddy from the hand-made Reels. It has a 16-sided gold disc, a painted face, ink stick limbs, white gloves and ink shoes, and it is about 2.5 m tall. Options are `metal="silver"` for a rival, `hat="beanie"`, `shades=True` with `shades_on(frame)`, and `coin=True` for a held coin. Moods: happy grin smug determined bored shocked worried sleepy sad wink (`b.mood(name, frame)`). Body language: `b.pose(f0, f1, bob, wave, cheer, walk, point, lean)`, `b.hop`, `b.drop_in`, `b.walk_to`. Body language has weight: a new `pose` eases in from the last one over ~0.3 s, `hop` and `drop_in` crouch, stretch, squash and settle, and walking steps follow the ground covered, so call `b.walk_to(...)` before the matching `b.pose(..., walk=1)`. Always end with `b.finish(FRAMES)`, which bakes the faces and natural blinks. Never change its shape, face, colours or limbs. At most 3 characters on screen.

**Camera.** Filmed with the cinematography helper (`film.Director`; read its SKILL.md): several places and a real shot list, never one camera on one set. This style has the most energetic camera: 18 to 65 mm, low street-level angles looking up so the buildings loom, very shallow depth (the city melts into bokeh), sweeping `crane_down` and `arc_left`/`arc_right` moves, low `track` shots along the kerb, always smooth changes between places: `whip` or `push` for energy (2 in a Reel), `blend` for the rest. Start the first shot with `open="snap"` and call `kit.intro_fx(hero, D.cam_at(0))` after `D.finish()` for the cold open's coin burst, rim flare and ring. `D.punch(t)` on impacts. For a loop ending, make the last shot match the first.

**Energy.** Open every Reel with the cold open: the first shot gets `open="snap"` and, after `D.finish()`, `kit.intro_fx(hero=<buddy body centre>, cam_pos=D.cam_at(0))`: in the first ~0.5 s the camera snaps in and kicks, gold coins burst past the lens, the neon rims flare and a gold ring spreads under the buddy. Let the first shot run at least to the frame it returns before the first cut. Show the first hook line from frame 1, and slam the next hook lines in a few frames apart (`ov.text(..., start=5, pop="slam")`, then `start=9`). Keep it to this one burst plus the toolkit's one white bang on the first hit (no other white flashes), and calm down after the hook. Use a shockwave ring on landings (`kit.shockwave`), confetti on the big reveal (`kit.confetti`, at most twice) and a soft gold sunburst behind a reveal (`kit.rays`). The first frame must already read as a thumbnail, so have the place and the first hook line on frame 1; the buddy drops in as the white bang fades (lands at ~0.6 s).

**Opening and rhythm (the loudest style, still clear).** Keep the cold open above as this style's signature, and make it hit harder through the camera and the toolkit's pink and cyan lens hits (automatic on the landing and the smash), not more particle effects: open low (`angle="low"` or `"worm"`) with a strong foreground (a puddle reflection, a scooter, a neon sign edge) so the city looms over the buddy as the snap lands, then cut to the second look by ~2.5 s at a contrasting size (a close-up of the reaction, or a high wide that shows the whole street). Build with alternating low tracks and sweeping arcs; re-hook mid-Reel with a `whip` up to a new place (rooftop, metro, market) or a jump to a top-down shot of the story's object. Land the reveal with `into="smash"` (from another shot of the same place) on an `impact` (plus confetti or the sunburst when the story earns it), the camera still while the number reads. Never more than the one coin burst and the one white bang.

**Type** (`typography.Overlay`). Big, heavy white Poppins Black with a soft dark drop shadow just below it (no outline, no glow, no plate), centred, on its own layer so it is always sharp. One key word per line can be gold (`hi="word"`). Big numbers use role `hero`, and ₹ always uses Indian grouping (`typography.inr`). Show one huge number at a time.

| Role | Size (share of height) | Default y from top |
|---|---|---|
| `label` | 5% | 0.17 |
| `line` | 8.2% | 0.19 |
| `hero` | 12% | 0.25 |
| `small` | 3.4% | 0.34 |
| `tag_a` / `tag_b` | 3.8% | 0.40, side by side (x = -0.25 / 0.25, maxw 0.4) |

Text stays between y = 0.12 and 0.62. Below that is kept free for captions. Split lines longer than about 12 characters (`line`) into stacked calls about 0.08 apart in y (e.g. 0.13, 0.21, 0.29), so a hook reads as 2 to 3 big, tight lines, and keep at most 4 elements on screen. Give every element an `end` before another takes its slot. Any disclaimer in the script uses `small` and stays on screen for as long as the number it qualifies.

## Scale and layout
In the ready sets the buddy stands near the origin, at about x = -0.9, with props at about x = 1.3; in your own places put it where the shots need it (the toolkit frames on it wherever it is). This style does not choose what the Reel shows: counters, coin towers and number beats come only from the story and genre, never from this skill. If the story does use a coin tower, its height must be in true proportion to the value (cap the tall one at about 36 coins, minimum 1). Keep a set under about 2,500 objects, use `kit.instance` for repeats, and put detail where the camera looks.

## Render settings (`render.setup`)
- Cycles CPU, 810x1440, 30 fps, 16 samples with adaptive sampling (0.03) and the OpenImageDenoise denoiser. The pipeline upscales to 1080x1920. The set renders in linear light (half-float EXR): an energy bloom spreads only real light sources and hot reflections, then the view transform and this style's grade apply; the set is upscaled to 1080x1920 with float Lanczos and the text renders natively at 1080x1920, so it stays razor sharp. At render time every material automatically gets fine roughness and tone variation (no flat plastic) and metals get fine scratches and duller streaks so highlights break up like on real steel, with more light bounces (4 diffuse, 3 glossy, 8 transmission); you don't need to add this yourself, but still build real materials and detail where the camera looks. With the `blender_quality` setting on "premium" the set renders natively at 1080x1920 with twice the samples, path guiding and bevelled edge highlights (about 5x the time). Every box from `kit.cube` and the batch gets a small chamfer automatically (edges catch light like real objects; `real.fabric` pieces get soft rounded edges). Real materials are in `real`: `real.wood(col)` (grain), `real.fabric(col)` (weave, sheen), `real.concrete(col, wet)` (stains, cracks, damp patches). Moving air makes a place feel real: `real.curtain(x0, x1, y, top, bottom, col, air=0.03)` hangs a pleated cloth curtain that sways from the hem, `real.plant(loc, air=0.02)` stirs its leaves, and `real.breeze(obj, strength, weight=fn)` adds the same slow, deterministic sway to any mesh (a hanging cloth, a banner, bunting, a dupatta on a line). Keep it subtle indoors (0.02 to 0.05) and only where air plausibly moves (a fan, a window, a lane). In this style distant buildings also fade softly into the colour of the place's sky beyond about 25 m (aerial perspective, from `kit.night_sky`), which gives the city depth; it is automatic.
- Bounces 6 (diffuse 3, glossy 3), no caustics, indirect clamp 8, fixed seed. Motion blur on, with shutter 0.35.
- AgX with the "Medium High Contrast" look. The text layer uses Standard.
- The template street with kerbside detail and the film finish renders in about 27 s per frame on 4 cores. If yours goes over 35 s, cut in this order: no rain or steam, fewer real lamp spots (`street_lights(real=2)`), lower `density`, fewer cars, motion blur off. Change these for the whole video, never per machine.
- Everything is keyframed from a fixed seed, so any frame renders the same on any machine. Never use simulations or unseeded randomness.

## Visual self-check (before the full render)
Run `--check a,b,c,d` on frame 1, a mid frame, the biggest-number frame and the last frame. Fix every FAIL. Then look at the images:
- [ ] Frame 1 reads as a thumbnail: the buddy, the place and the hook are all visible.
- [ ] `FILM_CHECK PASS`, and stills from every place: each is a genuinely different, fully detailed location in this style's look, the buddy identical in all of them, and the text readable in every shot.
- [ ] The city looks real and dense, and the buddy looks like a cartoon.
- [ ] Every string matches the script exactly, including ₹ and the digits.
- [ ] Nothing important is cropped at the frame edges, and the text doesn't sit on top of the buddy's face.
- [ ] No brand, logo, readable sign or real landmark is visible.
