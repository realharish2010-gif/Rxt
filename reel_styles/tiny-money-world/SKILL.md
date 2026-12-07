---
name: rxt-tiny-money-world
description: Use for an RXT Reel's visual look when it should be a warm miniature-diorama world (macro-style 3D toy sets with the coin buddy mascot), built and rendered in Blender on CPU.
---

# Tiny Money World

A visual style only. Text, numbers, order and timing come from the script you were given. Never invent or change them.

## Build steps
1. Read the script. List every on-screen string with its start and end frame (30 fps).
2. Pick a set (below). Read `recent_sets.txt` in the project repo and avoid the last 3; append your choice after rendering.
3. Copy `scripts/scene_template.py` to `scene.py` outside the skill folder. Run with `STYLE_SKILL=<skill>/scripts`.
4. Edit only the marked blocks. Use the helpers; do not rewrite them.
5. Run the test frames, pass the self-check, then split the full render.

## The look
**World.** A tabletop miniature: a rounded board on a wooden table, toy-sized objects with soft bevels, matte painted surfaces, fine grain. Golden-hour evening, always.

**Palette** (`kit.PAL`). Warm bases (sand, terracotta, wood), cool accents (teal, slate), muted greens. Gold belongs to coins and the buddy: no other large gold or yellow surfaces. Mint and coral are only for telling two compared sides apart.

**Light.** One warm sun from the side, soft front fill on the buddy, warm rim from behind, warm-to-deep-blue sky. Lit window and distant bokeh points give depth. No night, no neon, no hard flash.

**Materials.** Coins: brushed matte gold, 16 sides. Buildings: painted clay or card. Wood: visible grain. Gloss only on eyes and rare metal props.

**Camera.** Portrait, 62 mm, slightly above eye level looking down, shallow depth of field with the buddy sharp. Slow eased moves only. One camera, no hard cuts.

**Atmosphere.** Depth comes from blur and bokeh. No fog volumes, no rain (noise and render cost).

**Type.** Poppins Bold (in `assets/`), cream with a dark offset outline, centred. Extruded-look 3D text rendered on its own layer, so it is never blurred or hidden. ₹ always with Indian grouping (`typography.inr`). One huge number at a time.

## Settings (vary these; the look stays)
| Set | Use for |
|---|---|
| `street` | general, city life, spending, salary |
| `chai_stall` | small daily purchases, food, habits |
| `study_desk` | college, first job, planning, devices |
| `two_plots` | any two-sided comparison |

A new set is welcome when the script calls for somewhere else (bus stop, bedroom, canteen). Add a function to your `scene.py` using `sets.table()` and `kit` primitives, keep x in [-0.9, 2.4], y in [-1, 2] clear, put tall objects at y > 2.5, and keep it under about 300 objects besides coins. Also vary the layout, prop placement, buddy pose and camera move between Reels.

For `two_plots`: buddies `buddy.build((-1.2,-0.6,0), scale=0.55)` and `((1.2,-0.6,0), scale=0.55)`, towers at x = -0.55 and 0.55, y = 1.5, `kit.camera(pos=(0,-12.3,4.7), look=(0,0.6,2.0), focus=(0,0.2,1.0), fstop=0.35)`, `kit.lights(hero=(0,-0.3,1.2))`. Side tags: `text(name, "tag_a", x=-0.25, maxw=0.4)` and `text(name, "tag_b", x=0.25, maxw=0.4)`. Tell the characters apart with the tags or a small prop, never by recolouring the gold.

**Framing limit:** the portrait frame is narrow. Near the buddy only x = -1.9 to 2.2 is visible, so keep anything that matters inside it. With the buddy at its default spot, use pose `out` on the right arm only.

