"""Builders shared by the port's walls batch (PORT01_38..59): the signboards on a post, the warning triangles, studs
on the steel walls, the steel door in its frame and the fence gate. Not a part itself (no leading record number); each
piece loads it under the module name "port_b3_p1", and it loads the port's shared helper as "port_shared"."""
import importlib.util, os, math, random

_spec = importlib.util.spec_from_file_location("port_shared", os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "..", "..", "shared", "port.py"))
port = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(port)

T = port.WALL_T


def materials(k):
    port.materials(k)
    m = k.material
    m("sign_orange", (200, 115, 55), 0.0, 0.6, 0.12)    # the west signboard's painted lozenge
    m("sign_orange_rim", (215, 108, 30), 0.0, 0.55, 0.12)
    m("sign_cyan", (150, 240, 255), 0.0, 0.55, 0.18)       # the signboards' pale cyan
    m("sign_blue", (16, 92, 172), 0.0, 0.55)         # the north signboard's lozenge, the triangles' rims
    m("fence_mesh", (172, 204, 220), 0.2, 0.5)      # the chain-link's wire, pale as the game draws it
    m("sign_yellow", (255, 250, 60), 0.0, 0.5, 0.2)      # the warning triangles' field


# --- signboards (PORT01_38..41) ---------------------------------------------------------------------------------------

def signboard(k, side, face, u0, u1, post_f=0.53, wreck=False, seed=0):
    """A cyan signboard the tile's length, on a blue post standing in the middle, a lozenge painted on its face
    (face: the lozenge's material) touching the board's top and bottom in the middle and its ends at the board's
    ends. wreck: holed, scorched and its end broken away, a piece of it lying on the ground."""
    W = port.Wall(k, side)
    rnd = random.Random(seed)
    d0, d1 = 0.05, 0.072    # the board; its painted face toward the tile (+d), the post behind it
    um = (u0 + u1) / 2.0
    h = (u1 - u0) / 2.0
    W.box(post_f - 0.03, post_f + 0.03, 0.0, d0 - 0.004, 0.0, u1 - 0.06, "navy", 0.008, "post")
    W.box(post_f - 0.04, post_f + 0.04, -0.004, d0 - 0.002, 0.0, 0.02, "steel_deep", 0.004, "foot")
    if not wreck:
        W.box(0.006, 0.994, d0, d1, u0, u1, "sign_cyan", 0.006, "board")
        W.boxes([(0.0, 1.0, d0 - 0.004, d1 + 0.004, u0 - 0.004, u0 + 0.018),
                 (0.0, 1.0, d0 - 0.004, d1 + 0.004, u1 - 0.018, u1 + 0.004)], "trim", 0.004, "board_rim")
        rim = face + "_rim" if face == "sign_orange" else "navy"
        W.prism([(0.03, um), (0.5, u1 - 0.022), (0.97, um), (0.5, u0 + 0.022)], d1 - 0.002, d1 + 0.006, rim, 0.0,
                "lozenge_rim")
        W.prism([(0.08, um), (0.5, u1 - 0.04), (0.92, um), (0.5, u0 + 0.04)], d1, d1 + 0.009, face, 0.0, "lozenge")
        return W
    # the wreck: the board in narrow strips, its far end broken off raggedly, holes blown through, scorched mauve
    n = 30
    holes = [(0.38, 0.47, um - 0.06, um + 0.07), (0.6, 0.68, um - 0.02, um + 0.1)]
    end = 0.72 + rnd.uniform(-0.04, 0.04)
    burnt = set(rnd.sample(range(n), 9))
    for i in range(n):
        a, b = i / n, (i + 1) / n
        if a > end:
            continue
        lo = u0 + (rnd.uniform(0.0, 0.08) if a > end - 0.2 else 0.0)
        hi = u1 - (rnd.uniform(0.0, 0.1) if a > end - 0.25 else rnd.uniform(0.0, 0.015))
        for p0, p1, v0, v1 in port.cut([(a + 0.001, b - 0.001, lo, hi)], holes):
            W.box(p0, p1, d0, d1, v0, v1, "sign_cyan", 0.0, "board")
            fm = (p0 + p1) / 2.0
            lh = max(0.0, h * (1.0 - abs(fm - 0.5) / 0.47)) - 0.03
            if lh > 0.01:
                q0, q1 = max(v0, um - lh), min(v1, um + lh)
                if q1 - q0 > 0.01:
                    W.box(p0, p1, d1, d1 + 0.006, q0, q1, face, 0.0, "lozenge")
    # soot: blotches of mauve and dark burn over the face, thickest round the holes and toward the broken end
    for j in range(70):
        fc, r = rnd.triangular(0.12, end - 0.07, end - 0.1), rnd.uniform(0.03, 0.065)
        # by the broken end the board's edges are chewed away: keep the soot on what is left of it
        torn = fc + r > end - 0.25
        uc = rnd.uniform(u0 + (0.08 if torn else 0.0) + r * 1.4, u1 - (0.1 if torn else 0.015) - r * 1.4)
        pts = []
        for q in range(9):
            ang = 2 * math.pi * q / 9
            rr = r * rnd.uniform(0.6, 1.0)
            pts.append((min(end, max(0.0, fc + rr * math.cos(ang))), min(u1, max(u0, uc + rr * 1.4 * math.sin(ang)))))
        if any(min(p[0] for p in pts) < h1 and max(p[0] for p in pts) > h0 and min(p[1] for p in pts) < v1 and
               max(p[1] for p in pts) > v0 for h0, h1, v0, v1 in holes):
            continue
        W.prism(pts, d1 + 0.007 + j * 0.0003, d1 + 0.0076 + j * 0.0003, ("brick_mauve", "carpet", "rust_dark")[j % 3], 0.0, "soot")
    # the broken-off end on the ground below it, and a few shards
    e, s, _ = W.p(0.86, 0.24)
    piece = k.block(e - 0.06, s - 0.09, 0.0, e + 0.06, s + 0.09, 0.025, "sign_cyan", 0.004, "shard")
    k.spin(piece, 25 + rnd.uniform(-10, 10), e, s)
    for j in range(5):
        f, dd = rnd.uniform(0.7, 0.98), rnd.uniform(0.1, 0.4)
        pe, ps, _ = W.p(f, dd)
        port.chunk(k, pe, ps, 0.012, rnd.uniform(0.015, 0.025), ("brick_mauve", "trim_light", face, "rust_dark", "trim")[j],
                   seed * 100 + j, 0.4, "shard")
    return W


