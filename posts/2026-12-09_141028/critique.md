# Critique: "Meet the villain of my salary." (Cinematic Real, plot twist)

## Story test (words only, as a stranger who has never seen RXT)
Read in order: "Meet the villain / of my salary." / "Mom's rule: ₹2,000 of every salary / goes in this dabba." / "6 salary days later: I still hate it." / "But in month 7, my laptop dies." / "Laptop repair: ₹12,000 / Payday: weeks away." / "So I open the villain…" / "₹12,000 / ₹2,000 × 6 salary days" / "Not a villain. My emergency fund: money kept for surprises like this" / "Saw it coming? Yes or no?" / "Follow RXT for better financial health".

1. The coin buddy points at a steel dabba on his fridge and calls it the villain of his salary, BECAUSE
2. Mom's rule sends ₹2,000 of every salary into it (we see him feed it a coin, with a clink), SO
3. after 6 salary days he still hates it, BUT
4. in month 7 his laptop dies (it has flickered since the first second), SO
5. he needs ₹12,000 for the repair, BUT payday is weeks away, SO
6. he opens the villain, BUT it holds exactly ₹12,000 (₹2,000 × 6 salary days, computed and asserted in code), SO
7. the villain was his emergency fund all along, SO: did you see it coming?

Checks:
- Every link is a "so", "but" or "because". There is no "and then".
- Each beat follows from the last. The turn is the money he was made to set aside, and the payoff is what it does for him.
- Everything is introduced before it is used. The dabba is on screen and pointed at from frame 1, and named in words ("this dabba") in beat 2. "Mom's rule" says who made the rule. The ₹2,000 and the "6 salary days" both come before the ₹12,000 they add up to. The laptop is on the desk, glowing and flickering, from frame 1, long before it dies.
- Every ₹ amount says what it is: ₹2,000 = his share of every salary going into the dabba. ₹12,000 = the laptop repair. ₹12,000 = what is inside the dabba, broken down on screen as ₹2,000 × 6 salary days.
- The reveal is a thing we already saw, named in words: the villain, the dabba. Six gold coins hop out of it, one per salary day.
- The ending answers the hook. "Meet the villain" is answered by "Not a villain. My emergency fund", with the term explained right there ("money kept for surprises like this").
- Nothing new appears in the payoff. Same room, same dabba, same numbers.
- The twist is fair. Clues to catch on a rewatch: the laptop flickers at 1 s and again at 7 s, he feeds the dabba on camera, and the repair cost is a multiple of ₹2,000.
- Loop: the camera glides back to its frame-1 pose, and in the last 0.7 s the buddy is back to glaring and pointing at the dabba, exactly as in frame 1. The six coins now sitting beside it are the "aha" a rewatcher sees.
- Rules: educational only, plain saving, no growth, no product, bank or brand, no fear words. Hypothetical numbers. 22 text lines (the cap is 30). The hook is 6 words.

## Scores (stills 1, 140, 145, 289, 300, 432, 470, 485, 560, 576, 700, 720)
- **Hook 9/10.** Frame 1 already shows "Meet the villain", a glaring buddy pointing at a steel dabba, and a laptop glowing on the desk behind. "of my salary." slams in at 0.13 s while the desk lamp clicks on. The laptop flickers at 1 s.
- **Story 9/10.** A stranger can retell it in one breath: "Mom made him put ₹2,000 of every salary in a dabba, he hated it, his laptop died, the repair was ₹12,000 and the dabba had exactly that."
- **Personality 8/10.** The buddy goes determined, bored, sad (feeding it), determined, happy, shocked (laptop dies, with a hop), worried, sad, determined, shocked, grin (cheering, with a hop), happy, wink, smug, and back to the glare.
- **Motion and pacing 8/10.** A new beat every 1.8 to 2.5 s: text slams, the coin raised to the dabba, the lid hopping on the drop, the laptop flickering and dying, the camera easing toward the dabba, the lid popping off, six coins hopping out and the room warming gold. There is no still gap over 3 s. One continuous shot with slow push-in, drift and a punch on the reveal.
- **Readability 8/10.** White Poppins with a soft shadow over a dim green wall, one gold word per line, all text between y 0.13 and 0.41 and clear of the face. `--check` passes the text safe area, margins and overlap on frames 1, 300, 470, 485 and 700. Two lines are up for about 1.75 to 1.95 s instead of a full 2 s ("Payday: weeks away.", "So I open the villain…"), because the 24 s cap and the voice leave no more room. Each is short (3 to 5 words) and spoken as it appears.
- **Payoff 9/10.** At 15.4 s (where the track hits) the lid pops, the room floods with warm gold light, the buddy hops into a grin and six coins stack beside the dabba under a gold "₹12,000" with "₹2,000 × 6 salary days". The same number was white a few seconds earlier as the repair cost, so the flip reads instantly.
- **Polish 8/10.** The room has damp-stained plaster, glossy tiles with grout, a barred window onto a night street with an orange streetlight, a steel dabba with pressed rings, a cream fridge with magnets, books, a green desk lamp, posters, clothes with pegs on a nylon rope, an air cooler and a bucket. All light is motivated: the desk lamp, the laptop, the window, the streetlight and the dabba's gold glow. Weak spots: the posters and clothes are still simple shapes, and the buddy disc is fairly evenly lit. 33 s a frame on 4 cores (8 samples, 3 bounces, motion blur off), inside the 35 s budget.
- **One idea 9/10.** One idea only: the money you set aside and resent is the money that saves you. No counter, no two-friend comparison, no guess-the-number.

## Visual self-check
- [x] Frame 1 reads as a thumbnail: the buddy, the room, the dabba and the hook are all visible.
- [x] Real materials and motivated light, with well over a third of the frame in soft shadow.
- [x] Depth: the background desk and window are soft, the buddy and dabba sharp. Shallow focus at f/2.2.
- [x] The buddy is off-centre to the left with the dabba on the right, and its face is lit and readable in every beat.
- [x] Strings match `meta.json` exactly. ₹ uses Indian grouping and the maths is asserted in code.
- [x] Nothing important is cropped, and no text sits on the face.
- [x] No brand, logo, readable sign, real person or landmark. The laptop screen is a plain glow, and the calendar, posters and fridge note are blank.

## Rounds
1. The first set was over-lit and flat, and the buddy was too big and centred. The dabba was tiny and the laptop hidden. I rebuilt the layout (desk and laptop behind left, fridge and a bigger dabba on the right) and darkened the light to a night palette.
2. Speed was 38 s a frame, so I cut to 8 samples and 3 bounces and dropped one light (33 s). The hook and beat texts were retimed so lines hold close to 2 s and match the voice. "So I open the villain…" became one line under the repair cost.
3. The reveal was weak, so I added an eased camera move toward the dabba and a much stronger gold glow, and made the coins bigger. The pointing arm was hidden inside the fridge, so I moved the buddy forward and turned him. The clothes got sleeves, folds and pegs, and the reveal push was reduced so the buddy is not cropped.
