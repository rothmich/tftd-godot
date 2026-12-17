# The Triscene after its painting: a long, low lizard on all fours, orange-brown and stringy, haunches as high as the back;
# a long flat skull with a pale jaw, grey folds round the red eye and needle teeth; blue sonic cannons strapped on both
# shoulders. The torso is meshed in three bits of different fineness (body, head, harness) that are put together at the end.
import bpy
from creature_lib import *

CELL = 0.0140   # of the body; head, feet and guns are finer
FAR = 2.0
NEAR_TRIS, FAR_TRIS = 345000, 34000
ORANGE, RUST, DEEP, GLOW = "#8c4218", "#602a11", "#2a100a", "#b27c52"
PALE, GREY, BLACK = "#8e745e", "#403b31", "#150a08"
BLUE, RED, STRAP = "#2f7596", "#8e130e", "#2c4440"
SEAM = 1.05     # where the mesh of the head takes over from that of the body
OPEN = 14.0     # degrees of the mouth

SH, EL, WR = V3(0.48, 1.35, 0.62), V3(0.68, 0.86, 0.42), V3(0.64, 0.27, 0.74)
HIP, KNEE, ANK = V3(0.46, 1.30, -0.62), V3(0.76, 0.93, -0.16), V3(0.68, 0.34, -0.74)
TAIL = [(0, 1.42, -0.60), (0.01, 1.33, -0.88), (0.04, 1.14, -1.16), (0.09, 0.88, -1.42), (0.16, 0.62, -1.63), (0.25, 0.40, -1.80),
        (0.36, 0.24, -1.91), (0.48, 0.15, -1.97), (0.60, 0.105, -1.98), (0.70, 0.085, -1.94), (0.77, 0.095, -1.88), (0.81, 0.13, -1.82)]
TAIL_R = [0.33, 0.295, 0.25, 0.21, 0.175, 0.145, 0.115, 0.088, 0.065, 0.046, 0.028, 0.010]
HEAD_AT, PITCH = V3(0, 1.585, 1.00), 7.0


def loft(zs, w, top, bot, n=2.2):
    """A body along z: half width, top and bottom at the places zs; n > 2 is boxier."""
    c, _ = resample(np.stack([zs, w, top, bot], 1), 0)
    z, w, t, b = c.T

    def f(P):
        zz = P[:, 2]
        ww = np.maximum(np.interp(zz, z, w), 1e-3)
        tt, bb = np.interp(zz, z, t), np.interp(zz, z, b)
        h = np.maximum((tt - bb) / 2, 1e-3)
        x, y = np.abs(P[:, 0]), np.abs(P[:, 1] - (tt + bb) / 2)
        q = ((x / ww) ** n + (y / h) ** n) ** (1 / n)
        g = np.hypot(x / (ww * ww), y / (h * h)) / np.maximum(q, 1e-6)
        d = (q - 1) / np.maximum(g, 1 / np.maximum(ww, h))
        return np.maximum(d, np.maximum(z[0] - zz, zz - z[-1])) * 0.9
    m = max(w)
    return Prim(f, (-m, min(b), z[0]), (m, max(t), z[-1]))


def skull(p):
    """From the frame of the head (z along the skull, y = 0 at the bite) into the world."""
    return p.turned((1, 0, 0), PITCH).moved(HEAD_AT)


def to_skull(P):
    return (P - HEAD_AT) @ rot((1, 0, 0), PITCH)


def lip_y(z):
    """The upper edge of the mouth: a slight wave, drooping to the corner."""
    return np.interp(z, [0.10, 0.22, 0.36, 0.52, 0.70, 0.84, 0.92], [-0.035, -0.022, 0.002, -0.004, 0.012, 0.002, 0.012])


def jaw_y(z):
    return lip_y(z) - 0.006 - math.tan(math.radians(OPEN)) * np.maximum(z - 0.20, 0)


SKULL_Z = [-0.10, 0.02, 0.14, 0.26, 0.38, 0.50, 0.64, 0.76, 0.85, 0.905, 0.925]
SKULL_W = [0.170, 0.215, 0.250, 0.240, 0.208, 0.172, 0.142, 0.124, 0.104, 0.066, 0.012]
JAW_W = [0.150, 0.205, 0.238, 0.232, 0.200, 0.164, 0.132, 0.112, 0.090, 0.050, 0.010]


def outline(inset, z0, jaw=False):
    """Points (x, z) along the right edge of the mouth, from the corner to the middle of the front."""
    z = np.linspace(z0, 0.925 - inset, 200)
    w = np.interp(z + inset * step(0.80, 0.9, z), SKULL_Z, JAW_W if jaw else SKULL_W) - inset
    return np.stack([np.maximum(w, 0.004), z], 1)


def along(q, n, t0=0.0, t1=1.0):
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]
    t = np.linspace(t0, t1, n) * s[-1]
    return np.stack([np.interp(t, s, q[:, 0]), np.interp(t, s, q[:, 1])], 1)


def spindle(a, b, r, bow=(0, 0, 0), e=0.45):
    """A muscle from a to b, thickest in the middle, bowed outward."""
    a, b, bow = V3(a), V3(b), V3(bow)
    return tube([a, a * 0.72 + b * 0.28 + bow * 0.8, a * 0.4 + b * 0.6 + bow, b], [r * e, r, r * 0.92, r * e * 0.8])


