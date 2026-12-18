"""Dart Pod: two slim darts, red-banded below their points with a dark gap between them, held in a small pale
blue-grey canister with a yellow clamp band round its middle and a dark red cap at its foot."""


def build(k):
    pale = k.material("pale_blue", (140, 178, 205), 0.5, 0.35)
    k.material("yellow", (255, 232, 40), 0.25, 0.3)
    k.material("olive", (130, 120, 30), 0.4, 0.45)
    k.material("maroon", (120, 10, 10), 0.2, 0.4)
    k.box(6, 7.2, 11, 15.2, 3.2, pale, 0.6, name="canister")
    k.box(6, 7.0, 11, 8.2, 3.4, "steel", 0.3, name="lip")
    k.box(5.8, 9, 11.2, 11.4, 4.8, "yellow", 0.5, name="clamp")
    k.box(7.9, 1.6, 9.3, 8.6, 1.0, "black", 0.2, z=1.3, name="gap")
    k.cyl(7.6, 15, 9.4, 16.4, "red", axis="y", depth=2.0, z=0.8, name="foot")
    for x in (7.0, 9.2):
        k.cyl(x, 2, x + 1.0, 14.6, "steel", axis="y", depth=1.0, z=1.5, verts=12, bevel=0.1, name="dart")
        k.cyl(x - 0.1, 5, x + 1.1, 6.2, "glow_red", axis="y", depth=1.2, z=1.5, verts=12, bevel=0.1, name="band")
        k.lathe([(1.4, 0.2), (2.2, 0.55)], x + 0.5, "steel", verts=12, z=1.5, name="point")
