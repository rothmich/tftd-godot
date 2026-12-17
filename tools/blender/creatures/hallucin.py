# The Hallucinoid after its painting: a jellyfish two tiles wide. Under a clear, ribbed bell sits a heap of swollen orange
# and pink lobes; below it a knot of golden flesh from which eight thick arms curl out, wrinkled above, with suckers and a
# pale fold below. Thin bluish threads hang between them. The arms of each side are the rig's two legs.
from creature_lib import *

CELL = 0.0192
FAR = 3.45
ORANGE, ROSE, GOLD, RUST, THREAD = "#b8571a", "#b86a4a", "#b87410", "#4a1c08", "#7fb4c4"
HIP = V3(0.55, 1.32, 0.0)
_rng = np.random.RandomState(7)


def lobes():
    """The heap: swollen cells packed on a flattened dome, bigger on top, none like its neighbour."""
    got = []
    n = 52
    for i in range(n):
        f = (i + 0.5) / n
        up = 1 - 1.45 * f                    # from the crown to below the widest place
        r = math.sqrt(max(0.0, 1 - up * up))
        a = i * 2.39996 + 0.35 * _rng.rand()
        c = V3(1.00 * r * math.cos(a), 1.66 + 0.44 * up, 0.96 * r * math.sin(a))
        s = (0.300 - 0.105 * f) * (0.74 + 0.52 * _rng.rand())
        got.append((c, s * V3(0.95 + 0.25 * _rng.rand(), 0.80 + 0.2 * _rng.rand(), 0.95 + 0.25 * _rng.rand())))
    return got


def arm_path(i, s):
    """Course of an arm (right side: s = 1): out of the knot, down, and up again at the curled tip."""
    ang = (22, 64, 112, 157)[i] + (0, 5)[s < 0]
    L = (1.00, 1.12, 0.96, 1.06)[i]
    a = math.radians(ang)
    u, v = V3(math.sin(a), 0, math.cos(a)), V3(math.cos(a), 0, -math.sin(a))
    curl = (1, -1, 1, -1)[i] * (1 if s > 0 else 0.8)
    # (outward, height, sideways): shoulder, elbow, sag, swing, curled tip
    course = [[(0.30, 1.28, 0), (0.58, 1.36, 0.02), (0.86, 1.24, 0.12), (0.98, 0.94, 0.16), (0.98, 0.62, 0.02), (1.12, 0.38, -0.16), (1.34, 0.36, -0.20), (1.50, 0.50, -0.08), (1.46, 0.66, 0.04), (1.34, 0.67, 0.08)],
              [(0.30, 1.24, 0), (0.60, 1.20, 0.06), (0.88, 1.06, 0.14), (1.04, 0.80, 0.06), (1.02, 0.50, -0.12), (1.12, 0.26, -0.22), (1.32, 0.15, -0.10), (1.50, 0.21, 0.08), (1.54, 0.35, 0.18), (1.46, 0.43, 0.22)],
              [(0.30, 1.30, 0), (0.60, 1.40, 0.04), (0.92, 1.32, -0.02), (1.12, 1.08, -0.16), (1.12, 0.78, -0.22), (1.24, 0.56, -0.04), (1.44, 0.53, 0.16), (1.58, 0.67, 0.16), (1.54, 0.82, 0.04), (1.42, 0.84, 0.00)],
              [(0.30, 1.22, 0), (0.54, 1.12, -0.06), (0.74, 0.90, -0.10), (0.80, 0.62, 0.04), (0.86, 0.36, 0.20), (1.04, 0.18, 0.18), (1.26, 0.17, 0.00), (1.40, 0.28, -0.14), (1.36, 0.42, -0.22), (1.25, 0.45, -0.22)]][(i + (s < 0) * 2) % 4]
    P = np.array([u * (0.30 + (o - 0.30) * L) + v * (w * curl) + V3(0, y, 0) for o, y, w in course])
    P[:, 0] = np.maximum(P[:, 0], 0.17 * step(0.2, 0.9, np.arange(len(P)) / 2.0) + 0.02)
    R = np.array([0.215, 0.225, 0.205, 0.178, 0.150, 0.118, 0.086, 0.058, 0.038, 0.022])
    return P * (s, 1, 1), R


