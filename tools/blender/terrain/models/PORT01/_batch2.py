"""Builders shared by the port's gantry, crane cab, steel stairs and rubble heaps (PORT01_26..37, 60..72, PORT02_56..59),
beyond what shared/port.py has. Not a part itself (its name does not start with a number): the pieces load it under
the module name "port_batch2":

    _spec2 = importlib.util.spec_from_file_location("port_batch2", os.path.join(
        os.path.dirname(os.path.abspath(__file__)), "..", "PORT01", "_batch2.py"))
    b2 = importlib.util.module_from_spec(_spec2)
    _spec2.loader.exec_module(b2)

It loads shared/port.py itself (as "port_shared_b2") for its boxes and chunks; the pieces still call port.materials(k).
"""
import importlib.util, math, os, random
from mathutils import Matrix, Vector

_spec = importlib.util.spec_from_file_location("port_shared_b2", os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "..", "..", "shared", "port.py"))
port = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(port)


def tilt(k, objs, axis, degrees, about):
    """Turns parts about a line through the tile point about (e, s, u) along axis "e", "s" or "u"."""
    c = k.to3(*about)
    v = {"e": Vector((1, 0, 0)), "s": Vector((0, -1, 0)), "u": Vector((0, 0, 1))}[axis]
    m = Matrix.Translation(c) @ Matrix.Rotation(math.radians(degrees), 4, v) @ Matrix.Translation(-c)
    for o in objs:
        if o is not None:
            o.matrix_world = m @ o.matrix_world
    return objs


# --- the gantry's lattice legs --------------------------------------------------------------------------------------

def leg(k, e, s, a=0.075, u0=0.0, u1=1.0, angle="cream_light", core="teal", stud="trim_light", cap="steel_pale",
        studs=True, top=None):
    """One of a tower's legs: a square lattice column 2a across at (e, s), four pale angle posts round a dark core,
    a row of small pale studs up its south and east faces, a grey cap on its top. top: a broken top (u where each of
    the four angles ends: a list of four, NW, NE, SW, SE), then no cap."""
    w = a * 0.55 # an angle post's width
    k.block(e - a + 0.012, s - a + 0.012, u0, e + a - 0.012, s + a - 0.012, (u1 - 0.01) if top is None else max(top) - 0.06,
            core, 0.0, "leg_core")
    tops = top or [u1 - 0.004] * 4
    for i, (ce, cs) in enumerate(((-1, -1), (1, -1), (-1, 1), (1, 1))):
        x0 = e - a if ce < 0 else e + a - w
        y0 = s - a if cs < 0 else s + a - w
        k.block(x0, y0, u0, x0 + w, y0 + w, tops[i], angle, 0.008, "leg_angle")
    if studs:
        n = 9
        for i in range(n):
            u = u0 + (u1 - u0) * (i + 0.5) / n
            if top is not None and u > min(top) - 0.05:
                continue
            k.block(e - 0.018, s + a - 0.006, u - 0.016, e + 0.018, s + a + 0.006, u + 0.016, stud, 0.0, "stud")
            k.block(e + a - 0.006, s - 0.018, u - 0.016, e + a + 0.006, s + 0.018, u + 0.016, stud, 0.0, "stud")
    if top is None and cap:
        k.block(e - a - 0.006, s - a - 0.006, u1 - 0.004, e + a + 0.006, s + a + 0.006, u1 + 0.03, cap, 0.008, "leg_cap")


