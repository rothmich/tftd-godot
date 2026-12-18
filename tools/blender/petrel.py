"""The Petrel, a deep-sea transport sub of our own design: a rounded pressure hull between two ballast tanks, a boarding
ramp up the bow to the roof deck, a work deck to starboard, a sail with a sonar ball. Sculpted as one smooth skin and
then cut open: cabin, doorway, lift-off roof.

Its solid parts follow what the battle rules say about the squad's craft, tile by tile (2 units a tile, the craft's
tiles x 0..8, y 0..11), because that decides where one can walk, hide and shoot:
  cabin        x 3..5, y 2..7, deck at 0.2; furniture blocks (3, 2..5); the pilots' row y 8 is closed off by a bulkhead
  hull         blocks x 2, y 2..8 to port and x 6, y 2..5 to starboard, and the stern x 3..5, y 1
  door         two leaves on the line x = 12 for the tiles (6, 6) and (6, 7), which are free
  bow          x 3 and x 5, y 9..11 are blocked; between them one walks up: 0.8 at y 11, 2.0 at y 10, 2.4 at y 9
  roof         one stands at 2.6 on x 3..5, y 2..8, but for the sail on (4, 2) and (4, 3)
  outside      a deck on each side carries units: to port x 1 (at 1.0) and x 0 (0.6, the corner (0, 1) 0.4), y 1..3;
               to starboard x 7 (1.0) and x 8 (0.6), y 2..4; a block at (6, 1) at 1.8
               everything else around is free sea bed, so nothing of the model may stand there
tests/craft_model.gd checks the model against the rules.

blender -b --factory-startup --python tools/blender/petrel.py -- <out.bin> [render prefix]

Game frame: x to starboard, y up, z to the bow, 2 units to a tile, sea bed at y = 0 (see src/mesh/triton_model.h).
Blender frame: (x, -z, y). A face's material is a number of project/shaders/triton.gdshader; LOOK below gives its
colour, roughness and metal, and goes into the file.
"""
import bpy, bmesh, math, struct, sys, zlib
from mathutils import Vector
from mathutils.bvhtree import BVHTree

ARGS = sys.argv[sys.argv.index("--") + 1:]
PAINT, PANEL, GLASS, TRIM, KEEL, DECK, WALL, RIB, CONSOLE, SCREEN, KEYS, SEAT, SEATMETAL, RUBBER, LAMP, METAL = range(16)
LOOK = {PAINT: (0.74, 0.75, 0.71, 0.40, 0.10), PANEL: (0.44, 0.47, 0.49, 0.45, 0.2), GLASS: (0.006, 0.022, 0.03, 0.05, 0.0), TRIM: (0.82, 0.22, 0.025, 0.45, 0.0),
        KEEL: (0.06, 0.07, 0.085, 0.55, 0.1), DECK: (0.21, 0.22, 0.24, 0.42, 0.7), WALL: (0.56, 0.57, 0.53, 0.55, 0.0), RIB: (0.13, 0.15, 0.17, 0.5, 0.1),
        CONSOLE: (0.27, 0.30, 0.33, 0.45, 0.1), SCREEN: (0.08, 0.55, 0.20, 0.2, 0.0), KEYS: (0.70, 0.68, 0.55, 0.4, 0.0), SEAT: (0.66, 0.17, 0.04, 0.75, 0.0),
        SEATMETAL: (0.45, 0.48, 0.50, 0.25, 0.9), RUBBER: (0.016, 0.018, 0.022, 0.7, 0.0), LAMP: (1.0, 0.90, 0.70, 0.4, 0.0), METAL: (0.46, 0.49, 0.52, 0.28, 0.85)}
C = 9.0  # the middle of the craft


def B(x, y, z):
    return Vector((x, -z, y))


def G(v):
    return Vector((v.x, v.z, -v.y))


for o in list(bpy.data.objects):
    bpy.data.objects.remove(o)
MATS = [bpy.data.materials.new("m%02d" % i) for i in range(16)]


def obj_from(bm, name):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    for m in MATS:
        me.materials.append(m)
    return o


def apply_mods(o):
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(o.evaluated_get(dg), depsgraph=dg)
    o.modifiers.clear()
    o.data = me
    return o


def boolean(o, other, how="DIFFERENCE", self_cut=False):
    m = o.modifiers.new("b", "BOOLEAN")
    m.operation, m.object, m.solver = how, other, "EXACT"
    m.use_self = self_cut
    m.material_mode = "INDEX"
    apply_mods(o)
    bpy.data.objects.remove(other)
    return o


def copy_of(o, name="copy"):
    n = bpy.data.objects.new(name, o.data.copy())
    bpy.context.scene.collection.objects.link(n)
    return n


# ---------------------------------------------------------------- the skin
def sec(a, b, cy, n):
    """Half of a rounded cross-section, from the top to the keel: half width a, half height b, the higher n the boxier."""
    out = []
    for k in range(9):
        t = math.radians(90 - 22.5 * k)
        c, s = math.cos(t), math.sin(t)
        out.append((a * abs(c) ** (2 / n) if 0 < k < 8 else 0.0, cy + b * math.copysign(abs(s) ** (2 / n), s)))
    return out


FULL = sec(3.36, 1.32, 1.32, 7)
STATIONS = [(2.25, sec(2.30, 0.95, 1.36, 3)), (3.1, sec(3.15, 1.28, 1.33, 5)), (6.2, FULL), (8.2, FULL), (10.1, FULL), (11.7, FULL), (14.0, FULL), (16.4, FULL),
            (18.1, FULL), (19.0, sec(3.25, 1.0, 1.0, 5)), (20.0, sec(3.18, 0.74, 0.74, 4.5)), (21.0, sec(3.10, 0.54, 0.54, 4)), (23.0, sec(2.95, 0.36, 0.36, 3)), (23.85, sec(2.60, 0.20, 0.24, 2.5))]
WING = []  # nothing grows out of the sides: the sea bed beside the hull is free

