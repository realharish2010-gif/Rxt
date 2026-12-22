---
name: cinematic-real-cartoon
title: Cinematic Real
look: Cartoonised
look_of: cinematic-real
description: The Cartoonised look of Cinematic Real. Use for an RXT Reel that looks like a frame from a real movie, in full colour: crazy-real detailed places (homes, offices, streets, shops, trains, day or night), film lighting, teal-and-amber grade, grain, with the cartoon coin buddy. Fits almost any story. Built fresh in Blender per Reel.
engine: blender
---

# Cinematic Real

This is a visual style only. The text, numbers, order and timing come from the script you were given. Never invent or change them.

A still from a well-shot Indian film or web series, in full colour. The place looks completely real (worn plaster, glossy tiles, steel tumblers, wires, stains, clutter) and is lit like a movie set, and the cartoon coin buddy stands in it as the only cartoon thing. It is Coin Noir's realism and lighting without the black and white, so it fits any story: a family at home, an office, a street market, a train, a bank queue, a rooftop, a hostel room, a wedding hall, a shop, by day or by night.

## Build new places for every Reel
The skill gives you a look and a kit of parts. It is not a fixed scene. For each Reel:
1. Read the story and decide where it happens. Choose the real place that best tells this story and the time of day that fits its mood. The ready sets `real.room()` (an apartment living room with a sun shaft or at dusk) and `real.alley()` (a whole old-town lane: `day=True` for sun and leaves, or a wet evening) are examples and starting points, never the default answer. Every Reel happens in **about 4 genuinely different real places, each with its own time of day and light that fit the story (a dim flat at night, then the bright market outside, then the bank queue next morning)**: the cinematography helper explains how to pick them from the story and how to film them.
2. Your prompt lists the places of the latest Reels in this style. Never repeat any of the first 3, and vary the layout, time of day and camera as well. Put one line naming all your places in `meta.json` as `"set"`.
3. Build each place in `scene.py` inside its own `with D.place(...)` block, from the kit (`kit`, `real` pieces and your own geometry with the same materials). Set `kit.reset(seed=...)` per Reel so the layout changes. You can add new set functions to `scene.py`. Keep them in that file and don't edit the skill's scripts.
4. Copy `scripts/scene_template.py` to `scene.py` as the skeleton. It shows the order: look, places (set, lights, characters), shots, text, render.

## The look
Call `real.look()` once, after `render.setup()`. It hooks the film grade into render: AgX with medium-high contrast, teal shadows and amber highlights (`split`, `warmth`), a soft S-curve, warm halation round bright lights (`halation`), a vignette and fine film grain (`grain`). `exposure` sets the mood: about -0.3 to -0.6 for evening and night, 0 for day. Keep the grade the same for the whole Reel.

**Build from real things.** The set library (`import setlib as L`, its SKILL.md lists every id) is where this style's realism comes from: scanned furniture and props (`L.prop`, `L.shelf`), photographed surfaces (`L.surface`), whole streets (`L.lane`), house fronts (`L.building`), finished rooms (`L.shell`), cars (`L.car`), leafy trees (`L.tree`) and real skies (`L.sky`). Start every place there, then add hand-made pieces for what it lacks.

