# The Aquatoid: a thin, sinewy little body under a bulbous green skull with a row of cream nodules, red eyes in dark
# frowning sockets, a small grim mouth; hands and feet are webbed flippers.
from creature_lib import *

CELL, FAR = 0.0062, 3.0
GREEN, DARK, PALE, TEAL, CREAM = "#2f7839", "#0c3833", "#719a4c", "#082a30", "#cfcf98"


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


def on_face(F, pts, out=0.0):
    return [(x, y, front(F, x, y) + out) for x, y in pts]


def onto(F, c, u):
    """Where the ray from c along u leaves the body."""
    t = np.arange(0.6, 0.05, -0.002)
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
    y0, trunk0 = H.V0[:, 1], 1 - H.arm
    H.trunk([1.2, 1.33, 1.5, 1.7, 1.88, 2.0, 2.12, 2.25, 2.6], [0.86, 0.80, 0.64, 0.66, 0.68, 0.70, 0.66, 0.62, 0.45],
            [0.80, 0.78, 0.76, 0.80, 0.80, 0.74, 0.66, 0.66, 0.5])
    H.hunch(1.50, 17)
    H.heights([0, 0.15, 0.74, 1.33, 2.0, 2.23, 2.6], [0, 0.085, 0.45, 0.83, 1.33, 1.45, 1.62])
    H.arms([0, 0.2, 0.45, 0.55, 0.72, 0.95, 1.06, 1.4], [0.74, 0.66, 0.60, 0.74, 0.68, 0.66, 0.30, 0.22], 1.30)
    H.legs([0, 0.12, 0.2, 0.4, 0.6, 0.74, 0.95, 1.3], [0.25, 0.40, 0.62, 0.70, 0.62, 0.76, 0.66, 0.64])
    H.spread_legs(5)

    def crouch(P, p0, arm, leg, at):  # knees forward, shins back
        P[:, 2] += leg * (0.055 * np.exp(-((p0[:, 1] - 0.78) / 0.28) ** 2) - 0.025 * step(0.5, 0.1, p0[:, 1]))
        return P
    H._all(crouch)
    H.soften(40, trunk0 * step(0.95, 1.15, y0) * step(2.2, 2.0, y0))
    H.soften(50, step(0.95, 1.12, y0) * step(1.60, 1.45, y0) * step(0.06, -0.02, H.V0[:, 2]) * trunk0)
    H.soften(3)
    settle(H)

    F = Field((-0.62, -0.02, -0.34), (0.62, 2.20, 0.56), cell)
    G = Field((-0.16, 1.44, -0.34), (0.16, 2.20, 0.46), cell * 0.42)  # eyes, teeth and nodules, finer
    F.add_mesh(*H.mesh(), color=GREEN)
    F.add(ellipsoid((0, 0.985, 0.035), (0.088, 0.105, 0.078)), 0.06, GREEN, bone=TORSO)  # a small belly
    sh, el, wr, kn = (H.J[k] for k in ("shoulder", "elbow", "wrist", "knee"))
    F.add(sphere(el + (0.004, 0, -0.012), 0.030), 0.03, GREEN, both=True)
    F.add(ellipsoid(kn + (0, 0.012, 0.026), (0.030, 0.036, 0.024)), 0.03, GREEN, both=True)
    shin_at = lambda y: H.V[(H.leg > 0.5) & (np.abs(y0 - y) < 0.03) & (H.V[:, 0] > 0)].mean(0)
    F.add(tube([kn + (0, -0.015, 0.018), shin_at(0.60) + (0, 0, 0.018), shin_at(0.42) + (0, 0, 0.014), shin_at(0.28) + (0, 0, 0.008)], [0.024, 0.021, 0.018, 0.015]), 0.025, GREEN, both=True)

    # ---- skull ----
    h = dict(bone=HEAD, tag="head")
    F.add(cone((0, 1.34, 0.05), (0, 1.56, 0.10), 0.066, 0.072), 0.05, GREEN, bone=None, tag="neck")
    F.add(ellipsoid((0, 1.875, 0.055), (0.300, 0.262, 0.312)), 0.05, GREEN, **h)
    F.add(ellipsoid((0, 1.815, -0.075), (0.225, 0.205, 0.250)), 0.08, GREEN, **h)                    # the back of the head
    F.add(ellipsoid((0.120, 1.885, 0.140), (0.140, 0.130, 0.195)), 0.06, GREEN, both=True, **h)      # two lobes of the forehead
    F.add(cone((0, 1.36, 0.02), (0, 1.64, 0.03), 0.072, 0.090), 0.05, GREEN, tag="neck")
    F.add(cone((0.030, 1.66, -0.10), (0.048, 1.38, -0.035), 0.040, 0.034), 0.07, GREEN, both=True, tag="neck")
    F.add(cone((0, 1.760, 0.135), (0, 1.545, 0.195), 0.200, 0.112), 0.05, GREEN, **h)
    F.add(ellipsoid((0, 1.500, 0.222), (0.122, 0.066, 0.100)), 0.035, GREEN, **h)                     # muzzle and jaw
    F.add(tube([(0.028, 1.432, 0.268), (0.062, 1.440, 0.245), (0.100, 1.478, 0.185), (0.130, 1.560, 0.110)], [0.024, 0.026, 0.024, 0.020]), 0.03, GREEN, both=True, **h)
    sock = [(0.172, 1.836), (0.095, 1.760), (0.026, 1.690), (0.024, 1.592), (0.100, 1.574), (0.152, 1.655), (0.176, 1.745)]
    old = F.d.copy()
    prism = plate([(x, y, 0.3) for x, y in sock], 0.6, 0.018)
    deep = Prim(lambda P: smax(np.maximum(prism(P), 0.16 - P[:, 2]), -(F.sample(P, old) + 0.050), 0.035), (0.0, 1.55, 0.05), (0.20, 1.87, 0.45))
    rim_out = on_face(F, [(0.190, 1.858), (0.199, 1.760), (0.172, 1.650), (0.118, 1.560), (0.060, 1.552)], -0.004)
    brow = on_face(F, [(0.188, 1.862), (0.105, 1.792), (0.052, 1.735), (0.014, 1.700)], 0.0)
    nose = on_face(F, [(0, 1.86), (0, 1.78), (0, 1.70), (0, 1.63), (0, 1.575)], -0.002)
    F.cut(deep, 0.012, TEAL, SKIN, both=True, tag="socket")
    F.add(tube(brow, [0.008, 0.021, 0.026, 0.018]), 0.022, GREEN, both=True, **h)
    F.add(tube(rim_out, [0.008, 0.014, 0.016, 0.014, 0.008]), 0.020, GREEN, both=True, **h)
    F.add(tube(nose, [0.010, 0.012, 0.015, 0.016, 0.018]), 0.014, "#6f9a4c", bone=HEAD, tag="ridge")
    # eyes: small, slanting, between heavy lids
    ez = front(F, 0.086, 1.640)
    e = V3(0.086, 1.640, ez)
    F.add(ellipsoid(e + (0, 0, -0.004), (0.050, 0.036, 0.022)).turned((0, 0, 1), 22, e), 0.014, "#0d3a3a", both=True, bone=HEAD, tag="lid")
    G.add(ellipsoid(e + (0, 0, 0.002), (0.036, 0.0225, 0.022)).turned((0, 0, 1), 22, e), 0.0, "#8c0604", GLASS, both=True, soft=0.0012, bone=HEAD, tag="eye")
    G.add(tube([e + (-0.044, -0.013, 0.006), e + (-0.008, 0.017, 0.021), e + (0.026, 0.027, 0.014), e + (0.046, 0.024, 0.000)], [0.006, 0.0105, 0.0100, 0.006]), 0.004, "#1d5546", both=True, soft=0.0015, bone=HEAD, tag="lid")
    G.add(tube([e + (-0.044, -0.013, 0.006), e + (-0.004, -0.021, 0.017), e + (0.026, -0.007, 0.015), e + (0.046, 0.024, 0.000)], [0.005, 0.0080, 0.0080, 0.006]), 0.004, "#1d5546", both=True, soft=0.0015, bone=HEAD, tag="lid")
    # nostrils, mouth, teeth
    F.cut(sphere((0.017, 1.566, front(F, 0.017, 1.566) + 0.002), 0.0070), 0.005, "#03100f", both=True)
    my = 1.504
    lipz = lambda x, y: front(F, x, y)
    arc = [(0, my), (0.035, my - 0.001), (0.066, my - 0.008), (0.088, my - 0.022)]
    mz = [lipz(x, y) for x, y in arc]
    up = [(x, y + 0.021 * (1 - (x / 0.10) ** 2), z - 0.004) for (x, y), z in zip(arc, mz)]
    dn = [(x, y - 0.021 * (1 - (x / 0.10) ** 2), z - 0.006) for (x, y), z in zip(arc, mz)]
    F.add(tube(up, [0.015, 0.015, 0.013, 0.009]), 0.010, "#47793f", both=True, soft=0.002, bone=HEAD, tag="lip")
    F.add(tube(dn, [0.015, 0.015, 0.013, 0.009]), 0.010, "#47793f", both=True, soft=0.002, bone=HEAD, tag="lip")
    F.cut(tube([(x, y, z + 0.004) for (x, y), z in zip(arc, mz)], [0.0150, 0.0140, 0.010, 0.004], ((0, 1, 0), 0.9)), 0.003, "#050d10", WET, both=True, tag="mouth")
    F.cut(tube([(x, y, z - 0.018) for (x, y), z in zip(arc[:3], mz)], [0.0150, 0.0140, 0.008]), 0.004, "#050d10", WET, both=True, tag="mouth")
    for i, x in enumerate((0.0075, 0.0225, 0.0375, 0.052)):
        z = np.interp(x, [a[0] for a in arc], mz) + 0.001
        y = np.interp(x, [a[0] for a in arc], [a[1] for a in arc])
        l = (0.017, 0.014, 0.015, 0.010)[i]
        G.add(cone((x, y + 0.015, z), (x, y + 0.015 - l, z + 0.002), 0.0074, 0.0036), 0.001, "#c8cbb0", CLAW, HEAD, both=True, soft=0.0012)
        G.add(cone((x + 0.007, y - 0.015, z - 0.002), (x + 0.007, y - 0.015 + l * 0.8, z), 0.0070, 0.0034), 0.001, "#b9bda2", CLAW, HEAD, both=True, soft=0.0012)
    for i in range(3):  # gills on the neck
        c0 = V3(0, 1.475 - i * 0.030, 0.045)
        g0 = [onto(F, c0 + (0, dy, 0), (math.cos(math.radians(a)), 0, math.sin(math.radians(a)))) for a, dy in ((-32, 0.014), (-5, 0.006), (18, -0.008), (36, -0.026))]
        F.add(tube([g + (0.002, 0.010, 0) for g in g0], [0.004, 0.011, 0.011, 0.004]), 0.012, GREEN, both=True, tag="neck")
        F.cut(tube(g0, [0.003, 0.0085, 0.0085, 0.003], ((0, 1, 0), 0.75)), 0.005, "#0d2623", both=True, tag="gill")
    # the nodules over the middle of the skull
    mid = V3(0, 1.86, 0.03)
    at = lambda a: onto(F, mid, (0, math.sin(math.radians(a)), math.cos(math.radians(a))))
    seam, row = [at(a) for a in range(2, 188, 8)], [(at(a), math.radians(a), r) for a, r in ((4, 0.026), (35, 0.030), (70, 0.033), (104, 0.032), (136, 0.028), (163, 0.023), (185, 0.018))]
    F.add(tube(seam, [0.010] * (len(seam) - 1) + [0.003]), 0.012, "#6f9a4c", bone=HEAD, tag="ridge")
    for c, a, r in row:
        G.add(ellipsoid(c + V3(0, math.sin(a), math.cos(a)) * r * 0.50, (r * 1.15, r * 0.90, r * 0.90)), 0.0, CREAM, CLAW, HEAD, soft=0.002, tag="nodule")
        F.add(ellipsoid(c, (r * 1.45, r * 1.05, r * 1.05)), 0.02, GREEN, bone=HEAD, tag="head")

    # ---- hands: a palm, a thumb and three long rays with web between them ----
    d = (wr - el) / np.linalg.norm(wr - el)
    n = V3(-1, 0, 0.15) - d * (V3(-1, 0, 0.15) @ d)
    n /= np.linalg.norm(n)                       # out of the palm
    s = np.cross(d, n)
    s = s if s[2] > 0 else -s                    # towards the thumb
    palm = wr + d * 0.065
    F.add(cone(wr - d * 0.02, wr + d * 0.03, 0.024, 0.026), 0.02, GREEN, bone=FORE_R, both=True)
    F.add(tube([wr + d * 0.02, wr + d * 0.06 + n * 0.004, wr + d * 0.095 + n * 0.010], [0.030, 0.042, 0.040], (n, 0.55)), 0.02, GREEN, bone=FORE_R, both=True)
    rays = []
    for ang, l, off in ((26, 0.165, 0.026), (2, 0.185, 0.0), (-24, 0.155, -0.026)):
        a = math.radians(ang)
        u = d * math.cos(a) + s * math.sin(a)
        r0 = wr + d * 0.080 + s * off + n * 0.006
        rays.append(np.array([r0, r0 + u * l * 0.36 - n * 0.004, r0 + u * l * 0.70 + n * 0.016, r0 + u * l * 0.95 + n * 0.055]))
    for r in rays:
        F.add(tube(r, [0.0150, 0.0135, 0.0115, 0.0070]), 0.010, GREEN, bone=FORE_R, both=True, tag="ray")
        for k in (1, 2):
            F.add(sphere(r[k] - n * 0.002, 0.0150 - 0.0015 * k), 0.008, GREEN, bone=FORE_R, both=True, tag="ray")
        F.add(cone(r[3], r[3] + (r[3] - r[2]) * 0.45, 0.0075, 0.0025), 0.004, CREAM, CLAW, FORE_R, both=True, soft=0.002)
    r0 = wr + d * 0.035 + s * 0.026
    thumb = np.array([r0, r0 + s * 0.045 + d * 0.030 + n * 0.012, r0 + s * 0.065 + d * 0.075 + n * 0.030])
    F.add(tube(thumb, [0.0155, 0.0130, 0.0080]), 0.012, GREEN, bone=FORE_R, both=True, tag="ray")
    F.add(cone(thumb[2], thumb[2] + (thumb[2] - thumb[1]) * 0.35, 0.0078, 0.0025), 0.004, CREAM, CLAW, FORE_R, both=True, soft=0.002)
    for a, b, rc in ((rays[0], rays[1], 0.90), (rays[1], rays[2], 0.90)):
        F.add(web(a, b, thin(0.008), rc, 0.30), 0.006, "#17594a", WET, FORE_R, both=True, tag="web")
    F.add(web([wr + d * 0.05 + s * 0.02, rays[0][0], rays[0][1]], thumb, thin(0.008), 0.85, 0.30), 0.006, "#17594a", WET, FORE_R, both=True, tag="web")

    # ---- feet: flippers of three rays ----
    an = H.V[(H.leg > 0.5) & (np.abs(y0 - 0.17) < 0.03) & (H.V[:, 0] > 0)].mean(0)
    f = dict(bone=SHIN_R, both=True)
    F.add(tube([an + (0, 0.03, 0), (an[0], 0.062, an[2] + 0.005), (an[0] + 0.006, 0.045, an[2] + 0.07)], [0.030, 0.037, 0.034]), 0.02, GREEN, **f)
    F.add(ellipsoid((an[0], 0.028, an[2] - 0.034), (0.026, 0.028, 0.032)), 0.02, GREEN, **f)
    for q in (-1, 1):
        F.add(sphere((an[0] + q * 0.026, 0.088, an[2]), 0.013), 0.014, GREEN, **f)
    toes = []
    for dx, dz, w in ((-0.085, 0.265, 1.0), (0.030, 0.310, 1.05), (0.140, 0.250, 1.0)):
        r0 = V3(an[0] + 0.004 + dx * 0.16, 0.046, an[2] + 0.050)
        t = V3(an[0] + dx, 0.014, an[2] + dz)
        toes.append(np.array([r0, mix(r0, t, 0.36) + (0, 0.013, 0), mix(r0, t, 0.70) + (0, 0.008, 0), t]))
        F.add(tube(toes[-1], [0.023 * w, 0.0185 * w, 0.0150 * w, 0.0105]), 0.012, GREEN, tag="ray", **f)
        F.add(sphere(toes[-1][2] + (0, 0.003, 0), 0.0165), 0.010, GREEN, tag="ray", **f)
        F.add(cone(t, t + (t - r0) / np.linalg.norm(t - r0) * 0.034 + (0, -0.006, 0), 0.0105, 0.003), 0.004, CREAM, CLAW, SHIN_R, both=True, soft=0.002)
    for a, b in ((toes[0], toes[1]), (toes[1], toes[2])):
        F.add(web(a - (0, 0.004, 0), b - (0, 0.004, 0), thin(0.009), 0.97, 0.22), 0.008, "#17594a", WET, tag="web", **f)
    F.cut(box((0, -0.2, 0), (2, 0.2, 2)), 0.004)

    p = F.mesh("skinned", H)
    P, N = p.P, p.N
    x, y, z = np.abs(P[:, 0]), P[:, 1], P[:, 2]
    tg = {k: p.tag(k) for k in ("head", "socket", "ridge", "lid", "lip", "nodule", "ray", "web", "eye", "mouth")}
    skin = p.mat(SKIN)
    head = step(1.50, 1.56, y) * (x < 0.4)
    armw = np.clip(p.W[:, ARM_L:FORE_R + 1].sum(1) * 1.4, 0, 1)
    legw = np.clip(p.W[:, THIGH_L:SHIN_R + 1].sum(1) * 1.4, 0, 1)
    trunk = np.clip(1 - armw - legw - p.W[:, HEAD], 0, 1) * step(1.42, 1.36, y)
    armw, legw, trunk = p.smooth_values(np.stack([armw, legw, trunk], 1), 14).T
    plain = skin * np.clip(1 - tg["lid"] - tg["lip"] - tg["ridge"] - tg["web"], 0, 1)

    # ribs, collar bones, the cords of neck and limbs, veins over the skull
    ph = (y - 1.02 - 0.55 * x + 0.10 * z) / 0.047
    rib = (0.5 + 0.5 * np.cos(2 * math.pi * ph)) ** 1.5 * step(1.00, 1.05, y) * step(1.28, 1.23, y) * step(0.015, 0.05, x) * trunk
    cord = np.clip(1 - np.abs(noise(P, (34, 5.0, 34), 3) - 0.5) * 7, 0, 1) * (armw + legw * 0.8) * plain
    warp = P + 0.035 * np.stack([fbm(P, 7, 3, k) - 0.5 for k in (21, 22, 23)], 1) * 2
    vein = np.clip(1 - np.abs(fbm(warp, 5.5, 2, 31) - 0.5) * 26, 0, 1) * step(0.42, 0.62, fbm(P, 3.2, 2, 8) + 0.10) * head * plain * step(0.03, 0.10, x)
    vein = p.smooth_values(vein, 2)
    lump = fbm(P, 9, 3, 12) - 0.5
    ncell, nedge, nr = cells(P + 0.01 * lump[:, None], 26, 5)
    wart = step(0.36, 0.10, ncell) * step(0.62, 0.80, nr) * plain * np.clip(step(0.1, -0.5, N[:, 2]) + 0.35, 0, 1) * step(0.05, 0.25, fbm(P, 4, 2, 14) - 0.25)
    q = P * np.where(P[:, :1] < 0, (-1, 1, 1), (1, 1, 1))
    bump = lambda c, w: np.exp(-(((q - V3(c)) / w) ** 2).sum(1))
    p.relief(lambda P, N: -0.016 * bump((0.275, 1.790, 0.110), (0.10, 0.07, 0.075)) - 0.012 * bump((0.0, 1.99, -0.20), (0.04, 0.12, 0.12))
             - 0.006 * head * plain * np.exp(-((x - 0.030) / 0.013) ** 2) * step(1.70, 1.78, y) * step(-0.25, -0.15, z))
    p.relief(lambda P, N: 0.0055 * rib + 0.0030 * cord + 0.0048 * vein + 0.010 * lump * plain + 0.0045 * wart)
    # puckered skin around the sockets and over the brow
    wr_ = np.clip(1 - np.abs(noise(P, (14, 75, 14), 6) - 0.5) * 5, 0, 1) * head * plain * step(0.12, 0.28, z) * step(1.86, 1.80, y) * step(1.50, 1.62, y)
    p.relief(lambda P, N: -0.0022 * wr_)
    p.shade()

    N = p.N
    k = p.curvature(2) * min(1, 1.3 * CELL / cell)
    tone = fbm(P, 3.6, 4, 5)
    fine = fbm(P, 15, 4, 7)
    up_ = np.clip(N[:, 1] * 0.5 + 0.5, 0, 1)
    front_ = step(-0.4, 0.8, N[:, 2])
    c = mix(mix(lin(DARK), lin(GREEN), step(0.16, 0.56, tone * 0.75 + 0.16 * up_ + 0.10 * front_ + 0.04)), lin(PALE), step(0.50, 0.78, fine * 0.6 + tone * 0.4 + 0.10 * up_) * 0.55)
    # the trunk lies in blue-green shadow, as in the painting; the limbs have light edges
    c = mix(c, lin("#0c3a3c"), trunk * step(0.30, 0.65, fbm(P, 5, 3, 41) + 0.22) * 0.72)
    c = mix(c, lin("#4c8a4e"), rib * 0.35)
    c = mix(c, lin("#86a95a"), np.clip(cord * 0.45 + step(0.15, 0.6, k) * 0.35 * (armw + legw), 0, 0.7) * plain)
    # skull: yellow-green on the crown, darker down the back and towards the temples
    crown = head * step(1.85, 2.08, y)
    c = mix(c, lin("#5f9440"), crown * 0.45 * step(0.35, 0.65, fine + 0.1))
    c = mix(c, lin("#0f4238"), head * step(0.02, -0.22, z) * step(2.05, 1.80, y) * 0.65)
    big = fbm(P, (2.6, 2.0, 2.6), 3, 61)
    c = mix(c, lin("#0f4a44"), head * step(0.46, 0.66, big + 0.10 * step(1.98, 1.75, y) + 0.06 * step(0.12, 0.28, x)) * 0.55)
    c = mix(c, lin("#7c9d4a"), head * step(0.52, 0.30, big) * step(1.80, 1.98, y) * 0.5)
    c = mix(c, lin("#124636"), vein * 0.75)
    c = mix(c, lin("#0d3a30"), head * plain * np.exp(-((x - 0.032) / 0.014) ** 2) * step(1.70, 1.78, y) * 0.75)
    c = mix(c, lin("#17503c"), head * plain * step(1.80, 1.62, y) * step(0.24, 0.10, z) * 0.6)
    c = mix(c, lin("#1a5a44"), np.clip(armw * step(-0.2, -0.9, N[:, 1]) + (armw + legw) * step(-0.1, -0.8, N[:, 2]) * 0.8, 0, 1) * plain * 0.6)
    blot, be, br = cells(P + 0.03 * np.stack([fbm(P, 16, 2, q) - 0.5 for q in (51, 52, 53)], 1) * 2, 15, 9)
    spot = step(0.46, 0.26, blot) * step(0.50, 0.70, br) * plain
    c = mix(c, lin("#124434"), spot * 0.50)
    small, _, sr = cells(P, 60, 19)
    c = mix(c, lin("#123d30"), step(0.40, 0.2, small) * step(0.55, 0.75, sr) * plain * 0.45)
    c = mix(c, c * 0.6, wart * 0.6)
    # special parts keep the colour they were given
    own = np.clip(1 - plain - tg["head"] * 0 , 0, 1)
    c = mix(c, p.rgb, np.clip(own, 0, 1))
    edge = np.maximum(prism(q), 0.14 - z)  # distance from the rim of the socket
    hollow = step(0.004, -0.005, edge) * skin
    c = mix(c, lin("#7da552"), step(0.026, 0.010, edge) * step(0.0, 0.006, edge) * plain * step(0.10, 0.15, x) * 0.65)
    c = mix(c, mix(lin("#05191f"), lin("#14504c"), step(0.35, 0.75, fine) * 0.6 + 0.4 * step(0.13, 0.03, np.hypot(x - e[0], y - e[1]))), hollow)
    c = mix(c, mix(lin("#6f9a4c"), lin("#b3b97c"), fine), tg["ridge"] * 0.8 * step(0.0, 0.4, k + 0.2))
    c = mix(c, lin("#a9bd74"), np.clip(tg["ray"] * step(0.1, 0.6, k), 0, 1) * 0.45)
    wv = np.clip(1 - np.abs(noise(P, 45, 4) - 0.5) * 8, 0, 1)
    c = mix(c, mix(lin("#114a40"), lin("#2f7d5c"), 0.5 * wv + 0.5 * fine), np.clip(tg["web"], 0, 1) * (0.9 if cell < 2 * CELL else 0.5))
    tooth = p.mat(CLAW)
    c = c * (1 + 0.45 * np.clip(k, 0, 1) * (1 - tooth))[:, None] * (1 + 0.80 * np.clip(k, -1, 0))[:, None]
    p.rgb = np.clip(c, 0, 1)

    # the small parts: red eyes with an orange spark and a dark slit, stained teeth, bony nodules
    g = G.mesh("skinned", drop=0.0)
    g.shade([p])
    Q, k = g.P * np.where(g.P[:, :1] < 0, (-1, 1, 1), (1, 1, 1)) - e, g.curvature(2)
    t = math.radians(22)
    u, v = Q[:, 0] * math.cos(t) + Q[:, 1] * math.sin(t), -Q[:, 0] * math.sin(t) + Q[:, 1] * math.cos(t)
    iris = np.hypot(u, v) / 0.0165
    red = mix(mix(lin("#ff7a22"), lin("#c81408"), step(0.25, 0.75, iris)), lin("#4a0403"), step(0.85, 1.25, iris))
    red = mix(red, lin("#0a0202"), step(1.1, 0.6, np.hypot(u / 0.0042, v / 0.0150)))
    eye = np.clip(g.tag("eye"), 0, 1)
    fine = fbm(g.P, 40, 4, 7)
    c = mix(g.rgb * (0.65 + 0.7 * fine)[:, None], red, eye)
    nod = np.clip(g.tag("nodule"), 0, 1)
    c = mix(c, mix(lin("#8f8650"), lin("#d8d4a4"), step(0.25, 0.65, fbm(g.P, 28, 4, 2)) * 0.7 + 0.3 * step(0, 0.8, g.N[:, 1])), nod)
    lid = np.clip(g.tag("lid"), 0, 1)
    c = mix(c, lin("#4f8a5a"), lid * step(0.1, 0.6, k) * 0.6)
    g.rgb = np.clip(c * (1 + 0.7 * np.clip(k, -1, 0))[:, None], 0, 1)
    glow = eye * step(1.3, 0.7, iris) * 0.6
    g.mats[:, GLASS] -= glow * g.mats[:, GLASS]
    g.mats[:, LAMP] += glow

    return [joined(p, g)], H.meta(height=2.10, hold=[0.14, 1.08, 0.36], two_legs=True,
                       uniforms={"gloss": 0.42, "scale_size": 0.0, "pore_size": 0.0075, "pore_depth": 0.5, "lamp_color": [1.0, 0.08, 0.03], "lamp_power": 0.40})
