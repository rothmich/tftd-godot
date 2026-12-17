# The Displacer SWS after its painting (patinated bronze, worn edges) and its battle sprites (the proportions, the rear):
# a swimming hull with a huge slanting egg-shaped intake, louvred flanks over a belt of rivets, a round port low on each
# side and the jet in the stern. It has no wheels: it hovers. tank01s.py and tank01p.py put the sonic oscillator or the
# torpedo launcher on top; the turret is the right arm of the rig and turns about the shoulder.
from creature_lib import *

CELL, FAR = 0.0114, 3.2
BRONZE, PATINA, STEEL, DARK, BRASS, WORN = "#7a5c48", "#2f6672", "#6f6a62", "#171a1b", "#b08a3c", "#d6d2b0"

# ---- the hull as a distance field: a height profile, an inward slope in front and a rounded stern ----
HY = [0.00, 0.05, 0.20, 0.36, 0.46, 0.70, 0.88, 0.97, 1.02]
HW = [0.36, 0.45, 0.58, 0.655, 0.635, 0.575, 0.46, 0.33, 0.20]
TOP, BOTTOM = 1.005, 0.05


def hull_d(P):
    x, y, z = np.abs(P[:, 0]), P[:, 1], P[:, 2]
    w = np.interp(y, HY, HW)
    stern = -1.02 + 0.10 * step(0.5, 1.05, y) + 0.16 * step(0.35, 0.0, y)
    w = w * np.sqrt(np.clip(1 - np.clip((-0.45 - z) / 0.62, 0, 1) ** 2 * 0.72, 0.05, 1))  # narrower astern
    w = w * (1 - 0.30 * step(0.45, 1.15, z))
    side = (x - w) * 0.93
    front = (z - (1.12 - 0.64 * y - 0.55 * x * x)) * 0.84
    back = stern + 0.45 * x * x - z
    d = smax(smax(side, np.maximum(y - TOP, BOTTOM - y), 0.10), front, 0.05)
    return smax(d, back, 0.12)


LO, HI = (-0.75, 0.0, -1.1), (0.75, 1.1, 1.15)
HULL = custom(hull_d, LO, HI)


def grown(by):
    return custom(lambda P: hull_d(P) - by, np.array(LO) - by, np.array(HI) + by)


# The plane of the mouth: M its middle, S up along it, N out of it
M, S_, N_ = V3(0, 0.50, 0.825), V3(0, 0.842, -0.539), V3(0, 0.539, 0.842)


def egg(a, size=1.0):
    """The rim of the mouth at angles a (0 = top), narrow below."""
    a = np.asarray(a, float)
    x, v = 0.435 * np.sin(a) * (1 + 0.20 * np.cos(a)), 0.520 * np.cos(a)
    p = M + np.multiply.outer(v * size, S_) + np.multiply.outer(x * size, V3(1, 0, 0))
    return p - np.multiply.outer(0.42 * (x * size) ** 2, N_)


def egg_d(P):
    """How far outside the rim, seen along z, roughly in metres; and how deep behind its plane."""
    q = P - M
    v = q[:, 1] / 0.842 / 0.520
    x = np.abs(q[:, 0]) / 0.435
    x = x / (1 + 0.20 * np.clip(v, -1, 1))
    return (np.hypot(x, v) - 1) * 0.44, q @ N_


def ring(points, r, k=0.01, **kw):
    pts = np.vstack([points, points[:1]])
    return tube(pts, [r] * len(pts))


def yz(c, half, bevel=0.03):
    """A prism along x: a rounded rectangle in the side view."""
    return box((0.6, c[0], c[1]), (0.6, half[0], half[1]), bevel)


def recess(shape, depth):
    """What lies in the hull within `depth` of its surface and inside the shape."""
    return custom(lambda P: np.maximum(shape(P), -(hull_d(P) + depth)), shape.lo, np.minimum(shape.hi, (0.8, 1.2, 1.2)))


