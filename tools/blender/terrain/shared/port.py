"""Shared by every piece of the port terror site (tile sets PORT01 and PORT02): the port's colours as named materials,
and builders for the families of parts it is made of, so that pieces modelled by different hands meet exactly where
they join (the same wall thickness, brick courses, quay bands, rails and colours). Not a part itself: it lives
outside models/, and each piece loads it under the module name "port_shared":

    import importlib.util, os
    _spec = importlib.util.spec_from_file_location("port_shared", os.path.join(
        os.path.dirname(os.path.abspath(__file__)), "..", "..", "shared", "port.py"))
    port = importlib.util.module_from_spec(_spec)
    _spec.loader.exec_module(port)

    def build(k):
        port.materials(k)
        port.brick_wall(k, "west")

Coordinates are the kit's: e east, s south (0..1 across the tile), u up in levels (one level = 1). The port lies under
the sea, so its colours are the game's: blue concrete, pale teal steel, cream lattice, rose brick, brown crates.

Walls are built in their own terms by Wall(side): f along the wall from the tile's north-west corner (a west wall
runs south, f = s; a north wall runs east, f = e), d into the tile from its edge (a west wall's d = e, a north
wall's d = s), u up. The same call with "west" or "north" gives the two twins, mirror images in the game's view.
Every wall spans f 0..1 and d 0..its thickness in full, so where a west and a north wall meet in a corner both fill
the corner square, and a wall runs on into the next tile's wall without a gap. Walls stand 1 level high.

A floor's top lies at u = 0 (a thin slab under it, down to u = -0.04): the engine lifts a flat part (voxels in its
bottom layer only) onto its level's floor layer. Parts the game makes taller (a quay block, a slope) are not lifted:
model them from u = 0 up as they stand.
"""
import math, random
import bmesh
from mathutils import Vector, Matrix

# --- measures, the same for every piece -------------------------------------------------------------------------------
WALL_T = 0.125      # brick walls, steel walls and their doors, fences, the sliding doors: 2 picture pixels thick
PANEL_T = 0.22      # the pale teal panel walls with pilasters (PORT02_13..18)
SHEET_T = 0.03      # corrugated sheet walls, glass doors and glass walls (PORT02_20..29): a skin on light framing
FLOOR_T = 0.04      # a floor slab's thickness under u = 0
COURSE = 1.0 / 8.0  # a brick course: 8 to a level
BRICK = 0.25        # a brick's length along the wall: 4 to a tile, laid in running bond (every other course by half)
JOINT_F, JOINT_U = 0.034, 0.042  # mortar joints: along the wall (tiles), up (levels)
QUAY_COURSE = 0.5   # a quay block is laid in half-level courses...
QUAY_BAND = (0.06, 0.25)  # ...each with a band of pale rough stone this high above its foot
QUAY_CAP = 0.14     # the lighter coping lip at a quay block's top, this deep
RAIL_R = 0.018      # handrails, fence rails: radius in tiles


def materials(k):
    """The port's palette, from the original's own colours (sRGB): use these names, never a colour of one's own for
    something these cover, so that neighbouring pieces match."""
    m = k.material
    # quay walls and paving: blue concrete, a pale rough stone band in each course
    m("quay", (30, 120, 170), 0.05, 0.7)          # 1e78aa: the concrete's face and top
    m("quay_cap", (38, 140, 178), 0.05, 0.65)     # 268cb2: the coping lip, the lit upper edge
    m("quay_edge", (98, 139, 161), 0.05, 0.6)     # 628ba1: arrises, a slab's lit lip
    m("quay_dark", (15, 80, 155), 0.05, 0.75)     # 0f509b: joints, shaded courses
    m("quay_deep", (8, 60, 147), 0.05, 0.8)       # 083c93: seabed concrete, a crater's floor
    m("quay_abyss", (0, 40, 139), 0.0, 0.85)      # 00288b: the darkest seabed
    m("quay_joint", (23, 100, 162), 0.05, 0.75)   # 1764a2: a joint between slabs
    m("band", (226, 232, 196), 0.0, 0.7)          # c3cfb3: the band's pale stones
    m("band_mid", (178, 204, 190), 0.0, 0.75)      # 8fb7b3
    m("band_teal", (79, 163, 171), 0.0, 0.8)      # 4fa3ab
    m("weed", (77, 137, 100), 0.0, 0.7)           # 4d8964: weed on a sea wall's foot
    m("weed_light", (99, 163, 99), 0.0, 0.7)
    m("weed_dark", (56, 112, 101), 0.0, 0.75)
    m("paint_yellow", (146, 152, 0), 0.0, 0.6)    # road markings, worn
    m("tarmac", (71, 67, 87), 0.0, 0.85)          # 474357: the grey-violet roadway
    m("tarmac_light", (89, 74, 74), 0.0, 0.85)
    m("rail_steel", (69, 86, 91), 0.6, 0.45)
    # the port's steelwork: pale blue-grey plate, cyan trim
    m("steel_pale", (165, 186, 197), 0.45, 0.4)   # a5bac5: stair treads, lit tops
    m("steel", (127, 161, 178), 0.45, 0.42)       # 7fa1b2
    m("steel_mid", (108, 149, 169), 0.45, 0.45)   # 6c95a9
    m("steel_dark", (88, 130, 153), 0.45, 0.48)   # 588299
    m("steel_deep", (79, 120, 146), 0.45, 0.5)    # 4f7892
    m("trim", (52, 177, 208), 0.3, 0.35)          # 34b1d0: the cyan edging on walls, doors and machines
    m("trim_light", (87, 211, 231), 0.3, 0.3)     # 57d3e7
    m("lamp", (119, 219, 239), 0.0, 0.3, 0.8)     # 77dbef: a lit lamp or light strip
    # the cream lattice of the cranes and gantries, its teal shading
    m("cream", (195, 207, 179), 0.25, 0.45)       # c3cfb3
    m("cream_light", (239, 239, 187), 0.25, 0.4)  # efefbb
    m("mint", (143, 183, 179), 0.3, 0.45)         # 8fb7b3
    m("teal", (69, 149, 163), 0.3, 0.45)          # 4595a3
    m("teal_dark", (50, 120, 146), 0.3, 0.5)      # 327892
    m("navy", (30, 88, 143), 0.3, 0.5)            # 1e588f
    # yellow plant: skips, diggers, hazard stripes
    m("yellow", (211, 207, 71), 0.2, 0.45)        # d3cf47
    m("yellow_bright", (239, 235, 35), 0.2, 0.4)  # efeb23
    m("yellow_dirty", (163, 155, 103), 0.2, 0.6)  # a39b67
    m("hazard_black", (24, 26, 34), 0.2, 0.5)
    # rusty drums
    m("rust", (163, 123, 127), 0.4, 0.6)          # a37b7f
    m("rust_brown", (119, 99, 87), 0.4, 0.65)     # 776357
    m("rust_orange", (135, 111, 67), 0.4, 0.6)    # 876f43
    m("rust_dark", (99, 91, 91), 0.4, 0.7)
    # the warehouses: rose brick, pale teal panels, blue corrugated sheet and glass
    m("brick", (200, 136, 128), 0.0, 0.75)         # b37b77
    m("brick_mauve", (166, 128, 138), 0.0, 0.75)   # 93747d
    m("brick_light", (222, 152, 124), 0.0, 0.75)   # cd8d73
    m("mortar", (63, 51, 51), 0.0, 0.9)           # 3f3333
    m("brick_cap", (79, 59, 51), 0.0, 0.85)       # 4f3b33: the wall's top
    m("panel", (79, 163, 171), 0.2, 0.5)          # 4fa3ab: teal wall panels
    m("panel_light", (143, 183, 179), 0.2, 0.45)  # 8fb7b3: pilasters, frames
    m("panel_dark", (60, 134, 154), 0.2, 0.55)    # 3c869a
    m("sheet", (45, 158, 193), 0.35, 0.45)        # 2d9ec1: corrugated sheet
    m("sheet_dark", (23, 100, 162), 0.35, 0.5)    # 1764a2
    m("sheet_light", (59, 195, 223), 0.35, 0.4)   # 3bc3df: roofing, lit ribs
    m("glass", (60, 170, 215), 0.1, 0.12)         # a glass door or wall: blue, a little see-through in look only
    m("glass_dark", (20, 90, 170), 0.1, 0.15)
    # wood: crates, planking
    m("wood", (156, 104, 50), 0.0, 0.65)            # 83572b
    m("wood_light", (184, 126, 44), 0.0, 0.6)    # 976723: crate frames, plank tops
    m("wood_dark", (95, 67, 51), 0.0, 0.75)       # 5f4333: slats in shade, crate insides
    m("wood_grey", (146, 122, 106), 0.0, 0.7)      # 776357: weathered slats
    m("wood_deep", (79, 59, 51), 0.0, 0.8)        # 4f3b33: dark planking
    # offices
    m("carpet", (83, 86, 116), 0.0, 0.9)          # 535674
    m("office", (52, 177, 208), 0.15, 0.4)        # furniture's cyan
    m("office_light", (135, 220, 235), 0.15, 0.35)
    m("label", (80, 170, 190), 0.1, 0.4)          # a crate's stencilled tin label
    m("black", (14, 14, 18), 0.0, 0.5)


