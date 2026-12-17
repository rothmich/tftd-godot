# The Bio-Drone: a living brain, wired up, under a clear dome on a round, worn hull of steel and blue paint. It hovers on
# four glowing jets; below the bow hangs a sonic gun, and at the sides two thin grabs that swing a little (the rig's legs).
from creature_lib import *

CELL = 0.0090
FAR = 3.0
STEEL, PALE, PAINT, DARK, COPPER = "#82929b", "#a9b5b8", "#34596d", "#22282c", "#a8672c"
AMBER, BLACK, HOSE, FLESH = "#ffac2a", "#07090a", "#17191b", "#39573a"
BRAIN = V3(0, 1.455, -0.005)


def out(a, r, y):
    """A point at angle a (degrees, 0 = bow, 90 = starboard), radius r and height y."""
    a = math.radians(a)
    return V3(r * math.sin(a), y, r * math.cos(a))


def lathe(profile, bevel=0.004):
    """A turned part: the outline (radius, height) swept about the middle axis."""
    q = np.asarray(profile, float)

    def f(P):
        x, y = np.hypot(P[:, 0], P[:, 2]), P[:, 1]
        d, inside = np.full(len(P), 1e9), np.zeros(len(P), bool)
        for a, b in zip(q, np.roll(q, -1, 0)):
            e = b - a
            t = np.clip(((x - a[0]) * e[0] + (y - a[1]) * e[1]) / max(e @ e, 1e-12), 0, 1)
            axis = a[0] < 1e-6 and b[0] < 1e-6
            if not axis:
                d = np.minimum(d, np.hypot(x - a[0] - t * e[0], y - a[1] - t * e[1]))
            if a[1] != b[1]:
                inside ^= ((a[1] > y) != (b[1] > y)) & (x < (b[0] - a[0]) * (y - a[1]) / (b[1] - a[1]) + a[0])
        s = np.where(inside, -d, d) + bevel
        return np.where(s > 0, s, s) - bevel
    R = q[:, 0].max()
    return custom(f, (-R, q[:, 1].min(), -R), (R, q[:, 1].max(), R))


def sectors(prim, n, first, gap):
    """Splits a turned part by n radial gaps, `gap` metres wide."""
    def f(P):
        a = np.arctan2(P[:, 0], P[:, 2])
        r = np.hypot(P[:, 0], P[:, 2])
        w = math.tau / n
        off = (a - math.radians(first) + w / 2) % w - w / 2
        return smax(prim(P), gap / 2 - np.abs(off) * r, 0.004)
    return Prim(f, prim.lo, prim.hi)


class Fine(Field):
    """A field that remembers its shapes and lays the finished mesh exactly onto them: clean edges, no steps on slopes."""
    def __init__(self, *a):
        super().__init__(*a)
        self.log = []

    def add(self, prim, k=0.02, *a, **kw):
        self.log.append((prim, k, False))
        return super().add(prim, k, *a, **kw)

    def cut(self, prim, k=0.0, *a, **kw):
        self.log.append((prim, k, True))
        return super().cut(prim, k, *a, **kw)

    def exact(self, P):
        d = np.full(len(P), 0.1)
        for prim, k, is_cut in self.log:
            m = k + 0.03
            i = np.flatnonzero(((P > prim.lo - m) & (P < prim.hi + m)).all(1))
            if len(i):
                d[i] = smax(d[i], -prim(P[i]), k) if is_cut else smin(d[i], prim(P[i]), k)
        return d

    def mesh(self, slot, **kw):
        p = super().mesh(slot, **kw)
        e = 0.15 * self.h

        def onto(P):
            d = self.exact(P)
            g = np.stack([self.exact(P + e * np.eye(3)[j]) - self.exact(P - e * np.eye(3)[j]) for j in range(3)], 1) / (2 * e)
            l2 = np.maximum((g * g).sum(1), 0.2)
            return P - g * np.clip(d / l2, -0.35 * self.h, 0.35 * self.h)[:, None]
        soft = np.clip(p.mats[:, SKIN] + p.mats[:, WET], 0, 1)[:, None]  # folds and furrows: even out along the surface first
        for _ in range(4):
            p.renormal()
            t = p.smooth_values(p.P) - p.P
            p.P = onto(p.P + 0.6 * soft * (t - (t * p.N).sum(1)[:, None] * p.N * 0.7))
        p.renormal()
        P0 = p.P.copy()
        p.P = onto(onto(p.P))
        return unfold(p, P0)


