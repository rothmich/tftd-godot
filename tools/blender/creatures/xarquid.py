# The Xarquid after its painting: a nautilus as big as a car. A coiled shell, purple over the back with cream flames running
# in between the growth ribs; in front of it a leathery green hood with glowing spots and a pale rim; under its corners the
# red eyes; below, a bush of thin brown tentacles, curling. Shell and head are meshed apart and put together at the end,
# the tentacles are swept tubes; their two halves are the legs of the rig.
import bpy
from creature_lib import *

CELL = 0.0135   # of the shell; hood and eyes are finer
FAR = 2.0
NEAR_TRIS, FAR_TRIS = 340000, 34000
CREAM, PLUM, NIGHT = "#b5a67c", "#5c3343", "#160c12"
GREEN, MOSS, LIME, RIM = "#1d5428", "#0a2e24", "#85a046", "#b5ae80"
FLESH, UMBER, TAN = "#45302b", "#1c1110", "#8a6046"

# ---- the spiral ----
C = V3(0, 1.45, -0.45)
R0, GROW, END = 0.1076, 0.160, 12.02   # radius of the middle line R0 * exp(GROW * angle), two turns
RIBS = 16.0                            # ribs per radian / 2 pi


def spiral(P):
    """For each point the nearest whorl: (distance, angle along the spiral, outward -1..1, sideways -1..1)."""
    z, y = P[:, 2] - C[2], P[:, 1] - C[1]
    r = np.hypot(z, y)
    th = np.arctan2(-y, z) % math.tau
    k0 = np.floor(np.log(np.maximum(r, 1e-4) / R0) / (GROW * math.tau) - th / math.tau)
    best = [np.full(len(P), 9.0), np.zeros(len(P)), np.zeros(len(P)), np.zeros(len(P))]
    for dk in (-1, 0, 1, 2):
        a = th + (k0 + dk) * math.tau
        ok = (a > 0.2) & (a < END + 0.35)
        ac = np.clip(a, 0.2, END)
        rc = R0 * np.exp(GROW * ac)
        rr, rx = rc * 0.455, np.minimum(rc * 0.80, 0.50 + 0.15 * step(9.5, 12.5, ac))
        u, v = (r - rc) / rr, np.abs(P[:, 0]) / rx
        n = 2.25
        q = (np.abs(u) ** n + v ** n) ** (1 / n)
        g = np.hypot(u / rr, v / rx) / np.maximum(q, 1e-6)
        d = (q - 1) / np.maximum(g, 1 / np.maximum(rr, rx))
        rib = np.cos(ac * RIBS + 0.55 * v * v)
        grown = step(4.0, 8.0, ac) * rc
        d = d - grown * (0.050 * np.maximum(0.5 + 0.5 * rib, 0) ** 1.7)
        # the mouth: a flaring lip
        d = d - 0.030 * step(END - 0.22, END, ac)
        d = np.maximum(d, (a - END) * rc)
        d = np.where(ok, d, 9.0)
        take = d < best[0]
        for i, val in enumerate((d, ac, u, np.sign(P[:, 0]) * v)):
            best[i] = np.where(take, val, best[i])
    return best


def coil(cell):
    F = Field((-0.80, 0.18, -1.75), (0.80, 2.78, 0.95), cell)
    F.add(custom(lambda P: spiral(P)[0] * 0.8, (-0.72, 0.22, -1.70), (0.72, 2.74, 0.90)), 0.0, CREAM, HARD)
    F.add(ellipsoid(C, (0.10, 0.16, 0.16)), 0.03, PLUM, HARD)
    # the mouth is hollow
    for a, k in ((END + 0.02, 0.82), (END - 0.16, 0.74)):
        rc = R0 * math.exp(GROW * a)
        c = C + V3(0, -math.sin(a), math.cos(a)) * rc
        F.cut(ellipsoid(c, (0.62 * k, 0.20, rc * 0.455 * k)), 0.03, "#2a1a16", WET)
    return F.mesh("torso")


