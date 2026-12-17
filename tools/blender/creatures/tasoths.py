# The Tasoth: an upright lizard warrior in olive-grey hide, with a deep toothy head, a purple fin from the brow down the
# neck, a pale folded belly, long clawed hands and a lizard's legs that stand on the toes. The tail is a piece of its own.
from creature_lib import *

CELL = 0.0077
OLIVE, DARK, PALE, PINK, FIN = "#585839", "#1a1f17", "#bdb48c", "#965a4c", "#8e4260"
O = V3(0, 2.015, 0.145)  # the corner of the jaws; the head is measured from here, forward to the nose at z 0.48


def at(x, y, z):
    return O + (x, y, z)


def skin_of(P, N):
    return np.broadcast_to(lin(OLIVE), (len(P), 3))


def eye_paint(P, N):
    """A red-violet iris with an upright slit, looking out and forward."""
    c, g = at(0.088, 0.137, 0.190), V3(0.86, 0.06, 0.50)
    q = (P * np.where(P[:, :1] < 0, -1, 1) * (1, 0, 0) + P * (0, 1, 1) - c) / 0.036
    g = g / np.linalg.norm(g)
    u = V3(0, 1, 0) - g * g[1]
    u /= np.linalg.norm(u)
    w = np.cross(g, u)
    a, b = q @ u, q @ w
    r = np.hypot(a, b)
    col = mix(lin("#d98a72"), lin("#8a2a48"), step(0.15, 0.60, r))
    col = mix(col, lin("#0c0608"), step(0.60, 0.78, r))
    return mix(col, lin("#020202"), step(1.0, 0.75, np.hypot(a / 0.62, b / 0.21)))


def surface(F, a, b, n=160):
    """Where the way from a to b first meets the body."""
    w = np.linspace(0, 1, n)[:, None]
    q = V3(a) + (V3(b) - V3(a)) * w
    d = F.sample(q)
    i = np.flatnonzero(d < 0)
    return q[i[0]] if len(i) else V3(b)


class Crest:
    """A fin in the middle plane on a line of points, swept back, with rays and a ragged edge."""

    def __init__(self, base, high, lobes, sweep=0.9, sink=0.035):
        B, h = resample(base, high, 10)
        ds = np.linalg.norm(np.diff(B, axis=0), axis=1)
        self.s = np.concatenate([[0], np.cumsum(ds)])
        T = np.gradient(B, axis=0)
        T /= np.linalg.norm(T, axis=1)[:, None]
        M = np.stack([np.zeros(len(B)), -T[:, 2], T[:, 1]], 1)  # out of the body
        if M[:, 1].sum() - M[:, 2].sum() < 0:
            M = -M
        ph = self.s / self.s[-1] * lobes % 1.0
        edge = np.where(ph < 0.88, 0.62 + 0.38 * (ph / 0.88) ** 1.2, 1 - 0.38 * (ph - 0.88) / 0.12)
        self.B, self.M, self.T, self.sweep, self.h = B, M, T, sweep, h
        out = B + M * (h * edge)[:, None] + T * (h * edge * sweep)[:, None]
        self.poly = np.vstack([out, (B - M * sink)[::-1]])

    def rays(self, P):
        """(height over the base, phase of the rays)"""
        best, s, d = np.full(len(P), 9.0), np.zeros(len(P)), np.zeros(len(P))
        for i in range(0, len(self.B)):
            q = P - self.B[i]
            r = np.hypot(q[:, 1], q[:, 2])
            m = r < best
            best[m], s[m], d[m] = r[m], self.s[i] + (q @ self.T[i])[m], (q @ self.M[i])[m]
        return d, (s - self.sweep * d) / 0.036 + 1.4 * (fbm(P, 7, 2, 15) - 0.5)

    def prim(self, thick):
        def ray(P):
            d, f = self.rays(P)
            return 0.0024 * np.cos(f * math.tau) * step(0.0, 0.03, d) + 0.008 * step(0.07, -0.01, d)
        return plate(self.poly, thick, 0.005).rough(ray, 0.012)


