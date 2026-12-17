# The Deep One: a heavy, hunched humanoid without a head. The back arches over into a dome with a row of amber nodules;
# under its front edge sit two red eyes in a dark band between a yellow brow and grey rings, and from the rings hangs a
# pink fleshy trunk, his weapon. Ragged skin hangs from the dome, blue fins stand at the flanks, shins and flippers are amber.
from creature_lib import *

CELL, FAR = 0.0095, 3.1
GREEN, DARK, PALE, AMBER, PINK = "#2a5c30", "#09262c", "#788a3c", "#a06018", "#8a4650"


def web(a, b, thick, reach=0.95, hollow=0.35, n=5):
    """The skin between two curved rays (point rows a, b): a thin sheet whose free border is hollow."""
    a, b = np.asarray(a, float), np.asarray(b, float)

    def on(p, t):
        s = np.clip(t, 0, 1) * (len(p) - 1)
        i = min(int(s), len(p) - 2)
        return p[i] + (p[i + 1] - p[i]) * (s - i)
    G = []
    for u in np.linspace(0, 1, n):
        r = reach - hollow * math.sin(math.pi * u)
        G.append([on(a, v * r) * (1 - u) + on(b, v * r) * u for v in np.linspace(0, 1, n)])
    tris = []
    for i in range(n - 1):
        for j in range(n - 1):
            p, q, r, s = G[i][j], G[i + 1][j], G[i + 1][j + 1], G[i][j + 1]
            tris += [(p, q, r), (p, r, s)]

    def f(P):
        best = np.full(len(P), 1e9)
        for p, q, r in tris:
            nn = np.cross(q - p, r - p)
            l = np.linalg.norm(nn)
            if l < 1e-9:
                continue
            nn = nn / l
            side = np.full(len(P), True)
            d = np.full(len(P), 1e9)
            for s, e in ((p, q), (q, r), (r, p)):
                w = P - s
                side &= (w @ np.cross(nn, e - s)) >= 0
                t = np.clip((w @ (e - s)) / max((e - s) @ (e - s), 1e-12), 0, 1)
                d = np.minimum(d, np.linalg.norm(w - t[:, None] * (e - s), axis=1))
            best = np.minimum(best, np.where(side, np.abs((P - p) @ nn), d))
        return best - thick / 2
    pts = np.array(G).reshape(-1, 3)
    return Prim(f, pts.min(0) - thick, pts.max(0) + thick)


def front(F, x, y, z0=0.55):
    """The z of the surface seen from the front."""
    z = np.arange(z0, -0.3, -0.002)
    d = F.sample(np.stack([np.full_like(z, x), np.full_like(z, y), z], 1))
    i = np.flatnonzero(d < 0)
    return z[i[0]] if len(i) else 0.0


def onto(F, c, u, most=0.6):
    """Where the ray from c along u leaves the body, at most this far out."""
    t = np.arange(most, 0.05, -0.002)
    d = F.sample(V3(c) + t[:, None] * V3(u))
    return V3(c) + t[np.flatnonzero(d < 0)[0]] * V3(u)


def joined(a, b):
    """One piece of two; the second is the finer mesh of small parts sitting in the first."""
    base = len(a.P)
    for k in ("P", "N", "rgb", "mats", "W"):
        setattr(a, k, np.vstack([getattr(a, k), getattr(b, k)]))
    a.ao = np.concatenate([a.ao, b.ao])
    a.T = np.vstack([a.T, b.T + base])
    return a


def settle(H):
    """Puts the knee joint into the middle of the leg and lets the human hand shrink into the wrist."""
    m = (H.leg > 0.5) & (np.abs(H.V0[:, 1] - 0.74) < 0.04) & (H.V0[:, 0] > 0)
    H.J["knee"] = H.V[m].mean(0)
    w = H.J["wrist"] + (H.J["wrist"] - H.J["elbow"]) * 0.08
    t = (step(1.0, 1.10, H.arm_t) * H.arm)[:, None]
    H.V = H.V + (w * np.where(H.V0[:, :1] < 0, (-1, 1, 1), (1, 1, 1)) - H.V) * t


