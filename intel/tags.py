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


# the words directors use for an option without naming it exactly (from meta.json "levers")
SYNONYMS = {
    "hook_type": {"question": ["question"], "relatable situation": ["relatable"], "mystery or open loop": ["mystery", "open loop"],
                  "story cold open": ["cold open"], "myth to bust": ["myth"], "bold claim or hot take": ["bold claim", "hot take"],
                  "shocking number": ["number slam", "big number"], "challenge or dare": ["challenge", "dare"]},
    "structure": {"mini story with a twist": ["twist", "mini story"], "skit or dialogue": ["skit", "dialogue"],
                  "comparison": ["side by side", "versus", " vs "], "reveal or countdown": ["countdown", "reveal"],
                  "list or steps": ["round:", "list of"], "before and after": ["before/after"]},
    "cta_type": {"share or tag a friend": ["share", "send", "tag a friend"], "question to comment": ["comment"]},
}


def from_levers(levers):
    """Labels read from what the Reel's own director wrote in meta.json "levers". A stand-in until the
    tagging answers (it is often busy): whichever option (or one of its SYNONYMS)
    it names first; no match, no label."""
    out = {}
    for dim, opts in settings().items():
        said = (levers or {}).get(dim) if isinstance(levers, dict) else None
        if not isinstance(said, str) or not said.strip():
            continue
        text = f" {said.strip().lower()} "
        words = {o: [o.lower(), *SYNONYMS.get(dim, {}).get(o, [])] for o in opts if o != "none"}
        found = [(text.index(w), o) for o, ws in words.items() for w in ws if w in text]
        if found:
            out[dim] = min(found)[1]
    return out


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

        def ask(prompt, check):
            try:
                return main.gemini_json(prompt, check)
            except Exception as e:  # Gemini is often busy: Claude labels them instead, when it has room
                from . import ai
                ok, why = ai.claude_ready()
                if not ok:
                    raise
                print(f"Tagging: Gemini failed ({str(e)[:120]}), asking Claude")
                return ai.claude_json(prompt, "tagging", check=check)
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
Every caption ends with a standard "Follow RXT" line: ignore that line when you pick cta_type.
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
