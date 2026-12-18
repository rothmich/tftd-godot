"""An alien sub's monitor station: a pale-cyan housing held up on a single fluted pillar, its big dark-blue screen
facing the front with yellow and orange readouts glowing on it, braced by four slender bronze struts splayed down to
the floor."""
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




def build(k):
    k.material("casing", (150, 226, 242), 0.3, 0.28)
    k.material("casing_light", (220, 246, 252), 0.25, 0.25)
    k.material("casing_dark", (52, 170, 206), 0.35, 0.35)
    k.material("screen", (0, 36, 132), 0.2, 0.15)
    k.material("read_yellow", (240, 220, 40), 0.0, 0.3, 1.4)
    k.material("read_orange", (240, 90, 10), 0.0, 0.3, 1.4)
    k.material("read_teal", (20, 140, 170), 0.0, 0.3, 0.6)
    k.material("strut", (176, 112, 24), 0.75, 0.35)
    k.material("strut_dark", (120, 84, 50), 0.7, 0.45)
    c = 0.5
    # the pillar
    k.turned(c, c, [(0.0, 0.12), (0.03, 0.12), (0.05, 0.08), (0.10, 0.07), (0.44, 0.07), (0.46, 0.09), (0.49, 0.09),
                    (0.49, 0.0)], "casing", 24, name="pillar")
    for i in range(6):
        a = math.radians(i * 60 + 15)
        k.bar((c + 0.072 * math.cos(a), c + 0.072 * math.sin(a), 0.1), (c + 0.072 * math.cos(a), c + 0.072 * math.sin(a), 0.44),
              0.008, "casing_dark", name="flute")
    # the struts: a bronze crossbar under the housing, and from it four legs straight down to the floor
    k.block(0.09, 0.455, 0.47, 0.91, 0.515, 0.505, "strut", 0.008, "crossbar")
    for e, s in ((0.125, 0.47), (0.265, 0.485), (0.72, 0.49), (0.87, 0.5)):
        k.column(e, s, 0.022, 0.03, 0.48, "strut", 16, 0.004, "strut")
        k.column(e, s, 0.026, 0.03, 0.2, "strut_dark", 16, 0.004, "strut_sleeve")
        k.turned(e, s, [(0.0, 0.035), (0.02, 0.035), (0.035, 0.02), (0.035, 0.0)], "strut_dark", 16, name="strut_foot")
    # the housing
    e0, e1, s0, s1, u0, u1 = 0.20, 0.80, 0.27, 0.60, 0.46, 0.72
    first = len(k.parts)
    _extrude(k, [(s1, u0 + 0.03), (s1, u1 - 0.03), (s1 - 0.03, u1), (s0 + 0.03, u1), (s0, u1 - 0.03), (s0, u0 + 0.03),
                 (s0 + 0.03, u0), (s1 - 0.03, u0)], e0, e1, "casing", 0.012, "housing")
    k.block(e0 + 0.03, s1 - 0.01, u0 + 0.025, e1 - 0.03, s1 + 0.012, u1 - 0.025, "casing_light", 0.006, "bezel")
    k.block(e0 + 0.06, s1, u0 + 0.05, e1 - 0.06, s1 + 0.018, u1 - 0.05, "screen", 0.004, "screen")
    for e, u, m, w in ((0.30, 0.665, "read_orange", 0.022), (0.30, 0.61, "read_yellow", 0.022), (0.40, 0.58, "read_yellow", 0.026),
                       (0.56, 0.54, "read_yellow", 0.022), (0.47, 0.65, "read_teal", 0.045), (0.66, 0.63, "read_teal", 0.04)):
        k.block(e - w, s1 + 0.012, u - 0.02, e + w, s1 + 0.022, u + 0.02, m, 0.0, "readout")
    k.block(e1 - 0.012, s0 + 0.04, u0 + 0.04, e1 + 0.008, s1 - 0.04, u1 - 0.04, "casing_dark", 0.004, "side_panel")
    for p in k.parts[first:]: # the housing tips back a little, its screen turned up to the viewer
        _tilt(k, p, 0.5, 0.435, 0.6, -14)
