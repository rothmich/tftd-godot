"""The alien sub's stair, its upper tile: five pale cyan steps climbing north to the deck above (the flight's
top half; its foot is record 27, on the tile to the south). Each step has a bright nosing and grip grooves; its open
east side is a dark plate ribbed with light-blue strakes, slots and small lamps between them."""


RISE = 0.095 # each step's rise (in levels): ten steps over two tiles, a level's climb
DEPTH = 0.2  # each step's run (in tiles): five to a tile


def _mats(k):
    k.material("stair_tread", (196, 242, 252), 0.3, 0.3)
    k.material("stair_edge", (223, 247, 251), 0.4, 0.25)
    k.material("stair_body", (100, 210, 234), 0.35, 0.35)
    k.material("stair_side", (20, 104, 160), 0.4, 0.4)
    k.material("stair_rib", (70, 200, 228), 0.4, 0.35)
    k.material("stair_slot", (0, 40, 139), 0.3, 0.4)
    k.material("stair_lamp", (200, 240, 255), 0.0, 0.3, 0.6)
    k.material("stair_groove", (23, 100, 162), 0.4, 0.4)


def _box(k, rising, a0, b0, a1, b1, u0, u1, mat, bevel=0.0, name="part"):
    """A box in the stair's own terms: a along its run from its low end (0) to its high end (1), b across it, its
    open side (the one the game shows) at b = 1. rising "n": climbs to the north; "w": climbs to the west."""
    if rising == "n":
        e0, e1, s0, s1 = b0, b1, 1 - a1, 1 - a0
    else:
        e0, e1, s0, s1 = 1 - a1, 1 - a0, b0, b1
    return k.block(e0, s0, u0, e1, s1, u1, mat, bevel, name)


def stair(k, rising, first):
    """Five steps of the sub's stair, the first of them step number first (0: the foot of the flight)."""
    _mats(k)
    for i in range(5):
        a0, a1 = i * DEPTH, (i + 1) * DEPTH
        t = (first + i + 1) * RISE
        _box(k, rising, a0, 0.0, a1, 0.985, 0.0, t - 0.014, "stair_body", 0.0, "step")
        _box(k, rising, a0 + 0.004, 0.0, a1, 0.982, t - 0.016, t, "stair_tread", 0.006, "tread")
        _box(k, rising, a0, 0.0, a0 + 0.022, 0.982, t - 0.022, t + 0.003, "stair_edge", 0.006, "nosing")
        for b in (0.12, 0.42, 0.72): # dashes of grip let into the tread
            _box(k, rising, a0 + 0.09, b, a0 + 0.13, b + 0.16, t, t + 0.003, "stair_groove", 0.0, "grip")
        # Its open side: a dark plate, light ribs standing from it, and a slot with a lamp between each pair.
        _box(k, rising, a0, 0.985, a1, 0.994, 0.0, t, "stair_side", 0.0, "side")
        for r in (0.0, 0.1):
            _box(k, rising, a0 + r + 0.015, 0.985, a0 + r + 0.07, 1.0, 0.0, t + 0.004, "stair_rib", 0.004, "rib")
        for r in (0.065, 0.165):
            for m in range(first + i + 1):
                u = 0.06 + m * RISE
                if u + 0.06 > t:
                    break
                _box(k, rising, a0 + r + 0.005, 0.99, a0 + r + 0.03, 0.997, u, u + 0.05,
                     "stair_lamp" if (m + 2 * i) % 4 == 1 else "stair_slot", 0.0, "slot")


def build(k):
    stair(k, "n", 5)
    # Under the flight's first step here, the back of the half below: a dark plate.
    _box(k, "n", -0.006, 0.0, 0.0, 0.985, 0.0, 5 * RISE, "stair_slot", 0.0, "back")
