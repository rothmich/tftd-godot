"""Shared by the Leviathan's hull pieces: the whole outside of X-COM's big troop transport built once, in the craft's
own map coordinates, and cut into the tile a piece stands on. Not a part itself (no number in its name): each piece
loads it with load(__file__) and calls piece(k, x, y, level, floor).

The craft's coordinates are the map's: X east and Y south in tiles from LEVIATH.MAP's tile (0, 0), U up in levels; so
k.to3(X, Y, U) places a point. As the game has it: the troop bay, an octagon (X 3 to 7, Y 3 to 11, each corner cut
across one tile), its deck a grating and its walls lined with lockers, roofed with pale plates on the level above. Round
the bay the hull, a fat rounded section (a flat inner face, a shoulder rolling over from the roof, bulging out half a
tile at mid height and tucking in under): pale cream on top, going through sea-green to a deep blue along its belly.
Behind the bay the hull's afterbody spreads out in a low sloping deck (Y 1 to 3), to the west a low sloping sponson
(X 1 to 3, Y 3 to 6) and to the east the big wing block (X 7 to 9, Y 1 to 6), sloping down to its blunt end, its
north-east corner cut across. Bays are let into the sponson's and the wing's after faces (with a triangular vane in
the wing's); two intakes in the hull's front, a running light on its front corners; the entry door is in the hull's
east side (X 7, Y 7 to 9). The roof plates are floors on the level above, which the game lifts LIFT onto that
level's floor layer, so the hull rises to the plates' top, R."""
import importlib.util, math, os
import bmesh, bpy
from mathutils import Vector, Matrix


def load(here):
    spec = importlib.util.spec_from_file_location("leviath_hull", os.path.join(os.path.dirname(here), "_hull.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


LIFT = 0.212 # map units: the game lifts a flat part (a floor) by this onto its level's floor layer
PLATE = 0.03 # map units: the roof plates' top above that
R = 1.0 + (LIFT + PLATE) / 2.4 # the roof's top, in levels: the hull rises to it

# The bay's octagon (the hull's inner line), going round clockwise seen from above: the north wall, the north-east
# corner, the east side, the south-east corner, the front, the south-west corner, the west side, the north-west corner.
OCT = [(4.0, 3.0), (6.0, 3.0), (7.0, 4.0), (7.0, 10.0), (6.0, 11.0), (4.0, 11.0), (3.0, 10.0), (3.0, 4.0)]
# The afterbody's, the sponson's and the wing's outline (convex): the north-west corner cut across from (1, 3) to
# (3, 1), the north-east from (7, 1) to (9, 3), the after faces of sponson and wing along Y 6.
OUT = [(1.0, 3.0), (3.0, 1.0), (7.0, 1.0), (9.0, 3.0), (9.0, 6.0), (1.0, 6.0)]
D_IN = 0.045 # the hull's own inner face, out from the bay's line (the lining stands in front of it)
LIN = 0.004 # the lining's face, out from the bay's line
HULL_WALK, HULL_FOOT = 11.0, 1.0 # how far the hull's skin (and the decks, rounded as it is) walks down its ramp


def materials(k):
    """The craft's paint, as the game's own pictures have it: each skin painted once from the battlescape palette's
    "sub" ramp (cream, sage, teal, deep blue) at the step it shows on a flat top lit from above; the game walks it down
    that ramp as a face turns from the light (shaders/terrain_model.gdshader), so the rounded hull bands from cream over
    the shoulder through sage and teal to the deep blue of its belly by itself, with the art's checks between steps."""
    # the hull's skin: the roof's cream on top, walked far (11 steps from a top to an upright face away from the
    # light), so its shoulder bands down through sage to teal; the scene's light darkens an upright face further, so
    # its mid side stays a dark teal-navy as the game's does, and only its belly, turned down, reaches the deep blue
    k.paint("hull", "sub", 0, walk=HULL_WALK, foot=HULL_FOOT, dither=0.5)
    k.paint("hull_line", "sub", 3, walk=HULL_WALK, foot=HULL_FOOT, dither=0.5) # a line in the hull, 3 steps darker
    k.paint("hull_hi", "sub", 0, walk=8, foot=0.5, dither=0.5) # a rim, a hinge, a frame: catches more light
    k.paint("rib", "sub", 0, walk=8, foot=0.5, dither=0.5) # the frames round the hull at the tile lines, pale
    k.paint("roof", "sub", 0, walk=3, foot=1.5) # the roof plates: the palest cream, plain as the game's
    k.paint("lip", "sub", 0, walk=2, foot=1) # the hull's inner edge over the lockers, up to the roof
    k.paint("rim_dot", "sub", 2, walk=2, foot=0) # the dotted line along the roof's rim
    k.paint("bay", "night", 12, flat=True) # inside a bay or an intake
    k.paint("bay_frame", "sub", 6, walk=4, foot=1) # a bay's lighter rim
    k.paint("bay_rib", "sub", 10, walk=2, foot=0.5)
    k.paint("vane", "sub", 6, walk=4, foot=1)
    k.paint("louvre", "sub", 10, walk=2, foot=0.5)
    k.paint("rivet", "ice", 3, walk=2, foot=1)
    # the running light: a soft pale streak, a little glow at its core and a pale halo round it
    k.material("lamp", (195, 239, 247), 0.0, 0.5, 0.35)
    k.paint("lamp_halo", "ice", 6, walk=2, foot=0, dither=0.5)
    # the bay's lining (the game's lockers: sub 5 with sub 6 and 7 lines, sub 2 rails, sub 8 and 9 shade): walked
    # little, as the inside of the bay is
    k.paint("lin", "sub", 4, walk=2, foot=1)
    k.paint("lin_dark", "sub", 7.5, walk=2, foot=1)
    k.paint("lin_mid", "sub", 5.5, walk=2, foot=1)
    k.paint("lin_light", "sub", 2, walk=2, foot=1)
    k.material("lin_lamp", (239, 239, 187), 0.0, 0.35, 0.5)
    k.paint("lin_deep", "sub", 9, walk=2, foot=1)


# the low decks round the hull: painted by height, paler the higher (as the game's are, cream by the hull's shoulder
# to sea-green at their low outer edges), in whole-step bands running along the slope, each band's lower third a check
# of it and the next (the art's dithered step between two bands); walked as the hull is, so their rounded edges and
# after faces go down the ramp with it
DECK_TOP = 1.0 # the height (levels) where the decks are palest: they meet the hull a little under it
DECK_RATE = 8.0 # steps a level down
DECK_MAX = 8.0
DECK_CHECK = 1.0 / 3 # the part of a band that is checked with the next


def deck_step(u, plus=0.0):
    c = max(0.0, (DECK_TOP - u) * DECK_RATE)
    s = math.floor(c)
    if c - s >= 1.0 - DECK_CHECK - 1e-6:
        s += 0.5
    return max(0.0, min(15.0, min(DECK_MAX, s) + plus))


def deck_mat(k, step, walk=HULL_WALK):
    name = "deck_%g" % step if walk == HULL_WALK else "deck_%g_w%g" % (step, walk)
    if name not in k._mats:
        k.paint(name, "sub", step, walk=walk, foot=HULL_FOOT if walk == HULL_WALK else 0.5, dither=0.5)
    return name


def paint_heights(k, obj, plus=0.0, walk=HULL_WALK):
    """Paints obj (its mesh in craft space, no modifiers left) by height as the decks are, plus steps darker (a
    line) or lighter (negative). A detail laid on the deck walks as the deck does, so it never shows lighter than the
    deck round it where the deck slopes from the light. Its faces split where the paint changes so each band has a
    clean edge."""
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    inv = obj.matrix_world.inverted()
    cuts = []
    for j in range(int(DECK_MAX)):
        cuts += [j + 1.0 - DECK_CHECK, j + 1.0]
    for c in cuts:
        u = DECK_TOP - c / DECK_RATE
        bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], dist=1e-6,
                               plane_co=inv @ Vector((0.0, 0.0, u * 2.4)), plane_no=(0.0, 0.0, 1.0))
    bm.to_mesh(obj.data)
    bm.free()
    mw = obj.matrix_world
    per_face = [deck_mat(k, deck_step((mw @ p.center).z / 2.4, plus), walk) for p in obj.data.polygons]
    # the hull's own skin first: a face a later cut makes takes the first material (so it shades as the hull does)
    names = list(dict.fromkeys(["hull"] + per_face))
    obj.data.materials.clear() # (this resets the faces' indices: set them after)
    for n in names:
        obj.data.materials.append(k.mat(n))
    for p, n in zip(obj.data.polygons, per_face):
        p.material_index = names.index(n)
    return obj


