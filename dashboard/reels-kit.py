#!/usr/bin/env python3
"""Get a finished Reel ready for the slider on the landing page (public/reels.js).

    python3 dashboard/reels-kit.py my-reel.mp4 --id pool --at 2.3 --kind "Who wins?" --title "The pool pass" \\
        --line "One coin pays by the month, the other buys the year." --link https://www.instagram.com/reel/.../

--at is the moment to use as the cover, in seconds. It writes these into public/reels/ and prints the block for reels.json:

    video/pool.mp4        the Reel, web sized (720 x 1280), played when someone presses Watch
    video/pool-loop.mp4   a few silent seconds that start on the cover's own frame and melt back into it
    pool.avif/.webp       the cover
    pool-pop.webp         with --cut only: the character on its own, so it can step out of the picture

--cut is the cover frame with everything but the character see-through (a PNG from any background remover;
--save-cover cover.png gives you the frame to put through one). Without it the slide works the same, just flat.
To take a Reel out or change the order, edit reels.json; it needs three Reels or more. Needs ffmpeg, Pillow and numpy.
"""
import argparse, base64, colorsys, io, json, pathlib, subprocess
import numpy as np
from PIL import Image, ImageFilter

OUT = pathlib.Path(__file__).resolve().parent / "public" / "reels"
CW, CH, PAD = 1080, 1920, 150                    # the cover, and how far a character may reach past its edge


def ff(*a):
    subprocess.run(["ffmpeg", "-v", "error", "-y", *map(str, a)], check=True, stdin=subprocess.DEVNULL)


def seconds(src):
    return float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", src]))


def videos(src, name, at, length):
    x264 = ["-c:v", "libx264", "-preset", "slow", "-profile:v", "high", "-movflags", "+faststart", "-map_metadata", "-1"]
    ff("-i", src, "-vf", "scale=720:1280:flags=lanczos,format=yuv420p", *x264, "-crf", 25, "-maxrate", "1700k", "-bufsize", "3400k",
       "-g", 60, "-c:a", "aac", "-b:a", "112k", "-ac", 2, OUT / "video" / f"{name}.mp4")
    a, b, fade, off = f"trim={at}:{at + length}", f"trim={max(0, at - .5)}:{at}", .5, length - .5
    ff("-i", src, "-filter_complex",
       f"[0:v]scale=720:1280:flags=lanczos,format=yuv420p,fps=30,split[p][q];[p]{a},setpts=PTS-STARTPTS,settb=1/30[a];"
       f"[q]{b},setpts=PTS-STARTPTS,settb=1/30[b];[a][b]xfade=duration={fade}:offset={off},format=yuv420p[v]",
       "-map", "[v]", "-an", *x264, "-crf", 27, "-maxrate", "1600k", "-bufsize", "3200k", "-g", 120, OUT / "video" / f"{name}-loop.mp4")


def cover(still, name):
    im = still.convert("RGB").resize((CW, CH), Image.LANCZOS)
    im.save(OUT / f"{name}.avif", quality=50, speed=3)
    im.resize((720, 1280), Image.LANCZOS).save(OUT / f"{name}.webp", quality=80, method=6)
    return im


