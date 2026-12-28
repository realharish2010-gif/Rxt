---
name: RXT storytelling
description: How an RXT Reel's story, text and timing are built so people finish, rewatch and comment. Content only, nothing about the look.
scope: all
---

# RXT storytelling

The goal: **people watch to the end, rewatch, comment and share.** Our account is small, so
Instagram shows each Reel to ~100-200 strangers first and only pushes the ones they finish,
replay and share. This skill is about what the Reel says and when. The style decides the look.

**The genre "Viral Trend" is different** (Harish, 2026-12-23): it recreates a live internet trend as it is, and its
brief wins over everything below, story, ₹, length, text and ending rules included.

## A story that makes sense (Harish, 2026-12-07: "bad story, I don't understand it, it feels random")
The look is great; what loses people is a story whose beats don't connect. Every Reel must be a
real story where each moment is **caused by** the one before it.
- **Write the story spine first**, before any scene or text, as a chain of beats joined only by
  **"so"** or **"but"**, never "and then": "Buddy gets a raise, SO he plans to save it, BUT his
  friend pushes upgrades, SO the raise is gone, BUT he rewinds and saves first, SO he ends with
  ₹60,000." Put it in `meta.json` as `"spine"`. If two beats can only be joined by "and then",
  one of them is random: cut it or make it a consequence.
- **One character, one want, from the start.** By the end of the setup the viewer knows who the
  story is about, what they want and what's in the way. Everything after is about that want.
- **The hook is a promise; the ending keeps it.** The question or situation in the first seconds
  is exactly what the payoff answers, in so many words. Never end on a different point than the
  one you opened with.
- **Set up before you pay off, pay off what you set up.** Any person, number, object or place
  that matters later is shown earlier with a reason to care; anything you introduce comes back.
  Nothing appears out of nowhere at the end (no new character, rule or number in the payoff).
- **Introduce before you use.** Never show a name, label or number before the viewer knows what
  it is and why it matters ("Who is Rohan? Why ₹8 lakh?"). Say it in the line where it appears.
- **Every ₹ amount is a real thing** (Harish, 2026-12-08: "where is the ₹150 going? it doesn't
  say what it's spent on"). Each amount on screen names **what it buys or pays for, who pays and
  how often**, in the same line: "₹150 on a food-app snack every night", not "₹150 a day", "a
  daily tap", "small spends" or "a leak". Never leave money abstract; the viewer must be able to
  picture the thing being bought. If you add up several things, name each one.
- **The answer is one of the things you showed.** A reveal, culprit or twist must point at a
  concrete thing the viewer already saw (or that was clearly on screen in the setup), named in
  words. Never reveal a new amount or a vague category at the end.
- **The money point comes out of the story.** The turn should be a money choice the character
  makes (or avoids), and the payoff is its result. Don't bolt a lesson onto a story it doesn't
  follow from.
- **Show time and jumps clearly.** When time passes or the story rewinds, say so on screen
  ("3 months later", "Rewind: day 1") so the viewer never loses the thread.
- **A twist must be fair**: surprising, but it makes sense looking back, because the clues were
  there.

## The idea
- **Invent it every time**: your own story, characters, setting and structure, clearly different
  from the recent Reels in the brief (unless the brief says it is a sequel or a restyle; then
  follow the brief). When the brief names a **genre**, that is Harish's own creative direction:
  follow it closely and invent your new idea inside it.
- **One idea per Reel.** No numbered step lists or checklists. If a beat doesn't build toward
  the one payoff, cut it. **At most 30 lines of text on screen in total** (every entry in
  `meta.json` "on_screen", the disclaimer included).
- **A character with feelings.** Build it around the coin buddy, whose mood changes with the
  story (bored, worried, shocked, smug). Contrast (a rival, a crowd, a before and after) is the
  story.
- **Open a loop and pay it off at the very end**: raise a question in the first seconds, keep
  tightening it, and answer it in the last beat. That answer is the punchline and the last line of
  the video. Nothing is said or shown after it (Harish, 2026-12-22): no "Follow RXT", no comment
  question, no moral. **A loop ending**: the last picture flows back into the first so it replays.
- **Someone to send it to.** Write it for two real people, a viewer and the one person they would
  forward it to ("this is literally us"). A story about a relationship (friends, couples, parents,
  flatmates, bosses) gets sent; a lesson does not.
- Harish (2026-12-06): no live ₹ counters, no two-friends / same-salary comparisons and no
  guess-the-number Reels, except when the brief names the genre "The big number" or "Yaaru
  jeyippa? (Who wins?)".
- **"Yaaru jeyippa? (Who wins?)" has its own shape** (added 2026-12-22), and where it differs from
  this helper its brief wins: two characters who want the same thing and return every episode,
  16 to 19 seconds, at most 15 lines of text, the sum and both choices in the first frame, a turn
  near second 7, and at the end the exact answer, the new score and the next race as a question
  (Harish, 2026-12-28: a numbered series). No loop ending, no comment question and no "Follow RXT"
  in the video; those go in the caption.
- Relatable and fun beats preachy: humour, Indian everyday life, ₹ amounts.

## The opening
- **Hook in the first second**: text already on screen at frame 1, with motion from frame 1. A
  surprising number, a relatable POV, a question they want answered, a "wait for it". Hook text
  at most 7 words.
- The hook line **stays still and readable for at least 2 s** before anything replaces it.
  About 3 hits in the first ~2.5 s, roughly 0.9 s apart, one new text element at a time. Clear
  beats busy (Harish, 2026-12-02: "too flashy and fast, hard to understand").

## Pacing
- **Length: what the brief's LENGTH line says** (24 seconds or 15, Harish's switch). At 15 tell a
  smaller story, never the same one faster.
- After ~2.5 s, a medium pace: a new beat (a move, a reveal, a reaction) every 2 to 3 s, never
  a still gap over 3 s.
- Every line of text stays on screen at least 2 s (about 1 s plus 0.3 s per word) before the
  next replaces it. The payoff, which is the last line, holds about 2 to 2.5 s.
- Text is short: about 8 words on screen at once at most.
- Put a sound event on every visual hit (see `meta.json` "timeline" in the pipeline contract).

## The caption (`meta.json` "caption")
Like our winners: the first line is the hook as a question people want to answer in the
comments (about the people in the story), then 1 to 3 short lines (the disclaimer if growth is
shown), then one line that says who to send it to, then "Follow RXT for better financial health",
then **3 to 5 hashtags**. The asks live here, because the video ends on its punchline.
Every ₹ amount in the caption names what it is spent on, like on screen ("₹150 on a snack every
night × 30 = ₹4,500"), never a bare "₹150 a day".
No step-by-step lists.

## Before you finish, watch it like a viewer
First the **story test**, on the words alone: read the hook and the `on_screen` lines in order,
as someone who has never seen RXT, and write in `critique.md` what happens, beat by beat, joined
with "so" and "but". Check: is every link a "so" or a "but" (no "and then")? Does each beat
follow from the one before? Is every name, number and object introduced before it's used? For every ₹ amount, can you say what it buys and who pays, from the screen alone? Is the reveal a thing the viewer already saw, named in words? Does
the ending answer the hook? Does nothing new appear in the payoff? Fix the words until all are
yes, before working on the look.

Then look at the stills sheet as a stranger scrolling past and score each out of 10 in
`critique.md` with one line of evidence: hook, **story (does every beat follow from the last,
and could a stranger retell it?)**, personality, motion and pacing, readability, payoff,
polish, one idea. Fix the lowest and look again, until the hook and story are 9+ and the rest
8+ (or after 3 rounds, keeping the best version).
