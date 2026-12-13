---
name: Cinematography
description: How every Reel is filmed, in every style: several genuinely different places per Reel, a storyboarded shot list (sizes, angles, motivated camera moves, rack focus), clean transitions and continuity. Visuals only. Blender tool: scripts/film.py.
scope: all
---

# Cinematography: film the Reel like a director of photography

This skill decides **how the Reel is filmed and staged**, never what it says. The story, every
word on screen, the voiceover, the timing of the lines, the hook, the numbers and the caption
come from the script exactly as written. Use the camera and the places to tell that same story
better; never add, cut or reorder a beat to suit a shot.

The style skill still decides the look: its materials, light, grade, characters and type. This
skill sits on top of every style. It adapts to the style (see "Per style" below) rather than
making styles look alike.

## 1. Plan before you build: the storyboard

Read the finished `meta.json` (story, `on_screen`, `timeline.voice`) and write a storyboard in
`meta.json` as `"film"` before writing any scene code:

```json
"film": {
  "places": [
    {"id": "bedroom", "what": "a cramped hostel room at 1 am, desk lamp, laptop glow, posters"},
    {"id": "street",  "what": "the shop-lined street below at night, scooters, a chai stall"},
    {"id": "atm",     "what": "a tiny ATM booth, flickering tube light, glass door"}
  ],
  "shots": [
    {"t": 0.0, "place": "bedroom", "shot": "wide high, slow dolly in: the buddy alone at the desk"},
    {"t": 2.6, "place": "bedroom", "shot": "close, eye level, arc left: worried face, laptop light"},
    {"t": 4.8, "place": "street",  "shot": "whip in; low full shot tracking the buddy walking"}
  ]
}
```

Keep `"set"` too: one line naming all the places (later Reels read it so they don't repeat them).

### Places (the most important rule)
- **Every Reel has at least 2 genuinely different places, usually 3** (4 for a long Reel). A
  different place is a different location, built as its own fully realised set with its own
  layout, props, light and time-of-day logic: a bedroom and then the street outside, an office
  and then the bank counter, a kitchen and then the vegetable market. A new background colour,
  the same room from the other side or the same street with a prop moved is **not** a new place.
- **The story chooses the places.** Find where each part of the script naturally happens: who
  is speaking, what they are doing, where the money goes. Each line or pair of lines belongs to
  a place. Change place when the story moves (a new time, a new action, the consequence, the
  reveal), never in the middle of a sentence and never just for variety.
- Give each place at least ~2 s on screen. Typical: 3 places for a 20 to 25 s Reel, with the
  opening place returning at the end if the story closes the loop (it makes a loop ending easy).
- Every place is built to the style's full detail standard (foreground, midground, background
  and lighting), not a bare stage. Spend the detail where the camera looks.

### Shots
- **A new shot every 2 to 4 s**, cut on the story's own beats: when a new line appears, the voice
  starts a new sentence, a reaction happens or a sound event hits. A shot under ~0.7 s is too
  short to read; one over ~6 s needs a move that changes the picture.
- **Mix sizes for rhythm**: establish (establishing or wide), come in (full or medium), land
  the emotion (close), punctuate rarely (ecu). Never two shots in a row with the same size and
  angle in the same place (a jump cut). Use at least 3 sizes in a Reel.
- **Open every new place with a shot that shows where we are** (establishing, wide or a
  foreground reveal), unless the cut is a deliberate match cut.
- **Vary angles with purpose**: low angle when the character gains power or confidence, high
  angle when it feels small, broke or trapped, eye level for honest moments, top-down for
  objects on a table (bills, a phone, coins), over-the-shoulder for any two characters talking
  or facing off. A slight dutch tilt (`roll` 5 to 10°) only for unease, and rarely.
