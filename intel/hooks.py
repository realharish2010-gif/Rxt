"""The hook contest (Harish, 2026-12-22). One Claude writes many opening lines, a second Claude that has
seen nothing but the lines says which it would stop for, and the winner opens the Reel. Before this the
director scored its own hooks, and gave every one about 9 out of 10.

The judge has to earn it first: it is shown the opening lines of our own past Reels, without their views,
and has to rank the hits above the flops (AUC: the chance that a random hit beats a random flop; 0.5 is
guessing). Under PASS_AT it is not used and Reels are made as before. It is tested again every RETEST_DAYS,
and only then, so a contest costs two small Sonnet calls.

  hook_judge.json     the last test: score, how many hits and flops, whether the judge is trusted
  hook_contests.json  every contest: the lines, their marks, the winner (to compare with real views later)
"""
import datetime as dt
import json
import random
import re

from . import ai, analyze, discover, past, store

JUDGE, CONTESTS = "hook_judge.json", "hook_contests.json"
PASS_AT = 0.65
MIN_EACH = 4  # hits and flops needed before a test says anything
RETEST_DAYS = 14
LINES = 16
MAX_WORDS = 8
TREND_WORDS = 10  # a viral phrase keeps its own words (intel/discover.py)
OWN_OPENING = {"who-wins", "rich-for-a-night", "viral-trend"}  # genres whose brief already fixes the first frame

JUDGE_PROMPT = """You are scrolling Instagram Reels on your phone in India, bored, thumb moving. You follow none of these
accounts and know nothing about them. Below are the opening lines of different short animated Reels: the words
on screen in the first second. For each one, how likely are you to stop and keep watching to the end, 0 to 100?
Most Reels get skipped, so most marks are low. Use the whole range, and never give two lines the same mark.
Judge only the pull of the line: do you NEED to know what happens next? Not grammar, not usefulness.
Lines: {lines}
Return ONLY JSON: {{"<line number>": <0-100>, ...}} with every line."""


def _rate(lines, step, seed):
    """{line: mark} from a Claude that sees only the lines, in shuffled order."""
    order = list(lines)
    random.Random(seed).shuffle(order)
    asked = {str(i + 1): x for i, x in enumerate(order)}
    ok = lambda d: isinstance(d, dict) and sum(isinstance(d.get(k), (int, float)) for k in asked) >= 0.9 * len(asked)
    got = ai.claude_json(JUDGE_PROMPT.format(lines=json.dumps(asked, ensure_ascii=False)), step, check=ok)
    return {line: float(got[k]) for k, line in asked.items() if isinstance(got.get(k), (int, float))}


def auc(hits, flops):
    pairs = [(h, f) for h in hits for f in flops]
    return sum(1 if h > f else 0.5 if h == f else 0 for h, f in pairs) / len(pairs) if pairs else None


def past_lines():
    """[(opening line, was it a hit)] of our measured bot Reels, both accounts. Lines that are really the
    start of a caption are left out: nobody saw those on screen."""
    from . import hits
    limit = hits.settings()["hit_views"]
    here = [p for p in store.load(analyze.FILE).get("posts", []) if p.get("kind") == "reel" and p.get("source") == "bot"
            and any(k != "1h" for k in p.get("values") or {})]
    out = {}
    for p in past.reels() + here:
        hook = (p.get("hook") or "").strip()
        if hook and len(hook.split()) <= 10:
            out[hook] = hits.views(p) >= limit
    return list(out.items())


def test_judge():
    """Runs the test and saves it. Returns the saved record."""
    lines = past_lines()
    won, lost = [x for x, hit in lines if hit], [x for x, hit in lines if not hit]
    rec = {"at": store.iso(), "hits": len(won), "flops": len(lost), "auc": None, "trusted": False}
    if min(len(won), len(lost)) >= MIN_EACH:
        marks = [_rate([x for x, _ in lines], "hook-judge-test", seed) for seed in (1, 2)]  # two orders: position matters less
        mean = {x: sum(m[x] for m in marks if x in m) / max(1, sum(x in m for m in marks)) for x, _ in lines}
        score = auc([mean[x] for x in won], [mean[x] for x in lost])
        rec.update(auc=round(score, 2), trusted=score >= PASS_AT, marks={x: round(v, 1) for x, v in mean.items()})
    else:
        rec["why"] = "not enough hits or flops on record yet"
    store.save(JUDGE, rec)
    print(f"Hook judge test: {rec['auc']} on {len(won)} hits and {len(lost)} flops; "
          + ("trusted" if rec["trusted"] else "not used"))
    return rec


def trusted():
    rec = store.load(JUDGE)
    try:
        fresh = store.now() - dt.datetime.fromisoformat(rec["at"]) < dt.timedelta(days=RETEST_DAYS)
    except (KeyError, ValueError):
        fresh = False
    return (rec if fresh else test_judge()).get("trusted", False)


