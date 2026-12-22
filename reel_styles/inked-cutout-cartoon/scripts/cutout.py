"""Draws one frame of a flat 2D inked cutout character (PIL only): round off-white head, heavy warm
charcoal outline, stick-line limbs, white four-finger gloves, flat costume with one shade tone.

draw(look, state) -> RGBA image, CW x CH. The feet stand on y = FOOT (canvas units, top = 0), the
character is FOOT - TOP units tall. Inked.Cutout calls this once per frame and caches the PNGs.

look:  hair (quiff bob bun short long bald), hair_col, hat (none cap fedora), hat_col,
       outfit (jacket kurta dress apron saree tshirt), outfit_col, accent_col (tie, cuffs, belt,
       drape), shoe_col, tie (bool), glasses (bool), mustache (bool), bindi (bool), shade ("day" | "night")
state: view ("front" | "side"), facing (1 right / -1 left, side view), eyes, mouth, brows (angle),
       brow_up, arms: {"left": pose, "right": pose} as (elbow, hand, glove angle, glove kind),
       gait ("stand" | "walk" | "run" | "sit"), phase (0..1 of the step cycle), blink (bool)
"""
import math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

SS = 2                 # supersampling
U = 0.8                # canvas units -> pixels (the design is drawn on a 1400 x 2000 grid)
CW, CH = int(1400 * U), int(2000 * U)
CX, FOOT, TOP = 700, 1990, 150
INK = (30, 26, 32, 255)             # #1E1A20 warm charcoal
OUT = 17                            # outer silhouette ~3% of head diameter
INNER = 9                           # inner lines ~50% of outer
GLOVE = (244, 240, 230, 255)        # #F4F0E6
BLUSH = (242, 160, 168, 200)        # #F2A0A8
SKIN_TOP = (247, 245, 238)          # #F7F5EE
SHADE = {"day": (194, 177, 199), "night": (170, 178, 212)}   # #C2B1C7 / #AAB2D4
HR = 280                            # head radius
HCY = 430                           # head centre y


def hexc(h, a=255):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4)) + (a,)


def darker(c, k=0.72):
    return tuple(int(v * k) for v in c[:3]) + (255,)


def S(v):
    return v * U * SS


def P(pts):
    return [(S(x), S(y)) for x, y in pts]


def taper(d, p0, p1, w0, w1, col):
    (x0, y0), (x1, y1) = p0, p1
    dx, dy = x1 - x0, y1 - y0
    L = math.hypot(dx, dy) or 1
    nx, ny = -dy / L, dx / L
    pts = [(x0 + nx * w0 / 2, y0 + ny * w0 / 2), (x1 + nx * w1 / 2, y1 + ny * w1 / 2),
           (x1 - nx * w1 / 2, y1 - ny * w1 / 2), (x0 - nx * w0 / 2, y0 - ny * w0 / 2)]
    d.polygon(P(pts), fill=col)
    for (x, y), w in ((p0, w0), (p1, w1)):
        d.ellipse([S(x - w / 2), S(y - w / 2), S(x + w / 2), S(y + w / 2)], fill=col)


def ell(d, c, rx, ry, **kw):
    x, y = c
    if "width" in kw:
        kw["width"] = max(1, int(S(kw["width"])))
    d.ellipse([S(x - rx), S(y - ry), S(x + rx), S(y + ry)], **kw)


def arc(d, c, rx, ry, a0, a1, w, col=INK):
    x, y = c
    d.arc([S(x - rx), S(y - ry), S(x + rx), S(y + ry)], a0, a1, fill=col, width=max(1, int(S(w))))


def chord(d, c, rx, ry, a0, a1, **kw):
    x, y = c
    if "width" in kw:
        kw["width"] = max(1, int(S(kw["width"])))
    d.chord([S(x - rx), S(y - ry), S(x + rx), S(y + ry)], a0, a1, **kw)


def poly(d, pts, fill=None, outline=None, width=0):
    d.polygon(P(pts), fill=fill, outline=outline, width=max(0, int(S(width))) if outline else 0)


def new():
    return Image.new("RGBA", (int(CW * SS), int(CH * SS)), (0, 0, 0, 0))


