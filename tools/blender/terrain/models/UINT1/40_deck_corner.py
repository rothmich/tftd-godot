"""A corner of the alien sub's deck where its hull runs on the slant: half a deck plate cut along the line from the
tile's north-west corner to its south-east, this half its south-west. Brown metal with seams along its edges, a dark
blue channel and darker bands crossing it square to the cut, and an orange glowing seam running from the tile's middle out to the south-west corner."""

HALF = "sw" # "sw": the half west of the cut (s > e); "ne": the half east of it


def _es(e, s):
    return (e, s) if HALF == "ne" else (s, e)


def build(k):
    k.material("deck", (112, 76, 50), 0.55, 0.45)
    k.material("deck_dark", (79, 59, 51), 0.55, 0.5)
    k.material("deck_ring", (40, 44, 86), 0.4, 0.4)
    k.material("deck_glow", (170, 110, 28), 0.3, 0.45, 0.3)
    corner = [_es(0.0, 0.0), _es(1.0, 0.0), _es(1.0, 1.0)]
    k.prism(corner, -0.04, 0.0, "deck", 0.008, "plate")
    # Seams: along the outer edge, and a lip along the cut.
    a, b = _es(0.0, 0.0), _es(1.0, 0.012)
    k.panel(min(a[0], b[0]), min(a[1], b[1]), max(a[0], b[0]), max(a[1], b[1]), 0.0, "black", 0.003)
    k.prism([_es(0.01, 0.0), _es(1.0, 0.99), _es(1.0, 0.975), _es(0.025, 0.0)], 0.0, 0.004, "deck_dark", 0.0, "cut_lip")
    # Bands across the plate, square to the cut: a dark blue channel a quarter of the way along, ribbed bands
    # of darker metal between.
    k.prism([_es(0.23, 0.23), _es(0.27, 0.27), _es(0.54, 0.0), _es(0.46, 0.0)], 0.0, 0.005, "deck_ring", 0.0, "channel")
    for c in (0.72, 1.5, 1.72):
        a, b = c / 2, c - 1.0
        if c < 1.0:
            pts = [_es(a - 0.03, a - 0.03), _es(a + 0.03, a + 0.03), _es(c + 0.06, 0.0), _es(c - 0.06, 0.0)]
        else:
            pts = [_es(a - 0.03, a - 0.03), _es(a + 0.03, a + 0.03), _es(1.0, b + 0.06), _es(1.0, b - 0.06)]
        k.prism(pts, 0.0, 0.004, "deck_dark", 0.0, "band")
    # The glowing seam: from the tile's middle to the outer corner, set in a dark groove.
    k.prism([_es(0.47, 0.47), _es(0.94, 0.0), _es(1.0, 0.06), _es(0.53, 0.53)], 0.0, 0.004, "deck_dark", 0.0, "groove")
    k.prism([_es(0.465, 0.465), _es(0.985, 0.0), _es(1.0, 0.015), _es(0.535, 0.535)], 0.0, 0.008, "deck_glow", 0.0,
            "glow")
    # Rivets along the outer edge.
    for i in range(1, 5):
        k.ball(*_es(i / 5 + 0.05, 0.035), 0.0, 0.012, "deck_dark", 0.5, name="rivet")
