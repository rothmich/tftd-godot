"""Gauss Pistol: a light blue block of a pistol. A broad housing on top, steel along its top edge and a white edge at
its left, two lit vents down its face either side of a grey rail, a dark blue side to its right; under it a narrower
body with a small yellow cell at its left, a ribbed dark blue grip reaching out right and a short butt below."""


def build(k):
    k.material("steel_light", (185, 200, 212), 0.5, 0.3)
    d = 5.0
    f = d / 2 + 0.05
    # the housing
    k.box(0, 2, 13.4, 15.6, d, "aqua", 1.2, name="housing")
    k.box(0.4, 2, 13, 5, d + 0.3, "steel_light", 0.6, name="top")
    k.box(0, 2.6, 1.2, 14, d + 0.2, "aqua_light", 0.3, name="edge")
    k.box(12.6, 3, 14.4, 14.2, d - 1.2, "aqua_dark", 0.4, name="side")
    k.box(2.6, 6, 12.6, 7.2, 0.4, "aqua_dark", 0.1, z=f - 0.1, name="band")
    for x in (5.0, 9.0): # the vents: lit slots with a pale edge
        k.box(x - 0.6, 8.2, x + 2.4, 16, 0.4, "steel_dark", 0.1, z=f - 0.2, name="vent_frame")
        k.box(x, 8.6, x + 1.0, 12.4, 0.6, "glow_orange", 0.1, z=f, name="vent")
        k.box(x, 12.4, x + 1.0, 15.4, 0.6, "brown", 0.1, z=f, name="vent_low")
        k.box(x + 1.0, 8.6, x + 1.8, 15.4, 0.8, "white", 0.1, z=f, name="vent_edge")
    k.box(7.4, 6.4, 8.6, 27.5, 0.6, "steel", 0.2, z=f + 0.1, name="rail")
    # the body under it
    k.shape([(1.6, 15), (11.4, 15), (11.4, 25), (9, 27.4), (5, 28.4), (1.6, 28.4)], d - 0.8, "aqua", 1.0, name="body")
    k.box(6, 17, 10.6, 26, 0.4, "aqua_dark", 0.2, z=(d - 0.8) / 2 + 0.02, name="body_shade")
    k.box(2, 16.6, 4.2, 17.8, 0.5, "white", 0.1, z=(d - 0.8) / 2 + 0.05, name="body_shine")
    k.cyl(1.8, 19.4, 4.4, 25.4, "brown", axis="y", depth=d - 0.2, name="cell")
    k.box(2.2, 20.8, 3.8, 24, 0.6, "glow_yellow", 0.15, z=(d - 0.2) / 2 - 0.05, name="cell_glow")
    # the grip
    k.shape([(10.2, 17.4), (12.4, 18.2), (14.2, 19.2), (16, 20.2), (16, 27.6), (13.6, 27.4), (10.2, 25.6)], 3.6,
            "aqua_dark", 0.8, name="grip")
    k.slots(11.4, 19, 15.6, 26.6, 3, "aqua", depth=4.0, along="x", gap=0.6, name="grip_rib")
    # the butt
    k.shape([(1.8, 27), (6.4, 27), (6.4, 28.6), (4.6, 31), (2, 31)], d - 1.4, "aqua", 0.8, name="butt")
    k.box(2.2, 28.4, 3.2, 30.6, 0.4, "aqua_light", 0.1, z=(d - 1.4) / 2 + 0.05, name="butt_shine")