# ---- the hood ----
HZ = [-0.05, 0.10, 0.25, 0.45, 0.62, 0.80, 0.98, 1.15, 1.30, 1.40, 1.46]
HW = [0.700, 0.710, 0.700, 0.665, 0.605, 0.515, 0.395, 0.265, 0.155, 0.080, 0.020]
HY = [2.23, 2.22, 2.20, 2.145, 2.00, 1.755, 1.46, 1.22, 1.075, 1.01, 0.985]
HD = [0.84, 0.82, 0.80, 0.80, 0.73, 0.56, 0.36, 0.19, 0.09, 0.035, 0.01]
_h = resample(np.stack([HZ, HW, HY, HD], 1), 0)[0].T


def hood_w(z):
    return np.interp(z, _h[0], _h[1])


def hood_y(x, z):
    w = np.maximum(hood_w(z), 0.02)
    u = np.minimum(np.abs(x) / w, 1.25)
    return np.interp(z, _h[0], _h[2]) - np.interp(z, _h[0], _h[3]) * (0.10 * u + 0.90 * u ** 3.0)


def hood_rear(x):
    return 0.435 - 0.415 * (np.abs(x) / 0.70) ** 4.2


def hood_field(P):
    x, y, z = P.T
    e = 0.01
    h = hood_y(x, z)
    gx, gz = (hood_y(np.abs(x) + e, z) - h) / e, (hood_y(x, z + e) - h) / e
    s = np.sqrt(1 + np.minimum(gx * gx + gz * gz, 16.0))
    u = np.abs(x) / np.maximum(hood_w(z), 0.02)
    thick = 0.040 - 0.012 * step(0.5, 1.0, u)
    plan = np.maximum(np.maximum(np.abs(x) - hood_w(z), z - 1.435), (hood_rear(x) - z) * 0.75)
    return smax(np.abs(y - h) / s - thick, plan, 0.03) * 0.9


def hood_rim():
    z = np.linspace(1.455, 0.03, 26)
    side = np.stack([hood_w(z), hood_y(hood_w(z), z), z], 1)
    x = 0.69 * (1 - np.linspace(0.0, 1.0, 14) ** 1.6)
    back = np.stack([x, hood_y(x, hood_rear(x)), hood_rear(x)], 1)
    return side, back


EYE, EYE_R, LOOK = V3(0.485, 1.190, 0.53), 0.150, V3(0.94, -0.08, 0.33) / np.linalg.norm((0.94, -0.08, 0.33))
CROWN = V3(0, 0.985, 0.80)


def sheaths():
    """Where the tentacles come out: (root, direction, size), right half."""
    out = []
    for ring, (n, k, dz) in enumerate(((11, 1.0, 0.0), (7, 0.60, 0.07), (3, 0.25, 0.11))):
        for i in range(n):
            a = math.radians(-84 + 168 * (i + 0.5) / n + ring * 6)
            root = CROWN + V3(0.345 * k * math.cos(a) + 0.015, 0.165 * k * math.sin(a), dz)
            d = V3(1.15 * k * math.cos(a), 0.50 * k * math.sin(a) - 0.16, 1.0)
            d = d / np.linalg.norm(d)
            for t in (0.0, 0.06, 0.12):   # clear of the hood, with room for the sway
                q = root + d * t
                root[1] += min(0.0, hood_y(min(q[0], hood_w(q[2])), q[2]) - 0.175 - q[1])
            out.append((root, d, 1.0 - 0.12 * ring))
    return out


