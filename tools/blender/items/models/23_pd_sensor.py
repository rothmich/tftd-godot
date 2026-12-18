"""Particle Disturbance Sensor: a hand-held scanner. A dark blue case in a khaki bezel with a screw at each corner
holds a recessed blue screen showing a glowing sweep display (range rings, a sweep line and a contact blip) beside
a dark olive segmented signal meter on its left; two cyan keys in collars on the case's left edge, and under the
screen a cyan key and a red lamp in bezels. Behind its right edge stands a grey-blue sensor panel, finned, with a
short antenna; below, a short grey-blue ribbed handle with an end cap and a cable."""


def build(k):
    k.material("khaki", (200, 184, 104), 0.35, 0.35)
    k.material("case_navy", (26, 46, 120), 0.3, 0.4)
    k.material("screen", (46, 86, 170), 0.1, 0.12, 0.25)
    k.material("trace", (110, 190, 250), 0.0, 0.3, 0.5)
    k.material("blip", (255, 90, 60), 0.0, 0.3, 1.5)
    k.material("slate", (120, 155, 190), 0.5, 0.32)
    k.material("olive", (70, 72, 14), 0.1, 0.5)
    k.material("meter", (150, 170, 40), 0.0, 0.4, 0.4)
    d = 3.0
    f = d / 2
    # the sensor panel behind the right edge, finned, with an antenna
    k.box(10.8, 1.0, 14.2, 9.4, 2.4, "slate", 0.35, z=-0.8, name="back_panel")
    for x in (11.7, 12.5, 13.3):
        k.box(x - 0.2, 1.8, x + 0.2, 8.6, 0.5, "aqua_light", 0.1, z=0.55, name="fin")
    k.tube([(13.4, 1.3, -0.8), (13.6, 0.2, -0.8)], 0.18, "steel", name="antenna")
    k.sphere(13.6, 0.25, 0.3, "steel_dark", z=-0.8, name="antenna_tip")
    # the handle below: ribbed, with an end cap and a cable out of it
    k.cyl(7.3, 10.5, 9.9, 15.2, "slate", axis="y", depth=2.4, verts=24, name="handle")
    for y in (12.0, 12.9, 13.8):
        k.torus(8.6, y, 1.32, 0.12, "steel_dark", axis="y", squash=0.92, name="grip_rib")
    k.cyl(7.1, 15.0, 10.1, 15.9, "steel_dark", axis="y", depth=2.6, verts=24, bevel=0.15, name="end_cap")
    k.tube([(9.2, 15.6, 0.4), (10.4, 16.2, 0.6), (11.4, 15.8, 0.4)], 0.2, "black", name="cable")
    # the case and its khaki bezel
    k.box(1.0, 2.0, 12.4, 12.0, d, "case_navy", 0.4, name="case")
    k.box(1.0, 3.0, 12.4, 11.0, d + 0.4, "khaki", 0.4, name="frame")
    fz = f + 0.2
    for x, y in ((1.8, 3.7), (11.6, 3.7), (1.8, 10.3), (11.6, 10.3)):
        k.screw(x, y, fz, 0.26, "steel")
    # the screen, recessed in a dark lip, with its display
    k.box(2.3, 3.5, 10.9, 10.3, 0.5, "black", 0.1, z=fz - 0.1, name="screen_lip")
    k.box(2.6, 3.8, 10.6, 10.0, 0.5, "screen", 0.08, z=fz - 0.05, name="screen")
    sz = fz + 0.22
    for R in (1.3, 2.4):
        k.torus(7.6, 6.9, R, 0.05, "trace", axis="z", z=sz, name="range_ring")
    k.groove(5.0, 6.85, 10.2, 6.95, sz - 0.02, "trace")
    k.groove(7.55, 4.0, 7.65, 9.8, sz - 0.02, "trace")
    k.tube([(7.6, 6.9, sz), (9.4, 4.8, sz)], 0.08, "trace", name="sweep")
    k.sphere(8.9, 5.9, 0.25, "blip", z=sz, squash=0.5, name="blip")
    # the signal meter on the left of the screen: an olive bar of segments
    k.box(3.2, 4.8, 4.2, 8.6, 0.4, "olive", 0.1, z=sz - 0.1, name="bar")
    for i in range(4):
        y = 6.0 + i * 0.65
        k.box(3.35, y, 4.05, y + 0.45, 0.2, "meter", 0.05, z=sz + 0.05, name="segment")
    # keys and lamp
    for y in (5.4, 7.6):
        k.box(0.4, y - 0.2, 1.4, y + 1.4, 1.6, "steel_dark", 0.15, z=0.4, name="key_collar")
        k.box(0.2, y, 1.4, y + 1.2, 1.2, "glow_blue", 0.2, z=0.5, name="key")
    for x0, x1, m in ((3.2, 5.4, "glow_blue"), (7.4, 8.6, "glow_red")):
        k.box(x0 - 0.2, 10.0, x1 + 0.2, 11.4, 0.4, "steel_dark", 0.1, z=fz, name="bezel")
        k.box(x0, 10.2, x1, 11.2, 0.5, m, 0.18, z=fz + 0.15, name="key")
