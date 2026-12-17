# The Calcinite: something that lives inside an old diving suit. A round yellow helmet with grey ports and bolts and a slot
# of green glass, a bib collar, rust-brown canvas in heavy folds, golden gauntlets and boots, a belt with four grey
# pouches and lead shoes. The folds are laid one by one over the finished surface.
from creature_lib import *

CELL = 0.0086
CANVAS, GOLD, LEATHER, LEAD, STEEL = "#6e3a1a", "#b98212", "#9a6a14", "#6c7b81", "#8b989c"
HC, HR = V3(0, 2.425, 0.0), V3(0.335, 0.300, 0.315)   # the helmet
WAIST = 1.475


def octagon(a, b, c, z0):
    """Prism along z with the long eight-sided outline of the window, from z0 forward."""
    def f(P):
        x, y = np.abs(P[:, 0]), np.abs(P[:, 1] - HC[1])
        return np.maximum(np.maximum(np.maximum(x - a, y - b), (x + y - c) * 0.7071), z0 - P[:, 2])
    return custom(f, (-a, HC[1] - b, z0), (a, HC[1] + b, 0.5))


def globe(grow=0.0):
    """A sphere drawn out towards a box: the helmet's full cheeks."""
    r = HR + grow

    def f(P):
        q = np.abs(P - HC) / r
        k = (q ** 2.5).sum(1) ** (1 / 2.5)
        return (k - 1) * r.min()
    return custom(f, HC - r, HC + r)


def bolt(F, c, n, r, bone, color=STEEL):
    """A hexagonal bolt head on a washer."""
    c, n = V3(c), V3(n) / np.linalg.norm(n)
    u = np.cross(n, V3(0, 1, 0.01)); u /= np.linalg.norm(u)
    w = np.cross(n, u)
    F.add(cylinder(c - n * 0.02, c + n * 0.006, r * 1.38, 0.004), 0.003, "#4d4a3c", METAL, bone, soft=0.0015, tag="bolt")

    def f(P):
        q = P - c
        a, b, h = q @ u, q @ w, q @ n
        d = np.full(len(P), -9.0)
        for k in range(3):
            t = k * math.pi / 3
            d = np.maximum(d, np.abs(a * math.cos(t) + b * math.sin(t)))
        return smax(d - r, np.abs(h - r * 0.2) - r * 0.55, 0.008)
    F.add(custom(f, c - r * 1.3, c + r * 1.3), 0.0, color, METAL, bone, soft=0.0015, tag="bolt")
    F.add(sphere(c + n * r * 0.35, r * 0.62), 0.004, color, METAL, bone, soft=0.0015, tag="bolt")


def glass_paint(P, N):
    """Murky green water with something pale pressed against the pane; dark above."""
    x, y = P[:, 0], P[:, 1] - HC[1]
    n = fbm(P, 17, 4, 3)
    level = -0.004 + 0.022 * np.cos(x * 9) + 0.035 * (n - 0.5)
    deep = mix(lin("#020807"), lin("#0c2f28"), step(0.10, 0.02, y))
    life = mix(lin("#0e4a22"), lin("#4fae4a"), step(0.35, 0.68, n))
    life = mix(life, lin("#b5e08a"), step(0.030, 0.0, np.abs(y - 0.004 + 0.9 * x * x - 0.02 * n)) * step(0.16, 0.05, np.abs(x - 0.02)) * 0.6)
    d, e, r = cells(P, 26, 2)
    life = life * (0.72 + 0.35 * step(0.0, 0.22, e))[:, None]
    c = mix(deep, life, step(0.030, -0.015, y - level))
    return c * step(0.215, 0.15, np.abs(x) + 0.5 * np.abs(y))[:, None] + lin("#010403")


