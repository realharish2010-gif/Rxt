"""Instagram carousel bot: a content calendar of up to 3 posts a day (see slots.py).
   python main.py due        -> is a calendar slot due now? prints today's schedule
   python main.py generate   -> Gemini writes it, Playwright renders slides
   python main.py publish    -> posts the latest generated carousel to Instagram
   python main.py crosspost  -> also posts the Reel just published to Facebook / YouTube (crosspost.py)
   python main.py preview [template ...] -> renders sample slides for each template into previews/
   python main.py learn      -> measures posts that are 3+ days old (see learning.py)
   python main.py trends     -> refreshes news, search trends and competitor patterns (see trends.py)
   python main.py weekly     -> writes last week's recap and opens it as a GitHub issue (see weekly.py)
   python alerts.py failed|recovered|health -> failure alerts as GitHub issues (see alerts.py)

The calendar's Reel slot (config.json "reels") posts a 3D Reel that Claude makes (reels3d.py)
instead of a carousel; Gemini never makes Reels. generate and publish handle both formats.
"""
import datetime as dt
import html
import json
import os
import pathlib
import random
import re
import shutil
import subprocess
import sys
import time

import requests

import genres
import learning
import promo
import slots
import trends

ROOT = pathlib.Path(__file__).parent
CFG = json.loads((ROOT / "config.json").read_text())
POSTS = ROOT / "posts"
LATEST = POSTS / "latest.json"
HISTORY = ROOT / "history.json"
PUBLISHED = POSTS / "published.json"  # log of every carousel sent to Instagram
TEMPLATES = ROOT / "templates"  # one HTML slide design per file; a different one is used each post
DEFAULT_CAPTION_STYLE = (
    "Structure: (1) one hook line that restates the carousel's main idea; "
    "(2) two or three short plain-language sentences adding useful context; "
    "(3) one friendly question that invites readers to comment; "
    "(4) the line 'Save this for later and share it with someone who needs it.'; "
    "(5) on the last line, 6 to 8 relevant hashtags mixing broad and specific ones. "
    "Keep it under 900 characters, use at most two emojis, no hype, and never promise "
    "results or give personal advice."
)
GRAPH = os.environ.get("IG_GRAPH", "https://graph.facebook.com/v27.0")  # check Meta docs for the current version


def ask_gemini(past, learnings="", voice=None):
    n = CFG["slides"]
    prompt = f"""You write Instagram carousels for {CFG['brand']}.
Business and audience: {CFG['niche']}
Voice: {voice or CFG['voice']}
Rules: {CFG.get('rules', '')}
Topics already covered (do not repeat): {past[-40:]}

{learnings}

Pick ONE fresh, specific, genuinely useful topic. Write a carousel with exactly {n} slides:
- slide 1: a scroll-stopping hook as the title (max 9 words); body is a short teaser (max 15 words)
- slides 2 to {n - 1}: one idea each; title max 6 words, body max 25 words
- slide {n}: call to action: {CFG['cta']}; keep it short
Also write the Instagram caption. {CFG.get('caption_style', DEFAULT_CAPTION_STYLE)}
Return ONLY JSON: {{"topic": "...", "slides": [{{"title": "...", "body": "..."}}], "caption": "..."}}"""

    def check(data):
        assert len(data["slides"]) == n, "wrong slide count"

    return gemini_json(prompt, check)


# On 2026-12-27 Gemini never answered and the midday run hung until GitHub's 6-hour limit: Google's
# library waits forever unless it is told otherwise. A normal answer takes 5-40 seconds.
GEMINI_TIMEOUT = 180  # seconds one request may stay silent before the next model is asked
GEMINI_GIVE_UP = 20 * 60  # seconds after which a carousel draft gets no further round of tries


def gemini_client():
    from google import genai

    return genai.Client(api_key=os.environ["GEMINI_API_KEY"],
                        http_options={"timeout": GEMINI_TIMEOUT * 1000})  # the library counts in milliseconds


def gemini_json(prompt, check=None):
    """Ask Gemini for JSON, trying backup models if the preferred one fails.
    Harish (2026-12-19, fix 10): an answer the caller's check turns down (check returns False)
    now counts as a failure, so the next model gets a try instead of a badly shaped answer
    breaking the code later; and a model Google has retired (404) is dropped for the rest of the run.
    A model that stays silent for GEMINI_TIMEOUT counts as a failure too."""
    client = gemini_client()
    last_error = None
    for model in list(candidate_models(client)):  # a copy: retired models are removed as we go
        try:
            r = client.models.generate_content(
                model=model,
                contents=prompt,
                config={"response_mime_type": "application/json"},
            )
            data = json.loads(r.text)
            if check and check(data) is False:  # checks either assert (None) or return True/False
                raise ValueError("the answer was not in the shape asked for")
            print("Used model:", model)
            return data
        except Exception as e:  # overloaded, retired model, bad JSON
            print(f"Model {model} failed: {e}")
            last_error = e
            if "404" in str(e) and "NOT_FOUND" in str(e) and model in _MODELS and len(_MODELS) > 1:
                _MODELS.remove(model)  # retired: not tried again in this run
    raise last_error


_MODELS = []  # the model list is fetched once per run, not before every Gemini call


def _model_version(name):
    """(3, 8) for gemini-3.8-flash; lite models after the full one of the same version."""
    m = re.search(r"gemini-(\d+)(?:\.(\d+))?", name)
    major, minor = (int(m.group(1)), int(m.group(2) or 0)) if m else (0, 0)
    return (major, minor, "lite" not in name, "preview" not in name and "exp" not in name)


def candidate_models(client):
    """Preferred model first, then other available Gemini flash models as backups, newest first
    (fix 10: Google lists older models first, so the cap of 4 used to keep retired ones)."""
    if _MODELS:
        return _MODELS
    names = [os.environ.get("GEMINI_MODEL", "gemini-3.8-flash")]
    found = []
    try:
        for m in client.models.list():
            n = m.name.replace("models/", "")
            can_generate = "generateContent" in (getattr(m, "supported_actions", None) or ["generateContent"])
            if "flash" in n and can_generate and n not in names and n not in found:
                if not any(x in n for x in ("image", "tts", "live", "audio", "embedding")):
                    found.append(n)
    except Exception as e:
        print("Could not list models:", e)
        return names  # not cached: try listing again on the next call
    found.sort(key=_model_version, reverse=True)
    _MODELS[:] = (names + found)[:4]
    # each full Flash model answers only 20 free questions a day, Flash-Lite 500: with it as the last backup the
    # rules check, carousels and tags still get an answer when the others are used up or busy (2026-12-24)
    _MODELS.extend([n for n in found if re.fullmatch(r"gemini-[\d.]+-flash-lite", n) and n not in _MODELS][:1])
    return _MODELS


def available_templates():
    """Templates to rotate through: config.json "templates" if set, else every templates/*.html."""
    found = sorted(f.stem for f in TEMPLATES.glob("*.html"))
    wanted = CFG.get("templates") or found
    names = [t for t in wanted if t in found]
    if not names:
        sys.exit("No slide templates found in templates/")
    return names


def pick_template(history):
    """Shuffle through the templates: each one is used once (in random order) before any
    repeats, and never the same design two posts in a row. TEMPLATE=<name> forces one."""
    names = available_templates()
    forced_tpl = os.environ.get("TEMPLATE", "").strip()
    if forced_tpl:
        if forced_tpl not in names:
            sys.exit(f"Unknown template {forced_tpl!r}. Choose from: {', '.join(names)}")
        return forced_tpl
    used = [h["template"] for h in history if h.get("template") in names]
    cycle = set()  # templates already used in the current round
    for t in used:
        if t in cycle:  # round broke early (templates list changed or a forced pick)
            cycle = set()
        cycle.add(t)
        if len(cycle) == len(names):
            cycle = set()
    choices = [t for t in names if t not in cycle]
    if used and len(choices) > 1:
        choices = [t for t in choices if t != used[-1]] or choices
    return random.choice(choices)


