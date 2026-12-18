"""The coupler standing at the north-east corner of the tile, where the alien sub's hull, run along the tile's north
edge, meets a diagonal stretch: the hull's gold section swept round the corner, and over the joint a sea-green band,
proud of the hull from its foot to its top, ribbed, with dark slots between the ribs and a cap at the roof's edge."""
import bmesh

T = 0.375 # the hull's thickness, out from the wall's line, as the hull's stretches have it
# The hull's section (d out from the wall's line, u up): a foot sloping in to the ground, a straight face, a rounded top.
HULL = [(0.0, 0.0), (0.15, 0.06), (0.27, 0.11), (0.34, 0.16), (0.375, 0.24), (0.375, 0.80), (0.36, 0.85),
        (0.32, 0.895), (0.24, 0.93), (0.12, 0.955), (0.0, 0.96)]
# The coupler's band: the section grown a little all round, so that it stands proud of the hull.
BAND = [(0.02, 0.0), (0.165, 0.045), (0.285, 0.095), (0.36, 0.145), (0.4, 0.232), (0.4, 0.808), (0.384, 0.862),
        (0.34, 0.912), (0.25, 0.947), (0.12, 0.96), (0.02, 0.96)]
W = 0.065 # the band's half width along the hull


def loft(k, rings, mat, bevel=0.0, name="loft"):
    """A solid through the rings of tile points (each a closed outline), capped at both ends; rings may shrink to a
    point."""
    bm = bmesh.new()
    vs = [[bm.verts.new(k.to3(*p)) for p in ring] for ring in rings]
    for ring in (vs[0], vs[-1]):
        if len({tuple(round(c, 6) for c in v.co) for v in ring}) > 2:
            bm.faces.new(ring)
    for a, b in zip(vs, vs[1:]):
        for j in range(len(a)):
            jj = (j + 1) % len(a)
            bm.faces.new((a[j], a[jj], b[jj], b[j]))
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bmesh.ops.dissolve_degenerate(bm, edges=bm.edges, dist=1e-5)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return k._obj(name, bm, mat, True, bevel, 3)


def coupler(k, P, g, o):
    """The coupler where an edge stretch of the hull meets a diagonal one, at the tile's corner P (e, s): the edge
    stretch runs along g, its outside towards o. The diagonal turns off on one side or the other, so the coupler is
    built alike both ways."""
    C = lambda x, d, u: (P[0] + g[0] * x + o[0] * d, P[1] + g[1] * x + o[1] * d, u)
    # the corner's gold: the section swept round between the edge stretch's square end and the diagonal's
    loft(k, [[C(0, 0, u), C(-d / 2, d / 2, u), C(0, d, u), C(d / 2, d / 2, u)] for d, u in HULL], "hull_gold", 0.0,
         "corner")
    # the band, sea-green, wrapped over the joint from the foot to the top
    loft(k, [[C(x, d, u) for d, u in BAND] for x in (-W, W)], "post", 0.01, "band")
    # ribs round it, and dark slots between them
    for i in range(8):
        u = 0.27 + i * 0.07
        a, b = C(-W - 0.01, T - 0.03, u), C(W + 0.01, T + 0.04, u + 0.022)
        k.block(min(a[0], b[0]), min(a[1], b[1]), u, max(a[0], b[0]), max(a[1], b[1]), u + 0.022, "post_light", 0.006,
                "rib")
        if i < 7:
            a, b = C(-0.026, T + 0.02, u + 0.036), C(0.026, T + 0.031, u + 0.056)
            k.block(min(a[0], b[0]), min(a[1], b[1]), u + 0.036, max(a[0], b[0]), max(a[1], b[1]), u + 0.056, "slot",
                    0.0, "slot")
        for s in ((-1, 1) if i < 7 else ()): # and up its sides, where the diagonal turns away from it
            a, b = C(s * (W - 0.004), T - 0.045, u + 0.034), C(s * (W + 0.005), T + 0.005, u + 0.058)
            k.block(min(a[0], b[0]), min(a[1], b[1]), u + 0.034, max(a[0], b[0]), max(a[1], b[1]), u + 0.058, "slot",
                    0.0, "slot")
    # its cap at the top, at the roof's edge, and its foot
    a, b = C(-W - 0.016, 0.006, 0), C(W + 0.016, 0.31, 0)
    k.block(min(a[0], b[0]), min(a[1], b[1]), 0.925, max(a[0], b[0]), max(a[1], b[1]), 0.96, "post_light", 0.01, "cap")
    a, b = C(-W - 0.012, 0.03, 0), C(W + 0.012, 0.2, 0)
    k.block(min(a[0], b[0]), min(a[1], b[1]), 0.0, max(a[0], b[0]), max(a[1], b[1]), 0.04, "post_light", 0.008, "foot")


def materials(k):
    k.material("hull_gold", (248, 166, 12), 0.5, 0.36)
    k.material("post", (40, 224, 186), 0.3, 0.35)
    k.material("post_light", (90, 250, 200), 0.3, 0.3)
    k.material("slot", (4, 40, 120), 0.2, 0.2, 0.3)


def build(k):
    materials(k)
    coupler(k, (1.0, 0.0), (1.0, 0.0), (0.0, 1.0))
