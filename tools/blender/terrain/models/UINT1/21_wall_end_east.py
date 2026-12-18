"""The end of one of the alien sub's inner walls that run across the tile on its other diagonal (north-west corner to
south-east corner), the other end piece's mirror, seen end on: a tall teal-blue bulkhead with a pale top, its end
a dark-blue post, and on its north-east side a sloping fin of grille, teal slats over a dark-blue back, closing the wall's end."""


def build(k):
    k.material("wall", (15, 127, 146), 0.45, 0.4)
    k.material("wall_light", (27, 183, 175), 0.45, 0.35)
    k.material("wall_bright", (39, 207, 179), 0.45, 0.35)
    k.material("wall_blue", (9, 92, 143), 0.45, 0.4)
    k.material("wall_navy", (0, 40, 139), 0.4, 0.45)
    k.material("glow", (230, 110, 0), 0.2, 0.4, 0.9)

    def D(a, m):
        """A point a along the diagonal (0 the north-west corner, 1 the south-east one), m across it (+ to the east)."""
        return (a + m / 2, a - m / 2)

    m0, m1, a1 = -0.19, -0.01, 0.95
    k.prism([D(0.02, m0), D(a1, m0), D(a1, m1), D(0.02, m1)], 0.0, 0.94, "wall", 0.012, name="bulkhead")
    k.prism([D(0.0, m0 - 0.01), D(a1, m0 - 0.01), D(a1, m1 + 0.01), D(0.0, m1 + 0.01)], 0.94, 1.0, "wall_light", 0.012, name="cap")
    # The end post: a dark-blue upright on the wall's end, a pale edge down its west side.
    k.prism([D(a1, m0 + 0.08), D(a1 + 0.03, m0 + 0.08), D(a1 + 0.03, m1), D(a1, m1)], 0.0, 0.94, "wall_navy", 0.008, name="post")
    k.prism([D(a1, m0), D(a1 + 0.02, m0), D(a1 + 0.02, m0 + 0.08), D(a1, m0 + 0.08)], 0.0, 0.94, "wall_blue", 0.006, name="post_edge")
    for u in (0.35, 0.6): # small lamps in the post
        k.prism([D(a1 + 0.03, -0.08), D(a1 + 0.04, -0.08), D(a1 + 0.04, -0.04), D(a1 + 0.03, -0.04)], u, u + 0.04, "glow", 0.0, name="lamp")
    # The fin on its north-east side, along the tile's east edge: a sloping-topped frame, louvred.
    e0, e1, s0, s1 = 0.70, 0.95, 0.90, 0.98
    def top(e):
        return 0.56 + (e - e0) / (e1 - e0) * 0.29
    import bmesh
    def slab(ea, eb, sa, sb, lo_off, hi_off, mat, name):
        """A piece under the fin's sloping top: from top - lo_off (or the floor, lo_off None) to top + hi_off."""
        bm = bmesh.new()
        pts = [(ea, sa), (eb, sa), (eb, sb), (ea, sb)]
        lo = [bm.verts.new(k.to3(s, e, 0.0 if lo_off is None else top(e) - lo_off)) for e, s in pts]
        hi = [bm.verts.new(k.to3(s, e, top(e) + hi_off)) for e, s in pts]
        bm.faces.new(lo)
        bm.faces.new(hi)
        for i in range(4):
            j = (i + 1) % 4
            bm.faces.new((lo[i], lo[j], hi[j], hi[i]))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        return k._obj(name, bm, mat, True, 0.006, 2)
    slab(e0, e1, s0, s1 - 0.02, None, 0.0, "wall", "fin_back")
    slab(e0, e0 + 0.03, s0, s1, None, 0.01, "wall_light", "fin_edge")
    slab(e0, e1, s0, s1, 0.03, 0.012, "wall_light", "fin_top")
    k.block(s0, e0, 0.0, s1, e1, 0.06, "wall_navy", 0.006, name="fin_foot")
    for i in range(7): # the louvres
        u = 0.10 + i * 0.075
        k.block(s1 - 0.025, e0 + 0.03, u, s1 + 0.005, e1, u + 0.035, "wall_bright" if i % 2 else "wall_light", 0.006, name="louvre")