def trunk(F):
    """Everything of flesh but the legs."""
    z = [-1.00, -0.80, -0.55, -0.25, 0.10, 0.45, 0.72, 0.95, 1.15, 1.30]
    F.add(loft(z, [0.20, 0.300, 0.350, 0.335, 0.375, 0.385, 0.330, 0.255, 0.225, 0.15],
               [1.56, 1.680, 1.735, 1.690, 1.655, 1.665, 1.685, 1.715, 1.760, 1.74],
               [1.14, 1.060, 1.010, 1.000, 0.930, 0.930, 1.060, 1.265, 1.390, 1.45], 2.1), 0.0, ORANGE)
    F.add(tube(TAIL, TAIL_R), 0.10, ORANGE, tag="tail")
    # haunch, shoulder blade, breast, the bundles of the neck
    F.add(ellipsoid((0.27, 1.45, -0.62), (0.21, 0.30, 0.34)), 0.08, ORANGE, both=True)
    F.add(spindle((0.12, 1.70, 0.66), (0.43, 1.28, 0.60), 0.115, (0.05, 0.05, 0)), 0.05, ORANGE, both=True)
    F.add(spindle((0.10, 1.68, 0.36), (0.44, 1.24, 0.50), 0.095, (0.06, 0.04, -0.05)), 0.05, ORANGE, both=True)
    F.add(spindle((0.05, 1.10, 0.86), (0.42, 1.18, 0.52), 0.120, (0.02, -0.06, 0.04)), 0.06, ORANGE, both=True)
    F.add(spindle((0.175, 1.69, 1.16), (0.36, 1.50, 0.66), 0.075, (0.02, 0.02, 0)), 0.035, ORANGE, both=True)
    F.add(spindle((0.205, 1.58, 1.14), (0.34, 1.32, 0.68), 0.070, (0.02, 0.0, 0.02)), 0.030, ORANGE, both=True)
    F.add(spindle((0.165, 1.46, 1.14), (0.16, 1.12, 0.80), 0.062, (0.05, -0.02, 0.03)), 0.030, ORANGE, both=True)
    F.add(spindle((0.11, 1.70, -0.30), (0.10, 1.66, 0.55), 0.070, (0.03, 0.01, 0)), 0.04, ORANGE, both=True)   # along the spine
    F.add(spindle((0.30, 1.14, 0.42), (0.28, 1.16, -0.50), 0.10, (0.06, -0.03, 0)), 0.07, ORANGE, both=True)   # flank
    # ribs under the hide
    for i in range(8):
        a = 0.40 - i * 0.105
        F.add(tube([(0.25, 1.62, a + 0.05), (0.385 - i * 0.004, 1.42, a), (0.385 - i * 0.005, 1.20, a - 0.05), (0.26, 1.02, a - 0.05)], [0.016, 0.024, 0.024, 0.012]),
              0.030, ORANGE, both=True)
    # the knobs of the spine, down to the tail
    line = resample([(0, 1.725, 1.00), (0, 1.700, 0.72), (0, 1.672, 0.40), (0, 1.665, 0.08), (0, 1.700, -0.28), (0, 1.735, -0.58)], 0, 4)[0]
    for q in line:
        F.add(ellipsoid(q, (0.024, 0.026, 0.040)), 0.035, ORANGE)
    tp, tr = resample(TAIL, TAIL_R, 3)
    for i in range(3, len(tp) - 3):
        F.add(ellipsoid(tp[i] + (0, tr[i] * 0.97, 0), (0.012 + tr[i] * 0.07, 0.014 + tr[i] * 0.06, 0.012 + tr[i] * 0.09)), 0.02, ORANGE)
    F.add(tube([(0, 1.470, 1.28), (0, 1.350, 1.06), (0, 1.170, 0.84), (0, 1.080, 0.62)], [0.10, 0.150, 0.170, 0.14]), 0.05, ORANGE)   # throat
    # wrinkles of the throat and neck
    for i in range(7):
        zc = 1.13 - i * 0.062
        yc = np.interp(zc, [0.7, 0.95, 1.15], [0.975, 1.115, 1.285])
        F.cut(tube([(0.0, yc - 0.03, zc + 0.035), (0.10, yc + 0.02, zc + 0.02), (0.165, yc + 0.11, zc - 0.02), (0.205, yc + 0.24, zc - 0.05)], [0.015, 0.015, 0.011, 0.005]), 0.022, both=True)
    head(F)