# ---- folds ----
class Folds:
    def __init__(self, F):
        self.F, self.all = F, []

    def hit(self, o, to):
        w = np.linspace(0, 1, 140)[:, None]
        q = V3(o) + (V3(to) - V3(o)) * w
        i = np.flatnonzero(self.F.sample(q) < 0)
        return q[i[0]] if len(i) else V3(to)

    def lay(self, pts, amp, width):
        """pts: points on the surface."""
        p, _ = resample(pts, [0.01] * len(pts), 5)
        self.all.append((p, amp, width))

    def face(self, xy, amp, width, front=True):
        z = 0.75 if front else -0.75
        self.lay([self.hit((x, y, z), (x, y, 0)) for x, y in xy], amp, width)

    def limb(self, a, b, s, ta, amp, width):
        """ta: (place along a-b, degrees round it: 0 front, 90 outside) ; s: side."""
        a, b, m = V3(a), V3(b), V3(s, 1, 1)
        u = (b - a) / np.linalg.norm(b - a)
        f = V3(0, 0, 1) - u * u[2]; f /= np.linalg.norm(f)
        o = V3(1, 0, 0) - u * u[0] - f * f[0]; o /= np.linalg.norm(o)
        pts = []
        for t, g in ta:
            c, g = a + (b - a) * t, math.radians(g)
            out = f * math.cos(g) + o * math.sin(g)
            pts.append(self.hit((c + out * 0.25) * m, c * m))
        self.lay(pts, amp, width)

    def height(self, P, N):
        """A round back with a hollow on each side; folds that meet take the higher one, so they cross like cloth."""
        up, down = np.zeros(len(P)), np.zeros(len(P))
        for p, amp, w in self.all:
            lo, hi = p.min(0) - 3 * w, p.max(0) + 3 * w
            idx = np.flatnonzero(((P > lo) & (P < hi)).all(1))
            if not len(idx):
                continue
            Q = P[idx]
            best, at = np.full(len(idx), 9.0), np.zeros(len(idx))
            n = len(p) - 1
            for i in range(n):
                ab = p[i + 1] - p[i]
                t = np.clip(((Q - p[i]) @ ab) / max(ab @ ab, 1e-12), 0, 1)
                d = np.linalg.norm(Q - p[i] - t[:, None] * ab, axis=1)
                g = d < best
                best[g], at[g] = d[g], (i + t[g]) / n
            end = np.sin(np.clip(at, 0.0, 1.0) * math.pi) ** 0.6
            r = best / (w * (0.55 + 0.45 * end))
            up[idx] = np.maximum(up[idx], amp * end * np.exp(-r ** 2 * 1.1))
            down[idx] = np.maximum(down[idx], amp * 0.62 * end * np.exp(-(r - 1.55) ** 2 * 2.2))
        return up - down * (1 - np.clip(up / 0.012, 0, 1))


