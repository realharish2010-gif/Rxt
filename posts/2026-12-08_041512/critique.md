# Critique: "A job offer that makes ME pay?" (Coin Noir, scam exposed)

## Story test (words only, as a stranger who has never seen RXT)
Read in order: "A job offer that makes ME pay?" / "Buddy wants his first job. A made-up story." / "A smooth stranger: You're hired!" /
"Pay ₹2,000 once to get the job." / "Pay in 10 minutes! Or the job is gone." / "Red flag 1: A job that charges YOU." /
"Red flag 2: A fake rush. Real offers can wait." / "Busted! Real jobs pay YOU." / "Your weirdest scam message? Comment it below. Follow RXT for better financial health"

1. Buddy wants his first job, SO when a smooth stranger says "You're hired!" he is thrilled.
2. BUT the stranger says Buddy must pay ₹2,000, once, to get the job, SO Buddy's smile drops (the hook's question is now live: a job that makes ME pay).
3. BUT the stranger adds "pay in 10 minutes or the job is gone", SO Buddy stops and thinks (determined face) and names what is wrong.
4. SO red flag 1: a job that charges YOU; red flag 2: a fake rush (the 10-minute deadline he was just given).
5. SO he busts the stranger: the shades fall off, the QR card drops, and the stranger runs.
6. SO the rule is "Real jobs pay YOU", which answers the hook, and Buddy asks you for your weirdest scam message. The last frame is the first frame again (same pose, phone lit), so it loops.

- Every link is a "so" or a "but". No "and then".
- Introduced before used: Buddy and his want come first ("Buddy wants his first job"); "A smooth stranger:" tags the speaker before his two lines; the 10-minute deadline is said (line 5) before it is flagged (red flag 2); the QR card is in the stranger's hand from the moment he asks for the fee and is what falls at the bust.
- The one ₹ amount (₹2,000) says what it is, who pays and how often: "Pay ₹2,000 once to get the job" (Buddy pays, once, to get hired). It is a made-up example ("A made-up story." is on screen in the setup). No sums, no growth, so no disclaimer is needed.
- The reveal is two things the viewer already saw and read: the fee for the job and the 10-minute deadline. Nothing new appears in the payoff except the closing rule "Real jobs pay YOU", which is the plain opposite of red flag 1.
- Ending answers the hook: the hook asks about a job offer that makes ME pay; the payoff says real jobs pay YOU, then hands the same "scam message" topic to the viewer as the comment question.
- Rules check: educational only, no product, bank, app or brand named, no real note artwork, no fear or hype words, no stats. The fake offer is shown as a scam, not as a return.
- Text: 24 lines (limit 30), at most 4 on screen at once, hook is 7 words. Every `.text()` string is written literally in `scene.py` (24 calls) and is in `meta.json` `on_screen` (24 lines).

## Scores (looking at the stills sheets as a stranger scrolling past)
| | /10 | Evidence |
|---|---|---|
| Hook | 9 | Frame 1: lit gold Buddy with a worried face and a glowing phone in a rainy bus stop, "A job offer" already up, lamp flicking on; the 3 lines land at 0, 0.8 s and 1.5 s and then hold 2 s. |
| Story | 9 | Chain above; each beat causes the next; the second red flag is the deadline he was just given; the QR card and the shades are planted before they fall. |
| Personality | 9 | Worried, sad, shocked, happy, grin, determined, smug and wink on story beats; the silver stranger has hex shades, a smooth grin, then a shocked face when the shades drop. |
| Motion and pacing | 8 | A new beat every 2 to 3 s: stranger walks in as a silhouette against the light box, Buddy's hop, the QR card, tick-tick of the deadline, two flags popping up, a camera punch and pull-back on "Busted!", shades and card dropping, the stranger running off. The camera drifts rather than moves hard (moody, as the style asks). |
| Readability | 8 | Big white Poppins with one gold key word, drop shadow, text sits over the dark facade and roof band; the "Busted!" slam is briefly cropped for 3 frames on the overshoot (the style's own slam). |
| Payoff | 8 | Gold "Busted!" hero with the shades and card dropping and the stranger running, then "Real jobs pay YOU." The dropped shades and card are small on the paving. |
| Polish | 8 | Wet paving with mirror puddles reflecting the gold, rain, brick and windows across the road, shuttered shops, headlight bokeh, blind stripes across the pair and the light box, grain. Weak spots: the street lamp bulb reads as a flat grey disc, and the lower third is empty paving (it is the area Instagram covers). |
| One idea | 9 | One idea: a real job never charges you to join. The two red flags are the two signs from the same pitch, not a checklist. |

## Checks and what I changed
- `--check 1,289,556,720`: all PASS (mean luma 0.15 to 0.21, blown 0 to 0.09%, crushed 31 to 42% against the style's 50%, text inside the safe area, about 24 to 25 s a frame on this 4-core CPU).
- Fixed along the way: the lamp bulb was keyed at 1 m instead of 0.22 m (a giant pale disc), the last frame had no text (exclusive end frame), the QR card was edge-on and tiny (now counter-rotated and larger), the stranger was cropped in the red-flag beats (camera now keeps both in), the light box and the far side-street glow were blown out (dimmed), and the dropped shades and card vanish before the loop so the last frame matches frame 1.
- Budget: motion blur off for the whole Reel, one blinds spot, one lamp spot, two rim spots, no haze and no steam. Set is about a dozen batched meshes plus the characters.

## Honest limits
- I did not render the full video. Frames I looked at: 1, 60, 100, 145, 170, 215, 235, 289, 330, 340, 410, 432, 500, 552, 556, 560, 576, 580, 600, 650, 700, 720. Frames between were not looked at, so exact timing of the stranger's walk-in (frames 130 to 186) and his run-off (574 to 645) is judged only from the keys and a few stills.
- The stranger is off-screen until about frame 150, so "A smooth stranger:" arrives while he is still walking in; that is on purpose (he enters as a silhouette on the light box) but I did not look at frames 150 to 168.
- I could not run the pipeline's own text check, so I compared the strings by count and by hand: 24 `.text()` calls = 24 `on_screen` lines. The `cta` field merges the last two on-screen lines.
- Frame time is about 25 s here, so there is room on slower machines; if one runs over, cut the 70 facade windows' lit glass first, then samples.
