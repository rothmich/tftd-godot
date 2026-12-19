"""Helpers for the port's plant, machinery, skips, drums and tyres (PORT01_75..94, PORT02_37..42, _50, _77). Not a part
itself (its name starts with "_"): each of those pieces loads it under the module name "port_b4", after port_shared:

    _spec = importlib.util.spec_from_file_location("port_b4", os.path.join(<the PORT01 folder>, "_batch4.py"))
    b4 = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(b4)

Coordinates are the kit's: e east, s south (tiles), u up (levels).
"""
import math, random
import bmesh
from mathutils import Vector, Matrix

TX, TZ = 2.0, 2.4


def extra_materials(k):
    """Colours the port's palette has no name for: the plant's rubber and the tarpaulin."""
    m = k.material
    m("tyre", (28, 100, 165), 0.05, 0.7)       # the blue rubber of the tyres (the game's 1764a2 / 234d86)
    m("tyre_dark", (14, 58, 138), 0.05, 0.75)    # its shaded tread (0f509b..00288b)
    m("tyre_light", (45, 158, 193), 0.05, 0.55) # the bead's highlight (1e78aa / 268cb2)
    m("tarp", (0, 236, 246), 0.0, 0.5, 0.12)        # the cyan tarpaulin
    m("tarp_dark", (0, 176, 206), 0.0, 0.55)    # its folds


def hull(k, pts, mat, bevel=0.01, name="hull", smooth=False):
    """The convex hull of tile points [(e, s, u), ...]: wedges, slanted plates, hopper sides, cab bodies."""
    bm = bmesh.new()
    for p in pts:
        bm.verts.new(k.to3(*p))
    res = bmesh.ops.convex_hull(bm, input=bm.verts)
    for g in res.get("geom_interior", []):
        if isinstance(g, bmesh.types.BMVert):
            bm.verts.remove(g)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return k._obj(name, bm, mat, smooth or bevel >= 0.004, bevel, 2)


def plate(k, corners, t, mat, bevel=0.006, name="plate"):
    """A flat plate t thick (tiles, measured in the world) through the four corners [(e, s, u)] (in order round),
    thickened to one side of their plane (the side the corners turn left about)."""
    w = [k.to3(*c) for c in corners]
    n = (w[1] - w[0]).cross(w[3] - w[0]).normalized() * (t * TX)
    bm = bmesh.new()
    for p in w:
        bm.verts.new(p)
    for p in w:
        bm.verts.new(p + n)
    bmesh.ops.convex_hull(bm, input=bm.verts)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return k._obj(name, bm, mat, bevel >= 0.004, bevel, 2)


def frustum(k, e0, s0, e1, s1, u0, u1, inset, mat, bevel=0.006, name="frustum"):
    """A box whose top is drawn in by inset (tiles) all round: a lid with chamfered edges."""
    pts = [(e0, s0, u0), (e1, s0, u0), (e0, s1, u0), (e1, s1, u0),
           (e0 + inset, s0 + inset, u1), (e1 - inset, s0 + inset, u1), (e0 + inset, s1 - inset, u1),
           (e1 - inset, s1 - inset, u1)]
    return hull(k, pts, mat, bevel, name)


def ring(k, e, s, u, r_out, r_in, width, axis=(0.0, 0.0, 1.0), mat="tyre", segs=32, sect=10, name="tyre", spin=0.0):
    """A tyre: a ring of rounded section from r_in to r_out (tiles), width wide along its axis (a world direction:
    (0, 0, 1) lies flat, (1, 0, 0) stands with its axis east-west), its middle at tile point (e, s, u)."""
    bm = bmesh.new()
    rm, rr = (r_out + r_in) / 2.0 * TX, (r_out - r_in) / 2.0 * TX
    hw = width / 2.0 * TX
    # the section: a rounded rectangle, rr across (radially) and hw along the axis
    sec = []
    for j in range(sect):
        a = 2.0 * math.pi * j / sect
        c, s_ = math.cos(a), math.sin(a)
        # superellipse: squarer than a circle, as a tyre's section is
        x = math.copysign(abs(c) ** 0.6, c) * rr
        z = math.copysign(abs(s_) ** 0.6, s_) * hw
        sec.append((x, z))
    rings = []
    for i in range(segs):
        t = 2.0 * math.pi * i / segs + spin
        ct, st = math.cos(t), math.sin(t)
        rings.append([bm.verts.new(Vector(((rm + x) * ct, (rm + x) * st, z))) for x, z in sec])
    for i in range(segs):
        a, b = rings[i], rings[(i + 1) % segs]
        for j in range(sect):
            jj = (j + 1) % sect
            bm.faces.new((a[j], b[j], b[jj], a[jj]))
    ax = Vector(axis).normalized()
    rot = ax.to_track_quat("Z", "Y").to_matrix().to_4x4()
    c = k.to3(e, s, u)
    for v in bm.verts:
        v.co = (rot @ v.co.to_4d()).to_3d() + c
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return k._obj(name, bm, mat, True, 0.0, 2)