def skin():
    bm = bmesh.new()
    crease = bm.edges.layers.float.new("crease_edge")
    rows = []
    for z, half in STATIONS:
        row = [bm.verts.new(B(C + x, y, z)) for x, y in half]
        row += [bm.verts.new(B(C - x, y, z)) for x, y in reversed(half[1:-1])]
        rows.append(row)
    n = len(rows[0])
    wing_faces = {1: [], -1: []}
    for s in range(len(rows) - 1):
        for i in range(n):
            j = (i + 1) % n
            f = bm.faces.new((rows[s][i], rows[s][j], rows[s + 1][j], rows[s + 1][i]))
            if 1 <= s <= 3 and i in (4, n - 5):
                wing_faces[1 if i == 4 else -1].append(f)
    for row in (rows[0], rows[-1]):  # caps of quads: the section is symmetric
        for i in range(n // 2):
            q = [row[i], row[i + 1], row[(n - i - 1) % n], row[(n - i) % n]]
            q = [v for k, v in enumerate(q) if v not in q[:k]]
            if len(q) > 2:
                bm.faces.new(q)
    for side, faces in wing_faces.items():
        for reach, front, rear, top, thick in WING:
            res = bmesh.ops.extrude_face_region(bm, geom=faces)
            old = faces
            faces = [g for g in res["geom"] if isinstance(g, bmesh.types.BMFace)]
            bmesh.ops.delete(bm, geom=old, context="FACES")
            verts = list({v for f in faces for v in f.verts})
            zs = sorted({round(-v.co.y, 2) for v in verts})
            for z in zs:
                pair = sorted((v for v in verts if round(-v.co.y, 2) == z), key=lambda v: v.co.z)
                t = zs.index(z) / (len(zs) - 1)
                edge = 4 * t * (1 - t)  # thin at the front and at the back
                for v, sign in zip(pair, (-1, 1)):
                    v.co = B(C + side * reach, top - thick * (0.5 - sign * 0.5 * (0.3 + 0.7 * edge)), rear + (front - rear) * t)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    stern = set(rows[0])
    for e in bm.edges:
        if e.verts[0] in stern and e.verts[1] in stern and any(abs(f.normal.y) < 0.7 for f in e.link_faces):
            e[crease] = 0.6
    return bm


def through(o, level):
    """Moves the cage so that the smooth skin passes through the points given above."""
    target = [v.co.copy() for v in o.data.vertices]
    for _ in range(12):
        m = o.modifiers.new("s", "SUBSURF")
        m.levels = m.render_levels = 2
        dg = bpy.context.evaluated_depsgraph_get()
        ev = o.evaluated_get(dg).data
        miss = [target[i] - ev.vertices[i].co for i in range(len(target))]
        o.modifiers.clear()
        for i, d in enumerate(miss):
            o.data.vertices[i].co += d * 0.8
    print("SKIN misses its points by at most %.4f" % max(d.length for d in miss))
    m = o.modifiers.new("s", "SUBSURF")
    m.levels = m.render_levels = level
    return apply_mods(o)


body = through(obj_from(skin(), "body"), 4)
PRISTINE = copy_of(body, "pristine")
PRISTINE.data.shade_smooth()


# ---------------------------------------------------------------- cutting
def prism(bm, pts, direction, near, far, mat):
    """A straight prism over the outline pts (game points) from near to far along the direction."""
    d = B(*direction).normalized()
    a = [bm.verts.new(B(*p) + d * near) for p in pts]
    b = [bm.verts.new(B(*p) + d * far) for p in pts]
    fs = [bm.faces.new(a), bm.faces.new(list(reversed(b)))]
    for i in range(len(pts)):
        j = (i + 1) % len(pts)
        fs.append(bm.faces.new((a[j], a[i], b[i], b[j])))
    for f in fs:
        f.material_index = mat
    bmesh.ops.recalc_face_normals(bm, faces=fs)


def recess(outlines, depth, floor, rim=METAL, mirror=True, self_cut=None):
    """Sinks outlines into the skin. outlines: (points, direction pointing inward, reach in front, reach behind)."""
    global body
    bm = bmesh.new()
    for pts, d, front, back in outlines:
        prism(bm, pts, d, -front, back, rim)
        if mirror:
            prism(bm, [(2 * C - x, y, z) for x, y, z in pts], (-d[0], d[1], d[2]), -front, back, rim)
    tool = obj_from(bm, "tool")
    inner = copy_of(PRISTINE, "inner")
    for v, n in zip(inner.data.vertices, [v.normal.copy() for v in PRISTINE.data.vertices]):
        v.co -= n * depth
    for p in inner.data.polygons:
        p.material_index = floor
    boolean(tool, inner, self_cut=len(outlines) > 1 if self_cut is None else self_cut)
    boolean(body, tool)


def disc(x, y, z, r, axis, n=32):
    pts = []
    for k in range(n):
        u, v = r * math.cos(k * math.tau / n), r * math.sin(k * math.tau / n)
        pts.append((x, y + u, z + v) if axis == "x" else (x + u, y, z + v))
    return pts


def band(z0, z1):
    """A slab across the whole craft: what it cuts out of the skin is a ring."""
    return ([(C + 12, -2, z0), (C + 12, -2, z1), (C + 12, 6, z1), (C + 12, 6, z0)], (-1, 0, 0), 0, 24)


SIDE, DOWN = (-1, 0, 0), (0, -1, 0)
recess([band(11.02, 11.62)], 0.004, TRIM, TRIM, mirror=False)                       # the orange band
recess([band(z - 0.013, z + 0.013) for z in (5.0, 7.0, 9.0, 12.4, 14.4, 16.4, 18.35)], 0.014, RUBBER, RUBBER, mirror=False)  # ring frames
print("CUT viewports and joints:", len(body.data.polygons), "faces")


# ---------------------------------------------------------------- opening it
def box_obj(x0, x1, y0, y1, z0, z1, mat):
    bm = bmesh.new()
    prism(bm, [(x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1)], (0, 1, 0), 0, y1 - y0, mat)
    return obj_from(bm, "box")


roof = copy_of(body, "roof")
boolean(body, box_obj(-5, 25, 2.40, 9, -5, 30, RIB))          # the rim that shows when the roof is off
boolean(roof, box_obj(-5, 25, -5, 2.40, -5, 30, WALL))
boolean(roof, box_obj(6.35, 11.65, 1, 2.50, 4.1, 17.9, WALL))
boolean(body, box_obj(6.0, 12.0, 0.18, 5, 4.0, 18.0, WALL))
boolean(body, box_obj(11.9, 14, 0.18, 2.2, 12.0, 16.0, METAL))

bm = bmesh.new()  # dark below the water line of the hull
bm.from_mesh(body.data)
bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=B(0, 0.42, 0), plane_no=(0, 0, 1), dist=1e-5)
for f in bm.faces:
    if f.material_index == PAINT and G(f.calc_center_median()).y < 0.42:
        f.material_index = KEEL
bm.to_mesh(body.data)
bm.free()

# ---------------------------------------------------------------- fittings
fit = bmesh.new()      # everything in and on the hull
fit_roof = bmesh.new()
doors = [bmesh.new(), bmesh.new()]


def take(bm, part, mat):
    """Moves a small mesh into the fittings; mat None keeps the materials it has."""
    if mat is not None:
        for f in part.faces:
            f.material_index = mat
    me = bpy.data.meshes.new("t")
    part.to_mesh(me)
    part.free()
    bm.from_mesh(me)
    bpy.data.meshes.remove(me)