def lay_folds(F, H):
    K = Folds(F)
    rng = np.random.default_rng(11)
    R = lambda a, b: rng.uniform(a, b)
    sh, el, wr, hip, knee = (H.J[k] for k in ("shoulder", "elbow", "wrist", "hip", "knee"))
    ankle = V3(H.ankle[0], 0.16, H.ankle[2])
    # the chest: long swags from the right shoulder across to the belt, shorter ones against them
    for i in range(7):
        x, y = 0.47 - 0.085 * i, 1.93 - 0.035 * i - 0.06 * (i == 0)
        dx, dy = -R(0.24, 0.34), -R(0.26, 0.36)
        K.face([(x, y), (x + dx * 0.42, y + dy * 0.55 - 0.03), (x + dx, max(y + dy, WAIST + 0.09))], R(0.017, 0.026), R(0.026, 0.036))
    for i in range(5):
        x, y = -0.48 + 0.07 * i, 1.90 - 0.05 * i
        K.face([(x, y), (x + 0.09, y - 0.14), (x + 0.20 + R(0, 0.08), y - 0.22 - R(0, 0.06))], R(0.013, 0.022), R(0.022, 0.032))
    # the back: hanging from both shoulders
    for s in (-1, 1):
        for i in range(6):
            x, y = s * (0.45 - 0.08 * i + R(-0.03, 0.03)), 1.95 - 0.03 * i - R(0, 0.10)
            K.face([(x, y), (x - s * R(0.03, 0.10), y - R(0.10, 0.17)), (x - s * R(0.12, 0.32), y - R(0.20, 0.36))], R(0.014, 0.024), R(0.024, 0.034), False)
    for s in (-1, 1):  # broad slack over shoulders, chest and thighs
        for t0, g0, t1, g1 in ((-0.10, -50, 0.38, 20), (-0.12, 40, 0.42, 95), (-0.05, 120, 0.40, 170), (0.30, -60, 0.62, 30)):
            K.limb(sh, el, s, [(t0, g0 + R(-9, 9)), ((t0 + t1) / 2, (g0 + g1) / 2 + R(-12, 12)), (t1, g1 + R(-9, 9))], R(0.016, 0.024), R(0.040, 0.052))
        for i in range(5):
            t, g = 0.15 + 0.13 * i, (-30, 95, 190, 20, 250)[i] + R(-20, 20)
            K.limb(hip, knee, s, [(t, g - 48), (t + 0.17, g), (t + R(-0.05, 0.12), g + 50)], R(0.018, 0.027), R(0.038, 0.050))
        top = lambda x, z: K.hit((s * x, 2.6, z), (s * x, 1.7, z))
        for x0, z0, x1, z1, x2, z2 in ((0.40, 0.11, 0.49, 0.06, 0.60, 0.09), (0.41, -0.02, 0.52, -0.05, 0.64, 0.0), (0.40, -0.13, 0.48, -0.11, 0.59, -0.12)):
            K.lay([top(x0, z0), top(x1, z1 + R(-0.02, 0.02)), top(x2, z2)], R(0.013, 0.019), R(0.024, 0.034))
        K.face([(s * 0.33, 2.02), (s * 0.31, 1.86), (s * 0.20, 1.72), (s * 0.02, 1.64)], 0.022, 0.044)
        K.face([(s * 0.36, 2.02), (s * 0.30, 1.85), (s * 0.16, 1.74), (s * -0.04, 1.69)], 0.024, 0.046, False)
    # pleats where the belt gathers the cloth
    for i in range(30):
        a = (i + R(-0.3, 0.3)) / 30 * math.tau
        b = a + R(-0.16, 0.16)
        o = lambda g, y: K.hit((0.8 * math.sin(g), y, 0.8 * math.cos(g)), (0, y, 0))
        K.lay([o(a, WAIST + 0.050), o((a + b) / 2, WAIST + 0.10), o(b, WAIST + R(0.13, 0.25))], R(0.010, 0.018), R(0.016, 0.024))
        a, b = a + 0.1, b + 0.1
        K.lay([o(a, WAIST - 0.055), o((a + b) / 2, WAIST - 0.10), o(b, WAIST - R(0.13, 0.24))], R(0.009, 0.017), R(0.016, 0.024))
    for s in (-1, 1):
        # from the crotch, spreading over the thighs
        for front in (True, False):
            for i in range(6):
                g = math.radians(-38 + 20 * i + R(-6, 6))
                L = R(0.20, 0.32)
                x0, y0 = s * 0.035, 1.175
                x1, y1 = x0 + s * math.cos(g) * L, y0 + math.sin(g) * L * 0.9
                K.face([(x0, y0), ((x0 + x1) / 2, (y0 + y1) / 2 - 0.018), (x1, y1)], R(0.013, 0.023), R(0.020, 0.030), front)
        # the thighs: sagging bows, then the cloth bunched over the top of the boot
        for i in range(7):
            t, g = 0.22 + 0.09 * i, R(-70, 250)
            K.limb(hip, knee, s, [(t, g - 62), (t + R(0.08, 0.16), g - 8), (t + R(-0.02, 0.10), g + 55)], R(0.014, 0.024), R(0.024, 0.034))
        for i in range(11):
            t, g = R(0.74, 0.96), i * 33 + R(-15, 15)
            K.limb(hip, knee, s, [(t, g - 44), (t + R(0.02, 0.05), g), (t + R(-0.04, 0.03), g + 44)], R(0.012, 0.020), R(0.017, 0.024))
        # sleeves: from the armpit up over the shoulder, bows round the arm, bunched over the gauntlet
        for i in range(5):
            g = (-35, 10, 60, 130, 200)[i] + R(-8, 8)
            K.limb(sh, el, s, [(0.02, g * 0.7), (0.22, g), (0.48 + R(0, 0.12), g + R(-20, 20))], R(0.012, 0.020), R(0.022, 0.030))
        for i in range(9):
            t, g = R(0.45, 0.84), i * 40 + R(-15, 15)
            K.limb(sh, el, s, [(t - 0.04, g - 52), (t + R(0.04, 0.09), g), (t + R(-0.08, 0.04), g + 52)], R(0.011, 0.018), R(0.018, 0.025))
        # gauntlets: long soft dents, small wrinkles in the bend and at the wrist
        for i in range(6):
            g = i * 60 + R(-15, 15)
            K.limb(el, wr, s, [(0.06, g), (0.36, g + R(20, 45)), (R(0.62, 0.82), g + R(60, 100))], R(0.008, 0.014), R(0.016, 0.022))
        for i in range(8):
            t, g = (R(-0.10, 0.10) if i % 2 else R(0.72, 0.92)), i * 45 + R(-15, 15)
            K.limb(el, wr, s, [(t, g - 50), (t + 0.04, g), (t, g + 50)], R(0.007, 0.011), R(0.013, 0.018))
        # boots: long slanting folds, slack at the ankle
        for i in range(9):
            g = i * 40 + R(-12, 12)
            t = R(0.08, 0.25)
            K.limb(knee, ankle, s, [(t, g), (t + 0.22, g + R(8, 30)), (t + R(0.40, 0.55), g + R(20, 60))], R(0.011, 0.019), R(0.019, 0.027))
        for i in range(9):
            t, g = R(0.62, 0.90), i * 40 + R(-15, 15)
            K.limb(knee, ankle, s, [(t, g - 50), (t + R(0.02, 0.07), g), (t, g + 50)], R(0.009, 0.016), R(0.015, 0.022))
    return K