def body(cell):
    F = Field((-1.75, 0.45, -1.75), (1.75, 2.42, 1.75), cell)
    F.add(ellipsoid((0, 1.62, 0), (0.98, 0.38, 0.94)), 0.0, ORANGE, SKIN, tag="heap")
    for c, r in HEAP:
        F.add(ellipsoid(c, r), 0.022, ORANGE, SKIN, tag="heap")
    # the knot below: lumps between the roots of the arms
    F.add(ellipsoid((0, 1.20, 0), (0.64, 0.34, 0.62)), 0.05, GOLD, SKIN, tag="knot")
    rng = np.random.RandomState(3)
    for i in range(30):
        f = (i + 0.5) / 30
        a, up = i * 2.39996, 0.45 - 1.40 * f
        r = math.sqrt(1 - up * up)
        c = V3(0.68 * r * math.cos(a), 1.18 + 0.34 * up, 0.66 * r * math.sin(a))
        F.add(ellipsoid(c, (0.12 + 0.09 * rng.rand(), 0.10 + 0.07 * rng.rand(), 0.12 + 0.09 * rng.rand())), 0.022, GOLD, SKIN, tag="knot")
    # the mouth, puckered, in the middle underneath
    F.add(torus((0, 0.850, 0), (0, 1, 0), 0.125, 0.055), 0.04, "#a8604a", SKIN, tag="knot")
    F.cut(cone((0, 0.70, 0), (0, 0.98, 0), 0.090, 0.04), 0.03, "#1a0705", WET)
    # threads from the hem of the bell
    for i in range(11):
        a = math.radians(i * 32.7 + 14 * rng.rand())
        rr, top, n = 1.585, HEM(a) + 0.03, 12
        end = 0.34 + 0.50 * rng.rand()
        pts = []
        for j in range(n + 1):
            f = j / n
            b = a + 0.055 * math.sin(f * 6.5 + i * 2.1) * min(1, 2 * f) + 0.02 * math.sin(f * 15 + i) * f
            q = rr - 0.20 * f + 0.06 * math.sin(f * 7 + i) * min(1, 2 * f)
            pts.append((q * math.sin(b), top + (end - top) * f, q * math.cos(b)))
        F.add(tube(pts, np.maximum(0.019 * (1 - 0.3 * np.linspace(0, 1, n + 1)), (0.95 if cell < 0.04 else 0.8) * cell)), 0.0, THREAD, WET, tag="thread", soft=0.003)
    return F.mesh("torso", drop=0.0004)


