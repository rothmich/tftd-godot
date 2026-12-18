"""Heavy Thermic Lance: an alien cutting lance pointing up. Its tapering copper-orange shaft ends in a white-hot
point and is banded by four flanged gold collars, a small dark vent under each; a gold ring seats it in a glassy cyan
dome with a gold rim. Below the dome a pale ice-white exoskeletal gauntlet: smooth tubular fingers curling down like
a claw, swelling at their knuckle joints and ending in tapered tips, braced across by a knuckle bar; off to the right
a strut standing on its own, topped by a glassy cyan ball."""
import math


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
    cx = 14.6
    lance(k, cx, 1.4, 21.5, (6.6, 10.6, 14.6, 18.6))
    k.lathe([(19.8, 2.6), (20.2, 3.4), (21.0, 3.6), (21.4, 3.0)], cx, "ring_gold", name="seat")
    # the dome
    k.lathe([(20.6, 0.0), (21.0, 3.4), (22.4, 5.4), (24.6, 6.4), (27.4, 6.8), (28.6, 6.6), (29.2, 0.0)], cx, "dome",
            verts=48, name="dome")
    k.sphere(cx, 26.0, 2.0, "core", z=-1.0, name="core")
    k.torus(cx, 28.6, 6.6, 0.4, "ring_gold", axis="y", name="dome_rim")
    k.sphere(11.2, 23.8, 0.9, "white", z=4.2, squash=0.5, name="glint")
    # the gauntlet's fingers
    r = 1.6
    k.shape([(8.0, 28.4), (21.0, 28.4), (20.4, 37.0), (14.0, 41.0), (8.4, 37.6)], 1.6, "ice_mid", 0.5, z=-0.6, smooth=True, name="palm")
    finger(k, [(9.8, 28.6, 1.0), (6.6, 30.4, 1.2), (6.6, 37.6, 1.0), (10.6, 44.0, 0.6), (12.8, 44.6, 0.4)], r, "ice",
           name="finger_l")
    finger(k, [(12.4, 29.0, 1.8), (10.6, 31.6, 1.8), (11.0, 37.8, 1.4), (12.8, 40.0, 1.0)], r, "ice", name="finger_2")
    finger(k, [(15.6, 29.2, 1.8), (15.4, 33.4, 1.8), (15.8, 42.4, 1.0), (17.8, 45.4, 0.6)], r, "ice", name="finger_3")
    finger(k, [(19.0, 28.6, 1.0), (19.4, 34.4, 0.8), (21.4, 36.6, 0.4), (19.8, 42.2, 0.4)], r, "ice", name="finger_4")
    finger(k, [(10.2, 33.6, 1.8), (13.8, 35.4, 2.6), (17.6, 33.4, 2.0)], 0.75, "ice_mid", joint="ice", name="knuckle")
    # the strut on the right
    k.sphere(24.6, 25.6, 2.3, "dome", name="strut_ball")
    k.torus(24.7, 27.6, 1.2, 0.3, "ring_gold", axis="y", name="strut_collar")
    k.sphere(23.7, 24.7, 0.55, "white", z=1.8, squash=0.5, name="strut_glint")
    finger(k, [(24.8, 28.2, 0.0), (25.2, 33.0, 0.0), (24.0, 37.0, 0.0), (24.8, 40.4, 0.0)], 1.0, "ice", name="strut")
    finger(k, [(19.8, 36.2, 0.4), (22.0, 35.6, 0.2), (24.2, 35.2, 0.0)], 0.8, "ice_mid", joint="ice", name="brace")
