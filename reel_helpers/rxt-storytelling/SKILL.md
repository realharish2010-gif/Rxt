---
name: RXT storytelling
description: How an RXT Reel's story, text and timing are built so people finish, rewatch and comment. Content only, nothing about the look.
scope: all
---

# RXT storytelling

The goal: **people watch to the end, rewatch, comment and share.** Our account is small, so
Instagram shows each Reel to ~100-200 strangers first and only pushes the ones they finish,
replay and share. This skill is about what the Reel says and when. The style decides the look.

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
- **Open a loop and pay it off late**: raise a question in the first seconds, answer it at
  60-80%. **A loop ending**: the last moment flows back into the first so the Reel replays.
- Harish (2026-12-06): no live ₹ counters, no two-friends / same-salary comparisons and no
  guess-the-number Reels, except in the genre "The big number" when the brief names it.
- Relatable and fun beats preachy: humour, Indian everyday life, ₹ amounts.

## The opening
- **Hook in the first second**: text already on screen at frame 1, with motion from frame 1. A
  surprising number, a relatable POV, a question they want answered, a "wait for it". Hook text
  at most 7 words.
- The hook line **stays still and readable for at least 2 s** before anything replaces it.
  About 3 hits in the first ~2.5 s, roughly 0.9 s apart, one new text element at a time. Clear
  beats busy (Harish, 2026-12-02: "too flashy and fast, hard to understand").

## Pacing
- **Length 14 to 24 seconds.** Short enough to rewatch.
- After ~2.5 s, a medium pace: a new beat (a move, a reveal, a reaction) every 2 to 3 s, never
  a still gap over 3 s.
- Every line of text stays on screen at least 2 s (about 1 s plus 0.3 s per word) before the
  next replaces it. The payoff and the last line each hold about 2.5 to 3 s.
- Text is short: about 8 words on screen at once at most.
- Put a sound event on every visual hit (see `meta.json` "timeline" in the pipeline contract).

## The caption (`meta.json` "caption")
Like our winners: the first line is the hook as a question people want to answer in the
comments, then 1 to 3 short lines (the disclaimer if growth is shown), then **3 to 5 hashtags**.
No step-by-step lists.

## Before you finish, watch it like a viewer
Look at the stills sheet as a stranger scrolling past and score each out of 10 in
`critique.md` with one line of evidence: hook (must be 9+), personality, motion and pacing,
readability, story and payoff, polish, one idea. Fix the lowest and look again, until the hook
is 9+ and the rest 8+ (or after 3 rounds, keeping the best version).