def suit(F, H, cell):
    """The canvas over the body, the belt, gauntlets and boots."""
    sh, el, wr, hip, knee = (H.J[k] for k in ("shoulder", "elbow", "wrist", "hip", "knee"))
    ax, az = H.ankle[0], H.ankle[2]
    c = dict(color=CANVAS, mat=CLOTH)
    F.add(ellipsoid((0, 1.78, 0.0), (0.420, 0.26, 0.285)), 0.06, bone=TORSO, **c)
    F.add(ellipsoid((0, 1.60, 0.0), (0.385, 0.145, 0.290)), 0.05, bone=TORSO, **c)   # blouses over the belt
    F.add(ellipsoid((0, 1.35, -0.01), (0.350, 0.170, 0.275)), 0.05, bone=TORSO, **c)
    F.add(cone((0.13, 2.030, -0.01), sh + (-0.01, 0.015, 0), 0.165, 0.172), 0.05, both=True, **c)
    F.add(cone(sh, sh + (el - sh) * 0.80, 0.165, 0.140), 0.04, both=True, **c)
    F.add(ellipsoid(sh + (el - sh) * 0.74, (0.150, 0.11, 0.148)), 0.03, both=True, **c)
    F.add(cone(hip + (0.035, -0.02, 0), knee + (0, 0.14, 0.01), 0.205, 0.170), 0.05, both=True, **c)
    F.add(ellipsoid(knee + (0.0, 0.155, 0.01), (0.186, 0.105, 0.184)), 0.03, both=True, **c)
    # gauntlets: loose over the forearm, a rolled edge above the elbow
    d = (el - sh) / np.linalg.norm(el - sh)
    g = dict(color=LEATHER, mat=RUBBER, both=True)
    F.add(tube([el - d * 0.055, el + d * 0.03, el + (wr - el) * 0.42, el + (wr - el) * 0.80, wr], [0.126, 0.124, 0.112, 0.086, 0.066]), 0.008, tag="gold", **g)
    F.add(torus(el - d * 0.062, d, 0.120, 0.017), 0.006, tag="gold", bone=ARM_R, **g)
    # boots from below the knee down into the shoes
    F.add(tube([knee + (0, 0.045, 0.0), knee + (0, -0.12, -0.005), V3(ax, 0.36, az), V3(ax, 0.16, az)], [0.162, 0.154, 0.132, 0.118]), 0.008, tag="gold", **g)
    F.add(torus(knee + (0, 0.052, 0.0), (0, 1, 0), 0.158, 0.019), 0.006, tag="gold", bone=SHIN_R, **g)


def belt(F):
    old = F.d.copy()
    band = lambda off, h: custom(lambda P: np.maximum(smax(F.sample(P, old) - off, np.abs(P[:, 1] - WAIST) - h, 0.010), np.abs(P[:, 0]) - 0.43), (-0.48, WAIST - h, -0.42), (0.48, WAIST + h, 0.42))
    F.cut(custom(lambda P: np.maximum(np.maximum(np.abs(P[:, 1] - WAIST) - 0.052, -0.026 - F.sample(P, old)), np.abs(P[:, 0]) - 0.43), (-0.48, WAIST - 0.06, -0.42), (0.48, WAIST + 0.06, 0.42)), 0.018)
    F.add(band(0.004, 0.052), 0.0, "#7a5210", RUBBER, TORSO, soft=0.0015, tag="belt")
    F.add(band(0.009, 0.0075).moved((0, 0.041, 0)), 0.003, "#8c6216", RUBBER, TORSO, tag="belt")
    F.add(band(0.009, 0.0075).moved((0, -0.041, 0)), 0.003, "#8c6216", RUBBER, TORSO, tag="belt")
    K = Folds(F)
    for a, w in ((20, 0.064), (-20, 0.064), (56, 0.058), (-56, 0.058), (128, 0.060), (-128, 0.060)):
        t = math.radians(a)
        n = V3(math.sin(t), 0, math.cos(t))
        q = K.hit(V3(0, WAIST, 0) + n * 0.6, (0, WAIST, 0))
        n = V3(q[0] / 0.36 ** 2, 0, q[2] / 0.29 ** 2); n /= np.linalg.norm(n)  # square to the waist
        deg = math.degrees(math.atan2(n[0], n[2]))
        put = lambda prim: prim.turned((0, 1, 0), deg).moved(q + n * 0.018)
        b = dict(bone=TORSO, soft=0.0015, tag="pouch")
        F.add(put(box((0, 0, 0), (w, 0.096, 0.044), 0.016)), 0.0, "#7c716b", HARD, **b)
        F.add(put(box((0, 0, 0.030), (w - 0.004, 0.092, 0.022), 0.012)), 0.0, "#948781", METAL, **b)
        F.cut(put(box((0, 0, 0.062), (w - 0.026, 0.060, 0.022), 0.008)), 0.003, "#2a2725", METAL, tag="pouch")
        F.add(put(box((0, 0.002, 0.046), (w - 0.044, 0.042, 0.010), 0.004)), 0.0, "#8f8580", METAL, **b)
        F.cut(put(box((0, 0.006, 0.058), (0.0085, 0.022, 0.008), 0.003)), 0.0, "#141211", METAL, tag="pouch")
    q = K.hit((0, WAIST, 0.6), (0, WAIST, 0))
    F.add(box(q + (0, 0, 0.004), (0.046, 0.050, 0.014), 0.008), 0.0, GOLD, METAL, TORSO, soft=0.0015, tag="belt")


