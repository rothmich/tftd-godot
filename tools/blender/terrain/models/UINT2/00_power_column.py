"""The alien sub's power column: a tall teal drum, ribbed with panel seams, on a low plinth, capped with a dark-blue
dome studded with lights round a glowing cyan orb; four bronze heat fins stand out from it, their edges lit with rows
of glowing orange cells."""
import math


def _plate(k, e, s, ang, r0, r1, t, u0, u1, mat, bevel=0.004, name="fin"):
    """A thin plate standing out from the upright line at (e, s), facing ang degrees (0 = east, 90 = south)."""
    c, d = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    pts = [(e + c * r0 - d * t / 2, s + d * r0 + c * t / 2), (e + c * r1 - d * t / 2, s + d * r1 + c * t / 2),
           (e + c * r1 + d * t / 2, s + d * r1 - c * t / 2), (e + c * r0 + d * t / 2, s + d * r0 - c * t / 2)]
    return k.prism(pts, u0, u1, mat, bevel, name)


def build(k):
    k.material("teal", (44, 220, 184), 0.35, 0.3)
    k.material("teal_dark", (14, 120, 140), 0.5, 0.38)
    k.material("cap", (2, 74, 140), 0.5, 0.3)
    k.material("bronze", (140, 86, 50), 0.7, 0.4)
    k.material("bronze_dark", (80, 64, 62), 0.6, 0.5)
    k.material("cell", (236, 100, 10), 0.2, 0.4, 0.6)
    k.material("orb", (60, 240, 255), 0.0, 0.2, 3.0)
    k.material("stud", (160, 200, 190), 0.6, 0.3, 0.3)
    k.material("rim", (120, 240, 210), 0.5, 0.25)
    c = 0.5
    k.turned(c, c, [(0.0, 0.44), (0.05, 0.44), (0.06, 0.42), (0.06, 0.0)], "teal_dark", name="plinth")
    k.turned(c, c, [(0.05, 0.40), (0.84, 0.40), (0.86, 0.41), (0.86, 0.0)], "teal", 48, name="drum")
    for i in range(12): # the drum's panel seams
        a = math.radians(i * 30 + 15)
        k.bar((c + 0.402 * math.cos(a), c + 0.402 * math.sin(a), 0.07), (c + 0.402 * math.cos(a), c + 0.402 * math.sin(a), 0.84),
              0.006, "teal_dark", name="seam")
    for u in (0.3, 0.6): # and its banding
        k.turned(c, c, [(u, 0.405), (u + 0.015, 0.405), (u + 0.015, 0.0)], "teal_dark", 48, name="band")
    k.turned(c, c, [(0.85, 0.43), (0.89, 0.43), (0.9, 0.41), (0.9, 0.0)], "rim", 48, name="rim")
    k.turned(c, c, [(0.89, 0.41), (0.92, 0.40), (0.97, 0.30), (0.99, 0.0)], "cap", 48, name="dome")
    k.turned(0.40, 0.58, [(0.9, 0.1), (0.975, 0.1), (0.975, 0.0)], "teal_dark", 24, name="orb_socket")
    k.ball(0.40, 0.58, 0.98, 0.08, "orb", 0.8, name="orb")
    for i in range(10): # the lights round the dome
        a = math.radians(i * 36 + 10)
        k.ball(c + 0.34 * math.cos(a), c + 0.34 * math.sin(a), 0.95, 0.018, "stud", 0.7, name="stud")
    for ang, top in ((45, 0.80), (135, 0.76), (-45, 0.76), (225, 0.76)): # the heat fins
        _plate(k, c, c, ang, 0.36, 0.54, 0.11, 0.02, top, "bronze", 0.008)
        _plate(k, c, c, ang, 0.36, 0.55, 0.03, 0.02, top + 0.02, "bronze_dark", 0.004, name="fin_spine")
        n = 9
        for j in range(n):
            u0 = 0.06 + j * (top - 0.1) / n
            for side in (-1, 1): # a column of cells either side of the spine, on the fin's face and its sides
                a2 = ang + side * 7.5
                _plate(k, c, c, a2, 0.40, 0.545, 0.03, u0, u0 + 0.032, "cell", 0.0, name="cell")