def folded(p):
    a, b, c = (p.P[p.T[:, j]] for j in range(3))
    f = np.cross(b - a, c - a)
    l = np.linalg.norm(f, axis=1)
    return ((f[:, None] * p.N[p.T]).sum(2).min(1) < 0.15 * l) | (l < 0.03 * p.h ** 2)


def unfold(p, P0):
    """Takes points back to P0 where the move folded triangles over: the shader draws sparks where normals cancel out."""
    P1, w = p.P, np.ones(len(P0))
    for _ in range(8):
        p.P = P0 + (P1 - P0) * w[:, None]
        p.renormal()
        bad = np.unique(p.T[folded(p)])
        if not w[bad].any():
            break
        w[bad] = 0
    living = p.mats[:, SKIN] + p.mats[:, WET]
    for _ in range(20):  # sharp slits in the flesh, where the normals of the two walls cancel out: filled a little
        n = [p.N[p.T[:, j]] for j in range(3)]
        bad = folded(p) | (np.minimum((n[0] * n[1]).sum(1), np.minimum((n[1] * n[2]).sum(1), (n[2] * n[0]).sum(1))) < 0.0)
        bad &= living[p.T].min(1) > 0.5
        if not bad.any():
            break
        m = np.zeros(len(P0))
        m[p.T[bad]] = 1
        m = np.clip(p.smooth_values(m, 2) * 3, 0, 1)
        p.P = p.P + (p.smooth_values(p.P) - p.P) * m[:, None] * 0.7
        p.renormal()
    return p


# ---- the brain ----
_rng = np.random.RandomState(5)
_k = _rng.normal(size=(40, 3))
_k /= np.linalg.norm(_k, axis=1)[:, None]
_ph = _rng.uniform(0, math.tau, 40)


def winding(P, wave):
    """Random waves of one length: their zero lines wind about each other like the furrows of a brain. Scale about 1."""
    r = 0
    for i in range(40):
        r = r + np.cos(P @ _k[i] * (math.tau / wave) + _ph[i])
    return r / math.sqrt(20)


def furrow(P):
    """0 on top of a fold .. 1 at the bottom of a furrow."""
    q = P + 0.018 * np.stack([noise(P, 9, 3), noise(P, 9, 4), noise(P, 9, 5)], 1) + np.where(P[:, :1] < 0, 0.83, 0)
    w = winding(q * (1, 0.92, 0.88), 0.104)
    small = np.exp(-(np.abs(winding(q[:, [2, 0, 1]] + 1.7, 0.074)) / 0.45) ** 2) * step(0.45, 0.62, noise(P, 12, 8))
    return np.maximum(np.exp(-(np.abs(w) / 0.50) ** 1.5), 0.40 * small)


def brain():
    halves = []
    for s in (-1, 1):
        a = ellipsoid(BRAIN + (s * 0.135, 0.015, 0.0), (0.192, 0.245, 0.325))
        b = ellipsoid(BRAIN + (s * 0.175, -0.105, 0.06), (0.155, 0.130, 0.205))  # the temple
        halves.append(a.plus(b, 0.05))

    def f(P):
        l, r = halves[0](P), halves[1](P)
        d = smin(l + step(-0.006, 0.03, P[:, 0]) * 0.05, r + step(0.006, -0.03, P[:, 0]) * 0.05, 0.004)
        near = np.abs(d) < 0.06
        d[near] += 0.027 * furrow(P[near]) - 0.009
        # a side furrow above the temple
        side = P[:, 1] - (BRAIN[1] - 0.055 - 0.25 * (P[:, 2] - 0.05))
        d += 0.022 * np.exp(-(side / 0.016) ** 2) * step(0.17, 0.26, np.abs(P[:, 0])) * step(0.24, 0.14, np.abs(P[:, 2] - 0.02))
        return d * 0.85
    return custom(f, BRAIN - (0.36, 0.26, 0.345), BRAIN + (0.36, 0.28, 0.345))


