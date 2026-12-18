"""Particle Disturbance Grenade: a flat red puck-shaped grenade, a rounded red dome on top, two pale silver-blue
flanges standing out round its middle and its foot with red between them."""

CX = 8.2


def build(k):
    k.material("pd_red", (210, 24, 20), 0.3, 0.3)
    k.material("flange", (210, 215, 235), 0.6, 0.3)
    k.lathe([(3.9, 0.0), (4.1, 2.0), (4.7, 3.2), (5.6, 3.8), (11.0, 3.8), (11.2, 0.0)], CX, "pd_red", squash=0.8,
            name="body")
    for y in (6.0, 9.8):
        k.lathe([(y, 3.8), (y + 0.15, 4.9), (y + 1.05, 4.9), (y + 1.2, 3.8)], CX, "flange", squash=0.8, name="flange")
