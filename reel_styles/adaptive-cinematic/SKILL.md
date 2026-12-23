---
name: adaptive-cinematic
title: Adaptive Cinematic
description: Use for a Reel whose look must follow its trend or idea. It has no fixed look: block-game world, drawn anime, flat doodle, animated film, photo-real, documentary, story game, surreal, pixel or something new, chosen per Reel and always made at full production quality. Made for the Viral Trend genre. Built fresh in Blender per Reel.
engine: blender
---

# Adaptive Cinematic

This is a visual style only. The words, numbers, order and timing come from the brief. Never invent or change them.

**Cinematic quality is the floor, not a look.** Every Reel gets the same care in light, composition, detail, characters, camera and motion. What that care is spent on changes completely: a block-game town, a photograph, a white page with a doodle on it. Harish: "Quality should be optimised within the chosen aesthetic, not achieved by forcing every video into photorealism." You are the art director: the decision is yours, and no earlier Reel limits it.

## 1. Decide the look first
Before any scene code, read the trend's visual identity in the brief and answer these in `critique.md`:
1. **What is it made of?** A phone video, a block-building game, drawn 2D, 3D animation, a story game, photos, a still picture. Which part of that do fans recognise it by? That part is not negotiable.
2. **Who is in it, and where?** What the people and places look like in *that* world, and how much detail that world has when somebody does it superbly.
3. **How does it move?** Smooth, or 12 drawings a second. Locked off, handheld, or a game camera behind the hero. Cuts on a beat, or none.
4. **How do its words look?** Font, colour, outline, box, place. Text is half of many trends.
5. **What does the best version ever made of it look like?** Aim there. Not at the average one, and not at a film.

Then:
- **The trend has a recognisable look:** use it, all of it. An "In this town" trend that lives in block-game worlds is a block-game town with block people, a game's daylight and a game's camera. Photo-real streets would kill it, however pretty.
- **The trend works in any look** (its identity is the words or the structure): choose the visual language that makes *our* fill funniest or strongest. Contrast often wins: a tiny complaint filmed like an epic, a disaster drawn like a children's book.
- **No trend** (one of our own stories): choose from the story's mood in the same way, and let the genre brief lead.

Write the choice in `meta.json` as `"look": "<the visual language, and why, in one line>"`. One look per Reel, unless the trend itself switches looks (a "how it started / how it's going" may jump from doodle to photograph: that takes `picture`, `card`s and different places inside one look, see section 6).

**Not a block-game, anime or photo style by habit.** If two Reels in a row come out the same, it must be because the two trends look the same.

## 2. The look engine: `import adapt`
```python
CAM = adapt.look("anime", lights="FFD0A8", fps=12)         # once, straight after render.setup(), before building anything
D = film.Director(S, FRAMES, trend=True, **CAM)            # trend=True for a recreated trend
...places, people, shots...
D.finish(); adapt.ready(D)                                 # always, straight after D.finish()
```
A look is a set of dials, so any mix is possible. The names below are tested **starting points, not a menu**: change any dial, or pass your own dict. All dials are explained at the top of `scripts/adapt.py`.

| Start | What it gives |
|---|---|
| `photo` | a real camera in a real place (the engine of Cinematic Real) |
| `documentary` | the same, handheld, longer lenses, faded, grain |
| `phone` | somebody's phone: wide, everything sharp, flat, slightly compressed |
| `animated` | an animated film: spotless soft materials, rich colour, a soft glow |
| `blockgame` | a build-it-yourself block game: clean plastic, clear daylight, deep focus |
| `realgame` | a big story game: real sets, stronger contrast, teal shade and warm light |
| `anime` | drawn animation: two light tones, fine lines, 15 drawings a second |
| `comic` | heavy ink lines, loud flat colour |
| `flat2d` | plain colours without any light, lines round everything: doodles, explainers, meme drawings |
| `stopmotion` | real materials, macro lens, 12 pictures a second |
| `surreal` | a dream: clean shapes, coloured light, haze of light |
| `pixel` | fat pixels, few colours |

