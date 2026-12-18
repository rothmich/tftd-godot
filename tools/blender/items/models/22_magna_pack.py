"""Magna-Pack Explosive: two squat yellow drums side by side, a big one on the left with blue bands round its top and
foot and a ring of red lamps round its middle, and a smaller one on the right under a sloping pale-cyan detonator
cover with a green window; a yellow lead runs between them."""


def build(k):
    k.material("yellow", (255, 228, 30), 0.3, 0.3)
    k.material("cover", (180, 235, 250), 0.2, 0.25)
    k.material("lime", (140, 210, 70), 0.1, 0.35, 0.15)
    cx, r = 8.5, 7.2
    k.lathe([(1.0, 0.0), (1.2, 5.8), (1.8, r), (14.2, r), (14.8, 5.8), (15.0, 0.0)], cx, "yellow", squash=0.7, name="drum")
    for y0, y1 in ((2.6, 4.0), (11.0, 13.0)):
        k.lathe([(y0, r), (y0 + 0.15, r + 0.25), (y1 - 0.15, r + 0.25), (y1, r)], cx, "aqua", squash=0.7, name="drum_band")
    import math
    for x in (2.2, 5.0, 8.0, 11.0, 13.8): # red lamps round the middle, set into the front of the drum
        zz = math.sqrt(max(r * r - (x - cx) ** 2, 0.0)) * 0.7
        k.box(x - 0.6, 6.8, x + 0.6, 8.2, 0.6, "glow_red", 0.15, z=zz, name="lamp")
    for x in (3.6, 12.5):
        zz = math.sqrt(max(r * r - (x - cx) ** 2, 0.0)) * 0.7
        k.box(x - 0.4, 6.8, x + 0.4, 8.2, 0.6, "navy", 0.1, z=zz, name="stud")
    cx2, r2 = 23.6, 6.4
    k.lathe([(8.4, 0.0), (8.6, 5.4), (9.2, r2), (14.4, r2), (15.0, 5.0), (15.2, 0.0)], cx2, "yellow", squash=0.7, name="drum2")
    k.lathe([(11.0, r2), (11.15, r2 + 0.25), (13.4, r2 + 0.25), (13.6, r2)], cx2, "aqua", squash=0.7, name="drum2_band")
    k.shape([(18.0, 1.4), (23.6, 1.4), (29.8, 6.0), (30.2, 7.6), (18.0, 7.6)], 6.0, "cover", 0.6, name="cover")
    k.shape([(21.0, 2.8), (24.0, 2.8), (27.2, 5.4), (21.6, 5.4)], 0.4, "lime", 0.1, z=3.05, name="window")
    k.box(17.6, 7.4, 30.0, 8.6, 5.0, "aqua_dark", 0.3, name="cover_rim")
    k.cyl(14.0, 4.0, 19.0, 5.0, "yellow", axis="x", depth=1.0, z=1.0, name="lead")
