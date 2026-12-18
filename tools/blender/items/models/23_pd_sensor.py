"""Particle Disturbance Sensor: a hand-held scanner, a dark blue screen in a khaki frame with a dark bar on its left,
two cyan keys on the left edge and one under the screen beside a red lamp, a grey-blue panel standing up behind its
right edge, and a short grey-blue handle below."""


def build(k):
    k.material("khaki", (190, 175, 100), 0.4, 0.4)
    k.material("screen", (50, 85, 160), 0.2, 0.3)
    k.material("slate", (110, 145, 175), 0.5, 0.35)
    k.material("olive", (60, 60, 10), 0.0, 0.5)
    d = 3.0
    f = d / 2 + 0.05
    k.box(10.8, 1.0, 14.2, 9.4, 2.4, "slate", 0.4, z=-0.8, name="back_panel")
    k.box(11.6, 2.0, 13.2, 8.4, 0.3, "aqua_light", 0.1, z=0.45, name="panel_shine")
    k.cyl(7.2, 10.5, 10.0, 15.8, "slate", axis="y", depth=2.4, name="handle")
    k.box(1.0, 2.0, 12.4, 12.0, d, "navy", 0.4, name="case")
    k.box(1.0, 3.0, 12.4, 11.0, d + 0.4, "khaki", 0.4, name="frame")
    k.box(2.6, 3.8, 10.6, 10.0, 0.5, "screen", 0.1, z=f + 0.2, name="screen")
    k.box(3.2, 4.8, 4.2, 8.6, 0.4, "olive", 0.1, z=f + 0.45, name="bar")
    for y in (5.4, 7.6):
        k.box(0.5, y, 1.8, y + 1.2, 1.0, "glow_blue", 0.15, z=0.6, name="key")
    k.box(3.2, 10.2, 5.4, 11.2, 0.6, "glow_blue", 0.15, z=f + 0.2, name="key")
    k.box(7.4, 10.2, 8.6, 11.2, 0.6, "glow_red", 0.15, z=f + 0.2, name="lamp")
