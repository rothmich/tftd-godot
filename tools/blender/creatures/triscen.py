# The Triscene, rebuilt from the ground up after both the UFOpaedia paintings (UP017 live, UP029 autopsy) and the
# 2x2 tactical battle sprites (TRISCEN.PCK):
# - A massive, low-slung predatory quadrupedal theropod-reptile in burnt sienna-orange, with haunches raised slightly
#   higher than the shoulders, taut lean flanks over subtle ribs, powerful digitigrade hindlegs, and a thick segmented
#   tail sweeping down and curling sharply upward at the tip.
# - A broad, flat-roofed angular theropod wedge skull integrated smoothly into a taut muscular neck: sharp overhanging
#   supraorbital brow shelves shading deep blood-crimson eyes, sleek dark lateral temporal/maxillary grooves, dark
#   oblique nostrils, a heavy weathered ash-bone mandible with longitudinal jaw grooves, maroon gums, and curved fangs.
# - The bio-mechanical alien sonic weapon harness: a sleek form-fitting cyan-blue dorsal carapace yoke with left/right
#   shoulder windows around a central spine bar and a rear dorsal cutout, dark cinch straps, and two low-slung shoulder
#   sonic cannons with crimson-capped top regulators, twin red-banded underslung power pods, and fiery orange-red
#   sonic resonator domes in crimson muzzle collars.
import bpy
from creature_lib import *

CELL = 0.0132   # body voxel size; head, feet and sonic harness are meshed finer
FAR = 2.0
NEAR_TRIS, FAR_TRIS = 340000, 34000

# Palette (sRGB -> linear via lin())
ORANGE, BRIGHT, RUST, DEEP = "#ce641b", "#f7a84b", "#802b09", "#2a0d05"
PALE_JAW, LIGHT_JAW, DARK_JAW, GREY_BAND, BLACK = "#baa895", "#bfb29c", "#473f34", "#3c3730", "#120706"
CYAN, CYAN_LIGHT, CYAN_DARK = "#279bca", "#5ec0e6", "#11425e"
CRIMSON, AMBER, STRAP, STEEL = "#b01510", "#ff5e0e", "#223338", "#395363"

SEAM = 0.92     # z where the fine head/neck mesh takes over from the coarse trunk
OPEN = 10.0     # mouth gape in degrees (predatory snarl showing interlocking tooth rows)

# Quadruped limb joints: wide, low, predatory crouch matching UP017 & TRISCEN.PCK
SH, EL, WR = V3(0.48, 1.25, 0.58), V3(0.715, 0.76, 0.31), V3(0.63, 0.25, 0.74)
HIP, KNEE, ANK = V3(0.47, 1.31, -0.62), V3(0.75, 0.88, -0.14), V3(0.68, 0.34, -0.76)

# Thick segmented tail sweeping down behind the haunches and curling sharply UP at the tip (UP017 & TRISCEN.PCK)
TAIL = [
    (0.00, 1.38, -0.58), (0.00, 1.29, -0.88), (0.02, 1.11, -1.18), (0.05, 0.88, -1.46),
    (0.09, 0.66, -1.70), (0.14, 0.49, -1.89), (0.18, 0.40, -2.03), (0.21, 0.41, -2.12),
    (0.22, 0.50, -2.16), (0.22, 0.64, -2.15), (0.21, 0.80, -2.10), (0.19, 0.95, -2.03),
]
TAIL_R = [0.35, 0.31, 0.268, 0.225, 0.186, 0.150, 0.120, 0.094, 0.072, 0.052, 0.034, 0.016]

# Head frame: extending forward and slightly downward from the muscular neck
HEAD_AT, PITCH = V3(0.0, 1.45, 0.97), 5.5

# Side-mounted sonic cannons: tucked snugly against the upper shoulder flanks, pitched slightly forward with the crouch
GUN, GUN_PITCH = V3(0.474, 1.658, 0.255), 1.0


def loft(zs, w, top, bot, n=2.3):
    """A clean lofted cross-section along z: half-width w, top y, bottom y at stations zs; n > 2 gives crisp planes."""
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
    """Places a primitive built in head-frame coordinates (z forward from neck base, y=0 at jaw line) into the world."""
    return p.turned((1, 0, 0), PITCH).moved(HEAD_AT)


def to_skull(P):
    return (P - HEAD_AT) @ rot((1, 0, 0), PITCH)


def gun_prim(p):
    """Places a right-side sonic cannon primitive (z forward from GUN) with slight forward pitch and inward toe-in."""
    return p.turned((0, 1, 0), -2.0).turned((1, 0, 0), GUN_PITCH).moved(GUN)


def to_gun(P):
    Q = P.copy()
    Q[:, 0] = np.abs(Q[:, 0])
    return ((Q - GUN) @ rot((1, 0, 0), GUN_PITCH)) @ rot((0, 1, 0), -2.0)


# Skull profile stations (length ~1.05 m from back of cranium z=-0.08 to snout tip z=0.97)
SKULL_Z = [-0.08, 0.04, 0.16, 0.28, 0.40, 0.54, 0.68, 0.80, 0.89, 0.945, 0.975]
SKULL_W = [0.232, 0.258, 0.270, 0.256, 0.224, 0.186, 0.152, 0.126, 0.098, 0.062, 0.018]
JAW_W   = [0.218, 0.244, 0.254, 0.240, 0.208, 0.172, 0.138, 0.112, 0.086, 0.050, 0.014]


def lip_y(z):
    """Sinuous theropod upper jaw margin: subtle maxillary wave sweeping back to the rictus."""
    return np.interp(z, [0.08, 0.20, 0.34, 0.50, 0.68, 0.82, 0.97], [-0.036, -0.018, 0.006, -0.004, 0.013, 0.002, 0.013])


def jaw_y(z):
    """Lower jaw bite margin, hinged at z=0.16."""
    return lip_y(z) - 0.006 - math.tan(math.radians(OPEN)) * np.maximum(z - 0.16, 0)


def outline(inset, z0, jaw=False):
    """Points (x, z) along the right dental arch from rictus z0 to snout tip."""
    z = np.linspace(z0, 0.970 - inset, 200)
    w = np.interp(z + inset * step(0.80, 0.92, z), SKULL_Z, JAW_W if jaw else SKULL_W) - inset
    return np.stack([np.maximum(w, 0.004), z], 1)


def along(q, n, t0=0.0, t1=1.0):
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]
    t = np.linspace(t0, t1, n) * s[-1]
    return np.stack([np.interp(t, s, q[:, 0]), np.interp(t, s, q[:, 1])], 1)


def spindle(a, b, r, bow=(0, 0, 0), e=0.45):
    """Broad anatomical muscle belly from a to b, bowed smoothly."""
    a, b, bow = V3(a), V3(b), V3(bow)
    return tube([a, a * 0.72 + b * 0.28 + bow * 0.8, a * 0.40 + b * 0.60 + bow, b], [r * e, r, r * 0.92, r * e * 0.8])