def tower(k, inset=0.075, a=0.085, brace=0.02, brace_mat="teal", ring_mat="mint", seed=0, wreck=False):
    """The gantry's lattice tower a level high (PORT01_26): a lattice leg at each corner of the tile, each face braced
    by two stacked crosses, a ring of struts at the top and the middle. wreck: the same tower knocked about (PORT01_27):
    its legs torn off at the top in rust, braces gone or snapped, the steel dark."""
    rnd = random.Random(seed)
    lo, hi = inset, 1.0 - inset
    corners = ((lo, lo), (hi, lo), (lo, hi), (hi, hi))
    for i, (e, s) in enumerate(corners):
        if wreck:
            base = rnd.uniform(0.94, 0.99)
            top = [base + rnd.uniform(-0.04, 0.0) for _ in range(4)]
            leg(k, e, s, a, angle="sheet", core="navy", stud="trim_light", top=top)
            # the torn top: a rusty jagged plate bent over the leg's end, flakes of rust round it
            k.block(e - a - 0.01, s - a - 0.01, min(top) - 0.01, e + a + 0.01, s + a + 0.01, min(top) + 0.025,
                    "wood_light", 0.008, "torn")
            for j in range(4):
                port.chunk(k, e + rnd.uniform(-a, a), s + rnd.uniform(-a, a), max(top) - 0.01,
                           0.035, ("rust_orange", "rust", "rust_orange", "rust_brown")[j], seed * 100 + i * 10 + j, 0.6,
                           "torn")
        else:
            leg(k, e, s, a)
    edges = (((lo, lo), (hi, lo)), ((lo, hi), (hi, hi)), ((lo, lo), (lo, hi)), ((hi, lo), (hi, hi)))
    bays = ((0.0, 0.5), (0.5, 1.0))
    for (p, q) in edges:
        # the braces run between the legs' inner faces, a little in from the face line so they cross behind the angles
        for b0, b1 in bays:
            for a0, a1 in ((p, q), (q, p)):
                if wreck and rnd.random() < 0.12:
                    continue
                u0, u1 = b0 + 0.04, b1 - 0.04
                if wreck and rnd.random() < 0.12: # snapped: a stub hanging from one end
                    t = rnd.uniform(0.3, 0.6)
                    u1 = u0 + (u1 - u0) * t
                    a1 = (a0[0] + (a1[0] - a0[0]) * t, a0[1] + (a1[1] - a0[1]) * t)
                k.bar((a0[0], a0[1], u0), (a1[0], a1[1], u1), brace, brace_mat, 8, "brace")
        for u in (0.5, 0.965):
            if wreck and u > 0.9 and rnd.random() < 0.5:
                continue
            k.bar((p[0], p[1], u), (q[0], q[1], u), brace * 1.25, "teal" if wreck else ring_mat, 8, "ring")


# --- box girders ----------------------------------------------------------------------------------------------------

BURNT = {"core": "navy", "rail": "teal_dark", "groove": "navy", "rivet": "teal", "foot": "navy"}


def girder(k, along, at, f0, f1, u_top, w=0.15, h=0.24, seed=0, burnt=(), mats=None):
    """A box girder lying along "e" or "s" (at: its middle line's s or e), from f0 to f1, its top at u_top: mint sides
    with teal stiffeners and pale rivets, a top of two cream rails either side of a dark blue groove, a teal foot.
    burnt [(f0, f1, sag)]: stretches scorched dark by fire, each sagging sag levels in its middle (a damaged beam);
    they are built as pieces of their own, a hair apart."""
    cuts = sorted(burnt)
    pieces, f = [], f0
    for a, b, sag in cuts:
        if a > f + 0.01:
            pieces.append((f, a - 0.002, None, 0.0))
        pieces.append((max(f, a) + 0.002, min(f1, b) - 0.002, BURNT, sag))
        f = b
    if f < f1 - 0.01:
        pieces.append((f + (0.002 if cuts else 0.0), f1, None, 0.0))
    rnd = random.Random(seed)
    for a, b, m, sag in pieces:
        if sag <= 0.0:
            _girder(k, along, at, a, b, u_top, w, h, rnd, m or mats or {})
        else: # a sagging stretch: two halves, each tipped down toward the middle
            mid = (a + b) / 2
            for p0, p1, sign in ((a, mid - 0.002, 1), (mid + 0.002, b, -1)):
                before = len(k.parts)
                _girder(k, along, at, p0, p1, u_top - sag * 0.5, w, h, rnd, m or mats or {})
                pivot = p0 if sign > 0 else p1
                deg = math.degrees(math.atan2(sag * 2.4, (p1 - p0) * 2.0)) * (1 if along == "s" else -1) * sign
                about = (pivot, at, u_top - sag * 0.5) if along == "e" else (at, pivot, u_top - sag * 0.5)
                tilt(k, k.parts[before:], "s" if along == "e" else "e", deg, about)


