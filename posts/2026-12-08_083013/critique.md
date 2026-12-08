# Critique: "Roast my spending" (Retro 90s TV)

## Story test (words alone: hook + on_screen, in order)
Hook: "Why is he broke by the 20th?" (Buddy, the gold coin, is the "he": the voice says "Buddy" in the first line.)

1. Buddy is broke by the 20th and wants to know why, **SO** the TV roast show reads out what he pays for.
2. **SO** first up is "His café coffee: 4 coffees × ₹400 a month = ₹1,600", **BUT** the gym is worse, "His gym membership ₹1,500 a month. Visits: 0",
3. **SO** the third thing, "His 3 streaming apps: 3 × ₹200 a month = ₹600", piles on, **SO** "All three together: ₹3,700 a month. There it went." (answers the hook: this is where his money went).
4. **BUT** Buddy likes his coffee, **SO** "Coffee stays. Gym + 2 apps go.", **SO** "₹1,900 saved every salary day",
5. **SO** "A year later: ₹22,800" (₹1,900 × 12 months, saved), **BUT** the show isn't over: "What would you get roasted for?", then "Follow RXT for better financial health".

Checks:
- Every link is a "so" or a "but" (no "and then"). The roast items are not random: each one is a thing that adds into the ₹3,700, which is the answer to the hook.
- Introduced before used: "he" is Buddy in the first spoken line; the ₹ amounts each come with their thing in the same moment (coffee, gym, streaming apps), "His" says who pays, "a month" says how often.
- The reveal (₹3,700) is the sum of the three things shown, named in words ("All three together"). The glow-up uses the same three things (coffee stays, gym + 2 apps go); ₹1,900 = ₹1,500 + 2 × ₹200 and ₹22,800 = ₹1,900 × 12, both on screen. Nothing new appears in the payoff.
- The money point is a choice Buddy makes (cancel what he never uses, keep what he loves), not a bolted-on lesson.
- Time jump is on screen ("A year later").
- Money maths is asserted in `scene.py` with `typography.inr` (₹1,600 / ₹1,500 / ₹600 / ₹3,700 / ₹1,900 / ₹22,800). Plain saving only, no growth rate, so no disclaimer is needed. No brands, products, stocks or advice; "café coffee", "gym", "streaming apps" are generic.
- Roast is friendly: jokes about the habit ("warm milk, big ego", "Visits? Zero"), never about money trouble.
- 29 lines of on-screen text (limit 30). Voice is 22.4 s of speech in a 24 s Reel; no line overlaps, amounts spoken match the screen.

## Scores (stills sheet, stranger scrolling past)
| | score | evidence |
|---|---|---|
| Hook | 9 | Frame 1: Buddy worried in the hot seat, big "Why is he / broke by / the 20th?" slammed in over the first 0.4 s, coins flying past the lens, PLAY sign blinking; text holds 2 s before the first roast. |
| Story | 9 | Every beat follows from the last; total answers the hook; the glow-up reuses the roasted items; a stranger could retell it as "guy broke by the 20th, TV roast finds coffee + gym + apps = ₹3,700, he cancels the unused, saves ₹22,800". |
| Personality | 9 | Buddy's face changes with every beat (worried, grin, worried, shocked, sad, determined, happy, shades-on cheer, wink); silver host points, smirks and cheers. |
| Motion and pacing | 8 | A new beat every ~3 s (prop pops in with a bounce, hero number slams, camera push/pull, punch + tracking glitch on the total, confetti + shades on the glow-up); camera returns to its frame-1 pose for the loop. |
| Readability | 8 | Big white/gold type through the CRT pass; small detail lines sit on a dark plate so they read over the chair; text stays in y 0.12 to 0.42, clear of Buddy's face. |
| Payoff | 8 | ₹22,800 in huge gold with confetti, Buddy in shades, sound `cash` + `boom` on it; the last 2 s ask the roast question and the follow CTA. |
| Polish | 8 | Dense studio (truss, par cans, velvet chair with tufting, bulb arches, curtain, hot-seat riser, lectern, floor pools), scanlines/fringing/grain/PLAY all visible. Check at frames 1, 600, 720 passed (before that, 150/345/529 also PASS). ~25-29 s a frame. |
| One idea | 9 | One character, one want ("where does my money go?"), one point (stop paying for what you don't use). |

## What I fixed in the rounds
1. Round 1: host hidden behind the lectern, pedestal prop cropped at the frame edge, small lines hard to read on the chair. Fix: host on a riser at 0.85 scale with a lower lectern and its own light, camera pulled back, pedestal moved in, dark plates behind the small lines, darker chair.
2. Round 2: the streaming-apps prop was too wide and collided with Buddy. Fix: a narrow stack of three tiles on the pedestal.
3. Round 3: frame-1 hook text sat above the safe zone (text_top 0.108, FAIL). Fix: hook, question and CTA lines moved down; all checks PASS.

Hook 9, story 9, everything else 8 or more: passes.
