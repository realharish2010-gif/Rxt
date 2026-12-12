# Critique: "Bua ji wants a ₹11,000 gift. Today." (Cinematic Real, desi family drama)

## Story test (words alone, as someone who has never seen RXT)
Hook: "Bua ji wants a ₹11,000 gift. Today."

1. Bua ji wants a ₹11,000 gift today, **so** the next line says whose money and what for: "From Buddy. For cousin Pinky's wedding." (Buddy pays, it is a wedding gift).
2. Buddy has to find ₹11,000 in one day, **so** he freezes (face, voice: "Buddy freezes..."), **but** then he spots "The steel dabba." (the dabba is on the table from frame 1, in the left of frame, with an RXT-green ribbon).
3. The dabba is where "Every salary day: ₹1,000 for family functions" goes, **so** "₹1,000 × 12 salary days = ₹12,000" sits in it (twelve coins drop in, one per salary day).
4. ₹12,000 is more than the gift, **so** "₹11,000 gift: paid. ₹1,000 still left." (eleven coins fly into the gift envelope, one coin stays on the table), **so** Bua ji beams.
5. Ending: "Which relative is in your family?" then "Follow RXT for better financial health."

Checks:
- Every link is a "so" or a "but", no "and then". Each beat is caused by the one before.
- Introduced before used: Bua ji, Buddy and Pinky are all named in the first two lines; "dabba" is shown (frame 1) and named before the money comes out of it.
- Every ₹ amount says what it buys and who pays: ₹11,000 = Pinky's wedding gift, from Buddy; ₹1,000 = Buddy's own saving every salary day for family functions; ₹12,000 = twelve of those; ₹1,000 left = what remains after the gift.
- The reveal (the dabba) is something the viewer already saw, and it is named in words. Nothing new appears in the payoff: the only new number, ₹12,000, is the sum of the ₹1,000 × 12 shown a second earlier. The money is computed in `scene.py` (asserts: 1,000 × 12 = ₹12,000, minus ₹11,000 = ₹1,000).
- The ending answers the hook: the ₹11,000 gift demanded "today" is paid today, calmly, from the dabba.
- Dropped for time: "everyone is watching". Only Buddy and Bua ji are on screen; the stakes come from her demand and his frozen face. The spine in `meta.json` matches this.
- Rules: educational only, no growth maths, no products, brands, real people or readable signs, plain saving only, Indian digit grouping. "Sharma ji's son" appears only as a generic idiom in the caption.

## Scores (stills sheet, as a stranger scrolling past)
| Aspect | Score | Evidence |
|---|---|---|
| Hook | 9 | Frame 1 has the place, Buddy and "BUA JI WANTS" on screen; the sun floods in over the first 0.5 s, Bua ji storms in, lines slam in at 0.0 / 0.5 / 1.0 s and the full hook then holds 1.8 s. |
| Story | 9 | See the so/but chain above; a stranger can retell it: "aunty demands a ₹11,000 gift, he calmly pays from his monthly dabba, ₹1,000 left over". |
| Personality | 9 | Worried, frozen, smug, grin, wink for Buddy; scowl, shock, beam for a silver Bua ji; a wagging pointing finger; Buddy turns from her to the dabba. |
| Motion and pacing | 8 | A new beat every 2 to 3 s: entry, crash zoom at 3.9 s, rack to the dabba, lid lifts, 12 coins drop, punch at 12.6 s, swing to Bua ji's shock, coins fly into the envelope, slow pull-back that ends on the frame-1 pose (loop). One camera, no cuts. The 3 s of the label (2.8 to 5.0 s) is the stillest stretch. |
| Readability | 8 | White Poppins with shadow on a mid-tone room; gold only on ₹ amounts and key words; all text stays inside y = 0.12 to 0.40. Small labels ("STILL LEFT", "SALARY DAYS") are on the small side. Checks pass: text margins at least 0.07, nothing blown out. |
| Payoff | 8 | Twelve coins become eleven in the envelope and one left on the table, with "PAID." slammed in and Bua ji grinning; the one-coin remainder is easy to miss on a phone. |
| Polish | 8 | Hard sun shaft with grill shadows on glossy tiles, teal curtain against butter plaster and a green dado, a dhurrie rug, brushed-steel dabba, film grade and grain. Honest gap: surfaces are cleaner than "crazy detailed" (little grime or clutter), so it reads as a stylised film set rather than a photo. |
| One idea | 9 | One idea: a small monthly "functions dabba" turns a surprise gift demand into a plan. |

## Rounds
1. First render was flat, washed out and toy-like, and the table hid Buddy. Fix: restaged (table left, two characters side by side, 34 mm lens), darker exposure, stronger sun, dark-teal curtain, terracotta tiles.
2. Labels covered Buddy's face in the crash zoom; dabba and tower were cropped at the left edge; Bua ji's close-up was huge; her glove poked Buddy's eye. Fix: labels moved up, camera look-targets lowered the characters in frame, shots pulled back, pointing arm lowered.
3. Frame time was 37 to 41 s. Fix: motion blur off, 4 bounces, 9 samples for the whole Reel (about 31 to 34 s a frame, all `--check` frames PASS). Then added a rug and wall details to fill the empty floor.

Not done: the full video was not rendered (as instructed). The pipeline's own `text_check` could not be run from here, so every `.text()` string was matched against `meta.json` by hand (each is a case-insensitive substring of the hook, an `on_screen` line or the `cta`).