# --- shapes in craft coordinates -----------------------------------------------------------------------------------

def mesh_obj(k, name, bm, mat, smooth=True):
    return k._obj(name, bm, mat, smooth, 0.0, 2)


def loft(k, rings, mat, name="loft", caps=True, closed=False):
    """A solid through rings of craft points (each a closed outline, all the same count); closed: the last ring
    joins the first (a loop, no caps)."""
    bm = bmesh.new()
    vs = [[bm.verts.new(k.to3(*p)) for p in ring] for ring in rings]
    if caps and not closed:
        bm.faces.new(vs[0])
        bm.faces.new(list(reversed(vs[-1])))
    pairs = list(zip(vs, vs[1:])) + ([(vs[-1], vs[0])] if closed else [])
    for a, b in pairs:
        n = len(a)
        for j in range(n):
            jj = (j + 1) % n
            bm.faces.new((a[j], a[jj], b[jj], b[j]))
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return mesh_obj(k, name, bm, mat)


def hexa(k, c, mat, name="part", smooth=False):
    """A six-faced solid from its 8 corners (craft points): c[i] for i = a + 2 d + 4 u, each 0 or 1."""
    bm = bmesh.new()
    v = [bm.verts.new(k.to3(*p)) for p in c]
    for f in ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)):
        bm.faces.new([v[i] for i in f])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return mesh_obj(k, name, bm, mat, smooth)


