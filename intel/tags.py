"""Tags each post's creative choices with a fixed vocabulary, so results can be grouped: hook type,
story structure, CTA type, topic cluster and objective. Gemini reads the hook, script and caption
(stored in content.json) and must pick from the lists below; anything else is dropped.
Batched (up to 20 posts a call) and asked at most twice per post; a call
that fails (Gemini busy or down) is not held against the posts. Tags are labelled as AI-made.
"""
import datetime as dt
import json

from . import content, store

TAXONOMY = {
    "hook_type": ["question", "bold claim or hot take", "shocking number", "relatable situation", "pov",
                  "story cold open", "challenge or dare", "myth to bust", "mystery or open loop", "list promise"],
    "structure": ["mini story with a twist", "skit or dialogue", "list or steps", "myth vs fact", "before and after",
                  "explainer", "comparison", "reveal or countdown", "pov scenario", "debate or opinion"],
    "cta_type": ["question to comment", "follow", "save", "share or tag a friend", "agree or disagree", "none"],
    "topic_cluster": ["budgeting", "saving", "emergency fund", "debt and loans", "credit", "insurance",
                      "investing and compounding", "spending habits", "scams and safety", "family and social money",
                      "income and salary", "about RXT"],
    "objective": ["entertain", "educate", "convert to follow", "promote RXT"],
}


RETRY_HOURS = 6  # after a failed call, wait this long before asking again (this runs every hour)


def settings():
    return {**TAXONOMY, **store.CFG.get("intel", {}).get("taxonomy", {})}


def run(ask=None):
    """ask(prompt, check) -> dict; defaults to the bot's Gemini helper (main.gemini_json)."""
    db = store.load(content.FILE)
    posts = db.get("posts", {})
    tax = settings()
    todo = {k: r for k, r in posts.items()
            if any(not (r.get("tags") or {}).get(d) for d in tax) and r.get("tag_answers", 0) < 2
            and (r.get("hook") or r.get("caption") or r.get("on_screen"))}
    if not todo:
        return
    if ask is None:
        import os
        if not os.environ.get("GEMINI_API_KEY"):
            print("GEMINI_API_KEY not set: posts stay untagged for now")
            return
        last = store.load("freshness.json").get("sources", {}).get("tagging", {})
        if last.get("error") and last.get("last_try") and \
                store.now() - dt.datetime.fromisoformat(last["last_try"]) < dt.timedelta(hours=RETRY_HOURS):
            print(f"Tagging failed at {last['last_try']}; trying again {RETRY_HOURS} hours after that")
            return
        import main
        ask = main.gemini_json
    keys = list(todo)[:20]
    items = {}
    for k in keys:
        r = todo[k]
        items[k] = {"format": r.get("format"), "genre": r.get("genre"), "hook": r.get("hook"),
                    "script": (r.get("on_screen") or r.get("voiceover") or [])[:30],
                    "cta": r.get("cta"), "caption": (r.get("caption") or "")[:600]}
    lists = "\n".join(f"- {d}: exactly one of {opts}" for d, opts in tax.items())
    prompt = f"""You label Instagram posts from a personal-finance education brand so their results can be compared.
For each post id pick, from the fixed lists only:
{lists}
Judge from the hook (first line), the on-screen script and the caption. Use the exact option wording.
Posts: {json.dumps(items, ensure_ascii=False)}
Return ONLY JSON: {{"<post id>": {{{", ".join(f'"{d}": "..."' for d in tax)}}}}}"""
    try:
        got = ask(prompt, lambda d: isinstance(d, dict))
    except Exception as e:
        print("::warning::Tagging failed:", e)
        store.mark("tagging", False, str(e))
        store.save(content.FILE, db)
        return
    for k in items:  # only an answer counts as a try
        posts[k]["tag_answers"] = posts[k].get("tag_answers", 0) + 1
    n = 0
    for k, t in (got or {}).items():
        if k not in posts or not isinstance(t, dict):
            continue
        tags = posts[k].setdefault("tags", {})
        for d, opts in tax.items():
            v = str(t.get(d, "")).strip().lower()
            match = next((o for o in opts if o.lower() == v), None)
            if match:
                tags[d] = match
        posts[k]["tags_by"] = "gemini"
        n += 1
    store.save(content.FILE, db)
    store.mark("tagging", True, f"{n} posts tagged")
    print(f"Tagged {n} posts")
