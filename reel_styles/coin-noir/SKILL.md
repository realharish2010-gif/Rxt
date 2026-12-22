---
name: coin-noir
title: Coin Noir
look: Realistic
description: Use for an RXT Reel that looks like a real black-and-white film noir photograph: night, rain, hard lamp light, venetian blinds, smoke, with gold (the coin buddy, coins, the key word) as the only colour. Built fresh in Blender per Reel.
engine: blender
---

# Coin Noir

This is a visual style only. The text, numbers, order and timing come from the script you were given. Never invent or change them.

A photograph from a night in a rainy city, shot on black-and-white film. A viewer who covers the buddy with a thumb should believe the place exists: wet cobbles, soot on brick, a lamp's cone full of rain, smoke hanging in the stripes of a blind. Everything is black and white **except gold**: the cartoon coin buddy, any coins and the highlighted word stay gold, and so does the light gold throws back (a warm glow on the floor, a gold streak in a puddle), so money is the only colour on screen. Keep that rule, because it is the look.

## Build new places for every Reel
The skill gives you a look and a kit of parts. It is not a fixed scene. For each Reel:
1. Read the story and decide where it happens. Choose the noir place that best tells this story, for example a rainy alley, a detective's office with blinds, a diner at 3 AM, a train platform in fog, a stairwell, a pawn shop, a hotel corridor, a rooftop water tank or a parked car under a streetlamp. The two places in `scripts/scene_template.py` (a street in the rain, a detective's office) are examples of the quality to reach, never the default answer. Every Reel happens in **about 4 genuinely different noir places, each night-time and wet, each its own location (the alley, then the pawn shop, then the stairwell)**: the cinematography helper explains how to pick them from the story and how to film them.
2. Your prompt lists the places of the latest Reels in this style. Never repeat any of the first 3, and vary the layout and camera moves as well. Put one line naming all your places in `meta.json` as `"set"`.
3. Build each place in `scene.py` inside its own `with D.place(...)` block, from `photo`, the set library and your own geometry with the same materials. Set `kit.reset(seed=...)` per Reel so the layout changes. You can add new set functions to `scene.py`. Keep them in that file and don't edit the skill's scripts.
4. Copy `scripts/scene_template.py` to `scene.py` as the skeleton. It shows the order: look, places (set, lights, characters), shots, text, render.

