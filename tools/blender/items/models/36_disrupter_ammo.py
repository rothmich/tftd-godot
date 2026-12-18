"""Disrupter Ammo: three alien pulse charges stacked one above another at the top left of the frame. Each is a short
cylinder lying across, cyan with a white gleam at its left end turning deep blue at its right, threaded through a red
collar that shows above and below it."""


def build(k):
    k.material("cyan", (30, 220, 245), 0.2, 0.25)
    k.material("blue_mid", (28, 80, 190), 0.3, 0.32)
    k.material("rim_red", (210, 24, 18), 0.2, 0.35)
    k.material("red_dark", (120, 8, 8), 0.2, 0.45)
    for y in (5.4, 10.9, 16.4):
        k.cyl(4.2, y - 0.3, 11.6, y + 5.0, "rim_red", axis="x", depth=4.6, z=-0.2, name="collar")
        k.box(4.6, y + 3.8, 11.2, y + 5.1, 3.6, "red_dark", 0.3, z=0.4, name="collar_shade")
        k.cyl(2.0, y + 0.9, 8.4, y + 4.0, "cyan", axis="x", depth=3.4, z=0.8, name="charge_head")
        k.cyl(8.0, y + 0.9, 13.2, y + 4.0, "blue_mid", axis="x", depth=3.4, z=0.8, name="charge_tail")
        k.sphere(4.6, y + 1.9, 0.8, "white", z=2.1, squash=0.5, name="gleam")
