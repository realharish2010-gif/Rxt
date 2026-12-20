# Critique: "Never missed a card bill. Not once." (Plot twist, Cinematic Real)

## 1. Story test (the words alone, read as a stranger)

On-screen lines in order, and what a first-time viewer understands:

1. **NEVER MISSED / A CARD BILL. / Not once.** A coin at a bank counter brags that he never misses
   his credit card bill. (Sounds like a money winner.)
2. **Last Diwali / ₹20,000 / of shopping on his card** SO the debt starts: ₹20,000 of Diwali
   shopping, paid with his own credit card (what: Diwali shopping; who: him; once).
3. **Each month he paid / the 'minimum due' / ₹1,000** SO every month he pays ₹1,000, the card bill's
   minimum due (what: the bill's minimum; who: him; monthly). "minimum" is in gold on screen and
   marked gold on the bill in the top-down insert: the planted clue.
4. **12 months. Never late. / ₹12,000 paid / So ₹8,000 left?** SO after a year (12 × ₹1,000 =
   ₹12,000, computed in scene.py) he thinks only ₹8,000 of the ₹20,000 is left, and we cut back to
   the bank counter from the opening.
5. **Still owes / ₹14,323** BUT the twist: he still owes ₹14,323, far more than the ₹8,000 he
   expected. The disclaimer is on screen the whole time the interest numbers show: "Illustration at
   an assumed 36% yearly interest, charged monthly. No new spends. Real rates vary and aren't
   guaranteed."
6. **Of the ₹12,000 he paid, / ₹6,323 was interest** SO the reason: about half of his payments only
   paid interest (computed: each month balance × 1.03 − ₹1,000, twelve times, from ₹20,000 →
   ₹14,323 owed; ₹14,323 − ₹20,000 + ₹12,000 = ₹6,323; 6 of the 12 coins slide away).
7. **Pay the full bill, / not the minimum.** SO the lesson, straight out of the twist.
8. **Saw it coming? / Follow RXT / for better financial health** The genre's question, then the
   follow CTA; the last shot repeats the opening framing, so "Never missed a card bill" reads as
   irony on the rewatch.

Checks:
- Every link is a "so" or a "but" (spend SO minimum payments SO "₹8,000 left?" BUT ₹14,323 SO
  interest SO pay in full). No "and then". Yes.
- One character, one want: Buddy wants his card debt cleared and believes his perfect record is
  doing it. Yes.
- Introduced before used: ₹20,000 (shopping on his card) before ₹1,000; "minimum due" before the
  payments; ₹12,000 shown as 12 months of ₹1,000 before "Of the ₹12,000 he paid". Yes.
- Every ₹ amount says what it is and who pays: ₹20,000 shopping on his card; ₹1,000 his monthly
  minimum due; ₹12,000 what he paid over 12 months; ₹8,000 what he thinks is left; ₹14,323 what he
  still owes; ₹6,323 the interest part of his ₹12,000. Yes.
- The reveal points at something already shown: the "minimum due" (gold on screen and on the bill).
  Nothing new appears in the payoff except the computed result. Yes.
- The ending answers the hook: "never missed a bill" was true and not enough; the minimum only keeps
  you from being late. Yes.
- Rules: no product, bank, card brand or app named; the rate is labelled an assumption and the
  required "Illustration at an assumed X% yearly…. Real rates vary and aren't guaranteed." line
  (adapted for a debt rate) is up for the whole of the interest numbers; no fear or hype words;
  educational only; no personalised advice. 24 text lines (≤ 30), hook is 7 words.
- The brief's test (call to action = follow) is used; the genre's "did you see it coming" question
  comes just before it. Plain-saving maths and the interest maths are computed in code with asserts.

## 2. Visual pass (stills sheet and single frames)

Sheet frames 1, 20, 100, 235, 330, 400, 520, 715 (stills/sheet.jpg) plus 262, 340 checked earlier.
`shots`: **FILM_CHECK PASS** (3 places: bank, bazaar, office; 11 shots; sizes establishing→ecu;
re-hook at 11.25 s with a place change, smash to the ECU at 12.35 s; hook hits 0.0 / 0.6 / 1.2 s).
`--check` on 1, 262, 330, 400, 520, 715: all PASS, 25 to 34 s a frame.
Voice: 8 lines, 22.1 s of speech in 24.0 s, gaps 0.16 to 0.21 s, last line ends at 23.8 s.

Fixed this round:
- The 8.65 s office shot's foreground dressing hid Buddy (FILM_CHECK FAIL in an earlier log): now clear.
- The disclaimer wording now follows the brief's required form (assumed yearly rate, "Real rates vary
  and aren't guaranteed"), set in three small lines under the number.
- The final voice line ran to the very end of the Reel: voice lines 5 to 8 shifted 0.1 to 0.2 s
  earlier, still inside the "starts up to 0.2 s before the text" window.
- The ECU twist frame was 37 s and a hair too bright: bank exposure −0.6 → −0.72 and 7 samples
  (whole Reel, grain hides it): now 34 s and luma 0.59.

## 3. Scores (/10, with the evidence)

| Area | Score | Why |
|---|---|---|
| **Hook** | **9** | Frame 1 is the bang with "NEVER MISSED" already on screen; by 0.6 s the smug coin and the second line are in a clear bank frame, "Not once." lands at 1.2 s. A brag the viewer suspects will backfire, clear in about a second. |
| **Story** | **9** | A clean so/but chain (section 1). Every ₹ figure is introduced and explained, the clue ("minimum") is planted in gold twice, the twist is computed. Weak spot: *why* he is back at the bank is shown by the cut, not said. |
| Personality | 8 | Smug → happy shopper with bags → closed-eyed smile in front of 12 ticks → shocked ECU → sad → determined → smug again; the silver teller reacts behind the glass. |
| Motion and pacing | 8 | 11 shots in 24 s (avg 2.2 s), none alike in size, angle and move; re-hook on the cut back to the bank, riser and smash on the twist. Calmest at the end, as it should be. |
| Readability | 8 | At most 3 text lines at once, money in gold, text kept in the top half clear of the face. The three-line disclaimer is small but sits on a quiet wall, and its shadow keeps it legible; on the coins shot it crosses the dim far coins. |
| Payoff | 8 | ₹14,323 smashes in on the shocked face; then half the coins slide away as "₹6,323 was interest" shows. The slid-away coins are dim behind the glass, so the text carries part of the "half is gone" read. |
| Polish | 8 | Real materials and practical lights, dressed sets (shelves, clock, CCTV, brochure rack, lanterns, garlands, rangoli, blinds, planner). No black frames, no clipping, the character is identical in every place. |
| One idea | 9 | Everything serves one point: paying only the minimum keeps you "never late" but still in debt. |
| **Film** | **8** | Three clearly different places with their own light (cool morning bank, warm Diwali-night lane, golden-hour office). `defocus` between places, one `smash`, a loop ending that matches frame 1. FILM_NOTEs remain about flat dressing depth in three shots (advice only). |

Thresholds: hook 9 and story 9 are met, all others 8 or more, Film 8: **PASS**.

## 4. What I'd still try with more time
- One extra word on the bank return ("At the bank…") to make the location switch explicit; held
  back to stay inside the voice budget and the line cap.
- Brighten the slid-away coins so "half gone" reads without the text.
- Add a soft foreground piece in the office wide shot and the teller OTS (the FILM_NOTEs).