# --- warning triangles (PORT01_42..45) --------------------------------------------------------------------------------

def warning_triangle(k, side, symbol="bend", f0=0.02, f1=0.68, u0=0.24, u1=0.61):
    """A yellow warning triangle with a dark blue rim, held off a wall by a bracket, its face toward the tile; symbol
    "bend" (an arrow bent over) or "bang" (an exclamation mark)."""
    W = port.Wall(k, side)
    fm = (f0 + f1) / 2.0
    d = 0.06
    W.box(fm - 0.03, fm + 0.03, 0.0, d, u0 + 0.1, u0 + 0.16, "steel_dark", 0.004, "bracket")
    W.box(fm - 0.05, fm + 0.05, 0.0, 0.012, u0 + 0.07, u0 + 0.19, "steel_deep", 0.003, "bracket_plate")
    W.prism([(f0, u0), (f1, u0), (fm, u1)], d, d + 0.02, "sign_blue", 0.0, "rim")
    # the yellow field inset from the rim, standing proud of it toward the tile (+d)
    r = 0.07
    g = r * (u1 - u0) / ((f1 - f0) / 2.0)
    W.prism([(f0 + r * 1.6, u0 + 0.035), (f1 - r * 1.6, u0 + 0.035), (fm, u1 - g * 1.1)], d + 0.02, d + 0.026,
            "sign_yellow", 0.0, "field")
    hgt = u1 - u0
    if symbol == "bend":
        st = [(fm + 0.02, u0 + 0.08), (fm + 0.065, u0 + 0.08), (fm + 0.065, u0 + hgt * 0.62),
              (fm + 0.02, u0 + hgt * 0.62)]
        foot = [(fm - 0.1, u0 + hgt * 0.36), (fm + 0.065, u0 + hgt * 0.36), (fm + 0.065, u0 + hgt * 0.47),
                (fm - 0.1, u0 + hgt * 0.47)]
        W.prism(st, d + 0.026, d + 0.031, "sign_blue", 0.0, "symbol")
        W.prism(foot, d + 0.026, d + 0.032, "sign_blue", 0.0, "symbol")
        W.prism([(fm - 0.1, u0 + hgt * 0.28), (fm - 0.1, u0 + hgt * 0.55), (fm - 0.16, u0 + hgt * 0.415)],
                d + 0.026, d + 0.032, "sign_blue", 0.0, "symbol")
    else:
        # the mark's bar tapering down from under the apex, its dot below
        W.prism([(fm - 0.022, u0 + hgt * 0.34), (fm + 0.022, u0 + hgt * 0.34), (fm + 0.04, u0 + hgt * 0.74),
                 (fm - 0.04, u0 + hgt * 0.74)], d + 0.026, d + 0.031, "sign_blue", 0.0, "symbol")
        W.box(fm - 0.03, fm + 0.03, d + 0.026, d + 0.031, u0 + hgt * 0.13, u0 + hgt * 0.24, "sign_blue", 0.0, "symbol")
    return W