def front(cell):
    """Hood, head, eyes, the crown of sheaths and the funnel."""
    F = Field((-0.80, 0.50, -0.25), (0.80, 2.36, 1.55), cell)
    fl = dict(mat=SKIN, tag="flesh")
    F.add(ellipsoid((0, 1.20, 0.38), (0.470, 0.370, 0.440)), 0.0, FLESH, **fl)
    F.add(ellipsoid((0, 1.45, 0.45), (0.46, 0.42, 0.36)), 0.08, FLESH, **fl)
    F.add(ellipsoid((0, 1.62, 0.24), (0.50, 0.36, 0.36)), 0.08, FLESH, **fl)
    F.add(ellipsoid((0, 1.70, 0.52), (0.46, 0.30, 0.26)), 0.08, FLESH, **fl)
    F.add(ellipsoid((0, 1.22, 0.72), (0.380, 0.260, 0.300)), 0.08, FLESH, **fl)
    F.add(ellipsoid(CROWN + (0, 0.01, -0.06), (0.365, 0.215, 0.170)), 0.07, FLESH, **fl)
    for root, d, s in sheaths():
        F.add(tube([root - d * 0.10, root + d * 0.01, root + d * 0.105 * s], [0.052 * s, 0.050 * s, 0.037 * s]), 0.016, FLESH, both=True, tag="flesh")
        F.cut(sphere(root + d * 0.125 * s, 0.028), 0.012, UMBER, both=True, tag="flesh")
        for k in (0.0, 0.035, 0.070):
            F.cut(torus(root + d * k * s, d, 0.053 * s, 0.0055), 0.007, both=True)
    # folds round the head, running back from the crown past the eye
    for i in range(6):
        y = 0.80 + i * 0.065
        F.cut(tube([(0.20 + i * 0.030, y - 0.02, 0.80), (0.36 + i * 0.016, y, 0.60), (0.445 + i * 0.006, y + 0.02, 0.40), (0.42, y + 0.06, 0.20)], [0.006, 0.012, 0.012, 0.005]), 0.022, both=True)
    # the funnel
    F.add(tube([(0, 0.92, 0.40), (0.0, 0.80, 0.58), (0.0, 0.735, 0.78), (0.0, 0.745, 0.92)], [0.18, 0.125, 0.088, 0.100]), 0.05, FLESH, **fl)
    F.cut(tube([(0, 0.735, 0.80), (0, 0.748, 1.02)], [0.058, 0.074]), 0.012, UMBER, WET)
    for z in (0.60, 0.67, 0.74, 0.81):
        F.cut(torus((0, 0.80 - (z - 0.58) * 0.30, z), (0, -0.30, 1), 0.112 - (z - 0.6) * 0.10, 0.007), 0.012)
    # eyes: ball, pupil, thick lids
    out = LOOK
    F.add(ellipsoid(EYE - out * 0.05, (0.150, 0.185, 0.185)), 0.06, FLESH, both=True, **fl)
    F.cut(sphere(EYE + out * 0.10, 0.135), 0.02, both=True)
    F.add(sphere(EYE, EYE_R - 0.005), 0.0, "#3a0404", WET, both=True, soft=0.0012, tag="eye")   # a finer ball goes over it
    up = V3(0, 1, 0) - out * out[1]
    fw = np.cross(out, up)
    for r0, sgn, bulge in ((0.158, 1, 0.040), (0.158, -1, 0.034)):   # upper and lower lid, meeting in two corners
        pts = []
        for t in np.linspace(-1, 1, 9):
            h = math.cos(t * math.pi / 2) ** 0.8
            q = fw * t * 0.135 + up * sgn * h * (0.100 if sgn > 0 else 0.108)
            pts.append(EYE + q + out * math.sqrt(max(r0 ** 2 - q @ q, 0.0016)))
        F.add(tube(pts, [0.020] + [bulge * 0.85] * 7 + [0.020]), 0.012, "#5d3f3c", both=True, tag="lid", soft=0.003)
        F.add(tube([p * 1.0 + up * sgn * 0.050 - out * 0.030 for p in pts], [0.012] + [0.024] * 7 + [0.012]), 0.016, "#4a302c", both=True, tag="lid")
    # the hood over it all
    F.add(custom(hood_field, (-0.74, 0.95, -0.02), (0.74, 2.30, 1.50)), 0.006, GREEN, SKIN, tag="hood", soft=0.002)
    side, back = hood_rim()
    z = np.linspace(0.46, 1.43, 12)
    F.add(tube(np.stack([z * 0, hood_y(z * 0, z) + 0.036, z], 1), np.interp(z, [0.46, 0.9, 1.43], [0.030, 0.024, 0.014])), 0.022, GREEN, SKIN, tag="hood")
    for u, r in ((0.40, 0.013), (0.72, 0.011)):   # weaker ribs beside the keel
        z = np.linspace(0.46, 1.34, 12)
        x = hood_w(z) * u
        F.add(tube(np.stack([x, hood_y(x, z) + 0.026, z], 1), [0.004] + [r] * 10 + [0.004]), 0.022, GREEN, SKIN, both=True, tag="hood")
    F.add(tube(side[::2], np.interp(side[::2, 2], [0.0, 0.4, 1.1, 1.46], [0.046, 0.040, 0.030, 0.026])), 0.018, RIM, CLAW, both=True, tag="rim", soft=0.003)
    F.add(tube(back[::2], np.interp(back[::2, 0], [0, 0.69], [0.034, 0.046])), 0.018, RIM, CLAW, both=True, tag="rim", soft=0.003)
    tip = V3(0, hood_y(0, 1.445), 1.445)
    F.add(tube([tip + (-0.055, -0.004, -0.035), tip + (0, 0.004, 0.004), tip + (0.055, -0.004, -0.035)], [0.028, 0.031, 0.028]), 0.014, RIM, CLAW, tag="rim", soft=0.003)
    return F.mesh("torso")


