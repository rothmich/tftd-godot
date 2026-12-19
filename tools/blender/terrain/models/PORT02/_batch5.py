"""Builders shared by the warehouse pieces of PORT02 modelled together (brick stubs and blocks, the pale teal walls,
the blue patterned doors, their wreckage, the warehouse floors). Not a part itself (its name has no record number):
each of those pieces loads it under the module name "port_b5", and it loads the port's shared helper itself:

    _spec = importlib.util.spec_from_file_location("port_b5", os.path.join(
        os.path.dirname(os.path.abspath(__file__)), "_batch5.py"))
    b5 = importlib.util.module_from_spec(_spec)
    _spec.loader.exec_module(b5)
    port = b5.port

Coordinates as port.py's: e east, s south, u up; walls in their own f (along) and d (into the tile).
"""
import importlib.util, math, os, random
import bmesh
from mathutils import Matrix, Vector

_spec = importlib.util.spec_from_file_location("port_shared", os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "..", "..", "shared", "port.py"))
port = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(port)

Wall, boxes, chunk, cut = port.Wall, port.boxes, port.chunk, port.cut
COURSE, BRICK, JOINT_F, JOINT_U = port.COURSE, port.BRICK, port.JOINT_F, port.JOINT_U


def line(pts):
    """A top line through points [(f, u), ...] (f rising), straight between them: a broken wall's top drawn by hand."""
    def top(f):
        f = min(pts[-1][0], max(pts[0][0], f))
        for (a, ua), (b, ub) in zip(pts, pts[1:]):
            if a <= f <= b:
                return ua + (ub - ua) * (f - a) / max(1e-6, b - a)
        return pts[-1][1]
    return top


def moved(k, n, de=0.0, ds=0.0, du=0.0):
    """Moves the parts made since k.parts had n of them by (de, ds, du) tiles."""
    t = Matrix.Translation(k.to3(de, ds, du))
    for o in k.parts[n:]:
        o.matrix_world = t @ o.matrix_world


# --- brick ------------------------------------------------------------------------------------------------------------

