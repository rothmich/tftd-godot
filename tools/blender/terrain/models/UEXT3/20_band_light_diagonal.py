"""The alien sub's hull, a diagonal stretch of its gold outer band (facing south-east, along the tile's diagonal):
a thick gold plate with riveted rims and, sunk in a bronze-lipped frame, a glowing cyan light tube held by a clamp."""
import math, bmesh


class Face:
    """A flat face of the hull from plan point a to b (e, s), its outside towards out; lean tips its top inward."""

    def __init__(self, a, b, out, lean=0.0, off=0.0):
        self.a, self.b, self.lean, self.off = a, b, lean, off
        self.len = math.dist(a, b)
        n = math.hypot(*out)
        self.out = (out[0] / n, out[1] / n)

    def p(self, f, u, n):
        n = n + self.off - self.lean * u
        return (self.a[0] + (self.b[0] - self.a[0]) * f + self.out[0] * n,
                self.a[1] + (self.b[1] - self.a[1]) * f + self.out[1] * n, u)


def fbox(k, F, f0, f1, u0, u1, n0, n1, mat, bevel=0.02, name="fbox"):
    """A block on the face: f0..f1 along it, u0..u1 up, n0..n1 out."""
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        x, y, z = v.co.x + 0.5, v.co.y + 0.5, v.co.z + 0.5
        v.co = k.to3(*F.p(f0 + x * (f1 - f0), u0 + z * (u1 - u0), n0 + y * (n1 - n0)))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    size = min(abs(f1 - f0) * F.len * 2.0, abs(u1 - u0) * 2.4, abs(n1 - n0) * 2.0)
    bevel = min(bevel, 0.45 * size)
    return k._obj(name, bm, mat, bevel >= 0.01, bevel, 3)


def fcyl(k, F, fc, uc, r, n0, n1, mat, verts=32, bevel=0.0, name="fcyl", r1=None, squash=1.0):
    """A disc or short drum standing out of the face, round in the world: centre (fc, uc), r map units."""
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=verts, radius1=1.0, radius2=1.0 if r1 is None else r1 / r,
                          depth=1.0)
    for v in bm.verts:
        x, y, z = v.co.x, v.co.y, v.co.z + 0.5
        v.co = k.to3(*F.p(fc + x * r / (F.len * 2.0), uc + y * r * squash / 2.4, n0 + z * (n1 - n0)))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return k._obj(name, bm, mat, True, bevel, 2)


def fstud(k, F, f, u, n, r=0.022, mat="rivet", name="rivet"):
    """A domed rivet head on the face."""
    return fcyl(k, F, f, u, r * 2.0, n, n + 0.012, mat, 12, 0.0, name, r1=r * 0.9)


def band_materials(k):
    k.material("hull_gold", (248, 166, 12), 0.5, 0.36)
    k.material("gold_dark", (120, 78, 36), 0.45, 0.5)
    k.material("gold_light", (255, 196, 40), 0.45, 0.3)
    k.material("rivet", (255, 214, 50), 0.7, 0.25)
    k.material("shadow_blue", (22, 34, 96), 0.4, 0.5)


def band_frame(k, F, w, u_top=1.0, u_bot=-0.02, back=-0.16, rim=-0.1, bead=True):
    """The thick gold band on face F, with an opening w = (f0, f1, u0, u1) framed by a bronze lip and a gold bead.
    Returns the opening's inside (f0, f1, u0, u1)."""
    f0, f1, u0, u1 = w
    fbox(k, F, 0.0, 1.0, u_bot + 0.02, u_top - 0.08, back, rim, "hull_gold", 0.03, "band")
    fbox(k, F, 0.0, 1.0, u1, u_top - 0.07, rim, -0.03, "hull_gold", 0.02, "rim_back")
    fbox(k, F, 0.0, 1.0, u1, u_top, -0.04, 0.0, "hull_gold", 0.025, "rim_top")
    fbox(k, F, 0.0, 1.0, u_bot, u0, rim, 0.0, "hull_gold", 0.025, "rim_bottom")
    fbox(k, F, 0.0, f0, u0 - 0.04, u1 + 0.04, rim, 0.0, "hull_gold", 0.025, "rim_side")
    fbox(k, F, f1, 1.0, u0 - 0.04, u1 + 0.04, rim, 0.0, "hull_gold", 0.025, "rim_side")
    lf, lu = 0.04 * 1.414 / F.len, 0.06
    for a0, a1, b0, b1 in ((f0, f1, u1 - lu, u1), (f0, f1, u0, u0 + lu), (f0, f0 + lf, u0, u1), (f1 - lf, f1, u0, u1)):
        fbox(k, F, a0, a1, b0, b1, rim, -0.006, "gold_dark", 0.01, "lip")
    g0, g1, h0, h1 = f0 + lf * 0.75, f1 - lf * 0.75, u0 + lu * 0.85, u1 - lu * 0.85
    if bead:
        bf = 0.03 * 1.414 / F.len
        for a0, a1, b0, b1 in ((g0, g1, h1 - 0.04, h1), (g0, g1, h0, h0 + 0.04), (g0, g0 + bf, h0, h1), (g1 - bf, g1, h0, h1)):
            fbox(k, F, a0, a1, b0, b1, rim + 0.04, -0.02, "gold_light", 0.006, "bead")
    return g0, g1, h0, h1


def build(k):
    band_materials(k)
    k.material("lamp_back", (16, 36, 110), 0.3, 0.4)
    k.material("lamp", (40, 160, 220), 0.0, 0.2, 0.45)
    k.material("lamp_core", (140, 226, 250), 0.0, 0.1, 1.2)
    k.material("lamp_dim", (30, 100, 190), 0.0, 0.25, 0.3)
    F = Face((0.0, 1.0), (1.0, 0.0), (1.0, 1.0))
    g0, g1, h0, h1 = band_frame(k, F, (0.13, 0.87, 0.14, 0.79))
    fbox(k, F, g0, g1, h0, h1, -0.09, -0.06, "lamp_back", 0.0, "lamp_back")
    # the light: a fat glowing tube, a brighter core strip on it, a dimmer tube under it, and a clamp
    fbox(k, F, g0 + 0.01, g1 - 0.01, 0.40, 0.68, -0.09, -0.035, "lamp", 0.04, "lamp")
    fbox(k, F, g0 + 0.01, g1 - 0.01, 0.24, 0.34, -0.09, -0.05, "lamp_dim", 0.02, "lamp_low")
    a, b = F.p(g0 + 0.03, 0.55, -0.035), F.p(g1 - 0.03, 0.55, -0.035)
    k.bar(a, b, 0.014, "lamp_core", 12, name="core")
    fbox(k, F, 0.41, 0.46, h0, h1, -0.07, -0.025, "lamp_back", 0.006, "clamp")
    fbox(k, F, 0.415, 0.455, 0.38, 0.7, -0.03, -0.012, "lamp_dim", 0.004, "clamp_band")
    for f in (0.16, 0.38, 0.62, 0.84):
        fstud(k, F, f, 0.92, 0.0)
        fstud(k, F, f, 0.04, 0.0)
    for u in (0.2, 0.38, 0.56, 0.72):
        fstud(k, F, 0.045, u, 0.0)
        fstud(k, F, 0.955, u, 0.0)
    for f0, f1 in ((0.02, 0.1), (0.9, 0.98)):
        fbox(k, F, f0, f1, 0.015, 0.05, -0.02, 0.004, "shadow_blue", 0.004, "drain")
