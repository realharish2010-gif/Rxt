# Intelligence layer

Built in stages (plan: the "RXT intelligence engine: audit and plan" doc in the project thread).
Kept apart from posting: nothing in here can stop or delay a post.

## Stage 3: analytics (done)

| Piece | File | What it does |
|---|---|---|
| Content database | `content.py` -> `analytics/intel/content.json` | One record per published post: topic, hook, on-screen script, voiceover, spine, caption, CTA, format, length, genre, style, slot/time, audience. Copied from the Reel folder before posts/ prunes it. `record` = `full` (script read) or `partial`. |
| Collector | `collect.py` -> `snapshots.json`, `account.json`, `capabilities.json` | Every 4 h (`.github/workflows/intel.yml`). Each post read once per checkpoint (1 h, 1 d, 3 d, 7 d, 28 d); every metric marked measured / pending / unavailable; late checkpoints marked missed. Account: followers, reach and views by followers vs non-followers, link taps. Call budget per run; pauses 6 h when Instagram limits us. |
| Tags | `tags.py` | Gemini labels hook type, structure, CTA type, topic cluster and objective from fixed lists (labelled AI-made). |
| Analysis | `analyze.py` -> `analysis.json`, `analysis.md` | Each post vs the median of the previous 20 posts of its format at the same age; group effects (genre, style, length, slot, hook, structure, CTA, topic) shrunk toward typical with confidence labels; leaders; format trend; growth checks with evidence, likely cause, action and how it will be measured. |
| Backfill | `backfill.py` | One-time: publish log, Reel folders (also pruned ones from git history), legacy insights.json / reel_views.json readings marked `"from": "legacy"`. |
| Freshness | `store.py` -> `freshness.json` | Last try / last success / error for each source. |

What Instagram does not provide (so it is never shown as measured): retention curves, per-Reel
profile visits and follows, follower vs non-follower split per post, audience demographics under
100 followers. Estimated values (watch-through, rates, follows from Reels) are labelled as such.

Run: `python -m intel run` (collect + tag + analyse), `python -m intel analyse`, `python -m intel backfill`.
Tests: `python -m unittest tests.test_intel` (Instagram faked).

Needs: `IG_TOKEN` with `instagram_manage_insights` and `IG_USER_ID` (already set), `GEMINI_API_KEY` for tags.

## Stage 4: learning engine (done)

`learn.py`, run after every analysis (no AI, no Instagram calls):

| Output | What it holds |
|---|---|
| `hook_judge.json`, `hook_contests.json` | The blind hook judge's own test (can it tell our old hits from our flops?) and every hook contest (`hooks.py`) |
| `learning/beliefs.json` | For each goal (views vs typical, shares and saves per 1,000 reached, watch-through) and each option of each lever (hook type, structure, CTA, topic, length, hook features read from the words: number, question, "you", length; style, slot): shrunk effect, 80%/95% range, Reels behind it, confidence. Account-wide and per genre, every genre alike; a genre's estimate starts from the account-wide one. |
| `learning/strategy.json` | Lean in / ease off (only at medium or high confidence), what to test next (least-tried options), per-genre calls, winners' characteristics. Steers how a Reel is told, never which genre or style runs. |
| `learning/decisions.jsonl` | Every strategy change with evidence (post ids), estimate, range, confidence, check-back date; check-backs 14 days later on the Reels made since ("held" / "did not hold"). |
| `reports/learning-<date>.md` | Weekly (Mondays) and whenever the strategy changes. `python -m intel report` writes one now. |

## Stage 5: Instagram trend intelligence (done)

`trends_ig.py`, every 3 days (inside the 4-hourly job; `python -m intel trends` forces it):
viral-format Reels of 18 public accounts across niches (Business Discovery; hits = 1.8x their
own account's usual likes+comments), grouped into named formats by Gemini; Instagram trend
write-ups found by a web-grounded Gemini search (sources kept); news, holidays, politics and
broad trends filtered out. Each format: structure, why it works, hook pattern, evidence (observed
/ reported, dated, linked), lifecycle stage with history, 10 factor scores marked observed or
predicted, confidence. The best formats not used in the last 14 days become opportunities
(3 hooks, script, direction, caption, CTA, fitting genres, window). Accounts are in
config `intel.trend_accounts` (default list in the code). Hashtag search stays off: Meta's
Public Content Access feature is required and this app does not have it.

## Stage 6: connected to every Reel (done)

`brief.py` adds one block to every Reel brief (all genres, all styles): account-wide and
genre learning, one deliberate test, up to 2 fitting format opportunities, and the idea-scoring
step (3 concepts scored on 8 criteria, saved in meta.json as `idea_scores` and `levers`).
The content database picks these up, marks the opportunity used, and analysis groups results by
format used and test. Reels never get news or search trends (main.py, reels3d.py); carousels
keep their news and general-trend types.

## Which AI (2026-12-13)
Trend research (with Claude's own web search), format scoring and the Reel ideas run on **Claude**
(Claude Code headless, same `CLAUDE_CODE_OAUTH_TOKEN` as the Reels, model `intel.claude_model`,
default sonnet), see `intel/ai.py`. Claude gets no file or shell access: an empty temp folder, web
tools only for research, JSON answers checked by code. **Gemini is the backup** when Claude isn't
set up, fails, or the weekly Claude budget is spent. Costs go to `analytics/intel/claude_usage.json`
and count toward the Reels' weekly budget (`reels3d.week_spend`). Tagging stays on Gemini.
Set `intel.ai` to anything but `"claude"` to use Gemini only. Actions > Intelligence > Run workflow
with "trends" ticked redoes the research at once.
