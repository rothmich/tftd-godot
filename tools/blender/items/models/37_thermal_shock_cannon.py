"""Thermal Shock Cannon: two blue alien globes one above the other, each with a bright cyan sheen down its left and
thin orange rims top and bottom, joined by grey pipework: a crossbar under the upper globe, a short pale barrel dropping
into the lower globe, and an angled grey grip reaching out to the upper right."""


def globe(k, cx, cy, r, squash, name):
    """A blue globe lit cyan down its left: a cyan ball with a blue one a little to its right and in front."""
    k.sphere(cx - 0.9, cy, r * 0.97, "cyan", squash=squash, name=name + "_lit")
    k.sphere(cx - 0.2, cy, r * 0.985, "teal", z=0.2, squash=squash, name=name + "_half")
    k.sphere(cx + 0.5, cy, r, "blue_mid", z=0.35, squash=squash, name=name)


def build(k):
    k.material("blue_mid", (34, 96, 210), 0.25, 0.3)
    k.material("cyan", (30, 220, 245), 0.1, 0.25, 0.35)
    k.material("teal", (24, 160, 225), 0.2, 0.28, 0.15)
    k.material("pale", (200, 225, 240), 0.2, 0.3)
    k.material("grey_blue", (150, 176, 196), 0.5, 0.35)

    # grip out to the upper right, behind the upper globe
    k.shape([(18, 4), (23.6, 4), (27.2, 6.8), (27.2, 12.2), (24.4, 12.2), (22, 9.4), (18, 9)], 3.2, "grey_blue", 0.7,
            z=-1.0, name="grip")
    k.box(23.2, 6.2, 24.2, 11.6, 0.4, "steel_dark", 0.1, z=0.65, name="grip_seam")
    k.cyl(18.8, 6, 20.8, 16.6, "grey_blue", axis="y", depth=2.4, z=-0.4, name="riser")

    # upper globe
    globe(k, 13.4, 7.2, 6.3, 0.75, "globe_top")
    k.cyl(9.6, 0.9, 16.8, 1.9, "orange", axis="y", depth=4.6, z=-0.2, name="rim_top")
    k.cyl(10.0, 12.4, 16.4, 13.6, "orange", axis="y", depth=4.6, z=-0.2, name="rim_low")
    k.sphere(10.6, 5.0, 0.7, "white", z=4.1, squash=0.5, name="gleam_top")

    # crossbar
    k.cyl(6.8, 13.8, 20.6, 17.4, "grey_blue", axis="x", depth=3.6, name="crossbar")

    # lower globe and barrel
    globe(k, 17.2, 24.4, 6.9, 0.7, "globe_low")
    k.sphere(12.4, 22.2, 0.7, "white", z=4.3, squash=0.5, name="gleam_low")
    k.cyl(11.0, 29.4, 22.6, 31.6, "orange", axis="y", depth=5.6, z=-0.2, name="rim_bottom")
    k.cyl(10.8, 17.4, 14.4, 18.6, "orange", axis="y", depth=3.0, z=1.0, name="rim_upper_low")
    k.cyl(13.0, 16.4, 17.4, 30.6, "white", axis="y", depth=4.2, z=3.0, name="barrel")
    k.cyl(12.6, 29.0, 17.8, 30.8, "steel", axis="y", depth=4.6, z=3.0, name="barrel_end")
