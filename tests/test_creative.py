"""Offline tests for the creative pattern engine (intel/panel, watch, patterns, creative): Instagram and the
AI are faked, files go to a temp folder, a tiny video is made with ffmpeg when it is installed.
    python -m unittest tests.test_creative
"""
import datetime as dt
import importlib.util
import json
import os
import pathlib
import runpy
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
import learning  # noqa: E402
from intel import ai, collect, content, creative, movement, panel, patterns, store, trends_ig, watch  # noqa: E402

NOW = dt.datetime(2026, 12, 23, 12, 0, tzinfo=dt.timezone.utc)
day = lambda n: (NOW - dt.timedelta(days=n)).strftime("%Y-%m-%dT%H:%M:%S+0000")


def media(i, views, days=5, likes=None, file=True):
    return {"id": str(i), "media_type": "VIDEO", "media_product_type": "REELS", "view_count": views, "comments_count": 0,
            "like_count": views // 10 if likes is None else likes, "timestamp": day(days), "permalink": f"https://www.instagram.com/reel/{i}/",
            "caption": "c", "thumbnail_url": "https://x.cdninstagram.com/a.jpg", **({"media_url": "https://x.cdninstagram.com/a.mp4"} if file else {})}


def video(i, group, pats, account, niche, days, **k):
    return {"id": str(i), "group": group, "account": account, "niche": niche, "posted": (NOW - dt.timedelta(days=days)).isoformat(),
            "patterns": list(pats), "rel": 3, **k}


def pat(i, category="storytelling"):
    return {"id": i, "category": category, "name": i, "mechanic": "m", "why": "w", "how_to": "h"}


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.patches = [mock.patch.object(store, "DIR", pathlib.Path(self.tmp.name)), mock.patch.object(store, "now", lambda: NOW),
                        mock.patch.dict(os.environ, {"IG_TOKEN": "x", "IG_USER_ID": "1"}), mock.patch.dict(learning.USAGE, clear=True)]
        for p in self.patches:
            p.start()

    def tearDown(self):
        for p in reversed(self.patches):
            p.stop()
        self.tmp.cleanup()


class PanelTest(Base):
    def test_niches_take_turns_and_harish_accounts_stay(self):
        p = panel.load()
        first = panel.choose(p, 16)
        self.assertTrue(set(first[:4]) <= set(panel.STARTERS))  # a quarter for those who start trends
        self.assertGreaterEqual(len({p["accounts"][a]["niche"] for a in first}), 12)
        for a in first:
            p["accounts"][a]["last_read"] = store.iso()
        self.assertFalse(set(first) & set(panel.choose(p, 16)))
        for a in p["accounts"].values():
            a.update(refused=5, reads=9)
        _, left = panel.swap(p, [{"handle": "@New.Maker", "niche": "Pottery"}, {"handle": "bad handle!", "niche": "x"}, "junk"])
        self.assertIn("new.maker", p["accounts"])
        self.assertTrue(set(panel.WATCHED) | set(panel.LOCAL) <= set(p["accounts"]))
        self.assertIn("pixar", left)
        self.assertNotIn("pixar", panel.load()["accounts"] if store.save(panel.FILE, p) else p["accounts"])

    def test_hits_are_measured_against_their_own_account(self):
        ms = panel.score([media(i, 1000) for i in range(6)] + [media("hit", 5000), media("bought", 9000, likes=100)])
        rel = {m["id"]: m["rel"] for m in ms}
        self.assertEqual(rel["hit"], 5.0)
        self.assertLess(rel["bought"], 2)  # views without likes were paid for
        for m in ms:
            m.update(account="a", niche="food", local=False)
        hits, ordinary = panel.pick({"a": ms}, set(), 8, 5, 2.0)
        self.assertEqual([m["id"] for m in hits], ["hit"])
        self.assertEqual(ordinary[0]["account"], "a")
        self.assertEqual(panel.pick({"a": ms}, {"hit"}, 8, 5, 2.0), ([], []))

    def test_no_niche_fills_a_round(self):
        found = {}
        for i in range(10):
            niche = "food" if i < 8 else "art"
            ms = panel.score([media(f"{i}-{k}", 100) for k in range(6)] + [media(f"{i}-hit", 900 + i)])
            found[f"a{i}"] = [{**m, "account": f"a{i}", "niche": niche} for m in ms]
        hits, _ = panel.pick(found, set(), 8, 0, 2.0)
        self.assertEqual(sorted(m["niche"] for m in hits), ["art", "art", "food", "food"])

    def test_reading_stops_before_the_allowance_posting_needs(self):
        def graph(path, **p):
            learning.USAGE["pct"] = 60
            return {"business_discovery": {"followers_count": 9_000_000, "media": {"data": [media(i, 100) for i in range(6)]}}}
        p = panel.load()
        with mock.patch.object(learning, "graph_get", graph):
            found, errors = panel.read(p, ["zachking", "khaby00"])
        self.assertEqual((list(found), len(errors)), (["zachking"], 1))

    def test_only_really_popular_accounts_are_used(self):
        graph = lambda path, **k: {"business_discovery": {"followers_count": 400_000, "media": {"data": [media(i, 100) for i in range(6)]}}}
        p = panel.load()
        with mock.patch.object(learning, "graph_get", graph):
            found, _ = panel.read(p, ["pixar", "logokuhe", "nakkalites"])
        self.assertEqual(set(found), {"logokuhe", "nakkalites"})  # Harish's own picks may be small
        self.assertIn("pixar", panel.swap(p, [])[1])

    def test_who_was_first_with_a_pattern(self):
        vids = [video(i, "hit", ["x"], a, "n", d) for i, (a, d) in enumerate([("late", 3), ("starter", 20), ("mid", 9)])]
        self.assertEqual(panel.firsts(vids + [video("o", "hit", ["y"], "alone", "n", 30)]), {"starter": 1})

    def test_a_refused_account_rests_but_a_limit_stops_everything(self):
        p = panel.load()
        with mock.patch.object(learning, "graph_get", side_effect=learning.GraphError({"message": "Invalid user id", "code": 110})):
            panel.read(p, ["pixar"])
        self.assertNotIn("pixar", panel.choose(p, 200))
        with mock.patch.object(learning, "graph_get", side_effect=learning.GraphError({"message": "Application request limit reached", "code": 4})):
            self.assertRaises(learning.GraphError, panel.read, p, ["zachking"])


