"""The Triton's tall equipment cabinet with a console: a cream-enamelled cabinet, its east side teal with an access
hatch low down, and against that side a teal console, its sloping top a panel of navy and yellow keys."""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
from _inside import materials, merge
import bmesh

E0, S0, E1, S1, U = 0.0, 0.32, 0.80, 0.89, 0.81


def build(k):
    materials(k)
    k.material("key_y", (230, 200, 10), 0.0, 0.3, 0.6)
    k.material("key_n", (0, 35, 115), 0.2, 0.35, 0.2)
    k.block(E0, S0, 0.0, E1, S1, U - 0.035, "teal", 0.006, "body")
    k.block(E0, S0 - 0.005, U - 0.03, E1 + 0.005, S1 + 0.005, U, "cream", 0.008, "top")
    k.block(E0, S1 - 0.01, 0.04, E1, S1 + 0.006, U - 0.03, "cream", 0.004, "south_face")
    k.block(E0 + 0.01, S0, 0.0, E1 + 0.008, S1 + 0.01, 0.04, "teal_dark", 0.003, "plinth")
    # panel seams on the south face, rivets along its top
    for e in (0.27, 0.54):
        k.block(e, S1 + 0.006, 0.06, e + 0.006, S1 + 0.009, U - 0.05, "bulk_seam", 0.0, "seam")
    for i in range(7):
        k.ball(E0 + 0.05 + i * 0.115, S1 + 0.006, U - 0.06, 0.008, "bulk_light", 1.0, "rivet")
    # the hatch on the east side, low down
    k.block(E1, 0.62, 0.06, E1 + 0.01, 0.84, 0.34, "teal_dark", 0.003, "hatch")
    k.block(E1 + 0.01, 0.65, 0.09, E1 + 0.014, 0.81, 0.31, "teal", 0.002, "hatch_leaf")
    k.block(E1 + 0.014, 0.70, 0.18, E1 + 0.02, 0.76, 0.21, "cream", 0.001, "hatch_grip")
    # the console: a teal desk against the east side, its top sloping down towards the east
    bm = bmesh.new()
    sec = [(E1, 0.0), (1.0, 0.0), (1.0, 0.36), (E1, 0.44)] # (e, u) section: back high, front low
    for s0, s1 in ((0.06, 0.58),):
        A = [bm.verts.new(k.to3(e, s0, u)) for e, u in sec]
        B = [bm.verts.new(k.to3(e, s1, u)) for e, u in sec]
        bm.faces.new(A)
        bm.faces.new(B)
        for i in range(4):
            j = (i + 1) % 4
            bm.faces.new((A[i], A[j], B[j], B[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    k._obj("console", bm, "teal", True, 0.008, 2)
    # the sloping top's key panel: rows of keys, navy and yellow
    import math
    from mathutils import Matrix
    for r in range(3):
        f = (r + 0.5) / 3
        e = E1 + 0.02 + f * 0.16
        u = 0.44 - (0.08 / 0.2) * (e - E1) + 0.006
        for c in range(5):
            s = 0.10 + c * 0.09
            k.block(e - 0.022, s, u - 0.01, e + 0.022, s + 0.06, u + 0.006,
                    "key_y" if (r + c) % 2 == 0 else "key_n", 0.002, "key")
    k.block(E1 + 0.18, 0.06, 0.34, 1.0, 0.58, 0.365, "cream", 0.004, "front_lip")
    merge(k)
