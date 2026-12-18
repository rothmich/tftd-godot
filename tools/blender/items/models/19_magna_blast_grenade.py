"""Magna Blast Grenade: a squat pearly-white grenade, a round body shaded blue-grey toward the bottom right, a flat
cap on top over a dark seam, a pale lever running down its right side, and a dark blue fuse socket on its face."""

CX = 9.0


def build(k):
    k.material("pearl", (232, 232, 244), 0.15, 0.3)
    k.material("lilac", (170, 170, 210), 0.3, 0.35)
    k.lathe([(6.6, 0.0), (6.8, 2.8), (7.4, 3.7), (8.6, 4.2), (10.6, 4.3), (12.4, 3.9), (13.8, 3.0), (14.6, 1.8),
             (14.9, 0.0)], CX, "pearl", name="body")
    k.lathe([(6.2, 0.0), (6.3, 3.0), (7.0, 3.0), (7.1, 0.0)], CX, "navy", name="seam")
    k.lathe([(4.8, 0.0), (5.0, 3.9), (5.4, 4.3), (6.2, 4.3), (6.4, 0.0)], CX + 0.6, "pearl", squash=0.8, name="cap")
    k.shape([(12.6, 5.6), (14.2, 5.6), (14.4, 7.0), (14.2, 12.4), (13.2, 12.4), (13.2, 7.0)], 1.2, "lilac", 0.3,
            z=0.6, name="lever")
    k.lathe([(8.6, 0.0), (8.7, 1.1), (10.6, 1.1), (10.7, 0.0)], 11.4, "navy", z=3.0, squash=0.6, name="socket")