def hide(p, crest, belly, rub=0.0):
    """Colour shared by the body and the tail: dark saddle, olive flanks, pale below, pink in the folds. belly: 0..1."""
    P, N = p.P, p.N
    k = p.curvature(2)
    tone = fbm(P, 4.0, 4, 5)
    fine = fbm(P, 26, 3, 21)
    c = mix(lin(DARK), lin(OLIVE), step(0.22, 0.62, tone + 0.20 * N[:, 2] - 0.16 * np.clip(N[:, 1], 0, 1) + 0.12))
    c = c * (0.78 + 0.5 * fine)[:, None]
    # bands across the back
    band = step(0.60, 0.80, np.sin(P[:, 1] * 33 + 5 * fbm(P, 5, 2, 31)) * 0.5 + 0.5) * step(0.15, -0.5, N[:, 2])
    c = mix(c, lin("#0f150f"), band * 0.55)
    light = step(0.50, 0.72, fbm(P + 3.1, 9, 3, 12)) * (1 - belly)
    c = mix(c, lin("#8c8c62"), light * 0.45)
    c = mix(c, lin(PINK), step(0.56, 0.74, fbm(P, 6.5, 3, 40)) * 0.38 * (1 - band))
    pale = mix(lin(PALE), lin("#7f7d55"), step(0.45, 0.75, fbm(P, 8, 3, 3)))
    pale = mix(pale, lin("#a06a58"), step(0.52, 0.72, fbm(P, 7, 3, 77)) * 0.55)
    c = mix(c * 0.86, pale, belly)
    d, e, r = cells(P + fbm(P, 15)[:, None] * 0.03, 27, 8)
    spot = step(0.40, 0.22, d) * step(0.45, 0.65, r) * (1 - belly * 0.85)
    c = mix(c, lin("#141a12"), spot * 0.55)
    c = c * (1 + 0.95 * np.clip(k, 0, 1))[:, None] * (1 + 0.78 * np.clip(k, -1, 0))[:, None]
    # the fin
    f = p.tag("fin")
    h, ph = crest.rays(P)
    fc = mix(lin("#2a1a2c"), lin(FIN), step(0.005, 0.10, h + 0.05 * (fine - 0.5)))
    fc = mix(fc, lin("#c27a86"), step(0.08, 0.18, h) * 0.55)
    ray = step(-0.5, 0.8, np.cos(ph * math.tau + 2.5 * (fbm(P, 11, 2, 14) - 0.5)))
    fc = mix(lin("#241528"), fc * 1.15, 0.22 + 0.78 * ray) * (0.6 + 0.8 * fine)[:, None]
    c = mix(c, fc, step(0.25, 0.75, f) * step(-0.004, 0.018, h))
    return c


def legs_of_a_lizard(H):
    """Pushes the knee forward and the heel up and back."""
    def f(P, p0, arm, leg, t):
        P[:, 2] += leg * np.interp(p0[:, 1], [0.15, 0.40, 0.74, 1.0, 1.25], [-0.175, -0.085, 0.095, 0.075, 0.0])
        return P
    H._all(f)


