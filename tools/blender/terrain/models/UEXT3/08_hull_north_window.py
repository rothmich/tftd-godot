"""The alien sub's hull in a north wall, with a porthole: the thick gold hull, hammered and plated, riveted rails
along its foot and shoulder, and toward its west end a tall oval window of deep-blue glass, domed, lit from within,
in a gold collar and yellow ring with bolts; a small Y-braced panel beside it."""
import math, random, bmesh

T = 0.375 # the hull's thickness, out from the wall's line
# The hull's section (d out from the wall's line, u up): a foot sloping in to the ground, a straight face, a rounded top.
HULL = [(0.0, 0.0), (0.15, 0.06), (0.27, 0.11), (0.34, 0.16), (0.375, 0.24), (0.375, 0.80), (0.36, 0.85),
        (0.32, 0.895), (0.24, 0.93), (0.12, 0.955), (0.0, 0.96)]
# On a diagonal the section is drawn in across by this, so that a diagonal stretch's faces meet an edge stretch's
# square across the tile's corner; there the coupler post (UEXT3_03, _04) closes the joint.
DIAG = math.sqrt(0.5)
SEAM = 0.006 # the dark joint at each end of a stretch, as a fraction of it


class Face:
    """A stretch of the hull in plan from a to b (e, s), its outside towards out, the section standing on the line a-b
    drawn in across by sc. p(f, u, n): f along it (0..1), u up, n out from its flat outer face, in tiles."""

    def __init__(self, a, b, out, sc=1.0):
        self.a, self.b, self.sc = a, b, sc
        self.len = math.dist(a, b)
        m = math.hypot(*out)
        self.out = (out[0] / m, out[1] / m)

    def p(self, f, u, n):
        n = n + T * self.sc
        return (self.a[0] + (self.b[0] - self.a[0]) * f + self.out[0] * n,
                self.a[1] + (self.b[1] - self.a[1]) * f + self.out[1] * n, u)

    def n(self, d):
        """The n of a point of the section d out from the wall's line."""
        return (d - T) * self.sc


def north_face():
    """A stretch on the tile's north edge, f from its east end to its west."""
    return Face((1.0, 0.0), (0.0, 0.0), (0.0, 1.0))


def west_face():
    """A stretch on the tile's west edge, f from its south end to its north."""
    return Face((0.0, 1.0), (0.0, 0.0), (1.0, 0.0))


def diagonal_face():
    """A stretch on the tile's diagonal from its south-west corner to its north-east, facing south-east."""
    return Face((0.0, 1.0), (1.0, 0.0), (1.0, 1.0), DIAG)


def shrink(prof, dd, du):
    """The section drawn in by dd from its outer face and du from its top (a seam's floor)."""
    return [(min(d, T - dd) if d > 0 else d, min(u, 0.96 - du)) for d, u in prof]


def dense(prof, step=0.035):
    """The section with points added up its straight outer face, so that the face can be worked."""
    out = []
    for (d0, u0), (d1, u1) in zip(prof, prof[1:]):
        out.append((d0, u0))
        if d0 == d1 == T and u1 > u0:
            n = int((u1 - u0) / step)
            out += [(T, u0 + (u1 - u0) * i / n) for i in range(1, n)]
    out.append(prof[-1])
    return out


