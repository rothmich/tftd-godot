# The Gillman: a heavy, muscular amphibian in a hood of thick skin, with a ribbed brown belly shield.
from creature_lib import *

CELL = 0.0075
GREEN, DARK, PALE, BROWN = "#4c7a44", "#1b3a30", "#86a863", "#6e4534"


def build(cell):
    H = Human()
    H.heights([0, 1.33, 2.0, 2.6], [0, 1.24, 1.90, 2.50])
    H.trunk([1.25, 1.45, 1.60, 1.85, 2.05, 2.2], [1.22, 1.16, 1.18, 1.42, 1.45, 1.3], [1.15, 1.12, 1.15, 1.22, 1.20, 1.2])
    H.arms([0, 0.2, 0.45, 0.55, 0.75, 1.0, 1.3], [1.22, 1.32, 1.30, 1.22, 1.36, 1.22, 1.16])
    H.legs([0, 0.15, 0.4, 0.75, 1.0, 1.3], [1.15, 1.20, 1.30, 1.22, 1.26, 1.15])
    H.spread_legs(7)
    y0, z0 = H.V0[:, 1], H.V0[:, 2]
    H.soften(60, step(1.02, 1.12, y0) * step(1.55, 1.42, y0) * step(0.06, -0.02, z0))  # no human seat under that hide

    F = Field((-1.05, -0.02, -0.50), (1.05, 2.65, 0.62), cell)
    F.add_mesh(*H.mesh(), color=GREEN)
    F.cut(box((0, 2.45, 0), (0.30, 0.33, 0.4)), 0.02)  # his own head comes off at the collar

    # the hood: a cowl of thick skin from the crown over the shoulders, open in front down to the breastbone
    F.add(ellipsoid((0, 2.22, -0.03), (0.215, 0.315, 0.250)), 0.06, GREEN, bone=HEAD)
    F.add(cone((0.10, 2.22, 0.03), (0.27, 1.95, 0.03), 0.15, 0.13), 0.08, GREEN, bone=TORSO, both=True)
    F.add(tube([(0, 2.46, 0.165), (0, 2.54, 0.02), (0, 2.49, -0.17), (0, 2.28, -0.27), (0, 2.05, -0.28)], [0.030, 0.034, 0.036, 0.034, 0.02]), 0.07, GREEN, bone=HEAD)
    F.cut(ellipsoid((0, 2.19, 0.270), (0.162, 0.215, 0.180)), 0.02)
    F.cut(cone((0, 2.12, 0.30), (0, 1.97, 0.315), 0.130, 0.085), 0.03)
    rim = [(0, 2.415, 0.185), (0.085, 2.375, 0.190), (0.152, 2.265, 0.178), (0.172, 2.13, 0.176), (0.150, 2.00, 0.205), (0.095, 1.91, 0.232), (0.03, 1.875, 0.240)]
    F.add(tube(rim, [0.030, 0.028, 0.026, 0.026, 0.024, 0.020, 0.012]), 0.035, GREEN, bone=HEAD, both=True)

    # the face deep inside it: flat, heavy-browed, with the wide mouth of a fish
    skin = lambda P, N: mix(lin("#2f4a3e"), lin("#13221f"), fbm(P, 14))
    f = dict(bone=HEAD, tag="face")
    F.add(ellipsoid((0, 2.18, 0.085), (0.150, 0.175, 0.130)), 0.02, skin, **f)
    F.add(ellipsoid((0, 2.10, 0.150), (0.108, 0.070, 0.090)), 0.05, skin, **f)        # muzzle
    F.add(tube([(0.012, 2.222, 0.226), (0.075, 2.244, 0.212), (0.130, 2.228, 0.165)], [0.020, 0.024, 0.016]), 0.020, skin, both=True, **f)
    F.add(ellipsoid((0, 2.175, 0.212), (0.034, 0.046, 0.032)), 0.03, skin, **f)
    F.cut(sphere((0.016, 2.163, 0.243), 0.0075), 0.006, "#060b0a", both=True, tag="face")
    F.cut(ellipsoid((0.068, 2.203, 0.210), (0.042, 0.016, 0.030)), 0.012, both=True)
    F.add(ellipsoid((0.066, 2.203, 0.180), (0.032, 0.020, 0.026)), 0.0, "#d8a82c", WET, both=True, soft=0.0012, **f)
    F.add(ellipsoid((0.063, 2.203, 0.203), (0.0065, 0.014, 0.005)), 0.0, "#040404", GLASS, both=True, soft=0.001, **f)
    F.add(tube([(0.030, 2.186, 0.212), (0.068, 2.181, 0.208), (0.105, 2.190, 0.180)], [0.007, 0.010, 0.006]), 0.008, skin, both=True, **f)  # lower lid
    mouth = [(0, 2.106, 0.244), (0.050, 2.102, 0.231), (0.096, 2.082, 0.190), (0.116, 2.060, 0.145)]
    lip = lambda dy, r: tube([(x, y + dy, z) for x, y, z in mouth], [r, r, r * 0.9, r * 0.5])
    F.add(lip(0.015, 0.016), 0.012, "#385446", both=True, **f)
    F.add(lip(-0.016, 0.018), 0.012, "#42604d", both=True, **f)
    F.cut(lip(0.0, 0.0065), 0.004, "#120a0b", WET, both=True, tag="face")
    for i in range(6):  # wrinkles of the chin and cheeks
        F.cut(tube([(0, 2.066 - i * 0.015, 0.232 - i * 0.012), (0.05, 2.060 - i * 0.015, 0.215 - i * 0.012), (0.10, 2.035 - i * 0.015, 0.160 - i * 0.012)], [0.004] * 3), 0.008, both=True)

    # fins on forearms and calves, webbed claws
    el, wr = H.J["elbow"], H.J["wrist"]
    F.add(plate([el + (0.055, -0.02, -0.03), el + (0.15, 0.05, -0.10), el + (0.135, -0.06, -0.09), el + (0.135, -0.13, -0.07), wr + (0.045, 0.06, -0.02)], 0.020, 0.008),
          0.025, "#3f6a44", bone=FORE_R, both=True)
    kx = 0.125 * 1.2 + 0.08
    F.add(plate([(kx + 0.10, 0.60, -0.10), (kx + 0.175, 0.62, -0.20), (kx + 0.165, 0.48, -0.19), (kx + 0.155, 0.38, -0.17), (kx + 0.09, 0.26, -0.10)], 0.022, 0.008),
          0.03, "#3f6a44", bone=SHIN_R, both=True)
    # broad webbed feet laid over the human ones
    foot = H.V[(H.leg > 0.5) & (H.V0[:, 1] < 0.05) & (H.V[:, 0] > 0)]
    cx, z1 = foot[:, 0].mean(), foot[:, 2].max()
    root = V3(cx, 0.06, z1 - 0.14)
    tips = [V3(cx - 0.085, 0.018, z1 + 0.08), V3(cx + 0.035, 0.018, z1 + 0.13), V3(cx + 0.155, 0.018, z1 + 0.07)]
    for t in tips:
        F.add(cone(root, t, 0.052, 0.024), 0.02, GREEN, bone=SHIN_R, both=True)
        F.add(cone(t + (0, 0.004, -0.01), t + (t - root) / np.linalg.norm(t - root) * 0.055, 0.019, 0.004), 0.005, "#c9c099", CLAW, SHIN_R, both=True)
    F.add(plate([root + (-0.05, -0.03, 0), tips[0] + (0, 0, -0.02), (tips[0] + tips[1]) / 2 - (0, 0, 0.045), tips[1] - (0, 0, 0.02),
                 (tips[1] + tips[2]) / 2 - (0, 0, 0.045), tips[2] - (0, 0, 0.02), root + (0.06, -0.03, 0)], 0.016), 0.012, "#2f5a44", WET, SHIN_R, both=True)
    F.cut(box((0, -0.2, 0), (2, 0.2, 2)), 0.006)

    p = F.mesh("skinned", H)
    P, N = p.P, p.N
    x, y, z = np.abs(P[:, 0]), P[:, 1], P[:, 2]
    body = p.mat(SKIN) * (1 - step(1.98, 2.06, y))
    trunk = 1 - np.clip(p.W[:, ARM_L:FORE_R + 1].sum(1) * 1.5, 0, 1)

    # the ribbed shield of the belly, from the breastbone to the groin, broadest below
    wide = np.interp(y, [0.98, 1.10, 1.24, 1.42, 1.58, 1.70], [0.03, 0.135, 0.175, 0.115, 0.135, 0.06])
    area = wide - x
    shield = step(-0.004, 0.010, area) * step(0.02, 0.10, z) * step(0.97, 1.0, y) * step(1.71, 1.68, y) * trunk
    ph = (y + 0.35 * x * x) / 0.058 % 1.0
    p.relief(lambda P, N: shield * (0.010 + 0.012 * step(0.0, 0.18, ph) * (1 - 0.65 * ph)))
    groove = shield * (1 - step(0.0, 0.16, ph) * step(1.0, 0.93, ph))
    # warts on shoulders, upper arms and thighs
    d, edge, rid = cells(P, 17, 3)
    warty = body * (1 - shield) * np.clip(step(1.70, 1.90, y) * step(0.12, 0.30, x) + step(1.15, 0.95, y) * step(0.25, 0.5, y) * step(0.1, -0.1, N[:, 2] * -1) + step(-0.05, -0.2, N[:, 2]) * 0.6, 0, 1)
    wart = step(0.34, 0.12, d) * step(0.45, 0.7, rid) * warty
    p.relief(lambda P, N: wart * 0.009)
    p.shade()

    # paint: the hollow of the hood nearly black, dark back, pale chest, blue-black freckles, brown shield
    c = p.rgb
    front = step(-0.35, 0.75, N[:, 2]) * step(0.02, 0.14, z)
    tone = fbm(P, 3.5, 4, 5)
    body_c = mix(mix(lin(DARK), lin(GREEN), step(0.25, 0.65, tone + 0.22 * N[:, 2] + 0.10)), lin(PALE), front * trunk * step(1.15, 1.75, y) * step(2.0, 1.9, y) * 0.5)
    inner = step(0.2, -0.6, N[:, 0] * np.sign(P[:, 0])) * (1 - trunk)
    body_c = mix(body_c, lin(PALE), inner * 0.35)
    face = p.tag("face")
    is_green = p.mat(SKIN) * (1 - step(0.2, 0.6, face))
    c = mix(c, body_c, is_green)
    fd, fe, fr = cells(P + fbm(P, 20)[:, None] * 0.02, 36, 8)
    freckle = step(0.42, 0.22, fd) * step(0.35, 0.60, fbm(P, 5, 3, 9) + 0.25 * step(1.75, 1.95, y) + 0.22 * step(1.1, 0.8, y) - 0.2 * front) * p.mat(SKIN)
    c = mix(c, lin("#0f2a2c"), freckle * 0.75 * (is_green > 0.5))
    c = mix(c, c * 0.55, wart * 0.8)
    c = mix(c, lin("#0d1a18"), step(0.20, 0.165, x) * step(1.93, 2.02, y) * step(2.42, 2.36, y) * step(0.20, 0.10, z) * step(-0.02, 0.06, z) * 0.75 * (1 - face))
    sc = mix(lin("#8a5a40"), lin("#4a2a22"), np.clip(fbm(P, 12) * 1.2 - 0.2 + 0.4 * step(0.6, 1.0, ph), 0, 1))
    c = mix(c, sc, step(0.3, 0.7, shield))
    c = mix(c, lin("#1c100e"), groove * 0.8)
    k = p.curvature()
    c = c * (1 + 0.55 * np.clip(k, 0, 1) - 0.0)[:, None]
    c = c * (1 + 0.75 * np.clip(k, -1, 0))[:, None]
    p.rgb = np.clip(c, 0, 1)
    p.mats[:, HARD] += p.mats[:, SKIN] * step(0.3, 0.7, shield) * 0.7
    p.mats[:, SKIN] *= 1 - step(0.3, 0.7, shield) * 0.7

    return [p], H.meta(height=2.55, hold=[0.18, 1.48, 0.42], two_legs=True,
                       uniforms={"gloss": 0.4, "scale_size": 0.022, "scale_depth": 0.35})