def trunk(F):
    """Torso, raised pelvis, taut ribcage, sleek muscular neck (no sagging throat crop!) and upward-hooked segmented tail."""
    z = [-1.02, -0.80, -0.56, -0.26, 0.08, 0.42, 0.70, 0.92, 1.12]
    # Haunches peak at y=1.71 (z=-0.56), smooth saddle back at y=1.635, taut belly/chest tucking cleanly up into throat-latch!
    F.add(loft(z,
               [0.20, 0.315, 0.370, 0.355, 0.395, 0.400, 0.340, 0.278, 0.236],
               [1.52, 1.660, 1.715, 1.658, 1.632, 1.642, 1.654, 1.665, 1.655],
               [1.12, 1.045, 1.005, 0.985, 0.975, 1.015, 1.110, 1.225, 1.295], 2.25), 0.0, ORANGE)
    F.add(tube(TAIL, TAIL_R), 0.12, ORANGE, tag="tail")

    # Gluteal/pelvic mass, shoulder girdle, and taut arched neck musculature (blended cleanly, zero hanging chest bumps!)
    F.add(ellipsoid((0.27, 1.44, -0.62), (0.22, 0.30, 0.34)), 0.09, ORANGE, both=True)
    F.add(spindle((0.15, 1.61, 0.56), (0.44, 1.25, 0.56), 0.135, (0.05, 0.03, 0.0)), 0.075, ORANGE, both=True)
    F.add(spindle((0.17, 1.24, 0.66), (0.43, 1.22, 0.54), 0.105, (0.03, 0.0, 0.03)), 0.085, ORANGE, both=True)
    # Sleek, powerful neck muscles connecting back of skull to shoulders
    F.add(spindle((0.16, 1.61, 1.06), (0.31, 1.45, 0.60), 0.120, (0.04, 0.02, 0.0)), 0.08, ORANGE, both=True)
    F.add(spindle((0.18, 1.42, 1.03), (0.33, 1.25, 0.60), 0.108, (0.04, 0.0, 0.02)), 0.08, ORANGE, both=True)
    F.add(tube([(0, 1.35, 1.14), (0, 1.25, 0.94), (0, 1.14, 0.70), (0, 1.06, 0.46)], [0.132, 0.152, 0.162, 0.150]), 0.09, ORANGE)

    # Subtle ribcage undulation under taut flank hide
    for i in range(6):
        a = 0.26 - i * 0.112
        F.add(tube([(0.28, 1.52, a + 0.04), (0.400 - i * 0.004, 1.33, a), (0.382 - i * 0.005, 1.12, a - 0.05)],
                   [0.016, 0.022, 0.015]), 0.042, ORANGE, both=True)

    # Dorsal osteoderm scutes ONLY in front of (z > 0.62) and behind (z < -0.30) the saddle so the saddle sits 100% flush!
    for q in [(0, 1.665, 0.92), (0, 1.660, 0.80), (0, 1.654, 0.68),
              (0, 1.678, -0.34), (0, 1.702, -0.46), (0, 1.715, -0.58)]:
        q = V3(q)
        F.add(cone(q - (0, 0.018, -0.022), q + (0, 0.070, -0.062), 0.045, 0.013), 0.020, ORANGE)
    tp, tr = resample(TAIL, TAIL_R, 2)
    for i in range(2, len(tp) - 6):
        r_sc = 0.008 + tr[i] * 0.074
        F.add(cone(tp[i] + (0, tr[i] * 0.86, 0), tp[i] + (0, tr[i] * 1.05 + 0.012, -0.016), r_sc, r_sc * 0.32), 0.015, ORANGE)

    # Prominent armoured transverse tail rings/folds (very distinct on the curled tail in UP017 & TRISCEN.PCK!)
    for i in range(2, len(tp) - 3, 2):
        d_t = tp[i + 1] - tp[i - 1]
        F.cut(torus(tp[i] - (0, tr[i] * 0.12, 0), d_t, tr[i] * 0.96, 0.013), 0.014)

    head(F)


