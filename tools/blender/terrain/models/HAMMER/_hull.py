"""Shared by the Hammerhead's pieces: the whole outside of X-COM's interceptor sub built once, in the craft's own map
coordinates, and cut into the tile a piece stands on. Not a part itself (no number in its name): each piece loads it
with load(__file__) and calls piece(k, x, y, level).

The craft's coordinates are the map's: X east and Y south in tiles from HAMMER.MAP's tile (0, 0), U up in levels; so
k.to3(X, Y, U) places a point. As the game has it: a pale cream craft lying on the seabed, its cabin a rounded box
(X 3 to 6, Y 2 to 8) roofed with plates on the level above, its north end round, its edges rolled over to a deep blue
underside; three rounded blue pods across its south end, the middle one the door; on the east a broad swept wing
falling from a crease along the cabin's side to a tip at X 9, ribbed vents under its root; on the west a smaller,
lower wing. Inside, a deck of grating between walls lined with lockers and pillars.

The front half and the wings are a height field: the hull's top U = H(X, Y) over its outline in plan, so that every
tile's slice of it is made from the same function and the slices meet without a seam; the shoulders fall from the
roof's edge in a steep band to a crease and on down the wings, the nose's round end falls away in a brow. The back
half is ringed by a round tube lofted along the cabin's walls: slim along the sides, three fat pods across the south
end. The colour follows how a face is turned, as the game's pictures shade the hull: cream where it looks up, through
teal on its slopes, to the blue of its sides. The roof plates are floors on the level above, which the game lifts LIFT onto
that level's floor layer, so the hull rises to the plates' top, R."""
import importlib.util, math, os
import bmesh, bpy
from mathutils import Vector, Matrix


