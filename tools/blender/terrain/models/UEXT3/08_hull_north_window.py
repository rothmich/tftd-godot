"""The alien sub's hull in a north wall, with a porthole: a thick gold wall the hull's shape, in its face toward the
west a tall oval window of deep-blue glass, domed, lit from within, in a bronze ring with bolts; rivets along its top,
and at its east end the hull's cut section, dark, with its spars and a blue rib."""
import math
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


def build(k):
    materials(k)
    k.material("ring", (150, 100, 36), 0.6, 0.4)
    k.material("glass", (2, 20, 70), 0.2, 0.06, 0.35)
    k.material("glint", (200, 240, 255), 0.0, 0.2, 2.0)
    north = lambda a, d, u: (a, d, u)
    hull_wall(k, north)
    ce, cu = 0.27, 0.53
    blob(k, (ce, T - 0.01, cu), (0.30, 0.05, 0.45), "ring", "ring")
    blob(k, (ce, T + 0.005, cu), (0.25, 0.06, 0.40), "glass", "glass")
    k.ball(ce - 0.12, T + 0.05, cu + 0.2, 0.018, "glint", 1.0, "glint") # the light catching the glass
    for i in range(10): # bolts round the ring
        a = 2 * math.pi * i / 10
        k.ball(ce + 0.275 * math.cos(a), T + 0.03, cu + 0.425 * math.sin(a), 0.013, "hull_rivet", 1.0, "bolt")
    rivets(k, north, [(a, 0.78) for a in (0.62, 0.8, 0.95)] + [(0.62, u) for u in (0.34, 0.5, 0.66)])