def prism(k, pts, u0, u1, mat, name="prism"):
    """An outline in plan (X, Y) standing from u0 to u1."""
    bm = bmesh.new()
    lo = [bm.verts.new(k.to3(x, y, u0)) for x, y in pts]
    hi = [bm.verts.new(k.to3(x, y, u1)) for x, y in pts]
    bm.faces.new(lo)
    bm.faces.new(hi)
    for i in range(len(pts)):
        j = (i + 1) % len(pts)
        bm.faces.new((lo[i], lo[j], hi[j], hi[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return mesh_obj(k, name, bm, mat, False)


def box(k, X0, Y0, U0, X1, Y1, U1, mat, bevel=0.0, name="box"):
    return k.block(min(X0, X1), min(Y0, Y1), min(U0, U1), max(X0, X1), max(Y0, Y1), max(U0, U1), mat, bevel, name)


def bake(obj):
    """Applies obj's modifiers into its mesh."""
    dg = bpy.context.evaluated_depsgraph_get()
    mesh = bpy.data.meshes.new_from_object(obj.evaluated_get(dg))
    old = obj.data
    obj.modifiers.clear()
    obj.data = mesh
    bpy.data.meshes.remove(old)
    return obj


def boolean(obj, other, op, tolerant=False):
    mod = obj.modifiers.new("b", "BOOLEAN")
    mod.operation = op
    mod.solver = "EXACT"
    mod.object = other
    mod.use_hole_tolerant = tolerant
    return mod


def offset_poly(pts, d):
    """A convex outline (clockwise seen from above, X east Y south) moved out by d, its corners mitred."""
    n = len(pts)
    out = []
    for i in range(n):
        p0, p1, p2 = pts[i - 1], pts[i], pts[(i + 1) % n]
        n1 = _normal(p0, p1)
        n2 = _normal(p1, p2)
        m = (n1[0] + n2[0], n1[1] + n2[1])
        ml = math.hypot(*m)
        m = (m[0] / ml, m[1] / ml)
        sc = 1.0 / (m[0] * n1[0] + m[1] * n1[1])
        out.append((p1[0] + m[0] * d * sc, p1[1] + m[1] * d * sc))
    return out


def _normal(p, q):
    """The outward normal of the side p->q of a clockwise outline (seen from above, Y south)."""
    t = (q[0] - p[0], q[1] - p[1])
    l = math.hypot(*t)
    return (t[1] / l, -t[0] / l)


def clip_poly(poly, clip):
    """Sutherland-Hodgman: poly (any outline) cut to the convex clockwise outline clip."""
    out = list(poly)
    n = len(clip)
    for i in range(n):
        a, b = clip[i], clip[(i + 1) % n]
        nx, ny = _normal(a, b)
        inside = lambda p: (p[0] - a[0]) * nx + (p[1] - a[1]) * ny <= 1e-9
        src, out = out, []
        for j in range(len(src)):
            p, q = src[j - 1], src[j]
            if inside(q):
                if not inside(p):
                    out.append(_cross(p, q, a, nx, ny))
                out.append(q)
            elif inside(p):
                out.append(_cross(p, q, a, nx, ny))
        if not out:
            break
    clean = []
    for p in out: # drop repeated points
        if not clean or math.dist(p, clean[-1]) > 1e-7:
            clean.append(p)
    while len(clean) > 1 and math.dist(clean[0], clean[-1]) <= 1e-7:
        clean.pop()
    return clean


def _cross(p, q, a, nx, ny):
    dp = (p[0] - a[0]) * nx + (p[1] - a[1]) * ny
    dq = (q[0] - a[0]) * nx + (q[1] - a[1]) * ny
    t = dp / (dp - dq)
    return (p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t)


def dist_out(p, poly):
    """How far p lies outside the convex outline poly (0 inside)."""
    inside = all((p[0] - a[0]) * n[0] + (p[1] - a[1]) * n[1] <= 0
                 for a, n in ((poly[i], _normal(poly[i], poly[(i + 1) % len(poly)])) for i in range(len(poly))))
    if inside:
        return 0.0
    best = 1e9
    for i in range(len(poly)):
        a, b = poly[i], poly[(i + 1) % len(poly)]
        t = ((p[0] - a[0]) * (b[0] - a[0]) + (p[1] - a[1]) * (b[1] - a[1])) / ((b[0] - a[0]) ** 2 + (b[1] - a[1]) ** 2)
        t = max(0.0, min(1.0, t))
        best = min(best, math.hypot(p[0] - a[0] - (b[0] - a[0]) * t, p[1] - a[1] - (b[1] - a[1]) * t))
    return best


def dist_in(p, poly):
    """How far p lies inside the convex outline poly, from its nearest side (negative outside)."""
    return min(-((p[0] - poly[i][0]) * n[0] + (p[1] - poly[i][1]) * n[1])
               for i, n in ((i, _normal(poly[i], poly[(i + 1) % len(poly)])) for i in range(len(poly))))


# --- the hull's section ------------------------------------------------------------------------------------------
# (d out from the bay's line, u up). Its outer curve from the top (where the roof's edge meets it) over the shoulder,
# out to the bulge at mid height and in under the belly to the seabed.
UC = 0.56 # the bulge's height
BULGE = 0.45 # how far out it bulges


def _outer_curve(n=14):
    pts = [(D_IN, R), (0.1, R)]
    for i in range(1, n + 1): # the shoulder, a quarter of an ellipse
        a = math.pi / 2 * (1 - i / n)
        pts.append((0.1 + (BULGE - 0.1) * math.cos(a), UC + (R - UC) * math.sin(a) ** 0.85))
    for i in range(1, n + 1): # the belly, tucking in under
        a = -math.pi / 2 * i / n
        pts.append((0.1 + (BULGE - 0.1) * math.cos(a) ** 0.8, UC + UC * math.sin(a)))
    pts.append((D_IN, 0.0))
    return pts


CURVE = _outer_curve()
SECTION = CURVE # a closed loop: the inner face runs from (D_IN, 0) back up to (D_IN, R)
_LEN = [0.0]
for _a, _b in zip(CURVE, CURVE[1:]):
    _LEN.append(_LEN[-1] + math.hypot(_b[0] - _a[0], (_b[1] - _a[1]) * 1.2))


def curve_at(t):
    """The outer curve's point t of the way along it (0 the roof's edge, 1 the seabed) and its outward normal."""
    s = max(0.0, min(1.0, t)) * _LEN[-1]
    for i in range(len(CURVE) - 1):
        if _LEN[i + 1] >= s - 1e-9:
            f = (s - _LEN[i]) / max(1e-9, _LEN[i + 1] - _LEN[i])
            a, b = CURVE[i], CURVE[i + 1]
            d, u = a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f
            td, tu = b[0] - a[0], (b[1] - a[1]) * 1.2 # (u scaled to tiles: a level is 1.2 tiles)
            m = math.hypot(td, tu) or 1.0
            return d, u, -tu / m, td / m
    return CURVE[-1][0], CURVE[-1][1], 0.0, -1.0


T_BULGE = _LEN[max(range(len(CURVE)), key=lambda i: CURVE[i][0])] / _LEN[-1] # the bulge's t


def t_at(u, lower=False):
    """The t of the outer curve's point at height u: on the shoulder (above the bulge) or, lower, under it."""
    lo, hi = (T_BULGE, 1.0) if lower else (0.0, T_BULGE)
    best, bt = 9.0, lo
    for i in range(201):
        t = lo + (hi - lo) * i / 200
        e = abs(curve_at(t)[1] - u)
        if e < best:
            best, bt = e, t
    return bt


class Side:
    """One side of the octagon from OCT[i] to the next: at(a, d, u) the craft point a along it, d out, u up."""

    def __init__(self, i):
        self.p = OCT[i]
        q = OCT[(i + 1) % len(OCT)]
        self.L = math.dist(self.p, q)
        self.t = ((q[0] - self.p[0]) / self.L, (q[1] - self.p[1]) / self.L)
        self.n = _normal(self.p, q)

    def at(self, a, d, u):
        return (self.p[0] + self.t[0] * a + self.n[0] * d, self.p[1] + self.t[1] * a + self.n[1] * d, u)

    def on(self, a, t, h=0.0):
        """The craft point on the hull's outer curve a along, t round (see curve_at), h out from it (tiles)."""
        d, u, nd, nu = curve_at(t)
        return self.at(a, d + nd * h, u + nu * h / 1.2)

    def box(self, k, a0, a1, d0, d1, u0, u1, mat, name="part"):
        c = [self.at(a, d, u) for u in (u0, u1) for d in (d0, d1) for a in (a0, a1)]
        return hexa(k, c, mat, name)

    def patch(self, k, a0, a1, t0, t1, h0, h1, mat, name="patch", n=8):
        """A plate on the hull's curve from a0 to a1, t0 to t1 round it, standing h0 to h1 off it."""
        ts = [t0 + (t1 - t0) * i / n for i in range(n + 1)]
        rings = []
        for a in (a0, a1):
            rings.append([self.on(a, t, h1) for t in ts] + [self.on(a, t, h0) for t in reversed(ts)])
        return loft(k, rings, mat, name)

    def strip(self, k, a, t0, t1, w, h, mat, name="seam"):
        """A thin rib round the curve at a, w wide."""
        return self.patch(k, a - w / 2, a + w / 2, t0, t1, -0.004, h, mat, name)


SIDES = [Side(i) for i in range(len(OCT))]
NORTH, NE, EAST, SE, FRONT, SW, WEST, NW = SIDES


def tube(k, name="cabin", sink=0.0):
    """The hull's solid: the section swept round the octagon, mitred at its corners; sink: its foot let down below
    the seabed by that (levels), for a tool to cut with that has no face where the decks have theirs."""
    rings = []
    n = len(OCT)
    for i in range(n):
        n1 = _normal(OCT[i - 1], OCT[i])
        n2 = _normal(OCT[i], OCT[(i + 1) % n])
        m = (n1[0] + n2[0], n1[1] + n2[1])
        ml = math.hypot(*m)
        m = (m[0] / ml, m[1] / ml)
        sc = 1.0 / (m[0] * n1[0] + m[1] * n1[1])
        p = OCT[i]
        rings.append([(p[0] + m[0] * d * sc, p[1] + m[1] * d * sc, u if u > 1e-6 else -sink) for d, u in SECTION])
    return loft(k, rings, "hull", name, caps=False, closed=True)


def cabin(k):
    """The hull round the bay, one skin (the game bands it by the light): a pale frame round it at each tile line and
    a rounded pillar at each front corner, as the game's tiles meet; a dotted line along the roof's rim; its intakes
    and running lights."""
    tube(k)
    frames(k)
    rim(k)
    intakes(k)
    for s in (SE, SW):
        lamp(k, s)


# the hull's frames: on the sides clear of the decks, at the tile lines (as, a along the side), and the corners
# that stand clear (OCT's index): the front's two and the corners either side of the front corners
FRAMES = ((EAST, (3.0, 4.0, 5.0)), (WEST, (1.0, 2.0, 3.0)), (FRONT, (1.0,)))
PILLARS = (3, 4, 5, 6)
RIB_R, PILLAR_R = 0.028, 0.06 # their thickness (tiles)


def rib(k, s, a, r=RIB_R, mat="rib"):
    """A frame round the hull's curve at a along side s: a round rod half sunk into the skin, from the shoulder's
    top down under the belly."""
    t0, t1 = t_at(R - 0.05), 0.97
    pts = [s.on(a, t0 + (t1 - t0) * i / 16, 0.0) for i in range(17)]
    return k.pipe(pts, r, mat, "rib")


def pillar(k, i, mat="hull_hi"):
    """A rounded pillar down the hull's corner at OCT[i] (on the mitre between the two sides), from the shoulder's top
    down under the belly."""
    n = len(OCT)
    n1, n2 = _normal(OCT[i - 1], OCT[i]), _normal(OCT[i], OCT[(i + 1) % n])
    m = (n1[0] + n2[0], n1[1] + n2[1])
    ml = math.hypot(*m)
    m = (m[0] / ml, m[1] / ml)
    sc = 1.0 / (m[0] * n1[0] + m[1] * n1[1])
    p = OCT[i]
    t0, t1 = t_at(R - 0.05), 0.97
    pts = []
    for j in range(17):
        d, u, nd, nu = curve_at(t0 + (t1 - t0) * j / 16)
        d -= PILLAR_R * 0.35 # a little sunk, so it stands proud by about two thirds of itself
        pts.append((p[0] + m[0] * d * sc, p[1] + m[1] * d * sc, u))
    return k.pipe(pts, PILLAR_R, mat, "pillar")


def frames(k):
    for s, at in FRAMES:
        for a in at:
            rib(k, s, a)
    for i in PILLARS:
        pillar(k, i)


def rim(k, sides=None):
    """The dotted line along the roof's rim: small dots a little darker than the cream, an eighth of a tile apart,
    on the hull's flat top just out from the roof plates."""
    for s in sides or SIDES:
        n = int(round(s.L * 8))
        for j in range(n):
            a = (j + 0.5) * s.L / n
            s.box(k, a - 0.016, a + 0.016, 0.075 - 0.016, 0.075 + 0.016, R - 0.004, R + 0.0025, "rim_dot", "rim_dot")


def intakes(k):
    """The two intakes in the hull's front (one to a tile, X 4 to 6): a plain dark slot sunk into the bulge, its rim
    lighter than the skin."""
    s = FRONT # runs west, from (6, 11) to (4, 11)
    for c in (0.5, 1.5):
        a0, a1 = c - 0.34, c + 0.34
        t0, t1 = t_at(0.64), t_at(0.32, True)
        s.patch(k, a0, a1, t0, t1, -0.004, 0.016, "hull_hi", "intake_frame") # a rim lighter than the skin
        s.patch(k, a0 + 0.045, a1 - 0.045, t0 + 0.022, t1 - 0.022, 0.0, 0.02, "bay", "intake")


def lamp(k, s):
    """A running light on a front corner's face, low on the bulge: a soft pale streak, a lens wide along the hull and
    thin across it, its glowing core in a paler halo."""
    m = s.L / 2
    tc = t_at(0.4, True)
    for half, dt, h, mat in ((0.26, 0.016, 0.006, "lamp_halo"), (0.15, 0.006, 0.01, "lamp")):
        rings = []
        for j in range(9):
            f = -1.0 + 2.0 * j / 8
            w = dt * math.sqrt(max(0.0, 1.0 - f * f)) + 0.0015
            a = m + half * f
            rings.append([s.on(a, tc - w, h), s.on(a, tc + w, h), s.on(a, tc + w, -0.004), s.on(a, tc - w, -0.004)])
        loft(k, rings, mat, "lamp")


def door(k, ty):
    """The entry door in the east side on tile (7, ty): an outline round a leaf over the shoulder and down the side,
    a hinge housing along its top, a handle; inside, a framed leaf in place of the lockers."""
    s = EAST
    a0, a1 = ty - 4 + 0.08, ty - 4 + 0.92
    t0, t1 = t_at(R - 0.02) + 0.01, t_at(0.1, True)
    for aa in (a0, a1): # the outline's sides
        s.patch(k, aa - 0.008, aa + 0.008, t0, t1, -0.004, 0.003, "hull_line", "door_seam", 10)
    for t in (t0, t1):
        s.patch(k, a0, a1, t - 0.004, t + 0.004, -0.004, 0.003, "hull_line", "door_seam", 1)
    # the hinge housing on the shoulder, a pale rounded lip
    th = t_at(0.97)
    s.patch(k, a0 + 0.05, a1 - 0.05, th - 0.02, th + 0.02, -0.004, 0.025, "hull_hi", "hinge", 4)
    # the leaf's ribs and its handle
    for t in (t_at(0.72), t_at(0.4, True)):
        s.patch(k, a0 + 0.05, a1 - 0.05, t - 0.006, t + 0.006, -0.004, 0.006, "hull_line", "rib", 1)
    tg = t_at(0.56) + 0.01
    s.patch(k, a0 + 0.36, a0 + 0.48, tg - 0.012, tg + 0.012, -0.004, 0.006, "bay", "grip", 1)
    s.patch(k, a0 + 0.37, a0 + 0.47, tg - 0.004, tg + 0.004, 0.0, 0.016, "rivet", "grip_bar", 1)


def lining(k, s, a0, a1, door_at=()):
    """The bay's lining on a side from a0 to a1: lockers two to a tile between pale dividers, each with a slot light,
    a pale rail under them over a riveted kick panel, a dark band and a coping over them. Where the door is (a tile's
    start in door_at), a framed leaf instead."""
    s.box(k, a0, a1, LIN + 0.01, D_IN + 0.004, 0.0, 1.0, "lin_dark", "lining")
    s.box(k, a0, a1, LIN + 0.003, LIN + 0.016, 0.0, 0.17, "lin_mid", "kick")
    s.box(k, a0, a1, LIN, LIN + 0.014, 0.17, 0.205, "lin_light", "rail")
    s.box(k, a0, a1, LIN + 0.002, LIN + 0.014, 0.87, 0.93, "lin_mid", "band")
    s.box(k, a0, a1, LIN, LIN + 0.014, 0.93, 1.0, "lin", "coping")
    s.box(k, a0, a1, 0.0, D_IN + 0.01, 1.0, R, "lip", "lip") # the hull's edge over it, up to the roof plates' edge
    tiles = max(1, int(round(a1 - a0)))
    n = 2 * tiles
    w = (a1 - a0) / n
    for i in range(n):
        b0 = a0 + i * w
        on_door = any(d - 1e-6 <= b0 < d + 1.0 - 1e-6 for d in door_at)
        if on_door:
            continue
        s.box(k, b0 + 0.012, b0 + w - 0.012, LIN + 0.004, LIN + 0.01, 0.215, 0.86, "lin", "locker")
        c = b0 + w / 2
        s.box(k, c - 0.014, c + 0.014, LIN + 0.002, LIN + 0.006, 0.4, 0.62, "lin_dark", "slot")
        s.box(k, c - 0.007, c + 0.007, LIN, LIN + 0.004, 0.42, 0.6, "lin_lamp", "slot_light")
        s.box(k, c - 0.012, c + 0.012, LIN + 0.001, LIN + 0.006, 0.66, 0.69, "lin_light", "dot")
        for b in (b0 + 0.05, b0 + w - 0.05):
            for u in (0.06, 0.12):
                s.box(k, b - 0.01, b + 0.01, LIN + 0.0, LIN + 0.004, u - 0.01, u + 0.01, "lin_deep", "bolt")
    for i in range(n + 1):
        b = a0 + i * w
        if any(d + 1e-6 < b < d + 1.0 - 1e-6 for d in door_at):
            continue
        s.box(k, max(a0, b - 0.008), min(a1, b + 0.008), LIN, LIN + 0.012, 0.205, 0.87, "lin_light", "divider")
    for d in door_at: # the door's inner face
        s.box(k, d + 0.06, d + 0.94, LIN + 0.002, LIN + 0.012, 0.205, 0.87, "lin_mid", "door_frame")
        s.box(k, d + 0.1, d + 0.9, LIN, LIN + 0.009, 0.23, 0.84, "lin", "door_leaf")
        s.box(k, d + 0.47, d + 0.53, LIN - 0.002, LIN + 0.006, 0.25, 0.82, "lin_dark", "door_split")
        s.box(k, d + 0.38, d + 0.45, LIN - 0.003, LIN + 0.004, 0.5, 0.56, "lin_lamp", "door_lamp")


def linings(k, doors=()):
    for s in SIDES:
        if s is EAST:
            lining(k, s, 0.0, s.L, [d - 4 for d in doors])
        else:
            lining(k, s, 0.0, s.L)


# --- the afterbody, the sponson and the wing ---------------------------------------------------------------------

# how fast the decks round the hull fall away (levels a tile) from each side of the bay's octagon (as OCT): the
# afterbody's from the north wall, steeper off the cut-off corners, the wing's from the east side, the sponson's from
# the west, the steepest; between them, round a corner of the octagon, the one turns into the next.
SLOPES = (0.36, 0.42, 0.34, 0.4, 0.4, 0.4, 0.45, 0.42)


def slope_at(X, Y):
    best, k = 1e9, SLOPES[0]
    n = len(OCT)
    for i in range(n):
        a, b = OCT[i], OCT[(i + 1) % n]
        tx, ty = b[0] - a[0], b[1] - a[1]
        l2 = tx * tx + ty * ty
        t = ((X - a[0]) * tx + (Y - a[1]) * ty) / l2
        if 0.0 <= t <= 1.0:
            d = math.hypot(X - a[0] - tx * t, Y - a[1] - ty * t)
            if d < best:
                best, k = d, SLOPES[i]
    for i in range(n): # round a corner: turn from the one side's slope to the next's by the angle
        p = OCT[i]
        d = math.hypot(X - p[0], Y - p[1])
        if d < best - 1e-9:
            n1, n2 = _normal(OCT[i - 1], p), _normal(p, OCT[(i + 1) % n])
            ang = math.atan2(Y - p[1], X - p[0])
            a1, a2 = math.atan2(n1[1], n1[0]), math.atan2(n2[1], n2[0])
            span = (a2 - a1 + math.pi) % (2 * math.pi) - math.pi
            f = ((ang - a1 + math.pi) % (2 * math.pi) - math.pi) / span if abs(span) > 1e-9 else 0.0
            f = max(0.0, min(1.0, f))
            best, k = d, SLOPES[i - 1] + (SLOPES[i] - SLOPES[i - 1]) * f
    return k


EDGE_W, EDGE_DROP = 0.16, 0.07 # the outer edges rounded over
# the bays in the after faces (Y 6): X from, to, and the height of their tops there (following the deck down)
BAYS = ((1.12, 2.4, 0.09, 0.5), (7.62, 8.84, 0.66, 0.27))


def skirt_h(X, Y):
    d = dist_out((X, Y), OCT)
    h = R - 0.02 - slope_at(X, Y) * d
    e = max(0.0, dist_in((X, Y), OUT))
    if e < EDGE_W:
        f = 1.0 - e / EDGE_W
        h -= EDGE_DROP * (1.0 - math.sqrt(max(0.0, 1.0 - f * f)))
    return h


def skirt(k):
    """The low decks round the hull: a height field over the outline OUT, the bay's octagon taken out, bays sunk into
    the after faces; painted by slope, with seams and a vent."""
    step = 1.0 / 16
    x0, y0 = 1.0 - step * 1.5, 1.0 - step * 1.5 # a little over the outline all round, so no face of it meets the cut
    nx, ny = 8 * 16 + 3, 5 * 16 + 3
    bm = bmesh.new()
    top = [[bm.verts.new(k.to3(x0 + i * step, y0 + j * step, max(0.03, skirt_h(x0 + i * step, y0 + j * step))))
            for i in range(nx + 1)] for j in range(ny + 1)]
    for j in range(ny):
        for i in range(nx):
            bm.faces.new((top[j][i], top[j + 1][i], top[j + 1][i + 1], top[j][i + 1])) # (facing up)
    ring = [top[0][i] for i in range(nx + 1)] + [top[j][nx] for j in range(1, ny + 1)] + \
        [top[ny][i] for i in range(nx - 1, -1, -1)] + [top[j][0] for j in range(ny - 1, 0, -1)]
    low = [bm.verts.new(Vector((v.co.x, v.co.y, -0.24))) for v in ring] # (cut off at the seabed by the outline)
    for i in range(len(ring)):
        j = (i + 1) % len(ring)
        bm.faces.new((ring[i], ring[j], low[j], low[i])) # (facing out: the ring runs clockwise seen from above)
    bm.faces.new(low) # (facing down)
    obj = mesh_obj(k, "skirt", bm, "hull")
    k.parts.remove(obj)
    tools = [prism(k, OUT, 0.0, 2.0, "hull", "out")]
    hole = prism(k, offset_poly(OCT, D_IN + 0.006), -0.2, 2.0, "hull", "hole")
    body = tube(k, "body", 0.05) # the hull itself, so the decks meet its face and do not lie inside it
    # the bays in the after faces (Y 6): the sponson's (X 1.1 to 2.45) and the wing's (X 7.6 to 8.85), each a slot
    # sunk 0.3 deep, its top following the deck's slope down
    bays = []
    for (xa, xb, ua, ub) in BAYS:
        bm = bmesh.new()
        pts = [(xa, 0.05), (xb, 0.05), (xb, ub), (xa, ua)]
        lo = [bm.verts.new(k.to3(x, 5.7, u)) for x, u in pts]
        hi = [bm.verts.new(k.to3(x, 6.2, u)) for x, u in pts]
        bm.faces.new(lo)
        bm.faces.new(hi)
        for i in range(4):
            j = (i + 1) % 4
            bm.faces.new((lo[i], lo[j], hi[j], hi[i]))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bays.append(mesh_obj(k, "bay", bm, "bay", False))
    for t in [tools[0], hole, body] + bays:
        k.parts.remove(t)
    boolean(obj, tools[0], "INTERSECT", True)
    boolean(obj, hole, "DIFFERENCE", True)
    boolean(obj, body, "DIFFERENCE", True)
    for b in bays:
        boolean(obj, b, "DIFFERENCE", True)
    bake(obj)
    for t in [tools[0], hole, body] + bays:
        bpy.data.objects.remove(t)
    k.parts.append(obj)
    paint_heights(k, obj)
    # inside the bays: a dark back, a frame round the mouth, and in the wing's two triangular vanes
    for (xa, xb, ua, ub) in BAYS:
        xu_prism(k, [(xa, 0.05), (xb, 0.05), (xb, ub), (xa, ua)], 5.7, 5.72, "bay", "bay_back")
        for x in (xa, xb):
            box(k, x - 0.025, 5.99, 0.03, x + 0.025, 6.012, (ua if x == xa else ub) + 0.02, "bay_frame", 0.0, "frame")
        box(k, xa - 0.025, 5.99, 0.03, xb + 0.025, 6.012, 0.06, "bay_frame", 0.0, "sill")
        # the lintel along the sloping top
        bm = bmesh.new()
        pts = [(xa - 0.025, ua - 0.005), (xb + 0.025, ub - 0.005), (xb + 0.025, ub + 0.035), (xa - 0.025, ua + 0.035)]
        lo = [bm.verts.new(k.to3(x, 5.99, u)) for x, u in pts]
        hi = [bm.verts.new(k.to3(x, 6.012, u)) for x, u in pts]
        bm.faces.new(lo)
        bm.faces.new(hi)
        for i in range(4):
            j = (i + 1) % 4
            bm.faces.new((lo[i], lo[j], hi[j], hi[i]))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        mesh_obj(k, "lintel", bm, "bay_frame", False)
        # ribs inside
        n = int((xb - xa) / 0.3)
        for i in range(1, n):
            x = xa + (xb - xa) * i / n
            box(k, x - 0.012, 5.72, 0.05, x + 0.012, 5.8, ua + (ub - ua) * i / n, "bay_rib", 0.0, "bay_rib")
    for xc in (7.95, 8.5): # the wing's vanes: triangles standing in the bay, pointing aft
        bm = bmesh.new()
        tri = [(xc - 0.17, 0.08), (xc + 0.15, 0.08), (xc - 0.17, 0.3)]
        lo = [bm.verts.new(k.to3(x, 5.93, u)) for x, u in tri]
        hi = [bm.verts.new(k.to3(x, 5.97, u)) for x, u in tri]
        bm.faces.new(lo)
        bm.faces.new(hi)
        for i in range(3):
            j = (i + 1) % 3
            bm.faces.new((lo[i], lo[j], hi[j], hi[i]))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        mesh_obj(k, "vane", bm, "vane", False)
    # a small grille in the sponson's bay
    for i in range(5):
        x = 1.3 + i * 0.2
        box(k, x - 0.05, 5.73, 0.09, x + 0.05, 5.75, 0.16, "louvre", 0.0, "grille")
    # seams over the decks, following them: round the hull a tile out, and across
    for line in (((2.0, 3.6), (2.0, 5.97)), ((8.0, 2.03), (8.0, 3.35)), ((8.0, 4.15), (8.0, 5.97)),
                 ((3.6, 2.0), (6.4, 2.0)),
                 ((1.05, 4.5), (2.62, 4.5)), ((7.4, 3.0), (8.95, 3.0)), ((7.4, 4.5), (8.95, 4.5)),
                 ((5.0, 1.05), (5.0, 2.63)), ((3.0, 1.1), (3.0, 2.0)), ((7.0, 1.1), (7.0, 2.0))):
        paint_heights(k, deck_line(k, line[0], line[1], 1.0 / 24, "hull", 0.002), 2.0) # a panel line
    # the afterbody's vent: a row of slots across it, a little darker than the deck
    for i in range(7):
        x = 4.2 + i * 0.25
        paint_heights(k, deck_patch(k, x - 0.07, 1.5, x + 0.07, 1.58, 0.003, "hull"), 3.0)
    # a hatch on the wing's top: only its outline, a line in the deck, two steps darker (its leaf is the deck itself)
    for line in (((7.65, 3.35), (8.35, 3.35)), ((7.65, 4.15), (8.35, 4.15)), ((7.65, 3.35), (7.65, 4.15)),
                 ((8.35, 3.35), (8.35, 4.15))):
        paint_heights(k, deck_line(k, line[0], line[1], 1.0 / 24, "hull", 0.0025), 2.0)


def xu_prism(k, pts, y0, y1, mat, name="plate"):
    """An outline in the X-U plane (an after face's) standing from Y y0 to y1."""
    bm = bmesh.new()
    lo = [bm.verts.new(k.to3(x, y0, u)) for x, u in pts]
    hi = [bm.verts.new(k.to3(x, y1, u)) for x, u in pts]
    bm.faces.new(lo)
    bm.faces.new(hi)
    for i in range(len(pts)):
        j = (i + 1) % len(pts)
        bm.faces.new((lo[i], lo[j], hi[j], hi[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return mesh_obj(k, name, bm, mat, False)


def deck_line(k, a, b, w, mat, h=0.004):
    """A seam laid on the decks along a to b (X, Y), w wide."""
    n = max(2, int(math.dist(a, b) / 0.0625) + 1)
    tx, ty = b[0] - a[0], b[1] - a[1]
    l = math.hypot(tx, ty)
    nx, ny = -ty / l * w / 2, tx / l * w / 2
    rings = []
    for i in range(n + 1):
        f = i / n
        x, y = a[0] + tx * f, a[1] + ty * f
        hh = skirt_h(x, y)
        rings.append([(x - nx, y - ny, hh - 0.004), (x + nx, y + ny, hh - 0.004), (x + nx, y + ny, hh + h),
                      (x - nx, y - ny, hh + h)])
    return loft(k, rings, mat, "deck_seam")


def deck_patch(k, x0, y0, x1, y1, h, mat, n=4):
    """A thin plate laid on the decks over x0..x1, y0..y1."""
    rings = []
    for i in range(n + 1):
        x = x0 + (x1 - x0) * i / n
        ring = []
        for j in range(n + 1):
            y = y0 + (y1 - y0) * j / n
            ring.append((x, y, skirt_h(x, y) + h))
        for j in range(n, -1, -1):
            y = y0 + (y1 - y0) * j / n
            ring.append((x, y, skirt_h(x, y) - 0.004))
        rings.append(ring)
    return loft(k, rings, mat, "deck_plate")


# --- the roof ----------------------------------------------------------------------------------------------------

def roof_plate(k, x, y):
    """A roof plate on tile (x, y) of the level above, cut to the bay's octagon: the palest cream, plain (the game's
    roof has no seams nor rivets: its plates meet as one)."""
    sq = [(x, y), (x + 1.0, y), (x + 1.0, y + 1.0), (x, y + 1.0)]
    poly = clip_poly(sq, OCT)
    if len(poly) < 3:
        return
    prism(k, poly, 1.0, R, "roof", "roof")


def segment(k, side):
    """Only the hull's stretch along one side, run on past its ends, and its lining: for a piece the game draws on two
    tiles at either end of a cut-off corner, so it is the same in both."""
    materials(k)
    rings = [[side.at(a, d, u) for d, u in SECTION] for a in (-1.5, side.L + 1.5)]
    loft(k, rings, "hull", "cabin")
    lining(k, side, 0.0, side.L)
    i = SIDES.index(side)
    for j in (i, (i + 1) % len(OCT)): # the pillars at its two ends
        if j in PILLARS:
            pillar(k, j)
    rim(k, [side])


def craft(k, doors=()):
    materials(k)
    cabin(k)
    linings(k, doors)
    skirt(k)
    for d in doors:
        door(k, d)


# --- cutting a piece out -----------------------------------------------------------------------------------------

def _bounds(obj):
    dg = bpy.context.evaluated_depsgraph_get()
    ev = obj.evaluated_get(dg)
    pts = [obj.matrix_world @ Vector(c) for c in ev.bound_box]
    return Vector([min(p[i] for p in pts) for i in range(3)]), Vector([max(p[i] for p in pts) for i in range(3)])


def cut(k, lo, hi, offset, clip=None):
    """Keeps what of k.parts lies in the box lo..hi (Blender coordinates), or in the solid clip if given, then moves
    it all by offset."""
    cutter = clip
    keep = []
    eps = 1e-4
    for obj in list(k.parts):
        a, b = _bounds(obj)
        if any(b[i] <= lo[i] + eps or a[i] >= hi[i] - eps for i in range(3)):
            bpy.data.objects.remove(obj)
            continue
        if clip is not None or not all(a[i] >= lo[i] - eps and b[i] <= hi[i] + eps for i in range(3)):
            if cutter is None:
                bm = bmesh.new()
                bmesh.ops.create_cube(bm, size=1.0)
                for v in bm.verts:
                    v.co = Vector([lo[i] + (v.co[i] + 0.5) * (hi[i] - lo[i]) for i in range(3)])
                mesh = bpy.data.meshes.new("cutter")
                bm.to_mesh(mesh)
                bm.free()
                cutter = bpy.data.objects.new("cutter", mesh)
                bpy.context.scene.collection.objects.link(cutter)
            cutter.hide_render = True
            cutter.display_type = "WIRE"
            boolean(obj, cutter, "INTERSECT")
        keep.append(obj)
    k.parts[:] = keep
    move = Matrix.Translation(offset)
    for obj in keep + ([cutter] if cutter else []):
        obj.matrix_world = move @ obj.matrix_world
    dg = bpy.context.evaluated_depsgraph_get()
    for obj in list(k.parts):
        if len(obj.evaluated_get(dg).data.polygons) == 0:
            k.parts.remove(obj)
            bpy.data.objects.remove(obj)
    return keep


def piece(k, x, y, level=0, floor=False, doors=(), side=None):
    """The hull's piece on tile (x, y, level): what of the craft lies in that tile, in the tile's own coordinates. A
    floor (a roof plate) is built a lift low, as the game lifts it. side: only that stretch of the hull (segment)."""
    if side is not None:
        segment(k, side)
        lo, hi = k.to3(x, y, -0.2), k.to3(x + 1, y + 1, 1.6)
    elif floor:
        materials(k)
        roof_plate(k, x, y)
        lo, hi = k.to3(x, y, level), k.to3(x + 1, y + 1, level + 1)
    else:
        craft(k, doors)
        lo, hi = k.to3(x, y, -0.2), k.to3(x + 1, y + 1, 1.6)
    lo, hi = Vector((min(lo.x, hi.x), min(lo.y, hi.y), min(lo.z, hi.z))), Vector((max(lo.x, hi.x), max(lo.y, hi.y),
                                                                                 max(lo.z, hi.z)))
    offset = -k.to3(x, y, level) - Vector((0.0, 0.0, LIFT if floor else 0.0))
    cut(k, lo, hi, offset)
    join(k)
    top = max((_bounds(o)[1].z for o in k.parts), default=0.0)
    print("piece", x, y, level, "parts", len(k.parts), "top %.3f" % top)


def join(k):
    """Joins the piece's parts into one mesh, their modifiers (the cuts) applied, its faces keeping their paints: a
    piece then costs the game one mesh."""
    dg = bpy.context.evaluated_depsgraph_get()
    mats, index = [], {}
    bm = bmesh.new()
    for ob in k.parts:
        mesh = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
        mesh.transform(ob.matrix_world)
        remap = []
        first = next((m for m in mesh.materials if m is not None), None)
        for m in mesh.materials:
            m = m or first
            if m is None:
                remap.append(0)
                continue
            if m.name not in index:
                index[m.name] = len(mats)
                mats.append(m)
            remap.append(index[m.name])
        for p in mesh.polygons:
            p.material_index = remap[p.material_index] if remap else 0
        bm.from_mesh(mesh)
        bpy.data.meshes.remove(mesh)
    for ob in k.parts:
        bpy.data.objects.remove(ob)
    for ob in list(bpy.data.objects):
        if ob.name.startswith("cutter"):
            bpy.data.objects.remove(ob)
    mesh = bpy.data.meshes.new("leviathan")
    bm.to_mesh(mesh)
    bm.free()
    for m in mats:
        mesh.materials.append(m)
    obj = bpy.data.objects.new("leviathan", mesh)
    bpy.context.scene.collection.objects.link(obj)
    k.parts[:] = [obj]