## Building blocks
- **World:** `kit.sky()`. Optional CC0 Poly Haven HDRI via the `HDRI` environment variable (a 1k `.hdr` the workflow downloads); it adds lighting only. Without it the gradient is used.
- **Lights:** `kit.lights(hero=<buddy head position>)`.
- **Buddy:** `buddy.build(loc, left, right, mood)`; poses `idle`, `up`, `out`; moods `happy`, `think`, `wow`. `buddy.animate(...)` adds bob, blink, wave, hops. Never change its shape, face, limbs or gloves.
- **Money:** `kit.stack(x, y, n, grow=(f0,f1))`. Tower heights must be in true proportion to the values they stand for; if the gap is too big to fit, show the taller one at about 36 coins and scale the other honestly (minimum 1).
- **Particles:** `kit.coin_burst(origin, frame)` once or twice per Reel at most; `kit.dust()` always.
- **Camera:** `kit.camera()`, then `kit.move(rig, kind, f0, f1)` with `push_in`, `pull_up`, `drift`, `hold`. Moves must not overlap. For a seamless loop, make the last frames match frame 1 by keying camera and target back to their first values.
- **Text:** `Overlay.text(body, role, start, end, y)` and `Overlay.counter(v0, v1, f0, f1)`.

| Role | Size (share of height) | Default y from top |
|---|---|---|
| `label` | 3.4% | 0.18 |
| `line` | 4.2% | 0.19 |
| `hero` | 8.5% | 0.25 |
| `small` | 2.6% | 0.33 |
| `tag_a` / `tag_b` | 3.2% | 0.40, side by side |

Text stays between y = 0.12 and 0.62; below that is free for captions added later. Long lines shrink to fit, so split anything over about 24 characters into two calls. At most 4 text elements on screen. Give every element an `end` before another takes its slot. Any disclaimer in the script uses `small` and stays for as long as the number it qualifies.

## Render settings (`render.setup`)
- Cycles CPU, 810x1440, 30 fps, 750 frames, 32 samples, adaptive 0.03, OpenImageDenoise.
- Bounces 6 (diffuse 3, glossy 3), no caustics, indirect clamp 8, fixed seed.
- Motion blur on, shutter 0.35. Persistent data on.
- AgX, "Medium High Contrast". Text layer uses Standard so colours stay exact.
- Frames are PNG `f_0001.png`... Upscale to 1080x1920 in ffmpeg: `-vf scale=1080:1920:flags=lanczos`.

**Splitting:** 750 frames over 16 machines is 47 each: `--start (i*47+1) --end min((i+1)*47, 750)`. All machines must use the same scene.py, seed and Blender version. No physics sims or unseeded randomness.

**Over 35 s per frame?** In order: motion blur off, samples 24, resolution 720x1280. Change for the whole video, never per machine.

## Visual self-check (before the full render)
Run `--check a,b,c,d`: frame 1, a mid-build frame, the biggest-number frame, the last frame. The script prints exposure, clipping, text safe area, overlap and time. Fix every FAIL. Then open all four images and confirm:
- [ ] Frame 1 already reads clearly as a thumbnail.
- [ ] Every string matches the script exactly, including ₹ and digits; ₹ glyph renders.
- [ ] Smallest text is readable with the image viewed about 270 px wide.
- [ ] Buddy: 16 sides, two white eyes, black stick limbs, white gloves, nothing detached, feet on the floor.
- [ ] Buddy face is not covered by text, props or coins, and is in focus.
- [ ] No object passes through another or the camera; nothing floats by accident.
- [ ] Tower heights agree with the numbers; the tallest stays below the text.
- [ ] Blur still lets the set be recognised.

Re-test after each fix. If it still fails after 3 rounds, stop and report; do not render.

## Do / Don't
**Do:** toy scale, rounded edges, golden hour, shallow focus, physical money, one focal point, generous empty sky behind text.

**Don't:** photoreal humans or full-size streets; night, rain, neon or glass dashboards; flat 2D graphics or charts; fast whip pans or shake; fog volumes; paid or non-CC0 assets; real logos, brands or currency note artwork; recolour or redesign the buddy; reuse the same set and layout back to back.
