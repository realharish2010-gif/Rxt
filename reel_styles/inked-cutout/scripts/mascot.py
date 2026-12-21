"""Mr. Fino, the brand's camel mascot, drawn as an inked cutout (same canvas, outline and state as
cutout.draw, so inked.Cutout uses him like any character): camel head in three-quarter view with
the muzzle toward the facing side, big friendly eyes, a brown mane tuft, a green FINO cap, a green
polo with yellow trim and "Mr. FINO" on the chest, khaki cargo shorts, tan arms and legs.

    inked.Cutout("fino", loc, look=inked.MR_FINO, time="day")

His design is fixed (colours, cap, shirt, shorts, lettering): never restyle or recolour him.
"""
import math, os
from PIL import Image, ImageDraw, ImageFont
from cutout import (S, P, taper, ell, arc, chord, poly, new, outlined, glove, arm_pose, hexc, darker,
                    _gait_legs, INK, INNER, CX, FOOT, CW, CH)

HERE = os.path.dirname(os.path.abspath(__file__))
FONT = os.path.join(HERE, "..", "assets", "Montserrat-ExtraBold.ttf")

TAN = (233, 167, 92, 255)          # fur
TAN_SH = (205, 136, 70, 255)       # fur shadow tone
MUZZLE = (240, 186, 120, 255)
EAR_IN = (214, 140, 110, 255)
MANE = (122, 72, 40, 255)
BROW = (110, 64, 36, 255)
GREEN = (22, 122, 58, 255)
GREEN_SH = (16, 96, 46, 255)
YELLOW = (240, 206, 40, 255)
KHAKI = (226, 207, 160, 255)
KHAKI_SH = (200, 180, 132, 255)
WHITE = (250, 248, 240, 255)
IRIS = (44, 28, 22, 255)

_fonts = {}


def font(px):
    if px not in _fonts:
        _fonts[px] = ImageFont.truetype(FONT, int(px))
    return _fonts[px]


def label(d, c, text, size, fill=WHITE, spacing=0.9):
    """Centred lettering (cap, chest), size in canvas units."""
    f = font(S(size))
    lines = text.split("\n")
    y = S(c[1]) - len(lines) * S(size) * spacing / 2
    for ln in lines:
        w = d.textlength(ln, font=f)
        d.text((S(c[0]) - w / 2, y), ln, font=f, fill=fill)
        y += S(size) * spacing


# ------------------------------------------------------------------ head
def head(layer, look, st, cx, m, side):
    """Silhouette parts of the head (filled; the caller outlines the group). m: muzzle direction."""
    d = ImageDraw.Draw(layer)
    hy = 380
    # mane tuft down the back of the head and neck
    back = cx - m * 150
    pts = [(back + m * 40, hy - 120)]
    for i in range(7):
        y = hy - 80 + i * 60
        pts += [(back - m * (95 + (i % 2) * 35), y), (back - m * 30, y + 30)]
    pts += [(back + m * 80, hy + 330), (back + m * 120, hy - 60)]
    poly(d, pts, fill=MANE)
    # neck
    poly(d, [(cx - 120, hy + 150), (cx + 110, hy + 150), (cx + 125, 700), (cx - 135, 700)], fill=TAN)
    poly(d, [(cx - m * 120, hy + 150), (cx - m * 30, hy + 170), (cx - m * 50, 700), (cx - m * 135, 700)], fill=TAN_SH)
    # ears (leaf shapes, the far one peeking over the crown)
    ex, ey = cx - m * 205, hy - 40
    poly(d, [(ex + m * 40, ey - 40), (ex - m * 150, ey - 95), (ex - m * 190, ey - 20), (ex - m * 120, ey + 40), (ex + m * 30, ey + 40)], fill=TAN)
    poly(d, [(ex - m * 10, ey - 25), (ex - m * 140, ey - 70), (ex - m * 165, ey - 20), (ex - m * 110, ey + 18), (ex, ey + 20)], fill=EAR_IN)
    if not side:
        poly(d, [(cx + m * 60, hy - 160), (cx + m * 150, hy - 230), (cx + m * 175, hy - 175), (cx + m * 120, hy - 110)], fill=TAN)
    # cranium + cheek + muzzle
    ell(d, (cx - m * 15, hy), 215, 205, fill=TAN)
    ell(d, (cx + m * 70, hy + 105), 190, 125, fill=TAN)
    ell(d, (cx + m * 215, hy + 75), 165, 120, fill=MUZZLE)
    ell(d, (cx + m * 120, hy + 150), 150, 75, fill=MUZZLE)
    # cap: dome, band, brim toward the muzzle, button
    hc = GREEN
    chord(d, (cx - m * 10, hy - 95), 228, 190, 180, 360, fill=hc)
    d.rectangle([S(cx - 238 - m * 10), S(hy - 112), S(cx + 218 - m * 10), S(hy - 80)], fill=GREEN_SH)
    bx = cx + m * 175
    poly(d, [(cx + m * 40, hy - 115), (bx + m * 190, hy - 135), (bx + m * 215, hy - 105), (bx + m * 150, hy - 72), (cx + m * 20, hy - 78)], fill=GREEN_SH)
    ell(d, (cx - m * 10, hy - 285), 26, 16, fill=hc)
    return hy