# --- the steel walls' studs (PORT01_52..59) ---------------------------------------------------------------------------

def studs(k, side, ribs, seed, top=None, u_max=0.92, d=None):
    """Small cyan lamps studding the ribs' faces on both sides, at random heights: the specks of light the game's
    steel walls show."""
    W = port.Wall(k, side)
    rnd = random.Random(seed)
    items = []
    t = port.WALL_T
    for fr in ribs:
        for j in range(2):
            u = rnd.uniform(0.12, u_max - 0.08)
            if top is not None and u + 0.05 > top(fr):
                continue
            items.append((fr - 0.012, fr + 0.012, t + 0.012, t + 0.02, u, u + 0.04))
            items.append((fr - 0.012, fr + 0.012, -0.02, -0.012, u + 0.1 if u < 0.5 else u - 0.1,
                          (u + 0.1 if u < 0.5 else u - 0.1) + 0.04))
    W.boxes(items, "trim_light", 0.003, "studs")


def ridges(k, side, centres, d0, d1, u0, u1, w=0.08):
    """A pale pressed ridge up the middle of each plate between the ribs, on both faces, the lit stripe the game's
    steel walls and doors show: a broad strip of steel, a narrow pale crest standing a hair prouder. Returns its parts
    (a door's leaf turns with them)."""
    W = port.Wall(k, side)
    broad = [(c - w / 2, c + w / 2, d0 - 0.004, d1 + 0.004, u0, u1) for c in centres]
    crest = [(c - w / 5, c + w / 5, d0 - 0.008, d1 + 0.008, u0 + 0.004, u1 - 0.004) for c in centres]
    return [W.boxes(broad, "steel", 0.004, "ridge"), W.boxes(crest, "steel_pale", 0.003, "ridge_crest")]


# --- the steel door (PORT01_56..59) -----------------------------------------------------------------------------------

def steel_door(k, side, degrees=0.0, seed=56):
    """A steel door in a frame on the wall's line: a dark jamb at its far end, a header with the cyan trim along the
    top, a threshold plate; the leaf ribbed as the steel walls, hung at the wall's north-west corner, a push bar and a
    hinge strap on its face. degrees swings the leaf open into the tile (90: flat along the other edge)."""
    W = port.Wall(k, side)
    fj = 0.9
    # the frame
    W.box(fj + 0.004, 1.0, 0.0, T, 0.0, 1.0, "steel_deep", 0.006, "jamb")
    W.boxes([(fj + 0.035, fj + 0.06, -0.006, T + 0.006, 0.06, 0.9)], "trim", 0.003, "jamb_trim")
    W.box(0.0, fj, -0.004, T + 0.004, 0.935, 0.996, "steel_mid", 0.005, "header")
    W.boxes([(0.0, fj - 0.004, -0.012, T + 0.012, 0.955, 0.985)], "trim", 0.004, "header_trim")
    W.box(0.0, fj, -0.01, T + 0.01, 0.0, 0.015, "steel_dark", 0.003, "threshold")
    # the leaf
    a, b = 0.006, fj - 0.006
    parts = port.door_leaf(k, side, a, b, u0=0.018, u1=0.93, mat="steel_mid", frame="steel")
    ribs = (0.2, 0.42, 0.64)
    parts.append(W.boxes([(r - 0.025, r + 0.025, T * 0.1, T * 0.9, 0.05, 0.9) for r in ribs], "steel", 0.005, "leaf_ribs"))
    parts.append(W.boxes([(a + 0.035, b - 0.035, T * 0.12, T * 0.88, 0.05, 0.08),
                          (a + 0.035, b - 0.035, T * 0.12, T * 0.88, 0.87, 0.9)], "trim", 0.004, "leaf_trim"))
    rnd = random.Random(seed)
    st = []
    for r in ribs:
        for j in range(2):
            u = rnd.uniform(0.15, 0.8)
            st.append((r - 0.01, r + 0.01, T * 0.9, T * 0.9 + 0.008, u, u + 0.035))
            st.append((r - 0.01, r + 0.01, T * 0.1 - 0.008, T * 0.1, 1.0 - u, 1.0 - u + 0.035))
    parts.append(W.boxes(st, "trim_light", 0.002, "leaf_studs"))
    # a push bar toward the free end, a hinge strap at the hung end, on both faces
    parts.append(W.boxes([(0.7, 0.84, -0.02, T * 0.1, 0.4, 0.44), (0.7, 0.84, T * 0.9, T + 0.02, 0.4, 0.44)],
                         "steel_pale", 0.006, "push_bar"))
    parts += ridges(k, side, (0.106, 0.31, 0.53, 0.765), T * 0.22, T * 0.78, 0.085, 0.865, w=0.13)
    # the hinge straps, broad pale plates low and high at the hung end, on both faces
    straps = []
    for v0, v1 in ((0.12, 0.2), (0.7, 0.78)):
        straps += [(a + 0.032, 0.16, T * 0.86, T * 0.94, v0, v1), (a + 0.032, 0.16, T * 0.06, T * 0.14, v0, v1)]
    parts.append(W.boxes(straps, "steel_pale", 0.003, "strap"))
    if degrees:
        W.swing(parts, 0.0, T, degrees)
    return W


