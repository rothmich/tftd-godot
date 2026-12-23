# The Lobsterman: an upright lobster in yellow-gold breastplates and a rusty, pitted carapace. The huge right claw and the
# smaller left one are raised for good and belong to the torso; a pair of small red-brown arms below them holds the gun.
# Rigid pieces, since armour does not bend; dark wrinkled membranes fill the joints.
from creature_lib import *

CELL = 0.0078
FAR = 2.1
GOLD, RED, JOINT, BLACK = "#b87c16", "#7c3512", "#2b1a14", "#14191d"
SH, EL, WR, PALM = V3(0.50, 1.60, 0.04), V3(0.80, 1.45, 0.06), V3(0.775, 1.21, 0.10), V3(0.75, 1.10, 0.14)
HIP, KNEE, ANKLE, BALL = V3(0.22, 1.16, 0.0), V3(0.32, 0.64, 0.07), V3(0.36, 0.23, -0.05), V3(0.45, 0.065, 0.13)


def unit(v):
    v = np.asarray(v, float)
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)


def placed(prim, o, M, s):
    """A shape made in its own small space: M has its axes as columns, s its scale."""
    f = prim.fn
    cs = np.array([[(prim.lo, prim.hi)[(k >> a) & 1][a] for a in range(3)] for k in range(8)]) * s @ M.T + o
    return Prim(lambda P: f((P - o) @ M / s) * s, cs.min(0), cs.max(0))


def tergum(a, b, knots, side, flat=1.0):
    """A hard sleeve from a to b with radii knots [(t, r)...], squashed by flat across `side`."""
    a, b = V3(a), V3(b)
    L = np.linalg.norm(b - a)
    u = (b - a) / L
    v = V3(side) - (V3(side) @ u) * u
    v /= np.linalg.norm(v)
    w = np.cross(u, v)
    ts = np.linspace(0, 1, 65)
    rs = np.interp(ts, [k[0] for k in knots], [k[1] for k in knots])
    for _ in range(6):
        rs[1:-1] = (rs[:-2] + rs[1:-1] * 2 + rs[2:]) / 4
    R = rs.max()

    def f(P):
        q = P - a
        t = q @ u / L
        d = (np.hypot(q @ v, (q @ w) / flat) - np.interp(t, ts, rs)) * 0.85 * min(1, flat)
        return smax(d, np.maximum(-t, t - 1) * L, 0.010)
    return Prim(f, np.minimum(a, b) - R, np.maximum(a, b) + R)


def segment(F, a, b, r0, r1, side, color, tag, flat=1.0, thorns=2, seed=0):
    """One armoured limb segment: waisted at its root, flared at its end into a lip, hollow there; a keel with thorns."""
    a, b, side = V3(a), V3(b), V3(side)
    F.add(tergum(a, b, [(0, r0 * 0.66), (0.10, r0 * 0.96), (0.25, r0 * 1.04), (0.55, (r0 + r1) * 0.475), (0.78, r1 * 1.00), (0.88, r1 * 1.12), (0.95, r1 * 1.10), (1, r1 * 0.98)], side, flat),
          0.004, color, HARD, tag=tag)
    u = unit(b - a)
    v = unit(side - (side @ u) * u)
    F.cut(ellipsoid(b + u * 0.008, V3(1, 1, 1) * r1 * 0.80), 0.008, JOINT, RUBBER)
    L = np.linalg.norm(b - a)
    F.add(tube([a + u * L * 0.14 + v * r0 * 0.93, a + u * L * 0.5 + v * (r0 + r1) * 0.50, a + u * L * 0.88 + v * r1 * 1.06], [0.10 * r0, 0.17 * r0, 0.12 * r1]), 0.020, color, HARD, tag=tag)
    for i in range(thorns):
        t = (i + 0.7) / (thorns + 0.4)
        c = a + u * L * t + v * (r0 + (r1 - r0) * t) * 1.02
        F.add(cone(c, c + v * r0 * 0.26 + u * r0 * 0.22, r0 * 0.15, r0 * 0.04), 0.010, color, HARD, tag=tag)


def membrane(F, a, b, r, n=3):
    """The dark wrinkled skin of a joint from a to b."""
    a, b = V3(a), V3(b)
    F.add(cone(a, b, r * 0.86, r * 0.86), 0.004, JOINT, RUBBER, tag="joint")
    for i in range(n):
        c = a + (b - a) * (i + 0.5) / n
        F.add(torus(c, b - a, r * 0.74, r * 0.17), 0.006, JOINT, RUBBER, tag="joint")


def merge(pieces):
    """Several finished surfaces as one piece of the first one's slot."""
    p, base, T = pieces[0], 0, []
    for q in pieces:
        T.append(q.T + base)
        base += len(q.P)
    tags = {t: np.concatenate([q.tag(t) for q in pieces]) for t in {t for q in pieces for t in q.tags}}
    for k in ("P", "N", "rgb", "mats", "W", "ao"):
        setattr(p, k, np.concatenate([getattr(q, k) for q in pieces]))
    p.T, p.tags = np.vstack(T), tags
    return p


# ---- paint ----
def armour(p, seed=0):
    """Relief and colour of the shells: pits, warts, mottling, pale worn ridges, dark seams."""
    P = p.P
    shell = np.clip(p.tag("gold") + p.tag("red"), 0, 1)
    d, e, rid = cells(P + fbm(P, 12, 2, 3)[:, None] * 0.02, 30, 5 + seed)
    pit = step(0.30, 0.12, d) * step(0.35, 0.6, rid)
    dw, _, rw = cells(P, 19, 15 + seed)
    wart = step(0.30, 0.05, dw) * step(0.60, 0.75, rw) * p.tag("red")
    p.relief(lambda P, N: shell * ((fbm(P, 8, 3, 2) - 0.5) * 0.012 - pit * 0.004 + wart * 0.008))
    return pit, wart


