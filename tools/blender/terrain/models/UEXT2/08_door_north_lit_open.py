"""The alien sub's outer door in a north wall, open: the leaf has slid away west, all but its east end, which shows
its small lit window, its face edged by the sea-green seal strip."""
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


def box(k, p, q, mat, bevel=0.0, name="box"):
    """A block between two tile points given in any order."""
    return k.block(min(p[0], q[0]), min(p[1], q[1]), min(p[2], q[2]), max(p[0], q[0]), max(p[1], q[1]), max(p[2], q[2]),
                   mat, bevel, name)


def door_leaf(k, a0, a1, place):
    """The leaf from a0 to a1 along its wall: the gold body, two seams across its face and rows of rivets."""
    sweep(k, HULL, place, a0, a1, "door_gold", 0.012, "leaf")
    for u0 in (0.44, 0.62): # seams across the face
        box(k, place(a0 + 0.02, T - 0.004, u0), place(a1 - 0.02, T + 0.004, u0 + 0.014), "door_seam", 0.0, "seam")
    n = max(1, round((a1 - a0) * 6))
    for i in range(n): # rivets under the top and over the foot
        a = a0 + (a1 - a0) * (i + 0.5) / n
        for u in (0.76, 0.29):
            k.ball(*place(a, T, u), 0.016, "door_rivet", 1.0, "rivet")


def window(k, a, d0, d1, place, out=1):
    """The small lit window on the leaf's end face (the face at a, looking out along a by out)."""
    box(k, place(a - out * 0.004, d0, 0.40), place(a + out * 0.006, d1, 0.78), "win_frame", 0.0, "window")
    box(k, place(a, d0 + 0.02, 0.43), place(a + out * 0.009, d1 - 0.02, 0.57), "win_glass", 0.0, "glass")
    box(k, place(a, d0 + 0.02, 0.59), place(a + out * 0.011, d1 - 0.02, 0.75), "win_glow", 0.0, "light")


def materials(k):
    k.material("door_gold", (255, 172, 18), 0.45, 0.36)
    k.material("door_seam", (110, 70, 30), 0.5, 0.5)
    k.material("door_rivet", (255, 196, 48), 0.7, 0.25)
    k.material("win_frame", (4, 24, 80), 0.4, 0.4)
    k.material("win_glass", (6, 50, 140), 0.1, 0.1, 0.4)
    k.material("win_glow", (70, 200, 230), 0.0, 0.2, 1.2)
    k.material("trim", (44, 214, 178), 0.3, 0.35)


def build(k):
    materials(k)
    north = lambda a, d, u: (a, d, u)
    sweep(k, HULL, north, 0.0, 0.115, "trim", 0.01, "edge") # the seal strip round the leaf's end
    sweep(k, shrink(HULL, 0.03, 0.02), north, 0.1, 0.125, "door_gold", 0.006, "end")
    window(k, 0.125, 0.125, 0.19, north)
