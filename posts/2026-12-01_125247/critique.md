# Critique: "5% a month. Guaranteed?" (24 s)

I compared review/hook.jpg and review/film.jpg with the three reference sheets in reel3d/reference/.

## Round 1 (first full review): problems found and fixed
- The hook's FlyBy coins froze in front of the lens after 2.6 s and covered the faces in later shots. Fixed by hiding them once the hook is over.
- The camera was too close. The two characters overlapped, the megaphone covered the hero, and the hero was cropped in the fix shot. Fixed by spreading the characters (x ±2.2) and pulling every shot back.
- Pinned labels (bubbles, tags) used the previous frame's camera, so "uhh… limited offer?" jumped to the top edge. Fixed by updating the matrices before pinning.
- Speech bubbles ran past the right edge, and the RED FLAG tag covered "GUARANTEED!". Moved both.
- A coin dropping onto the tower clipped through the hero's head while the hero rode it. The tower now grows in whole coins.
- 3–7.5 s was close to a dead spot (the counter sat at ₹1,00,000). Added the uncle's "trust me, bro 😎" bubble at 3.6 s and a 3-2-1-GO countdown on the guess freeze (5.9–7.6 s).
- At the end, the caption and CTA pill were still on screen at 23.95 s but are absent at 0.0 s. They now clear at 23.75 s so the slam loops cleanly into frame 1.

## Scores (after fixes)

1. **Hook: 9/10.** At 0.0 s the "5% A MONTH / GUARANTEED!" slam is on screen with ghosts, a white flash, a screen shake and coins flying past the lens over rays. At 0.4 s the Tip Uncle lands with a shockwave and a camera punch, at 0.8 s the hero lands with a ring, at 1.2 s "🚩 RED FLAG?" pops, and at 1.6 s the "VIP tips: only ₹4,999 😎" bubble appears. That is 6+ effects in 1.5 s, as loud as the 10-vs-25 hook and louder than 100-a-day's.
2. **Personality: 8/10.** The hero's face changes at least every ~2 s: shocked → grin (tempted) → happy → determined → wink → shocked → grin/cheer → worried ("legit… right?") → shocked/cheer → sad after the burst → shades drop, smug → wink. The rival is in costume (shades, gold chain, red megaphone) and has three jokes ("trust me, bro", "uhh… limited offer? 😅", "psst… 5% a month?"). The turn is the punchline: why sell tips for ₹4,999? His eyes are hidden by the shades, so only his mouth acts. That is the one soft spot.
3. **Motion and pacing: 8/10.** No two neighbouring frames match: the counter ticks, the tower climbs, the sky shifts studio → dusk → sunset → night → studio, and there are confetti, a burst, rain, tags and countdown digits. Gaps between beats are ≤2.5 s. Every caption after 3 s stays up 2.1–2.5 s. The reveal holds 2.6 s (14.4–17.0) and the end card 2.4 s. 20.0–21.5 s is the calmest stretch, but tags still pop and the camera keeps drifting.
4. **Readability: 8/10.**
   - Captions are 70 px white with a stroke and one coloured word. The counter is 104 px. All text sits inside x 70–1010 and y 180–1500.
   - Bubbles were pulled in from the right edge. No text sits over a face (captions are under the characters, the reveal number is above the hero).
   - The disclaimer is small by design (24 px) but legible.
5. **Story and payoff: 9/10.**
   - The open loop "Guess: ₹1 lakh after 10 years? COMMENT YOUR GUESS" lands at 5.25 s. It pays off at 14.4 s (60%) with "₹3.49 CRORE", confetti, a flash and a boom.
   - Then comes a turn: the tower bursts and "Then why sell tips for ₹4,999?" Then one action step: "Check SEBI registration first." plus "VERIFY ON sebi.gov.in ✓" and the "UNREGISTERED 🚩" stamp.
   - The end has a two-option comment prompt ("Comment YES or NO"), the follow CTA, and a loop back into the slam.
6. **Polish vs the references: 8/10.** The house look holds throughout: low-poly buddies, rays, gems, lit skies, shadows on the ground, and a live counter with milestone pills (₹10 LAKH, ₹1 CRORE). Nothing floats or clips after the fixes. The reveal camera tilts down a tall tower, which reads well. The fix shot crops the uncle at the right edge on purpose ("busted").

## Round 2 (re-check after the compliance service returned 503)
The previous block was a service outage ("503 UNAVAILABLE"), not a content finding, so scene.js and meta.json are kept as they were. I re-ran `stills` (no console errors) and `review`, and re-read sheet.jpg, hook.jpg and film.jpg against the three reference sheets.
- Hook 9: 0.0 s slam + flash + shake + coins past the lens over rays; 0.4 s Tip Uncle lands with a ring and punch; 0.8 s hero lands; 1.2 s RED FLAG tag; 1.6 s VIP bubble. Six hits in 1.6 s.
- Personality 8, pacing 8, readability 8, story and payoff 9, polish 8. No change from the scores above.
- Known soft spots, left alone: the captions at 12-14 s sit over the tower but stay legible, and the pop-in frames at 14.5 s and 15.0 s show a brief overshoot that settles within 0.3 s.
- meta.json lists every on-screen line, including the disclaimer text and growth labels, and matches scene.js.

## Compliance check
- All growth numbers are computed in code: 1.05^12 → 79.6% a year, and 1.05^120 × ₹1,00,000 → ₹3.49 crore.
- The numbers are framed as **the tip seller's claim**, not a promise. The required disclaimer is on screen the whole time they show (3.1–17.0 s): "Illustration at an assumed 79.6% yearly return (the claimed 5% a month, compounded monthly). Real returns vary and aren't guaranteed."
- No product, fund, app or real person is named. The SEBI order is used only as the general angle (verify registration).
- The tone is playful, with no fear words.