def load(here):
    spec = importlib.util.spec_from_file_location("hammer_hull", os.path.join(os.path.dirname(here), "_hull.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


LIFT = 0.212 # map units: the game lifts a flat part (a floor) by this onto its level's floor layer
PLATE = 0.03 # map units: the roof plates' top above that
R = 1.0 + (LIFT + PLATE) / 2.4 # the roof's top, in levels: the hull rises to it
XC = 4.5 # the craft's middle line
PX0, PX1, PY0, PY1 = 3.0, 6.0, 3.6, 8.0 # the roof's flat: a box, and north of PY0 a half round of NR about (XC, PY0)
NR = 1.5
SIDE_R = 0.28 # tiles: how far the round tube along each side of the cabin bulges out
SIDE_C = 0.64 # the side tube is widest this high (a share of R), its top a flatter round than its foot
LIN = 0.04 # tiles: the cabin's lining, inside the hull's inner face
CAB = (PX0 - LIN, 4.0 - LIN, PX1 + LIN, PY1 + LIN) # the cabin's room, out to the hull's inner faces
POD_Y = PY1 + LIN # the pods' flat backs
POD_R = 0.52 # tiles: how far a pod bulges south of its back
BACK = 0.016 # tiles: the tube's flat back stands this far into the cabin: before the lining's plate, behind its lockers

# The wings' outline in plan, west round to east: the west wing (X 0 to 2), the nose's front (Y 1.7) and the east wing
# swept back to its tip (X 9.2), its trailing edge back along Y 5.4 to 5.9 to the cabin.
WINGS = [(0.0, 5.25), (0.0, 2.8), (0.35, 2.4), (0.7, 2.08), (1.3, 1.93), (2.0, 1.86), (2.6, 1.8), (3.2, 1.76),
         (3.9, 1.73), (4.5, 1.72), (5.2, 1.72), (5.7, 1.7), (6.1, 1.68), (6.6, 1.8), (7.1, 1.93), (7.6, 2.06),
         (8.1, 2.26), (8.55, 2.6), (8.9, 3.08), (9.12, 3.68), (9.24, 4.3), (9.24, 4.8), (9.18, 5.08), (9.05, 5.2),
         (8.5, 5.35), (7.6, 5.58), (7.0, 5.73), (6.5, 5.85), (6.0, 5.95), (5.0, 5.95), (4.0, 5.95), (2.9, 6.0),
         (2.4, 6.0), (1.25, 5.25)]


def materials(k):
    """The craft's paint, from the battlescape palette's ramps (kit.RAMPS), each at the step it shows on a face lit
    from straight above; the game walks it down its ramp as a face turns from the light (see kit.Kit.paint). The hull
    is one skin, the "sub" ramp, painted cream on the crest and darker on the wings by where a face lies (hull_step);
    its curve from roof to side bands it cream, sage, teal, blue as the game's pictures do."""
    hull_mat(k, 0.0) # the crest, the roof plates
    # the wings' own edges and the walls where a tile cuts them: the game's soft teal falling to blue (HAMMER_15, 19,
    # 36), not the deep blue the hull's sides walk to
    k.paint("hh_edge", "sub", 2.0, walk=6, foot=4, dither=0.5)
    k.paint("hh_under", "sub", 13, walk=1, foot=0.5) # the door's sill
    k.paint("hh_cap", "ice", 0, walk=4, foot=0, dither=0) # the tube's cut ends, as the game paints them: pale cyan
    k.paint("hh_port", "sub", 7, walk=1, foot=0) # the two little ports in a cut end
    k.paint("hh_seam", "sub", 12, walk=1, foot=0.5) # the door hatch's outline on its pod
    k.paint("hh_slot", "night", 11, flat=True) # the pods' slits, the grip, deep recesses
    k.paint("hh_vent", "sub", 12, walk=1, foot=0.5) # the slots under the east wing's root
    k.paint("hh_rib", "sub", 5, walk=2, foot=1) # the lip over a pod's slit
    k.paint("hh_light", "sub", 2, walk=2, foot=1) # the bright slots in the vent bay under the east wing's root
    # the lining: teal and sage, a cream rail; walked a little (it stands upright, out of the light)
    for name, step, walk in (("ln_base", 4.5, 2), ("ln_panel", 3.5, 2), ("ln_pale", 1.5, 2), ("ln_cream", 0, 2),
                             ("ln_dark", 8, 2), ("ln_deep", 11, 1)):
        k.paint(name, "sub", step, walk=walk, foot=1, dither=0.5)


HULL_WALK, HULL_FOOT, HULL_DITHER = 11, 1.5, 0.5 # the sides reach sub 12..13 at their foot, as the game's do


def hull_mat(k, step, tube=False):
    """The hull's skin at a step (halves: a half step is the game's 50% checkerboard of the two). The round tube about
    the cabin's back half is banded cleaner in the game's pictures (HAMMER_00, 01, 09): little checker between its
    steps."""
    name = ("hh_t%g" if tube else "hh_s%g") % step
    if name not in k._mats:
        k.paint(name, "sub", step, walk=HULL_WALK, foot=HULL_FOOT, dither=0.2 if tube else HULL_DITHER)
    return k.mat(name)


def wing_mat(k, step):
    """A wing's top at a step: walked barely (the wings lie nearly flat; the slope alone would set the whole wing on
    one half step), so its paint is its place's step, banded (wing_step)."""
    name = "hh_w%g" % step
    if name not in k._mats:
        k.paint(name, "sub", step, walk=2, foot=0, dither=0.5)
    return k.mat(name)


def wing_step(X, Y):
    """The step of a wing's top at (X, Y): cream toward its trailing edge, sage, then teal toward its leading edge and
    in a rim along its outline, in whole and half steps so that it bands toward its edges (HAMMER_15..22, 37..43): a
    half step is the game's checker between two, a band of it between two solid ones."""
    inside = max(0.0, -sd_poly(X, Y, WINGS)) # tiles in from the outline
    lead = 4.5 if X > 6.0 else 3.7 # north of this the wing darkens toward its leading edge
    s = 1.0 + 1.2 * max(0.0, lead - Y) + 2.0 * (1.0 - smoothstep(0.0, 0.45, inside))
    if X > 6.0: # the east wing is sage, a step darker than the west, cream only at its south-out tip
        s += 1.0 + 0.6 * smoothstep(0.5, 0.0, X - 6.0) - 1.5 * smoothstep(7.0, 8.6, X) * smoothstep(3.8, 5.0, Y)
    return max(0.0, min(5.0, round(s * 2.0) / 2.0))


def hull_step(X, Y, U):
    """The step of the sub ramp the game paints the hull's top with at (X, Y, U), before its slope walks it down: the
    crest cream; the wings sage, darker toward their leading edge and their roots, cream at their south-out tips
    (measured from HAMMER_15..23 and 36..43). Halves are dither."""
    if X > 6.0:
        out = min(1.5, max(0.0, 8.6 - X))
    elif X < 3.0:
        out = min(1.5, max(0.0, X - 0.4))
    else:
        out = 1.5
    s = 1.0 + 1.5 * max(0.0, 4.4 - Y) + 0.8 * out
    s *= 1.0 - smoothstep(0.45, 0.8, U) # the crest and the nose's brow: cream, the walk shades their fall
    return max(0.0, min(6.0, round(s * 2.0) / 2.0))


def band(k, obj):
    """Paints a hull mesh face by face: the step its place on the craft calls for (hull_step). One skin: how a face
    is turned is left to the game's walk. The east wing's tip edge is a rounded lip in the game's pictures, teal; it
    gets a gentler walk."""
    mesh = obj.data
    mesh.materials.clear()
    index = {}
    mw = obj.matrix_world
    tube = obj.name.startswith("tube")
    for poly in mesh.polygons:
        c = mw @ poly.center
        X, Y, U = c.x / 2.0, -c.y / 2.0, c.z / 2.4
        n = poly.normal
        wing = (X > 6.05 or X < 2.95) and U < 0.62 and not tube
        cutwall = abs(n.z) < 0.3 and (abs(X - round(X)) < 2e-3 and abs(n.x) > 0.95 or
                                      abs(Y - round(Y)) < 2e-3 and abs(n.y) > 0.95)
        if wing and (abs(n.z) < 0.3 or cutwall):
            m = k.mat("hh_edge") # a wing's edge, or the wall where a tile cuts it (seen where a neighbour lies lower)
        elif wing and n.z > 0.9:
            m = wing_mat(k, wing_step(X, Y))
        elif tube and abs(n.z) < 0.1 and min(abs(X - CAB[0] - BACK), abs(X - CAB[2] + BACK), abs(Y - POD_Y + BACK)) < 0.004:
            m = k.mat("ln_base") # the tube's flat back, inside the cabin: the lining's plate, its lockers before it
        else:
            m = hull_mat(k, hull_step(X, Y, U), tube)
        if m.name not in index:
            index[m.name] = len(mesh.materials)
            mesh.materials.append(m)
        poly.material_index = index[m.name]


# --- the hull's top ------------------------------------------------------------------------------------------------

def smax(a, b, kk):
    h = max(0.0, min(1.0, 0.5 + 0.5 * (b - a) / kk))
    return a + (b - a) * h + kk * h * (1.0 - h)


def smin(a, b, kk):
    return -smax(-a, -b, kk)


def smoothstep(a, b, x):
    t = max(0.0, min(1.0, (x - a) / (b - a)))
    return t * t * (3.0 - 2.0 * t)


def d_flat(X, Y):
    """How far (tiles) a point lies out from the roof's flat; less than 0 inside it."""
    if Y >= PY0:
        dx, dy = max(PX0 - X, X - PX1, 0.0), max(Y - PY1, 0.0)
        if dx == 0.0 and dy == 0.0:
            return -min(X - PX0, PX1 - X, PY1 - Y)
        return math.hypot(dx, dy)
    return math.hypot(X - XC, Y - PY0) - NR


def shoulder_h(d, east):
    """The fall from the cabin's crest, d tiles out from its side: a rounded crest, a steep band to a crease, then
    the wing. The east wing falls on gently to its tip; the west one, lower, lies nearly flat."""
    if east:
        l1, l2 = R + 0.1 - 1.6 * d, 0.69 - 0.43 * (d - 0.3)
    else:
        l1, l2 = R + 0.1 - 1.6 * d, 0.86 - 0.52 * (d - 0.2)
    return smin(R, smax(l1, l2, 0.08), 0.12)


def wing_h(d, east):
    return 0.39 - 0.11 * (d - 1.0) if east else 0.42 - 0.04 * (d - 1.0)


def dome_h(dd):
    """The nose: the roof's round end falling away, dd tiles out from the flat, in a rounded brow."""
    return smin(R, R + 0.06 - 0.8 * dd, 0.12)


def wings_h(X, Y):
    w = smoothstep(4.0, 5.0, X)
    d = max(PX0 - X, X - PX1, 0.0)
    dd = max(0.0, d_flat(X, Y))
    h = []
    for east in (False, True):
        h.append(max(min(shoulder_h(d, east), dome_h(dd)), wing_h(d, east)))
    return h[0] * (1.0 - w) + h[1] * w


def sd_poly(X, Y, poly):
    """Signed distance (tiles) to a closed outline: less than 0 inside."""
    inside = False
    best = 1e9
    n = len(poly)
    for i in range(n):
        ax, ay = poly[i]
        bx, by = poly[(i + 1) % n]
        if (ay > Y) != (by > Y) and X < ax + (Y - ay) * (bx - ax) / (by - ay):
            inside = not inside
        dx, dy = bx - ax, by - ay
        t = max(0.0, min(1.0, ((X - ax) * dx + (Y - ay) * dy) / (dx * dx + dy * dy)))
        best = min(best, math.hypot(X - ax - t * dx, Y - ay - t * dy))
    return -best if inside else best


def sd_box(X, Y, box):
    x0, y0, x1, y1 = box
    dx, dy = max(x0 - X, X - x1), max(y0 - Y, Y - y1)
    if dx <= 0 and dy <= 0:
        return max(dx, dy)
    return math.hypot(max(dx, 0.0), max(dy, 0.0))


def field(X, Y):
    """(signed distance to the hull's outline in plan, its top there)."""
    sb = sd_poly(X, Y, WINGS)
    s = max(sb, -sd_box(X, Y, CAB))
    return s, (wings_h(X, Y) if sb <= 1e-6 else 0.0)


def heightfield(k, x0, y0, x1, y1, n=36, name="hull"):
    """The hull over the box x0..x1, y0..y1 (a tile): its top, its sides where its outline runs, and walls along the
    box's own edges where the hull is cut, all in one mesh coloured by BANDS."""
    xs = [x0 + (x1 - x0) * i / n for i in range(n + 1)]
    ys = [y0 + (y1 - y0) * j / n for j in range(n + 1)]
    S = [[field(X, Y)[0] for X in xs] for Y in ys]
    bm = bmesh.new()
    verts = {}

    def vert(X, Y, U):
        key = (round(X, 6), round(Y, 6), round(U, 6))
        v = verts.get(key)
        if v is None:
            v = verts[key] = bm.verts.new(k.to3(X, Y, U))
        return v

    def top(p):
        return vert(p[0], p[1], max(field(p[0], p[1])[1], 0.0))

    def face(vs, want):
        """A face, turned so that its normal points along want (a Blender vector)."""
        if len(set(vs)) < 3:
            return
        try:
            f = bm.faces.new(vs)
        except ValueError:
            return
        f.normal_update()
        if f.normal.dot(want) < 0:
            f.normal_flip()

    def cross(pa, sa_, pb, sb_):
        t = sa_ / (sa_ - sb_)
        X, Y = pa[0] + (pb[0] - pa[0]) * t, pa[1] + (pb[1] - pa[1]) * t
        # walk onto the outline: the distance is not linear where outlines meet
        for _ in range(3):
            s = field(X, Y)[0]
            if abs(s) < 1e-5:
                break
            # step along the edge by the distance
            ex, ey = pb[0] - pa[0], pb[1] - pa[1]
            L = math.hypot(ex, ey)
            sgn = 1.0 if sa_ < 0 else -1.0 # moving toward b raises s if a is inside
            X -= ex / L * s * sgn
            Y -= ey / L * s * sgn
            X = min(max(X, min(pa[0], pb[0])), max(pa[0], pb[0]))
            Y = min(max(Y, min(pa[1], pb[1])), max(pa[1], pb[1]))
        return (X, Y)

    up = Vector((0.0, 0.0, 1.0))
    eps = 1e-9
    for j in range(n):
        for i in range(n):
            cs = [(xs[i], ys[j]), (xs[i + 1], ys[j]), (xs[i + 1], ys[j + 1]), (xs[i], ys[j + 1])]
            ss = [S[j][i], S[j][i + 1], S[j + 1][i + 1], S[j + 1][i]]
            if all(s >= 0 for s in ss):
                continue
            poly = [] # (point, on which cell edge (-1 a corner))
            for c in range(4):
                if ss[c] < 0:
                    poly.append((cs[c], -1, c))
                d = (c + 1) % 4
                if (ss[c] < 0) != (ss[d] < 0):
                    poly.append((cross(cs[c], ss[c], cs[d], ss[d]), c, -1))
            pts = [p for p, _, _ in poly]
            face([top(p) for p in pts], up)
            m = len(poly)
            for a in range(m):
                (p, ea, ca), (q, eb, cb) = poly[a], poly[(a + 1) % m]
                if ea >= 0 and eb >= 0 and ea != eb:
                    # the hull's side, where its outline crosses the cell: outward is where the distance grows
                    mx, my = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
                    tx, ty = q[0] - p[0], q[1] - p[1]
                    nx, ny = ty, -tx
                    if field(mx + nx * 0.01, my + ny * 0.01)[0] < field(mx - nx * 0.01, my - ny * 0.01)[0]:
                        nx, ny = -nx, -ny
                    hp, hq = top(p), top(q)
                    want = k.to3(nx, ny, 0.0) # a direction: to3 of a difference
                    face([vert(p[0], p[1], 0.0), vert(q[0], q[1], 0.0), hq, hp], want)
                # the box's own edges: walls where the hull is cut
                for edge, (axis, val, out) in enumerate(((1, y0, (0, -1)), (0, x1, (1, 0)), (1, y1, (0, 1)),
                                                         (0, x0, (-1, 0)))):
                    if abs(p[axis] - val) < eps and abs(q[axis] - val) < eps and p != q:
                        want = k.to3(out[0], out[1], 0.0)
                        face([vert(p[0], p[1], 0.0), vert(q[0], q[1], 0.0), top(q), top(p)], want)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    mesh.shade_smooth()
    try:
        mesh.set_sharp_from_angle(angle=math.radians(50))
    except Exception:
        pass
    band(k, obj)
    k.parts.append(obj)
    return obj


def surface_strip(k, pts, width, mat, lift=0.004, name="strip", depth=0.006):
    """A thin strip laid on the hull's top along the plan points pts (X, Y), width tiles across: a seam, a mark."""
    bm = bmesh.new()
    rows = []
    n = len(pts)
    for i, (X, Y) in enumerate(pts):
        a = pts[max(i - 1, 0)]
        b = pts[min(i + 1, n - 1)]
        tx, ty = b[0] - a[0], b[1] - a[1]
        L = math.hypot(tx, ty) or 1.0
        nx, ny = -ty / L * width / 2, tx / L * width / 2
        row = []
        for sx, sy in ((X - nx, Y - ny), (X + nx, Y + ny)):
            h = field(sx, sy)[1]
            row.append((sx, sy, h))
        rows.append(row)
    lo, hi = [], []
    for row in rows:
        for X, Y, h in row:
            lo.append(bm.verts.new(k.to3(X, Y, h - 0.002)))
            hi.append(bm.verts.new(k.to3(X, Y, h) + Vector((0, 0, depth + lift * 2.4))))
    for i in range(n - 1):
        a, b, c, d = 2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2
        bm.faces.new((hi[a], hi[b], hi[c], hi[d]))
        bm.faces.new((lo[d], lo[c], lo[b], lo[a]))
        bm.faces.new((lo[a], lo[d], hi[d], hi[a]))
        bm.faces.new((lo[b], hi[b], hi[c], lo[c]))
    bm.faces.new((lo[0], hi[0], hi[1], lo[1]))
    bm.faces.new((lo[-2], lo[-1], hi[-1], hi[-2]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return k._obj(name, bm, mat, True, 0.0)


# --- shapes in craft coordinates -----------------------------------------------------------------------------------

def box(k, X0, Y0, U0, X1, Y1, U1, mat, bevel=0.0, name="box"):
    return k.block(min(X0, X1), min(Y0, Y1), min(U0, U1), max(X0, X1), max(Y0, Y1), max(U0, U1), mat, bevel, name)


def loft(k, rings, mat=None, name="loft", caps=True):
    """A solid through rings of craft points (each a closed outline, all the same count), capped at both ends."""
    bm = bmesh.new()
    vs = [[bm.verts.new(k.to3(*p)) for p in ring] for ring in rings]
    if caps:
        bm.faces.new(vs[0])
        bm.faces.new(list(reversed(vs[-1])))
    for a, b in zip(vs, vs[1:]):
        n = len(a)
        for j in range(n):
            jj = (j + 1) % n
            bm.faces.new((a[j], a[jj], b[jj], b[j]))
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    obj = k._obj(name, bm, mat or hull_mat(k, 0.0), True, 0.0)
    try:
        obj.data.set_sharp_from_angle(angle=math.radians(50))
    except Exception:
        pass
    if mat is None:
        band(k, obj)
    return obj


# --- the round tube about the cabin's back half: the pods across its south end, slimmer along its sides ----------

def pod_g(X):
    """How far a pod bulges at X, as a share of POD_R: each pod is pinched where it meets the next."""
    X = min(max(X, PX0), PX1)
    f = X - math.floor(X) if X < PX1 else 0.0
    return 0.8 + 0.2 * math.sqrt(math.sin(math.pi * f))


def pod_section(X, g=None, grow=0.0):
    """The pod's section at X, from its foot round its bulge to its top: (Y, U) points."""
    g = pod_g(X) if g is None else g
    pts = []
    for i in range(15):
        th = -math.pi / 2 + math.pi * i / 14
        pts.append((POD_Y + (POD_R * g + grow) * math.cos(th), R / 2 + (R / 2 + grow * 1.2) * math.sin(th)))
    return pts


def ring(k):
    """The tube: down the east side from under the wing's root, round the south-east corner, along the pods, round
    the south-west corner and up the west side to under the west wing. Each station is a half round out from the
    hull's inner face, from the deck to the roof's top."""
    stations = [] # (X, Y of the back, the way out (nx, ny), the bulge, its widest height as a share of R)
    end = POD_R * pod_g(PX1)
    Y = 5.7
    while Y < POD_Y - 1e-9:
        stations.append((CAB[2], Y, (1.0, 0.0), SIDE_R, SIDE_C))
        Y += 0.1
    for i in range(13):
        a = math.pi / 2 * i / 12
        f = 0.5 - 0.5 * math.cos(math.pi * i / 12)
        stations.append((CAB[2], POD_Y, (math.cos(a), math.sin(a)), SIDE_R + (end - SIDE_R) * f,
                         SIDE_C + (0.5 - SIDE_C) * f))
    X = PX1 + LIN - 0.025
    while X > PX0 - LIN + 1e-9:
        stations.append((X, POD_Y, (0.0, 1.0), POD_R * pod_g(X), 0.5))
        X -= 0.025 if abs(X - round(X)) < 0.2 else 0.05
    for i in range(13):
        a = math.pi / 2 + math.pi / 2 * i / 12
        f = 0.5 - 0.5 * math.cos(math.pi * i / 12)
        stations.append((CAB[0], POD_Y, (math.cos(a), math.sin(a)), end + (SIDE_R - end) * f,
                         0.5 + (SIDE_C - 0.5) * f))
    Y = POD_Y - 0.1
    while Y > 5.8 - 1e-9:
        stations.append((CAB[0], Y, (-1.0, 0.0), SIDE_R, SIDE_C))
        Y -= 0.1
    rings = []
    for X, Y, (nx, ny), b, c in stations:
        pts = [(X - nx * BACK, Y - ny * BACK, 0.0)] # its flat back, painted as the lining (see band)
        for i in range(15):
            th = -math.pi / 2 + math.pi * i / 14
            r = b * math.cos(th)
            pts.append((X + nx * r, Y + ny * r, R * c + R * (c if th < 0 else 1.0 - c) * math.sin(th)))
        pts[1] = (X, Y, 0.0)
        pts[-1] = (X, Y, R)
        pts.append((X - nx * BACK, Y - ny * BACK, R))
        rings.append(pts)
    loft(k, rings, None, "tube")


def pods(k):
    ring(k)
    # a vent slit along the outer pods' bulge, a pale lip over it
    for x in (3, 5):
        for X0, X1 in ((x + 0.22, x + 0.74),):
            rings = []
            for X in (X0, X0 + 0.02, X1 - 0.02, X1):
                g = pod_g(X)
                yb = POD_Y + POD_R * g
                inset = 0.0 if X in (X0, X1) else 0.01
                rings.append([(X, yb - 0.03, 0.40), (X, yb + 0.004 - inset, 0.40), (X, yb + 0.004 - inset, 0.46),
                              (X, yb - 0.03, 0.46)])
            loft(k, rings, "hh_slot", "slit")
            rings = [[(X, POD_Y + POD_R * pod_g(X) - 0.03, 0.465), (X, POD_Y + POD_R * pod_g(X) + 0.006, 0.465),
                      (X, POD_Y + POD_R * pod_g(X) + 0.004, 0.49), (X, POD_Y + POD_R * pod_g(X) - 0.03, 0.49)]
                     for X in (X0, X1)]
            loft(k, rings, "hh_rib", "lip")
    # the door's hatch on the middle pod: a seam round it on the pod's face, a grip in it
    for X in (4.16, 4.84):
        sec = [p for p in pod_section(X, grow=0.004)][3:12]
        rings = [[(X - 0.008, Y, U) for Y, U in sec], [(X + 0.008, Y, U) for Y, U in sec]]
        _ribbon(k, sec, X, "hh_seam")
    for th in (-0.9, 0.9):
        pts = []
        for i in range(9):
            X = 4.16 + 0.68 * i / 8
            g = pod_g(X)
            pts.append((X, POD_Y + (POD_R * g + 0.004) * math.cos(th), R / 2 + (R / 2 + 0.005) * math.sin(th)))
        _band_along(k, pts, th, "hh_seam")
    g = pod_g(4.5)
    k.ball(4.5, POD_Y + POD_R * g, 0.5 * R, 0.03, "hh_slot", 0.7, "grip")


def _ribbon(k, sec, X, mat, w=0.008, h=0.006):
    """A thin seam round a pod's section at X (sec: (Y, U) points on its face)."""
    bm = bmesh.new()
    rows = []
    for Y, U in sec:
        dY, dU = Y - POD_Y, (U - R / 2) * 1.2
        L = math.hypot(dY, dU) or 1.0
        oY, oU = dY / L * h, dU / L * h / 1.2
        rows.append([bm.verts.new(k.to3(X + sx, Y + oY * so, U + oU * so)) for sx, so in
                     ((-w, -0.5), (w, -0.5), (w, 1.0), (-w, 1.0))])
    bm.faces.new(rows[0])
    bm.faces.new(list(reversed(rows[-1])))
    for a, b in zip(rows, rows[1:]):
        for j in range(4):
            jj = (j + 1) % 4
            bm.faces.new((a[j], a[jj], b[jj], b[j]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return k._obj("seam", bm, mat, False, 0.0)


def _band_along(k, pts, th, mat, w=0.008, h=0.006):
    """A thin seam along a pod (pts on its face at the angle th)."""
    bm = bmesh.new()
    nY, nU = math.cos(th), math.sin(th)
    tY, tU = -math.sin(th), math.cos(th)
    rows = []
    for X, Y, U in pts:
        rows.append([bm.verts.new(k.to3(X, Y + nY * oo * h + tY * ss * w, U + (nU * oo * h + tU * ss * w) / 1.2))
                     for ss, oo in ((-1, -0.5), (1, -0.5), (1, 1.0), (-1, 1.0))])
    bm.faces.new(rows[0])
    bm.faces.new(list(reversed(rows[-1])))
    for a, b in zip(rows, rows[1:]):
        for j in range(4):
            jj = (j + 1) % 4
            bm.faces.new((a[j], a[jj], b[jj], b[j]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return k._obj("seam", bm, mat, False, 0.0)


# --- the vents and seams on the outside -----------------------------------------------------------------------------

def vents(k):
    """The vent bay in the face under the east wing's root: four short bright slots on the dark hull, as the game
    paints them (HAMMER_10, 19). The trailing edge itself is plain."""
    for i in range(4):
        X = 6.36 + i * 0.13
        Y = _trail_y(X)
        top = max(0.12, min(0.34, wings_h(X, Y - 0.02) - 0.12))
        box(k, X, Y - 0.02, 0.1, X + 0.05, Y + 0.008, top, "hh_light", 0.004, "vent")


def _trail_y(X):
    """The east wing's trailing edge (Y) at X."""
    pts = [(6.0, 5.95), (6.5, 5.85), (7.0, 5.73), (7.6, 5.58), (8.5, 5.35), (9.05, 5.2)]
    for (xa, ya), (xb, yb) in zip(pts, pts[1:]):
        if xa <= X <= xb:
            return ya + (yb - ya) * (X - xa) / (xb - xa)
    return pts[-1][1]


def seams(k):
    """The raised hatch on the nose's north-east shoulder, as the game shows one there: a rim two steps darker than
    the cream round a cream lid. (The game's wings carry no panel lines: their tops are its dithered sage alone.)"""
    for X0, Y0, X1, Y1, step, h in ((5.05, 2.0, 5.65, 2.3, 2.5, 0.016), (5.1, 2.05, 5.6, 2.25, 0.0, 0.022)):
        pts = [(X0 + (X1 - X0) * i / 8, (Y0 + Y1) / 2) for i in range(9)]
        surface_strip(k, pts, Y1 - Y0, hull_mat(k, step), 0.0, "hatch", h)


# --- the cabin's lining ---------------------------------------------------------------------------------------------

def lining(k, face, A0, A1):
    """The cabin's walls inside: a teal plate, in every tile two tall locker doors (a pale frame round a dark recess,
    a pale handle bar in it) either side of a round pillar, a bench ledge low along the wall, a dark kick strip at the
    deck and a cream rail at the top, under the roof. face: which way the wall looks ('s', 'e', 'w', 'n'); A0..A1 its
    run along the wall (craft tiles)."""
    if face == "s":
        at = lambda a, d, u: (a, CAB[1] + d, u)
    elif face == "n":
        at = lambda a, d, u: (a, CAB[3] - d, u)
    elif face == "e":
        at = lambda a, d, u: (CAB[0] + d, a, u)
    else:
        at = lambda a, d, u: (CAB[2] - d, a, u)

    def bx(a0, a1, d0, d1, u0, u1, mat, bevel=0.0, name="lining"):
        p, q = at(a0, d0, u0), at(a1, d1, u1)
        return box(k, p[0], p[1], p[2], q[0], q[1], q[2], mat, bevel, name)

    bx(A0, A1, -0.002, 0.014, 0.0, R, "ln_base", 0.0, "plate")
    bx(A0, A1, 0.0, 0.03, R - 0.06, R, "ln_cream", 0.004, "rail")
    bx(A0, A1, 0.0, 0.026, R - 0.09, R - 0.06, "ln_dark", 0.0, "rail_shadow")
    bx(A0, A1, 0.0, 0.03, 0.0, 0.06, "ln_deep", 0.0, "kick")
    # the bench ledge, its cream nosing catching the light
    bx(A0, A1, 0.0, 0.038, 0.16, 0.22, "ln_pale", 0.006, "ledge")
    bx(A0, A1, 0.03, 0.04, 0.2, 0.225, "ln_cream", 0.0, "nosing")
    for t in range(int(round(A0)), int(round(A1))):
        for c0, c1 in ((t + 0.1, t + 0.4), (t + 0.6, t + 0.9)):
            bx(c0, c1, 0.0, 0.026, 0.28, 0.9, "ln_pale", 0.006, "frame")
            bx(c0 + 0.03, c1 - 0.03, 0.0, 0.028, 0.31, 0.87, "ln_dark", 0.0, "recess")
            bx(c0 + 0.05, c1 - 0.05, 0.0, 0.03, 0.34, 0.84, "ln_panel", 0.004, "door")
            m = (c0 + c1) / 2
            bx(m - 0.012, m + 0.012, 0.0, 0.038, 0.42, 0.76, "ln_pale", 0.006, "handle")
            bx(m - 0.03, m + 0.03, 0.0, 0.034, 0.36, 0.38, "ln_deep", 0.0, "vent")
            bx(m - 0.03, m + 0.03, 0.0, 0.034, 0.8, 0.82, "ln_deep", 0.0, "vent")
        # the pillar between them: a dark channel, a round column in it
        bx(t + 0.44, t + 0.56, 0.0, 0.02, 0.06, R - 0.09, "ln_deep", 0.0, "channel")
        a, d = t + 0.5, 0.02
        p, q = at(a, d, 0.06), at(a, d, R - 0.09)
        k.bar(p, q, 0.022, "ln_pale", 16, "pillar")
        for u in (0.24, 0.9):
            p, q = at(a, d, u), at(a, d, u + 0.04)
            k.bar(p, q, 0.03, "ln_cream", 16, "collar")
        # a seam where the plates meet, at the tile's edge
        bx(t - 0.004, t + 0.004, 0.0, 0.017, 0.06, R - 0.09, "ln_deep", 0.0, "seam")


def linings(k):
    lining(k, "s", PX0, PX1) # the north wall, inside the solid hull at Y 3
    lining(k, "e", 4.0, 8.0) # the west wall
    lining(k, "w", 4.0, 8.0) # the east wall (out of the game's sight)
    lining(k, "n", PX0, PX1) # the pods' backs (out of sight)


# --- the roof -----------------------------------------------------------------------------------------------------

def roof_plate(k, x, y):
    """A roof plate on tile (x, y) of the level above: plain cream, as the game paints every one (HAMMER_03: one colour,
    no seam; the plates read as one roof)."""
    # edge to edge with its neighbours, unbevelled, and its own paint not walked: no groove or dark hairline between
    # the plates or round the roof (the game's rim is light)
    box(k, x, y, 1.0, x + 1.0, y + 1.0, R, k.paint("hh_roof", "sub", 0, walk=0, foot=0, dither=0.5), 0.0, "roof")


# --- cutting a piece out -------------------------------------------------------------------------------------------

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
    dg = bpy.context.evaluated_depsgraph_get()
    for obj in list(k.parts):
        if len(obj.evaluated_get(dg).data.polygons) == 0:
            k.parts.remove(obj)
            bpy.data.objects.remove(obj)
    return keep


def caps(k):
    """The tube's ends where a tile cuts it (after cut(): tile coordinates), painted as the game paints them: pale cyan
    with two little teal ports one over the other (HAMMER_00, 01, 05, 06, 08, 09). Seen where a neighbour has gone:
    the pods either side of the open door."""
    dg = bpy.context.evaluated_depsgraph_get()
    cap = k.mat("hh_cap")
    for obj in list(k.parts):
        if not obj.name.startswith("tube"):
            continue
        mesh = bpy.data.meshes.new_from_object(obj.evaluated_get(dg))
        obj.modifiers.clear()
        obj.data = mesh
        names = [m.name if m else "" for m in mesh.materials]
        if cap.name not in names:
            mesh.materials.append(cap)
            names.append(cap.name)
        ci = names.index(cap.name)
        mw = obj.matrix_world
        planes = {} # (axis, side) -> [area, sum of centre e or s along the plane, min u, max u]
        for poly in mesh.polygons:
            c = mw @ poly.center
            e, s, u = c.x / 2.0, -c.y / 2.0, c.z / 2.4
            n = poly.normal
            for axis, along, val in ((0, s, e), (1, e, s)):
                if abs(n[axis]) > 0.98 and min(abs(val), abs(val - 1.0)) < 2e-3:
                    poly.material_index = ci
                    p = planes.setdefault((axis, round(val)), [0.0, 0.0, 9.0, -9.0])
                    p[0] += poly.area
                    p[1] += poly.area * along
                    vs = [(mw @ mesh.vertices[i].co).z / 2.4 for i in poly.vertices]
                    p[2], p[3] = min(p[2], min(vs)), max(p[3], max(vs))
        for (axis, side), (area, sum_along, u0, u1) in planes.items():
            if area < 0.02 or u1 - u0 < 0.5:
                continue
            a = sum_along / area
            w, hu = 0.03, 0.03 * 2.0 / 2.4 # a port's half size (tiles, levels)
            out = 0.004 if side else -0.004
            for f in (0.45, 0.6):
                um = u0 + (u1 - u0) * f
                if axis == 0:
                    k.block(min(side, side + out), a - w, um - hu, max(side, side + out), a + w, um + hu, "hh_port",
                            0.0, "port")
                else:
                    k.block(a - w, min(side, side + out), um - hu, a + w, max(side, side + out), um + hu, "hh_port",
                            0.0, "port")


def piece(k, x, y, level=0, floor=False):
    """The hull's piece on tile (x, y, level): what of the craft lies in that tile, in the tile's own coordinates. A
    floor (a roof plate) is built a lift low, as the game lifts it."""
    materials(k)
    if floor:
        roof_plate(k, x, y)
        lo, hi = k.to3(x, y, level), k.to3(x + 1, y + 1, level + 1)
    else:
        heightfield(k, x, y, x + 1, y + 1)
        near = lambda X0, Y0, X1, Y1: X0 < x + 1 and X1 > x and Y0 < y + 1 and Y1 > y
        if near(PX0 - 1.0, 5.5, PX1 + 1.0, PY1 + 1):
            pods(k)
        if near(CAB[0] - 0.1, CAB[1] - 0.1, CAB[2] + 0.1, CAB[3] + 0.1):
            linings(k)
        if near(6.0, 5.0, 9.2, 6.0):
            vents(k)
        seams(k)
        lo, hi = k.to3(x, y, -0.2), k.to3(x + 1, y + 1, 1.6)
    lo, hi = Vector((min(lo.x, hi.x), min(lo.y, hi.y), min(lo.z, hi.z))), Vector((max(lo.x, hi.x), max(lo.y, hi.y),
                                                                                 max(lo.z, hi.z)))
    offset = -k.to3(x, y, level) - Vector((0.0, 0.0, LIFT if floor else 0.0))
    cut(k, lo, hi, offset)
    if not floor:
        caps(k)
    top = max((_bounds(o)[1].z for o in k.parts), default=0.0)
    print("piece", x, y, level, "parts", len(k.parts), "top %.3f" % top)
