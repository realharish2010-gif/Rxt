# Critique: "₹3,000 vs ₹9,000 a month. Who wins?" (Meera vs Arjun, part 2 of Aarav vs Rohan)

Watched `review/hook.jpg` and `review/film.jpg` next to `reel3d/reference/10-vs-25-years-*`, `100-a-day-*` and `in-this-town-*`.

| # | Area | Score | Evidence |
|---|------|-------|----------|
| 1 | Hook | 9 | Hook text is on screen at 0.0 s and doesn't change until 4.4 s. It has a dark outline over the deep blue sky. Rays spin and coins burst past the lens low on the frame (under the text) from frame 1. Three hits about 0.9 s apart: a light flash at 0.0, Meera sprints in and skids to a stop with a ring at 0.9, Arjun does the same at 1.8. Only one flash. Nothing crosses the hook line (round 3 fixed a drop-in that passed through it). |
| 2 | Personality | 9 | Meera has a green sweatband and a ponytail. Arjun has a backwards cap and is on his phone ("Later, bro 😎"), then visibly bored and sleepy. Faces change at least every 2-3 s: Meera goes determined → happy → wink → grin → shocked at ₹1 crore → smug as her shades drop → wink. Arjun goes smug → wink → bored → sleepy → determined at 35 (phone swapped for a coin) → grin ("surely…") → worried → shocked → sad. |
| 3 | Motion and pacing | 8 | Something new every 2-3 s: name tags (2.8 / 3.5), GO! (4.4), race start (5.0), bubble (6.0), Arjun starts (8.76), sky turns to sunset (11.2), ₹50 LAKH (11.9), ₹1 CRORE with confetti (13.6), reveal (16.0), whip to the end card (18.8), CTA (19.6), follow line (20.8), jump into the loop (22.0). Captions stay up 2.3-3.5 s. The reveal hold now orbits and pushes in so its frames differ. A little weaker: 5.5-8.5 s is the same two-shot with only the counters, the coin drops and the bubble moving. |
| 4 | Readability | 8 | Captions are 70 px with a navy outline, the counters sit on a dark panel, and the disclaimer has its own backing. All text sits inside x 70-1010 and y 180-1500; the reveal tag was moved in from the right edge. Weak spots: the "put in ₹…" sub-lines in the counter panel are small (26 px, secondary), and the GO! and "Start small" slams overshoot the frame edges for about 2 frames as they scale in. |
| 5 | Story and payoff | 9 | The open loop "Who wins?" starts at 0 s. The payoff lands at 16.0 s (70%) with a flash, shake, confetti, a "₹2.77 CRORE" slam and Meera's shades dropping. The comment choice is "Comment MEERA or ARJUN". The loop works: Meera jumps off her tower, a whip cut lands on the empty start line, and they sprint in again at t=0. |
| 6 | Polish vs references | 8 | It has its own world: a sunny athletics track with lanes, a chequered finish arch and stands full of cheering people, and the sky goes from morning to sunset as they age. Dark panels keep the HUD clean. Characters are lit and grounded with shadows. Weaker than the references: at the reveal the characters are small (as in 10-vs-25 at the same moment), and the crowd texture is busy behind the mid-race shots. |
| 7 | One idea | 9 | One sentence: "Meera saved ₹3,000 a month from 22, Arjun saved ₹9,000 from 35, and Meera still ends ₹1.08 crore ahead with half the money." No steps. 22 lines in meta "on_screen" (30 max). One big ₹ reveal. All numbers come from code: monthly deposits at an assumed 12% a year compounded monthly. The disclaimer is on screen whenever growth numbers show. |

## Fixes made across the rounds
1. The washed-out pale look made the text unreadable. Added custom deep skies, a darker track, lower exposure, a dark panel behind the counters, outlined captions and a backed disclaimer.
2. Meera was cut off at the frame edge in the hook. Pulled the camera back and moved the lanes in.
3. The hook drop-in passed through the hook text. The characters now sprint in from the sides with a hop and land with a skid.
4. The tower's falling deposit coin crossed the characters' faces. It now drops behind them.
5. The ₹50 LAKH tag sat off-frame or on the caption. Both milestone tags are now above Meera's head.
6. Race framing is now automatic: Meera's head stays near 820 px and Arjun's above the caption band, and the camera blends in from the hook.
7. The reveal tag was off the right edge and over the caption. Moved and shortened it. The reveal hold now orbits and pushes in.