def render(data, outdir, template="spray"):
    from playwright.sync_api import sync_playwright

    tpl = (TEMPLATES / f"{template}.html").read_text()
    c = CFG["colors"]
    n = len(data["slides"])
    names = []
    logo = ROOT / "logo.png"
    if logo.exists():
        import base64
        logo_html = '<img class="abs logo" src="data:image/png;base64,' + base64.b64encode(logo.read_bytes()).decode() + '">'
    else:
        logo_html = '<div class="abs logo-text">' + html.escape(CFG["brand"]) + '</div>'
    halftone = (ROOT / "assets" / "halftone.svg").read_text()
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=os.environ.get("CHROMIUM_PATH") or None)
        page = browser.new_page(viewport={"width": 1080, "height": 1350})
        for i, s in enumerate(data["slides"], 1):
            kind = "hook" if i == 1 else "cta" if i == n else "content"
            progress = "".join(f'<i class="{"on" if j <= i else ""}"></i>' for j in range(1, n + 1))
            values = {
                "KIND": kind, "TITLE": html.escape(s["title"]), "BODY": html.escape(s["body"]),
                "LOGO": logo_html, "HALFTONE": halftone, "NUM": str(i), "TOTAL": str(n), "PROGRESS": progress,
                "NUM2": f"{i:02d}", "TOTAL2": f"{n:02d}",
                "BRAND": html.escape(CFG["brand"]), "HANDLE": html.escape(CFG["handle"]),
                "BG": c["bg"], "ACCENT": c["accent"], "TEXT": c["text"], "MUTED": c["muted"],
            }
            doc = tpl
            for k, v in values.items():
                doc = doc.replace("{{" + k + "}}", v)
            page.set_content(doc, wait_until="networkidle")
            page.evaluate("document.fonts.ready")
            path = outdir / f"slide_{i}.jpg"
            page.screenshot(path=str(path), type="jpeg", quality=92)
            names.append(path.name)
        browser.close()
    return names


def today():
    return dt.datetime.now(dt.timezone.utc).date().isoformat()


def forced():
    return os.environ.get("FORCE_PUBLISH", "").strip().lower() in ("1", "true", "yes")


def published_log():
    return json.loads(PUBLISHED.read_text()) if PUBLISHED.exists() else []


def write_carousel(history, chosen, notes):
    """Gemini writes the carousel. A trend-tied post gets a second Gemini pass (a fact-check
    for news, a rules/taste/accuracy check for general trends) and is rewritten with the
    problems listed; if it still fails, the post becomes a plain educational one. A promotional
    post gets the same treatment, with a check that it claims nothing about RXT beyond the facts."""
    trend = chosen.get("trend")
    promo_angle = chosen.get("promo_angle")
    if promo_angle:
        chosen["content_type"] = "promotional"
    general = bool(trend) and trend.get("format") == "general trends"
    if trend and trend.get("format") in ("news content", "general trends"):
        chosen["content_type"] = trend["format"]
    feedback = ""
    for check_round in range(3 if trend or promo_angle else 1):
        learnings = learning.prompt_block(chosen)
        if promo_angle:
            learnings += "\n\n" + promo.prompt_block(promo_angle, CFG["slides"]) + feedback
        elif general:
            learnings += "\n\n" + trends.general_prompt_block(trend, CFG["slides"]) + feedback
        elif trend:
            learnings += "\n\n" + trends.prompt_block(trend, CFG["slides"]) + feedback
        if notes:
            learnings += ("\n\nOpening and format techniques working for similar finance accounts right now "
                          "(borrow the technique only, never their content or claims):\n"
                          + "\n".join(f"- {n}" for n in notes[:5]))
        voice = (promo.settings()["voice"] if promo_angle
                 else trends.general_settings().get("voice") if general else None)
        data, began = None, time.monotonic()
        for attempt in range(6):
            try:
                data = ask_gemini([h["topic"] for h in history], learnings, voice)
                break
            except Exception as e:  # bad JSON, rate limit, wrong slide count
                print(f"Gemini attempt {attempt + 1} failed: {e}")
                if time.monotonic() - began > GEMINI_GIVE_UP:  # silent, not just busy: fail now, so the alert goes out
                    print("::warning::Gemini is not answering; giving up on this run")
                    break
                time.sleep(30 * (attempt + 1))
        if data is None:
            sys.exit("Could not generate a carousel")
        if not (trend or promo_angle):
            return data
        try:
            if promo_angle:
                ok, problems = promo.check(data, gemini_json)
            else:
                check = trends.vibe_check if general else trends.fact_check
                ok, problems = check(data, trend, gemini_json)
        except Exception as e:
            ok, problems = False, [f"review could not run: {e}"]
        if ok:
            print("Review passed")
            return data
        print("Review failed:", problems)
        feedback = ("\n\nA reviewer rejected the previous draft for these reasons; fix all of them:\n"
                    + "\n".join(f"- {x}" for x in problems))
    # still failing: drop the trend / promo angle and write an educational post in the same topic area
    kind = "Promotional" if promo_angle else trend.get("format", "Trend")
    print(f"::warning::{kind} post still failed review after two rewrites, "
          "writing an educational post instead")
    if trend:
        trends.mark_used(trend["id"])
    chosen.update(angle="educational", trend=None, promo_angle=None)
    if chosen["content_type"] in ("news content", "general trends", "promotional"):
        chosen["content_type"] = "simple explainer"
    return write_carousel(history, chosen, notes)


def current_slot():
    """(slot, planned time) this run is for, from the calendar step; empty outside the calendar."""
    return os.environ.get("SLOT", "").strip(), os.environ.get("POST_TIME", "").strip()


def already_made():
    """True when latest.json is this slot's post for today and has not gone out yet (a rerun
    after a failed publish, or a draft waiting for approval). Once it is posted, a forced run
    for the same slot (e.g. a second "extra" post) makes a new one instead of reusing it."""
    slot, _ = current_slot()
    if not (slot and LATEST.exists()):
        return False
    last = json.loads(LATEST.read_text())
    if not (last.get("slot") == slot and last.get("local_day") == slots.local_day() and not last.get("posted")):
        return False
    # a format picked by hand that the waiting post doesn't match (e.g. a Reel asked for while an
    # unposted carousel from an earlier failed run sits there) gets a new post, not the old one
    forced = os.environ.get("FORMAT", "").strip().lower()
    waiting_is_reel = (last.get("format") or "carousel") == "reel"  # a queued single "image" counts as non-Reel
    if forced in ("reel", "carousel") and waiting_is_reel != (forced == "reel"):
        print(f"::notice::The waiting unposted {last.get('format') or 'carousel'} is replaced: a {forced} was picked by hand")
        return False
    return True


def queued_due():
    """True when this slot will post an entry from queue/queue.json (no need for news or trends)."""
    import queued
    import reels
    slot, _ = current_slot()
    if not slot:
        return False
    history = json.loads(HISTORY.read_text()) if HISTORY.exists() else []
    local = slots.local_day()
    return queued.due(slot, local, reels.reels_today(history, local), reels.settings()["per_day"]) is not None