def head(F):
    S = lambda p, *a, **k: F.add(skull(p), *a, **k)
    top = [0.160, 0.195, 0.222, 0.240, 0.232, 0.196, 0.160, 0.138, 0.120, 0.090, 0.050]
    S(loft(SKULL_Z, SKULL_W, top, [-0.09, -0.07, -0.06, -0.05, -0.05, -0.05, -0.04, -0.03, -0.02, 0.0, 0.02], 2.5), 0.06, ORANGE, tag="skull")
    jt = 0.03 + jaw_y(np.array(SKULL_Z))
    S(loft(SKULL_Z, JAW_W, jt, jt - [0.16, 0.21, 0.245, 0.235, 0.205, 0.170, 0.145, 0.135, 0.130, 0.105, 0.060], 2.3), 0.035, PALE, tag="jaw")
    # cheek: the jaw muscle, behind the corner of the mouth
    S(ellipsoid((0.185, 0.015, 0.085), (0.085, 0.145, 0.135)), 0.04, ORANGE, both=True, tag="skull")
    # between the jaws
    wedge = custom(lambda P: np.maximum(np.maximum(P[:, 1] - lip_y(P[:, 2]), jaw_y(P[:, 2]) - P[:, 1]), 0.205 - P[:, 2]) * 0.95, (-0.35, -0.36, 0.20), (0.35, 0.04, 1.02))
    F.cut(skull(wedge), 0.012, "#2a0c0e", WET, tag="mouth")
    hollow = [0.16, 0.30, 0.45, 0.60, 0.75, 0.84, 0.875]
    ww = np.maximum(np.interp(hollow, SKULL_Z, SKULL_W) - 0.050, 0.006)
    ww[0], ww[-1] = 0.05, 0.01
    lu, lj = lip_y(np.array(hollow)), jaw_y(np.array(hollow))
    F.cut(skull(loft(hollow, ww, lu + [0.01, 0.045, 0.055, 0.055, 0.045, 0.03, 0.01], lu - 0.06)), 0.012, "#2a0c0e", WET, tag="mouth")
    F.cut(skull(loft(hollow, np.maximum(ww - 0.006, 0.006), lj + 0.06, lj - [0.01, 0.05, 0.055, 0.05, 0.04, 0.03, 0.01])), 0.012, "#2a0c0e", WET, tag="mouth")
    S(tube([(0, jaw_y(0.25) - 0.02, 0.22), (0, jaw_y(0.40) + 0.008, 0.40), (0.006, jaw_y(0.58) + 0.018, 0.58), (0.0, jaw_y(0.74) + 0.010, 0.74)], [0.06, 0.062, 0.052, 0.020], ((0, 1, 0), 0.5)),
      0.01, "#5a2c34", WET, tag="tongue")
    # lips and gums
    for f, jaw in ((lip_y, False), (jaw_y, True)):
        q = along(outline(0.012, 0.20, jaw), 12)
        d = 0.010 if not jaw else -0.012
        S(tube([(x, f(z) + d, z) for x, z in q], [0.012] + [0.016] * 10 + [0.017]), 0.012, "#87705c", both=True, tag="lip", soft=0.003)
        q = along(outline(0.032, 0.24, jaw), 12)
        S(tube([(x, f(z) + d * 0.5, z) for x, z in q], [0.010] + [0.014] * 11), 0.008, "#5e1a18", WET, both=True, tag="gum", soft=0.002)
    # the ridges from the brows to the nostrils, the brow, the folds under and behind the eye
    S(tube([(0.215, 0.165, 0.16), (0.218, 0.208, 0.27), (0.190, 0.222, 0.37), (0.150, 0.192, 0.47), (0.112, 0.160, 0.62), (0.085, 0.142, 0.76), (0.070, 0.126, 0.85)],
           [0.018, 0.032, 0.032, 0.022, 0.017, 0.016, 0.018]), 0.022, ORANGE, both=True, tag="skull")
    S(tube([(0, 0.215, 0.05), (0, 0.243, 0.25), (0, 0.205, 0.46), (0, 0.160, 0.66)], [0.02, 0.024, 0.018, 0.008]), 0.04, ORANGE, tag="skull")
    F.cut(skull(tube([(0.07, 0.232, 0.36), (0.065, 0.195, 0.50), (0.048, 0.160, 0.66), (0.035, 0.145, 0.78)], [0.010, 0.013, 0.011, 0.006])), 0.018, both=True)
    S(tube([(0.205, 0.105, 0.48), (0.232, 0.088, 0.34), (0.250, 0.080, 0.20), (0.245, 0.060, 0.07)], [0.010, 0.018, 0.020, 0.014]), 0.016, GREY, both=True, tag="fold")
    S(tube([(0.178, 0.072, 0.62), (0.208, 0.052, 0.47), (0.240, 0.040, 0.32), (0.262, 0.030, 0.18), (0.262, -0.02, 0.06)], [0.008, 0.014, 0.019, 0.020, 0.013]), 0.015, ORANGE, both=True, tag="skull")
    S(tube([(0.240, 0.128, 0.24), (0.246, 0.130, 0.14), (0.228, 0.110, 0.02)], [0.010, 0.015, 0.010]), 0.013, GREY, both=True, tag="fold")
    for y0, y1 in ((0.185, 0.150), (0.112, 0.065)):  # more of them behind the eye, running into the neck
        S(tube([(0.205, y0 * 0.5 + 0.076, 0.245), (0.243, y0, 0.16), (0.226, (y0 + y1) / 2, 0.07), (0.180, y1, 0.0)], [0.007, 0.013, 0.012, 0.006]), 0.016, GREY, both=True, tag="fold")
    F.cut(skull(tube([(0.175, 0.118, 0.56), (0.212, 0.104, 0.42), (0.246, 0.104, 0.26), (0.252, 0.098, 0.10)], [0.004, 0.007, 0.007, 0.004])), 0.008, both=True)
    for pts in ([(0.215, 0.092, 0.46), (0.250, 0.066, 0.30), (0.272, 0.055, 0.15), (0.262, 0.02, 0.02)],
                [(0.150, 0.045, 0.74), (0.192, 0.030, 0.58), (0.228, 0.018, 0.40), (0.262, -0.002, 0.24), (0.272, -0.035, 0.12)]):
        F.cut(skull(tube(pts, [0.004] + [0.007] * (len(pts) - 2) + [0.003])), 0.010, both=True)
    # folds along the pale jaw
    for k in range(4):
        F.cut(skull(tube([(0.268 - k * 0.012, -0.075 - k * 0.045, 0.06 + k * 0.02), (0.250 - k * 0.020, jaw_y(0.26) - 0.055 - k * 0.040, 0.26), (0.190 - k * 0.022, jaw_y(0.46) - 0.050 - k * 0.030, 0.46),
                          (0.140 - k * 0.016, jaw_y(0.66 - k * 0.04) - 0.045 - k * 0.024, 0.66 - k * 0.04)], [0.004, 0.007, 0.006, 0.003])), 0.012, both=True)
    # nostril
    S(ellipsoid((0.066, 0.108, 0.848), (0.036, 0.030, 0.044)), 0.018, ORANGE, both=True, tag="skull")
    F.cut(skull(ellipsoid((0.086, 0.116, 0.858), (0.020, 0.015, 0.027)).turned((0, 1, 0), 18, (0.086, 0.116, 0.858))), 0.007, BLACK, WET, both=True, tag="nostril")
    # the eye
    F.cut(skull(ellipsoid((0.252, 0.152, 0.335), (0.060, 0.036, 0.066))), 0.016, GREY, both=True, tag="fold")
    S(sphere((0.184, 0.152, 0.337), 0.055), 0.0, "#b00d08", LAMP, both=True, soft=0.0012, tag="eye")
    S(ellipsoid((0.236, 0.152, 0.345), (0.0075, 0.029, 0.009)).turned((1, 0, 0), 12, (0.236, 0.152, 0.345)), 0.0, "#070202", GLASS, both=True, soft=0.001, tag="pupil")
    S(tube([(0.186, 0.150, 0.402), (0.212, 0.181, 0.375), (0.226, 0.193, 0.335), (0.218, 0.178, 0.290), (0.205, 0.150, 0.268)], [0.008, 0.013, 0.015, 0.013, 0.007]), 0.006, "#5a4b3a", both=True, tag="fold", soft=0.002)
    S(tube([(0.186, 0.150, 0.402), (0.213, 0.124, 0.378), (0.228, 0.114, 0.335), (0.219, 0.125, 0.290), (0.205, 0.150, 0.268)], [0.007, 0.010, 0.011, 0.010, 0.006]), 0.006, "#5a4b3a", both=True, tag="fold", soft=0.002)


