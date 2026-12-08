# Critique: "The case of the missing ₹4,500" (Coin Noir, money mystery)

## Story test (words only, as a stranger who has never seen RXT)
Read in order: "₹4,500 vanishes every month. Who took it?" / "Rent, bills, food: all counted. ₹4,500 still short." /
"Suspect: daily chai ₹20 × 30 = ₹600" / "Suspect: app plan ₹199 a month" / "Suspect: friend loan ₹1,000, paid back" /
"₹600 + ₹199 = ₹799. Not ₹4,500." / "Look closer: ₹150, every day." / "₹150 × 30 days ₹4,500" /
"Small taps add up: ₹54,000 a year. Try tallying them weekly." / "What's quietly stealing from your wallet?"

1. Buddy's money goes missing (₹4,500 a month), SO we want to know who took it.
2. BUT he already counted rent, bills and food, SO the ₹4,500 is a real mystery and he opens a case.
3. SO he pins three suspects on the board (daily chai, an app plan, a loan to a friend), BUT the numbers clear them one by one (₹600, ₹199, and the ₹1,000 came back).
4. BUT together they only make ₹799, not ₹4,500, SO the real culprit is something he hasn't suspected, and he looks closer at the desk.
5. SO he sees the same ₹150 slip every day on the receipt spike, SO the culprit is the small daily tap: ₹150 × 30 days = ₹4,500.
6. BUT it only felt small, SO ₹54,000 a year; now he can see it, SO he tallies the taps weekly.
7. SO he asks us what is quietly stealing from our wallet (the same "who is taking my money" as the hook).

- Every link is a "so" or a "but". No "and then".
- Introduced before used: ₹4,500 is the victim's missing money (first lines); each suspect is named in its own line before its number; "₹150" appears first on the spike (visible, growing, since frame 1) and is named in "Look closer".
- Fair clue: the receipt spike is on the desk from frame 1 and gains a slip every ~0.6 s until it has 30 (one per day). The empty silhouette card on the case board is also there from the start. Nothing new appears in the payoff: the coin grid is 30 coins = 30 days = the 30 slips.
- The ending answers the hook: hook asks who takes ₹4,500 a month; payoff says the small daily taps, and the last line hands the same question to the viewer.
- Money maths (all checked in code at the top of `scene.py`): ₹20 × 30 = ₹600; ₹600 + ₹199 = ₹799; ₹150 × 30 = ₹4,500; ₹4,500 × 12 = ₹54,000. Indian grouping. Plain spending maths, no growth rate, so no disclaimer needed. "A made-up case." is on screen in the setup. No brands, no product, no advice beyond "try tallying them weekly".
- Text: 25 lines (limit 30), at most 4 on screen at once, hook is 7 words. Every `.text()` string is written literally and appears in `meta.json`.

## Scores (looking at the stills sheet as a stranger scrolling past)
| | /10 | Evidence |
|---|---|---|
| Hook | 9 | Frame 1: lit buddy with worried face and fedora, gold "₹4,500" + "vanishes" already up, lamp flicking on; 3 hits at 0, 0.8 s, 1.5 s, then 2+ s hold. |
| Story | 9 | Beat-by-beat chain above; each beat is a consequence; the clue is planted early (spike grows), the twist is fair. |
| Personality | 9 | Worried, determined, sad, bored, shocked, grin, smug and a wink, each on a story beat; fedora brim shadows its face. |
| Motion and pacing | 8 | New beat every 2 to 3 s: X stamps, searchlight moving card to card, spike push-in, snap back with a punch on the reveal, coins popping one per frame, slow drift, camera back to the frame-1 pose and the lamp dies at the end so it loops. Camera and hat are a bit static during the suspect beats. |
| Readability | 8 | Big white Poppins with gold key word, drop shadow; the text sits over dark wall; the CTA moved above the cards. Cards sit behind some lines (still legible). |
| Payoff | 9 | Thirty gold coins pop in on the dark board under a hard light while ₹150 × 30 days becomes a huge gold ₹4,500; ₹54,000 follows. |
| Polish | 8 | Wet-brick wall, blinds with rain and bokeh behind them, stripes across floor and desk, grain. Weak spots: the pointing glove reads as a floating white ball because the arm is ink on dark; the empty silhouette is subtle. |
| One idea | 9 | Only one idea: small daily taps add up. Suspects are there to be cleared; no checklist. |

## Checks and what I changed
- `--check 1,330,520,690` on the final scene: all PASS (mean luma 0.107 to 0.124; no blown pixels; crushed 38 to 43%, under the style's 50%; 34 to 35 s a frame on this 4-core CPU).
- Fixed along the way: the lamp bulb scale (a 1 m ball covered the buddy), rim lights hitting the case board (now tight spots), warm wood and brick surviving the grade as "gold" (made neutral), white-hot coins (front fill cut to 45 W and moved side fill), CTA over the cards, last frame without text, a text band overlapping the board during the spike push-in.
- To stay under budget: motion blur off for the whole Reel, and one moving searchlight instead of four board spots.

## Honest limits
- Frame time is about 34 to 35 s a frame here; that is right on the 35 s budget, so a slower render machine could go over. If it does, the next cut is the 70 distant window lights, then samples.
- I could not run the pipeline's `text_check` function (the shell would not run it), so I compared the strings by hand: 25 text calls = 24 `on_screen` lines + the `cta`, all matching.
- I did not render the full video (not asked to). Frames I looked at: 1, 46, 60, 90, 100, 150, 200, 215, 250, 270, 300, 330, 420, 430, 440, 466, 474, 480, 490, 520, 530, 575, 600, 640, 690. Frames between were not looked at.