def box(bm, x0, x1, y0, y1, z0, z1, mat, bevel=0.02, seg=2, turn=None):
    p = bmesh.new()
    bmesh.ops.create_cube(p, size=1)
    for v in p.verts:
        g = Vector(((x0 + x1) / 2 + v.co.x * (x1 - x0), (y0 + y1) / 2 + v.co.z * (y1 - y0), (z0 + z1) / 2 - v.co.y * (z1 - z0)))
        v.co = B(*(turn(g) if turn else g))
    bmesh.ops.recalc_face_normals(p, faces=p.faces)
    if bevel:
        bmesh.ops.bevel(p, geom=p.edges[:], offset=min(bevel, 0.45 * min(x1 - x0, y1 - y0, z1 - z0)), segments=seg, profile=0.5, affect="EDGES")
    take(bm, p, mat)


def tube(bm, path, r, mat, n=10, r1=None):
    p = bmesh.new()
    P = [B(*q) for q in path]
    rings = []
    up = Vector((0.3, 0.5, 0.81))
    for i, q in enumerate(P):
        t = (P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]).normalized()
        u = t.cross(up).normalized()
        w = t.cross(u)
        rr = r if r1 is None else r + (r1 - r) * i / (len(P) - 1)
        rings.append([p.verts.new(q + (u * math.cos(a) + w * math.sin(a)) * rr) for a in [k * math.tau / n for k in range(n)]])
    for a, b in zip(rings, rings[1:]):
        for k in range(n):
            p.faces.new((a[k], a[(k + 1) % n], b[(k + 1) % n], b[k]))
    p.faces.new(rings[0])
    p.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(p, faces=p.faces)
    take(bm, p, mat)


def lathe(bm, at, axis, profile, mat, n=32):
    """profile: (radius, along the axis), closed where the radius is 0; mat: one, or one per segment."""
    p = bmesh.new()
    ax = {"x": Vector((1, 0, 0)), "y": Vector((0, 1, 0)), "z": Vector((0, 0, 1))}[axis]
    u = Vector((0, 1, 0)) if axis != "y" else Vector((1, 0, 0))
    w = ax.cross(u)
    rows = []
    for r, h in profile:
        c = Vector(at) + ax * h
        rows.append([p.verts.new(B(*c))] if r < 1e-5 else [p.verts.new(B(*(c + (u * math.cos(a) + w * math.sin(a)) * r))) for a in [k * math.tau / n for k in range(n)]])
    for s, (a, b) in enumerate(zip(rows, rows[1:])):
        for k in range(n):
            q = [a[k % len(a)], a[(k + 1) % len(a)], b[(k + 1) % len(b)], b[k % len(b)]]
            q = [v for i, v in enumerate(q) if v not in q[:i]]
            if len(q) > 2:
                p.faces.new(q).material_index = mat if isinstance(mat, int) else mat[s]
    bmesh.ops.recalc_face_normals(p, faces=p.faces)
    take(bm, p, None)


def ball(r, a0=0.0, a1=90.0, n=12):
    """Profile of a sphere for lathe, from the angle a0 above its equator to a1."""
    return [(r * math.cos(math.radians(a0 + (a1 - a0) * k / n)) if a0 + (a1 - a0) * k / n < 89.99 else 0.0, r * math.sin(math.radians(a0 + (a1 - a0) * k / n))) for k in range(n + 1)]


def soft(bm, cage, mat, level=2, turn=None):
    """A cushion: a box cage with more points, rounded by subdivision."""
    p = bmesh.new()
    vs = [p.verts.new(B(*(turn(Vector(q)) if turn else q))) for q in cage[0]]
    for f in cage[1]:
        p.faces.new([vs[i] for i in f])
    bmesh.ops.recalc_face_normals(p, faces=p.faces)
    o = obj_from(p, "soft")
    o.modifiers.new("s", "SUBSURF").levels = level
    apply_mods(o)
    q = bmesh.new()
    q.from_mesh(o.data)
    bpy.data.objects.remove(o)
    take(bm, q, mat)


def slab(x0, x1, y0, y1, z0, z1, bend=0.0):
    """Cage of a cushion, 3 x 3 points on each face, hollowed by bend."""
    xs, zs = (x0, (x0 + x1) / 2, x1), (z0, (z0 + z1) / 2, z1)
    pts, faces = [], []
    for y in (y0, y1):
        for i, x in enumerate(xs):
            for z in zs:
                pts.append((x, y - (bend if i == 1 else 0), z))
    at = lambda l, i, j: l * 9 + i * 3 + j
    for l in (0, 1):
        for i in range(2):
            for j in range(2):
                faces.append((at(l, i, j), at(l, i + 1, j), at(l, i + 1, j + 1), at(l, i, j + 1)))
    for k in range(2):
        for a, b in (((k, 0), (k + 1, 0)), ((k, 2), (k + 1, 2)), ((0, k), (0, k + 1)), ((2, k), (2, k + 1))):
            faces.append((at(0, *a), at(0, *b), at(1, *b), at(1, *a)))
    return pts, faces


# Deck: plates of one unit with a dark joint between them, over a dark bed.
box(fit, 6.0, 12.0, 0.12, 0.185, 4.0, 18.0, RUBBER, 0)
for ix in range(6):
    for iz in range(14):
        box(fit, 6.012 + ix, 6.988 + ix, 0.15, 0.20, 4.012 + iz, 4.988 + iz, DECK, 0.008, 1)
