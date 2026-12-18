"""The alien sub's deck, cut on the slant: the north-west half of a tile (where a wall runs corner to corner), a brown
metal plate with a raised lip along its slanted edge, a dark blue groove inside the lip, and an orange lamp set in the
lip at its middle and another in the corner."""


def build(k):
    k.material("deck", (112, 66, 30), 0.55, 0.45)
    k.material("deck_light", (132, 80, 36), 0.55, 0.4)
    k.material("deck_ring", (26, 34, 80), 0.4, 0.35)
    k.material("deck_glow", (210, 118, 30), 0.3, 0.45, 0.4)
    k.prism([(0.0, 0.0), (1.0, 0.0), (0.0, 1.0)], -0.04, 0.0, "deck", 0.01, name="plate")
    k.panel(0.0, 0.0, 1.0, 0.012, 0.0, "black", 0.003)
    k.panel(0.0, 0.0, 0.012, 1.0, 0.0, "black", 0.003)
    # the lip along the slanted edge, and the groove inside it
    k.prism([(1.0, 0.0), (0.0, 1.0), (0.0, 0.9), (0.9, 0.0)], 0.0, 0.02, "deck_light", 0.006, name="lip")
    k.prism([(0.86, 0.0), (0.0, 0.86), (0.0, 0.81), (0.81, 0.0)], 0.0, 0.004, "deck_ring", 0.0, name="groove")
    k.prism([(0.7, 0.0), (0.0, 0.7), (0.0, 0.66), (0.66, 0.0)], 0.0, 0.004, "deck_ring", 0.0, name="groove_inner")
    # the lamps
    k.turned(0.45, 0.45, [(0.0, 0.05), (0.022, 0.046), (0.032, 0.025), (0.036, 0.0)], "deck_glow", name="lamp")
    k.turned(0.06, 0.06, [(0.0, 0.03), (0.016, 0.026), (0.022, 0.0)], "deck_glow", name="lamp_corner")