# --- shapes ---------------------------------------------------------------------------------------------------------

def boxes(k, bxs, mat, bevel=0.0, name="boxes"):
    """Many boxes as one object (fewer parts to export): bxs [(e0, s0, u0, e1, s1, u1), ...]."""
    if not bxs:
        return None
    bm = bmesh.new()
    smallest = 9.0
    for e0, s0, u0, e1, s1, u1 in bxs:
        lo, hi = k.to3(e0, s0, u0), k.to3(e1, s1, u1)
        r = bmesh.ops.create_cube(bm, size=1.0)
        for v in r["verts"]:
            v.co = Vector((lo.x + (v.co.x + 0.5) * (hi.x - lo.x), lo.y + (v.co.y + 0.5) * (hi.y - lo.y),
                           lo.z + (v.co.z + 0.5) * (hi.z - lo.z)))
        smallest = min(smallest, abs(hi.x - lo.x), abs(hi.y - lo.y), abs(hi.z - lo.z))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bevel = min(bevel, 0.45 * smallest)
    return k._obj(name, bm, mat, bevel >= 0.004, bevel, 2)


def chunk(k, e, s, u, size, mat, seed, squash=0.7, name="chunk"):
    """A broken lump (rubble, a fallen brick, a stone in a band): a box knocked about, turned at random, size tiles."""
    rnd = random.Random(seed)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    sx, sy, sz = (size * 2.0 * rnd.uniform(0.7, 1.3), size * 2.0 * rnd.uniform(0.7, 1.3),
                  size * 2.0 * squash * rnd.uniform(0.7, 1.2))
    for v in bm.verts:
        v.co = Vector((v.co.x * sx * rnd.uniform(0.75, 1.15), v.co.y * sy * rnd.uniform(0.75, 1.15),
                       v.co.z * sz * rnd.uniform(0.75, 1.15)))
    rot = Matrix.Rotation(rnd.uniform(0, math.pi), 4, "Z") @ Matrix.Rotation(rnd.uniform(-0.4, 0.4), 4, "X")
    c = k.to3(e, s, u)
    for v in bm.verts:
        v.co = (rot @ v.co.to_4d()).to_3d() + c
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return k._obj(name, bm, mat, True, min(0.02, size * 0.5), 2)


def rubble(k, e0, s0, e1, s1, u_max, mats, n=14, seed=1, size=(0.03, 0.08), u0=0.0):
    """A heap of broken pieces over the area, highest in its middle (u_max at the centre), of the materials given."""
    rnd = random.Random(seed)
    for i in range(n):
        e, s = rnd.uniform(e0, e1), rnd.uniform(s0, s1)
        fe = 1.0 - abs((e - e0) / max(1e-6, e1 - e0) * 2.0 - 1.0)
        fs = 1.0 - abs((s - s0) / max(1e-6, s1 - s0) * 2.0 - 1.0)
        sz = rnd.uniform(*size)
        u = u0 + (u_max - u0) * min(fe, fs) * rnd.uniform(0.4, 1.0) + sz * 0.5
        chunk(k, e, s, u, sz, mats[i % len(mats)], seed * 1000 + i, name="rubble")