**World.** Real, lived-in and **crazy detailed** wherever the camera looks. Every surface has wear: plaster with damp stains and a skirting line (`real.plaster(col)`), glossy or matte floor tiles with grout (`real.tiles()`), wood with real grain and varnish (`real.wood(col)`), woven cloth with sheen (`real.fabric(col)`), weathered concrete with stains, cracks and optional damp patches (`real.concrete(col, wet)`), real brick (`real.brick`), wet asphalt or cobbles with puddles (`real.wet_ground`). Every box from `kit.cube` and the batch gets a small chamfer automatically so its edges catch light like a real object; anything made with `real.fabric` gets soft, rounded, stuffed edges (cushions, bags, mattresses). Ready pieces: `sofa`, `chai_table` (steel tumblers, newspaper, phone), `dining_edge` (thali, katoris, jug, pickle jar: a perfect blurred foreground), `tv_unit`, `almirah`, `plant`, `rug`, `floor_lamp` (a real warm light), `chair`, `ceiling_fan(loc, frames)` (turning), and outdoors `window`, `fire_escape`, `pipe`, `ac_unit`, `dumpster`, `wires`, `steam`, `lamp_at`, `blind_light`, `rain(frames)`. Moving air makes a place feel real: `real.curtain(x0, x1, y, top, bottom, col, air=0.03)` hangs a pleated cloth curtain that sways from the hem, `real.plant(loc, air=0.02)` stirs its leaves, and `real.breeze(obj, strength, weight=fn)` adds the same slow, deterministic sway to any mesh (a hanging cloth, a banner, bunting, a dupatta on a line). Keep it subtle indoors (0.02 to 0.05) and only where air plausibly moves (a fan, a window, a lane). Build every new place to the same density: an office gets files, a water dispenser, cable trays and a tired plant; a kirana shop gets shelves of plain packets, steel jars and a scale; a train gets seats, handles and luggage. Add many small parts through the batch (`real.B.box/cyl/ball(...)` then `real.B.flush()`): thousands of separate objects take minutes to build. **Dress every place** with the cinematography helper's `dress` (shelves, lived-in walls, floor clutter, strings of bulbs or washing, the city beyond the window, a soft foreground piece; see its SKILL.md "Production design") and then add the place's own specific hero props; the film check scores how dressed each shot looks. Use believable, slightly muted colours; gold stays special (the buddy, coins and the key word), so don't paint props gold or yellow.

**Light.** Light like a cinematographer, not a showroom: motivated sources only (a window, a lamp, a tube light, a streetlight, the sun), with pools of light and real falloff into shadow. Warm practicals against a cool window or sky is the default palette; daytime gets one hard sun shaft through a window or between buildings. `real.lights(hero=...)` gives the buddy a soft key, a cool rim to separate it from the background and a little fill. Keep at least a third of the frame in soft shadow so it never looks flat; `kit.night_sky(..., light=...)` or a day sky sets the ambient level, so keep it low indoors.

**Camera.** Filmed with the cinematography helper (`film.Director`; read its SKILL.md): several places and a real shot list, never one camera on one set. This style's camera is a naturalistic film camera: 20 to 65 mm, at the height of a person sitting or standing, shallow depth (f/1.8 to f/2.8) with the buddy sharp and the place soft, gentle handheld breathing (the toolkit adds it). Favour eye-level and over-the-shoulder coverage, slow dolly-ins and arcs, a foreground reveal on entering a place, and rack focus between a prop and a face. Something real close to the lens in most shots (a table edge, a doorframe, a plant, a railing). `D.punch` only on the one big reveal. For a loop ending, make the last shot match the first (same place, size and angle).

**Energy.** Cinematic but with a hook: the toolkit's three opening hits (punch-in, a white bang on frame 1, gold coins raining through, a warm lens streak and amber light leak) are this style's flash; no confetti, no neon flares. Open with the light changing over the first ~0.5 s (a lamp clicking on, a curtain moving so sun falls in, headlights sweeping past) with the buddy dropping in as the white bang fades (it lands at ~0.6 s). A glint across the buddy's rim or a coin is the "sparkle".

**Opening and rhythm (premium film).** The first shot arrives with this style's `reveal` opener (the default): the camera glides past something real and close to the lens (a doorframe, a steel tumbler, a curtain edge, a railing) while focus pulls from it onto the buddy's face, landing in about a second. Place that foreground object on the camera's side so the glide passes it, and keep the face clear from the bang on. Combine it with the light change for a strong, quiet open. The second look (by ~3 s) is usually an insert of the story's object (the phone, the bill, the wallet) from top-down or over the shoulder, or a close-up of the reaction. Every change of place is smooth: prefer `blend` (matched on the same object, movement or screen position in the next place) or `defocus` (a memory, time passing); keep `whip` for one energetic moment and use one `smash` at most, on the reveal, inside a place. Re-hook mid-Reel with a change of light or place (night flat to bright market), not with effects. The eye light is on at full strength here: faces always read, the place keeps its own shadows.