def teeth(F, cell):
    rng = np.random.default_rng(5)
    for f, jaw, n in ((lip_y, False, 19), (jaw_y, True, 18)):
        for side in (-1, 1):
            q = along(outline(0.028, 0.27, jaw), n, 0.025 if jaw else 0.0, 0.93 if jaw else 0.955)
            for i, (x, z) in enumerate(q):
                t = i / (n - 1)
                size = (0.050 + 0.050 * math.sin(min(t * 1.25, 1) * math.pi) ** 0.8) * rng.uniform(0.62, 1.15) * (0.9 if jaw else 1.0)
                size = min(size * (1.15 if t > 0.86 else 1.0), 0.016 + 0.52 * (lip_y(z) - jaw_y(z)))
                s = 1 if jaw else -1
                r = max(0.0105 * (0.7 + size * 4), cell * 0.9)
                a = V3(side * x, f(z) - s * 0.014, z)
                lean = V3(side * rng.uniform(0.0, 0.10) * size, 0, rng.uniform(-0.05, 0.12) * size)
                m = a + V3(0, s * (0.014 + size * 0.55), 0) + lean
                b = a + V3(0, s * (0.014 + size), -0.22 * size) + lean
                F.add(skull(tube([a, m, b], [r, r * 0.72, max(0.0022, cell * 0.25)])), 0.002, "#c4b994", CLAW, soft=0.0015, tag="tooth")


def foot(F, at, toes, r, claw, width):
    """Long knuckled toes with thin curved claws; toes: (degrees outward, length)."""
    for deg, L in toes:
        d = V3(math.sin(math.radians(deg)), 0, math.cos(math.radians(deg)))
        s = V3(math.cos(math.radians(deg)), 0, -math.sin(math.radians(deg)))
        o = V3(at) + s * width * math.sin(math.radians(deg)) * 1.2
        p = [o + V3(0, 0.035, 0) - d * 0.06, o + d * L * 0.30 + V3(0, 0.055, 0), o + d * L * 0.58 + V3(0, 0.050, 0), o + d * L * 0.82 - V3(0, 0.012, 0), o + d * L - V3(0, 0.045, 0)]
        F.add(tube(p, [r * 1.15, r * 0.95, r * 1.0, r * 0.80, r * 0.66]), 0.018, ORANGE, tag="toe")
        for k, g in ((1, 1.12), (2, 1.18), (3, 0.98)):
            F.add(ellipsoid(p[k] + V3(0, r * 0.20, 0), (r * 0.92, r * g * 0.85, r * 0.95)), 0.012, ORANGE, tag="toe")
        for k in (0.44, 0.70):  # wrinkles between the knuckles
            F.cut(torus(o + d * L * k + V3(0, 0.05 if k < 0.6 else 0.02, 0), d, r * 1.10, r * 0.16), 0.008)
        c = p[4] + d * r * 0.25
        F.add(tube([c - d * 0.02 + V3(0, 0.012, 0), c + d * claw * 0.4 + V3(0, 0.020, 0), c + d * claw * 0.78 + V3(0, 0.002, 0), c + d * claw + V3(0, -0.026, 0)],
                   [r * 0.52, r * 0.42, r * 0.22, 0.004]), 0.004, "#8f9a8c", CLAW, soft=0.002, tag="claw")


def front_leg(cell):
    F = Field((0.10, -0.03, 0.10), (1.12, 1.80, 1.36), cell * 0.85)
    A = lambda p, k: F.add(p, k, ORANGE)
    A(ellipsoid(SH + (-0.02, 0.02, -0.01), (0.175, 0.27, 0.23)), 0)
    A(tube([SH + (0, 0.02, 0), SH * 0.5 + EL * 0.5, EL], [0.17, 0.140, 0.105]), 0.05)
    A(spindle(SH + (0.03, 0.15, 0.06), EL + (0.02, 0.08, 0.05), 0.100, (0.07, 0.05, 0.07)), 0.030)      # deltoid
    A(spindle(SH + (-0.02, 0.05, 0.12), EL + (-0.02, 0.0, 0.09), 0.072, (0.0, 0.0, 0.07)), 0.026)        # biceps
    A(spindle(SH + (0.0, 0.10, -0.12), EL + (0.02, -0.01, -0.085), 0.100, (0.05, 0.03, -0.08)), 0.030)   # triceps
    A(sphere(EL + (0.015, -0.005, -0.070), 0.058), 0.03)
    A(tube([EL, EL * 0.5 + WR * 0.5, WR, WR + (0, -0.10, 0.10)], [0.110, 0.088, 0.066, 0.066]), 0.04)
    A(spindle(EL + (0.05, 0.06, 0.02), WR + (0.02, 0.05, 0.01), 0.070, (0.05, 0.06, 0.02)), 0.022)
    A(spindle(EL + (0.00, 0.04, 0.06), WR + (-0.01, 0.06, 0.02), 0.060, (-0.01, 0.06, 0.05)), 0.022)
    A(spindle(EL + (-0.03, -0.02, -0.05), WR + (-0.03, 0.02, -0.03), 0.062, (-0.04, 0.02, -0.03)), 0.022)
    A(spindle(EL + (0.03, -0.04, -0.07), WR + (0.04, 0.01, -0.03), 0.046, (0.05, 0.0, -0.04)), 0.018)
    palm = V3(0.645, 0.078, 0.90)
    A(ellipsoid(palm + (0, 0.010, -0.015), (0.115, 0.062, 0.105)), 0.045)
    for sx in (-0.055, -0.018, 0.020, 0.058):  # tendons on the back of the hand
        A(tube([WR + (sx * 0.5, -0.01, 0.055), palm + (sx, 0.075, -0.02), palm + (sx * 1.5, 0.040, 0.09)], [0.016, 0.015, 0.012]), 0.014)
    foot(F, palm, [(-34, 0.28), (-9, 0.36), (13, 0.37), (40, 0.30)], 0.031, 0.155, 0.10)
    foot(F, palm + (0.03, 0, -0.03), [(112, 0.17)], 0.027, 0.12, 0.04)
    F.cut(box((0.6, -0.2, 0.7), (1, 0.2, 1)), 0.004)
    return F.mesh("right_arm")


