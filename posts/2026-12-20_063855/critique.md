# Critique: "Got a raise? Hide half." (Hot take, Retro 90s TV)

## 1. Story test (the words alone, as a stranger)

Hook and on-screen lines in order: GOT A RAISE? HIDE HALF. / HOT TAKE / BUDDY'S RAISE ₹6,000 more a month /
SALARY DAY ₹3,000 to savings first / LIVE FROM THE STREET: BUT HE EARNED IT! / HE DID. The other ₹3,000 a month
is for dinners out / YOU CAN'T MISS MONEY YOU NEVER GOT USED TO. / IN ONE YEAR ₹36,000 (₹3,000 × 12, saved) /
AGREE OR DISAGREE? Save this for your next raise / Follow RXT for better financial health.

Retold: Buddy got a raise of ₹6,000 more a month, SO the hot take is to hide half: on salary day ₹3,000 goes to
savings first, BUT the street objects that he earned it, SO he answers that he did, and the other ₹3,000 a month
pays for dinners out, BUT he never gets used to the saved half, SO he never misses it, SO in one year it is
₹36,000 saved. Agree or disagree?

- Every link is a "so" or a "but": yes. No "and then".
- Each beat follows from the one before: yes (raise, then the split, then the objection to the split, then the
  answer to the objection, then the result of the split).
- Everything is introduced before it is used: Buddy and his raise come before the ₹3,000; "the other ₹3,000"
  only after the first ₹3,000 is shown; ₹36,000 is shown as ₹3,000 × 12 on screen.
- Every ₹ amount says what it is, who pays and how often: ₹6,000 = Buddy's raise, every month; ₹3,000 = to
  savings on salary day (monthly); the other ₹3,000 a month = dinners out; ₹36,000 = the saved ₹3,000 × 12.
- The reveal is a thing the viewer already saw: the ₹36,000 tower is twelve of the same coins that hopped
  into the savings box, the same ₹3,000.
- The ending answers the hook: "hide half" leads to "you still enjoy half, and you end the year with
  ₹36,000". Nothing new in the payoff (no new person, rule or amount beyond the shown ₹3,000 × 12).
- Rules: plain saving only, no returns, no product, no brand, no fear words. Maths is in code
  (scene.py asserts 6,000 / 2 = 3,000 and 3,000 × 12 = 36,000; Indian grouping through `inr`).
- Genre: a bold opinion (hide half your raise), the obvious objection (he earned it), one clever argument
  (you can't miss money you never got used to) plus one worked number, then agree or disagree. Test lever:
  the save ask ("Save this for your next raise") sits right under the agree-or-disagree question.

Story test: PASS.

## 2. Stills (round 3: frames 45, 105, 230, 300, 345, 420, 470, 505/545, 600, 700)

| | Score | Evidence |
|---|---|---|
| Hook | 9 | Frame 45: the anchor has landed behind the curved news desk under GOT A RAISE? / HIDE HALF. (gold HALF); the question reads before the bang fades, HOT TAKE lands on the third hit. Number-free question hook, as the learning suggests. |
| Story | 9 | One character, one want (enjoy the raise without losing it), each beat caused by the last; a stranger can retell it in one breath (see above). |
| Personality | 8 | Buddy grins, is smug at the raise, determined as the coins hop, winks at 6.3 s, is shocked by the street, smug again, gasps as the tower starts (frame 470), then smiles; Silver glares with her shopping bags. |
| Motion and pacing | 8 | A new shot every 2.3 to 3 s on the voice lines; coins land one by one (2.6 to 3.3 s), three hop into the box (5.3 to 6.2 s), the tower stacks coin by coin (15.5 to 17.2 s); no still gap over 3 s. |
| Readability | 9 | `--check` PASS on frames 1, 300, 420, 505, 545, 600, 720; plates behind the text on the bright weather set; text sits between 0.12 and 0.41; no face under text (fixed the top-down shot and the 20 s frame where it touched the hat). |
| Payoff | 9 | Frame 545: ₹36,000 in gold over a full tower of twelve coins beside a smiling Buddy, ₹3,000 × 12 underneath, a light hit on the number. |
| Polish | 8 | Three fully dressed sets, CRT scanlines, fringing, grain and PLAY all visible, gold kept for coins and key words. Remaining weakness: the street wide keeps the pair small (it is the establishing shot), and Buddy's reporter mic is small on screen. |
| One idea | 9 | Only one idea: hide half of a raise. No lists, one number chain. |

## 3. Film

Score: **8.5 / 10** (FILM_CHECK PASS; set check 55 to 79% in every shot).

- Opening: the white bang over the blue news studio with coins flying (frame 12), the anchor drops in at 0.6 s,
  and you know it is "the news + a money take" within a second. Second look at 2.55 s: an over-the-anchor's-head
  view straight down on the six coins of the raise (frame 105).
- Professional look: shaped key and pink/cyan rims on the desk, a warm OB lamp plus shop spill in the street,
  a spot on the tower. Depth in each place: the desk with the monitor wall and globe behind; shopfronts receding
  to a city in the lane; the map behind and a railing near the lens on the weather set.
- Energy: hook, build on the desk (coins), re-hook at 7.85 s with a dip to "live from the street" (33%), a calmer
  close answer, the weather segment, the peak smash at 15.45 s, release back at the desk.
- Style: a 90s studio crew: locked-off dollies, crane and truck moves, dips between segments, one smash on the
  reveal, no whips. One bulletin, three segments.
- Places: three locations a viewer would call different: news studio (cool blue night), night market lane (warm),
  weather set (bright map). Each change follows the story: the objection comes "from the street", the
  argument is "the forecast".
- Shot list: full, close/top, medium/high, wide, close, full, close/low, medium, full: no neighbours alike.
- Continuity: the same `hero()` Buddy everywhere; the three coins left on the desk at 20 s are the other half.
- End: the last shot returns to the frame-one view of the desk, so the Reel loops into the opening.
- Remaining note (advice, not a FAIL): FILM_NOTE says the weather "full" shot at 12.9 s keeps its dressing in
  one layer; it still shows the map, Buddy and the empty podium that sets up the payoff, and it scores 55%.

## 4. Fixes made across the rounds

1. The top-down coin shot was far too close (two giant coins); then it showed Buddy's face under the text.
   Now an over-the-anchor's-head view with all six coins in a row.
2. The coin hop into the savings box was out of frame: reframed the 4.8 s shot on the point between Buddy and the box.
3. The OB lamp tripod stood right in front of Buddy in the street wide, and a lamp blocked him on the weather
   set: both moved to the edges.
4. The peak cut Buddy's face at the left edge: a fixed low camera now frames Buddy and the tower together.
5. `--check` FAILs: frame 505 was too bright (mean_luma 0.615) and its plates went above 0.12; frame 420's
   plates were too wide. Fixed with a darker weather exposure, lower text and a narrower max width.
6. Voice: cut from 25.7 s to 21.5 s of speech so every line fits with natural pauses.

Speed: each still took 38 to 49 s, including about 25 s to build the three places on every run, so the render
itself is about 15 to 25 s a frame (the `--check` frames report 20 to 26 s), within the 35 s budget.

Verdict: PASS (hook 9, story 9, the rest 8 or more, film 8.5).