## Photo-real: how every place is made (`import photo`)
`photo.py` (in the set library) holds what separates a photograph from a render. It works for any setting; use it for **every** place. (`noir.py` holds the older, stylised kit: don't use it here.)

1. **The dark is real dark; every light is a lamp you could point at.** `photo.light("night_lamps", sky=, haze=)` is only the faint night sky (`sky` 0.9 to 1.6, `haze` 0.004 indoors, 0.012 in rain). Then place few, hard, real lamps, each with a reason: `photo.post(x, y, h, reach, side, watts)` a street light on its post (60 to 150 W), `photo.lamp(loc, target, watts, angle=, hood="cone"|"box"|None)` over a door, on a desk (3 to 6 W), a torch, a car's headlight, `photo.bulb` a bare bulb (10 to 30 W). Light bounces eight times, so a wet floor lights a wall and the buddy throws gold on the boards. **Never add fill, rim or hero lamps, and never lift the shadows to see a prop better.**
2. **One lamp owns the shot, and it is beside the buddy, not behind the camera.** Put it 45 to 80 degrees to one side, a little above, close (2 to 3 m), so one edge of the buddy falls into shade but the face still reads. A second lamp far down the street or a lit window gives depth. Half the frame can be near black.
3. **Air you can see.** Noir lives in smoke and damp: `photo.air(centre, size, density, motes=0, wisps=)` with 0.03 to 0.04 in a rainy street, 0.08 to 0.12 in a smoky room. Every `lamp` and `post` then draws its own cone in it, cut by whatever stands there. `photo.rain(amount, wind)` adds rain that shows only where a lamp catches it (0.3 a drizzle, 1 rain, 2 a downpour): the lamp must be **behind** or beside the rain, as seen from the camera.
4. **Venetian blinds.** `photo.room(..., windows=((side, y, z, w, h),), bars="slats")` and outside it `photo.lamp(source, target, watts=1500, angle=34, r=0.045, hood=None)` about 5 to 6 m away and 2 m higher than the window. Source, window and buddy must stand in one line: the stripes then fall across the face, the desk and the floor, and hang in the smoke. A small `r` keeps them crisp.
5. **Wet ground, always, outdoors.** `L.lane(..., wet=0.9, lit=0.16, lamps=False)` or `L.surface(..., wet=0.9)`: the lamps stretch into the puddles towards the camera. Indoors use a worn, polished floor (`polish=0.25`).
6. **Age and clutter.** Nothing is one clean tone: `L.surface(..., dirt=)`, `photo.stains(...)` under sills and pipes, `photo.wires` overhead, `photo.litter`, crates, bins, bags, papers, glasses, a coat of dust. Small real things, never lined up, a few close to the lens. Think in **greys**: put a pale thing in front of a dark one and a dark one in front of the light. Colour tells nothing here (it all turns grey), so contrast and texture must.
7. **No edge of the world.** Never show where the ground, a road or a wall stops: close streets with a house across the end (`L.lane` does) or with `nyc.towers(...)` in the haze (`import nyc`), and call `photo.horizon` outside towns. Check high and sideways shots most of all.
8. **A lens, not a film rig.** 21 to 35 mm for most shots, low, nearly everything sharp. `photo.look()` sets the f-stops; don't lower them except for one emotional close-up.
9. **Exposure**, per place in `D.place(exposure=)`: a street with lamps +3.2 to +3.8, a room lit through blinds +4 to +4.6. The `--check` run prints `LIGHT_CHECK` for every still with a suggested change; noir may sit a little darker than it asks, as long as the buddy's face reads.

**Recipes to start from, then change** (lamp, air, what makes it real): station platform in fog: two `post`s down the line, air 0.05, benches, a clock, wet edge. Diner at 3 AM: light only from inside its window, `hood` lamps over the counter, stools, cups, rain outside. Stairwell: one bare bulb far below or above, the banister's shadow climbing the wall. Pawn shop: a caged lamp over a glass counter, shelves of clutter in the dark. Parked car under a streetlamp: `L.car`, one `post`, rain 1.5. Hotel corridor: wall lamps every 4 m, doors, a worn carpet. Rooftop: `nyc.towers(..., z=-38, streets=3000)` below in haze, a water tank (`nyc.tank`), one door lamp.

**The test for each still:** would you believe it is a photo with the buddy covered? If not, it is nearly always one of these: light from nowhere, no visible air round the lamp, a clean or empty surface, a straight row, or everything the same grey.

## The look
Call `photo.look(mono=True, contrast=1.25, grain=0.013, glare=0.045)` once, after `render.setup()`. It is a camera with black-and-white film in it: every lamp, sky and material turns grey in the scene itself while gold keeps its colour, then light scatters in the lens, highlights bloom softly, corners fall off, and film grain sits on top. Gold stays gold only on the buddy's rim and face, coins (`kit.coin`, `kit.tower`) and gold effects; for any other gold object that is money (a gold bar, a ring) set `material["rxt_gold"] = 1`. Never do that for anything that isn't money. Keep the look the same for the whole Reel.

**Build from real things.** The set library (`import setlib as L`, its SKILL.md lists every id) is where the realism comes from: scanned furniture and props (`L.prop`, `L.shelf`), photographed surfaces (`L.surface`), whole streets (`L.lane`), house fronts (`L.building`), cars (`L.car`). Start every place there, then add hand-made pieces for what it lacks, in one batch (`B = L._Boxes(); B.box(...); B.flush("name")`): thousands of separate objects take minutes to build. The cinematography helper's `dress` pieces (shelves of files, pinned-up walls, floor clutter, a chair back near the lens) work here too.

**Camera.** Filmed with the cinematography helper (`film.Director`; read its SKILL.md): several places and a real shot list, never one camera on one set. This style's camera is slow and deliberate: 21 to 45 mm, low over the wet ground looking up, or high when the buddy is cornered, deep focus, slow dolly-ins, low tracking shots, and one dutch tilt (`roll` 6 to 9) at the turn of the story at most. Every change of place is smooth: `dip` (through black) or a slow `blend`; no whips. `D.punch` only on the one big reveal. For a loop ending, make the last shot match the first.

**Energy.** Moody but with a hook: the toolkit's three opening hits (punch-in, one white bang like lightning on frame 1, gold coins glinting as they rain down, a cool silver lens streak) are its flash; no confetti, no neon flares. Open with a real light changing over the first ~0.5 s (a lamp clicking on, headlights sweeping past the blinds: key the lamp's `data.energy`), with the buddy dropping in as the white bang fades (it lands at ~0.6 s). A slow gold glint across a coin or the buddy's rim is the noir "sparkle".