# ---- tentacles ----
def walk(rng, root, d, s, i):
    """The path of one tentacle: it sways, kinks and curls up at the end, under the hood and above the floor."""
    L = rng.uniform(1.05, 1.95) * (0.75 + 0.25 * s)
    ds = 0.02
    n = int(L / ds)
    p, u = root - d * 0.06, d.copy()
    f, ph, amp = rng.uniform(1.4, 3.4, 2), rng.uniform(0, math.tau, 2), rng.uniform(3.5, 9.0, 2)
    curl = rng.choice([-1, 1]) * rng.uniform(8, 19) if rng.random() < 0.8 else 0.0
    droop = rng.uniform(-0.7, 1.0) - 0.9 * d[1]
    plane = rng.uniform(0, math.tau)
    pts = [p.copy()]
    for k in range(n):
        t = k / n
        side = np.cross((0, 1, 0), u)
        side /= max(np.linalg.norm(side), 1e-6)
        up = np.cross(u, side)
        grow = step(0.05, 0.35, t)
        a = side * amp[0] * math.sin(f[0] * k * ds * math.tau + ph[0]) + up * amp[1] * math.sin(f[1] * k * ds * math.tau + ph[1])
        a = a * grow - V3(0, 1, 0) * droop * grow * (1 - t)
        a = a + (side * math.cos(plane) + up * math.sin(plane)) * curl * step(0.62, 0.95, t)
        if p[1] < 0.16:
            a = a + V3(0, 1, 0) * (0.16 - p[1]) * 70
        if p[2] > 1.60:
            a = a - V3(0, 0, 1) * (p[2] - 1.60) * 40
        if abs(p[0]) > 1.05:
            a = a - V3(1, 0, 0) * (abs(p[0]) - 1.05) * 40
        if p[2] < 1.48 and p[0] < hood_w(p[2]) + 0.06:   # the hood hangs above
            gap = hood_y(p[0], p[2]) - 0.10 - p[1]
            if gap < 0.06:
                a = a - V3(0, 1, 0) * (0.06 - gap) * 120
        u = u + a * ds
        u /= np.linalg.norm(u)
        p = p + u * ds
        p[1] = max(p[1], 0.035)
        p[0] = max(p[0], -0.10)
        if p[2] < 1.50 and p[0] < hood_w(p[2]) + 0.05:
            p[1] = min(p[1], hood_y(p[0], p[2]) - 0.150)
        pts.append(p.copy())
    return np.array(pts)


def sweep(path, r, sides):
    """A tube round a path: points, triangles, and the place of each point along and around it."""
    T = np.gradient(path, axis=0)
    T /= np.linalg.norm(T, axis=1)[:, None]
    X = np.cross(T[0], (0.3, 1, 0.2))
    X /= np.linalg.norm(X)
    n = len(path)
    P, A = [], []
    for i in range(n):
        X = X - T[i] * (X @ T[i])
        X /= np.linalg.norm(X)
        Y = np.cross(T[i], X)
        a = np.arange(sides) / sides * math.tau
        P.append(path[i] + r[i] * (np.cos(a)[:, None] * X + np.sin(a)[:, None] * Y))
        A.append(a)
    P, A = np.vstack(P), np.concatenate(A)
    i, j = np.meshgrid(np.arange(n - 1), np.arange(sides), indexing='ij')
    a, b = (i * sides + j).ravel(), (i * sides + (j + 1) % sides).ravel()
    tri = np.vstack([np.stack([a, b, b + sides], 1), np.stack([a, b + sides, a + sides], 1)])
    tip = len(P)
    P = np.vstack([P, path[-1] + T[-1] * r[-1] * 1.5])
    last = (n - 1) * sides
    tri = np.vstack([tri, np.stack([last + np.arange(sides), last + (np.arange(sides) + 1) % sides, np.full(sides, tip)], 1)])
    return P, tri, np.r_[np.repeat(np.arange(n) / (n - 1), sides), 1.0], np.r_[A, 0.0]