def colour(p, pit, wart):
    P, N, c = p.P, p.N, p.rgb
    k, kk = p.curvature(1), p.curvature(5)
    gold, red, joint = p.tag("gold"), p.tag("red"), p.tag("joint")
    big, mid, fine = fbm(P, 3.5, 4, 61), fbm(P, 11, 4, 62), fbm(P, 34, 3, 63)
    g = mix(lin("#93590c"), lin("#c8921a"), step(0.30, 0.62, mid * 0.6 + big * 0.4))
    g = mix(g, lin("#dcae45"), step(0.48, 0.72, mid * 0.5 + 0.5 * fine + 0.25 * np.clip(kk, 0, 1)) * 0.65)
    g = mix(g, lin("#8a4410"), step(0.58, 0.78, fbm(P, 6, 4, 66)) * 0.45)
    r = mix(lin("#4a1b0b"), lin("#8c3d14"), step(0.28, 0.66, mid * 0.5 + big * 0.5))
    r = mix(r, lin("#b0641e"), step(0.50, 0.70, fbm(P, 8, 4, 64)) * 0.55)
    r = mix(r, lin("#2e1410"), step(0.56, 0.72, fbm(P, 5, 4, 65)) * 0.60)
    r = mix(r, lin("#c98f3a"), wart * 0.55)
    above = step(0.15, -0.65, N[:, 2]) * 0.55 + step(0.35, 0.95, N[:, 1]) * 0.25                    # backs and tops are darker
    r = mix(r, lin("#33150f"), np.clip(above * (0.6 + 0.8 * big), 0, 0.8))
    for m, col, edge in ((gold, g, "#edcf82"), (red, r, "#cf8f3c")):
        col = mix(col, lin(edge), step(0.15, 0.75, k) * 0.60)
        col = mix(col, lin("#2a1008"), step(-0.12, -0.75, k) * 0.80)
        col = mix(col, lin("#2c120a"), pit * 0.55)
        col = mix(col, lin("#2a130b"), step(0.60, 0.20, p.ao) * 0.55)
        c = mix(c, col, m)
    c = mix(c, mix(lin("#150e0c"), lin("#5a3a2a"), np.clip(0.35 + 0.8 * k + 0.6 * (mid - 0.5), 0, 1)), joint)
    return np.clip(c, 0, 1)


