"""Steps in the alien sub: a flight of five broad steps filling the tile, climbing to the north, of pale blue-white
metal mottled like frost, each tread with a raised pale nosing and grip ribs, and the flight's east side a
fluted panel of dark-blue and cyan uprights."""
import random


def build(k):
    k.material("step", (205, 245, 252), 0.2, 0.35)
    k.material("step_pale", (240, 252, 255), 0.15, 0.3)
    k.material("step_mid", (150, 228, 245), 0.25, 0.35)
    k.material("step_dark", (38, 140, 178), 0.45, 0.4)
    k.material("side", (12, 110, 145), 0.45, 0.4)
    k.material("side_navy", (23, 60, 150), 0.45, 0.45)
    rnd = random.Random(27)
    n = 5
    for i in range(n):
        s1 = 1.0 - i / n
        s0 = s1 - 1.0 / n
        u = 0.11 + i * 0.1025
        k.block(0.0, 0.0, 0.0 if i == 0 else u - 0.1025, 1.0, s1, u, "step", 0.01, name="step")
        k.block(0.005, s1 - 0.035, u, 0.995, s1 - 0.005, u + 0.012, "step_pale", 0.006, name="nosing")
        k.block(0.0, s1 - 0.004, u - 0.09, 1.0, s1 + 0.002, u - 0.01, "step_mid", 0.0, name="riser")
        # Frost mottling on the tread: pale and mid patches.
        for j in range(9):
            e = rnd.uniform(0.04, 0.9)
            s = rnd.uniform(s0 + 0.03, s1 - 0.07)
            w = rnd.uniform(0.04, 0.12)
            k.panel(e, s, min(0.98, e + w), min(s1 - 0.04, s + rnd.uniform(0.03, 0.08)), u,
                    rnd.choice(("step_pale", "step_mid", "step_pale")), 0.002 + 0.0007 * j)
        for t in (0.25, 0.5, 0.75): # grip ribs
            k.block(t - 0.008, s0 + 0.03, u, t + 0.008, s1 - 0.05, u + 0.01, "step_mid", 0.0, name="rib")
    # The east side's fluted panel.
    top = lambda s: 0.11 + min(n - 1, int((1.0 - s) * n)) * 0.1025
    for j in range(12):
        s0, s1 = j / 12, (j + 1) / 12
        h = min(top(s0 + 0.001), top(s1 - 0.001)) - 0.02
        k.block(0.995, s0 + 0.008, 0.01, 1.01, s1 - 0.008, h, "side_navy" if j % 2 else "side", 0.004, name="flute")
