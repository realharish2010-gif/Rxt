"""Coin buddy. Built facing -Y (towards camera). Do not restyle; only pose, move and place."""
import math
import kit

def _glove(p, thumb, white):
    out = [kit.ball(p, (0.15, 0.12, 0.15), white)]
    for k in (-1, 0, 1):
        out.append(kit.ball((p[0] + k * 0.085, p[1], p[2] + 0.14), (0.052, 0.055, 0.095), white))
    out.append(kit.ball((p[0] + thumb * 0.15, p[1], p[2] + 0.01), (0.09, 0.055, 0.06), white))
    return out

# per pose: (elbow dx, elbow dz, hand dx, hand dz) outward from the shoulder
POSES = {"idle": (0.30, -0.23, 0.18, -0.55), "up": (0.38, 0.0, 0.46, 0.40), "out": (0.32, 0.02, 0.50, 0.10)}

def build(loc=(-0.65, -0.35, 0.0), left="idle", right="up", mood="happy", scale=1.0, rz=0.0):
    """Returns dict(root, arms[left,right], eyes). Origin is between the feet."""
    gold = kit.mat("gold", 0.45, 0.85, bump=0.12, scale=25)
    dark = kit.mat("gold_dark", 0.38, 0.9)
    white, ink = kit.mat("white", 0.45), kit.mat("ink", 0.4)
    Z = 1.38; face = (math.pi / 2, 0, 0); fy = -0.2
    parts = [kit.cyl((0, 0, Z), 0.78, 0.30, gold, 16, face, 0.045),
             kit.cyl((0, -0.155, Z), 0.66, 0.035, dark, 16, face, 0.012),
             kit.cyl((0, -0.172, Z), 0.60, 0.035, gold, 16, face, 0.012)]
    eyes = []
    for sx in (-1, 1):
        ex = sx * 0.2
        eye = [kit.ball((ex, fy, Z + 0.13), (0.15, 0.06, 0.19), white),
               kit.ball((ex + 0.025, fy - 0.055, Z + 0.12), (0.072, 0.03, 0.092), ink),
               kit.ball((ex + 0.055, fy - 0.085, Z + 0.16), (0.022, 0.012, 0.026), white)]
        eyes += eye; parts += eye
        lift = 0.07 if mood == "wow" else 0.0
        tilt = 0.05 * sx if mood == "think" else 0.0
        parts.append(kit.tube([(ex - 0.11, fy, Z + 0.37 + lift + tilt), (ex, fy - 0.02, Z + 0.43 + lift),
                               (ex + 0.11, fy, Z + 0.38 + lift - tilt)], 0.022, ink))
    if mood == "wow":
        parts.append(kit.ball((0, fy - 0.01, Z - 0.23), (0.11, 0.03, 0.13), ink))
    else:
        dip = -0.31 if mood == "happy" else -0.19
        parts.append(kit.tube([(-0.2, fy, Z - 0.17), (0, fy - 0.03, Z + dip), (0.2, fy, Z - 0.17)], 0.028, ink))
    arms = []
    for sx, pose in ((-1, left), (1, right)):
        ex, ez, hx, hz = POSES[pose]
        sh = (sx * 0.72, 0, Z - 0.05)
        elbow = (sx * ex, -0.1, ez); hand = (sx * hx, -0.15, hz)
        up = 0.1 if hz > elbow[2] else -0.07
        limb = [kit.tube([(0, 0, 0), elbow, hand], 0.045, ink)]
        limb += _glove((hand[0], hand[1], hand[2] + up), -sx, white)
        arm = kit.group(limb, sh); arms.append(arm); parts.append(arm)
    for sx in (-1, 1):
        parts.append(kit.tube([(sx * 0.26, 0, Z - 0.7), (sx * 0.33, 0, 0.38), (sx * 0.35, 0, 0.14)], 0.05, ink))
        parts.append(kit.ball((sx * 0.38, -0.1, 0.12), (0.18, 0.27, 0.11), white))
    root = kit.group(parts, loc, rz); root.scale = (scale,) * 3
    return dict(root=root, arms=arms, eyes=eyes)

def animate(b, f0, f1, wave_arm=None, hop_at=()):
    """Gentle bob, blinks, optional wave (arm index 0/1) and hops."""
    root = b["root"]; base = root.location.copy()
    for f in range(f0, f1 + 1, 12):
        kit.key(root, "location", f, (base.x, base.y, base.z + (0.04 if (f - f0) // 12 % 2 else 0.0)))
    for h in hop_at:
        for df, dz in [(0, 0), (5, 0.45), (10, 0), (13, 0.1), (16, 0)]:
            kit.key(root, "location", h + df, (base.x, base.y, base.z + dz))
    for f in range(f0 + 40, f1, 75):
        for e in b["eyes"]:
            z = e.scale.z
            for df, k in [(0, 1), (2, 0.1), (4, 1)]:
                e.scale.z = z * k; e.keyframe_insert("scale", index=2, frame=f + df)
            e.scale.z = z
    if wave_arm is not None:
        for f in range(f0, f1 + 1, 8):
            kit.key(b["arms"][wave_arm], "rotation_euler", f, (0, 0.18 if (f - f0) // 8 % 2 else -0.18, 0))