def tyre(k, e, s, u, r_out, r_in, width, axis=(0.0, 0.0, 1.0), seed=1):
    """A blue tyre: the ring in the rubber, a darker tread band round its outside, a pale bead round the hole."""
    ring(k, e, s, u, r_out, r_in + (r_out - r_in) * 0.12, width, axis, "tyre", name="tyre")
    ring(k, e, s, u, r_out + 0.006, r_out - (r_out - r_in) * 0.35, width * 0.82, axis, "tyre_dark", name="tread")
    ring(k, e, s, u, r_in + (r_out - r_in) * 0.32, r_in, width * 0.7, axis, "tyre_light", sect=8, name="bead")


def mottle(k, e, s, r, u0, u1, mats, n=60, seed=1, size=(0.025, 0.05)):
    """Patches of rust on a drum's side: flat flakes laid on the cylinder at (e, s) radius r between u0 and u1."""
    rnd = random.Random(seed)
    for i in range(n):
        a = rnd.uniform(0, 2 * math.pi)
        # the visible half (south-east) gets most of them
        if rnd.random() < 0.75:
            a = rnd.uniform(-math.pi * 0.75, math.pi * 0.25) # world angle: east is 0, south is -pi/2
        u = rnd.uniform(u0 + 0.03, u1 - 0.03)
        w = rnd.uniform(*size)
        h = w * rnd.uniform(0.5, 1.2)
        ca, sa = math.cos(a), math.sin(a)
        # tile e = east, s = south = -world y
        pe, ps = e + ca * r, s - sa * r
        te, ts = -sa, -ca # along the surface (tile terms)
        d = 0.004
        pts = []
        for du in (-h / 2, h / 2):
            for dw in (-w / 2, w / 2):
                for out in (-0.006, d):
                    pts.append((pe + te * dw + ca * out, ps + ts * dw - sa * out, u + du * (TX / TZ)))
        hull(k, pts, mats[i % len(mats)], 0.0, "rust_patch")


def rusty_drum(k, port, e, s, r, u1, seed=1,
               mats=("rust_brown", "rust_orange", "rust_dark", "wood_dark", "rust_brown", "rail_steel", "brick_light")):
    """An oil drum (port, the shared module's drum()) with the mottled rust of the game's drums over it."""
    port.drum(k, e, s, r, 0.0, u1, "rust", "rust_orange", "rust")
    mottle(k, e, s, r + 0.002, 0.0, u1, mats, n=170, seed=seed, size=(0.035, 0.075))
    rnd = random.Random(seed)
    for i in range(14): # rust on the lid too
        a, d = rnd.uniform(0, 2 * math.pi), rnd.uniform(0.0, r * 0.75)
        w = rnd.uniform(0.04, 0.09)
        pe, ps = e + math.cos(a) * d, s + math.sin(a) * d
        k.prism([(pe - w / 2, ps - w / 3), (pe + w / 2, ps - w / 2), (pe + w / 3, ps + w / 2), (pe - w / 2, ps + w / 3)],
                u1 - 0.006, u1 - 0.002, mats[i % len(mats)], 0.0, "rust_patch")


def stripes(k, e0, e1, s, u0, u1, n=4, back="paint_yellow", stripe="quay_abyss"):
    """The loader's warning panel: upright stripes, n dark ones between n + 1 yellow, on a south face whose front is
    at s (the panel stands from s - 0.02 to s, the dark stripes 0.004 proud of it)."""
    k.block(e0, s - 0.02, u0, e1, s, u1, back, 0.004, "stripes")
    w = (e1 - e0) / (2 * n + 1)
    for i in range(n):
        a = e0 + w * (2 * i + 1)
        k.block(a, s - 0.006, u0 + 0.01, a + w, s + 0.004, u1 - 0.01, stripe, 0.0, "stripe")