**Characters** (`buddy.Buddy`): the RXT coin buddy. It has a 16-sided gold disc, a painted face, ink stick limbs, white gloves and ink shoes, and it is about 2.5 m tall at scale 1. Options are `metal="silver"` for a rival, `hat="beanie"`, `shades=True` with `shades_on(frame)`, and `coin=True` for a held coin. Moods: happy grin smug determined bored shocked worried sleepy sad wink (`b.mood(name, frame)`). Body language: `b.pose(f0, f1, bob, wave, cheer, walk, point, lean)`, `b.hop`, `b.drop_in`, `b.walk_to`. Body language has weight: a new `pose` eases in from the last one over ~0.3 s, `hop` and `drop_in` crouch, stretch, squash and settle, and walking steps follow the ground covered, so call `b.walk_to(...)` before the matching `b.pose(..., walk=1)`. Always end with `b.finish(FRAMES)`, which bakes the faces and natural blinks. Never change its shape, face or limbs. At most 3 characters on screen.

**Type** (`typography.Overlay`). Big, heavy white Poppins Black with a soft dark drop shadow just below it (no outline, no glow, no plate), centred, on its own layer so it is always sharp. One key word per line can be gold (`hi="word"`). Big numbers use role `hero`, and ₹ always uses Indian grouping (`typography.inr`). Show one huge number at a time. Make the gold word the one that matters most.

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
- Cycles CPU, 810x1440, 30 fps, adaptive sampling and the OpenImageDenoise denoiser. The pipeline upscales to 1080x1920. The set renders in linear light (half-float EXR): an energy bloom spreads only real light sources and hot reflections, then the view transform and this style's grade apply; the set is upscaled to 1080x1920 with float Lanczos and the text renders natively at 1080x1920, so it stays razor sharp. At render time every material automatically gets fine roughness and tone variation (no flat plastic) and metals get fine scratches and duller streaks so highlights break up like on real steel, with more light bounces (4 diffuse, 3 glossy, 8 transmission); you don't need to add this yourself, but still build real materials and detail where the camera looks. With the `blender_quality` setting on "premium" the set renders natively at 1080x1920 with twice the samples, path guiding and bevelled edge highlights (about 5x the time). Motion blur on.
- `real.look()` sets 12 samples and fewer bounces (the grain hides the rest). The sample living room rendered in about 27 s per frame on 4 cores.
- If yours goes over 35 s per frame, cut in this order: no haze or steam, fewer rain sheets, fewer lights, less clutter out of shot, motion blur off. Change these for the whole video, never per machine.
- Keep a set under about 2,500 objects, use `kit.instance` and the batch for repeats, and put detail where the camera looks.
- Everything is keyframed from a fixed seed, so any frame renders the same on any machine. Never use simulations or unseeded randomness.

## Visual self-check (before the full render)
Run `--check a,b,c,d` on frame 1, a mid frame, the biggest-number frame and the last frame. Fix every FAIL. Then look at the images:
- [ ] Frame 1 reads as a thumbnail: the buddy, the place and the hook are all visible.
- [ ] `FILM_CHECK PASS`, and stills from every place: each is a genuinely different, fully detailed location in this style's look, the buddy identical in all of them, and the text readable in every shot.
- [ ] It could pass for a still from a real film: real materials, wear, clutter and motivated light with shadow.
- [ ] There is depth: something soft in the foreground, the buddy sharp, the background soft.
- [ ] The buddy is off-centre and its face is lit well enough to read its mood.
- [ ] Every string matches the script exactly, including ₹ and the digits.
- [ ] Nothing important is cropped at the frame edges, and the text doesn't sit on top of the buddy's face.
- [ ] No brand, logo, readable sign, real person or real landmark is visible.