def body(cell):
    H = Human()
    H.heights([0, 0.15, 0.74, 1.33, 2.0, 2.6], [0.19, 0.34, 0.70, 1.14, 1.80, 2.35])
    H.trunk([1.2, 1.42, 1.60, 1.85, 2.05, 2.2], [1.30, 1.10, 1.14, 1.30, 1.28, 1.5], [1.20, 1.18, 1.25, 1.36, 1.25, 1.5])
    H.arms([0, 0.2, 0.45, 0.55, 0.72, 1.0, 1.3], [1.12, 1.22, 1.16, 1.12, 1.26, 1.05, 1.0], 1.05)
    H.legs([0, 0.15, 0.4, 0.75, 1.0, 1.3], [1.0, 1.10, 1.28, 1.12, 1.34, 1.28])
    H.spread_legs(8)
    legs_of_a_lizard(H)
    m = (H.leg > 0.5) & (np.abs(H.V0[:, 1] - 0.74) < 0.03) & (H.V0[:, 0] > 0)
    H.J["knee"] = H.V[m].mean(0)
    H.hunch(1.40, 17)
    y0, z0 = H.V0[:, 1], H.V0[:, 2]
    trunk0 = (1 - H.arm) * (1 - H.leg)
    H.soften(70, step(1.00, 1.12, y0) * step(1.60, 1.45, y0) * step(0.08, 0.0, z0))
    H.soften(45, trunk0 * step(1.28, 1.4, y0) * step(0.0, 0.06, z0))

    F = Field((-0.86, -0.02, -0.62), (0.86, 2.62, 0.76), cell)
    F.add_mesh(*H.mesh(), color=OLIVE)
    F.cut(box((0, 2.43, 0.1), (0.30, 0.47, 0.5)), 0.03)            # his head
    for s in (-1, 1):
        F.cut(box((0.35 * s, 0.10, 0), (0.33, 0.215, 0.5)), 0.0)    # and feet

    # chest keel, ribs' flanks, shoulder blades and the hump of the neck
    F.add(ellipsoid((0, 1.62, 0.10), (0.235, 0.270, 0.205)), 0.06, OLIVE, bone=TORSO)
    F.add(ellipsoid((0, 1.36, 0.06), (0.200, 0.230, 0.180)), 0.07, OLIVE, bone=TORSO)
    F.add(tube([(0.10, 1.86, -0.13), (0.20, 1.78, -0.16), (0.24, 1.62, -0.15), (0.17, 1.48, -0.13)], [0.05, 0.070, 0.062, 0.03]), 0.05, OLIVE, bone=TORSO, both=True)
    F.add(tube([(0, 1.66, -0.10), (0, 1.86, -0.06), (0, 2.02, 0.035), (0, 2.12, 0.13)], [0.17, 0.190, 0.165, 0.135]), 0.07, OLIVE, bone=TORSO)
    # long neck muscles from behind the jaw to breastbone, collar and shoulder
    for a, b, c_, r in (((0.105, 2.03, 0.135), (0.125, 1.88, 0.135), (0.07, 1.72, 0.235), 0.044),
                        ((0.130, 2.07, 0.095), (0.180, 1.92, 0.065), (0.23, 1.80, 0.140), 0.048),
                        ((0.125, 2.12, 0.045), (0.200, 1.97, -0.015), (0.34, 1.86, 0.015), 0.052),
                        ((0.080, 2.15, 0.000), (0.130, 2.00, -0.085), (0.22, 1.87, -0.100), 0.050)):
        F.add(tube([a, b, c_], [r * 0.8, r, r * 0.6]), 0.022, OLIVE, bone=TORSO, both=True)
    # folds of the throat
    for i in range(5):
        y, z = 1.965 - i * 0.048, 0.205 - 0.004 * i
        F.add(tube([(0.125 + 0.008 * i, y + 0.045, z - 0.085), (0.075, y + 0.008, z + 0.012), (0, y - 0.006, z + 0.040), (-0.075, y + 0.006, z + 0.012), (-0.125 - 0.008 * i, y + 0.042, z - 0.085)],
                   [0.010, 0.019, 0.022, 0.019, 0.010]), 0.016, PALE, bone=TORSO, tag="throat")

    head(F)

    # the fin from the brow to between the shoulder blades
    guide = [(0.02, 0.5, 0.285), (0.0, 0.5, 0.17), (-0.02, 0.5, 0.06), (-0.12, 0.42, -0.09), (-0.25, 0.28, -0.25), (-0.40, 0.12, -0.40), (-0.5, -0.05, -0.50), (-0.5, -0.24, -0.50), (-0.5, -0.42, -0.5)]
    aims = [(0, 0.05, 0.275), (0, 0.05, 0.17), (0, 0.05, 0.085), (0, 0.06, 0.03), (0, 0.00, -0.04), (0, -0.07, -0.08), (0, -0.16, -0.12), (0, -0.30, -0.15), (0, -0.44, -0.15)]
    line = [surface(F, O + (0, g[1], g[2]), O + V3(a)) for g, a in zip(guide, aims)]
    crest = Crest(line, [0.012, 0.070, 0.120, 0.150, 0.165, 0.155, 0.130, 0.090, 0.025], 6, 1.25)
    F.add(crest.prim(0.019), 0.012, FIN, HARD, HEAD, tag="fin")

    # the root of the tail: wide at the rump, then it slips inside the tail's own piece
    F.add(tube([(0, 1.16, -0.06), (0, 1.02, -0.20), (0, 0.90, -0.30), (0, 0.80, -0.375)], [0.185, 0.172, 0.140, 0.095]), 0.07, OLIVE, bone=TORSO)
    F.add(tube([(0.16, 1.20, -0.04), (0.13, 1.10, -0.15), (0.06, 0.98, -0.24)], [0.07, 0.075, 0.05]), 0.05, OLIVE, bone=TORSO, both=True)

    hands(F, H)
    feet(F, H)
    F.cut(box((0, -0.2, 0), (2, 0.2, 2)), 0.004)
    return F, H, crest