def patch(k, e, s, r, a, u0, u1, w, mat, out=0.004, name="patch"):
    """A flat strip laid on a drum's side at (e, s) radius r: a in degrees round from the east toward the south
    (0 east, 90 south), from u0 to u1, w tiles wide: paint, a splash, a stencilled mark."""
    a = math.radians(a)
    ca, sa = math.cos(a), math.sin(a) # tile terms: e += ca, s += sa
    te, ts = -sa, ca
    pts = []
    for u in (u0, u1):
        for dw in (-w / 2, w / 2):
            for o in (-0.008, out):
                pe, ps = e + ca * (r + o), s + sa * (r + o)
                pts.append((pe + te * dw, ps + ts * dw, u))
    return hull(k, pts, mat, 0.0, name)


def sheet(k, h, e0=0.0, s0=0.0, e1=1.0, s1=1.0, n=28, t=0.012, mat="tarp", name="tarp"):
    """A draped sheet (the tarpaulin): a surface over the area at height h(e, s) in levels (None where the sheet is
    not: a torn edge, a hole), t tiles thick. Smooth shaded."""
    bm = bmesh.new()
    vs = {}
    for i in range(n + 1):
        for j in range(n + 1):
            e, s = e0 + (e1 - e0) * i / n, s0 + (s1 - s0) * j / n
            u = h(e, s)
            if u is not None:
                vs[i, j] = bm.verts.new(k.to3(e, s, u))
    for i in range(n):
        for j in range(n):
            q = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]
            if all(p in vs for p in q):
                bm.faces.new([vs[p] for p in q])
    for v in [v for v in bm.verts if not v.link_faces]:
        bm.verts.remove(v)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    # all faces up: a heightfield's normals point to +z
    for f in bm.faces:
        f.normal_update()
        if f.normal.z < 0:
            f.normal_flip()
    bmesh.ops.solidify(bm, geom=bm.faces[:], thickness=-t * TX)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return k._obj(name, bm, mat, True, 0.0, 2)


def bump(e, s, ce, cs, re, rs, hgt, p=1.0):
    """A smooth hump hgt high at (ce, cs), re and rs wide: for sheet() heights; p > 1 flattens its top (a heap of
    goods under the sheet rather than a peak)."""
    d = ((e - ce) / re) ** 2 + ((s - cs) / rs) ** 2
    return hgt * math.exp(-d ** p)


def smooth(x):
    """0 below 0, 1 above 1, an S between."""
    x = min(1.0, max(0.0, x))
    return x * x * (3.0 - 2.0 * x)


def at(x, y, u=None, e=None, s=None):
    """The tile point (e, s, u) seen at picture pixel (x, y) of the game's 32 x 40 view (the floor's north-west corner
    at (16, 24), a level 24 pixels), on the plane u = .., e = .. or s = .. given: for placing a part where the game's
    picture of it shows its corners."""
    d1 = (x - 16.0) / 16.0 # e - s
    if u is not None:
        d2 = (y - 24.0 + 24.0 * u) / 8.0
        return ((d1 + d2) / 2.0, (d2 - d1) / 2.0, u)
    if e is not None:
        s = e - d1
    else:
        e = s + d1
    return (e, s, (24.0 + 8.0 * (e + s) - y) / 24.0)


def clamp_tile(p, lo=0.0, hi=1.0):
    e, s, u = p
    return (min(hi, max(lo, e)), min(hi, max(lo, s)), u)


# --- the big yellow skip (PORT01_81..86) ------------------------------------------------------------------------------
SKIP_U = 0.72   # its walls' top
SKIP_T = 0.06   # their thickness
SKIP_FLOOR = 0.05


def skip_wall(k, a, b, n, lo=(0.0, 0.0), hi=(SKIP_U, SKIP_U), t=SKIP_T, ribs=(), rib_side=1, rim=True,
              mat="yellow_dirty", rib_mat="yellow", name="skip_wall"):
    """A plate of the skip's wall from tile point a = (e, s) to b along its line, standing out t toward the unit
    normal n = (de, ds); its foot at lo (at a, at b) and top at hi (levels): a sloped foot or top makes the
    trapezoids and triangles of the skip's ends. ribs: fractions along it where a stiffener stands on the side
    rib_side (+1 the n side, -1 the other); rim: the bright rolled edge along its top."""
    (ea, sa), (eb, sb), (ne, ns) = a, b, n
    pts = []
    for (e, s), l, h in (((ea, sa), lo[0], hi[0]), ((eb, sb), lo[1], hi[1])):
        for o in (0.0, t):
            pts += [(e + ne * o, s + ns * o, l), (e + ne * o, s + ns * o, h - (0.03 if rim else 0.0))]
    hull(k, pts, mat, 0.004, name)
    if rim:
        r = []
        for (e, s), h in (((ea, sa), hi[0]), ((eb, sb), hi[1])):
            for o in (-0.012, t + 0.012):
                r += [(e + ne * o, s + ns * o, h - 0.045), (e + ne * o, s + ns * o, h)]
        hull(k, r, "yellow_bright", 0.006, "rim")
    for f in ribs:
        e, s = ea + (eb - ea) * f, sa + (sb - sa) * f
        l, h = lo[0] + (lo[1] - lo[0]) * f, hi[0] + (hi[1] - hi[0]) * f
        de, ds = eb - ea, sb - sa
        ln = math.hypot(de, ds)
        de, ds = de / ln * 0.022, ds / ln * 0.022
        o0, o1 = (t + 0.003, t + 0.022) if rib_side > 0 else (-0.022, -0.003)
        r = []
        for w in (-1, 1):
            for o in (o0, o1):
                r += [(e + de * w + ne * o, s + ds * w + ns * o, l + 0.04),
                      (e + de * w + ne * o, s + ds * w + ns * o, h - 0.06)]
        hull(k, r, rib_mat, 0.004, "rib")


