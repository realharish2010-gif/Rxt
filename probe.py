"""Temporary, read-only: which accounts Instagram lets us read, and whether video files and view counts come with them."""
import json, os, statistics, time, datetime as dt, requests
G = "https://graph.facebook.com/v21.0"
import learning
G = learning.GRAPH
NEW = """juniperfoxx tuckerbudzyn girlwithdogs laurakampf evanandkatelyn hankgreen physicsfun cleoabram markrober kevinbparry pes_film extraweg beeple_crap
dudeperfect willsmith gymshark thefitnesschef_ wisdm nikkietutorials mikaylanogueira drewbinsky nasdaily karaandnate kylehanagami charlieputh jacobcollier
epicgardening jordi.koalitic brandonwoelfel ninja corporatenatalie subwaytakes itsqcp owen.han joshuaweissman thatdudecancook chrisramsay52
aiyyoshraddha yashrajmukhate funcho_official ashishchanchlani viraj_ghelani saloniagaur madangowri irfansview vjsiddhuvlogs
historyphotographed astro_alexandra floriangadsby jonthepotter donalskehan natgeowild jamescharles thelabrantfam mostlysane beerbiceps""".split()
F = "id,caption,media_type,media_product_type,like_count,comments_count,view_count,timestamp,permalink,media_url,thumbnail_url"
sample = None
for n in NEW:
    r = requests.get(f"{G}/{os.environ['IG_USER_ID']}", params={"access_token": os.environ["IG_TOKEN"],
        "fields": f"business_discovery.username({n}){{username,followers_count,media.limit(12){{{F}}}}}"}, timeout=40)
    use = {k: v for k, v in r.headers.items() if "usage" in k.lower()}
    d = r.json()
    if "error" in d:
        print(n, "ERR", d["error"].get("message", "")[:120], d["error"].get("error_user_msg", "")[:100] if d["error"].get("error_user_msg") else "")
    else:
        b = d["business_discovery"]; m = b.get("media", {}).get("data", [])
        v = [x for x in m if x.get("media_type") == "VIDEO"]
        ages = [(dt.datetime.now(dt.timezone.utc) - dt.datetime.strptime(x["timestamp"], "%Y-%m-%dT%H:%M:%S%z")).days for x in v]
        vc = [x.get("view_count") for x in v if x.get("view_count") is not None]
        print(n, b.get("followers_count"), "media", len(m), "video", len(v), "url", sum("media_url" in x for x in v), "thumb",
              sum("thumbnail_url" in x for x in v), "views", len(vc), "likes", sum("like_count" in x for x in v), "median views", statistics.median(vc) if vc else None, "ages", (min(ages), max(ages)) if ages else None)
        if sample is None and any("media_url" in x for x in v): sample = next(x for x in v if "media_url" in x)
    pct = 0
    try:
        for k, val in use.items():
            j = json.loads(val)
            for e in ([j] if "call_count" in j else [y for z in j.values() for y in z]):
                pct = max(pct, e.get("call_count", 0), e.get("total_cputime", 0), e.get("total_time", 0))
    except Exception as e: print("usage?", use)
    if pct >= 45: print("STOP at usage", use); break
    time.sleep(1)
print("usage", use)
if False:
    b = requests.get(sample["media_url"], timeout=60).content
    print("sample", sample["permalink"], len(b) / 1e6, "MB")
    open("/tmp/a.mp4", "wb").write(b)
    import subprocess
    subprocess.run("ffmpeg -v error -y -i /tmp/a.mp4 -vf scale=360:-2 -r 24 -c:v libx264 -crf 30 -ac 1 -b:a 48k /tmp/b.mp4", shell=True)
    small = open("/tmp/b.mp4", "rb").read(); print("small", len(small) / 1e6)
    from google import genai; from google.genai import types; import main
    c = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
    print(main.candidate_models(c))
    for model in main.candidate_models(c):
        try:
            t = time.time()
            r = c.models.generate_content(model=model, contents=types.Content(role="user", parts=[
                types.Part(inline_data=types.Blob(data=small, mime_type="video/mp4"), video_metadata=types.VideoMetadata(fps=3)),
                types.Part(text='Describe the creative mechanics of this video as JSON {"first_two_seconds": "...", "camera": "...", "cuts": "...", "sound": "..."}')]),
                config=types.GenerateContentConfig(response_mime_type="application/json", media_resolution="MEDIA_RESOLUTION_LOW"))
            print(model, round(time.time() - t), "s", r.text[:900], r.usage_metadata.total_token_count); break
        except Exception as e: print(model, "failed", str(e)[:300])