def ragged(seed, base, amp, n=7):
    """A broken top for a wrecked wall: a function f -> u, jagged about base by amp (levels)."""
    rnd = random.Random(seed)
    pts = [(i / n, base + rnd.uniform(-amp, amp)) for i in range(n + 1)]

    def top(f):
        f = min(1.0, max(0.0, f))
        i = min(n - 1, int(f * n))
        (a, ua), (b, ub) = pts[i], pts[i + 1]
        return ua + (ub - ua) * (f - a) / (b - a)
    return top


def cut(rects, holes):
    """Rectangles (f0, f1, u0, u1) with the holes (f0, f1, u0, u1) taken out: openings in a wall."""
    out = list(rects)
    for h0, h1, v0, v1 in holes:
        nxt = []
        for f0, f1, u0, u1 in out:
            if h1 <= f0 or h0 >= f1 or v1 <= u0 or v0 >= u1:
                nxt.append((f0, f1, u0, u1))
                continue
            if h0 > f0:
                nxt.append((f0, h0, u0, u1))
            if h1 < f1:
                nxt.append((h1, f1, u0, u1))
            a, b = max(f0, h0), min(f1, h1)
            if v0 > u0:
                nxt.append((a, b, u0, v0))
            if v1 < u1:
                nxt.append((a, b, v1, u1))
        out = nxt
    return [r for r in out if r[1] - r[0] > 1e-4 and r[3] - r[2] > 1e-4]


class Wall:
    """A west or a north wall in its own terms (see the top of this file): f along, d in, u up."""

    def __init__(self, k, side):
        assert side in ("west", "north")
        self.k, self.side = k, side

    def p(self, f, d, u=0.0):
        """The tile point (e, s, u) of a wall point."""
        return (d, f, u) if self.side == "west" else (f, d, u)

    def bx(self, f0, f1, d0, d1, u0, u1):
        (e0, s0, _), (e1, s1, _) = self.p(f0, d0), self.p(f1, d1)
        return (min(e0, e1), min(s0, s1), u0, max(e0, e1), max(s0, s1), u1)

    def box(self, f0, f1, d0, d1, u0, u1, mat, bevel=0.01, name="wall"):
        b = self.bx(f0, f1, d0, d1, u0, u1)
        return self.k.block(*b, mat, bevel, name)

    def boxes(self, items, mat, bevel=0.0, name="wall"):
        """items [(f0, f1, d0, d1, u0, u1), ...] as one object."""
        return boxes(self.k, [self.bx(*i) for i in items], mat, bevel, name)

    def bar(self, a, b, r, mat, name="bar"):
        """A round bar between wall points a and b, each (f, d, u)."""
        return self.k.bar(self.p(*a), self.p(*b), r, mat, name=name)

    def prism(self, pts, d0, d1, mat, bevel=0.0, name="plate"):
        """A flat plate in the wall's plane: an outline pts [(f, u), ...] standing out from d0 to d1."""
        k = self.k
        bm = bmesh.new()
        lo = [bm.verts.new(k.to3(*self.p(f, d0, u))) for f, u in pts]
        hi = [bm.verts.new(k.to3(*self.p(f, d1, u))) for f, u in pts]
        bm.faces.new(lo)
        bm.faces.new(hi)
        n = len(pts)
        for i in range(n):
            j = (i + 1) % n
            bm.faces.new((lo[i], lo[j], hi[j], hi[i]))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        return k._obj(name, bm, mat, bevel >= 0.004, bevel, 2)

    def swing(self, objs, f_hinge, d_hinge, degrees):
        """Turns a door's leaf (built shut, along the wall) about its hinge's upright line by degrees into the tile
        (toward +d); a leaf hung at f_hinge < 0.5 reaches toward +f from it, else toward -f."""
        sign = 1.0 if self.side == "west" else -1.0
        if f_hinge > 0.5:
            sign = -sign
        e, s, _ = self.p(f_hinge, d_hinge)
        for o in objs:
            self.k.spin(o, sign * degrees, e, s)
        return objs


# --- walls ----------------------------------------------------------------------------------------------------------

def brick_wall(k, side, f0=0.0, f1=1.0, u0=0.0, u1=1.0, holes=(), top=None, seed=0, t=WALL_T, cap=True):
    """A rose brick wall (PORT02_00..05, 08..12, 34, 35): bricks in running bond, 8 courses to a level, 4 bricks to a
    tile, each a block of its own standing a hair proud of the dark mortar on both faces, in three shades; a dark
    coping on its top. holes [(f0, f1, u0, u1)] are openings (a window); top(f) -> u breaks the wall off raggedly
    (see ragged()), the broken courses' bricks stepped and missing. The courses count from u = 0 in every piece so
    that walls stacked or side by side line up."""
    W = Wall(k, side)
    rnd = random.Random(seed * 7919 + 13)
    shades = {"brick": [], "brick_mauve": [], "brick_light": []}
    mortar = []
    i0, i1 = int(math.floor(u0 / COURSE + 1e-6)), int(math.ceil(u1 / COURSE - 1e-6))
    for i in range(i0, i1):
        c0, c1 = max(u0, i * COURSE), min(u1, (i + 1) * COURSE)
        off = 0.0 if i % 2 == 0 else BRICK / 2.0
        j = int(math.floor((f0 + off) / BRICK)) - 1
        while True:
            b0 = j * BRICK - off
            j += 1
            if b0 >= f1:
                break
            b1 = b0 + BRICK
            a0, a1 = max(f0, b0), min(f1, b1)
            if a1 - a0 < 1e-4:
                continue
            for p0, p1, q0, q1 in cut([(a0, a1, c0, c1)], holes):
                if top is not None:
                    h = top((p0 + p1) / 2.0)
                    if h <= q0 + 0.01:
                        continue
                    if h < q1:
                        q1 = h
                        if rnd.random() < 0.35: # a broken course loses some of its bricks
                            continue
                mortar.append((p0 + (0.015 if p0 <= f0 + 1e-6 else 0.0), p1 - (0.015 if p1 >= f1 - 1e-6 else 0.0),
                               0.012, t - 0.012, q0, q1 - (0.012 if q1 >= u1 - 1e-6 else 0.0)))
                g0 = JOINT_F / 2 if abs(p0 - b0) < 1e-6 and p0 > f0 + 1e-6 else 0.0
                g1 = JOINT_F / 2 if abs(p1 - b1) < 1e-6 and p1 < f1 - 1e-6 else 0.0
                bu0 = q0 + (JOINT_U / 2 if q0 > u0 + 1e-6 else 0.0)
                bu1 = q1 - JOINT_U / 2
                if bu1 - bu0 < 0.02 or p1 - g1 - p0 - g0 < 0.02:
                    continue
                proud = rnd.uniform(0.0, 0.004)
                r = rnd.random()
                shade = "brick" if r < 0.5 else "brick_mauve" if r < 0.85 else "brick_light"
                shades[shade].append((p0 + g0, p1 - g1, -proud, t + proud, bu0, bu1))
    W.boxes(mortar, "mortar", 0.0, "mortar")
    for mat, items in shades.items():
        W.boxes(items, mat, 0.006, "bricks")
    if cap and top is None:
        spans = cut([(f0, f1, u1 - 0.025, u1)], holes)
        W.boxes([(a, b, -0.004, t + 0.004, v0, v1) for a, b, v0, v1 in spans], "brick_cap", 0.004, "coping")
    return W


