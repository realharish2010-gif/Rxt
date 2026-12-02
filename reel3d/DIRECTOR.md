# Directing an RXT 3D Reel

You are making one Instagram Reel for **RXT Financial Health Clinic** (@testrxt), an Indian personal
finance brand. The goal is simple: **people watch to the end, rewatch, comment and share.** Every Reel
is made from scratch: a new idea, a new 3D scene, a new look. There are no templates. Past Reels and
the samples are only there to show what the toolbox can do.

Your brief (topic area, trend, past Reels to avoid repeating) is in `brief.md` in your output folder.

**Before you plan, open `reel3d/reference/NOTES.md` and look at every image in `reel3d/reference/`.**
Those are the Reels the owner loved. They are the quality bar: yours must be at least that
lively, with a different idea.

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

   **Caption**, like our winners: the first line is the hook as a question with a named choice
   to comment ("Aarav stopped at 35. Rohan invested 2.5x more. Guess who won? 👀 Comment AARAV
   or ROHAN 👇"), then 1-3 short lines (the disclaimer if growth is shown), then **3 to 5
   hashtags**. No step-by-step lists in the caption either.

Then preview and fix. Run `python reels3d.py stills <folder>/scene.js` and **look at**
`<folder>/stills/sheet.jpg`. That's 12 frames across the video. Pass exact times to check moments
up close, e.g. `python reels3d.py stills <folder>/scene.js 0 0.5 3.2`, then read the single frames
in `<folder>/stills/`. The command also prints console errors. Fix everything you see: overlaps,
cut-off text, empty or boring frames, unreadable text, objects off-screen, timing. Expect 3 to 6
rounds. Do not render the final video yourself. The pipeline does that, with music and sound
effects placed on your `events`.

## Make it something people finish and comment on

### What our winners did (read first)

Our account is small, so Instagram shows each Reel to ~100-200 strangers first and only pushes the
ones they watch to the end, replay and share. Two Reels broke out (about 1,500+ views each, the rest
~150): **"₹100 a day… until year 20"** (₹100 a day becomes ~₹1 crore) and **"Aarav vs Rohan, guess
who won"** (10 vs 25 years, ₹2.3 crore). Both are in `reel3d/reference/`. What they share:

- **One idea.** One comparison (two friends, two choices) or one small daily amount. No step lists.
- **One giant ₹ reveal** at the end that makes people say "wait, what?" (lakhs or crores, honestly
  computed, plain saving or a labelled assumed rate). Small numbers like ₹1,500 don't travel.
- **One question** asked early and answered late ("would you have guessed?", "who won?").
- A comment choice with names or letters ("Comment AARAV or ROHAN").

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
  little slower, never slow: a new beat (cut, reveal, counter jump, reaction) every 2 to 3 s, and
  every caption line stays readable on screen for at least 2 s (about 1 s plus 0.3 s per word)
  before the next replaces it. The big reveal and the end card each hold about 2.5 to 3 s. Between
  beats keep gentle motion (camera drift, idle bob, gems, counters ticking): calmer, never still.
- **Length 14 to 24 seconds.** Short enough to rewatch. Make the last frame flow back into the first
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
- Use the brand look: RXT green, gold coins, white and gold text. Bold, playful, premium. The small
  "RXT • FINANCIAL HEALTH CLINIC" line sits at the top (keep it unless the idea needs the space).

## The RXT house style: personality first (read this twice)

The Reels people loved ("₹100 a day", "10 vs 25 years", "In this town…") were not slideshows of
numbers. They were **little stories with a character**. Copy the *approach*, never the scenes:

- **A protagonist with feelings.** Build the Reel around one character (`world.Buddy`, the gold coin
  buddy) whose face changes with the story: bored at "years 1-10: kinda boring", worried, then
  shocked, then smug with sunglasses dropping on at the payoff. Give it a costume that fits the idea
  (red beanie, shades, a coin in hand). Change its mood at least every 3 seconds. Eyes follow the
  action (`look`). It blinks, bobs, squashes on landings, cheers, walks.
- **A rival or a crowd for contrast.** A silver buddy who starts late, sleeps (`sleepy` + `zzz`)
  or spends; a town of blocky people partying ("new phones. new shoes. EMI on EMI.") while our hero
  quietly stacks. Contrast is the story. Name them (Aarav vs Rohan) and give both a live counter.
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
- **One thing visibly grows** in sync with a live counter: a coin tower (`world.Tower`) climbing
  with coins dropping on top, the counter at the top ("YEAR 14 · ₹15,19,109 · you've put in
  ₹5,47,500") and milestone pills popping ("₹10 LAKH", "₹1 CRORE"). The hero rides the tower.
- **Captions that tell the story in the hero's voice**, one short line at a time at the bottom,
  with ONE word highlighted: "Years 1-10: kinda **boring**." → "Then it starts **moving**…" →
  "Then it gets **ridiculous**." Tension lines like "Surely he wins… right?" before a twist.
- **Punchline + comment bait as a choice**: "Are you partying… or stacking? Comment PARTY or
  STACK", "Comment AARAV or ROHAN". End on the hero's smug face so the loop restarts nicely.
- **Juice on every beat**: confetti bursts on milestones (`world.Confetti`), squash on landings,
  pop-in springs on every label, speech bubbles from side characters ("bro… can I borrow ₹500?"),
  tilted tags ("EMI OVERDUE"), a sound event on every visual hit.

`reel3d/world.js` has all of these pieces. `reel3d/samples/same-salary/scene.js` shows them working
together (study it, then make something different). `reel3d/toons.js` adds a 2D cartoon layer
(SVG piggy bank, price tags, TVs, marker-swipe captions, whip transitions) you can mix in.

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

### Core mechanics (Harish's picks, 2026-12-01: build every Reel on at least two)

- **A live ₹ counter** on screen that keeps moving with the story (his best Reel so far used one).
- **An open loop**: ask the question in the first seconds ("who's richer?", "guess before it
  shows") and pay it off only at 60-80%.
- **A loop ending**: the last shot flows back into the first so the Reel replays seamlessly.
- **Two friends compared**: same salary or same start, different choices, side by side.
- **Guess the number**: freeze on "comment your guess", then reveal.

### Idea bank (86 ideas, numbered; the brief names the one to build)

The brief tells you which idea to build this time (or that it is a sequel of a winning Reel). Build
that idea; the pipeline rotates through the bank so nothing repeats too soon. These are concepts, not
scripts: make it your own, keep the house style and the Rules.
Growth is always an illustration at a clearly labelled ASSUMED rate with the disclaimer, never a
real index, fund or stock (so "Nifty since 2020" becomes "at an assumed 12% a year").

#### A list: big-number ideas (used about 3 Reels in 4)

These are the shape of our two best Reels so far: one simple comparison, one giant ₹ reveal.

1. Same salary, 10 years later: two live counters race; the loser's counter crashes at the end.
2. Same salary, different city: a Bangalore friend vs an Indore friend; guess who's richer, then reveal.
3. Same salary, part 2, the comeback: the broke friend starts saving; "can he catch up?" answered at the end.
4. Same salary, one EMI difference: one phone EMI, and the gap grows month by month.
5. ₹500 a day vs ₹50 a day: both counters; the twist is how close ₹50 gets after 20 years.
6. Guess what ₹500 a day becomes: freeze on "comment your guess", then the reveal.
7. Skip one thing a day (chai, food delivery, a cab): each skip adds to the counter; loops back to the first skip.
8. ₹500 a day from age 18 vs 28: two friends; the 10-year delay gap shows at the end.
9. In this town, everybody gets a bonus and spends it all, except me: my counter keeps going after theirs hit zero.
12. In this town, everyone retires at 60, except me at 45: guess how much it takes.
13. Two brothers, same pocket money: one buys a console, one invests; counters run for 15 years.
14. Your coffee has a price tag of ₹8 lakh: guess, then the 20-year cost of a daily café habit.
15. I asked 3 people how much they need to retire: each guesses, the real number beats all three.
17. Rich at 25 vs rich at 45: compare when they started, not how much they earn.
18. The ₹1 challenge: double ₹1 every day; guess the day it hits ₹1 crore, then the counter explodes.
21. She earns half, but she's richer: open loop, revealed at the end.
22. If you'd invested your food-delivery money since 2020 (at an assumed rate): guess, then a live counter reveal.
23. The ₹100 note's journey: one note spent vs one invested; loops back to the same note.
25. Twins, one decision at 22: one buys a car on EMI, one buys a used bike and invests the difference; counters race to 32.
27. The ₹10 lakh wedding vs the ₹2 lakh wedding: two friends, same love, different counters 10 years later.
32. Nobody: / me at 25 checking compound interest: a calm character watching a counter speed up.
34. ₹1 lakh bonus, three choices: spend it, save it, split it; three counters, guess the winner after 10 years.
36. Grandma's piggy bank vs a monthly SIP at an assumed rate: same ₹, different jars, 15 years.
37. One coffee a day vs one SIP a day: same ₹150, side by side; guess the 20-year gap.
40. Guess the age: a character becomes a crorepati in the illustration; guess the age they started.
43. Price tag on time: every year you wait to start costs ₹X at an assumed rate; a counter per year of delay.
47. A day in the life of ₹500: spent once, or growing for 10 years; loops back to the same note.
49. My future self calls me: a phone call from age 45 with a counter that changes as I change one habit.
53. 52-week challenge: save ₹100 more each week; guess the year-end total before the counter shows it.
56. Start with ₹1,000 a month at 22 vs ₹5,000 at 35 (assumed rate): guess who's ahead at 50.
63. The ₹5 per day habit nobody notices: tiny counter, huge 20-year illustration; guess first.
65. Inflation monster: the ₹100 note shrinks every year on screen; the saver's jar keeps growing at an assumed rate.
70. The friend who always says "YOLO": counters at 25, 30 and 35; ends with "YOLO, but with a plan".
73. The ₹2,000 note trick: one note invested every month at an assumed rate; a 10-year stack grows like a tower.
74. Comment your number: the minimum you'd save every month; the end card shows what each choice becomes.
75. Guess the salary: three friends show their savings at 40; guess who earned the most, and the twist is the lowest earner is richest.
76. ₹1 crore speedrun: three characters race to ₹1 crore saving ₹5k, ₹10k or ₹20k a month (assumed rate); guess the years for each, then reveal.
77. Your first salary, forever: save just one month's salary every year until 50; the stack grows to a giant number.
78. The cost of "I'll start next year": a counter drops each time the character says it; the final gap is lakhs.
79. Same ₹50 lakh, two lives: a big wedding plus car loans vs a calm future; 20 years later, "who's smiling?"
80. Chai math: ₹20 a day for 40 years, plain saving vs an assumed rate; "comment the total before it shows".
81. Twins born on the same day: one starts saving at 21, one at 31, both stop at 60; guess the gap.
82. Your food-app habit, really: one weekly order over 10 years, then the reveal.
83. Mom's ₹500 vs my ₹5,000: mom saved ₹500 a month from 1995 at an assumed rate, I start ₹5,000 today; who's ahead by 2045?
84. Stop scrolling, guess this number: the screen freezes on a giant blurred ₹ figure that unblurs at the end.
85. Raise day: one friend spends the whole raise, one saves half; the 10-year gap is bigger than the raise itself.
86. The ₹10 a day challenge: "tag the friend who can't even do this"; a tiny daily amount grows to a big 30-year number.

#### B list: smaller everyday ideas (used about 1 Reel in 4, for variety)

Still keep them to one idea and end on the biggest honest number the idea allows (a year's or ten
years' total beats a month's).

10. In this town, Diwali sale day: everyone's cart vs my counter; loops back to the sale banner.
11. In this town, nobody checks their UPI history: open loop, "except me, and here's what I found".
16. Every time you swipe, this counter goes down: a day of spending drains it; the alarm clock restarts the day.
19. Two roommates, one rent: one splits everything, one always pays "for now"; who's broke by month 6?
20. What your salary actually buys: ₹30,000 eaten by rent, food, EMI, subscriptions on a live counter; the twist is what's left to save.
24. Credit card minimum due: the debt counter climbs while the "minimum" stays tiny; horror-film vibe.
26. Salary day speedrun: the money is gone in 4 days; a stopwatch counter, then "any% savings" replay where 20% is moved first.
28. Guess my emergency fund: three characters guess how many months they'd survive with no salary; reveal each one.
29. Rate my money habits: a judge character scores habits 1-10 with a live score counter; the last one surprises.
30. The 20th of the month: two friends' wallets on day 1 vs day 20; one is still smiling, guess why.
31. Old me vs new me: the same character, before and after a budget; counters split screen.
33. Small leaks, big ship: subscriptions as tiny leaks in a boat; the counter shows the yearly total; fix one at a time.
35. The raise trap: a 10% raise, and spending rises 12%; the gap counter goes negative; the fix in one line.
38. The bill-splitting friend: the one who "will pay later"; an IOU counter climbs all year.
39. Festival season survival: Diwali to New Year spending vs a savings counter that refuses to drop.
41. The first salary: two freshers, one rule each; the counters 5 years later.
42. Expectation vs reality: "I'll save what's left" vs "I save first"; two counters, end of the year.
44. Lifestyle creep in 5 salary hikes: the house, the phone and the car grow each hike while savings stay flat; then the fix.
45. Three jars: needs, wants, savings; coins rain into the jars on salary day; guess which overflows.
46. The 50/30/20 rule in 15 seconds: one salary splits into three moving counters.
48. Red flag, green flag money habits: rapid flags with a habit score counter.
50. Two neighbours, same house: one rents and invests, one buys with a stretch EMI; illustration only, no advice.
51. Who spent more this month? Two roommates' expense counters; the twist is the cheaper-looking one.
52. The ₹0 balance club vs the 6-month buffer club: a crowd scene, then one surprise bill.
54. Cashback trap: "saved ₹50" by spending ₹2,000; a dual counter shows saved vs spent.
55. The no-spend weekend: a counter of what stayed in the account; friends' FOMO bubbles.
57. The loan for a holiday: the trip lasts 5 days and the EMI counter lasts 12 months.
58. Money mood ring: the character's mood follows the account balance through a month.
59. If your wallet could talk: it gives a sarcastic commentary on each purchase while the counter drops.
60. The one-ingredient rule: cook once a week, and the food counter vs the delivery counter after a year.
61. Level up your money: a game HUD with XP for habits; level 1 to level 10 savings.
62. Two gamers, same allowance: one buys every skin, one levels up savings; the end-of-year leaderboard.
64. Before you buy: the 24-hour rule; a counter of things not bought because of it.
66. Your salary in coins: ₹40,000 as a coin pile, and watch where each coin goes.
67. Interview: "how much should you save?" three answers, one simple rule wins.
68. The sale that wasn't: 70% off on things you didn't need; a counter of real savings is ₹0.
69. Monthly reset: day 1 vs day 30 of a budget; a split counter with a satisfying finish.
71. Guess the subscription total: show five apps, guess the yearly cost, then the reveal.
72. Two sisters, one goal (a trip in 1 year): one saves monthly, one hopes; the counters at month 12.

## Rules (these always win; they protect the business)

- Educational only. **Never promise or imply returns**, never name or recommend a stock, fund,
  loan, card, app or bank, and never give personalised advice.
- Money maths is computed in code, never typed by hand. **Plain saving** (₹500 × 365 = ₹1,82,500)
  always works. **Growth at an assumed rate is allowed** when the story needs it (10 vs 25 years,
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
   Any gap over 3 s with no new thing (cut, reveal, counter jump, reaction)? Those are dead spots.
   But also check the other way: after the first ~2.5 s, is any caption on screen for less than 2 s,
   or do beats come faster than every 2 s? That is too fast to read; slow it down a touch.
4. **Readability**: every text line big, short, high contrast, inside the safe zone, never over a
   face, never cut off.
5. **Story and payoff**: does the number or reveal land at 60-80% with confetti or a slam? Does
   the end invite a comment (a two-option choice) and loop back to the start?
6. **Polish vs the references**: framing, lighting, depth, nothing clipping or floating.
7. **One idea**: could a viewer say the whole Reel in one sentence ("same salary, one started at
   22, ₹X crore gap")? Is there no step list, at most 30 on-screen lines, and one big ₹ reveal?

Fix the lowest scores, run `review` again, and update `critique.md`. Stop only when the hook is 9+
and every other score is 8 or more (or after 3 rounds, keeping the best version).

## Before you finish

- Watch the sheet with fresh eyes: would you stop scrolling for frame 1? Is any frame dull, cluttered
  or unreadable? Does every number add up? Is anything cut off by the edges or Instagram's buttons?
- The stills command shows no errors.
- `meta.json` lists **all** on-screen text (it goes through a compliance check, and anything
  missing from it is a failure).