def cerebellum():
    e = [ellipsoid(BRAIN + (s * 0.085, -0.175, -0.225), (0.125, 0.085, 0.110)) for s in (-1, 1)]
    e = e[0].plus(e[1], 0.015)

    def f(P):
        return e(P) + 0.006 * np.cos((P[:, 1] + 0.10 * P[:, 2] + 0.15 * np.abs(P[:, 0])) * math.tau / 0.032)
    return Prim(f, e.lo - 0.01, e.hi + 0.01)


# plugs in the brain: position, direction outward, angle on the ring where the cable ends
PLUGS = [((0.135, 1.655, 0.165), (0.45, 0.80, 0.55), 38), ((-0.150, 1.640, 0.170), (-0.5, 0.75, 0.6), -42),
         ((0.300, 1.470, 0.050), (1, 0.25, 0.15), 78), ((-0.305, 1.480, 0.020), (-1, 0.3, 0.0), -84),
         ((0.180, 1.640, -0.160), (0.6, 0.75, -0.5), 128), ((-0.160, 1.650, -0.170), (-0.5, 0.8, -0.55), -135),
         ((0.060, 1.420, 0.315), (0.15, 0.1, 1), 14), ((-0.065, 1.400, 0.315), (-0.15, 0.05, 1), -14)]


