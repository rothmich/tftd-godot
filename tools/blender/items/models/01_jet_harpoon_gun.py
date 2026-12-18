"""Jet-Harpoon Gun: a long glossy yellow barrel, a navy muzzle band and a flared crown with the harpoon's steel point
peeping out, a pale inlaid streak down its face and a navy rib along its right edge held by screws. On its right a
teal gas bottle wound with pale rings, steel end caps and a valve whose hose runs into the barrel; on its left a thin
steel sight rod with a red bead, a cross bar and a clamped post. Below, a round yellow breech drum (rimmed end caps,
hex bolts) with a framed dark window holding a red charge bar and a green ready light; a pistol grip of yellow ribs
on a navy core with a trigger reaching out right; and a pale blue A-frame stand of round legs with a hinge bolt at its
apex, a cross brace and rubber feet."""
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
    k.material("teal", (40, 150, 190), 0.2, 0.3)
    k.material("pale_ring", (190, 232, 240), 0.3, 0.3)
    k.material("pale_blue", (150, 186, 210), 0.55, 0.32)
    k.material("trim", (186, 196, 206), 0.85, 0.25)
    k.material("rubber", (30, 34, 44), 0.0, 0.7)
    k.material("window", (20, 24, 60), 0.1, 0.2)

    # the barrel
    k.cyl(4.0, 3.0, 8.6, 27.0, "yellow", axis="y", depth=4.6, verts=32, name="barrel")
    k.box(5.0, 4.4, 5.9, 24.0, 0.4, "yellow_pale", 0.15, z=2.2, name="streak")
    k.box(7.9, 4.0, 9.0, 26.4, 3.2, "navy", 0.35, name="rib")
    for y in (6.0, 13.0, 20.0, 25.0):
        k.screw(8.45, y, 1.65, 0.26, "trim")
    k.cyl(3.8, 2.0, 8.8, 3.4, "navy", axis="y", depth=5.0, verts=32, name="muzzle_band")
    k.lathe([(1.0, 1.7), (1.5, 2.6), (2.1, 2.5)], 6.3, "yellow", verts=32, name="crown")
    k.lathe([(0.1, 0.0), (0.7, 0.45), (1.2, 0.6)], 6.3, "trim", verts=16, name="harpoon_point")
    k.torus(6.3, 26.6, 2.25, 0.2, "trim", axis="y", verts=32, name="barrel_ring")
    for y in (9.0, 11.5):
        k.torus(6.3, y, 2.28, 0.13, "trim", axis="y", verts=32, tube_verts=6, name="barrel_band")

    # the gas bottle
    k.cyl(8.2, 14.4, 12.2, 24.8, "teal", axis="y", depth=4.4, verts=32, name="bottle")
    for i in range(6):
        k.torus(10.2, 15.4 + i * 1.75, 2.0, 0.24, "pale_ring", axis="y", verts=32, tube_verts=8, squash=1.1, name="ring")
    for y in (13.9, 24.6):
        k.cyl(8.6, y, 11.8, y + 0.7, "trim", axis="y", depth=3.8, verts=32, name="bottle_cap")
    k.cyl(9.6, 12.8, 10.8, 14.0, "trim", axis="y", depth=1.2, verts=12, name="valve")
    k.box(9.0, 13.0, 11.4, 13.4, 0.5, "glow_red", 0.1, name="valve_knob")
    k.tube([(10.2, 12.9, 0.0), (9.6, 11.6, 0.8), (8.4, 11.2, 1.6)], 0.28, "rubber", name="hose")

    # the sight
    rod(k, (1.5, 12.6), (1.5, 21.0), 0.8, "trim", name="sight_rod")
    k.sphere(1.5, 16.3, 0.7, "glow_red", name="sight_bead")
    k.box(0.0, 17.9, 3.4, 18.9, 1.0, "pale_blue", 0.25, name="cross_bar")
    k.box(0.8, 20.2, 3.0, 26.6, 1.8, "pale_blue", 0.4, name="sight_post")
    k.groove(0.9, 23.2, 2.9, 23.35, 0.9, "steel_dark", name="post_seam")
    k.box(2.8, 21.6, 4.4, 23.0, 1.2, "steel_dark", 0.2, name="clamp")
    k.screw(1.9, 21.6, 0.9, 0.3, "trim")

    # the breech drum
    breech = k.cyl(0.4, 26.6, 8.6, 35.8, "yellow", axis="x", depth=5.4, verts=36, name="breech")
    for x in (0.0, 8.2):
        k.cyl(x, 26.9, x + 0.7, 35.5, "trim", axis="x", depth=5.0, verts=36, name="breech_rim")
    recess(k, breech, 2.4, 28.2, 7.4, 33.8, 2.7, 0.6)
    k.box(2.4, 28.2, 7.4, 33.8, 0.3, "window", 0.1, z=2.15, name="window")
    for a, b, c, d in ((2.2, 27.9, 7.6, 28.3), (2.2, 33.7, 7.6, 34.1), (2.1, 27.9, 2.5, 34.1), (7.3, 27.9, 7.7, 34.1)):
        k.box(a, b, c, d, 0.3, "trim", 0.0, z=2.75, name="window_frame")
    k.box(3.8, 29.0, 5.2, 33.0, 0.5, "glow_red", 0.15, z=2.35, name="charge_bar")
    for y in (29.6, 30.8, 32.0):
        k.groove(3.8, y, 5.2, y + 0.1, 2.6, "black", name="charge_tick")
    k.cyl(6.2, 30.2, 7.2, 31.8, "glow_green", axis="z", depth=0.4, z=2.4, verts=16, bevel=0.05, name="ready_light")
    for x, y in ((1.5, 29.0), (1.5, 33.2)):
        k.cyl(x - 0.4, y - 0.4, x + 0.4, y + 0.4, "trim", axis="z", depth=0.4, z=2.45, verts=6, bevel=0.05, name="bolt")
    k.box(3.4, 34.6, 8.0, 36.8, 3.6, "yellow", 0.6, name="breech_foot")

    # the grip
    k.shape([(8.0, 27.6), (11.0, 28.2), (14.5, 29.8), (16.2, 31.0), (16.2, 35.4), (13.2, 35.4), (8.0, 34.0)], 3.0, "navy",
            0.5, name="grip")
    for i, x in enumerate((8.8, 10.7, 12.6, 14.5)):
        top = 28.1 + i * 0.75
        k.cyl(x - 0.15, top, x + 1.35, 34.6 + (0.6 if i == 3 else 0.0), "yellow", axis="y", depth=3.8, verts=12, bevel=0.1,
              name="grip_rib")
    k.tube([(9.0, 35.0, 0.6), (9.8, 36.0, 0.6), (11.0, 35.6, 0.6)], 0.3, "trim", name="trigger")

    # the stand
    k.box(4.8, 35.8, 8.6, 38.6, 2.2, "pale_blue", 0.5, name="apex")
    k.cyl(6.1, 36.6, 7.3, 37.8, "trim", axis="z", depth=2.6, verts=12, bevel=0.1, name="hinge_bolt")
    rod(k, (6.0, 38.0), (1.8, 45.6), 1.4, "pale_blue", name="leg")
    rod(k, (7.4, 38.0), (11.6, 45.8), 1.4, "pale_blue", name="leg")
    rod(k, (3.0, 44.6), (10.6, 44.6), 1.0, "pale_blue", name="brace")
    for x in (3.4, 10.2):
        k.cyl(x - 0.5, 44.0, x + 0.5, 45.2, "trim", axis="y", depth=1.4, verts=12, bevel=0.1, name="brace_clamp")
    for x0, y0 in ((0.0, 45.0), (10.0, 45.2)):
        k.box(x0, y0, x0 + 3.4, y0 + 1.7, 2.4, "pale_blue", 0.5, name="foot")
        k.box(x0 + 0.2, y0 + 1.6, x0 + 3.2, y0 + 2.3, 2.2, "rubber", 0.25, name="foot_pad")
