# The Tentaculat: a hovering brain with deep winding folds, a chain of vertebrae in its cleft, one green slit eye above a
# small black beak, red veins spread low around them, and a twisted bundle of green roots trailing below.
from creature_lib import *

CELL = 0.0078
FAR = 2.1
C = V3(0, 1.60, 0)                                   # the brain is a star seen from here: folds are a map of directions
EYE_Y, BEAK_Y = 1.445, 1.175
TAN, LIGHT, CREASE, LOW = "#ab5962", "#f5ad8f", "#381935", "#59263e"
ROOT, ROOT_DARK, ROOT_PALE = "#167477", "#071b19", "#8ee6b2"

_hull = [ellipsoid((0.27, 1.80, -0.04), (0.375, 0.485, 0.540)), ellipsoid((-0.27, 1.80, -0.04), (0.375, 0.485, 0.540)),
         ellipsoid((0, 1.45, 0.02), (0.561, 0.395, 0.466)), ellipsoid((0, 1.25, -0.19), (0.375, 0.240, 0.300))]


def hull(P):
    d = smin(_hull[0](P), _hull[1](P), 0.05)
    return smin(smin(d, _hull[2](P), 0.12), _hull[3](P), 0.06)


def reach(D, f=hull):
    """How far from C the surface of f lies in the directions D."""
    r = np.full(len(D), 1.0)
    for _ in range(40):
        r = r - 0.8 * f(C + D * r[:, None])
    return r


def unit(v):
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)


def cleft_at(P):
    """Sideways distance from the cleft, which wanders a little."""
    return P[:, 0] - 0.016 * np.sin(P[:, 1] * 9 + P[:, 2] * 6) * step(1.5, 1.7, P[:, 1])


def fold_map():
    """Grows the folds: short-range growth against long-range hindrance on the surface leaves a labyrinth of ridges.
    Returns a map (polar angle, azimuth) -> -1 bottom of a furrow .. 1 back of a ridge."""
    n = 6000
    k = np.arange(n) + 0.5
    y, a = 1 - 2 * k / n, 2.399963 * k
    D = np.stack([np.sqrt(1 - y * y) * np.cos(a), y, np.sqrt(1 - y * y) * np.sin(a)], 1)
    S = (C + D * reach(D)[:, None]).astype(np.float32)
    back_low = step(1.50, 1.36, S[:, 1]) * step(-0.08, -0.22, S[:, 2])           # a hindbrain with fine level folds
    wave = np.interp(S[:, 1], [1.1, 1.45, 1.8], [0.131, 0.176, 0.214]) * (1 - 0.32 * back_low)
    s1 = (0.175 * wave).astype(np.float32)
    flat = (1 + 1.6 * back_low).astype(np.float32)
    d2 = (S[:, None, 0] - S[None, :, 0]) ** 2 + (S[:, None, 2] - S[None, :, 2]) ** 2 + ((S[:, None, 1] - S[None, :, 1]) * flat[:, None]) ** 2
    K1 = np.exp(-d2 / (2 * s1[:, None] ** 2)); K1 /= K1.sum(1)[:, None]
    K2 = np.exp(-d2 / (2 * (1.6 * s1[:, None]) ** 2)); K2 /= K2.sum(1)[:, None]
    K = K1 - K2
    u = np.random.default_rng(11).normal(0, 0.5, n).astype(np.float32)
    eye = C + unit(V3(0, EYE_Y, 0.46) - C) * 0.45
    furrow = (np.abs(cleft_at(S)) < 0.026) & ~((S[:, 1] < 1.35) & (S[:, 2] > 0))
    furrow |= np.linalg.norm((S - V3(0, EYE_Y, 0.44)) / (1.15, 1.0, 1.0), axis=1) < 0.135
    furrow |= np.linalg.norm(S - V3(0, BEAK_Y, 0.36), axis=1) < 0.095
    for _ in range(90):
        u = np.tanh(7 * (K @ u) + 0.10)
        u[furrow] = -1
    H, W = 220, 440
    th, ph = np.meshgrid((np.arange(H) + 0.5) / H * np.pi, (np.arange(W) + 0.5) / W * 2 * np.pi, indexing='ij')
    M = np.stack([np.sin(th) * np.sin(ph), np.cos(th), np.sin(th) * np.cos(ph)], -1).reshape(-1, 3)
    Q = (C + M * reach(M)[:, None]).astype(np.float32)
    out = np.zeros(len(Q), np.float32)
    for i in range(0, len(Q), 4000):
        q = Q[i:i + 4000]
        w = np.exp(-((q[:, None, :] - S[None]) ** 2).sum(-1) / (2 * 0.024 ** 2))
        out[i:i + 4000] = (w @ u) / np.maximum(w.sum(1), 1e-6)
    return out.reshape(H, W)


