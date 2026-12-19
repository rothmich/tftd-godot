"""Builders shared by the quay's blocks, steps and dock floors (PORT01_01..25, 73, 74 and the pier PORT02_72) that the
port's own helper (shared/port.py) has no family for: the stepped quay, a joint across a quay block's top, the grooved
and the railed dock floors, the seabed's silt and sea grass, and the wrecked quay floor. Not a part itself (its name
starts with an underscore): a piece loads it under the module name "port_batch1" with load(), passing in the port
helper it has already loaded:

    b1 = load(port)
"""
import math, random
import bmesh
from mathutils import Vector, Matrix


def materials(k):
    """Colours the port's palette has no name for (the seabed's silt and grass, the pier's dark planking, the
    roadway's grooves, a girder's pale paint)."""
    m = k.material
    m("silt", (80, 93, 89), 0.0, 0.9)              # 505d59: grey-green silt on the seabed
    m("silt_grey", (91, 99, 87), 0.0, 0.9)         # 5b6357
    m("silt_teal", (45, 98, 109), 0.0, 0.85)       # 2d626d
    m("silt_blue", (34, 83, 116), 0.0, 0.85)       # 225374
    m("tarmac_dark", (50, 49, 69), 0.0, 0.9)       # 323145: a rail's groove
    m("tarmac_deep", (38, 47, 86), 0.0, 0.9)       # 262f56
    m("plank_blue", (50, 68, 125), 0.0, 0.8)       # 32447d: the pier's sodden planking
    m("plank_navy", (53, 60, 100), 0.0, 0.85)      # 353c64
    m("girder", (203, 211, 215), 0.4, 0.4)         # cbd3d7: a fallen girder's pale paint


# --- the quay --------------------------------------------------------------------------------------------------------

def top_joint(k, port, s, u_top, e0=0.0, e1=1.0, down_to=0.27):
    """A joint across a quay block's top along e at s (a dark groove, its south arris lit), running on down the east
    face to the band."""
    k.block(e0 + 0.004, s - 0.014, u_top - 0.012, e1 - 0.004, s + 0.014, u_top + 0.002, "quay_dark", 0.0, "joint")
    k.block(e0 + 0.004, s + 0.014, u_top - 0.006, e1 - 0.004, s + 0.03, u_top + 0.003, "quay_edge", 0.0, "joint_lip")
    k.block(e1 - 0.006, s - 0.012, down_to, e1 + 0.006, s + 0.012, u_top - 0.02, "quay_dark", 0.0, "joint")


def steps(k, port, base, rise, n, up="n", e0=0.0, s0=0.0, e1=1.0, s1=1.0, band_faces="e", seed=1, broken=False):
    """A flight of quay steps on a footprint: n steps rising toward up ("n" or "w") from base (the floor or a half
    block's top) by rise each, each step a column of blue concrete from base up to its tread, a lit nosing at its
    front edge; the pale stone band round the foot of the tall columns' named faces where they reach it. broken: the
    nosings chipped and a few lumps fallen off."""
    rnd = random.Random(seed)
    gap = 0.004
    depth = ((s1 - s0) if up == "n" else (e1 - e0)) / n
    for i in range(n):
        top = base + rise * (i + 1)
        # step i counted from the front (the low end): its stretch along the rise
        if up == "n":
            a, b = s1 - depth * (i + 1), s1 - depth * i
            fp = (e0, a + gap, e1, b - (gap if i > 0 else 0.0))
        else:
            a, b = e1 - depth * (i + 1), e1 - depth * i
            fp = (a + gap, s0, b - (gap if i > 0 else 0.0), s1)
        x0, y0, x1, y1 = fp
        k.block(x0, y0, base + (0.003 if base > 0 else 0.0), x1, y1, top, "quay", 0.008, "step")
        # the nosing: a lit lip along the tread's front edge
        if up == "n":
            nos = (x0 + 0.004, y1 - 0.035, top - 0.02, x1 - 0.004, y1 + 0.006, top + 0.004)
        else:
            nos = (x1 - 0.035, y0 + 0.004, top - 0.02, x1 + 0.006, y1 - 0.004, top + 0.004)
        if broken and rnd.random() < 0.6:
            # a chipped nosing: pieces of it, the gaps showing the concrete under
            if up == "n":
                cuts = sorted(rnd.uniform(nos[0], nos[3]) for _ in range(2))
                parts = [(nos[0], cuts[0] - 0.05), (cuts[1] + 0.05, nos[3])]
                for p0, p1 in parts:
                    if p1 - p0 > 0.04:
                        k.block(p0, nos[1], nos[2], p1, nos[4], nos[5], "quay_edge", 0.004, "nosing")
            else:
                cuts = sorted(rnd.uniform(nos[1], nos[4]) for _ in range(2))
                parts = [(nos[1], cuts[0] - 0.05), (cuts[1] + 0.05, nos[4])]
                for p0, p1 in parts:
                    if p1 - p0 > 0.04:
                        k.block(nos[0], p0, nos[2], nos[3], p1, nos[5], "quay_edge", 0.004, "nosing")
        else:
            k.block(*nos, "quay_edge", 0.004, "nosing")
        # the band round the foot of a column tall enough to carry it (only on its own faces, clipped below its top)
        # (each course of the quay counts from u = 0 by half levels, as port.quay_block lays them)
        foot = math.floor(base / port.QUAY_COURSE + 1e-6) * port.QUAY_COURSE
        if band_faces and top > foot + port.QUAY_BAND[1] + 0.05:
            port.band(k, x0, y0, x1, y1, foot + port.QUAY_BAND[0], foot + port.QUAY_BAND[1], band_faces, seed * 17 + i)
    if broken:
        for i in range(5):
            port.chunk(k, rnd.uniform(e0 + 0.1, e1 - 0.1), rnd.uniform(s0 + 0.1, s1 - 0.1), base + 0.02,
                       rnd.uniform(0.02, 0.035), ("quay", "quay_dark", "quay_edge")[i % 3], seed * 77 + i, 0.6, "chip")