def brick_mass(k, height, seed=1, e0=0.0, s0=0.0, e1=1.0, s1=1.0, crust=True, breaks_e=(), breaks_s=()):
    """A solid stack of rose brick over the footprint (PORT02_08..11), height(e, s) levels high, built course by course:
    each course of square bricks (a brick long both ways, so every face shows running bond, the odd courses shifted by
    half a brick), set in dark mortar; where a course is the top of its stack its bricks are hidden under a crust of
    dark broken mortar and brick dust, as the game paints the blocks' tops."""
    rnd = random.Random(seed * 7907 + 5)
    shades = {"brick": [], "brick_mauve": [], "brick_light": []}
    mortar, crust_items = [], {"brick_cap": [], "mortar": [], "wood_dark": [], "wood_deep": []}
    n_c = int(math.ceil(max(height(e0 + (e1 - e0) * (i + 0.5) / 16, s0 + (s1 - s0) * (j + 0.5) / 16)
                            for i in range(16) for j in range(16)) / COURSE + 0.5))

    def cells(i):
        off = 0.0 if i % 2 == 0 else BRICK / 2.0
        xs = sorted(set([e0, e1] + list(breaks_e) + [x for x in (j * BRICK - off for j in range(-1, 6)) if e0 < x < e1]))
        ys = sorted(set([s0, s1] + list(breaks_s) + [y for y in (j * BRICK - off for j in range(-1, 6)) if s0 < y < s1]))
        out = {}
        for a, b in zip(xs, xs[1:]):
            for c, d in zip(ys, ys[1:]):
                h = height((a + b) / 2, (c + d) / 2)
                out[(a, c)] = (a, c, b, d, int(math.floor(h / COURSE + 0.5)))
        return out

    layers = [cells(i) for i in range(n_c)]

    def present(i, e, s):
        if i < 0:
            return True
        if i >= n_c or not (e0 < e < e1 and s0 < s < s1):
            return False
        for a, c, b, d, n in layers[i].values():
            if a <= e < b and c <= s < d:
                return n > i
        return False

    for i in range(n_c):
        u0, u1 = i * COURSE, (i + 1) * COURSE
        for a, c, b, d, n in layers[i].values():
            if n <= i:
                continue
            cx, cy = (a + b) / 2, (c + d) / 2
            # which sides lie open (no brick of the same course beside them)
            ow = not present(i, a - 0.01, cy)
            oe = not present(i, b + 0.01, cy)
            on = not present(i, cx, c - 0.01)
            os_ = not present(i, cx, d + 0.01)
            top_open = n <= i + 1
            m = 0.012
            mortar.append((a + (m if ow else 0), c + (m if on else 0), u0,
                           b - (m if oe else 0), d - (m if os_ else 0), u1 - (m if top_open else 0)))
            pr = rnd.uniform(0.0, 0.004)
            g = JOINT_F / 2
            bx = (a - pr if ow else a + g, c - pr if on else c + g, u0 + (JOINT_U / 2 if i > 0 else 0.0),
                  b + pr if oe else b - g, d + pr if os_ else d - g, u1 - JOINT_U / 2)
            if bx[3] - bx[0] < 0.02 or bx[4] - bx[1] < 0.02:
                continue
            r = rnd.random()
            shades["brick" if r < 0.5 else "brick_mauve" if r < 0.85 else "brick_light"].append(bx)
    boxes(k, mortar, "mortar", 0.0, "mortar")
    for mat, items in shades.items():
        boxes(k, items, mat, 0.006, "bricks")
    if not crust:
        return
    # the crust: on every eighth of a tile, at the top of the stack there
    q = 8
    for x in range(q):
        for y in range(q):
            a, b = e0 + (e1 - e0) * x / q, e0 + (e1 - e0) * (x + 1) / q
            c, d = s0 + (s1 - s0) * y / q, s0 + (s1 - s0) * (y + 1) / q
            top = 0
            while present(top, (a + b) / 2, (c + d) / 2):
                top += 1
            if top == 0:
                continue
            u = top * COURSE
            r = rnd.random()
            mat = "brick_cap" if r < 0.4 else "mortar" if r < 0.7 else "wood_dark" if r < 0.85 else "wood_deep"
            crust_items[mat].append((a + 0.003, c + 0.003, u - 0.03, b - 0.003, d - 0.003, u + rnd.uniform(0.004, 0.02)))
            if rnd.random() < 0.3:
                chunk(k, rnd.uniform(a, b), rnd.uniform(c, d), u + 0.02, rnd.uniform(0.012, 0.022),
                      ("brick_cap", "mortar", "wood_dark", "brick")[rnd.randrange(4)], seed * 500 + x * q + y, 0.5,
                      "grit")
    for mat, items in crust_items.items():
        boxes(k, items, mat, 0.004, "crust")


def foot_rubble(k, side, seed, n=6, mats=("brick", "brick_mauve", "mortar", "brick_light"), f0=0.05, f1=0.95,
                d0=None, d1=None, size=(0.02, 0.045)):
    """A few broken pieces fallen at a broken wall's foot, on the tile's side of it."""
    W = Wall(k, side)
    rnd = random.Random(seed)
    d0 = port.WALL_T + 0.03 if d0 is None else d0
    d1 = d0 + 0.18 if d1 is None else d1
    for i in range(n):
        e, s, _ = W.p(rnd.uniform(f0, f1), rnd.uniform(d0, d1))
        sz = rnd.uniform(*size)
        chunk(k, e, s, sz * 0.6, sz, mats[i % len(mats)], seed * 100 + i, 0.6, "rubble")


# --- the pale teal panel walls ----------------------------------------------------------------------------------------