FOLDS = fold_map()


def fold(P):
    q = unit(P - C)
    H, W = FOLDS.shape
    a = np.clip(np.arccos(np.clip(q[:, 1], -1, 1)) / np.pi * H - 0.5, 0, H - 1.001)
    b = (np.arctan2(q[:, 0], q[:, 2]) / (2 * np.pi) % 1.0) * W - 0.5
    i, j = np.floor(a).astype(int), np.floor(b).astype(int)
    f, g = a - i, b - j
    return ((FOLDS[i, j % W] * (1 - g) + FOLDS[i, (j + 1) % W] * g) * (1 - f) +
            (FOLDS[i + 1, j % W] * (1 - g) + FOLDS[i + 1, (j + 1) % W] * g) * f)


def ridge(P):
    """0 in the furrows, 1 on the round backs of the folds."""
    return np.sqrt(np.clip(fold(P) / 1.36 + 0.5, 0, 1))


def brain(P):
    d = hull(P)
    near = np.abs(d) < 0.16
    out = d.copy()
    q = P[near]
    lump = (fbm(q, 5.5, 2, 4) - 0.5) * 0.055 + (fbm(q, 13, 2, 14) - 0.5) * 0.050 - 0.016 * step(0.06, 0.0, np.abs(fbm(q + fbm(q, 8, 2, 3)[:, None] * 0.06, 9, 2, 24) - 0.5))
    x = cleft_at(q)
    deep = np.interp(q[:, 1], [1.45, 1.7, 2.1], [0.0, 0.069, 0.097]) * np.exp(-(x / 0.048) ** 2)
    size = np.interp(q[:, 1], [1.1, 1.5, 1.8], [0.075, 0.107, 0.128])
    out[near] = (d[near] - size * (ridge(q) - 0.55) - lump * ridge(q) + deep) * 0.75
    return out


BRAIN = custom(brain, (-0.75, 0.92, -0.69), (0.75, 2.42, 0.64))


def on_brain(D):
    """Points on the folded surface, smoothed along a line so that veins bridge the furrows."""
    r = reach(D, brain)
    for _ in range(3):
        m = np.convolve(np.pad(r, 1, mode='edge'), [0.25, 0.5, 0.25], 'valid')
        r = np.maximum(m, r * 0.5 + m * 0.5) if len(r) > 2 else r
    return C + D * r[:, None]


def veins(rng):
    """Jagged red branches from the dark spot round the beak: lists of (points, radii)."""
    out = []

    def grow(x, y, ang, width, length, depth):
        pts, rad, n = [(x, y)], [width], max(int(length / 0.030), 2)
        for i in range(n):
            ang += rng.normal(0, 0.42)
            x, y = x + 0.030 * math.cos(ang), y + 0.030 * math.sin(ang)
            pts.append((x, y)); rad.append(width * (1 - 0.65 * (i + 1) / n))
            if depth < 3 and i > 0 and rng.random() < 0.30:
                grow(x, y, ang + rng.choice([-1, 1]) * rng.uniform(0.5, 1.0), rad[-1] * 0.85, length * rng.uniform(0.3, 0.55), depth + 1)
        out.append((pts, rad))
    for a, w, l in ((8, .0125, .46), (172, .0125, .50), (32, .010, .34), (150, .010, .36), (-22, .011, .36), (200, .011, .34), (-58, .009, .24), (238, .009, .24), (14, .009, .30)):
        a = math.radians(a)
        grow(0.075 * math.cos(a), BEAK_Y + 0.02 + 0.065 * math.sin(a), a, w, l, 0)
    return out