def build(cell):
    thin = lambda t: max(t, 1.2 * cell)
    H = Human()
    y0, z0, trunk0 = H.V0[:, 1], H.V0[:, 2], 1 - H.arm
    H.trunk([1.2, 1.33, 1.5, 1.7, 1.88, 2.0, 2.15, 2.3], [1.42, 1.40, 1.16, 1.22, 1.42, 1.50, 1.40, 1.0], [1.15, 1.10, 1.02, 1.10, 1.16, 1.16, 1.1, 1.0])
    H.hunch(1.32, 30)
    H.heights([0, 0.15, 0.74, 1.33, 1.90, 2.3], [0, 0.12, 0.65, 1.12, 1.775, 2.08])
    H.arms([0, 0.17, 0.40, 0.55, 0.72, 0.95, 1.06, 1.4], [0.85, 1.28, 1.44, 1.30, 1.46, 1.30, 0.6, 0.35], 1.12)
    H.legs([0, 0.12, 0.2, 0.4, 0.6, 0.74, 0.95, 1.3], [0.4, 0.60, 1.05, 1.28, 1.12, 1.24, 1.28, 1.20])
    H.spread_legs(8)
    sh0 = H.J["shoulder"].copy()

    def stance(P, p0, arm, leg, at):  # hips behind the feet, knees forward, arms held away from the body
        s = np.where(p0[:, 0] < 0, -1.0, 1.0)
        P[:, 2] += -0.17 * step(0.1, 1.45, p0[:, 1]) * (1 - arm) - 0.17 * arm + leg * 0.10 * np.exp(-((p0[:, 1] - 0.80) / 0.30) ** 2)
        a = np.radians(14) * arm * np.clip(at / 0.3, 0, 1) * np.interp(at, [0.5, 0.65, 1], [1, 0.8, 0.45])
        dy, dx = P[:, 1] - sh0[1], P[:, 0] * s - sh0[0]
        P[:, 0] = s * (sh0[0] + dx * np.cos(a) - dy * np.sin(a))
        P[:, 1] = sh0[1] + dx * np.sin(a) + dy * np.cos(a)
        return P
    H._all(stance)
    H.soften(45, step(1.82, 1.95, y0) * step(0.22, 0.32, np.abs(H.V0[:, 0])))
    H.soften(30, trunk0 * step(1.00, 1.15, y0))
    H.soften(60, step(0.95, 1.12, y0) * step(1.60, 1.42, y0) * step(0.06, -0.02, z0) * trunk0)
    gone = step(2.06, 2.22, y0) * trunk0  # no head: it shrinks into the chest
    H.V = H.V + (V3(0, 1.74, 0.04) - H.V) * gone[:, None]
    H.J["neck"] = V3(0, 1.93, 0.14)
    settle(H)

    F = Field((-1.02, -0.02, -0.55), (1.02, 2.36, 0.72), cell)
    G = Field((-0.30, 1.10, -0.45), (0.30, 2.36, 0.66), cell * 0.40)  # face, trunk and nodules, finer
    F.add_mesh(*H.mesh(), color=GREEN)
    sh, el, wr, kn = (H.J[k] for k in ("shoulder", "elbow", "wrist", "knee"))

    # ---- the dome of the back, running down into the shoulders and the spine ----
    d = dict(bone=TORSO, tag="dome")
    F.add(ellipsoid((0, 1.890, 0.000), (0.270, 0.345, 0.315)), 0.08, GREEN, **d)
    F.add(ellipsoid((0, 1.690, -0.110), (0.330, 0.400, 0.255)), 0.12, GREEN, **d)
    F.add(cone((0.14, 1.86, -0.07), sh + (-0.08, -0.020, -0.02), 0.150, 0.090), 0.09, GREEN, both=True, **d)
    F.add(ellipsoid(sh + (0.012, -0.060, 0.0), (0.126, 0.152, 0.140)), 0.028, GREEN, both=True)          # deltoid
    F.add(ellipsoid((0.205, 1.56, -0.12), (0.125, 0.260, 0.120)), 0.07, GREEN, both=True, bone=TORSO)  # broad of the back
    F.add(ellipsoid(sh + (el - sh) * 0.52 + (-0.01, 0, 0.050), (0.072, 0.125, 0.064)), 0.018, GREEN, both=True)
    F.add(ellipsoid(sh + (el - sh) * 0.46 + (0.015, 0, -0.050), (0.072, 0.138, 0.062)), 0.020, GREEN, both=True)
    F.add(ellipsoid(el + (wr - el) * 0.26 + (0.020, 0, 0.012), (0.064, 0.125, 0.068)), 0.020, GREEN, both=True)
    F.add(sphere(el + (0.010, 0, -0.030), 0.050), 0.04, GREEN, both=True)
    F.add(ellipsoid(kn + (0.003, 0.015, 0.052), (0.052, 0.062, 0.040)), 0.05, GREEN, both=True)
    thigh_at = lambda y: H.V[(H.leg > 0.5) & (np.abs(y0 - y) < 0.03) & (H.V[:, 0] > 0)].mean(0)
    for y, dx, dz, r_ in ((1.06, 0.050, 0.052, (0.062, 0.185, 0.060)), (0.98, -0.036, 0.060, (0.050, 0.125, 0.050)), (1.04, -0.010, -0.066, (0.072, 0.180, 0.052)), (0.52, 0.034, -0.040, (0.044, 0.125, 0.048)), (0.53, -0.034, -0.040, (0.044, 0.135, 0.048))):
        F.add(ellipsoid(thigh_at(y) + (dx, 0, dz), r_), 0.022, GREEN, both=True)  # bellies of thigh and calf
    shin_at = lambda y: H.V[(H.leg > 0.5) & (np.abs(y0 - y) < 0.03) & (H.V[:, 0] > 0)].mean(0)
    F.add(tube([kn + (0.002, -0.02, 0.044), shin_at(0.60) + (0, 0, 0.044), shin_at(0.45) + (0, 0, 0.036), shin_at(0.28) + (0, 0, 0.022)], [0.044, 0.038, 0.032, 0.026]), 0.04, GREEN, both=True)
    for i in range(9):  # vertebrae
        a = math.radians(118 + i * 13)
        c = onto(F, (0, 1.62, -0.02), (0, math.sin(a), math.cos(a)))
        F.add(ellipsoid(c, (0.028, 0.034, 0.026)), 0.035, GREEN, **d)

    # ---- the face hangs under the front edge of the dome ----
    fz, fy = 0.215, 1.865                       # axis of the mask, height of the eyes
    f = dict(bone=HEAD)
    ring = lambda y, r, dz=0.0, w=1.0: [(r * w * math.sin(a), y, fz + dz + r * math.cos(a)) for a in np.radians(np.arange(0, 101, 12.5))]
    F.add(cylinder((0, 1.70, fz), (0, 2.00, fz - 0.03), 0.145, 0.03), 0.03, "#20142a", tag="mask", **f)
    F.cut(cylinder((0, fy - 0.048, fz), (0, fy + 0.042, fz), 0.26, 0.012).cut_by(cylinder((0, 1.6, fz), (0, 2.1, fz), 0.130)).within(box((0, fy, fz + 0.24), (0.3, 0.1, 0.22))), 0.008, "#160a1c", WET, tag="band")
    by = lambda a: fy + 0.046 + 0.016 * math.sin(math.radians(min(a, 60) * 1.5)) - 0.045 * (max(a - 45, 0) / 45) ** 2
    arc = [(0.158 * math.sin(math.radians(a)), by(a), fz + 0.004 + 0.158 * math.cos(math.radians(a))) for a in range(0, 91, 10)]
    G.add(tube(arc, [0.0135, 0.0140, 0.0150, 0.0160, 0.0160, 0.0145, 0.0125, 0.0100, 0.0075, 0.004]), 0.0, AMBER, HARD, both=True, soft=0.002, tag="brow", **f)
    F.add(ellipsoid((0, 1.995, fz - 0.040), (0.188, 0.128, 0.196)), 0.05, GREEN, **d)  # skin over the brow
    F.cut(box((0, fy + 0.02, fz + 0.25), (0.14, 0.045, 0.115)), 0.02, "#160a1c", WET, tag="band")
    for q, (y, r, w, col) in enumerate(((fy - 0.060, 0.158, 0.021, "#3d5566"), (fy - 0.094, 0.148, 0.020, "#33495a"), (fy - 0.126, 0.130, 0.019, "#2b3f50"), (fy - 0.154, 0.110, 0.018, "#2a3a4a"))):
        G.add(tube(ring(y, r), [w] * 5 + [w * 0.9, w * 0.7, w * 0.5, 0.005], ((0, 1, 0), 0.8)), 0.006, col, SKIN, both=True, soft=0.002, tag="rings", **f)
    eye = V3(0.068, fy - 0.004, fz + 0.108)
    tilt = lambda q: eye + rot((0, 1, 0), 24) @ rot((0, 0, 1), 13) @ V3(q)
    G.add(ellipsoid(eye, (0.047, 0.023, 0.030)).turned((0, 0, 1), 13, eye).turned((0, 1, 0), 24, eye), 0.0, "#8c0604", GLASS, both=True, soft=0.0012, tag="eye", **f)
    G.add(tube([tilt(q_) for q_ in ((-0.058, -0.002, 0.010), (-0.020, 0.018, 0.026), (0.020, 0.023, 0.024), (0.058, 0.010, 0.004))], [0.006, 0.0135, 0.0135, 0.007]), 0.004, "#2a1430", WET, both=True, soft=0.0015, tag="lid", **f)
    G.add(tube([tilt(q_) for q_ in ((-0.058, -0.002, 0.010), (-0.016, -0.024, 0.024), (0.022, -0.022, 0.022), (0.058, 0.010, 0.004))], [0.005, 0.0095, 0.0095, 0.006]), 0.004, "#2a1430", WET, both=True, soft=0.0015, tag="lid", **f)
    rnd = np.random.RandomState(4)
    # the trunk: a fleshy cone below the rings, then a thinner ringed hose that curls forward into a sucker
    line = [(0, 1.735, fz + 0.080), (0.002, 1.660, fz + 0.135), (0.006, 1.570, fz + 0.185), (0.014, 1.470, fz + 0.205), (0.018, 1.370, fz + 0.205), (0.012, 1.285, fz + 0.232), (0.000, 1.240, fz + 0.290)]
    rad = [0.098, 0.094, 0.076, 0.047, 0.044, 0.045, 0.054]
    lp, lr = resample(line, rad)
    G.add(tube(line, rad), 0.012, PINK, SKIN, soft=0.003, tag="trunk", **f)
    run = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(lp, axis=0), axis=1))])
    for t in np.cumsum(np.concatenate([[0.05], rnd.uniform(0.024, 0.044, 40)])):
        if t > run[-1] - 0.02:
            break
        c, rr = np.array([np.interp(t, run, lp[:, j]) for j in range(3)]), np.interp(t, run, lr)
        i = min(np.searchsorted(run, t), len(lp) - 2)
        G.add(torus(c, lp[i + 1] - lp[i - 1], rr * 0.985, rnd.uniform(0.0045, 0.0085)), 0.014, PINK, SKIN, soft=0.003, tag="trunk", **f)
    G.add(torus(mix(V3(line[2]), V3(line[3]), 0.62), V3(line[3]) - V3(line[2]), 0.052, 0.013), 0.012, PINK, SKIN, soft=0.003, tag="trunk", **f)
    end, dirn = lp[-1], (lp[-1] - lp[-4]) / np.linalg.norm(lp[-1] - lp[-4])
    G.add(torus(end + dirn * 0.018, dirn, 0.052, 0.019), 0.015, "#86404a", WET, soft=0.003, tag="lips", **f)
    G.cut(cone(end - dirn * 0.06, end + dirn * 0.10, 0.018, 0.052), 0.010, "#2a0910", WET, tag="throat")
    ax = np.cross(dirn, (1, 0, 0)); ax /= np.linalg.norm(ax)
    for j in range(9):  # teeth around the inside of the sucker
        a = 2 * math.pi * j / 9
        u = V3(1, 0, 0) * math.cos(a) + ax * math.sin(a)
        G.add(cone(end + dirn * 0.014 + u * 0.044, end + dirn * 0.026 + u * 0.020, 0.0085, 0.002), 0.001, "#cfc9a4", CLAW, soft=0.0012, **f)
    # veins of the trunk, and two thin yellow feelers beside it
    for x, y1, sway in ((0.158, 1.46, 0.008), (0.128, 1.60, 0.010)):
        G.add(tube([(x, 1.800, fz + 0.070), (x + 0.004, 1.74, fz + 0.108), (x - sway, 1.66, fz + 0.112), (x + sway, 0.5 * (1.66 + y1), fz + 0.116), (x, y1, fz + 0.125)], [0.0095, 0.0062, 0.0052, 0.0046, 0.0036]), 0.004, "#7d7436", SKIN, both=True, soft=0.002, tag="feeler", **f)

    # amber nodules from the brow over the top
    for a, r in ((47, 0.026), (66, 0.031), (87, 0.033), (108, 0.029), (128, 0.023)):
        u = V3(0, math.sin(math.radians(a)), math.cos(math.radians(a)))
        c = onto(F, (0, 1.80, 0.0), u)
        F.add(ellipsoid(c, (r * 1.35, r * 0.9, r * 1.0)), 0.022, GREEN, **d)
        G.add(box(c + u * r * 0.62, (r * 1.02, r * 0.85, r * 0.85), r * 0.60).turned((1, 0, 0), 90 - a, c), 0.0, AMBER, CLAW, TORSO, soft=0.002, tag="nodule")

    # ---- ragged skin hanging from the edge of the dome, like a torn cape ----
    tops = []
    for s in (-1, 1):
        last = None
        for j, deg in enumerate((34, 47, 60, 74, 90, 108)):
            a = math.radians(deg)
            c = onto(F, (0, 1.87 - 0.012 * j, 0.02), (s * math.sin(a), 0, math.cos(a)), 0.335)
            out = V3(s * math.sin(a), 0, math.cos(a))
            L = (0.36, 0.27, 0.33, 0.22, 0.26, 0.18)[j] * rnd.uniform(0.82, 1.15)
            pts = np.array([c + (0, 0.07, 0) - out * 0.010, c + out * 0.012, c + out * (0.016 + 0.01 * rnd.rand()) + (0, -L * 0.5, 0), c + out * 0.004 + (s * 0.012 * rnd.uniform(-1, 1), -L, 0.01)])
            F.add(tube(pts, [0.024, 0.023, 0.016, 0.007]), 0.028, GREEN, bone=TORSO, tag="rag")
            if last is not None:
                F.add(web(last, pts, thin(0.011), 0.80, 0.42), 0.014, GREEN, SKIN, TORSO, tag="rag")
            last = pts

    # ---- blue fins at the flanks ----
    roots = [V3(0.215, 1.56, -0.02), V3(0.215, 1.48, -0.04), V3(0.205, 1.40, -0.05), V3(0.19, 1.31, -0.05)]
    ends = [V3(0.385, 1.70, 0.10), V3(0.405, 1.53, 0.02), V3(0.375, 1.39, -0.04), V3(0.290, 1.27, -0.08)]
    last = None
    for a, b in zip(roots, ends):
        ray = np.array([a, mix(a, b, 0.4) + (0, -0.018, -0.012), mix(a, b, 0.75) + (0, -0.012, -0.012), b])
        F.add(tube(ray, [0.021, 0.016, 0.0125, 0.006]), 0.014, "#22406c", WET, TORSO, both=True, tag="fin")
        if last is not None:
            F.add(web(last, ray, thin(0.010), 0.86, 0.16), 0.008, "#142647", WET, TORSO, both=True, tag="fin")
        last = ray

    # ---- hands: broad, webbed, clawed ----
    u0 = (wr - el) / np.linalg.norm(wr - el)
    n = V3(-1, 0, 0.1) - u0 * (V3(-1, 0, 0.1) @ u0)
    n /= np.linalg.norm(n)
    s = np.cross(u0, n)
    s = s if s[2] > 0 else -s
    f = dict(bone=FORE_R, both=True)
    F.add(tube([wr - u0 * 0.03, wr + u0 * 0.045 + n * 0.004, wr + u0 * 0.125 + n * 0.016], [0.048, 0.066, 0.068], (n, 0.60)), 0.03, GREEN, **f)
    rays = []
    for ang, l, off in ((17, 0.155, 0.050), (5, 0.175, 0.018), (-8, 0.165, -0.016), (-22, 0.135, -0.048)):
        a = math.radians(ang)
        u = u0 * math.cos(a) + s * math.sin(a)
        r0 = wr + u0 * 0.115 + s * off + n * 0.012
        ray = np.array([r0, r0 + u * l * 0.42 + n * 0.004, r0 + u * l * 0.78 + n * 0.036, r0 + u * l * 0.95 + n * 0.076])
        rays.append(ray)
        F.add(tube(ray, [0.026, 0.0235, 0.0205, 0.0150]), 0.014, GREEN, tag="finger", **f)
        F.add(sphere(ray[0] - n * 0.010, 0.026), 0.016, GREEN, tag="finger", **f)
        F.add(sphere(ray[1] - n * 0.004, 0.0250), 0.012, GREEN, tag="finger", **f)
        F.add(tube([ray[3] - n * 0.004, ray[3] + (ray[3] - ray[2]) * 0.45, ray[3] + (ray[3] - ray[2]) * 0.75 - u0 * 0.012], [0.0140, 0.0105, 0.003]), 0.004, "#8c7a4a", CLAW, FORE_R, both=True, soft=0.002)
    r0 = wr + u0 * 0.040 + s * 0.040
    thumb = np.array([r0, r0 + s * 0.050 + u0 * 0.034 + n * 0.020, r0 + s * 0.062 + u0 * 0.092 + n * 0.052])
    F.add(tube(thumb, [0.030, 0.0250, 0.0165]), 0.02, GREEN, tag="finger", **f)
    F.add(cone(thumb[2], thumb[2] + (thumb[2] - thumb[1]) * 0.42, 0.0140, 0.003), 0.004, "#8c7a4a", CLAW, FORE_R, both=True, soft=0.002)
    for a, b in zip(rays, rays[1:]):
        F.add(web(a, b, thin(0.012), 0.66, 0.20), 0.008, "#17504a", WET, tag="web", **f)
    F.add(web([r0 + u0 * 0.02, mix(rays[0][0], rays[0][1], 0.2), rays[0][1]], thumb, thin(0.012), 0.80, 0.30), 0.008, "#17504a", WET, tag="web", **f)

    # ---- big flippers ----
    an = H.V[(H.leg > 0.5) & (np.abs(y0 - 0.17) < 0.03) & (H.V[:, 0] > 0)].mean(0)
    f = dict(bone=SHIN_R, both=True)
    F.add(tube([an + (0, 0.05, 0), (an[0], 0.090, an[2] + 0.010), (an[0] + 0.012, 0.066, an[2] + 0.105)], [0.056, 0.060, 0.056]), 0.03, AMBER, tag="foot", **f)
    F.add(ellipsoid((an[0], 0.046, an[2] - 0.050), (0.046, 0.046, 0.052)), 0.03, GREEN, **f)
    for q in (-1, 1):
        F.add(sphere((an[0] + q * 0.046, 0.140, an[2]), 0.022), 0.022, GREEN, **f)
    toes = []
    for dx, dz in ((-0.115, 0.385), (0.065, 0.450), (0.235, 0.350)):
        r0 = V3(an[0] + 0.010 + dx * 0.18, 0.068, an[2] + 0.080)
        t = V3(an[0] + dx, 0.018, an[2] + dz)
        toes.append(np.array([r0, mix(r0, t, 0.36) + (0, 0.018, 0), mix(r0, t, 0.70) + (0, 0.012, 0), t]))
        F.add(tube(toes[-1], [0.038, 0.030, 0.0235, 0.0150]), 0.018, AMBER, tag="foot", **f)
        F.add(sphere(toes[-1][1] + (0, 0.004, 0), 0.032), 0.015, AMBER, tag="foot", **f)
        F.add(sphere(toes[-1][2] + (0, 0.004, 0), 0.026), 0.014, AMBER, tag="foot", **f)
        w = (t - r0) / np.linalg.norm(t - r0)
        F.add(cone(t, t + w * 0.052 + (0, -0.006, 0), 0.0155, 0.004), 0.004, "#8c7a4a", CLAW, SHIN_R, both=True, soft=0.002)
    for a, b in zip(toes, toes[1:]):
        F.add(web(a - (0, 0.006, 0), b - (0, 0.006, 0), thin(0.013), 0.97, 0.20), 0.010, "#1b5a4c", WET, tag="web", **f)
    F.cut(box((0, -0.2, 0), (2, 0.2, 2)), 0.005)

    p = F.mesh("skinned", H)
    P, N = p.P, p.N
    q = P * np.where(P[:, :1] < 0, (-1, 1, 1), (1, 1, 1))
    x, y, z = q[:, 0], P[:, 1], P[:, 2]
    tg = {k: p.tag(k) for k in ("dome", "mask", "band", "rag", "fin", "finger", "web", "foot")}
    armw, legw, shin = (np.clip(p.W[:, a:b].sum(1) * 1.4, 0, 1) for a, b in ((ARM_L, FORE_R + 1), (THIGH_L, SHIN_R + 1), (SHIN_L, SHIN_R + 1)))
    armw, legw, shin = p.smooth_values(np.stack([armw, legw, shin], 1), 10).T
    trunk = np.clip(1 - armw - legw, 0, 1)
    dome = trunk * step(1.62, 1.85, y)
    plain = np.clip(p.mat(SKIN) * (1 - tg["mask"] - tg["foot"]), 0, 1)

    # sinews along the limbs, wrinkles running down the dome, ribs, warts
    cord = np.clip(1 - np.abs(noise(P + 0.03 * fbm(P, 5, 2, 71)[:, None], (30, 4.6, 30), 3) - 0.5) * 6, 0, 1) * np.clip(armw + legw, 0, 1) * plain
    ang = np.arctan2(P[:, 0], P[:, 2] + 0.02)
    flow = np.stack([ang * 6.0, y * 2.2, fbm(P, 3, 2, 70) * 1.5], 1)
    fold = np.clip(1 - np.abs(noise(flow, 2.1, 5) - 0.5) * 5.5, 0, 1) * dome * plain * step(2.22, 2.10, y)
    ph = (y - 1.15 - 0.30 * x) / 0.075
    rib = (0.5 + 0.5 * np.cos(2 * math.pi * ph)) ** 1.5 * step(1.16, 1.22, y) * step(1.58, 1.48, y) * step(0.03, 0.09, x) * trunk * plain * (1 - tg["rag"])
    lump = fbm(P, 7, 3, 12) - 0.5
    nc, _, nr = cells(P + 0.02 * lump[:, None], 17, 5)
    where = np.clip(step(0.2, -0.5, N[:, 2]) * 0.8 + dome * 0.8 + step(0.2, 0.7, N[:, 0] * np.sign(P[:, 0])) * armw * 0.5, 0, 1)
    wart = step(0.36, 0.10, nc) * step(0.55, 0.75, nr) * plain * where
    p.relief(lambda P, N: 0.0055 * cord + 0.0080 * fold + 0.0090 * rib + 0.016 * lump * plain + 0.0090 * wart)
    p.shade()

    # paint
    N = p.N
    k = p.curvature(2) * min(1, 1.3 * CELL / cell)
    tone, fine, big = fbm(P, 2.8, 4, 5), fbm(P, 12, 4, 7), fbm(P, 1.9, 3, 61)
    up = np.clip(N[:, 1] * 0.5 + 0.5, 0, 1)
    front_ = step(-0.4, 0.8, N[:, 2])
    c = mix(mix(lin(DARK), lin(GREEN), step(0.16, 0.56, tone * 0.75 + 0.16 * up + 0.12 * front_ + 0.03)), lin(PALE), step(0.50, 0.78, fine * 0.6 + tone * 0.4 + 0.12 * up) * 0.5)
    c = mix(c, lin("#0c3538"), step(0.48, 0.66, big) * 0.5)
    c = mix(c, lin("#0a2a30"), trunk * step(1.80, 1.62, y) * step(0.0, 0.14, z) * 0.75)          # the chest in the shadow of the dome
    c = mix(c, lin("#8aa251"), dome * step(0.3, 0.9, fold) * 0.45)
    c = mix(c, lin("#0c3230"), dome * step(0.25, 0.0, fold) * step(0.4, 0.6, fbm(P, 9, 3, 33)) * 0.45)
    c = mix(c, lin("#7f984f"), np.clip(cord * 0.15 + step(0.15, 0.6, k) * 0.35 * (armw + legw), 0, 0.65) * plain)
    c = mix(c, lin("#0b3030"), step(-0.05, -0.45, k) * plain * 0.75)
    c = mix(c, lin("#12463a"), np.clip(armw * step(-0.2, -0.9, N[:, 1]) + (armw + legw) * step(-0.1, -0.8, N[:, 2]) * 0.8, 0, 1) * plain * 0.6)
    # amber flecks on the swell of the muscles
    fc, _, fr = cells(P * (1, 0.45, 1) + 0.02 * lump[:, None], 62, 8)
    swell = np.clip(step(0.1, 0.8, N[:, 0] * np.sign(P[:, 0]) * 0.6 + N[:, 2] * 0.7) * (armw + legw), 0, 1) * step(0.46, 0.60, fbm(P, 5, 3, 91))
    c = mix(c, lin("#b07a22"), step(0.48, 0.25, fc) * step(0.45, 0.6, fr) * swell * plain * 0.75)
    bc, _, br = cells(P + 0.03 * lump[:, None], 10, 9)
    c = mix(c, lin("#0e3a34"), step(0.46, 0.22, bc) * step(0.50, 0.70, br) * plain * 0.55)
    c = mix(c, c * 0.55, wart * 0.55)
    # shins and flippers run into amber
    streak = fbm(P, (26, 4.5, 26), 3, 44) - 0.5
    am = step(0.10, 0.45, step(0.66, 0.12, y) * 0.75 + 0.45 * N[:, 2] * step(0.02, 0.10, y) + 1.1 * streak - 0.12) * shin * step(0.70, 0.60, y)
    knee = np.exp(-(((q - kn - (0, 0.02, 0.09)) / 0.055) ** 2).sum(1))
    am = np.clip(am + knee * 0.6 * step(0.35, 0.6, fine) + tg["foot"] * step(0.16, 0.08, y), 0, 1) * np.clip(1 - tg["web"], 0, 1) * (p.mat(SKIN) > 0.4)
    amber = mix(mix(lin("#57330f"), lin(AMBER), step(0.30, 0.62, 0.6 * fine + 0.4 * (streak + 0.5) + 0.15 * up)), lin("#d29a35"), step(0.1, 0.6, k) * 0.6)
    c = mix(c, amber, am * 0.92)
    c = mix(c, mix(lin("#2a3a22"), lin("#5a3010"), fine), am * step(0.50, 0.64, fbm(P, 11, 3, 77)) * 0.55)
    web_ = np.clip(tg["web"], 0, 1)
    wv = np.clip(1 - np.abs(noise(P, 34, 4) - 0.5) * 8, 0, 1)
    c = mix(c, mix(lin("#0f4540"), lin("#2a7358"), 0.5 * wv + 0.5 * fine), web_ * (0.9 if cell < 2 * CELL else 0.5))
    fin = np.clip(tg["fin"], 0, 1)
    c = mix(c, mix(lin("#0a142c"), lin("#34598c"), np.clip(fine * 0.8 + 0.6 * step(0.0, 0.5, k) + 0.3 * wv - 0.3, 0, 1)), fin)
    mask, band = np.clip(tg["mask"] + tg["band"], 0, 1), np.clip(tg["band"], 0, 1)
    c = mix(c, mix(lin("#0c0f18"), lin("#251a33"), fine), mask)
    claw = p.mat(CLAW)
    c = mix(c, p.rgb * (0.6 + 0.8 * fine)[:, None], claw)
    c = c * (1 + 0.45 * np.clip(k, 0, 1) * (1 - claw))[:, None] * (1 + 0.80 * np.clip(k, -1, 0))[:, None]
    p.rgb = np.clip(c, 0, 1)

    # ---- the fine parts ----
    g = G.mesh("skinned", drop=0.0)
    t = {k_: np.clip(g.tag(k_), 0, 1) for k_ in ("eye", "lid", "brow", "rings", "trunk", "lips", "throat", "feeler", "nodule")}
    flesh = np.clip(t["trunk"] + t["lips"], 0, 1)
    vein = np.clip(1 - np.abs(fbm(g.P * (1, 0.6, 1) + 0.02 * fbm(g.P, 14, 2, 3)[:, None], 13, 2, 31) - 0.5) * 20, 0, 1) * flesh * (g.P[:, 1] > 1.2)
    vein = g.smooth_values(vein, 3)
    g.relief(lambda P, N: 0.0035 * vein + flesh * 0.008 * (fbm(P, 16, 3, 6) - 0.5) + t["brow"] * 0.007 * (fbm(P, (40, 14, 40), 3, 2) - 0.5) + t["rings"] * 0.006 * (fbm(P, (45, 10, 45), 3, 9) - 0.5))
    g.shade([p])
    p.shade([g])
    k, fine = g.curvature(3) * min(1, 1.3 * CELL / cell), fbm(g.P, 34, 4, 7)
    c = g.rgb * (0.65 + 0.7 * fine)[:, None]
    tr = mix(mix(lin("#6e2c3c"), lin(PINK), step(0.25, 0.6, fbm(g.P, 8, 4, 8) + 0.1 * g.N[:, 2])), lin("#b87a76"), step(0.05, 0.5, k) * 0.5)
    tr = mix(tr, lin("#5a2148"), vein * 0.65)
    tr = mix(tr, lin("#40202e"), step(1.66, 1.75, g.P[:, 1]) * 0.6)
    c = mix(c, tr, t["trunk"])
    c = mix(c, mix(lin("#5e380c"), lin("#bd8420"), step(0.25, 0.6, fine + 0.15 * g.N[:, 1])), np.clip(t["brow"] + t["nodule"], 0, 1))
    c = mix(c, lin("#7f98a4"), t["rings"] * step(0.1, 0.6, k) * 0.45)
    Q = (g.P * np.where(g.P[:, :1] < 0, (-1, 1, 1), (1, 1, 1)) - eye) @ (rot((0, 1, 0), 24) @ rot((0, 0, 1), 13))
    iris = np.hypot(Q[:, 0] / 1.5, Q[:, 1]) / 0.0185
    spoke = fbm(np.stack([np.arctan2(Q[:, 1], Q[:, 0]) * 3, iris * 0.6, 0 * iris], 1), 2.5, 3, 4)
    red = mix(mix(lin("#e0300e"), lin("#8c0805"), step(0.15, 0.80, iris + 0.5 * (spoke - 0.5))), lin("#2a0203"), step(0.80, 1.25, iris))
    red = mix(red, lin("#060101"), step(1.15, 0.7, np.hypot(Q[:, 0] / 0.0150, Q[:, 1] / 0.0042)))
    c = mix(c, red, t["eye"])
    g.rgb = np.clip(c * (1 + 0.75 * np.clip(k, -1, 0) * (1 - t["eye"]))[:, None], 0, 1)
    wet = flesh * 0.6
    g.mats[:, WET] += wet * g.mats[:, SKIN]
    g.mats[:, SKIN] *= 1 - wet
    glow = t["eye"] * step(1.4, 0.7, iris) * 0.6
    g.mats[:, GLASS] -= glow * g.mats[:, GLASS]
    g.mats[:, LAMP] += glow

    return [joined(p, g)], H.meta(height=2.25, hold=[0.0, 1.25, 0.53], two_legs=True, soft_front=0.38,
                                  uniforms={"gloss": 0.45, "scale_size": 0.0, "pore_size": 0.0085, "pore_depth": 0.45, "shell_gloss": 0.6, "lamp_color": [1.0, 0.07, 0.03], "lamp_power": 0.30})