- **Composition**: the character off-centre on a third most of the time, looking into the open
  side of the frame; centred only for close-ups, confrontations and symmetry shots. Keep its face
  clear of the text zone (text sits between 12% and 62% from the top; faces sit lower, the
  toolkit does this) and out of the bottom 20% (Instagram's captions).
- **Depth in every shot**: something soft in the foreground (a door frame, a cup, a railing, a
  plant), the subject sharp in the middle, the place soft behind it. Use rack focus when the
  story moves attention: from the phone to the face, from the bill to the shocked reaction.
- **Frame 1 is the thumbnail**: the first shot shows the character, the place and the hook text.

### Camera moves
Every move has a reason. Pick the move from what the moment is doing:

| The moment | Move |
|---|---|
| Building tension, realising something | slow `dolly_in` |
| Isolation, consequence, "and then it's gone" | `dolly_out`, `crane_up` |
| Arrival in a new place | `crane_down`, a foreground reveal (`truck_*` past something close) |
| Walking, travelling, chasing | `track` (follows the subject), with `truck_*` for parallax |
| Showing a space or two characters' relation | `arc_left` / `arc_right` |
| Revealing something above or below | `tilt_up` / `tilt_down` |
| A turn of the story, the reveal | `dolly_zoom` (once a Reel at most) or a quick `push` transition |
| Calm moments, reading a number | `static` (the style's handheld breathing keeps it alive) |

- Moves are smooth and eased (slow start, slow stop), small and readable. The toolkit has
  sensible distances; `amount` above ~1.5 starts to feel fast. No random wobbles, no constant
  zooming, no spinning, nothing faster than a person could follow. Hold the camera still-ish
  while a big number or the key line is on screen.
- Combine at most two moves in one shot (`"dolly_in+arc_left"`).

### Transitions between shots
- **Within a place: plain cuts** (or `match`). Most cuts in a Reel are plain cuts.
- **Between places, pick one that fits the story** and put a `whoosh` sound event ~0.1 s before it:
  - `cut` / `match`: a hard cut, best when shape, movement or screen position carries over
    (the phone in her hand -> the phone on the counter; the buddy walking left -> keeps walking left).
  - `whip_left` / `whip_right`: a fast pan with a motion smear, for energy and "meanwhile".
  - `push`: the camera rushes forward into the next place, for "and then" / consequence.
  - `dip`: a short dip through black, for time passing ("a month later").
  Use at most 2 to 3 flashy transitions (whip, push) in a Reel; the rest are cuts.

### Continuity
- **Characters never change.** Build every character with one function you call in each place,
  with the same arguments (metal, hat, shades, scale, seed), so it is identical everywhere. Only
  its position, pose and mood change, and its mood carries over a cut unless the story changes it.
- Props the story follows (the phone, the envelope, the dabba) look the same in every place.
- Keep the 180° rule inside a place: when two characters face each other, keep the camera on one
  side of the line between them across cuts.
- Light stays coherent within a place (its motivated sources, its time of day). The next place
  may have a different time and light if the story moves on in time.
- Screen direction carries over cuts: a character exiting right enters the next shot from the left.

## 2. Build it (Blender styles): `film.py`

`film.py` is on the Python path of every Blender scene (`import film`). It manages the places,
builds one camera per shot, bakes every camera pose per frame (any frame renders the same on any
machine) and switches places, worlds and exposure with the shot. Off-screen places cost build
time but **no render time**.

```python
import film
D = film.Director(S, FRAMES)        # after render.setup() and the style's look()

def hero(**kw):                     # one function = the same character in every place
    return Buddy(scale=0.6, hat="beanie", seed=3, **kw)

with D.place("bedroom", exposure=-0.5, bounds=((-3, -3.5, 0), (3, 4.8, 2.9))):
    kit.night_sky(...)              # each place sets its own sky / world light
    ...walls, props, its lights (all built here belong to this place)...
    b1 = hero(loc=(0.4, 2.0, 0), rz=0.3)
    b1.mood("worried", 1); b1.pose(1, FRAMES, bob=0.6); b1.finish(FRAMES)

with D.place("street", exposure=-0.2):
    ...
    b2 = hero(loc=(0, 1, 0)); b2.walk_to(F(5.0), F(8.0), (1.5, 6)); ...; b2.finish(FRAMES)

D.shot(0.0, 2.6, "bedroom", b1, size="wide", angle="high", move="dolly_in")
D.shot(2.6, 4.8, "bedroom", b1, size="close", move="arc_left", rack=[(3.6, phone)])
D.shot(4.8, 8.0, "street", b2, size="full", angle="low", move="track+truck_right", into="whip_right")
...
D.finish()                          # after every character and prop is animated, before Overlay/render.run
```

- `D.place(name, exposure=None, bounds=None)`: everything created inside the `with` block (objects,
  lights, batch flushes, a new world) belongs to that place. All places are built at the origin and
  only the current one renders. Give **interiors** `bounds` (the inside of the walls): the camera
  stays inside and widens its lens instead of backing through a wall. Objects built outside any
  place show in every place (use that only for things that truly travel, not for characters).
- `D.shot(t0, t1, place, subject, size=, angle=, move=, into=, ...)` in seconds. The shots must
  cover the whole Reel with no gaps. Options: `size` establishing wide full medium close ecu;
  `angle` eye low worm high top ots (with `over=` the character whose shoulder we look over);
  `move` static dolly_in dolly_out truck_left truck_right arc_left arc_right crane_up crane_down
  pedestal_up pedestal_down tilt_up tilt_down pan_left pan_right dolly_zoom track (two with `+`);
  `amount` (1 = the default distance); `ease` inout (default), out (arrivals), in, linear;
  `yaw` degrees round the subject from its front (default ±28°, alternating, so no shot is a flat
  front view); `frame` left right center auto (subject on a third); `rack=[(t, target)]`;
  `focus=` another focus target; `roll` (dutch); `lens`, `fstop` to override; `screen_y` (where
  the eye line sits, 0.6 = a bit below the middle); `pos=` and `look=` to place the camera exactly
  (aerials, inserts of a prop); `into` cut match whip_left whip_right dip push; `note` (why).
  A subject can be a Buddy, any object, or a point `(x, y, z)` with `height=`.
- `D.frame(t)` gives the 1-based frame of a time.
- `D.finish()` prints the shot list and `FILM_CHECK PASS` or `FAIL: ...`, and writes `film.json`.
  It fails on: fewer than 2 places on screen, a place under 2 s, a built place never filmed, too few
  shots for the length, fewer than 3 sizes, a jump cut, a shot under 0.7 s, a static shot over 7 s,
  or a camera turning faster than ~70°/s outside a whip. Fix every FAIL.
- `python reels_blender.py shots <folder>` shows the last check (it runs whenever the scene runs).

Cost: each place adds build time on every render machine (usually 5 to 30 s) but not render
time per frame, so 3 places cost about the same to render as one. Keep each place's detail
where its shots look. Close shots are often faster to render than wide ones.

## 3. Per style
The toolkit picks each style's camera personality from its folder name (lenses, handheld
breathing, depth of field, how far moves travel). The style skill may add its own camera notes;
follow them on top of this.

- **Cinematic Real**: naturalistic film camera, gentle handheld breathing, shallow depth, OTS and
  eye-level coverage, slow dolly-ins, motivated practical light in every place.
- **Coin Noir**: slower and more deliberate, low angles and hard shadows, long lenses, a dutch tilt
  allowed once, dips through black between places.
- **3D Coin City**: the most energetic: sweeping crane and arc moves over the neon city, low
  angles, whip transitions between places.
- **Low-poly World**: deeper focus, wider lenses, crane and arc moves over the landscape, no handheld.
- **Retro 90s TV**: a studio camera crew: locked-off pedestal and tilt moves, deep focus, no
  handheld; places are TV sets and studio segments ("live from the street", the news desk, the
  game-show floor); dips and cuts, no whips.
- **3D Coin (web)**: the same rules in Three.js with `reel3d/cine.js` (see `reel3d/DIRECTOR.md`).

## 4. Check it (add to the critic pass)
Render stills from every place and around every transition. Then add a **Film** score to
`critique.md` (8+ to pass), with one line of evidence each:
- Are there 2+ places that a viewer would call different locations? Does each change of place
  follow the story?
- Does the shot list mix wide, medium and close, with no two neighbouring shots alike?
- Is every move motivated, smooth and slow enough to read the text? Is the text readable on
  every shot (nothing busy or bright behind it, no face under it)?
- Is the character identical in every place, and does the first frame work as a thumbnail?