def fluted(points, radii, n, amp, twist):
    """A tentacle with n lengthwise cords winding round it, as several shapes with small boxes."""
    p, r = resample(points, radii, 5)
    T = unit(np.gradient(p, axis=0))
    u = np.cross(T[0], (0.3, 0.1, 1.0)); u /= np.linalg.norm(u)
    U, L = [], np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))])
    for i in range(len(p)):
        u = u - (u @ T[i]) * T[i]; u /= np.linalg.norm(u)
        U.append(u)
    prims = []
    for s in range(0, len(p) - 1, 6):
        e = min(s + 6, len(p) - 1)

        def f(P, s=s, e=e):
            best, ang, rr = np.full(len(P), 1e9), np.zeros(len(P)), np.ones(len(P))
            for i in range(s, e):
                ab = p[i + 1] - p[i]
                t = np.clip(((P - p[i]) @ ab) / (ab @ ab), 0, 1)
                q = P - p[i] - t[:, None] * ab
                R = r[i] + (r[i + 1] - r[i]) * t
                d = np.linalg.norm(q, axis=1) - R
                m = d < best
                a = np.arctan2(q @ np.cross(T[i], U[i]), q @ U[i]) + twist * (L[i] + t * (L[i + 1] - L[i]))
                best, ang, rr = np.where(m, d, best), np.where(m, a, ang), np.where(m, R, rr)
            return (best - amp * rr * (np.abs(np.cos(ang * n / 2)) - 0.6)) * 0.85
        lo, hi = p[s:e + 1].min(0) - r[s:e + 1].max() * 1.2, p[s:e + 1].max(0) + r[s:e + 1].max() * 1.2
        prims.append(custom(f, lo, hi))
    return prims


def eye(cell):
    """The eye: a big green ball with a level slit, in a diamond of thick green lids."""
    z = C[2] + (reach(unit(V3(0, EYE_Y, 0.46) - C)[None])[0]) * unit(V3(0, EYE_Y, 0.46) - C)[2]
    E = V3(0, EYE_Y, z - 0.055)
    F = Field((-0.31, EYE_Y - 0.25, z - 0.16), (0.31, EYE_Y + 0.27, z + 0.17), cell * 0.62)
    lid = dict(mat=SKIN, tag="lid", soft=0.002)
    pts = {1: [(0.178, -0.006, -0.040), (0.092, 0.066, 0.018), (0.0, 0.136, 0.030), (-0.092, 0.066, 0.018), (-0.178, -0.006, -0.040)],
           -1: [(0.170, 0.0, -0.030), (0.088, -0.066, 0.016), (0.0, -0.128, 0.018), (-0.088, -0.066, 0.016), (-0.170, 0.0, -0.030)]}
    for s in (1, -1):
        path = [V3(a*1.26, EYE_Y + b*1.16, z + c + .018) for a, b, c in pts[s]]
        F.add(tube(path, [0.007, 0.010, 0.012, 0.010, 0.007]), 0.006, "#3d8a4e", **lid)
        for i, (up, back, r) in enumerate(((0.020, 0.010, 0.015), (0.044, 0.030, 0.017), (0.068, 0.056, 0.018))):   # folds of the lid
            F.add(tube([q + (0, up * s, -back) for q in path], [r * 0.6, r, r * 1.15, r, r * 0.6]), 0.007, "#23573a", **lid)
    F.add(ellipsoid(E, (0.195, 0.160, 0.143)), 0.0, "#5fae4a", GLASS, tag="eye", soft=0.001)
    # only what looks out of the brain
    F.keep(custom(lambda P: (z - 0.12) - P[:, 2], (-1, 0, -1), (1, 3, 1)))
    return F.mesh("torso"), E


def join(a, b):
    """Two finished surfaces as one piece."""
    tags = {t: np.concatenate([a.tag(t), b.tag(t)]) for t in {*a.tags, *b.tags}}
    a.T = np.vstack([a.T, b.T + len(a.P)])
    for k in ("P", "N", "rgb", "mats", "W", "ao"):
        setattr(a, k, np.concatenate([getattr(a, k), getattr(b, k)]))
    a.tags = tags
    return a


