"""The alien sub's hull in a north wall: the thick gold hull (sloping foot, rounded top) with a recess sunk in its
face holding a glowing cyan lamp in a green-cyan rim over a slotted bronze housing; at its east end the dark cut
section."""
import math, bmesh

T = 0.375 # the hull's thickness out from the tile's edge, as the plain stretches (UEXT3_00, _02) have it
# The hull's section (d out from the tile's edge, u up): a foot sloping in to the ground, a straight face, a rounded top.
HULL = [(0.0, 0.0), (0.15, 0.06), (0.27, 0.11), (0.34, 0.16), (0.375, 0.24), (0.375, 0.80), (0.36, 0.85),
        (0.32, 0.895), (0.24, 0.93), (0.12, 0.955), (0.0, 0.96)]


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


def rounded(f0, f1, u0, u1, rf, ru, corners=(1, 1, 1, 1), steps=6):
    """A rectangle's outline on the face with rounded corners (bottom-left, bottom-right, top-right, top-left)."""
    pts = []
    for (cf, cu, a0), on in zip(((f0 + rf, u0 + ru, 180), (f1 - rf, u0 + ru, 270), (f1 - rf, u1 - ru, 0),
                                 (f0 + rf, u1 - ru, 90)), corners):
        if not on:
            pts.append((cf - rf if a0 in (180, 90) else cf + rf, cu - ru if a0 in (180, 270) else cu + ru))
            continue
        for i in range(steps + 1):
            t = math.radians(a0 + 90 * i / steps)
            pts.append((cf + rf * math.cos(t), cu + ru * math.sin(t)))
    return pts


def side_face(west):
    """The face of a straight stretch of the hull on the tile's west (or north) edge, f from the end where it meets
    the diagonal stretch (south, or east) to its other end; n out from its face, so n = d - T."""
    if west:
        return Face((T, 1.0), (T, 0.0), (1.0, 0.0))
    return Face((1.0, T), (0.0, T), (0.0, 1.0))


def sweep(k, F, prof, f0, f1, mat, bevel=0.01, name="sweep"):
    """The section prof [(d, u), ...] swept along the face from f0 to f1."""
    bm = bmesh.new()
    A = [bm.verts.new(k.to3(*F.p(f0, u, d - T))) for d, u in prof]
    B = [bm.verts.new(k.to3(*F.p(f1, u, d - T))) for d, u in prof]
    bm.faces.new(A)
    bm.faces.new(B)
    for i in range(len(prof)):
        j = (i + 1) % len(prof)
        bm.faces.new((A[i], A[j], B[j], B[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return k._obj(name, bm, mat, True, bevel, 3)


def hull_body(k, F, w=None, depth=0.08):
    """The hull along the face, gold; where it meets the diagonal stretch its cut section, dark, with spars and a
    blue rib; and if w = (f0, f1, u0, u1) is given, an opening sunk depth into its face there."""
    k.material("hull_core", (34, 40, 84), 0.45, 0.5)
    k.material("hull_spar", (176, 116, 40), 0.55, 0.42)
    k.material("hull_rib", (20, 50, 150), 0.45, 0.4)
    core = [(min(d, T - 0.03), min(u, 0.93)) for d, u in HULL]
    sweep(k, F, core, 0.0, 0.03, "hull_core", 0.004, "core")
    for u, d1 in ((0.3, T - 0.02), (0.52, T - 0.1), (0.72, T - 0.03)): # spars standing out of the section
        fbox(k, F, -0.012, 0.03, u, u + 0.06, 0.04 - T, d1 - T, "hull_spar", 0.006, "spar")
    fbox(k, F, -0.008, 0.03, 0.14, 0.86, 0.16 - T, 0.25 - T, "hull_rib", 0.006, "rib")
    if w is None:
        sweep(k, F, HULL, 0.03, 1.0, "hull_gold", 0.012, "hull")
        return
    f0, f1, u0, u1 = w
    notched = HULL[:4] + [(T, 0.24), (T, u0), (T - depth, u0), (T - depth, u1), (T, u1)] + HULL[5:]
    sweep(k, F, HULL, 0.03, f0, "hull_gold", 0.012, "hull")
    sweep(k, F, notched, f0, f1, "hull_gold", 0.012, "hull")
    sweep(k, F, HULL, f1, 1.0, "hull_gold", 0.012, "hull")
    # the opening's walls: bronze, a thin gold bead round its mouth
    for a0, a1 in ((f0 - 0.004, f0 + 0.02), (f1 - 0.02, f1 + 0.004)):
        fbox(k, F, a0, a1, u0, u1, -depth, 0.0, "gold_dark", 0.006, "lining")
    for b0, b1 in ((u0 - 0.004, u0 + 0.03), (u1 - 0.03, u1 + 0.004)):
        fbox(k, F, f0, f1, b0, b1, -depth, 0.0, "gold_dark", 0.006, "lining")


def side_rivets(k, F, pts):
    for f, u in pts:
        fstud(k, F, f, u, 0.0)


def build(k):
    band_materials(k)
    k.material("lamp_back", (16, 36, 110), 0.3, 0.4)
    k.material("lamp", (50, 190, 225), 0.0, 0.15, 0.5)
    k.material("lamp_core", (150, 232, 250), 0.0, 0.1, 1.5)
    k.material("lamp_rim", (40, 200, 170), 0.3, 0.3, 0.15)
    F = side_face(False)
    f0, f1, u0, u1 = 0.17, 0.8, 0.26, 0.8
    hull_body(k, F, (f0, f1, u0, u1), 0.1)
    fbox(k, F, f0, f1, u0, u1, -0.1, -0.085, "lamp_back", 0.0, "lamp_back")
    fbox(k, F, f1 - 0.1, f1, u0, u1, -0.1, -0.01, "shadow_blue", 0.004, "lining_n")
    # under the lamp a bronze housing with dark slots; the lamp a glowing dome in a green-cyan rim
    fbox(k, F, f0 + 0.02, f1 - 0.1, u0, 0.42, -0.1, -0.05, "gold_dark", 0.01, "housing")
    for u in (0.29, 0.35):
        fbox(k, F, f0 + 0.06, f1 - 0.14, u, u + 0.03, -0.055, -0.045, "lamp_back", 0.0, "slot")
    fc, uc = 0.45, 0.64
    fring(k, F, fc, uc, 0.46, 0.05, -0.07, "lamp_rim", 48, 10, "lamp_rim")
    fcyl(k, F, fc, uc, 0.46, -0.09, -0.05, "lamp", 40, 0.01, "lamp")
    fcyl(k, F, fc, uc, 0.4, -0.05, 0.01, "lamp", 40, 0.02, "lamp_dome", r1=0.2)
    fcyl(k, F, fc - 0.03, uc + 0.04, 0.1, -0.01, 0.02, "lamp_core", 16, 0.0, "lamp_core")
    side_rivets(k, F, [(f, 0.86) for f in (0.16, 0.38, 0.6, 0.82)] + [(0.09, u) for u in (0.34, 0.5, 0.66)] +
                [(0.9, u) for u in (0.34, 0.5, 0.66)])
