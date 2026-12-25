---
name: Cinematography
description: How every Reel is directed and filmed, in every style: a director's plan, a striking but clear opening, a retention map, several genuinely different places, a storyboarded shot list (sizes, angles, motivated moves, rack focus), lighting per shot, clean transitions and continuity. Visuals only. Blender tool: scripts/film.py.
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

**Camera and effects are yours, art and quality are not** (Harish, 2026-12-23). The brief's CAMERA AND EFFECTS
part tells you what worked on our own Reels, what we keep repeating and this Reel's one camera test. Everything
below is the craft and the defaults: a different opener, pace, move or effect that suits this story better is
welcome. Never change a style's look, light, colours, materials, characters or render settings to get an effect.
What you film is read back from `film.json` and compared with the views, so do the test for real.

**The genre "Viral Trend" is different** (Harish, 2026-12-23): it recreates a live internet trend as it is, and its
brief wins over everything below, the opening bang, the number of places and the shot rhythm included: use
`film.Director(..., trend=True)`, which films the trend's own shots with real hard cuts and no added opening.

## 0. Direct it: think like a director and a retention editor

You are the director, the director of photography and the editor of a premium short film that
has to win a thumb on Instagram. Beautiful shots get attention; purposeful shots keep it. Before
any scene code, answer these in one line each, in `meta.json` as `"film"."plan"`:

- **open**: the strongest possible first second. What does the viewer see first, and what makes
  them curious? (see "The opening" below)
- **places**: which real places tell this story best, and how the light or time changes between them.
- **energy**: where the energy rises, where it rests, where the re-hook lands, where it peaks.
- **look**: what the viewer must notice first in each place (the face, the phone, the bill), and
  how light, focus and framing point to it.
- **end**: how the last shot satisfies (answers the hook, or matches the first frame for a loop).

Every shot must earn its place: if you can't say in a few words why a shot exists and what it
shows that the last one didn't, cut it or change it. The shots belong to one production: the same
characters, the same grade, a coherent light logic, screen direction that carries over.

## 1. Plan before you build: the storyboard