def shoes(F, H):
    ax, az = H.ankle[0], H.ankle[2]
    turn = lambda prim: prim.turned((0, 1, 0), 14, (ax, 0, az))
    f = dict(both=True, bone=SHIN_R)
    z = az
    # the upper: a blunt dome over the toes, a collar round the ankle
    F.add(turn(cone((ax, 0.115, z - 0.06), (ax, 0.110, z + 0.22), 0.108, 0.112)), 0.0, LEAD, METAL, tag="lead", **f)
    F.add(turn(ellipsoid((ax, 0.100, z + 0.245), (0.142, 0.115, 0.150))), 0.03, LEAD, METAL, tag="lead", **f)
    F.add(turn(cone((ax, 0.12, z - 0.02), (ax, 0.225, z - 0.015), 0.128, 0.128)), 0.02, LEAD, METAL, tag="lead", **f)
    F.add(turn(torus((ax, 0.232, z - 0.015), (0, 1, -0.10), 0.128, 0.019)), 0.006, LEAD, METAL, tag="lead", **f)
    F.add(turn(tube([(ax - 0.125, 0.085, z + 0.105), (ax - 0.092, 0.190, z + 0.110), (ax, 0.232, z + 0.115), (ax + 0.092, 0.190, z + 0.110), (ax + 0.125, 0.085, z + 0.105)],
                    [0.032] * 5, ((0, 0.5, 1), 1.0))), 0.004, "#4a3a22", RUBBER, tag="strap", **f)
    F.add(turn(box((ax + 0.108, 0.165, z + 0.110), (0.014, 0.030, 0.038), 0.006).turned((0, 0, 1), 32, (ax + 0.108, 0.165, z + 0.110))), 0.0, STEEL, METAL, soft=0.0015, tag="bolt", **f)
    # the sole: a thick slab, heel and toe

    def slab(P):
        u = np.clip((P[:, 2] - (z - 0.09)) / 0.345, 0, 1)
        r = 0.128 + 0.026 * u
        return smax(np.hypot(P[:, 0] - ax, P[:, 2] - (z - 0.09) - u * 0.345) - r, np.abs(P[:, 1] - 0.030) - 0.034, 0.010)
    F.add(turn(custom(slab, (ax - 0.17, -0.01, z - 0.25), (ax + 0.17, 0.066, z + 0.43))), 0.0, "#5f6d72", METAL, tag="lead", **f)
    F.cut(turn(box((ax, 0.0, z + 0.035), (0.3, 0.022, 0.030), 0.004)), 0.004, "#20262a", METAL, both=True)


def collar(F):
    """A breastplate that lies on chest and shoulders: the cloth's own surface, raised, inside a ball round the neck."""
    old = F.d.copy()
    c0, r0 = V3(0, 2.235, 0.030), 0.420
    ball = lambda P: np.linalg.norm((P - c0) / (1.0, 1.0, 1.02), axis=1) - r0
    lo, hi = (-0.46, 1.78, -0.44), (0.46, 2.40, 0.48)
    b = dict(bone=TORSO, tag="brass")
    F.cut(custom(lambda P: np.maximum(np.abs(ball(P)) - 0.016, np.abs(F.sample(P, old) - 0.004) - 0.022), lo, hi), 0.010, "#140a05", CLOTH)  # the dark gap under its edge
    F.add(custom(lambda P: smax(F.sample(P, old) - 0.020, ball(P), 0.010), lo, hi), 0.0, GOLD, HARD, soft=0.0015, **b)
    F.add(custom(lambda P: np.hypot(ball(P) + 0.020, F.sample(P, old) - 0.022) - 0.017, lo, hi), 0.010, GOLD, HARD, soft=0.0015, **b)
    F.add(cylinder((0, 1.88, 0), (0, 2.215, 0), 0.258, 0.012), 0.045, GOLD, HARD, **b)
    K = Folds(F)
    for a in (17, -17, 58, -58, 112, -112, 160, -160):
        t = math.radians(a)
        e = V3(math.sin(t), 0, math.cos(t))
        c = K.hit(c0 + V3(0, -0.235, 0) + e * 0.75, c0 + V3(0, -0.10, 0) + e * 0.05) if abs(a) < 40 else K.hit(c0 + e * 0.318 + (0, 0.1, 0), c0 + e * 0.300 + (0, -0.4, 0))
        bolt(F, c, F.gradient(c[None])[0], 0.029, TORSO)