def skin(k, F, prof, f0, f1, mat="hull_gold", dent=None, bevel=0.012, name="hull"):
    """The section prof [(d, u), ...] swept along the face from f0 to f1; dent(f, u) sinks its outer face a little."""
    if dent:
        prof = dense(prof)
    steps = max(1, int(round((f1 - f0) * F.len * 26))) if dent else 1
    bm = bmesh.new()
    rings = []
    for i in range(steps + 1):
        f = f0 + (f1 - f0) * i / steps
        ring = []
        for d, u in prof:
            n = F.n(d)
            if dent and d == T and 0 < i < steps:
                n -= dent(f, u)
            ring.append(bm.verts.new(k.to3(*F.p(f, u, n))))
        rings.append(ring)
    bm.faces.new(rings[0])
    bm.faces.new(rings[-1])
    m = len(prof)
    for a, b in zip(rings, rings[1:]):
        for j in range(m):
            jj = (j + 1) % m
            bm.faces.new((a[j], a[jj], b[jj], b[j]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return k._obj(name, bm, mat, True, bevel, 3)


def worked(F, seed, holes=(), u0=0.27, u1=0.77):
    """A worked face: shallow dimples hammered into it here and there, none at its ends or round an opening."""
    rnd = random.Random(seed)
    pits = [(rnd.uniform(0.03, 0.97), rnd.uniform(u0, u1), rnd.uniform(0.05, 0.12), rnd.uniform(0.004, 0.008))
            for _ in range(int(14 * F.len))]

    def dent(f, u):
        if u <= u0 or u >= u1:
            return 0.0
        for a0, a1, b0, b1 in holes:
            if a0 - 0.04 < f < a1 + 0.04 and b0 - 0.04 < u < b1 + 0.04:
                return 0.0
        s = 0.0
        for pf, pu, r, depth in pits:
            dx, du = (f - pf) * F.len, (u - pu) * 1.2
            q = (dx * dx + du * du) / (r * r)
            if q < 1.0:
                s += depth * (1.0 - q) ** 2
        edge = min(1.0, f * F.len / 0.05, (1.0 - f) * F.len / 0.05, (u - u0) / 0.03, (u1 - u) / 0.03)
        return min(s, 0.011) * max(0.0, edge)
    return dent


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


def fstrip(k, F, a, b, w, n0, n1, mat, bevel=0.008, name="strip"):
    """A straight flat bar on the face from (f, u) a to b, w wide (tiles), n0..n1 out."""
    ax, ay, bx, by = a[0] * F.len, a[1] * 1.2, b[0] * F.len, b[1] * 1.2
    ln = math.hypot(bx - ax, by - ay)
    px, py = -(by - ay) / ln * w / 2, (bx - ax) / ln * w / 2
    corners = [(ax + px, ay + py), (bx + px, by + py), (bx - px, by - py), (ax - px, ay - py)]
    bm = bmesh.new()
    lo = [bm.verts.new(k.to3(*F.p(x / F.len, y / 1.2, n0))) for x, y in corners]
    hi = [bm.verts.new(k.to3(*F.p(x / F.len, y / 1.2, n1))) for x, y in corners]
    bm.faces.new(lo)
    bm.faces.new(hi)
    for i in range(4):
        j = (i + 1) % 4
        bm.faces.new((lo[i], lo[j], hi[j], hi[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return k._obj(name, bm, mat, True, bevel, 2)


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


def fstud(k, F, f, u, n, r=0.016, mat="rivet", name="rivet"):
    """A domed rivet head on the face."""
    return fcyl(k, F, f, u, r * 2.0, n, n + 0.01, mat, 10, 0.0, name, r1=r * 0.9)


def hull_materials(k):
    k.material("hull_gold", (248, 166, 12), 0.5, 0.36)
    k.material("gold_dark", (120, 78, 36), 0.45, 0.5)
    k.material("gold_light", (255, 196, 40), 0.45, 0.3)
    k.material("seam", (70, 46, 26), 0.4, 0.55)
    k.material("rivet", (255, 214, 50), 0.7, 0.25)
    k.material("shadow_blue", (22, 34, 96), 0.4, 0.5)


def hull_body(k, F, w=None, depth=0.08, seed=1, holes=()):
    """The hull along the face, its outer face worked, a dark seam at each end where it meets the next stretch; and if
    w = (f0, f1, u0, u1) is given, an opening sunk depth into its face there, lined in bronze."""
    sf = SEAM / F.len
    core = shrink(HULL, 0.014, 0.012)
    for a0, a1 in ((0.0, sf), (1.0 - sf, 1.0)):
        skin(k, F, core, a0, a1, "seam", None, 0.0, "seam")
    if w is None:
        skin(k, F, HULL, sf, 1.0 - sf, "hull_gold", worked(F, seed, holes), 0.012, "hull")
        return
    f0, f1, u0, u1 = w
    dent = worked(F, seed, tuple(holes) + (w,))
    notched = HULL[:4] + [(T, 0.24), (T, u0), (T - depth, u0), (T - depth, u1), (T, u1)] + HULL[5:]
    skin(k, F, HULL, sf, f0, "hull_gold", dent, 0.012, "hull")
    skin(k, F, notched, f0, f1, "hull_gold", dent, 0.012, "hull")
    skin(k, F, HULL, f1, 1.0 - sf, "hull_gold", dent, 0.012, "hull")
    nd = depth * F.sc
    lf = 0.02 / F.len
    for a0, a1 in ((f0 - 0.004 / F.len, f0 + lf), (f1 - lf, f1 + 0.004 / F.len)):
        fbox(k, F, a0, a1, u0, u1, -nd, 0.0, "gold_dark", 0.006, "lining")
    for b0, b1 in ((u0 - 0.004, u0 + 0.03), (u1 - 0.03, u1 + 0.004)):
        fbox(k, F, f0, f1, b0, b1, -nd, 0.0, "gold_dark", 0.006, "lining")


def strakes(k, F, gaps=(), every=0.085):
    """The riveted rails along the hull where its foot meets its face and where its face rounds over to its top, a
    row of rivets over its shoulder, and rivets down the ends of the stretch: the plates' fastenings."""
    sf = SEAM / F.len
    spans = [(sf, 1.0 - sf)]
    for g0, g1 in gaps: # an opening the rails stop short of
        spans = [s for a, b in spans for s in ((a, min(b, g0)), (max(a, g1), b)) if s[1] - s[0] > 0.02]
    for u0, u1, n0 in ((0.232, 0.262, -0.03), (0.802, 0.83, -0.035)):
        for a, b in spans:
            fbox(k, F, a, b, u0, u1, n0, 0.008, "hull_gold", 0.008, "rail")
            m = max(1, int((b - a) * F.len / every))
            for i in range(m):
                fstud(k, F, a + (b - a) * (i + 0.5) / m, (u0 + u1) / 2, 0.008, 0.012)
    m = max(2, int(F.len / every))
    for i in range(m): # over the shoulder
        f = (i + 0.5) / m
        if any(g0 - 0.02 < f < g1 + 0.02 for g0, g1 in gaps):
            continue
        k.ball(*F.p(f, 0.888, F.n(0.325)), 0.011, "rivet", 0.7, "rivet")
    for f in (0.035 / F.len, 1.0 - 0.035 / F.len): # down the ends
        for i in range(7):
            fstud(k, F, f, 0.31 + i * 0.07, 0.0, 0.011)


def panel(k, F, f0, f1, u0=0.3, u1=0.74, light="gold_light"):
    """A sunk panel: a dark groove round it, and in it a raised Y-brace (a stem up from its foot, two arms to its top
    corners), riveted where the bars end."""
    g = 0.016
    lf = g / F.len
    for a0, a1, b0, b1 in ((f0, f1, u0, u0 + g * 1.2), (f0, f1, u1 - g * 1.2, u1), (f0, f0 + lf, u0, u1),
                           (f1 - lf, f1, u0, u1)):
        fbox(k, F, a0, a1, b0, b1, -0.004, 0.003, "seam", 0.0, "groove")
    fm, um = (f0 + f1) / 2, u0 + (u1 - u0) * 0.48
    ins = 0.05 / F.len
    for a, b in (((fm, u0 + 0.03), (fm, um)), ((fm, um), (f0 + ins, u1 - 0.04)), ((fm, um), (f1 - ins, u1 - 0.04))):
        fstrip(k, F, a, b, 0.05, -0.002, 0.016, light, 0.008, "brace")
    fcyl(k, F, fm, um, 0.06, 0.0, 0.024, light, 16, 0.006, "boss")
    for p in ((fm, u0 + 0.045), (f0 + ins, u1 - 0.045), (f1 - ins, u1 - 0.045)):
        fstud(k, F, p[0], p[1], 0.016, 0.012)
    for f in (f0 + 0.03 / F.len, f1 - 0.03 / F.len): # rivets inside the groove's corners
        for u in (u0 + 0.04, u1 - 0.04):
            fstud(k, F, f, u, 0.0, 0.011)


def porthole(k, F, fc, uc=0.53, r=0.44, sq=1.85):
    """A tall oval porthole of dark blue glass, faintly lit from inside, in a gold collar and a yellow ring, bolted."""
    k.material("glass", (5, 12, 58), 0.0, 0.12, 0.06)
    k.material("ring", (250, 220, 40), 0.5, 0.3)
    k.material("glint", (200, 240, 255), 0.0, 0.2, 1.2)
    fcyl(k, F, fc, uc, r + 0.07, -0.06, 0.03, "hull_gold", 48, 0.03, "collar", squash=sq)
    fring(k, F, fc, uc, r + 0.03, 0.045, 0.035, "ring", 64, 12, "ring", squash=sq)
    fcyl(k, F, fc, uc, r, 0.0, 0.05, "glass", 48, 0.02, "glass", squash=sq)
    fcyl(k, F, fc, uc, r * 0.82, 0.05, 0.065, "glass", 48, 0.02, "glass_dome", r1=r * 0.5, squash=sq)
    fcyl(k, F, fc - 0.32 * r / (F.len * 2.0), uc + 0.45 * r * sq / 2.4, 0.03, 0.06, 0.075, "glint", 12, 0.0, "glint")
    for i in range(12):
        a = 2 * math.pi * (i + 0.5) / 12
        fstud(k, F, fc + (r + 0.075) * math.cos(a) / (F.len * 2.0), uc + (r + 0.075) * sq * math.sin(a) / 2.4, 0.03,
              0.014)


def build(k):
    hull_materials(k)
    F = north_face()
    fc = 0.66
    hull_body(k, F, seed=108, holes=((0.4, 0.92, 0.12, 0.94),))
    strakes(k, F, gaps=((0.4, 0.92),))
    panel(k, F, 0.07, 0.35)
    porthole(k, F, fc)
