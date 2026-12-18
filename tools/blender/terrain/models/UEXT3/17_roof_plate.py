"""The alien sub's hull, on its roof: a pale cyan metal plate, and along its north and west edges a raised gold beam
with a dark-blue groove on its inner side. Side by side the beams make the gold grid over the hull."""


def build(k):
    k.material("hull", (120, 196, 204), 0.45, 0.35)
    k.material("beam", (244, 172, 24), 0.7, 0.3)
    k.material("groove", (20, 40, 120), 0.3, 0.4)
    k.block(0.0, 0.0, -0.04, 1.0, 1.0, 0.0, "hull", 0.01, name="plate")
    w = 0.16
    k.block(0.0, 0.0, 0.0, 1.0, w, 0.025, "beam", 0.012, name="beam_north")
    k.block(0.0, w, 0.0, w, 1.0, 0.025, "beam", 0.012, name="beam_west")
    k.block(w, w, 0.0, 1.0, w + 0.025, 0.004, "groove", 0.0, name="groove_north")
    k.block(w, w, 0.0, w + 0.025, 1.0, 0.004, "groove", 0.0, name="groove_west")
    for i in range(1, 5): # rivets along the beams
        f = i / 5
        k.ball(f, w / 2, 0.025, 0.012, "beam", 0.6, name="rivet")
        k.ball(w / 2, f, 0.025, 0.012, "beam", 0.6, name="rivet")