def head(F):
    f = dict(bone=HEAD, tag="head")
    F.add(ellipsoid(at(0, 0.130, 0.085), (0.138, 0.118, 0.165)), 0.05, OLIVE, **f)
    F.add(tube([at(0, 0.115, 0.16), at(0, 0.088, 0.27), at(0, 0.068, 0.37), at(0, 0.052, 0.432)], [0.122, 0.102, 0.083, 0.062], ((1, 0, 0), 0.96)), 0.03, OLIVE, **f)
    F.add(tube([at(0.098, 0.005, 0.00), at(0.088, -0.022, 0.14), at(0.062, -0.036, 0.29), at(0.026, -0.034, 0.415)], [0.056, 0.046, 0.038, 0.034]), 0.03, OLIVE, both=True, **f)
    F.add(ellipsoid(at(0, -0.045, 0.18), (0.085, 0.035, 0.23)), 0.035, OLIVE, **f)
    F.add(ellipsoid(at(0.108, 0.040, 0.030), (0.052, 0.085, 0.075)), 0.025, OLIVE, both=True, **f)   # jaw muscle
    F.add(ellipsoid(at(0.080, 0.165, 0.030), (0.060, 0.065, 0.095)), 0.03, OLIVE, both=True, **f)     # temple
    F.add(tube([at(0.034, 0.168, 0.345), at(0.062, 0.212, 0.268), at(0.104, 0.214, 0.190), at(0.130, 0.178, 0.110)], [0.016, 0.028, 0.030, 0.016]), 0.022, OLIVE, both=True, **f)  # brow
    F.add(tube([at(0.030, 0.150, 0.36), at(0.036, 0.125, 0.43), at(0.030, 0.096, 0.470)], [0.016, 0.022, 0.017]), 0.018, OLIVE, both=True, **f)  # nose
    F.add(tube([at(0.118, 0.085, 0.130), at(0.110, 0.072, 0.21), at(0.086, 0.075, 0.30)], [0.018, 0.020, 0.012]), 0.018, OLIVE, both=True, **f)  # cheekbone
    F.cut(ellipsoid(at(0.082, 0.112, 0.300), (0.020, 0.024, 0.045)), 0.022, both=True)
    F.cut(ellipsoid(at(0.046, 0.108, 0.470), (0.012, 0.010, 0.014)), 0.006, "#050605", WET, both=True)

    # the mouth: the line of the lips is found on the head as it is, then a gap that widens towards the nose
    zs = np.concatenate([np.linspace(0.055, 0.40, 13), [0.43, 0.452]])
    curve = lambda z: 0.020 - 0.018 * np.sin(np.clip((z - 0.03) / 0.44, 0, 1) * math.pi)  # a slight grin
    gap = lambda z: np.interp(z, [0.03, 0.10, 0.25, 0.48], [0.000, 0.016, 0.026, 0.029])
    lip_up = [surface(F, at(0.3, curve(z) + gap(z), z), at(0, curve(z) + gap(z), z)) for z in zs]
    lip_lo = [surface(F, at(0.3, curve(z) - gap(z), z), at(0, curve(z) - gap(z), z)) for z in zs[:-1]]
    tip_up = surface(F, at(0, curve(0.47) + gap(0.47), 0.8), at(0, curve(0.47) + gap(0.47), 0.2))
    tip_lo = surface(F, at(0, curve(0.47) - gap(0.47), 0.8), at(0, curve(0.47) - gap(0.47), 0.2))

    def wedge(P):
        z = P[:, 2] - O[2]
        return np.maximum(np.abs(P[:, 1] - O[1] - curve(z)) - gap(z), 0.045 - z) * 0.9
    F.cut(custom(wedge, at(-0.2, -0.05, 0.03), at(0.2, 0.08, 0.55)), 0.006, "#1a0a0c", WET, tag="gum")
    # what fills it: the dark gums and tongue
    F.add(tube([at(0, 0.015, 0.05), at(0, 0.004, 0.20), at(0, 0.004, 0.33), at(0, 0.010, 0.395)], [0.082, 0.066, 0.050, 0.030]), 0.0, "#2a0f14", WET, HEAD, soft=0.0015, tag="gum")
    up, _ = resample(lip_up + [tip_up], [0.01] * (len(lip_up) + 1))
    lo, _ = resample(lip_lo + [tip_lo], [0.01] * (len(lip_lo) + 1))
    F.add(tube(up + (-0.004, 0.006, 0), np.linspace(0.010, 0.0115, len(up))), 0.008, "#7d6b4d", both=True, **f)
    F.add(tube(lo + (-0.004, -0.006, 0), np.linspace(0.010, 0.0115, len(lo))), 0.008, "#8a7656", both=True, **f)
    rng = np.random.default_rng(5)
    for side in (-1, 1):
        for row, line in ((1, up), (-1, lo)):
            s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(line, axis=0), axis=1))])
            for i, d in enumerate(np.arange(0.045 if row > 0 else 0.058, s[-1] - 0.008, 0.0255)):
                q = np.array([np.interp(d, s, line[:, j]) for j in range(3)])
                z = q[2] - O[2]
                n = V3(0, 0, 1) if z > 0.45 else V3(1, 0, 0.35)
                room = 2 * gap(z)
                long = room * rng.uniform(0.60, 0.82) * (1.20 if i % 4 == 2 else 1) * (0.85 if row < 0 else 1)
                a = q - n * 0.013 + (0, row * 0.010, 0)
                b = q - n * 0.015 - (0, row * long, 0) + (rng.uniform(-0.002, 0.002), 0, -0.004)
                m = V3(side, 1, 1)
                F.add(cone(a * m, b * m, 0.0105 if z < 0.43 else 0.0092, 0.0042), 0.0, "#cfc7a2", CLAW, HEAD, soft=0.0012, tag="tooth")

    # eyes, deep and dark round
    F.cut(ellipsoid(at(0.140, 0.137, 0.192), (0.042, 0.037, 0.052)), 0.014, both=True)
    F.add(sphere(at(0.088, 0.137, 0.190), 0.036), 0.0, eye_paint, GLASS, HEAD, both=True, soft=0.0012, tag="eye")
    F.add(tube([at(0.088, 0.152, 0.242), at(0.114, 0.177, 0.214), at(0.123, 0.174, 0.176), at(0.112, 0.146, 0.139)], [0.008, 0.012, 0.012, 0.008]), 0.007, "#4d4a34", both=True, **f)
    F.add(tube([at(0.090, 0.146, 0.240), at(0.114, 0.104, 0.217), at(0.123, 0.098, 0.180), at(0.112, 0.130, 0.139)], [0.007, 0.010, 0.011, 0.008]), 0.007, "#5a4d3a", both=True, **f)

    # the frilled folds behind the jaw
    for i in range(4):
        z = -0.010 - i * 0.034
        F.add(tube([at(0.128 + 0.006 * i, 0.105 - 0.012 * i, z - 0.012), at(0.164 + 0.007 * i, 0.035, z - 0.004), at(0.148 + 0.009 * i, -0.045, z + 0.020), at(0.085, -0.100, z + 0.062)],
                   [0.010, 0.021, 0.020, 0.008], ((0.2, 0, 1), 0.72)), 0.007, "#703058", bone=HEAD, both=True, tag="frill")
    # knobs over brow and nape
    for x, y, z, r in ((0.030, 0.228, 0.225, 0.016), (0.074, 0.243, 0.232, 0.014), (0.112, 0.236, 0.180, 0.015), (0.126, 0.205, 0.135, 0.014),
                       (0.112, 0.205, 0.060, 0.018), (0.128, 0.160, 0.015, 0.018), (0.100, 0.205, 0.000, 0.016)):
        F.add(ellipsoid(at(x, y, z), (r, r * 0.8, r * 1.4)), 0.010, OLIVE, both=True, **f)