def window_frame(k, side, f0, f1, u0, u1, mat="trim", t=WALL_T, bar=0.035, cross=True, glass=None):
    """A window's frame set in a wall's opening (f0..f1, u0..u1), a cross of glazing bars in it; glass the material of
    a pane, or None for an empty (broken) frame."""
    W = Wall(k, side)
    d0, d1 = t * 0.3, t * 0.7
    # the upright bars a hair thicker than the cross ones and between them: no two faces share a plane
    v0, v1, x = u0 + bar * 1.2, u1 - bar * 1.2, 0.004
    items = [(f0, f1, d0, d1, u0, v0), (f0, f1, d0, d1, v1, u1),
             (f0, f0 + bar, d0 - x, d1 + x, v0, v1), (f1 - bar, f1, d0 - x, d1 + x, v0, v1)]
    if cross:
        fm, um = (f0 + f1) / 2, (u0 + u1) / 2
        items += [(fm - bar / 2, fm + bar / 2, d0 - x, d1 + x, v0, v1),
                  (f0 + bar, fm - bar / 2, d0, d1, um - bar * 0.6, um + bar * 0.6),
                  (fm + bar / 2, f1 - bar, d0, d1, um - bar * 0.6, um + bar * 0.6)]
    W.boxes(items, mat, 0.006, "frame")
    W.boxes([(f0, f1, 0.0, t, u0 - 0.03, u0)], "brick_cap", 0.004, "sill")
    if glass:
        W.box(f0, f1, t * 0.48, t * 0.52, u0, u1, glass, 0.0, "pane")
    return W


def panel_wall(k, side, t=WALL_T, mat="steel_mid", rib_mat="steel", trim="trim", ribs=(0.25, 0.5, 0.75), rib_w=0.05,
               holes=(), top=None, seed=0, u1=1.0):
    """A plated wall: a slab t thick, raised ribs up both faces at ribs (f), a trim rail along its foot and its top,
    a post at each end. The steel walls (PORT01_52..59: steel_mid, rib steel, trim the cyan) and the teal panel walls
    (PORT02_13..18: t PANEL_T, mat panel, rib_mat panel_light) are this. holes are openings (a doorway), top(f) a
    ragged break as brick_wall's."""
    W = Wall(k, side)
    e = 0.004 # the body and the rails stop this short of the end posts' and an opening's faces: no shared planes
    wide = [(h0 - e, h1 + e, v0, v1) for h0, h1, v0, v1 in holes]
    body = cut([(e, 1.0 - e, 0.0, u1)], holes)
    if top is not None: # a broken wall: the body in narrow upright strips cut off at the ragged line
        strips = []
        for a, b, v0, v1 in body:
            n = max(1, int((b - a) / 0.05))
            for i in range(n):
                p0, p1 = a + (b - a) * i / n, a + (b - a) * (i + 1) / n
                h = min(v1, top((p0 + p1) / 2))
                if h > v0 + 0.01:
                    strips.append((p0, p1, v0, h))
        body = strips
    W.boxes([(a, b, 0.0, t, v0, min(v1, u1 - 0.008)) for a, b, v0, v1 in body], mat, 0.004, "body")
    rib = []
    for fr in tuple(ribs) + (rib_w / 2, 1.0 - rib_w / 2):
        a, b = fr - rib_w / 2, fr + rib_w / 2
        for p0, p1, v0, v1 in cut([(a, b, 0.0, u1)], holes):
            h = v1 if top is None else min(v1, top(fr))
            if h > v0 + 0.01:
                rib.append((p0, p1, -0.012, t + 0.012, v0, h))
    W.boxes(rib, rib_mat, 0.006, "ribs")
    rails = []
    for v0, v1 in ((0.0, 0.05), (u1 - 0.04, u1 - 0.004)):
        for p0, p1, q0, q1 in cut([(rib_w + e, 1.0 - rib_w - e, v0, v1)], wide):
            if top is None or all(top(x) > q1 for x in (p0, (p0 + p1) / 2, p1)):
                rails.append((p0, p1, -0.008, t + 0.008, q0, q1))
    W.boxes(rails, trim, 0.005, "rails")
    return W


def corrugated_wall(k, side, t=SHEET_T, mat="sheet", dark="sheet_dark", pitch=0.0625, holes=(), top=None, u1=1.0):
    """A corrugated sheet wall (PORT02_20..23): the sheet's ribs upright, pitch apart, alternately out and in (lit and
    shaded), on a thin backing; holes and top as brick_wall's."""
    W = Wall(k, side)
    n = int(round(1.0 / pitch))
    lit, shade = [], []
    for i in range(n):
        a, b = i * pitch, (i + 1) * pitch
        for p0, p1, v0, v1 in cut([(a, b, 0.0, u1)], holes):
            h = v1 if top is None else min(v1, top((p0 + p1) / 2))
            if h <= v0 + 0.01:
                continue
            if i % 2 == 0:
                lit.append((p0, p1, 0.0, t, v0, h))
            else:
                shade.append((p0, p1, t * 0.3, t * 0.7, v0, h))
    W.boxes(lit, mat, 0.003, "sheet")
    W.boxes(shade, dark, 0.0, "sheet")
    return W


