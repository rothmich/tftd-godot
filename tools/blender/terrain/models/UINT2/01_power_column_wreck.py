"""The alien sub's power column, destroyed: a jagged teal stump on its plinth, the drum's shards and pieces of the
dark-blue cap scattered round it, and the bronze heat fins snapped off short or fallen flat, a few of their orange
cells still glowing."""
import math, random

from mathutils import Matrix


def _tilt(k, obj, e, s, u, rx, ry, rz):
    """Turns a part about the point (e, s, u): rx, ry, rz degrees about the map's x, y and upright axes."""
    c = k.to3(e, s, u)
    rot = Matrix.Rotation(math.radians(rz), 4, "Z") @ Matrix.Rotation(math.radians(ry), 4, "Y") @ \
        Matrix.Rotation(math.radians(rx), 4, "X")
    obj.matrix_world = Matrix.Translation(c) @ rot @ Matrix.Translation(-c) @ obj.matrix_world
    return obj


def _shard(k, rng, e, s, u, w, d, h, mat, tilt=25, name="shard"):
    """A broken piece: a block w x d x h (tiles, level) lying at (e, s, u), turned and tipped at random."""
    o = k.block(e - w / 2, s - d / 2, u, e + w / 2, s + d / 2, u + h, mat, 0.006, name)
    return _tilt(k, o, e, s, u, rng.uniform(-tilt, tilt), rng.uniform(-tilt, tilt), rng.uniform(0, 360))


def _plate(k, e, s, ang, r0, r1, t, u0, u1, mat, bevel=0.004, name="fin"):
    c, d = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    pts = [(e + c * r0 - d * t / 2, s + d * r0 + c * t / 2), (e + c * r1 - d * t / 2, s + d * r1 + c * t / 2),
           (e + c * r1 + d * t / 2, s + d * r1 - c * t / 2), (e + c * r0 + d * t / 2, s + d * r0 - c * t / 2)]
    return k.prism(pts, u0, u1, mat, bevel, name)


def build(k):
    rng = random.Random(1)
    k.material("teal", (44, 220, 184), 0.35, 0.3)
    k.material("teal_dark", (14, 120, 140), 0.5, 0.38)
    k.material("cap", (6, 84, 146), 0.5, 0.3)
    k.material("bronze", (140, 86, 50), 0.7, 0.4)
    k.material("bronze_dark", (89, 74, 74), 0.6, 0.5)
    k.material("cell", (240, 96, 6), 0.2, 0.4, 0.8)
    k.material("scorch", (40, 36, 40), 0.2, 0.8)
    c = 0.5
    k.turned(c, c, [(0.0, 0.44), (0.04, 0.44), (0.05, 0.42), (0.05, 0.0)], "teal_dark", 48, name="plinth")
    k.turned(c, c, [(0.0, 0.34), (0.052, 0.34), (0.052, 0.0)], "scorch", 32, name="burnt_floor")
    for i in range(14): # the stump: the drum's wall broken off ragged
        a = math.radians(i * 360 / 14)
        h = rng.uniform(0.06, 0.2)
        o = k.block(c + 0.38 * math.cos(a) - 0.03, c + 0.38 * math.sin(a) - 0.09, 0.04,
                    c + 0.38 * math.cos(a) + 0.03, c + 0.38 * math.sin(a) + 0.09, 0.04 + h, "teal", 0.006, "stump")
        k.spin(o, math.degrees(a), c + 0.38 * math.cos(a), c + 0.38 * math.sin(a))
        _tilt(k, o, c + 0.38 * math.cos(a), c + 0.38 * math.sin(a), 0.04, rng.uniform(-12, 12), rng.uniform(-12, 12), 0)
    for ang, h in ((135, 0.31), (-45, 0.22)): # the side fins, snapped off short
        _plate(k, c, c, ang, 0.36, 0.54, 0.11, 0.02, h, "bronze", 0.008)
        for j in range(2):
            for side in (-1, 1):
                _plate(k, c, c, ang + side * 7.5, 0.40, 0.545, 0.03, 0.06 + j * 0.08, 0.09 + j * 0.08, "cell", 0.0, "cell")
    # the drum's insides, fallen in a heap within the stump: burnt bronze and the fins' broken cell banks
    k.turned(c, c, [(0.0, 0.33), (0.06, 0.30), (0.11, 0.2), (0.13, 0.08), (0.135, 0.0)], "bronze_dark", 24, name="heap")
    for _ in range(14):
        a = rng.uniform(0, 2 * math.pi)
        r = rng.uniform(0.0, 0.28)
        mat = rng.choice(("bronze", "bronze", "cell", "teal", "bronze_dark"))
        _shard(k, rng, c + r * math.cos(a), c + r * math.sin(a), 0.13 - 0.3 * r, rng.uniform(0.06, 0.12),
               rng.uniform(0.04, 0.08), rng.uniform(0.03, 0.06), mat, 30, "heap_piece")
    # the front fin, fallen flat towards the south-east
    fin = k.block(0.62, 0.70, 0.0, 0.98, 0.80, 0.05, "bronze", 0.008, "fallen_fin")
    k.spin(fin, -45, 0.7, 0.75)
    for j in range(4):
        cell = k.block(0.66 + j * 0.075, 0.715, 0.05, 0.69 + j * 0.075, 0.785, 0.058, "cell", 0.0, "cell")
        k.spin(cell, -45, 0.7, 0.75)
    for e, s in ((0.28, 0.62), (0.72, 0.36), (0.45, 0.78), (0.62, 0.6)): # the cap, in pieces
        _shard(k, rng, e, s, 0.0, rng.uniform(0.1, 0.16), rng.uniform(0.08, 0.12), 0.03, "cap", 30, "cap_piece")
    for _ in range(16): # shards of the drum and bits of fin
        a = rng.uniform(0, 2 * math.pi)
        r = rng.uniform(0.15, 0.42)
        mat = rng.choice(("teal", "teal", "teal_dark", "bronze", "bronze_dark"))
        _shard(k, rng, c + r * math.cos(a), c + r * math.sin(a), 0.0, rng.uniform(0.04, 0.1), rng.uniform(0.03, 0.07),
               rng.uniform(0.03, 0.07), mat, 35)
