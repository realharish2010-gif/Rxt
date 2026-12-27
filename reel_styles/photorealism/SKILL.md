---
name: photorealism
title: Photorealism
description: Use for an RXT Reel that should pass for real footage. It is filmed in ready-made places: two that were built once in extreme detail (Times Square on a rainy evening, a mountain trail above a huge forested valley) and a growing list made from real 360-degree photos (streets, squares, halls, countryside; one new place a night), with the coin buddy in real gold, enamel and cotton. The only style with ready-made places; places are chosen, never built.
engine: blender
stills: together
machines: 18
part_minutes: 115
render_minutes: 150
---

# Photorealism

This is a visual style only. The text, numbers, order and timing come from the script you were given. Never invent or change them.

Footage somebody shot in a real place, with the coin buddy really standing there: struck satin gold (never mirror-shiny), hard enamel eyes, cotton gloves, rubber arms, leather shoes. Everything around it is as real as the medium allows, because it was not made for this Reel: two places were built once, over days, from survey data and scanned plants, stone and people, all others are real photos of real spots, taken all round. **You choose spots in them, put the characters in, and direct the camera. You never build a place, a sky, a ground or a light here.** This overrides what other helpers say about building sets.

## Start
Copy `example/scene.py` (a complete small Reel) to your `scene.py` and change it. Everything you need is in it. Do not import `render`, `photo`, `real` or `dress` in a scene of this style, and never change render settings.

```python
S = engine.setup(FRAMES)
D = places.Director(S, FRAMES)                                  # film.Director that knows the ready-made places
with D.place("crossing", "times_square/crossing") as at:        # your name for the shot list, then place/spot
    b1 = at.buddy()                                             # on the spot's mark, facing the lens
    b1.pose(1, FRAMES, bob=1); b1.mood("shocked", 1); b1.finish(FRAMES)
D.shot(0.0, 2.6, "crossing", b1, size="medium", angle="eye", move="dolly_in")
...
D.finish()
ov = Overlay(S); ov.text(...)
engine.run(D, ov)
```

## The places
A spot is a mark on the ground, the direction it is filmed in and the room around it. Every spot counts as one place in the shot list; a Reel uses about 4 spots, from two to four different places that fit the story. A jump from one world to a very different one (a street to a mountain, a grand hall to a desert road) is the strongest cut this style has: save it for the story's turn. There are two kinds of places:

**Built places**, for the big moments: people walk, screens play, clouds drift, and the camera has more room. `example/spots.jpg` shows every spot.

| Spot | What it shows | Free radius |
|---|---|---|
| `times_square/crossing` | in the middle of the road, the whole canyon of screens behind | 3 m |
| `times_square/west` | the same road looking left, at the tall screens on the west side | 2.5 m |
| `times_square/shops` | looking right, at the bright shop fronts and shoe screens | 2.5 m |
| `times_square/corner` | the corner of West 45th Street, close to the waiting crowd | 1.5 m |
| `times_square/island` | the traffic island under the Broadway street signs | 1.2 m |
| `times_square/above` | high over the avenue: a wide view down on the crossing | 3 m |
| `mountains/trail` | on the stony trail at the edge, the whole valley behind | 2.2 m |
| `mountains/meadow` | where the trail meets boulders and grass, looking along the valley | 1.4 m |
| `mountains/firs` | beside the fir trees, the big rock wall behind | 2 m |
| `mountains/trail_morning`, `mountains/meadow_morning`, `mountains/firs_morning` | the same three in low, warm morning sun | the same |

**Places made from photos**: read `places/MENU.md`, the list with all of them (newest first), and look at `places/<place>/spots.jpg` before you choose. Take the place the story is about; between two that fit, take the one no earlier Reel used. What is different there:
- The photo is one moment: nothing in it moves. Give the shot life with the buddy and the camera, and keep shots there under about 4 seconds.
- The camera may move a step or two around the tripod's spot, no further (it is held there by itself). `dolly_in`, `truck_left/right` and a small `arc` look best; no `crane_up`, no `track`.
- Characters and props stand on the open ground around the mark and cast their shadow there. Nothing of the photo can cover them: never put them behind a table, a tree or a car, on steps or on furniture.
- A Reel can be filmed in them alone. A frame there is drawn in a quarter of the time Times Square needs.

For all of them:
- Write a spot out in full in `scene.py` (`"times_square/crossing"`, never put together from parts): the render machines read it there and fetch only the places a Reel uses.
- Three spots of one place that look the same way are one place to the viewer. Mix them: `crossing` and `shops` look different, `crossing` and `west` less so.
- The light, the weather and the people belong to the place. `D.place(..., ev=0.2)` opens the lens a little (at most 0.3 either way); nothing else about the light is yours to set.
- What moves by itself: in Times Square the screens play, people walk and steam rises; in the mountains the clouds drift. You don't animate any of it.
- The adverts and shop names in Times Square are invented. Never add a real brand, logo or person.