def head(F):
    """Flat-roofed, angular theropod wedge skull after UP017 & UP029: solid planar dorsal roof (no sunken snout trough
    or crater hole!), overhanging supraorbital brow shelf, deep blood-crimson glossy eyes, sleek lateral grooves, and
    heavy weathered ash-bone mandible."""
    S = lambda p, *a, **k: F.add(skull(p), *a, **k)

    # 1. Solid, flat-roofed angular upper cranium & snout wedge (n=3.1 gives crisp flat skull roof & canthus edges)
    top = [0.228, 0.244, 0.252, 0.252, 0.236, 0.200, 0.164, 0.135, 0.110, 0.078, 0.042]
    bot = [-0.065, -0.052, -0.044, -0.036, -0.032, -0.028, -0.020, -0.014, -0.004, 0.006, 0.018]
    S(loft(SKULL_Z, SKULL_W, top, bot, 3.1), 0.065, ORANGE, tag="skull")

    # 2. Heavy weathered ash-bone lower mandible (deep angular bone at rear, strong upturned predatory symphysis at chin)
    jt = 0.026 + jaw_y(np.array(SKULL_Z))
    jdepth = np.array([0.175, 0.222, 0.242, 0.226, 0.192, 0.156, 0.128, 0.108, 0.094, 0.072, 0.042])
    S(loft(SKULL_Z, JAW_W, jt, jt - jdepth, 2.6), 0.042, PALE_JAW, tag="jaw")

    # Internal adductor/masseter muscle inside rear cheek rictus
    S(ellipsoid((0.200, 0.022, 0.115), (0.076, 0.132, 0.125)), 0.042, ORANGE, both=True, tag="skull")

    # 3. Clean oral cavity cut & wet fleshy dark tongue
    wedge = custom(lambda P: np.maximum(np.maximum(P[:, 1] - lip_y(P[:, 2]), jaw_y(P[:, 2]) - P[:, 1]), 0.175 - P[:, 2]) * 0.95,
                   (-0.35, -0.38, 0.17), (0.35, 0.05, 1.04))
    F.cut(skull(wedge), 0.010, "#240709", WET, tag="mouth")
    hollow = [0.15, 0.28, 0.44, 0.60, 0.76, 0.86, 0.91]
    ww = np.maximum(np.interp(hollow, SKULL_Z, SKULL_W) - 0.048, 0.008)
    ww[0], ww[-1] = 0.06, 0.012
    lu, lj = lip_y(np.array(hollow)), jaw_y(np.array(hollow))
    F.cut(skull(loft(hollow, ww, lu + [0.01, 0.048, 0.058, 0.056, 0.046, 0.030, 0.012], lu - 0.06)), 0.010, "#240709", WET, tag="mouth")
    F.cut(skull(loft(hollow, np.maximum(ww - 0.006, 0.006), lj + 0.06, lj - [0.01, 0.052, 0.058, 0.052, 0.042, 0.030, 0.012])), 0.010, "#240709", WET, tag="mouth")
    S(tube([(0, jaw_y(0.24) - 0.018, 0.20), (0, jaw_y(0.42) + 0.010, 0.42), (0.004, jaw_y(0.62) + 0.018, 0.62), (0, jaw_y(0.80) + 0.008, 0.80)],
           [0.066, 0.064, 0.050, 0.022], ((0, 1, 0), 0.48)), 0.010, "#681d26", WET, tag="tongue")

    # 4. Crisp scaly lip margins and vivid crimson-maroon gumline (visible between teeth in UP017!)
    for f, jaw in ((lip_y, False), (jaw_y, True)):
        q = along(outline(0.010, 0.17, jaw), 14)
        d = 0.009 if not jaw else -0.010
        col_lip = ORANGE if not jaw else PALE_JAW
        S(tube([(x, f(z) + d, z) for x, z in q], [0.012] + [0.015] * 12 + [0.014]), 0.010, col_lip, both=True, tag="jaw" if jaw else "skull", soft=0.003)
        q = along(outline(0.029, 0.21, jaw), 14)
        S(tube([(x, f(z) + d * 0.45, z) for x, z in q], [0.010] + [0.014] * 13), 0.007, "#74141a", WET, both=True, tag="gum", soft=0.002)

    # 5. Lateral overhanging supraorbital brow shelf & cheekbone (kept flush below crown plane so zero ear-bumps from front!)
    S(tube([(0.236, 0.198, 0.16), (0.242, 0.212, 0.26), (0.218, 0.214, 0.37), (0.180, 0.194, 0.47)],
           [0.016, 0.024, 0.025, 0.016]), 0.020, ORANGE, both=True, tag="skull")
    S(tube([(0.168, 0.082, 0.54), (0.216, 0.100, 0.40), (0.248, 0.104, 0.26), (0.248, 0.090, 0.12)],
           [0.010, 0.017, 0.020, 0.015]), 0.016, ORANGE, both=True, tag="skull")

    # Sleek, shallow longitudinal reptilian grooves on snout cheek & pale mandible (matching UP017 & UP029 striations, NO deep pits!)
    F.cut(skull(tube([(0.252, 0.126, 0.18), (0.215, 0.116, 0.42), (0.160, 0.104, 0.64), (0.118, 0.090, 0.80)],
                     [0.005, 0.007, 0.006, 0.004])), 0.012, GREY_BAND, both=True, tag="fold")
    for k in range(3):
        F.cut(skull(tube([(0.212 - k * 0.044, jaw_y(0.22) - 0.128 - k * 0.024, 0.22),
                          (0.162 - k * 0.036, jaw_y(0.48) - 0.104 - k * 0.020, 0.48),
                          (0.106 - k * 0.026, jaw_y(0.74) - 0.076 - k * 0.015, 0.74)],
                         [0.006, 0.008, 0.005])), 0.011, DARK_JAW, both=True, tag="jaw")

    # 6. Sleek nostril swellings & dark oblique nostril slits near snout tip
    S(ellipsoid((0.060, 0.092, 0.895), (0.030, 0.024, 0.040)), 0.015, ORANGE, both=True, tag="skull")
    F.cut(skull(ellipsoid((0.076, 0.095, 0.905), (0.017, 0.012, 0.025)).turned((0, 1, 0), 18, (0.076, 0.095, 0.905))),
          0.006, BLACK, WET, both=True, tag="nostril")

    # 7. Deeply recessed blood-crimson predatory eye tucked under the angry supraorbital shelf (GLASS + subtle crimson glow, NOT yellow!)
    F.cut(skull(ellipsoid((0.244, 0.168, 0.335), (0.056, 0.036, 0.076))), 0.014, GREY_BAND, both=True, tag="fold")
    S(sphere((0.190, 0.168, 0.338), 0.051), 0.0, "#c40a08", GLASS, both=True, soft=0.0012, tag="eye")
    S(ellipsoid((0.238, 0.168, 0.346), (0.0075, 0.025, 0.0085)).turned((1, 0, 0), 10, (0.238, 0.168, 0.346)),
      0.0, "#050101", GLASS, both=True, soft=0.001, tag="pupil")
    # Crisp upper & lower dark eyelids framing the crimson eye
    S(tube([(0.186, 0.166, 0.406), (0.215, 0.195, 0.376), (0.231, 0.204, 0.335), (0.223, 0.188, 0.286), (0.206, 0.164, 0.262)],
           [0.008, 0.013, 0.015, 0.013, 0.008]), 0.006, GREY_BAND, both=True, tag="fold", soft=0.002)
    S(tube([(0.186, 0.166, 0.406), (0.215, 0.140, 0.378), (0.231, 0.132, 0.335), (0.223, 0.142, 0.286), (0.206, 0.164, 0.262)],
           [0.007, 0.010, 0.011, 0.010, 0.006]), 0.006, GREY_BAND, both=True, tag="fold", soft=0.002)


def teeth(F, cell):
    """Sharp recurved grey-ivory theropod fangs along upper and lower jaws (UP017, UP029 & TRISCEN.PCK)."""
    rng = np.random.default_rng(11)
    for f, jaw, n in ((lip_y, False, 13), (jaw_y, True, 12)):
        for side in (-1, 1):
            q = along(outline(0.024, 0.24, jaw), n, 0.03 if jaw else 0.0, 0.94 if jaw else 0.96)
            for i, (x, z) in enumerate(q):
                t = i / (n - 1)
                arch = 0.048 + 0.045 * math.sin(min(t * 1.22, 1.0) * math.pi) ** 0.75
                size = arch * rng.uniform(0.76, 1.14) * (0.86 if jaw else 1.0)
                gape = max(0.030, lip_y(z) - jaw_y(z))
                size = min(size * (1.12 if 0.65 < t < 0.88 else 1.0), 0.016 + 0.65 * gape)
                s = 1 if jaw else -1
                r = max(0.013 * (0.72 + size * 4.2), cell * 0.88)
                a = V3(side * x, f(z) - s * 0.013, z)
                lean = V3(side * rng.uniform(0.0, 0.06) * size, 0, rng.uniform(-0.04, 0.08) * size)
                m = a + V3(0, s * (0.013 + size * 0.55), -0.06 * size) + lean
                b = a + V3(0, s * (0.013 + size), -0.29 * size) + lean
                F.add(skull(tube([a, m, b], [r, r * 0.68, max(0.0020, cell * 0.24)])),
                      0.002, "#d8d4c0", CLAW, soft=0.0015, tag="tooth")


