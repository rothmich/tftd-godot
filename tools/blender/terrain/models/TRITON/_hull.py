"""Shared by the Triton's hull pieces: the whole outside of X-COM's troop sub built once, in the craft's own map
coordinates, and cut into the tile a piece stands on. Not a part itself (no number in its name): each piece loads it
with load(__file__) and calls piece(k, x, y, level).

The craft's coordinates are the map's: X east and Y south in tiles from the craft's north-west corner (TRITON.MAP's
tile (0, 0)), U up in levels; so k.to3(X, Y, U) places a point. As the game has it: a pale grey-blue sub lying on the
seabed, its nose to the south (Y 9 to 12), a long box cabin (X 3 to 6, Y 2 to 9) roofed with plates on the level above,
its sides falling in steep chamfers (X 2 to 3, 6 to 7) to swept wings (out to X 0 and 9, Y 2 to 5) with a yellow stripe
down each, a raised block on the roof (X 4 to 5, Y 2 to 4) with a fan and aerials, fans let into the roof behind it,
the lower edge of everything painted a deep blue. The roof plates are floors on the level above, which the game lifts
LIFT onto that level's floor layer, so the hull rises to the plates' top, R."""
import importlib.util, math, os
import bmesh, bpy
from mathutils import Vector, Matrix


