"""Helpers for the port's sheet and glass walls, roofs and office goods (PORT02_20..29, _32, _33, _43.._71). Not a
part itself (its name starts with "_"): each of those pieces loads it under the module name "port_b6", after
port_shared:

    _spec = importlib.util.spec_from_file_location("port_b6", os.path.join(<the PORT02 folder>, "_batch6.py"))
    b6 = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(b6)

Coordinates are the kit's: e east, s south (tiles), u up (levels). Walls in port.Wall's terms (f along, d in).
"""
import importlib.util, math, os, random
import bmesh
from mathutils import Matrix

_spec = importlib.util.spec_from_file_location("port_shared", os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "..", "..", "shared", "port.py"))
port = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(port)

T = port.SHEET_T


def extra_materials(k):
    """Colours the port's palette has no name for: the rubbish's scraps."""
    m = k.material
    m("scrap_red", (150, 28, 24), 0.0, 0.6)      # a red wrapper
    m("scrap_paper", (226, 236, 240), 0.0, 0.7)  # white paper
    m("paper_pink", (214, 140, 150), 0.0, 0.7)   # the desk's pink files
    m("paper_brown", (196, 132, 92), 0.0, 0.7)   # its brown folders
    m("lamp_cream", (236, 232, 190), 0.1, 0.4)   # the desk lamp
    m("mug", (236, 96, 16), 0.1, 0.4)            # the orange pen pot


def new_parts(k, before):
    """The parts made since len(k.parts) was before: to turn a group of them together."""
    return list(k.parts[before:])


def hexa(k, pts, mat, bevel=0.0, name="hexa"):
    """A six-sided solid from 8 tile points (e, s, u): the bottom four, then the top four in the same order."""
    return hexas(k, [pts], mat, bevel, name)


def hexas(k, items, mat, bevel=0.0, name="hexa"):
    bm = bmesh.new()
    for pts in items:
        v = [bm.verts.new(k.to3(*p)) for p in pts]
        for f in ((0, 1, 2, 3), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)):
            bm.faces.new([v[i] for i in f])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return k._obj(name, bm, mat, bevel >= 0.004, bevel, 2)


def tilt(k, objs, side, d, u, degrees):
    """Leans parts of a wall about the line along the wall at (d, u) by degrees, their tops toward +d (into the
    tile): a torn sheet bent over. The same call on both twins gives mirror images."""
    e, s, _ = port.Wall(k, side).p(0.0, d)
    c = k.to3(e, s, u)
    rot = Matrix.Rotation(math.radians(degrees), 4, "X" if side == "north" else "Y")
    for o in objs:
        o.matrix_world = Matrix.Translation(c) @ rot @ Matrix.Translation(-c) @ o.matrix_world
    return objs


# --- patterned glass ----------------------------------------------------------------------------------------------------

def glass_pattern(k, side, f0, f1, u0, u1, d0, d1, seed=1, bands=4, mats=("glass", "glass_dark")):
    """The port's patterned glass: zig-zag bands across a pane (f0..f1, u0..u1), each a thin plate standing through
    the pane (d0..d1, a hair beyond its faces) so that it shows on both sides; returns the plates."""
    W = port.Wall(k, side)
    rnd = random.Random(seed)
    out = []
    h = (u1 - u0) / bands
    n = 10
    for i in range(bands):
        base = u0 + (i + 0.5) * h + rnd.uniform(-0.15, 0.15) * h
        amp = h * rnd.uniform(0.18, 0.32)
        w0 = h * rnd.uniform(0.5, 0.68)
        ph = rnd.uniform(0.0, 1.0)
        top, bot = [], []
        for j in range(n + 1):
            f = f0 + (f1 - f0) * j / n
            z = abs(((j / n) * 2.0 + ph) % 2.0 - 1.0) * 2.0 - 1.0 # a zig-zag -1..1
            ut = base + amp * z
            ub = ut - w0 * (0.75 + 0.5 * abs(math.sin(j * 1.7 + i)))
            top.append((f, min(u1, max(u0, ut))))
            bot.append((f, min(u1, max(u0, ub))))
        pts = top + list(reversed(bot))
        o = 0.003 * (i % 2) # neighbouring bands overlap: never in the same planes
        out.append(W.prism(pts, d0 - o, d1 + o, mats[i % len(mats)], 0.0, "glass_band"))
    return out