def foot(F, at, toes, r, claw, width):
    """Powerful spreading reptilian digits with long curved steel-ivory talons (as painted in UP017)."""
    r *= 1.18
    for deg, L in toes:
        d = V3(math.sin(math.radians(deg)), 0, math.cos(math.radians(deg)))
        s = V3(math.cos(math.radians(deg)), 0, -math.sin(math.radians(deg)))
        o = V3(at) + s * width * math.sin(math.radians(deg)) * 1.15
        p = [o + V3(0, 0.034, 0) - d * 0.05, o + d * L * 0.30 + V3(0, 0.050, 0),
             o + d * L * 0.58 + V3(0, 0.044, 0), o + d * L * 0.82 - V3(0, 0.010, 0), o + d * L - V3(0, 0.042, 0)]
        F.add(tube(p, [r * 1.14, r * 0.96, r * 0.98, r * 0.80, r * 0.65]), 0.018, ORANGE, tag="toe")
        for k, g in ((1, 1.08), (2, 1.12), (3, 0.95)):
            F.add(ellipsoid(p[k] + V3(0, r * 0.16, 0), (r * 0.88, r * g * 0.80, r * 0.90)), 0.012, ORANGE, tag="toe")
        c = p[4] + d * r * 0.24
        F.add(tube([c - d * 0.02 + V3(0, 0.012, 0), c + d * claw * 0.40 + V3(0, 0.020, 0),
                    c + d * claw * 0.78 + V3(0, 0.002, 0), c + d * claw + V3(0, -0.028, 0)],
                   [r * 0.56, r * 0.45, r * 0.25, 0.004]), 0.004, "#9fb0ad", CLAW, soft=0.002, tag="claw")


def front_leg(cell):
    """Muscular predatory forelimb with crisp deltoid/triceps planes and 4-clawed forefoot."""
    F = Field((0.10, -0.03, 0.06), (1.12, 1.70, 1.36), cell * 0.84)
    A = lambda p, k: F.add(p, k, ORANGE)
    A(ellipsoid(SH + (-0.02, 0.02, -0.01), (0.196, 0.245, 0.235)), 0)
    A(tube([SH + (0, 0.02, 0), SH * 0.5 + EL * 0.5, EL], [0.168, 0.140, 0.106]), 0.055)
    A(spindle(SH + (0.03, 0.13, 0.05), EL + (0.02, 0.07, 0.04), 0.100, (0.055, 0.04, 0.05)), 0.042)
    A(spindle(SH + (0.0, 0.08, -0.10), EL + (0.02, -0.01, -0.07), 0.100, (0.04, 0.02, -0.06)), 0.042)
    # Subtle anatomical cleft between deltoid and triceps (matching UP017's sculpted limb shading)
    F.cut(tube([SH + (0.16, 0.06, -0.02), EL + (0.09, 0.05, -0.01)], [0.010, 0.008]), 0.016)
    A(sphere(EL + (0.015, -0.005, -0.058), 0.056), 0.032)
    A(tube([EL, EL * 0.5 + WR * 0.5, WR, WR + (0, -0.09, 0.10)], [0.108, 0.088, 0.066, 0.066]), 0.042)
    A(spindle(EL + (0.04, 0.05, 0.02), WR + (0.02, 0.04, 0.01), 0.070, (0.038, 0.045, 0.02)), 0.034)
    A(spindle(EL + (-0.03, -0.02, -0.04), WR + (-0.02, 0.02, -0.02), 0.064, (-0.028, 0.02, -0.02)), 0.034)
    palm = V3(0.640, 0.076, 0.90)
    A(ellipsoid(palm + (0, 0.010, -0.015), (0.112, 0.058, 0.102)), 0.042)
    foot(F, palm, [(-34, 0.27), (-9, 0.35), (14, 0.36), (40, 0.29)], 0.031, 0.165, 0.10)
    foot(F, palm + (-0.04, 0.01, -0.04), [(-88, 0.15)], 0.024, 0.11, 0.03)
    F.cut(box((0.6, -0.2, 0.7), (1, 0.2, 1)), 0.004)
    return F.mesh("right_arm")


def hind_leg(cell):
    """Sleek, powerful digitigrade theropod hindleg after UP017: sweeping muscular thigh with longitudinal muscle clefts,
    cocked hock, and long clawed digits."""
    F = Field((0.05, -0.03, -1.14), (1.18, 1.84, 0.28), cell * 0.88)
    A = lambda p, k: F.add(p, k, ORANGE)
    A(ellipsoid(HIP + (-0.01, 0.06, -0.02), (0.215, 0.325, 0.305)), 0)
    A(tube([HIP, HIP * 0.5 + KNEE * 0.5, KNEE], [0.245, 0.195, 0.126]), 0.065)
    A(spindle(HIP + (0.03, 0.23, 0.08), KNEE + (0.01, 0.08, 0.03), 0.145, (0.055, 0.09, 0.065)), 0.055)
    A(spindle(HIP + (0.08, 0.14, -0.06), KNEE + (0.045, 0.02, -0.03), 0.130, (0.075, 0.025, 0.0)), 0.055)
    A(spindle(HIP + (0.04, 0.06, -0.20), KNEE + (0.0, -0.05, -0.09), 0.128, (0.055, 0.0, -0.075)), 0.055)
    # Crisp longitudinal muscle grooves along the outer thigh (captures UP017's dramatic diagonal thigh striations!)
    F.cut(tube([HIP + (0.21, 0.16, -0.01), KNEE + (0.11, 0.05, 0.01)], [0.011, 0.009]), 0.018)
    F.cut(tube([HIP + (0.20, 0.04, -0.14), KNEE + (0.09, -0.03, -0.05)], [0.011, 0.009]), 0.018)
    A(ellipsoid(KNEE + (0.0, 0.01, 0.052), (0.078, 0.084, 0.070)), 0.040)
    A(tube([KNEE, KNEE * 0.5 + ANK * 0.5, ANK], [0.122, 0.098, 0.072]), 0.046)
    A(spindle(KNEE + (0.04, 0.0, -0.05), ANK + (0.01, 0.06, -0.02), 0.098, (0.036, 0.02, -0.02)), 0.040)
    A(spindle(KNEE + (-0.04, -0.02, -0.04), ANK + (-0.02, 0.07, -0.02), 0.086, (-0.028, 0.0, -0.02)), 0.040)
    F.cut(tube([KNEE + (0.10, -0.02, -0.05), ANK + (0.06, 0.05, -0.02)], [0.008, 0.007]), 0.014)
    ball = V3(0.680, 0.082, -0.42)
    A(tube([ANK, ANK * 0.5 + ball * 0.5 + (0, 0.02, 0), ball], [0.078, 0.074, 0.082]), 0.038)
    A(ellipsoid(ball, (0.128, 0.064, 0.110)), 0.042)
    foot(F, ball, [(-24, 0.34), (2, 0.43), (28, 0.36)], 0.037, 0.185, 0.125)
    foot(F, ball + (-0.03, 0.02, -0.06), [(-102, 0.17)], 0.027, 0.12, 0.04)
    F.cut(box((0.6, -0.2, -0.5), (1, 0.2, 1)), 0.004)
    return F.mesh("right_leg")


