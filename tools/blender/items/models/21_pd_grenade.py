"""Particle Disturbance Grenade: a flat red puck of an alien-tech grenade. A rounded red dome on top, crowned by a
steel boss with an amber trigger lens; two pale silver-blue flanges stand out round its middle and its foot, each
with a rolled edge, a groove and small screws, and between them a red waist with a ring of dark emitter slots and a
fine seam. A dark steel base plate underneath."""
import math

CX = 8.2
SQ = 0.85 # flatter toward the viewer


def surf(r, dx):
    return math.sqrt(max(r * r - dx * dx, 0.0)) * SQ


def build(k):
    k.material("pd_red", (245, 36, 26), 0.05, 0.25, 0.3)
    k.material("pd_red_dark", (110, 10, 8), 0.2, 0.45)
    k.material("flange", (228, 234, 252), 0.3, 0.22, 0.15)
    k.material("amber", (255, 150, 30), 0.0, 0.15, 1.2)
    # the dome and waist
    k.lathe([(3.9, 0.0), (4.0, 1.3), (4.3, 2.4), (4.8, 3.2), (5.5, 3.7), (6.1, 3.8), (11.0, 3.8), (11.15, 0.0)], CX,
            "pd_red", verts=48, squash=SQ, name="body")
    k.torus(CX, 5.3, 3.5, 0.06, "pd_red_dark", axis="y", squash=SQ, name="dome_seam")
    # the trigger on top: a steel boss with an amber lens
    k.lathe([(3.5, 0.0), (3.55, 0.8), (3.75, 1.1), (4.2, 1.15), (4.3, 0.0)], CX, "steel", squash=SQ, name="boss")
    k.sphere(CX - 0.1, 3.75, 0.55, "amber", z=0.55, squash=0.7, name="lens")
    # two flanges, rolled at the edge, grooved and screwed
    for y in (6.0, 9.8):
        k.lathe([(y, 3.8), (y + 0.1, 4.4), (y + 0.3, 4.75), (y + 0.9, 4.75), (y + 1.1, 4.4), (y + 1.2, 3.8)], CX, "flange",
                verts=48, squash=SQ, name="flange")
        k.torus(CX, y + 0.6, 4.75, 0.06, "steel_dark", axis="y", squash=SQ, name="flange_groove")
        for dx in (-3.2, -1.1, 1.1, 3.2):
            k.screw(CX + dx, y + 0.6, surf(4.75, dx) - 0.15, 0.16, "steel_dark")
    # the waist between: emitter slots and a seam
    k.torus(CX, 8.85, 3.8, 0.05, "pd_red_dark", axis="y", squash=SQ, name="waist_seam")
    for dx in (-2.6, -1.3, 0.0, 1.3, 2.6):
        z = surf(3.8, dx)
        k.box(CX + dx - 0.3, 7.45, CX + dx + 0.3, 8.45, 0.25, "black", 0.06, z=z - 0.05, name="slot")
    k.lathe([(11.0, 3.3), (11.2, 3.3), (11.4, 2.6), (11.45, 0.0)], CX, "steel_dark", squash=SQ, name="base")
