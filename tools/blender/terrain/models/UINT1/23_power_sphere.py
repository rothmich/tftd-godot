"""The alien sub's globe: a great sphere of blue glass, faintly lit from within, held on a glowing gold stem in a
bronze dish whose rim glows orange, a dark-blue collar where stem meets globe, and two gold brackets standing at either side,
each a rod on a gold foot, bent in at its top towards the globe."""


def build(k):
    k.material("globe", (52, 172, 214), 0.1, 0.12, 0.18)
    k.material("collar", (16, 40, 140), 0.5, 0.35)
    k.material("bronze", (158, 94, 49), 0.75, 0.35)
    k.material("bronze_dark", (110, 66, 36), 0.75, 0.4)
    k.material("gold", (240, 160, 20), 0.8, 0.28)
    k.material("glow", (235, 110, 0), 0.2, 0.4, 0.9)
    k.material("stem_glow", (207, 131, 0), 0.4, 0.35, 0.5)
    c = 0.5
    # The dish: a low bronze drum, a glowing band round its foot, a raised lip and a shallow bowl.
    k.turned(c, c, [(0.0, 0.36), (0.035, 0.37), (0.04, 0.37), (0.04, 0.0)], "glow", name="dish_foot")
    k.turned(c, c, [(0.04, 0.35), (0.09, 0.34), (0.11, 0.31), (0.11, 0.0)], "bronze", name="dish")
    k.turned(c, c, [(0.11, 0.30), (0.125, 0.29), (0.125, 0.26), (0.115, 0.22), (0.115, 0.0)], "bronze_dark", name="lip")
    k.turned(c, c, [(0.11, 0.22), (0.118, 0.21), (0.118, 0.0)], "stem_glow", name="bowl")
    for i in range(8): # bolts round the lip
        import math
        a = i * math.pi / 4 + 0.3
        k.ball(c + 0.28 * math.cos(a), c + 0.28 * math.sin(a), 0.115, 0.014, "gold", 0.6, name="bolt")
    # The stem, its collar.
    k.turned(c, c, [(0.10, 0.09), (0.14, 0.06), (0.24, 0.05), (0.27, 0.07), (0.27, 0.0)], "stem_glow", name="stem")
    k.turned(c, c, [(0.25, 0.12), (0.29, 0.13), (0.31, 0.10), (0.31, 0.0)], "collar", name="collar")
    # The globe.
    k.ball(c - 0.01, c + 0.01, 0.61, 0.385, "globe", 0.95, name="globe")
    # The brackets: gold rods on feet, bent in at their tops.
    for (fe, fs), (ie, is_) in (((0.18, 0.88), (0.27, 0.80)), ((0.88, 0.18), (0.80, 0.27))):
        k.block(fe - 0.05, fs - 0.05, 0.0, fe + 0.05, fs + 0.05, 0.06, "gold", 0.012, name="foot")
        k.block(fe - 0.035, fs - 0.035, 0.06, fe + 0.035, fs + 0.035, 0.075, "bronze", 0.006, name="foot_cap")
        k.pipe([(fe, fs, 0.06), (fe, fs, 0.55), (fe + 0.01 * (ie - fe) / abs(ie - fe), fs, 0.64), (ie, is_, 0.66)], 0.018, "gold", name="rod")
        k.ball(ie, is_, 0.66, 0.025, "gold", 1.0, name="tip")
