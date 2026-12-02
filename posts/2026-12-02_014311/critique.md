# Critique: "11:47 PM. Thumb on BUY NOW…" (23.6 s)

Compared with `reel3d/reference/` (100-a-day, 10-vs-25-years, in-this-town), using `review/hook.jpg` and `review/film.jpg`.

## Round 1 (first full review)
- Hook 7: the coin burst and rays leaked into every later frame because they weren't updated every frame (out-of-order rendering), and one giant coin covered the frame at 1.0 s.
- Rishi's box pile was off-centre and invisible (frustum culling). Captions sat on the hero's face. The morning was washed out. 24.3 s was too long.
- Fixed: the hook effects now update every frame, the boxes render and are centred, the camera was reframed, morning bloom is lower, and the timeline was cut to 23.6 s.

## Round 2
- The counter was unreadable on the peach morning wall. 3.5-5.0 s had three near-identical frames. The CTA pill slammed in at 3× width.
- Fixed: the counter has a dark backdrop with a bigger green "kept" line, a "Comment your guess 👇" pill pops at 3.9 s, the CTA is now a spring pop, and the coin burst has a wider spread so no coin blocks the frame.

## Final scores (round 3)

1. **Hook: 9/10.** Text at 0.0 s ("11:47 PM" slam, "6 items · ₹6,794 in cart", "Thumb on BUY NOW…"). In the first 1.4 s: 4 flash + shake + punch-in hits, coins and silver coins bursting past the lens, spinning rays, the hero landing with a shockwave (0.4 s), the cart landing with a shockwave (0.8 s), and Rishi sliding in with "just buy it bro 😎" (1.0-1.4 s). Then a record scratch and the red "WAIT." slam at 1.6 s. That's at least as loud as the 10-vs-25 hook.
2. **Personality: 9/10.** The hero wears a floppy green nightcap and holds a phone. Its face changes roughly every 1-2 s: grin → shocked → determined → wink → worried → determined → smug per check → sleepy with z Z z → bored → shocked → smug with shades → wink. The rival roommate Rishi (silver, beanie) eggs him on, then is buried in delivery boxes ("where do I keep all this? 😅"). Jokes: "I OWN 3 PAIRS", "MEH. NOPE.", "Rishi tapped BUY at 11:48."
3. **Motion and pacing: 8/10.** The first 3 s are rapid-fire. Then there's a new beat every 0.5-1.2 s inside each 2.45 s check (the item rises, its tag pops, a stamp slams, it's yeeted, the counter drops), plus the night → morning sky change, the payoff and the Rishi cut. Each check caption holds 2.45-2.8 s, and no gap is over 3 s. Weak spots: 2.0-2.8 s is one framing (only the face changes), and 18.5 s is a half-empty frame while the boxes fall in (0.4 s).
4. **Readability: 8/10.** Captions are 70px, one line, with one coloured word, at y 1320, below the hero's face. The counter is 104px on a dark backdrop. Item tags are 44px and stamps 56px. Everything sits inside x 70-1010 and y 170-1520. The disclaimer is small (24px) by design, and "Follow RXT…" sits over the window but stays readable with its shadow.
5. **Story and payoff: 9/10.** The open loop ("Guess what I keep in a YEAR." + "Comment your guess 👇" at 3-5 s) pays off at 16.25 s (69%). The "₹69,552 kept in a year 🤯" slam hits with a flash, shake, confetti and shades dropping on. The cart counter drops live, ₹6,794 → ₹998. The end is a two-option choice ("BUY NOW or SLEEP ON IT?" + "Comment BUY or WAIT") back at 11:47 PM with the cart refilled, which loops seamlessly into the opening frame. All maths is computed in code (₹5,796 kept × 12 = ₹69,552, plain saving, disclaimer on screen).
6. **Polish vs the references: 8/10.** It's a real lit set: a night bedroom with a window, moon, digital wall clock, bed and warm lamp, which turns into a sunrise room for check 4. Low-poly products, a wire cart, shadows and bloom. Nothing clips or floats. The Rishi box pile is a bit plain next to the in-this-town street, but it reads clearly.

Every score is 8 or more, and the hook is 9.