def outlined(base, layer, w=OUT):
    """Paste `layer` on `base` with a charcoal silhouette of width w around it (blurred-threshold
    dilation at half size: rounded corners, fast)."""
    a = layer.split()[3]
    h = a.resize((a.width // 2, a.height // 2), Image.BILINEAR)
    sig = S(w) / 2 / 2
    b = np.asarray(h.filter(ImageFilter.GaussianBlur(sig)), np.float32) / 255
    m = np.clip((b - 0.012) / 0.03, 0, 1)
    dil = Image.fromarray((m * 255).astype(np.uint8)).resize(a.size, Image.BILINEAR)
    ol = Image.new("RGBA", layer.size, INK)
    ol.putalpha(dil)
    base.alpha_composite(ol)
    base.alpha_composite(layer)


def head_fill(img, cx, cy, r, shade, facing=0):
    """Perfect circle, off-white with an airbrushed gradient to `shade` away from the key."""
    n = int(S(2 * r))
    yy, xx = np.mgrid[0:n, 0:n].astype(np.float32)
    u = (xx / n - 0.5) * 2
    v = (yy / n - 0.5) * 2
    inside = (u * u + v * v) <= 1.0
    t = np.clip((u * 0.85 + v * 0.35 + 0.05) * 0.9, 0, 1) ** 1.6
    a = np.array(SKIN_TOP, np.float32)
    b = np.array(shade, np.float32)
    rgb = a[None, None] * (1 - t[..., None]) + b[None, None] * t[..., None]
    tile = Image.fromarray(np.dstack([rgb.astype(np.uint8), (inside * 255).astype(np.uint8)]), "RGBA")
    img.alpha_composite(tile, (int(S(cx - r)), int(S(cy - r))))


# ------------------------------------------------------------------ gloves
def glove(d, c, ang, kind, cuff, GLOVE=GLOVE):
    """White four-finger glove (or a hand of colour GLOVE). ang: where the fingers point (deg, 0 = up).
    kind: rest finger palm fist."""
    x, y = c
    r = 62
    ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))

    def rot(px, py):
        return (x + px * ca + py * sa, y - py * ca + px * sa)
    taper(d, rot(0, -r * 0.6), rot(0, -r * 0.95), 72, 78, cuff)
    ell(d, (x, y), r, r, fill=GLOVE)
    if kind == "finger":
        taper(d, rot(-8, 20), rot(-8, 150), 40, 38, GLOVE)
        for fx in (16, 38):
            ell(d, rot(fx, 52), 24, 24, fill=GLOVE)
        ell(d, rot(-58, 10), 24, 24, fill=GLOVE)
    elif kind == "palm":
        for fx, L in ((-42, 105), (-14, 125), (14, 125), (42, 105)):
            taper(d, rot(fx * 0.7, 20), rot(fx, L), 34, 32, GLOVE)
        taper(d, rot(-40, -5), rot(-92, 40), 34, 30, GLOVE)
    elif kind == "fist":
        for fx in (-30, -10, 10, 30):
            ell(d, rot(fx, 40), 20, 20, fill=GLOVE)
    else:
        for fx in (-36, -12, 12, 36):
            ell(d, rot(fx, 58), 22, 22, fill=GLOVE)
        ell(d, rot(-62, 0), 24, 24, fill=GLOVE)


def glove_lines(d, c, ang):
    x, y = c
    ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))

    def rot(px, py):
        return (x + px * ca + py * sa, y - py * ca + px * sa)
    for fx in (-18, 0, 18):
        taper(d, rot(fx, -8), rot(fx * 1.1, 28), 6, 5, INK)