def harness(cell, body):
    """Form-fitting alien cyan-blue dorsal carapace yoke & shoulder-cradled sonic cannons (matching UP017 & TRISCEN.PCK):
    - Strictly contoured to body.sample(P) so NOTHING sticks up in vertical fins or floats with gaps!
    - Front/mid/rear cyan arches + central spine bar in front (creating left/right dorsal windows in front views, Row 2-4)
      and a central rear dorsal window (rear views, Row 0, 6, 7), over a dark grey-teal harness pad & cinch straps.
    - Sleek beveled cyan shoulder sonic cannons with crimson-ended top regulator blocks, twin red-banded underslung power
      canisters, crimson muzzle collars, and fiery orange-red convex sonic resonator lenses."""
    F = Field((-0.72, 0.88, -0.46), (0.72, 1.86, 0.96), cell * 0.62)

    # 1. Chest & belly cinch straps anchored deep into body (-0.048 < d_b < 0.016) so zero daylight gaps!
    for z0, lean, hw in ((0.46, 0.12, 0.046), (-0.02, -0.05, 0.048)):
        lo, hi = (-0.62, 0.92, z0 - 0.18), (0.62, 1.70, z0 + 0.18)
        at = lambda P, z0=z0, lean=lean: P[:, 2] - z0 - lean * (P[:, 1] - 1.35)
        F.add(custom(lambda P, at=at, hw=hw: np.maximum(np.maximum(body.sample(P) - 0.016, -0.048 - body.sample(P)), np.abs(at(P)) - hw),
                     lo, hi), 0.0, STRAP, RUBBER, tag="strap")
    # Front chest collar strap linking the two shoulder mounts across the lower neck
    F.add(custom(lambda P: np.maximum(np.maximum(body.sample(P) - 0.016, -0.048 - body.sample(P)),
                                      np.maximum(np.abs(P[:, 1] - 1.35 + 0.22 * np.abs(P[:, 0])) - 0.042,
                                                 np.maximum(0.46 - P[:, 2], P[:, 2] - 0.88))),
                 (-0.54, 1.16, 0.42), (0.54, 1.56, 0.90)), 0.004, STRAP, RUBBER, tag="strap")

    # 2. Form-fitting cyan-blue dorsal carapace yoke (rooted -0.048 m inside hide so every bevel sits 100% flush with zero gaps!)
    sad_lo, sad_hi = (-0.52, 1.36, -0.32), (0.52, 1.74, 0.66)

    # Dark padded under-rim visible along the flank edges of the cyan saddle (recessed at spine ends so cyan meets hide crisply)
    def pad_shell(P):
        d_b = body.sample(P)
        layer = np.maximum(d_b - 0.015, -0.048 - d_b)
        flank_ext = 0.035 * step(1.58, 1.46, P[:, 1])
        bounds = np.maximum(np.maximum(-0.235 - flank_ext - P[:, 2], P[:, 2] - (0.565 + flank_ext)),
                            np.maximum(1.39 - P[:, 1], np.abs(P[:, 0]) - 0.47))
        w_front = np.maximum(np.maximum(0.145 - P[:, 2], P[:, 2] - 0.485),
                             np.maximum(0.064 - np.abs(P[:, 0]), np.abs(P[:, 0]) - 0.250))
        w_rear = np.maximum(np.maximum(-0.175 - P[:, 2], P[:, 2] - 0.035), np.abs(P[:, 0]) - 0.210)
        return smax(smax(layer, bounds, 0.010), -np.minimum(w_front, w_rear), 0.012)
    F.add(custom(pad_shell, sad_lo, sad_hi), 0.0, STRAP, RUBBER, tag="strap")

    # Main contoured cyan carapace yoke with left/right front shoulder windows (around central spine bar) + rear window!
    def cyan_yoke(P):
        d_b = body.sample(P)
        layer = np.maximum(d_b - 0.026, -0.046 - d_b)
        bounds = np.maximum(np.maximum(-0.24 - P[:, 2], P[:, 2] - 0.58),
                            np.maximum(1.42 - P[:, 1], np.abs(P[:, 0]) - 0.455))
        w_front = np.maximum(np.maximum(0.135 - P[:, 2], P[:, 2] - 0.495),
                             np.maximum(0.056 - np.abs(P[:, 0]), np.abs(P[:, 0]) - 0.260))
        w_rear = np.maximum(np.maximum(-0.185 - P[:, 2], P[:, 2] - 0.045), np.abs(P[:, 0]) - 0.220)
        return smax(smax(layer, bounds, 0.014), -np.minimum(w_front, w_rear), 0.018)
    F.add(custom(cyan_yoke, sad_lo, sad_hi), 0.004, CYAN, HARD, tag="saddle")

    # Smooth low-profile reinforced cyan rib-arches (at z=0.535, 0.090, -0.215) & central spine rib (flush & gap-free!)
    def cyan_ribs(P):
        d_b = body.sample(P)
        layer = np.maximum(d_b - 0.033, -0.045 - d_b)
        arches = np.minimum(np.minimum(np.abs(P[:, 2] - 0.535), np.abs(P[:, 2] - 0.090)), np.abs(P[:, 2] + 0.215)) - 0.030
        spine = np.maximum(np.abs(P[:, 0]) - 0.045, np.maximum(0.08 - P[:, 2], P[:, 2] - 0.54))
        rails = np.maximum(np.abs(np.abs(P[:, 0]) - 0.34) - 0.046, np.maximum(-0.22 - P[:, 2], P[:, 2] - 0.54))
        plan = np.minimum(np.minimum(arches, spine), rails)
        bounds = np.maximum(1.44 - P[:, 1], np.abs(P[:, 0]) - 0.44)
        return smax(layer, np.maximum(plan, bounds), 0.010)
    F.add(custom(cyan_ribs, sad_lo, sad_hi), 0.005, CYAN_LIGHT, HARD, tag="saddle")

    # 3. Lateral shoulder sonic cannons (built in local cannon frame via gun_prim, snugly mounted at GUN)
    B = lambda p, k=0.0, c=CYAN, m=HARD, **kw: F.add(gun_prim(p), k, c, m, both=True, soft=0.0015, **kw)
    C = lambda p, k=0.0, c=None, m=None: F.cut(gun_prim(p), k, c, m, both=True)

    # Saddle riser sits inboard of the moving shoulder. Keep the barrel
    # underside above y=1.53 throughout the stride (deltoid peaks at 1.52).
    B(box((-0.184, -0.066, -0.044), (0.084, 0.082, 0.182), 0.025), 0.008, CYAN_DARK, HARD)
    B(box((-0.135, -0.018, -0.044), (0.078, 0.056, 0.186), 0.020), 0.006, CYAN)
    # Armoured shoulder mount bracket bridging saddle side-rail into cannon body
    B(box((-0.085, 0.015, -0.02), (0.116, 0.082, 0.24), 0.024), 0.012, STEEL, METAL)

    # Main sleek armored cyan sonic cannon housing (boxy-chamfered profile matching UP017, z from -0.34 to +0.36)
    B(ellipsoid((0, 0, -0.30), (0.082, 0.086, 0.095)), 0.0)
    B(box((0, 0, -0.22), (0.088, 0.092, 0.075), 0.036), 0.006)
    B(cylinder((0, 0, -0.17), (0, 0, 0.38), 0.086, 0.010), 0.0)
    # Two main chamfered cyan armor sleeves (UP017's clean blocky-beveled cyan casing)
    B(box((0, 0, 0.00), (0.102, 0.104, 0.135), 0.044), 0.005)
    B(box((0, 0, 0.26), (0.096, 0.098, 0.095), 0.042), 0.005)
    # Crimson joint collars between cyan segments
    for z in (-0.142, 0.150, 0.362):
        B(cylinder((0, 0, z - 0.013), (0, 0, z + 0.013), 0.094, 0.004), 0.0, CRIMSON)

    # Top rectangular regulator/sight module with crimson front & rear end-plates (signature UP017 detail!)
    B(box((-0.008, 0.108, 0.04), (0.046, 0.034, 0.086), 0.010), 0.004, CYAN_LIGHT)
    for z in (-0.050, 0.130):
        B(box((-0.008, 0.108, z), (0.050, 0.037, 0.013), 0.004), 0.0, CRIMSON)

    # Forward cyan sonic projector nose + rounded crimson emitter cap + fiery orange-red convex sonic lens!
    B(cylinder((0, 0, 0.375), (0, 0, 0.530), 0.098, 0.024, 0.104), 0.004, CYAN_LIGHT)
    B(torus((0, 0, 0.415), (0, 0, 1), 0.100, 0.010), 0.003, CYAN)
    B(cylinder((0, 0, 0.515), (0, 0, 0.578), 0.104, 0.018, 0.088), 0.0, CRIMSON)
    # Dark recessed sonic dish holding the smooth convex glowing orange-red sonic transducer lens
    C(cylinder((0, 0, 0.535), (0, 0, 0.650), 0.070), 0.005, "#1a0604", METAL)
    B(torus((0, 0, 0.570), (0, 0, 1), 0.068, 0.008), 0.002, "#240a08", METAL)
    B(ellipsoid((0, 0, 0.568), (0.062, 0.062, 0.030)), 0.0, AMBER, LAMP, tag="emitter")

    # Longitudinal housing panel grooves & subtle fasteners
    for dy in (-0.042, 0.042):
        C(tube([(0.104, dy, -0.10), (0.104, dy, 0.10)], [0.007, 0.007]), 0.003, CYAN_DARK, HARD)
    for k in range(6):
        a = math.tau * (k + 0.5) / 6
        B(sphere((math.cos(a) * 0.103, math.sin(a) * 0.103, 0.475), 0.0075), 0.002, "#9ec2d4", METAL)

    # Carry the power pack under the breech, aft of the foreleg sweep.
    B(box((0.010, -0.092, -0.218), (0.042, 0.042, 0.145), 0.008), 0.004, STEEL, METAL)
    B(box((0.014, -0.148, -0.218), (0.064, 0.062, 0.155), 0.028), 0.0, CYAN)
    for z in (-0.290, -0.146):
        B(box((0.014, -0.148, z), (0.069, 0.066, 0.015), 0.024), 0.0, CRIMSON)

    # Braided dark power conduit sweeping from rear of cannon into the saddle housing
    B(tube([(0, 0, -0.34), (-0.04, -0.03, -0.40), (-0.11, -0.06, -0.36), (-0.16, -0.06, -0.24)],
           [0.024, 0.023, 0.023, 0.024]), 0.004, "#182428", RUBBER)

    p = F.mesh("torso")
    p.P += (p.smooth_values(p.P, 4) - p.P) * np.clip(p.tag("strap") + p.tag("emitter") * 0.7, 0, 1)[:, None]
    p.renormal()
    return p


