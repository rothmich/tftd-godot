"""The alien sub's stair, its upper tile wrecked (what record 32 becomes): the steps blown off, leaving the stair's
dark blue core as a heap of broken slabs about half a level high, a few torn pale tread plates hanging at its edges,
and its open south side still standing, its light-blue ribs snapped off at uneven heights."""
import random

RISING = "w" # climbs to the west; its open side is the south


def _box(k, a0, b0, a1, b1, u0, u1, mat, bevel=0.0, name="part"):
    """A box in the stair's terms: a along its run (0 at its low end), b across it, its open side at b = 1."""
    if RISING == "n":
        e0, e1, s0, s1 = b0, b1, 1 - a1, 1 - a0
    else:
        e0, e1, s0, s1 = 1 - a1, 1 - a0, b0, b1
    return k.block(e0, s0, u0, e1, s1, u1, mat, bevel, name)


def _es(a, b):
    return (b, 1 - a) if RISING == "n" else (1 - a, b)


def wreck(k):
    k.material("core", (8, 60, 147), 0.35, 0.55)
    k.material("core_deep", (0, 40, 139), 0.3, 0.6)
    k.material("core_lit", (38, 140, 178), 0.4, 0.45)
    k.material("stair_tread", (40, 176, 180), 0.3, 0.35)
    k.material("crack", (52, 177, 208), 0.2, 0.4, 0.15)
    k.material("stair_side", (20, 104, 160), 0.4, 0.4)
    k.material("stair_rib", (70, 200, 228), 0.4, 0.35)
    k.material("stair_slot", (0, 40, 139), 0.3, 0.4)
    rnd = random.Random(32)
    _box(k, 0.0, 0.0, 1.0, 0.985, 0.0, 0.40, "core", 0.01, "core")
    # The heap: broken slabs lying every way on the core.
    for i in range(4):
        for j in range(4):
            a, b = 0.06 + i * 0.25 + rnd.uniform(-0.03, 0.03), 0.06 + j * 0.24 + rnd.uniform(-0.03, 0.03)
            w, d = rnd.uniform(0.17, 0.26), rnd.uniform(0.16, 0.24)
            h = rnd.uniform(0.015, 0.06)
            e, s = _es(a + w / 2, b + d / 2)
            pts = [(e + rnd.uniform(-0.03, 0.03) + dx * w / 2, s + rnd.uniform(-0.03, 0.03) + dy * d / 2)
                   for dx, dy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
            pts = [(min(max(p[0], 0.01), 0.985), min(max(p[1], 0.01), 0.99)) for p in pts]
            slab = k.prism(pts, 0.38, 0.40 + h, rnd.choice(("core", "core_deep", "core")), 0.004, "slab")
            k.spin(slab, rnd.uniform(-12, 12), e, s)
    # Cracks through the heap, the light showing in them.
    for (a0, b0), (a1, b1) in (((0.1, 0.15), (0.75, 0.6)), ((0.75, 0.6), (0.95, 0.95)), ((0.3, 0.9), (0.6, 0.45)),
                               ((0.55, 0.1), (0.95, 0.35))):
        e0, s0 = _es(a0, b0)
        e1, s1 = _es(a1, b1)
        k.bar((e0, s0, 0.43), (e1, s1, 0.425), 0.013, "crack", name="crack")
    # Torn tread plates left at the heap's north and west edges.
    for a, b in ((0.88, 0.1), (0.9, 0.45), (0.86, 0.8), (0.55, 0.04)):
        e, s = _es(a, b)
        p = k.block(e - 0.06, s - 0.05, 0.42, e + 0.06, s + 0.05, 0.44, "stair_tread", 0.006, "torn_tread")
        k.spin(p, rnd.uniform(-30, 30), e, s)
    # The open side still standing: its plate, and its ribs snapped off at uneven heights.
    _box(k, 0.0, 0.985, 1.0, 0.994, 0.0, 0.47, "stair_side", 0.0, "side")
    for n in range(10):
        a = n * 0.1 + 0.015
        h = 0.47 + rnd.uniform(0.0, 0.09)
        _box(k, a, 0.985, a + 0.07, 1.0, 0.0, h, "stair_rib", 0.004, "rib")
        if n % 2 == 0:
            for u in (0.08, 0.2, 0.32):
                _box(k, a + 0.072, 0.99, a + 0.095, 0.997, u, u + 0.05, "stair_slot", 0.0, "slot")


def build(k):
    wreck(k)