# ------------------------------------------------------------------ arm poses (front view)
# (elbow, hand, glove angle, glove kind) for the screen-left arm; the right arm mirrors it.
POSES = {
    "rest":   ((-330, 1010), (-320, 1300), 192, "rest"),
    "finger": ((-420, 1000), (-430, 650), -8, "finger"),
    "palm":   ((-430, 980), (-455, 700), -18, "palm"),
    "wave":   ((-400, 980), (-370, 560), -10, "palm"),
    "point":  ((-390, 820), (-520, 760), -90, "finger"),
    "chin":   ((-300, 1000), (-90, 640), 10, "fist"),
    "mouth":  ((-300, 960), (-30, 600), 5, "palm"),
    "shrug":  ((-380, 920), (-470, 820), -65, "palm"),
    "cheer":  ((-400, 700), (-420, 400), 0, "fist"),
    "salute": ((-330, 760), (-190, 330), 75, "palm"),
    "hips":   ((-420, 1010), (-250, 1180), 100, "fist"),
    "hold":   ((-330, 1060), (-150, 1010), 60, "rest"),
    "cross":  ((-300, 1060), (80, 960), 85, "fist"),     # arms folded across the chest (the mascot's pose)
}


def arm_pose(name, side):
    e, h, ang, kind = POSES[name]
    s = 1 if side == "right" else -1          # screen right mirrors the screen-left design
    m = lambda p: (CX + (p[0] if s < 0 else -p[0]), p[1])
    return (m(e), m(h), ang if s < 0 else -ang, kind)


def blend_pose(a, b, t):
    t = t * t * (3 - 2 * t)
    lerp = lambda p, q: (p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t)
    da = ((b[2] - a[2] + 180) % 360) - 180
    return (lerp(a[0], b[0]), lerp(a[1], b[1]), a[2] + da * t, b[3] if t > 0.5 else a[3])


# ------------------------------------------------------------------ parts
def hair_back(d, look, cx, cy):
    hc = hexc(look.get("hair_col", "#46302A"))
    h = look.get("hair", "quiff")
    if h == "bald":
        return
    if h == "long":
        poly(d, [(cx - HR - 30, cy - 40), (cx + HR + 30, cy - 40), (cx + HR + 50, cy + 560), (cx - HR - 50, cy + 560)], fill=hc)
    if h == "bob":
        ell(d, (cx, cy + 10), HR + 45, HR + 30, fill=hc)
    else:
        ell(d, (cx, cy - 60), HR + 14, HR - 40, fill=hc)


def hair_front(d, look, cx, cy, side=0):
    hc = hexc(look.get("hair_col", "#46302A"))
    ln = darker(hc, 0.45)
    h = look.get("hair", "quiff")
    off = -side * 40
    if h == "bald":
        for s in (-1, 1):
            ell(d, (cx + s * (HR - 20), cy - 10), 30, 60, fill=hc)
        return []
    chord(d, (cx + off, cy - 125), HR + 12, 205, 180, 360, fill=hc)
    lines = []
    if h in ("quiff", "short", "long"):
        bangs = (-235, -150, -60, 30, 120, 205) if h != "short" else (-200, -90, 20, 130)
        ry = 40 if h != "short" else 28
        for bx in bangs:
            ell(d, (cx + bx + off, cy - 135), 62, ry, fill=hc)
            lines.append(("arc", (cx + bx + off, cy - 135), 62, ry, 15, 165))
        if h == "quiff":
            ell(d, (cx - 45 + off, cy - HR - 20), 165, 90, fill=hc)
            ell(d, (cx + 95 + off, cy - HR), 135, 80, fill=hc)
            lines.append(("curl", (cx + 150 + off, cy - HR - 15)))
    elif h == "bob":
        d.rectangle([S(cx - HR - 10 + off), S(cy - 200), S(cx + HR + 10 + off), S(cy - 110)], fill=hc)
        lines.append(("line", (cx - HR + 20 + off, cy - 110), (cx + HR - 20 + off, cy - 110)))
    elif h == "bun":
        ell(d, (cx + off, cy - HR - 70), 95, 85, fill=hc)
        lines.append(("arc", (cx + off, cy - HR - 70), 60, 50, 200, 340))
    for (a0, a1, rx, ry, ox) in ((200, 300, 170, 120, -40), (210, 310, 140, 90, 60), (215, 300, 120, 80, -110)):
        lines.append(("arc", (cx + ox + off, cy - HR + 20), rx, ry, a0, a1))
    return lines


