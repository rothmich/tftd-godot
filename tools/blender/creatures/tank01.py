# The Coelacanth SWS after its painting and battle sprites: a yellow bumper with two square headlights, behind it a huge
# black lens in a grey ring, a short yellow barrel of a hull with a round grille at the back, and one fat ribbed roller
# with a perforated hub on each side. The gun is a small box on top, right above the lens; it is the right arm of the rig
# and turns about the shoulder.
from creature_lib import *

CELL = 0.0105
YELLOW, STEEL, DARK, RUBBERY, HOSE = "#e39a12", "#8d9ca2", "#23292c", "#50626a", "#b97a6c"
AXLE, RAD = V3(0, 0.50, -0.14), 0.49   # the rollers
BODY_Y, BODY_R = 0.66, 0.43           # the barrel of the hull


def around(P, c):
    """Angle and radius about an axle along x."""
    return np.arctan2(P[:, 1] - c[1], P[:, 2] - c[2]), np.hypot(P[:, 1] - c[1], P[:, 2] - c[2])


def finish(p, others=(), rust=0.25):
    p.shade(others, reach=0.6)
    P, N = p.P, p.N
    k = p.curvature(1)
    yellow = step(0.16, 0.05, np.abs(p.rgb - lin(YELLOW)).max(1))
    c = p.rgb * (0.82 + 0.36 * fbm(P, 4, 4, 2))[:, None]
    chips = step(0.25, 0.55, k) * step(0.45, 0.62, fbm(P, 18, 3, 4)) * (p.mat(HARD) + p.mat(METAL) * 0.5)
    c = mix(c, lin("#8c8f8a"), chips * 0.8)
    grime = step(0.75, 0.35, p.ao) * 0.65 + step(0.45, 0.02, P[:, 1]) * 0.35 * step(0.35, 0.65, fbm(P, 6, 4, 11))
    c = mix(c, lin("#1c1a15"), np.clip(grime, 0, 0.85) * (1 - p.mat(LAMP)) * (1 - p.mat(GLASS)))
    streak = step(0.58, 0.75, fbm(P * (1, 0.15, 1), 22, 3, 7)) * step(0.2, 0.9, fbm(P, 3, 2, 5)) * rust
    c = mix(c, lin("#7a3d14"), streak * yellow)
    port = (np.hypot(P[:, 1] - 0.27, P[:, 2] - 0.455) < 0.098) & (np.abs(P[:, 0]) > 0.72) & (p.slot == "torso")
    c[port] = lin("#0a1830")
    p.mats[port] = np.eye(9)[GLASS]
    p.rgb = np.clip(c * (1 + 0.35 * np.clip(k, 0, 1))[:, None], 0, 1)
    return p