def sea_block(k, port, crater=False, seed=1, weeds=110):
    """A block of the sea wall a level high (PORT01_24, _25): the quay block of PORT01_06, but its lower course is
    bare of the stone band, streaked dark and grown over from its foot with a thick fringe of weed; crater: blown in
    from the top as quay_block's."""
    rnd = random.Random(seed)
    port.quay_block(k, 1.0, faces="", crater=crater, seed=seed)
    c = port.QUAY_COURSE
    port.band(k, 0.0, 0.0, 1.0, 1.0, c + port.QUAY_BAND[0], c + port.QUAY_BAND[1], "nsew", seed * 31 + 1)
    # dark streaks down the lower course's south and east faces, where the sea has stained it
    for i in range(18):
        f = rnd.uniform(0.03, 0.95)
        w = rnd.uniform(0.02, 0.05)
        u1 = rnd.uniform(0.3, c - 0.03)
        if i % 2 == 0:
            k.block(f, 1.0 - 0.004, 0.0, f + w, 1.006, u1, "quay_dark", 0.0, "stain")
        else:
            k.block(1.0 - 0.004, f, 0.0, 1.006, f + w, u1, "quay_dark", 0.0, "stain")
    # a mat of weed along the foot, and blades growing up from it
    for i in range(40):
        f = rnd.uniform(0.0, 1.0)
        e, s = (f, 1.0 + 0.01) if i % 2 == 0 else (1.0 + 0.01, f)
        port.chunk(k, e, s, rnd.uniform(0.02, 0.06), rnd.uniform(0.025, 0.04),
                   ("weed", "weed_light", "weed_light", "weed_dark")[i % 4], seed * 400 + i, 0.8, "weed_mat")
    for i in range(weeds):
        side = i % 2
        f = rnd.uniform(0.0, 1.0)
        e, s = (f, 1.0 + 0.012) if side == 0 else (1.0 + 0.012, f)
        h = rnd.uniform(0.12, 0.4)
        lean = rnd.uniform(-0.03, 0.03)
        out = rnd.uniform(0.0, 0.012)
        if side == 0:
            pts = [(e, s, 0.0), (e + lean, s + out, h * 0.5), (e + lean * 2, s + out * 0.5, h)]
        else:
            pts = [(e, s, 0.0), (e + out, s + lean, h * 0.5), (e + out * 0.5, s + lean * 2, h)]
        k.pipe(pts, rnd.uniform(0.009, 0.015), ("weed", "weed_light", "weed_light", "weed_dark")[i % 4], "weed")


# --- dock floors -----------------------------------------------------------------------------------------------------