# Walls: dark ring frames every two units, light padded panels between, a cable tray, lamps under the rim.
for side in (0, 1):
    X = (lambda d: 6.0 + d) if side == 0 else (lambda d: 12.0 - d)

    def wall_box(d0, d1, y0, y1, z0, z1, mat, bevel=0.01, seg=1):
        a, b = sorted((X(d0), X(d1)))
        box(fit, a, b, y0, y1, z0, z1, mat, bevel, seg)
    door = lambda z0, z1: side == 1 and z1 > 11.85 and z0 < 16.15
    for k in range(8):
        z = 4.0 + 2 * k
        if door(z - 0.05, z + 0.05):
            continue
        a, b = max(4.0, z - 0.07), min(18.0, z + 0.07)
        wall_box(0.0, 0.11, 0.2, 2.40, a, b, RIB, 0.02, 2)
        wall_box(0.0, 0.20, 0.2, 0.42, a, b, RIB, 0.03, 2)
        wall_box(0.0, 0.17, 2.18, 2.40, a, b, RIB, 0.03, 2)
    for k in range(14):
        z0, z1 = 4.0 + k, 5.0 + k
        if door(z0 + 0.1, z1 - 0.1):
            continue
        wall_box(0.0, 0.035, 0.34, 1.22, z0 + 0.09, z1 - 0.09, WALL, 0.03, 3)
        wall_box(0.0, 0.035, 1.48, 2.06, z0 + 0.09, z1 - 0.09, WALL, 0.03, 3)
        wall_box(0.0, 0.05, 2.13, 2.19, z0 + 0.14, z1 - 0.14, LAMP, 0.008, 1)
        if k % 3 == 1:
            lathe(fit, (X(0.035), 1.78, z0 + 0.5), "x", [(0, 0), (0.11, 0), (0.11, 0.03 if side == 0 else -0.03), (0, 0.03 if side == 0 else -0.03)], METAL, 16)
    for z0, z1 in (((4.0, 15.95), (16.05, 18.0)) if side == 0 else ((4.0, 11.85), (16.15, 18.0))):
        wall_box(0.0, 0.10, 1.29, 1.41, z0 + 0.02, z1 - 0.02, CONSOLE, 0.02, 2)
        for dy, m in ((1.33, TRIM), (1.37, RIB)):
            tube(fit, [(X(0.115), dy, z0 + 0.05), (X(0.115), dy, z1 - 0.05)], 0.014, m, 6)
for k in range(4):  # the walls across
    x = 6.0 + 2 * k
    for z0, z1 in ((4.0, 4.10), (17.90, 18.0)):
        box(fit, max(6.0, x - 0.07), min(12.0, x + 0.07), 0.2, 2.40, z0, z1, RIB, 0.02, 2)
for k in range(6):
    for y0, y1 in ((0.34, 1.22), (1.48, 2.06)):
        box(fit, 6.09 + k, 6.91 + k, y0, y1, 4.0, 4.035, WALL, 0.03, 3)
        box(fit, 6.09 + k, 6.91 + k, y0, y1, 17.965, 18.0, WALL, 0.03, 3)
    box(fit, 6.14 + k, 6.86 + k, 2.13, 2.19, 4.0, 4.05, LAMP, 0.008, 1)
# Bulkhead in front of the pilots. The rules let nobody through and nobody see through: lockers, no hatch.
box(fit, 6.0, 12.0, 0.2, 2.40, 15.95, 16.05, WALL, 0.012, 1)
for z, s in ((15.95, -1), (16.05, 1)):
    f = tuple(sorted((z, z + s * 0.03)))
    for x0, x1 in ((6.12, 7.9), (8.1, 9.9), (10.1, 11.88)):
        box(fit, x0, x1, 0.34, 1.22, *f, WALL, 0.03, 3)
        box(fit, x0, x1, 1.48, 2.2, *f, WALL, 0.03, 3)
for k in range(5):
    x0 = 6.3 + k * 1.1
    box(fit, x0, x0 + 1.0, 0.24, 2.0, 15.62, 15.95, CONSOLE, 0.04, 3)
    box(fit, x0 + 0.06, x0 + 0.94, 0.34, 1.9, 15.60, 15.64, WALL, 0.03, 2)
    box(fit, x0 + 0.78, x0 + 0.84, 1.0, 1.3, 15.57, 15.61, METAL, 0.01, 1)
    box(fit, x0 + 0.2, x0 + 0.6, 1.62, 1.74, 15.585, 15.61, TRIM, 0.005, 1)


def seat(x, z, face):
    """A moulded bucket seat on a pedestal; face +1 looks to the bow."""
    t = lambda q: Vector((x + (q.x - x), q.y, z + (q.z - z) * face))
    lathe(fit, (x, 0.2, z), "y", [(0, 0), (0.28, 0), (0.28, 0.03), (0.20, 0.06), (0.06, 0.09), (0.055, 0.36), (0.12, 0.40), (0, 0.40)], SEATMETAL, 24)
    soft(fit, slab(x - 0.31, x + 0.31, 0.58, 0.74, z - 0.30, z + 0.34, 0.035), SEAT, 2, t)

    def lean(q):
        h = (q.z - z + 0.4) / 0.8
        return t(Vector((q.x, 0.74 + h * 0.80, z - 0.30 - 0.10 * h - (q.y - 0.6) + 0.16 * abs(q.x - x))))
    soft(fit, slab(x - 0.30, x + 0.30, 0.52, 0.66, z - 0.4, z + 0.4, 0.03), SEAT, 2, lean)


