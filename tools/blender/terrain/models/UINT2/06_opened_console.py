"""An alien sub's console, opened up: the pale-cyan casing of the navigation console, its top rounded down to the
back, a gold trim band over its front edge and down its east end, and two gold grab handles on its east side; its
front is off, the panel opened along the west end, showing the dark-blue works inside: racked modules, bronze cable
runs and conduits, orange lamps glowing among them."""
import math

import bmesh
from mathutils import Matrix


def _extrude(k, prof, e0, e1, mat, bevel=0.01, name="body"):
    """A solid with the outline prof ((s, u) points, in order round it) running from e0 to e1."""
    bm = bmesh.new()
    a = [bm.verts.new(k.to3(e0, s, u)) for s, u in prof]
    b = [bm.verts.new(k.to3(e1, s, u)) for s, u in prof]
    bm.faces.new(a)
    bm.faces.new(b)
    n = len(prof)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((a[i], a[j], b[j], b[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return k._obj(name, bm, mat, True, bevel, 3)


def _tilt(k, obj, e, s, u, rx, ry=0.0, rz=0.0):
    c = k.to3(e, s, u)
    rot = Matrix.Rotation(math.radians(rz), 4, "Z") @ Matrix.Rotation(math.radians(ry), 4, "Y") @ \
        Matrix.Rotation(math.radians(rx), 4, "X")
    obj.matrix_world = Matrix.Translation(c) @ rot @ Matrix.Translation(-c) @ obj.matrix_world
    return obj



TOP = [(0.92, 0.78), (0.82, 0.795), (0.70, 0.78), (0.56, 0.74), (0.42, 0.69), (0.28, 0.62), (0.17, 0.56), (0.10, 0.51)]


def _top_at(s):
    for (s0, u0), (s1, u1) in zip(TOP, TOP[1:]):
        if s1 <= s <= s0:
            return u0 + (u1 - u0) * (s0 - s) / (s0 - s1)
    return TOP[-1][1]


def build(k):
    k.material("casing", (110, 206, 232), 0.3, 0.3)
    k.material("casing_light", (196, 238, 248), 0.25, 0.25)
    k.material("casing_dark", (36, 140, 186), 0.35, 0.35)
    k.material("trim", (214, 196, 60), 0.8, 0.28)
    k.material("trim_dark", (170, 150, 10), 0.8, 0.35)
    k.material("works", (2, 40, 130), 0.4, 0.4)
    k.material("works_mid", (20, 96, 160), 0.45, 0.4)
    k.material("cable", (124, 84, 58), 0.5, 0.5)
    k.material("conduit", (190, 104, 30), 0.7, 0.35)
    k.material("lamp", (240, 100, 10), 0.1, 0.4, 1.2)
    k.material("lamp_white", (240, 250, 255), 0.0, 0.3, 1.2)
    e0, e1, s0, s1, sb = 0.0, 0.92, 0.10, 0.92, 0.62
    # the back half of the casing, whole
    _extrude(k, [(sb, 0.0)] + [p for p in TOP if p[0] <= sb] + [(s0, 0.0)], e0, e1, "casing", 0.02, "casing")
    k.block(e0 - 0.01, s0 - 0.01, 0.0, e1 + 0.01, s1 + 0.01, 0.03, "casing_dark", 0.006, "plinth")
    # the front half: only its east end, its top and the gold-trimmed front edge are left on
    front = [(s1, 0.0)] + [p for p in TOP if p[0] > sb] + [(sb, _top_at(sb)), (sb, 0.0)]
    _extrude(k, front, 0.76, e1, "casing", 0.02, "end")
    top = [(s1, 0.66), (s1, 0.78)] + [p for p in TOP if sb < p[0] < s1] + [(sb, _top_at(sb)), (sb, 0.66)]
    _extrude(k, top, 0.24, 0.77, "casing", 0.015, "lid")
    _extrude(k, [(s1 - 0.005, 0.03), (s1 - 0.005, 0.775), (0.81, 0.79), (0.81, 0.03)], e1 - 0.01, e1 + 0.012, "trim", 0.004,
             "trim_end")
    _extrude(k, [(s1 + 0.004, 0.70), (s1 + 0.004, 0.786), (0.86, 0.796), (0.86, 0.70)], 0.23, e1 + 0.004, "trim", 0.006, "trim")
    # a low end wall at the west, where the panel was opened
    _extrude(k, [(s1, 0.0), (s1, 0.42), (0.80, 0.46), (sb, 0.50), (sb, 0.0)], e0, 0.06, "casing_dark", 0.01, "west_wall")
    # the works: a dark rack at the back of the opening, modules in it, cables and conduits across it
    k.block(0.06, sb - 0.01, 0.03, 0.76, sb + 0.02, 0.70, "works", 0.004, "rack")
    for i, (ea, eb, ua, ub) in enumerate(((0.08, 0.3, 0.06, 0.2), (0.34, 0.52, 0.06, 0.26), (0.56, 0.74, 0.06, 0.18),
                                          (0.1, 0.26, 0.3, 0.46), (0.42, 0.72, 0.36, 0.5), (0.1, 0.4, 0.54, 0.66))):
        k.block(ea, sb + 0.02, ua, eb, sb + 0.12 + 0.04 * (i % 2), ub, "works_mid" if i % 2 else "works", 0.008, "module")
        k.ball(eb - 0.04, sb + 0.13 + 0.04 * (i % 2), ub - 0.04, 0.018, "lamp" if i != 2 else "lamp_white", name="lamp")
    for u, c in ((0.24, "cable"), (0.29, "conduit"), (0.52, "cable"), (0.33, "cable")):
        k.pipe([(0.05, 0.84, u - 0.05), (0.2, 0.78, u), (0.5, 0.72, u + 0.02), (0.75, 0.7, u)], 0.016, c, "cable")
    k.pipe([(0.06, 0.9, 0.05), (0.12, 0.86, 0.2), (0.18, 0.8, 0.36), (0.3, 0.74, 0.44)], 0.02, "conduit", "conduit")
    k.pipe([(0.3, 0.88, 0.04), (0.33, 0.8, 0.14), (0.4, 0.72, 0.3), (0.45, 0.7, 0.6)], 0.014, "cable", "cable")
    for e, u in ((0.15, 0.12), (0.62, 0.3), (0.26, 0.6), (0.52, 0.12)):
        k.ball(e, 0.76, u, 0.02, "lamp", name="lamp")
    # the grab handles on the east side
    for s in (0.58, 0.25):
        k.block(e1 + 0.03, s - 0.02, 0.2, e1 + 0.06, s + 0.02, 0.47, "trim", 0.01, "handle")
        for u in (0.21, 0.44):
            k.block(e1 - 0.01, s - 0.015, u, e1 + 0.05, s + 0.015, u + 0.025, "trim_dark", 0.005, "handle_stay")
        k.block(e1, s - 0.05, 0.18, e1 + 0.012, s + 0.05, 0.49, "casing_dark", 0.003, "handle_plate")
    for s in (0.34, 0.5): # seams across the top
        u = _top_at(s)
        _extrude(k, [(s + 0.012, u - 0.02), (s + 0.012, u + 0.008), (s - 0.012, _top_at(s - 0.012) + 0.008),
                     (s - 0.012, u - 0.02)], e0 - 0.004, e1 + 0.004, "casing_dark", 0.0, "seam")
