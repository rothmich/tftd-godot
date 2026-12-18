"""Gauss Pistol Clip: a slim pale blue-grey magazine standing upright on a wider foot plate, a column of glowing
orange cells showing down its face through a slot."""


def cells(k, x0, x1, ys, z, h=1.0):
    for y in ys:
        k.box(x0, y, x1, y + h, 0.5, "glow_orange", 0.1, z=z, name="cell")


def build(k):
    pale = k.material("clip_steel", (160, 188, 206), 0.5, 0.35)
    k.material("clip_dark", (90, 70, 60), 0.3, 0.5)
    d = 3.0
    f = d / 2 + 0.05
    k.box(7, 5, 10.2, 13, d, pale, 0.5, name="body")
    k.box(7.9, 5.8, 9.3, 12.4, 0.4, "clip_dark", 0.1, z=f - 0.1, name="slot")
    cells(k, 8.0, 9.2, (6.6, 8.6, 10.6), f + 0.1, 1.0)
    k.box(6, 12.4, 11.2, 14, d + 0.8, pale, 0.4, name="foot")
    k.box(6, 12.4, 7, 13.4, d + 0.9, "white", 0.2, name="foot_shine")
