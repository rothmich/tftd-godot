"""The alien sub's deck, panelled: a brown metal floor plate laid with darker sunken plates in a cross, seams round
them, and small orange lamps let into the deck along its south edges and at its corners."""


def build(k):
    k.material("deck", (140, 94, 44), 0.5, 0.45)
    k.material("deck_dark", (108, 74, 48), 0.5, 0.5)
    k.material("deck_glow", (207, 131, 0), 0.3, 0.45, 0.6)
    k.block(0.0, 0.0, -0.04, 1.0, 1.0, 0.0, "deck", 0.01, name="plate")
    for e0, s0, e1, s1 in ((0, 0, 1, 0.012), (0, 0, 0.012, 1)):
        k.panel(e0, s0, e1, s1, 0.0, "black", 0.003)
    for e0, s0, e1, s1 in ((0.10, 0.10, 0.42, 0.42), (0.58, 0.10, 0.90, 0.42), (0.10, 0.58, 0.42, 0.90),
                           (0.58, 0.58, 0.90, 0.90)):
        k.block(e0, s0, -0.006, e1, s1, 0.004, "deck_dark", 0.004, name="inset")
        k.panel(e0 - 0.012, s0 - 0.012, e1 + 0.012, s0, 0.0, "black", 0.002)
        k.panel(e0 - 0.012, s0, e0, s1 + 0.012, 0.0, "black", 0.002)
    k.block(0.47, 0.47, 0.0, 0.53, 0.53, 0.012, "deck", 0.005, name="boss")
    for e, s in ((0.04, 0.96), (0.96, 0.04), (0.80, 0.97), (0.70, 0.97), (0.97, 0.80), (0.97, 0.70), (0.94, 0.94)):
        k.block(e - 0.03, s - 0.02, -0.002, e + 0.03, s + 0.02, 0.008, "deck_glow", 0.004, name="lamp")