def head_details(d, look, st, cx, m, side, hy):
    """Inner lines, lettering, eyes, nose and mouth, drawn over the outlined head."""
    # cap seams + lettering
    arc(d, (cx - m * 10, hy - 95), 120, 190, 250, 290, INNER, GREEN_SH)
    taper(d, (cx - 238 - m * 10, hy - 112), (cx + 218 - m * 10, hy - 112), INNER, INNER, INK)
    if look.get("lettering", True):
        label(d, (cx + m * 30, hy - 170), "FINO", 92)
    # muzzle seam + nostril
    arc(d, (cx + m * 215, hy + 75), 165, 120, 120 if m > 0 else -60, 240 if m > 0 else 60, INNER, TAN_SH)
    nx, ny = cx + m * 320, hy + 40
    arc(d, (nx, ny), 34, 22, 200 if m > 0 else -20, 340 if m > 0 else 160, 12)
    taper(d, (nx - m * 6, ny + 4), (nx + m * 22, ny + 26), 8, 6, INK)
    # eyes
    eyes = "closed" if st.get("blink") else st.get("eyes", "dot")
    near, far = (cx + m * 20, hy + 12), (cx + m * 165, hy - 5)
    for (x, y), sc in ((near, 1.0), (far, 0.72)) if not side else (((cx + m * 80, hy + 5), 0.95),):
        rx, ry = 58 * sc, 66
        if eyes in ("closed", "squeeze"):
            if eyes == "squeeze":
                taper(d, (x - 40 * sc, y - 18), (x + 34 * sc, y), 13, 13, INK)
                taper(d, (x - 40 * sc, y + 18), (x + 34 * sc, y), 13, 13, INK)
            else:
                arc(d, (x, y + 4), rx * 0.8, 30, 15, 165, 13)
            continue
        if eyes == "surprised":
            rx, ry = rx * 1.12, ry * 1.12
        ell(d, (x, y), rx, ry, fill=WHITE, outline=INK, width=INNER)
        ir = 0.62 if eyes != "surprised" else 0.42
        look_x = m * rx * 0.18
        ell(d, (x + look_x, y + 8), rx * ir, ry * ir, fill=IRIS)
        ell(d, (x + look_x - 12 * sc, y - 8), 13 * sc, 13, fill=WHITE)
        ell(d, (x + look_x + 14 * sc, y + 24), 6 * sc, 6, fill=WHITE)
        if eyes == "smug":                                     # heavy lid
            chord(d, (x, y), rx + 3, ry + 3, 180, 360, fill=TAN)
            taper(d, (x - rx, y), (x + rx, y), 12, 12, INK)
        elif eyes == "sad":
            chord(d, (x, y), rx + 3, ry + 3, 200 if x < cx + m * 90 else 180, 330 if x < cx + m * 90 else 345, fill=TAN)
        # lash flick on the outer corner
        ox = x - m * rx * 0.9 if (x, y) == near or side else x + m * rx * 0.9
        o = -m if (x, y) == near or side else m
        taper(d, (ox, y - ry * 0.45), (ox + o * 26, y - ry * 0.75), 9, 5, INK)
    # brows
    bang = st.get("brows", 0) or 0
    bu = st.get("brow_up", 0) or 0
    for (x, y), sc in ((near, 1.0), (far, 0.72)) if not side else (((cx + m * 80, hy + 5), 0.95),):
        by = y - 82 - bu
        s = -1 if x == near[0] and not side else 1
        taper(d, (x - 52 * sc, by + 8 + s * bang * 0.7), (x + 50 * sc, by - 6 - s * bang * 0.7), 26, 18, BROW)
    # mouth along the muzzle
    mth = st.get("mouth", "closed")
    a, b = (cx + m * 30, hy + 150), (cx + m * 300, hy + 160)
    mid = ((a[0] + b[0]) / 2, hy + 175)
    if mth in ("closed", "smirk"):
        lift = 40 if mth == "closed" else 15
        arc(d, (mid[0], mid[1] - lift - 10), abs(b[0] - a[0]) / 2, 55, 20, 160, 12)
        taper(d, (a[0] - m * 6, a[1] - 8), (a[0] - m * 24, a[1] - 30), 10, 8, INK)
    elif mth == "flat":
        taper(d, (a[0] + m * 30, a[1] + 10), (b[0] - m * 20, b[1] + 5), 12, 12, INK)
    elif mth == "frown":
        arc(d, (mid[0], mid[1] + 40), abs(b[0] - a[0]) / 2.4, 40, 200, 340, 12)
    elif mth == "small":
        ell(d, (mid[0] + m * 30, mid[1]), 28, 30, fill=INK)
        ell(d, (mid[0] + m * 30, mid[1] + 12), 15, 10, fill=(214, 92, 100, 255))
    else:   # wide open grin
        chord(d, (mid[0], mid[1] - 20), abs(b[0] - a[0]) / 2, 70, 0, 180, fill=INK)
        chord(d, (mid[0], mid[1] - 18), abs(b[0] - a[0]) / 2 - 22, 30, 0, 180, fill=WHITE)
        ell(d, (mid[0] + m * 10, mid[1] + 28), 52, 18, fill=(214, 92, 100, 255))


