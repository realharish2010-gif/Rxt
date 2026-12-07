# Critique: "Salary Aunty at the wedding" (watched as a stranger scrolling past)

Based on stills at frames 1, 106, 168, 196, 346, 421, 427, 496, 590, 626 and 630, plus the style's `--check` (all PASS:
exposure 0.46 to 0.48, no blown or crushed areas, text inside the safe area, no overlaps, 27 to 28 s a frame).
I judged motion from the keyframes and the stills, not from a rendered video, because the brief says not to render it.

| Area | Score | Evidence |
|---|---|---|
| Hook | 9 | Frame 1 already has "“Beta, salary kitna?”" (3 words) huge on screen, a stern Aunty with angry brows and a gasping buddy, with a dramatic push-in and guests turning at 0.9 s. It holds 2.7 s. A viewer knows the situation instantly and wants to know the answer. |
| Personality | 9 | Buddy changes mood (wow, think, happy) at story beats. Relatives have faces that change: stern, jaw-drop "o", smile. The uncle pops in with a toy flat and it tips over at the payoff. Affectionate: Aunty ends up smiling. |
| Motion and pacing | 8 | New beat every 2.4 to 2.8 s: hook, silence zoom, uncle pop, lean-in, breath, payoff, coin burst, question. Eased camera moves only, no cuts. Every beat has a sound event. Slightly quiet around 10 to 13 s (breath beat), which is deliberate tension. |
| Readability | 8 | Cream text with dark outline on a blurred warm background. Hero and line text are big and clear. The coral and mint tags and the CTA are smaller and sit over the garlands, but still legible at thumbnail size and all inside the safe area. |
| Story and payoff | 8 | Question opened at 0 s, answered at 12.9 s (61%): "I pay myself first", with ₹5,000 × 12 months = ₹60,000 shown as a 12-coin tower, so the tower height matches the number. Ends with "Which relative is yours?" and a loop: the last frame equals frame 1. |
| Polish | 8 | Consistent golden-hour tabletop look, shallow depth of field, buddy sharp and unmodified, ₹ glyph renders, Indian grouping. Small flaws: the crowd is a little busy behind buddy and the tipped flat is partly cut by the left edge. |
| One idea | 9 | One idea only: stay calm and pay yourself first. No checklist, no counters, no comparison pair, no guess-the-number. 15 text lines (limit 30). |

## Rules check
- Educational, no returns shown: only plain saving (₹5,000 × 12 = ₹60,000, asserted in `scene.py`), labelled "Example" and "Just saving, no returns." so no growth disclaimer is needed.
- No real brands, logos, celebrities, products or notes. "Sharma ji" is a generic family-comparison phrase.
- No fear or hype. Elders are shown affectionately.
- Every on-screen string is written literally in `scene.py` and listed in `meta.json`.

## Fixes made during the passes
1. Round 1: buddy was cut off at the left edge and the uncle's flat floated over buddy's head. Moved the cast, made the flat a standing toy that tips over at the payoff.
2. Round 2: buddy's raised hand covered Aunty's eye in the hook frame. Swapped the wow pose to left arm up.
3. Round 3: small text was too tiny, so it was moved to the `label` role. Added a disappearing tower, uncle and flat at the end so the loop is clean. Switched motion blur off and samples to 24 to stay under 35 s a frame.

Result: hook 9, all others 8 or higher. Done after 3 rounds.