def stripe(k, port, a, b, w=0.08, top=0.01):
    """A straight painted stripe w wide from (e, s) a to b, laid over the floor's rough top (top: its underside)."""
    (ea, sa), (eb, sb) = a, b
    dx, dy = eb - ea, sb - sa
    ln = math.hypot(dx, dy)
    nx, ny = -dy / ln * w / 2, dx / ln * w / 2
    return port.marking(k, [(ea + nx, sa + ny), (eb + nx, sb + ny), (eb - nx, sb - ny), (ea - nx, sa - ny)], top=top)


def gravel(k, port, seed, mats, n=220, size=(0.018, 0.04), top=0.0, squash=0.35, area=(0.02, 0.02, 0.98, 0.98),
           name="gravel"):
    """Many small rough lumps lying close over an area, their tops about u = top: a stony, pitted surface. Built as
    one mesh for each material (not a part for each lump)."""
    rnd = random.Random(seed)
    meshes = {m: bmesh.new() for m in mats}
    e0, s0, e1, s1 = area
    for i in range(n):
        bm = meshes[mats[rnd.randrange(len(mats))]]
        sz = rnd.uniform(*size)
        r = bmesh.ops.create_cube(bm, size=1.0)
        sx, sy = sz * 2 * rnd.uniform(0.7, 1.3), sz * 2 * rnd.uniform(0.7, 1.3)
        sz_ = sz * 2 * squash * rnd.uniform(0.6, 1.2)
        rot = Matrix.Rotation(rnd.uniform(0, math.pi), 4, "Z") @ Matrix.Rotation(rnd.uniform(-0.25, 0.25), 4, "X")
        c = k.to3(rnd.uniform(e0, e1), rnd.uniform(s0, s1), top - sz * squash * rnd.uniform(0.4, 1.0))
        for v in r["verts"]:
            q = Vector((v.co.x * sx * rnd.uniform(0.8, 1.15), v.co.y * sy * rnd.uniform(0.8, 1.15),
                        v.co.z * sz_ * rnd.uniform(0.8, 1.15))) * 2.0  # tiles to map units (a tile is 2 across)
            q.z *= 1.2  # a level is 2.4 high
            v.co = (rot @ q.to_4d()).to_3d() + c
    for m, bm in meshes.items():
        if bm.verts:
            bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
            k._obj(name, bm, m, True, 0.006, 2)
        else:
            bm.free()


def worn_seabed(k, port, seed):
    """The dark rough dock concrete the road markings are painted on (PORT01_08..14): a dark slab, its top broken up
    by pitted lumps in the seabed's three blues."""
    port.slab(k, "quay_deep", top=-0.008)
    gravel(k, port, seed, ("quay_deep", "quay_dark", "quay_abyss", "quay_joint", "quay_dark", "quay_deep", "quay"),
           n=210, top=-0.002)


def grooved(k, port, pitch=0.125, seed=1):
    """Grooved concrete (PORT01_15): flat-topped ribs along e, pitch apart, their north arrises lit, dark grooves
    between them."""
    port.slab(k, "quay_abyss", top=-0.016)
    n = int(round(1.0 / pitch))
    for i in range(n):
        s = (i + 0.5) * pitch
        a, b = s - pitch * 0.3, s + pitch * 0.3
        k.block(0.004, a, -0.03, 0.996, b, -0.002, "quay_dark", 0.006, "rib")
        k.block(0.007, a + 0.006, -0.008, 0.993, a + pitch * 0.22, 0.0, "quay", 0.004, "rib_top")
        k.block(0.01, a - 0.002, -0.014, 0.99, a + 0.008, -0.004, "quay_joint", 0.0, "rib_arris")


def clip_line(c, d):
    """The part inside the tile of the line through point c in direction d: two (e, s) points, or None."""
    lo, hi = -1e9, 1e9
    for p, v in ((c[0], d[0]), (c[1], d[1])):
        if abs(v) < 1e-9:
            if not 0.0 <= p <= 1.0:
                return None
            continue
        t0, t1 = (0.0 - p) / v, (1.0 - p) / v
        lo, hi = max(lo, min(t0, t1)), min(hi, max(t0, t1))
    if hi - lo < 1e-3:
        return None
    return (c[0] + d[0] * lo, c[1] + d[1] * lo), (c[0] + d[0] * hi, c[1] + d[1] * hi)