def generate():
    # first, before anything Claude wrote can run: take the render helpers' token into this
    # process only (render_farm.load_token; the step itself has no git credentials)
    import render_farm
    render_farm.load_token()
    restyling = bool(os.environ.get("RESTYLE", "").strip())
    if restyling and not load_restyle(os.environ["RESTYLE"]):
        # never fall back to a brand-new Reel (it could auto-publish something nobody asked for)
        raise SystemExit("RESTYLE names no Reel with a meta.json in posts/: nothing made")
    # "Make this Reel" on the Trends page (Harish, 2026-12-14): a Reel built on one Instagram format opportunity
    opp_id = os.environ.get("OPPORTUNITY", "").strip()
    opportunity = None
    if opp_id and restyling:
        raise SystemExit("Pick either a remake (RESTYLE) or a Trends opportunity (OPPORTUNITY), not both: nothing made")
    if opp_id:
        from intel import trends_ig
        opportunity = trends_ig.get_open(opp_id)
        if not opportunity:
            last = json.loads(LATEST.read_text()) if LATEST.exists() else {}
            if (last.get("opportunity") == opp_id and not last.get("posted")
                    and last.get("slot") == current_slot()[0] and last.get("local_day") == slots.local_day()):
                # a rerun after a failed publish: this idea's Reel is already made and waiting, publish retries it
                print(f"The Reel for {opp_id} is already made and waiting to publish ({last.get('folder')})")
                return
            # never fall back to some other Reel nobody asked for
            raise SystemExit(f"OPPORTUNITY {opp_id!r} is not an open Reel opportunity any more (used or expired): nothing made")
    # "Make a Reel here" on the Places page (Harish, 2026-12-30): a Reel that happens in one ready-made place
    place_id = os.environ.get("PLACE", "").strip()
    place = None
    if place_id:
        import ready_places
        if restyling or opp_id:
            raise SystemExit("Pick only one of a remake (RESTYLE), a Trends opportunity (OPPORTUNITY) and a place (PLACE): nothing made")
        place = ready_places.picked(place_id)
        if not place:
            raise SystemExit(f"PLACE {place_id!r} is no ready-made place (any more): nothing made")
        last = json.loads(LATEST.read_text()) if LATEST.exists() else {}
        if last.get("place") == place_id and not last.get("posted") and last.get("run_id") and last["run_id"] == os.environ.get("GITHUB_RUN_ID"):
            print(f"The Reel in {place_id} is already made and waiting to publish ({last.get('folder')})")  # a rerun after a failed publish
            return
    if already_made() and not (restyling or opportunity or place):
        print("This slot's carousel already exists, skipping (publish will retry it)")
        return
    if LATEST.exists():
        last = json.loads(LATEST.read_text())
        if not last.get("posted"):
            print(f"::warning::Replacing a carousel that was never posted: {last.get('topic')}")
            if last.get("spare") and not (last.get("blocked") or {}).get("refused"):
                import reserve
                reserve.put_back(last)
            else:
                import rejected
                rejected.keep_draft(last)  # a finished Reel stays watchable (Harish, 2026-12-28)
            if last.get("queued"):
                import queued
                if (last.get("blocked") or {}).get("refused"):  # the same file would only be refused again
                    queued.mark_failed(last["queued"], slots.local_day(), "Instagram refused this video file")
                    print(f"Queued post {last['queued']!r} is not tried again: Instagram refused its video file")
                else:
                    queued.put_back(last["queued"])  # our own post goes back in the queue, not lost
    history = json.loads(HISTORY.read_text()) if HISTORY.exists() else []
    slot, post_time = current_slot()
    local = slots.local_day()
    if not (restyling or opportunity or place) and post_queued(history, slot, post_time, local):
        return
    # plan this post from what has worked so far (content type, hook, topic area, template)
    # and from today's safe news/search trends and what works for similar accounts
    def plan_post():
        trend_info = trends.current()
        if trend_info:
            trend_info["share"] = trends.settings()["share"]
            trend_info["general_share"] = trends.general_settings()["share"]
        chosen, why = learning.plan(history, available_templates(), lambda: pick_template(history), trend_info,
                                    slot=slot or None, today=slots.types_today(history, local),
                                    want=slots.slot_choice(slot, local).get("type") if slot else None)
        if os.environ.get("TEMPLATE", "").strip():
            chosen["template"] = pick_template(history)  # validates and returns the forced one
        return chosen, why, (trend_info.get("patterns") or {}).get("notes") or []

    old_trends = not trends.current() and reel_planned()  # skipped by the trends step: this slot makes a Reel
    chosen, why, notes = plan_post()
    made = make_reel(history, chosen, why, slot, post_time, local, opportunity, place=place)
    if made:
        return
    if restyling:   # a remake is a Reel or nothing, never an unrelated carousel
        raise SystemExit("The Reel could not be remade in the new style (Reels off, today's Reel cap, or the render failed): nothing posted")
    if place:       # the same for a Reel in a picked place
        raise SystemExit(f"The Reel in {place['title']} ({place_id}) could not be made: nothing posted")
    if made is False:  # a Reel slot whose own Reel could not be made: a spare one goes out (Harish, 2026-12-22)
        import reserve
        if reserve.use(history, slot, post_time, local):
            return
        print("::warning::No spare Reel is ready either; posting a carousel in this slot instead")
    if old_trends and refresh_trends_now():  # the carousel gets today's trends, as if it had been planned
        chosen, why, notes = plan_post()
    data = write_carousel(history, chosen, notes)

    now = dt.datetime.now(dt.timezone.utc)
    day = now.date().isoformat()
    # a fresh folder per run (date + time) so a rerun never overwrites slides that
    # Instagram or the raw.githubusercontent.com cache may still be serving
    folder = now.strftime("%Y-%m-%d_%H%M%S")
    outdir = POSTS / folder
    outdir.mkdir(parents=True, exist_ok=True)
    template = chosen["template"]
    print("Template:", template)
    tags = {d: chosen[d] for d in learning.DIMENSIONS}
    tags["angle"] = chosen["angle"]
    if chosen.get("promo_angle"):
        tags["promo_angle"] = chosen["promo_angle"]
    if chosen.get("trend"):
        t = chosen["trend"]
        tags["trend"] = {k: t.get(k) for k in ("id", "headline", "source", "link", "published", "format")}
        trends.mark_used(t["id"])
    tags["hook"] = data["slides"][0]["title"]
    tags["format"] = "carousel"
    tags["local_day"] = local
    if slot:
        tags.update(slot=slot, post_time=post_time)
    names = render(data, outdir, template)

    repo = os.environ.get("GITHUB_REPOSITORY", "owner/repo")
    base = f"https://raw.githubusercontent.com/{repo}/main/posts/{folder}"
    LATEST.write_text(json.dumps({
        "day": day, "folder": folder, "topic": data["topic"], "template": template, **tags,
        "plan_reasons": why,
        "caption": (data["caption"].strip() + "\n\n" + CFG.get("caption_footer", "")).strip(),
        "urls": [f"{base}/{n}" for n in names], "run_id": os.environ.get("GITHUB_RUN_ID"), "posted": False,
    }, indent=2))
    history.append({"day": day, "topic": data["topic"], "template": template, **tags})
    HISTORY.write_text(json.dumps(history, indent=2))

    # keep only the newest post folders (about a week at 3 a day) so the repo stays small
    import rejected
    import reserve
    keep = reserve.folders() | rejected.folders()  # spare and rejected Reels wait longer than a week
    folders = sorted(d for d in POSTS.iterdir() if d.is_dir() and d.name not in keep)
    for old in folders[:-21]:
        shutil.rmtree(old)
    print("Generated:", data["topic"])