# ---- torso ----
def carapace(cell):
    F = Field((-1.02, 0.50, -0.72), (1.10, 2.50, 0.50), cell)
    # flesh between the plates
    F.add(ellipsoid((0, 1.60, 0.0), (0.31, 0.54, 0.20)), 0.0, JOINT, RUBBER, tag="joint")
    # the back shield: domed, keeled, with a rolled rim and a U-shaped groove across
    O, R = V3(0, 1.90, -0.06), V3(0.445, 0.500, 0.385)
    on = lambda a, b: O + V3(math.sin(a) * math.cos(b), math.sin(b), -math.cos(a) * math.cos(b)) * R     # a round, b up
    dome = ellipsoid(O, R)
    F.add(Prim(lambda P: smax(dome(P), P[:, 2] - 0.10 + 0.25 * (P[:, 1] - 1.9), 0.02), dome.lo, dome.hi), 0.0, RED, HARD, tag="red")
    rim = []
    for i in range(25):
        t = i / 24 * math.tau
        y = O[1] + math.cos(t) * R[1] * 0.985
        z = 0.085 - 0.25 * (y - 1.9)
        w = R[0] * math.sqrt(max(1 - ((y - O[1]) / R[1]) ** 2 - ((z - O[2]) / R[2]) ** 2, 0))
        rim.append((w * math.copysign(1, math.sin(t)) if 0 < i < 24 else 0.0, y, z))
    F.add(tube(rim, [0.019] * 25), 0.022, "#a86a1c", HARD, tag="red")
    F.add(tube([on(0, b) * (0, 1, 1) + (0, 0, -0.004) for b in np.radians([75, 50, 25, 0, -25, -52])], [0.020, 0.034, 0.038, 0.034, 0.036, 0.024]), 0.030, RED, HARD, tag="red")
    F.cut(tube([on(a, b) for a, b in zip(np.radians([-88, -62, -35, 0, 35, 62, 88]), np.radians([34, 16, -2, -10, -2, 16, 34]))], [0.013] * 7), 0.020, "#24100a", HARD)
    for s in (-1, 1):
        F.cut(tube([on(s * a, b) for a, b in zip(np.radians([24, 30, 33]), np.radians([-10, -30, -55]))], [0.008] * 3), 0.016, "#24100a", HARD)
    rng = np.random.default_rng(3)
    for s in (-1, 1):   # thorns in two rows on each side, unequal
        for a, bs in ((16, (62, 40, 18)), (48, (48, 26, 4, -18, -40)), (72, (30, 8, -14))):
            for b in bs:
                q = on(s * math.radians(a + rng.uniform(-4, 4)), math.radians(b + rng.uniform(-4, 4)))
                n = unit((q - O) / (R * R))
                h = rng.uniform(0.030, 0.062)
                F.add(cone(q - n * 0.01, q + n * h + (0, 0.35 * h, 0), 0.024, 0.005), 0.018, "#b0641e", HARD, tag="red")
    # the tail: overlapping rings down the back, pointed at the sides, and the fan
    for i in range(6):
        y, w, dz = 1.500 - i * 0.100, 0.375 - i * 0.030, 0.300 - i * 0.016
        z = -0.055 - 0.010 * i
        lame = tergum((0, y + 0.075, z), (0, y - 0.066, z - 0.012), [(0, w * 0.86), (0.35, w * 0.98), (0.75, w * 1.025), (0.92, w * 1.055), (1, w * 1.05)], (1, 0, 0), dz / w)
        F.add(Prim(lambda P, f=lame: smax(f(P), P[:, 2] - 0.03, 0.015), lame.lo, lame.hi), 0.002, RED, HARD, tag="red")
        F.add(cone((w * 0.93, y - 0.01, z - 0.03), (w * 1.00, y - 0.120, z - 0.075), 0.050, 0.010), 0.014, RED, HARD, both=True, tag="red")
        F.add(cone((0, y - 0.01, z - dz * 0.96), (0, y - 0.075, z - dz - 0.034), 0.024, 0.007), 0.014, "#b0641e", HARD, tag="red")
    root = V3(0, 0.95, -0.29)
    for a, L, _ in ((0, 0.35, 0), (36, 0.38, 0), (70, 0.35, 0)):
        for s in ((1,) if a == 0 else (-1, 1)):
            d = unit(V3(s * math.sin(math.radians(a)), -math.cos(math.radians(a)) * 0.80, -0.62))
            v = unit(np.cross(d, (0, 0.6, -0.8)))
            M = np.stack([d, v, np.cross(d, v)], 1)
            leaf = plate([(0, -0.10, 0), (0.45, -0.20, 0), (0.86, -0.31, 0), (0.97, -0.22, 0), (1.01, 0, 0), (0.97, 0.22, 0), (0.86, 0.31, 0), (0.45, 0.20, 0), (0, 0.10, 0)], 0.085, 0.03)
            leaf = leaf.plus(cone((0, 0, 0), (0.90, 0, 0.01), 0.10, 0.045), 0.05)
            for g in (-0.75, -0.4, 0.4, 0.75):                    # ribs fanning out to the edge
                leaf = leaf.plus(tube([(0.30, g * 0.14, 0.02), (0.65, g * 0.25, 0.02), (0.96, g * 0.32, 0.01)], [0.026, 0.036, 0.030]), 0.03)
            F.add(placed(leaf, root + (s * 0.03 * (a > 0), 0.015 * (a > 40), 0.018 * a / 30), M, L), 0.004, RED, HARD, tag="red")

    # the breast: collar, a big shield with side plates, then belts down to the groin
    plate_ = dict(color=GOLD, mat=HARD, tag="gold")
    for s in (-1, 1):
        # flat slabs with blunt edges, like the paving of a crab's belly
        F.add(plate([(s * 0.010, 1.965, 0.205), (s * 0.150, 1.985, 0.200), (s * 0.310, 1.955, 0.115), (s * 0.325, 1.880, 0.112), (s * 0.170, 1.862, 0.200), (s * 0.010, 1.850, 0.222)], 0.080, 0.026), 0.004, **plate_)
        F.add(plate([(s * 0.095, 1.848, 0.212), (s * 0.180, 1.850, 0.192), (s * 0.330, 1.866, 0.095), (s * 0.345, 1.775, 0.088), (s * 0.290, 1.735, 0.120), (s * 0.168, 1.760, 0.204)], 0.080, 0.026), 0.004, **plate_)
        F.add(plate([(s * 0.160, 1.748, 0.206), (s * 0.285, 1.722, 0.125), (s * 0.330, 1.700, 0.090), (s * 0.315, 1.620, 0.095), (s * 0.220, 1.590, 0.170), (s * 0.115, 1.632, 0.218)], 0.080, 0.026), 0.004, **plate_)
        for x, y, z, r in ((0.10, 1.925, 0.250, 0.016), (0.155, 1.935, 0.240, 0.020), (0.205, 1.915, 0.215, 0.014), (0.215, 1.815, 0.205, 0.018), (0.265, 1.800, 0.172, 0.013), (0.235, 1.680, 0.198, 0.015)):
            F.add(sphere((s * x, y, z), r), 0.014, **plate_)
    F.add(plate([(-0.085, 1.850, 0.215), (0.085, 1.850, 0.215), (0.150, 1.765, 0.232), (0.105, 1.640, 0.242), (0, 1.605, 0.246), (-0.105, 1.640, 0.242), (-0.150, 1.765, 0.232)], 0.085, 0.030), 0.003, **plate_)
    F.add(tube([(0, 1.83, 0.258), (0, 1.74, 0.276), (0, 1.64, 0.284)], [0.012, 0.020, 0.010]), 0.030, **plate_)
    for i in range(6):
        y, w = 1.590 - i * 0.088, [0.300, 0.300, 0.285, 0.258, 0.225, 0.180][i]
        z, dz = 0.030 - 0.006 * i, [0.205, 0.212, 0.212, 0.205, 0.190, 0.165][i]
        belt = tergum((0, y + 0.062, z - 0.004), (0, y - 0.056, z + 0.008), [(0, w * 0.90), (0.3, w * 0.98), (0.8, w * 1.03), (0.93, w * 1.055), (1, w * 1.04)], (1, 0, 0), dz / w)
        F.add(Prim(lambda P, f=belt: smax(f(P), -0.02 - P[:, 2], 0.015), belt.lo, belt.hi), 0.002, **plate_)
        for s in (-1, 1):
            x = w * 0.50
            zz = z + dz * math.sqrt(1 - 0.25) + 0.004
            F.cut(tube([(s * x, y + 0.07, zz - 0.010), (s * x * 0.96, y, zz + 0.006), (s * x * 0.92, y - 0.075, zz + 0.006)], [0.006] * 3), 0.010, "#3a1808", HARD)
            F.add(sphere((s * w * 0.72, y - 0.028, z + dz * 0.69 + 0.012), 0.013), 0.012, **plate_)
    F.add(ellipsoid((0, 1.06, -0.02), (0.185, 0.115, 0.165)), 0.004, RED, HARD, tag="red")
    F.add(sphere(HIP + (0.012, 0.0, 0), 0.118), 0.004, JOINT, RUBBER, both=True, tag="joint")
    # caps over the gun arms
    cap = ellipsoid((0.475, 1.655, 0.035), (0.130, 0.115, 0.135))
    F.add(Prim(lambda P: smax(cap(P), 1.570 + 0.25 * (P[:, 0] - 0.4) - P[:, 1], 0.014), cap.lo, cap.hi), 0.004, RED, HARD, both=True, tag="red")
    F.add(tube([(0.375, 1.60, 0.135), (0.475, 1.588, 0.172), (0.590, 1.618, 0.085), (0.600, 1.62, -0.02), (0.52, 1.60, -0.10)], [0.011] * 5), 0.014, "#b8762a", HARD, both=True, tag="red")

    # the arm of the great claw, and that of the small one in short rings
    gold = (GOLD, "gold")
    F.add(sphere((0.34, 1.90, 0.05), 0.118), 0.01, JOINT, RUBBER, tag="joint")
    segment(F, (0.335, 1.885, 0.070), (0.600, 1.945, 0.120), 0.140, 0.142, (0, 1, 0.2), *gold)
    membrane(F, (0.560, 1.940, 0.115), (0.690, 1.975, 0.125), 0.128)
    segment(F, (0.645, 1.960, 0.120), (1.035, 2.105, 0.145), 0.122, 0.142, (0.1, -1, 0.1), *gold, thorns=3)
    membrane(F, (0.985, 2.090, 0.140), BIG_AT + BIG_M[:, 0] * 0.07, 0.126)
    F.add(sphere((-0.34, 1.87, 0.05), 0.105), 0.01, JOINT, RUBBER, tag="joint")
    L = [(-0.335, 1.865, 0.075), (-0.555, 1.850, 0.130), (-0.715, 1.850, 0.185), (-0.860, 1.885, 0.235)]
    for i, r in enumerate((0.124, 0.112, 0.106)):
        a, b = V3(L[i]), V3(L[i + 1])
        membrane(F, b - (b - a) * 0.2, b + (b - a) * 0.22, r * 0.92, 2)
        segment(F, a, b, r, r * 1.04, (0, 1, 0.2), *gold, thorns=1)
    membrane(F, L[3], SMALL_AT + SMALL_M[:, 0] * 0.05, 0.094)
    return F.mesh("torso")