def torso(cell):
    F = Field((-0.76, 0.90, -0.70), (0.76, 2.46, 0.66), cell)
    F.add(BRAIN, 0.0, TAN, SKIN, tag="brain")
    # where the roots grow out of the underside
    rng = np.random.default_rng(5)
    for i in range(11):
        a = i / 11 * math.tau + 0.2
        q = lambda r, y: V3(r * math.sin(a + (1.2 - y) * 1.5), y, r * math.cos(a + (1.2 - y) * 1.5) - 0.06)
        R = rng.uniform(0.20, 0.27)
        F.add(tube([q(R, 1.125 + 0.10 * (R - 0.2)), q(R * 0.72, 1.055), q(0.100, 0.99), q(0.080, 0.92)], [max(0.010, cell * 0.8), 0.026, 0.032, 0.026]), 0.018, ROOT, tag="root")
    lids, E = eye(cell)
    F.cut(ellipsoid((0, EYE_Y, E[2] + 0.10), (0.197, 0.150, 0.116)), 0.03, "#1c1512", WET)
    # the beak, black and shut, in a ring of puckered flesh
    D = unit(V3(0, BEAK_Y, 0.40) - C)
    b = C + D * reach(D[None])[0]
    F.cut(ellipsoid(b + D * 0.01, (0.082, 0.070, 0.06)), 0.02, "#160a0a", WET, tag="maw")
    F.add(tube([b + (0, 0.045, -0.06), b + (0, 0.030, 0.025), b + (0, -0.010, 0.066), b + (0, -0.052, 0.058)], [0.044, 0.040, 0.024, 0.006]), 0.004, "#1d1a1c", CLAW, tag="beak", soft=0.002)
    F.add(tube([b + (0, -0.050, -0.05), b + (0, -0.046, 0.010), b + (0, -0.034, 0.040)], [0.026, 0.020, 0.006]), 0.0, "#2a2524", CLAW, tag="beak", soft=0.002)
    for pts, rad in veins(np.random.default_rng(23)):
        D = unit(np.array([[x, y, 0.45 * math.sqrt(max(1 - (x / 0.62) ** 2, 0.05))] for x, y in pts]) - C)
        p = on_brain(D) + D * 0.007
        F.add(tube(p, [max(r, 0.75 * cell) for r in rad]), 0.006, "#8e0f0c", WET, tag="vein", soft=0.002)
    # vertebrae in the cleft, from the brow over the crown to the nape
    n = 13
    for i in range(n):
        a = math.radians(np.interp(i, [0, n - 1], [81, -100]))   # 90 = forward, 0 = up
        d0 = V3(0, math.cos(a), math.sin(a))
        r = reach(d0[None])[0]
        c = C + d0 * (r + 0.036)
        c[0] = float(-cleft_at(c[None])[0])
        t = V3(0, -math.sin(a), math.cos(a))                     # along the chain
        g = 0.85 + 0.25 * math.sin(i * 2.4)
        F.add(cone(c - t * 0.028 * g, c + t * 0.028 * g, 0.036 * g, 0.029 * g), 0.0, "#8d8b68", CLAW, tag="bone", soft=0.002)
        F.add(cone(c + d0 * 0.018 + t * 0.008, c + d0 * 0.046 - t * 0.016, 0.018 * g, 0.009), 0.012, "#a5a27c", CLAW, tag="bone", soft=0.002)
        for s in (-1, 1):
            F.add(cone(c + (s * 0.015, 0, 0), c + (s * 0.060 * g, 0, 0) - d0 * 0.012 - t * 0.010, 0.014, 0.008), 0.012, "#7d7a58", CLAW, tag="bone", soft=0.002)
    return F.mesh("torso"), lids, E


