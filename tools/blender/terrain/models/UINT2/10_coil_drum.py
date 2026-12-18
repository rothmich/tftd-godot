"""An alien sub's coil drum: a squat bronze-and-orange drum on a tapered foot, wound round with ribbed teal coils and
held by upright teal straps, small yellow lamps glowing between the windings; its gold lid has a glowing pale-green
hatch near its edge."""
import math

import bmesh
from mathutils import Vector


def _hoop(k, e, s, u, big, small, mat, name="hoop", n=48, m=10, squash=1.0):
    """A ring lying flat round the upright line at (e, s), height u: big its radius, small its tube's, in tiles."""
    bm = bmesh.new()
    c = k.to3(e, s, u)
    rings = []
    for i in range(n):
        a = 2 * math.pi * i / n
        rings.append([bm.verts.new(c + Vector(((big + small * math.cos(2 * math.pi * j / m)) * 2.0 * math.cos(a),
                                                (big + small * math.cos(2 * math.pi * j / m)) * 2.0 * math.sin(a),
                                                small * squash * 2.4 * math.sin(2 * math.pi * j / m)))) for j in range(m)])
    for i in range(n):
        ra, rb = rings[i], rings[(i + 1) % n]
        for j in range(m):
            bm.faces.new((ra[j], ra[(j + 1) % m], rb[(j + 1) % m], rb[j]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return k._obj(name, bm, mat, True, 0.0)


def _at(c, r, a, u):
    return (c + r * math.cos(math.radians(a)), c + r * math.sin(math.radians(a)), u)


def _strap(k, c, a, mat):
    """An upright flat strap held on the coils, its face turned outward at a degrees."""
    ca, sa = math.cos(math.radians(a)), math.sin(math.radians(a))
    w, r0, r1 = 0.035, 0.465, 0.505
    pts = [(c + ca * r0 - sa * w, c + sa * r0 + ca * w), (c + ca * r1 - sa * w, c + sa * r1 + ca * w),
           (c + ca * r1 + sa * w, c + sa * r1 - ca * w), (c + ca * r0 + sa * w, c + sa * r0 - ca * w)]
    return k.prism(pts, 0.16, 0.93, mat, 0.008, "strap")


def build(k):
    k.material("teal", (28, 190, 176), 0.45, 0.3)
    k.material("teal_dark", (16, 130, 148), 0.5, 0.38)
    k.material("core", (196, 112, 30), 0.7, 0.38)
    k.material("core_dark", (89, 74, 74), 0.6, 0.45)
    k.material("lid", (226, 150, 10), 0.8, 0.3)
    k.material("lamp", (250, 210, 40), 0.1, 0.4, 1.2)
    k.material("hatch", (200, 240, 80), 0.1, 0.3, 1.0)
    c = 0.5
    k.turned(c, c, [(0.0, 0.08), (0.03, 0.10), (0.11, 0.36), (0.16, 0.45), (0.16, 0.0)], "core_dark", 48, name="foot")
    k.turned(c, c, [(0.15, 0.44), (0.92, 0.44), (0.92, 0.0)], "core", 48, name="core")
    for i in range(24): # the core's dark grooves behind the coils
        a = i * 15 + 7.5
        k.bar(_at(c, 0.442, a, 0.17), _at(c, 0.442, a, 0.91), 0.006, "core_dark", name="groove")
    for j, u in enumerate((0.22, 0.35, 0.48, 0.61, 0.74, 0.88)): # the coils
        _hoop(k, c, c, u, 0.455, 0.03, "teal", squash=0.75)
        for i in range(8): # and a lamp in each winding
            if j < 5:
                a = i * 45 + (22.5 if j % 2 else 0) + 10
                k.ball(*_at(c, 0.447, a, u + 0.065), 0.016, "lamp", name="lamp")
    for a in (45, 165, 285): # the straps
        _strap(k, c, a, "teal")
        for u in (0.25, 0.5, 0.75):
            k.ball(*_at(c, 0.50, a, u), 0.016, "teal_dark", name="bolt")
    k.turned(c, c, [(0.90, 0.47), (0.94, 0.47), (0.96, 0.44), (0.98, 0.32), (0.99, 0.0)], "lid", 48, name="lid")
    k.turned(0.30, 0.64, [(0.94, 0.11), (0.985, 0.11), (0.995, 0.09), (0.995, 0.0)], "core", 24, name="hatch_rim")
    k.turned(0.30, 0.64, [(0.98, 0.085), (1.0, 0.08), (1.005, 0.0)], "hatch", 24, name="hatch")
    k.turned(c, c, [(0.98, 0.08), (1.01, 0.07), (1.015, 0.0)], "core", 24, name="lid_boss")