def arms(cell, side):
    s = 1 if side == "right" else -1
    F = Field((-0.10, 0.02, -1.72) if s > 0 else (-1.74, 0.02, -1.72), (1.74, 1.66, 1.72) if s > 0 else (0.10, 1.66, 1.72), cell)
    data = []
    for i in range(4):
        P, R = arm_path(i, s)
        q, r = resample(P, R)
        data.append((q, r))
        ph = i * 2.1 + s

        def fn(X, q=q, r=r, ph=ph):
            # a limb that bulges and tightens along its length, ringed by folds
            best, along = np.full(len(X), 1e9), np.zeros(len(X))
            length = 0.0
            for j in range(len(q) - 1):
                ab = q[j + 1] - q[j]
                l = np.linalg.norm(ab)
                t = np.clip(((X - q[j]) @ ab) / (l * l), 0, 1)
                d = np.linalg.norm(X - q[j] - t[:, None] * ab, axis=1) - (r[j] + (r[j + 1] - r[j]) * t)
                near = d < best
                best, along = np.where(near, d, best), np.where(near, length + t * l, along)
                length += l
            bulge = 0.013 * np.sin(along * 9 + ph) + 0.005 * np.sin(along * 23 + 2 * ph)
            return best - bulge * step(length, length - 0.5, along)
        pr = tube(P, R)
        F.add(Prim(fn, pr.lo - 0.03, pr.hi + 0.03), 0.045, GOLD, SKIN, tag="arm")
        # suckers in two rows along the underside, and lumps at the root
        n = len(q)
        rng = np.random.RandomState(40 + i * 2 + (s > 0))
        for j in range(n // 5, n - 4):
            t = q[j + 1] - q[j - 1]
            t = t / np.linalg.norm(t)
            down = DOWN(q[j], t)
            w = np.cross(t, down)
            for k in (-1, 1):
                if (j + (k > 0)) % 2:
                    continue
                d = down + k * 0.55 * w
                d = d / np.linalg.norm(d)
                a = q[j] + d * r[j] * 0.93
                R1 = max(0.018, 0.30 * r[j]) * (0.85 + 0.3 * rng.rand())
                F.add(cylinder(a - d * 0.02, a + d * R1 * 0.45, R1, 0.010), 0.016, "#c89a6a", SKIN, tag="sucker", soft=0.003)
                if R1 > 0.024:
                    F.cut(ellipsoid(a + d * R1 * 0.50, (R1 * 0.55,) * 3), 0.008, "#5a2410", WET, tag="cup")
        for j in range(5):
            c = q[2 + j * 2] + (rng.rand(3) - 0.5) * 0.18 + (0, 0.07, 0)
            F.add(ellipsoid(c, 0.085 + 0.05 * rng.rand(3)), 0.05, GOLD, SKIN, tag="arm")
    # threads
    rng = np.random.RandomState(90 + (s > 0))
    for i in range(9):
        a = math.radians(12 + i * 19.5 + 6 * rng.rand())
        r0 = (0.62, 0.86, 0.48)[i % 3]
        y = 1.30 - 0.05 * (i % 3)
        pts = [V3(r0 * math.sin(a), y, r0 * math.cos(a))]
        steps = 9
        end = 0.14 + 0.30 * rng.rand()
        for j in range(1, steps + 1):
            f = j / steps
            out = r0 + 0.50 * f + 0.10 * math.sin(f * 9 + i * 1.7)
            b = a + 0.16 * math.sin(f * 8 + i * 2.3) * f
            pts.append(V3(max(0.03, out * math.sin(b)), y + (end - y) * f, out * math.cos(b)))
        k = np.linspace(0, 1, len(pts))
        F.add(tube(np.array(pts) * (s, 1, 1), np.maximum(0.020 * (1 - 0.35 * k), (0.95 if cell < 0.04 else 0.8) * cell)), 0.012, THREAD, WET, tag="thread", soft=0.003)
    p = F.mesh(side + "_leg")
    p.courses = data
    return p


def DOWN(q, t):
    """The underside of an arm: away from the sky, or inward where it stands upright."""
    d = V3(0, -1, 0) - V3(q[0], 0, q[2]) / max(0.1, math.hypot(q[0], q[2])) * 0.55
    d = d - (d @ t) * t
    return d / np.linalg.norm(d)


def HEM(a):
    """Height of the wavy hem of the bell at angle a."""
    return 1.235 + 0.060 * np.cos(a * 16 + 0.5 * np.sin(a * 3)) + 0.045 * np.sin(a * 5 + 0.8) + 0.035 * np.sin(a * 2)


def calm(p, where):
    """Fills sharp slits a little: the shader draws sparks where the normals of the two walls cancel out."""
    for _ in range(15):
        n = [p.N[p.T[:, j]] for j in range(3)]
        bad = np.minimum((n[0] * n[1]).sum(1), np.minimum((n[1] * n[2]).sum(1), (n[2] * n[0]).sum(1))) < 0.05
        bad &= where[p.T].min(1) > 0.5
        if not bad.any():
            break
        m = np.zeros(len(p.P))
        m[p.T[bad]] = 1
        p.P = p.P + (p.smooth_values(p.P) - p.P) * np.clip(p.smooth_values(m, 2) * 3, 0, 1)[:, None] * 0.7
        p.renormal()


def bell(cell):
    F = Field((-1.80, 0.95, -1.80), (1.80, 2.60, 1.80), max(cell * 2.0, 0.052))

    def fn(P):
        a, r = np.arctan2(P[:, 0], P[:, 2]), np.hypot(P[:, 0], P[:, 2])
        y = P[:, 1]
        # full in the crown, flaring a little at the skirt
        R = np.stack([r / 1.70, np.maximum(y - 1.56, 0) / 0.93], 1)
        k = np.linalg.norm(R, axis=1)
        d = (k - 1) * 1.05 * np.where(k > 0.5, 1, 1)
        low = y < 1.56
        d = np.where(low, r - 1.70 + 0.30 * (1.56 - y) ** 1.5 + 0.02 * np.sin(a * 16) * step(1.5, 1.2, y), d)
        rib = np.abs(np.sin(a * 8 + 0.25 * np.sin(a * 3)))
        d = d + 0.040 * (1 - rib) ** 2.0 * step(0.12, 0.7, r) - 0.016 * np.sin(a * 3 + 1.0) * step(0.2, 1.4, r)
        edge = HEM(a)
        return smax(d, edge - y, 0.05)
    F.add(custom(fn, (-1.76, 0.98, -1.76), (1.76, 2.55, 1.76)), 0.0, "#bfe4ee", GLASS)
    return F.mesh("shell")


def paint(p, others=()):
    P = p.P
    heap, knot = p.tag("heap"), p.tag("knot")
    arm = p.tag("arm")
    flesh = np.clip(heap + knot + arm, 0, 1)
    # wrinkles across the arms, blisters and fine folds on the heap
    if p.slot != "torso":
        q = np.vstack([c[0] for c in p.courses])
        t = np.vstack([np.gradient(c[0], axis=0) for c in p.courses])
        t /= np.linalg.norm(t, axis=1)[:, None]
        run = np.concatenate([np.r_[0, np.cumsum(np.linalg.norm(np.diff(c[0], axis=0), axis=1))] + 7 * i for i, c in enumerate(p.courses)])
        tree = KDTree(len(q))
        for i, v in enumerate(q):
            tree.insert(v, i)
        tree.balance()
        idx = np.array([tree.find(v)[1] for v in P])
        along = run[idx] + ((P - q[idx]) * t[idx]).sum(1)
        under = ((P - q[idx]) * np.array([DOWN(a, b) for a, b in zip(q, t)])[idx]).sum(1)
        under = step(-0.02, 0.07, under)
        wr = fbm(P, 6, 3, 5) * 2.2
        ring = np.abs(np.sin(along * 25 + wr * 4))
        fold = (1 - ring) ** 2 * step(0.47, 0.66, fbm(P, 4, 3, 9)) * arm * (1 - 0.6 * under)
        p.relief(lambda P, N: -0.014 * fold + 0.024 * (fbm(P, 6, 3, 12) - 0.5) * arm)
    else:
        under = step(0.1, -0.7, p.N[:, 1]) * knot
        fold = np.abs(fbm(P, 2.6, 4, 5) - 0.5) * 2
        fold = step(0.045, 0.005, fold) * step(0.52, 0.68, fbm(P, 3, 2, 9))
        p.relief(lambda P, N: -0.012 * fold * flesh + 0.030 * (fbm(P, 7, 3, 12) - 0.5) * flesh)
    calm(p, flesh)
    p.shade(others, reach=0.7)
    P, N, k = p.P, p.N, p.curvature(3)
    tone, fine = fbm(P, 3.2, 4, 21), fbm(P, 17, 4, 22)
    # heap: rose and orange with yellow bosses; knot and arms: gold above, rust in the folds, rosy below
    h = mix(lin("#7c2c0a"), lin("#a84a1e"), step(0.30, 0.68, tone))
    h = mix(h, lin("#a65f4c"), step(0.50, 0.72, fbm(P, 2.6, 3, 25)) * 0.6)
    proud = ellipsoid((0, 1.60, 0), (1.12, 0.60, 1.08))(P)  # how far a lobe stands out of the heap
    h = mix(h, lin("#5e1f0c"), step(0.04, -0.07, proud) * 0.75)
    h = mix(h, lin("#d8982e"), step(0.06, 0.17, proud + 0.22 * (fbm(P, 5, 3, 28) - 0.5)) * step(0.0, 0.7, N[:, 1]) * 0.50)
    boss = np.clip(step(0.10, 0.55, k) * 0.6 + step(0.2, 0.9, N[:, 1]) * 0.25, 0, 1)
    h = mix(h, lin("#dc9a30"), boss * (0.35 + 0.65 * step(0.35, 0.60, fbm(P, 5, 3, 27))))
    g = mix(lin("#8a3a08"), lin("#b86c0e"), step(0.30, 0.62, tone + 0.14 * N[:, 1]))
    g = mix(g, lin("#d2a02a"), step(0.15, 0.6, k) * step(0.4, 0.6, fine) * 0.7)
    g = mix(g, lin("#b06a48"), np.clip(under, 0, 1) * 0.65)
    c = p.rgb
    c = mix(c, h * (0.66, 0.58, 0.52), heap)  # the veil of the bell makes it paler again
    c = mix(c, g, np.clip(knot + arm, 0, 1))
    c = mix(c, c * 0.40, np.clip(fold, 0, 1) * flesh)
    spot = step(0.60, 0.70, fbm(P, 8, 4, 31)) * step(0.3, 0.55, fbm(P, 2, 2, 33))
    c = mix(c, lin("#6a240c"), spot * 0.35 * flesh)
    vein = step(0.020, 0.006, np.abs(fbm(P, 4.5, 4, 41) - 0.5)) * step(0.45, 0.65, fbm(P, 2.2, 2, 43))
    c = mix(c, lin("#5c1526"), vein * 0.55 * flesh)
    c = mix(c, lin(RUST), np.clip(-k * 1.3, 0, 1) * 0.75 * flesh)
    c = mix(c, lin("#2c0f06"), step(0.60, 0.15, p.ao) * 0.6 * flesh)
    c = c * (0.80 + 0.4 * fine)[:, None]
    th = p.tag("thread")
    c = mix(c, mix(lin("#7fb2c2"), lin("#c4dde0"), step(1.2, 0.5, P[:, 1])), th)
    p.rgb = np.clip(c, 0, 1)
    return p


HEAP = lobes()


def build(cell):
    b, r, l, s = body(cell), arms(cell, "right"), arms(cell, "left"), bell(cell)
    paint(b, (r, l)); paint(r, (b,)); paint(l, (b,))
    return [b, r, l, s], {
        "height": 2.55, "shoulder": [0, 1, 0], "elbow": [0, 1, 0], "palm": [0, 1, 0], "hip": [float(v) for v in HIP],
        "hold": [0, 1, 0], "has_neck": False, "shell_tint": [0.55, 0.80, 0.90],
        "uniforms": {"gloss": 0.7, "pore_size": 0.013, "pore_depth": 0.30, "skin_glow": 0.25, "rim_strength": 0.10}}
