---
name: coin-noir-cartoon
title: Coin Noir
look: Cartoonised
look_of: coin-noir
description: The Cartoonised look of Coin Noir. Use for an RXT Reel in a stylised black-and-white film noir look: rain, hard shadows and venetian-blind light, with gold (the coin buddy, coins, the key word) as the only colour. Built fresh in Blender per Reel.
engine: blender
---

# Coin Noir

This is a visual style only. The text, numbers, order and timing come from the script you were given. Never invent or change them.

A 1940s detective film in a rainy city at night. Everything is black and white **except gold**: the cartoon coin buddy, any coins and the highlighted word stay gold, so money is the only colour on screen. Keep that rule, because it is the look.

## Build new places for every Reel
The skill gives you a look and a kit of parts. It is not a fixed scene. For each Reel:
1. Read the story and decide where it happens. Choose the noir place that best tells this story, for example a rainy alley, a detective's office with blinds, a diner at 3 AM, a train platform in fog, a stairwell, a pawn shop, a hotel corridor, a rooftop water tank or a parked car under a streetlamp. The ready sets `noir.alley()` (a whole wet street) and `noir.office()` (a detective's office with blinds, desk and files) are examples and starting points, never the default answer. Every Reel happens in **about 4 genuinely different noir places, each night-time and wet, each its own location (the alley, then the pawn shop, then the stairwell)**: the cinematography helper explains how to pick them from the story and how to film them.
2. Your prompt lists the places of the latest Reels in this style. Never repeat any of the first 3, and vary the layout and camera moves as well. Put one line naming all your places in `meta.json` as `"set"`.
3. Build each place in `scene.py` inside its own `with D.place(...)` block, from the kit (`kit`, `noir` pieces and your own geometry with the same materials). Set `kit.reset(seed=...)` per Reel so the layout changes. You can add new set functions to `scene.py`. Keep them in that file and don't edit the skill's scripts.
4. Copy `scripts/scene_template.py` to `scene.py` as the skeleton. It shows the order: look, places (set, lights, characters), shots, text, render.

## The look
Call `noir.look()` once, after `render.setup()`. It hooks the grade into render: the set is lit and rendered in colour, then everything turns black and white except saturated gold, with strong contrast, haze, a vignette and film grain.

**Build from real things.** Start every place from the set library (`import setlib as L`, its SKILL.md lists every id): real house fronts and streets (`L.lane`, `L.building`), finished rooms (`L.shell` with `blinds=`), scanned furniture and props (`L.prop`, `L.shelf`), cars (`L.car`) and photographed surfaces with `wet=` (`L.surface`). They arrive already dulled so gold stays the only colour.

**World.** Night, wet, close and **crazy realistic**: dense real detail everywhere the camera looks. Real brick with mortar, grime and wet streaks (`noir.brick(col)`), cobbles or asphalt with mirror puddles and rain ripples (`noir.wet_ground()`), recessed sash windows with sills and blinds (`noir.window`), iron fire escapes with railings and ladders (`noir.fire_escape`), drainpipes (`noir.pipe`), AC units (`noir.ac_unit`), a dumpster (`noir.dumpster`), sagging cables (`noir.wires`), bins, crates and bags, a steaming grate (`noir.steam`, costs a few s per frame), rain (`noir.rain(frames)`). Build every new place to the same density: a diner gets stools, napkin holders, tiles and a coffee machine; an office gets a desk lamp, files, a fan and a coat rack. Add many small parts through the batch (`noir.B.box/cyl(...)` then `noir.B.flush()`): thousands of separate objects take minutes to build. **Dress every place** with the cinematography helper's `dress` (shelves of files, pinned-up walls, floor clutter, cables overhead, the lit city beyond a window, a chair back or railing near the lens; see its SKILL.md "Production design"): in noir the dressing sits in the light pools and silhouettes, so the dark half of the frame reads as depth, not emptiness. Brick, plaster, wood, glass and metal in dull colours (they all turn grey; only the gold survives). The background falls into deep shadow with one bright far glow for depth (`noir.alley` has one). No colour props: anything colourful is wasted, and anything gold-coloured that isn't money will stay gold, so keep gold for money.

**Light.** Hard, low, from one side. Use real lamp spots (`noir.lamp_at`), cold sky light raking down the walls so every brick and sill casts a shadow (`alley(rake=...)`), optional thin haze for visible light shafts (`alley(fog=0.004)` or `noir.haze`, slow: only if the render budget allows), venetian-blind slats of light across walls and the buddy (`noir.blind_light(src, target)`), and a strong rim so the buddy's edge separates from the dark (`noir.lights(hero=...)`). Big shadows are the point: a silhouette on a wall, a hat brim's shadow, a lamp cone in rain. About half the frame can be near black.

**Camera.** Filmed with the cinematography helper (`film.Director`; read its SKILL.md): several places and a real shot list, never one camera on one set. This style's camera is slow and deliberate: 21 to 75 mm, low angles and close framings for tension, deep shadow across the frame, f/1.4 to f/2 with the buddy sharp. Favour slow dolly-ins, low tracking shots through rain, high angles when the buddy is cornered, and one dutch tilt (`roll` 6 to 9) at the turn of the story at most. Every change of place is smooth: `dip` (through black) or a slow `blend`; no whips. `D.punch` only on the one big reveal. For a loop ending, make the last shot match the first.