def glass_wall(k, side, seed=28):
    """A wall of patterned blue glass (PORT02_28, _29): a pale frame round a pane SHEET_T thick, the zig-zag bands in
    it."""
    W = port.Wall(k, side)
    b = 0.05
    W.boxes([(0.0, b, 0.0, T, 0.0, 1.0), (1.0 - b, 1.0, 0.0, T, 0.0, 1.0)], "steel", 0.004, "post")
    W.boxes([(b - 0.004, 1.0 - b + 0.004, 0.003, T - 0.003, 1.0 - 0.06, 0.998),
             (b - 0.004, 1.0 - b + 0.004, 0.003, T - 0.003, 0.0, 0.04)], "steel_pale", 0.004, "rail")
    W.box(b - 0.002, 1.0 - b + 0.002, T * 0.35, T * 0.65, 0.036, 0.944, "steel_mid", 0.0, "pane")
    glass_pattern(k, side, b + 0.002, 1.0 - b - 0.002, 0.05, 0.93, T * 0.3, T * 0.7, seed, 3,
                  ("glass", "sheet", "glass"))


# --- the glass double doors -----------------------------------------------------------------------------------------------

POST = 0.06
LEAF = (POST + 0.004, 1.0 - POST - 0.004)
LEAF_TOP = 0.95


def door_frame(k, side, threshold=True):
    """The glass door's frame: bright cyan posts at both ends with a dark outer edge, a lintel over the leaf, a
    threshold strip on the floor and a catch on the free post (shut and open alike)."""
    W = port.Wall(k, side)
    W.boxes([(0.0, POST, -0.004, T + 0.004, 0.0, 1.0), (1.0 - POST, 1.0, -0.004, T + 0.004, 0.0, 1.0)],
            "trim", 0.005, "post")
    W.boxes([(0.003, 0.022, -0.008, T + 0.008, 0.003, 0.997), (1.0 - 0.022, 0.997, -0.008, T + 0.008, 0.003, 0.997)],
            "sheet_dark", 0.003, "post_edge")
    W.boxes([(POST - 0.01, 1.0 - POST + 0.01, 0.0, T, LEAF_TOP + 0.006, 0.996)], "sheet", 0.004, "lintel")
    W.boxes([(1.0 - POST - 0.022, 1.0 - POST + 0.01, -0.014, T + 0.014, 0.47, 0.53)], "trim_light", 0.004, "catch")
    if threshold:
        W.boxes([(POST - 0.01, 1.0 - POST + 0.01, -0.006, T + 0.006, 0.0, 0.014)], "sheet", 0.003, "sill")
    return W


def door_leaf(k, side, seed=24):
    """The glass leaf, built shut in the wall's line between the posts (port.door_leaf: a dark frame round it), its
    glass patterned, a pale pull bar at its free edge; returns all its parts (to swing it open)."""
    W = port.Wall(k, side)
    before = len(k.parts)
    f0, f1 = LEAF
    port.door_leaf(k, side, f0, f1, 0.02, LEAF_TOP, T, "glass", "trim")
    b = 0.03
    glass_pattern(k, side, f0 + b + 0.004, f1 - b - 0.004, 0.02 + b + 0.004, LEAF_TOP - b - 0.004, T * 0.25 - 0.003,
                  T * 0.75 + 0.003, seed, 5,
                  ("steel", "trim_light", "trim", "steel_mid", "trim_light"))
    # a pale motif in the middle and the pull bar at the free edge, through the glass on both faces
    fm = (f0 + f1) / 2 + 0.12
    W.boxes([(fm - 0.035, fm + 0.035, -0.002, T + 0.002, 0.42, 0.50)], "trim_light", 0.004, "motif")
    W.boxes([(f1 - 0.13, f1 - 0.045, -0.012, T + 0.012, 0.46, 0.50),
             (f0 + 0.05, f0 + 0.12, -0.008, T + 0.008, 0.46, 0.50)], "trim_light", 0.004, "handle")
    return new_parts(k, before)