def tentacles(slot, seed, far):
    rng = np.random.default_rng(seed)
    s = 1 if slot == "right_leg" else -1
    Ps, Ts, ts, rs, base = [], [], [], [], 0
    for i, (root, d, size) in enumerate(sheaths()):
        path = walk(rng, root, d, size, i)
        fine = resample(path, 0, 2)[0] if not far else path[::4]
        n = len(fine)
        t = np.arange(n) / (n - 1)
        w = rng.choice([0.72, 0.9, 1.05, 1.3]) * size
        r = w * (0.0075 + 0.0285 * (1 - t) ** 0.9 + 0.006 * np.exp(-((t - 0.97) / 0.03) ** 2))
        if not far:   # rings, closer towards the tip
            r = r * (1 + 0.10 * np.sin(np.cumsum(np.full(n, 1.25 + 0.4 * t))) + 0.16 * (noise(np.stack([t * n * 0.13, t * 0 + i, t * 0], 1), 1.0, seed) - 0.5))
        P, T, at, a = sweep(fine, r, 10 if not far else 5)
        Ps.append(P * (s, 1, 1)); Ts.append((T if s > 0 else T[:, ::-1]) + base)
        ts.append(at); rs.append(np.full(len(P), rng.random()))
        base += len(P)
    p = Piece(slot, np.vstack(Ps), np.vstack(Ts), 0.01)
    p.mats[:, SKIN] = 1
    p.W[:, TORSO] = 1
    t, rnd = np.concatenate(ts), np.concatenate(rs)
    P, N = p.P, p.N
    k = p.curvature(0)
    c = mix(lin("#2a1913"), lin("#54382a"), step(0.25, 0.7, fbm(P, 12, 3, 5) + 0.25 * (rnd - 0.5)))
    c = mix(c, lin(TAN), step(0.1, 0.9, N[:, 1] + 0.6 * (fbm(P, 25, 2, 6) - 0.5)) * 0.50)
    c = mix(c, lin("#a07a5f"), step(0.75, 1.0, t) * 0.6)
    c = mix(c, lin(UMBER), step(0.0, -0.8, N[:, 1]) * 0.55 + step(0.16, 0.02, t) * 0.4)
    c = mix(c, lin(UMBER), step(0.60, 0.72, fbm(P, 30, 2, 9)) * 0.5)
    p.rgb = np.clip(c * (1 + 0.6 * np.clip(k, -1, 1))[:, None], 0, 1)
    return p