def fence(k, side, f0=0.0, f1=1.0, u1=1.0, post_mat="cream", mesh_mat="steel", posts=(True, True), top=None,
          pitch=0.0625, seed=0):
    """A chain-link fence (PORT01_46..51): pale posts at its ends, rails at its foot and top, and between them the
    mesh, thin wires crossing on the diagonals pitch apart. top(f) cuts the mesh off raggedly (a torn fence: its wires
    hang down from the break); posts (west/north end, east/south end) which ends have a post."""
    W = Wall(k, side)
    d = WALL_T / 2
    for on, f in zip(posts, (f0 + 0.03, f1 - 0.03)):
        if on:
            W.box(f - 0.025, f + 0.025, d - 0.025, d + 0.025, 0.0, u1, post_mat, 0.006, "post")
    if top is None:
        W.bar((f0, d, u1 - 0.03), (f1, d, u1 - 0.03), RAIL_R * 0.8, mesh_mat, "rail")
    W.bar((f0, d, 0.04), (f1, d, 0.04), RAIL_R * 0.8, mesh_mat, "rail")
    lo, hi = 0.04, u1 - 0.03
    slope = 2.0 / 2.4 # levels a wire rises for each tile along: 45 degrees in the world
    run = (hi - lo) / slope
    m = int((f1 - f0 + run) / pitch) + 2
    for sgn in (1, -1):
        for i in range(-m, m + 1):
            fc = f0 + i * pitch
            pts = []
            for x in range(49):
                t = x / 48.0
                f, u = fc + sgn * run * t, lo + (hi - lo) * t
                inside = f0 + 0.03 <= f <= f1 - 0.03 and (top is None or u <= top(f))
                if inside:
                    pts.append((f, u))
                elif pts:
                    break
            if len(pts) >= 2:
                W.bar((pts[0][0], d, pts[0][1]), (pts[-1][0], d, pts[-1][1]), 0.0045, mesh_mat, "wire")
    return W


def door_leaf(k, side, f0, f1, u0=0.0, u1=0.96, t=WALL_T, mat="steel_mid", frame="trim", panes=0, glass="glass"):
    """A door's leaf, built shut in the wall's line (f0..f1), framed round in frame, with panes glazed windows in its
    upper half; returns its parts, so that an open door's leaf can be turned with Wall.swing()."""
    W = Wall(k, side)
    b = 0.03
    parts = [W.box(f0 + 0.004, f1 - 0.004, t * 0.25, t * 0.75, u0 + 0.004, u1 - 0.004, mat, 0.005, "leaf")]
    parts.append(W.boxes([(f0, f1, t * 0.2, t * 0.8, u0, u0 + b), (f0, f1, t * 0.2, t * 0.8, u1 - b, u1),
                          (f0, f0 + b, t * 0.18, t * 0.82, u0 + b, u1 - b),
                          (f1 - b, f1, t * 0.18, t * 0.82, u0 + b, u1 - b)],
                         frame, 0.004, "leaf_frame"))
    if panes:
        w = (f1 - f0 - 2 * b) / panes
        for i in range(panes):
            a = f0 + b + i * w
            parts.append(W.box(a + 0.02, a + w - 0.02, t * 0.15, t * 0.85, 0.55, u1 - 0.08, glass, 0.003, "pane"))
    return parts


# --- floors ---------------------------------------------------------------------------------------------------------

def slab(k, mat, e0=0.0, s0=0.0, e1=1.0, s1=1.0, top=0.0, bevel=0.004, name="slab"):
    """A floor slab: its top at u = top, FLOOR_T thick under it."""
    return k.block(e0, s0, top - FLOOR_T, e1, s1, top, mat, bevel, name)


def paving(k, cuts_e=(), cuts_s=(), mat="quay", joint="quay_joint", lip="quay_edge", gap=0.022, top=0.0):
    """Concrete paving (PORT01_00, _01, quay tops): slabs parted by sunk joints at the given e and s lines, each slab's
    edges a hair rounded and lit; the tile's own edges are half joints so that neighbouring tiles' joints meet."""
    slab(k, joint, top=top - 0.004, name="bed")
    es = [0.0] + sorted(cuts_e) + [1.0]
    ss = [0.0] + sorted(cuts_s) + [1.0]
    items = []
    for a, b in zip(es, es[1:]):
        for c, d in zip(ss, ss[1:]):
            items.append((a + gap / 2, c + gap / 2, top - FLOOR_T + 0.002, b - gap / 2, d - gap / 2, top))
    boxes(k, items, mat, 0.008, "paving")
    if lip: # the lit arris along each slab's north-west edges
        lips = []
        for a, b in zip(es, es[1:]):
            for c, d in zip(ss, ss[1:]):
                lips += [(a + gap / 2, c + gap / 2, top - 0.006, b - gap / 2, c + gap / 2 + 0.018, top + 0.002),
                         (a + gap / 2, c + gap / 2, top - 0.006, a + gap / 2 + 0.018, d - gap / 2, top + 0.002)]
        boxes(k, lips, lip, 0.003, "lip")


def marking(k, pts, mat="paint_yellow", top=0.0):
    """Paint on a floor: an outline [(e, s), ...] laid on its top (road arrows, stripes, chevrons)."""
    return k.prism(pts, top, top + 0.003, mat, 0.0, "paint")


def seabed(k, seed=1, mats=("quay_deep", "quay_dark", "quay_abyss"), top=0.0, lumps=40):
    """A rough concrete or seabed floor (PORT01_02, _08, crater floors): a dark slab and lumps of grit across it."""
    slab(k, mats[0], top=top - 0.004)
    rnd = random.Random(seed)
    for i in range(lumps):
        chunk(k, rnd.uniform(0.04, 0.96), rnd.uniform(0.04, 0.96), top - 0.004, rnd.uniform(0.012, 0.03),
              mats[i % len(mats)], seed * 100 + i, squash=0.35, name="grit")


