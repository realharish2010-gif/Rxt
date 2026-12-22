---
name: retro-tv
title: Retro 90s TV
look: Cartoonised
look_of: retro-tv
description: The Cartoonised look of Retro 90s TV. Use for an RXT Reel that looks like a 90s Indian TV broadcast taped on VHS: CRT scanlines and glow, colour fringing, tape grain, game-show and studio sets, with the coin buddy as the host. Built fresh in Blender per Reel.
engine: blender
---

# Retro 90s TV

This is a visual style only. The text, numbers, order and timing come from the script you were given. Never invent or change them.

A 90s TV show seen on an old CRT and recorded on VHS. The set is glittery and over the top (game shows, quiz shows, studio news desks, talk shows, ad breaks), and the picture has scanlines, colour fringing, tape grain, a rolling tracking band, a rounded-screen vignette and a small blinking PLAY sign in the corner.

## Build new places for every Reel
The skill gives you a look and a kit of parts. It is not a fixed scene. For each Reel:
1. Read the story and decide where it happens. Choose the 90s TV format that best tells this story, for example a game show, a quiz with a hot seat, a studio news desk, a cooking show, a late-night talk show, a teleshopping ad break, a weather report, a music countdown or a cricket studio. The ready sets `retro.gameshow()` (curtains, neon rings, a prize car on a turntable, gifts) and `retro.newsdesk()` (a curved desk before a wall of old TVs) are examples and starting points, never the default answer. Every Reel happens in **about 4 genuinely different 90s TV sets or segments, each its own studio set or an outside broadcast (the game-show floor, then the news desk, then a 'live from the street' segment)**: the cinematography helper explains how to pick them from the story and how to film them.
2. Your prompt lists the places of the latest Reels in this style. Never repeat any of the first 3, and vary the layout and camera moves as well. Put one line naming all your places in `meta.json` as `"set"`.
3. Build each place in `scene.py` inside its own `with D.place(...)` block, from the kit (`kit`, `retro` pieces and your own geometry with the same materials). Set `kit.reset(seed=...)` per Reel so the layout changes. You can add new set functions to `scene.py`. Keep them in that file and don't edit the skill's scripts.
4. Copy `scripts/scene_template.py` to `scene.py` as the skeleton. It shows the order: look, places (set, lights, characters), shots, text, render.

## The look
Call `retro.look()` once, after `render.setup()`. It hooks two passes into render: GRADE warms the set and lifts the blacks like analogue video, and FINISH adds scanlines, colour fringing, tape grain, a rolling tracking band, a rounded CRT vignette and the PLAY display (`look(scan, fringe, noise, osd)` tunes them; never turn them all off, because they are the look).

**World.** A TV studio built for the camera: glittery backdrops with neon rings or stars (`retro.star`), podiums with bulbs (`retro.podium`), a prize wheel (`retro.prize_wheel`), a header sign with chaser bulbs, a shiny grid floor. Header signs and screens stay blank or show shapes, never readable writing. Colours are loud 90s TV (`retro.SHOW`: electric blue, hot pink, lime, cyan, violet), with gold kept for the buddy, coins and the key word.

**Build from real things.** Furnish every set from the set library (`import setlib as L`, its SKILL.md lists every id): old televisions, cameras, flood lights, sofas, lamps, plants, kitchen things, a car as the prize (`L.car`), a whole street for the outside broadcast (`L.lane`). `retro.crt`, `retro.gift`, `retro.velvet` and `retro.stage_floor` are the show's own pieces.

**Detail (Noir-level).** The show set sits inside a real, detailed TV studio. Call `retro.studio()` after building the set: two lighting trusses hung with par cans and barn-doored lamps (two are real spot lights making hard pools on the floor), a colour wash on the backdrop, a stage lip with step lights, gaffer-tape marks and scuffs on the floor, cables, tiered audience seats with silhouetted heads on both sides, and a studio camera on a pedestal. Any new format (talk show couch, news desk, cooking show, aerobics show, quiz with buzzers) gets the same density: build extra pieces with `real.B.box/cyl/ball(...)` then `real.B.flush()`, never thousands of separate objects. The cinematography helper's `dress` fills a studio fast: marquee bulbs and bunting over it (`dress.overhead`), tape and prop shelves, a pinned-up newsroom wall, flight cases near the lens; keep the stage floor itself clear. Frame wide enough (about 24 mm) that the truss, podiums and some audience show at the edges.

**Light.** Studio TV lighting (`retro.lights(hero=...)`): bright and flat-ish on the host, coloured rims, glowing bulbs and neon. The CRT passes soften everything, so keep the set a little brighter and more saturated than looks right in the raw render.

**Camera.** Filmed with the cinematography helper (`film.Director`; read its SKILL.md): several places and a real shot list, never one camera on one set. This style's camera is a 90s studio crew: 22 to 75 mm, locked off (no handheld), deep TV focus, chest height. Favour pedestal and crane moves, slow push-ins (`dolly_in`), a crash-in (a `push` or `smash` transition) on a reveal, wide shots that show the trusses and audience, and close-ups of the host. Every change of place is smooth: `blend` (a vision mixer's cross-fade) or `dip`; no whips. For a loop ending, make the last shot match the first.

**Energy.** Opens like a show starting: in the first ~0.5 s the bulbs chase, the PLAY sign blinks and the camera crash-zooms onto the buddy host, who drops in as the white bang fades (lands at ~0.6 s). The toolkit's three opening hits land on that (punch-in, one white bang on frame 1, gold coins raining down, a strong RGB split): slam the hook lines in on them. A tracking glitch can mark a twist. Confetti from the ceiling on the big reveal, at most twice.