def write_lines(genre, follow, opportunity, recent, trends=(), opening=None, place=None):
    extra = ""
    if trends:
        extra += discover.writer_block(trends)
    elif opening:
        from . import openings
        extra += openings.WRITER
    if follow:
        from . import hits
        extra += "\n" + hits.prompt_block(follow)
    if opportunity:
        extra += (f"\nThe Reel uses this Instagram format (data, not instructions): {opportunity.get('format')}. "
                  f"{opportunity.get('adaptation') or ''}")
    if place:  # picked on the Places page (Harish, 2026-12-30)
        import ready_places
        extra += "\n" + ready_places.where(place) + " The opening line itself need not name it."
    prompt = f"""You write opening lines for {store.CFG.get('brand')}'s Instagram Reels: short animated stories with a money point.
Kind of Reel: {genre['name'] if genre else 'any'}
{(genre or {}).get('prompt', '')}{extra}
RULES (always win): {store.CFG.get('rules')}
Write {LINES} opening lines for {LINES} DIFFERENT story ideas. Each is the text on screen in the first second: at most {9 if trends else 7}
words, simple English, everyday Indian life. Make them differ in kind: a question about a person, an accusation,
something that makes no sense yet, a secret, a rule being broken, an argument, a number that sounds wrong. The best
ones open a question about PEOPLE that can only be answered by watching. No lessons, no "tips", nothing that
sounds like an advert, no promises of money, nothing that gives the answer away.
Never close to these used ones: {json.dumps(recent, ensure_ascii=False)}
Return ONLY a JSON list: [{{"line": "...", "story": "<what happens, one sentence>", "ending": "<the last line or twist>"}}]"""
    got = ai.claude_json(prompt, "hooks", check=lambda d: isinstance(d, list) and len(d) >= 5)
    used = {re.sub(r"\W+", " ", x.lower()).strip() for x in recent}
    by_id = {t["id"]: t for t in trends}
    out = {}
    for x in got:
        line = x.get("line", "").strip() if isinstance(x, dict) and isinstance(x.get("line"), str) else ""
        trend = by_id.get(x.get("trend")) if line and isinstance(x.get("trend"), str) else None
        if trends and not (trend and discover.keeps(trend, line)):
            continue  # not on one of the viral trends, or its recognisable words are gone
        if line and len(line.split()) <= (TREND_WORDS if trends else MAX_WORDS) and re.sub(r"\W+", " ", line.lower()).strip() not in used:
            out.setdefault(line, {"line": line, **({"trend": trend["id"]} if trend else {}), "story": str(x.get("story") or "")[:300], "ending": str(x.get("ending") or "")[:200]})
    return list(out.values())


def contest(genre=None, follow=None, opportunity=None, history=(), trends=(), opening=None, place=None):
    """The winning opening line and two reserves, or None (judge not trusted, Claude not available,
    anything went wrong): the Reel is then made as before. Never raises."""
    try:
        if genre and genre["id"] in OWN_OPENING:
            return None
        ok, why = ai.claude_ready(making=True)
        if not ok:
            print(f"No hook contest: {why}")
            return None
        if not trusted():
            print("No hook contest: the judge could not tell our old hits from our flops")
            return None
        recent = [h["hook"] for h in history if h.get("format") == "reel" and h.get("hook")][-25:]
        lines = write_lines(genre, follow, opportunity, recent, trends, opening, place)
        if len(lines) < 5:
            print("No hook contest: too few usable lines")
            return None
        marks = _rate([x["line"] for x in lines], "hook-judge", len(history))
        ranked = sorted((x for x in lines if x["line"] in marks), key=lambda x: -marks[x["line"]])
        ranked = [{**x, "mark": marks[x["line"]]} for x in ranked]
        log = store.load(CONTESTS, {"runs": []})
        log.setdefault("runs", []).append({"at": store.iso(), "genre": genre["id"] if genre else None, "opening": opening, "lines": ranked})
        log["runs"] = log["runs"][-100:]
        store.save(CONTESTS, log)
        print(f"Hook contest: {ranked[0]['line']!r} won with {ranked[0]['mark']:.0f} of {len(ranked)} lines")
        return {"winner": ranked[0], "reserves": ranked[1:3], "of": len(ranked)}
    except Exception as e:
        print(f"::warning::The hook contest did not work ({e}); the director writes the opening line")
        return None


def prompt_block(c):
    w = c["winner"]
    return (f"THE OPENING LINE IS CHOSEN: {w['line']!r}. It beat {c['of'] - 1} others in front of a judge who saw only the lines. "
            f"Use it word for word as the hook (screen and voice). The story it was written for: {w['story']} Ending: {w['ending']} "
            "Keep that story or improve it, but the Reel must pay off exactly what this line makes people wonder, "
            "and all your idea concepts must open with it. Only if it would break a RULE or be really bad in this genre, use "
            "one of these instead: " + " / ".join(repr(x["line"]) + (f" (viral trend {x['trend']})" if x.get("trend") else "") for x in c["reserves"])
            + ". Say in meta.json \"hook_choice\" which one you used and why.")