def _girder(k, along, at, f0, f1, u_top, w, h, rnd, m):
    core, rail, groove, rivet, foot = (m.get("core", "mint"), m.get("rail", "cream_light"), m.get("groove", "navy"),
                                       m.get("rivet", "cream_light"), m.get("foot", "teal"))

    def B(a0, a1, c0, c1, u0, u1, mat, bevel=0.006, name="girder"):
        if along == "e":
            return k.block(a0, c0, u0, a1, c1, u1, mat, bevel, name)
        return k.block(c0, a0, u0, c1, a1, u1, mat, bevel, name)
    c0, c1 = at - w / 2, at + w / 2
    B(f0 + 0.005, f1 - 0.005, c0 + 0.006, c1 - 0.006, u_top - h + 0.02, u_top - 0.03, core, 0.008, "girder_web")
    rw = w * 0.36
    B(f0 + 0.002, f1 - 0.002, c0 - 0.004, c0 + rw, u_top - 0.04, u_top, rail, 0.006, "girder_rail")
    B(f0 + 0.002, f1 - 0.002, c1 - rw, c1 + 0.004, u_top - 0.04, u_top, rail, 0.006, "girder_rail")
    B(f0 + 0.004, f1 - 0.004, c0 + rw, c1 - rw, u_top - 0.055, u_top - 0.014, groove, 0.0, "girder_groove")
    B(f0 + 0.002, f1 - 0.002, c0 - 0.004, c1 + 0.004, u_top - h, u_top - h + 0.03, foot, 0.006, "girder_foot")
    n = max(1, int(round((f1 - f0) / 0.125)))
    for i in range(1, n):
        f = f0 + (f1 - f0) * i / n
        B(f - 0.008, f + 0.008, c0 - 0.002, c1 + 0.002, u_top - h + 0.034, u_top - 0.044, foot, 0.0, "stiffener")
    for i in range(n):
        f = f0 + (f1 - f0) * (i + rnd.uniform(0.3, 0.7)) / n
        u = u_top - h + 0.03 + (h - 0.07) * rnd.uniform(0.3, 0.7)
        for c, sgn in ((c0, -1), (c1, 1)):
            B(f - 0.015, f + 0.015, c + 0.006 * sgn - 0.004, c + 0.006 * sgn + 0.004, u - 0.018, u + 0.018,
              rivet, 0.0, "rivet")


# the gantry's girders in a bay running east-west (PORT01_28), as (at, top, width): two pairs, high and low
BAY = ((0.205, 0.97, 0.21), (0.9, 0.94, 0.2), (0.185, 0.40, 0.21), (0.9, 0.28, 0.2))


def bay(k, along="e", burnt=None, seed=0, skip=()):
    """The four girders of a gantry bay along e (PORT01_28) or, the same mirrored, along s (PORT01_30); burnt: a list
    of four burnt lists (see girder()) for a damaged bay."""
    for i, (at, top, w) in enumerate(BAY):
        if i in skip:
            continue
        girder(k, along, at, 0.0, 1.0, top, w=w, h=0.16, seed=seed * 10 + i, burnt=(burnt[i] if burnt else ()))