def post_queued(history, slot, post_time, local):
    """Posts one of our own uploads (or a ready-made Reel) from queue/queue.json in this slot
    when one is due (see queued.py). Returns True when it did, so nothing new is generated."""
    import queued
    import reels
    queued.prune(local)
    while True:
        item = queued.due(slot, local, reels.reels_today(history, local), reels.settings()["per_day"])
        if not item:
            return False
        now = dt.datetime.now(dt.timezone.utc)
        folder = now.strftime("%Y-%m-%d_%H%M%S")
        outdir = POSTS / folder
        outdir.mkdir(parents=True, exist_ok=True)
        kind, files = queued.kind(item), [ROOT / m for m in queued.media(item)]
        try:
            if kind == "reel" and item.get("source") == "upload":
                queued.prepare_reel(files[0], outdir, item.get("cover_ms", 1000))
            elif kind == "reel":  # a ready-made Reel already made for Instagram: used as it is
                shutil.copyfile(files[0], outdir / "reel.mp4")
            else:
                names = queued.prepare_images(files[:10], outdir)
        except queued.BadMedia as e:
            print(f"::warning::Queued post {item['id']!r} cannot be posted ({e}); "
                  "it is taken out of the queue and the slot gets a normal post")
            shutil.rmtree(outdir, ignore_errors=True)
            queued.mark_failed(item["id"], local, e)
            continue
        break
    fmt = "reel" if kind == "reel" else ("carousel" if len(files) > 1 else "image")
    caption = (item.get("caption") or "").strip()
    topic = item.get("topic") or caption.split("\n")[0][:80] or f"Our own {fmt}"
    tags = {d: item[d] for d in learning.DIMENSIONS if item.get(d)}
    tags.update(angle=item.get("angle", "educational"), format=fmt,
                hook=item.get("hook") or caption.split("\n")[0][:120], local_day=local)
    if kind == "reel":
        tags["reel_style"] = item.get("reel_style", "ready-made")
        if item.get("trial") in ("auto", "manual"):  # a trial Reel, see reels.TRIAL_STRATEGY
            tags["trial"] = item["trial"]
    if item.get("source") == "upload":
        tags["source"] = "upload"
    if slot:
        tags.update(slot=slot, post_time=post_time)
    template = item.get("template") or ("own upload" if item.get("source") == "upload" else "reel")
    post = {
        "day": now.date().isoformat(), "folder": folder, "topic": topic, "template": template, **tags,
        "plan_reasons": {"format": f"our own post from the queue ({item['id']}"
                                  + (f", added by {item['added_by']})" if item.get("added_by") else ")")},
        "caption": (caption + "\n\n" + CFG.get("caption_footer", "")).strip(), "queued": item["id"],
        "run_id": os.environ.get("GITHUB_RUN_ID"), "posted": False,
    }
    if kind == "reel":
        post["cover_ms"] = item.get("cover_ms", 1000)
    else:
        repo = os.environ.get("GITHUB_REPOSITORY", "owner/repo")
        post["urls"] = [f"https://raw.githubusercontent.com/{repo}/main/posts/{folder}/{n}" for n in names]
    LATEST.write_text(json.dumps(post, indent=2, ensure_ascii=False))
    history.append({"day": now.date().isoformat(), "topic": topic, "template": template, **tags})
    HISTORY.write_text(json.dumps(history, indent=2))
    queued.mark_used(item["id"], local, folder)
    print(f"Using the queued {fmt} {item['id']!r}: {topic}")
    return True


def load_restyle(folder):
    """{"folder", "meta"} of an earlier Reel to remake in another style (RESTYLE), or None."""
    import re
    folder = folder.strip()
    if not folder:
        return None
    meta = POSTS / folder / "meta.json"
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}_\d{6}", folder) or not meta.is_file():
        print(f"::warning::Can't remake {folder!r} in another style: no such Reel with a meta.json in posts/")
        return None
    return {"folder": folder, "meta": json.loads(meta.read_text())}