The dials you will use most: `shade` (`real`, `clean`, `cel`, `flat`), `line` and `line_detail` (drawn lines, on scans too), `sat`, `contrast`, `warmth`, `shadows` / `lights` (a colour cast), `duo` (the whole picture in two colours), `dream`, `fps`, `pixels`, `rough` (a clip re-shared too often; only when the trend looks like that), `handheld`, `lens`, `depth`, `picture` (your own pass over the finished picture: split tones, halftone dots, paper, a security camera, whatever is missing).

**Mix freely.** Cel-shaded people under a photographed sky. Block people in a photo-real kitchen (`look("photo")` with `Actor(body="block")`). A flat drawn face on a scanned banana (`adapt.card`). A look nobody has named yet is welcome if it serves the trend.

## 3. People: `from actor import Actor`
Original characters with one skeleton and one acting library, so the same person can live in any look. `body="block"`, `"toon"`, `"figure"`, or your own proportions as a dict (a giant head, stick legs, a two-metre neck).
- **Give each one an identity** (skin, hair, hat, clothes, glasses, height) and build them with exactly the same arguments in every place. Clothes take any material: `top=L.surface("denim_fabric", .5, coords="object")` for photo and film looks, plain colours for games and drawings.
- **Acting:** `act` (idle still wave point up cheer shrug think phone talk argue facepalm hands_on_head crossed hips sad scared jumpscare sit floor crouch bounce sway lie), `pose` for any other pose in degrees, `go` (walks, or runs with `run=True`; feet follow the ground), `turn`, `look`, `hop`, `hold`, `face` (neutral happy grin laugh sad crying angry rage shocked scared worried smug deadpan sleepy confused determined wink love dead), `talk` on the voice line's frames. Change the act every 1 to 3 seconds and let the face change first, then the body.
- The hero can also be **a thing**: a scanned object (`L.prop`) with an `adapt.card` face, or a shape you model. `buddy.Buddy` (the coin) only when the trend has room for a mascot.
- **Drawn 2D people:** `adapt.borrow("inked-cutout")`, then `import cutout` draws a flat inked person as a picture to stand up with `adapt.card`; or draw with PIL.
- Photo-real people can't be made here. In a photo-real look show hands, backs, silhouettes, objects, animals of cloth or clay, or a stylised character standing in the real place, lit by it.

## 4. Worlds
- **Real places:** `photo` and `setlib` (scanned props, streets, rooms, skies), plus `nyc` and `village`. Everything Cinematic Real's SKILL.md says about light, air, wear and clutter holds for `photo`, `documentary`, `phone`, `realgame` and `stopmotion`: one true light, no fill lamps, no visible end of the world.
- **Block-game world:** `import blocks as W`: `ground road path crossing house` (also as a shop) `tree` (round, pine, palm) `bush flowers fence lamp bench car stairs platforms coin water hills clouds`, `box` for anything else, `with W.at(loc, rz):` to turn a group, `W.flush()` at the end of the place. Build the trend's own kind of map (a town, a school, an obstacle course, a tycoon shop) with detail everywhere: signs of life, props on every plot, hills or houses closing every view.
- **Animated film:** the same scanned library, which the look repaints and smooths. Round, simple, slightly oversized shapes; few but charming props; warm motivated light.
- **Drawn worlds:** any of the above under `anime`, `comic` or `flat2d` (the lines come by themselves), or painted `adapt.card` layers at different depths for a true 2D stage. Give cel looks a clear sun direction (`photo.light(..., az=20 to 60)`) so light and shade make shapes, and keep the subject in the light.
- **Sky:** `adapt.backdrop(horizon, top)` after `photo.light` swaps the photographed sky for a painted one while the sun goes on lighting the place. Alone it is an empty coloured world.
- **Exposure** per place in `D.place(exposure=)`: follow `LIGHT_CHECK`, then your eye. Block and animated worlds by day about -0.9 to -0.4, a room by its window +3 to +3.6, a lamp-lit night +2.3 to +3.