def junction(k, e0, s0, e1, s1, u0, u1, wreck=False, seed=0):
    """The girders' junction box (PORT01_32): a cream block, four big grey bolted pads on its south side, a chequered
    grille low on its east side, a pale lid. wreck (PORT01_33): scorched dark blue and crushed lower."""
    body, lid, pad, chk = (("navy", "trim", "steel_pale", ("teal", "navy")) if wreck else
                           ("cream_light", "cream", "steel_pale", ("mint", "cream_light")))
    k.block(e0, s0, u0, e1, s1, u1 - 0.03, body, 0.01, "junction")
    k.block(e0 - 0.008, s0 - 0.008, u1 - 0.03, e1 + 0.008, s1 + 0.008, u1, lid, 0.008, "junction_lid")
    pw, ph = 0.11, min(0.09, (u1 - u0) * 0.2)
    for fe in (0.28, 0.72):
        for fu in (0.27, 0.71):
            e, u = e0 + (e1 - e0) * fe, u0 + (u1 - u0) * fu
            k.block(e - pw, s1 - 0.004, u - ph, e + pw, s1 + 0.01, u + ph, pad, 0.006, "pad")
            for i, de in enumerate((-0.5, 0.5)):
                for j, du in enumerate((-0.5, 0.5)):
                    if (i + j) % 2 == 0:
                        k.block(e + de * pw - 0.045, s1 + 0.008, u + du * ph - 0.035, e + de * pw + 0.045, s1 + 0.016,
                                u + du * ph + 0.035, "steel", 0.0, "pad_square")
    if wreck: # the lid burst and buckled: torn plates of it tipped up, scorched lumps and cream flakes on top
        rnd = random.Random(seed or 33)
        for i in range(5):
            e, s = rnd.uniform(e0 + 0.08, e1 - 0.12), rnd.uniform(s0 + 0.06, s1 - 0.14)
            pl = k.block(e, s, u1 + 0.004, e + rnd.uniform(0.12, 0.22), s + rnd.uniform(0.1, 0.18), u1 + 0.024,
                         ("trim", "teal", "navy", "trim_light", "teal_dark")[i], 0.004, "lid_torn")
            tilt(k, [pl], ("e", "s")[i % 2], rnd.uniform(-22, 22), (e, s, u1))
        for i in range(14):
            port.chunk(k, rnd.uniform(e0 + 0.05, e1 - 0.05), rnd.uniform(s0 + 0.05, s1 - 0.05), u1 + 0.02,
                       rnd.uniform(0.025, 0.05), ("cream_light", "mint", "navy", "teal", "quay_deep")[i % 5],
                       (seed or 33) * 50 + i, 0.5, "scrap")
    n, rows = 5, 4
    a0, a1 = s0 + (s1 - s0) * 0.45, s1 - 0.04
    b0, b1 = u0 + 0.04, u0 + (u1 - u0) * 0.6
    for i in range(n):
        for j in range(rows):
            s = a0 + (a1 - a0) * i / n
            u = b0 + (b1 - b0) * j / rows
            k.block(e1 - 0.004, s + 0.003, u + 0.003, e1 + 0.008, s + (a1 - a0) / n - 0.003, u + (b1 - b0) / rows - 0.003,
                    chk[(i + j) % 2], 0.0, "grille")


# --- the steel stairs -----------------------------------------------------------------------------------------------

def stair(k, rise, u_lo, u_hi, steps=4, legs=(), lo=0.04, hi=0.96, gap=0.025, t=0.085, skip=(), sag=(), seed=0,
          legs_bent=(), spans=None):
    """An open steel stair (PORT01_62..70) of steps pale treads, rising toward rise ("n" north or "w" west) from a tread
    at u_lo (its top) to one at u_hi, each tread a plate across the tile (lo..hi) with a darker nosing; legs [(e, s, u)]
    are posts from the ground up to u under the treads. skip: treads gone (indices from the lowest); sag [(i, degrees,
    drop)]: a tread fallen askew (a wrecked stair); legs_bent [(e, s, u, de, ds)]: a post buckled, its top pushed by de, ds;
    spans {i: (lo, hi)}: what is left of a broken tread across the tile, its torn ends ragged."""
    n = steps
    depth = 1.0 / n
    for i in range(n):
        if i in skip:
            continue
        lo_i, hi_i = (spans or {}).get(i, (lo, hi))
        torn = (lo_i > lo + 1e-6, hi_i < hi - 1e-6)
        u = u_lo + (u_hi - u_lo) * i / max(1, n - 1)
        # the tread's band across the rise: lowest at the far (south or east) side
        a0, a1 = 1.0 - (i + 1) * depth + gap / 2, 1.0 - i * depth - gap / 2
        parts = []
        if rise == "n":
            parts.append(k.block(lo_i, a0, u - t, hi_i, a1, u, "steel_pale", 0.01, "tread"))
            parts.append(k.block(lo_i + 0.004, a1 - 0.02, u - t - 0.012, hi_i - 0.004, a1 + 0.004, u - 0.012, "steel_dark",
                                 0.004, "nosing"))
            parts.append(k.block(lo_i + 0.004, a0 - 0.004, u - t - 0.012, hi_i - 0.004, a0 + 0.02, u - 0.016, "steel_mid",
                                 0.004, "nosing"))
        else:
            parts.append(k.block(a0, lo_i, u - t, a1, hi_i, u, "steel_pale", 0.01, "tread"))
            parts.append(k.block(a1 - 0.02, lo_i + 0.004, u - t - 0.012, a1 + 0.004, hi_i - 0.004, u - 0.012, "steel_dark",
                                 0.004, "nosing"))
            parts.append(k.block(a0 - 0.004, lo_i + 0.004, u - t - 0.012, a0 + 0.02, hi_i - 0.004, u - 0.016, "steel_mid",
                                 0.004, "nosing"))
        # a torn end: jagged scraps of the tread bent down from it
        for end, on in zip((lo_i, hi_i), torn):
            if not on:
                continue
            for j in range(3):
                f = end + (0.02 if end == lo_i else -0.02) * (j % 2)
                c = a0 + (a1 - a0) * (j + 0.5) / 3
                p = (f, c, u - t * 0.6 - 0.02 * j) if rise == "n" else (c, f, u - t * 0.6 - 0.02 * j)
                parts.append(port.chunk(k, p[0], p[1], p[2], 0.022, ("steel_pale", "steel_mid")[j % 2],
                                        seed * 100 + i * 10 + j, 0.5, "torn"))
        for j, deg, drop in sag:
            if j == i:
                # moved through matrix_world (tilt() works on it, and a changed location is not in it until the
                # scene updates, so the drop would be lost)
                for p in parts:
                    p.matrix_world = Matrix.Translation((0.0, 0.0, -drop * 2.4)) @ p.matrix_world
                mid, fm = (a0 + a1) / 2, (lo_i + hi_i) / 2
                axis = "s" if rise == "n" else "e"
                about = (fm, mid, u - drop) if rise == "n" else (mid, fm, u - drop)
                tilt(k, parts, axis, deg, about)
    for e, s, u in legs:
        k.block(e - 0.025, s - 0.025, 0.0, e + 0.025, s + 0.025, u, "steel_mid", 0.006, "stair_leg")
    for e, s, u, de, ds in legs_bent:
        k.pipe([(e, s, 0.0), (e + de * 0.2, s + ds * 0.2, u * 0.45), (e + de, s + ds, u)], 0.022, "steel_mid", "bent_leg")