## Characters and things
- `at.buddy(right=0, away=0, turn=0, **options)`: metres to the right of the mark and further away, as the lens sees it; `turn` in degrees away from the lens. Options and moods as in every style: `metal="silver"` for a rival, `hat="beanie"`, `shades=True`, `coin=True`; `b.mood(name, frame)`, `b.pose(...)`, `b.hop`, `b.drop_in(frame)`, `b.shades_on(frame)`. The buddy is 1.55 m tall, like a person. Give it the same arguments in every place, so it is one character.
- Walking: `at.walk(b, f0, f1, right, away)` keeps its feet on the ground and turns the buddy to where it walks, with `b.pose(f0, f1, walk=1)` for the legs. Each spot has a free radius (the table); beyond it there are people, kerbs or plants, and the check says so.
- Two characters: 1.5 to 2 m apart, never both on the mark.
- Things the story needs: scanned props from the set library (`import setlib as L; L.prop("wooden_crate_01", at.at(0.9, 0.3))`, then turn them with `rz=at.facing(20)`). `at.at(right, away, up)` is a point on that ground. One or two things a place, true to size. No boxes, coin towers or signs made of plain shapes: they would look like toys here. A thing that has to be hand-made uses the coin's materials (`buddy._rim_mat(False)` is the gold).

## Camera
Filmed with the cinematography helper (`film.Director`; read its SKILL.md for shot sizes, angles, moves and transitions). What is different here:
- **The lens stays where the place was built to be seen from.** Each spot is filmed within a range of directions. `yaw` between -12 and 12 is always fine (leave it out for the helper's own choice); if a shot would look past the edge the camera swings back by itself, and the film check names a shot that still does.
- Looks best: 24 to 36 mm, eye level or a little lower, `medium`, `full` and `wide`. `close` works for a reaction. Skip `top` and `ecu`. `establishing` with `angle="high"` from `times_square/above`.
- Moves like a careful operator: `dolly_in`, `truck_left/right`, slow `arc`, one `crane_up` as a reveal. Never `dolly_zoom`. Hand-held breathing is added.
- Between two places use `into="blend"` (the default); between two spots of Times Square also `"whip"` (in and out of the mountains it becomes a blend by itself). Inside one spot a hard cut to another size.
- Focus is on the character; what is far goes softly out of focus with longer lenses.

**Opening.** The film helper adds the hook every RXT Reel has by itself (white bang on frame 1, a hard shake, gold coins bursting out, the buddy falling in and landing at 0.6 s in a ring of light, a warm flare). Open in the busiest spot the story allows.

**Type** (`typography.Overlay`). Heavy white Poppins Black with a soft drop shadow, on its own layer: always sharp, never blurred or grained. One key word per line in gold (`hi="word"`), ₹ with Indian grouping (`typography.inr`), one huge number at a time.

| Role | Size (share of height) | Default y from top |
|---|---|---|
| `label` | 5% | 0.17 |
| `line` | 8.2% | 0.19 |
| `hero` | 12% | 0.25 |
| `small` | 3.4% | 0.34 |

Text stays between y = 0.12 and 0.62. Split lines longer than about 12 characters into stacked calls about 0.08 apart. At most 4 elements on screen, never over the buddy's face. The screens of Times Square are bright: check that every line reads there.

## How a frame is made, and what it costs
Every raw frame is drawn at 1080x1920 with only a few light samples, and every point then borrows what its neighbours in time saw of the same spot; the shutter, depth of field, air, lens, film curve and grain follow. In a place made from a photo only the characters and their shadow are drawn; the photo itself follows the camera, because the machine knows how far away everything in it is. You don't set any of this. A frame takes about a minute on 4 cores in Times Square, half of that in the mountains and a quarter of it in a place made from a photo; where two places blend, both are drawn. A 25 s Reel takes 40 to 65 minutes on 18 machines.
- `python reels_blender.py run <folder> -- --plan` runs the film check alone in a few seconds; nothing is loaded. Get it to PASS before you draw anything.
- `python reels_blender.py stills <folder> 1 60 200 330` draws quick half-size previews of all frames in one go (loading a place takes about 20 s, a preview 10 to 25 s). Previews have no motion blur and a little more noise than the finished frames.
- `python reels_blender.py run <folder> -- --check 1,150,300 --out test` adds PASS/FAIL numbers for exposure and text.

## Visual self-check
- [ ] `FILM_CHECK PASS`, and a still from every place looked at.
- [ ] Covered by a thumb, nothing in the frame says "computer": no floating feet, no prop that is too big, too clean or too simple.
- [ ] The buddy is the first thing you see, about a third of the frame's height or more in most shots, its face readable.
- [ ] Nothing real walks or grows through the buddy.
- [ ] Every string matches the script exactly, including ₹ and the digits, and reads against what is behind it.
- [ ] No two shots in a row with the same size and direction.