def axes(d, v):
    d, v = unit(d), V3(v)
    v = unit(v - (v @ d) * d)
    return np.stack([d, v, np.cross(d, v)], 1)


# The claws in their own space: x from the wrist to the tips, y towards the movable finger, z through the flat of the hand
BIG_AT, BIG_M, BIG = V3(1.110, 2.160, 0.150), axes((-0.78, 0.62, 0.15), (0.62, 0.78, 0)), 0.60
SMALL_AT, SMALL_M, SMALL = V3(-0.935, 1.945, 0.265), axes((-0.22, 0.95, 0.16), (0.95, 0.22, 0.1)), 0.42
FIXED = ([(0.55, -0.22, 0), (0.90, -0.315, 0.01), (1.20, -0.290, 0.02), (1.42, -0.185, 0.03), (1.55, -0.060, 0.03)], [0.200, 0.160, 0.115, 0.070, 0.018])
MOVING = ([(0.72, 0.235, 0), (0.98, 0.370, 0.01), (1.25, 0.370, 0.02), (1.46, 0.255, 0.03), (1.60, 0.080, 0.03)], [0.150, 0.140, 0.105, 0.065, 0.016])


def claw(cell, at, M, s, seed, open_):
    """One claw; open_ lifts the movable finger by that many degrees."""
    ext = np.array([[x, y, z] for x in (-0.12, 1.72) for y in (-0.62, 0.72) for z in (-0.4, 0.4)]) * s @ M.T + at
    F = Field(ext.min(0), ext.max(0), cell)
    pl = lambda q: placed(q, at, M, s)
    shell = dict(color=RED, mat=HARD, tag="red")
    F.add(pl(cone((0.02, 0, 0), (0.25, -0.02, 0), 0.170, 0.260)), 0.0, **shell)
    F.add(pl(ellipsoid((0.43, -0.015, 0), (0.440, 0.400, 0.270))), 0.06 * s, **shell)
    F.add(pl(tube(*FIXED, flat=((0, 0, 1), 0.78))), 0.10 * s, tag="finger", color=RED, mat=HARD)
    # swollen lower edge with a row of knobs; a rim at the wrist
    F.add(pl(tube([(0.06, -0.20, 0), (0.28, -0.375, 0), (0.55, -0.405, 0), (0.85, -0.420, 0.01)], [0.05, 0.070, 0.070, 0.040])), 0.07 * s, color=GOLD, mat=HARD, tag="gold")
    rng = np.random.default_rng(seed)
    for i in range(7):
        x = 0.16 + i * 0.115
        y = -np.interp(x, [0.06, 0.28, 0.55, 0.85], [0.23, 0.425, 0.465, 0.455])
        F.add(pl(sphere((x, y, rng.uniform(-0.02, 0.02)), rng.uniform(0.034, 0.052))), 0.03 * s, color=GOLD, mat=HARD, tag="gold")
    F.add(pl(torus((0.035, 0, 0), (1, 0, 0), 0.170, 0.040)), 0.03 * s, color=GOLD, mat=HARD, tag="gold")
    for i in range(5):   # thorns on the upper edge
        x = 0.20 + i * 0.095
        y = 0.40 * math.sqrt(1 - ((x - 0.43) / 0.46) ** 2) - 0.02
        F.add(pl(cone((x, y, 0.02), (x + 0.035, y + rng.uniform(0.05, 0.085), 0.02), 0.042, 0.010)), 0.03 * s, **shell)
    # socket and yellow knuckles of the movable finger
    F.cut(pl(ellipsoid((0.830, 0.250, 0), (0.135, 0.190, 0.200))), 0.02 * s, JOINT, RUBBER)
    c, R = V3(0.74, 0.23, 0), rot((0, 0, 1), open_)
    mv = [R @ (V3(q) - c) + c for q in MOVING[0]]
    F.add(pl(sphere((0.745, 0.215, 0), 0.165)), 0.005, color=JOINT, mat=RUBBER, tag="joint")
    F.add(pl(tube(mv, MOVING[1], flat=((0, 0, 1), 0.80))), 0.01 * s, tag="finger", color=RED, mat=HARD)
    for z in (-1, 1):
        F.add(pl(ellipsoid((0.715, 0.215, 0.185 * z), (0.070, 0.090, 0.045))), 0.05 * s, color=GOLD, mat=HARD, tag="gold")
    F.add(pl(ellipsoid(V3(mv[0]) + (0.06, 0.135, 0), (0.12, 0.075, 0.115))), 0.04 * s, color=GOLD, mat=HARD, tag="gold")
    # teeth along the biting edges: blunt and broad at the root, small further out
    for path, rad, way in ((FIXED[0], FIXED[1], 1), (mv, MOVING[1], -1)):
        p, r = resample(path, rad, 6)
        i = 7
        while i < len(p) - 2:
            t = unit(p[i + 1] - p[i - 1])
            n = unit(np.cross((0, 0, 1), t)) * way
            big = rng.uniform(0.75, 1.35) * np.interp(i, [7, len(p)], [0.062, 0.026])
            q = p[i] + n * (r[i] * 0.90 - 0.01)
            F.add(pl(cone(q, q + n * big * 1.25 + t * big * 0.25, big, big * 0.30)), 0.012 * s, "#8e120a", CLAW, tag="tooth", soft=0.003)
            i += 2
    p = F.mesh("torso")
    pit, wart = armour(p, seed)
    Q = (p.P - at) @ M / s
    f = np.clip(p.tag("finger"), 0, 1)
    p.tags["red"] = np.clip(p.tag("red") + f, 0, 1)
    return p, Q, f, pit, wart, mv


