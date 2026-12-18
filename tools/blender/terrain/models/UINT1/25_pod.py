"""An alien sub's sleeping pod: a teal-green plinth filling the tile, a bright rim round its top, a dark band of
panels round its foot and two small lamps (orange, green) on its south face, and lying on it a long rounded canopy
of pale blue glass lying across the tile's diagonal, ribbed across by darker hoops."""
import math


def pillow(k, e0, e1, s0, s1, u0, u1, mat, p=3.0, e_band=None, grow=0.0, name="pillow"):
    """A rounded cushion filling the box (e0..e1, s0..s1, u0..u1), its bottom half below u0 (so it sits on u0):
    a superellipsoid, p its squareness. With e_band (ea, eb) only its slice between those e, grown a little: a hoop."""
    import bmesh
    from mathutils import Vector
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=48, v_segments=24, radius=1.0)
    ce, cs = (e0 + e1) / 2, (s0 + s1) / 2
    re, rs, ru = (e1 - e0) / 2 + grow, (s1 - s0) / 2 + grow, (u1 - u0) + grow * 1.2
    f = lambda x: math.copysign(abs(x) ** (2.0 / p), x)
    for v in bm.verts:
        x, y, z = f(v.co.x), f(v.co.y), f(v.co.z)
        z = max(z, -0.05)
        e = ce + x * re
        if e_band:
            e = min(max(e, e_band[0]), e_band[1])
        v.co = k.to3(e, cs - y * rs, u0 + z * ru)
    return k._obj(name, bm, mat, True, 0.0, 2)


def build(k):
    k.material("plinth", (27, 183, 175), 0.45, 0.4)
    k.material("plinth_rim", (43, 223, 179), 0.45, 0.35)
    k.material("plinth_dark", (12, 110, 145), 0.45, 0.4)
    k.material("plinth_navy", (6, 75, 142), 0.45, 0.45)
    k.material("canopy", (59, 195, 223), 0.15, 0.15)
    k.material("canopy_hoop", (45, 158, 193), 0.4, 0.3)
    k.material("glow", (235, 120, 0), 0.2, 0.4, 0.9)
    k.material("glow_green", (190, 240, 60), 0.2, 0.4, 0.8)
    h = 0.38
    k.block(0.0, 0.0, 0.0, 1.0, 1.0, h - 0.04, "plinth", 0.02, name="plinth")
    k.block(-0.005, -0.005, h - 0.05, 1.005, 1.005, h, "plinth_rim", 0.015, name="rim")
    k.block(0.03, 0.03, 0.03, 0.97, 0.97, h - 0.13, "plinth_dark", 0.01, name="band")
    k.block(0.01, 0.01, 0.0, 0.99, 0.99, 0.03, "plinth_navy", 0.01, name="foot")
    for i in range(1, 5): # the band's panels
        t = i / 5
        k.block(t - 0.006, 0.02, 0.03, t + 0.006, 0.98, h - 0.13, "plinth_navy", 0.0, name="seam")
        k.block(0.02, t - 0.006, 0.03, 0.98, t + 0.006, h - 0.13, "plinth_navy", 0.0, name="seam")
    k.block(0.21, 0.995, h - 0.12, 0.29, 1.01, h - 0.07, "glow", 0.004, name="lamp")
    k.block(0.48, 0.995, h - 0.12, 0.56, 1.01, h - 0.07, "glow_green", 0.004, name="lamp")
    # The canopy and its hoops.
    # It lies across the tile's diagonal (south-west to north-east): made along e, then turned towards the north.
    ec, sc, L, W = 0.60, 0.46, 0.50, 0.32
    box = (ec - L, ec + L, sc - W, sc + W, h, 0.72)
    k.spin(pillow(k, *box, "canopy", 3.4, name="canopy"), 66, ec, sc)
    for ea in (ec - 0.2, ec + 0.12):
        k.spin(pillow(k, *box, "canopy_hoop", 3.4, (ea, ea + 0.025), 0.005, name="hoop"), 66, ec, sc)