def hull(cell):
    F = Fine((-0.83, 0.50, -0.83), (0.83, 1.80, 0.98), cell)
    metal, hard = dict(mat=METAL), dict(mat=HARD)
    # body, painted panels on its slope, bumper ring
    F.add(lathe([(0, 0.895), (0.40, 0.895), (0.67, 0.985), (0.67, 1.060), (0.545, 1.135), (0.545, 1.165), (0, 1.165)]), 0.0, "#4a555b", **metal)
    F.add(sectors(lathe([(0.535, 1.10), (0.665, 1.030), (0.680, 1.066), (0.550, 1.152)]), 8, 22.5, 0.016), 0.003, PAINT, **hard)
    F.add(sectors(lathe([(0.655, 0.972), (0.725, 0.972), (0.757, 0.995), (0.757, 1.048), (0.728, 1.074), (0.655, 1.080)]), 16, 11.25, 0.011), 0.0, STEEL, **metal)
    F.add(sectors(lathe([(0.42, 0.890), (0.650, 0.962), (0.645, 0.985), (0.42, 0.915)]), 8, 22.5, 0.014), 0.0, PAINT, **hard)
    F.cut(lathe([(0.742, 1.008), (0.80, 1.005), (0.80, 1.038), (0.742, 1.035)], 0.0), 0.004, "#1a1f22", METAL)
    for i in range(16):
        for b in (4.0, -4.0):
            F.add(sphere(out(i * 22.5 + b, 0.735, 1.068), 0.0105), 0.002, PALE, **metal)
    # the collar that holds the glass, with its clamps
    F.add(lathe([(0.44, 1.14), (0.553, 1.14), (0.553, 1.172), (0.535, 1.190), (0.535, 1.212), (0.512, 1.236), (0.478, 1.240), (0.474, 1.20), (0.44, 1.19)]), 0.0, STEEL, **metal)
    F.add(torus((0, 1.178, 0), (0, 1, 0), 0.545, 0.011), 0.003, COPPER, **metal)
    for i in range(12):
        a = i * 30 + 15
        c = out(a, 0.522, 1.205)
        F.add(box(c, (0.026, 0.034, 0.030), 0.007).turned((0, 1, 0), a, c), 0.003, "#59666d", **metal)
        F.add(cylinder(out(a, 0.540, 1.212), out(a, 0.562, 1.212), 0.012, 0.003), 0.002, PALE, **metal)
    # the floor under the brain: dark, with spokes, and the ring of living tissue
    for i in range(24):
        F.add(cone(out(i * 15, 0.36, 1.170), out(i * 15, 0.455, 1.175), 0.010, 0.010), 0.003, "#39434a", **metal)

    def collar(P):
        a = np.arctan2(P[:, 0], P[:, 2])
        r = 0.300 + 0.012 * np.sin(a * 3 + 1) + 0.010 * np.sin(a * 7)
        d = np.hypot(np.hypot(P[:, 0], P[:, 2]) - r, (P[:, 1] - 1.205) * 0.85) - 0.062
        return (d - 0.010 * np.abs(np.sin(a * 17 + 2 * np.sin(a * 5))) ** 0.7 - 0.008 * (fbm(P, 16, 3, 5) - 0.5)) * 0.9
    F.add(custom(collar, (-0.40, 1.12, -0.40), (0.40, 1.29, 0.40)), 0.006, FLESH, WET, tag="flesh")
    for i in range(9):  # its roots creep over the floor
        a = i * 40 + 13
        F.add(tube([out(a, 0.33, 1.205), out(a + 5, 0.385, 1.186), out(a - 3, 0.425, 1.182), out(a + 3, 0.452, 1.180)], [0.026, 0.017, 0.012, 0.006]), 0.016, FLESH, WET, tag="flesh")
    F.add(cone((0, 1.18, -0.06), (0, 1.34, -0.04), 0.13, 0.11), 0.02, "#8d4f48", WET)
    F.add(brain(), 0.010, "#a8655c", SKIN, tag="brain")
    F.add(cerebellum(), 0.004, "#8f4a45", SKIN, tag="cere")
    # plugs and cables
    for (p, n, a) in PLUGS:
        p, n = V3(p), V3(n) / np.linalg.norm(n)
        F.add(cylinder(p - n * 0.04, p + n * 0.012, 0.034, 0.006), 0.004, STEEL, **metal)
        F.add(cylinder(p - n * 0.02, p + n * 0.034, 0.021, 0.005), 0.002, COPPER, **metal)
        end = out(a, 0.428, 1.175)
        mid = (p + n * 0.07) * 0.5 + (end + (0, 0.12, 0)) * 0.5
        w = np.hypot(mid[0], mid[2])
        mid = mid * (max(0.405, w) / w, 1, max(0.405, w) / w)
        F.add(tube([p + n * 0.02, p + n * 0.075, mid, end + (0, 0.07, 0), end], [0.0125] * 5), 0.0, HOSE, RUBBER)
        F.add(cylinder(end - (0, 0.02, 0), end + (0, 0.040, 0), 0.024, 0.005), 0.003, STEEL, **metal)
    # contact block before the brain
    F.add(box((0, 1.205, 0.385), (0.105, 0.040, 0.045), 0.008), 0.0, STEEL, **metal)
    F.add(box((0, 1.250, 0.375), (0.070, 0.022, 0.032), 0.006), 0.003, "#59666d", **metal)
    for x in (-0.066, -0.022, 0.022, 0.066):
        F.add(sphere((x, 1.212, 0.430), 0.0150), 0.0, AMBER, LAMP, soft=0.0015)

    # the eye at the bow
    n = V3(0, 0.30, 1) / math.hypot(0.30, 1)
    e = V3(0, 1.070, 0.640)
    F.add(cylinder(e - n * 0.14, e + n * 0.075, 0.105, 0.012), 0.004, STEEL, **metal)
    F.add(torus(e + n * 0.075, n, 0.084, 0.018), 0.004, PALE, **metal)
    F.cut(cylinder(e + n * 0.055, e + n * 0.15, 0.071), 0.003, BLACK, METAL)
    F.add(torus(e + n * 0.062, n, 0.062, 0.008), 0.0, COPPER, **metal)
    F.add(ellipsoid(e + n * 0.045, (0.056, 0.056, 0.040)), 0.0, "#1c0503", GLASS, soft=0.0015)
    for i in range(8):
        u = out(i * 45 + 22, 1, 0)
        F.add(sphere(e + n * 0.066 + V3(u[0], u[2] * n[2], -u[2] * n[1]) * 0.101, 0.0085), 0.002, PALE, **metal)
    # lamps between the panels, louvres and hatches on them
    for i in range(8):
        a = i * 45 + 22.5
        c, u = out(a, 0.617, 1.100), V3(math.sin(math.radians(a)) * 0.5, 0.86, math.cos(math.radians(a)) * 0.5)
        F.add(cylinder(c - u * 0.03, c + u * 0.016, 0.038, 0.006), 0.003, STEEL, **metal)
        F.add(ellipsoid(c + u * 0.014, (0.024, 0.020, 0.024)), 0.0, AMBER, LAMP, soft=0.0015)
    for a in (45, 90, -45, -90):
        for k in (-2, -1, 0, 1, 2):
            c = out(a + k * 2.9, 0.612, 1.112)
            F.cut(box(c, (0.0075, 0.030, 0.040), 0.004).turned((1, 0, 0), 31, c).turned((0, 1, 0), a + k * 2.9, c), 0.002, BLACK, METAL)
    for a in (135, -135):
        c = out(a, 0.610, 1.105)
        F.add(box(c, (0.066, 0.014, 0.036), 0.006).turned((1, 0, 0), 31, c).turned((0, 1, 0), a, c), 0.002, "#59666d", **metal)
    # power pack at the stern with two hoses into the collar
    F.add(box((0, 1.085, -0.655), (0.125, 0.060, 0.075), 0.018), 0.004, PAINT, **hard)
    F.add(box((0, 1.085, -0.735), (0.095, 0.040, 0.014), 0.006), 0.0, STEEL, **metal)
    for k in range(-3, 4):
        F.cut(box((k * 0.023, 1.085, -0.75), (0.0065, 0.030, 0.02), 0.003), 0.002, BLACK, METAL)
    for s in (-1, 1):
        F.add(cylinder((s * 0.075, 1.12, -0.64), (s * 0.075, 1.160, -0.64), 0.028, 0.005), 0.003, STEEL, **metal)
        F.add(tube([(s * 0.075, 1.15, -0.64), (s * 0.085, 1.205, -0.635), (s * 0.140, 1.222, -0.590), (s * 0.170, 1.190, -0.520)], [0.017] * 4), 0.0, "#8a4a35", RUBBER)
        F.add(tube([out(s * 100, 0.555, 1.155), out(s * 112, 0.585, 1.172), out(s * 122, 0.590, 1.166), out(s * 130, 0.612, 1.125)], [0.0135] * 4), 0.0, "#8a4a35", RUBBER)
    # below: a dark skirt with fins, the coil, four jets
    F.add(lathe([(0, 0.800), (0.345, 0.800), (0.405, 0.840), (0.405, 0.905), (0, 0.905)]), 0.0, DARK, **metal)
    for i in range(36):
        c = out(i * 10, 0.408, 0.868)
        F.add(box(c, (0.008, 0.026, 0.014), 0.003).turned((0, 1, 0), i * 10, c), 0.0, "#59666d", **metal)
    F.add(torus((0, 0.800, 0), (0, 1, 0), 0.330, 0.026).rough(lambda P: 0.005 * np.cos(np.arctan2(P[:, 0], P[:, 2]) * 60), 0.006), 0.003, COPPER, **metal)
    for a in (48, 132, -48, -132):
        F.add(cylinder(out(a, 0.205, 0.82), out(a, 0.213, 0.745), 0.052, 0.008, 0.070), 0.006, STEEL, **metal)
        F.add(torus(out(a, 0.213, 0.747), (0, 1, 0), 0.066, 0.010), 0.002, "#6b5a4c", **metal)
        F.cut(cylinder(out(a, 0.213, 0.775), out(a, 0.213, 0.70), 0.052), 0.003, BLACK, METAL)
        F.add(ellipsoid(out(a, 0.211, 0.780), (0.045, 0.028, 0.045)), 0.0, "#ffc060", LAMP, soft=0.002)
    gun(F)
    return F.mesh("torso", drop=0.001)