def make_reel(history, chosen, why, slot, post_time, local, opportunity=None, spare=False, place=None):
    """Makes this slot's post a Reel when the calendar says so (reels.choose_format). Returns
    True when it did, None when this isn't a Reel slot, and False when it is one but the Reel did not
    pass its reviews and quality check (the slot then uses a spare Reel or posts a carousel).
    spare: make one for the reserve instead (reserve.py): no slot, and it returns what would have been
    saved as the latest post, {"post", "history"}, without touching latest.json or history.json.
    place: the ready-made place it was asked to happen in (ready_places.picked)."""
    import reels
    import reserve
    posts = learning.scored(learning.measured_posts(reels=True))  # Reel vs carousel, for "bot decides" slots only
    fmt, reason = ("reel", "a spare Reel for the reserve") if spare else reels.choose_format(slot, history, local, posts)
    print(f"Format: {fmt} ({reason})")
    if fmt != "reel":
        return None
    seen = history + reserve.waiting()  # Reels made but not posted yet count as used ideas and genre turns too
    chosen, why = dict(chosen), {**why, "format": reason}
    picked = slots.slot_choice(slot, local).get("type", "auto") if slot else "auto"
    remake = None
    # Reel visual style (Harish, 2026-12-07): New post's pick, else the slot plan's, else the default
    # (styles.py, reel_styles/). It sets only the look; Claude still makes the Reel from scratch
    import styles
    try:
        style, style_why = styles.pick(slot, local)
    except Exception as e:  # a broken style folder must not cost the slot its Reel
        print(f"::warning::Could not pick a Reel style ({e})")
        style, style_why = None, "style pick failed"
    if place:  # it brings its style with it
        chosen["place"] = place
        style, style_why = styles.load()[place["style"]], f"the place picked on the website, {place['title']}, is in this style"
    chosen["style"] = style
    why["style"] = f"{style['label']} ({style_why})" if style else style_why
    print("Reel style:", why["style"])
    restyle = load_restyle(os.environ.get("RESTYLE", ""))
    if restyle:
        # "Remake in another style" on the Posts page: the same Reel, same words, new look
        chosen.update(trend=None, promo_angle=None, angle="educational",
                      invent=False, sequel=None, genre=None, restyle=restyle)
        why["idea"] = f"the Reel {restyle['meta'].get('topic')!r} ({restyle['folder']}) remade in another style"
        print("Restyle:", why["idea"])
    elif reels.invents() or opportunity or place:  # a Trends pick is always invented around its format, a picked place gets a story of its own
        # Harish: Reels never come from the day's plan. About once a week a sequel of a Reel that
        # clearly won on views (2026-12-02); otherwise Claude invents an original concept from
        # scratch, with no idea list to copy (2026-12-06). News, checklists and promos stay
        # carousels, even when a Reel slot's content type was set by hand on the Slots page.
        import series
        import viral
        # Harish's own Reel genres (2026-12-06): a genre is a prompt Claude follows to invent a
        # brand-new Reel. Once any genre exists the genres simply cycle (or follow the one picked
        # on New post / the Slots page), with no weekly sequel breaking the cycle (his call)
        try:
            # a spare can wait for weeks, so it is never an episode: its number and score would be old
            later = set(series.SERIES) if spare else {viral.ID} if place else set()  # a recreated trend brings its own places
            genre, genre_why = genres.pick(slot, local, seen, skip=later)
        except Exception as e:  # a broken genre file must not cost the slot its Reel
            print(f"::warning::Could not pick a Reel genre ({e})")
            genre, genre_why = None, "genre pick failed"
        # Harish (2026-12-22): a Reel past 500 views gets two new stories with the same tension within
        # 3 days, ahead of the genre turns. A genre picked by hand or for this slot still wins, and a
        # spare never is one (it could wait for weeks)
        follow = None
        trend = None
        if genre and genre["id"] == viral.ID:
            # Harish (2026-12-23): this genre recreates a live trend as it is. A spare can wait for weeks, so
            # it never is one, and without a trend worth making the turn goes to another genre
            if not spare and reels.can_make() and not (opportunity and not opportunity.get("viral_trend")):
                trend = viral.choose(seen, (opportunity or {}).get("viral_trend"))
            if not trend:
                try:
                    genre, genre_why = genres.pick(slot, local, seen, skip={viral.ID, *later})
                    genre_why += "; no trend was worth recreating for Viral Trend"
                except Exception as e:
                    print(f"::warning::Could not pick a Reel genre ({e})")
                    genre = None
        if genre and not (opportunity or spare or trend):
            try:
                if not genres.explicit(slot, local):
                    from intel import hits
                    follow = hits.follow_up(seen)
            except Exception as e:
                print(f"::warning::Could not check for a hit to follow up ({e})")
        if follow:
            genre = genres.load().get(follow["genre"]) or {k: v for k, v in genre.items() if k != "turn"}
            genre_why = f"follow-up {follow['number']} of a hit ({follow['views']} views): {follow.get('hook')}"
        try:
            sequel = None if (genre or opportunity) else reels.pick_sequel(history)
        except Exception as e:  # bad view data must not cost the slot its Reel
            print(f"::warning::Could not check for a sequel ({e})")
            sequel = None
        # the carousel loop's plan for this slot (hook style, topic area) is dropped, not just ignored,
        # so it is not logged on the Reel either (Harish: the two loops stay fully separate)
        chosen.update(trend=None, promo_angle=None, angle="educational", content_type="worked example with numbers",
                      hook_style=None, topic_area=None, invent=True, sequel=None, genre=None,
                      follow_up=follow, spare=spare, recreate=trend, viral=[trend] if trend else None)
        if sequel:
            chosen["sequel"] = sequel
            why["idea"] = f"sequel of a winning Reel ({sequel['views']} views, typical {sequel['typical']}): {sequel.get('hook') or sequel.get('caption', '')[:80]}"
        elif genre:
            chosen["genre"] = genre
            if genre["id"] in series.SERIES:  # the next numbered episode (Harish, 2026-12-28)
                chosen["series"] = series.state(genre["id"])
                chosen["genre"] = {**genre, "prompt": genre["prompt"] + "\n\n" + series.prompt_block(chosen["series"])}
                genre_why += f"; episode {chosen['series']['episode']} of the series"
            why["idea"] = f"Claude invents a new Reel in the genre {genre['name']!r} ({genre_why})"
            # a genre can have its own style (optional, Styles page; Harish 2026-12-07)
            try:
                style, style_why, by_genre = styles.for_genre(chosen.get("style"), style_why, genre["id"])
            except Exception as e:
                print(f"::warning::Could not check the genre's style ({e})")
                by_genre = False
            if by_genre:
                chosen.update(style=style, style_by="genre")
                why["style"] = f"{style['label']} ({style_why})"
                print("Reel style:", why["style"])
            if trend:
                why["idea"] = f"recreates the viral trend {trend['name']!r} ({genre_why})"
        else:
            why["idea"] = "Claude invents an original concept"
        if opportunity:
            chosen["opportunity"] = opportunity
            why["idea"] += f", built on the Instagram format {opportunity.get('format')!r} picked on Trends ({opportunity['id']})"
        if place:
            why["idea"] += f", set in {place['title']!r}, picked on the Places page"
        print("Reel idea:", why["idea"])
        # Harish (2026-12-28): half of the Reels open on a real viral hook, found anywhere on the internet by
        # the trend scouts whatever genre it comes from (intel/discover.py), half on a hook of our own (intel/openings.py)
        from intel import discover, hooks, openings
        offered = chosen.get("viral") or [t for t in [discover.get((opportunity or {}).get("viral_trend"))] if t]
        plain = bool(genre) and genre["id"] in genres.NO_TREND
        if not (opportunity or offered or plain):  # a hand-picked card on the Trends page is built on its own trend or format only
            if openings.in_mix(genre) and not trend:
                chosen["opening"] = openings.draw(seen, slot, genre)
            if chosen.get("opening") != openings.ORIGINAL:
                offered = discover.for_reel(seen, spare=spare)
            if chosen.get("opening") and not offered:
                chosen["opening"] = openings.ORIGINAL  # its turn, or no trend is live
            if chosen.get("opening"):
                print("Reel opening:", chosen["opening"])
        chosen["viral"] = offered
        print("Viral trends offered:", ", ".join(t["id"] for t in offered) or "none live")
        # a recreated trend brings its own opening
        chosen["hook_contest"] = hooks.contest(genre, follow, opportunity, seen, offered, chosen.get("opening"), place) if reels.can_make() and not trend else None
        if not trend:  # a recreated trend is told as it is (its own brief)
            from intel import recipe
            try:
                chosen["patterns"] = recipe.choose(seen)
            except Exception as e:
                print(f"::warning::Could not choose story techniques ({e})")
            if reels.can_make() and not (follow or sequel or opportunity):
                chosen["concept"] = recipe.concept(chosen, chosen.get("patterns") or [], offered)
    else:
        remake = reels.pick_remake(history, posts)
        if remake and picked != "auto" and (remake.get("angle") or "educational") != picked:
            remake = None  # the day's plan picked this slot's content type; a remake of another type won't do
        if remake and remake.get("promo_angle"):
            # a promotional remake counts towards the daily promotional cap like any other promo post
            promos_today = slots.types_today(history, local).count("promotional")
            if promos_today >= slots.settings()["max_promotional_per_day"]:
                print(f"Not remaking a promotional post: today already has {promos_today} promotional post(s)")
                remake = None
        if remake:  # a proven carousel, retold as a Reel: same type, hook style and topic area
            chosen.update(trend=None, promo_angle=remake.get("promo_angle"),
                          angle=remake.get("angle") or "educational",
                          **{d: remake[d] for d in learning.DIMENSIONS if remake.get(d)})
            why["remake"] = f"remaking a carousel that scored {remake['rel']:.2f}x typical: {remake.get('topic')}"
            print("Remake:", why["remake"])
    if reels.settings().get("topics") == "own" and picked == "auto":
        # Reels pick their own fun, relatable money topic: no news or promotional Reels (those
        # stay carousels); a pop-culture trend can still be the hook
        if remake and (remake.get("promo_angle") or remake.get("angle") == "trend-tied"):
            remake = None
            why.pop("remake", None)
        if chosen.get("trend") and chosen["trend"].get("format") != "general trends":
            chosen["trend"] = None
        if chosen.get("promo_angle") or chosen.get("angle") in ("promotional", "trend-tied"):
            chosen.update(promo_angle=None, angle="educational")
        if chosen.get("content_type") in ("promotional", "news content"):
            chosen["content_type"] = "worked example with numbers"
    # Harish (2026-12-13): Reels never get news (or broad search trends); news stays in carousels.
    # Instagram-native format ideas reach Reels through the intelligence brief (intel/brief.py)
    if remake and remake.get("angle") in ("trend-tied", "general trends"):
        remake = None
        why.pop("remake", None)
    if chosen.get("trend") or chosen.get("angle") in ("trend-tied", "general trends"):
        chosen.update(trend=None, angle="educational")
        if chosen.get("content_type") in ("news content", "general trends"):
            chosen["content_type"] = "worked example with numbers"
    if chosen.get("promo_angle"):
        chosen["content_type"] = "promotional"
    if chosen.get("trend") and chosen["trend"].get("format") in ("news content", "general trends"):
        chosen["content_type"] = chosen["trend"]["format"]
    now = dt.datetime.now(dt.timezone.utc)
    folder = now.strftime("%Y-%m-%d_%H%M%S")
    outdir = POSTS / folder
    try:
        made = reels.build(seen, chosen, gemini_json, outdir, remake)
    except Exception as e:  # TTS, render or upload trouble must never cost the slot its post
        print(f"::warning::Reel failed ({e})")
        made = None
    import rejected
    if not made:
        rejected.keep(folder, chosen, local)  # one a check turned down can still be watched and published by hand
        shutil.rmtree(outdir, ignore_errors=True)
        if chosen.get("opportunity"):
            # a Reel picked on Trends never turns into some other post; the idea stays open to try again
            raise SystemExit(f"The Reel for opportunity {chosen['opportunity']['id']} could not be made: nothing posted")
        print("::warning::No Reel passed the checks")
        return False
    rejected.forget(folder)
    data, info, quality = made
    if chosen.get("opportunity"):
        # the hand-picked idea is the Reel's opportunity, whatever the director wrote, so the intel
        # loop (content.record_opportunity reads levers.opportunity) credits the right one
        mp = outdir / "meta.json"
        try:
            meta = json.loads(mp.read_text()) if mp.exists() else {}
            if not isinstance(meta.get("levers"), dict):
                meta["levers"] = {}
            meta["levers"]["opportunity"] = chosen["opportunity"]["id"]
            mp.write_text(json.dumps(meta, indent=2, ensure_ascii=False))
        except Exception as e:
            print(f"::warning::Could not record the opportunity in meta.json ({e})")
    (outdir / "script.json").write_text(json.dumps(data, indent=2, ensure_ascii=False))
    tags = {d: chosen[d] for d in learning.DIMENSIONS}
    if chosen.get("restyle"):
        # Harish (2026-12-19, fix 21): a Reel remade in another style kept the carousel plan's labels
        # (content type, topic area, hook style), mixing them into Reel learning. It is logged like
        # every other Reel instead (the brief Claude reads is unchanged)
        tags.update(content_type="worked example with numbers", hook_style=None, topic_area=None)
    tags.update(angle=chosen["angle"], format="reel", hook=data["scenes"][0]["say"], local_day=local)
    if chosen.get("promo_angle"):
        tags["promo_angle"] = chosen["promo_angle"]
    if chosen.get("trend"):
        t = chosen["trend"]
        tags["trend"] = {k: t.get(k) for k in ("id", "headline", "source", "link", "published", "format")}
        trends.mark_used(t["id"])
    if remake:
        tags["remake_of"] = remake["media_id"]
    if chosen.get("sequel"):
        tags["sequel_of"] = chosen["sequel"]["media_id"]
    if chosen.get("genre"):
        tags["reel_genre"] = chosen["genre"]["id"]
        if chosen["genre"].get("turn"):
            tags["genre_turn"] = chosen["genre"]["turn"]
    if chosen.get("series"):
        import series
        try:
            tags["series"] = series.tag(chosen["series"], json.loads((outdir / "meta.json").read_text()))
        except Exception as e:
            print(f"::warning::Could not log the episode ({e})")
    if not chosen.get("restyle"):
        tags["reel_length"] = "own" if tags.get("reel_genre") in reels.OWN_LENGTH else reels.length()
    if chosen.get("follow_up"):
        tags["follow_up_of"] = chosen["follow_up"]["media_id"]
    if chosen.get("hook_contest"):  # the judge's mark, to compare with real views later
        won = chosen["hook_contest"]
        used = next((x for x in [won["winner"], *won["reserves"]] if x["line"].lower() == str(tags.get("hook")).strip().lower()), None)
        if used:
            tags["hook_mark"] = used["mark"]
    if chosen.get("viral"):
        meta = {}
        try:
            from intel import discover
            mp = outdir / "meta.json"
            meta = json.loads(mp.read_text()) if mp.exists() else {}
            tags.update(discover.used_in(meta, chosen["viral"]))
        except Exception as e:
            print(f"::warning::Could not read which viral trend the Reel used ({e})")
        if not tags.get("viral_trend"):
            v = meta.get("viral_trend") if isinstance(meta, dict) else None
            print("::warning::This Reel was made without a viral trend:", str(v.get("how") if isinstance(v, dict) else "no reason given")[:300])
        elif not tags.get("viral_kept"):
            print(f"::warning::The words of the trend {tags['viral_trend']!r} are not in the Reel's opening lines")
    if chosen.get("opening"):  # a trend the director turned down is an opening of our own
        tags["opening"] = "trend" if tags.get("viral_trend") else "original"
    if chosen.get("patterns"):
        try:
            from intel import recipe
            mp = outdir / "meta.json"
            tags.update(recipe.used_in(json.loads(mp.read_text()) if mp.exists() else {}, chosen["patterns"]))
        except Exception as e:
            print(f"::warning::Could not read which story techniques the Reel used ({e})")
    if spare:
        tags["spare"] = True
    if chosen.get("opportunity"):
        tags["opportunity"] = chosen["opportunity"]["id"]
        try:  # taken off the Trends page's open list; the intel loop later credits its results to this format
            from intel import trends_ig
            trends_ig.mark_used(chosen["opportunity"]["id"], folder)
        except Exception as e:
            print(f"::warning::Could not mark the opportunity used ({e})")
    if chosen.get("style"):
        tags["reel_visual_style"] = chosen["style"]["id"]
        if chosen.get("style_by"):
            tags["reel_style_by"] = chosen["style_by"]
    if chosen.get("place"):
        tags["place"] = chosen["place"]["id"]
    if chosen.get("restyle"):
        tags["restyle_of"] = chosen["restyle"]["folder"]
    if info.get("engine") == "blender":  # a Blender Reel (reels_blender.py)
        tags.update(reel_engine="blender", reel_director=info.get("director"), reel_format=(quality or {}).get("format"))
        for junk in ("stills", "review", "test", "check"):
            shutil.rmtree(outdir / junk, ignore_errors=True)
    elif info.get("engine") == "reel3d":  # a 3D Reel: who directed it and which trend format it rode
        # reel_engine, not reel_style: reel_style marks ready-made queue posts, which learning skips
        tags.update(reel_engine="3d", reel_director=info.get("director"), reel_format=(quality or {}).get("format"))
        for junk in ("stills", "review", "test", "check"):
            shutil.rmtree(outdir / junk, ignore_errors=True)
    if slot:
        tags.update(slot=slot, post_time=post_time)
    footer = True
    if chosen.get("recreate"):
        import viral
        footer = viral.footer(json.dumps({k: data.get(k) for k in ("scenes", "caption")}, ensure_ascii=False))
        sound = (chosen["recreate"].get("study") or {}).get("sound")
        if sound and (outdir / "no_music.m4a").exists():
            tags["trend_sound"] = sound  # trend_sound.py adds the real recording on Instagram
    post = {
        "day": now.date().isoformat(), "folder": folder, "topic": data["topic"], "template": "reel", **tags,
        "plan_reasons": why, "caption": reels.caption(data, info, footer), "cover_ms": info["cover_ms"],
        "render": info, "quality": quality, "run_id": os.environ.get("GITHUB_RUN_ID"), "posted": False,
    }
    line = {"day": now.date().isoformat(), "topic": data["topic"], "template": "reel", **tags}
    if spare:
        return {"post": post, "history": line}
    LATEST.write_text(json.dumps(post, indent=2, ensure_ascii=False))
    history.append(line)
    HISTORY.write_text(json.dumps(history, indent=2))
    print("Generated Reel:", data["topic"])
    return True