class WatchTest(Base):
    @unittest.skipUnless(shutil.which("ffmpeg"), "needs ffmpeg")
    def test_cuts_are_counted(self):
        path = pathlib.Path(self.tmp.name) / "v.mp4"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "color=red:s=90x160:d=1:r=24", "-f", "lavfi", "-i", "color=blue:s=90x160:d=1:r=24",
                        "-f", "lavfi", "-i", "color=white:s=90x160:d=2:r=24", "-filter_complex", "concat=n=3:v=1", str(path)], check=True)
        m = watch.measure(path)
        self.assertEqual((m["cuts"], m["first_cut"], m["duration"]), (2, 1.0, 4.0))
        self.assertEqual(set(watch.sheets(path, 4)), {"opening.jpg", "whole.jpg"})

    @unittest.skipUnless(shutil.which("ffmpeg") and importlib.util.find_spec("cv2"), "needs ffmpeg and OpenCV")
    def test_camera_moves_are_told_apart(self):
        import cv2
        import numpy as np
        rng = np.random.default_rng(3)
        wall = cv2.GaussianBlur(cv2.resize(rng.integers(0, 256, (240, 160), np.uint8), (640, 960), interpolation=cv2.INTER_NEAREST), (0, 0), 1.5)
        hand = np.cumsum(rng.normal(0, 2, (24, 2)), axis=0)

        def film(at):  # at(i) = (zoom, right, down) of frame i; a caption that never moves lies on top
            out = []
            for i in range(24):
                z, x, y = at(i)
                g = cv2.warpAffine(wall, np.float32([[z, 0, 135 - 320 * z + x], [0, z, 240 - 480 * z + y]]), (270, 480))
                cv2.putText(g, "RXT", (60, 400), cv2.FONT_HERSHEY_SIMPLEX, 2, 255, 6)
                out.append(g)
            return np.array(out)
        for want, at in (("push-in", lambda i: (1 + .01 * i, 0, 0)), ("pull-back", lambda i: (1.3 - .01 * i, 0, 0)),
                         ("sideways", lambda i: (1, -2 * i, 0)), ("up or down", lambda i: (1, 0, 2 * i)),
                         ("still", lambda i: (1, 0, 0)), ("shaky", lambda i: (1, *hand[i]))):
            self.assertEqual(movement.shot_move(film(at)), want)
        talking = film(lambda i: (1, 0, 0))  # somebody who sways in front of a set that stands still
        for i, g in enumerate(talking):
            g[150:400, 60 + 2 * i:190 + 2 * i] = wall[300:550, 200:330]
        self.assertEqual(movement.shot_move(talking), "still")
        self.assertIsNone(movement.shot_move(np.zeros((24, 480, 270), np.uint8)))  # nothing to follow: no guess

    def test_a_video_is_still_measured_when_the_camera_check_fails(self):
        self.assertNotIn("Camera, measured", watch.text("video", "c", {"duration": 4, "cuts": 0, "shot_s": 4}))
        self.assertIn("push-in 80%, still 20%", watch.text("video", "c", {"duration": 4, "cuts": 0, "shot_s": 4, "camera": {"push-in": .8, "still": .2}}))
        if shutil.which("ffmpeg"):
            path = pathlib.Path(self.tmp.name) / "v.mp4"
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "color=red:s=90x160:d=2:r=24", str(path)], check=True)
            with mock.patch.object(movement, "moves", side_effect=ImportError("no cv2")):
                self.assertEqual(watch.measure(path)["duration"], 2.0)

    def test_only_flash_lite_watches_and_a_used_up_day_is_not_asked_again(self):
        from types import SimpleNamespace as N
        asked, day_over = [], "429 RESOURCE_EXHAUSTED {'quotaId': 'GenerateRequestsPerDayPerProjectPerModel-FreeTier'}"

        def answer(model, contents, config):
            asked.append(model)
            if model.startswith("gemini-3.8"):
                raise RuntimeError(day_over)
            if len(asked) == 2:
                raise RuntimeError("503 UNAVAILABLE")
            return N(text='{"subject": "s", "notes": []}')
        names = ["gemini-3.8-flash", "gemini-3.5-flash-lite", "gemini-3.8-flash-lite", "gemini-3.8-flash-lite-tts", "gemini-3.5-flash"]
        client = N(models=N(list=lambda: [N(name="models/" + n) for n in names], generate_content=answer))
        genai = mock.MagicMock(Client=lambda **k: client)  # Google's library is not installed where the tests run
        with mock.patch.dict(sys.modules, {"google": N(genai=genai), "google.genai": genai}), mock.patch.dict(os.environ, {"GEMINI_API_KEY": "x"}), \
                mock.patch.object(watch.time, "sleep"), mock.patch.object(watch, "_MODELS", []), mock.patch.dict(watch._FAILS, clear=True), \
                mock.patch.object(watch, "_NEXT", [0.0]):
            for _ in range(2):
                self.assertEqual(watch.gemini("p", b"x", "video/mp4")["subject"], "s")
        self.assertEqual(asked, ["gemini-3.8-flash-lite"] + ["gemini-3.5-flash-lite"] * 3)
        self.assertIn("PerDay", watch.why_not(RuntimeError(day_over)))

    def test_only_instagram_files_are_fetched(self):
        for url in ("http://x.cdninstagram.com/a", "https://evil.com/a", "https://cdninstagram.com.evil.com/a", "file:///etc/passwd"):
            self.assertRaises(ValueError, watch.download, url, "/dev/null")

    def test_answers_are_cut_to_shape(self):
        note = lambda c, w="w": {"category": c, "what": w, "at": True}
        d = watch.clean({"subject": "s" * 500, "notes": [note("attention"), note("attention"), note("attention"), note("nonsense"), note("editing"), "x"]},
                        watch.COVER_ONLY)
        self.assertEqual([n["category"] for n in d["notes"]], ["attention", "attention"])
        self.assertIsNone(d["notes"][0]["at"])
        self.assertEqual(len(d["subject"]), 80)

    def test_the_watcher_is_never_told_what_was_a_hit(self):
        t = watch.text("video", "cap", {"duration": 9, "cuts": 3, "shot_s": 2}).lower()
        for word in ("views", "viral", " hit", "times its"):
            self.assertNotIn(word, t)