def hull(cell):
    F = Field((-0.92, -0.02, -0.90), (0.92, 1.30, 0.95), cell)
    # the bumper: a thick blade across the whole width, higher at the headlights, scooped out under the lens
    blade = box((0, 0.30, 0.66), (0.80, 0.135, 0.16), 0.045)
    F.add(blade, 0.0, YELLOW, HARD)
    F.add(box((0, 0.175, 0.70), (0.84, 0.045, 0.16), 0.03), 0.03, YELLOW, HARD)
    F.add(box((0.575, 0.40, 0.64), (0.225, 0.165, 0.19), 0.05), 0.04, YELLOW, HARD, both=True)
    F.cut(cylinder((0, BODY_Y, 0.30), (0, BODY_Y, 0.95), 0.50, 0.0, 0.44), 0.03, YELLOW, HARD)
    F.cut(box((0.575, 0.415, 0.86), (0.135, 0.105, 0.07), 0.03), 0.008, "#14181a", METAL, both=True)
    F.add(box((0.575, 0.415, 0.785), (0.132, 0.102, 0.02), 0.02), 0.0, "#10151a", METAL, both=True)
    F.add(ellipsoid((0.575, 0.415, 0.790), (0.100, 0.088, 0.046)), 0.0, "#f2f6f2", LAMP, both=True)
    for x in (0.30, 0.755):
        F.add(sphere((x, 0.205, 0.855), 0.016), 0.004, "#8a8f8c", METAL, both=True)
    # the barrel along z, its ring and the lens
    F.add(cylinder((0, BODY_Y, -0.62), (0, BODY_Y, 0.36), BODY_R, 0.05), 0.0, YELLOW, HARD)
    for z in (-0.30, 0.06):
        F.add(torus((0, BODY_Y, z), (0, 0, 1), BODY_R, 0.020), 0.006, YELLOW, HARD)
    F.add(box((0, 0.36, -0.10), (0.36, 0.17, 0.52), 0.05), 0.02, DARK, METAL)
    F.add(cylinder((0, BODY_Y, 0.30), (0, BODY_Y, 0.50), 0.455, 0.035, 0.425), 0.0, STEEL, METAL)
    F.add(torus((0, BODY_Y, 0.50), (0, 0, 1), 0.385, 0.048), 0.01, STEEL, METAL)
    F.cut(cylinder((0, BODY_Y, 0.40), (0, BODY_Y, 0.70), 0.345), 0.01, DARK, METAL)
    F.add(torus((0, BODY_Y, 0.475), (0, 0, 1), 0.325, 0.020), 0.0, "#c07a10", METAL)
    F.add(ellipsoid((0, BODY_Y, 0.38), (0.325, 0.325, 0.185)), 0.0, "#030508", GLASS)
    # slots beside the gun, as on the painting, and bolts on the ring
    for sgn in (-1, 1):
        for i in range(3):
            a = math.radians(38 + i * 9)
            c = V3(sgn * math.sin(a) * BODY_R, BODY_Y + math.cos(a) * BODY_R, 0.17)
            F.cut(box(c, (0.014, 0.045, 0.075), 0.006).turned((0, 0, 1), -sgn * math.degrees(a), c), 0.003, "#0a0a0a", METAL)
    for i in range(16):
        a = (i + 0.5) / 16 * math.tau
        F.add(sphere((math.cos(a) * 0.437, BODY_Y + math.sin(a) * 0.437, 0.455), 0.016), 0.003, "#aab4b6", METAL)
    # the grille at the back
    F.add(torus((0, BODY_Y - 0.02, -0.62), (0, 0, 1), 0.325, 0.045), 0.015, STEEL, METAL)
    F.cut(cylinder((0, BODY_Y - 0.02, -0.80), (0, BODY_Y - 0.02, -0.55), 0.285), 0.004, "#060809", METAL)
    for i in range(-4, 5):
        x = i * 0.060
        h = math.sqrt(0.295 ** 2 - x * x)
        F.add(box((x, BODY_Y - 0.02, -0.605), (0.014, h, 0.022), 0.006), 0.0, "#93a0a4", METAL)
    # struts from the hull to the bumper
    F.add(box((0.40, 0.33, 0.42), (0.055, 0.075, 0.22), 0.02), 0.0, DARK, METAL, both=True)
    # round port low on each side, between roller and bumper, with its ring
    F.add(cylinder((0.50, 0.27, 0.455), (0.80, 0.27, 0.455), 0.150, 0.025), 0.0, STEEL, METAL, both=True)
    F.cut(cylinder((0.77, 0.27, 0.455), (0.95, 0.27, 0.455), 0.105), 0.006, "#0b1a2c", METAL, both=True)
    F.add(ellipsoid((0.765, 0.27, 0.455), (0.022, 0.100, 0.100)), 0.0, "#0a1830", GLASS, both=True)
    # the axles
    F.add(cylinder((0.30, AXLE[1], AXLE[2]), (0.60, AXLE[1], AXLE[2]), 0.13, 0.01), 0.0, DARK, METAL, both=True)
    return F.mesh("torso")


def roller(cell, side):
    """One drum with slanting ribs and its studded, perforated hub; the hose in front of it."""
    s = 1 if side == "right" else -1
    x0, x1 = 0.455, 0.745
    xm, hw = (x0 + x1) / 2, (x1 - x0) / 2

    def tread(P):
        P = P * (s, 1, 1)
        a, r = around(P, AXLE)
        edge = np.abs(P[:, 0] - xm)
        crown = RAD - 0.030 * step(hw * 0.45, hw, edge)
        n = 22
        ph = (a / math.tau * n + (P[:, 0] - xm) / hw * 0.55) % 1.0
        rib = step(0.10, 0.20, ph) * step(0.74, 0.64, ph)
        d = np.maximum(r - (crown - 0.040 + 0.040 * rib), edge - hw)
        return np.maximum(d, (0.30 - r) * 1.0) * 0.8
    lo, hi = (x0 - 0.02, AXLE[1] - RAD - 0.02, AXLE[2] - RAD - 0.02), (0.96, AXLE[1] + RAD + 0.02, 0.62)
    if s < 0:
        lo, hi = (-hi[0], lo[1], lo[2]), (-lo[0], hi[1], hi[2])
    F = Field(np.array(lo) - 0.02, np.array(hi) + 0.02, cell)
    X = lambda x, y=0.0, z=0.0: V3(s * x, AXLE[1] + y, AXLE[2] + z)
    F.add(custom(tread, (s * xm - hw, AXLE[1] - RAD, AXLE[2] - RAD), (s * xm + hw, AXLE[1] + RAD, AXLE[2] + RAD)), 0.0, RUBBERY, RUBBER)
    F.add(cylinder(X(x0 + 0.03), X(x1 - 0.02), 0.40, 0.01), 0.0, DARK, METAL)
    # hub: a stepped dome with a ring of holes and a ring of studs
    F.add(cylinder(X(x1 - 0.05), X(x1 + 0.045), 0.425, 0.018, 0.405), 0.004, STEEL, METAL)
    F.add(cylinder(X(x1), X(x1 + 0.095), 0.315, 0.022, 0.285), 0.004, "#8d9a9d", METAL)
    F.cut(cylinder(X(x1 + 0.065), X(x1 + 0.2), 0.215, 0.0, 0.235), 0.008, DARK, METAL)
    F.add(cylinder(X(x1), X(x1 + 0.105), 0.135, 0.022, 0.105), 0.006, STEEL, METAL)
    F.add(cylinder(X(x1 + 0.09), X(x1 + 0.135), 0.060, 0.012), 0.004, "#aeb8ba", METAL)
    for i in range(12):
        a = i / 12 * math.tau
        u = V3(0, math.sin(a), math.cos(a))
        F.cut(cylinder(X(x1 + 0.03) + u * 0.362, X(x1 + 0.12) + u * 0.362, 0.027), 0.003, "#07090a", METAL)
        b = a + math.tau / 24
        F.add(sphere(X(x1 + 0.047) + V3(0, math.sin(b), math.cos(b)) * 0.362, 0.016), 0.003, "#c3cbcc", METAL)
    for i in range(8):
        a = i / 8 * math.tau
        F.add(sphere(X(x1 + 0.096) + V3(0, math.sin(a), math.cos(a)) * 0.262, 0.014), 0.003, "#c3cbcc", METAL)
    F.add(tube([X(x1 + 0.02, -0.445, -0.02), X(x1 + 0.085, -0.425, 0.14), X(x1 + 0.095, -0.31, 0.32), X(x1 + 0.085, -0.10, 0.455), X(x1 + 0.02, 0.02, 0.50), X(x1 - 0.12, 0.03, 0.50)],
                [0.026] * 6), 0.006, HOSE, RUBBER)
    F.add(cylinder(X(x1 - 0.06, -0.445, -0.02), X(x1 + 0.05, -0.445, -0.02), 0.038, 0.006), 0.004, STEEL, METAL)
    return F.mesh(side + "_leg")


