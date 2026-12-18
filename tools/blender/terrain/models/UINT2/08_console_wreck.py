"""An alien sub's console, destroyed: its pale-cyan casing burst into broken panels lying tipped across the floor,
a jagged shard still standing at the back, and in the middle its dark-blue works spilled out, bronze cables torn
loose and a few components still glowing orange."""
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
    o = k.block(e - w / 2, s - d / 2, u, e + w / 2, s + d / 2, u + h, mat, 0.006, name)
    return _tilt(k, o, e, s, u, rng.uniform(-tilt, tilt), rng.uniform(-tilt, tilt), rng.uniform(0, 360))


def build(k):
    rng = random.Random(8)
    k.material("casing", (110, 210, 234), 0.3, 0.3)
    k.material("casing_light", (180, 236, 248), 0.25, 0.25)
    k.material("casing_dark", (38, 140, 180), 0.35, 0.35)
    k.material("casing_deep", (23, 100, 162), 0.4, 0.4)
    k.material("works", (6, 52, 140), 0.4, 0.4)
    k.material("cable", (123, 84, 61), 0.5, 0.5)
    k.material("ember", (236, 96, 4), 0.1, 0.4, 1.6)
    k.material("scorch", (34, 36, 46), 0.2, 0.8)
    k.block(0.08, 0.12, 0.0, 0.92, 0.9, 0.012, "scorch", 0.0, "burnt_floor")
    # the bed of wreckage the console fell into
    k.prism([(0.06, 0.4), (0.3, 0.2), (0.8, 0.16), (0.94, 0.3), (0.94, 0.85), (0.6, 0.92), (0.06, 0.9)], 0.0, 0.06,
            "casing_deep", 0.02, "bed")
    # what is left of the casing's foot: a low broken rim along the front and the east side
    for (e0, s0, e1, s1), rx, ry in (((0.04, 0.88, 0.5, 0.97), -12, 0), ((0.5, 0.9, 0.96, 0.98), -20, 0),
                                     ((0.9, 0.4, 0.98, 0.9), 0, -14), ((0.9, 0.18, 0.97, 0.42), 0, -6)):
        p = k.block(e0, s0, 0.0, e1, s1, 0.08, "casing", 0.01, "rim")
        _tilt(k, p, (e0 + e1) / 2, (s0 + s1) / 2, 0.0, rx, ry, 0)
    # stumps of its corners, still standing at the south-west and the north-east
    k.prism([(0.0, 0.86), (0.07, 0.86), (0.07, 0.99), (0.0, 0.99)], 0.0, 0.2, "casing_light", 0.01, "corner_sw")
    k.prism([(0.0, 0.86), (0.04, 0.86), (0.04, 0.92), (0.0, 0.92)], 0.2, 0.25, "casing_light", 0.006, "corner_sw_tip")
    k.prism([(0.88, 0.17), (0.97, 0.17), (0.97, 0.26), (0.88, 0.26)], 0.0, 0.24, "casing", 0.01, "corner_ne")
    # broken panels lying in the wreck
    p = k.block(0.62, 0.3, 0.05, 0.86, 0.55, 0.09, "casing_dark", 0.01, "lid_piece")
    _tilt(k, p, 0.74, 0.42, 0.07, 6, -8, 20)
    p = k.block(0.12, 0.62, 0.04, 0.3, 0.84, 0.08, "casing", 0.01, "lid_piece")
    _tilt(k, p, 0.2, 0.73, 0.06, -10, 6, -15)
    # the heap the works and the casing's top fell into, rising to the shard
    k.turned(0.3, 0.4, [(0.0, 0.34), (0.06, 0.27), (0.13, 0.12), (0.17, 0.0)], "casing_deep", 12, name="heap")
    # a jagged shard of the casing still standing at the back
    k.prism([(0.14, 0.33), (0.24, 0.30), (0.25, 0.36), (0.16, 0.38)], 0.0, 0.12, "casing", 0.008, "shard_back")
    k.prism([(0.16, 0.335), (0.22, 0.32), (0.23, 0.35), (0.18, 0.36)], 0.19, 0.28, "casing", 0.006, "shard_back")
    k.prism([(0.18, 0.34), (0.205, 0.335), (0.21, 0.345), (0.19, 0.35)], 0.27, 0.34, "casing_light", 0.003, "shard_tip")
    # the works, spilled
    for e, s, w, d, h in ((0.36, 0.5, 0.18, 0.14, 0.1), (0.55, 0.62, 0.14, 0.12, 0.08), (0.28, 0.68, 0.12, 0.1, 0.07),
                          (0.5, 0.38, 0.14, 0.1, 0.09)):
        _shard(k, rng, e, s, 0.05, w, d, h, "works", 18, "module")
    for _ in range(5):
        a = rng.uniform(0, 2 * math.pi)
        e, s = 0.45 + 0.2 * math.cos(a), 0.55 + 0.18 * math.sin(a)
        k.pipe([(e, s, 0.06), (e + rng.uniform(-0.12, 0.12), s + rng.uniform(-0.12, 0.12), 0.14),
                (e + rng.uniform(-0.25, 0.25), s + rng.uniform(-0.2, 0.2), 0.07)], 0.012, "cable", "cable")
    for e, s, u in ((0.3, 0.56, 0.14), (0.52, 0.5, 0.15), (0.6, 0.66, 0.12), (0.42, 0.7, 0.11), (0.7, 0.56, 0.13)):
        k.ball(e, s, u, 0.022, "ember", name="ember")
    for _ in range(14): # loose fragments
        e, s = rng.uniform(0.1, 0.92), rng.uniform(0.15, 0.9)
        _shard(k, rng, e, s, 0.04, rng.uniform(0.04, 0.09), rng.uniform(0.03, 0.06), rng.uniform(0.02, 0.05),
               rng.choice(("casing", "casing_dark", "casing_deep", "works")), 35, "fragment")