# --- corrugated roofing -------------------------------------------------------------------------------------------------

def roof(k, height, along="e", pitch=0.0625, t=0.03, rib=0.022, e0=0.0, s0=0.0, e1=1.0, s1=1.0, lit="sheet_light",
         low="sheet"):
    """A corrugated roof sheet whose top lies at height(e, s) (a plane: a slope): its ribs run along "e" or "s" (down
    the slope), pitch apart, alternately raised (lit) and sunk (low), on a thin backing."""
    lit_q, low_q = [], []
    n = int(round(((s1 - s0) if along == "e" else (e1 - e0)) / pitch))
    for i in range(n):
        a = (s0 if along == "e" else e0) + i * pitch
        b = a + pitch
        if along == "e":
            q = [(e0, a), (e1, a), (e1, b), (e0, b)]
        else:
            q = [(a, s0), (b, s0), (b, s1), (a, s1)]
        up = rib if i % 2 == 0 else 0.0
        pts = [(e, s, height(e, s) - t) for e, s in q] + [(e, s, height(e, s) + up) for e, s in q]
        (lit_q if i % 2 == 0 else low_q).append(pts)
    hexas(k, lit_q, lit, 0.004, "roof_rib")
    hexas(k, low_q, low, 0.0, "roof_sheet")


def gable(k, height, face, pitch=0.0625, drop=0.035, d=0.03):
    """The corrugated sheet closing a roof's end under it: face "s" (the tile's south side) or "e" (its east side),
    upright strips pitch apart from the ground to just under the roof (height(e, s) - drop), alternately out (sheet)
    and in (sheet_dark)."""
    out, inn = [], []
    n = int(round(1.0 / pitch))
    for i in range(n):
        a, b = i * pitch, (i + 1) * pitch
        o = 0.0 if i % 2 == 0 else 0.006
        if face == "s":
            q0, q1 = 1.0 - d + o, 1.0 - o
            ends = [(a, q0), (b, q0), (b, q1), (a, q1)]
            tops = [height(a, 1.0), height(b, 1.0), height(b, 1.0), height(a, 1.0)]
        else:
            q0, q1 = 1.0 - d + o, 1.0 - o
            ends = [(q0, a), (q1, a), (q1, b), (q0, b)]
            tops = [height(1.0, a), height(1.0, a), height(1.0, b), height(1.0, b)]
        tops = [max(0.01, h - drop) for h in tops]
        if max(tops) <= 0.02:
            continue
        pts = [(e, s, 0.0) for e, s in ends] + [(e, s, h) for (e, s), h in zip(ends, tops)]
        (out if i % 2 == 0 else inn).append(pts)
    hexas(k, out, "sheet", 0.0, "gable")
    hexas(k, inn, "sheet_dark", 0.0, "gable")


# --- rubbish ----------------------------------------------------------------------------------------------------------

RUBBISH = ("scrap_paper", "navy", "office_light", "steel", "rust_orange", "sheet_dark", "scrap_red", "black",
           "trim", "cream_light")


def rubbish(k, e0, s0, e1, s1, u0, u_max, n=24, seed=1, mats=RUBBISH, size=(0.04, 0.085)):
    """A heap of scraps: crumpled paper, cans and wrappers in many colours, flattened lumps highest in the middle."""
    port.rubble(k, e0, s0, e1, s1, u_max, mats, n, seed, size, u0)


def plank(k, a, b, w, t, mat="wood_light", name="plank"):
    """A loose plank from a to b (tile points), w wide and t thick (tiles), lying flat-ish between them."""
    ea, sa, ua = a
    eb, sb, ub = b
    de, ds = eb - ea, sb - sa
    ln = math.hypot(de, ds) or 1.0
    ne, ns = -ds / ln * w / 2, de / ln * w / 2
    th = t * 2.0 / 2.4 # t in tiles, as levels
    q = [(ea + ne, sa + ns, ua), (eb + ne, sb + ns, ub), (eb - ne, sb - ns, ub), (ea - ne, sa - ns, ua)]
    pts = q + [(e, s, u + th) for e, s, u in q]
    return hexa(k, pts, mat, 0.004, name)


