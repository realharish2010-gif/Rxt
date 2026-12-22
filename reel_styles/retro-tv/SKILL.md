---
name: retro-tv
title: Retro 90s TV
look: Realistic
description: Use for an RXT Reel that looks like a real 1990s television studio, filmed through a star filter and recorded on tape: a bright, over-dressed set in a dark hall, lamps on a pipe grid, beams in haze, old televisions, with the coin buddy as the host. Built fresh in Blender per Reel.
engine: blender
---

# Retro 90s TV

This is a visual style only. The text, numbers, order and timing come from the script you were given. Never invent or change them.

A real television show of the nineties, taped in a real studio. A viewer who covers the buddy with a thumb should believe somebody found this tape in a cupboard: a small, glittering, over-dressed set in the middle of a black hall, thirty lamps on a pipe grid above it, each drawing a cross through a star filter, coloured beams in the haze, a wall of old televisions that are really switched on, scuffed studio paint with tape marks and cables, and a pedestal camera in the corner of the picture. The picture itself is soft, rich studio tape, never a glitchy filter.

## Build new places for every Reel
The skill gives you a look and a kit of parts. It is not a fixed scene. For each Reel:
1. Read the story and decide where it happens. Choose the 90s TV format that best tells this story, for example a game show, a quiz with a hot seat, a news studio, a cooking show, a late-night talk show, a teleshopping ad break, a weather report, a music countdown, a cricket studio, the control room or the make-up room. The ready sets `tv.show()` and `tv.news()` are examples and starting points, never the default answer. Every Reel happens in **about 4 genuinely different places, each its own set, room or outside broadcast (the game-show floor, then the news desk, then the control room, then a "live from the street")**: the cinematography helper explains how to pick them from the story and how to film them.
2. Your prompt lists the places of the latest Reels in this style. Never repeat any of the first 3, and vary the layout and camera moves as well. Put one line naming all your places in `meta.json` as `"set"`.
3. Build each place in `scene.py` inside its own `with D.place(...)` block, from `tv`, `photo`, the set library and your own geometry with the same materials. Set `kit.reset(seed=...)` per Reel so the layout changes. You can add new set functions to `scene.py`. Keep them in that file and don't edit the skill's scripts.
4. Copy `scripts/scene_template.py` to `scene.py` as the skeleton. It shows the order: look, places (set, lights, characters), shots, text, render.

