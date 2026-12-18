"""Thermal Shock Bomb: a small blue alien globe at the top left of the frame, cyan and white where the light catches
its left, belted round its middle by a glowing red band."""


def build(k):
    k.material("blue_mid", (34, 96, 210), 0.25, 0.3)
    k.material("cyan", (30, 220, 245), 0.1, 0.25, 0.35)
    k.material("red_dark", (110, 8, 8), 0.2, 0.45)
    k.material("rim_red", (215, 26, 20), 0.2, 0.35, 0.3)
    k.sphere(7.9, 8.2, 4.3, "cyan", squash=0.9, name="globe_lit")
    k.material("teal", (24, 160, 225), 0.2, 0.28, 0.15)
    k.sphere(8.4, 8.2, 4.35, "teal", z=0.18, squash=0.9, name="globe_half")
    k.sphere(9.0, 8.2, 4.4, "blue_mid", z=0.35, squash=0.9, name="globe")
    k.cyl(3.6, 7.0, 13.8, 9.4, "rim_red", axis="y", depth=9.0, z=0.2, name="band")
    k.box(5.4, 7.6, 12.6, 8.8, 0.6, "red_dark", 0.2, z=4.7, name="band_groove")
    k.sphere(7.6, 8.2, 0.8, "glow_red", z=5.0, squash=0.4, name="core")
    k.sphere(7.2, 5.4, 0.6, "white", z=3.3, squash=0.5, name="gleam")
