"""Whose videos the creative intelligence learns from: a wide, changing panel of public Instagram accounts
in unrelated niches, so that no niche, trend or look can take it over (Harish, 2026-12-23).

Instagram gives us (Business Discovery) each account's latest posts with views, likes, comments, caption and
cover, and the video file unless the owner turned downloads off or the sound is licensed.

  - every round reads the accounts not read for longest, one niche after the other
  - a HIT did at least HIT_AT times its own account's usual views; an ORDINARY video is a normal one of an
    account that also had a hit. Comparing the two shows what hits do differently, whatever they are about
  - every SWAP_DAYS a web search brings in new accounts for the thinnest niches and for niches we don't
    have yet, and the accounts that taught us least leave. The ones Harish already had (WATCHED) always stay

panel.json: {"accounts": {handle: {niche, by, added, last_read, reads, hits, files, rest_until, error}}}
"""
import datetime as dt
import os
import re
import statistics

import learning

from . import store

FILE = "panel.json"
START = {  # checked live on 2026-12-23 unless new; a handle Instagram refuses rests and later leaves by itself
    "comedy": ["khaby00", "adamw", "celestebarber", "filtercopy", "kushakapila", "zakirkhan_208", "bhuvan.bam22", "tanmaybhat"],
    "memes and viral clips": ["9gag", "ladbible", "unilad", "sarcastic_us", "ghantaa"],
    "magic and tricks": ["zachking", "juliusdein", "chrisramsay52"],
    "food": ["nick.digiovanni", "gordongram", "ranveer.brar", "albert_cancook", "itsqcp", "owen.han"],
    "art and craft": ["devonrodriguezart", "laurakampf", "floriangadsby"],
    "animation": ["kevinbparry", "logokuhe", "blender.official", "pixar"],
    "film and photography": ["a24", "samkolder", "petermckinnon", "jordi.koalitic", "brandonwoelfel"],
    "science and nature": ["cleoabram", "physicsfun", "astro_alexandra", "natgeo", "bbcearth"],
    "animals": ["thedodo", "girlwithdogs", "juniperfoxx"],
    "technology": ["mkbhd", "unboxtherapy"],
    "sport and adventure": ["redbull", "gopro", "dudeperfect", "433"],
    "fitness and health": ["doctor.mike", "gymshark", "thefitnesschef_"],
    "beauty and fashion": ["hudabeauty", "mikaylanogueira", "wisdm", "komalpandeyofficial"],
    "travel": ["beautifuldestinations", "drewbinsky", "nasdaily"],
    "music and dance": ["yashrajmukhate", "teamnaach", "kylehanagami"],
    "real people and stories": ["humansofny", "subwaytakes"],
    "brands": ["duolingo", "zomato", "ryanair", "netflix_in", "lego", "ikea"],
    "satisfying": ["hydraulicpresschannel", "epicgardening"],
    "design and architecture": ["archdigest"],
    "cars": ["supercarblondie", "topgear"],
    "games": ["playstation"],
    "learning and ideas": ["ted", "dhruvrathee", "ishansharma7390"],
    "big spectacle": ["mrbeast"],
    "money": ["ankurwarikoo", "casarthakahuja", "financewithsharan", "ca.sakchijain"],
}
# what goes viral in Tamil Nadu (Harish, 2026-12-22): read like any other account, and marked local
LOCAL = ["samosa_mookka", "chennai_seigai", "nakkalites", "parithabangal__official", "kaathadi_club", "irjbalaji",
         "aravindkaasu", "chennaimemes", "tamilmemes_3", "madangowri", "irfansview"]
# the accounts followed before this panel existed: Harish wants them kept (2026-12-23). One Instagram refuses only rests
WATCHED = ["9gag", "ladbible", "unilad", "sarcastic_us", "ghantaa", "filtercopy", "bhuvan.bam22", "zakirkhan_208", "kushakapila",
           "zachking", "khaby00", "mrbeast", "mkbhd", "dhruvrathee", "ishansharma7390", "ankurwarikoo", "financewithsharan",
           "tanmaybhat", "ca.sakchijain", "casarthakahuja", "logokuhe"]
FIELDS = ("id,caption,media_type,media_product_type,like_count,comments_count,view_count,timestamp,permalink,"
          "media_url,thumbnail_url")
HIT_AT, MAX_AGE, MIN_AGE = 2.0, 45, 2  # x own usual; days: older says nothing about now, younger is still growing
ACCOUNTS_A_ROUND, NO_FILES_REST, REFUSED_REST = 16, 30, 7
SWAP_DAYS, MAX_PANEL = 21, 110
USAGE_STOP = 55  # % of Instagram's hourly allowance: the rest is kept for posting