# ---- paint ----
def paint_shell(p):
    P = p.P.copy()
    d, a, u, v = spiral(P)
    av = np.abs(v)
    wob = 1.4 * (fbm(P, 4.5, 3, 3) - 0.5)
    inside = p.mat(WET)
    # fine growth lines: steps of the old lips, like roof tiles
    big = step(5.0, 9.0, a)
    ph = (a * 23 + 0.55 * 23 / RIBS * v * v + wob * 1.2) % 1.0
    p.relief(lambda _, N: (1 - inside) * big * (0.0075 * (ph - 0.5) + 0.010 * (fbm(P, 9, 3, 8) - 0.5)))
    N, k = p.N, p.curvature()
    out = u + 0.22 * wob
    cream = mix(lin(CREAM), lin("#8c8a86"), step(0.40, 0.70, fbm(P, 7, 3, 14)) * 0.55)
    cream = mix(cream, lin("#7c6438"), step(0.5, 0.75, fbm(P, 11, 3, 15)) * 0.45)
    plum = mix(lin(PLUM), lin("#2c141f"), step(0.35, 0.7, fbm(P, 4, 4, 16)))
    plum = mix(plum, lin("#7c4a58"), step(0.5, 0.75, fbm(P, 9, 3, 17)) * 0.45)
    # flames: wide over the back, thin tongues towards the navel, some forked
    w = np.sin(a * RIBS + 0.55 * v * v + 2.2 * wob + 0.9 * np.sin(out * 4 + a) + math.pi * 0.9)
    w2 = np.sin(a * RIBS * 2 + 3 * wob + 1.0)
    need = np.interp(out, [-0.9, -0.3, 0.15, 0.55, 0.85], [0.62, 0.25, -0.15, -0.75, -1.3])
    flame = step(need - 0.16, need + 0.20, w + 0.30 * w2 + 0.7 * (fbm(P, 15, 3, 18) - 0.5) + 1.5 * (fbm(P, 4.5, 2, 28) - 0.5))
    c = mix(cream, plum, flame)
    c = mix(c, lin("#31552f"), step(0.60, 0.75, fbm(P, 3.5, 4, 25)) * step(0.0, 0.7, N[:, 1]) * 0.35)   # a breath of weed
    c = mix(c, c * 0.45, big * step(0.14, 0.02, ph) * 0.8)                     # edge of each step
    c = mix(c, c * 0.62, step(0.3, -0.8, np.cos(a * RIBS + 0.55 * v * v)) * 0.65)
    c = mix(c, lin(NIGHT), step(END - 0.16, END - 0.03, a + 0.1 * wob) * 0.85)  # black lip
    c = mix(c, lin(NIGHT), step(6.5, 3.5, a) * 0.55)
    c = c * (1 + 0.75 * np.clip(k, 0, 1))[:, None] * (1 + 0.7 * np.clip(k, -1, 0))[:, None]
    chips = step(0.35, 0.6, k) * step(0.55, 0.68, fbm(P, 24, 3, 19))
    c = mix(c, lin("#c9bd9c"), chips * 0.7)
    p.rgb = np.clip(mix(c, p.rgb, inside), 0, 1)