# --- the torn sheet wall --------------------------------------------------------------------------------------------------

def torn_sheet(k, side, seed=21):
    """A corrugated sheet wall torn off (PORT02_21, _23): a ragged stub along its foot, the rest of the sheet bent
    over into the tile low along the ground, a flap at its north-west end left leaning up; a few shards by it."""
    port.corrugated_wall(k, side, top=port.ragged(seed, 0.08, 0.04))
    foot = 0.06
    before = len(k.parts)
    port.corrugated_wall(k, side, holes=[(0.0, 0.3, 0.0, 2.0), (0.0, 1.0, 0.0, foot)],
                         top=port.ragged(seed + 1, 0.36, 0.07))
    tilt(k, new_parts(k, before), side, T / 2, foot, 74.0)
    before = len(k.parts)
    port.corrugated_wall(k, side, holes=[(0.3, 1.0, 0.0, 2.0), (0.0, 1.0, 0.0, foot)],
                         top=lambda f: 0.5 - 0.3 * f + 0.05 * math.sin(f * 40.0))
    tilt(k, new_parts(k, before), side, T / 2, foot, 46.0)
    W = port.Wall(k, side)
    rnd = random.Random(seed)
    for i in range(4):
        e, s, _ = W.p(rnd.uniform(0.35, 0.95), rnd.uniform(0.42, 0.62))
        port.chunk(k, e, s, 0.01, rnd.uniform(0.02, 0.035), ("sheet", "sheet_dark", "sheet_light")[i % 3],
                   seed * 10 + i, 0.25, "shard")


# --- goods and office furniture ---------------------------------------------------------------------------------------------

def bin_(k, e, s, r=0.28, h=0.5, full=False, seed=51):
    """A blue litter bin (PORT02_51, _52): a ribbed drum a little wider at its rim, a rolled lip, dark inside; full
    rubbish heaped out of its mouth."""
    k.turned(e, s, [(0.0, 0.0), (0.0, r * 0.88), (0.02, r * 0.9), (h - 0.05, r), (h - 0.012, r * 1.02),
                    (h - 0.012, r * 0.93), (h - 0.15, r * 0.9), (h - 0.15, 0.0)], "sheet_dark", 40, "bin")
    k.turned(e, s, [(h - 0.05, r * 1.0), (h - 0.04, r * 1.07), (h, r * 1.07), (h + 0.006, r * 1.0), (h + 0.006, r * 0.93),
                    (h - 0.01, r * 0.92)], "sheet", 40, "lip")
    n = 14
    for i in range(n):
        a = 2.0 * math.pi * (i + 0.5) / n
        c, sn = math.cos(a), math.sin(a)
        k.bar((e + c * r * 0.9, s - sn * r * 0.9, 0.03), (e + c * r * 0.995, s - sn * r * 0.995, h - 0.055), 0.012,
              "navy" if i % 2 else "sheet", 6, "rib")
    k.turned(e, s, [(h - 0.145, r * 0.89), (h - 0.145, 0.0)], "quay_abyss", 40, "inside")
    if full:
        rnd = random.Random(seed)
        rubbish(k, e - r * 0.8, s - r * 0.8, e + r * 0.8, s + r * 0.8, h - 0.04, h + 0.16, 22, seed)
        for i, mat in enumerate(("scrap_red", "scrap_paper", "steel", "scrap_red")):
            a = rnd.uniform(0, 2 * math.pi)
            port.chunk(k, e + math.cos(a) * r * 0.45, s + math.sin(a) * r * 0.45, h + 0.1 + 0.03 * i,
                       rnd.uniform(0.04, 0.06), mat, seed * 7 + i, 0.8, "scrap")