# ------------------------------------------------------------------ body
def polo(d, cx, side):
    if side:
        poly(d, [(cx - 170, 690), (cx + 170, 690), (cx + 200, 1250), (cx - 200, 1250)], fill=GREEN)
        poly(d, [(cx - side * 170, 690), (cx - side * 60, 690), (cx - side * 80, 1250), (cx - side * 200, 1250)], fill=GREEN_SH)
        return
    body = [(cx - 250, 760), (cx - 200, 690), (cx - 100, 668), (cx + 100, 668), (cx + 200, 690), (cx + 250, 760), (cx + 275, 1250), (cx - 275, 1250)]
    poly(d, body, fill=GREEN)
    poly(d, [(cx + 80, 668), (cx + 200, 690), (cx + 250, 760), (cx + 275, 1250), (cx + 140, 1250), (cx + 70, 900)], fill=GREEN_SH)
    for s in (-1, 1):   # short sleeves
        poly(d, [(cx + s * 200, 690), (cx + s * 330, 770), (cx + s * 345, 900), (cx + s * 240, 920), (cx + s * 230, 800)], fill=GREEN)
    # collar
    for s in (-1, 1):
        poly(d, [(cx + s * 8, 690), (cx + s * 100, 660), (cx + s * 120, 700), (cx + s * 40, 790)], fill=GREEN)


def polo_details(d, look, cx, side):
    if side:
        taper(d, (cx + side * 20, 700), (cx + side * 20, 1245), INNER, INNER, INK)
        return
    for s in (-1, 1):   # yellow trim: sleeve bands and collar edges
        taper(d, (cx + s * 245, 885), (cx + s * 342, 870), 26, 26, YELLOW)
        taper(d, (cx + s * 240, 914), (cx + s * 345, 898), INNER, INNER, INK)
        taper(d, (cx + s * 100, 663), (cx + s * 118, 700), 16, 16, YELLOW)
        poly(d, [(cx + s * 8, 690), (cx + s * 100, 660), (cx + s * 120, 700), (cx + s * 40, 790)], outline=INK, width=INNER)
    taper(d, (cx, 760), (cx, 900), INNER, INNER, INK)
    for by in (800, 860):
        ell(d, (cx + 16, by), 12, 12, fill=WHITE, outline=INK, width=5)
    if look.get("lettering", True):
        label(d, (cx + 135, 830), "Mr.\nFINO", 62)


def shorts(d, cx, side):
    if side:
        poly(d, [(cx - 200, 1240), (cx + 200, 1240), (cx + 215, 1480), (cx - 215, 1480)], fill=KHAKI)
        return
    poly(d, [(cx - 275, 1240), (cx + 275, 1240), (cx + 300, 1560), (cx + 25, 1560), (cx, 1420), (cx - 25, 1560), (cx - 300, 1560)], fill=KHAKI)
    poly(d, [(cx + 110, 1240), (cx + 275, 1240), (cx + 300, 1560), (cx + 170, 1560)], fill=KHAKI_SH)


def shorts_details(d, cx, side):
    if side:
        return
    taper(d, (cx - 275, 1290), (cx + 275, 1290), INNER, INNER, INK)       # waistband
    taper(d, (cx, 1290), (cx, 1420), INNER, INNER, INK)
    for s in (-1, 1):   # cargo pockets with flaps and a button
        x = cx + s * 210
        d.rounded_rectangle([S(x - 70), S(1370), S(x + 70), S(1530)], radius=S(10), outline=INK, width=int(S(INNER)))
        d.rounded_rectangle([S(x - 78), S(1350), S(x + 78), S(1405)], radius=S(8), fill=KHAKI_SH, outline=INK, width=int(S(INNER)))
        ell(d, (x, 1380), 9, 9, fill=WHITE, outline=INK, width=4)
        arc(d, (cx + s * 120, 1290), 70, 90, 0 if s > 0 else 90, 90 if s > 0 else 180, INNER)