def hair_lines(d, lines, col):
    for ln in lines:
        if ln[0] == "arc":
            _, c, rx, ry, a0, a1 = ln
            arc(d, c, rx, ry, a0, a1, INNER, col)
        elif ln[0] == "curl":
            arc(d, ln[1], 26, 26, 0, 300, INNER, col)
        elif ln[0] == "line":
            taper(d, ln[1], ln[2], INNER, INNER, INK)


def hat(d, look, cx, cy, side=0):
    k = look.get("hat", "none")
    if k == "none":
        return
    hc = hexc(look.get("hat_col", "#7A2630"))
    off = -side * 30
    if k == "cap":
        chord(d, (cx + off, cy - 150), HR + 25, 210, 180, 360, fill=hc)
        br = (1 if side >= 0 else -1)
        ell(d, (cx + br * 120 + off, cy - 150), 230, 38, fill=darker(hc, 0.85))
    elif k == "fedora":
        ell(d, (cx + off, cy - 175), HR * 1.28, 52, fill=darker(hc, 0.85))
        poly(d, [(cx - 190 + off, cy - 180), (cx + 190 + off, cy - 180), (cx + 160 + off, cy - 380), (cx - 160 + off, cy - 380)], fill=hc)
        d.rectangle([S(cx - 192 + off), S(cy - 235), S(cx + 192 + off), S(cy - 190)], fill=hexc(look.get("accent_col", "#2B2228")))


def outfit_front(d, look, cx, seated=False):
    """Fills of the costume (inside the outlined body group)."""
    oc = hexc(look.get("outfit_col", "#2C3C70"))
    sh = darker(oc)
    ac = hexc(look.get("accent_col", "#C42E34"))
    k = look.get("outfit", "jacket")
    bot = 1385 if not seated else 1330
    if k == "kurta":
        bot = 1470 if not seated else 1360
        body = [(cx - 245, 760), (cx - 195, 690), (cx - 95, 668), (cx + 95, 668), (cx + 195, 690), (cx + 245, 760), (cx + 280, bot), (cx - 280, bot)]
    elif k in ("dress", "saree"):
        bot = 1640 if k == "dress" else 1880
        bot = min(bot, 1400) if seated else bot
        body = [(cx - 215, 760), (cx - 175, 690), (cx - 90, 668), (cx + 90, 668), (cx + 175, 690), (cx + 215, 760),
                (cx + 190, 1060), (cx + 330, bot), (cx - 330, bot), (cx - 190, 1060)]
    else:
        body = [(cx - 255, 760), (cx - 205, 690), (cx - 105, 668), (cx + 105, 668), (cx + 205, 690), (cx + 255, 760),
                (cx + 330, bot), (cx - 330, bot)]
    poly(d, body, fill=oc)
    poly(d, [(cx + 75, 668), (cx + 205, 690), (cx + 255, 760), (cx + (330 if k != "kurta" else 280), bot), (cx + 135, bot), (cx + 65, 900)], fill=sh)
    if k == "jacket":
        poly(d, [(cx - 85, 668), (cx + 85, 668), (cx, 960)], fill=(247, 243, 234, 255))
    elif k == "tshirt":
        poly(d, [(cx - 80, 668), (cx + 80, 668), (cx, 740)], fill=(247, 243, 234, 255))
        for s in (-1, 1):
            poly(d, [(cx + s * 205, 690), (cx + s * 300, 760), (cx + s * 260, 880), (cx + s * 230, 800)], fill=oc)
    elif k == "apron":
        poly(d, [(cx - 150, 820), (cx + 150, 820), (cx + 200, bot - 5), (cx - 200, bot - 5)], fill=(243, 231, 208, 255))
    elif k == "saree":
        poly(d, [(cx - 200, 690), (cx - 110, 668), (cx + 240, 1150), (cx + 300, 1400), (cx + 150, 1420), (cx + 60, 1100)], fill=ac)
    return k, bot, oc, ac


