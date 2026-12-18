"""Gauss Rifle: a light blue block of a rifle, two lit vents down its side, a finned cooler at its top, a yellow
power cell ahead of the stock and the grip under it."""


def build(k):
    d = 6.0 # thickness of the body
    f = d / 2 + 0.05 # just in front of its face
    k.box(0, 2, 12.5, 4.6, 7.0, "steel", 0.5, name="muzzle")
    k.box(0.4, 4, 12, 24, d, "aqua", 1.6, name="body")
    k.cyl(0, 3, 2.2, 26, "aqua_light", axis="y", depth=d + 0.6, name="rail")
    k.box(3.6, 6.4, 12, 7.6, d + 0.3, "aqua_dark", 0.2, name="band")
    for x in (5.0, 9.0): # the vents: lit slots with a pale edge
        k.box(x, 8, x + 1.2, 19.5, 0.6, "glow_orange", 0.1, z=f, name="vent")
        k.box(x + 1.2, 8, x + 2.0, 19.5, 0.8, "white", 0.1, z=f, name="vent_edge")
        k.box(x - 0.6, 7.6, x + 2.4, 20.2, 0.4, "steel_dark", 0.1, z=f - 0.2, name="vent_frame")
    k.box(12, 7.6, 14.2, 21.4, 4.4, "navy", 0.3, name="cooler")
    k.slots(12, 8, 15.4, 21, 7, "aqua_light", depth=3.6, along="y", gap=0.9, name="fin")
    k.shape([(0.4, 23.5), (10.2, 23.5), (10.2, 28), (4, 28), (1.2, 27.2)], d, "aqua", 1.2, name="waist")
    k.box(7.8, 21, 9.2, 25.4, 0.6, "navy", 0.1, z=f, name="mark")
    k.box(4, 26.2, 9.4, 27.6, d + 0.4, "white", 0.2, name="guard")
    k.box(4, 27, 10.2, 42.5, d - 0.6, "aqua", 1.4, name="stock")
    k.box(7, 33, 8.2, 40.5, 0.5, "aqua_light", 0.1, z=(d - 0.6) / 2 + 0.05, name="stock_shine")
    k.shape([(10, 29.8), (13, 30.8), (16, 32.4), (16, 38.6), (13.4, 38.2), (10, 36.4)], 4.0, "aqua_dark", 1.0, name="grip")
    k.cyl(1.4, 28.6, 4.6, 38.6, "brown", axis="y", depth=4.6, name="cell")
    k.box(1.9, 32.4, 4.1, 36.6, 0.6, "glow_yellow", 0.15, z=2.3, name="cell_glow")
    k.shape([(2, 38.2), (8.2, 38.2), (8.2, 42), (6.2, 45.2), (2, 45.2)], d - 0.8, "aqua", 1.2, name="butt")