def teal_wall(k, side, holes=(), top=None, seed=0):
    """A pale teal panel wall (PORT02_13..18), PANEL_T thick: a square column at its west/north end (f 0..T), a narrow
    post at its other end, between them a recessed panel of horizontal boards (each lit along its top edge), a pale
    coping along the top. holes are openings (f0, f1, u0, u1), lined in dark teal; top(f) breaks it off raggedly (the
    broken pieces' tops pale where the panel's core shows)."""
    W = Wall(k, side)
    T = port.PANEL_T
    # the twins differ by a hair where they would share a corner column: no two faces in one plane
    tw = 0.0 if side == "west" else 0.005
    col = (0.0, T + tw, 0.0, T - tw)       # f0, f1, d0, d1 of the end column
    post = (0.88, 0.994, 0.0, T - 0.02)    # the narrow post at the far end, its end faced pale
    body_d = 0.13                          # the recessed panel's face
    board_d = 0.15                         # the boards' face
    cap_u = 0.965
    rnd = random.Random(seed * 31 + 7)
    h = (lambda f: 1.0) if top is None else top

    def strips(f0, f1, w=0.04):
        n = max(1, int(round((f1 - f0) / w)))
        return [(f0 + (f1 - f0) * i / n, f0 + (f1 - f0) * (i + 1) / n) for i in range(n)]

    def clipped(rects, broken_w=0.04):
        """Rectangles (f0, f1, u0, u1) with the holes out and, on a broken wall, cut off at the ragged top."""
        out = []
        for a, b, v0, v1 in cut(rects, holes):
            if top is None:
                out.append((a, b, v0, v1))
                continue
            for p, q in strips(a, b, broken_w):
                hh = min(v1, h((p + q) / 2))
                if hh > v0 + 0.01:
                    out.append((p, q, v0, hh))
        return out

    wide = [(a - 0.012, b + 0.012, v0 - 0.012, v1 + 0.012) for a, b, v0, v1 in holes]
    # the column and the post: solid to the coping, cut by an opening as the rest
    cf0, cf1, cd0, cd1 = col
    pf0, pf1, pd0, pd1 = post
    full_top = cap_u + 0.006
    W.boxes([(a, b, cd0, cd1, v0, v1) for a, b, v0, v1 in clipped([(cf0, cf1, 0.0, full_top)], 0.055)],
            "panel", 0.006, "column")
    W.boxes([(a, b, pd0, pd1, v0, v1) for a, b, v0, v1 in clipped([(pf0, pf1, 0.0, full_top)], 0.06)],
            "panel", 0.006, "post")
    W.boxes([(a, b, pd0 + 0.004, pd1 - 0.004, v0, v1) for a, b, v0, v1 in clipped([(0.995, 1.0, 0.0, full_top - 0.003)], 0.06)],
            "panel_light", 0.0, "post_end")
    # the panel's core between them, set back
    core_f0, core_f1 = cf1 + 0.004, pf0 - 0.004
    W.boxes([(a, b, 0.004, body_d, v0, v1) for a, b, v0, v1 in clipped(cut([(core_f0, core_f1, 0.0, cap_u + 0.004)],
                                                                         wide))], "panel_dark", 0.0, "core")
    # dark channels down each side of the panel, beside the column and the post
    ch = [(core_f0, core_f0 + 0.035), (core_f1 - 0.035, core_f1)]
    W.boxes([(a, b, body_d - 0.002, body_d + 0.008, v0, v1)
             for a, b, v0, v1 in clipped(cut([(f0, f1, 0.0, cap_u) for f0, f1 in ch], wide))],
            "teal_dark", 0.0, "channel")
    # the boards: eight to the level, each with a lit strip along its top
    b0, b1 = core_f0 + 0.04, core_f1 - 0.04
    boards, lit, shade = [], [], []
    for i in range(8):
        v0, v1 = i / 8.0 + 0.006, min(cap_u - 0.004, (i + 1) / 8.0 - 0.006)
        for a, b, q0, q1 in clipped(cut([(b0, b1, v0, v1)], wide)):
            boards.append((a, b, body_d, board_d, q0, q1))
            if q1 >= v1 - 1e-6 and q1 - q0 > 0.04:
                lit.append((a, b, board_d - 0.004, board_d + 0.006, q1 - 0.022, q1 - 0.002))
            if q0 <= v0 + 1e-6 and q1 - q0 > 0.05:
                shade.append((a, b, board_d - 0.004, board_d + 0.003, q0 + 0.002, q0 + 0.014))
    W.boxes(boards, "panel", 0.003, "boards")
    W.boxes(lit, "panel_light", 0.002, "board_lit")
    W.boxes(shade, "panel_dark", 0.0, "board_shade")
    # the coping and a plinth along the foot
    if top is None:
        W.boxes([(a, b, -0.006, T + 0.006 - tw, v0, v1 - (0.004 if side == "west" else 0.0))
                 for a, b, v0, v1 in cut([(0.0, 1.0, cap_u, 1.0)], wide)], "panel_light", 0.006, "coping")
    W.boxes([(a, b, body_d - 0.003, board_d + 0.012, v0, v1)
             for a, b, v0, v1 in clipped(cut([(core_f0 + 0.002, core_f1 - 0.002, 0.0, 0.035)], wide))],
            "panel_dark", 0.004, "plinth")
    # an opening's lining: dark teal reveals, a pale sill
    for a, bb, v0, v1 in holes:
        lin = [(a - 0.009, a, 0.006, T - 0.006, v0, v1), (bb, bb + 0.009, 0.006, T - 0.006, v0, v1),
               (a - 0.009, bb + 0.009, 0.006, T - 0.006, v1, v1 + 0.009)]
        W.boxes(lin, "teal_dark", 0.0, "reveal")
        W.box(a - 0.02, bb + 0.02, -0.01, T + 0.02, v0 - 0.03, v0, "panel_light", 0.006, "sill")
    # a broken wall: the core showing pale along the break, broken stuff on it, a few pieces fallen
    if top is not None:
        caps = []
        for a, b in strips(0.006, 0.994, 0.033):
            u = h((a + b) / 2)
            dd = T - 0.006 if (b < cf1 + 0.01 or a > pf0 - 0.01) else board_d + 0.004
            if u > 0.03:
                caps.append((a, b, 0.002, dd, u - 0.018, u + 0.005))
        W.boxes(caps, "band_mid", 0.004, "break")
        for i in range(int(18)):
            f = (i + rnd.uniform(0.2, 0.8)) / 18
            u = h(f)
            if u < 0.03:
                continue
            d = rnd.uniform(0.03, T - 0.03) if f < cf1 else rnd.uniform(0.02, board_d)
            chunk(k, *W.p(f, d, u), rnd.uniform(0.018, 0.032), ("band", "panel_light", "band_mid", "mint")[i % 4],
                  seed * 300 + i, 0.9, "break")
        foot_rubble(k, side, seed + 5, 7, ("panel", "panel_light", "panel_dark", "cream"), d0=T + 0.03)
    return W


