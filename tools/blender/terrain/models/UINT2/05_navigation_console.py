"""The alien sub's navigation console: a big pale-cyan casing whose top curves down from a high back to a low front,
a dark-blue star-chart screen set in the slope with yellow lights on it; a gold trim band over its back edge and down
its east end, a louvred vent in its front, and two gold grab handles on its east side."""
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


TOP = [(0.95, 0.40), (0.91, 0.48), (0.84, 0.55), (0.74, 0.61), (0.62, 0.655), (0.48, 0.685), (0.34, 0.70), (0.16, 0.71)]


def _top_at(s):
    for (s0, u0), (s1, u1) in zip(TOP, TOP[1:]):
        if s1 <= s <= s0:
            return u0 + (u1 - u0) * (s0 - s) / (s0 - s1)
    return TOP[-1][1]


def build(k):
    k.material("casing", (120, 214, 236), 0.3, 0.3)
    k.material("casing_light", (196, 238, 248), 0.25, 0.25)
    k.material("casing_dark", (40, 150, 190), 0.35, 0.35)
    k.material("trim", (214, 196, 60), 0.8, 0.28)
    k.material("trim_dark", (170, 150, 10), 0.8, 0.35)
    k.material("screen", (0, 36, 130), 0.2, 0.15)
    k.material("star", (250, 220, 60), 0.0, 0.3, 1.5)
    k.material("vent", (20, 90, 150), 0.4, 0.4)
    e0, e1, s0, s1 = 0.08, 1.0, 0.16, 0.95
    prof = [(s1, 0.0)] + TOP + [(s0, 0.0)]
    _extrude(k, prof, e0, e1, "casing", 0.02, "casing")
    _extrude(k, [(s1 + 0.01, 0.0), (s1 + 0.01, 0.03), (s0 - 0.01, 0.03), (s0 - 0.01, 0.0)], e0 - 0.01, e1 + 0.01,
             "casing_dark", 0.006, "plinth")
    # the gold trim over the back edge and down the east end
    band = [(0.29, 0.0), (0.29, _top_at(0.29) + 0.012), (0.24, 0.712), (0.155, 0.722), (0.155, 0.0)]
    _extrude(k, band, e0 - 0.008, e1 + 0.008, "trim", 0.008, "trim")
    for u in (0.2, 0.45): # its seams
        _extrude(k, [(0.29, u), (0.29, u + 0.012), (0.15, u + 0.012), (0.15, u)], e1, e1 + 0.012, "trim_dark", 0.0, "trim_seam")
    # the panel seams across the slope
    for s in (0.42, 0.78):
        u = _top_at(s)
        _extrude(k, [(s + 0.012, u - 0.02), (s + 0.012, u + 0.008), (s - 0.012, _top_at(s - 0.012) + 0.008),
                     (s - 0.012, u - 0.02)], e0 - 0.004, e1 + 0.004, "casing_dark", 0.0, "seam")
    # the star-chart screen, set in the slope
    sc, ec = 0.72, 0.46
    uc = _top_at(sc)
    slope = math.degrees(math.atan2((_top_at(sc - 0.1) - _top_at(sc + 0.1)) * 2.4, 0.2 * 2.0))
    frame = k.block(ec - 0.2, sc - 0.17, uc - 0.02, ec + 0.2, sc + 0.17, uc + 0.012, "casing", 0.01, "screen_frame")
    glass = k.block(ec - 0.17, sc - 0.14, uc - 0.01, ec + 0.17, sc + 0.14, uc + 0.018, "screen", 0.004, "screen")
    parts = [frame, glass]
    for de, ds in ((-0.08, -0.06), (0.05, -0.08), (0.1, 0.05), (-0.03, 0.07), (-0.12, 0.08), (0.12, -0.02)):
        parts.append(k.ball(ec + de, sc + ds, uc + 0.02, 0.018, "star", 0.5, "star"))
    for p in parts:
        _tilt(k, p, ec, sc, uc, slope)
    # the louvred vent in the front
    k.block(0.16, s1 - 0.01, 0.03, 0.70, s1 + 0.012, 0.23, "vent", 0.004, "vent")
    for i in range(5):
        u = 0.05 + i * 0.037
        k.block(0.17, s1, u, 0.69, s1 + 0.03, u + 0.018, "casing_light", 0.004, "louvre")
    for e in (0.30, 0.43, 0.56):
        k.block(e, s1, 0.03, e + 0.02, s1 + 0.035, 0.23, "casing_dark", 0.003, "louvre_rib")
    # the grab handles on the east side
    for s in (0.84, 0.60):
        k.block(e1 + 0.03, s - 0.02, 0.22, e1 + 0.06, s + 0.02, 0.48, "trim", 0.01, "handle")
        for u in (0.23, 0.45):
            k.block(e1 - 0.01, s - 0.015, u, e1 + 0.05, s + 0.015, u + 0.025, "trim_dark", 0.005, "handle_stay")
        k.block(e1, s - 0.05, 0.2, e1 + 0.012, s + 0.05, 0.5, "casing_dark", 0.003, "handle_plate")
