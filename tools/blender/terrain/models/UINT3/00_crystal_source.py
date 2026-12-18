"""The alien sub's power source: a cluster of glowing yellow crystals, six-sided columns with pointed heads, standing
in a bronze socket on a square teal pedestal built up of three heavy bevelled courses with dark-blue grooves between
them, a ring of small orange lights round the edge of its top. (Its picture animates: model frame 0.)"""
import math


def build(k):
    k.material("pedestal", (35, 195, 179), 0.45, 0.35)
    k.material("pedestal_light", (43, 223, 179), 0.45, 0.3)
    k.material("groove", (6, 75, 142), 0.3, 0.45)
    k.material("socket", (18, 143, 154), 0.6, 0.35)
    k.material("lamp", (240, 100, 10), 0.0, 0.4, 2.0)
    k.material("crystal", (223, 219, 55), 0.0, 0.15, 0.15)
    k.material("crystal_bright", (255, 251, 15), 0.0, 0.1, 1.2)
    k.material("crystal_dull", (179, 171, 95), 0.0, 0.2, 0.25)
    # The pedestal: a dark core, three courses round it, their edges bevelled so the grooves show between them.
    k.block(0.015, 0.015, 0.0, 0.985, 0.985, 0.5, "groove", 0.0, name="core")
    for u0, u1 in ((0.0, 0.155), (0.17, 0.325), (0.34, 0.5)):
        k.block(0.0, 0.0, u0, 1.0, 1.0, u1, "pedestal", 0.03, name="course")
    k.block(0.04, 0.04, 0.5, 0.96, 0.96, 0.515, "pedestal_light", 0.01, name="top")
    for u in (0.08, 0.25, 0.42): # a thin groove round the middle of each course
        k.block(-0.003, -0.003, u - 0.005, 1.003, 1.003, u + 0.005, "groove", 0.0, name="band")
    k.bar((1.0, 1.0, 0.02), (1.0, 1.0, 0.49), 0.006, "pedestal_light", 8, name="corner_light")
    # The ring of lamps just in from the top's edge.
    n = 11
    for i in range(n):
        f = 0.1 + 0.8 * i / (n - 1)
        for e, s in ((f, 0.9), (0.9, f), (f, 0.1), (0.1, f)):
            k.ball(e, s, 0.515, 0.018, "lamp", 0.6, name="lamp")
    # The socket the crystals grow from.
    k.turned(0.47, 0.47, [(0.5, 0.40), (0.53, 0.40), (0.56, 0.36), (0.56, 0.0)], "socket", 48, name="socket")
    # The crystals: (e, s, radius, height of the column's top, length of its point, turn).
    for e, s, r, top, tip, turn in ((0.40, 0.40, 0.17, 1.12, 0.07, 10), (0.30, 0.58, 0.16, 1.10, 0.07, 25),
                                    (0.58, 0.30, 0.16, 1.10, 0.07, 5), (0.26, 0.74, 0.13, 0.98, 0.06, 15),
                                    (0.74, 0.26, 0.13, 0.98, 0.06, 40), (0.60, 0.60, 0.17, 0.96, 0.07, 30)):
        c = k.turned(e, s, [(0.5, r), (top, r), (top + tip, r * 0.35), (top + tip + 0.02, 0.0)], "crystal", 6,
                     name="crystal")
        k.spin(c, turn, e, s)
        c.data.polygons.foreach_set("use_smooth", [False] * len(c.data.polygons))
        # a bright streak down its front edge, a few sparks inside
        a = math.radians(turn + 330)
        k.bar((e + r * 0.93 * math.cos(a), s - r * 0.93 * math.sin(a), 0.56),
              (e + r * 0.93 * math.cos(a), s - r * 0.93 * math.sin(a), top - 0.02), 0.008, "crystal_bright", name="streak")
    for e, s, u in ((0.45, 0.66, 0.7), (0.27, 0.62, 0.95), (0.66, 0.35, 0.82), (0.75, 0.3, 0.62), (0.3, 0.73, 0.6)):
        k.ball(e, s, u, 0.014, "crystal_bright", name="spark")