def api(path, **params):
    params["access_token"] = os.environ["IG_TOKEN"]
    r = requests.post(f"{GRAPH}/{path}", data=params, timeout=60)
    if not r.ok:
        sys.exit(f"Instagram error: {r.text}")
    return r.json()


def wait_for_urls(urls):
    for _ in range(30):
        if all(requests.head(u, timeout=20).status_code == 200 for u in urls):
            return
        time.sleep(10)
    sys.exit("Slide images are not publicly reachable yet (is the repo public and pushed?)")


def marked_by_hand(post):
    """True when someone pressed "Mark as posted" on the dashboard (they put this post on Instagram
    themselves) after this run checked out the repo, e.g. while a Reel waited for its post time.
    Takes the dashboard's latest.json and published.json so the run saves the same state."""
    try:
        subprocess.run(["git", "fetch", "-q", "origin", "main"], check=True, timeout=60)
        remote = json.loads(subprocess.run(["git", "show", "origin/main:posts/latest.json"], check=True,
                                           capture_output=True, text=True, timeout=30).stdout)
    except Exception as e:  # no git, no network: carry on as before
        print("Could not check main for a post marked as posted by hand:", e)
        return False
    if not (remote.get("posted") and remote.get("posted_by_hand") and remote.get("folder") == post.get("folder")):
        return False
    # the dashboard's exact files, so saving this run's state later adds nothing that clashes with main
    try:
        subprocess.run(["git", "checkout", "origin/main", "--", str(LATEST), str(PUBLISHED)], check=True, timeout=30)
    except Exception as e:
        print("Could not take the dashboard's posted state:", e)
        LATEST.write_text(json.dumps(remote, indent=2))
    return True