def post_tower(k, posts, u1=1.0, rings=(0.32, 0.6), cross=((0.32, 0.6),), r=0.028, mat="steel_mid",
               brace="steel_dark", faces=None):
    """The stair towers' open frame (PORT01_66, _71): square posts at posts [(e, s)], rings of struts between them at
    rings (u), and crosses in the bays named by cross [(u0, u1)] on each face."""
    for e, s in posts:
        k.block(e - r, s - r, 0.0, e + r, s + r, u1, mat, 0.006, "post")
    n = len(posts)
    pairs = faces or [(i, (i + 1) % n) for i in range(n)]
    for i, j in pairs:
        (ea, sa), (eb, sb) = posts[i], posts[j]
        for u in rings:
            k.bar((ea, sa, u), (eb, sb, u), r * 0.55, mat, 8, "strut")
        for u0, u1b in cross:
            k.bar((ea, sa, u0), (eb, sb, u1b), r * 0.4, brace, 8, "brace")
            k.bar((eb, sb, u0), (ea, sa, u1b), r * 0.4, brace, 8, "brace")


# --- rubble ---------------------------------------------------------------------------------------------------------

def heap(k, u_max=0.16, mats=("quay_dark", "quay", "steel_dark", "rust_dark", "quay_deep", "steel_deep"), seed=1, n=170,
         base="rust_dark"):
    """A low heap of broken stuff lying on the floor over the whole tile (PORT02_56..59): a flat mound under a skin of
    broken pieces of the materials given, a little higher in the middle, spread out to the tile's corners."""
    rnd = random.Random(seed)
    # a thin bed of grit with a ragged edge (not a plinth), squarish so heaps side by side run together
    pts = []
    for i in range(28):
        a = 2.0 * math.pi * i / 28
        r = 0.47 / max(abs(math.cos(a)), abs(math.sin(a))) * rnd.uniform(0.86, 1.0)
        pts.append((min(0.985, max(0.015, 0.5 + r * math.cos(a))), min(0.985, max(0.015, 0.5 + r * math.sin(a)))))
    k.prism(pts, 0.0, 0.018, base, 0.004, "bed")
    k.turned(0.5, 0.5, [(0.012, 0.0), (0.012, 0.46), (u_max * 0.35, 0.4), (u_max * 0.75, 0.26), (u_max, 0.1),
                        (u_max, 0.0)], base, 32, "mound")
    for i in range(n):
        e, s = rnd.uniform(0.04, 0.96), rnd.uniform(0.04, 0.96)
        rad = math.hypot(e - 0.5, s - 0.5)
        hgt = max(0.0, u_max * (1.0 - (rad / 0.46) ** 2)) if rad < 0.46 else 0.0
        sz = rnd.uniform(0.045, 0.09)
        port.chunk(k, e, s, 0.022 + hgt * rnd.uniform(0.7, 1.0), sz * (1.0 if rad < 0.4 else 0.7), mats[rnd.randrange(len(mats))], seed * 1000 + i,
                   0.45, "rubble")


