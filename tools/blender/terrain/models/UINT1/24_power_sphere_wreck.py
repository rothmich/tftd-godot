"""The alien sub's globe smashed: its blue glass sphere fallen in on itself, a crumpled heap of cracked plates over
the bronze dish, the mauve and pink innards it held spilling out of its broken
side, shards of glass strewn about, and the two gold brackets snapped short and bent."""
import math, random


def build(k):
    k.material("globe", (50, 160, 214), 0.1, 0.12, 0.12)
    k.material("glass_light", (143, 227, 243), 0.05, 0.1, 0.1)
    k.material("glass_dark", (15, 80, 155), 0.1, 0.15)
    k.material("flesh", (200, 130, 170), 0.0, 0.55)
    k.material("flesh_dark", (90, 88, 140), 0.0, 0.6)
    k.material("bronze", (140, 90, 46), 0.75, 0.35)
    k.material("gold", (240, 160, 20), 0.8, 0.28)
    k.material("glow", (200, 100, 0), 0.2, 0.4, 0.5)
    import bmesh
    rnd = random.Random(24)
    c = 0.5
    k.turned(c, c, [(0.0, 0.36), (0.035, 0.37), (0.04, 0.37), (0.04, 0.0)], "glow", name="dish_foot")
    k.turned(c, c, [(0.04, 0.35), (0.09, 0.34), (0.11, 0.31), (0.11, 0.0)], "bronze", name="dish")
    # The globe fallen in on itself: a crumpled heap of blue glass over the dish, its plates cracked and tilted.
    k.ball(0.44, 0.56, 0.10, 0.40, "globe", 0.36, name="heap")
    k.ball(0.56, 0.44, 0.06, 0.38, "glass_dark", 0.25, name="heap_low")
    for i in range(22):
        a = rnd.uniform(0, 2 * math.pi)
        d = rnd.uniform(0.0, 0.36)
        e, s = c - 0.04 + d * math.cos(a), c + d * math.sin(a)
        if e > s + 0.04 and rnd.random() < 0.8:
            continue # the broken side, where the innards show
        h = 0.12 + 0.13 * (1.0 - d / 0.4)
        w = rnd.uniform(0.07, 0.13)
        o = k.prism([(e - w, s - w * 0.4), (e + w * 0.3, s - w), (e + w, s + w * 0.5), (e - w * 0.2, s + w)],
                    h - 0.04, h + rnd.uniform(0.0, 0.03), rnd.choice(("globe", "glass_light", "globe", "glass_dark")), 0.0, name="plate")
        k.spin(o, rnd.uniform(0, 360), e, s)
    k.ball(0.36, 0.56, 0.20, 0.10, "glass_light", 0.5, name="gleam")
    # The innards spilling out of its broken side, to the south-east.
    for e, s, u, r, m in ((0.58, 0.46, 0.16, 0.14, "flesh_dark"), (0.62, 0.52, 0.20, 0.10, "flesh"),
                          (0.70, 0.42, 0.15, 0.09, "flesh"), (0.74, 0.56, 0.12, 0.08, "flesh_dark"),
                          (0.54, 0.38, 0.17, 0.08, "flesh"), (0.80, 0.40, 0.09, 0.07, "flesh"),
                          (0.68, 0.66, 0.10, 0.07, "flesh")):
        k.ball(e, s, u, r, m, 0.55, name="innards")
    # Shards strewn about.
    for i in range(16):
        a = rnd.uniform(0, 2 * math.pi)
        d = rnd.uniform(0.38, 0.48)
        e, s = c + d * math.cos(a), c + d * math.sin(a)
        w = rnd.uniform(0.04, 0.08)
        o = k.prism([(e - w, s), (e, s - w * 0.6), (e + w * 0.8, s + w * 0.3)], 0.0, rnd.uniform(0.015, 0.04),
                    rnd.choice(("globe", "glass_light", "glass_dark")), 0.0, name="shard")
        k.spin(o, rnd.uniform(0, 360), e, s)
    # The snapped brackets.
    for (fe, fs), (de, ds), h in (((0.18, 0.88), (0.06, 0.02), 0.28), ((0.88, 0.18), (-0.06, 0.0), 0.32)):
        k.block(fe - 0.05, fs - 0.05, 0.0, fe + 0.05, fs + 0.05, 0.06, "gold", 0.012, name="foot")
        k.pipe([(fe, fs, 0.06), (fe, fs, h), (fe + de, fs - ds, h + 0.12)], 0.018, "gold", name="rod")
