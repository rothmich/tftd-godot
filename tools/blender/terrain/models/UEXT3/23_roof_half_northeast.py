"""The alien sub's hull, on its roof, the north-east half of a tile (cut from its north-west to its south-east
corner): a pale cyan metal plate, along its north edge a raised gold beam with a dark-blue groove inside."""


def roof_materials(k):
    k.material("hull", (120, 196, 204), 0.45, 0.35)
    k.material("beam", (244, 172, 24), 0.7, 0.3)
    k.material("groove", (20, 40, 120), 0.3, 0.4)


def rivets(k, a, b, n, u=0.025, r=0.012):
    """n rivets on a beam's top, evenly between plan points a and b (not at the ends)."""
    for i in range(1, n + 1):
        t = i / (n + 1)
        k.ball(a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, u, r, "beam", 0.6, name="rivet")


def build(k):
    roof_materials(k)
    w, g = 0.16, 0.05
    k.prism([(0, 0), (1, 0), (1, 1)], -0.04, 0.0, "hull", 0.01, "plate")
    k.prism([(0, 0), (1, 0), (1, w), (w, w)], 0.0, 0.025, "beam", 0.012, "beam_north")
    k.prism([(w, w), (1, w), (1, w + g), (w + g, w + g)], 0.0, 0.004, "groove", 0.0, "groove_north")
    rivets(k, (w / 2, w / 2), (1.0, w / 2), 4)
