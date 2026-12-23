"""Renders test frames and prints PASS/FAIL numbers. Still LOOK at every image afterwards.

Same tests as the other styles, except that what counts as too dark, too bright or badly placed text comes
from the look in use (adapt.EXPECT): a white doodle page is not a blown photograph."""
import numpy as np
import adapt, render, typography as typ


def run(main, overlay, frames, out):
    ok_all, e = True, adapt.EXPECT
    for f in frames:
        sec, base, top = render.frame(main, overlay, f, out)
        rgb = base[..., :3]; lum = rgb @ np.array([0.2126, 0.7152, 0.0722], np.float32)
        white, black = float((rgb.min(axis=2) > 0.97).mean()), float((lum < 0.03).mean())
        res = {"mean_luma": (float(lum.mean()), e["luma"][0] <= lum.mean() <= e["luma"][1]),
               "blown_pct": (white * 100, white < e["white"]), "crushed_pct": (black * 100, black < e["black"]),
               "seconds": (sec, sec <= render.MAX_SECONDS * (3 if render.PREMIUM else 1))}
        ys, xs = np.nonzero(top[..., 3] > 0.5)
        if len(ys):
            h, w = top.shape[:2]
            t, b = 1 - ys.max() / h, 1 - ys.min() / h     # pixel rows run bottom-up
            l, r = xs.min() / w, xs.max() / w
            res["text_top"] = (float(t), t >= typ.SAFE_TOP - 0.01)
            res["text_bottom"] = (float(b), b <= typ.SAFE_BOTTOM + 0.01)
            if not overlay.panels:                       # a bar across the frame may touch its edges
                res["text_sides"] = (float(min(l, 1 - r)), min(l, 1 - r) >= 0.03)
        live = [(o, half, body) for o, s, en, half, body in overlay.items if s <= f and (en is None or f < en)]
        boxes = []
        for o, half, body in live:
            y, x = o.parent.location.y, o.parent.location.x
            wide = o.parent["w"] * o.parent.scale.x / 2
            boxes.append((y - half, y + half, body, x - wide, x + wide))
        for i, a in enumerate(boxes):
            for c in boxes[i + 1:]:
                if a[0] < c[1] and c[0] < a[1] and a[3] < c[4] and c[3] < a[4]:
                    res["overlap"] = (1.0, False); print("  overlap:", a[2], "|", c[2])
        bad = [k for k, v in res.items() if not v[1]]
        ok_all &= not bad
        print(f"CHECK frame {f}: " + ", ".join(f"{k}={v[0]:.3f}" for k, v in res.items()) +
              ("  PASS" if not bad else f"  FAIL {bad}"), flush=True)
    print("CHECK_RESULT", "PASS" if ok_all else "FAIL")