def paint_front(p):
    P = p.P.copy()
    x, y, z = np.abs(P[:, 0]), P[:, 1], P[:, 2]
    hood, flesh, rim, lid, eye = (p.tag(t) for t in ("hood", "flesh", "rim", "lid", "eye"))
    h = hood_y(P[:, 0], z)
    u = x / np.maximum(hood_w(z), 0.03)
    warp = P + 0.03 * np.stack([fbm(P, 7, 2, 60 + j) - 0.5 for j in range(3)], 1)
    top = hood * step(-0.02, 0.01, y - h)
    d, edge, rid = cells(warp, 15, 5)
    folds = step(0.28, 0.03, edge)
    f1 = fbm(warp * (1, 1.6, 0.6), 16, 3, 7)
    grow = np.sin((z * 1.0 + 0.30 * u * u) * 46 + 5 * (fbm(P, 5, 2, 9) - 0.5))         # growth folds across the hood
    p.relief(lambda _, N: top * (0.0045 * grow * step(0.2, 0.6, u) - 0.0035 * folds + 0.008 * (fbm(P, 12, 3, 2) - 0.5))
             + (flesh + lid * 0.6) * (0.014 * (f1 - 0.5) - 0.005 * folds) + rim * 0.012 * (fbm(P, 20, 2, 4) - 0.5))
    # folds of the mantle, parallel to the lip of the shell
    a = np.arctan2(-(y - C[1]), z - C[2])
    ph = np.sin(a * 46 + 7 * (fbm(P, 3.5, 3, 71) - 0.5) + 2.5 * x)
    mantle = flesh * step(0.60, 0.35, z + 0.4 * (1.2 - y)) * (1 - step(0.34, 0.24, np.linalg.norm(np.abs(P) - EYE, axis=1)))
    p.relief(lambda _, N: mantle * 0.010 * ph)
    N, k = p.N, p.curvature()
    c = p.rgb.copy()
    # hood: deep green in the middle of each half, yellow-green at keel, edge and nose
    tone = fbm(P, 4, 4, 12)
    g = mix(lin(MOSS), lin(GREEN), step(0.30, 0.62, tone + 0.15 * step(0.4, 1.0, z)))
    g = mix(g, lin(LIME), np.clip(step(0.85, 1.40, z) * 0.85 + step(0.60, 1.0, u) * 0.40 + step(0.08, 0.0, x) * 0.45, 0, 0.9) * (0.6 + 0.8 * (fbm(P, 9, 3, 13) - 0.2)))
    fan = np.abs(np.sin(u * 13 + 2.0 * (fbm(P, 6, 3, 21) - 0.5)))
    g = mix(g, g * 0.5, step(0.18, 0.0, fan) * 0.55 * step(0.05, 0.12, u))              # veins fanning out from the crest
    g = mix(g, lin("#04140e"), step(0.030, 0.050, x) * step(0.085, 0.060, x) * 0.6)    # the groove beside the keel
    for f, lo, size, seed in ((7.5, 0.45, 0.30, 31), (16, 0.60, 0.32, 32)):
        d2, e2, r2 = cells(P * (1, 0.75, 1), f, seed, 0.9)
        rad = size * step(lo, 1.0, r2 + 0.15 * step(0.6, 1.3, z)) * (r2 > lo)
        halo = step(rad * 1.7, rad * 0.7, d2) * (rad > 0.05)
        g = mix(g, lin("#4f9a3c"), halo * 0.55)
        g = mix(g, mix(lin("#c9c47a"), lin("#f0ebb0"), r2), step(rad * 1.05, rad * 0.75, d2) * (rad > 0.05))
    g = mix(g, g * 0.5, folds * 0.35)
    under = mix(lin("#2a2a1c"), lin("#4c4730"), step(0.3, 0.7, f1))
    c = mix(c, mix(under, g, step(0.2, 0.6, top / np.maximum(hood, 1e-3))), step(0.2, 0.6, hood))
    # flesh: dark brown, violet about the eyes, pale ridges
    fc = mix(lin(UMBER), lin(FLESH), step(0.0, 0.85, f1 + 0.1 * N[:, 1]))
    fc = mix(fc, lin(TAN), step(0.62, 0.90, f1) * 0.25 * (1 - mantle))
    e = np.linalg.norm((np.abs(P) * (1, 1, 1) - EYE), axis=1)
    fc = mix(fc, lin("#5c3846"), step(0.30, 0.18, e) * 0.6)
    fc = mix(fc, lin(UMBER), folds * 0.4)
    fc = mix(fc, lin(UMBER), mantle * step(0.1, -0.8, ph) * 0.7)
    fc = mix(fc, lin("#6b4a44"), mantle * step(0.4, 1.0, ph) * 0.5)
    c = mix(c, fc, np.clip(flesh + lid * 0.65, 0, 1))
    c = mix(c, lin("#6e6438"), rim * step(0.45, 0.7, fbm(P, 14, 3, 22)) * 0.6)
    c = mix(c, lin("#2c3a1c"), rim * step(0.62, 0.75, fbm(P, 22, 3, 23)) * 0.6)
    c = c * (1 + 0.7 * np.clip(k, 0, 1))[:, None] * (1 + 0.7 * np.clip(k, -1, 0))[:, None]
    p.rgb = np.clip(c, 0, 1)


def eyeball(slot, s, far):
    """A finely divided ball: fire round a tall black pupil, threads of darker red."""
    n, m = (16, 24) if far else (44, 72)
    up = V3(0, 1, 0) - LOOK * LOOK[1]
    up /= np.linalg.norm(up)
    fw = np.cross(LOOK, up)
    a, b = np.meshgrid(np.linspace(0.012, 1.75, n), np.arange(m) / m * math.tau, indexing='ij')
    q = (np.cos(a)[..., None] * LOOK + np.sin(a)[..., None] * (np.cos(b)[..., None] * fw + np.sin(b)[..., None] * up)).reshape(-1, 3) * EYE_R
    i, j = np.meshgrid(np.arange(n - 1), np.arange(m), indexing='ij')
    v00, v01 = (i * m + j).ravel(), (i * m + (j + 1) % m).ravel()
    T = np.vstack([np.stack([v00, v00 + m, v01 + m], 1), np.stack([v00, v01 + m, v01], 1), np.stack([np.zeros(m - 2, int), np.arange(1, m - 1), np.arange(2, m)], 1)])
    f = np.cross(q[T[:, 1]] - q[T[:, 0]], q[T[:, 2]] - q[T[:, 0]])
    T = np.where(((f * q[T].mean(1)).sum(1) > 0)[:, None], T, T[:, ::-1])
    p = Piece(slot, (EYE + q) * (s, 1, 1), T if s > 0 else T[:, ::-1], EYE_R / n)
    ex, ey = q @ fw + 0.18 * (q @ up), q @ up
    r, an = np.hypot(ex, ey), np.arctan2(ey, ex)
    c = mix(mix(lin("#ff7a2a"), lin("#c41208"), step(0.030, 0.072, r)), lin("#300303"), step(0.080, 0.125, r))
    thread = noise(np.stack([an * 9, r * 14, r * 0 + s], 1), 1.0, 3)
    c = mix(c, lin("#5a0604"), step(0.52, 0.8, thread) * step(0.03, 0.06, r) * 0.65)
    pupil = step(1.18, 0.85, np.hypot(ex / 0.021, ey / 0.068))
    p.rgb = mix(c, lin("#040102"), pupil)
    glow = 0.30 * (1 - pupil) * step(0.12, 0.07, r)
    p.mats[:, GLASS], p.mats[:, LAMP] = 1 - glow, glow
    p.W[:, TORSO] = 1
    return p


