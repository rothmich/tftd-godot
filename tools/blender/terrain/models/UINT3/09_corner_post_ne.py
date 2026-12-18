"""A slim teal post at the tile's north-east corner, where the sub's inside walls meet: a square pillar with bevelled
edges, a dark seam ring at its foot and its head, a light strip down its face."""


def build(k):
    k.material("post", (39, 207, 179), 0.45, 0.35)
    k.material("post_dark", (18, 143, 154), 0.45, 0.4)
    k.material("seam", (6, 50, 110), 0.3, 0.5)
    e0, s0, e1, s1, top = 0.935, 0.0, 1.0, 0.065, 0.9
    k.block(e0, s0, 0.0, e1, s1, top, "post", 0.012, name="post")
    for u in (0.04, top - 0.05):
        k.block(e0 - 0.004, s0, u, e1, s1 + 0.004, u + 0.012, "seam", 0.0, name="seam")
    k.block(e0 - 0.003, s0 + 0.02, 0.1, e0, s1 - 0.02, top - 0.1, "post_dark", 0.0, name="strip_w")
    k.block(e0 + 0.02, s1, 0.1, e1 - 0.02, s1 + 0.003, top - 0.1, "post_dark", 0.0, name="strip_s")