class PatternsTest(Base):
    def test_common_in_hits_beats_common_everywhere(self):
        hits = [video(f"h{i}", "hit", ["good", "everywhere"] if i < 9 else ["everywhere"], f"a{i % 6}", f"n{i % 5}", 3 + i) for i in range(12)]
        plain = [video(f"o{i}", "ordinary", ["everywhere"], f"a{i % 6}", f"n{i % 5}", 3 + i) for i in range(12)]
        db = patterns.rebuild({k: pat(k) for k in ("good", "everywhere", "unused")}, hits + plain, NOW)
        by = {p["id"]: p for p in db["patterns"]}
        self.assertEqual(set(by), {"good", "everywhere"})
        self.assertGreater(by["good"]["lift"], 5)
        self.assertEqual(by["good"]["confidence"], "high")
        self.assertEqual(by["everywhere"]["stage"], "saturated")
        self.assertEqual(db["patterns"][0]["id"], "good")
        self.assertEqual(by["good"]["often_with"], {"everywhere": 9})

    def test_one_niche_never_gets_past_low(self):
        vids = [video(i, "hit", ["x"], f"a{i % 6}", "food", 3) for i in range(12)]
        self.assertEqual(patterns.rebuild({"x": pat("x")}, vids, NOW)["patterns"][0]["confidence"], "low")

    def test_stages_follow_the_posting_days(self):
        def vids(now_n, before_n):
            return ([video(f"n{i}", "hit", ["x"] if i < now_n else [], f"a{i % 5}", f"n{i % 5}", 4) for i in range(10)]
                    + [video(f"b{i}", "hit", ["x"] if i < before_n else [], f"a{i % 5}", f"n{i % 5}", 30) for i in range(10)])
        stage = lambda *a: patterns.rebuild({"x": pat("x")}, vids(*a), NOW)["patterns"][0]["stage"]
        self.assertEqual([stage(5, 0), stage(7, 2), stage(1, 6), stage(5, 5), stage(1, 1)],
                         ["emerging", "accelerating", "declining", "mainstream", "watching"])

    def test_a_cover_counts_half_and_an_article_counts_nothing(self):
        known = {"x": pat("x"), "y": {**pat("y"), "reported": [{"kind": "reported", "date": NOW.isoformat(), "url": "https://a"}]}}
        db = patterns.rebuild(known, [video(i, "hit", ["x"], f"a{i}", "n", 3, seen="cover") for i in range(4)], NOW)
        by = {p["id"]: p for p in db["patterns"]}
        self.assertEqual((by["x"]["hits"], by["y"]["hits"], by["y"]["stage"]), (2.0, 0, "watching"))

    def test_notes_become_patterns_without_their_subject(self):
        note = lambda w, c="storytelling": {"category": c, "what": w}
        new = {"category": "storytelling", "name": "Ending shown first", "mechanic": "m", "why": "w", "how_to": "h", "any_subject": ["a", "b", "c"]}
        answer = {"notes": {"o1": "n1", "o2": "n2", "o3": "known-one", "o4": None, "o5": "not-in-library"},
                  "new": {"n1": new, "n2": {**new, "name": "The chef.bob trick"}}, "same": {"twin": "known-one", "known-one": "other"}}
        known = {"known-one": pat("known-one"), "twin": pat("twin"), "other": pat("other", "visual")}
        store.save(patterns.VIDEOS, {"videos": [video("old", "hit", ["twin"], "z", "n", 9)]})
        v = [{**video("v1", "hit", [], "chef.bob", "food", 3), "notes": [note("1"), note("2")]},
             {**video("v2", "hit", [], "b", "art", 3), "notes": [note("3"), note("4"), note("5")]}]
        self.assertTrue(patterns.name(v, known, lambda *a: answer))
        self.assertEqual([x["patterns"] for x in v], [["ending-shown-first"], ["known-one"]])
        self.assertNotIn("notes", v[0])
        self.assertEqual(set(known), {"known-one", "other", "ending-shown-first"})  # a twin joined, a named creator refused
        self.assertEqual(patterns.videos()[0]["patterns"], ["known-one"])

    def test_only_videos_watched_the_same_way_are_compared(self):
        vids = ([video(f"f{i}", "hit", ["x"], f"a{i}", "n", 3, seen="frames") for i in range(9)] + [video(f"h{i}", "hit", [], f"b{i}", "n", 3) for i in range(8)]
                + [video(f"o{i}", "ordinary", ["x"] if i < 3 else [], f"b{i}", "n", 3) for i in range(8)])
        x = patterns.rebuild({"x": pat("x")}, vids, NOW)["patterns"][0]
        self.assertEqual(x["hits"], 9)
        self.assertLess(x["lift"], 1)  # the frames' longer notes don't make it look like a hit technique

    def test_narrow_patterns_are_joined_and_old_names_still_count(self):
        known = {f"p{i}": pat(f"p{i}", "attention" if i < 30 else "visual") for i in range(40)}
        known["p1"].update(merged=["p-older"], reported=[{"url": "https://a", "date": NOW.isoformat()}])
        vids = [video(i, "hit", [f"p{i}"], f"a{i}", "n", 3) for i in range(40)]
        self.assertTrue(patterns.too_fine(known, vids))
        self.assertFalse(patterns.too_fine(known, vids + vids))
        group = lambda name, *ids, **k: {"category": "attention", "members": list(ids), "name": name, "mechanic": "m", "why": "w", "how_to": "h",
                                         "any_subject": ["a", "b", "c"], **k}
        answer = {"groups": [group("Something unexplained comes first", "p0", "p1", "p2", "p35", "nope"), group("Too late", "p2", "p3"),
                             group("The a7 opening", "p4", "p5"), group("Alone", "p6"), "junk"]}
        self.assertTrue(patterns.tidy(known, vids, lambda *a: answer))
        i = "something-unexplained-comes-first"
        self.assertEqual([v["patterns"] for v in vids[:6]], [[i], [i], [i], ["p3"], ["p4"], ["p5"]])
        self.assertEqual((len(known), known[i]["merged"], len(known[i]["reported"])), (38, ["p-older", "p0", "p1", "p2"], 1))
        self.assertEqual(patterns.current(known)["p-older"], i)
        self.assertFalse(patterns.tidy(known, vids, mock.Mock(side_effect=RuntimeError("busy"))))
        self.assertEqual(len(known), 38)

    def test_a_failed_answer_keeps_the_notes(self):
        v = [{**video("v1", "hit", [], "a", "n", 3), "notes": [{"category": "visual", "what": "w"}]}]
        self.assertFalse(patterns.name(v, {}, mock.Mock(side_effect=RuntimeError("busy"))))
        self.assertIn("notes", v[0])


