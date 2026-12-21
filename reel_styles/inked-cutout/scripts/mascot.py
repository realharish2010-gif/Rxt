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
HY = 330          # cranium centre y
CR = 235          # cranium radius


def head(layer, look, st, cx, m, side):
    """Silhouette parts of the head (filled; the caller outlines the group). m: muzzle direction.
    Shapes follow the mascot art: round cranium under the cap, a long snout with a soft bulbous
    upper lip, a round chin, big leaf ears sticking out the back, a brown mane down the neck."""
    d = ImageDraw.Draw(layer)
    hy = HY
    # mane: shaggy brown tuft from under the cap down the back of the neck
    back = cx - m * 175
    pts = [(back + m * 60, hy - 60)]
    for i in range(7):
        y = hy + 40 + i * 48
        pts += [(back - m * (70 + (i % 2) * 40), y), (back - m * 10, y + 26)]
    pts += [(back + m * 80, 690), (back + m * 140, hy + 60)]
    poly(d, pts, fill=MANE)
    # neck: long, from under the jaw into the collar
    poly(d, [(cx - m * 150, hy + 120), (cx + m * 95, hy + 200), (cx + m * 115, 705), (cx - m * 140, 705)], fill=TAN)
    poly(d, [(cx - m * 150, hy + 120), (cx - m * 70, hy + 160), (cx - m * 70, 705), (cx - m * 140, 705)], fill=TAN_SH)
    # big ear out the back
    ex, ey = cx - m * 210, hy - 5
    poly(d, [(ex + m * 50, ey - 55), (ex - m * 120, ey - 110), (ex - m * 215, ey - 60), (ex - m * 200, ey + 10),
             (ex - m * 110, ey + 55), (ex + m * 40, ey + 55)], fill=TAN)
    poly(d, [(ex - m * 5, ey - 35), (ex - m * 120, ey - 80), (ex - m * 185, ey - 45), (ex - m * 170, ey + 5),
             (ex - m * 100, ey + 30), (ex, ey + 30)], fill=EAR_IN)
    if not side:   # the far ear, just peeking over the crown behind the cap
        poly(d, [(cx + m * 40, hy - 170), (cx + m * 120, hy - 250), (cx + m * 165, hy - 205), (cx + m * 115, hy - 130)], fill=TAN)
    # cranium, cheek, long snout, bulbous upper lip, round chin
    ell(d, (cx - m * 20, hy), CR, CR - 10, fill=TAN_SH)            # shade on the back of the head
    ell(d, (cx + m * 5, hy + 5), CR - 22, CR - 28, fill=TAN)
    ell(d, (cx + m * 60, hy + 130), 200, 135, fill=TAN)
    ell(d, (cx + m * 225, hy + 85), 190, 140, fill=TAN)
    ell(d, (cx + m * 225, hy + 215), 165, 70, fill=TAN_SH)         # lower jaw / chin, in shade
    ell(d, (cx + m * 225, hy + 200), 150, 55, fill=TAN)
    ell(d, (cx + m * 300, hy + 95), 120, 125, fill=MUZZLE)         # the round light snout
    # cap: dome, band, long brim toward the snout, button
    hc = GREEN
    chord(d, (cx - m * 15, hy - 85), CR + 15, 205, 180, 360, fill=hc)
    d.rectangle([S(cx - CR - 25 - m * 15), S(hy - 102), S(cx + CR - m * 15), S(hy - 70)], fill=GREEN_SH)
    bx = cx + m * 175
    poly(d, [(cx + m * 40, hy - 105), (bx + m * 210, hy - 120), (bx + m * 240, hy - 92), (bx + m * 170, hy - 58), (cx + m * 20, hy - 66)], fill=GREEN_SH)
    ell(d, (cx - m * 15, hy - 288), 28, 17, fill=hc)
    return hy