def light(im, top=20, bottom=90):
    """The room's light: the cover melted down to a few hundred bytes, and one clear colour from it for the small words.
    top and bottom (in %) say which stripe of the cover it comes from: the sky, the water, the wall."""
    wide = im.crop((0, CH * top // 100, CW, CH * bottom // 100)).resize((96, 60), Image.LANCZOS)
    a = np.asarray(wide.filter(ImageFilter.GaussianBlur(9))).astype(float)
    grey = a @ [.3, .59, .11]
    a = grey[..., None] + (a - grey[..., None]) * 1.65         # more colour: the dark sheet takes some away
    a = np.clip(a * 100 / max(40, a.mean()), 0, 255)           # and every Reel lights the room about as brightly
    b = io.BytesIO(); Image.fromarray(a.astype("u1")).save(b, "webp", quality=72, method=6)
    px = np.asarray(im.resize((54, 96))).reshape(-1, 3) / 255
    hsv = np.array([colorsys.rgb_to_hsv(*p) for p in px])
    weight = hsv[:, 1] ** 1.5 * hsv[:, 2]
    bins = np.bincount((hsv[:, 0] * 24).astype(int) % 24, weights=weight, minlength=24)
    r, g, bl = colorsys.hls_to_rgb((bins.argmax() + .5) / 24, .72, .62)
    return "data:image/webp;base64," + base64.b64encode(b.getvalue()).decode(), "#%02x%02x%02x" % tuple(round(255 * c) for c in (r, g, bl))


def pop(cut, name, inside=False):
    """The character on its own, on a canvas a bit bigger than the cover, with a soft shadow behind it."""
    cut = cut.convert("RGBA").resize((CW, CH), Image.LANCZOS)
    big = Image.new("RGBA", (CW + 2 * PAD, CH + 2 * PAD)); big.paste(cut, (PAD, PAD))
    alpha = big.getchannel("A")
    dark = alpha.filter(ImageFilter.GaussianBlur(20)).point(lambda v: int(v * .5))
    shade = Image.new("RGBA", big.size, (4, 8, 6, 0)); shade.putalpha(dark)
    sheet = Image.new("RGBA", big.size, (4, 8, 6, 0)); sheet.paste(shade, (0, 20)); sheet.alpha_composite(big)
    if inside:                                              # it runs off the picture's edge: keep it, and its shadow, in there
        sheet = sheet.crop((PAD, PAD, PAD + CW, PAD + CH)); off = 0
    else:
        off = PAD
    x0, y0, x1, y1 = sheet.getchannel("A").point(lambda v: 255 if v > 3 else 0).getbbox()
    sheet.crop((x0, y0, x1, y1)).save(OUT / f"{name}-pop.webp", quality=84, alpha_quality=88, method=6)
    bx0, by0, bx1, by1 = alpha.point(lambda v: 255 if v > 128 else 0).getbbox()
    pct = lambda v, whole: round(100 * v / whole, 2)
    d = dict(x=pct(x0 - off, CW), y=pct(y0 - off, CH), w=pct(x1 - x0, CW), h=pct(y1 - y0, CH),
             ox=pct((bx0 + bx1) / 2 - PAD + off - x0, x1 - x0), oy=pct(by0 + (by1 - by0) * .62 - PAD + off - y0, y1 - y0))
    if inside: d["inside"] = True
    return d


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("reel"); p.add_argument("--id", required=True); p.add_argument("--at", type=float, default=1.5)
    p.add_argument("--loop", type=float, default=3.4, help="seconds of silent preview")
    for k in ("kind", "title", "line", "link"): p.add_argument("--" + k, default="")
    p.add_argument("--light", type=int, nargs=2, default=(20, 90), metavar=("TOP", "BOTTOM"), help="the stripe of the cover that lights the room, in %%")
    p.add_argument("--cut"); p.add_argument("--inside", action="store_true", help="the character runs off the picture's edge")
    p.add_argument("--save-cover")
    a = p.parse_args()
    OUT.mkdir(exist_ok=True)
    still = OUT / f"{a.id}-still.png"
    ff("-ss", a.at, "-i", a.reel, "-frames:v", 1, still)
    im = cover(Image.open(still), a.id); still.unlink()
    if a.save_cover: im.save(a.save_cover)
    videos(a.reel, a.id, a.at, a.loop)
    glow, tint = light(im, *a.light)
    d = dict(id=a.id, kind=a.kind, title=a.title, line=a.line, seconds=round(seconds(a.reel), 1), numbers=dict(views=0, likes=0, when="in three days"),
             link=a.link, loop=True, tint=tint)
    if a.cut: d.update(pop=pop(Image.open(a.cut), a.id, a.inside), grow=.09, lift=6)
    d["light"] = glow
    print(json.dumps(d, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
