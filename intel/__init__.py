"""RXT intelligence layer: analytics (this stage), learning and Instagram trend research (later stages).

    python -m intel backfill   one-time: fill the store from the publish log, Reel folders, git history
                               and the older insights/view files
    python -m intel run        sync content, collect Instagram numbers, tag new posts, analyse
    python -m intel analyse    analysis only (no Instagram or AI calls)

Data: analytics/intel/ (see store.py). Kept apart from posting: nothing here can stop a post.
"""
