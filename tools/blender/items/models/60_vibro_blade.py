"""Vibro Blade: a long tapering spike of glittering glassy cyan, built of stacked serrated tiers whose facets twist round it and
shaded deep blue on its right, pointing straight up out of a glassy cyan bulb with a glowing core and a pale collar
where the spike enters it. Below the bulb a pale ice-white exoskeletal grip: a cross bar, a jointed tube curling down
the left like a hook to a tapered tip, a short thumb stub, and a comb of short upright prongs with rounded ends along
the bottom right, set in a palm block."""
import bmesh, math


def finger(k, pts, r, mat, joint="ice_mid", name="finger", tip=True):
    """A smooth tubular finger through (x, y, z) points, a swollen joint at every inner point and a tapered tip."""
    k.tube(pts, r, mat, name=name)
    for p in pts[1:-1]:
        k.sphere(p[0], p[1], r * 1.12, joint, z=p[2], rings=12, name=name + "_joint")
    if tip:
        e, q = pts[-1], pts[-2]
        k.tube([e, (e[0] + (e[0] - q[0]) * 0.15, e[1] + (e[1] - q[1]) * 0.15, e[2])], r * 0.75, mat, name=name + "_tip")


def spike(k, cx, y0, y1, r, mat, turns=3.0, n=8, name="spike"):
    """A cone from its point (cx, y0) to base radius r at y1: stacked serrated tiers, their facets twisting round."""
    bm = bmesh.new()
    steps = 26
    rings = []
    for i in range(steps + 1):
        t = i / steps
        y = y0 + (y1 - y0) * t
        rad = r * t ** 0.85 * (1.0 if i % 2 else 0.84)
        tw = turns * 2 * math.pi * t
        if i == 0:
            rings.append([bm.verts.new(k.to3(cx, y, 0))])
            continue
        ring = []
        for j in range(2 * n):
            a = tw + math.pi * j / n
            s = 1.0 if j % 2 == 0 else 0.8
            ring.append(bm.verts.new(k.to3(cx + rad * s * math.cos(a), y, rad * s * math.sin(a))))
        rings.append(ring)
    m = 2 * n
    for ra, rb in zip(rings, rings[1:]):
        for j in range(m):
            jj = (j + 1) % m
            if len(ra) == 1:
                bm.faces.new((ra[0], rb[jj], rb[j]))
            else:
                bm.faces.new((ra[j], ra[jj], rb[jj], rb[j]))
    bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return k._obj(name, bm, mat, False, 0.0)


def build(k):
    k.material("ice", (240, 253, 255), 0.0, 0.35, 0.12)
    k.material("ice_mid", (150, 228, 250), 0.0, 0.35, 0.08)
    m = k.material("dome", (0, 150, 225), 0.0, 0.06, 0.12)
    m.node_tree.nodes["Principled BSDF"].inputs["Transmission Weight"].default_value = 0.05
    m.node_tree.nodes["Principled BSDF"].inputs["Coat Weight"].default_value = 1.0
    m = k.material("blade", (80, 205, 250), 0.4, 0.1, 0.15)
    m.node_tree.nodes["Principled BSDF"].inputs["Coat Weight"].default_value = 1.0
    k.material("core", (140, 240, 255), 0.0, 0.3, 0.5)
    cx = 16.0
    spike(k, cx, 0.2, 24.0, 5.4, "blade", turns=0.6, n=5)
    k.lathe([(20.8, 0.0), (21.6, 3.2), (23.4, 5.4), (26.0, 6.4), (28.8, 6.2), (31.4, 5.0), (33.4, 2.6), (34.2, 0.0)],
            cx - 0.2, "dome", verts=48, name="bulb")
    k.sphere(cx - 0.2, 28.0, 2.2, "core", z=-1.0, name="core")
    k.torus(cx - 0.1, 23.0, 4.7, 0.35, "ice", axis="y", name="collar")
    k.sphere(12.2, 26.6, 0.9, "white", z=4.6, squash=0.5, name="glint")
    # the grip
    finger(k, [(10.8, 34.8, 0.8), (16.0, 34.6, 1.0), (21.8, 34.8, 0.8)], 1.4, "ice_mid", joint="ice", name="bar",
           tip=False)
    finger(k, [(12.0, 35.2, 1.0), (7.8, 35.8, 1.0), (6.8, 38.6, 0.8), (9.6, 41.0, 0.6), (11.0, 44.0, 0.4),
               (13.2, 45.6, 0.2)], 1.45, "ice", name="hook")
    finger(k, [(14.4, 35.6, 1.4), (13.8, 38.2, 1.4)], 1.3, "ice", name="stub")
    k.box(15.8, 35.8, 23.6, 39.6, 2.4, "ice_mid", 0.6, name="palm")
    for i, x in enumerate((16.8, 18.6, 20.4, 22.2)):
        yb = 45.4 - (0.6 if i % 2 else 0.0)
        k.tube([(x, 37.0, 0.6), (x, yb, 0.6)], 0.85, "ice", name="prong")
        k.sphere(x, yb, 0.92, "ice", z=0.6, rings=10, name="prong_end")
        k.torus(x, 40.0, 0.85, 0.16, "ice_mid", axis="y", name="prong_band")
    finger(k, [(23.8, 36.2, 0.2), (24.5, 41.0, 0.2), (24.5, 45.6, 0.2)], 0.85, "ice", name="prong_end")
