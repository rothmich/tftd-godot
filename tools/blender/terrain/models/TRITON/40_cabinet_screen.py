"""The Triton's equipment cabinet with its display: a tall cream-enamelled cabinet, its east side teal locker doors
(seams, recessed handles, louvres), on its south side an olive tactical screen with a yellow trace in a navy bezel,
and before it on a pedestal, tipped a little to the south-west, a round chart table ringed with blinking yellow and
navy lights."""
import math, os, sys
sys.path.insert(0, os.path.dirname(__file__))
from _inside import materials, merge
from mathutils import Matrix

E0, S0, E1, S1, U = 0.09, 0.0, 0.78, 0.72, 0.83


def build(k):
    materials(k)
    k.material("screen", (70, 94, 26), 0.1, 0.3, 0.25)
    k.material("trace", (230, 210, 10), 0.0, 0.3, 1.2)
    k.material("lamp", (240, 214, 30), 0.0, 0.3, 1.5)
    k.material("glass", (20, 60, 120), 0.2, 0.15, 0.2)
    # the cabinet: its body teal, a cream top and cream south face (the enamel), a plinth
    k.block(E0, S0, 0.0, E1, S1, U - 0.035, "teal", 0.006, "body")
    k.block(E0 - 0.005, S0, U - 0.03, E1 + 0.005, S1 + 0.005, U, "cream", 0.008, "top")
    k.block(E0, S1 - 0.01, 0.04, E1, S1 + 0.006, U - 0.03, "cream", 0.004, "south_face")
    k.block(E0 + 0.01, S0, 0.0, E1 + 0.008, S1 + 0.01, 0.04, "teal_dark", 0.003, "plinth")
    # the east side: two locker doors, seams, handles, louvres
    for s0, s1 in ((0.02, 0.36), (0.38, 0.70)):
        k.block(E1, s0, 0.07, E1 + 0.008, s1, U - 0.06, "teal", 0.003, "door")
        k.block(E1 + 0.008, s1 - 0.05, 0.42, E1 + 0.016, s1 - 0.035, 0.55, "cream", 0.002, "handle")
        for i in range(4):
            u = 0.66 + i * 0.025
            k.block(E1 + 0.008, s0 + 0.06, u, E1 + 0.012, s1 - 0.08, u + 0.01, "teal_dark", 0.0, "louvre")
    k.block(E1, 0.36, 0.06, E1 + 0.004, 0.38, U - 0.05, "seam", 0.0, "door_seam")
    # the screen on the south face
    k.block(E0 + 0.03, S1, 0.42, E0 + 0.36, S1 + 0.02, 0.78, "navy", 0.004, "bezel")
    k.block(E0 + 0.05, S1 + 0.02, 0.45, E0 + 0.34, S1 + 0.024, 0.75, "screen", 0.0, "screen")
    for i, (a, b) in enumerate(((0.48, 0.62), (0.55, 0.70), (0.50, 0.66))):
        e = E0 + 0.08 + i * 0.09
        k.block(e, S1 + 0.024, a, e + 0.025, S1 + 0.027, b, "trace", 0.0, "trace")
    k.block(E0 + 0.06, S1 + 0.024, 0.715, E0 + 0.33, S1 + 0.027, 0.725, "trace", 0.0, "trace")
    # the chart table before it: a pedestal, a round ring of lamps tipped up towards the south-west
    ce, cs, cu = 0.38, 0.88, 0.34
    k.column(ce, cs - 0.05, 0.06, 0.0, 0.3, "navy", 16, 0.004, "pedestal")
    k.turned(ce, cs - 0.05, [(0.0, 0.11), (0.03, 0.10), (0.04, 0.0)], "teal_dark", name="foot")
    disc = []
    disc.append(k.turned(0.0, 0.0, [(-0.03, 0.0), (-0.03, 0.35), (0.0, 0.38), (0.02, 0.35), (0.02, 0.0)],
                         "cream", 40, "rim"))
    disc.append(k.turned(0.0, 0.0, [(0.02, 0.0), (0.02, 0.28), (0.03, 0.285), (0.03, 0.0)], "navy", 40, "bezel"))
    disc.append(k.turned(0.0, 0.0, [(0.03, 0.0), (0.03, 0.24), (0.034, 0.0)], "screen", 40, "chart"))
    disc.append(k.turned(0.0, 0.0, [(0.034, 0.0), (0.034, 0.05), (0.038, 0.0)], "trace", 24, "blip"))
    for i in range(12):
        a = 2 * math.pi * i / 12
        disc.append(k.ball(0.33 * math.cos(a), 0.33 * math.sin(a), 0.02, 0.016,
                           "lamp" if i % 2 == 0 else "glass", 0.7, "lamp"))
    tilt = Matrix.Translation(k.to3(ce, cs, cu)) @ Matrix.Rotation(math.radians(-45), 4, "Z") @ \
        Matrix.Rotation(math.radians(22), 4, "X") @ Matrix.Rotation(math.radians(45), 4, "Z")
    for ob in disc:
        ob.matrix_world = tilt @ ob.matrix_world
    merge(k)
