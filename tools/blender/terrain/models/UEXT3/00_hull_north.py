"""The alien sub's hull in a north wall: a thick gold wall the hull's shape (a sloping foot, a rounded top), a big
sunken panel in its face with a long rounded boss standing in it, rivets along its top and its west edge, and at its
east end the hull's cut section, dark, with its spars and a blue rib."""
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


def blob(k, c, r, mat, name="blob"):
    """An ellipsoid at tile point c, its half-sizes r = (east, south, up) in tiles and levels."""
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=32, v_segments=16, radius=1.0)
    o = k.to3(*c)
    for v in bm.verts:
        v.co = o + k.to3(v.co.x * r[0], -v.co.y * r[1], v.co.z * r[2])
    return k._obj(name, bm, mat, True, 0.0)


def hull_wall(k, place, a1=0.97):
    """The hull from a = 0 to a1 along its wall, gold, and at its far end the cut section: dark ribs and spars."""
    sweep(k, HULL, place, 0.0, a1, "hull_gold", 0.012, "hull")
    sweep(k, shrink(HULL, 0.03, 0.03), place, a1, 1.0, "hull_core", 0.004, "core")
    for u, d1 in ((0.3, T - 0.02), (0.52, T - 0.1), (0.72, T - 0.03)): # torn spars standing out of the section
        box(k, place(a1, 0.04, u), place(1.012, d1, u + 0.06), "hull_spar", 0.006, "spar")
    box(k, place(a1, 0.16, 0.14), place(1.008, 0.25, 0.86), "hull_rib", 0.006, "rib")
    box(k, place(a1, 0.27, 0.36), place(1.006, 0.33, 0.66), "hull_spar", 0.006, "rib")


def rivets(k, place, pts):
    for a, u in pts:
        k.ball(*place(a, T, u), 0.016, "hull_rivet", 1.0, "rivet")


def materials(k):
    k.material("hull_gold", (248, 166, 12), 0.5, 0.36)
    k.material("hull_light", (255, 196, 40), 0.45, 0.3)
    k.material("hull_groove", (120, 78, 36), 0.45, 0.5)
    k.material("hull_rivet", (255, 214, 50), 0.7, 0.25)
    k.material("hull_core", (34, 40, 84), 0.45, 0.5)
    k.material("hull_spar", (176, 116, 40), 0.55, 0.42)
    k.material("hull_rib", (20, 50, 150), 0.45, 0.4)


def panel(k, place):
    """The face's big sunken panel (its groove all round) and the long rounded boss standing in it."""
    a0, a1, u0, u1, g = 0.2, 0.95, 0.28, 0.80, 0.022
    for p, q in (((a0, u0), (a1, u0 + g)), ((a0, u1 - g), (a1, u1)), ((a0, u0), (a0 + g, u1)), ((a1 - g, u0), (a1, u1))):
        box(k, place(p[0], T - 0.004, p[1]), place(q[0], T + 0.005, q[1]), "hull_groove", 0.0, "groove")
    c = place(0.56, T, 0.53)
    r = place(0.24, 0.04, 0.24) # the boss's half-sizes along the wall, out of it and up
    blob(k, c, r, "hull_light", "boss")


def build(k):
    materials(k)
    north = lambda a, d, u: (a, d, u)
    hull_wall(k, north)
    panel(k, north)
    rivets(k, north, [(0.08, u) for u in (0.34, 0.5, 0.66)] + [(a, 0.78) for a in (0.08, 0.3, 0.5, 0.7, 0.9)])
