"""The alien sub's deck: a brown metal floor plate with a sunken dark-blue ring, inside it a slightly raised disc of
concentric grooves glowing faintly orange around a glowing hub, and seams along its edges where the plates meet."""


def build(k):
    k.material("deck", (112, 66, 30), 0.55, 0.45)
    k.material("deck_light", (132, 80, 36), 0.55, 0.4)
    k.material("deck_ring", (26, 34, 80), 0.4, 0.35)
    k.material("deck_glow", (196, 112, 30), 0.3, 0.45, 0.15)
    k.block(0.0, 0.0, -0.04, 1.0, 1.0, 0.0, "deck", 0.01, name="plate")
    for e0, s0, e1, s1 in ((0, 0, 1, 0.012), (0, 0, 0.012, 1)): # the seams on its north and west edges
        k.panel(e0, s0, e1, s1, 0.0, "black", 0.003)
    k.turned(0.5, 0.5, [(0.0, 0.42), (0.004, 0.42), (0.004, 0.0)], "deck_ring", name="ring")
    k.turned(0.5, 0.5, [(0.0, 0.36), (0.010, 0.36), (0.014, 0.33), (0.014, 0.0)], "deck_light", name="disc")
    for r in (0.29, 0.21, 0.13):
        k.turned(0.5, 0.5, [(0.0, r + 0.012), (0.0155, r + 0.012), (0.0155, r - 0.012), (0.0, r - 0.012)], "deck_glow", name="groove")
    k.turned(0.5, 0.5, [(0.0, 0.06), (0.02, 0.055), (0.03, 0.03), (0.034, 0.0)], "deck_glow", name="hub")
