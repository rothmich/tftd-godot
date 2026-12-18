"""Jet Harpoon Pod: three slim grey harpoons standing side by side, red-banded below their points, held in a pale
blue-grey canister with a yellow clamp band round its middle."""


def build(k):
    pale = k.material("pale_blue", (140, 178, 205), 0.5, 0.35)
    k.material("yellow", (255, 232, 40), 0.25, 0.3)
    k.material("olive", (130, 120, 30), 0.4, 0.45)
    k.box(5, 7.4, 12.2, 15.2, 3.6, pale, 0.6, name="canister")
    k.box(5, 7.2, 12.2, 8.4, 3.8, "steel", 0.3, name="lip")
    k.box(4.8, 9, 12.4, 11.4, 5.2, "yellow", 0.5, name="clamp")
    for x in (6.0, 8.0, 10.0):
        k.cyl(x, 2, x + 1.1, 14.6, "white" if x == 8.0 else "steel", axis="y", depth=1.1, z=1.6, verts=12, bevel=0.1,
              name="harpoon")
        k.cyl(x - 0.1, 5, x + 1.2, 6.2, "glow_red", axis="y", depth=1.3, z=1.6, verts=12, bevel=0.1, name="band")
        k.lathe([(1.4, 0.2), (2.2, 0.55)], x + 0.55, "steel", verts=12, z=1.6, name="point")