def paint_claw(p, Q, f, pit, wart, mv):
    P = p.P
    c = colour(p, pit, wart)
    k = p.curvature(2)
    n1 = fbm(Q, (3, 14, 14), 3, 8)
    # dark blotches on the hand, worn yellow towards its edges
    hand = step(0.95, 0.75, Q[:, 0]) * p.tag("red")
    c = mix(c, lin("#b9701c"), hand * step(0.20, 0.40, np.abs(Q[:, 1])) * step(0.35, 0.65, fbm(Q, 5, 3, 3)) * 0.75)
    d, _, rid = cells(Q + fbm(Q, 6, 2, 1)[:, None] * 0.12, 5.2, 4)
    c = mix(c, lin("#1d0c08"), step(0.30, 0.16, d) * step(0.45, 0.6, rid) * hand * 0.85)
    # the fingers turn black in streaks, with a blood-red seam at the bite and orange tips
    blk = f * step(0.80, 1.00, Q[:, 0] + 0.30 * (n1 - 0.5))
    b = mix(lin("#0b0f12"), lin("#3f4a4e"), np.clip(step(0.45, 0.75, n1) * 0.7 + 0.5 * np.clip(k, 0, 1), 0, 1))
    c = mix(c, b, blk)
    seam = np.full(len(P), 9.0)
    for path, rad, way in ((FIXED[0], FIXED[1], 1), (mv, MOVING[1], -1)):
        q, r = resample(path, rad, 6)
        t = unit(np.gradient(q, axis=0))
        n = unit(np.cross((0, 0, 1), t)) * way
        e = q + n * r[:, None] * 0.95
        seam = np.minimum(seam, np.linalg.norm(Q[:, None] - e[None, 5:], axis=2).min(1))
    c = mix(c, lin("#a0140a"), step(0.075, 0.030, seam + 0.04 * (fbm(Q, 12, 2, 6) - 0.5)) * blk * 0.95)
    c = mix(c, lin("#b8330e"), step(1.42, 1.56, Q[:, 0]) * f)
    t = p.tag("tooth")
    c = mix(c, mix(lin("#8e0f08"), lin("#e0764a"), np.clip(0.2 + 0.9 * k, 0, 1)), t)
    p.rgb = np.clip(c, 0, 1)


def head(cell):
    fine = cell * 0.66
    thin = lambda r: max(r, 0.95 * fine)
    F = Field((-0.98, 1.78, -0.48), (0.42, 2.96, 0.64), fine)
    shell = dict(color=RED, mat=HARD, tag="red")
    gold = dict(color=GOLD, mat=HARD, tag="gold")
    # a broad helmet, low between the eyes, with a toothed beak-like spine over the brow
    F.add(ellipsoid((0, 2.125, 0.130), (0.215, 0.195, 0.215)), 0.0, **shell)
    F.add(ellipsoid((0, 2.030, 0.215), (0.175, 0.120, 0.150)), 0.04, **shell)
    F.add(tube([(0, 2.335, -0.02), (0, 2.345, 0.16), (0, 2.330, 0.30), (0, 2.345, 0.415)], [0.050, 0.048, 0.030, 0.006]), 0.04, **shell)
    for i in range(3):
        F.add(cone((0.018, 2.345 - 0.004 * i, 0.16 + i * 0.075), (0.048 - i * 0.008, 2.385 - 0.006 * i, 0.205 + i * 0.075), 0.014, 0.004), 0.008, both=True, **shell)
    for x, y, z, r in ((0.178, 2.105, 0.262, 0.020), (0.150, 2.060, 0.318, 0.017), (0.172, 2.050, 0.270, 0.013), (0.196, 2.165, 0.205, 0.018), (0.135, 2.015, 0.322, 0.014), (0.200, 2.120, 0.175, 0.013)):
        F.add(ellipsoid((x, y, z), (r, r, r)), 0.012, both=True, **shell)     # knobs on the cheeks
    # the eyes: tall green domes on short thick stalks
    for s in (-1, 1):
        F.add(cone((s * 0.070, 2.175, 0.215), (s * 0.112, 2.250, 0.292), 0.070, 0.074), 0.020, **shell)
        c = V3(s * 0.116, 2.268, 0.318)
        tilt = lambda q: q.turned((0, 0, 1), -s * 10, c).turned((1, 0, 0), -10, c)
        F.add(tilt(ellipsoid(c - (0, 0, 0.010), (0.092, 0.126, 0.044))), 0.010, "#8a4a14", HARD, tag="gold")
    # the mouth: a dark star closed by a ring of yellow jaws, and jointed feelers under it
    m = V3(0, 2.085, 0.355)
    F.add(ellipsoid(m - (0, 0, 0.02), (0.098, 0.088, 0.040)), 0.02, **shell)
    F.cut(ellipsoid(m + (0, 0, 0.02), (0.060, 0.056, 0.060)), 0.008, "#0c0505", WET, tag="maw")
    for i in range(8):
        a = (i + 0.5) / 8 * math.tau
        d = V3(math.cos(a), math.sin(a) * 0.95, 0)
        g = 1.0 + 0.32 * math.sin(i * 2.3 + 0.5)
        F.add(tube([m + d * 0.080 + (0, 0, 0.004), m + d * 0.058 + (0, 0, 0.034), m + d * (0.034 - 0.020 * g) + (0, 0, 0.030)], [0.015 * g, 0.013, 0.0035]), 0.003, "#c08a22", CLAW, tag="jaw", soft=0.002)
    for s in (-1, 1):
        for j, (x, y, L) in enumerate(((0.040, 1.990, 0.17), (0.082, 2.005, 0.21), (0.120, 2.030, 0.15))):
            a = V3(s * x, y, 0.335 - 0.018 * j)
            q = [a, a + (s * 0.020, -0.010, 0.075), a + (s * (0.030 + 0.02 * j), -0.35 * L, 0.115), a + (s * (0.016 + 0.03 * j), -0.75 * L, 0.095), a + (s * 0.03 * j, -L, 0.060)]
            for i in range(4):
                w = 0.019 - 0.004 * i
                F.add(cone(q[i], q[i + 1] + (q[i] - q[i + 1]) * 0.12, w * 0.80, w * 1.05), 0.002, "#a8601e", HARD, tag="red", soft=0.002)
    p = F.mesh("torso")
    return p