def on_hull(shape, out, pattern=None, inner=-0.09):
    """A layer of the hull, out to `out` above its surface, within the shape; pattern(P) < 0 where there is something."""
    def f(P):
        h = hull_d(P)
        d = np.maximum(np.maximum(shape(P), h - out), inner - h)
        return np.maximum(d, pattern(P)) if pattern else d
    return custom(f, shape.lo, np.minimum(shape.hi, (0.8, 1.2, 1.2)))


def on_side(y, z, out=0.0):
    """The point of the starboard side at this height and length."""
    lo, hi = 0.0, 0.9
    for _ in range(30):
        m = (lo + hi) / 2
        lo, hi = (m, hi) if hull_d(np.array([[m, y, z]]))[0] < 0 else (lo, m)
    return V3(lo + out, y, z)


def finish(p, others=()):
    p.shade(others, reach=0.6)
    P, N = p.P, p.N
    k = p.curvature(1)
    metal = (1 - p.mat(LAMP)) * (1 - p.mat(GLASS))
    shellc = p.tag("hull")
    n = fbm(P, 3.2, 4, 21)
    c = p.rgb * (0.80 + 0.40 * fbm(P, 5, 4, 2))[:, None]
    # sea water has turned the bronze green-blue where it does not rub
    green = np.clip(step(0.40, 0.66, n + 0.16 * (1 - p.ao) - 0.12 * np.clip(k, 0, 1)) * 0.85 + step(0.8, 0.45, p.ao) * 0.25, 0, 0.9) * shellc
    c = mix(c, lin(PATINA) * (0.75 + 0.5 * fbm(P, 16, 3, 5))[:, None], green)
    drips = step(0.60, 0.78, fbm(P * (1, 0.12, 1), 24, 3, 7)) * step(0.35, 0.6, fbm(P, 4, 2, 8)) * shellc
    c = mix(c, lin("#4b8d8a"), drips * 0.35)
    c = mix(c, lin("#15130f"), np.clip(step(0.72, 0.30, p.ao) * 0.7, 0, 0.8) * metal)
    worn = np.clip(step(0.16, 0.50, k) * step(0.36, 0.62, fbm(P, 13, 3, 4)), 0, 1) * metal * (1 - p.tag("inside"))
    c = mix(c, lin(WORN), worn * 0.65)
    p.rgb = np.clip(c, 0, 1)
    return p


