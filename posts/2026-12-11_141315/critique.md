# Critique: "He brought ₹100 from 2006" (Low-poly World, Time traveller)

Judged from the stills sheet and single frames (frames 1, 31, 100, 145, 170, 289, 326, 333, 345, 400, 432,
480, 560, 576, 620, 640, 656, 700, 720) and the style's `--check` (PASS on 1, 333, 620, 700). Motion between
frames is judged from the keyframes, not watched as video.

## Story test (words alone)

Hook: "He brought ₹100 from 2006". On-screen lines in order: He brought / ₹100 / from 2006 / Back then: / ₹5 a chai /
Example prices, not exact. / ₹100 = / 20 chais / Today: / ₹20 a chai / 5 chais / His money / didn't shrink. /
Prices climbed / Money that / sits still / buys less / each year. / Give savings / a goal. / What did ₹5 / buy you /
as a kid? / Follow RXT / for better / financial health.

1. A coin buddy from 2006 lands in today's India with ₹100 (the hook), **so** the viewer wants to know what ₹100 from 2006 buys now.
2. "Back then a chai was ₹5, so ₹100 = 20 chais" (a tower of 20 clay cups builds up), **so** that is what he expects to buy, **but**
3. "Today a chai is ₹20", **so** his ₹100 = 5 chais (15 cups vanish, 5 are left), he is shocked, **but**
4. the chai seller's message: "His money didn't shrink. Prices climbed (while it sat still)", **so**
5. the tip: "Money that sits still buys less each year. Give savings a goal.", **so** he steps into his pod and vanishes, **so**
6. the question to us: "What did ₹5 buy you as a kid?", then the call to action.

Checks:
- Every link is a "so" or a "but" (no "and then"). Each beat follows from the one before (expectation, price shock, explanation, tip).
- Introduced before used: "He" is the buddy on screen in frame 1 and the hook names where he is from. "Back then" comes right after "from 2006".
  "Today" is introduced by the voice line "But today" and the label "Today:". The seller is on screen from frame 1 behind her stall.
- Every ₹ amount says what it buys: "₹5 a chai", "₹20 a chai", "₹100 = 20 chais", "₹100 = 5 chais", and "₹5" in the question is
  the same ₹5 chai. Who pays: the buddy, with his own ₹100 (the coin he holds).
- The reveal is a thing the viewer already saw: the chai price on the stall and the cup tower they watched shrink from 20 to 5.
  Nothing new appears in the payoff (no new number, character or rule).
- The ending answers the hook: the hook asks what ₹100 from 2006 is worth now; the answer is 5 chais instead of 20, and the tip says why.
- Numbers are labelled "Example prices, not exact." on screen for the whole price comparison. They are computed in `calc.py`
  (₹100 / ₹5 = 20, ₹100 / ₹20 = 5). No growth rate, no product, no brand, no promise.
- Words on screen at once: at most 7. 26 text lines in total (limit 30).

Weak spot: "while it sat still" is spoken but only "Prices climbed" is on screen at that moment; it is then spelled out on screen in the next
beat ("Money that sits still"), so nothing is lost.

## Scores

| Dimension | Score | Evidence |
|---|---|---|
| Hook | 9 | Frame 31 reads as a thumbnail: big buddy in a red beanie, a tea-garden stall, three stacked lines "He brought / ₹100 / from 2006" with ₹100 and 2006 in gold. Text is up and moving from frame 1. |
| Story | 9 | Expectation (20 chais), price shock (5 chais), explanation, one tip, question. A stranger could retell it in one breath. |
| Personality | 9 | The beanie buddy goes determined, grin, worried, sad, shocked, sad, smug, wink, with a hop on the reveal. The silver chai seller reacts (smug, grin, wink, waves on the CTA). |
| Motion and pacing | 8 | A new beat every 2 to 3 s: cups stacking 3.5 to 5.9 s, cups vanishing 9.0 to 10.7 s, reveal with camera punch at 10.85 s, text swaps, the walk to the pod, the vanish flash. Hook holds 3 s, reveal holds about 2.9 s, CTA holds 3 s. Camera moves are small and eased. |
| Readability | 9 | Heavy white type with gold key words over a deep blue sky band, all text inside y 0.12 to 0.62. Nothing sits on a face. At the reveal the "Today" line sits just above the beanie's pom (tight but clear). |
| Payoff | 8 | The 20-cup tower dropping to 5 cups next to "₹100 = 5 chais" is a clear visual proof. The vanish into the pod is brief and the pod itself is a plain faceted capsule, so it reads more as "gem-like pod" than a detailed time machine. |
| Polish | 8 | Consistent faceted look, warm sun with long shadows, vignette and grain, about 21 to 24 s a frame here. The pod is cut at the left edge in the early frames (partly hidden behind the buddy by design). Foreground is simple grass and rocks. |
| One idea | 9 | One thing only: money that sits still buys less every year (chai price, then vs now). |

All of the hook and story at 9, the rest at 8 or more. No further rounds needed.

## Notes for the pipeline
- Voice timing was checked with `python reels_blender.py voice` (8 lines, 21.9 s of speech in a 24 s Reel, no overlaps). Text and events are set to those times.
- Sound events sit on every text hit, the cup ticks, the thunk and pops as cups vanish, `reveal` then `boom` on "5 chais", `ding` on "Give savings a goal." and `whoosh` plus `boing` on the pod vanish.
- Music: `pretty-chill` (the track made for this genre), bpm 120.
- Not done on purpose: no full render, no changes outside this Reel's folder.