def rail(k, port, a, b, top=0.0, dz=0.0):
    """A tram rail let into the roadway from a to b: a dark groove with the steel rail's head beside it."""
    (ea, sa), (eb, sb) = a, b
    dx, dy = eb - ea, sb - sa
    ln = math.hypot(dx, dy)
    nx, ny = -dy / ln, dx / ln

    def strip(o0, o1, mat, h, name):
        pts = [(ea + nx * o0, sa + ny * o0), (eb + nx * o0, sb + ny * o0), (eb + nx * o1, sb + ny * o1),
               (ea + nx * o1, sa + ny * o1)]
        k.prism(pts, top - 0.006 + dz, top + h + dz, mat, 0.0, name)
    strip(-0.04, 0.0, "tarmac_dark", 0.002, "groove")
    strip(0.0, 0.022, "rail_steel", 0.006, "rail")
    strip(0.022, 0.04, "tarmac_light", 0.003, "rail_edge")


def silt(k, port, seed, grass=170, top=0.02):
    """The seabed's grey-green silt with sea grass (PORT01_17, _18; not lifted): a slab to top, its face mottled with
    lumps of silt in greys, teals and blues, and tufts of short thin blades leaning about all over it."""
    rnd = random.Random(seed)
    k.block(0.0, 0.0, top - 0.04, 1.0, 1.0, top - 0.006, "silt", 0.004, "silt")
    gravel(k, port, seed, ("silt", "silt_grey", "silt_teal", "silt_blue", "weed_dark", "silt_teal", "silt_blue"), n=380,
           size=(0.025, 0.05), top=top, squash=0.3, name="silt_lump")
    blades = ("weed_dark", "silt_teal", "weed", "silt_blue", "weed_dark", "silt_grey")
    for i in range(grass):
        e, s = rnd.uniform(0.03, 0.97), rnd.uniform(0.03, 0.97)
        h = rnd.uniform(0.04, 0.11) if rnd.random() < 0.85 else rnd.uniform(0.11, 0.16)
        le, ls = rnd.uniform(-0.025, 0.025), rnd.uniform(-0.025, 0.025)
        k.bar((e, s, top - 0.01), (e + le, s + ls, top + h), rnd.uniform(0.005, 0.009), blades[i % len(blades)], 5,
              "blade")


def wrecked_quay(k, port, seed, girder_e, planks, top=0.0):
    """A wrecked quay floor (PORT01_73, _74): the dark seabed under, broken slabs of the blue paving and bits of pale
    steel lying about it, wooden planks [(e0, s0, e1, s1)] thrown down over the rubble, and a fallen pale girder
    lying along s at girder_e."""
    rnd = random.Random(seed)
    port.slab(k, "quay_abyss", top=top - 0.008)
    gravel(k, port, seed, ("quay_abyss", "quay_deep", "quay_dark", "quay_abyss", "quay_joint"), n=170,
           size=(0.02, 0.045), top=top - 0.002)
    gravel(k, port, seed + 1, ("steel_mid", "steel", "steel_deep", "steel_pale"), n=45, size=(0.015, 0.03),
           top=top + 0.006, squash=0.5, name="scrap")
    # the planks, each a little tilted, in two shades, their grain in lines along them
    for j, (e0, s0, e1, s1) in enumerate(planks):
        along_e = (e1 - e0) >= (s1 - s0)
        lift = rnd.uniform(0.004, 0.012)
        o = k.block(e0, s0, top + lift, e1, s1, top + lift + 0.025, ("wood_light", "wood", "rust_orange")[j % 3],
                    0.006, "plank")
        for g in range(2):
            f = 0.33 + 0.34 * g
            if along_e:
                gs = s0 + (s1 - s0) * f
                k.block(e0 + 0.02, gs - 0.004, top + lift + 0.024, e1 - 0.02, gs + 0.004, top + lift + 0.028,
                        "wood_dark", 0.0, "grain")
            else:
                ge = e0 + (e1 - e0) * f
                k.block(ge - 0.004, s0 + 0.02, top + lift + 0.024, ge + 0.004, s1 - 0.02, top + lift + 0.028,
                        "wood_dark", 0.0, "grain")
    # the girder: an I-section along s resting on the rubble, its pale top flange lit, its web in steel
    e = girder_e
    k.block(e - 0.062, 0.004, top + 0.004, e + 0.062, 0.996, top + 0.026, "steel_mid", 0.004, "flange")
    k.block(e - 0.016, 0.004, top + 0.026, e + 0.016, 0.996, top + 0.1, "steel", 0.004, "web")
    k.block(e - 0.07, 0.004, top + 0.1, e + 0.07, 0.996, top + 0.128, "girder", 0.006, "flange")
