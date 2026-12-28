# Reel genres

Each `.md` file here (except this one) is one Reel genre: Harish's own kind of Reel. The first
line is the genre's name after `# `; everything below it is the prompt, a creative brief Claude
follows to invent a brand-new Reel. Genres are about the story and content only, never the look.

Add, edit or delete them on the dashboard's **Genres** page, or here in the repo. File names are
the genre's id: lowercase letters, numbers and dashes. Pick a genre per Reel slot on the Slots
page, or for one Reel on New post. "Bot decides" takes turns through all of them.

"Yaaru jeyippa? (Who wins?)" (`who-wins.md`) is a series: the same two characters, Kaasu and Velli,
return every time with their own voices (`voice.py` CAST), and it never shows investment growth
(`genres.NO_GROWTH`). Its Reels are numbered episodes with a running score, and each ends on the next race
(`series.py`, Harish, 2026-12-28). Only episodes that were posted count.

"Viral Trend" (`viral-trend.md`) recreates one live internet trend as it is (`viral.py`). It takes its trends from
the trend engine (`intel/discover.py`), looks at real examples first, and skips its turn when no trend is good
enough. The 30-line cap, money point and house format do not apply to it: every Reel has one light money mention, not necessarily in the opening (Harish, 2026-12-23). Its results next to the other genres
are on Analytics (`intel/viral_results.py`).

The money-claims rules (config.json "rules") and the 30-line cap always still apply.