def roots(cell, side):
    s = 1 if side == "right" else -1
    rng = np.random.default_rng(31 if s > 0 else 47)
    F = Field((-0.75, 0.02, -0.95), (0.75, 1.20, 0.35), cell * 0.95)
    thin = 0.8 * cell
    for i in range(5):
        a0 = s * (0.35 + i * 0.62)                     # round the stalk, front to back
        r0, r1 = rng.uniform(0.085, 0.13), rng.uniform(0.30, 0.54)
        low, back = rng.uniform(0.06, 0.33), rng.uniform(0.21, 0.61)
        pts, rad = [], []
        w = rng.uniform(0.048, 0.069)
        wob = rng.uniform(0, 6.28, 4)
        for k in range(11):
            t = k / 10
            y = 1.16 + (low - 1.16) * t ** 0.92
            turn = a0 + 2.1 * min(t, 0.5) + 0.5 * t    # both halves wind the same way
            r = r0 * (1 - 0.35 * math.sin(math.pi * min(t / 0.45, 1))) + (r1 - r0) * max(t - 0.25, 0) ** 1.3 / 0.69
            kink = 0.045 * t
            pts.append(V3(r * math.sin(turn) + kink * math.sin(t * 13 + wob[0]), y + 0.03 * t * math.sin(t * 15 + wob[1]),
                          r * math.cos(turn) * 0.8 - 0.06 - back * max(t - 0.15, 0) ** 1.6 + kink * math.sin(t * 11 + wob[2])))
            rad.append(max(w * (1 - t) ** 0.8 * (1 + 0.12 * math.sin(t * 22 + wob[3])) + 0.006, thin))
        for q in fluted(pts, rad, 4, 0.30, 9.0 * (1 if i % 2 else -1) + 6):
            F.add(q, 0.005, ROOT, tag="root")
        for at in rng.choice([5, 6, 7], 1 + i % 2, replace=False):   # rootlets fork off
            d = unit(pts[at + 1] - pts[at])
            side_d = unit(np.cross(d, rng.normal(0, 1, 3)))
            L = rng.uniform(0.22, 0.42)
            b = [pts[at] + d * L * t + side_d * L * 0.6 * t ** 0.8 + rng.normal(0, 0.022, 3) * (t > 0) for t in (0, 0.25, 0.5, 0.75, 1)]
            for q in b:
                q[1] = max(q[1], 0.06)
            F.add(tube(b, [max(v, thin) for v in (rad[at] * 0.75, rad[at] * 0.6, 0.013, 0.010, 0.006)]), 0.018, ROOT, tag="root")
    # Two recurved feeding arms frame the face and uncurl below the central bundle.
    for i in range(2):
        points = []
        for t in np.linspace(0, 1, 19):
            a = t * 3.85 + i * 0.42
            points.append(V3(s * (0.16 + (0.46 - i * .14) * math.sin(a*.84)), 1.14 - (.43 + i*.21) * (1-math.cos(a))*.5 - t*.22,
                             0.002 + .23 * math.sin(t*2.7) - i*.29))
        F.add(tube(points, np.linspace(.073,.012,len(points)).tolist()), .013, ROOT, tag="root")
        for j in range(4, 17, 2):
            F.add(ellipsoid(points[j] + (0,0,.045-.002*j), (.032,.028,.019)), .004, "#96e5a3", WET, tag="sucker")
    return F.mesh(side + "_leg", drop=0.02)


def paint_root(p, c, where, k=None):
    P = p.P
    k = p.curvature(1) if k is None else k
    t = step(0.95, 0.25, P[:, 1])
    g = mix(lin(ROOT_DARK), lin(ROOT), np.clip(0.55 + 0.9 * (fbm(P, 7, 3, 6) - 0.4) + 0.5 * k, 0, 1))
    g = mix(g, lin(ROOT_PALE), np.clip(step(0.05, 0.55, k) * 0.65, 0, 1))
    g = mix(g, lin("#39705a"), step(0.50, 0.70, fbm(P * (1, 0.2, 1), 45, 3, 18)) * 0.45)                  # fibres along the root
    g = mix(g, lin("#6cdcc2"), step(0.35, 0.95, t * 0.75 + 0.55 * (fbm(P, 9, 3, 16) - 0.5)) * 0.45)     # yellowing tips
    g = mix(g, lin(ROOT_DARK), step(0.0, -0.55, k) * 0.60)
    return mix(c, g, where)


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