def settings():
    s = store.settings()
    return {"hit_at": s.get("trend_hit_at", HIT_AT), "accounts_a_round": s.get("creative_accounts", ACCOUNTS_A_ROUND),
            "extra": s.get("trend_accounts", []), "local": s.get("trend_local_accounts", LOCAL)}


def load():
    """The panel, with the starting accounts and any from config.json added once."""
    p = store.load(FILE)
    acc = p.setdefault("accounts", {})
    s, gone = settings(), set(p.get("left", []))
    start = [(a, n) for n, xs in START.items() for a in xs] + [(a, "tamil nadu") for a in s["local"]]
    for a, niche in start + [(a, "chosen by hand") for a in s["extra"]]:
        a = a.lower()
        if a not in acc and a not in gone:
            acc[a] = {"niche": niche, "by": "start", "added": store.iso()}
    return p


def is_local(account):
    return (account or "").lower() in {a.lower() for a in settings()["local"]}


def choose(p, n, now=None):
    """The next accounts to read: niches take turns, longest unread first. Resting ones wait."""
    now = now or store.now()
    ready = {}
    for a, r in p["accounts"].items():
        if r.get("rest_until") and now < dt.datetime.fromisoformat(r["rest_until"]):
            continue
        ready.setdefault(r["niche"], []).append(a)
    unread = lambda a: p["accounts"][a].get("last_read") or ""
    for xs in ready.values():
        xs.sort(key=unread)
    out = []
    while len(out) < n and any(ready.values()):
        for niche in sorted((k for k, xs in ready.items() if xs), key=lambda k: unread(ready[k][0])):
            if len(out) < n:
                out.append(ready[niche].pop(0))
    return out


def posted(m):
    return dt.datetime.strptime(m["timestamp"], "%Y-%m-%dT%H:%M:%S%z").astimezone(dt.timezone.utc)


def score(media):
    """Adds "rel" (x the account's usual views) to each video. Views can be bought, so a video only keeps
    a high mark when its likes and comments are up as well."""
    size = lambda m: m.get("view_count")
    loved = lambda m: None if m.get("like_count") is None else m["like_count"] + 3 * (m.get("comments_count") or 0)
    med = lambda f: statistics.median([x for x in map(f, media) if x is not None] or [0])
    views, likes = med(size), med(loved)
    for m in media:
        by_views = size(m) / views if views and size(m) is not None else None
        by_likes = loved(m) / likes if likes and loved(m) is not None else None
        if by_views is None and by_likes is None:
            m["rel"] = None
        elif by_views is None or by_likes is None:
            m["rel"] = round(by_views if by_likes is None else by_likes, 2)
        else:
            m["rel"] = round(min(by_views, by_likes * 1.7), 2)
    return media


