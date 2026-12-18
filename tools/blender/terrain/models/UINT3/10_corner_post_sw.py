"""A slim teal post at the tile's south-west corner, where the sub's inside walls meet: a square pillar with bevelled
edges, a dark seam ring at its foot and its head, a dark strip down its face."""


def build(k):
    k.material("post", (23, 175, 171), 0.45, 0.35)
    k.material("post_dark", (6, 75, 142), 0.45, 0.4)
    k.material("seam", (6, 50, 110), 0.3, 0.5)
    e0, s0, e1, s1, top = 0.0, 0.935, 0.065, 1.0, 0.9
    k.block(e0, s0, 0.0, e1, s1, top, "post", 0.012, name="post")
    for u in (0.04, top - 0.05):
        k.block(e0, s0 - 0.004, u, e1 + 0.004, s1, u + 0.012, "seam", 0.0, name="seam")
    k.block(e1, s0 + 0.02, 0.1, e1 + 0.003, s1 - 0.02, top - 0.1, "post_dark", 0.0, name="strip_e")