def outfit_details(d, look, cx, k, bot, oc, ac):
    lin = lambda a, b, w=INNER, c=INK: taper(d, a, b, w, w, c)
    gold = (231, 187, 131, 255)
    if k == "jacket":
        if look.get("tie", True):
            poly(d, [(cx - 27, 690), (cx + 27, 690), (cx + 17, 730), (cx - 17, 730)], fill=ac, outline=INK, width=INNER)
            poly(d, [(cx - 15, 728), (cx + 15, 728), (cx + 43, 900), (cx, 950), (cx - 43, 900)], fill=ac, outline=INK, width=INNER)
            poly(d, [(cx, 728), (cx + 15, 728), (cx + 43, 900), (cx, 950)], fill=darker(ac, 0.78))
        for s in (-1, 1):
            lin((cx + s * 92, 672), (cx + s * 10, 960))
            lin((cx + s * 92, 672), (cx + s * 150, 800))
            lin((cx + s * 150, 800), (cx + s * 40, 900))
        lin((cx, 960), (cx, bot - 5))
        for by in (1060, 1190):
            if by < bot - 40:
                ell(d, (cx + 30, by), 17, 17, fill=gold, outline=INK, width=6)
                ell(d, (cx + 25, by - 5), 5, 5, fill=(255, 255, 255, 255))
        if bot > 1200:
            d.rounded_rectangle([S(cx - 245), S(1140), S(cx - 105), S(1185)], radius=S(8), fill=oc, outline=INK, width=int(S(INNER)))
            for i in range(6):
                x = cx - 230 + i * 21
                lin((x, 1162), (x + 10, 1162), 4, (210, 210, 220, 255))
    elif k == "kurta":
        d.rounded_rectangle([S(cx - 80), S(668), S(cx + 80), S(705)], radius=S(10), fill=darker(oc, 0.85), outline=INK, width=int(S(INNER)))
        lin((cx, 705), (cx, 960))
        for by in (760, 830, 900):
            ell(d, (cx + 18, by), 13, 13, fill=gold, outline=INK, width=5)
            ell(d, (cx + 14, by - 4), 4, 4, fill=(255, 255, 255, 255))
        for i in range(9):                       # embroidered neckline
            a = math.radians(200 + i * 17.5)
            x, y = cx + 130 * math.cos(a) * 0.0 + (i - 4) * 28, 720 + abs(i - 4) * 8
            lin((x - 6, y), (x + 6, y), 5, ac)
        for i in range(12):                      # stitched hem
            x = cx - 260 + i * 46
            lin((x, bot - 40), (x + 22, bot - 40), 5, ac)
    elif k == "dress":
        d.rectangle([S(cx - 195), S(1040), S(cx + 195), S(1080)], fill=ac)
        lin((cx - 195, 1040), (cx + 195, 1040)); lin((cx - 195, 1080), (cx + 195, 1080))
        ell(d, (cx, 1060), 22, 26, fill=gold, outline=INK, width=6)
        for by in (760, 840, 920):
            ell(d, (cx, by), 12, 12, fill=(247, 243, 234, 255), outline=INK, width=5)
        for i in range(14):
            x = cx - 300 + i * 44
            lin((x, bot - 45), (x + 20, bot - 45), 5, (247, 243, 234, 255))
    elif k == "apron":
        for s in (-1, 1):
            lin((cx + s * 150, 820), (cx + s * 90, 672), 14, (243, 231, 208, 255))
        poly(d, [(cx - 150, 820), (cx + 150, 820), (cx + 200, bot - 5), (cx - 200, bot - 5)], outline=INK, width=INNER)
        d.rounded_rectangle([S(cx - 90), S(1060), S(cx + 90), S(1170)], radius=S(10), outline=INK, width=int(S(INNER)))
        for i in range(7):
            x = cx - 80 + i * 24
            lin((x, 1075), (x + 12, 1075), 4, ac)
    elif k == "saree":
        lin((cx - 200, 690), (cx + 240, 1150)); lin((cx - 110, 668), (cx + 300, 1400), INNER)
        for i in range(5):
            x = cx - 120 + i * 50
            lin((x, 1250), (x - 10, bot - 10), 6)
        for i in range(10):
            x = cx - 280 + i * 60
            lin((x, bot - 40), (x + 28, bot - 40), 6, (231, 187, 131, 255))
    elif k == "tshirt":
        ell(d, (cx + 120, 900), 50, 50, fill=ac, outline=INK, width=INNER)
        lin((cx - 80, 668), (cx, 740)); lin((cx + 80, 668), (cx, 740))