def hind_leg(cell):
    F = Field((0.05, -0.03, -1.12), (1.18, 1.86, 0.26), cell * 0.90)
    A = lambda p, k: F.add(p, k, ORANGE)
    A(ellipsoid(HIP + (-0.01, 0.07, -0.02), (0.215, 0.335, 0.300)), 0)
    A(tube([HIP, HIP * 0.5 + KNEE * 0.5, KNEE], [0.25, 0.200, 0.125]), 0.06)
    A(spindle(HIP + (0.02, 0.26, 0.08), KNEE + (0.0, 0.09, 0.02), 0.145, (0.06, 0.12, 0.08)), 0.045)      # front of the thigh
    A(spindle(HIP + (0.09, 0.20, -0.06), KNEE + (0.05, 0.02, -0.03), 0.125, (0.11, 0.03, 0.0)), 0.050)    # its outside
    A(spindle(HIP + (0.04, 0.10, -0.22), KNEE + (0.0, -0.07, -0.10), 0.130, (0.07, 0.0, -0.09)), 0.060)  # behind
    A(spindle(HIP + (-0.10, -0.06, 0.04), KNEE + (-0.07, 0.0, 0.0), 0.110, (-0.02, -0.04, 0.04)), 0.035)
    A(ellipsoid(KNEE + (0.0, 0.01, 0.055), (0.080, 0.088, 0.070)), 0.035)
    A(tube([KNEE, KNEE * 0.5 + ANK * 0.5, ANK], [0.120, 0.098, 0.070]), 0.04)
    A(spindle(KNEE + (0.04, 0.0, -0.06), ANK + (0.01, 0.06, -0.02), 0.098, (0.05, 0.02, -0.02)), 0.026)   # calf
    A(spindle(KNEE + (-0.05, -0.02, -0.05), ANK + (-0.02, 0.08, -0.02), 0.085, (-0.04, 0.0, -0.02)), 0.026)
    A(spindle(KNEE + (0.01, -0.07, 0.05), ANK + (0.0, 0.02, 0.06), 0.060, (0.02, -0.05, 0.05)), 0.020)    # shin
    A(tube([ANK + (0.0, 0.16, -0.03), ANK + (0, 0.02, -0.065), ANK + (0, -0.05, -0.050)], [0.030, 0.036, 0.040]), 0.022)
    ball = V3(0.685, 0.085, -0.43)
    A(tube([ANK, ANK * 0.5 + ball * 0.5 + (0, 0.02, 0), ball], [0.078, 0.074, 0.082]), 0.035)
    A(ellipsoid(ball, (0.130, 0.068, 0.110)), 0.045)
    for sx in (-0.065, -0.005, 0.055):
        A(tube([ANK + (sx * 0.6, 0.02, 0.055), ANK * 0.5 + ball * 0.5 + (sx * 0.8, 0.085, 0.03), ball + (sx * 1.5, 0.045, 0.08)], [0.020, 0.018, 0.014]), 0.016)
    foot(F, ball, [(-24, 0.33), (2, 0.41), (28, 0.35)], 0.038, 0.170, 0.13)
    foot(F, ball + (-0.02, 0.02, -0.05), [(-100, 0.18)], 0.029, 0.13, 0.04)
    F.cut(box((0.6, -0.2, -0.5), (1, 0.2, 1)), 0.004)
    return F.mesh("right_leg")


GUN = V3(0.43, 1.865, 0.0)


