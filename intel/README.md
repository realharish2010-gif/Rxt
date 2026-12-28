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

## Stage 5: creative pattern engine (rebuilt 2026-12-23)

Learns HOW successful short videos work, in any niche, instead of listing popular formats. One round a day
inside the intelligence job (`python -m intel trends` forces one, `python -m intel due` says if one is due):

| Step | File | What it does |
|---|---|---|
| Panel | `panel.py` -> `panel.json` | About 90 very popular public accounts (1 million followers or more, checked on every read) in 25 unrelated niches plus Tamil Nadu ones, read in turns: 16 a round, a quarter of them trend starters, the rest one niche after the other. Business Discovery gives views, likes, comments, caption and cover for all of them, and the video file for about half (not when downloads are off or the sound is licensed). A hit did 2x its own account's usual views, with likes to match; an ordinary video comes from the same account. Reading stops at 55% of Instagram's hourly allowance. Every 3 weeks a web search brings new accounts of 2 million or more that started a trend, and the least useful leave (few hits, never first with a pattern others then used); the accounts Harish already had always stay. |
| Watching | `watch.py` | Measures the picture (cuts, shot length, movement, light, colour) with ffmpeg and lets Gemini Flash-Lite watch it with sound (500 videos a day free; the full Flash models only allow 20 questions a day, which carousels and tagging need). The AI isn't told which videos were hits. Gemini busy: Claude looks at frames, at most 6 a day. Hits and ordinary videos take turns, so even a short round can compare. A round that watched less than half is due again 4 hours later, starting with the accounts it missed; a video that fails 3 times is left alone. No file: cover and caption only, counted as half. Files are deleted at once. Up to 3 of our own Reels a round are watched the same way. |
| Camera movement | `movement.py` | No AI: follows points in the picture (OpenCV) and sorts each shot into push-in, pull-back, sideways, up or down, still or shaky. Gemini gets the result with the video, and it is kept under `measured.camera`. Checked 2026-12-27 on 14 of our own Reels against their shot lists: 117 of 140 shots right (84%; its limits were tuned on some of the same Reels). Most misses are very slow push-ins called still, or crane moves called a push-in or pull-back. "Shaky" was only checked with shake added to our shots. |
| Patterns | `patterns.py` -> `videos.json`, `patterns.json` | AI sorts the notes into subject-free techniques in six categories (attention, storytelling, editing, visual, psychology, format). When most of the library was seen in one video only, entries that work for the same reason are joined (every 5 days at most), so their videos count together. Everything else is counted: lift (share in hits / share in ordinary videos, only among videos watched in full), stage by posting date (watching, emerging, accelerating, mainstream, saturated, declining), confidence (never above low from one niche), evidence with links and dates. Videos older than 120 days drop out. |
| Ideas | `trends_ig.py` -> `trends/opportunities.json` | Every 3 days, the strongest patterns become ideas in RXT's voice (3 hooks, script, direction, caption, CTA, genres). |

Config `intel`: `creative_accounts`, `creative_hits`, `creative_ordinary`, `creative_every_hours`,
`trend_hit_at`, `trend_accounts` (more accounts, always kept), `trend_local_accounts`.
`trends/formats.json` is the old format catalogue, kept for the record; nothing reads it.
Tests: `python -m unittest tests.test_creative`.

## Camera and effects (2026-12-23)

`camera.py` -> `learning/camera.json`, after every analysis, no AI and no Instagram calls. Every Reel leaves a
`film.json` (shots, moves, cuts, effects). Its choices are sorted into nine questions (opener, first framing, first
cut, pace, main move, angles, cuts, hits, opening explosion) and compared on our own results: opening choices on
viewers kept past 3 s, the rest on watch-through, all on views. `block()` goes into EVERY Reel's brief, remakes
included: what worked, our habits to break, proven editing and camera patterns from other people's hits, and one
camera test per Reel. The director is free with camera and effects, and never with art or quality:

