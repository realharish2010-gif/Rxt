"""How the camera moves in a watched video, measured from the picture (no AI).

Harish, 2026-12-27: Gemini called one of our Reels "static" although the camera never stops in it. So the bot
follows a few hundred points from frame to frame, works out the one zoom + slide that explains most of them, and
sorts every shot into: push-in, pull-back, sideways, up or down, still, shaky.
A dolly and a zoom look alike from here, as do a pan and a sideways slide. Captions that stay put and people who
move on their own are outvoted by the background; a shot it can't follow is "unclear", never guessed.
Checked against the shot lists of 14 of our own Reels: see intel/README.md.
"""
import subprocess

FPS, W, H = 12, 270, 480
KINDS = ("push-in", "pull-back", "sideways", "up or down", "still", "shaky")
ZOOM, STILL = .4, .5  # what a zoom weighs against a slide; the slowest move that counts (% of the picture a second)
SET = .6  # with this much of the picture standing still, the camera is still and only somebody in it moves
SHAKE = .35  # how far (% of the picture) the camera jumps about its own path from frame to frame when handheld
MIN_SHOT, EDGE = .6, .17  # seconds: shorter shots are left out; the cut itself, and blends, are not part of a move


def _frames(path, seconds):
    import numpy as np
    raw = subprocess.run(["ffmpeg", "-v", "error", "-nostdin", "-t", str(seconds), "-i", str(path), "-vf", f"fps={FPS},scale={W}:{H}",
                          "-pix_fmt", "gray", "-f", "rawvideo", "-"], capture_output=True, check=True, timeout=120).stdout
    return np.frombuffer(raw, np.uint8).reshape(-1, H, W)


def _step(a, b):
    """(zoom, right, down) of the picture between two frames, in % of its size, or None when nothing can be followed."""
    import cv2
    import numpy as np
    p = cv2.goodFeaturesToTrack(a, 300, .01, 7)
    if p is None or len(p) < 20:
        return None
    q, there, _ = cv2.calcOpticalFlowPyrLK(a, b, p, None, winSize=(21, 21), maxLevel=3)
    back, again, _ = cv2.calcOpticalFlowPyrLK(b, a, q, None, winSize=(21, 21), maxLevel=3)
    ok = (there.ravel() == 1) & (again.ravel() == 1) & (np.abs(p - back).reshape(-1, 2).max(1) < .7)
    p, q = p.reshape(-1, 2)[ok], q.reshape(-1, 2)[ok]
    if len(p) < 15:
        return None
    moved = np.linalg.norm(q - p, axis=1) > .25
    # what stays put: a caption or logo sits in a small part of the picture; a set behind somebody who moves is all over it
    cell = (p[:, 0] * 6 // W).astype(int) * 10 + (p[:, 1] * 10 // H).astype(int)
    cells = [moved[cell == c].mean() < .5 for c in np.unique(cell)]
    if np.mean(cells) >= SET:
        return 0., 0., 0.
    if moved.sum() >= 15:
        p, q = p[moved], q[moved]
    middle = np.array([W / 2, H / 2], np.float32)
    m, _ = cv2.estimateAffinePartial2D(p - middle, q - middle, method=cv2.RANSAC, ransacReprojThreshold=.8)
    if m is None:
        return None
    return float(np.log(np.hypot(m[0, 0], m[1, 0]))) * 100, float(m[0, 2]) / W * 100, float(m[1, 2]) / H * 100


def shot_move(frames):
    """One of KINDS for the frames of one shot, or None when it can't tell."""
    import numpy as np
    steps = [s for s in (_step(a, b) for a, b in zip(frames, frames[1:])) if s]
    if len(steps) < 4 or len(steps) < .5 * (len(frames) - 1):
        return None
    s = np.array(steps)
    zoom, right, down = np.median(s, axis=0) * FPS
    size = {"push-in": zoom * ZOOM, "pull-back": -zoom * ZOOM, "sideways": abs(right), "up or down": abs(down)}
    best = max(size, key=size.get)
    # a hand's shake turns round all the time, a planned move changes slowly: the change from step to step tells them apart
    shake = float(np.median(np.abs(np.diff(s[:, 1:], axis=0)).max(axis=1)))
    if shake > SHAKE and size[best] < 6 * shake:
        return "shaky"
    return best if size[best] >= STILL else "still"


def moves(path, cuts, seconds):
    """{"main": kind, "share": {kind: part of the time}} from the cut times, or None when too little could be followed."""
    import cv2
    cv2.setRNGSeed(1)  # the same video always gets the same answer
    frames, edges, time = _frames(path, seconds), [0, *cuts, seconds], {}
    known = 0
    for a, b in zip(edges, edges[1:]):
        if b - a < MIN_SHOT:
            continue
        kind = shot_move(frames[round((a + EDGE) * FPS):round((b - EDGE) * FPS)])
        if kind:
            time[kind] = time.get(kind, 0) + b - a
            known += b - a
    if known < .4 * seconds:
        return None
    share = {k: round(t / known, 2) for k, t in sorted(time.items(), key=lambda x: -x[1])}
    return {"main": next(iter(share)), "share": share}