def grating(k, pitch=0.125, bar=0.02, mat="steel", frame="steel_dark", top=0.0, diagonal=False):
    """An open floor of steel bars on a frame round the tile's edge (PORT01_36, _60, _61, _72): bars both ways pitch
    apart (or on the diagonals, diagonal=True, as the mesh floor)."""
    items = []
    if not diagonal:
        n = int(round(1.0 / pitch))
        for i in range(1, n):
            c = i * pitch
            items.append((c - bar / 2, 0.0, top - 0.03, c + bar / 2, 1.0, top))
            items.append((0.0, c - bar / 2, top - 0.02, 1.0, c + bar / 2, top - 0.005))
        boxes(k, items, mat, 0.0, "grating")
    else:
        n = int(round(1.0 / pitch))
        for sgn in (1, -1):
            for i in range(-n, 2 * n + 1):
                c = i * pitch # the wire s = c + sgn * e, clipped to the tile
                a, b = (max(0.0, -c), min(1.0, 1.0 - c)) if sgn > 0 else (max(0.0, c - 1.0), min(1.0, c))
                if b - a > 0.02:
                    k.bar((a, c + sgn * a, top - 0.012), (b, c + sgn * b, top - 0.012), bar / 2, mat, 8, "mesh")
    w = 0.035
    boxes(k, [(0.0, 0.0, top - 0.04, 1.0, w, top), (0.0, 1.0 - w, top - 0.04, 1.0, 1.0, top),
              (0.0, 0.0, top - 0.04, w, 1.0, top), (1.0 - w, 0.0, top - 0.04, 1.0, 1.0, top)], frame, 0.004, "frame")


# --- the quay ---------------------------------------------------------------------------------------------------------

def quay_block(k, u_top=1.0, e0=0.0, s0=0.0, e1=1.0, s1=1.0, faces="nsew", crater=False, weed=False, seed=1):
    """A block of the quay wall (PORT01_03..07, 20..25, PORT02_72): blue concrete in half-level courses, each with a
    proud band of pale rough stones round its foot (QUAY_BAND), a lighter coping lip at the top, a dark joint between
    courses. faces: which sides get the band ("n", "s", "e", "w": leave out a side that a neighbour hides).
    crater: the top broken in (the wrecked state): a ragged rim round a sunken floor of dark grit. weed: a fringe of
    weed up the lowest course (the sea wall's foot)."""
    rnd = random.Random(seed)
    top = u_top if not crater else u_top - 0.0
    k.block(e0 + 0.003, s0 + 0.003, 0.0, e1 - 0.003, s1 - 0.003, u_top - (0.3 if crater else 0.04), "quay", 0.0, "core")
    # the courses: a joint between each, a band of stones near each foot
    n = max(1, int(round(u_top / QUAY_COURSE)))
    joints, cap = [], []
    for i in range(n):
        b = i * QUAY_COURSE
        if i > 0:
            joints.append((e0 - 0.004, s0 - 0.004, b - 0.012, e1 + 0.004, s1 + 0.004, b + 0.006))
        band(k, e0, s0, e1, s1, b + QUAY_BAND[0], b + QUAY_BAND[1], faces, seed * 31 + i)
    boxes(k, joints, "quay_dark", 0.0, "joint")
    if not crater:
        k.block(e0 - 0.012, s0 - 0.012, u_top - QUAY_CAP, e1 + 0.012, s1 + 0.012, u_top - 0.02, "quay_cap", 0.008, "cap")
        k.block(e0, s0, u_top - 0.03, e1, s1, u_top, "quay", 0.008, "top")
    else:
        w = 0.16
        rim = ragged(seed, u_top - 0.06, 0.06)
        for side, (a0, b0, a1, b1) in enumerate(((e0, s0, e1, s0 + w), (e0, s1 - w, e1, s1), (e0, s0, e0 + w, s1),
                                                 (e1 - w, s0, e1, s1))):
            m = 6
            if side >= 2: # the east and west strips run between the north and south ones
                b0, b1 = s0 + w, s1 - w
            for j in range(m):
                if side < 2:
                    x0, x1, y0, y1 = a0 + (a1 - a0) * j / m, a0 + (a1 - a0) * (j + 1) / m, b0, b1
                else:
                    x0, x1, y0, y1 = a0, a1, b0 + (b1 - b0) * j / m, b0 + (b1 - b0) * (j + 1) / m
                h = rim((j + 0.5) / m + side * 0.13)
                k.block(x0, y0, u_top - 0.3, x1, y1, h, "quay", 0.01, "rim")
                # proud outward only, and a hair short of the next stretch's cap (no shared planes)
                ce, cs = (-0.003, 0.01) if side < 2 else (0.01, -0.003)
                k.block(x0 - ce, y0 - cs, h - 0.1, x1 + ce, y1 + cs, h - 0.03, "quay_cap", 0.006, "rim_cap")
        seabed_patch = [(e0 + w, s0 + w, e1 - w, s1 - w)]
        for x0, y0, x1, y1 in seabed_patch:
            k.block(x0, y0, u_top - 0.32, x1, y1, u_top - 0.28, "quay_deep", 0.0, "crater")
            for i in range(18):
                chunk(k, rnd.uniform(x0, x1), rnd.uniform(y0, y1), u_top - 0.28, rnd.uniform(0.02, 0.05),
                      ("quay_deep", "quay_dark", "quay_abyss", "band_mid")[i % 4], seed * 50 + i, 0.5, "grit")
    if weed:
        for i in range(60):
            side = i % 2
            f = rnd.uniform(0.02, 0.98)
            e, s = ((e0 + (e1 - e0) * f, s1 + 0.01) if side == 0 else (e1 + 0.01, s0 + (s1 - s0) * f))
            h = rnd.uniform(0.15, 0.42)
            lean = rnd.uniform(-0.03, 0.03)
            k.pipe([(e, s, 0.0), (e + lean, s + 0.012 * (1 - side), h * 0.5), (e + lean * 2 + 0.01 * side, s, h)],
                   rnd.uniform(0.007, 0.012), ("weed", "weed_light", "weed_dark")[i % 3], "weed")