class RoundTest(Base):
    """A whole round: read, watch, sort, count, save; then the next one is not due for a day."""

    def setUp(self):
        super().setUp()
        store.save(content.FILE, {"posts": {"mine": {"folder": "f", "genre": "hot-take"}}})
        self.names = {"n": 0}

    def graph(self, path, **p):
        if path.endswith("/media"):
            return {"data": [media("mine", 50), media("team", 50)]}
        a = p["fields"].split("(")[1].split(")")[0]
        return {"business_discovery": {"followers_count": 5_000_000, "media": {"data": [media(f"{a}{i}", 100) for i in range(6)] + [media(f"{a}-hit", 900)]}}}

    def ask(self, prompt, step, web=False, check=None, pictures=None):
        self.names[step] = self.names.get(step, 0) + 1
        if step == "creative-web":
            return {"changes": [{"category": "storytelling", "what": "w", "claim": "c", "source_title": "t", "source_url": "https://about.instagram.com/x"}],
                    "accounts": [{"handle": "fresh.maker", "niche": "pottery"}]}
        notes = json.loads(prompt.split("Notes: ")[1].split("\nReturn")[0])
        return {"notes": {k: "n1" for k in notes}, "new": {"n1": {"category": "storytelling", "name": "Ending shown first", "mechanic": "m",
                                                                   "why": "w", "how_to": "h", "any_subject": ["a", "b", "c"]}}}

    def run_round(self, seen=None, force=False):
        look = lambda ms, **k: {m["id"]: {"subject": "s", "seen": "video", "notes": [{"category": "storytelling", "what": "w"}]} for m in ms}
        with mock.patch.object(learning, "graph_get", self.graph), mock.patch.object(watch, "describe", seen or look), \
                mock.patch.object(ai, "claude_json", self.ask), mock.patch.object(ai, "claude_ready", lambda **k: (True, None)), \
                mock.patch.object(trends_ig, "opportunities"):
            creative.refresh(force)

    def test_a_round_end_to_end(self):
        self.assertTrue(creative.due())
        self.run_round()
        db, vids = store.load(patterns.FILE), patterns.videos()
        self.assertEqual({v["group"] for v in vids}, {"hit", "ordinary", "ours"})
        self.assertEqual([v["id"] for v in vids if v["group"] == "ours"], ["mine"])  # the team's own post is not the bot's
        self.assertFalse(any("notes" in v for v in vids))
        self.assertEqual([p["id"] for p in db["patterns"]], ["ending-shown-first"])
        p = db["patterns"][0]
        self.assertEqual((p["hits"], p["ordinary"], p["ours"], len(p["niches"])), (16, 10, 1, 16))  # the first round is twice the size
        self.assertIn("reported", {e["kind"] for e in p["evidence"]})
        self.assertIn("fresh.maker", store.load(panel.FILE)["accounts"])
        self.assertFalse(creative.due())
        asked = dict(self.names)
        self.run_round()  # not due: nothing is read or asked
        self.assertEqual(self.names, asked)

    def test_a_failed_sort_loses_nothing(self):
        good, self.ask = self.ask, mock.Mock(side_effect=RuntimeError("busy"))
        with mock.patch.object(ai, "ask_json", side_effect=RuntimeError("busy")):
            self.run_round()
        self.assertEqual(sum("notes" in v for v in patterns.videos()), 27)
        self.ask = good
        self.run_round(seen=lambda ms, **k: {}, force=True)
        self.assertEqual(sum("notes" in v for v in patterns.videos()), 0)
        self.assertEqual(store.load(patterns.FILE)["patterns"][0]["hits"], 16)

    def test_a_round_that_watched_little_is_repeated_in_hours(self):
        order, note = [], {"subject": "s", "seen": "video", "notes": [{"category": "storytelling", "what": "w"}]}

        def few(ms, claude_max=0, **k):
            order.append([m["id"] for m in ms])
            order.append(claude_max)
            return {m["id"]: {**note, "by": "claude"} for m in ms[:6]}
        self.run_round(seen=few)
        self.assertEqual({v["group"] for v in patterns.videos()}, {"hit", "ordinary", "ours"})  # both kinds, even among six
        p = store.load(panel.FILE)
        first = order[0]
        gone = [i for i in first[6:] if i.endswith("-hit")]
        self.assertFalse(p["accounts"][gone[0][:-4]].get("last_read"))  # its turn comes again, and it is not counted yet
        self.assertFalse(p["accounts"][gone[0][:-4]].get("hits"))
        self.assertFalse(p["missed"])  # the AI was busy; the videos are not to blame
        self.assertFalse(creative.due())
        with mock.patch.object(store, "now", lambda: NOW + dt.timedelta(hours=5)):
            self.assertTrue(creative.due())
            self.run_round(seen=few)
        self.assertEqual((order[1], order[3]), (watch.CLAUDE_MAX, 0))  # Claude helps out once a day
        self.assertTrue(set(gone) & set(order[2]))

    def test_a_video_that_never_works_is_left_alone(self):
        bad, asked, self.names["n"] = None, [], 0

        def all_but_one(ms, **k):
            nonlocal bad
            bad = bad or ms[0]["id"]
            asked.append(bad in [m["id"] for m in ms])
            return {m["id"]: {"subject": "s", "seen": "video", "notes": []} for m in ms if m["id"] != bad}
        for i in range(5):
            with mock.patch.object(store, "now", lambda: NOW + dt.timedelta(hours=i)):
                self.run_round(seen=all_but_one, force=True)
        self.assertEqual(asked, [True] * 3 + [False] * 2)

    def test_a_ticked_round_is_done_once(self):
        with mock.patch.object(sys, "argv", ["intel", "run", "trends"]), mock.patch("intel.collect.run"), mock.patch("intel.tags.run"), \
                mock.patch("intel.analyze.run"), mock.patch("intel.learn.run"), mock.patch("intel.viral_results.run"), mock.patch("intel.camera.run"), \
                mock.patch("intel.creative.refresh") as creative_round, mock.patch("intel.discover.refresh") as scouts:
            runpy.run_module("intel", run_name="__main__")
        creative_round.assert_called_once_with(force=True)
        scouts.assert_called_once_with(force=False)

    def test_instagram_limiting_us_pauses_and_is_retried_in_hours(self):
        with mock.patch.object(self, "graph", side_effect=learning.GraphError({"message": "Application request limit reached", "code": 4})):
            self.run_round()
        self.assertTrue(collect.paused_until())
        self.assertFalse(creative.due())
        with mock.patch.object(store, "now", lambda: NOW + dt.timedelta(hours=5)):
            self.assertTrue(creative.due())


if __name__ == "__main__":
    unittest.main()