## 5. Words: `Overlay` and `ov.text`
No fixed text style: copy the trend's. Fonts: `bold` `clean` (phone captions) `meme` (tall capitals) `comic` (game titles) `pixel` `marker` `typewriter`. `Overlay(S, font=, col=, outline=, shadow=, caps=)` sets the look, and any line can differ: `ov.text(body, role, start, end, y=, x=, size=, rot=, align=, hi=, pop=True|"slam"|"type"|False)`. `ov.panel(x0, y0, x1, y1, col, alpha, radius, tail=)` makes caption bars, game boxes, chat bubbles and labels. Keep all words between y 0.10 and 0.78, away from faces, and readable on a phone. Never copy a real app's or game's interface; make the generic one.

## 6. Camera and shots
`film.Director` with `trend=True` films exactly the shots you list, with real hard cuts and one place or one held shot if that is the trend. Use each look's own camera: a game follows from behind at shoulder height or stands square on; a documentary finds its subject and reframes; drawn animation holds still and lets the drawing act; a phone is at arm's length. `pos=` and `look=` set an exact camera: use them (or `move="track"`) whenever somebody walks, because a still shot is framed on where they stand at one moment and they would walk out of it. Without a trend, the cinematography helper's normal rules apply.

## 7. What "highest quality" means in each look
The same eight things are checked in every look: **light, composition, places, consistency, camera, movement, materials, atmosphere.** Only their best form differs:
- **Photo, documentary, phone:** cover the character with a thumb: is it a photograph?
- **Block game:** crisp edges, soft real shadows, colour with order (two or three wall colours, one accent), a full map to the horizon, characters that read at a glance. Never bare green plates.
- **Animated film:** a clear silhouette in every pose, light that tells you where to look, squash and weight in the movement.
- **Anime and comic:** clean shapes of light and shadow, line weight that helps the subject, a background simpler than the hero.
- **Flat and doodle:** perfect spacing, timing and expression. Emptiness is a choice there: it needs one strong shape in the right place, not decoration.
- **Meme:** the rough part is the joke, the timing is exact. Roughness is a dial, never an excuse.
- **Surreal:** one impossible thing, everything else believable.

**Limits.** Looks belong to everybody; characters, maps, logos and interfaces don't. "Block-game world" is fine. A real game's name, logo, avatar, face, sound or map is not, and neither is an existing film's or series' character or signature design. No real people, brands or readable signs.

## Render settings
- `render.setup()` then `adapt.look()`: 810x1440, 11 to 14 samples and the denoiser, text at 1080x1920. The finished video never drops below these. Roughly, on 4 cores (a busy place costs more): flat 2D about 10 s a picture, block game 20 to 30 s, drawn looks 30 to 40 s, animated and photo looks 45 to 60 s. Looks at 12 or 15 pictures a second render only that many.
- Create the actors before thousands of plants, use `W.flush()` and `L.prop` copies for repeats, and keep a place under about 4,000 objects.
- Everything is computed from the frame number with fixed seeds. No simulations.

## Visual self-check (before you finish)
Run `--check` on frame 1, one frame of every shot and the last frame. Fix every FAIL. Then look:
- [ ] Beside the trend's checklist: would a fan name the trend from frame 1 with the sound off?
- [ ] Is this the best version of *this* look you can make? Name the weakest of the eight things above and fix it, then name the next.
- [ ] The people are the same in every shot, well lit, and doing something.
- [ ] Nothing floats, sinks into the ground, clips through clothes or stops at an edge of the world.
- [ ] Movement: check three frames 5 apart in every moving shot.
- [ ] Words are readable, spelled exactly as in `meta.json`, and look like the trend's words.
- [ ] No brand, logo, readable sign, real person or borrowed character.