GUN_Y, MUZZLE = 0.665, 0.80


def gun(F):
    """The sonic gun: a yoke, a blue body, three swelling resonators in copper rings and a flared mouth."""
    metal, hard = dict(mat=METAL), dict(mat=HARD)
    y = GUN_Y
    F.add(cylinder((0, 0.82, 0.13), (0, 0.745, 0.13), 0.090, 0.012, 0.070), 0.005, STEEL, **metal)
    F.add(box((0, 0.700, 0.13), (0.094, 0.062, 0.050), 0.014), 0.004, "#59666d", **metal)
    F.add(cylinder((-0.112, y, 0.13), (0.112, y, 0.13), 0.034, 0.006), 0.002, PALE, **metal)
    F.add(box((0, y, 0.115), (0.066, 0.060, 0.165), 0.020), 0.002, PAINT, **hard)
    F.add(box((0, y + 0.066, 0.23), (0.018, 0.016, 0.09), 0.006), 0.003, STEEL, **metal)
    F.add(cylinder((0, y, -0.02), (0, y, -0.085), 0.046, 0.010), 0.003, DARK, **metal)
    F.add(cylinder((0, y, 0.26), (0, y, 0.70), 0.030, 0.004), 0.0, DARK, **metal)
    for z, r in ((0.345, 0.068), (0.455, 0.060), (0.553, 0.052)):
        F.add(ellipsoid((0, y, z), (r, r, 0.046)), 0.006, "#1f6a86", **hard)
    for z, r in ((0.290, 0.058), (0.400, 0.052), (0.505, 0.047), (0.598, 0.044)):
        F.add(torus((0, y, z), (0, 0, 1), r - 0.008, 0.013), 0.002, COPPER, **metal)
    for s in (-1, 1):
        F.add(cone((s * 0.056, y - 0.052, 0.22), (s * 0.039, y - 0.040, 0.615), 0.0125, 0.0125), 0.004, PALE, **metal)
    F.add(cylinder((0, y, 0.61), (0, y, MUZZLE), 0.038, 0.008, 0.082), 0.003, STEEL, **metal)
    F.add(torus((0, y, MUZZLE - 0.006), (0, 0, 1), 0.076, 0.012), 0.003, PALE, **metal)
    F.cut(cylinder((0, y, 0.665), (0, y, MUZZLE + 0.05), 0.030, 0.0, 0.082), 0.002, BLACK, METAL)
    F.add(cone((0, y, 0.66), (0, y, 0.755), 0.020, 0.011), 0.0, COPPER, **metal)
    F.add(sphere((0, y, 0.765), 0.017), 0.0, AMBER, LAMP, soft=0.0015)
    F.add(tube([(0.05, 0.80, -0.02), (0.085, 0.735, -0.10), (0.055, 0.665, -0.125), (0.0, y, -0.075)], [0.015] * 4), 0.0, HOSE, RUBBER)