# ---- surface relief & painting ----
GRAIN = [
    ((0.18, 1.56, 1.02), (0.42, 1.18, 0.54)), ((0.15, 1.62, 0.45), (0.15, 1.62, -0.60)),
    ((0.36, 1.48, 0.35), (0.30, 1.08, 0.15)), ((0.34, 1.44, 0.05), (0.28, 1.06, -0.20)),
    (SH, EL), (EL, WR), (WR, (0.64, 0.08, 1.18)), (HIP, KNEE), (KNEE, ANK), (ANK, (0.68, 0.08, -0.10)),
    ((0, 1.32, -0.85), (0.09, 0.66, -1.70)), ((0.09, 0.66, -1.70), (0.21, 0.80, -2.10)),
]


def fibres(P, across, stretch, seed):
    """Directional muscle & hide striation noise."""
    tail = (P[:, 2] < -0.9) | ((P[:, 1] < 0.55) & (P[:, 2] < -0.85))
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
        w = np.exp(-(d / 0.13) ** 2) + 1e-9
        k = q - (t * (1 - 1 / stretch))[:, None] * u
        k[:, 0] += side
        S += w * noise(k, across, seed)
        W += w
    return S / W


def hide(p):
    """Tough reptilian scales, dramatic burnt-sienna muscle shading, dark dorsal bars, blood-crimson glossy eyes, and
    weathered ash-bone lower mandible."""
    P = p.P.copy()
    skin = p.mat(SKIN)
    L = to_skull(P)
    on_head = step(-0.08, 0.06, L[:, 2]) * step(1.08, 1.25, P[:, 1]) * (P[:, 2] > 0.84)
    jaw = p.tag("jaw") * on_head

    warp = P + 0.022 * np.stack([fbm(P, 7, 2, 60 + j) - 0.5 for j in range(3)], 1)
    f1, f2 = fibres(warp, 22, 8, 3), fibres(warp, 46, 7, 4)
    d, edge, rid = cells(warp * (1.0, 1.2, 1.0), 28, 5)
    scales = step(0.30, 0.05, edge)
    body = skin * (1 - 0.72 * on_head)
    jaw_plate = fbm(warp, (8, 38, 8), 2, 31)

    p.relief(lambda _, N:
             body * (0.0052 * (f1 - 0.5) + 0.0028 * (f2 - 0.5))
             - skin * 0.0038 * scales * (0.4 + 0.6 * rid)
             + 0.006 * skin * (fbm(P, 10, 3, 8) - 0.5)
             - jaw * 0.0038 * step(0.50, 0.76, jaw_plate))

    N, k = p.N, p.curvature()
    x, y, z = np.abs(P[:, 0]), P[:, 1], P[:, 2]
    tone = fbm(P, 3.2, 4, 12)

    # Rich burnt-sienna reptile hide with deeper mahogany shadows and warm golden-orange muscle crests (UP017!)
    c = mix(lin(RUST), lin(ORANGE), step(0.22, 0.60, tone + 0.16 * N[:, 1]))
    c = mix(c, lin(BRIGHT), np.clip(0.56 * step(0.40, 0.76, f1) * step(-0.10, 0.65, N[:, 1])
                                    + 0.26 * step(0.52, 0.76, fbm(P, 5.5, 3, 41)), 0, 1))

    # Subtle dark dorsal tiger-bars across spine, haunches, and segmented tail rings
    run = np.where(z < -1.0, -z + (1.4 - y) * 0.65, -z)
    bar = np.sin(run * 21 + 8 * (fbm(P, 2.5, 3, 77) - 0.5) + 1.2 * np.sin(run * 4))
    back = step(0.18, 0.82, N[:, 1] + 0.35 * (tone - 0.5)) * step(0.38, 1.38, y + step(-0.9, -1.3, z))
    c = mix(c, lin(DEEP), np.clip(back * (0.08 + 0.46 * step(0.12, 0.85, bar)) * (1 - on_head * 0.75), 0, 0.68))

    # Nested flecks break up the silhouette of the dorsal bands.
    fleck = fbm(P, 13, 3, 48) + 0.18 * (tone - 0.5)
    mask = step(0.36, 0.83, y) * step(1.23, 0.99, z)
    c = mix(c, lin("#531e11"), mask * step(0.62, 0.74, fleck) * 0.65)
    c = mix(c, lin("#f9bd63"), mask * step(0.33, 0.22, fleck) * 0.54)

    # Subtle weathered tan-buff underbelly & tail underside (restrained so chest stays lean & burnt-orange at sides)
    under = step(0.05, -0.78, N[:, 1] + 0.20 * (fbm(P, 8, 3, 23) - 0.5)) * step(0.38, 0.16, x) * step(0.88, 1.04, y)
    under = np.maximum(under, step(0.10, -0.78, N[:, 1]) * step(-0.85, -1.15, z) * 0.68)
    c = mix(c, lin(PALE_JAW), under * 0.62)

    # Head painting after UP017 & UP029:
    # - Distinct weathered ash-bone mandible (`jaw`) with dark charcoal-brown longitudinal grooves
    # - Dark charcoal-grey temporal band through the recessed crimson eye + parallel maxillary cheek groove
    hy, hz = L[:, 1] + 0.008 * (fbm(P, 24, 3, 51) - 0.5), L[:, 2]
    jc = mix(lin(DARK_JAW), lin(LIGHT_JAW), step(0.24, 0.66, fbm(P * (1, 2.4, 0.6), 18, 4, 14)))
    c = mix(c, jc, step(0.22, 0.68, jaw + 0.10 * (fbm(P, 28) - 0.5)))

    grey = mix(lin("#1d1a16"), lin("#5c5447"), step(0.28, 0.72, fbm(P * (1, 3, 0.7), 22, 3, 33)))
    eye_band = on_head * (1 - p.tag("jaw")) * step(0.115, 0.138, hy) * step(0.212, 0.190, hy) * step(0.50, 0.34, hz) * step(0.15, 0.19, x)
    lip_rim = on_head * (1 - p.tag("jaw")) * step(0.028, 0.010, hy - lip_y(hz)) * step(0.06, 0.16, hz) * step(0.95, 0.80, hz)
    c = mix(c, grey, np.clip(np.maximum(np.maximum(eye_band * 0.88, lip_rim * 0.52), p.tag("fold") * 0.84), 0, 1))
    # Deep dark orbital shadow framing the blood-crimson eye
    c = mix(c, lin(BLACK), on_head * step(0.088, 0.050, np.hypot((hz - 0.338) * 0.72, hy - 0.168)) * step(0.15, 0.19, x) * 0.78)

    # Scale crevices & dramatic muscle-valley shading (brings out thigh, shoulder, rib and tail ring relief like UP017!)
    c = mix(c, c * 0.52, skin * scales * 0.46)
    c = c * (1 + 0.50 * np.clip(k, 0, 1))[:, None] * (1 + 0.58 * np.clip(k, -1, 0))[:, None]
    big = np.clip(p.smooth_values(p.curvature(1), 16) * 4 * 0.012 / p.h, -1, 1)
    c = mix(c, lin("#e48b3e"), step(0.42, 1.0, big) * 0.32 * step(-0.2, 0.5, N[:, 1]) * (1 - jaw))
    c = mix(c, lin(DEEP) * (1 - 0.5 * jaw)[:, None], np.clip(-big, 0, 1) * 0.55)
    c = mix(c, lin(DEEP), np.clip(p.tag("toe") * step(0.52, 0.28, fbm(P, 14, 3, 6)) * 0.46 + step(0.08, 0.0, y) * 0.30, 0, 1))

    p.rgb = mix(p.rgb, c, p.mat(SKIN))
    # Tooth roots stained warm brown at gumline, sharp ivory-grey to tips; steel-slate talons shaded dark at base
    root = np.minimum(np.abs(hy - lip_y(hz)), np.abs(hy - jaw_y(hz)))
    p.rgb = mix(p.rgb, lin("#6e462a"), p.tag("tooth") * step(0.025, 0.005, root) * 0.65)
    p.rgb = mix(p.rgb, lin("#3e4848"), p.tag("claw") * step(0.58, 0.28, fbm(P, 26, 2, 7) + 0.3 * N[:, 1]) * 0.62)
    p.rgb = mix(p.rgb, lin("#100305"), p.tag("mouth") * step(0.50, 0.26, hz) * 0.84)

    # Blood-crimson glossy eye (78% GLASS + 22% LAMP so shared orange lamp_color adds only a deep ruby inner glow, NEVER yellow!)
    eye_w = np.clip(p.tag("eye") * (1.0 - p.tag("pupil")), 0, 1)
    if (eye_w > 0.01).any():
        r = np.hypot((L[:, 2] - 0.344) / 0.046, (L[:, 1] - 0.168) / 0.034)
        iris = mix(mix(lin("#ff1e14"), lin("#a80606"), step(0.12, 0.56, r)), lin("#220102"), step(0.60, 1.0, r))
        p.rgb = mix(p.rgb, iris, eye_w)
        p.mats[:, LAMP] += eye_w * 0.22
        p.mats[:, GLASS] += eye_w * 0.10
        p.mats /= np.maximum(p.mats.sum(1), 1e-9)[:, None]
    p.rgb = np.clip(p.rgb, 0, 1)


