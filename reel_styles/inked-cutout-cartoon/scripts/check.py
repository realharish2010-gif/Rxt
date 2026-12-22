"""Renders test frames and prints PASS/FAIL numbers. Still LOOK at every image afterwards."""
import numpy as np
import render, typography as typ

def run(main, overlay, frames, out):
    ok_all = True
    for f in frames:
        sec, base, top = render.frame(main, overlay, f, out)
        rgb = base[..., :3]; lum = rgb @ np.array([0.2126, 0.7152, 0.0722], np.float32)
        res = {"mean_luma": (float(lum.mean()), 0.10 <= lum.mean() <= 0.6),
               "blown_pct": (float((rgb.min(axis=2) > 0.97).mean() * 100), (rgb.min(axis=2) > 0.97).mean() < 0.02),
               "crushed_pct": (float((lum < 0.03).mean() * 100), (lum < 0.03).mean() < 0.25),
               "seconds": (sec, sec <= getattr(render, "MAX_SECONDS", 35) * (3 if getattr(render, "PREMIUM", False) else 1))}
        ys, xs = np.nonzero(top[..., 3] > 0.5)
        if len(ys):
            h, w = top.shape[:2]
            t, b = 1 - ys.max() / h, 1 - ys.min() / h     # pixel rows run bottom-up
            l, r = xs.min() / w, xs.max() / w
            res["text_top"] = (float(t), t >= typ.SAFE_TOP - 0.01)
            res["text_bottom"] = (float(b), b <= typ.SAFE_BOTTOM + 0.01)
            res["text_sides"] = (float(min(l, 1 - r)), min(l, 1 - r) >= 0.05)
        # overlapping text roles on this frame
        live = [(o, role, body) for o, s, e, role, body in overlay.items if s <= f and (e is None or f < e)]
        boxes = []
        for o, role, body in live:
            y = o.parent.location.y; half = typ.ROLES[role][0] * 16 * 0.4   # ink height, not the em box, so stacked lines may sit tight
            x = o.parent.location.x; wide = o.parent.get("w", o.dimensions.x) * o.parent.scale.x / 2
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
