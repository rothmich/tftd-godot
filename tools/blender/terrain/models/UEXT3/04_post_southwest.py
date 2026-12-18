"""A slim sea-green post standing in the south-west corner of the tile, at the alien sub's hull: square, capped,
with four rows of small dark-blue slots up its sides."""


def post(k, e0, s0):
    """A square sea-green post a fifth of a tile across, its north-west corner at (e0, s0)."""
    w = 0.19
    k.block(e0, s0, 0.0, e0 + w, s0 + w, 0.96, "post", 0.014, "post")
    k.block(e0 - 0.008, s0 - 0.008, 0.9, e0 + w + 0.008, s0 + w + 0.008, 0.965, "post_light", 0.012, "cap")
    k.block(e0 - 0.008, s0 - 0.008, 0.0, e0 + w + 0.008, s0 + w + 0.008, 0.05, "post_light", 0.01, "foot")
    m, h = 0.035, 0.035 # the four rows of slots, on all four faces
    for u in (0.81, 0.65, 0.48, 0.31):
        c = 0.5 * w
        k.block(e0 + c - m, s0 - 0.004, u - h, e0 + c + m, s0 + w + 0.004, u + h, "slot", 0.0, "slot")
        k.block(e0 - 0.004, s0 + c - m, u - h, e0 + w + 0.004, s0 + c + m, u + h, "slot", 0.0, "slot")


def materials(k):
    k.material("post", (40, 224, 186), 0.3, 0.35)
    k.material("post_light", (90, 250, 200), 0.3, 0.3)
    k.material("slot", (4, 40, 120), 0.2, 0.2, 0.3)


def build(k):
    materials(k)
    post(k, 0.0, 0.81)
