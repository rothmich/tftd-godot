"""Vibro Blade: a long tapering spike of glittering cyan, cut in spiral facets and shaded deep blue on its right,
pointing straight up out of a glassy cyan bulb; below the bulb a pale ice-blue grip: a bent tube curling down the left
like a hook and a comb of short upright prongs along the bottom right."""
import bmesh
from mathutils import Matrix


def rod(k, p0, p1, r, mat, z0=0.0, z1=None, name="rod"):
    """A round bar from picture point p0 to p1 (z0, z1 its depth at either end)."""
    a = k.to3(p0[0], p0[1], z0)
    b = k.to3(p1[0], p1[1], z0 if z1 is None else z1)
    d = b - a
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=16, radius1=r, radius2=r, depth=d.length)
    m = Matrix.Translation((a + b) / 2) @ d.to_track_quat("Z", "Y").to_matrix().to_4x4()
    bmesh.ops.transform(bm, matrix=m, verts=bm.verts)
    return k._obj(name, bm, mat, True, 0.0)


def tube(k, pts, r, mat, name="tube"):
    """A bent bar through picture points (x, y) or (x, y, z), a ball at every bend."""
    pts = [p if len(p) == 3 else (p[0], p[1], 0.0) for p in pts]
    for p, q in zip(pts, pts[1:]):
        rod(k, p[:2], q[:2], r, mat, p[2], q[2], name)
    for p in pts:
        k.sphere(p[0], p[1], r, mat, z=p[2], name=name + "_joint", rings=10)


def spike(k, cx, y0, y1, r, mat, turns=5, n=6, name="spike"):
    """A cone from point (cx, y0) to base radius r at y1, its sides twisted into spiral facets."""
    import math
    bm = bmesh.new()
    steps = 24
    rings = []
    for i in range(steps + 1):
        t = i / steps
        y = y0 + (y1 - y0) * t
        rad = r * t ** 0.9
        tw = turns * 2 * math.pi * t
        if i == 0:
            rings.append([bm.verts.new(k.to3(cx, y, 0))])
            continue
        rings.append([bm.verts.new(k.to3(cx + rad * math.cos(tw + 2 * math.pi * j / n) * (1.0 if j % 2 == 0 else 0.8),
                                        y, rad * math.sin(tw + 2 * math.pi * j / n) * (1.0 if j % 2 == 0 else 0.8)))
                      for j in range(n)])
    for ra, rb in zip(rings, rings[1:]):
        for j in range(n):
            jj = (j + 1) % n
            if len(ra) == 1:
                bm.faces.new((ra[0], rb[jj], rb[j]))
            else:
                bm.faces.new((ra[j], ra[jj], rb[jj], rb[j]))
    bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return k._obj(name, bm, mat, False, 0.0)


def build(k):
    k.material("ice", (200, 240, 255), 0.2, 0.3)
    k.material("ice_mid", (90, 200, 235), 0.2, 0.3)
    k.material("dome", (20, 180, 220), 0.3, 0.15, 0.15)
    k.material("blade", (110, 210, 245), 0.6, 0.18, 0.1)
    cx = 16.0
    spike(k, cx, 0.2, 25.0, 5.2, "blade", turns=3, n=8)
    k.lathe([(20.8, 0.0), (21.6, 3.2), (23.4, 5.4), (26.0, 6.4), (28.8, 6.2), (31.4, 5.0), (33.4, 2.6), (34.2, 0.0)],
            cx - 0.2, "dome", name="bulb")
    k.sphere(12.2, 26.6, 1.0, "white", z=4.6, name="glint")
    # the grip
    tube(k, [(10.8, 34.6, 0.6), (21.8, 34.6, 0.6)], 1.1, "ice_mid", "bar")
    tube(k, [(12.0, 35.0, 1.0), (7.6, 35.6, 1.0), (6.6, 38.6, 0.8), (9.6, 41.0, 0.6), (11.0, 44.4, 0.4), (13.4, 46.0, 0.2)],
         1.1, "ice", "hook")
    tube(k, [(14.4, 35.6, 1.4), (13.6, 38.2, 1.4)], 1.0, "ice", "stub")
    for i, x in enumerate((16.8, 18.6, 20.4, 22.2)):
        tube(k, [(x, 35.6), (x, 45.6 - (0.6 if i % 2 else 0.0))], 0.75, "ice" if i % 2 == 0 else "ice_mid", "prong")
    tube(k, [(23.6, 36.0), (24.4, 41.0), (24.4, 45.8)], 0.7, "ice", "prong_end")
    k.box(16.0, 36.0, 23.4, 39.6, 2.0, "ice_mid", 0.5, name="palm")