def load(here):
    spec = importlib.util.spec_from_file_location("triton_hull", os.path.join(os.path.dirname(here), "_hull.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


LIFT = 0.212 # map units: the game lifts a flat part (a floor) by this onto its level's floor layer
PLATE = 0.03 # map units: the roof plates' top above that
R = 1.0 + (LIFT + PLATE) / 2.4 # the roof's top, in levels: the hull's sides rise to it
XC = 4.5 # the craft's middle line
SKIN = 0.06 # levels: the grey plating's thickness over the blue underbody, at the edges


def materials(k):
    # Painted as the game paints the Triton: the steel ramp, each colour as a flat top lit from above shows it; the
    # game walks it down the ramp as a face turns from the light (kit.Kit.paint).
    k.paint("hull", "steel", 1)                  # the plating
    k.paint("hull_light", "steel", 0)            # edges that catch the light, rails
    k.paint("roof", "steel", 1)                  # roof plates: the same skin as the hull
    k.paint("hull_mid", "steel", 3)              # inset plates, wells (a whole step: a flat top between two is all checks)
    k.paint("hull_shade", "steel", 4)
    k.paint("seam", "steel", 4)                  # panel lines: 3 steps under the plating
    k.paint("under", "steel", 13, walk=1, foot=0.5) # the deep blue underbody: only its lowest band
    k.paint("flank", "steel", 8, walk=1, foot=1)  # the underbody's upright sides above that band, in shadow
    k.paint("wing", "steel", 1)                  # the wings' tops: the hull's own pale tone, as the game has them
    k.paint("wing_seam", "steel", 3)             # the wings' outline and panel lines, two steps under the skin
    k.paint("stripe", "gold", 3, walk=2)         # the yellow stripe
    k.paint("glass", "night", 11, flat=True)
    k.paint("glass_frame", "steel", 7)
    k.paint("port_rim", "ice", 9)
    k.paint("port_glint", "ice", 3, flat=True)
    k.material("cyan", (70, 205, 240), 0.0, 0.3, 0.9)
    k.paint("rivet", "steel", 0, walk=2)          # rivet heads: the light catches them
    # the cabin's lining: the subs' sage and teal, barely shaded (the game's own lining pictures span sub 2..12)
    # (teal and cyan, sub 6..9 on the panels, between pale ribs at sub 1..3)
    k.paint("inner", "sub", 6, walk=1, foot=0.5)
    k.paint("inner_light", "sub", 1, walk=1, foot=0.5)
    k.paint("inner_rib", "sub", 2, walk=1, foot=0.5)
    k.paint("inner_dark", "sub", 9, walk=1, foot=0.5)
    k.paint("inner_panel", "sub", 7, walk=1, foot=0.5) # the lining's panels: its most vivid teal
    k.paint("vent", "night", 12, walk=1)
    k.paint("fan_panel", "steel", 2)             # the roof fans' shared panel
    k.paint("fan_dark", "steel", 7, walk=1)      # the fans' dark discs


# --- shapes in craft coordinates -----------------------------------------------------------------------------------

def loft(k, rings, mat, bevel=0.0, name="loft", caps=True, banded=False, fold=None):
    """A solid through rings of craft points (each a closed outline, all the same count), capped at both ends.
    banded: each flat facet painted one whole step of its ramp (see banded), not walked by the game.
    fold(r, j): the diagonal to fold the quad between rings r and r + 1 on outline edge j along (0: a[j] to b[j + 1],
    1: a[j + 1] to b[j]; None leaves it to the exporter), so what lies on a twisted quad can follow its two halves
    (see band_plate). The quad keeps its one colour."""
    bm = bmesh.new()
    vs = [[bm.verts.new(k.to3(*p)) for p in ring] for ring in rings]
    if caps:
        bm.faces.new(vs[0])
        bm.faces.new(list(reversed(vs[-1])))
    diags = []
    for r, (a, b) in enumerate(zip(vs, vs[1:])):
        n = len(a)
        for j in range(n):
            jj = (j + 1) % n
            bm.faces.new((a[j], a[jj], b[jj], b[j]))
            d = fold(r, j) if fold else None
            if d is not None:
                diags.append((a[j], b[jj]) if d == 0 else (a[jj], b[j]))
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)

    def split(bm):
        for va, vb in diags:
            if not (va.is_valid and vb.is_valid):
                continue
            faces = [f for f in va.link_faces if vb in f.verts and len(f.verts) == 4]
            if faces:
                bmesh.utils.face_split(faces[0], va, vb)
    if banded:
        return banded_obj(k, bm, mat, name, split)
    split(bm)
    return k._obj(name, bm, mat, True, bevel, 2)


def _smooth(a, b, x):
    t = max(0.0, min(1.0, (x - a) / (b - a)))
    return t * t * (3 - 2 * t)


def banded_obj(k, bm, mat, name, after=None):
    """Splits a faceted solid by the step the game's walk gives each facet (at the facet's middle) and paints each
    part that whole step with no walk of its own: every facet one solid colour, as the game's art has its plates,
    never a facet half checked beside a solid one. Flat shaded, so a facet never shades across into the next."""
    m = k.mat(mat)
    ramp, step, walk, foot = m["paint_ramp"], m["paint_step"], m["paint_walk"], m["paint_foot"]
    L = kit_light(k)
    steps = []
    for f in bm.faces:
        n = f.normal
        c = f.calc_center_median()
        up = c.z / k.to3(0.0, 0.0, 1.0).z # levels
        shift = walk * (L.z - n.dot(L)) / L.z + foot * (1.0 - up) * _smooth(0.7, 0.95, 1.0 - abs(n.z))
        steps.append(int(round(min(15.0, step + max(shift, 0.0)))))
    # one solid with a material slot to each step (it must stay closed: the piece's cut is a boolean)
    order = sorted(set(steps))
    names = []
    for st in order:
        bname = "%s_b%d" % (mat, st)
        if bname not in k._mats:
            k.paint(bname, ramp, st, walk=0.0, foot=0.0, dither=0.0)
        names.append(bname)
    for f, st in zip(bm.faces, steps):
        f.material_index = order.index(st)
    if after: # e.g. folding twisted quads: each half keeps the quad's step
        after(bm)
    obj = k._obj(name, bm, names[0], False, 0.0)
    for bname in names[1:]:
        obj.data.materials.append(k.mat(bname))
    return obj


def kit_light(k):
    return Vector((-0.25, -0.15, 1.0)).normalized() # kit.PAINT_LIGHT: up, a little west, a little south


def box(k, X0, Y0, U0, X1, Y1, U1, mat, bevel=0.01, name="box"):
    return k.block(min(X0, X1), min(Y0, Y1), min(U0, U1), max(X0, X1), max(Y0, Y1), max(U0, U1), mat, bevel, name)


class Plane:
    """A flat face of the hull to lay things on: o its origin (a craft point), a and b two craft points that give its
    axes (o->a and o->b, each 1 long in plane units), lifted along its normal (map units) by up."""

    def __init__(self, k, o, a, b):
        self.k = k
        self.O, self.A, self.B = k.to3(*o), k.to3(*a) - k.to3(*o), k.to3(*b) - k.to3(*o)
        self.N = self.A.cross(self.B).normalized()

    def at(self, a, b, n=0.0):
        return self.O + self.A * a + self.B * b + self.N * n

    def plate(self, pts, n0, n1, mat, bevel=0.0, name="plate"):
        """An outline (a, b points) on the plane standing n0..n1 off it (map units)."""
        bm = bmesh.new()
        lo = [bm.verts.new(self.at(a, b, n0)) for a, b in pts]
        hi = [bm.verts.new(self.at(a, b, n1)) for a, b in pts]
        bm.faces.new(lo)
        bm.faces.new(hi)
        m = len(pts)
        for i in range(m):
            j = (i + 1) % m
            bm.faces.new((lo[i], lo[j], hi[j], hi[i]))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        return self.k._obj(name, bm, mat, bevel > 0, bevel, 2)

    def rect(self, a0, b0, a1, b1, n0, n1, mat, bevel=0.0, name="rect"):
        return self.plate([(a0, b0), (a1, b0), (a1, b1), (a0, b1)], n0, n1, mat, bevel, name)

    def disc(self, a, b, ra, rb, n0, n1, mat, verts=24, name="disc"):
        return self.plate([(a + ra * math.cos(2 * math.pi * i / verts), b + rb * math.sin(2 * math.pi * i / verts))
                           for i in range(verts)], n0, n1, mat, 0.0, name)

    def line(self, a0, b0, a1, b1, w, n0, n1, mat, name="line"):
        """A painted line on the plane from (a0, b0) to (a1, b1), w map units wide (the plane's axes are square)."""
        la, lb = self.A.length, self.B.length
        da, db = (a1 - a0) * la, (b1 - b0) * lb
        m = math.hypot(da, db) or 1.0
        pa, pb = -db / m * w / 2 / la, da / m * w / 2 / lb
        return self.plate([(a0 + pa, b0 + pb), (a1 + pa, b1 + pb), (a1 - pa, b1 - pb), (a0 - pa, b0 - pb)], n0, n1,
                          mat, 0.0, name)

    def rivet(self, a, b, r=0.012, name="rivet"):
        p = self.at(a, b, 0.0)
        bm = bmesh.new()
        bmesh.ops.create_uvsphere(bm, u_segments=8, v_segments=4, radius=r * 2.0)
        rot = self.N.to_track_quat("Z", "Y").to_matrix().to_4x4()
        for v in bm.verts:
            v.co = (rot @ Vector((v.co.x, v.co.y, v.co.z * 0.5)).to_4d()).to_3d() + p
        return self.k._obj(name, bm, "rivet", True, 0.0)


# --- the craft ---------------------------------------------------------------------------------------------------

def wing_top(d):
    """The wing's top (levels) d tiles out from the middle line: from the chamfer's foot (d 2.5) to the tip (d 4.5).
    Where the game has units stand on it: the inner wing tiles (d 3, TRITON 5-7 and 32-34) at T -10, 10 voxels up (0.42
    of a level), the outer ones (d 4, 8-10 and 35-37) at T -6 (0.25): the top passes through both at the tiles' middles."""
    return WING_ROOT - (d - 2.5) / 6.0


WING_ROOT = 0.5 # levels: the wing's top at its root, where the chamfer's foot meets it


def chamfer_top(d):
    """The cabin's chamfered side (levels), from the roof's edge (d 1.5) to the wing's root (d 2.5). At its middle (d 2)
    0.8 of a level: where the game stands units on the east chamfer's rear end (TRITON 31, T -18: 0.75)."""
    return R + (WING_ROOT - R) * (d - 1.5)


# The painted wings are symmetric. Four walkable map positions lie beyond their edges.
# Taper the root fillet before the first seabed walking position.
WING = ((2.5, 2.01, 4.96), (2.82, 2.05, 4.30), (3.5, 2.15, 4.21), (4.5, 2.32, 4.05))
CHAMFER = (2.0, 5.96)
SLAT = 4.0 / 24 # levels: the west wing's leading-edge slat on tile (0, 1) (TRITON 11, T -4)
D_IN = 1.505 # the hull's inner faces, a hair inside the cabin's tile line
D_SLAB = 1.56 # the chamfer's own inner face, behind the cabin's lining


def wing_edges(d):
    for a, b in zip(WING, WING[1:]):
        if a[0] <= d <= b[0] + 1e-9:
            f = (d - a[0]) / (b[0] - a[0])
            return (a[1] + (b[1] - a[1]) * f, a[2] + (b[2] - a[2]) * f)
    return WING[-1][1:]


def slab(k, sgn, stations, name, mat="hull"):
    """A side's plating and blue underbody lofted out across the stations (d, top, y_rear, y_front)."""
    X = lambda d: XC + sgn * d
    skin, base, flank = [], [], []
    for d, top, yr, yf in stations:
        x = X(d)
        g = min(SKIN, top * 0.6)
        h = top - g + 0.005
        skin.append([(x, yr + 0.01, top - g), (x, yr + 0.035, top), (x, yf - 0.035, top), (x, yf - 0.01, top - g)])
        # the deep blue only along the foot (as the game paints it, a thin strip); above it the sides in shadow
        ub = min(0.12, h * 0.6)
        f = ub / h
        r0, f0 = yr + 0.05 - 0.03 * f, yf - 0.06 + 0.04 * f
        base.append([(x, yr + 0.05, 0.0), (x, r0, ub), (x, f0, ub), (x, yf - 0.06, 0.0)])
        flank.append([(x, r0 + 0.002, ub - 0.002), (x, yr + 0.02, h), (x, yf - 0.02, h), (x, f0 - 0.002, ub - 0.002)])
    if sgn > 0:
        skin, base, flank = [[list(reversed(r)) for r in rs] for rs in (skin, base, flank)]
    loft(k, skin, mat, 0.0, name, banded=True)
    loft(k, flank, "flank", 0.0, name + "_flank", banded=True)
    loft(k, base, "under", 0.0, name + "_under")


def side(k, sgn):
    """One side of the cabin: its chamfer down from the roof's edge, the wing out to its tip, and on them the plating's
    seams and rivets, the yellow stripe, the wing's hatch and the cross-bracing."""
    X = lambda d: XC + sgn * d
    CH = CHAMFER
    slab(k, sgn, [(D_SLAB, chamfer_top(D_SLAB), CH[0], CH[1]), (2.5, WING_ROOT, CH[0], CH[1])], "chamfer")
    # the chamfer's top edge, a rail at the roof's height over the cabin's lining
    box(k, X(D_IN), CH[0], chamfer_top(D_SLAB) - 0.03, X(D_SLAB + 0.02), CH[1], R, "hull_light", 0.006,
        "chamfer_rail")
    slab(k, sgn, [(d, wing_top(d), rear, front) for d, rear, front in WING], "wing", "wing")
    wing_footing(k, sgn)
    # the chamfer's face: a along Y (tiles), b from its top edge (0) to its foot (1)
    ch = Plane(k, (X(D_IN), 0.0, R), (X(D_IN), 1.0, R), (X(2.5), 0.0, WING_ROOT))
    if sgn < 0:
        ch = Plane(k, (X(D_IN), 0.0, R), (X(2.5), 0.0, WING_ROOT), (X(D_IN), 1.0, R))
        cha = lambda a, b: (b, a)
    else:
        cha = lambda a, b: (a, b)

    def crect(a0, b0, a1, b1, n0, n1, mat, name):
        p0, p1 = cha(a0, b0), cha(a1, b1)
        return ch.rect(p0[0], p0[1], p1[0], p1[1], n0, n1, mat, 0.0, name)

    y0, y1 = CH[0] + 0.035, CH[1] - 0.035
    # a rail along its top edge and a seam along its foot, where the wing meets it
    crect(y0, 0.0, y1, 0.035, -0.003, 0.006, "hull_light", "edge")
    crect(y0, 0.955, y1, 0.97, -0.003, 0.003, "seam", "seam")
    # seams across it between the plates, riveted
    cuts = (2.015, 3.015, 4.015, 5.015)
    for yc in cuts:
        crect(yc - 0.007, 0.04, yc + 0.007, 0.95, -0.003, 0.003, "seam", "seam")
        for i in range(5):
            p = cha(yc + 0.04, 0.12 + i * 0.18)
            ch.rivet(*p, 0.008)
    # the wing's top: a along Y (tiles), b across the span from the root (0) to the tip (1)
    root, tip = X(2.5), X(4.5)
    wg = Plane(k, (root, 0.0, WING_ROOT), (root, 1.0, WING_ROOT), (tip, 0.0, wing_top(4.5)))
    flip = sgn < 0
    if flip:
        wg = Plane(k, (root, 0.0, WING_ROOT), (tip, 0.0, wing_top(4.5)), (root, 1.0, WING_ROOT))
    sw = lambda a, b: (b, a) if flip else (a, b)

    def wedges(b):
        return wing_edges(2.5 + 2.0 * b)

    def wpoly(pts, n0, n1, mat, name):
        return wg.plate([sw(a, b) for a, b in pts], n0, n1, mat, 0.0, name)

    # the yellow stripe down the wing, a little out from its root
    for b0, b1 in ((0.11, 0.16), (0.16, 0.18)):
        r0, r1 = wedges(b0), wedges(b1)
        wpoly([(r0[0] + 0.04, b0), (r0[1] - 0.04, b0), (r1[1] - 0.04, b1), (r1[0] + 0.04, b1)],
              -0.003, 0.006, "stripe", "stripe")
    # seams: one along the span near each edge, one across near the root and one near the tip
    for b0, b1 in ((0.03, 0.045), (0.93, 0.945)):
        r0, r1 = wedges(b0), wedges(b1)
        wpoly([(r0[0] + 0.06, b0), (r0[1] - 0.06, b0), (r1[1] - 0.06, b1), (r1[0] + 0.06, b1)], -0.003, 0.003,
              "wing_seam", "seam")
    for f in (0.12, 0.88):
        pts = []
        for b in (0.20, 0.92):
            e = wedges(b)
            pts.append((e[0] + (e[1] - e[0]) * f, b))
        a0, a1 = pts[0][0], pts[1][0]
        wpoly([(a0 - 0.007, 0.20), (a0 + 0.007, 0.20), (a1 + 0.007, 0.92), (a1 - 0.007, 0.92)], -0.003, 0.003,
              "wing_seam", "seam")
        for i in range(8):
            b = 0.23 + i * 0.095
            e = wedges(b)
            wg.rivet(*sw(e[0] + (e[1] - e[0]) * f + 0.03, b), 0.008)
    # a long hatch in the outer wing, sunk and dark
    am, bm = 3.20, 0.435
    wpoly([(am - 0.42, bm - 0.045), (am + 0.42, bm - 0.045), (am + 0.42, bm + 0.045), (am - 0.42, bm + 0.045)],
          -0.003, 0.004, "hull_shade", "hatch")
    wpoly([(am - 0.37, bm - 0.025), (am + 0.37, bm - 0.025), (am + 0.37, bm + 0.025), (am - 0.37, bm + 0.025)],
          -0.003, 0.006, "under", "hatch")
    # Narrow raised X on the outer panel, with a shadow line on each brace.
    for a0, a1 in ((2.47, 3.95), (4.06, 2.51)):
        for shift, mat in ((0.024, "wing_seam"), (0, "hull_light")):
            wg.line(*sw(a0 + shift, 0.55), *sw(a1 + shift, 0.90), 0.032, -0.003, 0.008, mat, "brace")


def side_windows(k, sign):
    """One strip per wing root. The west wall repeats one mesh four times,
    so attach the three panes to the unique mid-wing tile on each side."""
    def local(d, y, h):
        return (0.5 + sign * (d - 3), y - 3, h)

    face = Plane(k, local(D_IN, 0, R), local(D_IN, 1, R), local(2.5, 0, WING_ROOT))
    if sign < 0:
        face.N.negate()
    for y in (2.80, 4.0, 5.20):
        for width, height, lift, mat in ((0.30, 0.115, 0.016, "glass_frame"),
                                          (0.266, 0.091, 0.022, "glass"),
                                          (0.235, 0.014, 0.025, "port_rim")):
            mid = 0.235 if mat == "port_rim" else 0.31
            a, b = width - 0.032, height * 0.72
            outline = [(-a, -height), (a, -height), (width, -b), (width, b),
                       (a, height), (-a, height), (-width, b), (-width, -b)]
            face.plate([(y + u, mid + v) for u, v in outline], -0.005, lift, mat, name="side_window")


def wing_footing(k, sgn):
    """Keep the map's walking heights beyond the visible wing edges. The
    transparent surfaces retain tile picking and clearance geometry. @flat
    keeps Godot from replacing their alpha with the opaque paint shader."""
    name = "wing_footing@flat"
    if name not in k._mats:
        mat = k.material(name, (0, 0, 0))
        mat.surface_render_method = "BLENDED"
        mat.node_tree.nodes["Principled BSDF"].inputs["Alpha"].default_value = 0.0
    # The original east roof access (31) extends past the symmetric shell.
    if sgn > 0:
        box(k, 6.29, 1.24, 0.74, 6.71, 1.76, 0.75, name, 0, "roof_footing")
    # TRITON 7 and 11 on the west, 32 and 35 on the east.
    y = 1.5 if sgn < 0 else 4.5
    for d, height in ((3, 10 / 24), (4, SLAT if sgn < 0 else 6 / 24)):
        x = XC + sgn * d
        box(k, x - 0.49, y - 0.49, height - 0.01, x + 0.49, y + 0.49, height, name, 0, "wing_footing")


def inner_wall(k, X0, Y0, X1, Y1, face):
    """The cabin's lining on a hull wall: teal panels between pale ribs, a pale rail at hand height and at the top, dark
    blue recesses. face: the way the lining looks ('e' east, 's' south); the lining stands just inside the tile line."""
    if face == "e": # lining along Y at X1 (a hair inside), looking east
        L = Y1 - Y0
        at = lambda a, d, u: (X1 - d, Y0 + a, u)
    else: # along X at Y1, looking south
        L = X1 - X0
        at = lambda a, d, u: (X0 + a, Y1 - d, u)

    def bx(a0, a1, d0, d1, u0, u1, mat, bevel=0.0, name="lining"):
        p, q = at(a0, d0, u0), at(a1, d1, u1)
        return box(k, p[0], p[1], p[2], q[0], q[1], q[2], mat, bevel, name)

    bx(0.0, L, 0.012, 0.05, 0.0, 1.0, "inner", 0.0, "lining")
    n = int(round(L * 3))
    for i in range(n + 1):
        a = L * i / n
        bx(max(0.0, a - 0.016), min(L, a + 0.016), 0.003, 0.016, 0.0, 1.0, "inner_rib", 0.004, "rib")
    for i in range(n):
        a0, a1 = L * i / n + 0.04, L * (i + 1) / n - 0.04
        bx(a0, a1, 0.009, 0.0125, 0.36, 0.6, "inner_dark", 0.0, "recess")
        bx(a0 + 0.03, a1 - 0.03, 0.006, 0.013, 0.4, 0.42, "inner_rib", 0.0, "bar")
        bx(a0 + 0.03, a1 - 0.03, 0.006, 0.013, 0.54, 0.56, "inner_rib", 0.0, "bar")
        bx(a0 + 0.02, a1 - 0.02, 0.01, 0.0125, 0.08, 0.26, "inner_panel", 0.0, "panel")
        bx(a0 + 0.02, a1 - 0.02, 0.01, 0.0125, 0.7, 0.9, "inner_panel", 0.0, "panel")
    bx(0.0, L, 0.004, 0.016, 0.29, 0.35, "inner_light", 0.004, "rail")
    bx(0.0, L, 0.004, 0.016, 0.61, 0.66, "inner_light", 0.004, "rail")
    bx(0.0, L, 0.004, 0.016, 0.94, 1.0, "inner_light", 0.004, "rail")
    bx(0.0, L, 0.006, 0.016, 0.0, 0.04, "inner_dark", 0.0, "kick")


def cabin(k):
    """The cabin's walls where it has no chamfer: the west wall in front of the wing (Y 6 to 9) and the rear wall
    (Y 1.8 to 2), each up to the roof; the linings inside."""
    # west wall, its outside plated with a blue foot
    box(k, 2.88, 5.9, 0.12, 2.96, 9.0, R, "hull", 0.008, "wall")
    box(k, 2.9, 5.9, 0.0, 2.96, 9.0, 0.125, "under", 0.0, "wall_under")
    for yc in (6.6, 7.5, 8.4):
        box(k, 2.875, yc - 0.007, 0.15, 2.885, yc + 0.007, R - 0.03, "seam", 0.0, "seam")
    # rear wall
    box(k, D_IN_X(-1), 1.88, 0.12, D_IN_X(1), 1.96, R, "hull", 0.008, "rear")
    box(k, D_IN_X(-1), 1.9, 0.0, D_IN_X(1), 1.96, 0.125, "under", 0.0, "rear_under")
    inner_wall(k, 2.9, 2.0, 3.0 - 0.005, 9.0, "e")
    inner_wall(k, 6.005, 2.0, 6.1, 6.0, "e") # (the east chamfer's inside, out of sight)
    inner_wall(k, 3.0, 1.9, 6.0, 2.0 - 0.005, "s")


def D_IN_X(sgn):
    return XC + sgn * D_IN


# Port half-sections (x, height) from keel to brow. Mirror across the same
# centerline as the roof, glazing and instrument marks before slicing into tiles.
NOSE_HALF = [
    (9.0, [(3.0, 0.1), (3.0, 0.8), (3.02, R), (3.6, R)]),
    (9.3, [(3.035, 0.1), (3.05, 0.75), (3.14, 0.90), (3.8, 1.02)]),
    (9.7, [(3.06, 0.1), (3.16, 0.66), (3.37, 0.745), (3.91, 1.0)]),
    (10.3, [(3.20, 0.1), (3.37, 0.56), (3.68, 0.60), (4.08, 0.85)]),
    (10.7, [(3.37, 0.1), (3.52, 0.51), (3.895, 0.588), (4.21, 0.84)]),
    (11.3, [(3.63, 0.1), (3.75, 0.31), (4.07, 0.31), (4.12, 0.35)]),
    (11.85, [(3.92, 0.1), (3.95, 0.27), (4.07, 0.31), (4.2, 0.34)]),
    (12.0, [(4.0, 0.1), (4.03, 0.23), (4.12, 0.27), (4.23, 0.30)]),
]
NOSE = [(y, half + [(2 * XC - x, h) for x, h in reversed(half)]) for y, half in NOSE_HALF]
NOSE_MID = (XC, 0.2)


def nose_section(Y):
    for (ya, a), (yb, b) in zip(NOSE, NOSE[1:]):
        if ya <= Y <= yb:
            f = (Y - ya) / (yb - ya)
            return [(pa[0] + (pb[0] - pa[0]) * f, pa[1] + (pb[1] - pa[1]) * f) for pa, pb in zip(a, b)]
    return NOSE[-1][1]


def nose_pt(Y, i, t=0.0, out=0.0):
    """The point t of the way along the section's edge i -> i + 1 at Y, lifted out by out (tiles)."""
    sec = nose_section(Y)
    a, b = sec[i], sec[i + 1]
    x, u = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
    if out:
        dx, du = b[0] - a[0], (b[1] - a[1]) * 1.2
        m = math.hypot(dx, du) or 1.0
        nx, nu = du / m, -dx / m # a normal to the edge, one way or the other
        if (nx * (x - NOSE_MID[0]) + nu * (u - NOSE_MID[1]) * 1.2) < 0:
            nx, nu = -nx, -nu
        x, u = x + nx * out, u + nu * out / 1.2
    return (x, Y, u)


def skin_plate(k, pts, h, mat, name="plate"):
    """A thin plate over craft points on the hull, standing h (map units) off it, outward from the nose's core."""
    P = [k.to3(*p) for p in pts]
    n = Vector((0.0, 0.0, 0.0))
    for a, b in zip(P, P[1:] + P[:1]):
        n += a.cross(b)
    n.normalize()
    c = sum(P, Vector()) / len(P)
    core = k.to3(NOSE_MID[0], pts[0][1], NOSE_MID[1])
    if n.dot(c - core) < 0:
        n = -n
    bm = bmesh.new()
    lo = [bm.verts.new(p - n * 0.004) for p in P]
    hi = [bm.verts.new(p + n * h) for p in P]
    bm.faces.new(lo)
    bm.faces.new(hi)
    for i in range(len(P)):
        j = (i + 1) % len(P)
        bm.faces.new((lo[i], lo[j], hi[j], hi[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return k._obj(name, bm, mat, False, 0.0)


def nose_fold(k, r, i):
    """How the nose's quad between sections r and r + 1 on edge i is folded (as loft's fold): along the diagonal that
    bulges it out, or None when it is flat."""
    if i >= len(NOSE[r][1]) - 1:
        return None
    (ya, a), (yb, b) = NOSE[r], NOSE[r + 1]
    p00, p10, p01, p11 = (k.to3(a[i][0], ya, a[i][1]), k.to3(a[i + 1][0], ya, a[i + 1][1]),
                          k.to3(b[i][0], yb, b[i][1]), k.to3(b[i + 1][0], yb, b[i + 1][1]))
    m0, m1 = (p00 + p11) / 2, (p10 + p01) / 2
    if (m0 - m1).length < 1e-5:
        return None
    core = k.to3(NOSE_MID[0], (ya + yb) / 2, NOSE_MID[1])
    return 0 if (m0 - core).length >= (m1 - core).length else 1


def nose_surface(k, i, t, Y, out=0.0):
    """The point t along edge i at Y on the hull's own (folded) facets, lifted out (map units) off them: a Blender
    point."""
    for r in range(len(NOSE) - 1):
        (ya, a), (yb, b) = NOSE[r], NOSE[r + 1]
        if ya <= Y <= yb:
            break
    p00, p10, p01, p11 = (k.to3(a[i][0], ya, a[i][1]), k.to3(a[i + 1][0], ya, a[i + 1][1]),
                          k.to3(b[i][0], yb, b[i][1]), k.to3(b[i + 1][0], yb, b[i + 1][1]))
    sv = (Y - ya) / (yb - ya)
    if (nose_fold(k, r, i) or 0) == 0:
        tri = (p00, p10, p11) if t >= sv else (p00, p11, p01)
        p = p00 + (p10 - p00) * t + (p11 - p10) * sv if t >= sv else p00 + (p01 - p00) * sv + (p11 - p01) * t
    else:
        tri = (p00, p10, p01) if t + sv <= 1 else (p10, p11, p01)
        p = (p00 + (p10 - p00) * t + (p01 - p00) * sv if t + sv <= 1 else
             p11 + (p01 - p11) * (1 - t) + (p10 - p11) * (1 - sv))
    n = (tri[1] - tri[0]).cross(tri[2] - tri[0]).normalized()
    if n.dot(p - k.to3(NOSE_MID[0], Y, NOSE_MID[1])) < 0:
        n = -n
    return p + n * out


def _clip(poly, f):
    """The part of a convex polygon (2D points) where f >= 0 (f linear)."""
    out = []
    for p, q in zip(poly, poly[1:] + poly[:1]):
        fp, fq = f(p), f(q)
        if fp >= 0:
            out.append(p)
        if (fp >= 0) != (fq >= 0):
            w = fp / (fp - fq)
            out.append((p[0] + (q[0] - p[0]) * w, p[1] + (q[1] - p[1]) * w))
    return out


def band_plate(k, parts, h, mat, name="plate"):
    """A thin plate on the nose, h (map units) proud of it, over parts: (i, poly) pairs, each the convex outline poly
    of (t, Y) points (t along edge i as nose_pt has it). It lies on the hull's own facets, each section's quad folded
    as the loft folds it (nose_fold), so the hull never shows through nor stands off it; over a fold, or from one
    edge's part onto the next's, it bends as one piece, its top meeting there."""
    faces = [] # (craft-space triangles' pieces as Blender points, outward normal)
    for i, poly, r in ((i, poly, r) for i, poly in parts for r in range(len(NOSE) - 1)):
        (ya, a), (yb, b) = NOSE[r], NOSE[r + 1]
        part = _clip(_clip(poly, lambda p: p[1] - ya), lambda p: yb - p[1])
        if len(part) < 3:
            continue
        p00, p10, p01, p11 = (k.to3(a[i][0], ya, a[i][1]), k.to3(a[i + 1][0], ya, a[i + 1][1]),
                              k.to3(b[i][0], yb, b[i][1]), k.to3(b[i + 1][0], yb, b[i + 1][1]))
        ts = [(t, (y - ya) / (yb - ya)) for t, y in part]
        d = nose_fold(k, r, i) or 0
        if d == 0: # halves t >= s (p00 p10 p11) and t <= s (p00 p11 p01)
            halves = ((lambda q: q[0] - q[1], lambda t, s: p00 + (p10 - p00) * t + (p11 - p10) * s),
                      (lambda q: q[1] - q[0], lambda t, s: p00 + (p01 - p00) * s + (p11 - p01) * t))
        else: # halves t + s <= 1 (p00 p10 p01) and t + s >= 1 (p10 p11 p01)
            halves = ((lambda q: 1 - q[0] - q[1], lambda t, s: p00 + (p10 - p00) * t + (p01 - p00) * s),
                      (lambda q: q[0] + q[1] - 1, lambda t, s: p11 + (p01 - p11) * (1 - t) + (p10 - p11) * (1 - s)))
        for side, at in halves:
            piece_ = _clip(ts, side)
            if len(piece_) < 3:
                continue
            pts = [at(t, s) for t, s in piece_]
            n = Vector((0.0, 0.0, 0.0))
            for p, q in zip(pts, pts[1:] + pts[:1]):
                n += p.cross(q)
            if n.length < 1e-9:
                continue
            n.normalize()
            c = sum(pts, Vector()) / len(pts)
            if n.dot(c - k.to3(NOSE_MID[0], (ya + yb) / 2, NOSE_MID[1])) < 0:
                n = -n
            faces.append((pts, n))
    # one surface, its points shared; each lifted so the plate's top stands h off every facet under it
    keys, verts, normals = {}, [], []
    loops = []
    for pts, n in faces:
        loop = []
        for p in pts:
            key = tuple(round(c, 5) for c in p)
            if key not in keys:
                keys[key] = len(verts)
                verts.append(p.copy())
                normals.append([])
            vi = keys[key]
            if not loop or loop[-1] != vi:
                loop.append(vi)
            if all((n - m).length > 1e-6 for m in normals[vi]):
                normals[vi].append(n)
        if len(loop) > 1 and loop[0] == loop[-1]:
            loop.pop()
        if len(loop) >= 3:
            loops.append(loop)
    lift = []
    for ns in normals:
        avg = sum(ns, Vector()) / max(len(ns), 1)
        lift.append(avg / max(avg.length_squared, 1e-6))
    edges = {}
    for loop in loops:
        for x, y in zip(loop, loop[1:] + loop[:1]):
            edges[(min(x, y), max(x, y))] = edges.get((min(x, y), max(x, y)), 0) + 1
    bm = bmesh.new()
    lo = [bm.verts.new(p - m * 0.004) for p, m in zip(verts, lift)]
    hi = [bm.verts.new(p + m * h) for p, m in zip(verts, lift)]
    for loop in loops:
        bm.faces.new([hi[v] for v in loop])
        bm.faces.new([lo[v] for v in reversed(loop)])
        for x, y in zip(loop, loop[1:] + loop[:1]):
            if edges[(min(x, y), max(x, y))] == 1:
                bm.faces.new((lo[x], lo[y], hi[y], hi[x]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return k._obj(name, bm, mat, False, 0.0)


def windshield(k):
    """Build the three pressure windows on the bow facets before the tile cuts."""
    k.paint("seal", "night", 3, flat=True)
    k.paint("canopy", "night", 7, flat=True, rough=0.16)
    k.paint("bezel", "steel", 5, walk=1)
    k.paint("lip", "steel", 2, walk=1)
    # The two cheek facets taper at the sill. Their drop per unit of span
    # is the same at both stations, so each pane has a single flat seat.
    (ya, a), (yb, b) = NOSE[4:6]
    for edge in (2, 3, 4):
        def rail(section, y, j):
            x, z = section[j]
            return k.to3(x, y, z)

        def at(j, t):
            return rail(a, ya, j).lerp(rail(b, yb, j), t)

        corners = [at(edge, .045), at(edge + 1, .045),
                   at(edge + 1, .925), at(edge, .925)]
        normal = (corners[1]-corners[0]).cross(corners[2]-corners[0]).normalized()
        assert abs(normal.dot(corners[3]-corners[0])) < 1e-5
        if normal.z < 0:
            normal = -normal
        # Use physical widths on every edge, including the slanted posts.
        # A single closed frame wraps the glass. No overlapping plates or
        # separate reflection polygons at the joins between map pieces.
        center = sum(corners, Vector()) / 4
        offsets = []
        for i, point in enumerate(corners):
            sides = []
            for j in (i-1, (i+1) % 4):
                inward = normal.cross(corners[j]-point).normalized()
                sides.append(inward if inward.dot(center-point) > 0 else -inward)
            offsets.append((sides[0]+sides[1]) / (1+sides[0].dot(sides[1])))

        bm = bmesh.new()
        mats = ["hull_mid", "lip", "bezel", "seal", "canopy"]
        rings = []
        for width, elevation, slot in [(0, -.026, 0), (0, .008, 0), (.013, .030, 1),
                                       (.032, .033, 2), (.043, .021, 3), (.053, .021, 3)]:
            points = [p + width * v + elevation * normal for p, v in zip(corners, offsets)]
            ring = []
            for i, p in enumerate(points):
                for j in (i-1, (i+1) % 4):
                    delta = points[j] - p
                    ring.append(bm.verts.new(p + delta.normalized() * min(.046, delta.length * .22)))
            if rings:
                prev = rings[-1]
                for j in range(8):
                    face = bm.faces.new((prev[j-1], prev[j], ring[j], ring[j-1]))
                    face.material_index = slot
            rings.append(ring)
        bm.faces.new(rings[0])
        bm.faces.new(rings[-1]).material_index = 4
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        obj = k._obj("windshield", bm, mats[0], False, 0)
        for mat in mats[1:]:
            obj.data.materials.append(k.mat(mat))


def nose(k):
    loft(k, [[(x, Y, u) for x, u in sec] for Y, sec in NOSE], "hull", 0.0, "nose", banded=True,
         fold=lambda r, j: nose_fold(k, r, j))
    base = []
    for Y, sec in NOSE:
        w, e = sec[0][0] + 0.03, sec[-1][0] - 0.03
        base.append([(w, Y, 0.0), (w, Y, 0.12), (e, Y, 0.12), (e, Y, 0.0)])
    base[-1] = [(x, y - 0.03, u) for x, y, u in base[-1]]
    loft(k, base, "under", 0.0, "nose_under")
    # seams round it between its plates, riveted along the top
    for Ys in (9.32, 10.05, 10.68):
        band_plate(k, [(i, [(0.0, Ys), (1.0, Ys), (1.0, Ys + 0.016), (0.0, Ys + 0.016)]) for i in range(7)], 0.008,
                   "seam", "seam")
        for i in (2, 3, 4):
            for t in (0.2, 0.5, 0.8):
                p = nose_surface(k, i, t, Ys + 0.04, 0.004)
                k.ball(p.x / k.to3(1, 0, 0).x, -p.y / k.to3(1, 0, 0).x, p.z / k.to3(0, 0, 1).z, 0.006, "rivet", 0.5,
                       "rivet")
    # a seam along each side of the spine
    # (the west one catches the light: painted pale, as the game has a bright streak along that ridge)
    for i, t, mat in ((2, 0.97, "hull_light"), (4, 0.03, "seam")):
        band_plate(k, [(i, [(t - 0.012, 9.35), (t + 0.012, 9.35), (t + 0.012, 10.66), (t - 0.012, 10.66)])], 0.003,
                   mat, "seam")
    # on the spine's top, as the game paints it: a pale oval outline, and behind it a small dark mark
    oc, ot, ry, rt, nseg = 9.52, 0.5, 0.15, 0.2, 24
    for i in range(nseg):
        q = [2 * math.pi * (i + j) / nseg for j in (0, 1)]
        pts = []
        for r in (1.0, 0.86):
            pts += [nose_pt(oc + ry * r * math.sin(a), 3, ot + rt * r * math.cos(a)) for a in (q if r == 1.0 else q[::-1])]
        skin_plate(k, pts, 0.003, "hull_light", "oval")
    # Keep the arrow directly above the center post, on the flat brow between seams.
    def brow_point(dx, y):
        return (XC + dx, y, nose_section(y)[3][1])

    skin_plate(k, [brow_point(-0.155, 10.32), brow_point(0.155, 10.32), brow_point(0, 10.62)],
               0.004, "glass", "mark")
    windshield(k)
    # cyan marker strips on the nose's front, below the windscreen
    for Y0, Y1 in ((11.45, 11.6), (11.66, 11.83)):
        skin_plate(k, [nose_pt(Y0, 3, 0.47), nose_pt(Y0, 3, 0.53), nose_pt(Y1, 3, 0.53), nose_pt(Y1, 3, 0.47)], 0.006,
                   "cyan", "marker")
    for edge in (0, 6):
        for y in (10.04, 10.13, 10.22):
            band_plate(k, [(edge, [(0.34, y), (0.66, y), (0.66, y + 0.04), (0.34, y + 0.04)])],
                       0.006, "vent", "vent")


def roof_plate(k, x, y, fan=False):
    """Flat roof plate or fan insert on the upper level."""
    e0, s0, e1, s1 = x + 0.0005, y + 0.0005, x + 0.9995, y + 0.9995
    box(k, e0, s0, 1.0, e1, s1, R, "roof", 0.0, "roof")
    if not fan:
        # Fine recessed joins along the roof plates and paired flush fasteners.
        for d in (0.012, 0.988):
            box(k, x + 0.012, y + d - 0.004, R - 0.002, x + 0.988, y + d + 0.004, R + 0.001,
                "wing_seam", 0, "join")
        for dx in (0.055, 0.945):
            for dy in (0.055, 0.945):
                k.column(x + dx, y + dy, 0.013, R - 0.003, R + 0.002, "hull_mid", 8, 0, "bolt")
        return
    # the fan: as the game paints the three, dark discs in one long shared panel (it runs on through the next fan's
    # tile) with a pale rim along its sides, each disc in a pale ring, a bladed hub in it
    box(k, x + 0.1, y + 0.0005, R - 0.002, x + 0.9, y + 0.9995, R + 0.002, "fan_panel", 0.0, "fan_panel")
    for e0 in (x + 0.1, x + 0.86):
        box(k, e0, y + 0.0005, R - 0.002, e0 + 0.04, y + 0.9995, R + 0.004, "hull_light" if e0 < x + 0.5 else "seam",
            0.0, "fan_rim")
    k.turned(x + 0.5, y + 0.5, [(R, 0.3), (R + 0.008, 0.3), (R + 0.008, 0.25), (R, 0.25)], "hull_light", 40, "ring")
    k.turned(x + 0.5, y + 0.5, [(R, 0.25), (R + 0.006, 0.25), (R + 0.006, 0.0)], "fan_dark", 40, "disc")
    k.turned(x + 0.5, y + 0.5, [(R, 0.07), (R + 0.008, 0.06), (R + 0.01, 0.0)], "hull_light", 24, "hub") # stood on
    for i in range(6):
        t = math.pi * i / 3 + 0.3
        k.bar((x + 0.5 + 0.06 * math.cos(t), y + 0.5 + 0.06 * math.sin(t), R + 0.004),
              (x + 0.5 + 0.185 * math.cos(t + 0.35), y + 0.5 + 0.185 * math.sin(t + 0.35), R + 0.004), 0.008,
              "hull_shade", 6, "blade")


def turret(k):
    """The raised block on the roof (X 4 to 5, Y 2 to 4): plated, its top edges chamfered, a fan let into its top at
    the front, three aerials behind, yellow marks and a dark port on its sides, vents along its east face."""
    b, t = R, R + 0.65 # as tall as the game's collision layers have it: 18 voxels over the roof (TRITON 12)
    xa, xb, ya, yb = 4.04, 4.96, 2.05, 3.96
    c = 0.09 # the top's chamfer
    rings = []
    for Y in (ya, yb):
        rings.append([(xa, Y, b), (xa, Y, t - c), (xa + c, Y, t), (xb - c, Y, t), (xb, Y, t - c), (xb, Y, b)])
    loft(k, rings, "hull", 0.012, "turret")
    # a dark band round it under the top's chamfer, where the cap overhangs
    box(k, xa - 0.006, ya + 0.02, t - c - 0.06, xb + 0.006, yb + 0.006, t - c - 0.03, "hull_shade", 0.0, "band")
    # panel seams round it
    for Y in (2.7, 3.3):
        box(k, xa - 0.004, Y - 0.006, b + 0.03, xb + 0.004, Y + 0.006, t - c, "seam", 0.0, "seam")
    box(k, xa + c, 2.7 - 0.006, t - 0.002, xb - c, 2.7 + 0.006, t + 0.003, "seam", 0.0, "seam")
    # the game paints its sides in upright panels: dark lines, each with a pale edge on its lit (west) side
    for X in (4.22, 4.78):
        box(k, X - 0.006, yb - 0.004, b + 0.03, X + 0.006, yb + 0.005, t - c - 0.07, "seam", 0.0, "rib")
        box(k, X - 0.024, yb - 0.004, b + 0.03, X - 0.008, yb + 0.004, t - c - 0.07, "hull_light", 0.0, "rib_light")
    box(k, xa + 0.02, yb - 0.004, b + 0.1, xb - 0.02, yb + 0.0045, b + 0.112, "seam", 0.0, "panel_line")
    # vents along its east face
    for i in range(6):
        Y = 2.15 + i * 0.09
        box(k, xb - 0.01, Y, b + 0.2, xb + 0.008, Y + 0.05, b + 0.38, "vent", 0.0, "vent")
    # yellow marks: two on its east face behind, one on its front
    for Y in (2.42, 2.58):
        box(k, xb - 0.005, Y - 0.035, b + 0.04, xb + 0.006, Y + 0.035, b + 0.3, "stripe", 0.0, "mark")
    box(k, 4.42, yb - 0.005, b + 0.03, 4.58, yb + 0.006, b + 0.3, "stripe", 0.0, "mark")
    # a dark port high on its east face, at the front
    box(k, xb - 0.005, 3.55, b + 0.28, xb + 0.008, 3.8, b + 0.38, "glass", 0.0, "port")
    # the fan on its top
    fc = (4.5, 3.4)
    k.turned(fc[0], fc[1], [(t - 0.003, 0.3), (t + 0.015, 0.3), (t + 0.015, 0.25), (t + 0.002, 0.25)], "hull_mid", 40,
             "fan_ring")
    k.turned(fc[0], fc[1], [(t - 0.003, 0.25), (t + 0.004, 0.25), (t + 0.004, 0.0)], "hull_shade", 40, "fan")
    k.turned(fc[0], fc[1], [(t, 0.08), (t + 0.025, 0.07), (t + 0.03, 0.0)], "hull_light", 24, "hub")
    for i in range(7):
        a = 2 * math.pi * i / 7
        k.bar((fc[0] + 0.07 * math.cos(a), fc[1] + 0.07 * math.sin(a), t + 0.01),
              (fc[0] + 0.24 * math.cos(a + 0.4), fc[1] + 0.24 * math.sin(a + 0.4), t + 0.01), 0.014, "hull_mid", 6,
              "blade")
    # the aerials, on little bosses
    for xe, ye, h in ((4.27, 2.5, 0.42), (XC, 2.32, 0.55), (4.73, 2.5, 0.42)):
        k.column(xe, ye, 0.045, t - 0.01, t + 0.04, "hull_mid", 16, 0.004, "boss")
        k.column(xe, ye, 0.016, t, t + h, "hull_shade", 12, 0.0, "aerial")
        k.column(xe, ye, 0.026, t + h * 0.55, t + h * 0.62, "glass_frame", 12, 0.0, "aerial_band")
    # rivets along its top edges
    for i in range(14):
        Y = ya + 0.08 + i * 0.13
        k.ball(xb - c - 0.02, Y, t, 0.006, "rivet", 0.5, "rivet")
        k.ball(xa + c + 0.02, Y, t, 0.006, "rivet", 0.5, "rivet")


def craft(k, groups):
    materials(k)
    if "hull" in groups:
        side(k, -1)
        side(k, 1)
        cabin(k)
        nose(k)
    if "turret" in groups:
        turret(k)


# --- cutting a piece out -----------------------------------------------------------------------------------------

def _bounds(obj):
    dg = bpy.context.evaluated_depsgraph_get()
    ev = obj.evaluated_get(dg)
    pts = [obj.matrix_world @ Vector(c) for c in ev.bound_box]
    return Vector([min(p[i] for p in pts) for i in range(3)]), Vector([max(p[i] for p in pts) for i in range(3)])


def cut(k, lo, hi, offset):
    """Keeps what of k.parts lies in the box lo..hi (Blender coordinates), then moves it all by offset."""
    cutter = None
    keep = []
    eps = 1e-4
    for obj in list(k.parts):
        a, b = _bounds(obj)
        if any(b[i] <= lo[i] + eps or a[i] >= hi[i] - eps for i in range(3)):
            bpy.data.objects.remove(obj)
            continue
        if not all(a[i] >= lo[i] - eps and b[i] <= hi[i] + eps for i in range(3)):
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
            mod = obj.modifiers.new("cut", "BOOLEAN")
            mod.operation = "INTERSECT"
            mod.solver = "EXACT"
            mod.object = cutter
        keep.append(obj)
    k.parts[:] = keep
    move = Matrix.Translation(offset)
    for obj in keep + ([cutter] if cutter else []):
        obj.matrix_world = move @ obj.matrix_world
    # drop what the cut left empty
    dg = bpy.context.evaluated_depsgraph_get()
    for obj in list(k.parts):
        if len(obj.evaluated_get(dg).data.polygons) == 0:
            k.parts.remove(obj)
            bpy.data.objects.remove(obj)
    return keep


def piece(k, x, y, level=0, floor=False):
    """The hull's piece on tile (x, y, level): what of the craft lies in that tile, in the tile's own coordinates. A
    floor (a roof plate) is built a lift low, as the game lifts it."""
    if floor:
        materials(k)
        roof_plate(k, x, y, fan=floor == "fan")
        lo, hi = k.to3(x, y, level), k.to3(x + 1, y + 1, level + 1)
    elif level == 0:
        craft(k, {"hull"})
        lo, hi = k.to3(x, y, -0.2), k.to3(x + 1, y + 1, 1.6)
    else:
        craft(k, {"turret"})
        lo, hi = k.to3(x, y, level - 0.01), k.to3(x + 1, y + 1, level + 1.5)
    lo, hi = Vector((min(lo.x, hi.x), min(lo.y, hi.y), min(lo.z, hi.z))), Vector((max(lo.x, hi.x), max(lo.y, hi.y),
                                                                                 max(lo.z, hi.z)))
    offset = -k.to3(x, y, level) - Vector((0.0, 0.0, LIFT if floor else 0.0))
    cut(k, lo, hi, offset)
    if level == 0 and y == 3 and x in (1, 7):
        side_windows(k, -1 if x == 1 else 1)
    top = max((_bounds(o)[1].z for o in k.parts), default=0.0)
    print("piece", x, y, level, "parts", len(k.parts), "top %.3f" % top)