def paint(b, E):
    P, N = b.P, b.N
    c, h, k = b.rgb, ridge(P), b.curvature(2)
    br = np.clip(b.tag("brain"), 0, 1)
    # the brain: peach backs, brown flanks, near-black furrows, all darker and redder towards the underside
    low = step(1.62, 1.12, P[:, 1] + 0.22 * (fbm(P, 4, 3, 8) - 0.5))
    tone = fbm(P, 4.5, 4, 21)
    g = mix(lin(TAN), lin(LIGHT), np.clip(step(0.55, 1.0, h) * (0.25 + 1.1 * tone), 0, 1))
    g = mix(g, lin("#b5756a"), step(0.50, 0.70, fbm(P, 3.2, 3, 41)) * 0.45)
    g = mix(g, lin(LOW), low * 0.88)
    g = mix(g, lin("#6a4030"), step(0.55, 0.75, fbm(P, 12, 3, 5)) * 0.35)
    thread = np.abs(fbm(P + fbm(P, 9, 2, 2)[:, None] * 0.05, 10, 3, 33) - 0.5)       # fine blood vessels
    g = mix(g, lin("#7a2420"), step(0.020, 0.006, thread) * step(0.35, 0.7, h) * 0.50)
    g = mix(g, lin(CREASE), np.clip(step(0.62, 0.05, h) * 0.92 + step(-0.1, -0.7, k) * 0.35, 0, 0.95))
    g = g * (1 + 0.30 * np.clip(k, 0, 1) * h)[:, None]
    c = mix(c, g, br)
    c = paint_root(b, c, step(0.3, 0.8, b.tag("root")), k)
    # lids: lighter edge, dark wrinkles
    ld = b.tag("lid")
    lc = mix(lin("#0f3023"), lin("#4f9459"), np.clip(0.42 + 1.0 * k + 0.5 * (fbm(P * (3, 0.6, 1), 26, 2, 3) - 0.5), 0, 1))
    c = mix(c, lc, ld)
    bone = b.tag("bone")
    c = mix(c, mix(lin("#3f3c2a"), lin("#b9b692"), np.clip(0.55 + 0.7 * k + 0.5 * (fbm(P, 30, 2) - 0.5), 0, 1)), bone)
    c = mix(c, c * (0.75 + 0.9 * np.clip(k, 0, 1))[:, None], b.tag("vein"))
    # the eye: streaks round a level slit
    e = step(0.4, 0.6, b.tag("eye"))
    q = (P - E) / (0.195, 0.160, 0.143)
    ang, rad = np.arctan2(q[:, 1], q[:, 0]), np.hypot(q[:, 0], q[:, 1])
    streak = noise(np.stack([np.cos(ang) * 5, np.sin(ang) * 5, rad * 1.2], 1), 1.6, 3)
    ic = mix(lin("#10ce99"), lin("#e8ff77"), np.clip(step(0.75, 0.15, rad) * 0.75 + 0.6 * (streak - 0.45), 0, 1))
    ic = mix(ic, lin("#0c3524"), step(0.58, 0.82, rad))
    slit = np.abs(q[:, 1]) - 0.155 * np.sqrt(np.clip(1 - (q[:, 0] / 0.74) ** 2, 0, 1))
    ic = mix(ic, lin("#020303"), step(0.045, 0.0, slit))
    c = mix(c, ic, e)
    b.rgb = np.clip(c, 0, 1)


def build(cell):
    b, lids, E = torso(cell)
    r, l = roots(cell, "right"), roots(cell, "left")
    for q in (r, l):
        q.shade((b,), reach=0.35)
        q.rgb = np.clip(paint_root(q, q.rgb, np.ones(len(q.P))), 0, 1)
    b.shade((r, l), reach=0.30)
    lids.shade((b,), reach=0.15)
    for q in (b, lids):
        paint(q, E)
    far = cell > 1.6 * CELL
    lids, = thinned([lids], 4500 if far else 60000)          # on their own: the rim of the slit must stay sharp
    b, r, l = thinned([b, r, l], 30000 if far else 285000)
    return [join(b, lids), r, l], {
        "height": 2.35, "shoulder": [0, 1.0, 0], "elbow": [0, 1.0, 0], "palm": [0, 1.0, 0], "hip": [0.08, 1.02, 0],
        "hold": [0, 1.0, 0], "uniforms": {"gloss": 0.71, "pore_size": 0.007, "pore_depth": 0.22, "skin_glow": 0.12}}
