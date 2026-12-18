"""Disrupter Pulse Launcher: an alien launcher stood muzzle up. A long pale steel barrel runs down its middle from a
blue domed head (red rim on top, cyan sheen on its left) to a blue base block whose sides carry two columns of lit
cyan-and-orange cells, with small orange feet under it. A pale slab backs the barrel on the left, a grey fin sweeps out
to the right, and a cyan feed tube climbs from the head to an orange hook at the top."""


def build(k):
    k.material("blue_mid", (34, 104, 222), 0.25, 0.3)
    k.material("blue_deep", (20, 44, 140), 0.3, 0.4)
    k.material("pale", (200, 225, 240), 0.2, 0.3)
    k.material("cyan", (30, 220, 245), 0.1, 0.25, 0.35)
    k.material("rim_red", (200, 20, 16), 0.2, 0.35)

    # base block with its cell columns
    d = 7.0
    f = d / 2 + 0.05
    k.box(7.2, 30, 25.2, 45.4, d, "blue_mid", 1.0, name="base")
    k.box(8.4, 29.4, 24, 31, d - 1.0, "blue_deep", 0.4, name="base_lip")
    for x0, x1 in ((8.0, 13.2), (19.0, 24.4)):
        k.box(x0, 31.6, x1, 44.6, 0.5, "blue_deep", 0.1, z=f - 0.1, name="cell_frame")
        inner_left = x0 > 15 # the orange cells sit on the side next to the barrel
        for i in range(5):
            y = 32.2 + i * 2.5
            mid = (x0 + x1) / 2
            a, b = (x0 + 0.4, mid - 0.2), (mid + 0.2, x1 - 0.4)
            inner, outer = (a, b) if inner_left else (b, a)
            k.box(outer[0], y, outer[1], y + 1.7, 0.7, "cyan", 0.15, z=f, name="cell")
            k.box(inner[0], y, inner[1], y + 1.7, 0.7, "glow_orange" if i % 2 == 0 else "cyan", 0.15, z=f, name="cell")
    for x0 in (9.0, 19.0): # feet
        k.box(x0, 45, x0 + 3.4, 47.2, 4.0, "orange", 0.4, name="foot")

    # the pale slab and the fin behind the barrel
    k.box(9.2, 19, 13.4, 31, 4.6, "pale", 0.8, z=0.4, name="slab")
    k.shape([(16, 19.5), (21, 19.2), (26, 22), (26.4, 28.4), (24, 28.4), (21, 26), (16, 26)], 2.6, "steel", 0.6,
            z=-1.0, name="fin")
    k.box(20, 23, 24.6, 24, 0.4, "steel_dark", 0.1, z=0.35, name="fin_seam")

    # the barrel
    k.cyl(11.8, 16, 18.6, 44.6, "white", axis="y", depth=6.4, z=1.2, name="barrel")
    k.box(13.8, 18, 15.2, 42.6, 0.4, "pale", 0.1, z=4.5, name="barrel_shine")
    k.cyl(11.2, 43, 19.2, 45.4, "steel", axis="y", depth=6.6, z=1.0, name="barrel_end")

    # neck and head
    k.cyl(11, 14.6, 20, 18.4, "steel", axis="y", depth=6.0, name="neck")
    k.lathe([(8.8, 0.0), (8.9, 3.4), (9.6, 5.6), (11.6, 6.6), (14.2, 6.6), (15.8, 5.4), (16.4, 3.6), (16.4, 0.0)],
            15.0, "cyan", squash=0.75, name="head_lit")
    k.lathe([(8.9, 0.0), (9.0, 3.4), (9.6, 5.4), (11.6, 6.6), (14.2, 6.6), (15.8, 5.4), (16.4, 3.6), (16.4, 0.0)],
            16.6, "blue_mid", squash=0.75, z=0.4, name="head")
    k.cyl(12, 8.2, 20.4, 9.6, "rim_red", axis="y", depth=5.0, z=-0.4, name="head_rim")
    k.sphere(10.4, 11.6, 0.8, "white", z=3.2, squash=0.5, name="head_gleam")

    # feed tube and hook
    tube = k.cyl(20.6, 6, 22.6, 15.6, "cyan", axis="y", depth=2.0, name="tube")
    k.turn(tube, -8, about=(21.6, 15.6))
    k.cyl(20.2, 14.6, 23.8, 16.6, "blue_mid", axis="y", depth=3.0, name="tube_foot")
    k.cyl(19.6, 2.4, 21.4, 7.4, "orange", axis="y", depth=1.8, name="hook_post")
    k.cyl(16.4, 1.4, 20.8, 3.2, "orange", axis="x", depth=1.8, name="hook_top")
    k.cyl(16.4, 2.8, 18.2, 6.6, "orange", axis="y", depth=1.6, name="hook_tip")