def teal_column(k, e0, s0, e1, s1, u1=1.0):
    """A free-standing pale teal column (PORT02_19), as the walls' end columns, its coping on top."""
    k.block(e0, s0, 0.0, e1, s1, u1 - 0.03, "panel", 0.008, "column")
    k.block(e0 - 0.008, s0 - 0.008, u1 - 0.035, e1 + 0.008, s1 + 0.008, u1, "panel_light", 0.006, "coping")
    # its south-east arris worn pale
    k.block(e1 - 0.016, s1 - 0.016, 0.035, e1 + 0.003, s1 + 0.003, u1 - 0.035, "panel_light", 0.004, "arris")
    k.block(e0 - 0.006, s0 - 0.006, 0.0, e1 + 0.006, s1 + 0.006, 0.035, "panel_dark", 0.004, "plinth")


# --- the blue patterned doors -----------------------------------------------------------------------------------------

def _split(rnd, rect, depth, out):
    f0, f1, u0, u1 = rect
    if depth == 0 or (f1 - f0 < 0.16 and u1 - u0 < 0.16):
        out.append(rect)
        return
    if (f1 - f0) * 1.2 > (u1 - u0):
        c = f0 + (f1 - f0) * rnd.uniform(0.35, 0.65)
        _split(rnd, (f0, c, u0, u1), depth - 1, out)
        _split(rnd, (c, f1, u0, u1), depth - 1, out)
    else:
        c = u0 + (u1 - u0) * rnd.uniform(0.35, 0.65)
        _split(rnd, (f0, f1, u0, c), depth - 1, out)
        _split(rnd, (f0, f1, c, u1), depth - 1, out)