**Opening and rhythm (slow-burn tension).** The first shot arrives with this style's `rise` opener (the default): the camera rises out of the wet street or a shadow, looking up, and settles on the buddy in about a second. Frame it with something dark and close (a railing, a bin, a doorway). The second look (by ~3 s) is a hard close-up or a high angle that makes the buddy small. Noir re-hooks through light, not speed: a silhouette thrown on a wall, a blind's stripes sliding across the face, a lamp swinging, a blend from one shadow into another place's. Land it on a cut the film check counts (a new place, a jump of two sizes, or a change to a low/high angle different from the shot before; medium high to close high does not count). Between places, `dip` through black or `blend`, never a jump; a single `smash` on the reveal, inside a place, is allowed (the noir "sting"). Keep half the frame near black but the face readable: the toolkit's gentle eye light lights only the characters.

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
- Cycles CPU, 810x1440, 30 fps, adaptive sampling and the OpenImageDenoise denoiser. The pipeline upscales to 1080x1920. The set renders in linear light (half-float EXR): an energy bloom spreads only real light sources and hot reflections, then the view transform and this style's grade apply; the set is upscaled to 1080x1920 with float Lanczos and the text renders natively at 1080x1920, so it stays razor sharp. At render time every material automatically gets fine roughness and tone variation (no flat plastic) and metals get fine scratches and duller streaks so highlights break up like on real steel, with more light bounces (4 diffuse, 3 glossy, 8 transmission); you don't need to add this yourself, but still build real materials and detail where the camera looks. With the `blender_quality` setting on "premium" the set renders natively at 1080x1920 with twice the samples, path guiding and bevelled edge highlights (about 5x the time). Every box from `kit.cube` and the batch gets a small chamfer automatically (edges catch light like real objects; batch boxes whose material name starts with "fabric" get soft rounded edges).
- `photo.look()` sets 14 samples and 8 light bounces and brings its own film tone curve (not AgX). Measured on 4 cores at Reel size: the rainy street and the office with blinds each take about 55 s per frame, air and rain included (the first frame of a place takes up to 10 s more).
- The checker allows up to 50% near-black pixels in this style (noir shadows); every other check is the same.
- Aim for under 70 s per frame. For Reels over 30 s use `photo.look(samples=11, ...)`. If a place is slower, cut in this order: glass, extra lamps with a beam (each costs about 1 s), rain amount. Change these for the whole video, never per machine.
- Keep a set under about 4,000 objects, use `kit.instance` and the batch for repeats, and put detail where the camera looks.
- Everything is keyframed from a fixed seed, so any frame renders the same on any machine. Never use simulations or unseeded randomness.

## Visual self-check (before the full render)
Run `--check a,b,c,d` on frame 1, a mid frame, the biggest-number frame and the last frame. Fix every FAIL. Then look at the images:
- [ ] Frame 1 reads as a thumbnail: the buddy, the place and the hook are all visible.
- [ ] `FILM_CHECK PASS`, and stills from every place: each is a genuinely different, fully detailed location in this style's look, the buddy identical in all of them, and the text readable in every shot.
- [ ] With the buddy covered it passes for a photograph: one hard lamp with real shade, visible air, worn wet surfaces, clutter, no edge of the world.
- [ ] Everything is black and white except gold, and the buddy clearly reads gold.
- [ ] There is at least one hard light shape (blinds, lamp cone or silhouette), and rain or a wet or polished floor that mirrors the lamps.
- [ ] The buddy's face is lit well enough to read its mood.
- [ ] Every string matches the script exactly, including ₹ and the digits.
- [ ] Nothing important is cropped at the frame edges, and the text doesn't sit on top of the buddy's face.
- [ ] No brand, logo, readable sign or real landmark is visible.
