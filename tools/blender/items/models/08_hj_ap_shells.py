"""HJ-AP Shells: a long, low steel-blue clip lying across the top of the frame, a squarer end cap at its left with a
pale cyan corner, and a window along its right two thirds showing the row of shells standing in it: AP shells are
green, light and dark in turn, their pale tips poking out of the clip's top edge."""

SHELL = ((120, 200, 60), (40, 110, 60)) # light and dark green in turn


def clip(k, colours, tip=(220, 240, 240)):
    d = 6.0
    f = d / 2 + 0.05
    blue = k.material("clip_blue", (112, 152, 182), 0.4, 0.4)
    pale = k.material("clip_pale", (196, 214, 226), 0.5, 0.3)
    k.box(1, 4.6, 30, 12, d, blue, 0.6, name="clip")
    k.box(1, 3, 7.6, 13, d + 1.0, blue, 0.8, name="cap")
    k.box(1.2, 3.2, 4.2, 5.0, 0.6, "aqua", 0.15, z=(d + 1) / 2 + 0.05, name="cap_shine")
    k.box(1.2, 4.6, 2.2, 10.5, 0.6, pale, 0.15, z=(d + 1) / 2 + 0.05, name="cap_edge")
    k.box(7.6, 4.6, 30, 5.8, d + 0.4, pale, 0.3, name="lip")
    k.box(7.6, 10.2, 30, 11.2, d + 0.4, pale, 0.3, name="rim")
    k.box(12.6, 5.8, 29.6, 10.2, 1.0, "navy", 0.1, z=f - 0.6, name="window")
    tipm = k.material("shell_tip", tip, 0.3, 0.3)
    mats = [k.material(f"shell{i}", c, 0.25, 0.35) for i, c in enumerate(colours)]
    for i in range(8):
        x = 13 + 2 * i
        k.cyl(x, 6.6, x + 2, 10.2, mats[i % 2], axis="y", depth=2.0, z=f - 0.5, verts=12, bevel=0.1, name="shell")
        k.cyl(x + 0.3, 3.8, x + 1.7, 5.6, tipm if i % 2 == 0 else mats[1], axis="y", depth=1.4, z=1.0, verts=12, bevel=0.1, name="tip")
    k.box(1.6, 12.6, 7.2, 13.6, d, blue, 0.4, name="cap_foot")
    k.box(8.4, 8, 12.4, 9.2, 0.5, "steel_dark", 0.1, z=f, name="groove")


def build(k):
    clip(k, SHELL)