def blue_door(k, side, seed=6):
    """The warehouse's blue patterned door (PORT02_06/07): a leaf the width of the wall, its faces laid with an
    irregular pattern of raised plates, mostly grey-blue, some a clear blue, parted by dark teal grooves; a grille of
    small squares, blue and deep blue by turns, low in its middle; a thin steel frame round it. All in the port's
    palette, as the game paints it (quay_edge grey-blue, quay_cap / quay blue, teal_dark grooves). Returns its parts
    (for turning, if it is ever shown open)."""
    W = Wall(k, side)
    t = port.WALL_T
    parts = port.door_leaf(k, side, 0.0, 1.0, 0.0, 0.96, t, "teal_dark", "quay_edge")
    rnd = random.Random(seed)
    grille = (0.36, 0.66, 0.1, 0.4)
    rects = []
    _split(rnd, (0.035, 0.965, 0.035, 0.925), 5, rects)
    rects = cut(rects, [grille])
    mats = {"quay_edge": [], "quay_cap": [], "quay": [], "steel_mid": []}
    gap = 0.022
    for a, b, v0, v1 in rects:
        if b - a < 0.035 or v1 - v0 < 0.035:
            continue
        r = rnd.random()
        mat = "quay_edge" if r < 0.58 else "quay_cap" if r < 0.8 else "quay" if r < 0.9 else "steel_mid"
        j = min(0.02, (b - a) * 0.22, (v1 - v0) * 0.22)
        pts = [(a + gap / 2 + rnd.uniform(0, j), v0 + gap / 2 + rnd.uniform(0, j)),
               (b - gap / 2 - rnd.uniform(0, j), v0 + gap / 2 + rnd.uniform(0, j)),
               (b - gap / 2 - rnd.uniform(0, j), v1 - gap / 2 - rnd.uniform(0, j)),
               (a + gap / 2 + rnd.uniform(0, j), v1 - gap / 2 - rnd.uniform(0, j))]
        hgt = rnd.uniform(0.005, 0.012)
        mats[mat].append(W.prism(pts, t * 0.75 - 0.002, t * 0.75 + hgt, mat, 0.0, "pattern"))
        mats[mat].append(W.prism(pts, t * 0.25 + 0.002, t * 0.25 - hgt, mat, 0.0, "pattern"))
    for items in mats.values():
        parts.extend(items)
    # the grille: a checker of small squares, blue and deep blue by turns, standing a little proud of the leaf
    g0, g1, h0, h1 = grille
    n_f, n_u = 6, 6
    lit, deep = [], []
    for i in range(n_f):
        for j in range(n_u):
            a = g0 + (g1 - g0) * i / n_f
            b = g0 + (g1 - g0) * (i + 1) / n_f
            v0 = h0 + (h1 - h0) * j / n_u
            v1 = h0 + (h1 - h0) * (j + 1) / n_u
            pr = 0.008 if (i + j) % 2 == 0 else 0.004
            item = (a + 0.004, b - 0.004, t * 0.25 - pr, t * 0.75 + pr, v0 + 0.004, v1 - 0.004)
            (lit if (i + j) % 2 == 0 else deep).append(item)
    parts.append(W.boxes(lit, "quay_cap", 0.002, "grille"))
    parts.append(W.boxes(deep, "sheet_dark", 0.002, "grille"))
    return parts