def face(d, look, st, cx, cy, side=0):
    """side: 0 front, +1/-1 profile facing right/left (one eye, mouth on the facing side)."""
    eyes = "closed" if st.get("blink") else st.get("eyes", "dot")
    ex = 98
    xs = (cx - ex, cx + ex) if not side else (cx + side * 120,)
    ey = cy + 15
    for x in xs:
        if eyes == "smug":
            chord(d, (x, ey + 4), 27, 38, 0, 180, fill=INK)
            taper(d, (x - 48, ey - 10), (x + 48, ey - 10), 16, 16, INK)
        elif eyes == "surprised":
            ell(d, (x, ey), 50, 50, fill=(255, 255, 255, 255), outline=INK, width=INNER)
            ell(d, (x + (side or (1 if x > cx else -1)) * 4, ey + 4), 15, 15, fill=INK)
        elif eyes == "squeeze":
            s = 1 if x < cx or side < 0 else -1
            taper(d, (x - s * 34, ey - 22), (x + s * 30, ey), 12, 12, INK)
            taper(d, (x - s * 34, ey + 22), (x + s * 30, ey), 12, 12, INK)
        elif eyes == "closed":
            arc(d, (x, ey - 6), 36, 26, 20, 160, 12)
        elif eyes == "sad":
            ell(d, (x, ey + 6), 22, 30, fill=INK)
            taper(d, (x - 40, ey - 30 + (10 if x < cx else -10)), (x + 40, ey - 30 - (10 if x < cx else -10)), 10, 10, INK)
        else:  # dot: plain black ovals
            ell(d, (x, ey + 4), 22, 32, fill=INK)
            ell(d, (x - 6, ey - 8), 7, 7, fill=(255, 255, 255, 255))
    bang = st.get("brows", 0)
    by = cy - 85 - st.get("brow_up", 0)
    bc = darker(hexc(look.get("hair_col", "#46302A")), 0.9)
    for x in xs:
        s = -1 if (x < cx and not side) else 1
        taper(d, (x - 40, by + s * bang), (x + 40, by - s * bang), 20, 20, bc)
    blush = [(cx - 175, cy + 85), (cx + 175, cy + 85)] if not side else [(cx + side * 150, cy + 85)]
    for bx, byy in blush:
        ell(d, (bx, byy), 46, 26, fill=BLUSH)
        for k in range(3):
            x = bx - 25 + k * 22
            taper(d, (x + 8, byy - 19), (x - 8, byy + 15), 6, 5, INK)
    if look.get("glasses"):
        for x in xs:
            ell(d, (x, ey), 62, 56, outline=INK, width=INNER)
        if not side:
            arc(d, (cx, ey - 10), 40, 20, 200, 340, INNER)
    if look.get("bindi") and not side:
        ell(d, (cx, cy - 45), 11, 11, fill=hexc(look.get("accent_col", "#C42E34")))
    mx, my = (cx + 6, cy + 150) if not side else (cx + side * 175, cy + 140)
    m = st.get("mouth", "closed")
    sc = 1.0 if not side else 0.6
    if look.get("mustache"):
        hc = darker(hexc(look.get("hair_col", "#46302A")), 0.9)
        poly(d, [(mx - 85 * sc, my - 30), (mx, my - 48), (mx + 85 * sc, my - 30), (mx + 60 * sc, my - 12), (mx, my - 26), (mx - 60 * sc, my - 12)], fill=hc)
    if m == "closed":
        arc(d, (mx, my - 30), 62 * sc, 36, 25, 155, 12)
    elif m == "flat":
        taper(d, (mx - 40 * sc, my), (mx + 40 * sc, my), 12, 12, INK)
    elif m == "frown":
        arc(d, (mx, my + 20), 50 * sc, 30, 205, 335, 12)
    elif m == "small":
        ell(d, (mx, my), 26 * sc, 32, fill=INK)
        ell(d, (mx, my + 14), 14 * sc, 10, fill=(214, 92, 100, 255))
    elif m == "smirk":
        arc(d, (mx + 18 * sc, my - 34), 58 * sc, 34, 20, 140, 12)
    else:  # wide, teeth as a white grid
        rx, rxi = 78 * sc, 62 * sc
        chord(d, (mx, my + 10), rx, 60, 0, 180, fill=INK)
        chord(d, (mx, my + 9), rxi, 45, 0, 180, fill=(255, 255, 255, 255))
        d.rectangle([S(mx - rxi), S(my + 30), S(mx + rxi), S(my + 60)], fill=(214, 92, 100, 255))
        for tx in (-30, 0, 30):
            taper(d, (mx + tx * sc, my + 9), (mx + tx * sc, my + 30), 5, 5, INK)
        taper(d, (mx - rxi, my + 9), (mx + rxi, my + 9), 6, 6, INK)
        chord(d, (mx, my + 10), rx, 60, 0, 180, outline=INK, width=14)
        taper(d, (mx - rx, my + 10), (mx + rx, my + 10), 14, 14, INK)


