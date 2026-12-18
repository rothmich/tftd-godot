"""The alien sub's lift: a bronze deck plate set with a big round pad that glows orange, brightest at its middle, in
concentric raised rings, a bronze rim round it and seams along the plate's edges."""


def build(k):
    k.material("deck", (112, 66, 30), 0.55, 0.45)
    k.material("lift_rim", (170, 110, 30), 0.5, 0.4, 0.1)
    k.material("lift_0", (165, 108, 30), 0.4, 0.45, 0.15)
    k.material("lift_1", (165, 108, 30), 0.3, 0.45, 0.12)
    k.material("lift_2", (180, 116, 20), 0.3, 0.45, 0.22)
    k.material("lift_3", (195, 124, 10), 0.3, 0.45, 0.32)
    k.material("lift_4", (207, 131, 0), 0.3, 0.45, 0.45)
    k.block(0.0, 0.0, -0.04, 1.0, 1.0, 0.0, "lift_0", 0.01, name="plate")
    for e0, s0, e1, s1 in ((0, 0, 1, 0.012), (0, 0, 0.012, 1)):
        k.panel(e0, s0, e1, s1, 0.0, "black", 0.003)
    k.turned(0.5, 0.5, [(0.0, 0.5), (0.012, 0.5), (0.02, 0.48), (0.02, 0.0)], "lift_rim", name="rim")
    for e, s in ((0.07, 0.07), (0.93, 0.07), (0.07, 0.93), (0.93, 0.93)): # the corner guide lamps
        k.column(e, s, 0.035, 0.0, 0.014, "lift_2", 16, 0.004, name="corner")
    for r, h, m in ((0.46, 0.024, "lift_1"), (0.36, 0.028, "lift_2"), (0.25, 0.032, "lift_3"), (0.14, 0.036, "lift_4")):
        k.turned(0.5, 0.5, [(0.0, r), (h, r), (h + 0.004, r - 0.01), (h + 0.004, 0.0)], m, name="ring")
        k.turned(0.5, 0.5, [(0.0, r + 0.006), (h + 0.002, r + 0.006), (h + 0.002, r - 0.002), (0.0, r - 0.002)], "black", name="groove")
