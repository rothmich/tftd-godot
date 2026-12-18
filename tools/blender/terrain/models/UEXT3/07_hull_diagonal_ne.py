"""The alien sub's hull along the tile's north-west to south-east diagonal, thick to its north-east: seen end on, its
gold top sloping off, riveted, and its cut south-east end dark (a broad foot, a narrow waist, a broad top)."""
import bmesh, math

L = math.sqrt(2.0) # the diagonal's length in tiles
E0 = 0.5 - L / 2
W = 0.265 # the hull's thickness, out from the diagonal
# Its section (d out from the diagonal as a fraction of W, u up): a broad foot, a narrow waist, a broad top sloping off.
PROF = [(0.0, 0.0), (0.8, 0.02), (1.0, 0.08), (1.0, 0.25), (0.4, 0.3), (0.35, 0.52), (1.0, 0.58), (1.0, 0.74),
        (0.75, 0.84), (0.45, 0.91), (0.2, 0.95), (0.0, 0.96)]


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


def diagonal(k, side):
    """The hull along the diagonal from the north-west corner to the south-east, thick to one side (side +1: south-west,
    -1: north-east), built along east-west and turned. Gold, riveted along its top, its south-east end cut, dark."""
    k.material("hull_gold", (248, 166, 12), 0.5, 0.36)
    k.material("hull_rivet", (255, 214, 50), 0.7, 0.25)
    k.material("hull_core", (34, 40, 84), 0.45, 0.5)
    k.material("hull_rib", (20, 50, 150), 0.45, 0.4)
    k.material("hull_spar", (176, 116, 40), 0.55, 0.42)
    place = lambda a, d, u: (E0 + a * L, 0.5 + side * d * W, u)
    first = len(k.parts)
    sweep(k, PROF, place, 0.0, 0.98, "hull_gold", 0.012, "hull")
    core = [(min(d, 0.85) if d > 0 else d, min(u, 0.92)) for d, u in PROF]
    sweep(k, core, place, 0.98, 1.0, "hull_core", 0.004, "core")
    for u0, u1 in ((0.1, 0.2), (0.62, 0.7)): # the spars in the cut section
        p, q = place(0.979, 0.1, u0), place(1.004, 0.9, u1)
        k.block(p[0], min(p[1], q[1]), u0, q[0], max(p[1], q[1]), u1, "hull_spar", 0.004, "spar")
    p, q = place(0.979, 0.15, 0.3), place(1.006, 0.32, 0.55)
    k.block(p[0], min(p[1], q[1]), 0.3, q[0], max(p[1], q[1]), 0.55, "hull_rib", 0.004, "rib")
    for i in range(6): # rivets along the top
        a = (i + 0.5) / 6 * 0.98
        k.ball(*place(a, 0.55, 0.895), 0.014, "hull_rivet", 1.0, "rivet")
    for p in k.parts[first:]:
        k.spin(p, -45, 0.5, 0.5)


def build(k):
    diagonal(k, -1)
