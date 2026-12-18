"""The alien sub's hatch in its hull: a gold plate sloping down all round into a big round lens of dark-blue glass
set in a navy bezel, lit from below so cyan light shows through it in two bright bands."""
import math


def build(k):
    k.material("pad_gold", (236, 156, 10), 0.55, 0.38)
    k.material("pad_bronze", (150, 100, 36), 0.55, 0.45)
    k.material("bezel", (6, 34, 100), 0.45, 0.35)
    k.material("lens_dark", (2, 8, 30), 0.1, 0.08)
    k.material("lens_blue", (8, 60, 160), 0.1, 0.1, 0.4)
    k.material("lens_glow", (80, 210, 240), 0.0, 0.15, 2.0)
    k.block(0.0, 0.0, -0.04, 1.0, 1.0, 0.0, "pad_gold", 0.01, name="plate")
    # the plate dishes down into the lens: a bronze collar, then the navy bezel
    k.turned(0.5, 0.5, [(-0.02, 0.50), (0.004, 0.50), (0.004, 0.47), (-0.01, 0.44), (-0.02, 0.44)], "pad_bronze", name="collar")
    k.turned(0.5, 0.5, [(-0.02, 0.44), (0.012, 0.44), (0.016, 0.43), (0.012, 0.40), (-0.01, 0.39), (-0.02, 0.39)], "bezel", name="bezel")
    # the lens: dark glass, bluer to the east, the light showing through it in two bands running east and west
    k.turned(0.5, 0.5, [(-0.02, 0.39), (-0.004, 0.39), (0.0, 0.3), (0.004, 0.0)], "lens_dark", name="lens")
    half = [(0.5 + 0.37 * math.cos(a), 0.5 + 0.37 * math.sin(a)) for a in [math.radians(x) for x in range(-80, 81, 10)]]
    k.prism(half, 0.0, 0.006, "lens_blue", 0.0, "lens_east")
    for s0, s1 in ((0.25, 0.37), (0.63, 0.75)):
        pts = []
        for s in (s0, s1):
            w = math.sqrt(max(0.0, 0.36 ** 2 - (s - 0.5) ** 2))
            pts += [(0.5 - w, s), (0.5 + w, s)]
        pts = [pts[0], pts[1], pts[3], pts[2]]
        k.prism(pts, 0.0, 0.009, "lens_glow", 0.0, "band")
    for i in range(8): # bolts round the bezel
        a = 2 * math.pi * i / 8 + 0.4
        k.ball(0.5 + 0.465 * math.cos(a), 0.5 + 0.465 * math.sin(a), 0.004, 0.012, "pad_gold", 0.6, "bolt")