def desk_frame(k, broken=False):
    """A desk's frame of flat cyan steel: a leg at each end of its east side, each on a runner along the floor
    westward under the desk, a thick top over them; broken: the top gone, the legs snapped off low and bent, the
    runners left."""
    top = 0.42
    for s, h in ((0.2, 0.3), (0.9, 0.36)):
        k.block(0.12, s - 0.025, 0.0, 0.92, s + 0.025, 0.045, "office", 0.01, "runner")
        if not broken:
            k.block(0.76, s - 0.03, 0.04, 0.9, s + 0.03, top + 0.004, "office", 0.01, "leg")
        else:
            k.block(0.76, s - 0.03, 0.04, 0.9, s + 0.03, h * 0.6, "office", 0.01, "leg")
            o = k.block(0.76, s - 0.03, h * 0.6 - 0.03, 0.9, s + 0.03, h, "office", 0.01, "leg_bent")
            _lean(k, o, 0.83, s, h * 0.6, 35.0)
    if not broken:
        k.block(0.8, 0.225, top - 0.1, 0.86, 0.875, top - 0.04, "office", 0.008, "rail")
        k.block(0.03, 0.03, top, 0.97, 0.97, top + 0.1, "office", 0.015, "top")
        k.block(0.05, 0.05, top + 0.09, 0.95, 0.95, top + 0.104, "office_light", 0.004, "top_face")


def _lean(k, o, e, s, u, degrees):
    """Leans a part over westward about the level line along s through (e, s, u): a leg bent."""
    c = k.to3(e, s, u)
    o.matrix_world = Matrix.Translation(c) @ Matrix.Rotation(math.radians(-degrees), 4, "Y") @ \
        Matrix.Translation(-c) @ o.matrix_world


def cabinet(k, face):
    """A filing cabinet (PORT02_68, _69): a grey-blue steel case, its four drawers in two stacks on its face ("s" or
    "e"), each with a pale handle; a cyan lip round its top."""
    if face == "s":
        e0, s0, e1, s1 = 0.15, 0.28, 0.9, 0.9
    else:
        e0, s0, e1, s1 = 0.28, 0.15, 0.9, 0.9
    top = 0.9
    k.block(e0, s0, 0.0, e1, s1, top, "steel", 0.01, "case")
    k.block(e0 - 0.008, s0 - 0.008, top - 0.03, e1 + 0.008, s1 + 0.008, top + 0.012, "office", 0.006, "lip")
    k.block(e0 + 0.03, s0 + 0.03, top + 0.01, e1 - 0.03, s1 - 0.03, top + 0.016, "steel", 0.003, "lid")
    a0, a1 = (e0, e1) if face == "s" else (s0, s1)
    at = s1 if face == "s" else e1

    def box(f0, f1, d0, d1, u0, u1, mat, bevel, name):
        if face == "s":
            return (a0 + f0, at + d0, u0, a0 + f1, at + d1, u1)
        return (at + d0, a0 + f0, u0, at + d1, a0 + f1, u1)
    span = a1 - a0
    back = [box(0.03, span - 0.03, -0.003, 0.006, 0.04, top - 0.05, 0, 0, 0)]
    port.boxes(k, back, "trim", 0.0, "recess")
    fronts, handles = [], []
    cols = 2
    rows = 4
    cw = (span - 0.06) / cols
    rh = (top - 0.09) / rows
    for c in range(cols):
        for r in range(rows):
            f0 = 0.03 + c * cw + 0.02
            f1 = 0.03 + (c + 1) * cw - 0.02
            u0 = 0.04 + r * rh + 0.018
            u1 = 0.04 + (r + 1) * rh - 0.018
            fronts.append(box(f0, f1, 0.003, 0.014, u0, u1, 0, 0, 0))
            fm = (f0 + f1) / 2
            handles.append(box(f0 + 0.03, f1 - 0.03, 0.011, 0.026, u1 - 0.055, u1 - 0.03, 0, 0, 0))
    port.boxes(k, fronts, "steel", 0.005, "drawer")
    port.boxes(k, [box(-0.006, 0.026, -0.004, 0.02, 0.0, top - 0.03, 0, 0, 0),
                   box(span - 0.026, span + 0.006, -0.004, 0.02, 0.0, top - 0.03, 0, 0, 0)], "trim", 0.004, "edge")
    port.boxes(k, handles, "trim_light", 0.004, "handle")