def eyes(cell):
    """The green domes alone, with a finer mesh for their honeycomb of facets."""
    F = Field((-0.22, 2.12, 0.23), (0.22, 2.42, 0.42), cell * 0.43)
    for s in (-1, 1):
        c = V3(s * 0.116, 2.268, 0.318)
        F.add(ellipsoid(c + (0, 0, 0.010), (0.080, 0.114, 0.072)).turned((0, 0, 1), -s * 10, c).turned((1, 0, 0), -10, c), 0.0, "#3f7a2c", GLASS)
    p = F.mesh("torso")
    P = p.P
    q = np.stack([np.abs(P[:, 0]) - 0.116, P[:, 1] - 2.268], 1)
    w = 0.0160                                       # two shifted lattices make the hexagons
    a = q / (w, w * 1.732)
    d = np.minimum(*[np.maximum(np.abs(b[:, 0]), np.abs(b[:, 0]) * 0.5 + np.abs(b[:, 1]) * 1.5) for b in (a - np.round(a), (a + 0.5) - np.round(a + 0.5))])
    rim = step(0.40, 0.50, d) * step(0.25, 0.5, p.N[:, 2])
    p.relief(lambda P, N: -0.0022 * rim)
    rr = np.hypot(q[:, 0] / 0.080, q[:, 1] / 0.114)
    g = mix(lin("#a3b83a"), lin("#2c7a30"), step(0.05, 0.62, rr + 0.25 * (fbm(P, 14, 2, 3) - 0.5)))
    g = mix(g, lin("#052019"), step(0.62, 0.98, rr))
    p.rgb = mix(g, g * 0.30, rim)
    return p


def paint_head(p, pit, wart):
    c = colour(p, pit, wart)
    P = p.P
    k = p.curvature(1)
    j = p.tag("jaw")
    c = mix(c, mix(lin("#54290a"), lin("#cf9a38"), np.clip(0.25 + 0.8 * k, 0, 1)), j)
    c = mix(c, lin("#4a1c0c"), j * step(0.052, 0.085, np.hypot(P[:, 0], P[:, 1] - 2.085)) * 0.85)
    p.rgb = np.clip(c, 0, 1)


# ---- limbs ----
def arm(cell, s):
    F = Field((0.36, 1.30, -0.12), (0.94, 1.74, 0.22), cell * 0.85)
    F.add(sphere(SH, 0.086), 0.0, JOINT, RUBBER, tag="joint")
    d = unit(EL - SH)
    segment(F, SH + d * 0.010, EL - d * 0.035, 0.086, 0.088, (0.2, 1, 0.1), RED, "red", thorns=2)
    membrane(F, EL - d * 0.070, EL + d * 0.004, 0.084)
    return flip(F.mesh(("right" if s > 0 else "left") + "_arm"), s)


def forearm(cell, s):
    F = Field((0.58, 0.94, -0.08), (0.96, 1.58, 0.30), cell * 0.85)
    d = unit(WR - EL)
    F.add(sphere(EL, 0.078), 0.0, JOINT, RUBBER, tag="joint")
    segment(F, EL + d * 0.012, WR, 0.078, 0.080, (1, 0, -0.2), RED, "red", thorns=2)
    membrane(F, WR - d * 0.03, WR + d * 0.03, 0.066, 2)
    hand = (WR + PALM) / 2 + (0.004, -0.018, 0.0)
    F.add(ellipsoid(hand, (0.052, 0.066, 0.060)), 0.004, RED, HARD, tag="red")
    # two black-tipped fingers and a thumb close round the grip
    for dz, r in ((-0.030, 0.024), (0.022, 0.025)):
        k0, k1 = PALM + (0.024, 0.018, dz), PALM + (0.016, -0.040, dz + 0.012)
        k2, k3 = PALM + (-0.030, -0.060, dz + 0.022), PALM + (-0.072, -0.030, dz + 0.020)
        F.add(cone(k0, k1, r, r * 1.06), 0.006, RED, HARD, tag="red")
        F.add(cone(k1, k2, r * 0.86, r * 0.92), 0.002, RED, HARD, tag="red")
        F.add(cone(k2, k3, r * 0.80, 0.006), 0.003, BLACK, CLAW, tag="nail")
    F.add(cone(PALM + (-0.010, 0.045, 0.045), PALM + (-0.046, 0.022, 0.074), 0.023, 0.021), 0.006, RED, HARD, tag="red")
    F.add(cone(PALM + (-0.046, 0.022, 0.074), PALM + (-0.086, -0.004, 0.066), 0.018, 0.005), 0.003, BLACK, CLAW, tag="nail")
    return flip(F.mesh(("right" if s > 0 else "left") + "_forearm"), s)


def leg(cell, s):
    F = Field((0.02, -0.02, -0.26), (0.90, 1.34, 0.50), cell * 0.95)
    F.add(sphere(HIP, 0.112), 0.0, JOINT, RUBBER, tag="joint")
    d = unit(KNEE - HIP)
    segment(F, HIP + d * 0.035, KNEE - d * 0.040, 0.142, 0.112, (1, 0, 0.35), RED, "red", thorns=3)
    F.add(tube([HIP + d * 0.10 + (0.01, 0, 0.135), HIP + d * 0.27 + (0.01, 0, 0.128), HIP + d * 0.43 + (0.01, 0, 0.114)], [0.014, 0.022, 0.016]), 0.026, RED, HARD, tag="red")
    membrane(F, KNEE - d * 0.085, KNEE + d * 0.050, 0.104, 4)
    F.add(ellipsoid(KNEE + (0.010, -0.005, 0.072), (0.062, 0.082, 0.044)), 0.010, RED, HARD, tag="red")        # knee cap
    F.add(cone(KNEE + (0.010, -0.015, 0.085), KNEE + (0.016, 0.070, 0.168), 0.034, 0.006), 0.016, RED, HARD, tag="red")
    e = unit(ANKLE - KNEE)
    segment(F, KNEE + e * 0.035, ANKLE - e * 0.020, 0.098, 0.092, (0.25, 0, 1), RED, "red", thorns=3)
    membrane(F, ANKLE - e * 0.055, ANKLE + e * 0.030, 0.078)
    h = unit(BALL - ANKLE)
    segment(F, ANKLE + h * 0.020, BALL + h * 0.010, 0.070, 0.068, (0.2, 1, 0.2), RED, "red", thorns=1)
    F.add(ellipsoid(BALL, (0.066, 0.050, 0.066)), 0.004, JOINT, RUBBER, tag="joint")
    # three walking toes of two joints, the last one a dark spike
    for x, z, w in ((0.315, 0.330, 0.9), (0.540, 0.385, 1.0), (0.755, 0.280, 0.95)):
        tip = V3(x, 0.010, z)
        j = BALL + (tip - BALL) * 0.50
        j[1] = 0.078
        u = unit(j - BALL)
        F.add(tergum(BALL + u * 0.025, j, [(0, 0.030 * w), (0.2, 0.039 * w), (0.75, 0.036 * w), (0.92, 0.044 * w), (1, 0.044 * w)], (0, 1, 0)), 0.004, RED, HARD, tag="red")
        F.add(sphere(j, 0.031 * w), 0.003, JOINT, RUBBER, tag="joint")
        F.add(tube([j, j + (tip - j) * 0.45 + (0, 0.014, 0), tip], [0.033 * w, 0.026 * w, 0.006]), 0.003, BLACK, CLAW, tag="nail", soft=0.008)
    b = V3(0.40, 0.012, -0.165)     # a spur behind
    F.add(tube([ANKLE + (0.01, -0.09, 0.02), ANKLE + (0.03, -0.15, -0.065), b], [0.034, 0.028, 0.007]), 0.010, BLACK, CLAW, tag="nail", soft=0.008)
    F.cut(box((0.5, -0.2, 0), (2, 0.2, 2)), 0.004)
    return flip(F.mesh(("right" if s > 0 else "left") + "_leg"), s)