def helmet(F):
    b = dict(bone=HEAD, tag="brass")
    F.add(cylinder((0, 2.16, 0), (0, 2.30, 0), 0.232, 0.01), 0.0, GOLD, HARD, **b)
    F.add(globe(), 0.012, GOLD, HARD, soft=0.0015, **b)
    F.add(torus((0, 2.200, 0), (0, 1, 0), 0.246, 0.024), 0.010, GOLD, HARD, **b)
    # the seam over the crown, from ear to ear, and one round the back
    F.add(globe(0.009).within(custom(lambda P: np.abs(P[:, 2] + 0.060) - 0.014, (-0.5, 2.40, -0.09), (0.5, 2.9, -0.03)), 0.006), 0.006, GOLD, HARD, **b)
    # the slot: a grey frame, inside it the pane
    frame = octagon(0.248, 0.130, 0.305, 0.05)
    F.add(globe(0.034).within(frame, 0.012), 0.006, STEEL, METAL, HEAD, soft=0.0015, tag="steel")
    F.cut(octagon(0.206, 0.089, 0.240, 0.13), 0.010, "#5b6a6e", METAL, tag="steel")
    F.add(globe(-0.030).within(octagon(0.222, 0.104, 0.262, 0.10)), 0.0, glass_paint, GLASS, HEAD, soft=0.0015, tag="pane")
    lip = octagon(0.214, 0.097, 0.250, 0.10)
    F.add(globe(-0.012).within(lip).cut_by(octagon(0.196, 0.079, 0.228, 0.0), 0.004), 0.0, "#39464a", METAL, HEAD, soft=0.0015, tag="steel")
    for x, y in ((0.088, 0.222), (-0.088, 0.222), (0.20, -0.195), (-0.20, -0.195)):
        c = Folds(F).hit(HC + (x, y, 0.5), HC + (x, y, 0))
        bolt(F, c, (c - HC) / (HR * HR), 0.034, HEAD)
    # ports at the ears
    for s in (-1, 1):
        X = lambda x, y=0.0, z=0.0: V3(s * x, HC[1] + 0.005 + y, z)
        F.add(cylinder(X(0.27), X(0.352), 0.118, 0.010), 0.008, GOLD, HARD, **b)
        F.add(cylinder(X(0.30), X(0.392), 0.101, 0.012, 0.096), 0.0, STEEL, METAL, HEAD, soft=0.0015, tag="steel")
        F.cut(cylinder(X(0.372), X(0.45), 0.068), 0.004, "#3a464a", METAL, tag="steel")
        F.add(ellipsoid(X(0.366), (0.020, 0.066, 0.066)), 0.0, "#0e2a22", GLASS, HEAD, soft=0.0015, tag="steel")
        for z in (-0.034, 0.0, 0.034):
            F.add(cone(X(0.386, -0.066, z), X(0.386, 0.066, z), 0.0085, 0.0085), 0.0, STEEL, METAL, HEAD, soft=0.0015, tag="steel")
        for k in range(6):
            t = math.tau * (k + 0.5) / 6
            F.add(sphere(X(0.390, math.sin(t) * 0.083, math.cos(t) * 0.083), 0.0105), 0.002, "#a9b4b6", METAL, HEAD, soft=0.0015, tag="steel")
    # behind: the air valve with its stub of pipe, and the spit cock
    F.add(cylinder(HC + (0, 0.05, -0.27), HC + (0, 0.05, -0.345), 0.072, 0.010), 0.006, STEEL, METAL, HEAD, soft=0.0015, tag="steel")
    F.add(tube([HC + (0, 0.05, -0.33), HC + (0, 0.045, -0.385), HC + (0, 0.0, -0.405), HC + (0, -0.055, -0.405)], [0.040, 0.040, 0.036, 0.036]), 0.004, STEEL, METAL, HEAD, tag="steel")
    F.add(cylinder(HC + (0, -0.045, -0.405), HC + (0, -0.085, -0.405), 0.049, 0.006), 0.0, "#707c80", METAL, HEAD, tag="steel")
    F.cut(cylinder(HC + (0, -0.07, -0.405), HC + (0, -0.12, -0.405), 0.027), 0.003, "#0a0c0c", METAL)
    for x in (0.125, -0.125):
        c = Folds(F).hit(HC + (x, 0.05, -0.5), HC + (x, 0.05, 0))
        bolt(F, c, (c - HC) / (HR * HR), 0.024, HEAD)


