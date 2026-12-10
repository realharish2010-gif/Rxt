# Critique: "Flatmate wanted: red flag or green?" (Red flag, green flag, Retro 90s TV)

## Story test (words only: hook + on_screen, as a stranger who has never seen RXT)
1. "Flatmate wanted: Red flag or green?" is a promise: someone is applying, and we will be told red or green, **so**
2. "Buddy's rent ₹18,000 a month. Silver wants the room." shows Buddy has a rent to split and Silver wants in, **so**
3. "Pays half the rent: ₹9,000" is Silver's first habit, and "GREEN FLAG: Rent never late." is its verdict, **but**
4. "Borrows for dinner: ₹200" is the second habit, and "RED FLAG: Buddy's still waiting." is its verdict, **so** Buddy is shocked, **but**
5. "Splits a ₹20 chai: ₹10 each" sounds like a red flag, so "Petty?" is the arguable moment, **but** "GREEN FLAG: No month-end fights." flips it, **so**
6. "2 green. 1 red. Room's his once ₹200 is back." adds up the three flags, and the ₹200 loan from the red flag is the condition, **so**
7. "Comment a money red flag you've seen." asks viewers to play the same game, then "Follow RXT for better financial health."

Checks:
- Every link is a "so" or a "but"; there is no "and then". Each beat is the consequence of the one before.
- Every name is introduced before it is used. Buddy is named on the first rent line, and Silver in "Silver wants the room." Nothing is named earlier than that.
- Every ₹ amount says what it is, from the screen alone: ₹18,000 is Buddy's rent a month; ₹9,000 is the half of the rent that Silver pays (the first habit, and half of ₹18,000); ₹200 is borrowed for dinner and Buddy is still waiting; a ₹20 chai is split ₹10 each. The maths is computed and asserted in `scene.py` (18,000 / 2 = 9,000; 20 / 2 = 10).
- The reveal is something the viewer already saw: the ₹200 coin that flew from Buddy's desk to Silver's in the second round is the same coin that flies back at the payoff, and the key stands on its stand between the desks from frame 1.
- The ending answers the hook: red flag or green? Two greens and one red, so the room is his once he repays. Nothing new appears in the payoff (no new person, number or rule).
- Surprising verdict to argue about: splitting a ₹20 chai "down to the rupee" sounds petty, yet it is a green flag ("No month-end fights"). It is set up with a "Petty?" beat before the flag.
- Rules: educational only; no product, bank, app or brand; no returns or growth, so no disclaimer is needed; no fear or hype; hypothetical numbers only; light, never judgemental. 28 on-screen lines (30 max). Hook is 6 words.

Voice: 8 lines, 22.4 s of speech in a 24 s Reel (`python reels_blender.py voice` says "All lines fit"). Verdict flags and the key moments are keyed to the spoken "green flag", "red flag", "Petty?" and "repays".

## Look (stills sheets, as a scroller)
| Aspect | Score | Evidence |
|---|---|---|
| Hook | 9 | Frame 1 already shows both buddies, the neon-tube studio, the chasing bulbs, the PLAY sign and "Flatmate wanted:". "Red flag" (red) and "or green?" (green) slam in on frames 5 and 9 on dark plates and hold for 2.6 s. Cover frame at 1.8 s has all three lines. |
| Story | 9 | A stranger can retell it: Silver wants Buddy's room, three habits get a red or green flag, the ₹200 loan is the red flag, and Buddy lets him in once it is repaid. |
| Personality | 8 | Buddy goes smug, happy, determined, grin, shocked (the loan), worried, shocked ("Petty?"), happy, smug, wink; Silver goes smug, wink, grin, sheepish (worried), defensive, grin, worried, relieved. |
| Motion and pacing | 8 | A new beat every 1 to 3 s: the verdict flag slams down and ripples with a colour flood and a camera punch, the ₹200 coin arcs across and back, the key flies to Silver with confetti, a tracking glitch lands on the red flag. The camera eases and returns to its frame-1 pose for the loop. |
| Readability | 8 | Hero numbers are big and gold, and the white verdict words sit on solid green or red flags. The small labels and the hook, payoff and CTA lines sit on dark plates because the neon tubes behind them were fighting the text. Check PASS on frames 1, 100, 241, 440 and 720 (text inside y = 0.12 to 0.62, no overlaps). |
| Payoff | 8 | "Room's his" with the coin flying back, the key flying across and confetti. The ₹200 is paid before the key moves. |
| Polish | 8 | Dense studio: truss and lamps, checkerboard floor, neon-tube curtain, bulb arch, desk bulbs, gold poles and crossbar. Frames take 29 to 36 s on this machine at 12 samples. |
| One idea | 9 | One question (red or green?), one applicant, three habits, one payoff. |

Fixes made during the rounds:
- Round 1: the camera was too far back, so the buddies were small and the floor was empty. I moved it in and pulled the desks closer together.
- The flag was a pastel green from the lights. It is now a pure emission material, so it stays saturated.
- The desk front panels were black boxes. They are now lit panels.
- The coin covered Buddy's face and looked like a horn when spinning edge-on. It now sits at the inner desk edges and sways instead of spinning.
- The flag bottom cut through the reason line, so I made the flag taller and raised it. The audience was off-screen, so I removed it to save render time.
- Neon tubes fought the text, so I dimmed them and put plates behind the hook, setup, payoff, comment and CTA lines.

Not done on purpose: no full render (as instructed).