def band(k, e0, s0, e1, s1, u0, u1, faces="nsew", seed=1, proud=0.018):
    """The quay's band of pale rough stones between u0 and u1 round the given faces of a footprint: a pale strip and,
    standing proud of it, irregular stones in three shades."""
    rnd = random.Random(seed)
    strip = []
    edges = {"n": ((e0, s0), (e1, s0), (0, -1)), "s": ((e0, s1), (e1, s1), (0, 1)),
             "w": ((e0, s0), (e0, s1), (-1, 0)), "e": ((e1, s0), (e1, s1), (1, 0))}
    for f in faces:
        (a, b), (c, d), (ne, ns) = edges[f]
        strip.append((min(a, c) + min(0, ne) * proud * 0.5, min(b, d) + min(0, ns) * proud * 0.5, u0,
                      max(a, c) + max(0, ne) * proud * 0.5, max(b, d) + max(0, ns) * proud * 0.5, u1))
        ln = math.hypot(c - a, d - b)
        n = max(2, int(ln / 0.07))
        for i in range(n):
            t = (i + rnd.uniform(0.2, 0.8)) / n
            for row in (0.3, 0.72):
                e = a + (c - a) * t + ne * proud * 0.6
                s = b + (d - b) * t + ns * proud * 0.6
                u = u0 + (u1 - u0) * (row + rnd.uniform(-0.08, 0.08))
                mat = ("band", "band", "band_mid", "cream_light", "band_teal")[rnd.randrange(5)]
                chunk(k, e, s, u, rnd.uniform(0.022, 0.032), mat, seed * 997 + i * 2 + int(row * 10), 1.1, "stone")
    boxes(k, strip, "band", 0.004, "band")


# --- steelwork ------------------------------------------------------------------------------------------------------

def lattice_tower(k, e0=0.06, s0=0.06, e1=0.94, s1=0.94, u0=0.0, u1=1.0, leg=0.045, brace=0.012, bays=2,
                  leg_mat="cream", brace_mat="teal", faces="nsew"):
    """A square lattice tower (the gantry legs PORT01_26, the stair towers PORT01_66, _71): a box-section leg at each
    corner, a cross-brace in each bay of each face named, a ring of struts at each bay's top."""
    for e, s in ((e0, s0), (e1, s0), (e0, s1), (e1, s1)):
        k.block(e - leg, s - leg, u0, e + leg, s + leg, u1, leg_mat, 0.008, "leg")
    edges = {"n": ((e0, s0), (e1, s0)), "s": ((e0, s1), (e1, s1)), "w": ((e0, s0), (e0, s1)), "e": ((e1, s0), (e1, s1))}
    h = (u1 - u0) / bays
    for b in range(bays):
        lo, hi = u0 + b * h, u0 + (b + 1) * h
        for f in faces:
            (a, c), (bb, d) = edges[f]
            k.bar((a, c, lo + 0.02), (bb, d, hi - 0.02), brace, brace_mat, 8, "brace")
            k.bar((bb, d, lo + 0.02), (a, c, hi - 0.02), brace, brace_mat, 8, "brace")
            k.bar((a, c, hi - 0.02), (bb, d, hi - 0.02), brace * 1.3, leg_mat, 8, "strut")


def box_girder(k, a, b, w=0.16, h=0.12, mat="cream", side_mat="teal", holes=True):
    """A box girder lying from a to b ((e, s, u) of its top's middle line, along e or along s): a pale top flange, teal
    sides with lightening holes, as the gantries' beams (PORT01_28..33)."""
    (ea, sa, u), (eb, sb, _) = a, b
    along_e = abs(eb - ea) >= abs(sb - sa)
    if along_e:
        e0, e1 = min(ea, eb), max(ea, eb)
        k.block(e0, sa - w / 2, u - 0.04, e1, sa + w / 2, u, mat, 0.006, "flange")
        k.block(e0, sa - w / 2 + 0.01, u - h, e1, sa + w / 2 - 0.01, u - 0.04, side_mat, 0.004, "web")
        k.block(e0, sa - w / 2, u - h - 0.03, e1, sa + w / 2, u - h, mat, 0.006, "flange")
    else:
        s0, s1 = min(sa, sb), max(sa, sb)
        k.block(ea - w / 2, s0, u - 0.04, ea + w / 2, s1, u, mat, 0.006, "flange")
        k.block(ea - w / 2 + 0.01, s0, u - h, ea + w / 2 - 0.01, s1, u - 0.04, side_mat, 0.004, "web")
        k.block(ea - w / 2, s0, u - h - 0.03, ea + w / 2, s1, u - h, mat, 0.006, "flange")


def stair_flight(k, e0, s0, e1, s1, u0, u1, steps=4, up="e", tread="steel_pale", stringer="steel_mid", legs=True):
    """An open steel stair (PORT01_62..70): pale treads on two stringers, rising toward up ("e" or "s") from u0 to u1
    across the footprint, on legs down to the ground."""
    n = steps
    for i in range(n):
        t0, t1 = i / n, (i + 1) / n
        u = u0 + (u1 - u0) * (i + 1) / n
        if up == "e":
            k.block(e0 + (e1 - e0) * t0, s0, u - 0.035, e0 + (e1 - e0) * t1 - 0.01, s1, u, tread, 0.008, "tread")
        else:
            k.block(e0, s0 + (s1 - s0) * t0, u - 0.035, e1, s0 + (s1 - s0) * t1 - 0.01, u, tread, 0.008, "tread")
    for side in (0, 1):
        if up == "e":
            s = s0 + 0.02 if side == 0 else s1 - 0.02
            k.bar((e0, s, u0), (e1, s, u1 - 0.04), 0.014, stringer, 8, "stringer")
            if legs:
                k.bar((e1 - 0.03, s, 0.0), (e1 - 0.03, s, u1 - 0.04), 0.012, stringer, 8, "leg")
        else:
            e = e0 + 0.02 if side == 0 else e1 - 0.02
            k.bar((e, s0, u0), (e, s1, u1 - 0.04), 0.014, stringer, 8, "stringer")
            if legs:
                k.bar((e, s1 - 0.03, 0.0), (e, s1 - 0.03, u1 - 0.04), 0.012, stringer, 8, "leg")