def harness(cell, body):
    """Straps laid on the body, and on each side a cannon in jointed blue sections with red seams and a canister below."""
    F = Field((-0.66, 0.84, -0.46), (0.66, 2.12, 0.86), cell * 0.68)
    for z0, lean, hw in ((0.300, 0.10, 0.050), (-0.120, -0.10, 0.050)):
        lo, hi = (-0.60, 0.86, z0 - 0.16), (0.60, 1.78, z0 + 0.16)
        at = lambda P, z0=z0, lean=lean: P[:, 2] - z0 - lean * (P[:, 1] - 1.4)
        F.add(custom(lambda P, at=at, hw=hw: np.maximum(np.maximum(body.sample(P) - 0.020, -0.03 - body.sample(P)), np.abs(at(P)) - hw), lo, hi), 0.0, STRAP, RUBBER, tag="strap")
        for s in (-1, 1):  # seams of the strap
            F.cut(custom(lambda P, at=at, s=s: np.maximum(np.abs(body.sample(P) - 0.022) - 0.005, np.abs(at(P) - s * 0.034) - 0.004), lo, hi), 0.002, "#14211f", RUBBER)
    F.add(custom(lambda P: np.maximum(np.maximum(body.sample(P) - 0.034, -0.02 - body.sample(P)), np.maximum(np.maximum(np.abs(P[:, 2] - 0.09) - 0.20, np.abs(P[:, 0]) - 0.30), 1.50 - P[:, 1])),
          (-0.34, 1.50, -0.14), (0.34, 1.78, 0.32)), 0.008, "#31505a", METAL, tag="strap")
    X = lambda z, dx=0.0, dy=0.0: GUN + V3(dx, dy, z)
    B = lambda p, k=0.0, c=BLUE, m=HARD, **kw: F.add(p, k, c, m, both=True, soft=0.0015, **kw)
    C = lambda p, k=0.0, c=None, m=None: F.cut(p, k, c, m, both=True)
    # the saddle arm
    B(box((0.34, 1.735, 0.10), (0.085, 0.085, 0.13), 0.03), 0.01, "#24414c", METAL)
    B(cylinder((0.20, 1.72, 0.10), (0.46, 1.80, 0.10), 0.055, 0.01), 0.01, "#24414c", METAL)
    # barrel: end cap, two swellings, a waist, the head with its red mouth
    B(ellipsoid(X(-0.235), (0.098, 0.098, 0.115)), 0.0)
    B(cylinder(X(-0.225), X(-0.115), 0.112, 0.022), 0.006)
    B(cylinder(X(-0.13), X(0.50), 0.100, 0.01), 0.0)
    B(cylinder(X(-0.085), X(0.205), 0.126, 0.030), 0.004)
    B(cylinder(X(0.235), X(0.405), 0.118, 0.022), 0.004)
    for z in (-0.100, 0.220, 0.420):
        B(cylinder(X(z - 0.011), X(z + 0.011), 0.110, 0.004), 0.0, RED)
    B(cylinder(X(0.45), X(0.715), 0.122, 0.040, 0.142), 0.004)
    B(torus(X(0.50), (0, 0, 1), 0.122, 0.014), 0.004)
    B(cylinder(X(0.70), X(0.765), 0.128, 0.016, 0.116), 0.0, RED)
    B(torus(X(0.765), (0, 0, 1), 0.096, 0.020), 0.004, RED)
    C(cylinder(X(0.60), X(0.90), 0.080), 0.008, "#0a0606", METAL)
    B(torus(X(0.690), (0, 0, 1), 0.070, 0.012), 0.0, "#ff3a20", LAMP)
    B(cone(X(0.58), X(0.735), 0.034, 0.014), 0.004, "#8fa6b0", METAL)
    # long flutes and rivets
    for k in range(5):
        a = math.radians(-60 + k * 48)
        u = V3(math.cos(a), math.sin(a), 0)
        C(tube([X(-0.04) + u * 0.130, X(0.16) + u * 0.130], [0.010, 0.010]), 0.004, "#1d4a60", HARD)
    for k in range(8):
        a = math.tau * (k + 0.5) / 8
        B(sphere(X(0.655) + V3(math.cos(a), math.sin(a), 0) * 0.139, 0.0105), 0.003, "#9fc0cc", METAL)
    # box on top between red seams
    B(box(X(0.165, 0.0, 0.128), (0.050, 0.040, 0.080), 0.014), 0.0)
    for z in (0.076, 0.254):
        B(box(X(z, 0.0, 0.128), (0.056, 0.046, 0.013), 0.006), 0.0, RED)
    B(cylinder(X(0.26, 0, 0.130), X(0.335, 0, 0.130), 0.024, 0.006), 0.0, "#2b5b70", METAL)
    # canister below, hanging outside on its clamps
    Y = lambda z: X(z, 0.045, -0.185)
    B(cylinder(Y(-0.06), Y(0.36), 0.074, 0.028), 0.0)
    for z in (0.045, 0.245):
        B(cylinder(Y(z - 0.012), Y(z + 0.012), 0.083, 0.005), 0.0, RED)
    for z in (0.09, 0.145, 0.20):
        C(torus(Y(z), (0, 0, 1), 0.076, 0.006), 0.003, "#1d4a60", HARD)
    B(box(X(0.145, 0.035, -0.105), (0.045, 0.05, 0.12), 0.012), 0.004, "#2b5b70", METAL)
    B(tube([Y(0.34), Y(0.43), X(0.48, 0.05, -0.15), X(0.50, 0.03, -0.10)], [0.026, 0.026, 0.024, 0.024]), 0.004, "#1c2a2e", RUBBER)
    B(tube([X(-0.28, 0, 0), X(-0.36, -0.06, -0.06), X(-0.35, -0.16, -0.14), X(-0.24, -0.20, -0.22)], [0.028, 0.026, 0.026, 0.028]), 0.004, "#1c2a2e", RUBBER)
    p = F.mesh("torso")
    p.P += (p.smooth_values(p.P, 5) - p.P) * p.tag("strap")[:, None]
    p.renormal()
    return p


# ---- surface ----
GRAIN = [((0.20, 1.70, 1.15), (0.42, 1.15, 0.52)), ((0.15, 1.65, 0.45), (0.15, 1.65, -0.6)), ((0.36, 1.50, 0.35), (0.30, 1.10, 0.15)),
         ((0.34, 1.45, 0.05), (0.28, 1.08, -0.2)), (SH, EL), (EL, WR), (WR, (0.64, 0.08, 1.2)), (HIP, KNEE), (KNEE, ANK), (ANK, (0.69, 0.08, -0.1)),
         ((0, 1.35, -0.85), (0.15, 0.75, -1.5)), ((0.15, 0.75, -1.5), (0.6, 0.2, -1.66)), ((0.6, 0.2, -1.66), (1.3, 0.1, -1.0)),
         ((0.2, 1.68, 1.05), (0.1, 1.60, 1.85))]


def fibres(P, across, stretch, seed):
    """Noise drawn out along the muscles."""
    tail = (P[:, 2] < -0.9) | ((P[:, 1] < 0.45) & (P[:, 2] < -0.85))
    M = P.copy()
    M[:, 0] = np.where(tail, P[:, 0], np.abs(P[:, 0]))
    side = np.sign(P[:, 0]) * 3.0 * ~tail
    W, S = np.zeros(len(P)), np.zeros(len(P))
    for a, b in GRAIN:
        a, b = V3(a), V3(b)
        u = (b - a) / np.linalg.norm(b - a)
        q = M - a
        t = q @ u
        d = np.linalg.norm(q - np.clip(t, 0, np.linalg.norm(b - a))[:, None] * u, axis=1)
        w = np.exp(-(d / 0.11) ** 2) + 1e-9
        k = q - (t * (1 - 1 / stretch))[:, None] * u
        k[:, 0] += side
        S += w * noise(k, across, seed)
        W += w
    return S / W