def door_wreck(k, side, seed=60, f0=-0.15, f1=1.0, d0=0.0):
    """What is left of a blue door blown in (PORT02_60..63): a low ragged stump of its deep blue leaf along the wall's
    line, its grey frame lying flat in front of it, splinters of the pale facing about."""
    W = Wall(k, side)
    rnd = random.Random(seed)
    top = port.ragged(seed, 0.075, 0.04, 11)
    n = 30
    stump = []
    for i in range(n):
        a, b = f0 + (f1 - f0) * i / n, f0 + (f1 - f0) * (i + 1) / n
        h = max(0.03, top((i + 0.5) / n) + rnd.uniform(-0.02, 0.02))
        # a continuous jagged strip: neighbouring splinters differ a little in depth, so no two share a face
        stump.append((a + 0.001, b - 0.001, d0 + 0.035 + (0.004 if i % 2 else 0.0),
                      d0 + 0.08 - (0.004 if i % 2 else 0.0), 0.0, h))
    W.boxes([x for i, x in enumerate(stump) if i % 3], "quay_deep", 0.003, "stump")
    W.boxes([x for i, x in enumerate(stump) if not i % 3], "quay_abyss", 0.003, "stump")
    # the leaf's dark face, a hair proud, on some of the stump
    W.boxes([(a, b, d0 + 0.082, d0 + 0.088, 0.012, h - 0.01) for a, b, _, _, _, h in stump[::3] if h > 0.05],
            "navy", 0.0, "face")
    # the frame, fallen flat in front of the stump, broken in two or three lengths
    cuts = sorted(rnd.uniform(f0 + 0.2, f1 - 0.2) for _ in range(2))
    for a, b in zip([f0] + cuts, cuts + [f1]):
        W.box(a + 0.01, b - 0.01, d0 + 0.1 + rnd.uniform(-0.008, 0.008), d0 + 0.22 + rnd.uniform(-0.01, 0.01),
              0.0, 0.02 + rnd.uniform(0.0, 0.006), "rail_steel", 0.005, "frame")
    for i in range(7):
        f = rnd.uniform(f0 + 0.05, f1 - 0.05)
        e, s, _ = W.p(f, d0 + rnd.uniform(0.09, 0.26))
        chunk(k, e, s, 0.015, rnd.uniform(0.012, 0.022), ("quay_deep", "quay_edge", "navy", "steel_deep")[i % 4],
              seed * 40 + i, 0.4, "splinter")


def shards(k, side, f0, f1, u0, u1, seed, n=7, t=port.WALL_T, mats=("glass", "glass", "trim_light", "glass_dark"),
           reach=(0.05, 0.13), width=(0.06, 0.14)):
    """Broken glass left in a window's pane (f0..f1, u0..u1): jagged triangles standing in from its edges."""
    W = Wall(k, side)
    rnd = random.Random(seed)
    for i in range(n):
        edge = rnd.randrange(4)
        w = min(rnd.uniform(*width), (f1 - f0 if edge < 2 else u1 - u0) * 0.9)
        rch = rnd.uniform(*reach)
        if edge < 2: # along the bottom or the top
            a = rnd.uniform(f0, f1 - w)
            base = u0 if edge == 0 else u1
            tip = base + (rch if edge == 0 else -rch)
            pts = [(a, base), (a + w, base), (a + w * rnd.uniform(0.2, 0.8), tip)]
        else:        # up a side
            a = rnd.uniform(u0, u1 - w)
            base = f0 if edge == 2 else f1
            tip = base + (rch if edge == 2 else -rch)
            pts = [(base, a), (base, a + w), (tip, a + w * rnd.uniform(0.2, 0.8))]
        dd = t * 0.5 + rnd.uniform(-0.012, 0.012)
        W.prism(pts, dd - 0.003, dd + 0.003, mats[i % len(mats)], 0.0, "shard")


