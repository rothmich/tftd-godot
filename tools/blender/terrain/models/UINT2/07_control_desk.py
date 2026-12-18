"""An alien sub's control desk: a broad low pale-cyan desk filling the tile, its top sloping gently down from the back
to the front edge and dotted with coloured glowing buttons; at its back on the west a raised housing holds an
orange-lit screen, framed in dark blue, facing the front."""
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
    k.material("casing", (128, 218, 238), 0.3, 0.3)
    k.material("casing_light", (200, 240, 250), 0.25, 0.25)
    k.material("casing_dark", (40, 146, 184), 0.35, 0.35)
    k.material("frame", (16, 48, 120), 0.4, 0.35)
    k.material("screen", (230, 90, 10), 0.1, 0.3, 1.0)
    k.material("screen_dark", (120, 70, 50), 0.3, 0.4, 0.2)
    k.material("btn_orange", (240, 90, 10), 0.1, 0.4, 1.0)
    k.material("btn_yellow", (220, 200, 60), 0.1, 0.4, 1.0)
    k.material("btn_teal", (20, 150, 150), 0.1, 0.4, 0.6)
    e0, e1, s0, s1 = 0.0, 0.97, 0.22, 0.97
    hb, hf = 0.44, 0.26 # the desk top's height at the back and at the front
    prof = [(s1, 0.0), (s1, hf - 0.03), (s1 - 0.04, hf), (s0 + 0.04, hb), (s0, hb - 0.03), (s0, 0.0)]
    _extrude(k, prof, e0, e1, "casing", 0.02, "desk")
    k.block(e0 + 0.02, s0 + 0.02, 0.0, e1 + 0.01, s1 + 0.01, 0.03, "casing_dark", 0.006, "plinth")
    # a lighter rounded lip along the front edge
    _extrude(k, [(s1 + 0.01, hf - 0.06), (s1 + 0.01, hf - 0.02), (s1 - 0.05, hf + 0.008), (s1 - 0.05, hf - 0.06)],
             e0 - 0.005, e1 + 0.005, "casing_light", 0.012, "lip")
    for e in (0.33, 0.66): # panel seams down the desk's front and over its top
        k.block(e - 0.006, s1 - 0.02, 0.03, e + 0.006, s1 + 0.004, hf - 0.04, "casing_dark", 0.0, "seam")
        k.block(e - 0.006, s1 - 0.02, 0.03, e + 0.006, s1 + 0.004, hf - 0.04, "casing_dark", 0.0, "seam")
    slope = math.degrees(math.atan2((hb - hf) * 2.4, (s1 - s0) * 2.0))

    def top_at(s):
        return hf + (hb - hf) * (s1 - s) / (s1 - s0)

    # the buttons
    for e, s, m in ((0.18, 0.62, "btn_yellow"), (0.30, 0.78, "btn_teal"), (0.52, 0.86, "btn_teal"), (0.44, 0.74, "btn_orange"),
                    (0.60, 0.62, "btn_orange"), (0.70, 0.74, "btn_orange"), (0.80, 0.52, "btn_yellow"),
                    (0.64, 0.44, "btn_orange"), (0.24, 0.84, "btn_teal"), (0.86, 0.66, "btn_teal"), (0.4, 0.6, "btn_yellow")):
        b = k.block(e - 0.022, s - 0.022, top_at(s) - 0.01, e + 0.022, s + 0.022, top_at(s) + 0.01, m, 0.005, "button")
        _tilt(k, b, e, s, top_at(s), slope)
    # the raised housing and its screen
    he0, he1, hs0, hs1, ht = 0.04, 0.42, 0.36, 0.64, 0.54
    _extrude(k, [(hs1, 0.2), (hs1, ht - 0.04), (hs1 - 0.04, ht), (hs0, ht), (hs0, 0.2)], he0, he1, "casing", 0.015, "housing")
    k.block(he0 + 0.03, hs1 - 0.01, top_at(hs1) - 0.01, he1 - 0.06, hs1 + 0.012, ht - 0.03, "frame", 0.006, "screen_frame")
    k.block(he0 + 0.07, hs1, top_at(hs1) + 0.03, he1 - 0.10, hs1 + 0.02, ht - 0.06, "screen", 0.004, "screen")
    for i in range(3): # dark lines of figures across it
        u = top_at(hs1) + 0.06 + i * 0.055
        k.block(he0 + 0.10, hs1 + 0.015, u, he1 - 0.15 - 0.04 * (i % 2), hs1 + 0.025, u + 0.02, "screen_dark", 0.0, "glyphs")
    k.block(he1 - 0.05, hs0 - 0.005, 0.3, he1 + 0.006, hs1 + 0.006, ht - 0.03, "casing_dark", 0.01, "housing_side")