def build(cell):
    H = Human()
    H.heights([0, 1.33, 2.0, 2.6], [0, 1.28, 1.90, 2.50])
    H.trunk([1.2, 1.45, 1.60, 1.85, 2.05], [1.75, 1.60, 1.55, 1.60, 1.62], [1.3, 1.35, 1.35, 1.35, 1.30])
    H.arms([0, 0.3, 0.55, 0.8, 0.95, 1.0, 1.1, 1.3], [1.30, 1.45, 1.40, 1.25, 1.22, 1.22, 1.24, 1.26], 1.03)
    H.legs([0, 0.15, 0.4, 0.75, 1.0, 1.3], [1.0, 1.2, 1.35, 1.4, 1.45, 1.3])
    H.spread_legs(11)
    H.soften(90, 1 - step(0.90, 1.0, H.arm_t) * H.arm)
    m = (H.leg > 0.5) & (np.abs(H.V0[:, 1] - 0.17) < 0.03) & (H.V0[:, 0] > 0)
    H.ankle = H.V[m].mean(0)
    m = (H.leg > 0.5) & (np.abs(H.V0[:, 1] - 0.74) < 0.03) & (H.V0[:, 0] > 0)
    H.J["knee"] = H.V[m].mean(0)

    F = Field((-0.98, -0.02, -0.52), (0.98, 2.78, 0.52), cell)
    F.add_mesh(*H.mesh(), color=CANVAS, mat=CLOTH)
    F.cut(box((0, 2.43, 0), (0.30, 0.30, 0.4)), 0.02)
    for s in (-1, 1):
        F.cut(box((0.5 * s, 0.05, 0.1), (0.48, 0.16, 0.5)), 0.0)  # his feet go, the shoes are whole
    suit(F, H, cell)
    K = lay_folds(F, H)
    belt(F)
    collar(F)
    helmet(F)
    shoes(F, H)
    F.cut(box((0, -0.2, 0), (2, 0.2, 2)), 0.002)

    p = F.mesh("skinned", H)
    P, N = p.P, p.N
    x, y, z = np.abs(P[:, 0]), P[:, 1], P[:, 2]
    hard = np.clip(sum(p.tag(t) for t in ("brass", "steel", "bolt", "pouch", "belt", "pane", "lead", "strap")), 0, 1)
    cloth = 1 - hard
    # bones: what belongs to a leg must not follow the hand that hangs beside it
    W = p.W
    el, wr = H.J["elbow"], H.J["wrist"]
    Q = np.stack([x, y, z], 1)
    to_arm = np.minimum(cone(H.J["shoulder"], el, 0.15, 0.13)(Q), cone(el, wr + (wr - el) * 0.75, 0.12, 0.06)(Q))
    to_leg = cone(H.J["hip"], H.J["knee"], 0.20, 0.17)(Q)
    stray = step(0.0, -0.02, to_leg - to_arm) * step(1.45, 1.35, y)
    lost = W[:, ARM_L:FORE_R + 1].sum(1) * stray
    W[:, ARM_L:FORE_R + 1] *= (1 - stray)[:, None]
    down = step(1.38, 1.18, y)
    W[:, TORSO] += lost * (1 - down)
    for b, s in ((THIGH_L, -1), (THIGH_R, 1)):
        W[:, b] += lost * down * (P[:, 0] * s > 0)
    hand = np.clip(p.W[:, FORE_L] + p.W[:, FORE_R], 0, 1) * step(H.J["wrist"][1] + 0.01, H.J["wrist"][1] - 0.05, y)
    fold = K.height(P, N) * cloth * (1 - hand)
    p.relief(lambda P, N: fold + cloth * (1 - hand) * 0.010 * (fbm(P, 9, 3, 3) - 0.5))
    p.relief(lambda P, N: p.tag("brass") * 0.0022 * (fbm(P, 24, 2, 5) - 0.5) + p.tag("lead") * 0.005 * (fbm(P, 16, 3, 6) - 0.5))
    p.shade(reach=0.40)

    k, kb = p.curvature(1), p.curvature(5)
    gold = p.tag("gold")
    gold = np.maximum(gold, cloth * np.clip(p.W[:, FORE_L] + p.W[:, FORE_R], 0, 1) * step(H.J["elbow"][1] + 0.05, H.J["elbow"][1] + 0.03, y))
    tone, fine = fbm(P, 3.5, 4, 5), fbm(P, 30, 3, 8)
    h = np.clip(fold / 0.018, -1, 1)
    # canvas: dark wet valleys, rubbed orange ridges, stains
    can = mix(lin("#39180a"), lin("#673414"), step(0.28, 0.70, tone + 0.10 * h))
    can = mix(can, lin("#99571f"), step(0.25, 1.0, h + 0.6 * np.clip(kb, 0, 1)) * (0.35 + 0.55 * fine))
    can = mix(can, lin("#1c0b05"), step(0.0, -0.75, h + 0.7 * np.clip(kb, -1, 0)) * 0.80)
    can = mix(can, lin("#2b2a17"), step(0.56, 0.75, fbm(P, 6, 4, 31)) * 0.45)
    # golden leather
    gl = mix(lin("#7d4f0c"), lin("#b9851a"), step(0.28, 0.68, tone + 0.16 * h))
    gl = mix(gl, lin("#dcae3c"), step(0.2, 1.0, h + 0.7 * np.clip(kb, 0, 1)) * (0.3 + 0.6 * fine))
    gl = mix(gl, lin("#341a05"), step(0.0, -0.8, h + 0.8 * np.clip(kb, -1, 0)) * 0.78)
    gl = mix(gl, lin("#6a3410"), step(0.55, 0.72, fbm(P, 7, 4, 44)) * 0.55)
    kn = cells(P * (1, 0.8, 1), 30, 12)
    gl = mix(gl, gl * 0.45, hand * np.clip(step(0.20, 0.0, kn[1]) * 0.55 + step(0.3, 0.75, fbm(P, 16, 3, 62)) * 0.6 + step(0.85, 0.45, p.ao) * 0.5, 0, 1))
    suit_c = mix(can, gl, gold) * (0.80 + 0.40 * fine)[:, None]
    c = mix(p.rgb, suit_c, cloth)
    # a lapped seam across the chest with its stitches
    a, b = V3(0.07, 1.965), V3(-0.215, 1.745)
    u = (b - a) / np.linalg.norm(b - a)
    q = P[:, :2] - a
    t, off = q @ u, np.abs(q @ V3(-u[1], u[0]))
    seam = cloth * (1 - gold) * step(0.05, 0.1, z) * step(0, 0.02, t) * step(np.linalg.norm(b - a), np.linalg.norm(b - a) - 0.02, t)
    c = mix(c, lin("#d08a5a"), seam * step(0.011, 0.006, off) * (np.sin(t * 190) > -0.2) * 0.85)
    c = mix(c, lin("#1a0a05"), seam * step(0.010, 0.0, np.abs(off - 0.018)) * 0.5)
    # painted brass: worn on the edges, grimy in the corners, runs under the bolts
    brass = p.tag("brass")
    bc = mix(lin("#a8700c"), lin("#d29a1a"), step(0.3, 0.7, fbm(P, 5, 4, 15))) * (0.82 + 0.36 * fine)[:, None]
    bc = mix(bc, lin("#7a4a0c"), step(0.55, 0.72, fbm(P * (1, 0.35, 1), 14, 4, 17)) * 0.55)
    bc = mix(bc, lin("#5c7a5c"), step(0.64, 0.80, fbm(P, 8, 4, 19)) * step(0.95, 0.7, p.ao) * 0.6)
    bc = mix(bc, lin("#e8c46a"), step(0.22, 0.6, k) * 0.6)
    c = mix(c, bc, brass)
    metal = np.clip(p.tag("steel") + p.tag("bolt") + p.tag("lead") + p.tag("pouch"), 0, 1)
    c = mix(c, c * (0.60 + 0.80 * fbm(P, 12, 4, 23))[:, None], metal)
    c = mix(c, lin("#c3cccd"), metal * step(0.25, 0.6, k) * 0.45)
    c = mix(c, lin("#5a3216"), np.clip(metal - p.tag("pouch"), 0, 1) * step(0.58, 0.74, fbm(P, 13, 4, 29)) * 0.5)
    free = 1 - p.tag("pane")
    c = mix(c, lin("#120a05"), step(0.72, 0.30, p.ao) * 0.62 * free)
    c = mix(c, lin("#1d1a10"), step(0.30, 0.02, y) * step(0.35, 0.7, fbm(P, 9, 3, 36)) * 0.6 * free)
    c = c * (1 + 0.45 * np.clip(k, 0, 1) * free)[:, None] * (1 + 0.55 * np.clip(k, -1, 0) * free)[:, None]
    p.rgb = np.clip(c, 0, 1)
    # golden parts are oiled leather, the pane glows a little where the green is
    p.mats *= 1 - cloth[:, None]
    for m, a, b in ((CLOTH, 0.70, 0.0), (RUBBER, 0.30, 0.25), (HARD, 0.0, 0.75)):
        p.mats[:, m] += cloth * mix(np.full(len(P), a), np.full(len(P), b), gold)
    glow = p.tag("pane") * step(0.02, 0.16, p.rgb[:, 1]) * 0.16
    p.mats[:, GLASS] -= np.minimum(glow, p.mats[:, GLASS])
    p.mats[:, LAMP] += glow
    return [p], H.meta(height=2.75, hold=[0.18, 1.52, 0.46], two_legs=True, neck=[0.0, 2.18, 0.0],
                       uniforms={"shell_gloss": 0.45, "shell_bumps": 0.9, "lamp_color": [0.30, 0.95, 0.35], "lamp_power": 0.7, "rim_strength": 0.08})