def grid_floor(k, pitch=0.125, bar=0.07, mat="steel", frame="steel_mid", under=None, top=0.0):
    """An open floor of flat steel bars both ways pitch apart on a frame round the tile's edge (PORT01_60, _61, _72), a
    plate of under seen through the holes (None: open). As port.grating(), but every bar stops a hair short of the
    frame's outer faces, and the frame's sides short of each other, so no two faces share a plane."""
    if under:
        port.slab(k, under, 0.03, 0.03, 0.97, 0.97, top=top - 0.03)
    w = 0.035
    n = int(round(1.0 / pitch))
    across, along = [], []
    for i in range(1, n):
        c = i * pitch
        across.append((c - bar / 2, 0.006, top - 0.026, c + bar / 2, 0.994, top))
        along.append((0.006, c - bar / 2, top - 0.022, 0.994, c + bar / 2, top - 0.006))
    port.boxes(k, across, mat, 0.0, "grating")
    port.boxes(k, along, mat, 0.0, "grating")
    port.boxes(k, [(0.0, 0.0, top - 0.04, 1.0, w, top + 0.002), (0.0, 1.0 - w, top - 0.04, 1.0, 1.0, top + 0.002),
                   (0.0, w + 0.003, top - 0.038, w, 1.0 - w - 0.003, top + 0.001),
                   (1.0 - w, w + 0.003, top - 0.038, 1.0, 1.0 - w - 0.003, top + 0.001)], frame, 0.004, "frame")


def scraps(k, e0, s0, e1, s1, seed=0, n=7, mats=("steel_mid", "steel_pale", "steel_dark")):
    """Scraps of broken steel lying on the floor over an area: bent bits of tread and post."""
    rnd = random.Random(seed)
    for i in range(n):
        e, s = rnd.uniform(e0, e1), rnd.uniform(s0, s1)
        if i % 3 == 2:
            a = rnd.uniform(0, math.pi)
            ln = rnd.uniform(0.08, 0.18)
            k.bar((e, s, 0.012), (e + ln * math.cos(a), s + ln * math.sin(a), 0.02), 0.01, mats[i % len(mats)], 8,
                  "scrap")
        else:
            port.chunk(k, e, s, 0.015, rnd.uniform(0.02, 0.04), mats[i % len(mats)], seed * 77 + i, 0.4, "scrap")


# --- the crane ------------------------------------------------------------------------------------------------------

def _cab_shell(k, south_low=(0.6, 0.48), east_low=(0.47, 0.48), top=0.94, g=0.012):
    """The crane cab's cream body below its windows, plates on its south and east faces up to the windows' sills
    (which sweep down toward the south-east corner)."""
    S, E = port.Wall(k, "north"), port.Wall(k, "west") # their plates: S in the e-u plane (d = s), E in the s-u plane
    k.block(g + 0.01, g + 0.01, 0.0, 0.945, 0.945, top - 0.005, "cream", 0.0, "cab_body")
    # the sills' lines: u at the face's two ends (the west or north end, then the south-east corner)
    S.prism([(g, 0.0), (1.0 - g, 0.0), (1.0 - g, south_low[1]), (g, south_low[0])], 0.95, 1.0 - g, "cream_light", 0.006,
            "cab_plate")
    E.prism([(g, 0.0), (0.946, 0.0), (0.946, east_low[1] + (east_low[0] - east_low[1]) * 0.054), (g, east_low[0])],
            0.95, 1.0 - g, "mint", 0.006, "cab_plate")


