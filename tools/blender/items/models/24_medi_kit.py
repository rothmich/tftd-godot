"""Medi-Kit: a squat khaki-yellow case standing on its end, a carrying handle of grey bar between two yellow posts at its
top, a dark blue grid screen in its upper face with a cyan light beside it, a pink control strip across its middle with
cyan, orange and green buttons over a navy row and a red lamp at its left, and a navy foot with a peach pad below."""


def build(k):
    k.material("khaki", (214, 200, 90), 0.1, 0.5)
    k.material("khaki_dark", (130, 120, 70), 0.1, 0.55)
    k.material("pink", (236, 160, 186), 0.0, 0.4)
    k.material("peach", (236, 160, 130), 0.0, 0.45)
    k.material("screen", (14, 36, 130), 0.2, 0.3)
    d = 5.0
    f = d / 2 + 0.05
    # handle: two yellow posts and a grey bar
    k.box(1.2, 0.6, 3.4, 5, 3.0, "gold", 0.4, name="post_l")
    k.box(11.6, 0.6, 13.8, 5, 3.0, "gold", 0.4, name="post_r")
    k.cyl(2.4, 0.4, 12.6, 2.6, "steel", axis="x", depth=2.4, name="grip")
    # the case
    k.box(0, 4, 14.4, 17, d, "khaki", 0.8, name="upper")
    k.box(0, 4, 14.4, 5.6, d + 0.4, "gold", 0.3, name="top_band")
    k.box(3.6, 5.8, 12.6, 14.6, 0.6, "screen", 0.1, z=f, name="screen")
    k.slots(4.0, 6.2, 12.2, 14.2, 4, "navy", depth=0.3, along="x", gap=0.6, z=f + 0.3, name="screen_grid")
    k.box(0.8, 8.4, 3.0, 12.6, 0.6, "glow_blue", 0.1, z=f, name="lamp")
    k.box(0.8, 13, 3.0, 13.8, 0.5, "white", 0.1, z=f, name="lamp2")
    k.box(2.6, 15.2, 12.6, 16.4, 0.5, "steel_dark", 0.1, z=f, name="seam")
    # pink control strip
    k.box(-0.2, 17, 15.4, 23.4, d + 0.4, "pink", 0.5, name="panel")
    fp = (d + 0.4) / 2 + 0.05
    for x0, m in ((4.0, "glow_blue"), (6.8, "glow_orange"), (9.6, "green")):
        k.box(x0, 18.0, x0 + 2.2, 20.0, 0.8, m, 0.2, z=fp, name="button")
    k.box(3.6, 20.6, 12.6, 22.4, 0.6, "navy", 0.1, z=fp, name="keys")
    k.slots(3.8, 20.6, 12.4, 22.4, 4, "steel", depth=0.3, gap=1.4, z=fp + 0.3, name="key")
    k.sphere(1.1, 21.0, 0.9, "glow_red", z=fp, name="lamp_red")
    # lower case and foot
    k.box(0, 23.2, 14.4, 25, d, "gold", 0.4, name="lower_band")
    k.box(0.4, 25, 14, 28, d - 0.4, "khaki_dark", 0.5, name="lower")
    k.box(5.4, 25.4, 7.4, 26.6, 0.6, "green", 0.1, z=(d - 0.4) / 2 + 0.05, name="led_g")
    k.box(7.6, 25.4, 8.8, 26.6, 0.6, "glow_blue", 0.1, z=(d - 0.4) / 2 + 0.05, name="led_b")
    k.box(1.6, 27.6, 12.8, 31, d - 1.0, "navy", 0.6, name="foot")
    k.box(3.0, 28.4, 9.6, 30.4, 0.6, "peach", 0.2, z=(d - 1.0) / 2 + 0.05, name="pad")
