"""Miniature sets. Floor top is z=0. Keep x in [-0.9, 2.4], y in [-1, 2] clear for hero action."""
import random
import bpy
import kit

WALLS = ["sand", "terracotta", "teal", "pink", "sage"]
ROOFS = ["brick", "slate", "brown"]

def table(floor="grass", size=(11, 13)):
    kit.cube((0, 6, -0.75), (40, 40, 0.5), kit.mat("wood", 0.45, grain=0.5, bump=0.2, scale=3), 0.05)
    kit.cube((0, 4.5, -0.25), (*size, 0.5), kit.mat(floor, 0.9, grain=0.4, bump=0.8, scale=14), 0.15)

def house(x, y, w, h, wall, roof, rz=0.0):
    p = [kit.cube((0, 0, h / 2), (w, w, h), kit.mat(wall, 0.75, bump=0.3, scale=30), 0.04),
         kit.cone((0, 0, h + w * 0.3), w * 0.82, w * 0.6, kit.mat(roof, 0.6))]
    for dx in (-0.22, 0.22):
        for k in range(int(h // 0.55)):
            p.append(kit.cube((dx * w, -w / 2 - 0.01, 0.35 + k * 0.5), (w * 0.2, 0.04, 0.22),
                              kit.mat("glow", 0.2, emit=1.2), 0.01))
    return kit.group(p, (x, y, 0), rz)

def tree(x, y, s=1.0):
    kit.cyl((x, y, 0.25 * s), 0.07 * s, 0.5 * s, kit.mat("brown"), 10)
    for dx, dz, r in [(0, 0.7, 0.36), (0.18, 0.55, 0.24), (-0.17, 0.6, 0.26), (0.02, 0.98, 0.23)]:
        kit.ball((x + dx * s, y, dz * s), r * s, kit.mat("leaf", 0.85, bump=1.0, scale=18))

def skyline():
    for i, (x, y, w, h) in enumerate([(-3.6, 3.2, 1.2, 1.3), (-2.2, 5.6, 1.3, 2.1), (-4.0, 7.4, 1.4, 1.6),
                                      (3.9, 5.4, 1.3, 1.5), (2.8, 8.0, 1.2, 2.4), (-0.6, 8.8, 1.4, 1.4),
                                      (4.4, 2.6, 1.0, 0.9), (1.0, 7.0, 1.0, 1.0)]):
        house(x, y, w, h, WALLS[i % 5], ROOFS[i % 3], random.uniform(-0.3, 0.3))

def street():
    table()
    kit.cube((0, 0.6, 0.005), (3.4, 4.6, 0.04), kit.mat("road", 0.85, grain=0.2, bump=0.5, scale=40), 0.2)
    skyline()
    for x, y in [(-2.5, 1.6), (-3.4, 0.2), (2.9, 3.6), (-1.2, 4.4), (-4.6, 5), (4.7, 7), (1.9, 5.8), (-4.4, 1.8)]:
        tree(x, y, random.uniform(0.75, 1.2))

def chai_stall():
    street()
    before = set(bpy.context.scene.objects)
    wood = kit.mat("brown", 0.6, grain=0.4, scale=5)
    kit.cube((-2.3, 2.5, 0.55), (2.0, 0.8, 1.1), wood, 0.05)
    for x in (-3.25, -1.35):
        kit.cyl((x, 2.3, 1.4), 0.06, 2.8, wood, 12)
    for i in range(8):
        kit.cube((-3.18 + i * 0.25, 2.3, 2.85), (0.25, 1.1, 0.14), kit.mat("brick" if i % 2 else "cream"), 0.04)
    kit.cyl((-2.7, 2.4, 1.32), 0.24, 0.42, kit.mat("road", 0.25, 1.0), 24, bev=0.08)
    for x in (-2.15, -1.9, -1.65):
        kit.cyl((x, 2.3, 1.22), 0.08, 0.22, kit.mat("terracotta"), 16)
    new = [o for o in bpy.context.scene.objects if o not in before]
    kit.group(new, (0.8, 0, 0))   # bring the stall inside the portrait frame

def study_desk():
    table("sand")
    for i, col in enumerate(["slate", "brick", "sage", "brown"]):
        kit.cube((-1.55, 2.6, 0.14 + i * 0.28), (1.8 - i * 0.1, 1.3, 0.27), kit.mat(col, 0.7), 0.05)
    kit.cyl((2.2, 3.2, 0.6), 0.55, 1.2, kit.mat("terracotta", 0.4), 32, bev=0.08)
    for a in range(4):
        kit.cyl((2.0 + a * 0.13, 3.2, 1.7), 0.045, 1.4, kit.mat(["gold", "slate", "brick", "leaf"][a]), 8,
                (0, (a - 1.5) * 0.16, 0))
    kit.cube((0.0, 4.6, 1.5), (3.4, 0.18, 2.4), kit.mat("slate", 0.35), 0.1)
    kit.cube((0.0, 4.49, 1.55), (3.1, 0.04, 2.1), kit.mat("teal", 0.2, emit=0.5), 0.02)

def two_plots():
    """Comparison set: plots centred x=-0.95 and 0.95. Use buddy scale=0.55."""
    table()
    for x, col in [(-0.95, "teal"), (0.95, "terracotta")]:
        kit.cube((x, 0.6, 0.03), (1.75, 3.6, 0.08), kit.mat(col, 0.85, bump=0.3, scale=30), 0.15)
        house(x, 4.2, 1.5, 1.4, "sand", "slate" if x < 0 else "brick")
    skyline()

SETS = {"street": street, "chai_stall": chai_stall, "study_desk": study_desk, "two_plots": two_plots}