def broken_window_wall(k, side, seed):
    """A brick wall with a broken window (PORT02_04/05): a wide opening in two panes, a heavy blue frame and mullion,
    jagged blue glass still standing round each pane's edges with the middle blown out, as the game paints it."""
    f0, f1, u0, u1 = 0.08, 0.92, 0.32, 0.8
    t = port.WALL_T
    bar = 0.05
    port.brick_wall(k, side, holes=[(f0, f1, u0, u1)], seed=seed)
    W = port.window_frame(k, side, f0, f1, u0, u1, mat="sheet", bar=bar, cross=False, glass=None)
    fm = (f0 + f1) / 2
    v0, v1 = u0 + bar * 1.2, u1 - bar * 1.2
    W.box(fm - bar / 2, fm + bar / 2, t * 0.3 - 0.002, t * 0.7 + 0.002, v0, v1, "sheet", 0.006, "mullion")
    for i, (p0, p1) in enumerate(((f0 + bar, fm - bar / 2), (fm + bar / 2, f1 - bar))):
        shards(k, side, p0, p1, v0, v1, seed * 10 + i * 7, 22, mats=("sheet", "trim", "sheet", "glass_dark", "trim"),
               reach=(0.05, 0.15), width=(0.07, 0.17))


def planking(k, seed=30, n=8):
    """Dark wooden planking (PORT02_30): boards running east-west, butt-jointed at random, by turns dark and weathered
    brown, on a dark bed that shows in the joints; two grey-green battens run north-south across them, a dark nail
    head in each board where it crosses, as the game paints rows of dots."""
    rnd = random.Random(seed)
    port.slab(k, "wood_deep", top=-0.012, name="bed")
    mats = {"wood_deep": [], "rust_brown": [], "wood_dark": []}
    for i in range(n):
        s0, s1 = i / n + 0.006, (i + 1) / n - 0.006
        cuts = [0.0]
        x = rnd.uniform(-0.3, 0.3)
        while True:
            x += rnd.uniform(0.35, 0.65)
            if x >= 0.97:
                break
            if x > 0.05:
                cuts.append(x)
        cuts.append(1.0)
        for a, b in zip(cuts, cuts[1:]):
            r = rnd.random()
            mat = "wood_deep" if r < 0.45 else "rust_brown" if r < 0.85 else "wood_dark"
            mats[mat].append((a + (0.005 if a > 0 else 0.0), s0, -port.FLOOR_T + 0.002,
                              b - (0.005 if b < 1 else 0.0), s1, -rnd.uniform(0.001, 0.005)))
    for mat, items in mats.items():
        boxes(k, items, mat, 0.004, "plank")
    # the battens and their nails
    bat, nails = [], []
    for e in (0.1, 0.6):
        bat.append((e - 0.03, 0.004, -0.005, e + 0.03, 0.996, -0.0005))
        for i in range(n):
            sc = (i + 0.5) / n
            nails.append((e - 0.011, sc - 0.011, -0.002, e + 0.011, sc + 0.011, 0.0))
    boxes(k, bat, "rail_steel", 0.002, "batten")
    boxes(k, nails, "hazard_black", 0.0, "nails")


def carpet(k, seed=31):
    """A violet carpet floor (PORT02_31): a slab with a faint rib of its weave running north-south."""
    port.slab(k, "carpet", top=-0.004)
    n = 24
    boxes(k, [((i + 0.15) / n, 0.004, -0.008, (i + 0.85) / n, 0.996, -0.001) for i in range(n)], "carpet", 0.0, "weave")


def blob(k, e, s, ln, wd, ang, h, mat):
    pts = []
    for i in range(10):
        a = 2 * math.pi * i / 10
        x, y = math.cos(a) * ln / 2, math.sin(a) * wd / 2
        pts.append((e + x * math.cos(ang) - y * math.sin(ang), s + x * math.sin(ang) + y * math.cos(ang)))
    return k.prism(pts, -0.004, h, mat, 0.0, "blob")


