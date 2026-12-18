"""The alien sub's deck plate, wrecked: the brown metal plate cracked into slabs, some sunk and tipped, broad dark
scorch marks over it, its glowing ring torn to a few arcs, and hot orange metal showing in the breaks."""
import math
from mathutils import Matrix, Vector


def build(k):
    k.material("deck", (104, 64, 34), 0.55, 0.5)
    k.material("deck_light", (128, 80, 38), 0.55, 0.45)
    k.material("scorch", (44, 42, 76), 0.2, 0.8)
    k.material("deck_glow", (200, 116, 34), 0.3, 0.45, 0.4)
    k.material("crack", (22, 16, 14), 0.0, 0.9)
    k.block(0.0, 0.0, -0.05, 1.0, 1.0, -0.03, "crack", 0.0, name="under")
    # the slabs it broke into (outlines in e, s), each a little sunk or tipped
    slabs = [
        ([(0.0, 0.0), (0.46, 0.0), (0.40, 0.30), (0.0, 0.36)], 0.0, 0.0),
        ([(0.48, 0.0), (1.0, 0.0), (1.0, 0.42), (0.62, 0.36), (0.42, 0.31)], -0.006, 4.0),
        ([(0.0, 0.38), (0.40, 0.32), (0.56, 0.58), (0.30, 0.70), (0.0, 0.66)], -0.012, -6.0),
        ([(0.42, 0.33), (0.62, 0.38), (1.0, 0.44), (1.0, 0.72), (0.58, 0.60)], 0.0, 0.0),
        ([(0.0, 0.68), (0.30, 0.72), (0.40, 1.0), (0.0, 1.0)], -0.004, 3.0),
        ([(0.32, 0.72), (0.58, 0.62), (1.0, 0.74), (1.0, 1.0), (0.42, 1.0)], -0.008, -3.0),
    ]
    for pts, sink, tip in slabs:
        g = 0.008 # a gap at each crack
        ce = sum(p[0] for p in pts) / len(pts)
        cs = sum(p[1] for p in pts) / len(pts)
        shrunk = [(p[0] + (ce - p[0]) * g / max(0.05, math.hypot(ce - p[0], cs - p[1])) * 1.5,
                   p[1] + (cs - p[1]) * g / max(0.05, math.hypot(ce - p[0], cs - p[1])) * 1.5) for p in pts]
        slab = k.prism(shrunk, -0.04 + sink, sink, "deck", 0.006, name="slab")
        if tip: # tipped about a line across it, through its middle
            c = k.to3(ce, cs, sink)
            axis = Vector((math.cos(math.radians(tip * 20)), math.sin(math.radians(tip * 20)), 0.0))
            slab.matrix_world = Matrix.Translation(c) @ Matrix.Rotation(math.radians(abs(tip) * 0.5), 4, axis) @ \
                Matrix.Translation(-c) @ slab.matrix_world
    # the hot metal in the breaks
    for e, s in ((0.06, 0.66), (0.95, 0.45), (0.42, 0.99), (0.5, 0.9), (0.41, 0.31)):
        k.ball(e, s, -0.012, 0.022, "deck_glow", 0.5, name="hot")
    # scorch: dark smears laid over the slabs
    for pts in ([(0.30, 0.08), (0.58, 0.04), (0.66, 0.20), (0.44, 0.30), (0.26, 0.22)],
                [(0.10, 0.42), (0.32, 0.40), (0.40, 0.56), (0.22, 0.66), (0.06, 0.56)],
                [(0.56, 0.42), (0.82, 0.48), (0.86, 0.62), (0.66, 0.60)],
                [(0.46, 0.66), (0.66, 0.70), (0.70, 0.84), (0.50, 0.88)],
                [(0.70, 0.12), (0.86, 0.14), (0.88, 0.30), (0.74, 0.28)]):
        k.prism(pts, -0.001, 0.003, "scorch", 0.0, name="scorch")
    # what is left of the ring: a few arcs, and a bent piece of its disc
    for a0, a1 in ((200, 250), (300, 330), (20, 70), (110, 140)):
        n = 6
        for i in range(n):
            a = math.radians(a0 + (a1 - a0) * (i + 0.5) / n)
            e, s = 0.5 + 0.39 * math.cos(a), 0.5 + 0.39 * math.sin(a)
            p = k.block(e - 0.025, s - 0.012, 0.0, e + 0.025, s + 0.012, 0.006, "scorch", 0.0, name="ring")
            k.spin(p, -math.degrees(a) + 90, e, s)
    for r in (0.29, 0.21):
        for a0 in (150, 330):
            for i in range(5):
                a = math.radians(a0 + i * 9)
                e, s = 0.5 + r * math.cos(a), 0.5 + r * math.sin(a)
                p = k.block(e - 0.02, s - 0.012, 0.0, e + 0.02, s + 0.012, 0.008, "deck_glow" if (r, a0) == (0.29, 330) else "deck_light", 0.0, name="groove")
                k.spin(p, -math.degrees(a) + 90, e, s)
    k.block(0.62, 0.64, 0.0, 0.74, 0.70, 0.02, "deck_light", 0.004, name="torn_plate")