def hands(F, H):
    el, wr = H.J["elbow"], H.J["wrist"]
    d = (wr - el) / np.linalg.norm(wr - el)
    for s in (-1, 1):
        m = V3(s, 1, 1)
        F.cut(cylinder((wr + d * 0.045) * m, (wr + d * 0.40) * m, 0.16), 0.01)
    f = dict(bone=FORE_R, both=True, tag="hand")
    Z = V3(0, 0, 1)
    F.add(cone(wr - d * 0.02, wr + d * 0.07, 0.040, 0.043), 0.02, OLIVE, **f)
    F.add(ellipsoid(wr + d * 0.085, (0.034, 0.062, 0.056)), 0.02, OLIVE, **f)
    tips = []
    for i, o in enumerate((0.048, 0.002, -0.044)):
        long = (0.95, 1.08, 0.92)[i]
        kn = wr + d * (0.135 + 0.006 * (i == 1)) + Z * o + (0.010, 0, 0)
        p1 = kn + (d * 0.078 + Z * o * 0.45 + (0.004, 0, 0)) * long
        p2 = p1 + (d * 0.052 + Z * o * 0.15 + (-0.042, 0, 0)) * long
        p3 = p2 + (d * 0.008 + (-0.048, 0, 0)) * long
        F.add(tube([wr + d * 0.02 + Z * o * 0.4 + (0.016, 0, 0), kn, p1], [0.016, 0.0195, 0.0165]), 0.010, OLIVE, **f)  # tendon and first bone
        F.add(cone(p1, p2, 0.0170, 0.0150), 0.007, OLIVE, **f)
        F.add(cone(p2, p3, 0.0155, 0.0125), 0.007, OLIVE, **f)
        for q, r in ((kn, 0.0235), (p1, 0.0215), (p2, 0.0190)):
            F.add(sphere(q + (0.004, 0, 0), r), 0.007, OLIVE, **f)
        F.add(tube([p3 + (0.012, 0.002, 0), p3 + (-0.024, 0.002, 0), p3 + (-0.052, 0.020, 0)], [0.0135, 0.0105, 0.0045]), 0.003, "#2a2519", CLAW, FORE_R, both=True, soft=0.0015, tag="claw")
        tips.append((kn, p1))
    for (a, b), (c, e) in zip(tips, tips[1:]):  # webs
        F.add(plate([a - d * 0.02, b - d * 0.012, (b + e) / 2 - d * 0.040, e - d * 0.012, c - d * 0.02], 0.013, 0.004), 0.008, "#84405a", bone=FORE_R, both=True, tag="web")
    t0 = wr + d * 0.055 + (-0.008, 0, 0.045)
    t1 = t0 + d * 0.048 + (-0.012, 0, 0.040)
    t2 = t1 + d * 0.042 + (-0.034, 0, 0.004)
    F.add(tube([wr + d * 0.01, t0, t1], [0.022, 0.025, 0.019]), 0.014, OLIVE, **f)
    F.add(cone(t1, t2, 0.0185, 0.0140), 0.007, OLIVE, **f)
    F.add(tube([t2, t2 + d * 0.016 + (-0.020, 0, 0), t2 + d * 0.014 + (-0.044, 0, 0)], [0.0135, 0.0105, 0.0045]), 0.003, "#2a2519", CLAW, FORE_R, both=True, soft=0.0015, tag="claw")
    # a saw of scales down the outer edge of the forearm
    for i in range(6):
        q = el + (wr - el) * (0.08 + 0.15 * i)
        r = 0.020 - 0.0015 * i
        F.add(cone(q + (0.030, 0, -0.050 + 0.004 * i), q + (0.048, 0.016, -0.088 + 0.006 * i), r, 0.007), 0.012, OLIVE, bone=FORE_R, both=True)


