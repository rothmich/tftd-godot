"""What is left of the alien sub's diagonal wall end (with its fin on the south-west side) when blown apart: a jagged
stump of the teal-blue bulkhead at its south-east end, its dark-blue post snapped off, a low run of broken wall
along the diagonal and the torn bottom of the louvred fin, with bits of plate fallen at its foot."""
import random

MIRROR = False
M0, M1 = -0.06, 0.12


def build(k):
    k.material("wall", (15, 127, 146), 0.45, 0.4)
    k.material("wall_light", (27, 183, 175), 0.45, 0.35)
    k.material("wall_blue", (3, 57, 140), 0.45, 0.4)
    k.material("wall_navy", (0, 40, 139), 0.4, 0.45)
    import bmesh
    rnd = random.Random(20 if not MIRROR else 22)

    def D(a, m):
        e, s = a + m / 2, a - m / 2
        return (e, s)

    def F(e, s):
        """A point of the fin's side of the tile: as it is, or mirrored across the diagonal."""
        return (s, e) if MIRROR else (e, s)

    def jag(pts, u0, tops, mat, name):
        """An upright piece over the outline pts, each corner its own height: a broken edge."""
        bm = bmesh.new()
        lo = [bm.verts.new(k.to3(e, s, u0)) for e, s in pts]
        hi = [bm.verts.new(k.to3(e, s, t)) for (e, s), t in zip(pts, tops)]
        bm.faces.new(lo)
        bm.faces.new(hi)
        n = len(pts)
        for i in range(n):
            j = (i + 1) % n
            bm.faces.new((lo[i], lo[j], hi[j], hi[i]))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        return k._obj(name, bm, mat, True, 0.008, 2)

    k.prism([D(0.03, M0), D(0.95, M0), D(0.95, M1), D(0.03, M1)], 0.0, 0.04, "wall_blue", 0.01, name="stump")
    # The stump at the wall's end, broken off in steps.
    a = 0.70
    for a0, a1, h0, h1 in ((0.70, 0.78, 0.18, 0.34), (0.78, 0.86, 0.40, 0.58), (0.86, 0.95, 0.62, 0.50)):
        jag([D(a0, M0), D(a1, M0), D(a1, M1), D(a0, M1)], 0.0, [h0, h1, h1 - 0.06, h0 + 0.05], "wall_blue", "chunk")
        jag([D(a0, M0 + 0.01), D(a1, M0 + 0.01), D(a1, M0 + 0.05), D(a0, M0 + 0.05)], h0 - 0.02, [h0 + 0.01, h1 + 0.01, h1 + 0.01, h0 + 0.01], "wall_light", "edge")
    post = (M0 + 0.08, M1) if not MIRROR else (M0, M1 - 0.08)
    jag([D(0.95, post[0]), D(0.98, post[0]), D(0.98, post[1]), D(0.95, post[1])], 0.0, [0.46, 0.40, 0.52, 0.58], "wall_navy", "post")
    # The fin's torn bottom.
    e0, e1, s0, s1 = (0.70, 0.93, 0.90, 0.98)
    jag([F(e0, s0), F(e1, s0), F(e1, s1), F(e0, s1)], 0.0, [0.30, 0.22, 0.26, 0.38], "wall_blue", "fin")
    jag([F(e0, s0), F(e0 + 0.03, s0), F(e0 + 0.03, s1), F(e0, s1)], 0.0, [0.40, 0.36, 0.36, 0.42], "wall_light", "fin_edge")
    for i in range(3):
        u = 0.06 + i * 0.075
        e, s = F(e0 + 0.03, s1 - 0.025)
        e2, s2 = F(e1 - 0.04 * i, s1 + 0.005)
        k.block(min(e, e2), min(s, s2), u, max(e, e2), max(s, s2), u + 0.035, "wall_light", 0.006, name="louvre")
    for i in range(9): # fallen bits
        e, s = F(rnd.uniform(0.55, 0.98), rnd.uniform(0.70, 0.98))
        w = rnd.uniform(0.03, 0.07)
        o = k.block(e - w / 2, s - w / 2, 0.0, e + w / 2, s + w / 3, rnd.uniform(0.02, 0.05),
                    rnd.choice(("wall", "wall_light", "wall_navy")), 0.006, name="debris")
        k.spin(o, rnd.uniform(0, 90), e, s)