def head_details(d, look, st, cx, m, side, hy):
    """Inner lines, lettering, eyes, nose and mouth, drawn over the outlined head."""
    # cap seams + lettering
    arc(d, (cx - m * 15, hy - 85), 125, 205, 250, 290, INNER, GREEN_SH)
    taper(d, (cx - CR - 25 - m * 15, hy - 102), (cx + CR - m * 15, hy - 102), INNER, INNER, INK)
    if look.get("lettering", True):
        label(d, (cx + m * 20, hy - 175), "FINO", 104)
    # snout: the upper-lip curve, nostril, chin crease
    arc(d, (cx + m * 300, hy + 95), 120, 125, -70 if m > 0 else 110, 70 if m > 0 else 250, INNER, TAN_SH)
    nx, ny = cx + m * 390, hy + 40
    arc(d, (nx, ny), 40, 26, 200 if m > 0 else -20, 340 if m > 0 else 160, 13)
    taper(d, (nx - m * 8, ny + 4), (nx + m * 26, ny + 30), 9, 6, INK)
    arc(d, (cx + m * 230, hy + 225), 90, 30, 20, 160, INNER, TAN_SH)   # chin crease
    # eyes: big near eye, smaller far eye beside the snout bridge
    eyes = "closed" if st.get("blink") else st.get("eyes", "dot")
    near, far = (cx + m * 35, hy + 28), (cx + m * 185, hy + 10)
    pairs = ((near, 1.0), (far, 0.74)) if not side else (((cx + m * 95, hy + 22), 1.0),)
    for (x, y), sc in pairs:
        rx, ry = 66 * sc, 76
        if eyes in ("closed", "squeeze"):
            if eyes == "squeeze":
                taper(d, (x - 44 * sc, y - 20), (x + 38 * sc, y), 14, 14, INK)
                taper(d, (x - 44 * sc, y + 20), (x + 38 * sc, y), 14, 14, INK)
            else:
                arc(d, (x, y + 6), rx * 0.85, 34, 15, 165, 14)
            continue
        if eyes == "surprised":
            rx, ry = rx * 1.12, ry * 1.12
        ell(d, (x, y), rx, ry, fill=WHITE, outline=INK, width=INNER)
        ir = 0.64 if eyes != "surprised" else 0.44
        lx = m * rx * 0.2
        ell(d, (x + lx, y + 10), rx * ir, ry * ir, fill=IRIS)
        ell(d, (x + lx - 14 * sc, y - 8), 15 * sc, 15, fill=WHITE)
        ell(d, (x + lx + 16 * sc, y + 28), 7 * sc, 7, fill=WHITE)
        if eyes == "smug":
            chord(d, (x, y), rx + 3, ry + 3, 180, 360, fill=TAN)
            taper(d, (x - rx, y), (x + rx, y), 13, 13, INK)
        elif eyes == "sad":
            chord(d, (x, y), rx + 3, ry + 3, 195, 335, fill=TAN)
        outer = -m if (x, y) != far else m          # lashes on the outer corner
        ox = x + outer * rx * 0.9
        taper(d, (ox, y - ry * 0.4), (ox + outer * 30, y - ry * 0.72), 10, 5, INK)
        taper(d, (ox - outer * 6, y - ry * 0.62), (ox + outer * 14, y - ry * 0.98), 9, 4, INK)
    bang = st.get("brows", 0) or 0
    bu = st.get("brow_up", 0) or 0
    for (x, y), sc in pairs:
        by = y - 84 - bu
        s = -1 if (x, y) == near else 1
        taper(d, (x - 58 * sc, by + 10 + s * bang * 0.7), (x + 52 * sc, by - 6 - s * bang * 0.7), 30, 20, BROW)
    if not side:
        bx_, by_ = cx - m * 70, hy + 160
        ell(d, (bx_, by_), 62, 32, fill=(240, 160, 160, 220))
        for k in range(3):
            x0 = bx_ - 28 + k * 24
            taper(d, (x0 + 9, by_ - 18), (x0 - 9, by_ + 16), 6, 5, INK)
    # mouth: a long smile along the lower snout, from the cheek to under the nose
    mth = st.get("mouth", "closed")
    a, b = (cx + m * 30, hy + 150), (cx + m * 360, hy + 170)
    mid = ((a[0] + b[0]) / 2, hy + 190)
    half = abs(b[0] - a[0]) / 2
    if mth in ("closed", "smirk"):
        lift = 45 if mth == "closed" else 18
        arc(d, (mid[0], mid[1] - lift - 10), half, 60, 15, 165, 13)
        taper(d, (a[0] - m * 4, a[1] - 4), (a[0] - m * 26, a[1] - 30), 11, 8, INK)
    elif mth == "flat":
        taper(d, (a[0] + m * 40, a[1] + 20), (b[0] - m * 30, b[1] + 8), 13, 13, INK)
    elif mth == "frown":
        arc(d, (mid[0], mid[1] + 40), half * 0.8, 40, 200, 340, 13)
    elif mth == "small":
        ell(d, (mid[0] + m * 40, mid[1]), 30, 32, fill=INK)
        ell(d, (mid[0] + m * 40, mid[1] + 13), 16, 10, fill=(214, 92, 100, 255))
    else:
        chord(d, (mid[0], mid[1] - 20), half, 78, 0, 180, fill=INK)
        chord(d, (mid[0], mid[1] - 18), half - 24, 32, 0, 180, fill=WHITE)
        ell(d, (mid[0] + m * 10, mid[1] + 32), 58, 20, fill=(214, 92, 100, 255))


