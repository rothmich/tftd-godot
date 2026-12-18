"""Dart Gun: the harpoon gun's little brother, a pistol. A short glossy yellow barrel with a pale inlaid streak, a
navy muzzle band and flared crown with the dart's steel point peeping out, a dark olive rib down its right edge held
by screws; on its left a thin steel sight rod with a red bead, a cross bar and a clamped post. Below, a round yellow
breech drum (rimmed end caps, hex bolts) with a framed dark window holding a red charge bar, and a pistol grip of
yellow ribs on a navy core with a trigger, reaching out right and down."""
import math


def rod(k, p0, p1, w, mat, name="rod"):
    """A round bar from picture point p0 to p1, w thick."""
    return k.tube([(p0[0], p0[1], 0.0), (p1[0], p1[1], 0.0)], w / 2, mat, name=name)


def recess(k, target, x0, y0, x1, y1, zf, deep):
    """Cuts a pocket deep into target's face at zf."""
    c = k.box(x0, y0, x1, y1, deep * 2, "black", 0.0, z=zf, name="cutter")
    k.parts.remove(c)
    c.hide_render = True
    m = target.modifiers.new("cut", "BOOLEAN")
    m.operation, m.object, m.solver = "DIFFERENCE", c, "EXACT"


def build(k):
    k.material("yellow", (255, 240, 50), 0.0, 0.3, 0.12)
    k.material("yellow_pale", (255, 255, 236), 0.0, 0.25, 0.2)
    k.material("navy", (20, 44, 128), 0.2, 0.35)
    k.material("olive", (140, 128, 40), 0.3, 0.4)
    k.material("pale_blue", (150, 186, 210), 0.55, 0.32)
    k.material("trim", (186, 196, 206), 0.85, 0.25)
    k.material("window", (20, 24, 60), 0.1, 0.2)

    # the barrel
    k.cyl(6.0, 6.0, 10.2, 21.0, "yellow", axis="y", depth=4.2, verts=32, name="barrel")
    k.box(7.0, 7.4, 7.9, 15.0, 0.4, "yellow_pale", 0.15, z=2.0, name="streak")
    k.box(9.4, 6.6, 10.5, 20.4, 2.8, "olive", 0.35, name="rib")
    for y in (8.4, 14.0, 19.2):
        k.screw(9.95, y, 1.45, 0.24, "trim")
    k.cyl(5.8, 5.0, 10.4, 6.6, "navy", axis="y", depth=4.6, verts=32, name="muzzle_band")
    k.lathe([(4.2, 1.4), (4.7, 2.3), (5.1, 2.2)], 8.1, "yellow", verts=32, name="crown")
    k.lathe([(3.2, 0.0), (3.8, 0.4), (4.3, 0.5)], 8.1, "trim", verts=16, name="dart_point")
    k.torus(8.1, 17.0, 2.08, 0.13, "trim", axis="y", verts=32, tube_verts=6, name="barrel_band")
    k.torus(8.1, 20.6, 2.08, 0.2, "trim", axis="y", verts=32, name="barrel_ring")

    # the sight
    rod(k, (3.6, 6.2), (3.6, 13.4), 0.8, "trim", name="sight_rod")
    k.sphere(3.6, 9.4, 0.65, "glow_red", name="sight_bead")
    k.box(2.0, 11.3, 5.3, 12.3, 1.0, "pale_blue", 0.25, name="cross_bar")
    k.box(2.6, 13.0, 4.6, 19.2, 1.8, "pale_blue", 0.4, name="sight_post")
    k.groove(2.7, 16.2, 4.5, 16.35, 0.9, "steel_dark", name="post_seam")
    k.box(4.4, 14.4, 6.4, 15.8, 1.2, "steel_dark", 0.2, name="clamp")
    k.screw(3.6, 14.3, 0.9, 0.28, "trim")

    # the breech drum
    breech = k.cyl(2.4, 19.4, 9.6, 27.6, "yellow", axis="x", depth=5.0, verts=36, name="breech")
    for x in (2.0, 9.2):
        k.cyl(x, 19.7, x + 0.7, 27.3, "trim", axis="x", depth=4.6, verts=36, name="breech_rim")
    recess(k, breech, 4.0, 20.6, 8.8, 26.4, 2.5, 0.6)
    k.box(4.0, 20.6, 8.8, 26.4, 0.3, "window", 0.1, z=1.95, name="window")
    for a, b, c, d in ((3.8, 20.3, 9.0, 20.7), (3.8, 26.3, 9.0, 26.7), (3.7, 20.3, 4.1, 26.7), (8.7, 20.3, 9.1, 26.7)):
        k.box(a, b, c, d, 0.3, "trim", 0.0, z=2.55, name="window_frame")
    k.box(5.8, 21.6, 7.1, 25.6, 0.5, "glow_red", 0.15, z=2.15, name="charge_bar")
    for y in (22.6, 23.6, 24.6):
        k.groove(5.8, y, 7.1, y + 0.1, 2.4, "black", name="charge_tick")
    for y in (21.2, 25.8):
        k.cyl(2.9, y - 0.4, 3.7, y + 0.4, "trim", axis="z", depth=0.4, z=2.25, verts=6, bevel=0.05, name="bolt")
    k.box(5.0, 26.6, 9.4, 28.8, 3.4, "yellow", 0.6, name="breech_foot")

    # the grip
    k.shape([(9.0, 19.6), (11.4, 19.6), (12.6, 20.6), (15.0, 21.4), (16.2, 22.4), (16.2, 27.4), (14.0, 27.4),
             (10.5, 25.6), (9.0, 26.4)], 3.0, "navy", 0.5, name="grip")
    for i, x in enumerate((10.4, 12.4, 14.4)):
        top = 20.2 + i * 0.9
        k.cyl(x - 0.1, top, x + 1.3, 26.4 - (0.6 if i == 0 else 0.0), "yellow", axis="y", depth=3.8, verts=12, bevel=0.1,
              name="grip_rib")
    k.tube([(9.6, 26.6, 0.6), (10.4, 27.6, 0.6), (11.6, 27.2, 0.6)], 0.28, "trim", name="trigger")
