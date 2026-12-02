# Critique: "Bank closed tomorrow? 3 steps." (22.4 s)

Watched `review/hook.jpg` and `review/film.jpg` next to the three reference Reels (10-vs-25-years, in-this-town, 100-a-day).

## Round 1 (first full stills): problems found and fixed
- The camera was far too close: characters were cropped and the bank sign ran into the counter and headlines. Pulled the camera back, lowered the look-at point so the characters sit above the captions, and shrank and pushed back the bank.
- Pinned labels ("₹ ???", bubbles) landed in the wrong place because the camera matrix was stale (frames render out of order). Now I update the matrix before the HUD draws.
- A giant stray gold disc showed up in later shots: the hook's fly-by coins kept their old state. They're now hidden outside the hook and the loop ending.
- Captions wrapped and some lasted under 2 s. Shortened them to one line at 64 px, made step 3 4.2 s long, moved the reveal to 14.0 s, and gave strike day a single 2.9 s caption.
- "BACKUP READY" covered Kabir's face, and the ₹1,500 slam showed while the counter still read ₹500. The step badge now flips to a green "STEP n DONE ✓" instead, and the notes and counter hit ₹1,500 within 0.4 s of the slam.
- Dev's speech bubble ran off the right edge. It's now clamped inside x 80-1000.
- On strike day, Dev's phone sat in front of the CLOSED close-up and the counter lay over the big sign. Dev now walks in after the close-up and the counter is hidden for that shot, then pops back. The disclaimer got a shadow so it reads on the pale daytime ground.

## Round 2 scores

1. **Hook: 9/10.** Hits in the first 1.7 s: 0.0 s "BANK CLOSED TOMORROW?" slam with ghosts, a flash and gold/silver coins bursting past the lens with the shutter already falling; 0.5 s the shutter slams shut with CLOSED, a gold shockwave, shake and a punch-in; 0.55 s "STRIKE DAY" tag pops; 1.0 s Kabir lands with a ring and squash; 1.5 s Dev lands with a ring; sunburst rays throughout. That's 6+ effects. At 2.05 s the second beat whips to "3 STEPS / Kabir did all 3. Dev?". It's as loud as the 10-vs-25 hook. Minus one because the 0.0 s flash washes the frame for about 3 frames.
2. **Personality: 8/10.** Kabir's face changes every 1.5-3 s: shocked, determined, grin, happy, wink, worried, grin and cheer, smug with shades dropping, wink. Costume is a green wallet pouch that bulges once the cash goes in. The rival Dev sleeps through step 1 (z Z z, "I'll go tomorrow…"), is smug in step 2 ("one app is enough"), scoffs in step 3 ("who carries cash?"), then is shocked and sad at the cash-only chai stall ("bro… pay for my chai?"). The turn: the chai stall is cash only.
3. **Motion and pacing: 8/10.** No two neighbouring film frames match. Beats after 3.4 s: cut 3.4, walk plus DEPOSITED 5.0, bubble 5.4, cut 6.6, cards 6.9/7.5, step done 8.3, bubble 8.6, cut 9.8, "₹ ???" 10.1, bubble 10.4, guess caption 11.95, countdown 12.6-13.4, reveal 14.0, smug 15.5, cut 16.5, pull-back 17.1, pay 17.75, bubble 18.0, shades 18.5, end 19.4, CTA 20.1, follow 20.6, jump and loop 21.75. Gaps are 2-3 s at most, and every caption holds 1.9-3.2 s. Step 2 is the calmest stretch (the cards just float), but the done stamp and bubble keep it moving.
4. **Readability: 8/10.** One 64 px caption line at a time with one coloured word, the counter at the top, the step badge under it. Everything sits inside x 80-1000 and y 100-1520, and no text covers a face. The top-middle gets busy in step 3 (badge + bank sign + Dev's bubble), but each piece is high contrast and readable at phone size.
5. **Story and payoff: 9/10.** The open loop is "₹ ???" on Kabir's counter from 3.4 s, then "How much? Guess!" with a countdown. The reveal at 14.0 s (62%) has a flash, shake, boom, confetti, a ₹1,500 slam, three ₹500 notes flying in and the counter ticking 500 → 1,000 → 1,500, plus "₹500 a day × 3 days". The payoff: the next day Kabir pays ₹20 in cash (counter drops to ₹1,480, maths in code) and the shades drop. The ending asks "READY… or RUSHING? Comment READY or RUSH" plus "Follow RXT for better financial health". For the loop, the shutter drops again and both buddies jump out of frame, flowing into the 0.0 s shot of the falling shutter with coins bursting.
6. **Polish vs the references: 8/10.** A lit, low-poly bank set with a stall, four sky changes that tell the time of day (studio → day → sunset → night → day → studio), soft shadows, rays and gems, whip cuts with flashes. The characters are a bit smaller in frame than in "in-this-town", which leaves room for the counter. Nothing clips or floats.

All scores are 8 or more and the hook is 9, so I'm keeping this version.

## Compliance check
- Plain cash maths only, no returns: ₹500 × 3 = ₹1,500 and ₹1,500 − ₹20 = ₹1,480, all computed in code. The disclaimer is on screen whenever the amounts show: "Example: ₹500 a day of essentials × 3 days. Plain cash, no returns. Your needs may differ."
- No named bank, app, card or product ("₹ BANK", "ACCOUNT 1/2" and "UPI" are generic). No fear language; the strike is only the setting, with no side taken.
