"""Heavy Gauss Clip: a broad pale blue-grey magazine with a raised block on top, three columns of glowing orange
cells down its face (the middle one the tallest), standing on a wide foot plate."""


def cells(k, x0, x1, ys, z, h=1.0):
    for y in ys:
        k.box(x0, y, x1, y + h, 0.5, "glow_orange", 0.1, z=z, name="cell")


def build(k):
    pale = k.material("clip_steel", (160, 188, 206), 0.5, 0.35)
    k.material("clip_dark", (90, 70, 60), 0.3, 0.5)
    d = 4.0
    f = d / 2 + 0.05
    k.box(5, 2.8, 11, 5.4, d - 0.6, pale, 0.5, name="top")
    k.box(5, 2.8, 6.2, 4, d - 0.5, "white", 0.2, name="shine")
    k.box(3, 5, 13, 13, d, pale, 0.6, name="body")
    k.box(7.2, 4.6, 9.0, 12.2, 0.4, "clip_dark", 0.1, z=f - 0.1, name="slot")
    cells(k, 7.3, 8.9, (5.2, 7.2, 9.2, 11.0), f + 0.1)
    for x in (3.9, 10.9):
        k.box(x, 6.4, x + 1.2, 12.2, 0.4, "clip_dark", 0.1, z=f - 0.1, name="slot")
        cells(k, x + 0.1, x + 1.1, (7.0, 9.0, 11.0), f + 0.1)
    k.box(2, 12, 14, 14, d + 0.6, pale, 0.4, name="foot")
    k.box(2, 12, 3, 13, d + 0.7, "white", 0.2, name="foot_shine")
