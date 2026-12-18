"""M.C. Disrupter: an upright alien jewel-rod: a cyan crystal cap at the top, a gold collar, a large cut cyan crystal held
in an oval gold cage, a second gold collar with two red studs, and a cyan crystal foot."""
import bmesh
from mathutils import Vector


def gem(k, cx, cy, rx, ry, depth, mat, name="gem"):
    """A cut gem: an octagonal outline with a raised table facing the viewer."""
    import math
    bm = bmesh.new()
    n = 8
    ring_b, ring_t = [], []
    for i in range(n):
        a = 2 * math.pi * (i + 0.5) / n
        ring_b.append(bm.verts.new(k.to3(cx + rx * math.cos(a), cy + ry * math.sin(a), -depth / 2)))
        ring_t.append(bm.verts.new(k.to3(cx + rx * math.cos(a), cy + ry * math.sin(a), depth * 0.1)))
    top = [bm.verts.new(k.to3(cx + 0.5 * rx * math.cos(2 * math.pi * (i + 0.5) / n),
                               cy + 0.5 * ry * math.sin(2 * math.pi * (i + 0.5) / n), depth / 2)) for i in range(n)]
    bm.faces.new(list(reversed(ring_b)))
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((ring_b[i], ring_b[j], ring_t[j], ring_t[i]))
        bm.faces.new((ring_t[i], ring_t[j], top[j], top[i]))
    bm.faces.new(top)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return k._obj(name, bm, mat, False, 0.0)


def oval_ring(k, cx, cy, rx, ry, r, mat, name="ring", n=40, m=12):
    """A ring (torus) of tube radius r round an ellipse in the picture plane."""
    import math
    bm = bmesh.new()
    rings = []
    for i in range(n):
        a = 2 * math.pi * i / n
        c, s = math.cos(a), math.sin(a)
        nx, ny = c / rx, s / ry
        l = math.hypot(nx, ny)
        nx, ny = nx / l, ny / l
        rings.append([bm.verts.new(k.to3(cx + rx * c + r * math.cos(b) * nx, cy + ry * s + r * math.cos(b) * ny,
                                         r * math.sin(b) * 0.8)) for b in (2 * math.pi * j / m for j in range(m))])
    for i in range(n):
        a, b = rings[i], rings[(i + 1) % n]
        for j in range(m):
            jj = (j + 1) % m
            bm.faces.new((a[j], a[jj], b[jj], b[j]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return k._obj(name, bm, mat, True, 0.0)


def build(k):
    k.material("crystal", (40, 200, 240), 0.2, 0.12, 0.35)
    k.material("amber", (250, 180, 20), 0.45, 0.3, 0.1)
    cx = 8.0
    gem(k, cx, 6.2, 3.6, 2.4, 3.0, "crystal", "cap")
    k.lathe([(8.0, 3.0), (9.0, 5.6), (11.5, 6.2), (13.6, 5.0), (14.6, 3.2)], cx, "amber", squash=0.7, name="collar_top")
    # the oval cage
    oval_ring(k, cx, 22.6, 5.6, 7.8, 1.9, "amber", "cage")
    gem(k, cx, 22.6, 3.8, 7.0, 4.4, "crystal", "crystal")
    k.sphere(cx - 5.9, 22.0, 0.7, "white", z=1.2, name="shine_l")
    k.sphere(cx + 5.9, 22.0, 0.7, "white", z=1.2, name="shine_r")
    k.lathe([(30.6, 3.0), (31.8, 5.6), (33.6, 6.2), (35.6, 4.8), (36.4, 3.0)], cx, "amber", squash=0.7, name="collar_low")
    k.box(cx - 2.4, 33.0, cx + 0.6, 34.0, 0.6, "white", 0.1, z=3.0, name="shine")
    for x in (cx - 3.0, cx + 1.6):
        k.sphere(x, 35.6, 0.8, "glow_red", z=2.6, name="stud")
    gem(k, cx, 38.6, 3.4, 2.6, 3.0, "crystal", "foot")