def hide(p):
    """Relief and paint of everything that is flesh."""
    P = p.P.copy()
    skin = p.mat(SKIN) * (1 - p.tag("lip"))
    L = to_skull(P)
    on_head = step(-0.05, 0.06, L[:, 2]) * step(1.2, 1.35, P[:, 1]) * (P[:, 2] > 0.9)
    jaw = p.tag("jaw") * on_head
    warp = P + 0.030 * np.stack([fbm(P, 7, 2, 60 + j) - 0.5 for j in range(3)], 1)
    f1, f2 = fibres(warp, 26, 9, 3), fibres(warp, 52, 8, 4)
    cord = 1 - np.abs(2 * f1 - 1)            # sinews: thin ridges along the muscle
    d, edge, rid = cells(warp * (1, 1.25, 1), 21, 5)
    folds = step(0.30, 0.04, edge)
    body = skin * (1 - 0.65 * on_head)
    wr = fbm(warp, (9, 46, 9), 2, 31)        # creases along the jaw
    p.relief(lambda _, N: body * (0.012 * (cord - 0.5) + 0.006 * (f2 - 0.5)) - skin * 0.0040 * folds * (0.4 + 0.6 * rid) + 0.010 * skin * (fbm(P, 11, 3, 8) - 0.5)
             - jaw * 0.005 * step(0.5, 0.75, wr))
    N, k = p.N, p.curvature()
    x, y, z = np.abs(P[:, 0]), P[:, 1], P[:, 2]
    tone = fbm(P, 3.2, 4, 12)
    c = mix(lin(RUST), lin(ORANGE), step(0.30, 0.62, tone + 0.10 * N[:, 1]))
    c = mix(c, lin(GLOW), np.clip(0.55 * step(0.45, 0.78, f1) * step(-0.2, 0.6, N[:, 1]) + 0.30 * step(0.55, 0.75, fbm(P, 6, 3, 41)), 0, 1))
    # dark saddle: ragged bars across back, haunch and tail
    run = np.where(z < -1.0, -z + (1.6 - y) * 0.9 + x * 0.8, -z)
    bar = np.sin(run * 21 + 11 * (fbm(P, 2.6, 3, 77) - 0.5) + 1.5 * np.sin(run * 4))
    back = step(0.15, 0.85, N[:, 1] + 0.5 * (tone - 0.5)) * step(0.5, 1.45, y + step(-0.9, -1.3, z))
    c = mix(c, lin(DEEP), np.clip(back * (0.36 + 0.50 * step(0.05, 0.85, bar)) * (1 - on_head * 0.55), 0, 0.8))
    blot = step(0.60, 0.74, fbm(P, 8.5, 3, 19)) * step(0.45, 0.6, tone + 0.06)
    c = mix(c, lin(DEEP), blot * 0.55)
    # pale belly, throat and inside of the limbs
    under = step(0.15, -0.75, N[:, 1] + 0.25 * (fbm(P, 9, 3, 23) - 0.5)) * step(0.5, 0.25, x) * step(0.85, 1.0, y)
    under = np.maximum(under, step(0.2, -0.8, N[:, 1]) * step(-0.95, -1.2, z) * 0.6)
    c = mix(c, lin(PALE), under * 0.8)
    # the head: pale jaw, grey bands from the eye backward and along the lip
    hy, hz = L[:, 1] + 0.016 * (fbm(P, 22, 3, 51) - 0.5), L[:, 2]
    jc = mix(lin("#5e4a3a"), lin("#b3967c"), step(0.28, 0.68, fbm(P * (1, 2.0, 0.6), 20, 4, 14)))
    c = mix(c, jc, step(0.25, 0.75, jaw + 0.15 * (fbm(P, 30) - 0.5)))
    grey = mix(lin("#2c2a24"), lin("#6f6453"), step(0.3, 0.7, fbm(P * (1, 3, 0.7), 24, 3, 33)))
    eye_band = on_head * (1 - p.tag("jaw")) * step(0.074, 0.092, hy) * step(0.205, 0.180, hy) * step(0.60, 0.42, hz) * step(0.10, 0.17, x)
    lip_band = on_head * (1 - p.tag("jaw")) * step(0.062, 0.040, hy - 0.25 * np.maximum(hz - 0.65, 0)) * step(-0.05, 0.1, hz) * step(0.88, 0.7, hz)
    c = mix(c, grey, np.clip(np.maximum(np.maximum(eye_band * 0.9, lip_band * 0.65), p.tag("fold") * 0.75), 0, 1))
    c = mix(c, lin(BLACK), on_head * step(0.095, 0.055, np.hypot((hz - 0.337) * 0.75, hy - 0.152)) * step(0.14, 0.18, x) * 0.6)
    # dark sinew lines, creases, worn ridges
    c = mix(c, c * 0.42, body * step(0.40, 0.25, f1) * 0.75)
    c = mix(c, c * 0.55, skin * folds * 0.45)
    c = c * (1 + 0.75 * np.clip(k, 0, 1))[:, None] * (1 + 0.72 * np.clip(k, -1, 0))[:, None]
    big = np.clip(p.smooth_values(p.curvature(1), 22) * 5 * 0.012 / p.h, -1, 1) * (1 - jaw)   # lit crests of the muscles, dark valleys
    c = mix(c, lin("#bb6c38"), step(0.45, 1.0, big + 0.5 * (f1 - 0.5)) * 0.30 * step(-0.3, 0.5, N[:, 1]))
    c = mix(c, lin(DEEP), np.clip(-big, 0, 1) * 0.60)
    c = mix(c, lin(DEEP), np.clip(p.tag("toe") * step(0.55, 0.3, fbm(P, 14, 3, 6)) * 0.6 + step(0.10, 0.0, y) * 0.35, 0, 1))
    # threads of veins on the neck and the inside of the thighs
    v = np.abs(fbm(warp, 9, 3, 91) - 0.5)
    c = mix(c, lin("#5a0f0c"), skin * step(0.012, 0.004, v) * step(0.5, 0.62, fbm(P, 3, 2, 92)) * 0.55)
    p.rgb = mix(p.rgb, c, np.clip(p.mat(SKIN) - p.tag("lip") * 0.75, 0, 1))
    root = np.minimum(np.abs(hy - lip_y(hz)), np.abs(hy - jaw_y(hz)))
    p.rgb = mix(p.rgb, lin("#6e4a30"), p.tag("tooth") * step(0.030, 0.006, root) * 0.7)
    p.rgb = mix(p.rgb, lin("#3a352c"), p.tag("claw") * step(0.6, 0.35, fbm(P, 30, 2, 7)) * 0.6)
    p.rgb = mix(p.rgb, lin("#0c0405"), p.tag("mouth") * step(0.50, 0.28, hz) * 0.8)
    r = np.hypot((L[:, 2] - 0.345) / 0.050, (L[:, 1] - 0.152) / 0.036)
    iris = mix(mix(lin("#e8501c"), lin("#a80c06"), step(0.15, 0.55, r)), lin("#2c0303"), step(0.60, 1.0, r))
    p.rgb = mix(p.rgb, iris, p.tag("eye"))
    p.rgb = np.clip(p.rgb, 0, 1)


