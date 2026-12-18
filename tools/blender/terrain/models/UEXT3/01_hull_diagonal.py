"""The alien sub's hull across the tile, from its south-west corner to its north-east, facing south-east: a gold wall
framed by a heavy top rail, a plinth and end stiles, all riveted, a groove all round its middle, and in it two big
rounded cushion panels either side of a divider."""
import bmesh, math

L = math.sqrt(2.0) # the diagonal's length in tiles
E0 = 0.5 - L / 2


def blob(k, c, r, mat, name="blob"):
    """An ellipsoid at tile point c, its half-sizes r = (east, south, up) in tiles and levels."""
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=32, v_segments=16, radius=1.0)
    o = k.to3(*c)
    for v in bm.verts:
        v.co = o + k.to3(v.co.x * r[0], -v.co.y * r[1], v.co.z * r[2])
    return k._obj(name, bm, mat, True, 0.0)


def build(k):
    k.material("hull_gold", (248, 166, 12), 0.5, 0.36)
    k.material("hull_light", (255, 186, 30), 0.5, 0.3)
    k.material("hull_groove", (120, 78, 36), 0.45, 0.5)
    k.material("hull_plinth", (96, 66, 44), 0.5, 0.5)
    k.material("hull_rivet", (255, 214, 50), 0.7, 0.25)
    # Built as a wall along east-west, its face at s = 0.5 looking south, then turned to the diagonal.
    a = lambda f: E0 + f * L # along the wall, 0 at its south-west end, 1 at its north-east
    S = 0.5
    k.block(a(0), S - 0.1, 0.0, a(1), S, 1.0, "hull_gold", 0.012, "wall")
    k.block(a(0), S - 0.1, 0.8, a(1), S + 0.02, 1.0, "hull_gold", 0.014, "top_rail")
    k.block(a(0), S - 0.1, 0.0, a(1), S + 0.02, 0.16, "hull_gold", 0.012, "foot_rail")
    k.block(a(0), S - 0.1, 0.0, a(1), S + 0.03, 0.07, "hull_plinth", 0.01, "plinth")
    for f0, f1 in ((0.0, 0.12), (0.9, 1.0)): # the end stiles
        k.block(a(f0), S - 0.1, 0.0, a(f1), S + 0.02, 1.0, "hull_gold", 0.012, "stile")
    g = 0.02 # the groove round the middle
    for e0, e1, u0, u1 in ((0.12, 0.9, 0.16, 0.16 + g), (0.12, 0.9, 0.8 - g, 0.8), (0.12, 0.12 + 0.016, 0.16, 0.8),
                           (0.9 - 0.016, 0.9, 0.16, 0.8)):
        k.block(a(e0), S - 0.004, u0, a(e1), S + 0.006, u1, "hull_groove", 0.0, "groove")
    k.block(a(0.49), S - 0.01, 0.18, a(0.51), S + 0.012, 0.78, "hull_gold", 0.006, "divider")
    for f in (0.3, 0.7): # the cushion panels
        blob(k, (a(f), S, 0.48), (0.25, 0.03, 0.27), "hull_light", "cushion")
    for f in (0.16, 0.38, 0.6, 0.84): # rivets along the rails
        k.ball(a(f), S + 0.02, 0.9, 0.014, "hull_rivet", 1.0, "rivet")
        k.ball(a(f), S + 0.02, 0.115, 0.014, "hull_rivet", 1.0, "rivet")
    for f in (0.045, 0.955): # and down the stiles
        for u in (0.83, 0.5, 0.17):
            k.ball(a(f), S + 0.02, u, 0.014, "hull_rivet", 1.0, "rivet")
    for p in k.parts:
        k.spin(p, 45, 0.5, 0.5)
