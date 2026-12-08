# Critique: "Split equally?" (Cinematic Real, relatable skit)

## Story test (words only, as a stranger who has never seen RXT)
Read in order: "6 dishes for him. Dal for me." / "My dal: ₹200." / "The bill: ₹1,200." / "Him: Split equally?" / "₹600 each." / "₹400 extra. For dal." / "Next dinner: Separate bills before ordering." / "I pay ₹200." / "₹4,800 saved: ₹400 × 12 dinners" / "Tag that friend."

1. Gold sits down to dinner with his friend ("him") who has ordered six dishes, while Gold has only a dal (hook: two plates of food, one tiny bowl),
2. SO we learn Gold's dal costs ₹200 (what he planned to pay), BUT
3. the bill for the table comes to ₹1,200, SO
4. the friend ("Him:") says "Split equally?", BUT
5. equal means ₹600 each (₹1,200 / 2, asserted in code), SO Gold pays ₹400 extra for his dal (₹600 - ₹200), BUT
6. "Next dinner:" Gold says "Separate bills before ordering", SO now both have one dal and Gold pays only his own ₹200, SO
7. the ₹400 he keeps, times 12 dinners, is ₹4,800 (plain saving, computed in code), SO the closing question: tag the friend who always says "split equally".

Checks:
- Every link is a "so" or a "but". No "and then".
- Each beat follows from the last. The turn is a money choice Gold makes (one sentence before ordering), and the payoff is its result.
- Every name and number is introduced before it is used: "him" is in the hook and speaks under a "Him:" label, ₹200 comes before ₹1,200, ₹600 and ₹400, and ₹400 is shown before it is multiplied to ₹4,800. "12 dinners" is shown on screen as the assumption.
- The ending answers the hook. The hook is who pays for six dishes versus a dal, and the payoff is "I pay ₹200".
- Nothing new in the payoff: same table, same two friends, same dal. The only thing new is the multiplication of a number already shown.
- Rules: educational, hypothetical amounts, no brands, no returns or growth claims, no fear. The 12 dinners is labelled on screen. 19 lines of text, under the 30 cap.
- Time jump is clear: "Next dinner:" plus a dip to black that also swaps Silver's six dishes for one dal.

## Scores (looked at stills 1, 20, 100-215, 300, 360, 406, 424, 440, 520, 580, 600, 660, 700, 708)
- **Hook 9/10.** Frame 1 already has the text, both friends and the table. Silver is grinning over six dishes and Gold is flat-faced over one bowl, so the joke reads before the words do. "Dal for me." slams in at 0.63 s. The tube light flickers on over the first 20 frames.
- **Story 9/10.** A chain of consequences that a stranger could retell in one breath ("he ordered six dishes, they split equally, he paid ₹400 extra, next time he asked for separate bills first").
- **Personality 8/10.** Gold goes bored, determined, shocked, worried, sad, smug, grin, wink. Silver goes grin, wink, smug, shocked, worried. The expressions carry the comedy. There is no dialogue audio, so Silver's line is on text with a "Him:" label.
- **Motion and pacing 8/10.** A new beat every 2.0 to 2.4 s: a text slam, a mood change, the bill tray sliding in, the dip. A slow push-in and drift hold the shot, and there is one dip to black instead of a cut. There is no still gap over 3 s. The camera ends on the frame-1 pose and the last frames dip to black, so the loop restarts with the lamp clicking on.
- **Readability 8/10.** White Poppins with a drop shadow over a dark green wall, gold for the money word. All text is between y 0.12 and 0.45 and clear of the faces. The CTA is two label lines. The `--check` run passes the text safe-area and side-margin numbers on frames 1, 300 and 700.
- **Payoff 8/10.** "I pay ₹200." with Gold holding a coin, then "₹4,800" in gold with its maths under it, then the tag question. Each holds 2 to 2.7 s.
- **Polish 8/10.** The set has tile grout, damp-stained plaster, a barred window onto a night street, pendant bulbs, steel katoris and a steel bill tray with saunf, with the foreground jug soft and the buddies sharp. It is still a stylised film look rather than photoreal: the buddy discs are flat-lit and the wall is simple. Speed is 30 to 33 s a frame (motion blur off, 10 samples, 4 bounces), inside the 35 s budget.
- **One idea 9/10.** Only "ask for separate bills before you order". There is no counter, no comparison of two same-salary friends and no guess-the-number.

## Visual self-check
- [x] Frame 1 reads as a thumbnail: buddies, place and hook all visible.
- [x] Real materials (glazed tile, plaster, oilcloth, steel, wet-looking floor) and motivated light (two pendants, a tube light, a window, a cool rim), with a third or more of the frame in soft shadow.
- [x] Depth: soft foreground jug and glasses, sharp buddies, soft background.
- [x] Buddies off-centre in the lower-middle of the frame, faces lit and readable.
- [x] Strings match `meta.json` exactly, with ₹ and Indian grouping asserted in code.
- [x] Nothing important is cropped, and no text sits on a face.
- [x] No brand, logo, readable sign or real person. The menu board has unreadable scribble lines only.
- [ ] `--check` FAILs only on the intentional black frame (411, the dip for "Next dinner"). The frames that matter (1, 300, 700) all PASS.

## Rounds
Round 1 fixed an over-bright flat set, framing that cropped the dishes, a solid frame blocking the window, chairs poking over the buddies' heads, a fan blob in the text zone, and a CTA that was too small. Round 2 fixed the over-saturated window, the foreground slab, the tray size and render speed (40 s down to about 31 s a frame).
