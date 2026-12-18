"""M.C. Reader: a square alien slab with two free-standing gold rods either side of it. The slab is an orange-gold
frame with softly rounded edges, an engraved line running round its face and a polished stud in each corner; set in
a dark gold inner lip is a round deep blue glass lens domed out of a dark square well, a cyan glint sweeping
round its upper left with a white spark, and a teal one low on its right. Along its lower edge, in a dark
strip, a long red jewel lamp, a green one and a cyan one, and under the frame a gold foot with small
vents. The rods are capsules of polished gold, banded near each end and with a seam round their middle."""
import math


def build(k):
    k.material("amber", (255, 176, 24), 0.25, 0.3, 0.1)
    k.material("amber_dark", (220, 126, 10), 0.25, 0.35)
    m = k.material("screen", (22, 60, 190), 0.1, 0.06, 0.12)
    m.node_tree.nodes["Principled BSDF"].inputs["Coat Weight"].default_value = 1.0
    k.material("screen_deep", (10, 24, 90), 0.2, 0.3)
    k.material("trace", (60, 150, 230), 0.0, 0.3, 0.6)
    k.material("glint", (90, 230, 255), 0.0, 0.2, 1.4)
    k.material("rod", (255, 204, 30), 0.3, 0.22, 0.1)
    d = 3.6
    f = d / 2
    # the slab
    k.box(9.2, 8.0, 22.6, 23.6, d, "amber", 1.0, name="frame")
    k.box(9.7, 22.4, 22.1, 24.5, d - 0.6, "amber_dark", 0.5, name="foot")
    for x in (12.0, 14.0, 16.0, 18.0):
        k.box(x, 23.5, x + 1.2, 24.0, 0.3, "black", 0.05, z=(d - 0.6) / 2, name="vent")
    # engraved line round the face
    for x0, y0, x1, y1 in ((9.65, 8.45, 22.15, 8.65), (9.65, 23.0, 22.15, 23.2), (9.65, 8.45, 9.85, 23.2),
                           (21.95, 8.45, 22.15, 23.2)):
        k.groove(x0, y0, x1, y1, f - 0.05, "amber_dark", name="engrave")
    for x, y in ((9.75, 8.55), (22.05, 8.55), (9.75, 22.9), (22.05, 22.9)):
        k.sphere(x, y, 0.45, "rod", z=f - 0.05, name="stud")
    # the inner lip and screen
    k.box(10.0, 8.8, 21.8, 21.4, 0.5, "amber_dark", 0.25, z=f + 0.1, name="lip")
    k.box(10.4, 9.1, 21.4, 21.1, 0.4, "screen_deep", 0.15, z=f + 0.35, name="well")
    k.sphere(15.9, 15.0, 5.6, "screen", z=f + 0.3, squash=0.42, rings=24, name="lens")
    # the light it catches: a cyan arc round its upper left, a white spark, and a teal one low on its right
    def on(x, y, up=0.1):
        return (x, y, f + 0.3 + 0.42 * math.sqrt(max(0.0, 5.6 ** 2 - (x - 15.9) ** 2 - (y - 15.0) ** 2)) + up)
    k.tube([on(11.6, 17.0), on(11.4, 14.0), on(12.2, 11.8), on(14.2, 10.5), on(17.0, 10.0)], 0.4, "glint", name="glint")
    k.sphere(13.2, 11.6, 0.7, "white", z=on(13.2, 11.6)[2], squash=0.5, name="spark")
    k.tube([on(20.0, 14.4), on(19.8, 17.4), on(17.8, 19.4), on(15.0, 20.0)], 0.28, "trace", name="trace")
    # the lamps along the lower edge
    k.box(10.8, 21.2, 21.0, 22.9, 0.4, "gunmetal", 0.15, z=f + 0.1, name="lamp_strip")
    for x0, x1, mat in ((11.3, 14.5, "glow_red"), (16.7, 18.6, "glow_green"), (18.8, 20.5, "glow_blue")):
        k.box(x0, 21.5, x1, 22.6, 0.8, mat, 0.38, z=f + 0.35, name="lamp")
    # the rods either side
    for cx in (4.8, 25.2):
        k.lathe([(8.0, 0.0), (8.2, 0.9), (8.7, 1.4), (9.4, 1.6), (22.0, 1.6), (22.7, 1.4), (23.2, 0.9), (23.4, 0.0)],
                cx, "rod", verts=32, squash=0.85, name="rod")
        for y in (9.8, 21.6):
            k.torus(cx, y, 1.6, 0.22, "amber_dark", axis="y", squash=0.85, name="rod_band")
        k.torus(cx, 15.7, 1.6, 0.08, "amber_dark", axis="y", squash=0.85, tube_verts=6, name="rod_seam")