def read(p, names):
    """{handle: scored videos}. Stops early when Instagram's hourly allowance is getting used up."""
    out, errors = {}, []
    for a in names:
        if (learning.USAGE.get("pct") or 0) >= USAGE_STOP:
            errors.append(f"Stopped after {len(out)} accounts: {learning.USAGE['pct']}% of Instagram's hourly allowance used")
            break
        rec = p["accounts"][a]
        try:
            ask = lambda k: learning.graph_get(os.environ["IG_USER_ID"], fields=(
                f"business_discovery.username({a}){{username,followers_count,media.limit({k}){{{FIELDS}}}}}"))
            try:
                d = ask(25)
            except learning.GraphError as e:
                if "reduce the amount of data" not in str(e).lower():
                    raise
                d = ask(10)  # a very busy account: Instagram gives fewer of its posts at a time
        except learning.GraphError as e:
            from .collect import BLOCKED
            if any(b in str(e).lower() for b in BLOCKED) or e.err.get("code") == 190 or e.err.get("paused"):
                raise  # Instagram is limiting us or the login is bad: not the account's fault
            rec.update(error=str(e)[:160], refused=rec.get("refused", 0) + 1, last_read=store.iso(),
                       rest_until=store.iso(store.now() + dt.timedelta(days=REFUSED_REST)))
            errors.append(f"@{a}: {str(e)[:120]}")
            continue
        media = [m for m in d.get("business_discovery", {}).get("media", {}).get("data", [])
                 if (m.get("media_product_type") == "REELS" or m.get("media_type") == "VIDEO") and m.get("timestamp")]
        files = sum(bool(m.get("media_url")) for m in media)
        rec.update(last_read=store.iso(), reads=rec.get("reads", 0) + 1, files=files, videos=len(media),
                   followers=d.get("business_discovery", {}).get("followers_count"))
        for k in ("error", "refused", "rest_until"):
            rec.pop(k, None)
        if len(media) < 5:
            rec["rest_until"] = store.iso(store.now() + dt.timedelta(days=NO_FILES_REST))
            continue
        if not files:  # only covers and captions to learn from: read it less often than the others
            rec["rest_until"] = store.iso(store.now() + dt.timedelta(days=NO_FILES_REST // 3))
        for m in score(media):
            m.update(account=a, niche=rec["niche"], local=is_local(a))
        out[a] = media
    return out, errors


def pick(found, seen, n_hits, n_ordinary, hit_at=None):
    """(hits, ordinary) to watch: at most one hit and one ordinary video an account, two hits a niche, and
    videos we can really watch before those with only a cover. Ordinary ones come from the same accounts."""
    hit_at = hit_at or settings()["hit_at"]
    age = lambda m: (store.now() - posted(m)).total_seconds() / 86400
    fresh = {a: [m for m in ms if m["id"] not in seen and m.get("rel") is not None and age(m) <= MAX_AGE
                 and (m.get("media_url") or m.get("thumbnail_url"))] for a, ms in found.items()}
    best = []
    for a, ms in fresh.items():
        hits = [m for m in ms if m["rel"] >= hit_at]
        if hits:
            best.append(max(hits, key=lambda m: (bool(m.get("media_url")), m["rel"])))
    best.sort(key=lambda m: (not m.get("media_url"), -m["rel"]))
    hits, per = [], {}
    for limit in (1, 2):  # every niche gets one before any gets its second
        for m in best:
            if len(hits) < n_hits and m not in hits and per.get(m["niche"], 0) < limit:
                hits.append(m)
                per[m["niche"]] = per.get(m["niche"], 0) + 1
    ordinary = []
    for h in [h for h in hits if h.get("media_url")] + [m for m in best if m not in hits]:
        same = [m for m in fresh[h["account"]] if m.get("media_url") and 0.5 <= m["rel"] <= 1.2 and age(m) >= MIN_AGE]
        if same and len(ordinary) < n_ordinary:  # as close in time as possible, so only the video differs
            ordinary.append(min(same, key=lambda m: abs((posted(m) - posted(h)).total_seconds())))
    return hits, ordinary


# ---------------------------------------------------------------- renewing the panel

HANDLE = re.compile(r"^[a-z0-9._]{2,30}$")


def swap_due(p):
    last = p.get("swapped_at")
    return not last or store.now() - dt.datetime.fromisoformat(last) >= dt.timedelta(days=SWAP_DAYS)


def thin(p, n=6):
    """The niches with the fewest accounts we can really watch."""
    count = {}
    for r in p["accounts"].values():
        count[r["niche"]] = count.get(r["niche"], 0) + bool(r.get("files", 1) and not r.get("error"))
    return sorted((k for k in count if k not in ("tamil nadu", "chosen by hand")), key=count.get)[:n]


def swap(p, suggested):
    """Takes in suggested [{"handle", "niche"}] and lets the least useful ones go. Returns (new, left)."""
    acc, new = p["accounts"], []
    keep = {a.lower() for a in settings()["extra"] + settings()["local"] + WATCHED}
    for x in suggested or []:
        h = str((x or {}).get("handle") or "").strip().lstrip("@").lower() if isinstance(x, dict) else ""
        niche = str((x or {}).get("niche") or "").strip().lower()[:40] if isinstance(x, dict) else ""
        if HANDLE.match(h) and niche and h not in acc and h not in p.get("left", []) and len(new) < 15:
            acc[h] = {"niche": niche, "by": "search", "added": store.iso()}
            new.append(h)
    worth = lambda r: (r.get("hits", 0) + 0.5) / (r.get("reads", 0) + 1)
    weak = sorted((a for a, r in acc.items() if a not in keep and a not in new
                   and (r.get("refused", 0) >= 2 or r.get("reads", 0) >= 3)),
                  key=lambda a: (acc[a].get("refused", 0) < 2, worth(acc[a])))
    left = [a for a in weak if acc[a].get("refused", 0) >= 2]
    left += [a for a in weak if a not in left][:max(0, min(8, len(new)), len(acc) - len(left) - MAX_PANEL)] if new else []
    for a in left:
        acc.pop(a)
    p["left"] = (p.get("left", []) + left)[-300:]
    p["swapped_at"] = store.iso()
    return new, left