def hull(cell):
    F = Field((-0.80, -0.02, -1.16), (0.80, 1.12, 1.20), cell)
    H = dict(color=BRONZE, mat=METAL)
    F.add(HULL, 0.0, tag="hull", **H)
    # seams of the plates
    for z in (0.335, -0.045):
        F.cut(custom(lambda P, z=z: np.maximum(np.abs(P[:, 2] - z + (P[:, 1] - 0.5) * 0.18) - 0.008, -(hull_d(P) + 0.014)), LO, HI), 0.003, DARK, METAL)
    # belt of the hull and what runs along the back
    belt = custom(lambda P: np.hypot(np.maximum(np.abs(P[:, 1] - 0.395) - 0.016, 0), np.maximum(hull_d(P) - 0.012, 0)) - 0.016, np.array(LO) - 0.05, np.array(HI) + 0.05)
    F.add(belt.cut_by(custom(lambda P: 0.62 - P[:, 2], LO, HI)), 0.012, tag="hull", **H)
    F.add(tube([(0, 1.005, 0.40), (0, 1.012, 0.10), (0, 1.010, -0.45), (0, 0.985, -0.72)], [0.030, 0.034, 0.034, 0.026]), 0.02, tag="hull", **H)
    F.add(on_hull(box((0, 0.9, -0.50), (0.60, 0.46, 0.040), 0.02), 0.030), 0.010, tag="hull", **H)

    # ---- the flanks ----
    for z in (-0.655, -0.345):
        w = 0.125
        frame, well = yz((0.700, z), (0.180, w + 0.030), 0.07), yz((0.700, z), (0.148, w), 0.05)
        F.add(on_hull(frame, 0.026), 0.012, both=True, tag="hull", **H)
        F.cut(recess(well, 0.060), 0.008, DARK, METAL, both=True)

        def slats(P):  # leaning louvres
            ph = ((P[:, 1] + (hull_d(P) + 0.03) * 0.45) / 0.043) % 1.0
            return (np.abs(ph - 0.5) - 0.23) * 0.043
        F.add(on_hull(yz((0.700, z), (0.152, w + 0.004), 0.05), 0.004, slats, -0.066), 0.0, STEEL, METAL, both=True)
    for y in (0.61, 0.79):  # little hatches between the grilles
        F.cut(recess(yz((y, -0.50), (0.045, 0.012), 0.010), 0.03), 0.003, DARK, METAL, both=True)

    def ribs(P):
        ph = (P[:, 1] / 0.040) % 1.0
        return (np.abs(ph - 0.5) - 0.30) * 0.040
    F.add(on_hull(yz((0.655, -0.120), (0.200, 0.050), 0.02), 0.030, ribs), 0.006, STEEL, METAL, both=True)
    F.add(on_hull(yz((0.655, 0.150), (0.165, 0.135), 0.03), 0.010), 0.004, both=True, tag="hull", **H)  # the plain plate
    for dy in (-0.135, 0.135):
        for dz in (-0.105, 0.105):
            F.add(sphere(on_side(0.655 + dy, 0.150 + dz, 0.010), 0.013), 0.003, WORN, METAL, both=True)
    for i in range(7):  # rivets on the belt
        F.add(ellipsoid(on_side(0.462, -0.83 + i * 0.112, 0.004), (0.026, 0.036, 0.038)), 0.004, "#a08a70", METAL, both=True)
    # below the belt: slits, some with a lamp behind, and the round port
    for i, z in enumerate((-0.80, -0.665, -0.53, -0.395, -0.26, 0.36, 0.48, 0.60)):
        lean = 0.030 if z > 0 else 0.042
        F.cut(recess(yz((0.225, z), (0.090, lean), 0.026), 0.075), 0.010, DARK, METAL, both=True)
        if i in (1, 4):
            F.add(on_hull(yz((0.225, z), (0.076, lean - 0.012), 0.016), -0.040, None, -0.085), 0.0, "#b7e05a", LAMP, both=True)
    port = V3(0.60, 0.235, 0.060)
    F.add(cylinder(port - (0.20, 0, 0), port + (0.045, 0, 0), 0.172, 0.03, 0.160), 0.02, both=True, tag="hull", **H)
    F.add(torus(port + (0.045, 0, 0), (1, 0, 0), 0.142, 0.026), 0.012, BRONZE, METAL, both=True, tag="hull")
    F.cut(cylinder(port - (0.10, 0, 0), port + (0.2, 0, 0), 0.116), 0.008, DARK, METAL, both=True, tag="inside")
    F.add(torus(port - (0.030, 0, 0), (1, 0, 0), 0.100, 0.016), 0.0, STEEL, METAL, both=True)
    F.add(cylinder(port - (0.14, 0, 0), port - (0.020, 0, 0), 0.032, 0.012), 0.0, BRASS, METAL, both=True)
    for i in range(6):
        a = i / 6 * math.tau
        u = V3(0, math.sin(a), math.cos(a))
        F.add(cone(port - (0.070, 0, 0) + u * 0.02, port - (0.055, 0, 0) + u * 0.112, 0.012, 0.016), 0.0, STEEL, METAL, both=True)

    # ---- the mouth: a funnel with plates like the gullet of a whale, and a turbine at its end ----
    def funnel(P):
        out, deep = egg_d(P)
        return smax(out + 0.030 + 0.20 * np.clip(-deep, 0, 1.0) ** 1.5, -(deep + 0.86), 0.04)
    F.cut(custom(funnel, (-0.5, 0.0, -0.15), (0.5, 1.1, 1.3)), 0.012, "#241d19", METAL, tag="inside")
    for i in range(4):
        t = 0.13 + i * 0.155

        def plates(P, t=t):
            out, deep = egg_d(P)
            wall = out + 0.030 + 0.20 * np.clip(-deep, 0, 1.0) ** 1.5
            h = -deep - t
            return np.maximum(np.maximum(-wall - 0.046 * step(-0.07, 0.065, h), wall - 0.03), np.abs(h) - 0.065)
        F.add(custom(plates, (-0.5, 0.0, -0.15), (0.5, 1.1, 1.1)), 0.004, "#5a473b", METAL, tag="inside")
    hub, ahead = M + V3(0, 0.02, -0.80), V3(0, 0, 1)
    for i in range(9):
        a = i / 9 * math.tau
        u = V3(math.sin(a), math.cos(a), 0)
        side = np.cross(ahead, u)
        F.add(plate([hub + u * 0.03 + side * 0.025, hub + u * 0.34 + side * 0.085 + ahead * 0.02, hub + u * 0.34 - side * 0.050 - ahead * 0.05, hub + u * 0.03 - side * 0.025], 0.016), 0.004, "#6a6e6c", METAL, tag="inside")
    F.add(cone(hub - ahead * 0.05, hub + ahead * 0.12, 0.085, 0.030), 0.01, BRASS, METAL, tag="inside")
    rim = egg(np.linspace(0, math.tau, 36, endpoint=False))
    F.add(ring(rim, 0.052), 0.022, "#8d7a62", METAL, tag="hull")
    for a in (0.0, math.pi):  # the clasps above and below
        pts = egg([a - 0.20, a - 0.1, a, a + 0.1, a + 0.20])
        F.add(tube(pts, [0.054, 0.061, 0.063, 0.061, 0.054]), 0.010, "#b9b394", METAL)
    for a in (0.75, 2.35):
        for s in (-1, 1):
            pts = egg(np.linspace(s * a - 0.16, s * a + 0.16, 5))
            F.add(tube(pts, [0.050, 0.057, 0.058, 0.057, 0.050]), 0.008, "#a39a7e", METAL)
    # struts from the rim down to the belt
    F.add(tube([egg(1.70) - (0, 0, 0.01), on_side(0.46, 0.46, 0.0), on_side(0.41, 0.28, 0.01)], [0.034, 0.032, 0.026]), 0.02, "#8d7a62", METAL, both=True, tag="hull")

    # ---- the stern: the jet in its ring ----
    J = V3(0, 0.50, -0.93)
    F.add(cylinder(J + (0, 0, 0.25), J + (0, 0, -0.10), 0.315, 0.03, 0.285), 0.03, tag="hull", **H)
    F.add(torus(J + (0, 0, -0.10), (0, 0, 1), 0.262, 0.036), 0.012, "#8d7a62", METAL, tag="hull")
    F.cut(cylinder(J + (0, 0, 0.16), J + (0, 0, -0.3), 0.200, 0.0, 0.235), 0.008, DARK, METAL, tag="inside")
    for R in (0.165, 0.105):
        F.add(torus(J + (0, 0, -0.02), (0, 0, 1), R, 0.013), 0.0, STEEL, METAL, tag="inside")
    for i in range(10):
        a = i / 10 * math.tau
        u, v = V3(math.cos(a), math.sin(a), 0), V3(-math.sin(a), math.cos(a), 0)
        F.add(plate([J + u * 0.02 + v * 0.02 + (0, 0, 0.04), J + u * 0.21 + v * 0.045 + (0, 0, 0.06), J + u * 0.21 - v * 0.030 + (0, 0, 0.01), J + u * 0.02 - v * 0.02 + (0, 0, 0.02)], 0.013), 0.003, "#59605f", METAL, tag="inside")
    F.add(cone(J + (0, 0, 0.06), J + (0, 0, -0.05), 0.055, 0.020), 0.006, BRASS, METAL, tag="inside")
    for s in (-1, 1):  # small steering jets
        for y in (0.22, 0.80):
            q = V3(s * 0.27, y, -0.90 if y < 0.5 else -0.86)
            F.add(cylinder(q + (0, 0, 0.14), q + (0, 0, -0.075), 0.060, 0.012), 0.015, tag="hull", **H)
            F.cut(cylinder(q + (0, 0, 0.0), q + (0, 0, -0.2), 0.038), 0.004, "#0a1213", METAL, tag="inside")
    return F.mesh("torso")


