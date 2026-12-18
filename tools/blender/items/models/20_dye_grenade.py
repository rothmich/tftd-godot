"""Dye Grenade: a small grey-blue canister grenade standing upright, two wider rims round its body, a dark blue fuse
head on top with a pin ring, and a dark lever strap down its right side."""

CX = 8.3


def build(k):
    k.material("slate", (140, 165, 210), 0.2, 0.35)
    k.lathe([(5.0, 0.0), (5.2, 2.6), (12.6, 2.9), (13.2, 2.2), (13.4, 0.0)], CX, "slate", name="body")
    for y in (6.0, 10.0):
        k.lathe([(y, 2.9), (y + 0.2, 3.9), (y + 1.0, 3.9), (y + 1.2, 2.9)], CX, "slate", name="rim")
    k.lathe([(3.0, 0.0), (3.2, 1.6), (4.0, 2.0), (5.2, 2.0), (5.4, 0.0)], CX + 0.6, "navy", name="fuse")
    k.lathe([(3.4, 0.9), (3.6, 1.4), (4.4, 1.4), (4.6, 0.9)], 12.4, "navy", name="pin_ring")
    k.box(10.4, 4.6, 14.2, 5.4, 1.0, "navy", 0.2, z=0.4, name="lever_top")
    k.box(13.4, 4.6, 14.2, 11.6, 1.0, "navy", 0.2, z=0.4, name="lever")
    k.box(13.4, 4.4, 14.4, 5.4, 1.2, "black", 0.2, z=0.4, name="lever_hinge")