def feet(F, H):
    m = (H.leg > 0.5) & (np.abs(H.V0[:, 1] - 0.17) < 0.03) & (H.V0[:, 0] > 0)
    an = H.V[m].mean(0)
    an = V3(an[0], 0.345, an[2])
    ball = V3(an[0] + 0.030, 0.072, 0.045)
    f = dict(bone=SHIN_R, both=True, tag="foot")
    F.add(ellipsoid(an + (0, -0.005, -0.018), (0.054, 0.062, 0.062)), 0.03, OLIVE, **f)                # heel
    F.add(tube([an + (0, 0.03, 0.005), an * 0.5 + ball * 0.5 + (0, 0.012, -0.012), ball], [0.056, 0.048, 0.056]), 0.03, OLIVE, **f)
    F.add(tube([an + (0, 0.24, 0.085), an + (0, 0.11, -0.030), an + (0, -0.03, -0.060)], [0.035, 0.024, 0.026]), 0.022, OLIVE, **f)  # tendon
    F.add(ellipsoid(ball + (0, -0.015, 0.01), (0.078, 0.052, 0.072)), 0.03, OLIVE, **f)
    for deg, long, r in ((-20, 0.92, 0.036), (9, 1.08, 0.038), (40, 0.90, 0.034)):
        u = V3(math.sin(math.radians(deg)), 0, math.cos(math.radians(deg)))
        k1 = ball + u * 0.075 * long + (0, 0.004, 0)
        k2 = ball + u * 0.150 * long + (0, -0.014, 0)
        k3 = ball + u * 0.212 * long + (0, -0.038, 0)
        F.add(tube([ball, k1, k2, k3], [r * 1.05, r, r * 0.85, r * 0.68]), 0.014, OLIVE, **f)
        for q, g in ((k1, 1.10), (k2, 0.96)):
            F.add(ellipsoid(q + (0, 0.004, 0), (r * g, r * g, r * 0.75)), 0.010, OLIVE, **f)
        F.add(tube([k3 - u * 0.012 + (0, 0.004, 0), k3 + u * 0.040 + (0, 0.008, 0), k3 + u * 0.085 + (0, -0.024, 0)], [0.0215, 0.0165, 0.0055]), 0.003, "#2a2519", CLAW, SHIN_R, both=True, soft=0.0015, tag="claw")
    a = an * 0.55 + ball * 0.45 + (-0.045, -0.02, -0.02)  # the hind toe
    F.add(tube([a, a + (-0.025, -0.07, -0.035), a + (-0.030, -0.115, -0.060)], [0.024, 0.021, 0.015]), 0.014, OLIVE, **f)
    F.add(tube([a + (-0.030, -0.112, -0.060), a + (-0.032, -0.135, -0.085), a + (-0.032, -0.150, -0.112)], [0.015, 0.011, 0.005]), 0.003, "#2a2519", CLAW, SHIN_R, both=True, soft=0.0015, tag="claw")


TAIL = [(0, 1.17, -0.06), (0, 1.02, -0.20), (0, 0.80, -0.375), (0, 0.55, -0.555), (0, 0.32, -0.735), (0, 0.15, -0.935), (0, 0.085, -1.17)]