HIP = V3(0.315, 0.845, -0.03)


def grab(cell, side):
    """A thin folded arm with a three-fingered claw, and a slack hose behind it."""
    s = 1 if side == "right" else -1
    F = Fine((-0.62, 0.36, -0.46), (0.62, 0.92, 0.56), cell * 0.8)
    metal = dict(mat=METAL)
    S = lambda p: V3(p) * (s, 1, 1)
    sh, el, wr = S((0.330, 0.800, 0.00)), S((0.475, 0.630, -0.085)), S((0.400, 0.555, 0.215))
    F.add(cylinder(sh + (0, 0.09, 0), sh + (0, 0.01, 0), 0.046, 0.008), 0.0, STEEL, **metal)
    F.add(sphere(sh, 0.044), 0.004, "#59666d", **metal)
    off = S((0.020, 0.014, 0))
    for o in (off, -off):
        F.add(cone(sh + o, el + o, 0.013, 0.011), 0.003, STEEL, **metal)
    F.add(cone(sh + (0, -0.02, 0.028), el + (0, 0.01, 0.026), 0.0085, 0.0085), 0.0, COPPER, **metal)
    F.add(cylinder(el - S((0.044, 0, 0)), el + S((0.044, 0, 0)), 0.036, 0.007), 0.003, "#59666d", **metal)
    F.add(cylinder(el + S((0.04, 0, 0)), el + S((0.054, 0, 0)), 0.018, 0.004), 0.002, PALE, **metal)
    u = (wr - el) / np.linalg.norm(wr - el)
    F.add(cylinder(el + u * 0.02, el + u * 0.19, 0.025, 0.006), 0.003, PAINT, HARD)
    F.add(cylinder(el + u * 0.17, wr, 0.015, 0.003), 0.0, PALE, **metal)
    F.add(sphere(wr, 0.029), 0.003, "#59666d", **metal)
    F.add(cylinder(wr + u * 0.02, wr + u * 0.055, 0.032, 0.006), 0.002, STEEL, **metal)
    side1 = np.cross(u, (0, 1, 0)); side1 /= np.linalg.norm(side1)
    side2 = np.cross(side1, u)
    for k in range(3):
        a = k * math.tau / 3 + math.pi / 2
        r = side1 * math.cos(a) + side2 * math.sin(a)
        b = wr + u * 0.050
        F.add(tube([b + r * 0.022, b + u * 0.030 + r * 0.054, b + u * 0.085 + r * 0.052, b + u * 0.130 + r * 0.016], [0.013, 0.0145, 0.012, 0.0085]), 0.003, STEEL, **metal)
        F.add(sphere(b + u * 0.030 + r * 0.055, 0.0155), 0.002, COPPER, **metal)
    F.add(tube([sh + S((-0.04, 0.04, -0.06)), sh + S((0.02, -0.10, -0.15)), el + S((-0.02, -0.07, -0.10)), el + S((-0.015, -0.085, 0.04)), el + u * 0.15 + (0, -0.035, 0), el + u * 0.175],
               [0.013] * 6), 0.0, HOSE, RUBBER)
    F.add(cylinder(sh + S((-0.04, 0.08, -0.05)), sh + S((-0.04, 0.02, -0.065)), 0.024, 0.005), 0.0, STEEL, **metal)
    return F.mesh(side + "_leg", drop=0.0)