def rubbish_box(k, e0=0.24, s0=0.24, e1=0.86, s1=0.86, h=0.42, seed=53):
    """An open box of rough planks (PORT02_53): the south side ochre, the east weathered, pink shipping marks on both,
    heaped above its rim with rubbish and a stick poking out."""
    t = 0.03
    k.block(e0 + 0.01, s0 + 0.01, 0.0, e1 - 0.01, s1 - 0.01, 0.03, "wood_dark", 0.004, "bottom")
    k.block(e0, s1 - t, 0.0, e1, s1, h, "wood_light", 0.006, "south")
    k.block(e1 - t, s0, 0.004, e1 + 0.003, s1 - t - 0.003, h - 0.004, "wood_grey", 0.006, "east")
    k.block(e0, s0, 0.004, e1 - t - 0.003, s0 + t, h - 0.004, "wood", 0.006, "north")
    k.block(e0, s0 + t + 0.003, 0.004, e0 + t, s1 - t - 0.003, h - 0.004, "wood", 0.006, "west")
    # plank seams across the sides
    seams = []
    for u in (h / 3, 2 * h / 3):
        seams.append((e0 + 0.01, s1 - 0.002, u - 0.006, e1 - 0.01, s1 + 0.004, u + 0.006))
        seams.append((e1 - 0.002, s0 + 0.01, u - 0.006, e1 + 0.008, s1 - t - 0.01, u + 0.006))
    port.boxes(k, seams, "wood_dark", 0.0, "seam")
    # the pink marks: a bar and a block on each side
    marks = [(e0 + 0.08, s1 - 0.001, 0.12, e0 + 0.3, s1 + 0.007, 0.2), (e0 + 0.12, s1 - 0.001, 0.24, e0 + 0.22, s1 + 0.007, 0.32),
             (e1 + 0.001, s0 + 0.12, 0.1, e1 + 0.01, s0 + 0.36, 0.17), (e1 + 0.001, s0 + 0.2, 0.22, e1 + 0.01, s0 + 0.3, 0.3)]
    port.boxes(k, marks, "paper_pink", 0.0, "mark")
    rubbish(k, e0 + 0.02, s0 + 0.02, e1 - 0.02, s1 - 0.02, h - 0.06, h + 0.26, 40, seed,
            ("office_light", "trim", "navy", "sheet_dark", "scrap_paper", "trim_light", "rust_orange", "sheet"))
    k.bar((e0 + 0.35, s0 + 0.3, h - 0.05), (e0 + 0.38, s0 + 0.28, h + 0.32), 0.016, "brick_light", 6, "stick")


def shell(k, e, s, r0, r1, a0, a1, u0, u1, mat="office", n=12, name="shell"):
    """A curved upright shell (a chair's back): the ring between radii r0 and r1 about (e, s), from angle a0 to a1
    (radians from south, toward east), u0 up to u1, its top rounded down at the ends; one smooth piece."""
    bm = bmesh.new()
    rows = []
    for i in range(n + 1):
        a = a0 + (a1 - a0) * i / n
        x = (i / n) * 2.0 - 1.0
        top = u0 + (u1 - u0) * (1.0 - 0.25 * x * x)
        ring = []
        for r, u in ((r0, u0), (r1, u0), (r1, top), (r0, top)):
            ring.append(bm.verts.new(k.to3(e + r * math.sin(a), s + r * math.cos(a), u)))
        rows.append(ring)
    for ra, rb in zip(rows, rows[1:]):
        for j in range(4):
            bm.faces.new((ra[j], ra[(j + 1) % 4], rb[(j + 1) % 4], rb[j]))
    bm.faces.new(list(reversed(rows[0])))
    bm.faces.new(rows[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return k._obj(name, bm, mat, True, 0.01, 2)