def cab(k, g=0.012):
    """A crane's cab (PORT01_34): a cream box filling the tile a level high, big cyan windows round its south and east
    sides (sweeping down toward the south-east corner, parted there by a cream post), a pale lipped roof. It stands
    a hair inside the tile, so that cabs side by side (as the game puts four together) show a seam, not one plane."""
    top = 0.955
    # the sills as the game draws them: the south window a narrow strip under the roof at its west end, deepening to
    # half a level at the south-east corner; the east window a band about half way up, a little lower at its north end
    sl, el = (0.8, 0.55), (0.45, 0.55)
    _cab_shell(k, sl, el, top, g)
    S, E = port.Wall(k, "north"), port.Wall(k, "west")
    post = 0.925 # the corner post's inner edge

    def low(line, f):
        return line[0] + (line[1] - line[0]) * f
    # the glass: a pale upper pane and a deeper cyan lower band on each face, a thin cream frame round them
    for W, line, mat_mid, hu in ((S, sl, "trim", 0.003), (E, el, "trim", 0.007)):
        f0, f1 = g + 0.02, post - 0.004
        mid = 0.22 # the deeper band's share, measured up from the sill
        a0, a1 = low(line, f0) + 0.01, low(line, f1) + 0.01
        b0, b1 = a0 + (top - 0.04 - a0) * mid, a1 + (top - 0.04 - a1) * mid
        W.prism([(f0, a0), (f1, a1), (f1, b1), (f0, b0)], 0.955, 0.972, "trim", 0.0, "cab_glass")
        W.prism([(f0, b0 + 0.004), (f1, b1 + 0.004), (f1, top - 0.04), (f0, top - 0.04)], 0.955, 0.972, "lamp",
                0.0, "cab_glass")
        W.box(g, post, 0.95, 0.985, top - 0.04 - hu, top - hu, "cream_light", 0.006, "cab_head")
    k.block(post, post, 0.0, 0.992, 0.992, top - 0.002, "cream_light", 0.008, "cab_post")
    # the roof: a cream slab with a pale lip round it
    k.block(g, g, top, 1.0 - g, 1.0 - g, top + 0.035, "cream_light", 0.008, "cab_roof")
    k.block(g + 0.03, g + 0.03, top + 0.035, 1.0 - g - 0.03, 1.0 - g - 0.03, top + 0.05, "cream_light", 0.006,
            "cab_roof_top")


def cab_wreck(k, seed=35, g=0.012):
    """The crane cab wrecked (PORT01_35): its floor strewn with broken cream plating and cyan glass, a scorched patch,
    a corner post still standing at the back, a torn piece of its east wall."""
    rnd = random.Random(seed)
    k.block(g, g, 0.0, 1.0 - g, 1.0 - g, 0.05, "cream_light", 0.006, "cab_floor")
    k.block(0.55, 0.2, 0.05, 0.92, 0.75, 0.056, "navy", 0.0, "scorch")
    # the low ragged stumps of the south and west walls
    S, Wst = port.Wall(k, "north"), port.Wall(k, "west")
    top = port.ragged(seed, 0.12, 0.07)
    for i in range(10):
        f0, f1 = g + i * 0.097, g + (i + 1) * 0.097 - 0.006
        h = max(0.07, top((f0 + f1) / 2))
        if i % 3 == 1: # gaps where the plating has gone
            continue
        S.box(f0, f1, 0.95, 1.0 - g, 0.05, h, "cream_light", 0.006, "stump")
    # the torn east wall: steel plates standing from the north-east corner, ragged
    top_e = port.ragged(seed + 2, 0.55, 0.2)
    for i in range(8):
        f0, f1 = g + i * 0.08, g + (i + 1) * 0.08 - 0.005
        h = top_e((f0 + f1) / 2) * (1.0 - i / 9.0) + 0.3 * (1.0 - i / 8.0)
        Wst.box(f0, f1, 0.94, 0.975, 0.05, max(0.1, h), ("steel_mid", "steel_dark", "teal_dark")[i % 3], 0.006, "torn")
    k.block(0.93, g, 0.0, 0.985, 0.07, 0.9, "steel_mid", 0.008, "corner_post")
    # a post of the back corner, still up
    k.block(0.06, 0.25, 0.0, 0.11, 0.3, 0.95, "steel_mid", 0.008, "post")
    # glass and plating strewn about, upright shards near the back
    # the low torn steel of its back (north and west) walls
    for Wb, sd in ((port.Wall(k, "north"), seed + 3), (port.Wall(k, "west"), seed + 4)):
        tb = port.ragged(sd, 0.22, 0.1)
        for i in range(9):
            f0, f1 = g + 0.04 + i * 0.1, g + 0.04 + (i + 1) * 0.1 - 0.006
            Wb.box(f0, f1, g + 0.005, g + 0.04, 0.05, max(0.08, tb((f0 + f1) / 2)), ("steel_dark", "steel_mid")[i % 2],
                   0.006, "back")
    for i in range(120):
        e, s = rnd.uniform(0.08, 0.75), rnd.uniform(0.3, 0.92)
        mat = ("office_light", "cream_light", "cream_light", "office_light", "mint", "trim_light", "cream")[i % 7]
        mound = max(0.0, 0.3 * (1.0 - math.hypot(e - 0.38, s - 0.55) / 0.5))
        port.chunk(k, e, s, 0.06 + mound * rnd.uniform(0.5, 1.0), rnd.uniform(0.04, 0.09), mat, seed * 500 + i, 0.5,
                   "debris")
    for i in range(6):
        e, s = rnd.uniform(0.3, 0.7), rnd.uniform(0.25, 0.6)
        hgt = rnd.uniform(0.12, 0.3)
        k.prism([(e, s), (e + 0.07, s + rnd.uniform(-0.03, 0.03)), (e + 0.035, s + 0.01)], 0.05, 0.05 + hgt,
                ("trim_light", "trim")[i % 2], 0.0, "shard")