def dome(cell):
    F = Field((-0.50, 1.17, -0.50), (0.50, 1.90, 0.50), max(cell * 1.9, 0.017))
    F.add(ellipsoid((0, 1.36, 0), (0.470, 0.500, 0.470)), 0.0, "#b8dce8", GLASS)
    F.cut(box((0, 1.10, 0), (1, 0.10, 1)), 0.012)
    return F.mesh("shell")


def paint(p, others=()):
    p.shade(others, reach=0.45)
    P, N = p.P, p.N
    k = p.curvature(1)
    a, r = np.arctan2(P[:, 0], P[:, 2]), np.hypot(P[:, 0], P[:, 2])
    living = np.clip(p.mat(SKIN) + p.mat(WET), 0, 1)
    lit = np.clip(p.mat(LAMP) + p.mat(GLASS), 0, 1)
    ring = np.stack([np.sin(a) * 3, np.cos(a) * 3, r], 1)  # stretched outward: what water leaves on a round hull
    c0 = p.rgb
    c = c0 * (0.74 + 0.52 * fbm(P, 5, 4, 2))[:, None]
    c = c * (0.85 + 0.30 * fbm(ring, (14, 14, 3), 3, 6))[:, None]
    chips = np.clip(step(0.22, 0.50, k) * step(0.42, 0.60, fbm(P, 20, 3, 4)) + step(0.615, 0.64, fbm(P, 10, 5, 8)) * step(0.45, 0.6, fbm(P, 45, 2, 9)), 0, 1) * p.mat(HARD)
    c = mix(c, lin("#85898a"), chips * 0.85)
    p.mats[:, METAL] += p.mats[:, HARD] * chips * 0.8
    p.mats[:, HARD] *= 1 - chips * 0.8
    rust = step(0.56, 0.74, fbm(ring, (5, 5, 3), 5, 7)) * step(0.42, 0.66, fbm(P, 9, 4, 5))
    c = mix(c, lin("#4f2f1c"), rust * 0.55 * (p.mat(METAL) + p.mat(HARD)))
    grime = step(0.78, 0.35, p.ao) * 0.75 + step(0.45, 0.7, fbm(P, 8, 4, 11)) * 0.25
    c = mix(c, lin("#12130f"), np.clip(grime, 0, 0.85))
    if p.slot == "torso":  # soot about the jets
        for q in (48, 132, -48, -132):
            d = np.linalg.norm(P - out(q, 0.213, 0.76), axis=1)
            c = mix(c, lin("#141110"), step(0.16, 0.06, d) * 0.5)
    c = c * (1 + 0.45 * np.clip(k, 0, 1))[:, None]
    c = mix(c, c0, lit)
    # the brain: pale rose folds, dark furrows, veins
    if p.slot == "torso":
        b = p.tag("brain")
        f = furrow(P)
        tone = fbm(P, 9, 4, 21)
        bc = mix(lin("#8c4a44"), lin("#b98070"), step(0.25, 0.70, tone + 0.15 * N[:, 1]))
        bc = mix(bc, lin("#c49a80"), step(0.55, 0.75, fbm(P, 14, 3, 31)) * 0.5)
        bc = mix(bc, lin("#3a1013"), np.clip(step(0.30, 0.90, f), 0, 1) * 0.85)
        bc = mix(bc, lin("#8f7a80"), step(0.50, 0.72, fbm(P, 6, 3, 33)) * 0.55)
        v = np.abs(fbm(P, 11, 3, 41) - 0.5)
        vein = step(0.016, 0.005, v) * step(0.40, 0.60, fbm(P, 5, 2, 43))
        bc = mix(bc, lin("#5a1220"), vein * 0.75)
        v2 = np.abs(fbm(P + 3, 17, 3, 47) - 0.5)
        bc = mix(bc, lin("#3d2a4a"), step(0.014, 0.004, v2) * step(0.5, 0.65, fbm(P, 6, 2, 49)) * 0.6)
        cleft = step(0.035, 0.010, np.abs(P[:, 0])) * step(1.42, 1.5, P[:, 1])
        bc = mix(bc, lin("#2c0c10"), cleft * 0.6)
        c = mix(c, bc, b)
        ce = p.tag("cere")
        cc = mix(lin("#7a3a38"), lin("#a86a5a"), step(-0.3, 0.4, k))
        c = mix(c, cc, ce)
        fl = p.tag("flesh")
        fc = mix(lin("#182c1e"), lin("#4c6339"), step(0.3, 0.7, fbm(P, 15, 4, 51) + 0.2 * N[:, 1]))
        fc = mix(fc, lin("#7a3440"), step(0.02, 0.005, np.abs(fbm(P, 13, 3, 53) - 0.5)) * 0.6)
        c = mix(c, fc * (1 + 0.5 * np.clip(k, -1, 1))[:, None], fl)
        c = c * (1 - living * (1 - step(0.25, 0.75, p.ao)) * 0.45)[:, None]
    p.rgb = np.clip(c, 0, 1)
    return p


def build(cell):
    h, r, l, g = hull(cell), grab(cell, "right"), grab(cell, "left"), dome(cell)
    paint(h); paint(r, (h,)); paint(l, (h,))
    return [h, r, l, g], {
        "height": 2.0, "shoulder": [0, 1, 0], "elbow": [0, 1, 0], "palm": [0, 1, 0], "hip": [float(v) for v in HIP],
        "hold": [0, GUN_Y, MUZZLE], "has_neck": False, "back_depth": 0.70, "shell_tint": [0.45, 0.72, 0.85],
        "uniforms": {"gloss": 0.75, "pore_size": 0.010, "pore_depth": 0.25, "shell_gloss": 0.45, "shell_bumps": 0.2,
                     "lamp_color": [1.0, 0.55, 0.12], "lamp_power": 1.3, "skin_glow": 0.12, "rim_strength": 0.06}}
