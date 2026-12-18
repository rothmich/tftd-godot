"""M.C. Reader: a square alien slab in an orange-gold frame with a deep blue glassy screen, a cyan glint in its upper
left, a red and a green lamp along its lower edge, and a free-standing gold bar either side of it."""


def build(k):
    k.material("amber", (240, 160, 20), 0.75, 0.3)
    k.material("screen", (40, 90, 200), 0.3, 0.15)
    d = 3.6
    f = d / 2 + 0.05
    k.box(9.2, 8, 22.6, 24.4, d, "amber", 0.9, name="frame")
    k.box(9.6, 22.4, 22.2, 24.6, d + 0.2, "gold_dark", 0.4, name="lip")
    k.box(10.4, 9.0, 21.4, 21.8, 0.8, "screen", 0.3, z=f, name="screen")
    k.shape([(10.8, 9.4), (17, 9.4), (14, 11.0), (12.0, 14.6), (10.8, 15.2)], 0.4, "glow_blue", 0.1, z=f + 0.45, name="glint")
    k.sphere(13.0, 10.4, 0.9, "white", z=f + 0.4, name="spark")
    k.box(16.4, 16.2, 21.0, 17.6, 0.3, "aqua_dark", 0.1, z=f + 0.4, name="reflect")
    k.box(11.4, 21.6, 14.4, 22.8, 0.6, "glow_red", 0.1, z=f + 0.2, name="lamp_red")
    k.box(16.8, 21.6, 18.6, 22.8, 0.6, "glow_green", 0.1, z=f + 0.2, name="lamp_green")
    k.box(18.8, 21.6, 20.2, 22.8, 0.6, "aqua", 0.1, z=f + 0.2, name="lamp_blue")
    for x in (3.2, 23.6):
        k.cyl(x, 8, x + 3.2, 23.4, "amber", axis="y", depth=2.6, name="bar")
        k.cyl(x + 0.6, 10, x + 1.8, 21, "gold", axis="y", depth=2.8, name="bar_shine")