def _shoe(d, x, y, look, facing=0):
    col = hexc(look.get("shoe_col", "#5C3224"))
    if facing:
        ell(d, (x + facing * 45, y - 28), 95, 34, fill=col)
    else:
        chord(d, (x, y - 50), 80, 55, 180, 360, fill=col)
        d.rectangle([S(x - 80), S(y - 58), S(x + 80), S(y - 40)], fill=col)


def _gait_legs(st):
    """(hip, knee, foot) per leg, side view, for walk/run at phase."""
    ph = st.get("phase", 0.0) * 2 * math.pi
    run = st.get("gait") == "run"
    f = st.get("facing", 1)
    out = []
    for k in (0, math.pi):
        a = math.sin(ph + k)
        hip = (CX, 1360)
        if run:
            sw = a * 38
            lift = max(0.0, math.cos(ph + k)) * 70
            knee = (CX + f * (math.sin(math.radians(sw)) * 270 + 40 * max(0, a)), 1360 + 260 - lift * 0.6)
            foot = (knee[0] - f * (90 + lift * 1.2) * (1 if a > -0.3 else 0.3), min(FOOT - 20, knee[1] + 280 - lift))
        else:   # walk: stiff straight stick legs
            sw = a * 22
            foot = (CX + f * math.sin(math.radians(sw)) * 560, FOOT - 20 - max(0.0, math.cos(ph + k)) * 30)
            knee = ((hip[0] + foot[0]) / 2, (hip[1] + foot[1]) / 2)
        out.append((hip, knee, foot))
    return out


