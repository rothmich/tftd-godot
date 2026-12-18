"""Phosphor Torpedo: the small torpedo's slim pale-blue body and fins with a dark sea-green phosphor warhead at the
nose and two bright lime-green bands round its middle, a cross of flat white fins a third of the way down and a longer cross of white tail fins."""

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
    k.material("phos_dark", (30, 95, 130), 0.3, 0.35, 0.1)
    k.material("phos", (130, 210, 60), 0.1, 0.35, 0.25)
    k.lathe([(1.0, 0.0), (1.2, 1.4), (2.0, 2.3), (3.4, 2.8), (5.5, 3.0), (9.6, 3.0), (9.8, 0.0)], CX, "phos_dark", name="warhead")
    k.lathe([(3.0, 0.0), (3.8, 0.7), (6.5, 0.9), (8.6, 0.0)], CX - 0.8, "phos", z=2.55, squash=0.4, name="glint")
    k.lathe([(9.4, 2.4), (9.6, 3.05), (10.4, 3.05), (10.6, 2.4)], CX, "aqua_light", name="collar")
    k.lathe([(10.0, 2.5), (43.2, 2.5), (43.6, 1.6), (44.2, 0.0)], CX, "aqua_light", name="body")
    for y in (24.0, 28.2): # the two red bands
        k.lathe([(y, 2.6), (y + 0.2, 3.4), (y + 2.2, 3.4), (y + 2.4, 2.6)], CX, "phos", name="band")
    fins(k, 13.4, 19.8, 2.6)
    fins(k, 34.8, 45.2, 2.6, foot=2.0)
