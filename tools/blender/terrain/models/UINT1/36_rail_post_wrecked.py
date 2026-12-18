"""The corner post of the stairwell's railing, wrecked (what record 35 becomes): the square teal pillar snapped off
a quarter of a level up, its broken top jagged, a dark slot left in its east face."""
import random


def build(k):
    k.material("post", (35, 205, 179), 0.4, 0.35)
    k.material("post_dark", (12, 110, 145), 0.45, 0.4)
    k.material("post_slot", (6, 75, 142), 0.35, 0.5)
    k.material("post_break", (20, 159, 163), 0.3, 0.6)
    w = 0.19
    k.block(0.004, 0.004, 0.0, w - 0.004, w - 0.004, 0.04, "post_dark", 0.008, name="foot")
    k.block(0.006, 0.006, 0.04, w - 0.006, w - 0.006, 0.17, "post", 0.01, name="stump")
    k.block(w - 0.014, 0.07, 0.08, w - 0.002, 0.12, 0.15, "post_slot", 0.0, name="slot_e")
    k.block(0.07, w - 0.014, 0.08, 0.12, w - 0.002, 0.15, "post_dark", 0.0, name="slot_s")
    rnd = random.Random(36)
    for i in range(2): # the jagged top: torn shards still standing
        for j in range(2):
            e, s = 0.05 + i * 0.09, 0.05 + j * 0.09
            h = rnd.uniform(0.03, 0.12)
            k.prism([(e - 0.04, s - 0.04), (e + 0.04, s - 0.035), (e + 0.03, s + 0.04), (e - 0.035, s + 0.03)],
                    0.16, 0.17 + h, "post" if (i + j) % 2 else "post_break", 0.004, "shard")
