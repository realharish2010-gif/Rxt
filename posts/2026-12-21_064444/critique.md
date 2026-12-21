# Critique: "Would you date him?" (Red flag, green flag, Retro 90s TV)

## 1. Story test (the words alone, as a stranger)

Hook and on-screen lines in order: WOULD YOU DATE HIM? / RED FLAG OR GREEN? / HIDDEN CAMERA / BUDDY'S FIRST DATE
with Silver. He wants a second. / He checks the prices first / GREEN FLAG: A plan, not cheap. / THE BILL ₹1,600
dinner for two / "My treat!" with next week's grocery money / RED FLAG: That was next week's food! / BUT SILVER SAYS
"Let's split it." ₹800 each. He says yes. / GREEN FLAG: Fair isn't stingy. / SECOND DATE? YES! / Comment a money
red flag you've seen / Follow RXT for better financial health.

Retold: Buddy is on a first date with Silver and wants a second one, SO a dating show judges his money moves on
hidden camera, BUT his first move looks cheap (he checks the prices first), SO it's green: a plan, not cheap; BUT
when the ₹1,600 bill for two comes he wants to impress her, SO he grabs it with next week's grocery money, SO it's
red: that was next week's food; BUT Silver says let's split it, SO he says yes and each pays ₹800, SO it's green
(the one people will argue about): fair isn't stingy; SO would she date him? Second date: yes. Now you: comment a
money red flag you've seen.

- Every link is a "so" or a "but": yes, no "and then".
- Each beat follows from the one before: the want (a second date) drives the "impress her" grab; Silver's offer is
  the answer to that grab; the second date answers the want.
- Introduced before use: Buddy and Silver are named and seen at the table (2.5 s) before Silver speaks (14.3 s); the
  bill (₹1,600, dinner for two) is on screen before the grocery money and the ₹800 split.
- Every ₹ amount: ₹1,600 = the dinner bill for two (Buddy grabs it); ₹800 = each one's half of that dinner (Buddy and
  Silver, each pays one coin on the bill on screen). Computed in code (1,600 / 2 = 800, asserted in scene.py).
- The reveal is a thing already shown: the final verdict is on the split of the same bill; nothing new in the payoff.
- The ending answers the hook: "Would you date him?" -> "Second date? Yes!" Then the genre's ask (comment a money red
  flag) and the brief's follow line.
- Rules: no product, brand, app or bank; no returns or growth; no fear words; a made-up example (said in the caption).
- Genre: three money moves, a big red or green reveal each with a funny one-line reason, one arguable verdict
  (splitting a first-date bill = green), light and not judgemental, ends on "comment a money red flag you've seen".
- Test lever: the hook is a question ("Would you date him?"), on screen from frame 1 and the first spoken words.

Story test: PASS.

## 2. Stills (frames 1, 40, 45, 110, 145, 150, 220, 289/290, 330, 340, 390, 432, 470/480, 540, 576, 610, 640, 690, 720)

| | Score | Evidence |
|---|---|---|
| Hook | 9 | Frame 45: Buddy has landed on the turntable under a giant pink heart arch, WOULD YOU / DATE HIM? (gold HIM?) reads through the bang; RED FLAG OR GREEN? lands on the third hit. A plain question, a dating show, a coin hero: clear in a second. |
| Story | 9 | One character with one want (a second date); each move causes the next (impress -> grab the bill -> Silver offers a split -> yes -> second date). A stranger can retell it from the words alone (above). |
| Personality | 8 | Buddy squints over the menu (145), grins as he grabs the bill (289), his face falls at the grocery line (330), gasps in the red studio (390), beams at the final green (576); Silver goes shocked, smug, happy, then winks at "second date?". |
| Motion and pacing | 8 | A cut every 1.5 to 2.7 s on the voice lines; the bill drops in and slides to Buddy, two coins land on it at 15.6 s, the arch flickers red-green-red before landing green, confetti, hops on each green. No still gap over 3 s. |
| Readability | 9 | `--check` PASS on 1, 60, 100, 150, 230, 300, 340, 390, 470, 520, 540, 600, 620, 640, 660, 700 (after fixing the plate width and the top margin); verdict lines sit on plates; faces stay under the text. |
| Payoff | 8 | Frame 576: GREEN FLAG on a green-flooded studio over a beaming Buddy with "₹800 each. He says yes." above and "Fair isn't stingy." under; then SECOND DATE? YES! over the two-shot at the table (640). |
| Polish | 8 | Two fully dressed sets with CRT scanlines, fringing, grain and PLAY; gold kept for coins, the key words and YES!. Weak spot: Silver's silver face goes a little pale under the warm restaurant light. |
| One idea | 9 | One date, one bill, three verdicts; no lists, two amounts in one chain. |

## 3. Film

Score: **8.5 / 10** (FILM_CHECK PASS).

- Opening: the white bang over the pink studio, coins flying, Buddy drops onto the turntable at 0.6 s in front of
  the heart arch; it says "dating show + money game" in a second. Second look at 2.5 s: a dip to the hidden-camera
  wide of the restaurant table (a new place, a new light).
- Professional look: the restaurant has a warm pendant key, cool window rims and a lit street outside; the studio has
  host light plus a coloured wash that changes with each verdict (pink, green, red, flicker, green, pink). Depth: booths
  and the pendant near the lens, shelves and the window behind; in the studio the bead curtain and heart behind,
  crates and a plant at the edges.
- Energy: build through the menu close and the first green flood; re-hook at 12.0 s (50%) with a smash to a high wide
  of the whole studio turning red; the peak at 17.0 s is a second smash to a low medium during the red-green flicker,
  a light hit and confetti on the green; release to the table two-shot and the frame-one view.
- Style: a studio crew: locked-off dollies, pedestal and crane moves, cuts between "the tape" and "the studio", a dip
  into the first clip, two smashes for the two big verdicts, no whips.
- Places: a 90s dating-show studio and a family restaurant: two locations a viewer would call different, each change
  motivated (the evidence on tape, the verdict in the studio).
- Shot list: full, wide, close, medium/low, medium/high, close, wide/high, medium OTS, medium/low, full, full: never
  three sizes in a row, no jump cuts.
- Continuity: the same `hero()` Buddy in both places, the same bill folder and coins through the date.
- End: the last shot returns to the frame-one view of the turntable under the pink heart, so the Reel loops.

## 4. Fixes made across the rounds

1. Voice: cut from 31.9 s to 21.1 s of speech so every line fits with pauses and a beat of silence before the final
   verdict.
2. The restaurant wide was on a 17 mm lens looking at the ceiling: now a set camera low past the plant.
3. FILM_CHECK FAILs: Buddy's body hid Silver in the over-the-shoulder (now a set camera off his shoulder, Silver lower
   in frame, clear of the text); the peak close-up was a thin set (added a bead curtain behind the heart, made it a
   low medium).
4. The menu held in his glove never showed: it is now a menu card standing in front of him that he peeks over.
5. The bill shot was a confusing top-down of the floor: now a high angle over the table with a bigger bill folder.
6. A verdict light's panel was visible as a white disc: all lights are now invisible to the camera.
7. The replay monitor was a grey box: rebuilt facing the camera with a blue screen and two coins on it.
8. `--check` FAILs: GREEN FLAG plates too wide (maxw 0.7), HIDDEN CAMERA tag above the safe top (moved down), the
   gold close-up too bright (restaurant exposure -0.55, 12 samples; frames now 25 to 32 s).

Verdict: PASS (hook 9, story 9, the rest 8 or more, film 8.5).
