"""What is left of the alien sub's diagonal inner wall when it is blown apart: a low broken stump of teal-blue
bulkhead along the tile's diagonal, jagged chunks standing on it and torn plates and pale rim pieces fallen about."""
import random


def build(k):
    k.material("wall", (18, 143, 154), 0.45, 0.4)
    k.material("wall_light", (31, 191, 179), 0.45, 0.35)
    k.material("wall_blue", (9, 92, 143), 0.45, 0.4)
    k.material("scorch", (20, 30, 40), 0.3, 0.7)

    def P(t, n):
        return (t + n / 2, 1.0 - t + n / 2)

    def W(t0, t1, n0, n1, u0, u1, mat, bevel=0.01, name="chunk"):
        return k.prism([P(t0, n0), P(t1, n0), P(t1, n1), P(t0, n1)], u0, u1, mat, bevel, name=name)

    rnd = random.Random(18)
    W(0.0, 1.0, -0.10, 0.06, 0.0, 0.05, "wall_blue", 0.01, "stump")
    t = 0.0
    while t < 1.0: # jagged pieces of the bulkhead still standing, leaning a little
        w = rnd.uniform(0.05, 0.10)
        h = rnd.uniform(0.05, 0.11) + (0.08 if t < 0.06 or t > 0.86 else 0.0)
        o = W(t, min(1.0, t + w), -0.09, 0.05, 0.03, h, rnd.choice(("wall", "wall_blue", "wall_light")), 0.012)
        k.spin(o, rnd.uniform(-6, 6), *P(t + w / 2, 0.0))
        W(t + 0.005, min(1.0, t + w) - 0.005, -0.08, 0.04, h, h + 0.012, "wall_light", 0.004, "rim")
        t += w + rnd.uniform(0.0, 0.02)
    for i in range(14): # torn plates and bits fallen in front of it
        tt = rnd.uniform(0.04, 0.96)
        n = rnd.uniform(0.04, 0.13)
        w = rnd.uniform(0.03, 0.08)
        o = W(tt, tt + w, n, n + rnd.uniform(0.03, 0.07), 0.0, rnd.uniform(0.02, 0.06),
              rnd.choice(("wall_light", "wall", "wall_blue", "wall_light")), 0.006, "debris")
        k.spin(o, rnd.uniform(0, 90), *P(tt + w / 2, n))
    for tt in (0.2, 0.55, 0.8): # scorch on the floor
        k.prism([P(tt - 0.06, 0.05), P(tt + 0.06, 0.05), P(tt + 0.04, 0.16), P(tt - 0.04, 0.16)], 0.0, 0.003, "scorch", 0.0, name="scorch")
