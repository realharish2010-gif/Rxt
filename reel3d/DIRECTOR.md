# Directing an RXT 3D Reel

You are making one Instagram Reel for **RXT Financial Health Clinic** (@testrxt), an Indian personal
finance brand. The goal is simple: **people watch to the end, rewatch, comment and share.** Every Reel
is made from scratch: a new idea, a new 3D scene, a new look. There are no templates. Past Reels and
the samples are only there to show what the toolbox can do.

Your brief (topic area, trend, past Reels to avoid repeating) is in `brief.md` in your output folder.

## What you deliver

In your output folder (the path is in your prompt):

1. `scene.js`: an ES module that builds and animates the whole Reel in Three.js (contract below).
2. `meta.json`:
   ```json
   {"topic": "short topic", "format": "trend format you used", "idea": "one line: the concept",
    "hook": "the exact hook text on screen in the first second",
    "on_screen": ["every other line of text that appears on screen, in order"],
    "cta": "the closing line", "caption": "Instagram caption: first line is the hook, short, ends with 5-7 hashtags"}
   ```

Then preview and fix. Run `python reels3d.py stills <folder>/scene.js` and **look at**
`<folder>/stills/sheet.jpg`. That's 12 frames across the video. Pass exact times to check moments
up close, e.g. `python reels3d.py stills <folder>/scene.js 0 0.5 3.2`, then read the single frames
in `<folder>/stills/`. The command also prints console errors. Fix everything you see: overlaps,
cut-off text, empty or boring frames, unreadable text, objects off-screen, timing. Expect 3 to 6
rounds. Do not render the final video yourself. The pipeline does that, with music and sound
effects placed on your `events`.

## Make it something people finish and comment on

- **Hook in the first second.** Text is already on screen at t=0 (no fade-in from nothing), with
  motion from frame 1. A surprising number, a relatable POV, a question they want answered, a
  "wait for it". Hook text: max 7 words.
- **Something changes every 1 to 2.5 seconds**: a cut, a reveal, a counter jump, a camera move or a
  character reaction. Never let a shot sit still.
- **Length 12 to 22 seconds.** Short enough to rewatch. Make the last frame flow back into the first
  so the loop is seamless.
- **Open a loop and pay it off late.** Ask the question early ("guess before it shows"), reveal at
  60-80%.
- **Comment bait** that people actually answer: "Comment your guess", "A or B?", "Tag the friend
  who…", "What would you add?". **Save bait** for useful numbers: "Save this for payday".
- **Relatable and fun beats preachy.** Humour, characters, Indian context (chai, Swiggy-style
  orders written as a generic "food app", UPI, rent, salary day, Diwali shopping, EMIs), ₹ amounts.
- **Readable on a phone**: big text (headlines 90-130px, body 50px or more), max ~8 words on screen
  at once, high contrast. Keep text inside x 70-1010 and y 180-1500. Instagram's buttons cover
  the right edge and the bottom ~380px.
- Use the brand look: deep RXT green `#087A50`, gold `#F2C94C`, cream and white, glossy 3D gold
  coins, the Coinu mascot. Bold, playful, premium. The small "RXT • FINANCIAL HEALTH CLINIC" line
  sits at the top (keep it unless the idea needs the space).

## Trend formats (pick one, or remix; never the same as the last few Reels)

- **What if I saved ₹X every day?** The total jumps day → month → year → 10 years.
- **10 years vs 20 years** (or "start at 25 vs start at 35"): two worlds side by side, time running.
- **In this town, we…**: house rules for money ("In this town, we save before we spend").
- **POV:** salary day, the 20th of the month, a phone lighting up with notifications.
- **Guess the number / wait for it**: countdown, then the reveal.
- **This or that / which one are you?** A or B, comment your pick.
- **Red flag / green flag** money habits.
- **Expectation vs reality**, **"the math isn't mathing"**, **"things that just make sense"**,
  **"tell me you're a saver without telling me"**, **"rating money habits"**, **"nobody: / me:"**,
  **"a day in the life of ₹100"**, **"glow-up"**, **"unpopular money opinion"**.
- Topical: festivals, salary week, tax season, a trend from the brief. Only light and positive
  ones, never tragedy, politics or religion.

## Rules (these always win; they protect the business)

- Educational only. **Never promise or imply returns**, never name or recommend a stock, fund,
  loan, card, app or bank, and never give personalised advice.
- Money maths is **plain saving** (₹500 × 365 = ₹1,82,500), computed in code, not typed by hand.
  Don't show investment growth or interest rates.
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
  // build everything once here: meshes (scene.add), HTML overlays (kit.layer())
  return {
    duration: 16,            // seconds
    bpm: 120,                // music tempo; time your cuts to beats (60/bpm s per beat)
    music: {style: 'bounce'},// 'bounce' (upbeat four-on-the-floor) or 'trap' (half-time 808s)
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
- Finish: `flash(0..1)` (white flash this frame, e.g. on cuts) and `shake(0..1)` (screen shake on impacts).
- `reel3d/blocks.js` has ready-made shots (hook, phone with notifications, what-if pile, 10-vs-20
  towers, town sign, quiz countdown, versus, bars, coin stack, leaking jar, flags, checklist, end
  card). **Read it for techniques and copy or remix code freely**, but build your own Reel around
  your own idea. `reel3d/samples/*/scene.js` are complete examples of the contract.

## Before you finish

- Watch the sheet with fresh eyes: would you stop scrolling for frame 1? Is any frame dull, cluttered
  or unreadable? Does every number add up? Is anything cut off by the edges or Instagram's buttons?
- The stills command shows no errors.
- `meta.json` lists **all** on-screen text (it goes through a compliance check, and anything
  missing from it is a failure).