def hazard(k, e0, s0, e1, s1, u0, u1, n=4, face="s", d=0.004):
    """Yellow and black hazard stripes on a face (face "s" or "e": the side a block's face looks to) between the
    corners given, slanting."""
    k.block(e0, s0, u0, e1, s1, u1, "yellow", 0.0, "hazard")
    span = (e1 - e0) if face == "s" else (s1 - s0)
    w = span / (2 * n)
    for i in range(n):
        a = i * 2 * w
        pts = [(a, 0.0), (a + w, 0.0), (a + w + w, 1.0), (a + w, 1.0)]
        bm = bmesh.new()
        vs = []
        for f, t in pts:
            f = min(span, f)
            u = u0 + (u1 - u0) * t
            if face == "s":
                vs.append(bm.verts.new(k.to3(e0 + f, s1 + d, u)))
            else:
                vs.append(bm.verts.new(k.to3(e1 + d, s0 + f, u)))
        bm.faces.new(vs)
        k._obj("hazard_black", bm, "hazard_black", False, 0.0)


# --- goods ----------------------------------------------------------------------------------------------------------

def crate(k, e0, s0, e1, s1, u0, u1, label=None, slats=("lattice", "diagonal"), seed=1):
    """A wooden crate (PORT02_43..45, _53): a frame of pale planks round every edge, its sides filled with slats
    (slats for its south and its east side: "lattice" crossed laths, "diagonal" laths on the slant, "planks"), its lid
    planked; label ("s" or "e") a tin label on that side. Seen in the game: the south side on the left, the east
    on the right."""
    rnd = random.Random(seed)
    k.block(e0 + 0.02, s0 + 0.02, u0, e1 - 0.02, s1 - 0.02, u1 - 0.01, "wood_dark", 0.0, "inside")
    fw, fd = 0.05, 0.022 # frame planks' width and how far they stand proud
    fr = []
    for e in (e0, e1 - fw):
        for s in (s0, s1 - fw):
            fr.append((e, s, u0, e + fw, s + fw, u1)) # the corner posts
    for u in (u0, u1 - fw * 1.2):
        g = 0.004 # the rails run between the posts, a hair back from their faces
        fr += [(e0 + fw, s0 + g, u, e1 - fw, s0 + fd, u + fw * 1.2), (e0 + fw, s1 - fd, u, e1 - fw, s1 - g, u + fw * 1.2),
               (e0 + g, s0 + fw, u, e0 + fd, s1 - fw, u + fw * 1.2), (e1 - fd, s0 + fw, u, e1 - g, s1 - fw, u + fw * 1.2)]
    boxes(k, fr, "wood_light", 0.006, "frame")
    # the lid: narrow planks running east-west
    n = 8
    for i in range(n):
        a = s0 + (s1 - s0) * i / n
        b = s0 + (s1 - s0) * (i + 1) / n
        k.block(e0 + 0.01, a + 0.006, u1 - 0.03, e1 - 0.01, b - 0.006, u1 + 0.004,
                ("wood_light", "wood")[i % 2], 0.005, "lid")
    for face, kind in zip(("s", "e"), slats):
        lo, hi = u0 + fw * 1.2, u1 - fw * 1.2
        if face == "s":
            a0, a1, at = e0 + fw, e1 - fw, s1 - 0.012
        else:
            a0, a1, at = s0 + fw, s1 - fw, e1 - 0.012
        span = a1 - a0

        def P(f, u, out=0.0):
            return (a0 + f, at + out, u) if face == "s" else (at + out, a0 + f, u)
        if kind == "planks":
            m = 4
            for i in range(m):
                p, q = lo + (hi - lo) * i / m + 0.005, lo + (hi - lo) * (i + 1) / m - 0.005
                ea, sa, _ = P(0.0, 0.0)
                eb, sb, _ = P(span, 0.0, 0.01)
                k.block(min(ea, eb), min(sa, sb), p, max(ea, eb), max(sa, sb), q, "wood_grey", 0.004, "plank")
            continue
        dirs = (1, -1) if kind == "lattice" else (1,)
        step = 0.09
        for sgn in dirs:
            for i in range(-12, 13):
                c = i * step
                # lath: f = c + sgn * (u - lo) * span / (hi - lo)
                pts = []
                for t in [x / 20.0 for x in range(21)]:
                    u = lo + (hi - lo) * t
                    f = c + sgn * t * (hi - lo) * 2.0
                    if 0.0 <= f <= span:
                        pts.append((f, u))
                if len(pts) >= 2:
                    mat = "wood_grey" if sgn > 0 else "wood"
                    k.bar(P(pts[0][0], pts[0][1], 0.004 if sgn > 0 else 0.0),
                          P(pts[-1][0], pts[-1][1], 0.004 if sgn > 0 else 0.0), 0.014, mat, 6, "lath")
        if label == face:
            f, u = span * 0.35, lo + (hi - lo) * 0.28
            ea, sa, _ = P(f - 0.13, 0.0, 0.012)
            eb, sb, _ = P(f + 0.13, 0.0, 0.02)
            k.block(min(ea, eb), min(sa, sb), u - 0.045, max(ea, eb), max(sa, sb), u + 0.045, "label", 0.006, "label")


def drum(k, e=0.5, s=0.5, r=0.27, u0=0.0, u1=0.8, mat="rust", hoop="rust_brown", lid="rust_dark"):
    """An oil drum (PORT01_93, _94, PORT02_77): a cylinder with two rolled hoops and a rim round its lid."""
    k.turned(e, s, [(u0, 0.0), (u0, r * 0.97), (u0 + 0.02, r), (u1 - 0.02, r), (u1, r * 0.97), (u1, r * 0.9),
                    (u1 - 0.012, r * 0.88), (u1 - 0.012, 0.0)], mat, 40, "drum")
    for f in (0.33, 0.66):
        u = u0 + (u1 - u0) * f
        k.turned(e, s, [(u - 0.025, r * 0.99), (u - 0.012, r * 1.04), (u + 0.012, r * 1.04), (u + 0.025, r * 0.99)],
                 hoop, 40, "hoop")
    k.turned(e, s, [(u1 - 0.012, r * 0.86), (u1 - 0.004, r * 0.86), (u1 - 0.004, 0.0)], lid, 40, "lid")
    k.column(e + r * 0.45, s - r * 0.3, r * 0.12, u1 - 0.012, u1 + 0.008, lid, 16, 0.0, "bung")
