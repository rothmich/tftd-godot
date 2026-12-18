"""Dart Gun: the harpoon gun's little brother, a pistol. A yellow barrel with a pale streak and a dark blue cap, a
thin grey sight rod with a red mark at its left, a round yellow breech with a dark blue window and a red light, and a
ribbed dark blue and yellow grip reaching out right and down."""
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
    k.material("olive", (130, 120, 30), 0.4, 0.45)
    # the barrel
    k.cyl(6, 5, 10.2, 21, "yellow", axis="y", depth=4.2, name="barrel")
    k.box(7, 7.5, 8.2, 14, 0.5, "white", 0.1, z=2.15, name="shine")
    k.box(9.3, 6, 10.4, 20, 2.6, "olive", 0.2, name="edge")
    k.cyl(6.2, 5, 10, 6.6, "navy", axis="y", depth=4.4, name="cap")
    k.cyl(7, 4, 8.4, 5.2, "yellow", axis="y", name="tip")
    # the sight rod on the left
    rod(k, (3.6, 6.5), (3.6, 13), 1.0, pale, name="sight")
    k.sphere(3.6, 9.4, 0.7, "glow_red", name="sight_mark")
    k.box(2.2, 11.4, 5.2, 12.5, 1.2, pale, 0.2, name="sight_bar")
    k.box(2.6, 13.2, 4.6, 19, 1.8, pale, 0.4, name="sight_post")
    k.box(4.4, 14.6, 6.2, 15.6, 1.2, "steel_dark", 0.2, name="sight_arm")
    # the breech
    k.cyl(2, 19.4, 9.6, 27.6, "yellow", axis="x", depth=5.0, verts=28, name="breech")
    k.box(4, 20.6, 8.8, 26.4, 0.6, "navy", 0.3, z=2.55, name="window")
    k.box(5.8, 22, 7.0, 25.6, 0.6, "glow_red", 0.2, z=2.85, name="light")
    k.box(5, 26.2, 9.4, 28.8, 3.4, "yellow", 0.6, name="breech_foot")
    # the grip
    k.shape([(9, 19.6), (11.4, 19.6), (12.6, 20.6), (15, 21.4), (16.2, 22.4), (16.2, 27.4), (14, 27.4),
             (10.5, 25.6), (9, 26.4)], 3.0, "navy", 0.5, name="grip")
    for i, x in enumerate((10.6, 12.6, 14.6)):
        top = 20.4 + i * 0.9
        k.box(x, top, x + 1.0, 26.2 - (0.8 if i == 0 else 0), 3.6, "yellow", 0.3, name="grip_rib")