def wear(p):
    """Worn alien cyan-blue enamel over marine alloy on the saddle & sonic cannons, with fiery orange-red sonic emitters."""
    P, k = p.P, p.curvature(1)
    blue = p.mat(HARD)
    lamp = p.mat(LAMP)
    c = p.rgb * (0.82 + 0.38 * fbm(P, 6, 4, 2))[:, None]
    red = step(0.10, 0.20, p.rgb[:, 0] - p.rgb[:, 2]) * (1 - lamp)
    # Bright cyan specular bevel highlights & subtle battle wear
    c = mix(c, lin(CYAN_LIGHT), blue * (1 - red) * step(0.40, 0.70, fbm(P * (1, 1, 0.35), 14, 3, 9) + 0.38 * np.clip(k, 0, 1)) * 0.50)
    c = mix(c, lin("#98b4c4"), step(0.32, 0.65, k) * step(0.48, 0.64, fbm(P, 24, 3, 4)) * (blue + p.mat(METAL) * 0.5) * (0.72 - 0.45 * red))
    streak = step(0.54, 0.72, fbm(P * (1, 0.24, 1), 28, 3, 13)) * blue * (1 - red)
    c = mix(c, lin(CYAN_DARK), streak * 0.42)
    c = mix(c, lin("#0b1318"), np.clip(step(0.78, 0.30, p.ao) * 0.70 + step(0.58, 0.78, fbm(P, 9, 4, 21)) * 0.16, 0, 0.82) * (1 - lamp))
    c = mix(c, lin("#483a2c"), p.tag("strap") * step(0.55, 0.75, fbm(P, 12, 3, 5)) * 0.30)

    # Fiery orange-red sonic transducer dome (saturated crimson-orange to hot amber core, glossy GLASS+LAMP blend so ACES keeps it fiery!)
    em = p.tag("emitter")
    if (em > 0.01).any():
        G = to_gun(P)
        er = np.hypot(G[:, 0], G[:, 1]) / 0.064
        ring = step(0.48, 0.58, er) * step(0.68, 0.58, er)
        glow_col = mix(lin("#ff9a1c"), lin("#e82804"), step(0.10, 0.92, er))
        glow_col = mix(glow_col, lin("#6e0b04"), ring * 0.65)
        c = mix(c, glow_col, em)
        p.mats[:, LAMP] = np.where(em > 0.1, (0.82 - 0.45 * ring) * em, p.mats[:, LAMP])
        p.mats[:, GLASS] += em * (0.18 + 0.45 * ring)
        p.mats /= np.maximum(p.mats.sum(1), 1e-9)[:, None]
    p.rgb = np.clip(c, 0, 1)


