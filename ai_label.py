"""Meta's AI label on our Reels (Harish, 2026-12-22), on Instagram and on the Facebook Page.

Meta asks for it on realistic sound made with AI, and names an AI voiceover on a Reel as an example
(help.instagram.com/761121959519495), so every bot Reel that has the voiceover gets it, whatever its
visual style. Reels without the voice, our own uploads and carousels don't.

Switch: "AI label" on the dashboard's Overview (repository variable AI_LABEL). On unless it is "false".
It counts for posts from then on: Meta offers no way to add the label to a post that is already live.
"""
import os

FIELD = "is_ai_generated"  # Graph API: on the Reel's container (Instagram), on the finish call (Facebook)


def switched_on():
    return os.environ.get("AI_LABEL", "").strip().lower() != "false"


def has_ai_voice(post):
    """The soundtrack line of a finished Reel says "+ voice (7 lines)" when it was narrated (reels3d.soundtrack)."""
    return post.get("format") == "reel" and "+ voice (" in str((post.get("render") or {}).get("music") or "")


def wanted(post):
    return switched_on() and has_ai_voice(post)


def refused(text):
    """Did Meta turn the request down because of the label itself? Then the Reel goes out without it."""
    return FIELD in str(text or "")