def patterned_floor(k, seed=36, n=150):
    """The blue patterned floor (PORT02_36): pale blue-grey tiles laid with streaks of bright blue, the same pattern as
    the warehouse doors'."""
    rnd = random.Random(seed)
    port.slab(k, "quay_edge", top=-0.002)
    for i in range(n):
        ln, wd = rnd.uniform(0.08, 0.2), rnd.uniform(0.035, 0.06)
        ang = -math.pi / 4 + rnd.uniform(-0.3, 0.3) + (math.pi / 2 if rnd.random() < 0.25 else 0.0)
        e, s = rnd.uniform(0.05, 0.95), rnd.uniform(0.05, 0.95)
        c = math.cos(ang) * ln / 2, math.sin(ang) * ln / 2
        if not (0.01 < e - abs(c[0]) and e + abs(c[0]) < 0.99 and 0.01 < s - abs(c[1]) and s + abs(c[1]) < 0.99):
            continue
        blob(k, e, s, ln, wd, ang, 0.001 + 0.00003 * i, ("quay_cap", "quay_cap", "sheet")[i % 3])


def brick_rubble(k, seed=12):
    """A wrecked brick block (PORT02_12): the block knocked down to a low, close spread of broken bricks over the
    whole tile, rose and pale salmon, laid every way, dark mortar dust and deep blue shadow between them."""
    rnd = random.Random(seed)
    k.block(0.01, 0.01, 0.0, 0.99, 0.99, 0.012, "mortar", 0.004, "bed")
    # dark gaps: a few deep blue and brown patches on the bed
    for i in range(30):
        e, s = rnd.uniform(0.08, 0.92), rnd.uniform(0.08, 0.92)
        w, l = rnd.uniform(0.04, 0.07), rnd.uniform(0.08, 0.14)
        o = k.block(e - l / 2, s - w / 2, 0.006, e + l / 2, s + w / 2, 0.016 + 0.0004 * i,
                    ("quay_abyss", "wood_deep", "quay_abyss", "tarmac")[i % 4], 0.0, "gap")
        k.spin(o, rnd.uniform(0, 180), e, s)
    # the broken bricks: halves and whole ones, lying flat at random, a few on top of others and tilted
    mats = ("brick_light", "brick", "brick_light", "brick_mauve", "brick", "brick_light")
    placed = 0
    tries = 0
    while placed < 140 and tries < 3000:
        tries += 1
        e, s = rnd.uniform(0.03, 0.97), rnd.uniform(0.03, 0.97)
        l = rnd.choice((0.06, 0.08, 0.1, 0.125))
        w = rnd.uniform(0.045, 0.06)
        # keep within the tile when turned
        if not (l / 2 + 0.005 < e < 1 - l / 2 - 0.005 and l / 2 + 0.005 < s < 1 - l / 2 - 0.005):
            continue
        layer = 0 if placed < 115 else 1
        u0 = 0.006 + layer * rnd.uniform(0.02, 0.035) + rnd.uniform(0.0, 0.01)
        h = rnd.uniform(0.025, 0.04)
        o = k.block(e - l / 2, s - w / 2, u0, e + l / 2, s + w / 2, u0 + h, mats[placed % len(mats)], 0.006, "brick")
        k.spin(o, rnd.choice((0, 90)) + rnd.uniform(-35, 35), e, s)
        if layer:
            c = k.to3(e, s, u0)
            ax = rnd.choice(("X", "Y"))
            o.matrix_world = Matrix.Translation(c) @ Matrix.Rotation(rnd.uniform(-0.3, 0.3), 4, ax) @ \
                Matrix.Translation(-c) @ o.matrix_world
        placed += 1
    # mortar crumbs and brick grit among them
    for i in range(30):
        chunk(k, rnd.uniform(0.08, 0.92), rnd.uniform(0.08, 0.92), 0.02, rnd.uniform(0.012, 0.02),
              ("mortar", "brick_cap", "brick_mauve")[i % 3], seed * 77 + i, 0.5, "grit")