# --- the torn fence (PORT01_50, _51) ---------------------------------------------------------------------------------

def torn_top(seed):
    """The torn fence's break: low and ragged across the middle, the mesh still clinging high by the posts."""
    r = port.ragged(seed, 0.17, 0.09, 11)

    def top(f):
        # a strip of mesh still hangs the post's full height by the north-west post, from two thirds up by the other
        g, rise = (f, 0.78) if f < 0.5 else (1.0 - f, 0.55)
        return r(f) + (rise if g < 0.1 else max(0.0, rise - 7.0 * (g - 0.1)))
    return top


# --- the fence gate (PORT01_48, _49) ----------------------------------------------------------------------------------

def fence_gate(k, side):
    """A gate in the chain-link fence: a cream post at the wall's north-west corner, and hung on it a leaf of the
    fence's mesh in a pale tube frame, a little off the ground, reaching nearly to the far end."""
    W = port.Wall(k, side)
    d = T / 2
    W.box(0.005, 0.055, d - 0.025, d + 0.025, 0.0, 1.0, "cream", 0.006, "post")
    W.box(0.004, 0.056, d - 0.027, d + 0.027, 0.97, 0.985, "teal", 0.003, "post_cap")
    f0, f1, u0, u1 = 0.075, 0.965, 0.05, 0.93
    r = port.RAIL_R
    W.bar((f0, d, u0), (f0, d, u1), r, "steel_pale", "gate_frame")
    W.bar((f1, d, u0), (f1, d, u1), r, "steel_pale", "gate_frame")
    W.bar((f0, d, u1), (f1, d, u1), r * 1.05, "steel_pale", "gate_frame")
    W.bar((f0, d, u0), (f1, d, u0), r * 1.05, "steel_pale", "gate_frame")
    for u in (0.2, 0.75): # hinges
        W.box(0.05, f0 + 0.01, d - 0.012, d + 0.012, u, u + 0.04, "steel_dark", 0.003, "hinge")
    port.fence(k, side, f0=f0 - 0.02, f1=f1 + 0.02, u1=u1 + 0.02, posts=(False, False), mesh_mat="fence_mesh", pitch=0.125)
    return W


# --- the steel wall's wreck (PORT01_53, _55) --------------------------------------------------------------------------

def steel_stub(k, side, seed=53):
    """The steel wall blown down: panel_wall broken off a little above its foot, its north-west end post left
    standing three quarters high, dark with soot, torn plates and bits of rib lying in front of it."""
    base = port.ragged(seed, 0.075, 0.04)

    def top(f):
        return 0.74 if f < 0.027 else (0.7 if f < 0.055 else (0.42 if f < 0.075 else base(f)))
    # the middle rib a hair off the half: its top would otherwise lie in the plane of the strip of plate behind it
    port.panel_wall(k, side, mat="steel_dark", rib_mat="navy", ribs=(0.25, 0.49, 0.75), top=top)
    W = port.Wall(k, side)
    rnd = random.Random(seed)
    # a twisted plate lying against the stub, and rubble of plate and rib along its foot on both sides
    for j in range(3):
        f = 0.25 + j * 0.25 + rnd.uniform(-0.06, 0.06)
        e, s, _ = W.p(f, T + 0.09)
        p = k.block(e - 0.07, s - 0.05, 0.0, e + 0.07, s + 0.05, 0.02, ("steel_dark", "navy", "rust_dark")[j], 0.004,
                    "plate")
        k.spin(p, rnd.uniform(-40, 40), e, s)
    for j in range(14):
        f = rnd.uniform(0.08, 0.97)
        dd = rnd.choice((-0.05, T + rnd.uniform(0.03, 0.2)))
        e, s, _ = W.p(f, dd)
        if not (0.0 <= e <= 1.0 and 0.0 <= s <= 1.0):
            continue
        port.chunk(k, e, s, 0.015, rnd.uniform(0.018, 0.035), ("steel_deep", "navy", "rust_dark", "steel_mid")[j % 4],
                   seed * 50 + j, 0.5, "rubble")
    return W
