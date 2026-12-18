"""The alien sub's hull, a diagonal stretch of its gold outer band (facing south-east, along the tile's diagonal),
with a great round porthole: dark blue glass, faintly lit from inside, in a yellow ring set in a bronze collar."""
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


def fring(k, F, fc, uc, R, rt, nc, mat, verts=48, tube=12, name="fring", squash=1.0, flat=1.0):
    """A ring round (fc, uc) on the face: R its radius, rt its tube's, map units; nc its middle's height out."""
    bm = bmesh.new()
    rings = []
    for i in range(verts):
        t = 2 * math.pi * i / verts
        ring = []
        for j in range(tube):
            q = 2 * math.pi * j / tube
            rr = R + rt * math.cos(q)
            ring.append(bm.verts.new(k.to3(*F.p(fc + rr * math.cos(t) / (F.len * 2.0),
                                                uc + rr * math.sin(t) * squash / 2.4,
                                                nc + flat * rt * math.sin(q) / 2.0))))
        rings.append(ring)
    for i in range(verts):
        a, b = rings[i], rings[(i + 1) % verts]
        for j in range(tube):
            jj = (j + 1) % tube
            bm.faces.new((a[j], b[j], b[jj], a[jj]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return k._obj(name, bm, mat, True, 0.0)


def fstud(k, F, f, u, n, r=0.022, mat="rivet", name="rivet"):
    """A domed rivet head on the face."""
    return fcyl(k, F, f, u, r * 2.0, n, n + 0.012, mat, 12, 0.0, name, r1=r * 0.9)


def band_materials(k):
    k.material("hull_gold", (248, 166, 12), 0.5, 0.36)
    k.material("gold_dark", (120, 78, 36), 0.45, 0.5)
    k.material("gold_light", (255, 196, 40), 0.45, 0.3)
    k.material("rivet", (255, 214, 50), 0.7, 0.25)
    k.material("shadow_blue", (22, 34, 96), 0.4, 0.5)


def build(k):
    band_materials(k)
    k.material("glass", (5, 12, 58), 0.0, 0.12, 0.06)
    k.material("ring", (250, 220, 40), 0.5, 0.3)
    k.material("ring_olive", (130, 130, 30), 0.5, 0.4)
    F = Face((0.0, 1.0), (1.0, 0.0), (1.0, 1.0))
    # the band: back, then the face plate
    fbox(k, F, 0.0, 1.0, 0.0, 0.92, -0.16, -0.1, "hull_gold", 0.03, "band")
    fbox(k, F, 0.0, 1.0, -0.02, 0.93, -0.1, -0.03, "hull_gold", 0.025, "face")
    fbox(k, F, 0.0, 1.0, 0.86, 1.0, -0.05, 0.0, "hull_gold", 0.025, "rim_top")
    fbox(k, F, 0.0, 1.0, -0.02, 0.05, -0.05, 0.0, "hull_gold", 0.02, "rim_bottom")
    for f0, f1 in ((0.0, 0.1), (0.9, 1.0)):
        fbox(k, F, f0, f1, 0.0, 0.9, -0.05, 0.0, "hull_gold", 0.02, "rim_side")
    # the porthole: a bronze collar, the glass bulging a little, the yellow ring with an olive inner edge, bolts
    fc, uc, sq = 0.49, 0.455, 1.1
    fcyl(k, F, fc, uc, 1.06, -0.04, -0.01, "gold_dark", 48, 0.01, "collar", squash=sq)
    fcyl(k, F, fc, uc, 0.96, -0.03, 0.0, "glass", 48, 0.02, "glass", squash=sq)
    fcyl(k, F, fc, uc, 0.80, 0.0, 0.014, "glass", 48, 0.02, "glass_dome", r1=0.55, squash=sq)
    fring(k, F, fc, uc, 1.0, 0.05, 0.005, "ring", 64, 12, "ring", squash=sq)
    fring(k, F, fc, uc, 0.93, 0.025, 0.0, "ring_olive", 64, 8, "ring_inner", squash=sq)
    for i in range(12):
        t = 2 * math.pi * (i + 0.5) / 12
        fstud(k, F, fc + 1.0 * math.cos(t) / (F.len * 2.0), uc + 1.0 * math.sin(t) * sq / 2.4, 0.03, 0.018)
    for f in (0.04, 0.96):
        for u in (0.12, 0.5, 0.88):
            fstud(k, F, f, u, 0.0)