def hook(k, c_e=0.85, c_s=0.85, top=1.2):
    """A crane's hook on its chain (PORT01_37): cyan links down from the top to a ring, a cyan bale spread under it
    round a pale pulley block, the hook's dark cyan body below. c_e, c_s: where it hangs; its foot just off u = 0."""
    ring = 0.62
    # the chain: links alternately facing the view and edge on
    n = 4
    ln = (top - ring) / n
    for i in range(n):
        u0, u1 = top - (i + 1) * ln + 0.008, top - i * ln - 0.008
        if i % 2 == 0: # broad side to the view: a loop across e - s
            d = 0.024
            pts = [(c_e, c_s, u1), (c_e + d, c_s - d, u1 - 0.02), (c_e + d, c_s - d, u0 + 0.02), (c_e, c_s, u0),
                   (c_e - d, c_s + d, u0 + 0.02), (c_e - d, c_s + d, u1 - 0.02), (c_e, c_s, u1)]
        else:
            d = 0.014
            pts = [(c_e, c_s, u1), (c_e + d, c_s + d, u1 - 0.02), (c_e + d, c_s + d, u0 + 0.02), (c_e, c_s, u0),
                   (c_e - d, c_s - d, u0 + 0.02), (c_e - d, c_s - d, u1 - 0.02), (c_e, c_s, u1)]
        k.pipe(pts, 0.016, "trim", "link")
    k.pipe([(c_e, c_s, ring + 0.03), (c_e + 0.03, c_s - 0.03, ring), (c_e, c_s, ring - 0.03),
            (c_e - 0.03, c_s + 0.03, ring), (c_e, c_s, ring + 0.03)], 0.011, "trim", "ring")
    # the bale: from the ring out and down to the axle's ends, and on down to a point under the block
    w = 0.19
    k.pipe([(c_e, c_s, ring - 0.03), (c_e + w, c_s - w, 0.15), (c_e + 0.02, c_s - 0.02, 0.0)], 0.013, "trim", "bale")
    k.pipe([(c_e, c_s, ring - 0.03), (c_e - w, c_s + w, 0.15), (c_e - 0.02, c_s + 0.02, 0.0)], 0.013, "trim", "bale")
    # the pulley block and the hook's body under it
    k.column(c_e, c_s, 0.068, 0.19, 0.52, "office_light", 24, 0.01, "block")
    k.column(c_e, c_s, 0.072, 0.17, 0.2, "trim", 24, 0.006, "block_band")
    k.column(c_e, c_s, 0.062, 0.02, 0.17, "trim", 24, 0.01, "hook_body", r_top=0.05)
    k.bar((c_e + w * 0.85, c_s - w * 0.85, 0.2), (c_e - w * 0.85, c_s + w * 0.85, 0.2), 0.012, "teal", 8, "axle")