def thin(p, share):
    """Decimates flat areas while transferring vertex attributes cleanly."""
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
    """Trims triangles outside a seam after relief and AO shading."""
    T = p.T[keep(p.P[p.T]).all(1)]
    used = np.unique(T)
    back = np.full(len(p.P), -1)
    back[used] = np.arange(len(used))
    p.T = back[T]
    for a in ARRAYS:
        setattr(p, a, getattr(p, a)[used])


def join(*ps):
    """Combines sub-pieces into one slot mesh."""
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
    fine = cell * 0.48
    BF = Field((-0.68, -0.02, -2.26), (0.82, 1.88, SEAM + 0.12), cell)
    trunk(BF)
    HF = Field((-0.38, 0.98, SEAM - 0.12), (0.38, 1.86, 2.04), fine)
    trunk(HF)
    teeth(HF, fine)
    h = harness(cell, BF)
    b, hd = BF.mesh("torso"), HF.mesh("torso", drop=0.0)
    fr, hr = front_leg(cell), hind_leg(cell)
    flesh = [b, hd, fr, mirror(fr, "left_arm"), hr, mirror(hr, "left_leg")]
    for p in flesh:
        hide(p)
    # Broad nasal bridge, deep jaw and a raised orbital shield. Fade the
    # changes out before the head/trunk seam. Keep both tooth rows aligned.
    x, y, z = hd.P.T
    face = step(1.01, 1.41, z)
    x *= 1 + face * (0.26 + 0.42 * step(1.46, 1.91, z))
    y += face * ((y - 1.39) * 0.24 + 0.040 * step(1.56, 1.67, y))
    hd.renormal()
    # Sweep the hook clear of the rear hocks.
    x, y, z = b.P.T
    tail = step(-1.02, -1.84, z)
    x += 0.39 * tail
    y += 0.12 * tail
    b.renormal()
    nb = [len(p.T) for p in (b, hd, h)]
    for p in flesh + [h]:
        p.shade([q for q in (b, hd, h) if q is not p], reach=0.45)
    wear(h)
    for p in flesh:  # warm deep sienna shadow in hollows
        p.rgb = mix(p.rgb, p.rgb * (0.44, 0.30, 0.24), step(0.64, 0.20, p.ao) * p.mat(SKIN) * 0.76)
    trim(b, lambda q: q[:, :, 2] < SEAM + cell)
    trim(hd, lambda q: q[:, :, 2] > SEAM - cell)
    # Only drop harness faces buried deep (>5.6 cm) inside the trunk so the outer carapace never gets gaps!
    trim(h, lambda q: BF.sample(q.reshape(-1, 3)).reshape(-1, 3) > -0.056)
    torso = join(b, hd, h)
    flesh = [torso] + flesh[2:]
    n = [len(p.T) for p in flesh]
    print("BITS", nb, n)
    share = (FAR_TRIS if cell > CELL * 1.7 else NEAR_TRIS) / sum(n)
    if share < 1:
        flesh = [thin(p, share) for p in flesh]
    t0, t1 = V3(0, 1.26, -0.86), V3(0.58, 0.74, -2.06)
    muzzle = gun_prim(sphere((0, 0, 0.60), 0.01)).lo + 0.01
    return flesh, {
        "height": 2.35, "shoulder": SH.tolist(), "elbow": EL.tolist(), "palm": [0.64, 0.08, 0.90], "hip": HIP.tolist(),
        "hold": [round(float(muzzle[0]), 3), round(float(muzzle[1]), 3), round(float(muzzle[2]), 3)],
        "has_neck": False, "back_depth": 0.95,
        "tail": {"root": t0.tolist(), "dir": (t1 - t0).tolist(), "length": 1.85, "radius": 0.95},
        "uniforms": {
            "gloss": 0.16, "scale_size": 0.024, "scale_depth": 0.50, "pore_size": 0.008,
            "lamp_color": [1.0, 0.22, 0.03], "lamp_power": 1.3,
            "shell_gloss": 0.68, "shell_bumps": 0.22, "rim_strength": 0.08
        }
    }
