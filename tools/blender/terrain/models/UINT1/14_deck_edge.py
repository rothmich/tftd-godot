"""The alien sub's deck, its south-east half only: a brown metal plate cut along the tile's diagonal (it lies in front
of a diagonal wall), a bronze kerb along the cut edge, sunken darker plates with seams, and small orange glows."""


def build(k):
    k.material("deck", (112, 66, 30), 0.55, 0.45)
    k.material("deck_dark", (84, 54, 34), 0.55, 0.5)
    k.material("deck_light", (140, 90, 40), 0.6, 0.4)
    k.material("deck_glow", (207, 131, 0), 0.3, 0.45, 0.6)
    k.prism([(1.0, 0.0), (1.0, 1.0), (0.0, 1.0)], -0.04, 0.0, "deck", 0.01, name="plate")
    # The kerb along the diagonal cut: a low bevelled rail, a glowing slot along its top.
    k.prism([(0.0, 1.0), (0.04, 1.0), (1.0, 0.04), (1.0, 0.0)], 0.0, 0.03, "deck_light", 0.01, name="kerb")
    k.prism([(0.04, 0.98), (0.06, 0.98), (0.98, 0.06), (0.98, 0.04)], 0.03, 0.034, "deck_glow", 0.0, name="slot")
    # Sunken darker plates, set off by seams.
    for e0, s0, w in ((0.30, 0.78, 0.17), (0.55, 0.55, 0.17), (0.78, 0.30, 0.17), (0.56, 0.80, 0.16), (0.80, 0.56, 0.16)):
        k.block(e0, s0, -0.004, e0 + w, s0 + w, 0.002, "deck_dark", 0.004, name="inset")
        k.panel(e0 - 0.01, s0 - 0.01, e0 + w + 0.01, s0, 0.0, "black", 0.003)
        k.panel(e0 - 0.01, s0, e0, s0 + w + 0.01, 0.0, "black", 0.003)
    for e, s in ((0.47, 0.75), (0.75, 0.47), (0.86, 0.86)): # rivet lights
        k.column(e, s, 0.018, 0.0, 0.012, "deck_glow", 16, 0.0, name="light")
