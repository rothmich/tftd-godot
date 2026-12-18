"""Heavy Gauss: a big light blue cannon. A broad housing on top with a steel top edge and a white edge at its left,
three lit vents down its face, a ribbed dark blue cooler on its right; below it a pale blue tube over a thicker drum
at the left, a grey rail down the middle over a yellow-lit power cell in a brown sleeve, a ribbed dark blue
grip reaching out right and a short tapered butt at the bottom."""


def build(k):
    k.material("steel_light", (185, 200, 212), 0.5, 0.3)
    d = 7.0
    f = d / 2 + 0.05
    # the housing
    k.box(8, 3, 23.4, 23.6, d, "aqua", 1.6, name="housing")
    k.box(8.4, 3, 23, 7.6, d + 0.3, "steel_light", 0.8, name="top")
    k.box(8, 3.4, 9.4, 21, d + 0.2, "aqua_light", 0.4, name="edge")
    k.box(10, 7.8, 22, 8.8, 0.4, "aqua_dark", 0.1, z=f - 0.1, name="band")
    for x in (11.6, 15.6, 19.6):
        k.box(x - 0.6, 8.8, x + 2.6, 21.6, 0.4, "steel_dark", 0.1, z=f - 0.2, name="vent_frame")
        k.box(x, 9.2, x + 1.2, 15.4, 0.6, "glow_orange", 0.1, z=f, name="vent")
        k.box(x, 15.4, x + 1.2, 21, 0.6, "brown", 0.1, z=f, name="vent_low")
        k.box(x + 1.2, 9.2, x + 2.0, 21, 0.8, "white", 0.1, z=f, name="vent_edge")
    k.box(22.6, 7.6, 25.2, 22.4, d - 1.6, "navy", 0.3, name="cooler")
    k.slots(23, 8.2, 26, 22, 7, "aqua", depth=d - 2.4, along="y", gap=1.0, name="fin")
    k.box(8, 21.4, 26, 24, d - 0.6, "aqua", 0.8, name="lower_band")
    k.box(17, 21.8, 25.6, 23.6, 0.4, "aqua_dark", 0.1, z=(d - 0.6) / 2 + 0.02, name="band_shade")
    # the handle drum at the left
    k.cyl(5.2, 19.6, 9.8, 28.4, "aqua", axis="y", depth=4.6, verts=24, name="tube")
    k.cyl(5.0, 22.6, 10.0, 23.6, "aqua_light", axis="y", depth=4.8, verts=24, name="tube_ring")
    k.box(5.4, 27.8, 12.4, 29.6, 3.0, "white", 0.4, name="collar")
    k.cyl(2.8, 29.4, 9.8, 40.6, "aqua", axis="y", depth=6.4, verts=28, name="drum")
    for y in (31.6, 35.6):
        k.cyl(2.6, y, 10.0, y + 0.9, "aqua_light", axis="y", depth=6.8, verts=28, name="drum_ring")
    k.box(5.6, 40.2, 10.4, 41.8, 3.4, "white", 0.4, name="drum_foot")
    # the middle: rail, power cell, butt
    k.box(9.6, 23.6, 17.6, 40.6, d - 1.4, "aqua", 1.2, name="body")
    k.cyl(10.2, 28.4, 16.4, 40.4, "brown", axis="y", depth=d - 0.6, name="cell")
    k.box(13.4, 31.6, 15.2, 38.6, 0.6, "glow_yellow", 0.2, z=(d - 0.6) / 2 - 0.2, name="cell_glow")
    k.box(10.8, 31.6, 11.8, 38.6, 0.6, "gold_dark", 0.2, z=(d - 0.6) / 2 - 0.4, name="cell_shade")
    k.box(12, 23, 13.2, 41, 0.6, "steel", 0.2, z=(d - 0.6) / 2 + 0.3, name="rail")
    k.shape([(10, 40), (16.6, 40), (16.6, 42.8), (14.4, 47), (11.4, 47), (10, 43)], d - 2.4, "aqua", 1.0, name="butt")
    k.box(11.4, 41, 12.4, 45.5, 0.4, "aqua_light", 0.1, z=(d - 2.4) / 2 + 0.05, name="butt_shine")
    # the grip
    k.box(15.6, 25.2, 20.4, 28.6, 4.0, "navy", 0.5, name="grip_root")
    k.shape([(16, 28), (20.4, 28), (22.4, 29.6), (24.4, 30.6), (24.4, 38.4), (22, 38.4), (16, 35)], 4.4,
            "aqua_dark", 0.8, name="grip")
    k.slots(17.2, 29, 24, 37.6, 3, "aqua", depth=4.8, along="x", gap=0.8, name="grip_rib")
