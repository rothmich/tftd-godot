"""Sonic Pulser: an alien grenade shaped like a small saucer at the top left of the frame: a blue dome with a cyan
sheen on top, two red flanges round its waist with a dark groove between them and a glowing orange stud at the front,
and a little blue cap underneath."""


def build(k):
    k.material("blue_mid", (28, 80, 190), 0.3, 0.32)
    k.material("cyan", (30, 220, 245), 0.1, 0.25, 0.35)
    k.material("rim_red", (215, 26, 20), 0.2, 0.35)
    k.material("red_dark", (110, 8, 8), 0.2, 0.45)
    cx = 8.8
    k.lathe([(3.6, 0.0), (3.7, 1.6), (4.4, 3.0), (5.6, 3.9), (6.6, 4.2)], cx - 0.7, "cyan", squash=0.8, name="dome_lit")
    k.lathe([(3.6, 0.0), (3.7, 1.6), (4.4, 3.0), (5.6, 3.9), (6.6, 4.2)], cx + 0.2, "blue_mid", squash=0.8, z=0.3, name="dome")
    k.lathe([(6.0, 0.0), (6.0, 5.4), (6.4, 5.8), (7.6, 5.8), (7.8, 4.6), (8.2, 4.6), (8.2, 5.6), (9.2, 5.6),
             (10.2, 4.8), (10.6, 3.4), (10.6, 0.0)], cx, "rim_red", squash=0.8, name="flanges")
    k.lathe([(7.6, 4.7), (8.3, 4.7)], cx, "red_dark", squash=0.8, name="groove")
    k.lathe([(10.4, 0.0), (10.4, 2.6), (11.3, 2.2), (11.7, 1.0), (11.8, 0.0)], cx, "blue_mid", squash=0.8, name="cap")
    k.sphere(7.2, 4.6, 0.5, "white", z=2.4, squash=0.6, name="gleam")
    k.sphere(7.6, 10.9, 0.7, "cyan", z=1.5, squash=0.6, name="cap_sheen")
    k.sphere(7.6, 6.9, 0.7, "glow_orange", z=4.4, squash=0.6, name="stud")
    k.sphere(7.6, 8.9, 0.7, "glow_orange", z=4.6, squash=0.6, name="stud2")