# ------------------------------------------------------------------ body
def polo(d, cx, side):
    if side:
        poly(d, [(cx - 170, 690), (cx + 170, 690), (cx + 200, 1250), (cx - 200, 1250)], fill=GREEN)
        poly(d, [(cx - side * 170, 690), (cx - side * 60, 690), (cx - side * 80, 1250), (cx - side * 200, 1250)], fill=GREEN_SH)
        return
    body = [(cx - 285, 770), (cx - 230, 695), (cx - 100, 668), (cx + 100, 668), (cx + 230, 695), (cx + 285, 770), (cx + 290, 1250), (cx - 290, 1250)]
    poly(d, body, fill=GREEN)
    poly(d, [(cx + 80, 668), (cx + 200, 690), (cx + 250, 760), (cx + 275, 1250), (cx + 140, 1250), (cx + 70, 900)], fill=GREEN_SH)
    for s in (-1, 1):   # short sleeves
        poly(d, [(cx + s * 225, 695), (cx + s * 365, 775), (cx + s * 390, 920), (cx + s * 270, 945), (cx + s * 260, 810)], fill=GREEN)
    # collar
    for s in (-1, 1):
        poly(d, [(cx + s * 8, 690), (cx + s * 100, 660), (cx + s * 120, 700), (cx + s * 40, 790)], fill=GREEN)


def polo_details(d, look, cx, side):
    if side:
        taper(d, (cx + side * 20, 700), (cx + side * 20, 1245), INNER, INNER, INK)
        return
    for s in (-1, 1):   # yellow trim: sleeve bands and collar edges
        taper(d, (cx + s * 272, 912), (cx + s * 387, 892), 26, 26, YELLOW)
        taper(d, (cx + s * 268, 890), (cx + s * 383, 870), 12, 12, WHITE)
        taper(d, (cx + s * 270, 938), (cx + s * 390, 915), INNER, INNER, INK)
        taper(d, (cx + s * 100, 663), (cx + s * 118, 700), 16, 16, YELLOW)
        poly(d, [(cx + s * 8, 690), (cx + s * 100, 660), (cx + s * 120, 700), (cx + s * 40, 790)], outline=INK, width=INNER)
    d.rectangle([S(cx - 40), S(690), S(cx + 40), S(900)], fill=GREEN_SH, outline=INK, width=int(S(INNER)))
    for by in (750, 830):
        ell(d, (cx, by), 15, 15, fill=WHITE, outline=INK, width=5)
    if look.get("lettering", True):
        label(d, (cx + 135, 830), "Mr.\nFINO", 62)


def shorts(d, cx, side):
    if side:
        poly(d, [(cx - 200, 1240), (cx + 200, 1240), (cx + 215, 1480), (cx - 215, 1480)], fill=KHAKI)
        return
    poly(d, [(cx - 290, 1240), (cx + 290, 1240), (cx + 315, 1620), (cx + 25, 1620), (cx, 1440), (cx - 25, 1620), (cx - 315, 1620)], fill=KHAKI)
    poly(d, [(cx + 120, 1240), (cx + 290, 1240), (cx + 315, 1620), (cx + 180, 1620)], fill=KHAKI_SH)