def tail(cell):
    F = Field((-0.22, 0.0, -1.30), (0.22, 1.36, 0.10), cell)
    F.add(tube(TAIL, [0.10, 0.160, 0.146, 0.112, 0.082, 0.054, 0.016]), 0.0, OLIVE, bone=TORSO)
    F.add(tube([p + V3(0.055, 0.012, 0) * (1 - i / 6) for i, p in enumerate(V3(TAIL)[1:5])], [0.09, 0.095, 0.072, 0.045]), 0.04, OLIVE, bone=TORSO, both=True)
    B, r = resample(TAIL[1:], [0.162, 0.148, 0.113, 0.082, 0.054, 0.016])
    T = np.gradient(B, axis=0)
    T /= np.linalg.norm(T, axis=1)[:, None]
    M = np.stack([np.zeros(len(B)), -T[:, 2], T[:, 1]], 1)
    M = np.where(M[:, 1:2] - M[:, 2:3] < 0, -M, M)
    pick = np.arange(3, len(B), 4)
    line = B[pick] + M[pick] * (r[pick] - 0.006)[:, None]
    n = len(pick)
    crest = Crest(line, 0.030 + 0.045 * np.sin(np.linspace(0.12, 1, n) * math.pi), 9, 0.9, 0.03)
    F.add(crest.prim(0.019), 0.012, FIN, HARD, TORSO, tag="fin")
    F.cut(box((0, -0.2, 0), (2, 0.2, 3)), 0.004)
    p = F.mesh("torso")
    P = p.P
    # rings of broad scales, strongest above
    best, s = np.full(len(P), 9.0), np.zeros(len(P))
    L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(B, axis=0), axis=1))])
    for i in range(len(B)):
        q = np.linalg.norm(P - B[i], axis=1) + 0
        g = q < best
        best[g], s[g] = q[g], (L[i] + (P - B[i]) @ T[i])[g]
    ph = s / 0.050 % 1.0
    off = 1 - p.tag("fin")
    under = step(-0.2, -0.8, (p.N * np.array([np.interp(s, L, M[:, j]) for j in range(3)]).T).sum(1))
    d, e, rid = cells(P, 19, 4)
    p.relief(lambda P, N: off * (0.0075 * step(0.0, 0.22, ph) * (1 - 0.7 * ph) + 0.005 * step(0.05, 0.3, e) * (1 - under)) * step(0.02, 0.2, s))
    p.shade()
    c = hide(p, crest, under * 0.85)
    c = mix(c, c * 0.35, off * step(0.16, 0.0, np.minimum(ph, 1 - ph)) * 0.7)
    p.rgb = np.clip(c, 0, 1)
    return p