TURRET = V3(0, 1.005, -0.12)


def bearing(F, y):
    F.add(cylinder((0, y - 0.06, TURRET[2]), (0, y + 0.035, TURRET[2]), 0.225, 0.012), 0.0, STEEL, METAL)
    for i in range(12):
        a = i / 12 * math.tau
        F.add(sphere((math.cos(a) * 0.205, y + 0.036, TURRET[2] + math.sin(a) * 0.205), 0.012), 0.003, "#b5b09a", METAL)


def wedge(y0, y1, z0, z1, wf, wb, drop, bevel):
    """A hood: wide in front (z1), narrower and lower astern."""
    def f(P):
        t = np.clip((P[:, 2] - z0) / (z1 - z0), 0, 1)
        top = y1 - drop * (1 - t) ** 1.6
        w = wb + (wf - wb) * t - 0.10 * np.clip(P[:, 1] - (y0 + y1) / 2, 0, 1) * 0.6
        a = np.stack([np.abs(P[:, 0]) - w, np.maximum(P[:, 1] - top, y0 - P[:, 1]), np.maximum(P[:, 2] - z1, z0 - P[:, 2])], 1) + bevel
        return (np.linalg.norm(np.maximum(a, 0), axis=1) + np.minimum(a.max(1), 0) - bevel) * 0.92
    return custom(f, (-wf - 0.02, y0, z0), (wf + 0.02, y1, z1))