- the brief lists what is locked;
- `render.lock` (every style's `render.py`) holds the finished video to full size, 11 samples or more and the best denoiser;
- `reels_blender.keep_art` puts back any shared style file a Reel changed.

Tests: `python -m unittest tests.test_camera`. Learning page > Camera and effects shows the results.

## Stage 6: connected to every Reel (done)

`brief.py` adds one block to every Reel brief (all genres, all styles): account-wide and
genre learning, one deliberate test, up to 2 fitting ideas from the pattern engine, and the idea-scoring
step (3 concepts scored on 8 criteria, saved in meta.json as `idea_scores` and `levers`).
The content database picks these up, marks the opportunity used, and analysis groups results by
format used and test. Reels never get news or search trends (main.py, reels3d.py); carousels
keep their news and general-trend types.

## Which AI (2026-12-13)
Sorting creative patterns, the web search for new accounts and the Reel ideas run on **Claude**
(Claude Code headless, same `CLAUDE_CODE_OAUTH_TOKEN` as the Reels, model `intel.claude_model`,
default sonnet), see `intel/ai.py`. Claude gets no file or shell access: an empty temp folder, web
tools only for research, JSON answers checked by code. **Gemini is the backup** when Claude isn't
set up, fails, or 85% of the weekly Claude budget is spent (`RESEARCH_SHARE`): the rest is kept for making Reels.
Only work that is part of a Reel being made (hook contest, story techniques and concept check, studying a trend)
may use all of it (`claude_ready(making=True)`). Costs go to `analytics/intel/claude_usage.json`
and count toward the Reels' weekly budget (`reels3d.week_spend`). Tagging stays on Gemini.
Set `intel.ai` to anything but `"claude"` to use Gemini only. Actions > Intelligence > Run workflow
with "trends" ticked redoes the research at once.

## Viral trends from the whole internet, and their real hook in half of the Reels (2026-12-23)

`discover.py`, a round every 3 days (`python -m intel scouts` or the workflow's `scouts` tick forces one):

1. **Scouts**: 9 research agents, each with its own part of the internet (TikTok, Instagram, Shorts, communities,
   memes, phrases, India, the rest of the world, creative industries). 3 go out per round, side by side, those that
   waited longest first. The watched accounts (panel.py) are one source: the opening words of their hits are leads.
2. **Check**: another agent that did not find the trend looks for itself: real, exact wording, stage, how worn out,
   how long it stays current. It merges doubles and re-checks live trends every 4 days. Only confirmed ones go live.
3. **Adapt**: up to 4 ways to use each, across genres, with our story built around the trend (`CARRY`). A line that lost the recognisable words is thrown away.
4. **Into the Reel**: `for_reel` picks up to 4 different live trends. The hook contest writes its lines on them
   (`hooks.py`), the director gets the winner's exact words (`reels3d.brief`), and `used_in` checks the finished Reel.
   On a trend turn using one is the default (Harish, 2026-12-23): the director drops it only when the result would be really bad, after
   trying the spare ones, and the run's log says why. A trend rests for 10 Reels and is used at most 3 times while there
   are enough others. Any genre may use any trend.
5. **Learn**: results are grouped by trend, by kind of hook, and with/without one (`learn.py`: viral, viral_element,
   viral_trend), and `learned` moves the ranking. Instagram gives no profile visits or follows per Reel, so those
   can't be used; "completion" is average watch time against length.

Data: `trends/live.json`. Settings (config `intel`): `discover_every_hours` 72, `discover_scouts_per_round` 3,
`discover_rest_reels` 10, `discover_max_uses` 3. Its Claude use counts toward the weekly Reel budget,
but has its own part of it (`scout_budget_usd`, $6 a week, `ai.scout_pot`): nothing else may spend that part, so the search
still runs when Reels and other research have used the rest (Harish, 2026-12-27).

## Trend or our own hook (openings.py, 2026-12-28)

Harish: half of the Reels open on a trend, half on a hook of our own (a shocking ₹ amount, a character already in trouble,
a question people need answered). `openings.draw` decides per Reel and keeps the two even overall, per slot and per genre;
the log line's `opening` says how the Reel really opened. Viral Trend always keeps its trend, Who wins? never gets one, Rich
for a night keeps its own first frame; these, remakes and hand-picked Trends ideas are outside the mix. After 20 measured
Reels (8 of each at least) `openings.compare` looks at views and early skips: a clear winner gets 7 in 10, else it stays half
and half. Result: `openings.json`, shown on Analytics.

## Viral Trend genre (viral.py, 2026-12-23)

Recreates one live trend as it is, instead of using it as the way into a finance story. `discover.for_reel(direct=True)`
ranks the trends, `viral.study` looks at real examples just before the Reel is made, and `viral.brief` replaces the whole
director's brief. `trend_sound.py` lets Instagram add the trend's own recording from its library while posting
(`trend_sound.json`: has that ever worked here?). `viral_results.py` writes `viral_trend.json`: this genre next to all others.

## Story techniques and the check that an idea is new (2026-12-23)

`recipe.py`: two story techniques from `patterns.json` go into each Reel (not camera or effects, see `camera.py`), about
3 in 10 Reels try one we have hardly used. Before directing starts, one Claude writes 3 concepts and another compares
them with our last 12 Reels in place, story, camera and look; repeats are turned down (`variety.json`). How each
technique did on our own Reels is in `pattern_results.json` and decides how often it is used.