# Port side. Air bottles in a rack, a sonar bench with three round scopes, a folding bench.
box(fit, 6.12, 7.9, 0.2, 0.32, 4.15, 5.9, CONSOLE, 0.02, 2)
for i in range(4):
    x, z = 6.5 + 0.34 * (i % 2) + 0.42 * (i // 2) * 1.6, 4.55 + 0.55 * (i % 2) + 0.2 * (i // 2)
    lathe(fit, (x, 0.32, z), "y", [(0, 0), (0.19, 0.0), (0.21, 0.04), (0.21, 1.02), (0.17, 1.16), (0.07, 1.24), (0.06, 1.32), (0.09, 1.33), (0.09, 1.39), (0, 1.40)],
          [RUBBER, TRIM, TRIM, TRIM, TRIM, METAL, METAL, METAL, METAL], 20)
for y in (0.72, 1.28):
    tube(fit, [(6.14, y, 5.86), (7.86, y, 5.86)], 0.022, METAL, 6)
    tube(fit, [(7.86, y, 4.18), (7.86, y, 5.86)], 0.022, METAL, 6)
tube(fit, [(7.86, 0.3, 5.86), (7.86, 1.3, 5.86)], 0.026, METAL, 6)
box(fit, 6.10, 7.35, 0.2, 0.90, 6.12, 9.88, CONSOLE, 0.05, 3)             # the bench
slope = lambda q: Vector((6.12 + q.x * 1.22, 1.16 - q.x * 0.26 + q.z, 6.15 + q.y * 3.7))
box(fit, 0, 1, 0, 1, -0.28, 0.0, CONSOLE, 0, 1, slope)
for i, zz in enumerate((0.17, 0.5, 0.83)):
    c = slope(Vector((0.44, zz, 0.0)))
    tip = (c.x, c.y, c.z)
    lathe(fit, tip, "y", [(0.33, -0.02), (0.33, 0.035), (0.28, 0.05), (0.27, 0.02)], [RIB, RIB, RIB], 32)
    lathe(fit, tip, "y", [(0.27, 0.02), (0.14, 0.034), (0, 0.04)], SCREEN, 32)
    for j in range(7):
        box(fit, 0.80, 0.90, zz - 0.105 + j * 0.03, zz - 0.085 + j * 0.03, 0.0, 0.025, KEYS if j % 3 else TRIM, 0, 1, slope)
box(fit, 6.04, 6.30, 1.30, 2.12, 6.3, 9.7, CONSOLE, 0.04, 3)              # instrument board on the wall
box(fit, 6.29, 6.315, 1.42, 2.02, 7.25, 8.75, SCREEN, 0.01, 1)
for z0 in (6.42, 8.9):
    for i in range(6):
        lathe(fit, (6.30, 1.56 + 0.2 * (i // 2), z0 + 0.14 + 0.32 * (i % 2)), "x", [(0, 0.03), (0.075, 0.03), (0.09, 0.0), (0, 0.0)], [KEYS, RIB, RIB], 14)
for z in (7.05, 8.95):                                                    # stools
    lathe(fit, (7.65, 0.2, z), "y", [(0, 0), (0.2, 0), (0.2, 0.03), (0.05, 0.07), (0.045, 0.52), (0, 0.52)], SEATMETAL, 18)
    lathe(fit, (7.65, 0.72, z), "y", [(0, 0), (0.2, 0), (0.23, 0.04), (0.22, 0.10), (0.1, 0.13), (0, 0.13)], SEAT, 22)
box(fit, 6.06, 6.95, 0.74, 0.86, 10.15, 11.85, CONSOLE, 0.03, 2)          # folding bench with two cushions
for z0 in (10.2, 11.02):
    soft(fit, slab(6.10, 6.92, 0.86, 0.97, z0, z0 + 0.78, 0.02), SEAT, 2)
    soft(fit, slab(6.05, 6.20, 1.0, 1.75, z0, z0 + 0.78, 0.0), SEAT, 2)
for z in (10.25, 11.75):
    tube(fit, [(6.9, 0.78, z), (6.9, 0.2, z)], 0.024, SEATMETAL, 6)

# Pilots: bucket seats, one broad panel under the dome, yokes, a centre pedestal.
seat(7.0, 16.85, 1)
seat(11.0, 16.85, 1)
panel = lambda q: Vector((6.15 + 5.7 * q.x, 1.02, 17.45)) + Vector((0, 0.42, 0.34)) * q.y + Vector((0, 0.63, -0.78)) * q.z
box(fit, 0, 1, 0, 1, -0.05, 0.03, CONSOLE, 0, 1, panel)
box(fit, 6.15, 11.85, 0.25, 1.02, 17.62, 17.9, CONSOLE, 0.03, 2)
for k in range(8):
    u = 0.03 + k * 0.121
    box(fit, u, u + 0.095, 0.32, 0.90, 0.02, 0.05, SCREEN if k in (1, 3, 4, 6) else RUBBER, 0, 1, panel)
    for j in range(5):
        box(fit, u + j * 0.019, u + j * 0.019 + 0.012, 0.08, 0.2, 0.02, 0.05, KEYS, 0, 1, panel)
box(fit, 8.3, 9.7, 0.2, 0.92, 16.4, 17.6, CONSOLE, 0.07, 3)
for i in range(6):
    tube(fit, [(8.55 + i * 0.18, 0.9, 16.9), (8.55 + i * 0.18, 1.08, 16.98)], 0.014, METAL, 6)
    lathe(fit, (8.55 + i * 0.18, 1.08, 16.98), "y", ball(0.04, -90, 90, 8), TRIM if i % 2 else KEYS, 10)
for x in (7.0, 11.0):
    tube(fit, [(x, 0.95, 17.62), (x, 1.08, 17.42)], 0.03, METAL, 8)
    tube(fit, [(x - 0.2, 1.24, 17.36), (x - 0.18, 1.08, 17.40), (x, 1.04, 17.42), (x + 0.18, 1.08, 17.40), (x + 0.2, 1.24, 17.36)], 0.022, RUBBER, 8)

# Doorway: a heavy frame, a striped sill, a ramp; two pressure doors, each with a wheel.
for z0, z1 in ((11.80, 12.02), (15.98, 16.20)):
    box(fit, 11.86, 12.46, 0.10, 2.40, z0, z1, METAL, 0.06, 3)
box(fit, 11.86, 12.46, 2.18, 2.40, 11.80, 16.20, METAL, 0.06, 3)
for k in range(16):
    box(fit, 11.90, 12.42, 0.12, 0.215, 12.02 + k * 0.2475, 12.02 + (k + 1) * 0.2475, TRIM if k % 2 else RUBBER, 0, 1)
ramp = lambda q: Vector((12.40 + q.x * 1.15, 0.20 - q.x * 0.19 + q.y, q.z))
box(fit, 0, 1, -0.05, 0.0, 12.25, 15.75, METAL, 0, 1, ramp)
for k in range(9):
    box(fit, 0.06 + k * 0.105, 0.09 + k * 0.105, 0.0, 0.018, 12.35, 15.65, RUBBER, 0, 1, ramp)
for i, d in enumerate(doors):
    z0, z1 = (12.0, 14.0) if i == 0 else (14.0, 16.0)
    zm = (z0 + z1) / 2
    box(d, 12.03, 12.15, 0.21, 2.19, z0, z1, PAINT, 0.02, 2)
    for x0, x1 in ((12.0, 12.04), (12.14, 12.18)):
        box(d, x0, x1, 0.30, 2.10, z0 + 0.14, z1 - 0.14, PANEL, 0.10, 4)
    for x, s in ((12.18, 1), (12.0, -1)):
        lathe(d, (x, 1.25, zm), "x", [(0.10, 0), (0.10, s * 0.05), (0, s * 0.05)], METAL, 14)
        tube(d, [(x + s * 0.09, 1.25 + 0.3 * math.cos(a), zm + 0.3 * math.sin(a)) for a in [k * math.tau / 28 for k in range(29)]], 0.022, TRIM, 6)
        for a in (0.0, 2.094, 4.189):
            tube(d, [(x + s * 0.05, 1.25, zm), (x + s * 0.09, 1.25 + 0.3 * math.cos(a), zm + 0.3 * math.sin(a))], 0.014, METAL, 6)
    e = z1 - 0.03 if i == 0 else z0 + 0.03
    box(d, 12.02, 12.16, 0.21, 2.19, e - 0.03, e + 0.03, RUBBER, 0.01, 2)

# Ballast tanks along the sides, where the rules let nobody stand: to port beside the whole cabin and the pilots, to
# starboard up to the door.
def tank(x, z0, z1):
    r = 1.0
    prof = [(0, 0.0), (r * 0.55, 0.06), (r * 0.88, 0.32), (r, 0.75)] + [(r, 0.75), (r, z1 - z0 - 0.75), (r * 0.88, z1 - z0 - 0.32), (r * 0.55, z1 - z0 - 0.06), (0, z1 - z0)]
    lathe(fit, (x, 1.08, z0), "z", prof, [KEEL, PAINT, PAINT, PAINT, PAINT, PAINT, PAINT, KEEL], 36)
    for z in (z0 + 1.0, z1 - 1.0):
        lathe(fit, (x, 1.08, z), "z", [(r + 0.005, -0.16), (r + 0.03, -0.14), (r + 0.03, 0.14), (r + 0.005, 0.16)], [TRIM, TRIM, TRIM], 36)
    for z in [z0 + 2.0 + 2.0 * k for k in range(int((z1 - z0 - 3.0) / 2.0))]:
        lathe(fit, (x, 1.08, z), "z", [(r + 0.004, -0.05), (r + 0.045, -0.04), (r + 0.045, 0.04), (r + 0.004, 0.05)], METAL, 36)
        box(fit, min(x, C + (x - C) * 0.72), max(x, C + (x - C) * 0.72), 0.9, 1.3, z - 0.12, z + 0.12, METAL, 0.03, 2)   # saddle to the hull
    lathe(fit, (x, 2.08, (z0 + z1) / 2), "y", [(0.22, 0.0), (0.22, 0.06), (0.16, 0.09), (0, 0.10)], METAL, 16)


tank(5.0, 4.05, 17.95)
tank(13.0, 4.05, 11.95)


# What one can stand on outside: a block with its top where the rules have the feet (0.2 less: units stand 0.2 up).
def stand(tx, ty, top, mat=PANEL, lid=DECK):
    x0, z0 = tx * 2.0, ty * 2.0
    box(fit, x0 + 0.08, x0 + 1.92, 0.0, top - 0.04, z0 + 0.08, z0 + 1.92, mat, 0.05, 3)
    box(fit, x0 + 0.14, x0 + 1.86, top - 0.05, top, z0 + 0.14, z0 + 1.86, lid, 0.012, 1)
    for k in range(3):
        box(fit, x0 + 0.3 + k * 0.5, x0 + 0.62 + k * 0.5, top * 0.35, top * 0.35 + 0.06, z0 + 0.065, z0 + 0.085, RUBBER, 0, 1)


DECKS = [(7, y, 1.0) for y in (2, 3, 4)] + [(8, y, 0.6) for y in (2, 3, 4)] + [(1, y, 1.0) for y in (1, 2, 3)] + [(0, 1, 0.4), (0, 2, 0.6), (0, 3, 0.6), (6, 1, 1.8)]
for tx, ty, feet in DECKS:
    stand(tx, ty, feet, TRIM if (tx, ty) in ((8, 2), (0, 1), (6, 1)) else PANEL)
for x in (14.0, 16.0):   # the work deck hangs on the starboard tank
    tube(fit, [(13.6, 0.55, 5.0 + (x - 14.0)), (14.2, 0.45, 5.0 + (x - 14.0))], 0.06, METAL, 8)
    tube(fit, [(4.4, 0.55, 3.0 + (x - 14.0)), (3.8, 0.45, 3.0 + (x - 14.0))], 0.06, METAL, 8)

# Bow: the boarding ramp between two shoulders. The rules: feet at 0.9, 1.4 and 2.4 on the three tiles going up.
def ramp_y(z):
    pts = ((24.0, 0.3), (23.5, 0.8), (22.3, 0.8), (21.6, 2.0), (20.4, 2.0), (19.6, 2.4), (18.0, 2.4))  # a landing on each tile
    for (z1, y1), (z0, y0) in zip(pts, pts[1:]):
        if z >= z0:
            return y0 + (y1 - y0) * (z - z0) / (z1 - z0)
    return 2.4


STEPS = 32
for k in range(STEPS):
    z0 = 18.05 + k * (5.9 / STEPS)
    z1 = z0 + 5.9 / STEPS
    top = ramp_y((z0 + z1) / 2)
    box(fit, 8.06, 9.94, 0.02, top - 0.03, z0, z1 + 0.01, PANEL, 0, 1)
    box(fit, 8.08, 9.92, top - 0.035, top, z0 + 0.012, z1 - 0.012, DECK, 0.008, 1)
    box(fit, 8.08, 9.92, top - 0.03, top + 0.004, z1 - 0.07, z1 - 0.012, TRIM if k % 2 else RUBBER, 0, 1)
for s in (-1, 1):
    x = C + s * 1.02
    rail = [(x, ramp_y(z) + 0.95, z) for z in (18.3, 19.0, 21.0, 23.0, 23.9)]
    tube(fit, rail + [(x, 0.3, 24.0)], 0.035, TRIM, 8)
    for q in rail[1:-1]:
        tube(fit, [(q[0], 0.1, q[2]), q], 0.028, METAL, 8)
    # the shoulders: a closed coaming beside the ramp, so nobody takes them for a way
    for k in range(STEPS):
        z0 = 18.05 + k * (5.9 / STEPS)
        z1 = z0 + 5.9 / STEPS
        top = ramp_y((z0 + z1) / 2) + 0.38
        a, b = sorted((C + s * 1.06, C + s * 1.3))
        box(fit, a, b, 0.05, top, z0 - 0.01, z1 + 0.01, PAINT, 0, 1)
    lathe(fit, (C + s * 2.0, 0.62, 23.72), "z", [(0, 0.12), (0.15, 0.11), (0.19, 0.02), (0.18, -0.3), (0, -0.34)], [LAMP, METAL, METAL, METAL], 18)
    lathe(fit, (C + s * 2.0, 1.02, 21.9), "z", [(0, 0.12), (0.15, 0.11), (0.19, 0.02), (0.18, -0.3), (0, -0.34)], [LAMP, METAL, METAL, METAL], 18)
    tube(fit, [(C + s * 2.2, 0.06, 3.0), (C + s * 2.2, 0.05, 18.0), (C + s * 1.9, 0.10, 21.5)], 0.10, KEEL, 8)  # keel runners
# Stern: an escape hatch between two grilles.
lathe(fit, (C, 1.40, 2.25), "z", [(0.62, 0.05), (0.62, -0.06), (0.54, -0.10), (0.50, -0.07), (0.2, -0.12), (0, -0.12)], [METAL, METAL, RUBBER, PAINT, PAINT], 32)
tube(fit, [(C + 0.2 * math.cos(a), 1.40 + 0.2 * math.sin(a), 2.07) for a in [k * math.tau / 20 for k in range(21)]], 0.018, TRIM, 6)
for s in (-1, 1):
    for k in range(6):
        box(fit, C + s * 1.45 - 0.34, C + s * 1.45 + 0.34, 1.05 + k * 0.11, 1.10 + k * 0.11, 2.16, 2.29, RUBBER, 0.01, 1)
    lathe(fit, (C + s * 1.9, 1.85, 2.27), "z", [(0, -0.07), (0.07, -0.06), (0.09, 0.0), (0, 0.03)], [LAMP, METAL, METAL], 14)

# Roof: one big hatch, two skylights, handrails, a sail with a sonar ball.
ROOF_Y = 2.62
lathe(fit_roof, (C, ROOF_Y - 0.03, 12.6), "y", [(0.90, 0.0), (0.90, 0.045), (0.82, 0.06), (0.76, 0.06), (0.72, 0.045), (0.62, 0.05), (0.3, 0.07), (0, 0.075)],
      [METAL, METAL, METAL, RUBBER, TRIM, TRIM, TRIM], 40)
box(fit_roof, 8.08, 9.92, 2.36, ROOF_Y + 0.0, 18.0, 18.45, DECK, 0.01, 1)   # the last step of the bow ramp
for s in (-1, 1):
    x = C + s * 1.75
    box(fit_roof, x - 0.36, x + 0.36, ROOF_Y - 0.10, ROOF_Y + 0.0, 9.3, 16.2, METAL, 0.03, 2)
    for k in range(3):
        box(fit_roof, x - 0.27, x + 0.27, ROOF_Y - 0.06, ROOF_Y + 0.012, 9.45 + k * 2.25, 11.55 + k * 2.25, GLASS, 0.02, 2)
sail = bmesh.new()
loops = []
for y, w, zf, zr in ((2.50, 0.93, 7.9, 4.05), (2.80, 0.80, 7.75, 4.1), (3.40, 0.62, 7.35, 4.35), (3.80, 0.50, 7.05, 4.55), (3.92, 0.30, 6.8, 4.75)):
    loop = []
    for k in range(12):   # a drop: round in front, drawn out behind
        a = k * math.tau / 12
        z = (zf + zr) / 2 + (zf - zr) / 2 * math.cos(a)
        loop.append(sail.verts.new(B(C + w * math.sin(a) * (0.55 + 0.45 * (z - zr) / (zf - zr)) ** 0.6, y, z)))
    loops.append(loop)
for a, b in zip(loops, loops[1:]):
    for k in range(12):
        sail.faces.new((a[k], a[(k + 1) % 12], b[(k + 1) % 12], b[k]))
t = loops[-1]
for k in range(5):
    q = [t[k], t[k + 1], t[(11 - k) % 12], t[(12 - k) % 12]]
    q = [v for i, v in enumerate(q) if v not in q[:i]]
    sail.faces.new(q)
sail.faces.new(list(reversed(loops[0])))
bmesh.ops.recalc_face_normals(sail, faces=sail.faces)
sail = obj_from(sail, "sail")
sail.modifiers.new("s", "SUBSURF").levels = 3
apply_mods(sail)
SAIL = copy_of(sail, "sail_pristine")
SAIL.data.shade_smooth()
KEEP, hull = PRISTINE, body
PRISTINE, body = SAIL, sail
recess([([(C + 3, 3.10, 3), (C + 3, 3.10, 9), (C + 3, 3.32, 9), (C + 3, 3.32, 3)], SIDE, 0, 6)], 0.004, TRIM, TRIM, mirror=False)
sail, body, PRISTINE = body, hull, KEEP
lathe(fit_roof, (C, 3.85, 6.6), "y", [(0.10, 0.0), (0.08, 0.34), (0.12, 0.36), (0.12, 0.40)], METAL, 14)
lathe(fit_roof, (C, 4.57, 6.6), "y", ball(0.42, -62, 90, 16), PAINT, 28)
lathe(fit_roof, (C, 4.57, 6.6), "y", [(0.425, -0.03), (0.44, 0.0), (0.425, 0.03)], [TRIM, TRIM], 28)
tube(fit_roof, [(C, 3.85, 5.2), (C, 5.15, 5.2)], 0.05, METAL, 8, 0.035)
lathe(fit_roof, (C, 5.15, 5.2), "y", [(0.05, 0), (0.07, 0.03), (0.07, 0.10), (0, 0.13)], LAMP, 12)
tube(fit_roof, [(C + 0.14, 3.8, 5.6), (C + 0.14, 4.75, 5.6)], 0.016, METAL, 6, 0.008)


# ---------------------------------------------------------------- putting it together
def merge(base, fittings, name):
    bm = bmesh.new()
    for o in base:
        bm.from_mesh(o.data)
    me = bpy.data.meshes.new("f")
    fittings.to_mesh(me)
    bm.from_mesh(me)
    o = obj_from(bm, name)
    o.data.shade_smooth()
    o.data.set_sharp_from_angle(angle=math.radians(32))
    return o


parts = [merge([body], fit, "HULL"), merge([roof, sail], fit_roof, "ROOF"), merge([], doors[0], "DOOR_A"), merge([], doors[1], "DOOR_B")]
for o in (body, roof, sail):
    bpy.data.objects.remove(o)
for o in (PRISTINE, SAIL):
    o.hide_render = True


def smooth_source(o):
    me = o.data
    return BVHTree.FromPolygons([v.co.copy() for v in me.vertices], [tuple(p.vertices) for p in me.polygons]), me


def skin_normal(src, co, flat):
    """The normal of the uncut skin, so that cutting leaves no marks in the shading."""
    for tree, me in src:
        hit = tree.find_nearest(co, 0.12)
        if hit[0] is None:
            continue
        n = Vector()
        for v in me.polygons[hit[2]].vertices:
            n += me.vertices[v].normal / max(1e-5, (me.vertices[v].co - hit[0]).length)
        n.normalize()
        if n.dot(flat) > 0.94:
            return n
    return None


RAYS = []
for k in range(40):
    u, a = (k + 0.5) / 40, k * 2.399963
    RAYS.append((math.sqrt(u) * math.cos(a), math.sqrt(u) * math.sin(a), math.sqrt(1 - u)))


def occlusion(tree, co, n):
    t = n.orthogonal().normalized()
    b = n.cross(t)
    open_ = 0.0
    start = co + n * 0.012
    for x, y, z in RAYS:
        d = t * x + b * y + n * z
        hit = tree.ray_cast(start, d, 2.2)
        open_ += (1.0 if d.z > -0.2 or start.z > 1.0 else 0.55) if hit[0] is None else min(1.0, hit[3] / 2.2) ** 0.8
    return open_ / len(RAYS)


src = [smooth_source(PRISTINE), smooth_source(SAIL)]
blob = b"".join(struct.pack("<5f", *LOOK[i]) for i in range(16))
for idx, o in enumerate(parts):
    me = o.data
    me.calc_loop_triangles()
    tree = BVHTree.FromPolygons([v.co.copy() for v in me.vertices], [tuple(p.vertices) for p in me.polygons])
    corner = me.corner_normals
    table, pos, nrm, col, ind = {}, [], [], [], []
    ao_cache, normal_cache = {}, {}
    for t in me.loop_triangles:
        poly = me.polygons[t.polygon_index]
        mat = poly.material_index
        if t.area < 1e-9:
            continue
        tri = []
        for l in t.loops:
            vi = me.loops[l].vertex_index
            n = corner[l].vector
            if idx < 2 and mat in (PAINT, PANEL, KEEL, TRIM, GLASS):
                key = (vi, round(poly.normal.x, 1), round(poly.normal.y, 1), round(poly.normal.z, 1))
                if key not in normal_cache:
                    normal_cache[key] = skin_normal(src, me.vertices[vi].co, poly.normal)
                n = normal_cache[key] or n
            k = (vi, mat, round(n.x, 2), round(n.y, 2), round(n.z, 2))
            if k not in table:
                co = me.vertices[vi].co
                a = (vi, round(n.x, 1), round(n.y, 1), round(n.z, 1))
                if a not in ao_cache:
                    ao_cache[a] = occlusion(tree, co, n)
                table[k] = len(pos)
                pos.append(tuple(G(co)))
                nrm.append(tuple(G(n)))
                col.append((mat, int(max(0, min(255, 255 * min(1.0, ao_cache[a] * 1.12)))), 0, 255))
            tri.append(table[k])
        if len(set(tri)) == 3:
            ind += [tri[0], tri[2], tri[1]]  # Godot's front faces run clockwise
    P = [c for p in pos for c in p]
    print("PART", o.name, "tris", len(ind) // 3, "verts", len(pos), "bounds", [round(min(p[i] for p in pos), 2) for i in range(3)], [round(max(p[i] for p in pos), 2) for i in range(3)])
    blob += struct.pack("<II", len(pos), len(ind)) + struct.pack("<%df" % len(P), *P)
    blob += struct.pack("<%df" % len(P), *[c for n in nrm for c in n]) + bytes(c for q in col for c in q) + struct.pack("<%dI" % len(ind), *ind)
# How thick are the walls? The cabin must not break through the skin.
tree = src[0][0]
thin = min((tree.find_nearest(B(x, y, z))[3], (x, y, z)) for x in (6.0, 12.0) for y in (0.2, 0.8, 1.4, 2.0, 2.38) for z in [4.0 + 0.5 * k for k in range(29)])
print("WALL at its thinnest %.3f at %s" % thin)
with open(ARGS[0], "wb") as f:
    f.write(b"TRM1" + struct.pack("<I", len(blob)) + zlib.compress(blob, 9))
print("WROTE", ARGS[0], len(blob))

# ---------------------------------------------------------------- pictures
if len(ARGS) > 1:
    for i, m in enumerate(MATS):
        m.use_nodes = True
        b = m.node_tree.nodes["Principled BSDF"]
        r, g, bl, ro, me_ = LOOK[i]
        b.inputs["Base Color"].default_value = (r, g, bl, 1)
        b.inputs["Roughness"].default_value = ro
        b.inputs["Metallic"].default_value = me_
        if i in (SCREEN, KEYS, LAMP):
            b.inputs["Emission Color"].default_value = (r, g, bl, 1)
            b.inputs["Emission Strength"].default_value = {SCREEN: 2.5, KEYS: 0.6, LAMP: 9.0}[i]
        elif i in (PAINT, KEEL, PANEL, TRIM):
            nt = m.node_tree
            noise = nt.nodes.new("ShaderNodeTexNoise")
            noise.inputs["Scale"].default_value = 1.6
            noise.inputs["Detail"].default_value = 8
            mix = nt.nodes.new("ShaderNodeMixRGB")
            mix.inputs[1].default_value = (r * 0.74, g * 0.76, bl * 0.76, 1)
            mix.inputs[2].default_value = (r * 1.10, g * 1.10, bl * 1.08, 1)
            nt.links.new(noise.outputs["Fac"], mix.inputs[0])
            nt.links.new(mix.outputs[0], b.inputs["Base Color"])
    sc = bpy.context.scene
    sand = bpy.data.materials.new("sand")
    sand.use_nodes = True
    nt = sand.node_tree
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 60
    noise.inputs["Detail"].default_value = 10
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.35
    nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    bs = nt.nodes["Principled BSDF"]
    nt.links.new(bump.outputs["Normal"], bs.inputs["Normal"])
    bs.inputs["Base Color"].default_value = (0.20, 0.30, 0.28, 1)
    bs.inputs["Roughness"].default_value = 0.95
    bpy.ops.mesh.primitive_plane_add(size=300, location=(9, -13, 0.0))
    bpy.context.object.data.materials.append(sand)
    w = bpy.data.worlds.new("w")
    sc.world = w
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = (0.03, 0.10, 0.15, 1)
    w.node_tree.nodes["Background"].inputs[1].default_value = 1.6
    for loc, e, size, c in (((22, -34, 20), 5200, 9, (0.85, 0.97, 1.0)), ((-12, -16, 14), 1800, 10, (0.45, 0.75, 1.0)), ((14, 12, 12), 2200, 8, (0.6, 0.9, 1.0))):
        l = bpy.data.lights.new("l", "AREA")
        l.energy, l.size, l.color = e, size, c
        lo = bpy.data.objects.new("l", l)
        sc.collection.objects.link(lo)
        lo.location = loc
        lo.rotation_euler = (Vector((9, -13, 1)) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    sc.collection.objects.link(cam)
    sc.camera = cam
    sc.render.engine = "CYCLES"
    sc.cycles.samples = 48
    sc.cycles.use_denoising = True
    sc.render.resolution_x, sc.render.resolution_y = 1280, 720
    for name, at, to, lens, show_roof in (("bow", (22.5, 7.0, 35.0), (9.3, 1.0, 13.5), 42, True), ("side", (33, 6.5, 17), (9.5, 1.2, 12.5), 42, True), ("stern", (-6, 7.2, -9), (9, 1.4, 10), 38, True),
                                          ("open", (21, 15.5, 29), (9, 0.2, 12), 40, False), ("cabin", (11.7, 4.9, 15.6), (7.2, 0.7, 8.2), 26, False), ("cockpit", (12.5, 5.2, 13.2), (8.6, 0.8, 17.4), 30, False)):
        cam.location = B(*at)
        cam.rotation_euler = (B(*to) - B(*at)).to_track_quat("-Z", "Y").to_euler()
        cam.data.lens = lens
        parts[1].hide_render = not show_roof
        sc.render.filepath = ARGS[1] + "_" + name + ".png"
        bpy.ops.render.render(write_still=True)
print("DONE")