def sonic(cell):
    """The painting's turret: a hood with a wide window of green light, the oscillator's ring behind the glass."""
    y = TURRET[1]
    F = Field((-0.36, y - 0.08, -0.56), (0.36, y + 0.42, 0.42), cell * 0.8)
    bearing(F, y)
    F.add(wedge(y + 0.030, y + 0.335, -0.48, 0.31, 0.285, 0.170, 0.150, 0.045), 0.004, BRONZE, METAL, tag="hull")
    F.add(box((0, y + 0.182, 0.315), (0.300, 0.160, 0.032), 0.030), 0.010, "#8d7a62", METAL, tag="hull")
    F.cut(box((0, y + 0.182, 0.36), (0.238, 0.105, 0.14), 0.040), 0.010, "#101716", METAL, tag="inside")
    F.add(box((0, y + 0.182, 0.235), (0.226, 0.094, 0.012), 0.010), 0.0, "#8fe23a", LAMP)
    for R, r, c in ((0.074, 0.014, BRASS), (0.042, 0.010, "#e3c04a")):
        F.add(torus((0, y + 0.182, 0.258), (0, 0, 1), R, r), 0.0, c, METAL)
    F.add(cone((0, y + 0.182, 0.235), (0, y + 0.182, 0.300), 0.026, 0.010), 0.0, "#e3c04a", METAL)
    for x in (-0.150, 0.150):
        F.add(cylinder((x, y + 0.075, 0.262), (x, y + 0.290, 0.262), 0.008), 0.0, STEEL, METAL)
    for z in (-0.02, 0.07, 0.16):  # slits in the cheeks
        F.cut(box((0.28, y + 0.185, z), (0.060, 0.072, 0.022), 0.018), 0.006, DARK, METAL, both=True)
    F.add(tube([(0, y + 0.338, 0.28), (0, y + 0.336, 0.0), (0, y + 0.275, -0.28), (0, y + 0.19, -0.44)], [0.016, 0.020, 0.020, 0.014]), 0.012, BRONZE, METAL, tag="hull")
    for x in (-0.245, 0.245):
        for yy in (0.060, 0.305):
            F.add(sphere((x, y + yy, 0.345), 0.013), 0.003, WORN, METAL)
    return F.mesh("right_arm"), [0, float(y + 0.182), 0.36]