def foot(d, x, y, facing=0):
    if facing:
        ell(d, (x + facing * 35, y - 30), 90, 34, fill=TAN_SH)
    else:
        chord(d, (x, y - 40), 78, 48, 180, 360, fill=TAN_SH)
        d.rectangle([S(x - 78), S(y - 48), S(x + 78), S(y - 30)], fill=TAN_SH)


# ------------------------------------------------------------------ draw
def draw(look, st):
    img = new()
    view = st.get("view", "front")
    side = st.get("facing", 1) if view == "side" else 0
    m = side or look.get("muzzle", 1)          # three-quarter view: muzzle toward screen right
    gait = st.get("gait", "stand")
    seated = gait == "sit"
    cx = CX

    # legs (tan, outlined) and feet
    legs = new(); dl = ImageDraw.Draw(legs)
    if view == "side" and gait in ("walk", "run"):
        for hip, knee, ft in _gait_legs(st):
            hip = (hip[0], 1400)
            taper(dl, hip, knee, 92, 80, TAN); taper(dl, knee, ft, 80, 70, TAN)
            foot(dl, ft[0], ft[1] + 30, side)
    elif seated:
        for s in (-1, 1):
            taper(dl, (cx + s * 150, 1400), (cx + s * 180, 1520), 95, 85, TAN)
            taper(dl, (cx + s * 180, 1520), (cx + s * 180, 1740), 85, 75, TAN)
            foot(dl, cx + s * 185, 1790)
    else:
        for s in (-1, 1):
            taper(dl, (cx + s * 150, 1500), (cx + s * 160, 1930), 100, 82, TAN)
            foot(dl, cx + s * 165, FOOT)
    outlined(img, legs)

    # the far arm in profile
    arms_pose = st.get("arms", {})
    near_arm = None
    if view == "side":
        ph = st.get("phase", 0.0) * 2 * math.pi
        run = gait == "run"
        far = new(); df = ImageDraw.Draw(far)
        for k in (math.pi, 0.0):
            a = math.sin(ph + k + math.pi) if gait in ("walk", "run") else 0.0
            sh = (cx, 780)
            sw = a * (48 if run else 25)
            e = (cx + side * math.sin(math.radians(sw)) * 220, 780 + math.cos(math.radians(sw)) * 230)
            if run:
                hnd = (e[0] + side * 150 * (0.4 + 0.6 * max(0, a)), e[1] - 120 * (0.5 + 0.5 * max(0, a)))
            else:
                hnd = (cx + side * math.sin(math.radians(sw)) * 460, 780 + math.cos(math.radians(sw)) * 470)
            arm = (sh, e, hnd, 180 - side * sw if not run else side * 60, "fist" if run else "rest")
            if k:
                taper(df, sh, e, 80, 72, TAN_SH); taper(df, e, hnd, 72, 66, TAN_SH)
                glove(df, hnd, arm[3], arm[4], TAN_SH, GLOVE=TAN_SH)
            else:
                near_arm = arm
        outlined(img, far)

    # body group: shorts, polo, head (one outlined silhouette)
    body = new(); d = ImageDraw.Draw(body)
    shorts(d, cx, side)
    polo(d, cx, side)
    hy = head(body, look, st, cx, m, side)
    outlined(img, body)
    d = ImageDraw.Draw(img)
    shorts_details(d, cx, side)
    polo_details(d, look, cx, side)
    head_details(d, look, st, cx, m, side, hy)

    # arms in front (tan, sleeves already drawn) + hands
    arms = new(); da = ImageDraw.Draw(arms)
    if view == "side":
        sh, e, hnd, ang, kind = near_arm
        taper(da, sh, e, 80, 72, TAN); taper(da, e, hnd, 72, 66, TAN)
        glove(da, hnd, ang, kind, TAN, GLOVE=TAN)
    else:
        for name, sx in (("left", -1), ("right", 1)):
            e, h, ang, kind = arms_pose.get(name) or arm_pose("rest", name)
            sh = (cx + sx * 290, 880)
            taper(da, sh, e, 78, 72, TAN)
            taper(da, e, h, 72, 66, TAN)
            glove(da, h, ang, kind, TAN, GLOVE=TAN)
    outlined(img, arms)
    return img.resize((CW, CH), Image.LANCZOS)