def flip(p, s):
    """The left limb is the right one mirrored; the noise in relief and paint differs."""
    if s < 0:
        p.P = p.P * (-1, 1, 1)
        p.T = p.T[:, ::-1]
        p.renormal()
    return p


def thinned(pieces, most):
    """Takes triangles away where the surface is flat until all pieces together have at most `most`; paint is kept."""
    import bpy
    ratio = most / sum(len(p.T) for p in pieces)
    if ratio >= 1:
        return pieces
    for p in pieces:
        me = bpy.data.meshes.new("thin")
        me.from_pydata(p.P.tolist(), [], p.T.tolist())
        ob = bpy.data.objects.new("thin", me)
        bpy.context.scene.collection.objects.link(ob)
        ob.modifiers.new("d", "DECIMATE").ratio = ratio
        ev = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
        ev.calc_loop_triangles()
        P = np.array([v.co[:] for v in ev.vertices])
        T = np.array([t.vertices[:] for t in ev.loop_triangles])
        bpy.data.objects.remove(ob)
        tree = KDTree(len(p.P))
        for i, v in enumerate(p.P):
            tree.insert(v, i)
        tree.balance()
        near = [tree.find_n(q, 3) for q in P]
        I = np.array([[a[1] for a in n] for n in near])
        w = 1 / (np.array([[a[2] for a in n] for n in near]) + 1e-4)
        w /= w.sum(1)[:, None]
        for k in ("rgb", "mats", "W", "ao"):
            a = getattr(p, k)
            setattr(p, k, (a[I] * (w[..., None] if a.ndim == 2 else w)).sum(1))
        p.P, p.T, p.tags = P, T, {}
        p.renormal()
    return pieces


