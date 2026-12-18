"""Thermal Tazer: an upright yellow stun rod. At its top a red ceramic electrode point on a steel collar; the yellow
shaft below it is ringed by thin dark seams. A third of the way down, a red glass heat globe in a cage of steel ribs
between two steel rings, a glowing orange-yellow core showing through its left side. Below it a yellow grip with
three thick red rubber flanges, a black knurled collar, a blue-lavender rubber handle ringed with grip ridges, and a
gold butt cap."""
import math


def build(k):
    k.material("yellow", (255, 228, 40), 0.3, 0.3, 0.05)
    k.material("lavender", (156, 158, 220), 0.1, 0.5)
    k.material("lav_dark", (96, 98, 170), 0.1, 0.55)
    k.material("ceramic", (220, 30, 24), 0.0, 0.3)
    k.material("rubber_red", (200, 24, 20), 0.0, 0.5)
    m = k.material("red_glass", (170, 12, 10), 0.0, 0.08)
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Transmission Weight"].default_value = 0.5
    cx = 9.2
    # the electrode point
    k.lathe([(0.7, 0.0), (1.0, 0.5), (1.6, 0.95), (2.6, 1.2), (3.1, 1.25)], cx, "ceramic", name="point")
    k.lathe([(3.0, 1.45), (3.2, 1.6), (3.9, 1.6), (4.1, 1.45)], cx, "steel", name="point_collar")
    # the shaft
    k.lathe([(3.8, 1.45), (15.2, 1.85), (16.0, 1.9)], cx, "yellow", name="shaft")
    for y in (6.5, 9.5, 12.5):
        r = 1.45 + 0.4 * (y - 3.8) / 11.4
        k.torus(cx, y, r, 0.09, "steel_dark", axis="y", tube_verts=6, name="seam")
    k.box(cx - 0.35, 7.3, cx + 0.35, 8.7, 0.3, "glow_red", 0.1, z=1.6, name="pilot")
    # the heat globe
    k.lathe([(15.4, 1.9), (15.6, 2.8), (16.4, 3.2), (16.8, 3.2), (16.9, 2.8)], cx, "steel", name="globe_ring_top")
    k.lathe([(16.6, 2.6), (17.4, 3.9), (18.6, 4.55), (20.0, 4.7), (21.4, 4.55), (22.6, 3.9), (23.4, 2.6)], cx,
            "red_glass", verts=40, name="globe")
    k.material("core", (255, 140, 20), 0.0, 0.4, 2.5)
    k.material("core_hot", (255, 230, 80), 0.0, 0.4, 3.0)
    k.sphere(cx - 1.6, 19.8, 2.3, "core", z=1.8, squash=0.7, name="core")
    k.sphere(cx - 2.7, 19.6, 1.0, "core_hot", z=3.3, squash=0.6, name="core_hot")
    for a in (35, 90, 145):
        c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
        pts = [(16.8, 3.3), (17.5, 4.15), (18.6, 4.75), (20.0, 4.9), (21.4, 4.75), (22.5, 4.15), (23.2, 3.3)]
        k.tube([(cx + r * c, y, r * s) for y, r in pts], 0.13, "steel", name="rib")
    k.lathe([(23.1, 2.8), (23.2, 3.2), (23.7, 3.2), (24.5, 2.8), (24.6, 2.2)], cx, "steel", name="globe_ring_low")
    # the grip and its flanges
    k.lathe([(24.4, 2.2), (37.4, 2.2)], cx, "yellow", name="grip")
    for y in (28.0, 30.2, 32.4):
        k.lathe([(y, 2.2), (y + 0.1, 3.7), (y + 0.35, 4.0), (y + 1.05, 4.0), (y + 1.3, 3.7), (y + 1.4, 2.2)], cx,
                "rubber_red", verts=40, name="flange")
        k.torus(cx, y + 0.7, 4.0, 0.07, "black", axis="y", tube_verts=6, name="flange_groove")
    k.torus(cx, 25.4, 2.25, 0.1, "steel_dark", axis="y", tube_verts=6, name="grip_seam")
    # collar, handle and cap
    k.lathe([(37.2, 2.2), (37.3, 2.4), (38.5, 2.4), (38.7, 2.1)], cx, "gunmetal", verts=14, name="collar")
    for i in range(10):
        a = math.radians(i * 36)
        k.box(cx + 2.4 * math.cos(a) - 0.1, 37.4, cx + 2.4 * math.cos(a) + 0.1, 38.4, 0.2, "black", 0.0,
              z=2.4 * math.sin(a), name="knurl")
    k.lathe([(38.5, 2.0), (45.0, 2.0)], cx, "lavender", name="handle")
    for y in (39.6, 40.8, 42.0, 43.2, 44.4):
        k.torus(cx, y, 2.02, 0.16, "lav_dark", axis="y", tube_verts=8, name="handle_ridge")
    k.lathe([(44.8, 2.1), (45.0, 2.25), (45.9, 2.2), (46.4, 1.7), (46.7, 0.9), (46.8, 0.0)], cx, "gold", name="cap")
