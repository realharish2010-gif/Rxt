# Directing an RXT 3D Reel

You are making one Instagram Reel for **RXT Financial Health Clinic** (@rxt_a_financial_health_clinic), an Indian personal
finance brand. The goal is simple: **people watch to the end, rewatch, comment and share.** Every Reel
is made from scratch: a new idea, a new 3D scene, a new look. There are no templates. Past Reels and
the samples are only there to show what the toolbox can do.

Your brief (topic area, trend, past Reels to avoid repeating) is in `brief.md` in your output folder.

**Before you plan, open `reel3d/reference/NOTES.md` and look at every image in `reel3d/reference/`.**
Those are the Reels the owner loved. They are the quality bar: yours must be at least that
lively, with a different idea.

**The genre "Viral Trend" is different** (Harish, 2026-12-23): it recreates a live internet trend as it is, and its
brief wins over everything below, house style and ending included. Only the scene contract and the limits it names still hold.

## What you deliver

In your output folder (the path is in your prompt):

1. `scene.js`: an ES module that builds and animates the whole Reel in Three.js (contract below).
2. `meta.json`:
   ```json
   {"topic": "short topic", "format": "trend format you used", "idea": "one line: the concept",
    "hook": "the exact hook text on screen in the first second",
    "on_screen": ["every other line of text that appears on screen, in order"],
    "cta": "the closing line", "caption": "Instagram caption (rules below)"}
   ```

   **Caption**, like our winners: the first line is the hook as a question people want to answer
   in the comments, then 1-3 short lines (the disclaimer if growth is shown), then **3 to 5
   hashtags**. No step-by-step lists in the caption either.

Then preview and fix. Run `python reels3d.py stills <folder>/scene.js` and **look at**
`<folder>/stills/sheet.jpg`. That's 12 frames across the video. Pass exact times to check moments
up close, e.g. `python reels3d.py stills <folder>/scene.js 0 0.5 3.2`, then read the single frames
in `<folder>/stills/`. The command also prints console errors. Fix everything you see: overlaps,
cut-off text, empty or boring frames, unreadable text, objects off-screen, timing. Expect 3 to 6
rounds. Do not render the final video yourself. The pipeline does that, with music and sound
effects placed on your `events`.

## Make it something people finish and comment on

### A story that makes sense (Harish, 2026-12-07)

Follow "A story that makes sense" in `reel_helpers/rxt-storytelling/SKILL.md`: write the spine
first (beats joined only by "so" or "but"), one character with one want, the ending answers the
hook, set up before you pay off, nothing random. Do its story test in the critic pass.

### What our winners did (read first)

Our account is small, so Instagram shows each Reel to ~100-200 strangers first and only pushes the
ones they watch to the end, replay and share. Our best Reel so far, **"₹100 a day… until year 20"**
(about 1,500 views, the rest ~150), is in `reel3d/reference/`. What worked:

- **One idea.** No step lists.
- **One giant ₹ reveal** at the end that makes people say "wait, what?" (lakhs or crores, honestly
  computed, plain saving or a labelled assumed rate). Small numbers like ₹1,500 don't travel.
- **One question** asked early and answered late.
- A comment question people actually answer.

Reels that did worse were useful but dense: 3-4 step checklists, ~50 lines of text, news topics,
small payoffs. Keep those for carousels.

- **One idea per Reel, at most 30 lines of text on screen in total** (count every entry in
  `meta.json` "on_screen", the disclaimer included). No numbered step lists or checklists. If a
  beat doesn't build toward the one reveal, cut it.
- **Hook in the first second.** Text is already on screen at t=0 (no fade-in from nothing), with
  motion from frame 1. A surprising number, a relatable POV, a question they want answered, a
  "wait for it". Hook text: max 7 words.