def draw(look, st):
    if look.get("species") == "camel":
        import mascot
        return mascot.draw(look, st)
    img = new()
    view = st.get("view", "front")
    side = st.get("facing", 1) if view == "side" else 0
    gait = st.get("gait", "stand")
    seated = gait == "sit"
    cx, cy = CX, HCY
    shade = SHADE.get(look.get("shade", "day"), SHADE["day"])

    # ---- legs and shoes
    legs = new(); dl = ImageDraw.Draw(legs)
    shoes = new(); ds = ImageDraw.Draw(shoes)
    if view == "side" and gait in ("walk", "run"):
        for hip, knee, foot in _gait_legs(st):
            taper(dl, hip, knee, 34, 31, INK); taper(dl, knee, foot, 31, 28, INK)
            ell(ds, (foot[0] + side * 40, foot[1] + 5), 88, 32, fill=hexc(look.get("shoe_col", "#5C3224")))
    elif seated:
        for s in (-1, 1):
            taper(dl, (cx + s * 105, 1330), (cx + s * 160, 1500), 34, 31, INK)
            taper(dl, (cx + s * 160, 1500), (cx + s * 160, 1720), 31, 28, INK)
            _shoe(ds, cx + s * 170, 1770, look)
    elif look.get("outfit") != "saree":
        for s in (-1, 1):
            taper(dl, (cx + s * 105, 1330), (cx + s * 125, 1905), 34, 28, INK)
            _shoe(ds, cx + s * 140, 1990, look)
    else:
        for s in (-1, 1):
            _shoe(ds, cx + s * 110, 1990, look)
    img.alpha_composite(legs)
    outlined(img, shoes)

    # ---- arms behind the body in profile (the far arm)
    arms_pose = st.get("arms", {})
    if view == "side":
        ph = st.get("phase", 0.0) * 2 * math.pi
        run = gait == "run"
        far = new(); df = ImageDraw.Draw(far)
        fg = new(); dg = ImageDraw.Draw(fg)
        near_arm = []
        for k, layer in ((math.pi, (df, dg)), (0.0, None)):
            a = math.sin(ph + k + math.pi) if gait in ("walk", "run") else 0.0
            sh = (cx, 760)
            sw = a * (48 if run else 25)
            e = (cx + side * math.sin(math.radians(sw)) * 220, 760 + math.cos(math.radians(sw)) * 230)
            if run:
                hnd = (e[0] + side * 150 * (0.4 + 0.6 * max(0, a)), e[1] - 120 * (0.5 + 0.5 * max(0, a)))
            else:
                hnd = (cx + side * math.sin(math.radians(sw)) * 470, 760 + math.cos(math.radians(sw)) * 480)
            if layer:
                taper(df, sh, e, 34, 31, INK); taper(df, e, hnd, 31, 28, INK)
                glove(dg, hnd, 180 - side * sw if not run else side * 60, "fist" if run else "rest", hexc(look.get("accent_col", "#C42E34")))
            else:
                near_arm = (sh, e, hnd, 180 - side * sw if not run else side * 60, "fist" if run else "rest")
        img.alpha_composite(far); outlined(img, fg)

    # ---- body: costume, hair back, head, hair front, hat (one outlined group)
    body = new(); d = ImageDraw.Draw(body)
    if view == "side":
        oc = hexc(look.get("outfit_col", "#2C3C70"))
        bot = 1385 if look.get("outfit") not in ("dress", "saree", "kurta") else (1470 if look.get("outfit") == "kurta" else 1600)
        poly(d, [(cx - 150, 700), (cx + 150, 700), (cx + 190, bot), (cx - 190, bot)], fill=oc)
        poly(d, [(cx - side * 150, 700), (cx - side * 40, 700), (cx - side * 70, bot), (cx - side * 190, bot)], fill=darker(oc))
    else:
        k, bot, oc, ac = outfit_front(d, look, cx, seated)
    hair_back(d, look, cx, cy)
    head_fill(body, cx, cy, HR, shade)
    d = ImageDraw.Draw(body)
    lines = hair_front(d, look, cx, cy, side)
    hat(d, look, cx, cy, side)
    outlined(img, body)
    d = ImageDraw.Draw(img)
    hair_lines(d, lines, darker(hexc(look.get("hair_col", "#46302A")), 0.45))
    if view != "side":
        outfit_details(d, look, cx, k, bot, oc, ac)
    else:
        taper(d, (cx + side * 20, 700), (cx + side * 20, bot - 5), INNER, INNER, INK)
    face(d, look, st, cx, cy, side)

    # ---- arms in front + gloves
    arms = new(); da = ImageDraw.Draw(arms)
    gl = new(); dg = ImageDraw.Draw(gl)
    hands = []
    cuff = hexc(look.get("accent_col", "#C42E34"))
    if view == "side":
        sh, e, hnd, ang, kind = near_arm
        taper(da, sh, e, 34, 31, INK); taper(da, e, hnd, 31, 28, INK)
        glove(dg, hnd, ang, kind, cuff); hands.append((hnd, ang))
    else:
        for name, sx in (("left", -1), ("right", 1)):
            e, h, ang, kind = arms_pose.get(name) or arm_pose("rest", name)
            sh = (cx + sx * 230, 730)
            taper(da, sh, e, 34, 31, INK)
            taper(da, e, h, 31, 28, INK)
            glove(dg, h, ang, kind, cuff); hands.append((h, ang))
    img.alpha_composite(arms)
    outlined(img, gl)
    d = ImageDraw.Draw(img)
    for h, ang in hands:
        glove_lines(d, h, ang)
    return img.resize((CW, CH), Image.LANCZOS)