def thin(p, share):
    """Fewer triangles where the surface is calm; the paint is taken over from the nearest old point."""
    me = bpy.data.meshes.new("thin")
    me.from_pydata(p.P.tolist(), [], p.T.tolist())
    ob = bpy.data.objects.new("thin", me)
    bpy.context.scene.collection.objects.link(ob)
    mod = ob.modifiers.new("d", "DECIMATE")
    mod.ratio = share
    got = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
    got.calc_loop_triangles()
    q = Piece(p.slot, np.array([tuple(v.co) for v in got.vertices]), np.array([tuple(t.vertices) for t in got.loop_triangles]), p.h)
    bpy.data.objects.remove(ob)
    tree = KDTree(len(p.P))
    for i, v in enumerate(p.P):
        tree.insert(v, i)
    tree.balance()
    near = np.array([tree.find(v)[1] for v in q.P])
    for a in ("rgb", "mats", "W", "ao", "N"):
        setattr(q, a, getattr(p, a)[near])
    return q


def join(*ps):
    """Several meshes as one piece."""
    q = ps[0]
    n = np.cumsum([0] + [len(p.P) for p in ps])
    q.T = np.vstack([p.T + o for p, o in zip(ps, n)])
    for a in ("P", "N", "rgb", "mats", "W", "ao"):
        setattr(q, a, np.concatenate([getattr(p, a) for p in ps]))
    return q


def build(cell):
    far = cell > CELL * 1.7
    s, f = coil(cell), front(cell * 0.60)
    l, r = tentacles("left_leg", 21, far), tentacles("right_leg", 12, far)
    paint_shell(s)
    paint_front(f)
    e1, e2 = eyeball("torso", 1, far), eyeball("torso", -1, far)
    for p, others in ((s, (f,)), (f, (s, l, r)), (l, (f, r)), (r, (f, l)), (e1, (f,)), (e2, (f,))):
        p.shade(others, reach=0.5)
    torso = join(s, f)
    budget = (FAR_TRIS if far else NEAR_TRIS) - sum(len(q.T) for q in (l, r, e1, e2))
    print("BITS", len(s.T), len(f.T), len(l.T), len(r.T))
    if budget < len(torso.T):
        torso = thin(torso, budget / len(torso.T))
    torso = join(torso, e1, e2)
    for p in (torso, l, r):  # the hollows are dark and brownish
        p.rgb = mix(p.rgb, p.rgb * (0.40, 0.34, 0.36), step(0.70, 0.25, p.ao) * (1 - p.mat(LAMP)) * 0.85)
    return [torso, l, r], {
        "height": 2.60, "shoulder": [0, 1.0, 0], "elbow": [0, 1.0, 0], "palm": [0, 1.0, 0], "hip": [0.15, 1.15, 0.70], "hold": [0, 1.30, 1.20],
        "has_neck": False,
        "uniforms": {"gloss": 0.42, "scale_size": 0.020, "scale_depth": 0.30, "pore_size": 0.008, "lamp_color": [1.0, 0.10, 0.03], "lamp_power": 0.5,
                     "shell_gloss": 0.50, "shell_bumps": 0.6, "rim_strength": 0.07}}
