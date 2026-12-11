# Critique: "Kiran's food-app dinners as a coin stack" (3D Coin City, genre: The big number)

## 1. Story test (words only: hook and `on_screen` in order, as a stranger)

Hook: "Guess the number before it shows."

1. A coin character called Kiran spends **₹10,000 a month on food-app dinners**, SO someone asks
   "What if it went into a coin stack?" (the pile of takeaway boxes turns into a stack of gold coins).
2. BUT saving ₹10,000 a month is **₹1,20,000 a year**, and **25 years of that puts in ₹30,00,000**, SO
   the real question is what happens when you add an **assumed 12% a year**.
3. BUT nobody is told the answer: the Reel **freezes on "Comment your guess"**, SO the stack climbs
   year by year with a live ₹ counter, passing **₹10 lakh (year 7)** and **₹1 crore (year 22)**.
4. SO it ends on **₹1,60,00,064 after 25 years**, which answers the hook's "guess the number", and
   closes with "Low or high? Comment A or B" and "Follow RXT for better financial health".

Checks:
- Every link is a "so" or a "but" (no "and then"): yes.
- Every name, number and object is introduced before it is used: Kiran is named in the first beat,
  ₹10,000 comes with "a month on food-app dinners", ₹1,20,000 comes with "a year", ₹30,00,000 with "in 25
  years", 12% with "Plus an assumed ... a year". The boxes on screen from frame 1 are the dinners.
- Every ₹ amount says what it is, who pays and how often, from the screen alone: ₹10,000 a month on
  food-app dinners (Kiran pays); ₹1,20,000 a year (that same money, saved); ₹30,00,000 in 25 years (what
  goes in); the counter is the stack's value at each year-end (the label says "Year 7", "Year 22").
- The reveal is a thing the viewer saw: it is the coin stack they watched climb, and its height is in
  true proportion (36 of 36 coins; the put-in stack is 7 coins = ₹30,00,000 of ₹1,60,00,064).
- Ending answers the hook; nothing new appears in the payoff (the only new bit is the comment
  question, which is the call to action).
- Maths comes from `calc.py` (₹1,20,000 saved at the end of each year, growth of an assumed 12% a year,
  compounded yearly) and is listed in `meta.json` under `calc`. The assumed-rate line is on screen
  from the moment "12% a year" appears until the reveal number goes, with "Saved once a year,
  compounded yearly."
- Honest caveat: the first spoken line promises "the number" before the viewer knows which number;
  the next beat (about 4 s later) defines it. I judged that fair, since the guess is asked again
  just before the reveal.

## 2. Stills sheet (scored as a stranger scrolling past)

| Aspect | Score | Evidence |
|---|---|---|
| Hook | 9 | Frame 1 and the cover (1.5 s): the buddy, the lit rooftop city and "Guess the number / before it shows" are all in view, text is on from frame 1 and stays 2.3 s, with the opening coin burst and ring. |
| Story | 9 | Each beat follows from the last (box pile swaps to a coin stack, plain total, assumed growth, freeze, climb, reveal); a stranger can retell it in one breath. |
| Personality | 9 | Kiran's face changes with the story: smug, happy, bored, wink, worried, wink at the freeze, shocked at the reveal, grin, wink at the end. |
| Motion and pacing | 8 | A new beat every 2 to 3 s; the climb is 2.9 s of per-year coin drops with ticks; the stack height is proportional. Honest note: the three spoken lines in the middle are short and the climb has no voice (3.6 s of music and sound effects, no speech). |
| Readability | 8 | The type zone is darkened a little in the grade, so white text reads over the windows; the three small disclaimer lines are small but legible and sit above the tower top. Self-check: no overlaps, text inside the safe zone. |
| Payoff | 9 | ₹1,60,00,064 pops with confetti and rays, the buddy goes shocked then grin, and the stack towers over the 7-coin one. |
| Polish | 8 | Wet reflective floor, layered hazy skyline, bulbs and boxes give a real place; the mirror puddle shows a large buddy reflection at the bottom (inside the area Instagram covers, so not a problem). Frames take about 29 s on 4 cores (budget 35 s). |
| One idea | 9 | One saving, one number, one question. 24 lines of text in `on_screen` (limit 30); no step list. |

Fixed after the first look: a dark, empty city (too much black, windows too thin) became lit layered
towers; render time dropped from about 80 s to about 29 s a frame (lighter far-tower shader, no
motion blur, fewer towers); the "Year 7" label stayed up too long, so it now ends as the counter
moves on; text was too close to the top edge and the milestone label touched the big number.

## 3. What I could not check here
- I did not render the full video, so I have not seen the motion, only stills (frames 1, 19, 46,
  100, 222, 230, 300, 335, 400, 405, 450, 470, 505, 519, 520, 535, 540, 560, 650, 700, 719).
- The sound (music, effects, voiceover mix) is made by the pipeline; I only checked that the voice
  lines fit their slots (`voice` reports all lines fit, 18.5 s of speech in 24 s).
- The `text_check` that compares `scene.py` strings with `meta.json` is run by the pipeline; I checked
  every string by hand (each `.text()` is a literal and appears in `meta.json`, the yearly counter
  values are in `calc`).
