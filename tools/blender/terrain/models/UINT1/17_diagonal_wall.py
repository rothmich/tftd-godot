"""The alien sub's inner wall, set across the tile on its diagonal (from the south-west corner to the north-east one,
facing south-east): a teal-blue bulkhead with a pale rim, a glowing orange strip under its top, a raised chevron of
ribs on its face, a plinth set with small orange and blue lamps, and at each end a dark pillar of orange lamps."""


def build(k):
    k.material("wall", (18, 143, 154), 0.45, 0.4)
    k.material("wall_light", (31, 191, 179), 0.45, 0.35)
    k.material("wall_bright", (39, 207, 179), 0.45, 0.35)
    k.material("wall_blue", (9, 92, 143), 0.45, 0.4)
    k.material("wall_navy", (6, 60, 140), 0.4, 0.45)
    k.material("bronze", (110, 70, 40), 0.7, 0.4)
    k.material("glow", (230, 110, 0), 0.2, 0.4, 0.9)
    k.material("glow_blue", (20, 70, 200), 0.2, 0.4, 0.6)

    def P(t, n):
        """A point t along the wall (0 its south-west end, 1 its north-east end), n off its line (+ to the south-east)."""
        return (t + n / 2, 1.0 - t + n / 2)

    def W(t0, t1, n0, n1, u0, u1, mat, bevel=0.01, name="wall"):
        return k.prism([P(t0, n0), P(t1, n0), P(t1, n1), P(t0, n1)], u0, u1, mat, bevel, name=name)

    def rib(ta, ua, tb, ub, n0, n1, w, mat, name="rib"):
        """A sloping rib on the face from (ta, ua) to (tb, ub), w thick (in levels)."""
        import bmesh
        pts = []
        for t, u in ((ta, ua - w / 2), (tb, ub - w / 2), (tb, ub + w / 2), (ta, ua + w / 2)):
            pts.append((t, u))
        bm = bmesh.new()
        lo = [bm.verts.new(k.to3(*P(t, n0), u)) for t, u in pts]
        hi = [bm.verts.new(k.to3(*P(t, n1), u)) for t, u in pts]
        bm.faces.new(lo)
        bm.faces.new(hi)
        for i in range(4):
            j = (i + 1) % 4
            bm.faces.new((lo[i], lo[j], hi[j], hi[i]))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        return k._obj(name, bm, mat, True, 0.006, 2)

    f = 0.05 # the face's line
    W(0.0, 1.0, -0.12, f, 0.0, 0.94, "wall", 0.015, "bulkhead")
    W(0.0, 1.0, -0.12, f + 0.01, 0.94, 1.0, "wall_light", 0.012, "cap") # the pale top rim
    W(0.12, 0.88, f, f + 0.012, 0.895, 0.935, "glow", 0.004, "strip") # the glowing strip under it
    W(0.10, 0.13, f, f + 0.02, 0.18, 0.935, "wall_light", 0.006, "frame_w") # the face's pale frame
    W(0.87, 0.90, f, f + 0.02, 0.18, 0.935, "wall_light", 0.006, "frame_e")
    # The chevron: a boss at the top middle, ribs falling from it to either side.
    W(0.40, 0.60, f, f + 0.025, 0.66, 0.80, "wall_light", 0.008, "boss")
    W(0.44, 0.56, f + 0.025, f + 0.032, 0.69, 0.77, "wall_blue", 0.004, "boss_inset")
    for side in (0, 1):
        tm = (lambda t: t) if side == 0 else (lambda t: 1.0 - t)
        rib(tm(0.42), 0.70, tm(0.14), 0.50, f, f + 0.02, 0.045, "wall_light")
        rib(tm(0.48), 0.60, tm(0.14), 0.37, f, f + 0.02, 0.045, "wall_bright")
        rib(tm(0.47), 0.60, tm(0.15), 0.38, f + 0.02, f + 0.024, 0.014, "wall_blue", "rib_seam")
        rib(tm(0.42), 0.78, tm(0.37), 0.90, f, f + 0.02, 0.04, "wall_light", "rib_up") # the funnel above the boss
    # The plinth, its lamps.
    p = f + 0.15 # the plinth's front
    W(0.04, 0.96, f, p, 0.0, 0.15, "wall_light", 0.012, "plinth")
    W(0.06, 0.94, p, p + 0.005, 0.03, 0.12, "wall", 0.004, "plinth_face")
    for t, m in ((0.17, "glow"), (0.39, "glow_blue"), (0.43, "glow"), (0.58, "glow"), (0.62, "glow_blue"), (0.83, "glow")):
        W(t - 0.018, t + 0.018, p, p + 0.015, 0.04, 0.10, m, 0.004, "lamp")
    for t in (0.30, 0.50, 0.70): # seams between its panels
        W(t - 0.004, t + 0.004, p, p + 0.008, 0.0, 0.15, "wall_navy", 0.0, "seam")
    # The pillars at its ends: dark blue, a pale edge, a column of orange lamps between bronze blocks.
    for t0, t1, te in ((0.0, 0.10, 0.0), (0.90, 1.0, 0.97)):
        W(t0, t1, f, f + 0.03, 0.17, 0.94, "wall_navy", 0.008, "pillar")
        W(te, te + 0.03, f + 0.03, f + 0.04, 0.17, 0.94, "wall_bright", 0.005, "pillar_edge")
        tc = (t0 + t1) / 2 + (0.0 if t0 > 0 else 0.005)
        for u in (0.20, 0.38, 0.55, 0.73):
            W(tc - 0.025, tc + 0.025, f + 0.03, f + 0.045, u - 0.035, u + 0.035, "glow", 0.004, "lamp")
            W(tc - 0.025, tc + 0.025, f + 0.03, f + 0.04, u + 0.05, u + 0.12, "bronze", 0.004, "block")
