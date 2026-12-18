"""Thermic Lance: the lighter lance. A tapering copper-orange shaft with a white-hot point, banded by four flanged
gold collars with a small dark vent under each, seated by a gold ring in a glassy cyan dome with a gold rim. Below
it a compact pale ice-white exoskeletal gauntlet: smooth tubular fingers swelling at their knuckle joints, curling
down and in like a claw to tapered tips, joined across the top by a knuckle bar."""


def finger(k, pts, r, mat, joint="ice_mid", name="finger"):
    """A smooth tubular finger through (x, y, z) points, a swollen joint at every inner point and a tapered tip."""
    k.tube(pts, r, mat, name=name)
    for p in pts[1:-1]:
        k.sphere(p[0], p[1], r * 1.12, joint, z=p[2], rings=12, name=name + "_joint")
    k.sphere(pts[0][0], pts[0][1], r * 1.1, mat, z=pts[0][2], rings=12, name=name + "_root")
    e, q = pts[-1], pts[-2]
    k.tube([e, (e[0] + (e[0] - q[0]) * 0.18, e[1] + (e[1] - q[1]) * 0.18, e[2])], r * 0.75, mat, name=name + "_tip")


def lance(k, cx, y_tip, y_base, rings):
    k.lathe([(y_tip + 0.2, 0.0), (y_tip + 1.0, 0.9), (y_tip + 3.1, 1.6), (y_tip + 6.1, 2.2), (y_base, 2.6)], cx, "lance",
            verts=40, name="lance")
    k.lathe([(y_tip, 0.0), (y_tip + 0.8, 0.6), (y_tip + 2.0, 1.0)], cx, "lance_tip", name="tip")
    k.torus(cx, y_tip + 2.0, 1.25, 0.12, "glow_orange", axis="y", tube_verts=6, name="tip_ring")
    for y in rings:
        rr = 1.6 + (y - y_tip - 3.1) / (y_base - y_tip - 3.1) * 1.0
        k.lathe([(y - 0.55, rr), (y - 0.4, rr + 1.0), (y - 0.25, rr + 1.6), (y + 0.25, rr + 1.6), (y + 0.4, rr + 1.0),
                 (y + 0.55, rr)], cx, "ring_gold", verts=40, name="ring")
        k.torus(cx, y, rr + 1.6, 0.07, "gold_dark", axis="y", tube_verts=6, name="ring_groove")
        k.box(cx - 0.35, y + 1.1, cx + 0.35, y + 2.5, 0.4, "gunmetal", 0.12, z=rr + 0.1, name="vent")


def build(k):
    k.material("ice", (240, 253, 255), 0.0, 0.35, 0.12)
    k.material("ice_mid", (150, 228, 250), 0.0, 0.35, 0.08)
    m = k.material("dome", (0, 150, 225), 0.0, 0.06, 0.12)
    m.node_tree.nodes["Principled BSDF"].inputs["Transmission Weight"].default_value = 0.05
    m.node_tree.nodes["Principled BSDF"].inputs["Coat Weight"].default_value = 1.0
    k.material("lance", (236, 112, 22), 0.75, 0.3, 0.2)
    k.material("ring_gold", (255, 226, 40), 0.8, 0.22, 0.15)
    k.material("lance_tip", (255, 150, 30), 0.0, 0.3, 3.0)
    k.material("core", (140, 240, 255), 0.0, 0.3, 0.45)
    cx = 15.2
    lance(k, cx, 5.4, 25.5, (10.6, 14.6, 18.6, 22.6))
    k.lathe([(23.8, 2.6), (24.2, 3.4), (25.0, 3.6), (25.4, 3.0)], cx, "ring_gold", name="seat")
    k.lathe([(24.4, 0.0), (24.8, 3.4), (26.2, 5.4), (28.4, 6.6), (31.0, 7.0), (32.2, 6.8), (32.8, 0.0)], cx, "dome",
            verts=48, name="dome")
    k.sphere(cx, 29.6, 2.0, "core", z=-1.0, name="core")
    k.torus(cx, 32.2, 6.8, 0.4, "ring_gold", axis="y", name="dome_rim")
    k.sphere(11.8, 27.6, 0.9, "white", z=4.2, squash=0.5, name="glint")
    r = 1.6
    k.shape([(9.0, 33.2), (23.6, 33.2), (22.4, 40.8), (16.0, 42.6), (10.0, 39.6)], 1.6, "ice_mid", 0.5, z=-0.6, smooth=True, name="palm")
    finger(k, [(10.8, 33.4, 1.2), (8.4, 34.8, 1.2), (7.4, 37.4, 1.0), (10.4, 41.6, 0.8), (13.0, 44.4, 0.4)], r, "ice",
           name="finger_l")
    finger(k, [(12.8, 33.8, 1.8), (11.6, 36.8, 1.8), (13.6, 39.0, 1.4)], r, "ice", name="finger_2")
    finger(k, [(16.0, 33.8, 1.8), (15.8, 37.2, 1.8), (17.0, 41.8, 1.2), (19.0, 44.8, 0.6)], r, "ice", name="finger_3")
    finger(k, [(20.4, 33.4, 1.2), (22.0, 36.6, 0.8), (21.8, 41.4, 0.6), (20.6, 44.2, 0.4)], r, "ice", name="finger_4")
    finger(k, [(23.6, 33.6, 0.4), (23.8, 38.8, 0.2), (23.2, 41.0, 0.2)], 0.9, "ice", name="finger_5")
    finger(k, [(9.4, 34.2, 1.8), (14.0, 35.0, 2.6), (19.0, 34.4, 2.2), (23.6, 33.8, 0.6)], 0.75, "ice_mid", joint="ice",
           name="knuckle")