def publish():
    post = json.loads(LATEST.read_text())
    if post["posted"]:
        print("Latest carousel was already posted")
        return
    # Harish (2026-12-15): Publish on the dashboard sends the folder of the draft that was on screen.
    # If a newer post replaced it before this run got here, post nothing: he checks the new one first.
    want = os.environ.get("PUBLISH_FOLDER", "")
    if want and post.get("folder") != want:
        print(f"Not publishing: the approved draft was {want}, but the latest post is now "
              f"{post.get('folder') or 'another one'}. Check the new draft on the dashboard.")
        out = os.environ.get("GITHUB_OUTPUT")
        if out:
            with open(out, "a") as f:
                f.write("draft_changed=1\n")
        return
    if marked_by_hand(post):
        print("This post was marked as posted on the dashboard (put on Instagram by hand), so it is not posted again")
        return
    day = today()
    local = slots.local_day()
    done_today = slots.posted_on(local)
    slot = post.get("slot")
    # a post that goes out after midnight still counts for its own day's slot, not for today's
    own = slots.own_day(post, local)
    done_own = done_today if own == local else slots.posted_on(own)
    if not forced():
        why = None
        most = max(len(done_today), len(done_own))
        if slot and slot in {slots.where(p)[1] for p in done_own}:
            why = f"the {slot} slot already posted {'today' if own == local else 'on ' + own}"
        elif most >= slots.settings()["max_per_day"]:
            why = f"already {most} posts {'today' if len(done_today) == most else 'on ' + own}"
        elif not slot and done_today:
            why = "a post already went out today and this carousel has no calendar slot"
        elif slot and post.get("local_day") != local and slots.timed_run():
            why = f"this carousel was made for {post.get('local_day')}'s {slot} slot"
        if why:
            print(f"Skipping: {why}. Run the publish workflow with 'force' ticked to post anyway.")
            return
    uid = os.environ["IG_USER_ID"]
    # A post made by an earlier run is a retry. Instagram sometimes puts a post live and still
    # answers with an error, so look for it on the account before posting it a second time.
    # "Re-run jobs" on GitHub keeps the run's id and raises its attempt number, so that is a retry too.
    if post.get("run_id") != os.environ.get("GITHUB_RUN_ID") or os.environ.get("GITHUB_RUN_ATTEMPT", "1") != "1":
        live = find_live_post(uid, post["caption"])
        if live:
            print("This post is already live on Instagram (an earlier run's publish call errored "
                  "after it went up). Recording it as posted instead of posting it again.")
            log_published(post, day, own, {"id": live}, done_today or done_own)
            return
    try:
        media = {"id": send_to_instagram(post, uid)}
    except (SystemExit, requests.RequestException) as e:
        # no answer from Instagram may still mean the post went up. Its own text is never shown: the
        # address in it holds the token
        lost = not isinstance(e, SystemExit)
        msg = f"No answer from Instagram while publishing ({type(e).__name__})" if lost else str(e.code)
        print("Publishing failed, checking whether the post went live anyway...", flush=True)
        time.sleep(20)  # give Instagram a moment to list a post it has just made
        live = find_live_post(uid, post["caption"])
        if live:
            print("The post is live on Instagram even though Instagram returned this error:", msg)
            log_published(post, day, own, {"id": live}, done_today or done_own)
            # a caption match doesn't prove this upload is the live one, so no cross-post here
            return
        refused = post.get("format") == "reel" and reels_rejected(msg)
        if is_block(msg) or refused:
            # Retrying every 30 minutes while Instagram is blocking the account only adds to the
            # calls it is unhappy about. slots.due() leaves this slot alone for the rest of today.
            # Harish (2026-12-19, fix 1): the same for a Reel file Instagram refused even after it
            # was made smaller (reels.publish), since resending that file can't work either.
            post["blocked"] = {"at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
                               "error": msg[:300], **({"refused": True} if refused else {})}
            LATEST.write_text(json.dumps(post, indent=2))
            if refused:
                print("Instagram refused this Reel's video file, so this slot will not be retried today. "
                      "The next slot makes a new post.")
            else:
                print("Instagram is blocking API activity, so this slot will not be retried today. "
                      "The next slot tries again.")
        if lost:
            raise SystemExit(msg) from None
        raise
    log_published(post, day, own, media, done_today or done_own)
    # Facebook and YouTube run in the workflow's next steps, after the Instagram state is saved
    out = os.environ.get("GITHUB_OUTPUT")
    if out and post.get("format") == "reel":
        with open(out, "a") as f:
            f.write(f"crosspost={post.get('folder', '')}\n")


def cross_post(post=None):
    """Also put a Reel on Facebook and YouTube when they are switched on (crosspost.py). The
    workflow runs this as its own step, only when this run's publish step just put the Reel on
    Instagram (CROSSPOST_FOLDER), after that is saved, and it never fails the run.
    (A post found live after an error is not cross-posted: it may be an older post.)"""
    if post is None:
        post = json.loads(LATEST.read_text()) if LATEST.exists() else {}
        want = os.environ.get("CROSSPOST_FOLDER", "")
        if not (want and post.get("posted") and post.get("folder") == want):
            print("Nothing to cross-post: this run did not just publish that Reel")
            return
        if post.get("crossposts"):
            print("This Reel was already cross-posted:", post["crossposts"])
            return

    def save(done):
        try:
            post["crossposts"] = dict(done)
            log = published_log()
            for entry in reversed(log):
                if entry.get("folder") == post.get("folder"):
                    entry["crossposts"] = dict(done)
                    break
            # whole files or nothing: these hold the Instagram post's saved state
            for path, data in ((LATEST, post), (PUBLISHED, log[-200:])):
                tmp = path.with_name(path.name + ".tmp")
                tmp.write_text(json.dumps(data, indent=2))
                tmp.replace(path)
        except (OSError, ValueError) as e:
            print(f"::warning::Could not save the Facebook and YouTube results with the post: {e}")

    try:
        import crosspost
        done = crosspost.run(post, POSTS / post.get("folder", "-") / "reel.mp4", save=save)
    except (Exception, SystemExit) as e:
        print(f"::warning::Cross-posting to Facebook and YouTube failed: {e}")
        return
    if done and post.get("crossposts") != done:
        save(done)  # e.g. every network skipped at once


def send_to_instagram(post, uid):
    """Post the carousel or Reel and return its media id. Exits with Instagram's error text."""
    if post.get("format") == "reel":
        import reels
        check_publish_limit(uid)
        print("Uploading the Reel", flush=True)
        return reels.publish(post, GRAPH, os.environ["IG_TOKEN"], uid)
    wait_for_urls(post["urls"])
    check_publish_limit(uid)
    if post.get("format") == "image" or len(post["urls"]) == 1:  # one picture: a plain photo post
        print("Creating the photo container", flush=True)
        parent = api(f"{uid}/media", image_url=post["urls"][0], caption=post["caption"])["id"]
    else:
        print(f"Creating {len(post['urls'])} slide containers", flush=True)
        kids = [api(f"{uid}/media", image_url=u, is_carousel_item="true")["id"] for u in post["urls"]]
        print("Creating the carousel container", flush=True)
        parent = api(f"{uid}/media", media_type="CAROUSEL", children=",".join(kids), caption=post["caption"])["id"]
    for _ in range(20):
        status = requests.get(
            f"{GRAPH}/{parent}",
            params={"fields": "status_code", "access_token": os.environ["IG_TOKEN"]},
            timeout=30,
        ).json().get("status_code")
        if status == "FINISHED":
            break
        if status == "ERROR":
            sys.exit("Instagram could not process the post")
        time.sleep(5)
    print("Publishing the post", flush=True)
    return api(f"{uid}/media_publish", creation_id=parent).get("id")


BLOCK_SIGNS = ("2207051", "5258005", "Action is blocked", "API access blocked", "request limit reached")


def reels_rejected(msg):
    import reels
    return reels.rejected(msg)


def is_block(msg):
    """True for Instagram's anti-spam / rate blocks (not for a bad image or a broken token)."""
    return any(s.lower() in msg.lower() for s in BLOCK_SIGNS)


def _norm(text):
    return " ".join((text or "").split())[:150]


