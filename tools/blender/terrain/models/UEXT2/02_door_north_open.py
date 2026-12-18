"""The alien sub's outer door in a north wall, open: the leaf is gone, leaving only the dark-blue jamb at the
doorway's east end, the hull's shape in section."""
import bmesh

T = 0.375 # the hull's thickness, out from the wall's line
# The hull's section (d out from the wall's line, u up): a foot sloping in to the ground, a straight face, a rounded top.
HULL = [(0.0, 0.0), (0.15, 0.06), (0.27, 0.11), (0.34, 0.16), (0.375, 0.24), (0.375, 0.80), (0.36, 0.85),
        (0.32, 0.895), (0.24, 0.93), (0.12, 0.955), (0.0, 0.96)]


def sweep(k, prof, place, a0, a1, mat, bevel=0.01, name="sweep"):
    """The outline prof [(d, u), ...] swept along a from a0 to a1; place(a, d, u) gives the tile point (e, s, u)."""
    bm = bmesh.new()
    A = [bm.verts.new(k.to3(*place(a0, d, u))) for d, u in prof]
    B = [bm.verts.new(k.to3(*place(a1, d, u))) for d, u in prof]
    bm.faces.new(A)
    bm.faces.new(B)
    n = len(prof)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((A[i], A[j], B[j], B[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return k._obj(name, bm, mat, True, bevel, 3)


def shrink(prof, dd, du):
    """The section drawn in by dd from its outer face and du from its top (an inset cap, a seam's floor)."""
    return [(min(d, T - dd) if d > 0 else d, min(u, 0.96 - du)) for d, u in prof]


def build(k):
    k.material("jamb", (8, 62, 150), 0.45, 0.4)
    k.material("jamb_seam", (4, 30, 80), 0.4, 0.5)
    north = lambda a, d, u: (a, d, u)
    sweep(k, [(d * 0.97, u) for d, u in HULL], north, 0.965, 1.0, "jamb", 0.006, "jamb")
    # the groove the leaf's edge seals into, down the jamb's face
    sweep(k, [(d * 0.97, u) for d, u in shrink(HULL, 0.12, 0.10) if d * 0.97 >= 0.0], north, 0.958, 0.966, "jamb_seam", 0.0, "groove")