def golden_shell(parts, eyes, cell):
    """Armoured variant with the bright breastplate and uneven claws of UP010."""
    body, head, crusher, cutter = parts[:4]
    for p in parts:
        red, green = p.rgb[:, :2].T
        gold = np.clip((green / (red + .0001) - .17) * 7, 0, 1)
        p.rgb *= [1.16, 1.02, .66] * (1 + gold[:, None] * [.38, .59, .24])

    for p in (head, eyes):
        p.P = (p.P - [0, 2.12, .16]) * [1.25, 1.05, 1.34] + [0, 2.12, .218]
    eyes.P[:, 1] = 2.215 + (eyes.P[:, 1] - 2.26) * .74 + np.abs(eyes.P[:, 0]) * .288
    eyes.P[:, 0] *= 1.12
    eyes.P[:, 2] += .053
    eyes.rgb = (.045 + eyes.rgb[:, 1:2] * 2.32) * [.37, 1, .07]
    head.P[:, 1] += .106 * np.clip((2.036 - head.P[:, 1]) / .242, 0, 1)

    x, y, _ = body.P.T.copy()
    body.P *= [1.08, 1, 1.14]
    for side, claw_part, anchor in [(1, crusher, BIG_AT), (-1, cutter, SMALL_AT)]:
        pivot = V3(.52 * side, 1.84, 0)
        weight = np.clip((side*x - .47)/.195, 0, 1) * np.clip((y - 1.54)/.18, 0, 1)
        M = rot((0,1,0), -side*8) @ rot((0,0,1), 9 if side > 0 else 10) @ np.diag([1.18,1.26,1])
        wrist = M @ (anchor * [1.08,1,1.14] - pivot) + pivot
        body.P += ((body.P - pivot) @ M.T + pivot - body.P) * weight[:, None]
        delta = claw_part.P - anchor
        if side > 0:
            delta = (delta @ rot((0,0,1),38).T * [1.28,1.38,1.72]) @ rot((0,0,1),-34).T
            claw_part.rgb *= [1.18,1.12,.98]
        else:
            delta = (delta * [1.31,1.13,1.29]) @ rot((0,0,1),-26).T
        claw_part.P = delta @ rot((0,1,0),2*side).T + wrist

    # Mirror only the rigid carapace. Keep weapon hands on their original rig.
    for p in [body, head, crusher, cutter, eyes]:
        p.P[:, 0] *= -1
        p.T = p.T[:, ::-1]
    for p in parts[4:8]:
        p.P *= [1.09,1,1.15]
    for p in parts[8:]:
        x,y,z = p.P.T
        x[:] = np.sign(x) * ((np.abs(x)-.31)*1.31 + .37 + .121*np.clip(1-y,0,1))
        z *= 1.31
        p.rgb *= 1 - np.clip((1-y[:,None])*1.5,0,1) * [.87,.33,.04]
    for p in parts + [eyes]:
        p.renormal()

    # On the otherwise rigid shell the weights drive independent upper
    # pincers. Mark them before merging, where the antennae cross the tips.
    for p in (body, head, crusher, cutter, eyes):
        p.W[:] = 0
        p.W[:, TORSO] = 1
    x,y,_ = body.P.T
    w = step(.52,.76,np.abs(x))*step(1.57,1.8,y)
    body.W[:, TORSO] = 1-w
    body.W[:, ARM_L] = w*(x<0)
    body.W[:, ARM_R] = w*(x>=0)
    for p, bone in [(crusher, ARM_L), (cutter, ARM_R)]:
        p.W[:, TORSO] = 0
        p.W[:, bone] = 1
    details = []
    def ridge(points, radii, c, flat=1, axis=(0,0,1), end=None):
        n = 8 if cell > CELL*1.6 else 18
        steps = 2 if n == 8 else 5
        q=np.column_stack([points,radii]);q=np.vstack([q[0],q,q[-1]])
        S=[]
        for j in range(len(q)-3):
            a,h,k,f=q[j:j+4]
            for t in np.arange(steps)/steps:
                S.append(h+.5*t*(k-a+t*(2*a-5*h+4*k-f+t*(3*h-3*k+f-a))))
        S=np.array(S+[q[-2]])
        p=S[:,:3];w=unit(np.gradient(p,axis=0));u=unit(np.cross(w,axis));vv=np.cross(u,w)
        theta=np.arange(n)*2*np.pi/n
        pts=p[:,None,:]+np.maximum(.0001,S[:,3,None,None])*(np.cos(theta)[None,:,None]*u[:,None,:]+flat*np.sin(theta)[None,:,None]*vv[:,None,:])
        idx=np.arange((len(S)-1)*n);nn=(idx//n)*n+(idx+1)%n
        tris=np.vstack([np.stack([idx,idx+n,nn],1),np.stack([nn,idx+n,nn+n],1)])
        F=pts.reshape(-1,3)
        mix=np.repeat(np.linspace(0,1,len(S)),n)[:,None]
        color=(1-mix)*np.array(c)+mix*np.array(end or c)
        color*=np.random.default_rng(4).uniform(.79,1.13,(len(F),1))

        # Close both ends and bind to the rigid torso.
        caps = []
        for i in range(1,n-1):
            caps.extend([(0,i,i+1),(len(F)-n,len(F)-n+i+1,len(F)-n+i)])
        piece = Piece("torso", F, np.vstack([tris,caps])[:, ::-1], cell)
        piece.rgb = color
        piece.mats[:, HARD] = 1
        if points[-1][1] > 2.9:  # flexible antenna, fixed at its base
            piece.W[:, HEAD] = mix[:,0]
        piece.W[:, TORSO] = 1-piece.W[:, HEAD]
        details.append(piece)

    shell=(.31,.075,.013)
    dark=(.041,.012,.004)
    tip=(.86,.48,.18)
    for s in [-1,1]:
        def arc(paths,*args,**kw):ridge([(s*x,y,z) for x,y,z in paths],*args,**kw)
        arc([(.042,2.316,.35),(.128,2.558,.391),(.321,2.825,.348),(.642,3.038,.152),(1.04,3.105,-.14),(1.38,2.969,-.47)],[.032,.017,.014,.013,.01,.001],shell,end=tip)
        arc([(.005,2.28,.52),(.107,2.354,.481),(.21,2.395,.416),(.275,2.38,.284),(.301,2.29,.14)],[.004,.046,.067,.049,.001],dark,1.5,end=shell)
        arc([(.11,2.07,.37),(.195,2.071,.479),(.217,1.961,.563),(.155,1.865,.615),(.04,1.903,.656)],[.02,.062,.053,.03,.001],shell,.75,end=dark)
        arc([(.13,2.09,.453),(.13,1.99,.55),(.10,1.951,.611),(.04,1.974,.67)],[.013,.034,.025,.001],dark,end=tip)
        for j in range(3):
            arc([(.14,2.14-j*.058,.38),(.237,2.15-j*.069,.378),(.284,2.16-j*.074,.31),(.369,2.21-j*.079,.137)],[.002,.047,.043,.001],dark,end=shell)
        for j in range(3):
            arc([(.23,2.08-j*.064,.05),(.417,2.211-j*.085,.012),(.56,2.305-j*.104,-.058),(.626,2.45-j*.11,-.11)],[.054,.108,.049,.001],dark,.83,end=shell)
        for j in range(2):
            arc([(.2,1.14-j*.17,.03),(.364,1.16-j*.17,.06),(.515,1.112-j*.185,.02),(.604,1.03-j*.2,-.04)],[.014,.141,.085,.001],dark,1.29,end=shell)
    ridge([(0,2.19,-.25),(0,2.305,.01),(0,2.365,.205),(0,2.375,.393),(0,2.305,.554),(0,2.247,.619)],[.01,.215,.161,.083,.04,.001],dark,.63,(0,1,0),shell)
    return details


def build(cell):
    body, hd, ey = carapace(cell), head(cell), eyes(cell)
    big = claw(cell * 0.92, BIG_AT, BIG_M, BIG, 7, 14)
    small = claw(cell * 0.85, SMALL_AT, SMALL_M, SMALL, 12, 24)
    limbs = [f(cell, s) for f in (arm, forearm, leg) for s in (1, -1)]
    b, h = armour(body), armour(hd, 3)
    body.shade((hd, big[0], small[0]), reach=0.30)
    hd.shade((body,), reach=0.25)
    body.rgb = colour(body, *b)
    paint_head(hd, *h)
    for q in (big, small):
        q[0].shade((body,), reach=0.25)
        paint_claw(*q)
    for i, p in enumerate(limbs):
        a = armour(p, i)
        p.shade((body,) + ((limbs[i % 2 + 2],) if i < 2 else (limbs[i % 2],) if i < 4 else ()), reach=0.22)
        p.rgb = colour(p, *a)
        n = p.tag("nail")
        p.rgb = np.clip(mix(p.rgb, mix(lin("#0c1013"), lin("#57504a"), np.clip(0.25 + 0.9 * p.curvature(1), 0, 1)), n), 0, 1)
    f = lambda v: [float(x) for x in v]
    far = cell > 1.6 * CELL
    ey, = thinned([ey], 2400 if far else 60000)
    parts = thinned([body, hd, big[0], small[0]] + limbs, 32000 if far else 290000)
    details = golden_shell(parts, ey, cell)
    return [merge(parts[:4] + [ey] + details)] + parts[4:], {
        "height": 2.65, "shoulder": f(SH*[1.09,1,1.15]), "elbow": f(EL*[1.09,1,1.15]), "palm": f(PALM*[1.09,1,1.15]), "hip": [.252,1.16,0], "hold": [0.16, 1.44, 0.38],
        "shell_weights": True, "two_legs": True, "has_neck": False, "back_depth": 0.45,
        "uniforms": {"shell_gloss": 0.55, "shell_bumps": 0.9, "rim_strength": 0.08}}
