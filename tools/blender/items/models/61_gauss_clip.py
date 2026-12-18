"""Gauss Rifle Clip: a pale blue-grey magazine of two steps, a taller block on the right and a lower one on the
left, each with a column of glowing orange cells down its face, standing on a wide foot plate."""


def cells(k, x0, x1, ys, z, h=1.0):
    for y in ys:
        k.box(x0, y, x1, y + h, 0.5, "glow_orange", 0.1, z=z, name="cell")


def build(k):
    pale = k.material("clip_steel", (160, 188, 206), 0.5, 0.35)
    k.material("clip_dark", (90, 70, 60), 0.3, 0.5)
    d = 3.6
    f = d / 2 + 0.05
    k.box(7.4, 3, 12, 13, d, pale, 0.5, name="tall")
    k.box(4.8, 5, 8, 13, d - 0.4, pale, 0.5, name="low")
    k.box(7.4, 3, 8.4, 5, d + 0.1, "white", 0.2, name="shine")
    k.box(9, 4.6, 11.2, 12.2, 0.4, "clip_dark", 0.1, z=f - 0.1, name="slot")
    cells(k, 9.1, 11.1, (5.4, 7.4, 9.4, 11.0), f + 0.1, 1.0)
    k.box(5.8, 6, 7, 12.2, 0.4, "clip_dark", 0.1, z=(d - 0.4) / 2 - 0.05, name="slot")
    cells(k, 5.9, 6.9, (7.0, 9.0, 11.0), (d - 0.4) / 2 + 0.15, 1.0)
    k.box(4, 12, 12, 14, d + 0.6, pale, 0.4, name="foot")
    k.box(4, 12, 5, 13, d + 0.7, "white", 0.2, name="foot_shine")
