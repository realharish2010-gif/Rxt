"""Offline tests for Facebook and YouTube cross-posting (crosspost.py): no network calls.
    python -m unittest tests.test_crosspost
"""
import json
import os
import pathlib
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
import crosspost  # noqa: E402

REEL = {"format": "reel", "folder": "2026-12-15_140000", "topic": "Build an emergency fund",
        "hook": "Your first emergency fund starts with one small step",
        "caption": "One small step a payday adds up.\n\n#money #savings #EmergencyFund\n\nEducational content only."}
FB_KEYS = {"POST_FACEBOOK": "true", "FB_PAGE_ID": "123", "FB_PAGE_TOKEN": "page-token"}
YT_KEYS = {"POST_YOUTUBE": "true", "YT_CLIENT_ID": "id", "YT_CLIENT_SECRET": "secret", "YT_REFRESH_TOKEN": "refresh"}


class Resp:
    def __init__(self, body=None, ok=True, headers=None):
        self._body, self.ok, self.headers = body or {}, ok, headers or {}
        self.text = json.dumps(self._body)

    def json(self):
        return self._body


def video_file(tmp):
    v = pathlib.Path(tmp) / "reel.mp4"
    v.write_bytes(b"\0" * 1000)
    return v


class Switches(unittest.TestCase):
    def test_off_by_default_does_nothing(self):
        with mock.patch.dict(os.environ, {}, clear=True), mock.patch("requests.post") as post:
            self.assertEqual(crosspost.run(REEL, "missing.mp4"), {})
            post.assert_not_called()

    def test_carousels_stay_on_instagram(self):
        with mock.patch.dict(os.environ, {**FB_KEYS, **YT_KEYS}, clear=True), mock.patch("requests.post") as post:
            self.assertEqual(crosspost.run({**REEL, "format": "carousel"}, "x.mp4"), {})
            post.assert_not_called()

    def test_missing_keys_skip_cleanly(self):
        with tempfile.TemporaryDirectory() as tmp, \
                mock.patch.dict(os.environ, {"POST_FACEBOOK": "true", "POST_YOUTUBE": "TRUE"}, clear=True), \
                mock.patch("requests.post") as post, mock.patch("requests.get") as get:
            done = crosspost.run(REEL, video_file(tmp))
        self.assertIn("FB_PAGE_ID", done["facebook"]["skipped"])
        self.assertIn("YT_CLIENT_ID", done["youtube"]["skipped"])
        post.assert_not_called()
        get.assert_not_called()

    def test_missing_video_skips(self):
        with mock.patch.dict(os.environ, FB_KEYS, clear=True), mock.patch("requests.post") as post:
            done = crosspost.run(REEL, "/nowhere/reel.mp4")
        self.assertIn("skipped", done["facebook"])
        post.assert_not_called()

    def test_errors_never_raise_and_the_other_network_still_runs(self):
        calls = []

        def fake_post(url, **kw):
            calls.append(url)
            if "facebook" in url:
                raise SystemExit("boom")  # even a SystemExit must not stop the run
            return Resp({"error": "invalid_grant"}, ok=False)

        with tempfile.TemporaryDirectory() as tmp, \
                mock.patch.dict(os.environ, {**FB_KEYS, **YT_KEYS}, clear=True), \
                mock.patch("requests.post", side_effect=fake_post):
            done = crosspost.run(REEL, video_file(tmp))
        # the saved record keeps a fixed note only: provider text stays in the run log
        self.assertEqual(done["facebook"], {"error": "upload failed, see the run log"})
        self.assertEqual(done["youtube"], {"error": "upload failed, see the run log"})
        self.assertTrue(any("oauth2" in c for c in calls))

    def test_trial_reels_stay_on_instagram(self):
        with mock.patch.dict(os.environ, {**FB_KEYS, **YT_KEYS}, clear=True), mock.patch("requests.post") as post:
            done = crosspost.run({**REEL, "trial": "auto"}, "x.mp4")
        self.assertIn("trial", done["facebook"]["skipped"])
        self.assertIn("trial", done["youtube"]["skipped"])
        post.assert_not_called()

    def test_saves_after_each_network(self):
        saved = []
        with mock.patch.dict(os.environ, {"POST_FACEBOOK": "true", "POST_YOUTUBE": "true"}, clear=True):
            crosspost.run(REEL, "/nowhere/reel.mp4", save=lambda d: saved.append(dict(d)))
        self.assertEqual([sorted(d) for d in saved], [["facebook"], ["facebook", "youtube"]])


