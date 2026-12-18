"""Large Torpedo: the small torpedo's slim pale-blue body and fins with a red warhead at the nose and a fat red
charge canister round its middle, glowing yellow-orange through a window in its front, with pale rims;
a cross of flat white fins a third of the way down and a longer cross of white tail fins."""

CX = 8.5 # the torpedo's axis


def fins(k, y0, y1, slope, foot=None):
    """Four flat white fins round the body between y0 and y1: their leading edges slope out over slope pixels."""
    r = 2.5
    for side in (-1, 1):
        a, b = CX + side * r, CX + side * (r + 3)
        pts = [(a, y0), (b, y0 + slope), (b, y1), (a, y1)]
        if foot: # the tail fins' trailing edge steps in
            pts = [(a, y0), (b, y0 + slope), (b, y1), (CX + side * (r + 1), y1), (a, y1 - foot)]
        k.shape(pts, 0.7, "fin_white", 0.2, name="fin")
    k.box(CX - 0.35, y0 + slope, CX + 0.35, y1, 2 * r + 5.4, "fin_white", 0.2, name="fin_cross")


def build(k):
    k.material("fin_white", (240, 244, 248), 0.0, 0.4, 0.2)
    k.lathe([(1.0, 0.0), (1.2, 1.4), (2.0, 2.3), (3.4, 2.8), (5.5, 3.0), (9.6, 3.0), (9.8, 0.0)], CX, "red", name="warhead")
    k.lathe([(9.4, 2.4), (9.6, 3.05), (10.4, 3.05), (10.6, 2.4)], CX, "aqua_light", name="collar")
    k.lathe([(10.0, 2.5), (43.2, 2.5), (43.6, 1.6), (44.2, 0.0)], CX, "aqua_light", name="body")
    k.lathe([(20.4, 2.6), (20.6, 4.2), (21.6, 4.2), (32.4, 4.2), (33.4, 4.2), (33.6, 2.6)], CX, "aqua", name="rims")
    k.lathe([(21.4, 4.2), (21.6, 4.5), (32.4, 4.5), (32.6, 4.2)], CX, "red", name="charge")
    k.lathe([(22.4, 0.0), (23.2, 2.0), (27.5, 2.6), (31.6, 2.0), (32.3, 0.0)], CX, "glow_orange", z=3.9, squash=0.3, name="window")
    k.lathe([(24.0, 0.0), (25.0, 1.0), (28.4, 1.3), (31.0, 1.0), (31.8, 0.0)], CX, "glow_yellow", z=4.4, squash=0.3, name="core")
    fins(k, 13.4, 19.8, 2.6)
    fins(k, 34.8, 45.2, 2.6, foot=2.0)