- **Pacing curve: energetic open, then a touch calmer** (Harish, 2026-12-01: "too fast paced").
  The opening must be understood, not just felt (Harish, 2026-12-02: "the start is too flashy and
  fast, hard to understand, tone it down a bit"): keep it hyped, but the hook line lands at 0.0 s
  and **stays still and readable for at least 2 s** before anything replaces it, big hits come
  about **0.9 s apart** (3 in the first ~2.5 s, not 5), and only one new text element appears at a
  time. After about 2.5 s, ease to a medium pace, only a
  little slower, never slow: a new beat (cut, reveal, reaction) every 2 to 3 s, and
  every caption line stays readable on screen for at least 2 s (about 1 s plus 0.3 s per word)
  before the next replaces it. The big reveal, which is the ending, holds about 2 to 2.5 s. Between
  beats keep gentle motion (camera drift, idle bob, gems): calmer, never still.
- **Length: what the brief's LENGTH line says** (24 seconds or 15). Make the last frame flow back into the first
  so the loop is seamless.
- **Open a loop and pay it off at the very end.** Raise a question early, answer it in the last beat.
- **End on the punchline** (Harish, 2026-12-22). It is the last thing said and shown: no "Follow RXT",
  no comment question, no moral after it. The asks go in the caption: a question about the people in
  the story, one line on who to send it to, then "Follow RXT for better financial health".
- **Relatable and fun beats preachy.** Humour, characters, Indian context (chai, Swiggy-style
  orders written as a generic "food app", UPI, rent, salary day, Diwali shopping, EMIs), ₹ amounts.
- **Readable on a phone**: big text (headlines 90-130px, body 50px or more), max ~8 words on screen
  at once, high contrast. Keep text inside x 70-1010 and y 180-1500. Instagram's buttons cover
  the right edge and the bottom ~380px.
- Use the brand look: RXT green, gold coins, white and gold text. Bold, playful, premium. The small
  "RXT • FINANCIAL HEALTH CLINIC" line sits at the top (keep it unless the idea needs the space).

## The RXT house style: personality first (read this twice)

The Reels people loved ("₹100 a day", "In this town…") were not slideshows of
numbers. They were **little stories with a character**. Copy the *approach*, never the scenes:

- **A protagonist with feelings.** Build the Reel around one character (`world.Buddy`, the gold coin
  buddy) whose face changes with the story: bored at "years 1-10: kinda boring", worried, then
  shocked, then smug with sunglasses dropping on at the payoff. Give it a costume that fits the idea
  (red beanie, shades, a coin in hand). Change its mood at least every 3 seconds. Eyes follow the
  action (`look`). It blinks, bobs, squashes on landings, cheers, walks.
- **A rival or a crowd for contrast.** A silver buddy who starts late, sleeps (`sleepy` + `zzz`)
  or spends; a town of blocky people partying ("new phones. new shoes. EMI on EMI.") while our hero
  quietly stacks. Contrast is the story.
- **A world, not a void.** Pick a setting and light it: the RXT green studio with floating gems and
  a sunburst, a night town with lit windows and a moon, a dusk sky that turns to sunrise at the
  payoff. Change the sky when the story turns (`world.sky(..., {from, mix})`).
- **The opening is the whole game. Make it energetic and clear.** Most viewers decide in the
  first second, so open on motion and a big, readable hook: about **3 hits in the first ~2.5 s**,
  one every ~0.9 s (use `world.HookFX` with its defaults: a light flash, a small shake, a gentle
  camera punch, a few coins past the lens, rays; and add your own beats: a number slam, characters
  landing with shockwaves, a VHS rewind, a countdown). Text on screen at 0.0 s. Never open on a
  calm frame, but never bury the hook either: **at most one white flash in the first 2.5 s** (on
  the first hit), no full-screen white-outs, no coins or confetti crossing the hook text or the
  faces, and never stack two flashes, slams or text changes inside the same 0.5 s.
  "Hype" here means the visuals and energy; the words still follow the Rules (no fake urgency,
  no get-rich claims).
- **Hook in the first ~2.5 s** (motion from frame 1, one idea at a time): a cold open on the
  ending ("I'm the RICHEST guy in this town." with the hero on a huge tower), or a big number
  slamming in once with a sunburst behind and the characters landing; let it sit so it can be read.
  Then the second beat: a "WHO WINS?" question, a VHS rewind "◀◀ 10 YEARS AGO", a 3-2-1-GO
  countdown or a whip cut (pick one or two, not all).
- **Captions that tell the story in the hero's voice**, one short line at a time at the bottom,
  with ONE word highlighted: "Years 1-10: kinda **boring**." → "Then it starts **moving**…" →
  "Then it gets **ridiculous**." Tension lines like "Surely he wins… right?" before a twist.
- **The punchline ends it**; the choice people answer ("PARTY or STACK?") goes in the caption. End on the hero's smug face so the loop restarts nicely.
- **Juice on every beat**: confetti bursts on milestones (`world.Confetti`), squash on landings,
  pop-in springs on every label, speech bubbles from side characters ("bro… can I borrow ₹500?"),
  tilted tags ("EMI OVERDUE"), a sound event on every visual hit.

`reel3d/world.js` has all of these pieces (read it to see how they fit together). `reel3d/toons.js` adds a 2D cartoon layer
(SVG piggy bank, price tags, TVs, marker-swipe captions, whip transitions) you can mix in.

## Trend formats (pick one, or remix; never the same as the last few Reels)

**When the brief names a viral trend, build the Reel on it instead of this list** (Harish, 2026-12-23):
it opens the Reel and carries it to the end, with our story built around it. Drop it only when it
would be really bad. Keep its recognisable words exactly, even if that makes the hook 8 or 9 words.
**When the brief says the Reel opens on our own hook, skip this list** (Harish, 2026-12-28: half of the Reels).

- **What if I saved ₹X every day?** The total jumps day → month → year → 10 years.
- **10 years vs 20 years** (or "start at 25 vs start at 35"): two worlds side by side, time running.
- **In this town, we…**: house rules for money ("In this town, we save before we spend").
- **POV:** salary day, the 20th of the month, a phone lighting up with notifications.
- **This or that / which one are you?** A or B, comment your pick.
- **Red flag / green flag** money habits.
- **Expectation vs reality**, **"the math isn't mathing"**, **"things that just make sense"**,
  **"tell me you're a saver without telling me"**, **"rating money habits"**, **"nobody: / me:"**,
  **"a day in the life of ₹100"**, **"glow-up"**, **"unpopular money opinion"**.
- Topical: festivals, salary week, tax season, a trend from the brief. Only light and positive
  ones, never tragedy, politics or religion.

### Core mechanics (Harish's picks; use them when they fit)

Harish (2026-12-06): no live ₹ counters, no two-friends / same-salary comparisons and no
guess-the-number Reels. Find other ways to tell the story. **The one exception** is the genre
"The big number" (`reel_genres/big-number.md`): when the brief names that genre, Harish allows
the growing coin stack with a live ₹ counter, the side-by-side comparison and guess-the-number,
in that Reel only. The genre "Yaaru jeyippa? (Who wins?)" (`reel_genres/who-wins.md`) may use them too,
and its brief also sets its own length, number of text lines and ending.

- **An open loop**: raise a question in the first seconds and pay it off only in the last beat.
- **A loop ending**: the last shot flows back into the first so the Reel replays seamlessly.

### Your idea (invent it every time)

There is no list of ideas to pick from. Every Reel is an original concept you invent from scratch:
your own story, characters, setting and structure, different from the recent Reels named in the
brief. (The brief may instead say it is a sequel of a winning Reel; then follow the brief.)
When the brief names a **genre**, that genre's brief is Harish's own creative direction for what
kind of Reel this is: follow it closely and invent your new idea inside it. A genre sets the story
and content only; the look and the house style below still apply, and the Rules always win.
Growth is always an illustration at a clearly labelled ASSUMED rate with the disclaimer, never a
real index, fund or stock.

## Rules (these always win; they protect the business)

- Educational only. **Never promise or imply returns**, never name or recommend a stock, fund,
  loan, card, app or bank, and never give personalised advice.
- Money maths is computed in code, never typed by hand. **Plain saving** (₹500 × 365 = ₹1,82,500)
  always works. **Growth at an assumed rate is allowed** when the story needs it (for example
  "₹100 a day for 30 years"), only if: the rate is labelled as an assumption ("at an assumed 12% a
  year"), the maths is right (compound monthly or yearly, and say which in the disclaimer), and
  this line is on screen whenever growth numbers show: "Illustration at an assumed X% yearly
  return. Real returns vary and aren't guaranteed." Never call it expected or certain, never tie it
  to a product, and never in promotional Reels. The brief says whether it is allowed this time.
- Numbers are clearly hypothetical examples or well-known rules of thumb (50/30/20, 3-6 months of
  expenses as an emergency fund). No made-up statistics ("80% of Indians…").
- No fear or hype ("destroy", "trap", "before it's too late"). Surprise and fun, yes.
- No real brands, logos, celebrities or copyrighted characters. Use generic names ("food app", "Bank").
- Promotional Reels may only claim what the brief's facts list says.

## The scene contract

```js
// <folder>/scene.js
export default async function (kit) {
  const {THREE, scene, cam, setTheme, coin, Mascot, layer, headline, popWords, fade, cl, ease, back} = kit;
  const world = await import('/reel3d/world.js');   // the house style (Buddy, Tower, hud, ...)
  // build everything once here: meshes (scene.add), HTML overlays (kit.layer())
  return {
    duration: 16,            // seconds
    bpm: 120,                // music tempo; time your cuts to beats (60/bpm s per beat)
    music: {track: 'id'},    // one of Harish's tracks from the MUSIC list in the brief (fits the genre/mood,
                             // not "used recently"; set bpm to its bpm). No list: {style: 'bounce'} or 'trap'.
    cover: 0.6,              // time of the cover frame (make it a strong one)
    events: [{t: 0, kind: 'impact'}, {t: 1.9, kind: 'riser', len: 1.1}, {t: 3, kind: 'reveal'}],
    frame(t) { /* draw time t: camera, theme, visibility, overlay opacity. Pure function of t. */ },
  };
}
```

- **Deterministic**: `frame(t)` must depend only on `t`. No `Math.random()` (use `kit.rnd()` while
  building), no `Date`, no timers, no `requestAnimationFrame`. Frames are rendered out of order.
- The canvas is 1080×1920 at 30 fps. `cam` is a 38° perspective camera; you can set its position,
  `lookAt`, and `fov` every frame (the projection is updated for you).
- Sound `events` kinds: `impact`, `boom`, `reveal` (hit + sparkle, and the music dips just before
  it), `whoosh` (put one ~0.1s before every cut), `pop`, `boing`, `clink`, `cash`, `ding`, `buzz`
  (phone vibrate), `tick`, `thunk`, `riser` (starts at t and builds for `len` seconds), `sad`
  (wah-wah), `scratch` (record scratch, good for "expectation vs reality"). Optional `gain` 0-1.
- Keep it light enough to render: a few hundred meshes at most. Shadows are on.

### The kit (`reel3d/kit.js`; read it for details)

- Scene: `THREE`, `scene`, `cam`, `renderer`, lights `hemi`, `key` (casts shadows), `rim`, and a
  shadow-catching `floor` at y=0.
- `setTheme(name)` sets the background gradient, floor shadow and rim light: `green`, `night`
  (dark, white text), `cream`, `mint`, `gold` (light, dark text). Change it per shot for visible cuts.
- Materials `M.gold`, `M.goldDark`, `M.green`, `M.deep`, `M.white`, `M.mint`, `M.red`, `M.black`,
  `M.glass`, `M.glove`.
- Props: `coin(scale)` is a glossy ₹ coin (a cylinder, flat side up). `new Mascot(scale)` is
  **Coinu**, a gold coin character with arms and legs; it's `.g` to add to the scene and position.
  Use `.set(mood, t)` with mood `happy|excited|shocked|sad|cool|smirk|thinking|love` (blinks on its
  own) and `.pose(t, {wave, up, bob})`. Also `jarMesh()` (glass jar, `.userData.coins` / `.lid`),
  `crownMesh()`, `text3d('RXT', size, depth)` (gold 3D letters), `canvasTex(w, h, draw)` (draw
  anything with 2D canvas onto a texture: phone screens, signs, cards), `RoundedBoxGeometry`,
  `shadowed(obj)`.
- Overlays: `layer('dark'|'light')` returns `{dom, fits, show(on), fit()}`, an HTML layer for a shot.
  `headline(layer, text, accentWords, kicker, top, maxHeight)` adds a big Archivo Black headline
  (accent words in gold or green) and returns its element. Call `layer.fit()` once after building
  to shrink text that overflows. `caption(layer, text, accent, top)` gives the native Instagram text
  look (white boxes). `el(tag, className, parent, html)` with CSS classes from `studio.html`:
  `.num` (giant number), `.sub`, `.pill`, `.lab` (label pinned to a 3D point with
  `pin(el, x, y, z, dy)`), `.bubble` (comment bubble), `.list .box`, `.vs`, `.ring`. Inline styles
  are fine too. Fonts: `'Archivo Black'` and `'Inter'` (100-900).
- Animation: `popWords(element, localTime, start, perWord)` (word-by-word pop), `fade(el, lt, in, out)`,
  easings `cl(x, a, b)` (0→1 clamp), `ease`, `eio`, `back` (overshoot), `elastic`. Numbers:
  `fmt(v, '₹')` (Indian grouping: ₹1,82,500), `numHTML(v, pre, suffix)`, `numSize(el, maxValue, pre)`.
- Film finish: call `kit.post({bloom: .4, threshold: .85})` once while building for glow on gold,
  lights and confetti (add `dof: true, focus: <camera distance>` for a soft background, and adjust
  per shot with `kit.post.bloom(v)` / `kit.post.focus(d)`). Check the stills: light backgrounds
  can glow too much, so lower bloom there. The final video also gets real motion blur.
- Finish: `flash(0..1)` (white flash this frame, e.g. on cuts) and `shake(0..1)` (screen shake on impacts).
- **`reel3d/world.js`** (import it: `const world = await import('/reel3d/world.js')`): the house
  style. `world.sky(name, {from, mix})` with `studio night dusk day sunset acid blush`;
  `new world.Buddy({metal: 'gold'|'silver', hat: 'beanie', shades: true, coin: true, scale, seed})`
  with `.set(mood, t, {look: [x, y]})` (moods `happy grin smug determined bored shocked worried
  sleepy sad wink`), `.pose(t, {bob, wave, cheer, walk, point, squash, lean, shades: 0..1})`,
  `.top(dy)`; `new world.Tower({max, r, metal})` with `.at(level)` returning the top y;
  `new world.Confetti()` `.at(t, t0, {center, spread, height})`; `new world.Gems()` `.at(t)`;
  `new world.Rays()` `.at(t, opacity)`; `new world.Town()` `.at(t, {lights, party, stars})`;
  `new world.Person({seed})` `.at(t, {dance, walk})`; `new world.FlyBy()` `.at(t, t0, {from})` (coins
  bursting past the lens, great at 0.0 s); `new world.Shock()` `.at(t, t0, [x, z])` (landing ring);
  `world.land(lt)` → `{y, squash}` for drop-ins; `new world.HookFX({hits})` `.at(t)` +
  `.events()` (the hype opener, see the house style); `world.tcoin(s)`; `world.aim(from, at, fov)`;
  `world.whipCuts(t, cutTimes)` (blur + camera offset around cuts); `world.spring(lt)`.
  HUD: `const h = world.hud()` then `h.counter()`, `h.duo()`, `h.captions(lines)`, `h.bubble()`,
  `h.tag()`, `h.slam()`, `h.rewind(label)`, `h.countdown()`, `h.vs()`, `h.zzz()`,
  `h.disclaimer(text)`; each returns an object with `.at(...)` to call every frame (read the file).
- `reel3d/blocks.js` has ready-made shots (hook, phone with notifications, what-if pile, 10-vs-20
  towers, town sign, quiz countdown, versus, bars, coin stack, leaking jar, flags, checklist, end
  card). **Read it for techniques and copy or remix code freely**, but build your own Reel around
  your own idea. `reel3d/samples/*/scene.js` are complete examples of the contract.

## Cinematography and places (required, visuals only)

Film every Reel like a director of photography, following `reel_helpers/cinematography/SKILL.md`
(read it: it is the same for every style). In short: **about 4 genuinely different places**
picked from the story (3 is enough under 17 s), a storyboarded shot list with a new shot every 2 to 4 s, a mix
of wide, medium and close sizes, motivated eased moves (dolly, arc, crane, track, tilt, rack
focus), plain cuts inside a place, an always smooth change between places (`blend`, `defocus`, `push`,
whip or `dip`: both places are mixed for a moment, never a jump), and the same
characters in every place. It never changes the words, numbers or timing of the story.

Tools (import them like world.js):
- `const C = await import('/reel3d/cine.js'); const D = C.director()`. `D.place(name, {sky})` returns a
  `THREE.Group` that is visible only during that place's shots (with its own `world.sky` preset).
  `D.shot(t0, t1, place, subject, {size, angle, move, into, ...})` with the same options as
  film.py (sizes establishing wide full medium close ecu; angles eye low worm high top ots; moves
  dolly_in dolly_out truck_* arc_* crane_* pedestal_* tilt_* pan_* dolly_zoom track, two with `+`;
  into cut match blend whip_left whip_right dip push defocus smash (into another place a cut, match
  or smash becomes a blend); `rack`, `roll`, `yaw`, `frame`,
  `pos`/`look`; `open` on the first shot: rush drop rise reveal orbit snap none).
  Put all character posing in one `animate(t)` function (a pure function of t) and call
  `D.at(t, animate)` first thing in `frame(t)`: it poses the characters at the shot's start to frame
  the shot, then at t, and sets the camera, the visible place, the sky, the focus and the
  transition effects, so don't set the camera yourself. `D.check(duration)` returns the problems
  (log it and fix until it is empty; the last shot must end at the duration).
- `const L = await import('/reel3d/setlib.js')`: **the set library, and the first thing to reach for
  when you build a place.** Scanned objects, photographed surfaces, real house fronts, leafy trees and
  real skies in this style's bright colours (ids: `reel_helpers/set-library/SKILL.md`). `L.prop(g, id,
  [x, y, z], {ry, s, h, tint})`, `L.row(g, L.FILL.shop, [x0, y, z], w, {max})` (things along a shelf),
  `L.surface(id, {size, tint, wet, matte})` with `L.box`, `L.cyl`, `L.ground` (they lay it out at true
  scale; use these instead of a bare `BoxGeometry`), `L.building(g, {x, z, bays, floors, tint, shop,
  lit})`, `L.tree`, `L.grass`, `L.light`, `L.glow`. Things load in the background and are ready before
  frame 1. One metre is `L.U` = 1.6 units. A plain-coloured box or floor is never final.
- `kit.post({bloom: .35, threshold: .85, dof: true, aperture: .0009})` once at the start: glow, focus
  that follows the shot, and soft contact shadows. Use it in every Reel with places.
- Skies for places where lamps do the lighting: `street_night`, `lamplight` (rooms in the evening),
  `indoor_day`. Use the `sky` each builder returns; `day`, `dusk` and `sunset` show real skies outdoors.
- `const P = await import('/reel3d/places.js')`: ready toon places to dress and extend:
  `P.bedroom`, `P.office`, `P.shop`, `P.street`, `P.park` (each fills a place group and returns
  `{stage, sky}`; a Buddy stands at `stage` with its centre 1.45 above it). `P.room`, `P.curtain` build any other
  interior. Build other places the same way, and give interiors `g.userData.bounds` so the camera stays inside the walls.
- `reel3d/samples/cinematic-places/scene.js` shows the pattern.
- **Opening and retention** (the cinematography helper's "The opening" and "The retention map"):
  the first shot arrives with an opener that lands in about a second (`C.director({opener})`,
  default `rush`, a controlled crash-in; or `open:` on the first shot), the second look comes by
  ~3 s in a contrasting framing, a pattern interrupt lands in the middle (a new place, a two-size
  jump, a strong angle, a `smash` or `push` cut), and the reveal gets the tightest, stillest
  framing with `smash` on the hit. This replaces piling on flashes or shake: the PR #70 limits on
  flashes and hook pacing above still apply. `D.check` fails the same retention rules as film.py.
- **The hook with the director**: keep `world.HookFX` (above) for the opening hits; put its
  `hits` on the opener's landing, e.g. `[0, .9, 1.8]` with the default `rush` (lands at ~0.9 s).
- **Light effects**: the director adds a hit (bloom and colour pulse plus a soft streak band) on
  the opener's landing and smash cuts, a smaller one on whip and push cuts, and a warm light leak
  down the left edge during the opener; `D.flash(t, strength)` adds one on the reveal (two or three
  a Reel at most). Canvas only, never the captions, never white. `C.director({flash: .5})` calmer,
  `flash: 0` off; `streak`/`leak` take 'r,g,b' colours.

## Watch it like a viewer (the critic pass, required)

When the stills look right, run `python reels3d.py review <folder>/scene.js`. It writes
`<folder>/review/hook.jpg` (the first 3 s every 0.2 s) and `<folder>/review/film.jpg` (the whole
Reel every 0.5 s), both time-stamped. Look at them next to the reference sheets and be a harsh
critic. Write `<folder>/critique.md` with a score out of 10 and one line of evidence for each:

1. **Hook (must be 9+)**: is something moving at 0.0 s and 0.2 s, with about 3 hits in the first
   2.5 s of hook.jpg (slam, landing, punch-in, rays, coins, countdown, rewind)? Could a viewer
   read and understand the hook line on its own? It must sit unchanged and uncovered for 2 s or
   more, with at most one white flash. Too busy (white-washed frames, coins over the text, a new
   text every 0.5 s) is a fail just like too calm is.
2. **Personality**: does the character's face change at least every 3 s and match the story? Is
   there a rival, crowd or costume? Is there a joke or a turn?
3. **Motion and pacing**: in film.jpg, do any two neighbouring frames (0.5 s apart) look the same?
   Any gap over 3 s with no new thing (cut, reveal, reaction)? Those are dead spots.
   But also check the other way: after the first ~2.5 s, is any caption on screen for less than 2 s,
   or do beats come faster than every 2 s? That is too fast to read; slow it down a touch.
4. **Readability**: every text line big, short, high contrast, inside the safe zone, never over a
   face, never cut off.
5. **Story and payoff**: does the number or reveal land at 60-80% with confetti or a slam? Does
   the end invite a comment (a two-option choice) and loop back to the start?
6. **Polish vs the references**: framing, lighting, depth, nothing clipping or floating.
7. **Film**: 2+ genuinely different places that follow the story? Wide, medium and close mixed, no two neighbouring shots alike, every move smooth and motivated, `D.check` empty?
8. **One idea**: could a viewer say the whole Reel in one sentence? Is there no step list, at most 30 on-screen lines, and one big ₹ reveal?

Fix the lowest scores, run `review` again, and update `critique.md`. Stop only when the hook is 9+
and every other score is 8 or more (or after 3 rounds, keeping the best version).

## Before you finish

- Watch the sheet with fresh eyes: would you stop scrolling for frame 1? Is any frame dull, cluttered
  or unreadable? Does every number add up? Is anything cut off by the edges or Instagram's buttons?
- The stills command shows no errors.
- `meta.json` lists **all** on-screen text (it goes through a compliance check, and anything
  missing from it is a failure).