def skip_floor(k, e0, s0, e1, s1, edges="", edge_mat="sheet"):
    """The skip's floor plate, its top at SKIP_FLOOR; edges ("n", "s", "e", "w") the sides with the blue edging."""
    k.block(e0, s0, 0.0, e1, s1, SKIP_FLOOR, "yellow", 0.006, "skip_floor")
    x = 0.012
    lips = {"s": (e0, s1 - 0.02, -0.0, e1, s1 + x, SKIP_FLOOR + 0.01),
            "e": (e1 - 0.02, s0, 0.0, e1 + x, s1, SKIP_FLOOR + 0.012),
            "n": (e0, s0 - x, 0.0, e1, s0 + 0.02, SKIP_FLOOR + 0.008),
            "w": (e0 - x, s0, 0.0, e0 + 0.02, s1, SKIP_FLOOR + 0.014)}
    for c in edges:
        k.block(*lips[c], edge_mat, 0.004, "edging")


def on_plane(x, y, a, b, c):
    """The tile point seen at picture pixel (x, y) (see at()) that lies on the plane through tile points a, b, c."""
    A, B, C = (Vector((p[0] * TX, -p[1] * TX, p[2] * TZ)) for p in (a, b, c))
    n = (B - A).cross(C - A)
    d1 = (x - 16.0) / 16.0

    def pt(u): # the point on the line of sight at height u, in the world
        q = (y - 24.0 + 24.0 * u) / 8.0
        e, s = (d1 + q) / 2.0, (q - d1) / 2.0
        return Vector((e * TX, -s * TX, u * TZ)), (e, s, u)
    p0, t0 = pt(0.0)
    p1, t1 = pt(1.0)
    f0, f1 = n.dot(p0 - A), n.dot(p1 - A)
    t = f0 / (f0 - f1) if abs(f0 - f1) > 1e-9 else 0.0
    return tuple(t0[i] + (t1[i] - t0[i]) * t for i in range(3))


def screen_plate(k, plane, outline, t, mat, bevel=0.006, name="plate", back=True):
    """A plate lying in the plane (three tile points) whose outline is drawn where the game's picture shows it: the
    picture pixels outline [(x, y), ...] carried onto the plane, thickened t tiles behind it (away from the view)."""
    pts = [on_plane(x, y, *plane) for x, y in outline]
    A, B, C = (Vector((p[0] * TX, -p[1] * TX, p[2] * TZ)) for p in plane)
    n = (B - A).cross(C - A).normalized()
    view = Vector((math.cos(math.radians(30.0)) * math.sqrt(0.5), -math.cos(math.radians(30.0)) * math.sqrt(0.5),
                   0.5)) # toward the camera
    if n.dot(view) > 0:
        n = -n # behind: away from the camera
    off = n * (t * TX)
    bm = bmesh.new()
    for p in pts:
        w = k.to3(*p)
        bm.verts.new(w)
        bm.verts.new(w + off)
    bmesh.ops.convex_hull(bm, input=bm.verts)
    for v in [v for v in bm.verts if not v.link_faces]:
        bm.verts.remove(v)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return k._obj(name, bm, mat, bevel >= 0.004, bevel, 2)


def screen_bar(k, plane, a, b, r, mat, name="edge"):
    """A round bar between picture pixels a and b carried onto the plane: a trimmed edge along a plate."""
    return k.bar(on_plane(*a, *plane), on_plane(*b, *plane), r, mat, 8, name)
