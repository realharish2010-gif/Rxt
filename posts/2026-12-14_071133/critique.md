# Critique: "POV: your money keeps vanishing." (Coin Noir, money mystery)

## Story test (words only)
Hook: "POV: your money keeps vanishing."
1. ₹499 leaves your account every 5th, SO "Who took it?"
2. The usual suspects are the food-app dinner, the sale shoes and a friend's loan, BUT the clue is "Wrong days": none of them hits on the 5th.
3. SO you stake out the phone at midnight on the 5th, BUT "Gone. Nobody tapped." The money leaves by itself.
4. SO the thief is "a gym fee that charges itself": a gym membership auto-pay (the dusty gym bag in the flat was the clue).
5. SO ₹499 × 12 months = ₹5,988 a year (computed in code, `assert inr(499 * 12) == "₹5,988"`).
6. SO "Check auto-pays monthly", BUT the real point is the question to the viewer: "What's quietly stealing from your wallet?"

- Every link is a "so" or a "but" and none is an "and then".
- Names are introduced before use: ₹499 and "every 5th" appear in the second beat, and the three suspects are named before they are cleared. "Auto-pay" is explained in the reveal line ("a gym fee that charges itself").
- Every ₹ amount: ₹499 is what leaves your account (you pay, every 5th, then named as the gym fee). ₹5,988 is that same gym fee × 12 months.
- The reveal is a thing the viewer already saw: the gym bag with a cobweb is in frame 1 and in the clue shot at 7.4 s, the towel, mat and dumbbell included.
- The ending answers the hook: "your money keeps vanishing" is answered by a named thief. Nothing new appears in the payoff, since the ₹5,988 is only 499 × 12.
- Gap: the story only says "gym fee" and never "you stopped going". The cobweb and dust show it instead. I accept this to stay inside 24 s.

## Scores
| | Score | Evidence |
|---|---|---|
| Hook | 9 | Frame 1 shows Buddy in the flat, the dusty bag and "POV: your money" in gold. The second line slams in at frame 7 and the hook holds 2 s. A POV hook as the brief's test asks. |
| Story | 9 | A single chain: amount and date, suspects, clue, stakeout, culprit, number, action. A stranger could retell it. |
| Personality | 8 | Buddy in a fedora: worried, determined, shocked, smug. The face is readable in every close shot. |
| Motion and pacing | 8 | 12 shots, and a new beat every 1.5 to 3 s. The coin lifts off the phone and 12 coins drop into the slot. |
| Readability | 8 | Big white text with gold key words, kept inside 12 to 62% from the top. Self-check passes: text_top 0.12, sides at least 0.14 (the first frame of a slam overshoots by design). The suspect lines hold about 1.2 to 2.1 s each, a bit short for the third. |
| Payoff | 8 | "₹499 × 12 months" and a big gold "₹5,988" appear as the narrator says the number. The twelve coins have already dropped by then. |
| Polish | 8 | Self-check PASS on frames 1, 322, 481, 600 and 720 (about 22 to 25 s a frame, mean luma 0.14 to 0.25). The roof is the darkest place, at 50% near-black, so exposure was raised to +0.8. |
| One idea | 9 | Only the stakeout of one auto-pay. 27 text lines, under the 30 limit. |

## Film (8+ to pass): 8.5
- **Places:** three genuinely different locations that follow the story. The flat is the victim's scene (a rented bedsit: plaster walls, a grilled window throwing a grid of light, string cot, kitchenette corner, laptop on a study table, dusty bag). It was rebuilt this round because the first version (brick, blinds, banker's lamp, case board) was too close to the recent detective's office place, which the brief says never to repeat. The roof is the midnight stakeout (rain, water tank, city glow). The gym is the thief's home (mirror wall, treadmills, turnstile with a coin slot). The flat returns for the lesson and the question.
- **Shot mix:** 12 shots using wide, full, medium, close, a top-down desk insert and an ecu on the slot. No two neighbours are alike, and `FILM_CHECK PASS`.
- **Moves:** every move is slow and motivated. The dolly in on the hook, an arc with rack focus to the phone, a top-down desk insert, a low rack focus to the bag, a crane down for arrival, a dolly in on the buzz, a static ecu on the slot, an arc on the number, then the dolly in that loops. Transitions: dips into the roof and back home, hard cuts elsewhere.
- **Continuity:** `hero()` builds the identical detective (fedora, phone) in every place, and the last frame matches the first. The loop works: frame 720 is the same framing as frame 1.
- **Text readability:** nothing busy sits behind the text, and faces sit below it.

## Round 4 fixes
- `scene.py` had a syntax error (two statements on one line in the roof coin code); fixed.
- Rebuilt the flat (see Film above). Stills checked on frames 1, 190, 235, 720.
- Coin-slot shot (frames 405 to 425): the gold word "itself." sat on the gold coin and the turnstile; the camera now frames the slot lower, so the text is clear.
- Suspect props are scaled up 1.4x for the top-down shot, and the bag's light is stronger.
- `FILM_CHECK PASS` still holds. Frames take about 26 to 28 s.

## Known weak spots (kept after round 4)
- The three suspect props (food box, shoe box, loan note and coins) are simple shapes and read as boxes from above. The on-screen words and the voice name them, so the story still works, but they are not iconic.
- Frame 235 (clue shot): the bag is at the left edge and still dark; it is clear in frame 1 and frame 720, so the clue is planted twice.
- Frames 1, 190, 235, 405, 425 and 720 were re-rendered after the flat rebuild. Frames 277, 322, 361, 481 and 560 are from the same scene code and were re-rendered in the same run, with no change to those places.
- The roof's lamp half-blows Buddy's face in a few frames. The mood stays readable.