TURRET = V3(0, BODY_Y + BODY_R - 0.02, 0.06)


def gun(cell):
    y = TURRET[1]
    F = Field((-0.28, y - 0.10, -0.38), (0.28, y + 0.33, 0.68), cell * 0.8)
    F.add(cylinder((0, y - 0.05, 0.06), (0, y + 0.035, 0.06), 0.21, 0.01), 0.0, STEEL, METAL)
    body = box((0, y + 0.145, -0.02), (0.155, 0.115, 0.21), 0.035)
    F.add(body, 0.004, YELLOW, HARD)
    F.add(box((0, y + 0.10, -0.05), (0.185, 0.070, 0.15), 0.03), 0.010, YELLOW, HARD)
    F.add(box((0, y + 0.262, -0.05), (0.075, 0.016, 0.11), 0.008), 0.004, DARK, METAL)
    for z in (-0.15, -0.09, -0.03):
        F.cut(box((0.185, y + 0.12, z), (0.02, 0.035, 0.013), 0.004), 0.002, "#0a0a0a", METAL, both=True)
    # the short gun: a square housing with a wide square mouth
    F.add(box((0, y + 0.150, 0.28), (0.120, 0.095, 0.16), 0.028), 0.0, "#6d7a80", METAL)
    F.add(box((0, y + 0.150, 0.47), (0.145, 0.115, 0.075), 0.034), 0.0, STEEL, METAL)
    F.cut(box((0, y + 0.150, 0.55), (0.108, 0.078, 0.13), 0.026), 0.006, "#050607", METAL)
    F.add(cylinder((0, y + 0.150, 0.34), (0, y + 0.150, 0.505), 0.052, 0.008), 0.0, "#39444a", METAL)
    F.cut(cylinder((0, y + 0.150, 0.42), (0, y + 0.150, 0.60), 0.032), 0.003, "#030303", METAL)
    for sx in (-1, 1):
        for z in (0.20, 0.29):
            F.add(sphere((sx * 0.120, y + 0.195, z), 0.011), 0.002, "#b5bfc1", METAL)
    return F.mesh("right_arm")


def build(cell):
    h, r, l, g = hull(cell), roller(cell, "right"), roller(cell, "left"), gun(cell)
    for p, others in ((h, (r, l, g)), (r, (h,)), (l, (h,)), (g, (h,))):
        finish(p, others)
    t = [float(v) for v in TURRET]
    return [h, r, l, g], {
        "height": 1.40, "shoulder": t, "elbow": [0, t[1] + 0.15, 0.30], "palm": [0, t[1] + 0.15, 0.54],
        "hip": [0, 0.50, -0.14], "hold": [0, t[1] + 0.15, 0.56], "has_neck": False,
        "uniforms": {"shell_gloss": 0.6, "shell_bumps": 0.35, "lamp_color": [0.95, 1.0, 0.92], "lamp_power": 0.9, "rim_strength": 0.06}}
