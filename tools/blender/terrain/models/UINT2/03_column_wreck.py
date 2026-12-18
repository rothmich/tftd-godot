"""An alien sub's column, destroyed: a ragged teal stump, the dark-blue shell of its top cracked open and lying
behind it, its yellow-green mast fallen across the floor to the south-east, and teal shards all round."""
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
    rng = random.Random(3)
    k.material("teal", (40, 200, 178), 0.35, 0.3)
    k.material("teal_dark", (16, 130, 148), 0.5, 0.38)
    k.material("teal_grey", (56, 112, 101), 0.4, 0.5)
    k.material("navy", (0, 44, 140), 0.5, 0.35)
    k.material("mast", (130, 186, 96), 0.4, 0.35)
    k.material("lamp", (240, 240, 60), 0.1, 0.4, 1.2)
    k.material("scorch", (40, 36, 40), 0.2, 0.8)
    c = 0.5
    k.turned(c, c, [(0.0, 0.42), (0.03, 0.42), (0.035, 0.40), (0.035, 0.0)], "teal_dark", 48, name="foot")
    k.turned(c, c, [(0.0, 0.3), (0.037, 0.3), (0.037, 0.0)], "scorch", 32, name="burnt_floor")
    for i in range(14): # the stump
        a = math.radians(i * 360 / 14 + 8)
        h = rng.uniform(0.05, 0.16)
        ec, sc = c + 0.37 * math.cos(a), c + 0.37 * math.sin(a)
        o = k.block(ec - 0.03, sc - 0.09, 0.03, ec + 0.03, sc + 0.09, 0.03 + h, rng.choice(("teal", "teal_dark")), 0.006, "stump")
        k.spin(o, math.degrees(a), ec, sc)
        _tilt(k, o, ec, sc, 0.03, rng.uniform(-14, 14), rng.uniform(-14, 14), 0)
    # the cap's shell, broken in curved pieces at the back
    for i in range(6):
        a = math.radians(-150 + i * 26)
        ec, sc = c + 0.33 * math.cos(a), c + 0.33 * math.sin(a)
        o = k.block(ec - 0.04, sc - 0.08, 0.0, ec + 0.04, sc + 0.08, rng.uniform(0.08, 0.16), "navy", 0.01, "shell")
        k.spin(o, math.degrees(a), ec, sc)
        _tilt(k, o, ec, sc, 0.0, rng.uniform(-25, 25), rng.uniform(-25, 25), 0)
    k.turned(c, c, [(0.0, 0.33), (0.05, 0.30), (0.09, 0.2), (0.11, 0.0)], "teal_grey", 24, name="heap")
    # the mast, fallen from the middle out to the south-east, its lamp still lit
    k.bar((0.45, 0.45, 0.12), (0.78, 0.86, 0.04), 0.05, "mast", name="mast")
    k.bar((0.42, 0.42, 0.12), (0.62, 0.66, 0.1), 0.075, "mast", name="mast_root")
    k.ball(0.79, 0.88, 0.04, 0.04, "lamp", name="lamp")
    k.ball(0.58, 0.6, 0.14, 0.03, "lamp", name="lamp")
    for _ in range(16):
        a = rng.uniform(0, 2 * math.pi)
        r = rng.uniform(0.12, 0.42)
        mat = rng.choice(("teal", "teal", "teal_grey", "navy", "teal_dark"))
        _shard(k, rng, c + r * math.cos(a), c + r * math.sin(a), 0.0, rng.uniform(0.04, 0.1), rng.uniform(0.03, 0.07),
               rng.uniform(0.03, 0.06), mat, 35)