def find_live_post(uid, caption, hours=24):
    """Id of a post on the account from the last `hours` with this caption, or None.
    One GET of the 5 newest posts; any failure counts as "not found"."""
    try:
        r = requests.get(f"{GRAPH}/{uid}/media",
                         params={"fields": "id,caption,timestamp", "limit": 5,
                                 "access_token": os.environ["IG_TOKEN"]}, timeout=30)
        rows = r.json().get("data") or []
    except (requests.RequestException, ValueError) as e:
        print("Could not look up recent posts:", e)
        return None
    since = dt.datetime.now(dt.timezone.utc) - dt.timedelta(hours=hours)
    want = _norm(caption)
    for m in rows:
        try:
            when = dt.datetime.strptime(m.get("timestamp", ""), "%Y-%m-%dT%H:%M:%S%z")
        except ValueError:
            continue
        if when >= since and want and _norm(m.get("caption")) == want:
            return m.get("id")
    return None


def log_published(post, day, local, media, done_today):
    post["posted"] = True
    LATEST.write_text(json.dumps(post, indent=2))
    log = published_log()
    log.append({
        "day": day, "folder": post.get("folder", post["day"]), "topic": post["topic"],
        "template": post.get("template"),
        **{k: post[k] for k in ("hook", *learning.TAGS) if post.get(k)},
        "local_day": local, "media_id": media.get("id"), "forced": forced() and bool(done_today),
        # the run that made the post: its reel-<run_id> artifact holds the Reel video (dashboard playback)
        **({"run_id": str(post["run_id"])} if post.get("run_id") else {}),
        "at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
    })
    PUBLISHED.write_text(json.dumps(log[-200:], indent=2))
    print("Published:", post["topic"])


def check_publish_limit(uid):
    """Instagram caps posts published through the API per 24 hours (100 at the time of
    writing). We post far fewer, but stop cleanly if the account is ever at the cap."""
    try:
        r = requests.get(f"{GRAPH}/{uid}/content_publishing_limit",
                         params={"fields": "quota_usage,config", "access_token": os.environ["IG_TOKEN"]},
                         timeout=30).json()
        row = (r.get("data") or [{}])[0]
        used, total = row.get("quota_usage"), (row.get("config") or {}).get("quota_total")
        if used is not None and total and used >= total:
            sys.exit(f"Instagram publishing limit reached ({used}/{total} in 24 hours)")
        if used is not None:
            print(f"Instagram publishing quota: {used}/{total or '?'} used in the last 24 hours")
    except (requests.RequestException, ValueError, IndexError) as e:
        print("Could not check the publishing limit:", e)


SAMPLE = {
    "topic": "Sample: building an emergency fund",
    "slides": [
        {"title": "Your first emergency fund starts with one small step",
         "body": "A simple plan to build a cushion without changing your whole life."},
        {"title": "Pick a starter target", "body": "Aim for a small first goal, like one month of essential bills. A clear number is easier to work towards than a vague idea."},
        {"title": "Give it its own home", "body": "Keep the fund in a separate account from everyday spending, so it is easy to see and harder to dip into."},
        {"title": "Automate a small amount", "body": "Set up a transfer on payday, even a modest one. Small, regular amounts add up faster than waiting for a big lump sum."},
        {"title": "Define a real emergency", "body": "Write down what counts: job loss, urgent repairs, medical bills. A sale or a holiday does not."},
        {"title": "Refill after you use it", "body": "Using the fund is the point. Afterwards, restart the automatic transfer until it is back to your target."},
        {"title": "Small steps build real security", "body": "Follow RXT for better financial health"},
    ],
}


def preview(names=None):
    """Render the sample carousel with each template into previews/<template>/ (no Gemini needed)."""
    for t in names or available_templates():
        out = ROOT / "previews" / t
        out.mkdir(parents=True, exist_ok=True)
        render(SAMPLE, out, t)
        print("Rendered", t, "->", out)


def wait_for_post_time(max_minutes=240):  # more than reels.lead_minutes, or an early Reel posts at once
    """Clock-started runs that finished early (Reel slots start ahead of time) hold the post
    until its planned time, so the post goes out when the calendar said it would."""
    if not slots.timed_run():
        return
    last = slots.latest()
    if last.get("posted") or not (last.get("post_time") and last.get("local_day")):
        return
    target = slots.at(last["local_day"], last["post_time"])
    left = (target - slots.local_now()).total_seconds()
    if 0 < left <= max_minutes * 60:
        print(f"Ready early; waiting {left / 60:.0f} min to post at {last['post_time']}", flush=True)
        time.sleep(left)


def main(cmd):
    if cmd == "preview":
        preview(sys.argv[2:])
    elif cmd == "learn":
        learning.sync(classify=gemini_json if os.environ.get("GEMINI_API_KEY") else None)
    elif cmd == "due":
        slots.cli()
    elif cmd == "wait":
        wait_for_post_time()
    elif cmd == "weekly":
        import weekly
        weekly.run()
    elif cmd == "trends":
        if already_made():
            print("This slot's carousel already exists, skipping trends")
        elif queued_due():
            print("One of our own posts from the queue goes out in this slot, skipping trends")
        elif reel_planned():
            print("This slot makes a Reel, and Reels never use news or trends, so they are not refreshed now "
                  "(if the Reel falls back to a carousel, that step refreshes them when they are old)")
            if not trends.current():
                trends.refresh(ask=gemini_json if os.environ.get("GEMINI_API_KEY") else None, news=False)
        else:
            trends.refresh(ask=gemini_json if os.environ.get("GEMINI_API_KEY") else None)
    else:
        {"generate": generate, "publish": publish, "crosspost": cross_post}[cmd]()


def refresh_trends_now():
    """The trends step, for a slot whose Reel did not work out. On its own and with that step's 15
    minutes at most, since a feed once hung for 45. True when the saved trends are fresh afterwards."""
    print("The Reel did not work out and the saved trends are old: refreshing them for the carousel", flush=True)
    env = {k: v for k, v in os.environ.items() if k not in ("CLAUDE_CODE_OAUTH_TOKEN", "MUSIC_KEY")}
    try:
        subprocess.run([sys.executable, str(ROOT / "main.py"), "trends"], cwd=ROOT, env={**env, "FORMAT": "carousel"},
                       timeout=15 * 60)
    except (OSError, subprocess.SubprocessError) as e:
        print(f"::warning::Could not refresh the trends ({type(e).__name__}); the carousel goes on without them")
    return bool(trends.current())


def reel_planned():
    """True when this slot is set to make a Reel, which needs no news or trends. Harish (2026-12-19,
    fix 8): the news and trends step took up to 15 minutes and 2 Gemini checks in Reel slots, though
    Reels drop them (make_reel). When the saved ones are old, a carousel fallback refreshes them itself."""
    fmt = os.environ.get("FORMAT", "").strip().lower()
    if fmt == "carousel":
        return False
    try:
        import reels
        if not trends.current() and not reels.invents():
            return False  # only a Reel Claude invents drops the whole day's plan, trends included
        import claude_limit
        if claude_limit.blocked_until() and fmt != "reel":
            import reserve
            return bool(reserve.ready())  # a spare Reel goes out; without one the slot posts a carousel, with fresh trends
        return fmt == "reel" or slots.reel_slot(os.environ.get("SLOT", ""), slots.local_day())
    except Exception as e:
        print(f"Could not tell whether this slot makes a Reel ({e}); refreshing trends")
        return False


ALERTED = ("due", "generate", "publish", "weekly")  # steps that stop a run; learn/trends never do


if __name__ == "__main__":
    try:
        main(sys.argv[1])
    except SystemExit as e:
        if e.code not in (None, 0) and sys.argv[1] in ALERTED:  # keep the message for the failure alert
            import alerts
            alerts.record_error(f"main.py {sys.argv[1]}: {e.code}")
        raise
    except BaseException as e:
        if sys.argv[1] not in ALERTED:
            raise
        import alerts
        import traceback
        alerts.record_error(f"main.py {sys.argv[1]}: " + "".join(traceback.format_exception_only(type(e), e))
                            + "".join(traceback.format_tb(e.__traceback__)[-2:]))
        raise