## Photo-real: how every place is made (`import tv`, `import photo`)
`tv.py` is the studio, `photo.py` (in the set library) what separates a photograph from a render. Use both for **every** place. (`retro.py` and `real.py` hold the older, stylised kit: don't use them here.)

1. **A lit island in a black hall.** Start each studio place with `tv.hall()`: a painted, buffed, scuffed floor, black drapes on all four sides, the pipe grid, tape marks, cables. It closes the world on every side, so no shot can show an edge. The set is small (4 to 7 m wide) and stands before the back drape; the dark around it stays dark.
2. **Every light is a lamp on the grid.** `tv.rig(at=(x, y))` hangs them round the spot where the host stands: a row of coloured par cans behind the set that shine towards the lens (they draw the beams and the coloured edges), one big warm key over the cameras on one `side`, a weak fill on the other, and a dozen neighbours. Change `back` (colours), `side`, `key`. Add `tv.wash` for a curtain or wall, `tv.head(P, target, col, watts)` for one more lamp in the picture, small `tv.point` lamps next to bulbs. **Never add rim or hero lamps, and never lift the dark hall to see it better.**
3. **Haze.** End each place with `tv.air()`. At 0.010 to 0.015 beams show and blacks stay black; more turns to fog.
4. **Things that shine are switched on.** Televisions: `tv.tv(loc, kind)` and `tv.tv_wall(at, cols, rows)`; `kind` is `"bars"`, `"grid"`, `"snow"`, `tv.LIVE` (the programme) or an image file you drew. They flicker, snow crawls and one keeps losing its hold. Bulbs: `tv.bulbs(points)` runs like a marquee. Neon: `tv.neon(points, col, watts)` and `tv.neon_rings`, never letters. Lit wall panels: `tv.lightbox`. Nothing else may glow.
5. **Build sets the way they were built.** Flat plywood panels under gloss paint (`tv.flats`), real velvet in folds (`tv.curtain((x, y), (x, y), h, tv.velvet(colour))`), oak slats (`tv.slats`), a stepped round stage with brass edges and bulbs (`tv.stage` returns the height of its floor), laminate desks (`tv.desk`), carpet risers. `tv.Part` makes any other prop from boxes, tubes, balls and curved slabs. A set is a little cheap, a little crooked, and polished for the camera.
6. **The crew's side.** At least one wide shot per studio shows that this is television: `tv.studio_camera(loc, rz)` near the lens at the edge of the picture (never in front of the buddy), a monitor on a flight case, `flood_lights`, a `wooden_ladder`, `boombox`, tape marks, cables on the floor, a clipboard left on a chair.
7. **Movement that was there.** A turning `tv.mirror_ball()` whose specks slide over the hall, foil `tv.confetti(level=, start=, end=)` that falls and lies where it fell, running bulbs, flickering tubes. One or two per place. Confetti for the big reveal, or in a set that is a party from the start.
8. **Places that are not a studio** follow `photo.py` alone, with `tv.look()` on top: outside broadcast on a street at night (`L.lane(...)`, `photo.post`, a camera light `photo.lamp` near the lens at the buddy), a day street (`photo.light("noon")`), a make-up room (`photo.room`, a mirror with `tv.bulbs`), a living room with this very show on its television. Outdoors: never show where the ground or a street stops (`photo.horizon`, a closed lane).
9. **A television lens.** 21 to 35 mm for wide shots, up to 75 mm for close-ups, chest height, mostly sharp. `tv.look()` sets the f-stops.
10. **Exposure**, per place in `D.place(exposure=)`: studios +1.9 to +2.4. The `--check` run prints `LIGHT_CHECK` for every still with a suggested change: follow it on the wide and full shots of the host only (a close-up always reads "too bright", an establishing shot of the black hall "too dark"); the hall may stay dark as long as the buddy's face reads.

**Recipes to start from, then change** (set, light, what makes it real): quiz hot seat: two `metal_stool_01` and a tall desk on a small `tv.stage`, blue back pars, a ring of `tv.neon` on the floor's edge, everything else black. Talk show: `Sofa_01` and an armchair on carpet, `tv.slats`, a lit window flat with `nyc.towers` far behind it, a lamp, a plant, mugs. Cooking show: a counter from `tv.Part.arc` with tiles, `electric_stove`, pots, `photo.steam`, onions, a mirror over the pan, warm key. Control room: `tv.tv_wall(cols=5, rows=3)` in front, a sloping desk with rows of small lit buttons (`tv.bulbs(chase=0, r=.006)`), two chairs, no key at all: small monitors light the face from below (`tv.point` of 5 to 9 W, bluish, on the console in front of it), one lamp from behind. Teleshopping: a white curved wall, `tv.lightbox`, a turning plinth with the thing for sale. Weather: a plain painted map-like flat of shapes, `tv.head` lamps close, a pointer. Music countdown: `tv.mirror_ball`, steps, `tv.lightbox` floor strips, boomboxes. Cricket studio: a low desk, a green flat, bats, a `football`, a trophy. Make-up room: a mirror ringed with bulbs, a chair, a rail of costumes. Your own four places can mix formats, but each must look like a different show or room.

**The test for each still:** would you believe it is a frame from an old tape with the buddy covered? If not, it is nearly always one of these: light from nowhere, a hall that is lit all over, clean flat surfaces, a set with nothing on it, or too much haze.

## The look
Call `tv.look()` once, after `render.setup()`. It is a studio camera with a star filter (each lamp draws a fine cross; `star=0.5` softens it, `star=0` takes it off for a daylight place's Reel) and then a good studio tape: colour softer than brightness, fine lines, a little colour noise, the round corners of a tube, and a small PLAY sign (`play=False` hides it). `tv.glitch(frame, 9)` lets the tape slip once, a torn band running up the picture: for the twist or one change of programme, at most twice per Reel and never while a new line of text appears. Keep the look the same for the whole Reel.

**Build from real things.** Furnish every set from the set library (`import setlib as L`, its SKILL.md lists every id): old televisions, cameras, flood lights, sofas, lamps, plants, kitchen things, a car as the prize (`L.prop("covered_car")`), a whole street for the outside broadcast (`L.lane`). Colours are loud 90s TV (`tv.PINK`, `tv.CYAN`, `tv.VIOLET`, `tv.AMBER`, deep red velvet, oak, brass), with gold kept for the buddy, coins and the key word. Give each set two main colours, not all of them.

**Camera.** Filmed with the cinematography helper (`film.Director`; read its SKILL.md): several places and a real shot list, never one camera on one set. Pass `bounds=tv.BOUNDS` for a place in a hall. This style's camera is a 90s studio crew: locked off (no handheld), deep TV focus, chest height. Favour pedestal and crane moves, slow push-ins (`dolly_in`), a crash-in (a `push` or `smash` transition) on a reveal, wide shots that show the lamps and the crew's side, and close-ups of the host. Every change of place is smooth: `blend` (a vision mixer's cross-fade) or `dip`; no whips. For a loop ending, make the last shot match the first.

**Energy.** Opens like a show starting: in the first ~0.5 s the bulbs run, the PLAY sign blinks and the camera crash-zooms onto the buddy host, who drops in as the white bang fades (lands at ~0.6 s). The toolkit's three opening hits land on that (punch-in, one white bang on frame 1, gold coins raining down): slam the hook lines in on them.

**Opening and rhythm (a live studio broadcast).** The crash zoom is this style's `rush` opener (the default, no need to set it): the camera starts back on a wide lens and rushes onto the host in under a second, landing on a full or wide shot. The second look (by ~3 s) is "camera 2": a close-up of the host, or a high wide of the whole studio. Cut like a vision mixer: plain cuts between cameras in one set, a `blend` or `dip` between segments, and a `smash` (a hard switch to a punched-in camera in the same set) for the big reveal or "breaking news". Re-hook mid-Reel by switching segment, or with a top-down crane over the set. The camera stays smooth; the energy comes from the set and the switching, never from shake.

**Characters** (`buddy.Buddy`): the RXT coin buddy. It has a 16-sided gold disc, a painted face, ink stick limbs, white gloves and ink shoes, and it is about 2.5 m tall at scale 1. Options are `metal="silver"` for a rival, `hat="beanie"`, `shades=True` with `shades_on(frame)`, and `coin=True` for a held coin. Moods: happy grin smug determined bored shocked worried sleepy sad wink (`b.mood(name, frame)`). Body language: `b.pose(f0, f1, bob, wave, cheer, walk, point, lean)`, `b.hop`, `b.drop_in`, `b.walk_to`. Body language has weight: a new `pose` eases in from the last one over ~0.3 s, `hop` and `drop_in` crouch, stretch, squash and settle, and walking steps follow the ground covered, so call `b.walk_to(...)` before the matching `b.pose(..., walk=1)`. Always end with `b.finish(FRAMES)`, which bakes the faces and natural blinks. Never change its shape, face or limbs. At most 3 characters on screen.

At scale 0.62 the buddy is about 1.55 m tall, which is right for all these sets (`Buddy(scale=0.62, ...)`). Behind a desk 1.1 m high it stands on a box 0.4 m up, so its whole face shows above the desk.

**Type** (`typography.Overlay`). Big, heavy white Poppins Black with a soft dark drop shadow just below it (no outline, no glow, no plate), centred, on its own layer. One key word per line can be gold (`hi="word"`). Big numbers use role `hero`, and ₹ always uses Indian grouping (`typography.inr`). Show one huge number at a time. The tape goes over the text too, so it belongs to the picture; keep it big so it still reads. The PLAY sign sits at the top left above y = 0.09, so start the text at 0.14.

| Role | Size (share of height) | Default y from top |
|---|---|---|
| `label` | 5% | 0.17 |
| `line` | 8.2% | 0.19 |
| `hero` | 12% | 0.25 |
| `small` | 3.4% | 0.34 |
| `tag_a` / `tag_b` | 3.8% | 0.40, side by side (x = -0.25 / 0.25, maxw 0.4) |

Text stays between y = 0.12 and 0.62. Below that is kept free for captions. Split lines longer than about 12 characters (`line`) into stacked calls about 0.08 apart in y (e.g. 0.14, 0.22, 0.30), so a hook reads as 2 to 3 big, tight lines, and keep at most 4 elements on screen. Show the first hook line from frame 1 and slam the next ones in a few frames apart (`start=5, pop="slam"`, then `start=9`). Give every element an `end` before another takes its slot. Any disclaimer in the script uses `small` and stays on screen for as long as the number it qualifies.

## What this style never decides
This style does not choose what the Reel shows: counters, coin towers, number beats and comparisons come only from the story and genre, never from this skill. If the story does use a coin tower, its height must be in true proportion to the value (cap the tall one at about 36 coins, minimum 1). No real brands, logos, readable signs, real shows, real people or landmarks anywhere.

## Render settings (`render.setup`)
- Cycles CPU, 810x1440, 30 fps, adaptive sampling and the OpenImageDenoise denoiser. The pipeline upscales to 1080x1920. The set renders in linear light (half-float EXR): an energy bloom spreads only real light sources and hot reflections, then the view transform and this style's grade apply; the set is upscaled to 1080x1920 with float Lanczos and the text renders natively at 1080x1920, so it stays razor sharp. At render time every material automatically gets fine roughness and tone variation (no flat plastic) and metals get fine scratches and duller streaks so highlights break up like on real steel, with more light bounces (4 diffuse, 3 glossy, 8 transmission); you don't need to add this yourself, but still build real materials and detail where the camera looks. With the `blender_quality` setting on "premium" the set renders natively at 1080x1920 with twice the samples, path guiding and bevelled edge highlights (about 5x the time). Every box from `kit.cube` and the batch gets a small chamfer automatically (edges catch light like real objects; `real.fabric` pieces get soft rounded edges).
- `tv.look()` sets 14 samples and 8 light bounces and brings its own film tone curve (not AgX). Measured on 4 cores at Reel size: the game show takes about 60 s per frame and the news studio about 55 s, haze and tape included (the first frame of a place takes up to 10 s more).
- Aim for under 70 s per frame. For Reels over 30 s use `tv.look(samples=11)`. If a place is slower, cut in this order: real lamps with a beam (each costs about 1 s), `tv.tv(watts=0)` for the far televisions, `tv.lightbox` panels. Change these for the whole video, never per machine.
- Keep a set under about 2,500 objects, use the batch (`B = L._Boxes()`) or `tv.Part` for repeats, and put detail where the camera looks.
- Everything is keyframed from a fixed seed, so any frame renders the same on any machine. Never use simulations or unseeded randomness.

## Visual self-check (before the full render)
Run `--check a,b,c,d` on frame 1, a mid frame, the biggest-number frame and the last frame. Fix every FAIL. Then look at the images:
- [ ] Frame 1 reads as a thumbnail: the buddy, the place and the hook are all visible.
- [ ] `FILM_CHECK PASS`, and stills from every place: each is a genuinely different, fully detailed location in this style's look, the buddy identical in all of them, and the text readable in every shot.
- [ ] With the buddy covered it passes for a frame of an old studio tape: lamps you can see, beams, a dark hall, worn floor, real cloth, televisions that are on.
- [ ] The studio camera and other things near the lens frame the buddy from the edge and never cover it.
- [ ] The text reads clearly through the tape, and nothing sits on the PLAY sign.
- [ ] Every string matches the script exactly, including ₹ and the digits.
- [ ] Nothing important is cropped at the frame edges, and the text doesn't sit on top of the buddy's face.
- [ ] No brand, logo, readable sign or real landmark is visible.
