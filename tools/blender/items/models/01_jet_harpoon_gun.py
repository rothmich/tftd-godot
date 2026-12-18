"""Jet-Harpoon Gun: a long yellow barrel with a pale streak down it and a dark blue edge, a blue ribbed drum on its
right side, a thin grey sight rod with a red mark on its left, a round yellow breech below with a dark window and a
red light, a ribbed blue and yellow grip reaching out right, and a pale blue A-frame stand under it all."""
import math


def rod(k, p0, p1, w, mat, depth=None, name="rod"):
    """A round bar from picture point p0 to p1, w thick."""
    (x0, y0), (x1, y1) = p0, p1
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    L = math.hypot(x1 - x0, y1 - y0)
    o = k.cyl(cx - w / 2, cy - L / 2, cx + w / 2, cy + L / 2, mat, axis="y", depth=depth, verts=12, bevel=0.1, name=name)
    k.turn(o, math.degrees(math.atan2(-(x1 - x0), y1 - y0)), (cx, cy))
    return o


def build(k):
    pale = k.material("pale_blue", (140, 178, 205), 0.5, 0.35)
    k.material("yellow", (255, 232, 40), 0.25, 0.3)
    k.material("teal", (50, 140, 175), 0.3, 0.35)
    # the barrel
    k.cyl(4, 2, 8.6, 27, "yellow", axis="y", depth=4.6, name="barrel")
    k.box(5, 4, 6.2, 24, 0.5, "white", 0.1, z=2.35, name="shine")
    k.box(8.0, 2.4, 8.9, 26, 3.0, "navy", 0.2, name="edge")
    k.cyl(4.2, 1.6, 8.4, 3.2, "navy", axis="y", depth=4.8, name="cap")
    k.cyl(5, 0.8, 6.6, 2, "yellow", axis="y", name="tip")
    # the drum on its right
    k.cyl(8.2, 14, 12.2, 25, "teal", axis="y", depth=4.6, verts=24, name="drum")
    for i in range(6):
        y = 14.6 + i * 1.75
        k.cyl(8.0, y, 12.4, y + 0.6, "aqua_light", axis="y", depth=4.9, name="rib")
    # the sight rod on the left
    rod(k, (1.5, 13), (1.5, 21), 1.0, pale, name="sight")
    k.sphere(1.5, 16.3, 0.75, "glow_red", name="sight_mark")
    k.box(0, 18, 3.2, 19.2, 1.2, pale, 0.2, name="sight_bar")
    k.box(0.9, 20.5, 3.0, 26.5, 1.8, pale, 0.4, name="sight_post")
    k.box(2.8, 22, 4.2, 23, 1.2, "steel_dark", 0.2, name="sight_arm")
    # the breech: a yellow drum with a dark window and a red light
    k.cyl(0, 26.4, 8.8, 36, "yellow", axis="x", depth=5.2, verts=28, name="breech")
    k.box(2.2, 28, 7.4, 34, 0.6, "navy", 0.3, z=2.65, name="window")
    k.box(3.8, 29, 5.0, 33, 0.6, "glow_red", 0.2, z=2.95, name="light")
    k.box(6.6, 30, 7.6, 32, 0.6, "glow_green", 0.2, z=2.95, name="light2")
    k.box(3.5, 34.5, 8, 36.8, 3.6, "yellow", 0.6, name="breech_foot")
    # the grip: yellow ribs on dark blue, reaching right and down
    k.shape([(8, 27.6), (11, 28.2), (14.5, 29.8), (16.2, 31), (16.2, 35.4), (13.2, 35.4), (8, 34)], 3.0, "navy", 0.5, name="grip")
    for i, x in enumerate((8.8, 10.8, 12.8, 14.6)):
        top = 28 + i * 0.8
        k.box(x, top, x + 1.0, 34.4, 3.6, "yellow", 0.3, name="grip_rib")
    # the stand
    rod(k, (6.2, 37), (1.6, 46), 1.4, pale, name="leg")
    rod(k, (7.2, 37), (11.6, 46.4), 1.4, pale, name="leg")
    k.box(5, 36, 8.4, 38.4, 2.0, pale, 0.4, name="apex")
    k.box(2.5, 44, 10.6, 45.2, 1.4, pale, 0.3, name="cross")
    k.box(0, 45.4, 3.2, 47.4, 2.2, pale, 0.4, name="foot")
    k.box(10.2, 45.6, 13.4, 47.6, 2.2, pale, 0.4, name="foot")