**Opening and rhythm (a live studio broadcast).** The crash zoom is this style's `rush` opener (the default, no need to set it): the camera starts back on a wide lens and rushes onto the host in under a second, landing on a full or medium shot, with the bulbs chasing behind. The second look (by ~3 s) is "camera 2": a close-up of the host, or a high wide of the whole studio with the audience. Cut like a vision mixer: plain cuts between cameras in one set, a `blend` or `dip` between segments, and a `smash` (a hard switch to a punched-in camera in the same set) for the big reveal or "breaking news". Re-hook mid-Reel by switching segment (game show to news desk to "live from the street"), a tracking glitch into the next set, or a top-down crane over the set. The camera stays locked off and smooth; the energy comes from the set and the switching, never from shake.

**Characters** (`buddy.Buddy`): the RXT coin buddy. It has a 16-sided gold disc, a painted face, ink stick limbs, white gloves and ink shoes, and it is about 2.5 m tall at scale 1. Options are `metal="silver"` for a rival, `hat="beanie"`, `shades=True` with `shades_on(frame)`, and `coin=True` for a held coin. Moods: happy grin smug determined bored shocked worried sleepy sad wink (`b.mood(name, frame)`). Body language: `b.pose(f0, f1, bob, wave, cheer, walk, point, lean)`, `b.hop`, `b.drop_in`, `b.walk_to`. Body language has weight: a new `pose` eases in from the last one over ~0.3 s, `hop` and `drop_in` crouch, stretch, squash and settle, and walking steps follow the ground covered, so call `b.walk_to(...)` before the matching `b.pose(..., walk=1)`. Always end with `b.finish(FRAMES)`, which bakes the faces and natural blinks. Never change its shape, face or limbs. At most 3 characters on screen.

**Type** (`typography.Overlay`). Big, heavy white Poppins Black with a soft dark drop shadow just below it (no outline, no glow, no plate), centred, on its own layer so it is always sharp. One key word per line can be gold (`hi="word"`). Big numbers use role `hero`, and ₹ always uses Indian grouping (`typography.inr`). Show one huge number at a time. The CRT passes go on top of the text too, so the text gets the same scanlines and fringing; keep it big so it still reads.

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
- Cycles CPU, 810x1440, 30 fps, 16 samples with adaptive sampling and the OpenImageDenoise denoiser. The pipeline upscales to 1080x1920. The set renders in linear light (half-float EXR): an energy bloom spreads only real light sources and hot reflections, then the view transform and this style's grade apply; the set is upscaled to 1080x1920 with float Lanczos and the text renders natively at 1080x1920, so it stays razor sharp. At render time every material automatically gets fine roughness and tone variation (no flat plastic) and metals get fine scratches and duller streaks so highlights break up like on real steel, with more light bounces (4 diffuse, 3 glossy, 8 transmission); you don't need to add this yourself, but still build real materials and detail where the camera looks. With the `blender_quality` setting on "premium" the set renders natively at 1080x1920 with twice the samples, path guiding and bevelled edge highlights (about 5x the time). Every box from `kit.cube` and the batch gets a small chamfer automatically (edges catch light like real objects; `real.fabric` pieces get soft rounded edges). Real materials are in `real`: `real.wood(col)` (grain), `real.fabric(col)` (weave, sheen), `real.concrete(col, wet)` (stains, cracks, damp patches). Moving air makes a place feel real: `real.curtain(x0, x1, y, top, bottom, col, air=0.03)` hangs a pleated cloth curtain that sways from the hem, `real.plant(loc, air=0.02)` stirs its leaves, and `real.breeze(obj, strength, weight=fn)` adds the same slow, deterministic sway to any mesh (a hanging cloth, a banner, bunting, a dupatta on a line). Keep it subtle indoors (0.02 to 0.05) and only where air plausibly moves (a fan, a window, a lane).
- AgX with the "Punchy" look; the CRT and VHS passes run after the text is added (`retro.look()`). Motion blur on.
- The sample frame with `retro.studio()` rendered in about 19 s on 4 cores. If yours goes over 35 s per frame, cut in this order: `retro.studio(audience=False)`, fewer podiums and bulbs (`retro.gameshow(podiums=2, bulbs=False)`), no prize wheel, motion blur off. Change these for the whole video, never per machine.
- Keep a set under about 2,500 objects, use `kit.instance` for repeats, and put detail where the camera looks.
- Everything is keyframed from a fixed seed, so any frame renders the same on any machine. Never use simulations or unseeded randomness.

## Visual self-check (before the full render)
Run `--check a,b,c,d` on frame 1, a mid frame, the biggest-number frame and the last frame. Fix every FAIL. Then look at the images:
- [ ] Frame 1 reads as a thumbnail: the buddy, the place and the hook are all visible.
- [ ] `FILM_CHECK PASS`, and stills from every place: each is a genuinely different, fully detailed location in this style's look, the buddy identical in all of them, and the text readable in every shot.
- [ ] It reads instantly as an old TV picture: scanlines, fringing, grain and the PLAY sign are all visible.
- [ ] The text still reads clearly through the CRT effect.
- [ ] Every string matches the script exactly, including ₹ and the digits.
- [ ] Nothing important is cropped at the frame edges, and the text doesn't sit on top of the buddy's face.
- [ ] No brand, logo, readable sign or real landmark is visible.
