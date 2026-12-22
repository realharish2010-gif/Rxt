"""Offline tests for Meta's AI label (ai_label.py): which Reels get it, the switch, and that a refused
label never costs a post.
    python -m unittest tests.test_ai_label
"""
import os
import pathlib
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
import ai_label  # noqa: E402
import crosspost  # noqa: E402
import reels  # noqa: E402

VOICED = {"format": "reel", "caption": "c", "render": {"music": "Highlight Reel (from 0:14.8) + voice (7 lines)"}}


class Answer:
    headers = {}

    def __init__(self, body=None, ok=True, text=""):
        self.body, self.ok, self.text = body or {}, ok, text

    def json(self):
        return self.body


class LabelTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.video = pathlib.Path(tmp.name) / "reel.mp4"
        self.video.write_bytes(b"x")

    def test_which_posts(self):
        with mock.patch.dict(os.environ, {"AI_LABEL": ""}):  # never set: on
            self.assertTrue(ai_label.wanted(VOICED))
            self.assertFalse(ai_label.wanted({**VOICED, "render": {"music": "Highlight Reel"}}))
            self.assertFalse(ai_label.wanted({"format": "reel", "queued": "q1"}))
            self.assertFalse(ai_label.wanted({**VOICED, "format": "carousel"}))
        for v, on in (("true", True), ("false", False), (" FALSE ", False)):
            with mock.patch.dict(os.environ, {"AI_LABEL": v}):
                self.assertIs(ai_label.wanted(VOICED), on)

    def instagram(self, switch, refuse=False):
        sent, post = [], dict(VOICED)

        def send(url, data=None, **k):
            if url.endswith("/media"):
                sent.append(dict(data))
                if refuse and ai_label.FIELD in data:
                    return Answer(ok=False, text='{"error": {"message": "Param is_ai_generated is not supported"}}')
            return Answer({"id": "1"})
        with mock.patch.dict(os.environ, {"AI_LABEL": switch}), mock.patch.object(reels.requests, "post", side_effect=send), \
                mock.patch.object(reels.requests, "get", return_value=Answer({"status_code": "FINISHED"})):
            self.assertEqual(reels._publish_once(post, "https://g/v27.0", "t", "u", self.video), "1")
        return sent, post

    def test_instagram(self):
        sent, post = self.instagram("")
        self.assertEqual((sent[0][ai_label.FIELD], post["ai_label"]), ("true", True))
        sent, post = self.instagram("false")
        self.assertNotIn(ai_label.FIELD, sent[0])
        self.assertNotIn("ai_label", post)

    def test_a_refused_label_never_costs_the_reel(self):
        sent, post = self.instagram("true", refuse=True)
        self.assertEqual([ai_label.FIELD in s for s in sent], [True, False])
        self.assertNotIn("ai_label", post)

    def facebook(self, switch, refuse=False):
        sent = []

        def send(url, data=None, **k):
            if isinstance(data, dict) and data.get("upload_phase") == "finish":
                sent.append(dict(data))
                if refuse and ai_label.FIELD in data:
                    return Answer(ok=False, text="is_ai_generated")
            return Answer({"video_id": "9"})
        with mock.patch.dict(os.environ, {"AI_LABEL": switch, "FB_PAGE_ID": "p", "FB_PAGE_TOKEN": "t"}), \
                mock.patch.object(crosspost.requests, "post", side_effect=send), \
                mock.patch.object(crosspost.requests, "get", return_value=Answer({"status": {"publishing_phase": {"status": "complete"}}})):
            self.assertEqual(crosspost.to_facebook(dict(VOICED), self.video), {"id": "9"})
        return [ai_label.FIELD in s for s in sent]

    def test_facebook(self):
        self.assertEqual(self.facebook("true"), [True])
        self.assertEqual(self.facebook("false"), [False])
        self.assertEqual(self.facebook("true", refuse=True), [True, False])


if __name__ == "__main__":
    unittest.main()