**Energy.** Moody but with a hook: the toolkit's three opening hits (punch-in, one white bang like lightning on frame 1, gold coins glinting as they rain down, a cool silver lens streak) are its flash; no confetti, no neon flares. Open with a lightning-style flash of the rim light or a lamp clicking on over the first ~0.5 s, with the buddy dropping in as the white bang fades (it lands at ~0.6 s). A slow gold glint across a coin or the buddy's rim is the noir "sparkle".

**Opening and rhythm (slow-burn tension).** The first shot arrives with this style's `rise` opener (the default): the camera rises out of the wet street or a shadow, looking up, and settles on the buddy in about a second, while a lamp clicks on or the rim light flashes once. Frame it with something dark and close (a railing, a hat brim's shadow, a doorway) so the buddy is framed by the dark. The second look (by ~3 s) is a hard close-up or a high angle that makes the buddy small. Noir re-hooks through light, not speed: a silhouette thrown on a wall, a blind's stripes sliding across the face, a lamp swinging, a blend from one shadow into another place's. Land it on a cut the film check counts (a new place, a jump of two sizes, or a change to a low/high angle different from the shot before; medium high to close high does not count). Between places, `dip` through black or `blend`, never a jump; a single `smash` on the reveal, inside a place, is allowed (the noir "sting"). Keep half the frame near black but the face readable: the toolkit's gentle eye light lights only the characters.

**Characters** (`buddy.Buddy`): the RXT coin buddy. It has a 16-sided gold disc, a painted face, ink stick limbs, white gloves and ink shoes, and it is about 2.5 m tall at scale 1. Options are `metal="silver"` for a rival, `hat="beanie"`, `shades=True` with `shades_on(frame)`, and `coin=True` for a held coin. Moods: happy grin smug determined bored shocked worried sleepy sad wink (`b.mood(name, frame)`). Body language: `b.pose(f0, f1, bob, wave, cheer, walk, point, lean)`, `b.hop`, `b.drop_in`, `b.walk_to`. Body language has weight: a new `pose` eases in from the last one over ~0.3 s, `hop` and `drop_in` crouch, stretch, squash and settle, and walking steps follow the ground covered, so call `b.walk_to(...)` before the matching `b.pose(..., walk=1)`. Always end with `b.finish(FRAMES)`, which bakes the faces and natural blinks. Never change its shape, face or limbs. At most 3 characters on screen.

**Type** (`typography.Overlay`). Big, heavy white Poppins Black with a soft dark drop shadow just below it (no outline, no glow, no plate), centred, on its own layer so it is always sharp. One key word per line can be gold (`hi="word"`). Big numbers use role `hero`, and ₹ always uses Indian grouping (`typography.inr`). Show one huge number at a time. In this style the gold word is the only colour on screen, so make it the word that matters most.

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
- Cycles CPU, 810x1440, 30 fps, 16 samples with adaptive sampling and the OpenImageDenoise denoiser. The pipeline upscales to 1080x1920. The set renders in linear light (half-float EXR): an energy bloom spreads only real light sources and hot reflections, then the view transform and this style's grade apply; the set is upscaled to 1080x1920 with float Lanczos and the text renders natively at 1080x1920, so it stays razor sharp. At render time every material automatically gets fine roughness and tone variation (no flat plastic) and metals get fine scratches and duller streaks so highlights break up like on real steel, with more light bounces (4 diffuse, 3 glossy, 8 transmission); you don't need to add this yourself, but still build real materials and detail where the camera looks. With the `blender_quality` setting on "premium" the set renders natively at 1080x1920 with twice the samples, path guiding and bevelled edge highlights (about 5x the time). Every box from `kit.cube` and the batch gets a small chamfer automatically (edges catch light like real objects; batch boxes whose material name starts with "fabric" get soft rounded edges).
- AgX with the "High Contrast" look; the black-and-white grade, haze, vignette and grain run in the compositor pass (`noir.look()`). Motion blur on.
- The checker allows up to 50% near-black pixels in this style (noir shadows); every other check is the same.
- `noir.look()` also sets 12 samples and 2 bounces (the grain hides the rest). The sample frame rendered in about 30 s on 4 cores.
- If yours goes over 35 s per frame, cut in this order: no haze or steam, fewer rain sheets (`noir.rain(sheets=2)`), fewer lamp spots, lower alley `clutter`, motion blur off. Change these for the whole video, never per machine.
- Keep a set under about 2,500 objects, use `kit.instance` for repeats, and put detail where the camera looks.
- Everything is keyframed from a fixed seed, so any frame renders the same on any machine. Never use simulations or unseeded randomness.

## Visual self-check (before the full render)
Run `--check a,b,c,d` on frame 1, a mid frame, the biggest-number frame and the last frame. Fix every FAIL. Then look at the images:
- [ ] Frame 1 reads as a thumbnail: the buddy, the place and the hook are all visible.
- [ ] `FILM_CHECK PASS`, and stills from every place: each is a genuinely different, fully detailed location in this style's look, the buddy identical in all of them, and the text readable in every shot.
- [ ] Everything is black and white except gold, and the buddy clearly reads gold.
- [ ] There is at least one hard light shape (blinds, lamp cone or silhouette) and real rain or wet surfaces.
- [ ] The buddy's face is lit well enough to read its mood.
- [ ] Every string matches the script exactly, including ₹ and the digits.
- [ ] Nothing important is cropped at the frame edges, and the text doesn't sit on top of the buddy's face.
- [ ] No brand, logo, readable sign or real landmark is visible.