class Facebook(unittest.TestCase):
    def test_start_upload_finish(self):
        seen = []

        def fake_post(url, data=None, headers=None, timeout=None):
            seen.append((url, data if isinstance(data, dict) else "<bytes>", headers))
            if url.endswith("/video_reels") and data["upload_phase"] == "start":
                return Resp({"video_id": "v1", "upload_url": "https://rupload.facebook.com/video-upload/v27.0/v1"})
            return Resp({"success": True})

        live = Resp({"status": {"video_status": "ready", "publishing_phase": {"status": "complete"}}})
        with tempfile.TemporaryDirectory() as tmp, mock.patch.dict(os.environ, FB_KEYS, clear=True), \
                mock.patch("requests.post", side_effect=fake_post), \
                mock.patch("requests.get", return_value=live) as get:
            done = crosspost.run(REEL, video_file(tmp))
        self.assertEqual(done, {"facebook": {"id": "v1"}})
        self.assertEqual(seen[1][2]["file_size"], "1000")
        self.assertEqual(seen[1][2]["Authorization"], "OAuth page-token")
        self.assertEqual(seen[1][2]["Content-Type"], "application/octet-stream")
        self.assertNotIn("access_token", get.call_args.kwargs["params"])
        finish = seen[2][1]
        self.assertEqual((finish["upload_phase"], finish["video_state"], finish["description"]),
                         ("finish", "PUBLISHED", REEL["caption"]))

    def test_ready_but_not_published_is_unconfirmed_not_posted(self):
        def fake_post(url, data=None, headers=None, timeout=None):
            if url.endswith("/video_reels") and data["upload_phase"] == "start":
                return Resp({"video_id": "v2"})
            return Resp({"success": True})

        waiting = Resp({"status": {"video_status": "ready", "publishing_phase": {"status": "in_progress"}}})
        with tempfile.TemporaryDirectory() as tmp, mock.patch.dict(os.environ, FB_KEYS, clear=True), \
                mock.patch("requests.post", side_effect=fake_post), mock.patch("requests.get", return_value=waiting), \
                mock.patch("time.sleep"):
            done = crosspost.run(REEL, video_file(tmp))
        self.assertEqual(done["facebook"]["id"], "v2")
        self.assertIn("not confirmed", done["facebook"]["unconfirmed"])

        failed = Resp({"status": {"video_status": "ready", "publishing_phase": {"status": "error"}}})
        with tempfile.TemporaryDirectory() as tmp, mock.patch.dict(os.environ, FB_KEYS, clear=True), \
                mock.patch("requests.post", side_effect=fake_post), mock.patch("requests.get", return_value=failed):
            self.assertEqual(crosspost.run(REEL, video_file(tmp))["facebook"],
                             {"error": "upload failed, see the run log", "id": "v2"})

    def test_page_token_from_instagram_token(self):
        keys = {"POST_FACEBOOK": "true", "FB_PAGE_ID": "123", "IG_TOKEN": "user"}
        with mock.patch.dict(os.environ, keys, clear=True), \
                mock.patch("requests.get", return_value=Resp({"access_token": "derived"})) as get:
            self.assertEqual(crosspost.page_token("123"), "derived")
        self.assertEqual(get.call_args.kwargs["headers"], {"Authorization": "Bearer user"})
        self.assertNotIn("access_token", get.call_args.kwargs["params"])
        with mock.patch.dict(os.environ, keys, clear=True), \
                mock.patch("requests.get", return_value=Resp({"error": {}}, ok=False)):
            with self.assertRaises(crosspost.Skip):
                crosspost.page_token("123")