def wear(p):
    """The cannons: worn blue enamel over steel."""
    P, k = p.P, p.curvature(1)
    blue = p.mat(HARD)
    c = p.rgb * (0.72 + 0.56 * fbm(P, 6, 4, 2))[:, None]
    red = step(0.10, 0.20, p.rgb[:, 0] - p.rgb[:, 2])
    c = mix(c, lin("#5f9db4"), blue * (1 - red) * step(0.45, 0.7, fbm(P * (1, 1, 0.35), 16, 3, 9)) * 0.4)
    c = mix(c, lin("#7d8f94"), step(0.30, 0.6, k) * step(0.50, 0.62, fbm(P, 24, 3, 4)) * (blue + p.mat(METAL) * 0.5) * (0.85 - 0.5 * red))
    streak = step(0.52, 0.70, fbm(P * (1, 0.22, 1), 30, 3, 13)) * blue
    c = mix(c, lin("#0f2a36"), streak * 0.45)
    c = mix(c, lin("#0d1416"), np.clip(step(0.80, 0.35, p.ao) * 0.75 + step(0.55, 0.75, fbm(P, 9, 4, 21)) * 0.22, 0, 0.85) * (1 - p.mat(LAMP)))
    c = mix(c, lin("#6b4a30"), p.tag("strap") * step(0.55, 0.75, fbm(P, 12, 3, 5)) * 0.4)
    p.rgb = np.clip(c, 0, 1)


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


ARRAYS = ("P", "N", "rgb", "mats", "W", "ao")


def trim(p, keep):
    """Drops what is beyond a seam, once all is painted."""
    T = p.T[keep(p.P[p.T]).all(1)]
    used = np.unique(T)
    back = np.full(len(p.P), -1)
    back[used] = np.arange(len(used))
    p.T = back[T]
    for a in ARRAYS:
        setattr(p, a, getattr(p, a)[used])


def join(*ps):
    """Several meshes as one piece."""
    q = ps[0]
    n = np.cumsum([0] + [len(p.P) for p in ps])
    q.T = np.vstack([p.T + o for p, o in zip(ps, n)])
    for a in ARRAYS:
        setattr(q, a, np.concatenate([getattr(p, a) for p in ps]))
    return q


def mirror(p, slot):
    q = Piece(slot, p.P * (-1, 1, 1), p.T[:, ::-1], p.h)
    q.mats, q.rgb, q.tags, q.W = p.mats.copy(), p.rgb.copy(), p.tags, p.W
    return q


def build(cell):
    fine = cell * 0.50
    BF = Field((-0.62, -0.02, -1.92), (1.42, 2.0, SEAM + 0.10), cell)
    trunk(BF)
    HF = Field((-0.36, 1.08, SEAM - 0.12), (0.36, 2.0, 2.02), fine)
    trunk(HF)
    teeth(HF, fine)
    h = harness(cell, BF)
    b, hd = BF.mesh("torso"), HF.mesh("torso", drop=0.0)
    fr, hr = front_leg(cell), hind_leg(cell)
    flesh = [b, hd, fr, mirror(fr, "left_arm"), hr, mirror(hr, "left_leg")]
    for p in flesh:
        hide(p)
    nb = [len(p.T) for p in (b, hd, h)]
    for p in flesh + [h]:
        p.shade([q for q in (b, hd, h) if q is not p], reach=0.5)
    wear(h)
    for p in flesh:  # dirt and blood in the hollows
        p.rgb = mix(p.rgb, p.rgb * (0.45, 0.35, 0.32), step(0.65, 0.25, p.ao) * p.mat(SKIN) * 0.8)
    trim(b, lambda q: q[:, :, 2] < SEAM + cell)
    trim(hd, lambda q: q[:, :, 2] > SEAM - cell)
    trim(h, lambda q: BF.sample(q.reshape(-1, 3)).reshape(-1, 3) > -0.015)
    torso = join(b, hd, h)
    flesh = [torso] + flesh[2:]
    n = [len(p.T) for p in flesh]
    print("BITS", nb, n)
    share = (FAR_TRIS if cell > CELL * 1.7 else NEAR_TRIS) / sum(n)
    if share < 1:
        flesh = [thin(p, share) for p in flesh]
    t0, t1 = V3(0, 1.26, -0.86), V3(0.62, 0.16, -1.66)
    return flesh, {
        "height": 2.55, "shoulder": SH.tolist(), "elbow": EL.tolist(), "palm": [0.64, 0.10, 0.92], "hip": HIP.tolist(),
        "hold": [GUN[0], GUN[1], 0.80], "has_neck": False, "back_depth": 0.95,
        "tail": {"root": t0.tolist(), "dir": (t1 - t0).tolist(), "length": 1.85, "radius": 1.0},
        "uniforms": {"gloss": 0.34, "scale_size": 0.017, "scale_depth": 0.45, "pore_size": 0.008, "lamp_color": [1.0, 0.06, 0.03], "lamp_power": 0.10,
                     "shell_gloss": 0.62, "shell_bumps": 0.3, "rim_strength": 0.07}}