def torpedoes(cell):
    """The launcher of the battle sprite: a domed hood, two pulse wave torpedoes showing their orange noses, and below
    them the slot they are loaded through, over a lip."""
    y = TURRET[1]
    F = Field((-0.38, y - 0.08, -0.60), (0.38, y + 0.46, 0.46), cell * 0.8)
    bearing(F, y)
    F.add(wedge(y + 0.030, y + 0.185, -0.46, 0.30, 0.315, 0.205, 0.040, 0.050), 0.004, BRONZE, METAL, tag="hull")  # below

    def dome(P):
        q = (P - V3(0, y + 0.150, -0.075)) / V3(0.262, 0.225, 0.345)
        r = np.sum(np.abs(q) ** 3.2, axis=1) ** (1 / 3.2)
        return np.maximum((r - 1) * 0.225, y + 0.12 - P[:, 1])
    F.add(custom(dome, (-0.28, y + 0.1, -0.44), (0.28, y + 0.39, 0.30)), 0.020, BRONZE, METAL, tag="hull")
    F.cut(box((0, y + 0.112, 0.31), (0.225, 0.034, 0.115), 0.026), 0.008, "#0c1011", METAL, tag="inside")   # the loading slot
    F.add(box((0, y + 0.058, 0.300), (0.262, 0.022, 0.034), 0.018), 0.012, "#8d7a62", METAL, tag="hull")
    F.add(box((0, y + 0.250, 0.205), (0.212, 0.084, 0.075), 0.050), 0.018, "#8d7a62", METAL, tag="hull")     # the frame
    F.cut(box((0, y + 0.250, 0.30), (0.176, 0.056, 0.130), 0.036), 0.008, "#16343c", METAL, tag="inside")
    for x in (-0.088, 0.088):
        b = V3(x, y + 0.250, 0.215)
        F.add(cylinder(b - (0, 0, 0.10), b, 0.050, 0.008), 0.0, "#8fa6aa", METAL)
        F.add(ellipsoid(b, (0.050, 0.050, 0.082)), 0.0, "#e2571a", HARD, tag="nose")
        F.add(torus(b - (0, 0, 0.004), (0, 0, 1), 0.050, 0.008), 0.0, "#2c3436", METAL)
        F.add(cylinder((x * 1.25, y + 0.225, -0.34), (x * 1.25, y + 0.225, -0.475), 0.052, 0.012), 0.014, BRONZE, METAL, tag="hull")
        F.cut(cylinder((x * 1.25, y + 0.225, -0.40), (x * 1.25, y + 0.225, -0.6), 0.034), 0.004, DARK, METAL, tag="inside")  # exhausts
    F.add(box((0, y + 0.250, 0.245), (0.010, 0.056, 0.022), 0.006), 0.004, STEEL, METAL)
    F.add(tube([(0, y + 0.376, 0.12), (0, y + 0.380, -0.08), (0, y + 0.340, -0.30)], [0.014, 0.018, 0.013]), 0.010, BRONZE, METAL, tag="hull")
    F.add(box((0.115, y + 0.360, -0.06), (0.046, 0.020, 0.085), 0.014), 0.010, STEEL, METAL, both=True)       # hatches
    for z in (-0.20, -0.09, 0.02, 0.13):
        F.cut(box((0.30, y + 0.108, z), (0.060, 0.034, 0.024), 0.016), 0.004, DARK, METAL, both=True)
    for yy in (0.168,):
        for z in (-0.30, 0.22):
            F.add(sphere((0.268 if z > 0 else 0.225, y + yy, z), 0.012), 0.003, WORN, METAL, both=True)
    return F.mesh("right_arm"), [0, float(y + 0.250), 0.40]


def build_with(turret, cell):
    h = hull(cell)
    g, hold = turret(cell)
    finish(h, (g,))
    finish(g, (h,))
    nose = g.tag("nose")
    g.rgb = mix(g.rgb, lin("#d9480f") * (0.8 + 0.3 * fbm(g.P, 9, 3, 1))[:, None], step(0.4, 0.8, nose))
    t = [float(v) for v in TURRET]
    return [h, g], {
        "height": 1.40, "shoulder": t, "elbow": [0, t[1] + 0.18, 0.10], "palm": hold, "hip": [0, 0.50, 0.0], "hold": hold, "has_neck": False,
        "uniforms": {"shell_gloss": 0.5, "shell_bumps": 0.3, "lamp_color": [0.42, 0.95, 0.16], "lamp_power": 0.9, "rim_strength": 0.08}}