def build(cell):
    F, H, crest = body(cell)
    p = F.mesh("skinned", H)
    P, N = p.P, p.N
    x, y, z = np.abs(P[:, 0]), P[:, 1], P[:, 2]

    # bones: knees and neck by where the point is, not by the human under it
    W = p.W
    for a, b, s in ((THIGH_L, SHIN_L, -1), (THIGH_R, SHIN_R, 1)):
        leg = W[:, a] + W[:, b]
        low = step(H.J["knee"][1] + 0.10, H.J["knee"][1] - 0.09, y)
        W[:, a], W[:, b] = leg * (1 - low), leg * low
    trunk = W[:, TORSO] + W[:, HEAD]
    neck = V3(0, 2.02, 0.065)
    up = step(-0.10, 0.09, (P - neck) @ V3(0, 0.80, 0.60))
    W[:, HEAD], W[:, TORSO] = trunk * up, trunk * (1 - up)
    arms = np.clip(W[:, ARM_L:FORE_R + 1].sum(1) * 1.4, 0, 1)
    legs = np.clip(W[:, THIGH_L:SHIN_R + 1].sum(1), 0, 1)

    soft = p.mat(SKIN)
    hd, fin = p.tag("head"), p.tag("fin")
    plain = soft * (1 - np.clip(hd + p.tag("frill") + p.tag("throat") + p.tag("web"), 0, 1))
    body_ = (1 - arms) * (1 - legs)
    front = step(0.05, 0.60, N[:, 2])
    wide = np.interp(y, [1.00, 1.15, 1.35, 1.55, 1.72, 1.90, 2.0], [0.04, 0.12, 0.17, 0.21, 0.20, 0.13, 0.11])
    belly = step(0.03, -0.05, x - wide + 0.02 * (fbm(P, 12) - 0.5)) * front * body_ * (1 - up)
    # soft folds across the belly, hanging in the middle, never quite alike
    sag = y + 0.42 * x * x / 0.2 * -1 + 0.030 * (fbm(P, 6, 2, 9) - 0.5)
    ph = sag / 0.074 % 1.0
    fold = belly * step(1.02, 1.12, y) * plain
    p.relief(lambda P, N: fold * (0.015 * np.sin(np.clip(ph, 0, 1) * math.pi) ** 0.7 - 0.007))
    crease = fold * step(0.14, 0.0, np.minimum(ph, 1 - ph))
    # the hide: long overlapping lumps on neck, shoulders and back, round scales on the limbs
    stretch = P * (1, 0.62, 1) + (fbm(P, 5)[:, None] - 0.5) * 0.05
    d1, e1, r1 = cells(stretch, 15, 5)
    d2, e2, r2 = cells(P, 24, 6)
    rough = plain * (1 - belly) * (1 - p.tag("hand")) * (1 - p.tag("claw"))
    back = rough * np.clip(step(0.45, -0.2, N[:, 2]) + arms * step(1.45, 1.6, y) + legs * 0.5 + 0.25, 0, 1)
    p.relief(lambda P, N: back * 0.009 * (step(0.02, 0.34, e1) - 0.5) * (1 - 0.62 * legs) * (1 - 0.4 * arms) + rough * 0.0035 * (1 - p.tag('foot') * 0.7) * step(0.04, 0.30, e2) * (1 - 0.5 * back))
    knob = rough * step(0.36, 0.10, d2) * step(0.72, 0.85, r2) * step(0.2, -0.3, N[:, 2])
    p.relief(lambda P, N: knob * 0.010)
    groove = back * step(0.16, 0.0, e1) * (1 - 0.6 * legs) * (1 - 0.4 * arms) + rough * 0.5 * step(0.12, 0.0, e2)
    # the head: fine plates
    d3, e3, r3 = cells(P, 34, 7)
    plates = hd * soft * step(O[1] + 0.07, O[1] + 0.11, y)
    p.relief(lambda P, N: plates * 0.0035 * step(0.03, 0.30, e3))
    p.shade()

    under = np.clip(belly + p.tag("throat") * 0.8 + (hd * step(-0.2, -0.75, N[:, 1]) * step(O[1] + 0.02, O[1] - 0.02, y)) * 0.7, 0, 1)
    inner = step(0.1, -0.7, N[:, 0] * np.sign(P[:, 0])) * (arms + legs * step(0.75, 0.95, y)) * 0.40
    c0 = p.rgb.copy()
    c = hide(p, crest, np.clip(under + inner, 0, 1))
    c = mix(c, lin("#4a2a20"), crease * 0.55)
    c = mix(c, c * 0.30, np.clip(groove, 0, 1) * 0.65)
    c = mix(c, c * 1.5, p.tag("hand") * soft * 0.45 * step(0.3, 0.7, N[:, 0] * np.sign(P[:, 0]) * 0.5 + 0.5))
    # the head: dark round the eyes and behind them, light snout and jaws with pink
    eye = np.linalg.norm((P * (0, 1, 1) + np.stack([x, 0 * x, 0 * x], 1) - at(0.115, 0.135, 0.185)) / (1, 0.85, 1.25), axis=1)
    snout = hd * step(O[2] + 0.22, O[2] + 0.42, z)
    c = mix(c, lin("#8d8a62") * (0.6 + 0.8 * fbm(P, 22, 3, 4))[:, None], snout * 0.50 * soft)
    c = mix(c, lin(PINK), hd * soft * 0.55 * step(0.45, 0.65, fbm(P, 11, 3, 60)) * step(O[1] + 0.19, O[1] + 0.13, y))
    c = mix(c, lin("#0c100c"), hd * soft * step(0.085, 0.050, eye) * 0.85)
    keep = np.clip(p.tag("gum") + p.tag("tooth") + p.tag("eye") + p.tag("claw"), 0, 1)
    lips = hd * soft * step(0.02, 0.10, np.abs(c0 - lin(OLIVE)).max(1)) * 0.65
    c = mix(c, c0 * (0.7 + 0.6 * fbm(P, 30, 2, 8))[:, None], lips)
    fr = p.tag("frill") * soft
    c = mix(c, lin("#5a2a48") * (0.42 + 1.0 * fbm(P, 18, 3, 50))[:, None] * (1 + 0.9 * np.clip(p.curvature(1), -0.9, 0.5))[:, None], fr * 0.9)
    c = mix(c, lin("#6e3048"), p.tag("web") * 0.85)
    tooth = p.tag("tooth")
    c = mix(c, c0, keep)
    c = mix(c, lin("#b7ae86") * (0.55 + 0.9 * fbm(P, 60, 2, 3))[:, None], tooth * 0.5)
    horn = p.tag("claw")
    c = mix(c, lin("#6b6146"), horn * step(0.35, 0.6, fbm(P, 30, 2, 66)) * 0.5)
    p.rgb = np.clip(c, 0, 1)

    t = tail(cell * 1.3)
    root, end = V3(0, 1.06, -0.20), V3(0, 0.085, -1.17)
    return [p, t], H.meta(height=2.48, hold=[0.18, 1.40, 0.46], two_legs=True, neck=[float(v) for v in neck],
                          tail={"root": [float(v) for v in root], "dir": [float(v) for v in end - root], "length": float(np.linalg.norm(end - root)), "radius": 0.36},
                          uniforms={"gloss": 0.34, "scale_size": 0.016, "scale_depth": 0.55})