class YouTube(unittest.TestCase):
    def test_title_description_tags(self):
        self.assertEqual(crosspost.youtube_title(REEL), "Your first emergency fund starts with one small step #Shorts")
        long = crosspost.youtube_title({"hook": "word " * 40 + "<b>"})
        self.assertLessEqual(len(long), 100)
        self.assertTrue(long.endswith(" #Shorts"))
        self.assertNotIn("<", crosspost.youtube_description({"caption": "a <b> c"}))
        self.assertEqual(crosspost.youtube_tags(REEL["caption"] + " #money #Shorts"), ["money", "savings", "EmergencyFund"])

    def test_resumable_upload(self):
        posts = []

        def fake_post(url, params=None, headers=None, data=None, timeout=None):
            posts.append((url, params, headers, data))
            if "oauth2" in url:
                return Resp({"access_token": "at"})
            return Resp({}, headers={"Location": "https://upload.example/session"})

        put = mock.Mock(return_value=Resp({"id": "yt1", "status": {"privacyStatus": "public"}}))
        with tempfile.TemporaryDirectory() as tmp, mock.patch.dict(os.environ, YT_KEYS, clear=True), \
                mock.patch.object(crosspost, "CFG", {}), mock.patch.object(crosspost, "video_shape", return_value=(30.0, 1080, 1920)), \
                mock.patch("requests.post", side_effect=fake_post), mock.patch("requests.put", put):
            done = crosspost.run(REEL, video_file(tmp))
        self.assertEqual(done, {"youtube": {"id": "yt1", "privacy": "public"}})
        meta = json.loads(posts[1][3])
        self.assertEqual(meta["status"], {"privacyStatus": "public", "selfDeclaredMadeForKids": False})
        self.assertEqual(meta["snippet"]["categoryId"], "27")
        self.assertEqual(posts[1][2]["X-Upload-Content-Length"], "1000")
        self.assertEqual(put.call_args.args[0], "https://upload.example/session")

    def test_too_long_or_wide_is_not_a_short(self):
        for shape, why in (((181.0, 1080, 1920), "3 minutes"), ((30.0, 1920, 1080), "wider")):
            with tempfile.TemporaryDirectory() as tmp, mock.patch.dict(os.environ, YT_KEYS, clear=True), \
                    mock.patch.object(crosspost, "video_shape", return_value=shape), mock.patch("requests.post") as post:
                done = crosspost.run(REEL, video_file(tmp))
            self.assertIn(why, done["youtube"]["skipped"])
            post.assert_not_called()


class MainStep(unittest.TestCase):
    """main.py crosspost: only the Reel this run just published, results saved with it."""

    def setUp(self):
        import main
        self.main, self.tmp = main, tempfile.TemporaryDirectory()
        t = pathlib.Path(self.tmp.name)
        self.patches = [mock.patch.object(main, "POSTS", t), mock.patch.object(main, "LATEST", t / "latest.json"),
                        mock.patch.object(main, "PUBLISHED", t / "published.json")]
        for p in self.patches:
            p.start()
        main.LATEST.write_text(json.dumps({**REEL, "posted": True}))
        main.PUBLISHED.write_text(json.dumps([{"folder": "old"}, {"folder": REEL["folder"]}]))

    def tearDown(self):
        for p in self.patches:
            p.stop()
        self.tmp.cleanup()

    def test_only_the_reel_this_run_published(self):
        with mock.patch.dict(os.environ, {"POST_YOUTUBE": "true", "CROSSPOST_FOLDER": "someone-else"}, clear=True), \
                mock.patch("crosspost.run") as run:
            self.main.cross_post()
        run.assert_not_called()

    def test_results_saved_with_the_post(self):
        with mock.patch.dict(os.environ, {"POST_YOUTUBE": "true", "CROSSPOST_FOLDER": REEL["folder"]}, clear=True):
            self.main.cross_post()
        latest = json.loads(self.main.LATEST.read_text())
        log = json.loads(self.main.PUBLISHED.read_text())
        self.assertIn("skipped", latest["crossposts"]["youtube"])
        self.assertEqual(log[-1]["crossposts"], latest["crossposts"])
        self.assertNotIn("crossposts", log[0])
        with mock.patch.dict(os.environ, {"POST_YOUTUBE": "true", "CROSSPOST_FOLDER": REEL["folder"]}, clear=True), \
                mock.patch("crosspost.run") as run:
            self.main.cross_post()  # already done: never twice
        run.assert_not_called()

    def test_errors_never_escape(self):
        with mock.patch.dict(os.environ, {"CROSSPOST_FOLDER": REEL["folder"]}, clear=True), \
                mock.patch("crosspost.run", side_effect=RuntimeError("x")):
            self.main.cross_post()


if __name__ == "__main__":
    unittest.main()