def shorts_details(d, cx, side):
    if side:
        return
    taper(d, (cx - 290, 1290), (cx + 290, 1290), INNER, INNER, INK)       # waistband
    taper(d, (cx, 1290), (cx, 1420), INNER, INNER, INK)
    for s in (-1, 1):   # cargo pockets with flaps and a button
        x = cx + s * 225
        d.rounded_rectangle([S(x - 72), S(1400), S(x + 72), S(1575)], radius=S(10), outline=INK, width=int(S(INNER)))
        d.rounded_rectangle([S(x - 80), S(1380), S(x + 80), S(1435)], radius=S(8), fill=KHAKI_SH, outline=INK, width=int(S(INNER)))
        ell(d, (x, 1410), 9, 9, fill=WHITE, outline=INK, width=4)
        arc(d, (cx + s * 120, 1290), 70, 90, 0 if s > 0 else 90, 90 if s > 0 else 180, INNER)


SHOE = (92, 52, 26, 255)


def foot(d, x, y, facing=0):
    """Rounded brown shoes, each with a white X on the toe."""
    if facing:
        ell(d, (x + facing * 40, y - 36), 100, 42, fill=SHOE)
    else:
        chord(d, (x, y - 30), 95, 75, 180, 360, fill=SHOE)
        d.rectangle([S(x - 95), S(y - 42), S(x + 95), S(y - 18)], fill=SHOE)


def foot_marks(d, x, y, facing=0):
    cx_, cy_ = (x + facing * 70, y - 50) if facing else (x, y - 62)
    for sgn in (-1, 1):
        taper(d, (cx_ - 18, cy_ - 18 * sgn), (cx_ + 18, cy_ + 18 * sgn), 9, 9, WHITE)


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
    feet = []
    if view == "side" and gait in ("walk", "run"):
        for hip, knee, ft in _gait_legs(st):
            hip = (hip[0], 1400)
            taper(dl, hip, knee, 92, 80, TAN); taper(dl, knee, ft, 80, 70, TAN)
            foot(dl, ft[0], ft[1] + 30, side); feet.append((ft[0], ft[1] + 30, side))
    elif seated:
        for s in (-1, 1):
            taper(dl, (cx + s * 150, 1400), (cx + s * 180, 1520), 95, 85, TAN)
            taper(dl, (cx + s * 180, 1520), (cx + s * 180, 1740), 85, 75, TAN)
            foot(dl, cx + s * 185, 1790); feet.append((cx + s * 185, 1790, 0))
    else:
        for s in (-1, 1):
            taper(dl, (cx + s * 150, 1580), (cx + s * 150, 1900), 82, 74, TAN)
            foot(dl, cx + s * 160, FOOT); feet.append((cx + s * 160, FOOT, 0))
    outlined(img, legs)
    dfeet = ImageDraw.Draw(img)
    for fx, fy, fc in feet:
        foot_marks(dfeet, fx, fy, fc)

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
                glove(df, hnd, arm[3], arm[4], YELLOW)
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
        glove(da, hnd, ang, kind, YELLOW)
    else:
        folded = all((arms_pose.get(n) or (0, 0, 0, ""))[3] == "fist" and abs((arms_pose.get(n) or (0, (0, 0)))[1][0] - cx) < 140
                     for n in ("left", "right"))
        if folded:   # the mascot's arms-folded pose: one forearm straight across, fist at the far side
            taper(da, (cx + 325, 900), (cx + 330, 1080), 96, 88, TAN)
            taper(da, (cx - 325, 900), (cx - 330, 1130), 96, 90, TAN)
            taper(da, (cx - 330, 1130), (cx + 280, 1110), 90, 86, TAN)
            glove(da, (cx + 330, 1100), 95, "fist", YELLOW)
        for name, sx in (("left", -1), ("right", 1)) if not folded else ():
            e, h, ang, kind = arms_pose.get(name) or arm_pose("rest", name)
            sh = (cx + sx * 325, 900)
            taper(da, sh, e, 96, 88, TAN)
            taper(da, e, h, 88, 80, TAN)
            glove(da, h, ang, kind, YELLOW)
    outlined(img, arms)
    return img.resize((CW, CH), Image.LANCZOS)
