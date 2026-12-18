"""The alien sub's inside door on the tile's north edge, wrecked: bent and broken bronze plates of the door and
shards of its frame lying in a low heap along the wall line, highest near its west end."""
import math, random
from mathutils import Matrix

WEST = False # the same on the west edge is 07_door_west_wreck.py


def tilt(k, o, e, s, u, ax, ay):
    c = k.to3(e, s, u)
    o.matrix_world = Matrix.Translation(c) @ Matrix.Rotation(ax, 4, "X") @ Matrix.Rotation(ay, 4, "Y") @ \
        Matrix.Translation(-c) @ o.matrix_world


def build(k):
    k.material("door", (207, 131, 0), 0.7, 0.35)
    k.material("door_light", (255, 175, 11), 0.7, 0.3)
    k.material("door_dark", (151, 103, 35), 0.65, 0.4)
    k.material("scorch", (95, 67, 51), 0.4, 0.6)
    rnd = random.Random(304)
    pieces = [(0.15, 0.08, 0.14, 0.09), (0.23, 0.15, 0.13, 0.07), (0.19, 0.03, 0.12, 0.1)] # the heap's high end
    for i in range(30):
        a = rnd.uniform(0.12, 0.98) # along the wall
        spread = 0.08 + 0.24 * min(1.0, max(0.0, (1.0 - a) / 0.4)) # it narrows toward the east (south) end
        d = rnd.uniform(0.0, spread)
        pieces.append((a, d, rnd.uniform(0.06, 0.13), rnd.uniform(0.02, 0.05)))
    mats = ["door", "door_dark", "scorch", "door", "door_light", "door_dark"]
    for n, (a, d, size, h) in enumerate(pieces):
        e, s = (d, a) if WEST else (a, d)
        o = k.block(e - size / 2, s - size / 3, 0.0, e + size / 2, s + size / 3, h, mats[n % len(mats)], 0.01,
                    name="shard")
        k.spin(o, rnd.uniform(0, 180), e, s)
        tilt(k, o, e, s, h / 2, rnd.uniform(-0.3, 0.3), rnd.uniform(-0.3, 0.3))
    for a, d in ((0.3, 0.05), (0.55, 0.12), (0.75, 0.03)): # bent strips of the door's ribs
        pts = [(a, d, 0.01), (a + 0.09, d + 0.05, 0.05), (a + 0.18, d + 0.02, 0.01)]
        if WEST:
            pts = [(q[1], q[0], q[2]) for q in pts]
        k.pipe(pts, 0.01, "door_light", name="rib")