Read the finished `meta.json` (story, `on_screen`, `timeline.voice`) and write a storyboard in
`meta.json` as `"film"` before writing any scene code (each shot's `why` is a few words):

```json
"film": {
  "places": [
    {"id": "bedroom", "what": "a cramped hostel room at 1 am, desk lamp, laptop glow, posters"},
    {"id": "street",  "what": "the shop-lined street below at night, scooters, a chai stall"},
    {"id": "atm",     "what": "a tiny ATM booth, flickering tube light, glass door"}
  ],
  "shots": [
    {"t": 0.0, "place": "bedroom", "shot": "medium, reveal opener past the lamp: worried face in laptop light", "why": "hook: who and what"},
    {"t": 2.6, "place": "bedroom", "shot": "ecu top-down on the phone: the bank message", "why": "second look: the problem"},
    {"t": 4.8, "place": "street",  "shot": "whip in; low full shot tracking the buddy walking", "why": "the story moves out"}
  ]
}
```

Keep `"set"` too: one line naming all the places (later Reels read it so they don't repeat them).

### Places (the most important rule)
- **Every Reel has about 4 genuinely different places** (4 is the standard, 5 for a long Reel;
  3 is enough when the Reel is under 17 s). Harish's rule, for every style. A
  different place is a different location, built as its own fully realised set with its own
  layout, props, light and time-of-day logic: a bedroom and then the street outside, an office
  and then the bank counter, a kitchen and then the vegetable market. A new background colour,
  the same room from the other side or the same street with a prop moved is **not** a new place.
- **The story chooses the places.** Find where each part of the script naturally happens: who
  is speaking, what they are doing, where the money goes. Each line or pair of lines belongs to
  a place. Change place when the story moves (a new time, a new action, the consequence, the
  reveal), never in the middle of a sentence and never just for variety.
- Give each place at least ~2 s on screen. Typical: 4 places for a 20 to 25 s Reel, about 4 to 7 s
  each, with the opening place returning at the end if the story closes the loop (it makes a loop
  ending easy; a return is not a new place).
- Make neighbouring places contrast: indoors then outdoors, tight then wide, day then evening. If
  the script seems to happen in one spot, follow it: before (home), on the way (street, bus stop),
  where it happens (shop, bank, office), after (terrace, balcony). The words never change.
- Plan the work: write all four sets early from the set library and the style's ready pieces, two
  of them rich (the first and the reveal) and two built only as far as their one or two shots see.
- Every place is built to the style's full detail standard (foreground, midground, background
  and lighting), not a bare stage. Spend the detail where the camera looks.

### Production design: build a set, not a background
**Start from the set library** (`reel_helpers/set-library/SKILL.md`, `import setlib as L`): scanned
objects, photographed surfaces, whole streets, rooms, house fronts, trees and skies, already in your
style's colours. A place made of plain boxes is not finished, in any style. Give the first place the
richer set: the hook is judged on frame 1.

Before you write a place's code, design it like a film's production designer, in the storyboard's
place entry (`"what"`) and then in code:
1. **Who lives or works here, and what happened here today?** Pick 5 to 8 specific things that say
   it (a school bag by the door, a steel tiffin on the counter, unpaid bills pinned to a board,
   a scooter helmet on a hook, festival bunting not yet taken down). Specific beats many.
2. **Three depth layers in every framing.** Foreground: something soft near the lens (a plant, a
   chair back, a railing, a door edge). Midground: the subject's surroundings at arm's length (a
   table with things on it, shelves, crates, a counter). Background: a busy wall or a view
   (shelves, pinned notices, frames, conduit, a window onto the city, a street receding with lit
   windows). Something overhead often helps (bulbs, bunting, washing, cables, a fan).
3. **The world beyond.** Windows, doors, the end of a street and the edge of a roof show
   something: layered buildings with lit windows, hills, a market. Never a flat void.
4. **Variety between Reels.** Read the places of earlier Reels in the brief: change the location
   type, time of day, weather, scale (a cramped bedsit after a big hall), palette and layout.
5. **Calm where the text goes.** Keep the top of the frame (the caption band) quieter: the busy
   detail sits at and below the subject's eyes.

`dress.py` (next to `film.py`, `import dress`) builds this fast in any Blender style, batched into a
few meshes (no render cost to speak of):
- `dress.shelves(loc, kind, w, h, rz)`: a filled shelf unit (jars, tins, books, files, boxes, tools).
- `dress.wall(x0, x1, y, kind)`: a lived-in wall (frames, notices, switchboards, conduit, a clock, a
  calendar, hooks with bags, a small shelf, pipes); `side=True` for a side wall at x=y.
- `dress.floor((x0, x1, y0, y1), kind, keep=[(x, y, r)])`: things on the floor, clear of the
  subject's marks and walking path.
- `dress.overhead(x0, x1, y, z, "bulbs"|"bunting"|"washing"|"cables", y1=, sag=)`: a string across.
- `dress.backdrop(y, width, "city"|"hills", rows, night, scale)`: what lies beyond (scale 0.3 is a
  studio's painted skyline flat).
- `dress.near(loc, "plant"|"chair"|"railing"|"crates"|"curtain_edge"|"lamp")`: a foreground piece.
- `dress.flush("name")` once per place. kind: home, kitchen, shop, office, garage, studio, street.
  Pass a different `seed` per Reel. These are building blocks: still add the place's own specific
  hero props with the style's kit.

**The set check.** When the scene runs, `film.py` looks through every shot's lens (a grid of rays at
the shot's middle frame, below the caption band) and scores the set: props and structure count
fully, textured, per-face coloured or mirror surfaces half, open sky a quarter, plain floors and
blank walls nothing. A wide or medium shot needs 45% (close shots 27%; the retro studio's glossy
stage 30%). A thin set is a FILM_CHECK FAIL naming the shot and what it sees; a set with all its
dressing in one depth layer gets a FILM_NOTE. Dressing near the lens that hides more than 12% of
the character is a FAIL too: foreground pieces frame the subject from the edges of the frame, and
floor clutter goes beside and behind the character, not on the line between it and the lens. Fix it by dressing what that lens sees, never by
moving the camera to a blank corner. The scores are in `film.json` under `"set"`.

### The opening (the first 3 seconds decide the Reel)
Open with energy, like RXT's old flashy web 3D hook that kept people watching, but never
cluttered: the viewer must know what the Reel is about within about a second.

- **The hook (automatic in `film.py`)**, the cold open of RXT's best old Reels: frame 1 is an explosion: a
  warm white bang that fades out in ~0.4 s, a hard camera shake (with a little roll) that dies away
  over ~0.6 s, a quick radial blast blur, and gold coins blasting out from the middle of the frame
  and falling away; the first
  shot's character drops in from above and lands at ~0.6 s (a squash, a little bounce, a glowing
  ring on the ground); one more hit lands on the next beat (the opener's landing, or 1.5 s). Each
  hit punches the lens in, kicks the camera and gets a lens hit (streak, bloom, colour split); the
  white bang is the only white flash. `FILM_HOOK` prints the hit times: put a `boom` on 0 s, a
  `whoosh` just before and an `impact` on the landing and the next hit in the timeline, and slam a
  hook line in on each (`pop="slam"`): the big first line on frame 1 (it reads through the bang),
  one line per hit, never two changes inside 0.5 s. Frame the first shot for where the character
  lands. `D.hook(t1, t2, t3)` moves the hits onto your own beats, `D.hook(..., drop=False)` keeps
  the character standing from frame 1, `D.hook()` turns it off (only for a deliberately quiet,
  eerie opening). Per style strength is in `HOOK` in film.py; `film.Director(S, FRAMES, hook=0.5)`
  makes it calmer.

- **Frame 1 is the bang**: the big first hook line over the place, fading in from white; the
  character drops into a composition already framed for it (or the story's key object). Never open on an empty establishing shot, a black
  frame or a blur.
- **The opener** (`open=` on the first shot): in the first ~1 s the camera arrives from a striking
  position and lands on a clean, readable framing, eased out (fast start, soft landing). Every
  style has a default (see "Per style"), used when you give none; pick another when the story
  asks for it:
  - `rush`: a controlled crash-in from far back on a wider lens (shock, urgency, "wait, what?").
  - `drop`: swings down from above onto the character (arrival, "here's the situation", scale).
  - `rise`: rises from near the ground, looking up (menace, determination, a big claim).
  - `reveal`: glides sideways past something in the foreground while focus pulls from it to the
    character (mystery, intimacy). Put a real object on that side of the camera (a doorframe, a
    shelf edge, a cup, a railing) so the glide passes it; the face is clear from the bang on.
  - `orbit`: swings round the character from the side (confidence, a showdown).
  - `snap`: the short snap-in and kick (the loudest styles' cold open).
  - `none`: no opener (only for a match-cut loop where frame 1 must equal the last frame).
- **One unexpected but relevant visual** in the first 2 s, taken from the story: an object at a
  surprising scale or angle (a bill as tall as the buddy, the phone filling the foreground), a
  striking low or top-down angle, a light changing (a lamp clicking on, headlights sweeping), a
  reflection or a silhouette. One idea, clearly read, never several at once.
- **The second look**: cut to a contrasting framing between ~1.5 and 3.5 s (wide to close, eye
  level to top-down, the face to the thing it is looking at). After frame 1 this first cut is the
  strongest moment for keeping viewers. The check fails a first shot over ~4.2 s.
- **Clarity guard**: the camera settles before the second hook line lands; nothing bright, busy or
  fast moves behind the hook text; the style's limits on flashes and shake still apply.

### The retention map (keep them watching)
Shape the visual energy over the Reel like an editor:
1. **Hook (0 to ~3 s)**: the opener, then the second look. High energy, very clear.
2. **Build**: a new framing every 2.5 to 3.5 s, alternating scale (wide, then close), the camera
   moving with purpose. Each shot adds information; never re-show what was just seen.
3. **Re-hook (about 35 to 65% in)**: where attention dips, one **pattern interrupt** that the
   story motivates: a new place, a jump of two shot sizes, a striking top-down or low angle, a
   `smash` or `push` cut. A rack focus or a light change adds to it, but the check only counts the
   cut itself (a new place, a jump of two sizes, a change to a strong angle different from the shot
   before, or a smash/push/whip), so pair them with one of those.
   The check fails a Reel of 12 s or more with no such interrupt between 30% and 72%.
4. **Peak (the reveal or the twist)**: the tightest or most dramatic framing of the Reel, the
   camera nearly still while the key number or line is read, a `smash` cut (or, in Blender only, `D.punch`) on the hit.
5. **Payoff and end**: release: wider and calmer, the answer to the hook on screen, then a last
   shot that satisfies (a loop ending matching frame 1 helps rewatches).

**Visual progression**: the Reel should look different at the end than at the start, the way the
story feels different: a dim room to a bright street, cold light to warm, tight and trapped to
wide and free, night to morning. Never three shots in a row of the same size (the check fails it)
and avoid three in a row with the same move. Never cut just to move: every cut answers "what does
the viewer need to see now?"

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

### Light every shot like a cinematographer
- **Shape, don't flood**: a key light 30 to 60° off the camera axis, a rim or back light that
  separates the character from the background, and a background a little darker than the face.
  Keep part of the frame in soft shadow (the style decides how dark).
- **Motivated sources in frame**: a lamp, a window, a sign, a screen. The light on the character
  should look like it comes from something we can see or believe.
- **Colour contrast**: warm practicals against cool ambient (or the style's own pair); the face or
  the story's key object is the brightest, clearest thing in its part of the frame.
- **The eye light** (automatic in `film.py`): on medium and closer shots a soft light travels with
  the camera and lights only the characters (light linking), so the face and its mood always read
  without flattening the place. It works only when the shot's subject is a Buddy (pass the Buddy
  itself, not its raw object or a prop), and lights only Buddies. A `top` angle gets no eye light;
  light those shots yourself. Each style sets its strength; `film.Director(S, FRAMES,
  eyelight=0)` turns it off for a deliberate silhouette.
- **Depth through light**: layers of light and dark from foreground to background (a lit
  foreground edge, a darker midground, a glowing background), never one even wash.

### Avoid the generic AI look
- Characters floating, sliding or standing on nothing: feet on the ground, contact shadows.
- Every shot centred, front-on, at eye level and at the same distance.
- Even, shadowless light; spotless, empty, perfectly tidy places; one prop copied in a grid.
- Random orbits and constant zooming; transitions as decoration; effects with no story reason.
- Saturated colour everywhere: gold and the brand colour lose their meaning when everything glows.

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
- **Within a place: plain cuts** (or `match`). Most cuts in a Reel are plain cuts. A `smash` (a hard
  cut that lands punched-in with a small kick) belongs here too: the reveal or the twist, on a sound
  hit (`impact` or `boom`). Once, at most twice, in a Reel.
- **Between places: always smooth. The picture never jumps from one place to the next.** Both places
  are really on screen together for a moment, mixed, while both cameras keep moving. Pick the one that
  fits the story and put a soft `whoosh` sound event ~0.1 s before it:
  - `blend` (what a `cut`, `match` or `smash` into another place turns into by itself): the next place
    melts in over half a second as both cameras glide forward. The calm default.
  - `defocus`: focus melts out and back in: a memory, a change of mood (quiet and premium).
  - `push`: the camera moves forward into the next place, for "and then" / consequence.
  - `whip_left` / `whip_right`: a fast pan with a motion smear, for energy and "meanwhile".
  - `dip`: a soft fade through black, for time passing ("a month later").
- **Plan the two shots as one move.** Before the change and after it, keep the camera travelling the
  same way (a `dolly_in` into a `dolly_in`, a `truck_right` into a `whip_right`), and put something of
  similar shape, brightness or screen position in both (the buddy on the same side of the frame, a
  doorway into a gate). Avoid a tight face in one shot and a tight face elsewhere in the next: two
  faces over each other look like ghosts, so leave or arrive on a wide or full shot.
- Hold the key line or number clear of the change: nothing to read for the first time within ~0.3 s.
- Each shot next to a change of place is at least ~1.5 s, so the blend has room.
- Use at most 2 energetic ones (whip, push) in a Reel and do not use the same one every time.

### Light effects (automatic, a bit of flash without losing clarity)
`film.py` adds them on the set only, never on the text, and (apart from the hook's one white bang)
never as a white flash:
- a **hit** (an anamorphic lens streak off the bright parts, a bloom pulse and a short colour
  split, settling in ~0.4 s) on the opener's landing, every `smash` cut, and a smaller one on
  `whip` and `push` cuts;
- a soft coloured **light leak** drifting down one edge while the opener arrives.
Add `D.flash(t)` (strength 0.5 a glint, 1 a full hit) on the reveal or the payoff beat, two or
three a Reel at most; never on a line the viewer is still reading for the first time. Each style
has its own colours and strength (`FLASH` in film.py); `film.Director(S, FRAMES, flash=0.5)` makes
it calmer, `flash=0` turns it off.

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
  (aerials, inserts of a prop); `into` cut match blend whip_left whip_right dip push defocus smash;
  `open` (first shot only) rush drop rise reveal orbit snap none (default: the style's opener);
  `note` (why).
- `D.flash(t, strength=1)`: a light hit (see Light effects) on the reveal or the payoff.
  A subject can be a Buddy, any object, or a point `(x, y, z)` with `height=`.
- `D.frame(t)` gives the 1-based frame of a time.
- `D.finish()` prints the shot list and `FILM_CHECK PASS` or `FAIL: ...`, and writes `film.json`.
  It fails on: fewer than 4 places on screen (3 under 17 s, 2 under 9 s), a place under 2 s, a built place never filmed, too few
  shots for the length, fewer than 3 sizes, a jump cut, a shot under 0.7 s, a static shot over 7 s,
  or a camera turning faster than ~70°/s outside a whip; and for retention: a first shot that is an
  establishing shot or holds over ~4.2 s, three shots in a row of the same size, a shot over 6.5 s,
  or (12 s and longer) no pattern interrupt between 30% and 72%. `FILM_NOTE` lines are advice
  (repeated moves, one angle only, no loop ending). Fix every FAIL.
- `python reels_blender.py shots <folder>` shows the last check (it runs whenever the scene runs).

Cost: each place adds build time on every render machine (usually 5 to 30 s) but not render
time per frame, so 3 places cost about the same to render as one. Keep each place's detail
where its shots look. Close shots are often faster to render than wide ones.

## 3. Per style
The toolkit picks each style's camera personality from its folder name (lenses, handheld
breathing, depth of field, how far moves travel). The style skill may add its own camera notes;
follow them on top of this.

- **Cinematic Real**: naturalistic film camera, gentle handheld breathing, shallow depth, OTS and
  eye-level coverage, slow dolly-ins, motivated practical light in every place. Opener `reveal`
  (a glide past a real foreground object, focus pulling to the face); `defocus` and `blend`
  between places; one `smash` at most, inside a place.
- **Photorealism**: a careful documentary operator in a real place: 24 to 36 mm, eye level, `dolly_in`, `truck` and slow
  arcs, light handheld breathing. Its places are ready-made (its SKILL.md lists the spots): choose them, never build. Opener
  `rush`; `blend` between places, one `whip` at most.
- **Coin Noir**: slower and more deliberate, low angles and hard shadows, long lenses, a dutch tilt
  allowed once, `dip` through black or a slow `blend` between places. Opener `rise` (up out of the wet street or a
  shadow); re-hooks through light (a lamp clicking on, a silhouette on a wall) more than speed,
  on a cut the check counts (a new place, a two-size jump, or a change to a low/high angle).
- **3D Coin City**: the most energetic: sweeping crane and arc moves over the neon city, low
  angles, `whip`, `push` and `blend` between places. Opener `snap` with the coin burst; `smash` on the reveal.
- **Retro 90s TV**: a studio camera crew: locked-off pedestal and tilt moves, deep focus, no
  handheld; places are TV sets and studio segments ("live from the street", the news desk, the
  game-show floor); a vision mixer's `blend` and `dip` between them, no whips. Opener `rush` (a studio crash zoom); `smash` as the
  vision mixer's hard cut on the reveal, inside one set.
- **3D Coin (web)**: the same rules in Three.js with `reel3d/cine.js` (see `reel3d/DIRECTOR.md`):
  default opener `rush`, the same `open`, `defocus` and `smash` options, retention checks and
  `D.flash(t)` (a lighter bloom, streak and leak; no eye light, no colour split).

## 4. Check it (add to the critic pass)
Render stills from every place, frames 1, 10, 20 and 35 (the opener), and around every
transition. Then add a **Film** score to `critique.md` (8+ to pass), with one line of evidence
each, and improve anything that looks cheap, repetitive, artificial or weak:
- Does the opening grab attention in the first second, and is it clear what the Reel is about?
- Does it look professionally produced: shaped light, depth, intentional composition?
- Does the energy keep moving (a second look by ~3 s, a re-hook in the middle, a peak, a
  satisfying end), with no stretch that looks the same for long?
- Does it still look like its own style, and avoid the generic AI look?
- Are there about 4 places that a viewer would call different locations? Does each change of place
  follow the story?
- Does the shot list mix wide, medium and close, with no two neighbouring shots alike?
- Is every move motivated, smooth and slow enough to read the text? Is the text readable on
  every shot (nothing busy or bright behind it, no face under it)?
- Is the character identical in every place, and does the first frame work as a thumbnail?
- Does every place look like a real, specific, lived-in location with foreground, midground and
  background, and something beyond its windows, doors or edges? Would a viewer remember it?
